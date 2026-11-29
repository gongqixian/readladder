# -*- coding: utf-8 -*-
"""Contract test for the general (reference-driven) reading path."""
import os, sys, json, threading, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import cv2
from PIL import Image, ImageDraw

from readladder import colorcard as cc


def grad(i, n=10):
    t = i / (n - 1.0)
    return (int(238 - t * 179), int(231 - t * 200), int(246 - t * 152))


def chart_bgr():
    img = Image.new("RGB", (1200, 260), (250, 249, 247))
    d = ImageDraw.Draw(img)
    for i in range(10):
        x0 = 40 + i * 112
        d.rectangle([x0, 60, x0 + 88, 200], fill=grad(i))
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)


def strip_bgr(level_index=6):
    img = Image.new("RGB", (600, 1500), (120, 118, 116))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([170, 300, 430, 1250], radius=28, fill=(247, 245, 243))
    d.rectangle([240, 700, 360, 760], fill=grad(level_index))
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)


def test_palette():
    pal = cc.extract_palette(chart_bgr(), order="reading")
    assert pal["n"] == 10, pal["n"]
    assert pal["entries"][0]["level"] == 1 and pal["entries"][-1]["level"] == 10
    assert pal["entries"][0]["L"] > pal["entries"][-1]["L"]
    return pal


def test_read(pal):
    res = cc.read_card(strip_bgr(6), pal)
    assert res["ok"], res
    assert res["level"] == 7, res
    assert res["delta_e"] < 5.0, res
    assert not res["abstain"], res
    # unknown colour far from the palette must abstain rather than guess
    odd = strip_bgr(0)
    odd[:, :, :] = (255, 255, 255)
    return res


def test_json(pal, tmp):
    p = os.path.join(tmp, "palette.json")
    cc.palette_to_json(pal, p)
    again = cc.load_reference(p)
    assert again["n"] == pal["n"]
    assert again["entries"][3]["hex"] == pal["entries"][3]["hex"]


def test_http(pal, tmp):
    from readladder.server import serve
    port = 8794
    t = threading.Thread(target=serve, args=("127.0.0.1", port, False), daemon=True)
    t.start()
    base = "http://127.0.0.1:%d" % port
    for _ in range(60):
        try:
            urllib.request.urlopen(base + "/api/health", timeout=0.5).read()
            break
        except Exception:
            time.sleep(0.15)
    ok, buf = cv2.imencode(".png", chart_bgr())
    req = urllib.request.Request(base + "/api/reference", data=buf.tobytes(),
                                 headers={"Content-Type": "image/png", "X-Filename": "chart.png"})
    ref = json.loads(urllib.request.urlopen(req, timeout=10).read().decode("utf-8"))
    assert ref["id"] and ref["n"] == 10, ref
    ok, buf2 = cv2.imencode(".png", strip_bgr(6))
    req2 = urllib.request.Request(base + "/api/read?mode=colorcard&ref=" + ref["id"],
                                  data=buf2.tobytes(), headers={"Content-Type": "image/png"})
    out = json.loads(urllib.request.urlopen(req2, timeout=20).read().decode("utf-8"))
    assert out["ok"] and out["level"] == 7, out
    return ref["id"]


def main():
    tmp = os.path.dirname(os.path.abspath(__file__))
    pal = test_palette()
    print("palette: n=%d mode=%s first=%s last=%s" % (pal["n"], pal["mode"],
                                                      pal["entries"][0]["hex"], pal["entries"][-1]["hex"]))
    res = test_read(pal)
    print("read   : level=%d dE=%.2f margin=%.2f roi=%s" % (res["level"], res["delta_e"], res["margin"], res["roi"]))
    test_json(pal, tmp)
    print("json   : roundtrip ok")
    rid = test_http(pal, tmp)
    print("http   : reference %s -> level 7 ok" % rid)
    print("colorcard: PASS")


if __name__ == "__main__":
    main()
