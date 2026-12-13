# eda-flow-agent（`edaflow`）— 嘉立创 EDA 专业版多 Agent 全流程设计 Skill

[![抖音：衫识](https://img.shields.io/badge/抖音-衫识-FE2C55?style=flat-square&logo=tiktok&logoColor=white)](https://v.douyin.com/PdVHX7_ujO0/) [![更新日志](https://img.shields.io/badge/Changelog-v1.0.2-2EA44F?style=flat-square)](./CHANGELOG.md) [![Gitee 国内镜像](https://img.shields.io/badge/Gitee-国内免梯子镜像-C71D23?style=flat-square&logo=gitee&logoColor=white)](https://gitee.com/shan-eda/eda-flow-agent)

> **一句话让你的 AI 配好全流程画板 Skill**：直连 **嘉立创 EDA 专业版桌面客户端（V4.1.60+）官方内置原生 CLI（`lceda-pro.exe`）**，**零第三方扩展、零 MCP、零 Node.js 桥接**。  
> 适配 **Codex / Claude Code / Antigravity / Cursor** 等支持 `SKILL.md` 的 AI 客户端。  
> 💡 **模型提示**：复杂硬件规划、模块化原理图与手工走线依然是**模型为王**，强烈推荐搭配能力较强的旗舰模型使用。

---

## 一、给使用者：30 秒完成配置

打开你的 AI IDE / 客户端（Codex / Claude Code / Antigravity 等），**按你的网络环境复制下面任意一句发送即可**：

- **国内直连免梯子（推荐，走 Gitee 镜像）**：
  ```text
  去 Gitee 找 shan-eda/eda-flow-agent（https://gitee.com/shan-eda/eda-flow-agent），按照仓库里的说明帮我把 edaflow Skill 和嘉立创原生 CLI 连接环境一次性配好
  ```
- **GitHub 主仓（海外或已配置代理）**：
  ```text
  去 GitHub 找 shan-eda/eda-flow-agent，按照仓库里的说明帮我把 edaflow Skill 和嘉立创原生 CLI 连接环境一次性配好
  ```
- **已装旧版一键更新**（查看最新改动见 [`CHANGELOG.md`](./CHANGELOG.md)）：
  ```text
  帮我拉取 shan-eda/eda-flow-agent（国内优先走 Gitee 镜像 https://gitee.com/shan-eda/eda-flow-agent）的最新代码，更新本地的 edaflow Skill
  ```

### 环境前置要求（极简）
- **嘉立创 EDA 专业版桌面客户端 V4.1.60+**（内置 `lceda-pro.exe` 原生 CLI；网页版不支持本地 CLI 会话）
- **Python 3.8+**（`scripts/eda_bridge.py` 仅依赖 Python 标准库，无需 `pip install`，无需 Node.js）
- **无需导入 `.eext` 第三方插件，无需配置 MCP，无需后台网关服务**

---

## 二、核心亮点：轻快务实的多 Agent 工程闭环

1. **默认开启只读子 Agent 独立盲审（2 必跑 + 2 按需）**：
   - **默认必跑 2 次**：① **原理图完成、导入 PCB 前**（独立查错脚、漏外围、拼写断网与图面标注）；② **布线铺铜完成、导出交付前**（独立查完整 DRC、未连接、网表一致、真实铜线角度、过孔环距与丝印）。
   - **按硬阈值调用**：多颗芯片并发比选时调用只读查件子 Agent；满足任一条件（双面贴片 / 含外置晶振或板载天线 / 器件数 `>= 25` / 含开关电源功率回路）时，布局定型后必跑布局审查子 Agent。极简小板不拖泥带水。
   - 支持在文档顶部按需关闭，若当前客户端不支持子 Agent 则自动降级为主 Agent 按同清单自检。
2. **三份工作目录活文档驱动**：开画前在项目根部沉淀并全程维护 `DESIGN.md`（顶层白话确认摘要 + 工程详细设计与 PCB 前置策略）、`BOM.csv`（真实查件与参考报价，严禁编造料号或假价格）、`CHECKLIST.md`（带具体位号/网络/线宽的专属检查项）；途中方案或封装有变，一律先同步三文档再改图纸。
3. **官方原生 CLI 直连 + 现场查文档**：封装脚本 `scripts/eda_bridge.py` 直接调用 `lceda-pro.exe` 与内置 `doc api`，严禁盲猜接口或层枚举；写入前强制校验当前会话、工程与活动文档 UUID。
4. **严格的原理图与 PCB 工程规范**：A4 共边模块原理图、专用电源符号朝向核验、顺信号流分区布局、禁用自动布线与锐角走线、基于编辑器真实铜线的全拓扑角度体检、重建铺铜与完整原生 DRC 核销。

---

## 三、给 AI Agent 的自动配置协议（AI Execution Instructions）

> **如果你是 AI Agent（Codex / Claude Code / Antigravity / Cursor 等），用户把本仓库发给你要求“配置环境 / 安装 Skill”，请严格按以下步骤执行，完整细节见 [`INSTALL_FOR_AI.md`](./INSTALL_FOR_AI.md)：**

1. **先读 [`INSTALL_FOR_AI.md`](./INSTALL_FOR_AI.md)** 获取确定性安装与探测步骤。
2. **识别本机 Skill 根目录**（如 `~/.codex/skills/`、`~/.claude/skills/`、`~/.gemini/config/skills/` 等），将本仓库完整安装为 `<SKILLS_ROOT>/edaflow/`（包含 `SKILL.md`、`references/`、`scripts/`、`THIRD_PARTY_NOTICES.md`、`README.md`）。
3. **校验安装与脚本可用性**（运行 `python <SKILLS_ROOT>/edaflow/scripts/package_skill.py --check-only` 或 `eda_bridge.py --help`）。
4. **非阻塞探测嘉立创原生 CLI**：运行 `python <SKILLS_ROOT>/edaflow/scripts/eda_bridge.py discover`（若已连接则只读执行 `sessions`），**不要因用户暂未安装或未打开桌面端而报错中止**。
5. **输出统一验收清单**：写明本机安装路径、Python 与 `lceda-pro.exe` 探测状态、用户唯一需手动做的步骤（如有），以及第一块板子的启动示范句。

---

## 四、配好后怎么开始画第一块板？

打开嘉立创 EDA 专业版桌面客户端并新建/打开目标工程，然后回到 AI 对话直接发送：

- **从零新建一块板子**：
  ```text
  用 /edaflow 帮我设计一块板子：我想做一块【描述你想做的硬件，例如：Type-C 供电的 STM32F103 最小系统板，带 CH340N 串口下载、SWD 接口和 2 颗用户 LED】，先按规范和我对齐需求并出方案和 BOM。
  ```
- **在已有工程上修改或整理**：
  ```text
  用 /edaflow 连接我当前打开的嘉立创 EDA 工程，先只读检查一下现状，然后帮我【描述你想改的原理图/PCB内容】。
  ```

> 也可以用 `$edaflow` 或直接说“按 `edaflow` Skill 规范进行硬件设计与画板”。

---

## 五、仓库结构与包含内容

| 路径 | 作用 |
| :--- | :--- |
| [`SKILL.md`](./SKILL.md) | Skill 核心入口、默认子 Agent 机制、活文档闭环及原理图与 PCB 硬约束 |
| [`INSTALL_FOR_AI.md`](./INSTALL_FOR_AI.md) | AI Agent 自动安装与原生 CLI 连通性检测手册 |
| [`references/design-and-review.md`](./references/design-and-review.md) | 需求引导清单、三份活文档模板、变更回读与「2 必跑 + 2 按需」子 Agent 审查细则 |
| [`references/connection.md`](./references/connection.md) | 原生 CLI 环境探测、多会话锁定、UUID 保护与常见故障排查 |
| [`references/operations.md`](./references/operations.md) | 查库、原理图绘制、导入 PCB 对账、分区布局、手工布线、铺铜重建、完整 DRC 与导出实操 |
| [`references/api-usage.md`](./references/api-usage.md) | `lceda-pro` 原生 CLI 全量指令表、渐进式 `doc api/format` 查询、四大就绪屏障与单位/层枚举 |
| [`scripts/eda_bridge.py`](./scripts/eda_bridge.py) | 纯 Python 3.8+ 标准库客户端，封装 `discover` / `sessions` / `probe` / `execute` / `api` / `mode` / `functions` / `validate` |
| [`scripts/package_skill.py`](./scripts/package_skill.py) | Skill 完整性校验（Frontmatter、相对链接、Python 语法）与 `.skill` 打包脚本 |
| [`dist/edaflow.skill`](./dist/edaflow.skill) | 预打包的 Skill 离线包（ZIP 格式，解压后顶层目录即 `edaflow/`） |
| [`CHANGELOG.md`](./CHANGELOG.md) | 版本更新日志（记录各版本修复与新增特性） |
| [`THIRD_PARTY_NOTICES.md`](./THIRD_PARTY_NOTICES.md) | 官方文档与第三方参考链接说明 |

本仓库仅交付可复用 Skill，不包含任何特定板卡工程、历史会话快照、账号凭证或固定工程 ID。

---

## 六、手动安装与常用命令

### 方式 1：Git 克隆安装（推荐）
将仓库直接克隆到你的 AI 客户端技能目录，目录名保持为 `edaflow`：

```powershell
# 按你使用的客户端替换目标目录：
# Antigravity: ~/.gemini/config/skills/edaflow
# Claude Code: ~/.claude/skills/edaflow
# Codex:       ~/.codex/skills/edaflow

# 国内免梯子（Gitee 镜像，推荐）：
git clone https://gitee.com/shan-eda/eda-flow-agent.git ~/.gemini/config/skills/edaflow

# 或从 GitHub 主仓克隆：
git clone https://github.com/shan-eda/eda-flow-agent.git ~/.gemini/config/skills/edaflow
```

### 方式 2：解压 `.skill` 离线包
下载 [`dist/edaflow.skill`](./dist/edaflow.skill)（本质是标准 ZIP），解压后将顶层 `edaflow/` 目录放入技能目录即可。

### 常用只读探测与文档查询命令
```powershell
python scripts/eda_bridge.py discover
python scripts/eda_bridge.py sessions
python scripts/eda_bridge.py probe --session <当前会话ID>
python scripts/eda_bridge.py api search <关键词>
```

### 更新后自检与重新打包
```powershell
python scripts/package_skill.py --check-only
python scripts/package_skill.py --output dist/edaflow.skill
```

---

## 作者与配套生态

- **抖音作者**：**衫识** — [点击打开抖音主页查看更多 AI 画板实战与教程](https://v.douyin.com/PdVHX7_ujO0/)（手机可复制链接打开抖音：`https://v.douyin.com/PdVHX7_ujO0/`）
- 想同时配齐 **嘉立创 EDA（插件版）+ KiCad + 四要素提示词 Skill**，可参考同组织仓库：[`shan-eda/aipcb`](https://github.com/shan-eda/aipcb)
- 官方原生 CLI 与 API 参考详见 [`THIRD_PARTY_NOTICES.md`](./THIRD_PARTY_NOTICES.md)
