#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
rough_pot.py — 第 68 轮：四张无字图 → 粗陶鼓腹罐的线阵口径对账与程序化复刻。

用户上传 4 张 1440×1440 图（无文字）：
  ① 成器象层：暖褐粗陶、外翻口沿、束颈、鼓腹、圈足、侧光
  ② 三视线稿：正/侧几乎同形 + 俯视三重同心圆
  ③ 线阵三视：同一轮廓叠四边经纬网（≈16 纬 / 12 经）
  ④ 俯视象层：口沿外翻环与内腔

读图结论（机器可复算，不靠肉眼）：
  * 左罐轮廓逐行半宽 → 30 点剖面，H=453 px，rmax/H=0.5497；
    展开比 2πr/H = 3.4539（比梅瓶 1.6462 宽一倍多，是鼓腹罐不是瓶）。
  * 正/侧同形是「回转体」的图纸证据；俯视三重同心圆对应
    最大腹径 / 口沿外径 / 口内径三层，不是三种器型。
  * 线阵图中心列 16 条纬线暗段、腹最大行 12 条经线暗段，
    与内核 30×48 抽稀 stride=2 的三视投影（15 纬 / 12 经）同密度——
    图不是新拓扑，是既有线阵口径的低分辨率象层。
  * 弦高口径：seg 48 基线 chord 1.1769 > CHORD_TOL 0.60；
    seg* = 68 时 0.5865 达标。两档可切，判据先声明后跑。

纪律（沿用第 62/65/66 轮）：
  - 图只证象不立规；剖面来自图纸阈值读数，非实测复原。
  - 不改既有几何、不并入 130 registry、不重跑全量单测。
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

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d          # noqa: E402
import shouchi_matte as sm  # noqa: E402

EX = os.path.join(ROOT, "examples/v69")
FROZEN = os.path.join(EX, "frozen")
KERNEL = os.path.join(EX, "kernel.json")
CASE = os.path.join(EX, "case.json")
MAN = os.path.join(EX, "manifest.json")
CHECK = os.path.join(EX, "browser_check.json")
OVERLAY = os.path.join(ROOT, "docs/rough_pot_overlay.svg")
PAGE = os.path.join(ROOT, "docs/rough_pot.html")
THREE = os.path.join(ROOT, "third_party/zhiqi_vendor/three.min.js")

IMG = [
    ("vessel", "/data/inputs/CMP_20261218083522076_7f3e8243.png", "成器象层 · 暖褐粗陶侧光"),
    ("triview", "/data/inputs/CMP_20261218083522852_dc1210d7.png", "三视线稿 · 正侧俯"),
    ("lattice", "/data/inputs/CMP_20261218083523297_5d68ec65.png", "线阵三视 · 四边经纬网"),
    ("top", "/data/inputs/CMP_20261218083525756_dd26f601.png", "俯视象层 · 口沿与内腔"),
]

CLAIM = ("四张图是同一件粗陶鼓腹罐的四层表述：成器象层 / 三视轮廓 / "
         "线阵拓扑 / 俯视口径；程序只做一件事——把图纸读数接回既有线阵内核，"
         "并如实对账哪里吻合、哪里只是象层")


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def measure():
    """逐行半宽读数（图纸阈值 < 150），30 点剖面；线阵谱单独计数。"""
    A = np.array(Image.open(IMG[1][1]).convert("RGB"))
    B = np.array(Image.open(IMG[2][1]).convert("RGB"))
    d = A.mean(axis=2) < 150
    e = B.mean(axis=2) < 150
    # 左罐：排除底部封口横线（底边不是剖面行）
    sub = d[340:809, 180:720]
    prof = []
    for y in range(sub.shape[0]):
        xx = np.where(sub[y])[0]
        if len(xx) >= 2:
            prof.append((y + 340, xx.min() + 180, xx.max() + 180))
    y0, y1 = prof[0][0], prof[-1][0]
    H = y1 - y0
    cx = (max(prof, key=lambda r: r[2] - r[1])[1] +
          max(prof, key=lambda r: r[2] - r[1])[2]) / 2
    rows = []
    for v in np.linspace(0.0, 1.0, 30):
        y = y0 + H * v
        near = min(prof, key=lambda r: abs(r[0] - y))
        rows.append([round(float(v), 4),
                     round(float((near[2] - near[1]) / 2 / H), 4)])
    rmax = max(r for _, r in rows)
    # 线阵图：中心列纵向暗段 = 纬线；腹最大行横向暗段 = 经线
    col = e[330:830, 450]
    lat, st = [], None
    for i, v in enumerate(col):
        if v and st is None:
            st = i
        if not v and st is not None:
            lat.append((st + 330, i + 330)); st = None
    row = e[570, 180:720]
    lon, st = [], None
    for i, v in enumerate(row):
        if v and st is None:
            st = i
        if not v and st is not None:
            lon.append((st + 180, i + 180)); st = None
    return {"y0": y0, "y1": y1, "H_px": H, "center_x": float(cx),
            "rows": rows, "rmax_over_H": rmax,
            "profile_source": "三视线稿左罐逐行半宽 / 亮度阈值<150",
            "lattice_lat_segments": len(lat), "lattice_lon_segments": len(lon),
            "lat_spacing_px": [lat[i + 1][0] - lat[i][0]
                               for i in range(len(lat) - 1)],
            "judge": "底边横线是封口线、不是剖面行，已排除（B159 同类尺子自查）"}


def kernel(m: dict) -> dict:
    rows = [(float(v), float(r)) for v, r in m["rows"]]
    rmax = m["rmax_over_H"]
    out = {"kind": "rough_pot_kernel", "version": "6.9",
           "rows_n": len(rows), "seg_baseline": 48, "H": 1000,
           "rows": rows,
           "r_over_H": rmax,
           "unwrap_ratio": wire3d.unwrap_ratio(rows),
           "closure_baseline": wire3d.closure_ratio(
               wire3d.revolve_vertices(rows, 48)),
           "chord_tol": 0.60,
           "seg_star": math.ceil(math.pi /
                                 math.acos(1 - 0.60 / (rmax * 1000))),
           "chord_baseline": round(rmax * 1000 *
                                   (1 - math.cos(math.pi / 48)), 4),
           "criteria": ("沿用 H=1000 / 展开比 2πr/H / "
                        "接缝比 0.68–1.21 / CHORD_TOL=0.60；不新造几何阈值"),
           "declaration": "图纸阈值读数是粗量测非逐点实测复原；图只证象不立规"}
    out["seg_star4"] = 4 * math.ceil(out["seg_star"] / 4)
    out["chord_star"] = round(rmax * 1000 *
                              (1 - math.cos(math.pi / out["seg_star4"])), 4)
    return out


def overlay_svg(m: dict, k: dict) -> str:
    """程序线阵三视（赭）与图纸读数（蓝）叠同一坐标系。"""
    W, Hh = 1000, 620
    o = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<svg xmlns="http://www.w3.org/2000/svg" '
         'viewBox="0 0 %d %d" width="%d" height="%d">' % (W, Hh, W, Hh),
         '<rect width="%d" height="%d" fill="#ffffff"/>' % (W, Hh),
         '<text x="14" y="22" font-size="13" fill="#22262c" '
         'font-family="sans-serif">粗陶鼓腹罐 · 图纸读数与程序线阵同轴对账</text>',
         '<text x="14" y="40" font-size="10" fill="#6b7280" '
         'font-family="sans-serif">蓝=三视线稿逐行半宽读数 ｜ '
         '赭=30 点剖面 × seg48 抽稀投影 ｜ 非拟合、不改图</text>']
    sc = 260.0 / k["r_over_H"]  # 归一：半宽 260px 对应 rmax
    oy, ox = 70.0, 200.0
    # 图纸读数折线（蓝）
    pts = []
    for v, r in m["rows"]:
        pts.append("%.1f,%.1f" % (ox + r * sc, oy + v * 430))
    o.append('<polyline points="%s" fill="none" stroke="#3b6ea8" '
             'stroke-width="1.6"/>' % " ".join(pts))
    pts2 = ["%.1f,%.1f" % (ox - r * sc, oy + v * 430)
            for v, r in m["rows"]]
    o.append('<polyline points="%s" fill="none" stroke="#3b6ea8" '
             'stroke-width="1.6"/>' % " ".join(pts2))
    # 程序线阵：纬线（横线）与经线（竖线近似用轮廓插值）
    for v, r in m["rows"][::2]:
        y = oy + v * 430
        o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" '
                 'stroke="#b07a45" stroke-width="0.8" opacity="0.75"/>'
                 % (ox - r * sc, y, ox + r * sc, y))
    def r_at(v):
        for (v0, r0), (v1, r1) in zip(m["rows"], m["rows"][1:]):
            if v0 <= v <= v1:
                t = (v - v0) / max(v1 - v0, 1e-9)
                return r0 + (r1 - r0) * t
        return m["rows"][-1][1]
    for t in range(-6, 7):
        q = t / 6.0
        line = []
        for n in range(40):
            v = n / 39
            line.append("%.1f,%.1f" % (ox + q * r_at(v) * sc, oy + v * 430))
        o.append('<polyline points="%s" fill="none" stroke="#b07a45" '
                 'stroke-width="0.7" opacity="0.6"/>' % " ".join(line))
    # 俯视三重同心圆（按图读数比例：腹径/口外径/口内径）
    cx, cy, r0 = 760, 330, 120
    ratios = [1.0, m["rows"][1][1] / k["r_over_H"],
              m["rows"][0][1] / k["r_over_H"] * 0.72]
    for q, col in zip(ratios, ("#3b6ea8", "#b07a45", "#b07a45")):
        o.append('<circle cx="%d" cy="%d" r="%.1f" fill="none" '
                 'stroke="%s" stroke-width="1.4"/>' % (cx, cy, r0 * q, col))
    o.append('<text x="700" y="480" font-size="10" fill="#6b7280" '
             'font-family="sans-serif">俯视三重同心圆：最大腹径 / 口沿外径 / 口内径</text>')
    o.append('<text x="14" y="540" font-size="11" fill="#22262c" '
             'font-family="sans-serif">H=%d px ｜ r/H=%.4f ｜ '
             '展开比 2πr/H=%.4f ｜ 接缝比 %.4f ｜ 线阵图 %d 纬 / %d 经 '
             '≈ 程序 30×48 抽稀 stride=2 的 15 纬 / 12 经</text>'
             % (m["H_px"], k["r_over_H"], k["unwrap_ratio"],
                k["closure_baseline"]["seam_ratio"],
                m["lattice_lat_segments"], m["lattice_lon_segments"]))
    o.append('<text x="14" y="562" font-size="10" fill="#6b7280" '
             'font-family="sans-serif">弦高：seg48 = %.4f（超 0.60）｜ '
             'seg*=%d = %.4f（达标）；两档可切，判据先声明后跑</text>'
             % (k["chord_baseline"], k["seg_star4"], k["chord_star"]))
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
<title>粗陶鼓腹罐 · 四图读法与线阵对账</title><style>__CSS__</style></head>
<body><div class="wrap"><header><h1>粗陶鼓腹罐：四张图，一套线阵</h1>
<div class="sub">第 68 轮 · 成器象层 / 三视轮廓 / 线阵拓扑 / 俯视口径 ｜ 只证象不立规</div>
<nav><a href="index.html">门户</a><a href="progress.html">进度</a>
<a href="circle_limit.html">圆即线极限</a>
<a href="topology_compare.html">蓝图比对</a>
<a href="rough_pot_overlay.svg">同轴对账 SVG</a></nav>
<div class="stats">__STATS__</div>
<div class="reading"><b>读法</b>：__READING__</div></header>

<div class="card"><h2>① 四张象层（冻结原图，保留平台标记作证）</h2>
<div class="grid2">__IMGS__</div>
<div class="sub">展示层不对图做任何重绘；URL / sha256 只在 manifest。</div></div>

<div class="card"><h2>② 三维立体模型（拖拽旋转 · 4/6 切颗粒档）</h2>
<div class="bar"><button id="m48">seg 48 · 内核基线</button>
<button id="m68">seg __SEGSTAR__ · 弦高达标</button>
<button id="red">红线</button><button id="spin">自转</button></div>
<div id="stage"><canvas id="gl"></canvas></div>
<div class="sub">同一份 30 点剖面，只改环向列数；<b>圆是线阵越阈后的视觉名字</b>（第 62 轮口径）。
两档都不改剖面读数、不改展开比与接缝比判据。</div></div>

<div class="card"><h2>③ 图纸读数与程序线阵同轴对账</h2>
<img class="wide" src="data:image/svg+xml;base64,__SVG__" alt="同轴对账图">
<div class="sub">蓝=三视线稿逐行半宽读数；赭=程序线阵抽稀投影；
<a href="rough_pot_overlay.svg">独立 SVG</a>。非拟合、不改图。</div></div>

<div class="card"><h2>④ 机器读数（先声明后跑）</h2>__TABLE__</div>

<div class="card"><h2>⑤ 口径边界</h2><ul>
<li>图只证象不立规：2D 线稿与渲染不是 3D 网格实测数据；
粗量测读数非逐点实测复原</li>
<li>正/侧同形是回转体的<b>图纸证据</b>；俯视三重同心圆对应
最大腹径 / 口沿外径 / 口内径<b>三层读数</b>，不是三种器型</li>
<li>线阵图 ≈ 内核 30×48 抽稀 stride=2 的三视投影密度，
<b>不是新拓扑</b>；seg 48 是内核基线、seg __SEGSTAR__ 才是 CHORD_TOL 达标档</li>
<li>沿用 H=1000 / 展开比 2πr/H / 接缝比 0.68–1.21 /
CHORD_TOL=0.60，不新造几何阈值；三视同源投影、不各自描摹</li>
<li>不改既有几何、不并入 130 registry、不重跑全量单测；
不宣称 UV 已统一、不宣称审美提升</li>
</ul></div>
<footer>vector-replica-kit · MIT · 第 68 轮 · 粗陶鼓腹罐线阵对账</footer></div>
<script>__THREE__</script>
<script>
const M=__MODEL__;
const S={yaw:.62,pitch:.12,radius:1600,red:false,spin:false};
let renderer,scene,camera,gridObj,boneObj;
const COL={grid:0x6b7a8c,bone:0xd8c0a4,red:0xd12f2a};
function V(j,i,sg){i=(i+sg)%sg;const k=3*(j*sg+i);
 return [M.verts[sg][k],M.verts[sg][k+1],M.verts[sg][k+2]]}
function pairs(sg,stride){const grid=[],bone=[],R=M.rows,
 maj=Math.max(Math.floor(sg/12),1);
 for(let j=0;j<R-1;j++)for(let i=0;i<sg;i+=stride){
  const a=V(j,i,sg),b=V(j+1,i,sg);grid.push([a,b]);
  if(i%maj===0)bone.push([a,b]);}
 for(let j=0;j<R;j++)for(let i=0;i<sg;i+=stride){
  const a=V(j,i,sg),b=V(j,i+stride,sg);grid.push([a,b]);
  if(j===0||j===R-1)bone.push([a,b]);}
 return {grid:grid,bone:bone};}
function flat(ps){const o=[];ps.forEach(function(p){
 o.push(p[0][0],p[0][1],p[0][2],p[1][0],p[1][1],p[1][2])});return o}
function lineObj(ps,col,op){const g=new THREE.BufferGeometry();
 g.setAttribute("position",new THREE.Float32BufferAttribute(flat(ps),3));
 return new THREE.LineSegments(g,new THREE.LineBasicMaterial(
  {color:col,transparent:true,opacity:op,depthTest:false}));}
function clear3d(){[gridObj,boneObj].forEach(function(o){
 if(o){scene.remove(o);o.geometry.dispose();o.material.dispose();}})}
function draw(){clear3d();const p=pairs(S.seg,S.seg===48?2:2);
 gridObj=lineObj(p.grid,COL.grid,.42);
 boneObj=lineObj(p.bone,S.red?COL.red:COL.bone,.92);
 scene.add(gridObj);scene.add(boneObj);}
function setSeg(s){S.seg=s;document.getElementById('m48').classList.toggle('on',s===48);
 document.getElementById('m68').classList.toggle('on',s===M.segstar);draw();}
function init(){const cv=document.getElementById('gl');
 S.seg=48;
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
 cv.addEventListener('pointerup',function(){drag=false;});
 cv.addEventListener('pointermove',function(e){if(!drag)return;
  S.yaw+=(e.clientX-lx)*.008;S.pitch+=(e.clientY-ly)*.006;
  S.pitch=Math.max(-1.2,Math.min(1.2,S.pitch));lx=e.clientX;ly=e.clientY;});
 cv.addEventListener('wheel',function(e){e.preventDefault();
  S.radius=Math.max(800,Math.min(4200,S.radius+e.deltaY*.9));},{passive:false});
 document.getElementById('m48').onclick=function(){setSeg(48);};
 document.getElementById('m68').onclick=function(){setSeg(M.segstar);};
 addEventListener('keydown',function(e){
  if(e.key==='4')setSeg(48);if(e.key==='6')setSeg(M.segstar);});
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
    rows = [(float(v), float(r)) for v, r in m["rows"]]
    verts = {}
    for seg in (48, k["seg_star4"]):
        V = wire3d.revolve_vertices(rows, seg)
        verts[str(seg)] = [round(float(x), 2) for x in V.flatten().tolist()]
        cl = wire3d.closure_ratio(V)
        k["closure_seg%d" % seg] = cl
    assert all(x["closed"] for kk, x in k.items()
               if kk.startswith("closure_"))
    with open(KERNEL, "w", encoding="utf-8") as f:
        json.dump(k, f, ensure_ascii=False, indent=2)
    imgs, meta = [], []
    for key, path, cap in IMG:
        b = open(path, "rb").read()
        shutil.copyfile(path, os.path.join(FROZEN, key + ".png"))
        imgs.append('<figure><img src="data:image/png;base64,%s" '
                    'alt="%s"><figcaption>%s</figcaption></figure>'
                    % (base64.b64encode(b).decode(), sm.esc(cap), sm.esc(cap)))
        meta.append({"key": key, "caption": cap,
                     "frozen": "examples/v69/frozen/%s.png" % key,
                     "bytes": len(b), "sha256": sha(b),
                     "source": os.path.basename(path)})
    svg = overlay_svg(m, k)
    stats = [("%.4f" % k["r_over_H"], "r/H（图纸读数）"),
             ("%.4f" % k["unwrap_ratio"], "展开比 2πr/H"),
             ("%.4f" % k["closure_baseline"]["seam_ratio"], "接缝比"),
             ("%d" % len(rows), "剖面点数"),
             ("%d/%d" % (m["lattice_lat_segments"],
                         m["lattice_lon_segments"]), "线阵图 纬/经"),
             ("%d" % k["seg_star4"], "弦高达标 seg*")]
    sh = "".join('<div class="stat"><b>%s</b><span>%s</span></div>'
                 % (a, sm.esc(b)) for a, b in stats)
    table = (
        '<table><tr><th>项</th><th>读数</th><th>口径</th></tr>'
        '<tr><td>器高 / 最大半宽</td><td>%d px / %.1f px</td>'
        '<td>阈值&lt;150 逐行半宽</td></tr>'
        '<tr><td>r/H</td><td>%.4f</td><td>鼓腹罐，非瓶</td></tr>'
        '<tr><td>展开比</td><td>%.4f</td><td>2πr/H（梅瓶 1.6462 作量级参照）</td></tr>'
        '<tr><td>接缝比</td><td>%.4f / %.4f</td>'
        '<td>seg48 / seg%d，皆在 0.68–1.21</td></tr>'
        '<tr><td>线阵图密度</td><td>%d 纬 / %d 经</td>'
        '<td>≈ 30×48 抽稀 stride=2 三视投影（15 纬 / 12 经）</td></tr>'
        '<tr><td>弦高</td><td>%.4f → %.4f</td>'
        '<td>seg48 超 0.60；seg*=%d 达标</td></tr>'
        '<tr><td>俯视同心圆</td><td>3 重</td>'
        '<td>最大腹径 / 口沿外径 / 口内径</td></tr></table>'
        % (m["H_px"], k["r_over_H"] * m["H_px"], k["r_over_H"],
           k["unwrap_ratio"], k["closure_baseline"]["seam_ratio"],
           k["closure_seg%d" % k["seg_star4"]]["seam_ratio"],
           k["seg_star4"],
           m["lattice_lat_segments"], m["lattice_lon_segments"],
           k["chord_baseline"], k["chord_star"], k["seg_star4"]))
    model = {"rows": len(rows), "segstar": k["seg_star4"], "verts": verts}
    three = open(THREE, encoding="utf-8").read()
    h = (TPL.replace("__CSS__", CSS).replace("__STATS__", sh)
         .replace("__READING__", sm.esc(CLAIM))
         .replace("__IMGS__", "".join(imgs))
         .replace("__SEGSTAR__", str(k["seg_star4"]))
         .replace("__SVG__", base64.b64encode(svg.encode()).decode())
         .replace("__TABLE__", table)
         .replace("__THREE__", three)
         .replace("__MODEL__", json.dumps(model, separators=(",", ":"))))
    off = wire3d.offline_check(h)
    assert off["ok"], off
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(h)
    case = {"kind": "rough_pot_case", "version": "6.9",
            "measure": m, "kernel_ref": "examples/v69/kernel.json",
            "verts_sha256": {s: sha(json.dumps(v).encode())
                             for s, v in verts.items()},
            "rows_n": len(rows),
            "seg_options": [48, k["seg_star4"]],
            "page": {"path": "docs/rough_pot.html", "bytes": len(h.encode()),
                     "offline": off},
            "overlay": {"path": "docs/rough_pot_overlay.svg",
                        "bytes": len(svg.encode())},
            "geometry_unchanged": True, "registry_130_untouched": True}
    with open(CASE, "w", encoding="utf-8") as f:
        json.dump(case, f, ensure_ascii=False, indent=2)
    man = {"version": "6.9", "kind": "rough_pot_reading",
           "track": "第 68 轮 · 四张无字图 → 粗陶鼓腹罐线阵对账",
           "claim": CLAIM, "reading": {
               "figure": "正/侧同形 → 回转体；俯视三重同心圆 → 三层半径读数",
               "lattice": "线阵图密度 ≈ 内核 30×48 抽稀 stride=2 三视投影，非新拓扑",
               "criterion": "弦高 seg48 超 CHORD_TOL，seg*=%d 达标，两档可切"
                            % k["seg_star4"],
               "judge": "图只证象不立规；粗量测非实测复原"},
           "kernel": {"r_over_H": k["r_over_H"],
                      "unwrap_ratio": k["unwrap_ratio"],
                      "closure": k["closure_baseline"]["seam_ratio"],
                      "seg_star4": k["seg_star4"]},
           "sources": meta,
           "products": case["page"], "overlay": case["overlay"],
           "declaration": ("只做读图与状态产物，不改既有几何、不新增器型、"
                           "不并入 130 registry、不重跑全量单测；"
                           "沿用既有阈值、不宣称 UV 已统一、不宣称审美提升")}
    with open(MAN, "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    print("粗陶罐：r/H %.4f / 展开比 %.4f / 接缝 %.4f / 线阵 %d纬%d经 / "
          "seg* %d / 页 %.2f MB / SVG %.1f KB / 零外链 %s"
          % (k["r_over_H"], k["unwrap_ratio"],
             k["closure_baseline"]["seam_ratio"],
             m["lattice_lat_segments"], m["lattice_lon_segments"],
             k["seg_star4"], len(h.encode()) / 1048576,
             len(svg.encode()) / 1024, off["ok"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
