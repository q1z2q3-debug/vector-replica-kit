#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v42_export.py — 方案 A：族谱册工程化导出（v4.2）

把 v4.0 已上线的 16 族内联 SVG 册，导出成**可分发的独立矢量文件**
与逐族工程图页链：

- docs/engineering/<族>.svg ×16：合法独立 SVG（XML 头 / xmlns / viewBox /
  无脚本无外链），每族一张，逐件三联三视（正 / 侧 / 俯，沿用 v39 同源
  投影口径）+ 工程标注行（展开比 / 画幅 / 棱数 / UV 弧长Δ / caveat）
- docs/engineering.html：16 族工程图索引，链到矢量文件，含打印说明
- 站点门户与族谱索引接入导航

口径另立（决策卡 risk 如实落地）：这些 .svg 是**独立文件**，
不是单文件零外链 HTML；UV 弧长Δ 与 meiping / gourd 两件
「实测剖面轨不适用」仍逐件记录、不抹平、不宣称 UV 已统一；
构件环叠加层与外壳共用同一归一变换（B56 纪律）。

产物：docs/engineering/、docs/engineering.html、
      examples/v42/export_manifest.json、out/v42/v42.manifest.json
"""
from __future__ import annotations

import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import v40_atlas as atlas          # noqa: E402  复用 _fit / uv_arc 口径

TABLE = os.path.join(ROOT, "examples/v39/全谱三视图与尺寸全表.json")
import v43a_anchors as a43    # noqa: E402  B45：下游读最新锚点台账
LEDGER = os.path.join(ROOT, "examples/v43/anchors_ledger.json")
UVJSON = os.path.join(ROOT, "examples/v40/uv_arc.json")
EXDIR = os.path.join(ROOT, "docs", "engineering")
INDEX = os.path.join(ROOT, "docs", "engineering.html")
EXMAN = os.path.join(ROOT, "examples", "v42", "export_manifest.json")
MANIFEST = os.path.join(ROOT, "out", "v42", "v42.manifest.json")
DIMS = os.path.join(ROOT, "examples", "v43", "dims_ledger.json")
PRINT_INDEX = os.path.join(ROOT, "docs", "engineering_dims.html")

W = 1200                 # SVG 画布宽
CARD_H = 168             # 每件一行
HEAD_H = 138             # 族头部（v4.3 增加尺寸体系口径行）
PAD = 18


def esc(s) -> str:
    return (str(s if s is not None else "—")
            .replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _fit(pts, w, h, pad=6):
    """与 v40_atlas._fit 同口径：叠加层与外壳共用同一变换（B56）。"""
    return atlas._fit(pts, w, h, pad)


def _poly(pts, color="#22262c", sw=1.2, dash=None):
    d = (' stroke-dasharray="%s"' % dash) if dash else ""
    return ('<polyline fill="none" stroke="%s" stroke-width="%s" '
            'stroke-linejoin="round" stroke-linecap="round"%s points="%s"/>'
            % (color, sw, d, " ".join("%s,%s" % p for p in pts)))


def tri_group(tv: dict, geo: dict | None, ox: float, oy: float,
              cw: float = 300, ch: float = 140) -> str:
    """三联三视 group：正 / 侧 / 俯，每格 cw/3 宽；
    构件环（赭色）与外壳点一起 fit，绝不各算一套归一。"""
    vw = cw / 3
    out = ['<g transform="translate(%s,%s)">' % (ox, oy)]
    pl = geo["triview"] if geo else None
    for k, name in enumerate(("front", "side")):
        d = tv[name]
        pts = d["left"] + d["right"][::-1]
        extra = []
        if pl:
            for s in pl[name]:
                extra += [[s[0], s[1]], [s[2], s[3]]]
        fit = _fit(pts + extra, vw - 8, ch - 8)
        gx = k * vw
        out.append('<g transform="translate(%s,0)">' % gx)
        out.append('<rect x="1" y="1" width="%s" height="%s" fill="#fcfdfb" '
                   'stroke="#e8eae5"/>' % (vw - 2, ch - 2))
        out.append(_poly([fit(p) for p in pts], "#2b3038", 1.4))
        for r in d["rings"]:
            out.append(_poly([fit([r[0], r[1]]), fit([r[2], r[3]])],
                            "#8ba5c4", 0.8))
        if pl:
            for s in pl[name]:
                out.append(_poly([fit([s[0], s[1]]), fit([s[2], s[3]])],
                                "#c0392b", 1.8))
        out.append('<text x="5" y="13" font-size="9" fill="#8a6d3b">%s</text>'
                   % ("正视" if name == "front" else "侧视"))
        out.append('</g>')
    # 俯视
    top = tv["top"]["rings"]
    allp = [p for ring in top for p in ring]
    if pl:
        allp += [p for ring in pl["top"] for p in ring]
    gx = 2 * vw
    out.append('<g transform="translate(%s,0)">' % gx)
    out.append('<rect x="1" y="1" width="%s" height="%s" fill="#fcfdfb" '
               'stroke="#e8eae5"/>' % (vw - 2, ch - 2))
    if allp:
        fit = _fit(allp, vw - 8, ch - 8)
        n = [fit(p) for p in allp]
        step = len(top[0]) if top else 1
        k = 0
        for ring in top:
            seg = n[k:k + step]; k += step
            if seg:
                out.append(_poly(seg + [seg[0]], "#3b6ea8", 1.0))
        if pl:
            for ring in pl["top"]:
                seg = n[k:k + len(ring)]; k += len(ring)
                if seg:
                    out.append(_poly(seg + [seg[0]], "#c0392b", 1.6))
    out.append('<text x="5" y="13" font-size="9" fill="#8a6d3b">俯视</text>')
    out.append('</g></g>')
    return "".join(out)


def dim_band(r: dict, d: dict | None, x0: float, y0: float,
             width: float = 810) -> str:
    """v4.3 B 轨：可量尺寸带。全部用 line / text / rect，
    **不新增 polyline**，以免破坏 v4.2 的 polyline 精确预算断言。

    - 直径尺寸线：画长按该件自身极值归一，标 2·rmax 数值
    - 器高标注：H 由 2π·rmax ÷ 展开比反推（与全表口径自洽）
    - 剖面弧长刻度：按 v_arc 累计弧长画不等距刻度，非等行距
    - 实测剖面轨无参数化 profile：标「不适用」，不伪造刻度（B55 口径延续）
    """
    if d is None:
        return ""
    out = ['<g class="dims" font-family="sans-serif">']
    # 直径尺寸线（水平，双向箭头）
    x1 = x0 + 260
    yy = y0 + 18
    out.append('<line x1="%s" y1="%s" x2="%s" y2="%s" '
               'stroke="#42536b" stroke-width="1"/>' % (x0, yy, x1, yy))
    for xx, sgn in ((x0, 1), (x1, -1)):
        out.append('<line x1="%s" y1="%s" x2="%s" y2="%s" '
                   'stroke="#42536b" stroke-width="1"/>'
                   % (xx, yy, xx + 7 * sgn, yy - 3))
        out.append('<line x1="%s" y1="%s" x2="%s" y2="%s" '
                   'stroke="#42536b" stroke-width="1"/>'
                   % (xx, yy, xx + 7 * sgn, yy + 3))
    out.append('<text x="%s" y="%s" font-size="10" fill="#42536b">'
               '⌀ 2·rmax = %.2f（模型单位）</text>' % (x0 + 6, yy - 7,
                                                     d["diam"]))
    # 器高标注（竖线示意 + 数值）
    hx, hy0, hy1 = x0 + 280, y0 + 4, y0 + 46
    out.append('<line x1="%s" y1="%s" x2="%s" y2="%s" '
               'stroke="#42536b" stroke-width="1"/>' % (hx, hy0, hx, hy1))
    for yv in (hy0, hy1):
        out.append('<line x1="%s" y1="%s" x2="%s" y2="%s" '
                   'stroke="#42536b" stroke-width="1"/>' % (hx - 3, yv,
                                                           hx + 3, yv))
    out.append('<text x="%s" y="%s" font-size="10" fill="#42536b">'
               'H = %.2f · 画幅 %spx</text>'
               % (hx + 9, y0 + 30, d["H_model"], d["h_px"]))
    # 剖面弧长刻度（按 v_arc，不等距）
    sx, sw = x0 + 470, 300
    sy = y0 + 22
    out.append('<line x1="%s" y1="%s" x2="%s" y2="%s" '
               'stroke="#3b6ea8" stroke-width="1"/>' % (sx, sy, sx + sw, sy))
    if d["na"] or not d["v_arc_full"]:
        out.append('<rect x="%s" y="%s" width="%s" height="16" fill="none" '
                   'stroke="#8a6d3b" stroke-dasharray="3,2"/>'
                   % (sx, sy - 9, sw))
        out.append('<text x="%s" y="%s" font-size="10" fill="#8a6d3b">'
                   '弧长刻度不适用·实测剖面轨（无参数化 profile，不伪造刻度）</text>'
                   % (sx, y0 + 46))
    else:
        for t in d["ticks"]:
            xx = sx + sw * t
            out.append('<line x1="%.2f" y1="%s" x2="%.2f" y2="%s" '
                       'stroke="#3b6ea8" stroke-width="1"/>'
                       % (xx, sy - 7, xx, sy + 7))
        out.append('<text x="%s" y="%s" font-size="10" fill="#3b6ea8">'
                   '剖面弧长刻度 v_arc（累计弧长，非等行距）· arc_len %.4f</text>'
                   % (sx, y0 + 46, d["arc_len"]))
    out.append('<text x="%s" y="%s" font-size="9" fill="#6b7280">'
               '尺寸线按该件自身极值归一，不跨件等比；单位模型单位（非毫米）；'
               'H 由 2π·rmax ÷ 展开比反推</text>' % (x0, y0 + 62))
    out.append('</g>')
    return "".join(out)


def family_svg(fam: str, rows: list, uv: dict, geo: dict) -> str:
    """一族一张独立矢量工程图：逐件三联 + 工程标注行。"""
    H = HEAD_H + len(rows) * CARD_H + 40
    dims = (json.load(open(DIMS, encoding="utf-8"))["rows"]
            if os.path.exists(DIMS) else {})
    ds = [uv[r["key"]]["delta"] for r in rows
          if uv[r["key"]]["delta"] is not None]
    na = [r["key"] for r in rows if uv[r["key"]]["delta"] is None]
    out = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
        'viewBox="0 0 %d %d" version="1.1">' % (W, H, W, H),
        '<title>%s · 族谱矢量工程图</title>' % esc(fam),
        '<desc>vector-replica-kit v4.2 导出；三视由同一 verts 极值投影；'
        'UV 弧长Δ 逐件记录不抹平；赭色为方案 A 推断构件环。</desc>',
        '<rect width="100%" height="100%" fill="#f5f6f3"/>',
        '<text x="%d" y="34" font-size="21" fill="#22262c" '
        'font-family="sans-serif">族谱矢量工程图 · %s</text>' % (PAD, esc(fam)),
        '<text x="%d" y="56" font-size="12" fill="#6b7280" '
        'font-family="sans-serif">%d 件 · 三联三视（正 / 侧 / 俯同源投影） · '
        'UV 弧长Δ %.5f–%.5f（%d 件适用）%s</text>'
        % (PAD, len(rows), min(ds) if ds else 0, max(ds) if ds else 0,
           len(ds), (" · %d 件实测剖面轨不适用：%s" %
                     (len(na), esc("、".join(na)))) if na else ""),
        '<text x="%d" y="78" font-size="11" fill="#8a6d3b" '
        'font-family="sans-serif">展开比按 2πr/H，画幅 = 2048 / 展开比；'
        '棱器投影差按 cos(π/n) 如实记录；赭色线段 = 推断构件环（外壳 verts 一个不动）。'
        '</text>' % PAD,
        '<text x="%d" y="98" font-size="11" fill="#6b7280" '
        'font-family="sans-serif">口径：UV 等行距 v_eq 与弧长 v_arc 的差逐件并列，'
        '不缩回等分、不宣称 UV 已统一；剖面为生成推断，非逐件实测复原。</text>' % PAD,
        '<text x="%d" y="120" font-size="10" fill="#42536b" '
        'font-family="sans-serif">v4.3 尺寸体系：直径尺寸线 / 器高反推值 / '
        '剖面弧长不等距刻度；尺寸线按该件自身极值归一，单位模型单位（非毫米）。</text>' % PAD,
        '<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#e3e6e0"/>'
        % (PAD, HEAD_H - 8, W - PAD, HEAD_H - 8),
    ]
    for i, r in enumerate(rows):
        y = HEAD_H + i * CARD_H
        out.append('<rect x="%d" y="%d" width="%d" height="%d" '
                   'fill="#ffffff" stroke="#e3e6e0" rx="7"/>'
                   % (PAD, y, W - 2 * PAD, CARD_H - 10))
        u = uv[r["key"]]
        delta = ("不适用·实测剖面轨" if u["delta"] is None
                 else "%.5f" % u["delta"])
        out.append('<text x="%d" y="%d" font-size="14" fill="#22262c" '
                   'font-family="sans-serif">%s</text>'
                   % (PAD + 10, y + 20, esc(r["title"])))
        out.append('<text x="%d" y="%d" font-size="10" fill="#6b7280" '
                   'font-family="sans-serif">%s · %s · %s · %s · %s 棱</text>'
                   % (PAD + 10, y + 36, esc(r["key"]),
                      esc(r["group_label"]), esc(r["family"]),
                      esc(r["interp"]), r["facets"] or "回转"))
        out.append('<text x="%d" y="%d" font-size="11" fill="#42536b" '
                   'font-family="sans-serif">展开比 %.4f · 画幅 %spx · '
                   'UV 弧长Δ %s · 接缝 %s · 三视同源 %s</text>'
                   % (PAD + 10, y + 54, r["unwrap_ratio"], r["h_px"], delta,
                      "—" if r["seam"] is None else "%.4f" % r["seam"],
                      "✓" if r["triview_ok"] else "✗"))
        cav = r["caveat"] or "无 caveat（口径已闭合）"
        out.append('<text x="%d" y="%d" font-size="10" fill="#8a6d3b" '
                   'font-family="sans-serif">口径：%s</text>'
                   % (PAD + 10, y + 70, esc(cav[:90])))
        out.append(dim_band(r, dims.get(r["key"]),
                            PAD + 10, y + 80, 810))
        out.append(tri_group(r["triview"], geo.get(r["key"]),
                             W - PAD - 320, y + 10, 300, 140))
        # 右侧注释列：说明三联位置
        out.append('<text x="%d" y="%d" font-size="9" fill="#6b7280" '
                   'font-family="sans-serif">正 / 侧 / 俯</text>'
                   % (W - PAD - 320, y + 156))
    out.append('<text x="%d" y="%d" font-size="10" fill="#6b7280" '
               'font-family="sans-serif">vector-replica-kit v4.3 · '
               'v42_export.py + v43b_dims.py 生成 · MIT · 独立矢量文件（非单文件 HTML）· '
               '打印 100%% 缩放 / 1 SVG = 1 族 / 单位模型单位</text>'
               % (PAD, H - 14))
    out.append('</svg>')
    return "\n".join(out) + "\n"


def index_html(pages: dict, uv: dict) -> str:
    deltas = [v["delta"] for v in uv["rows"].values()
              if v["delta"] is not None]
    cards = []
    for fam in sorted(pages):
        p = pages[fam]
        cards.append(
            '<div class="card"><h3><a href="engineering/%s">%s</a></h3>'
            '<div class="k">%d 件 · %d KB · %s</div>'
            '<div class="d">UVΔ %.5f–%.5f · 构件环叠加 %d 件</div>'
            '<div class="c">sha256 %s…</div></div>'
            % (p["href"], esc(fam), p["count"],
               round(p["bytes"] / 1024), p["path"].split("/")[-1],
               p["uv_min"] if p["uv_min"] is not None else 0,
               p["uv_max"] if p["uv_max"] is not None else 0,
               p["geo"], p["sha256"][:12]))
    return """<!doctype html><html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>族谱工程图 · 16 族矢量导出 ｜ vector-replica-kit</title><style>
:root{--bg:#f5f6f3;--ink:#22262c;--sub:#6b7280;--line:#e3e6e0;--blue:#3b6ea8;--gold:#8a6d3b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
 font-family:-apple-system,"WenQuanYi Micro Hei",sans-serif;line-height:1.7}
.wrap{max-width:1000px;margin:0 auto;padding:16px}
header{padding:18px;background:#fff;border-bottom:1px solid var(--line)}
h1{font-size:20px;margin:0 0 4px}.sub{font-size:12px;color:var(--sub)}
nav{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}
nav a{font-size:11px;padding:6px 10px;border:1px solid var(--line);
 border-radius:6px;background:#fff;text-decoration:none}a{color:var(--blue)}
.grid{display:grid;grid-template-columns:repeat(2,1fr);gap:9px}
.card{background:#fff;border:1px solid var(--line);border-radius:8px;padding:10px 12px}
.card h3{font-size:13px;margin:0 0 2px}.k{font-size:10px;color:var(--sub)}
.d{font-size:11px;color:#42536b;margin-top:3px}.c{font-size:10px;color:var(--gold)}
.note{font-size:11px;color:var(--gold);background:#fff;border:1px solid var(--line);
 border-radius:8px;padding:9px 12px;margin:10px 0}
footer{font-size:10px;color:var(--sub);text-align:center;padding:14px}
@media(max-width:700px){.grid{grid-template-columns:1fr}}
</style></head><body>
<header><div class="wrap"><h1>族谱工程图 · 16 族矢量导出</h1>
<div class="sub">%d 族 · 77 件三联三视 + 工程标注 · 独立可分发的 SVG 文件链</div>
<nav><a href="index.html">门户</a><a href="families.html">16 族矢量册</a>
<a href="engineering_dims.html">打印版索引</a><a href="forms.html">77 器型谱</a>
<a href="decision_report.html">决策汇报</a></nav>
</div></header><div class="wrap"><div class="grid">%s</div>
<div class="note"><b>口径另立</b>：本链产物是<b>独立 .svg 矢量文件</b>，
不是单文件零外链 HTML；点链接可在浏览器打开、可打印、可导入矢量软件。
全谱 UV 弧长Δ <b>%.5f – %.5f</b>（%d 件适用；
meiping / gourd 两件实测剖面轨<b>不适用</b>，逐件标注、不伪造 Δ）。
三视由同一 verts 极值投影，俯视只取代表环；赭色为推断构件环，
与外壳共用同一归一变换（B56）。<b>不宣称 UV 已统一，不宣称审美提升。</b><br>
v4.3 尺寸体系深化：每件补直径尺寸线、器高反推值（2π·rmax ÷ 展开比）、
剖面弧长<b>不等距</b>刻度与画幅数值；尺寸线按该件自身极值归一、不跨件等比；
单位模型单位（非毫米）。<a href="engineering_dims.html">打印版索引</a>
给出 100%% 缩放 / 1 SVG = 1 族的打印口径；实测剖面轨 2 件标「不适用」、不伪造刻度。</div>
</div><footer>vector-replica-kit · v42_export.py 生成 · MIT</footer></body></html>
""" % (len(pages), "".join(cards), min(deltas), max(deltas), len(deltas))


def build() -> dict:
    table = json.load(open(TABLE, encoding="utf-8"))
    rows = table["rows"]
    U = json.load(open(UVJSON, encoding="utf-8"))
    uv = U["rows"]
    geo = a43.geo_view()
    groups = {}
    for r in rows:
        groups.setdefault(r["family"], []).append(r)
    groups = {k: sorted(v, key=lambda x: x["key"])
              for k, v in groups.items()}
    os.makedirs(EXDIR, exist_ok=True)
    os.makedirs(os.path.dirname(EXMAN), exist_ok=True)
    os.makedirs(os.path.dirname(MANIFEST), exist_ok=True)

    pages = {}
    for fam in sorted(groups):
        rs = groups[fam]
        svg = family_svg(fam, rs, uv, geo)
        # 文件名沿用族谱册同名（含空格与 ·），编码成 URL 可用形式
        fn = fam + ".svg"
        p = os.path.join(EXDIR, fn)
        with open(p, "w", encoding="utf-8") as f:
            f.write(svg)
        b = svg.encode("utf-8")
        ds = [uv[r["key"]]["delta"] for r in rs
              if uv[r["key"]]["delta"] is not None]
        pages[fam] = {
            "path": os.path.relpath(p, ROOT),
            "href": fn.replace(" ", "%20").replace("·", "%C2%B7"),
            "count": len(rs), "bytes": len(b), "sha256": _sha(b),
            "uv_min": min(ds) if ds else None,
            "uv_max": max(ds) if ds else None,
            "uv_na": [r["key"] for r in rs if uv[r["key"]]["delta"] is None],
            "geo": len([r for r in rs if r["key"] in geo]),
            "polylines": svg.count("<polyline"),
        }
    idx = index_html(pages, U)
    with open(INDEX, "w", encoding="utf-8") as f:
        f.write(idx)
    # 零外链自检：SVG 不得有真 http(s) 引用 / script / 外部 image。
    # B61：xmlns="http://www.w3.org/2000/svg" 是 XML 命名空间不是外链
    # （与 B54 / core.page.HOUSE_HOSTS 同族），首版把 16 族全判失败。
    bad = []
    for fam, p in pages.items():
        h = open(os.path.join(ROOT, p["path"]), encoding="utf-8").read()
        refs = [u for u in __import__("re").findall(
            r'https?://[^\s"\'<>)]+', h)
            if "www.w3.org" not in u]
        if (refs or "<script" in h or "<image" in h or
                not h.startswith('<?xml version="1.0"')):
            bad.append((fam, refs[:2]))
    if bad:
        raise SystemExit("独立 SVG 零外链/格式自检失败：" + str(bad))
    ex = {
        "version": "4.2", "kind": "family_vector_export",
        "families": len(pages),
        "forms": sum(p["count"] for p in pages.values()),
        "polylines": sum(p["polylines"] for p in pages.values()),
        "pages": pages,
        "index": os.path.relpath(INDEX, ROOT),
        "index_bytes": len(idx.encode()),
        "uv_applicable": U["applicable"],
        "uv_not_applicable": U["not_applicable"],
        "geometric_overlay": sorted(geo),
        "offline": {"external_refs": 0, "ok": True},
        "declaration": ("16 张独立 SVG 矢量工程图；三视同源投影；"
                        "UV 弧长Δ 逐件记录不抹平、2 件实测剖面轨标不适用；"
                        "构件环与外壳共用同一归一变换；"
                        "导出物是独立矢量文件而非单文件 HTML，口径另立"),
    }
    with open(EXMAN, "w", encoding="utf-8") as f:
        json.dump(ex, f, ensure_ascii=False, indent=2)
    man = {"version": "4.2", "track": "A",
           "method": "family_atlas_vector_export + engineering_index",
           "base": "v4.1 主 3D 页 / v4.0 16 族内联 SVG 册",
           "done_this_round": [
               "16 族内联 SVG 册导出为 16 张独立可分发的矢量工程图",
               "逐件三联三视 + 展开比/画幅/棱数/UV弧长Δ/接缝/caveat 工程标注",
               "构件环赭色叠加与外壳共用同一归一变换（B56 口径延续）",
               "docs/engineering.html 索引与站点导航接入",
               "2 件实测剖面轨逐件标不适用，不伪造 Δ",
           ],
           "export": ex,
           "declaration": ex["declaration"]}
    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    return man


if __name__ == "__main__":
    m = build()
    e = m["export"]
    print("families %d | forms %d | polylines %d | index %d KB" %
          (e["families"], e["forms"], e["polylines"],
           e["index_bytes"] // 1024))
    for fam, p in e["pages"].items():
        print(" ", fam, p["count"], "件", p["bytes"],
              "B |", p["polylines"], "polylines | geo", p["geo"])
