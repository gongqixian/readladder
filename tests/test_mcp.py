# -*- coding: utf-8 -*-
"""MCP protocol test: spawn the server, handshake, list tools, call one tool."""
import os, sys, json, subprocess
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, PKG)
from readladder.card import imwrite_u   # cv2.imwrite silently fails on non-ASCII paths
IMAGE = os.path.join(PKG, "samples", "sample_01.jpg")
CHART = os.path.join(HERE, "_chart.png")

def make_chart():
    """Synthetic 10-level purple ladder, so the generic tool has a reference."""
    h, w, n = 90, 900, 10
    img = np.full((h, w, 3), 250, np.uint8)
    c0, c1 = np.array([246, 231, 238]), np.array([94, 31, 59])   # BGR
    for i in range(n):
        t = i / (n - 1.0)
        col = (c0 * (1 - t) + c1 * t).astype(np.uint8)
        x0 = 20 + i * 86
        cv2.rectangle(img, (x0, 15), (x0 + 70, 75), tuple(int(v) for v in col), -1)
    imwrite_u(CHART, img)

def main():
    env = dict(os.environ)
    env["PYTHONPATH"] = PKG + os.pathsep + env.get("PYTHONPATH", "")
    p = subprocess.Popen([sys.executable, "-m", "readladder.mcp_server"], cwd=PKG,
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         env=env, text=True, encoding="utf-8")
    def rpc(msg):
        p.stdin.write(json.dumps(msg) + "\n")
        p.stdin.flush()
        line = p.stdout.readline()
        return json.loads(line)

    init = rpc({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                           "clientInfo": {"name": "test", "version": "0"}}})
    assert init["result"]["serverInfo"]["name"] == "readladder", init
    p.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n")
    p.stdin.flush()

    tools = rpc({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    names = [t["name"] for t in tools["result"]["tools"]]
    assert "readladder_read_image" in names, names
    assert "readladder_colorcard" in names, names
    assert len(names) == 5, names

    call = rpc({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                "params": {"name": "readladder_read_image", "arguments": {"image_path": IMAGE}}})
    payload = json.loads(call["result"]["content"][0]["text"])
    print("tools:", names)
    print("call :", payload["summary"], {g: payload["verdict"][g]["score"] for g in ("A", "B")})
    assert payload["ok"] and payload["verdict"]["A"]["positive"] is True, payload

    make_chart()
    call = rpc({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                "params": {"name": "readladder_colorcard",
                           "arguments": {"image_path": IMAGE, "reference_path": CHART, "order": "reading"}}})
    cc = json.loads(call["result"]["content"][0]["text"])
    os.remove(CHART)
    print("colorcard:", {k: cc.get(k) for k in ("ok", "level", "palette_n", "delta_e", "abstain")})
    assert cc["ok"] and 1 <= cc["level"] <= cc["palette_n"] and cc["palette_n"] == 10, cc
    p.stdin.close()
    print("mcp: PASS")
    return 0

if __name__ == "__main__":
    sys.exit(main())
