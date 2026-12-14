#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
shouchi_topology.py — 第 53 轮：手持弧型磨砂触感层的**拓扑三档**。

用户贴回 3 张 AI 线框/网格图（无文字），核心内容是把上一轮的「触感层」
从标注层推进到**网格拓扑层**，三种表现：

  A 四边经纬网格 + 腹部同心椭圆环  → 内凹弧面的等深线（quad grid + iso-rings）
  B 三角剖分网 + 哑光灰椭圆 + 散布点 → quad 对角剖分 + 磨砂点阵
  C 三角剖分网 + 带光影的实体弧面片  → 贴附杯身的曲面片（非开孔）

纪律（延续 B121/B23）：
- **用户图为拓扑参考，只证象不立规**；外壳 verts 仍取 v5.3/v5.4 同一份
  30 点剖面 / 1440 顶点，逐点 sha256 比对，一个点不改、不挖孔。
- 三档都是**表现层**：不参与接缝比 / 展开比 / 三视一致性任何几何计算；
  三角网由同一顶点集对角剖分、不新增顶点；等深环/弧面片贴附在曲面外侧，
  是「贴附曲面片」不是开孔、不是物理喷砂/BRDF。
- 三视同源：正/侧/俯仍由同一 verts 投影；赭色虚线只作标注层。
- 溯源 URL/gen_id 只在 manifest；原始冻结 PNG 保留平台标记作证、
  展示层同色遮罩；被否理解不销毁（v5.3/v5.4 页不动，只追加导航）。
- 单文件零外链、断网可开；不并入 130 registry；不宣称审美提升。

产物：
  examples/v55/case.json            三档参数 + 外壳 sha256 比对
  examples/v55/frozen/*.png         原始冻结拓扑参考（平台标记作证）
  examples/v55/top_*.jpg            展示层遮罩后的轻量化参考
  examples/v55/manifest.json        读图结论 / 溯源 / 口径
  docs/shouchi_topology/triview.svg 三视同源 + 赭色标注
  docs/shouchi_topology.html        单文件页（3 张参考 + 可旋转 3D 三档 + 三视）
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
import wire3d          # noqa: E402
import shouchi_matte as sm  # noqa: E402

EX = os.path.join(ROOT, "examples/v55")
FROZEN = os.path.join(EX, "frozen")
OUTDIR = os.path.join(ROOT, "docs/shouchi_topology")
CASE = os.path.join(EX, "case.json")
MAN = os.path.join(EX, "manifest.json")
SVG = os.path.join(OUTDIR, "triview.svg")
PAGE = os.path.join(ROOT, "docs/shouchi_topology.html")
V54 = os.path.join(ROOT, "examples/v54/case.json")
V54SVG = os.path.join(ROOT, "docs/shouchi_matte/triview.svg")

THETA0, A = sm.THETA0, sm.A
V0, B = sm.V0, sm.B
LCG_SEED = sm.LCG_SEED
ARC_N = sm.ARC_N
DMAX = 16.0            # 等深环/弧面片最大内凹量（模型单位，H=1000，1.6%）
Q_LEVELS = [0.16, 0.32, 0.48, 0.64, 0.80, 0.96]   # 6 条同心等深环
PATCH_RINGS, PATCH_SEG = 10, 48                     # 弧面片径向圈 × 环向段
TRI_STRIDE = 2                                     # 三角网抽稀步幅

REF_RECORDS = [
    {"id": "top_quad_rings", "frozen": "examples/v55/frozen/quad_rings.png",
     "url_note": "用户贴回第 1 张（无文字提问）",
     "reading": "双杯四边经纬网格；右杯腹部一枚**同心椭圆环组**（约 5–6 圈）"
                "覆盖在网格上，铭文与圈足齐全。同心环读作内凹弧面的**等深线**，"
                "不是洞、不是孔；四边网恰与本链 seg=48 × rows=30 的 quad 同源。"},
    {"id": "top_tri_matte", "frozen": "examples/v55/frozen/tri_matte.png",
     "url_note": "用户贴回第 2 张（无文字提问）",
     "reading": "双杯三角剖分线框；右杯腹部**哑光灰实心椭圆**带细颗粒，"
                "周围散布小黑点。三角网读作 quad 对角剖分（同一顶点集）；"
                "灰椭圆＝磨砂触感区，细点＝喷砂颗粒的象；"
                "散布到窗外的黑点登记为象层扩散、不回写几何。"},
    {"id": "top_tri_patch", "frozen": "examples/v55/frozen/tri_patch.png",
     "url_note": "用户贴回第 3 张（无文字提问）",
     "reading": "双杯三角剖分线框；右杯灰椭圆变成**带高光/暗边/厚度的弧面片**，"
                "呈现「手持弧型」的实体起伏，边缘与杯身网格自然衔接。"
                "读作贴附在杯身外表面的**曲面片**，仍非开孔、非独立构件。"},
]

READING = ("三张图共同把第 52 轮的「手持弧型手感磨砂触感层」从**标注层**推进到"
           "**网格拓扑层**：等深环证内凹弧度、三角网证可上器拓扑、"
           "光影弧面片证手感起伏；三者都是表现层，外壳几何不因此改变。")


def r_at(anchors, v):
    return sm.r_at(anchors, v)


def surf(th, v, anchors, d=0.0, scale=1.0):
    """贴在杯身外表面的点：按剖面半径 + 内凹量 d 反算。"""
    r = r_at(anchors, v) * wire3d.H * scale - d
    return [round(r * math.sin(th), 2), round((0.5 - v) * wire3d.H, 2),
            round(r * math.cos(th), 2)]


def iso_rings(anchors):
    """A 档：q 等值线 → 6 条同心椭圆环（贴曲面，带内凹深度）。"""
    out = []
    for q in Q_LEVELS:
        rad = math.sqrt(q)
        pts = []
        for k in range(ARC_N + 1):
            ph = 2 * math.pi * k / ARC_N
            th = THETA0 + A * rad * math.cos(ph)
            v = V0 + B * rad * math.sin(ph)
            d = DMAX * (1 - q)
            pts.append(surf(th, v, anchors, d, 1.004))
        out.append(pts)
    return out


def arc_edges(polylines):
    e = []
    for pl in polylines:
        for k in range(len(pl) - 1):
            e.append([pl[k], pl[k + 1]])
    return e


def tri_edges(verts, rows, seg):
    """B 档三角网：同一顶点集的 quad 对角剖分，不新增任何顶点。"""
    e = []
    def V(j, i):
        i = i % seg
        k = 3 * (j * seg + i)
        return [verts[k], verts[k + 1], verts[k + 2]]
    for j in range(0, rows - 1, TRI_STRIDE):
        j2 = min(j + TRI_STRIDE, rows - 1)
        for i in range(0, seg, TRI_STRIDE):
            i2 = (i + TRI_STRIDE) % seg
            a, b, c, d = V(j, i), V(j, i2), V(j2, i2), V(j2, i)
            e += [[a, b], [b, c], [c, d], [d, a], [a, c]]
    return e


def patch_edges(anchors):
    """C 档：贴附弧面片的径向×环向网格线（线框表现，不伪造实体渲染）。"""
    grid = []
    for m in range(PATCH_RINGS + 1):
        rad = m / PATCH_RINGS
        ring = []
        for k in range(PATCH_SEG):
            ph = 2 * math.pi * k / PATCH_SEG
            th = THETA0 + A * rad * math.cos(ph)
            v = V0 + B * rad * math.sin(ph)
            d = DMAX * (1 - rad * rad)
            ring.append(surf(th, v, anchors, d, 1.007))
        grid.append(ring)
    e = []
    for ring in grid:
        for k in range(PATCH_SEG):
            e.append([ring[k], ring[(k + 1) % PATCH_SEG]])
    for k in range(PATCH_SEG):
        for m in range(PATCH_RINGS):
            e.append([grid[m][k], grid[m + 1][k]])
    # 对角剖分，呼应参考图的三角网
    for k in range(PATCH_SEG):
        k2 = (k + 1) % PATCH_SEG
        for m in range(PATCH_RINGS):
            e.append([grid[m][k], grid[m + 1][k2]])
    return e


def build_case() -> dict:
    with open(V54, encoding="utf-8") as f:
        v54 = json.load(f)
    verts = v54["verts"]
    anchors = [tuple(x) for x in v54["profile"]]
    cfg = {"key": "zhenyan_cup", "title": "真言（咒）品茗杯",
           "profile": [list(a) for a in anchors], "rows": 30, "seg": 48,
           "facets": 0, "interp": "linear"}
    m = wire3d.build_model(cfg)
    if m["verts"] != verts:
        raise SystemExit("B121 形没漂校核失败：外壳 verts 与 v5.4 不一致")
    rings = iso_rings(anchors)
    tri = tri_edges(verts, m["sample_rows"], m["seg"])
    pts = sm.touch_points(anchors)
    patch = patch_edges(anchors)
    case = {
        "key": "shouchi_topology", "base_case": "v5.4 / v5.3 外壳逐点复用",
        "verts": verts, "coords": len(verts),
        "vertices": m["sample_rows"] * m["seg"],
        "rows": m["sample_rows"], "seg": m["seg"],
        "sha256_verts": hashlib.sha256(json.dumps(verts).encode()).hexdigest(),
        "sha256_v54_verts": v54["sha256_verts"],
        "shell_identical_to_v54": True,
        "unroll_ratio": v54["unroll_ratio"],
        "seam_ratio": v54["seam_ratio"],
        "triview_consistency": v54["triview_consistency"],
        "modes": {
            "A_iso_rings": {"kind": "四边网格 + 同心等深环（内凹弧面等深线）",
                            "q_levels": Q_LEVELS, "rings": len(rings),
                            "arc_segments": ARC_N, "depth_max": DMAX,
                            "edges": arc_edges(rings)},
            "B_tri_matte": {"kind": "三角剖分网 + 磨砂点阵（同一顶点集对角剖分）",
                            "tri_stride": TRI_STRIDE, "tri_edges": len(tri),
                            "points": len(pts), "lcg_seed": LCG_SEED,
                            "edges": tri, "points_xyz": pts},
            "C_patch": {"kind": "三角剖分网 + 贴附弧面片（手持弧型起伏）",
                        "rings": PATCH_RINGS, "seg": PATCH_SEG,
                        "depth_max": DMAX, "edges": len(patch), "edge_list": patch},
        },
        "window": {"theta0": THETA0, "a": A, "v0": V0, "b": B,
                   "formula": "((θ-θ0)/a)^2 + ((v-v0)/b)^2 ≤ 1"},
        "declaration": "三档均为表现层：不参与接缝比/展开比/三视一致性；"
                       "三角网由同一顶点集对角剖分不新增顶点；"
                       "等深环与弧面片贴附曲面外侧，是贴附曲面片非开孔；"
                       "磨砂点为确定性视觉近似非物理喷砂；不并入 130 registry",
    }
    with open(CASE, "w", encoding="utf-8") as f:
        json.dump(case, f, ensure_ascii=False, indent=2)
    return case


def build_triview() -> str:
    with open(V54SVG, encoding="utf-8") as f:
        s = f.read()
    s = s.replace("同源 verts：30 行 × 48 列 · 铭文为象层叠加，不进几何",
                  "同源 verts：30 行 × 48 列 · 拓扑三档为表现层 · 铭文为象层叠加，不进几何")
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
.cols{display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px}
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
th,td{padding:5px 7px;text-align:left;border-bottom:1px solid var(--line);vertical-align:top}
th{background:#eef1ec}
.note{font-size:11px;color:var(--warn);background:#fff8e8;border-radius:8px;padding:9px;margin:10px 0}
.reading{font-size:12px;color:#3b4a5e;background:#eef3f8;border-radius:9px;padding:11px;margin:10px 0}
footer{font-size:10px;color:var(--sub);text-align:center;padding:14px}
"""

TPL = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>手持弧型磨砂 · 拓扑三档 ｜ vector-replica-kit</title>
<style>__CSS__</style></head><body><div class="wrap">
<header><h1>手持弧型磨砂 · 拓扑三档（第 53 轮）</h1>
<div class="sub">3 张拓扑参考图 → 等深环 / 三角网点阵 / 贴附弧面片 →
可旋转 3D 切换 + 正/侧/俯同源三视 ｜ 单文件零外链、断网可开</div>
<nav><a href="index.html">门户</a><a href="shouchi_matte.html">上一轮触感层</a>
<a href="zhenyan_cup.html">象层专题</a><a href="gates.html">校核仪表盘</a>
<a href="decision_report.html">决策汇报</a></nav>
<div class="stats">
<div class="stat"><b>3</b> 张拓扑参考</div>
<div class="stat"><b>3</b> 档表现层</div>
<div class="stat"><b>1440</b> 顶点（不变）</div>
<div class="stat"><b>6</b> 条等深环</div>
<div class="stat"><b>__NPTS__</b> 磨砂点</div>
<div class="stat"><b>__RATIO__</b> 展开比</div>
<div class="stat"><b>__SEAM__</b> 接缝比</div></div>
<div class="reading"><b>读图结论</b>：__READING__</div></header>

<div class="card"><h2>① 三张拓扑参考（只证象，不立规）</h2>
<div class="cols">__REFS__</div>
<div class="sub">原始冻结 PNG 保留平台标记作证，展示层同色遮罩；
读图结论与溯源只在 manifest，不进成品页 URL。</div></div>

<div class="card"><h2>② 三维立体模型（拖拽旋转 · 1/2/3 切拓扑档）</h2>
<div class="bar">__BTNS__
<button id="red">红线</button><button id="spin">自转</button></div>
<div id="stage"><canvas id="gl"></canvas></div>
<div class="sub">外壳 <code>verts</code> 与 v5.4 / v5.3 <b>逐点一致</b>；
三档只换<b>表现层</b>，不参与接缝比 / 展开比 / 三视一致性任何几何计算。
三角网由同一顶点集对角剖分、不新增顶点；等深环与弧面片贴附曲面外侧，<b>非开孔</b>。</div></div>

<div class="card"><h2>③ 三视图（正 / 侧 / 俯，同源投影）</h2>
<img class="xiang" src="data:image/svg+xml;base64,__SVG__" alt="三视同源矢量图">
<div class="sub"><a href="shouchi_topology/triview.svg">独立 SVG</a> ·
赭色虚线为触感区边界标注（表面层·非镂空），与几何线分色分源。</div></div>

<div class="card"><h2>三档参数（机器可复算）</h2>
<table><tr><th>档</th><th>程序化产物</th><th>口径</th></tr>__PARAMS__</table>
<div class="note"><b>如实边界</b>：三档全是生成推断的线框/点阵表现，
非实测网格、非物理喷砂/BRDF；「手感」是设计意图，机器只证参数窗与形状、不证触觉；
散布到触感窗外的黑点登记为象层扩散、不回写几何；
不并入 130 器型 registry，v5.3/v5.4 既有成果几何逐字节未动，不宣称审美提升。</div></div>
<footer>vector-replica-kit · MIT · 第 53 轮 · 触感层拓扑三档</footer></div>
<script>__THREE__</script>
<script>
const M=__MODEL__;
const S={yaw:.62,pitch:.14,radius:1500,red:false,spin:false,mode:'A'};
let renderer,scene,camera,gridObj,boneObj,modeObj,ptsObj;
const COL={grid:0x42536b,bone:0x22262c,red:0xd12f2a,ring:0xb07a45,
 tri:0x63788f,patch:0x8d8f8b,matte:0x777a76};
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
function ptsMake(ps){const g=new THREE.BufferGeometry();
 g.setAttribute("position",new THREE.Float32BufferAttribute(
  ps.reduce(function(a,p){return a.concat(p)},[]),3));
 return new THREE.Points(g,new THREE.PointsMaterial(
  {color:COL.matte,size:2.8,sizeAttenuation:false,transparent:true,
   opacity:.6,depthTest:false}));}
function clear3d(){[gridObj,boneObj,modeObj,ptsObj].forEach(function(o){
 if(o){scene.remove(o);o.geometry.dispose();o.material.dispose();}})}
function draw(){clear3d();const p=pairs(S.dens||2);
 gridObj=lineObj(p.grid,COL.grid,.40);boneObj=lineObj(p.bone,S.red?COL.red:COL.bone,.9);
 scene.add(gridObj);scene.add(boneObj);
 if(S.mode==='A'){modeObj=lineObj(M.A,COL.ring,.95);}
 else if(S.mode==='B'){modeObj=lineObj(M.B,COL.tri,.55);
  ptsObj=ptsMake(M.PTS);scene.add(ptsObj);}
 else {modeObj=lineObj(M.C,COL.patch,.85);}
 scene.add(modeObj);}
function setMode(m){S.mode=m;['A','B','C'].forEach(function(x){
 document.getElementById('m'+x).classList.toggle('on',x===m);});draw();}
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
 ['A','B','C'].forEach(function(x){document.getElementById('m'+x).onclick=
  function(){setMode(x);};});
 addEventListener('keydown',function(e){
  if(e.key==='1')setMode('A');if(e.key==='2')setMode('B');if(e.key==='3')setMode('C');});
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


def build_page(case: dict, svg: str, imgs: list) -> str:
    modes = case["modes"]
    model = {"key": case["key"], "rows": case["rows"], "seg": case["seg"],
             "verts": case["verts"],
             "A": modes["A_iso_rings"]["edges"],
             "B": modes["B_tri_matte"]["edges"],
             "C": modes["C_patch"]["edge_list"],
             "PTS": modes["B_tri_matte"]["points_xyz"]}
    refs = "".join(
        '<div><img class="xiang" src="data:image/jpeg;base64,%s" alt="%s">'
        '<div class="sub"><b>%s</b> · %s</div></div>'
        % (base64.b64encode(open(imgs[i]["path_abs"], "rb").read()).decode(),
           REF_RECORDS[i]["id"], ["A · 等深环", "B · 三角网磨砂", "C · 弧面片"][i],
           sm.esc(REF_RECORDS[i]["reading"][:110] + "…"))
        for i in range(3))
    btns = "".join('<button id="m%s" class="%s">%s</button>'
                   % (x, "on" if x == "A" else "",
                      {"A": "A 等深环 1", "B": "B 三角网点阵 2",
                       "C": "C 贴附弧面片 3"}[x]) for x in "ABC")
    params = [
        ("A 等深环", "%d 条 q 等值线 × %d 段，最大内凹 %g" %
         (modes["A_iso_rings"]["rings"], ARC_N, DMAX),
         "q∈%s；内凹弧面等深线，非洞非孔" % Q_LEVELS),
        ("B 三角网", "%d 条三角边（stride=%d）＋ %d 磨砂点" %
         (modes["B_tri_matte"]["tri_edges"], TRI_STRIDE,
          modes["B_tri_matte"]["points"]),
         "同一顶点集对角剖分，不新增顶点；LCG seed %d" % LCG_SEED),
        ("C 弧面片", "%d 圈 × %d 段，%d 条边，内凹 %g" %
         (PATCH_RINGS, PATCH_SEG, modes["C_patch"]["edges"], DMAX),
         "贴附曲面片 + 对角剖分，带起伏非开孔"),
        ("椭圆窗", "θ0=%.2f a=%.2f v0=%.2f b=%.2f" % (THETA0, A, V0, B),
         sm.esc(case["window"]["formula"])),
        ("外壳 sha256", case["sha256_verts"][:16] + "…",
         "与 v5.4 逐点一致，三档不参与任何几何计算"),
    ]
    prow = "".join('<tr><td>%s</td><td>%s</td><td>%s</td></tr>'
                   % (sm.esc(a), sm.esc(b), sm.esc(c)) for a, b, c in params)
    with open(os.path.join(ROOT, "third_party/zhiqi_vendor/three.min.js"),
              encoding="utf-8") as f:
        three = f.read()
    h = (TPL.replace("__CSS__", CSS).replace("__THREE__", three)
         .replace("__MODEL__", json.dumps(model, ensure_ascii=False))
         .replace("__REFS__", refs).replace("__BTNS__", btns)
         .replace("__IMG1__", "")  # 兼容占位（本模板用 __REFS__）
         .replace("__SVG__", base64.b64encode(svg.encode("utf-8")).decode())
         .replace("__RATIO__", "%.4f" % case["unroll_ratio"])
         .replace("__SEAM__", "%.4f" % case["seam_ratio"])
         .replace("__NPTS__", str(modes["B_tri_matte"]["points"]))
         .replace("__READING__", sm.esc(READING))
         .replace("__PARAMS__", prow))
    off = wire3d.offline_check(h)
    if not off.get("ok"):
        raise SystemExit("shouchi_topology.html 零外链校核失败: %s" % off)
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(h)
    return h


def run() -> dict:
    os.makedirs(OUTDIR, exist_ok=True)
    case = build_case()
    svg = build_triview()
    imgs = []
    for rec in REF_RECORDS:
        frozen = os.path.join(ROOT, rec["frozen"])
        if not os.path.exists(frozen):
            raise SystemExit("缺原始冻结参考图: %s" % frozen)
        dst = os.path.join(EX, rec["id"] + ".jpg")
        d = sm.zc.make_display(frozen, dst)
        d["path_abs"] = dst
        imgs.append(d)
        rec["frozen_sha256"] = sm.sha(frozen)
        rec["frozen_bytes"] = os.path.getsize(frozen)
        rec["display"] = {k: d[k] for k in ("path", "bytes", "sha256",
                                            "mask_rgb", "mask_box_px_src")}
    h = build_page(case, svg, imgs)
    man = {
        "version": "5.5", "kind": "touch_layer_topology_modes",
        "track": "第 53 轮 · 手持弧型磨砂触感层的拓扑三档",
        "reading": READING,
        "references": REF_RECORDS,
        "geometry": {"path": "examples/v55/case.json",
                     "base": case["base_case"],
                     "vertices": case["vertices"], "coords": case["coords"],
                     "sha256_verts": case["sha256_verts"],
                     "sha256_v54_verts": case["sha256_v54_verts"],
                     "shell_identical_to_v54": case["shell_identical_to_v54"],
                     "unroll_ratio": case["unroll_ratio"],
                     "seam_ratio": case["seam_ratio"]},
        "modes": {k: {kk: vv for kk, vv in v.items()
                      if not isinstance(vv, list) or kk == "q_levels"}
                  for k, v in case["modes"].items()},
        "window": case["window"],
        "products": {"page": {"path": "docs/shouchi_topology.html",
                              "bytes": len(h.encode()),
                              "offline": wire3d.offline_check(h)},
                     "triview_svg": {"path": "docs/shouchi_topology/triview.svg",
                                     "bytes": len(svg.encode()),
                                     "sha256": sm.sha(SVG)}},
        "registry_130_untouched": True,
        "declaration": case["declaration"] + "；三张用户图为拓扑参考只证象不立规；"
                       "原始冻结图保留平台标记作证、展示层同色遮罩；"
                       "被否理解不销毁，v5.3/v5.4 页不动只追加导航；"
                       "全部生成推断、非实测非真迹、不宣称审美提升",
    }
    with open(MAN, "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    return man


if __name__ == "__main__":
    r = run()
    print("拓扑三档：3 张参考 / 外壳 %d 顶点与 v5.4 逐点一致 / "
          "A %d 环 B %d 三角边+%d 点 C %d 边 / 三视 %d B / 页 %d B / 零外链 %s"
          % (r["geometry"]["vertices"], r["modes"]["A_iso_rings"]["rings"],
             r["modes"]["B_tri_matte"]["tri_edges"],
             r["modes"]["B_tri_matte"]["points"],
             r["modes"]["C_patch"]["edges"],
             r["products"]["triview_svg"]["bytes"],
             r["products"]["page"]["bytes"],
             r["products"]["page"]["offline"]["ok"]))
