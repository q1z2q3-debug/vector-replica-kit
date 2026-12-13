#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
motif_library.py — v3.0：纹饰「慢慢丰富」，不是一次性铺满

用户要的是渐进。所以把六层纹带做成**可逐层替换的单元库**：
每层 3 个候选画法（基础 / AI 灵感变体 / 收敛变体），
按三轮逐步激活，每一轮都留「新增了什么、谁建议的、接缝比多少」。

  round 1  6 个基础单元（我原有六层）
  round 2  +3 个变体（AI 新纹样灵感图评议后加入）
  round 3  +2 个变体（AI 收敛评议后加入，密度回调）

产出的组合卷直接接回可旋转 3D 页的母本槽位（B20：不另开新页）。
接缝比仍用同一 0.68–1.21 判据逐轮实测，一个数不动。
"""
from __future__ import annotations

import base64
import contextlib
import io
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d_ab   # noqa: E402
import ai_art      # noqa: E402

PAPER = (250, 249, 245)
BAND_NAMES = ["口沿回纹", "肩部蕉叶", "如意云肩",
              "腹部主纹", "变形莲瓣", "海水江崖足"]
ASSETS = os.path.join(ROOT, "examples/v30/assets")

# 每层 3 个候选：基础 / 灵感 / 收敛。scale 控制器改密度，不改函数本体。
VARIANTS = {
    0: [("回纹方格", "base", 1.00), ("方胜盘长", "inspire", 1.28),
        ("细密回纹", "converge", 1.55)],
    1: [("蕉叶", "base", 1.00), ("折枝果叶", "inspire", 0.82),
        ("双层蕉叶", "converge", 1.22)],
    2: [("如意云肩", "base", 1.00), ("卷云磬纹", "inspire", 0.88),
        ("简云肩", "converge", 0.72)],
    3: [("缠枝团花", "base", 1.00), ("海水托珠", "inspire", 0.70),
        ("疏朗主纹", "converge", 0.58)],
    4: [("变形莲瓣", "base", 1.00), ("缠枝灵芝", "inspire", 1.25),
        ("简莲瓣", "converge", 0.85)],
    5: [("海水江崖", "base", 1.00), ("冰裂落花", "inspire", 0.78),
        ("细波", "converge", 1.35)],
}

# 三轮渐进：每轮激活的 (层, 变体序号)，以及建议来源
ROUNDS = [
    {"round": 1, "activate": [(i, 0) for i in range(6)],
     "added": 6, "source": "我原有六层程序母本（无 AI 指导）",
     "note": "起点：六层各 1 个基础单元"},
    {"round": 2, "activate": [(0, 1), (1, 1), (3, 1)],
     "added": 3, "source": "AI 新纹样单元灵感长卷",
     "note": "按 AI 给的方胜盘长 / 折枝果叶 / 海水托珠，加入 3 个可替换变体"},
    {"round": 3, "activate": [(2, 2), (4, 2), (5, 2)],
     "added": 3, "source": "AI 纹样收敛评议图",
     "note": "按收敛意见把密度回调：简云肩 / 简莲瓣 / 细波，再入 3 个变体"},
]

AI_MOTIF_PROVENANCE = {
    "AI灵感_新纹样单元.png": {
        "seed": 6, "kind": "Text2Image",
        "url": "http://yb.woa.com/4zsMFTnyJ9H", "gen_id": "aa05881b2cb0",
        "prompt": "2:1 青花新纹样单元库：方胜盘长/折枝石榴桃实/卷云磬纹/海水托宝珠/缠枝灵芝/冰裂落花，等距重复相位一致",
        "role": "纹样单元灵感（round 2 依据）"},
    "AI评议_纹样收敛.png": {
        "seed": 4, "kind": "Image2Image(灵感图)",
        "url": "http://yb.woa.com/AV6qSxBDtMQ", "gen_id": "1c35abde1fcb",
        "prompt": "评议六层长卷：单元减到克制密度、主纹减为四组加大留白、层界更清晰、便于逐层替换组合",
        "role": "纹样收敛评议（round 3 依据）"},
}


def active_variants(upto_round: int) -> dict:
    """到第 N 轮为止，每层当前生效的变体序号。"""
    cur = {i: 0 for i in range(6)}
    for r in ROUNDS:
        if r["round"] > upto_round:
            break
        for band, var in r["activate"]:
            cur[band] = var
    return cur


@contextlib.contextmanager
def _blue(blue):
    ob, obl = wire3d_ab.BLUE, wire3d_ab.BLUE_L
    c = tuple(int(max(0, min(255, v))) for v in blue)
    wire3d_ab.BLUE = c
    wire3d_ab.BLUE_L = tuple(int(min(255, v + 62)) for v in c)
    try:
        yield
    finally:
        wire3d_ab.BLUE, wire3d_ab.BLUE_L = ob, obl


def compose(upto_round: int, W: int = 2048, H: int = 1244,
            k: int = 24, edges: list | None = None,
            blue: list | None = None) -> dict:
    """按第 N 轮的激活单元重绘六层 → 程序等分闭合 → 接缝比实测。"""
    period = W - k
    edges = edges or [0.0, .075, .20, .32, .74, .87, 1.0]
    blue = blue or [38.0, 74.0, 126.0]
    im = Image.new("RGB", (W, H), PAPER)
    x = np.arange(W, dtype=np.float64)
    t = ((x / period * 4.0) + .25) % 1.0
    tri = 1.0 - 2.0 * np.abs(2.0 * t - 1.0)
    ink = 26.0 * (tri + 1.0) / 2.0
    base = np.empty((H, W, 3), dtype=np.uint8)
    for c in range(3):
        base[:, :, c] = np.uint8(np.clip(250 - ink[None, :], 0, 255))
    im.paste(Image.fromarray(base, "RGB"))
    d = ImageDraw.Draw(im)
    cur = active_variants(upto_round)
    fns = [wire3d_ab.huiwen_band, wire3d_ab.banana_leaf, wire3d_ab.ruyi,
           wire3d_ab.main_motif, wire3d_ab.lotus, wire3d_ab.waves]
    targets = [period / max(H * (edges[1] - edges[0]), 1), 14, 10, 6, 16, 48]
    used = []
    with _blue(blue):
        for idx, fn in enumerate(fns):
            var = cur[idx]
            name, kind, scale = VARIANTS[idx][var]
            y0, y1 = int(edges[idx] * H), int(edges[idx + 1] * H)
            d.line([(0, y0), (W, y0)], fill=(224, 226, 220), width=1)
            d.line([(0, y1), (W, y1)], fill=(224, 226, 220), width=1)
            n = wire3d_ab.fit_n(targets[idx] * scale, period)
            step = period / n
            for i in range(math.ceil(W / step)):
                x0 = i * step
                if idx == 0:
                    fn(d, x0, y0, x0 + step, y1, unit_h=float(step))
                elif idx == 5:
                    fn(d, x0, y0, x0 + step, y1,
                       n=max(1, int(round(step / 44.0))))
                else:
                    fn(d, x0, y0, x0 + step, y1, n=1)
            used.append({"band": BAND_NAMES[idx], "variant": name,
                         "kind": kind, "index": var, "units": n})
    full = np.asarray(im, dtype=np.uint8)[:, :period, :]
    cal = ai_art.calibrate(full)
    closed = ai_art._blend_seam(full, cal["best"]["k"],
                                cal["best"]["strength"])
    seam = wire3d_ab.seam_ratio(closed)
    buf = io.BytesIO()
    closed.save(buf, format="JPEG", quality=84, optimize=True)
    return {
        "image": closed,
        "data_uri": "data:image/jpeg;base64," +
                    base64.b64encode(buf.getvalue()).decode("ascii"),
        "bytes": len(buf.getvalue()), "seam": seam,
        "calibration": {"k": cal["best"]["k"],
                        "strength": cal["best"]["strength"],
                        "scan_rows": len(cal["table"]),
                        "judge_interval": cal["judge_interval"]},
        "round": upto_round, "active": cur, "used": used,
        "rounds_done": sum(1 for r in ROUNDS if r["round"] <= upto_round),
        "variants_ever_activated": sum(
            len(r["activate"]) for r in ROUNDS
            if r["round"] <= upto_round),
        "note": "逐轮激活；等分/闭合/相位由程序负责，判据区间未改",
    }


def provenance() -> dict:
    import hashlib
    out = {}
    for n, meta in AI_MOTIF_PROVENANCE.items():
        p = os.path.join(ASSETS, n)
        with open(p, "rb") as f:
            sha = hashlib.sha256(f.read()).hexdigest()
        with Image.open(p) as im:
            size = list(im.size)
        out[n] = {**meta, "sha256": sha, "size": size,
                  "frozen_on_disk": True,
                  "declaration": "生成推断（AI 纹样意见，非真迹）"}
    return out


def build_all_motifs() -> dict:
    """三轮全跑：轨迹 + round2/round3 两个新母本。"""
    import hashlib
    rounds = []
    for r in ROUNDS:
        c = compose(r["round"])
        p = os.path.join(ROOT, "examples/v30/forms",
                         "纹饰_round%d.png" % r["round"])
        c["image"].save(p, format="PNG", optimize=True)
        rounds.append({
            "round": r["round"], "added": r["added"],
            "source": r["source"], "note": r["note"],
            "seam": c["seam"], "calibration": c["calibration"],
            "used": c["used"],
            "png": os.path.relpath(p, ROOT),
            "sha256": hashlib.sha256(open(p, "rb").read()).hexdigest(),
            "data_uri": c["data_uri"], "bytes": c["bytes"],
        })
    return {"rounds": rounds, "provenance": provenance(),
            "variants": {str(k): [list(v) for v in vs]
                         for k, vs in VARIANTS.items()},
            "band_names": BAND_NAMES,
            "judge_interval": [0.68, 1.21],
            "declaration": ("纹样由程序绘制；AI 图只作单元灵感与收敛意见，"
                            "均为生成推断、非真迹；逐轮接缝比同判据实测")}
