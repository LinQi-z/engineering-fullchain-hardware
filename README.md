# 工程全链路 · 软硬件分支

> 参与 **AI 驱动硬件开发工具生态热身赛** · 统一话题 `#嘉立创EDA AI生态热身赛`

本仓库是 **嘉立创EDA AI 生态热身赛** 的硬件侧参赛仓库（归属「工程全链路」项目）：面向 **嘉立创EDA（硬件 / 电子电气）** 与 **VS Code（软件 / 运行固件）** 的协同开发。

## 当前状态（2026-12-22）

- 仓库骨架与赛事规范材料已建立。
- **参赛方向**：AI Agent 赛道 · 方向 1「许愿式硬件开发」——从一句产品构想出发，自动拆解功能指标、器件选型、成本与结构约束，端到端生成可编辑的原理图、PCB、BOM 与全套制造文件；用户追加或变更需求后，在原工程上精准完成增量改版，完整保留已锁定的设计约束，并闭环复验电气规则、可制造性与受影响的关键指标。
- **首个可复现交付（里程碑）**：硬件—固件引脚与配置一致性 Agent。
- **尚未提交实际接入嘉立创EDA CLI / `.eprj3` 的代码与工程文件**；按赛事规则，当前状态不能作为最终参赛作品提交。

## 赛事规则要点

- 报名立项与提交：**2026-12-03 → 2027-02-12**；评审公示：2027-03-01 → 03-08。
- 必须实际接入 **嘉立创EDA CLI 或 `.eprj3` 工程文件**，并跑通可复现闭环。
- 提交必须保留统一话题：`#嘉立创EDA AI生态热身赛`。
- 详见 [`docs/赛事规范.md`](docs/赛事规范.md)。

## 仓库结构

```
README.md              本文件
AGENTS.md              各类 Agent 框架的公共入口（何时看 skill、安全边界）
skills/                Agent Skill 插槽（内置 easyeda-cli，拉仓库即可用）
  easyeda-cli/         上游 easyeda/easyeda-cli-skill（Apache-2.0）
bin/eda.ps1, eda.sh    自动定位 lceda-pro / easyeda-pro 并转发参数
mcp/                   MCP 接入样例（lceda-pro --mcp stdio）
scripts/install-skill.* 把 skill 复制到 Claude Code 技能目录
.cursor/rules/         Cursor 规则入口
docs/赛事规范.md        赛事规则速查
docs/立项.md            公开版立项说明
```

## 拉取后用（快速开始）

1. 安装嘉立创EDA专业版桌面端 **v4.1.70+**（建议最新；本机实测 4.1.128）。
2. 需要 EDA 操作时，Agent 读 `AGENTS.md` → `skills/easyeda-cli/SKILL.md`：
   - Claude Code：`scripts/install-skill.ps1 -Target claude`（或 `.sh`）
   - MCP 型 Agent：按 `mcp/README.md` 配置 `lceda-pro --mcp stdio`
3. 先跑 `bin/eda.ps1 --help`（或 `./bin/eda.sh --help`）确认 CLI 可用。

## 待办

- [ ] 确认参赛方向与具体题目
- [ ] 接入嘉立创EDA CLI / `.eprj3` 的真实工程
- [ ] 实现并跑通最小可复现闭环
- [ ] 补公开版说明并按规范提交（保留话题）

## 许可

许可证待定。
