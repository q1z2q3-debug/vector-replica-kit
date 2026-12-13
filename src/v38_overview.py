#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.8 总览：11 件构件档案 + G 开关校核 + caveat 消项口径。"""
from __future__ import annotations

import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import v38  # noqa: E402

FONT = "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"


def build(out: str) -> str:
    with open(os.path.join(ROOT, "out/v38/v38.manifest.json"),
              encoding="utf-8") as f:
        m = json.load(f)
    W, H = 1400, 480
    im = Image.new("RGB", (W, H), (245, 246, 243))
    d = ImageDraw.Draw(im)
    f, f14, f12, f11 = (ImageFont.truetype(FONT, x) for x in (20, 14, 12, 11))
    d.text((18, 10), "v3.8 · 继续：附加构件实体化二期（11 件 / 27 构件 / 948 边）",
           fill=(32, 36, 42), font=f)
    d.text((18, 38), "五期 12 项闸门全绿 ｜ 77 器型外壳 verts 逐字节不变 ｜ caveat 只消 8 件构件类 ｜ ⑰ 构件档回流主 3D 页",
           fill=(59, 110, 168), font=f14)

    # 11 件档案卡（6+5 两排）
    ps = v38.build_parts()
    with open(os.path.join(ROOT,
              "examples/v36/forms/registry_v36.json"),
              encoding="utf-8") as f:
        reg = json.load(f)
    titles = {c["key"]: c.get("title", c["key"]) for c in reg["cases"]}
    cw, ch, gap, y0 = 216, 118, 10, 70
    for i, p in enumerate(ps):
        row, col = divmod(i, 6)
        x = 18 + col * (cw + gap)
        y = y0 + row * (ch + gap)
        d.rectangle([x, y, x + cw, y + ch], fill=(255, 255, 255),
                    outline=(227, 230, 224))
        d.text((x + 8, y + 7), titles.get(p["key"], p["key"])[:10],
               fill=(34, 38, 44), font=f12)
        d.text((x + 8, y + 27), p["key"], fill=(107, 114, 128), font=f11)
        d.text((x + 8, y + 45), "构件 %d · 边 %d" %
               (p["part_count"], p["edge_segments"]),
               fill=(192, 57, 43), font=f11)
        d.text((x + 8, y + 63), " / ".join(p["parts"])[:22],
               fill=(59, 110, 168), font=f11)
        d.text((x + 8, y + 81), " / ".join(p["parts"])[22:44],
               fill=(59, 110, 168), font=f11)
        d.text((x + 8, y + 99), p["parts_sha256"][:12],
               fill=(160, 166, 172), font=f11)

    yb = y0 + 2 * (ch + gap) + 4
    d.rectangle([16, yb, W - 16, H - 14], fill=(255, 255, 255),
                outline=(227, 230, 224))
    cav = v38.caveat_audit()
    lines = [
        ("构件沿折线路径正交基取环（复用 wire3d_ab.tubes）：半径 11 / 环 6 全件共享；只写 tube_edges 附加层，不进 verts", "#244a70", 12),
        ("单变量：77 件外壳 verts 与 v3.6 基线逐字节一致；G 管件开关从 2 件扩到 13 件（bodhi / portrait 不变）", "#3b6ea8", 12),
        ("caveat 消项 8 件（只消「本链只立回转主体」类）／如实保留 14 件；烛台原写「不另立构件网格」，本轮补了即升级，连同旧句一起消项避免语义冲突", "#c0392b", 12),
        ("如实保留：盘口近似 / 矮器口径 / UV 弧长参数化 / cos(π/12) / 折沿近似 / 连座台面 / 中心承圈；执壶流柄 v3.4 已做不重复计数", "#42536b", 12),
        ("本轮自查缺陷：caveat_audit 裸 open 触发 ResourceWarning；单测 path_points 拍脑袋写 66、实测 106 —— 校核器自身第 8 次被调试", "#8a6d3b", 12),
        ("77 器型八组不变 · 受理队列 11 件仍 0 升格 · ⑯⑮⑭⑪ 档回归 · 0 console 错误 · 单文件零外链；构件是推断结构，不宣称审美提升", "#6b7280", 11),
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
    p = build(os.path.join(ROOT, "out/v38/继续_构件实体化_总览.png"))
    print("wrote", p, os.path.getsize(p) // 1024, "KB")
