"""读某个会话最近的消息（最小可用示例）。

    python examples/quickstart.py                          # 列出会话前 10 个
    python examples/quickstart.py 不仅仅                    # 读这个会话最近 20 条
    python examples/quickstart.py 不仅仅 --limit 50
"""

from __future__ import annotations

import argparse
import hashlib
from datetime import datetime
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from wxdb import WeChatAccount
from wxdb._compat import zstd_decompress

MSG_TYPES = {1: "文本", 3: "图片", 34: "语音", 43: "视频", 47: "表情", 49: "链接/文件", 10000: "系统"}


def table_for(username: str) -> str:
    """微信把每个会话的消息放在 Msg_<md5(会话名)> 表里。"""
    return "Msg_" + hashlib.md5(username.encode()).hexdigest()


def list_sessions(acct: WeChatAccount, limit: int = 10) -> list[dict]:
    with acct.open("session/session.db") as db:
        rows = db.query_dict(
            "select username, unread_count, summary, last_timestamp from SessionTable "
            "order by last_timestamp desc limit ?",
            (limit,),
        )
    for r in rows:
        r["last_time"] = datetime.fromtimestamp(r["last_timestamp"] or 0).strftime("%m-%d %H:%M")
    return rows


def read_messages(acct: WeChatAccount, username: str, limit: int = 20) -> list[dict]:
    table = table_for(username)
    collected: list[dict] = []
    shards = [r for r in acct.list_dbs() if r.startswith("message/message_") and r.endswith(".db")]
    for shard in shards:
        with acct.open(shard) as db:
            if table not in db.tables():
                continue
            senders = {row["rowid"]: row["user_name"]
                       for row in db.query("select rowid, user_name from Name2Id")}
            for row in db.query(
                f'select local_id, local_type, create_time, real_sender_id,'
                f' message_content, compress_content from "{table}" order by create_time desc limit ?',
                (limit,),
            ):
                value = row["message_content"] if row["message_content"] is not None else row["compress_content"]
                if isinstance(value, (bytes, bytearray)):
                    value = zstd_decompress(bytes(value))
                if isinstance(value, (bytes, bytearray)):
                    value = value.decode("utf-8", "replace")
                mtype = int(row["local_type"] or 0) & 0xFFFFFFFF
                collected.append({
                    "time": datetime.fromtimestamp(row["create_time"] or 0).strftime("%m-%d %H:%M"),
                    "sender": senders.get(row["real_sender_id"], ""),
                    "type": MSG_TYPES.get(mtype, f"类型{mtype}"),
                    "text": (str(value or "")).strip().replace("\n", " ")[:80],
                })
    collected.sort(key=lambda m: m["time"])
    return collected[-limit:]


def resolve_username(acct: WeChatAccount, needle: str) -> str:
    """把"名字片段"解析成真正的 username（wxid / chatroom id）。"""
    if needle.startswith(("wxid_", "gh_", "filehelper")) or "@" in needle:
        return needle
    try:
        with acct.open("session/session.db") as db:
            for row in db.query("select username from SessionTable"):
                if needle in row["username"]:
                    return row["username"]
    except (FileNotFoundError, PermissionError):
        pass
    try:
        with acct.open("contact/contact.db") as db:
            rows = db.query_dict(
                "select username, remark, nick_name from contact "
                "where remark like ? or nick_name like ? limit 1",
                (f"%{needle}%", f"%{needle}%"),
            )
            if rows:
                return rows[0]["username"]
    except (FileNotFoundError, PermissionError):
        pass
    return needle


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("chat", nargs="?", help="会话 wxid 或名字片段；省略则列会话")
    ap.add_argument("--limit", type=int, default=20)
    ap.add_argument("--wxid", default=None, help="多账号时指定账号片段")
    args = ap.parse_args()

    acct = WeChatAccount.discover(wxid=args.wxid)
    print(f"账号 {acct.wxid}，库 {len(acct.list_dbs())} 个，密钥 {len(acct.keys)} 条\n")

    if not args.chat:
        for row in list_sessions(acct, args.limit):
            print(f"{row['last_time']}  {row['username']:<26} {row['summary'] or ''}")
        return 0

    # 名字片段 → wxid：先看会话表，再去通讯录按备注/昵称找
    msgs = read_messages(acct, resolve_username(acct, args.chat), args.limit)
    if not msgs:
        print(f"没有在 Msg 表里找到 {target} 的消息（可能是新会话，或消息都在别的分片）")
        return 1
    for m in msgs:
        print(f"{m['time']} {m['type']:<6} {m['sender']:<22} {m['text']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
