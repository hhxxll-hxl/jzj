"""跨平台/跨依赖的底层适配：AES 后端、共享读文件、zstd。

刻意做成"没有就降级、缺依赖给清晰报错"，而不是在 import 阶段 sys.exit。
"""

from __future__ import annotations

import os
import sys

# ------------------------------------------------------------------ AES 后端


class MissingDependency(RuntimeError):
    """需要的可选依赖没装。"""


def _load_aes_backend():
    try:  # 首选 cryptography：纯 wheel，杀软一般不拦
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

        def _decrypt(key: bytes, iv: bytes, data: bytes) -> bytes:
            d = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
            return d.update(data) + d.finalize()

        return _decrypt, "cryptography"
    except ImportError:
        pass
    try:  # 次选 pycryptodome
        from Crypto.Cipher import AES

        def _decrypt(key: bytes, iv: bytes, data: bytes) -> bytes:
            return AES.new(key, AES.MODE_CBC, iv).decrypt(data)

        return _decrypt, "pycryptodome"
    except ImportError:
        pass
    return None, None


_aes_decrypt, AES_BACKEND = _load_aes_backend()


def aes_cbc_decrypt(key: bytes, iv: bytes, data: bytes) -> bytes:
    """AES-256-CBC 解密（不做 padding 处理，调用方自己裁）。"""
    if _aes_decrypt is None:
        raise MissingDependency("缺少 AES 后端，请安装：pip install cryptography")
    if len(key) != 32:
        raise ValueError(f"AES 密钥必须是 32 字节，收到 {len(key)}")
    if len(iv) != 16:
        raise ValueError(f"AES IV 必须是 16 字节，收到 {len(iv)}")
    if len(data) % 16:
        raise ValueError(f"密文长度必须是 16 的倍数，收到 {len(data)}")
    return _aes_decrypt(key, iv, data)


# ------------------------------------------------------------------ zstd

try:
    import zstandard as _zstd
except ImportError:
    _zstd = None


def zstd_available() -> bool:
    return _zstd is not None


def zstd_decompress(data: bytes) -> bytes:
    """解 WCDB 列级 zstd 压缩（WCDB_CT_message_content != 0 时用）。

    不是 zstd 帧就原样返回，方便无脑套在任意 BLOB 上。
    """
    if not data or data[:4] != b"\x28\xb5\x2f\xfd":
        return data
    if _zstd is None:
        raise MissingDependency("遇到 zstd 压缩内容，请安装：pip install zstandard")
    return _zstd.ZstdDecompressor().decompress(data)


# ------------------------------------------------------------------ 共享读文件

_FILE_SHARE_ALL = 0x01 | 0x02 | 0x04  # READ | WRITE | DELETE
_GENERIC_READ = 0x80000000
_OPEN_EXISTING = 3
_FILE_ATTRIBUTE_NORMAL = 0x80


def read_bytes_shared(path: os.PathLike | str) -> bytes:
    """以 FILE_SHARE_READ|WRITE|DELETE 打开并把整个文件读进内存。

    微信正在运行时 .db 是独占打开的，普通 open()/Path.read_bytes() 会报
    "being used by another process"。Windows 上走 CreateFileW 带全共享标志可以照读，
    拿到的是某一时刻的一致快照（微信自己的写入仍可能落在下一页，单库读取够用）。
    """
    p = str(path)
    if sys.platform != "win32":
        with open(p, "rb") as fh:
            return fh.read()

    import ctypes
    from ctypes import wintypes as wt

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateFileW.argtypes = [wt.LPCWSTR, wt.DWORD, wt.DWORD, wt.LPVOID, wt.DWORD, wt.DWORD, wt.HANDLE]
    k32.CreateFileW.restype = wt.HANDLE
    k32.GetFileSizeEx.argtypes = [wt.HANDLE, ctypes.POINTER(ctypes.c_longlong)]
    k32.GetFileSizeEx.restype = wt.BOOL
    k32.ReadFile.argtypes = [wt.HANDLE, wt.LPVOID, wt.DWORD, ctypes.POINTER(wt.DWORD), wt.LPVOID]
    k32.ReadFile.restype = wt.BOOL
    k32.CloseHandle.argtypes = [wt.HANDLE]

    h = k32.CreateFileW(p, _GENERIC_READ, _FILE_SHARE_ALL, None, _OPEN_EXISTING, _FILE_ATTRIBUTE_NORMAL, None)
    if not h or h == wt.HANDLE(-1).value:
        err = ctypes.get_last_error()
        raise OSError(err, f"打开失败（可能被占用且无法共享读）：{p}")
    try:
        size = ctypes.c_longlong(0)
        if not k32.GetFileSizeEx(h, ctypes.byref(size)):
            raise OSError(ctypes.get_last_error(), f"取文件大小失败：{p}")
        total = int(size.value)
        buf = ctypes.create_string_buffer(total if total else 1)
        got, n = 0, wt.DWORD(0)
        while got < total:
            chunk = min(1 << 24, total - got)
            if not k32.ReadFile(h, ctypes.byref(buf, got), chunk, ctypes.byref(n), None):
                raise OSError(ctypes.get_last_error(), f"读取失败：{p}")
            if n.value == 0:
                break
            got += n.value
        return buf.raw[:got]
    finally:
        k32.CloseHandle(h)


def open_shared_paths(path) -> bool:
    """能不能共享读到这个文件（用于错误提示）。"""
    try:
        read_bytes_shared(path)
        return True
    except OSError:
        return False
