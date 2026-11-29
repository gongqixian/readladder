# 贡献指南

## 1. 先跑起来

```bash
git clone https://github.com/gongqixian/readladder.git
cd readladder
python -m pip install -e ".[pdf,dev]"
python -m readladder serve --open
```

没有临床照片也能开发：仓库内的四张脱敏样例覆盖甲流阳性/阴性、乙流阳性/阴性；公共基准会在运行时生成合成色卡。

## 2. 提交前必须跑

```bash
python scripts/verify_all.py
```

它会依次跑九个契约测试、公共基准、版本一致性与权重 provenance；任何一步失败都非零退出。也可以逐个跑：

```bash
python tests/test_core.py
python tests/test_colorcard.py
python tests/test_reference_formats.py
python tests/test_http.py
python tests/test_mcp.py
python tests/test_mcp_security.py
python tests/test_calibration.py
python tests/test_model_parity.py
python tests/test_benchmark.py
```

公共基准也可以单独跑：

```bash
python -m benchmarks.run_public --json-out benchmarks/latest.json --markdown-out benchmarks/REPORT.md
```

## 3. 改代码的约定

- **不要改冻结权重**。`models/readout_L4.npz` 是 0.1.0 起固定的实验资产；换模型请新建文件并更新模型卡，而不是覆盖。
- **不要用临床照片做测试**。仓库只接受脱敏样例或合成数据；提交前检查文件名、水印、EXIF。
- **改输出字段要同步三处**：`core.py` 的 JSON、`ui.html` 的表格/CSV、`cli.py` 的 CSV 表头。字段名保持一致，错误行也要补齐列数。
- **新增依赖要说明理由**。运行时依赖保持 numpy + OpenCV；PDF 支持是可选依赖。
- **本地路径必须过 MCP 白名单**。新增读文件工具时调用 `mcp_server._resolve_path`，不要直接 `open(user_input)`。
- **中文路径**：读写图片用 `readladder.card.imread_u/imwrite_u`，不要直接 `cv2.imread/imwrite`。
- **表格/文档里的数字必须能指回 JSON 或报告**；不要写“看起来合理”的估计值。

## 4. PR 检查清单

- [ ] `python scripts/verify_all.py` 全过（九个测试 + 公共基准 5/5 + 版本/provenance）。
- [ ] 新增/修改的行为有测试或基准覆盖。
- [ ] 没有提交临床原图、受试者编号、医院名、本机绝对路径。
- [ ] README / docs / CHANGELOG 至少有一处同步。
- [ ] 如果改了 UI，附一张本地 127.0.0.1:8770 的截图（不要用在线页冒充本地）。
- [ ] 如果改了模型或阈值，更新 `MODEL_CARD.md` 与 `docs/BENCHMARKS.md`。

## 5. 报告问题

用 issue 模板提供：版本、命令、期望、实际、最小复现。不要贴临床影像；需要时用 `samples/` 的样例或自行脱敏。安全边界相关的问题请同时看 [SECURITY.md](SECURITY.md)。

## 6. 许可

代码以 MIT 许可提交；样例照片仅限测试用途，不授予再分发临床原始影像的权利。
