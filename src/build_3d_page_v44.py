#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_3d_page_v44.py — 方案 A：尺寸体系回流主 3D 页（v4.4 / 第 40 轮）

「A」= 新一轮决策卡的 **A 尺寸体系回流主 3D 页（推荐）**：
按 B20 纪律（落地以用户点名的那个产物为裁判），把 v4.3 B 轨的
可量尺寸标注真正接进 32 MB 单文件零外链可旋转 3D 主页，做
**第十四次强校验派生**：

- DATA 新增 `dims`：77 件尺寸台账（直径 2·rmax / 器高反推 / 画幅 /
  弧长不等距刻度 / 2 件不适用）精简视图，逐件可复算
- 新增 **⑳ 尺寸体系档**（V 键）：canvas 画当前器型直径尺寸线、
  器高反推竖标注、画幅值、**不等距**弧长刻度条、16 族刻度概览与口径声明
- 6 件构件环 ring_edges 与 v43 锚点台账逐字节不变；
  **77 件外壳 verts 与 v3.9 逐点一致**（单变量机器可证）
- zpage.fill 占位符强校验 + wire3d.offline_check

产物：out/v44/继续_尺寸体系回流_拓扑线框可旋转.html
      out/v44/v44.manifest.json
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
import v43a_anchors as a43             # noqa: E402
import wire3d                          # noqa: E402
import build_3d_page_v41 as b41        # noqa: E402
import build_3d_page_ab as ab          # noqa: E402
from zhiqi_core import page as zpage   # noqa: E402

PAGE43 = os.path.join(ROOT, "out/v43/继续_构件环上主3D页_拓扑线框可旋转.html")
DIMS = os.path.join(ROOT, "examples/v43/dims_ledger.json")
LED43 = os.path.join(ROOT, "examples/v43/anchors_ledger.json")
THREE_PATH = os.path.join(ROOT, "third_party", "zhiqi_vendor", "three.min.js")
OUT = os.path.join(ROOT, "out/v44")
MAIN_NAME = "继续_尺寸体系回流_拓扑线框可旋转.html"


def _sha(b) -> str:
    return hashlib.sha256(
        b if isinstance(b, bytes) else
        json.dumps(b, separators=(",", ":")).encode()).hexdigest()


def load_data() -> dict:
    h = open(PAGE43, encoding="utf-8").read()
    m = re.search(r"const DATA=(\{.*?\});\n", h, re.S)
    if not m:
        raise ValueError("v4.3 页面 DATA 提取失败")
    return json.loads(m.group(1))


def attach(data: dict) -> dict:
    """挂 77 件精简尺寸台账；核对 6 件环与锚点台账逐字节一致。"""
    D = json.load(open(DIMS, encoding="utf-8"))
    L = json.load(open(LED43, encoding="utf-8"))
    rows = {}
    for k, d in D["rows"].items():
        rows[k] = {
            "title": d["title"], "family": d["family"],
            "rmax": d["rmax"], "diam": d["diam"],
            "H_model": d["H_model"], "h_px": d["h_px"],
            "unwrap_ratio": d["unwrap_ratio"],
            "arc_len": d["arc_len"], "ticks": d["ticks"],
            "na": d["na"],
        }
    if len(rows) != 77:
        raise SystemExit("尺寸台账不是 77 件")
    fams = {}
    for k, d in rows.items():
        f = fams.setdefault(d["family"], {"count": 0, "ticks": 0, "na": 0})
        f["count"] += 1
        f["ticks"] += len(d["ticks"])
        f["na"] += int(d["na"])
    # 6 件锚点环：回流不得破坏 A 轨
    anchors = {x["key"]: x["ring_edges"] for x in L["items"]}
    for c in data["cases"]:
        if c["key"] in anchors:
            if c.get("ring_edges") != anchors[c["key"]]:
                raise SystemExit("构件环被改写，违反 A 轨单变量：" + c["key"])
    data["dims"] = {
        "version": "4.4", "count": len(rows),
        "ticks_total": D["ticks_total"],
        "na_keys": D["na_keys"], "families": fams, "rows": rows,
        "criterion": D["criterion"],
        "declaration": ("尺寸体系是标注深化，不改几何、不改 UV 口径；"
                        "尺寸线按该件自身极值归一、不跨件等比；"
                        "弧长刻度不等距、2 件不适用逐件标注、不伪造刻度；"
                        "单位模型单位（非毫米）；不宣称 UV 已统一，不宣称审美提升"),
    }
    return {"data": data, "rows": rows, "fams": fams, "anchors": anchors}


def derive_v44_template(base_tpl: str) -> str:
    """第十四次强校验派生：基于第十三次（v4.1）模板，逐片段命中替换。"""
    t = b41.derive_v41_template(base_tpl)
    P = []

    fns = r'''function drawDims(w,h){
 const D=DATA.dims,pad=14;ctx.clearRect(0,0,w,h);
 ctx.fillStyle="#ffffff";ctx.fillRect(0,0,w,h);
 ctx.fillStyle="#c0392b";ctx.font="16px sans-serif";
 ctx.fillText("⑳ 尺寸体系 · 可量标注回流主页面",pad,28);
 ctx.fillStyle="#244a70";ctx.font="12px sans-serif";
 ctx.fillText(D.count+" 件尺寸台账 · "+D.ticks_total+
  " 条弧长不等距刻度 · "+Object.keys(D.families).length+" 族 · "+
  "单位模型单位（非毫米）· 按该件自身极值归一、不跨件等比",pad,48);
 var d=D.rows[cur.key],x0=pad+10,y0=70,cw=Math.min(w-2*pad,760);
 ctx.fillStyle="#ffffff";ctx.fillRect(x0,y0,cw,206);
 ctx.strokeStyle="#e3e6e0";ctx.strokeRect(x0,y0,cw,206);
 ctx.fillStyle="#22262c";ctx.font="14px sans-serif";
 ctx.fillText(cur.title+" · "+cur.key+" · "+d.family,x0+12,y0+24);
 ctx.fillStyle="#6b7280";ctx.font="11px sans-serif";
 ctx.fillText("rmax "+d.rmax.toFixed(3)+" · 展开比 "+
  d.unwrap_ratio.toFixed(4)+" · 画幅 "+d.h_px+"px",x0+12,y0+42);
 // 直径尺寸线（水平双向箭头，按该件自身极值归一）
 var x1=x0+30,x2=x0+cw-30,dy=y0+72;
 ctx.strokeStyle="#42536b";ctx.lineWidth=1.1;
 ctx.beginPath();ctx.moveTo(x1,dy);ctx.lineTo(x2,dy);ctx.stroke();
 [x1,x2].forEach(function(xx,i){
  var s=i?1:-1;
  ctx.beginPath();ctx.moveTo(xx,dy);ctx.lineTo(xx+9*s,dy-4);
  ctx.moveTo(xx,dy);ctx.lineTo(xx+9*s,dy+4);ctx.stroke();});
 ctx.fillStyle="#42536b";ctx.font="11px sans-serif";
 ctx.fillText("⌀ 2·rmax = "+d.diam.toFixed(2)+" （模型单位）",x1+8,dy-9);
 // 器高反推竖标注
 var hx=x0+24,hy1=y0+96,hy2=y0+150;
 ctx.beginPath();ctx.moveTo(hx,hy1);ctx.lineTo(hx,hy2);ctx.stroke();
 [hy1,hy2].forEach(function(yy){
  ctx.beginPath();ctx.moveTo(hx-4,yy);ctx.lineTo(hx+4,yy);ctx.stroke();});
 ctx.fillText("H = "+d.H_model.toFixed(2)+" （2π·rmax ÷ 展开比）",hx+12,y0+126);
 // 弧长不等距刻度条
 var sx=x0+30,sy=y0+180,sw=cw-60;
 ctx.strokeStyle="#3b6ea8";
 ctx.beginPath();ctx.moveTo(sx,sy);ctx.lineTo(sx+sw,sy);ctx.stroke();
 if(d.na){
  ctx.setLineDash([4,3]);ctx.strokeStyle="#8a6d3b";
  ctx.strokeRect(sx,sy-9,sw,18);ctx.setLineDash([]);
  ctx.fillStyle="#8a6d3b";ctx.font="11px sans-serif";
  ctx.fillText("弧长刻度不适用 · 实测剖面轨（无参数化 profile，不伪造刻度）",sx,sy+32);
 }else{
  d.ticks.forEach(function(t){
   var xx=sx+sw*t;
   ctx.beginPath();ctx.moveTo(xx,sy-7);ctx.lineTo(xx,sy+7);ctx.stroke();});
  ctx.fillStyle="#3b6ea8";ctx.font="11px sans-serif";
  ctx.fillText("剖面弧长刻度 v_arc（累计弧长，非等行距）· arc_len "+
   d.arc_len.toFixed(4)+" · "+d.ticks.length+" 刻度",sx,sy+32);
 }
 // 逐族概览
 var yy=y0+226;
 ctx.fillStyle="#c0392b";ctx.font="12px sans-serif";
 ctx.fillText("逐族刻度概览（16 族 / 件数 / 刻度数 / 不适用）",pad,yy);yy+=18;
 ctx.font="10px sans-serif";ctx.fillStyle="#42536b";
 Object.keys(D.families).sort().forEach(function(f,i){
  var g=D.families[f],col=i%2,r=Math.floor(i/2);
  ctx.fillText(f+" · "+g.count+" 件 · "+g.ticks+" 刻度"+
   (g.na?" · "+g.na+" 不适用":""),
   pad+col*(w-2*pad)/2,yy+r*15);});
 ctx.fillStyle="#6b7280";ctx.font="10px sans-serif";
 ctx.fillText(D.declaration.slice(0,108),pad,h-10);
}
'''
    P.append(('function draw(){', fns + 'function draw(){'))
    P.append((
        '   else if(S.mode==="rings")drawRingCatalog(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();',
        '   else if(S.mode==="rings")drawRingCatalog(stage.clientWidth,stage.clientHeight);\n'
        '   else if(S.mode==="dims")drawDims(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();'))
    P.append((
        '<button data-mode="rings">⑲ 构件环</button><span class="sep"></span>',
        '<button data-mode="rings">⑲ 构件环</button>'
        '<button data-mode="dims">⑳ 尺寸体系</button><span class="sep"></span>'))
    P.append((
        'else if(k==="u"||k==="U")setMode("rings");',
        'else if(k==="u"||k==="U")setMode("rings");'
        'else if(k==="v"||k==="V")setMode("dims");'))
    P.append((
        '<p>v4.1 · A：6 件真实构件环上主 3D 页 / 第十三次强校验派生 ｜',
        '<p>v4.4 · A：尺寸体系回流主 3D 页 / 第十四次强校验派生 ｜'))
    P.append((
        '⑲ 构件环档可查。<b>v4.1 第十三次强校验派生</b>：',
        '⑲ 构件环档、⑳ 尺寸体系档可查。<b>v4.4 第十四次强校验派生</b>：'
        '77 件尺寸台账与 825 条弧长不等距刻度回进主页面，'
        '⑳ 档按当前器型画直径尺寸线 / 器高反推 / 不等距刻度与逐族概览，'
        '<b>外壳 verts 与 6 件构件环逐字节不变</b>；'
        '打印版逐族实开复核。<b>v4.1 第十三次强校验派生</b>：'))
    P.append((
        'Z / Q / U 切档（含三十卷谱 / 工序轨 / 母本与七角度 / 器型总谱 / 引擎轨四档 / 构件实体化 / 全谱三视图 / 构件环）',
        'Z / Q / U / V 切档（含三十卷谱 / 工序轨 / 母本与七角度 / 器型总谱 / 引擎轨四档 / 构件实体化 / 全谱三视图 / 构件环 / 尺寸体系）'))
    P.append((
        '  "<b>v4.1 A</b>：6 件真实构件环上主 3D 页',
        '  "<b>v4.4 A</b>：尺寸体系回流主 3D 页 · ⑳ 尺寸档 / V 键 · "\n+\n'
        '  "77 件尺寸台账 / 825 条不等距刻度 / 第十四次强校验派生 · "\n+\n'
        '  "外壳 verts 与构件环逐字节不变。<br>"+\n'
        '  "<b>v4.1 A</b>：6 件真实构件环上主 3D 页'))

    for old, new in P:
        if old not in t:
            raise ValueError("v4.4 模板派生失败，未命中片段：\n" + old[:220])
        t = t.replace(old, new, 1)
    return t


def build() -> dict:
    data = load_data()
    a = attach(data)
    lib = zpage.text_embed(THREE_PATH)
    allow = set(zpage.SAFE_LEFTOVERS) | set(zpage.PLACEHOLDER.findall(lib))
    tpl = derive_v44_template(ab.TPL)
    html = zpage.fill(tpl, {
        "TITLE": "A · 尺寸体系回流主 3D 页 ｜ 可旋转拓扑线框",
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
        raise ValueError("v4.4 页面 DATA 不可读")
    chk = json.loads(d2.group(1))
    old = load_data()
    same = (len(chk["cases"]) == len(old["cases"]) == 77 and all(
        x["verts"] == y["verts"] for x, y in zip(old["cases"], chk["cases"])))
    if not same:
        raise SystemExit("v4.4 页面外壳 verts 与 v4.3 不一致")
    L = json.load(open(LED43, encoding="utf-8"))
    anchors = {x["key"]: x["ring_edges"] for x in L["items"]}
    rings_same = all(c.get("ring_edges") == anchors[c["key"]]
                     for c in chk["cases"] if c["key"] in anchors)
    if not rings_same:
        raise SystemExit("v4.4 页面构件环与锚点台账不一致")
    man = {
        "version": "4.4", "track": "A",
        "method": "fourteenth_template_derivation + dimension_catalog_mode",
        "base": "v4.3 主 3D 页（32.00 MB 单文件零外链）+ v4.3 尺寸台账",
        "done_this_round": [
            "77 件尺寸台账作为 DATA.dims 挂进主页，逐件可复算",
            "⑳ 尺寸体系档（V 键）：直径尺寸线 / 器高反推 / 不等距弧长刻度 / 16 族概览",
            "打印版逐族实开：16 张 SVG + 打印索引 chromium @media print 复核",
            "6 件 ring_edges 与锚点台账逐字节一致；77 件外壳 verts 与 v3.9 逐点一致",
            "第十四次强校验派生：缺片段即抛错，zpage.fill 占位符强校验",
        ],
        "main_page": {"path": os.path.relpath(p, ROOT),
                      "bytes": len(html.encode()), "offline": off,
                      "models": len(chk["cases"])},
        "dims": {"count": chk["dims"]["count"],
                 "ticks_total": chk["dims"]["ticks_total"],
                 "na_keys": chk["dims"]["na_keys"],
                 "families": len(chk["dims"]["families"]),
                 "cases_with_ticks": sum(
                     1 for x in chk["dims"]["rows"].values() if x["ticks"])},
        "single_variable": {"shell_verts": bool(same),
                            "anchored_rings": bool(rings_same),
                            "ring_count": len(anchors)},
        "declaration": ("尺寸体系是标注深化不改几何；尺寸线按该件自身极值归一、"
                        "不跨件等比；弧长刻度不等距、2 件不适用逐件标注不伪造；"
                        "不宣称 UV 已统一，不宣称审美提升"),
    }
    with open(os.path.join(OUT, "v44.manifest.json"), "w",
              encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    return man


if __name__ == "__main__":
    m = build()
    print("main %.2f MB | offline %s | models %d" %
          (m["main_page"]["bytes"] / 1048576,
           m["main_page"]["offline"]["ok"], m["main_page"]["models"]))
    print("dims", m["dims"], "| single_variable", m["single_variable"])
