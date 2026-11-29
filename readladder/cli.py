# -*- coding: utf-8 -*-
"""Command line: read one photo, batch a directory, or serve the web UI."""
import os, sys, csv, json, glob, argparse

from .core import Readout, read_batch, __version__
from . import colorcard as cc
from . import calibration as cal


def _print_human(res, source=""):
    if not res.get("ok"):
        print("%-28s FAILED  %s  %s" % (os.path.basename(source), res.get("reason"), res.get("message", "")))
        return
    a, b = res["verdict"]["A"], res["verdict"]["B"]
    q = res["quality"]
    attr = res.get("attribution") or {}
    def _e(g):
        x = attr.get(g) or {}
        if x.get("effect") == "recovered":
            return "A L0阴->%s翻阳" % x.get("first_flip") if g == "A" else "B L0阴->%s翻阳" % x.get("first_flip")
        if x.get("effect") == "lost":
            return "A L0阳->%s翻阴" % x.get("first_flip") if g == "A" else "B L0阳->%s翻阴" % x.get("first_flip")
        return ""
    extra = " | ".join(v for v in (_e("A"), _e("B")) if v)
    print("%-26s A %d 级 | B %d 级 | %s | %d ms | %s%s" % (
        os.path.basename(source), a["grade"], b["grade"], res["summary"], res["ms"],
        ",".join(q["flags"]) if q["flags"] else "quality ok",
        (" | " + extra) if extra else ""))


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
        adv = (res.get("quality") or {}).get("advice") or {}
        if adv.get("zh") and adv.get("code") != "ok":
            print("  ! " + adv["zh"])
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
                    "A_effect", "A_first_flip", "B_grade", "B_positive", "B_score", "B_probability",
                    "B_effect", "B_first_flip", "advice", "flags", "ms"])
        for r in rows:
            if r.get("ok"):
                a_, b_ = r["verdict"]["A"], r["verdict"]["B"]
                at = r.get("attribution") or {}
                aa, bb = at.get("A") or {}, at.get("B") or {}
                adv = (r.get("quality") or {}).get("advice") or {}
                w.writerow([os.path.basename(r["source"]), 1, r["summary"],
                            a_["grade"], int(a_["positive"]), a_["score"], a_["probability"],
                            aa.get("effect", ""), aa.get("first_flip") or "",
                            b_["grade"], int(b_["positive"]), b_["score"], b_["probability"],
                            bb.get("effect", ""), bb.get("first_flip") or "",
                            adv.get("zh") or adv.get("code") or "",
                            "|".join(r["quality"]["flags"]), r["ms"]])
            else:
                w.writerow([os.path.basename(r.get("source", "")), 0, r.get("reason", ""),
                            "", "", "", "", "", "", "", "", "", "", "", "", "", "", ""])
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


def cmd_calibrate(a):
    rows = cal.read_labels(a.labels)
    report = cal.calibrate_rows(rows, score_key=a.score_column, label_key=a.label_column,
                                group_key=a.group_column, target_specificity=a.target_specificity)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(cal.dumps(report))
    if a.json:
        print(cal.dumps(report))
    else:
        o = report["overall"]
        print("threshold %.6g  sens %.3f  spec %.3f  n=%d  (target spec %.2f)" % (
            o["threshold"], o["sensitivity"], o["specificity"], o["n"], o["target_specificity"]))
        for g, r in report["groups"].items():
            if "error" in r:
                print("  %-16s %s" % (g, r["error"]))
            else:
                print("  %-16s threshold %.6g  sens %.3f  spec %.3f  n=%d" % (
                    g, r["threshold"], r["sensitivity"], r["specificity"], r["n"]))
    return 0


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

    p = sub.add_parser("calibrate", help="re-fit the operating threshold on a labelled score CSV")
    p.add_argument("--labels", required=True, help="CSV with score and label columns")
    p.add_argument("--score-column", default="score")
    p.add_argument("--label-column", default="label")
    p.add_argument("--group-column", default=None, help="optional centre / device column")
    p.add_argument("--target-specificity", type=float, default=0.95)
    p.add_argument("--out", default=None, help="write the JSON report")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_calibrate)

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
