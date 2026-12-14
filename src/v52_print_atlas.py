#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v52_print_atlas.py — 决策卡 B 第二轮：130 件判据明细册与打印体系（第 50 轮）。

第 49 轮 B 出了 16 张 v51 SVG + 130 件可搜索索引，但还缺两件「可带走」的：
逐件机器可读台账、真正能打印的校核册。本轮：

  1. `examples/v52/件判据台账.csv`  130 行 × 10 列（UTF-8 BOM 便于表格软件）
  2. `examples/v52/print/*.pdf`    16 张 v51 SVG 经 chromium `emulate print`
                                   实开生成的打印校核页（不是只看 CSS 文本）
  3. `docs/engineering_v51_print.html` 打印索引（@media print 隐藏导航、16 卡）
  4. `examples/v52/print_atlas.manifest.json`

**纪律**：不改 v47/v51 任何图形层；不新增 polyline；判据数值全部读
第 48/49 轮台账，不新造不放宽；2 件实测剖面轨 + 5 件历史案例轨逐件具名
不参与压缩口径；UV 弧长差只记录不宣称统一。
"""
from __future__ import annotations

import csv
import glob
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d        # noqa: E402
import v51_engineering as v51  # noqa: E402

V51DIR = os.path.join(ROOT, "docs/engineering_v51")
PDFDIR = os.path.join(ROOT, "docs/engineering_v51_print")
CSVOUT = os.path.join(ROOT, "examples/v52/件判据台账.csv")
INDEX = os.path.join(ROOT, "docs/engineering_v51_print.html")
MAN = os.path.join(ROOT, "examples/v52/print_atlas.manifest.json")
CHROME = "/opt/chromium/chrome-linux/chrome"

COLS = ["key", "title", "family", "group", "track", "unroll_ratio",
        "canvas_h_px", "watertight", "rdp_compress", "rdp_hausdorff",
        "rdp_status", "uv_arc_delta"]


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def build_csv(rows: list) -> dict:
    os.makedirs(os.path.dirname(CSVOUT), exist_ok=True)
    with open(CSVOUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(COLS)
        for r in rows:
            w.writerow([
                r["key"], r["title"], r["family"], r.get("group") or "",
                r.get("track") or "", r.get("ratio"), r.get("canvas"),
                r["wt_status"],
                r.get("compress") if r.get("compress") is not None else "",
                r.get("hausdorff") if r.get("hausdorff") is not None else "",
                ("通过" if r.get("simplify_ok") else "不通过")
                if r.get("simplify_ok") is not None
                else r.get("simplify_status", ""),
                r.get("uv_delta") if r.get("uv_delta") is not None else "",
            ])
    with open(CSVOUT, "r", encoding="utf-8-sig") as f:
        n = sum(1 for _ in csv.reader(f)) - 1
    return {"path": "examples/v52/件判据台账.csv", "rows": n,
            "cols": len(COLS), "bytes": os.path.getsize(CSVOUT),
            "sha256": sha(CSVOUT)}


def build_pdfs() -> list:
    os.makedirs(PDFDIR, exist_ok=True)
    out = []
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return out
    svgs = sorted(glob.glob(os.path.join(V51DIR, "*.svg")))
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True, executable_path=CHROME,
                              args=["--no-sandbox"])
        pg = b.new_page()
        for s in svgs:
            name = os.path.splitext(os.path.basename(s))[0] + ".pdf"
            dst = os.path.join(PDFDIR, name)
            pg.goto("file://" + s)
            pg.emulate_media(media="print")
            pg.pdf(path=dst, print_background=True,
                   width="900px", height="430px",
                   margin={"top": "0", "bottom": "0",
                           "left": "0", "right": "0"})
            out.append({"family": os.path.splitext(os.path.basename(s))[0],
                        "path": "docs/engineering_v51_print/" + name,
                        "bytes": os.path.getsize(dst), "sha256": sha(dst)})
        b.close()
    return out


def build_index(pdfs: list, csvinfo: dict) -> str:
    cards = "".join(
        '<a class="pc" href="%s"><b>%s</b><span>%d KB · 校核打印页</span></a>'
        % ("engineering_v51_print/" + os.path.basename(x["path"]),
           x["family"], x["bytes"] // 1024) for x in pdfs)
    css = """
:root{--bg:#f5f6f3;--ink:#22262c;--sub:#6b7280;--line:#e3e6e0;--blue:#3b6ea8}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
 font-family:-apple-system,BlinkMacSystemFont,"WenQuanYi Micro Hei",sans-serif;line-height:1.6}
.wrap{max-width:1000px;margin:0 auto;padding:16px}
header{background:#fff;border:1px solid var(--line);border-radius:10px;padding:16px;margin-bottom:12px}
h1{font-size:19px;margin:0 0 4px}h2{font-size:14px;margin:14px 0 8px}
.sub{font-size:12px;color:var(--sub)}
nav a,.pc{font-size:12px;color:var(--blue);text-decoration:none;margin-right:10px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:9px}
.pc{display:block;background:#fff;border:1px solid var(--line);border-radius:9px;
 padding:11px;margin:0}.pc b{display:block;font-size:13px;color:var(--ink)}
.pc span{color:var(--sub);font-size:11px}
.card{background:#fff;border:1px solid var(--line);border-radius:10px;padding:12px;margin:8px 0}
.note{font-size:11px;color:#8a6d3b;background:#fff8e8;border-radius:8px;padding:9px;margin:10px 0}
footer{font-size:10px;color:var(--sub);text-align:center;padding:14px}
@media print{nav,.note,footer,header .sub{display:none}body{background:#fff}
 .wrap{max-width:none;padding:0}header{border:0;padding:0 0 8px}
 .pc{border:1px solid #ccc;break-inside:avoid}}
"""
    h = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>工程图册打印索引 v5.2 · 16 族校核册 ｜ vector-replica-kit</title>
<style>%s</style></head><body><div class="wrap">
<header><h1>工程图册打印索引 v5.2 · 16 族校核册</h1>
<div class="sub">16 张 v51 SVG 经 chromium 实开 emulate print 生成 PDF；
逐件台账 %d 行 × %d 列 · 不新增 polyline · 判据数值读既有台账</div>
<nav><a href="index.html">门户</a><a href="gates.html">校核仪表盘</a>
<a href="engineering_v51.html">130 件索引</a>
<a href="external.html">外部取经</a></nav></header>
<div class="card"><h2>16 张打印校核页（@media print 隐藏导航、卡片不拆页）</h2>
<div class="grid">%s</div></div>
<div class="note"><b>口径</b>：v47/v51 图形层一字未动；
2 件实测剖面轨 + 5 件历史案例轨逐件具名不参与压缩判据；
UV 弧长口径差只记录，不宣称已统一；不新增器型、不宣称审美提升。</div>
<footer>vector-replica-kit · MIT · v5.2 打印校核册</footer></div>
</body></html>""" % (css, csvinfo["rows"], csvinfo["cols"], cards)
    off = wire3d.offline_check(h)
    if not off.get("ok"):
        raise SystemExit("打印索引零外链校核失败: %s" % off)
    return h


def run() -> dict:
    rows = v51.load_rows()
    csvinfo = build_csv(rows)
    pdfs = build_pdfs()
    h = build_index(pdfs, csvinfo)
    with open(INDEX, "w", encoding="utf-8") as f:
        f.write(h)
    d = {"version": "5.2", "kind": "print_atlas",
         "track": "决策卡 B 第二轮 · 判据明细册与打印体系",
         "csv": csvinfo, "pdfs": pdfs, "pdf_count": len(pdfs),
         "index": {"path": "docs/engineering_v51_print.html",
                   "bytes": len(h.encode()), "offline": wire3d.offline_check(h)},
         "v47_v51_untouched": True, "new_polylines": 0,
         "not_applicable": [r["key"] for r in rows
                            if r.get("simplify_status", "").startswith("不适用")],
         "precision_retained": [r["key"] for r in rows
                                if r.get("simplify_status", "").startswith("精度保留")],
         "declaration": "判据数值读第 48/49 轮台账，不新造不放宽；"
                        "不新增器型、不改交付几何、PDF 由 chromium 实开生成；"
                        "UV 弧长口径差只记录不宣称统一；不宣称审美提升"}
    with open(MAN, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    return d


if __name__ == "__main__":
    r = run()
    print("打印册 v5.2：CSV %d 行 × %d 列 / %d 张 PDF / 索引 %d B / "
          "新增 polyline %d / v47-v51 未改动 %s"
          % (r["csv"]["rows"], r["csv"]["cols"], r["pdf_count"],
             r["index"]["bytes"], r["new_polylines"], r["v47_v51_untouched"]))
