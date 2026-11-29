<div align="center">

# ReadLadder · 比色卡判读平台

**POCT colorimetric reader — 任意色卡 / 试纸 + 一份参照，读出整数等级、色差与弃权建议。**

[![Release](https://img.shields.io/github/v/release/gongqixian/readladder?color=2f6f4e)](https://github.com/gongqixian/readladder/releases/latest)
[![Python](https://img.shields.io/badge/python-3.9%2B-3776ab)](pyproject.toml)
[![MCP](https://img.shields.io/badge/MCP-5%20tools-6b4fbb)](docs/MCP.md)
[![License](https://img.shields.io/badge/license-MIT-black)](LICENSE)

[**▶ 在线演示（单文件，免安装）**](https://gongqixian.github.io/readladder/offline.html) · [**备用镜像（jsDelivr）**](https://cdn.jsdelivr.net/gh/gongqixian/readladder@gh-pages/) · [**项目说明镜像**](https://gongqixian.github.io/readladder/readme.html) · [平台截图](docs/images/ui-final.png) · [技术报告](docs/report/ReadLadder-technical-report-zh.docx)

</div>

> **先看这个**：[gongqixian.github.io/readladder/offline.html](https://gongqixian.github.io/readladder/offline.html) — 单文件、无外部依赖；选示例照片一键出甲流/乙流读数，上传照片时点卡盒四角。不需要终端、不需要装 Python。界面与本地平台是同一份 `ui.html`；下面的本地版多出自动字标、ECC、PDF 参照、批量与 MCP。
>
> **如果这个链接过一段时间打不开**：静态站点本身不会到期，通常是 github.io 在当前网络被重置。用 [jsDelivr 备用镜像](https://cdn.jsdelivr.net/gh/gongqixian/readladder@gh-pages/)；还可以下载 [单文件离线版](https://cdn.jsdelivr.net/gh/gongqixian/readladder@gh-pages/offline.html)（或 [Pages 版](https://gongqixian.github.io/readladder/offline.html)），保存到本地后双击打开，不需要网络。
>
> **GitHub 页面打不开？** github.com 在部分网络下会连接超时；README 的完整镜像在 [gongqixian.github.io/readladder/readme.html](https://gongqixian.github.io/readladder/readme.html)，内容与图片一致。

---

## 这是什么

手机拍一张试纸或色卡，最难的不是"看出颜色"，而是**说清这个读数有多可信**。ReadLadder 把这件事拆成两条路：

- **通用模式（reference-driven）**：你上传要判读的照片，再上传一张**比色示例**——色卡照片、分级试纸、说明书里的 PDF 页，或之前保存的色阶 JSON。参照定义了 1…N 级的颜色，平台把样品显色区匹配到这套色阶上，给出**最接近的整数等级、CIEDE2000 色差、次近等级与弃权建议**。不依赖品牌、不依赖固定卡型、不需要训练。
- **Flu A+B 专用模式（validated）**：针对甲/乙型流感抗原检测卡的冻结读出模型，输出阴阳性 + 1–10 整数等级（附 ±1 区间）、质量告警与 L0–L4 五档归因。全部指标由 60 例真实临床手机照留一交叉验证给出。

两种模式共用一套内核：白平衡 → 卡面定位 → 显色区定位 → 颜色匹配或冻结读出 → 质量与弃权。**所有计算在本机完成**，照片不上传。

> 这不是医疗器械，也不做诊断。它做的是"把一张照片变成可复核的读数"，并明确告诉你哪些读数不该被采信。

> README 里的平台截图全部来自本地平台的真实运行（127.0.0.1:8770），不是合成图。在线页与本地页共用同一份 `ui.html`：同一套双 tab、上传区、结果表、五档详情和 CSV；适配层只把服务端调用换成浏览器内计算。示例照片返回与本机逐位一致的读数；上传照片用点四角代替自动字标/ECC。功能边界见下表。想零安装体验，用上面的[在线演示](https://gongqixian.github.io/readladder/offline.html)；想读完整文档又打不开 GitHub，用[项目说明镜像](https://gongqixian.github.io/readladder/readme.html)。

## 30 秒看懂

<img src="docs/images/demo.gif" width="1200" alt="本地平台真实运行：同一张照片、五档输入、五档分数">

同一张 S008 现场照片，同一个冻结模型：L0 原图判为阴性，L4 光度归一后判为甲流阳性。中间四档没有换模型、没有调阈值、没有加数据。截图是本地平台 127.0.0.1:8770 的实际运行结果，点结果行展开 L0–L4 五档。

### 本地完整版和在线演示，差在哪

在线页是**同一份 `ui.html` + 纯浏览器适配层**，没有 Python 服务端；本地完整版是**同一份 UI + 完整服务端**。两者不是两套界面，边界在功能，不在读数：

| 能力 | 本地完整版（8770） | 在线演示 |
|---|---|---|
| 自动字标检测 + ECC 精修 | 有 | 手点卡盒四角代替 |
| 通用比色卡图片 / JSON 参照 | 有 | 支持（浏览器内提色阶 + ΔE00） |
| 线条卡 / PDF 参照 | 有 | 不做 |
| 批量、CLI、MCP 五工具 | 有 | 不做（CSV 可导出当前结果） |
| 安装 | 解压双击 ReadLadder.exe | 打开网页 |
| L4 光度学 + 64×16 特征 + 冻结权重 | 同一套 | 同一套 |

在线页不是“另一个简化算法”，只是把服务端能力换成浏览器实现，保留一条可零安装验证的推理链。示例照片走预计算结果，上传照片走同一套 L4 + 80 维 + 冻结权重。

## 为什么值得一看

1. **可归因，而不只是一个准确率。** Flu A+B 路径把同一张照片拆成 L0–L4 五档输入（原图 / 裁卡 / 字标归一 / ECC 精修 / 光度归一），同一个冻结模型各读一次。甲流阳性判读 AUC 从 **0.679 升到 0.852**、准确率 **0.650 → 0.917**，权重一次没改。这说明错误来自采集管线，而不是模型容量——这类结论在只报一个总分的评测里看不到。
2. **不伪造精度。** 平台对外只报整数等级：1–10 级直接做保序回归，±1 级命中只有 0.43；改成 8 档经验映射后是 0.83 / 0.78。所以 UI、CLI、CSV 全部输出 `9 级 ±1`，不输出两位小数。
3. **弃权是一等公民。** 通用模式在色差太近（margin < 2）或太远（ΔE > 12）时直接判"需人工复核"；Flu A+B 模式在 |score| < 0.35 时弃权。宁可少答，不假装确定。
4. **一套代码，三个入口。** 浏览器平台、命令行批量、MCP 插件（5 个工具）共用同一个内核；agent 装上就能读色卡。

## 60 秒上手

**Windows（下载即用，无终端）**

1. 到 [Releases](https://github.com/gongqixian/readladder/releases/latest) 下载 `readladder-0.1.1-win.zip`，解压到任意目录。
2. 双击 `ReadLadder\ReadLadder.exe`。压缩包内已含 Python 运行时与 numpy/OpenCV，不需要另装 Python、不联网；双击后不会弹出终端窗口，浏览器会自动打开。若系统拦截 exe，可改双击 `ReadLadder\scripts\start_platform.vbs`。
3. 浏览器自动打开 [http://127.0.0.1:8770](http://127.0.0.1:8770)。已在运行则只开浏览器，不会重复起服务。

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

右上角可导出 CSV；页脚常驻显示"照片只在本机计算"。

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
- **margin**：最佳与次近色差之差。< 2 时等级不可靠，应回答"介于 X 与 Y 级之间"。
- **abstain**：`true` 时直接给"需人工复核"，不要替用户定级。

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

`score` 是内部线性读数，只用于解释与排序，**不对用户报小数**；对外口径是"阴阳性 + 等级 ±1 + 是否弃权"。质量告警（`wordmark_weak` / `alignment_weak` / `blurry` / `glare`）出现时，结论不可信。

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

`colorcard` 的 CSV 表头：`file,ok,level,reference_hex,sample_hex,delta_e,verdict`。

## 作为 Agent 插件（MCP）

```bash
python -m readladder mcp     # stdio JSON-RPC，协议 2024-11-05
```

| 工具 | 参数 | 用途 |
|---|---|---|
| `readladder_read_image` | `image_path` | Flu A+B 判读（路径） |
| `readladder_read_image_base64` | `image_base64` | Flu A+B 判读（data URL / base64） |
| `readladder_read_batch` | `directory`, `limit` | 目录批量判读 |
| **`readladder_colorcard`** | `image_path`, `reference_path`, `order` | **任意色卡 / 试纸 + 参照** |
| `readladder_health` | — | 版本、可用模式 |

注册（Claude Desktop / Cursor / 任何 MCP 客户端）：

```json
{
  "mcpServers": {
    "readladder": {
      "command": "python",
      "args": ["-m", "readladder.mcp_server"],
      "env": { "PYTHONPATH": "/absolute/path/to/readladder" }
    }
  }
}
```

- **DSH**：Settings → MCP 服务器 → 添加；或合并 `integrations/dsh-mcp.patch.yml`。
- **WorkBuddy / CodeBuddy**：自定义连接器粘贴上面的 JSON；插件包在 `integrations/workbuddy/`，含 `plugin.json`、`mcp-config.json` 与技能定义。
- **Claude Code**：`claude mcp add readladder -- python -m readladder.mcp_server`。
- **技能（可选）**：`scripts/install_skill.ps1` 会把 `SKILL.md` 装到 `~/.dsh/skills/readladder`，agent 便知道何时该用、怎么解读。

更多宿主与排错见 [docs/MCP.md](docs/MCP.md)。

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
python tests/test_core.py        # 四个内置样例与冻结权重一致
python tests/test_mcp.py         # MCP 握手、5 工具、colorcard 调用
python tests/test_http.py        # 起服务、health、/api/read
python tests/test_colorcard.py   # 合成 10 级色阶、第 7 级命中、JSON 往返、HTTP 双上传
```

四个契约测试可直接运行；源码包附带 `.github/workflows/ci.yml` 模板，放入仓库并具备 workflow 权限后即可启用 Ubuntu + Windows × Python 3.11/3.12 矩阵。

## 架构

<img src="docs/images/architecture.svg" width="1200" alt="ReadLadder 两条判读路径架构">

| 模块 | 职责 |
|---|---|
| `readladder/colorcard.py` | 通用：色阶提取（轮廓 / 连通域 / k-means 回退）、PDF 渲染、白平衡、显色区定位、CIEDE2000 匹配 |
| `readladder/core.py` | Flu A+B：五档几何、光密度剖面、冻结读出、质量评估、整数等级映射 |
| `readladder/card.py` | 中文路径安全读写、卡面轮廓多假设检测 |
| `readladder/text_anchor.py` / `wm_frame.py` / `ladder.py` | 字标定位、规范帧变换、平场与纸白归一 |
| `readladder/server.py` + `ui.html` | 零依赖 HTTP 与双上传区前端 |
| `readladder/mcp_server.py` | MCP stdio，5 个工具 |
| `readladder/cli.py` | `read` / `batch` / `reference` / `colorcard` / `serve` / `mcp` |

设计取舍：

- **先修输入，再谈模型。** L1（只裁卡）几乎无增益、L2（字标归一）拿回大部分提升，说明瓶颈是几何与光度，不是分类器。
- **冻结权重。** 五档共用同一组权重、同一套超参，只改输入；否则"提升"无法归因。
- **整数等级。** 10 级保序回归在 60 例上 ±1 命中仅 0.43；8 档经验映射达到 0.83/0.78。宁可粗一点，也不把噪声当精度。
- **通用模式不训练。** 参照本身就是模型：换卡只换参照，零样本即可用。代价是它做颜色匹配，不做检测化学。

## 项目结构

```
readladder/            包本体（内核、服务、CLI、MCP）
  models/              冻结权重与整数等级映射
  assets/              字标模板、规范帧中位数
samples/               4 张已脱敏示例照片
tests/                 4 个契约测试
scripts/               无终端启动器、快捷方式、技能安装
docs/                  安装 / 使用 / MCP / 基准 / 架构 / FAQ / 技术报告
integrations/          DSH、WorkBuddy、通用 MCP 配置
```

## 隐私与数据

- 平台只监听 `127.0.0.1`，照片不上传；`--host 0.0.0.0` 才会暴露到局域网（会打印 LAN 地址）。
- 仓库内示例照片已做马赛克脱敏：手写受试者编号与医院名称不可读，只保留卡片与显色。
- 原始临床影像（389 例 / 3,403 张）属于合作中心留档资料，**不随仓库分发**。

## 边界与不适用

1. **通用模式是颜色匹配，不是检测化学。** 参照与样品的光照/白平衡不一致时，色差会整体偏移；尽量同机同光源拍摄。
2. **Flu A+B 只对该卡种训练过。** 换卡种请用通用模式，或重标字标模板与读出权重。
3. **跨中心阈值不迁移。** 湖南队列灵敏度 0.222，重标定后仍是 0.222；乙流没有跨出本批。
4. **弃权收益有限且分目标。** 甲流 20% 弃权无收益；乙流要弃权 45–55% 才把严重误判压到 0.037。
5. **视觉大模型对照臂未完成。** 原计划的 VLM zero-shot 对照因模型订阅到期未跑完，脚本保留在技术报告附录；这是已知缺口，不写成结论。
6. **不是医疗器械。** 研究与流程验证用途，不构成诊断；阴性不能排除感染。

## Roadmap

- [ ] v0.2：参照配置文件（每卡种一套色阶 + 阈值），批量导出 PDF 报告
- [ ] v0.2：卡片编号 OCR，自动把结果与 worklist 对齐
- [ ] v0.3：多光源/多机型的分层校准档案，报告跨设备误差上界
- [ ] v0.3：ONNX 小模型替代逻辑回归，保持 CPU 可跑

## 引用

```bibtex
@software{gong2026readladder,
  author  = {Gong, Qixian},
  title   = {ReadLadder: colorimetric card reading under input-condition control},
  year    = {2026},
  version = {0.1.1},
  url     = {https://github.com/gongqixian/readladder}
}
```

技术报告（中文，含完整表格、置信区间、失败归因与复现步骤）：[docs/report/ReadLadder-technical-report-zh.docx](docs/report/ReadLadder-technical-report-zh.docx)；一页纸：[docs/report/ReadLadder-one-pager-zh.docx](docs/report/ReadLadder-one-pager-zh.docx)。

## 许可

代码以 [MIT](LICENSE) 许可发布。示例照片为脱敏后的临床留档影像，仅用于测试与演示，不随代码授权再分发。

## 致谢

临床影像来自杭州市第一人民医院与湖南省儿童医院甲/乙型流感抗原试剂临床试验的留档照片（已脱敏）。感谢合作中心允许将这些影像用于方法学研究；原始数据不公开。