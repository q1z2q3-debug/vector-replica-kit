#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
design_genome.py — v2.8：把「设计能力」拆成可量化、可回写、可迭代的基因组

用户要的不是「再用 AI 多画几张」，而是 **AI 的设计判断反过来改写我的
程序化设计规则**，并且一轮一轮持续精进。所以这一层做两件以前没做的事：

1. extract_genome：从任意 AI 长卷里**量化提取设计判断**
   - 六层带界比例（行墨量投影的梯度峰 → AI 认为的层节奏）
   - 每层墨量密度、横向重复周期、钴蓝主色与分水浓淡、
     边缘复杂度、留白率
2. render_from_genome：用基因组**参数化重绘**六层纹带
   - 层高不再硬编码、单元数按密度反馈、蓝色按 AI 主色
   - 等分/闭合/相位仍交给程序（仓库口径），接缝比仍用同一判据实测

于是「AI 指导我的设计」不再是修辞：genome 数值变了 → 生成器参数变了 →
出图变了 → 轨迹可逐代复查。审美是否「更好」不在机器判据内，如实不宣称。

单变量：v2.6 的 make_pattern / BLUE 常量一个字节不改，本模块独立派生。
"""
from __future__ import annotations

import base64
import contextlib
import io
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d_ab   # noqa: E402
import ai_art      # noqa: E402

PAPER = (250, 249, 245)
BAND_NAMES = ["口沿回纹", "肩部蕉叶", "如意云肩",
              "腹部主纹", "变形莲瓣", "海水江崖足"]


# ---------------- 提取：AI 图里读出的设计判断 ----------------
def ink_mask(im: Image.Image) -> np.ndarray:
    a = np.asarray(im.convert("RGB"), dtype=np.int16)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    return ((b - r) > 18) & (b >= g - 8) & (r < 225)


def band_edges(im: Image.Image, n_bands: int = 6) -> list:
    """行墨量投影 → 平滑 → 局部梯度峰 = AI 给出的层节奏。

    这 5 个内边界是「AI 对层高比例的设计意见」，不是我从前硬编码的
    (0.075, 0.20, 0.32, 0.74, 0.87)。
    """
    mask = ink_mask(im)
    row = mask.mean(axis=1).astype(float)
    k = np.ones(31) / 31.0
    sm = np.convolve(row, k, mode="same")
    d = np.abs(np.diff(sm))
    n = len(d)
    lo, hi = int(n * .05), int(n * .95)
    cand = []
    win = max(8, int(n * .012))
    for i in range(lo, hi):
        if d[i] >= d[max(lo, i - win):min(hi, i + win)].max() - 1e-12:
            cand.append((float(d[i]), i / float(n)))
    cand.sort(reverse=True)
    chosen = []
    for _, pos in cand:
        if all(abs(pos - p) > .062 for p in chosen):
            chosen.append(pos)
        if len(chosen) == n_bands - 1:
            break
    edges = [0.0] + sorted(chosen) + [1.0]
    # 兜底：AI 图节奏太弱时退回等分，不伪造
    if len(edges) != n_bands + 1:
        edges = [i / n_bands for i in range(n_bands + 1)]
    return [round(float(x), 4) for x in edges]


def band_ink(im: Image.Image, edges: list) -> list:
    mask = ink_mask(im)
    h = mask.shape[0]
    out = []
    for i in range(len(edges) - 1):
        y0, y1 = int(edges[i] * h), int(edges[i + 1] * h)
        out.append(round(float(mask[y0:y1].mean()), 4) if y1 > y0 else 0.0)
    return out


def period_px(im: Image.Image, W: int = 2048) -> int:
    a = np.asarray(im.convert("RGB").resize((W, 512), Image.LANCZOS))
    r, g, b = (a[:, :, i].astype(float) for i in range(3))
    col = ((b - r).clip(0) + (b - g).clip(0)).mean(axis=0)
    c = col - col.mean()
    ac = np.correlate(c, c, "full")[len(c) - 1:]
    lo, hi = int(W / 14), int(W / 3)
    return int(lo + np.argmax(ac[lo:hi]))


def extract_genome(im: Image.Image, name: str = "unknown") -> dict:
    edges = band_edges(im)
    mask = ink_mask(im)
    a = np.asarray(im.convert("RGB"), dtype=np.float64)
    px = a[mask]
    if len(px):
        blue = [round(float(x), 1) for x in px.mean(axis=0)]
        lum = px.mean(axis=1)
        spread = round(float(lum.std()), 2)
    else:
        blue, spread = [38.0, 74.0, 126.0], 0.0
    gray = cv2.cvtColor(np.asarray(im.convert("RGB")),
                        cv2.COLOR_RGB2GRAY)
    edge = cv2.Canny(gray, 40, 120)
    return {
        "name": name,
        "band_edges": edges,
        "band_ink": band_ink(im, edges),
        "period_px": period_px(im),
        "blue_mean": blue,
        "blue_spread": spread,
        "edge_density": round(float((edge > 0).mean()), 5),
        "negative_ratio": round(1.0 - float(mask.mean()), 4),
        "judge": ("由 AI 图像实测反推的设计参数；是「生成推断的设计意见」，"
                  "不是实测器物数据，也不是审美评分"),
    }


def baseline_genome() -> dict:
    """gen0：v2.6 程序母本的人工设定（未吸收任何 AI 指导）。"""
    return {
        "name": "gen0 · 程序基线",
        "band_edges": [0.0, 0.075, 0.20, 0.32, 0.74, 0.87, 1.0],
        "band_ink": [0.06, 0.09, 0.07, 0.13, 0.08, 0.10],
        "period_px": 253,
        "blue_mean": [38.0, 74.0, 126.0],
        "blue_spread": 32.0,
        "edge_density": 0.030,
        "negative_ratio": 0.82,
        "judge": "人工设定基线，用于度量 AI 指导带来的参数位移",
    }


# ---------------- 融合：把 AI 指导写回设计规则 ----------------
def blend(a: dict, b: dict, w: float, name: str) -> dict:
    """线性吸收：w=0 全保留自己，w=1 全采纳 AI 意见。

    只融合可数值化的字段；edges 插值后强制单调递增，避免画出负高度带。
    """
    def mix(x, y):
        return round(float(x) * (1 - w) + float(y) * w, 4)
    edges = [mix(x, y) for x, y in zip(a["band_edges"], b["band_edges"])]
    edges[0], edges[-1] = 0.0, 1.0
    for i in range(1, len(edges)):
        edges[i] = max(edges[i], edges[i - 1] + .035)
    edges[-1] = 1.0
    return {
        "name": name,
        "band_edges": edges,
        "band_ink": [mix(x, y) for x, y in zip(a["band_ink"], b["band_ink"])],
        "period_px": int(round(mix(a["period_px"], b["period_px"]))),
        "blue_mean": [mix(x, y) for x, y in zip(a["blue_mean"], b["blue_mean"])],
        "blue_spread": mix(a["blue_spread"], b["blue_spread"]),
        "edge_density": mix(a["edge_density"], b["edge_density"]),
        "negative_ratio": mix(a["negative_ratio"], b["negative_ratio"]),
        "absorbed_from": b["name"], "absorb_weight": round(w, 3),
        "parent": a["name"],
        "judge": "设计参数被 AI 反馈改写；审美优劣不在机器判据内",
    }


def genome_delta(a: dict, b: dict) -> float:
    """两代设计基因的可度量位移（用于证明「吸收确实发生」，不是口号）。"""
    e = sum(abs(x - y) for x, y in zip(a["band_edges"], b["band_edges"]))
    i = sum(abs(x - y) for x, y in zip(a["band_ink"], b["band_ink"]))
    c = sum(abs(x - y) for x, y in zip(a["blue_mean"], b["blue_mean"])) / 255.0
    return round(float(e + i + c), 5)


# ---------------- 重绘：基因组驱动的程序化纹带 ----------------
@contextlib.contextmanager
def _blue(blue):
    """临时替换绘制色，退出恢复 —— 不改 v2.6 模块常量。"""
    ob, obl = wire3d_ab.BLUE, wire3d_ab.BLUE_L
    c = tuple(int(max(0, min(255, v))) for v in blue)
    wire3d_ab.BLUE = c
    wire3d_ab.BLUE_L = tuple(int(min(255, v + 62)) for v in c)
    try:
        yield
    finally:
        wire3d_ab.BLUE, wire3d_ab.BLUE_L = ob, obl


def render_from_genome(g: dict, W: int = 2048, H: int = 1244,
                       k: int = 24) -> dict:
    """用 genome 的层高 / 密度 / 主色重绘六层；等分闭合仍由程序负责。

    返回渲染图 + 接缝标定（同一 0.68–1.21 判据，逐代都测，不放宽）。
    """
    period = W - k
    im = Image.new("RGB", (W, H), PAPER)
    # 三角波分水底：与 v2.7 同一口径，保证邻列中位差可测
    x = np.arange(W, dtype=np.float64)
    t = ((x / period * 4.0) + 0.25) % 1.0
    tri = 1.0 - 2.0 * np.abs(2.0 * t - 1.0)
    ink = 26.0 * (tri + 1.0) / 2.0
    base = np.empty((H, W, 3), dtype=np.uint8)
    for c in range(3):
        base[:, :, c] = np.uint8(np.clip(250 - ink[None, :], 0, 255))
    im.paste(Image.fromarray(base, "RGB"))
    d = ImageDraw.Draw(im)
    edges = g["band_edges"]
    fns = [wire3d_ab.huiwen_band, wire3d_ab.banana_leaf, wire3d_ab.ruyi,
           wire3d_ab.main_motif, wire3d_ab.lotus, wire3d_ab.waves]
    targets = [period / max(H * (edges[1] - edges[0]), 1), 14, 10, 6, 16, 48]
    with _blue(g["blue_mean"]):
        for idx, (fn, tgt) in enumerate(zip(fns, targets)):
            y0, y1 = int(edges[idx] * H), int(edges[idx + 1] * H)
            d.line([(0, y0), (W, y0)], fill=(224, 226, 220), width=1)
            d.line([(0, y1), (W, y1)], fill=(224, 226, 220), width=1)
            # 密度反馈：AI 给的该层墨量越高 → 单元数越大
            density = g["band_ink"][idx] if idx < len(g["band_ink"]) else .08
            tgt = tgt * (0.72 + min(density, .30) * 3.0)
            n = wire3d_ab.fit_n(tgt, period)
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
    full = np.asarray(im, dtype=np.uint8)[:, :period, :]
    cal = ai_art.calibrate(full)
    closed = ai_art._blend_seam(full, cal["best"]["k"], cal["best"]["strength"])
    seam = wire3d_ab.seam_ratio(closed)
    buf = io.BytesIO()
    closed.save(buf, format="JPEG", quality=84, optimize=True)
    return {"image": closed,
            "data_uri": "data:image/jpeg;base64," +
                        base64.b64encode(buf.getvalue()).decode("ascii"),
            "bytes": len(buf.getvalue()), "seam": seam,
            "calibration": {"k": cal["best"]["k"],
                            "strength": cal["best"]["strength"],
                            "scan_rows": len(cal["table"]),
                            "judge_interval": cal["judge_interval"]},
            "bands": BAND_NAMES,
            "note": "层高/密度/主色由 genome 驱动，等分与闭合由程序驱动"}


def png_bytes(im: Image.Image) -> bytes:
    b = io.BytesIO()
    im.save(b, format="PNG", optimize=True)
    return b.getvalue()
