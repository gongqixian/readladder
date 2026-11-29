# -*- coding: utf-8 -*-
"""Reference-format regression: vector PDF bars and graded line cards.

These two formats are the ones that used to fail in 0.2.0 ("reference load
failed").  They are synthetic on purpose: no clinical image is redistributed,
yet the geometry and colour order match the real BiotesT cards.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import cv2
import numpy as np
from PIL import Image, ImageDraw

from readladder import colorcard as cc


def _pdf_bytes():
    import fitz  # optional dependency; skip with a clear message below

    doc = fitz.open()
    pg = doc.new_page(width=420, height=300)
    for i in range(10):
        t = i / 9.0
        rgb = (0.98 - 0.55 * t, 0.90 - 0.50 * t, 0.99 - 0.45 * t)
        pg.draw_rect(fitz.Rect(50, 40 + i * 22, 82, 41.7 + i * 22), color=None, fill=rgb)
    raw = doc.tobytes()
    doc.close()
    return raw


def _line_card():
    w, h = 1400, 800
    img = Image.new("RGB", (w, h), (250, 249, 247))
    d = ImageDraw.Draw(img)
    # two warm header rules define one card panel
    d.rectangle([98, 100, 1242, 106], fill=(235, 80, 30))
    d.rectangle([98, 720, 1242, 726], fill=(235, 80, 30))
    for i in range(10):
        x = 135 + i * 109
        t = i / 9.0
        col = (int(250 - 80 * t), int(210 - 110 * t), int(225 - 95 * t))
        d.rectangle([x - 2, 220, x + 2, 600], fill=col)
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)


def test_pdf_vector():
    try:
        raw = _pdf_bytes()
    except Exception as exc:
        print("pdf: SKIP (%s)" % exc)
        return None
    pal = cc.extract_pdf_palette(raw, order="luma")
    assert pal["n"] == 10, pal
    assert pal["mode"] == "vector" and pal["source_kind"] == "pdf", pal
    assert pal["entries"][0]["L"] > pal["entries"][-1]["L"], pal
    assert pal["entries"][0]["level"] == 1 and pal["entries"][-1]["level"] == 10
    return pal


def test_line_card():
    pal = cc.extract_line_levels(_line_card(), order="luma")
    assert pal["n"] == 10, pal
    assert pal["mode"] == "lines", pal
    assert pal["orientation"] == "v", pal
    assert abs(pal["step"] - 109.0) < 1.0, pal
    assert pal["entries"][0]["L"] > pal["entries"][-1]["L"], pal
    return pal


def main():
    pdf = test_pdf_vector()
    if pdf:
        print("pdf    : n=%d mode=%s first=%s last=%s" % (
            pdf["n"], pdf["mode"], pdf["entries"][0]["hex"], pdf["entries"][-1]["hex"]))
    line = test_line_card()
    print("lines  : n=%d step=%.1f first=%s last=%s" % (
        line["n"], line["step"], line["entries"][0]["hex"], line["entries"][-1]["hex"]))
    print("reference formats: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
