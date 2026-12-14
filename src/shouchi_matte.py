#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
shouchi_matte.py — 第 52 轮「新项目」：手持弧型手感磨砂触感层。

用户贴回双杯成器图并明确裁决：**中间不是镂空，是一个手持弧型手感磨砂**。
上一轮（v5.3）把草图灰椭圆登记为「象层偏差、程序只立回转主体不挖孔」，
方向上没错（确实没挖孔），但没说清那块区域**是什么**。本轮补上：

  一块贴合手握弧度的**哑光磨砂触感区**（喷砂雾面、略内凹连续弧面、
  与亮釉柔和过渡），是**表面处理层**，不是开孔、不是开窗、不是独立构件。

纪律：
- **口径纠正 B121**：以用户口述为最高优先，不因 AI 渲染图里出现孔/缺口
  就回写几何；被否稿不销毁，v5.3 的 divergence 留档并标 supersedes。
- **形没漂**：外壳直接取 v5.3 的同一份 30 点剖面 / 1440 顶点，
  `wire3d.build_model` 复算后 sha256 逐点比对，一个点不改。
- **触感层参数化**：环向角窗 × 纵向 v 窗的椭圆窗，
  `((θ-θ0)/a)^2 + ((v-v0)/b)^2 ≤ 1`；
  确定性 LCG 点阵近似磨砂颗粒（非物理喷砂），边界为赭色弧线标注。
  触感层**不参与外壳 verts / 接缝比 / 展开比 / 三视一致性**任何几何计算。
- **三视同源**：正/侧/俯仍由同一 verts 投影；赭色虚线只是**标注层**，
  与几何线分色分源，如实写「非镂空」。
- 单文件零外链、断网可开；不并入 130 registry；v53 页只追加一条裁决条。

产物：
  examples/v54/case.json                 几何 + 触感层参数 + sha256 比对
  examples/v54/frozen/*.png              原始冻结象层（平台标记作证）
  examples/v54/matte_*.jpg               展示层遮罩后的轻量化象层
  examples/v54/manifest.json             溯源 / 口径纠正 / 象层偏差
  docs/shouchi_matte/triview.svg         三视同源 + 赭色触感区标注
  docs/shouchi_matte.html                单文件页（象层 + 可旋转 3D + T 相 + 三视）
"""
from __future__ import annotations

import base64
import hashlib
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d     # noqa: E402
import zhenyan_cup as zc  # noqa: E402  复用 30 点剖面与展示层遮罩

EX = os.path.join(ROOT, "examples/v54")
FROZEN = os.path.join(EX, "frozen")
OUTDIR = os.path.join(ROOT, "docs/shouchi_matte")
CASE = os.path.join(EX, "case.json")
MAN = os.path.join(EX, "manifest.json")
SVG = os.path.join(OUTDIR, "triview.svg")
PAGE = os.path.join(ROOT, "docs/shouchi_matte.html")
V53 = os.path.join(ROOT, "examples/v53/case.json")
V53PAGE = os.path.join(ROOT, "docs/zhenyan_cup.html")

# 触感窗：θ0 对齐默认 yaw=0.62，使初始视角正对磨砂区
THETA0, A = 0.62, 0.62          # 环向中心角 / 半宽（rad，约 ±35.5°）
V0, B = 0.53, 0.19              # 纵向中心 v / 半高（v∈[0.34,0.72]）
N_POINTS = 2600                 # 磨砂颗粒点阵（确定性 LCG）
LCG_SEED = 20261214
ARC_N = 96                      # 边界标注弧线分段

CORRECTION = ("第 52 轮用户裁决：中间不是镂空，是一个手持弧型手感磨砂。"
              "即贴合手握弧度的哑光喷砂触感区，表面处理层，非开孔、非开窗、非独立构件。")

AI_RECORDS = [
    {"id": "matte_pair", "gen_id": "b4c6a62f21d4",
     "url": "http://yb.woa.com/FgFfGnTR4R4", "seed": 7,
     "frozen": "examples/v54/frozen/matte_pair.png",
     "prompt": "参考输入图，保留双杯白瓷品茗杯的形制、青花铭文与浅灰背景产品摄影质感。"
               "修改第一张图中右侧那只杯子的腹部中央：把灰色椭圆改成贴合手握的弧形磨砂触感区——"
               "不镂空、不穿孔、不透光，是一块略内凹的连续弧面，表面为哑光喷砂磨砂质感，"
               "与周围温润亮白釉形成柔和的质感对比，边缘自然过渡无硬边。"
               "保留上方「大神咒」、下方「唵嘛呢叭咪吽」及右侧「大明咒 無上咒」外注、"
               "左杯竖排「般若波羅蜜多」，不增改文字、不新增器物。"
               "去除输入图右下角的「元宝 AI 生成」水印。中国白瓷写实渲染，柔和侧光。"},
    {"id": "matte_detail", "gen_id": "c025a1b10b8d",
     "url": "http://yb.woa.com/Ku3f9feG3tC", "seed": 7,
     "frozen": "examples/v54/frozen/matte_detail.png",
     "prompt": "参考输入图，只取右侧那只白瓷品茗杯做腹部特写：杯身完整不穿孔，"
               "腹部中央是一块贴合手指弧度的哑光磨砂触感区（喷砂雾面、微微内凹弧面、"
               "与亮釉柔和过渡），周围白釉温润有细微反光。"
               "上方青花「大神咒」、下方青花「唵嘛呢叭咪吽」按原位置保留。"
               "浅灰纯净背景、柔和侧光、微距产品摄影质感，突出磨砂与亮釉的触感对比。"
               "不增改文字、不新增器物、不加边框。去除输入图右下角的「元宝 AI 生成」水印。"},
]
INPUT_IMAGE = "/data/inputs/CMP_20261214215028190_d18edafc.png"

DIVERGENCE = [
    "第二张近景象层在杯身左沿渲染出一处**几何缺口/破损**（像被挖掉一块或另一杯沿），"
    "与「完整不穿孔」约束矛盾；登记为象层偏差，**不回写几何**，程序外壳仍是完整回转体。",
    "两张图右下角「元宝 AI 生成」平台标记仍在——去水印 prompt 未生效；"
    "原始冻结图保留作证，展示层同色遮罩，标记区不参与任何轮廓/剖面提取。",
    "AI 象层杯身略矮胖（口径/高≈0.72），剖面仍以上一轮手绘图读数为准，不按象层改形。",
    "磨砂颗粒用确定性点阵作视觉近似，**不是物理喷砂/BRDF 材质**；"
    "「手感」是设计意图描述，机器只证参数窗与形状，不证触觉。",
]


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def r_at(anchors, v):
    """分段线性剖面插值（与 wire3d.sample_profile 同口径）。"""
    for (v0, r0), (v1, r1) in zip(anchors[:-1], anchors[1:]):
        if v0 <= v <= v1 + 1e-9:
            t = (v - v0) / max(v1 - v0, 1e-9)
            return r0 + t * (r1 - r0)
    return anchors[-1][1]


def lcg(n, seed=LCG_SEED):
    """确定性伪随机（不依赖全局 random，跨次生成逐点一致）。"""
    x = seed
    out = []
    for _ in range(n * 2):
        x = (1103515245 * x + 12345) & 0x7FFFFFFF
        out.append(x / 0x7FFFFFFF)
    return out[:n * 2]


def touch_points(anchors):
    """椭圆窗内确定性点阵：返回 (θ, v, x, y, z) 列表，半径略外扩避免 z-fight。"""
    rnd = lcg(N_POINTS)
    pts = []
    for k in range(N_POINTS):
        u1, u2 = rnd[2 * k] * 2 - 1, rnd[2 * k + 1] * 2 - 1
        # 均匀铺满椭圆窗：拒绝窗外样本
        if u1 * u1 + u2 * u2 > 1:
            continue
        th = THETA0 + A * u1
        v = V0 + B * u2
        r = r_at(anchors, v) * wire3d.H * 1.006
        pts.append([round(r * math.sin(th), 2),
                    round((0.5 - v) * wire3d.H, 2),
                    round(r * math.cos(th), 2)])
    return pts


def touch_arc(anchors):
    """椭圆窗边界折线（赭色标注层），同样贴在曲面外侧。"""
    out = []
    for k in range(ARC_N + 1):
        ph = 2 * math.pi * k / ARC_N
        th = THETA0 + A * math.cos(ph)
        v = V0 + B * math.sin(ph)
        r = r_at(anchors, v) * wire3d.H * 1.009
        out.append([round(r * math.sin(th), 2),
                    round((0.5 - v) * wire3d.H, 2),
                    round(r * math.cos(th), 2)])
    return out


def build_case() -> dict:
    with open(V53, encoding="utf-8") as f:
        v53 = json.load(f)
    anchors = [tuple(x) for x in v53["profile"]]
    cfg = {"key": zc.CASE and "zhenyan_cup", "title": "真言（咒）品茗杯",
           "profile": [list(a) for a in anchors], "rows": 30, "seg": 48,
           "facets": 0, "interp": "linear"}
    m = wire3d.build_model(cfg)
    same = m["verts"] == v53["verts"]
    if not same:
        raise SystemExit("B121 形没漂校核失败：外壳 verts 与 v5.3 不一致")
    pts, arc = touch_points(anchors), touch_arc(anchors)
    case = {
        "key": "shouchi_matte", "base_case": "zhenyan_cup（v5.3 外壳逐点复用）",
        "profile": [list(a) for a in anchors], "profile_points": len(anchors),
        "rows": m["sample_rows"], "seg": m["seg"], "H": wire3d.H,
        "vertices": m["sample_rows"] * m["seg"], "coords": len(m["verts"]),
        "verts": m["verts"],
        "sha256_verts": hashlib.sha256(json.dumps(m["verts"]).encode()).hexdigest(),
        "sha256_v53_verts": v53["sha256_verts"],
        "shell_identical_to_v53": same,
        "unroll_ratio": v53["unroll_ratio"],
        "zero_distortion_h_px": v53["zero_distortion_h_px"],
        "seam_ratio": v53["seam"]["seam_ratio"],
        "triview_consistency": v53["triview_consistency"],
        "touch_layer": {
            "kind": "表面触感层（哑光磨砂 / 手持弧面），非几何开孔",
            "formula": "((θ-θ0)/a)^2 + ((v-v0)/b)^2 ≤ 1",
            "theta0": THETA0, "a": A, "v0": V0, "b": B,
            "v_range": [round(V0 - B, 4), round(V0 + B, 4)],
            "theta_range_rad": [round(THETA0 - A, 4), round(THETA0 + A, 4)],
            "points": len(pts), "arc_segments": ARC_N,
            "lcg_seed": LCG_SEED, "radius_scale": 1.006,
            "participates_in_geometry": False,
            "points_xyz": pts, "arc_xyz": arc,
        },
        "correction": CORRECTION,
        "declaration": "外壳 verts 与 v5.3 逐点一致；触感层不参与接缝比/展开比/三视一致性；"
                       "磨砂点为确定性视觉近似非物理材质；不并入 130 registry",
    }
    with open(CASE, "w", encoding="utf-8") as f:
        json.dump(case, f, ensure_ascii=False, indent=2)
    return case


def build_triview(case: dict) -> str:
    import numpy as np
    V = np.array(case["verts"], dtype=float).reshape(
        case["rows"], case["seg"], 3)
    tv = wire3d.project_triview(V, stride=4)
    W, Hh, PAD = 3 * 300, 420, 18
    cells = []
    for i, name in enumerate(("front", "side", "top")):
        seg = tv[name]
        xs = [v for s in seg for v in (s[0], s[2])]
        ys = [v for s in seg for v in (s[1], s[3])]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        sc = min((300 - 2 * PAD) / max(x1 - x0, 1),
                 (Hh - 2 * PAD - 34) / max(y1 - y0, 1))
        ox = i * 300 + (300 - (x1 - x0) * sc) / 2 - x0 * sc
        oy = 34 + (Hh - 34 - (y1 - y0) * sc) / 2 - y0 * sc
        cells.append((name, seg, sc, ox, oy))
    parts = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<svg xmlns="http://www.w3.org/2000/svg" '
             'viewBox="0 0 %d %d" width="%d" height="%d">' % (W, Hh, W, Hh),
             '<rect width="%d" height="%d" fill="#ffffff"/>' % (W, Hh)]
    labels = {"front": "正视（x, −y）", "side": "侧视（z, −y）",
              "top": "俯视（x, z）"}
    for name, seg, sc, ox, oy in cells:
        gx = {"front": 0, "side": 300, "top": 600}[name]
        parts.append('<rect x="%d" y="30" width="299" height="%d" '
                     'fill="none" stroke="#e3e6e0"/>' % (gx, Hh - 30))
        parts.append('<text x="%d" y="20" font-size="12" fill="#3b6ea8" '
                     'font-family="sans-serif">%s</text>'
                     % (gx + 10, labels[name]))
        for (x1, y1, x2, y2) in seg:
            parts.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" '
                         'stroke="#42536b" stroke-width="0.45" opacity="0.75"/>'
                         % (x1 * sc + ox, y1 * sc + oy,
                            x2 * sc + ox, y2 * sc + oy))
        # 赭色虚线：触感窗边界在正视/侧视的投影（标注层，非几何）
        if name in ("front", "side"):
            axis = 0 if name == "front" else 2
            poly = []
            for k in range(ARC_N + 1):
                ph = 2 * math.pi * k / ARC_N
                th = THETA0 + A * math.cos(ph)
                v = V0 + B * math.sin(ph)
                r = r_at([tuple(x) for x in case["profile"]], v) * wire3d.H
                x, y, z = r * math.sin(th), (0.5 - v) * wire3d.H, r * math.cos(th)
                px, py = (x, -y) if name == "front" else (z, -y)
                poly.append("%.1f,%.1f" % (px * sc + ox, py * sc + oy))
            parts.append('<polyline points="%s" fill="none" stroke="#b07a45" '
                         'stroke-width="1.6" stroke-dasharray="4,3" '
                         'opacity="0.95"/>' % " ".join(poly))
    parts.append('<text x="10" y="%d" font-size="10" fill="#b07a45" '
                 'font-family="sans-serif">赭色虚线＝手持弧型磨砂触感区（表面层·非镂空）｜'
                 '同源 verts：30 行 × 48 列 · 铭文为象层叠加，不进几何</text>'
                 % (Hh - 10))
    parts.append("</svg>")
    s = "\n".join(parts)
    os.makedirs(OUTDIR, exist_ok=True)
    with open(SVG, "w", encoding="utf-8") as f:
        f.write(s)
    return s


CSS = """
:root{--bg:#f5f6f3;--ink:#22262c;--sub:#6b7280;--line:#e3e6e0;
 --blue:#3b6ea8;--warn:#8a6d3b;--matte:#b07a45}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
 font-family:-apple-system,BlinkMacSystemFont,"WenQuanYi Micro Hei",sans-serif;line-height:1.6}
.wrap{max-width:1000px;margin:0 auto;padding:16px}
header{background:#fff;border:1px solid var(--line);border-radius:10px;padding:16px;margin-bottom:12px}
h1{font-size:19px;margin:0 0 4px}h2{font-size:14px;margin:14px 0 8px}
.sub{font-size:12px;color:var(--sub)}
.stats{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0}
.stat{background:#fff;border:1px solid var(--line);border-radius:8px;padding:6px 10px;font-size:12px}
.stat b{font-size:15px;color:var(--blue)}
.card{background:#fff;border:1px solid var(--line);border-radius:10px;padding:12px;margin:8px 0}
nav a{font-size:12px;color:var(--blue);text-decoration:none;margin-right:10px}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:10px}
@media(max-width:720px){.cols{grid-template-columns:1fr}}
.xiang{width:100%;border-radius:8px;display:block}
#stage{width:100%;height:460px;background:#fbfcf9;border:1px solid var(--line);
 border-radius:8px;position:relative}
#gl{width:100%;height:100%;display:block;touch-action:none}
.bar{display:flex;gap:6px;flex-wrap:wrap;margin:8px 0}
button{font-size:12px;padding:6px 11px;border:1px solid var(--line);
 border-radius:7px;background:#fff;cursor:pointer}
button.on{background:var(--blue);color:#fff;border-color:var(--blue)}
table{width:100%;border-collapse:collapse;font-size:12px}
th,td{padding:5px 7px;text-align:left;border-bottom:1px solid var(--line)}
th{background:#eef1ec}
.note{font-size:11px;color:var(--warn);background:#fff8e8;border-radius:8px;padding:9px;margin:10px 0}
.correction{font-size:12px;color:#6b4a12;background:#fff3d9;border:1px solid #e8d4a8;
 border-radius:9px;padding:11px;margin:10px 0}
footer{font-size:10px;color:var(--sub);text-align:center;padding:14px}
"""

TPL = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>手持弧型手感磨砂 · 触感层新专题 ｜ vector-replica-kit</title>
<style>__CSS__</style></head><body><div class="wrap">
<header><h1>手持弧型手感磨砂 · 触感层新专题（第 52 轮）</h1>
<div class="sub">用户裁决 → 2 张 AI 象层（象）→ 同一份 30 点剖面（形没漂）
→ 表面触感层 → 可旋转 3D + 正/侧/俯同源三视 ｜ 单文件零外链、断网可开</div>
<nav><a href="index.html">门户</a><a href="zhenyan_cup.html">上一轮象层专题</a>
<a href="gates.html">校核仪表盘</a><a href="spin_lite.html">秒开旋转 3D</a>
<a href="decision_report.html">决策汇报</a></nav>
<div class="stats">
<div class="stat"><b>2</b> 张 AI 象层</div>
<div class="stat"><b>30</b> 点剖面</div>
<div class="stat"><b>1440</b> 顶点</div>
<div class="stat"><b>__RATIO__</b> 展开比</div>
<div class="stat"><b>__SEAM__</b> 接缝比</div>
<div class="stat"><b>__NPTS__</b> 磨砂点</div>
<div class="stat"><b>3</b> 同源三视</div></div>
<div class="correction"><b>口径纠正（用户裁决）</b>：__CORR__
<br>上一轮 v5.3 已判「不挖孔」方向正确，但未说清这块区域是什么；
本轮立为<b>表面触感层</b>，被否理解留档不销毁（supersedes）。</div></header>

<div class="card"><h2>① AI 象层（按裁决重出）</h2>
<div class="cols">
<div><img class="xiang" src="data:image/jpeg;base64,__IMG1__" alt="双杯磨砂触感区">
<div class="sub">双杯并置 · 右杯腹部内凹哑光磨砂弧面，<b>无孔</b></div></div>
<div><img class="xiang" src="data:image/jpeg;base64,__IMG2__" alt="磨砂触感区近景">
<div class="sub">近景 · 喷砂雾面与亮釉对比（左沿缺口为象层偏差，已登记）</div></div></div>
<div class="sub">原始冻结 PNG 保留平台标记作证，展示层同色遮罩；
URL / gen_id / prompt / seed / sha256 只在 manifest，不进成品页。</div></div>

<div class="card"><h2>② 三维立体模型（拖拽旋转 · T 键切磨砂相）</h2>
<div class="bar"><button id="matte" class="on">磨砂触感层 T</button>
<button id="red">红线</button><button id="spin">自转</button>
<button id="dens">网格密度</button></div>
<div id="stage"><canvas id="gl"></canvas></div>
<div class="sub">外壳 <code>verts</code> 与 v5.3 <b>逐点一致</b>（sha256 可复核）；
赭色虚线＋哑灰点阵只是<b>表面标注层</b>，不参与接缝比 / 展开比 / 三视一致性任何几何计算。</div></div>

<div class="card"><h2>③ 三视图（正 / 侧 / 俯，同源投影）</h2>
<img class="xiang" src="data:image/svg+xml;base64,__SVG__" alt="三视同源矢量图">
<div class="sub"><a href="shouchi_matte/triview.svg">独立 SVG</a> ·
赭色虚线为触感区边界标注，与几何线分色分源；圆器三视一致性 __CONS__。</div></div>

<div class="card"><h2>触感层参数（机器可复算）</h2>
<table><tr><th>项</th><th>值</th><th>口径</th></tr>__PARAMS__</table>
<div class="note"><b>如实口径与象层偏差</b>：__DIV__
<br>全部为生成推断，非实测复原、非真迹；「手感」是设计意图，
机器只证参数窗与形状、不证触觉；不并入 130 器型 registry，既有成果几何逐字节未动。</div></div>
<footer>vector-replica-kit · MIT · 第 52 轮 · 手持弧型磨砂触感层专题</footer></div>
<script>__THREE__</script>
<script>
const M=__MODEL__;
const S={yaw:.62,pitch:.14,radius:1500,red:false,spin:false,dens:1,matte:true};
let renderer,scene,camera,gridObj,boneObj,ptsObj,arcObj;
const COL={grid:0x42536b,bone:0x22262c,red:0xd12f2a,matte:0x8d8f8b,arc:0xb07a45};
function V(j,i){i=(i+M.seg)%M.seg;const k=3*(j*M.seg+i);
 return [M.verts[k],M.verts[k+1],M.verts[k+2]]}
function pairs(stride){const grid=[],bone=[],R=M.rows,Sg=M.seg,
 maj=Math.max(Math.floor(Sg/12),1);
 for(let j=0;j<R-1;j++)for(let i=0;i<Sg;i+=stride){
  const a=V(j,i),b=V(j+1,i);grid.push([a,b]);if(i%maj===0)bone.push([a,b]);}
 for(let j=0;j<R;j++)for(let i=0;i<Sg;i+=stride){
  const a=V(j,i),b=V(j,i+stride);grid.push([a,b]);
  if(j===0||j===R-1)bone.push([a,b]);}
 return {grid:grid,bone:bone};}
function flat(ps){const o=[];ps.forEach(function(p){
 o.push(p[0][0],p[0][1],p[0][2],p[1][0],p[1][1],p[1][2])});return o}
function lineObj(ps,col,op){const g=new THREE.BufferGeometry();
 g.setAttribute("position",new THREE.Float32BufferAttribute(flat(ps),3));
 return new THREE.LineSegments(g,new THREE.LineBasicMaterial(
  {color:col,transparent:true,opacity:op,depthTest:false}));}
function ptsObjMake(ps){const g=new THREE.BufferGeometry();
 g.setAttribute("position",new THREE.Float32BufferAttribute(
  ps.reduce(function(a,p){return a.concat(p)},[]),3));
 return new THREE.Points(g,new THREE.PointsMaterial(
  {color:COL.matte,size:3.2,sizeAttenuation:false,transparent:true,
   opacity:.62,depthTest:false}));}
function arcObjMake(ps){const seg=[];for(let k=0;k<ps.length-1;k++)
 seg.push([ps[k],ps[k+1]]);
 return lineObj(seg,COL.arc,.95);}
function clear3d(){[gridObj,boneObj,ptsObj,arcObj].forEach(function(o){
 if(o){scene.remove(o);o.geometry.dispose();o.material.dispose();}})}
function draw(){clear3d();const p=pairs(S.dens);
 gridObj=lineObj(p.grid,COL.grid,.55);boneObj=lineObj(p.bone,S.red?COL.red:COL.bone,.95);
 scene.add(gridObj);scene.add(boneObj);
 if(S.matte){ptsObj=ptsObjMake(M.touch_points);arcObj=arcObjMake(M.touch_arc);
  scene.add(ptsObj);scene.add(arcObj);}}
function init(){const cv=document.getElementById('gl');
 renderer=new THREE.WebGLRenderer({canvas:cv,antialias:true,alpha:true});
 renderer.setPixelRatio(Math.min(devicePixelRatio,2));
 scene=new THREE.Scene();camera=new THREE.PerspectiveCamera(38,1,.1,20000);
 const st=document.getElementById('stage');
 function rz(){renderer.setSize(st.clientWidth,st.clientHeight,false);
  camera.aspect=st.clientWidth/st.clientHeight;camera.updateProjectionMatrix();}
 rz();addEventListener('resize',rz);draw();
 let drag=false,lx=0,ly=0;
 cv.addEventListener('pointerdown',function(e){drag=true;lx=e.clientX;ly=e.clientY;
  cv.setPointerCapture(e.pointerId);});
 cv.addEventListener('pointerup',function(e){drag=false;});
 cv.addEventListener('pointermove',function(e){if(!drag)return;
  S.yaw+=(e.clientX-lx)*.008;S.pitch+=(e.clientY-ly)*.006;
  S.pitch=Math.max(-1.2,Math.min(1.2,S.pitch));lx=e.clientX;ly=e.clientY;});
 cv.addEventListener('wheel',function(e){e.preventDefault();
  S.radius=Math.max(700,Math.min(4200,S.radius+e.deltaY*.9));},{passive:false});
 document.getElementById('matte').onclick=function(){S.matte=!S.matte;
  this.classList.toggle('on',S.matte);draw();};
 addEventListener('keydown',function(e){if(e.key==='t'||e.key==='T'){
  document.getElementById('matte').click();}});
 document.getElementById('red').onclick=function(){S.red=!S.red;
  this.classList.toggle('on',S.red);draw();};
 document.getElementById('spin').onclick=function(){S.spin=!S.spin;
  this.classList.toggle('on',S.spin);};
 document.getElementById('dens').onclick=function(){S.dens=S.dens===1?2:1;
  this.classList.toggle('on',S.dens===2);draw();};
 function loop(){requestAnimationFrame(loop);if(S.spin)S.yaw+=.006;
  camera.position.set(Math.sin(S.yaw)*S.radius*Math.cos(S.pitch),
   Math.sin(S.pitch)*S.radius,Math.cos(S.yaw)*S.radius*Math.cos(S.pitch));
  camera.lookAt(0,0,0);renderer.render(scene,camera);}
 loop();}
init();
</script></body></html>"""


def build_page(case: dict, svg: str, imgs: list) -> str:
    tl = case["touch_layer"]
    model = {"key": case["key"], "rows": case["rows"], "seg": case["seg"],
             "verts": case["verts"], "touch_points": tl["points_xyz"],
             "touch_arc": tl["arc_xyz"]}
    params = [
        ("类型", tl["kind"], "表面处理层，非开孔"),
        ("窗公式", esc(tl["formula"]), "椭圆窗判定"),
        ("环向 θ0 / 半宽 a", "%.4f / %.4f rad" % (THETA0, A),
         "θ∈[%.4f, %.4f]，对齐默认 yaw=0.62" % (THETA0 - A, THETA0 + A)),
        ("纵向 v0 / 半高 b", "%.4f / %.4f" % (V0, B),
         "v∈[%.2f, %.2f] 腹部" % (V0 - B, V0 + B)),
        ("磨砂点阵", "%d 点 / LCG seed %d" % (tl["points"], LCG_SEED),
         "确定性视觉近似，非物理喷砂"),
        ("边界标注", "%d 段赭色弧线" % ARC_N, "标注层，与几何线分源"),
        ("外壳 sha256", case["sha256_verts"][:16] + "…", "与 v5.3 逐点一致"),
        ("参与几何计算", "否", "接缝比 / 展开比 / 三视一致性均不变"),
    ]
    prow = "".join('<tr><td>%s</td><td>%s</td><td>%s</td></tr>'
                   % (esc(a), esc(b), esc(c)) for a, b, c in params)
    with open(os.path.join(ROOT, "third_party/zhiqi_vendor/three.min.js"),
              encoding="utf-8") as f:
        three = f.read()
    h = (TPL.replace("__CSS__", CSS)
         .replace("__THREE__", three)
         .replace("__MODEL__", json.dumps(model, ensure_ascii=False))
         .replace("__IMG1__", base64.b64encode(open(imgs[0]["path_abs"], "rb")
                                               .read()).decode())
         .replace("__IMG2__", base64.b64encode(open(imgs[1]["path_abs"], "rb")
                                               .read()).decode())
         .replace("__SVG__", base64.b64encode(svg.encode("utf-8")).decode())
         .replace("__RATIO__", "%.4f" % case["unroll_ratio"])
         .replace("__SEAM__", "%.4f" % case["seam_ratio"])
         .replace("__NPTS__", str(tl["points"]))
         .replace("__CORR__", esc(CORRECTION))
         .replace("__CONS__", esc(json.dumps(case["triview_consistency"],
                                             ensure_ascii=False)))
         .replace("__PARAMS__", prow)
         .replace("__DIV__", " ".join(esc(x) for x in DIVERGENCE)))
    off = wire3d.offline_check(h)
    if not off.get("ok"):
        raise SystemExit("shouchi_matte.html 零外链校核失败: %s" % off)
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(h)
    return h


def append_v53_correction() -> bool:
    """被否稿不销毁：v5.3 页只追加一条后续裁决条，其余一字不动。"""
    with open(V53PAGE, encoding="utf-8") as f:
        h = f.read()
    if "后续裁决（第 52 轮）" in h:
        return True  # B122：返回「状态」而非「本轮是否动作」，保证重跑幂等
    tag = ('<div class="note" style="background:#fff3d9;color:#6b4a12">'
           '<b>后续裁决（第 52 轮）</b>：用户明确「中间不是镂空，'
           '是一个手持弧型手感磨砂」。本页「灰色椭圆区」的理解已被'
           '<a href="shouchi_matte.html">手持弧型磨砂触感层专题</a>取代'
           '（supersedes，不销毁本页留证）；外壳几何仍逐点一致、不挖孔。</div>')
    h = h.replace("<footer>", tag + "\n<footer>", 1)
    with open(V53PAGE, "w", encoding="utf-8") as f:
        f.write(h)
    return True


def run() -> dict:
    os.makedirs(OUTDIR, exist_ok=True)
    case = build_case()
    svg = build_triview(case)
    imgs = []
    for rec in AI_RECORDS:
        frozen = os.path.join(ROOT, rec["frozen"])
        if not os.path.exists(frozen):
            raise SystemExit("缺原始冻结象层: %s" % frozen)
        dst = os.path.join(EX, rec["id"] + ".jpg")
        d = zc.make_display(frozen, dst)
        d["path_abs"] = dst
        imgs.append(d)
        rec["frozen_sha256"] = sha(frozen)
        rec["frozen_bytes"] = os.path.getsize(frozen)
        rec["display"] = {k: d[k] for k in ("path", "bytes", "sha256",
                                            "mask_rgb", "mask_box_px_src")}
    h = build_page(case, svg, imgs)
    v53_tag = append_v53_correction()
    man = {
        "version": "5.4", "kind": "touch_layer_matte",
        "track": "新项目 · 手持弧型手感磨砂触感层（第 52 轮）",
        "input": {"path": INPUT_IMAGE,
                  "sha256": sha(INPUT_IMAGE) if os.path.exists(INPUT_IMAGE) else None,
                  "role": "用户贴回的双杯成器图；用户口述裁决为最高优先口径"},
        "correction": CORRECTION,
        "supersedes": "supersedes: examples/v53/manifest.json 中「灰色椭圆区 / 镂空孔」理解；"
                      "v5.3 页面已追加后续裁决条，原页不销毁",
        "ai": AI_RECORDS,
        "geometry": {"path": "examples/v54/case.json",
                     "base": case["base_case"],
                     "profile_points": case["profile_points"],
                     "vertices": case["vertices"], "coords": case["coords"],
                     "sha256_verts": case["sha256_verts"],
                     "sha256_v53_verts": case["sha256_v53_verts"],
                     "shell_identical_to_v53": case["shell_identical_to_v53"],
                     "unroll_ratio": case["unroll_ratio"],
                     "seam_ratio": case["seam_ratio"]},
        "touch_layer": {k: v for k, v in case["touch_layer"].items()
                        if k not in ("points_xyz", "arc_xyz")},
        "products": {
            "page": {"path": "docs/shouchi_matte.html",
                     "bytes": len(h.encode()),
                     "offline": wire3d.offline_check(h)},
            "triview_svg": {"path": "docs/shouchi_matte/triview.svg",
                            "bytes": len(svg.encode()), "sha256": sha(SVG)},
            "v53_correction_present": v53_tag,
        },
        "divergence": DIVERGENCE,
        "registry_130_untouched": True,
        "declaration": "用户裁决为最高优先：中间不是镂空而是手持弧型磨砂触感层；"
                       "外壳 verts 与 v5.3 逐点一致、不挖孔；"
                       "触感层不参与任何几何计算，磨砂点为确定性视觉近似非物理材质；"
                       "URL 只在 manifest 不进成品页；原始冻结图保留平台标记作证、展示层遮罩；"
                       "全部生成推断、非实测非真迹；不宣称审美提升",
    }
    with open(MAN, "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    return man


if __name__ == "__main__":
    r = run()
    tl = r["touch_layer"]
    print("手持弧型磨砂专题：2 张象层 / 外壳 %d 顶点与 v5.3 %s / "
          "触感窗 θ±%.2f v±%.2f / %d 磨砂点 / 三视 %d B / 页 %d B / 零外链 %s"
          % (r["geometry"]["vertices"],
             "逐点一致" if r["geometry"]["shell_identical_to_v53"] else "不一致",
             tl["a"], tl["b"], tl["points"],
             r["products"]["triview_svg"]["bytes"],
             r["products"]["page"]["bytes"],
             r["products"]["page"]["offline"]["ok"]))
