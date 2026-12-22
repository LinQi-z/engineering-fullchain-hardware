# AGENTS.md · 工程全链路（软硬件分支）

本仓库用于 AI 驱动硬件开发：**嘉立创EDA（硬件 / 电子电气）+ VS Code（固件 / 软件）**。
本文件是各类 Agent 框架的公共入口（Codex、Cursor、DSH 等均会参考 `AGENTS.md`）。

## 何时看什么

- **需要调用嘉立创EDA** → 先读 [`skills/easyeda-cli/SKILL.md`](skills/easyeda-cli/SKILL.md)，再通过 `bin/eda`（自动定位 `lceda-pro` / `easyeda-pro`）执行命令。
- **需要 MCP 工具** → 见 [`mcp/README.md`](mcp/README.md)。
- **赛事材料** → [`docs/赛事规范.md`](docs/赛事规范.md)、[`docs/立项.md`](docs/立项.md)。

## 安全边界（必须遵守）

1. `SKILL.md` 可能滞后：命令、选项、API 一律以本机 `lceda-pro --help` 与 `doc` 输出为准。
2. 会话：只关闭**自己创建的**会话（`session close --session <id> --destroy`）；不得关闭/中止 `origin:user` 的用户会话；`stop` / `abort` / `activate` 只在用户明确要求时用。
3. 写文件：只在 `SYS_FileSystem.getProjectsPaths()` 返回的项目根内；写导出前先确认目标。
4. `.eprj3` 是双向同步的文件夹工程；试验请用项目副本。
5. 不要把本机绝对路径、凭据或私有信息提交进仓库。
