# MCP 插件：把判读能力装进 agent

ReadLadder 提供一个 stdio MCP server，任何支持 MCP 的宿主（Claude Code、Cursor、Claude Desktop、Codex、DSH 等）都能把它当工具调用。

## 1. 启动

```bash
python -m readladder mcp
```

协议：JSON-RPC 2.0，按行分隔，`protocolVersion: 2024-11-05`。stdout 只输出协议帧，日志写 stderr；Windows 下强制 UTF-8，避免管道按 cp936 解码失败。

## 2. 五个工具

### `readladder_read_image`

读一张本地照片（Flu A+B 卡盒）。

```json
{"name":"readladder_read_image","arguments":{"image_path":"C:/photos/card.jpg"}}
```

### `readladder_read_image_base64`

同一能力，图片以 base64 或 data URL 传入（适合宿主只能传内存数据的场景）。

```json
{"name":"readladder_read_image_base64","arguments":{"image_base64":"data:image/jpeg;base64,/9j/..."}}
```

### `readladder_read_batch`

读一个目录，返回逐文件结论，用于队列分诊。

```json
{"name":"readladder_read_batch","arguments":{"directory":"C:/photos/cohort","pattern":"*.jpg","limit":200}}
```

`pattern` 默认 `*`，最终只保留 `.jpg/.jpeg/.png`；`limit` 默认 200。

### `readladder_colorcard`

读**任意**比色卡：给一张样品 + 一张参照（色卡照片 / 分级试纸 / PDF / 色阶 JSON）。

```json
{"name":"readladder_colorcard","arguments":{
  "image_path":"C:/photos/ph_strip.jpg",
  "reference_path":"C:/refs/ph_chart.png",
  "order":"luma"}}
```

`order`：`reading`（版面阅读顺序，默认）或 `luma`（按亮度深→浅，适合单列分级试纸）。

### `readladder_health`

版本、模型与调用计数，无参数。

## 3. 返回格式

工具结果包成 MCP 标准结构：

```json
{"content":[{"type":"text","text":"{\"ok\":true,\"summary\":\"甲流阳性 9 级 · 乙流阴性 1 级\",...}"}],
 "isError":false}
```

`text` 里是 JSON 字符串，字段与 HTTP API 一致（见 [USAGE](USAGE.md)）。除 `verdict / quality / scores_by_rung` 外，0.2.0 起还返回 `attribution`（L0/L4 分数、首次翻转档位、margin 增益）与 `provenance`（权重 SHA-256、版本、阈值）；agent 可以用 `attribution.first_flip` 直接解释“为什么这张卡翻阳”。`isError=true` 时 `text` 含 `reason` 与 `message`。

> 文件访问边界：0.2.1 起，本地路径必须落在 `READLADDER_ALLOWED_ROOTS` 内；默认只有当前工作目录与自带 `samples/`。未授权路径会返回 `PermissionError`，批次 `pattern` 含 `..` 也会被拒绝。详见 [SECURITY](../SECURITY.md)。

## 4. 宿主注册

### Claude Code

```bash
claude mcp add readladder -- python -m readladder.mcp_server
```

Windows 若 `python` 不在 PATH，用绝对路径：

```bash
claude mcp add readladder -- "C:\Path\to\python.exe" -m readladder.mcp_server
```

### Cursor

`~/.cursor/mcp.json`（或项目 `.cursor/mcp.json`）：

```json
{"mcpServers":{"readladder":{"command":"python","args":["-m","readladder.mcp_server"]}}}
```

### Claude Desktop

`claude_desktop_config.json`：

```json
{"mcpServers":{"readladder":{"command":"python","args":["-m","readladder.mcp_server"]}}}
```

### DSH / 其他支持 skill 的宿主

仓库自带 `SKILL.md`。安装到个人技能目录：

```powershell
powershell -ExecutionPolicy Bypass -File scripts\install_skill.ps1
```

默认复制到 `%USERPROFILE%\.dsh\skills\readladder\`；也可手动复制 `SKILL.md` 到宿主的 skills 目录。

## 5. 安全与边界

- **本地执行 + 路径白名单**：`readladder_read_image` / `readladder_read_batch` / `readladder_colorcard` 都先解析 `realpath`，再检查是否在 `READLADDER_ALLOWED_ROOTS` 内；未设置时只允许当前工作目录与自带 `samples/`。
- **显式授权**：Windows 用 `set READLADDER_ALLOWED_ROOTS=D:\cases;E:\reference`；macOS/Linux 用冒号分隔。不要把整个用户主目录或磁盘根目录加进去。
- **健康检查**：`readladder_health` 返回 `path_roots`，可在宿主里核对当前授权范围。
- **不做网络请求**：不下载权重、不上传图片。
- **不做临床结论**：返回的是等级与色差，不是诊断；`abstain=true` 必须走人工。
- **大图限制**：单张解码后超过约 4000 万像素会先缩小到长边 2600；批量默认 200 张。

## 6. 排错

| 现象 | 原因 | 处理 |
|---|---|---|
| 宿主报 `UnicodeDecodeError` | 客户端按 GBK 解码了 UTF-8 帧 | 升级到 0.1.1+，server 已强制 `sys.stdout.buffer` UTF-8 |
| `card_not_found` | 画面里没有字标 / 卡太远 / 太糊 | 重拍，卡盒占画面 1/4 以上 |
| `unknown_or_expired_reference` | HTTP 参照 id 过期（6 小时）或进程重启 | 重新 `POST /api/reference`；MCP 的 `reference_path` 不受此限 |
| `no_swatches_found` | 参照图没有 ≥2 个可区分色块 | 裁到色卡本体，或改用 `order=luma` |
| 首次调用 10 秒以上 | 冷启动加载 OpenCV 与模板 | 正常，之后单例 3–5 秒 |
