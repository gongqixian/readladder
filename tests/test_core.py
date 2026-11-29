# -*- coding: utf-8 -*-
"""Contract test: the four bundled sample photos must reproduce the frozen verdicts."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from readladder import Readout

SAMPLES = os.path.join(ROOT, "samples")
# sample_01 = S008 (A pos / B neg), 02 = S003 (A neg / B pos),
# 03 = S012 (A pos / B neg), 04 = S001 (double negative)
CASES = {
    "sample_01.jpg": (True, False),
    "sample_02.jpg": (False, True),
    "sample_03.jpg": (True, False),
    "sample_04.jpg": (False, False),
}


def main():
    r = Readout()
    fails = []
    for name, (ea, eb) in CASES.items():
        path = os.path.join(SAMPLES, name)
        res = r.read(path, include_crops=False)
        a, b = res["verdict"]["A"], res["verdict"]["B"]
        ga, gb = a["grade"], b["grade"]
        ok = a["positive"] is ea and b["positive"] is eb and 1 <= ga <= 10 and 1 <= gb <= 10
        print("%-14s A%-2d B%-2d  A %s / B %s  %s" % (
            name, ga, gb, "阳性" if a["positive"] else "阴性",
            "阳性" if b["positive"] else "阴性", "PASS" if ok else "FAIL"))
        if not ok:
            fails.append((name, res))
    if fails:
        print("core: FAIL", [f[0] for f in fails])
        return 1
    print("core: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
