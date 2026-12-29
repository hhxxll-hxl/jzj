"""密钥管理：读 wxkit 生成的 keys.json、按库/salt 找密钥、校验、缓存。

微信 4.x 每个库有独立密钥（且带自己的 salt），所以库按"相对路径名"索引，
同时维护 salt -> key 的映射：路径对不上时还能用 salt 兜底匹配。
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from ._compat import read_bytes_shared
from .crypto import IV_SIZE, KEY_SIZE, verify_database_key

WILDCARD = "*"


def parse_key_file(path: os.PathLike | str) -> dict[str, bytes]:
    """解析密钥文件，兼容几种常见格式：

    {"keys": {"message/message_0.db": {"key_hex": ..., "salt_hex": ...}}}   # wxkit
    {"message/message_0.db": "64位hex"}                                     # 简写
    ["64位hex", ...]                                                        # 裸列表
    """
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))

    def hex_to_key(value) -> bytes | None:
        if isinstance(value, dict):
            value = value.get("key_hex") or value.get("key") or value.get("enc_key")
        if not isinstance(value, str):
            return None
        text = value.strip().lower()
        if text.startswith("x'"):
            text = text[2:]
        text = text.strip("'")
        if text.startswith("0x"):
            text = text[2:]
        try:
            raw = bytes.fromhex(text)
        except ValueError:
            return None
        return raw if len(raw) == KEY_SIZE else None

    out: dict[str, bytes] = {}
    if isinstance(data, dict) and isinstance(data.get("keys"), dict):
        for rel, value in data["keys"].items():
            key = hex_to_key(value)
            if key:
                out[str(rel).replace("\\", "/")] = key
    elif isinstance(data, dict):
        for rel, value in data.items():
            if str(rel).startswith("_"):
                continue
            key = hex_to_key(value)
            if key:
                out[str(rel).replace("\\", "/")] = key
    elif isinstance(data, list):
        for value in data:
            key = hex_to_key(value)
            if key:
                out[WILDCARD] = key
    return out


def collect_salts(path: os.PathLike | str) -> dict[bytes, bytes]:
    """从 wxkit 格式的 keys.json 里取 salt -> key 映射。"""
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    pairs: dict[bytes, bytes] = {}
    keys = data.get("keys") if isinstance(data, dict) else None
    if not isinstance(keys, dict):
        return pairs
    for value in keys.values():
        if not isinstance(value, dict):
            continue
        salt_hex, key_hex = value.get("salt_hex"), value.get("key_hex")
        if not (salt_hex and key_hex):
            continue
        try:
            salt = bytes.fromhex(salt_hex)
            key = bytes.fromhex(key_hex)
        except ValueError:
            continue
        if len(salt) == IV_SIZE and len(key) == KEY_SIZE:
            pairs[salt] = key
    return pairs


def find_key_files(explicit: os.PathLike | str | None = None, *, search_wxkit: bool = True) -> list[Path]:
    """按优先级找密钥文件：显式指定 > 环境变量 WXDB_KEYS > wxkit 的账号缓存 > 本库默认缓存。"""
    cands: list[Path] = []
    if explicit:
        cands.append(Path(explicit))
    env = os.environ.get("WXDB_KEYS")
    if env:
        cands.append(Path(env))
    if search_wxkit:
        wxkit = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "wxkit" / "accounts"
        if wxkit.is_dir():
            cands += sorted(wxkit.glob("*/keys.json"))
    return [p for p in cands if p.is_file()]


def default_cache_dir(db_dir: os.PathLike | str) -> Path:
    """默认把明文和密钥缓存放在 <LOCALAPPDATA>/wxdb/<账号目录名>/。"""
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home())
    return base / "wxdb" / Path(db_dir).parent.name


class KeyStore:
    """一个账号的密钥集合。"""

    def __init__(
        self,
        db_dir: os.PathLike | str,
        keys: dict[str, bytes] | None = None,
        *,
        cache_dir: os.PathLike | str | None = None,
        key_file: os.PathLike | str | None = None,
        search_wxkit: bool = True,
    ):
        self.db_dir = Path(db_dir)
        self.cache_dir = Path(cache_dir) if cache_dir else default_cache_dir(self.db_dir)
        self.keys: dict[str, bytes] = {}
        self.salt_keys: dict[bytes, bytes] = {}
        self.sources: list[str] = []

        if keys:
            self.update(keys)

        for path in find_key_files(key_file, search_wxkit=search_wxkit):
            try:
                parsed = parse_key_file(path)
                salts = collect_salts(path)
            except (OSError, ValueError):
                continue
            if parsed:
                self.update(parsed)
                self.salt_keys.update(salts)
                self.sources.append(str(path))

        cache_file = self.cache_dir / "keys.json"
        if cache_file.is_file():
            try:
                self.update(parse_key_file(cache_file))
                self.salt_keys.update(collect_salts(cache_file))
                self.sources.append(str(cache_file))
            except (OSError, ValueError):
                pass

    # ---- 增删查

    def update(self, keys: dict[str, bytes]) -> None:
        for rel, key in keys.items():
            if len(key) == KEY_SIZE:
                self.keys[str(rel).replace("\\", "/")] = key

    def __contains__(self, rel: str) -> bool:
        return self.get(rel) is not None

    def __len__(self) -> int:
        return len(self.keys)

    def get(self, rel: str) -> bytes | None:
        """按相对路径取密钥；拿不到就用库首页的 salt 去匹配。"""
        rel = str(rel).replace("\\", "/")
        if rel in self.keys:
            return self.keys[rel]
        if WILDCARD in self.keys:
            return self.keys[WILDCARD]
        path = self.db_dir / rel
        if not path.is_file():
            return None
        try:
            salt = read_bytes_shared(path)[:IV_SIZE]
        except OSError:
            return None
        key = self.salt_keys.get(salt)
        if key:
            self.keys[rel] = key          # 记住，下次直接命
            return key
        return None

    def resolve_all(self, rels: list[str]) -> dict[str, bytes | None]:
        return {rel: self.get(rel) for rel in rels}

    def verify(self, rel: str) -> bool:
        key = self.get(rel)
        path = self.db_dir / str(rel).replace("\\", "/")
        if not key or not path.is_file():
            return False
        return verify_database_key(key, path)

    # ---- 缓存

    def save_cache(self, path: os.PathLike | str | None = None) -> Path:
        dst = Path(path) if path else self.cache_dir / "keys.json"
        dst.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": 1,
            "keys": {rel: {"key_hex": key.hex(), "mode": "raw"} for rel, key in self.keys.items()},
        }
        dst.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return dst

    def summary(self) -> dict:
        return {"count": len(self.keys), "sources": list(self.sources), "cache_dir": str(self.cache_dir)}
