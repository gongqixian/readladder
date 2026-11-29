# -*- coding: utf-8 -*-
"""HTTP test: start the platform on an ephemeral port, hit health and /api/read."""
import os, sys, json, base64, threading, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, PKG)
from readladder.server import serve, ThreadingHTTPServer, Handler

PORT = 8793

def post(url, obj):
    data = json.dumps(obj).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())

def main():
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    time.sleep(0.5)
    health = json.loads(urllib.request.urlopen("http://127.0.0.1:%d/api/health" % PORT, timeout=20).read())
    assert health["status"] == "ok"
    img = open(os.path.join(PKG, "samples", "sample_01.jpg"), "rb").read()
    b64 = "data:image/jpeg;base64," + base64.b64encode(img).decode()
    res = post("http://127.0.0.1:%d/api/read" % PORT, {"image": b64})
    print("health:", health["version"], health["model"])
    print("read  :", res["summary"], {g: res["verdict"][g]["score"] for g in ("A", "B")}, res["ms"], "ms")
    assert res["ok"] and res["verdict"]["A"]["positive"] is True
    ui = urllib.request.urlopen("http://127.0.0.1:%d/" % PORT, timeout=20).read().decode()
    assert "ReadLadder" in ui and "/api/read" in ui
    httpd.shutdown()
    print("http: PASS")
    return 0

if __name__ == "__main__":
    sys.exit(main())
