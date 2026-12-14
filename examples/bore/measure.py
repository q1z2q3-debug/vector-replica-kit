#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
examples/bore/measure.py — 以参考掩膜为裁判的复刻测量（kit 口径：audit by mask）

判据（形制规格_v5 §0）：正视 IoU ≥0.96 · 俯视 ≥0.95 · 26 项 landmark ≤0.05U
输出：out/bore/measure.json、对读_正.png、对读_俯.png

与 zhiqi-shangxiang/cases/bore/源/对读.py 同帧同尺，数字可直接对比：
  正视帧 760×900，1U=47.6px，底边 y=860，体心 x=380
  俯视帧 640×640，1U=50.5px，中心 (320,320)
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
REFDIR = "/home/user/Doubao/chats/38459344203890434/zhiqi-shangxiang/cases/bore/源"
OUT = os.path.join(ROOT, "out", "bore")

UPX = 47.6
FRONT = (760, 900)
BASE_ROW = 860
CX = 380
TOPPX = 50.5
TOPC = (640, 640)


def load(path):
    d = json.load(open(path, encoding="utf-8"))
    V, F = [], []
    for g in d["groups"]:
        o = len(V)
        V.extend(g["V"])
        F.extend([(a + o, b + o, c + o) for a, b, c in g["F"]])
    return d, np.array(V, float), np.array(F, int)


def mask_front(V, F, w=FRONT[0], h=FRONT[1]):
    im = Image.new("1", (w, h), 0)
    dr = ImageDraw.Draw(im)
    P = np.stack([CX + V[:, 0] * UPX, BASE_ROW - V[:, 1] * UPX], 1)
    for f in F:
        dr.polygon([tuple(P[i]) for i in f], fill=1)
    return np.array(im, bool)


def mask_top(V, F):
    w, h = TOPC
    im = Image.new("1", (w, h), 0)
    dr = ImageDraw.Draw(im)
    P = np.stack([w / 2 + V[:, 0] * TOPPX, h / 2 + V[:, 2] * TOPPX], 1)
    for f in F:
        dr.polygon([tuple(P[i]) for i in f], fill=1)
    return np.array(im, bool)


def ref_front():
    p = os.path.join(REFDIR, "ref_剪影_正.png")
    a = np.array(Image.open(p).convert("L")) > 127
    rl, rr, rb = 144, 620, 684
    s = (rr - rl) / 10.0
    out = np.zeros((FRONT[1], FRONT[0]), bool)
    ys, xs = np.nonzero(a)
    y0, y1 = ys.min(), ys.max()
    cx = (rl + rr) / 2
    sub = a[y0:y1 + 1, :]
    # 逐像素重映射（保持参考原分辨率，避免二次采样损失）
    cols = np.arange(a.shape[1])
    Xs = np.round((cols - cx) * (UPX / s) + CX).astype(int)
    for r in range(y0, y1 + 1):
        yy = int(round((r - rb) * (UPX / s) + BASE_ROW))
        if not (0 <= yy < FRONT[1]):
            continue
        xs_row = cols[a[r]]
        if len(xs_row) == 0:
            continue
        xx = np.round((xs_row - cx) * (UPX / s) + CX).astype(int)
        ok = (xx >= 0) & (xx < FRONT[0])
        out[yy, xx[ok]] = True
    return out


def ref_top():
    p = os.path.join(REFDIR, "ref_剪影_俯.png")
    a = np.array(Image.open(p).convert("L")) > 127
    rtop = a[905:1366, 498:1004]
    hh, ww = rtop.shape
    refw, refd = 505, 460
    im = Image.fromarray((rtop * 255).astype(np.uint8)).resize((refw, refd), Image.NEAREST)
    sub = np.array(im, bool)
    out = np.zeros((TOPC[1], TOPC[0]), bool)
    X = (TOPC[0] - refw) // 2
    Y = (TOPC[1] - refd) // 2
    out[Y:Y + refd, X:X + refw] = sub
    return out


def iou(a, b):
    u = (a | b).sum()
    return float((a & b).sum() / u) if u else 0.0


def bands(ref, got, names, edges_px):
    out = {}
    for i, nm in enumerate(names):
        y0, y1 = edges_px[i], edges_px[i + 1]
        sl = slice(max(0, y1), min(ref.shape[0], y0))
        out[nm] = round(iou(ref[sl], got[sl]), 4)
    return out


def overlay(ref, got, path, title, w, h):
    img = np.full((h, w, 3), 250, np.uint8)
    img[ref] = [214, 90, 74]
    img[got] = [58, 110, 168]
    img[ref & got] = [70, 72, 68]
    im = Image.fromarray(img)
    dr = ImageDraw.Draw(im)
    try:
        fnt = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 22)
    except Exception:
        fnt = None
    dr.text((16, 12), title, fill=(30, 32, 36), font=fnt)
    im.save(path)


def main():
    model = os.path.join(HERE, "bore_model.json")
    d, V, F = load(model)
    os.makedirs(OUT, exist_ok=True)
    got_f = mask_front(V, F)
    ref_f = ref_front()
    got_t = mask_top(V, F)
    ref_t = ref_top()
    own = d["geo"]

    bands_px = [int(BASE_ROW - 6.176 * UPX), int(BASE_ROW - 7.542 * UPX), int(BASE_ROW - 13.634 * UPX), 0]
    rep = {
        "case": "bore",
        "正视_IoU": round(iou(ref_f, got_f), 4),
        "正视_分段": bands(ref_f, got_f, ["身筒", "肩屋", "梁钮"], bands_px),
        "俯视_IoU": round(iou(ref_t, got_t), 4),
    }
    refL = json.load(open(os.path.join(REFDIR, "ref_基准.json"), encoding="utf-8"))["landmark"]
    rows = []
    for k, v in refL.items():
        if k in own:
            dv = own[k] - v
            rows.append({"项": k, "参考": round(v, 3), "模型": round(own[k], 3),
                         "差": round(dv, 3), "过": abs(dv) <= 0.05})
    rep["landmark"] = rows
    rep["landmark_过"] = "%d/%d" % (sum(r["过"] for r in rows), len(rows))
    rep["landmark_最大差"] = round(max(abs(r["差"]) for r in rows), 3) if rows else None
    json.dump(rep, open(os.path.join(OUT, "measure.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    overlay(ref_f, got_f, os.path.join(OUT, "对读_正.png"),
            "正视 IoU %.3f（朱=参考 青=模型 墨=重合）" % rep["正视_IoU"], *FRONT)
    overlay(ref_t, got_t, os.path.join(OUT, "对读_俯.png"),
            "俯视 IoU %.3f" % rep["俯视_IoU"], *TOPC)
    print(json.dumps({k: rep[k] for k in ("正视_IoU", "正视_分段", "俯视_IoU",
                                          "landmark_过", "landmark_最大差")},
                     ensure_ascii=False, indent=1))
    bad = [r for r in rows if not r["过"]]
    for r in bad[:12]:
        print("  偏差 %-12s 参考 %.3f 模型 %.3f 差 %+.3f" % (r["项"], r["参考"], r["模型"], r["差"]))


if __name__ == "__main__":
    main()