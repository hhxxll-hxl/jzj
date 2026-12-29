"""wxdb —— 微信 4.x（Windows）本地数据库解密库。

    from wxdb import WeChatAccount

    acct = WeChatAccount.discover()                 # 自动找最近活跃的账号
    print(acct.status())                            # 每个库的密钥状态
    db = acct.open("session/session.db")            # 解密 + 打开
    print(db.query("select * from session limit 3"))
    db.close()

命令行：

    python -m wxdb status
    python -m wxdb decrypt --db session/session.db --out ./plain.db
    python -m wxdb query --db session/session.db --sql "select count(*) from session"
    python -m wxdb decrypt-all --out-dir ./plain
"""

from __future__ import annotations

__version__ = "0.1.0"

from .account import WeChatAccount, find_accounts, pick_account
from .crypto import (
    KeyMismatch,
    NotADatabase,
    decrypt_database_bytes,
    decrypt_database_file,
    decrypt_page,
    derive_mac_key,
    verify_database_key,
    verify_key,
)
from .database import DecryptedDatabase
from .keystore import KeyStore, parse_key_file

__all__ = [
    "__version__",
    "WeChatAccount",
    "DecryptedDatabase",
    "KeyStore",
    "find_accounts",
    "pick_account",
    "parse_key_file",
    "decrypt_database_file",
    "decrypt_database_bytes",
    "decrypt_page",
    "derive_mac_key",
    "verify_key",
    "verify_database_key",
    "KeyMismatch",
    "NotADatabase",
]
