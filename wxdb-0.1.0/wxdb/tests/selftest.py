"""wxdb 最小自测：对一个真实账号跑通 状态 → 解密 → 查询。

用法（任何装好 cryptography 的 Python 都能跑）：

    python tests/selftest.py                 # 自动挑本机最近活跃的账号
    python tests/selftest.py --wxid rqrybujh # 指定账号
    python tests/selftest.py --db session/session.db

不依赖 pytest，退出码 0 = 通过。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from wxdb import WeChatAccount, decrypt_database_bytes, verify_key   # noqa: E402
from wxdb._compat import AES_BACKEND, read_bytes_shared              # noqa: E402


def check_crypto_roundtrip(account: WeChatAccount, rel: str) -> bool:
    """用首页 HMAC 校验密钥，并对整库解密一次，确认能解析出 SQLite 头。"""
    key = account.keys.get(rel)
    if key is None:
        print(f"[SKIP] {rel} 没有密钥")
        return False
    data = read_bytes_shared(account.db_path(rel))
    if not verify_key(key, data[:4096]):
        print(f"[FAIL] {rel} 密钥校验不通过")
        return False
    plain, stats = decrypt_database_bytes(data, key)
    if not plain.startswith(b"SQLite format 3\x00"):
        print(f"[FAIL] {rel} 解出的明文不是 SQLite")
        return False
    print(f"[OK]   {rel} 校验通过，{stats['db_pages']} 页，WAL 补 {stats['wal_applied']} 帧")
    return True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--wxid", default=None)
    ap.add_argument("--data-dir", default=None)
    ap.add_argument("--db", default="session/session.db")
    args = ap.parse_args()

    print(f"AES 后端：{AES_BACKEND or '缺失'}")
    acct = WeChatAccount.discover(args.data_dir, args.wxid)
    print(f"账号：{acct.wxid}  目录：{acct.path}")
    print(f"库 {len(acct.list_dbs())} 个，密钥 {len(acct.keys)} 条，来源 {acct.keys.sources or ['(无)']}\n")

    rows = acct.status()
    ok = sum(1 for r in rows if r["verified"])
    print(f"密钥校验：{ok}/{len(rows)} 个库可用")

    if not check_crypto_roundtrip(acct, args.db):
        return 1

    db = acct.open(args.db)
    try:
        tables = db.tables()
        print(f"打开成功：{db.plain_path}（{db.stats.get('db_pages')} 页）")
        print(f"表：{', '.join(tables[:8])}{' …' if len(tables) > 8 else ''}")
        if tables:
            print(f"{tables[0]} 行数：{db.count(tables[0])}")
    finally:
        db.close()
    print("\n自测通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
