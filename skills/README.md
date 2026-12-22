# skills/

仓库内置的 Agent Skill 插槽。**拉仓库即可用，不依赖本机外部路径。**

## 当前内容

| Skill | 来源 | 状态 |
| --- | --- | --- |
| `easyeda-cli/` | [easyeda/easyeda-cli-skill](https://github.com/easyeda/easyeda-cli-skill)（Apache-2.0，commit `0bbcd31`） | vendored（随仓库提交） |

说明：`easyeda-cli` 是「通过嘉立创EDA专业版内置 CLI 驱动编辑器」的 Agent 使用说明 + 只读检测脚本；真正的 CLI 在桌面客户端 `lceda-pro.exe` / `easyeda-pro.exe` 里（v4.1.70+）。详见 `easyeda-cli/README.md` 与 `easyeda-cli/SKILL.md`。

## 适配主流 Agent 框架

| 框架 | 接入方式 |
| --- | --- |
| Claude Code | `scripts/install-skill.ps1 -Target claude`（或 `.sh claude`）：把 `skills/easyeda-cli` 复制到 `~/.claude/skills/easyeda-cli` |
| Codex / 读 `AGENTS.md` 的 Agent | 直接用根目录 [`AGENTS.md`](../AGENTS.md)，它会指向本 skill |
| Cursor | 根目录 `AGENTS.md` + `.cursor/rules/easyeda-cli.mdc` |
| DeepSeek Harness (DSH) | 把 `skills/` 配进技能目录/技能提供器，或按需直接读 `skills/easyeda-cli/SKILL.md` |
| 任意支持 MCP 的 Agent | 用 `mcp/lceda.mcp.json.example`（`lceda-pro --mcp stdio`） |

框架差异只在于「去哪里找 `SKILL.md`」，skill 本体与命令调用方式不变。

## 本地覆盖（可选）

默认加载仓库内的 `skills/easyeda-cli`。本机若想用另一个副本（例如 `柒的文件库/可用工具/Ai Skill/easyeda-cli`），设置环境变量：

```powershell
$env:EDA_CLI_SKILL_DIR = "C:/Users/<you>/.../Ai Skill/easyeda-cli"
```

未设置时一律用仓库自带副本，保证「别人拉去就能直接载入」。

## 更新

`skills/easyeda-cli/` 是上游副本，保留其 `LICENSE`。升级时重新拉取上游并在 `UPSTREAM.md` 更新 commit；不要直接改 `SKILL.md` 而不记录。
