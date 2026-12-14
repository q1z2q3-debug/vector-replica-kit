#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
examples/bore/make_sheet.py —— 四格交付板：参考正视 / 模型正视 / 同机位对读 / 转 30° 实体

为什么单立一个脚本：此前每次交付板都是临时拼的，图和数对不上。这里把
「参考实拍 — 反解机位同机位渲染 — 掩膜对读 — 换角度实体」四件事固化成一张板，
板头直接印当前三分（正视 / 嘴专区 / 俯视），日期与版本号从参数取。

用法：python3 examples/bore/make_sheet.py v4.14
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
import fitcam as FC  # noqa: E402

OUT = os.path.join(ROOT, "out", "bore")
FONT_B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
FONT_R = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
W, H = 760, 900


def fnt(path, sz):
    try:
        return ImageFont.truetype(path, sz)
    except Exception:
        return None


def solid(v, f, c, cam, w=W, h=H, bg=(250, 249, 246)):
    """单色实体渲染（比 mask 多一层明暗，肉眼能读形）"""
    V = v @ np.array([[math.cos(cam[0]), 0, -math.sin(cam[0])],
                      [0, 1, 0],
                      [math.sin(cam[0]), 0, math.cos(cam[0])]]).T
    return RO.render(v, f, c, cam, w, h, smooth=True, bg=bg)


def main():
    ver = sys.argv[1] if len(sys.argv) > 1 else "v4.14"
    d, V, F = FC.load_model()
    cam = json.load(open(os.path.join(OUT, "fitcam.json"), encoding="utf-8"))

    # 参考正视（切到整器）
    ref_raw = FC.ref_front_mask()
    ys, xs = np.nonzero(ref_raw)
    sub = ref_raw[ys.min():ys.max() + 1, :]
    ref_img = np.asarray(Image.open(FC.SRC).convert("RGB"))[ys.min():ys.max() + 1, 40:760]
    ref_img = Image.fromarray(ref_img)

    # 模型正视（同机位）
    C = np.full((len(F), 3), 226.0)
    mod_img = RO.render(V, F, C, RO.camera(cam["yaw"], cam["pitch"]),
                        W, H, smooth=True, bg=(250, 249, 246))
    # 转 30°/抬 20° 实体
    turn_img = RO.render(V, F, C, RO.camera(0.52, 0.34), W, H, smooth=True,
                         bg=(250, 249, 246))

    # 对读掩膜
    ref, _ = FC.norm_ref(ref_raw)
    m = RO.mask_view(V, F, cam["yaw"], cam["pitch"], dist=cam["dist"], fov=cam["fov"], w=W, h=H)
    got, _ = FC.norm_model(m)
    ov = np.full((H, W, 3), 250, np.uint8)
    ov[ref] = [214, 90, 74]
    ov[got] = [58, 110, 168]
    ov[ref & got] = [70, 72, 68]
    ov_img = Image.fromarray(ov)

    scores = {}
    for k, p in (("front", os.path.join(OUT, "front_iou.json")),
                 ("spout", os.path.join(OUT, "spout_iou.json")),
                 ("top", os.path.join(OUT, "topview_iou.json"))):
        try:
            j = json.load(open(p, encoding="utf-8"))
            scores[k] = {"IoU": j.get("iou", j.get("IoU"))}
        except Exception:
            scores[k] = {}

    def sc(k, key="IoU"):
        v = scores.get(k, {}).get(key)
        return f"{v:.4f}" if isinstance(v, (int, float)) else "—"

    pad, head = 18, 74
    board = Image.new("RGB", (W * 2 + pad * 3, H * 2 + head + pad * 3 + 52), (247, 246, 242))
    dr = ImageDraw.Draw(board)
    dr.text((pad + 4, 16), f"般若自在燒壺 · 提梁方圓版 —— {ver} 交付板", fill=(28, 30, 34), font=fnt(FONT_B, 30))
    dr.text((pad + 6, 50),
            "正视 IoU %s ｜ 嘴专区 %s ｜ 俯视剪影 %s ｜ 1U = 12 mm ｜ 单文件零外链"
            % (sc("front"), sc("spout"), sc("top")), fill=(96, 100, 108), font=fnt(FONT_R, 18))

    tiles = [("参考 · 正视（原图）", ref_img), ("模型 · 同机位正视", mod_img),
             ("对读 · 朱参考 青模型 墨重合", ov_img), ("模型 · 转 30° 抬 20°", turn_img)]
    for i, (cap, im) in enumerate(tiles):
        r, c = divmod(i, 2)
        x = pad + c * (W + pad)
        y = head + r * (H + pad + 26)
        board.paste(im.resize((W, H)), (x, y))
        dr.rectangle([x, y, x + W - 1, y + H - 1], outline=(226, 224, 218))
        dr.text((x + 2, y + H + 5), cap, fill=(70, 74, 80), font=fnt(FONT_R, 17))
    p = os.path.join(OUT, f"交付_{ver.replace('.', '')}.png")
    board.save(p)
    print(json.dumps({"path": p, "bytes": os.path.getsize(p),
                      "front": sc("front"), "spout": sc("spout"), "top": sc("top")},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()