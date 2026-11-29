---
name: readladder
description: 判读比色卡 / POCT 试纸的手机照片。通用模式：给一张参照（色卡照片、分级试纸、PDF 页或色阶 JSON），把任意比色卡的显色区匹配到参照定义的 1–N 级，输出最接近的整数等级、CIEDE2000 色差、次近等级与弃权建议。专用模式：甲/乙型流感抗原卡（Flu A+B）输出阴阳性、1–10 整数等级（±1）、质量告警与 L0–L4 五档归因。当用户贴出或指向色卡、pH 试纸、胶体金卡、分级比色卡的照片问「这是什么等级/读一下/算阳性吗」，或要批量判读一个目录时使用。
---

# ReadLadder 比色卡判读

## 先选模式

| 用户给的东西 | 用哪个工具 |
|---|---|
| 任意比色卡（pH 试纸、胶体金卡、色卡、分级试纸）+ 一张参照 | `readladder_colorcard` |
| 甲/乙型流感抗原卡（卡面印 Flu A+B） | `readladder_read_image`（已验证模型） |
| 一批照片 + 一个参照 | `readladder_colorcard`（逐张）或 `readladder_read_batch`（仅 Flu A+B） |

判断不准时先问一句「这是哪种卡、有没有比色参照」，不要硬套 Flu A+B 模型。

## 通用模式：任意比色卡

调用（MCP）：

```
readladder_colorcard {"image_path": "D:\\photos\\strip.jpg", "reference_path": "D:\\photos\\chart.png", "order": "reading"}
```

- `reference_path` 支持 jpg / png / PDF（默认第 1 页）/ 之前存下的色阶 JSON。
- `order`：`reading` = 按版面左→右、上→下（印刷分级卡）；`luma` = 按明度由浅到深（单列试纸）。不确定就用 `reading`，色阶条显示顺序不对再换。
- 参数别名：`image_path` 也可写 `path` / `file`；`reference_path` 也可写 `reference` / `ref`。
- **路径限制**：MCP 只读 `READLADDER_ALLOWED_ROOTS` 内的文件；未设置时只允许当前工作目录与自带 `samples/`。用户给了外部目录时，先让用户设置该环境变量，不要尝试用 `..` 绕过。
- 目录批量时 `pattern` 只能是目录内的相对 glob，不能是绝对路径或含 `..`。

命令行等价：

```powershell
python -m readladder reference chart.pdf --out chart.json   # 只提取色阶，复用
python -m readladder colorcard --reference chart.png photos\ --out levels.csv
```

### 怎么解读

1. `ok=false`：`no_swatches_found` = 参照里没找到 ≥2 个色块，换一张更清晰的参照，或先用 `reference` 单独验证；`bad_image` = 样品图读不出来。
2. `level` / `palette_n`：报「N 级 / 共 M 级」，等级是整数，不要四舍五入成小数。
3. `delta_e`：与最近参照色的 CIEDE2000。< 2 = 肉眼几乎同色；2–12 = 可判但需说明；> 12 = 样品显色落在参照色阶之外。
4. `margin`（最佳与次近色差之差）：< 2 时等级不可靠，回答里要写「介于 X 与 Y 级之间」。`abstain=true` 时直接给「需人工复核」，不要替用户定级。
5. `hex` / `sample_hex` 可以贴给用户看，证明读的是哪个颜色。

## 专用模式：Flu A+B 模型

```
readladder_read_image {"image_path": "D:\\photos\\S008.jpg"}
```

1. 先看 `ok`。`false` + `card_not_found` = 没找到字标，要求重拍（卡占画面 ≥1/4、正对、对焦）。
2. 再看 `quality.flags`。有 `wordmark_weak` / `alignment_weak` / `blurry` / `glare` 时结论不可信，建议重拍或转人工；`quality.advice.zh` 已经是一条可直接转述的动作建议（如“靠近一点重拍”），优先用它，不要自己编。
3. 主输出 `verdict.A.grade` / `verdict.B.grade`：最接近的整数 1–10 级。1 级 = 阴性，≥3 级 = 阳性；随附 `grade_range`（±1）与 `grade_accuracy`（留一 ±1 命中 0.83 / 0.78）。报等级时同时说 ±1。
4. `abstain=true`（|内部读数| < 0.35）时给「需人工复核」。内部 `score` 只用于解释与排序，不对用户报小数。
5. 要解释时用 `attribution`：`effect=recovered` 且 `first_flip=L2` 就是“原图判阴、字标归一后翻阳”；`effect=stable` 是首尾同号；`unstable` 是中间档翻转但首尾同号。`scores_by_rung` 给出每一档的具体分数，`provenance.model_sha256` 用于说明这次读数由哪份权重产生。
6. 需要按中心重标阈值时，用 `python -m readladder calibrate --labels labels.csv --target-specificity 0.95`，不要把 0 阈值直接搬到新中心。

## 表达规范

- 通用：说「约 7 级 / 共 10 级，与 7 级参照色差 0.8」，并说明这是与参照色阶的一致程度，不是临床结论
- 专用：说「甲流阳性，约 9 级（±1）/ 乙流阴性（1 级）」，不说「确诊 / 没病」
- 专用等级是 8 档经验映射（分位分箱取中位数、单调递增），不是院内原始 10 级读数
- 带上边界：抗原/试纸判读阴性不能排除感染，症状明显请以医院检测为准
- 不解释模型内部权重，只解释色差、等级区间与质量指标

## 边界（回答里要能说出口）

- 通用模式做的是颜色匹配，不是检测化学：参照与样品的光照/白平衡不一致时色差会整体偏移，尽量同机同光源拍
- 单色参照无法定义序数，会被拒绝；色阶至少要 2 级
- Flu A+B 模型只对该卡种训练过；换卡种要用通用模式或重标模板与权重
- 跨中心只保住排序，阈值要按中心重标定（20–30 例，含 ≥5 例弱阳）；乙流没有跨出本批照片
- 不是医疗器械

## 自检

```powershell
python scripts/verify_all.py
```

它会跑九个契约测试、公共基准、版本一致性与权重 provenance；任何一项失败都会非零退出。