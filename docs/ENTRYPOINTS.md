# 全部入口索引

ReadLadder 0.2.1 的入口分四层：**直接体验 → 装到本机 → 接进 Agent → 文档与发布**。这一页把每个入口对应的文件、打开方式与验证方法放在一起，README 只保留一屏摘要。

## 0. 一页看懂

| 层 | 入口 | 适合谁 | 需要什么 |
|---|---|---|---|
| 直接体验 | [公网永久入口](https://gongqixian.github.io/readladder/?v=5) | 第一次看项目的人 | 浏览器；不随本机状态 |
| 直接体验 | [单文件离线版](https://gongqixian.github.io/readladder/offline.html) | 现场 / 无网演示 | 一个 HTML |
| 装到本机 | [Windows 一键包](https://github.com/gongqixian/readladder/releases/latest) | 想用完整能力、不想装 Python | 解压 + 双击 |
| 装到本机 | [pip / 源码](#2-装到本机) | 开发者、要改代码 | Python 3.9+ |
| 接进 Agent | [MCP 五工具](#3-接进-Agent) | Claude / Cursor / DSH / WorkBuddy | 任意 stdio MCP 宿主 |
| 接进 Agent | [Agent Skill](https://github.com/gongqixian/readladder/blob/main/SKILL.md) | 想让 agent 知道何时读卡、怎么解释 | 技能目录 |
| 接进 Agent | [WorkBuddy 插件](https://github.com/gongqixian/readladder/tree/main/integrations/workbuddy) | CodeBuddy / WorkBuddy 桌面端 | 插件市场或本地目录 |
| 文档 | [技术报告](https://github.com/gongqixian/readladder/blob/main/docs/report/ReadLadder-technical-report-zh.docx) | 想看实验、CI、负结果 | Word |
| 文档 | [模型卡](https://github.com/gongqixian/readladder/blob/main/MODEL_CARD.md) | 想知道权重、训练数据、适用边界 | 浏览器 |

## 1. 直接体验（零安装）

### 1.1 公网永久入口

**打开**：<https://gongqixian.github.io/readladder/?v=5>

GitHub Pages 静态托管，电脑休眠、关机不影响页面访问；本机 `127.0.0.1:8770` 只是完整版，随本机状态。

- 与本机完整版**共用同一份** [`readladder/ui.html`](../readladder/ui.html)：双 tab、上传区、参照色阶、结果表、五档详情、CSV 都一样。
- 在线适配层在 [`web/online_adapter.js`](../web/online_adapter.js)：把 `/api/read`、`/api/reference` 换成浏览器内计算，不改 UI。
- 示例照片与预计算读数在 [`web/sample_data.js`](../web/sample_data.js)，点「用示例照片试一下」不再发起第二次网络请求，避免 Pages 偶发 reset。
- 上传自己的照片时，用鼠标点卡盒四角代替服务端的自动字标检测与 ECC；读数仍走同一套 L4 + 80 维 + 冻结权重。

**边界**：在线版不做 PDF / 线条卡参照、不做批量、不做 MCP；这些在本机完整版（需开机）。

### 1.2 单文件离线版

**打开**：<https://gongqixian.github.io/readladder/offline.html>（另存为 `.html` 后双击）

- 由 [`web/offline.html`](../web/offline.html) 生成，UI、模型权重、示例数据全部内联在一个文件里。
- 不需要网络、不需要 Python；现场演示时最稳。
- 文件较大（约 300 KB + UI），是因为示例照片和模型权重都打包进去了。

### 1.3 静态站与镜像

| 入口 | URL | 用途 |
|---|---|---|
| 公网永久入口（GitHub Pages） | <https://gongqixian.github.io/readladder/> | 在线演示、离线页、README 镜像；不随本机状态 |
| jsDelivr 备用 | <https://cdn.jsdelivr.net/gh/gongqixian/readladder@gh-pages/> | github.io 被网络重置时的镜像 |
| README 镜像 | <https://gongqixian.github.io/readladder/readme.html> | github.com 打不开时读完整说明 |

## 2. 装到本机

### 2.1 Windows 一键包（推荐给非开发者）

1. 打开 [Release v0.2.1](https://github.com/gongqixian/readladder/releases/tag/v0.2.1)。
2. 下载 `readladder-0.2.1-win.zip`（约 70 MB）。
3. 解压到任意目录，得到：

```
ReadLadder/
  ReadLadder.exe          ← 双击这个
  python/                 ← 内置 Python 3.12 + pythonw
  pylibs/                 ← numpy / OpenCV / PyMuPDF
  readladder/             ← 包本体
  scripts/
  docs/
  samples/
```

4. 双击 `ReadLadder.exe`。它会启动 `pythonw scripts/start_platform.py 8770`，探测端口，然后打开本机地址 `http://127.0.0.1:8770`；仅本机运行时可访问，休眠/关机后断，公网入口见 §1.1。全程无终端窗口。
5. 若 SmartScreen 拦截：更多信息 → 仍要运行；若 exe 被安全软件拦截，可双击 `scripts\start_platform.vbs`（同样不弹黑框）。

**校验下载**：Release 页的 `SHA256SUMS.txt` 含 Windows 包与源码包的 sha256；PowerShell 可用 `Get-FileHash .\readladder-0.2.1-win.zip -Algorithm SHA256` 对照。

### 2.2 pip（macOS / Linux / 已有 Python）

```bash
python -m pip install "readladder[pdf] @ git+https://github.com/gongqixian/readladder.git"
python -m readladder --version
python -m readladder serve --open      # http://127.0.0.1:8770
```

只装最小依赖（不读 PDF）：

```bash
python -m pip install "readladder @ git+https://github.com/gongqixian/readladder.git"
```

### 2.3 源码开发

```bash
git clone https://github.com/gongqixian/readladder.git
cd readladder
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
python -m pip install -U pip
python -m pip install -e ".[pdf,dev]"
python -m readladder serve --open
```

九个测试一键运行（不依赖 GPU / 外部权重）：

```bash
python scripts/verify_all.py
```

它依次跑核心判读、通用色卡、参照格式回归、HTTP、MCP、MCP 路径边界、阈值重标定、Python↔浏览器权重一致性、公共基准，并检查版本号与文档是否一致。

### 2.4 本地平台的边界

| 能力 | 在线 / 离线 | 本地完整版 |
|---|---|---|
| 通用比色卡（图片 / JSON 参照） | 有 | 有 |
| 通用比色卡（PDF / 线条卡参照） | 无 | 有 |
| Flu A+B 示例 | 有（内联结果） | 有（实时计算） |
| Flu A+B 上传 | 有（手动点四角） | 有（自动字标 + ECC） |
| 批量、CLI、MCP | 无 | 有 |

## 3. 接进 Agent

### 3.1 MCP 五工具

**入口**：`python -m readladder.mcp_server`（stdio，JSON-RPC 2.0，换行分隔，协议 `2024-11-05`）。

| 工具 | 输入 | 输出 |
|---|---|---|
| `readladder_read_image` | `image_path` | Flu A+B 阴阳性、等级 ±1、质量告警、五档分数 |
| `readladder_read_image_base64` | `image_base64` | 同上，适合只能传内存数据的宿主 |
| `readladder_read_batch` | `directory`, `pattern`, `limit` | 逐文件结论 |
| `readladder_colorcard` | `image_path`, `reference_path`, `order` | 任意色卡/试纸的整数等级、ΔE00、次近等级、弃权 |
| `readladder_health` | — | 版本、可用模式、调用计数 |

**通用配置**（Claude Desktop / Cursor / 其它 stdio 宿主）：

```json
{
  "mcpServers": {
    "readladder": {
      "command": "python",
      "args": ["-m", "readladder.mcp_server"]
    }
  }
}
```

**Windows 一键包**：把 `command` 改成 `C:\\path\\to\\ReadLadder\\python\\python.exe`，`env.PYTHONPATH` 改成 `C:\\path\\to\\ReadLadder`，并保留 `PYTHONIOENCODING=utf-8`。完整片段见 [`integrations/mcp-stdio.json`](../integrations/mcp-stdio.json)。

### 3.2 DSH（DeepSeek Harness）

**方式 A（推荐）**：Settings → MCP 服务器 → 添加，transport `stdio`，command 用本机 Python，args `-m readladder.mcp_server`，env 设 `PYTHONPATH` 与 `PYTHONIOENCODING=utf-8`。

**方式 B**：把 [`integrations/dsh-mcp.patch.yml`](../integrations/dsh-mcp.patch.yml) 的 `mcp` 条目并入 `~/.dsh/profiles/desktop/cordis.patch.yml`，重启 DSH。

### 3.3 Agent Skill

**文件**：[`SKILL.md`](../SKILL.md)

**安装（DSH）**：

```powershell
powershell -ExecutionPolicy Bypass -File scripts\install_skill.ps1
```

默认复制到 `%USERPROFILE%\.dsh\skills\readladder\`。技能不是工具本身，它告诉 agent：什么图该走通用模式、什么图该走 Flu A+B、怎么读 `abstain`、什么时候必须让用户重拍。其它宿主把 `SKILL.md` 放进对应 skills 目录即可。

### 3.4 WorkBuddy / CodeBuddy 插件

**目录**：[`integrations/workbuddy/`](../integrations/workbuddy/)

插件包已经同时包含 MCP 配置与技能：

```
integrations/workbuddy/.workbuddy-plugin/
  plugin.json
  mcp-config.json
  skills/readladder/SKILL.md
```

**桌面端**：专家·技能·连接器 → 连接器 → 自定义连接器 → 添加 MCP，粘贴 [`integrations/mcp-stdio.json`](../integrations/mcp-stdio.json)，保存后点“信任”。

**CLI 插件**（把 `<REPO>` 换成本仓库路径）：

```powershell
codebuddy plugin marketplace add <REPO>\integrations\workbuddy
codebuddy plugin install readladder@<marketplace-name>
codebuddy plugin validate readladder
```

### 3.5 其它宿主

- **Claude Code**：`claude mcp add readladder -- python -m readladder.mcp_server`
- **自写 agent**：任何支持 MCP stdio 的宿主，照抄 `command / args / env` 即可。

## 4. 文档与报告

| 文档 | 内容 |
|---|---|
| [INSTALL.md](INSTALL.md) | 三条安装路径、启动、验证、依赖、卸载 |
| [USAGE.md](USAGE.md) | 浏览器两种模式、参照拍摄、CLI、CSV、HTTP API、错误码 |
| [MCP.md](MCP.md) | 五工具参数、返回格式、宿主注册、安全与排错 |
| [BENCHMARKS.md](BENCHMARKS.md) | 主表、CI、逐例翻转、拒识、两点标定、跨中心、负结果 |
| [ARCHITECTURE.md](ARCHITECTURE.md) | 两条路径、L0–L4、特征、权重、阈值、模块 |
| [FAQ.md](FAQ.md) | 与商用 App 的区别、准确率口径、为什么不用 VLM、能否读别的卡 |
| [MODEL_CARD.md](../MODEL_CARD.md) | 权重、训练数据、指标、适用边界、伦理 |
| [DATA.md](../DATA.md) | 389 例 / 3,403 张的构成、哪些能复现、哪些不能 |
| [SECURITY.md](../SECURITY.md) | 本地优先、Docker 暴露风险、MCP 文件访问边界 |
| [CONTRIBUTING.md](../CONTRIBUTING.md) | 九个测试、基准、提交检查清单 |
| [benchmarks/REPORT.md](../benchmarks/REPORT.md) | 公共基准最近一次 5/5 结果 |
| [技术报告](report/ReadLadder-technical-report-zh.docx) | 7 章 / 13 表 / 2 图，含完整实验与失败归因 |
| [一页纸](report/ReadLadder-one-pager-zh.docx) | 一句话 + 五档表 + 四个数字 + 三条边界 |
| [CHANGELOG](../CHANGELOG.md) | 0.1.0 → 0.2.1 的变更 |

## 5. 仓库文件对照

| 入口 | 文件 |
|---|---|
| 在线页 | `web/index.html`、`web/online_adapter.js`、`web/sample_data.js` |
| 单文件离线页 | `web/offline.html` |
| README 镜像 | `web/readme.html`（由 README.md 生成） |
| 本机完整版 UI | `readladder/ui.html` |
| HTTP 服务 | `readladder/server.py` |
| CLI | `readladder/cli.py` |
| MCP | `readladder/mcp_server.py` |
| 通用比色卡内核 | `readladder/colorcard.py` |
| Flu A+B 内核 | `readladder/core.py` |
| Skill | `SKILL.md`、`scripts/install_skill.ps1` |
| WorkBuddy 插件 | `integrations/workbuddy/.workbuddy-plugin/` |
| DSH 配置 | `integrations/dsh-mcp.patch.yml` |
| 通用 MCP JSON | `integrations/mcp-stdio.json` |
| Windows 启动器源码 | `scripts/launcher.cs`（Release 内为 `ReadLadder.exe`） |
| 架构图 | `docs/images/architecture.svg` |
| 平台 GIF | `docs/images/demo.gif` |

## 6. 三分钟验收

```bash
# 1) 本地服务起来了吗
curl http://127.0.0.1:8770/api/health

# 2) 九个测试 + 公共基准（verify_all 已包含基准）
python scripts/verify_all.py

# 3) CLI 读一张样例
python -m readladder read samples/sample_01.jpg --json

# 4) MCP 握手与工具列表
python tests/test_mcp.py
```

期望：`sample_01` 返回甲流阳性（约 9 级）、乙流阴性（1 级）；`/api/health` 返回 `status: ok` 与版本 `0.2.1`。

## 7. 版本与发布

- 版本：`0.2.1`（2026-11）。
- Windows 包：`readladder-0.2.1-win.zip`，内置 Python 运行时与 PyMuPDF；解压即可用。
- 源码包：`readladder-0.2.1.zip`，不含内置 Python；用 pip 安装依赖。
- 校验：Release 的 `SHA256SUMS.txt`。
- 许可：MIT；示例照片仅用于测试，原始临床影像不随仓库分发。