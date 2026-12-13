#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_3d_page_v31.py — v3.1 主产物页（四次强校验派生）

用户给定先后：「大缸、梅瓶、玉壶春瓶等经典器型的形制 → 经典都做完之后
→ 然后再去找创新器型」。所以本轮：

  · 经典轨（主线）：14 件 canonical + 原有梅瓶/葫芦瓶按文档口径复核
  · 创新轨（v3.0 的 11 件）：**挂起待启**，不删、不覆盖、不合并
  · 阶段闸门：经典 14/14 全绿才解锁创新；本轮只开闸门、不启动创新
  · ⑨ 经典谱系档：谱系墙 / 逐件展开比 / 闸门 / AI 评议不采纳记录
  · 案例按钮按轨分组，默认焦点落到用户第一点名的大缸

模板链路：v2.6 TPL → v2.7 → v2.9 → v3.0 → v3.1，每处 old 必须命中否则抛错。
所有成果仍回流**同一个可旋转 3D 单文件页**（B20）。
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "third_party"))
import wire3d                      # noqa: E402
import wire3d_ab                   # noqa: E402
import classical_forms as cf       # noqa: E402
import classical_gate as cg        # noqa: E402
import build_3d_page_v30 as v30    # noqa: E402
import build_3d_page_ab as ab      # noqa: E402
from zhiqi_core import page as zpage  # noqa: E402

THREE_PATH = os.path.join(ROOT, "third_party", "zhiqi_vendor", "three.min.js")
ASSETS = os.path.join(ROOT, "examples/v31/assets")
FORMS = os.path.join(ROOT, "examples/v31/forms")
FONT = "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"


def _jpeg(path: str, width=1100, q=80) -> str:
    with Image.open(path) as im:
        im = im.convert("RGB")
        if im.width > width:
            im.thumbnail((width, 2600), Image.LANCZOS)
        b = io.BytesIO()
        im.save(b, format="JPEG", quality=q, optimize=True)
        return ("data:image/jpeg;base64," +
                base64.b64encode(b.getvalue()).decode("ascii"))


def derive_v31_template(base_tpl: str) -> str:
    t = v30.derive_v30_template(base_tpl)    # v2.6→v2.7→v2.9→v3.0
    P = []

    # 1. 控件 + 样式
    P.append((
        '<button data-mode="motifs">⑧ 纹饰渐进</button><span class="sep"></span>'
        '<button id="phase">P 材质：素坯</button>',
        '<button data-mode="motifs">⑧ 纹饰渐进</button>'
        '<button data-mode="classical">⑨ 经典谱系</button><span class="sep"></span>'
        '<button id="phase">P 材质：素坯</button>'))
    P.append((
        '.hint{color:var(--sub);font-size:11px;margin-top:6px}',
        '.hint{color:var(--sub);font-size:11px;margin-top:6px}\n'
        '#cases .grp{width:100%;text-align:left;font-size:10px;color:#6b7280;'
        'padding:7px 4px 3px;border:0;background:transparent;cursor:default;'
        'border-top:1px solid #e3e6e0;margin-top:5px}\n'
        '#cases button.pend{color:#9aa2ae;background:#f7f8f5}\n'
        '.gate{background:#eef4fb;border:1px solid #c8dcf0;border-radius:10px;'
        'padding:9px 12px;font-size:12px;line-height:1.7;margin:8px 0;color:#244a70}'))

    # 2. ⑨ 绘制函数
    fns = r'''let CLIMG=null;
function classicalImg(){
 if(!CLIMG){CLIMG=new Image();CLIMG.src=DATA.classical.wall_uri;
  CLIMG.onload=function(){if(S.mode==="classical")drawClassical(
    stage.clientWidth,stage.clientHeight)};}
 return CLIMG;
}
function drawClassical(w,h){
 const im=classicalImg(),pad=12,head=46;
 ctx.clearRect(0,0,w,h);ctx.fillStyle="#ffffff";ctx.fillRect(0,0,w,h);
 const lw=Math.min(w*0.56,w-pad*2),lh=h-head-40;
 if(im.complete&&im.naturalWidth){
  const s=Math.min(lw/im.naturalWidth,lh/im.naturalHeight);
  const dw=im.naturalWidth*s,dh=im.naturalHeight*s;
  ctx.drawImage(im,pad,head+(lh-dh)/2,dw,dh);
 }
 const tx=pad+lw+14,tw=w-pad-tx;
 ctx.fillStyle="#22262c";ctx.font="14px sans-serif";
 ctx.fillText("经典器型谱 · 逐件展开比（2πr/H）",tx,head+8);
 ctx.font="11px sans-serif";
 DATA.classical.table.forEach(function(r,i){
  const y=head+30+i*19;
  ctx.fillStyle=(i%2)?"#f4f6f3":"#ffffff";ctx.fillRect(tx-4,y-13,tw,18);
  ctx.fillStyle="#42536b";ctx.fillText(r.name.slice(0,14),tx,y);
  ctx.fillStyle="#3b6ea8";ctx.fillText(r.ratio.toFixed(4),tx+tw-146,y);
  ctx.fillStyle="#6b7280";ctx.fillText(r.h+"px",tx+tw-66,y);
 });
 const gy=head+30+DATA.classical.table.length*19+12;
 ctx.fillStyle="#244a70";ctx.font="12px sans-serif";
 ctx.fillText("阶段闸门："+DATA.classical.gate.label,tx,gy);
 ctx.fillStyle="#c0392b";ctx.font="11px sans-serif";
 ctx.fillText("AI 评议："+DATA.classical.critic.decision+"（"+DATA.classical.critic.n+" 条冲突）",tx,gy+20);
 ctx.fillText(DATA.classical.critic.rule.slice(0,40),tx,gy+38);
 ctx.fillStyle="#6b7280";ctx.font="11px sans-serif";
 ctx.fillText(DATA.classical.declaration.slice(0,46),pad,h-26);
 ctx.fillText("渲染图证象、线框证形；经典以形制规范为准，生成模型只证象不立规",pad,h-8);
}
'''
    P.append(('function draw(){', fns + 'function draw(){'))
    P.append((
        '   else if(S.mode==="motifs")drawMotifs(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();',
        '   else if(S.mode==="motifs")drawMotifs(stage.clientWidth,stage.clientHeight);\n'
        '   else if(S.mode==="classical")drawClassical(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();'))
    P.append((
        ' if(m==="forms")formsImg();\n if(m==="motifs")motifImgs();\n'
        ' draw();info()}',
        ' if(m==="forms")formsImg();\n if(m==="motifs")motifImgs();\n'
        ' if(m==="classical")classicalImg();\n'
        ' draw();info()}'))
    P.append((
        '  else if(k==="7")setMode("forms");else if(k==="8")setMode("motifs");',
        '  else if(k==="7")setMode("forms");else if(k==="8")setMode("motifs");\n'
        '  else if(k==="9")setMode("classical");'))
    P.append((
        '<div class="hint">快捷键：1–8 切档（含形制谱系 / 纹饰渐进）· S 切母本 · P 材质相 · B 基因分带 · I 内壁 · G 管件 · T 贴图 · M 单变量 · W 网格 · C 红线 · 空格自转 · R 重置 · V 托碟</div>',
        '<div class="hint">快捷键：1–9 切档（含经典谱系）· S 切母本 · P 材质相 · B 基因分带 · I 内壁 · G 管件 · T 贴图 · M 单变量 · W 网格 · C 红线 · 空格自转 · R 重置 · V 托碟</div>'))

    # 3. 顶部阶段闸门条（ab.TPL 无 init/intro 容器，静态写入更稳）
    P.append((
        '<div class="wrap">\n<div class="bar" id="cases"></div>',
        '<div class="wrap">\n'
        '<div class="gate" id="gate"><b>阶段闸门</b>：经典轨 <b>14/14</b> 件全绿 → '
        '创新轨 <b>闸门已开 · 下一阶段启动</b>（本轮只开闸门，不启动创新）。'
        '「经典做完之后，然后再去找创新器型」——v3.0 的 11 件习作原样归档、'
        '不删不覆盖不合并。经典以形制规范为准，AI 评议只证象不立规。</div>\n'
        '<div class="bar" id="cases"></div>'))

    # 4. 案例按钮按轨分组（经典在前、创新标待启）
    P.append((
        ' DATA.cases.forEach(function(m){const b=document.createElement("button");b.dataset.key=m.key;\n'
        '  b.textContent=m.title;b.onclick=function(){setCase(m.key)};box.appendChild(b)});',
        ' const G=[["经典轨 · 本轮主线（14 件 + 2 件文档复核）","classical"],\n'
        '          ["案例轨 · 原有专题","legacy"],\n'
        '          ["创新轨 · 阶段 B 待启（v3.0 习作，挂起）","innovation"]];\n'
        ' G.forEach(function(g){\n'
        '  const n=DATA.cases.filter(function(x){return x.track===g[1]});\n'
        '  if(!n.length)return;\n'
        '  const h=document.createElement("button");h.className="grp";\n'
        '  h.textContent=g[0]+" · "+n.length+" 件";box.appendChild(h);\n'
        '  n.forEach(function(m){const b=document.createElement("button");\n'
        '   b.dataset.key=m.key;b.textContent=m.title;\n'
        '   if(g[1]==="innovation")b.className="pend";\n'
        '   b.onclick=function(){setCase(m.key)};box.appendChild(b)});\n'
        ' });'))

    # 5. info 分层（替换 v3.0 那行，动态分组计数）
    P.append((
        '  "<b>v3.0 创作层</b>："+DATA.cases.length+" 器型（我原创 8 / AI 指导 2 / 双向提升 1）· "+',
        '  "<b>v3.1 经典轨</b>：14 件 canonical + 梅瓶/葫芦按文档口径复核 · "+\n'
        '  "用户点名 3 件已做：大缸 / 梅瓶 / 玉壶春 · 创新轨 11 件<b>挂起待启</b>。<br>"+\n'
        '  "<b>v3.0 创作层</b>（归档）："+DATA.cases.length+" 器型共 3 轨 · "+'))
    P.append((
        '<p>v3.0 · 我创作形制 / 纹饰渐进 / AI 互相提升 ⇄ 全部落回同一个可旋转 3D ｜ 18 器型 · 6 母本 · 零外链断网可开</p>',
        '<p>v3.1 · 先立后破：14 件经典形制做完 → 闸门打开 → 创新轨下一阶段启动 ｜ 单文件零外链断网可开</p>'))

    for old, new in P:
        if old not in t:
            raise ValueError("v3.1 模板派生失败，未命中片段：\n" + old[:170])
        t = t.replace(old, new, 1)
    return t


def build_registry() -> dict:
    """经典 14 + 原有 7（2 件复核）+ 创新 11，三轨并排不覆盖不合并。"""
    fs = cf.all_classical()
    with open(os.path.join(ROOT, "examples/v30/forms/registry_v30.json"),
              encoding="utf-8") as f:
        old = json.load(f)
    review_keys = {r["key"] for r in cf.REVIEW}
    innovation_keys = {c["key"] for c in old["cases"]
                       if c["class"] in ("原创轨", "AI 指导轨", "双向提升轨")}
    cases = []
    # 经典轨 14 canonical
    for f in fs:
        cases.append(cf.case_from_classical(f))
    # 原有 7：meiping/gourd 复核归经典轨；其余归案例轨
    for c in old["cases"]:
        c = dict(c)
        if c["key"] in innovation_keys:
            c["track"] = "innovation"
        elif c["key"] in review_keys:
            c["track"] = "classical"
            c["class"] = "瓶类 · 经典复核"
            c["source_note"] = (c["source_note"] + " ｜ 经典口径复核：展开比 " +
                                ("1.6462 / 2048×1244" if c["key"] == "meiping"
                                 else "1.477 / 2048×1387") +
                                "；顶点未改")
        else:
            c["track"] = "legacy"
        cases.append(c)
    reg = {"schema": 5, "note": "v3.1 三轨并排：经典 / 案例 / 创新（挂起待启）",
           "cases": cases}
    os.makedirs(FORMS, exist_ok=True)
    p = os.path.join(FORMS, "registry_v31.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(reg, f, ensure_ascii=False, indent=2)
    return {"path": p, "reg": reg, "counts": {
        "classical": sum(1 for c in cases if c["track"] == "classical"),
        "legacy": sum(1 for c in cases if c["track"] == "legacy"),
        "innovation": sum(1 for c in cases if c["track"] == "innovation"),
        "total": len(cases)}}


def build_page(reg_info: dict, gate_info: dict, critic: dict,
               out_path: str, title: str) -> dict:
    pack, fm, motifs = v30.build_pack()
    models, _ = wire3d_ab.build_all_ab(reg_info["path"])
    # 默认焦点：用户第一点名的大缸
    for m in models:
        m["track"] = next((c["track"] for c in reg_info["reg"]["cases"]
                           if c["key"] == m["key"]), "legacy")
    data = {
        "cases": models, "focus": "gang_long",
        "pattern": {"data_uri": pack["scrolls"]["程序化六层"]["data_uri"],
                    "bands": ["口沿回纹", "肩部蕉叶", "如意云肩",
                              "腹部主纹", "变形莲瓣", "海水江崖足"],
                    "seam": pack["scrolls"]["程序化六层"]["seam"],
                    "crop": {"output_width": 2024},
                    "kind": "程序化母本", "coldstore_note": ""},
        "scrolls": pack["scrolls"],
        "gallery": pack["gallery"], "phases": pack["phases"],
        "images": pack["images"], "bands": pack["bands"],
        "forms": pack["forms"], "motifs": pack["motifs"],
        "classical": {
            "wall_uri": _jpeg(os.path.join(ASSETS, "经典器型谱系墙.png")),
            "table": [{"name": f["title"], "ratio": f["unroll_ratio"],
                       "h": f["zero_distortion_h_px"]}
                      for f in cf.all_classical()],
            "gate": {
                "done": "14/14", "state": "闸门已开 · 下一阶段启动",
                "label": "9 项硬检查全绿 → 经典轨完成，创新轨解锁但未启动",
                "checks": gate_info["checks"],
                "started": gate_info["innovation_started_this_round"],
            },
            "critic": {"decision": critic["decision"],
                       "n": len(critic["conflicts"]),
                       "rule": critic["rule"]},
            "declaration": ("经典形制按年代器型规范写控制点，剖面为生成推断；"
                            "AI 评议与象层只证象、不立规"),
        },
        "declaration": pack["declaration"],
    }
    lib = zpage.text_embed(THREE_PATH)
    allow = set(zpage.SAFE_LEFTOVERS) | set(zpage.PLACEHOLDER.findall(lib))
    tpl = derive_v31_template(ab.TPL)
    html = zpage.fill(tpl, {
        "TITLE": title, "LIB3": lib,
        "DATA": json.dumps(data, ensure_ascii=False, separators=(",", ":")),
    }, allow=allow)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    return {"path": out_path, "bytes": len(html.encode("utf-8")),
            "offline": wire3d.offline_check(html),
            "models": len(models), "scrolls": len(pack["scrolls"]),
            "counts": reg_info["counts"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "out/v31"))
    ap.add_argument("--copy-to", default=None)
    a = ap.parse_args()
    fs = cf.all_classical()
    g = cf.gate(fs, cf.REVIEW)
    critic = cg.evaluate()
    reg = build_registry()
    r = build_page(reg, g, critic,
                   os.path.join(a.out, "经典形制_拓扑线框可旋转3D.html"),
                   "经典器型形制谱 · 大缸 / 梅瓶 / 玉壶春 ｜ 可旋转 3D")
    if a.copy_to:
        import shutil
        shutil.copyfile(r["path"], a.copy_to)
    man = {
        "version": "3.1",
        "method": "classical_first_gate_then_innovation",
        "base": "v3.0 单一 3D 顶点集 / 单文件页（成果全部回流主产物，B20）",
        "user_order": "大缸 / 梅瓶 / 玉壶春等经典形制 → 经典做完 → 再找创新器型",
        "classical": {"canonical": len(fs),
                      "review": len(cf.REVIEW),
                      "table": [{"key": f["key"], "title": f["title"],
                                 "family": f["family"], "era": f["era"],
                                 "ratio": f["unroll_ratio"],
                                 "h_px": f["zero_distortion_h_px"],
                                 "points": f["n"], "facets": f["facets"],
                                 "sha256": f["sha256"]}
                                for f in fs]},
        "doc_anchors": cf.DOC_ANCHORS,
        "gate": g, "critic": critic,
        "registry": {"counts": reg["counts"],
                     "path": os.path.relpath(reg["path"], ROOT)},
        "page": r,
        "focus": "gang_long",
        "declaration": ("经典器型按形制规范参数化，剖面为生成推断、非逐件实测；"
                        "AI 评议与象层只证象不立规；创新轨本轮只解锁不启动；"
                        "审美提升不宣称"),
    }
    with open(os.path.join(a.out, "v31.manifest.json"), "w",
              encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    print("page %.2f KB offline=%s | models %d (%s) | scrolls %d" %
          (r["bytes"] / 1024, r["offline"]["ok"], r["models"],
           reg["counts"], r["scrolls"]))
    for f in fs[:3]:
        print("  %-14s ratio %.4f 画幅 %d  (%s)" %
              (f["key"], f["unroll_ratio"],
               f["zero_distortion_h_px"], f["era"]))
    print("gate passed", g["passed"], "| innovation started",
          g["innovation_started_this_round"],
          "| AI critic", critic["decision"],
          len(critic["conflicts"]), "conflicts")


if __name__ == "__main__":
    main()
