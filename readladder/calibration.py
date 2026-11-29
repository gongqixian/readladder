# -*- coding: utf-8 -*-
"""Threshold recalibration for a new centre / camera / reagent batch.

The model is frozen; what changes across sites is the operating point. This
module turns a small labelled set (score + label) into the threshold that hits
a requested specificity, and reports the sensitivity actually obtained. It is
deliberately tiny and dependency-free (numpy only) so it can run next to a
reader or in a spreadsheet export pipeline.
"""
import csv
import json

import numpy as np


def _to_label(v):
    s = str(v).strip().lower()
    if s in ("1", "true", "pos", "positive", "yes", "y", "阳", "阳性"):
        return 1
    if s in ("0", "false", "neg", "negative", "no", "n", "阴", "阴性"):
        return 0
    try:
        return 1 if float(s) > 0 else 0
    except ValueError:
        raise ValueError("cannot parse label: %r" % (v,))


def threshold_for_specificity(scores, labels, target_specificity=0.95):
    """Highest-sensitivity threshold whose specificity is at least the target.

    A score >= threshold is called positive. The candidate grid is the observed
    score set plus a point above the maximum (the all-negative rule). This is a
    step function, so no interpolation is needed.
    """
    s = np.asarray(scores, dtype=np.float64).reshape(-1)
    y = np.asarray([_to_label(v) for v in labels], dtype=np.int8).reshape(-1)
    if s.size != y.size or s.size == 0:
        raise ValueError("scores and labels must have the same non-zero length")
    if not 0.0 < float(target_specificity) <= 1.0:
        raise ValueError("target_specificity must be in (0, 1]")
    pos = y == 1
    neg = ~pos
    if not pos.any() or not neg.any():
        raise ValueError("need at least one positive and one negative label")
    candidates = np.unique(s)
    candidates = np.concatenate([candidates, [float(s.max()) + 1e-9]])
    best = None
    for t in candidates:
        pred = s >= t
        tp = int(np.sum(pred & pos))
        tn = int(np.sum(~pred & neg))
        fp = int(np.sum(pred & neg))
        fn = int(np.sum(~pred & pos))
        spec = tn / float(tn + fp) if (tn + fp) else 0.0
        sens = tp / float(tp + fn) if (tp + fn) else 0.0
        if spec + 1e-12 < float(target_specificity):
            continue
        # Maximise sensitivity first; break ties by specificity, then by a
        # higher threshold (fewer false positives at the same operating point).
        key = (sens, spec, float(t))
        if best is None or key > best[0]:
            best = (key, t, sens, spec, tp, tn, fp, fn)
    if best is None:
        raise ValueError("no threshold reaches the requested specificity")
    _, t, sens, spec, tp, tn, fp, fn = best
    return {
        "threshold": round(float(t), 6),
        "target_specificity": round(float(target_specificity), 4),
        "sensitivity": round(float(sens), 4),
        "specificity": round(float(spec), 4),
        "tp": tp, "tn": tn, "fp": fp, "fn": fn,
        "n": int(s.size), "positives": int(pos.sum()), "negatives": int(neg.sum()),
    }


def calibrate_rows(rows, score_key="score", label_key="label",
                   group_key=None, target_specificity=0.95):
    """Calibrate overall, and per group when ``group_key`` is supplied."""
    rows = list(rows)
    if not rows:
        raise ValueError("no rows")
    scores = [r[score_key] for r in rows]
    labels = [r[label_key] for r in rows]
    out = {"overall": threshold_for_specificity(scores, labels, target_specificity),
           "groups": {}}
    if group_key:
        names = []
        for r in rows:
            g = str(r.get(group_key) or "").strip() or "(blank)"
            if g not in names:
                names.append(g)
        for g in names:
            sub = [r for r in rows if (str(r.get(group_key) or "").strip() or "(blank)") == g]
            try:
                out["groups"][g] = threshold_for_specificity(
                    [r[score_key] for r in sub], [r[label_key] for r in sub], target_specificity)
            except ValueError as exc:
                out["groups"][g] = {"error": str(exc), "n": len(sub)}
    return out


def read_labels(path):
    """Read a UTF-8 CSV (BOM tolerated) into a list of dicts."""
    with open(path, "r", encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def apply_threshold(scores, threshold):
    """Boolean positive calls for an array/iterable of scores."""
    return [float(s) >= float(threshold) for s in scores]


def dumps(report):
    return json.dumps(report, ensure_ascii=False, indent=2)
