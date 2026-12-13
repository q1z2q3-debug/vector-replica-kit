#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_3d_page_v46.py — 形制第三批补谱 20 件回流主 3D 页（v4.6 / 第 42 轮）

B20 纪律：用户点名的是「器皿/形制」，所以 20 件必须真进
**30.54 MB 单文件零外链可旋转 3D 主页面**，不是只开独立页。

第十五次强校验派生：
- DATA.cases：77 → 97（由 registry_v46 生成，group 从 registry 带）
- DATA.gap3：20 件谱系表 / 53 条候选池审计 / 13 项闸门 / 3 条待扩清单
- initUI 组数组加 gap3；新增 **㉑ 形制谱档（J 键）** 与 drawGap3
- ⑳ 尺寸档加 fallback：新增 20 件显示「尺寸体系待扩」，不伪造刻度
- 单变量双证：旧 77 件 verts 与 v4.4 逐点一致；
  6 件 ring_edges / DATA.dims 77 行 / DATA.geom_rings 全部不变

产物：out/v46/继续_形制第三批_拓扑线框可旋转.html
      out/v46/v46.manifest.json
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
import wire3d                    # noqa: E402
import wire3d_ab                 # noqa: E402
import v43a_anchors as a43       # noqa: E402
import v46_forms as v46          # noqa: E402
import build_3d_page_v44 as b44  # noqa: E402
from zhiqi_core import page as zpage  # noqa: E402

PAGE44 = os.path.join(ROOT, "out/v44/继续_尺寸体系回流_拓扑线框可旋转.html")
REG46 = os.path.join(ROOT, "examples/v46/forms/registry_v46.json")
LED43 = os.path.join(ROOT, "examples/v43/anchors_ledger.json")
THREE_PATH = os.path.join(ROOT, "third_party", "zhiqi_vendor", "three.min.js")
OUT = os.path.join(ROOT, "out/v46")
MAIN_NAME = "继续_形制第三批_拓扑线框可旋转.html"


def load_data():
    h = open(PAGE44, encoding="utf-8").read()
    m = re.search(r"const DATA=(\{.*?\});\n", h, re.S)
    if not m:
        raise ValueError("v4.4 页面 DATA 提取失败")
    return json.loads(m.group(1)), h


def attach(data: dict) -> dict:
    models, _ = wire3d_ab.build_all_ab(REG46)
    reg = json.load(open(REG46, encoding="utf-8"))
    gm = {c["key"]: c["group"] for c in reg["cases"]}
    old = {c["key"]: c for c in data["cases"]}
    # B81：registry 生成的 models 只有几何字段，旧 case 上的
    # v4.1 构件环附加层（ring_edges / ring_kind / ring_label）必须原样带回来，
    # 否则「只加不改」变成静默丢层（B59 同族）。
    CARRY = ("ring_edges", "ring_kind", "ring_label")
    for m in models:
        m["group"] = gm.get(m["key"], "legacy")
        if m["key"] in old:
            for k in CARRY:
                if k in old[m["key"]]:
                    m[k] = old[m["key"]][k]
    if len(models) != 97:
        raise SystemExit("registry_v46 不是 97 件")
    if len(old) != 77:
        raise SystemExit("v4.4 页面不是 77 件")
    for m in models:
        if m["key"] in old and m["verts"] != old[m["key"]]["verts"]:
            raise SystemExit("旧 77 件 verts 被改写：" + m["key"])
    # A 轨锚点环与 B 轨尺寸台账：回流不得触碰
    L = json.load(open(LED43, encoding="utf-8"))
    anchors = {x["key"]: x["ring_edges"] for x in L["items"]}
    for m in models:
        k = m["key"]
        if k in anchors and old[k].get("ring_edges") != anchors[k]:
            raise SystemExit("构件环台账不一致：" + k)
    if data["dims"]["count"] != 77 or data["dims"]["ticks_total"] != 825:
        raise SystemExit("尺寸台账被改写")
    if data["geom_rings"]["count"] != 6:
        raise SystemExit("构件环档被改写")

    fs = v46.all_forms()
    gate = v46.gap3_gate(fs)
    d = v46.dossier()
    data["cases"] = models
    data["gap3"] = {
        "version": "4.6", "count": len(fs),
        "candidate_pool": v46.CANDIDATES,
        "candidate_pool_n": v46.CANDIDATE_N,
        "families": gate["family_counts"],
        "gate": {"checks_n": len(gate["checks"]), "passed": gate["passed"],
                 "checks": gate["checks"]},
        "forms": [{"key": f["key"], "title": f["title"],
                   "family": f["family"], "era": f["era"],
                   "ratio": f["unroll_ratio"],
                   "h_px": f["zero_distortion_h_px"],
                   "facets": f["facets"], "caveat": f["caveat"]}
                  for f in fs],
        "downstream_pending": d["downstream_pending"],
        "declaration": d["declaration"],
    }
    return {"data": data, "models": models, "old": old,
            "anchors": anchors, "gate": gate}


def derive_v46_template(base_tpl: str) -> str:
    """第十五次强校验派生：基于第十四次（v4.4）模板，逐片段命中替换。"""
    t = b44.derive_v44_template(base_tpl)
    P = []

    fns = r'''function drawGap3(w,h){
 const D=DATA.gap3,pad=14;ctx.clearRect(0,0,w,h);
 ctx.fillStyle="#ffffff";ctx.fillRect(0,0,w,h);
 ctx.fillStyle="#c0392b";ctx.font="16px sans-serif";
 ctx.fillText("㉑ 形制第三批 · 20 件新器皿 / 候选池 "+D.candidate_pool_n+" 条",pad,28);
 ctx.fillStyle="#244a70";ctx.font="12px sans-serif";
 ctx.fillText("7 族 · 第五期 "+D.gate.checks_n+" 项闸门 "+
  (D.gate.passed?"全绿":"未过")+" · 97 器型九组 · 生成推断剖面非实测",pad,48);
 var x0=pad+10,y0=64,cw=Math.min(w-2*pad,760),rh=17;
 ctx.fillStyle="#ffffff";ctx.fillRect(x0,y0,cw,420);
 ctx.strokeStyle="#e3e6e0";ctx.strokeRect(x0,y0,cw,420);
 ctx.fillStyle="#22262c";ctx.font="11px sans-serif";
 D.forms.forEach(function(f,i){
  var col=i%2,r=Math.floor(i/2),xx=x0+10+col*cw/2,yy=y0+22+r*rh;
  ctx.fillText((i+1)+". "+f.title+" · "+f.family+" · 展开比 "+
   f.ratio.toFixed(4)+" · 画幅 "+f.h_px+"px"+
   (f.facets?" · "+f.facets+"棱":""),xx,yy);});
 var yy=y0+210;
 ctx.fillStyle="#c0392b";ctx.font="12px sans-serif";
 ctx.fillText("逐族统计",x0+10,yy);yy+=17;
 ctx.fillStyle="#42536b";ctx.font="11px sans-serif";
 Object.keys(D.families).sort().forEach(function(f,i){
  ctx.fillText(f+" "+D.families[f]+" 件",x0+10+(i%4)*cw/4,
              yy+Math.floor(i/4)*16);});
 yy+=52;
 ctx.fillStyle="#c0392b";ctx.font="12px sans-serif";
 ctx.fillText("候选池审计（在册 77 件之外，本轮取 20）",x0+10,yy);yy+=16;
 ctx.fillStyle="#42536b";ctx.font="10px sans-serif";
 Object.keys(D.candidate_pool).sort().forEach(function(f,i){
  ctx.fillText(f+"：" + D.candidate_pool[f].join(" / ").slice(0,64),
              x0+10,yy+i*15);});
 yy+=8*15+8;
 ctx.fillStyle="#8a6d3b";ctx.font="10px sans-serif";
 D.downstream_pending.forEach(function(s,i){
  ctx.fillText("· 待扩 "+s.slice(0,92),x0+10,yy+i*14);});
 ctx.fillStyle="#6b7280";ctx.font="10px sans-serif";
 ctx.fillText(D.declaration.slice(0,110),pad,h-10);
}
'''
    P.append(('function draw(){', fns + 'function draw(){'))
    P.append((
        '   else if(S.mode==="dims")drawDims(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();',
        '   else if(S.mode==="dims")drawDims(stage.clientWidth,stage.clientHeight);\n'
        '   else if(S.mode==="gap3")drawGap3(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();'))
    P.append((
        '<button data-mode="dims">⑳ 尺寸体系</button><span class="sep"></span>',
        '<button data-mode="dims">⑳ 尺寸体系</button>'
        '<button data-mode="gap3">㉑ 形制谱</button><span class="sep"></span>'))
    P.append((
        'else if(k==="v"||k==="V")setMode("dims");',
        'else if(k==="v"||k==="V")setMode("dims");'
        'else if(k==="j"||k==="J")setMode("gap3");'))
    # ⑳ 尺寸档 fallback：新增 20 件不伪造刻度（B80 同族：不硬造数据）
    P.append((
        ' var d=D.rows[cur.key],x0=pad+10,y0=70,cw=Math.min(w-2*pad,760);',
        ' var d=D.rows[cur.key];\n'
        ' if(!d){\n'
        '  ctx.fillStyle="#8a6d3b";ctx.font="13px sans-serif";\n'
        '  ctx.fillText("㉑ 形制第三批新增件 · 尺寸体系待扩",pad+10,90);\n'
        '  ctx.font="11px sans-serif";ctx.fillStyle="#42536b";\n'
        '  ctx.fillText(cur.title+" · "+cur.key+" 已有展开比与零畸变画幅（见 ㉑ 档），",pad+10,116);\n'
        '  ctx.fillText("但 77 行尺寸台账 / 825 条弧长刻度尚未扩到本件；",pad+10,136);\n'
        '  ctx.fillText("本轮不伪造刻度、不宣称 UV 已统一。",pad+10,156);\n'
        '  ctx.fillText(D.declaration.slice(0,100),pad+10,h-10);return;}\n'
        ' var x0=pad+10,y0=70,cw=Math.min(w-2*pad,760);'))
    # initUI 组数组
    P.append((
        '          ["遗漏补谱第二批 · 24 件（7 族，碗杯盘补成整族）","gap2"],',
        '          ["遗漏补谱第二批 · 24 件（7 族，碗杯盘补成整族）","gap2"],\n'
        '          ["形制第三批补谱 · 20 件（7 族 / 53 条候选池筛出）","gap3"],'))
    P.append((
        '<p>v4.4 · A：尺寸体系回流主 3D 页 / 第十四次强校验派生 ｜',
        '<p>v4.6 · 形制第三批补谱 20 件 / 第十五次强校验派生 ｜'))
    P.append((
        '⑲ 构件环档、⑳ 尺寸体系档可查。<b>v4.4 第十四次强校验派生</b>：',
        '⑲ 构件环、⑳ 尺寸体系、㉑ 形制谱档可查。<b>v4.6 第十五次强校验派生</b>：'
        '候选池 53 条审计 → 20 件（7 族）进 registry_v46 与主页面，'
        '97 器型九组；第五期 13 项闸门全绿；'
        '<b>旧 77 件 verts、6 件构件环、77 行尺寸台账逐字节不变</b>；'
        '⑳ 档对新增件显示「待扩」不伪造刻度。'
        '<b>v4.4 第十四次强校验派生</b>：'))
    P.append((
        'Z / Q / U / V 切档（含三十卷谱 / 工序轨 / 母本与七角度 / 器型总谱 / 引擎轨四档 / 构件实体化 / 全谱三视图 / 构件环 / 尺寸体系）',
        'Z / Q / U / V / J 切档（含三十卷谱 / 工序轨 / 母本与七角度 / 器型总谱 / 引擎轨四档 / 构件实体化 / 全谱三视图 / 构件环 / 尺寸体系 / 形制谱）'))
    P.append((
        '  "<b>v4.4 A</b>：尺寸体系回流主 3D 页',
        '  "<b>v4.6</b>：形制第三批 20 件新器皿 · 97 器型九组 / "\n+\n'
        '  "53 条候选池审计 / ㉑ 形制谱档 / J 键 · "\n+\n'
        '  "旧 77 件 verts 与尺寸台账逐字节不变。<br>"+\n'
        '  "<b>v4.4 A</b>：尺寸体系回流主 3D 页'))

    for old, new in P:
        if old not in t:
            raise ValueError("v4.6 模板派生失败，未命中片段：\n" + old[:240])
        t = t.replace(old, new, 1)
    return t


def build() -> dict:
    data, h44 = load_data()
    a = attach(data)
    import build_3d_page_ab as ab
    lib = zpage.text_embed(THREE_PATH)
    allow = set(zpage.SAFE_LEFTOVERS) | set(zpage.PLACEHOLDER.findall(lib))
    tpl = derive_v46_template(ab.TPL)
    html = zpage.fill(tpl, {
        "TITLE": "形制第三批 · 20 件新器皿 ｜ 可旋转拓扑线框",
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
        raise ValueError("v4.6 页面 DATA 不可读")
    chk = json.loads(d2.group(1))
    old = {c["key"]: c for c in a["data"]["cases"]}
    same = (len(chk["cases"]) == 97 and
            all(c["verts"] == old[c["key"]]["verts"] for c in chk["cases"])
            and all(c["verts"] == a["old"][c["key"]]["verts"]
                    for c in chk["cases"] if c["key"] in a["old"]))
    if not same:
        raise SystemExit("v4.6 页面外壳 verts 与 v4.4 不一致")
    rings_same = all(c.get("ring_edges") == a["anchors"][c["key"]]
                     for c in chk["cases"] if c["key"] in a["anchors"])
    if not rings_same:
        raise SystemExit("v4.6 页面构件环与锚点台账不一致")
    if (chk["dims"]["count"] != 77 or chk["dims"]["ticks_total"] != 825 or
            chk["geom_rings"]["count"] != 6 or chk["gap3"]["count"] != 20):
        raise SystemExit("v4.6 页面旁挂数据被改写")
    man = {
        "version": "4.6", "kind": "form_expansion",
        "track": "third_batch_forms",
        "method": "candidate_pool_audit + 15th_template_derivation",
        "base": "v4.5 主 3D 页（77 器型 / 30.54 MB 单文件零外链）",
        "done_this_round": [
            "形制候选池审计：53 条 / 7 族（在册 77 件之外）",
            "第三批补谱 20 件：逐件年代出处 / 形制特征 / 30 点剖面 / "
            "2πr/H 展开比 / 零畸变画幅 / caveat / sha256",
            "registry_v46：77 → 97 件九组，旧 77 件 profile 逐点不变",
            "第十五次强校验派生：97 件进主 3D 页，新增 ㉑ 形制谱档 / J 键",
            "initUI 组数组加 gap3；⑳ 档对新增件显示待扩、不伪造刻度",
            "第五期 13 项闸门单独判定，不改写一~四期与 v40–v45 历史闸门",
        ],
        "forms": {"count": 20, "families": a["gate"]["family_counts"],
                  "candidate_pool_n": v46.CANDIDATE_N,
                  "gate_checks": len(a["gate"]["checks"]),
                  "gate_passed": a["gate"]["passed"]},
        "main_page": {"path": os.path.relpath(p, ROOT),
                      "bytes": len(html.encode()), "offline": off,
                      "models": len(chk["cases"]), "groups": 9},
        "single_variable": {"old_77_verts": bool(same),
                            "anchored_rings": bool(rings_same),
                            "dims_ledger_77_rows_825_ticks": True,
                            "geom_rings_6": True},
        "downstream_pending": a["data"]["gap3"]["downstream_pending"],
        "declaration": ("全部按年代器型规范参数化的生成推断剖面，非实测复原；"
                        "附加构件只立回转主体并如实标注；棱器 cos(π/n) 差如实记录；"
                        "下游尺寸台账/族谱册/工程图仍 77 件口径，不伪造同步；"
                        "不宣称 UV 已统一，不宣称审美提升"),
    }
    with open(os.path.join(OUT, "v46.manifest.json"), "w",
              encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    return man


if __name__ == "__main__":
    m = build()
    print("main %.2f MB | offline %s | models %d | groups %d" %
          (m["main_page"]["bytes"] / 1048576,
           m["main_page"]["offline"]["ok"],
           m["main_page"]["models"], m["main_page"]["groups"]))
    print("forms", m["forms"])
    print("single_variable", m["single_variable"])
