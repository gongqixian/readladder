# -*- coding: utf-8 -*-
"""Start the local ReadLadder platform without a terminal window."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for candidate in (ROOT, os.path.join(ROOT, '..', 'pylibs')):
    candidate = os.path.abspath(candidate)
    if os.path.isdir(candidate) and candidate not in sys.path:
        sys.path.insert(0, candidate)

from readladder.server import serve


if __name__ == "__main__":
    port = 8770
    for arg in sys.argv[1:]:
        if arg.isdigit():
            port = int(arg)
    serve(host="127.0.0.1", port=port)
