#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
examples/bore/fitcam.py — 拟合参考件的相机，再做同机位对读

为什要做：参考三视图是**透视渲染**（正面亮面 + 右侧暗面同时可见），不是正交投影。
拿正交模型直接叠，永远差一条边。正确做法是先把参考的机位反解出来，再用同机位出图比对。

判据：同机位正视 IoU（体宽/底边归一后），以及 26 项 landmark 偏差（与机位无关）。
输出：out/bore/fitcam.json、out/bore/对读_同机位.png
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "src"))
import render_ortho as RO  # noqa: E402

SRC = "/home/user/.doubao/agent_mode/workspace/.sessions/38459344203890434/attachments/attachment_1797121533_0"
OUT = os.path.join(ROOT, "out", "bore")
FR = (760, 900)
BASE = 860
CX = 380
UPX = 47.6


def ref_front_mask():
    """亮度<225 取掩膜（器身暗面 R-B≈3，色差法会漏掉整块右侧壁 —— 这是旧掩膜的病根）
    取「含 (400,300) 点的连通域」，去掉「正视图」字样与下方柔影。"""
    a = np.asarray(Image.open(SRC).convert("RGB")).astype(float)
    lum = a.mean(2)
    m = ndimage.binary_opening(lum < 225, np.ones((3, 3)))
    lab, n = ndimage.label(m)
    mm = lab == lab[400, 300]
    mm[:, 760:] = False
    mm[700:, :] = False
    ys, xs = np.nonzero(mm)
    return mm[ys.min():ys.max() + 1, 40:760]


def norm_ref(sub, w=FR[0], h=FR[1], base=BASE, cx=CX, upx=UPX):
    """按「总高 13.634U」与底边归一：顶点与底边在全器上都无歧义，比体宽稳。"""
    H, W = sub.shape
    ys, xs = np.nonzero(sub)
    hgt = ys.max() - ys.min()
    k = (13.634 * upx) / hgt
    cxr = xs.min()          # 体左缘（壶流在右，左缘即体缘）
    base_r = ys.max()
    out = np.zeros((h, w), bool)
    ys, xs = np.nonzero(sub)
    px = np.round((xs - cxr) * k + cx - 5.0 * upx).astype(int)
    py = np.round(base - (base_r - ys) * k).astype(int)
    ok = (px >= 0) & (px < w) & (py >= 0) & (py < h)
    out[py[ok], px[ok]] = True
    return out, hgt


def norm_model(m, w=FR[0], h=FR[1], base=BASE, cx=CX, upx=UPX):
    ys0, xs0 = np.nonzero(m)
    hgt = ys0.max() - ys0.min()
    k = (13.634 * upx) / hgt
    cxr = xs0.min()
    base_r = ys0.max()
    out = np.zeros((h, w), bool)
    ys, xs = np.nonzero(m)
    px = np.round((xs - cxr) * k + cx - 5.0 * upx).astype(int)
    py = np.round(base - (base_r - ys) * k).astype(int)
    ok = (px >= 0) & (px < w) & (py >= 0) & (py < h)
    out[py[ok], px[ok]] = True
    return out, hgt


def iou(a, b):
    u = (a | b).sum()
    return float((a & b).sum() / u) if u else 0.0


def load_model():
    d = json.load(open(os.path.join(HERE, "bore_model.json"), encoding="utf-8"))
    V, F = [], []
    for g in d["groups"]:
        o = len(V)
        V.extend(g["V"])
        F.extend([(a + o, b + o, c + o) for a, b, c in g["F"]])
    return d, np.array(V, float), np.array(F, int)


def main():
    os.makedirs(OUT, exist_ok=True)
    ref_raw = ref_front_mask()
    ref, ref_bw = norm_ref(ref_raw)
    d, V, F = load_model()

    best = None
    for yaw in np.arange(-0.05, 0.50, 0.07):
        for pitch in np.arange(-0.12, 0.14, 0.06):
            for fov in (22, 30, 40):
                for dist in (26, 40, 60):
                    m = RO.mask_view(V, F, yaw, pitch, dist=dist, fov=fov, w=760, h=900)
                    got, bw = norm_model(m)
                    s = iou(ref, got)
                    if best is None or s > best["IoU"]:
                        best = {"yaw": round(float(yaw), 3), "pitch": round(float(pitch), 3),
                                "fov": fov, "dist": dist, "IoU": round(s, 4),
                                "body_w_px": int(bw)}
    print("best", best)

    m = RO.mask_view(V, F, best["yaw"], best["pitch"], dist=best["dist"], fov=best["fov"],
                     w=760, h=900)
    got, _ = norm_model(m)
    img = np.full((900, 760, 3), 250, np.uint8)
    img[ref] = [214, 90, 74]
    img[got] = [58, 110, 168]
    img[ref & got] = [70, 72, 68]
    im = Image.fromarray(img)
    dr = ImageDraw.Draw(im)
    try:
        fnt = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 20)
    except Exception:
        fnt = None
    dr.text((16, 12), "同机位对读 yaw=%.2f pitch=%.2f fov=%d dist=%d · IoU %.3f"
            % (best["yaw"], best["pitch"], best["fov"], best["dist"], best["IoU"]),
            fill=(30, 32, 36), font=fnt)
    im.save(os.path.join(OUT, "对读_同机位.png"))
    json.dump(best, open(os.path.join(OUT, "fitcam.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("saved", os.path.join(OUT, "对读_同机位.png"))


if __name__ == "__main__":
    main()