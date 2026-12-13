# INSTALL_FOR_AI — AI Agent 自动配置执行手册

本文件专门面向 **Codex / Claude Code / Antigravity / Cursor** 等 AI Agent。当用户说“去 Gitee / GitHub 找 `shan-eda/eda-flow-agent`，帮我配好 `edaflow` Skill 和嘉立创原生 CLI 连接环境”时，请严格按以下确定性步骤执行，力求**一次跑通、零卡死、结果清晰可验证**。

---

## Step 0：识别目标 Skill 根目录与本机基础环境

1. **判断当前 AI 客户端的 Skill 落盘根目录**（优先复用已有目录，勿破坏现有其他 Skill）：
   - **Codex**：通常为 `~/.codex/skills/` 或 `~/.agents/skills/`
   - **Claude Code**：通常为 `~/.claude/skills/`
   - **Antigravity / Gemini**：通常为 `~/.gemini/config/skills/`
   - **Cursor / 其他客户端**：使用当前客户端实际读取的全局或工作区 `skills/` 目录。
   - 如本机同时存在多个目录且不确定，安装到**当前会话正在读取的那个 Skill 根目录**，并在最终报告里写出完整绝对路径。
2. **检查 Python 版本**：
   - 运行 `python --version`（Linux/macOS 可检查 `python3 --version`），确认版本为 **Python 3.8+**。
   - `scripts/eda_bridge.py` 仅依赖 Python 标准库，**不要**额外安装 Node.js、npm 包、pip 包或第三方 `.eext` 插件。

---

## Step 1：将 `edaflow` Skill 完整落盘到 `<SKILLS_ROOT>/edaflow/`

目标目录名统一为 **`edaflow`**（与 `SKILL.md` Frontmatter 中的 `name: edaflow` 保持一致）。

任选以下最稳妥的方式完成安装（优先方式 A）：

- **方式 A（`git clone`，推荐，支持国内 Gitee 与 GitHub 双源自动回退）**：
  - 若 `<SKILLS_ROOT>/edaflow` 不存在：按用户指定的源拉取；若未指定或 GitHub 克隆超时/连接失败，**自动切到国内免梯子 Gitee 镜像**完成克隆（两个仓库内容一致）：
    ```powershell
    # 国内免梯子镜像（Gitee）：
    git clone https://gitee.com/shan-eda/eda-flow-agent.git "<SKILLS_ROOT>/edaflow"

    # 或 GitHub 主仓：
    git clone https://github.com/shan-eda/eda-flow-agent.git "<SKILLS_ROOT>/edaflow"
    ```
  - 若 `<SKILLS_ROOT>/edaflow` 已存在且是 Git 仓库：先向用户说明已有旧版，或确认后执行 `git pull --ff-only` 更新（若原 `origin` 为 GitHub 且网络不通，可临时从 `https://gitee.com/shan-eda/eda-flow-agent.git` 拉取）；若是非 Git 目录，不要静默覆盖用户自定义改动，先提醒或备份后再同步。
- **方式 B（无 `git` 时，拉取压缩包或逐文件写入）**：
  - 下载仓库 ZIP 或 `dist/edaflow.skill`（本质为标准 ZIP，解压顶层即为 `edaflow/`）并展开到 `<SKILLS_ROOT>/edaflow/`。

### 必含文件清单（必须全部就位，缺一不可）
- `<SKILLS_ROOT>/edaflow/SKILL.md`
- `<SKILLS_ROOT>/edaflow/README.md`
- `<SKILLS_ROOT>/edaflow/THIRD_PARTY_NOTICES.md`
- `<SKILLS_ROOT>/edaflow/references/design-and-review.md`
- `<SKILLS_ROOT>/edaflow/references/connection.md`
- `<SKILLS_ROOT>/edaflow/references/operations.md`
- `<SKILLS_ROOT>/edaflow/references/api-usage.md`
- `<SKILLS_ROOT>/edaflow/scripts/eda_bridge.py`
- `<SKILLS_ROOT>/edaflow/scripts/package_skill.py`

---

## Step 2：校验 Skill 完整性与脚本可执行性

运行内置自检脚本（检查 Frontmatter `name: edaflow`、相对链接与 Python 语法）并验证 CLI 入口：

```powershell
python "<SKILLS_ROOT>/edaflow/scripts/package_skill.py" --check-only
python "<SKILLS_ROOT>/edaflow/scripts/eda_bridge.py" --help
```

---

## Step 3：非阻塞探测嘉立创 EDA 专业版官方原生 CLI（只读）

> **重要**：只做只读探测，**严禁**创建/修改/删除用户工程，**严禁**关闭用户已打开的会话。无论本机是否已安装或已打开嘉立创 EDA，**都不要报错中止整体安装流程**。

1. 执行原生 CLI 探测：
   ```powershell
   python "<SKILLS_ROOT>/edaflow/scripts/eda_bridge.py" discover
   ```
2. 按探测结果分 3 种情况处理：
   - **情况 1：找到 `lceda-pro.exe` 且 `connected: true`**
     - 继续只读执行：
       ```powershell
       python "<SKILLS_ROOT>/edaflow/scripts/eda_bridge.py" sessions
       ```
     - 若返回了已打开的会话列表，记录会话数量（可按需对活动会话做一次只读 `probe --session <ID>` 展示当前工程名）；状态记为 **「Skill 已安装，原生 CLI 已连通」**。
   - **情况 2：找到 `lceda-pro.exe`，但 `connected: false`**
     - 说明桌面客户端已安装但当前未启动（或端口尚未就绪）；状态记为 **「Skill 与原生 CLI 已就绪，打开嘉立创 EDA 专业版桌面客户端即可连接」**。
   - **情况 3：提示未找到 `lceda-pro.exe`**
     - 顺手检查常见安装目录或确认用户是否安装在自定义盘符（`eda_bridge.py` 默认自动检查 `LCEDA_PRO_BIN` 环境变量、`PATH`、`D:\LCEDA-Pro\lceda-pro.exe`、`C:\Program Files\LCEDA-Pro\lceda-pro.exe` 等）。
     - 若在自定义路径找到了 `lceda-pro.exe`，在报告里告知用户可设置环境变量 `LCEDA_PRO_BIN` 指向该路径。
     - 若本机确实未安装或版本低于 V4.1.60，保留已装好的 Skill，状态记为 **「Skill 已安装，待安装/升级嘉立创 EDA 专业版桌面端 V4.1.60+ 后即可连接」**。

---

## Step 4：输出统一验收报告（必须清晰给到用户）

全部步骤完成后，用以下简洁结构向用户汇报：

1. **安装与环境验收表**：
   - `edaflow` Skill 状态 + 本机安装绝对路径（`<SKILLS_ROOT>/edaflow`）
   - Python 版本状态
   - 嘉立创 EDA 专业版原生 CLI（`lceda-pro.exe`）路径与连通状态（以及检测到的会话/工程信息，如有）
2. **用户唯一需要手动做的步骤**（若有）：
   - 例如：安装或升级嘉立创 EDA 专业版桌面端至 V4.1.60+；或打开客户端并打开一个工程；或重启当前 AI 客户端刷新 Skill 列表。
   - 明确提醒：**无需安装 `.eext` 扩展、无需配置 MCP**。
3. **立刻可用的第一步示范**：
   > 现在你可以直接对我说（推荐选用能力较强的旗舰模型）：  
   > `用 /edaflow 帮我设计一块板子：我想做一块【描述你想做的硬件】，先按规范和我对齐需求并出方案和 BOM。`
