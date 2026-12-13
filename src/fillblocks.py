#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fillblocks.py — 适用边界扩展：含「实心填充」参考图的增强层

发现（v1.6 第 13 轮）：kit 原本针对纯线框/白描参考图设计。
角色类线框图（如小鹿）含深蓝实心块（瞳仁、眉毛、鼻头、嘴、斑点、手脚末端），
骨架化会把块内纹理提成乱线团——这些线在原图上**都有暗像素支持**，
所以 support_ratio 判据完全抓不到，属于审核盲区。

本模块不改既有收敛链路，而是作为可选增强层：
  1. 按色相分离深蓝结构块（B−R > 45 且灰度 < 205）
  2. 块做闭运算 → findContours → 矢量闭合轮廓（独立 layer）
  3. 剔除交付路径中「短且落在块内」的骨架乱线，保留穿过块的长网格线
  4. 重新渲染 → 评分 → 视觉验收

输出仍是纯矢量、0 文字对象、可改色、按层隐藏。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import defaultdict

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svg_kit import Canvas, rectf  # noqa: E402
from compare import score, heatmap  # noqa: E402
from redraw import read_svg  # noqa: E402

DEF = {
    "blue_thresh": 45, "blue_min": 90, "gray_max": 205,
    "close_k": 5, "min_area": 150,
    "fill": "#8fa9cf", "fill_opacity": 0.55,
    "block_stroke": "#5b6f97", "block_width": 1.6,
    "prune_short": 14.0, "inside_tol": 2,
    "keep_long": 26.0,
}


def blue_blocks(A, cfg) -> np.ndarray:
    b, g, r = [A[:, :, i].astype(int) for i in range(3)]
    blue = ((b - r > cfg["blue_thresh"]) & (b > cfg["blue_min"])
            & ((b + g + r) / 3 < cfg["gray_max"]))
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE,
                                  (cfg["close_k"], cfg["close_k"]))
    # 轻微闭运算补抗锯齿缺口，但**不做全图连通合并**：
    # 相邻斑点若被连成一大块，会让背面整片变成淡蓝色块（v1.6 实测踩过）。
    blk = cv2.morphologyEx(blue.astype(np.uint8), cv2.MORPH_CLOSE, k)
    cnts, _ = cv2.findContours(blk, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    keep = np.zeros_like(blk)
    for c in cnts:
        if cv2.contourArea(c) >= cfg["min_area"]:
            cv2.drawContours(keep, [c], -1, 1, -1)
    return keep


def block_paths(blk: np.ndarray, cfg: dict) -> list:
    cnts, _ = cv2.findContours(blk, cv2.RETR_EXTERNAL,
                               cv2.CHAIN_APPROX_SIMPLE)
    out = []
    for c in cnts:
        if cv2.contourArea(c) < cfg["min_area"]:
            continue
        p = cv2.approxPolyDP(c, 0.8, True).reshape(-1, 2)
        if len(p) >= 3:
            out.append("M" + " L".join("%.2f %.2f" % (a, b) for a, b in p) + " Z")
    return out


def path_len(pts) -> float:
    return float(np.linalg.norm(np.diff(np.asarray(pts, float), axis=0), axis=1).sum())


def enhance(svg_path: str, ref: str, out_base: str, cfg: dict) -> dict:
    A = cv2.imread(ref)
    H, W = A.shape[:2]
    W_svg, H_svg, paths = read_svg(svg_path)
    blk = blue_blocks(A, cfg)
    dil = cv2.dilate(blk, np.ones((2 * cfg["inside_tol"] + 1,
                                   2 * cfg["inside_tol"] + 1), np.uint8)) > 0

    def inside_frac(pts) -> float:
        hit = 0
        for x, y in pts[::max(1, len(pts) // 12)]:
            xi, yi = int(round(x)), int(round(y))
            if 0 <= yi < H and 0 <= xi < W and dil[yi, xi]:
                hit += 1
        return hit / max(1, len(pts[::max(1, len(pts) // 12)]))

    kept, removed = [], 0
    for it in paths:
        L, f = path_len(it["pts"]), inside_frac(it["pts"])
        if f > 0.6 and L < cfg["prune_short"]:
            removed += 1
            continue
        kept.append(it)

    c = Canvas(W_svg, H_svg)
    c.add(rectf(0, 0, W_svg, H_svg, cfg.get("paper", "#fdfdfb")), "paper")
    # 结构块：填充 + 描边（独立层，可一键隐藏/改色）
    for d in block_paths(blk, cfg):
        c.add('<path d="%s" fill="%s" fill-opacity="%.2f" stroke="%s" '
              'stroke-width="%.2f" stroke-linejoin="round"/>'
              % (d, cfg["fill"], cfg["fill_opacity"],
                 cfg["block_stroke"], cfg["block_width"]), "blue_blocks")
    col = cfg.get("line_color", "#6a7fa8")
    counts = defaultdict(int)
    for it in kept:
        d = "M" + " L".join("%.2f %.2f" % (a, b) for a, b in it["pts"])
        # 曲线版路径的 d 含 C 控制点，直接复用原 d 更准
        c.add('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f" '
              'stroke-linecap="round" stroke-linejoin="round"/>'
              % (it.get("d", d), col, it["sw"]), it["layer"])
        counts[it["layer"]] += 1
    os.makedirs(os.path.dirname(out_base) or ".", exist_ok=True)
    files = c.export(out_base)

    s = score(ref, out_base + "_preview.png", bands=cfg.get("bands"),
              extract_thresh=cfg.get("threshold", 230))
    m = {"method": "fillblock_enhanced",
         "note": "深蓝结构块轮廓化为独立矢量层；剔除块内短骨架乱线。仍为纯矢量、0文字对象",
         "source_svg": svg_path,
         "blocks": len(block_paths(blk, cfg)),
         "kept_paths": len(kept), "removed_spurs": removed,
         "layers": {"blue_blocks": len(block_paths(blk, cfg)), **dict(counts)},
         "fidelity": s, "recolorable": True}
    with open(out_base + ".manifest.json", "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=2)
    files["manifest"] = out_base + ".manifest.json"
    return {"files": files, "manifest": m}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True)
    ap.add_argument("--ref", required=True)
    ap.add_argument("--config", default=None)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    cfg = {**DEF, **json.load(open(a.config, encoding="utf-8"))} if a.config else dict(DEF)
    r = enhance(a.source, a.ref, a.out, cfg)
    m = r["manifest"]
    print("blocks", m["blocks"], "kept", m["kept_paths"],
          "removed", m["removed_spurs"])
    print("chamfer", m["fidelity"]["chamfer"],
          "coverage", m["fidelity"]["coverage"],
          "ratio", m["fidelity"]["pixel_ratio"])


if __name__ == "__main__":
    main()
