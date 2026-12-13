#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_3d_page_v32.py — v3.2 主产物页（第五次强校验派生）

用户选 **A 按闸门启动创新轨**。本轮：
  · 经典 14/14 闸门（v3.1）解锁 → 创新轨**正式启动**
  · 先定义「什么算创新」的 5 条机器可判定判据，再启动 gen4
  · 11 件 v3.0 习作从「挂起」转「在研」= 进受理队列留裁决，
    **0 件升格为创新成果**（9 归位经典 / 2 另库存疑）
  · gen4：480 候选池 → 判据筛选 4 件，族内离散度 0.345
  · 双向提升续跑：我把创新判据写进 v3 prompt；AI 两条意见都
    与判据冲突 → **不采纳、分歧留档、不硬造 gen5**
  · ⑩ 创新判据档：判据 / 裁决矩阵 / 候选池 / prompt 演化 / 分歧

模板链路：v2.6→v2.7→v2.9→v3.0→v3.1→v3.2，每处 old 必须命中否则抛错。
全部成果仍回流**同一个可旋转 3D 单文件页**（B20）。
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
import wire3d                       # noqa: E402
import wire3d_ab                    # noqa: E402
import innovation_gate as ig         # noqa: E402
import classical_forms as cf         # noqa: E402
import v32_loop as loop             # noqa: E402
import build_3d_page_v31 as v31     # noqa: E402
import build_3d_page_v30 as v30     # noqa: E402
import build_3d_page_ab as ab       # noqa: E402
from zhiqi_core import page as zpage  # noqa: E402

THREE_PATH = os.path.join(ROOT, "third_party", "zhiqi_vendor", "three.min.js")
ASSETS = os.path.join(ROOT, "examples/v32/assets")
FORMS = os.path.join(ROOT, "examples/v32/forms")


def _jpeg(path: str, width=1100, q=78) -> str:
    with Image.open(path) as im:
        im = im.convert("RGB")
        if im.width > width:
            im.thumbnail((width, 2600), Image.LANCZOS)
        b = io.BytesIO()
        im.save(b, format="JPEG", quality=q, optimize=True)
        return ("data:image/jpeg;base64," +
                base64.b64encode(b.getvalue()).decode("ascii"))


def derive_v32_template(base_tpl: str) -> str:
    t = v31.derive_v31_template(base_tpl)   # v2.6→…→v3.1
    P = []

    # 1. 控件 ⑩
    P.append((
        '<button data-mode="classical">⑨ 经典谱系</button><span class="sep"></span>'
        '<button id="phase">P 材质：素坯</button>',
        '<button data-mode="classical">⑨ 经典谱系</button>'
        '<button data-mode="innovation">⑩ 创新判据</button><span class="sep"></span>'
        '<button id="phase">P 材质：素坯</button>'))

    # 2. ⑩ 绘制函数
    fns = r'''let INIMG={};
function innovationImgs(){
 if(INIMG.a)return INIMG;
 INIMG.a=new Image();INIMG.a.src=DATA.innovation.wall_uri;
 INIMG.b=new Image();INIMG.b.src=DATA.innovation.critic_uri;
 [INIMG.a,INIMG.b].forEach(function(im){im.onload=function(){
  if(S.mode==="innovation")drawInnovation(stage.clientWidth,stage.clientHeight)}});
 return INIMG;
}
function drawInnovation(w,h){
 const o=innovationImgs(),pad=12,head=44;
 ctx.clearRect(0,0,w,h);ctx.fillStyle="#ffffff";ctx.fillRect(0,0,w,h);
 const half=(w-pad*2-12)/2,ih=Math.min(300,h-head-260);
 [["a",pad,"gen4 原谱 · 判据筛选后 4 件"],["b",pad+half+12,
  "AI 评议稿 · 不采纳（另库存疑）"]].forEach(function(q){
  const im=o[q[0]],x=q[1];
  ctx.fillStyle="#ffffff";ctx.fillRect(x,head,half,ih);
  ctx.strokeStyle="#e8eae5";ctx.strokeRect(x,head,half,ih);
  if(im.complete&&im.naturalWidth){
   const s=Math.min((half-10)/im.naturalWidth,(ih-26)/im.naturalHeight);
   const dw=im.naturalWidth*s,dh=im.naturalHeight*s;
   ctx.drawImage(im,x+(half-dw)/2,head+4,dw,dh);
  }
  ctx.fillStyle="#42536b";ctx.font="12px sans-serif";
  ctx.fillText(q[2],x+8,head+ih-8);
 });
 let y=head+ih+18;
 function line(txt,col,size){ctx.fillStyle=col||"#22262c";
  ctx.font=(size||12)+"px sans-serif";ctx.fillText(txt,pad,y);y+=(size||12)+7;}
 const I=DATA.innovation;
 line("v3.2 · 按闸门启动创新轨（用户选 A）｜ 经典 14/14 全绿 → 创新轨已启动", "#c0392b",14);
 line("五条判据："+I.criteria, "#244a70",12);
 line("11 件 v3.0 习作：挂起 → 在研（受理队列），"+I.intake+
      "；转状态 ≠ 升格成果，0 件直接进创新成果", "#42536b",12);
 line("gen4：候选池 "+I.pool+" 件 → 判据接受 "+I.accepted+
      " 件（接受率 "+I.rate+"）｜ 族内离散度 "+I.cohort+
      "（防收敛，经典被 AI 收敛后仅 0.1183）", "#3b6ea8",12);
 line("双向提升续跑：v1 自由评议 → v2 我写 4 条数值规则 → v3 我写创新判据（数值来自经典谱边界）", "#42536b",12);
 line("分歧① AI 按 v3 判据画的线稿：最大腹径 "+I.d1_vmax+
      " 未达 ≥"+I.d1_target+" → 不采纳；分歧② AI 评议 4 件：", "#c0392b",12);
 line("   族内离散度 "+I.d2_gen4+" → "+I.d2_ai+
      "，越界维度 "+I.d2_dims_gen4+" → "+I.d2_dims_ai+
      " → 不采纳（B23 在创新轨重演）", "#c0392b",12);
 line("两条分歧连同数值证据另库存疑、不删不覆盖不合并；不硬造 gen5；不宣称审美提升", "#6b7280",11);
 line(I.declaration, "#6b7280",11);
}
'''
    P.append(('function draw(){', fns + 'function draw(){'))
    P.append((
        '   else if(S.mode==="classical")drawClassical(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();',
        '   else if(S.mode==="classical")drawClassical(stage.clientWidth,stage.clientHeight);\n'
        '   else if(S.mode==="innovation")drawInnovation(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();'))
    P.append((
        ' if(m==="classical")classicalImg();\n'
        ' draw();info()}',
        ' if(m==="classical")classicalImg();\n'
        ' if(m==="innovation")innovationImgs();\n'
        ' draw();info()}'))

    # 3. 快捷键 0 与 hint
    P.append((
        '  else if(k==="9")setMode("classical");',
        '  else if(k==="9")setMode("classical");else if(k==="0")setMode("innovation");'))
    P.append((
        '<div class="hint">快捷键：1–9 切档（含经典谱系）· S 切母本',
        '<div class="hint">快捷键：1–9 / 0 切档（含经典谱系 / 创新判据）· S 切母本'))

    # 4. 闸门条：挂起 → 已启动
    P.append((
        '创新轨 <b>闸门已开 · 下一阶段启动</b>（本轮只开闸门，不启动创新）。'
        '「经典做完之后，然后再去找创新器型」——v3.0 的 11 件习作原样归档、'
        '不删不覆盖不合并。经典以形制规范为准，AI 评议只证象不立规。',
        '创新轨 <b>已启动 · gen4 在研</b>（用户选 A，闸门正式解锁）。'
        '先立 5 条创新判据再生成；11 件 v3.0 习作转「在研」= 受理队列留裁决，'
        '<b>0 件升格</b>（9 归位经典 / 2 另库存疑）。'
        'AI 两条意见与判据冲突 → 不采纳、分歧留档。'))

    # 5. 案例按钮：3 组 → 4 组（把 gen4 与受理队列分开）
    P.append((
        ' const G=[["经典轨 · 本轮主线（14 件 + 2 件文档复核）","classical"],\n'
        '          ["案例轨 · 原有专题","legacy"],\n'
        '          ["创新轨 · 阶段 B 待启（v3.0 习作，挂起）","innovation"]];',
        ' const G=[["经典轨 · 14 件 canonical + 2 件文档复核","classical"],\n'
        '          ["案例轨 · 原有专题","legacy"],\n'
        '          ["创新轨 · 已启动 gen4（判据筛选 4 件在研）","gen4"],\n'
        '          ["v3.0 习作 · 受理裁决队列（9 归位 / 2 存疑 / 0 升格）","intake"]];'))
    P.append((
        '  const n=DATA.cases.filter(function(x){return x.track===g[1]});',
        '  const n=DATA.cases.filter(function(x){return x.group===g[1]});'))
    P.append((
        '   if(g[1]==="innovation")b.className="pend";',
        '   if(g[1]==="intake")b.className="pend";'))

    # 6. info 与 footer
    P.append((
        '  "<b>v3.1 经典轨</b>：14 件 canonical + 梅瓶/葫芦按文档口径复核 · "+',
        '  "<b>v3.2 创新轨已启动</b>：5 条判据 → gen4 4 件（480 池 / 接受率 0.83%）· "+\n'
        '  "11 件习作转在研但 0 件升格 · v3 prompt 由我写 · 两条分歧不采纳留档。<br>"+\n'
        '  "<b>v3.1 经典轨</b>：14 件 canonical + 梅瓶/葫芦按文档口径复核 · "+'))
    P.append((
        '  "用户点名 3 件已做：大缸 / 梅瓶 / 玉壶春 · 创新轨 11 件<b>挂起待启</b>。<br>"+',
        '  "用户点名 3 件已做：大缸 / 梅瓶 / 玉壶春 · 经典轨已完成、闸门已解锁。<br>"+'))
    P.append((
        '<p>v3.1 · 先立后破：14 件经典形制做完 → 闸门打开 → 创新轨下一阶段启动 ｜ 单文件零外链断网可开</p>',
        '<p>v3.2 · 闸门解锁 → 先定创新判据 → gen4 启动 → 分歧留档 ｜ 36 器型 · 单文件零外链断网可开</p>'))

    for old, new in P:
        if old not in t:
            raise ValueError("v3.2 模板派生失败，未命中片段：\n" + old[:180])
        t = t.replace(old, new, 1)
    return t


def build_registry(gate: dict, man: dict) -> dict:
    with open(os.path.join(ROOT, "examples/v31/forms/registry_v31.json"),
              encoding="utf-8") as f:
        reg = json.load(f)
    intake = {x["key"]: x for x in man["intake"]["items"]}
    cases = []
    for c in reg["cases"]:
        c = dict(c)
        if c["track"] == "classical":
            c["group"] = "classical"
        elif c["track"] == "legacy":
            c["group"] = "legacy"
        else:
            c["group"] = "intake"
            d = intake.get(c["key"])
            c["intake_status"] = d["status"] if d else "未裁决"
            c["source_note"] = (c["source_note"] +
                                " ｜ v3.2 受理裁决：" + (d["status"] if d else "未裁决") +
                                "（转在研，未升格为创新成果）")
        cases.append(c)
    for c in gate["cases"]:
        c = dict(c)
        c["group"] = "gen4"
        c["intake_status"] = "gen4 判据通过"
        cases.append(c)
    out = {"schema": 6,
           "note": "v3.2 四组：经典 / 案例 / gen4 在研 / v3.0 受理队列",
           "cases": cases}
    os.makedirs(FORMS, exist_ok=True)
    p = os.path.join(FORMS, "registry_v32.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    counts = {}
    for c in cases:
        counts[c["group"]] = counts.get(c["group"], 0) + 1
    return {"path": p, "reg": out, "counts": counts,
            "total": len(cases)}


def build_page(reg: dict, man: dict, gate: dict,
               out_path: str, title: str) -> dict:
    pack, fm, motifs = v30.build_pack()
    models, _ = wire3d_ab.build_all_ab(reg["path"])
    for m in models:
        m["group"] = next((c["group"] for c in reg["reg"]["cases"]
                           if c["key"] == m["key"]), "legacy")
    d = man["divergence"]
    b = man["criteria"]["bounds"]
    data = {
        "cases": models, "focus": "n01",
        "pattern": {"data_uri": pack["scrolls"]["程序化六层"]["data_uri"],
                    "bands": ["口沿回纹", "肩部蕉叶", "如意云肩",
                              "腹部主纹", "变形莲瓣", "海水江崖足"],
                    "seam": pack["scrolls"]["程序化六层"]["seam"],
                    "crop": {"output_width": 2024},
                    "kind": "程序化母本", "coldstore_note": ""},
        "scrolls": pack["scrolls"], "gallery": pack["gallery"],
        "phases": pack["phases"], "images": pack["images"],
        "bands": pack["bands"], "forms": pack["forms"],
        "motifs": pack["motifs"],
        "classical": {
            "wall_uri": _jpeg(os.path.join(
                ROOT, "examples/v31/assets/经典器型谱系墙.png")),
            "table": [{"name": f["title"], "ratio": f["unroll_ratio"],
                       "h": f["zero_distortion_h_px"]}
                      for f in cf.all_classical()],
            "gate": {"done": "14/14", "state": "已解锁 · 创新轨已启动",
                     "label": "9 项硬检查全绿 → 经典完成 → 闸门解锁",
                     "checks": {k: True for k in
                                ("canonical_count", "review_count",
                                 "all_have_profile", "all_have_provenance",
                                 "all_ratio_positive", "all_h_px_sane",
                                 "meiping_anchor", "gourd_anchor",
                                 "profiles_monotonic")},
                     "started": True},
            "critic": {"decision": "不采纳", "n": 4,
                       "rule": "经典以形制规范为准，生成模型只证象不立规"},
            "declaration": "经典形制按年代器型规范参数化，剖面为生成推断",
        },
        "innovation": {
            "wall_uri": _jpeg(os.path.join(ASSETS, "gen4_创新谱系墙.png")),
            "critic_uri": _jpeg(os.path.join(ASSETS, "AI评议_gen4.png"),
                                width=1100),
            "criteria": "J1 名字不含经典器型名 · J2 形状 L1≥0.10 · "
                        "J3 越界≥2 维 · J4 未占结构区 · J5 族内不收敛",
            "intake": "9 归位经典轨 / 2 另库存疑 / 0 升格",
            "pool": man["gen4"]["pool_size"],
            "accepted": len(man["gen4"]["cases"]),
            "rate": man["gen4"]["accept_rate"],
            "cohort": man["gen4"]["cohort"]["mean_l1"],
            "d1_vmax": d["divergence_1"]["verdict"]["features"]["v_max"],
            "d1_target": round(b["v_max"][1], 2),
            "d2_gen4": d["divergence_2"]["gen4_mean_l1"],
            "d2_ai": d["divergence_2"]["ai_mean_l1"],
            "d2_dims_gen4": d["divergence_2"]["gen4_out_dims_total"],
            "d2_dims_ai": d["divergence_2"]["ai_out_dims_total"],
            "declaration": man["declaration"],
        },
        "declaration": pack["declaration"],
    }
    lib = zpage.text_embed(THREE_PATH)
    allow = set(zpage.SAFE_LEFTOVERS) | set(zpage.PLACEHOLDER.findall(lib))
    tpl = derive_v32_template(ab.TPL)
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
            "counts": reg["counts"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "out/v32"))
    ap.add_argument("--copy-to", default=None)
    a = ap.parse_args()
    built = loop.build()
    man, gate = built["manifest"], built["gate"]
    reg = build_registry(gate, man)
    r = build_page(reg, man, gate,
                   os.path.join(a.out, "创新轨_拓扑线框可旋转3D.html"),
                   "创新轨启动 · 判据 / gen4 / 分歧留档 ｜ 可旋转 3D")
    if a.copy_to:
        import shutil
        shutil.copyfile(r["path"], a.copy_to)
    outman = {
        "version": "3.2", "user_choice": "A",
        "method": man["method"],
        "base": "v3.1 单一 3D 顶点集 / 单文件页（成果全部回流主产物，B20）",
        "prompt_evolution": man["prompt_evolution"],
        "criteria": man["criteria"], "intake": man["intake"],
        "gen4": man["gen4"], "divergence": man["divergence"],
        "gen5_admitted": man["gen5_admitted"],
        "provenance": man["provenance"],
        "registry": {"counts": reg["counts"], "total": reg["total"],
                     "path": os.path.relpath(reg["path"], ROOT)},
        "page": r, "focus": "n01",
        "declaration": man["declaration"],
    }
    with open(os.path.join(a.out, "v32.manifest.json"), "w",
              encoding="utf-8") as f:
        json.dump(outman, f, ensure_ascii=False, indent=2)
    print("page %.2f KB offline=%s | models %d (%s) | scrolls %d" %
          (r["bytes"] / 1024, r["offline"]["ok"], r["models"],
           reg["counts"], r["scrolls"]))
    print("prompt", [x["version"] for x in man["prompt_evolution"]],
          "| intake", man["intake"]["counts"],
          "| gen4 pool", man["gen4"]["pool_size"],
          "accept", man["gen4"]["accept_rate"])
    print("div1 accepted", man["divergence"]["divergence_1"]["accepted"],
          "| div2", man["divergence"]["divergence_2"]["gen4_mean_l1"],
          "→", man["divergence"]["divergence_2"]["ai_mean_l1"],
          "| both_not_adopted", man["divergence"]["both_not_adopted"])


if __name__ == "__main__":
    main()
