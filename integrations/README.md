# 各宿主接入入口（可直接复制）

包内已放好三份成品配置，路径按本机实际位置生成；换机器只需把 `PYTHONPATH` 和 `command` 改成本机 Python 与包目录。

| 文件 | 用途 |
|---|---|
| `mcp-stdio.json` | 通用 `mcpServers` 片段（WorkBuddy 自定义连接器、Claude Desktop、Cursor 通用） |
| `dsh-mcp.patch.yml` | DSH profile 的 `cordis.patch.yml` 片段（`mcp` 条目） |
| `workbuddy/` | CodeBuddy / WorkBuddy 插件包（`.workbuddy-plugin/plugin.json` + `mcp-config.json` + `skills/readladder`） |

## 1. DSH（DeepSeek Harness）

**推荐：Settings → MCP 服务器 → 添加**（运行时生效，不重启）：

| 字段 | 值 |
|---|---|
| 名称 | `readladder` |
| transport | `stdio` |
| command | `C:\Users\巩祺贤\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe` |
| args | `-m`、`readladder.mcp_server` |
| env | `PYTHONPATH=C:\Users\巩祺贤\Documents\deepseek-harness\default-workspace\output\readladder_2026\pkg;C:\Users\巩祺贤\Documents\deepseek-harness\default-workspace\output\pylibs`、`PYTHONIOENCODING=utf-8` |

或把 `dsh-mcp.patch.yml` 的内容并入 `~/.dsh/profiles/desktop/cordis.patch.yml`，重启 DSH 生效。技能入口：`~/.dsh/skills/readladder/SKILL.md`（已装）。

## 2. WorkBuddy / CodeBuddy（桌面客户端）

桌面端：**专家·技能·连接器 → 连接器 → 自定义连接器 → 添加 MCP**，把 `mcp-stdio.json` 的内容整段粘贴，保存后点**信任**（首次连接前必须信任）。配置文件位置：`%USERPROFILE%\.workbuddy-ai\mcp.json`。

网页版没有"自定义连接器"，只能桌面端加。

## 3. CodeBuddy / WorkBuddy CLI 插件（带技能）

```powershell
codebuddy plugin marketplace add C:\Users\巩祺贤\Documents\deepseek-harness\default-workspace\output\readladder_2026\pkg\integrations\workbuddy
codebuddy plugin install readladder@<marketplace-name>
codebuddy plugin validate readladder
```

插件包内已含 `mcpServers` 与 `skills/readladder/SKILL.md`，安装后 agent 同时获得工具与使用说明。

## 4. 其它客户端

- Claude Code：`claude mcp add readladder -- "C:\Users\巩祺贤\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe" -m readladder.mcp_server`（先设 `PYTHONPATH`，或改用包内 `mcp.json` 的绝对路径写法）
- Claude Desktop / Cursor：粘贴 `mcp-stdio.json`，路径改成自己的
- 自写 agent：任何支持 MCP stdio 的 host，把 `command/args/env` 照抄即可；协议 `2024-11-05`，换行分隔 JSON-RPC
