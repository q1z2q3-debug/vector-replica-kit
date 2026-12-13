#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_3d_page_v30.py — v3.0 主产物页（三次强校验派生）

用户要「直接创作各种形制、丰富创作过程、纹饰慢慢丰富、AI 互相提升」。
按 B20：全部成果必须回到**同一个可旋转 3D 单文件页**，不另开新页。

  · 18 器型（原 7 + 我原创 8 + AI 指导 2 + 双向提升 1）
  · 6 母本（v2.9 四母本 + 纹饰渐进 round2 / round3）
  · ⑦ 形制谱系档：三代创作过程、AI 评议量化意见、prompt 双向演化
  · ⑧ 纹饰渐进档：三轮新增轨迹与逐轮接缝比
  · 原有 ①–⑥ 档、P 材质、B 基因分带、S 母本全部保留

模板链路：v2.6 TPL → v2.7 → v2.9 → v3.0，每处 old 必须命中否则抛错。
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "third_party"))
import wire3d                   # noqa: E402
import wire3d_ab                # noqa: E402
import ai_art                   # noqa: E402
import fusion_3d                # noqa: E402
import motif_library            # noqa: E402
import build_3d_page_ab as ab   # noqa: E402
import build_3d_page_fusion as bf  # noqa: E402
from zhiqi_core import page as zpage  # noqa: E402

THREE_PATH = os.path.join(ROOT, "third_party", "zhiqi_vendor", "three.min.js")
FORMS = os.path.join(ROOT, "examples/v30/forms")
ASSETS = os.path.join(ROOT, "examples/v30/assets")


def _jpeg(path: str, width=1000, q=80) -> str:
    with Image.open(path) as im:
        im = im.convert("RGB")
        if im.width > width:
            im.thumbnail((width, 2400), Image.LANCZOS)
        b = io.BytesIO()
        im.save(b, format="JPEG", quality=q, optimize=True)
        return ("data:image/jpeg;base64," +
                base64.b64encode(b.getvalue()).decode("ascii"))


def derive_v30_template(base_tpl: str) -> str:
    t = bf.derive_fusion_template(base_tpl)   # v2.6 → v2.7 → v2.9
    P = []

    # 1. 控件：⑦ 形制谱系 ⑧ 纹饰渐进
    P.append((
        '<button data-mode="image">⑥ 象层对照</button><span class="sep"></span>'
        '<button id="phase">P 材质：素坯</button>',
        '<button data-mode="image">⑥ 象层对照</button>'
        '<button data-mode="forms">⑦ 形制谱系</button>'
        '<button data-mode="motifs">⑧ 纹饰渐进</button><span class="sep"></span>'
        '<button id="phase">P 材质：素坯</button>'))

    # 2. 两个新档的绘制函数
    fns = r'''let FORMSIMG=null,MOTIFIMG=[];
function formsImg(){
 if(!FORMSIMG){FORMSIMG=new Image();FORMSIMG.src=DATA.forms.lineage_uri;
  FORMSIMG.onload=function(){if(S.mode==="forms")drawForms(
    stage.clientWidth,stage.clientHeight)};}
 return FORMSIMG;
}
function motifImgs(){
 if(MOTIFIMG.length)return MOTIFIMG;
 DATA.motifs.rounds.forEach(function(r){const im=new Image();im.src=r.uri;
  im.onload=function(){if(S.mode==="motifs")drawMotifs(
    stage.clientWidth,stage.clientHeight)};MOTIFIMG.push(im)});
 return MOTIFIMG;
}
function drawForms(w,h){
 const im=formsImg(),pad=14,head=64;
 ctx.clearRect(0,0,w,h);ctx.fillStyle="#ffffff";ctx.fillRect(0,0,w,h);
 const iw=w-pad*2,ih=h-head-190;
 if(im.complete&&im.naturalWidth){
  const s=Math.min(iw/im.naturalWidth,ih/im.naturalHeight);
  const dw=im.naturalWidth*s,dh=im.naturalHeight*s;
  ctx.drawImage(im,pad+(iw-dw)/2,head+(ih-dh)/2,dw,dh);
 }
 const y0=head+ih+10;
 ctx.fillStyle="#22262c";ctx.font="14px sans-serif";
 ctx.fillText("形制创作过程 · 三代 "+DATA.forms.counts.gen1+" → "+
   DATA.forms.counts.gen2+" → "+DATA.forms.counts.gen3+
   " ｜ 共 "+DATA.forms.total_new+" 个新形制，全部进了同一个可旋转 3D 内核",pad,y0+4);
 const c=DATA.forms.critique;
 ctx.fillStyle="#3b6ea8";ctx.font="12px sans-serif";
 ctx.fillText("AI 评议量化意见（比值口径）：最大腹径位置 "+c.v_at_max.mine+
   "→"+c.v_at_max.ai+" ｜ 口/最大径 "+c.mouth_over_max.mine+"→"+
   c.mouth_over_max.ai+" ｜ 足/最大径 "+c.foot_over_max.mine+"→"+
   c.foot_over_max.ai+" ｜ 收腰 "+c.waist_over_max.mine+"→"+
   c.waist_over_max.ai,pad,y0+26);
 ctx.fillStyle="#c0392b";ctx.font="12px sans-serif";
 ctx.fillText("双向提升：① AI 评议我的谱系 → 我提炼 4 条数值规则；② 我把规则原文写进 v2 prompt → AI 按我的规则画 → 我反推吸收",
   pad,y0+46);
 ctx.fillStyle="#6b7280";ctx.font="11px sans-serif";
 ctx.fillText("v1 prompt："+DATA.forms.prompt[0].text.slice(0,52)+"…",pad,y0+66);
 ctx.fillText("v2 prompt（我写的）："+DATA.forms.prompt[1].text.slice(0,72)+"…",pad,y0+84);
 ctx.fillText("诚实口径："+DATA.forms.critique.judge,pad,y0+104);
 ctx.fillText(DATA.forms.declaration,pad,y0+122);
}
function drawMotifs(w,h){
 const ims=motifImgs(),pad=12,head=50;
 ctx.clearRect(0,0,w,h);ctx.fillStyle="#ffffff";ctx.fillRect(0,0,w,h);
 const cw=(w-pad*2-16)/3,ch=h-head-96;
 ims.forEach(function(im,k){
  const r=DATA.motifs.rounds[k],x=pad+k*(cw+8),y=head;
  ctx.fillStyle="#ffffff";ctx.fillRect(x,y,cw,ch);
  ctx.strokeStyle="#e8eae5";ctx.strokeRect(x,y,cw,ch);
  if(im.complete&&im.naturalWidth){
   const s=Math.min((cw-12)/im.naturalWidth,(ch-72)/im.naturalHeight);
   const dw=im.naturalWidth*s,dh=im.naturalHeight*s;
   ctx.drawImage(im,x+(cw-dw)/2,y+6,dw,dh);
  }
  ctx.fillStyle="#22262c";ctx.font="13px sans-serif";
  ctx.fillText("round "+r.round+" · 新增 "+r.added+" 个变体",x+8,y+ch-62);
  ctx.fillStyle="#3b6ea8";ctx.font="12px sans-serif";
  ctx.fillText("接缝比 "+r.seam.seam_ratio.toFixed(4)+" ｜ k="+r.calibration.k+
    " s="+r.calibration.strength,x+8,y+ch-44);
  ctx.fillStyle="#6b7280";ctx.font="11px sans-serif";
  ctx.fillText(r.source.slice(0,30),x+8,y+ch-26);
  ctx.fillText(r.note.slice(0,34),x+8,y+ch-10);
 });
 ctx.fillStyle="#22262c";ctx.font="13px sans-serif";
 ctx.fillText("纹饰「慢慢丰富」：6 → 9 → 12 个可替换单元逐轮激活，每轮接缝比同判据 0.68–1.21 实测",pad,h-46);
 ctx.fillStyle="#c0392b";ctx.font="12px sans-serif";
 ctx.fillText(DATA.motifs.declaration,pad,h-26);
 ctx.fillStyle="#6b7280";ctx.font="11px sans-serif";
 ctx.fillText("S 键可切到 round2 / round3 组合母本，直接上器；渐进过程与成品在同一页",pad,h-8);
}
'''
    P.append(('function draw(){', fns + 'function draw(){'))
    P.append((
        '   else if(S.mode==="image")drawImageLayer(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();',
        '   else if(S.mode==="image")drawImageLayer(stage.clientWidth,stage.clientHeight);\n'
        '   else if(S.mode==="forms")drawForms(stage.clientWidth,stage.clientHeight);\n'
        '   else if(S.mode==="motifs")drawMotifs(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();'))
    P.append((
        ' if(m==="image"){\n',
        ' if(m==="image"){\n'))
    # setMode 预加载两档图片（在 draw 之前）
    P.append((
        ' }\n draw();info()}\nfunction setCase(k){',
        ' }\n if(m==="forms")formsImg();\n if(m==="motifs")motifImgs();\n'
        ' draw();info()}\nfunction setCase(k){'))

    # 3. 快捷键 7/8
    P.append((
        '  else if(k==="6")setMode("image");\n'
        '  else if(k==="s")$("#scroll").click();else if(k==="p")$("#phase").click();',
        '  else if(k==="6")setMode("image");\n'
        '  else if(k==="7")setMode("forms");else if(k==="8")setMode("motifs");\n'
        '  else if(k==="s")$("#scroll").click();else if(k==="p")$("#phase").click();'))
    P.append((
        '<div class="hint">快捷键：1–6 切档（含象层对照）· S 切母本 · P 材质相 · B 基因分带 · I 内壁 · G 管件 · T 贴图 · M 单变量 · W 网格 · C 红线 · 空格自转 · R 重置 · V 托碟</div>',
        '<div class="hint">快捷键：1–8 切档（含形制谱系 / 纹饰渐进）· S 切母本 · P 材质相 · B 基因分带 · I 内壁 · G 管件 · T 贴图 · M 单变量 · W 网格 · C 红线 · 空格自转 · R 重置 · V 托碟</div>'))

    # 4. info 增加 v3.0 层（动态母本数）
    P.append((
        '  "<b>v2.9 融合层</b>：4 母本（含 gen4 设计基因终代）· 材质相 <b>"+',
        '  "<b>v3.0 创作层</b>："+DATA.cases.length+" 器型（我原创 8 / AI 指导 2 / 双向提升 1）· "+\n'
        '  Object.keys(DATA.scrolls).length+" 母本 · 纹饰 3 轮渐进 · ⑦⑧ 档查过程。<br>"+\n'
        '  "<b>v2.9 融合层</b>：原 4 母本（含 gen4 设计基因终代，本轮 +2 = 6）· 材质相 <b>"+'))
    P.append((
        '<p>v2.9 · AI 生图创新沉回主产物：4 母本上器 · 象层/线框对照 · 材质相实时切 · 基因分带落几何 ｜ 同一顶点集 · 零外链断网可开</p>',
        '<p>v3.0 · 我创作形制 / 纹饰渐进 / AI 互相提升 ⇄ 全部落回同一个可旋转 3D ｜ 18 器型 · 6 母本 · 零外链断网可开</p>'))

    for old, new in P:
        if old not in t:
            raise ValueError("v3.0 模板派生失败，未命中片段：\n" + old[:160])
        t = t.replace(old, new, 1)
    return t


def build_pack() -> dict:
    pack = fusion_3d.build_pack()
    motifs = motif_library.build_all_motifs()
    fm = json.load(open(os.path.join(FORMS, "forms.manifest.json"),
                        encoding="utf-8"))
    # 第 5 / 第 6 母本：纹饰 round2 / round3 组合卷
    for r in motifs["rounds"]:
        if r["round"] in (2, 3):
            pack["scrolls"]["纹饰渐进 round%d" % r["round"]] = {
                "data_uri": r["data_uri"],
                "original_seam": {"seam_ratio": r["seam"]["seam_ratio"],
                                  "closed": r["seam"]["closed"],
                                  "label": "程序化组合（无 AI 原卷）"},
                "seam": r["seam"],
                "tile": {"period_px": "程序等分", "unit_count": "—",
                         "unit_width": "—", "output_width": 2024,
                         "note": "第 %d 轮激活单元组合" % r["round"]},
                "calibration": r["calibration"],
            }
    # 形制谱系档数据
    lineage = os.path.join(ASSETS, "形制谱系_三代并置.png")
    pack["forms"] = {
        "lineage_uri": _jpeg(lineage),
        "counts": {"gen1": fm["forms"]["gen1_original"],
                   "gen2": fm["forms"]["gen2_ai_guided"],
                   "gen3": fm["forms"]["gen3_bidirectional"]},
        "total_new": fm["forms"]["total_new"],
        "critique": fm["critique"],
        "prompt": fm["prompt_evolution"],
        "dossiers": fm["dossiers"],
        "declaration": fm["declaration"],
    }
    # 溯源四件套只留磁盘 manifest；成品页零外链，URL 一律不进 DATA
    pack["motifs"] = {
        "rounds": [{"round": r["round"], "added": r["added"],
                    "source": r["source"], "note": r["note"],
                    "seam": r["seam"], "calibration": r["calibration"],
                    "uri": r["data_uri"]} for r in motifs["rounds"]],
        "declaration": motifs["declaration"],
    }
    return pack, fm, motifs


def build_page(models, pack, out_path, title) -> dict:
    data = {
        "cases": models, "focus": models[0]["key"],
        "pattern": {"data_uri": pack["scrolls"]["程序化六层"]["data_uri"],
                    "bands": motif_library.BAND_NAMES,
                    "seam": pack["scrolls"]["程序化六层"]["seam"],
                    "crop": {"output_width": 2024},
                    "kind": "程序化母本", "coldstore_note": ""},
        "scrolls": pack["scrolls"],
        "gallery": {"phases": pack["gallery"]["phases"],
                    "max_dev_across_phases": pack["gallery"]["max_dev_across_phases"],
                    "judge": pack["gallery"]["judge"],
                    "note": pack["gallery"]["note"]},
        "phases": pack["phases"], "images": pack["images"],
        "bands": pack["bands"], "forms": pack["forms"],
        "motifs": pack["motifs"],
        "declaration": pack["declaration"],
    }
    lib = zpage.text_embed(THREE_PATH)
    allow = set(zpage.SAFE_LEFTOVERS) | set(zpage.PLACEHOLDER.findall(lib))
    tpl = derive_v30_template(ab.TPL)
    html = zpage.fill(tpl, {
        "TITLE": title, "LIB3": lib,
        "DATA": json.dumps(data, ensure_ascii=False, separators=(",", ":")),
    }, allow=allow)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    return {"path": out_path, "bytes": len(html.encode("utf-8")),
            "offline": wire3d.offline_check(html),
            "models": len(models), "scrolls": list(pack["scrolls"])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "out/v30"))
    ap.add_argument("--copy-to", default=None)
    a = ap.parse_args()
    pack, fm, motifs = build_pack()
    models, _ = wire3d_ab.build_all_ab(os.path.join(FORMS,
                                                   "registry_v30.json"))
    r = build_page(models, pack,
                   os.path.join(a.out, "创作_拓扑线框可旋转3D.html"),
                   "我创作形制 · 纹饰渐进 · AI 互相提升 ｜ 可旋转 3D")
    if a.copy_to:
        import shutil
        shutil.copyfile(r["path"], a.copy_to)
    man = {
        "version": "3.0",
        "method": "form_grammar + motif_rounds + bidirectional_ai_guidance",
        "base": "v2.9 单一 3D 顶点集 / 单文件页（成果全部回流主产物，B20）",
        "models": len(models), "scrolls": len(pack["scrolls"]),
        "forms": fm["forms"], "critique": fm["critique"],
        "prompt_evolution": fm["prompt_evolution"],
        "bidirectional_proof": fm["bidirectional_proof"],
        "form_dossiers": len(fm["dossiers"]),
        "motif_rounds": [{"round": x["round"], "added": x["added"],
                          "seam": x["seam"]["seam_ratio"],
                          "closed": x["seam"]["closed"],
                          "source": x["source"]}
                         for x in motifs["rounds"]],
        "scroll_seams": {n: {"source": s["original_seam"]["seam_ratio"],
                             "closed": s["seam"]["seam_ratio"]}
                         for n, s in pack["scrolls"].items()},
        "form_provenance": fm["provenance"],
        "motif_provenance": motifs["provenance"],
        "pages": [r],
        "single_variable_ok": all(m["structure"]["shape_unchanged"]
                                  for m in models),
        "offline_ok": r["offline"]["ok"],
        "declaration": ("形制由我参数化原创，AI 只作评议与按我规则重画；"
                        "纹样由程序绘制，AI 图只作单元灵感与收敛意见；"
                        "全部生成推断，非实测非真迹；审美提升不宣称"),
    }
    with open(os.path.join(a.out, "v30.manifest.json"), "w",
              encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    print("page %.2f KB offline=%s | models %d | scrolls %d" %
          (r["bytes"] / 1024, r["offline"]["ok"], len(models),
           len(pack["scrolls"])))
    for x in motifs["rounds"]:
        print("纹饰 round%d +%d seam=%.4f" %
              (x["round"], x["added"], x["seam"]["seam_ratio"]))
    print("形制 8/2/1 → 18 器型 | 双向提升 prompt v2 由我写给 AI |",
          "old sha unchanged", man["single_variable_ok"])


if __name__ == "__main__":
    main()
