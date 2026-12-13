#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v43b_dims.py — 方案 B：工程图尺寸体系深化（v4.3 / 第 39 轮 B 轨）

在 16 张独立 SVG 工程图上补「可量」层：
- 逐件直径尺寸线（2·rmax 数值）、器高反推值（H = 2π·rmax ÷ 展开比）、
  画幅数值、剖面弧长**不等距**刻度（按 v_arc 累计弧长，非等行距）
- 尺寸线按**该件自身极值归一，不跨件等比**；单位模型单位（非毫米）
- 实测剖面轨 2 件无参数化 profile：标「不适用」、不伪造刻度（B55 口径延续）
- 打印版索引 engineering_dims.html（100% 缩放 / 1 SVG = 1 族）

尺寸带全部用 line / text / rect，**不新增 polyline**，
保持 v4.2 的 polyline 精确预算断言成立。

产物：examples/v43/dims_ledger.json、docs/engineering_dims.html、
      重跑 16 张 SVG 与 docs/engineering.html、out/v43/v43b.manifest.json
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import v40_atlas as atlas       # noqa: E402  uv_arc 口径
import v42_export as ex         # noqa: E402  导出器（含尺寸带）

TABLE = os.path.join(ROOT, "examples/v39/全谱三视图与尺寸全表.json")
REG = os.path.join(ROOT, "examples/v36/forms/registry_v36.json")
DIMS = os.path.join(ROOT, "examples/v43/dims_ledger.json")
PRINT_INDEX = os.path.join(ROOT, "docs/engineering_dims.html")
MAN = os.path.join(ROOT, "out/v43/v43b.manifest.json")
N_TICKS = 10


def arc_full(prof: list) -> dict | None:
    """完整 v_arc 累计弧长序列（比 uv_arc 的 6 个样本更全，供刻度条用）。"""
    if not prof or len(prof) < 2:
        return None
    ds, cum = [], 0.0
    for (t0, r0), (t1, r1) in zip(prof[:-1], prof[1:]):
        d = math.hypot(float(t1) - float(t0), float(r1) - float(r0))
        ds.append(d); cum += d
    if cum <= 0:
        return None
    v, acc = [], 0.0
    for j in range(len(prof)):
        if j:
            acc += ds[j - 1]
        v.append(round(acc / cum, 6))
    return {"v_arc": v, "arc_len": round(cum, 6)}


def tick_positions(v_arc: list, n: int = N_TICKS) -> list:
    """不等距刻度：取 v_arc 上最接近 i/n 的位置（弧长口径，非等行距）。"""
    out = []
    for i in range(n + 1):
        t = i / n
        out.append(round(min(v_arc, key=lambda x: abs(x - t)), 6))
    return out


def build_dims() -> dict:
    rows = {r["key"]: r for r in
            json.load(open(TABLE, encoding="utf-8"))["rows"]}
    reg = {c["key"]: c for c in
           json.load(open(REG, encoding="utf-8"))["cases"]}
    out = {}
    for k, r in rows.items():
        a = arc_full(reg.get(k, {}).get("profile"))
        na = a is None
        rmax = r["rmax"]
        H = round(2 * math.pi * rmax / r["unwrap_ratio"], 4)
        out[k] = {
            "title": r["title"], "family": r["family"],
            "rmax": rmax, "diam": round(2 * rmax, 4),
            "H_model": H, "h_px": r["h_px"],
            "unwrap_ratio": r["unwrap_ratio"],
            "arc_len": None if na else a["arc_len"],
            "v_arc_full": None if na else a["v_arc"],
            "ticks": [] if na else tick_positions(a["v_arc"]),
            "na": na,
            "na_reason": ("实测剖面轨无参数化 profile，弧长刻度不适用"
                          if na else None),
        }
    families = {}
    for k, d in out.items():
        f = families.setdefault(d["family"], {"count": 0, "na": [],
                                              "ticks": 0})
        f["count"] += 1
        if d["na"]:
            f["na"].append(k)
        f["ticks"] += len(d["ticks"])
    ledger = {
        "version": "4.3", "track": "B", "kind": "dims_ledger",
        "criterion": {
            "H_model": "2π·rmax ÷ 展开比（与全表 2πr/H 口径自洽）",
            "diam": "2·rmax（模型单位，非毫米）",
            "ticks": "按 v_arc 累计弧长取 i/n 最近点，不等距；非等行距",
            "normalization": "尺寸线按该件自身极值归一，不跨件等比（B46/B56 纪律）",
            "na": "无参数化 profile 的实测剖面轨标不适用，不伪造刻度（B55）",
        },
        "count": len(out),
        "na_keys": sorted(k for k, d in out.items() if d["na"]),
        "ticks_total": sum(len(d["ticks"]) for d in out.values()),
        "families": families,
        "rows": out,
        "declaration": ("尺寸体系是从工程图标注深化，不改几何、不改 UV 口径；"
                        "弧长刻度不等距、2 件不适用逐件标注、不伪造刻度；"
                        "不宣称 UV 已统一，不宣称审美提升"),
    }
    os.makedirs(os.path.dirname(DIMS), exist_ok=True)
    with open(DIMS, "w", encoding="utf-8") as f:
        json.dump(ledger, f, ensure_ascii=False, indent=2)
    return ledger


def print_index(pages: dict, dims: dict) -> str:
    cards = []
    for fam in sorted(pages):
        p = pages[fam]
        f = dims["families"][fam]
        cards.append(
            '<div class="card"><h3><a href="engineering/%s">%s</a></h3>'
            '<div class="k">%d 件 · %d 条弧长刻度%s</div>'
            '<div class="d">直径尺寸线 / 器高反推 / 画幅标注 %s</div></div>'
            % (p["href"], ex.esc(fam), p["count"], f["ticks"],
               (" · " + "、".join(f["na"]) + " 不适用") if f["na"] else "",
               "✓"))
    return """<!doctype html><html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>族谱工程图 · 打印版索引 ｜ vector-replica-kit</title><style>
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
.d{font-size:11px;color:#42536b;margin-top:3px}
.note{font-size:11px;color:var(--gold);background:#fff;border:1px solid var(--line);
 border-radius:8px;padding:9px 12px;margin:10px 0}
footer{font-size:10px;color:var(--sub);text-align:center;padding:14px}
@media print{
 nav,footer,.sub{display:none}body{background:#fff}.wrap{padding:0;max-width:none}
 .card{break-inside:avoid;border:1px solid #ccc}.grid{grid-template-columns:repeat(2,1fr)}
 a{color:#000;text-decoration:none}.note{border:1px dashed #999}
 @page{size:A4 landscape;margin:12mm}
}
@media(max-width:700px){.grid{grid-template-columns:1fr}}
</style></head><body>
<header><div class="wrap"><h1>族谱工程图 · 打印版索引</h1>
<div class="sub">%d 族 · 打印口径：100%% 缩放 / 1 SVG = 1 族 / 单位模型单位（非毫米）</div>
<nav><a href="index.html">门户</a><a href="engineering.html">工程图索引</a>
<a href="families.html">16 族矢量册</a><a href="decision_report.html">决策汇报</a></nav>
</div></header><div class="wrap"><div class="grid">%s</div>
<div class="note"><b>打印口径</b>：浏览器打开单张 SVG → 打印 → 100%% 缩放、
A4 横向、背景图形开启；1 张 SVG = 1 族，共 16 张。
尺寸线按<b>该件自身极值归一，不跨件等比</b>；器高由 2π·rmax ÷ 展开比反推；
剖面弧长刻度按 v_arc 累计弧长<b>不等距</b>，非等行距；
meiping / gourd 两件实测剖面轨<b>不适用</b>、不伪造刻度。
<b>不宣称 UV 已统一，不宣称审美提升。</b></div>
</div><footer>vector-replica-kit · v43b_dims.py 生成 · MIT</footer></body></html>
""" % (len(pages), "".join(cards))


def build() -> dict:
    dims = build_dims()
    exm = ex.build()["export"]          # 重跑 16 张 SVG（尺寸带读 dims_ledger）
    h = print_index(exm["pages"], dims)
    with open(PRINT_INDEX, "w", encoding="utf-8") as f:
        f.write(h)
    os.makedirs(os.path.dirname(MAN), exist_ok=True)
    with open(MAN, "w", encoding="utf-8") as f:
        json.dump({
            "version": "4.3", "track": "B",
            "method": "dimension_lines + arc_length_ticks + print_index",
            "base": "v4.2 16 张独立 SVG 工程图",
            "dims": os.path.relpath(DIMS, ROOT),
            "dims_bytes": os.path.getsize(DIMS),
            "print_index": os.path.relpath(PRINT_INDEX, ROOT),
            "print_index_bytes": len(h.encode()),
            "count": dims["count"], "na_keys": dims["na_keys"],
            "ticks_total": dims["ticks_total"],
            "svg_count": exm["families"],
            "polylines": exm["polylines"],
            "declaration": dims["declaration"],
        }, f, ensure_ascii=False, indent=2)
    return {"dims": dims, "export": exm}


if __name__ == "__main__":
    d = build()
    print("dims %d 件 | na %s | ticks %d | SVG %d 张 | polylines %d"
          % (d["dims"]["count"], d["dims"]["na_keys"],
             d["dims"]["ticks_total"], d["export"]["families"],
             d["export"]["polylines"]))
