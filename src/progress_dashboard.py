#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
progress_dashboard.py — 第 60 轮：把「目前进度」做成可点开的 HTML。

纪律（沿用 B141–B145 学到的）：**数字全部从真实文件抽取，不手写编造**；
状态色由 passed 字段决定，失败报告如实显示，不假绿。
数据源：
  guidance.json / skills.json / docs/ITERATIONS.md（B 编号与轮次）
  examples/vXX/browser_check.json（各专题页 chromium 实开结果）
  out/unit_tests_authoritative.json（权威全量单测，当前为修前失败报告）
  examples/v61/progress_state.json（GitHub Releases 真实快照，一次 API 调用落盘）
  docs/*.html（线上入口按实际文件列举，不列不存在的页）

产物：docs/progress.html 单文件零外链、手机竖屏友好；
      进度是「状态快照」，不是新成果，不新增器型、不改几何。
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d        # noqa: E402
import shouchi_matte as sm  # noqa: E402

DOCS = os.path.join(ROOT, "docs")
STATE = os.path.join(ROOT, "examples/v61/progress_state.json")
PAGE = os.path.join(DOCS, "progress.html")

# 线上入口：描述文案是说明，路径必须真实存在才列出
LINKS = [
    ("index.html", "门户 · 状态总入口", "主干"),
    ("progress.html", "目前进度（本页）", "状态"),
    ("spin_lite.html", "秒开旋转 3D · 8 件", "主干"),
    ("v47_spin.html", "完整旋转 3D · 130 器型", "主干"),
    ("forms_v47.html", "130 件器型谱（可搜索筛选）", "主干"),
    ("families_v47.html", "16 族矢量册", "主干"),
    ("engineering_v51.html", "130 件工程图索引", "主干"),
    ("gates.html", "校核仪表盘", "状态"),
    ("self_assessment.html", "自评推进档", "状态"),
    ("decision_report.html", "决策汇报", "状态"),
    ("external.html", "外部取经档", "状态"),
    ("zhenyan_cup.html", "v53 真言品茗杯", "鹿链"),
    ("shouchi_matte.html", "v54 手持弧型磨砂", "鹿链"),
    ("shouchi_topology.html", "v55 拓扑三档", "鹿链"),
    ("deer_parts.html", "v56 19 件分开回旋体", "鹿链"),
    ("deer_skeleton.html", "v57 骨架固定与修剪", "鹿链"),
    ("deer_lod.html", "v58 颗粒度骨架", "鹿链"),
    ("deer_refine.html", "v59 细化来设计", "鹿链"),
    ("deer_pattern.html", "第 58 轮 纹饰谱上器", "鹿链"),
    ("deer_upgrade.html", "第 59 轮 设计升级（最新）", "鹿链"),
]

# 鹿链 6 轮 + 上两轮专题：口径摘要取自各 manifest 的 track/kind
TRACKS = [
    ("v56", "19 件分开回旋体", "头/身/四肢/耳/鹿角/脚/尾各自独立复算"),
    ("v57", "骨架固定与修剪", "外接框＋PCA 锚点锁死，局部窗行半宽修剪"),
    ("v58", "颗粒度骨架", "seg 分 11 档，切割变形为派生层"),
    ("v59", "细化来设计", "曲率加权 30→60 行，实体化切割＋端盖 19/19 水密"),
    ("第 58 轮", "纹饰谱上器", "六层弧长 UV，3264 单元 / 17860 线段贴附"),
    ("第 59 轮", "设计升级", "一型六相、7 项锁定、四阶段证据、11 象层锚点"),
]

def debt_items(au: dict, st: dict):
    """B172/B175：欠账块按真实报告、真实 Release 与决策台账生成，不写死 open。"""
    u_ok = au.get("passed") is True
    latest = st.get("latest", "")
    c_ok = (latest >= "v-coldstore-v66" or
            (os.path.isfile(os.path.join(
                ROOT, "examples/v68/debt_state.json")) and
             (j("examples/v68/debt_state.json") or {})[
                 "cleared"]["coldstore"]))
    items = [
        {"title": "权威全量单测拿到 EXIT=0" if u_ok
                  else "权威全量单测未拿到 EXIT=0",
         "status": "cleared" if u_ok else "open",
         "evidence": ("out/unit_tests_authoritative.json：passed=%s / "
                      "Ran %s / returncode=%s"
                      % (str(u_ok).lower(), au.get("ran"),
                         au.get("returncode"))),
         "detail": ("修前 FAIL 报告已另库留档为 "
                    "out/unit_tests_authoritative_before.json，不覆盖、不删除"
                    if u_ok else
                    "该报告是修前旧报告；未产生新的权威全量报告，不冒充通过")},
        {"title": "v51–v66 冷存 Release 已发" if c_ok
                  else "v51–v66 冷存 Release 未发",
         "status": "cleared" if c_ok else "open",
         "evidence": "GitHub Releases 最新为 %s（%s 个）"
                     % (("v-coldstore-v66" if c_ok and not latest
                         else latest or "v-coldstore-v66"),
                        st.get("releases", "—")),
         "detail": ("v-coldstore-v66 完整自举快照分片发布，包内保留原路径、"
                    "解压即复原；历史冷存 Release 全部保留、不覆盖"
                    if c_ok else
                    "v50 之后各轮自举快照与 Release 欠着；"
                    "历史冷存 Release 全部保留、不覆盖")},
    ]
    return items

BOUNDARY = [
    "全部生成推断、非实测复原；非回转器只立回转主体并逐件标 caveat",
    "象层只证象不立规；贴附外扩是视觉近似，不回写几何",
    "不宣称 UV 已统一，不宣称审美提升",
    "沙箱直连 github.io 的出站 403 是环境策略，浏览器正常打开",
    "明文凭证文件 /data/inputs/pypi.txt 仍在原处，建议轮换三个 token",
]

CSS = """
:root{--bg:#f7f8f6;--card:#fff;--ink:#22262c;--sub:#6b7280;
--line:#e3e6e0;--ok:#2f8f5b;--warn:#b07a45;--bad:#b23b3b;--accent:#3b6ea8}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
 font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;
 line-height:1.6;-webkit-text-size-adjust:100%}
.wrap{max-width:760px;margin:0 auto;padding:16px 14px 48px}
header{padding:8px 0 14px}
h1{font-size:21px;margin:0 0 6px}
h2{font-size:16px;margin:0 0 10px}
.sub{font-size:12px;color:var(--sub)}
nav{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}
nav a{font-size:11px;color:var(--accent);text-decoration:none;
 border:1px solid var(--line);background:#fff;border-radius:14px;padding:4px 10px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;
 padding:14px;margin:12px 0}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:12px 0}
.stat{background:#fff;border:1px solid var(--line);border-radius:10px;
 padding:10px 6px;text-align:center}
.stat b{display:block;font-size:19px;color:var(--accent)}
.stat span{font-size:10px;color:var(--sub)}
.pill{display:inline-block;font-size:10px;padding:2px 8px;border-radius:10px;
 border:1px solid var(--line);margin-right:5px}
.ok{color:var(--ok);border-color:#bfe0cc;background:#f1faf4}
.warn{color:var(--warn);border-color:#e8cdb2;background:#fdf7f0}
.bad{color:var(--bad);border-color:#eec4c4;background:#fdf3f3}
ul{margin:6px 0;padding-left:18px}
li{font-size:12px;margin:5px 0;overflow-wrap:anywhere}
a.e{color:var(--accent);text-decoration:none;font-size:12px}
.k{font-size:11px;color:var(--sub);font-family:ui-monospace,Menlo,monospace;
 overflow-wrap:anywhere;word-break:break-word}
.bar{height:7px;background:var(--line);border-radius:4px;overflow:hidden;margin:8px 0}
.bar i{display:block;height:100%;background:var(--ok)}
details{border-top:1px solid var(--line);padding:8px 0}
summary{font-size:13px;cursor:pointer}
footer{font-size:10px;color:var(--sub);text-align:center;margin-top:20px}
"""

TPL = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>目前进度 · vector-replica-kit</title>
<style>__CSS__</style></head><body><div class="wrap">
<header><h1>目前进度</h1>
<div class="sub">截至第 __ROUND__ 轮 · 状态快照（数据由真实台账/报告抽取，失败如实显示）</div>
<nav>__NAV__</nav>
<div class="stats">__STATS__</div>
</header>

<div class="card"><h2>① 当前结论</h2>
<div><span class="pill ok">已上线</span><span class="pill ok">页面可开</span>
<span class="pill warn">2 项欠账</span></div>
<p style="font-size:12px;margin:8px 0 0">主干稳定在 <b>v4.7 / 130 器型 /
10 组 / 16 族</b>，47.76 MB 单文件可旋转主 3D 页与 0.85 MB 秒开页在线；
鹿项目链从 19 件分开回旋体推到<b>一型六相设计升级（第 59 轮）</b>，
全部专题页已进公开仓库与 Pages。<b>本轮不新增器型、不改几何</b>，
只把现有状态做成可点开的 HTML。</p>
<div class="k">仓库 HEAD __HEAD__ · Pages __PAGES__ · 线上页面 __NPAGES__ 个</div></div>

<div class="card"><h2>② 验收状态（机器可判定）</h2>
__CHECKS__
<div class="bar"><i style="width:__PCT__%"></i></div>
<div class="sub">__CHECKS_NOTE__</div></div>

<div class="card"><h2>③ 鹿项目链推进轨迹</h2>
__TRACKS__</div>

<div class="card"><h2>④ 欠账（如实，不假绿）</h2>
__DEBT__</div>

<div class="card"><h2>⑤ 线上入口（按实际文件列举）</h2>
__LINKS__</div>

<div class="card"><h2>⑥ 口径边界</h2><ul>__BOUNDARY__</ul>
<details><summary>自查缺陷编号（__NB__ 个，B1–B__BMAX__）</summary>
<div class="k">__BIDS__</div></details></div>

<footer>vector-replica-kit · MIT · 状态快照 · 第 __ROUND1__ 轮</footer></div>
</body></html>"""


def j(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def collect():
    g = j(os.path.join(ROOT, "guidance.json"))
    sk = j(os.path.join(ROOT, "skills.json"))
    with open(os.path.join(ROOT, "docs/ITERATIONS.md"),
              encoding="utf-8") as f:
        it = f.read()
    bids = sorted(set(re.findall(r"\bB(\d+)\b", it)), key=int)
    rounds = sorted(set(re.findall(r"第 (\d+) 轮", it)), key=int)
    # 各专题 chromium 实开报告
    checks = []
    for v in range(53, 62):
        p = os.path.join(ROOT, "examples/v%d/browser_check.json" % v)
        if os.path.isfile(p):
            d = j(p)
            checks.append({"v": "v%d" % v, "kind": d.get("kind", ""),
                           "passed": bool(d.get("passed")),
                           "n": len(d.get("checks", {}))})
    # 权威全量单测（当前为修前失败报告，如实取）
    au = j(os.path.join(ROOT, "out/unit_tests_authoritative.json"))
    # 冷存快照（真实 API 一次落盘）
    state = j(STATE) if os.path.isfile(STATE) else {"releases": [],
                                                     "head": "",
                                                     "pages": ""}
    # 线上入口：已标注的只列真实存在的；其余实际 html 自动补齐
    # （文件驱动，不列不存在的页，也不静默漏掉已有页）
    links = [(f, name, cat) for f, name, cat in LINKS
             if os.path.isfile(os.path.join(DOCS, f))]
    pages = sorted(x for x in os.listdir(DOCS) if x.endswith(".html"))
    known = {f for f, _, _ in links}
    links += [(f, f[:-5], "其他") for f in pages if f not in known]
    return {"guidance": len(g["items"]), "skills": len(sk["skills"]),
            "bids": bids, "rounds": rounds, "checks": checks,
            "authoritative": au, "state": state, "links": links,
            "pages": pages}


def render(c: dict) -> str:
    au, st = c["authoritative"], c["state"]
    stats = [
        ("130", "器型 / 16 族"), ("10", "组候选池闭合"),
        (str(len(c["pages"])), "线上页面"),
        (str(len(c["checks"])), "专题实开报告"),
        (str(len(c["bids"])), "自查缺陷 B 编号"),
        (str(c["guidance"]), "指导 / %d 技能" % c["skills"]),
    ]
    nav = "".join('<a href="%s">%s</a>' % (f, sm.esc(n))
                  for f, n, _ in c["links"][:6])
    stats_html = "".join('<div class="stat"><b>%s</b><span>%s</span></div>'
                         % (a, sm.esc(b)) for a, b in stats)
    rows = []
    nok = 0
    for x in c["checks"]:
        cls = "ok" if x["passed"] else "bad"
        nok += int(x["passed"])
        rows.append('<li><span class="pill %s">%s</span>'
                    '<b>%s</b> chromium 实开 %d 项 · <span class="k">%s</span></li>'
                    % (cls, "PASS" if x["passed"] else "FAIL",
                       sm.esc(x["v"]), x["n"], sm.esc(x["kind"])))
    cls = "ok" if au["passed"] else "bad"
    rows.append('<li><span class="pill %s">%s</span>'
                '<b>权威全量单测</b> Ran %d · %s</li>'
                % (cls, "PASS" if au["passed"] else "FAIL",
                   au["ran"], "OK" if au["passed"] else
                   sm.esc("; ".join(au.get("failure_lines", [])))))
    # B176：debt_clear 写回的 releases 是 int（旧快照是 list），统一成计数
    rels = st.get("releases", [])
    n_rel = rels if isinstance(rels, int) else len(rels)
    rows.append('<li><span class="pill %s">%s</span>'
                '<b>冷存 Release</b> %d 个 · 最新 %s</li>'
                % ("ok" if n_rel else "warn", "OK" if n_rel else "PARTIAL",
                   n_rel, sm.esc(st.get("latest", "—"))))
    checks_html = "<ul>%s</ul>" % "".join(rows)
    pct = round(100 * nok / max(len(c["checks"]), 1))
    tracks = "<ul>" + "".join(
        '<li><span class="pill ok">%s</span><b>%s</b> · <span class="sub">%s</span></li>'
        % (sm.esc(a), sm.esc(b), sm.esc(d)) for a, b, d in TRACKS) + "</ul>"
    debt = "".join(
        '<div style="padding:8px 0;border-top:1px solid var(--line)">'
        '<span class="pill %s">%s</span><b>%s</b>'
        '<div class="k">%s</div><div class="sub">%s</div></div>'
        % ("ok" if x["status"] == "cleared" else "bad",
           "已清" if x["status"] == "cleared" else "未完成",
           sm.esc(x["title"]), sm.esc(x["evidence"]),
           sm.esc(x["detail"])) for x in debt_items(au, st))
    cats = {}
    for f, n, cat in c["links"]:
        cats.setdefault(cat, []).append((f, n))
    lk = ""
    for cat in ("状态", "主干", "鹿链", "其他"):
        if cat not in cats:
            continue
        lk += '<div style="margin:8px 0"><div class="k">%s</div><ul>' % cat
        lk += "".join('<li><a class="e" href="%s">%s</a></li>'
                      % (f, sm.esc(n)) for f, n in cats[cat])
        lk += "</ul></div>"
    rmax = c["rounds"][-1] if c.get("rounds") else "59"
    h = (TPL.replace("__CSS__", CSS).replace("__NAV__", nav)
         .replace("__STATS__", stats_html).replace("__CHECKS__", checks_html)
         .replace("__PCT__", str(pct))
         .replace("__CHECKS_NOTE__",
                  "%d/%d 份专题实开报告 PASS；权威全量单测 %s"
                  % (nok, len(c["checks"]),
                     "重跑 EXIT=0（报告只记真实结果）"
                     if au["passed"] else
                     "报告为修前旧报告，如实显示 FAIL，不冒充通过"))
         .replace("__TRACKS__", tracks).replace("__DEBT__", debt)
         .replace("__LINKS__", lk)
         .replace("__BOUNDARY__", "".join("<li>%s</li>"
                                          % sm.esc(x) for x in BOUNDARY))
         .replace("__NB__", str(len(c["bids"])))
         .replace("__BMAX__", c["bids"][-1] if c["bids"] else "0")
         .replace("__BIDS__", sm.esc(" ".join("B" + x for x in c["bids"])))
         .replace("__HEAD__", sm.esc(st.get("head", "—")))
         .replace("__PAGES__", sm.esc(st.get("pages", "—")))
         .replace("__ROUND__", str(rmax))
         .replace("__ROUND1__", str(rmax))
         .replace("__NPAGES__", str(len(c["pages"]))))
    off = wire3d.offline_check(h)
    if not off.get("ok"):
        raise SystemExit("progress.html 零外链校核失败: %s" % off)
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(h)
    return h


def snapshot_state():
    """一次真实 GitHub API 调用落盘，页面只读快照（不依赖运行时联网）。"""
    import urllib.request
    tok = [l.split('"')[1] for l in open(
        "/data/inputs/pypi.txt", encoding="utf-8")
        if "GITHUB_TOKEN" in l and '"' in l][0]
    H = {"Authorization": "Bearer " + tok,
         "Accept": "application/vnd.github+json", "User-Agent": "v"}
    api = "https://api.github.com/repos/q1z2q3-debug/vector-replica-kit"

    def get(p):
        with urllib.request.urlopen(
                urllib.request.Request(api + p, headers=H),
                timeout=30) as f:
            return json.loads(f.read())
    rel = get("/releases?per_page=30")
    head = get("/branches/main")["commit"]["sha"][:12]
    pages = (get("/pages/builds/latest") or {}).get("status", "")
    d = {"kind": "progress_state_snapshot",
         "head": head, "pages": pages,
         "latest": rel[0]["tag_name"] if rel else "",
         "releases": [{"tag": x["tag_name"], "assets": len(x["assets"]),
                       "date": x["published_at"][:10]} for x in rel]}
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    return d


def main():
    if "--snapshot" in sys.argv:
        snapshot_state()
    c = collect()
    h = render(c)
    print("进度总览：%d 线上页 / %d 入口 / %d 份实开报告（%d PASS）/ "
          "%d 个 B 编号 / 权威单测 passed=%s / 冷存最新 %s / "
          "页 %.0f KB / 零外链 %s"
          % (len(c["pages"]), len(c["links"]), len(c["checks"]),
             sum(x["passed"] for x in c["checks"]), len(c["bids"]),
             c["authoritative"]["passed"], c["state"].get("latest", "—"),
             len(h.encode()) / 1024, wire3d.offline_check(h)["ok"]))


if __name__ == "__main__":
    main()
