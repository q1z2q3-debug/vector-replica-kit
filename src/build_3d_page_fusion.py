#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_3d_page_fusion.py — v2.9：AI 生图创新沉回「拓扑线框可旋转 3D」主产物

沿用同一个单一顶点集、同一个可旋转内核与单文件零外链纪律。
模板不重写：v2.6 基础 TPL → v2.7 强校验派生 → 本轮二次强校验派生，
每一处 old 必须命中，否则抛错（第 23 轮定下的纪律）。

新增四层（全部只增层，不改任何外壳顶点）：
  S 第 4 母本「gen4 · 设计基因终代」上器
  ⑥ 象层对照档：AI 成器渲染（象） vs 同一 3D 正视线框（形）
  P 材质相实时切：釉色壳覆盖在 3D 模型上，线框始终叠层证形没漂
  B 基因分带：gen4 六层带界 → 5 条 3D 环线（AI 意见落到几何标注层）
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "third_party"))
import wire3d                  # noqa: E402
import wire3d_ab               # noqa: E402
import ai_art                  # noqa: E402
import fusion_3d               # noqa: E402
import build_3d_page_ab as ab  # noqa: E402
import build_3d_page_ai as ai  # noqa: E402
from zhiqi_core import page as zpage  # noqa: E402

THREE_PATH = os.path.join(ROOT, "third_party", "zhiqi_vendor", "three.min.js")


def derive_fusion_template(base_tpl: str) -> str:
    t = ai.derive_template(base_tpl)      # 先跑 v2.7 的强校验派生
    P = []

    # ---- 1. 控件：⑥ 象层档、P 材质、B 基因分带 ----
    P.append((
        '<button data-mode="gallery">⑤ 材质相</button><span class="sep"></span>'
        '<button id="scroll">S 母本：AI 青花六层</button>',
        '<button data-mode="gallery">⑤ 材质相</button>'
        '<button data-mode="image">⑥ 象层对照</button><span class="sep"></span>'
        '<button id="phase">P 材质：素坯</button>'
        '<button id="bands" class="on">B 基因分带</button>'
        '<span class="sep"></span>'
        '<button id="scroll">S 母本：AI 青花六层</button>'))

    # ---- 2. 状态 ----
    P.append((' scroll:"AI 青花六层"};',
              ' scroll:"AI 青花六层",phase:0,bands:true};'))

    # ---- 3. 变量与清理 ----
    P.append(('let renderer,scene,camera,gridObj,boneObj,innerObj,tubeObj,meshObj;',
              'let renderer,scene,camera,gridObj,boneObj,innerObj,tubeObj,meshObj,'
              'glazeObj,bandsObj;'))
    P.append((
        ' [gridObj,boneObj,innerObj,tubeObj,meshObj].forEach(function(o){\n'
        '   if(o){scene.remove(o);o.geometry.dispose();\n'
        '     if(o.material.map)o.material.map.dispose();o.material.dispose()}});\n'
        ' gridObj=boneObj=innerObj=tubeObj=meshObj=null;',
        ' [gridObj,boneObj,innerObj,tubeObj,meshObj,glazeObj,bandsObj].forEach(function(o){\n'
        '   if(o){scene.remove(o);o.geometry.dispose();\n'
        '     if(o.material.map)o.material.map.dispose();o.material.dispose()}});\n'
        ' gridObj=boneObj=innerObj=tubeObj=meshObj=glazeObj=bandsObj=null;'))

    # ---- 4. 新几何层：釉色壳 + 基因分带环 ----
    new_fns = r'''function makeGlaze(){
 const R=cur.sample_rows,Sg=cur.seg,pos=[];
 function P(j,i){return V(cur,j,i)}
 for(let j=0;j<R-1;j++)for(let i=0;i<Sg;i++){
   const a=P(j,i),b=P(j,i+1),c=P(j+1,i),d=P(j+1,i+1);
   [a,d,b,a,c,d].forEach(function(q){pos.push(q[0],q[1],q[2])});
 }
 const g=new THREE.BufferGeometry();
 g.setAttribute("position",new THREE.Float32BufferAttribute(pos,3));
 const ph=DATA.phases[S.phase];
 const m=new THREE.MeshBasicMaterial({color:new THREE.Color(ph.color),
   transparent:true,opacity:ph.opacity,side:THREE.DoubleSide,depthWrite:false});
 return new THREE.Mesh(g,m);
}
function makeBandRings(){
 const R=cur.sample_rows,Sg=cur.seg;
 const ys=[];for(let j=0;j<R;j++)ys.push(V(cur,j,0)[1]);
 const ymin=Math.min.apply(null,ys),ymax=Math.max.apply(null,ys);
 const edges=DATA.bands.edges,pts=[],tol=(ymax-ymin)/(R*1.5);
 for(let e=1;e<edges.length-1;e++){
   const y=ymin+(ymax-ymin)*(1-edges[e]);
   let rad=0;
   for(let j=0;j<R;j++)for(let i=0;i<Sg;i++){
     const q=V(cur,j,i);
     if(Math.abs(q[1]-y)<tol)rad=Math.max(rad,Math.hypot(q[0],q[2]));
   }
   for(let i=0;i<Sg;i++){
     const a=2*Math.PI*i/Sg,b=2*Math.PI*(i+1)/Sg;
     pts.push(rad*Math.cos(a),y,rad*Math.sin(a),
              rad*Math.cos(b),y,rad*Math.sin(b));
   }
 }
 const g=new THREE.BufferGeometry();
 g.setAttribute("position",new THREE.Float32BufferAttribute(pts,3));
 return new THREE.LineSegments(g,new THREE.LineBasicMaterial({
   color:0x2f7fbf,transparent:true,opacity:.8,depthTest:false}));
}
'''
    P.append(('function refresh3d(){', new_fns + 'function refresh3d(){'))
    P.append((
        ' if(S.inner&&cur.lip_edges)scene.add(lineObj([],COL.inner,.85,cur.lip_edges));\n'
        ' cam();',
        ' if(S.inner&&cur.lip_edges)scene.add(lineObj([],COL.inner,.85,cur.lip_edges));\n'
        ' glazeObj=makeGlaze();scene.add(glazeObj);glazeObj.visible=S.phase>0;\n'
        ' if(S.bands){bandsObj=makeBandRings();scene.add(bandsObj);}\n'
        ' cam();'))

    # ---- 5. 象层对照档：AI 渲染图 vs 同一 3D 正视线框 ----
    image_fns = r'''let IMG=[];
function imageImgs(){
 if(IMG.length)return IMG;
 DATA.images.forEach(function(x){const im=new Image();im.src=x.data_uri;
   im.onload=function(){if(S.mode==="image")drawImageLayer(
     stage.clientWidth,stage.clientHeight)};
   IMG.push(im)});
 return IMG;
}
function drawWireInBox(ox,oy,cw,ch){
 const stride=[1,2,3][S.dens-1],p=pairs(cur,stride);
 const set=p.grid.concat(p.bone),xs=[],ys=[];
 set.forEach(function(e){const a=proj(cur,"front",e[0]),b=proj(cur,"front",e[1]);
   xs.push(a[0],b[0]);ys.push(a[1],b[1])});
 if(!xs.length)return;
 const mnx=Math.min.apply(null,xs),mxx=Math.max.apply(null,xs);
 const mny=Math.min.apply(null,ys),mxy=Math.max.apply(null,ys);
 const sc=Math.min((cw-40)/Math.max(mxx-mnx,1),(ch-40)/Math.max(mxy-mny,1));
 const mx=(mnx+mxx)/2,my=(mny+mxy)/2,cx=ox+cw/2,cy=oy+ch/2;
 ctx.setLineDash([10,6,2,6]);ctx.strokeStyle="#c94f3d";ctx.lineWidth=1;
 ctx.beginPath();ctx.moveTo(cx,oy+8);ctx.lineTo(cx,oy+ch-8);ctx.stroke();
 ctx.beginPath();ctx.moveTo(ox+8,cy);ctx.lineTo(ox+cw-8,cy);ctx.stroke();
 ctx.setLineDash([]);
 function seg(e,color,lw,alpha){
   const a=proj(cur,"front",e[0]),b=proj(cur,"front",e[1]);
   ctx.strokeStyle=color;ctx.lineWidth=lw;ctx.globalAlpha=alpha;
   ctx.beginPath();ctx.moveTo(cx+(a[0]-mx)*sc,cy+(a[1]-my)*sc);
   ctx.lineTo(cx+(b[0]-mx)*sc,cy+(b[1]-my)*sc);ctx.stroke();ctx.globalAlpha=1;
 }
 p.grid.forEach(function(e){seg(e,"#9aa2ae",.6,.55)});
 if(S.inner&&cur.inner_edges)edgesToPairs(cur.inner_edges).forEach(
   function(e){seg(e,"#6f9ec9",.65,.42)});
 p.bone.forEach(function(e){seg(e,"#2b3038",1.35,.95)});
}
function drawImageLayer(w,h){
 const pad=14,gap=12,cw=(w-pad*2-gap)/2,ch=h-pad*2-80;
 const ims=imageImgs(),idx=(cur.key==="ai_nebula_vase")?1:0;
 const x0=pad,y0=pad+24,x1=x0+cw+gap;
 ctx.clearRect(0,0,w,h);ctx.fillStyle="#ffffff";ctx.fillRect(0,0,w,h);
 const im=ims[idx];
 if(im&&im.complete&&im.naturalWidth){
   const s=Math.min(cw/im.naturalWidth,ch/im.naturalHeight);
   const dw=im.naturalWidth*s,dh=im.naturalHeight*s;
   ctx.drawImage(im,x0+(cw-dw)/2,y0+(ch-dh)/2,dw,dh);
 }
 ctx.strokeStyle="#e8eae5";ctx.strokeRect(x0,y0,cw,ch);
 ctx.fillStyle="#ffffff";ctx.fillRect(x1,y0,cw,ch);
 drawWireInBox(x1,y0,cw,ch);
 ctx.strokeStyle="#e8eae5";ctx.strokeRect(x1,y0,cw,ch);
 ctx.fillStyle="#22262c";ctx.font="13px sans-serif";
 ctx.fillText("左：AI 成器象层（生成推断，仅证「象」）",x0,y0-8);
 ctx.fillText("右：同一 3D 模型正视线框（证「形没漂」）",x1,y0-8);
 ctx.fillStyle="#6b7280";ctx.font="11px sans-serif";
 ctx.fillText("进入本档自动对齐器型：左 AI 象层 / 右同一模型线框；象层不参与几何计算。",pad,h-44);
 ctx.fillStyle="#c0392b";ctx.font="12px sans-serif";
 ctx.fillText("材质 "+DATA.phases[S.phase].name+" ｜ 基因分带 "+
   (S.bands?"开":"关")+" ｜ 母本 "+S.scroll+
   " ｜ 接缝比 "+DATA.scrolls[S.scroll].seam.seam_ratio.toFixed(4),pad,h-26);
 ctx.fillStyle="#6b7280";ctx.font="11px sans-serif";
 ctx.fillText(DATA.declaration,pad,h-8);
}
'''
    P.append(('function draw(){', image_fns + 'function draw(){'))
    P.append((
        '   if(S.mode==="gallery")drawGallery(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();',
        '   if(S.mode==="gallery")drawGallery(stage.clientWidth,stage.clientHeight);\n'
        '   else if(S.mode==="image")drawImageLayer(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();'))

    # ---- 6. 文案通用化（第 4 母本没有「AI 原卷」） ----
    P.append(('" ｜ AI 原卷 "', '" ｜ 源接缝 "'))
    P.append(('"<b>AI 创新层</b>：母本 <b>"+S.scroll+"</b>，AI 原卷接缝比 <b>"+',
              '"<b>AI 创新层</b>：母本 <b>"+S.scroll+"</b>，源接缝比 <b>"+'))
    P.append(('  "</b>（未闭合）→ 程序等分闭合 <b>"+',
              '  "</b>（源值）→ 程序等分闭合 <b>"+'))
    P.append(('  "</b>；AI 写意单元 "+DATA.scrolls[S.scroll].tile.period_px+\n'
              '  "px 自相关定位，等分 "+DATA.scrolls[S.scroll].tile.unit_count+\n'
              '  " 份；UV 弧长参数化，画幅高按 2πr/H 反算。<br>"+',
              '  "</b>；纹样单元 "+DATA.scrolls[S.scroll].tile.period_px+\n'
              '  " · 等分 "+DATA.scrolls[S.scroll].tile.unit_count+\n'
              '  " 份；UV 弧长参数化，画幅高按 2πr/H 反算。<br>"+'))

    # ---- 7. info 增加融合层与按钮状态 ----
    P.append((
        '  "材质相 4 张：轮廓最大偏差 <b>"+DATA.gallery.max_dev_across_phases.toFixed(4)+\n'
        '  "</b>（视觉单变量，不套用 3D 的 sha256 零偏差口径）。<br>"+',
        '  "材质相 4 张：轮廓最大偏差 <b>"+DATA.gallery.max_dev_across_phases.toFixed(4)+\n'
        '  "</b>（视觉单变量，不套用 3D 的 sha256 零偏差口径）。<br>"+\n'
        '  "<b>v2.9 融合层</b>：4 母本（含 gen4 设计基因终代）· 材质相 <b>"+\n'
        '  DATA.phases[S.phase].name+"</b> 实时切釉色壳 · 基因分带 <b>"+\n'
        '  (S.bands?"5 条环线":"关")+"</b>（层界 Δ "+DATA.bands.delta.toFixed(4)+\n'
        '  "）· ⑥ 象层对照：AI 渲染证象 / 线框证形。<br>"+'))
    P.append((
        ' $("#dens").textContent="网格："+["密","中","疏"][S.dens-1];\n}',
        ' $("#dens").textContent="网格："+["密","中","疏"][S.dens-1];\n'
        ' $("#phase").textContent="P 材质："+DATA.phases[S.phase].name;\n'
        ' $("#phase").classList.toggle("on",S.phase>0);\n'
        ' $("#bands").classList.toggle("on",S.bands);\n}'))

    # ---- 8. setMode / 事件 / 快捷键 ----
    P.append((' if(m==="gallery")galleryImgs();draw();info()}',
              ' if(m==="gallery")galleryImgs();\n'
              ' if(m==="image"){\n'
              '   imageImgs();\n'
              '   const target=(cur.key==="ai_nebula_vase")?"ai_nebula_vase":"meiping";\n'
              '   const n=DATA.cases.find(function(x){return x.key===target});\n'
              '   if(n&&cur.key!==target){cur=n;S.saucer=true;refresh3d();}\n'
              ' }\n'
              ' draw();info()}'))
    P.append((
        ' $("#scroll").onclick=function(){\n'
        '   const ks=Object.keys(DATA.scrolls);S.scroll=ks[(ks.indexOf(S.scroll)+1)%ks.length];\n'
        '   $("#scroll").textContent="S 母本："+S.scroll;refresh3d();draw();info()};',
        ' $("#scroll").onclick=function(){\n'
        '   const ks=Object.keys(DATA.scrolls);S.scroll=ks[(ks.indexOf(S.scroll)+1)%ks.length];\n'
        '   $("#scroll").textContent="S 母本："+S.scroll;refresh3d();draw();info()};\n'
        ' $("#phase").onclick=function(){\n'
        '   S.phase=(S.phase+1)%DATA.phases.length;refresh3d();draw();info()};\n'
        ' $("#bands").onclick=function(){S.bands=!S.bands;refresh3d();draw();info()};'))
    P.append((
        '  else if(k==="4")setMode("unwrap");else if(k==="5")setMode("gallery");\n'
        '  else if(k==="s")$("#scroll").click();else if(k==="i")$("#inner").click();',
        '  else if(k==="4")setMode("unwrap");else if(k==="5")setMode("gallery");\n'
        '  else if(k==="6")setMode("image");\n'
        '  else if(k==="s")$("#scroll").click();else if(k==="p")$("#phase").click();\n'
        '  else if(k==="b")$("#bands").click();else if(k==="i")$("#inner").click();'))
    P.append((
        '<div class="hint">快捷键：1/2/3/4/5 切档（含材质相）· S 切母本 · I 内壁 · G 管件 · T 贴图 · M 单变量 · W 网格 · C 红线 · 空格自转 · R 重置 · V 托碟</div>',
        '<div class="hint">快捷键：1–6 切档（含象层对照）· S 切母本 · P 材质相 · B 基因分带 · I 内壁 · G 管件 · T 贴图 · M 单变量 · W 网格 · C 红线 · 空格自转 · R 重置 · V 托碟</div>'))
    P.append((
        '<p>v2.7 AI 生图创新：AI 写意母本 ＋ 程序等分闭合 · 一型四相材质 · 生成式新器型 ｜ 零外链断网可开</p>',
        '<p>v2.9 · AI 生图创新沉回主产物：4 母本上器 · 象层/线框对照 · 材质相实时切 · 基因分带落几何 ｜ 同一顶点集 · 零外链断网可开</p>'))

    for old, new in P:
        if old not in t:
            raise ValueError("v2.9 模板派生失败，未命中片段：\n" + old[:160])
        t = t.replace(old, new, 1)
    return t


def build_page(models: list, pack: dict, focus: str | None,
               title: str, out_path: str) -> dict:
    data = {
        "cases": models, "focus": focus or models[0]["key"],
        "pattern": {"data_uri": pack["scrolls"]["程序化六层"]["data_uri"],
                    "bands": ["口沿回纹", "肩部蕉叶", "如意云肩",
                              "腹部主纹", "变形莲瓣", "海水江崖足"],
                    "seam": pack["scrolls"]["程序化六层"]["seam"],
                    "crop": {"output_width": 2024},
                    "kind": "程序化母本", "coldstore_note": ""},
        "scrolls": pack["scrolls"],
        "gallery": {"phases": pack["gallery"]["phases"],
                    "max_dev_across_phases": pack["gallery"]["max_dev_across_phases"],
                    "judge": pack["gallery"]["judge"],
                    "note": pack["gallery"]["note"]},
        "phases": pack["phases"],
        "images": pack["images"],
        "bands": pack["bands"],
        "declaration": pack["declaration"],
    }
    lib = zpage.text_embed(THREE_PATH)
    allow = set(zpage.SAFE_LEFTOVERS) | set(zpage.PLACEHOLDER.findall(lib))
    tpl = derive_fusion_template(ab.TPL)
    html = zpage.fill(tpl, {
        "TITLE": title, "LIB3": lib,
        "DATA": json.dumps(data, ensure_ascii=False, separators=(",", ":")),
    }, allow=allow)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    return {"path": out_path, "bytes": len(html.encode("utf-8")),
            "offline": wire3d.offline_check(html),
            "models": len(models), "scrolls": list(pack["scrolls"]),
            "focus": data["focus"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "out/fusion"))
    ap.add_argument("--copy-to", default=None)
    a = ap.parse_args()
    pack = fusion_3d.build_pack()
    ai = ai_art.build_all_ai()
    models, _ = wire3d_ab.build_all_ab(ai["registry"])
    reports = [build_page(models, pack, None,
                          "AI 生图创新 × 拓扑线框可旋转 3D · 融合落地",
                          os.path.join(a.out, "融合_拓扑线框可旋转3D.html"))]
    vessel = [m for m in models if m["key"] == "ai_nebula_vase"]
    if vessel:
        reports.append(build_page(vessel, pack, "ai_nebula_vase",
                                  "生成式器型 · 象层对照",
                                  os.path.join(a.out, "融合_生成式器型.html")))
    if a.copy_to:
        import shutil
        shutil.copyfile(reports[0]["path"], a.copy_to)

    man = {
        "version": "2.9",
        "method": "ai_generated_assets_fused_into_rotatable_wireframe_3d",
        "base": "v2.5 单一 3D 顶点集 / v2.6 结构+装饰层 / v2.7 AI 三轨 / v2.8 设计基因",
        "scrolls": {n: {"seam": s["seam"]["seam_ratio"],
                        "closed": s["seam"]["closed"],
                        "source_seam": s["original_seam"]["seam_ratio"],
                        "judge_interval": pack["judge_interval"],
                        "calibration": s["calibration"]}
                    for n, s in pack["scrolls"].items()},
        "phases": [{"name": p["name"], "color": p["color"],
                    "opacity": p["opacity"]} for p in pack["phases"]],
        "image_layers": [{"name": x["name"], "source": x["source"],
                          "declaration": x["declaration"]}
                         for x in pack["images"]],
        "gene_bands": {"edges": pack["bands"]["edges"],
                       "baseline_edges": pack["bands"]["baseline_edges"],
                       "delta": pack["bands"]["delta"],
                       "ring_count": len(pack["bands"]["edges"]) - 2},
        "provenance": pack["provenance"],
        "gallery_max_dev": pack["gallery"]["max_dev_across_phases"],
        "pages": reports,
        "model_count": len(models),
        "single_variable_ok": all(m["structure"]["shape_unchanged"]
                                  for m in models),
        "offline_all_ok": all(r["offline"]["ok"] for r in reports),
        "declaration": pack["declaration"],
    }
    with open(os.path.join(a.out, "fusion.manifest.json"), "w",
              encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    for r in reports:
        print("%-38s %7.2f KB offline=%s" %
              (os.path.basename(r["path"]), r["bytes"] / 1024,
               r["offline"]["ok"]))
    for n, s in pack["scrolls"].items():
        print("母本 %-22s 源 %.4f → 闭合 %.4f" %
              (n, s["original_seam"]["seam_ratio"],
               s["seam"]["seam_ratio"]))
    print("models", len(models), "| phases", len(pack["phases"]),
          "| images", len(pack["images"]), "| bands",
          man["gene_bands"]["ring_count"],
          "| single variable", man["single_variable_ok"],
          "| all offline", man["offline_all_ok"])


if __name__ == "__main__":
    main()
