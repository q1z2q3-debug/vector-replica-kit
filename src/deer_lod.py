#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
deer_lod.py — 第 56 轮：按拓扑线图升级骨架 + 回旋体切割变形 + 颗粒度细化。

上一轮（v57）把 19 个分开回旋体锚定成固定骨架，但**每件一律 30×48**
是拍脑袋的统一粒度。本轮用 v55 三张拓扑线图的网格语言回答
「延续接回旋就看需要多少颗粒度细化」：

  拓扑线图 A 四边经纬网（格子近方）→ 环向列间距 ≈ 剖面行间距的**近方网格**目标；
  拓扑线图 B 三角剖分（同一顶点集对角剖分、不新增顶点）→ 窗内切割按此剖分；
  拓扑线图 C 同心等深环 + 贴附弧面片 → 窗内沿半径等深内凹、弧面片贴外侧。

三件落地：
1. **颗粒度判据先声明后跑**：
   rows 取「局部窗行半宽线性插值 MAE ≤ PROFILE_TOL_PX」的最小候选；
   seg 取使环向弧长间距逼近行间距（近方网格）、且弦高 ≤ CHORD_TOL 的
   4 的倍数，钳在 [SEG_MIN, SEG_MAX]。逐件落盘误差/间距/宽高比/顶点数/理由，
   不是先出结果再编理由。
2. **升级骨架**：`wire3d.sample_profile(prof, rows, 'linear')` 与
   `wire3d.revolve_vertices(rows, seg)` 按逐件 rows/seg 复算；
   刚体变换口径与锚点表完全沿用 v57，锚点 sha256 不变。
   3D 页与三视投影全部改为**自适应 R,S**（不再硬编码 30/48）。
3. **回旋体切割变形**：在每件 (v, θ) 网格上按椭圆窗
   q=((θ−θ0)/a)²+((v−v0)/b)²≤1 切中顶点，沿半径方向内凹
   d=DMAX·(1−q)；派生 6 条等深环、窗内 quad 对角剖分、贴附弧面片三层，
   统计**窗内切中顶点数**——这就是该件「需要多少颗粒度」的直接答案。
   切割层是派生表现层：外壳基准 verts 不回写、不进展开比/接缝比/三视一致性。

纪律：骨架只读 v57 skeleton.json；变换仅刚体+各向同性缩放 → 展开比与
接缝比变换前后不变；总装三视与部件角度册同源投影；象层不进几何；
三视粗量测是读数非逐点实测复原；单文件零外链；不并入 130 registry；
不宣称审美提升。
"""
from __future__ import annotations

import base64
import hashlib
import json
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d          # noqa: E402
import deer_parts as dp  # noqa: E402
import deer_skeleton as ds  # noqa: E402
import shouchi_matte as sm  # noqa: E402

EX = os.path.join(ROOT, "examples/v58")
OUTDIR = os.path.join(ROOT, "docs/deer_lod")
PLAN = os.path.join(EX, "lod_plan.json")
CASE = os.path.join(EX, "case.json")
FIT = os.path.join(EX, "fit_check.json")
MAN = os.path.join(EX, "manifest.json")
OVERLAY = os.path.join(OUTDIR, "overlay.svg")
LODSVG = os.path.join(OUTDIR, "granularity.svg")
TRIVIEW = os.path.join(OUTDIR, "triview.svg")
SHEET = os.path.join(OUTDIR, "parts_sheet.svg")
PAGE = os.path.join(ROOT, "docs/deer_lod.html")
SKEL = os.path.join(ROOT, "examples/v57/skeleton.json")
V57CASE = os.path.join(ROOT, "examples/v57/case.json")

# ---- 颗粒度判据（先声明，后运行） ----
ROWS_CAND = [30, 40, 60, 80, 120, 160]
PROFILE_TOL_PX = 2.0          # 剖面线性插值对局部窗行半宽的 MAE 上限（px）
# B134：「细化」必须单调不退化——下限锁在 v57 基线 30×48，
# 否则 seg=32 的正多边形让轮廓 x 极值收缩、MAE 反升。
SEG_MIN, SEG_MAX = 48, 192
CHORD_TOL = 0.60             # 环向正多边形弦高上限（世界单位，H=1000）
SQUARE_TOL = 0.35            # |arc_pitch/row_pitch − 1| 的目标上限
# ---- 切割变形窗（沿用 v55 拓扑线图口径） ----
THETA0, A = sm.THETA0, sm.A
V0, B = sm.V0, sm.B
Q_LEVELS = [0.16, 0.32, 0.48, 0.64, 0.80, 0.96]
PATCH_RINGS, PATCH_SEG = 8, 32   # 派生层线框显示密度（非外壳颗粒度）
DMAX = 16.0

WHITE, BLUE, LBLUE = dp.WHITE, dp.BLUE, dp.LBLUE
PX2W, CX = dp.PX2W, dp.CX

READING = ("三张拓扑线图给了三种网格语言：四边经纬网（格子近方）、"
           "三角剖分网（同一顶点集对角剖分）、同心等深环与贴附弧面片。"
           "上一轮 19 件一律 30×48 是统一粒度；本轮把它升级成"
           "**逐件自适应颗粒度**：剖面行数由局部窗行半宽的插值 MAE 决定，"
           "环向列数由「环向弧长间距 ≈ 剖面行间距」的近方网格目标决定，"
           "并用弦高误差兜底。随后在每件 (v,θ) 网格上按椭圆窗做"
           "**回旋体切割变形**：窗内顶点沿半径等深内凹，派生等深环、"
           "对角剖分与贴附弧面片三层；窗内切中顶点数就是该件"
           "「需要多少颗粒度细化」的直接答案。")


def interp_mae(lw, n, y0, y1):
    """用 n 个均匀剖面行线性插值逼近局部窗行半宽的 MAE(px)。"""
    ys = [r[0] for r in lw]
    hs = [r[1] for r in lw]
    grid = [y0 + (y1 - y0) * i / (n - 1) for i in range(n)]
    err = []
    for y in ys:
        for k in range(n - 1):
            if grid[k] <= y <= grid[k + 1]:
                t = (y - grid[k]) / max(grid[k + 1] - grid[k], 1e-9)
                # 在 grid 上取原曲线的值，再线性插值回 y
                break
        else:
            k = n - 2
            t = 1.0
        # grid[k], grid[k+1] 处的原曲线值
        def at(g):
            for m in range(len(ys) - 1):
                if ys[m] <= g <= ys[m + 1]:
                    u = (g - ys[m]) / max(ys[m + 1] - ys[m], 1e-9)
                    return hs[m] + (hs[m + 1] - hs[m]) * u
            return hs[-1] if g > ys[-1] else hs[0]
        h0, h1 = at(grid[k]), at(grid[k + 1])
        err.append(abs((h0 + (h1 - h0) * t) - hs[ys.index(y)]))
    return sum(err) / max(len(err), 1)


def decide_part(sk: dict, p: dict) -> dict:
    """颗粒度决策：先算误差曲线，再取满足判据的最小充分粒度。"""
    A_img, wm, bm = ds.masks()
    m = bm if p["channel"] == "b" else wm
    bx0, by0, bx1, by1 = p["bbox_px"]
    y0, y1 = p["profile_y_px"]
    if p["key"] == "tail":
        bx0, bx1, y0, y1 = 270, 346, 760, 820
    lw = ds.local_row_width(m, bx0, bx1, y0, y1)
    if len(lw) < 4:
        lw = [[y0 + i * (y1 - y0) / 9, p["half_w_px"] * 0.8,
               bx0, bx1] for i in range(10)]
    curve = [{"rows": n, "mae_px": round(interp_mae(lw, n, y0, y1), 3)}
             for n in ROWS_CAND]
    rows = next((c["rows"] for c in curve
                 if c["mae_px"] <= PROFILE_TOL_PX), ROWS_CAND[-1])
    profile_mae = next(c["mae_px"] for c in curve if c["rows"] == rows)

    H_part = p["H_px"] * PX2W
    r_world = p["half_w_px"] * PX2W          # 最大半径（世界单位）
    row_pitch = H_part / rows
    circumference = 2 * math.pi * r_world
    # 近方网格：让 arc_pitch ≈ row_pitch
    ideal = circumference / max(row_pitch, 1e-9)
    seg = max(SEG_MIN, min(SEG_MAX, int(round(ideal / 4.0)) * 4))
    arc_pitch = circumference / seg
    aspect = arc_pitch / max(row_pitch, 1e-9)
    chord = r_world * (1 - math.cos(math.pi / seg))
    # 弦高兜底：若超容差，加列直到满足（仍 4 的倍数）
    while chord > CHORD_TOL and seg < SEG_MAX:
        seg += 4
        arc_pitch = circumference / seg
        aspect = arc_pitch / max(row_pitch, 1e-9)
        chord = r_world * (1 - math.cos(math.pi / seg))
    return {
        "key": p["key"], "name": p["name"], "group": p["group"],
        "rows": rows, "seg": seg, "vertices": rows * seg,
        "coords": rows * seg * 3,
        "profile_mae_px": profile_mae,
        "profile_tol_px": PROFILE_TOL_PX,
        "profile_curve": curve,
        "H_part": round(H_part, 2), "r_world": round(r_world, 2),
        "row_pitch": round(row_pitch, 3),
        "arc_pitch": round(arc_pitch, 3),
        "aspect_arc_over_row": round(aspect, 3),
        "chord_err": round(chord, 4),
        "chord_tol": CHORD_TOL,
        "near_square": abs(aspect - 1) <= SQUARE_TOL,
        "reason": ("rows：局部窗行半宽插值 MAE %.3f px ≤ %.1f 的最小候选；"
                   "seg：近方网格 arc/row=%.3f，弦高 %.4f ≤ %.2f，"
                   "4 的倍数且钳在 [%d,%d]"
                   % (profile_mae, PROFILE_TOL_PX, aspect, chord,
                      CHORD_TOL, SEG_MIN, SEG_MAX)),
    }


def build_plan(sk: dict) -> dict:
    items = [decide_part(sk, p) for p in sk["parts"]]
    d = {
        "version": "5.8", "kind": "adaptive_granularity_plan",
        "skeleton": "examples/v57/skeleton.json（锚点唯一口径，本表不改锚点）",
        "declaration": "判据先声明后跑：rows 由局部窗行半宽插值 MAE 决定，"
                       "seg 由近方网格 arc_pitch≈row_pitch 决定并以弦高兜底；"
                       "拓扑线图只证象不立规，颗粒度是读数不是审美选择",
        "criteria": {
            "rows_candidates": ROWS_CAND,
            "profile_tol_px": PROFILE_TOL_PX,
            "seg_min": SEG_MIN, "seg_max": SEG_MAX,
            "chord_tol": CHORD_TOL, "square_tol": SQUARE_TOL,
            "monotone_floor": {"rows": 30, "seg": 48,
                           "reason": "v57 基线，细化只增不减（B134）"},
        "near_square_source": "v55 拓扑线图 A 四边经纬网 / 文档「回纹方格」",
            "tri_source": "v55 拓扑线图 B 同一顶点集对角剖分",
            "iso_patch_source": "v55 拓扑线图 C 同心等深环 + 贴附弧面片",
        },
        "part_count": len(items),
        "parts": items,
        "totals": {
            "vertices": sum(x["vertices"] for x in items),
            "coords": sum(x["coords"] for x in items),
            "v57_vertices": 19 * 30 * 48,
            "rows_range": [min(x["rows"] for x in items),
                           max(x["rows"] for x in items)],
            "seg_range": [min(x["seg"] for x in items),
                          max(x["seg"] for x in items)],
            "rows_distinct": sorted({x["rows"] for x in items}),
            "seg_distinct": sorted({x["seg"] for x in items}),
            "near_square_count": sum(1 for x in items if x["near_square"]),
        },
    }
    with open(PLAN, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    return d


def prof_for(sk: dict, p: dict, rows: int) -> list:
    """沿用 v57 剖面来源，但按自适应 rows 重采样（不新增拟合口径）。"""
    if p["profile_source"].startswith("蓝色段"):
        r_norm = round(p["half_w_px"] / p["H_px"], 6)
        base = dp.taper(1.0, head=1.0, tail=0.34, cap=ds.CAP)
        pts = [(v, round(r * r_norm, 6)) for v, r in base]
        return wire3d.sample_profile(pts, rows, "linear")
    # 局部窗行半宽驱动，端点夹 CAP 下限（与 v57 同一修剪规则、只换行数）
    A, wm, bm = ds.masks()
    m = bm if p["channel"] == "b" else wm
    bx0, by0, bx1, by1 = p["bbox_px"]
    y0, y1 = p["profile_y_px"]
    if p["key"] == "tail":
        bx0, bx1, y0, y1 = 270, 346, 760, 820
    lw = ds.local_row_width(m, bx0, bx1, y0, y1)
    ys = [r[0] for r in lw]
    hs = [max(r[1], 1.0) for r in lw]
    mx = max(hs)
    r_norm = round(p["half_w_px"] / p["H_px"], 6)
    out = []
    for i in range(rows):
        y = y0 + (y1 - y0) * i / (rows - 1)
        def at(g):
            for k in range(len(ys) - 1):
                if ys[k] <= g <= ys[k + 1]:
                    u = (g - ys[k]) / max(ys[k + 1] - ys[k], 1e-9)
                    return hs[k] + (hs[k + 1] - hs[k]) * u
            return hs[-1] if g > ys[-1] else hs[0]
        h = at(y)
        out.append((round(i / (rows - 1), 6),
                    round((ds.CAP + (1 - ds.CAP) * h / mx) * r_norm, 6)))
    return out


def theta_of(i, seg):
    return 2 * math.pi * i / seg


def cut_and_deform(V, seg, dmax):
    """回旋体切割变形：椭圆窗内沿半径等深内凹，派生三层拓扑边。

    V: (rows, seg, 3) 局部坐标。返回变形后网格、切中顶点数、三层边。
    切割层是派生表现层，不回写外壳基准 verts。
    """
    R, S = V.shape[:2]
    q = np.zeros((R, S), float)
    for j in range(R):
        v = j / (R - 1)
        for i in range(S):
            th = theta_of(i, S)
            # θ 以默认视角 0 为中心，窗中心偏到 THETA0
            dth = (th - THETA0 + math.pi) % (2 * math.pi) - math.pi
            q[j, i] = (dth / A) ** 2 + ((v - V0) / B) ** 2
    inside = q <= 1.0
    cut_n = int(inside.sum())
    D = DMAX * 0 + dmax
    Vd = V.copy()
    # 沿径向内凹：x,z 按 (1 − d/r) 缩放，y 不变
    for j in range(R):
        for i in range(S):
            if inside[j, i]:
                d = D * (1 - q[j, i])
                x, y, z = V[j, i]
                r = math.hypot(x, z)
                if r > 1e-6:
                    f = max(0.0, 1 - d / r)
                    Vd[j, i] = [x * f, y, z * f]
    # ① 等深环：q 等值线贴变形面（沿用 v55 iso_rings 的 q 口径）
    iso = []
    for qv in Q_LEVELS:
        rad = math.sqrt(qv)
        ring = []
        for k in range(PATCH_SEG):
            ph = 2 * math.pi * k / PATCH_SEG
            th = THETA0 + A * rad * math.cos(ph)
            v = V0 + B * rad * math.sin(ph)
            j = int(round(v * (R - 1)))
            i = int(round((th % (2 * math.pi)) / (2 * math.pi) * S)) % S
            j = max(0, min(R - 1, j))
            ring.append([round(float(c), 2) for c in Vd[j, i]])
        iso.append(ring)
    iso_edges = [[r[k], r[(k + 1) % PATCH_SEG]]
                 for r in iso for k in range(PATCH_SEG)]
    # ② 三角剖分：窗内 quad 对角剖分，端点全部来自同一份自适应 verts
    tri = []
    tstride = max(1, S // 24)
    for j in range(0, R - 1, max(1, R // 24)):
        j2 = min(j + max(1, R // 24), R - 1)
        for i in range(0, S, tstride):
            if not (inside[j, i] or inside[j2, i]):
                continue
            i2 = (i + tstride) % S
            a, b, c, d = Vd[j, i], Vd[j, i2], Vd[j2, i2], Vd[j2, i]
            tri += [[a, b], [b, c], [c, d], [d, a], [a, c]]
    # ③ 贴附弧面片：径向×环向线框，贴曲面外侧（非开孔）
    grid = []
    for m in range(PATCH_RINGS + 1):
        rad = m / PATCH_RINGS
        ring = []
        for k in range(PATCH_SEG):
            ph = 2 * math.pi * k / PATCH_SEG
            th = THETA0 + A * rad * math.cos(ph)
            v = V0 + B * rad * math.sin(ph)
            j = int(round(v * (R - 1)))
            i = int(round((th % (2 * math.pi)) / (2 * math.pi) * S)) % S
            j = max(0, min(R - 1, j))
            x, y, z = Vd[j, i]
            r = math.hypot(x, z)
            f = 1.007 if r > 1e-6 else 1.0
            ring.append([round(x * f, 2), round(y, 2), round(z * f, 2)])
        grid.append(ring)
    patch = []
    for ring in grid:
        for k in range(PATCH_SEG):
            patch.append([ring[k], ring[(k + 1) % PATCH_SEG]])
    for k in range(PATCH_SEG):
        k2 = (k + 1) % PATCH_SEG
        for m in range(PATCH_RINGS):
            patch.append([grid[m][k], grid[m + 1][k]])
            patch.append([grid[m][k], grid[m + 1][k2]])
    return {"cut_vertex_count": cut_n,
            "iso_edges": iso_edges, "tri_edges": tri, "patch_edges": patch,
            "window": {"theta0": THETA0, "a": A, "v0": V0, "b": B,
                       "q_levels": Q_LEVELS, "dmax": round(dmax, 2)}}


def build_part(sk: dict, p: dict, item: dict) -> dict:
    R, S = item["rows"], item["seg"]
    rows = prof_for(sk, p, R)
    V = wire3d.revolve_vertices(rows, S)
    seam_local = wire3d.closure_ratio(V)
    unwrap = wire3d.unwrap_ratio(rows)
    cons = wire3d.consistency(V, 0)
    Hp = p["H_px"] * PX2W
    scale = Hp / wire3d.H
    cx, cy = p["center_px"]
    center = [round((cx - CX) * PX2W, 2), round((500 - cy) * PX2W, 2),
              -150.0 if p["key"] == "tail" else 0.0]
    Rot = (dp.rot_y(0.0) @
           dp.rot_z(math.radians(p["tilt_z_deg"])) @
           dp.rot_x(math.radians(p["tilt_x_deg"])))
    Vw = (V.reshape(-1, 3) * scale) @ Rot.T + np.array(center, float)
    Vw = Vw.reshape(R, S, 3)
    seam_world = wire3d.closure_ratio(Vw)
    # 切割变形在局部网格上做，再同一刚体变换到世界（才能保证同源）
    dmax = min(DMAX, max(2.0, item["r_world"] * 0.06))
    cut = cut_and_deform(V, S, dmax)
    def to_world(edges):
        arr = np.array(edges, float).reshape(-1, 3)
        out = (arr * scale) @ Rot.T + np.array(center, float)
        return np.round(out, 2).reshape(-1, 2, 3).tolist()
    return {"key": p["key"], "name": p["name"], "group": p["group"],
            "color": p["color"], "rows": R, "seg": S,
            "H_part": round(Hp, 2),
            "r_max_norm": round(p["half_w_px"] / p["H_px"], 6),
            "center": center,
            "tilt_z_deg": p["tilt_z_deg"], "tilt_x_deg": p["tilt_x_deg"],
            "scale": round(scale, 6),
            "profile": rows, "verts": np.round(Vw, 2).reshape(-1).tolist(),
            "verts_local": np.round(V, 2).reshape(-1).tolist(),
            "unwrap_ratio": unwrap, "seam_local": seam_local,
            "seam_world": seam_world, "triview_consistency": cons,
            "anchor_sha256": hashlib.sha256(json.dumps(
                {k: p[k] for k in ("bbox_px", "center_px", "H_px",
                                   "half_w_px", "tilt_z_deg", "tilt_x_deg")},
                sort_keys=True).encode()).hexdigest(),
            "sha256_verts": hashlib.sha256(json.dumps(
                np.round(Vw, 2).reshape(-1).tolist()).encode()).hexdigest(),
            "cut": {
                "cut_vertex_count": cut["cut_vertex_count"],
                "iso_edges": to_world(cut["iso_edges"]),
                "tri_edges": to_world(cut["tri_edges"]),
                "patch_edges": to_world(cut["patch_edges"]),
                "iso_count": len(cut["iso_edges"]),
                "tri_count": len(cut["tri_edges"]),
                "patch_count": len(cut["patch_edges"]),
                "window": cut["window"],
            }}


def build_case(sk: dict, plan: dict) -> dict:
    parts = [build_part(sk, p, it)
             for p, it in zip(sk["parts"], plan["parts"])]
    case = {
        "key": "deer_lod", "kind": "adaptive_granularity_cut_deform",
        "kernel": "wire3d.revolve_vertices（与 130 器型同一内核）",
        "skeleton": "examples/v57/skeleton.json（锚点唯一口径，未改锚点）",
        "plan": "examples/v58/lod_plan.json（逐件 rows/seg 唯一口径）",
        "px_to_world": round(PX2W, 6),
        "part_count": len(parts), "groups": sk["groups"],
        "parts": parts,
        "totals": plan["totals"],
        "invariants": {
            "unwrap_range": [min(p["unwrap_ratio"] for p in parts),
                             max(p["unwrap_ratio"] for p in parts)],
            "seam_local_range": [min(p["seam_local"]["seam_ratio"] for p in parts),
                                 max(p["seam_local"]["seam_ratio"] for p in parts)],
            "seam_world_range": [min(p["seam_world"]["seam_ratio"] for p in parts),
                                 max(p["seam_world"]["seam_ratio"] for p in parts)],
            "rigid_transform_only": True, "endpoints_nonzero": True,
            "anchors_unchanged": all(
                p["anchor_sha256"] == q["anchor_sha256"]
                for p, q in zip(parts, json.load(open(V57CASE, encoding="utf-8"))["parts"])),
        },
        "declaration": "逐件自适应 rows/seg 由 lod_plan 判据决定；"
                       "刚体变换口径与锚点表沿用 v57、锚点 sha256 不变；"
                       "切割变形为派生表现层，不回写外壳 verts、"
                       "不进展开比/接缝比/三视一致性；总装三视与角度册同源投影；"
                       "象层不进几何；不并入 130 registry",
    }
    with open(CASE, "w", encoding="utf-8") as f:
        json.dump(case, f, ensure_ascii=False, indent=2)
    return case


# ---------- 自适应投影（不再硬编码 30/48） ----------
def part_triview(V):
    """轻量同源投影：同一份部件 verts 取纬线 + 主经线，R/S 自适应。"""
    R, Sg = V.shape[:2]
    seg = []
    for j in sorted(set(list(range(0, R, max(1, R // 8))) + [R - 1])):
        for i in range(Sg):
            seg.append((V[j, i], V[j, (i + 1) % Sg]))
    for i in (0, Sg // 4, Sg // 2, 3 * Sg // 4):
        for j in range(R - 1):
            seg.append((V[j, i], V[j + 1, i]))
    f = {"front": lambda p: (p[0], -p[1]),
         "side": lambda p: (p[2], -p[1]),
         "top": lambda p: (p[0], p[2])}
    out = {k: [] for k in f}
    for a, b in seg:
        for k, ff in f.items():
            ax, ay = ff(a)
            bx, by = ff(b)
            out[k].append((ax, ay, bx, by))
    return out


def program_row_width(case: dict, color_group: str = "all"):
    BLUE_KEYS = {"鹿角", "脚"}
    pts = []
    for p in case["parts"]:
        sel = (color_group == "all" or
               (color_group == "blue" and p["group"] in BLUE_KEYS) or
               (color_group == "white" and p["group"] not in BLUE_KEYS))
        if not sel:
            continue
        V = np.array(p["verts"], float).reshape(p["rows"], p["seg"], 3)
        pts.append(V.reshape(-1, 3))
    P = np.concatenate(pts)
    xs = P[:, 0] / PX2W + CX
    ys = 500 - P[:, 1] / PX2W
    out = []
    for y in range(0, 1014, 5):
        m = (ys >= y) & (ys < y + 5)
        if m.sum() > 2:
            out.append([y, (float(xs[m].max()) - float(xs[m].min())) / 2.0,
                        float(xs[m].min()), float(xs[m].max())])
    return out


def fit_check(sk: dict, case: dict) -> dict:
    ref = sk["row_width_front"]
    A, wm, bm = ds.masks()
    cw, _ = ds._compare(ref, program_row_width(case, "white"))
    cb, _ = ds._compare(ds.row_width(bm), program_row_width(case, "blue"))
    v57 = json.load(open(V57CASE, encoding="utf-8"))
    c57, _ = ds._compare(ref, ds.program_row_width(v57, "white"))
    d = {
        "kind": "silhouette_fit_check_adaptive",
        "reference": "front.png 白/蓝主体逐 5px 行半宽（分通道同口径）",
        "program": "19 部件自适应 verts 正投影逐 5px 行半宽",
        "white": cw, "blue": cb,
        "mae_px": cw["mae_px"], "mae_blue_px": cb["mae_px"],
        "max_err_px": cw["max_err_px"],
        "over_contour_rows": cw["over_contour_rows"],
        "over_contour_sample": cw["over_contour_sample"],
        "rows_compared": cw["rows_compared"],
        "v57_mae_px": c57["mae_px"],
        "delta_vs_v57_px": round(c57["mae_px"] - cw["mae_px"], 3),
        "monotone_granularity": all(p["rows"] >= 30 and p["seg"] >= 48
                                    for p in case["parts"]),
        "not_regressive": cw["mae_px"] <= c57["mae_px"] + 0.5,
        "note": "B134 粒度升级不应让轮廓变差：下限锁 v57 基线 30×48、"
                "细化只增不减；与 v57 同口径对比；"
                "误差含剖面离散化、刚体倾角与环向采样，不伪造吻合",
    }
    with open(FIT, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    return d


# ---------- SVG ----------
def seg_svg(seg, sc, ox, oy, color, op=0.72, wid=0.42):
    return ('<g stroke="%s" stroke-width="%.2f" opacity="%.2f" fill="none">'
            % (color, wid, op) +
            "".join('<line x1="%.0f" y1="%.0f" x2="%.0f" y2="%.0f"/>'
                    % (x1 * sc + ox, y1 * sc + oy, x2 * sc + ox, y2 * sc + oy)
                    for x1, y1, x2, y2 in seg) + "</g>")


def build_triview(case: dict) -> str:
    W, Hh = 3 * 360, 620
    edges, views = [], {"front": [], "side": [], "top": []}
    for p in case["parts"]:
        V = np.array(p["verts"], float).reshape(p["rows"], p["seg"], 3)
        e = part_triview(V)
        edges.append(e)
        for k in views:
            views[k] += e[k]
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<svg xmlns="http://www.w3.org/2000/svg" '
           'viewBox="0 0 %d %d" width="%d" height="%d">' % (W, Hh, W, Hh),
           '<rect width="%d" height="%d" fill="#ffffff"/>' % (W, Hh)]
    labels = {"front": "正视（x, −y）", "side": "侧视（z, −y）",
              "top": "俯视（x, z）"}
    for i, k in enumerate(("front", "side", "top")):
        gx = i * 360
        out.append('<rect x="%d" y="30" width="359" height="%d" '
                   'fill="none" stroke="#e3e6e0"/>' % (gx, Hh - 30))
        out.append('<text x="%d" y="20" font-size="12" fill="#3b6ea8" '
                   'font-family="sans-serif">%s</text>' % (gx + 10, labels[k]))
        sc, ox, oy = dp.fit(views[k], 360, Hh - 30, 14)
        for e, p in zip(edges, case["parts"]):
            out.append('<g transform="translate(%d,30)">%s</g>'
                       % (gx, seg_svg(e[k], sc, ox, oy, p["color"], .72, .40)))
    out.append('<text x="10" y="%d" font-size="10" fill="#6b7280" '
               'font-family="sans-serif">19 件自适应颗粒度 · 同一份世界 verts '
               '投影 · 白＝头身肢耳尾 蓝＝角与脚</text>' % (Hh - 10))
    out.append("</svg>")
    s = "\n".join(out)
    os.makedirs(OUTDIR, exist_ok=True)
    with open(TRIVIEW, "w", encoding="utf-8") as f:
        f.write(s)
    return s


def build_sheet(case: dict, plan: dict) -> str:
    CW, CH, COLS = 300, 210, 3
    n = case["part_count"]
    rowsn = math.ceil(n / COLS)
    W, Hh = COLS * CW, rowsn * CH
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<svg xmlns="http://www.w3.org/2000/svg" '
           'viewBox="0 0 %d %d" width="%d" height="%d">' % (W, Hh, W, Hh),
           '<rect width="%d" height="%d" fill="#ffffff"/>' % (W, Hh)]
    for idx, (p, it) in enumerate(zip(case["parts"], plan["parts"])):
        gx, gy = (idx % COLS) * CW, (idx // COLS) * CH
        V = np.array(p["verts"], float).reshape(p["rows"], p["seg"], 3)
        tv = part_triview(V)
        out.append('<rect x="%d" y="%d" width="%d" height="%d" '
                   'fill="none" stroke="#e3e6e0"/>' % (gx, gy, CW - 2, CH - 2))
        out.append('<text x="%d" y="%d" font-size="11" fill="#22262c" '
                   'font-family="sans-serif">%s · %s</text>'
                   % (gx + 8, gy + 15, sm.esc(p["key"]), sm.esc(p["name"])))
        out.append('<text x="%d" y="%d" font-size="9" fill="#6b7280" '
                   'font-family="sans-serif">%d×%d · 切中 %d · 接缝 %.2f</text>'
                   % (gx + 8, gy + 28, p["rows"], p["seg"],
                      p["cut"]["cut_vertex_count"],
                      p["seam_world"]["seam_ratio"]))
        for k2, k in enumerate(("front", "side", "top")):
            sw, sh = 94, CH - 44
            sc, ox, oy = dp.fit(tv[k], sw, sh, 6)
            out.append('<g transform="translate(%d,%d)">%s</g>'
                       % (gx + 4 + k2 * sw, gy + 36,
                          seg_svg(tv[k], sc, ox, oy, p["color"], .80, .55)))
            out.append('<text x="%d" y="%d" font-size="8" fill="#3b6ea8" '
                       'font-family="sans-serif">%s</text>'
                       % (gx + 8 + k2 * sw, gy + CH - 6,
                          {"front": "正", "side": "侧", "top": "俯"}[k]))
    out.append("</svg>")
    s = "\n".join(out)
    with open(SHEET, "w", encoding="utf-8") as f:
        f.write(s)
    return s


def build_granularity_svg(plan: dict) -> str:
    """颗粒度谱：每件 rows / seg / 切中顶点数三栏条形，判据写在页眉。"""
    CW, CH, COLS = 300, 96, 3
    n = plan["part_count"]
    rowsn = math.ceil(n / COLS)
    W, Hh = COLS * CW, 80 + rowsn * CH
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<svg xmlns="http://www.w3.org/2000/svg" '
           'viewBox="0 0 %d %d" width="%d" height="%d">' % (W, Hh, W, Hh),
           '<rect width="%d" height="%d" fill="#ffffff"/>' % (W, Hh),
           '<text x="12" y="22" font-size="14" fill="#22262c" '
           'font-family="sans-serif">逐件自适应颗粒度谱（判据先声明后跑）</text>',
           '<text x="12" y="42" font-size="10" fill="#6b7280" '
           'font-family="sans-serif">rows：行半宽插值 MAE ≤ %.1f px 的最小候选 '
           '· seg：近方网格 arc/row≈1，弦高 ≤ %.2f</text>'
           % (PROFILE_TOL_PX, CHORD_TOL),
           '<text x="12" y="58" font-size="10" fill="#6b7280" '
           'font-family="sans-serif">赭＝rows／蓝＝seg／绿＝窗内切中顶点数（归一到各自最大值）</text>']
    mxr = max(x["rows"] for x in plan["parts"])
    mxs = max(x["seg"] for x in plan["parts"])
    mxv = max(c["cut"]["cut_vertex_count"]
              for c in json.load(open(CASE, encoding="utf-8"))["parts"])
    cs = json.load(open(CASE, encoding="utf-8"))["parts"]
    for idx, (it, c) in enumerate(zip(plan["parts"], cs)):
        gx, gy = (idx % COLS) * CW, 80 + (idx // COLS) * CH
        out.append('<rect x="%d" y="%d" width="%d" height="%d" '
                   'fill="none" stroke="#e3e6e0"/>' % (gx + 4, gy, CW - 8, CH - 6))
        out.append('<text x="%d" y="%d" font-size="10" fill="#22262c" '
                   'font-family="sans-serif">%s · %d×%d · %d 顶点</text>'
                   % (gx + 10, gy + 14, sm.esc(it["key"]),
                      it["rows"], it["seg"], it["vertices"]))
        bars = [("#b07a45", it["rows"] / mxr),
                ("#3b6ea8", it["seg"] / mxs),
                ("#4f8a5b", c["cut"]["cut_vertex_count"] / max(mxv, 1))]
        for bi, (col, f) in enumerate(bars):
            yy = gy + 24 + bi * 17
            out.append('<rect x="%d" y="%d" width="%d" height="9" '
                       'fill="#eef1ec"/>' % (gx + 10, yy, CW - 90))
            out.append('<rect x="%d" y="%d" width="%d" height="9" '
                       'fill="%s" opacity=".85"/>'
                       % (gx + 10, yy, int((CW - 90) * f), col))
        out.append('<text x="%d" y="%d" font-size="9" fill="#6b7280" '
                   'font-family="sans-serif">MAE %.2fpx · arc/row %.2f · 切中 %d</text>'
                   % (gx + 10, gy + CH - 14, it["profile_mae_px"],
                      it["aspect_arc_over_row"], c["cut"]["cut_vertex_count"]))
    out.append("</svg>")
    s = "\n".join(out)
    with open(LODSVG, "w", encoding="utf-8") as f:
        f.write(s)
    return s


def build_overlay(sk: dict, case: dict) -> str:
    W, Hh = 660, 1040
    sc = Hh / 1014.0
    ox = (W - 616 * sc) / 2
    def pt(y, half, sign=1):
        return (ox + (CX + sign * half) * sc, y * sc)
    ref = sk["row_width_front"]
    got = {r[0]: r for r in program_row_width(case, "white")}
    gotb = {r[0]: r for r in program_row_width(case, "blue")}
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<svg xmlns="http://www.w3.org/2000/svg" '
           'viewBox="0 0 %d %d" width="%d" height="%d">' % (W, Hh, W, Hh),
           '<rect width="%d" height="%d" fill="#ffffff"/>' % (W, Hh),
           '<text x="14" y="22" font-size="14" fill="#22262c" '
           'font-family="sans-serif">原图轮廓（蓝） vs 自适应粒度骨架（赭）</text>']
    for sign in (-1, 1):
        pts = [pt(y, half, sign) for y, half, l, r in ref]
        out.append('<polyline fill="none" stroke="#3b6ea8" stroke-width="1.6" '
                   'points="%s"/>' % " ".join("%.1f,%.1f" % q for q in pts))
    for sign in (-1, 1):
        pts = [pt(y, got[y][1], sign) for y in sorted(got) if y <= 1010]
        out.append('<polyline fill="none" stroke="#b07a45" stroke-width="1.6" '
                   'opacity=".9" points="%s"/>'
                   % " ".join("%.1f,%.1f" % q for q in pts))
    for sign in (-1, 1):
        pts = [pt(y, gotb[y][1], sign) for y in sorted(gotb) if y <= 1010]
        out.append('<polyline fill="none" stroke="#1f8fd8" stroke-width="1.2" '
                   'stroke-dasharray="4,3" opacity=".65" points="%s"/>'
                   % " ".join("%.1f,%.1f" % q for q in pts))
    out.append('<text x="14" y="%d" font-size="11" fill="#6b7280" '
               'font-family="sans-serif">同一坐标系 · 赭＝白部件轮廓，蓝虚＝蓝部件轮廓</text>'
               % (Hh - 12))
    out.append("</svg>")
    s = "\n".join(out)
    with open(OVERLAY, "w", encoding="utf-8") as f:
        f.write(s)
    return s


CSS = dp.CSS + """
.legend{font-size:11px;color:var(--sub);margin:6px 0}
.cutbar button{min-width:74px}
"""

TPL = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>拓扑线图 · 自适应颗粒度骨架与回旋体切割变形 ｜ vector-replica-kit</title>
<style>__CSS__</style></head><body><div class="wrap">
<header><h1>拓扑线图 → 自适应颗粒度骨架 + 回旋体切割变形（第 56 轮）</h1>
<div class="sub">四边经纬网（近方）／三角剖分／同心等深环与贴附弧面片三种网格语言，
把 19 件一律 30×48 升级成<b>逐件自适应 rows×seg</b>；再按椭圆窗做切割变形，
窗内切中顶点数即「需要多少颗粒度细化」的答案 ｜ 单文件零外链</div>
<nav><a href="index.html">门户</a><a href="deer_skeleton.html">上一轮固定骨架</a>
<a href="shouchi_topology.html">拓扑三档</a><a href="gates.html">校核仪表盘</a>
<a href="decision_report.html">决策汇报</a></nav>
<div class="stats">
<div class="stat"><b>19</b> 件自适应</div>
<div class="stat"><b>__ROWS__</b> rows 档</div>
<div class="stat"><b>__SEG__</b> seg 档</div>
<div class="stat"><b>__VERT__</b> 顶点</div>
<div class="stat"><b>__CUT__</b> 窗内切中</div>
<div class="stat"><b>__MAE__px</b> 轮廓 MAE</div></div>
<div class="reading"><b>这一轮怎么定颗粒度</b>：__READING__</div></header>

<div class="card"><h2>① 颗粒度谱（判据先声明后跑 · 逐件可复算）</h2>
<img class="xiang" src="data:image/svg+xml;base64,__LODSVG__" alt="颗粒度谱">
<div class="legend">赭＝rows（行半宽插值 MAE ≤ 2.0 px 的最小候选）／
蓝＝seg（近方网格 arc/row≈1、弦高 ≤ 0.60）／
绿＝窗内切中顶点数。<a href="deer_lod/granularity.svg">独立 SVG</a> ·
<a href="../../examples/v58/lod_plan.json">判据与误差曲线</a></div></div>

<div class="card"><h2>② 对照原图（轮廓叠在同一坐标系）</h2>
<div style="max-width:420px;margin:0 auto">
<img class="xiang" src="data:image/svg+xml;base64,__OVERLAY__" alt="轮廓对照"></div>
<div class="cols">__REFS__</div>
<div class="sub">较 v57（__V57__ px）__DELTA__；
<a href="../../examples/v58/fit_check.json">逐行误差口径</a></div></div>

<div class="card"><h2>③ 三维立体模型（自适应粒度 · 分组开关 · 切割层）</h2>
<div class="bar">__BTNS__
<button id="red">红线</button><button id="spin">自转</button></div>
<div class="bar cutbar">
<button id="c0" class="on">0 外壳</button><button id="c1">1 等深环</button>
<button id="c2">2 三角剖分</button><button id="c3">3 弧面片</button>
<button id="c4">A 三层全开</button></div>
<div id="stage"><canvas id="gl"></canvas></div>
<div class="sub">每件仍由 <code>wire3d.revolve_vertices</code> 独立复算，
但 rows/seg 只读 <code>examples/v58/lod_plan.json</code>；
3D 与三视投影全部自适应 R/S，不再硬编码 30/48。
变换仅刚体＋各向同性缩放，锚点 sha256 与 v57 逐件一致；
切割层是<b>派生表现层</b>，不回写外壳 verts、不进展开比/接缝比。</div></div>

<div class="card"><h2>④ 总装三视（同一份世界 verts 投影）</h2>
<img class="xiang" src="data:image/svg+xml;base64,__SVG__" alt="总装三视"></div>

<div class="card"><h2>⑤ 部件角度册（19 张独立三视 · 标粒度与切中数）</h2>
<img class="xiang" src="data:image/svg+xml;base64,__SHEET__" alt="部件角度册">
<div class="sub"><a href="deer_lod/triview.svg">总装 SVG</a> ·
<a href="deer_lod/parts_sheet.svg">角度册 SVG</a></div></div>

<div class="card"><h2>颗粒度台账（机器可复算）</h2>
<table><tr><th>部件</th><th>rows×seg / 顶点</th><th>MAE · arc/row · 切中</th></tr>__PARAMS__</table>
<div class="note"><b>如实边界</b>：__NONREV__
<br>拓扑线图只证象不立规；粗量测是读数非逐点实测复原；
切割变形为派生层、不回写外壳、不进几何判据；
不并入 130 registry，既有成果逐字节未动，不宣称审美提升。</div></div>
<footer>vector-replica-kit · MIT · 第 56 轮 · 自适应颗粒度与切割变形</footer></div>
<script>__THREE__</script>
<script>
const M=__MODEL__;
const S={yaw:.35,pitch:.12,radius:1900,red:false,spin:false,cut:0};
let renderer,scene,camera,objs=[];
const COL={bone:0x22262c,red:0xd12f2a,iso:0x3b6ea8,tri:0x8a6d3b,patch:0x4f8a5b};
function flat(ps){const o=[];ps.forEach(function(p){
 o.push(p[0][0],p[0][1],p[0][2],p[1][0],p[1][1],p[1][2])});return o}
function edges(p,stride){const R=p.rows,Sg=p.seg,g=[],b=[],V=p.v;
 function v(j,i){i=i%Sg;const k=3*(j*Sg+i);return [V[k],V[k+1],V[k+2]]}
 const st=Math.max(1,Math.round(R/15));
 for(let j=0;j<R-1;j+=st){const j2=Math.min(j+st,R-1);
  for(let i=0;i<Sg;i+=stride){const a=v(j,i),c=v(j2,i);g.push([a,c]);
   if(i%Math.max(4,Math.round(Sg/12))===0)b.push([a,c]);}}
 for(let j=0;j<R;j+=st){for(let i=0;i<Sg;i+=stride){
  const a=v(j,i),c=v(j,i+stride);g.push([a,c]);
  if(j===0||j>=R-st)b.push([a,c]);}}
 return {g:g,b:b};}
function lineObj(ps,col,op){const gg=new THREE.BufferGeometry();
 gg.setAttribute('position',new THREE.Float32BufferAttribute(flat(ps),3));
 return new THREE.LineSegments(gg,new THREE.LineBasicMaterial(
  {color:col,transparent:true,opacity:op,depthTest:false}));}
function clear3d(){objs.forEach(function(o){scene.remove(o);
 o.geometry.dispose();o.material.dispose();});objs=[];}
function E2(es){return es.map(function(e){return [e[0],e[1]];});}
function draw(){clear3d();M.parts.forEach(function(p){
 if(!p.on)return;const e=edges(p,Math.max(1,Math.round(p.seg/24)));
 const c=parseInt(p.color.slice(1),16);
 objs.push(lineObj(e.g,c,.58));
 objs.push(lineObj(e.b,S.red?COL.red:COL.bone,.9));
 if(S.cut===1||S.cut===4)objs.push(lineObj(E2(p.iso),COL.iso,.9));
 if(S.cut===2||S.cut===4)objs.push(lineObj(E2(p.tri),COL.tri,.75));
 if(S.cut===3||S.cut===4)objs.push(lineObj(E2(p.patch),COL.patch,.85));
});objs.forEach(function(o){scene.add(o);});}
function init(){const cv=document.getElementById('gl');
 renderer=new THREE.WebGLRenderer({canvas:cv,antialias:true,alpha:true});
 renderer.setPixelRatio(Math.min(devicePixelRatio,2));
 scene=new THREE.Scene();camera=new THREE.PerspectiveCamera(38,1,.1,30000);
 const st=document.getElementById('stage');
 function rz(){renderer.setSize(st.clientWidth,st.clientHeight,false);
  camera.aspect=st.clientWidth/st.clientHeight;camera.updateProjectionMatrix();}
 rz();addEventListener('resize',rz);draw();
 let drag=false,lx=0,ly=0;
 cv.addEventListener('pointerdown',function(e){drag=true;lx=e.clientX;ly=e.clientY;
  cv.setPointerCapture(e.pointerId);});
 cv.addEventListener('pointerup',function(){drag=false;});
 cv.addEventListener('pointermove',function(e){if(!drag)return;
  S.yaw+=(e.clientX-lx)*.008;S.pitch+=(e.clientY-ly)*.006;
  S.pitch=Math.max(-1.2,Math.min(1.2,S.pitch));lx=e.clientX;ly=e.clientY;});
 cv.addEventListener('wheel',function(e){e.preventDefault();
  S.radius=Math.max(900,Math.min(6000,S.radius+e.deltaY));},{passive:false});
 M.groups.forEach(function(g,k){document.getElementById('g'+k).onclick=function(){
  const on=!this.classList.contains('on');this.classList.toggle('on',on);
  M.parts.forEach(function(p){if(p.group===g)p.on=on;});draw();};});
 [['c0',0],['c1',1],['c2',2],['c3',3],['c4',4]].forEach(function(q){
  document.getElementById(q[0]).onclick=function(){S.cut=q[1];
   ['c0','c1','c2','c3','c4'].forEach(function(x){
    document.getElementById(x).classList.remove('on');});
   this.classList.add('on');draw();};});
 document.getElementById('red').onclick=function(){S.red=!S.red;
  this.classList.toggle('on',S.red);draw();};
 document.getElementById('spin').onclick=function(){S.spin=!S.spin;
  this.classList.toggle('on',S.spin);};
 function loop(){requestAnimationFrame(loop);if(S.spin)S.yaw+=.006;
  camera.position.set(Math.sin(S.yaw)*S.radius*Math.cos(S.pitch),
   Math.sin(S.pitch)*S.radius,Math.cos(S.yaw)*S.radius*Math.cos(S.pitch));
  camera.lookAt(0,0,0);renderer.render(scene,camera);}
 loop();}
init();
</script></body></html>"""


def build_page(sk: dict, case: dict, plan: dict, fit: dict,
               svgs: tuple) -> str:
    overlay, lodsvg, svg, sheet = svgs
    groups = case["groups"]
    model = {"groups": groups,
             "parts": [{"key": p["key"], "name": p["name"],
                        "group": p["group"], "color": p["color"],
                        "rows": p["rows"], "seg": p["seg"],
                        "v": p["verts"], "on": True,
                        "iso": p["cut"]["iso_edges"],
                        "tri": p["cut"]["tri_edges"],
                        "patch": p["cut"]["patch_edges"]}
                       for p in case["parts"]]}
    refs = "".join(
        '<div><img class="xiang" src="data:image/jpeg;base64,%s" alt="%s">'
        '<div class="sub"><b>%s</b></div></div>'
        % (base64.b64encode(open(os.path.join(
            ROOT, "examples/v56/view_%s.jpg" % f), "rb").read()).decode(),
            f, {"front": "正视", "back": "背视", "side": "侧视"}[f])
        for f in ("front", "back", "side"))
    btns = "".join('<button id="g%d" class="on">%s</button>'
                   % (k, sm.esc(g)) for k, g in enumerate(groups))
    prow = "".join(
        '<tr><td>%s · %s</td><td>%d×%d / %d</td>'
        '<td>%.2fpx · %.2f · %d</td></tr>'
        % (sm.esc(p["key"]), sm.esc(p["name"]), p["rows"], p["seg"],
           p["rows"] * p["seg"], it["profile_mae_px"],
           it["aspect_arc_over_row"], p["cut"]["cut_vertex_count"])
        for p, it in zip(case["parts"], plan["parts"]))
    with open(os.path.join(ROOT, "third_party/zhiqi_vendor/three.min.js"),
              encoding="utf-8") as f:
        three = f.read()
    t = plan["totals"]
    delta = fit["delta_vs_v57_px"]
    h = (TPL.replace("__CSS__", CSS).replace("__THREE__", three)
         .replace("__MODEL__", json.dumps(model, ensure_ascii=False))
         .replace("__REFS__", refs).replace("__BTNS__", btns)
         .replace("__OVERLAY__", base64.b64encode(overlay.encode()).decode())
         .replace("__LODSVG__", base64.b64encode(lodsvg.encode()).decode())
         .replace("__SVG__", base64.b64encode(svg.encode()).decode())
         .replace("__SHEET__", base64.b64encode(sheet.encode()).decode())
         .replace("__ROWS__", str(len(t["rows_distinct"])))
         .replace("__SEG__", str(len(t["seg_distinct"])))
         .replace("__VERT__", str(t["vertices"]))
         .replace("__CUT__", str(sum(p["cut"]["cut_vertex_count"]
                                     for p in case["parts"])))
         .replace("__MAE__", str(fit["mae_px"]))
         .replace("__V57__", str(fit["v57_mae_px"]))
         .replace("__DELTA__", ("改善 %.3f px" % delta if delta > 0
                                else "变化 %.3f px，如实登记不藏" % delta))
         .replace("__READING__", sm.esc(READING))
         .replace("__PARAMS__", prow)
         .replace("__NONREV__", " ".join(sm.esc(x) for x in dp.NONREVOLVED)))
    off = wire3d.offline_check(h)
    if not off.get("ok"):
        raise SystemExit("deer_lod.html 零外链校核失败: %s" % off)
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(h)
    return h


def run() -> dict:
    os.makedirs(OUTDIR, exist_ok=True)
    sk = json.load(open(SKEL, encoding="utf-8"))
    plan = build_plan(sk)
    case = build_case(sk, plan)
    fit = fit_check(sk, case)
    svgs = (build_overlay(sk, case), build_granularity_svg(plan),
            build_triview(case), build_sheet(case, plan))
    h = build_page(sk, case, plan, fit, svgs)
    man = {
        "version": "5.8", "kind": "adaptive_granularity_cut_deform",
        "track": "第 56 轮 · 按拓扑线图升级骨架 + 回旋体切割变形 + 颗粒度细化",
        "reading": READING,
        "topology_sources": [
            "v55 拓扑线图 A：四边经纬网（近方网格）→ seg 判据",
            "v55 拓扑线图 B：三角剖分（同一顶点集对角剖分）→ 窗内切割",
            "v55 拓扑线图 C：同心等深环 + 贴附弧面片 → 等深内凹与弧面片",
        ],
        "plan": {"path": "examples/v58/lod_plan.json", "sha256": sm.sha(PLAN),
                 "criteria": plan["criteria"], "totals": plan["totals"]},
        "case": {"path": "examples/v58/case.json", "sha256": sm.sha(CASE),
                 "parts": case["part_count"], "invariants": case["invariants"]},
        "fit_check": {"path": "examples/v58/fit_check.json", **fit},
        "cut_totals": {
            "cut_vertices": sum(p["cut"]["cut_vertex_count"]
                                for p in case["parts"]),
            "iso_edges": sum(p["cut"]["iso_count"] for p in case["parts"]),
            "tri_edges": sum(p["cut"]["tri_count"] for p in case["parts"]),
            "patch_edges": sum(p["cut"]["patch_count"] for p in case["parts"]),
            "window": case["parts"][0]["cut"]["window"],
            "note": "切割层为派生表现层，不回写外壳 verts、不进几何判据",
        },
        "products": {
            "page": {"path": "docs/deer_lod.html",
                     "bytes": len(h.encode()),
                     "offline": wire3d.offline_check(h)},
            "overlay": {"path": "docs/deer_lod/overlay.svg",
                        "bytes": os.path.getsize(OVERLAY),
                        "sha256": sm.sha(OVERLAY)},
            "granularity": {"path": "docs/deer_lod/granularity.svg",
                            "bytes": os.path.getsize(LODSVG),
                            "sha256": sm.sha(LODSVG)},
            "triview_svg": {"path": "docs/deer_lod/triview.svg",
                            "bytes": os.path.getsize(TRIVIEW),
                            "sha256": sm.sha(TRIVIEW)},
            "parts_sheet": {"path": "docs/deer_lod/parts_sheet.svg",
                            "bytes": os.path.getsize(SHEET),
                            "sha256": sm.sha(SHEET)},
        },
        "non_revolved_features": dp.NONREVOLVED,
        "registry_130_untouched": True,
        "declaration": case["declaration"] + "；拓扑线图只证象不立规；"
                       "冻结图保留平台标记作证、展示层同色遮罩；"
                       "全部生成推断、非实测非真迹、不宣称审美提升",
    }
    with open(MAN, "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    return man


if __name__ == "__main__":
    r = run()
    t, c, f = r["plan"]["totals"], r["cut_totals"], r["fit_check"]
    print("自适应颗粒度：%d 件 / rows %s / seg %s / 顶点 %d（v57 %d）"
          " / 切中 %d / 等深 %d 三角 %d 弧面片 %d"
          " / 白组 MAE %s（v57 %s，Δ %s）/ 页 %.2f MB / 零外链 %s"
          % (r["case"]["parts"], t["rows_distinct"], t["seg_distinct"],
             t["vertices"], t["v57_vertices"], c["cut_vertices"],
             c["iso_edges"], c["tri_edges"], c["patch_edges"],
             f["mae_px"], f["v57_mae_px"], f["delta_vs_v57_px"],
             r["products"]["page"]["bytes"] / 1048576,
             r["products"]["page"]["offline"]["ok"]))
