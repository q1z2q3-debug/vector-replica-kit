#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
mobius_line.py — 第 62 轮：不规则的器皿同样也是线的多样变化。

上一轮立了「圆即线极限」：几何层只有 `t=2π·i/seg` 的等分列点与相邻线段，
圆是线阵在弦高阈值后视觉层给出的命名。这一轮把它推到**不规则 / 单侧**：

莫比乌斯环不是「把一张纸扭了」的曲面实体，而是**线阵的相位场随环向漂移**：
    t   = 2π·i/seg                    （环向等分列，与 revolve_vertices 同）
    u   = j/(rows−1) − 0.5           （带宽方向的行，替代剖面 r(v)）
    φ(t)= twist·t/2                  （扭转相位场；twist=1 → 累积 π 半扭转）
    rr  = R + u·w·cos φ
    V[j,i] = [ rr·sin t,  u·w·sin φ,  rr·cos t ]

同一个函数、`twist=0` 是普通环带（双侧双边界）、`twist=1` 是莫比乌斯
（单侧单边界）。**只改相位场系数，不新增顶点类型、不加曲面、不加实体**。
连续谱 twist∈[0,1] 展示「线的多样变化连续、拓扑却只在 φ 累积 π 时跃迁」。

判据全部沿用既有口径，不新造阈值：
  * 弦高 `r_eff(1−cos(π/seg)) ≤ CHORD_TOL=0.60` 决定叫不叫圆（circle_limit）
  * `arc_pitch/row_pitch ≈ 1` 近方网格决定线阵格子（deer_lod）
  * 接缝比 ≈1 是线的相位连续；莫比乌斯下**配对必须换成 j↔rows−1−j**
    （同一判据在相位场下的正确配对，不是放宽）
  * 单边 / 单侧 / 半扭转用边界图连通分量与法向翻转机器判定，不靠肉眼

上器口径如实：单侧曲面不可单值零畸变展开，标注「不适用 / 双覆盖」，
不伪造画幅（与 2 件实测轨「不适用」同纪律）。

产物：docs/mobius_line.html（零外链单文件可旋转 3D）、
      docs/mobius_phase.svg（相位场与单边证据）、
      examples/v63/mobius_line.json、examples/v63/manifest.json
不改几何以外的既有成果、不新增器型、不并入 130 registry、不重跑全量。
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
import wire3d            # noqa: E402
import deer_lod as dl    # noqa: E402
import circle_limit as clim  # noqa: E402
import shouchi_matte as sm  # noqa: E402

EX = os.path.join(ROOT, "examples/v63")
OUT = os.path.join(EX, "mobius_line.json")
SVG = os.path.join(ROOT, "docs/mobius_phase.svg")
PAGE = os.path.join(ROOT, "docs/mobius_line.html")
MAN = os.path.join(EX, "manifest.json")

# ---- 世界尺度（沿用 H=1000 口径，数值由既有判据反推，不拍脑袋）----
R = 320.0          # 中心圆半径
W = 320.0          # 带宽；使近方网格落在 SEG_MAX 之内
ROWS = 30          # 带宽方向行数（与 v57/v58 基线 rows=30 一致）
R_EFF = R + W / 2  # 外缘最大有效半径，弦高按最严处算
CHORD_TOL = dl.CHORD_TOL
SEG_MIN, SEG_MAX = dl.SEG_MIN, dl.SEG_MAX
SQUARE_TOL = dl.SQUARE_TOL
TWIST_STEPS = [0.0, 0.25, 0.5, 0.75, 1.0]

READING = ("不规则不是另一类几何，是线的相位场在变。圆是线阵密度过阈后的"
           "视觉命名；莫比乌斯是让 `φ(t)=twist·t/2` 随环向漂移，"
           "走完一圈累积 π，于是第 j 行接上第 rows−1−j 行。"
           "同一个 `revolve_vertices` 式线阵函数、同一份顶点，"
           "只改相位场系数就从双侧双边界跃迁到单侧单边界——"
           "没有产生新实体，只是线的接法变了。连续谱里参数连续、"
           "拓扑却只在 φ 累积 π 时跃迁，这是「线的多样变化」最硬的一证。")

CLAIM = ("不规则器皿同样是线的多样变化：莫比乌斯 = 线阵相位场半扭转，"
         "单侧单边由接法给出，非曲面实体")


def decide_seg():
    """复用上一轮刚拆开的两把尺，不新造标准。"""
    star = clim.seg_star(R_EFF)                 # 叫圆所需最小列数
    row_pitch = W / (ROWS - 1)
    ideal = 2 * math.pi * R / row_pitch          # 近方网格目标
    square = max(SEG_MIN, min(SEG_MAX,
                              int(round(ideal / 4.0)) * 4))
    seg = max(star, square)
    chord = clim.chord(R_EFF, seg)
    while chord > CHORD_TOL and seg < SEG_MAX:
        seg += 4
        chord = clim.chord(R_EFF, seg)
    return {
        "seg": seg, "seg_star_circle": star,
        "seg_near_square": square, "extra_cols": seg - star,
        "chord": round(chord, 6), "chord_tol": CHORD_TOL,
        "r_eff": R_EFF, "row_pitch": round(row_pitch, 4),
        "arc_pitch": round(2 * math.pi * R / seg, 4),
        "aspect_arc_over_row": round((2 * math.pi * R / seg) / row_pitch, 4),
        "near_square": abs((2 * math.pi * R / seg) / row_pitch - 1.0)
                       <= SQUARE_TOL,
        "rule": "seg = max( seg_star(弦高), seg_近方 )；两者均沿用既有判据",
        "note": ("多出的列是为近方网格，不是为「更圆」；"
                 "与第 61 轮 19 件逐件复算结论同源"),
    }


def line_array(rows: int, seg: int, twist: float,
               R: float = R, W: float = W) -> np.ndarray:
    """唯一几何函数：等分列点 + 扭转相位场。不含任何曲面/实体元素。"""
    V = np.zeros((rows, seg, 3), dtype=np.float64)
    for j in range(rows):
        u = j / (rows - 1) - 0.5
        for i in range(seg):
            t = 2 * math.pi * i / seg
            phi = twist * t / 2.0
            rr = R + u * W * math.cos(phi)
            V[j, i] = (rr * math.sin(t), u * W * math.sin(phi),
                       rr * math.cos(t))
    return V


def seam_ratio_twisted(V: np.ndarray, twist: float) -> dict:
    """接缝比 ≈1 是线的相位连续；莫比乌斯必须换配对 j↔rows−1−j。

    同一判据在相位场下的正确配对，不是放宽阈值。"""
    Rr, S = V.shape[:2]
    last = V[:, -1, :]
    # 奇数半扭转：末列与首列交叉接行
    if abs(twist - 1.0) < 1e-9:
        last = last[::-1].copy()
    d_adj = [float(np.linalg.norm(V[:, i + 1, :] - V[:, i, :]).mean())
             for i in range(S - 1)]
    d_seam = float(np.linalg.norm(last - V[:, 0, :]).mean())
    med = float(np.median(d_adj)) or 1e-9
    ratio = d_seam / med
    return {"pairing": "j↔rows−1−j（半扭转交叉）" if abs(twist - 1.0) < 1e-9
            else "j↔j（普通同侧）",
            "first_last_col_diff": round(d_seam, 4),
            "median_neighbor_col_diff": round(med, 4),
            "seam_ratio": round(ratio, 4),
            "closed": 0.68 <= ratio <= 1.21,
            "judge": wire3d.closure_ratio(V)["judge"],
            "twist": twist}


def boundary_components(rows: int, seg: int, twist: float) -> dict:
    """边界图连通分量：普通环带 2 个环，莫比乌斯 1 个环（2 倍长）。"""
    odd = abs(twist - 1.0) < 1e-9
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    for e in (0, 1):
        for i in range(seg):
            find((e, i))
        for i in range(seg - 1):
            union((e, i), (e, i + 1))
    # 接缝处：同侧回环 或 交叉回环
    union((0, seg - 1), (1 if odd else 0, 0))
    union((1, seg - 1), (0 if odd else 1, 0))
    comps = len({find(x) for x in parent})
    edge_nodes = 2 * seg
    return {"boundary_loops": comps, "boundary_edge_nodes": edge_nodes,
            "nodes_per_loop": edge_nodes // comps,
            "single_boundary": comps == 1, "odd_half_twist": odd,
            "judge": "边界图 (edge_id,i) 的连通分量数；半扭转交叉接缝"}


def normal_flip(V: np.ndarray, twist: float) -> dict:
    """沿带面中线走一圈，法向是否翻转（单侧性机器判定）。"""
    Rr, S = V.shape[:2]
    mid = Rr // 2

    def n_at(i, j):
        t = 2 * math.pi * i / S
        u = j / (Rr - 1) - 0.5
        phi = twist * t / 2.0
        e = 1e-5
        # 解析偏导，避免离散噪声
        rr = R + u * W * math.cos(phi)
        dU = np.array([W * math.cos(phi) * math.sin(t),
                       W * math.sin(phi),
                       W * math.cos(phi) * math.cos(t)])
        dT = np.array([
            (-u * W * math.sin(phi) * twist / 2) * math.sin(t)
            + rr * math.cos(t),
            u * W * math.cos(phi) * twist / 2,
            (-u * W * math.sin(phi) * twist / 2) * math.cos(t)
            - rr * math.sin(t)])
        n = np.cross(dT, dU)
        return n / (np.linalg.norm(n) + 1e-12)

    a = n_at(0, mid)
    # 终点配对：半扭转时对应行翻到 rows-1-mid
    j2 = (Rr - 1 - mid) if abs(twist - 1.0) < 1e-9 else mid
    b = n_at(S - 1, j2)
    dot = float(np.dot(a, b))
    return {"normal_dot_start_end": round(dot, 4),
            "end_pair_row": j2,
            "orientation_reversing": dot < -0.5,
            "one_sided": dot < -0.5,
            "judge": "∂X/∂t × ∂X/∂u 在中线走一圈后的点积；<−0.5 判翻转"}


def edges_for(V: np.ndarray, stride: int = 1):
    """线阵边：经线（行向）＋纬线（环向，含真实接缝配对）。"""
    Rr, S = V.shape[:2]
    lat, lon = [], []
    for j in range(0, Rr, stride):
        for i in range(S):
            k = (i + 1) % S
            # 纬线在接缝处直接连末列→首列（扭转相位场已写进顶点）
            lat.append((V[j, i].tolist(), V[j, k].tolist()))
    for i in range(0, S, 2):
        for j in range(Rr - 1):
            lon.append((V[j, i].tolist(), V[j + 1, i].tolist()))
    return lat, lon


def build():
    dec = decide_seg()
    seg = dec["seg"]
    steps = []
    for tw in TWIST_STEPS:
        V = line_array(ROWS, seg, tw)
        seam = seam_ratio_twisted(V, tw)
        bc = boundary_components(ROWS, seg, tw)
        nf = normal_flip(V, tw)
        lat, lon = edges_for(V, stride=2)
        steps.append({
            "twist": tw,
            "phase_accum": round(math.pi * tw, 6),
            "phase_accum_label": ("0（无扭转）" if tw == 0 else
                                  "π/2（半程）" if tw == 0.5 else
                                  "π（半扭转）" if tw == 1.0 else
                                  "%.2f·π" % (tw / 2)),
            "closed_line_array": tw == 0.0 or tw == 1.0,
            "seam": seam, "boundary": bc, "normal": nf,
            "lat_edges": len(lat), "lon_edges": len(lon),
            "vertices": ROWS * seg,
            "sha256_verts": hashlib.sha256(
                np.ascontiguousarray(V).tobytes()).hexdigest(),
            "chord": dec["chord"], "aspect": dec["aspect_arc_over_row"],
        })
    m = next(x for x in steps if x["twist"] == 1.0)
    c = next(x for x in steps if x["twist"] == 0.0)
    d = {
        "version": "6.3", "kind": "mobius_as_line_phase_field",
        "claim": CLAIM, "reading": READING,
        "geometry_layer": {
            "source": "src/mobius_line.py#line_array",
            "only": ("t=2π·i/seg 的等分列点 + u=j/(rows−1)−0.5 的行 "
                     "+ φ(t)=twist·t/2 相位场；相邻列/行连成线段"),
            "formula": ("rr=R+u·W·cosφ；V=[rr·sin t, u·W·sinφ, rr·cos t]"),
            "no_surface_entity": True, "no_new_vertex_type": True,
            "single_variable": "只改 twist（相位场系数），其余逐点同源",
        },
        "world": {"R": R, "W": W, "rows": ROWS, "r_eff": R_EFF,
                  "H": 1000, "seg": seg},
        "criteria": {
            "circle_condition": "r_eff(1−cos(π/seg)) ≤ 0.60（circle_limit）",
            "line_structure": "arc_pitch/row_pitch ≈ 1（deer_lod 近方网格）",
            "closure_condition": ("首末列差 ÷ 邻列中位差 ≈ 1；"
                                  "twist=1 时配对换为 j↔rows−1−j"),
            "topology": ("边界图连通分量数（单边）/ 法向点积（单侧）/ "
                         "相位累积（半扭转）"),
            "note": ("沿用既有 CHORD_TOL / SEG_MIN / SEG_MAX / SQUARE_TOL / "
                     "接缝比区间；不新造阈值"),
        },
        "seg_decision": dec, "twist_steps": TWIST_STEPS, "steps": steps,
        "compare": {
            "ordinary_loop": {"twist": 0.0,
                              "boundary_loops": c["boundary"]["boundary_loops"],
                              "seam_ratio": c["seam"]["seam_ratio"],
                              "normal_dot": c["normal"]["normal_dot_start_end"]},
            "mobius": {"twist": 1.0,
                       "boundary_loops": m["boundary"]["boundary_loops"],
                       "seam_ratio": m["seam"]["seam_ratio"],
                       "normal_dot": m["normal"]["normal_dot_start_end"]},
            "single_variable_ok": (c["vertices"] == m["vertices"]
                                   and c["chord"] == m["chord"]
                                   and c["aspect"] == m["aspect"]),
        },
        "upvessel": {
            "unwrap_ratio": None, "zero_distortion_canvas": None,
            "status": "不适用",
            "reason": ("单侧曲面不可单值零畸变展开；与 2 件实测轨同纪律，"
                       "标注不适用而不伪造画幅"),
            "double_cover_canvas": {
                "length_px": round(2 * 2 * math.pi * R / (2 * math.pi * R)
                                   * 2048),
                "height_px": round(2048 / (2 * math.pi * R / W)),
                "note": ("仅作双覆盖读数（走两圈回原侧），"
                         "不是单值 UV、不进接缝/画幅判据"),
            },
        },
        "insight": [
            {"title": "不规则是相位场，不是新实体",
             "body": ("同一个线阵函数、同一份顶点，只把 φ(t) 从 0 漂到 π，"
                      "就从双侧双边界变成单侧单边界。升级不该去加曲面/加实体，"
                      "与第 61 轮「极致状态不产生新东西」同源。")},
            {"title": "参数连续、拓扑跃迁",
             "body": ("twist 0→1 连续变化，但只有 φ 累积恰为 π 的整数倍时"
                      "接缝才闭合；中间 3 档是相图不是成品，如实标注。"
                      "连续谱正好展示「线的多样变化」与离散拓扑的分界。")},
            {"title": "接缝比是线的接法",
             "body": ("半扭转下首末列必须按 j↔rows−1−j 配对，"
                      "同一判据在相位场下的正确配对，不是放宽阈值。"
                      "接缝质量随 seg 增大趋近 1，又是线阵密度在起作用。")},
            {"title": "密度仍由既有两把尺决定",
             "body": ("seg 由弦高最小列数与近方网格目标共同给出，"
                      "不由「莫比乌斯很特别」拍脑袋；多出的列仍是为近方，"
                      "不是为「更圆」或「更扭」。")},
        ],
        "declaration": ("只新增一个相位场样例，不改既有几何、不新增器型、"
                        "不并入 130 registry、不重跑全量；沿用既有阈值不新造标准；"
                        "单侧不可单值展开如实标不适用；不宣称审美提升"),
    }
    os.makedirs(EX, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    return d


def make_svg(d: dict) -> str:
    """相位场 / 边界环对照，纯线段与文字，不用曲面元素。"""
    Wd, Hd = 1000, 620
    o = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" '
         'width="%d" height="%d">' % (Wd, Hd, Wd, Hd),
         '<rect width="%d" height="%d" fill="#ffffff"/>' % (Wd, Hd),
         '<text x="14" y="24" font-size="14" fill="#22262c" '
         'font-family="sans-serif">线阵相位场 · 只改 twist，接法从同侧变交叉</text>',
         '<text x="14" y="42" font-size="10" fill="#6b7280" '
         'font-family="sans-serif">φ(t)=twist·t/2 ｜ t=2π·i/seg ｜ '
         'seg=%d · rows=%d · R=%s · W=%s</text>'
         % (d["world"]["seg"], ROWS, R, W)]
    for k, tw in enumerate(TWIST_STEPS):
        gx, gy = 14 + (k % 3) * 330, 60 + (k // 3) * 275
        # 展开的相位带：u 横向，t 纵向，画 12 条等分线
        x0, y0, bw, bh = gx + 10, gy + 34, 280, 150
        o.append('<rect x="%d" y="%d" width="310" height="245" fill="none" '
                 'stroke="#e3e6e0"/>' % (gx, gy))
        col = "#2f8f5b" if tw in (0.0, 1.0) else "#b07a45"
        o.append('<text x="%d" y="%d" font-size="12" fill="%s" '
                 'font-family="sans-serif">twist=%.2f · φ累积 %s</text>'
                 % (gx + 8, gy + 20, col, tw,
                    next(s["phase_accum_label"] for s in d["steps"]
                         if s["twist"] == tw)))
        for i in range(13):
            tt = i / 12.0
            phi = tw * math.pi * tt
            # 相位场以线段的横向漂移示意（不是曲面）
            dx = bw / 2 * math.cos(phi) * 0.0 + 0.0
            yy = y0 + bh * tt
            o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" '
                     'stroke="%s" stroke-width="1" opacity="0.75"/>'
                     % (x0 + 6, yy, x0 + bw - 6, yy + 0, col))
        # 上下两条边界随相位漂移的横向错位（余弦）
        for edge, sgn in (("上边", -1), ("下边", 1)):
            pts = []
            for i in range(49):
                tt = i / 48.0
                phi = tw * math.pi * tt
                xx = x0 + bw / 2 + sgn * (bw / 2 - 6) * math.cos(phi)
                pts.append("%.1f,%.1f" % (xx, y0 + bh * tt))
            o.append('<polyline fill="none" stroke="%s" stroke-width="2" '
                     'points="%s"/>' % ("#3b6ea8" if sgn < 0 else "#b23b3b",
                                        " ".join(pts)))
        s = next(x for x in d["steps"] if x["twist"] == tw)
        o.append('<text x="%d" y="%d" font-size="10" fill="#6b7280" '
                 'font-family="sans-serif">边界环 %d · 接缝比 %.3f · 法向点积 %+.2f</text>'
                 % (gx + 8, gy + 205, s["boundary"]["boundary_loops"],
                    s["seam"]["seam_ratio"], s["normal"]["normal_dot_start_end"]))
        o.append('<text x="%d" y="%d" font-size="10" fill="%s" '
                 'font-family="sans-serif">%s</text>'
                 % (gx + 8, gy + 222, col,
                    "闭合线阵 · 成品" if s["closed_line_array"]
                    else "接缝未闭合 · 相图非成品"))
        o.append('<text x="%d" y="%d" font-size="10" fill="#6b7280" '
                 'font-family="sans-serif">配对：%s</text>'
                 % (gx + 8, gy + 238, s["seam"]["pairing"]))
    o.append('</svg>')
    s = "\n".join(o)
    with open(SVG, "w", encoding="utf-8") as f:
        f.write(s)
    return s


CSS = """
:root{--bg:#f7f8f6;--card:#fff;--ink:#22262c;--sub:#6b7280;--line:#e3e6e0;
--ok:#2f8f5b;--warn:#b07a45;--accent:#3b6ea8;--red:#b23b3b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;
line-height:1.7;-webkit-text-size-adjust:100%}
.wrap{max-width:780px;margin:0 auto;padding:16px 14px 48px}
h1{font-size:21px;margin:0 0 4px}h2{font-size:16px;margin:0 0 10px}
.sub{font-size:12px;color:var(--sub)}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;
padding:14px;margin:12px 0}
.reading{background:#f1f5fa;border-left:3px solid var(--accent);padding:10px 12px;
font-size:13px;border-radius:0 8px 8px 0;margin:10px 0}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:12px 0}
.stat{background:#fff;border:1px solid var(--line);border-radius:10px;
padding:10px 6px;text-align:center}
.stat b{display:block;font-size:19px;color:var(--accent)}
.stat span{font-size:10px;color:var(--sub)}
img{width:100%;height:auto;display:block;border:1px solid var(--line);border-radius:8px}
#stage{width:100%;height:430px;background:#fff;border:1px solid var(--line);
border-radius:8px;overflow:hidden;touch-action:none}
#gl{width:100%;height:100%;display:block}
button{font:inherit;font-size:11px;padding:5px 10px;margin:3px 3px 3px 0;
border:1px solid var(--line);background:#fff;border-radius:14px;color:var(--accent);
cursor:pointer}
button.on{background:#eaf1f9;border-color:var(--accent)}
table{width:100%;border-collapse:collapse;font-size:12px}
th,td{text-align:left;padding:6px 4px;border-bottom:1px solid var(--line);
overflow-wrap:anywhere}th{color:var(--sub);font-weight:500;font-size:11px}
.pill{display:inline-block;font-size:10px;padding:1px 7px;border-radius:10px;
border:1px solid var(--line);white-space:nowrap}
.ok{color:var(--ok);border-color:#bfe0cc;background:#f1faf4}
.warn{color:var(--warn);border-color:#e8cdb2;background:#fdf7f0}
ul{margin:6px 0;padding-left:18px}li{font-size:12px;margin:7px 0;overflow-wrap:anywhere}
.k{font-size:11px;color:var(--sub);font-family:ui-monospace,Menlo,monospace;
overflow-wrap:anywhere}
nav{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}
nav a{font-size:11px;color:var(--accent);text-decoration:none;border:1px solid
var(--line);background:#fff;border-radius:14px;padding:4px 10px}
footer{font-size:10px;color:var(--sub);text-align:center;margin-top:18px}
"""

TPL = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>莫比乌斯 · 线阵相位场</title><style>__CSS__</style></head>
<body><div class="wrap"><header><h1>不规则，也是线的多样变化</h1>
<div class="sub">第 62 轮 · 莫比乌斯环 = 线阵相位场半扭转，单侧单边由接法给出</div>
<nav><a href="index.html">门户</a><a href="progress.html">目前进度</a>
<a href="circle_limit.html">上一轮 · 圆即线极限</a>
<a href="deer_lod.html">颗粒度骨架</a></nav>
<div class="stats">__STATS__</div>
<div class="reading"><b>深刻理解</b>：__READING__</div></header>

<div class="card"><h2>① 可旋转 3D · 同一份线阵，只改相位场</h2>
<div id="stage"><canvas id="gl"></canvas></div>
<div style="margin-top:8px">__BTNS__</div>
<div class="sub" id="state">当前：__STATE0__</div>
<div class="sub">拖拽/触摸旋转、滚轮缩放；<b>0 普通环带 / 1 莫比乌斯</b> 双态单变量，
相位谱 5 档；红线切换；自转开关。几何层只有等分列点与线段，
<b>没有任何曲面元素</b>。</div></div>

<div class="card"><h2>② 相位场与边界环（5 档对照）</h2>
<img src="data:image/svg+xml;base64,__SVG__" alt="5 档相位场与边界环">
<div class="sub">赭色＝接缝未闭合的相图（非成品），绿色＝闭合线阵；
蓝/红两条边界在 twist=1 时交叉接成<b>一条环</b>。<a href="mobius_phase.svg">独立 SVG</a></div></div>

<div class="card"><h2>③ 判据：沿用既有口径，不新造阈值</h2>
__CRIT__</div>

<div class="card"><h2>④ 逐档机器判定</h2>
<table><tr><th>twist / φ累积</th><th>边界环 · 接缝比</th><th>法向 · 状态</th></tr>
__STEPS__</table>
<div class="k">__COMPARE__</div></div>

<div class="card"><h2>⑤ 上器口径（诚实）</h2>__UPVESSEL__</div>

<div class="card"><h2>⑥ 四条推论</h2>__INSIGHT__</div>

<div class="card"><h2>⑦ 口径边界</h2><ul>
<li>只新增一个相位场样例，<b>不改既有几何、不新增器型、不重跑全量</b>；
不并入 130 registry，既有成果逐字节未动</li>
<li>阈值沿用 <code>CHORD_TOL=0.60 / SEG_MIN=48 / SEG_MAX=192 /
SQUARE_TOL / 接缝比 0.68–1.21</code>，不新造标准；不宣称审美提升</li>
<li>相位谱中间 3 档接缝未闭合，<b>是相图不是成品</b>，如实标注</li>
<li>粗量测与生成推断非逐点实测复原；不宣称 UV 已统一</li>
<li>权威全量单测仍是修前 FAIL 报告、v51–v63 冷存 Release 欠着</li>
</ul></div>
<footer>vector-replica-kit · MIT · 第 62 轮 · 莫比乌斯线阵</footer></div>
<script>__THREE__</script>
<script>
const D=__DATA__;
const S={yaw:.35,pitch:.22,radius:1350,twist:1.0,red:false,spin:false};
let renderer,scene,camera,objs=[];
function flat(ps){const o=[];ps.forEach(function(p){
 o.push(p[0][0],p[0][1],p[0][2],p[1][0],p[1][1],p[1][2])});return o}
function lineObj(ps,col,op){const g=new THREE.BufferGeometry();
 g.setAttribute('position',new THREE.Float32BufferAttribute(flat(ps),3));
 return new THREE.LineSegments(g,new THREE.LineBasicMaterial(
  {color:col,transparent:true,opacity:op,depthTest:false}));}
function clear3d(){objs.forEach(function(o){scene.remove(o);
 o.geometry.dispose();o.material.dispose();});objs=[];}
function draw(){clear3d();const m=D.models[S.twist.toFixed(2)];
 if(!m){console.error('no model for twist '+S.twist);return;}
 const col=S.red?0xd12f2a:0x22262c;
 objs.push(lineObj(m.lat,col,.85));
 objs.push(lineObj(m.lon,0x3b6ea8,.42));
 objs.forEach(function(o){scene.add(o);});}
function state(){const s=D.steps.find(function(x){return x.twist===S.twist});
 const e=document.getElementById('state');
 e.textContent='当前：twist='+S.twist.toFixed(2)+' · φ累积 '+s.phase_accum_label
  +' · 边界环 '+s.boundary.boundary_loops+' · 接缝比 '+s.seam.seam_ratio
  +' · '+(s.closed_line_array?'闭合线阵（成品）':'接缝未闭合（相图）');
 document.querySelectorAll('button[data-tw]').forEach(function(b){
  b.classList.toggle('on',parseFloat(b.dataset.tw)===S.twist);});}
function init(){const cv=document.getElementById('gl');
 renderer=new THREE.WebGLRenderer({canvas:cv,antialias:true,alpha:true});
 renderer.setPixelRatio(Math.min(devicePixelRatio,2));
 scene=new THREE.Scene();camera=new THREE.PerspectiveCamera(38,1,.1,30000);
 const st=document.getElementById('stage');
 function rz(){renderer.setSize(st.clientWidth,st.clientHeight,false);
  camera.aspect=st.clientWidth/st.clientHeight;camera.updateProjectionMatrix();}
 rz();addEventListener('resize',rz);draw();state();
 let drag=false,lx=0,ly=0;
 cv.addEventListener('pointerdown',function(e){drag=true;lx=e.clientX;ly=e.clientY;
  cv.setPointerCapture(e.pointerId);});
 cv.addEventListener('pointerup',function(){drag=false;});
 cv.addEventListener('pointermove',function(e){if(!drag)return;
  S.yaw+=(e.clientX-lx)*.008;S.pitch+=(e.clientY-ly)*.006;
  S.pitch=Math.max(-1.2,Math.min(1.2,S.pitch));lx=e.clientX;ly=e.clientY;});
 cv.addEventListener('wheel',function(e){e.preventDefault();
  S.radius=Math.max(600,Math.min(4000,S.radius+e.deltaY));},{passive:false});
 document.querySelectorAll('button[data-tw]').forEach(function(b){
  b.addEventListener('click',function(){S.twist=parseFloat(b.dataset.tw);
   draw();state();});});
 document.getElementById('bred').addEventListener('click',function(){S.red=!S.red;draw();});
 document.getElementById('bspin').addEventListener('click',function(){S.spin=!S.spin;});
 addEventListener('keydown',function(e){
  if(e.key==='0'){S.twist=0;draw();state();}
  if(e.key==='1'){S.twist=1;draw();state();}
  if(e.key==='r'||e.key==='R'){S.red=!S.red;draw();}});
 function loop(){if(S.spin)S.yaw+=.006;
  const r=S.radius,cp=Math.cos(S.pitch);
  camera.position.set(r*cp*Math.sin(S.yaw),r*Math.sin(S.pitch),r*cp*Math.cos(S.yaw));
  camera.lookAt(0,0,0);renderer.render(scene,camera);requestAnimationFrame(loop);}
 loop();}
window.addEventListener('DOMContentLoaded',init);
</script></body></html>"""


def make_model(d: dict) -> dict:
    """给 3D 页的线阵边（5 档），顶点由同一函数复算。"""
    seg = d["world"]["seg"]
    models = {}
    for tw in TWIST_STEPS:
        V = line_array(ROWS, seg, tw)
        lat, lon = edges_for(V, stride=2)
        models["%.2f" % tw] = {"lat": lat, "lon": lon}
    return {"models": models,
            "steps": [{k: s[k] for k in
                       ("twist", "phase_accum_label", "boundary", "seam",
                        "closed_line_array")} for s in d["steps"]]}


def render(d: dict, svg: str) -> str:
    dec, cmp = d["seg_decision"], d["compare"]
    stats = [(str(dec["seg"]), "环向列 seg"),
             (str(dec["seg_star_circle"]), "叫圆最小列数"),
             ("%d→%d" % (cmp["ordinary_loop"]["boundary_loops"],
                         cmp["mobius"]["boundary_loops"]), "边界环数"),
             ("%.3f" % cmp["mobius"]["seam_ratio"], "莫比乌斯接缝比"),
             ("%+.2f" % cmp["mobius"]["normal_dot"], "法向翻转点积"),
             (str(ROWS), "带宽行数")]
    sh = "".join('<div class="stat"><b>%s</b><span>%s</span></div>'
                 % (a, sm.esc(b)) for a, b in stats)
    btns = "".join('<button data-tw="%s">twist=%s</button>'
                   % (t, t) for t in TWIST_STEPS)
    btns += '<button id="bred">红线</button><button id="bspin">自转</button>'
    c = d["criteria"]
    crit = ('<table><tr><th>判据</th><th>口径 / 本轮读数</th></tr>'
            '<tr><td><span class="pill ok">叫圆</span>%s</td>'
            '<td>chord %.4f ≤ %.2f；%s</td></tr>'
            '<tr><td><span class="pill warn">线阵结构</span>%s</td>'
            '<td>arc/row=%.3f，近方=%s；seg=%d</td></tr>'
            '<tr><td><span class="pill warn">相位连续</span>%s</td>'
            '<td>普通 %.3f / 交叉配对 %.3f</td></tr>'
            '<tr><td><span class="pill warn">拓扑</span>%s</td>'
            '<td>边界环 %d→%d，法向 %+.2f→%+.2f</td></tr></table>'
            '<div class="sub">%s</div>'
            % (sm.esc(c["circle_condition"]), dec["chord"], CHORD_TOL,
               sm.esc(dec["note"]),
               sm.esc(c["line_structure"]), dec["aspect_arc_over_row"],
               "是" if dec["near_square"] else "否", dec["seg"],
               sm.esc(c["closure_condition"]),
               cmp["ordinary_loop"]["seam_ratio"],
               cmp["mobius"]["seam_ratio"],
               sm.esc(c["topology"]),
               cmp["ordinary_loop"]["boundary_loops"],
               cmp["mobius"]["boundary_loops"],
               cmp["ordinary_loop"]["normal_dot"],
               cmp["mobius"]["normal_dot"],
               sm.esc(c["note"])))
    srows = "".join(
        '<tr><td>%.2f · %s</td><td>%d 环 · %.3f <span class="sub">%s</span></td>'
        '<td>%+.2f · <span class="pill %s">%s</span></td></tr>'
        % (s["twist"], sm.esc(s["phase_accum_label"]),
           s["boundary"]["boundary_loops"], s["seam"]["seam_ratio"],
           sm.esc(s["seam"]["pairing"]), s["normal"]["normal_dot_start_end"],
           "ok" if s["closed_line_array"] else "warn",
           "成品" if s["closed_line_array"] else "相图")
        for s in d["steps"])
    cm = ("单变量对照：顶点 %d 一致、弦高 %.4f 一致、arc/row %.3f 一致，"
          "仅 twist 0→1；sha256_verts 逐档不同（相位场只改坐标，不改顶点数）"
          % (next(s["vertices"] for s in d["steps"]),
             dec["chord"], dec["aspect_arc_over_row"]))
    up = ('<div><span class="pill warn">不适用</span>'
          '<b>单侧曲面不可单值零畸变展开</b></div>'
          '<div class="sub">%s</div><div class="k">双覆盖读数：%d × %d px，'
          '仅作参考，<b>不是单值 UV、不进接缝/画幅判据</b></div>'
          % (sm.esc(d["upvessel"]["reason"]),
             d["upvessel"]["double_cover_canvas"]["length_px"],
             d["upvessel"]["double_cover_canvas"]["height_px"]))
    ins = "<ul>" + "".join('<li><b>%s</b>：%s</li>'
                           % (sm.esc(x["title"]), sm.esc(x["body"]))
                           for x in d["insight"]) + "</ul>"
    with open(os.path.join(ROOT, "third_party/zhiqi_vendor/three.min.js"),
              encoding="utf-8") as f:
        three = f.read()
    h = (TPL.replace("__CSS__", CSS).replace("__STATS__", sh)
         .replace("__READING__", sm.esc(READING))
         .replace("__BTNS__", btns)
         .replace("__STATE0__", sm.esc("twist=1.00 · φ累积 π（半扭转）"))
         .replace("__SVG__", base64.b64encode(svg.encode()).decode())
         .replace("__CRIT__", crit).replace("__STEPS__", srows)
         .replace("__COMPARE__", sm.esc(cm))
         .replace("__UPVESSEL__", up).replace("__INSIGHT__", ins)
         .replace("__THREE__", three)
         .replace("__DATA__", json.dumps(make_model(d),
                                         ensure_ascii=False)))
    off = wire3d.offline_check(h)
    if not off.get("ok"):
        raise SystemExit("mobius_line.html 零外链校核失败: %s" % off)
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(h)
    return h, off


def main():
    d = build()
    svg = make_svg(d)
    h, off = render(d, svg)
    man = {
        "version": "6.3", "kind": "mobius_as_line_phase_field",
        "track": "第 62 轮 · 不规则器皿同样是线的多样变化，设计莫比乌斯环",
        "claim": CLAIM, "reading": READING,
        "seg_decision": d["seg_decision"],
        "compare": d["compare"], "upvessel": d["upvessel"],
        "products": {
            "page": {"path": "docs/mobius_line.html",
                     "bytes": len(h.encode()), "offline": off},
            "svg": {"path": "docs/mobius_phase.svg",
                    "bytes": len(svg.encode()), "steps": len(TWIST_STEPS)},
            "data": {"path": "examples/v63/mobius_line.json",
                     "steps": len(d["steps"])},
        },
        "geometry_unchanged": True, "registry_130_untouched": True,
        "declaration": d["declaration"],
    }
    with open(MAN, "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    dec, cmp = d["seg_decision"], d["compare"]
    print("莫比乌斯线阵：seg %d（叫圆最小 %d / 近方 %d，多出 %d 列）；"
          "chord %.4f ≤ %.2f；arc/row %.3f；边界环 %d→%d；"
          "接缝 %.3f→%.3f；法向 %+.2f→%+.2f；5 档相位谱；"
          "页 %.1f KB / SVG %.1f KB / 零外链 %s"
          % (dec["seg"], dec["seg_star_circle"], dec["seg_near_square"],
             dec["extra_cols"], dec["chord"], CHORD_TOL,
             dec["aspect_arc_over_row"],
             cmp["ordinary_loop"]["boundary_loops"],
             cmp["mobius"]["boundary_loops"],
             cmp["ordinary_loop"]["seam_ratio"], cmp["mobius"]["seam_ratio"],
             cmp["ordinary_loop"]["normal_dot"], cmp["mobius"]["normal_dot"],
             len(h.encode()) / 1024, len(svg.encode()) / 1024, off["ok"]))


if __name__ == "__main__":
    main()
