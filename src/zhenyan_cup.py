#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
zhenyan_cup.py — 真言（咒）品茗杯：AI 象层 + 程序化 3D 三视图（第 51 轮）。

用户给一张手绘草图（茶器组 · 真言（咒）品茗杯，两杯并置）：
左杯竖排「般若波羅蜜多」，右杯「大神咒」+ 中央灰椭圆 + 「唵嘛呢叭咪吽」，
右侧外注「大明咒 無上咒」。要求「先 AI 生图，三维立体模型三视图」。

纪律（延续全链）：
- **AI 象层只证象、不立规**（B23）：2 张图生图渲染由手绘图作基准图出象层；
  剖面读数**以用户手绘图为准**，不按 AI 渲染图的矮胖比例改几何；
  AI 把中央灰椭圆渲染成真实镂空孔，如实登记为象层偏差，
  程序几何只立回转主体、不挖孔。
- **几何交给程序**：30 点剖面 → wire3d.build_model 回转网格（seg=48, H=1000），
  展开比 2πr/H、接缝比、三视一致性全部可复算。
- **三视同源**：正/侧/俯全部 wire3d.project_triview 投影同一份 verts，
  不各自描摹；铭文只作 HTML 叠加说明层，不进 SVG 几何（纯器无字）。
- **溯源**：AI 图 URL / gen_id / prompt / seed / sha256 只在 manifest，
  不进成品页；原始冻结 PNG 保留平台标记作证，展示层才遮罩。
- 单文件零外链、断网可开；不新增器型到 130 registry（候选池已闭合），
  本件作为**象层专题档**独立落地，不改任何 v47/v51/v52 成果。

产物：
  examples/v53/case.json              30 点剖面与模型实测值
  examples/v53/frozen/*.png          原始冻结象层（带平台标记作证）
  examples/v53/xiang_*.jpg           展示层遮罩后的轻量化象层
  examples/v53/manifest.json         溯源与偏差登记
  docs/zhenyan_cup/triview.svg       三视同源矢量图
  docs/zhenyan_cup.html              单文件页（AI 象层 + 可旋转 3D + 三视图）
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
import v39           # noqa: E402  GROUP_LABEL 仅参考，不复用其数据

EX = os.path.join(ROOT, "examples/v53")
FROZEN = os.path.join(EX, "frozen")
DOCS = os.path.join(ROOT, "docs")
OUTDIR = os.path.join(DOCS, "zhenyan_cup")
CASE = os.path.join(EX, "case.json")
MAN = os.path.join(EX, "manifest.json")
SVG = os.path.join(OUTDIR, "triview.svg")
PAGE = os.path.join(DOCS, "zhenyan_cup.html")
THREE = os.path.join(ROOT, "third_party/zhiqi_vendor/three.min.js")

# 剖面锚点：v=0 口沿 → v=1 圈足（仓库约定），r 为 r/H 归一化半径。
# 读数取自用户手绘草图：杯高约 400px，口宽 250、腹最宽 280、底宽 200，
# 故 口径/高 0.625、腹径/高 0.700、足径/高 0.500；最大腹约 v=0.52。
ANCHORS = [
    (0.0000, 0.3125), (0.0345, 0.3120), (0.0690, 0.3121), (0.1034, 0.3127), (0.1379, 0.3145),
    (0.1724, 0.3171), (0.2069, 0.3202), (0.2414, 0.3239), (0.2759, 0.3280), (0.3103, 0.3323),
    (0.3448, 0.3368), (0.3793, 0.3410), (0.4138, 0.3447), (0.4483, 0.3478), (0.4828, 0.3493),
    (0.5172, 0.3497), (0.5517, 0.3491), (0.5862, 0.3472), (0.6207, 0.3442), (0.6552, 0.3401),
    (0.6897, 0.3343), (0.7241, 0.3269), (0.7586, 0.3184), (0.7931, 0.3081), (0.8276, 0.2966),
    (0.8621, 0.2845), (0.8966, 0.2718), (0.9310, 0.2582), (0.9655, 0.2494), (1.0000, 0.2480),
]

# 铭文与象层偏差登记（不进几何）
INSCRIPTIONS = [
    {"cup": "左杯", "where": "杯身一侧竖排", "text": "般若波羅蜜多"},
    {"cup": "右杯", "where": "上腹部", "text": "大神咒"},
    {"cup": "右杯", "where": "腹部中央", "text": "灰色椭圆区（草图）"},
    {"cup": "右杯", "where": "下腹部", "text": "唵嘛呢叭咪吽"},
    {"cup": "画面外注", "where": "右侧留白", "text": "大明咒　無上咒"},
]
DIVERGENCE = [
    "AI 象层把草图中央的灰色椭圆渲染成**真实镂空孔**；草图只表示灰色椭圆区，"
    "程序几何只立回转主体、不挖孔，不拿象层立规（B23）。",
    "AI 象层杯身略矮胖（口径/高≈0.72、腹径/高≈0.79），"
    "草图读数 0.625 / 0.700；剖面以用户手绘图为准。",
    "两张渲染右下角保留「元宝 AI 生成」平台标记于原始冻结图作证，"
    "展示层同色遮罩后再内联，标记区不参与任何轮廓/剖面提取。",
]

AI_RECORDS = [
    {"id": "xiang_left", "gen_id": "5bad4c3f4855",
     "url": "http://yb.woa.com/EzSZ8MSFejY", "seed": 7,
     "frozen": "examples/v53/frozen/xiang_left.png",
     "prompt": "参考输入图的手绘草图，忽略截图里的手机状态栏与界面元素，"
               "只取手绘杯形与铭文。把其中左侧那只品茗杯生成为真实白瓷成器渲染："
               "口沿微敞、腹部微鼓、下腹内收、小圈足平底；杯身一侧竖排青花楷书"
               "「般若波羅蜜多」六字；白釉温润、钴蓝发色沉静，柔和侧光、浅灰纯净背景、"
               "产品摄影质感、正视略带俯角。保留原图的杯形比例与铭文位置关系；"
               "不新增其他器物、不增改文字、不加边框与水印。中国瓷器写实渲染。"},
    {"id": "xiang_pair", "gen_id": "5b59e692373c",
     "url": "http://yb.woa.com/90Bpxu6NTyC", "seed": 7,
     "frozen": "examples/v53/frozen/xiang_pair.png",
     "prompt": "参考输入图的手绘草图，忽略截图里的手机状态栏与界面元素，"
               "只取手绘杯形与铭文。把两只品茗杯并置生成为真实白瓷成器组合渲染："
               "左杯竖排青花「般若波羅蜜多」，右杯上部青花「大神咒」、中央一枚灰色"
               "椭圆开窗留白、下部青花「唵嘛呢叭咪吽」，右侧留白处题「大明咒 無上咒」"
               "作画面外注；两杯同形同釉、口微敞腹微鼓下收小圈足；柔和侧光、"
               "浅灰纯净背景、产品摄影质感。保留原图杯形比例与铭文相对位置；"
               "不新增器物、不增改文字、不加边框与水印。中国瓷器写实渲染。"},
]
INPUT_IMAGE = "/data/inputs/CMP_20261214214515352_4109f752.jpeg"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def make_display(src: str, dst: str) -> dict:
    """展示层：右下角平台标记区同色遮罩 + 轻量化 JPEG。"""
    from PIL import Image
    im = Image.open(src).convert("RGB")
    w, h = im.size
    # 标记区（右下）：取该区上方同宽条带的平均色作遮罩，不做模糊/伪造内容
    bx, by = int(w * 0.86), int(h * 0.945)
    strip = im.crop((bx, by - 60, w, by))
    px = list(strip.getdata())
    col = tuple(sum(c[i] for c in px) // len(px) for i in range(3))
    from PIL import ImageDraw
    d = ImageDraw.Draw(im)
    d.rectangle((bx, by, w, h), fill=col)
    im = im.resize((720, int(h * 720 / w)), Image.LANCZOS)
    im.save(dst, "JPEG", quality=84, optimize=True)
    return {"path": os.path.relpath(dst, ROOT), "bytes": os.path.getsize(dst),
            "sha256": sha(dst), "mask_rgb": list(col),
            "mask_box_px_src": [bx, by, w, h]}


def build_case() -> dict:
    cfg = {"key": "zhenyan_cup", "title": "真言（咒）品茗杯",
           "meta": "茶器组 · 八件器物 · 手绘草图形制专题",
           "class": "碗杯盘类", "family": "碗杯盘类",
           "source_note": "用户手绘草图读数 · 生成推断剖面，非实测复原 ｜ "
                          "口径/高 0.625 · 腹径/高 0.700 · 足径/高 0.500",
           "profile": ANCHORS, "rows": 30, "seg": 48, "facets": 0,
           "interp": "linear", "track": "象层专题"}
    m = wire3d.build_model(cfg)
    rmax = max(r for _, r in ANCHORS)
    ratio = wire3d.unwrap_ratio(wire3d.sample_profile(ANCHORS, 30, "linear"))
    case = {"key": m["key"], "title": m["title"],
            "profile_points": len(ANCHORS), "profile": ANCHORS,
            "rows": m["sample_rows"], "seg": m["seg"], "H": wire3d.H,
            "unroll_ratio": ratio,
            "zero_distortion_h_px": round(2048 / ratio),
            "rmax": rmax, "seam": m["seam"],
            "triview_consistency": m["triview_consistency"],
            "edge_count": m["edge_count"], "bone_count": m["bone_count"],
            "verts": m["verts"], "sha256_verts": hashlib.sha256(
                json.dumps(m["verts"]).encode()).hexdigest(),
            "declared": "30 点生成推断剖面，几何由 wire3d.build_model 复算；"
                        "不进 130 registry（候选池已闭合），不改既有任何器型",
            "inscriptions": INSCRIPTIONS, "divergence": DIVERGENCE}
    with open(CASE, "w", encoding="utf-8") as f:
        json.dump(case, f, ensure_ascii=False, indent=2)
    return case


def build_triview(case: dict) -> str:
    import numpy as np
    V = np.array(case["verts"], dtype=float).reshape(
        case["rows"], case["seg"], 3)
    tv = wire3d.project_triview(V, stride=4)
    W, Hh, PAD = 3 * 300, 420, 18
    # 三格各自按自身极值归一（B46 纪律：不跨格等比）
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
                     % ({"front": 10, "side": 310, "top": 610}[name],
                        labels[name]))
        for (x1, y1, x2, y2) in seg:
            parts.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" '
                         'stroke="#42536b" stroke-width="0.45" opacity="0.75"/>'
                         % (x1 * sc + ox, y1 * sc + oy,
                            x2 * sc + ox, y2 * sc + oy))
    # 三条代表环（口沿 / 最大径 / 圈足）在正视格内标尺寸
    parts.append('<text x="10" y="%d" font-size="10" fill="#8a6d3b" '
                 'font-family="sans-serif">同源 verts：30 行 × 48 列 · 铭文为象层叠加，不进几何</text>'
                 % (Hh - 10))
    parts.append("</svg>")
    s = "\n".join(parts)
    os.makedirs(OUTDIR, exist_ok=True)
    with open(SVG, "w", encoding="utf-8") as f:
        f.write(s)
    return s


CSS = """
:root{--bg:#f5f6f3;--ink:#22262c;--sub:#6b7280;--line:#e3e6e0;
 --blue:#3b6ea8;--warn:#8a6d3b}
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
footer{font-size:10px;color:var(--sub);text-align:center;padding:14px}
"""

TPL = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>真言（咒）品茗杯 · AI 象层与 3D 三视图 ｜ vector-replica-kit</title>
<style>__CSS__</style></head><body><div class="wrap">
<header><h1>真言（咒）品茗杯 · AI 象层与 3D 三视图</h1>
<div class="sub">手绘草图 → 2 张 AI 成器渲染（象）→ 30 点生成推断剖面 →
回转网格 → 同源三视（形）｜ 单文件零外链、断网可开</div>
<nav><a href="index.html">门户</a><a href="gates.html">校核仪表盘</a>
<a href="engineering_v51.html">130 件工程图册</a>
<a href="spin_lite.html">秒开旋转 3D</a>
<a href="decision_report.html">决策汇报</a></nav>
<div class="stats">
<div class="stat"><b>2</b> 张 AI 象层</div>
<div class="stat"><b>30</b> 点剖面</div>
<div class="stat"><b>1440</b> 顶点</div>
<div class="stat"><b>4320</b> 坐标值</div>
<div class="stat"><b>__RATIO__</b> 展开比</div>
<div class="stat"><b>__HPX__</b> 零畸变画幅</div>
<div class="stat"><b>__SEAM__</b> 接缝比</div>
<div class="stat"><b>3</b> 同源三视</div></div></header>

<div class="card"><h2>① AI 象层（只证象，不立规）</h2>
<div class="cols">
<div><img class="xiang" src="data:image/jpeg;base64,__IMG1__" alt="左杯成器渲染">
<div class="sub">左杯 · 竖排「般若波羅蜜多」</div></div>
<div><img class="xiang" src="data:image/jpeg;base64,__IMG2__" alt="双杯并置渲染">
<div class="sub">双杯并置 · 大神咒 / 灰椭圆 / 唵嘛呢叭咪吽 / 外注</div></div></div>
<div class="sub">原始冻结 PNG 保留平台标记作证，展示层同色遮罩；
URL / gen_id / prompt / seed / sha256 只在 manifest，不进成品页。</div></div>

<div class="card"><h2>② 三维立体模型（拖拽旋转）</h2>
<div class="bar"><button id="red">红线</button><button id="spin">自转</button>
<button id="dens">网格密度</button></div>
<div id="stage"><canvas id="gl"></canvas></div>
<div class="sub">同一份 <code>verts</code>（30 行 × 48 列 = 1440 顶点）由
<code>wire3d.build_model</code> 复算；线框只做拓扑表现，不参与贴图与铭文。</div></div>

<div class="card"><h2>③ 三视图（正 / 侧 / 俯，同源投影）</h2>
<img class="xiang" src="data:image/svg+xml;base64,__SVG__" alt="三视同源矢量图">
<div class="sub"><a href="zhenyan_cup/triview.svg">独立 SVG</a> ·
正/侧/俯全部由同一 3D 顶点集投影，不各自描摹；
圆器三视一致性 __CONS__。</div></div>

<div class="card"><h2>铭文与象层偏差登记（文字只作叠加说明，不进几何）</h2>
<table><tr><th>杯位</th><th>位置</th><th>内容</th></tr>__INS__</table>
<div class="note"><b>如实口径</b>：__DIV__
<br>全部为生成推断，非实测复原、非真迹；不宣称审美提升；
不并入 130 器型 registry（候选池已闭合），既有成果逐字节未动。</div></div>
<footer>vector-replica-kit · MIT · 第 51 轮 · 象层专题档</footer></div>
<script>__THREE__</script>
<script>
const M=__MODEL__;
const S={yaw:.62,pitch:.14,radius:1500,red:false,spin:false,dens:1};
let renderer,scene,camera,gridObj,boneObj;
const COL={grid:0x42536b,bone:0x22262c,red:0xd12f2a};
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
function clear3d(){[gridObj,boneObj].forEach(function(o){
 if(o){scene.remove(o);o.geometry.dispose();o.material.dispose();}})}
function draw(){clear3d();const p=pairs(S.dens);
 gridObj=lineObj(p.grid,COL.grid,.55);boneObj=lineObj(p.bone,S.red?COL.red:COL.bone,.95);
 scene.add(gridObj);scene.add(boneObj);}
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
    model = {"key": case["key"], "rows": case["rows"], "seg": case["seg"],
             "verts": case["verts"]}
    ins = "".join('<tr><td>%s</td><td>%s</td><td>%s</td></tr>'
                  % (esc(x["cup"]), esc(x["where"]), esc(x["text"]))
                  for x in INSCRIPTIONS)
    div = " ".join(esc(x) for x in DIVERGENCE)
    with open(THREE, encoding="utf-8") as f:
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
         .replace("__HPX__", str(case["zero_distortion_h_px"]))
         .replace("__SEAM__", "%.4f" % case["seam"]["seam_ratio"])
         .replace("__CONS__", esc(json.dumps(case["triview_consistency"],
                                             ensure_ascii=False)))
         .replace("__INS__", ins).replace("__DIV__", div))
    off = wire3d.offline_check(h)
    if not off.get("ok"):
        raise SystemExit("zhenyan_cup.html 零外链校核失败: %s" % off)
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(h)
    return h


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
        d = make_display(frozen, dst)
        d["path_abs"] = dst
        imgs.append(d)
        rec["frozen_sha256"] = sha(frozen)
        rec["frozen_bytes"] = os.path.getsize(frozen)
        rec["display"] = {k: d[k] for k in ("path", "bytes", "sha256",
                                            "mask_rgb", "mask_box_px_src")}
    h = build_page(case, svg, imgs)
    man = {"version": "5.3", "kind": "ai_xiang_plus_3d_triview",
           "track": "象层专题档 · 真言（咒）品茗杯",
           "input": {"path": INPUT_IMAGE,
                     "sha256": sha(INPUT_IMAGE) if os.path.exists(INPUT_IMAGE)
                     else None,
                     "role": "用户手绘草图，作为两轮图生图的唯一基准图；"
                             "剖面读数以此图为准，不以 AI 渲染立规"},
           "ai": AI_RECORDS,
           "case": {"path": "examples/v53/case.json",
                    "profile_points": len(ANCHORS), "rows": case["rows"],
                    "seg": case["seg"], "vertices": case["rows"] * case["seg"],
                    "coords": len(case["verts"]),
                    "sha256_verts": case["sha256_verts"],
                    "unroll_ratio": case["unroll_ratio"],
                    "zero_distortion_h_px": case["zero_distortion_h_px"],
                    "seam_ratio": case["seam"]["seam_ratio"],
                    "triview_consistency": case["triview_consistency"]},
           "products": {"page": {"path": "docs/zhenyan_cup.html",
                                 "bytes": len(h.encode()),
                                 "offline": wire3d.offline_check(h)},
                        "triview_svg": {"path": "docs/zhenyan_cup/triview.svg",
                                        "bytes": len(svg.encode()),
                                        "sha256": sha(SVG)}},
           "inscriptions": INSCRIPTIONS, "divergence": DIVERGENCE,
           "registry_130_untouched": True,
           "declaration": "AI 象层只证象不立规；几何由 wire3d.build_model 复算；"
                          "三视同源投影；URL 只在 manifest 不进成品页；"
                          "原始冻结图保留平台标记作证、展示层同色遮罩；"
                          "全部生成推断、非实测非真迹；不宣称审美提升"}
    with open(MAN, "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    return man


if __name__ == "__main__":
    r = run()
    print("真言品茗杯：2 张 AI 象层 / 30 点剖面 / %d 顶点 / 展开比 %.4f / "
          "接缝 %.4f / 三视 SVG %d B / 单文件页 %d B / 零外链 %s"
          % (r["case"]["coords"], r["case"]["unroll_ratio"],
             r["case"]["seam_ratio"], r["products"]["triview_svg"]["bytes"],
             r["products"]["page"]["bytes"],
             r["products"]["page"]["offline"]["ok"]))
