#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.3 总览：本轮新做 7 件（补谱 4 + gen5 3）+ 存疑 1 件
+ 文档 22 条校核 + 两条新分歧 + 其余待做清单。精确轮廓代码自绘。"""
from __future__ import annotations

import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import phase33 as p33      # noqa: E402
import gen5_gate as g5     # noqa: E402

FONT = "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"


def _wire(d, profile, x, y, cw, ch, title, sub, suspect=False):
    d.rectangle([x, y, x + cw, y + ch], fill=(255, 255, 255),
                outline=(227, 230, 224))
    d.text((x + 8, y + 7), title, fill=(192, 57, 43) if suspect else (34, 38, 44),
           font=ImageFont.truetype(FONT, 13))
    cx, top, bot = x + cw / 2, y + 30, y + ch - 40
    h = bot - top
    rmax = max(r for _, r in profile) or 1
    sc = min((cw - 70) / (2 * rmax), h)
    left = [(cx - r * sc, top + vv * h) for vv, r in profile]
    right = [(cx + r * sc, top + vv * h) for vv, r in profile]
    poly = left + right[::-1]
    d.line(poly + [poly[0]],
           fill=(150, 156, 166) if suspect else (43, 48, 56), width=2)
    d.line([(cx, y + 24), (cx, y + ch - 32)], fill=(201, 79, 61), width=1)
    d.text((x + 8, y + ch - 26), sub,
           fill=(107, 114, 128), font=ImageFont.truetype(FONT, 11))


def build(out: str) -> str:
    m = json.load(open(os.path.join(ROOT, "out/v33/v33.manifest.json"),
                       encoding="utf-8"))
    b = g5.build(with_ai=True)
    f = ImageFont.truetype(FONT, 20)
    fs = ImageFont.truetype(FONT, 14)
    fss = ImageFont.truetype(FONT, 12)
    W, H = 1400, 800
    im = Image.new("RGB", (W, H), (245, 246, 243))
    d = ImageDraw.Draw(im)
    d.text((18, 12), "v3.3 · 继续推进：把待做清单里的器型做完 + gen5 续跑 + 文档逐条校核",
           fill=(32, 36, 42), font=f)
    d.text((18, 40), "43 器型六组 ｜ 经典 20 完成 / gen4+gen5 7 在研 / 受理 11 零升格 ｜ 单文件零外链",
           fill=(59, 110, 168), font=fs)

    pad, gap, cw, ch = 16, 10, (W - 32 - 30) // 4, 235
    # 第一排：经典二期补谱 4 件
    y0 = 74
    d.text((18, y0 - 20), "一、经典轨二期补谱 4 件（待做清单里已点名有排期）",
           fill=(192, 57, 43), font=fs)
    for i, c in enumerate(p33.all_phase2()):
        _wire(d, c["profile"], pad + i * (cw + gap), y0, cw, ch,
              c["title"], "展开比 %.4f ｜ 画幅 %dpx ｜ %d 点" %
              (c["unroll_ratio"], c["zero_distortion_h_px"], c["n"]))
    # 第二排：gen5 3 件 + 存疑 1 件
    y1 = y0 + ch + 36
    d.text((18, y1 - 20), "二、gen5 续跑：4 个结构意图仅 3 个过 6 条判据，不凑第 4 件",
           fill=(192, 57, 43), font=fs)
    grid = []
    for c in b["cases"]:
        v = c["innovation_verdict"]
        grid.append((c["title"], c["profile"],
                     "L1 %.4f ｜ 越界 %d ｜ J6 %.3f" %
                     (v["shape_l1"], len(v["out_of_range"]),
                      v["J6_vs_gen4"]["min_l1"]), False))
    for rj in b["search"]["rejected_intents"]:
        v = rj["row"]["verdict"]
        grid.append((rj["intent"]["name"] + "（存疑）", rj["row"]["profile"],
                     "未过：%s" % "/".join(rj["failed_checks"]), True))
    for i, (title, pr, sub, suspect) in enumerate(grid[:4]):
        _wire(d, pr, pad + i * (cw + gap), y1, cw, ch,
              title, sub, suspect)

    # 底部数据条
    yb = y1 + ch + 14
    d.rectangle([16, yb, W - 16, H - 14], fill=(255, 255, 255),
                outline=(227, 230, 224))
    A = m["docs_alignment"]
    gd = m["gen5"]["divergence"]
    d3, d4 = gd["divergence_3"], gd["divergence_4"]
    lines = [
        ("文档 22 条口径逐条量化校核（不靠注释自证）", "#c0392b", 14),
        ("符合 %d / 部分符合 %d / 待做 %d / 不适用 %d ｜ 接缝比 6 母本全部落在 0.68–1.21；梅瓶 1.6462→1244、葫芦 1.477→1387 对齐"
         % (A["counts"]["符合"], A["counts"]["部分符合"],
            A["counts"]["待做"], A["counts"]["不适用"]), "#244a70", 12),
        ("回纹不上颈部：14 件经典肩/颈圆周比中位 %.3f（范围 %s），文档写「六倍」，本链实测不等 → 不硬套，结论靠结构设计"
         % (A["fret_audit"]["measured_ratio_median"],
            "–".join(str(x) for x in A["fret_audit"]["measured_ratio_range"])),
         "#3b6ea8", 12),
        ("双向提升 v4：把两条分歧数字反写成显式反例。AI 线稿最大腹径 %.4f（上轮 0.322，要求 ≥0.75）→ 仍没照做、不采纳"
         % d3["verdict"]["features"]["v_max"], "#c0392b", 12),
        ("AI 评议 gen5：族内离散度 %.4f → %.4f、越界维度 %d → %d → B23 第三次重演、不采纳；分歧另库存疑"
         % (d4["gen5_mean_l1"], d4["ai_mean_l1"],
            d4["gen5_out_dims"], d4["ai_out_dims"]), "#c0392b", 12),
        ("明确待做：30 卷长卷（差 24 卷）/ 曼陀罗三转 / 七子记 52°帧 / 玉壶春 v4.1 四阶段 / 工序轨色系", "#42536b", 12),
        ("其余待做器型：" + "、".join(A["user_order_pending_new_forms"][:8]) + " …", "#42536b", 12),
        ("执壶仅立回转主体，管状流/曲柄未建模；4 意图仅 3 过不凑数；全部生成推断剖面，非实测非真迹，不宣称审美提升", "#6b7280", 11),
    ]
    yy = yb + 10
    for txt, col, size in lines:
        d.text((26, yy), txt,
               fill=tuple(int(col[i:i + 2], 16) for i in (1, 3, 5)),
               font=ImageFont.truetype(FONT, size))
        yy += size + 8
    im.save(out)
    return out


if __name__ == "__main__":
    p = build(os.path.join(ROOT, "out/v33/继续推进_总览.png"))
    print("wrote", p, os.path.getsize(p) // 1024, "KB")
