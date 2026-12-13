#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
form_grammar.py — v3.0：把「器形创作」变成一套可书写、可回写、可查谱系的语法

用户要的是「直接去创作各种各样的形制」，所以主体必须是**我**：
不是等 AI 画几张图再反推，而是我先用 8 个形制参数写出一批新器形；
AI 只在后面做「评议 / 指导」，我再把意见回写成参数，生出下一代。

形制语法 10 个参数：
  mouth_r / mouth_style   口沿半径与样式（直 / 撇 / 花瓣）
  neck_v                  颈长（肩之前的竖直段）
  shoulder_v / shoulder_r 肩位与肩最大半径
  belly_v / belly_r       腹鼓位置与腹最大半径
  waist                   收腰深度（相对腹半径的缩减，0 = 无腰）
  foot_r / foot_style     足半径与样式（直 / 外撇 / 内收）
  facets                  棱数（0 / 6 / 8）

每个形制都带**创作档案**（dossier）：代际、父形、参数、指导事件、
修订次数、档案 sha256。用户说「丰富创作形制的过程」——
过程本身就是交付物，不只是最终那张图。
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
PARAMS = ["mouth_r", "mouth_style", "neck_v", "shoulder_v", "shoulder_r",
          "belly_v", "belly_r", "waist", "foot_r", "foot_style", "facets"]


def clamp(x, lo, hi):
    return max(lo, min(hi, float(x)))


def profile_from_params(p: dict, n_ctrl: int = 16) -> list:
    """参数 → 归一化 (v, r/H) 控制点 → 交给既有 3D 内核 catmull 插值。

    v=0 口沿，v=1 圈足；中间按「颈 → 肩 → 腹 → 腰 → 胫 → 足」分段。
    全程只用程序，不画一笔位图 —— 这是「我的创作」。
    """
    mr = clamp(p["mouth_r"], .08, .30)
    nv = clamp(p["neck_v"], .05, .30)
    sv = clamp(p["shoulder_v"], nv + .05, .55)
    sr = clamp(p["shoulder_r"], mr + .02, .40)
    bv = clamp(p["belly_v"], sv + .06, .88)
    br = clamp(p["belly_r"], sr * .7, .42)
    w = clamp(p["waist"], 0, .16)
    fr = clamp(p["foot_r"], .10, .30)

    # 口沿样式：撇口在顶端外扩、花瓣口做轻微波纹（由 facets 承担棱数）
    if p["mouth_style"] == "flared":
        r0 = mr * 1.22
    elif p["mouth_style"] == "petal":
        r0 = mr * 1.10
    else:
        r0 = mr

    # 关键 (v, r) 节点
    pts = [
        (0.00, r0),
        (nv * .35, mr),
        (nv, mr * 1.02),
        (nv + (sv - nv) * .45, mr + (sr - mr) * .55),
        (sv, sr),
        (sv + (bv - sv) * .5, sr + (br - sr) * .72),
        (bv, br),
    ]
    # 收腰段：在腹之后插一个内收节点（无腰则平滑过渡）
    wv = clamp(bv + .16, bv + .06, .94)
    wr = max(fr * .85, br - w)
    if w > .005:
        pts.append((wv, wr))
        pts.append((clamp(wv + .08, wv + .03, .97), wr + (br - wr) * .18))
    # 足部
    fv = .94
    if p["foot_style"] == "splayed":
        pts.append((fv, fr * .88))
        pts.append((1.0, fr * 1.12))
    elif p["foot_style"] == "recessed":
        pts.append((fv, fr * 1.10))
        pts.append((1.0, fr * .92))
    else:
        pts.append((fv, fr))
        pts.append((1.0, fr))

    # 等 v 重采样到 n_ctrl 点，保证单调
    vs = np.linspace(0, 1, n_ctrl)
    src_v = np.array([a for a, _ in pts], dtype=float)
    src_r = np.array([b for _, b in pts], dtype=float)
    order = np.argsort(src_v)
    src_v, src_r = src_v[order], src_r[order]
    # 去重 v（撇口/收腰可能产生相同 v）
    uv, idx = np.unique(src_v, return_index=True)
    ur = src_r[idx]
    rr = np.interp(vs, uv, ur)
    # 轻微三点平滑（不改变创作特征，只消掉折线毛刺）
    sm = np.convolve(rr, np.ones(3) / 3.0, mode="same")
    sm[0], sm[-1] = rr[0], rr[-1]
    return [[round(float(v), 4), round(max(float(r), .03), 4)]
            for v, r in zip(vs, sm)]


def case_from_form(f: dict) -> dict:
    """形制档案 → registry case（与既有 7 器型同格式）。"""
    return {
        "key": f["key"], "title": f["title"], "class": f["class"],
        "meta": f["meta"], "source_note": f["source_note"],
        "interp": "catmull", "rows": 30, "seg": 48,
        "facets": int(f["params"]["facets"]),
        "profile": profile_from_params(f["params"]),
        "inner_wall": {"wall_ratio": 0.035},
        "tube_extras": False, "pattern": True,
    }


def dossier(f: dict) -> dict:
    """创作档案：过程本身可查，不只有成品。"""
    blob = json.dumps({"params": f["params"], "parent": f["parent"],
                       "generation": f["generation"]},
                      ensure_ascii=False, sort_keys=True)
    return {
        "key": f["key"], "title": f["title"],
        "generation": f["generation"], "parent": f["parent"],
        "params": f["params"],
        "ai_guidance": f["ai_guidance"],
        "revision_count": f["revision_count"],
        "dossier_sha256": hashlib.sha256(blob.encode()).hexdigest(),
        "declaration": f["source_note"],
    }


# ---------------- 第一批：我原创的 8 个形制（generation 1） ----------------
def original_forms() -> list:
    def F(key, title, cls, meta, guidance, **kw):
        base = {"mouth_r": .16, "mouth_style": "straight", "neck_v": .14,
                "shoulder_v": .32, "shoulder_r": .28, "belly_v": .56,
                "belly_r": .30, "waist": 0.0, "foot_r": .18,
                "foot_style": "straight", "facets": 0}
        base.update(kw)
        return {"key": key, "title": title, "class": cls,
                "meta": meta, "params": base, "parent": None,
                "generation": 1, "ai_guidance": guidance,
                "revision_count": 0,
                "source_note": "程序化原创形制（form_grammar 语法生成，非实测剖面）"}

    return [
        F("tianqiu", "云肩天球瓶", "原创轨", "长直颈 · 球腹 · 无收腰 · 圈足内收",
          "无 AI 指导（我的第一笔）", neck_v=.26, shoulder_v=.38,
          shoulder_r=.26, belly_v=.62, belly_r=.335, foot_style="recessed"),
        F("danliu", "六棱胆瓶", "原创轨", "短颈 · 渐鼓胆腹 · 六棱 · 直足",
          "无 AI 指导", mouth_r=.12, neck_v=.20, shoulder_v=.36,
          shoulder_r=.22, belly_v=.60, belly_r=.285, foot_r=.16, facets=6),
        F("shuanggu", "双鼓收腰瓶", "原创轨", "双鼓 · 深收腰 · 撇口 · 外撇足",
          "无 AI 指导", mouth_style="flared", neck_v=.12,
          shoulder_v=.28, shoulder_r=.30, belly_v=.46, belly_r=.32,
          waist=.105, foot_style="splayed"),
        F("guanyin", "撇口观音瓶", "原创轨", "撇口 · 丰肩 · 收胫 · 直足",
          "无 AI 指导", mouth_style="flared", neck_v=.16,
          shoulder_v=.30, shoulder_r=.325, belly_v=.50, belly_r=.30,
          waist=.045, foot_r=.17),
        F("suantou", "八方蒜头瓶", "原创轨", "蒜头口 · 八方棱 · 短颈鼓腹",
          "无 AI 指导", mouth_r=.205, mouth_style="petal", neck_v=.13,
          shoulder_v=.30, shoulder_r=.29, belly_v=.55, belly_r=.315,
          foot_r=.19, facets=8),
        F("huagu", "束腰花觚", "原创轨", "大撇口 · 深束腰 · 外撇足 · 八方",
          "无 AI 指导", mouth_r=.27, mouth_style="flared", neck_v=.22,
          shoulder_v=.30, shoulder_r=.24, belly_v=.52, belly_r=.245,
          waist=.12, foot_r=.245, foot_style="splayed", facets=8),
        F("ruijian", "直筒锐肩罐", "原创轨", "直口 · 锐肩 · 筒腹 · 直足",
          "无 AI 指导", mouth_r=.19, neck_v=.07, shoulder_v=.19,
          shoulder_r=.305, belly_v=.55, belly_r=.305, waist=.012,
          foot_r=.225),
        F("ganlan", "橄榄瓶", "原创轨", "小口 · 上下收 · 中腹橄榄鼓 · 六棱",
          "无 AI 指导", mouth_r=.115, neck_v=.18, shoulder_v=.34,
          shoulder_r=.225, belly_v=.52, belly_r=.30, waist=.055,
          foot_r=.145, facets=6),
    ]


def lineage_png(forms: list, out: str) -> str:
    """代码自绘「形制谱系线图」——既是交付物，也是交给 AI 评议的输入底图。

    精确轮廓，不交给生图（统计/几何精确性优先）。
    """
    font = ImageFont.truetype(FONT, 17)
    small = ImageFont.truetype(FONT, 13)
    CW, CH = 250, 330
    cols = 4
    rows = math.ceil(len(forms) / cols)
    W, H = CW * cols, CH * rows + 56
    im = Image.new("RGB", (W, H), (250, 249, 245))
    d = ImageDraw.Draw(im)
    d.text((14, 12), "v3.0 · 我原创的形制谱系（程序化语法生成，交 AI 评议）",
           fill=(32, 36, 42), font=font)
    for i, f in enumerate(forms):
        x = (i % cols) * CW
        y = 56 + (i // cols) * CH
        d.rectangle([x + 5, y, x + CW - 5, y + CH - 8],
                    fill=(255, 255, 255), outline=(227, 230, 224))
        prof = f.get("profile_override") or \
            profile_from_params(f["params"], 60)
        cx, top, bot = x + CW / 2, y + 30, y + CH - 52
        h = bot - top
        rmax = max(r for _, r in prof) or 1
        sc = min(76 / rmax, h)
        left, right = [], []
        for v, r in prof:
            yy = top + v * h
            left.append((cx - r * sc, yy))
            right.append((cx + r * sc, yy))
        poly = left + right[::-1]
        d.line(poly + [poly[0]], fill=(43, 48, 56), width=2)
        d.line([(cx, y + 22), (cx, y + CH - 44)],
               fill=(201, 79, 61), width=1)
        d.text((x + 12, y + CH - 34), f["title"], fill=(34, 38, 44),
               font=small)
        d.text((x + 12, y + CH - 18), "gen%d · %s" %
               (f["generation"], f["ai_guidance"][:12]),
               fill=(107, 114, 128), font=small)
    d.text((14, H - 18), "同一套 10 参数语法 · 每个轮廓 30 点归一化剖面 · 单一 3D 内核车削",
           fill=(59, 110, 168), font=small)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    im.save(out)
    return out


def merge_registry(base_path: str, forms: list, out_path: str) -> dict:
    """新形制并入主产物 registry —— B20：成果必须回到可旋转 3D 里。"""
    with open(base_path, encoding="utf-8") as f:
        reg = json.load(f)
    keys = {c["key"] for c in reg["cases"]}
    for f in forms:
        if f["key"] in keys:
            reg["cases"] = [c for c in reg["cases"]
                            if c["key"] != f["key"]]
        reg["cases"].append(case_from_form(f))
    reg["schema"] = 4
    reg["note"] = ("v3.0：v2.9 七器型 + 程序化原创 / AI 指导 / 双向提升"
                   "共 %d 个新形制；全部同一 3D 内核，推断与实测分开标注。"
                   % len(forms))
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(reg, f, ensure_ascii=False, indent=2)
    return {"path": out_path, "total": len(reg["cases"]),
            "new": len(forms), "keys": [c["key"] for c in reg["cases"]]}
