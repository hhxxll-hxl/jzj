"""命令行：python -m wxdb <accounts|status|keys|decrypt|decrypt-all|query>"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .account import WeChatAccount, find_accounts
from .database import DecryptedDatabase
from .keystore import KeyStore, find_key_files, parse_key_file


def _account(args) -> WeChatAccount:
    return WeChatAccount.discover(args.data_dir, args.wxid, keys=args.keys)


def cmd_accounts(args) -> int:
    accounts = find_accounts(args.data_dir)
    if not accounts:
        print("没找到微信数据目录（xwechat_files）。可以用 --data-dir 指定。")
        return 1
    for path in accounts:
        acct = WeChatAccount(path, keys=args.keys)
        dbs = acct.list_dbs()
        print(f"{acct.wxid:<32} 库 {len(dbs):>3} 个  密钥 {len(acct.keys):>2} 条  {path}")
    return 0


def cmd_status(args) -> int:
    acct = _account(args)
    rows = acct.status()
    ok = sum(1 for r in rows if r["verified"])
    if args.json:
        print(json.dumps({"wxid": acct.wxid, "account": str(acct.path), "dbs": rows}, ensure_ascii=False, indent=2))
        return 0 if ok else 1
    print(f"账号 {acct.wxid}")
    print(f"目录 {acct.path}")
    print(f"密钥来源 {acct.keys.sources or ['(无)']}")
    print(f"明文缓存 {acct.plain_dir}\n")
    for row in rows:
        mark = "OK " if row["verified"] else ("KEY" if row["has_key"] else "MISS")
        size = f"{row['size'] / 1024:>9.1f} KB" if row["size"] else "        -  "
        print(f"  {mark} {row['db']:<40} {size}")
    print(f"\n共 {len(rows)} 个库，{ok} 个可用")
    return 0 if ok else 1


def cmd_keys(args) -> int:
    acct = _account(args)
    if args.import_file:
        keys = parse_key_file(args.import_file)
        if not keys:
            print(f"{args.import_file} 里没有可用的 32 字节密钥")
            return 1
        acct.keys.update(keys)
        dst = acct.keys.save_cache(args.save_to)
        print(f"导入 {len(keys)} 条密钥，已写入 {dst}")
        return 0
    if not acct.keys.keys:
        print("当前没有密钥。可用的来源：")
        for path in find_key_files(args.keys):
            print(f"  {path}")
        return 1
    for rel, key in sorted(acct.keys.keys.items()):
        print(f"  {rel:<42} {key.hex()[:16]}…")
    print(f"共 {len(acct.keys)} 条")
    return 0


def cmd_decrypt(args) -> int:
    acct = _account(args)
    rel = args.db
    key = acct.keys.get(rel)
    if key is None:
        print(f"{rel} 没有密钥")
        return 1

    last_pct = {"v": -1}

    def progress(page: int, total: int) -> None:
        if args.quiet:
            return
        pct = page * 100 // max(total, 1)
        if pct >= last_pct["v"] + 5 or page == total:      # 每 5% 一行，别刷屏
            last_pct["v"] = pct
            print(f"\r解密 {page}/{total} 页 {pct:>3}%", end="", file=sys.stderr, flush=True)

    out = Path(args.out) if args.out else acct.plain_path(rel)
    db = DecryptedDatabase(acct.db_path(rel), key, out, use_wal=not args.no_wal, progress=progress)
    try:
        stats = db.decrypt()
        db.close()
    except Exception as exc:                                  # noqa: BLE001
        print(f"\n失败：{exc}")
        return 1
    if not args.quiet:
        print(file=sys.stderr)
    print(f"{rel} -> {out}")
    print(json.dumps(stats, ensure_ascii=False))
    return 0


def cmd_decrypt_all(args) -> int:
    acct = _account(args)
    results = acct.decrypt_all(args.out_dir, only=args.only, refresh=not args.no_refresh)
    failed = [r for r in results if not r["ok"]]
    for row in results:
        if row["ok"]:
            print(f"  OK   {row['db']:<40} {row['size_out'] / 1024:>9.1f} KB  页 {row['db_pages']}")
        else:
            print(f"  FAIL {row['db']:<40} {row['error']}")
    print(f"\n{len(results) - len(failed)}/{len(results)} 成功，输出目录 {args.out_dir or acct.plain_dir}")
    return 0 if not failed else 1


def cmd_query(args) -> int:
    acct = _account(args)
    db = acct.open(args.db, refresh=not args.no_refresh)
    try:
        if args.tables:
            print("\n".join(db.tables()))
            return 0
        rows = db.query_dict(args.sql) if args.json else db.query(args.sql)
        if args.json:
            print(json.dumps(rows, ensure_ascii=False, indent=2, default=str))
        else:
            for row in rows:
                print(" | ".join(str(v) for v in tuple(row)))
    finally:
        db.close()
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="wxdb", description=f"微信 4.x 本地数据库解密库 v{__version__}")
    p.add_argument("--version", action="version", version=f"wxdb {__version__}")
    p.add_argument("--data-dir", help="账号目录或 db_storage 目录；省略则自动找最近活跃的账号")
    p.add_argument("--wxid", help="账号 wxid 片段，多账号时用来挑")
    p.add_argument("--keys", help="指定密钥文件（默认自动读 wxkit 的 keys.json 和本库缓存）")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("accounts", help="列出本机所有微信账号")
    s.set_defaults(func=cmd_accounts)

    s = sub.add_parser("status", help="逐个库检查密钥是否可用")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_status)

    s = sub.add_parser("keys", help="查看或导入密钥")
    s.add_argument("--import-file", dest="import_file", help="导入 keys.json / 裸 hex 文件")
    s.add_argument("--save-to", dest="save_to", help="导入后写到的路径")
    s.set_defaults(func=cmd_keys)

    s = sub.add_parser("decrypt", help="解密一个库")
    s.add_argument("--db", required=True, help="相对 db_storage 的路径，如 session/session.db")
    s.add_argument("--out", help="输出文件名；省略则写到缓存目录")
    s.add_argument("--no-wal", action="store_true", help="不合并 -wal 里的最新帧")
    s.add_argument("--quiet", action="store_true")
    s.set_defaults(func=cmd_decrypt)

    s = sub.add_parser("decrypt-all", help="批量解密所有库")
    s.add_argument("--out-dir")
    s.add_argument("--only", nargs="+", help="只解这些（相对路径）")
    s.add_argument("--no-refresh", action="store_true", help="已解密的库没变就跳过")
    s.set_defaults(func=cmd_decrypt_all)

    s = sub.add_parser("query", help="解密并直接执行一条 SQL")
    s.add_argument("--db", default="session/session.db")
    s.add_argument("--sql", help="要执行的 SQL")
    s.add_argument("--tables", action="store_true", help="列出表名")
    s.add_argument("--json", action="store_true")
    s.add_argument("--no-refresh", action="store_true")
    s.set_defaults(func=cmd_query)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.cmd == "query" and not (args.sql or args.tables):
        print("query 需要 --sql 或 --tables")
        return 2
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
