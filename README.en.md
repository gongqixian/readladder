<div align="center">

# ReadLadder

**Zero-install browser demo (single file):** https://gongqixian.github.io/readladder/offline.html  
**CDN mirror:** https://cdn.jsdelivr.net/gh/gongqixian/readladder@gh-pages/

**Colorimetric card reader — any colour card, test strip or PDF reference → integer level, ΔE and an abstention flag.**

[![Release](https://img.shields.io/github/v/release/gongqixian/readladder?color=2f6f4e)](https://github.com/gongqixian/readladder/releases/latest)
[![Python](https://img.shields.io/badge/python-3.9%2B-3776ab)](pyproject.toml)
[![License](https://img.shields.io/badge/license-MIT-black)](LICENSE)

</div>

![Platform](docs/images/ui-final.png)

ReadLadder reads phone photos of colorimetric cards and lateral-flow strips. It has two modes that share one pipeline:

- **Reference-driven (any card).** Upload the sample photo(s) and one reference — a colour chart, a graded strip, a PDF page from a manual, or a saved colour-scale JSON. The reference defines levels 1…N; the reader maps the reactive zone to the nearest integer level, reports the CIEDE2000 distance, the runner-up level and whether the call should be abstained.
- **Flu A+B (validated).** A frozen readout model for influenza A/B antigen cassettes: positivity, integer grade 1–10 with a ±1 range, quality flags, and an L0–L4 conditioning breakdown.

Everything runs locally on CPU with numpy + OpenCV; no pretrained weights, no GPU, no upload.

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
- **Three entry points, one core.** Browser platform, CLI/batch, and an MCP server with five tools for agent hosts.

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

Tools: `readladder_read_image`, `readladder_read_image_base64`, `readladder_read_batch`, `readladder_colorcard`, `readladder_health`. Register with any stdio MCP host; see [docs/MCP.md](docs/MCP.md).

## Limitations

1. The reference-driven path does matching, not assay chemistry: lighting/white balance differences between reference and sample shift the colour distance.
2. The Flu A+B model is trained for that cassette only; other cards need the generic mode or a retrained readout.
3. Thresholds do not transfer across centres; recalibrate with 20–30 labelled cases (including ≥5 weak positives).
4. The visual-language-model comparison arm is incomplete (model subscription expired); it is reported as a gap, not as a result.
5. Research and workflow validation only — not a medical device.

## Citation and licence

```bibtex
@software{gong2026readladder,
  author  = {Gong, Qixian},
  title   = {ReadLadder: colorimetric card reading under input-condition control},
  year    = {2026},
  version = {0.1.1},
  url     = {https://github.com/gongqixian/readladder}
}
```

MIT for code; sample photographs are redacted clinical archive images, provided for testing only. Chinese README: [README.md](README.md).
