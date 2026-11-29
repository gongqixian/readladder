# Public benchmark report

- Version: `0.2.0`
- Generated: 2026-11-29T15:35:26+08:00
- Result: **5/5 checks passed**

| Check | Result | Detail |
|---|---|---|
| reference.patches | PASS | `{"n": 10, "mode": "patches", "entries": 10}` |
| reference.lines | PASS | `{"n": 10, "mode": "lines", "step": 82.0, "entries": 10}` |
| reference.pdf_vector | PASS | `{"n": 10, "mode": "vector", "entries": 10}` |
| model.four_samples | PASS | `{"sample_01.jpg": {"ok": true, "A": [9, true], "B": [1, false], "A_first_flip": "L2"}, "sample_02.jpg": {"ok": true, "A": [1, false], "B": [8, true], "A_first_flip": "L2"}, "sample_03.jpg": {"ok": true, "A": [9, true], "B": [1, false], "A_first_flip": "L2"}, "sample_04.jpg": {"ok": true, "A": [1, false], "B": [1, false], "A_first_flip": "L2"}}` |
| provenance.model_hash | PASS | `{"model": "readout_L4.npz", "sha256": "367adf6ad28408fa..."}` |

The n=60 clinical table (AUC, confidence intervals, cross-centre transfer) is
in `docs/report/ReadLadder-technical-report-zh.docx`; the photographs are not
redistributed because they are clinical records.
