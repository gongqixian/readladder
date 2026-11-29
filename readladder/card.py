# -*- coding: utf-8 -*-
"""Cassette localisation + rectification (L2).

Detection = multi-hypothesis bright-blob search:
  threshold sweep (median+k, percentile) x closing kernel sizes -> contours ->
  quad gates (aspect / extent / brightness / fill) -> best score.
Rectification = order corners, put the long axis vertical, warp to a canonical
  200x600 card, then flip 180 deg so the ink-rich (label) end is at the top.
"""
import numpy as np
import cv2

CARD_W, CARD_H = 200, 600

def imread_u(path):
    try:
        return cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_COLOR)
    except Exception:
        return None

def imwrite_u(path, img):
    ok, buf = cv2.imencode(".png", img)
    if ok:
        buf.tofile(path)
    return ok

def downscale(img, target=1000):
    h, w = img.shape[:2]
    s = target / float(max(h, w))
    if s < 1.0:
        return cv2.resize(img, (int(round(w*s)), int(round(h*s))), interpolation=cv2.INTER_AREA), s
    return img, 1.0

def order_quad(pts):
    pts = np.asarray(pts, dtype=np.float32).reshape(4, 2)
    s = pts.sum(1); d = np.diff(pts, axis=1).ravel()
    return np.array([pts[np.argmin(s)], pts[np.argmin(d)], pts[np.argmax(s)], pts[np.argmax(d)]], dtype=np.float32)

def _score_quad(c, gray, h, w):
    a = cv2.contourArea(c)
    af = a / float(h * w)
    if af < 0.003 or af > 0.45:
        return None
    (cx, cy), (rw, rh), ang = cv2.minAreaRect(c)
    if min(rw, rh) < 10:
        return None
    ar = max(rw, rh) / max(1e-6, min(rw, rh))
    if ar < 1.6 or ar > 6.0:
        return None
    ext = a / max(1e-6, rw * rh)
    if ext < 0.55:
        return None
    m = np.zeros(gray.shape, np.uint8); cv2.drawContours(m, [c], -1, 255, -1)
    mv = float(cv2.mean(gray, mask=m)[0])
    sd = float(cv2.meanStdDev(gray, mask=m)[1][0][0])
    if mv < 165:
        return None
    s_ar = 1.0 - min(1.0, abs(ar - 3.2) / 3.2)
    s_af = min(1.0, af / 0.08)
    s_ext = max(0.0, (ext - 0.55) / 0.40)
    s_mv = min(1.0, max(0.0, (mv - 165) / 60.0))
    s_sd = 1.0 - min(1.0, max(0.0, (sd - 12) / 40.0))
    score = 0.34*s_ar + 0.24*s_ext + 0.18*s_mv + 0.12*s_sd + 0.12*s_af
    box = order_quad(cv2.boxPoints(((cx, cy), (rw, rh), ang)))
    return dict(score=score, quad=box, af=af, ar=ar, ext=ext, mv=mv, sd=sd, angle=ang)

def detect_card(bgr, target=1000):
    img, sc = downscale(bgr, target)
    h, w = img.shape[:2]
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    S, V = hsv[:, :, 1], hsv[:, :, 2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    base = float(np.median(gray))
    ths = sorted({base + 25, base + 38, float(np.percentile(gray, 88)),
                  float(np.percentile(gray, 95)), 180.0, 200.0})
    best = None
    for t in ths:
        mask = (((gray > t) & (S < 75)).astype(np.uint8)) * 255
        if mask.mean() < 0.3:
            continue
        for k in (9, 21, 35):
            m2 = cv2.morphologyEx(mask, cv2.MORPH_CLOSE,
                                  cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
            cnts, _ = cv2.findContours(m2, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            for c in cnts:
                r = _score_quad(c, gray, h, w)
                if r and (best is None or r["score"] > best["score"]):
                    best = r
    if best is None:
        return dict(found=False, quad=None, score=0.0, af=0.0, ar=0.0, ext=0.0, mv=0.0)
    q = best["quad"] / sc
    return dict(found=True, quad=q.tolist(), score=round(float(best["score"]), 4),
                af=round(float(best["af"]), 4), ar=round(float(best["ar"]), 2),
                ext=round(float(best["ext"]), 3), mv=round(float(best["mv"]), 1))

def warp_card(bgr, quad, w=CARD_W, h=CARD_H):
    q = order_quad(quad)
    d_top = np.linalg.norm(q[1] - q[0]); d_left = np.linalg.norm(q[3] - q[0])
    if d_top > d_left:                      # long axis is horizontal -> rotate order
        q = np.array([q[3], q[0], q[1], q[2]], dtype=np.float32)
    dst = np.array([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]], dtype=np.float32)
    M = cv2.getPerspectiveTransform(q, dst)
    out = cv2.warpPerspective(bgr, M, (w, h), flags=cv2.INTER_LINEAR)
    top = out[: int(h*0.14)]; bot = out[int(h*0.86):]
    g1 = cv2.cvtColor(top, cv2.COLOR_BGR2GRAY); g2 = cv2.cvtColor(bot, cv2.COLOR_BGR2GRAY)
    ink_top = float((g1 < 0.62 * np.median(g1)).mean())
    ink_bot = float((g2 < 0.62 * np.median(g2)).mean())
    ink = (ink_top, ink_bot)
    if ink_bot > ink_top * 1.35:
        out = cv2.rotate(out, cv2.ROTATE_180)
    return out, ink

def band_profiles(card):
    """Row/column darkness profiles of the result window area (for L3)."""
    g = cv2.cvtColor(card, cv2.COLOR_BGR2GRAY).astype(np.float32)
    h, w = g.shape
    roi = g[int(h*0.28):int(h*0.68), int(w*0.28):int(w*0.78)]
    row = roi.mean(1)
    col = roi.mean(0)
    return row, col
