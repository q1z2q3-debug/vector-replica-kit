#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
audit.py — 瑕疵审核：把「有点脏」变成一张可勾选的清单

元认知第 11 轮。直接描摹版达到几何级 1:1 后，剩余问题不再是「像不像」，
而是骨架化伪影与渲染线宽偏差。核心判据：**原图是唯一裁判**——
一条折线若在原图线像素掩膜（tol 容差膨胀）上找不到支持，它就是伪影而非原图信息。

审核项
------
1. 短毛刺：长度 < prune_candidate 且原图支持率低的末端边
2. 碎段：极短路径、孤立端点
3. 线宽偏差：产物/原图线像素比、原图平均线宽
4. 三格分区差异是否均衡（局部瑕疵会抬高某一格）
5. 覆盖率与 Chamfer（防止优化瑕疵反而伤害 1:1）
"""
from __future__ import annotations

import argparse
import json
import os
import math
import sys
from collections import Counter

import cv2
import numpy as np

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from compare import extract_wire, score, _scaled_boxes  # noqa: E402
from trace_lines import skeleton_polylines, BANDS  # noqa: E402


def path_length(p) -> float:
    return float(np.linalg.norm(np.diff(np.asarray(p, float), axis=0), axis=1).sum())


def support_ratio(p, ref_mask: np.ndarray, tol: int = 2) -> float:
    """折线沿途采样点在「原图线像素膨胀 tol」内的覆盖率。"""
    dil = cv2.dilate(ref_mask.astype(np.uint8),
                     np.ones((2 * tol + 1, 2 * tol + 1), np.uint8)) > 0
    a = np.asarray(p, float)
    pts = []
    for i in range(len(a) - 1):
        p0, p1 = a[i], a[i + 1]
        n = max(1, int(np.linalg.norm(p1 - p0)))
        for t in np.linspace(0, 1, n, endpoint=False):
            pts.append(p0 + (p1 - p0) * t)
    pts.append(a[-1])
    if not pts:
        return 0.0
    hit = 0
    for x, y in pts:
        xi, yi = int(round(x)), int(round(y))
        if 0 <= yi < dil.shape[0] and 0 <= xi < dil.shape[1] and dil[yi, xi]:
            hit += 1
    return hit / len(pts)


def jitter(paths) -> dict:
    """阶梯锯齿度：单位长度的方向变化量。

    骨架化抗锯齿边缘会产生 1px 阶梯（大量 ~45°/90° 微转向），
    eps2=0 时全部保留，视觉上表现为「线发毛」。
    """
    turns, total = 0.0, 0.0
    for p in paths:
        a = np.asarray(p, float)
        if len(a) < 3:
            continue
        v = np.diff(a, axis=0)
        L = np.linalg.norm(v, axis=1)
        total += L.sum()
        for i in range(len(v) - 1):
            if L[i] < 1e-6 or L[i + 1] < 1e-6:
                continue
            cs = float(np.dot(v[i], v[i + 1]) / (L[i] * L[i + 1]))
            turns += math.acos(max(-1.0, min(1.0, cs)))
    return {"turn_per_px": round(float(turns / max(float(total), 1.0)), 4),
            "total_turn_rad": round(float(turns), 1),
            "total_len": round(float(total), 1)}


def wire_width_stats(ref_mask: np.ndarray) -> dict:
    """原图线宽：逐行连续暗像素段长度分布。"""
    runs = []
    for y in range(300, 850, 5):
        xs = np.where(ref_mask[y, :])[0]
        if len(xs) < 2:
            continue
        st, pr = xs[0], xs[0]
        for x in xs[1:]:
            if x - pr > 1:
                runs.append(pr - st + 1)
                st = x
            pr = x
        runs.append(pr - st + 1)
    c = Counter(runs)
    return {"mean": round(float(np.mean(runs)), 2),
            "median": float(np.median(runs)),
            "top": [[int(L), int(n)] for L, n in c.most_common(6)]}


def audit(ref: str, out_png: str, cfg: dict, tol: int = 2,
          short_len: float = 12.0, manifest_path: str | None = None) -> dict:
    A = cv2.imread(ref)
    mask = extract_wire(A, cfg.get("threshold", 235))
    paths = skeleton_polylines(mask, eps=cfg.get("eps", 0.5),
                               min_len=cfg.get("min_len", 3),
                               prune=cfg.get("prune", 0))
    lengths = [path_length(p) for p in paths]
    # 优化版路径经过拼接/简化：几何裁判仍用原始骨架，但路径统计以产物为准
    refined = None
    if manifest_path and os.path.exists(manifest_path):
        refined = json.load(open(manifest_path, encoding="utf-8"))
    is_refined = bool(refined and refined.get("raw_path_count"))
    n_paths = refined["path_count"] if is_refined else len(paths)
    med_len = refined["median_path_len"] if is_refined else float(np.median(lengths))
    jit = refined.get("jitter", {}).get("turn_per_px") if is_refined \
        else jitter(paths)["turn_per_px"]
    ratios = [support_ratio(p, mask, tol) for p in paths]

    # 末端点度数：判断是不是「悬空毛刺」
    ep = Counter()
    for p in paths:
        for q in (tuple(np.round(p[0], 1)), tuple(np.round(p[-1], 1))):
            ep[q] += 1
    dangling = sum(1 for q, n in ep.items() if n == 1)

    susp = [i for i, (L, r) in enumerate(zip(lengths, ratios))
            if L < short_len and r < 0.85]
    short = [i for i, L in enumerate(lengths) if L < 6]
    low_support = [i for i, r in enumerate(ratios) if r < 0.6]

    s = score(ref, out_png, bands=cfg.get("bands"),
              extract_thresh=cfg.get("threshold", 235))
    centers = cfg.get("centers", [405, 1032, 1680])
    gates = cfg.get("gates", {})
    cmax = gates.get("chamfer_max", 1.0)
    cmin = gates.get("coverage_min", 0.98)
    return {
        "gates": {"chamfer_max": cmax, "coverage_min": cmin},
        "scope": "refined_paths" if is_refined else "raw_skeleton",
        "path_count": n_paths,
        "raw_path_count": len(paths),
        "path_reduction": round(1 - n_paths / len(paths), 3) if is_refined else 0.0,
        "length": {"min": round(min(lengths), 2),
                   "p10": round(float(np.percentile(lengths, 10)), 2),
                   "median_raw": round(float(np.median(lengths)), 2),
                   "median_delivered": med_len,
                   "max": round(max(lengths), 2),
                   "total": round(sum(lengths), 1)},
        "support": {"mean": round(float(np.mean(ratios)), 4),
                    "p01": round(float(np.percentile(ratios, 1)), 4),
                    "below_0.6": len(low_support)},
        "defects": {
            "suspected_spurs": len(susp),
            "spur_length_total_px": round(sum(lengths[i] for i in susp), 1),
            "very_short_paths": len(short),
            "dangling_endpoints": dangling,
        },
        "wire_width": wire_width_stats(mask),
        "jitter": {"turn_per_px": jit, "ok": jit <= 0.28},
        "fidelity": s,
        "band_imbalance": round(max(s["bands"].values()) - min(s["bands"].values()), 3),
        "verdict": {
            "chamfer_ok": s["chamfer"] <= cmax,
            "coverage_ok": s["coverage"]["ref_covered"] >= cmin,
            "width_ok": abs(s["pixel_ratio"] - 1.0) <= 0.45,
            "spurs_ok": len(susp) <= 20,
            "jitter_ok": jit <= 0.28,
            "editability_ok": (not is_refined) or (1 - n_paths / len(paths)) >= 0.20,
        },
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--manifest", default=None,
                    help="优化版产物 manifest，用于按交付路径口径审核")
    a = ap.parse_args()
    cfg = json.load(open(a.config, encoding="utf-8"))
    print(json.dumps(audit(a.ref, a.out, cfg, manifest_path=a.manifest),
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
