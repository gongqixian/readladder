# -*- coding: utf-8 -*-
"""Canonical frame derived from the printed wordmark.

The wordmark is a rigid, identical mark on every cassette, so the similarity
transform that maps it onto a fixed rectangle also maps the whole card onto a
fixed template -- scale, rotation and translation included, with no reliance on
outline segmentation.
"""
import numpy as np, cv2

CANON_W, CANON_H = 240, 860
WM_CENTRE = (120.0, 175.0)
WM_WIDTH = 205.0

def similarity_from_wordmark(res):
    """Similarity mapping image -> canonical, from a wordmark match dict."""
    s = WM_WIDTH / float(res["w"])                      # canonical px per image px
    th = np.radians(-res["angle"])                      # rotate the mark upright
    cx, cy = res["x"] + res["w"] / 2.0, res["y"] + res["h"] / 2.0
    a, b = s * np.cos(th), s * np.sin(th)
    M = np.array([[a, -b, WM_CENTRE[0] - (a * cx - b * cy)],
                  [b,  a, WM_CENTRE[1] - (b * cx + a * cy)]], np.float64)
    return M.astype(np.float32)

def warp_canon(bgr, res, size=(CANON_W, CANON_H), scale=1.0):
    M = similarity_from_wordmark(res)
    if scale != 1.0:
        S = np.array([[scale, 0.0, 0.0], [0.0, scale, 0.0], [0.0, 0.0, 1.0]], np.float32)
        M3 = np.vstack([similarity_from_wordmark(res), [0.0, 0.0, 1.0]]).astype(np.float32)
        M = (S @ M3)[:2].astype(np.float32)
    return cv2.warpAffine(bgr, M, size, flags=cv2.INTER_CUBIC, borderValue=(255, 255, 255))
