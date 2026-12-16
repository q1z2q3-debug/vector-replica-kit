#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""examples/bore/part_view.py —— 只看「耳-梁」连接处的局部三视大图，不做 IoU。

用法
  python3 examples/bore/part_view.py out.png            # 默认只看 耳+梁
  python3 examples/bore/part_view.py out.png 耳 梁 身筒

为什么要它：全器渲染里这块只有巴掌大，耳孔里到底穿没穿过去、是环还是销，
在大图里读不出来；判断连接处只能用"只留这两件、再把框裁到孔附近"的看法。
"""
import importlib.util
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "src"))
import render_ortho as R  # noqa: E402

KEEP = sys.argv[2:] or ["耳", "梁"]
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "part.png")

d = json.load(open(os.path.join(HERE, "bore_model.json"), encoding="utf-8"))
V, F, C = [], [], []
for g in d["groups"]:
    if g["name"] not in KEEP:
        continue
    o = len(V)
    V.extend(g["V"])
    F.extend([(a + o, b + o, c + o) for a, b, c in g["F"]])
    col = g.get("color", "#cccccc").lstrip("#")
    C.extend([[int(col[i:i + 2], 16) for i in (0, 2, 4)]] * len(g["F"]))
V = np.array(V, dtype=float); F = np.array(F, dtype=np.int64)
C = np.array(C, dtype=float)

# 裁窗：只留 x>0 那侧耳朵附近（另一侧对称，看一个就够）
m = V[:, 0] > 0.6
Vs = V[m]
cx = (Vs[:, 0].min() + Vs[:, 0].max()) / 2
cy = (Vs[:, 1].min() + Vs[:, 1].max()) / 2
span = max(Vs[:, 1].max() - Vs[:, 1].min(), 1e-6)

W, H = 620, 700
panels = [("正對 +x（看孔正圓）", -np.pi / 2, 0.0),
          ("斜 35°（看穿出）", -np.pi / 2 + 0.62, 0.18),
          ("正 視 +z", 0.0, 0.0),
          ("俯 60°", -np.pi / 4, 1.05)]
imgs = []
for title, yaw, pitch in panels:
    Rm = R.camera(yaw, pitch)
    img = R.render(V, F, C, Rm, W, H, scale=H * 0.86 / span, center=(cx, cy))
    im = img.copy()
    dr = ImageDraw.Draw(im)
    dr.text((12, 10), title, fill=(30, 34, 40))
    imgs.append(im)

sheet = Image.new("RGB", (W * len(imgs), H), (250, 249, 246))
for i, im in enumerate(imgs):
    sheet.paste(im, (i * W, 0))
sheet.save(OUT)
print("ok", OUT, sheet.size)