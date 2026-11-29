# -*- coding: utf-8 -*-
"""Model Context Protocol server (stdio, newline-delimited JSON-RPC 2.0).

Any MCP-capable agent (Claude Code / Claude Desktop / Cursor / Codex / DSH) can register
this process and immediately gain the strip-reading capability as a tool.

    python -m readladder.mcp_server

Tools exposed
-------------
readladder_read_image          read one photo from a local path
readladder_read_image_base64   read one photo passed as base64 / data URL
readladder_read_batch          read every image in a directory, returns per-file verdicts
readladder_colorcard           read ANY colorimetric card against a user-supplied reference
readladder_health              model + version + counters
"""
import os, sys, glob, json

from .core import Readout, __version__
from . import colorcard as cc

PROTOCOL = "2024-11-05"
SERVER = {"name": "readladder", "version": __version__}
_READER = None
_PKG_DIR = os.path.dirname(os.path.abspath(__file__))


def _allowed_roots():
    """Directories the MCP server may read from.

    Default is deliberately narrow: the process working directory plus the
    bundled samples.  A user who wants a clinical folder can opt in explicitly:

        set READLADDER_ALLOWED_ROOTS=D:\\cases;E:\\reference

    The environment variable is read on every call, so a host can set it per
    session without restarting the server.
    """
    raw = os.environ.get("READLADDER_ALLOWED_ROOTS", "").strip()
    if raw:
        parts = [p for p in raw.split(os.pathsep) if p.strip()]
    else:
        parts = [os.getcwd(), os.path.join(_PKG_DIR, "samples"),
                 os.path.join(os.path.dirname(_PKG_DIR), "samples")]
    roots = []
    for p in parts:
        rp = os.path.realpath(os.path.abspath(os.path.expanduser(p.strip())))
        if os.path.isdir(rp) and rp not in roots:
            roots.append(rp)
    return roots


def _inside(path, root):
    p = os.path.normcase(os.path.realpath(path))
    r = os.path.normcase(os.path.realpath(root))
    try:
        return os.path.commonpath([p, r]) == r
    except ValueError:  # different drives on Windows
        return False


def _resolve_path(value, kind="file"):
    """Resolve a user-supplied path and confine it to the allowed roots."""
    if value is None or str(value).strip() == "":
        raise ValueError("empty path")
    p = os.path.realpath(os.path.abspath(os.path.expanduser(str(value))))
    roots = _allowed_roots()
    if not any(_inside(p, root) for root in roots):
        raise PermissionError(
            "path outside READLADDER_ALLOWED_ROOTS: %s (allowed: %s)" % (p, "; ".join(roots)))
    if kind == "file" and not os.path.isfile(p):
        raise FileNotFoundError("not a file: %s" % p)
    if kind == "dir" and not os.path.isdir(p):
        raise NotADirectoryError("not a directory: %s" % p)
    return p


def _resolve_dir(value):
    return _resolve_path(value, kind="dir")


def reader():
    global _READER
    if _READER is None:
        _READER = Readout()
    return _READER


def _text(obj):
    return {"content": [{"type": "text", "text": json.dumps(obj, ensure_ascii=False)}],
            "isError": not bool(obj.get("ok", True))}


TOOLS = [
    {
        "name": "readladder_read_image",
        "description": ("Read a lateral-flow test cassette (Flu A+B style colour strip) from a phone photo. "
                        "Returns A/B positivity, signed scores, probabilities, quality flags and a per-rung "
                        "breakdown (L0 raw .. L4 photometrically normalised). Use when a user shows a rapid "
                        "antigen test photo and asks what it says."),
        "inputSchema": {
            "type": "object",
            "properties": {"image_path": {"type": "string", "description": "Absolute or relative path to a jpg/png photo."}},
            "required": ["image_path"],
        },
    },
    {
        "name": "readladder_read_image_base64",
        "description": "Same as readladder_read_image but takes the image as base64 (raw or data URL).",
        "inputSchema": {
            "type": "object",
            "properties": {"image_base64": {"type": "string", "description": "base64 or data:image/...;base64,... string"}},
            "required": ["image_base64"],
        },
    },
    {
        "name": "readladder_read_batch",
        "description": "Read every image in a directory and return one verdict per file (for cohort triage). The directory must be inside READLADDER_ALLOWED_ROOTS.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "directory": {"type": "string", "description": "directory inside READLADDER_ALLOWED_ROOTS"},
                "pattern": {"type": "string", "description": "glob inside the directory, default *.jpg|*.jpeg|*.png"},
                "limit": {"type": "integer", "description": "default 200"},
            },
            "required": ["directory"],
        },
    },
    {
        "name": "readladder_colorcard",
        "description": ("Read ANY colorimetric card / POCT strip against a reference the user supplies. "
                        "The reference can be a colour chart photo, a graded strip, a PDF page, or a palette JSON; "
                        "it defines level 1..N. Returns the nearest integer level, CIEDE2000 distance, runner-up, "
                        "and an abstain flag when the match is ambiguous. Use when the card is not the Flu A+B "
                        "model, or when the user wants their own scale applied."),
        "inputSchema": {
            "type": "object",
            "properties": {
                "image_path": {"type": "string", "description": "photo of the card to read (inside READLADDER_ALLOWED_ROOTS)"},
                "reference_path": {"type": "string", "description": "chart image / PDF / palette JSON (inside READLADDER_ALLOWED_ROOTS)"},
                "order": {"type": "string", "enum": ["reading", "luma"],
                          "description": "reading = printed layout order, luma = light to dark (single-column strips)"},
            },
            "required": ["image_path", "reference_path"],
        },
    },
    {
        "name": "readladder_health",
        "description": "Model/version/counter check for the ReadLadder tool.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def _first(args, *keys):
    for k in keys:
        v = args.get(k)
        if v:
            return v
    raise ValueError("missing argument: one of %s" % ", ".join(keys))


def call_tool(name, args):
    args = args or {}
    r = reader()
    if name == "readladder_read_image":
        path = _resolve_path(_first(args, "image_path", "path", "file"), "file")
        res = r.read(path, include_crops=False)
        res["source"] = path
        return res
    if name == "readladder_read_image_base64":
        b64 = _first(args, "image_base64", "base64", "data")
        return r.read(b64, include_crops=False)
    if name == "readladder_read_batch":
        d = _resolve_dir(_first(args, "directory", "dir", "path"))
        pattern = str(args.get("pattern") or "*")
        if os.path.isabs(pattern) or any(part == ".." for part in pattern.replace("\\", "/").split("/")):
            raise PermissionError("batch pattern must stay inside the directory: %s" % pattern)
        files = glob.glob(os.path.join(glob.escape(d), pattern))
        files = sorted({f for f in files if f.lower().endswith((".jpg", ".jpeg", ".png"))})
        limit = int(args.get("limit") or 200)
        out = []
        for f in files[:limit]:
            try:
                f = _resolve_path(f, "file")
                res = r.read(f, include_crops=False)
            except Exception as exc:
                res = {"ok": False, "reason": "exception", "message": repr(exc)}
            res["file"] = os.path.basename(f)
            out.append(res)
        return {"ok": True, "count": len(out), "results": out}
    if name == "readladder_colorcard":
        path = _resolve_path(_first(args, "image_path", "path", "file"), "file")
        ref = _resolve_path(_first(args, "reference_path", "reference", "ref"), "file")
        order = args.get("order") or "reading"
        pal = cc.load_reference(ref, order=order)
        if not pal.get("entries"):
            return {"ok": False, "reason": "no_swatches_found", "reference": ref}
        res = cc.read_card_file(path, pal)
        res["reference"] = os.path.basename(ref)
        res["palette_n"] = pal["n"]
        return res
    if name == "readladder_health":
        return {"ok": True, "version": __version__, "model": "readout_L4.npz", "device": "cpu",
                "modes": ["model: Flu A+B", "colorcard: reference-driven"],
                "path_roots": _allowed_roots(),
                "reads": getattr(r, "calls", 0)}
    raise LookupError(name)


def handle(msg):
    """Return a response dict, or None for notifications."""
    mid = msg.get("id")
    method = msg.get("method")
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": mid, "result": {
            "protocolVersion": PROTOCOL,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": SERVER,
            "instructions": ("ReadLadder reads lateral-flow colour strips from phone photos. "
                             "Scores > 0 mean positive; |score| < 0.35 should be routed to a human. "
                             "Quality flags (wordmark_weak, alignment_weak, blurry, glare) mean the crop is "
                             "unreliable - ask for a closer, sharper, evenly lit photo instead of trusting the call."),
        }}
    if method in ("notifications/initialized", "initialized"):
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": mid, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": mid, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = msg.get("params") or {}
        name = params.get("name")
        try:
            obj = call_tool(name, params.get("arguments") or {})
            return {"jsonrpc": "2.0", "id": mid, "result": _text(obj)}
        except LookupError:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": "unknown tool: %r" % name}}
        except Exception as exc:
            return {"jsonrpc": "2.0", "id": mid,
                    "result": {"content": [{"type": "text", "text": "error: %r" % (exc,)}], "isError": True}}
    if mid is None:
        return None
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "method not found: %s" % method}}


def main():
    """stdio transport: UTF-8 in, UTF-8 out, newline-delimited. Never rely on locale encoding
    (on Windows a redirected pipe defaults to cp936 and corrupts non-ASCII payloads)."""
    fin, fout = sys.stdin.buffer, sys.stdout.buffer
    for raw in fin:
        line = raw.decode("utf-8", "replace").strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        resp = handle(msg)
        if resp is not None:
            fout.write((json.dumps(resp, ensure_ascii=False) + "\n").encode("utf-8"))
            fout.flush()


if __name__ == "__main__":
    main()
