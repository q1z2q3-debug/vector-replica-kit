#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.9 总览：6 件代表三视 + 全谱范围 / 族分布 / 历史例外 / 修复记录。"""
from __future__ import annotations

import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
FONT = "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"


def _tri(d, x, y, w, h, row):
    """正/侧/俯三视，坐标按视区中心归一（B46 口径）。"""
    d.rectangle([x, y, x + w, y + h], fill=(255, 255, 255),
                outline=(227, 230, 224))
    cw = w / 3
    # 逐件按自身极值归一：历史宽口器 r≈870，用全局 1100 会溢出卡外
    xs = [abs(p[0]) for n in ("front", "side")
          for s in ("left", "right")
          for p in row["triview"][n][s]]
    xs += [abs(p[0]) for ring in row["triview"]["top"]["rings"]
           for p in ring]
    ys = [abs(p[1]) for n in ("front", "side")
          for s in ("left", "right")
          for p in row["triview"][n][s]]
    mx = max(xs) or 1
    my = max(ys) or 1
    sc = min(cw / (2.25 * mx), (h - 26) / (2.25 * my))
    oy = y + h / 2
    for k, name in enumerate(("front", "side")):
        o = x + k * cw + cw / 2
        t = row["triview"][name]
        for side in ("left", "right"):
            pts = [(o + p[0] * sc, oy - p[1] * sc)
                   for p in t[side]]
            d.line(pts, fill=(43, 48, 56), width=2)
        for r in t["rings"]:
            d.line([(o + r[0] * sc, oy - r[1] * sc),
                    (o + r[2] * sc, oy - r[3] * sc)],
                   fill=(59, 110, 168), width=1)
    o = x + 2 * cw + cw / 2
    for i, ring in enumerate(row["triview"]["top"]["rings"]):
        pts = [(o + p[0] * sc, oy - p[1] * sc) for p in ring]
        d.line(pts + [pts[0]],
               fill=(43, 48, 56) if i == 0 else (143, 160, 180), width=2)
    d.line([(o, y + 4), (o, y + h - 4)], fill=(201, 79, 61), width=1)
    for k, s in enumerate(("正视", "侧视", "俯视")):
        d.text((x + k * cw + 4, y + 3), s,
               fill=(192, 57, 43), font=ImageFont.truetype(FONT, 10))


def build(out: str) -> str:
    with open(os.path.join(ROOT, "examples/v39/全谱三视图与尺寸全表.json"),
              encoding="utf-8") as f:
        t = json.load(f)
    by = {x["key"]: x for x in t["rows"]}
    keys = ["gang_long", "meiping_c", "zhuiba",
            "shierleng", "gaozu", "kongxiang"]
    W, H = 1400, 560
    im = Image.new("RGB", (W, H), (245, 246, 243))
    d = ImageDraw.Draw(im)
    f, f14, f12, f11 = (ImageFont.truetype(FONT, x) for x in (20, 14, 12, 11))
    d.text((18, 8), "v3.9 · 继续：全谱三视图与尺寸体系（77 器型正 / 侧 / 俯同源）",
           fill=(32, 36, 42), font=f)
    d.text((18, 36), "六期 14 项闸门全绿 ｜ 展开比 1.0449–5.4632 · 画幅 375–1960px ｜ 独立图册可翻页 / 搜索 / 族筛选 / 切全表 ｜ 零外链",
           fill=(59, 110, 168), font=f14)

    cw, ch, gap, y0 = 448, 150, 10, 64
    for i, k in enumerate(keys):
        row = by[k]
        col, r = i % 3, i // 3
        x = 18 + col * (cw + gap)
        y = y0 + r * (ch + 30)
        _tri(d, x, y, cw, ch, row)
        d.text((x + 4, y + ch + 4),
               "%s · %s · %s" % (row["title"][:12], row["key"],
                                 row["group_label"]),
               fill=(34, 38, 44), font=f11)
        d.text((x + 4, y + ch + 18),
               "展开比 %.4f · 画幅 %dpx · 棱 %d · 三视同源 %s" %
               (row["unwrap_ratio"], row["h_px"], row["facets"],
                "✓" if row["triview_ok"] else "✗"),
               fill=(192, 57, 43), font=f11)

    yb = y0 + 2 * (ch + 30) + 2
    d.rectangle([16, yb, W - 16, H - 12], fill=(255, 255, 255),
                outline=(227, 230, 224))
    ex = t["legacy_exceptions"]
    lines = [
        ("全表 77 行 × 11 列：展开比 / 画幅 / 棱数 / 族 / 出处 / caveat / 构件数 / 接缝 / 三视同源；16 族 8 组可检索", "#244a70", 12),
        ("三视由同一 verts 极值投影；俯视重叠环按最大径环 / 口沿环各取一条代表环，如实标注不伪造全环", "#3b6ea8", 12),
        ("38 件经典/补谱仍在 v3.6 严格界 0.8–3.2 / 600–2400 内；3 件历史案例轨宽口器超出（%s），如实登记例外、不放宽判据也不裁件"
         % " / ".join("%s %.4f" % (x["title"][:7], x["ratio"]) for x in ex),
         "#c0392b", 12),
        ("B45 口径分叉：caveat 改以 v3.8 消项台账为唯一口径，不再重读源表旧文案；B46 图册投影未居中致半边轮廓被裁，改按视区中心并加像素分布断言", "#8a6d3b", 12),
        ("校核器自身第 10 次被调试：单测误以为 77 件都有标称展开比，历史案例轨部分件如实为 None；77 件 verts 与 v3.6 基线逐点不变", "#8a6d3b", 12),
        ("77 器型八组不变 · 受理队列 11 件仍 0 升格 · ⑰⑱⑯⑮⑭⑪ 档回归 · 0 console 错误 · 双页零外链；不宣称审美提升", "#6b7280", 11),
    ]
    yy = yb + 10
    for txt, col, size in lines:
        d.text((26, yy), txt, fill=tuple(int(col[i:i + 2], 16)
                                       for i in (1, 3, 5)),
               font=ImageFont.truetype(FONT, size))
        yy += size + 9
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    im.save(out)
    return out


if __name__ == "__main__":
    p = build(os.path.join(ROOT, "out/v39/继续_全谱三视图_总览.png"))
    print("wrote", p, os.path.getsize(p) // 1024, "KB")
