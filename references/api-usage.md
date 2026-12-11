# 嘉立创 EDA 原生 CLI 指令与 API 速查

本文件面向 **嘉立创 EDA 专业版官方原生 CLI（`lceda-pro.exe` V4.1.60+）**。实操时，**本机已安装客户端的 `--help` 与 `doc` 命令族是唯一权威来源**（在线页面可能滞后）；遇到不确定的接口签名、参数、返回值或枚举，先通过 `scripts/eda_bridge.py api ...` 或 `lceda-pro doc ...` 现场查询，**严禁凭记忆猜测**。

## 官方文档入口

- 命令行客户端中文指南：<https://prodocs.lceda.cn/cn/api/guide/cli.html>
- 面向 AI 的 CLI 官方指南：<https://prodocs.lceda.cn/storage/texts/api/guide/cli-for-ai.md>
- 扩展 API 在线参考：<https://prodocs.easyeda.com/en/api/>
- 本地说明与来源：[第三方来源](../THIRD_PARTY_NOTICES.md)；连接流程见 [connection.md](connection.md)，编辑与交付规范见 [operations.md](operations.md)。

## PowerShell 调用注意与响应信封

1. **PowerShell stdout 捕获陷阱**：`lceda-pro.exe` 为桌面 GUI 可执行文件，官方 `--help` 明确提示在 PowerShell 中直接执行 `$x = & lceda-pro --help` 或 `& lceda-pro --help > out.txt` 会得到空输出。
   - **推荐做法**：统一通过 `python scripts/eda_bridge.py ...` 调用（内部使用 `subprocess.PIPE` 读取 UTF-8 输出并附带工程/文档 UUID 保护）。
   - 若直接运行 `lceda-pro`，需通过管道 `| Out-String`、`Start-Process -Wait -RedirectStandardOutput`，或在 Git Bash 中执行。
2. **统一 JSON 响应包**：原生 CLI 所有命令均返回 `{ "ok": boolean, "value": any, "logs": [], "durationMs": number }`；失败时返回 `{ "ok": false, "error": { "code": string, "message": string } }`。
   - **例外 1（`invoke`）**：顶层 `ok: true` 仅表示 JS 代码跑完了，**不代表业务成功**；必须在脚本内校验业务状态，不满足时 `throw new Error(...)` 或检查 `value`。
   - **例外 2（`format validate`）**：顶层 `ok: true` 可与 `value.ok: false` 并存；存在格式错误时需查看 `value.summary` 与 `value.problems`。

## 原生 CLI 全量指令速查

| 分类 | 原生 CLI 指令（`lceda-pro ...`） | 说明与关键参数 |
| --- | --- | --- |
| 帮助与搜索 | `--help` / `<cmd> --help` / `--search <query>` | 查看实时帮助或按关键词模糊搜索 CLI 子命令（`--search` 可直接查命令） |
| 环境与服务 | `doctor` | 探测本地端点连通性、桥接版本（`connected` / `bridgeVersion` / `versionMatch`） |
| | `activate [--new-window <boolean>]` | 激活服务端主窗口并聚焦；传 `--new-window true` 打开新窗口 |
| | `stop` | 优雅停止本地服务 |
| 工程与会话 | `open [--path <file>] [--headless <boolean>]` | 打开 `.eprj/.eprj2/.eprj3/.elib` 工程并返回 `sessionId`；无 `--path` 打开空窗口；`.eprj3` 文件夹工程与编辑器双向实时同步 |
| | `session list` | 列出所有窗口会话（`sessionId`、`renderId`、`status`、`origin`、`path`、`title`） |
| | `session close [--session <id>] [--destroy]` | 关闭会话。**严禁未经用户同意关闭/强杀 `origin: "user"` 的窗口**；脚本通过 `open` 新开的窗口结束时应加 `--destroy` 回收 |
| | `session abort --session <id>` | 强制终止卡死会话并关闭窗口（未保存修改会丢失，最后手段） |
| 运行模式 | `mode query` | 查询当前全局运行模式：`OFFLINE` / `HALF_OFFLINE` / `ONLINE` |
| | `mode switch --target half_offline\|offline` | 全局立即切换离线/半离线模式并写入 `config.json`（不重启、不重载窗口；`online` 不可切换） |
| 代码与扩展 | `invoke --session <id> [--code <str> \| --code-file <path\|->] [--args '<json>'] [--fn run] [--ext-uuid eda] [--timeout <ms>]` | 在指定会话执行异步 JS（可用 `await` 与顶层 `return`）。Windows 命令行约 32 KB 上限，大脚本务必用 `--code-file` 或 stdin `-`；`--args` 传 JSON 对象给 `__CLI__.args`；`--timeout` 默认 `60000`（上限 `86400000`），**超时后编辑器内脚本不会中断** |
| | `functions --session <id>` | 列出当前会话中编辑器命令空间已注册的扩展索引 |
| 文档查询 | `doc api [--search <kw> \| --class-name <C> [--method-name <M>]]` | 渐进式查询 `eda` 命名空间类、方法、枚举或按英文关键词检索 |
| | `doc format [--search <kw> \| --class-name <T>]` | 渐进式查询 `.eprj3`（`.esch2`/`.epcb2`/`.epan2`）文件格式类型与字段规范 |
| | `doc external --session <id> [--class-name <G> [--method-name <I>]]` | 查询指定会话中扩展注入的 `external` 命名空间接口 |
| 源码校验 | `format validate --file <path> [--lenient] [--no-schema] [--max-problems <n>]` | 校验完整 `.esch2` / `.epcb2` / `.epan2` 记录流（结构、JSON、必填字段与引用完整性） |
| MCP 服务 | `--mcp stdio` / `--mcp http [--host 127.0.0.1] [--port 3030] [--token <t>] [--cors <origin>]` | 以 MCP Server 模式启动（对外暴露 `--mcp http` 时必须绑定 `--host` 并设置 `--token`） |

> 本 Skill 的 `scripts/eda_bridge.py` 已封装常用只读、带 UUID 校验的 `execute` 及 `api` 查询命令，在 PowerShell 中优先通过它调用。

## 渐进式 API 查询四步法

写任何不熟悉的 `eda.*` 脚本前，按以下顺序现场查当前客户端内置文档：

```powershell
# 1. 按关键词搜索类或方法（优先走原生 doc api --search，无命中时自动按中英文注释兜底）
python scripts/eda_bridge.py api search createBoard
python scripts/eda_bridge.py api search 覆铜

# 2. 查看目标类的方法列表与 callPath（或枚举的全部取值）
python scripts/eda_bridge.py api class PCB_Document
python scripts/eda_bridge.py api class EPCB_LayerId

# 3. 查看单个方法的完整参数、类型、返回值、isAsync 与官方示例
python scripts/eda_bridge.py api method PCB_Document importChanges

# 4. 如需读取/生成 .eprj3 设计源码，查询对应记录类型字段
python scripts/eda_bridge.py api format --search stroke
python scripts/eda_bridge.py api format TMSchComponent
```

- 返回结果中的 `callPath` 即 `eda` 对象上的属性名，例如 `DMT_Project` 对应 `eda.dmt_Project`、`PCB_PrimitiveLine` 对应 `eda.pcb_PrimitiveLine`。

## 常用 `eda.*` API 域速查

| 领域 | 核心类（`eda.<callPath>`） | 常用方法与注意事项 |
| --- | --- | --- |
| 工程与文档树 | `DMT_Project`、`DMT_Board`、`DMT_Schematic`、`DMT_Pcb` | `createProject`、`openProject`、`getCurrentProjectInfo`、`getAllBoardsInfo`、`createBoard`、`waitForReady` |
| 编辑器与视图 | `DMT_SelectControl`、`DMT_EditorControl` | `getCurrentDocumentInfo`、`openDocument`、`activateDocument`、`waitForDocumentReady`、`zoomToAllPrimitives`、`getCurrentRenderedAreaImage` |
| 器件库与符号 | `LIB_LibrariesList`、`LIB_Device`、`LIB_Symbol` | `getSystemLibraryUuid`、`getPersonalLibraryUuid`、`search`、`get`、`getByLcscIds`、`searchByProperties`、`batchSearchDevices`、`LIB_Symbol.getGeometry` |
| 原理图 Source API（官方推荐） | `SCH_SourcePrimitiveComponent`、`SCH_SourcePrimitiveWire`、`SCH_SourcePrimitiveAttribute`、`SCH_SourcePin`、`SCH_SourceDocument` | 直写数据源、不每步重绘；`add`、`addNetFlag`、`addNetLabel`、`getGeometry`（禁止自己手算引脚坐标）；端点须精确对齐，不自动吸附；写后需配合持久化屏障 |
| 原理图画布与检查 | `SCH_PrimitiveComponent`、`SCH_PrimitiveWire`、`SCH_Document`、`SCH_Drc`、`SCH_ManufactureData` | `getAll`、`create`、`createNetFlag`、`save`、`waitForAllDocsConsistent`、`check(strict, ui, verbose)`、`getNetlistFile`、`getBomFile`、`getPngFile` |
| PCB 文档 | `PCB_Document` | `save`、`importChanges(schUuid)`（可选传**原理图 UUID**，不可传 PCB/图页 UUID）、`zoomToBoardOutline`（**禁止调用 `startAutoRouting`**） |
| PCB 图元与检查 | `PCB_PrimitiveComponent`、`PCB_PrimitiveLine`、`PCB_PrimitiveVia`、`PCB_PrimitivePolyline`、`PCB_PrimitivePour`、`PCB_PrimitivePoured`、`PCB_PrimitiveAttribute`、`PCB_Primitive`、`PCB_Layer`、`PCB_Net`、`PCB_Drc`、`PCB_ManufactureData` | `getAll`、`getAllPinsByPrimitiveId`、`create`、`modify`、`delete`、`getPrimitivesBBox`、`setLayerVisible(layer, hideOthers)`、`getAllNets`、`check(strict, ui, true)`、`getGerberFile`、`getBomFile`、`getPickAndPlaceFile`、`get3DFile` |
| 文件与环境 | `SYS_FileManager`、`SYS_FileSystem`、`SYS_Environment` | `getDocumentSource`、`getProjectFile`、`saveFileToFileSystem`、`readFileFromFileSystem`、`listFilesOfFileSystem`、`deleteFileInFileSystem`、`getProjectsPaths`、`isClient`、`isHalfOfflineMode`、`getEditorCurrentVersion` |

> 注意：`PCB_SourceDocument` 不在公开 `eda` 帮助命名空间中，其余 `PCB_Source*` / `DMT_Source*` 类标为 `@alpha`，实操前务必用 `api class` 核实当前版本可用性；PCB 修改优先使用已公开的 `PCB_Primitive*` 接口。

### 四大就绪屏障（禁止用固定 `sleep` 替代）

| 屏障 API | 等待内容 | 适用时机 |
| --- | --- | --- |
| `SCH_SourceDocument.waitForPersistReady({ projectId, docIds?, timeoutMs? })` | 文件夹工程 `.eprj3` 的 Source 修改落盘完成 | Source 写入后、从磁盘读取 `.esch2`/`.epcb2` 或关闭工程前（非文件夹/云端工程返回 `{ notApplicable: true }` 即成功） |
| `SCH_Document.waitForAllDocsConsistent()` | 原理图编辑后的画布与拓扑重建 | 原理图 DRC、导出网表、区域查询或渲染截图前 |
| `DMT_Project.waitForReady()` | 工程树结构加载完成 | `createProject()` / `openProject()` 后读取 `getCurrentProjectInfo()` 前 |
| `DMT_EditorControl.waitForDocumentReady(tabId)` | 单个图页标签页打开就绪 | `openDocument()` 后对该标签页执行交互或截图前 |

## 坐标系、单位、角度与调用约定

- **单位与坐标系**：
  - **原理图**：1 单位 = `10 mil`（`0.254 mm`，`mm / 0.254`）；原点在左下角，Y 轴向上；A4 图幅为 `1170 × 825`。
  - **PCB**：1 单位 = `1 mil`（`0.0254 mm`，`mm / 0.0254`）。
- **角度口径**：API 角度均以**逆时针为正**；`.esch2` 源码文件中的 `COMPONENT.rotation = (360 - API angle) % 360`，而 PCB 中 `COMPONENT.angle` 与 API 一致。
- **常用 PCB 层枚举（`EPCB_LayerId`）**：`TOP=1`、`BOTTOM=2`、`TOP_SILKSCREEN=3`、`BOTTOM_SILKSCREEN=4`、`BOARD_OUTLINE=11`；其他层现场用 `python scripts/eda_bridge.py api class EPCB_LayerId` 查询，禁止猜数字。
- **异步修改与重载**：
  - 修改图元使用 `const editable = primitive.toAsync(); editable.setState_X(x); ...; await editable.done();` 或类上公开的 `modify(...)`；`done()` 必须 `await`。
  - `get` 的单对象与多对象重载返回结构可能不同；创建或修改失败时可能返回 `undefined`，不可直接解构属性。
  - `check(..., true)` 返回详细错误数组（`[]` 为零错误），`check(..., false)` 返回布尔值，不可混用。
  - `setLayerVisible(layer, setOtherLayerInvisible)` 第二参数含义为“隐藏其他层”，不是目标层可见开关。
- **文件导出与回传**：
  - `getProjectFile`、`getGerberFile`、`getPngFile`、`getCurrentRenderedAreaImage` 等返回 `File` / `Blob` 对象，无法直接放进 JSON 返回值。
  - 可用 `SYS_FileSystem.saveFileToFileSystem(uri, fileData)` 直接写入 `getProjectsPaths()` 允许的项目目录；或在 JS 中用 `FileReader.readAsDataURL` / `arrayBuffer()` 分块转为 Base64 字符串随 JSON 回传，由本地 Python 脚本解码落盘。
