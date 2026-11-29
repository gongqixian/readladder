# -*- coding: utf-8 -*-
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from readladder import calibration as cal


def test_threshold_meets_specificity():
    rows = [
        {"score": "0.10", "label": "negative"},
        {"score": "0.20", "label": "negative"},
        {"score": "0.30", "label": "negative"},
        {"score": "0.40", "label": "negative"},
        {"score": "0.50", "label": "negative"},
        {"score": "0.35", "label": "positive"},
        {"score": "0.45", "label": "positive"},
        {"score": "0.55", "label": "positive"},
        {"score": "0.65", "label": "positive"},
    ]
    r = cal.threshold_for_specificity([x["score"] for x in rows], [x["label"] for x in rows], 0.6)
    assert r["specificity"] >= 0.6
    assert r["sensitivity"] == 1.0
    assert r["threshold"] <= 0.35
    strict = cal.threshold_for_specificity([x["score"] for x in rows], [x["label"] for x in rows], 0.8)
    assert strict["specificity"] >= 0.8
    assert strict["sensitivity"] == 0.75


def test_groups_and_json():
    rows = [
        {"score": 0.1, "label": 0, "center": "A"},
        {"score": 0.2, "label": 0, "center": "A"},
        {"score": 0.8, "label": 1, "center": "A"},
        {"score": 0.9, "label": 1, "center": "A"},
        {"score": 0.2, "label": 0, "center": "B"},
        {"score": 0.4, "label": 0, "center": "B"},
        {"score": 0.6, "label": 1, "center": "B"},
        {"score": 0.7, "label": 1, "center": "B"},
    ]
    rep = cal.calibrate_rows(rows, group_key="center", target_specificity=0.5)
    assert "A" in rep["groups"] and "B" in rep["groups"]
    assert rep["groups"]["A"]["sensitivity"] == 1.0
    assert '"overall"' in cal.dumps(rep)


if __name__ == "__main__":
    test_threshold_meets_specificity()
    test_groups_and_json()
    print("calibration: PASS")
