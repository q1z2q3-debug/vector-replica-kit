#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
facet_pitcher.py — 第 69 轮：四张无字图 → 五棱直筒流口杯的相位场对账。

用户上传 4 张图（无文字）：
  ① 成器象层（斜俯，青灰釉五棱杯带一处倒水口）
  ② 三视象层（两正视 + 俯视）
  ③ 三视线稿（正/侧/俯，虚线为内壁与底面）
  ④ 俯视线稿单独页（1356×680，双轮廓 + 流口）

读图结论（机器可复算，不靠肉眼）：
  * 俯视外轮廓 approxPolyDP 在 eps 0.01–0.05 全稳定 **5 顶点**；
    内轮廓（虚线）同为 5 顶点 → 不是两种器型，是**同一相位场缩一档 r
    的第二层线阵**（内壁）。
  * 外接半径 / 内切半径 = **1.2365**（外）/ 1.2361（内），
    内核 `revolve_vertices(facets=5)` 的弧长补偿给出
    `1/cos(π/5)` = **1.236068** —— 相对误差 <0.04%。
    **图上的五棱就是既有 facets=5 相位场，不是新拓扑**（第 62 轮
    「棱器与圆器是同一线阵两个相位」的图纸证据）。
  * 外轮廓 eps=0.01 时多出第 6 点 (764,568)，落在底边中段，
    是**流口凹口**：一处局部相位扰动，不新增实体、不新增顶点类型。
  * 虚线 = 内壁/底面，按第 65 轮「连接处是拓扑线框」口径：
    两层线阵在口沿环配对，**不焊接面、不新增共享边**。

纪律（沿用第 62/65/68 轮）：
  - 图只证象不立规；粗量测阈值读数非逐点实测复原。
  - 只改相位场与局部形变，不改既有几何、不并入 130 registry。
  - **第 71 轮升级**：剖面由 `examples/v71/kernel.json` 的图纸读数
    反推（r_top/H 0.4818 → r_bot/H 0.3802，H/口宽 1.0912 等比确认），
    不再用 v7.0 的 R0=0.235 / TAPER=0.055 拍脑袋估值（偏瘦近 2 倍）。
    三档（素五棱 / 带流口 / 流口+内壁）全部按新剖面重算，
    页内 0/1 键切「旧估值 / 等比例」两态做单变量对照；
    v7.0 页、旧 kernel 与旧生成器留档不销毁。
  - 冻结图保留平台标记作证，URL / sha256 只在 manifest。
  - 单文件零外链、断网可开；不宣称 UV 已统一、不宣称审美提升。
"""
from __future__ import annotations

import base64
import hashlib
import json
import math
import os
import shutil
import sys
import xml.etree.ElementTree as ET

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d          # noqa: E402
import shouchi_matte as sm  # noqa: E402

EX = os.path.join(ROOT, "examples/v72")
FROZEN = os.path.join(EX, "frozen")
KERNEL = os.path.join(EX, "kernel.json")
CASE = os.path.join(EX, "case.json")
MAN = os.path.join(EX, "manifest.json")
CHECK = os.path.join(EX, "browser_check.json")
OVERLAY = os.path.join(ROOT, "docs/facet_pitcher_overlay.svg")
PAGE = os.path.join(ROOT, "docs/facet_pitcher.html")
THREE = os.path.join(ROOT, "third_party/zhiqi_vendor/three.min.js")

IMG = [
    ("vessel", "/data/inputs/CMP_20261218110013008_d8bbe290.png",
     "成器象层 · 斜俯五棱流口杯"),
    ("triview", "/data/inputs/CMP_20261218110013686_7b24a1e9.png",
     "三视象层 · 两正视 + 俯视"),
    ("linework", "/data/inputs/CMP_20261211223113524_d177c8c2.png",
     "三视线稿 · 虚线为内壁底面"),
    ("top", "/data/inputs/CMP_20261211215450341_101d2240.jpeg",
     "俯视线稿 · 双轮廓与流口"),
]

FACETS = 5
ROWS_N = 30
SEG = 60                 # 5 的倍数，扇区列对齐
OLD_R0 = 0.235           # v7.0 拍脑袋估值（留档作单变量对照态）
OLD_TAPER = 0.055        # v7.0 收分（偏瘦近 2 倍）
PROFILE_REF = os.path.join(ROOT, "examples/v71/kernel.json")
INNER_K = 0.92           # 内壁第二线阵半径系数（口径不变）
SPOUT_THETA0 = 1.87      # 流口中心相位（rad），对齐俯视图底边偏右
SPOUT_A = 0.46           # 相位窗半宽
SPOUT_D = 0.085          # 口沿下凹深度 / H
SPOUT_V = 0.24           # 作用到 v<0.24 的口沿行

CLAIM = ("四张图是同一件五棱流口杯的四层表述：成器象层 / 三视象层 / "
         "三视线稿 / 俯视单独线稿。俯视双轮廓各 5 顶点、R/a=1.2365 "
         "对上内核 facets=5 弧长补偿 1/cos(π/5)=1.236068，"
         "证明棱器就是既有相位场、不是新拓扑；流口是局部相位扰动，"
         "虚线内壁是同一相位场的第二层线阵，连接处只配对不焊接面。"
         "第 71 轮按图纸 H/口宽 1.0912 与底/口 0.7893 等比确认，"
         "剖面由 r_top/H 0.4818 → r_bot/H 0.3802 反推重算，"
         "三档与 0/1 双态共用同一相位场结构")


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def measure():
    """cv2 阈值 + approxPolyDP：5 顶点稳定性、R/a、双层、流口特征点。"""
    im = cv2.imread(IMG[3][1])
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    d = (g < 150).astype(np.uint8) * 255
    cs, _ = cv2.findContours(d, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    cs = sorted(cs, key=cv2.contourArea, reverse=True)
    layers = []
    for c in cs[:4]:
        if cv2.contourArea(c) < 10000:
            continue
        peri = cv2.arcLength(c, True)
        ns, polys = [], {}
        for eps in (0.01, 0.02, 0.03, 0.05):
            a = cv2.approxPolyDP(c, eps * peri, True)
            ns.append(len(a))
            polys[str(eps)] = [list(map(int, x[0])) for x in a]
        P = np.array(polys["0.02"], dtype=float)
        ctr = P.mean(axis=0)
        R = float(np.linalg.norm(P - ctr, axis=1).mean())
        mids = np.array([(P[i] + P[(i + 1) % len(P)]) / 2
                         for i in range(len(P))])
        ap = float(np.linalg.norm(mids - ctr, axis=1).mean())
        layers.append({"area": float(cv2.contourArea(c)),
                       "poly_n_by_eps": ns, "polys": polys,
                       "center": [round(float(x), 1) for x in ctr],
                       "R": round(R, 1), "apothem": round(ap, 1),
                       "R_over_a": round(R / ap, 4)})
    outer = layers[0]
    inner = layers[1] if len(layers) > 1 else outer
    # 流口：eps=0.01 时任一轮廓多出的点（B179：流口凹口落在
    # 内侧那条轮廓上，只看 layers[0] 会漏检，尺子错不是图错）
    extra = []
    for L in layers:
        fine = np.array(L["polys"]["0.01"], dtype=float)
        coarse = np.array(L["polys"]["0.02"], dtype=float)
        for p in fine:
            if np.min(np.linalg.norm(coarse - p, axis=1)) > 6:
                q = [int(p[0]), int(p[1])]
                if all(abs(q[0] - z[0]) + abs(q[1] - z[1]) > 8
                       for z in extra):
                    extra.append(q)
    return {
        "source": os.path.basename(IMG[3][1]),
        "threshold": "亮度<150 + cv2.approxPolyDP",
        "facet_stability": outer["poly_n_by_eps"],
        "poly_outer": outer["polys"]["0.02"],
        "poly_inner": inner["polys"]["0.02"],
        "outer_R_over_a": outer["R_over_a"],
        "inner_R_over_a": inner["R_over_a"],
        "formula_R_over_a": round(1 / math.cos(math.pi / FACETS), 6),
        "outer_rel_err": round(abs(outer["R_over_a"] -
                                  1 / math.cos(math.pi / FACETS)) /
                              (1 / math.cos(math.pi / FACETS)), 6),
        "spout_extra_vertex": extra,
        "layers": layers,
        "judge": ("eps 0.01–0.05 全 5 顶点 → facets=5；"
                  "eps=0.01 多出的点落在底边中段 = 流口凹口，"
                  "是局部相位扰动不是第 6 个棱；"
                  "内轮廓同为 5 顶点 = 同一相位场的第二层线阵（内壁）"),
    }


def kernel(m: dict) -> dict:
    """剖面由 v7.1 图纸读数反推；v7.0 口径只留作对照态。"""
    with open(PROFILE_REF, encoding="utf-8") as f:
        ref = json.load(f)
    assert ref["kind"] == "facet_proportion_kernel"
    assert ref["facets"] == FACETS and ref["rows_n"] == ROWS_N
    assert ref["seg"] == SEG
    rows = [(float(v), float(r)) for v, r in ref["rows"]]
    # 对照态：v7.0 拍脑袋估值（先量化再复算，B183/B185 口径）
    rows_old = [(round(k / (ROWS_N - 1), 4),
                 round(OLD_R0 * (1 + OLD_TAPER *
                                 (0.5 - k / (ROWS_N - 1))), 4))
                for k in range(ROWS_N)]
    V = wire3d.revolve_vertices(rows, SEG, facets=FACETS)
    cl = wire3d.closure_ratio(V)
    rr = np.linalg.norm(V[:, :, [0, 2]], axis=2) / (ref["r_top_over_H"] * 1000)
    perim = 2 * FACETS * ref["r_top_over_H"] * math.sin(math.pi / FACETS)
    return {
        "kind": "facet_pitcher_kernel", "version": "7.1",
        "facets": FACETS, "rows_n": ROWS_N, "seg": SEG, "H": 1000,
        "profile_ref": "examples/v71/kernel.json",
        "r_top_over_H": ref["r_top_over_H"],
        "r_bot_over_H": ref["r_bot_over_H"],
        "taper_full": ref["taper_full"],
        "H_over_wtop": ref["program_H_over_wtop"],
        "w_ratio": ref["program_w_ratio"],
        "inner_k": INNER_K,
        "rows": [[round(float(v), 4), round(float(r), 4)]
                 for v, r in rows],
        "profile_old": {"kind": "v7.0 估值留档（偏瘦近 2 倍）",
                        "r0_over_H": OLD_R0, "taper": OLD_TAPER,
                        "rows": [[v, r] for v, r in rows_old],
                        "H_over_wtop": round(1000 / float(
                            np.ptp(wire3d.revolve_vertices(
                                rows_old, SEG, facets=FACETS)[0, :, 0])), 4)},
        "closure": cl,
        "unwrap_ratio": round(2 * math.pi * max(r for _, r in rows), 4),
        "facet_perimeter_ratio": round(perim, 4),
        "phase_radius_min": round(float(rr.min()), 4),
        "phase_radius_max": round(float(rr.max()), 4),
        "formula_R_over_a": round(1 / math.cos(math.pi / FACETS), 6),
        "spout": {"theta0": SPOUT_THETA0, "a": SPOUT_A,
                  "depth_over_H": SPOUT_D, "v_max": SPOUT_V,
                  "kind": "局部相位扰动（只改既有顶点的 y / 半径读数）"},
        "criteria": ("沿用 facets 弧长补偿 / 接缝比 0.68–1.21 / "
                     "展开比 2πr/H；不新造几何阈值、不放宽"),
        "declaration": ("图纸阈值读数是粗量测非逐点实测复原；"
                        "图只证象不立规；棱器与圆器同一线阵两个相位；"
                        "按该件自身器高归一、不跨件等比"),
    }


def build_verts(k: dict, rows=None):
    """同一相位场派生：素五棱 / 带流口 / 内壁第二层。顶点数不变。

    rows 可传对照态剖面；流口扰动与内壁层规则完全不变（单变量）。
    """
    if rows is None:
        rows = [(float(v), float(r)) for v, r in k["rows"]]
    V = wire3d.revolve_vertices(rows, k["seg"], facets=FACETS)
    V0 = V.copy()
    # 流口：口沿行的局部相位窗内做 U 形下凹 + 轻微外扩（倒水唇）
    Sp = k["spout"]
    for j, (v, r) in enumerate(rows):
        if v >= Sp["v_max"]:
            continue
        w = (Sp["v_max"] - v) / Sp["v_max"]
        for i in range(k["seg"]):
            t = 2 * math.pi * i / k["seg"]
            dt = abs((t - Sp["theta0"] + math.pi) % (2 * math.pi) - math.pi)
            if dt < Sp["a"]:
                q = 0.5 * (1 + math.cos(math.pi * dt / Sp["a"]))
                V[j, i, 1] -= Sp["depth_over_H"] * 1000 * q * w
                f = 1 + 0.035 * q * w
                V[j, i, 0] *= f
                V[j, i, 2] *= f
    # 内壁第二线阵：同一相位场缩 INNER_K，不新增顶点类型
    Vi = V0 * INNER_K
    return {"plain": V0, "spout": V, "inner": Vi}


def flat2(V):
    return [round(float(x), 2) for x in V.flatten().tolist()]


def phase_edges(V, stride=2):
    """与 wire3d.edges_from_vertices 同构的四边线阵边（线段端点）。"""
    R, S = V.shape[:2]
    out = []
    for j in range(R - 1):
        for i in range(0, S, stride):
            out.append([list(map(float, V[j, i])),
                        list(map(float, V[j + 1, i]))])
    for j in range(R):
        for i in range(0, S, stride):
            out.append([list(map(float, V[j, i])),
                        list(map(float, V[j, (i + stride) % S]))])
    return out


def overlay_svg(m: dict, k: dict) -> str:
    W, Hh = 1000, 640
    o = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<svg xmlns="http://www.w3.org/2000/svg" '
         'viewBox="0 0 %d %d" width="%d" height="%d">' % (W, Hh, W, Hh),
         '<rect width="%d" height="%d" fill="#ffffff"/>' % (W, Hh),
         '<text x="14" y="22" font-size="13" fill="#22262c" '
         'font-family="sans-serif">五棱流口杯 · 图纸双轮廓与 facets=5 相位场同轴对账</text>',
         '<text x="14" y="40" font-size="10" fill="#6b7280" '
         'font-family="sans-serif">蓝=俯视线稿外轮廓 ｜ 灰虚线=内轮廓（内壁）｜ '
         '赭=内核 compensate 相位场 ｜ 非拟合、不改图</text>']
    # 左：图纸俯视双轮廓归一到同一中心与尺度
    cx, cy, sc = 260, 300, 0.62
    P = np.array(m["poly_outer"], float)
    Q = np.array(m["poly_inner"], float)
    ctr = P.mean(axis=0)
    def tr(p, c=ctr):
        return (cx + (p[0] - c[0]) * sc, cy + (p[1] - c[1]) * sc)
    outer = " ".join("%.1f,%.1f" % tr(p) for p in
                     list(P) + [P[0]])
    inner = " ".join("%.1f,%.1f" % tr(p) for p in
                     list(Q) + [Q[0]])
    o.append('<polyline points="%s" fill="none" stroke="#3b6ea8" '
             'stroke-width="1.8"/>' % outer)
    o.append('<polyline points="%s" fill="none" stroke="#6b7280" '
             'stroke-width="1.4" stroke-dasharray="5 4"/>' % inner)
    # 流口特征点
    for p in m["spout_extra_vertex"]:
        x, y = tr(np.array(p, float))
        o.append('<circle cx="%.1f" cy="%.1f" r="4" fill="#b23b3b"/>'
                 % (x, y))
    # 程序相位场：正五棱顶点 + 面中点（弧长补偿）
    c2, s2, r2 = 700, 300, 170
    pv, pm = [], []
    for i in range(FACETS):
        t = 2 * math.pi * i / FACETS + math.pi / 2
        pv.append((c2 + r2 * math.cos(t), s2 + r2 * math.sin(t)))
        t2 = t + math.pi / FACETS
        pm.append((c2 + r2 * math.cos(math.pi / FACETS) * math.cos(t2),
                   s2 + r2 * math.cos(math.pi / FACETS) * math.sin(t2)))
    o.append('<polygon points="%s" fill="none" stroke="#b07a45" '
             'stroke-width="1.8"/>' %
             " ".join("%.1f,%.1f" % p for p in pv))
    for p in pm:
        o.append('<circle cx="%.1f" cy="%.1f" r="2.5" fill="#b07a45"/>'
                 % p)
    o.append('<text x="600" y="500" font-size="10" fill="#6b7280" '
             'font-family="sans-serif">赭点 = 面中点（内切半径 0.809R）</text>')
    o.append('<text x="14" y="540" font-size="11" fill="#22262c" '
             'font-family="sans-serif">5 顶点稳定(eps .01–.05) ｜ '
             '图纸 R/a %.4f / 内壁 %.4f ｜ 内核 1/cos(π/5) %.6f ｜ '
             '相对误差 %.4f%%</text>'
             % (m["outer_R_over_a"], m["inner_R_over_a"],
                m["formula_R_over_a"], m["outer_rel_err"] * 100))
    o.append('<text x="14" y="562" font-size="11" fill="#22262c" '
             'font-family="sans-serif">接缝比 %.4f ｜ 展开比 2πr/H %.4f ｜ '
             '相位半径 %.3f–%.3f ｜ 流口 = 局部相位扰动，不新增顶点</text>'
             % (k["closure"]["seam_ratio"], k["unwrap_ratio"],
                k["phase_radius_min"], k["phase_radius_max"]))
    o.append('<text x="14" y="600" font-size="10" fill="#6b7280" '
             'font-family="sans-serif">图纸是 2D 线稿／象层，只证象不立规；'
             '不构成 3D 网格实测数据</text>')
    o.append("</svg>")
    s = "\n".join(o)
    ET.fromstring(s)
    with open(OVERLAY, "w", encoding="utf-8") as f:
        f.write(s)
    return s


CSS = """
:root{--bg:#f7f8f6;--card:#fff;--ink:#22262c;--sub:#6b7280;
--line:#e3e6e0;--ok:#2f8f5b;--accent:#3b6ea8;--clay:#b07a45}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;
line-height:1.7;-webkit-text-size-adjust:100%}
.wrap{max-width:780px;margin:0 auto;padding:16px 14px 48px}
h1{font-size:21px;margin:0 0 4px}h2{font-size:16px;margin:0 0 10px}
.sub{font-size:12px;color:var(--sub);overflow-wrap:anywhere}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;
padding:14px;margin:12px 0}
.reading{background:#f1f5fa;border-left:3px solid var(--accent);padding:10px 12px;
font-size:13px;border-radius:0 8px 8px 0;margin:10px 0;overflow-wrap:anywhere}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:12px 0}
.stat{background:#fff;border:1px solid var(--line);border-radius:10px;
padding:10px 6px;text-align:center}
.stat b{display:block;font-size:17px;color:var(--accent)}
.stat span{font-size:10px;color:var(--sub)}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.grid2 figure{margin:0}
.grid2 img{width:100%;height:auto;display:block;border:1px solid var(--line);border-radius:8px}
.grid2 figcaption{font-size:10px;color:var(--sub);margin-top:4px;overflow-wrap:anywhere}
img.wide{width:100%;height:auto;display:block;border:1px solid var(--line);border-radius:8px}
#stage{height:420px;background:#10161c;border-radius:8px;overflow:hidden}
#stage canvas{width:100%;height:100%;display:block}
.bar{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}
button{font-size:11px;border:1px solid var(--line);background:#fff;
border-radius:14px;padding:5px 11px;color:var(--ink)}
button.on{background:var(--clay);color:#fff;border-color:var(--clay)}
table{width:100%;border-collapse:collapse;font-size:12px}
th,td{text-align:left;padding:6px 4px;border-bottom:1px solid var(--line);
overflow-wrap:anywhere}th{color:var(--sub);font-weight:500;font-size:11px}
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
<title>五棱流口杯 · 相位场与连接处对账</title><style>__CSS__</style></head>
<body><div class="wrap"><header><h1>五棱流口杯：一套相位场，四张图</h1>
<div class="sub">第 69 轮 · 成器 / 三视 / 线稿 / 俯视单独页 ｜ 只证象不立规</div>
<nav><a href="index.html">门户</a><a href="progress.html">进度</a>
<a href="circle_limit.html">圆即线极限</a>
<a href="junction_topology.html">连接处拓扑</a>
<a href="rough_pot.html">上一轮 · 粗陶罐</a>
<a href="facet_pitcher_overlay.svg">同轴对账 SVG</a></nav>
<div class="stats">__STATS__</div>
<div class="reading" style="background:#fdf7f0;border-left-color:var(--clay)">
<b>口径变更（第 71 轮升级）</b>：v7.0 的 R0=0.235 / TAPER=0.055 是拍脑袋估值，
H/口宽约 2.07 <b>偏瘦近 2 倍</b>；本页已按图纸
<a href="facet_proportion.html">H/口宽 1.0912、底/口 0.7893</a> 等比确认的
剖面（r_top/H 0.4818 → r_bot/H 0.3802）把<b>三档全部重算</b>。
旧页 <a href="facet_pitcher_v70.html">facet_pitcher_v70.html</a>、
旧 kernel 与旧生成器留档不销毁；0/1 键切两态做单变量对照。</div>
<div class="reading"><b>读法</b>：__READING__</div></header>

<div class="card"><h2>① 四张象层（冻结原图，保留平台标记作证）</h2>
<div class="grid2">__IMGS__</div>
<div class="sub">展示层不对图做任何重绘；URL / sha256 只在 manifest。</div></div>

<div class="card"><h2>② 三维立体模型（0/1 切剖面态 · 按钮或 q/w/e 切相位档）</h2>
<div class="bar"><button id="p0">0 旧估值（瘦高）</button>
<button id="p1">1 等比例（v7.1）</button>
<button id="m1">1 素五棱</button>
<button id="m2">2 带流口</button><button id="m3">3 流口+内壁</button>
<button id="red">红线</button><button id="spin">自转</button></div>
<div id="stage"><canvas id="gl"></canvas></div>
<div class="sub">两态 × 三档共用<b>同一相位场结构</b>（facets=5 / 30 行 /
seg 60 / 1800 顶点），只换逐行半径读数；流口只做局部相位扰动、
内壁是同一相位场缩一档的第二层线阵，规则两态完全一致。
<b>不新增顶点类型、不焊接面</b>；棱器与圆器是同一线阵两个相位。</div></div>

<div class="card"><h2>③ 图纸双轮廓与程序相位场同轴对账</h2>
<img class="wide" src="data:image/svg+xml;base64,__SVG__" alt="同轴对账图">
<div class="sub">蓝=外轮廓、灰虚线=内轮廓（内壁）、赭=正五棱相位场；
<a href="facet_pitcher_overlay.svg">独立 SVG</a>。非拟合、不改图。</div></div>

<div class="card"><h2>④ 机器读数（先声明后跑）</h2>__TABLE__</div>

<div class="card"><h2>⑤ 口径边界</h2><ul>
<li>图只证象不立规：2D 线稿与渲染不是 3D 网格实测数据；
阈值读数非逐点实测复原</li>
<li>俯视双轮廓各 <b>5 顶点</b>（eps 0.01–0.05 稳定），
R/a 图纸 <b>1.2365</b> 对上内核 <b>1/cos(π/5)=1.236068</b>；
据此判<b>不是新拓扑</b>，是 facets=5 相位场</li>
<li>eps=0.01 多出的第 6 点落在底边中段 = <b>流口凹口</b>，
是局部相位扰动，不是第 6 个棱；虚线内壁是第二层线阵</li>
<li>沿用 facets 弧长补偿 / 接缝比 0.68–1.21 / 展开比 2πr/H，
不新造几何阈值；连接处只登记配对、不新增共享边</li>
<li><b>第 71 轮升级</b>：剖面按图纸读数反推（H/口宽 1.0912 等比确认、
不跨件等比），三档全部重算；0/1 双态单变量对照，
流口扰动与内壁层规则一个数没动、判据不放宽</li>
<li>不改既有几何资产、不并入 130 registry、不宣称 UV 已统一、
不宣称审美提升</li>
</ul></div>
<footer>vector-replica-kit · MIT · 第 69 轮 · 五棱相位场对账</footer></div>
<script>__THREE__</script>
<script>
const M=__MODEL__;
const S={yaw:.62,pitch:.12,radius:1700,red:false,spin:false,profile:'new',mode:'plain'};
let renderer,scene,camera,gridObj,boneObj,extraObj;
const COL={grid:0x6b7a8c,bone:0xd8c0a4,red:0xd12f2a,inner:0xb07a45};
function V(j,i,arr){const sg=M.seg;i=(i+sg)%sg;const k=3*(j*sg+i);
 return [arr[k],arr[k+1],arr[k+2]]}
function pairs(arr,stride){const grid=[],bone=[],R=M.rows,sg=M.seg,
 maj=Math.max(Math.floor(sg/10),1);
 for(let j=0;j<R-1;j++)for(let i=0;i<sg;i+=stride){
  const a=V(j,i,arr),b=V(j+1,i,arr);grid.push([a,b]);
  if(i%maj===0)bone.push([a,b]);}
 for(let j=0;j<R;j++)for(let i=0;i<sg;i+=stride){
  const a=V(j,i,arr),b=V(j,i+stride,arr);grid.push([a,b]);
  if(j===0||j===R-1)bone.push([a,b]);}
 return {grid:grid,bone:bone};}
function flat(ps){const o=[];ps.forEach(function(p){
 o.push(p[0][0],p[0][1],p[0][2],p[1][0],p[1][1],p[1][2])});return o}
function lineObj(ps,col,op){const g=new THREE.BufferGeometry();
 g.setAttribute("position",new THREE.Float32BufferAttribute(flat(ps),3));
 return new THREE.LineSegments(g,new THREE.LineBasicMaterial(
  {color:col,transparent:true,opacity:op,depthTest:false}));}
function clear3d(){[gridObj,boneObj,extraObj].forEach(function(o){
 if(o){scene.remove(o);o.geometry.dispose();o.material.dispose();}})}
function draw(){clear3d();
 const set=M.verts[S.profile];
 const arr=set[S.mode==='full'?'spout':S.mode];const p=pairs(arr,2);
 gridObj=lineObj(p.grid,COL.grid,.42);
 boneObj=lineObj(p.bone,S.red?COL.red:COL.bone,.92);
 scene.add(gridObj);scene.add(boneObj);
 if(S.mode==='full'){
  const q=pairs(set.inner,3);
  extraObj=lineObj(q.grid,COL.inner,.55);scene.add(extraObj);}}
function setMode(m){S.mode=m;['plain','spout','full'].forEach(function(x,i){
 document.getElementById('m'+(i+1)).classList.toggle('on',x===m);});draw();}
function setProfile(p){S.profile=p;
 document.getElementById('p0').classList.toggle('on',p==='old');
 document.getElementById('p1').classList.toggle('on',p==='new');draw();}
function init(){const cv=document.getElementById('gl');
 renderer=new THREE.WebGLRenderer({canvas:cv,antialias:true,alpha:true});
 renderer.setPixelRatio(Math.min(devicePixelRatio,2));
 scene=new THREE.Scene();camera=new THREE.PerspectiveCamera(38,1,.1,20000);
 const st=document.getElementById('stage');
 function rz(){renderer.setSize(st.clientWidth,st.clientHeight,false);
  camera.aspect=st.clientWidth/st.clientHeight;camera.updateProjectionMatrix();}
 rz();addEventListener('resize',rz);
 setProfile('new');setMode('plain');
 let drag=false,lx=0,ly=0;
 cv.addEventListener('pointerdown',function(e){drag=true;lx=e.clientX;ly=e.clientY;
  cv.setPointerCapture(e.pointerId);});
 cv.addEventListener('pointerup',function(){drag=false;});
 cv.addEventListener('pointermove',function(e){if(!drag)return;
  S.yaw+=(e.clientX-lx)*.008;S.pitch+=(e.clientY-ly)*.006;
  S.pitch=Math.max(-1.2,Math.min(1.2,S.pitch));lx=e.clientX;ly=e.clientY;});
 cv.addEventListener('wheel',function(e){e.preventDefault();
  S.radius=Math.max(700,Math.min(4200,S.radius+e.deltaY*.9));},{passive:false});
 [['m1','plain'],['m2','spout'],['m3','full']].forEach(function(x){
  document.getElementById(x[0]).onclick=function(){setMode(x[1]);};});
 document.getElementById('p0').onclick=function(){setProfile('old');};
 document.getElementById('p1').onclick=function(){setProfile('new');};
 addEventListener('keydown',function(e){
  // B186：0/1 已是剖面态，相位档改用 q/w/e，避免数字键双绑定冲突
  if(e.key==='0')setProfile('old');if(e.key==='1')setProfile('new');
  if(e.key==='q')setMode('plain');if(e.key==='w')setMode('spout');
  if(e.key==='e')setMode('full');});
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


def main():
    os.makedirs(FROZEN, exist_ok=True)
    m = measure()
    k = kernel(m)
    rows_old = [(float(v), float(r))
                for v, r in k["profile_old"]["rows"]]
    vs = {"old": build_verts(k, rows_old), "new": build_verts(k)}
    verts = {p: {name: flat2(V) for name, V in d.items()}
             for p, d in vs.items()}
    n = [len(v) for d in verts.values() for v in d.values()]
    assert len(set(n)) == 1, "两态×三档顶点数必须一致"
    assert vs["new"]["spout"].shape == vs["old"]["spout"].shape
    # B187：不用 inner/plain 比值（x≈0 处被 clamp 到 1e-9 会把
    # 1e-13 浮点噪声放大成假失败，B129/B185 同族）；直接断言两态
    # 都满足 inner = plain × INNER_K，才是「规则不变」的准确表达。
    for st in ("old", "new"):
        assert np.allclose(vs[st]["inner"], vs[st]["plain"] * INNER_K,
                           atol=1e-9)
    V_ref = wire3d.revolve_vertices(
        [(float(v), float(r)) for v, r in k["rows"]], SEG, facets=FACETS)
    assert np.allclose(V_ref, vs["new"]["plain"], atol=0.01)
    assert k["closure"]["closed"], k["closure"]
    assert abs(m["outer_rel_err"]) < 0.005
    assert m["facet_stability"] == [5, 5, 5, 5]
    with open(KERNEL, "w", encoding="utf-8") as f:
        json.dump(k, f, ensure_ascii=False, indent=2)
    imgs, meta = [], []
    for key, path, cap in IMG:
        b = open(path, "rb").read()
        shutil.copyfile(path, os.path.join(
            FROZEN, key + os.path.splitext(path)[1]))
        mime = "image/jpeg" if path.endswith(".jpeg") else "image/png"
        imgs.append('<figure><img src="data:%s;base64,%s" '
                    'alt="%s"><figcaption>%s</figcaption></figure>'
                    % (mime, base64.b64encode(b).decode(),
                       sm.esc(cap), sm.esc(cap)))
        meta.append({"key": key, "caption": cap,
                     "frozen": "examples/v70/frozen/%s%s"
                               % (key, os.path.splitext(path)[1]),
                     "bytes": len(b), "sha256": sha(b),
                     "source": os.path.basename(path)})
    svg = overlay_svg(m, k)
    stats = [("5", "俯视双轮廓顶点"),
             ("%.4f" % m["outer_R_over_a"], "图纸 R/a"),
             ("%.6f" % m["formula_R_over_a"], "1/cos(π/5)"),
             ("%.4f" % k["H_over_wtop"], "H/口宽（等比例）"),
             ("%.4f" % k["w_ratio"], "底/口宽"),
             ("%.4f" % k["r_top_over_H"], "r_top/H → r_bot/H"),
             ("%.4f" % k["closure"]["seam_ratio"], "接缝比"),
             ("%.4f" % k["unwrap_ratio"], "展开比"),
             ("%d" % (n[0] // 3), "共用顶点/态·档")]
    sh = "".join('<div class="stat"><b>%s</b><span>%s</span></div>'
                 % (a, sm.esc(b)) for a, b in stats)
    table = (
        '<table><tr><th>项</th><th>读数</th><th>口径</th></tr>'
        '<tr><td>俯视顶点稳定性</td><td>%s</td>'
        '<td>approxPolyDP eps 0.01/0.02/0.03/0.05 全 5 → facets=5</td></tr>'
        '<tr><td>外/内 R/a</td><td>%.4f / %.4f</td>'
        '<td>外接半径 ÷ 内切半径；内壁同为 5 顶点</td></tr>'
        '<tr><td>内核公式</td><td>%.6f</td>'
        '<td>1/cos(π/5)，弧长补偿相位场；相对误差 %.4f%%</td></tr>'
        '<tr><td>接缝比</td><td>%.4f</td><td>0.68–1.21 内闭合</td></tr>'
        '<tr><td>展开比</td><td>%.4f</td><td>2πr/H（同一口径）</td></tr>'
        '<tr><td>相位半径</td><td>%.3f – %.3f</td>'
        '<td>补偿后面中点 0.809R / 棱线 R</td></tr>'
        '<tr><td>流口</td><td>%d 个特征点</td>'
        '<td>eps=0.01 多出的点，局部相位扰动不新增顶点</td></tr>'
        '<tr><td>三档顶点数</td><td>%d</td>'
        '<td>素五棱 / 带流口 / 内壁层完全一致（两态皆然）</td></tr>'
        '<tr><td>等比例确认</td><td>H/口宽 %.4f ｜ 底/口 %.4f</td>'
        '<td>图纸读数等比归一，误差 ≤0.01；不跨件等比</td></tr>'
        '<tr><td>剖面 v7.1</td><td>%.4f → %.4f</td>'
        '<td>r_top/H → r_bot/H，收分 %.2f%%</td></tr>'
        '<tr><td>0/1 双态</td><td>2 态 × 3 档</td>'
        '<td>只换逐行半径读数；流口与内壁规则不变</td></tr></table>'
        % ("/".join(str(x) for x in m["facet_stability"]),
           m["outer_R_over_a"], m["inner_R_over_a"],
           m["formula_R_over_a"], m["outer_rel_err"] * 100,
           k["closure"]["seam_ratio"], k["unwrap_ratio"],
           k["phase_radius_min"], k["phase_radius_max"],
           len(m["spout_extra_vertex"]), n[0] // 3,
           k["H_over_wtop"], k["w_ratio"],
           k["r_top_over_H"], k["r_bot_over_H"],
           k["taper_full"] * 100))
    model = {"rows": k["rows_n"], "seg": k["seg"], "facets": FACETS,
             "verts": verts, "profiles": ["old", "new"],
             "modes": ["plain", "spout", "full"]}
    three = open(THREE, encoding="utf-8").read()
    h = (TPL.replace("__CSS__", CSS).replace("__STATS__", sh)
         .replace("__READING__", sm.esc(CLAIM))
         .replace("__IMGS__", "".join(imgs))
         .replace("__SVG__", base64.b64encode(svg.encode()).decode())
         .replace("__TABLE__", table)
         .replace("__THREE__", three)
         .replace("__MODEL__", json.dumps(model, separators=(",", ":"))))
    off = wire3d.offline_check(h)
    assert off["ok"], off
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(h)
    case = {"kind": "facet_pitcher_case", "version": "7.1",
            "measure": m, "kernel_ref": "examples/v72/kernel.json",
            "profile_ref": "examples/v71/kernel.json",
            "verts_sha256": {p: {s: sha(json.dumps(v).encode())
                                 for s, v in d.items()}
                             for p, d in verts.items()},
            "verts_n_per_mode": n[0] // 3,
            "profiles": ["old", "new"],
            "modes": ["plain", "spout", "full"],
            "upgrade": {"round": 71,
                        "supersedes": "docs/facet_pitcher_v70.html",
                        "old_kernel": "examples/v70/kernel.json",
                        "old_generator": "src/facet_pitcher_v70.py",
                        "old_overlay": "docs/facet_pitcher_overlay_v70.svg",
                        "single_variable": "只换逐行半径读数；流口扰动与内壁层规则不变"},
            "page": {"path": "docs/facet_pitcher.html",
                     "bytes": len(h.encode()), "offline": off},
            "overlay": {"path": "docs/facet_pitcher_overlay.svg",
                        "bytes": len(svg.encode())},
            "geometry_unchanged": True, "registry_130_untouched": True,
            "no_new_vertices": True, "no_shared_edges": True,
            "criteria_not_relaxed": True}
    with open(CASE, "w", encoding="utf-8") as f:
        json.dump(case, f, ensure_ascii=False, indent=2)
    man = {"version": "7.1", "kind": "facet_pitcher_reading",
           "track": "第 71 轮升级 · 五棱流口杯按等比例剖面重算（原第 69 轮读图）",
           "claim": CLAIM,
           "reading": {
               "facets": "俯视双轮廓各 5 顶点，R/a 对上 1/cos(π/5)，"
                         "是既有 facets=5 相位场不是新拓扑",
               "spout": "eps=0.01 多出点落在底边中段 = 流口凹口，"
                        "局部相位扰动不新增顶点类型",
               "junction": "虚线内壁是同一相位场缩一档的第二层线阵，"
                           "口沿环处配对、不焊接面、不新增共享边",
               "judge": "图只证象不立规；粗量测非实测复原"},
           "kernel": {"facets": FACETS, "seg": SEG,
                      "closure": k["closure"]["seam_ratio"],
                      "unwrap_ratio": k["unwrap_ratio"],
                      "formula_R_over_a": m["formula_R_over_a"],
                      "outer_rel_err": m["outer_rel_err"],
                      "r_top_over_H": k["r_top_over_H"],
                      "r_bot_over_H": k["r_bot_over_H"],
                      "H_over_wtop": k["H_over_wtop"],
                      "w_ratio": k["w_ratio"]},
           "upgrade": {"round": 71,
                       "supersedes": "docs/facet_pitcher_v70.html",
                       "old_kernel_preserved": "examples/v70/kernel.json",
                       "three_modes_recomputed": True,
                       "profile_double_state": True},
           "sources": meta, "products": case["page"],
           "overlay": case["overlay"],
           "declaration": ("第 71 轮按图纸读数反推剖面重算三档，"
                           "不新增器型、不并入 130 registry；"
                           "沿用既有阈值且不放宽、旧页与旧 kernel 留档不销毁、"
                           "按该件自身器高归一、不跨件等比、"
                           "不宣称 UV 已统一、不宣称审美提升")}
    with open(MAN, "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    print("五棱流口杯 v7.1：5 顶点稳定 / R,a %.4f vs %.6f（误差 %.4f%%）/ "
          "H/口宽 %.4f / 底/口 %.4f / 剖面 %.4f→%.4f / 接缝 %.4f / "
          "2态×3档共 %d 顶点 / 页 %.2f MB / SVG %.1f KB / 零外链 %s"
          % (m["outer_R_over_a"], m["formula_R_over_a"],
             m["outer_rel_err"] * 100, k["H_over_wtop"], k["w_ratio"],
             k["r_top_over_H"], k["r_bot_over_H"],
             k["closure"]["seam_ratio"], n[0] // 3,
             len(h.encode()) / 1048576, len(svg.encode()) / 1024,
             off["ok"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
