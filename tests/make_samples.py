# -*- coding: utf-8 -*-
"""Produce two redacted sample photos for /samples (no readable subject ID, no hospital name)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "pipeline"))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "pkg"))
import cv2
import make_gif as G
from readladder import card, text_anchor

OUT = os.path.join(os.path.dirname(HERE), "samples")
os.makedirs(OUT, exist_ok=True)
tpl = card.imread_u(G.TPL_WM)
tpl = cv2.cvtColor(tpl, cv2.COLOR_BGR2GRAY) if tpl.ndim == 3 else tpl

for cid, name in (("S008", "sample_01.jpg"), ("S003", "sample_02.jpg")):
    img = card.imread_u(os.path.join(G.RAW, cid + ".jpg"))
    res = text_anchor.find_wordmark(img, tpl)
    h, w = img.shape[:2]
    out = G.pixelate(img, res["x"] - 0.2 * res["w"], res["y"] - 1.45 * res["h"],
                     res["x"] + 1.6 * res["w"], res["y"] - 0.02 * res["h"], block=11)
    out = G.pixelate(out, 0.02 * w, 0.895 * h, 0.98 * w, 1.0 * h, block=22)
    path = os.path.join(OUT, name)
    ok, buf = cv2.imencode(".jpg", out, [int(cv2.IMWRITE_JPEG_QUALITY), 88])
    buf.tofile(path)
    print(name, out.shape, os.path.getsize(path))
