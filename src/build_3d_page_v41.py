#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_3d_page_v41.py — v4.1 方案 A：6 件真实构件环接进可旋转 3D 主页面

「继续推进AB」双轨落地后，A 的 6 组构件环只存在于
geometry_ledger.json 与族谱册赭色叠加层；按 B20 纪律（落地以用户点名的
那个产物为裁判），本轮做**第十三次强校验派生**，把它们真正接进
31 MB 单文件零外链 3D 主页：

- rings 由 v40.ring_vertices 复算（与该件 verts 自身极值同源），
  转成扁平 ring_edges 附加层写进对应 case；**verts 一个不动**
- 3D 场景新增 R 构件环开关（赭色 / 红线模式跟随），
  三视图与线稿档同步叠加；clear3d 完整回收
- 新增 ⑲ 构件环档：6 件 × 正/侧/俯三视，与族谱册同源投影口径
- zpage.fill 占位符强校验 + wire3d.offline_check

产物：out/v41/继续_构件环上主3D页_拓扑线框可旋转.html
      out/v41/v41.manifest.json
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "third_party"))
import v40                             # noqa: E402
import wire3d                          # noqa: E402
import build_3d_page_v39 as b39        # noqa: E402
import build_3d_page_ab as ab          # noqa: E402
from zhiqi_core import page as zpage   # noqa: E402

PAGE39 = os.path.join(ROOT, "out/v39/继续_全谱三视图_拓扑线框可旋转3D.html")
LEDGER = os.path.join(ROOT, "examples/v40/geometry_ledger.json")
THREE_PATH = os.path.join(ROOT, "third_party", "zhiqi_vendor", "three.min.js")
OUT = os.path.join(ROOT, "out/v41")
MAIN_NAME = "继续_构件环上主3D页_拓扑线框可旋转.html"


def _sha(b) -> str:
    return hashlib.sha256(
        b if isinstance(b, bytes) else
        json.dumps(b, separators=(",", ":")).encode()).hexdigest()


def load_data() -> dict:
    h = open(PAGE39, encoding="utf-8").read()
    m = re.search(r"const DATA=(\{.*?\});\n", h, re.S)
    if not m:
        raise ValueError("v3.9 页面 DATA 提取失败")
    return json.loads(m.group(1))


def attach(data: dict) -> dict:
    """把 6 组环写成 case 的 ring_edges 附加层；返回元信息与指纹。"""
    models = v40.v39.load_models()          # v3.8 页面 cases（与 v3.9 同源）
    models_by = {c["key"]: c for c in models}
    cases = {c["key"]: c for c in data["cases"]}
    L = json.load(open(LEDGER, encoding="utf-8"))
    geo = {x["key"]: x["geometry"] for x in L["items"]
           if x["disposition"] == "geometric"}
    if len(geo) != 6:
        raise SystemExit("几何台账不是 6 件，口径分叉")

    import numpy as np
    # B58：单变量指纹必须覆盖**全 77 件**（v4.0 台账是 77 件），
    # 只算 6 件再与 77 件台账比必然假失败；fp 在循环前一次算全。
    fp = {c["key"]: _sha(np.ascontiguousarray(
        v40.v39._V(c), dtype="<f8").tobytes())
        for c in data["cases"]}
    meta = {}
    for key, g in sorted(geo.items()):
        V = np.ascontiguousarray(v40.v39._V(models_by[key]), dtype="<f8")
        rings = v40.ring_vertices(V, g["triview"] and
                                  [x for x in L["items"]
                                   if x["key"] == key][0]["action"])
        # 与台账 sha256 逐字节复核，防止「重算的和台账不是同一份」
        assert _sha(rings) == g["sha256"], ("构件环复算不一致", key)
        edges = []
        for ring in rings:
            for a, b in zip(ring[:-1], ring[1:]):
                edges += list(a) + list(b)
        c = cases[key]
        c["ring_edges"] = edges
        c["ring_kind"] = g["part"]
        c["ring_label"] = g["label"]
        meta[key] = {"part": g["part"], "label": g["label"],
                     "rings": g["rings"], "vertices": g["vertices"],
                     "edges": len(edges) // 6,
                     "sha256": g["sha256"],
                     "triview": g["triview"],
                     "shell_verts_sha256": g["shell_verts_sha256"]}
    # 单变量：77 件外壳 verts 与 v4.0 台账指纹逐点一致
    assert fp == L["shell_fingerprints"], "外壳 verts 被改写，违反单变量"
    data["geom_rings"] = {"count": len(meta), "items": meta,
                          "declaration": ("构件环为附加层、外壳 verts 逐点不变；"
                                          "推断结构，显式标注，不混入 1:1 复刻")}
    return {"meta": meta, "fp": fp, "data": data}


def derive_v41_template(base_tpl: str) -> str:
    """第十三次强校验派生：基于第十二次（v3.9）模板，逐片段命中替换。"""
    t = b39.derive_v39_template(base_tpl)
    P = []

    # --- 状态与颜色 ---
    P.append((
        ' saucer:true,drag:false,lx:0,ly:0,inner:true,tubes:true,tex:true,single:true,',
        ' saucer:true,drag:false,lx:0,ly:0,inner:true,tubes:true,rings:true,'
        'tex:true,single:true,'))
    P.append((
        'const COL={grid:0x8b93a1,bone:0x2b3038,red:0xd12f2a,inner:0x6f9ec9,tube:0xb07a3a};',
        'const COL={grid:0x8b93a1,bone:0x2b3038,red:0xd12f2a,'
        'inner:0x6f9ec9,tube:0xb07a3a,ring:0xc0392b};'))

    # --- 3D 场景附加层 ---
    P.append((
        ' [gridObj,boneObj,innerObj,tubeObj,meshObj,glazeObj,bandsObj].forEach(function(o){',
        ' [gridObj,boneObj,innerObj,tubeObj,ringObj,meshObj,glazeObj,bandsObj]'
        '.forEach(function(o){'))
    P.append((
        ' gridObj=boneObj=innerObj=tubeObj=meshObj=glazeObj=bandsObj=null;',
        ' gridObj=boneObj=innerObj=tubeObj=ringObj=meshObj=glazeObj=bandsObj=null;'))
    P.append((
        ' if(S.tubes&&cur.tube_edges){\n'
        '  tubeObj=lineObj([],S.red?COL.red:COL.tube,.85,cur.tube_edges);scene.add(tubeObj);\n'
        ' }',
        ' if(S.tubes&&cur.tube_edges){\n'
        '  tubeObj=lineObj([],S.red?COL.red:COL.tube,.85,cur.tube_edges);scene.add(tubeObj);\n'
        ' }\n'
        ' if(S.rings&&cur.ring_edges){\n'
        '  ringObj=lineObj([],S.red?COL.red:COL.ring,.95,cur.ring_edges);'
        'scene.add(ringObj);\n'
        ' }'))
    # 声明 ringObj（原声明行）
    P.append((
        'let renderer,scene,camera,gridObj,boneObj,innerObj,tubeObj,meshObj,glazeObj,bandsObj;',
        'let renderer,scene,camera,gridObj,boneObj,innerObj,tubeObj,ringObj,meshObj,glazeObj,bandsObj;'))

    # --- 三视图 / 线稿档同步叠加 ---
    P.append((
        '   if(S.tubes&&cur.tube_edges)edgesToPairs(cur.tube_edges).forEach(function(e){\n'
        '     seg(e,"#b07a3a",.7,.55)});',
        '   if(S.tubes&&cur.tube_edges)edgesToPairs(cur.tube_edges).forEach(function(e){\n'
        '     seg(e,"#b07a3a",.7,.55)});\n'
        '   if(S.rings&&cur.ring_edges)edgesToPairs(cur.ring_edges).forEach(function(e){\n'
        '     seg(e,S.red?"#d12f2a":"#c0392b",1.15,.95)});'))

    # --- 开关按钮与绑定 ---
    P.append((
        ' <button id="tubes" class="inf">G 管状构件（推断）</button>',
        ' <button id="tubes" class="inf">G 管状构件（推断）</button>\n'
        ' <button id="rings" class="on inf">R 构件环（推断）</button>'))
    P.append((
        ' tog("inner","inner");tog("tubes","tubes");tog("tex","tex");tog("single","single");',
        ' tog("inner","inner");tog("tubes","tubes");tog("rings","rings");'
        'tog("tex","tex");tog("single","single");'))
    P.append((
        'else if(k==="i")$("#i',
        'else if(k==="r")$("#rings").click();\n'
        '  else if(k==="i")$("#i'))

    # --- ⑲ 构件环档 ---
    fns = r'''function drawRingCatalog(w,h){
 const D=DATA.geom_rings,pad=12;ctx.clearRect(0,0,w,h);
 ctx.fillStyle="#ffffff";ctx.fillRect(0,0,w,h);
 ctx.fillStyle="#c0392b";ctx.font="16px sans-serif";
 ctx.fillText("⑲ 真实构件环 · "+D.count+" 件（附加层，外壳 verts 一个不动）",pad,28);
 ctx.fillStyle="#244a70";ctx.font="12px sans-serif";
 ctx.fillText("盘口外翻 / 折沿 / 连座台面 / 中心承圈；与族谱册赭色叠加层同源",pad,48);
 const cols=3,cw=(w-pad*2-12)/cols,rh=162,y0=64;
 Object.keys(D.items).forEach(function(key,i){
  var g=D.items[key],c=i%cols,r=Math.floor(i/cols);
  var x0=pad+c*(cw+6),y=y0+r*rh;
  ctx.fillStyle="#ffffff";ctx.fillRect(x0,y,cw,rh-6);
  ctx.strokeStyle="#e8eae5";ctx.strokeRect(x0,y,cw,rh-6);
  ctx.fillStyle="#22262c";ctx.font="12px sans-serif";
  ctx.fillText(key+" · "+g.label.slice(0,9),x0+6,y+16);
  var vw=(cw-16)/3,oy=y+70;
  // 与 v40_atlas 同口径：叠加点与外壳点共用同一归一变换（B56）
  function fit(P,A,W2,H2){var xs=P.map(function(p){return p[0]}),
   ys=P.map(function(p){return p[1]}),x0=Math.min.apply(null,xs),
   x1=Math.max.apply(null,xs),y0=Math.min.apply(null,ys),
   y1=Math.max.apply(null,ys),s=Math.min((W2-12)/Math.max(x1-x0,1),
   (H2-12)/Math.max(y1-y0,1)),ox=(W2-(x1-x0)*s)/2-x0*s,
   oy2=(H2-(y1-y0)*s)/2-y0*s;
   A.forEach(function(a){xs.push(a[0]);ys.push(a[1])});
   return function(p){return [p[0]*s+ox,p[1]*s+oy2]}}
  var T=g.triview;
  ["front","side"].forEach(function(n,k){
   var o=x0+8+k*vw+vw/2;
   var A=[];T[n].forEach(function(s){A.push([s[0],s[1]],[s[2],s[3]])});
   var base=[];for(var q=0;q<24;q++)base.push([Math.cos(q)*80,Math.sin(q)*80]);
   var F=fit(base.concat(A),[],vw,100);
   ctx.strokeStyle="#dfe4de";ctx.lineWidth=.8;ctx.beginPath();
   ctx.moveTo(o-38,oy);ctx.lineTo(o+38,oy);ctx.stroke();
   ctx.strokeStyle="#c0392b";ctx.lineWidth=1.5;
   T[n].forEach(function(s){var a=F([s[0],s[1]]),b=F([s[2],s[3]]);
    ctx.beginPath();ctx.moveTo(o+a[0]-vw/2,oy+a[1]-50);
    ctx.lineTo(o+b[0]-vw/2,oy+b[1]-50);ctx.stroke()});
   ctx.fillStyle="#3b6ea8";ctx.font="10px sans-serif";
   ctx.fillText(n==="front"?"正视":"侧视",x0+8+k*vw+3,y+34);
  });
  var ox=x0+8+2*vw+vw/2;
  ctx.strokeStyle="#c0392b";ctx.lineWidth=1.3;
  T.top.forEach(function(R){ctx.beginPath();
   R.forEach(function(p,j){var q=[p[0]*.0009*vw,p[1]*.0009*vw];
    if(j===0)ctx.moveTo(ox+q[0],oy+q[1]);
    else ctx.lineTo(ox+q[0],oy+q[1])});
   ctx.closePath();ctx.stroke()});
  ctx.fillStyle="#3b6ea8";ctx.font="10px sans-serif";
  ctx.fillText("俯视",x0+8+2*vw+3,y+34);
  ctx.fillStyle="#42536b";ctx.font="11px sans-serif";
  ctx.fillText(g.rings+" 环 · "+g.vertices+" 顶点 · "+g.edges+" 边",
   x0+6,y+rh-24);
  ctx.fillStyle="#8a6d3b";ctx.font="10px sans-serif";
  ctx.fillText("推断结构，不混入 1:1 复刻",x0+6,y+rh-10);
 });
 var yy=y0+Math.ceil(D.count/cols)*rh+8;
 ctx.fillStyle="#c0392b";ctx.font="12px sans-serif";
 ctx.fillText("R 键 / 按钮切换：3D 场景、三视图、线稿同时生效",pad,yy);
 ctx.fillStyle="#6b7280";ctx.font="11px sans-serif";
 ctx.fillText(D.declaration.slice(0,96),pad,h-10);
}
'''
    P.append(('function draw(){', fns + 'function draw(){'))
    P.append((
        '   else if(S.mode==="catalog")drawCatalog(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();',
        '   else if(S.mode==="catalog")drawCatalog(stage.clientWidth,stage.clientHeight);\n'
        '   else if(S.mode==="rings")drawRingCatalog(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();'))
    P.append((
        '<button data-mode="catalog">⑱ 全谱三视图</button><span class="sep"></span>',
        '<button data-mode="catalog">⑱ 全谱三视图</button>'
        '<button data-mode="rings">⑲ 构件环</button><span class="sep"></span>'))
    P.append((
        'else if(k==="q"||k==="Q")setMode("catalog");',
        'else if(k==="q"||k==="Q")setMode("catalog");'
        'else if(k==="u"||k==="U")setMode("rings");'))

    # --- 文案（版号 / 闸门 / 快捷键 / info） ---
    P.append((
        '<p>v3.9 · 继续：全谱三视图与尺寸体系 / 77 件正侧俯同源 ｜',
        '<p>v4.1 · A：6 件真实构件环上主 3D 页 / 第十三次强校验派生 ｜'))
    P.append((
        '⑮ 器型总谱档、⑯ 引擎轨档、⑰ 构件档、⑱ 全谱三视图档可查。',
        '⑮ 器型总谱档、⑯ 引擎轨档、⑰ 构件档、⑱ 全谱三视图档、'
        '⑲ 构件环档可查。<b>v4.1 第十三次强校验派生</b>：6 件构件环'
        '（盘口外翻 2 / 折沿 2 / 连座台面 1 / 中心承圈 1）以 R 附加层进入'
        '3D 场景与三视 / 线稿，<b>外壳 verts 逐点不变</b>，推断结构显式标注。'))
    P.append((
        'Z / Q 切档（含三十卷谱 / 工序轨 / 母本与七角度 / 器型总谱 / 引擎轨四档 / 构件实体化 / 全谱三视图）',
        'Z / Q / U 切档（含三十卷谱 / 工序轨 / 母本与七角度 / 器型总谱 / 引擎轨四档 / 构件实体化 / 全谱三视图 / 构件环）'))
    P.append((
        '  "<b>v3.9 继续</b>：全谱三视图与尺寸体系',
        '  "<b>v4.1 A</b>：6 件真实构件环上主 3D 页 · R 键开关 · "\n+\n'
        '  "⑲ 构件环档 · 外壳 verts 逐点不变 · 第十三次强校验派生。<br>"+\n'
        '  "<b>v3.9 继续</b>：全谱三视图与尺寸体系'))

    for old, new in P:
        if old not in t:
            raise ValueError("v4.1 模板派生失败，未命中片段：\n" + old[:220])
        t = t.replace(old, new, 1)
    return t


def build() -> dict:
    data = load_data()
    a = attach(data)
    lib = zpage.text_embed(THREE_PATH)
    allow = set(zpage.SAFE_LEFTOVERS) | set(zpage.PLACEHOLDER.findall(lib))
    tpl = derive_v41_template(ab.TPL)
    html = zpage.fill(tpl, {
        "TITLE": "A · 构件环上主 3D 页 ｜ 可旋转拓扑线框",
        "LIB3": lib,
        "DATA": json.dumps(a["data"], ensure_ascii=False,
                           separators=(",", ":")),
    }, allow=allow)
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, MAIN_NAME)
    with open(p, "w", encoding="utf-8") as f:
        f.write(html)
    off = wire3d.offline_check(html)
    d2 = re.search(r"const DATA=(\{.*?\});\n", html, re.S)
    if not d2:
        raise ValueError("v4.1 页面 DATA 不可读")
    chk = json.loads(d2.group(1))
    # 页面内复核：77 件 verts 与 v3.9 逐字节一致
    old = load_data()
    same = all(x["verts"] == y["verts"]
               for x, y in zip(old["cases"], chk["cases"]))
    if not same:
        raise SystemExit("v4.1 页面外壳 verts 与 v3.9 不一致")
    ringed = [c["key"] for c in chk["cases"] if c.get("ring_edges")]
    man = {
        "version": "4.1", "track": "A",
        "method": "thirteenth_template_derivation + geometric_ring_overlay",
        "base": "v3.9 主 3D 页（31.95 MB 单文件零外链）",
        "done_this_round": [
            "6 件构件环由 v40.ring_vertices 复算、sha256 与台账逐项复核",
            "ring_edges 作为 case 附加层写进 DATA；外壳 verts 逐点不变",
            "3D 场景 R 开关 + 三视/线稿同步叠加 + clear3d 完整回收",
            "⑲ 构件环档（6 件 × 正/侧/俯）与 ⑩ 快捷键 U",
            "第十三次强校验派生：缺片段即抛错，zpage.fill 占位符强校验",
        ],
        "main_page": {"path": os.path.relpath(p, ROOT),
                      "bytes": len(html.encode()),
                      "offline": off, "models": len(chk["cases"])},
        "geometry": {"count": len(ringed), "keys": ringed,
                     "items": a["meta"],
                     "shell_fp_count": len(a["fp"]),
                     "shell_single_variable": same},
        "declaration": ("构件环为推断结构的附加层，显式标注、不混入 1:1 复刻；"
                        "77 件外壳 verts 与 v3.9 逐点一致；不宣称审美提升"),
    }
    with open(os.path.join(OUT, "v41.manifest.json"), "w",
              encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    return man


if __name__ == "__main__":
    m = build()
    print("main %.2f MB | offline %s | models %d" %
          (m["main_page"]["bytes"] / 1048576,
           m["main_page"]["offline"]["ok"], m["main_page"]["models"]))
    print("ringed", m["geometry"]["keys"])
    print("shell single variable", m["geometry"]["shell_single_variable"])
    for k, g in m["geometry"]["items"].items():
        print(" ", k, g["part"], g["rings"], "环", g["edges"], "边")
