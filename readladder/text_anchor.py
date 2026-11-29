# -*- coding: utf-8 -*-
"""Anchor on the printed product-name block.

Every cassette carries the same printed "Flu A+B" wordmark in the same place
relative to the window and the sample well. Locating that wordmark by
normalised correlation therefore fixes translation, scale and rotation without
ever segmenting the card outline. Two-stage: a coarse sweep on a small image,
then a local refine at native resolution.
"""
import numpy as np, cv2

def _match(gray, tpl, scale):
    t = cv2.resize(tpl, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    if t.shape[0] >= gray.shape[0] or t.shape[1] >= gray.shape[1]:
        return None
    r = cv2.matchTemplate(gray, t, cv2.TM_CCOEFF_NORMED)
    _, mx, _, loc = cv2.minMaxLoc(r)
    return float(mx), int(loc[0]), int(loc[1]), t.shape[1], t.shape[0]

def _rot(tpl, deg):
    h, w = tpl.shape[:2]
    c = (w / 2.0, h / 2.0)
    M = cv2.getRotationMatrix2D(c, deg, 1.0)
    cos, sin = abs(M[0, 0]), abs(M[0, 1])
    nw, nh = int(h * sin + w * cos), int(h * cos + w * sin)
    M[0, 2] += nw / 2 - c[0]; M[1, 2] += nh / 2 - c[1]
    return cv2.warpAffine(tpl, M, (nw, nh), flags=cv2.INTER_LINEAR, borderValue=255)

def find_wordmark(bgr, tpl, coarse_scale=0.45, scales=None, angles=None):
    g0 = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY) if bgr.ndim == 3 else bgr
    small = cv2.resize(g0, None, fx=coarse_scale, fy=coarse_scale, interpolation=cv2.INTER_AREA)
    if scales is None:
        scales = np.arange(0.55, 1.75, 0.10)
    if angles is None:
        angles = np.arange(-10, 10.1, 2.5)
    best = None
    for deg in angles:
        t = _rot(tpl, deg)
        for s in scales:
            r = _match(small, t, s * coarse_scale)
            if r and (best is None or r[0] > best[0]):
                # s is the template scale w.r.t. the ORIGINAL image (tpl was shrunk
                # by s*coarse to match the coerced image, and the image is 1/coarse)
                best = (r[0], r[1] / coarse_scale, r[2] / coarse_scale, s, deg, t)
    if best is None:
        return None
    # refine at native resolution: local scale/angle/translation search
    score, x, y, s0, deg0, _ = best
    fine = None
    for deg in np.arange(deg0 - 3, deg0 + 3.01, 1.0):
        t = _rot(tpl, deg)
        for s in np.arange(max(0.3, s0 - 0.10), s0 + 0.101, 0.02):
            r = _match(g0, t, s)
            if not r:
                continue
            # restrict to a neighbourhood of the coarse hit
            tt = cv2.resize(tpl, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
            pad = 0.25 * tt.shape[1]
            x0 = int(max(0, x - pad)); y0 = int(max(0, y - pad))
            sub = g0[y0:int(min(g0.shape[0], y + tt.shape[0] + pad)),
                     x0:int(min(g0.shape[1], x + tt.shape[1] + pad))]
            if sub.shape[0] <= tt.shape[0] or sub.shape[1] <= tt.shape[1]:
                continue
            rr = cv2.matchTemplate(sub, tt, cv2.TM_CCOEFF_NORMED)
            _, mx, _, loc = cv2.minMaxLoc(rr)
            if fine is None or mx > fine[0]:
                fine = (float(mx), x0 + loc[0], y0 + loc[1], s, deg, tt.shape[1], tt.shape[0])
    if fine is None:
        return dict(score=score, x=x, y=y, scale=s0, angle=deg0, w=best[5].shape[1], h=best[5].shape[0])
    return dict(score=fine[0], x=fine[1], y=fine[2], scale=fine[3], angle=fine[4], w=fine[5], h=fine[6])
