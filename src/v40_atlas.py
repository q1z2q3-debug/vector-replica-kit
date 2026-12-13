#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v40_atlas.py — 方案 B：三视图深化 · 族谱矢量册（v4.0）

按 16 族导出**单文件零外链矢量三视册**：每族一页，逐件三联 SVG
（正视 / 侧视 / 俯视，沿用 v39.triview 同源投影口径），
并补 **UV 弧长对照**：等行距口径 v_eq=i/(n-1) vs 剖面累计弧长口径
v_arc=cumsum(ds)/sum(ds)，逐件记 max|v_arc-v_eq|，不抹平。

产物：
    docs/families.html                 16 族索引 + UV 口径汇总
    docs/families/<族>.html            16 个族谱矢量册
    examples/v40/uv_arc.json           77 件弧长口径表
    out/v40/v40_atlas.manifest.json    B 侧 manifest
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

TABLE = os.path.join(ROOT, "examples/v39/全谱三视图与尺寸全表.json")
REG = os.path.join(ROOT, "examples/v36/forms/registry_v36.json")
DOCS = os.path.join(ROOT, "docs")
FAMDIR = os.path.join(DOCS, "families")
INDEX = os.path.join(DOCS, "families.html")
UVJSON = os.path.join(ROOT, "examples/v40/uv_arc.json")
MANIFEST = os.path.join(ROOT, "out/v40/v40_atlas.manifest.json")
LEDGER = os.path.join(ROOT, "examples/v40/geometry_ledger.json")

SITE = "https://q1z2q3-debug.github.io/vector-replica-kit/"

CSS = """
:root{--bg:#f5f6f3;--ink:#22262c;--sub:#6b7280;--line:#e3e6e0;
 --red:#c0392b;--blue:#3b6ea8;--gold:#8a6d3b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
 font-family:-apple-system,BlinkMacSystemFont,"WenQuanYi Micro Hei",sans-serif;line-height:1.7}
.wrap{max-width:1080px;margin:0 auto;padding:16px}
header{padding:18px;background:#fff;border-bottom:1px solid var(--line)}
h1{font-size:20px;margin:0 0 4px}.sub{font-size:12px;color:var(--sub)}
nav{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}
nav a{font-size:11px;padding:6px 10px;border:1px solid var(--line);
 border-radius:6px;background:#fff;text-decoration:none}a{color:var(--blue)}
.grid{display:grid;grid-template-columns:repeat(2,1fr);gap:9px}
.card{background:#fff;border:1px solid var(--line);border-radius:8px;padding:10px 12px}
.f h3{font-size:13px;margin:0 0 2px}.k{font-size:10px;color:var(--sub)}
.d{font-size:11px;color:#42536b;margin-top:3px}.c{font-size:10px;color:var(--gold)}
svg{width:100%;height:auto;display:block;background:#fcfdfb;border:1px solid #eef0ea;
 border-radius:5px;margin-top:6px}
.note{font-size:11px;color:var(--gold);background:#fff;border:1px solid var(--line);
 border-radius:8px;padding:9px 12px;margin:10px 0}
footer{font-size:10px;color:var(--sub);text-align:center;padding:14px}
@media(max-width:700px){.grid{grid-template-columns:1fr}}
"""


def uv_arc(prof: list) -> dict:
    """等行距 vs 剖面累计弧长，逐件量化口径差（不抹平）。"""
    if not prof or len(prof) < 2:
        return {"delta": None, "n": len(prof or [])}
    ds, cum = [], 0.0
    for (t0, r0), (t1, r1) in zip(prof[:-1], prof[1:]):
        d = math.hypot(float(t1) - float(t0), float(r1) - float(r0))
        ds.append(d); cum += d
    if cum <= 0:
        return {"delta": 0.0, "n": len(prof)}
    v_arc, acc, delta = [], 0.0, 0.0
    for i in range(len(prof)):
        if i:
            acc += ds[i - 1]
        va, ve = acc / cum, i / (len(prof) - 1)
        v_arc.append(round(va, 5))
        delta = max(delta, abs(va - ve))
    return {"delta": round(delta, 5), "n": len(prof),
            "arc_len": round(cum, 5), "v_arc": v_arc[:6]}


def _norm(pts, w, h, pad=6):
    """逐件按自身极值归一（B45：固定画布中心会让宽口器溢出）。"""
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    sx = (w - 2 * pad) / max(x1 - x0, 1e-6)
    sy = (h - 2 * pad) / max(y1 - y0, 1e-6)
    s = min(sx, sy)
    ox = (w - (x1 - x0) * s) / 2 - x0 * s
    oy = (h - (y1 - y0) * s) / 2 - y0 * s
    return [(round(p[0] * s + ox, 2), round(p[1] * s + oy, 2))
            for p in pts]


def _svg_polyline(pts, color="#22262c", sw=1.1):
    return ('<polyline fill="none" stroke="%s" stroke-width="%s" '
            'stroke-linejoin="round" points="%s"/>'
            % (color, sw, " ".join("%s,%s" % p for p in pts)))


def _part_layer(geo: dict) -> dict:
    return geo["triview"]


def _fit(pts, w, h, pad=6):
    """归一变换以闭包返回，保证叠加层与外壳共用同一 s/ox/oy（B56）。"""
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    sx = (w - 2 * pad) / max(x1 - x0, 1e-6)
    sy = (h - 2 * pad) / max(y1 - y0, 1e-6)
    sc = min(sx, sy)
    ox = (w - (x1 - x0) * sc) / 2 - x0 * sc
    oy = (h - (y1 - y0) * sc) / 2 - y0 * sc
    return lambda p: (round(p[0] * sc + ox, 2), round(p[1] * sc + oy, 2))


def tri_svg(tv: dict, geo: dict | None = None) -> str:
    """三联：正视 / 侧视 / 俯视，各占 1/3 宽。
    geo 非空时叠加方案 A 的真实构件环（赭色），让 A 的成果回流可访问站点，
    而不是只停在 JSON 台账里（B20 旁挂盲点纪律）。
    叠加点与外壳点一起参与 fit，绝不各算一套归一（B56）。"""
    W, H = 240, 116
    cw = W // 3
    pl = _part_layer(geo) if geo else None
    out = ['<svg viewBox="0 0 %d %d" xmlns="http://www.w3.org/2000/svg">' % (W, H)]
    for i, name in enumerate(("front", "side")):
        d = tv[name]
        pts = d["left"] + d["right"][::-1]
        extra = []
        if pl:
            for seg0 in pl[name]:
                extra += [[seg0[0], seg0[1]], [seg0[2], seg0[3]]]
        fit = _fit(pts + extra, cw - 6, H - 6)
        out.append('<g transform="translate(%d,0)">' % (i * cw))
        out.append(_svg_polyline([fit(p) for p in pts]))
        for r in d["rings"]:
            out.append(_svg_polyline([fit([r[0], r[1]]), fit([r[2], r[3]])],
                                    "#8ba5c4", 0.7))
        if pl:
            for seg0 in pl[name]:
                out.append(_svg_polyline([fit([seg0[0], seg0[1]]),
                                         fit([seg0[2], seg0[3]])],
                                        "#c0392b", 1.4))
        out.append('<text x="4" y="11" font-size="7" fill="#8a6d3b">%s</text>'
                   % ("正视" if name == "front" else "侧视"))
        out.append('</g>')
    # 俯视：外壳环 + 构件环一起 fit
    top = tv["top"]["rings"]
    allp = [p for ring in top for p in ring]
    if pl:
        allp += [p for ring in pl["top"] for p in ring]
    out.append('<g transform="translate(%d,0)">' % (2 * cw))
    if allp:
        fit = _fit(allp, cw - 6, H - 6)
        step = len(top[0]) if top else 1
        n = [fit(p) for p in allp]
        k = 0
        for ring in top:
            seg = n[k:k + step]; k += step
            if seg:
                out.append(_svg_polyline(seg + [seg[0]], "#3b6ea8", 0.9))
        if pl:
            for ring in pl["top"]:
                seg = n[k:k + len(ring)]; k += len(ring)
                if seg:
                    out.append(_svg_polyline(seg + [seg[0]], "#c0392b", 1.4))
    out.append('<text x="4" y="11" font-size="7" fill="#8a6d3b">俯视</text></g>')
    out.append('</svg>')
    return "".join(out)


def family_page(fam: str, rows: list, uv: dict, geo: dict) -> str:
    cards = []
    for r in rows:
        u = uv[r["key"]]
        cards.append(
            '<div class="card f"><h3>%s</h3>'
            '<div class="k">%s · %s · %s</div>'
            '<div class="d">展开比 <b>%.4f</b> · 画幅 <b>%s</b>px'
            ' · UV弧长Δ <b>%s</b> · %s 棱</div>%s'
            '<div class="c">%s</div></div>'
            % (r["title"], r["key"], r["group_label"], r["interp"],
               r["unwrap_ratio"], r["h_px"],
               "不适用·实测剖面轨" if u["delta"] is None else "%.5f" % u["delta"],
               r["facets"] or "回转",
               tri_svg(r["triview"], geo.get(r["key"])),
               (r["caveat"] or "无 caveat（口径已闭合）")))
    return """<!doctype html><html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>族谱矢量册 · %s ｜ vector-replica-kit</title><style>%s</style></head><body>
<header><div class="wrap"><h1>族谱矢量册 · %s</h1>
<div class="sub">%d 件 · 三联矢量三视（正/侧/俯同源投影） · UV 弧长逐件对照 · 零外链</div>
<nav><a href="../families.html">← 16 族索引</a><a href="../index.html">门户</a>
<a href="../forms.html">77 器型谱</a><a href="../decision_report.html">决策汇报</a></nav>
</div></header><div class="wrap"><div class="grid">%s</div>
<div class="note">UV 口径：v_eq = i/(n−1) 等行距 vs v_arc = 累计剖面弧长 / 总弧长；
逐件给 max|v_arc − v_eq|，<b>只记录不抹平</b>；
无参数化 profile 的实测剖面轨标「不适用」，不伪造 Δ。展开比按 2πr/H，画幅 = 2048 / 展开比。
棱器外接圆与边向投影差按 cos(π/n) 如实记录。
赭色线段 = 方案 A 补的<b>真实构件环</b>（外壳 verts 一个不动）。
三视由同一 verts 极值投影，
俯视只取代表环。剖面为生成推断，非逐件实测复原。</div></div>
<footer>vector-replica-kit · v40_atlas.py 生成 · MIT</footer></body></html>
""" % (fam, CSS, fam, len(rows), "".join(cards))


def index_page(groups: dict, uv: dict, rows: list) -> str:
    deltas = [uv[k]["delta"] for k in uv if uv[k]["delta"] is not None]
    na = [k for k in uv if uv[k]["delta"] is None]
    cards = []
    for fam in sorted(groups):
        rs = groups[fam]
        ds = [uv[r["key"]]["delta"] for r in rs
              if uv[r["key"]]["delta"] is not None]
        cards.append(
            '<div class="card"><h3><a href="families/%s.html">%s</a></h3>'
            '<div class="k">%d 件 · UVΔ %.5f–%.5f</div>'
            '<div class="d">%s</div></div>'
            % (fam, fam, len(rs), min(ds) if ds else 0,
               max(ds) if ds else 0,
               " · ".join(r["title"] for r in rs[:3]) +
               (" …" if len(rs) > 3 else "")))
    return """<!doctype html><html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>族谱矢量册 · 16 族 ｜ vector-replica-kit</title><style>%s</style></head><body>
<header><div class="wrap"><h1>族谱矢量册 · 16 族</h1>
<div class="sub">%d 器型 / %d 族 · 每族一个单文件零外链矢量三视册 · UV 弧长对照</div>
<nav><a href="index.html">门户</a><a href="forms.html">77 器型谱</a>
<a href="engineering.html">族谱工程图 · 矢量导出</a>
<a href="decision_report.html">决策汇报</a><a href="%s">GitHub Pages</a></nav>
</div></header><div class="wrap"><div class="grid">%s</div>
<div class="note">全谱 UV 弧长Δ 范围 <b>%.5f – %.5f</b>（%d / %d 件有参数化剖面；
%d 件实测剖面轨不适用：%s）；
等行距与弧长参数化的差是真实口径差，<b>不缩回等分、不宣称已统一</b>。
8 条口径类 caveat 由本册逐件 Δ 与全表实测值闭合；6 件几何类由方案 A 补真实环线。</div></div>
<footer>vector-replica-kit · v40_atlas.py 生成 · MIT</footer></body></html>
""" % (CSS, len(rows), len(groups), SITE, "".join(cards),
       min(deltas), max(deltas), len(deltas), len(rows),
       len(na), "、".join(na))


def build() -> dict:
    with open(TABLE, encoding="utf-8") as f:
        rows = json.load(f)["rows"]
    with open(REG, encoding="utf-8") as f:
        reg = {c["key"]: c for c in json.load(f)["cases"]}
    uv = {r["key"]: uv_arc(reg.get(r["key"], {}).get("profile"))
          for r in rows}
    L = json.load(open(LEDGER, encoding="utf-8"))
    geo = {x["key"]: x["geometry"] for x in L["items"]
           if x["disposition"] == "geometric"}
    groups = {}
    for r in rows:
        groups.setdefault(r["family"], []).append(r)
    os.makedirs(FAMDIR, exist_ok=True)
    pages = {}
    for fam, rs in sorted(groups.items()):
        h = family_page(fam, rs, uv, geo)
        p = os.path.join(FAMDIR, fam + ".html")
        with open(p, "w", encoding="utf-8") as f:
            f.write(h)
        pages[fam] = {"path": os.path.relpath(p, ROOT),
                      "bytes": len(h.encode()),
                      "count": len(rs),
                      "sha256": hashlib.sha256(h.encode()).hexdigest()}
    idx = index_page(groups, uv, rows)
    with open(INDEX, "w", encoding="utf-8") as f:
        f.write(idx)
    os.makedirs(os.path.dirname(UVJSON), exist_ok=True)
    with open(UVJSON, "w", encoding="utf-8") as f:
        na = [k for k in uv if uv[k]["delta"] is None]
        json.dump({"version": "4.0", "kind": "uv_arc_comparison",
                   "count": len(uv), "applicable": len(uv) - len(na),
                   "not_applicable": na,
                   "criterion": "v_arc=cumsum(ds)/sum(ds) vs v_eq=i/(n-1)",
                   "declaration": ("等行距与弧长口径差逐件记录，不抹平、不缩回等分；"
                                   "B55：meiping/gourd 是 v3.8 逐行实测剖面轨，"
                                   "registry 无参数化 profile，弧长口径不适用，如实登记不伪造 Δ"),
                   "rows": uv}, f, ensure_ascii=False, indent=2)
    # 零外链自检
    ext = []
    for p, h in [(INDEX, idx)] + [
            (os.path.join(ROOT, v["path"]), family_page(fam, groups[fam], uv, geo))
            for fam, v in pages.items()]:
        if "<script src=" in h or "<link rel=\"stylesheet\"" in h or "https://cdn" in h:
            ext.append(os.path.relpath(p, ROOT))
    if ext:
        raise SystemExit("零外链自检失败：" + str(ext))
    m = {"version": "4.0", "track": "B",
         "families": len(groups), "pages": pages,
         "index_bytes": len(idx.encode()),
         "uv_json": os.path.relpath(UVJSON, ROOT),
         "uv_count": len(uv),
         "uv_applicable": len(uv) - len([k for k in uv if uv[k]["delta"] is None]),
         "uv_not_applicable": [k for k in uv if uv[k]["delta"] is None],
         "uv_delta_range": [min(x["delta"] for x in uv.values()
                                if x["delta"] is not None),
                            max(x["delta"] for x in uv.values()
                                if x["delta"] is not None)],
         "offline": {"external_refs": 0, "ok": True},
         "geometric_overlay": sorted(geo),
         "declaration": ("16 族单文件矢量三视册；UV 弧长Δ 逐件记录不抹平；"
                         "6 件方案 A 构件环以赭色叠加回流站点；零外链无 CDN")}
    os.makedirs(os.path.dirname(MANIFEST), exist_ok=True)
    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=2)
    return m


if __name__ == "__main__":
    d = build()
    print(json.dumps({k: d[k] for k in
                      ("families", "index_bytes", "uv_count",
                       "uv_delta_range", "offline")},
                     ensure_ascii=False, indent=2))
    for fam, p in d["pages"].items():
        print(" page", fam, p["count"], p["bytes"])
