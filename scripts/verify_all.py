# -*- coding: utf-8 -*-
"""One-command repository self-check.

    python scripts/verify_all.py

Runs every contract test in a fresh subprocess, the public benchmark, and the
metadata, syntax, generated-asset and provenance checks.  Exits non-zero on the
first failure so CI or a release script cannot publish a half-consistent tree.
"""
import compileall
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
TESTS = [
    "tests/test_core.py",
    "tests/test_colorcard.py",
    "tests/test_reference_formats.py",
    "tests/test_http.py",
    "tests/test_mcp.py",
    "tests/test_mcp_security.py",
    "tests/test_calibration.py",
    "tests/test_model_parity.py",
    "tests/test_benchmark.py",
]


def _env():
    env = dict(os.environ)
    paths = [ROOT]
    for extra in (os.path.join(ROOT, "pylibs"),
                  os.path.join(os.path.dirname(ROOT), "pylibs")):
        if os.path.isdir(extra):
            paths.append(extra)
    old = env.get("PYTHONPATH")
    if old:
        paths.append(old)
    env["PYTHONPATH"] = os.pathsep.join(paths)
    env.setdefault("PYTHONIOENCODING", "utf-8")
    return env


def _run(label, args, timeout=300):
    proc = subprocess.run([PY] + args, cwd=ROOT, env=_env(), capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=timeout)
    if proc.returncode != 0:
        print("FAIL %s (exit %d)" % (label, proc.returncode))
        tail = (proc.stdout or "") + (proc.stderr or "")
        print("\n".join(tail.strip().splitlines()[-25:]))
        raise SystemExit(1)
    print("PASS %s" % label)


def _read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return fh.read()


def _version(pattern, rel, label):
    m = re.search(pattern, _read(rel), re.M)
    if not m:
        print("FAIL version: cannot find %s in %s" % (label, rel))
        raise SystemExit(1)
    return m.group(1)


def check_metadata():
    core_v = _version(r'^__version__\s*=\s*"([^"]+)"', "readladder/core.py", "__version__")
    py_v = _version(r'^version\s*=\s*"([^"]+)"', "pyproject.toml", "project.version")
    cite_v = _version(r'^version:\s*"([^"]+)"', "CITATION.cff", "CITATION.version")
    ui_v = _version(r'比色卡判读平台 · ([0-9]+\.[0-9]+\.[0-9]+)', "readladder/ui.html", "UI header")
    versions = {"core": core_v, "pyproject": py_v, "citation": cite_v, "ui": ui_v}
    if len(set(versions.values())) != 1:
        print("FAIL version mismatch: %s" % versions)
        raise SystemExit(1)
    if ("## [%s]" % core_v) not in _read("CHANGELOG.md"):
        print("FAIL CHANGELOG has no section for %s" % core_v)
        raise SystemExit(1)
    readme = _read("README.md")
    if ("## %s 新增了什么" % core_v) not in readme:
        print("FAIL README has no '%s 新增了什么' section" % core_v)
        raise SystemExit(1)
    for rel in ("MODEL_CARD.md", "DATA.md", "SECURITY.md", "CONTRIBUTING.md",
                "benchmarks/REPORT.md", "docs/ENTRYPOINTS.md", "scripts/verify_all.py"):
        if not os.path.isfile(os.path.join(ROOT, rel)):
            print("FAIL missing %s" % rel)
            raise SystemExit(1)
    ui = _read("readladder/ui.html")
    for marker in ("输入条件归因", "重拍建议", "参照色阶"):
        if marker not in ui:
            print("FAIL UI marker missing: %s" % marker)
            raise SystemExit(1)
    print("PASS metadata (version %s in core/pyproject/CITATION/UI/CHANGELOG/README)" % core_v)
    return core_v


def check_syntax():
    ok = compileall.compile_dir(os.path.join(ROOT, "readladder"), quiet=1, force=True)
    for sub in ("tests", "benchmarks", "scripts"):
        ok = compileall.compile_dir(os.path.join(ROOT, sub), quiet=1, force=True) and ok
    if not ok:
        print("FAIL python syntax")
        raise SystemExit(1)
    print("PASS python syntax")
    node = shutil.which("node")
    if not node:
        print("SKIP javascript syntax (node not found)")
        return
    js_files = [rel for rel in ("web/online_adapter.js", "web/model.js")
                if os.path.isfile(os.path.join(ROOT, rel))]
    ui = _read("readladder/ui.html")
    scripts = re.findall(r"<script>(.*?)</script>", ui, re.S)
    temp = None
    if scripts:
        fd, temp = tempfile.mkstemp(suffix=".js")
        os.close(fd)
        with open(temp, "w", encoding="utf-8") as fh:
            fh.write(max(scripts, key=len))
        js_files.append(temp)
    try:
        for rel in js_files:
            path = rel if os.path.isabs(rel) else os.path.join(ROOT, rel)
            proc = subprocess.run([node, "--check", path], cwd=ROOT, capture_output=True,
                                  text=True, encoding="utf-8", errors="replace")
            if proc.returncode != 0:
                print("FAIL javascript syntax: %s" % rel)
                print((proc.stderr or "").strip()[-1000:])
                raise SystemExit(1)
    finally:
        if temp and os.path.exists(temp):
            os.remove(temp)
    print("PASS javascript syntax")


def check_generated(version):
    if not os.path.isdir(os.path.join(ROOT, "web")):
        print("SKIP generated web assets (this bundle has no web/)")
        return
    checks = [
        ("web/index.html", "比色卡判读平台 · %s" % version),
        ("web/online_adapter.js", 'version:"%s"' % version),
        ("web/readme.html", "ReadLadder %s" % version),
    ]
    for rel, marker in checks:
        if marker not in _read(rel):
            print("FAIL generated asset %s is stale (missing %s)" % (rel, marker))
            raise SystemExit(1)
    data = json.load(open(os.path.join(ROOT, "web", "sample_result.json"), encoding="utf-8"))
    if data.get("version") != version or data.get("provenance", {}).get("version") != version:
        print("FAIL web/sample_result.json version is stale")
        raise SystemExit(1)
    if data.get("attribution", {}).get("A", {}).get("first_flip") != "L2":
        print("FAIL web/sample_result.json lost the L2 attribution")
        raise SystemExit(1)
    print("PASS generated web assets (%s)" % version)


def check_provenance(version):
    sys.path.insert(0, ROOT)
    from readladder.core import Readout
    r = Readout()
    p = r.provenance()
    if p["version"] != version:
        print("FAIL provenance version %s != %s" % (p["version"], version))
        raise SystemExit(1)
    if len(p.get("model_sha256", "")) != 64:
        print("FAIL provenance model hash is missing")
        raise SystemExit(1)
    print("PASS provenance (model %s, sha256 %s...)" % (p["model"], p["model_sha256"][:12]))


def main():
    print("ReadLadder self-check")
    print("repo: %s" % ROOT)
    print("python: %s" % PY)
    version = check_metadata()
    check_syntax()
    check_generated(version)
    for t in TESTS:
        _run(t, [os.path.join(ROOT, t)])
    _run("benchmarks.run_public", ["-m", "benchmarks.run_public"], timeout=180)
    check_provenance(version)
    print("\nALL CHECKS PASSED (%s)" % version)
    return 0


if __name__ == "__main__":
    sys.exit(main())
