#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.2 总览：创新判据 / gen4 ⇄ AI 评议稿 / 受理裁决 / 两条分歧留档。

精确轮廓代码自绘；AI 评议稿按格裁切并去水印后并列，证「收敛」不靠肉眼。
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import ai_art                # noqa: E402
import innovation_gate as ig  # noqa: E402

FONT = "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"
ASSETS = os.path.join(ROOT, "examples/v32/assets")


def _wire(d, profile, x, y, cw, ch, title, sub):
    d.rectangle([x, y, x + cw, y + ch], fill=(255, 255, 255),
                outline=(227, 230, 224))
    d.text((x + 8, y + 7), title, fill=(34, 38, 44),
           font=ImageFont.truetype(FONT, 13))
    cx, top, bot = x + cw / 2, y + 30, y + ch - 34
    h = bot - top
    rmax = max(r for _, r in profile) or 1
    sc = min((cw - 60) / (2 * rmax), h)
    left = [(cx - r * sc, top + v * h) for v, r in profile]
    right = [(cx + r * sc, top + v * h) for v, r in profile]
    poly = left + right[::-1]
    d.line(poly + [poly[0]], fill=(43, 48, 56), width=2)
    d.line([(cx, y + 24), (cx, y + ch - 30)],
           fill=(201, 79, 61), width=1)
    d.text((x + 8, y + ch - 22), sub, fill=(59, 110, 168),
           font=ImageFont.truetype(FONT, 11))


def build(out: str) -> str:
    m = json.load(open(os.path.join(ROOT, "out/v32/v32.manifest.json"),
                       encoding="utf-8"))
    built = ig.build()
    cases = built["cases"]
    f = ImageFont.truetype(FONT, 20)
    fs = ImageFont.truetype(FONT, 14)
    fss = ImageFont.truetype(FONT, 12)
    W, H = 1400, 810
    im = Image.new("RGB", (W, H), (245, 246, 243))
    d = ImageDraw.Draw(im)
    d.text((18, 12), "v3.2 · 按闸门启动创新轨（用户选 A）：先定判据，再生成，分歧留档",
           fill=(32, 36, 42), font=f)
    d.text((18, 40), "经典 14/14 闸门解锁 → 创新轨已启动 ｜ 11 件习作转在研但 0 件升格 ｜ 不硬造 gen5",
           fill=(59, 110, 168), font=fs)

    # 上排：gen4 四件精确线框
    pad, gap, cw, ch = 16, 10, (W - 32 - 30) // 4, 250
    y0 = 76
    for i, c in enumerate(cases):
        v = c["innovation_verdict"]
        _wire(d, c["profile"], pad + i * (cw + gap), y0, cw, ch,
              c["title"], "L1 %.4f ｜ 越界 %d 维" %
              (v["shape_l1"], len(v["out_of_range"])))

    # 下排：AI 评议稿四格（去水印后裁切）
    with Image.open(os.path.join(ASSETS, "AI评议_gen4.png")) as src:
        clean = Image.fromarray(ai_art.remove_watermark(
            np.asarray(src.convert("RGB")).copy()), "RGB")
    cell_w = clean.width // 4
    y1 = y0 + ch + 34
    d.text((18, y0 + ch + 10), "AI 评议稿（不采纳 · 另库存疑）：4 件被收敛成几乎相同的经典瓶",
           fill=(192, 57, 43), font=fs)
    for i in range(4):
        crop = clean.crop((i * cell_w, 0, (i + 1) * cell_w, clean.height))
        crop.thumbnail((cw - 12, ch - 40), Image.LANCZOS)
        x = pad + i * (cw + gap)
        d.rectangle([x, y1, x + cw, y1 + ch], fill=(255, 255, 255),
                    outline=(227, 230, 224))
        im.paste(crop, (x + (cw - crop.width) // 2,
                        y1 + 26 + (ch - 40 - crop.height) // 2))
        d.text((x + 8, y1 + 7), "评议稿 %d" % (i + 1),
               fill=(107, 114, 128), font=ImageFont.truetype(FONT, 13))
        d.text((x + 8, y1 + ch - 22), "越界 0 维 · 最近经典均为将军罐",
               fill=(150, 156, 166), font=ImageFont.truetype(FONT, 11))

    # 底部数据条
    yb = y1 + ch + 14
    d.rectangle([16, yb, W - 16, H - 14], fill=(255, 255, 255),
                outline=(227, 230, 224))
    div = m["divergence"]
    b = m["criteria"]["bounds"]
    lines = [
        ("五条创新判据（机器可判定）", "#c0392b", 14),
        ("J1 名字不含经典器型名 · J2 形状 L1 ≥ 0.10 · J3 五维特征越界 ≥ 2 维 · J4 经典谱未占结构区 · J5 族内不收敛", "#244a70", 12),
        ("比较前各自按 rmax 归一、只比形状：经典谱 r 按器高归一，v3.0 语法是另一套尺度，绝对 r/H 不混比", "#6b7280", 11),
        ("11 件 v3.0 习作：挂起 → 在研（受理队列）｜ 9 归位经典轨 / 2 另库存疑 / 0 升格｜两仓并排、不覆盖不合并", "#42536b", 12),
        ("gen4：候选池 480 件（4 意图 × 120 抖动，seed 20261212）→ 判据接受 4 件，接受率 0.83%；族内离散度 0.345", "#3b6ea8", 12),
        ("双向提升续跑：v1 自由评议 → v2 我写 4 条数值规则 → v3 我写创新判据（数值直接来自经典谱边界，非拍脑袋）", "#42536b", 12),
        ("分歧① AI 按 v3 判据画的线稿：最大腹径 %.3f 未达 ≥%.2f → 不采纳；分歧② 族内离散度 %.4f → %.4f、越界维度 %d → %d → 不采纳"
         % (div["divergence_1"]["verdict"]["features"]["v_max"],
            b["v_max"][1], div["divergence_2"]["gen4_mean_l1"],
            div["divergence_2"]["ai_mean_l1"],
            div["divergence_2"]["gen4_out_dims_total"],
            div["divergence_2"]["ai_out_dims_total"]), "#c0392b", 12),
        ("两条分歧连同数值证据另库存疑、不删不覆盖不合并；不为了满足「续跑成功」硬造 gen5；不宣称审美提升", "#6b7280", 11),
        ("全部为生成推断剖面，非实测非真迹；AI 象层只证象不立规；36 器型 / 6 母本回流同一可旋转 3D 单文件页、零外链", "#6b7280", 11),
    ]
    yy = yb + 10
    for txt, col, size in lines:
        d.text((26, yy), txt, fill=tuple(int(col[i:i + 2], 16)
                                         for i in (1, 3, 5)),
               font=ImageFont.truetype(FONT, size))
        yy += size + 8
    im.save(out)
    return out


if __name__ == "__main__":
    p = build(os.path.join(ROOT, "out/v32/创新轨_判据与分歧总览.png"))
    print("wrote", p, os.path.getsize(p) // 1024, "KB")
