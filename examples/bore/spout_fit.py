#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
examples/bore/spout_fit.py — 壶嘴专区机检

为什么单拎出来：整体 IoU 里壶嘴只占 2% 面积，改对了也不涨分；
但「壶嘴对不对」是形制问题，得单独有一把尺子。

口径：参考掩膜与模型正视都在同一归一化系里（体左缘 x=CX−5U、底边 y=BASE、1U=47.6px），
只在 **x > 5.0U、3.4U < y < 7.2U** 的窗口里算 IoU，并给出逐行左右端偏差。
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)
import render_ortho as RO          # noqa: E402
from contour_fit import ref_mask, norm  # noqa: E402

OUT = os.path.join(ROOT, "out", "bore")
UPX, CX, BASE = 47.6, 380, 860
WIN = (CX + 5.0 * UPX, CX + 7.6 * UPX, BASE - 7.2 * UPX, BASE - 3.4 * UPX)  # x0,x1,y0,y1


def model_mask(model_path):
    d = json.load(open(model_path, encoding="utf-8"))
    V, F = [], []
    for g in d["groups"]:
        o = len(V)
        V += g["V"]
        F += [(a + o, b + o, c + o) for a, b, c in g["F"]]
    V = np.array(V, float)
    F = np.array(F, int)
    C = np.tile(np.array([200.0, 200.0, 200.0]), (len(F), 1))
    img = RO.render(V, F, C, RO.camera(0.0, 0.0), 760, 900, scale=UPX, center=(0.0, 8.610, 0.0),
                    bg=(255, 255, 255))
    a = np.asarray(img.convert("L"))
    return a < 250


def main():
    ref = norm(ref_mask())
    mod = model_mask(os.path.join(HERE, "bore_model.json"))
    x0, x1, y0, y1 = [int(v) for v in WIN]
    R = ref[y0:y1, x0:x1].copy()
    M = mod[y0:y1, x0:x1].copy()
    # 耳环（R=0.66 挂在 x≈4.43/y≈7.06）会伸进 x>5U 的窗口，两侧同扣，免得嘴的分被耳污染
    ex0 = int(CX + 4.90 * UPX) - x0
    ex1 = int(CX + 5.60 * UPX) - x0
    ey0 = int(BASE - 7.95 * UPX) - y0
    ey1 = int(BASE - 6.20 * UPX) - y0
    ex0, ex1 = max(0, ex0), max(0, ex1)
    ey0, ey1 = max(0, ey0), max(0, ey1)
    R[ey0:ey1, ex0:ex1] = False
    M[ey0:ey1, ex0:ex1] = False
    iou = float((R & M).sum() / max(1, (R | M).sum()))
    # 逐行右端
    dev = []
    for i in range(0, y1 - y0, 6):
        r = np.nonzero(R[i])[0]
        m = np.nonzero(M[i])[0]
        if len(r) and len(m):
            dev.append([int(i), int(m.max() - r.max())])
    out = {"win": WIN, "ref_px": int(R.sum()), "model_px": int(M.sum()),
           "spout_IoU": round(iou, 4),
           "row_dev_right_px": dev,
           "mae_right_px": round(float(np.mean([abs(v) for _, v in dev])) if dev else 0, 2)}
    json.dump({"iou": round(out["spout_IoU"], 4), "mae": round(out["mae_right_px"], 2)},
              open(os.path.join(ROOT, "out", "bore", "spout_iou.json"), "w", encoding="utf-8"))
    print(json.dumps(out, ensure_ascii=False))
    return out


if __name__ == "__main__":
    main()