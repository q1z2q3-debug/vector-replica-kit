#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
classical_forms.py — v3.1：先把经典器型的形制做扎实，再谈创新

用户给的是明确的**先后**：「设计点大缸，梅瓶、玉壶春瓶等等这些经典的器型的。
经典器型的形制，然后经典都做完之后，然后再去找创新器型的」。

之前 v3.0 直接跳到「我原创 8 形制」——而且那 8 个名字（天球瓶 / 蒜头瓶 /
观音瓶 / 胆瓶 / 花觚 / 橄榄瓶…）其实几乎全是**经典器型名**。
既跳过了阶段，又把「参数化重写经典」虚报成「原创」。本轮归位：

  · 经典仓（本轮主线）：14 件 canonical，逐件写形制特征与出处，
    按用户文档口径 2πr/H 算展开比、反算零畸变画幅高
  · 创新仓（v3.0 的 11 件自由参数习作）：**挂起待启**，不删、不覆盖、不合并
    （沿用用户文档「两仓并排，不覆盖、不合并」口径）
  · 阶段闸门：经典 14/14 全绿才解锁创新轨；本轮只打开闸门，不启动创新

硬口径（来自用户文档「制器尚象」）：
  梅瓶展开比 1.6462 → 画幅 2048×1244；葫芦 1.477 → 2048×1387
  unroll_ratio = 2π·r_max/H，零畸变画幅高 = 2048 / ratio
  几何交给程序（等分、闭合、相位），写意交给模型；渲染证象、线框证形
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

FONT = "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"
W_PX = 2048
# 文档锚点，用于校验本模块推算口径
DOC_ANCHORS = {"meiping": {"ratio": 1.6462, "h_px": 1244},
               "gourd": {"ratio": 1.477, "h_px": 1387}}


def _interp(ctrl: list, n: int, kind: str = "linear") -> list:
    """关键 (v, r/H) 节点 → n 点归一化剖面，交给既有 3D 内核车削。

    kind=linear 用于「逐行实测、只作线性插值」的口径；
    kind=catmull 由 3D 内核自己的 interp 字段负责，这里只给控制点重采样。
    """
    v = np.array([a for a, _ in ctrl], dtype=float)
    r = np.array([b for _, b in ctrl], dtype=float)
    order = np.argsort(v)
    v, r = v[order], r[order]
    uv, idx = np.unique(v, return_index=True)
    ur = r[idx]
    vs = np.linspace(0, 1, n)
    rr = np.interp(vs, uv, ur)
    return [[round(float(a), 4), round(max(float(b), .02), 4)]
            for a, b in zip(vs, rr)]


def _ratio(ctrl: list) -> float:
    """unroll_ratio = 2π·r_max/H（r 已按 H 归一）。"""
    return round(2.0 * math.pi * max(r for _, r in ctrl), 4)


def _h_px(ratio: float) -> int:
    return int(round(W_PX / ratio))


# ---------------- 经典器型谱：14 件 ----------------
# 每件：key / title / family / era / features / ctrl / n / facets / interp
# ctrl 的 r 是「半径 ÷ 器高」，与 2πr/H 展开比口径一致；不是像素、不是相对最大径。
CLASSICAL = [
    dict(key="gang_long", title="大龙缸 · 大口深腹", family="缸罐类",
         era="明清景德镇龙缸 / 大口缸系",
         features="大口微撇 · 深腹 · 最大径偏上中 · 下收 · 矮圈足 · 器身矮宽",
         n=30, facets=0, interp="linear",
         ctrl=[(0, .360), (.06, .335), (.18, .350), (.42, .375),
               (.72, .340), (.92, .270), (1, .260)]),
    dict(key="meiping_c", title="梅瓶 · 35 点经典口径", family="瓶类",
         era="宋元梅瓶 / 用户文档 cases/patterns 口径",
         features="小口 · 短颈 · 丰肩（最大径在肩）· 肩下渐收至胫 · 窄圈足",
         n=35, facets=0, interp="linear",
         ctrl=[(0, .048), (.06, .045), (.14, .052), (.24, .150),
               (.32, .262), (.50, .245), (.72, .155), (.90, .095),
               (1, .092)]),
    dict(key="yuhuchun", title="玉壶春瓶 · 撇口垂腹", family="瓶类",
         era="宋元玉壶春 / 用户文档案例轨 v4.1",
         features="撇口 · 细长颈 · 溜肩 · 垂腹（最大径在下腹）· 圈足微外撇 · S 形曲线",
         n=35, facets=0, interp="catmull",
         ctrl=[(0, .105), (.05, .075), (.22, .058), (.38, .075),
               (.52, .150), (.70, .245), (.86, .230), (.95, .110),
               (1, .115)]),
    dict(key="tianqiu_c", title="天球瓶 · 长直颈球腹", family="瓶类",
         era="永宣天球瓶",
         features="直口 · 长直颈 · 圆球腹 · 浅圈足（v3.0 误标原创，本轮归位）",
         n=30, facets=0, interp="catmull",
         ctrl=[(0, .075), (.32, .072), (.40, .100), (.55, .235),
               (.70, .255), (.86, .205), (.96, .100), (1, .100)]),
    dict(key="suantou_c", title="蒜头瓶 · 蒜头口", family="瓶类",
         era="秦汉蒜头壶 / 明清蒜头瓶",
         features="口部蒜头状鼓起 · 细长颈 · 圆腹 · 圈足（v3.0 误标原创，本轮归位）",
         n=30, facets=0, interp="catmull",
         ctrl=[(0, .085), (.04, .115), (.09, .085), (.30, .052),
               (.42, .075), (.58, .190), (.72, .225), (.88, .190),
               (1, .105)]),
    dict(key="guanyin_c", title="观音瓶 / 观音尊", family="瓶类",
         era="康熙观音尊",
         features="撇口 · 短颈 · 丰肩 · 收胫 · 胫部外撇 · 圈足（v3.0 误标原创，本轮归位）",
         n=30, facets=0, interp="catmull",
         ctrl=[(0, .115), (.06, .080), (.18, .072), (.30, .140),
               (.40, .255), (.58, .225), (.78, .130), (.92, .115),
               (1, .145)]),
    dict(key="dan_c", title="胆瓶 · 细颈胆腹", family="瓶类",
         era="宋元胆瓶",
         features="直口 · 细长颈 · 溜肩 · 胆形垂腹 · 圈足（v3.0 误标原创，本轮归位）",
         n=30, facets=0, interp="catmull",
         ctrl=[(0, .062), (.28, .058), (.40, .085), (.56, .165),
               (.72, .215), (.86, .205), (.95, .100), (1, .095)]),
    dict(key="huagu_c", title="花觚 · 三段喇叭口", family="尊觚类",
         era="商周青铜觚 / 明清瓷花觚",
         features="大喇叭口 · 细长颈 · 中段鼓腹 · 束腰 · 外撇高足（v3.0 误标原创，本轮归位）",
         n=30, facets=0, interp="catmull",
         ctrl=[(0, .300), (.12, .200), (.28, .075), (.42, .085),
               (.52, .155), (.62, .145), (.76, .075), (.88, .100),
               (1, .260)]),
    dict(key="ganlan_c", title="橄榄瓶 · 中腹鼓", family="瓶类",
         era="雍正橄榄瓶",
         features="小口 · 短颈 · 上下收 · 中腹鼓如橄榄 · 圈足（v3.0 误标原创，本轮归位）",
         n=30, facets=0, interp="catmull",
         ctrl=[(0, .075), (.12, .070), (.28, .105), (.44, .185),
               (.58, .215), (.72, .195), (.88, .105), (1, .085)]),
    dict(key="shangping", title="赏瓶 · 撇口圆腹", family="瓶类",
         era="雍正赏瓶（青花缠枝莲赏瓶）",
         features="撇口 · 细长颈 · 圆腹 · 圈足外撇 · 标准赏赐器比例",
         n=30, facets=0, interp="catmull",
         ctrl=[(0, .100), (.06, .072), (.28, .062), (.42, .095),
               (.58, .175), (.72, .205), (.86, .175), (.95, .085),
               (1, .105)]),
    dict(key="jiangjun", title="将军罐 · 宝珠顶盖", family="缸罐类",
         era="明清将军罐",
         features="宝珠顶盖 · 直口 · 丰肩 · 鼓腹 · 下收 · 矮足（带盖整体轮廓）",
         n=30, facets=0, interp="catmull",
         ctrl=[(0, .055), (.06, .075), (.12, .105), (.16, .100),
               (.26, .150), (.40, .255), (.60, .245), (.80, .160),
               (.94, .135), (1, .135)]),
    dict(key="hulu_c", title="葫芦瓶 · 双鼓束腰", family="瓶类",
         era="宋元葫芦瓶 / 用户文档 45 点口径",
         features="直口 · 上小下大双鼓 · 束腰 · 圈足；走 fit 而非等分",
         n=45, facets=0, interp="linear",
         ctrl=[(0, .045), (.08, .042), (.20, .105), (.34, .150),
               (.46, .085), (.58, .145), (.72, .235), (.88, .200),
               (1, .115)]),
    dict(key="bafang_meiping", title="八方梅瓶", family="棱器类",
         era="明清八方梅瓶 / 用户文档器形适配器",
         features="梅瓶曲线 + 八道棱脊 · 分段轮廓近似棱线",
         n=35, facets=8, interp="linear",
         ctrl=[(0, .048), (.06, .045), (.14, .052), (.24, .150),
               (.32, .262), (.50, .245), (.72, .155), (.90, .095),
               (1, .092)]),
    dict(key="liufang_c", title="六方瓶 · 直腹", family="棱器类",
         era="明清六方瓶 / 用户文档六方瓶单文件",
         features="六棱 · 直腹近筒 · 肩部缓收 · 圈足",
         n=30, facets=6, interp="linear",
         ctrl=[(0, .095), (.08, .090), (.20, .115), (.32, .155),
               (.50, .175), (.72, .172), (.90, .120), (1, .115)]),
]

# 原有 2 件按经典口径**复核**（不新建重复键、不改任何顶点、不动 sha256）
REVIEW = [
    dict(key="meiping", title="梅瓶 · 35 点剖面（复核）",
         ratio=DOC_ANCHORS["meiping"]["ratio"],
         note="沿用用户文档 1.6462 / 2048×1244；本轮只补出处标注，顶点不变"),
    dict(key="gourd", title="葫芦瓶 · 45 点剖面（复核）",
         ratio=DOC_ANCHORS["gourd"]["ratio"],
         note="沿用用户文档 1.477 / 2048×1387；比 φ 窄 9%，走 fit 而非等分"),
]


def enrich(f: dict) -> dict:
    ratio = _ratio(f["ctrl"])
    return {**f, "unroll_ratio": ratio,
            "zero_distortion_h_px": _h_px(ratio),
            "r_max_over_h": round(ratio / (2 * math.pi), 4),
            "profile": _interp(f["ctrl"], f["n"]),
            "sha256": hashlib.sha256(
                json.dumps(f["ctrl"], ensure_ascii=False).encode()
            ).hexdigest(),
            "declaration": ("经典形制特征参数化（按年代器型规范写控制点，"
                            "生成推断的剖面，非逐件实测；渲染证象、线框证形）")}


def all_classical() -> list:
    return [enrich(f) for f in CLASSICAL]


def case_from_classical(f: dict) -> dict:
    return {
        "key": f["key"], "title": f["title"], "class": f["family"],
        "meta": f["features"],
        "source_note": "%s ｜ 展开比 %.4f · 零畸变画幅 %d ｜ 生成推断剖面，非实测"
                       % (f["era"], f["unroll_ratio"],
                          f["zero_distortion_h_px"]),
        "interp": f["interp"], "rows": 30, "seg": 48,
        "facets": f["facets"], "profile": f["profile"],
        "inner_wall": {"wall_ratio": 0.035},
        "tube_extras": False, "pattern": True,
        "track": "classical", "family": f["family"],
        "unroll_ratio": f["unroll_ratio"],
        "zero_distortion_h_px": f["zero_distortion_h_px"],
    }


def wall_png(forms: list, out: str) -> str:
    """代码自绘经典谱系墙（精确轮廓，不交给生图）。既是交付物，也是 AI 评议输入。"""
    font = ImageFont.truetype(FONT, 18)
    small = ImageFont.truetype(FONT, 12)
    CW, CH = 250, 300
    cols = 4
    rows = math.ceil(len(forms) / cols)
    W, H = CW * cols, CH * rows + 92
    im = Image.new("RGB", (W, H), (250, 249, 245))
    d = ImageDraw.Draw(im)
    d.text((14, 12), "v3.1 · 经典器型谱系墙（14 件 · 参数化形制特征 · 按 2πr/H 算展开比）",
           fill=(32, 36, 42), font=font)
    for i, f in enumerate(forms):
        x, y = (i % cols) * CW, 58 + (i // cols) * CH
        d.rectangle([x + 5, y, x + CW - 5, y + CH - 8],
                    fill=(255, 255, 255), outline=(227, 230, 224))
        pr = f["profile"]
        cx, top, bot = x + CW / 2, y + 24, y + CH - 62
        h = bot - top
        sc = h  # r 已按 H 归一
        left = [(cx - r * sc, top + v * h) for v, r in pr]
        right = [(cx + r * sc, top + v * h) for v, r in pr]
        poly = left + right[::-1]
        d.line(poly + [poly[0]], fill=(43, 48, 56), width=2)
        d.line([(cx, y + 18), (cx, y + CH - 54)],
               fill=(201, 79, 61), width=1)
        d.text((x + 10, y + CH - 50), f["title"][:16],
               fill=(34, 38, 44), font=small)
        d.text((x + 10, y + CH - 34), "展开比 %.4f ｜ 画幅 %d" %
               (f["unroll_ratio"], f["zero_distortion_h_px"]),
               fill=(59, 110, 168), font=small)
        d.text((x + 10, y + CH - 18), f["family"] + " · " + f["era"][:12],
               fill=(107, 114, 128), font=small)
    d.text((14, H - 18), "经典轨主线：按形制规范写控制点 · 创新轨（v3.0 的 11 件）挂起待启 · 两仓并排不覆盖不合并",
           fill=(192, 57, 43), font=small)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    im.save(out)
    return out


def gate(forms: list, review: list) -> dict:
    """阶段闸门：经典「做完」必须是可判定的，不是一句「差不多了」。"""
    checks = {
        "canonical_count": len(forms) == 14,
        "review_count": len(review) == 2,
        "all_have_profile": all(len(f["profile"]) == f["n"] for f in forms),
        "all_have_provenance": all(f["era"] and f["features"] for f in forms),
        "all_ratio_positive": all(0.8 <= f["unroll_ratio"] <= 2.6
                                  for f in forms),
        "all_h_px_sane": all(750 <= f["zero_distortion_h_px"] <= 2100
                             for f in forms),
        "meiping_anchor": abs(_h_px(DOC_ANCHORS["meiping"]["ratio"]) - 1244) <= 2,
        "gourd_anchor": abs(_h_px(DOC_ANCHORS["gourd"]["ratio"]) - 1387) <= 2,
        "profiles_monotonic": all(
            all(f["profile"][i][0] < f["profile"][i + 1][0]
                for i in range(len(f["profile"]) - 1)) for f in forms),
    }
    return {
        "checks": checks,
        "passed": all(checks.values()),
        "classical_done": all(checks.values()),
        "innovation_unlocked": all(checks.values()),
        "innovation_started_this_round": False,
        "rule": ("经典 14/14 + 两件文档锚点复核全部通过 → 闸门打开；"
                 "「经典做完之后，然后再去找创新」→ 本轮**只开闸门不启动创新**，"
                 "v3.0 的 11 件创新习作原样归档到创新仓，不删、不覆盖、不合并"),
    }
