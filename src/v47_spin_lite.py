#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v47_spin_lite.py — 线上秒开的可旋转线框预览（第 44 轮）。

用户问「线上可以看到吗？看到旋转图？」：
47.76 MB 完整主 3D 页虽已进 Pages，但手机首次加载要下 ~48 MB。
补一个 **~1 MB 单文件零外链预览页**：内联 three.min.js + 8 件代表器型
（实测剖面轨 / 经典 / 8 棱 / 12 棱 / 新第四批 / 杂器 / 生成轨），
同一套 V/pairs/lineObj 内核，拖拽即转，点完整页进 130 器型。

几何直接取自 v4.7 主页面 DATA.cases（不改写一个点），不是重画；
零外链、断网可开。
"""
from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d  # noqa: E402  offline_check 口径

PAGE = os.path.join(ROOT, "out/v47/继续_候选池闭合_拓扑线框可旋转.html")
THREE = os.path.join(ROOT, "third_party", "zhiqi_vendor", "three.min.js")
OUT = os.path.join(ROOT, "docs", "spin_lite.html")
MAN = os.path.join(ROOT, "examples/v47/spin_lite.manifest.json")

KEYS = ["meiping", "yuhuchun", "bafang_meiping", "kuikoupan",
        "baofu", "zhuanxin", "xiudun", "ai_nebula_vase"]

TPL = """<!doctype html><html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1">
<title>线上可旋转 3D · 轻量预览 ｜ vector-replica-kit</title>
<style>
:root{--bg:#f5f6f3;--ink:#22262c;--sub:#6b7280;--line:#e3e6e0;--red:#c0392b;--blue:#3b6ea8}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
 font-family:-apple-system,BlinkMacSystemFont,"WenQuanYi Micro Hei",sans-serif;line-height:1.6}
header{padding:12px 14px;background:#fff;border-bottom:1px solid var(--line)}
h1{font-size:16px;margin:0 0 2px}.sub{font-size:11px;color:var(--sub)}
nav{display:flex;flex-wrap:wrap;gap:5px;margin:8px 0}
nav a,nav button{font-size:11px;padding:5px 9px;border:1px solid var(--line);
 border-radius:6px;background:#fff;text-decoration:none;cursor:pointer;color:var(--blue)}
nav a.on,nav button.on{background:var(--blue);color:#fff;border-color:var(--blue)}
.bar{display:flex;flex-wrap:wrap;gap:5px;padding:8px 14px;background:#fff;border-bottom:1px solid var(--line)}
#stage{width:100vw;height:calc(100vh - 152px);min-height:320px;position:relative}
#gl{width:100%;height:100%;display:block;touch-action:none}
.tag{position:absolute;left:12px;bottom:10px;font-size:11px;color:var(--sub);
 background:rgba(255,255,255,.82);padding:4px 8px;border-radius:6px}
.note{font-size:11px;color:#8a6d3b;padding:8px 14px}
footer{font-size:10px;color:var(--sub);text-align:center;padding:10px}
</style></head><body>
<header><h1>线上可旋转 3D · 轻量预览（8 件代表）</h1>
<div class="sub">拖拽/触摸旋转 · 滚轮缩放 · 红线 / 自转开关 · 零外链断网可开 ｜ 同一套 V/pairs 内核与 v4.7 主页面同源 verts</div>
<nav id="cases"></nav></header>
<div class="bar"><button id="red">红线</button><button id="spin">自转</button>
<button id="dens">网格密度</button><a href="v47_spin.html">→ 完整 130 器型页（47.76 MB）</a>
<a href="forms_v47.html">130 器型谱</a><a href="index.html">门户</a></div>
<div id="stage"><canvas id="gl"></canvas><div class="tag" id="tag"></div></div>
<div class="note">本页是 v4.7 主 3D 页的<b>同源轻量预览</b>：8 件代表器型的 verts 逐点取自同一份
DATA.cases，不改写一个点；棱器 cos(π/n) 投影差、极浅器 UV 弧长口径差如实记录。
生成推断剖面、非实测复原；不宣称 UV 已统一，不宣称审美提升。</div>
<footer>v47_spin_lite.py 生成 · MIT</footer>
<script>__THREE__</script>
<script>
const DATA=__DATA__;
const S={yaw:.62,pitch:.12,radius:1400,red:false,spin:false,dens:1};
let renderer,scene,camera,gridObj,boneObj,cur=DATA.cases[0];
const COL={grid:0x42536b,bone:0x22262c,red:0xd12f2a};
function V(m,j,i){i=(i+m.seg)%m.seg;const k=3*(j*m.seg+i);return [m.verts[k],m.verts[k+1],m.verts[k+2]]}
function pairs(m,stride){
 const grid=[],bone=[],R=m.sample_rows,Sg=m.seg,maj=Math.max(Math.floor(Sg/12),1);
 for(let j=0;j<R-1;j++)for(let i=0;i<Sg;i+=stride){
   const a=V(m,j,i),b=V(m,j+1,i);grid.push([a,b]);
   if(i%maj===0)bone.push([a,b]);}
 for(let j=0;j<R;j++)for(let i=0;i<Sg;i+=stride){
   const a=V(m,j,i),b=V(m,j,i+stride);grid.push([a,b]);
   if(j===0||j===R-1)bone.push([a,b]);}
 return {grid:grid,bone:bone};
}
function flat(ps){const o=[];ps.forEach(function(p){
 o.push(p[0][0],p[0][1],p[0][2],p[1][0],p[1][1],p[1][2])});return o}
function lineObj(ps,col,op){
 const g=new THREE.BufferGeometry();
 g.setAttribute("position",new THREE.Float32BufferAttribute(flat(ps),3));
 return new THREE.LineSegments(g,new THREE.LineBasicMaterial(
  {color:col,transparent:true,opacity:op,depthTest:false}));}
function clear3d(){[gridObj,boneObj].forEach(function(o){
 if(o){scene.remove(o);o.geometry.dispose();o.material.dispose()}});
 gridObj=boneObj=null;}
function refresh(){clear3d();const p=pairs(cur,[1,2,3][S.dens-1]);
 gridObj=lineObj(p.grid,S.red?COL.red:COL.grid,S.red?.4:.5);
 boneObj=lineObj(p.bone,S.red?COL.red:COL.bone,S.red?.95:.92);
 scene.add(gridObj);scene.add(boneObj);
 document.getElementById("tag").textContent=cur.title+" · "+cur.key+
  " · "+(cur.facets?cur.facets+" 棱":"回转")+" · "+cur.family;}
function cam(){const r=S.radius,cp=Math.cos(S.pitch);
 camera.position.set(r*Math.sin(S.yaw)*cp,r*Math.sin(S.pitch),r*Math.cos(S.yaw)*cp);
 camera.lookAt(0,0,0);}
function init(){renderer=new THREE.WebGLRenderer({canvas:document.getElementById("gl"),antialias:true});
 renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,2));
 scene=new THREE.Scene();scene.background=new THREE.Color(0xf7f8f6);
 camera=new THREE.PerspectiveCamera(38,1,10,14000);
 resize();refresh();
 const c=document.getElementById("gl");let dragging=false,lx=0,ly=0;
 function down(x,y){dragging=true;lx=x;ly=y}
 function move(x,y){if(!dragging)return;S.yaw+=(x-lx)*.006;
  S.pitch=Math.max(-1.2,Math.min(1.2,S.pitch-(y-ly)*.004));lx=x;ly=y}
 c.addEventListener("pointerdown",function(e){down(e.clientX,e.clientY);c.setPointerCapture(e.pointerId)});
 c.addEventListener("pointermove",function(e){move(e.clientX,e.clientY)});
 c.addEventListener("pointerup",function(){dragging=false});
 c.addEventListener("pointercancel",function(){dragging=false});
 c.addEventListener("wheel",function(e){e.preventDefault();
  S.radius=Math.max(400,Math.min(5000,S.radius*(1+Math.sign(e.deltaY)*.08)))},
  {passive:false});
 window.addEventListener("resize",resize);
 const nav=document.getElementById("cases");
 DATA.cases.forEach(function(m){const b=document.createElement("button");
  b.textContent=m.title;b.dataset.key=m.key;
  b.onclick=function(){setCase(m.key)};nav.appendChild(b)});
 function tog(id,k){document.getElementById(id).onclick=function(){
  S[k]=!S[k];if(k==="dens")S.dens=(S.dens%3)+1;this.classList.toggle("on",S[k]);
  refresh();}}
 tog("red","red");tog("spin","spin");tog("dens","dens");
 nav.firstChild.classList.add("on");
 (function loop(){if(S.spin)S.yaw+=.003;cam();renderer.render(scene,camera);
  requestAnimationFrame(loop)})();}
function resize(){const st=document.getElementById("stage"),c=document.getElementById("gl");
 renderer.setSize(st.clientWidth,st.clientHeight,false);
 camera.aspect=st.clientWidth/st.clientHeight;camera.updateProjectionMatrix();}
function setCase(k){const m=DATA.cases.find(function(x){return x.key===k});if(!m)return;
 cur=m;document.querySelectorAll("#cases button").forEach(function(b){
  b.classList.toggle("on",b.dataset.key===k)});refresh();}
init();
</script></body></html>
"""


def build() -> dict:
    h = open(PAGE, encoding="utf-8").read()
    m = re.search(r"const DATA=(\{.*?\});\n", h, re.S)
    if not m:
        raise SystemExit("主页面 DATA 提取失败")
    D = json.loads(m.group(1))
    # B95：主页面 DATA.cases 只有几何字段，不含 family；
    # 族信息取自 registry_v47（唯一口径），不猜、不硬编码。
    reg = {x["key"]: x for x in json.load(open(
        os.path.join(ROOT, "examples/v47/forms/registry_v47.json"),
        encoding="utf-8"))["cases"]}
    cases = []
    for k in KEYS:
        c = next(x for x in D["cases"] if x["key"] == k)
        c = {q: c[q] for q in ("key", "title", "group", "facets", "verts",
                               "sample_rows", "seg")}
        c["family"] = reg[k].get("family") or reg[k].get("class") or "—"
        cases.append(c)
    three = open(THREE, encoding="utf-8").read().replace("</script", "<\\/script")
    html = (TPL.replace("__THREE__", three)
               .replace("__DATA__", json.dumps({"version": "4.7",
                                                "count": len(cases),
                                                "cases": cases},
                                               ensure_ascii=False,
                                               separators=(",", ":"))))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(html)
    off = wire3d.offline_check(html)
    d2 = re.search(r"const DATA=(\{.*?\});\n", html, re.S)
    chk = json.loads(d2.group(1))
    if (len(chk["cases"]) != 8 or
            any(c["verts"] != next(x for x in D["cases"]
                                   if x["key"] == c["key"])["verts"]
                for c in chk["cases"]) or not off["ok"]):
        raise SystemExit("轻量页同源或零外链校核失败")
    man = {"version": "4.7", "kind": "online_spin_lite",
           "source": "out/v47 主 3D 页 DATA.cases（同源 verts，不改写一个点）",
           "cases": [{"key": c["key"], "title": c["title"],
                      "family": c["family"], "facets": c["facets"]}
                     for c in cases],
           "path": os.path.relpath(OUT, ROOT),
           "bytes": len(html.encode()), "offline": off,
           "url": "https://q1z2q3-debug.github.io/vector-replica-kit/spin_lite.html",
           "full_page": "v47_spin.html",
           "declaration": ("同源轻量预览，零外链断网可开；生成推断剖面非实测复原；"
                           "不宣称 UV 已统一，不宣称审美提升")}
    os.makedirs(os.path.dirname(MAN), exist_ok=True)
    json.dump(man, open(MAN, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    return man


if __name__ == "__main__":
    m = build()
    print("spin_lite %.2f MB | offline %s | cases %d" %
          (m["bytes"] / 1048576, m["offline"]["ok"], len(m["cases"])))
    print(m["url"])
