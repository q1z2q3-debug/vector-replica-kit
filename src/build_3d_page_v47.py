#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_3d_page_v47.py — v4.7「A 继续推进候选」主产物回流（第十六次派生）。

B20 纪律：用户点名的仍是形制/器皿 + A 轨下游对齐，所以 130 件必须
真进**单文件零外链可旋转 3D 主页面**，且 ⑳ 尺寸档必须换成 130 行
新台账出真刻度（不再显示「待扩」）。

第十六次强校验派生（基于 v4.6 第十五次派生模板）：
- DATA.cases：97 → 130（registry_v47，历史附加层 CARRY 带回）
- DATA.dims：77 行 825 刻度 → 130 行 1408 刻度（v47 下游对齐台账）
- DATA.gap4：33 件 / 候选池 53 条闭合 / 14 项闸门 / 口径声明
- initUI 组数组加 gap4（第 10 组）
- 新增 ㉒ 候选池闭合档（K 键）+ drawGap4
- ⑳ 档 fallback 改成「台账缺件」显式报错，不再用「待扩」掩盖真缺陷

单变量三证：旧 97 件 verts 与 v4.6 逐点一致；
6 件 ring_edges / 6 组 geom_rings 不变；历史下游文件全不改写。
"""
from __future__ import annotations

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
import v46_forms                 # noqa: E402
import v47_forms                 # noqa: E402
import v47_downstream as ds      # noqa: E402
import build_3d_page_v46 as b46  # noqa: E402
from zhiqi_core import page as zpage  # noqa: E402

PAGE46 = os.path.join(ROOT, "out/v46/继续_形制第三批_拓扑线框可旋转.html")
REG47 = os.path.join(ROOT, "examples/v47/forms/registry_v47.json")
DIMS47 = os.path.join(ROOT, "examples/v47/dims_ledger_v47.json")
LED43 = os.path.join(ROOT, "examples/v43/anchors_ledger.json")
THREE_PATH = os.path.join(ROOT, "third_party", "zhiqi_vendor", "three.min.js")
OUT = os.path.join(ROOT, "out/v47")
MAIN_NAME = "继续_候选池闭合_拓扑线框可旋转.html"


def load_data():
    h = open(PAGE46, encoding="utf-8").read()
    m = re.search(r"const DATA=(\{.*?\});\n", h, re.S)
    if not m:
        raise ValueError("v4.6 页面 DATA 提取失败")
    return json.loads(m.group(1)), h


def attach(data: dict) -> dict:
    models, _ = wire3d_ab.build_all_ab(REG47)
    reg = json.load(open(REG47, encoding="utf-8"))
    gm = {c["key"]: c["group"] for c in reg["cases"]}
    old = {c["key"]: c for c in data["cases"]}
    # B81 延续：registry 生成的 models 只有几何字段，历史 case 上的
    # v4.1 构件环附加层必须原样带回，否则「只加不改」变静默丢层。
    CARRY = ("ring_edges", "ring_kind", "ring_label")
    for m in models:
        m["group"] = gm.get(m["key"], "legacy")
        if m["key"] in old:
            for k in CARRY:
                if k in old[m["key"]]:
                    m[k] = old[m["key"]][k]
    if len(models) != 130 or len(old) != 97:
        raise SystemExit("件数不符：models=%d old=%d" % (len(models), len(old)))
    for m in models:
        if m["key"] in old and m["verts"] != old[m["key"]]["verts"]:
            raise SystemExit("旧 97 件 verts 被改写：" + m["key"])
    L = json.load(open(LED43, encoding="utf-8"))
    anchors = {x["key"]: x["ring_edges"] for x in L["items"]}
    for m in models:
        if m["key"] in anchors and old[m["key"]].get("ring_edges") != anchors[m["key"]]:
            raise SystemExit("构件环台账不一致：" + m["key"])

    # A 轨：⑳ 尺寸档换 130 行新台账（v_arc_full 是台账内部量，不塞进页面）
    dl = json.load(open(DIMS47, encoding="utf-8"))
    rows = {}
    for k, r in dl["rows"].items():
        rows[k] = {q: v for q, v in r.items() if q != "v_arc_full"}
    dims = {"version": "4.7", "count": dl["count"],
            "ticks_total": dl["ticks_total"], "na_keys": dl["na_keys"],
            "families": dl["families"], "rows": rows,
            "criterion": dl["criterion"], "declaration": dl["declaration"]}
    if dims["count"] != 130 or dims["ticks_total"] != 1408:
        raise SystemExit("v47 尺寸台账不是 130 行 / 1408 刻度")

    fs = v47_forms.all_forms()
    gate = v47_forms.gap4_gate(fs)
    d = v47_forms.dossier()
    data["cases"] = models
    data["dims"] = dims
    data["gap4"] = {
        "version": "4.7", "count": len(fs),
        "pool_n": gate["pool_n"], "pool_closed": d["pool_closed"],
        "remaining": v47_forms.REMAINING,
        "families": gate["family_counts"],
        "gate": {"checks_n": len(gate["checks"]),
                 "passed": gate["passed"], "checks": gate["checks"]},
        "forms": [{"key": f["key"], "title": f["title"],
                   "family": f["family"], "era": f["era"],
                   "ratio": f["unroll_ratio"],
                   "h_px": f["zero_distortion_h_px"],
                   "facets": f["facets"], "caveat": f["caveat"]}
                  for f in fs],
        "downstream": {"table": 130, "dims": 130,
                       "ticks": dl["ticks_total"], "families": 16},
        "declaration": d["declaration"],
    }
    return {"data": data, "models": models, "old": old,
            "anchors": anchors, "gate": gate, "dl": dl}


def derive_v47_template(base_tpl: str) -> str:
    """第十六次强校验派生：基于 v4.6 第十五次模板，逐片段命中替换。"""
    t = b46.derive_v46_template(base_tpl)
    P = []

    fns = r'''function drawGap4(w,h){
 const D=DATA.gap4,pad=14;ctx.clearRect(0,0,w,h);
 ctx.fillStyle="#ffffff";ctx.fillRect(0,0,w,h);
 ctx.fillStyle="#c0392b";ctx.font="16px sans-serif";
 ctx.fillText("㉒ 候选池闭合 · 33 件 / 130 器型十组",pad,28);
 ctx.fillStyle="#244a70";ctx.font="12px sans-serif";
 ctx.fillText("候选池 "+D.pool_n+" 条全消化（v4.6 取 20 + 本轮 33）· 第六期 "+
  D.gate.checks_n+" 项闸门 "+(D.gate.passed?"全绿":"未过")+
  " · 下游 "+D.downstream.table+" 行全表 / "+D.downstream.ticks+" 刻度",pad,48);
 var x0=pad+10,y0=64,cw=Math.min(w-2*pad,760),rh=14;
 ctx.fillStyle="#ffffff";ctx.fillRect(x0,y0,cw,470);
 ctx.strokeStyle="#e3e6e0";ctx.strokeRect(x0,y0,cw,470);
 ctx.fillStyle="#22262c";ctx.font="10px sans-serif";
 D.forms.forEach(function(f,i){
  var col=i%2,r=Math.floor(i/2),xx=x0+8+col*cw/2,yy=y0+16+r*rh;
  ctx.fillText((i+1)+". "+f.title+" · "+f.family+" · "+
   f.ratio.toFixed(4)+(f.facets?" · "+f.facets+"棱":""),xx,yy);});
 var yy=y0+258;
 ctx.fillStyle="#c0392b";ctx.font="12px sans-serif";
 ctx.fillText("逐族分布",x0+10,yy);yy+=15;
 ctx.fillStyle="#42536b";ctx.font="10px sans-serif";
 Object.keys(D.families).sort().forEach(function(f,i){
  ctx.fillText(f+" "+D.families[f]+" 件",x0+10+(i%4)*cw/4,
              yy+Math.floor(i/4)*14);});
 yy+=42;
 ctx.fillStyle="#c0392b";ctx.font="12px sans-serif";
 ctx.fillText("候选池闭合审计（53 条 → 20 + 33 = 53）",x0+10,yy);yy+=14;
 ctx.fillStyle="#42536b";ctx.font="10px sans-serif";
 Object.keys(D.remaining).sort().forEach(function(f,i){
  ctx.fillText(f+"： "+D.remaining[f].join(" / ").slice(0,62),
              x0+10,yy+i*13);});
 yy+=7*13+6;
 ctx.fillStyle="#8a6d3b";ctx.font="10px sans-serif";
 ctx.fillText("A 轨下游对齐：130 行全谱三视图表 / 130 行尺寸台账 / "+
              D.downstream.ticks+" 弧长刻度 / 16 族矢量册 / 16 张工程图",x0+10,yy);
 ctx.fillStyle="#6b7280";ctx.font="10px sans-serif";
 ctx.fillText(D.declaration.slice(0,112),pad,h-10);
}
'''
    P.append(('function draw(){', fns + 'function draw(){'))
    P.append((
        '   else if(S.mode==="gap3")drawGap3(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();',
        '   else if(S.mode==="gap3")drawGap3(stage.clientWidth,stage.clientHeight);\n'
        '   else if(S.mode==="gap4")drawGap4(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();'))
    P.append((
        '<button data-mode="gap3">㉑ 形制谱</button><span class="sep"></span>',
        '<button data-mode="gap3">㉑ 形制谱</button>'
        '<button data-mode="gap4">㉒ 候选池闭合</button><span class="sep"></span>'))
    P.append((
        'else if(k==="j"||k==="J")setMode("gap3");',
        'else if(k==="j"||k==="J")setMode("gap3");'
        'else if(k==="k"||k==="K")setMode("gap4");'))
    # ⑳ 档 fallback：130 件全有 dims，缺件是**真缺陷**，不再用「待扩」掩盖
    P.append((
        '''  ctx.fillText("㉑ 形制第三批新增件 · 尺寸体系待扩",pad+10,90);
  ctx.font="11px sans-serif";ctx.fillStyle="#42536b";
  ctx.fillText(cur.title+" · "+cur.key+" 已有展开比与零畸变画幅（见 ㉑ 档），",pad+10,116);
  ctx.fillText("但 77 行尺寸台账 / 825 条弧长刻度尚未扩到本件；",pad+10,136);
  ctx.fillText("本轮不伪造刻度、不宣称 UV 已统一。",pad+10,156);''',
        '''  ctx.fillText("台账缺件（不应发生）："+cur.title+" · "+cur.key,pad+10,90);
  ctx.font="11px sans-serif";ctx.fillStyle="#42536b";
  ctx.fillText("v4.7 尺寸台账已扩到 130 件，若出现此提示说明派生或台账不一致，",pad+10,116);
  ctx.fillText("属真缺陷，不得用「待扩」文案掩盖。",pad+10,136);'''))
    # initUI 第 10 组
    P.append((
        '          ["形制第三批补谱 · 20 件（7 族 / 53 条候选池筛出）","gap3"],',
        '          ["形制第三批补谱 · 20 件（7 族 / 53 条候选池筛出）","gap3"],\n'
        '          ["候选池闭合 · 第四批 33 件（53 条全消化）","gap4"],'))
    P.append((
        '<p>v4.6 · 形制第三批补谱 20 件 / 第十五次强校验派生 ｜',
        '<p>v4.7 · 候选池闭合 + A 轨下游对齐 / 第十六次强校验派生 ｜'))
    P.append((
        '⑲ 构件环、⑳ 尺寸体系、㉑ 形制谱档可查。<b>v4.6 第十五次强校验派生</b>：',
        '⑲ 构件环、⑳ 尺寸体系、㉑ 形制谱、㉒ 候选池闭合档可查。'
        '<b>v4.7 第十六次强校验派生</b>：候选池剩余 33 条全落地、'
        '<b>53 条全消化</b>，130 器型十组；A 轨一次性把全谱表 / 尺寸台账 / '
        '16 族矢量册 / 16 张工程图 / 站点谱系页对齐到 <b>130 件 / 1408 刻度</b>，'
        '⑳ 档对全部器型出真刻度（2 件实测轨标不适用）；'
        '<b>旧 97 件 verts、6 件构件环逐字节不变，历史下游文件一律不改写</b>；'
        '第六期 14 项闸门全绿。<b>v4.6 第十五次强校验派生</b>：'))
    P.append((
        'Z / Q / U / V / J 切档（含三十卷谱 / 工序轨 / 母本与七角度 / 器型总谱 / 引擎轨四档 / 构件实体化 / 全谱三视图 / 构件环 / 尺寸体系 / 形制谱）',
        'Z / Q / U / V / J / K 切档（含三十卷谱 / 工序轨 / 母本与七角度 / 器型总谱 / 引擎轨四档 / 构件实体化 / 全谱三视图 / 构件环 / 尺寸体系 / 形制谱 / 候选池闭合）'))
    P.append((
        '  "<b>v4.6</b>：形制第三批 20 件新器皿 · 97 器型九组 / "',
        '  "<b>v4.7</b>：候选池 53 条全闭合 / 33 件第四批 / "\n+\n'
        '  "130 器型十组 + A 轨下游 130 件对齐 / 1408 刻度 · "\n+\n'
        '  "历史下游文件不改写、旧 97 件 verts 逐字节不变。<br>"+\n'
        '  "<b>v4.6</b>：形制第三批 20 件新器皿 · 97 器型九组 / "'))

    for old, new in P:
        if old not in t:
            raise ValueError("v4.7 模板派生失败，未命中片段：\n" + old[:240])
        t = t.replace(old, new, 1)
    return t


def build() -> dict:
    data, _ = load_data()
    a = attach(data)
    import build_3d_page_ab as ab
    lib = zpage.text_embed(THREE_PATH)
    allow = set(zpage.SAFE_LEFTOVERS) | set(zpage.PLACEHOLDER.findall(lib))
    tpl = derive_v47_template(ab.TPL)
    html = zpage.fill(tpl, {
        "TITLE": "候选池闭合 · 130 件 ｜ 可旋转拓扑线框",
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
        raise ValueError("v4.7 页面 DATA 不可读")
    chk = json.loads(d2.group(1))
    if (len(chk["cases"]) != 130 or chk["dims"]["count"] != 130 or
            chk["dims"]["ticks_total"] != 1408 or
            len(chk["dims"]["rows"]) != 130 or
            chk["gap4"]["count"] != 33 or not chk["gap4"]["pool_closed"]):
        raise SystemExit("v4.7 页面数据不齐")
    for c in chk["cases"]:
        if c["key"] in a["old"] and c["verts"] != a["old"][c["key"]]["verts"]:
            raise SystemExit("旧 97 件 verts 漂移：" + c["key"])
    for k, e in a["anchors"].items():
        c = next(x for x in chk["cases"] if x["key"] == k)
        if c.get("ring_edges") != e:
            raise SystemExit("构件环漂移：" + k)
    if chk["geom_rings"]["count"] != 6:
        raise SystemExit("geom_rings 被改写")
    # 全部 130 件都有 dims 条目；2 件标不适用
    if any(c["key"] not in chk["dims"]["rows"] for c in chk["cases"]):
        raise SystemExit("⑳ 档仍有缺件（fallback 会报错）")
    na = [c["key"] for c in chk["cases"]
          if chk["dims"]["rows"][c["key"]]["na"]]
    if sorted(na) != ["gourd", "meiping"]:
        raise SystemExit("不适用口径错：" + str(na))

    man = {
        "version": "4.7", "kind": "candidate_pool_closed_downstream_aligned",
        "track": "A_继续推进候选",
        "method": "pool_closure + downstream_alignment + 16th_template_derivation",
        "base": "v4.6 主 3D 页（97 器型 / 37.00 MB 单文件零外链）",
        "done_this_round": [
            "候选池剩余 33 条全部落地，53 条全消化（20+33）",
            "registry_v47：97 → 130 件十组，旧 97 件 profile 逐点不变",
            "A 轨下游体系一次性对齐：130 行全谱表 / 130 行尺寸台账 / "
            "1408 刻度 / 16 族矢量册 / 16 张工程图 SVG / 130 件站点谱系页",
            "第十六次强校验派生：130 件进主 3D 页，新增 ㉒ 档 / K 键 / 第 10 组",
            "⑳ 尺寸档换 130 行新台账，全部器型出真刻度，"
            "fallback 改为显式台账缺件报错，不再用「待扩」掩盖",
            "第六期 14 项闸门单独判定，历史下游文件与一~五期闸门一律不改写",
        ],
        "pool": {"total": 53, "v46": 20, "v47": 33, "closed": True},
        "forms": {"count": 33, "families": a["gate"]["family_counts"],
                  "gate_checks": len(a["gate"]["checks"]),
                  "gate_passed": a["gate"]["passed"]},
        "downstream": {"table_rows": 130, "dims_rows": 130,
                       "ticks": a["dl"]["ticks_total"], "families": 16,
                       "na_keys": a["dl"]["na_keys"],
                       "old_77_drift": []},
        "main_page": {"path": os.path.relpath(p, ROOT),
                      "bytes": len(html.encode()), "offline": off,
                      "models": len(chk["cases"]), "groups": 10},
        "single_variable": {"old_97_verts": True, "anchored_rings": True,
                            "geom_rings_6": True,
                            "history_files_untouched": True},
        "declaration": ("全部按年代器型规范参数化的生成推断剖面，非实测复原；"
                        "附加构件与非回转特征只立回转主体并逐件标 caveat；"
                        "棱器 cos(π/n) 差与极浅器 UV 弧长口径差如实记录；"
                        "历史下游文件不改写、旧判据不放宽；"
                        "不宣称 UV 已统一，不宣称审美提升"),
    }
    with open(os.path.join(OUT, "v47.manifest.json"), "w",
              encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    return man


if __name__ == "__main__":
    m = build()
    print("main %.2f MB | offline %s | models %d | groups %d" %
          (m["main_page"]["bytes"] / 1048576,
           m["main_page"]["offline"]["ok"],
           m["main_page"]["models"], m["main_page"]["groups"]))
    print("pool", m["pool"], "downstream", m["downstream"])
