# -*- coding: utf-8 -*-
"""Python <-> browser parity for the frozen model and grade table.

The web demo re-implements scoring in JavaScript.  A silent drift between
readladder/models/readout_L4.npz and web/model.js would make the online demo
show different numbers from the local platform.  This test parses the JS
literals and compares every weight, bias, mean, scale and grade cut.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import numpy as np

MODEL_JS = os.path.join(ROOT, "web", "model.js")
NPZ = os.path.join(ROOT, "readladder", "models", "readout_L4.npz")


def _js_object(text, name):
    m = re.search(r"const\s+%s\s*=\s*(\{.*?\});" % re.escape(name), text, re.S)
    assert m, "cannot find const %s in web/model.js" % name
    return json.loads(m.group(1))


def test_model_literals():
    with open(MODEL_JS, encoding="utf-8") as fh:
        js = fh.read()
    model = _js_object(js, "MODEL")
    d = np.load(NPZ)
    for g in ("A", "B"):
        for field in ("w", "b", "mu", "sd"):
            got = np.asarray(model["%s_%s" % (g, field)], dtype=np.float64)
            want = np.asarray(d["%s_%s" % (g, field)], dtype=np.float64)
            assert got.shape == want.shape, (g, field, got.shape, want.shape)
            assert np.allclose(got, want, rtol=0, atol=1e-12), (g, field)
    return model


def test_grade_literals():
    with open(MODEL_JS, encoding="utf-8") as fh:
        js = fh.read()
    grade = _js_object(js, "GRADE")
    with open(os.path.join(ROOT, "readladder", "models", "grade_map.json"), encoding="utf-8") as fh:
        py = json.load(fh)
    assert grade["scale"] == py["scale"]
    for g in ("A", "B"):
        assert np.allclose(grade[g]["cuts"], py[g]["cuts"], rtol=0, atol=1e-12), g
        assert grade[g]["grades"] == py[g]["grades"], g
        for k in ("exact", "pm1", "mae"):
            assert abs(float(grade[g][k]) - float(py[g][k])) < 1e-12, (g, k)
    return grade


def test_grade_decision():
    """The JS searchsorted-left rule must equal Readout.grade_of."""
    from readladder.core import Readout
    r = Readout()
    grade = test_grade_literals()
    for g in ("A", "B"):
        cuts = grade[g]["cuts"]
        grades = grade[g]["grades"]
        for s in [-9.0, -4.0, -2.0, -0.1, 0.0, 0.5, 1.9, 2.5, 3.0, 9.0]:
            idx = int(np.searchsorted(cuts, s))
            idx = min(max(idx, 0), len(grades) - 1)
            assert r.grade_of(s, g) == grades[idx], (g, s)


def main():
    if not os.path.isfile(MODEL_JS):
        print("model parity: SKIP (web/model.js is not in this distribution bundle)")
        return 0
    test_model_literals()
    test_grade_literals()
    test_grade_decision()
    print("model parity: PASS (80-dim A/B weights, grade cuts, decision rule)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
