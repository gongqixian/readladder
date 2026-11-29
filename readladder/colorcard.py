# -*- coding: utf-8 -*-
"""Generic colorimetric-card reading driven by a user-supplied reference.

Two inputs, one logic:
  reference  = a colour chart / graded strip / previously saved palette
               (image, PDF page, or palette JSON)
  samples    = phone photos of the card to be read

The reference defines the ordinal scale (level 1..N). Each sample is
white-balanced, the reactive zone is located inside the card, and its median
colour is matched to the palette in CIEDE2000. Output is the nearest integer
level plus the colour distance and an abstain flag when the match is ambiguous.

This path is card-agnostic by construction: it never looks for a brand
wordmark. The Flu A+B model in core.py remains the validated path for that one
cassette; this module is the general reader.
"""
import os, json, math
import numpy as np
import cv2

from . import card as _card

# ---------------------------------------------------------------- colour ----
def _srgb_to_linear(c):
    c = np.asarray(c, dtype=np.float64) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def bgr_to_lab(bgr):
    """sRGB(BGR uint8/float) -> CIE Lab (D65). Accepts HxWx3 or Nx3."""
    a = np.asarray(bgr)
    rgb = a[..., ::-1].astype(np.float64) / 255.0 if a.dtype == np.uint8 else a[..., ::-1].astype(np.float64)
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    m = np.array([[0.4124564, 0.3575761, 0.1804375],
                  [0.2126729, 0.7151522, 0.0721750],
                  [0.0193339, 0.1191920, 0.9503041]])
    xyz = lin @ m.T
    xyz = xyz / np.array([0.95047, 1.00000, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16.0 / 116.0)
    L = 116.0 * f[..., 1] - 16.0
    a_ = 500.0 * (f[..., 0] - f[..., 1])
    b_ = 200.0 * (f[..., 1] - f[..., 2])
    return np.stack([L, a_, b_], axis=-1)


def lab_to_hex(lab):
    L, a, b = [float(v) for v in lab]
    fy = (L + 16.0) / 116.0
    fx = fy + a / 500.0
    fz = fy - b / 200.0
    def finv(t):
        return t ** 3 if t ** 3 > 0.008856 else (t - 16.0 / 116.0) / 7.787
    xyz = np.array([finv(fx), finv(fy), finv(fz)]) * np.array([0.95047, 1.0, 1.08883])
    m = np.array([[3.2404542, -1.5371385, -0.4985314],
                  [-0.9692660, 1.8760108, 0.0415560],
                  [0.0556434, -0.2040259, 1.0572252]])
    lin = np.clip(xyz @ m.T, 0.0, 1.0)
    rgb = np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * lin ** (1 / 2.4) - 0.055)
    rgb = np.clip(np.round(rgb * 255.0), 0, 255).astype(int)
    return "#%02X%02X%02X" % (rgb[0], rgb[1], rgb[2])


def delta_e00(lab1, lab2):
    """CIEDE2000 between two Lab triples or arrays of triples (broadcast)."""
    L1, a1, b1 = [np.asarray(v, dtype=np.float64) for v in np.moveaxis(np.atleast_2d(lab1), -1, 0)]
    L2, a2, b2 = [np.asarray(v, dtype=np.float64) for v in np.moveaxis(np.atleast_2d(lab2), -1, 0)]
    C1 = np.hypot(a1, b1); C2 = np.hypot(a2, b2)
    Cb = (C1 + C2) / 2.0
    G = 0.5 * (1 - np.sqrt(Cb ** 7 / (Cb ** 7 + 25.0 ** 7 + 1e-30)))
    a1p = (1 + G) * a1; a2p = (1 + G) * a2
    C1p = np.hypot(a1p, b1); C2p = np.hypot(a2p, b2)
    h1p = np.degrees(np.arctan2(b1, a1p)) % 360.0
    h2p = np.degrees(np.arctan2(b2, a2p)) % 360.0
    dLp = L2 - L1
    dCp = C2p - C1p
    dhp = h2p - h1p
    dhp = np.where(dhp > 180, dhp - 360, np.where(dhp < -180, dhp + 360, dhp))
    dhp = np.where(C1p * C2p == 0, 0.0, dhp)
    dHp = 2 * np.sqrt(C1p * C2p + 1e-30) * np.sin(np.radians(dhp / 2.0))
    Lbp = (L1 + L2) / 2.0
    Cbp = (C1p + C2p) / 2.0
    hsum = h1p + h2p
    hbp = np.where(np.abs(h1p - h2p) > 180,
                   np.where(hsum < 360, (hsum + 360) / 2.0, (hsum - 360) / 2.0), hsum / 2.0)
    hbp = np.where(C1p * C2p == 0, hsum, hbp)
    T = (1 - 0.17 * np.cos(np.radians(hbp - 30)) + 0.24 * np.cos(np.radians(2 * hbp))
         + 0.32 * np.cos(np.radians(3 * hbp + 6)) - 0.20 * np.cos(np.radians(4 * hbp - 63)))
    dtheta = 30 * np.exp(-((hbp - 275) / 25.0) ** 2)
    Rc = 2 * np.sqrt(Cbp ** 7 / (Cbp ** 7 + 25.0 ** 7 + 1e-30))
    Sl = 1 + (0.015 * (Lbp - 50) ** 2) / np.sqrt(20 + (Lbp - 50) ** 2)
    Sc = 1 + 0.045 * Cbp
    Sh = 1 + 0.015 * Cbp * T
    Rt = -np.sin(np.radians(2 * dtheta)) * Rc
    de = np.sqrt((dLp / Sl) ** 2 + (dCp / Sc) ** 2 + (dHp / Sh) ** 2
                 + Rt * (dCp / Sc) * (dHp / Sh))
    arr = np.asarray(de)
    return float(arr.reshape(-1)[0]) if arr.size == 1 else arr


# ------------------------------------------------------------ white point ----
def white_balance(bgr):
    """Scale each channel so the 97th percentile sits near 245.

    Cheap grey-world variant: makes a chart shot under warm light and a strip
    shot under cool light comparable, without needing an external colour card.
    """
    img = np.asarray(bgr).astype(np.float64)
    out = img.copy()
    for ch in range(3):
        v = img[..., ch]
        hi = float(np.percentile(v, 97)) or 1.0
        out[..., ch] = np.clip(v * (245.0 / hi), 0, 255)
    return out.astype(np.uint8)


# --------------------------------------------------------- palette search ----
def _downscale(img, target=900):
    h, w = img.shape[:2]
    s = target / float(max(h, w))
    if s < 1.0:
        return cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
    return img


def _border_bg(lab, px=6):
    h, w = lab.shape[:2]
    px = max(2, min(px, h // 8, w // 8))
    ring = np.concatenate([
        lab[:px].reshape(-1, 3), lab[-px:].reshape(-1, 3),
        lab[:, :px].reshape(-1, 3), lab[:, -px:].reshape(-1, 3)])
    return np.median(ring, axis=0)


def _reading_order(centers, heights):
    """Row-major order with a tolerance derived from the median patch height."""
    idx = np.argsort(centers[:, 1])
    tol = max(4.0, float(np.median(heights)) * 0.6)
    rows, cur = [], [idx[0]]
    for i in idx[1:]:
        if abs(centers[i, 1] - centers[cur[-1], 1]) <= tol:
            cur.append(i)
        else:
            rows.append(cur); cur = [i]
    rows.append(cur)
    out = []
    for r in rows:
        out += sorted(r, key=lambda i: centers[i, 0])
    return out


def extract_palette(bgr, order="reading", max_patches=24, min_delta=1.5):
    """Find colour patches in a reference image -> ordinals 1..N.

    order='reading' follows the printed layout (row-major); order='luma'
    sorts light -> dark, which suits single-column graded strips.
    Returns dict(n, order, mode, entries[{level,hex,lab,L,a,b}]).
    """
    img = _downscale(np.asarray(bgr))
    img = white_balance(img)
    lab = bgr_to_lab(img)
    H, W = lab.shape[:2]
    bg = _border_bg(lab)
    de_bg = delta_e00(lab.reshape(-1, 3), bg).reshape(H, W)
    mask = (de_bg > 10.0).astype(np.uint8) * 255
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN,
                            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE,
                            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    # Primary detector: closed quadrilateral patches found on edges. This keeps
    # pale patches that a background colour-difference test would discard.
    pats = []
    gray = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (3, 3), 0)
    # low thresholds on purpose: the first level of a graded chart is nearly
    # the same value as the paper, a 40/120 Canny loses it entirely
    edges = cv2.Canny(gray, 12, 40)
    edges = cv2.dilate(edges, np.ones((3, 3), np.uint8), iterations=1)
    cnts, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    for c in cnts:
        area = cv2.contourArea(c)
        if area < 0.0003 * H * W or area > 0.12 * H * W:
            continue
        peri = cv2.arcLength(c, True)
        ap = cv2.approxPolyDP(c, 0.03 * peri, True)
        if not (4 <= len(ap) <= 8) or not cv2.isContourConvex(ap):
            continue
        x, y, w, h = cv2.boundingRect(ap)
        if min(w, h) < 8:
            continue
        if area / float(max(1, w * h)) < 0.70:
            continue
        m = np.zeros((H, W), np.uint8)
        cv2.drawContours(m, [ap], -1, 255, -1)
        m = cv2.erode(m, np.ones((5, 5), np.uint8))
        if int(m.sum()) == 0:
            continue
        med = np.median(lab[m > 0], axis=0)
        pats.append(dict(cx=float(x + w / 2.0), cy=float(y + h / 2.0), h=float(h),
                         area=float(area), lab=med))

    if len(pats) < 3:
        pats = []

    n, lab_img, stats, cents = cv2.connectedComponentsWithStats(mask, connectivity=8)
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if area < 0.0003 * H * W or area > 0.12 * H * W:
            continue
        if min(w, h) < 6:
            continue
        ar = max(w, h) / float(max(1, min(w, h)))
        if ar > 3.2:
            continue
        if area / float(max(1, w * h)) < 0.45:
            continue
        pix = lab[lab_img == i]
        med = np.median(pix, axis=0)
        pats.append(dict(cx=float(cents[i][0]), cy=float(cents[i][1]), h=float(h),
                         area=float(area), lab=med))
    # de-duplicate patches that describe the same swatch twice (edges give inner
    # and outer contour of the same printed square)
    uniq = []
    for p in sorted(pats, key=lambda q: -q["area"]):
        if all(delta_e00(p["lab"], q["lab"]) > 2.0 or
               abs(p["cx"] - q["cx"]) > 6 or abs(p["cy"] - q["cy"]) > 6 for q in uniq):
            uniq.append(p)
    pats = uniq

    mode = "patches"
    if len(pats) < 3:
        # fallback: cluster the non-background pixels
        mode = "clusters"
        pix = lab[mask > 0]
        if len(pix) < 200:
            return dict(n=0, order=order, mode=mode, entries=[], error="no_colour_regions")
        k = int(min(8, max(3, len(pix) // 400)))
        from numpy.random import default_rng
        rng = default_rng(7)
        centers = pix[rng.choice(len(pix), k, replace=False)]
        for _ in range(40):
            d = np.linalg.norm(pix[:, None, :] - centers[None, :, :], axis=2)
            a = d.argmin(1)
            for j in range(k):
                if np.any(a == j):
                    centers[j] = pix[a == j].mean(0)
        pats = [dict(cx=0.0, cy=0.0, h=1.0, area=1.0, lab=c) for c in centers]

    if len(pats) > max_patches:
        pats.sort(key=lambda p: -p["area"])
        pats = pats[:max_patches]

    if order == "luma" or mode == "clusters":
        order_idx = sorted(range(len(pats)), key=lambda i: -pats[i]["lab"][0])
    else:
        centers = np.array([[p["cx"], p["cy"]] for p in pats])
        heights = [p["h"] for p in pats]
        order_idx = _reading_order(centers, heights)

    entries, seen = [], []
    for i in order_idx:
        lv = pats[i]["lab"]
        if any(delta_e00(lv, s) < min_delta for s in seen):
            continue
        seen.append(lv)
        entries.append(dict(level=len(entries) + 1, hex=lab_to_hex(lv),
                            lab=[round(float(v), 2) for v in lv],
                            L=round(float(lv[0]), 2), a=round(float(lv[1]), 2),
                            b=round(float(lv[2]), 2)))
    if len(entries) < 2:
        return dict(n=len(entries), order=order, mode=mode, entries=[],
                    error="too_few_swatches",
                    hint="a reference needs at least 2 distinct colour levels; "
                         "crop to the chart itself, or use order=luma on a graded strip")
    return dict(n=len(entries), order=order, mode=mode, entries=entries)


# ------------------------------------------------------------ pdf vector ----
def _rgb01_to_lab(rgb):
    """A 0..1 RGB triple from a PDF fill -> Lab."""
    r, g, b = [float(v) for v in np.asarray(rgb).reshape(-1)[:3]]
    if max(r, g, b) > 1.5:
        r, g, b = r / 255.0, g / 255.0, b / 255.0
    bgr = np.clip(np.round(np.array([b, g, r], dtype=np.float64) * 255.0), 0, 255).astype(np.uint8)
    return bgr_to_lab(bgr.reshape(1, 1, 3))[0, 0]


def extract_pdf_palette(path_or_bytes, page=0, order="luma", max_levels=24):
    """Read a vector colour chart straight out of a PDF.

    Many IVD colour-card datasheets are vector PDFs: the graded bars are filled
    rectangles, not a raster photo. Reading the fills avoids rendering,
    compression and the colour drift of a screenshot. The repeated geometry of
    the bars (same width/height on every copy of the card) is used to separate
    them from logos, frames and the header rule.
    """
    try:
        import fitz
    except Exception as exc:
        return dict(n=0, order=order, mode="vector", entries=[],
                    error="pdf_backend_missing", hint=str(exc))
    if isinstance(path_or_bytes, (bytes, bytearray)):
        doc = fitz.open(stream=bytes(path_or_bytes), filetype="pdf")
    else:
        doc = fitz.open(path_or_bytes)
    pg = doc.load_page(int(page))
    groups = {}
    for d in pg.get_drawings():
        fill = d.get("fill")
        rect = d.get("rect")
        if fill is None or rect is None:
            continue
        w, h = float(rect.width), float(rect.height)
        if w <= 0 or h <= 0:
            continue
        ar = max(w, h) / max(1e-6, min(w, h))
        # a bar is thin but not a hairline; a header rule is far longer
        if ar < 4.0 or ar > 40.0:
            continue
        if max(w, h) > 0.45 * max(pg.rect.width, pg.rect.height):
            continue
        key = (round(w, 1), round(h, 1))
        groups.setdefault(key, []).append((rect, fill))
    if not groups:
        return dict(n=0, order=order, mode="vector", entries=[],
                    error="no_vector_bars")
    # the bar geometry repeats once per level per card; the header rule does not
    bars = max(groups.values(), key=len)
    if len(bars) < 4:
        return dict(n=0, order=order, mode="vector", entries=[],
                    error="too_few_vector_bars")
    uniq = []
    seen = set()
    for rect, fill in bars:
        key = tuple(round(float(v), 6) for v in np.asarray(fill).reshape(-1)[:3])
        if key in seen:
            continue
        seen.add(key)
        uniq.append((rect, fill, _rgb01_to_lab(fill)))
    if len(uniq) < 2:
        return dict(n=0, order=order, mode="vector", entries=[],
                    error="too_few_distinct_fills")
    if len(uniq) > max_levels:
        uniq.sort(key=lambda u: -u[0].width * u[0].height)
        uniq = uniq[:max_levels]
    if order == "reading":
        uniq.sort(key=lambda u: (round(u[0].y0, 1), round(u[0].x0, 1)))
    else:
        # level 1 is the lightest, which is the convention for graded charts
        uniq.sort(key=lambda u: -u[2][0])
    entries = []
    for rect, fill, lab in uniq:
        entries.append(dict(level=len(entries) + 1, hex=lab_to_hex(lab),
                            lab=[round(float(v), 2) for v in lab],
                            L=round(float(lab[0]), 2), a=round(float(lab[1]), 2),
                            b=round(float(lab[2]), 2),
                            rect=[round(float(v), 2) for v in
                                  (rect.x0, rect.y0, rect.x1, rect.y1)]))
    return dict(n=len(entries), order=order, mode="vector",
                source_kind="pdf", entries=entries)


# ------------------------------------------------------------ line charts ----
def _find_header_crop(bgr):
    """Crop one card from a repeated sheet by its orange/red header rule.

    BiotesT-style latex colour cards print one long warm rule across each card.
    Finding two such rules in the same column gives exactly the vertical band
    that contains the ten graded lines. Returns None when the sheet has no such
    rule, in which case the caller uses the whole image.
    """
    img = white_balance(bgr)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    H, W = img.shape[:2]
    m = ((hsv[..., 0] <= 25) & (hsv[..., 1] >= 55) & (hsv[..., 2] >= 110)).astype(np.uint8) * 255
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((1, 40), np.uint8))
    n, lbl, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    cands = []
    for i in range(1, n):
        x, y, w, h, area = [int(v) for v in stats[i]]
        if w >= 0.15 * W and h <= max(14, int(0.02 * H)):
            cands.append((x, y, w, h))
    if not cands:
        return None
    # group by the left edge (cards in one column share it), then take the
    # first pair of rules in that column
    groups = {}
    for x, y, w, h in cands:
        groups.setdefault(round(x / 40.0), []).append((x, y, w, h))
    best = max(groups.values(), key=len)
    best.sort(key=lambda c: c[1])
    x, y, w, h = best[0]
    y0 = y + h + 4
    y1 = None
    for x2, y2, w2, h2 in best[1:]:
        if abs(x2 - x) <= 40 and y2 > y + h + 20:
            y1 = y2 - 8
            break
    if y1 is None:
        y1 = min(H, y + int(0.62 * w))
    x0 = max(0, x)
    x1 = min(W, x + w)
    y0 = max(0, y0)
    y1 = min(H, y1)
    if x1 - x0 < 80 or y1 - y0 < 50:
        return None
    return img[y0:y1, x0:x1].copy(), [x0, y0, x1, y1]


def _line_components(mask, orient, H, W):
    n, lbl, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
    out = []
    for i in range(1, n):
        x, y, w, h, area = [int(v) for v in stats[i]]
        if orient == "v":
            if h < 0.16 * H or w > max(6, int(0.015 * W)) or h / max(1, w) < 4:
                continue
            out.append(dict(pos=x + w / 2.0, span=(y, y + h), area=area))
        else:
            if w < 0.16 * W or h > max(6, int(0.015 * H)) or w / max(1, h) < 4:
                continue
            out.append(dict(pos=y + h / 2.0, span=(x, x + w), area=area))
    if not out:
        return []
    # printed lines share one start edge; labels and logos sit on other rows.
    # keep the largest same-edge cluster before estimating spacing.
    tol = max(4.0, 0.04 * (H if orient == "v" else W))
    buckets = {}
    for c in out:
        buckets.setdefault(round(c["span"][0] / tol), []).append(c)
    out = max(buckets.values(), key=len)
    out.sort(key=lambda c: c["pos"])
    merged = []
    for c in out:
        if merged and c["pos"] - merged[-1]["pos"] <= 3:
            if c["area"] > merged[-1]["area"]:
                merged[-1] = c
        else:
            merged.append(c)
    return merged


def extract_line_levels(bgr, order="reading", max_levels=24):
    """Read a graded line card (one printed line per level) from a photo/scan.

    The card is first cropped to one panel when a warm header rule is present.
    Inside the panel, vertical (or horizontal) line components are found with a
    low chroma threshold; the fundamental spacing is estimated from the strong
    lines and the faint first levels are filled in by extrapolation. This is how
    a reference where L1-L5 are almost paper-white can still yield ten levels.
    """
    crop, box = _find_header_crop(bgr)
    img = white_balance(crop)
    lab = bgr_to_lab(img)
    C = np.hypot(lab[..., 1], lab[..., 2])
    H, W = C.shape[:2]
    if H < 40 or W < 40:
        return dict(n=0, order=order, mode="lines", entries=[], error="crop_too_small")
    m = (C > 0.8).astype(np.uint8) * 255
    mv = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((25, 1), np.uint8))
    mh = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((1, 25), np.uint8))
    v = _line_components(mv, "v", H, W)
    h = _line_components(mh, "h", H, W)
    if len(v) >= 3 and len(h) >= 3:
        # lines are fewer than the strokes of the printed labels; choose the
        # sparse direction rather than the busiest one
        orient = "v" if len(v) <= len(h) else "h"
    elif len(v) >= 3:
        orient = "v"
    else:
        orient = "h"
    comps = v if orient == "v" else h
    if len(comps) < 3:
        return dict(n=0, order=order, mode="lines", entries=[],
                    crop_box=box, orientation=orient, error="too_few_lines")
    positions = np.array([c["pos"] for c in comps], dtype=np.float64)
    diffs = np.diff(positions)
    diffs = diffs[diffs > max(4.0, 0.01 * (H if orient == "h" else W))]
    if len(diffs) == 0:
        return dict(n=0, order=order, mode="lines", entries=[],
                    crop_box=box, orientation=orient, error="no_line_spacing")
    base = float(np.percentile(diffs, 25))
    close = diffs[diffs <= base * 1.6]
    step = float(np.median(close)) if len(close) else float(np.median(diffs))
    if step < 4:
        return dict(n=0, order=order, mode="lines", entries=[],
                    crop_box=box, orientation=orient, error="bad_line_spacing")
    size = W if orient == "v" else H
    lo, hi = 0.04 * size, 0.96 * size
    start, end = float(positions.min()), float(positions.max())
    while start - step >= lo:
        start -= step
    while end + step <= hi:
        end += step
    grid = np.arange(start, end + step * 0.45, step)
    if len(grid) > max_levels:
        grid = grid[:max_levels]
    if len(grid) < 5:
        return dict(n=0, order=order, mode="lines", entries=[],
                    crop_box=box, orientation=orient, error="too_few_levels")
    # sample along the union of the detected line spans, with a narrow strip
    span0 = int(min(c["span"][0] for c in comps))
    span1 = int(max(c["span"][1] for c in comps))
    entries = []
    for p in grid:
        p = int(round(float(p)))
        if orient == "v":
            x0, x1 = max(0, p - 2), min(W, p + 3)
            y0, y1 = max(0, span0), min(H, span1)
            pix = lab[y0:y1, x0:x1].reshape(-1, 3)
        else:
            y0, y1 = max(0, p - 2), min(H, p + 3)
            x0, x1 = max(0, span0), min(W, span1)
            pix = lab[y0:y1, x0:x1].reshape(-1, 3)
        if len(pix) == 0:
            continue
        c = np.hypot(pix[:, 1], pix[:, 2])
        if float(c.max()) > 0.35:
            pix = pix[c >= np.percentile(c, 70)]
        med = np.median(pix, axis=0)
        entries.append(dict(pos=p, lab=med))
    if len(entries) < 5:
        return dict(n=0, order=order, mode="lines", entries=[],
                    crop_box=box, orientation=orient, error="sample_failed")
    if order == "reading":
        entries.sort(key=lambda e: e["pos"])
    else:
        entries.sort(key=lambda e: -e["lab"][0])
    out = []
    for e in entries:
        lv = e["lab"]
        out.append(dict(level=len(out) + 1, hex=lab_to_hex(lv),
                        lab=[round(float(v), 2) for v in lv],
                        L=round(float(lv[0]), 2), a=round(float(lv[1]), 2),
                        b=round(float(lv[2]), 2), pos=int(e["pos"])))
    return dict(n=len(out), order=order, mode="lines", source_kind="image",
                crop_box=box, orientation=orient, step=round(step, 2), entries=out)


def extract_reference(bgr, order="reading"):
    """Image reference -> best of patch detector and line-card reader."""
    pal = extract_palette(bgr, order=order)
    try:
        line = extract_line_levels(bgr, order=order)
    except Exception:
        line = None
    if line and line.get("entries") and (
            not pal.get("entries") or len(line["entries"]) > len(pal["entries"]) + 1):
        return line
    pal["source_kind"] = "image"
    return pal


# --------------------------------------------------------------- reference ----
def render_pdf_page(path_or_bytes, page=0, zoom=2.0):
    try:
        import fitz  # PyMuPDF, shipped in output/pylibs
    except Exception as exc:
        raise RuntimeError("PDF reference needs PyMuPDF (fitz): %s" % exc)
    if isinstance(path_or_bytes, (bytes, bytearray)):
        doc = fitz.open(stream=bytes(path_or_bytes), filetype="pdf")
    else:
        doc = fitz.open(path_or_bytes)
    pg = doc.load_page(int(page))
    pix = pg.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
    arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
    if pix.n == 4:
        arr = arr[..., :3]
    return cv2.cvtColor(arr[:, :, :3], cv2.COLOR_RGB2BGR)


def load_reference(path, order="reading", page=0):
    """Image / PDF / palette JSON -> palette dict with provenance."""
    ext = os.path.splitext(str(path))[1].lower()
    if ext == ".json":
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if "entries" not in data:
            raise ValueError("json has no 'entries'")
        data.setdefault("source", os.path.basename(path))
        return normalize_palette(data)
    if ext == ".pdf":
        with open(path, "rb") as fh:
            raw = fh.read()
        pal = extract_pdf_palette(raw, page=page, order=order)
        if not pal.get("entries"):
            bgr = render_pdf_page(raw, page=page)
            pal = extract_palette(bgr, order=order)
            pal["source_kind"] = "pdf"
    else:
        bgr = _card.imread_u(path)
        if bgr is None:
            raise ValueError("cannot decode reference image: %s" % path)
        pal = extract_reference(bgr, order=order)
    pal["source"] = os.path.basename(path)
    pal["page"] = int(page) if ext == ".pdf" else None
    return pal


def _hex_to_lab(h):
    s = str(h or "").strip().lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    if len(s) < 6:
        return None
    try:
        r, g, b = int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)
    except ValueError:
        return None
    bgr = np.array([b, g, r], dtype=np.uint8)
    return bgr_to_lab(bgr.reshape(1, 1, 3))[0, 0]


def normalize_palette(pal):
    """Ensure every entry has level, hex and Lab, for JSON references too."""
    if not pal or not pal.get("entries"):
        return pal
    out = dict(pal)
    entries = []
    for i, e in enumerate(pal["entries"]):
        e = dict(e)
        e.setdefault("level", i + 1)
        lab = e.get("lab")
        if not lab or len(lab) < 3:
            lab = _hex_to_lab(e.get("hex"))
            if lab is None:
                continue
            e["lab"] = [round(float(v), 2) for v in lab]
        if not e.get("hex"):
            e["hex"] = lab_to_hex(e["lab"])
        e.setdefault("L", round(float(e["lab"][0]), 2))
        e.setdefault("a", round(float(e["lab"][1]), 2))
        e.setdefault("b", round(float(e["lab"][2]), 2))
        entries.append(e)
    out["entries"] = entries
    out["n"] = len(entries)
    return out


def palette_to_json(pal, path):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(pal, fh, ensure_ascii=False, indent=2)


# ------------------------------------------------------------- sample read ----
def _warp_quad(bgr, quad, out_h=600):
    q = np.asarray(quad, dtype=np.float32).reshape(4, 2)
    w = float(np.linalg.norm(q[0] - q[1])); h = float(np.linalg.norm(q[1] - q[2]))
    if w < 2 or h < 2:
        return None
    out_w = int(round(out_h * (min(w, h) / max(w, h))))
    out_w = max(24, min(400, out_w))
    dst = np.array([[0, 0], [out_w - 1, 0], [out_w - 1, out_h - 1], [0, out_h - 1]], dtype=np.float32)
    M = cv2.getPerspectiveTransform(q, dst)
    return cv2.warpPerspective(bgr, M, (out_w, out_h), flags=cv2.INTER_AREA)


def find_reactive_zone(bgr, pct=97.0):
    """Locate the most colour-different region of the card.

    Works for a lateral-flow band (dark, coloured line on a pale pad) and for a
    dipped colorimetric pad (coloured area). No card-specific assumption.
    """
    img = white_balance(bgr)
    lab = bgr_to_lab(img)
    med = np.median(lab.reshape(-1, 3), axis=0)
    de = delta_e00(lab.reshape(-1, 3), med).reshape(lab.shape[:2])
    thr = float(np.percentile(de, pct))
    mask = de >= max(thr, 4.0)
    if int(mask.sum()) < 30:
        return None, img
    ys, xs = np.where(mask)
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    pix = lab[mask]
    sample = np.median(pix, axis=0)
    return dict(lab=sample, bbox=[x0, y0, x1, y1], coverage=float(mask.mean())), img


def read_card(bgr, palette, use_detector=True):
    """One sample photo + palette -> integer level, distances, abstain."""
    if not palette or not palette.get("entries"):
        return dict(ok=False, reason="empty_palette")
    palette = normalize_palette(palette)
    entries = palette["entries"]
    if len(entries) < 2:
        return dict(ok=False, reason="too_few_palette_entries")
    roi_note = "full_frame"
    work = np.asarray(bgr)
    quad = None
    if use_detector:
        det = _card.detect_card(work)
        if det.get("found"):
            warped = _warp_quad(work, det["quad"])
            if warped is not None:
                hh, ww = warped.shape[:2]
                work = warped[int(0.06 * hh):int(0.94 * hh), int(0.10 * ww):int(0.90 * ww)]
                roi_note = "card"
                quad = [round(float(v), 1) for xy in det["quad"] for v in xy]
    zone, wb = find_reactive_zone(work)
    if zone is None:
        return dict(ok=False, reason="no_reactive_zone", roi=roi_note)
    sample = zone["lab"]
    dists = [delta_e00(sample, e["lab"]) for e in entries]
    order = np.argsort(dists)
    best, second = int(order[0]), int(order[1]) if len(order) > 1 else int(order[0])
    d_best, d_next = float(dists[best]), float(dists[second])
    margin = d_next - d_best
    abstain = bool(d_best > 12.0 or margin < 2.0)
    h, w = work.shape[:2]
    x0, y0, x1, y1 = zone["bbox"]
    return dict(
        ok=True,
        level=int(entries[best]["level"]),
        hex=entries[best]["hex"],
        sample_hex=lab_to_hex(sample),
        delta_e=round(d_best, 2),
        runner_up_level=int(entries[second]["level"]),
        runner_up_delta_e=round(d_next, 2),
        margin=round(margin, 2),
        abstain=abstain,
        roi=roi_note,
        roi_bbox=[x0, y0, x1, y1],
        roi_size=[int(w), int(h)],
        palette_n=int(palette["n"]),
        note=("ambiguous: route to a human reader" if abstain else "match"),
    )


def read_card_file(path, palette, use_detector=True):
    bgr = _card.imread_u(path)
    if bgr is None:
        return dict(ok=False, reason="cannot_decode", source=str(path))
    out = read_card(bgr, palette, use_detector=use_detector)
    out["source"] = str(path)
    return out
