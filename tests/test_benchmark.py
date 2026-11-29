# -*- coding: utf-8 -*-
"""The public benchmark is part of the contract, not a demo script."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from benchmarks.run_public import run


def main():
    rep = run(verbose=False)
    assert rep["ok"], rep
    assert len(rep["checks"]) == 5, rep
    print("benchmark: PASS (%s)" % rep["summary"])


if __name__ == "__main__":
    main()
