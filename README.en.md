<div align="center">

# ReadLadder

**Colorimetric card reader — any colour card, test strip or PDF reference → integer level, ΔE00 and an abstention flag.**

[![Release](https://img.shields.io/github/v/release/gongqixian/readladder?color=2f6f4e)](https://github.com/gongqixian/readladder/releases/latest)
[![Online](https://img.shields.io/badge/online-live-2f6f4e)](https://gongqixian.github.io/readladder/?v=5)
[![Python](https://img.shields.io/badge/python-3.9%2B-3776ab)](pyproject.toml)
[![MCP](https://img.shields.io/badge/MCP-5%20tools-6b4fbb)](docs/MCP.md)
[![Agent Skill](https://img.shields.io/badge/agent-skill-6b4fbb)](SKILL.md)
[![License](https://img.shields.io/badge/license-MIT-black)](LICENSE)

[**▶ Online demo**](https://gongqixian.github.io/readladder/?v=5) · [**⬇ Windows bundle**](https://github.com/gongqixian/readladder/releases/latest) · [**🧩 MCP**](docs/MCP.md) · [**🧠 Agent Skill**](SKILL.md) · [**📄 Technical report**](docs/report/ReadLadder-technical-report-zh.docx)

</div>

![Platform](docs/images/ui-final.png)

ReadLadder reads phone photos of colorimetric cards and lateral-flow strips. It has two modes that share one pipeline:

- **Reference-driven (any card).** Upload the sample photo(s) and one reference — a colour chart, a graded strip, a PDF page from a manual, or a saved colour-scale JSON. The reference defines levels 1…N; the reader maps the reactive zone to the nearest integer level, reports the CIEDE2000 distance, the runner-up level and whether the call should be abstained.
- **Flu A+B (validated).** A frozen readout model for influenza A/B antigen cassettes: positivity, integer grade 1–10 with a ±1 range, quality flags, and an L0–L4 conditioning breakdown.

Everything runs locally on CPU with numpy + OpenCV; no pretrained weights, no GPU, no upload.

## 0.2.1 additions

0.2.1 does not change the model. It hardens the engineering boundary: regression tests for both previously failing reference formats, a Python↔browser weight-parity test, a default MCP path allow-list, and one-command self-check.

- **Reference-format regressions.** `tests/test_reference_formats.py` covers synthetic vector PDF bars and a graded line card (level count, order and geometry).
- **Model parity.** `tests/test_model_parity.py` compares every A/B weight, bias, mean, scale and grade cut between `web/model.js` and `readout_L4.npz`.
- **Self-check.** `python scripts/verify_all.py` runs nine tests, the public benchmark, version consistency and provenance; it exits non-zero on any drift.
- **MCP path allow-list.** Local-path tools resolve against `READLADDER_ALLOWED_ROOTS` (default: cwd + bundled samples); `..` batch patterns are rejected.

### 0.2.0 (history)

- **Attribution on every result.** Each channel reports its L0/L4 scores, whether the sign flipped, the first rung that flipped, all flipping rungs and the margin gain. The UI prints `L0 negative → L2 positive`; the CLI and batch CSV carry the same fields.
- **Retake advice.** `quality.advice` turns flags into one actionable instruction (`retake_closer`, `retake_sharper`, `retake_glare`, `retake_alignment`, `retake_card_not_found`).
- **Provenance.** Every result carries the model filename, SHA-256, package version and thresholds, so a reported number can be traced to a specific weight file.
- **Threshold recalibration.** `readladder calibrate --labels labels.csv --target-specificity 0.95` implements the report's conclusion: ranking transfers, the threshold does not.
- **Public benchmark.** `python -m benchmarks.run_public` checks a synthetic 10-patch chart, a 10-line card, a vector PDF, four de-identified samples and the model hash; 5/5 is required.

## All entry points

| Entry | Open / command | What it is |
|---|---|---|
| **Online demo** | <https://gongqixian.github.io/readladder/?v=5> | Same `readladder/ui.html` as the local platform; sample result is inlined, so it opens without a second request |
| **Single-file offline** | <https://gongqixian.github.io/readladder/offline.html> | One HTML file; save and double-click; works without network |
| **README mirror** | <https://gongqixian.github.io/readladder/readme.html> | Full project page when github.com is unreachable |
| **Windows bundle** | [Release `readladder-0.2.1-win.zip`](https://github.com/gongqixian/readladder/releases/latest) | Unzip and double-click `ReadLadder.exe`; bundled Python + numpy/OpenCV/PyMuPDF; no terminal |
| **pip / source** | `python -m pip install "readladder[pdf] @ git+https://github.com/gongqixian/readladder.git"` | CLI, HTTP, MCP; `python -m readladder serve --open` |
| **MCP server** | `python -m readladder.mcp_server` | 5 tools: read, read_base64, batch, colorcard, health |
| **Agent Skill** | [SKILL.md](SKILL.md) · [install_skill.ps1](scripts/install_skill.ps1) | Teaches an agent when to call, how to interpret, when to abstain |
| **WorkBuddy / CodeBuddy plugin** | [integrations/workbuddy](integrations/workbuddy) | plugin.json + mcp-config.json + skills |
| **DSH** | [dsh-mcp.patch.yml](integrations/dsh-mcp.patch.yml) | Settings → MCP servers, or merge into `cordis.patch.yml` |
| **Docs** | [INSTALL](docs/INSTALL.md) · [USAGE](docs/USAGE.md) · [MCP](docs/MCP.md) · [BENCHMARKS](docs/BENCHMARKS.md) · [ARCHITECTURE](docs/ARCHITECTURE.md) · [FAQ](docs/FAQ.md) | Everything, including the full entry index in [docs/ENTRYPOINTS.md](docs/ENTRYPOINTS.md) |
| **Model card / data / security** | [MODEL_CARD](MODEL_CARD.md) · [DATA](DATA.md) · [SECURITY](SECURITY.md) · [CONTRIBUTING](CONTRIBUTING.md) | Weights, training data, reproducible vs non-reproducible parts, deployment boundaries |

## Quick start

```bash
git clone https://github.com/gongqixian/readladder.git
cd readladder
python -m pip install -e ".[pdf]"
python -m readladder serve --open     # http://127.0.0.1:8770
```

On Windows, unzip the release and double-click `ReadLadder.exe`; it is a native no-console launcher that starts `pythonw`, waits for port 8770, then opens the browser. If SmartScreen blocks it, choose **More info → Run anyway**, or fall back to `scripts\start_platform.vbs`.

## What makes it different

- **Attribution, not just an accuracy number.** The same frozen model reads every photo five times — raw frame, card crop, wordmark-normalised frame, ECC-refined frame, photometrically normalised frame (L0–L4). On 60 clinical phone photos, influenza A positivity AUC rises from **0.679 to 0.852** and accuracy from **0.650 to 0.917** without touching a single weight.
- **No fake precision.** Ordinal regression on 1–10 grades reaches only 0.43 ±1 agreement; an 8-bin empirical mapping reaches 0.83 / 0.78. The UI, CLI and CSV therefore report `grade ±1`, never two-decimal scores.
- **Abstention is a feature.** A call is withheld when the best and runner-up colours are too close (margin < 2) or the sample lies outside the reference scale (ΔE > 12), and when the model score is near the decision boundary (|score| < 0.35).
- **Four entry layers, one core.** Browser, CLI/batch, a five-tool MCP server, and an agent skill/plugin all use the same package.

## Benchmarks (n=60, leave-one-out)

| Target | Input | AUC [95% CI] | Accuracy | Sensitivity | Specificity |
|---|---|---|---|---|---|
| Influenza A | L0 raw | 0.679 [0.525, 0.825] | 0.650 | 0.381 | 0.795 |
| Influenza A | L4 photometric | **0.852 [0.709, 0.968]** | **0.917** | 0.810 | 0.974 |
| Influenza B | L0 raw | 0.558 [0.365, 0.733] | 0.683 | 0.476 | 0.795 |
| Influenza B | L4 photometric | **0.814 [0.687, 0.919]** | **0.783** | 0.667 | 0.846 |

Cross-centre transfer (zero retraining): 0.920 AUC on the 173 held-out subjects from centre 1, 0.710 on 156 subjects from centre 2 — ranking survives, thresholds do not (sensitivity 0.222 at threshold 0). Influenza B does not transfer (0.588 / 0.555). Full tables, abstention curves and negative results: [docs/BENCHMARKS.md](docs/BENCHMARKS.md).

## MCP

```bash
python -m readladder mcp
```

Tools: `readladder_read_image`, `readladder_read_image_base64`, `readladder_read_batch`, `readladder_colorcard`, `readladder_health`. Register with any stdio MCP host; see [docs/MCP.md](docs/MCP.md). By default the server only reads the process working directory and bundled samples; set `READLADDER_ALLOWED_ROOTS` to opt in to another folder. The agent skill lives in [SKILL.md](SKILL.md), and the WorkBuddy/CodeBuddy plugin in [integrations/workbuddy](integrations/workbuddy).

## Limitations

1. The reference-driven path does matching, not assay chemistry: lighting/white balance differences between reference and sample shift the colour distance.
2. The Flu A+B model is trained for that cassette only; other cards need the generic mode or a retrained readout.
3. Thresholds do not transfer across centres; recalibrate with 20–30 labelled cases (including ≥5 weak positives). The n=60 main set is single-centre; the model card states this explicitly.
4. The visual-language-model comparison arm is incomplete (model subscription expired); it is reported as a gap, not as a result.
5. Research and workflow validation only — not a medical device.

## Citation and licence

```bibtex
@software{gong2026readladder,
  author  = {Gong, Qixian},
  title   = {ReadLadder: colorimetric card reading under input-condition control},
  year    = {2026},
  version = {0.2.1},
  url     = {https://github.com/gongqixian/readladder}
}
```

MIT for source code, documentation, and synthetic benchmark fixtures (see [LICENSE](LICENSE)). The four redacted sample photographs are clinical records provided for testing only; their redistribution boundary is in [NOTICE](NOTICE). The original clinical archive is not included.