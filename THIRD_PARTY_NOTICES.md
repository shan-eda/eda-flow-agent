# 第三方文档与工具参考

本 Skill 通过纯 Python 3.8+ 标准库脚本 `scripts/eda_bridge.py` 直接调用嘉立创 EDA 专业版（V4.1.60+）官方内置命令行客户端（`lceda-pro.exe`），不捆绑第三方扩展插件、Node.js 运行时或外部依赖包。

- 嘉立创 EDA 专业版命令行客户端文档：<https://prodocs.lceda.cn/cn/api/guide/cli.html>
- 面向 AI 的原生 CLI 官方指南：<https://prodocs.lceda.cn/storage/texts/api/guide/cli-for-ai.md>
- 嘉立创 EDA 专业版扩展 API 在线文档：<https://prodocs.easyeda.com/en/api/>
- 乐鑫 ESP32-S3 硬件设计指南（天线净空参考）：<https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/pcb-layout-design.html#general-principles-of-pcb-layout>

实际接口签名、参数与版本行为均以本机当前客户端 `lceda-pro --help` 及 `lceda-pro doc` 实时输出为准。
