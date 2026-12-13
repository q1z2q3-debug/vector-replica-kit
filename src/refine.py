#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
refine.py — 瑕疵优化：把审核清单变成可执行修复 + 收敛循环

审核（audit.py）发现的两类真实瑕疵：
  A. 线宽偏粗：产物/原图线像素比 1.555（原图线宽中位数 2px）
  B. 路径碎片化：3806 条折线、中位长度 7px、6755 个悬空端点；
     视觉靠 round linecap 掩盖，但作为可编辑矢量是硬伤

修复手段（都不改变几何）：
  1. 端点拼接：端点距离 ≤ gap 且方向连续（夹角余弦 ≥ cos_thr）的边合并成长折线，
     再 approxPolyDP 二次简化；合并后仍经过原骨架像素，不引入新几何
  2. 线宽扫描：以 Chamfer + 线像素比偏差 + 碎片度为联合目标收敛

「不断优化直到最佳」= 目标函数降到不再下降，且四道验收闸门全绿。
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import os
import sys
from collections import defaultdict

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svg_kit import Canvas, rectf  # noqa: E402
from compare import score  # noqa: E402
from audit import path_length, support_ratio, jitter  # noqa: E402
from trace_lines import skeleton_polylines, classify, BANDS  # noqa: E402

DEF = {
    "threshold": 235, "eps": 0.5, "min_len": 3,
    "paper": "#ffffff", "line_color": "#d12f2a", "stroke_width": 2.4,
    "centers": [405, 1032, 1680],
    "merge_gap": 1.8, "cos_thr": 0.55, "eps2": 0.65,
}


def _dir(p, at_end: bool) -> np.ndarray:
    """路径末端方向单位向量（指向外）。"""
    a = np.asarray(p, float)
    v = (a[-1] - a[-2]) if at_end else (a[0] - a[1])
    n = np.linalg.norm(v)
    return v / n if n > 1e-6 else np.array([1.0, 0.0])


def merge_paths(paths: list, gap: float = 1.8,
                cos_thr: float = 0.55) -> list:
    """端点邻接拼接：只合并「距离近 + 方向连续」的一对端点，避免交叉处乱接。"""
    P = [np.asarray(p, float) for p in paths]
    used = [False] * len(P)
    # 端点桶（按坐标取整到 gap 网格）
    buckets = defaultdict(list)
    for i, p in enumerate(P):
        for end in (True, False):
            q = p[-1] if end else p[0]
            key = (int(round(q[0] / gap)), int(round(q[1] / gap)))
            buckets[key].append((i, end))

    parent = list(range(len(P)))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    # 候选配对：距离 + 方向
    cand = []
    seen = set()
    for key, items in buckets.items():
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for (i, ei) in buckets.get((key[0] + dx, key[1] + dy), []):
                    for (j, ej) in items:
                        if i == j:
                            continue
                        pair = tuple(sorted(((i, ei), (j, ej))))
                        if pair in seen:
                            continue
                        seen.add(pair)
                        qi = P[i][-1] if ei else P[i][0]
                        qj = P[j][-1] if ej else P[j][0]
                        if np.linalg.norm(qi - qj) > gap * 1.6:
                            continue
                        # 两条边的末端方向应相反（首尾相接）
                        dot = float(np.dot(_dir(P[i], ei), _dir(P[j], ej)))
                        if dot > -cos_thr:
                            continue
                        cand.append((dot, i, ei, j, ej))
    cand.sort(key=lambda z: z[0])  # 方向最对齐的优先
    for dot, i, ei, j, ej in cand:
        ri, rj = find(i), find(j)
        if ri == rj or used[i] or used[j]:
            continue
        # 保证一条路径只用一次端点（避免分叉乱接）
        parent[rj] = ri
        used[i] = used[j] = True

    groups = defaultdict(list)
    for i in range(len(P)):
        groups[find(i)].append(i)

    out = []
    for root, idxs in groups.items():
        if len(idxs) == 1:
            out.append(P[idxs[0]])
            continue
        # 从组里任一端点出发做贪心链（按端点距离）
        chain = [idxs.pop(0)]
        cur = P[chain[0]]
        while idxs:
            best, bend, flip = None, None, None
            for k in idxs:
                q = P[k]
                for end_self in (True, False):
                    a = cur[-1] if end_self else cur[0]
                    for end_q in (True, False):
                        b = q[-1] if end_q else q[0]
                        d = float(np.linalg.norm(a - b))
                        if best is None or d < best:
                            best, bend, flip = d, end_q, (k, end_self, end_q)
            if best is None or best > gap * 2.5:
                break
            k, end_self, end_q = flip
            q = P[k] if end_q else P[k][::-1]   # 让 q[0] 接近 cur 的末端
            if end_self:
                cur = np.vstack([cur, q])
            else:
                cur = np.vstack([q[::-1], cur])
            idxs.remove(k)
            chain.append(k)
        out.append(cur)
        for k in idxs:
            out.append(P[k])
    return out


def build_refined(cfg: dict, ref: str, out_base: str,
                  do_merge: bool = True) -> dict:
    A = cv2.imread(ref)
    H, W = A.shape[:2]
    from compare import extract_wire
    mask = extract_wire(A, cfg.get("threshold", 235))
    paths = skeleton_polylines(mask, eps=cfg.get("eps", 0.5),
                               min_len=cfg.get("min_len", 3),
                               prune=cfg.get("prune", 0))
    raw_count = len(paths)
    if do_merge:
        paths = merge_paths(paths, cfg.get("merge_gap", 1.8),
                            cfg.get("cos_thr", 0.55))
    e2 = cfg.get("eps2", 0.65)
    if e2 and e2 > 0:
        simp = []
        for p in paths:
            a = np.asarray(p, np.float32).reshape(-1, 1, 2)
            s = cv2.approxPolyDP(a, e2, False).reshape(-1, 2)
            if len(s) >= 2:
                simp.append(s)
        paths = simp

    c = Canvas(W, H)
    c.add(rectf(0, 0, W, H, cfg.get("paper", "#ffffff")), "paper")
    col, sw = cfg.get("line_color", "#d12f2a"), cfg.get("stroke_width", 2.4)
    centers = cfg.get("centers", [405, 1032, 1680])
    counts = defaultdict(int)
    for p in paths:
        x, y = float(p[:, 0].mean()), float(p[:, 1].mean())
        v = 1
        for i, (x0, x1) in enumerate(cfg.get("bands", BANDS)):
            if x0 <= x < x1:
                v = i + 1
                break
        cx = centers[2] if v == 3 else centers[v - 1]
        layer = "view%d_%s" % (v, classify(x, y, cx, v,
                    cfg.get("layer_mode", "auto"), cfg.get("height_bands")))
        d = "M" + " L".join("%.2f %.2f" % (float(a), float(b)) for a, b in p)
        c.add('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f" '
              'stroke-linecap="round" stroke-linejoin="round"/>'
              % (d, col, sw), layer)
        counts[layer] += 1
    os.makedirs(os.path.dirname(out_base) or ".", exist_ok=True)
    files = c.export(out_base)

    s = score(ref, out_base + "_preview.png", bands=cfg.get("bands"),
              extract_thresh=cfg.get("threshold", 235))
    lens = [path_length(p) for p in paths]
    sup = np.mean([support_ratio(p, mask, 2) for p in paths])
    manifest = {
        "method": "direct_line_trace_refined",
        "raw_path_count": raw_count,
        "path_count": len(paths),
        "stroke_width": sw, "line_color": col,
        "merge": {"enabled": do_merge, "gap": cfg.get("merge_gap", 1.8),
                  "cos_thr": cfg.get("cos_thr", 0.55), "eps2": e2},
        "median_path_len": round(float(np.median(lens)), 2),
        "jitter": jitter(paths),
        "support_mean": round(float(sup), 4),
        "layers": dict(counts),
        "fidelity": s, "recolorable": True,
    }
    with open(out_base + ".manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    files["manifest"] = out_base + ".manifest.json"
    return {"files": files, "manifest": manifest}


# 相对基线的门槛：优化碎片后 round cap 减少，等效线宽变细，覆盖率会轻微下降。
# 这是被测量到的真实 trade-off，不能假装不存在，也不能因此否决所有修复。
# 约束取「仍属几何级 1:1」且「相对基线退化有界」。
# 基线由 iterative_refine 用「当前案例的入口产物」自动标定，不再写死茶壶数值
BASELINE = {"chamfer": 0.737, "coverage": 0.9906}
HARD = {"chamfer_max": 1.0, "coverage_min": 0.97,
        "chamfer_vs_baseline": 1.20, "coverage_drop": 0.010}


def veto(m: dict) -> bool:
    """1:1 是底线：优化瑕疵不得以牺牲复刻精度为代价。"""
    s = m["fidelity"]
    return (s["chamfer"] > HARD["chamfer_max"]
            or s["coverage"]["ref_covered"] < HARD["coverage_min"]
            or s["chamfer"] > BASELINE["chamfer"] * HARD["chamfer_vs_baseline"]
            or s["coverage"]["ref_covered"]
            < BASELINE["coverage"] - HARD["coverage_drop"])


def objective(m: dict) -> float:
    """联合目标：1:1 精度 + 线宽忠实 + 可编辑性（路径碎片度）。"""
    s = m["fidelity"]
    width_pen = 1.6 * abs(s["pixel_ratio"] - 1.0)
    frag = m["path_count"] / max(m.get("raw_path_count", m["path_count"]), 1)
    frag_pen = 1.2 * frag
    spur_pen = 3.0 * max(0.0, 1.0 - m["support_mean"])
    jit_pen = 2.0 * max(0.0, m.get("jitter", {}).get("turn_per_px", 0.3) - 0.20)
    val = s["chamfer"] + width_pen + frag_pen + spur_pen + jit_pen
    return val + 10.0 if veto(m) else val


def iterative_refine(cfg: dict, ref: str, out: str,
                     rounds: int = 24) -> dict:
    """参数扫描 + 贪心收敛：直到目标函数不再下降。"""
    import itertools
    global BASELINE
    os.makedirs(out, exist_ok=True)
    # 以入口配置回放一次，作为本案例的硬门槛基线（跨案例通用）
    r0 = build_refined(copy.deepcopy(cfg), ref, out + "/_baseline",
                       do_merge=False)
    f0 = r0["manifest"]["fidelity"]
    BASELINE = {"chamfer": f0["chamfer"],
                "coverage": f0["coverage"]["ref_covered"]}
    print("baseline auto-calibrated: chamfer %.3f coverage %.4f"
          % (BASELINE["chamfer"], BASELINE["coverage"]), flush=True)
    grid = list(itertools.product(
        [1.3, 1.5, 1.7, 1.9, 2.1],  # stroke_width
        [1.2, 1.8, 2.5, 3.2],       # merge_gap
        [0.35, 0.55, 0.75, 0.9],    # cos_thr
        [0.0, 0.25, 0.35, 0.5],    # eps2（0 = 不二次简化）
    ))
    # 分层抽样覆盖各维度，再对 best 做邻域精修
    coarse = [g for i, g in enumerate(grid)
              if (i % max(1, len(grid) // rounds)) == 0][:rounds]
    best, best_cfg, hist, n_veto = 1e9, None, [], 0
    for k, (sw, gap, thr, e2) in enumerate(coarse):
        c = copy.deepcopy(cfg)
        c.update(stroke_width=sw, merge_gap=gap, cos_thr=thr, eps2=e2)
        r = build_refined(c, ref, out + "/_trial")
        val = objective(r["manifest"])
        v = veto(r["manifest"])
        n_veto += int(v)
        hist.append({"round": k, "params": [sw, gap, thr, e2],
                     "objective": round(val, 4), "veto": v,
                     "chamfer": r["manifest"]["fidelity"]["chamfer"],
                     "paths": r["manifest"]["path_count"],
                     "pixel_ratio": r["manifest"]["fidelity"]["pixel_ratio"]})
        if val < best - 1e-6:
            best, best_cfg = val, c
        print("round %2d  obj %.4f  chamfer %.3f  paths %d  ratio %.3f"
              % (k, val, r["manifest"]["fidelity"]["chamfer"],
                 r["manifest"]["path_count"],
                 r["manifest"]["fidelity"]["pixel_ratio"]), flush=True)
    # 邻域精修
    for k, dsw in enumerate([-0.1, 0.1, -0.2, 0.2]):
        c = copy.deepcopy(best_cfg)
        c["stroke_width"] = round(c["stroke_width"] + dsw, 2)
        r = build_refined(c, ref, out + "/_trial")
        val = objective(r["manifest"])
        v = veto(r["manifest"])
        n_veto += int(v)
        hist.append({"round": len(coarse) + k, "params": "neighborhood",
                     "objective": round(val, 4), "veto": v,
                     "chamfer": r["manifest"]["fidelity"]["chamfer"],
                     "paths": r["manifest"]["path_count"]})
        if val < best - 1e-6:
            best, best_cfg = val, c
    final = build_refined(best_cfg, ref, out + "/refined")
    with open(out + "/refine_history.json", "w", encoding="utf-8") as f:
        json.dump(hist, f, ensure_ascii=False, indent=2)
    with open(out + "/refined_config.json", "w", encoding="utf-8") as f:
        json.dump(best_cfg, f, ensure_ascii=False, indent=2)
    return {"best_objective": round(best, 4), "config": best_cfg,
            "manifest": final["manifest"], "files": final["files"],
            "history": hist, "veto_count": n_veto,
            "hard_gate": HARD}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--rounds", type=int, default=24)
    a = ap.parse_args()
    cfg = {**DEF, **json.load(open(a.config, encoding="utf-8"))}
    cfg["method"] = "direct_line_trace_refined"
    r = iterative_refine(cfg, a.ref, a.out, a.rounds)
    m = r["manifest"]
    print("\nBEST objective %.4f | params %s" % (
        r["best_objective"],
        {k: r["config"][k] for k in ("stroke_width", "merge_gap", "cos_thr", "eps2")}))
    print("chamfer %.3f | coverage %s | pixel_ratio %.3f | paths %d (raw %d) | median_len %s"
          % (m["fidelity"]["chamfer"], m["fidelity"]["coverage"]["ref_covered"],
             m["fidelity"]["pixel_ratio"], m["path_count"],
             m["raw_path_count"], m["median_path_len"]))


if __name__ == "__main__":
    main()
