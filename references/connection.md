# 嘉立创 EDA 原生 CLI 连接与排障

本文件面向嘉立创 EDA 专业版桌面客户端（V4.1.60+，内置 `lceda-pro.exe`）。首次接入、多窗口甄别、状态诊断或调用异常时查阅；原理图与 PCB 实操见 [operations.md](operations.md)，全量 CLI 指令与 API 速查见 [api-usage.md](api-usage.md)。

---

## 1. 环境准备与探测要点

1. **零插件直连**：原生 CLI 直接内置在桌面客户端中，不需要安装任何第三方网关扩展，也无需启动 Node.js 后台服务或监听本地 HTTP 端口。操作前需先打开桌面端（网页版不提供本地 CLI 会话）。
2. **自动定位可执行文件**：`scripts/eda_bridge.py` 仅使用 Python 3.8+ 标准库，按 `LCEDA_PRO_BIN` 环境变量 → 系统 `PATH` → Windows 默认常见目录（`D:\LCEDA-Pro\lceda-pro.exe`、`C:\Program Files\LCEDA-Pro\lceda-pro.exe` 等）依次探测 `lceda-pro.exe`。
3. **规避 PowerShell 输出丢失**：由于 `lceda-pro.exe` 属于 Electron 桌面可执行文件，在 PowerShell 中直接重定向或变量捕获会拿不到标准输出；统一通过 `python scripts/eda_bridge.py ...` 调用（内部走管道抓取 UTF-8 输出）。
4. **多会话精准锁定**：先执行只读命令 `discover` 与 `sessions` 列出活跃窗口。存在多个 EDA 窗口时，逐一通过只读 `probe --session <ID>` 对照工程名称与路径锁定目标，仍无法唯一确定则先问用户，绝不顺手取第一项或套用历史会话 ID。

---

## 2. 常用封装命令

以下命令可在 Skill 根目录运行，也支持直接使用脚本绝对路径：

```powershell
python scripts/eda_bridge.py discover
python scripts/eda_bridge.py sessions
python scripts/eda_bridge.py mode
python scripts/eda_bridge.py probe --session <当前会话ID> --output session.json
python scripts/eda_bridge.py execute --session <当前会话ID> --project <当前工程UUID> --document <当前文档UUID> --file <操作脚本.js> --output result.json
```

常用扩展参数与查询命令：
- **便捷别名**：`status`（等同 `discover`）、`windows`（等同 `sessions`）、`exec`（等同 `execute`）、`--window-id` / `--window`（等同 `--session`）。
- **向脚本传参与超时**：`execute` 支持 `--args '{"designator":"R1"}'`（JS 中经 `__CLI__.args` 读取）、`--file -`（从 stdin 读取源码）、`--timeout 60`（毫秒上限 86400000）。
- **实时查询内置文档**：`api search <关键词>`、`api class <类名>`、`api method <类名> <方法名>`、`api format [--search <关键词> | <类型名>]`、`api external --session <ID>`。
- **扩展与文件校验**：`functions --session <ID>`、`validate --file <路径.esch2|.epcb2> [--lenient] [--no-schema]`。

### 脚本执行约定
- `execute` 会在同一段异步脚本内先核验当前工程 UUID 与活动文档 UUID，一致后才运行业务逻辑，失败则返回非零退出码；命令正常退出不代表业务达标。
- `invoke` 顶层 `ok: true` 仅说明 JS 执行结束；脚本内部须显式检验关键 API 返回值，异常时主动 `throw`。
- 代码在编辑器异步命令空间内执行，可直接使用 `eda.*`、`await` 与顶层 `return`。不要在编辑器脚本里调用 Node.js 的 `fs`/`process` 或粗暴操作 DOM；文件落盘走 `eda.sys_FileSystem` 或分块 Base64 回传给本地 Python 写入。
- Windows 命令行参数存在约 32 KB 上限，长脚本一律走 `--file <脚本.js>` 或 stdin，避免触发 `ENAMETOOLONG`。
- 写入图元后务必读回最新对象 ID 与属性（编辑器在同网交汇处可能自动切分或合并线段导致 ID 变更）。
- **窗口保护红线**：脚本借原生 `lceda-pro open` 临时新开的窗口结束时加 `--destroy` 回收；**严禁关闭或强杀用户手动打开的窗口（`origin: "user"`）**。

---

## 3. 常见异常排查速查

| 故障表现 | 排查与应对方式 |
| :--- | :--- |
| 找不到 `lceda-pro.exe` | 核实桌面端版本 `>= V4.1.60`，将安装目录加入 `PATH` 或配置 `LCEDA_PRO_BIN` 环境变量。 |
| `discover` 报 `connected: false` | 客户端未启动或本地桥接尚未就绪，启动嘉立创 EDA 专业版桌面端后重试。 |
| `doctor` 报 `versionMatch: false` | CLI 与正在运行的客户端版本不匹配，重启桌面端，仍不一致则升级客户端。 |
| `sessions` 返回空列表 | 客户端已打开但未打开工程编辑窗口，先打开目标工程及对应图页。 |
| 存在多个活跃会话 | 对各会话只读执行 `probe --session <ID>` 核对工程名，无法区分时请用户确认。 |
| 活动文档 UUID 不一致 | 根据 `getCurrentProjectInfo()` 激活目标原理图或 PCB 图页后重新 `probe`，不硬跑脚本。 |
| 执行报 `REQUEST_TIMEOUT` | 默认 60 秒；大批量操作拆分批次或增大 `--timeout`。**超时后编辑器内脚本仍在跑**，务必先读回现状，严禁盲目重放。 |
| 命令行触发 `ENAMETOOLONG` | 源码过长导致命令行超限，改用 `--file` 或 stdin 管道（`eda_bridge.py` 默认走 `--code-file -`）。 |
| 接口返回 `null`/`undefined` | 现场跑 `api method` / `api class` 核对真实签名、参数单位与权限，不可把空返回当成功。 |
| 文档查无目标接口 | 先查 `api search` 与 `api external`，确无公开接口时走已授权界面操作，不臆造 API。 |

连接恢复后先执行只读探测确认状态；切忌为了排障重建工程、清掉 PCB、改动库映射或放宽 DRC 规则。
