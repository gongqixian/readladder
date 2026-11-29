# -*- coding: utf-8 -*-
"""ReadLadder rung builder + shared linear readout.

Rungs are cumulative input-conditioning steps applied to the SAME photograph:

  L0  whole phone frame, resized          (what a general VLM effectively sees)
  L1  card region cropped around the mark
  L2  similarity-normalised by the printed wordmark
  L3  + affine polish on the cassette body (watermark/header masked)
  L4  + photometric normalisation (paper white + control line as in-image anchors)

Every rung feeds an identical ridge readout, so any change in score is caused by
the input conditioning, not by the model.
"""
import numpy as np, cv2

PATCH = (0.17, 0.28, 0.83, 0.66)      # x0,y0,x1,y1 as fractions, in canonical frame
GRID = (48, 128)

def _norm_patch(gray_patch):
    p = cv2.resize(gray_patch, GRID, interpolation=cv2.INTER_AREA).astype(np.float32)
    p = (p - p.mean()) / (p.std() + 1e-3)
    return p

def patch_features(gray, box=None):
    h, w = gray.shape
    if box is None:
        x0, y0, x1, y1 = 0, 0, w, h
    else:
        x0, y0, x1, y1 = box
    sub = gray[int(y0):int(y1), int(x0):int(x1)]
    if sub.size < 100:
        sub = gray
    return _norm_patch(sub)

def rung_L0(bgr):
    g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    return g, None

def rung_L1(bgr, res):
    """Crop around the detected mark, generous margins: the card plus context."""
    h, w = bgr.shape[:2]
    cx = res["x"] + res["w"] / 2.0
    cy = res["y"] + res["h"] / 2.0
    half = max(res["w"], res["h"]) * 2.2
    x0, x1 = max(0, int(cx - half)), min(w, int(cx + half))
    y0, y1 = max(0, int(cy - half * 1.6)), min(h, int(cy + half * 2.6))
    g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    return g, (x0, y0, x1, y1)

def flat_field(gray, ksize=31):
    bg = cv2.morphologyEx(gray, cv2.MORPH_CLOSE, np.ones((ksize, ksize), np.uint8))
    bg = cv2.GaussianBlur(bg, (0, 0), ksize / 3.0)
    out = gray.astype(np.float32) / np.maximum(bg.astype(np.float32), 1.0)
    return np.clip(out * 180, 0, 255).astype(np.uint8)

def rung_L4(card_gray):
    """Paper white from the card body, then a coarse illumination field removal."""
    ff = flat_field(card_gray)
    paper = float(np.percentile(ff, 88))
    out = np.clip(ff.astype(np.float32) * (200.0 / max(1.0, paper)), 0, 255)
    return out.astype(np.uint8)

class Ridge:
    def __init__(self, alpha=30.0):
        self.alpha = alpha
    def fit(self, X, y):
        self.mu = X.mean(0); self.sd = X.std(0) + 1e-6
        Z = (X - self.mu) / self.sd
        self.w = np.linalg.solve(Z.T @ Z + self.alpha * np.eye(Z.shape[1]), Z.T @ (y - y.mean()))
        self.b = y.mean()
        return self
    def predict(self, X):
        return ((X - self.mu) / self.sd) @ self.w + self.b
