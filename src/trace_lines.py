#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
trace_lines.py — 直接线描：把参考图的线像素变成 1:1 矢量折线

元认知第 10 轮的产物。之前 compare.py 里的 extract_wire() 一直只被当作
「诊断中间量」（热图里画成红色的那一层），却没意识到它本身就是答案：
原图的线本来就完整摆在那儿，直接矢量化即可得到几何级 1:1。

与参数化路线的区别（必须如实说明）：
  - 参数化：母线/构件可改、单一数据源、分层语义，但对 AI 位图的随机网格相位拟合有上限
  - 直接描摹：像素级忠实，Chamfer 接近 0；但失去「改一处全图同步」的参数能力

本模块尽量把描摹版也做得可交付：按三格分区 + 构件区自动分层，
路径全部是 stroke 折线（可改色、改线宽、按层隐藏），并输出 manifest。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import defaultdict

import cv2
import numpy as np
from skimage.morphology import skeletonize

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svg_kit import Canvas, rectf, poly, PAPER  # noqa: E402
from compare import extract_wire, score  # noqa: E402

BANDS = [(40, 700), (700, 1360), (1360, 2000)]

# 构件区（相对中心 x 的偏移，y 绝对）：用于把路径自动归到语义层
def classify(x: float, y: float, center: float, view: int,
             mode: str = "auto", hb: list | None = None) -> str:
    """分层规则。mode="height" 时按 y 高度带命名（适配角色三视图等非器物）。"""
    if mode == "height":
        for name, y0, y1 in (hb or [(0, 430, "antler"), (430, 880, "head"),
                                    (880, 1180, "body"), (1180, 9999, "legs")]):
            if y0 <= y < y1:
                return name
        return "misc"
    if view == 3:
        if x < center - 210:
            return "top_handle"
        if x > center + 145:
            return "top_spout"
        return "top_body"
    dx = x - center
    if y < 435:
        return "knob"
    if y < 500:
        return "lid"
    if dx < -170 and 400 <= y <= 720:
        return "handle"
    if dx > 150 and y < 620:
        return "spout"
    return "body"


def prune_skeleton(mask: np.ndarray, max_spur: int = 5) -> np.ndarray:
    """剪掉骨架上「一端自由、长度 < max_spur」的末端分支。

    粗线（3–5px）骨架化必然产生阶梯与短毛刺；这些毛刺**在原图上都有暗像素支持**，
    所以 support_ratio 判据抓不到（v1.6 发现的审核盲区）。正确判据是骨架拓扑：
    从端点沿 deg=2 链回溯，若整段短于阈值即删除，遇到交点则保留。
    """
    from skimage.morphology import skeletonize
    sk = skeletonize(mask).copy()
    if max_spur <= 0:
        return sk
    nb = [(-1, 0), (1, 0), (0, -1), (0, 1),
          (-1, -1), (-1, 1), (1, -1), (1, 1)]
    pts = set(map(tuple, np.argwhere(sk).tolist()))
    def adj(p):
        return [(p[0] + dy, p[1] + dx) for dy, dx in nb
                if (p[0] + dy, p[1] + dx) in pts]
    for _ in range(3):
        endpoints = [p for p in pts if len(adj(p)) == 1]
        removed = set()
        for st in endpoints:
            chain = [st]
            cur = st
            while len(chain) <= max_spur:
                ns = [q for q in adj(cur) if q not in chain and q not in removed]
                if not ns:
                    break
                nxt = ns[0]
                if len(adj(nxt)) >= 3:   # 到达交点：不是毛刺，保留
                    break
                chain.append(nxt)
                cur = nxt
            else:
                continue
            if len(chain) <= max_spur and len(adj(cur)) <= 1:
                removed.update(chain)
        if not removed:
            break
        pts -= removed
        for y, x in removed:
            sk[y, x] = False
    return sk


def skeleton_polylines(mask: np.ndarray, eps: float = 0.7,
                       min_len: int = 3, prune: int = 0) -> list:
    """骨架化 → 按节点切分成「连续边」→ approxPolyDP 简化。

    节点 = deg≠2 的骨架像素（端点 deg=1、交点 deg≥3）。
    每条边从一个节点沿 deg=2 的中间像素走到下一个节点，因此**线不会在
    交点处被截断成虚线/碎点**——这是上一版最明显的缺陷。
    返回 [(N,2) float32 点集]。
    """
    sk = prune_skeleton(mask, prune) if prune > 0 else skeletonize(mask)
    S = set(map(tuple, np.argwhere(sk).tolist()))  # (y,x)
    nb = [(-1, 0), (1, 0), (0, -1), (0, 1),
          (-1, -1), (-1, 1), (1, -1), (1, 1)]
    deg = {p: sum((p[0] + dy, p[1] + dx) in S for dy, dx in nb) for p in S}
    nodes = {p for p in S if deg[p] != 2}
    adj = {p: [(p[0] + dy, p[1] + dx) for dy, dx in nb
               if (p[0] + dy, p[1] + dx) in S] for p in S}

    paths, done = [], set()

    def emit(path):
        if len(path) < min_len:
            return
        key = tuple(path) if tuple(path) < tuple(reversed(path)) else tuple(reversed(path))
        if key in done:
            return
        done.add(key)
        a = np.array([(x, y) for y, x in path], np.float32).reshape(-1, 1, 2)
        s = cv2.approxPolyDP(a, eps, False).reshape(-1, 2)
        if len(s) >= 2:
            paths.append(s)

    # 从每个节点的每个方向走一条完整边
    for st in nodes:
        for n0 in adj[st]:
            path = [st, n0]
            cur = n0
            guard = 0
            while cur not in nodes and guard < 20000:
                guard += 1
                prev = path[-2]
                ns = [q for q in adj[cur] if q != prev]
                if len(ns) != 1:
                    break
                cur = ns[0]
                path.append(cur)
            emit(path)

    # 孤立闭环（整环 deg 全为 2，无节点）
    covered = {p for path in [] for p in path}
    used = set()
    for key in done:
        used.update(key)
    for p in S:
        if p in nodes or p in used:
            continue
        path = [p]
        cur = p
        guard = 0
        while guard < 20000:
            guard += 1
            prev = path[-2] if len(path) >= 2 else None
            ns = [q for q in adj[cur] if q != prev and q not in nodes]
            if not ns:
                break
            cur = ns[0]
            if cur == p:
                path.append(cur)
                break
            path.append(cur)
        emit(path)
    return paths


def build(cfg: dict, ref: str, out_base: str) -> dict:
    A = cv2.imread(ref)
    H, W = A.shape[:2]
    mask = extract_wire(A, cfg.get("threshold", 235))
    paths = skeleton_polylines(mask, eps=cfg.get("eps", 0.7),
                               min_len=cfg.get("min_len", 3),
                               prune=cfg.get("prune", 0))
    c = Canvas(W, H)
    c.add(rectf(0, 0, W, H, cfg.get("paper", "#ffffff")), "paper")

    col = cfg.get("line_color", "#5a6274")
    sw = cfg.get("stroke_width", 1.8)
    centers = cfg.get("centers", [405, 1032, 1680])
    bands = cfg.get("bands", BANDS)
    # v2.4 通用化：regions 为任意矩形分区 [[x0,y0,x1,y1], ...]，
    # 解除「三视图必定横版按 x 分带」的隐含假设（B14 版式盲点）。
    # 未配置 regions 时保持原按 x 分带行为，旧案例不受影响。
    regions = cfg.get("regions")
    mode = cfg.get("layer_mode", "auto")
    hb = cfg.get("height_bands")
    counts = defaultdict(int)
    for p in paths:
        x, y = float(p[:, 0].mean()), float(p[:, 1].mean())
        v = 0
        if regions:
            for i, (x0, y0, x1, y1) in enumerate(regions):
                if x0 <= x < x1 and y0 <= y < y1:
                    v = i + 1
                    break
        else:
            for i, (x0, x1) in enumerate(bands):
                if x0 <= x < x1:
                    v = i + 1
                    break
        if v == 0:
            v = 1                      # 落在所有区域外的线归入主视图，不丢弃
        cx = centers[min(v - 1, len(centers) - 1)]
        if mode == "region":
            # 通用竖版/任意版式分层：区域名 + 区域内归一化高度子带，
            # 不依赖器物专用构件规则（那套规则绑定横版三格坐标）。
            names = cfg.get("region_names", ["v1", "v2", "v3"])
            sub = cfg.get("region_subbands", [])
            part = names[min(v - 1, len(names) - 1)]
            if v - 1 < len(sub) and regions:
                x0, y0, x1, y1 = regions[v - 1]
                t = (y - y0) / max(y1 - y0, 1)
                for lo, hi, nm in sub[v - 1]:
                    if lo <= t < hi:
                        part = nm
                        break
            layer = "view%d_%s" % (v, part)
        else:
            part = classify(x, y, cx, v, mode, hb)
            layer = "view%d_%s" % (v, part)
        d = "M" + " L".join("%.2f %.2f" % (float(a), float(b)) for a, b in p)
        c.add('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f" '
              'stroke-linecap="round" stroke-linejoin="round"/>'
              % (d, col, sw), layer)
        counts[layer] += 1
    os.makedirs(os.path.dirname(out_base) or ".", exist_ok=True)
    files = c.export(out_base)

    # 竖版 regions 下 x 分带评分无意义：给全图标量，另按矩形切片算分区 Chamfer。
    s = score(ref, out_base + "_preview.png",
              bands=None if regions else bands,
              extract_thresh=cfg.get("threshold", 235))
    if regions:
        from compare import extract_wire as _ew, chamfer as _ch
        B = cv2.imread(out_base + "_preview.png")
        # export 的 preview 默认 2048 宽；必须先缩回参考图尺寸，
        # 否则区域切片与参考图坐标错位，分区 Chamfer 会假性爆表（v2.4 自检抓出）。
        if B is not None and B.shape[:2] != A.shape[:2]:
            B = cv2.resize(B, (A.shape[1], A.shape[0]))
        a = _ew(A, cfg.get("threshold", 235))
        b = _ew(B, cfg.get("threshold", 235))
        s["regions"] = {}
        for i, (x0, y0, x1, y1) in enumerate(regions):
            s["regions"]["view%d" % (i + 1)] = round(
                _ch(a[y0:y1, x0:x1], b[y0:y1, x0:x1]), 3)
        s["judge"] = "rectangular regions (vertical layout); global chamfer + per-region"
    manifest = {
        "method": "direct_line_trace (skeletonize + polyline trace)",
        "note": "几何直接来自参考图线像素；非参数化，改形体需重新描摹",
        "threshold": cfg.get("threshold", 235),
        "eps": cfg.get("eps", 0.7),
        "prune": cfg.get("prune", 0),
        "stroke_width": sw,
        "line_color": col,
        "path_count": len(paths),
        "layers": dict(counts),
        "fidelity": s,
        "recolorable": True,
    }
    with open(out_base + ".manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    files["manifest"] = out_base + ".manifest.json"
    return {"files": files, "manifest": manifest}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    cfg = json.load(open(a.config, encoding="utf-8"))
    r = build(cfg, a.ref, a.out)
    m = r["manifest"]
    print("paths:", m["path_count"], "| colors:", m["line_color"],
          "| stroke:", m["stroke_width"])
    print("chamfer:", m["fidelity"]["chamfer"],
          "| coverage:", m["fidelity"]["coverage"])
    print("layers:", m["layers"])
    print("pdf:", r["files"]["pdf"])


if __name__ == "__main__":
    main()
