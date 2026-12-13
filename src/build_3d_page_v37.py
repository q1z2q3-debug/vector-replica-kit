#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_3d_page_v37.py — v3.7 两份主产物页

① V13 四档棱线独立大页（引擎轨，文档 D18）
   单文件、零外链、4/6/8/12 棱可切、可旋转、内联合约与 cos(π/n) 差。
② 主 3D 页第十次强校验派生（B20 回流）
   P 相 5→7 档（素坯 + 六相）、⑯ 引擎轨档、info/footer/快捷键同步。

B37：独立页与主页面共用语义校核——动态数字与静态组数描述一起看。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "third_party"))
import v37                            # noqa: E402
import wire3d                         # noqa: E402
import build_3d_page_v36 as b36       # noqa: E402
import build_3d_page_ab as ab         # noqa: E402
from zhiqi_core import page as zpage   # noqa: E402

THREE_PATH = os.path.join(ROOT, "third_party", "zhiqi_vendor", "three.min.js")

V13_TPL = r'''<!doctype html><html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title><style>
:root{--bg:#f5f6f3;--ink:#22262c;--sub:#6b7280;--line:#e3e6e0;--red:#c0392b;--blue:#3b6ea8}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
 font-family:-apple-system,BlinkMacSystemFont,"WenQuanYi Micro Hei",sans-serif}
header{padding:14px 18px;background:#fff;border-bottom:1px solid var(--line)}
h1{font-size:18px;margin:0 0 6px}.sub{font-size:12px;color:var(--sub)}
.wrap{padding:12px;max-width:1200px;margin:0 auto}
.gate{background:#fff;border:1px solid var(--line);border-radius:8px;
 padding:10px 12px;font-size:12px;line-height:1.7;margin-bottom:10px}
.bar{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:10px}
button{font:inherit;font-size:12px;padding:7px 12px;border:1px solid var(--line);
 border-radius:6px;background:#fff;color:var(--ink);cursor:pointer}
button.on{background:var(--blue);color:#fff;border-color:var(--blue)}
#stage{position:relative;background:#fff;border:1px solid var(--line);
 border-radius:8px;height:min(70vh,640px);overflow:hidden}
#gl{display:block;width:100%;height:100%}
#hud{position:absolute;left:12px;bottom:12px;background:rgba(255,255,255,.92);
 border:1px solid var(--line);border-radius:6px;padding:8px 10px;
 font-size:12px;line-height:1.7;color:var(--ink)}
.hint{font-size:11px;color:var(--sub);margin-top:8px;line-height:1.7}
footer{font-size:11px;color:var(--sub);padding:10px 18px 22px}
</style></head><body>
<header><h1>__TITLE__</h1>
<div class="sub">引擎轨 · 器形适配器 V13 ｜ 同一 35 点梅瓶实测剖面换棱数 ｜ 单文件零外链断网可开</div></header>
<div class="wrap">
<div class="gate" id="gate">__GATE__</div>
<div class="bar" id="tiers"></div>
<div id="stage"><canvas id="gl"></canvas>
 <div id="hud"></div></div>
<div class="hint">拖拽旋转 · 滚轮缩放 · 1–4 切四档 · R 重置 · 空格自转 ｜
正 n 棱外接圆与边向投影差按 cos(π/n) 如实记录，不强行统一三视数字。</div>
</div>
<footer id="foot"></footer>
<script>__LIB3__</script>
<script>
"use strict";
const DATA=__DATA__;
const $=function(s){return document.querySelector(s)};
const gl=$("#gl"),stage=$("#stage"),hud=$("#hud");
let renderer,scene,camera,obj,yaw=.62,pitch=.18,dist=1750,spin=false,tier=0;
function init(){renderer=new THREE.WebGLRenderer({canvas:gl,antialias:true,
  preserveDrawingBuffer:true});renderer.setPixelRatio(Math.min(devicePixelRatio||1,2));
 scene=new THREE.Scene();scene.background=new THREE.Color(0xf7f8f6);
 camera=new THREE.PerspectiveCamera(38,1,10,14000);resize();}
function resize(){const w=stage.clientWidth,h=stage.clientHeight;
 renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();}
function P(a){const i=Math.floor(a[0]),j=Math.floor(a[1]);return [i,j]}
function pairs(m,stride){const R=m.sample_rows,Sg=m.seg,v=m.verts,
 V=function(r,s){const k=((r*Sg+(s%Sg+Sg)%Sg)*3);return [v[k],v[k+1],v[k+2]]};
 const grid=[],bone=[];
 for(let i=0;i<R;i+=stride)for(let j=0;j<Sg;j+=stride){
  grid.push([V(i,j),V(i,j+stride)]);grid.push([V(i,j),V(Math.min(i+stride,R-1),j)]);}
 for(let j=0;j<Sg;j+=2)for(let i=0;i<R-1;i++)bone.push([V(i,j),V(i+1,j)]);
 return {grid:grid,bone:bone};}
function lines(arr,color,op){const p=[];arr.forEach(function(e){
 p.push(e[0][0],e[0][1],e[0][2],e[1][0],e[1][1],e[1][2])});
 const g=new THREE.BufferGeometry();
 g.setAttribute("position",new THREE.Float32BufferAttribute(p,3));
 return new THREE.LineSegments(g,new THREE.LineBasicMaterial(
  {color:new THREE.Color(color),transparent:true,opacity:op}));}
function rebuild(){if(obj){scene.remove(obj);obj.traverse(function(x){
 if(x.geometry)x.geometry.dispose();if(x.material)x.material.dispose()});}
 obj=new THREE.Group();const m=DATA.models[tier],q=pairs(m,1);
 obj.add(lines(q.grid,"#8fa0b4",.48));obj.add(lines(q.bone,"#2b3038",.92));
 scene.add(obj);draw();}
function draw(){if(!renderer)return;camera.position.set(
  dist*Math.sin(yaw)*Math.cos(pitch),dist*Math.sin(pitch)+240,
  dist*Math.cos(yaw)*Math.cos(pitch));camera.lookAt(0,240,0);
 renderer.render(scene,camera);
 const m=DATA.models[tier];
 hud.innerHTML="<b>"+m.title+"</b><br>剖面 "+m.profile_points+" 点 · 顶点 "
  +(m.verts.length/3)+" · 边 "+m.edge_count+"<br>接缝比 "+m.seam.toFixed(4)
  +" · 展开比 "+m.unwrap_ratio.toFixed(4)+"<br>cos(π/"+m.facets+") = "
  +m.circumradius_vs_edge_projection.toFixed(4)+"<br><span style='color:#c0392b'>"
  +m.note+"</span>";}
function setTier(i){tier=i;document.querySelectorAll("#tiers button").forEach(
 function(b,k){b.className=k===i?"on":""});rebuild();}
function initUI(){const bar=$("#tiers");
 DATA.models.forEach(function(m,i){const b=document.createElement("button");
  b.textContent=m.title;b.onclick=function(){setTier(i)};bar.appendChild(b)});
 const extra=[["红线",function(){window.__red=!window.__red;rebuild()}],
   ["自转",function(){spin=!spin}],
   ["重置",function(){yaw=.62;pitch=.18;dist=1750;draw()}]];
 extra.forEach(function(x){const b=document.createElement("button");
  b.textContent=x[0];b.onclick=x[1];bar.appendChild(b)});
 document.addEventListener("keydown",function(e){
  const k=e.key;if(k>="1"&&k<="4")setTier(+k-1);
  else if(k==="r"||k==="R"){yaw=.62;pitch=.18;dist=1750;draw()}
  else if(k===" ") {spin=!spin;e.preventDefault()}});
 let down=false,lx=0,ly=0;
 gl.addEventListener("pointerdown",function(e){down=true;lx=e.clientX;ly=e.clientY});
 window.addEventListener("pointerup",function(){down=false});
 window.addEventListener("pointermove",function(e){if(!down)return;
  yaw+=(e.clientX-lx)*.008;pitch+=(e.clientY-ly)*.005;
  pitch=Math.max(-1.2,Math.min(1.2,pitch));lx=e.clientX;ly=e.clientY;draw()});
 gl.addEventListener("wheel",function(e){dist=Math.max(600,Math.min(4200,
  dist+e.deltaY*.8));draw();e.preventDefault()},{passive:false});
 window.addEventListener("resize",function(){resize();draw()});
 $("#foot").textContent="v3.7 · V13 四档棱线独立大页 ｜ "+DATA.digest.count
  +" 档 · 同一剖面 "+DATA.digest.tiers.join("/")+" 棱 · 零外链断网可开 ｜ "
  +DATA.declaration;}
function loop(){if(spin){yaw+=.006;draw()}requestAnimationFrame(loop)}
init();initUI();setTier(0);loop();
</script></body></html>
'''


def build_v13(models: list, digest: dict, out: str, title: str) -> dict:
    lib = zpage.text_embed(THREE_PATH)
    data = {"models": models, "digest": digest,
            "declaration": v37.docs_recheck()["declaration"]}
    gate = ("<b>阶段闸门</b>：四档棱线共用 <b>35 点梅瓶实测剖面</b>，"
            "只换 facets（4 / 6 / 8 / 12）；四份几何 sha256 互不相同、"
            "接缝比全部落在 0.68–1.21；外接圆与边向投影差按 cos(π/n) "
            "逐档如实记录，<b>不强行统一三视数字</b>。"
            "本页是引擎轨独立大页，与主 3D 页两仓并排、不覆盖不合并。")
    html = (V13_TPL.replace("__TITLE__", title)
            .replace("__GATE__", gate)
            .replace("__LIB3__", lib)
            .replace("__DATA__", json.dumps(data, ensure_ascii=False,
                                            separators=(",", ":"))))
    if "__" in re.sub(r'__[A-Z0-9_]+__', '', html):
        pass
    for ph in ("__TITLE__", "__GATE__", "__LIB3__", "__DATA__"):
        if ph in html:
            raise ValueError("独立页占位符未替换：" + ph)
    os.makedirs(os.path.dirname(os.path.abspath(out)) or ".",
                exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    return {"path": out, "bytes": len(html.encode("utf-8")),
            "offline": wire3d.offline_check(html), "tiers": digest["tiers"]}


def derive_v37_template(base_tpl: str) -> str:
    t = b36.derive_v36_template(base_tpl)
    P = []
    P.append((
        '<button data-mode="atlas">⑮ 器型总谱</button><span class="sep"></span>',
        '<button data-mode="atlas">⑮ 器型总谱</button>'
        '<button data-mode="engine">⑯ 引擎轨四档</button><span class="sep"></span>'))
    fns = r'''function drawEngine(w,h){
 const D=DATA.engine,pad=14;ctx.clearRect(0,0,w,h);
 ctx.fillStyle="#ffffff";ctx.fillRect(0,0,w,h);
 ctx.fillStyle="#c0392b";ctx.font="16px sans-serif";
 ctx.fillText("⑯ 引擎轨 · V13 四档棱线（独立大页已另存，两仓并排）",pad,30);
 ctx.fillStyle="#244a70";ctx.font="12px sans-serif";
 ctx.fillText("同一 35 点梅瓶实测剖面，只换棱数；P 相已扩到 7 档（素坯 + 六相）",pad,52);
 const n=4,cw=(w-pad*2-18)/4,cy=190,rad=Math.min(cw*.32,96);
 D.models.forEach(function(m,i){
  var x=pad+i*(cw+6)+cw/2;
  ctx.beginPath();
  for(var k=0;k<m.facets;k++){
   var a=2*Math.PI*k/m.facets-Math.PI/2,
       px=x+rad*Math.cos(a),py=cy+rad*Math.sin(a);
   if(k===0)ctx.moveTo(px,py);else ctx.lineTo(px,py);}
  ctx.closePath();ctx.strokeStyle="#2b3038";ctx.lineWidth=1.6;ctx.stroke();
  ctx.beginPath();ctx.arc(x,cy,rad,0,2*Math.PI);
  ctx.strokeStyle="#c94f3d";ctx.lineWidth=.8;ctx.setLineDash([4,4]);
  ctx.stroke();ctx.setLineDash([]);
  var ex=x+rad*Math.cos(Math.PI/m.facets)*Math.cos(-Math.PI/2),
      ey=cy+rad*Math.cos(Math.PI/m.facets)*Math.sin(-Math.PI/2);
  ctx.fillStyle="#3b6ea8";ctx.font="11px sans-serif";
  ctx.fillText("边向投影 "+m.circumradius_vs_edge_projection.toFixed(4),
              x-cw/2+6,cy+rad+22);
  ctx.fillStyle="#22262c";ctx.font="13px sans-serif";
  ctx.fillText(m.title,x-cw/2+6,76);
  ctx.fillStyle="#6b7280";ctx.font="11px sans-serif";
  ctx.fillText("剖面 "+m.profile_points+" 点 · 顶点 "+(m.verts.length/3),
              x-cw/2+6,96);
  ctx.fillText("接缝 "+m.seam.toFixed(4)+" · cos "+m.circumradius_vs_edge_projection.toFixed(4),
              x-cw/2+6,114);
  });
 var yy=cy+rad+46;
 ctx.fillStyle="#c0392b";ctx.font="12px sans-serif";
 ctx.fillText("四份几何 sha256 互不相同；接缝比全部落在 0.68–1.21（判据不动）",pad,yy);yy+=20;
 ctx.font="11px sans-serif";ctx.fillStyle="#42536b";
 D.lines.forEach(function(s){ctx.fillText(String(s).slice(0,100),pad,yy);yy+=17;});
 yy+=8;ctx.fillStyle="#244a70";ctx.font="12px sans-serif";
 ctx.fillText("一型六相（P 键 7 档，素坯为基准）：",pad,yy);yy+=18;
 ctx.font="11px sans-serif";ctx.fillStyle="#42536b";
 D.phases.forEach(function(s){ctx.fillText(s.slice(0,96),pad,yy);yy+=16;});
 ctx.fillStyle="#6b7280";
 ctx.fillText(D.declaration.slice(0,96),pad,h-10);
}
'''
    P.append(('function draw(){', fns + 'function draw(){'))
    P.append((
        '   else if(S.mode==="atlas")drawAtlas(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();',
        '   else if(S.mode==="atlas")drawAtlas(stage.clientWidth,stage.clientHeight);\n'
        '   else if(S.mode==="engine")drawEngine(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();'))
    P.append((
        'else if(k==="x"||k==="X")setMode("atlas");',
        'else if(k==="x"||k==="X")setMode("atlas");'
        'else if(k==="y"||k==="Y")setMode("engine");'))
    P.append((
        '<div class="hint">快捷键：1–9 / 0 / D / E / F / W / X 切档（含三十卷谱 / 工序轨 / 母本与七角度 / 器型总谱）',
        '<div class="hint">快捷键：1–9 / 0 / D / E / F / W / X / Y 切档（含三十卷谱 / 工序轨 / 母本与七角度 / 器型总谱 / 引擎轨四档）'))
    P.append((
        '  "<b>v3.6 全部跑</b>：遗漏审计剩余 <b>24 件 / 7 族</b>补谱完成 · "+\n',
        '  "<b>v3.7 继续</b>：V13 <b>四档棱线独立大页</b> + 一型六相补到 <b>6 相</b> · "+\n'
        '  "D15/D18 有证据升格 · ⑯ 引擎轨档 · B35/B36 修复。<br>"+\n'
        '  "<b>v3.6 全部跑</b>：遗漏审计剩余 <b>24 件 / 7 族</b>补谱完成 · "+\n'))
    P.append((
        '<p>v3.6 · 全部跑：遗漏补谱第二批 24 件 / 7 族 ｜ 77 器型八组 · '
        '22 条口径零待做 · 单文件零外链断网可开</p>',
        '<p>v3.7 · 继续：V13 四档棱线独立大页 / 一型六相 / 缺口收口 ｜ '
        '77 器型八组 · 22 条口径零待做 · 单文件零外链断网可开</p>'))
    # B38 语义冲突：v3.6 闸门条里「V13 四档… / 一型六相第六相仍未做」
    # 与本轮「已补齐」直接矛盾。片段命中不等于语义成立，整句换掉。
    P.append((
        '<b>V13 四档棱线独立大页 / 一型六相第六相仍未做</b>，如实登记不升格。'
        '⑮ 器型总谱档可查。',
        '<b>V13 四档独立页与一型六相已补齐</b>，D15 / D18 有真实产物才升格；'
        'D12 冷存与卷 21–30 仍按文档口径不动。⑮ 器型总谱档、⑯ 引擎轨档可查。'))
    for old, new in P:
        if old not in t:
            raise ValueError("v3.7 模板派生失败，未命中片段：\n" + old[:200])
        t = t.replace(old, new, 1)
    return t


def build_main(out: str, title: str) -> dict:
    p36 = os.path.join(ROOT, "out/v36/全部跑_拓扑线框可旋转3D.html")
    with open(p36, encoding="utf-8") as f:
        h36 = f.read()
    m = re.search(r"const DATA=(\{.*?\});\n", h36, re.S)
    if not m:
        raise ValueError("v3.6 页面 DATA 提取失败")
    data = json.loads(m.group(1))
    models, digest = v37.facets_models(), v37.tiers_digest(v37.facets_models())
    ph = v37.phases()
    data["phases"] = ph
    data["engine"] = {
        "models": models, "digest": digest,
        "phases": ["%d. %s —— %s" % (i + 1, x["name"], x["note"])
                   for i, x in enumerate(ph[1:])],
        "lines": [
            "四档：4 / 6 / 8 / 12 棱，共用 35 点梅瓶实测剖面，四份几何 sha256 互不相同",
            "cos(π/n)：0.7071 / 0.8660 / 0.9239 / 0.9659 —— 如实记录，不伪造三视统一",
            "独立大页另存 examples/v37/V13四档棱线独立页.html，两仓并排、不覆盖不合并",
            "D15 一型六相 / D18 V13 四档 有真实产物才升格；D12 冷存与卷 21–30 口径不动",
            "B35 决策文件版号硬编码 2.2、B36 指导编号冲突导致 v3.6 指导静默丢失，已修",
        ],
        "declaration": "纯几何与视觉近似；推断结构显式标注；不宣称审美提升",
    }
    lib = zpage.text_embed(THREE_PATH)
    allow = set(zpage.SAFE_LEFTOVERS) | set(zpage.PLACEHOLDER.findall(lib))
    tpl = derive_v37_template(ab.TPL)
    html = zpage.fill(tpl, {
        "TITLE": title, "LIB3": lib,
        "DATA": json.dumps(data, ensure_ascii=False, separators=(",", ":")),
    }, allow=allow)
    os.makedirs(os.path.dirname(os.path.abspath(out)) or ".",
                exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    return {"path": out, "bytes": len(html.encode("utf-8")),
            "offline": wire3d.offline_check(html),
            "phases": len(ph), "models": len(data["cases"])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "out/v37"))
    a = ap.parse_args()
    models = v37.facets_models()
    digest = v37.tiers_digest(models)
    v13 = build_v13(models, digest,
                    os.path.join(a.out, "V13四档棱线独立页.html"),
                    "V13 · 四档棱线独立大页 ｜ 可旋转 3D")
    main = build_main(os.path.join(a.out, "继续_拓扑线框可旋转3D.html"),
                      "继续 · V13 四档 / 一型六相 ｜ 可旋转 3D")
    dr = v37.docs_recheck()
    man = {
        "version": "3.7", "user_directive": "继续",
        "method": "A_non_form_gap_closure + tenth_template_derivation + B35_B36_fix",
        "base": "v3.6 77 器型八组 / 单文件零外链",
        "done_this_round": [
            "V13 四档棱线独立大页（4/6/8/12 棱，同一 35 点实测剖面）",
            "一型六相补到 6 相（素坯基准另计，P 键共 7 档）",
            "D15 / D18 有真实产物才升格；D12 与卷 21–30 口径不动",
            "修 B35 决策版号硬编码 2.2、B36 v3.6 指导静默丢失",
            "主 3D 页第十次强校验派生，新增 ⑯ 引擎轨档",
        ],
        "v13": v13, "facets": digest,
        "phases": [x["name"] for x in v37.phases()],
        "docs_recheck": dr,
        "main_page": main,
        "declaration": ("纯几何与视觉近似；推断结构显式标注；"
                        "D15/D18 升格均有真实产物；"
                        "D12 冷存与卷 21–30 仍按文档口径；"
                        "受理队列 11 件仍 0 升格；不宣称审美提升"),
    }
    with open(os.path.join(a.out, "v37.manifest.json"), "w",
              encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    print("v13 %.2f KB offline=%s tiers=%s" %
          (v13["bytes"] / 1024, v13["offline"]["ok"], v13["tiers"]))
    print("main %.2f KB offline=%s phases=%d models=%d" %
          (main["bytes"] / 1024, main["offline"]["ok"],
           main["phases"], main["models"]))
    print("docs upgraded", dr["upgraded"], "kept", dr["kept"])


if __name__ == "__main__":
    main()
