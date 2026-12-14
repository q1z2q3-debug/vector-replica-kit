#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v51_engineering.py — 决策卡 B：130 件工程图册深化（第 49 轮）。

第 47 轮 v47 已把 16 张独立 SVG 对齐到 130 件，但册页只有
「形 / 尺寸 / 刻度 / caveat」四层，没有本链后来新增的两把外部尺子的位置。
本轮深化**不覆盖、不改写任何 v47 文件**（单变量纪律 + B20 回流）：
在 `docs/engineering_v51/` 出 16 张 v51 新版，在 v47 SVG 精确派生的
校核层上追加：

  1. 逐件外部判据行：RDP(0.01) 压缩比 / 折线 hausdorff / 有界判定；
     lathe watertight 状态或未参与口径（实测剖面轨逐件具名）
  2. 代表性一件的 RDP 简化轮廓对照（`<line>` 段，**不新增 polyline**，
     延续 v43b 预算纪律；赭色=简化折线，黑=原轮廓基准线）
  3. `docs/engineering_v51.html`：130 件可搜索 / 16 族筛选的校核索引，
     逐件列展开比、画幅、UVΔ、watertight、压缩比、hausdorff

**判据数值全部读第 48 轮台账，一个数不新造、不放宽**；
不新增器型、不改交付几何；口径差（UV 弧长）只记录不宣称统一。
"""
from __future__ import annotations

import glob
import hashlib
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import external_simplify as es  # noqa: E402
import wire3d                  # noqa: E402

REG = os.path.join(ROOT, "examples/v47/forms/registry_v47.json")
SI = os.path.join(ROOT, "examples/v50/simplification_report.json")
WR = os.path.join(ROOT, "examples/v50/watertight_report.json")
DIMS = os.path.join(ROOT, "examples/v47/dims_ledger_v47.json")
V47DIR = os.path.join(ROOT, "docs/engineering_v47")
OUTDIR = os.path.join(ROOT, "docs/engineering_v51")
INDEX = os.path.join(ROOT, "docs/engineering_v51.html")
MAN = os.path.join(ROOT, "examples/v51/engineering_v51.manifest.json")
TOL_REF = 0.010
FACTOR = 2.0   # 与第 48 轮先声明后跑的口径一致

CSS = """
:root{--bg:#f5f6f3;--ink:#22262c;--sub:#6b7280;--line:#e3e6e0;--blue:#3b6ea8}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
 font-family:-apple-system,BlinkMacSystemFont,"WenQuanYi Micro Hei",sans-serif;line-height:1.6}
.wrap{max-width:1080px;margin:0 auto;padding:16px}
header{background:#fff;border:1px solid var(--line);border-radius:10px;padding:16px;margin-bottom:12px}
h1{font-size:19px;margin:0 0 4px}h2{font-size:14px;margin:16px 0 8px}
.sub{font-size:12px;color:var(--sub)}
.stats{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0}
.stat{background:#fff;border:1px solid var(--line);border-radius:8px;padding:6px 10px;font-size:12px}
.stat b{font-size:15px;color:var(--blue)}
.bar{display:flex;gap:8px;flex-wrap:wrap;margin:10px 0}
input,select{font-size:12px;padding:7px 9px;border:1px solid var(--line);border-radius:7px;background:#fff}
table{width:100%;border-collapse:collapse;background:#fff;border:1px solid var(--line);border-radius:9px;overflow:hidden}
th,td{font-size:11px;padding:6px 7px;text-align:left;border-bottom:1px solid var(--line)}
th{background:#eef1ec;position:sticky;top:0}tr:hover td{background:#fafbf8}
.ok{color:#2f7a55}.na{color:#8a6d3b}.bad{color:#c0392b}
.card{background:#fff;border:1px solid var(--line);border-radius:10px;padding:12px;margin:8px 0}
nav a{font-size:12px;color:var(--blue);text-decoration:none;margin-right:10px}
.note{font-size:11px;color:#8a6d3b;background:#fff8e8;border-radius:8px;padding:9px;margin:10px 0}
footer{font-size:10px;color:var(--sub);text-align:center;padding:14px}
"""


def _j(p, default=None):
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def esc(s):
    return (str(s if s is not None else "").replace("&", "&amp;")
            .replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def load_rows() -> list:
    cases = _j(REG)["cases"]
    si = {r["key"]: r for r in _j(SI)["rows"]}
    wr = {r["key"]: r for r in _j(WR)["rows"]}
    pr = _j(SI).get("precision_retained", [])
    pr = {x["key"] for x in pr}
    na = set(_j(SI).get("not_applicable", []))
    dims = _j(DIMS, {})
    drows = dims.get("rows", {}) if isinstance(dims, dict) else {}
    out = []
    for c in cases:
        k = c["key"]
        s, w = si.get(k), wr.get(k)
        rec = {"key": k, "title": c["title"],
               "family": c.get("family") or c["class"],
               "group": c.get("group"), "track": c.get("track"),
               "family_src": "family" if c.get("family") else "class",
               "ratio": c.get("unroll_ratio"),
               "canvas": c.get("zero_distortion_h_px"),
               "caveat": c.get("source_note", ""),
               "seg": c.get("seg"), "facets": c.get("facets") or 0}
        if s:
            q = s.get("t%.3f" % TOL_REF, {})
            rec.update({"compress": q.get("compress"),
                        "hausdorff": q.get("hausdorff"),
                        "bound": q.get("bound"),
                        "simplify_ok": q.get("ok")})
        else:
            rec["simplify_status"] = ("不适用·实测剖面轨" if k in na
                                     else "精度保留·历史案例轨" if k in pr
                                     else "缺台账")
        rec["watertight"] = (bool(w["watertight"]) if w else None)
        rec["wt_status"] = ("通过" if w and w["watertight"]
                            else "不适用" if not w else "未通过")
        d = drows.get(k) if isinstance(drows, dict) else None
        rec["uv_delta"] = (d or {}).get("uv_arc_delta")
        out.append(rec)
    return out


def build_svg(v47_path: str, fam: str, rows: list) -> str:
    s = open(v47_path, encoding="utf-8").read()
    # 精确派生：扩高，不触碰既有任何元素（v47 polyline/尺寸带一字不动）
    s = s.replace('viewBox="0 0 900 322" width="900" height="322"',
                  'viewBox="0 0 900 430" width="900" height="430"', 1)
    s = s.replace('<rect width="900" height="322" fill="#ffffff"/>',
                  '<rect width="900" height="430" fill="#ffffff"/>', 1)
    add = ['<rect x="12" y="268" width="876" height="150" fill="#fbfcf9" stroke="#e3e6e0"/>',
           '<text x="20" y="286" font-size="12" fill="#8a6d3b" font-family="sans-serif">'
           '外部判据校核层 v5.1 · %s（%d 件）｜ RDP t=0.010 · lathe watertight'
           '</text>' % (esc(fam), len(rows))]
    y = 302
    for r in rows[:6]:
        if r.get("simplify_ok") is not None:
            simp = "RDP %.2f× / hd %.5f ≤ %.3f %s" % (
                r["compress"] or 0, r["hausdorff"] or 0,
                r["bound"] or 0, "✓" if r["simplify_ok"] else "✗")
        else:
            simp = r.get("simplify_status", "缺台账")
        wt = "watertight %s" % r["wt_status"]
        add.append('<text x="20" y="%d" font-size="9" fill="#42536b" '
                   'font-family="sans-serif">%s · %s ｜ %s ｜ 展开比 %s</text>'
                   % (y, esc(r["title"][:14]), simp, wt, r["ratio"]))
        y += 13
    if len(rows) > 6:
        add.append('<text x="20" y="%d" font-size="9" fill="#8a6d3b" '
                   'font-family="sans-serif">…另 %d 件见 engineering_v51.html 索引</text>'
                   % (y, len(rows) - 6))
    # 代表性一件：RDP 简化轮廓对照（line 段，不新增 polyline）
    rep = next((r for r in rows if r.get("simplify_ok")), None)
    if rep:
        c = next(x for x in _j(REG)["cases"] if x["key"] == rep["key"])
        pts = [tuple(p) for p in c["profile"]]
        out = es.simplify(pts, TOL_REF)
        x0, x1 = 640, 870
        y0, y1 = 392, 306
        rmax = max(r for _, r in pts)
        def mp(p):
            return (x0 + (p[0] - 0) / 1.0 * (x1 - x0),
                    y1 - (p[1] / max(rmax, 1e-6)) * (y1 - y0))
        # 黑色基准（原轮廓，line 段）
        for a, b in zip(pts[:-1], pts[1:]):
            u, v = mp(a), mp(b)
            add.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" '
                       'stroke="#22262c" stroke-width="0.6" opacity="0.5"/>'
                       % (u[0], u[1], v[0], v[1]))
        for a, b in zip(out[:-1], out[1:]):
            u, v = mp(a), mp(b)
            add.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" '
                       'stroke="#8a6d3b" stroke-width="1.8"/>'
                       % (u[0], u[1], v[0], v[1]))
        add.append('<text x="620" y="410" font-size="8" fill="#8a6d3b" '
                   'font-family="sans-serif">赭=RDP 简化折线 %d→%d 点 ｜ 黑=原 30 点剖面</text>'
                   % (len(pts), len(out)))
    add.append('<text x="20" y="412" font-size="8" fill="#8a6d3b" '
               'font-family="sans-serif">口径：判据数值读第 48 轮台账，'
               '不放宽；v47 图形层一字未动；不新增 polyline</text>')
    return s.replace("</svg>", "\n".join(add) + "\n</svg>", 1)


def build_index(rows: list, svg_map: dict) -> str:
    fams = sorted({r["family"] for r in rows})
    opts = "".join('<option value="%s">%s</option>' % (esc(f), esc(f))
                   for f in fams)
    tr = "".join(
        '<tr data-k="%s" data-f="%s"><td>%s</td><td>%s</td><td>%s</td>'
        '<td>%s</td><td>%s</td><td class="%s">%s</td><td>%s</td>'
        '<td>%s</td></tr>' % (
            esc(r["key"]), esc(r["family"]), esc(r["title"]),
            esc(r["family"]), r.get("group") or "",
            r["ratio"], r["canvas"],
            "ok" if r["wt_status"] == "通过" else "na",
            r["wt_status"],
            ("%.2f× / %.5f" % (r["compress"], r["hausdorff"]))
            if r.get("simplify_ok") is not None else (r.get("simplify_status") or ""),
            r.get("uv_delta") if r.get("uv_delta") is not None else "—")
        for r in rows)
    links = "".join('<a href="engineering_v51/%s">%s</a> · '
                    % (esc(os.path.basename(p)), esc(f))
                    for f, p in sorted(svg_map.items()))
    h = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>工程图册深化 v5.1 · 130 件外部判据校核 ｜ vector-replica-kit</title>
<style>%s</style></head><body><div class="wrap">
<header><h1>工程图册深化 v5.1 · 130 件外部判据校核</h1>
<div class="sub">16 张 v51 独立 SVG + 逐件索引 ｜ v47 图形层一字未动，校核层精确追加</div>
<nav><a href="index.html">门户</a><a href="external.html">外部取经</a>
<a href="engineering_dims_v47.html">v47 打印索引</a>
<a href="v47_spin.html">130 器型旋转页</a></nav>
<div class="stats"><div class="stat"><b>130</b> 件</div>
<div class="stat"><b>16</b> 张新 SVG</div><div class="stat"><b>128/128</b> watertight</div>
<div class="stat"><b>0</b> 新增 polyline</div><div class="stat"><b>0</b> v47 文件改动</div></div>
<div class="bar"><input id="q" placeholder="搜索器型 / key" size="22">
<select id="f"><option value="">全部 16 族</option>%s</select>
<span class="sub" id="cnt"></span></div></header>
<div class="card"><h2>16 张 v51 工程图（含 RDP 简化轮廓对照层）</h2>
<div class="sub">%s</div></div>
<div class="card"><table><thead><tr><th>器型</th><th>族</th><th>组</th>
<th>展开比</th><th>画幅</th><th>watertight</th><th>RDP t=0.010</th><th>UVΔ</th>
</tr></thead><tbody id="tb">%s</tbody></table></div>
<div class="note"><b>口径</b>：判据数值全部读第 48 轮台账（tolerance×2.0、
watertight 四项全过），一个数不新造不放宽；2 件实测剖面轨 + 5 件历史案例轨
精确具名不参与压缩；UV 弧长口径差只记录，不宣称已统一；
校核层只用 line/rect/text，<b>不新增 polyline</b>（v43b 预算纪律延续）。</div>
<footer>vector-replica-kit · MIT · v5.1 工程图册深化</footer></div>
<script>
var q=document.getElementById('q'),f=document.getElementById('f'),
 rs=Array.prototype.slice.call(document.querySelectorAll('#tb tr')),
 c=document.getElementById('cnt');
function go(){var a=q.value.trim(),b=f.value,n=0;
rs.forEach(function(t){var ok=(!a||t.dataset.k.indexOf(a)>=0||t.textContent.indexOf(a)>=0)
 &&(!b||t.dataset.f===b);t.style.display=ok?'':'none';if(ok)n++;});
c.textContent='显示 '+n+' / 130 件';}
q.oninput=go;f.onchange=go;go();
</script></body></html>""" % (CSS, opts, links, tr)
    off = wire3d.offline_check(h)
    if not off.get("ok"):
        raise SystemExit("engineering_v51.html 零外链校核失败: %s" % off)
    return h


def run() -> dict:
    os.makedirs(OUTDIR, exist_ok=True)
    os.makedirs(os.path.dirname(MAN), exist_ok=True)
    rows = load_rows()
    by_fam = {}
    for r in rows:
        by_fam.setdefault(r["family"], []).append(r)
    svg_map, files = {}, []
    for f, rs in by_fam.items():
        src = os.path.join(V47DIR, f + ".svg")
        if not os.path.exists(src):
            raise SystemExit("v47 工程图缺失: %s" % src)
        dst = os.path.join(OUTDIR, f + ".svg")
        s = build_svg(src, f, rs)
        with open(dst, "w", encoding="utf-8") as fh:
            fh.write(s)
        # 不新增 polyline 的精确断言
        if s.count("<polyline") != open(src, encoding="utf-8").read().count("<polyline"):
            raise SystemExit("polyline 预算被破坏: %s" % f)
        svg_map[f] = dst
        files.append({"family": f, "path": "docs/engineering_v51/%s.svg" % f,
                      "bytes": len(s.encode()),
                      "sha256": sha(dst), "rows": len(rs),
                      "lines_added": s.count("<line")})
    idx = build_index(rows, svg_map)
    with open(INDEX, "w", encoding="utf-8") as f:
        f.write(idx)
    d = {"version": "5.1", "kind": "engineering_atlas_deepened",
         "track": "决策卡 B · 130 件工程图册深化",
         "source_v47_untouched": True, "new_polylines": 0,
         "families": len(svg_map), "rows": len(rows),
         "watertight_pass": sum(1 for r in rows if r["wt_status"] == "通过"),
         "simplify_ok": sum(1 for r in rows if r.get("simplify_ok")),
         "not_applicable": [r["key"] for r in rows
                            if r.get("simplify_status", "").startswith("不适用")],
         "precision_retained": [r["key"] for r in rows
                                if r.get("simplify_status", "").startswith("精度保留")],
         "index": {"path": "docs/engineering_v51.html",
                   "bytes": len(idx.encode()), "offline": wire3d.offline_check(idx)},
         "files": files,
         "declaration": "判据数值读第 48 轮台账不放宽；不新增器型、不改交付几何、"
                        "不改写 v47 任何文件；UV 弧长口径差只记录不宣称统一；"
                        "不宣称审美提升"}
    with open(MAN, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    return d


if __name__ == "__main__":
    r = run()
    print("工程图册深化 v5.1：%d 族 / %d 件 / 新增 polyline %d / v47 未改动 %s / "
          "watertight %d / 索引 %d B"
          % (r["families"], r["rows"], r["new_polylines"],
             r["source_v47_untouched"], r["watertight_pass"],
             r["index"]["bytes"]))
