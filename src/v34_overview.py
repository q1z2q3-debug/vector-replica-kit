#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.4 总览：三十卷 / 四阶段 / 工序轨 / 补谱 10 件轮廓 / 口径重校核。"""
from __future__ import annotations

import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import v34          # noqa: E402

FONT = "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"


def wire(d, profile, x, y, cw, ch, title, sub):
    d.rectangle([x, y, x + cw, y + ch], fill=(255, 255, 255),
                outline=(227, 230, 224))
    d.text((x + 7, y + 6), title, fill=(34, 38, 44),
           font=ImageFont.truetype(FONT, 12))
    cx, top, bot = x + cw / 2, y + 26, y + ch - 36
    h = bot - top
    rmax = max(r for _, r in profile) or 1
    sc = min((cw - 46) / (2 * rmax), h)
    left = [(cx - r * sc, top + vv * h) for vv, r in profile]
    right = [(cx + r * sc, top + vv * h) for vv, r in profile]
    poly = left + right[::-1]
    d.line(poly + [poly[0]], fill=(43, 48, 56), width=2)
    d.line([(cx, y + 22), (cx, y + ch - 28)], fill=(201, 79, 61), width=1)
    d.text((x + 7, y + ch - 23), sub, fill=(107, 114, 128),
           font=ImageFont.truetype(FONT, 10))


def build(out: str) -> str:
    m = json.load(open(os.path.join(ROOT, "out/v34/v34.manifest.json"),
                       encoding="utf-8"))
    s = v34.load_scrolls()
    fs = v34.all_gaps()
    A = m["docs_recheck"]
    dossiers = v34.build_dossiers()
    f = ImageFont.truetype(FONT, 20)
    fs_ = ImageFont.truetype(FONT, 13)
    fss = ImageFont.truetype(FONT, 11)
    W, H = 1400, 770
    im = Image.new("RGB", (W, H), (245, 246, 243))
    d = ImageDraw.Draw(im)
    d.text((18, 10), "v3.4 · 全部推进：三十卷 / 四阶段 / 工序轨 / 构件 / 遗漏补谱",
           fill=(32, 36, 42), font=f)
    d.text((18, 38), "53 器型七组 ｜ 文档 22 条重校核 符合 16 / 部分 4 / 待做 2 ｜ 单文件零外链",
           fill=(59, 110, 168), font=fs_)

    pad, gap, cw, ch = 16, 8, (W - 32 - 9 * 8) // 10, 190
    d.text((18, 66), "一、遗漏补谱第一批 10 件（6 族，碗杯盘族首次入链）",
           fill=(192, 57, 43), font=fs_)
    for i, c in enumerate(fs):
        wire(d, c["profile"], pad + i * (cw + gap), 88, cw, ch,
             c["title"], "%.4f→%d" %
             (c["unroll_ratio"], c["zero_distortion_h_px"]))

    y = 300
    d.text((18, y), "二、三十卷青花长卷 · 30/30 闭合（接缝比实测 %s，判据 0.68–1.21 不动）"
           % s["seam_range"], fill=(192, 57, 43), font=fs_)
    # 30 卷接缝比条带
    bx, by, bw = 18, y + 24, W - 36
    d.rectangle([bx, by, bx + bw, by + 84], fill=(255, 255, 255),
                outline=(227, 230, 224))
    for i, r in enumerate(s["rows"]):
        x = bx + 10 + i * ((bw - 20) / 30)
        v = r.get("seam_ratio")
        if v is None:
            continue
        hh = 40 * v / 1.21
        d.rectangle([x, by + 62 - hh, x + (bw - 20) / 30 - 3, by + 62],
                    fill=(59, 110, 168))
        if i % 3 == 0:
            d.text((x, by + 66), r["vol"], fill=(107, 114, 128),
                   font=ImageFont.truetype(FONT, 9))
    d.text((bx + 8, by + 4), "逐卷接缝比（1 附近即与普通相邻列无异）",
           fill=(34, 38, 44), font=fss)

    y2 = by + 96
    d.text((18, y2), "三、玉壶春 v4.1 四阶段工程目录", fill=(192, 57, 43),
           font=fs_)
    for i, st in enumerate(dossiers["stages"]):
        x = 18 + i * 340
        d.rectangle([x, y2 + 22, x + 326, y2 + 96], fill=(255, 255, 255),
                    outline=(227, 230, 224))
        d.text((x + 8, y2 + 28), st["stage"] + " " + st["name"],
               fill=(34, 38, 44), font=fss)
        d.text((x + 8, y2 + 46), st["gate"][:34], fill=(107, 114, 128),
               font=ImageFont.truetype(FONT, 10))
    y3 = y2 + 108
    d.text((18, y3), "四、工序轨 4 色 × 五层次序：坯 → 釉下彩 → 釉 → 火温/气氛 → 呈色",
           fill=(192, 57, 43), font=fs_)
    for i, c in enumerate(dossiers["colors"]):
        x = 18 + i * 340
        d.rectangle([x, y3 + 22, x + 326, y3 + 96], fill=(255, 255, 255),
                    outline=(227, 230, 224))
        d.text((x + 8, y3 + 28), c["color"], fill=(192, 57, 43), font=fss)
        d.text((x + 8, y3 + 46), c["fire"][:30], fill=(59, 110, 168),
               font=ImageFont.truetype(FONT, 10))
        d.text((x + 8, y3 + 62), c["note"][:30], fill=(107, 114, 128),
               font=ImageFont.truetype(FONT, 10))

    y4 = y3 + 108
    lines = [
        ("五、22 条文档口径重校核（只改有真实产物支撑的 4 条）", "#c0392b", 13),
        ("D02 三十卷长卷 待做→符合 ｜ D19 玉壶春四阶段 待做→符合 ｜ D20 工序轨色系 待做→符合 ｜ D12 GB 冷存 不适用→部分符合", "#244a70", 11),
        ("D12 只判部分符合：按口径分流、包内保留原路径，但无 GB 级母本、未挂 Releases v-coldstore-*", "#42536b", 11),
        ("仍待做（如实不硬改）：D16 曼陀罗三转（外 1.09 / 中 0.81）｜ D17 七子记 · 一藤七瓜 · 每 52° 一帧", "#c0392b", 11),
        ("冷存分流：30 卷原卷不内联进主 3D 页，谱系墙只用 420px 缩略；执壶流/柄为推断构件，主体 verts 逐字节不变", "#42536b", 11),
        ("口径：三十卷为程序化六层结构母本、非真迹；四阶段与补谱剖面为生成推断、非实测复原；受理队列 11 件仍 0 升格", "#6b7280", 11),
    ]
    for txt, col, size in lines:
        d.text((18, y4), txt,
               fill=tuple(int(col[i:i + 2], 16) for i in (1, 3, 5)),
               font=ImageFont.truetype(FONT, size))
        y4 += size + 8
    im.save(out)
    return out


if __name__ == "__main__":
    p = build(os.path.join(ROOT, "out/v34/全部推进_总览.png"))
    print("wrote", p, os.path.getsize(p) // 1024, "KB")
