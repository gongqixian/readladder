# -*- coding: utf-8 -*-
"""Core inference: one phone photo in, A/B positivity + scores + quality out.

The readout is frozen (models/readout_L4.npz, 80-dim band-profile features, L2 logistic
regression). Input conditioning follows the L0-L4 ladder documented in the report; the
score returned is the L4 score, and every intermediate rung is kept so a caller can see
where the signal came from.
"""
import os, io, time, json, base64, hashlib
import numpy as np
import cv2

from . import card, text_anchor, wm_frame, ladder

__version__ = "0.2.0"

PKG = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(PKG, "models", "readout_L4.npz")
GRADE_MAP = os.path.join(PKG, "models", "grade_map.json")
TPL_WM = os.path.join(PKG, "assets", "wm_template.png")
TPL_REF = os.path.join(PKG, "assets", "canonical_median.png")

RUNGS = ("L0", "L1", "L2", "L3", "L4")
ABSTAIN_MARGIN = 0.35          # |score| below this -> ask a human
MARK_MIN = 0.55                # wordmark match score below this -> geometry unreliable
ECC_MIN = 0.20                 # ECC correlation below this -> registration did not converge

# A single primary retake instruction is more useful than a list of flags: the
# product should tell the operator what to change, not only that something is off.
ADVICE = {
    "card_not_found": {
        "code": "retake_card_not_found",
        "zh": "没有找到卡片字标：靠近卡片、让整张卡在画面内、对焦后重拍",
        "en": "Card wordmark not found: move closer, keep the whole cassette in frame, and refocus.",
    },
    "wordmark_weak": {
        "code": "retake_closer",
        "zh": "卡片太小或字标太弱：靠近一点重拍，让卡片占画面更大",
        "en": "Cassette is too small or the wordmark is weak: move closer so the card fills more of the frame.",
    },
    "blurry": {
        "code": "retake_sharper",
        "zh": "画面偏软：端稳手机、点按对焦后重拍",
        "en": "Frame is soft: steady the phone, tap to focus, and shoot again.",
    },
    "glare": {
        "code": "retake_glare",
        "zh": "观测窗有反光：稍微改变角度或避开直射光后重拍",
        "en": "Specular glare in the window: change the angle or move out of direct light and reshoot.",
    },
    "alignment_weak": {
        "code": "retake_alignment",
        "zh": "卡面与规范帧对不齐：把卡片放平、正对镜头重拍",
        "en": "Card did not align to the canonical frame: lay it flat and shoot straight on.",
    },
    "ok": {
        "code": "ok",
        "zh": "输入质量可接受，读数可直接使用",
        "en": "Input quality is acceptable; the reading can be used.",
    },
}
ADVICE_ORDER = ("wordmark_weak", "blurry", "glare", "alignment_weak")


def _advice(flags):
    for key in ADVICE_ORDER:
        if key in flags:
            return dict(ADVICE[key])
    return dict(ADVICE["ok"])


def _attribution(scores):
    """Describe what input conditioning did to each channel.

    The score is a positivity logit. A sign change along L0->L4 is the visible
    evidence that the same frozen model changed its call because the input was
    repaired. ``effect`` is recovered / lost / unstable / stable.
    """
    out = {}
    for g in ("A", "B"):
        seq = [float(scores[r][g]) for r in RUNGS]
        flips = []
        for i in range(1, len(seq)):
            if (seq[i] > 0) != (seq[i - 1] > 0):
                flips.append(RUNGS[i])
        if seq[0] <= 0 < seq[-1]:
            effect = "recovered"
        elif seq[0] > 0 >= seq[-1]:
            effect = "lost"
        elif flips:
            effect = "unstable"
        else:
            effect = "stable"
        out[g] = {
            "l0_score": round(seq[0], 3),
            "l4_score": round(seq[-1], 3),
            "l0_positive": bool(seq[0] > 0),
            "l4_positive": bool(seq[-1] > 0),
            "effect": effect,
            "first_flip": flips[0] if flips else None,
            "flip_rungs": flips,
            "margin_gain": round(seq[-1] - seq[0], 3),
        }
    return out


def ink_map(bgr):
    """Green-channel optical density: both crimson and violet lines absorb green."""
    g = (bgr[:, :, 1] if bgr.ndim == 3 else bgr).astype(np.float32)
    paper = np.percentile(g, 90)
    return np.clip((paper - g) / max(paper, 1.0), 0, 2.0)


def feats(bgr, box, ybin=64, xbin=16):
    """Band-profile feature: OD resampled to 64 rows x 16 cols, then z-scored per axis."""
    ink = ink_map(bgr)
    if box is not None:
        x0, y0, x1, y1 = [int(v) for v in box]
        ink = ink[y0:y1, x0:x1]
    if ink.shape[0] < 8 or ink.shape[1] < 8:
        return np.zeros(ybin + xbin, np.float32)
    p = cv2.resize(ink, (xbin, ybin), interpolation=cv2.INTER_AREA)
    col = p.mean(1)
    row = p.mean(0)
    col = (col - col.mean()) / (col.std() + 1e-4)
    row = (row - row.mean()) / (row.std() + 1e-4)
    return np.concatenate([col, row]).astype(np.float32)


def ecc_affine(gray, tmpl):
    """Masked affine registration to the median canonical frame (handwriting + clock masked)."""
    warp = np.eye(2, 3, dtype=np.float32)
    crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 80, 1e-5)
    mask = np.ones_like(gray)
    mask[:215, :] = 0
    mask[700:, :] = 0
    try:
        cc, warp = cv2.findTransformECC(tmpl, gray, warp, cv2.MOTION_AFFINE, crit, mask, 5)
    except cv2.error:
        cc = 0.0
    h, w = gray.shape
    out = cv2.warpAffine(gray, warp, (w, h), flags=cv2.INTER_LINEAR + cv2.WARP_INVERSE_MAP,
                         borderMode=cv2.BORDER_REPLICATE)
    return out, float(cc)


def _decode(image):
    """Accept a path, bytes, numpy BGR array, or data URL base64 string."""
    if isinstance(image, np.ndarray):
        return image
    if isinstance(image, str) and image.startswith("data:"):
        image = base64.b64decode(image.split(",", 1)[1])
    if isinstance(image, bytes):
        buf = np.frombuffer(image, np.uint8)
        img = cv2.imdecode(buf, cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError("cannot decode image bytes")
        return img
    if isinstance(image, str):
        img = card.imread_u(image)
        if img is None:
            raise FileNotFoundError(image)
        return img
    raise TypeError("unsupported image input: %r" % type(image))


def _jpeg_dataurl(img, max_side=260, quality=72):
    h, w = img.shape[:2]
    s = min(1.0, max_side / float(max(h, w)))
    if s < 1.0:
        img = cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
    if img.ndim == 2:
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    ok, buf = cv2.imencode(".jpg", img, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
    return "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode()


class Readout(object):
    """Frozen readout + input ladder. One instance is reusable across calls."""

    def __init__(self, model_path=None, wm_path=None, ref_path=None):
        self.model_path = model_path or MODEL
        with open(self.model_path, "rb") as fh:
            self.model_sha256 = hashlib.sha256(fh.read()).hexdigest()
        d = np.load(self.model_path)
        self.w = {g: (d[g + "_w"].astype(np.float32), float(d[g + "_b"][0])) for g in ("A", "B")}
        self.mu = {g: d[g + "_mu"].astype(np.float32) for g in ("A", "B")}
        self.sd = {g: d[g + "_sd"].astype(np.float32) for g in ("A", "B")}
        self.tpl_wm = cv2.cvtColor(card.imread_u(wm_path or TPL_WM), cv2.COLOR_BGR2GRAY)
        self.tpl_ref = cv2.cvtColor(card.imread_u(ref_path or TPL_REF), cv2.COLOR_BGR2GRAY)
        with open(GRADE_MAP, encoding="utf-8") as fh:
            self.grade_map = json.load(fh)
        self.calls = 0

    def grade_of(self, score, grade_key):
        """Nearest whole grade on the printed 1-10 scale (empirical bin-median table).

        The score itself is a positivity logit, not a measurement of line density, so this
        integer is the closest printable grade, not a recovered ordinal. Hit rates ship with
        the table (8 bins: exact 0.75 / within-one 0.83 for A, 0.67 / 0.78 for B on n=60).
        """
        m = self.grade_map[grade_key]
        idx = int(np.searchsorted(m["cuts"], score))
        return int(m["grades"][min(max(idx, 0), len(m["grades"]) - 1)])

    def grade_stats(self, grade_key):
        m = self.grade_map[grade_key]
        return {"exact": m["exact"], "pm1": m["pm1"], "mae": m["mae"], "scale": self.grade_map["scale"]}

    # ---- geometry ladder -------------------------------------------------
    @staticmethod
    def crop_box(res, shape):
        h, w = shape[:2]
        cx, cy = res["x"] + res["w"] / 2.0, res["y"] + res["h"] / 2.0
        half = max(res["w"], res["h"]) * 2.2
        return (max(0, int(cx - half)), max(0, int(cy - half * 1.6)),
                min(w, int(cx + half)), min(h, int(cy + half * 2.6)))

    def rungs(self, bgr, res):
        g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        out = {"L0": (g, None)}
        out["L1"] = (g, self.crop_box(res, g.shape))

        canon = wm_frame.warp_canon(bgr, res, size=(wm_frame.CANON_W, wm_frame.CANON_H))
        cg = cv2.cvtColor(canon, cv2.COLOR_BGR2GRAY)
        ch, cw = cg.shape
        fx0, fy0, fx1, fy1 = ladder.PATCH
        boxc = (fx0 * cw, fy0 * ch, fx1 * cw, fy1 * ch)
        out["L2"] = (cg, boxc)

        pol, cc = ecc_affine(cg, self.tpl_ref)
        out["L3"] = (pol, boxc)
        out["L4"] = (ladder.rung_L4(pol), boxc)
        return out, cc, canon

    # ---- scoring ---------------------------------------------------------
    def score(self, feature, grade):
        w, b = self.w[grade]
        z = (feature - self.mu[grade]) / self.sd[grade]
        return float(z @ w + b)

    def assess(self, canon_gray, gray_l4, boxc, res, cc):
        """Cheap quality proxies, all from already-computed intermediates.

        Thresholds calibrated on the 30-case development set: canonical-frame Laplacian
        variance has p05 = 15 (S001, visibly soft), so <12 flags only genuinely soft cards;
        clipped-pixel fraction of the band window tops out at 0.049 in that set, so >0.10
        flags only heavy specular clipping.
        """
        x0, y0, x1, y1 = [int(v) for v in boxc]
        patch = gray_l4[y0:y1, x0:x1]
        sharp = cv2.Laplacian(canon_gray, cv2.CV_64F).var() if canon_gray.size else 0.0
        glare = float((patch >= 250).mean()) if patch.size else 0.0
        flags = []
        if res["score"] < MARK_MIN:
            flags.append("wordmark_weak")
        if cc < ECC_MIN:
            flags.append("alignment_weak")
        if sharp < 12:
            flags.append("blurry")
        if glare > 0.10:
            flags.append("glare")
        return {"mark_score": round(float(res["score"]), 3), "ecc": round(float(cc), 3),
                "sharpness": round(float(sharp), 1), "glare_frac": round(glare, 4),
                "flags": flags}

    def provenance(self):
        """Stable identifiers so a reading can be reproduced and audited."""
        return {
            "model": os.path.basename(self.model_path),
            "model_sha256": self.model_sha256,
            "version": __version__,
            "thresholds": {"abstain_margin": ABSTAIN_MARGIN,
                             "mark_min": MARK_MIN, "ecc_min": ECC_MIN},
            "rungs": list(RUNGS),
        }

    # ---- public ----------------------------------------------------------
    def read(self, image, include_crops=True, max_crop_side=260):
        t0 = time.time()
        self.calls += 1
        bgr = _decode(image)
        res = text_anchor.find_wordmark(bgr, self.tpl_wm)
        if res is None:
            return {"ok": False, "version": __version__, "ms": int((time.time() - t0) * 1000),
                    "reason": "card_not_found",
                    "message": "No Flu A+B wordmark found. Shoot the cassette closer, keep it in frame and in focus.",
                    "crops": {"L0": _jpeg_dataurl(bgr, max_crop_side)} if include_crops else {},
                    "quality": {"flags": ["card_not_found"], "advice": _advice(["card_not_found"])},
                    "provenance": self.provenance()}

        rungs, cc, canon = self.rungs(bgr, res)
        gray4, boxc = rungs["L4"]
        verdict, probs = {}, {}
        for g in ("A", "B"):
            s = self.score(feats(gray4, boxc), g)
            p = 1.0 / (1.0 + np.exp(-max(-30.0, min(30.0, s))))
            grade = self.grade_of(s, g)
            verdict[g] = {"grade": grade, "grade_range": [max(1, grade - 1), min(10, grade + 1)],
                          "grade_accuracy": self.grade_stats(g),
                          "score": round(s, 3), "probability": round(float(p), 3),
                          "positive": bool(s > 0), "abstain": bool(abs(s) < ABSTAIN_MARGIN)}
            probs[g] = s
        quality = self.assess(cv2.cvtColor(canon, cv2.COLOR_BGR2GRAY), gray4, boxc, res, cc)
        quality["advice"] = _advice(quality["flags"])
        summary = "%s %d 级 · %s %d 级" % (
            "甲流阳性" if verdict["A"]["positive"] else "甲流阴性", verdict["A"]["grade"],
            "乙流阳性" if verdict["B"]["positive"] else "乙流阴性", verdict["B"]["grade"])
        notes = []
        if quality["flags"]:
            notes.append("quality flags: " + ", ".join(quality["flags"]))
        if verdict["A"]["abstain"] or verdict["B"]["abstain"]:
            notes.append("|score| < %.2f on at least one channel: route to a human reader" % ABSTAIN_MARGIN)
        if cc < ECC_MIN:
            notes.append("registration did not converge; geometry arm of the ladder is unreliable")
        crops = {}
        if include_crops:
            for name in RUNGS:
                img, box = rungs[name]
                if box is not None:
                    x0, y0, x1, y1 = [int(v) for v in box]
                    img = img[max(0, y0):y1, max(0, x0):x1]
                crops[name] = _jpeg_dataurl(img, max_crop_side)
        scores_by_rung = {name: {g: round(self.score(feats(*self._fb(rungs[name])), g), 3)
                                  for g in ("A", "B")} for name in RUNGS}
        return {"ok": True, "version": __version__, "ms": int((time.time() - t0) * 1000),
                "summary": summary, "verdict": verdict, "quality": quality,
                "notes": notes, "crops": crops,
                "attribution": _attribution(scores_by_rung),
                "provenance": self.provenance(),
                "scores_by_rung": scores_by_rung}

    @staticmethod
    def _fb(rung):
        img, box = rung
        return img, box


_CACHE = {}


def _default():
    if "r" not in _CACHE:
        _CACHE["r"] = Readout()
    return _CACHE["r"]


def read_photo(image, **kw):
    """Read one strip photo. Accepts a path, bytes, BGR ndarray or data URL."""
    return _default().read(image, **kw)


def read_batch(paths, **kw):
    """Read many photos in one process. Returns a JSON-serialisable list."""
    r = _default()
    out = []
    for p in paths:
        try:
            res = r.read(p, include_crops=kw.get("include_crops", False))
        except Exception as exc:  # keep the batch going, report per item
            res = {"ok": False, "source": str(p), "reason": "exception", "message": repr(exc)}
        res["source"] = str(p)
        out.append(res)
    return out
