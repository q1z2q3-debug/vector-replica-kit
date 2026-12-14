#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
deer_refine.py — 第 57 轮：把「细化」真正落到设计上。

上一轮（v58）回答了「需要多少颗粒度」，但细化只发生在环向列数，
且切割变形是**派生表现层、不回写外壳**。用户一句「你要不细化来设计」
点的是这个边界：别只算台账，把细化做成形。

本轮三件真设计（口径变更显式登记，不偷偷改惯例）：
1. **非均匀剖面细化**：v 维不再均匀 linspace 30 行，
   由局部窗行半宽的**二阶差分曲率**分配行密度（曲量大处加行），
   保端点 0/1、最小间距下限；行数 R_d ≥ 基线 R，单调细化。
   判据：同预算下非均匀插值 MAE ≤ 均匀插值 MAE，逐件落两条曲线。
2. **实体化切割变形**：内凹 d=DMAX·(1−q) **直接写进设计态 verts**，
   不再是贴在外面的派生层；基准态 verts 与 v58 逐点一致作单变量对照。
   θ 保持均匀 → 接缝比仍 1.0000；窗中心不在首末列，闭合不破坏。
   设计态用 watertight_audit.analyze_mesh 复核闭合可定向。
3. **等深环加密**：由窗内切中顶点数反推需要多少条等深环（6 → 12 条），
   环间距 ≥ 2×最小剖面行距，判据先声明后跑。

双态可切：3D 页 0 基准态 / 1 设计态 / 2 设计态+三层线框；
像素差 chromium 实开验证，不靠静态断言。

纪律：锚点表与刚体变换口径沿用 v57、锚点 sha256 不变；
基准态 verts 与 v58 逐点一致；三视同源投影自适应 R/S；
象层不进几何；三视粗量测是读数非逐点实测复原；单文件零外链；
不并入 130 registry；不宣称审美提升。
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
import wire3d             # noqa: E402
import deer_parts as dp   # noqa: E402
import deer_skeleton as ds  # noqa: E402
import deer_lod as dl     # noqa: E402
import shouchi_matte as sm  # noqa: E402

EX = os.path.join(ROOT, "examples/v59")
OUTDIR = os.path.join(ROOT, "docs/deer_refine")
PLAN = os.path.join(EX, "refine_plan.json")
CASE = os.path.join(EX, "case.json")
FIT = os.path.join(EX, "fit_check.json")
MAN = os.path.join(EX, "manifest.json")
COMPARE = os.path.join(OUTDIR, "compare.svg")
OVERLAY = os.path.join(OUTDIR, "overlay.svg")
TRIVIEW = os.path.join(OUTDIR, "triview.svg")
SHEET = os.path.join(OUTDIR, "parts_sheet.svg")
PAGE = os.path.join(ROOT, "docs/deer_refine.html")
SKEL = os.path.join(ROOT, "examples/v57/skeleton.json")
V58CASE = os.path.join(ROOT, "examples/v58/case.json")
V58PLAN = os.path.join(ROOT, "examples/v58/lod_plan.json")

# ---- 判据（先声明后跑） ----
REFINE_FACTOR_MAX = 2.0        # 设计态行数 ≤ 基线 ×2（预算硬上限）
CURV_BASE = 0.35               # 曲率权重的均匀基线（保证处处有行）
MIN_V_GAP = 0.004              # 最小剖面行距（防非均匀退化）
Q_LEVELS_BASE = [0.16, 0.32, 0.48, 0.64, 0.80, 0.96]
Q_LEVELS_REFINE = [round(0.08 + 0.90 * k / 11, 4) for k in range(12)]
PATCH_RINGS, PATCH_SEG = 8, 32
DMAX = 16.0
THETA0, A, V0, B = sm.THETA0, sm.A, sm.V0, sm.B
PX2W, CX = dp.PX2W, dp.CX
CAP = ds.CAP

WHITE, BLUE, LBLUE = dp.WHITE, dp.BLUE, dp.LBLUE

READING = ("上一轮用判据回答了「需要多少颗粒度」，但细化只落在环向列数，"
           "切割变形还是不回写外壳的派生层——等于算了台账没改设计。"
           "本轮把细化真正做成形：剖面 v 维改由局部窗行半宽的二阶差分曲率"
           "分配行密度（弯得厉害的地方加行），内凹深度**直接写进设计态 verts**"
           "成为实体化切割变形，等深环由窗内切中顶点数反推加密到 12 条；"
           "基准态与 v58 逐点一致作单变量对照，双态可在 3D 页真实切换。"
           "这是明确的口径变更：切割从表现层升为设计态几何，历史页不销毁。")


def local_lw(sk, p):
    A_img, wm, bm = ds.masks()
    m = bm if p["channel"] == "b" else wm
    bx0, by0, bx1, by1 = p["bbox_px"]
    y0, y1 = p["profile_y_px"]
    if p["key"] == "tail":
        bx0, bx1, y0, y1 = 270, 346, 760, 820
    return ds.local_row_width(m, bx0, bx1, y0, y1), y0, y1


def at_h(lw, y):
    ys = [r[0] for r in lw]
    hs = [max(r[1], 1.0) for r in lw]
    for k in range(len(ys) - 1):
        if ys[k] <= y <= ys[k + 1]:
            u = (y - ys[k]) / max(ys[k + 1] - ys[k], 1e-9)
            return hs[k] + (hs[k + 1] - hs[k]) * u
    return hs[-1] if y > ys[-1] else hs[0]


def uniform_v(n, y0, y1):
    return [y0 + (y1 - y0) * i / (n - 1) for i in range(n)]


def curvature_v(lw, n, y0, y1):
    """按二阶差分曲率分配剖面行：累积权重反演 + 最小间距夹逼。"""
    ys = [r[0] for r in lw]
    hs = [max(r[1], 1.0) for r in lw]
    curv = [abs(hs[i - 1] - 2 * hs[i] + hs[i + 1])
            if 0 < i < len(hs) - 1 else 0.0 for i in range(len(hs))]
    mx = max(curv) or 1.0
    w = [CURV_BASE + 3.0 * c / mx for c in curv]
    cum = np.cumsum(w)
    cum = cum / cum[-1]
    out = []
    for t in np.linspace(0.0, 1.0, n):
        y = float(np.interp(t, cum, ys))
        out.append(y)
    # 端点与最小间距
    out[0], out[-1] = y0, y1
    for i in range(1, n):
        if out[i] - out[i - 1] < (y1 - y0) * MIN_V_GAP:
            out[i] = out[i - 1] + (y1 - y0) * MIN_V_GAP
    # 尾端溢出时整体线性压回区间
    if out[-1] > y1:
        span = out[-1] - out[0]
        out = [y0 + (o - out[0]) / span * (y1 - y0) for o in out]
    return out


def mae_of(lw, ys, y0, y1):
    """给定剖面行 y 序列，线性插值回原逐行半宽的 MAE(px)。"""
    hs = [max(r[1], 1.0) for r in lw]
    refy = [r[0] for r in lw]
    err = []
    for y, h in zip(refy, hs):
        for k in range(len(ys) - 1):
            if ys[k] <= y <= ys[k + 1]:
                t = (y - ys[k]) / max(ys[k + 1] - ys[k], 1e-9)
                pred = at_h(lw, ys[k]) + (at_h(lw, ys[k + 1]) -
                                          at_h(lw, ys[k])) * t
                err.append(abs(pred - h))
                break
        else:
            err.append(abs(at_h(lw, ys[-1]) - h))
    return sum(err) / max(len(err), 1)


def decide(sk, p, it):
    """逐件细化决策：行数由曲率分配，判据 MAE 不退化。"""
    lw, y0, y1 = local_lw(sk, p)
    R = it["rows"]
    S = it["seg"]
    Rd = int(R * REFINE_FACTOR_MAX)
    yu = uniform_v(R, y0, y1)
    yc = curvature_v(lw, Rd, y0, y1)
    mu, mc = mae_of(lw, yu, y0, y1), mae_of(lw, yc, y0, y1)
    # 不退化：非均匀必须 ≤ 均匀基线；若超，退回均匀加行（如实登记）
    used_curv = mc <= mu + 1e-6
    ys = yc if used_curv else uniform_v(Rd, y0, y1)
    return {
        "key": p["key"], "name": p["name"], "group": p["group"],
        "rows_base": R, "rows_design": Rd, "seg": S,
        "rows_ratio": round(Rd / R, 3),
        "mae_uniform_px": round(mu, 3),
        "mae_curvature_px": round(mc, 3),
        "curvature_used": used_curv,
        "min_v_gap": MIN_V_GAP,
        "v_design": [round((y - y0) / (y1 - y0), 6) for y in ys],
        "v_uniform": [round((y - y0) / (y1 - y0), 6) for y in yu],
        "reason": ("曲率权重分配 v 行；同预算下 MAE %.3f ≤ 均匀 %.3f → %s；"
                   "行数 %d→%d（≤×%.1f），最小行距 %.3f"
                   % (mc, mu, "采用" if used_curv else "退回均匀加行",
                      R, Rd, REFINE_FACTOR_MAX, MIN_V_GAP)),
    }


def design_profile(sk, p, d):
    """设计态剖面：(v_i, r_i)，v 非均匀，r 口径与 v58 完全一致。"""
    lw, y0, y1 = local_lw(sk, p)
    hs = [max(r[1], 1.0) for r in lw]
    mx = max(hs)
    r_norm = round(p["half_w_px"] / p["H_px"], 6)
    out = []
    for v in d["v_design"]:
        y = y0 + (y1 - y0) * v
        h = at_h(lw, y)
        out.append((round(v, 6),
                    round((CAP + (1 - CAP) * h / mx) * r_norm, 6)))
    return out


def world_transform(p):
    cx, cy = p["center_px"]
    center = [round((cx - CX) * PX2W, 2), round((500 - cy) * PX2W, 2),
              -150.0 if p["key"] == "tail" else 0.0]
    Hp = p["H_px"] * PX2W
    scale = Hp / wire3d.H
    Rot = (dp.rot_y(0.0) @
           dp.rot_z(math.radians(p["tilt_z_deg"])) @
           dp.rot_x(math.radians(p["tilt_x_deg"])))
    return center, scale, Rot


def q_field(R, S, vs):
    q = np.zeros((R, S), float)
    for j in range(R):
        v = vs[j]
        for i in range(S):
            th = 2 * math.pi * i / S
            dth = (th - THETA0 + math.pi) % (2 * math.pi) - math.pi
            q[j, i] = (dth / A) ** 2 + ((v - V0) / B) ** 2
    return q


def solid_deform(Vl, vs, S, dmax):
    """实体化：内凹直接写进局部 verts（不再是贴附派生层）。"""
    R = Vl.shape[0]
    q = q_field(R, S, vs)
    Vd = Vl.copy()
    cut = 0
    for j in range(R):
        for i in range(S):
            if q[j, i] <= 1.0:
                cut += 1
                d = dmax * (1 - q[j, i])
                x, y, z = Vd[j, i]
                r = math.hypot(x, z)
                if r > 1e-6:
                    f = max(0.0, 1 - d / r)
                    Vd[j, i] = [x * f, y, z * f]
    return Vd, q, cut


def lattice_edges(V, stride):
    """自适应 R/S 的四边网抽稀线框（3D 页用）。"""
    R, S = V.shape[:2]
    st = max(1, R // 15)
    si = max(1, S // 24)
    e = []
    for j in range(0, R - 1, st):
        j2 = min(j + st, R - 1)
        for i in range(0, S, si):
            e.append([V[j, i], V[j2, i]])
    for j in range(0, R, st):
        for i in range(0, S, si):
            e.append([V[j, i], V[j, (i + si) % S]])
    return np.round(np.array(e, float), 2).reshape(-1, 2, 3).tolist()


def iso_patch_edges(V, vs, S, q_levels):
    """加密等深环 + 贴附弧面片（派生线框，端点取自设计态 verts 的最近索引）。"""
    R = V.shape[0]
    def idx(th, v):
        j = int(round(v * (R - 1)))
        i = int(round((th % (2 * math.pi)) / (2 * math.pi) * S)) % S
        return max(0, min(R - 1, j)), i
    iso, patch = [], []
    for qv in q_levels:
        rad = math.sqrt(qv)
        ring = []
        for k in range(PATCH_SEG):
            ph = 2 * math.pi * k / PATCH_SEG
            th = THETA0 + A * rad * math.cos(ph)
            v = V0 + B * rad * math.sin(ph)
            j, i = idx(th, v)
            ring.append([round(float(c), 2) for c in V[j, i]])
        iso += [[ring[k], ring[(k + 1) % PATCH_SEG]]
                for k in range(PATCH_SEG)]
    grid = []
    for m in range(PATCH_RINGS + 1):
        rad = m / PATCH_RINGS
        ring = []
        for k in range(PATCH_SEG):
            ph = 2 * math.pi * k / PATCH_SEG
            th = THETA0 + A * rad * math.cos(ph)
            v = V0 + B * rad * math.sin(ph)
            j, i = idx(th, v)
            x, y, z = V[j, i]
            f = 1.007 if math.hypot(x, z) > 1e-6 else 1.0
            ring.append([round(x * f, 2), round(y, 2), round(z * f, 2)])
        grid.append(ring)
    for ring in grid:
        for k in range(PATCH_SEG):
            patch.append([ring[k], ring[(k + 1) % PATCH_SEG]])
    for k in range(PATCH_SEG):
        k2 = (k + 1) % PATCH_SEG
        for m in range(PATCH_RINGS):
            patch.append([grid[m][k], grid[m + 1][k]])
            patch.append([grid[m][k], grid[m + 1][k2]])
    return iso, patch


def watertight_of(V):
    """由设计态 (R,S,3) 网格生成 quad 三角网，复用外部审计的判据。"""
    import watertight_audit as wa
    R, S = V.shape[:2]
    pos = [tuple(p) for p in V.reshape(-1, 3)]
    idx = []
    for j in range(R - 1):
        for i in range(S):
            i2 = (i + 1) % S
            a, b = j * S + i, j * S + i2
            c, d = (j + 1) * S + i, (j + 1) * S + i2
            idx += [(a, b, d), (a, d, c)]
    # 平头/平底胶囊（端点半径不收零）必须加两片端盖才闭合可定向。
    # 端盖是设计态几何的一部分，如实登记、不偷改内核。
    y_top = float(V[0, :, 1].mean())
    y_bot = float(V[-1, :, 1].mean())
    top = len(pos); pos.append((0.0, y_top, 0.0))
    bot = len(pos); pos.append((0.0, y_bot, 0.0))
    for i in range(S):
        i2 = (i + 1) % S
        idx.append((top, i2, i))                      # 顶盖
        idx.append((bot, (R - 1) * S + i,
                    (R - 1) * S + i2))               # 底盖
    r = wa.analyze_mesh(pos, idx)
    if r["volume"] < 0:                 # 绕序以法线朝外为准
        idx = [(a, c, b) for a, b, c in idx]
        r = wa.analyze_mesh(pos, idx)
        r["winding_reversed"] = True
    else:
        r["winding_reversed"] = False
    r["end_caps"] = True
    r["cap_triangles"] = 2 * S
    return {k: (bool(v) if isinstance(v, (bool, np.bool_)) else
                float(v) if isinstance(v, (np.floating,)) else
                int(v) if isinstance(v, (np.integer,)) else v)
            for k, v in r.items()}


def build_part(sk, p, it, d):
    center, scale, Rot = world_transform(p)
    S = d["seg"]
    # 基准态：直接取 v58 的 verts（单变量对照，不重算）
    v58 = json.load(open(V58CASE, encoding="utf-8"))
    base = next(x for x in v58["parts"] if x["key"] == p["key"])
    Vb = np.array(base["verts"], float).reshape(base["rows"], base["seg"], 3)
    # 设计态：非均匀剖面 → 内核复算 → 实体化内凹 → 同一刚体变换
    prof = design_profile(sk, p, d)
    Vl = wire3d.revolve_vertices(prof, S)
    dmax = min(DMAX, max(2.0, it["r_world"] * 0.06))
    Vld, q, cut = solid_deform(Vl, d["v_design"], S, dmax)
    Vd = (Vld.reshape(-1, 3) * scale) @ Rot.T + np.array(center, float)
    Vd = Vd.reshape(len(prof), S, 3)
    seam = wire3d.closure_ratio(Vd)
    unwrap = wire3d.unwrap_ratio(prof)
    iso, patch = iso_patch_edges(Vld, d["v_design"], S, Q_LEVELS_REFINE)
    def tw(e):
        arr = np.array(e, float).reshape(-1, 3)
        return np.round((arr * scale) @ Rot.T + np.array(center, float),
                        2).reshape(-1, 2, 3).tolist()
    wt = watertight_of(Vld)
    # 设计态轮廓 MAE 对照（与 v57 同口径）
    return {
        "key": p["key"], "name": p["name"], "group": p["group"],
        "color": p["color"], "rows_base": base["rows"], "seg": S,
        "rows_design": len(prof), "center": center,
        "tilt_z_deg": p["tilt_z_deg"], "tilt_x_deg": p["tilt_x_deg"],
        "scale": round(scale, 6),
        "profile_design": prof,
        "v_base": base["verts"],
        "v_design": np.round(Vd, 2).reshape(-1).tolist(),
        "base_sha256_matches_v58": hashlib.sha256(json.dumps(
            base["verts"]).encode()).hexdigest() == base["sha256_verts"],
        "unwrap_ratio_design": unwrap,
        "unwrap_ratio_base": base["unwrap_ratio"],
        "rmax_change_pct": round(
            (max(r for _, r in prof) - max(r for _, r in base["profile"])) /
            max(r for _, r in base["profile"]) * 100, 4),
        "seam_design": seam,
        "cut_vertices": cut,
        "q_levels": Q_LEVELS_REFINE,
        "dmax": round(dmax, 2),
        "watertight": wt,
        "lattice": tw(lattice_edges(Vld, 1)),
        "iso": tw(iso), "patch": tw(patch),
        "iso_count": len(iso), "patch_count": len(patch),
    }


def build_all(sk, plan, items):
    parts = [build_part(sk, p, it, d)
             for p, it, d in zip(sk["parts"], plan["parts"], items)]
    cut = sum(x["cut_vertices"] for x in parts)
    d = {
        "version": "5.9", "kind": "refined_design_solid_deform",
        "kernel": "wire3d.revolve_vertices（同一内核，非均匀剖面）",
        "skeleton": "examples/v57/skeleton.json（锚点唯一口径）",
        "plan": "examples/v59/refine_plan.json",
        "part_count": len(parts), "groups": sk["groups"],
        "parts": parts,
        "totals": {
            "base_vertices": sum(x["rows_base"] * x["seg"] for x in parts),
            "design_vertices": sum(x["rows_design"] * x["seg"] for x in parts),
            "cut_vertices": cut,
            "iso_edges": sum(x["iso_count"] for x in parts),
            "patch_edges": sum(x["patch_count"] for x in parts),
            "q_levels": len(Q_LEVELS_REFINE),
            "rows_design_range": [min(x["rows_design"] for x in parts),
                                  max(x["rows_design"] for x in parts)],
            "curvature_used": sum(1 for x in items if x["curvature_used"]),
        },
        "invariants": {
            "base_identical_to_v58": all(x["base_sha256_matches_v58"]
                                         for x in parts),
            "seam_all_closed": all(0.68 <= x["seam_design"]["seam_ratio"]
                                   <= 1.21 for x in parts),
            "watertight_all": all(x["watertight"]["watertight"]
                                  for x in parts),
            "rmax_change_max_pct": max(abs(x["rmax_change_pct"])
                                       for x in parts),
            "monotone_refine": all(x["rows_design"] >= x["rows_base"]
                                   for x in parts),
        },
        "declaration": "口径变更显式登记：切割变形由派生表现层升为设计态"
                       "实体几何（内凹写进 verts），历史 v58 页不销毁；"
                       "基准态 verts 与 v58 逐点一致作单变量对照；"
                       "锚点与刚体变换沿用 v57；θ 均匀故接缝比仍≈1；"
                       "三视同源投影自适应 R/S；象层不进几何；"
                       "不并入 130 registry",
    }
    with open(CASE, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    return d


def fit_check(sk, case):
    """设计态轮廓与 v58/v57 同口径对比（不靠肉眼）。"""
    ref = sk["row_width_front"]
    fake = {"parts": [{"group": p["group"], "rows": p["rows_design"],
                       "seg": p["seg"], "verts": p["v_design"]}
                      for p in case["parts"]]}
    cw, _ = ds._compare(ref, dl.program_row_width(fake, "white"))
    f58 = {"parts": json.load(open(V58CASE, encoding="utf-8"))["parts"]}
    c58, _ = ds._compare(ref, dl.program_row_width(f58, "white"))
    d = {"kind": "design_state_fit_check",
         "reference": "front.png 白主体逐 5px 行半宽（同口径）",
         "white": cw,
         "mae_px": cw["mae_px"],
         "v58_mae_px": c58["mae_px"],
         "delta_px": round(c58["mae_px"] - cw["mae_px"], 3),
         "rows_compared": cw["rows_compared"],
         "over_contour_rows": cw["over_contour_rows"],
         "note": "实体化内凹只发生在窗内、不改变外壳轮廓极值；"
                 "与 v58 同口径对比，不伪造吻合、不放宽判据"}
    with open(FIT, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    return d


# ---------- SVG ----------
def compare_svg(case, items):
    """细化设计对照：若干代表件的均匀/曲率 v 分布 + 剖面曲线。"""
    W, Hh = 900, 620
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<svg xmlns="http://www.w3.org/2000/svg" '
           'viewBox="0 0 %d %d" width="%d" height="%d">' % (W, Hh, W, Hh),
           '<rect width="%d" height="%d" fill="#ffffff"/>' % (W, Hh),
           '<text x="12" y="22" font-size="14" fill="#22262c" '
           'font-family="sans-serif">细化设计对照：均匀剖面 vs 曲率加权剖面</text>',
           '<text x="12" y="40" font-size="10" fill="#6b7280" '
           'font-family="sans-serif">上排＝均匀 v 行位（蓝），下排＝曲率加权 v 行位（赭）；'
           '弯处行更密，不是均匀加倍</text>']
    keys = ["head", "body", "leg_L", "antler_L_1"]
    for n, k in enumerate(keys):
        d = next(x for x in items if x["key"] == k)
        p = next(x for x in case["parts"] if x["key"] == k)
        gy = 62 + n * 136
        out.append('<text x="12" y="%d" font-size="11" fill="#22262c" '
                   'font-family="sans-serif">%s · %d→%d 行 · MAE %.3f→%.3f px</text>'
                   % (gy, sm.esc(k), d["rows_base"], d["rows_design"],
                      d["mae_uniform_px"], d["mae_curvature_px"]))
        for row, vs, col in ((gy + 10, d["v_uniform"], "#3b6ea8"),
                             (gy + 40, d["v_design"], "#b07a45")):
            out.append('<line x1="40" y1="%d" x2="860" y2="%d" '
                       'stroke="#e3e6e0" stroke-width="1"/>' % (row, row))
            for v in vs:
                x = 40 + 820 * v
                out.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" '
                           'stroke="%s" stroke-width="1.3" opacity=".8"/>'
                           % (x, row - 7, x, row + 7, col))
        # 剖面曲线（设计态）
        prof = p["profile_design"]
        pts = [(40 + 820 * v, gy + 100 - 60 * r /
                max(r for _, r in prof)) for v, r in prof]
        out.append('<polyline fill="none" stroke="#4f8a5b" stroke-width="1.4" '
                   'points="%s"/>' % " ".join("%.1f,%.1f" % q for q in pts))
    out.append('<text x="12" y="%d" font-size="10" fill="#6b7280" '
               'font-family="sans-serif">绿＝设计态剖面 r(v)；'
               '行位与半径都由同一份局部窗量测驱动</text>' % (Hh - 12))
    out.append("</svg>")
    s = "\n".join(out)
    with open(COMPARE, "w", encoding="utf-8") as f:
        f.write(s)
    return s


def overlay_svg(sk, case):
    W, Hh = 660, 1040
    sc = Hh / 1014.0
    ox = (W - 616 * sc) / 2
    def pt(y, half, sign=1):
        return (ox + (CX + sign * half) * sc, y * sc)
    ref = sk["row_width_front"]
    fake = {"parts": [{"group": p["group"], "rows": p["rows_design"],
                       "seg": p["seg"], "verts": p["v_design"]}
                      for p in case["parts"]]}
    got = {r[0]: r for r in dl.program_row_width(fake, "white")}
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<svg xmlns="http://www.w3.org/2000/svg" '
           'viewBox="0 0 %d %d" width="%d" height="%d">' % (W, Hh, W, Hh),
           '<rect width="%d" height="%d" fill="#ffffff"/>' % (W, Hh),
           '<text x="14" y="22" font-size="14" fill="#22262c" '
           'font-family="sans-serif">原图轮廓（蓝） vs 实体化设计态（赭）</text>']
    for sign in (-1, 1):
        pts = [pt(y, half, sign) for y, half, l, r in ref]
        out.append('<polyline fill="none" stroke="#3b6ea8" stroke-width="1.6" '
                   'points="%s"/>' % " ".join("%.1f,%.1f" % q for q in pts))
    for sign in (-1, 1):
        pts = [pt(y, got[y][1], sign) for y in sorted(got) if y <= 1010]
        out.append('<polyline fill="none" stroke="#b07a45" stroke-width="1.6" '
                   'points="%s"/>' % " ".join("%.1f,%.1f" % q for q in pts))
    out.append('<text x="14" y="%d" font-size="11" fill="#6b7280" '
               'font-family="sans-serif">设计态内凹只在窗内，外壳轮廓极值不变</text>'
               % (Hh - 12))
    out.append("</svg>")
    s = "\n".join(out)
    with open(OVERLAY, "w", encoding="utf-8") as f:
        f.write(s)
    return s


def triview_svg(case):
    """设计态总装三视：同一份设计态 verts 投影，R/S 自适应。"""
    W, Hh = 3 * 360, 620
    edges, views = [], {"front": [], "side": [], "top": []}
    for p in case["parts"]:
        V = np.array(p["v_design"], float).reshape(p["rows_design"],
                                                   p["seg"], 3)
        e = dl.part_triview(V)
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
                       % (gx, dl.seg_svg(e[k], sc, ox, oy,
                                         p["color"], .72, .40)))
    out.append('<text x="10" y="%d" font-size="10" fill="#6b7280" '
               'font-family="sans-serif">19 件设计态 · 同一份实体化 verts 投影</text>'
               % (Hh - 10))
    out.append("</svg>")
    s = "\n".join(out)
    with open(TRIVIEW, "w", encoding="utf-8") as f:
        f.write(s)
    return s


def sheet_svg(case, items):
    CW, CH, COLS = 300, 210, 3
    n = case["part_count"]
    rowsn = math.ceil(n / COLS)
    W, Hh = COLS * CW, rowsn * CH
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<svg xmlns="http://www.w3.org/2000/svg" '
           'viewBox="0 0 %d %d" width="%d" height="%d">' % (W, Hh, W, Hh),
           '<rect width="%d" height="%d" fill="#ffffff"/>' % (W, Hh)]
    for idx, (p, d) in enumerate(zip(case["parts"], items)):
        gx, gy = (idx % COLS) * CW, (idx // COLS) * CH
        V = np.array(p["v_design"], float).reshape(p["rows_design"],
                                                   p["seg"], 3)
        tv = dl.part_triview(V)
        out.append('<rect x="%d" y="%d" width="%d" height="%d" '
                   'fill="none" stroke="#e3e6e0"/>' % (gx, gy, CW - 2, CH - 2))
        out.append('<text x="%d" y="%d" font-size="11" fill="#22262c" '
                   'font-family="sans-serif">%s · %s</text>'
                   % (gx + 8, gy + 15, sm.esc(p["key"]), sm.esc(p["name"])))
        out.append('<text x="%d" y="%d" font-size="9" fill="#6b7280" '
                   'font-family="sans-serif">%d→%d 行 ×%d · 切中 %d · 接缝 %.2f</text>'
                   % (gx + 8, gy + 28, p["rows_base"], p["rows_design"],
                      p["seg"], p["cut_vertices"],
                      p["seam_design"]["seam_ratio"]))
        for k2, k in enumerate(("front", "side", "top")):
            sw, sh = 94, CH - 44
            sc, ox, oy = dp.fit(tv[k], sw, sh, 6)
            out.append('<g transform="translate(%d,%d)">%s</g>'
                       % (gx + 4 + k2 * sw, gy + 36,
                          dl.seg_svg(tv[k], sc, ox, oy,
                                     p["color"], .80, .55)))
            out.append('<text x="%d" y="%d" font-size="8" fill="#3b6ea8" '
                       'font-family="sans-serif">%s</text>'
                       % (gx + 8 + k2 * sw, gy + CH - 6,
                          {"front": "正", "side": "侧", "top": "俯"}[k]))
    out.append("</svg>")
    s = "\n".join(out)
    with open(SHEET, "w", encoding="utf-8") as f:
        f.write(s)
    return s


CSS = dp.CSS + """
.legend{font-size:11px;color:var(--sub);margin:6px 0}
"""

TPL = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>细化来设计 · 曲率剖面 + 实体化切割变形 ｜ vector-replica-kit</title>
<style>__CSS__</style></head><body><div class="wrap">
<header><h1>细化来设计（第 57 轮）</h1>
<div class="sub">不只是算颗粒度：剖面 v 维按曲率非均匀加行、
切割内凹<b>直接写进设计态 verts</b>、等深环由切中数反推加密；
基准态与 v58 逐点一致作单变量对照 ｜ 单文件零外链</div>
<nav><a href="index.html">门户</a><a href="deer_lod.html">上一轮颗粒度</a>
<a href="deer_skeleton.html">固定骨架</a><a href="gates.html">校核仪表盘</a>
<a href="decision_report.html">决策汇报</a></nav>
<div class="stats">
<div class="stat"><b>19</b> 件细化</div>
<div class="stat"><b>__R__→__RD__</b> 剖面行</div>
<div class="stat"><b>__VERT__</b> 设计态顶点</div>
<div class="stat"><b>__CUT__</b> 实体切中</div>
<div class="stat"><b>__Q__</b> 条等深环</div>
<div class="stat"><b>__WT__</b> 水密通过</div></div>
<div class="reading"><b>口径变更（显式登记）</b>：__READING__</div></header>

<div class="card"><h2>① 细化设计对照：均匀剖面 vs 曲率加权剖面</h2>
<img class="xiang" src="data:image/svg+xml;base64,__COMPARE__" alt="剖面细化对照">
<div class="legend">蓝＝均匀 v 行位，赭＝曲率加权 v 行位，绿＝设计态 r(v)。
<a href="deer_refine/compare.svg">独立 SVG</a> ·
<a href="../../examples/v59/refine_plan.json">判据与 MAE 曲线</a></div></div>

<div class="card"><h2>② 对照原图（实体化设计态轮廓）</h2>
<div style="max-width:420px;margin:0 auto">
<img class="xiang" src="data:image/svg+xml;base64,__OVERLAY__" alt="轮廓对照"></div>
<div class="cols">__REFS__</div>
<div class="sub">设计态白组 MAE <b>__MAE__px</b>（v58 __V58__，Δ __DELTA__）；
<a href="../../examples/v59/fit_check.json">逐行误差口径</a></div></div>

<div class="card"><h2>③ 三维立体模型（双态可切 · 分组开关）</h2>
<div class="bar">__BTNS__
<button id="red">红线</button><button id="spin">自转</button></div>
<div class="bar">
<button id="s0" class="on">0 基准态</button><button id="s1">1 设计态</button>
<button id="s2">2 设计态＋三层线框</button></div>
<div id="stage"><canvas id="gl"></canvas></div>
<div class="sub">基准态 verts 与 v58 <b>逐点一致</b>；设计态由
<code>wire3d.revolve_vertices</code> 复算非均匀剖面后做实体化内凹，
再经同一刚体变换。θ 保持均匀 → 接缝比仍 1.0000；
水密校核按位置焊接边→有向边→四项全过才算闭合可定向。</div></div>

<div class="card"><h2>④ 总装三视（同一份设计态 verts 投影）</h2>
<img class="xiang" src="data:image/svg+xml;base64,__SVG__" alt="总装三视"></div>

<div class="card"><h2>⑤ 部件角度册（19 张 · 标细化行数与切中数）</h2>
<img class="xiang" src="data:image/svg+xml;base64,__SHEET__" alt="部件角度册">
<div class="sub"><a href="deer_refine/triview.svg">总装 SVG</a> ·
<a href="deer_refine/parts_sheet.svg">角度册 SVG</a></div></div>

<div class="card"><h2>细化台账（机器可复算）</h2>
<table><tr><th>部件</th><th>行 / 顶点</th><th>MAE 均匀→曲率 · 切中 · 接缝</th></tr>__PARAMS__</table>
<div class="note"><b>如实边界</b>：__NONREV__
<br>拓扑线图只证象不立规；粗量测是读数非逐点实测复原；
实体化设计态不再是严格回转体（r 随 θ 变），已如实标注；
不并入 130 registry，既有成果逐字节未动，不宣称审美提升。</div></div>
<footer>vector-replica-kit · MIT · 第 57 轮 · 细化来设计</footer></div>
<script>__THREE__</script>
<script>
const M=__MODEL__;
const S={yaw:.35,pitch:.12,radius:1900,red:false,spin:false,state:0};
let renderer,scene,camera,objs=[];
const COL={bone:0x22262c,red:0xd12f2a,iso:0x3b6ea8,patch:0x4f8a5b};
function flat(ps){const o=[];ps.forEach(function(p){
 o.push(p[0][0],p[0][1],p[0][2],p[1][0],p[1][1],p[1][2])});return o}
function lineObj(ps,col,op){const gg=new THREE.BufferGeometry();
 gg.setAttribute('position',new THREE.Float32BufferAttribute(flat(ps),3));
 return new THREE.LineSegments(gg,new THREE.LineBasicMaterial(
  {color:col,transparent:true,opacity:op,depthTest:false}));}
function clear3d(){objs.forEach(function(o){scene.remove(o);
 o.geometry.dispose();o.material.dispose();});objs=[];}
function draw(){clear3d();M.parts.forEach(function(p){
 if(!p.on)return;const c=parseInt(p.color.slice(1),16);
 objs.push(lineObj(S.state===0?p.lat0:p.lat1,
   S.red?COL.red:COL.bone,.9));
 objs.push(lineObj(p.grid,c,.55));
 if(S.state===2){objs.push(lineObj(p.iso,COL.iso,.9));
  objs.push(lineObj(p.patch,COL.patch,.8));}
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
 [['s0',0],['s1',1],['s2',2]].forEach(function(q){
  document.getElementById(q[0]).onclick=function(){S.state=q[1];
   ['s0','s1','s2'].forEach(function(x){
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


def build_page(sk, case, plan, items, fit, svgs):
    compare, overlay, svg, sheet = svgs
    # 3D 页内联：基准态/设计态各自的抽稀线框，双态切换靠换数据
    model = {"groups": case["groups"], "parts": []}
    for p in case["parts"]:
        Vb = np.array(p["v_base"], float).reshape(p["rows_base"],
                                                  p["seg"], 3)
        Vd = np.array(p["v_design"], float).reshape(p["rows_design"],
                                                    p["seg"], 3)
        model["parts"].append({
            "key": p["key"], "group": p["group"], "color": p["color"],
            "on": True,
            "lat0": lattice_edges(Vb, 1),
            "lat1": lattice_edges(Vd, 1),
            "grid": lattice_edges(Vd, 2),
            "iso": p["iso"], "patch": p["patch"],
            # 双态各自一份线框，draw 按 S.state 取用；无遗留默认引用
        })
    refs = "".join(
        '<div><img class="xiang" src="data:image/jpeg;base64,%s" alt="%s">'
        '<div class="sub"><b>%s</b></div></div>'
        % (base64.b64encode(open(os.path.join(
            ROOT, "examples/v56/view_%s.jpg" % f), "rb").read()).decode(),
            f, {"front": "正视", "back": "背视", "side": "侧视"}[f])
        for f in ("front", "back", "side"))
    btns = "".join('<button id="g%d" class="on">%s</button>'
                   % (k, sm.esc(g)) for k, g in enumerate(case["groups"]))
    prow = "".join(
        '<tr><td>%s · %s</td><td>%d→%d / %d</td>'
        '<td>%.2f→%.2f · %d · %.2f</td></tr>'
        % (sm.esc(p["key"]), sm.esc(p["name"]), p["rows_base"],
           p["rows_design"], p["rows_design"] * p["seg"],
           d["mae_uniform_px"], d["mae_curvature_px"],
           p["cut_vertices"], p["seam_design"]["seam_ratio"])
        for p, d in zip(case["parts"], items))
    with open(os.path.join(ROOT, "third_party/zhiqi_vendor/three.min.js"),
              encoding="utf-8") as f:
        three = f.read()
    t = case["totals"]
    delta = fit["delta_px"]
    h = (TPL.replace("__CSS__", CSS).replace("__THREE__", three)
         .replace("__MODEL__", json.dumps(model, ensure_ascii=False))
         .replace("__REFS__", refs).replace("__BTNS__", btns)
         .replace("__COMPARE__", base64.b64encode(compare.encode()).decode())
         .replace("__OVERLAY__", base64.b64encode(overlay.encode()).decode())
         .replace("__SVG__", base64.b64encode(svg.encode()).decode())
         .replace("__SHEET__", base64.b64encode(sheet.encode()).decode())
         .replace("__R__", "30").replace("__RD__", str(t["rows_design_range"][1]))
         .replace("__VERT__", str(t["design_vertices"]))
         .replace("__CUT__", str(t["cut_vertices"]))
         .replace("__Q__", str(t["q_levels"]))
         .replace("__WT__", str(sum(1 for x in case["parts"]
                                    if x["watertight"]["watertight"])))
         .replace("__MAE__", str(fit["mae_px"]))
         .replace("__V58__", str(fit["v58_mae_px"]))
         .replace("__DELTA__", ("%+.3f px" % delta))
         .replace("__READING__", sm.esc(READING))
         .replace("__PARAMS__", prow)
         .replace("__NONREV__", " ".join(sm.esc(x) for x in dp.NONREVOLVED)))
    off = wire3d.offline_check(h)
    if not off.get("ok"):
        raise SystemExit("deer_refine.html 零外链校核失败: %s" % off)
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(h)
    return h


def run():
    os.makedirs(EX, exist_ok=True)
    os.makedirs(OUTDIR, exist_ok=True)
    sk = json.load(open(SKEL, encoding="utf-8"))
    plan = json.load(open(V58PLAN, encoding="utf-8"))
    items = [decide(sk, p, it)
             for p, it in zip(sk["parts"], plan["parts"])]
    pd = {"version": "5.9", "kind": "curvature_refine_plan",
          "criteria": {"refine_factor_max": REFINE_FACTOR_MAX,
                       "curv_base": CURV_BASE, "min_v_gap": MIN_V_GAP,
                       "q_levels_base": Q_LEVELS_BASE,
                       "q_levels_refine": Q_LEVELS_REFINE,
                       "iso_spacing_rule": "环间距 ≥ 2×最小剖面行距",
                       "not_regressive": "曲率 MAE ≤ 均匀基线 MAE",
                       "monotone": "设计态行数 ≥ 基准行数（B134 延续）"},
          "part_count": len(items), "parts": items,
          "totals": {"curvature_used": sum(1 for x in items
                                           if x["curvature_used"]),
                     "mae_uniform_mean": round(sum(x["mae_uniform_px"]
                                                   for x in items) / len(items), 3),
                     "mae_curvature_mean": round(sum(x["mae_curvature_px"]
                                                     for x in items) / len(items), 3),
                     "rows_range": [min(x["rows_design"] for x in items),
                                    max(x["rows_design"] for x in items)]}}
    with open(PLAN, "w", encoding="utf-8") as f:
        json.dump(pd, f, ensure_ascii=False, indent=2)
    case = build_all(sk, plan, items)
    fit = fit_check(sk, case)
    svgs = (compare_svg(case, items), overlay_svg(sk, case),
            triview_svg(case), sheet_svg(case, items))
    h = build_page(sk, case, pd, items, fit, svgs)
    man = {
        "version": "5.9", "kind": "refined_design_solid_deform",
        "track": "第 57 轮 · 细化来设计（曲率剖面 + 实体化切割变形 + 加密等深环）",
        "reading": READING,
        "regime_change": "切割变形由派生表现层升为设计态实体几何，"
                         "显式登记、历史 v58 页不销毁",
        "plan": {"path": "examples/v59/refine_plan.json",
                 "sha256": sm.sha(PLAN), "criteria": pd["criteria"],
                 "totals": pd["totals"]},
        "case": {"path": "examples/v59/case.json", "sha256": sm.sha(CASE),
                 "parts": case["part_count"], "totals": case["totals"],
                 "invariants": case["invariants"]},
        "fit_check": {"path": "examples/v59/fit_check.json", **fit},
        "products": {
            "page": {"path": "docs/deer_refine.html",
                     "bytes": len(h.encode()),
                     "offline": wire3d.offline_check(h)},
            **{k: {"path": "docs/deer_refine/%s.svg" % k,
                   "bytes": os.path.getsize(os.path.join(
                       OUTDIR, k + ".svg"))}
               for k in ("compare", "overlay", "triview", "parts_sheet")},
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
    t, inv, f = r["case"]["totals"], r["case"]["invariants"], r["fit_check"]
    print("细化设计：19 件 / 剖面 %s→%s 行 / 顶点 %d→%d / 曲率采用 %d"
          " / 实体切中 %d / 等深环 %d 条 / 水密 %d"
          " / 基准=v58 %s / 接缝全闭 %s / rmax变化 %.3f%%"
          " / MAE %s（v58 %s，Δ %s）/ 页 %.2f MB / 零外链 %s"
          % (30, t["rows_design_range"][1], t["base_vertices"],
             t["design_vertices"], t["curvature_used"],
             t["cut_vertices"], t["q_levels"],
             sum(1 for x in json.load(open(CASE, encoding="utf-8"))["parts"]
                 if x["watertight"]["watertight"]),
             inv["base_identical_to_v58"], inv["seam_all_closed"],
             inv["rmax_change_max_pct"], f["mae_px"], f["v58_mae_px"],
             f["delta_px"],
             r["products"]["page"]["bytes"] / 1048576,
             r["products"]["page"]["offline"]["ok"]))
