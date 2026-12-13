# 嘉立创 EDA 原生 CLI 连接与排障

适用范围：嘉立创 EDA 专业版桌面客户端（V4.1.60+，内置 `lceda-pro.exe`，网页版不支持本地 CLI）。全量 CLI 指令、PowerShell 底层绕过细节与 API 域查询见 [api-usage.md](api-usage.md)，编辑实操见 [operations.md](operations.md)。

---

## 1. 零插件直连与多会话锁定

1. **无需扩展与后台网关**：原生 CLI 内置于桌面客户端，无需安装第三方扩展或 Node.js 服务。封装脚本 `scripts/eda_bridge.py` 仅依赖 Python 3.8+ 标准库，自动按 `LCEDA_PRO_BIN` → 系统 `PATH` → Windows 常见安装路径（`D:\LCEDA-Pro\lceda-pro.exe`、`C:\Program Files\LCEDA-Pro\lceda-pro.exe` 等）定位可执行文件。
2. **统一经由 `eda_bridge.py` 调用**：PowerShell 直接调用 GUI 程序 `lceda-pro.exe` 会丢失 stdout，统一通过 `python scripts/eda_bridge.py ...` 管道抓取 UTF-8 输出。
3. **精准锁定目标会话**：先跑只读 `discover` 与 `sessions`。存在多个打开窗口时，逐一执行只读 `probe --session <ID>` 对照工程名与路径确认目标，仍不确定先问用户，严禁默认取第一项或复用旧会话 ID。

---

## 2. 常用封装命令与执行契约

```powershell
python scripts/eda_bridge.py discover
python scripts/eda_bridge.py sessions
python scripts/eda_bridge.py mode
python scripts/eda_bridge.py probe --session <当前会话ID> --output session.json
python scripts/eda_bridge.py execute --session <当前会话ID> --project <当前工程UUID> --document <当前文档UUID> --file <操作脚本.js> --output result.json
```

- **常用别名与附加指令**：`status`=`discover`、`windows`=`sessions`、`exec`=`execute`、`--window-id`/`--window`=`--session`；`execute` 支持 `--args '<json>'`（JS 内读 `__CLI__.args`）、`--file -`（stdin）与 `--timeout <秒>`；内置文档查询用 `api search/class/method/format/external`，扩展与源码校验用 `functions` 与 `validate`。
- **UUID 双锁与业务校验**：`execute` 在同一请求内先核验工程 UUID 与活动文档 UUID 再跑脚本；`invoke` 顶层 `ok: true` 只表示代码跑完，脚本内部必须校验关键 API 返回值并在异常时主动 `throw`。
- **运行环境与落盘**：JS 运行于编辑器异步命令空间（支持 `eda.*`、`await`、顶层 `return`），不要调用 Node `fs`/`process` 或粗暴改 DOM；写文件走 `eda.sys_FileSystem` 或分块 Base64 回传 Python。写入图元后务必读回最新对象 ID（同网交汇可能触发拆并段改 ID）。
- **窗口保护红线**：脚本通过 `lceda-pro open` 临时新开的窗口结束时加 `--destroy` 回收；**严禁关闭或强杀用户手动打开的窗口（`origin: "user"`）**。

---

## 3. 常见异常排查速查

| 故障表现 | 排查与应对方式 |
| :--- | :--- |
| 找不到 `lceda-pro.exe` | 核实客户端 `>= V4.1.60`，将安装目录加入 `PATH` 或配置 `LCEDA_PRO_BIN`。 |
| `discover` 报 `connected: false` | 桌面客户端未启动或端口未就绪，打开客户端后重试。 |
| `doctor` 报 `versionMatch: false` | CLI 与运行中客户端版本不一致，重启或升级桌面端。 |
| `sessions` 返回空列表 | 客户端已开但无打开的工程窗口，先打开目标工程及图页。 |
| 多会话目标不明 | 逐会话只读执行 `probe --session <ID>` 核对工程名，仍不清询问用户。 |
| 活动文档 UUID 不符 | 依 `getCurrentProjectInfo()` 激活目标图页后重新 `probe`，不硬跑。 |
| 报 `REQUEST_TIMEOUT` | 默认 60 秒；大批量操作拆批或增大 `--timeout`。**超时后编辑器内脚本未中断**，务必先读回现状，严禁盲目重放。 |
| 报 `ENAMETOOLONG` | 命令行源码超 32 KB 上限，改用 `--file` 或 stdin 管道。 |
| 接口返回 `null`/`undefined` | 现场跑 `api method` / `api class` 核对签名、单位与权限，不可把空返回当成功。 |
| 文档查无目标接口 | 先查 `api search` 与 `api external`，确无公开接口时走已授权界面操作，不臆造 API。 |

连接恢复后先只读探测；绝不为排障重建工程、清掉 PCB、改库映射或放宽 DRC。
