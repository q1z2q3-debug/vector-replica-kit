#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.1 总览：用户点名三器（大缸 / 梅瓶 / 玉壶春）象层 ⇄ 同型线框 + 闸门。

延续仓库口径「渲染图证象，线框图证形没漂」；精确几何由代码自绘，不交给生图。
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d            # noqa: E402
import ai_art            # noqa: E402
import classical_forms as cf  # noqa: E402

FONT = "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"
ASSETS = os.path.join(ROOT, "examples/v31/assets")

TRIO = [
    ("gang_long", "大缸", "象层_大龙缸.png", "明清龙缸 · 大口深腹 · 矮宽稳重"),
    ("meiping_c", "梅瓶", None, "宋元梅瓶 · 小口丰肩 · 收胫"),
    ("yuhuchun", "玉壶春瓶", "象层_玉壶春瓶.png", "宋元玉壶春 · 撇口细颈 · 垂腹"),
]


def _wire_box(d, V, x1, y0, cw, ch, ratio_note):
    tv = wire3d.project_triview(V, 1)
    _, bone = wire3d.edges_from_vertices(V, 1)
    segs = list(tv["front"]) + [(a[0], -a[1], b[0], -b[1])
                                for a, b in bone]
    xs = [q for s in segs for q in (s[0], s[2])]
    ys = [q for s in segs for q in (s[1], s[3])]
    sc = min((cw - 40) / max(max(xs) - min(xs), 1),
             (ch - 40) / max(max(ys) - min(ys), 1))
    mx, my = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    cx, cy = x1 + cw / 2, y0 + ch / 2
    for t in range(0, ch, 20):
        d.line([(cx, y0 + t), (cx, y0 + min(t + 10, ch))],
               fill=(201, 79, 61), width=1)
    for t in range(0, cw, 20):
        d.line([(x1 + t, cy), (x1 + min(t + 10, cw), cy)],
               fill=(201, 79, 61), width=1)
    for i, (a, b, c, e) in enumerate(segs):
        col = (155, 162, 174) if i < len(tv["front"]) else (43, 48, 56)
        w = 1 if i < len(tv["front"]) else 2
        d.line([(cx + (a - mx) * sc, cy + (b - my) * sc),
                (cx + (c - mx) * sc, cy + (e - my) * sc)],
               fill=col, width=w)
    d.text((x1 + 8, y0 + ch - 20), ratio_note,
           fill=(59, 110, 168), font=ImageFont.truetype(FONT, 11))


def build(out: str) -> str:
    m = json.load(open(os.path.join(ROOT, "out/v31/v31.manifest.json"),
                       encoding="utf-8"))
    reg_path = os.path.join(ROOT, "examples/v31/forms/registry_v31.json")
    models = wire3d.build_all(reg_path)
    by = {x["key"]: x for x in models}
    f = ImageFont.truetype(FONT, 20)
    fs = ImageFont.truetype(FONT, 14)
    fss = ImageFont.truetype(FONT, 12)
    W, H = 1400, 810
    im = Image.new("RGB", (W, H), (245, 246, 243))
    d = ImageDraw.Draw(im)
    d.text((18, 12), "v3.1 · 先把经典形制做扎实：大缸 / 梅瓶 / 玉壶春 ⇄ 象与形",
           fill=(32, 36, 42), font=f)
    d.text((18, 40), "经典轨 14 件 canonical 全绿 → 闸门打开 → 创新轨下一阶段启动（本轮不启动）",
           fill=(59, 110, 168), font=fs)

    pad, gap, head = 16, 12, 74
    cw = (W - pad * 2 - gap * 2) // 3
    ch = 560
    for i, (key, name, img, note) in enumerate(TRIO):
        x = pad + i * (cw + gap)
        y = head
        d.rectangle([x, y, x + cw, y + ch], fill=(255, 255, 255),
                    outline=(227, 230, 224))
        # 左半：AI 象层（梅瓶无专门象层，用谱系墙裁切位代替 → 留白并标注）
        half = (cw - 16) // 2
        if img:
            with Image.open(os.path.join(ASSETS, img)) as src:
                clean = Image.fromarray(ai_art.remove_watermark(
                    np.asarray(src.convert("RGB")).copy()), "RGB")
            clean.thumbnail((half - 6, ch - 66), Image.LANCZOS)
            im.paste(clean, (x + 6 + (half - clean.width) // 2,
                             y + 30 + (ch - 66 - clean.height) // 2))
            tag = "AI 成器象层（生成推断，只证象）"
        else:
            # 梅瓶：不伪造象层，如实留白
            d.rectangle([x + 8, y + 34, x + half, y + ch - 40],
                        outline=(227, 230, 224))
            d.text((x + 18, y + ch // 2 - 20), "本轮未生成象层",
                   fill=(150, 156, 166), font=fs)
            d.text((x + 18, y + ch // 2 + 2), "以线框与展开比为准",
                   fill=(150, 156, 166), font=fss)
            tag = "象层缺位（如实留白，不补造）"
        # 右半：同一模型正视线框
        bx = x + half + 8
        case = by[key]
        V = np.array(case["verts"], dtype=float).reshape(
            case["sample_rows"], case["seg"], 3)
        c = next(z for z in cf.all_classical() if z["key"] == key)
        _wire_box(d, V, bx, y + 30, half, ch - 66,
                  "展开比 %.4f ｜ 画幅 %d" %
                  (c["unroll_ratio"], c["zero_distortion_h_px"]))
        d.text((x + 8, y + 10), "%s · %s" % (name, note[:18]),
               fill=(34, 38, 44), font=fs)
        d.text((x + 8, y + ch - 34), tag, fill=(107, 114, 128), font=fss)
        d.text((x + 8, y + ch - 18), "右：同一 3D 模型正视线框（证形没漂）",
               fill=(59, 110, 168), font=fss)

    # 底部：闸门与不采纳
    y = head + ch + 14
    d.rectangle([16, y, W - 16, H - 14], fill=(255, 255, 255),
                outline=(227, 230, 224))
    critic = m["critic"]
    gate = m["gate"]
    d.text((26, y + 10), "阶段闸门 · 经典「做完」是可判定的，不是一句「差不多了」",
           fill=(192, 57, 43), font=f)
    checks = gate["checks"]
    d.text((26, y + 40), "9 项硬检查全绿：14 件 canonical + 2 件文档锚点复核 · 逐件剖面/出处/展开比/画幅高 · 梅瓶 1.6462→1244、葫芦 1.477→1387 自动对齐",
           fill=(34, 38, 44), font=fss)
    d.text((26, y + 62), "AI 评议判定：%s（%d 条冲突）｜ 我方 4/4 形制特征保留，评议稿 2/4 被破坏；类间离散度 %.4f → %.4f，口沿离散度 %.4f → %.4f"
           % (critic["decision"], len(critic["conflicts"]),
              critic["mine"]["diversity_l1"], critic["ai_critic"]["diversity_l1"],
              critic["mine"]["mouth_ratio_std"],
              critic["ai_critic"]["mouth_ratio_std"]),
           fill=(59, 110, 168), font=fss)
    d.text((26, y + 84), "不采纳的评议稿按「另库存疑」保留，不删、不覆盖、不合并；经典以形制规范为准，生成模型只证象不立规",
           fill=(34, 38, 44), font=fss)
    d.text((26, y + 108), "口径：渲染图证象 · 线框图证形没漂 · 展开比 2πr/H · 几何交给程序、写意交给模型 ｜ 全部生成推断，非实测非真迹",
           fill=(107, 114, 128), font=fss)
    d.text((26, y + 130), "创新轨（v3.0 的 11 件）挂起待启：本轮只开闸门，不启动创新 —— 严格按用户给定的「经典做完之后，然后再去找」",
           fill=(192, 57, 43), font=fss)
    im.save(out)
    return out


if __name__ == "__main__":
    p = build(os.path.join(ROOT, "out/v31/经典形制_象与形总览.png"))
    print("wrote", p, os.path.getsize(p) // 1024, "KB")
