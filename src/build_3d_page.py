#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_3d_page.py — 单文件、零外链、断网可开的可旋转 3D 拓扑线框页（v2.5）

复用制器尚象仓库的方法内核（third_party/zhiqi_core/page.py）：
  - 占位符强校验 fill()：缺键/残留立刻报错
  - 零外链自检 external_refs / HOUSE_HOSTS（w3 为 XML 命名空间，不算真外链）
  - 三档视图（展开／线稿／三维）+ 本项目新增「三视」档
  - three.js 直接文本内嵌（text_embed 口径），省 base64 33% 膨胀

一页之内：器型切换、拖拽/触摸旋转、滚轮缩放、网格密度、红线模式、自转、
V 键切托碟、下载当前视图 PNG；全部数据内联，无 fetch、无 CDN。
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "third_party"))
import wire3d                     # noqa: E402
from zhiqi_core import page as zpage  # noqa: E402

THREE_PATH = os.path.join(ROOT, "third_party", "zhiqi_vendor", "three.min.js")

TPL = r'''<!doctype html><html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1">
<title>__TITLE__</title>
<style>
:root{--bg:#f5f6f3;--card:#fff;--ink:#22262c;--sub:#6b7280;--line:#e3e6e0;--red:#c0392b;--blue:#3b6ea8}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif}
header{padding:12px 16px 8px;max-width:1180px;margin:0 auto}
h1{font-size:19px;margin:0 0 3px}header p{margin:0;color:var(--sub);font-size:12px}
.wrap{max-width:1180px;margin:0 auto;padding:0 12px 18px}
.bar{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:9px 0}
button{font:inherit;font-size:12px;border:1px solid var(--line);background:var(--card);
color:var(--ink);padding:6px 10px;border-radius:8px;cursor:pointer}
button.on{background:#20242a;color:#fff;border-color:#20242a}
button.rec{background:var(--red);color:#fff;border-color:var(--red)}
.sep{width:1px;height:20px;background:var(--line);margin:0 3px}
.stage{position:relative;width:100%;height:min(72vh,720px);background:var(--card);
border:1px solid var(--line);border-radius:12px;overflow:hidden;touch-action:none}
.stage canvas{position:absolute;inset:0;width:100%;height:100%;display:block}
#flat{z-index:2;background:var(--card)}
.info{background:var(--card);border:1px solid var(--line);border-radius:12px;
padding:11px 13px;margin-top:9px;font-size:12px;line-height:1.7}
.info b{color:var(--blue)}.info .tag{display:inline-block;background:#eef3f9;color:var(--blue);
border-radius:20px;padding:1px 8px;margin-right:6px;font-size:11px}
.info .warn{color:var(--red)}.hint{color:var(--sub);font-size:11px;margin-top:6px}
.kpi{display:grid;grid-template-columns:repeat(4,1fr);gap:7px;margin-top:9px}
.kpi div{background:var(--card);border:1px solid var(--line);border-radius:9px;padding:8px 10px}
.kpi b{display:block;font-size:15px;color:var(--blue)}.kpi span{font-size:10px;color:var(--sub)}
</style></head><body>
<header><h1>__TITLE__</h1>
<p>拓扑线框三视图 · 单源 3D 模型驱动 ｜ 拖拽旋转 · 滚轮缩放 · 零外链断网可开</p></header>
<div class="wrap">
<div class="bar" id="cases"></div>
<div class="bar" id="modes">
 <span class="sep"></span><button data-mode="3d" class="on">① 三维可旋转</button>
 <button data-mode="views">② 三视图</button><button data-mode="line">③ 线稿</button>
 <button data-mode="unwrap">④ 展开 UV</button><span class="sep"></span>
 <button id="dens">网格：中</button><button id="red">红线</button>
 <button id="spin">自转</button><button id="reset">重置</button><button id="dl">下载 PNG</button>
</div>
<div class="stage" id="stage"><canvas id="gl"></canvas><canvas id="flat"></canvas></div>
<div class="kpi" id="kpi"></div>
<div class="info" id="info"></div>
<div class="hint">快捷键：1/2/3/4 切档 · W 切网格密度 · C 切红线 · 空格自转 · R 重置 · V 切托碟（菩提壶）</div>
</div>
<script>__LIB3__</script>
<script>
"use strict";
const DATA=__DATA__;
const $=function(s){return document.querySelector(s)};
const stage=$("#stage"),gl=$("#gl"),flat=$("#flat"),ctx=flat.getContext("2d");
let cur=DATA.cases.find(function(x){return x.key===DATA.focus})||DATA.cases[0];
const S={mode:"3d",dens:2,yaw:.62,pitch:.28,radius:2650,red:false,spin:false,saucer:true,drag:false,lx:0,ly:0};
const COL={grid:0x8b93a1,bone:0x2b3038,red:0xd12f2a};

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
function lineObj(ps,col,op){
 const g=new THREE.BufferGeometry();
 g.setAttribute("position",new THREE.Float32BufferAttribute(flatPairs(ps),3));
 return new THREE.LineSegments(g,new THREE.LineBasicMaterial({color:col,transparent:true,opacity:op,depthTest:false}));
}
let renderer,scene,camera,gridObj,boneObj;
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
 ctx.setTransform(dpr,0,0,dpr,0,0);
 draw();
}
function refresh3d(){
 if(!renderer)return;
 if(gridObj){scene.remove(gridObj);gridObj.geometry.dispose();gridObj.material.dispose()}
 if(boneObj){scene.remove(boneObj);boneObj.geometry.dispose();boneObj.material.dispose()}
 const stride=[1,2,3][S.dens-1],p=pairs(cur,stride);
 gridObj=lineObj(p.grid,S.red?COL.red:COL.grid,S.red ? .40 : .52);
 boneObj=lineObj(p.bone,S.red?COL.red:COL.bone,S.red ? .95 : .92);
 scene.add(gridObj);scene.add(boneObj);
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
function drawFlat(){
 const w=stage.clientWidth,h=stage.clientHeight;
 ctx.clearRect(0,0,w,h);ctx.fillStyle="#ffffff";ctx.fillRect(0,0,w,h);
 if(S.mode==="unwrap"){drawUnwrap(w,h);return}
 const names=S.mode==="views"?["front","side","top"]:["front"];
 const labels=S.mode==="views"?["正视图","侧视图","俯视图"]:["线稿 · 正视"];
 const vertical=w<700;
 const cw=vertical?w:(w/names.length),ch=vertical?(h/names.length):h;
 const stride=[1,2,3][S.dens-1],p=pairs(cur,stride);
 names.forEach(function(nm,k){
   const ox=vertical?0:k*cw,oy=vertical?k*ch:0;
   const set=S.mode==="line"?p.bone:p.grid.concat(p.bone);
   const xs=[],ys=[];
   set.forEach(function(e){const a=proj(cur,nm,e[0]),b=proj(cur,nm,e[1]);
     xs.push(a[0],b[0]);ys.push(a[1],b[1])});
   if(!xs.length)return;
   const mnx=Math.min.apply(null,xs),mxx=Math.max.apply(null,xs);
   const mny=Math.min.apply(null,ys),mxy=Math.max.apply(null,ys);
   const sc=Math.min((cw-56)/Math.max(mxx-mnx,1),(ch-76)/Math.max(mxy-mny,1));
   const mx=(mnx+mxx)/2,my=(mny+mxy)/2,cx=ox+cw/2,cy=oy+ch/2-8;
   // 分区边框与中心轴线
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
   p.bone.forEach(function(e){seg(e,S.red?"#d12f2a":"#2b3038",1.35,.95)});
   ctx.fillStyle="#22262c";ctx.font="13px sans-serif";
   ctx.fillText(labels[k],ox+12,oy+22);
   ctx.fillStyle="#6b7280";ctx.font="11px sans-serif";
   ctx.fillText("展开比 "+cur.unwrap_ratio.toFixed(4)+" · 接缝 "+cur.seam.seam_ratio.toFixed(2),ox+12,oy+ch-12);
 });
}
function drawUnwrap(w,h){
 const R=cur.sample_rows,Sg=cur.seg,pad=46;
 const uw=w-pad*2,uh=h-pad*2-30,x0=pad,y0=pad+22;
 const stride=[1,2,3][S.dens-1];
 ctx.strokeStyle="#e8eae5";ctx.strokeRect(x0,y0,uw,uh);
 ctx.strokeStyle=S.red?"#d12f2a":"#aab2bd";ctx.lineWidth=.8;ctx.globalAlpha=.8;
 for(let i=0;i<=Sg;i+=stride){const x=x0+uw*i/Sg;ctx.beginPath();ctx.moveTo(x,y0);ctx.lineTo(x,y0+uh);ctx.stroke()}
 for(let j=0;j<=R;j+=Math.max(1,Math.floor(stride/1))){const y=y0+uh*j/R;ctx.beginPath();ctx.moveTo(x0,y);ctx.lineTo(x0+uw,y);ctx.stroke()}
 ctx.globalAlpha=1;ctx.lineWidth=2;ctx.strokeStyle="#c0392b";
 ctx.beginPath();ctx.moveTo(x0,y0);ctx.lineTo(x0,y0+uh);ctx.stroke();
 ctx.beginPath();ctx.moveTo(x0+uw,y0);ctx.lineTo(x0+uw,y0+uh);ctx.stroke();
 ctx.fillStyle="#22262c";ctx.font="13px sans-serif";ctx.fillText("展开 UV · 首末列闭合接缝",x0,pad+14);
 ctx.fillStyle="#c0392b";ctx.font="12px sans-serif";
 ctx.fillText("首末列差 ÷ 邻列中位差 = "+cur.seam.seam_ratio.toFixed(3)+"（1 附近即闭合）",x0,y0+uh+20);
 ctx.fillStyle="#6b7280";ctx.font="11px sans-serif";
 ctx.fillText("宽 2πr / 高 H = "+cur.unwrap_ratio.toFixed(4)+" · "+cur.profile_points+" 点剖面 · "+Sg+" 列",x0,y0+uh+38);
}
function draw(){
 if(S.mode==="3d"){gl.style.display="block";flat.style.display="none";render3d()}
 else{gl.style.display="none";flat.style.display="block";drawFlat()}
}
function info(){
 const m=cur,c=m.triview_consistency;
 $("#kpi").innerHTML=
  "<div><b>"+m.profile_points+"</b><span>剖面点</span></div>"+
  "<div><b>"+m.seg+"</b><span>环向列</span></div>"+
  "<div><b>"+m.edge_count+"</b><span>拓扑边</span></div>"+
  "<div><b>"+m.unwrap_ratio.toFixed(4)+"</b><span>展开比 2πr/H</span></div>";
 $("#info").innerHTML=
  "<span class='tag'>"+m.class+"</span><b>"+m.title+"</b> · "+m.meta+"<br>"+
  "几何只解一次：可旋转 3D / 三视 / 线稿 / 展开 共用同一份 "+(m.verts.length/3)+" 顶点；"+
  "正/侧/俯由同一顶点集正交投影，最大径偏差 <b>"+c.max_disagreement.toFixed(1)+"px</b>（"+c.note+"）。<br>"+
  "闭合判据 "+m.seam.judge+" = <b>"+m.seam.seam_ratio.toFixed(3)+"</b>；"+
  "插值 <b>"+m.interp+"</b>，棱线档 <b>"+(m.facets||"圆器")+"</b>；"+
  "来源 <span class='"+(m.source_note.indexOf("实测")>=0?"":"warn")+"'>"+m.source_note+"</span>。<br>"+
  "<span style='color:#6b7280'>口径：仓库实测剖面（梅瓶35/葫芦45）与本项目图面推断分开标注；"+
  "三视来自同一模型，不是各自描摹；单文件零外链，断网可开。</span>";
 document.querySelectorAll("#cases button").forEach(function(b){b.classList.toggle("on",b.dataset.key===m.key)});
 document.querySelectorAll("#modes button[data-mode]").forEach(function(b){b.classList.toggle("on",b.dataset.mode===S.mode)});
 $("#red").classList.toggle("rec",S.red);$("#spin").classList.toggle("on",S.spin);
 $("#dens").textContent="网格："+["密","中","疏"][S.dens-1];
}
function setMode(m){S.mode=m;if(m==="3d")refresh3d();draw();info()}
function setCase(k){const n=DATA.cases.find(function(x){return x.key===k});if(!n)return;cur=n;S.saucer=true;refresh3d();draw();info()}
function initUI(){
 const box=$("#cases");
 DATA.cases.forEach(function(m){const b=document.createElement("button");b.dataset.key=m.key;
  b.textContent=m.title;b.onclick=function(){setCase(m.key)};box.appendChild(b)});
 document.querySelectorAll("#modes button[data-mode]").forEach(function(b){b.onclick=function(){setMode(b.dataset.mode)}});
 $("#dens").onclick=function(){S.dens=S.dens%3+1;refresh3d();draw();info()};
 $("#red").onclick=function(){S.red=!S.red;refresh3d();draw();info()};
 $("#spin").onclick=function(){S.spin=!S.spin;info()};
 $("#reset").onclick=function(){S.yaw=.62;S.pitch=.28;S.radius=2650;render3d();draw()};
 $("#dl").onclick=function(){const c=S.mode==="3d"?gl:flat;const a=document.createElement("a");
  a.download=cur.key+"_" + S.mode + ".png";a.href=c.toDataURL("image/png");a.click()};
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
  else if(k==="4")setMode("unwrap");else if(k==="w")$("#dens").click();else if(k==="c")$("#red").click();
  else if(k==="r")$("#reset").click();else if(k==="v"){S.saucer=!S.saucer;refresh3d();draw()}
  else if(k===" "){e.preventDefault();$("#spin").click()}
 });
 window.addEventListener("resize",resize);
}
function loop(){if(S.spin&&S.mode==="3d"){S.yaw+=.006;render3d()}requestAnimationFrame(loop)}
initGL();initUI();refresh3d();resize();info();loop();
</script></body></html>'''


def build_page(models: list, focus: str | None, title: str, out_path: str) -> dict:
    data = {"cases": models, "focus": focus or models[0]["key"]}
    lib = zpage.text_embed(THREE_PATH)
    # 复用仓库 fill() 时抓到：three.min.js 内部还有 __THREE_DEVTOOLS__ 等双下划线
    # 全局符号，旧 SAFE_LEFTOVERS 只放行 __THREE__。做法不是改第三方源码，
    # 而是把「库内部符号」自动加入 allow；模板自身的真占位符仍会被强校验拦下。
    allow = set(zpage.SAFE_LEFTOVERS) | set(zpage.PLACEHOLDER.findall(lib))
    html = zpage.fill(TPL, {
        "TITLE": title,
        "LIB3": lib,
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
    ap.add_argument("--registry", default=os.path.join(ROOT, "examples/wire3d/registry.json"))
    ap.add_argument("--out", default=os.path.join(ROOT, "out/wire3d"))
    ap.add_argument("--copy-to", default=None, help="额外复制主页面到该绝对路径")
    a = ap.parse_args()
    models = wire3d.build_all(a.registry)
    reports = []
    # 主页面：全部器型
    main_path = os.path.join(a.out, "拓扑线框三视图_可旋转3D.html")
    reports.append(build_page(models, None, "拓扑线框三视图 · 可旋转 3D", main_path))
    # 每器型独立单文件页（registry 每格生成一页，沿用仓库谱系墙口径）
    for m in models:
        p = os.path.join(a.out, "%s_可旋转3D.html" % m["key"])
        reports.append(build_page([m], m["key"],
                                  "%s · 拓扑线框可旋转 3D" % m["title"], p))
    # 矢量三视图 PDF（全部器型，全路径 0 文字对象）
    tri = wire3d.export_triview_svg(models, os.path.join(a.out, "拓扑线框三视图"))
    # OBJ：可导入 Blender 的真实 3D 面网格
    objs = []
    for m in models:
        objs.append(wire3d.write_obj(m, os.path.join(a.out, "obj", m["key"] + ".obj")))
    if a.copy_to:
        import shutil
        shutil.copyfile(main_path, a.copy_to)
        shutil.copyfile(tri["files"]["pdf"],
                        os.path.splitext(a.copy_to)[0] + "_三视图.pdf")
    man = {"version": "2.5", "method": "single_3d_model_driven_pages",
           "source_repo": "q1z2q3-debug/zhiqi-shangxiang @4a68f07 (MIT)",
           "three_revision": "inline vendor (three.min.js, MIT)",
           "pages": reports, "triview": tri["manifest"],
           "obj_files": [os.path.relpath(p, ROOT) for p in objs],
           "offline_all_ok": all(r["offline"]["ok"] for r in reports)}
    with open(os.path.join(a.out, "wire3d.manifest.json"), "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    for r in reports:
        print("%-46s %7.2f KB  offline=%s real_external=%d" %
              (os.path.basename(r["path"]), r["bytes"] / 1024,
               r["offline"]["ok"], r["offline"]["real_external"]))
    print("triview PDF:", tri["files"]["pdf"], "paths", tri["manifest"]["path_count"])
    print("OBJ:", len(objs), "files | all offline:", man["offline_all_ok"])


if __name__ == "__main__":
    main()
