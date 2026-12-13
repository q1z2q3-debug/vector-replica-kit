#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
redraw.py — 完全重绘：以「已经画好的矢量」为输入，重新生成一版

与之前所有路线的根本区别（输入来源）：
  - 参数化路线：输入 = 配置参数（Spec）
  - 直接描摹路线：输入 = 原图位图的线像素
  - **重绘路线：输入 = 本 kit 已交付的 SVG 路径几何**

即「根据我画的，完全重新画一版」：不再看原图位图，只读自己产物里的
2208 条折线，重新解析 → 曲线化重建 → 重新分层 → 重新渲染 → 重新校核。

实质变化不是换色：骨架折线是 1px 阶梯（来自位图像素），
本模块用 Catmull-Rom→三次贝塞尔把阶梯折线重建成连续曲线，
让线条从「像素骨架」变成「真正的矢量曲线」。代价用量化门槛约束。
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import os
import re
import sys
from collections import defaultdict

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svg_kit import Canvas, rectf  # noqa: E402
from compare import score, heatmap  # noqa: E402
from audit import audit  # noqa: E402

DEF = {
    "paper": "#ffffff", "line_color": "#d12f2a",
    "stroke_width": 1.2, "centers": [405, 1032, 1680],
    "rdp_eps": 1.1,        # 折线预简化（消除 1px 阶梯）
    "tension": 0.5,        # Catmull-Rom 张力，越小越贴原折线
    "min_curve_pts": 3,    # 少于该点数保持直线
    "smooth": True,
}


def read_svg(svg_path: str):
    """从已交付 SVG 读回路径点集与层名（层用 <!-- layer: X --> 标注）。"""
    with open(svg_path, encoding="utf-8") as _f:
        text = _f.read()
    # 画布尺寸
    vb = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', text)
    W, H = (int(float(vb.group(1))), int(float(vb.group(2)))) if vb else (2048, 1152)
    paths = []
    cur_layer = None
    for line in text.splitlines():
        m = re.match(r'\s*<!-- layer: (.+?) -->', line)
        if m:
            cur_layer = m.group(1)
            continue
        if "<path" not in line:
            continue
        d = re.search(r'd="([^"]+)"', line)
        col = re.search(r'stroke="([^"]+)"', line)
        sw = re.search(r'stroke-width="([\d.]+)"', line)
        if not d:
            continue
        nums = re.findall(r'[-+]?\d*\.?\d+', d.group(1))
        pts = np.array([float(x) for x in nums], float).reshape(-1, 2)
        if len(pts) >= 2:
            paths.append({"pts": pts, "d": d.group(1),
                          "layer": cur_layer or "misc",
                          "color": col.group(1) if col else "#d12f2a",
                          "sw": float(sw.group(1)) if sw else 1.2})
    return W, H, paths


def rdp(p, eps: float):
    """Ramer–Douglas–Peucker 简化（保持端点）。"""
    a = np.asarray(p, np.float32).reshape(-1, 1, 2)
    return cv2.approxPolyDP(a, eps, False).reshape(-1, 2).astype(float)


def catmull_to_bezier(pts, tension: float = 0.5) -> str:
    """Catmull-Rom → 三次贝塞尔串，返回 SVG path d（M + C...）。

    tension=0 时控制点等于相邻点（折线感强）；0.5 为标准 Catmull-Rom。
    """
    P = np.asarray(pts, float)
    n = len(P)
    d = "M%.2f %.2f" % (P[0, 0], P[0, 1])
    if n == 2:
        return d + " L%.2f %.2f" % (P[1, 0], P[1, 1])
    for i in range(n - 1):
        p0 = P[i - 1] if i > 0 else P[0]
        p1, p2 = P[i], P[i + 1]
        p3 = P[i + 2] if i + 2 < n else P[n - 1]
        c1 = p1 + tension * (p2 - p0) / 3.0
        c2 = p2 - tension * (p3 - p1) / 3.0
        d += " C%.2f %.2f %.2f %.2f %.2f %.2f" % (
            c1[0], c1[1], c2[0], c2[1], p2[0], p2[1])
    return d


def rebuild(paths: list, cfg: dict) -> list:
    """把读回的折线重建成曲线路径（或保真折线）。"""
    out = []
    for it in paths:
        p = rdp(it["pts"], cfg["rdp_eps"]) if cfg["smooth"] else it["pts"]
        if cfg["smooth"] and len(p) >= cfg["min_curve_pts"]:
            d = catmull_to_bezier(p, cfg["tension"])
            kind = "bezier"
        else:
            d = "M" + " L".join("%.2f %.2f" % (a, b) for a, b in p)
            kind = "line"
        out.append({"d": d, "layer": it["layer"], "kind": kind,
                    "n_ctrl": len(p)})
    return out


def draw(cfg: dict, W: int, H: int, rebuilt: list, out_base: str,
         ref: str | None = None, rebuilt_src: list | None = None) -> dict:
    c = Canvas(W, H)
    c.add(rectf(0, 0, W, H, cfg["paper"]), "paper")
    col, sw = cfg["line_color"], cfg["stroke_width"]
    counts = defaultdict(int)
    kinds = defaultdict(int)
    for it in rebuilt:
        c.add('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f" '
              'stroke-linecap="round" stroke-linejoin="round"/>'
              % (it["d"], col, sw), it["layer"])
        counts[it["layer"]] += 1
        kinds[it["kind"]] += 1
    os.makedirs(os.path.dirname(out_base) or ".", exist_ok=True)
    files = c.export(out_base)
    m = {
        "method": "redraw_from_delivered_svg",
        "note": "几何输入为本 kit 已交付的 SVG 路径，非原图位图、非配置参数",
        "source_svg": cfg.get("source_svg"),
        "path_count": len(rebuilt),
        "kinds": dict(kinds),
        "stroke_width": sw, "line_color": col,
        "rdp_eps": cfg["rdp_eps"], "tension": cfg["tension"],
        "layers": dict(counts), "recolorable": True,
    }
    if rebuilt_src is None:
        rebuilt_src = [{"pts": np.array(re.findall(r'[-+]?\d*\.?\d+', it["d"]),
                                        float).reshape(-1, 2)[::3]} for it in rebuilt]
    if ref:
        m["fidelity"] = score(ref, out_base + "_preview.png",
                              bands=cfg.get("bands"),
                              extract_thresh=cfg.get("threshold", 235))
        # 交付口径：供 audit.py 按「重绘后路径」而非原始骨架统计
        from compare import extract_wire
        from audit import jitter, support_ratio
        A = cv2.imread(ref)
        mask = extract_wire(A, 235)
        ctrl = [rdp(it["pts"], cfg["rdp_eps"]) for it in rebuilt_src]
        m["raw_path_count"] = len(rebuilt_src)
        m["median_path_len"] = round(float(np.median(
            [float(np.linalg.norm(np.diff(np.asarray(q, float), axis=0),
                                  axis=1).sum()) for q in ctrl])), 2)
        m["support_mean"] = round(float(np.mean(
            [support_ratio(q, mask, 2) for q in ctrl])), 4)
        m["jitter"] = jitter(ctrl)
    with open(out_base + ".manifest.json", "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=2)
    files["manifest"] = out_base + ".manifest.json"
    return {"files": files, "manifest": m}


def redraw(cfg: dict, ref: str, out_base: str) -> dict:
    W, H, paths = read_svg(cfg["source_svg"])
    rebuilt = rebuild(paths, cfg)
    r = draw(cfg, W, H, rebuilt, out_base, ref=ref, rebuilt_src=paths)
    r["manifest"]["source_path_count"] = len(paths)
    return r


def objective(m: dict) -> float:
    """重绘目标：1:1 精度 + 曲线化收益 + 线宽忠实。"""
    s = m["fidelity"]
    curve_ratio = m["kinds"].get("bezier", 0) / max(m["path_count"], 1)
    return (s["chamfer"]
            + 1.6 * abs(s["pixel_ratio"] - 1.0)
            + 0.6 * (1 - curve_ratio))


def converge(cfg: dict, ref: str, out: str, rounds: int = 16) -> dict:
    """参数扫描至目标不再下降；带相对来源的 1:1 硬门槛。"""
    import itertools
    os.makedirs(out, exist_ok=True)
    W, H, paths = read_svg(cfg["source_svg"])
    base = draw(copy.deepcopy({**DEF, **cfg, "smooth": False}), W, H,
                rebuild(paths, {**DEF, **cfg, "smooth": False}),
                out + "/_source_replay", ref=ref, rebuilt_src=paths)
    src = base["manifest"]["fidelity"]
    gate = {"chamfer_max": src["chamfer"] * 1.20,
            "coverage_min": src["coverage"]["ref_covered"] - 0.008}
    grid = list(itertools.product(
        [0.8, 1.1, 1.5, 2.0],       # rdp_eps
        [0.25, 0.4, 0.55, 0.7],    # tension
        [1.0, 1.2, 1.4, 1.6, 1.8],  # stroke_width
    ))
    # 分层采样：保证每个 stroke_width 值都有代表组合，
    # 避免等步长切片恰好全部落在同一线宽上（首次实测踩过）。
    by_sw = defaultdict(list)
    for g in grid:
        by_sw[g[2]].append(g)
    per = max(1, rounds // len(by_sw))
    coarse = []
    for sw in sorted(by_sw):
        g = by_sw[sw]
        coarse += g[::max(1, len(g) // per)][:per]
    coarse = coarse[:rounds]
    best, best_cfg, hist, n_veto = 1e9, None, [], 0
    for k, (eps, ten, sw) in enumerate(coarse):
        c = {**DEF, **cfg, "rdp_eps": eps, "tension": ten,
             "stroke_width": sw, "smooth": True}
        r = draw(c, W, H, rebuild(paths, c), out + "/_trial", ref=ref,
                 rebuilt_src=paths)
        m = r["manifest"]
        s = m["fidelity"]
        v = (s["chamfer"] > gate["chamfer_max"]
             or s["coverage"]["ref_covered"] < gate["coverage_min"]
             or s["chamfer"] > 1.0)
        val = objective(m) + (10.0 if v else 0.0)
        n_veto += int(v)
        hist.append({"round": k, "params": [eps, ten, sw],
                     "objective": round(val, 4), "veto": v,
                     "chamfer": s["chamfer"],
                     "coverage": s["coverage"]["ref_covered"],
                     "pixel_ratio": s["pixel_ratio"],
                     "bezier": m["kinds"].get("bezier", 0)})
        print("round %2d eps %.1f ten %.2f sw %.1f | obj %.4f chamfer %.3f "
              "cov %.4f ratio %.3f bezier %d%s"
              % (k, eps, ten, sw, val, s["chamfer"],
                 s["coverage"]["ref_covered"], s["pixel_ratio"],
                 m["kinds"].get("bezier", 0), " [VETO]" if v else ""),
              flush=True)
        if val < best - 1e-6:
            best, best_cfg = val, c
    # 邻域精修：参数往往落在网格边界，向两侧小步试探
    for k, (deps, dten, dsw) in enumerate(
            [(0, 0, 0.1), (0, 0, -0.1), (0, 0, 0.2),
             (-0.1, 0, 0), (0.1, 0, 0), (0, 0.08, 0), (0, -0.08, 0)]):
        c = dict(best_cfg)
        c["rdp_eps"] = round(max(0.3, c["rdp_eps"] + deps), 2)
        c["tension"] = round(max(0.05, c["tension"] + dten), 2)
        c["stroke_width"] = round(max(0.6, c["stroke_width"] + dsw), 2)
        r = draw(c, W, H, rebuild(paths, c), out + "/_trial_nb", ref=ref,
                 rebuilt_src=paths)
        m, s = r["manifest"], r["manifest"]["fidelity"]
        v = (s["chamfer"] > gate["chamfer_max"]
             or s["coverage"]["ref_covered"] < gate["coverage_min"]
             or s["chamfer"] > 1.0)
        val = objective(m) + (10.0 if v else 0.0)
        hist.append({"round": "nb%d" % k, "params": [c["rdp_eps"], c["tension"],
                     c["stroke_width"]], "objective": round(val, 4),
                     "veto": v, "chamfer": s["chamfer"],
                     "coverage": s["coverage"]["ref_covered"]})
        if val < best - 1e-6:
            best, best_cfg = val, c
    final = draw(best_cfg, W, H, rebuild(paths, best_cfg), out + "/redrawn",
                 ref=ref, rebuilt_src=paths)
    best_cfg["method"] = "redraw_from_delivered_svg"
    with open(out + "/redraw_history.json", "w", encoding="utf-8") as f:
        json.dump(hist, f, ensure_ascii=False, indent=2)
    with open(out + "/redrawn_config.json", "w", encoding="utf-8") as f:
        json.dump(best_cfg, f, ensure_ascii=False, indent=2)
    return {"best_objective": round(best, 4), "config": best_cfg,
            "manifest": final["manifest"], "files": final["files"],
            "history": hist, "veto_count": n_veto, "gate": gate,
            "source_replay": src}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True, help="已交付的 SVG")
    ap.add_argument("--ref", required=True, help="原图，仅用于量化验收（不作为几何输入）")
    ap.add_argument("--config", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--rounds", type=int, default=16)
    a = ap.parse_args()
    if a.config:
        with open(a.config, encoding="utf-8") as _f:
            cfg = {**DEF, **json.load(_f)}
    else:
        cfg = dict(DEF)
    cfg["source_svg"] = a.source
    r = converge(cfg, a.ref, a.out, a.rounds)
    m = r["manifest"]
    print("\nBEST %.4f | %s" % (r["best_objective"],
          {k: r["config"][k] for k in ("rdp_eps", "tension", "stroke_width")}))
    print("source replay: chamfer %.3f cov %.4f" % (
        r["source_replay"]["chamfer"],
        r["source_replay"]["coverage"]["ref_covered"]))
    print("redrawn: chamfer %.3f cov %.4f ratio %.3f | bezier %d/%d | veto %d"
          % (m["fidelity"]["chamfer"], m["fidelity"]["coverage"]["ref_covered"],
             m["fidelity"]["pixel_ratio"], m["kinds"].get("bezier", 0),
             m["path_count"], r["veto_count"]))


if __name__ == "__main__":
    main()
