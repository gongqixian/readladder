# -*- coding: utf-8 -*-
"""MCP path confinement: an agent may not read outside the declared roots."""
import os
import sys
import tempfile
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from readladder import mcp_server as ms


def test_roots():
    base = tempfile.mkdtemp(prefix="rl_mcp_", dir=HERE)
    try:
        allowed = os.path.join(base, "allowed")
        outside = os.path.join(base, "outside")
        os.makedirs(allowed)
        os.makedirs(outside)
        good = os.path.join(allowed, "a.jpg")
        bad = os.path.join(outside, "b.jpg")
        for p in (good, bad):
            with open(p, "wb") as fh:
                fh.write(b"not really a jpeg")
        with mock.patch.dict(os.environ, {"READLADDER_ALLOWED_ROOTS": allowed}, clear=False):
            assert ms._resolve_path(good) == os.path.realpath(good)
            for fn in (lambda: ms._resolve_path(bad),
                       lambda: ms.call_tool("readladder_read_image", {"image_path": bad})):
                try:
                    fn()
                except PermissionError as exc:
                    assert "READLADDER_ALLOWED_ROOTS" in str(exc)
                else:
                    raise AssertionError("outside path was accepted")
            # traversal through a batch pattern is rejected before globbing
            try:
                ms.call_tool("readladder_read_batch", {"directory": allowed, "pattern": "../outside/*.jpg"})
            except PermissionError:
                pass
            else:
                raise AssertionError("batch traversal was accepted")
    finally:
        import shutil
        shutil.rmtree(base, ignore_errors=True)
    print("mcp security: PASS (root confinement + traversal rejection)")


def main():
    test_roots()
    return 0


if __name__ == "__main__":
    sys.exit(main())
