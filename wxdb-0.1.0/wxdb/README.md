# wxdb

微信 4.x（Windows）本地数据库**解密库**。把加密的 `db_storage/*.db` 变成普通 SQLite，
再用标准 `sqlite3` 查。只做解密和读取，不写微信目录、不改任何数据。

- 纯离线，不联网、不需要注入微信进程
- 微信**正在运行**也能读（共享读打开，不会报"being used by another process"）
- 支持合并 `-wal` 里的最新帧；支持 WCDB 列级 zstd 解压
- 明文落盘后按 `mtime + size` 缓存，源库一变才重新解密，适合长期挂在进程里
- 一个包 + 一个 CLI，不依赖 torch / 模型 / OCR

## 安装

```bash
pip install cryptography            # 必需（AES 后端）
pip install zstandard               # 可选，消息正文是 zstd 压缩时要用
```

把 `wxdb/` 目录放到你的项目里即可 import；也可以 `pip install -e .` 装成包（带 `wxdb` 命令）。

## 三步上手

```python
from wxdb import WeChatAccount

acct = WeChatAccount.discover()          # 自动挑最近活跃的账号
db = acct.open("session/session.db")     # 首次调用会解密，之后走缓存
print(db.query("select count(*) from SessionTable"))
db.close()
```

输出真的能查到东西：

```
账号 wxid_rqrybujh7o5n12，库 20 个，密钥 20 条
184
```

读聊天内容（会话表 → `Msg_<md5(会话名)>` 表）：

```bash
python examples/quickstart.py                 # 列最近 10 个会话
python examples/quickstart.py 吕李玲 --limit 8 # 按备注名读最近 8 条
```

## 命令行

```bash
python -m wxdb accounts                 # 本机有哪些微信号
python -m wxdb status                   # 每个库：有密钥？校验通过？
python -m wxdb status --json            # 给脚本用
python -m wxdb keys --import keys.json  # 导入密钥并写进缓存
python -m wxdb decrypt --db message/message_0.db --out ./plain.db
python -m wxdb decrypt-all              # 全部解密到缓存目录
python -m wxdb query --db session/session.db --sql "select count(*) from SessionTable"
python -m wxdb query --db message/message_0.db --tables
```

自测（跑通校验 → 解密 → 打开）：

```bash
python tests/selftest.py
```

## 密钥从哪来

这个库**不负责取密钥**（那是另一件事），只负责"拿到密钥之后把它用好"。支持的来源按优先级：

1. `--keys` 参数或 `WXDB_KEYS` 环境变量指定的 json
2. `%LOCALAPPDATA%\wxkit\accounts\*\keys.json`（[wxkit](https://github.com/liusheng22/wxkit) 跑 `wxkit keys sync` 生成的）
3. `%LOCALAPPDATA%\wxdb\<账号>\keys.json`（本库自己的缓存）

支持三种 json 写法：`{"keys": {相对路径: {"key_hex": ...}}}`（wxkit 格式）、`{相对路径: "64位hex"}`、裸 hex 列表。
wxkit 格式里带 `salt_hex` 的，会自动建立 salt → 密钥映射：即使库的相对路径变了，也能按首页 salt 匹配上。

微信 4.1.12 之后的版本密钥不再以明文存在于内存，必须用 wxkit 这类工具取一次。

## 解密原理（微信 4.x = SQLCipher 4）

| 项目 | 值 |
|---|---|
| 页大小 | 4096 字节 |
| 每页保留区 | 80 字节 = 16B AES-IV + 64B HMAC-SHA512 |
| 首页 | 前 16 字节是 salt（覆盖掉 SQLite 头），解密时补回 `SQLite format 3\0` |
| 数据密钥 | 32 字节 `enc_key`，直接作 AES-256-CBC 密钥（不再走 PBKDF2） |
| HMAC 密钥 | `PBKDF2-HMAC-SHA512(enc_key, salt XOR 0x3a, 2 次, 32 字节)` |
| HMAC 覆盖 | 密文 + IV，再加 4 字节小端页号（首页跳过前 16 字节） |

`-wal` 里的帧按 SQLite WAL 规范解析，只应用 **salt 与 WAL 头一致**的帧（旧周期帧已在 checkpoint 落盘，
应用它们反而会覆盖新页）。所以看到 `wal_applied: 0` 是正常现象，通常说明微信已经 checkpoint，主库就是最新的。

## API

```python
WeChatAccount.discover(data_dir=None, wxid=None, keys=None, cache_dir=None)
    .wxid / .path / .db_dir / .cache_dir / .plain_dir
    .list_dbs()        -> ["message/message_0.db", ...]
    .status()          -> [{"db":..., "has_key":..., "verified":..., "size":...}]
    .ready()           -> bool            # message 库密钥可用
    .open(rel, refresh=True, use_wal=True, progress=None) -> DecryptedDatabase
    .decrypt_all(out_dir=None, only=None, refresh=True)   -> [每库统计]

DecryptedDatabase
    .ensure() / .decrypt() / .is_stale()
    .connect()  -> sqlite3.Connection（只读，row_factory=Row）
    .query(sql, params) / .query_dict(...)
    .tables() / .columns(table) / .count(table)
    .stats / .plain_path / .close()

KeyStore
    .get(rel) / .verify(rel) / .update(dict) / .save_cache() / .keys / .salt_keys

底层（想自己拼装时用）
    crypto.verify_key(enc_key, page1) / verify_database_key(key, path)
    crypto.decrypt_page(enc_key, page, pgno)
    crypto.decrypt_database_file(src, dst, key, use_wal=True) -> stats
    crypto.decrypt_database_bytes(data, key) -> (plain_bytes, stats)
    crypto.merge_wal(wal_bytes, key, pages)
    _compat.read_bytes_shared(path)   # 微信占用中也能读
    _compat.zstd_decompress(blob)     # 不是 zstd 就原样返回
```

返回值里的 `stats`：

```json
{"pages": 2894, "wal_frames": 1018, "wal_applied": 0,
 "size_in": 11853824, "size_out": 11853824, "db_pages": 2894}
```

## 缓存与产物位置

```
%LOCALAPPDATA%\wxdb\<账号目录名>\
    keys.json              # 密钥缓存（导入后会自动写这里）
    decrypted\<相对路径>    # 明文库
    decrypted\<相对路径>.meta.json   # 源库 mtime/size + 统计，用来判断是否要重解
```

想换位置就传 `cache_dir=`，或给 `decrypt --out` 指定路径。

## 已知限制

- **明文会落盘**。缓存的 `decrypted/` 其实就是可读的聊天数据库，自己注意清理和权限。
- 只读：`connect()` 用 `mode=ro` 打开明文，不会误写。
- 表名是微信自己的：会话在 `SessionTable`，消息在 `Msg_<md5(username)>`，发送者在 `Name2Id`（`rowid → user_name`）。本库不替你封装业务查询，`examples/quickstart.py` 是一个参考实现。
- 消息正文可能带 `WCDB_CT_message_content` 压缩标志，需要用 `zstd_decompress` 解一遍。
- 单库超过几 GB 时 `decrypt_database_file` 会整库进内存（简单可靠优先）；要处理超大库请传 `progress` 并分库处理。
- 非 Windows 平台没有共享读（普通 `open`），微信没在跑时才读得到。

## 实测（本机，微信 4.2.2.6 / 账号 wxid_rqrybujh7o5n12）

```
20 个库，20 个密钥校验通过
message/message_0.db  11.8 MB / 2894 页  → 0.33 s
session/session.db    496 KB / 124 页    → SessionTable 184 行
Msg_ 表读取正常，中文与发送者识别正常
```

## 目录结构

```
wxdb/
    __init__.py     导出公开 API
    _compat.py      AES 后端、共享读、zstd
    crypto.py       SQLCipher 4 页解密 / WAL 合并 / 密钥校验
    keystore.py     密钥解析（含 wxkit 格式与 salt 匹配）
    database.py     加密库 → 只读 sqlite3 连接
    account.py      账号发现、库清单、批量解密
    cli.py          python -m wxdb
    examples/quickstart.py
    tests/selftest.py
```
