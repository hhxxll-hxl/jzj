"""微信数据库一键解密工具（基于 wxdb 库）。

三种用法：
    python 微信解密工具.py                      # 打开图形界面
    python 微信解密工具.py --list                # 只看账号/库/密钥状态
    python 微信解密工具.py --out D:\明文 --csv --messages   # 纯命令行全流程

做的事：
    1) 找到本机微信账号（多账号可切换）
    2) 检查每个库的密钥（读 wxkit 的 keys.json / 本库缓存；可选调用 wxkit 同步一次）
    3) 把所有加密库解密成普通 SQLite，落到输出目录
    4) 可选导出「会话列表.csv」和「每个会话的消息.csv」（Excel 直接打开不乱码）

本工具只读微信目录，不写回、不发送任何消息。
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import os
import queue
import re
import subprocess
import sys
import threading
import time
import traceback
from datetime import datetime
from pathlib import Path

# ---------------------------------------------------------------- 定位 wxdb

def _ensure_wxdb() -> None:
    here = Path(__file__).resolve().parent
    for cand in (here, here.parent, here.parent.parent):
        if (cand / "wxdb" / "__init__.py").is_file():
            sys.path.insert(0, str(cand))
            return
    # 没找到本地包就指望已 pip install


_ensure_wxdb()

from wxdb import WeChatAccount                      # noqa: E402
from wxdb._compat import AES_BACKEND, zstd_decompress  # noqa: E402

MSG_TYPES = {1: "文本", 3: "图片", 34: "语音", 42: "名片", 43: "视频", 47: "表情",
             48: "位置", 49: "链接/文件", 50: "通话", 10000: "系统", 10002: "撤回"}

SAFE_CHARS = re.compile(r'[\\/:*?"<>|\r\n\t]')


def safe_name(text: str, limit: int = 60) -> str:
    cleaned = SAFE_CHARS.sub("_", text or "").strip(" .")
    return (cleaned or "未命名")[:limit]


def default_out_dir() -> Path:
    desktop = Path(os.environ.get("USERPROFILE", Path.home())) / "Desktop"
    return desktop / "微信明文数据库"


def find_wxkit() -> Path | None:
    """找取密钥的工具（只用来提示/一键同步，不是解密必需）。"""
    cands = [
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "wxkit" / "wxkit.exe",
        Path(os.environ.get("TEMP", "")) / "wxkit_test" / "wxkit.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "wxkit" / "wxkit.exe",
    ]
    for p in cands:
        if p.is_file():
            return p
    return None


def sync_keys(log=print) -> bool:
    exe = find_wxkit()
    if not exe:
        log("没找到 wxkit.exe，无法自动同步密钥。")
        return False
    log(f"调用 {exe} keys sync …（微信需要登录并保持运行）")
    try:
        proc = subprocess.run([str(exe), "keys", "sync", "--no-interactive"],
                              capture_output=True, text=True, timeout=180)
        tail = (proc.stdout or proc.stderr or "").strip().splitlines()[-3:]
        for line in tail:
            log("  " + line)
        return proc.returncode == 0
    except Exception as exc:                              # noqa: BLE001
        log(f"同步失败：{exc}")
        return False


# ---------------------------------------------------------------- 核心流程

def list_accounts() -> list[Path]:
    return WeChatAccount.list_all()


def db_status(acct: WeChatAccount) -> list[dict]:
    return acct.status()


def decrypt_all(acct: WeChatAccount, out_dir: Path, log=print, progress=None) -> dict:
    """把所有库解密到 out_dir，返回 {成功, 失败, 总数, 合计字节}。"""
    rows = acct.status()
    total = len(rows)
    done = ok = failed = 0
    bytes_out = 0
    for i, row in enumerate(rows, 1):
        rel = row["db"]
        if not row["verified"]:
            failed += 1
            log(f"[跳过] {rel} —— 没有可用密钥")
            continue
        try:
            key = acct.keys.get(rel)
            from wxdb.database import DecryptedDatabase
            db = DecryptedDatabase(acct.db_path(rel), key, out_dir / rel, refresh=True)
            stats = db.decrypt()
            db.close()
            bytes_out += stats.get("size_out", 0)
            ok += 1
            log(f"[OK]   {rel:<40} {stats.get('size_out', 0) / 1024:>9.1f} KB  {stats.get('db_pages')} 页")
        except Exception as exc:                          # noqa: BLE001
            failed += 1
            log(f"[失败] {rel} —— {exc}")
        done += 1
        if progress:
            progress(done, total)
    return {"ok": ok, "failed": failed, "total": total, "bytes": bytes_out}


def read_sessions(acct: WeChatAccount) -> list[dict]:
    with acct.open("session/session.db") as db:
        rows = db.query_dict(
            "select username, unread_count, summary, last_timestamp, sort_timestamp "
            "from SessionTable order by sort_timestamp desc"
        )
    return rows


def contact_names(acct: WeChatAccount) -> dict[str, str]:
    """username -> 显示名（备注优先，其次昵称）。"""
    names: dict[str, str] = {}
    try:
        with acct.open("contact/contact.db") as db:
            for row in db.query("select username, remark, nick_name from contact"):
                label = (row["remark"] or "").strip() or (row["nick_name"] or "").strip()
                if label:
                    names[row["username"]] = label
    except Exception:                                     # noqa: BLE001 — 通讯录读不到不影响
        pass
    return names


def export_sessions_csv(acct: WeChatAccount, out_path: Path) -> int:
    sessions = read_sessions(acct)
    names = contact_names(acct)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["会话wxid", "显示名", "最后时间", "未读数", "最后一条"])
        for row in sessions:
            ts = row["last_timestamp"] or 0
            when = datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M") if ts else ""
            writer.writerow([
                row["username"],
                names.get(row["username"], ""),
                when,
                row["unread_count"],
                (row["summary"] or "").replace("\n", " "),
            ])
    return len(sessions)


def msg_table(username: str) -> str:
    return "Msg_" + hashlib.md5(username.encode()).hexdigest()


def render_content(mtype: int, text: str) -> str:
    """把 XML 气泡变成人能读的一行。"""
    text = (text or "").strip()
    if mtype == 1:
        return text
    if mtype == 49:                                   # appmsg：链接/文件/拍一拍/小程序…
        m = re.search(r"<title>(.*?)</title>", text, re.S)
        title = m.group(1).strip() if m else ""
        if "拍了拍" in title:
            return f"[拍一拍] {title}"
        return f"[链接/文件] {title}" if title else "[链接/文件]"
    if mtype in (10000, 10002):                       # 系统提示 / 撤回
        m = re.search(r"<content>(.*?)</content>", text, re.S)
        body = m.group(1).strip() if m else text
        return f"[系统] {body[:120]}"
    if mtype == 50:                                   # 语音通话
        m = re.search(r"<msg>(.*?)</msg>", text, re.S)
        body = (m.group(1) if m else text).replace("<![CDATA[", "").replace("]]>", "")
        return f"[通话] {body.strip()[:60]}"
    label = MSG_TYPES.get(mtype, f"类型{mtype}")
    if mtype in (3, 34, 43, 47, 48, 42, 51):
        return f"[{label}]"
    return f"[{label}] {text[:200]}" if text else f"[{label}]"


def export_messages(acct: WeChatAccount, out_dir: Path, log=print, progress=None, limit=None) -> dict:
    """每个会话一个 CSV。只导出真实存在的 Msg 表。"""
    sessions = read_sessions(acct)
    names = contact_names(acct)
    msg_dir = out_dir / "消息"
    msg_dir.mkdir(parents=True, exist_ok=True)

    shards = [r for r in acct.list_dbs() if re.match(r"message/message_\d+\.db$", r)]
    opened = []
    table_index: dict[str, str] = {}          # 表名 -> 分片
    try:
        for shard in shards:
            db = acct.open(shard, refresh=False)
            opened.append(db)
            for t in db.tables():
                if t.startswith("Msg_"):
                    table_index[t] = shard

        written = empty = 0
        total_rows = 0
        for i, sess in enumerate(sessions, 1):
            username = sess["username"]
            table = msg_table(username)
            shard = table_index.get(table)
            label = names.get(username) or username
            if not shard:
                empty += 1
            else:
                db = next(d for d in opened if str(d.src).endswith(Path(shard).name))
                senders = {row["rowid"]: row["user_name"]
                           for row in db.query("select rowid, user_name from Name2Id")}
                sql = (f'select local_id, local_type, create_time, real_sender_id,'
                       f' message_content, compress_content from "{table}" order by create_time')
                if limit:
                    sql += f" limit {int(limit)}"
                path = msg_dir / f"{safe_name(label)}__{safe_name(username, 40)}.csv"
                rows_out = 0
                with open(path, "w", encoding="utf-8-sig", newline="") as fh:
                    writer = csv.writer(fh)
                    writer.writerow(["时间", "类型", "发送者", "内容"])
                    for row in db.query(sql):
                        value = row["message_content"] if row["message_content"] is not None else row["compress_content"]
                        if isinstance(value, (bytes, bytearray)):
                            try:
                                value = zstd_decompress(bytes(value))
                            except Exception:             # noqa: BLE001
                                value = bytes(value)
                        if isinstance(value, (bytes, bytearray)):
                            value = value.decode("utf-8", "replace")
                        text = str(value or "")
                        is_group = username.endswith("@chatroom")
                        sender = senders.get(row["real_sender_id"], "")
                        if is_group and sender and text.startswith(sender + ":"):
                            text = text.split("\n", 1)[1] if "\n" in text else ""
                        text = text.strip().replace("\r", "")
                        mtype = int(row["local_type"] or 0) & 0xFFFFFFFF
                        text = render_content(mtype, text)
                        ts = row["create_time"] or 0
                        writer.writerow([
                            datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S") if ts else "",
                            MSG_TYPES.get(mtype, f"类型{mtype}"),
                            "我" if sender == acct.wxid else (names.get(sender, sender) if is_group else label),
                            text,
                        ])
                        rows_out += 1
                written += 1
                total_rows += rows_out
                log(f"  {label:<24} {rows_out:>6} 条")
            if progress:
                progress(i, len(sessions))
        return {"sessions_written": written, "sessions_empty": empty, "rows": total_rows}
    finally:
        for db in opened:
            db.close()


def run_all(acct: WeChatAccount, out_dir: Path, *, csv_sessions: bool, messages: bool, log=print) -> None:
    log(f"账号 {acct.wxid}  目录 {acct.path}")
    log(f"输出 {out_dir}")
    log("-" * 60)
    res = decrypt_all(acct, out_dir, log=log)
    log("-" * 60)
    log(f"解密完成：{res['ok']}/{res['total']} 个库，合计 {res['bytes'] / 1024 / 1024:.1f} MB")
    if csv_sessions:
        n = export_sessions_csv(acct, out_dir / "会话列表.csv")
        log(f"会话列表.csv 已写出（{n} 个会话）")
    if messages:
        log("开始导出消息（会话多时需要一会儿）…")
        info = export_messages(acct, out_dir, log=log)
        log(f"消息导出完成：{info['sessions_written']} 个会话 / {info['rows']} 条，"
            f"{info['sessions_empty']} 个会话没有消息表")


# ---------------------------------------------------------------- CLI

def cli(args) -> int:
    accounts = list_accounts()
    if not accounts:
        print("没找到微信数据目录，可用 --data-dir 指定。")
        return 1
    acct = WeChatAccount.discover(args.data_dir, args.wxid)

    if args.sync_keys:
        sync_keys()

    if args.list:
        rows = db_status(acct)
        ok = sum(1 for r in rows if r["verified"])
        print(f"账号 {acct.wxid}")
        print(f"目录 {acct.path}")
        print(f"密钥 {len(acct.keys)} 条，来源 {acct.keys.sources or ['(无)']}")
        print(f"可用 {ok}/{len(rows)} 个库\n")
        for r in rows:
            mark = "OK " if r["verified"] else ("KEY" if r["has_key"] else "MISS")
            print(f"  {mark} {r['db']:<42} {(r['size'] or 0) / 1024:>9.1f} KB")
        return 0 if ok else 2

    out = Path(args.out) if args.out else default_out_dir() / safe_name(acct.wxid)
    run_all(acct, out, csv_sessions=args.csv, messages=args.messages)
    return 0


# ---------------------------------------------------------------- GUI

def launch_gui() -> int:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    from wxdb.database import DecryptedDatabase  # noqa: E402

    root = tk.Tk()
    root.title("微信数据库解密工具  ·  wxdb")
    width, height = 980, 700
    root.update_idletasks()
    x = max(0, (root.winfo_screenwidth() - width) // 2)
    y = max(0, (root.winfo_screenheight() - height) // 3)
    root.geometry(f"{width}x{height}+{x}+{y}")
    root.minsize(860, 620)

    state = {"acct": None, "rows": [], "running": False}
    log_q: queue.Queue[str] = queue.Queue()

    # 顶部
    top = ttk.Frame(root, padding=(12, 10, 12, 4))
    top.pack(fill="x")
    ttk.Label(top, text="账号").pack(side="left")
    account_var = tk.StringVar()
    account_box = ttk.Combobox(top, textvariable=account_var, width=46, state="readonly")
    account_box.pack(side="left", padx=6)
    ttk.Button(top, text="刷新", command=lambda: reload_accounts(True)).pack(side="left")
    ttk.Button(top, text="同步密钥", command=lambda: start_thread(do_sync_keys)).pack(side="left", padx=6)

    info = tk.StringVar(value="正在检查…")
    ttk.Label(top, textvariable=info, foreground="#0a4").pack(side="left", padx=10)

    # 库列表
    wrap = ttk.Frame(root, padding=(12, 4))
    wrap.pack(fill="both", expand=True)
    cols = ("db", "size", "status")
    tree = ttk.Treeview(wrap, columns=cols, show="headings", height=12)
    for col, text, width in (("db", "库文件", 420), ("size", "大小", 110), ("status", "密钥状态", 110)):
        tree.heading(col, text=text)
        tree.column(col, width=width, anchor="w" if col == "db" else "center")
    vsb = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=vsb.set)
    tree.pack(side="left", fill="both", expand=True)
    vsb.pack(side="right", fill="y")
    tree.tag_configure("ok", foreground="#0a4")
    tree.tag_configure("bad", foreground="#c00")

    # 选项
    opt = ttk.Frame(root, padding=(12, 6))
    opt.pack(fill="x")
    out_var = tk.StringVar(value=str(default_out_dir()))
    ttk.Label(opt, text="输出目录").pack(side="left")
    ttk.Entry(opt, textvariable=out_var, width=62).pack(side="left", padx=6)
    ttk.Button(opt, text="选择…", command=lambda: choose_dir()).pack(side="left")
    csv_var = tk.BooleanVar(value=True)
    msg_var = tk.BooleanVar(value=False)
    ttk.Checkbutton(opt, text="导出会话列表 CSV", variable=csv_var).pack(side="left", padx=(12, 4))
    ttk.Checkbutton(opt, text="导出每个会话的消息", variable=msg_var).pack(side="left")

    # 进度 + 按钮
    bar = ttk.Frame(root, padding=(12, 4))
    bar.pack(fill="x")
    prog = ttk.Progressbar(bar, mode="determinate", maximum=100)
    prog.pack(side="left", fill="x", expand=True)
    run_btn = ttk.Button(bar, text="开始解密", width=14, command=lambda: start_thread(do_decrypt))
    run_btn.pack(side="left", padx=(8, 0))
    open_btn = ttk.Button(bar, text="打开输出目录", width=14, command=lambda: open_out())
    open_btn.pack(side="left", padx=6)

    # 日志
    log_frame = ttk.Frame(root, padding=(12, 4, 12, 10))
    log_frame.pack(fill="both")
    log_text = tk.Text(log_frame, height=12, wrap="none", font=("Consolas", 9))
    log_vsb = ttk.Scrollbar(log_frame, orient="vertical", command=log_text.yview)
    log_text.configure(yscrollcommand=log_vsb.set)
    log_text.pack(side="left", fill="both", expand=True)
    log_vsb.pack(side="right", fill="y")

    def log(msg: str) -> None:
        log_q.put(str(msg))

    def pump() -> None:
        try:
            while True:
                line = log_q.get_nowait()
                log_text.insert("end", line + "\n")
                log_text.see("end")
        except queue.Empty:
            pass
        root.after(120, pump)

    def start_thread(fn) -> None:
        if state["running"]:
            messagebox.showinfo("请稍等", "当前任务还没结束")
            return
        state["running"] = True
        run_btn.configure(state="disabled")
        threading.Thread(target=lambda: guard(fn), daemon=True).start()

    def guard(fn) -> None:
        try:
            fn()
        except Exception:                                  # noqa: BLE001
            log(traceback.format_exc().strip().splitlines()[-1])
        finally:
            state["running"] = False
            root.after(0, lambda: run_btn.configure(state="normal"))

    def choose_dir() -> None:
        picked = filedialog.askdirectory(initialdir=out_var.get() or str(Path.home()))
        if picked:
            out_var.set(picked)

    def open_out() -> None:
        p = Path(out_var.get())
        if p.is_dir():
            os.startfile(str(p))                          # noqa: S606 — 本地工具，打开资源管理器
        else:
            messagebox.showinfo("还没有输出", f"{p} 还不存在")

    def reload_accounts(refresh_status: bool = False) -> None:
        accounts = list_accounts()
        if not accounts:
            info.set("没找到微信数据目录")
            return
        labels = [a.name for a in accounts]
        account_box["values"] = labels
        if not account_var.get() or account_var.get() not in labels:
            account_var.set(labels[0])
        state["acct"] = WeChatAccount(accounts[labels.index(account_var.get())])
        state["rows"] = []
        tree.delete(*tree.get_children())
        info.set(f"{state['acct'].wxid} · 正在读密钥…")
        start_thread(load_status)

    def load_status() -> None:
        acct = state["acct"]
        rows = db_status(acct)
        state["rows"] = rows
        root.after(0, lambda: render(rows, acct))

    def render(rows, acct) -> None:
        tree.delete(*tree.get_children())
        ok = 0
        for r in rows:
            tag = "ok" if r["verified"] else "bad"
            mark = "可用" if r["verified"] else ("有密钥但校验失败" if r["has_key"] else "缺密钥")
            tree.insert("", "end", values=(r["db"], f"{(r['size'] or 0) / 1024:.1f} KB", mark), tags=(tag,))
            ok += 1 if r["verified"] else 0
        info.set(f"{acct.wxid} · 密钥 {len(acct.keys)} 条 · 可用 {ok}/{len(rows)}")
        log(f"账号 {acct.wxid}：{len(rows)} 个库，{ok} 个可用")

    def do_sync_keys() -> None:
        if sync_keys(log):
            reload_accounts()

    def do_decrypt() -> None:
        acct = state["acct"]
        if not acct:
            log("没有选中的账号")
            return
        out = Path(out_var.get()).expanduser()
        out.mkdir(parents=True, exist_ok=True)
        prog["value"] = 0

        def tick(done: int, total: int) -> None:
            pct = done * 100 / max(total, 1)
            root.after(0, lambda: prog.configure(value=pct))

        log("=" * 60)
        res = decrypt_all(acct, out, log=log, progress=tick)
        log(f"解密 {res['ok']}/{res['total']} 个库，合计 {res['bytes'] / 1024 / 1024:.1f} MB")
        root.after(0, lambda: prog.configure(value=100))
        if csv_var.get():
            n = export_sessions_csv(acct, out / "会话列表.csv")
            log(f"会话列表.csv：{n} 个会话")
        if msg_var.get():
            export_messages(acct, out, log=log)
        log("全部完成。")

    account_box.bind("<<ComboboxSelected>>", lambda _e: reload_accounts())
    pump()
    reload_accounts()
    root.mainloop()
    return 0


# ---------------------------------------------------------------- 入口

def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="微信数据库一键解密（基于 wxdb）")
    ap.add_argument("--data-dir", help="账号目录或 db_storage")
    ap.add_argument("--wxid", help="多账号时指定")
    ap.add_argument("--out", help=f"输出目录（默认 {default_out_dir()}\\<账号>）")
    ap.add_argument("--list", action="store_true", help="只列出库与密钥状态")
    ap.add_argument("--csv", action="store_true", help="导出会话列表 CSV")
    ap.add_argument("--messages", action="store_true", help="导出每个会话的消息 CSV")
    ap.add_argument("--sync-keys", dest="sync_keys", action="store_true", help="先调用 wxkit 同步密钥")
    ap.add_argument("--cli", action="store_true", help="强制命令行模式（默认打开界面）")
    ap.add_argument("--gui", action="store_true", help="强制打开图形界面")
    return ap


def main() -> int:
    args = build_parser().parse_args()
    if AES_BACKEND is None:
        print("缺少 AES 后端，请先执行：pip install cryptography")
        return 1
    if args.list or args.csv or args.messages or args.sync_keys or args.out:
        return cli(args)
    if args.gui or not args.cli:
        try:
            return launch_gui()
        except Exception as exc:                          # noqa: BLE001 — 没有图形环境就退回命令行
            print(f"界面启动失败：{exc}")
            print("可以换一个 Python（例如 pythoncore 完整安装版）再试，或直接用 --cli 模式。\n")
            args.list = True
            return cli(args)
    return cli(args)


if __name__ == "__main__":
    raise SystemExit(main())
