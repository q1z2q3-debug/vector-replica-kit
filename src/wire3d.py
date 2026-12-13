#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
wire3d.py — 单源 3D 拓扑线框模型（v2.5，阶段 17）

升级来源：`third_party/zhiqi_core/`（制器尚象仓库 MIT 快照，见 SOURCE.md）。
把此前所有「三视图」从 **2D 各自描摹** 升级为 **一个 3D 模型的多向正交投影**：
  - 几何只解一次：剖面 → 回转/棱柱车削 → 顶点与拓扑四边形边
  - 三视图（正/侧/俯）由同一顶点集投影，彻底消除「正视最大径 vs 俯视外圈」不一致
  - 可旋转 3D 与三视、线稿、展开共用同一份 verts，单文件 HTML 零外链
  - 闭合判据沿用仓库口径：首末列差 ÷ 邻列中位差 ≈ 1
  - 展开比沿用仓库口径：2π·rmax/H（梅瓶 1.6462 / 葫芦 1.477 可复算校验）

重要：水洗与六棱的轮廓是**直线母线**（用户第 6 轮明确纠正过「边缘是直线你怎么是弧线」），
故 interp=linear；梅瓶/葫芦/鼓腹壶用仓库 Catmull-Rom。插值方式是案例级显式配置，
不再把「曲线化」当框架默认值（第 7 轮教训）。
"""
from __future__ import annotations

import json
import math
import os
import sys
from collections import defaultdict

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "third_party"))
from zhiqi_core import profile as zp          # noqa: E402
from zhiqi_core import page as zpage          # noqa: E402
from svg_kit import Canvas, rectf             # noqa: E402

H = 1000.0          # 统一图纸器高；半径按 r/H 归一化
DEFAULT_SEG = 48    # 环向列数（48 可被 4/6/8 整除，便于棱线档）


# ---------------- 剖面插值 ----------------
def sample_profile(points, rows: int, interp: str) -> list:
    """points: [(v, r/H)]，v=0 口沿、v=1 圈足（仓库约定）。返回 rows 个 (v, r)。"""
    pts = [(float(a), float(b)) for a, b in points]
    vs = np.linspace(0.0, 1.0, rows)
    if interp == "linear":
        # 严格分段线性：折腰、直壁、直母线不被平滑成弧（B14 之前的硬教训）
        out = []
        for v in vs:
            for (v0, r0), (v1, r1) in zip(pts, pts[1:]):
                if v0 <= v <= v1:
                    t = (v - v0) / max(v1 - v0, 1e-9)
                    out.append((float(v), r0 + (r1 - r0) * t))
                    break
            else:
                out.append((float(v), pts[-1][1]))
        return out
    # Catmull-Rom 过实测控制点（仓库 core/profile.py 原实现，逐运算未改）
    p = zp.Profile(pts, H=H)
    return [(float(v), p.r_norm(v)) for v in vs]


# ---------------- 顶点 / 拓扑边 ----------------
def revolve_vertices(rows: list, seg: int, facets: int = 0,
                     phase: float = 0.0) -> np.ndarray:
    """返回 (rows, seg, 3) 顶点。正 n 棱用仓库 mesh.faceted 的弧长补偿。"""
    V = np.zeros((len(rows), seg, 3), dtype=np.float64)
    sector = 2 * math.pi / facets if facets else 0.0
    half = math.pi / facets if facets else 0.0
    for j, (v, r) in enumerate(rows):
        y = (0.5 - v) * H
        for i in range(seg):
            t = 2 * math.pi * i / seg + phase
            if facets:
                k = math.floor((t + half) / sector)
                ph = t - k * sector
                rr = r * H * math.cos(half) / max(math.cos(ph), 1e-6)
            else:
                rr = r * H
            V[j, i] = (rr * math.sin(t), y, rr * math.cos(t))
    return V


def closure_ratio(V: np.ndarray) -> dict:
    """首末列差 ÷ 邻列中位差（仓库接缝闭合口径的 3D 环版本）。"""
    R, S = V.shape[:2]
    cols = [V[:, i, :] for i in range(S)]
    d_adj = [float(np.linalg.norm(cols[i + 1] - cols[i]).mean())
             for i in range(S - 1)]
    d_seam = float(np.linalg.norm(cols[0] - cols[-1]).mean())
    med = float(np.median(d_adj)) or 1e-9
    return {"first_last_col_diff": round(d_seam, 4),
            "median_neighbor_col_diff": round(med, 4),
            "seam_ratio": round(d_seam / med, 4),
            "closed": 0.68 <= d_seam / med <= 1.21,
            "judge": "首末列差 ÷ 邻列中位差（仓库口径；1 附近即与普通相邻列无异）"}


def unwrap_ratio(rows: list) -> float:
    """展开比 = 2π·rmax/H（仓库：梅瓶 1.6462 / 葫芦 1.477）。"""
    return round(2 * math.pi * max(r for _, r in rows), 4)


def edges_from_vertices(V: np.ndarray, stride: int = 1):
    """四边形拓扑边：经线 (j,i)-(j+1,i)，纬线 (j,i)-(j,i+1 环闭合)。
    返回 (grid, bone)：grid 为全部布线，bone 为主经线/首末纬线的重描骨架。"""
    R, S = V.shape[:2]
    grid, bone = [], []
    for j in range(R - 1):
        for i in range(0, S, stride):
            grid.append((V[j, i], V[j + 1, i]))
            if i % max(S // 12, 1) == 0:
                bone.append((V[j, i], V[j + 1, i]))
    for j in range(R):
        for i in range(S):
            grid.append((V[j, i], V[j, (i + 1) % S]))
            if j in (0, R - 1):
                bone.append((V[j, i], V[j, (i + 1) % S]))
    return grid, bone


# ---------------- 三视正交投影（同一顶点集） ----------------
def project_triview(V: np.ndarray, stride: int = 1) -> dict:
    """正视 (x,-y) / 侧视 (z,-y) / 俯视 (x,z)。全部由同一 3D 顶点集生成。"""
    R, S = V.shape[:2]
    out = {"front": [], "side": [], "top": []}
    for a, b in edges_from_vertices(V, stride)[0] + edges_from_vertices(V, stride)[1]:
        for name, f in (("front", lambda p: (p[0], -p[1])),
                        ("side", lambda p: (p[2], -p[1])),
                        ("top", lambda p: (p[0], p[2]))):
            x1, y1 = f(a)
            x2, y2 = f(b)
            out[name].append((x1, y1, x2, y2))
    return out


def consistency(V: np.ndarray, facets: int = 0) -> dict:
    """几何统一校核：三视由同一顶点集投影，不允许出现「两个最大径」。

    圆器：正视宽 = 侧视宽 = 俯视外接圆直径（实测 0.0 偏差）。
    正 n 棱：外接圆直径与边向投影宽本就差 cos(π/n)，是投影几何事实，
    不是数据不统一；统一性体现在「同一顶点集」，判据改为正视/侧视对称 +
    俯视外接直径覆盖两者，并如实记录差值（不强行修几何、不伪造统一）。
    """
    wf = float(V[:, :, 0].max() - V[:, :, 0].min())
    ws = float(V[:, :, 2].max() - V[:, :, 2].min())
    rr = np.sqrt(V[:, :, 0] ** 2 + V[:, :, 2] ** 2)
    wt = float(2 * rr.max())
    spread = max(wf, ws, wt) - min(wf, ws, wt)
    if facets:
        ok = abs(wf - ws) <= 0.16 * max(wf, ws) and wt >= max(wf, ws) - 1.5
        note = ("正 %d 棱：外接圆直径与边向投影差 cos(π/n)，属投影几何；"
                "三视同源，不强行统一数字" % facets)
    else:
        ok = spread <= 1.5
        note = "圆回转体：三视最大径同源，0 偏差；不再出现正视/俯视两个值"
    return {"front_width": round(wf, 3), "side_width": round(ws, 3),
            "top_diameter": round(wt, 3), "max_disagreement": round(spread, 3),
            "ok": bool(ok), "facets": facets, "note": note}


# ---------------- 案例构建 ----------------
def build_model(cfg: dict) -> dict:
    # 仓库实测剖面预设（35 点梅瓶 / 45 点葫芦）直接由 third_party 读入，
    # 不手抄、不另行拟合，保证展开比 1.6462 / 1.477 可复算。
    preset = cfg.get("profile_preset")
    if preset:
        pts = list(zp.PRESETS[preset])
    else:
        pts = cfg["profile"]
    rows_n = int(cfg.get("rows", 28))
    seg = int(cfg.get("seg", DEFAULT_SEG))
    facets = int(cfg.get("facets", 0))
    interp = cfg.get("interp", "linear")
    rows = sample_profile(pts, rows_n, interp)
    V = revolve_vertices(rows, seg, facets, float(cfg.get("phase", 0.0)))
    grid, bone = edges_from_vertices(V)
    seam = closure_ratio(V)
    unwrap = unwrap_ratio(rows)
    tri = consistency(V, facets)
    m = {
        "key": cfg["key"], "title": cfg["title"], "meta": cfg.get("meta", ""),
        "class": cfg.get("class", "器形轨"), "source_note": cfg.get("source_note", "推断"),
        "profile_points": len(pts), "sample_rows": rows_n, "seg": seg,
        "facets": facets, "interp": interp, "phase": cfg.get("phase", 0.0),
        "H": H, "verts": np.round(V, 3).reshape(-1).tolist(),
        "extras": cfg.get("extras", []),
        "unwrap_ratio": unwrap, "seam": seam, "triview_consistency": tri,
        "edge_count": len(grid), "bone_count": len(bone),
        "badge": "接缝 %.2f" % seam["seam_ratio"],
    }
    return m


def load_registry(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def build_all(registry_path: str) -> list:
    reg = load_registry(registry_path)
    return [build_model(c) for c in reg["cases"]]


# ---------------- 矢量三视图（全路径，0 文字对象） ----------------
def export_triview_svg(models: list, out_base: str, stride: int = 2) -> dict:
    """每器型一行三格；线段全部来自 3D 顶点投影，无独立 2D 描摹。"""
    CW, CH = 620, 560
    W, Hh = CW * 3, CH * len(models)
    c = Canvas(W, Hh)
    c.add(rectf(0, 0, W, Hh, "#ffffff"), "paper")
    counts = defaultdict(int)
    for mi, m in enumerate(models):
        V = np.array(m["verts"], dtype=float).reshape(
            m["sample_rows"], m["seg"], 3)
        tv = project_triview(V, stride)
        for vi, name in enumerate(("front", "side", "top")):
            ox, oy = vi * CW, mi * CH
            segs = tv[name]
            # 中心轴线（点划）
            c.add('<path d="M%.1f %.1f L%.1f %.1f" fill="none" stroke="#c94f3d" '
                  'stroke-width="1" stroke-dasharray="14 8 3 8" opacity=".7"/>'
                  % (ox + CW / 2, oy + 24, ox + CW / 2, oy + CH - 24),
                  "axis_%d_%d" % (mi, vi))
            counts["axis_%d_%d" % (mi, vi)] += 1
            xs = [q for s in segs for q in (s[0], s[2])]
            ys = [q for s in segs for q in (s[1], s[3])]
            if not xs:
                continue
            sc = min((CW - 70) / max(max(xs) - min(xs), 1),
                     (CH - 70) / max(max(ys) - min(ys), 1))
            mx, my = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
            cx, cy = ox + CW / 2, oy + CH / 2
            parts = []
            for x1, y1, x2, y2 in segs:
                parts.append("M%.1f %.1f L%.1f %.1f"
                             % (cx + (x1 - mx) * sc, cy + (y1 - my) * sc,
                                cx + (x2 - mx) * sc, cy + (y2 - my) * sc))
            c.add('<path d="%s" fill="none" stroke="#8b93a1" stroke-width=".65" '
                  'stroke-linecap="round" opacity=".72"/>'
                  % " ".join(parts), "grid_%d_%d" % (mi, vi))
            counts["grid_%d_%d" % (mi, vi)] += 1
            # 外轮廓：首末纬线 + 主经线重描
            _, bone = edges_from_vertices(V, stride)
            bp = []
            for a, b in bone:
                f = (lambda p: (p[0], -p[1])) if vi == 0 else (
                    (lambda p: (p[2], -p[1])) if vi == 1 else
                    (lambda p: (p[0], p[2])))
                x1, y1 = f(a)
                x2, y2 = f(b)
                bp.append("M%.1f %.1f L%.1f %.1f"
                          % (cx + (x1 - mx) * sc, cy + (y1 - my) * sc,
                             cx + (x2 - mx) * sc, cy + (y2 - my) * sc))
            c.add('<path d="%s" fill="none" stroke="#2b3038" stroke-width="1.25" '
                  'stroke-linecap="round"/>'
                  % " ".join(bp), "bone_%d_%d" % (mi, vi))
            counts["bone_%d_%d" % (mi, vi)] += 1
    os.makedirs(os.path.dirname(out_base) or ".", exist_ok=True)
    files = c.export(out_base)
    man = {"method": "single_3d_model_orthographic_triview",
           "note": "全部线段由同一 3D 顶点集投影生成；0 文字对象；非 2D 独立描摹",
           "models": [{"key": m["key"], "title": m["title"],
                       "rows": m["sample_rows"], "seg": m["seg"],
                       "facets": m["facets"], "interp": m["interp"],
                       "unwrap_ratio": m["unwrap_ratio"],
                       "seam_ratio": m["seam"]["seam_ratio"],
                       "consistency": m["triview_consistency"]}
                      for m in models],
           "layers": dict(counts), "path_count": sum(counts.values()),
           "text_objects": 0, "zero_external_refs": True}
    with open(out_base + ".manifest.json", "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    files["manifest"] = out_base + ".manifest.json"
    return {"files": files, "manifest": man}


def write_obj(model: dict, path: str) -> str:
    """四边形网格转三角面 OBJ（仓库 mesh.write_obj 口径），可导入 Blender 旋转。"""
    V = np.array(model["verts"], dtype=float).reshape(
        model["sample_rows"], model["seg"], 3)
    R, S = V.shape[:2]
    lines = ["# topology wireframe 3D · %s" % model["key"], "o %s" % model["key"]]
    for p in V.reshape(-1, 3):
        lines.append("v %.3f %.3f %.3f" % tuple(p))
    for j in range(R - 1):
        for i in range(S):
            a = j * S + i + 1
            b = j * S + (i + 1) % S + 1
            c = (j + 1) * S + i + 1
            d = (j + 1) * S + (i + 1) % S + 1
            # 仓库 mesh.revolution 的绕序：后两个顶点交换
            lines.append("f %d %d %d" % (a, d, b))
            lines.append("f %d %d %d" % (a, c, d))
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return path


def offline_check(html: str) -> dict:
    """复用仓库 core/page.py 的零外链自检（w3 命名空间按原口径放行）。"""
    refs = zpage.external_refs(html)
    bad = [u for u in refs if not any(h in u for h in zpage.HOUSE_HOSTS)]
    return {"external_refs": len(refs), "real_external": len(bad),
            "ok": not bad, "bad_examples": bad[:3],
            "judge": "core/page.py external_refs + HOUSE_HOSTS（w3 为 XML 命名空间）"}
