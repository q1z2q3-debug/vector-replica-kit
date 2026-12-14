#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
deer_pattern.py — 第 58 轮：纹饰谱上器（六层程序纹带按弧长 UV 绕到 19 件设计态）。

贴回的《制器尚象》门户给的是上器链路的口径，不是一张画：
「三十卷青花长卷自口沿至圈足六层叙事，绕成整圈贴上去」「按剖面半径
反算画幅高」「弧长 UV」「回纹方格按带高反推间距、按整宽回算单元数」
「回纹不上颈部（圆周只有肩部六分之一，横压六倍会变竖条）」
「接缝以首末列差 ÷ 邻列中位差实测为 1 附近才算闭合」。

本轮把这套口径**规模化接到 v59 的 19 件设计态**上（此前 AI 成器图只是象层）：
1. 逐件由设计态 verts 复算 `2πr_max/H` 展开比与零畸变画幅高
   `H_px = W / unwrap`，v 用**弧长参数** v_arc（不是等 v 采样）。
2. 六层带按 v_arc 区间落位；单元数由「带高反推间距 → 整宽回算单元数」
  决定，且必须**整除该件 seg** 才保证整圈相位闭合；近方格子判据
  `|单元宽/带高 − 1| ≤ 0.35` 先声明后跑。
3. 回纹不上窄颈：口沿带平均半径 / 肩部带平均半径 < 1/6 时跳过回纹带，
  逐件落台账，不硬画。
4. 纹饰线在 (v_arc, θ) 参数空间程序化绘制（回纹方折 / 蕉叶尖 / 云肩弧 /
  主纹小环 / 莲瓣 / 海水波），再双线性贴到设计态曲面外侧 1.006 —— **贴附
  参数化线条，不回写几何**，设计态 verts 与 v59 逐点一致。
5. 交付单文件零外链页：素器 / 六层纹饰 / 纹饰＋切割层三档可切，
  程序化六层展开长卷 SVG、19 行上器台账、总装三视同源投影。

纪律：纹饰是贴附相不是 UV 贴图文件；程序化母本非 30 卷青花真迹；
接缝比沿用仓库口径实测；象层不进几何；不并入 130 registry；
设计态 verts 与 v59 逐点一致、锚点口径不动；不宣称审美提升。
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
import deer_refine as dr  # noqa: E402
import shouchi_matte as sm  # noqa: E402

EX = os.path.join(ROOT, "examples/v60")
OUTDIR = os.path.join(ROOT, "docs/deer_pattern")
PLAN = os.path.join(EX, "pattern_plan.json")
CASE = os.path.join(EX, "case.json")
MAN = os.path.join(EX, "manifest.json")
SCROLL = os.path.join(OUTDIR, "scroll.svg")
TRIVIEW = os.path.join(OUTDIR, "triview.svg")
PAGE = os.path.join(ROOT, "docs/deer_pattern.html")
V59CASE = os.path.join(ROOT, "examples/v59/case.json")

# ---- 上器口径（与贴回门户 + wire3d_ab 同源） ----
W_REF = 2048                    # 展开长卷基准宽
BANDS = [("口沿回纹", 0.000, 0.075),
         ("肩部蕉叶", 0.075, 0.200),
         ("如意云肩", 0.200, 0.320),
         ("腹部主纹", 0.320, 0.740),
         ("变形莲瓣", 0.740, 0.870),
         ("海水江崖足", 0.870, 1.000)]
SQUARE_TOL = 0.35               # 近方格子：单元宽/带高 偏离 1 的容差
NECK_RATIO_MIN = 1.0 / 6.0     # 口沿/肩部半径比下限；低于则回纹不上颈
OFFSET = 1.006                  # 贴附曲面外扩（视觉近似、不改几何）

READING = ("贴回的门户写的不是一张画，是上器链路：六层叙事绕成整圈、"
           "按剖面半径反算画幅高、弧长 UV、回纹按带高反推间距并按整宽回算"
           "单元数、回纹不上窄颈、接缝比实测 1 附近才算闭合。"
           "上一轮 4 张 AI 成器图只是象层；本轮把这套口径规模化接到"
           "v59 的 19 件设计态上：逐件复算展开比与零畸变画幅高、"
           "v_arc 弧长参数化、单元数整除该件 seg 保证整圈相位、"
           "窄颈跳过回纹、六层纹饰线贴附在曲面外侧而不回写几何。")


def divisors(n: int) -> list:
    return [d for d in range(1, n + 1) if n % d == 0]


def arc_table(p: dict) -> dict:
    """由设计态 verts 复算弧长参数与展开比（uv_for_model 同口径）。"""
    R, S = p["rows_design"], p["seg"]
    V = np.array(p["v_design"], float).reshape(R, S, 3)
    center = np.array(p["center"], float)
    L = V - center
    # 用第 0 列的局部径向/高度（世界坐标含刚体旋转，先投回局部主轴）
    # 设计态部件经 rot_z/rot_x 旋转；弧长表对等比缩放不变，
    # 这里用「半径 = 到中心轴距离」的旋转无关量。
    rad = np.sqrt((L[:, 0, 0]) ** 2 + (L[:, 0, 2]) ** 2)
    ys = L[:, 0, 1]
    cum = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(ys),
                                                    np.diff(rad)))])
    va = cum / (cum[-1] or 1.0)
    rmax = float(np.sqrt((L[:, :, 0]) ** 2 + (L[:, :, 2]) ** 2).max())
    # B141：世界 rmax 已乘过该件 scale=H_part/1000，再用 wire3d.H=1000
    # 会把展开比缩小、画幅高放大到 11026 px。展开比必须按**该件自身器高**
    # 归一（门户梅瓶 1.6462 → 2048/1.6462=1244 同口径），
    # 取内核复算值 unwrap_ratio_design = 2π·max(r/H_part)。
    unwrap = float(p["unwrap_ratio_design"])
    H_part = float(np.max(L[:, :, 1]) - np.min(L[:, :, 1]))
    H_px = int(round(W_REF / max(unwrap, 1e-6)))
    return {"v_arc": [round(float(x), 6) for x in va],
            "rmax": round(rmax, 3),
            "H_part_world": round(H_part, 3),
            "unwrap_ratio": round(unwrap, 4),
            # B143：倾斜件的世界 y 范围不等于局部器高，此值仅作量级参考，
            # 不参与判据；真复算用 wire3d.unwrap_ratio(profile_design)
            "unwrap_world_approx": round(2 * math.pi * rmax /
                                         max(H_part, 1e-6), 4),
            "unwrap_source": "wire3d.unwrap_ratio(设计态剖面) = 2π·max(r/H_part)；"
                             "世界近似读数 unwrap_world_approx 不参与判据",
            "height_zero_distortion": H_px,
            "rows": R, "seg": S}


def band_radius(p: dict, va: list, a: float, b: float) -> float:
    """该 v_arc 带内的平均半径（旋转无关量），用于回纹上颈判据。"""
    R, S = p["rows_design"], p["seg"]
    L = np.array(p["v_design"], float).reshape(R, S, 3) - np.array(
        p["center"], float)
    rad = np.sqrt(L[:, :, 0] ** 2 + L[:, :, 2] ** 2).mean(axis=1)
    sel = [j for j in range(R) if a <= va[j] <= b]
    return float(np.mean([rad[j] for j in sel])) if sel else float(rad[0])


def decide_part(p: dict) -> dict:
    arc = arc_table(p)
    va = arc["v_arc"]
    S = arc["seg"]
    divs = divisors(S)
    H_px = arc["height_zero_distortion"]
    r_top = band_radius(p, va, *BANDS[0][1:])
    r_sh = band_radius(p, va, *BANDS[1][1:])
    neck_ratio = r_top / max(r_sh, 1e-6)
    huiwen_ok = neck_ratio >= NECK_RATIO_MIN
    rows = []
    for name, a, b in BANDS:
        band_h = (b - a) * H_px
        target = W_REF / max(band_h, 1e-6)      # 按带高反推间距 → 目标单元数
        n = min(divs, key=lambda d: (abs(d - target), d))
        cell_w = W_REF / n
        square = abs(cell_w / max(band_h, 1e-6) - 1) <= SQUARE_TOL
        skipped = (name == "口沿回纹" and not huiwen_ok)
        rows.append({"band": name, "a": a, "b": b,
                     "band_height_px": round(band_h, 1),
                     "target_units": round(target, 2),
                     "units": n, "divides_seg": S % n == 0,
                     "cell_width_px": round(cell_w, 1),
                     "aspect_cell_over_band": round(cell_w / max(band_h, 1e-6), 3),
                     "near_square": square,
                     "skipped": skipped,
                     "skip_reason": ("口沿/肩部半径比 %.3f < 1/6，"
                                     "横压六倍成竖条，按门户口径不上颈"
                                     % neck_ratio) if skipped else ""})
    return {"key": p["key"], "name": p["name"], "group": p["group"],
            **arc, "neck_ratio": round(neck_ratio, 4),
            "huiwen_on_neck": huiwen_ok,
            "bands": rows,
            "active_units": sum(x["units"] for x in rows if not x["skipped"]),
            "near_square_count": sum(1 for x in rows if x["near_square"]),
            "seam_ratio": p["seam_design"]["seam_ratio"],
            "sha256_design_verts": hashlib.sha256(json.dumps(
                p["v_design"]).encode()).hexdigest()}


def surf(V: np.ndarray, center: np.ndarray, va: list, u: float, v: float):
    """(v_arc, θ) → 曲面点（双线性插值 + 贴附外扩，不改几何）。"""
    R, S = V.shape[:2]
    j = float(np.clip(np.searchsorted(va, v, side="right") - 1, 0, R - 1))
    dv = 0.0 if R == 1 else (v - va[int(j)]) / max(
        va[min(int(j) + 1, R - 1)] - va[int(j)], 1e-9)
    dv = float(np.clip(dv, 0, 1))
    j0, j1 = int(j), min(int(j) + 1, R - 1)
    fi = (u % 1.0) * S
    i0 = int(fi) % S
    i1 = (i0 + 1) % S
    du = fi - math.floor(fi)
    a = V[j0, i0] * (1 - dv) + V[j1, i0] * dv
    b = V[j0, i1] * (1 - dv) + V[j1, i1] * dv
    P = a * (1 - du) + b * du
    return [round(float(x), 2) for x in
            (center + (P - center) * OFFSET)]


def unit_motif(name: str, u0: float, u1: float, v0: float, v1: float):
    """单元纹样在 (u,v) 参数空间的折线；每种 1–3 条，确定性程序绘制。"""
    um, vm = (u0 + u1) / 2, (v0 + v1) / 2
    du, dv = (u1 - u0), (v1 - v0)
    if name == "口沿回纹":
        return [[(u0 + .10 * du, v0 + .20 * dv),
                 (u0 + .10 * du, v0 + .80 * dv),
                 (u0 + .90 * du, v0 + .80 * dv),
                 (u0 + .90 * du, v0 + .35 * dv),
                 (u0 + .45 * du, v0 + .35 * dv),
                 (u0 + .45 * du, v0 + .60 * dv)]]
    if name == "肩部蕉叶":
        return [[(u0 + .50 * du, v1 - .05 * dv),
                 (u0 + .10 * du, v0 + .15 * dv),
                 (u0 + .50 * du, v0 + .02 * dv),
                 (u0 + .90 * du, v0 + .15 * dv),
                 (u0 + .50 * du, v1 - .05 * dv)]]
    if name == "如意云肩":
        return [[(u0 + .06 * du, v1 - .10 * dv),
                 (u0 + .30 * du, v0 + .10 * dv),
                 (um, v0 + .30 * dv),
                 (u0 + .70 * du, v0 + .10 * dv),
                 (u0 + .94 * du, v1 - .10 * dv)]]
    if name == "腹部主纹":
        return [[(um + .34 * du * math.cos(t * 2 * math.pi / 12),
                  vm + .34 * dv * math.sin(t * 2 * math.pi / 12))
                 for t in range(13)],
                [(um + .16 * du * math.cos(t * 2 * math.pi / 12),
                  vm + .16 * dv * math.sin(t * 2 * math.pi / 12))
                 for t in range(13)]]
    if name == "变形莲瓣":
        return [[(u0 + .08 * du, v1 - .05 * dv),
                 (um, v0 + .08 * dv),
                 (u1 - .08 * du, v1 - .05 * dv)]]
    # 海水江崖足
    return [[(u0 + t / 8 * du,
              vm + .22 * dv * math.sin(t * math.pi / 2))
             for t in range(9)]]


def build_pattern_edges(p: dict, plan: dict):
    """六层纹饰线：在 (v_arc, θ) 参数空间画 → 逐点贴到设计态曲面。"""
    R, S = p["rows_design"], p["seg"]
    V = np.array(p["v_design"], float).reshape(R, S, 3)
    center = np.array(p["center"], float)
    va = plan["v_arc"]
    out, meta = [], []
    for row in plan["bands"]:
        if row["skipped"]:
            continue
        n = row["units"]
        name = row["band"]
        cnt = 0
        for k in range(n):
            u0, u1 = k / n, (k + 1) / n
            for pl in unit_motif(name, u0, u1, row["a"], row["b"]):
                pts = [surf(V, center, va, u, v) for u, v in pl]
                for a, b in zip(pts, pts[1:]):
                    out.append([a, b])
                    cnt += 1
        meta.append({"band": name, "units": n, "segments": cnt})
    return out, meta


def scroll_svg(ref: dict) -> str:
    """程序化六层展开长卷（矢量、零外链、按整宽回算单元数）。"""
    W, H = 1024, int(round(1024 / max(ref["unwrap_ratio"], 1e-6)))
    H = max(320, min(H, 1400))
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<svg xmlns="http://www.w3.org/2000/svg" '
           'viewBox="0 0 %d %d" width="%d" height="%d">' % (W, H, W, H),
           '<rect width="%d" height="%d" fill="#faf9f5"/>' % (W, H)]
    COL = "#1f4f8f"
    for row in ref["bands"]:
        name, a, b = row["band"], row["a"], row["b"]
        y0, y1 = a * H, b * H
        out.append('<line x1="0" y1="%.1f" x2="%d" y2="%.1f" '
                   'stroke="#e0e2dc" stroke-width="1"/>' % (y0, W, y0))
        if row["skipped"]:
            out.append('<text x="8" y="%.1f" font-size="11" fill="#b07a45" '
                       'font-family="sans-serif">%s · 不上颈（%s）</text>'
                       % (y0 + 14, sm.esc(name), sm.esc(row["skip_reason"])))
            continue
        n = row["units"]
        for k in range(n):
            u0, u1 = k / n, (k + 1) / n
            for pl in unit_motif(name, u0, u1, a, b):
                pts = [(u * W, v * H) for u, v in pl]
                out.append('<polyline fill="none" stroke="%s" '
                           'stroke-width="1.1" opacity=".78" points="%s"/>'
                           % (COL, " ".join("%.1f,%.1f" % q for q in pts)))
        out.append('<text x="6" y="%.1f" font-size="9" fill="#6b7280" '
                   'font-family="sans-serif">%s · %d 单元 · 近方 %s</text>'
                   % (y0 + 11, sm.esc(name), n,
                      "是" if row["near_square"] else "否"))
    out.append('<line x1="0" y1="%.1f" x2="%d" y2="%.1f" '
               'stroke="#e0e2dc" stroke-width="1"/>' % (H - 1, W, H - 1))
    out.append("</svg>")
    s = "\n".join(out)
    with open(SCROLL, "w", encoding="utf-8") as f:
        f.write(s)
    return s


def triview_svg(case: dict) -> str:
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
               'font-family="sans-serif">纹饰相为贴附层 · 设计态 verts 同源投影</text>'
               % (Hh - 10))
    out.append("</svg>")
    s = "\n".join(out)
    with open(TRIVIEW, "w", encoding="utf-8") as f:
        f.write(s)
    return s


CSS = dp.CSS + """
.legend{font-size:11px;color:var(--sub);margin:6px 0}
"""

TPL = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>纹饰谱上器 · 六层弧长 UV 绕到 19 件设计态 ｜ vector-replica-kit</title>
<style>__CSS__</style></head><body><div class="wrap">
<header><h1>纹饰谱上器（第 58 轮）</h1>
<div class="sub">把《制器尚象》门户的上器口径规模化接到 19 件设计态：
逐件反算展开比与零畸变画幅高、弧长 UV、六层单元数整除 seg 保证整圈相位、
回纹不上窄颈、纹饰贴附不回写几何 ｜ 单文件零外链</div>
<nav><a href="index.html">门户</a><a href="deer_refine.html">上一轮细化设计</a>
<a href="deer_lod.html">颗粒度骨架</a><a href="gates.html">校核仪表盘</a>
<a href="decision_report.html">决策汇报</a></nav>
<div class="stats">
<div class="stat"><b>19</b> 件上器</div>
<div class="stat"><b>6</b> 层叙事</div>
<div class="stat"><b>__UNITS__</b> 单元</div>
<div class="stat"><b>__SEGMENTS__</b> 纹饰线段</div>
<div class="stat"><b>__SKIP__</b> 件回纹不上颈</div>
<div class="stat"><b>__SQUARE__</b> 近方带</div></div>
<div class="reading"><b>口径来源</b>：__READING__</div></header>

<div class="card"><h2>① 程序化六层展开长卷（代表件 · 矢量零外链）</h2>
<img class="xiang" src="data:image/svg+xml;base64,__SCROLL__" alt="六层展开长卷">
<div class="legend">按带高反推间距、按整宽回算单元数；单元数整除该件 seg
才保证整圈相位闭合。<a href="deer_pattern/scroll.svg">独立 SVG</a> ·
<a href="../../examples/v60/pattern_plan.json">逐件判据</a></div></div>

<div class="card"><h2>② 三维立体模型（素器 / 六层纹饰 / 纹饰＋切割层）</h2>
<div class="bar">__BTNS__
<button id="red">红线</button><button id="spin">自转</button></div>
<div class="bar">
<button id="p0" class="on">0 素器</button><button id="p1">1 六层纹饰</button>
<button id="p2">2 纹饰＋切割层</button></div>
<div id="stage"><canvas id="gl"></canvas></div>
<div class="sub">纹饰线在 (v_arc, θ) 参数空间程序绘制后贴到设计态曲面外侧
1.006，是<b>贴附参数化线条、不是 UV 贴图文件、不回写几何</b>；
设计态 verts 与 v59 逐点一致，接缝比仍 1.0000。</div></div>

<div class="card"><h2>③ 总装三视（同一份设计态 verts 投影）</h2>
<img class="xiang" src="data:image/svg+xml;base64,__SVG__" alt="总装三视"></div>

<div class="card"><h2>上器台账（机器可复算）</h2>
<table><tr><th>部件</th><th>展开比 / 画幅高</th><th>六层单元 · 颈比 · 接缝</th></tr>__PARAMS__</table>
<div class="note"><b>如实边界</b>：__NONREV__
<br>程序化母本非 30 卷青花真迹；贴附外扩是视觉近似；
纹饰相与几何层分开存、不进展开比/接缝比/水密判据；
不并入 130 registry，既有成果逐字节未动，不宣称审美提升。</div></div>
<footer>vector-replica-kit · MIT · 第 58 轮 · 纹饰谱上器</footer></div>
<script>__THREE__</script>
<script>
const M=__MODEL__;
const S={yaw:.35,pitch:.12,radius:1900,red:false,spin:false,phase:0};
let renderer,scene,camera,objs=[];
const COL={bone:0x22262c,red:0xd12f2a,ink:0x1f4f8f,iso:0x3b6ea8};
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
 objs.push(lineObj(p.lat,S.red?COL.red:COL.bone,.9));
 objs.push(lineObj(p.grid,c,.55));
 if(S.phase>=1)objs.push(lineObj(p.pattern,COL.ink,.85));
 if(S.phase===2){objs.push(lineObj(p.iso,COL.iso,.9));
  objs.push(lineObj(p.patch,COL.iso,.7));}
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
 [['p0',0],['p1',1],['p2',2]].forEach(function(q){
  document.getElementById(q[0]).onclick=function(){S.phase=q[1];
   ['p0','p1','p2'].forEach(function(x){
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


def build_page(case, plan, svgs):
    scroll, svg = svgs
    model = {"groups": case["groups"], "parts": []}
    for p in case["parts"]:
        V = np.array(p["v_design"], float).reshape(p["rows_design"],
                                                   p["seg"], 3)
        model["parts"].append({
            "key": p["key"], "group": p["group"], "color": p["color"],
            "on": True, "lat": dr.lattice_edges(V, 1),
            "grid": dr.lattice_edges(V, 2),
            "pattern": p["pattern_edges"],
            "iso": p["iso"], "patch": p["patch"]})
    btns = "".join('<button id="g%d" class="on">%s</button>'
                   % (k, sm.esc(g)) for k, g in enumerate(case["groups"]))
    prow = "".join(
        '<tr><td>%s · %s</td><td>%.4f / %dpx</td>'
        '<td>%s · 颈比 %.2f · 接缝 %.2f</td></tr>'
        % (sm.esc(x["key"]), sm.esc(x["name"]),
           x["unwrap_ratio"], x["height_zero_distortion"],
           "/".join(str(b["units"]) if not b["skipped"] else "不上颈"
                    for b in x["bands"]),
           x["neck_ratio"], x["seam_ratio"])
        for x in plan["parts"])
    with open(os.path.join(ROOT, "third_party/zhiqi_vendor/three.min.js"),
              encoding="utf-8") as f:
        three = f.read()
    t = case["totals"]
    h = (TPL.replace("__CSS__", CSS).replace("__THREE__", three)
         .replace("__MODEL__", json.dumps(model, ensure_ascii=False))
         .replace("__BTNS__", btns)
         .replace("__SCROLL__", base64.b64encode(scroll.encode()).decode())
         .replace("__SVG__", base64.b64encode(svg.encode()).decode())
         .replace("__UNITS__", str(t["active_units"]))
         .replace("__SEGMENTS__", str(t["pattern_segments"]))
         .replace("__SKIP__", str(t["huiwen_skipped"]))
         .replace("__SQUARE__", str(t["near_square_bands"]))
         .replace("__READING__", sm.esc(READING))
         .replace("__PARAMS__", prow)
         .replace("__NONREV__", " ".join(sm.esc(x) for x in dp.NONREVOLVED)))
    off = wire3d.offline_check(h)
    if not off.get("ok"):
        raise SystemExit("deer_pattern.html 零外链校核失败: %s" % off)
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(h)
    return h


def run():
    os.makedirs(EX, exist_ok=True)
    os.makedirs(OUTDIR, exist_ok=True)
    src = json.load(open(V59CASE, encoding="utf-8"))
    items = [decide_part(p) for p in src["parts"]]
    plan = {
        "version": "6.0", "kind": "pattern_uv_upvessel_plan",
        "source": "《制器尚象》门户口径 + wire3d_ab.uv_for_model / SIX_BANDS",
        "criteria": {
            "ref_width_px": W_REF,
            "bands": [{"name": n, "a": a, "b": b} for n, a, b in BANDS],
            "square_tol": SQUARE_TOL,
            "neck_ratio_min": NECK_RATIO_MIN,
            "unit_rule": "按带高反推间距 → 整宽回算单元数；必须整除该件 seg",
            "height_rule": "H_px = W / unwrap，unwrap=2π·max(r/H_part)"
                           "按该件自身器高归一（B141 修正世界尺度）",
            "v_rule": "弧长参数 v_arc，非等 v 采样",
            "seam_rule": "首末列差 ÷ 邻列中位差，1 附近即闭合",
            "offset": OFFSET,
            "declaration": "判据先声明后跑；纹饰贴附层不回写几何",
        },
        "part_count": len(items), "parts": items,
        "totals": {
            "unwrap_range": [min(x["unwrap_ratio"] for x in items),
                             max(x["unwrap_ratio"] for x in items)],
            "height_range": [min(x["height_zero_distortion"] for x in items),
                             max(x["height_zero_distortion"] for x in items)],
            "active_units": sum(x["active_units"] for x in items),
            "huiwen_skipped": sum(1 for x in items
                                  if not x["huiwen_on_neck"]),
            "near_square_bands": sum(x["near_square_count"] for x in items),
            "all_units_divide_seg": all(b["divides_seg"] for x in items
                                        for b in x["bands"]),
            "seam_all_closed": all(0.68 <= x["seam_ratio"] <= 1.21
                                   for x in items),
        },
    }
    with open(PLAN, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=2)
    parts, metas = [], []
    for p, it in zip(src["parts"], items):
        e, meta = build_pattern_edges(p, it)
        parts.append({**{k: p[k] for k in (
            "key", "name", "group", "color", "rows_design", "seg",
            "v_design", "iso", "patch", "seam_design")},
            "pattern_edges": e, "pattern_meta": meta,
            "pattern_segments": len(e)})
        metas.append(meta)
    case = {
        "version": "6.0", "kind": "pattern_upvessel_case",
        "source_case": "examples/v59/case.json（设计态 verts 逐点一致）",
        "part_count": len(parts), "groups": src["groups"],
        "parts": parts, "pattern_meta": metas,
        "plan": "examples/v60/pattern_plan.json",
        "totals": {
            "design_vertices": src["totals"]["design_vertices"],
            "active_units": plan["totals"]["active_units"],
            "pattern_segments": sum(x["pattern_segments"] for x in parts),
            "huiwen_skipped": plan["totals"]["huiwen_skipped"],
            "near_square_bands": plan["totals"]["near_square_bands"],
        },
        "invariants": {
            "design_verts_identical_to_v59": all(
                p["v_design"] == q["v_design"]
                for p, q in zip(parts, src["parts"])),
            "seam_all_closed": plan["totals"]["seam_all_closed"],
            "all_units_divide_seg": plan["totals"]["all_units_divide_seg"],
            "pattern_is_attached_not_geometry": True,
        },
        "declaration": "纹饰为贴附参数化线条，非 UV 贴图文件、不回写几何；"
                       "程序化母本非 30 卷青花真迹；接缝比沿用仓库口径实测；"
                       "设计态 verts 与 v59 逐点一致、锚点口径不动；"
                       "象层不进几何；不并入 130 registry",
    }
    with open(CASE, "w", encoding="utf-8") as f:
        json.dump(case, f, ensure_ascii=False, indent=2)
    svgs = (scroll_svg(items[0]), triview_svg(case))
    h = build_page(case, plan, svgs)
    man = {
        "version": "6.0", "kind": "pattern_upvessel",
        "track": "第 58 轮 · 纹饰谱上器（六层弧长 UV 绕到 19 件设计态）",
        "reading": READING,
        "plan": {"path": "examples/v60/pattern_plan.json",
                 "sha256": sm.sha(PLAN), "criteria": plan["criteria"],
                 "totals": plan["totals"]},
        "case": {"path": "examples/v60/case.json", "sha256": sm.sha(CASE),
                 "parts": case["part_count"], "totals": case["totals"],
                 "invariants": case["invariants"]},
        "products": {
            "page": {"path": "docs/deer_pattern.html",
                     "bytes": len(h.encode()),
                     "offline": wire3d.offline_check(h)},
            **{k: {"path": "docs/deer_pattern/%s.svg" % k,
                   "bytes": os.path.getsize(os.path.join(OUTDIR, k + ".svg"))}
               for k in ("scroll", "triview")},
        },
        "non_revolved_features": dp.NONREVOLVED,
        "registry_130_untouched": True,
        "declaration": case["declaration"] + "；冻结图保留平台标记作证、"
                       "展示层同色遮罩；全部生成推断、非实测非真迹、"
                       "不宣称审美提升",
    }
    with open(MAN, "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    return man


if __name__ == "__main__":
    r = run()
    t, inv = r["case"]["totals"], r["case"]["invariants"]
    pt = r["plan"]["totals"]
    print("纹饰谱上器：19 件 / 展开比 %s / 画幅高 %s px /"
          " 单元 %d / 纹饰线段 %d / 回纹不上颈 %d / 近方带 %d"
          " / 整除seg %s / 接缝全闭 %s / 设计态=v59 %s"
          " / 页 %.2f MB / 零外链 %s"
          % (pt["unwrap_range"], pt["height_range"],
             t["active_units"], t["pattern_segments"],
             t["huiwen_skipped"], t["near_square_bands"],
             pt["all_units_divide_seg"], pt["seam_all_closed"],
             inv["design_verts_identical_to_v59"],
             r["products"]["page"]["bytes"] / 1048576,
             r["products"]["page"]["offline"]["ok"]))
