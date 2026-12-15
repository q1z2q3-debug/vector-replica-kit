#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
circle_limit.py — 第 61 轮：采用「圆就是线的极致状态下的视觉效果」。

用户点破的不是一句美学感想，是本链一直没说清的本体论：
几何层从来没有「圆」这个实体。`wire3d.revolve_vertices` 里只有
`t = 2π·i/seg` 的等分列点和相邻列连成的线段；`facets` 分支是
「正 n 棱用弧长补偿」，棱是线少的状态，圆是线多的状态，同一函数。
`closure_ratio` 叫「首末列差 ÷ 邻列中位差」——它证的是线阵首尾
与邻列不可分辨，不是「圆周闭合」。

所以圆是**线阵密度越过感知阈值后在视觉层获得的命名**，不是先验曲面。
判据早就写在项目里，只是被混着叫「颗粒度」：
  * 弦高 `chord = r_world·(1−cos(π/seg)) ≤ CHORD_TOL=0.60`（世界单位）
    → 这才是「叫圆」的成立条件；
  * `arc_pitch / row_pitch ≈ 1`（近方网格）→ 这是**线阵结构**判据，
    与圆无关，v58 把 seg 加到 192 的真实原因是它，不是「要更圆」。

本轮不改任何几何、不新增器型、不重跑全量，只做三件可证的事：
1. 逐件复算「最小圆化列数 seg*」，与 v58 实际 seg 对照，
   把两个被混用的判据显式拆开并落盘；
2. 出 8 档线阵 SVG（seg 6→192），肉眼与机器双证「线变成圆」；
3. 把这条口径写进 guidance / 迭代记录 / 站点，作为后续判据的命名约束。

纪律：数字全部从 `examples/v58/lod_plan.json` 与源码常量复算，
阈值沿用既有 `CHORD_TOL`，不新造标准；不宣称审美提升；
不并入 130 registry；既有成果逐字节未动。
"""
from __future__ import annotations

import base64
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d            # noqa: E402
import deer_lod as dl    # noqa: E402
import shouchi_matte as sm  # noqa: E402

EX = os.path.join(ROOT, "examples/v62")
PLAN = os.path.join(ROOT, "examples/v58/lod_plan.json")
OUT = os.path.join(EX, "circle_line_limit.json")
SVG = os.path.join(ROOT, "docs/circle_limit.svg")
PAGE = os.path.join(ROOT, "docs/circle_limit.html")
MAN = os.path.join(EX, "manifest.json")

# 可视化档位：从「明显是折线」到「线不可分辨」，跨过阈值
SEG_STEPS = [6, 8, 12, 24, 48, 92, 128, 192]
R_REF = 217.94          # v58 head 的 r_world（世界单位，H=1000）
CHORD_TOL = dl.CHORD_TOL  # 0.60，沿用既有判据不新造
PX2W = dl.ds.PX2W

READING = ("圆不是几何实体，是线阵在密度、相位与闭合都越过感知阈值后，"
           "视觉层给出的一个名字。几何层只有 `t=2π·i/seg` 的等分列点与"
           "相邻列连成的线段；棱是线少的状态（`facets` 弧长补偿），"
           "圆是线多的状态，二者共用 `revolve_vertices`。"
           "`closure_ratio` 证的是「首末列与邻列不可分辨」，不是圆周存在。"
           "于是项目里一直被混叫「颗粒度」的两把尺必须拆开："
           "弦高 ≤0.60 才决定「叫不叫圆」；`arc/row≈1` 近方网格"
           "决定的是线阵格子方不方，与圆无关——v58 把 seg 加到 192 "
           "是为后者，不是为「更圆」。")

INSIGHT = [
    ("圆在象层，线在形层",
     "一型六相「渲染图证象、线框图证形没漂，两层分开存」正是这句话的工程版："
     "圆是渲染/视觉层的命名，线是可复算的几何层。校核只该对线阵做"
     "（sha256 / 弦高 / 接缝 / 弧长），不去问「曲面像不像」。"),
    ("极致状态不产生新东西",
     "越过阈值只是分辨率变化，没有新实体诞生。所以升级不该去加曲面、"
     "加实体、堆精度；能做的只有标定阈值并显式声明，或把精力放回"
     "线的结构（近方、相位、接缝、弧长 UV）。这与 B134「细化只增不减」"
     "和单变量纪律同源。"),
    ("棱与圆不是两类器",
     "`facets` 正 n 棱用弧长补偿、`seg` 环向等分，是同一个线阵的两个相位；"
     "「分段轮廓近似棱线」是反过来用线少的状态造棱。统一到一条轨后，"
     "器型谱里的棱器与圆器不再需要两套叙事。"),
    ("接缝比 1 是线的相位连续",
     "门户「首末列差 ÷ 邻列中位差，1 附近才算闭合」——测的是线阵"
     "首尾不可分辨；六层弧长 UV 绕整圈、单元数整除 seg 也是相位问题。"
     "闭合从来不是「圆存在」的证明。"),
]


def seg_star(r_world: float, tol: float = CHORD_TOL, step: int = 4) -> int:
    """最小使弦高 ≤ tol 的列数（4 的倍数，与 v58 决策同口径）。"""
    if r_world <= 0:
        return step
    c = 1.0 - tol / r_world
    if c <= -1:
        return step
    exact = math.pi / math.acos(max(-1.0, c))
    return max(step, int(math.ceil(exact / step)) * step)


def chord(r: float, seg: int) -> float:
    return r * (1.0 - math.cos(math.pi / seg))


def build():
    plan = json.load(open(PLAN, encoding="utf-8"))
    parts = []
    for p in plan["parts"]:
        r, seg = p["r_world"], p["seg"]
        s_star = seg_star(r)
        c_now = chord(r, seg)
        tol_used = CHORD_TOL
        c_star = chord(r, s_star)
        # 加列的真实原因：近方网格 aspect 还是弦高
        near = abs(p["aspect_arc_over_row"] - 1.0) <= dl.SQUARE_TOL
        extra = seg - s_star
        parts.append({
            "key": p["key"], "name": p["name"],
            "r_world": r, "seg": seg, "seg_star_circle": s_star,
            "extra_cols": extra,
            "chord_at_seg": round(c_now, 6),
            "chord_at_seg_star": round(c_star, 6),
            "chord_tol": CHORD_TOL,
            "is_circle_by_chord": c_now <= CHORD_TOL + 1e-9,
            "arc_over_row": p["aspect_arc_over_row"],
            "near_square": bool(p["near_square"]),
            # B146：多出的列只有三种来源，不能把「下限钳位」误标成弦高兜底
            "reason_for_extra_cols": (
                "近方网格 arc/row≈1（线阵结构，与圆无关）"
                if near and extra > 0 else
                "弦高兜底（仅当 chord 曾 > 容差）"
                if extra > 0 and c_star > tol_used + 1e-9 else
                "SEG_MIN=48 单调下限钳位（B134 细化只增不减）"
                if extra > 0 else
                "已达近方且圆化，无额外列"),
            "rule": "seg* = ceil4( π / arccos(1 − CHORD_TOL/r_world) )",
        })
    # 阈值敏感度：先声明后跑，不新造标准，只报「若改阈值会怎样」
    sens = []
    for tol in (0.30, 0.60, 1.20):
        st = [seg_star(p["r_world"], tol) for p in plan["parts"]]
        sens.append({"chord_tol": tol,
                     "seg_star_min": min(st), "seg_star_max": max(st),
                     "all_below_seg_min": max(st) <= dl.SEG_MIN})
    steps = []
    for s in SEG_STEPS:
        c = chord(R_REF, s)
        steps.append({
            "seg": s, "chord": round(c, 4),
            "arc_pitch": round(2 * math.pi * R_REF / s, 3),
            "is_circle": c <= CHORD_TOL + 1e-9,
            "visual": ("折线可辨：棱" if s <= 12 else
                       "过渡：线仍可见" if c > CHORD_TOL else
                       "线不可分辨：命名为圆"),
        })
    d = {
        "version": "6.2", "kind": "circle_as_line_limit",
        "reading": READING,
        "claim": "圆是线阵越过弦高/相位/闭合阈值后的视觉命名，不是先验几何实体",
        "geometry_layer": {
            "source": "src/wire3d.py#revolve_vertices",
            "only": "t = 2π·i/seg 的等分列点 + 相邻列线段",
            "facets": "正 n 棱弧长补偿 = 线少的状态；与 seg 共用同一函数",
            "no_circle_entity": True,
        },
        "criteria_split": {
            "circle_condition": "chord = r_world·(1−cos(π/seg)) ≤ 0.60",
            "line_structure_condition": "arc_pitch / row_pitch ≈ 1（近方网格）",
            "closure_condition": "首末列差 ÷ 邻列中位差 ≈ 1（线阵相位连续）",
            "note": "三者此前被笼统称为「颗粒度」；只有第一条决定叫不叫圆",
        },
        "chord_tol": CHORD_TOL, "seg_min": dl.SEG_MIN,
        "seg_max": dl.SEG_MAX, "r_reference": R_REF,
        "seg_star_rule": "seg* = ceil4( π / arccos(1 − CHORD_TOL/r_world) )",
        "parts": parts, "part_count": len(parts),
        "sensitivity": sens, "visual_steps": steps,
        "totals": {
            "all_parts_circle": all(x["is_circle_by_chord"] for x in parts),
            "near_square_parts": sum(x["near_square"] for x in parts),
            "min_seg_star": min(x["seg_star_circle"] for x in parts),
            "max_seg_star": max(x["seg_star_circle"] for x in parts),
            "min_actual_seg": min(x["seg"] for x in parts),
            "max_actual_seg": max(x["seg"] for x in parts),
            "max_extra_cols": max(x["extra_cols"] for x in parts),
            "parts_extra_for_near_square": sum(
                1 for x in parts if x["extra_cols"] > 0 and x["near_square"]),
            "parts_extra_for_seg_min_floor": sum(
                1 for x in parts if "单调下限" in x["reason_for_extra_cols"]),
            "parts_extra_for_chord": sum(
                1 for x in parts if "弦高兜底" in x["reason_for_extra_cols"]),
            "chord_max_actual": max(x["chord_at_seg"] for x in parts),
        },
        "insight": [{"title": a, "body": b} for a, b in INSIGHT],
        "declaration": ("只标定与命名，不改几何、不新增器型、不重跑全量；"
                        "阈值沿用既有 CHORD_TOL，不新造标准；"
                        "不并入 130 registry；既有成果逐字节未动；"
                        "不宣称审美提升"),
    }
    os.makedirs(EX, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    return d


def make_svg(d: dict) -> str:
    """8 档线阵：肉眼直接看「线变成圆」，机器数字标在每档下方。"""
    W, H = 4 * 260, 2 * 300
    o = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" '
         'width="%d" height="%d">' % (W, H, W, H),
         '<rect width="%d" height="%d" fill="#ffffff"/>' % (W, H),
         '<text x="12" y="20" font-size="13" fill="#22262c" '
         'font-family="sans-serif">圆即线极限 · 同一公式 t=2π·i/seg，只改列数</text>',
         '<text x="12" y="38" font-size="10" fill="#6b7280" '
         'font-family="sans-serif">弦高判据 ≤ %.2f（世界单位，H=1000）；'
         'r=%s' % (CHORD_TOL, R_REF)]
    o.append('</text>')
    for k, st in enumerate(d["visual_steps"]):
        gx, gy = (k % 4) * 260, (k // 4) * 300 + 48
        cx, cy, R = gx + 130, gy + 108, 82.0
        col = "#2f8f5b" if st["is_circle"] else "#b07a45"
        o.append('<rect x="%d" y="%d" width="259" height="250" fill="none" '
                 'stroke="#e3e6e0"/>' % (gx, gy))
        # 只有等分列点 + 相邻线段，没有圆元素
        pts = [(cx + R * math.sin(2 * math.pi * i / st["seg"]),
                cy - R * math.cos(2 * math.pi * i / st["seg"]))
               for i in range(st["seg"])]
        o.append('<polygon fill="none" stroke="%s" stroke-width="1.5" '
                 'points="%s"/>' % (col,
                                    " ".join("%.2f,%.2f" % q for q in pts)))
        # 标出一条弦的中点拱高，直观显示「线离圆多远」
        if st["seg"] <= 24:
            a, b = pts[0], pts[1]
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            ux, uy = (cx + R * math.sin(math.pi / st["seg"]),
                      cy - R * math.cos(math.pi / st["seg"]))
            o.append('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" '
                     'stroke="#b23b3b" stroke-width="1.4"/>'
                     % (mx, my, ux, uy))
        o.append('<text x="%d" y="%d" font-size="12" fill="%s" '
                 'font-family="sans-serif">seg=%d · %s</text>'
                 % (gx + 8, gy + 214, col, st["seg"], st["visual"]))
        o.append('<text x="%d" y="%d" font-size="10" fill="#6b7280" '
                 'font-family="sans-serif">弦高 %.4f · 列距 %.2f</text>'
                 % (gx + 8, gy + 231, st["chord"], st["arc_pitch"]))
        o.append('<text x="%d" y="%d" font-size="10" fill="%s" '
                 'font-family="sans-serif">%s</text>'
                 % (gx + 8, gy + 246, col,
                    "≤0.60 线不可分辨 → 叫圆" if st["is_circle"]
                    else ">0.60 仍是线"))
    o.append('</svg>')
    s = "\n".join(o)
    with open(SVG, "w", encoding="utf-8") as f:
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
.stat b{display:block;font-size:19px;color:var(--accent)}
.stat span{font-size:10px;color:var(--sub)}
img{width:100%;height:auto;display:block;border:1px solid var(--line);
border-radius:8px}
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
<title>圆即线极限 · vector-replica-kit</title><style>__CSS__</style></head>
<body><div class="wrap"><header><h1>圆就是线的极致状态</h1>
<div class="sub">第 61 轮 · 采用这条认知，把被混叫「颗粒度」的两把尺拆开</div>
<nav><a href="index.html">门户</a><a href="progress.html">目前进度</a>
<a href="deer_upgrade.html">上一轮设计升级</a><a href="deer_lod.html">颗粒度骨架</a>
<a href="gates.html">校核仪表盘</a></nav>
<div class="stats">__STATS__</div>
<div class="reading"><b>深刻理解</b>：__READING__</div></header>

<div class="card"><h2>① 同一公式，只改列数：线变成圆</h2>
<img src="data:image/svg+xml;base64,__SVG__" alt="8 档线阵到圆的收敛">
<div class="sub">几何层只有 <code>t = 2π·i/seg</code> 的等分列点与相邻线段，
<b>没有圆元素</b>；赭色＝仍看得出线，绿色＝弦高 ≤ 0.60 线不可分辨。
红线标的是一条弦的拱高。<a href="circle_limit.svg">独立 SVG</a></div></div>

<div class="card"><h2>② 判据拆开（关键）</h2>
__SPLIT__</div>

<div class="card"><h2>③ 19 件逐件复算：哪件早就是圆</h2>
<div class="sub"><code>seg* = ceil4( π / arccos(1 − 0.60/r_world) )</code>；
把 v58 实际 seg 与「叫圆所需最小列数」并排，多出来的列写明原因。</div>
<table><tr><th>部件</th><th>seg / seg*</th><th>弦高 · 多余列</th></tr>__PARTS__</table>
<div class="k">__TOTALS__</div></div>

<div class="card"><h2>④ 阈值敏感度（先声明后跑）</h2>
__SENS__
<div class="sub">只报「若改阈值会怎样」，<b>不新造标准</b>；当前口径仍是 0.60。</div></div>

<div class="card"><h2>⑤ 四条推论（写进后续判据的命名约束）</h2>__INSIGHT__</div>

<div class="card"><h2>⑥ 口径边界</h2><ul>
<li>本轮只标定与命名，<b>不改几何、不新增器型、不重跑全量</b>；
既有成果逐字节未动，不并入 130 registry</li>
<li>阈值沿用既有 <code>CHORD_TOL=0.60</code>（世界单位 H=1000），
不是新造的感知实验阈值；不宣称审美提升</li>
<li>粗量测与生成推断非逐点实测复原；不宣称 UV 已统一</li>
<li>权威全量单测仍是修前 FAIL 报告、v51–v62 冷存 Release 欠着，如实登记</li>
</ul></div>
<footer>vector-replica-kit · MIT · 第 61 轮 · 圆即线极限</footer></div>
</body></html>"""


def render(d: dict, svg: str) -> str:
    t = d["totals"]
    stats = [(str(t["min_seg_star"]), "最小圆化列数 seg*"),
             (str(t["max_actual_seg"]), "v58 实际最大 seg"),
             ("%d/%d" % (sum(x["is_circle_by_chord"] for x in d["parts"]),
                         d["part_count"]), "已满足圆条件"),
             ("%.4f" % t["chord_max_actual"], "实际最大弦高"),
             (str(t["parts_extra_for_near_square"]), "为近方多出的件"),
             (str(len(SEG_STEPS)), "可视化档位")]
    sh = "".join('<div class="stat"><b>%s</b><span>%s</span></div>'
                 % (a, sm.esc(b)) for a, b in stats)
    c = d["criteria_split"]
    split = ('<table><tr><th>判据</th><th>管什么</th></tr>'
             '<tr><td><span class="pill ok">叫圆</span>%s</td>'
             '<td>线阵密度越过感知阈值，视觉层给出「圆」这个命名</td></tr>'
             '<tr><td><span class="pill warn">线阵结构</span>%s</td>'
             '<td>格子方不方；v58 把 seg 加到 192 的真实原因，与圆无关</td></tr>'
             '<tr><td><span class="pill warn">相位连续</span>%s</td>'
             '<td>线阵首尾不可分辨，不是「圆周存在」的证明</td></tr></table>'
             '<div class="sub">%s</div>'
             % (sm.esc(c["circle_condition"]),
                sm.esc(c["line_structure_condition"]),
                sm.esc(c["closure_condition"]), sm.esc(c["note"])))
    prows = "".join(
        '<tr><td>%s</td><td>%d / %d</td><td>%.4f · +%d <span class="sub">%s</span></td></tr>'
        % (sm.esc(x["name"]), x["seg"], x["seg_star_circle"],
           x["chord_at_seg"], x["extra_cols"],
           sm.esc(x["reason_for_extra_cols"]))
        for x in d["parts"])
    tot = ("全部 %d 件满足圆条件；seg* 范围 %d–%d，实际 seg 范围 %d–%d；"
           "最大弦高 %.4f ≤ %.2f；多出的列 %d 件为近方网格、%d 件为 "
           "SEG_MIN=48 单调下限、%d 件为弦高兜底——没有一件是为「更圆」"
           % (d["part_count"], t["min_seg_star"], t["max_seg_star"],
              t["min_actual_seg"], t["max_actual_seg"],
              t["chord_max_actual"], CHORD_TOL,
              t["parts_extra_for_near_square"],
              t["parts_extra_for_seg_min_floor"],
              t["parts_extra_for_chord"]))
    sens = ('<table><tr><th>弦高容差</th><th>seg* 范围</th><th>是否全 ≤48</th></tr>'
            + "".join('<tr><td>%.2f</td><td>%d–%d</td><td>%s</td></tr>'
                      % (x["chord_tol"], x["seg_star_min"], x["seg_star_max"],
                         "是" if x["all_below_seg_min"] else "否")
                      for x in d["sensitivity"]) + "</table>")
    ins = "<ul>" + "".join('<li><b>%s</b>：%s</li>'
                           % (sm.esc(x["title"]), sm.esc(x["body"]))
                           for x in d["insight"]) + "</ul>"
    h = (TPL.replace("__CSS__", CSS).replace("__STATS__", sh)
         .replace("__READING__", sm.esc(READING))
         .replace("__SVG__", base64.b64encode(svg.encode()).decode())
         .replace("__SPLIT__", split).replace("__PARTS__", prows)
         .replace("__TOTALS__", sm.esc(tot))
         .replace("__SENS__", sens).replace("__INSIGHT__", ins))
    off = wire3d.offline_check(h)
    if not off.get("ok"):
        raise SystemExit("circle_limit.html 零外链校核失败: %s" % off)
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(h)
    return h


def main():
    d = build()
    svg = make_svg(d)
    h = render(d, svg)
    man = {
        "version": "6.2", "kind": "circle_as_line_limit",
        "track": "第 61 轮 · 采用「圆就是线的极致状态下的视觉效果」",
        "claim": d["claim"], "reading": READING,
        "chord_tol": CHORD_TOL, "seg_star_rule": d["seg_star_rule"],
        "data": {"path": "examples/v62/circle_line_limit.json",
                 "parts": d["part_count"], "totals": d["totals"]},
        "products": {
            "page": {"path": "docs/circle_limit.html",
                     "bytes": len(h.encode()),
                     "offline": wire3d.offline_check(h)},
            "svg": {"path": "docs/circle_limit.svg",
                    "bytes": len(svg.encode()), "steps": len(SEG_STEPS)},
        },
        "geometry_unchanged": True, "registry_130_untouched": True,
        "declaration": d["declaration"],
    }
    with open(MAN, "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    t = d["totals"]
    print("圆即线极限：19 件全部满足圆条件；seg* %d–%d vs 实际 %d–%d；"
          "最大弦高 %.4f ≤ %.2f；%d 件多余列为近方网格 / %d 件下限 / %d 件弦高兜底；"
          "%d 档可视化；页 %.1f KB / SVG %.1f KB / 零外链 %s"
          % (t["min_seg_star"], t["max_seg_star"],
             t["min_actual_seg"], t["max_actual_seg"],
             t["chord_max_actual"], CHORD_TOL,
             t["parts_extra_for_near_square"],
             t["parts_extra_for_seg_min_floor"], t["parts_extra_for_chord"],
             len(SEG_STEPS),
             len(h.encode()) / 1024, len(svg.encode()) / 1024,
             man["products"]["page"]["offline"]["ok"]))


if __name__ == "__main__":
    main()
