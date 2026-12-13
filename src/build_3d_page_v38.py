#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_3d_page_v38.py — v3.8 主产物页（第十一次强校验派生）

「继续」按推荐项 A 落地：附加构件实体化二期。
  · 11 件 / 27 个构件 / 948 条管状四边形网格边注入 tube_edges 附加层
  · G 管件开关扩展到新件（页面已有开关，只补数据）
  · 新增 ⑰ 构件档：逐件构件名、边数、口径与 caveat 消项表
  · 外壳 verts 逐字节不变，77 器型八组不变
  · 五期 12 项闸门单独判定

模板链路 v2.6→…→v3.7→v3.8，每处 old 必须命中否则抛错。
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
import v38                            # noqa: E402
import wire3d                         # noqa: E402
import build_3d_page_v37 as b37       # noqa: E402
import build_3d_page_ab as ab         # noqa: E402
from zhiqi_core import page as zpage   # noqa: E402

THREE_PATH = os.path.join(ROOT, "third_party", "zhiqi_vendor", "three.min.js")


def derive_v38_template(base_tpl: str) -> str:
    t = b37.derive_v37_template(base_tpl)
    P = []
    P.append((
        '<button data-mode="engine">⑯ 引擎轨四档</button><span class="sep"></span>',
        '<button data-mode="engine">⑯ 引擎轨四档</button>'
        '<button data-mode="parts">⑰ 构件实体化</button><span class="sep"></span>'))

    fns = r'''function drawParts(w,h){
 const D=DATA.parts,pad=12;ctx.clearRect(0,0,w,h);
 ctx.fillStyle="#ffffff";ctx.fillRect(0,0,w,h);
 ctx.fillStyle="#c0392b";ctx.font="16px sans-serif";
 ctx.fillText("⑰ 附加构件实体化二期 · 11 件 / 27 构件 / 948 边",pad,28);
 ctx.fillStyle="#244a70";ctx.font="12px sans-serif";
 ctx.fillText("沿折线路径正交基取环；G 键开管件；五期 12 项闸门全绿；77 器型外壳 verts 逐字节不变",pad,48);
 ctx.strokeStyle="#e3e6e0";ctx.beginPath();ctx.moveTo(pad,62);ctx.lineTo(w-pad,62);ctx.stroke();
 const cols=2,cw=(w-pad*2-10)/cols,y0=72,rh=31;
 D.table.forEach(function(x,i){
  var c=i%cols,r=Math.floor(i/cols),x0=pad+c*(cw+10),y=y0+r*rh;
  ctx.fillStyle=i%2?"#fafbf9":"#ffffff";ctx.fillRect(x0,y,cw,rh-3);
  ctx.fillStyle="#22262c";ctx.font="12px sans-serif";
  ctx.fillText(x.title.slice(0,9),x0+6,y+14);
  ctx.fillStyle="#3b6ea8";ctx.font="11px sans-serif";
  ctx.fillText(x.parts.slice(0,26),x0+96,y+14);
  ctx.fillStyle="#c0392b";ctx.font="11px sans-serif";
  ctx.fillText(x.edge_segments+" 边",x0+cw-56,y+14);
  ctx.fillStyle="#6b7280";ctx.font="10px sans-serif";
  ctx.fillText(x.key+" · "+x.part_count+" 构件",x0+6,y+26);
 });
 var yy=y0+Math.ceil(D.table.length/cols)*rh+8;
 ctx.fillStyle="#c0392b";ctx.font="12px sans-serif";
 ctx.fillText("caveat 消项 8 件（只消「只立回转主体」类）／如实保留 14 件",pad,yy);yy+=18;
 ctx.font="11px sans-serif";ctx.fillStyle="#42536b";
 D.lines.forEach(function(s){ctx.fillText(String(s).slice(0,100),pad,yy);yy+=16;});
 ctx.fillStyle="#6b7280";ctx.font="11px sans-serif";
 ctx.fillText(D.declaration.slice(0,96),pad,h-10);
}
'''
    P.append(('function draw(){', fns + 'function draw(){'))
    P.append((
        '   else if(S.mode==="engine")drawEngine(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();',
        '   else if(S.mode==="engine")drawEngine(stage.clientWidth,stage.clientHeight);\n'
        '   else if(S.mode==="parts")drawParts(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();'))
    P.append((
        'else if(k==="y"||k==="Y")setMode("engine");',
        'else if(k==="y"||k==="Y")setMode("engine");'
        'else if(k==="z"||k==="Z")setMode("parts");'))
    P.append((
        '<div class="hint">快捷键：1–9 / 0 / D / E / F / W / X / Y 切档（含三十卷谱 / 工序轨 / 母本与七角度 / 器型总谱 / 引擎轨四档）',
        '<div class="hint">快捷键：1–9 / 0 / D / E / F / W / X / Y / Z 切档（含三十卷谱 / 工序轨 / 母本与七角度 / 器型总谱 / 引擎轨四档 / 构件实体化）'))

    # 闸门条：追加本轮结论，不引入语义冲突
    P.append((
        '⑮ 器型总谱档、⑯ 引擎轨档可查。</div>',
        '⑮ 器型总谱档、⑯ 引擎轨档、⑰ 构件档可查。'
        '<b>附加构件实体化二期</b>：11 件 / 27 构件 / 948 边，'
        '五期 12 项闸门全绿，外壳 verts 逐字节不变；'
        'caveat 只消 8 件「只立回转主体」类，其余 14 件如实保留。</div>'))

    P.append((
        '  "<b>v3.7 继续</b>：V13 <b>四档棱线独立大页</b> + 一型六相补到 <b>6 相</b> · "+\n',
        '  "<b>v3.8 继续</b>：附加构件实体化二期 · <b>11 件 / 27 构件 / 948 边</b> · "+\n'
        '  "五期 12 项闸门全绿 · ⑰ 构件档 · caveat 只消 8 件构件类。<br>"+\n'
        '  "<b>v3.7 继续</b>：V13 <b>四档棱线独立大页</b> + 一型六相补到 <b>6 相</b> · "+\n'))
    P.append((
        '<p>v3.7 · 继续：V13 四档棱线独立大页 / 一型六相 / 缺口收口 ｜ '
        '77 器型八组 · 22 条口径零待做 · 单文件零外链断网可开</p>',
        '<p>v3.8 · 继续：附加构件实体化二期 / 11 件 / 27 构件 ｜ '
        '77 器型八组 · 22 条口径零待做 · 单文件零外链断网可开</p>'))

    for old, new in P:
        if old not in t:
            raise ValueError("v3.8 模板派生失败，未命中片段：\n" + old[:200])
        t = t.replace(old, new, 1)
    return t


def build_page(out: str, title: str) -> dict:
    p37 = os.path.join(ROOT, "out/v37/继续_拓扑线框可旋转3D.html")
    with open(p37, encoding="utf-8") as f:
        h = f.read()
    m = re.search(r"const DATA=(\{.*?\});\n", h, re.S)
    if not m:
        raise ValueError("v3.7 页面 DATA 提取失败")
    data = json.loads(m.group(1))
    parts = v38.build_parts()
    sv = v38.single_variable_check()
    cav = v38.caveat_audit()
    g = v38.gate(parts, sv, cav)
    if not g["passed"]:
        raise SystemExit("v3.8 五期闸门未过：" +
                         str([k for k, v in g["checks"].items() if not v]))
    idx = {c["key"]: c for c in data["cases"]}
    injected = []
    for p in parts:
        c = idx.get(p["key"])
        if c is None:
            raise ValueError("构件 key 不在 77 器型里：" + p["key"])
        # 附加层只写 tube_edges，不动 verts / profile / 任何外壳字段
        c["tube_edges"] = p["tube_edges"]
        injected.append(p["key"])
    data["parts"] = {
        "table": [{"key": p["key"],
                   "title": next((c["title"] for c in data["cases"]
                                  if c["key"] == p["key"]), p["key"]),
                   "parts": " / ".join(p["parts"]),
                   "part_count": p["part_count"],
                   "edge_segments": p["edge_segments"]}
                  for p in parts],
        "gate": {"checks_n": g["checks_n"], "passed": g["passed"],
                 "single_variable": sv["all_verts_preserved"],
                 "common": sv["common"]},
        "caveat": {"cleared": cav["counts"]["cleared"],
                   "kept": cav["counts"]["kept"],
                   "cleared_keys": [x["key"] for x in cav["cleared"]],
                   "upgrade_from_no_mesh": [x["key"] for x in cav["cleared"]
                                            if x["kind"] ==
                                            "upgrade_from_no_mesh"]},
        "lines": [
            "复用 wire3d_ab.tubes：沿折线路径正交基取环，半径 11 / 环 6 全件共享",
            "构件只进 tube_edges 附加层；77 件外壳 verts 与 v3.6 基线逐字节一致",
            "G 管件开关扩展到 11 件（原有 bodhi / portrait 不变）",
            "烛台原写「不另立构件网格」，本轮补了即升级，连同旧句一起消项避免语义冲突",
            "执壶流/柄 v3.4 已做，本轮不重复计数；盘口/UV/cos/折沿/承圈类 caveat 全部保留",
        ],
        "declaration": cav["declaration"],
    }
    lib = zpage.text_embed(THREE_PATH)
    allow = set(zpage.SAFE_LEFTOVERS) | set(zpage.PLACEHOLDER.findall(lib))
    tpl = derive_v38_template(ab.TPL)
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
            "injected": injected,
            "with_tube_edges": sum(bool(c.get("tube_edges"))
                                   for c in data["cases"])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "out/v38"))
    a = ap.parse_args()
    parts, sv, cav = v38.build_parts(), v38.single_variable_check(), \
        v38.caveat_audit()
    g = v38.gate(parts, sv, cav)
    pg = build_page(os.path.join(a.out, "继续_构件实体化_拓扑线框可旋转3D.html"),
                    "继续 · 附加构件实体化二期 ｜ 可旋转 3D")
    man = {
        "version": "3.8", "user_directive": "继续",
        "method": "A_component_solidification_phase2 + eleventh_template_derivation",
        "base": "v3.7 77 器型八组 / 单文件零外链",
        "done_this_round": [
            "11 件 / 27 构件 / 948 条管状四边形网格边补成附加层",
            "五期 12 项闸门单独判定，外壳 verts 逐字节不变",
            "caveat 只消 8 件「只立回转主体」类，其余 14 件如实保留",
            "⑰ 构件档 + G 开关扩展，全部回流同一主 3D 页",
        ],
        "parts": {"count": len(parts),
                  "total_parts": sum(p["part_count"] for p in parts),
                  "total_edges": sum(p["edge_segments"] for p in parts),
                  "table": [{k: p[k] for k in
                             ("key", "parts", "part_count",
                              "edge_segments", "tube_radius",
                              "tube_ring", "parts_sha256")}
                            for p in parts]},
        "single_variable": sv,
        "caveat_audit": cav,
        "gate": g,
        "page": pg,
        "declaration": ("构件为推断结构、显式标注、不混入 1:1 复刻；"
                        "只消构件类 caveat，盘口近似 / UV 弧长 / "
                        "cos(π/n) / 折沿近似 / 连座台面 / 中心承圈如实保留；"
                        "执壶流柄 v3.4 已做不重复；"
                        "77 器型八组不变、受理队列 11 件仍 0 升格；"
                        "不宣称审美提升"),
    }
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "v38.manifest.json"), "w",
              encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    print("page %.2f KB offline=%s | models %d | injected %d | with_tube %d" %
          (pg["bytes"] / 1024, pg["offline"]["ok"], pg["models"],
           len(pg["injected"]), pg["with_tube_edges"]))
    print("gate", g["passed"], g["checks_n"], "checks |",
          man["parts"]["total_parts"], "parts /",
          man["parts"]["total_edges"], "edges")
    print("caveat cleared", cav["counts"]["cleared"],
          "kept", cav["counts"]["kept"])


if __name__ == "__main__":
    main()
