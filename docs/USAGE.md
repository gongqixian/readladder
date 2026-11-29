# 使用手册

两条路径共用一套内核：**通用比色卡**（参照驱动，任何色卡/试纸/PDF 色阶）与 **Flu A+B 专用模型**（已在 60 例临床照片上验证）。

## 1. 浏览器平台

### 1.1 专用模式（Flu A+B）

1. 打开 `http://127.0.0.1:8770`，默认停在「Flu A+B 模型」标签页。
2. 拖入一张或多张检测卡照片，或点「选择图片」；没有素材时点「用示例照片试一下」。
3. 点「开始判读」。每张照片给出甲乙流两条线的阴阳性、最接近的整数等级（±1）、带符号分数、质量状态与耗时。
4. 点结果行展开五档缩略图（L0 原图 → L4 光度归一）与每档分数，可以看到同一张卡在哪一档翻转。
5. 「导出 CSV」输出 13 列：文件名、结论、甲流等级/阳性/分数/输入条件、乙流等级/阳性/分数/输入条件、质量标记、重拍建议、耗时(ms)。

拍照建议：卡盒占画面 1/4 以上、对焦清晰、避免窗口反光与强烈阴影；手写编号可保留，水印不影响判读。

### 1.2 通用模式（任意比色卡）

1. 切到「通用比色卡」标签页。
2. 左侧放**样品照片**（可多选或整个文件夹）；右侧放**一张参照**：色卡照片、分级试纸照片、说明书 PDF 页，或之前保存的色阶 JSON。
3. 参照上传后，平台自动抽出 1…N 级色阶，可按「按版面阅读顺序（左→右、上→下）」或「按亮度」重排。
4. 点「开始判读」。结果给出最接近的等级、参照色与样品色的 hex、CIEDE2000 色差、次近等级与色差、以及「匹配 / 需人工复核」。
5. 若参照来自 PDF，平台默认渲染第 1 页；多页说明书可在请求头 `X-Page` 指定页码。

判读规则（写在代码里，可复现）：

| 条件 | 结果 |
|---|---|
| 最近色差 ΔE00 ≤ 12 且与次近等级差 ≥ 2 | 直接给等级，`match` |
| 最近色差 > 12 | 样品超出参照范围，`abstain` |
| 最近与次近差 < 2 | 两个等级不可区分，`abstain` |

参照拍摄建议：与样品**同一光源、同一白平衡**；参照卡片平整、无阴影、无高光；色块占画面比例尽量大。参照与样品的光照差异是通用路径的主要误差源（见 [BENCHMARKS](BENCHMARKS.md) 的边界说明）。

## 2. 命令行

### 2.1 单张判读

```bash
python -m readladder read samples/sample_01.jpg
python -m readladder read samples/sample_01.jpg --json
```

文本输出：

```text
sample_01.jpg  甲流阳性 9 级 (±1) · 乙流阴性 1 级 (±1) · 质量 通过 · 3449 ms | A L0阴->L2翻阳 | B L0阴->L4稳定阴
```

`--json` 返回完整结构（`verdict.A/B`、`quality`、`attribution`、`provenance`、`scores_by_rung`、`crops`、`notes`）。`attribution` 给出每通道的 L0/L4 分数、是否翻转、首次翻转档位与 margin 增益；`provenance` 给出权重文件与 SHA-256。

### 2.2 批量

```bash
python -m readladder batch samples --out results.csv
python -m readladder batch a.jpg b.jpg c.jpg --out results.csv
```

CSV 列（18 列）：`file, ok, summary, A_grade, A_positive, A_score, A_probability, A_effect, A_first_flip, B_grade, B_positive, B_score, B_probability, B_effect, B_first_flip, advice, flags, ms`。`A_effect` 取 `recovered` / `lost` / `unstable` / `stable`；`advice` 是中文重拍建议。单张失败写 `ok=0` 与原因，不中断整批。

### 2.3 通用比色卡

```bash
# 先从参照抽出色阶（可存成 JSON 复用）
python -m readladder reference chart.png --order reading --out chart.json
python -m readladder reference manual.pdf --page 2 --out chart.json

# 再用同一参照判读样品
python -m readladder colorcard --reference chart.json samples/*.jpg --out levels.csv
python -m readladder colorcard --reference chart.png --json photo.jpg
```

`--order luma` 用于无固定版面的分级试纸（按亮度从深到浅排序）；`--no-detect` 跳过卡盒检测、直接取整帧，适合已经裁好的色块图。

CSV 列：`file, ok, level, reference_hex, sample_hex, delta_e, verdict`。

### 2.4 跨中心阈值重标定

```bash
python -m readladder calibrate --labels labels.csv --target-specificity 0.95 --out threshold.json
python -m readladder calibrate --labels labels.csv --group-column center --json
```

`labels.csv` 至少两列：`score`（模型分数）与 `label`（1=阳性 / 0=阴性）；可选 `--group-column center` 按中心分别给阈值。算法只接受特异度 ≥ 目标值的候选阈值，在满足条件的阈值里取灵敏度最高者；返回 `threshold / sensitivity / specificity / tp / tn / fp / fn`。这对应报告里的结论：**排序可迁移，阈值不能迁移**——到新中心先收 20–30 例带标签样本重标定，而不是直接复用 0。

### 2.5 平台与插件

```bash
python -m readladder serve --port 8770 --open
python -m readladder mcp
```

## 3. HTTP API

所有接口只监听 `127.0.0.1`。请求体上限 40 MB。

### `GET /api/health`

```json
{"status":"ok","version":"0.2.0","model":"readout_L4.npz","device":"cpu",
 "reads":3,"errors":0,"uptime_s":42,"modes":["model","colorcard"],"references":1}
```

### `POST /api/reference`

上传参照，返回色阶。`Content-Type` 可为 `image/*`、`application/pdf`，或 JSON `{"image":"data:image/..."}`；JSON 里直接给 `{"entries":[{"level":1,"hex":"#..."}]}` 可提交自定义色阶。

查询参数 `order=reading|luma`；PDF 用请求头 `X-Page: 2`。

```json
{"id":"a1b2c3d4e5f6","n":10,"order":"reading","mode":"patches","source_kind":"image",
 "entries":[{"level":1,"hex":"#EFE7F2","lab":[94.1,2.0,-6.1],"L":94.1,"a":2.0,"b":-6.1}]}
```

参照在内存里保留 6 小时，进程重启即失效。

### `POST /api/read`

- 专用模式（默认）：`POST /api/read`，body 为图片字节（`Content-Type: image/jpeg`）或 JSON `{"image":"data:image/jpeg;base64,..."}`。
- 通用模式：`POST /api/read?mode=colorcard&ref=<id>`，body 同上。

专用模式返回：

```json
{"ok":true,"version":"0.2.0","ms":3174,
 "summary":"甲流阳性 9 级 · 乙流阴性 1 级",
 "verdict":{"A":{"grade":9,"grade_range":[8,10],"grade_accuracy":0.83,"score":2.77,
                     "probability":0.94,"positive":true,"abstain":false},
            "B":{"grade":1,"grade_range":[1,2],"grade_accuracy":0.78,"score":-1.94,
                     "probability":0.13,"positive":false,"abstain":false}},
 "quality":{"mark_score":0.732,"ecc":0.829,"sharpness":45.3,"glare_frac":0.0,"flags":[],
            "advice":{"code":"ok","zh":"输入质量可接受，读数可直接使用","en":"Input quality is acceptable; the reading can be used."}},
 "attribution":{"A":{"l0_score":-4.746,"l4_score":2.77,"l0_positive":false,"l4_positive":true,
                       "effect":"recovered","first_flip":"L2","flip_rungs":["L2"],"margin_gain":7.516},
                "B":{"l0_score":-4.446,"l4_score":-1.936,"l0_positive":false,"l4_positive":false,
                       "effect":"stable","first_flip":null,"flip_rungs":[],"margin_gain":2.51}},
 "provenance":{"model":"readout_L4.npz","model_sha256":"367adf...ac36","version":"0.2.0",
                 "thresholds":{"abstain_margin":0.35,"mark_min":0.55,"ecc_min":0.2}},
 "notes":[],
 "scores_by_rung":{"L0":{"A":-4.75,"B":-4.45},"L4":{"A":2.77,"B":-1.94}},
 "crops":{"L0":"data:image/jpeg;base64,..."}}
```

通用模式返回 `level / hex / sample_hex / delta_e / runner_up_level / runner_up_delta_e / margin / abstain / roi / palette_n`。

### `POST /api/batch`

```json
{"images":[{"name":"a.jpg","image":"data:image/jpeg;base64,..."}],
 "crops":false}
```

专用模式逐个返回 `verdict`；通用模式加 `?mode=colorcard&ref=<id>`，逐个返回 `level`。单批最多 200 张。

### 错误码

| HTTP | 含义 |
|---|---|
| 400 | `no_image` / `cannot_decode_image` / `unknown_or_expired_reference` |
| 413 | 请求体超过 40 MB |
| 422 | 参照里找不到 ≥2 个可区分色块（`no_swatches_found` / `too_few_swatches`） |
| 500 | 内部异常，附带 `message` |

## 4. 结果怎么读

- **`score`**：L4 特征上的逻辑回归输出，正=阳性。它没有校准成概率，`probability` 只是 sigmoid 变换，用于排序，不要当置信度。
- **`grade`**：从 8 档经验映射回 1–10 级（8 档覆盖训练集 93% 样本），所以必须带 `±1`；单看等级会高估精度。
- **`abstain`**：`|score| < 0.35` 时建议人工复核。甲流上弃权几乎不带来收益（全收准确率已 0.917）；乙流需要弃权 45% 才能把严重误判从 0.117 压到 0.037。
- **`quality.flags`**：`wordmark_weak`（字标匹配 <0.55）、`alignment_weak`（ECC <0.20）、`blurry`（清晰度 <12）、`glare`（条带区过曝像素 >10%）。出现前两项时，几何归因不可信。
- **`scores_by_rung`**：同一张卡在 L0–L4 的分数轨迹。轨迹翻转说明结论由输入条件决定，而不是条带本身。
- **`attribution`**：把轨迹压成一句话——`recovered`（L4 把 L0 的阴性翻成阳性）、`lost`（反向）、`unstable`（中间档翻转但首尾同号）、`stable`（首尾同号且不翻转）；`first_flip` 是第一次变号的档位。UI 与 CLI 的“L0 阴 → L2 翻阳”就来自这里。
- **`quality.advice`**：`ok` / `retake_card_not_found` / `retake_closer` / `retake_sharper` / `retake_glare` / `retake_alignment`，每个都带中英文动作建议；它比一串 flag 更适合直接展示给使用者。
- **`provenance`**：权重文件名、SHA-256、包版本、弃权/质量阈值与五档定义。报告里引用数字时，应同时记录这个哈希。

## 5. 边界

1. 通用模式做的是**颜色匹配**，不是检测化学：参照与样品的光源/白平衡差异会直接进入 ΔE。
2. 专用模型只对 Flu A+B 卡盒有效；换卡种请用通用模式，或按 [ARCHITECTURE](ARCHITECTURE.md) 重训读出层。
3. 跨中心阈值不迁移：排序可保住（0.920 / 0.710），阈值必须用 20–30 例本地样本重标定。
4. 仅供科研与流程验证，不构成临床诊断。
