#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.7 总览：四档棱线俯视 + 六相材质 + 缺口收口与三处修复。"""
from __future__ import annotations

import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import v37  # noqa: E402

FONT = "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"


def build(out: str) -> str:
    m = json.load(open(os.path.join(ROOT, "out/v37/v37.manifest.json"),
                       encoding="utf-8"))
    W, H = 1400, 630
    im = Image.new("RGB", (W, H), (245, 246, 243))
    d = ImageDraw.Draw(im)
    f, f14, f12, f11 = (ImageFont.truetype(FONT, x) for x in (20, 14, 12, 11))
    d.text((18, 10), "v3.7 · 继续：非器型缺口收口（V13 四档棱线 + 一型六相）",
           fill=(32, 36, 42), font=f)
    d.text((18, 38), "77 器型八组不变 ｜ 独立大页与主 3D 页两仓并排 ｜ D15/D18 有真实产物才升格 ｜ 单文件零外链",
           fill=(59, 110, 168), font=f14)

    # 四档俯视多边形
    cw, gap, y0 = 230, 14, 74
    for i, mo in enumerate(v37.facets_models()):
        x = 18 + i * (cw + gap)
        d.rectangle([x, y0, x + cw, y0 + 260], fill=(255, 255, 255),
                    outline=(227, 230, 224))
        cx, cy, rad = x + cw / 2, y0 + 132, 88
        pts = [(cx + rad * math.cos(2 * math.pi * k / mo["facets"] - math.pi / 2),
                cy + rad * math.sin(2 * math.pi * k / mo["facets"] - math.pi / 2))
               for k in range(mo["facets"])]
        d.line(pts + [pts[0]], fill=(43, 48, 56), width=2)
        d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad],
                  outline=(201, 79, 61), width=1)
        pe = rad * mo["circumradius_vs_edge_projection"]
        d.line([(cx, cy - rad), (cx, cy - pe)],
               fill=(59, 110, 168), width=3)
        d.text((x + 10, y0 + 8), mo["title"],
               fill=(34, 38, 44), font=f12)
        d.text((x + 10, y0 + 232),
               "cos(π/%d) = %.4f" % (mo["facets"],
                                     mo["circumradius_vs_edge_projection"]),
               fill=(192, 57, 43), font=f11)
        d.text((x + 10, y0 + 248),
               "接缝 %.4f · 35 点剖面 · 1440 顶点" % mo["seam"],
               fill=(107, 114, 128), font=f11)

    # 六相色卡
    y1 = y0 + 274
    d.text((18, y1), "一型六相（素坯为基准，P 键共 7 档）",
           fill=(192, 57, 43), font=f14)
    ph = v37.phases()
    bw, bg = 188, 8
    for i, p in enumerate(ph):
        x = 18 + i * (bw + bg)
        d.rectangle([x, y1 + 26, x + bw, y1 + 86],
                    fill=(255, 255, 255), outline=(227, 230, 224))
        d.rectangle([x + 8, y1 + 34, x + 40, y1 + 78],
                    fill=p["color"], outline=(200, 204, 198))
        d.text((x + 48, y1 + 38), p["name"],
               fill=(34, 38, 44), font=f11)
        d.text((x + 48, y1 + 56), "opacity %.2f" % p["opacity"],
               fill=(107, 114, 128), font=f11)
        d.text((x + 8, y1 + 92), p["note"][:14],
               fill=(107, 114, 128), font=f11)

    # 底部结论
    yb = y1 + 122
    d.rectangle([16, yb, W - 16, H - 14], fill=(255, 255, 255),
                outline=(227, 230, 224))
    lines = [
        ("四档共用 35 点梅瓶实测剖面，只换 facets；四份几何 sha256 互不相同，接缝比 0.8070 / 0.9001 / 0.9659 / 0.9659 全在 0.68–1.21", "#244a70", 12),
        ("引擎轨独立大页 731 KB（线框，非文档 19–22 MB 全贴图大页），可旋转、四档可切、cos(π/n) 差逐档如实记录", "#3b6ea8", 12),
        ("D15 一型六相 / D18 V13 四档 有真实产物才升格；D12 冷存（无 Releases 实体）与卷 21–30（按文档不并入）口径不动", "#c0392b", 12),
        ("B35 决策文件版号硬编码 2.2 → 从最新 manifest 读 ｜ B36 v3.6 指导因 G37 冲突静默丢失 → 重分配 G39", "#8a6d3b", 12),
        ("B38 闸门条旧句「仍未做」与新结论「已补齐」语义冲突 → 整句替换并加断言；验收器 phase_cycle 断言写错，第 6 次「校核器自身也要被调试」", "#8a6d3b", 12),
        ("77 器型八组不变、受理队列 11 件仍 0 升格；旧 6 器型 sha256 逐字节不变；纯几何与视觉近似，不宣称审美提升", "#6b7280", 11),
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
    p = build(os.path.join(ROOT, "out/v37/继续_总览.png"))
    print("wrote", p, os.path.getsize(p) // 1024, "KB")
