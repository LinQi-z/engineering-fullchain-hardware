# MCP 接入

嘉立创EDA专业版 CLI 自带 MCP server 模式（`lceda-pro --mcp stdio`），所有主流 Agent 框架都能以 MCP 方式接入，无需改 skill。

## 配置样例

见 [`lceda.mcp.json.example`](lceda.mcp.json.example)：

```json
{
  "mcpServers": {
    "lceda": {
      "command": "lceda-pro",
      "args": ["--mcp", "stdio"]
    }
  }
}
```

- Windows 下若 `lceda-pro` 不在 PATH，把 `command` 改成绝对路径（用正斜杠，如 `C:/Users/<you>/AppData/Local/Programs/lceda-pro/lceda-pro.exe`）。
- 具体参数以本机 `lceda-pro --mcp --help` 为准。
- **不要把本机绝对路径提交进仓库**；示例文件保持占位即可。
- 使用 MCP 前确认客户端已安装 **v4.1.70+** 桌面版；浏览器版不支持会话与桥接。
