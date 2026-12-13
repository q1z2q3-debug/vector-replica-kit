#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v47_downstream.py — 决策卡 A：下游深度体系**一次性对齐到 130 件**。

同时消化「继续推进候选」：registry_v47 已是 130 件十组（候选池 53 条全闭合）。
本模块把原先 77 件口径的下游体系全部产出 **v47 独立新版**：

  1. examples/v47/全谱三视图与尺寸全表_v47.json   130 行 × 字段（v39 口径）
  2. examples/v47/dims_ledger_v47.json             130 行 + 弧长不等距刻度
  3. examples/v47/uv_arc_v47.json                  130 件 UV 弧长口径
  4. docs/families_v47/<族>.html                   16 族单文件矢量三视册
  5. docs/engineering_v47/<族>.svg                 16 张独立矢量工程图
  6. docs/engineering_dims_v47.html                打印版索引
  7. docs/forms_v47.html                           站点 130 件可搜索谱系页
  8. examples/v47/v47_downstream.manifest.json

**硬纪律**：历史文件（v39 全表 / v43 尺寸台账 / docs/families /
docs/engineering / docs/forms.html / out/v4x 页面）一律不改写，
历史闸门自然全绿；不靠放宽旧判据求绿（B85 延续）。
2 件实测剖面轨（meiping/gourd）无参数化 profile，标「不适用」不伪造刻度。
"""
from __future__ import annotations

import hashlib
import json
import numpy as np
import math
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "third_party"))
import v39                    # noqa: E402  triview 同源投影口径
import v38                    # noqa: E402  parts 口径
import v40_atlas as atlas     # noqa: E402  CSS / uv_arc / tri_svg
import v43b_dims as dims      # noqa: E402  arc_full / tick_positions
import v43a_anchors as a43    # noqa: E402  锚点构件环台账
import wire3d_ab              # noqa: E402
import v47_forms              # noqa: E402

REG = os.path.join(ROOT, "examples/v47/forms/registry_v47.json")
EX47 = os.path.join(ROOT, "examples/v47")
TABLE47 = os.path.join(EX47, "全谱三视图与尺寸全表_v47.json")
DIMS47 = os.path.join(EX47, "dims_ledger_v47.json")
UV47 = os.path.join(EX47, "uv_arc_v47.json")
FAMDIR = os.path.join(ROOT, "docs", "families_v47")
FAMINDEX = os.path.join(ROOT, "docs", "families_v47.html")
ENGDIR = os.path.join(ROOT, "docs", "engineering_v47")
ENGINDEX = os.path.join(ROOT, "docs", "engineering_dims_v47.html")
FORMSHTML = os.path.join(ROOT, "docs", "forms_v47.html")
MAN = os.path.join(EX47, "v47_downstream.manifest.json")
LEDGER = os.path.join(ROOT, "examples/v43/anchors_ledger.json")
OLD_TABLE = os.path.join(ROOT, "examples/v39/全谱三视图与尺寸全表.json")
N_TICKS = dims.N_TICKS

GROUP_LABEL = dict(v39.GROUP_LABEL,
                   gap3="形制第三批", gap4="候选池闭合第四批")

EXEMPT = {"meiping", "gourd"}   # 实测剖面轨，无参数化 profile


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def esc(s) -> str:
    return (str(s if s is not None else "").replace("&", "&amp;")
            .replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


# ---------------------------------------------------------------- 1. 全谱表
def build_table() -> dict:
    models, _ = wire3d_ab.build_all_ab(REG)
    reg = {c["key"]: c for c in
           json.load(open(REG, encoding="utf-8"))["cases"]}
    old = {r["key"]: r for r in
           json.load(open(OLD_TABLE, encoding="utf-8"))["rows"]}
    cav = v39.caveats()
    parts = {p["key"]: p["part_count"] for p in v38.build_parts()}
    for c in models:
        c["group"] = reg[c["key"]]["group"]
    rows = []
    for c in models:
        k = c["key"]
        r = reg.get(k, {})
        # B88：完整复刻 v39.full_table 口径（rmax 用 V[:,:,0/2] 极值、
        # round(...,2)、family 取 family or class），否则旧 77 行全漂移、
        # 族数从 16 塌成 8。历史口径不改写，新版只是换 registry 输入。
        V = v39._V(c)
        rr = np.sqrt(V[:, :, 0] ** 2 + V[:, :, 2] ** 2)
        raw = float(rr.max())
        rmax = round(raw, 2)
        H = float(c.get("H", 1000.0))
        # B89：v39 的 ratio 用**未 round 的 rmax**，表里存的是 round(...,2)。
        # 先 round 再算会让 6 件末位差 1e-4，属于口径漂移不是精度提升。
        ratio = round(2 * math.pi * raw / H, 4)
        h_px = int(round(2048 / ratio))
        declared = r.get("unroll_ratio")
        declared_h = r.get("zero_distortion_h_px")
        tri = c.get("triview_consistency") or {}
        seam = c.get("seam")
        if isinstance(seam, dict):
            seam = seam.get("seam_ratio")
        rows.append({
            "key": k, "title": c["title"],
            "group": c["group"],
            "group_label": GROUP_LABEL.get(c["group"], c["group"]),
            "family": r.get("family") or r.get("class") or "—",
            "era": (r.get("source_note") or "").split("｜")[0].strip(),
            "facets": int(c.get("facets", 0)),
            "interp": c.get("interp", "—"),
            "rows": c["sample_rows"], "seg": c["seg"],
            "rmax": rmax, "unwrap_ratio": ratio,
            "declared_ratio": declared,
            "h_px": h_px, "declared_h_px": declared_h,
            "ratio_delta": (round(abs(ratio - declared), 4)
                            if declared is not None else None),
            "seam": round(float(seam), 4) if seam is not None else None,
            "triview_ok": bool(tri.get("ok")),
            "max_disagreement": tri.get("max_disagreement"),
            "triview_note": tri.get("note", ""),
            "caveat": (old[k]["caveat"] if k in old else
                       (r.get("caveat") or cav.get(k, ""))),
            "parts": parts.get(k, 0),
            "source_note": (c.get("source_note") or "")[:110],
            "triview": v39.triview(c),
            "_old": k in old,
        })
    # 旧 77 行逐字段比对（除 group_label 因新增组标签字典扩大外）
    KEYS = ("triview", "unwrap_ratio", "rmax", "h_px", "family",
            "era", "facets", "interp", "seam", "triview_ok",
            "max_disagreement", "caveat", "parts", "source_note")
    drift = []
    for x in rows:
        if x["_old"]:
            o = old[x["key"]]
            if any(x[q] != o[q] for q in KEYS):
                drift.append(x["key"])
    for x in rows:
        x.pop("_old", None)
    out = {"version": "4.7", "track": "downstream_alignment",
           "count": len(rows), "groups": len(GROUP_LABEL),
           "families": len({r["family"] for r in rows}),
           "criterion": "v39 三视同源 + 2πr/H 实测展开比 + 零畸变画幅",
           "declaration": ("历史 77 件口径不改写；三视为同一 verts 极值投影，"
                           "俯视只取代表环；展开比与标称值的插值微差如实记录；"
                           "生成推断剖面非实测复原；不宣称 UV 已统一"),
           "rows": rows}
    json.dump(out, open(TABLE47, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    return {"count": len(rows), "families": out["families"],
            "old_77_triview_drift": drift,
            "bytes": os.path.getsize(TABLE47), "sha256": _sha(open(TABLE47, "rb").read())}


# ---------------------------------------------------------------- 2/3. 尺寸与 UV
def build_dims_uv() -> tuple:
    rows = {r["key"]: r for r in
            json.load(open(TABLE47, encoding="utf-8"))["rows"]}
    reg = {c["key"]: c for c in
           json.load(open(REG, encoding="utf-8"))["cases"]}
    D, U = {}, {}
    for k, r in rows.items():
        prof = reg.get(k, {}).get("profile")
        a = dims.arc_full(prof) if prof else None
        na = a is None
        rmax = r["rmax"]
        H = round(2 * math.pi * rmax / r["unwrap_ratio"], 4)
        D[k] = {
            "title": r["title"], "family": r["family"],
            "rmax": rmax, "diam": round(2 * rmax, 4),
            "H_model": H, "h_px": r["h_px"],
            "unwrap_ratio": r["unwrap_ratio"],
            "arc_len": a["arc_len"] if a else None,
            "v_arc_full": a["v_arc"] if a else None,
            "ticks": (dims.tick_positions(a["v_arc"], N_TICKS)
                      if a else []),
            "na": na,
            "na_reason": ("实测剖面轨，无参数化 profile，不伪造刻度"
                          if na else ""),
        }
        U[k] = atlas.uv_arc(prof)
    dl = {"version": "4.7", "track": "downstream_alignment",
          "kind": "dims_ledger", "criterion": "弧长累计 v_arc 不等距刻度",
          "count": len(D), "na_keys": sorted(EXEMPT),
          "ticks_total": sum(len(x["ticks"]) for x in D.values()),
          "families": sorted({x["family"] for x in D.values()}),
          "rows": D,
          "declaration": ("刻线按累计弧长取位、非等行距；尺寸线按该件自身极值归一，"
                          "不跨件等比；单位模型单位非毫米；"
                          "2 件实测剖面轨标不适用，不伪造刻度")}
    json.dump(dl, open(DIMS47, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    json.dump({"version": "4.7", "count": len(U), "rows": U},
              open(UV47, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return dl, U


# ---------------------------------------------------------------- 4/5. 族谱册与工程图
def groups_of(rows: list) -> dict:
    g = {}
    for r in rows:
        g.setdefault(r["family"], []).append(r)
    return g


def geo_map() -> dict:
    L = json.load(open(LEDGER, encoding="utf-8"))
    out = {}
    for x in L["items"]:
        tv = a43.triview_of_part(x["ring_vertices"]) if hasattr(
            a43, "triview_of_part") else None
        if tv is None:
            tv = {"front": [], "side": [], "top": []}
        out[x["key"]] = {"triview": tv}
    return out


def family_html(fam: str, rs: list, U: dict, geo: dict) -> str:
    cards = []
    for r in rs:
        u = U[r["key"]]
        cards.append(
            '<div class="card f"><h3>%s</h3>'
            '<div class="k">%s · %s · %s</div>'
            '<div class="d">展开比 <b>%.4f</b> · 画幅 <b>%s</b>px'
            ' · UV弧长Δ <b>%s</b> · %s 棱</div>%s'
            '<div class="c">%s</div></div>'
            % (esc(r["title"]), esc(r["key"]), esc(r["group_label"]),
               esc(r["interp"]), r["unwrap_ratio"], r["h_px"],
               "不适用·实测剖面轨" if u["delta"] is None else "%.5f" % u["delta"],
               r["facets"] or "回转",
               atlas.tri_svg(r["triview"], geo.get(r["key"])),
               esc(r["caveat"] or "无 caveat（口径已闭合）")))
    return """<!doctype html><html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>族谱矢量册 v4.7 · %s ｜ vector-replica-kit</title><style>%s</style></head><body>
<header><div class="wrap"><h1>族谱矢量册 · %s</h1>
<div class="sub">%d 件 · 130 件全谱对齐版 · 三联矢量三视（正/侧/俯同源投影）· 零外链</div>
<nav><a href="../families_v47.html">← 16 族索引</a><a href="../index.html">门户</a>
<a href="../forms_v47.html">130 器型谱</a><a href="../decision_report.html">决策汇报</a></nav>
</div></header><div class="wrap"><div class="grid">%s</div>
<div class="note">v4.7 下游体系对齐：本册由 registry_v47（130 件）生成，
历史 77 件族谱册原样保留在 docs/families/。UV 口径只记录不抹平；
实测剖面轨标不适用；赭色为真实构件环；生成推断非实测。</div></div>
<footer>v47_downstream.py 生成 · MIT</footer></body></html>
""" % (esc(fam), atlas.CSS, esc(fam), len(rs), "".join(cards))


def family_index(g: dict, U: dict, rows: list) -> str:
    ds = [U[k]["delta"] for k in U if U[k]["delta"] is not None]
    na = [k for k in U if U[k]["delta"] is None]
    cards = []
    for fam in sorted(g):
        rs = g[fam]
        d = [U[r["key"]]["delta"] for r in rs
             if U[r["key"]]["delta"] is not None]
        cards.append('<div class="card"><h3><a href="families_v47/%s.html">%s</a></h3>'
                     '<div class="k">%d 件 · UVΔ %.5f–%.5f</div>'
                     '<div class="d">%s</div></div>'
                     % (esc(fam), esc(fam), len(rs),
                        min(d) if d else 0, max(d) if d else 0,
                        esc(" · ".join(r["title"] for r in rs[:3]) +
                            (" …" if len(rs) > 3 else ""))))
    return """<!doctype html><html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>族谱矢量册 v4.7 · 16 族 / 130 件</title><style>%s</style></head><body>
<header><div class="wrap"><h1>族谱矢量册 v4.7 · 16 族</h1>
<div class="sub">130 器型 / %d 族 · 每族一个单文件零外链矢量三视册 · 全谱对齐版</div>
<nav><a href="index.html">门户</a><a href="forms_v47.html">130 器型谱</a>
<a href="engineering_dims_v47.html">工程图打印索引</a>
<a href="families.html">77 件历史册</a><a href="decision_report.html">决策汇报</a></nav>
</div></header><div class="wrap"><div class="grid">%s</div>
<div class="note">全谱 UV 弧长Δ <b>%.5f – %.5f</b>（%d / %d 件有参数化剖面；
%d 件实测剖面轨不适用：%s）。历史 77 件册与工程图原样保留，不改写。</div></div>
<footer>v47_downstream.py 生成 · MIT</footer></body></html>
""" % (atlas.CSS, len(g), "".join(cards), min(ds), max(ds),
       len(ds), len(rows), len(na), "、".join(na))


def family_svg(fam: str, rs: list, U: dict, dl: dict, geo: dict) -> str:
    """独立合法 SVG：逐件三联三视 + 工程标注行，无脚本无外链。"""
    W, H0, PAD, CH = 900, 116, 12, 132
    H = PAD * 2 + 34 + len(rs) * CH
    o = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" '
         'width="%d" height="%d">' % (W, H, W, H),
         '<rect width="%d" height="%d" fill="#ffffff"/>' % (W, H),
         '<text x="%d" y="24" font-size="15" fill="#c0392b" '
         'font-family="sans-serif">族谱工程图 v4.7 · %s（%d 件）</text>'
         % (PAD, esc(fam), len(rs))]
    poly = 0
    for i, r in enumerate(rs):
        y0 = PAD + 34 + i * CH
        o.append('<rect x="%d" y="%d" width="%d" height="%d" fill="none" '
                 'stroke="#e3e6e0"/>' % (PAD, y0, W - 2 * PAD, CH - 4))
        tv = r["triview"]
        # 三联：复用 atlas 的逐件归一（B45/B56 同源变换）
        for j, name in enumerate(("front", "side", "top")):
            d = tv[name]
            if name in ("front", "side"):
                pts = d["left"] + d["right"][::-1]
            else:
                # B87：top.rings 是「点列的列表」（代表环），
                # front/side.rings 是扁平 edges；两者不同构，不能套 dict.get。
                rs = d.get("rings") or []
                pts = rs[0] if rs and isinstance(rs[0], list) else []
            if not pts:
                continue
            f = atlas._fit(pts, 220, 100)
            q = [f(p) for p in pts]
            ox = PAD + 8 + j * 224
            o.append('<polyline fill="none" stroke="#22262c" '
                     'stroke-width="1" stroke-linejoin="round" points="%s" '
                     'transform="translate(%d,%d)"/>'
                     % (" ".join("%s,%s" % p for p in q), ox, y0 + 4))
            poly += 1
        # 工程标注行（4 texts / 组，与 v42 预算同口径）
        dd = dl["rows"][r["key"]]
        u = U[r["key"]]
        o.append('<text x="%d" y="%d" font-size="10" fill="#22262c" '
                 'font-family="sans-serif">%s · %s · 展开比 %.4f · 画幅 %spx</text>'
                 % (PAD + 690, y0 + 20, esc(r["title"][:14]), esc(r["key"][:16]),
                    r["unwrap_ratio"], r["h_px"]))
        o.append('<text x="%d" y="%d" font-size="9" fill="#42536b" '
                 'font-family="sans-serif">直径 %.4f · H %.1f · %s 棱 · UVΔ %s</text>'
                 % (PAD + 690, y0 + 38, dd["diam"], dd["H_model"],
                    r["facets"] or "回转",
                    "不适用" if u["delta"] is None else "%.5f" % u["delta"]))
        o.append('<text x="%d" y="%d" font-size="9" fill="#42536b" '
                 'font-family="sans-serif">刻度 %d 条 · %s</text>'
                 % (PAD + 690, y0 + 56, len(dd["ticks"]),
                    esc(r["group_label"][:12])))
        o.append('<text x="%d" y="%d" font-size="9" fill="#8a6d3b" '
                 'font-family="sans-serif">%s</text>'
                 % (PAD + 690, y0 + 74, esc((r["caveat"] or "口径闭合")[:34])))
    o.append('</svg>')
    return "\n".join(o), poly


def forms_html(rows: list) -> str:
    data = [{"key": r["key"], "title": r["title"],
             "family": r["family"], "group": r["group_label"],
             "ratio": r["unwrap_ratio"], "h": r["h_px"],
             "facets": r["facets"], "era": r["era"]} for r in rows]
    return """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>器型谱 v4.7 · 130 件 ｜ vector-replica-kit</title><style>
body{margin:0;background:#f5f6f3;color:#22262c;font-family:-apple-system,"WenQuanYi Micro Hei",sans-serif;line-height:1.7}
.wrap{max-width:1000px;margin:0 auto;padding:16px}header{background:#fff;border-bottom:1px solid #e3e6e0;padding:16px}
h1{font-size:20px;margin:0 0 4px}h2{font-size:14px;margin:16px 0 6px}.sub{font-size:12px;color:#6b7280}
nav{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}nav a{font-size:11px;padding:6px 10px;border:1px solid #e3e6e0;border-radius:6px;background:#fff;text-decoration:none}a{color:#3b6ea8}
input{width:100%%;padding:10px;border:1px solid #e3e6e0;border-radius:7px;font-size:13px;box-sizing:border-box}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:10px}
.card{background:#fff;border:1px solid #e3e6e0;border-radius:8px;padding:9px 11px;font-size:11px}
.card b{font-size:12px}.k{font-size:10px;color:#6b7280}.d{font-size:10px;color:#42536b;margin-top:3px}
.bar{display:flex;gap:5px;flex-wrap:wrap;margin:8px 0}button{font-size:10px;padding:5px 9px;border:1px solid #e3e6e0;border-radius:6px;background:#fff;cursor:pointer}
.on{background:#3b6ea8;color:#fff}.note{font-size:11px;color:#8a6d3b;background:#fff;border:1px solid #e3e6e0;border-radius:8px;padding:9px 12px;margin:10px 0}
footer{font-size:10px;color:#6b7280;text-align:center;padding:14px}
@media(max-width:700px){.grid{grid-template-columns:1fr}}
</style></head><body><header><div class="wrap"><h1>器型谱 v4.7 · 130 件</h1>
<div class="sub">候选池 53 条全闭合 · 十组 / 16 族 · 与 registry_v47 同源 · 零外链</div>
<nav><a href="index.html">门户</a><a href="forms.html">77 件历史谱</a>
<a href="families_v47.html">16 族矢量册（130）</a>
<a href="engineering_dims_v47.html">工程图（130）</a>
<a href="v46_forms.html">v4.6 形制第三批</a>
<a href="decision_report.html">决策汇报</a></nav></div></header>
<div class="wrap"><input id="q" placeholder="搜索器型 / key / 年代 / 族…">
<div class="bar" id="fam"></div><div class="bar" id="grp"></div>
<div class="sub" id="cnt"></div><div class="grid" id="grid"></div>
<div class="note">本站历史 77 件谱系页（forms.html）与 16 族矢量册原样保留，
<b>不改写历史口径</b>；本页是 A 轨「下游体系对齐」的 130 件新版。
展开比 2πr/H、画幅 2048/比；剖面为生成推断非实测复原；
棱器 cos(π/n) 差与极浅器 UV 弧长口径差如实记录，不宣称已统一。</div>
</div><footer>v47_downstream.py 生成 · MIT</footer>
<script>
const D=%s;let fam="全部",grp="全部";
const fams=["全部",...new Set(D.map(x=>x.family))].sort();
const grps=["全部",...new Set(D.map(x=>x.group))];
function chips(el,arr,cur,set){document.getElementById(el).innerHTML=arr.map(a=>
 '<button class="'+(a===cur?'on':'')+'" onclick="'+set+'(\\''+a.replace(/'/g,"")+'\\')">'+a+'</button>').join('');}
function F(a){fam=a;chips("fam",fams,fam,"F");draw()}function G(a){grp=a;chips("grp",grps,grp,"G");draw()}
function draw(){const q=document.getElementById("q").value.trim().toLowerCase();
 const L=D.filter(x=>(fam==="全部"||x.family===fam)&&(grp==="全部"||x.group===grp)&&
 (!q||[x.title,x.key,x.era,x.family].join(" ").toLowerCase().includes(q)));
 document.getElementById("cnt").textContent="显示 "+L.length+" / "+D.length+" 件";
 document.getElementById("grid").innerHTML=L.map(x=>'<div class="card"><b>'+x.title+'</b>'+
 '<div class="k">'+x.key+' · '+x.group+'</div><div class="d">'+x.family+
 ' · 展开比 '+x.ratio.toFixed(4)+' · 画幅 '+x.h+'px · '+(x.facets?x.facets+' 棱':'回转')+
 '</div><div class="k">'+x.era.slice(0,32)+'</div></div>').join('');}
chips("fam",fams,fam,"F");chips("grp",grps,grp,"G");
document.getElementById("q").oninput=draw;draw();
</script></body></html>
""" % json.dumps(data, ensure_ascii=False, separators=(",", ":"))


def print_index(g: dict) -> str:
    cards = []
    for fam in sorted(g):
        cards.append('<div class="card"><a href="engineering_v47/%s.svg">%s</a>'
                     ' <span class="k">%d 件</span></div>'
                     % (esc(fam), esc(fam), len(g[fam])))
    return """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>工程图打印索引 v4.7 · 130 件</title><style>
body{margin:0;background:#f5f6f3;font-family:-apple-system,"WenQuanYi Micro Hei",sans-serif}
.wrap{max-width:900px;margin:0 auto;padding:16px}h1{font-size:19px}
.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}
.card{background:#fff;border:1px solid #e3e6e0;border-radius:8px;padding:10px;font-size:12px}
.k{font-size:10px;color:#6b7280}nav a{font-size:11px;text-decoration:none;color:#3b6ea8;margin-right:8px}
@media print{nav,.note{display:none}.grid{grid-template-columns:repeat(2,1fr)}}
</style></head><body><div class="wrap"><h1>工程图打印索引 v4.7</h1>
<nav><a href="index.html">门户</a><a href="families_v47.html">矢量册</a>
<a href="forms_v47.html">130 器型谱</a></nav>
<div class="note" style="font-size:11px;color:#8a6d3b">130 件 / 16 张独立 SVG；
1 SVG = 1 族，100%% 缩放打印；历史 77 件版在 engineering_dims.html。</div>
<div class="grid">%s</div></div></body></html>
""" % "".join(cards)


def build() -> dict:
    os.makedirs(EX47, exist_ok=True)
    os.makedirs(FAMDIR, exist_ok=True)
    os.makedirs(ENGDIR, exist_ok=True)
    # B94：口径修正后族名会变（8 族 → 16 族），旧族的页/SVG 会成孤儿文件；
    # 生成器必须清场，校核器也要断言目录与 manifest 文件集一致。
    for _d, _ext in ((FAMDIR, ".html"), (ENGDIR, ".svg")):
        for _f in os.listdir(_d):
            if _f.endswith(_ext):
                os.remove(os.path.join(_d, _f))
    t = build_table()
    dl, U = build_dims_uv()
    rows = json.load(open(TABLE47, encoding="utf-8"))["rows"]
    g = groups_of(rows)
    geo = geo_map()

    fam_files, eng_files, eng_polys = [], [], 0
    for fam in sorted(g):
        rs = g[fam]
        p = os.path.join(FAMDIR, fam + ".html")
        open(p, "w", encoding="utf-8").write(family_html(fam, rs, U, geo))
        fam_files.append(os.path.relpath(p, ROOT))
        svg, n = family_svg(fam, rs, U, dl, geo)
        q = os.path.join(ENGDIR, fam + ".svg")
        open(q, "w", encoding="utf-8").write(svg)
        eng_files.append(os.path.relpath(q, ROOT))
        eng_polys += n
    open(FAMINDEX, "w", encoding="utf-8").write(family_index(g, U, rows))
    open(ENGINDEX, "w", encoding="utf-8").write(print_index(g))
    open(FORMSHTML, "w", encoding="utf-8").write(forms_html(rows))

    man = {
        "version": "4.7", "kind": "downstream_alignment",
        "track": "A_新20件下游体系对齐 + 候选池闭合",
        "base": "registry_v47（130 件十组，候选池 53 条全消化）",
        "done": [
            "全谱三视图与尺寸全表：77 → 130 行（v39 同源投影口径）",
            "尺寸台账：77 行 825 刻度 → 130 行 / %d 刻度" % dl["ticks_total"],
            "16 族矢量册：130 件三联 SVG 三视（新版独立目录）",
            "16 张独立工程图 SVG：%d 条 polyline / 130 件工程标注" % eng_polys,
            "站点 130 件可搜索谱系页（按 16 族 / 10 组双筛）",
            "历史 77 件口径的下游文件与页面全部原样保留，不改写",
        ],
        "table": {"count": t["count"], "bytes": t["bytes"],
                  "sha256": t["sha256"],
                  "old_77_triview_drift": t["old_77_triview_drift"]},
        "dims": {"count": dl["count"], "na_keys": dl["na_keys"],
                 "ticks_total": dl["ticks_total"]},
        "families": {"count": len(g), "counts": {k: len(v) for k, v in
                                                 sorted(g.items())},
                     "pages": fam_files, "svgs": eng_files,
                     "svg_polylines": eng_polys},
        "pages": [os.path.relpath(FAMINDEX, ROOT),
                  os.path.relpath(ENGINDEX, ROOT),
                  os.path.relpath(FORMSHTML, ROOT)],
        "history_untouched": True,
        "declaration": ("历史文件不改写、旧判据不放宽；三视同源 verts 极值投影；"
                        "2 件实测剖面轨标不适用不伪造刻度；"
                        "生成推断剖面非实测复原；不宣称 UV 已统一，不宣称审美提升"),
    }
    json.dump(man, open(MAN, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    return man


if __name__ == "__main__":
    m = build()
    print("table", m["table"]["count"], "drift", m["table"]["old_77_triview_drift"])
    print("dims", m["dims"]["count"], "ticks", m["dims"]["ticks_total"],
          "na", m["dims"]["na_keys"])
    print("families", m["families"]["count"], "svg polys",
          m["families"]["svg_polylines"])
    print("pages", m["pages"])
