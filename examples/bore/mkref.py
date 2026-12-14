#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
examples/bore/mkref.py — 从参考三视图重建「干净的裁判掩膜」

为什么重做：旧 ref_剪影_*.png 用「亮度>85」阈值取掩膜，把提梁弧内包住的白底
一起算成了器身（对读_正 里那块朱红大饼），这才是 v4「正视 IoU 0.657」偏低的主因。
本件是暖灰釉、背景中性白：器身 R-B≈12~15，背景 R-B=0。用色差取掩膜，一次干净。

产出（examples/bore/ref/）
  ref_正.png / ref_侧.png / ref_俯.png —— 已归一到 kit 对读帧的二值掩膜
  ref_frames.json —— 归一化参数（供 trace 与复核）
帧：正视 760×900（1U=47.6px，体心 x=380，底边 y=860）；俯视 640×640（1U=47.6px，体心 (320,320)）
"""
from __future__ import annotations

import json
import os

import numpy as np
from PIL import Image
from scipy import ndimage

SRC = "/home/user/.doubao/agent_mode/workspace/.sessions/38459344203890434/attachments/attachment_1797121533_0"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "ref")
UPX = 47.6
BODY_PX = 476.0   # 参考件体宽（像素），= 10U
FRAME_F = (760, 900)
FRAME_T = (640, 640)


def comps():
    a = np.asarray(Image.open(SRC).convert("RGB")).astype(float)
    rb = a[:, :, 0] - a[:, :, 2]
    m = ndimage.binary_closing(rb > 4, np.ones((3, 3)))
    lab, n = ndimage.label(m)
    sz = ndimage.sum(m, lab, range(1, n + 1))
    idx = np.argsort(-sz)[:3]
    out = []
    for i in idx:
        mm = lab == (i + 1)
        ys, xs = np.nonzero(mm)
        out.append((mm, xs.min(), xs.max(), ys.min(), ys.max()))
    return out


def to_canvas(mm, x0, x1, y0, y1, base_row, cx, canvas, scale_ratio=1.0, yaxis_up=True):
    W, H = canvas
    out = np.zeros((H, W), bool)
    sub = mm[y0:y1 + 1, x0:x1 + 1]
    ys, xs = np.nonzero(sub)
    k = 10.0 * UPX / BODY_PX * scale_ratio        # 参考像素 → 画布像素
    px = np.round((xs + x0 - cx) * k + W / 2).astype(int)
    if yaxis_up:
        py = np.round(base_row - (y1 - (y0 + ys)) * k).astype(int)
    else:
        cy = (y0 + y1) / 2
        py = np.round((y0 + ys - cy) * k + H / 2).astype(int)
    ok = (px >= 0) & (px < W) & (py >= 0) & (py < H)
    out[py[ok], px[ok]] = True
    out = ndimage.binary_closing(out, np.ones((3, 3)))
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    cs = comps()
    # 按 x 位置分：正视(左) / 俯视(下) / 侧视(右)
    front = next(c for c in cs if c[3] < 700 and c[1] < 760)
    side = next(c for c in cs if c[3] < 700 and c[1] > 800)
    top = next(c for c in cs if c[3] > 850)

    # 体宽：取下半身（去壶流）最大宽度行
    mm, x0, x1, y0, y1 = front
    rows = range(int(y1 - 0.26 * BODY_PX), int(y1 - 0.06 * BODY_PX))
    best = 0
    for r in rows:
        xs = np.nonzero(mm[r, :])[0]
        if len(xs):
            best = max(best, xs.max() - xs.min())
    body_w = best
    # 体心：在体宽最宽行上取中点
    for r in rows:
        xs = np.nonzero(mm[r, :])[0]
        if len(xs) and xs.max() - xs.min() == best:
            cx_img = (xs.min() + xs.max()) / 2
            break
    # 底边：最低行
    ys_all = np.nonzero(mm.any(1))[0]
    base = ys_all.max()

    F = to_canvas(mm, x0, x1, y0, y1, FRAME_F[1] - 40, cx_img, FRAME_F)
    Image.fromarray((F * 255).astype(np.uint8)).save(os.path.join(OUT, "ref_正.png"))

    mm2, sx0, sx1, sy0, sy1 = side
    S = to_canvas(mm2, sx0, sx1, sy0, sy1, FRAME_F[1] - 40, (sx0 + sx1) / 2, FRAME_F)
    Image.fromarray((S * 255).astype(np.uint8)).save(os.path.join(OUT, "ref_侧.png"))

    mm3, tx0, tx1, ty0, ty1 = top
    # 俯视：体心取「上边那条横线」中点 —— 用整体 bbox 的左缘 + 半个体宽
    T = to_canvas(mm3, tx0, tx1, ty0, ty1, 0, tx0 + body_w / 2, FRAME_T, yaxis_up=False)
    Image.fromarray((T * 255).astype(np.uint8)).save(os.path.join(OUT, "ref_俯.png"))

    meta = {"src": os.path.basename(SRC), "body_px": int(body_w), "U_px": float(body_w) / 10.0,
            "front_bbox": [int(x0), int(x1), int(y0), int(y1)], "front_cx": float(cx_img),
            "front_base_row": int(base), "top_bbox": [int(tx0), int(tx1), int(ty0), int(ty1)],
            "frame_front": FRAME_F, "frame_top": FRAME_T,
            "area_front": int(F.sum()), "area_top": int(T.sum())}
    json.dump(meta, open(os.path.join(OUT, "ref_frames.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(json.dumps(meta, ensure_ascii=False))


if __name__ == "__main__":
    main()