#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.6 总览：24 件补谱轮廓（6×4）+ 7 族统计 + 闸门与缺口诚实登记。"""
from __future__ import annotations

import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import v36  # noqa: E402

FONT = "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"


def _wire(d, f, x, y, cw, ch):
    d.rectangle([x, y, x + cw, y + ch], fill=(255, 255, 255),
                outline=(227, 230, 224))
    cx, top, bot = x + cw / 2, y + 8, y + ch - 36
    hh = bot - top
    rmax = max(r for _, r in f["profile"]) or 1
    sc = min((cw - 46) / (2 * rmax), hh)
    L = [(cx - r * sc, top + v * hh) for v, r in f["profile"]]
    R = [(cx + r * sc, top + v * hh) for v, r in f["profile"]]
    poly = L + R[::-1]
    d.line(poly + [poly[0]], fill=(43, 48, 56), width=2)
    d.line([(cx, y + 4), (cx, y + ch - 30)],
           fill=(201, 79, 61), width=1)
    d.text((x + 7, y + ch - 28), f["title"][:9],
           fill=(34, 38, 44), font=ImageFont.truetype(FONT, 12))
    d.text((x + 7, y + ch - 14),
           "%s · %.4f" % (f["family"][:4], f["unroll_ratio"]),
           fill=(59, 110, 168), font=ImageFont.truetype(FONT, 10))


def build(out: str) -> str:
    m = json.load(open(os.path.join(ROOT, "out/v36/v36.manifest.json"),
                       encoding="utf-8"))
    fs = v36.all_forms()
    g = m["gap2"]["gate"]
    W, H = 1400, 1080
    im = Image.new("RGB", (W, H), (245, 246, 243))
    d = ImageDraw.Draw(im)
    f, fs14, f12 = (ImageFont.truetype(FONT, x) for x in (20, 14, 12))
    d.text((18, 10), "v3.6 · 全部跑：遗漏审计剩余 24 件 / 7 族全部补谱",
           fill=(32, 36, 42), font=f)
    d.text((18, 38), "77 器型八组 ｜ 四期 12 项闸门全绿 ｜ 旧 53 件 profile 逐点不变 ｜ 单文件零外链",
           fill=(59, 110, 168), font=fs14)

    pad, gap, cols, cw, ch = 16, 8, 6, (1400 - 32 - 40) // 6, 180
    y0 = 68
    for i, form in enumerate(fs):
        _wire(d, form, pad + (i % cols) * (cw + gap),
              y0 + (i // cols) * (ch + gap + 12), cw, ch)

    yb = y0 + 4 * (ch + gap + 12) + 4
    d.rectangle([16, yb, W - 16, H - 14], fill=(255, 255, 255),
                outline=(227, 230, 224))
    A = m["gap2"]["gate"]
    lines = [
        ("族分布：" + " / ".join("%s %d" % (k, v)
                               for k, v in A["family_counts"].items()),
         "#c0392b", 14),
        ("四期闸门 12 项全绿：件数 / 7 族 / 碗杯盘补成 6 件 / 不与前三期 key 冲突 / "
         "出处齐全 / 30 点剖面 / 展开比与画幅有界 / 单调 / 文档锚点不动 / 一二三期闸门仍绿 / 非器型缺口不升格",
         "#244a70", 12),
        ("展开比按 2πr/H 逐件反算零畸变画幅：最大 2.4819（大盘 825px）· 最小 1.2566（纸槌瓶 1630px）",
         "#3b6ea8", 12),
        ("碗杯盘族从「只有斗笠碗」补成 7 件；敞口浅器 UV 需弧长参数化、棱器 cos(π/n) 差均逐件写进 caveat",
         "#42536b", 12),
        ("附加构件（耳 / 系 / 盖钮 / 流 / 柄 / 三足）只立回转主体，逐件标注，不伪装成完整器",
         "#42536b", 12),
        ("非器型缺口如实登记、不计入器型数：V13 四档棱线独立大页 未做 ｜ 一型六相第六相 未做 ｜ "
         "卷 21–30 按文档不并入 ｜ GB 冷存仅原路径部分符合",
         "#c0392b", 12),
        ("B28 动态数字与静态组数脱钩：info 里 DATA.cases.length 变 77 后，v3.4 行「共 … 器型七组」会成错话 → 改成历史定值",
         "#8a6d3b", 12),
        ("全部为年代器型规范参数化的生成推断剖面、非实测复原；受理队列 11 件仍 0 升格；不宣称审美提升",
         "#6b7280", 11),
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
    p = build(os.path.join(ROOT, "out/v36/全部跑_总览.png"))
    print("wrote", p, os.path.getsize(p) // 1024, "KB")
