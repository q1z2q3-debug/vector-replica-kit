#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_3d_page_v39.py — v3.9 两份主产物页

① 全谱三视图与尺寸图册（独立单文件页）
   77 器型 × 正/侧/俯三视 + 展开比/画幅/棱数/族/出处/caveat/构件数全表；
   可翻页、可搜索、可按族筛选、可切全表；纯 2D canvas，零外链。
② 主 3D 页第十二次强校验派生：新增 ⑱ 全谱三视图档。

三视全部由同一份 verts 极值投影；俯视只取最大径/口沿代表环并如实标注。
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
import v39                            # noqa: E402
import wire3d                         # noqa: E402
import build_3d_page_v38 as b38       # noqa: E402
import build_3d_page_ab as ab         # noqa: E402
from zhiqi_core import page as zpage   # noqa: E402

THREE_PATH = os.path.join(ROOT, "third_party", "zhiqi_vendor", "three.min.js")
TABLE_JSON = os.path.join(ROOT, "examples/v39/全谱三视图与尺寸全表.json")

ATLAS_TPL = r'''<!doctype html><html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title><style>
:root{--bg:#f5f6f3;--ink:#22262c;--sub:#6b7280;--line:#e3e6e0;--red:#c0392b;--blue:#3b6ea8}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
 font-family:-apple-system,BlinkMacSystemFont,"WenQuanYi Micro Hei",sans-serif}
header{padding:14px 18px;background:#fff;border-bottom:1px solid var(--line)}
h1{font-size:18px;margin:0 0 6px}.sub{font-size:12px;color:var(--sub)}
.wrap{padding:12px;max-width:1240px;margin:0 auto}
.gate{background:#fff;border:1px solid var(--line);border-radius:8px;
 padding:10px 12px;font-size:12px;line-height:1.7;margin-bottom:10px}
.bar{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-bottom:10px}
button,select,input{font:inherit;font-size:12px;padding:7px 10px;
 border:1px solid var(--line);border-radius:6px;background:#fff;color:var(--ink)}
button{cursor:pointer}button.on{background:var(--blue);color:#fff;border-color:var(--blue)}
input{flex:1;min-width:160px}#pinfo{font-size:12px;color:var(--sub);margin-left:auto}
#grid{display:grid;grid-template-columns:repeat(2,1fr);gap:10px}
.card{background:#fff;border:1px solid var(--line);border-radius:8px;padding:9px}
.card h3{font-size:13px;margin:0 0 2px}.card .k{font-size:10px;color:var(--sub)}
canvas{display:block;width:100%;height:150px;background:#fff}
.dims{font-size:11px;color:#42536b;line-height:1.6;margin-top:4px}
.dims b{color:var(--red)}.cav{font-size:10px;color:#8a6d3b;line-height:1.5}
#table{display:none;overflow:auto;background:#fff;border:1px solid var(--line);
 border-radius:8px;max-height:70vh}
table{border-collapse:collapse;width:100%;font-size:11px}
th,td{padding:5px 7px;border-bottom:1px solid var(--line);text-align:left;
 white-space:nowrap}th{background:#fafbf9;position:sticky;top:0}
.hint{font-size:11px;color:var(--sub);margin-top:8px;line-height:1.7}
footer{font-size:11px;color:var(--sub);padding:10px 18px 22px}
</style></head><body>
<header><h1>__TITLE__</h1>
<div class="sub">77 器型 × 正 / 侧 / 俯三视 ｜ 同一 verts 极值投影 ｜ 展开比 / 画幅 / 棱数 / 族 / 出处 / caveat 全表 ｜ 单文件零外链断网可开</div></header>
<div class="wrap">
<div class="gate" id="gate">__GATE__</div>
<div class="bar">
 <button id="prev">← 上一页</button><button id="next">下一页 →</button>
 <button id="mode">切到全表</button>
 <input id="q" placeholder="搜器型 / key / 出处">
 <select id="fam"></select><span id="pinfo"></span>
</div>
<div id="grid"></div>
<div id="table"></div>
<div class="hint">← → 翻页 · / 聚焦搜索 · 三视为同一 3D 顶点集的极值投影；
俯视重叠环按最大径环 / 口沿环各取一条代表环，如实标注不伪造全环。</div>
</div>
<footer id="foot"></footer>
<script>
"use strict";
const DATA=__TABLE__;
const $=function(s){return document.querySelector(s)};
let page=0,mode="grid",PER=6;
function fams(){const o={};DATA.rows.forEach(x=>o[x.family]=(o[x.family]||0)+1);
 return Object.keys(o).sort()}
function initSel(){const s=$("#fam");s.innerHTML='<option value="">全部族（'+fams().length+'）</option>';
 fams().forEach(f=>{const o=document.createElement("option");o.value=f;
  o.textContent=f+" ("+DATA.groups_all[f]+")";s.appendChild(o)});
 s.onchange=function(){page=0;render()}}
function filtered(){const q=$("#q").value.trim().toLowerCase(),f=$("#fam").value;
 return DATA.rows.filter(x=>(!f||x.family===f)&&
  (!q||(x.title+" "+x.key+" "+x.era+" "+x.family).toLowerCase().indexOf(q)>=0))}
function drawOne(cv,x){
 const c=cv.getContext("2d"),w=cv.width=cv.clientWidth*1,
       h=cv.height=150;c.clearRect(0,0,w,h);
 const cw=w/3,sc=Math.min(cw/1100,116/1100),oy=76;
 // B46：投影点须相对每个视区中心，否则负 x 半轮廓被裁到画布外。
 const P=function(a,b){return [a*sc,oy-b*sc]};
 c.strokeStyle="#e8eae5";c.lineWidth=1;
 for(var k=0;k<3;k++)c.strokeRect(k*cw+1,1,cw-2,148);
 c.fillStyle="#c0392b";c.font="10px sans-serif";
 ["正视","侧视","俯视"].forEach(function(t,k){c.fillText(t,k*cw+5,13)});
 ["front","side"].forEach(function(n,k){
  const T=x.triview[n],o=k*cw;
  c.strokeStyle="#2b3038";c.lineWidth=1.5;
  ["left","right"].forEach(function(side){
   c.beginPath();T[side].forEach(function(p,i){const q=P(p[0],p[1]);
    if(i===0)c.moveTo(o+cw/2+q[0],q[1]);else c.lineTo(o+cw/2+q[0],q[1])});
   c.stroke()});
  c.strokeStyle="#3b6ea8";c.lineWidth=.8;
  T.rings.forEach(function(r){const a=P(r[0],r[1]),b=P(r[2],r[3]);
   c.beginPath();c.moveTo(o+cw/2+a[0],a[1]);
   c.lineTo(o+cw/2+b[0],b[1]);c.stroke()});
 });
 const o=2*cw;
 c.strokeStyle="#2b3038";c.lineWidth=1.3;
 x.triview.top.rings.forEach(function(R,i){
  c.strokeStyle=i?"#8fa0b4":"#2b3038";
  c.beginPath();R.forEach(function(p,j){const q=P(p[0],p[1]);
   if(j===0)c.moveTo(o+cw/2+q[0],q[1]);
   else c.lineTo(o+cw/2+q[0],q[1])});
  c.closePath();c.stroke()});
 c.strokeStyle="#c94f3d";c.setLineDash([3,3]);c.lineWidth=.7;
 c.beginPath();c.moveTo(o+cw/2,8);c.lineTo(o+cw/2,142);c.stroke();c.setLineDash([]);
}
function render(){
 const F=filtered(),pages=Math.max(1,Math.ceil(F.length/PER));
 page=Math.max(0,Math.min(page,pages-1));
 $("#pinfo").textContent="第 "+(page+1)+" / "+pages+" 页 · 命中 "+F.length+" 件";
 if(mode==="table"){$("#grid").style.display="none";
  $("#table").style.display="block";$("#mode").textContent="切到图册";return}
 $("#grid").style.display="grid";$("#table").style.display="none";
 $("#mode").textContent="切到全表";
 const box=$("#grid");box.innerHTML="";
 F.slice(page*PER,(page+1)*PER).forEach(function(x){
  const d=document.createElement("div");d.className="card";
  d.innerHTML='<h3>'+x.title+'</h3><div class="k">'+x.key+' · '+
   x.group_label+' · '+x.family+'</div><canvas></canvas>'+
   '<div class="dims"><b>'+x.unwrap_ratio.toFixed(4)+'</b> 展开比 · '+
   '<b>'+x.h_px+'</b>px 零畸变画幅 · 棱'+x.facets+' · 接缝 '+
   (x.seam===null?"—":x.seam.toFixed(4))+' · 三视 '+(x.triview_ok?"同源 ✓":"✗")+
   (x.parts?' · 构件 '+x.parts:'')+'<br>'+x.era+'</div>'+
   (x.caveat?'<div class="cav">口径：'+x.caveat.slice(0,58)+'</div>':'');
  box.appendChild(d);drawOne(d.querySelector("canvas"),x)});
}
function buildTable(){
 const cols=[["key","key"],["title","器型"],["group_label","组"],
  ["family","族"],["unwrap_ratio","展开比"],["h_px","画幅"],
  ["facets","棱"],["seam","接缝"],["parts","构件"],
  ["triview_ok","三视同源"],["caveat","口径 / caveat"]];
 let h="<table><thead><tr>"+cols.map(c=>"<th>"+c[1]+"</th>").join("")+
  "</tr></thead><tbody>";
 DATA.rows.forEach(function(x){h+="<tr>"+cols.map(function(c){
  let v=x[c[0]];if(typeof v==="boolean")v=v?"✓":"✗";
  if(v===null||v===undefined)v="—";
  if(typeof v==="number"&&!Number.isInteger(v))v=v.toFixed(4);
  return "<td>"+String(v).slice(0,64)+"</td>"}).join("")+"</tr>"});
 $("#table").innerHTML=h+"</tbody></table>";
}
function init(){
 DATA.groups_all={};DATA.rows.forEach(function(x){
  DATA.groups_all[x.family]=(DATA.groups_all[x.family]||0)+1});
 initSel();buildTable();
 $("#prev").onclick=function(){page--;render()};
 $("#next").onclick=function(){page++;render()};
 $("#mode").onclick=function(){mode=mode==="grid"?"table":"grid";render()};
 $("#q").oninput=function(){page=0;render()};
 document.addEventListener("keydown",function(e){
  if(e.key==="ArrowLeft"){page--;render()}
  else if(e.key==="ArrowRight"){page++;render()}
  else if(e.key==="/"){e.preventDefault();$("#q").focus()}});
 window.addEventListener("resize",function(){
  if(mode==="grid")render()});
 $("#foot").textContent="v3.9 · 全谱三视图与尺寸图册 ｜ "+DATA.count+
  " 件 · 三视同源由同一 verts 投影 · 六期 "+DATA.gate.checks_n+
  " 项闸门全绿 · 零外链断网可开 ｜ "+DATA.declaration.slice(0,80);
 render()}
init();
</script></body></html>
'''


def build_atlas(out: str, title: str, g: dict) -> dict:
    with open(TABLE_JSON, encoding="utf-8") as f:
        table = json.load(f)
    ex = table["legacy_exceptions"]
    gate = ("<b>六期 %d 项闸门全绿</b>：77 件逐件三视同源、展开比 / 画幅 / "
            "棱数 / 族 / 出处 / caveat / 构件数全表可检索；"
            "展开比实测全域 <b>1.0449–5.4632</b>、画幅 <b>375–1960px</b>。"
            "本链新增的经典与补谱 38 件仍在 v3.6 严格界 0.8–3.2 / 600–2400 内；"
            "<b>%d 件历史案例轨宽口器 / 壶超出严格界，是历史真实值，"
            "如实登记例外、不放宽判据也不裁件</b>（%s）。"
            "俯视重叠环按最大径环 / 口沿环各取一条代表环，不伪造全环。"
            % (g["checks_n"], len(ex),
               " / ".join("%s %.4f" % (x["title"][:8], x["ratio"])
                          for x in ex)))
    html = (ATLAS_TPL.replace("__TITLE__", title)
            .replace("__GATE__", gate)
            .replace("__TABLE__", json.dumps(
                table, ensure_ascii=False, separators=(",", ":"))))
    for ph in ("__TITLE__", "__GATE__", "__TABLE__"):
        if ph in html:
            raise ValueError("图册页占位符未替换：" + ph)
    os.makedirs(os.path.dirname(os.path.abspath(out)) or ".",
                exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    return {"path": out, "bytes": len(html.encode("utf-8")),
            "offline": wire3d.offline_check(html),
            "rows": table["count"]}


def derive_v39_template(base_tpl: str) -> str:
    t = b38.derive_v38_template(base_tpl)
    P = []
    P.append((
        '<button data-mode="parts">⑰ 构件实体化</button><span class="sep"></span>',
        '<button data-mode="parts">⑰ 构件实体化</button>'
        '<button data-mode="catalog">⑱ 全谱三视图</button><span class="sep"></span>'))
    fns = r'''function drawCatalog(w,h){
 const D=DATA.catalog,pad=12;ctx.clearRect(0,0,w,h);
 ctx.fillStyle="#ffffff";ctx.fillRect(0,0,w,h);
 ctx.fillStyle="#c0392b";ctx.font="16px sans-serif";
 ctx.fillText("⑱ 全谱三视图与尺寸体系 · 77 器型正 / 侧 / 俯",pad,28);
 ctx.fillStyle="#244a70";ctx.font="12px sans-serif";
 ctx.fillText("同一 verts 极值投影；六期 "+D.gate.checks_n+
  " 项闸门全绿；独立图册已另存，两页并排不合并",pad,48);
 const cols=3,cw=(w-pad*2-12)/cols,rh=158,y0=64;
 D.sample.forEach(function(x,i){
  var c=i%cols,r=Math.floor(i/cols),x0=pad+c*(cw+6),y=y0+r*rh;
  ctx.fillStyle="#ffffff";ctx.fillRect(x0,y,cw,rh-6);
  ctx.strokeStyle="#e8eae5";ctx.strokeRect(x0,y,cw,rh-6);
  ctx.fillStyle="#22262c";ctx.font="12px sans-serif";
  ctx.fillText(x.title.slice(0,11),x0+6,y+16);
  var vw=(cw-16)/3,sc=Math.min(vw/1100,88/1100),oy=y+62;
  var P2=function(a,b){return [a*sc,oy-b*sc]};
  ["front","side"].forEach(function(n,k){
   var T=x.triview[n],o=x0+8+k*vw+vw/2;
   ctx.strokeStyle="#2b3038";ctx.lineWidth=1.3;
   ["left","right"].forEach(function(s){ctx.beginPath();
    T[s].forEach(function(p,j){var q=P2(p[0],p[1]);
     if(j===0)ctx.moveTo(o+q[0],q[1]);else ctx.lineTo(o+q[0],q[1])});
    ctx.stroke()});
   ctx.strokeStyle="#3b6ea8";ctx.lineWidth=.7;
   T.rings.forEach(function(r2){var a=P2(r2[0],r2[1]),b=P2(r2[2],r2[3]);
    ctx.beginPath();ctx.moveTo(o+a[0],a[1]);ctx.lineTo(o+b[0],b[1]);ctx.stroke()});
  });
  var o=x0+8+2*vw+vw/2;
  x.triview.top.rings.forEach(function(R,k){
   ctx.strokeStyle=k?"#8fa0b4":"#2b3038";ctx.beginPath();
   R.forEach(function(p,j){var q=P2(p[0],p[1]);
    if(j===0)ctx.moveTo(o+q[0],q[1]);else ctx.lineTo(o+q[0],q[1])});
   ctx.closePath();ctx.stroke()});
  ctx.fillStyle="#3b6ea8";ctx.font="10px sans-serif";
  ["正视","侧视","俯视"].forEach(function(s,k){
   ctx.fillText(s,x0+8+k*vw+3,y+30)});
  ctx.fillStyle="#42536b";ctx.font="11px sans-serif";
  ctx.fillText("展开比 "+x.unwrap_ratio.toFixed(4)+" · 画幅 "+x.h_px+
   "px · 棱"+x.facets,x0+6,y+rh-24);
  ctx.fillStyle="#6b7280";ctx.font="10px sans-serif";
  ctx.fillText(x.group_label+" · "+x.family+" · 三视同源 "+
   (x.triview_ok?"✓":"✗"),x0+6,y+rh-10);
 });
 var yy=y0+Math.ceil(D.sample.length/cols)*rh+6;
 ctx.fillStyle="#c0392b";ctx.font="12px sans-serif";
 ctx.fillText("全谱范围："+D.lines[0],pad,yy);yy+=18;
 ctx.font="11px sans-serif";ctx.fillStyle="#42536b";
 D.lines.slice(1).forEach(function(s){
  ctx.fillText(String(s).slice(0,100),pad,yy);yy+=16;});
 ctx.fillStyle="#6b7280";
 ctx.fillText(D.declaration.slice(0,96),pad,h-10);
}
'''
    P.append(('function draw(){', fns + 'function draw(){'))
    P.append((
        '   else if(S.mode==="parts")drawParts(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();',
        '   else if(S.mode==="parts")drawParts(stage.clientWidth,stage.clientHeight);\n'
        '   else if(S.mode==="catalog")drawCatalog(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();'))
    P.append((
        'else if(k==="z"||k==="Z")setMode("parts");',
        'else if(k==="z"||k==="Z")setMode("parts");'
        'else if(k==="q"||k==="Q")setMode("catalog");'))
    P.append((
        '<div class="hint">快捷键：1–9 / 0 / D / E / F / W / X / Y / Z 切档（含三十卷谱 / 工序轨 / 母本与七角度 / 器型总谱 / 引擎轨四档 / 构件实体化）',
        '<div class="hint">快捷键：1–9 / 0 / D / E / F / W / X / Y / Z / Q 切档（含三十卷谱 / 工序轨 / 母本与七角度 / 器型总谱 / 引擎轨四档 / 构件实体化 / 全谱三视图）'))

    P.append((
        '⑮ 器型总谱档、⑯ 引擎轨档、⑰ 构件档可查。',
        '⑮ 器型总谱档、⑯ 引擎轨档、⑰ 构件档、⑱ 全谱三视图档可查。'))
    P.append((
        'caveat 只消 8 件「只立回转主体」类，其余 14 件如实保留。</div>',
        'caveat 只消 8 件「只立回转主体」类，其余 14 件如实保留。'
        '<b>全谱三视图与尺寸体系</b>：77 件正/侧/俯同源投影 + 展开比/画幅/'
        '棱数/族/出处/caveat 全表，六期 14 项闸门全绿；'
        '独立图册单文件页已另存、两页并排不合并。</div>'))

    P.append((
        '  "<b>v3.8 继续</b>：附加构件实体化二期 · <b>11 件 / 27 构件 / 948 边</b> · "+\n',
        '  "<b>v3.9 继续</b>：全谱三视图与尺寸体系 · <b>77 件正/侧/俯同源</b> · "+\n'
        '  "六期 14 项闸门全绿 · ⑱ 全谱三视图档 + 独立图册页。<br>"+\n'
        '  "<b>v3.8 继续</b>：附加构件实体化二期 · <b>11 件 / 27 构件 / 948 边</b> · "+\n'))
    P.append((
        '<p>v3.8 · 继续：附加构件实体化二期 / 11 件 / 27 构件 ｜ '
        '77 器型八组 · 22 条口径零待做 · 单文件零外链断网可开</p>',
        '<p>v3.9 · 继续：全谱三视图与尺寸体系 / 77 件正侧俯同源 ｜ '
        '77 器型八组 · 22 条口径零待做 · 单文件零外链断网可开</p>'))

    for old, new in P:
        if old not in t:
            raise ValueError("v3.9 模板派生失败，未命中片段：\n" + old[:200])
        t = t.replace(old, new, 1)
    return t


def build_main(out: str, title: str) -> dict:
    p38 = os.path.join(ROOT,
        "out/v38/继续_构件实体化_拓扑线框可旋转3D.html")
    with open(p38, encoding="utf-8") as f:
        h = f.read()
    m = re.search(r"const DATA=(\{.*?\});\n", h, re.S)
    if not m:
        raise ValueError("v3.8 页面 DATA 提取失败")
    data = json.loads(m.group(1))
    with open(TABLE_JSON, encoding="utf-8") as f:
        table = json.load(f)
    g = v39.gate(table["rows"], data["cases"])
    if not g["passed"]:
        raise SystemExit("v3.9 六期闸门未过：" +
                         str([k for k, v in g["checks"].items() if not v]))
    # ⑱ 档抽 6 件代表（跨 4 组含棱器/宽口），并带全表摘要
    sample_keys = ["gang_long", "meiping_c", "zhuiba",
                   "shierleng", "gaozu", "kongxiang"]
    by = {x["key"]: x for x in table["rows"]}
    data["catalog"] = {
        "sample": [by[k] for k in sample_keys],
        "count": table["count"],
        "gate": table["gate"],
        "groups": table["groups"],
        "lines": [
            "展开比 1.0449–5.4632 · 画幅 375–1960px（全域实测，不截断）",
            "38 件经典/补谱仍在 v3.6 严格界 0.8–3.2 / 600–2400 内；3 件历史案例轨宽口器超出，如实登记例外",
            "三视由同一 verts 极值投影；俯视取最大径环 / 口沿环代表环，不伪造全环",
            "caveat 唯一口径是 v3.8 消项台账，不重读源表旧文案（B45）",
            "独立图册可翻页 / 搜索 / 按族筛选 / 切全表；77 行全表落 examples/v39/",
        ],
        "declaration": table["declaration"],
    }
    lib = zpage.text_embed(THREE_PATH)
    allow = set(zpage.SAFE_LEFTOVERS) | set(zpage.PLACEHOLDER.findall(lib))
    tpl = derive_v39_template(ab.TPL)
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
            "models": len(data["cases"]),
            "catalog_samples": len(data["catalog"]["sample"])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "out/v39"))
    a = ap.parse_args()
    rows, models = v39.full_table()
    g = v39.gate(rows, models)
    t = v39.write_table(rows, g)
    atlas = build_atlas(os.path.join(a.out, "全谱三视图与尺寸图册.html"),
                        "全谱三视图与尺寸图册 ｜ 77 器型", g)
    main = build_main(os.path.join(
        a.out, "继续_全谱三视图_拓扑线框可旋转3D.html"),
        "继续 · 全谱三视图与尺寸体系 ｜ 可旋转 3D")
    man = {
        "version": "3.9", "user_directive": "继续",
        "method": "A_full_spectrum_triview_and_dimensions + twelfth_template_derivation",
        "base": "v3.8 77 器型八组 / 单文件零外链",
        "done_this_round": [
            "77 件正/侧/俯三视由同一 verts 极值投影",
            "展开比/画幅/棱数/族/出处/caveat/构件数全表落盘可检索",
            "独立图册单文件页：翻页/搜索/族筛选/全表切换",
            "六期 14 项闸门全绿；历史例外如实登记不放宽判据",
            "修 B45 口径分叉：caveat 以 v3.8 台账为唯一口径",
        ],
        "table": t,
        "triview": {"count": len(rows), "homologous": all(
            x["triview_ok"] for x in rows),
            "note": g["declaration"]},
        "gate": {k: g[k] for k in ("checks", "passed", "phase",
                                  "checks_n", "ratio_range",
                                  "h_px_range", "families",
                                  "group_counts", "legacy_exceptions",
                                  "declaration")},
        "atlas": atlas, "main_page": main,
        "declaration": ("三视同源由同一 verts 投影；俯视只取代表环并如实标注；"
                        "3 件历史案例轨宽口器超严格界如实登记例外、不裁件；"
                        "caveat 唯一口径是 v3.8 台账；"
                        "77 器型八组与外壳 verts 不变、受理队列 11 件仍 0 升格；"
                        "不宣称审美提升"),
    }
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "v39.manifest.json"), "w",
              encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    print("table %.1f KB rows %d" % (t["bytes"] / 1024, t["count"]))
    print("atlas %.1f KB offline=%s rows=%d" %
          (atlas["bytes"] / 1024, atlas["offline"]["ok"], atlas["rows"]))
    print("main %.2f KB offline=%s models=%d samples=%d" %
          (main["bytes"] / 1024, main["offline"]["ok"],
           main["models"], main["catalog_samples"]))
    print("gate", g["passed"], g["checks_n"], "checks | range",
          g["ratio_range"], g["h_px_range"],
          "| exceptions", len(g["legacy_exceptions"]))


if __name__ == "__main__":
    main()
