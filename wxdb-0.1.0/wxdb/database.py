"""把"加密库 + 密钥"变成一个可以直接查询的 sqlite3 连接。"""

from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path
from typing import Any, Callable, Sequence

from .crypto import decrypt_database_file


def _fingerprint(path: Path) -> dict:
    try:
        st = path.stat()
    except OSError:
        return {}
    return {"mtime_ns": st.st_mtime_ns, "size": st.st_size}


class DecryptedDatabase:
    """一个加密库 → 一个只读 sqlite3 连接。

    用法：
        db = DecryptedDatabase(acct.db_dir / "session/session.db", key, "/tmp/session.db")
        db.ensure()
        print(db.query("select count(*) from session"))
        db.close()

    明文落盘后会被缓存（默认 <cache_dir>/decrypted/<相对路径>），
    源库 mtime/size 变了才会重新解密，所以可以长期挂在进程里跟随微信更新。
    """

    def __init__(
        self,
        src: str | Path,
        key: bytes,
        plain_path: str | Path,
        *,
        use_wal: bool = True,
        refresh: bool = True,
        min_refresh_interval: float = 1.0,
        progress: Callable[[int, int], None] | None = None,
    ):
        self.src = Path(src)
        self.key = key
        self.plain_path = Path(plain_path)
        self.use_wal = use_wal
        self.refresh = refresh
        self.min_refresh_interval = min_refresh_interval
        self.progress = progress
        self.meta_path = self.plain_path.with_name(self.plain_path.name + ".meta.json")
        self.stats: dict = {}
        self._conn: sqlite3.Connection | None = None
        self._checked_at = 0.0
        self._fp: dict = {}

    # ---- 解密/刷新

    def is_stale(self) -> bool:
        """明文不存在，或者源库自上次解密后变过。"""
        if not self.plain_path.is_file():
            return True
        if not self.refresh:
            return False
        current = _fingerprint(self.src)
        if not current:
            return False
        try:
            saved = json.loads(self.meta_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return True
        return saved.get("source") != current

    def decrypt(self) -> dict:
        self.plain_path.parent.mkdir(parents=True, exist_ok=True)
        self.stats = decrypt_database_file(
            self.src, self.plain_path, self.key, use_wal=self.use_wal, progress=self.progress
        )
        self._fp = _fingerprint(self.src)
        self.meta_path.write_text(
            json.dumps({"source": self._fp, "stats": self.stats, "decrypted_at": time.time()},
                       ensure_ascii=False, indent=1),
            encoding="utf-8",
        )
        self._close_conn()
        return self.stats

    def ensure(self) -> "DecryptedDatabase":
        """需要时才（重新）解密。调用是廉价的，可以每次查询前调。"""
        now = time.time()
        if self._conn is not None and now - self._checked_at < self.min_refresh_interval:
            return self
        self._checked_at = now
        if self.is_stale():
            self.decrypt()
        elif not self.stats:
            try:                       # 命中缓存时把上次的统计读回来，调用方拿到的信息一致
                self.stats = json.loads(self.meta_path.read_text(encoding="utf-8")).get("stats", {})
            except (OSError, ValueError):
                self.stats = {}
        return self

    # ---- 查询

    def connect(self) -> sqlite3.Connection:
        if self._conn is None:
            self.ensure()
            if not self.plain_path.is_file():
                raise FileNotFoundError(f"明文库没有生成：{self.plain_path}")
            uri = self.plain_path.resolve().as_uri() + "?mode=ro"
            self._conn = sqlite3.connect(uri, uri=True, timeout=10)
            self._conn.row_factory = sqlite3.Row
        return self._conn

    def query(self, sql: str, params: Sequence[Any] | None = None) -> list[sqlite3.Row]:
        return self.connect().execute(sql, params or ()).fetchall()

    def query_dict(self, sql: str, params: Sequence[Any] | None = None) -> list[dict]:
        return [dict(row) for row in self.query(sql, params)]

    def tables(self) -> list[str]:
        return [r[0] for r in self.query("select name from sqlite_master where type='table' order by name")]

    def columns(self, table: str) -> list[str]:
        return [r["name"] for r in self.query(f'pragma table_info("{table}")')]

    def count(self, table: str) -> int:
        return int(self.query(f'select count(*) from "{table}"')[0][0])

    # ---- 收尾

    def _close_conn(self) -> None:
        if self._conn is not None:
            try:
                self._conn.close()
            finally:
                self._conn = None

    def close(self) -> None:
        self._close_conn()

    def __enter__(self) -> "DecryptedDatabase":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def __repr__(self) -> str:
        return f"<DecryptedDatabase {self.src.name} plain={self.plain_path.name}>"
