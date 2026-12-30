"""SQLCipher 4 页级解密（微信 4.x Windows 版所用的格式）。

格式要点
    页大小 4096；每页尾部 80 字节保留区 = 16 字节 AES-IV + 64 字节 HMAC-SHA512；
    首页前 16 字节被 salt 覆盖（也就是文件真正的开头不是 "SQLite format 3"，而是 salt）；
    enc_key（32 字节）直接当 AES-256 密钥用，不经过 PBKDF2；
    mac_key = PBKDF2-HMAC-SHA512(enc_key, salt XOR 0x3a, 2 次, 32 字节)；
    HMAC 覆盖 [ciphertext + IV] 再加 4 字节小端页号（首页跳过前 16 字节 salt）。

这里只做"字节 → 字节"的解密，不碰 sqlite、不做业务查询，
上层 database.py 负责把明文落盘并打开。
"""

from __future__ import annotations

import hashlib
import hmac
import os
import struct
from pathlib import Path
from typing import Callable

from ._compat import aes_cbc_decrypt, read_bytes_shared

PAGE_SIZE = 4096
RESERVE = 80          # IV(16) + HMAC(64)
IV_SIZE = 16
HMAC_SIZE = 64
KEY_SIZE = 32
SQLITE_HEADER = b"SQLite format 3\x00"


class KeyMismatch(ValueError):
    """密钥和这个库的首页 HMAC 对不上（给错密钥，或者库不是这一版格式）。"""


class NotADatabase(ValueError):
    """文件长度不足一页，或者明显不是 SQLCipher 库。"""


def derive_mac_key(enc_key: bytes, salt: bytes) -> bytes:
    """SQLCipher 4 的 HMAC 密钥派生：salt 逐字节异或 0x3a，PBKDF2-SHA512 迭代 2 次。

    主库走首页的 16 字节 salt；WAL 帧走 WAL 头里的 8 字节 salt，所以这里不限定长度。
    """
    if len(enc_key) != KEY_SIZE:
        raise ValueError(f"密钥必须是 {KEY_SIZE} 字节，收到 {len(enc_key)}")
    if not salt:
        raise ValueError("salt 不能为空")
    return hashlib.pbkdf2_hmac("sha512", enc_key, bytes(b ^ 0x3A for b in salt), 2, KEY_SIZE)


def page_mac(mac_key: bytes, page: bytes, pgno: int, first_page: bool) -> bytes:
    """算一页的 HMAC-SHA512 尾标。"""
    start = IV_SIZE if first_page else 0
    body = page[start : PAGE_SIZE - RESERVE + IV_SIZE]
    return hmac.new(mac_key, body + struct.pack("<I", pgno), hashlib.sha512).digest()


def verify_key(enc_key: bytes, page1: bytes) -> bool:
    """用首页 HMAC 校验密钥是否正确（不真正解密整库）。"""
    if len(page1) < PAGE_SIZE:
        return False
    mac_key = derive_mac_key(enc_key, page1[:IV_SIZE])
    return hmac.compare_digest(page_mac(mac_key, page1, 1, True), page1[PAGE_SIZE - HMAC_SIZE :])


def verify_database_key(enc_key: bytes, path: os.PathLike | str) -> bool:
    """直接对磁盘文件取首页校验密钥。"""
    data = read_bytes_shared(path)
    return verify_key(enc_key, data[:PAGE_SIZE])


def decrypt_page(enc_key: bytes, page: bytes, pgno: int) -> bytes:
    """解密单页，返回 4096 字节明文页（尾部补 0）。"""
    if len(page) != PAGE_SIZE:
        raise ValueError(f"页必须是 {PAGE_SIZE} 字节，收到 {len(page)}")
    start = IV_SIZE if pgno == 1 else 0
    cipher = page[start : PAGE_SIZE - RESERVE]
    iv = page[PAGE_SIZE - RESERVE : PAGE_SIZE - HMAC_SIZE]
    plain = aes_cbc_decrypt(enc_key, iv, cipher)
    if pgno == 1:
        # 磁盘上首页前 16 字节是 salt，解出的 4000 字节对应明文第 16..4016 字节
        return SQLITE_HEADER + plain + b"\x00" * RESERVE
    return plain + b"\x00" * RESERVE


def decrypt_database_bytes(
    data: bytes,
    enc_key: bytes,
    *,
    use_wal: bool = True,
    wal_bytes: bytes | None = None,
    verify: bool = True,
) -> tuple[bytes, dict]:
    """解密整个库的字节，返回 (明文库字节, 统计信息)。

    wal_bytes 传入时应是对应的 <db>-wal 内容；use_wal=False 时忽略 WAL。
    """
    usable = len(data) // PAGE_SIZE * PAGE_SIZE
    if usable < PAGE_SIZE:
        raise NotADatabase(f"文件只有 {len(data)} 字节，不足一页")
    if verify and not verify_key(enc_key, data[:PAGE_SIZE]):
        raise KeyMismatch("密钥与首页 HMAC 不匹配")

    pages: dict[int, bytes] = {}
    for i in range(usable // PAGE_SIZE):
        pgno = i + 1
        pages[pgno] = decrypt_page(enc_key, data[i * PAGE_SIZE : (i + 1) * PAGE_SIZE], pgno)

    stats = {"pages": len(pages), "wal_frames": 0, "wal_applied": 0, "size_in": len(data)}
    if use_wal:
        wal_stats = merge_wal(wal_bytes, enc_key, pages)
        stats.update(wal_applied=wal_stats["applied"], wal_frames=wal_stats["frames"])

    total = max(pages) if pages else 0
    out = bytearray(total * PAGE_SIZE)
    for pgno in range(1, total + 1):
        chunk = pages.get(pgno)
        if chunk is not None:
            out[(pgno - 1) * PAGE_SIZE : pgno * PAGE_SIZE] = chunk
    stats["size_out"] = len(out)
    stats["db_pages"] = total
    return bytes(out), stats


def merge_wal(wal_bytes: bytes | None, enc_key: bytes, pages: dict[int, bytes]) -> dict:
    """把 -wal 里校验通过的最新帧补进 pages（原地修改）。

    微信空闲时会自己 checkpoint，所以主库通常已经是准实时；
    这个函数是"尽力而为"：帧头和 salt 对不上就跳过，绝不污染主库。
    """
    if not wal_bytes or len(wal_bytes) < 32 + 24 + PAGE_SIZE:
        return {"frames": 0, "applied": 0}
    magic, _version, page_size = struct.unpack(">III", wal_bytes[:12])   # WAL 头大端
    if magic not in (0x377F0682, 0x377F0683) or page_size != PAGE_SIZE:
        return {"frames": 0, "applied": 0}

    header_salt = wal_bytes[16:24]
    frame_size = 24 + PAGE_SIZE
    mac_key = derive_mac_key(enc_key, header_salt)
    frames = applied = 0
    patches: dict[int, bytes] = {}
    off = 32
    while off + frame_size <= len(wal_bytes):
        pgno, _db_size = struct.unpack(">II", wal_bytes[off : off + 8])
        if pgno == 0:
            break
        frames += 1
        if wal_bytes[off + 8 : off + 16] == header_salt:          # 只认本周期的帧
            page = wal_bytes[off + 24 : off + frame_size]
            mac = page_mac(mac_key, page, pgno, pgno == 1)
            if hmac.compare_digest(mac, page[PAGE_SIZE - HMAC_SIZE :]):
                patches[pgno] = decrypt_page(enc_key, page, pgno)
                applied += 1
        off += frame_size
    pages.update(patches)
    return {"frames": frames, "applied": applied}


def decrypt_database_file(
    src: os.PathLike | str,
    dst: os.PathLike | str,
    enc_key: bytes,
    *,
    use_wal: bool = True,
    progress: Callable[[int, int], None] | None = None,
) -> dict:
    """把一个加密库解密成普通 SQLite 文件，返回统计信息。

    先写 <dst>.tmp 再原子替换，避免半截文件；源库被微信占用也能读（共享读）。
    """
    src, dst = Path(src), Path(dst)
    data = read_bytes_shared(src)
    total_pages = len(data) // PAGE_SIZE
    if total_pages < 1:
        raise NotADatabase(f"{src} 不足一页（{len(data)} 字节）")
    if not verify_key(enc_key, data[:PAGE_SIZE]):
        raise KeyMismatch(f"{src.name} 的密钥不匹配（首页 HMAC 校验失败）")

    wal_bytes = None
    wal_path = Path(str(src) + "-wal")
    if use_wal and wal_path.is_file():
        try:
            wal_bytes = read_bytes_shared(wal_path)
        except OSError:
            wal_bytes = None

    pages: dict[int, bytes] = {}
    for i in range(total_pages):
        pgno = i + 1
        pages[pgno] = decrypt_page(enc_key, data[i * PAGE_SIZE : (i + 1) * PAGE_SIZE], pgno)
        if progress is not None:
            progress(pgno, total_pages)

    stats = {"pages": total_pages, "wal_frames": 0, "wal_applied": 0, "size_in": len(data)}
    if wal_bytes:
        w = merge_wal(wal_bytes, enc_key, pages)
        stats["wal_frames"], stats["wal_applied"] = w["frames"], w["applied"]

    total = max(pages)
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".tmp")
    with open(tmp, "wb") as fh:
        for pgno in range(1, total + 1):
            fh.write(pages.get(pgno) or b"\x00" * PAGE_SIZE)
    os.replace(tmp, dst)
    stats["size_out"] = dst.stat().st_size
    stats["db_pages"] = total
    return stats
