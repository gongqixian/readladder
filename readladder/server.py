# -*- coding: utf-8 -*-
"""Zero-dependency HTTP service: the web platform behind the UI.

Endpoints
---------
GET  /                single-page UI
GET  /api/health      liveness + model info
POST /api/read        {"image": "<data URL or base64>"} or raw image bytes
POST /api/batch       {"images": [{"name": "...", "image": "..."}, ...]}
GET  /samples/<name>  redacted sample photos shipped with the package

Binds to 127.0.0.1 by default: this is a local reading tool, not an internet service.
"""
import os, io, json, time, base64, threading, webbrowser, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np
import cv2

from .core import Readout, __version__
from . import colorcard as cc

PKG = os.path.dirname(os.path.abspath(__file__))
UI = os.path.join(PKG, "ui.html")
SAMPLES = os.path.join(os.path.dirname(PKG), "samples")
MAX_BODY = 40 * 1024 * 1024
STARTED = time.time()
STATE = {"reads": 0, "errors": 0}
_LOCK = threading.Lock()
_READER = None
REFERENCES = {}
REF_TTL_S = 6 * 3600


def _decode_image(image):
    """data URL / base64 / raw bytes -> BGR ndarray."""
    if isinstance(image, bytes):
        buf = image
    else:
        if isinstance(image, str) and image.startswith("data:"):
            image = image.split(",", 1)[-1]
        buf = base64.b64decode(image)
    return cv2.imdecode(np.frombuffer(buf, np.uint8), cv2.IMREAD_COLOR)


def _store_reference(pal, filename=""):
    rid = uuid.uuid4().hex[:12]
    pal = cc.normalize_palette(pal)
    pal["id"] = rid
    pal["filename"] = filename
    pal["created"] = int(time.time())
    REFERENCES[rid] = pal
    return pal


def reader():
    global _READER
    if _READER is None:
        _READER = Readout()
    return _READER


def _json(handler, obj, code=200):
    body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
    handler.send_response(code)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store")
    handler.end_headers()
    handler.wfile.write(body)


class Handler(BaseHTTPRequestHandler):
    server_version = "ReadLadder/" + __version__
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        if os.environ.get("READLADDER_VERBOSE"):
            BaseHTTPRequestHandler.log_message(self, fmt, *args)

    # ---- GET -------------------------------------------------------------
    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            return self._file(UI, "text/html; charset=utf-8")
        if path == "/api/health":
            return _json(self, {"status": "ok", "version": __version__,
                                "model": "readout_L4.npz", "device": "cpu",
                                "reads": STATE["reads"], "errors": STATE["errors"],
                                "uptime_s": int(time.time() - STARTED),
                                "input": "Flu A+B cassette (validated model) or any colorimetric card (reference-driven)",
                                "output": "A/B positivity + integer grade, or ordinal level from a user reference",
                                "modes": ["model", "colorcard"],
                                "references": len(REFERENCES)})
        if path.startswith("/api/reference/"):
            rid = path.rsplit("/", 1)[-1]
            pal = REFERENCES.get(rid)
            if not pal:
                return _json(self, {"error": "reference_expired"}, 404)
            return _json(self, pal)
        if path == "/favicon.ico":
            self.send_response(204)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if path.startswith("/samples/"):
            name = os.path.basename(path[len("/samples/"):])
            for ext in ("",):
                f = os.path.join(SAMPLES, name)
                if os.path.exists(f):
                    return self._file(f, "image/jpeg")
            return _json(self, {"error": "not_found"}, 404)
        return _json(self, {"error": "not_found", "path": path}, 404)

    def _file(self, path, ctype):
        if not os.path.exists(path):
            return _json(self, {"error": "missing_asset", "path": os.path.basename(path)}, 500)
        with open(path, "rb") as fh:
            data = fh.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    # ---- POST ------------------------------------------------------------
    def do_POST(self):
        path = self.path.split("?")[0]
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return _json(self, {"error": "bad_length"}, 400)
        if n <= 0 or n > MAX_BODY:
            return _json(self, {"error": "body_too_large", "limit_mb": MAX_BODY // 1048576}, 413)
        raw = self.rfile.read(n)
        query = {}
        if "?" in self.path:
            for kv in self.path.split("?", 1)[1].split("&"):
                if "=" in kv:
                    k, v = kv.split("=", 1)
                    query[k] = v
        mode = query.get("mode", "model")
        try:
            if path == "/api/reference":
                return self._reference(raw, query)
            if path == "/api/read":
                return self._read_colorcard(raw, query) if mode == "colorcard" else self._read(raw)
            if path == "/api/batch":
                return self._batch_colorcard(raw, query) if mode == "colorcard" else self._batch(raw)
        except Exception as exc:
            with _LOCK:
                STATE["errors"] += 1
            return _json(self, {"ok": False, "error": "internal", "message": repr(exc)}, 500)
        return _json(self, {"error": "not_found", "path": path}, 404)

    def _read(self, raw):
        ctype = (self.headers.get("Content-Type") or "").lower()
        if ctype.startswith("image/"):
            image = raw
        else:
            payload = json.loads(raw.decode("utf-8"))
            image = payload.get("image") or payload.get("image_base64")
            if not image:
                return _json(self, {"ok": False, "error": "no_image"}, 400)
            if isinstance(image, str) and not image.startswith("data:"):
                image = "data:image/jpeg;base64," + image
        t0 = time.time()
        res = reader().read(image, include_crops=True)
        res["server_ms"] = int((time.time() - t0) * 1000)
        with _LOCK:
            STATE["reads"] += 1
            if not res.get("ok"):
                STATE["errors"] += 1
        return _json(self, res)

    def _reference(self, raw, query=None):
        ctype = (self.headers.get("Content-Type") or "").lower()
        order = (query or {}).get("order", "reading")
        if order not in ("reading", "luma"):
            order = "reading"
        filename = self.headers.get("X-Filename") or ""
        page = int(self.headers.get("X-Page") or 0)
        if ctype.startswith("application/json"):
            payload = json.loads(raw.decode("utf-8"))
            order = payload.get("order", order)
            if payload.get("entries"):
                pal = payload
                pal.setdefault("n", len(pal["entries"]))
                pal.setdefault("mode", "provided")
                return _json(self, _store_reference(pal, filename))
            image = _decode_image(payload.get("image", ""))
        elif ctype.startswith("application/pdf") or raw[:4] == b"%PDF":
            pal = cc.extract_pdf_palette(raw, page=page, order=order)
            if pal.get("entries"):
                pal["source_kind"] = "pdf"
                return _json(self, _store_reference(pal, filename))
            image = cc.render_pdf_page(raw, page=page)
        elif ctype.startswith("image/"):
            image = _decode_image(raw)
        else:
            payload = json.loads(raw.decode("utf-8"))
            image = _decode_image(payload.get("image", ""))
        if image is None:
            return _json(self, {"ok": False, "error": "cannot_decode_reference"}, 400)
        pal = cc.extract_reference(image, order=order)
        if not pal.get("entries"):
            return _json(self, {"ok": False, "error": "no_swatches_found",
                                "detail": pal.get("error"),
                                "hint": pal.get("hint") or "上传色块卡、线条卡或分级试纸；PDF 可直接读矢量色条"}, 422)
        pal["source_kind"] = "pdf" if ctype.startswith("application/pdf") else "image"
        return _json(self, _store_reference(pal, filename))

    def _read_colorcard(self, raw, query):
        rid = query.get("ref", "")
        pal = REFERENCES.get(rid)
        if not pal:
            return _json(self, {"ok": False, "error": "unknown_or_expired_reference", "ref": rid}, 400)
        ctype = (self.headers.get("Content-Type") or "").lower()
        if ctype.startswith("image/"):
            image = _decode_image(raw)
        else:
            payload = json.loads(raw.decode("utf-8"))
            image = _decode_image(payload.get("image") or "")
        if image is None:
            return _json(self, {"ok": False, "error": "cannot_decode_image"}, 400)
        t0 = time.time()
        res = cc.read_card(image, pal)
        res["ms"] = int((time.time() - t0) * 1000)
        res["reference_id"] = rid
        with _LOCK:
            STATE["reads"] += 1
            if not res.get("ok"):
                STATE["errors"] += 1
        return _json(self, res)

    def _batch_colorcard(self, raw, query):
        rid = query.get("ref", "")
        pal = REFERENCES.get(rid)
        if not pal:
            return _json(self, {"ok": False, "error": "unknown_or_expired_reference"}, 400)
        payload = json.loads(raw.decode("utf-8"))
        out = []
        for i, it in enumerate((payload.get("images") or [])[:200]):
            img = _decode_image(it.get("image", ""))
            if img is None:
                res = {"ok": False, "reason": "cannot_decode"}
            else:
                res = cc.read_card(img, pal)
            res["name"] = it.get("name") or ("item_%d" % i)
            out.append(res)
            with _LOCK:
                STATE["reads"] += 1
        return _json(self, {"ok": True, "count": len(out), "results": out})

    def _batch(self, raw):
        payload = json.loads(raw.decode("utf-8"))
        items = payload.get("images") or []
        r = reader()
        out = []
        for i, it in enumerate(items[:200]):
            name = it.get("name") or ("item_%d" % i)
            try:
                img = it.get("image", "")
                if isinstance(img, str) and img and not img.startswith("data:"):
                    img = "data:image/jpeg;base64," + img
                res = r.read(img, include_crops=bool(payload.get("crops", False)))
            except Exception as exc:
                res = {"ok": False, "reason": "exception", "message": repr(exc)}
            res["name"] = name
            out.append(res)
            with _LOCK:
                STATE["reads"] += 1
        return _json(self, {"ok": True, "count": len(out), "results": out})


def serve(host="127.0.0.1", port=8770, open_browser=False):
    httpd = ThreadingHTTPServer((host, port), Handler)
    url = "http://%s:%d" % (host if host != "0.0.0.0" else "127.0.0.1", port)
    print("ReadLadder %s serving on %s" % (__version__, url), flush=True)
    if host == "0.0.0.0":
        import socket
        try:
            lan = socket.gethostbyname(socket.gethostname())
            print("  LAN: http://%s:%d  (anyone on this network can open it)" % (lan, port), flush=True)
        except Exception:
            pass
    print("  POST /api/read   GET /api/health   UI at /", flush=True)
    if open_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        httpd.server_close()


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8770)
    ap.add_argument("--open", action="store_true")
    a = ap.parse_args()
    serve(a.host, a.port, a.open)
