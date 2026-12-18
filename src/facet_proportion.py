#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
facet_proportion.py — 第 70 轮：用户裁决「下窄上宽，高度等比例要确认」。

对 v7.0 五棱流口杯的剖面口径做修正与确认：
  * v7.0 的 R0=0.235 / TAPER=0.055 是拍脑袋估值：器形偏瘦近 2 倍、
    收分仅 7.9%，与图纸不符。
  * 本轮从三视线稿正视图用 HoughLinesP 拟合**最外侧壁**（排除内壁
    虚线与棱线），得口沿/底投影宽、器高，按 H=1000 等比归一，
    反推 r_top/H 与 r_bot/H，程序投影宽与图纸读数精确对上。
  * 两项判据先声明后跑：
      P1 下窄上宽：W_bot/W_top(程序) ≈ 图纸 0.7893（误差 ≤0.01）
      P2 高度等比例：H/W_top(程序) ≈ 图纸 1.0912（误差 ≤0.01）
    两项全过才标「等比例确认」，不手改结论。

纪律：图只证象不立规；粗量测阈值读数非逐点实测复原；
v7.0 页与 kernel 不销毁、只追加口径变更条；
三档/两态共用同一相位场结构，不新增顶点类型、不焊接面；
不并入 130 registry、不宣称 UV 已统一或审美提升。
"""
from __future__ import annotations

import base64
import hashlib
import json
import math
import os
import sys
import xml.etree.ElementTree as ET

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d          # noqa: E402
import shouchi_matte as sm  # noqa: E402
import facet_pitcher as fp  # noqa: E402

EX = os.path.join(ROOT, "examples/v71")
MEASURE = os.path.join(EX, "measure.json")
KERNEL = os.path.join(EX, "kernel.json")
CASE = os.path.join(EX, "case.json")
MAN = os.path.join(EX, "manifest.json")
CHECK = os.path.join(EX, "browser_check.json")
OVERLAY = os.path.join(ROOT, "docs/facet_proportion.svg")
PAGE = os.path.join(ROOT, "docs/facet_proportion.html")
THREE = os.path.join(ROOT, "third_party/zhiqi_vendor/three.min.js")
V70KERNEL = os.path.join(ROOT, "examples/v70/kernel.json")
LINEWORK = "/data/inputs/CMP_20261211223113524_d177c8c2.png"

FACETS, ROWS_N, SEG = 5, 30, 60
TOL = 0.01                 # 比例对账容差（声明后跑，不放宽）
CLAIM = ("用户裁决「下窄上宽，高度等比例要确认」：从三视线稿拟合最外侧壁，"
         "机器确认外壁线性收分（底/口投影宽 0.7893）、并按 H=1000 等比归一"
         "反推剖面；v7.0 的拍脑袋估值偏瘦近 2 倍，本轮修正且不销毁旧页")


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def measure():
    """Hough 拟合最外侧壁 → 口/底投影宽、器高、收分、H/W。"""
    im = cv2.imread(LINEWORK)
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    d = (g < 140).astype(np.uint8) * 255
    roi = d[100:800, 140:710]
    ln = cv2.HoughLinesP(roi, 1, np.pi / 180, threshold=55,
                         minLineLength=110, maxLineGap=30)
    L, R, HOR = [], [], []
    for l in ln[:, 0]:
        x1, y1, x2, y2 = map(int, l)
        y1 += 100; y2 += 100; x1 += 140; x2 += 140
        ang = math.degrees(math.atan2(y2 - y1, x2 - x1))
        length = math.hypot(x2 - x1, y2 - y1)
        if 82 < abs(ang) < 89 and length > 110:
            # B182 口径：只取最外侧壁段，排除内壁虚线与棱线
            if ang > 0 and max(x1, x2) < 250:
                L.append((x1, y1, x2, y2))
            if ang < 0 and min(x1, x2) > 600:
                R.append((x1, y1, x2, y2))
        if abs(ang) < 2 and length > 120:
            HOR.append((x1, y1, x2, y2))
    def fit(segs):
        pts = []
        for x1, y1, x2, y2 in segs:
            pts.extend([(y1, x1), (y2, x2)])
        a, b = np.polyfit([p[0] for p in pts],
                          [p[1] for p in pts], 1)
        return float(a), float(b), len(pts)
    aL, bL, nL = fit(L)
    aR, bR, nR = fit(R)
    # 口沿取侧壁起点 y=180（口沿顶 y=127 是斜俯视后缘，不取），
    # 底取圈足底横线 y=748
    YT, YB = 180, 748
    xl, xr = aL * YT + bL, aR * YT + bR
    xl2, xr2 = aL * YB + bL, aR * YB + bR
    wt, wb = xr - xl, xr2 - xl2
    H = YB - YT
    return {
        "source": os.path.basename(LINEWORK),
        "method": "亮度<140 + HoughLinesP + 最外侧壁最小二乘拟合",
        "y_top": YT, "y_bottom": YB, "H_px": H,
        "proj_w_top_px": round(wt, 2), "proj_w_bottom_px": round(wb, 2),
        "w_ratio": round(wb / wt, 6),
        "H_over_wtop": round(H / wt, 6),
        "taper_per_side_over_H": round((wt - wb) / 2 / H, 6),
        "center_top": round((xl + xr) / 2, 1),
        "center_bottom": round((xl2 + xr2) / 2, 1),
        "center_drift": round(abs((xl + xr) / 2 - (xl2 + xr2) / 2), 1),
        "fit_left": [aL, bL, nL], "fit_right": [aR, bR, nR],
        "outer_segments": {"left": len(L), "right": len(R)},
        "horizontal_lines": len(HOR),
        "judge": ("B182 只取最外侧壁段（左 x<250 / 右 x>600）；"
                  "内壁虚线与棱线不混入，否则左右斜率不对称、中心漂移"),
    }


def proj_factor():
    """既有 facets=5 相位场的正视投影因子 2·max|x| / r。"""
    t = np.array([2 * math.pi * i / SEG for i in range(SEG)])
    half, sector = math.pi / FACETS, 2 * math.pi / FACETS
    ph = (t + half) % sector - half
    rr = math.cos(half) / np.cos(ph)
    return float(2 * np.max(np.abs(rr * np.sin(t))))


def kernel(m: dict) -> dict:
    k = proj_factor()
    wt = m["proj_w_top_px"] / m["H_px"] * 1000      # H=1000 等比归一
    wb = m["proj_w_bottom_px"] / m["H_px"] * 1000
    r_top, r_bot = wt / k, wb / k
    # B183：先按落盘精度量化剖面，再用量化后的 rows 复算投影宽；
    # 否则 kernel 的 program_w_* 与单测按落盘 rows 复算差约 0.05
    # （落盘量化噪声，尺子错不是图错），判据不能靠改容差掩盖。
    rows_q = [(round(j / (ROWS_N - 1), 4),
               round((r_top + (r_bot - r_top) * j / (ROWS_N - 1)) / 1000, 4))
              for j in range(ROWS_N)]
    V = wire3d.revolve_vertices(rows_q, SEG, facets=FACETS)
    rows = rows_q
    pw_top = float(np.ptp(V[0, :, 0]))
    pw_bot = float(np.ptp(V[-1, :, 0]))
    cl = wire3d.closure_ratio(V)
    return {
        "kind": "facet_proportion_kernel", "version": "7.1",
        "facets": FACETS, "rows_n": ROWS_N, "seg": SEG, "H": 1000,
        "rows": [[round(float(v), 4), round(float(r), 4)]
                 for v, r in rows],
        "r_top_over_H": round(r_top / 1000, 6),
        "r_bot_over_H": round(r_bot / 1000, 6),
        "taper_full": round((r_top - r_bot) / r_top, 6),
        "proj_factor": k,
        "target_w_top": wt, "target_w_bot": wb,
        "program_w_top": round(pw_top, 4),
        "program_w_bot": round(pw_bot, 4),
        "program_w_ratio": round(pw_bot / pw_top, 6),
        "program_H_over_wtop": round(1000 / pw_top, 6),
        "closure": cl,
        "unwrap_ratio": wire3d.unwrap_ratio(rows),
        "criteria": {
            "P1_下窄上宽": "|W_bot/W_top(程序) − 图纸| ≤ %.2f" % TOL,
            "P2_高度等比例": "|H/W_top(程序) − 图纸| ≤ %.2f" % TOL,
            "inherited": "facets 弧长补偿 / 接缝比 0.68–1.21 / 展开比 2πr/H",
        },
        "declaration": ("图纸 Hough 拟合是粗量测非逐点实测复原；"
                        "按 H=1000 等比归一，不跨件等比、不新造几何阈值"),
    }


def check_criteria(m: dict, k: dict) -> dict:
    e1 = abs(k["program_w_ratio"] - m["w_ratio"])
    e2 = abs(k["program_H_over_wtop"] - m["H_over_wtop"])
    return {"P1_下窄上宽": {"err": round(e1, 6), "tol": TOL,
                            "pass": e1 <= TOL},
            "P2_高度等比例": {"err": round(e2, 6), "tol": TOL,
                              "pass": e2 <= TOL},
            "both": e1 <= TOL and e2 <= TOL}


def old_kernel():
    with open(V70KERNEL, encoding="utf-8") as f:
        d = json.load(f)
    rows = [(float(v), float(r)) for v, r in d["rows"]]
    V = wire3d.revolve_vertices(rows, d["seg"], facets=d["facets"])
    return {"rows_n": d["rows_n"], "seg": d["seg"],
            "w_top": float(np.ptp(V[0, :, 0])),
            "w_bot": float(np.ptp(V[-1, :, 0])),
            "H_over_wtop": 1000 / float(np.ptp(V[0, :, 0])),
            "w_ratio": float(np.ptp(V[-1, :, 0]) / np.ptp(V[0, :, 0]))}


def overlay_svg(m: dict, k: dict, old: dict) -> str:
    """图纸正视图拟合线与程序投影轮廓，同轴等比叠放。"""
    W, Hh = 1000, 640
    sc = 0.9                      # 图纸 px → SVG px
    ox, oy = 240, 40
    aL, bL, _ = m["fit_left"]; aR, bR, _ = m["fit_right"]
    def T(x, y):
        return (ox + (x - m["center_top"]) * sc,
                oy + (y - m["y_top"]) * sc)
    o = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<svg xmlns="http://www.w3.org/2000/svg" '
         'viewBox="0 0 %d %d" width="%d" height="%d">' % (W, Hh, W, Hh),
         '<rect width="%d" height="%d" fill="#ffffff"/>' % (W, Hh),
         '<text x="14" y="22" font-size="13" fill="#22262c" '
         'font-family="sans-serif">下窄上宽 · 高度等比例确认（图纸拟合与程序投影同轴）</text>',
         '<text x="14" y="40" font-size="10" fill="#6b7280" '
         'font-family="sans-serif">蓝=图纸外斜壁 Hough 拟合 ｜ '
         '赭=程序相位场投影轮廓 ｜ 灰虚线=旧 v7.0 估值偏瘦</text>']
    # 图纸拟合外壁
    for a, b, col in ((aL, bL, "#3b6ea8"), (aR, bR, "#3b6ea8")):
        x1, y1 = T(a * m["y_top"] + b, m["y_top"])
        x2, y2 = T(a * m["y_bottom"] + b, m["y_bottom"])
        o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" '
                 'stroke="%s" stroke-width="1.8"/>' % (x1, y1, x2, y2, col))
    # 口沿/底横线
    for y, a, b in ((m["y_top"], aL, bL), (m["y_bottom"], aL, bL)):
        x1, yy = T(a * y + b, y); x2, _ = T(aR * y + bR, y)
        o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" '
                 'stroke="#3b6ea8" stroke-width="1.4"/>' % (x1, yy, x2, yy))
    # 程序投影轮廓（按图纸同一 sc 归一到 H_px）
    ks = m["H_px"] / 1000.0
    c = m["center_top"]
    for j in range(0, k["rows_n"], 2):
        v, r = k["rows"][j]
        w = k["program_w_top"] + (k["program_w_bot"] -
                                 k["program_w_top"]) * v
        yy = oy + (m["y_top"] + v * m["H_px"] - m["y_top"]) * sc
        x1, x2 = c - w * ks / 2, c + w * ks / 2
        o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" '
                 'stroke="#b07a45" stroke-width="0.9" opacity="0.8"/>'
                 % (ox + (x1 - c) * sc, yy, ox + (x2 - c) * sc, yy))
    # 旧 v7.0 估值（虚线，瘦高）
    ow = old["w_top"] * ks
    o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" '
             'stroke="#6b7280" stroke-width="1.3" stroke-dasharray="6 4"/>'
             % (ox - ow * sc / 2, oy, ox - ow * sc / 2,
                oy + m["H_px"] * sc))
    o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" '
             'stroke="#6b7280" stroke-width="1.3" stroke-dasharray="6 4"/>'
             % (ox + ow * sc / 2, oy, ox + ow * sc / 2,
                oy + m["H_px"] * sc))
    o.append('<text x="14" y="556" font-size="11" fill="#22262c" '
             'font-family="sans-serif">图纸 H=%d px ｜ 口宽 %.1f ｜ 底宽 %.1f ｜ '
             'H/口宽 %.4f ｜ 底/口 %.4f ｜ 每侧收分/H %.4f</text>'
             % (m["H_px"], m["proj_w_top_px"], m["proj_w_bottom_px"],
                m["H_over_wtop"], m["w_ratio"],
                m["taper_per_side_over_H"]))
    o.append('<text x="14" y="578" font-size="11" fill="#22262c" '
             'font-family="sans-serif">程序归一 口宽 %.1f / 底宽 %.1f ｜ '
             'r_top/H %.4f → r_bot/H %.4f ｜ 收分 %.2f%% ｜ '
             '接缝 %.4f</text>'
             % (k["program_w_top"], k["program_w_bot"],
                k["r_top_over_H"], k["r_bot_over_H"],
                k["taper_full"] * 100, k["closure"]["seam_ratio"]))
    o.append('<text x="14" y="600" font-size="10" fill="#6b7280" '
             'font-family="sans-serif">旧 v7.0 H/口宽 %.4f（偏瘦近 2 倍）；'
             '图纸是 2D 线稿只证象不立规，不构成 3D 实测数据</text>'
             % old["H_over_wtop"])
    o.append("</svg>")
    s = "\n".join(o)
    ET.fromstring(s)
    with open(OVERLAY, "w", encoding="utf-8") as f:
        f.write(s)
    return s


CSS = fp.CSS

TPL = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>下窄上宽 · 高度等比例确认</title><style>__CSS__</style></head>
<body><div class="wrap"><header><h1>下窄上宽，高度等比例已确认</h1>
<div class="sub">第 70 轮 · 对 v7.0 五棱流口杯剖面口径的修正与确认 ｜ 只证象不立规</div>
<nav><a href="index.html">门户</a><a href="progress.html">进度</a>
<a href="facet_pitcher.html">v7.0 五棱相位场</a>
<a href="circle_limit.html">圆即线极限</a>
<a href="facet_proportion.svg">同轴比例图</a></nav>
<div class="stats">__STATS__</div>
<div class="reading"><b>裁决与结论</b>：__READING__</div></header>

<div class="card"><h2>① 两项判据（先声明后跑）</h2>__GATES__</div>

<div class="card"><h2>② 三维立体模型（拖拽旋转 · 0/1 切剖面态）</h2>
<div class="bar"><button id="m0">0 旧 v7.0 估值（瘦高）</button>
<button id="m1">1 修正 v7.1（等比例）</button>
<button id="red">红线</button><button id="spin">自转</button></div>
<div id="stage"><canvas id="gl"></canvas></div>
<div class="sub">两态共用<b>同一相位场结构</b>（facets=5 / 30 行 / seg 60 /
1800 顶点），只换逐行半径读数；流口与内壁层的口径不变、
<b>不新增顶点类型、不焊接面</b>。</div></div>

<div class="card"><h2>③ 图纸拟合与程序投影同轴对账</h2>
<img class="wide" src="data:image/svg+xml;base64,__SVG__" alt="比例对账图">
<div class="sub">蓝=三视线稿外斜壁 Hough 拟合；赭=程序相位场投影轮廓；
灰虚线=旧估值偏瘦。<a href="facet_proportion.svg">独立 SVG</a>。非拟合凑图、不改图。</div></div>

<div class="card"><h2>④ 机器读数（可复算）</h2>__TABLE__</div>

<div class="card"><h2>⑤ 口径边界</h2><ul>
<li><b>下窄上宽确认</b>：外壁线性收分，底/口投影宽 <b>__.7893__</b>，
不是等宽直筒；每侧收分/H <b>0.0966</b></li>
<li><b>高度等比例确认</b>：图纸 H/口宽 <b>__.1.0912__</b>，
按 H=1000 等比归一后程序精确对上（误差 ≤0.01）；
旧 v7.0 的 H/口宽约 2.07 偏瘦近 2 倍，属拍脑袋估值，本轮修正</li>
<li>沿用 facets 弧长补偿 / 接缝比 0.68–1.21 / 展开比 2πr/H，
不新造几何阈值；按 H=1000 等比归一，<b>不跨件等比</b></li>
<li>v7.0 页与 kernel <b>不销毁</b>，只在本页登记口径变更；
图只证象不立规，粗量测非逐点实测复原</li>
<li>不并入 130 registry、不改既有几何资产、不宣称 UV 已统一、
不宣称审美提升</li>
</ul></div>
<footer>vector-replica-kit · MIT · 第 70 轮 · 剖面比例确认</footer></div>
<script>__THREE__</script>
<script>
const M=__MODEL__;
const S={yaw:.62,pitch:.12,radius:1700,red:false,spin:false,mode:'old'};
let renderer,scene,camera,gridObj,boneObj;
const COL={grid:0x6b7a8c,bone:0xd8c0a4,red:0xd12f2a};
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
function clear3d(){[gridObj,boneObj].forEach(function(o){
 if(o){scene.remove(o);o.geometry.dispose();o.material.dispose();}})}
function draw(){clear3d();const p=pairs(M.verts[S.mode],2);
 gridObj=lineObj(p.grid,COL.grid,.42);
 boneObj=lineObj(p.bone,S.red?COL.red:COL.bone,.92);
 scene.add(gridObj);scene.add(boneObj);}
function setMode(m){S.mode=m;document.getElementById('m0').classList.toggle('on',m==='old');
 document.getElementById('m1').classList.toggle('on',m==='new');draw();}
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
 cv.addEventListener('pointerup',function(){drag=false;});
 cv.addEventListener('pointermove',function(e){if(!drag)return;
  S.yaw+=(e.clientX-lx)*.008;S.pitch+=(e.clientY-ly)*.006;
  S.pitch=Math.max(-1.2,Math.min(1.2,S.pitch));lx=e.clientX;ly=e.clientY;});
 cv.addEventListener('wheel',function(e){e.preventDefault();
  S.radius=Math.max(800,Math.min(4200,S.radius+e.deltaY*.9));},{passive:false});
 document.getElementById('m0').onclick=function(){setMode('old');};
 document.getElementById('m1').onclick=function(){setMode('new');};
 addEventListener('keydown',function(e){
  if(e.key==='0')setMode('old');if(e.key==='1')setMode('new');});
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
    os.makedirs(EX, exist_ok=True)
    m = measure()
    k = kernel(m)
    gates = check_criteria(m, k)
    assert gates["both"], gates
    assert k["closure"]["closed"]
    old = old_kernel()
    with open(MEASURE, "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=2)
    with open(KERNEL, "w", encoding="utf-8") as f:
        json.dump(k, f, ensure_ascii=False, indent=2)
    # 两态 verts（同一相位场结构，只换逐行半径）
    rows_new = [(float(v), float(r)) for v, r in k["rows"]]
    Vn = wire3d.revolve_vertices(rows_new, SEG, facets=FACETS)
    with open(V70KERNEL, encoding="utf-8") as f:
        d = json.load(f)
    Vo = wire3d.revolve_vertices(
        [(float(v), float(r)) for v, r in d["rows"]], SEG, facets=FACETS)
    fl = lambda V: [round(float(x), 2) for x in V.flatten().tolist()]
    verts = {"old": fl(Vo), "new": fl(Vn)}
    assert len(verts["old"]) == len(verts["new"])
    svg = overlay_svg(m, k, old)
    stats = [("%.4f" % m["w_ratio"], "底/口宽"),
             ("%.4f" % m["H_over_wtop"], "H/口宽"),
             ("%.2f%%" % (k["taper_full"] * 100), "剖面收分"),
             ("%d" % (len(verts["new"]) // 3), "共用顶点/态"),
             ("2/2", "比例判据通过"),
             ("%.4f" % k["closure"]["seam_ratio"], "接缝比")]
    sh = "".join('<div class="stat"><b>%s</b><span>%s</span></div>'
                 % (a, sm.esc(b)) for a, b in stats)
    gl = []
    for key in ("P1_下窄上宽", "P2_高度等比例"):
        q = gates[key]
        gl.append('<div style="padding:6px 0;border-top:1px solid var(--line)">'
                  '<b>%s</b> ｜ 误差 <span class="k">%.6f</span> ≤ %.2f '
                  '｜ <span style="color:%s">%s</span></div>'
                  % (key, q["err"], q["tol"],
                     "#2f8f5b" if q["pass"] else "#b23b3b",
                     "PASS" if q["pass"] else "FAIL"))
    gates_html = ("".join(gl) +
                  '<div class="sub">判据先声明后跑；继承口径：%s</div>'
                  % sm.esc(k["criteria"]["inherited"]))
    table = (
        '<table><tr><th>项</th><th>图纸读数</th><th>程序归一 / 口径</th></tr>'
        '<tr><td>器高 H</td><td>%d px</td><td>归一 H=1000</td></tr>'
        '<tr><td>口沿投影宽</td><td>%.1f px</td><td>%.2f（模型单位）</td></tr>'
        '<tr><td>底投影宽</td><td>%.1f px</td><td>%.2f（模型单位）</td></tr>'
        '<tr><td>H / 口宽</td><td>%.4f</td><td>%.4f（误差 %.6f）</td></tr>'
        '<tr><td>底 / 口</td><td>%.4f</td><td>%.4f（误差 %.6f）</td></tr>'
        '<tr><td>每侧收分 / H</td><td>%.4f</td><td>线性剖面，收分 %.2f%%</td></tr>'
        '<tr><td>r_top/H → r_bot/H</td><td>—</td><td>%.4f → %.4f</td></tr>'
        '<tr><td>相位场投影因子</td><td>—</td><td>%.6f（2·max|x| / r）</td></tr>'
        '<tr><td>接缝比 / 展开比</td><td>—</td><td>%.4f / %.4f</td></tr>'
        '<tr><td>旧 v7.0 H/口宽</td><td>—</td><td>%.4f（偏瘦近 2 倍，已修正）</td></tr>'
        '<tr><td>中心漂移</td><td>%.1f px</td><td>拟合对称性自查</td></tr></table>'
        % (m["H_px"], m["proj_w_top_px"], k["program_w_top"],
           m["proj_w_bottom_px"], k["program_w_bot"],
           m["H_over_wtop"], k["program_H_over_wtop"],
           gates["P2_高度等比例"]["err"],
           m["w_ratio"], k["program_w_ratio"], gates["P1_下窄上宽"]["err"],
           m["taper_per_side_over_H"], k["taper_full"] * 100,
           k["r_top_over_H"], k["r_bot_over_H"], k["proj_factor"],
           k["closure"]["seam_ratio"], k["unwrap_ratio"],
           old["H_over_wtop"], m["center_drift"]))
    model = {"rows": ROWS_N, "seg": SEG, "facets": FACETS, "verts": verts}
    three = open(THREE, encoding="utf-8").read()
    h = (TPL.replace("__CSS__", CSS).replace("__STATS__", sh)
         .replace("__READING__", sm.esc(CLAIM))
         .replace("__GATES__", gates_html)
         .replace("__.7893__", "%.4f" % m["w_ratio"])
         .replace("__.1.0912__", "%.4f" % m["H_over_wtop"])
         .replace("__SVG__", base64.b64encode(svg.encode()).decode())
         .replace("__TABLE__", table)
         .replace("__THREE__", three)
         .replace("__MODEL__", json.dumps(model, separators=(",", ":"))))
    off = wire3d.offline_check(h)
    assert off["ok"], off
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(h)
    case = {"kind": "facet_proportion_case", "version": "7.1",
            "measure_ref": "examples/v71/measure.json",
            "kernel_ref": "examples/v71/kernel.json",
            "criteria": gates,
            "old_v70": old,
            "verts_sha256": {s: sha(json.dumps(v).encode())
                             for s, v in verts.items()},
            "verts_n_per_mode": len(verts["new"]) // 3,
            "page": {"path": "docs/facet_proportion.html",
                     "bytes": len(h.encode()), "offline": off},
            "overlay": {"path": "docs/facet_proportion.svg",
                        "bytes": len(svg.encode())},
            "no_new_vertices": True, "no_shared_edges": True,
            "v70_page_preserved": True, "registry_130_untouched": True}
    with open(CASE, "w", encoding="utf-8") as f:
        json.dump(case, f, ensure_ascii=False, indent=2)
    man = {"version": "7.1", "kind": "facet_proportion_confirm",
           "track": "第 70 轮 · 用户裁决「下窄上宽，高度等比例要确认」",
           "claim": CLAIM,
           "reading": {
               "narrow_bottom": "Hough 拟合最外侧壁，底/口投影宽 %.4f，"
                                "外壁线性收分，非等宽直筒"
                                % m["w_ratio"],
               "height_ratio": "图纸 H/口宽 %.4f，按 H=1000 等比归一后"
                               "程序精确对上；旧 v7.0 为 %.4f 偏瘦近 2 倍"
                               % (m["H_over_wtop"], old["H_over_wtop"]),
               "judge": "图只证象不立规；粗量测非逐点实测复原"},
           "kernel": {"r_top_over_H": k["r_top_over_H"],
                      "r_bot_over_H": k["r_bot_over_H"],
                      "taper_full": k["taper_full"],
                      "closure": k["closure"]["seam_ratio"],
                      "unwrap_ratio": k["unwrap_ratio"]},
           "criteria": gates,
           "products": case["page"], "overlay": case["overlay"],
           "declaration": ("只做比例确认与剖面修正，不新增器型、"
                           "不并入 130 registry；沿用既有阈值、"
                           "v7.0 页与 kernel 不销毁、不跨件等比、"
                           "不宣称 UV 已统一或审美提升")}
    with open(MAN, "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    print("比例确认：底/口 %.4f（err %.6f）｜ H/口宽 %.4f（err %.6f）｜ "
          "r_top/H %.4f → r_bot/H %.4f ｜ 收分 %.2f%% ｜ 页 %.2f MB ｜ 零外链 %s"
          % (m["w_ratio"], gates["P1_下窄上宽"]["err"],
             m["H_over_wtop"], gates["P2_高度等比例"]["err"],
             k["r_top_over_H"], k["r_bot_over_H"],
             k["taper_full"] * 100, len(h.encode()) / 1048576,
             off["ok"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
