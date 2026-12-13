#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成「AI 象层 vs 3D 线框」纯对照图（代码自绘，精确数据不交给生图）。"""
from __future__ import annotations

import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d       # noqa: E402
import ai_art       # noqa: E402
import fusion_3d    # noqa: E402

FONT = "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"


def build(out: str) -> str:
    import json
    reg = os.path.join(ROOT, "examples/wire3d/registry.json")
    models = wire3d.build_all(reg)
    m = next(x for x in models if x["key"] == "meiping")
    V = np.array(m["verts"], dtype=float).reshape(m["sample_rows"], m["seg"], 3)
    tv = wire3d.project_triview(V, 1)
    _, bone = wire3d.edges_from_vertices(V, 1)

    with Image.open(os.path.join(fusion_3d.ASSETS,
                                 "成器象层_梅瓶_gen4.png")) as im:
        left = Image.fromarray(ai_art.remove_watermark(
            np.asarray(im.convert("RGB")).copy()), "RGB")

    W, H = 1080, 800
    pad, gap, head = 22, 18, 62
    cw, ch = (W - pad * 2 - gap) // 2, H - head - 82
    out_im = Image.new("RGB", (W, H), (245, 246, 243))
    d = ImageDraw.Draw(out_im)
    f = ImageFont.truetype(FONT, 19)
    fs = ImageFont.truetype(FONT, 13)
    d.text((pad, 12), "v2.9 · AI 成器象层（象）  ⇄  单一 3D 模型正视线框（形没漂）",
           fill=(32, 36, 42), font=f)

    # 左：AI 象层
    t = left.copy()
    t.thumbnail((cw - 10, ch - 10), Image.LANCZOS)
    x0, y0 = pad, head
    d.rectangle([x0, y0, x0 + cw, y0 + ch], fill=(255, 255, 255),
                outline=(227, 230, 224))
    out_im.paste(t, (x0 + (cw - t.width) // 2, y0 + (ch - t.height) // 2))

    # 右：同一模型正视线框
    x1 = x0 + cw + gap
    d.rectangle([x1, y0, x1 + cw, y0 + ch], fill=(255, 255, 255),
                outline=(227, 230, 224))
    segs = list(tv["front"]) + [(a[0], -a[1], b[0], -b[1])
                                for a, b in bone]
    xs = [q for s in segs for q in (s[0], s[2])]
    ys = [q for s in segs for q in (s[1], s[3])]
    sc = min((cw - 46) / max(max(xs) - min(xs), 1),
             (ch - 46) / max(max(ys) - min(ys), 1))
    mx, my = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    cx, cy = x1 + cw / 2, y0 + ch / 2
    for dash in range(0, ch, 22):
        d.line([(cx, y0 + dash), (cx, y0 + min(dash + 11, ch))],
               fill=(201, 79, 61), width=1)
    for dash in range(0, cw, 22):
        d.line([(x1 + dash, cy), (x1 + min(dash + 11, cw), cy)],
               fill=(201, 79, 61), width=1)
    for i, (x1_, y1_, x2_, y2_) in enumerate(segs):
        col = (155, 162, 174) if i < len(tv["front"]) else (43, 48, 56)
        w = 1 if i < len(tv["front"]) else 2
        d.line([(cx + (x1_ - mx) * sc, cy + (y1_ - my) * sc),
                (cx + (x2_ - mx) * sc, cy + (y2_ - my) * sc)],
               fill=col, width=w)

    d.text((x0 + 8, y0 - 20), "左：AI 成器渲染 · 生成推断，仅证「象」",
           fill=(34, 38, 44), font=fs)
    d.text((x1 + 8, y0 - 20), "右：梅瓶 35 点剖面 · 同一顶点集证「形没漂」",
           fill=(34, 38, 44), font=fs)
    d.text((pad, H - 66), "进入 ⑥ 象层对照档自动对齐器型；象层不参与任何几何计算，材质相只改视觉层。",
           fill=(107, 114, 128), font=fs)
    d.text((pad, H - 46), "仓库口径：渲染图证象，线框图证形没漂 ｜ 4 母本上器 · 5 材质相实时切 · gen4 层界 5 条分带环",
           fill=(59, 110, 168), font=fs)
    d.text((pad, H - 26), "AI 图非实测、非真迹；平台标记由展示层遮罩，原始冻结图留证 ｜ 单文件零外链、断网可开",
           fill=(192, 57, 43), font=fs)
    out_im.save(out)
    return out


if __name__ == "__main__":
    p = build(os.path.join(ROOT, "out/fusion/象层与线框_对照.png"))
    print("wrote", p, os.path.getsize(p) // 1024, "KB")
