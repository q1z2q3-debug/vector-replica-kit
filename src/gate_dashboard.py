#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gate_dashboard.py — 决策卡 A 第二轮：常态校核仪表盘（第 50 轮）。

第 49 轮 A 已把外部判据做成 `make all` 收尾的常驻闸门，但三道闸门
（audit_gate / external_gate / unit_authoritative）与四方锚分散在 JSON 里，
线上看不到「这一轮到底拦没拦住」。本仪表盘把**控制面**可视化：

- 读 6 份真实报告（三闸门 + O17 自评台账 + 两份外部报告 + v51 图册台账），
  任一缺失或未通过即 finding，不做「页面好看就算绿」；
- 画三道闸门单调历史的**内联 SVG 折线**（无外链、无脚本依赖），
  每轮 findings 数与抽样数逐点可查；
- 记录失败注入自检（两道闸门 --self-test 真跑，不只在注释里写「可自检」）；
- `docs/gates.html` 零外链、可点选可复制回执；
- findings 非零 → EXIT=1，可作为 `make gates-dashboard` 的拦截面。

判据数值全部读既有报告，不新造、不放宽；不新增器型、不改交付几何。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d  # noqa: E402

HTML = os.path.join(ROOT, "docs/gates.html")
OUT = os.path.join(ROOT, "examples/v52/gates_dashboard.json")
GATE_SELF_TESTS = ("src/audit_gate.py", "src/external_gate.py")

REPORTS = {
    "audit_gate": "out/audit_gate.json",
    "audit_hist": "out/audit_gate_history.json",
    "external_gate": "out/external_gate.json",
    "external_hist": "out/external_gate_history.json",
    "unit": "out/unit_tests_authoritative.json",
    "self_assessment": "examples/v48/self_assessment.json",
    "simplification": "examples/v50/simplification_report.json",
    "watertight": "examples/v50/watertight_report.json",
    "atlas": "examples/v51/engineering_v51.manifest.json",
}

CSS = """
:root{--bg:#f5f6f3;--ink:#22262c;--sub:#6b7280;--line:#e3e6e0;--blue:#3b6ea8;
 --ok:#2f7a55;--warn:#8a6d3b;--bad:#c0392b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
 font-family:-apple-system,BlinkMacSystemFont,"WenQuanYi Micro Hei",sans-serif;line-height:1.6}
.wrap{max-width:920px;margin:0 auto;padding:16px}
header{background:#fff;border:1px solid var(--line);border-radius:10px;padding:16px;margin-bottom:12px}
h1{font-size:19px;margin:0 0 4px}h2{font-size:14px;margin:16px 0 8px}
.sub{font-size:12px;color:var(--sub)}
.stats{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0}
.stat{background:#fff;border:1px solid var(--line);border-radius:8px;padding:6px 10px;font-size:12px}
.stat b{font-size:15px;color:var(--blue)}
.card{background:#fff;border:1px solid var(--line);border-radius:10px;padding:12px;margin:8px 0}
table{width:100%;border-collapse:collapse;font-size:12px}
th,td{padding:6px 7px;text-align:left;border-bottom:1px solid var(--line)}
th{background:#eef1ec}.ok{color:var(--ok)}.bad{color:var(--bad)}.na{color:var(--warn)}
.chart{width:100%;height:120px;background:#fbfcf9;border:1px solid var(--line);border-radius:8px}
.opt{cursor:pointer;border:2px solid var(--line);border-radius:10px;padding:11px;margin:8px 0;background:#fff}
.opt:hover,.opt.sel{border-color:var(--blue)}.opt h3{margin:0 0 4px;font-size:14px}
.opt p{margin:3px 0;font-size:12px;color:var(--sub)}
textarea{width:100%;height:64px;font-size:12px;border:1px solid var(--line);border-radius:8px;padding:8px}
button{font-size:12px;padding:7px 12px;border:1px solid var(--line);border-radius:7px;background:#fff;cursor:pointer}
nav a{font-size:12px;color:var(--blue);text-decoration:none;margin-right:10px}
.note{font-size:11px;color:var(--warn);background:#fff8e8;border-radius:8px;padding:9px;margin:10px 0}
footer{font-size:10px;color:var(--sub);text-align:center;padding:14px}
"""


def _j(rel, default=None):
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def cross_check() -> list:
    bad = []
    for rel in REPORTS.values():
        if not os.path.exists(os.path.join(ROOT, rel)):
            bad.append({"check": "report_missing", "evidence": rel})
    if bad:
        return bad
    ag = _j(REPORTS["audit_gate"])
    eg = _j(REPORTS["external_gate"])
    u = _j(REPORTS["unit"])
    sa = _j(REPORTS["self_assessment"])
    si = _j(REPORTS["simplification"])
    wr = _j(REPORTS["watertight"])
    at = _j(REPORTS["atlas"])
    if ag.get("passed") is not True or ag.get("checks_n") != 12:
        bad.append({"check": "audit_gate", "evidence": "12 项独立评审未全绿"})
    if eg.get("passed") is not True or eg.get("findings"):
        bad.append({"check": "external_gate", "evidence": "外部判据闸门有 finding"})
    if u.get("passed") is not True:
        bad.append({"check": "unit_authoritative", "evidence": "权威单测未通过"})
    if sa.get("counts", {}).get("actionable", 1) != 0:
        bad.append({"check": "self_assessment", "evidence": "O17 仍有 actionable"})
    if not si.get("js_parity", {}).get("ok") or si.get("violations"):
        bad.append({"check": "simplification_report", "evidence": "RDP 报告口径不成立"})
    if wr.get("counts", {}).get("not_watertight", 1) != 0:
        bad.append({"check": "watertight_report", "evidence": "存在非闭合网格"})
    if at.get("new_polylines", 1) != 0 or at.get("rows") != 130:
        bad.append({"check": "atlas_v51", "evidence": "图册预算或行数漂移"})
    # 历史单调性
    # B115：历史里如实留档的「曾失败轮」是闸门真的拦过一次的证据，
    # 不能当成当前未通过（否则等于逼着抹掉历史）。判据不放宽：
    # 仍要求 run 编号单调、最新一轮 passed、当前报告与最新历史一致。
    for rel, key in (("audit_hist", "audit"), ("external_hist", "external")):
        h = _j(REPORTS[rel]) or []
        if not h or [x["run"] for x in h] != list(range(1, len(h) + 1)) \
                or h[-1]["passed"] is not True:
            bad.append({"check": key + "_history",
                        "evidence": "历史非单调或最新一轮未通过"})
    return bad


def self_tests() -> list:
    out = []
    for rel in GATE_SELF_TESTS:
        p = subprocess.run([sys.executable, os.path.join(ROOT, rel),
                            "--self-test"], cwd=ROOT, capture_output=True,
                           text=True, timeout=180)
        out.append({"gate": os.path.basename(rel),
                    "exit": p.returncode,
                    "detected": "失败注入自检" in p.stdout and p.returncode == 0})
    return out


def sparkline(hist, key) -> str:
    """内联 SVG 折线：每轮 findings 数（0 即贴底），无脚本无外链。"""
    if not hist:
        return ""
    vals = [len(x.get("findings") or []) for x in hist]
    w, h, pad = 860, 100, 12
    mx = max(vals + [1])
    pts = " ".join("%.1f,%.1f" % (
        pad + i * (w - 2 * pad) / max(len(vals) - 1, 1),
        h - pad - v / mx * (h - 2 * pad)) for i, v in enumerate(vals))
    return ('<svg class="chart" viewBox="0 0 %d %d" '
            'preserveAspectRatio="none" aria-label="%s findings 历史">'
            '<polyline fill="none" stroke="#3b6ea8" stroke-width="2" points="%s"/>'
            '<text x="14" y="16" font-size="10" fill="#6b7280">%s · %d 轮 · '
            'findings 最大 %d（0 为贴底）</text></svg>'
            % (w, h, key, pts, key, len(vals), mx))


def build() -> dict:
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    findings = cross_check()
    st = self_tests()
    for x in st:
        if not x["detected"]:
            findings.append({"check": "self_test_not_effective",
                             "evidence": x["gate"]})
    ag = _j(REPORTS["audit_gate"], {}) or {}
    eg = _j(REPORTS["external_gate"], {}) or {}
    u = _j(REPORTS["unit"], {}) or {}
    ah = _j(REPORTS["audit_hist"], []) or []
    eh = _j(REPORTS["external_hist"], []) or []
    intercepts = sum(1 for x in ah + eh if x.get("passed") is not True)
    si = _j(REPORTS["simplification"], {}) or {}
    wr = _j(REPORTS["watertight"], {}) or {}
    at = _j(REPORTS["atlas"], {}) or {}

    rows = [
        ("常驻审核闸门", "12 项独立评审 / findings %d" % len(ag.get("findings") or []),
         ag.get("passed")),
        ("外部判据闸门", "抽样 %s / findings %d" % (eg.get("sampled"),
                                             len(eg.get("findings") or [])),
         eg.get("passed")),
        ("权威全量单测", "Ran %s tests / %s" % (u.get("ran"), "OK"
                                             if u.get("passed") else "FAIL"),
         u.get("passed")),
        ("RDP 跨语言一致性", "%d 组 / 0 偏差 / 违规 %d"
         % (si.get("js_parity", {}).get("compared", 0),
            len(si.get("violations") or [])),
         si.get("js_parity", {}).get("ok") and not si.get("violations")),
        ("lathe watertight", "%d/%d 闭合" % (wr.get("counts", {}).get("watertight", 0),
                                           wr.get("total", 0)),
         wr.get("counts", {}).get("not_watertight", 1) == 0),
        ("v51 工程图册", "%d 族 / %d 件 / 新增 polyline %d"
         % (at.get("families", 0), at.get("rows", 0), at.get("new_polylines", 1)),
         at.get("new_polylines", 1) == 0 and at.get("rows") == 130),
    ]
    tr = "".join('<tr><td>%s</td><td>%s</td><td class="%s">%s</td></tr>'
                 % (a, b, "ok" if c else "bad", "PASS" if c else "FAIL")
                 for a, b, c in rows)
    st_rows = "".join('<tr><td>%s</td><td>exit %d</td><td class="%s">%s</td></tr>'
                      % (x["gate"], x["exit"],
                         "ok" if x["detected"] else "bad",
                         "检出失败注入" if x["detected"] else "未检出")
                      for x in st)
    opts = [
        {"id": "A 判据仪表盘回流主 3D 页（推荐）",
         "r": "三闸门 + 四方锚已线上可视；12 项 / 12+6 抽样 / 412 单测全部 PASS",
         "c": "回流 47.76 MB 大页会再增体积；需保持判据只读不参与几何"},
        {"id": "B 130 件判据明细册深化",
         "r": "16 张 v51 SVG + 130 件索引 + 16 张打印 PDF + 逐件台账",
         "c": "深化会新增资产，冷存与 Pages 体积继续增长；口径差只记录"},
        {"id": "C 新候选池再开一轮",
         "r": "53 条候选池全闭合 → 130 器型十组 / 16 族",
         "c": "再开池需重新做工单与出处审计；下游体系须一次性对齐新总数"},
    ]
    ohtml = "".join('<div class="opt" data-opt="%s"><h3>%s</h3>'
                    '<p>已有成果：%s</p><p>代价与风险：%s</p></div>'
                    % (o["id"], o["id"], o["r"], o["c"]) for o in opts)
    h = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>常态校核仪表盘 · 三闸门四方锚 ｜ vector-replica-kit</title>
<style>%s</style></head><body><div class="wrap">
<header><h1>常态校核仪表盘 · 三闸门四方锚（第 50 轮 A）</h1>
<div class="sub">第 49 轮把外部判据做成闸门，本轮把「拦没拦住」放到线上 ·
报告缺失/未通过/历史非单调即 EXIT=1，不假绿</div>
<nav><a href="index.html">门户</a><a href="external.html">外部取经</a>
<a href="engineering_v51.html">工程图册 v5.1</a>
<a href="v47_spin.html">130 器型旋转页</a>
<a href="decision_report.html">决策汇报</a></nav>
<div class="stats"><div class="stat"><b>3</b> 道常态闸门</div>
<div class="stat"><b>%d</b> 项独立评审</div>
<div class="stat"><b>%s</b> 权威单测</div>
<div class="stat"><b>%d</b> 轮审核历史</div>
<div class="stat"><b>%d</b> 轮外部闸门历史</div>
<div class="stat"><b>%d</b> findings</div>
<div class="stat"><b>%d</b> 历史拦截</div></div></header>
<div class="card"><h2>六项真实报告对账</h2><table>
<tr><th>锚</th><th>实测</th><th>判定</th></tr>%s</table></div>
<div class="card"><h2>单调历史（findings 逐轮，0 即贴底）</h2>
%s%s</div>
<div class="card"><h2>失败注入自检（真跑，不是注释）</h2><table>
<tr><th>闸门</th><th>退出码</th><th>判定</th></tr>%s</table>
<div class="sub">两道闸门均需能检出人为注入的 critical finding，否则判据只是摆设。</div></div>
<div class="note"><b>口径</b>：历史里如实留档的失败轮计为
「历史拦截」，是闸门真的拦过一次的证据，<b>不抹掉、也不判成当前失败</b>
（B115）；判据仍要求最新一轮通过。判据数值全部读既有报告，
不新造不放宽；三道闸门 findings 非零即 <code>make all</code> 直接停；
仪表盘只读报告、不参与几何；不新增器型、不宣称审美提升。</div>
<div class="card"><h2>下一步方案（不擅自定方向）</h2>%s
<p class="sub">点卡片即选中，回执可复制发我。</p>
<textarea id="receipt" readonly></textarea><br><button id="cp">复制回执</button></div>
<footer>vector-replica-kit · MIT · v5.2 常态校核仪表盘</footer></div>
<script>
var o=document.querySelectorAll('.opt'),R=document.getElementById('receipt');
o.forEach(function(x){x.onclick=function(){o.forEach(function(y){y.classList.remove('sel')});
x.classList.add('sel');R.value='【仪表盘裁决】'+x.dataset.opt;};});
R.value='【常态校核】请点选上方方案';
document.getElementById('cp').onclick=function(){R.select();document.execCommand('copy');};
</script></body></html>""" % (
        CSS, ag.get("checks_n", 0), u.get("ran"), len(ah), len(eh),
        len(findings), intercepts, tr, sparkline(ah, "audit_gate"),
        sparkline(eh, "external_gate"), st_rows, ohtml)
    off = wire3d.offline_check(h)
    if not off.get("ok"):
        raise SystemExit("gates.html 零外链校核失败: %s" % off)
    with open(HTML, "w", encoding="utf-8") as f:
        f.write(h)
    d = {"kind": "gate_dashboard", "version": "5.2",
         "passed": not findings, "findings": findings,
         "intercepts": intercepts,
         "self_tests": st, "reports": REPORTS,
         "rows": [{"anchor": a, "evidence": b, "passed": c} for a, b, c in rows],
         "history": {"audit_gate": len(ah), "external_gate": len(eh)},
         "html": {"path": "docs/gates.html", "bytes": len(h.encode()),
                  "offline": off},
         "declaration": "只读既有报告做控制面可视化，不新造判据、不放宽口径；"
                        "历史失败轮如实记为拦截证据（B115）；"
                        "findings 非零即 EXIT=1；不新增器型、不改交付几何"}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    return d


if __name__ == "__main__":
    r = build()
    print("仪表盘：findings %d / self_tests %s / 审核历史 %d / 外部历史 %d / html %d B → %s"
          % (len(r["findings"]), [x["detected"] for x in r["self_tests"]],
             r["history"]["audit_gate"], r["history"]["external_gate"],
             r["html"]["bytes"], "PASS" if r["passed"] else "FAIL"))
    sys.exit(0 if r["passed"] else 1)
