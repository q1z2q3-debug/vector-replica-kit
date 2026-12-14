#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
independent_track.py — 独立件轨（第 52 轮）：把象层专题档升级为独立件轨。

「独立件推进」的口径：**不并入 130 器型 registry**（候选池已闭合），
而是独立成档、自带几何 / 象层 / 构件 / 三视 / 尺寸 / 溯源台账的件。
本轮立轨并把 INDEP-01（真言品茗杯）的草图要素做成 3 个**独立构件层**：

  P1 铭文带   5 条铭文按草图位置定义为曲面上 (v 区间, 环向角区间, 文字)
              的独立纹饰层；文字只作 HTML 说明层，不进几何（纯器无字）。
  P2 灰椭圆区 草图中央灰椭圆 → 贴附于杯腹前表面的椭圆 patch：
              对椭圆每点 (x,y) 取 z=sqrt(r(y)²−x²) 真贴曲面，
              **不是挖孔**（AI 把灰椭圆渲染成镂空孔已判象层偏差 B23）。
  P3 双杯实例 同一份 verts 的两个实例（左右偏移），各自铭文配置；
              是「茶器组八件器物」的实例层雏形，**不虚构第 2 件器型**。

纪律：
- 三个构件全部由 `case.json` 的同一份 verts 反推，逐点可复算、各自 sha256；
- **外壳 verts 一字不动**，构件只作附加层，闭合性 / 展开比 / 接缝比不变；
- `docs/zhenyan_cup.html`（上一轮成果）**保持逐字节不变**，
  本轮新增独立页 `docs/independent.html`，不覆盖、不合并（B20 纪律）；
- 独立件索引目前只有 INDEP-01 一件，八件器物其余槽位**留空不虚构**；
- 单文件零外链、断网可开，构件开关由 three.js LineSegments 表现。

产物：
  examples/v54/independent_track.json   轨台账
  examples/v54/parts.json               3 构件几何与 sha256
  docs/zhenyan_cup/parts.svg            外壳 + 构件同源三视
  docs/independent.html                 独立件轨页（可旋转 3D + 构件开关 + 台账）
  examples/v54/browser_check.json      chromium 实开验收（由 verify 脚本写）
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
import wire3d        # noqa: E402

EX = os.path.join(ROOT, "examples/v54")
CASE = os.path.join(ROOT, "examples/v53/case.json")
MAN53 = os.path.join(ROOT, "examples/v53/manifest.json")
DOCS = os.path.join(ROOT, "docs")
PARTS_SVG = os.path.join(DOCS, "zhenyan_cup", "parts.svg")
TRACK = os.path.join(EX, "independent_track.json")
PARTS = os.path.join(EX, "parts.json")
PAGE = os.path.join(DOCS, "independent.html")
THREE = os.path.join(ROOT, "third_party/zhiqi_vendor/three.min.js")
OLD_PAGE = os.path.join(DOCS, "zhenyan_cup.html")

SEG = 48
# 草图读数：杯高 1000 模型单位、腹最大半径 349.7；灰椭圆位于腹部中央
# 竖向约 v=0.42..0.72、横向约杯宽 1/3（以 rmax 归一）
ELLIPSE = {"v_center": 0.565, "v_half": 0.145,
           "x_half": 0.30, "z_front": True}
# 铭文带：v=0 口沿 → v=1 圈足，theta 为环向角（0 = +x 方向，正视以 x 为横）
BANDS = [
    {"id": "B1", "cup": "left", "text": "般若波羅蜜多",
     "v0": 0.30, "v1": 0.80, "theta0": -0.20, "theta1": 0.20,
     "vertical": True, "note": "左杯 · 杯身一侧竖排"},
    {"id": "B2", "cup": "right", "text": "大神咒",
     "v0": 0.18, "v1": 0.28, "theta0": -0.42, "theta1": 0.42,
     "vertical": False, "note": "右杯 · 上腹部"},
    {"id": "B3", "cup": "right", "text": "唵嘛呢叭咪吽",
     "v0": 0.78, "v1": 0.88, "theta0": -0.55, "theta1": 0.55,
     "vertical": False, "note": "右杯 · 下腹部"},
    {"id": "B4", "cup": "right", "text": "灰色椭圆区",
     "v0": 0.42, "v1": 0.71, "theta0": -0.30, "theta1": 0.30,
     "vertical": False, "note": "右杯 · 腹部中央（草图）", "patch": True},
    {"id": "B5", "cup": "outside", "text": "大明咒　無上咒",
     "v0": None, "v1": None, "theta0": None, "theta1": None,
     "vertical": False, "note": "画面外注 · 右侧留白", "off_surface": True},
]
INSTANCE_X = 0.62   # 双杯实例偏移 = rmax × 0.62（约 ±217）


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha(p: str) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def load_V(case: dict):
    import numpy as np
    return np.array(case["verts"], dtype=float).reshape(
        case["rows"], case["seg"], 3)


def r_at(V, y: float) -> float:
    """按剖面行线性插值取该高度半径（同源，不外推）。"""
    ys = V[:, 0, 1]
    rr = [float(((V[j, :, 0] ** 2 + V[j, :, 2] ** 2) ** 0.5).max())
          for j in range(V.shape[0])]
    if y >= ys[0]:
        return rr[0]
    if y <= ys[-1]:
        return rr[-1]
    for j in range(len(ys) - 1):
        if ys[j] >= y >= ys[j + 1]:
            t = (ys[j] - y) / (ys[j] - ys[j + 1])
            return rr[j] + t * (rr[j + 1] - rr[j])
    return rr[-1]


def y_at_v(V, v: float) -> float:
    ytop, ybot = float(V[:, 0, 1].max()), float(V[:, 0, 1].min())
    return ytop + (ybot - ytop) * v


def surface_point(V, v: float, theta: float, scale: float = 1.0):
    """曲面上的点：theta 为从 +z 正面量起的横向角（x=r·sinθ, z=r·cosθ）。

    用 +z 作正面是因为正视图投影 (x, −y)，观察者沿 z 轴看。
    """
    y = y_at_v(V, v)
    r = r_at(V, y) * scale
    return [round(r * math.sin(theta), 3), round(y, 3),
            round(r * math.cos(theta), 3)]


def ellipse_patch(V) -> list:
    """P2：贴附杯腹前表面的椭圆 patch 线框（真贴曲面，不挖孔）。"""
    e = ELLIPSE
    cx_v, hv = e["v_center"], e["v_half"]
    yc, yhalf = y_at_v(V, cx_v), abs(y_at_v(V, cx_v + hv) - y_at_v(V, cx_v))
    rmax = max(r_at(V, float(V[j, 0, 1])) for j in range(V.shape[0]))
    xhalf = e["x_half"] * rmax
    pts = []
    for i in range(SEG):
        a = 2 * math.pi * i / SEG
        x = xhalf * math.cos(a)
        y = yc + yhalf * math.sin(a)
        r = r_at(V, y)
        # 曲面贴合：x 已在半径内，求前表面 z
        z = math.sqrt(max(r * r - x * x, 0.0))
        pts.append([round(x, 3), round(y, 3), round(z, 3)])
    center = [0.0, round(yc, 3), round(r_at(V, yc), 3)]
    edges = []
    for p, q in zip(pts, pts[1:] + pts[:1]):
        edges += p + q
    # 径向连线构成 patch 面感（每 6 段一条，不新增外壳边）
    for i in range(0, SEG, 6):
        edges += center + pts[i]
    return {"ring": pts + [pts[0]], "center": center, "edges": edges,
            "x_half": round(xhalf, 3), "y_half": round(yhalf, 3),
            "rmax": round(rmax, 3), "seg": SEG,
            "note": "椭圆逐点 z=sqrt(r(y)²−x²) 贴附前表面；"
                    "是贴附构件而非镂空孔，不参与外壳 verts / 闭合性"}


def band_frame(V, b: dict) -> list:
    """P1：单条铭文带在曲面上的四角闭合框（文字不进几何）。"""
    if b.get("off_surface"):
        return []
    pts = [surface_point(V, b["v0"], b["theta0"]),
           surface_point(V, b["v0"], b["theta1"]),
           surface_point(V, b["v1"], b["theta1"]),
           surface_point(V, b["v1"], b["theta0"])]
    return [c for p, q in zip(pts, pts[1:] + pts[:1]) for c in (p + q)]


def build_parts(case: dict) -> dict:
    V = load_V(case)
    rmax = max(r_at(V, float(V[j, 0, 1])) for j in range(V.shape[0]))
    patch = ellipse_patch(V)
    bands = []
    for b in BANDS:
        edges = band_frame(V, b)
        bands.append({"id": b["id"], "cup": b["cup"], "text": b["text"],
                      "note": b["note"], "off_surface": bool(b.get("off_surface")),
                      "vertical": b["vertical"],
                      "edges": edges,
                      "sha256": sha_bytes(json.dumps(edges).encode())})
    d = {"version": "5.4", "kind": "independent_parts",
         "owner": "INDEP-01", "source": "examples/v53/case.json",
         "shell_sha256_verts": case["sha256_verts"],
         "shell_unchanged": True,
         "p1_bands": {"count": len(bands), "items": bands,
                      "total_edges": sum(len(x["edges"]) // 6 for x in bands),
                      "note": "文字只作 HTML 说明层，不进几何（纯器无字）；"
                              "B5 是画面外注，无曲面框"},
         "p2_ellipse": dict(patch, sha256=sha_bytes(
             json.dumps(patch["edges"]).encode())),
         "p3_instances": {"count": 2, "same_verts": True,
                          "offset_x": round(rmax * INSTANCE_X, 3),
                          "cups": ["left", "right"],
                          "band_map": {"left": ["B1"],
                                       "right": ["B2", "B3", "B4"]},
                          "sha256": sha_bytes(json.dumps(
                              ["left", "right"]).encode()),
                          "note": "同一份 verts 的两个实例偏移并置，"
                                  "不是两件新器型；茶器组其余件留空不虚构"},
         "declaration": "三构件全部由同一份 case.verts 反推、逐点可复算、"
                        "各自 sha256；外壳 verts 一字不动，闭合性/展开比/接缝比不变；"
                        "AI 象层偏差（镂空孔）不回写几何（B23）"}
    with open(PARTS, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    return d


def build_triview(case: dict, parts: dict) -> str:
    """外壳黑线 + 构件赭线，同一归一变换（B46/B56 纪律）。"""
    V = load_V(case)
    tv = wire3d.project_triview(V, stride=8)
    W, Hh, PAD = 3 * 300, 420, 18
    # 统一按外壳三格各自极值归一；构件与外壳共用该变换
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
        cells.append((name, sc, ox, oy))
    proj = {"front": lambda p: (p[0], -p[1]),
            "side": lambda p: (p[2], -p[1]),
            "top": lambda p: (p[0], p[2])}
    labels = {"front": "正视（x, −y）", "side": "侧视（z, −y）",
              "top": "俯视（x, z）"}
    gx = {"front": 0, "side": 300, "top": 600}
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<svg xmlns="http://www.w3.org/2000/svg" '
           'viewBox="0 0 %d %d" width="%d" height="%d">' % (W, Hh, W, Hh),
           '<rect width="%d" height="%d" fill="#ffffff"/>' % (W, Hh)]
    for name, sc, ox, oy in cells:
        out.append('<rect x="%d" y="30" width="299" height="%d" '
                   'fill="none" stroke="#e3e6e0"/>' % (gx[name], Hh - 30))
        out.append('<text x="%d" y="20" font-size="12" fill="#3b6ea8" '
                   'font-family="sans-serif">%s</text>'
                   % (gx[name] + 10, labels[name]))
        for (x1, y1, x2, y2) in tv[name]:
            out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" '
                       'stroke="#42536b" stroke-width="0.45" opacity="0.7"/>'
                       % (x1 * sc + ox, y1 * sc + oy, x2 * sc + ox,
                          y2 * sc + oy))
    # 构件赭线：椭圆 patch + 铭文带框，与外壳共用同一变换
    raw = parts["p2_ellipse"]["edges"] + [
        c for b in parts["p1_bands"]["items"] for c in b["edges"]]
    edges = [raw[i:i + 6] for i in range(0, len(raw), 6)]
    for name, sc, ox, oy in cells:
        f = proj[name]
        for e in edges:
            x1, y1 = f(e[0:3]); x2, y2 = f(e[3:6])
            out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" '
                       'stroke="#9b5b3d" stroke-width="0.8" opacity="0.9"/>'
                       % (x1 * sc + ox, y1 * sc + oy, x2 * sc + ox,
                          y2 * sc + oy))
    out.append('<text x="10" y="%d" font-size="10" fill="#8a6d3b" '
               'font-family="sans-serif">黑=外壳同源投影 · 赭=3 独立构件层 · '
               '铭文只作叠加说明层，不进几何</text>' % (Hh - 10))
    out.append("</svg>")
    s = "\n".join(out)
    with open(PARTS_SVG, "w", encoding="utf-8") as f:
        f.write(s)
    return s


CSS = """
:root{--bg:#f5f6f3;--ink:#22262c;--sub:#6b7280;--line:#e3e6e0;
 --blue:#3b6ea8;--warn:#8a6d3b;--ochre:#9b5b3d}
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
#stage{width:100%;height:460px;background:#fbfcf9;border:1px solid var(--line);
 border-radius:8px;position:relative}
#gl{width:100%;height:100%;display:block;touch-action:none}
.bar{display:flex;gap:6px;flex-wrap:wrap;margin:8px 0}
button{font-size:12px;padding:6px 11px;border:1px solid var(--line);
 border-radius:7px;background:#fff;cursor:pointer}
button.on{background:var(--blue);color:#fff;border-color:var(--blue)}
table{width:100%;border-collapse:collapse;font-size:12px}
th,td{padding:5px 7px;text-align:left;border-bottom:1px solid var(--line)}
th{background:#eef1ec}.ochre{color:var(--ochre)}
.note{font-size:11px;color:var(--warn);background:#fff8e8;border-radius:8px;padding:9px;margin:10px 0}
footer{font-size:10px;color:var(--sub);text-align:center;padding:14px}
"""

TPL = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>独立件轨 · INDEP-01 真言品茗杯 ｜ vector-replica-kit</title>
<style>__CSS__</style></head><body><div class="wrap">
<header><h1>独立件轨 · INDEP-01 真言品茗杯</h1>
<div class="sub">不并入 130 器型 registry ｜ 独立成档、自带几何/象层/构件/三视/尺寸/溯源 ｜
3 个独立构件层各自 sha256 可复算，<b>外壳 verts 一字不动</b></div>
<nav><a href="index.html">门户</a><a href="zhenyan_cup.html">INDEP-01 象层专题页</a>
<a href="gates.html">校核仪表盘</a><a href="engineering_v51.html">130 件工程图册</a>
<a href="decision_report.html">决策汇报</a></nav>
<div class="stats"><div class="stat"><b>1</b> 件独立件</div>
<div class="stat"><b>3</b> 独立构件层</div>
<div class="stat"><b>5</b> 条铭文带</div>
<div class="stat"><b>2</b> 实例并置</div>
<div class="stat"><b>1440</b> 顶点</div>
<div class="stat"><b>__RATIO__</b> 展开比</div>
<div class="stat"><b>__SEAM__</b> 接缝比</div></div></header>

<div class="card"><h2>① 独立件 3D（拖拽旋转 · 构件开关）</h2>
<div class="bar"><button id="p1">P1 铭文带</button><button id="p2">P2 灰椭圆贴附</button>
<button id="p3">P3 双杯实例</button><button id="spin">自转</button></div>
<div id="stage"><canvas id="gl"></canvas></div>
<div class="sub">黑线=外壳同源 verts；<span class="ochre">赭线</span>=独立构件层。
P2 椭圆逐点 z=sqrt(r(y)²−x²) 真贴杯腹前表面，<b>不是挖孔</b>。</div></div>

<div class="card"><h2>② 构件三视（黑=外壳 · 赭=构件，同一归一变换）</h2>
<img style="width:100%;border-radius:8px" alt="构件三视"
 src="data:image/svg+xml;base64,__SVG__">
<div class="sub"><a href="zhenyan_cup/parts.svg">独立 SVG</a> ·
正/侧/俯全部由同一 3D 顶点集投影，构件与外壳共用同一变换（B46/B56）。</div></div>

<div class="card"><h2>③ 构件台账</h2>
<table><tr><th>层</th><th>内容</th><th>边/环数</th><th>sha256 前 12</th></tr>__ROWS__</table>
<h2>④ 铭文带（文字只作叠加说明层，不进几何）</h2>
<table><tr><th>ID</th><th>杯位</th><th>内容</th><th>位置</th></tr>__BANDS__</table></div>

<div class="card"><h2>⑤ 独立件轨索引（茶器组八件器物）</h2>
<table><tr><th>编号</th><th>名称</th><th>状态</th></tr>__TRACK__</table>
<div class="note"><b>口径</b>：本轮只立 INDEP-01 一件，
八件器物其余槽位<b>留空不虚构</b>；P3 双杯是同一份 verts 的两个实例，
不是两件新器型。上一轮 <code>docs/zhenyan_cup.html</code> 保持逐字节不变，
本页独立成档、不覆盖不合并（B20）。AI 象层只证象不立规（B23），
灰椭圆被渲染成镂空孔已登记为偏差、不回写几何。
全部生成推断、非实测非真迹，不宣称审美提升。</div></div>
<footer>vector-replica-kit · MIT · 第 52 轮 · 独立件轨</footer></div>
<script>__THREE__</script>
<script>
const M=__MODEL__;const P=__PARTS__;
const S={yaw:.62,pitch:.14,radius:1500,spin:false,p1:false,p2:false,p3:false};
let renderer,scene,camera,objs=[];
const COL={grid:0x42536b,bone:0x22262c,ochre:0x9b5b3d};
function V(m,j,i,dx){i=(i+M.seg)%M.seg;const k=3*(j*M.seg+i);
 return [m.verts[k]+dx,m.verts[k+1],m.verts[k+2]]}
function pairs(m,dx){const grid=[],bone=[],R=M.rows,Sg=M.seg,
 maj=Math.max(Math.floor(Sg/12),1);
 for(let j=0;j<R-1;j++)for(let i=0;i<Sg;i+=2){
  const a=V(m,j,i,dx),b=V(m,j+1,i,dx);grid.push([a,b]);
  if(i%maj===0)bone.push([a,b]);}
 for(let j=0;j<R;j++)for(let i=0;i<Sg;i+=2){
  const a=V(m,j,i,dx),b=V(m,j,i+2,dx);grid.push([a,b]);
  if(j===0||j===R-1)bone.push([a,b]);}
 return {grid:grid,bone:bone};}
function flat(ps){const o=[];ps.forEach(function(p){
 o.push(p[0][0],p[0][1],p[0][2],p[1][0],p[1][1],p[1][2])});return o}
function lineObj(ps,col,op){const g=new THREE.BufferGeometry();
 g.setAttribute("position",new THREE.Float32BufferAttribute(flat(ps),3));
 return new THREE.LineSegments(g,new THREE.LineBasicMaterial(
  {color:col,transparent:true,opacity:op,depthTest:false}));}
function fromEdges(e,dx){const ps=[];for(let i=0;i<e.length;i+=6)
 ps.push([[e[i]+dx,e[i+1],e[i+2]],[e[i+3]+dx,e[i+4],e[i+5]]]);return ps}
function clear3d(){objs.forEach(function(o){scene.remove(o);
 o.geometry.dispose();o.material.dispose();});objs=[];}
function add(ps,col,op){const o=lineObj(ps,col,op);scene.add(o);objs.push(o);}
function draw(){clear3d();
 const dxs=S.p3?[P.offset_x,-P.offset_x]:[0];
 dxs.forEach(function(dx){const p=pairs(M,dx);
  add(p.grid,COL.grid,.5);add(p.bone,COL.bone,.9);});
 // P3 双杯实例：各自的铭文带归属
 if(S.p1){dxs.forEach(function(dx,ix){
  const cup=S.p3?(ix===0?"left":"right"):"both";
  P.bands.forEach(function(b){if(S.p3&&b.cup!==cup&&!b.off_surface)return;
   if(b.edges.length)add(fromEdges(b.edges,dx),COL.ochre,.95);});});}
 // P2 灰椭圆贴附：始终归右杯（草图右杯腹部中央）
 if(S.p2){const dx=S.p3?-P.offset_x:0;
  add(fromEdges(P.ellipse_edges,dx),COL.ochre,.95);}
}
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
 ['p1','p2','p3','spin'].forEach(function(id){
  document.getElementById(id).onclick=function(){S[id]=!S[id];
   this.classList.toggle('on',S[id]);if(id!=='spin')draw();};});
 function loop(){requestAnimationFrame(loop);if(S.spin)S.yaw+=.006;
  camera.position.set(Math.sin(S.yaw)*S.radius*Math.cos(S.pitch),
   Math.sin(S.pitch)*S.radius,Math.cos(S.yaw)*S.radius*Math.cos(S.pitch));
  camera.lookAt(0,0,0);renderer.render(scene,camera);}
 loop();}
init();
</script></body></html>"""


def build_page(case: dict, parts: dict, svg: str, track: dict) -> str:
    model = {"key": case["key"], "rows": case["rows"], "seg": case["seg"],
             "verts": case["verts"]}
    pdata = {"offset_x": parts["p3_instances"]["offset_x"],
             "ellipse_edges": parts["p2_ellipse"]["edges"],
             "bands": [{"id": b["id"], "cup": b["cup"],
                        "off_surface": b["off_surface"],
                        "edges": b["edges"]}
                       for b in parts["p1_bands"]["items"]]}
    rows = [
        ("P1 铭文带", "5 条曲面框（B5 画面外注无框）",
         parts["p1_bands"]["total_edges"],
         sha_bytes(json.dumps([b["sha256"] for b in
                               parts["p1_bands"]["items"]]).encode())[:12]),
        ("P2 灰椭圆贴附", "48 段椭圆环 + 8 径向线，逐点贴曲面",
         len(parts["p2_ellipse"]["edges"]) // 6,
         parts["p2_ellipse"]["sha256"][:12]),
        ("P3 双杯实例", "同一 verts 两实例，偏移 ±%.1f"
         % parts["p3_instances"]["offset_x"], 2,
         parts["p3_instances"]["sha256"][:12]),
    ]
    rh = "".join('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>'
                 % (esc(a), esc(b), c, d) for a, b, c, d in rows)
    bh = "".join('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>'
                 % (esc(b["id"]), esc(b["cup"]), esc(b["text"]),
                    esc(b["note"]))
                 for b in parts["p1_bands"]["items"])
    th = "".join('<tr><td>%s</td><td>%s</td><td>%s</td></tr>'
                 % (esc(x["id"]), esc(x["name"]), esc(x["status"]))
                 for x in track["pieces"])
    with open(THREE, encoding="utf-8") as f:
        three = f.read()
    h = (TPL.replace("__CSS__", CSS)
         .replace("__THREE__", three)
         .replace("__MODEL__", json.dumps(model, ensure_ascii=False))
         .replace("__PARTS__", json.dumps(pdata, ensure_ascii=False))
         .replace("__SVG__", base64.b64encode(svg.encode("utf-8")).decode())
         .replace("__RATIO__", "%.4f" % case["unroll_ratio"])
         .replace("__SEAM__", "%.4f" % case["seam"]["seam_ratio"])
         .replace("__ROWS__", rh).replace("__BANDS__", bh)
         .replace("__TRACK__", th))
    off = wire3d.offline_check(h)
    if not off.get("ok"):
        raise SystemExit("independent.html 零外链校核失败: %s" % off)
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(h)
    return h


def build_track(case: dict, parts: dict, svg: str, h: str) -> dict:
    with open(MAN53, encoding="utf-8") as f:
        m53 = json.load(f)
    d = {"version": "5.4", "kind": "independent_track",
         "track": "独立件轨 · 不并入 130 器型 registry（候选池已闭合）",
         "pieces": [
             {"id": "INDEP-01", "name": "真言（咒）品茗杯",
              "status": "已立档 · 象层专题 + 3 独立构件层",
              "source": "用户手绘草图（茶器组 · 八件器物）",
              "case": "examples/v53/case.json",
              "manifest": "examples/v53/manifest.json",
              "pages": ["docs/zhenyan_cup.html", "docs/independent.html"],
              "parts": "examples/v54/parts.json"},
             {"id": "INDEP-02..08", "name": "茶器组其余器物",
              "status": "留空 · 待用户给图，不虚构", "source": None,
              "case": None, "manifest": None, "pages": [], "parts": None},
         ],
         "counts": {"pieces": 1, "parts": 3, "bands": 5, "instances": 2,
                    "vertices": case["rows"] * case["seg"],
                    "coords": len(case["verts"])},
         "parts_sha256": {
             "P1": sha_bytes(json.dumps(
                 [b["sha256"] for b in parts["p1_bands"]["items"]]).encode()),
             "P2": parts["p2_ellipse"]["sha256"],
             "P3": parts["p3_instances"]["sha256"]},
         "old_page_untouched": {
             "path": "docs/zhenyan_cup.html", "sha256": sha(OLD_PAGE),
             "note": "上一轮成果逐字节不变，本轮独立成页、不覆盖不合并"},
         "products": {
             "page": {"path": "docs/independent.html",
                      "bytes": len(h.encode()),
                      "offline": wire3d.offline_check(h)},
             "triview": {"path": "docs/zhenyan_cup/parts.svg",
                         "bytes": len(svg.encode()), "sha256": sha(PARTS_SVG)},
             "parts": {"path": "examples/v54/parts.json",
                       "bytes": os.path.getsize(PARTS)}},
         "ai_xiang": {"count": len(m53["ai"]),
                      "provenance_only_in_manifest": True,
                      "note": "象层只证象不立规；URL 不进任何成品页"},
         "declaration": "独立件不并入 130 registry；三构件由同一份 verts 反推、"
                        "各自 sha256、外壳一字不动；灰椭圆按草图补成贴附构件而非镂空孔；"
                        "八件器物其余槽位留空不虚构；"
                        "全部生成推断、非实测非真迹；不宣称审美提升"}
    with open(TRACK, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    return d


def run() -> dict:
    os.makedirs(EX, exist_ok=True)
    with open(CASE, encoding="utf-8") as f:
        case = json.load(f)
    before = sha(OLD_PAGE)
    parts = build_parts(case)
    svg = build_triview(case, parts)
    # 先写占位 track 供页面索引渲染
    track = {"pieces": [
        {"id": "INDEP-01", "name": "真言（咒）品茗杯",
         "status": "已立档 · 象层专题 + 3 独立构件层"},
        {"id": "INDEP-02..08", "name": "茶器组其余器物",
         "status": "留空 · 待用户给图，不虚构"}]}
    h = build_page(case, parts, svg, track)
    if sha(OLD_PAGE) != before:
        raise SystemExit("上一轮 zhenyan_cup.html 被意外改动，停止")
    return build_track(case, parts, svg, h)


if __name__ == "__main__":
    r = run()
    print("独立件轨：%d 件 / 3 构件 / 5 铭文带 / 2 实例 / "
          "构件三视 %d B / 独立页 %d B / 旧页 sha %s / 零外链 %s"
          % (r["counts"]["pieces"], r["products"]["triview"]["bytes"],
             r["products"]["page"]["bytes"],
             r["old_page_untouched"]["sha256"][:12],
             r["products"]["page"]["offline"]["ok"]))
