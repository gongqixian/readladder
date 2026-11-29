# -*- coding: utf-8 -*-
"""Public, deterministic benchmark for ReadLadder.

Clinical photos cannot be redistributed, so this harness checks the parts that can
be reproduced anywhere: a synthetic 10-patch chart, a synthetic 10-line card, a
vector PDF chart, and the four de-identified samples in ``samples/``. It is the
public half of the evidence; the n=60 clinical table lives in the technical report.
"""
import argparse
import datetime as _dt
import json
import os
import sys
import tempfile

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from readladder import colorcard as cc
from readladder.card import imread_u, imwrite_u
from readladder.core import Readout, __version__

EXPECTED = {
    "sample_01.jpg": {"A": (9, True), "B": (1, False), "A_first_flip": "L2"},
    "sample_02.jpg": {"A": (1, False), "B": (8, True), "A_first_flip": "L2"},
    "sample_03.jpg": {"A": (9, True), "B": (1, False), "A_first_flip": "L2"},
    "sample_04.jpg": {"A": (1, False), "B": (1, False), "A_first_flip": "L2"},
}


def _chart(path):
    W, H = 900, 500
    img = np.full((H, W, 3), 255, np.uint8)
    cols = [(235, 225, 245), (220, 205, 240), (200, 180, 232), (180, 155, 222),
            (160, 130, 210), (140, 105, 200), (120, 80, 188), (100, 60, 172),
            (80, 42, 150), (58, 28, 110)]
    for i, c in enumerate(cols):
        x = 60 + i * 80
        cv2.rectangle(img, (x, 180), (x + 55, 320), c, -1)
        cv2.rectangle(img, (x, 180), (x + 55, 320), (40, 40, 40), 1)
    imwrite_u(path, img)


def _line_card(path):
    W, H = 900, 520
    img = np.full((H, W, 3), 255, np.uint8)
    cv2.line(img, (50, 50), (850, 50), (30, 100, 235), 6)
    for i in range(10):
        x = 80 + i * 82
        sat = int(25 + i * 24)
        bgr = cv2.cvtColor(np.uint8([[[0, sat, 255]]]), cv2.COLOR_HSV2BGR)[0, 0]
        cv2.line(img, (x, 100), (x, 500), tuple(int(v) for v in bgr), 4)
    imwrite_u(path, img)


def _pdf(path):
    try:
        import fitz
    except Exception:
        return False
    cols = [(0.95, 0.92, 1.0), (0.88, 0.82, 0.97), (0.78, 0.68, 0.94),
            (0.68, 0.55, 0.90), (0.58, 0.42, 0.86), (0.48, 0.30, 0.80),
            (0.38, 0.20, 0.72), (0.28, 0.13, 0.60), (0.18, 0.08, 0.45),
            (0.08, 0.03, 0.28)]
    doc = fitz.open()
    pg = doc.new_page(width=400, height=300)
    for i, c in enumerate(cols):
        pg.draw_rect(fitz.Rect(100, 40 + i * 20, 220, 52 + i * 20), color=None, fill=c)
    doc.save(path)
    doc.close()
    return True


def _check(name, ok, detail):
    return {"name": name, "ok": bool(ok), "detail": detail}


def run(verbose=True):
    checks = []
    with tempfile.TemporaryDirectory() as d:
        chart = os.path.join(d, "chart.png")
        lines = os.path.join(d, "lines.png")
        pdf = os.path.join(d, "chart.pdf")
        _chart(chart)
        _line_card(lines)

        pal = cc.extract_palette(imread_u(chart))
        checks.append(_check("reference.patches", pal.get("n") == 10 and pal.get("mode") == "patches",
                             {"n": pal.get("n"), "mode": pal.get("mode"), "entries": len(pal.get("entries", []))}))

        lin = cc.extract_line_levels(imread_u(lines))
        checks.append(_check("reference.lines", lin.get("n") == 10 and lin.get("step", 0) > 10,
                             {"n": lin.get("n"), "mode": lin.get("mode"), "step": lin.get("step"),
                              "entries": len(lin.get("entries", []))}))

        has_pdf = _pdf(pdf)
        if has_pdf:
            pv = cc.extract_pdf_palette(pdf)
            checks.append(_check("reference.pdf_vector", pv.get("n") == 10 and pv.get("mode") == "vector",
                                 {"n": pv.get("n"), "mode": pv.get("mode"), "entries": len(pv.get("entries", []))}))
        else:
            checks.append(_check("reference.pdf_vector", False, {"error": "PyMuPDF not installed"}))

        reader = Readout()
        model = {}
        for name, want in EXPECTED.items():
            path = os.path.join(ROOT, "samples", name)
            res = reader.read(path, include_crops=False)
            a, b = res.get("verdict", {}).get("A", {}), res.get("verdict", {}).get("B", {})
            attr = (res.get("attribution") or {}).get("A") or {}
            ok = (a.get("grade") == want["A"][0] and a.get("positive") == want["A"][1]
                  and b.get("grade") == want["B"][0] and b.get("positive") == want["B"][1]
                  and attr.get("first_flip") == want["A_first_flip"])
            model[name] = {"ok": ok, "A": [a.get("grade"), a.get("positive")],
                           "B": [b.get("grade"), b.get("positive")],
                           "A_first_flip": attr.get("first_flip")}
        checks.append(_check("model.four_samples", all(v["ok"] for v in model.values()), model))

        prov = reader.provenance()
        checks.append(_check("provenance.model_hash", len(prov.get("model_sha256", "")) == 64,
                             {"model": prov.get("model"), "sha256": (prov.get("model_sha256") or "")[:16] + "..."}))

    report = {
        "ok": all(c["ok"] for c in checks),
        "version": __version__,
        "generated_at": _dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "checks": checks,
        "summary": "%d/%d checks passed" % (sum(1 for c in checks if c["ok"]), len(checks)),
    }
    if verbose:
        print(report["summary"])
        for c in checks:
            print("  %-26s %s" % (c["name"], "PASS" if c["ok"] else "FAIL"))
    return report


def markdown(report):
    lines = ["# Public benchmark report", "", "- Version: `%s`" % report["version"],
             "- Generated: %s" % report["generated_at"], "- Result: **%s**" % report["summary"], "",
             "| Check | Result | Detail |", "|---|---|---|"]
    for c in report["checks"]:
        detail = json.dumps(c["detail"], ensure_ascii=False)
        lines.append("| %s | %s | `%s` |" % (c["name"], "PASS" if c["ok"] else "FAIL", detail.replace("|", "\\|")))
    lines += ["", "The n=60 clinical table (AUC, confidence intervals, cross-centre transfer) is",
              "in `docs/report/ReadLadder-technical-report-zh.docx`; the photographs are not",
              "redistributed because they are clinical records.", ""]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="ReadLadder public benchmark")
    ap.add_argument("--json-out", default=None)
    ap.add_argument("--markdown-out", default=None)
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)
    rep = run(verbose=not a.quiet)
    if a.json_out:
        with open(a.json_out, "w", encoding="utf-8") as fh:
            json.dump(rep, fh, ensure_ascii=False, indent=2)
    if a.markdown_out:
        with open(a.markdown_out, "w", encoding="utf-8") as fh:
            fh.write(markdown(rep))
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
