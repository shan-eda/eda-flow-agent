# 更新日志（Changelog）

本文件记录 `shan-eda/eda-flow-agent`（`edaflow` Skill）的各版本更新内容。

> 已经装过旧版本的用户，直接发给 AI 一句话即可同步更新：  
> `帮我从 GitHub 的 shan-eda/eda-flow-agent 拉取最新代码更新本地的 edaflow Skill`

---

## [v1.0.1] - 2026-12-12

### 修复与强化（专治“存在报错未改完即提前停手”）
- **补齐「报错清零闭环」硬约束**：明确只要原生 ERC/DRC、未连接、网表差异或子 Agent 审查仍存在可修复报错/P0，主 Agent 必须持续循环「定位根因 → 局部修复 → 重建铺铜 → 重跑实测检查 → 二次复核」直至清零（仅同一根因连续 2 轮未收敛时才汇总卡点交用户裁决），严禁改到一半直接停手交差。
- **补齐铺铜成铜校验**：明确创建/修改铺铜框、保存文档或调用 DRC 均不会自动填铜；任何铺铜、走线或过孔改动后，必须实际触发重建铺铜并读回实际填充对象（`PCB_PrimitivePoured`）确认成铜后再跑 DRC。
- **补齐走线角度、过孔与防作弊细则**：
  - 真实铜线拓扑扫描严禁仅查脚本单段路径，禁止斜向分支接入主干形成锐角；
  - 设定并记录合理量化容差，严禁用宽松容差掩盖可见锐角，优化拐点不得破坏对齐与关键布局；
  - 补全过孔孔径/环宽与特殊封装（如大散热焊盘）工艺核实要求；
  - 明确严禁靠改网名消除 DRC、严禁拿修改前旧备份改名顶包导出，导出预览图须记录所用图层，并明确不把零 DRC 扩大解释为已完成全部制造与电气验证。
- **补充版本日志与 Release 分发**：新增 `CHANGELOG.md` 并同步更新 `dist/edaflow.skill` 离线包。

---

## [v1.0.0] - 2026-12-11

### 首次发布
- 发布基于 **嘉立创 EDA 专业版（V4.1.60+）官方原生 CLI（`lceda-pro.exe`）** 的全流程硬件设计 Skill（`edaflow`），零第三方扩展、零 MCP、零 Node.js 后台服务。
- 提供纯 Python 3.8+ 标准库封装 `scripts/eda_bridge.py`（支持 `discover` / `sessions` / `probe` / `execute` / `api` / `mode` / `functions` / `validate` 与工程/文档 UUID 双锁）及自带自检的打包脚本 `scripts/package_skill.py`。
- 内置 6 维引导式需求挖掘、三份工作目录活文档（`DESIGN.md` / `BOM.csv` / `CHECKLIST.md`）、A4 共边模块原理图规范、顺流分区布局、手工逐网走线与默认只读子 Agent 盲审机制。
- 提供 `INSTALL_FOR_AI.md`，支持在 Codex / Claude Code / Antigravity / Cursor 中发一句话自动安装并测通原生 CLI。
