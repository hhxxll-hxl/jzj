"""账号发现、库清单、批量解密。"""

from __future__ import annotations

import os
import re
from pathlib import Path

from .crypto import NotADatabase, verify_database_key
from .database import DecryptedDatabase
from .keystore import KeyStore, default_cache_dir

DEFAULT_ROOTS = ("Documents/xwechat_files", "xwechat_files")


def _normalize_account(path: Path) -> Path | None:
    """接受 db_storage / 账号目录 / xwechat_files 根目录，统一返回账号目录。"""
    path = Path(path)
    if path.name == "db_storage":
        parent = path.parent
        return parent if (parent / "db_storage").is_dir() else None
    if (path / "db_storage").is_dir():
        return path
    return None


def find_accounts(data_dir: os.PathLike | str | None = None) -> list[Path]:
    """找所有带 db_storage 的账号目录。"""
    candidates: list[Path] = []
    if data_dir:
        norm = _normalize_account(Path(data_dir))
        if norm is None:
            raise FileNotFoundError(f"{data_dir} 下面没有 db_storage，也不是 xwechat_files 目录")
        return [norm]

    home = Path(os.environ.get("USERPROFILE") or Path.home())
    roots = [home / part for part in DEFAULT_ROOTS]
    for root in roots:
        if not root.is_dir():
            continue
        for sub in sorted(root.iterdir()):
            if sub.is_dir() and (sub / "db_storage").is_dir():
                candidates.append(sub)
    return candidates


def _activity(account: Path) -> float:
    for rel in ("db_storage/message/message_0.db", "db_storage/session/session.db"):
        p = account / rel
        if p.is_file():
            try:
                return p.stat().st_mtime
            except OSError:
                continue
    return 0.0


def pick_account(accounts: list[Path], want: str | None = None) -> Path:
    if not accounts:
        raise FileNotFoundError(
            "没找到微信数据目录。请传 data_dir=...（xwechat_files\\<wxid> 或其中的 db_storage）"
        )
    if want:
        matched = [a for a in accounts if want.lower() in a.name.lower()]
        if not matched:
            raise FileNotFoundError(f"没有匹配 {want!r} 的账号，可选：{[a.name for a in accounts]}")
        return matched[0]
    return max(accounts, key=_activity)


class WeChatAccount:
    """一个微信账号的数据目录。"""

    def __init__(
        self,
        path: os.PathLike | str,
        *,
        keys: os.PathLike | str | dict[str, bytes] | None = None,
        cache_dir: os.PathLike | str | None = None,
        search_wxkit: bool = True,
    ):
        norm = _normalize_account(Path(path))
        if norm is None:
            raise FileNotFoundError(f"{path} 不是有效的微信账号目录")
        self.path = norm
        self.db_dir = norm / "db_storage"
        # 账号目录名形如 wxid_xxx_0b50 / wxid_xxx_09d6，去掉末尾四位设备后缀就是本人 wxid
        self.wxid = re.sub(r"_[0-9a-fA-F]{4}$", "", norm.name)
        self.cache_dir = Path(cache_dir) if cache_dir else default_cache_dir(self.db_dir)
        self.plain_dir = self.cache_dir / "decrypted"

        if isinstance(keys, dict):
            self.keys = KeyStore(self.db_dir, keys, cache_dir=self.cache_dir, search_wxkit=search_wxkit)
        else:
            self.keys = KeyStore(self.db_dir, cache_dir=self.cache_dir, key_file=keys, search_wxkit=search_wxkit)

    # ---- 发现

    @classmethod
    def discover(
        cls,
        data_dir: os.PathLike | str | None = None,
        wxid: str | None = None,
        **kwargs,
    ) -> "WeChatAccount":
        """不传参数就自动挑"最近活跃"的那个账号。"""
        accounts = find_accounts(data_dir)
        return cls(pick_account(accounts, wxid), **kwargs)

    @classmethod
    def list_all(cls, data_dir: os.PathLike | str | None = None) -> list[Path]:
        return find_accounts(data_dir)

    # ---- 库清单

    def list_dbs(self) -> list[str]:
        """所有加密库的相对路径（相对 db_storage，正斜杠）。"""
        rels = []
        for p in self.db_dir.rglob("*.db"):
            if not p.is_file() or p.name.endswith(("-wal", "-shm")):
                continue
            rels.append(p.relative_to(self.db_dir).as_posix())
        return sorted(rels)

    def db_path(self, rel: str) -> Path:
        return self.db_dir / str(rel).replace("\\", "/")

    def plain_path(self, rel: str) -> Path:
        return self.plain_dir / str(rel).replace("\\", "/")

    # ---- 状态

    def status(self) -> list[dict]:
        """逐个库报告：有没有密钥、密钥对不对。"""
        rows = []
        for rel in self.list_dbs():
            key = self.keys.get(rel)
            row = {"db": rel, "has_key": key is not None, "verified": False, "size": None}
            try:
                row["size"] = self.db_path(rel).stat().st_size
            except OSError:
                pass
            if key is not None:
                try:
                    row["verified"] = verify_database_key(key, self.db_path(rel))
                except (OSError, NotADatabase):
                    row["verified"] = False
            rows.append(row)
        return rows

    def ready(self) -> bool:
        """至少 message 库有可用密钥（能读新消息）。"""
        for rel in self.list_dbs():
            if "message" in rel and self.keys.verify(rel):
                return True
        return False

    # ---- 打开/解密

    def open(
        self,
        rel: str = "message/message_0.db",
        *,
        refresh: bool = True,
        use_wal: bool = True,
        progress=None,
    ) -> DecryptedDatabase:
        """打开一个库，返回可直接查询的对象。"""
        key = self.keys.get(rel)
        if key is None:
            raise PermissionError(f"{rel} 没有密钥；先运行 wxkit keys sync 或导入 keys.json")
        db = DecryptedDatabase(
            self.db_path(rel),
            key,
            self.plain_path(rel),
            use_wal=use_wal,
            refresh=refresh,
            progress=progress,
        )
        return db.ensure()

    def decrypt_all(
        self,
        out_dir: os.PathLike | str | None = None,
        *,
        only: list[str] | None = None,
        refresh: bool = True,
        progress=None,
    ) -> list[dict]:
        """批量解密到指定目录（默认 cache_dir/decrypted），返回每个库的统计。"""
        target_dir = Path(out_dir) if out_dir else self.plain_dir
        results = []
        for rel in (only or self.list_dbs()):
            key = self.keys.get(rel)
            if key is None:
                results.append({"db": rel, "ok": False, "error": "no key"})
                continue
            db = DecryptedDatabase(
                self.db_path(rel), key, target_dir / rel,
                use_wal=True, refresh=refresh, progress=progress,
            )
            try:
                stats = db.ensure().stats
                db.close()
                results.append({"db": rel, "ok": True, **stats})
            except Exception as exc:                       # noqa: BLE001 — 单库失败不影响其它库
                results.append({"db": rel, "ok": False, "error": str(exc)})
        return results

    def __repr__(self) -> str:
        return f"<WeChatAccount {self.wxid} keys={len(self.keys)}>"
