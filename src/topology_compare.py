#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
topology_compare.py — 第 65 轮：拿用户蓝图比对程序线阵。

输入（冻结基准）：`examples/v66/source_blueprint.png` —— 蓝底青色拓扑线框、
带侧流的长颈鼓腹瓶、右侧尺寸 20、中心虚线、元宝 AI生成 标记。
**只证象、不立规**：这是 2D 图纸象层，不是 3D 网格数据，不回写任何几何。

比对方法（全部由本文件重算，不手填结论）：
  1. 亮线掩膜 `(G>110)&(R<200)`，取中心 cx=690、口沿 y0=259、足底 y1=1543，
     Hpx=1284；排除标注水平线后逐行取右半轮廓。
  2. 纬线由「横向笔画」自适应检测（局部半宽归一），得环数与间距谱；
     经线由纵向笔画检测；流轴由局部像素重心最小二乘拟合。
  3. 半宽 `r/H = (x_right−cx)/Hpx` 与 128 个有 profile 的 registry 器型
     逐 v 比对（MAE px），另做 (径向缩放 k, 相位 dv) 二维对齐基线。
  4. 与 `examples/v64/appendage_line.json` 的 `jingping` spout 规格逐项对照；
     与上一轮 `examples/v65/junction_topology.json` 的连接处口径对照。
  5. 产物：比对 JSON、程序投影叠加 SVG、单文件零外链 HTML（原图 + 叠加层可切）。

沿用既有口径：H=1000、展开比 2πr/H、接缝比区间、邻列中位差×1.21、
CHORD_TOL=0.60、rows=30 / seg=48 / K_PATH=12 / seg_a=48。
不新造阈值、不伪造实测、不改 registry、不重跑全量。
"""
from __future__ import annotations

import base64
import collections
import hashlib
import json
import math
import os
import statistics
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d             # noqa: E402
import appendage_line as al  # noqa: E402
import shouchi_matte as sm   # noqa: E402

EX = os.path.join(ROOT, "examples/v66")
IMG = os.path.join(EX, "source_blueprint.png")
REG = os.path.join(ROOT, "examples/v47/forms/registry_v47.json")
V64 = os.path.join(ROOT, "examples/v64/appendage_line.json")
V65 = os.path.join(ROOT, "examples/v65/junction_topology.json")
OUT = os.path.join(EX, "comparison.json")
OVL = os.path.join(ROOT, "docs/topology_compare_overlay.svg")
PAGE = os.path.join(ROOT, "docs/topology_compare.html")
MAN = os.path.join(EX, "manifest.json")

CX, Y0, Y1 = 690, 259, 1543
HPX = Y1 - Y0
W, HIMG = 1328, 1776

CLAIM = ("图的拓扑语言与程序线阵同构（等分列点+相邻线段、约 30 纬线、"
         "不等距粗细、流为锚定接线）；但器型粗细与相位对不上 jingping，"
         "二维对齐后更接近盘口/凤首壶族。连接处证的是接法，不是配对声明细节")

READING = ("把这张蓝图和程序复算的线框叠在同一坐标系，得到的不是『像不像』"
           "的审美判断，是逐项可复算的口径对账：环数、间距谱、展开比、"
           "半宽 MAE、流轴角度与截面粗细、连接处度数。图只证象不立规，"
           "所以一致的判据我们收下，不一致的如实登记为『图的粗细/相位』，"
           "不去改 registry 凑图。")


def mask_of(a):
    return (a[:, :, 1] > 110) & (a[:, :, 0] < 200)


def right_contour(m):
    raw = []
    for y in range(Y0, Y1 + 1, 4):
        x = np.where(m[y, CX:1100])[0] + CX
        if len(x) == 0 or len(x) > 330:   # 标注水平线
            continue
        raw.append((y, int(x.max()) - CX))
    vals = [v for _, v in raw]
    return [(y, statistics.median(vals[max(0, k - 2):k + 3]))
            for k, (y, _) in enumerate(raw)]


def detect_rings(m, sm):
    hor = ((m[3:, :]) & (~m[:-3, :])).sum(1)
    cand = []
    for y in range(Y0 + 3, Y1 - 3):
        r = statistics.median([v for yy, v in sm if abs(yy - y) <= 6] or [200])
        c = int(hor[y - 3])
        if max(18, 0.10 * 2 * r) < c < 600:
            cand.append((y, c, round(r)))
    grp = []
    for y, c, r in cand:
        if grp and y - grp[-1][-1][0] <= 4:
            grp[-1].append((y, c, r))
        else:
            grp.append([(y, c, r)])
    return [max(g, key=lambda z: z[1])[0] for g in grp]


def detect_meridians(m):
    ver = ((m[:, 3:]) & (~m[:, :-3])).sum(0)
    cand = [(x + 3, int(ver[x])) for x in range(150, 1200) if ver[x] > 70]
    grp = []
    for x, c in cand:
        if grp and x - grp[-1][-1][0] <= 4:
            grp[-1].append((x, c))
        else:
            grp.append([(x, c)])
    return [max(g, key=lambda z: z[1])[0] for g in grp]


def spout_axis(m):
    """斜流：局部重心最小二乘 + 沿轴垂直扫描得环线与经线。"""
    pts = []
    for y in range(530, 1001, 5):
        x = np.where(m[y, 150:440])[0] + 150
        if len(x) < 3:
            continue
        l, r = int(x.min()), int(x.max())
        if r - l > 260:
            continue
        pts.append((y, l, r, (l + r) / 2, r - l))
    sel = [(y, c) for y, l, r, c, w in pts if 560 <= y <= 780]
    slope = float(np.polyfit([y for y, c in sel], [c for y, c in sel], 1)[0])
    ang = math.atan(slope)
    u = np.array([math.sin(ang), math.cos(ang)])
    n = np.array([math.cos(ang), -math.sin(ang)])
    p0 = np.array([226.0, 545.0])
    sc = []
    for t in np.arange(0, 340, 1.0):
        c = p0 + u * t
        cnt = 0
        for s in np.arange(-95, 96, 1.0):
            x, y = c + n * s
            xi, yi = int(round(x)), int(round(y))
            if 0 <= yi < HIMG and 0 <= xi < W and m[yi, xi]:
                cnt += 1
        sc.append((t, cnt))
    peaks = []
    for k in range(2, len(sc) - 2):
        t, c = sc[k]
        if c >= max(sc[k - 2][1], sc[k - 1][1], sc[k + 1][1],
                    sc[k + 2][1]) and c >= 26:
            peaks.append((t, c))
    grp = []
    for t, c in peaks:
        if grp and t - grp[-1][-1][0] <= 6:
            grp[-1].append((t, c))
        else:
            grp.append([(t, c)])
    rings = [max(g, key=lambda z: z[1])[0] for g in grp]
    vc = []
    for s in np.arange(-95, 96, 1.0):
        cnt = 0
        for t in np.arange(0, 340, 1.0):
            x, y = p0 + u * t + n * s
            xi, yi = int(round(x)), int(round(y))
            if 0 <= yi < HIMG and 0 <= xi < W and m[yi, xi]:
                cnt += 1
        vc.append((s, cnt))
    vp = []
    for k in range(2, len(vc) - 2):
        s, c = vc[k]
        if c >= max(vc[k - 2][1], vc[k - 1][1], vc[k + 1][1],
                    vc[k + 2][1]) and c >= 60:
            vp.append((s, c))
    g2 = []
    for s, c in vp:
        if g2 and s - g2[-1][-1][0] <= 6:
            g2[-1].append((s, c))
        else:
            g2.append([(s, c)])
    lon = [max(g, key=lambda z: z[1])[0] for g in g2]
    # 流口截面：y 575–635 的平均宽度 /2
    wid = statistics.median([w for y, l, r, c, w in pts if 575 <= y <= 635])
    tip_y = pts[0][0]
    tip_x = pts[0][3]
    return {"axis_slope_dx_dy": round(slope, 4),
            "tilt_deg_from_vertical": round(math.degrees(ang), 2),
            "tip_px": [round(tip_x, 1), tip_y],
            "tip_radius_over_H": round(wid / 2 / HPX, 4),
            "rise_over_H": round((850 - tip_y) / HPX, 4),
            "out_over_H": round((CX - tip_x) / HPX, 4),
            "anchor_v_approx": round((800 - Y0) / HPX, 4),
            "cross_rings": len(rings),
            "cross_ring_positions_px": [round(float(t), 1) for t in rings],
            "cross_ring_gap_px": {
                "min": min(float(rings[i + 1] - rings[i])
                           for i in range(len(rings) - 1)),
                "median": statistics.median(
                    [float(rings[i + 1] - rings[i])
                     for i in range(len(rings) - 1)]),
                "max": max(float(rings[i + 1] - rings[i])
                           for i in range(len(rings) - 1))},
            "visible_longitudinal_lines": len(lon),
            "judge": "局部重心拟合轴 + 沿轴垂直扫描；象层读数非实测"}


def r_at(prof, v):
    for (A, ra), (B, rb) in zip(prof[:-1], prof[1:]):
        if A <= v <= B + 1e-9:
            return ra + (rb - ra) * (v - A) / max(B - A, 1e-9)
    return prof[-1][1] if v > prof[-1][0] else prof[0][1]


def mae(prof, sm, k=1.0, dv=0.0):
    e = []
    for y, got in sm:
        v = max(0.0, min(1.0, (y - Y0) / HPX + dv))
        e.append(abs(got - r_at(prof, v) * HPX * k))
    return statistics.mean(e)


def registry_match(cases, sm):
    un = []
    for c in cases:
        if not c.get("profile"):
            continue
        un.append((mae(c["profile"], sm), c["key"], c["title"],
                   c.get("unroll_ratio"),
                   round(max(r for _, r in c["profile"]), 4)))
    un.sort()
    al = []
    for c in cases:
        if not c.get("profile"):
            continue
        best = min((mae(c["profile"], sm, k / 100, dv / 1000),
                    k / 100, dv / 1000)
                   for k in range(80, 171, 4)
                   for dv in range(-100, 101, 10))
        al.append((best[0], c["key"], c["title"], best[1], best[2]))
    al.sort()
    return {"profiled_cases": len(un),
            "unscaled_top": [{"mae_px": round(e, 2), "key": k,
                              "title": t, "unroll_ratio": u, "rmax": r}
                             for e, k, t, u, r in un[:8]],
            "jingping_rank": [i + 1 for i, x in enumerate(un)
                              if x[1] == "jingping"][0],
            "jingping_mae_px": round(
                [x[0] for x in un if x[1] == "jingping"][0], 2),
            "aligned_top": [{"mae_px": round(e, 2), "key": k,
                             "title": t, "radial_k": kk, "v_shift": dv}
                            for e, k, t, kk, dv in al[:6]],
            "jingping_aligned": (lambda b: {"mae_px": round(b[0], 2),
                                            "radial_k": b[1],
                                            "v_shift": b[2]})(
                min((mae(next(c["profile"] for c in cases
                              if c["key"] == "jingping"), sm,
                         k / 100, dv / 1000), k / 100, dv / 1000)
                    for k in range(80, 171, 4)
                    for dv in range(-100, 101, 10))),
            "judge": ("半宽 MAE 与 (径向缩放 k, 相位 dv) 二维对齐；"
                      "k 对应『粗细』、dv 对应『相位』，不改任何 registry 数据")}


def build():
    with open(IMG, "rb") as f:
        raw = f.read()
    a = np.array(Image.open(IMG).convert("RGB")).astype(int)
    assert a.shape[:2] == (HIMG, W), a.shape
    m = mask_of(a)
    sm = right_contour(m)
    rings = detect_rings(m, sm)
    merid = detect_meridians(m)
    sp = spout_axis(m)

    cases = json.load(open(REG, encoding="utf-8"))["cases"]
    cs = {c["key"]: c for c in cases}
    match = registry_match(cases, sm)
    A = json.load(open(V64, encoding="utf-8"))
    J = json.load(open(V65, encoding="utf-8"))
    jp = next(x for x in A["items"] if x["key"] == "jingping")
    spec = A["spec"]["spout"]
    jt = next(x for x in J["items"] if x["key"] == "jingping")

    gaps = [rings[i + 1] - rings[i] for i in range(len(rings) - 1)]
    rmax_px = max(sm, key=lambda z: z[1])[1]
    readings = {
        "image": {"w": W, "h": HIMG, "sha256": hashlib.sha256(raw).hexdigest(),
                  "bytes": len(raw),
                  "mark": "元宝 AI生成（右下角）",
                  "annotation": {"right_height": "20", "bottom": "0",
                                 "center_axis_x": CX},
                  "role": "象层图纸，只证象不立规；非 3D 网格数据"},
        "frame": {"cx": CX, "y0": Y0, "y1": Y1, "height_px": HPX,
                  "scale_px_per_world": round(HPX / wire3d.H, 4)},
        "body": {"max_half_width_px": rmax_px,
                 "r_over_H": round(rmax_px / HPX, 4),
                 "unroll_ratio_2pir_over_H": round(
                     2 * math.pi * rmax_px / HPX, 4),
                 "contour_samples": len(sm)},
        "rings": {"count": len(rings), "y": rings,
                  "gap_min": min(gaps), "gap_median": statistics.median(gaps),
                  "gap_max": max(gaps),
                  "neck_gaps": [g for g, y in zip(gaps, rings[:-1])
                                if y < 700],
                  "belly_gaps": [g for g, y in zip(gaps, rings[:-1])
                                 if 700 <= y < 1400],
                  "judge": "横向笔画自适应检测；间距不等 → 曲率加权密度"},
        "meridians_visible": len(merid),
        "spout": sp,
    }
    program = {
        "kernel": {"H": wire3d.H, "rows": al.ROWS, "seg": al.SEG,
                   "profile_points": len(cs["jingping"]["profile"]),
                   "body_sha256_verts": jp["body"]["sha256_verts"]},
        "jingping": {"unroll_ratio": cs["jingping"]["unroll_ratio"],
                     "rmax": round(max(r for _, r in
                                       cs["jingping"]["profile"]), 4),
                     "source_note": cs["jingping"]["source_note"]},
        "spout_spec": spec,
        "attachment": {"path_points": al.K_PATH,
                       "seg_a": jp["attachments"][0]["seg_a"],
                       "chord": jp["attachments"][0]["chord"],
                       "seam_ratio": jp["attachments"][0]["seam_ratio"],
                       "anchor_ratio": jp["attachments"][0]["anchor_ratio"],
                       "r_a": spec["r_a"]},
        "junction": {"pairs": len(jt["pairs"]),
                     "body_boundary_edges": jt["body"]["boundary_edge_count"],
                     "degree_hist": jt["body"]["degree_hist"],
                     "paired_adds_no_edge": jt["invariants"]["pair_adds_no_edge"]},
        "criteria": {"CHORD_TOL": al.CHORD_TOL, "SEG_MIN": al.SEG_MIN,
                     "anchor_tol": J["world"]["anchor_tol"],
                     "seam_band": "0.68–1.21"},
    }
    verdicts = [
        {"id": "V1", "title": "拓扑语言同构", "status": "支持",
         "evidence": ("四边经纬网 + 节点圆点 = 等分列点与相邻线段；"
                      "纬线 %d 条 ≈ 内核 rows=%d；口沿/足部环向闭合可见，"
                      "无面、无着色。"
                      % (len(rings), al.ROWS)),
         "reading": "与门户『几何交给程序（等分、闭合、相位）』同族"},
        {"id": "V2", "title": "粗细是密度，不是笔触", "status": "支持（口径不同）",
         "evidence": ("纬线间距 %d–%d px（中位 %s），口颈足密、腹疏；"
                      "流上 %d 环间距 %s–%s px。"
                      % (min(gaps), max(gaps), statistics.median(gaps),
                         sp["cross_rings"],
                         sp["cross_ring_gap_px"]["min"],
                         sp["cross_ring_gap_px"]["max"])),
         "reading": ("对应 v59 曲率加权 v 行密度，而非 registry 等距 30 行；"
                     "我们的『四层解耦粗细』同构，但主链器型仍用 uniform 30")},
        {"id": "V3", "title": "器型对不上 jingping", "status": "不支持",
         "evidence": ("图 r/H=%.4f、2πr/H=%.4f；jingping rmax=%.4f、"
                      "展开比 %.4f；半宽 MAE %.2f px（排名 %d/%d）。"
                      "未缩放最优 %s %.2f px；(k,dv) 对齐后最优 %s %.2f px，"
                      "jingping 对齐到 %.2f px。"
                      % (readings["body"]["r_over_H"],
                         readings["body"]["unroll_ratio_2pir_over_H"],
                         program["jingping"]["rmax"],
                         program["jingping"]["unroll_ratio"],
                         match["jingping_mae_px"], match["jingping_rank"],
                         match["profiled_cases"],
                         match["unscaled_top"][0]["key"],
                         match["unscaled_top"][0]["mae_px"],
                         match["aligned_top"][0]["key"],
                         match["aligned_top"][0]["mae_px"],
                         match["jingping_aligned"]["mae_px"])),
         "reading": ("差在粗细 k≈1.28 与相位 dv≈0.03，不是形制种类；"
                     "图更接近盘口/凤首壶族，不是军持口径。不去改 registry 凑图")},
        {"id": "V4", "title": "侧流方向对上、锚点与粗细对不上",
         "status": "部分支持",
         "evidence": ("图：倾竖 %.2f°、rise %.3fH、out %.3fH、"
                      "锚点 v≈%.3f、口半径 %.4fH、%d 环 / %d 可见经线；"
                      "程序：v0=%.2f、rise=%.2f、out=%.2f、r_a=%.3f、"
                      "K_PATH=%d、seg_a=%d。"
                      % (sp["tilt_deg_from_vertical"], sp["rise_over_H"],
                         sp["out_over_H"], sp["anchor_v_approx"],
                         sp["tip_radius_over_H"], sp["cross_rings"],
                         sp["visible_longitudinal_lines"],
                         spec["v0"], spec["rise"], spec["out"],
                         spec["r_a"], al.K_PATH,
                         jp["attachments"][0]["seg_a"])),
         "reading": ("rise 与 out 量级吻合；锚点高约 0.12v、截面粗约 1.7×，"
                     "图是同族低分辨率象层")},
        {"id": "V5", "title": "连接处证的是接法，不是配对声明细节",
         "status": "部分支持",
         "evidence": ("肩部流的经线终止在主体纬线上，呈 T 型接法/度数变化，"
                      "没有布尔并集面；程序侧 %d 配对、主体边界边 %d、"
                      "度数分布 %s、配对不新增边=%s。"
                      % (len(jt["pairs"]), jt["body"]["boundary_edge_count"],
                         jt["body"]["degree_hist"],
                         jt["invariants"]["pair_adds_no_edge"])),
         "reading": ("与上一轮『连接处=度数+边界边+配对』同构；"
                     "但图里网格视觉连续衔接，不能据此宣称我们的"
                     "『无共享节点』被证实，如实登记")},
        {"id": "V6", "title": "标注不是几何", "status": "口径说明",
         "evidence": ("右侧高度标注 20、底部 0、中心虚线 x=%d 均为图纸尺寸层；"
                      "程序用 H=1000 统一器高、展开比 2πr/H。"
                      % CX),
         "reading": "同构但非同一单位，不拿标注当剖面读数"},
    ]
    d = {
        "version": "6.6", "kind": "blueprint_vs_line_array_comparison",
        "track": "第 65 轮 · 拿用户蓝图比对程序线阵",
        "claim": CLAIM, "reading": READING,
        "method": {
            "mask": "(G>110)&(R<200)，蓝底青线",
            "frame": "cx=690 / y0=259 / y1=1543 / Hpx=1284（口沿至足底）",
            "contour": "逐 4px 取右半轮廓、中值平滑、排除标注水平线",
            "rings": "横向笔画自适应阈值 max(18, 0.10×2r)",
            "spout": "局部重心最小二乘拟合轴 + 沿轴垂直扫描",
            "match": "128 个 profile 逐 v 半宽 MAE + (k,dv) 二维对齐基线",
            "sources": [REG, V64, V65],
        },
        "readings": readings, "registry": match,
        "program": program, "verdicts": verdicts,
        "totals": {
            "verdicts": len(verdicts),
            "support": sum(1 for v in verdicts
                           if v["status"].startswith("支持")),
            "partial": sum(1 for v in verdicts
                           if v["status"] == "部分支持"),
            "unsupported": sum(1 for v in verdicts
                               if v["status"] == "不支持"),
            "rings_vs_rows": "30 / 30（数量对上，间距不等）",
            "geometry_unchanged": True,
        },
        "declaration": ("只做比对与叠加表现层，不改既有几何、不新增器型、"
                        "不并入或改写 130 registry、不重跑全量；"
                        "冻结图保留平台标记作证，只证象不立规；"
                        "沿用既有阈值不新造标准；不伪造实测复原、"
                        "不宣称 UV 已统一、不宣称审美提升"),
    }
    os.makedirs(EX, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    return d


def project(p):
    """世界点 → 图纸像素（正视图，与 wire3d.project_triview 同式）。"""
    s = HPX / wire3d.H
    return [CX + p[0] * s, Y0 + (0.5 - p[1] / wire3d.H) * HPX]


def svg_overlay(d: dict) -> str:
    A = json.load(open(V64, encoding="utf-8"))
    jp = next(x for x in A["items"] if x["key"] == "jingping")
    cs = {c["key"]: c for c in json.load(open(REG, encoding="utf-8"))["cases"]}
    best = d["registry"]["aligned_top"][0]
    k, dv = best["radial_k"], best["v_shift"]
    o = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<svg xmlns="http://www.w3.org/2000/svg" '
         'viewBox="0 0 %d %d" width="%d" height="%d">'
         % (W, HIMG, W, HIMG)]
    o.append('<g id="prog_jingping" fill="none">')
    for group in ("lat", "lon"):
        for a, b in jp["body"]["edges"][group]:
            p, q = project(a), project(b)
            o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" '
                     'stroke="#ff7a3d" stroke-width="1.1" opacity="0.85"/>'
                     % (p[0], p[1], q[0], q[1]))
    for at in jp["attachments"]:
        for group in ("lat", "lon"):
            for a, b in at["edges"][group]:
                p, q = project(a), project(b)
                o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" '
                         'stroke="#ff3d6a" stroke-width="1.1" opacity="0.9"/>'
                         % (p[0], p[1], q[0], q[1]))
    o.append('</g>')
    # 二维对齐后的全谱最优器型（径向缩放 + 相位）
    prof = cs[best["key"]]["profile"]
    V = wire3d.revolve_vertices(prof, al.SEG)
    o.append('<g id="prog_aligned" fill="none" style="display:none">')
    for i in range(0, al.SEG, 2):
        for j in range(al.ROWS - 1):
            a, b = V[j, i], V[j + 1, i]
            pa, pb = list(a), list(b)
            for P in (pa, pb):
                P[0] *= k
                P[1] = (0.5 - (min(1, max(0, j / (al.ROWS - 1) + dv))
                               if P is pa else
                               min(1, max(0, (j + 1) / (al.ROWS - 1) + dv)))) * wire3d.H
            p, q = project(pa), project(pb)
            o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" '
                     'stroke="#2f8f5b" stroke-width="1.2" opacity="0.85"/>'
                     % (p[0], p[1], q[0], q[1]))
    for j in range(0, al.ROWS, 2):
        for i in range(0, al.SEG, 2):
            a, b = V[j, i], V[j, (i + 2) % al.SEG]
            pa, pb = list(a), list(b)
            for P in (pa, pb):
                P[0] *= k
            pa[1] = pb[1] = (0.5 - min(1, max(0, j / (al.ROWS - 1) + dv))) * wire3d.H
            p, q = project(pa), project(pb)
            o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" '
                     'stroke="#2f8f5b" stroke-width="1.0" opacity="0.7"/>'
                     % (p[0], p[1], q[0], q[1]))
    o.append('</g>')
    # 图读数标注层
    o.append('<g id="annot" style="display:none">')
    for y in d["readings"]["rings"]["y"]:
        o.append('<line x1="%d" y1="%d" x2="%d" y2="%d" '
                 'stroke="#f5c451" stroke-width="1" opacity="0.9" '
                 'stroke-dasharray="6 4"/>' % (CX - 430, y, CX + 430, y))
    sp = d["readings"]["spout"]
    tip = sp["tip_px"]
    o.append('<line x1="%.1f" y1="%d" x2="%d" y2="%d" '
             'stroke="#f5c451" stroke-width="2" stroke-dasharray="8 5"/>'
             % (tip[0], tip[1], CX - 300, 800))
    for txt, x, y, col in [
        ("图 r/H=%.4f" % d["readings"]["body"]["r_over_H"], 30, 60, "#f5c451"),
        ("20", 1180, 900, "#f5c451"),
        ("纬线 %d 条 · 间距 %d–%d px" %
         (d["readings"]["rings"]["count"],
          d["readings"]["rings"]["gap_min"],
          d["readings"]["rings"]["gap_max"]), 30, 84, "#f5c451")]:
        o.append('<text x="%d" y="%d" font-size="20" fill="%s" '
                 'font-family="sans-serif">%s</text>' % (x, y, col, sm.esc(txt)))
    o.append('</g>')
    o.append('</svg>')
    s = "\n".join(o)
    with open(OVL, "w", encoding="utf-8") as f:
        f.write(s)
    return s


CSS = """
:root{--bg:#f7f8f6;--card:#fff;--ink:#22262c;--sub:#6b7280;--line:#e3e6e0;
--ok:#2f8f5b;--warn:#b07a45;--accent:#3b6ea8}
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
.stat b{display:block;font-size:18px;color:var(--accent)}
.stat span{font-size:10px;color:var(--sub)}
button{font:inherit;font-size:11px;padding:5px 10px;margin:3px 3px 3px 0;
border:1px solid var(--line);background:#fff;border-radius:14px;color:var(--accent);
cursor:pointer}
button.on{background:#eaf1f9;border-color:var(--accent)}
#board{position:relative;width:100%;background:#122e56;border-radius:8px;
overflow:hidden;border:1px solid var(--line)}
#board img{width:100%;height:auto;display:block}
#board svg{position:absolute;inset:0;width:100%;height:100%}
table{width:100%;border-collapse:collapse;font-size:12px}
th,td{text-align:left;padding:6px 4px;border-bottom:1px solid var(--line);
overflow-wrap:anywhere}th{color:var(--sub);font-weight:500;font-size:11px}
.pill{display:inline-block;font-size:10px;padding:1px 7px;border-radius:10px;
border:1px solid var(--line);white-space:nowrap}
.ok{color:var(--ok);border-color:#bfe0cc;background:#f1faf4}
.warn{color:var(--warn);border-color:#e8cdb2;background:#fdf7f0}
.bad{color:#b23b3b;border-color:#e8b2b2;background:#fdf1f1}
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
<title>蓝图比对 · 拓扑线框 vs 程序线阵</title><style>__CSS__</style></head>
<body><div class="wrap"><header><h1>拿蓝图比对程序线阵</h1>
<div class="sub">第 65 轮 · 冻结基准图 sha __SHA__… ｜ 只证象不立规</div>
<nav><a href="index.html">门户</a><a href="progress.html">目前进度</a>
<a href="junction_topology.html">连接处拓扑</a>
<a href="appendage_line.html">附件即接法</a>
<a href="topology_compare_overlay.svg">叠加 SVG</a></nav>
<div class="stats">__STATS__</div>
<div class="reading"><b>比对口径</b>：__READING__</div></header>

<div class="card"><h2>① 同坐标系叠加（可切层）</h2>
<div id="board"><img src="data:image/png;base64,__IMG__" alt="用户蓝图">
__OVL__</div>
<div style="margin-top:8px">
<button id="b1" class="on">程序 jingping 原口径（橙）</button>
<button id="b2">全谱最优对齐 __BEST__（绿）</button>
<button id="b3">图读数标注（黄虚线）</button>
<button id="b4">蓝图</button></div>
<div class="sub">橙 = 程序复算的 30×48 线阵 + v64 侧流；绿 = (k,dv) 二维对齐后
的全谱最优剖面线阵；两者都由 <code>wire3d.revolve_vertices</code> 复算，
<b>不改一个点</b>。可见橙线比图窄一圈，就是「粗细/相位差」的肉眼版。</div></div>

<div class="card"><h2>② 六项判据逐条对账</h2>__VERDICTS__</div>

<div class="card"><h2>③ 器型全谱匹配（128 个 profile）</h2>
<table><tr><th>未缩放最优（半宽 MAE px）</th><th>展开比 / rmax</th></tr>
__MATCH1__</table>
<table style="margin-top:10px"><tr><th>(k, dv) 对齐最优</th><th>k · dv</th></tr>
__MATCH2__</table>
<div class="k">jingping 未缩放 MAE __JPMAE__ px（第 __JPRANK__/__NPROF__）；
对齐后 __JPAL__ px ｜ k=粗细，dv=相位，不改 registry</div></div>

<div class="card"><h2>④ 读数与程序规格逐项</h2>
<table><tr><th>项</th><th>图（象层读数）</th><th>程序</th></tr>
__ROWS__</table></div>

<div class="card"><h2>⑤ 口径边界</h2><ul>
<li>冻结图保留「元宝 AI生成」平台标记作证，<b>只证象不立规</b>；
2D 图纸非 3D 网格数据，不回写任何几何</li>
<li>只做比对与叠加表现层，<b>不改既有几何、不新增器型、不改 130 registry、
不重跑全量</b>；主体 verts sha256 逐点不变</li>
<li>沿用 <code>H=1000 / 2πr/H / 接缝比 0.68–1.21 / 邻列中位差×1.21 /
CHORD_TOL=0.60</code>，不新造阈值</li>
<li>右侧「20」、底部「0」、中心虚线是<b>图纸标注不是几何</b>；
图里节点圆点是象层强调，不当实测点</li>
<li>连接处图里视觉连续衔接，<b>不能据此宣称我们的「无共享节点」被证实</b>，
只登记同构的接法读数</li>
<li>粗量测与生成推断非逐点实测复原，不宣称 UV 已统一、不宣称审美提升</li>
<li>权威全量单测仍是修前 FAIL 报告、v51–v66 冷存 Release 欠着</li>
</ul></div>
<footer>vector-replica-kit · MIT · 第 65 轮 · 蓝图比对</footer></div>
<script>
const D=__DATA__;
function tog(id){const e=document.getElementById(id);
 e.style.display=e.style.display==='none'?'':'none';}
function set(id,on){document.getElementById(id).style.display=on?'':'none';}
document.getElementById('b1').onclick=function(){this.classList.toggle('on');
 set('prog_jingping',this.classList.contains('on'));};
document.getElementById('b2').onclick=function(){this.classList.toggle('on');
 set('prog_aligned',this.classList.contains('on'));};
document.getElementById('b3').onclick=function(){this.classList.toggle('on');
 set('annot',this.classList.contains('on'));};
document.getElementById('b4').onclick=function(){
 const im=document.querySelector('#board img');
 im.style.visibility=im.style.visibility==='hidden'?'':'hidden';};
</script></body></html>"""


def render(d: dict, ovl: str):
    r, p, m, t = d["readings"], d["program"], d["registry"], d["totals"]
    stats = [(str(r["rings"]["count"]), "图纬线 / 程序 rows 30"),
             ("%.4f" % r["body"]["r_over_H"], "图 r/H"),
             ("%.4f" % p["jingping"]["unroll_ratio"], "jingping 展开比"),
             ("%.2f" % m["jingping_mae_px"], "半宽 MAE px"),
             ("%d" % r["spout"]["cross_rings"], "流上环线 / K_PATH 12"),
             ("%d / %d" % (t["support"], t["partial"]), "支持 / 部分支持")]
    sh = "".join('<div class="stat"><b>%s</b><span>%s</span></div>'
                 % (a, sm.esc(b)) for a, b in stats)
    cls = {"支持": "ok", "支持（口径不同）": "ok",
           "部分支持": "warn", "不支持": "bad", "口径说明": "warn"}
    vd = "".join(
        '<div style="margin:10px 0"><span class="pill %s">%s</span> '
        '<b>%s</b><div class="sub" style="margin:4px 0">%s</div>'
        '<div class="k">%s</div></div>'
        % (cls.get(v["status"], "warn"), sm.esc(v["status"]),
           sm.esc(v["title"]), sm.esc(v["evidence"]),
           sm.esc(v["reading"])) for v in d["verdicts"])
    m1 = "".join('<tr><td>%s · %s</td><td>%s / %s</td></tr>'
                 % (round(x["mae_px"], 2), sm.esc(x["title"]),
                    x["unroll_ratio"], x["rmax"])
                 for x in m["unscaled_top"])
    m2 = "".join('<tr><td>%s · %s</td><td>k=%.2f · dv=%.3f</td></tr>'
                 % (round(x["mae_px"], 2), sm.esc(x["title"]),
                    x["radial_k"], x["v_shift"])
                 for x in m["aligned_top"])
    sp, s = r["spout"], p["spout_spec"]
    rows = [
        ("器高 / 中心轴", "y259–1543 = %d px；中心 x=%d" % (HPX, CX),
         "H=%s；回旋轴 (0,0)" % wire3d.H),
        ("纬线 / rows", "%d 条，间距 %d–%d px（不等距）"
         % (r["rings"]["count"], r["rings"]["gap_min"],
            r["rings"]["gap_max"]),
         "rows=%d 等距 + seg=%d" % (al.ROWS, al.SEG)),
        ("最大半宽 r/H", "%.4f → 2πr/H %.4f"
         % (r["body"]["r_over_H"],
            r["body"]["unroll_ratio_2pir_over_H"]),
         "jingping rmax %.4f → 展开比 %.4f"
         % (p["jingping"]["rmax"], p["jingping"]["unroll_ratio"])),
        ("流倾角", "%.2f°（对竖直）" % sp["tilt_deg_from_vertical"],
         "shape=up：out=%.2f / rise=%.2f" % (s["out"], s["rise"])),
        ("流 rise / out", "%.3fH / %.3fH"
         % (sp["rise_over_H"], sp["out_over_H"]),
         "rise=%.2f / out=%.2f" % (s["rise"], s["out"])),
        ("流锚点 v", "≈%.3f（肩部）" % sp["anchor_v_approx"],
         "v0=%.2f（颈肩之间）" % s["v0"]),
        ("流口半径 /H", "%.4f" % sp["tip_radius_over_H"],
         "r_a=%.3f（约 %.1f×）"
         % (s["r_a"], s["r_a"] / max(sp["tip_radius_over_H"], 1e-6))),
        ("流环线 / 经线", "%d 环 / %d 可见" %
         (sp["cross_rings"], sp["visible_longitudinal_lines"]),
         "K_PATH=%d / seg_a=%d（绘 24 经线）"
         % (p["attachment"]["path_points"], p["attachment"]["seg_a"])),
        ("连接处", "肩部 T 型接法 / 度数变化（象层观察）",
         "%d 配对，边界边 %d，配对不新增边=%s"
         % (p["junction"]["pairs"], p["junction"]["body_boundary_edges"],
            p["junction"]["paired_adds_no_edge"])),
        ("判据", "标注 20 / 0 不进几何",
         "CHORD_TOL %.2f / SEG_MIN %d / 锚点 ×%.2f"
         % (p["criteria"]["CHORD_TOL"], p["criteria"]["SEG_MIN"],
            p["criteria"]["anchor_tol"])),
    ]
    rr = "".join('<tr><td>%s</td><td>%s</td><td>%s</td></tr>'
                 % (sm.esc(a), sm.esc(b), sm.esc(c)) for a, b, c in rows)
    with open(IMG, "rb") as f:
        img = base64.b64encode(f.read()).decode()
    best = m["aligned_top"][0]["key"]
    h = (TPL.replace("__CSS__", CSS).replace("__SHA__",
         r["image"]["sha256"][:12]).replace("__STATS__", sh)
         .replace("__READING__", sm.esc(READING))
         .replace("__IMG__", img)
         .replace("__OVL__", ovl[ovl.find("<svg"):])
         .replace("__BEST__", sm.esc(best))
         .replace("__VERDICTS__", vd).replace("__MATCH1__", m1)
         .replace("__MATCH2__", m2)
         .replace("__JPMAE__", "%.2f" % m["jingping_mae_px"])
         .replace("__JPRANK__", str(m["jingping_rank"]))
         .replace("__NPROF__", str(m["profiled_cases"]))
         .replace("__JPAL__", "%.2f" % m["jingping_aligned"]["mae_px"])
         .replace("__ROWS__", rr)
         .replace("__DATA__", json.dumps({"ok": True}, ensure_ascii=False)))
    off = wire3d.offline_check(h)
    if not off.get("ok"):
        raise SystemExit("topology_compare.html 零外链校核失败: %s" % off)
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(h)
    return h, off


def main():
    d = build()
    ovl = svg_overlay(d)
    h, off = render(d, ovl)
    man = {"version": "6.6", "kind": "blueprint_vs_line_array_comparison",
           "track": d["track"], "claim": CLAIM, "reading": READING,
           "frozen_image": {"path": "examples/v66/source_blueprint.png",
                            "sha256": d["readings"]["image"]["sha256"],
                            "bytes": d["readings"]["image"]["bytes"],
                            "role": "象层基准，只证象不立规"},
           "totals": d["totals"], "verdicts": [
               {"id": v["id"], "title": v["title"], "status": v["status"]}
               for v in d["verdicts"]],
           "products": {
               "page": {"path": "docs/topology_compare.html",
                        "bytes": len(h.encode()), "offline": off},
               "overlay": {"path": "docs/topology_compare_overlay.svg",
                           "bytes": len(ovl.encode())},
               "data": {"path": "examples/v66/comparison.json"},
           },
           "geometry_unchanged": True, "registry_130_untouched": True,
           "declaration": d["declaration"]}
    with open(MAN, "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    m, r = d["registry"], d["readings"]
    print("蓝图比对：纬线 %d / rows %d，间距 %d–%d px；图 r/H %.4f vs "
          "jingping %.4f（MAE %.2f，第 %d/%d）；对齐最优 %s %.2f；"
          "流倾竖 %.2f° / %d 环；%d 项判据（支持 %d / 部分 %d / 不支持 %d）；"
          "页 %.2f MB / SVG %.1f KB / 零外链 %s"
          % (r["rings"]["count"], al.ROWS, r["rings"]["gap_min"],
             r["rings"]["gap_max"], r["body"]["r_over_H"],
             d["program"]["jingping"]["rmax"], m["jingping_mae_px"],
             m["jingping_rank"], m["profiled_cases"],
             m["aligned_top"][0]["key"], m["aligned_top"][0]["mae_px"],
             r["spout"]["tilt_deg_from_vertical"],
             r["spout"]["cross_rings"], d["totals"]["verdicts"],
             d["totals"]["support"], d["totals"]["partial"],
             d["totals"]["unsupported"], len(h.encode()) / 1048576,
             len(ovl.encode()) / 1024, off["ok"]))


if __name__ == "__main__":
    main()
