#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v45_report.py — 大佬审核汇报页（从审核报告生成，不手写卡片）。"""
from __future__ import annotations

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, "examples/v45/audit_report_before.json")
A = os.path.join(ROOT, "examples/v45/audit_report.json")
M = os.path.join(ROOT, "out/v45/v45.manifest.json")
OUT = os.path.join(ROOT, "docs/v45_audit.html")


def esc(s):
    return (str(s if s is not None else "—")
            .replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def main():
    b = json.load(open(B, encoding="utf-8"))
    a = json.load(open(A, encoding="utf-8"))
    m = json.load(open(M, encoding="utf-8"))
    p = json.load(open(os.path.join(ROOT, "pending_decision.json"),
                       encoding="utf-8"))
    cards = []
    for k, v in a["checks"].items():
        cards.append(
            '<div class="item"><span class="%s">%s</span>'
            '<span class="k">%s</span><span class="d">%s</span></div>'
            % ("ok" if v else "bad", "PASS" if v else "FAIL",
               esc(k), esc(json.dumps(a["evidence"].get(k, {}),
                                      ensure_ascii=False))[:150]))
    findings = "".join(
        '<div class="f"><b>%s · %s</b> %s<div class="fix">修法：%s</div></div>'
        % (esc(f["id"]), esc(f["severity"]), esc(f.get("detail", f["check"])),
           esc(f["fix"])) for f in b["findings"])
    h = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>大佬审核与优化升级 ｜ vector-replica-kit v4.5</title><style>
:root{--bg:#f5f6f3;--ink:#22262c;--sub:#6b7280;--line:#e3e6e0;--blue:#3b6ea8;--gold:#8a6d3b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
 font-family:-apple-system,"WenQuanYi Micro Hei",sans-serif;line-height:1.7}
.wrap{max-width:900px;margin:0 auto;padding:16px}
header{padding:18px;background:#fff;border-bottom:1px solid var(--line)}
h1{font-size:20px;margin:0 0 4px}h2{font-size:15px;margin:16px 0 6px}
.sub{font-size:12px;color:var(--sub)}
nav{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}
nav a{font-size:11px;padding:6px 10px;border:1px solid var(--line);
 border-radius:6px;background:#fff;text-decoration:none}a{color:var(--blue)}
.card{background:#fff;border:1px solid var(--line);border-radius:9px;
 padding:11px 14px;margin:9px 0;font-size:12px}
.k{font-size:12px;font-weight:600}.d{font-size:10px;color:var(--sub);display:block}
.item{padding:5px 0;border-bottom:1px dashed var(--line)}
.ok{color:#1e7a46;font-size:10px;font-weight:700;margin-right:8px}
.bad{color:#c0392b;font-size:10px;font-weight:700;margin-right:8px}
.f{background:#fff;border-left:3px solid #c0392b;border-radius:5px;
 padding:8px 12px;margin:7px 0;font-size:12px}
.fix{font-size:11px;color:var(--blue);margin-top:4px}
.note{font-size:11px;color:var(--gold);background:#fff;border:1px solid var(--line);
 border-radius:8px;padding:9px 12px;margin:10px 0}
.stat{display:flex;gap:8px;flex-wrap:wrap}
.stat div{flex:1;min-width:120px;background:#fff;border:1px solid var(--line);
 border-radius:8px;padding:9px;text-align:center}
.stat b{font-size:19px;display:block;color:var(--blue)}
footer{font-size:10px;color:var(--sub);text-align:center;padding:14px}
</style></head><body>
<header><div class="wrap"><h1>大佬审核与优化升级</h1>
<div class="sub">vector-replica-kit %s · 12 项机器可判定判据 · 修前留档 / 修后全绿</div>
<nav><a href="index.html">门户</a><a href="decision_report.html">决策汇报</a>
<a href="forms.html">77 器型谱</a><a href="v44_dims.html">v4.4 尺寸档</a></nav>
</div></header><div class="wrap"><div class="stat">
<div><b>%d</b>判据</div><div><b>%d → %d</b>真缺陷 → 修后</div>
<div><b>%d → %d</b>自指导维度</div><div><b>18 → %d</b>裁决历史</div>
</div>
<h2>修前抓到的真缺陷（原样留档，不销毁）</h2>%s
<h2>12 项判据（修后逐项实测）</h2><div class="card">%s</div>
<div class="card"><b>三项修复</b><br>
① <code>sync_history</code> 以 guidance.json 为唯一口径幂等增量同步，
G42–G47 全部回到裁决历史，快照 decision_history 同步；<br>
② 重复 G37 两条加 note 存疑标注，不删不伪造编号；<br>
③ 自指导从 10 维升到 <b>11 维</b>，新增 <code>decision_journal</code> 与
A11 动作，引擎自己能发现「做了但没记账」。</div>
<div class="card"><b>审核器自身被调试（5 次）</b><br>
B71 把 <code>path:symbol</code> 当文件名；B72 回退函数命名/适用范围误判；
B73 版号候选链没加 v45；B74 编辑把 pending 写入误置于 return 之后（EXIT=0
但静默不记账）；B76 审计器版本读取硬编码 v44。
全部精确修、不放宽成「有即可」。</div>
<div class="note"><b>如实边界</b>：本轮不新增器型、不改画质、不宣称审美提升；
升级的是元认知与记账链的可判定性。审核者是判据不是感觉；
修前报告按「被否的稿不销毁」留档（误覆盖后按实测输出如实重建、数值未改），
修后报告作为升级目标函数；内部自评与外部闸门分开记录。</div>
</div><footer>vector-replica-kit · v45_report.py 生成 · MIT</footer></body></html>
""" % (esc(m["version"]), a["checks_n"], len(b["findings"]),
       len(a["findings"]), 10, 11, len(p["history"]), findings,
       "".join(cards))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(h)
    print("HTML", os.path.relpath(OUT, ROOT), "bytes", len(h.encode()),
          "| checks", a["checks_n"], "| findings", len(b["findings"]),
          "->", len(a["findings"]))


if __name__ == "__main__":
    main()
