#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_3d_page_ab.py — v2.6 单文件可旋转 3D 页（A 结构层 + B 装饰层）

在 v2.5 单源顶点集上叠加三层开关，全部内联、零外链：
  I 内壁（推断结构，显式标注）  G 管状构件  T 纹饰贴图  M 单变量对照
四档沿用仓库口径：三维可旋转 / 三视 / 线稿 / 展开 UV。

单变量原则：贴图/内壁/管件只增加新层，外壳 verts 逐字节不变（sha256 前后比对）；
贴图开启时线框仍叠加，证「形没漂」。
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "third_party"))
import wire3d                        # noqa: E402
import wire3d_ab                     # noqa: E402
from zhiqi_core import page as zpage  # noqa: E402

THREE_PATH = os.path.join(ROOT, "third_party", "zhiqi_vendor", "three.min.js")

TPL = r'''<!doctype html><html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1">
<title>__TITLE__</title>
<style>
:root{--bg:#f5f6f3;--card:#fff;--ink:#22262c;--sub:#6b7280;--line:#e3e6e0;--red:#c0392b;--blue:#3b6ea8}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif}
header{padding:12px 16px 6px;max-width:1180px;margin:0 auto}
h1{font-size:19px;margin:0 0 3px}header p{margin:0;color:var(--sub);font-size:12px}
.wrap{max-width:1180px;margin:0 auto;padding:0 12px 18px}
.bar{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:8px 0}
button{font:inherit;font-size:12px;border:1px solid var(--line);background:var(--card);
color:var(--ink);padding:6px 10px;border-radius:8px;cursor:pointer}
button.on{background:#20242a;color:#fff;border-color:#20242a}
button.rec{background:var(--red);color:#fff;border-color:var(--red)}
button.inf{background:#fff7ed;color:#9a5b13;border-color:#f0d9b5}
.sep{width:1px;height:20px;background:var(--line);margin:0 3px}
.stage{position:relative;width:100%;height:min(72vh,720px);background:var(--card);
border:1px solid var(--line);border-radius:12px;overflow:hidden;touch-action:none}
.stage canvas{position:absolute;inset:0;width:100%;height:100%;display:block}
#flat{z-index:2;background:var(--card)}
.info{background:var(--card);border:1px solid var(--line);border-radius:12px;
padding:11px 13px;margin-top:9px;font-size:12px;line-height:1.7}
.info b{color:var(--blue)}.info .warn{color:var(--red)}
.info .tag{display:inline-block;background:#eef3f9;color:var(--blue);
border-radius:20px;padding:1px 8px;margin-right:6px;font-size:11px}
.hint{color:var(--sub);font-size:11px;margin-top:6px}
.kpi{display:grid;grid-template-columns:repeat(4,1fr);gap:7px;margin-top:9px}
.kpi div{background:var(--card);border:1px solid var(--line);border-radius:9px;padding:8px 10px}
.kpi b{display:block;font-size:15px;color:var(--blue)}.kpi span{font-size:10px;color:var(--sub)}
</style></head><body>
<header><h1>__TITLE__</h1>
<p>A 内壁与构件实体化 ＋ B 纹饰上器 UV ｜ 单源 3D 模型 · 单变量原则 · 零外链断网可开</p></header>
<div class="wrap">
<div class="bar" id="cases"></div>
<div class="bar" id="modes">
 <button data-mode="3d" class="on">① 三维可旋转</button>
 <button data-mode="views">② 三视图</button><button data-mode="line">③ 线稿</button>
 <button data-mode="unwrap">④ 展开 UV</button><span class="sep"></span>
 <button id="dens">网格：中</button><button id="red">红线</button><button id="spin">自转</button>
 <button id="reset">重置</button><button id="dl">下载 PNG</button>
</div>
<div class="bar" id="layers">
 <button id="inner" class="inf">I 内壁（推断）</button>
 <button id="tubes" class="inf">G 管状构件（推断）</button>
 <button id="tex" class="on">T 纹饰贴图</button>
 <button id="single" class="on">M 单变量：线框证形没漂</button>
</div>
<div class="stage" id="stage"><canvas id="gl"></canvas><canvas id="flat"></canvas></div>
<div class="kpi" id="kpi"></div>
<div class="info" id="info"></div>
<div class="hint">快捷键：1/2/3/4 切档 · I 内壁 · G 管件 · T 贴图 · M 单变量 · W 网格 · C 红线 · 空格自转 · R 重置 · V 托碟</div>
</div>
<script>__LIB3__</script>
<script>
"use strict";
const DATA=__DATA__;
const $=function(s){return document.querySelector(s)};
const stage=$("#stage"),gl=$("#gl"),flat=$("#flat"),ctx=flat.getContext("2d");
let cur=DATA.cases.find(function(x){return x.key===DATA.focus})||DATA.cases[0];
const S={mode:"3d",dens:2,yaw:.62,pitch:.28,radius:2650,red:false,spin:false,
 saucer:true,drag:false,lx:0,ly:0,inner:true,tubes:true,tex:true,single:true};
const COL={grid:0x8b93a1,bone:0x2b3038,red:0xd12f2a,inner:0x6f9ec9,tube:0xb07a3a};

function V(m,j,i){i=(i+m.seg)%m.seg;const k=3*(j*m.seg+i);return [m.verts[k],m.verts[k+1],m.verts[k+2]]}
function pairs(m,stride){
 const grid=[],bone=[],R=m.sample_rows,Sg=m.seg,maj=Math.max(Math.floor(Sg/12),1);
 for(let j=0;j<R-1;j++)for(let i=0;i<Sg;i+=stride){
   const a=V(m,j,i),b=V(m,j+1,i);grid.push([a,b]);
   if(i%maj===0)bone.push([a,b]);
 }
 for(let j=0;j<R;j++)for(let i=0;i<Sg;i+=stride){
   const a=V(m,j,i),b=V(m,j,i+stride);grid.push([a,b]);
   if(j===0||j===R-1)bone.push([a,b]);
 }
 (m.extras||[]).forEach(function(e){
   if(e.toggle==="V"&&!S.saucer)return;
   for(let i=0;i<e.pts.length-1;i++)bone.push([e.pts[i],e.pts[i+1]]);
 });
 return {grid:grid,bone:bone};
}
function flatPairs(ps){const o=[];ps.forEach(function(p){o.push(p[0][0],p[0][1],p[0][2],p[1][0],p[1][1],p[1][2])});return o}
function arrPairs(arr){return arr}
function lineObj(ps,col,op,arr){
 const g=new THREE.BufferGeometry();
 g.setAttribute("position",new THREE.Float32BufferAttribute(arr?arr:flatPairs(ps),3));
 return new THREE.LineSegments(g,new THREE.LineBasicMaterial({color:col,transparent:true,opacity:op,depthTest:false}));
}
function texMesh(m){
 // UV 弧长参数化：u=i/seg，v=v_arc[j]（仓库 mesh._arc_table 口径）
 const R=m.sample_rows,Sg=m.seg,uv=m.uv?m.uv.v_arc_length:null;
 const pos=[],tx=[];
 function P(j,i){return V(m,j,i)}
 for(let j=0;j<R-1;j++)for(let i=0;i<Sg;i++){
   const a=P(j,i),b=P(j,i+1),c=P(j+1,i),d=P(j+1,i+1);
   const v0=uv?uv[j]:j/(R-1),v1=uv?uv[j+1]:(j+1)/(R-1);
   const u0=i/Sg,u1=(i+1)/Sg;
   const tri=[[a,u0,v0],[d,u1,v1],[b,u1,v0],[a,u0,v0],[c,u0,v1],[d,u1,v1]];
   tri.forEach(function(t){pos.push(t[0][0],t[0][1],t[0][2]);tx.push(t[1],t[2])});
 }
 const g=new THREE.BufferGeometry();
 g.setAttribute("position",new THREE.Float32BufferAttribute(pos,3));
 g.setAttribute("uv",new THREE.Float32BufferAttribute(tx,2));
 const img=new Image();img.src=DATA.pattern.data_uri;
 const t=new THREE.Texture(img);t.flipY=false;t.wrapS=THREE.RepeatWrapping;
 img.onload=function(){t.needsUpdate=true;if(renderer)renderer.render(scene,camera)};
 const mat=new THREE.MeshBasicMaterial({map:t,side:THREE.DoubleSide,
   transparent:true,opacity:.9,depthWrite:false});
 return new THREE.Mesh(g,mat);
}
let renderer,scene,camera,gridObj,boneObj,innerObj,tubeObj,meshObj;
function initGL(){
 renderer=new THREE.WebGLRenderer({canvas:gl,antialias:true,preserveDrawingBuffer:true});
 renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,2));
 scene=new THREE.Scene();scene.background=new THREE.Color(0xf7f8f6);
 scene.fog=new THREE.Fog(0xf7f8f6,1900,4600);
 camera=new THREE.PerspectiveCamera(38,1,10,14000);
}
function resize(){
 const w=stage.clientWidth,h=stage.clientHeight,dpr=Math.min(window.devicePixelRatio||1,2);
 if(renderer){renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix()}
 flat.width=Math.floor(w*dpr);flat.height=Math.floor(h*dpr);
 ctx.setTransform(dpr,0,0,dpr,0,0);draw();
}
function clear3d(){
 [gridObj,boneObj,innerObj,tubeObj,meshObj].forEach(function(o){
   if(o){scene.remove(o);o.geometry.dispose();
     if(o.material.map)o.material.map.dispose();o.material.dispose()}});
 gridObj=boneObj=innerObj=tubeObj=meshObj=null;
}
function refresh3d(){
 if(!renderer)return;clear3d();
 const stride=[1,2,3][S.dens-1],p=pairs(cur,stride);
 meshObj=texMesh(cur);scene.add(meshObj);meshObj.visible=S.tex;
 if(S.single||!S.tex){
  gridObj=lineObj(p.grid,S.red?COL.red:COL.grid,S.red?.40:.50);
  boneObj=lineObj(p.bone,S.red?COL.red:COL.bone,S.red?.95:.92);
  scene.add(gridObj);scene.add(boneObj);
 }
 if(S.inner&&cur.inner_edges){
  innerObj=lineObj([],S.red?COL.red:COL.inner,.55,cur.inner_edges);scene.add(innerObj);
 }
 if(S.tubes&&cur.tube_edges){
  tubeObj=lineObj([],S.red?COL.red:COL.tube,.85,cur.tube_edges);scene.add(tubeObj);
 }
 if(S.inner&&cur.lip_edges)scene.add(lineObj([],COL.inner,.85,cur.lip_edges));
 cam();
}
function cam(){
 const r=S.radius,cp=Math.cos(S.pitch);
 camera.position.set(r*Math.sin(S.yaw)*cp,r*Math.sin(S.pitch),r*Math.cos(S.yaw)*cp);
 camera.lookAt(0,0,0);
}
function render3d(){if(renderer){cam();renderer.render(scene,camera)}}
function proj(m,name,p){
 if(name==="front")return [p[0],-p[1]];
 if(name==="side")return [p[2],-p[1]];
 return [p[0],p[2]];
}
function edgesToPairs(a){
 const o=[];for(let i=0;i<a.length;i+=6)o.push([[a[i],a[i+1],a[i+2]],[a[i+3],a[i+4],a[i+5]]]);return o;
}
function drawFlat(){
 const w=stage.clientWidth,h=stage.clientHeight;
 ctx.clearRect(0,0,w,h);ctx.fillStyle="#ffffff";ctx.fillRect(0,0,w,h);
 if(S.mode==="unwrap"){drawUnwrap(w,h);return}
 const names=S.mode==="views"?["front","side","top"]:["front"];
 const labels=S.mode==="views"?["正视图","侧视图","俯视图"]:["线稿 · 正视"];
 const vertical=w<700,cw=vertical?w:(w/names.length),ch=vertical?(h/names.length):h;
 const stride=[1,2,3][S.dens-1],p=pairs(cur,stride);
 names.forEach(function(nm,k){
   const ox=vertical?0:k*cw,oy=vertical?k*ch:0;
   const set=p.grid.concat(p.bone);
   const xs=[],ys=[];
   set.forEach(function(e){const a=proj(cur,nm,e[0]),b=proj(cur,nm,e[1]);
     xs.push(a[0],b[0]);ys.push(a[1],b[1])});
   if(!xs.length)return;
   const mnx=Math.min.apply(null,xs),mxx=Math.max.apply(null,xs);
   const mny=Math.min.apply(null,ys),mxy=Math.max.apply(null,ys);
   const sc=Math.min((cw-56)/Math.max(mxx-mnx,1),(ch-76)/Math.max(mxy-mny,1));
   const mx=(mnx+mxx)/2,my=(mny+mxy)/2,cx=ox+cw/2,cy=oy+ch/2-8;
   ctx.strokeStyle="#e8eae5";ctx.lineWidth=1;ctx.strokeRect(ox+1,oy+1,cw-2,ch-2);
   ctx.setLineDash([12,7,2,7]);ctx.strokeStyle=S.red?"#d12f2a":"#c94f3d";
   ctx.beginPath();ctx.moveTo(cx,oy+16);ctx.lineTo(cx,oy+ch-26);ctx.stroke();
   ctx.beginPath();ctx.moveTo(ox+16,cy);ctx.lineTo(ox+cw-16,cy);ctx.stroke();ctx.setLineDash([]);
   function seg(e,color,lw,alpha){
     const a=proj(cur,nm,e[0]),b=proj(cur,nm,e[1]);
     ctx.strokeStyle=color;ctx.lineWidth=lw;ctx.globalAlpha=alpha;
     ctx.beginPath();ctx.moveTo(cx+(a[0]-mx)*sc,cy+(a[1]-my)*sc);
     ctx.lineTo(cx+(b[0]-mx)*sc,cy+(b[1]-my)*sc);ctx.stroke();ctx.globalAlpha=1;
   }
   if(S.mode==="views")p.grid.forEach(function(e){seg(e,S.red?"#d12f2a":"#9aa2ae",.6,.55)});
   if(S.inner&&cur.inner_edges)edgesToPairs(cur.inner_edges).forEach(function(e){
     seg(e,S.red?"#d12f2a":"#6f9ec9",.65,.42)});
   if(S.tubes&&cur.tube_edges)edgesToPairs(cur.tube_edges).forEach(function(e){
     seg(e,"#b07a3a",.7,.55)});
   p.bone.forEach(function(e){seg(e,S.red?"#d12f2a":"#2b3038",1.35,.95)});
   ctx.fillStyle="#22262c";ctx.font="13px sans-serif";ctx.fillText(labels[k],ox+12,oy+22);
   ctx.fillStyle="#6b7280";ctx.font="11px sans-serif";
   ctx.fillText("展开比 "+cur.unwrap_ratio.toFixed(4)+" · 接缝 "+cur.seam.seam_ratio.toFixed(2),ox+12,oy+ch-12);
 });
}
function drawUnwrap(w,h){
 const pad=46,uw=w-pad*2,uh=h-pad*2-58,x0=pad,y0=pad+22;
 const img=new Image();img.src=DATA.pattern.data_uri;
 if(img.complete&&img.naturalWidth)ctx.drawImage(img,x0,y0,uw,uh*.78);
 else{ctx.fillStyle="#eef1f6";ctx.fillRect(x0,y0,uw,uh*.78);
      ctx.fillStyle="#6b7280";ctx.font="12px sans-serif";
      ctx.fillText("程序化六层纹带加载中…",x0+12,y0+26)}
 ctx.strokeStyle="#e8eae5";ctx.strokeRect(x0,y0,uw,uh*.78);
 ctx.strokeStyle="#c0392b";ctx.lineWidth=2;
 ctx.beginPath();ctx.moveTo(x0,y0);ctx.lineTo(x0,y0+uh*.78);ctx.stroke();
 ctx.beginPath();ctx.moveTo(x0+uw,y0);ctx.lineTo(x0+uw,y0+uh*.78);ctx.stroke();
 ctx.fillStyle="#22262c";ctx.font="13px sans-serif";
 ctx.fillText("展开 UV · 六层："+DATA.pattern.bands.join(" / "),x0,pad+14);
 ctx.fillStyle="#c0392b";ctx.font="12px sans-serif";
 const s=DATA.pattern.seam;
 ctx.fillText("首末列差 ÷ 邻列中位差 = "+s.seam_ratio.toFixed(4)+
   "（仓库区间 0.68–1.21，1 附近即闭合）",x0,y0+uh*.78+20);
 ctx.fillStyle="#6b7280";ctx.font="11px sans-serif";
 const c=DATA.pattern.crop;
 ctx.fillText("2048 → "+c.output_width+" 宽（k="+c.k+"，strength="+c.strength+
   "），不缩回原宽 · 画幅高 "+cur.uv.height_zero_distortion+" px 按 2πr/H 反算",
   x0,y0+uh*.78+38);
 ctx.fillText(DATA.pattern.kind+" · "+DATA.pattern.coldstore_note,x0,y0+uh*.78+54);
}
function draw(){
 if(S.mode==="3d"){gl.style.display="block";flat.style.display="none";render3d()}
 else{gl.style.display="none";flat.style.display="block";drawFlat()}
}
function info(){
 const m=cur,c=m.triview_consistency,st=m.structure,uv=m.uv||{};
 $("#kpi").innerHTML=
  "<div><b>"+m.profile_points+"</b><span>剖面点</span></div>"+
  "<div><b>"+(st.shape_unchanged?"一致":"不一致")+"</b><span>外壳 sha256 前后</span></div>"+
  "<div><b>"+DATA.pattern.seam.seam_ratio.toFixed(4)+"</b><span>纹带接缝比</span></div>"+
  "<div><b>"+(uv.height_zero_distortion||0)+"</b><span>零畸变画幅高 px</span></div>";
 $("#info").innerHTML=
  "<span class='tag'>"+m.class+"</span><b>"+m.title+"</b> · "+m.meta+"<br>"+
  "几何只解一次：可旋转 3D / 三视 / 线稿 / 展开 共用同一份 "+(m.verts.length/3)+
  " 顶点；圆器三视最大径偏差 <b>"+c.max_disagreement.toFixed(1)+"px</b>。<br>"+
  "<b>A 结构层</b>：内壁 <b>"+(st.inner_wall?"开":"不适用")+"</b>（"+
  (st.inner_edge_segments||0)+" 段）· 管状构件 <b>"+(st.tube_extras?"开":"不适用")+
  "</b>（"+(st.tube_edge_segments||0)+" 段）· 外壳 sha256 <b>"+
  st.shell_sha256_after.slice(0,12)+"…</b> 前后一致 = 形没漂。<br>"+
  "<b>B 装饰层</b>：六层程序纹带，接缝比 <b>"+DATA.pattern.seam.seam_ratio.toFixed(4)+
  "</b>（"+(DATA.pattern.seam.closed?"闭合":"未闭合")+"），UV 弧长参数化，画幅高按 2πr/H 反算。<br>"+
  "<span class='warn'>口径：内壁/管件为推断结构，显式开关，不混入「1:1 复刻」；"+
  "纹带是程序化母本，非仓库 30 卷青花真迹；GB 级真迹母本挂 Releases 冷存。</span><br>"+
  "<span style='color:#6b7280'>"+m.source_note+" · 单文件零外链、断网可开 · "+
  "贴图/内壁/管件只增层，不改任何外壳顶点。</span>";
 document.querySelectorAll("#cases button").forEach(function(b){b.classList.toggle("on",b.dataset.key===m.key)});
 document.querySelectorAll("#modes button[data-mode]").forEach(function(b){b.classList.toggle("on",b.dataset.mode===S.mode)});
 $("#inner").classList.toggle("on",S.inner);$("#tubes").classList.toggle("on",S.tubes);
 $("#tex").classList.toggle("on",S.tex);$("#single").classList.toggle("on",S.single);
 $("#red").classList.toggle("rec",S.red);$("#spin").classList.toggle("on",S.spin);
 $("#dens").textContent="网格："+["密","中","疏"][S.dens-1];
}
function setMode(m){S.mode=m;if(m==="3d")refresh3d();draw();info()}
function setCase(k){const n=DATA.cases.find(function(x){return x.key===k});if(!n)return;
 cur=n;S.saucer=true;refresh3d();draw();info()}
function initUI(){
 const box=$("#cases");
 DATA.cases.forEach(function(m){const b=document.createElement("button");b.dataset.key=m.key;
  b.textContent=m.title;b.onclick=function(){setCase(m.key)};box.appendChild(b)});
 document.querySelectorAll("#modes button[data-mode]").forEach(function(b){b.onclick=function(){setMode(b.dataset.mode)}});
 function tog(id,key){$("#"+id).onclick=function(){S[key]=!S[key];refresh3d();draw();info()}}
 tog("inner","inner");tog("tubes","tubes");tog("tex","tex");tog("single","single");
 $("#dens").onclick=function(){S.dens=S.dens%3+1;refresh3d();draw();info()};
 $("#red").onclick=function(){S.red=!S.red;refresh3d();draw();info()};
 $("#spin").onclick=function(){S.spin=!S.spin;info()};
 $("#reset").onclick=function(){S.yaw=.62;S.pitch=.28;S.radius=2650;render3d();draw()};
 $("#dl").onclick=function(){const c=S.mode==="3d"?gl:flat;const a=document.createElement("a");
  a.download=cur.key+"_"+S.mode+"_AB.png";a.href=c.toDataURL("image/png");a.click()};
 stage.addEventListener("pointerdown",function(e){if(S.mode!=="3d")return;S.drag=true;S.lx=e.clientX;S.ly=e.clientY;stage.setPointerCapture(e.pointerId)});
 stage.addEventListener("pointermove",function(e){if(!S.drag)return;
  S.yaw+=(e.clientX-S.lx)*.006;S.pitch=Math.max(-1.35,Math.min(1.35,S.pitch+(e.clientY-S.ly)*.005));
  S.lx=e.clientX;S.ly=e.clientY;render3d()});
 stage.addEventListener("pointerup",function(){S.drag=false});
 stage.addEventListener("pointercancel",function(){S.drag=false});
 stage.addEventListener("wheel",function(e){if(S.mode!=="3d")return;e.preventDefault();
  S.radius=Math.max(1300,Math.min(6000,S.radius*(e.deltaY>0?1.08:.93)));render3d()},{passive:false});
 window.addEventListener("keydown",function(e){
  const k=e.key.toLowerCase();
  if(k==="1")setMode("3d");else if(k==="2")setMode("views");else if(k==="3")setMode("line");
  else if(k==="4")setMode("unwrap");else if(k==="i")$("#inner").click();
  else if(k==="g")$("#tubes").click();else if(k==="t")$("#tex").click();
  else if(k==="m")$("#single").click();else if(k==="w")$("#dens").click();
  else if(k==="c")$("#red").click();else if(k==="r")$("#reset").click();
  else if(k==="v"){S.saucer=!S.saucer;refresh3d();draw()}
  else if(k===" "){e.preventDefault();$("#spin").click()}
 });
 window.addEventListener("resize",resize);
}
function loop(){if(S.spin&&S.mode==="3d"){S.yaw+=.006;render3d()}requestAnimationFrame(loop)}
initGL();initUI();refresh3d();resize();info();loop();
</script></body></html>'''


def build_page(models: list, pack: dict, focus: str | None,
               title: str, out_path: str) -> dict:
    data = {"cases": models, "focus": focus or models[0]["key"],
            "pattern": {"data_uri": pack["data_uri"], "bands": pack["bands"],
                        "seam": pack["seam"], "crop": pack["crop"],
                        "kind": pack["kind"],
                        "coldstore_note": pack["coldstore_note"]}}
    lib = zpage.text_embed(THREE_PATH)
    allow = set(zpage.SAFE_LEFTOVERS) | set(zpage.PLACEHOLDER.findall(lib))
    html = zpage.fill(TPL, {
        "TITLE": title, "LIB3": lib,
        "DATA": json.dumps(data, ensure_ascii=False, separators=(",", ":")),
    }, allow=allow)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    off = wire3d.offline_check(html)
    return {"path": out_path, "bytes": len(html.encode("utf-8")),
            "offline": off, "models": len(models), "focus": data["focus"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--registry", default=os.path.join(ROOT, "examples/wire3d/registry_ab.json"))
    ap.add_argument("--out", default=os.path.join(ROOT, "out/wire3d_ab"))
    ap.add_argument("--copy-to", default=None)
    a = ap.parse_args()
    models, pack = wire3d_ab.build_all_ab(a.registry)
    reports = [build_page(models, pack, None,
                          "A+B 升级 · 拓扑线框可旋转 3D",
                          os.path.join(a.out, "AB_拓扑线框可旋转3D.html"))]
    for m in models:
        reports.append(build_page([m], pack, m["key"],
                                  "%s · 内壁/管件/纹饰 UV" % m["title"],
                                  os.path.join(a.out, "%s_AB.html" % m["key"])))
    pack["image"].save(os.path.join(a.out, "六层纹饰带_闭合版.png"))
    # 含内壁层的矢量三视（A 的 2D 证据）
    tri = wire3d_ab.export_triview_ab_svg(models,
                                          os.path.join(a.out, "AB_三视图含内壁"))
    objs = [wire3d.write_obj(m, os.path.join(a.out, "obj", m["key"] + ".obj"))
            for m in models]
    if a.copy_to:
        import shutil
        shutil.copyfile(reports[0]["path"], a.copy_to)
        shutil.copyfile(tri["files"]["pdf"],
                        os.path.splitext(a.copy_to)[0] + "_三视图.pdf")
    man = {"version": "2.6", "method": "A_inner_wall_tubes + B_pattern_uv",
           "source_repo": "q1z2q3-debug/zhiqi-shangxiang @4a68f07 (MIT)",
           "pattern": {"seam": pack["seam"], "crop": pack["crop"],
                       "png_bytes": pack["png_bytes"], "bands": pack["bands"],
                       "kind": pack["kind"], "coldstore_note": pack["coldstore_note"],
                       "data_uri_inline": wire3d_ab.offline_safe(pack["data_uri"])},
           "structure": [{"key": m["key"], **m["structure"]} for m in models],
           "uv": [{"key": m["key"], **m["uv"]} for m in models if "uv" in m],
           "pages": reports, "triview": tri["manifest"],
           "obj_files": [os.path.relpath(p, ROOT) for p in objs],
           "offline_all_ok": all(r["offline"]["ok"] for r in reports),
           "single_variable_ok": all(m["structure"]["shape_unchanged"]
                                     for m in models)}
    with open(os.path.join(a.out, "ab.manifest.json"), "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    for r in reports:
        print("%-40s %7.2f KB offline=%s" %
              (os.path.basename(r["path"]), r["bytes"] / 1024, r["offline"]["ok"]))
    print("seam", pack["seam"]["seam_ratio"], "closed", pack["seam"]["closed"])
    print("triview", tri["manifest"]["path_count"], "paths | OBJ", len(objs),
          "| all offline", man["offline_all_ok"],
          "| single variable", man["single_variable_ok"])


if __name__ == "__main__":
    main()
