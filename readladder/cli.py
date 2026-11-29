# -*- coding: utf-8 -*-
"""Command line: read one photo, batch a directory, or serve the web UI."""
import os, sys, csv, json, glob, argparse

from .core import Readout, read_batch, __version__
from . import colorcard as cc


def _print_human(res, source=""):
    if not res.get("ok"):
        print("%-28s FAILED  %s  %s" % (os.path.basename(source), res.get("reason"), res.get("message", "")))
        return
    a, b = res["verdict"]["A"], res["verdict"]["B"]
    q = res["quality"]
    print("%-26s A %d 级 | B %d 级 | %s | %d ms | %s" % (
        os.path.basename(source), a["grade"], b["grade"], res["summary"], res["ms"],
        ",".join(q["flags"]) if q["flags"] else "quality ok"))


def cmd_read(a):
    r = Readout()
    res = r.read(a.image, include_crops=False)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        _print_human(res, a.image)
        if not res.get("ok"):
            return 2 if res.get("reason") == "card_not_found" else 1
        if res["verdict"]["A"]["abstain"] or res["verdict"]["B"]["abstain"]:
            print("  ! |score| < 0.35 on at least one channel -> route to a human reader")
    return 0 if res.get("ok") else 1


def cmd_batch(a):
    pats = []
    for p in a.inputs:
        if os.path.isdir(p):
            pats += [f for ext in ("jpg", "jpeg", "png", "JPG", "PNG") for f in glob.glob(os.path.join(p, "*." + ext))]
        else:
            pats.append(p)
    pats = sorted(set(pats))
    if not pats:
        print("no images matched", file=sys.stderr)
        return 2
    rows = read_batch(pats)
    out = a.out or "readladder_results.csv"
    with open(out, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["file", "ok", "summary", "A_grade", "A_positive", "A_score", "A_probability",
                    "B_grade", "B_positive", "B_score", "B_probability", "flags", "ms"])
        for r in rows:
            if r.get("ok"):
                a_, b_ = r["verdict"]["A"], r["verdict"]["B"]
                w.writerow([os.path.basename(r["source"]), 1, r["summary"],
                            a_["grade"], int(a_["positive"]), a_["score"], a_["probability"],
                            b_["grade"], int(b_["positive"]), b_["score"], b_["probability"],
                            "|".join(r["quality"]["flags"]), r["ms"]])
            else:
                w.writerow([os.path.basename(r.get("source", "")), 0, r.get("reason", ""),
                            "", "", "", "", "", "", "", "", "", ""])
    ok = sum(1 for r in rows if r.get("ok"))
    print("read %d/%d -> %s" % (ok, len(rows), out))
    return 0 if ok else 1


def cmd_reference(a):
    pal = cc.load_reference(a.reference, order=a.order, page=a.page)
    if a.out:
        cc.palette_to_json(pal, a.out)
    rows = [{"level": e["level"], "hex": e["hex"], "L": e["L"]} for e in pal["entries"]]
    print(json.dumps({"n": pal["n"], "mode": pal["mode"], "order": pal["order"],
                      "entries": rows}, ensure_ascii=False, indent=2))
    return 0 if pal.get("entries") else 2


def _colorcard_row(path, res):
    if not res.get("ok"):
        return [os.path.basename(path), 0, "", "", "", "", res.get("reason", "")]
    return [os.path.basename(path), 1, res["level"], res["hex"], res["sample_hex"],
            ("%.2f" % res["delta_e"]), ("abstain" if res["abstain"] else "match")]


def cmd_colorcard(a):
    pal = cc.load_reference(a.reference, order=a.order, page=a.page)
    if not pal.get("entries"):
        print("reference has no usable swatches", file=sys.stderr)
        return 2
    pats = []
    for p in a.inputs:
        if os.path.isdir(p):
            pats += [f for ext in ("jpg", "jpeg", "png", "JPG", "PNG") for f in glob.glob(os.path.join(p, "*." + ext))]
        else:
            pats.append(p)
    pats = sorted(set(pats))
    if not pats:
        print("no images matched", file=sys.stderr)
        return 2
    rows = []
    for p in pats:
        res = cc.read_card_file(p, pal, use_detector=not a.no_detect)
        rows.append((p, res))
        if not a.quiet:
            print("%-28s level %-3s dE %-6s %s" % (
                os.path.basename(p), res.get("level", "-"), res.get("delta_e", "-"),
                "ABSTAIN -> human" if res.get("abstain") else res.get("note", res.get("reason", ""))))
    if a.out:
        with open(a.out, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.writer(fh)
            w.writerow(["file", "ok", "level", "reference_hex", "sample_hex", "delta_e", "verdict"])
            for p, res in rows:
                w.writerow(_colorcard_row(p, res))
        print("wrote %d rows -> %s" % (len(rows), a.out))
    if a.json:
        print(json.dumps([r for _, r in rows], ensure_ascii=False, indent=2, default=float))
    ok = sum(1 for _, r in rows if r.get("ok"))
    return 0 if ok else 1


def cmd_serve(a):
    from .server import serve
    serve(a.host, a.port, a.open)


def cmd_mcp(a):
    from .mcp_server import main
    main()


def main(argv=None):
    ap = argparse.ArgumentParser(prog="readladder",
                                 description="Colorimetric card reader: Flu A+B model, or any card against your own reference")
    ap.add_argument("--version", action="version", version="readladder " + __version__)
    sub = ap.add_subparsers(dest="cmd")

    p = sub.add_parser("read", help="read one photo")
    p.add_argument("image")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_read)

    p = sub.add_parser("batch", help="read a directory or a list of files, write CSV")
    p.add_argument("inputs", nargs="+")
    p.add_argument("--out", default=None)
    p.set_defaults(fn=cmd_batch)

    p = sub.add_parser("reference", help="extract a level palette from a chart image / PDF / palette JSON")
    p.add_argument("reference")
    p.add_argument("--order", default="reading", choices=["reading", "luma"])
    p.add_argument("--page", type=int, default=0, help="PDF page index")
    p.add_argument("--out", default=None, help="save palette JSON")
    p.set_defaults(fn=cmd_reference)

    p = sub.add_parser("colorcard", help="read any colorimetric card against a reference")
    p.add_argument("--reference", required=True, help="chart image / PDF / palette JSON")
    p.add_argument("--order", default="reading", choices=["reading", "luma"])
    p.add_argument("--page", type=int, default=0)
    p.add_argument("--no-detect", action="store_true", help="skip cassette detection, use the whole frame")
    p.add_argument("--out", default=None, help="write CSV")
    p.add_argument("--json", action="store_true")
    p.add_argument("--quiet", action="store_true")
    p.add_argument("inputs", nargs="+")
    p.set_defaults(fn=cmd_colorcard)

    p = sub.add_parser("serve", help="run the local web platform")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8770)
    p.add_argument("--open", action="store_true")
    p.set_defaults(fn=cmd_serve)

    p = sub.add_parser("mcp", help="run as an MCP server over stdio")
    p.set_defaults(fn=cmd_mcp)

    a = ap.parse_args(argv)
    if not getattr(a, "fn", None):
        ap.print_help()
        return 0
    return a.fn(a) or 0


if __name__ == "__main__":
    sys.exit(main())
