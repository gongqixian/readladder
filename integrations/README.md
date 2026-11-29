# 各宿主接入入口

ReadLadder 的 agent 入口分三件东西，按需要取：

| 件 | 作用 | 文件 |
|---|---|---|
| **MCP server** | 真正执行判读的 5 个工具 | `readladder/mcp_server.py` |
| **Skill** | 告诉 agent 何时调用、怎么解释、何时拒识 | 根目录 `SKILL.md` |
| **插件包** | 把上面两件打包给 WorkBuddy / CodeBuddy | `integrations/workbuddy/` |

> 所有配置里的 `<PYTHON>` / `<READLADDER_DIR>` 都要换成本机路径。不要照抄别人机器上的绝对路径。
> Windows 一键包：`<PYTHON>` = `C:\path\to\ReadLadder\python\python.exe`，`<READLADDER_DIR>` = `C:\path\to\ReadLadder`。
> pip 安装：`<PYTHON>` = PATH 上的 `python`，`PYTHONPATH` 可以省略。

## 1. 通用 MCP JSON（Claude Desktop / Cursor / WorkBuddy 自定义连接器）

文件：[`mcp-stdio.json`](mcp-stdio.json)。

```json
{
  "mcpServers": {
    "readladder": {
      "type": "stdio",
      "command": "python",
      "args": ["-m", "readladder.mcp_server"],
      "env": { "PYTHONIOENCODING": "utf-8" }
    }
  }
}
```

宿主粘贴后，第一次连接要手动点“信任”。WorkBuddy / CodeBuddy 桌面端路径：**专家·技能·连接器 → 连接器 → 自定义连接器 → 添加 MCP**。

## 2. DSH（DeepSeek Harness）

**方式 A（推荐）**：Settings → MCP 服务器 → 添加：

| 字段 | 值 |
|---|---|
| 名称 | `readladder` |
| transport | `stdio` |
| command | `<PYTHON>` |
| args | `-m`、`readladder.mcp_server` |
| env | `PYTHONPATH=<READLADDER_DIR>`、`PYTHONIOENCODING=utf-8` |

**方式 B**：把 [`dsh-mcp.patch.yml`](dsh-mcp.patch.yml) 的条目并入 `~/.dsh/profiles/desktop/cordis.patch.yml`，重启 DSH。

技能入口（可选，但强烈建议）：

```powershell
powershell -ExecutionPolicy Bypass -File scripts\install_skill.ps1
```

默认装到 `%USERPROFILE%\.dsh\skills\readladder\`。

## 3. WorkBuddy / CodeBuddy 插件

插件目录：[`workbuddy/.workbuddy-plugin/`](workbuddy/.workbuddy-plugin/)。

```
.workbuddy-plugin/
  plugin.json
  mcp-config.json
  skills/readladder/SKILL.md
```

**桌面端**：直接粘贴 [`mcp-stdio.json`](mcp-stdio.json) 到自定义连接器，或把整个插件目录交给客户端安装。

**CLI**（`<REPO>` 换成本仓库根目录）：

```powershell
codebuddy plugin marketplace add <REPO>\integrations\workbuddy
codebuddy plugin install readladder@<marketplace-name>
codebuddy plugin validate readladder
```

## 4. Claude Code / 其它支持 stdio 的宿主

```bash
claude mcp add readladder -- python -m readladder.mcp_server
```

Windows 若 `python` 不在 PATH，改用：

```bash
claude mcp add readladder -- "C:\path\to\ReadLadder\python\python.exe" -m readladder.mcp_server
```

自写 agent：照抄 `command / args / env`，协议为换行分隔 JSON-RPC 2.0，版本 `2024-11-05`。

## 5. 验证

```bash
python tests/test_mcp.py
```

它会完成握手、列出 5 个工具、调用 `readladder_colorcard` 并检查返回。更完整的宿主说明见 [`docs/MCP.md`](../docs/MCP.md)，全部入口见 [`docs/ENTRYPOINTS.md`](../docs/ENTRYPOINTS.md)。
