<div align="center">

# ReadLadder · 比色卡判读平台

**手机拍一张色卡 / 试纸 + 一张参照，读出整数等级、CIEDE2000 色差与弃权建议。**

[![Release](https://img.shields.io/github/v/release/gongqixian/readladder?color=2f6f4e)](https://github.com/gongqixian/readladder/releases/latest)
[![Online](https://img.shields.io/badge/online-live-2f6f4e)](https://gongqixian.github.io/readladder/?v=5)
[![Python](https://img.shields.io/badge/python-3.9%2B-3776ab)](pyproject.toml)
[![MCP](https://img.shields.io/badge/MCP-5%20tools-6b4fbb)](docs/MCP.md)
[![Agent Skill](https://img.shields.io/badge/agent-skill-6b4fbb)](SKILL.md)
[![License](https://img.shields.io/badge/license-MIT-black)](LICENSE)

[**▶ 在线体验**](https://gongqixian.github.io/readladder/?v=5) · [**⬇ Windows 一键包**](https://github.com/gongqixian/readladder/releases/latest) · [**🧩 MCP 插件**](docs/MCP.md) · [**🧠 Agent Skill**](SKILL.md) · [**📄 技术报告**](docs/report/ReadLadder-technical-report-zh.docx)

</div>

> **30 秒**：打开在线页，点「用示例照片试一下」，直接得到甲流/乙流读数。不需要终端，不需要装 Python。
>
> **只想看这个项目解决了什么**：同一张现场照片、同一个冻结模型，只改输入处理，甲流阳性判读 AUC 从 **0.679 升到 0.852**、准确率从 **0.650 升到 0.917**；把权重原样搬到另一家医院，排序还在（AUC 0.710），但阈值全废（灵敏度 0.222）。这类结论在只报一个总分的评测里看不到。
>
> **GitHub 页面打不开？** github.com 在部分网络下会连接超时；完整 README 镜像在 [gongqixian.github.io/readladder/readme.html](https://gongqixian.github.io/readladder/readme.html)，内容与图片一致。
>
> **公网永久入口**：[gongqixian.github.io/readladder/?v=5](https://gongqixian.github.io/readladder/?v=5)。GitHub Pages 静态托管，不随本机休眠/关机；`127.0.0.1:8770` 只是本机完整版。

---

## 30 秒看懂

<img src="docs/images/demo.gif" width="1200" alt="本机完整版真实运行：同一张照片、五档输入、五档分数">

同一张 S008 现场照片，同一个冻结模型：L0 原图判为阴性，L4 光度归一后判为甲流阳性。中间四档没有换模型、没有调阈值、没有加数据。GIF 由本机完整版的真实运行画面逐帧合成，点结果行可展开 L0–L4 五档。

## 全部入口（一屏找齐）

下面每一行都对应仓库里的文件或 GitHub Release；完整路径与验证命令见 [docs/ENTRYPOINTS.md](docs/ENTRYPOINTS.md)。

### 直接体验（零安装）

| 入口 | 打开 | 是什么 |
|---|---|---|
| **公网永久入口（推荐先看）** | [gongqixian.github.io/readladder/?v=5](https://gongqixian.github.io/readladder/?v=5) | GitHub Pages 静态托管，不随本机状态；与本机完整版共用同一份 UI；示例数据已内联，点「用示例照片试一下」即出结果 |
| **单文件离线版** | [offline.html](https://gongqixian.github.io/readladder/offline.html) | 一个 HTML，保存后双击；现场/无网也能用 |
| **README 镜像** | [readme.html](https://gongqixian.github.io/readladder/readme.html) | GitHub 打不开时的完整项目说明 |
| **备用镜像** | [cdn.jsdelivr.net/gh/gongqixian/readladder@gh-pages](https://cdn.jsdelivr.net/gh/gongqixian/readladder@gh-pages/) | github.io 被网络重置时的静态站备份 |

### 装到本机（完整能力）

| 入口 | 打开 / 命令 | 说明 |
|---|---|---|
| **Windows 完整版** | [Release: `readladder-0.2.1-win.zip`](https://github.com/gongqixian/readladder/releases/latest) | 解压后双击 `ReadLadder\ReadLadder.exe`；内置 Python、numpy/OpenCV、PyMuPDF；无终端、无需联网 |
| **pip（macOS / Linux）** | `python -m pip install "readladder[pdf] @ git+https://github.com/gongqixian/readladder.git"` | 已有 Python 的环境；获得 CLI、HTTP、MCP |
| **源码开发** | `git clone …` + `pip install -e ".[pdf,dev]"` | 可跑九个契约测试与公共基准、改 README/UI/模型 |
| **本地完整版（需开机）** | [http://127.0.0.1:8770](http://127.0.0.1:8770) | 仅本机运行时可访问，休眠/关机后断；比在线版多自动字标、ECC、PDF 参照、批量 |

### 接进 Agent（MCP / Skill / 插件）

| 入口 | 文件 / 命令 | 能力 |
|---|---|---|
| **MCP 服务器（5 工具）** | [docs/MCP.md](docs/MCP.md) · [integrations/mcp-stdio.json](integrations/mcp-stdio.json) | `read`, `read_base64`, `batch`, `colorcard`, `health`；stdio JSON-RPC 2024-11-05 |
| **Agent Skill** | [SKILL.md](SKILL.md) · [scripts/install_skill.ps1](scripts/install_skill.ps1) | 装到技能目录后，agent 知道何时调用、怎么解读、何时拒识 |
| **WorkBuddy / CodeBuddy 插件** | [integrations/workbuddy](integrations/workbuddy) | `plugin.json` + `mcp-config.json` + `skills/readladder` 一整包 |
| **DSH（DeepSeek Harness）** | [integrations/dsh-mcp.patch.yml](integrations/dsh-mcp.patch.yml) | Settings 添加，或并入 `cordis.patch.yml` |
| **通用 MCP JSON** | [integrations/mcp-stdio.json](integrations/mcp-stdio.json) | Claude Desktop / Cursor / 其它支持 stdio 的宿主 |

### 文档、报告与发布

| 想找什么 | 文件 |
|---|---|
| 安装 / 启动 / 排错 | [docs/INSTALL.md](docs/INSTALL.md) |
| 平台用法 / HTTP API / CSV 字段 | [docs/USAGE.md](docs/USAGE.md) |
| MCP 五工具、宿主注册、错误码 | [docs/MCP.md](docs/MCP.md) |
| 全部指标、拒识曲线、跨中心、负结果 | [docs/BENCHMARKS.md](docs/BENCHMARKS.md) |
| 两条路径、L0–L4、特征与阈值 | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| 常见问题与边界 | [docs/FAQ.md](docs/FAQ.md) |
| 技术报告（7 章 / 13 表 / 2 图） | [ReadLadder-technical-report-zh.docx](docs/report/ReadLadder-technical-report-zh.docx) |
| 一页纸摘要 | [ReadLadder-one-pager-zh.docx](docs/report/ReadLadder-one-pager-zh.docx) |
| 变更记录 | [CHANGELOG.md](CHANGELOG.md) |
| 发布包与 sha256 | [Release v0.2.1](https://github.com/gongqixian/readladder/releases/tag/v0.2.1) · [SHA256SUMS.txt](https://github.com/gongqixian/readladder/releases/download/v0.2.1/SHA256SUMS.txt) |

## 这是什么

手机拍一张试纸或色卡，最难的不是“看出颜色”，而是**说清这个读数有多可信**。ReadLadder 把这件事拆成两条路：

- **通用模式（reference-driven）**：你上传要判读的照片，再上传一张**比色示例**——色卡照片、分级试纸、说明书里的 PDF 页，或之前保存的色阶 JSON。参照定义了 1…N 级的颜色，平台把样品显色区匹配到这套色阶上，给出**最接近的整数等级、CIEDE2000 色差、次近等级与弃权建议**。不依赖品牌、不依赖固定卡型、不需要训练。
- **Flu A+B 专用模式（validated）**：针对甲/乙型流感抗原检测卡的冻结读出模型，输出阴阳性 + 1–10 整数等级（附 ±1 区间）、质量告警与 L0–L4 五档归因。全部指标由 60 例真实临床手机照留一交叉验证给出。

两种模式共用一套内核：白平衡 → 卡面定位 → 显色区定位 → 颜色匹配或冻结读出 → 质量与弃权。**所有计算在本机完成**，照片不上传。

> 这不是医疗器械，也不做诊断。它做的是“把一张照片变成可复核的读数”，并明确告诉你哪些读数不该被采信。

## 0.2.1 新增了什么

0.2.1 不改变模型，只把工程边界补齐：**参照格式有回归测试、浏览器与 Python 有权重一致性测试、MCP 有路径白名单、版本与发布有一键自检**。自检同时覆盖 Python/JS 语法与三份生成页面的版本一致性。

| 新增 | 落点 | 现在是什么样 |
|---|---|---|
| **参照格式回归** | `tests/test_reference_formats.py` | 合成矢量 PDF 10 条 + 线条卡 10 级，覆盖两个曾经“参照载入失败”的格式 |
| **Python ↔ 浏览器权重一致性** | `tests/test_model_parity.py` | 逐项比对 80 维 A/B 权重、bias、mu、sd 与 7 个等级切点；线上示例不会悄悄漂移 |
| **一键自检** | `scripts/verify_all.py` | 九个测试 + 公共基准 + 语法检查 + 生成物版本一致性 + 权重 provenance；失败即非零退出 |
| **MCP 路径白名单** | `readladder/mcp_server.py` | 默认只读工作目录与自带 samples；`READLADDER_ALLOWED_ROOTS` 显式授权，`..` 批次模式直接拒绝 |

## 0.2.0 新增了什么（历史）

0.1.1 把能力装进了四个入口；0.2.0 让每个读数**可审计、可重标定、可回归**：

| 新增 | 落点 | 现在是什么样 |
|---|---|---|
| **输入条件归因写进每条结果** | `readladder/core.py` → `attribution` | 每通道给出 L0/L4 分数、是否翻转、首次翻转档位与 margin 增益；UI 显示「L0 阴 → L2 翻阳」，CLI 追加同一句，批量 CSV 有 `A_effect` / `A_first_flip` |
| **重拍建议，而不是一串 flag** | `core.py` → `quality.advice` | `retake_closer` / `retake_sharper` / `retake_glare` / `retake_alignment` / `retake_card_not_found`，每个带中英文动作 |
| **权重哈希与阈值随结果返回** | `core.py` → `provenance` | 模型文件名、SHA-256、版本、弃权/质量阈值、五档定义；报告里引用数字时可追溯到具体权重 |
| **跨中心阈值重标定** | `readladder calibration` | 给定带标签 CSV 与目标特异度，选出阈值；支持按中心分组。把「排序可迁移、阈值不可迁移」变成一条命令 |
| **公共回归基准** | `benchmarks/run_public.py` | 合成 10 色块卡、10 线条卡、10 条矢量 PDF、四张脱敏样例、权重哈希，5/5 才通过；输出 JSON + Markdown |

> 权重和 L0–L4 定义与 0.1.1 完全相同；新增字段全部是增量，旧 JSON 消费方不受影响。

### 0.1.1 已整合

0.1.1 的重点不是再加一个模型，而是把**同一套能力装进不同入口**，并让每个入口都能被验证：

| 改进 | 落点 | 现在是什么样 |
|---|---|---|
| **在线 / 离线 / 本地共用一套 UI** | `readladder/ui.html` · `web/index.html` · `web/offline.html` | 双 tab、上传区、参照色阶、结果表、五档详情、CSV 完全同构；适配层只把服务端调用换成浏览器内计算 |
| **示例结果内联，在线页不再“过一会儿就失效”** | `web/sample_data.js` · `web/sample_result.json` | 示例照片与预计算读数一起打包；点按钮不再依赖第二次网络请求 |
| **README 里的 GIF 是真实平台画面** | [docs/images/demo.gif](docs/images/demo.gif) | 4 帧、1200×808，由本机完整版的真实操作逐帧合成，不是静态摆拍 |
| **架构图改为矢量图并放大** | [docs/images/architecture.svg](docs/images/architecture.svg) | 1400×820，README 中按 1200 宽显示，缩放不糊 |
| **PDF 参照直接读矢量色条** | `readladder/colorcard.py` → `extract_pdf_palette` | 不渲染整页、不靠 OCR；BLUE LATEX 色卡实测 10 级，浅→深顺序正确 |
| **线条型色卡也能读** | `readladder/colorcard.py` → `extract_line_levels` | 红色橡胶色卡实测 10 条、步长 109 px；不再是“参照载入失败” |
| **Web 导出 CSV 表头中文化** | `readladder/ui.html` | 文件名 / 结论 / 甲流等级 / 甲流阳性 / … / 质量标记 / 耗时(ms) |
| **Windows 双击即用，无终端** | `scripts/launcher.cs` · Release 内 `ReadLadder.exe` | 原生 winexe：起 `pythonw`、探测 8770、开浏览器；不用命令行 |
| **Agent 入口齐全** | `SKILL.md` · `integrations/` · `readladder/mcp_server.py` | 5 个 MCP 工具、Agent Skill、WorkBuddy/CodeBuddy 插件、DSH 配置四件套 |
| **文档镜像与发布校验** | `docs/` · `web/readme.html` · `SHA256SUMS.txt` | GitHub 打不开也能读；Windows / 源码包均有 sha256 |

## 为什么值得一看

1. **可归因，而不只是一个准确率。** Flu A+B 路径把同一张照片拆成 L0–L4 五档输入（原图 / 裁卡 / 字标归一 / ECC 精修 / 光度归一），同一个冻结模型各读一次。甲流阳性判读 AUC 从 **0.679 升到 0.852**、准确率 **0.650 → 0.917**，权重一次没改。这说明错误来自采集管线，而不是模型容量——这类结论在只报一个总分的评测里看不到。
2. **不伪造精度。** 平台对外只报整数等级：1–10 级直接做保序回归，±1 级命中只有 0.43；改成 8 档经验映射后是 0.83 / 0.78。所以 UI、CLI、CSV 全部输出 `9 级 ±1`，不输出两位小数。
3. **弃权是一等公民。** 通用模式在色差太近（margin < 2）或太远（ΔE > 12）时直接判“需人工复核”；Flu A+B 模式在 |score| < 0.35 时弃权。宁可少答，不假装确定。
4. **一套内核，四层入口。** 浏览器平台、命令行批量、MCP 五工具、Agent Skill / 插件共用同一个包；不是四个各写一遍的演示。

## 60 秒上手

**Windows（下载即用，无终端）**

1. 到 [Releases](https://github.com/gongqixian/readladder/releases/latest) 下载 `readladder-0.2.1-win.zip`，解压到任意目录。
2. 双击 `ReadLadder\ReadLadder.exe`。压缩包内已含 Python 运行时与 numpy/OpenCV/PyMuPDF，不需要另装 Python、不联网；双击后不会弹出终端窗口，浏览器会自动打开。若系统拦截 exe，可改双击 `ReadLadder\scripts\start_platform.vbs`。
3. 浏览器自动打开本机地址 [http://127.0.0.1:8770](http://127.0.0.1:8770)。仅本机运行时可访问；休眠/关机后断，公网入口见上。已在运行则只开浏览器，不会重复起服务。

**macOS / Linux**

```bash
python -m pip install "readladder[pdf] @ git+https://github.com/gongqixian/readladder.git"
python -m readladder serve --open
```

**从源码（开发）**

```bash
git clone https://github.com/gongqixian/readladder.git
cd readladder
python -m pip install -e ".[pdf,dev]"
python -m readladder serve --open
```

## 平台怎么用

平台有两个 tab：**通用比色卡** 与 **Flu A+B 模型（已验证）**。

### 通用比色卡：两个上传区

![两个上传区](docs/images/ui-zones.png)

| 区域 | 放什么 | 支持格式 |
|---|---|---|
| **1 · 原始图片** | 要判读的样品照片；可多选，也可选整个文件夹 | jpg / png |
| **2 · 比色示例** | 定义等级的那张参照 | jpg / png / **PDF**（指定页渲染）/ 色阶 **JSON** |

参照载入后会显示抽到的色阶条、级数与来源。**少于 2 级会被拒绝**——单色参照无法定义序数。色阶顺序两种：

- `reading`：按版面阅读顺序（左→右、上→下），适合印刷分级卡；
- `luma`：按明度由浅到深，适合单列试纸。

点「开始判读」后逐张上传到本机服务，结果显示为：

![判读结果](docs/images/ui.png)

| 列 | 含义 |
|---|---|
| 等级 | 最接近的整数等级 / 参照总级数（如 `7 / 10 级`） |
| 参照色 / 样品色 | 两个色块 + hex，用来核对读的是哪一块颜色 |
| ΔE00 | 与最近参照色的 CIEDE2000；括号里是次近等级与距离 |
| 判定 | `匹配`，或 `需人工复核`（margin < 2 或最佳 ΔE > 12） |

右上角可导出 CSV；页脚常驻显示“照片只在本机计算”。

### Flu A+B：专用模型

![Flu A+B 模型](docs/images/ui-model.png)

上传单张或多张检测卡照片，点行展开可以看到 L0–L4 五档裁剪、每档的 A/B 分数、字标匹配度与对齐残差。等级、±1 区间与质量告警都来自冻结权重，不需要联网。

## 结果怎么读

### 通用模式（JSON）

```json
{
  "ok": true,
  "level": 7,
  "palette_n": 10,
  "reference_hex": "#735F8E",
  "sample_hex": "#756191",
  "delta_e": 0.83,
  "runner_up_level": 6,
  "runner_up_delta_e": 7.7,
  "margin": 6.86,
  "abstain": false
}
```

- **level / palette_n**：`7 / 10 级`。等级是整数，不四舍五入成小数分数。
- **delta_e**：与最近参照色的色差。< 2 肉眼几乎同色；2–12 可判但需说明；> 12 表示样品显色落在参照色阶之外。
- **margin**：最佳与次近色差之差。< 2 时等级不可靠，应回答“介于 X 与 Y 级之间”。
- **abstain**：`true` 时直接给“需人工复核”，不要替用户定级。

### Flu A+B（JSON，节选）

```json
{
  "summary": "甲流阳性 9 级 · 乙流阴性 1 级",
  "verdict": {
    "A": { "positive": true, "grade": 9, "grade_range": [8, 10], "score": 2.77, "probability": 0.94, "abstain": false },
    "B": { "positive": false, "grade": 1, "grade_range": [1, 2], "score": -1.94, "probability": 0.13, "abstain": false }
  },
  "quality": { "flags": [], "wordmark_score": 0.73, "alignment_cc": 0.83, "sharpness": 45.3, "glare_ratio": 0.0 },
  "scores_by_rung": { "L0": [-4.81, -4.47], "L4": [2.77, -1.94] }
}
```

`score` 是内部线性读数，只用于解释与排序，**不对用户报小数**；对外口径是“阴阳性 + 等级 ±1 + 是否弃权”。质量告警（`wordmark_weak` / `alignment_weak` / `blurry` / `glare`）出现时，结论不可信。

## 命令行

```bash
# 只提取色阶，保存后复用（图像 / PDF / JSON）
python -m readladder reference chart.pdf --out chart.json
python -m readladder reference strip.jpg --order luma

# 用同一参照批量判读整个目录
python -m readladder colorcard --reference chart.png photos/ --out levels.csv
python -m readladder colorcard --reference chart.json photos/S008.jpg --json

# Flu A+B 专用模型
python -m readladder read photos/S008.jpg --json
python -m readladder batch photos/ --out cohort.csv
python -m readladder serve --port 8770 --open
```

`colorcard` 的 CLI CSV 字段：`file,ok,level,reference_hex,sample_hex,delta_e,verdict`（字段名保留英文，方便脚本消费）；Web 平台导出的 CSV 表头已中文化。

## 接进 Agent

### 5 个 MCP 工具

```bash
python -m readladder mcp     # stdio JSON-RPC，协议 2024-11-05
```

| 工具 | 参数 | 用途 |
|---|---|---|
| `readladder_read_image` | `image_path` | Flu A+B 判读（路径） |
| `readladder_read_image_base64` | `image_base64` | Flu A+B 判读（data URL / base64） |
| `readladder_read_batch` | `directory`, `pattern`, `limit` | 目录批量判读 |
| **`readladder_colorcard`** | `image_path`, `reference_path`, `order` | **任意色卡 / 试纸 + 参照** |
| `readladder_health` | — | 版本、可用模式 |

注册（Claude Desktop / Cursor / 任何 MCP 客户端）：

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

Windows 一键包用包内 Python（`command` 换成 `C:\\path\\to\\ReadLadder\\python\\python.exe`，`env.PYTHONPATH` 换成 `C:\\path\\to\\ReadLadder`）；pip 安装则上面的通用写法即可。

### 四种宿主入口

| 宿主 | 怎么接 |
|---|---|
| **Claude Code** | `claude mcp add readladder -- python -m readladder.mcp_server` |
| **DSH** | Settings → MCP 服务器 → 添加；或把 [integrations/dsh-mcp.patch.yml](integrations/dsh-mcp.patch.yml) 并入 `cordis.patch.yml` |
| **WorkBuddy / CodeBuddy** | 桌面端「专家·技能·连接器 → 自定义连接器」粘贴 [mcp-stdio.json](integrations/mcp-stdio.json)；CLI 插件包在 [integrations/workbuddy](integrations/workbuddy) |
| **Agent Skill** | 运行 [scripts/install_skill.ps1](scripts/install_skill.ps1)，把 [SKILL.md](SKILL.md) 装到 `~/.dsh/skills/readladder`；其它宿主可手动复制 |

更多宿主、返回格式与排错见 [docs/MCP.md](docs/MCP.md)；WorkBuddy 插件结构见 [integrations/README.md](integrations/README.md)。

## 精度与验证

### Flu A+B：五档输入对照（n=60，留一交叉验证）

| 目标 | 档位 | AUC [95% CI] | 准确率 | 灵敏度 | 特异度 |
|---|---|---|---|---|---|
| 甲流 | L0 原图 | 0.679 [0.525, 0.825] | 0.650 | 0.381 | 0.795 |
| 甲流 | L4 光度归一 | **0.852 [0.709, 0.968]** | **0.917** | 0.810 | 0.974 |
| 乙流 | L0 原图 | 0.558 [0.365, 0.733] | 0.683 | 0.476 | 0.795 |
| 乙流 | L4 光度归一 | **0.814 [0.687, 0.919]** | **0.783** | 0.667 | 0.846 |

逐例核对：甲流 L0 判错 21 例，L4 修好 17 例、弄坏 0 例；乙流 22 例错，修好 20 例、弄坏 1 例。错误是成批消失的，说明来源是系统性的几何与光度差异。

### 跨中心：排序可迁，阈值不可迁

| 队列 | 甲流 AUC | 乙流 AUC | 说明 |
|---|---|---|---|
| 市一 233 例（全量） | 0.930 | 0.644 | 冻结权重，零再训练 |
| 市一留出 173 例 | 0.920 | 0.588 | 剔除 60 例训练样本 |
| 湖南 156 例 | 0.710 | 0.555 | 阈值 0 下灵敏度仅 0.222 |

换中心必须用 20–30 例（含 ≥5 例弱阳）重标定阈值；乙流没有跨出本批照片。完整表格、弃权曲线、免色卡自校准实验见 [docs/BENCHMARKS.md](docs/BENCHMARKS.md)。

### 复现

```bash
python scripts/verify_all.py     # 九个测试 + 基准 + 语法 + 版本 + provenance
```

也可以逐个跑：

```bash
python tests/test_core.py        # 四个内置样例与冻结权重一致
python tests/test_colorcard.py   # 10 级色阶、第 7 级命中、JSON 往返、HTTP 双上传
python tests/test_reference_formats.py # PDF 矢量色条 + 线条卡
python tests/test_http.py        # 起服务、health、/api/read
python tests/test_mcp.py         # MCP 握手、5 工具、colorcard 调用
python tests/test_mcp_security.py # 路径白名单与 ../ 拒绝
python tests/test_calibration.py # 目标特异度阈值、分组重标定
python tests/test_model_parity.py # web/model.js 与 npz 一致
python tests/test_benchmark.py   # 公共基准 5/5
```

CI 已启用：`.github/workflows/ci.yml` 在 Ubuntu 与 Windows、Python 3.11/3.12 上运行 `scripts/verify_all.py`，推送与 PR 都触发。公共基准是回归护栏，不是临床性能证明：

```bash
python -m benchmarks.run_public --json-out benchmarks/latest.json --markdown-out benchmarks/REPORT.md
```

## 架构

<img src="docs/images/architecture.svg" width="1200" alt="ReadLadder 两条判读路径架构">

| 模块 | 职责 |
|---|---|
| `readladder/colorcard.py` | 通用：色阶提取（色块 / PDF 矢量 / 线条卡）、白平衡、显色区定位、CIEDE2000 匹配 |
| `readladder/core.py` | Flu A+B：五档几何、光密度剖面、冻结读出、质量评估、整数等级映射 |
| `readladder/card.py` | 中文路径安全读写、卡面轮廓多假设检测 |
| `readladder/text_anchor.py` / `wm_frame.py` / `ladder.py` | 字标定位、规范帧变换、平场与纸白归一 |
| `readladder/server.py` + `ui.html` | 零依赖 HTTP 与双上传区前端 |
| `readladder/mcp_server.py` | MCP stdio，5 个工具 |
| `readladder/calibration.py` | 目标特异度阈值选择与按中心重标定 |
| `readladder/cli.py` | `read` / `batch` / `reference` / `colorcard` / `calibrate` / `serve` / `mcp` |
| `benchmarks/run_public.py` | 合成色卡 + 四例样例 + 权重哈希的公共回归基准 |

设计取舍：

- **先修输入，再谈模型。** L1（只裁卡）几乎无增益、L2（字标归一）拿回大部分提升，说明瓶颈是几何与光度，不是分类器。
- **冻结权重。** 五档共用同一组权重、同一套超参，只改输入；否则“提升”无法归因。
- **整数等级。** 10 级保序回归在 60 例上 ±1 命中仅 0.43；8 档经验映射达到 0.83/0.78。宁可粗一点，也不把噪声当精度。
- **通用模式不训练。** 参照本身就是模型：换卡只换参照，零样本即可用。代价是它做颜色匹配，不做检测化学。

## 项目结构

```
readladder/            包本体（内核、服务、CLI、MCP）
  models/              冻结权重与整数等级映射
  assets/              字标模板、规范帧中位数
samples/               4 张已脱敏示例照片
tests/                 9 个契约测试
benchmarks/            公共回归基准（合成数据 + 四例 + 权重哈希）
scripts/               无终端启动器、快捷方式、技能安装
docs/                  安装 / 使用 / MCP / 基准 / 架构 / FAQ / 入口索引 / 技术报告
MODEL_CARD.md          权重、训练数据、指标、适用边界
DATA.md                389 例 / 3,403 张的构成与可复现边界
SECURITY.md            本地优先、Docker 暴露风险、MCP 文件访问
CONTRIBUTING.md        九个测试、基准与提交检查清单
web/                   在线页、单文件离线版、README 镜像与静态资源
integrations/          DSH、WorkBuddy、通用 MCP 配置
```

入口文件对照：

| 入口 | 文件 |
|---|---|
| 在线页 | `web/index.html` + `web/online_adapter.js` + `web/sample_data.js` |
| 单文件离线页 | `web/offline.html` |
| 本地平台 UI | `readladder/ui.html` |
| HTTP 服务 | `readladder/server.py` |
| CLI | `readladder/cli.py` |
| MCP | `readladder/mcp_server.py` |
| Skill | `SKILL.md` + `scripts/install_skill.ps1` |
| WorkBuddy 插件 | `integrations/workbuddy/.workbuddy-plugin/` |
| DSH 配置 | `integrations/dsh-mcp.patch.yml` |
| Windows 启动器 | `scripts/launcher.cs`（Release 内为编译好的 `ReadLadder.exe`） |
| 全部入口索引 | `docs/ENTRYPOINTS.md` |

## 隐私与数据

- 平台只监听 `127.0.0.1`，照片不上传；`--host 0.0.0.0` 才会暴露到局域网（会打印 LAN 地址）。
- 仓库内示例照片已做马赛克脱敏：手写受试者编号与医院名称不可读，只保留卡片与显色。
- 原始临床影像（389 例 / 3,403 张）属于合作中心留档资料，**不随仓库分发**；构成与可复现边界见 [DATA.md](DATA.md)，样本照片再分发边界见 [NOTICE](NOTICE)，部署安全边界见 [SECURITY.md](SECURITY.md)。

## 边界与不适用

1. **通用模式是颜色匹配，不是检测化学。** 参照与样品的光照/白平衡不一致时，色差会整体偏移；尽量同机同光源拍摄。
2. **Flu A+B 只对该卡种训练过。** 换卡种请用通用模式，或重标字标模板与读出权重。
3. **跨中心阈值不迁移。** 湖南队列灵敏度 0.222，重标定后仍是 0.222；乙流没有跨出本批。
4. **弃权收益有限且分目标。** 甲流 20% 弃权无收益；乙流要弃权 45–55% 才把严重误判压到 0.037。
5. **视觉大模型对照臂未完成。** 原计划的 VLM zero-shot 对照因模型订阅到期未跑完，脚本保留在技术报告附录；这是已知缺口，不写成结论。
6. **不是医疗器械。** 研究与流程验证用途，不构成诊断；阴性不能排除感染。

## Roadmap

- [x] v0.2：输入条件归因、重拍建议、权重哈希、阈值重标定、公共基准
- [ ] v0.3：参照配置文件（每卡种一套色阶 + 阈值），批量导出 PDF 报告
- [ ] v0.3：卡片编号 OCR，自动把结果与 worklist 对齐
- [ ] v0.4：多光源/多机型的分层校准档案，报告跨设备误差上界
- [ ] v0.4：ONNX 小模型替代逻辑回归，保持 CPU 可跑

## 引用

```bibtex
@software{gong2026readladder,
  author  = {Gong, Qixian},
  title   = {ReadLadder: colorimetric card reading under input-condition control},
  year    = {2026},
  version = {0.2.1},
  url     = {https://github.com/gongqixian/readladder}
}
```

## 许可

代码、文档与合成基准采用 MIT（见 [LICENSE](LICENSE)）。仓库内四张脱敏样例的再分发边界见 [NOTICE](NOTICE)；原始临床影像不随仓库分发。