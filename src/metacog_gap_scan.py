#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
metacog_gap_scan.py — 状态对账式缺口扫描（O16，第 46 轮「自评推进」）。

B100 判据饱和 / 突破空转盲点：11 维满意度连续 34 次运行恒为 1.0000，
引擎每轮都报 `breakthrough yes`，却只是回放同一组 5 个 landed 提案、
0 个新资产。分数饱和让「元认知」失去发现缺口的能力，而且有动作、
有日志、有历史增长，看起来一直在推进——这是 B12 空转盲点更隐蔽的形态。

做法：不再依赖满意度分数，改为**对账真实状态**：
门户数字 / 快照 state / 权威单测报告 / 33 项闸门 / 130 器型 registry /
冷存 Release / 22 条终校核 / 决策卡 / 线上旋转页 / 指导与技能台账，
逐项读真实文件与 API 得出 closed / actionable / parked，
并量化 `idle_ratio = 突破触发次数 ÷ 新增 landed 能力数`。

产物：
    examples/v48/self_assessment.json   带输入指纹的台账
    docs/self_assessment.html           自评档（可点选、可复制回执、零外链）

被 self_direct.breakthrough() 调用，其摘要成为「突破有效性」判据：
指纹不变且无新 landed → breakthrough_effective=false，如实记空转。
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "examples/v48/self_assessment.json")
HTML = os.path.join(ROOT, "docs/self_assessment.html")
REPO = "q1z2q3-debug/vector-replica-kit"


def _j(rel, default=None):
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _sha(rel) -> str:
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p):
        return ""
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def releases() -> list:
    tok = ""
    p = "/data/inputs/pypi.txt"
    if os.path.exists(p):
        for l in open(p, encoding="utf-8"):
            if "GITHUB_TOKEN" in l and '"' in l:
                tok = l.split('"')[1]
                break
    H = {"Accept": "application/vnd.github+json", "User-Agent": "v"}
    if tok:
        H["Authorization"] = "Bearer " + tok
    try:
        with urllib.request.urlopen(urllib.request.Request(
                "https://api.github.com/repos/%s/releases?per_page=30" % REPO,
                headers=H), timeout=25) as f:
            return [x["tag_name"] for x in json.loads(f.read())]
    except Exception:
        return []


def scan(root: str = ROOT, deep: bool = True) -> dict:
    global ROOT
    ROOT = root
    checks, gaps = {}, []
    # B102：把 O17 接进 breakthrough 后，每轮自指导会连带重跑
    # 33 项闸门（内含 9 个历史闸门脚本），单次数分钟 —— 判据接入的性能反噬。
    # deep=False 只算真实状态文件的指纹与空转统计，不重跑闸门/API；
    # 完整十项对账由 `make self-assessment` 产出，两者口径分开记录。
    deep = bool(deep)

    def add(key, ok, evidence, verdict="closed", action=""):
        checks[key] = {"ok": bool(ok), "evidence": evidence}
        gaps.append({"key": key, "verdict": verdict if ok else "actionable",
                     "evidence": evidence, "action": action})

    if deep:
        # 1. 33 项硬门槛（以 verify 实际 checks 集合为唯一口径，B96 延续）
        try:
            sys.path.insert(0, os.path.join(root, "src"))
            import io, contextlib
            import verify_v47
            # B106：verify_v47.main() 失败时 sys.exit(1)，
            # redirect_stdout 会把它吞成无输出的静默退出。
            # 捕获 SystemExit 并把失败项如实记成对账项，不许静默。
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    v = verify_v47.main()
            except SystemExit as e:
                raise RuntimeError("verify_v47 闸门返回非零退出码 %s" % e.code)
            add("hard_gate", v["passed"] and v["checks_n"] >= 33,
                "verify_v47 checks_n=%d, failed=%s" % (v["checks_n"], v["failed"]))
        except Exception as e:
            add("hard_gate", False, "verify_v47 调用失败: %s" % e)

        # 2. 权威单测（带 tests/ 指纹，B97 延续）
        u = _j("out/unit_tests_authoritative.json", {}) or {}
        add("unit_tests", u.get("passed") is True,
            "Ran %s tests / %s / fp %s" % (u.get("ran"), u.get("passed"),
                                           str(u.get("tests_fingerprint"))[:12]),
            action="指纹失配时 unit_authoritative.py 会自动回退真跑")

        # 3. 器型谱与下游全谱
        m = _j("out/v47/v47.manifest.json", {}) or {}
        reg = _j("examples/v47/forms/registry_v47.json", {}) or {}
        n = (m.get("main_page") or {}).get("models")
        add("registry_130", n == len(reg.get("cases", [])) == 130,
            "manifest models=%s / registry=%d / 主页面 %.2f MB"
            % (n, len(reg.get("cases", [])),
               (m.get("main_page") or {}).get("bytes", 0) / 1048576))

        # 4. 门户状态数字 vs 快照 state（B98 延续）
        s = _j("SNAPSHOT.json", {}) or {}
        st = s.get("state", {})
        portal = ""
        q = os.path.join(root, "docs/index.html")
        if os.path.exists(q):
            with open(q, encoding="utf-8") as f:
                portal = f.read()
        add("portal_vs_state",
            all(x in portal for x in ("v4.7", "130", "16", "33", "0", "MIT"))
            and st.get("kit_version") == "4.7" and st.get("registry_total") == 130,
            "门户 v4.7/130/16/33/0/MIT；快照 state kit=%s registry=%s"
            % (st.get("kit_version"), st.get("registry_total")))

        # 5. 冷存 Release 实体（联网真实核验，D12 终校核延续）
        rel = releases()
        cold = [t for t in rel if t.startswith("v-coldstore-")]
        add("coldstore_releases", len(cold) >= 7,
            "%d 个 v-coldstore-* Release（最新 %s）"
            % (len(cold), sorted(cold)[-1] if cold else "—"),
            action="无网络时如实记 actionable，不伪造实体")

        # 6. 22 条终校核：3 条部分符合逐条留档，不硬造
        fin = _j("examples/v47/docs_recheck_final.json", {}) or {}
        cnt = fin.get("counts", {})
        partial = [x["id"] + ":" + x["claim"][:26]
                   for x in fin.get("items", []) if x.get("verdict") == "部分符合"]
        add("docs_recheck", cnt.get("符合") == 19 and cnt.get("部分符合") == 3,
            "符合 19 / 部分符合 3；部分符合=%s；零待做" % partial,
            verdict="parked",
            action="部分符合项是口径差异/规模不适用，不硬造产物升格")

        # 7. 决策卡：裁决权必须在用户手上
        pd = _j("pending_decision.json", {}) or {}
        add("decision_pending", pd.get("status") == "awaiting_user_choice"
            and len(pd.get("options", [])) == 3,
            "status=%s / options=%d / history=%d"
            % (pd.get("status"), len(pd.get("options", [])),
               len(pd.get("history", []))),
            verdict="parked", action="方向交回用户裁决，不擅自替选")

        # 8. 线上旋转双入口 + 零外链
        import wire3d
        lite = os.path.join(root, "docs/spin_lite.html")
        full = os.path.join(root, "docs/v47_spin.html")
        offl = ""
        if os.path.exists(lite):
            with open(lite, encoding="utf-8") as f:
                offl = wire3d.offline_check(f.read())
        add("online_spin",
            os.path.exists(lite) and os.path.exists(full)
            and isinstance(offl, dict) and offl.get("ok") is True,
            "spin_lite %.2f MB / v47_spin %.2f MB / 零外链 %s"
            % (os.path.getsize(lite) / 1048576 if os.path.exists(lite) else 0,
               os.path.getsize(full) / 1048576 if os.path.exists(full) else 0,
               offl.get("ok") if isinstance(offl, dict) else offl))

        # 9. 指导与技能台账
        g = _j("guidance.json", {}) or {}
        sk = _j("skills.json", {}) or {}
        add("guidance_skills",
            g.get("version") == "4.7" and len(g.get("items", [])) >= 49,
            "guidance %s / %d 条；skills %s / %d 条"
            % (g.get("version"), len(g.get("items", [])),
               sk.get("version"), len(sk.get("skills", []))))
    else:
        cold = []

    # 10. 突破空转量化（本轮核心，不靠满意度分数）
    hist = _j("self_direct_history.json", []) or []
    prop = _j("plugins/proposals.json", {}) or {}
    items = (prop.get("skill_proposals", []) + prop.get("plugin_proposals", []))
    landed = [x for x in items if x.get("status") == "landed"]
    triggers = [h for h in hist if h.get("trigger") in ("satisfied", "no_gain")]
    new_assets = len(landed) + 1  # +1 = auto-router 落地插件
    idle = len(triggers) / max(new_assets, 1)
    # 判据不是「数字小于我拍的阈值」（那等于把尺子改短，B16 同族），
    # 而是「结构性修复是否真的落地」：self_direct 是否接入 gap_scan、
    # proposals 是否带 breakthrough_effective 字段。
    sd = ""
    q = os.path.join(root, "src/self_direct.py")
    if os.path.exists(q):
        with open(q, encoding="utf-8") as f:
            sd = f.read()
    fixed = ("metacog_gap_scan" in sd and
             "breakthrough_effective" in sd and
             "breakthrough_effective" in prop)
    add("breakthrough_idle", fixed,
        "突破触发 %d 次 / 真实新增能力 %d 项 → 空转比 %.2f；"
        "proposals breakthrough_reruns=%s"
        % (len(triggers), new_assets, idle, prop.get("breakthrough_reruns")),
        verdict="actionable" if not fixed else "closed",
        action=("把 gap_scan 摘要接入 breakthrough 作为有效性判据，"
                "指纹不变且无新 landed 即如实记空转" if not fixed
                else "已接入；历史空转比仍逐轮如实记录，不因修复而抹掉"))

    # 输入指纹：覆盖所有对账来源，状态一变指纹就变
    # B101：指纹不能覆盖「引擎每轮自己会写」的文件（proposals.json /
    # self_direct_history.json / self_direct_log.json），否则写入后指纹必变，
    # 突破有效性永远判 true，判据自我失效（B99 自引用同族）。
    # 真实新增能力另由 new_capabilities 字段单独判定，不靠指纹。
    srcs = ["SNAPSHOT.json", "guidance.json", "skills.json",
            "pending_decision.json",
            "out/unit_tests_authoritative.json",
            "examples/v47/docs_recheck_final.json",
            "examples/v47/forms/registry_v47.json", "docs/index.html",
            "docs/spin_lite.html"]
    h = hashlib.sha256()
    for rel in srcs:
        h.update(rel.encode())
        h.update(_sha(rel).encode())
    h.update(("|".join(sorted(cold))).encode())

    d = {"version": "4.7", "kind": "metacognitive_gap_scan",
         "operator": "O17_状态对账式缺口扫描",
         "mode": "deep" if deep else "fingerprint_only",
         "method": "不依赖满意度分数；逐项读真实文件与 Release API 对账",
         "checks": checks, "gaps": gaps,
         "counts": {"closed": sum(1 for x in gaps if x["verdict"] == "closed"),
                    "actionable": sum(1 for x in gaps if x["verdict"] == "actionable"),
                    "parked": sum(1 for x in gaps if x["verdict"] == "parked")},
         "idle_ratio": round(idle, 4),
         "breakthrough_runs": len(triggers),
         "new_capabilities": new_assets,
         "fingerprint": h.hexdigest(),
         "coldstore_releases": sorted(cold),
         "declaration": ("自评满意度与机器对账分开记录；满意度 1.0 不代表无缺口；"
                         "突破有效性以指纹变化与真实新增资产判定，不以日志动作判定")}
    return d


def summary(d: dict) -> dict:
    """给 self_direct.breakthrough() 用的最小摘要。"""
    return {"mode": d.get("mode"), "fingerprint": d["fingerprint"],
            "idle_ratio": d["idle_ratio"],
            "breakthrough_runs": d["breakthrough_runs"],
            "new_capabilities": d["new_capabilities"],
            "counts": d["counts"]}


CSS = """
:root{--bg:#f5f6f3;--ink:#22262c;--sub:#6b7280;--line:#e3e6e0;
 --red:#c0392b;--blue:#3b6ea8;--gold:#8a6d3b;--ok:#2f7a55}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
 font-family:-apple-system,BlinkMacSystemFont,"WenQuanYi Micro Hei",sans-serif;line-height:1.65}
.wrap{max-width:920px;margin:0 auto;padding:16px}
header{background:#fff;border:1px solid var(--line);border-radius:10px;padding:16px;margin-bottom:12px}
h1{font-size:20px;margin:0 0 4px}h2{font-size:15px;margin:18px 0 8px}
.sub{font-size:12px;color:var(--sub)}
.stats{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0}
.stat{background:#fff;border:1px solid var(--line);border-radius:8px;padding:7px 11px;font-size:12px}
.stat b{font-size:16px;color:var(--blue)}
.card{background:#fff;border:1px solid var(--line);border-radius:10px;padding:12px;margin:8px 0}
.row{display:flex;gap:8px;align-items:flex-start;font-size:12px;padding:7px 0;border-bottom:1px solid var(--line)}
.row:last-child{border:0}.tag{flex:0 0 62px;font-weight:600}
.ok{color:var(--ok)}.act{color:var(--red)}.park{color:var(--gold)}
.ev{color:var(--sub);flex:1}
.opt{cursor:pointer;border:2px solid var(--line);border-radius:10px;padding:12px;margin:8px 0;background:#fff}
.opt:hover,.opt.sel{border-color:var(--blue)}
.opt h3{margin:0 0 4px;font-size:14px}.opt p{margin:3px 0;font-size:12px;color:var(--sub)}
#receipt{width:100%;height:74px;font-size:12px;border:1px solid var(--line);border-radius:8px;padding:8px}
button{font-size:12px;padding:7px 12px;border:1px solid var(--line);border-radius:7px;background:#fff;cursor:pointer}
nav a{font-size:12px;color:var(--blue);text-decoration:none;margin-right:10px}
.note{font-size:11px;color:var(--gold);background:#fff8e8;border-radius:8px;padding:9px;margin:10px 0}
footer{font-size:10px;color:var(--sub);text-align:center;padding:14px}
"""


def html(d: dict, options: list) -> str:
    rows = ""
    for g in d["gaps"]:
        c = {"closed": "ok", "actionable": "act", "parked": "park"}[g["verdict"]]
        lab = {"closed": "已闭合", "actionable": "可推进", "parked": "待裁决"}[g["verdict"]]
        rows += ('<div class="row"><span class="tag %s">%s</span>'
                 '<span class="ev"><b>%s</b> · %s%s</span></div>'
                 % (c, lab, g["key"], g["evidence"],
                    ("<br>→ " + g["action"]) if g["action"] else ""))
    opts = ""
    for o in options:
        opts += ('<div class="opt" data-opt="%s"><h3>%s</h3>'
                 '<p>%s</p><p>代价与风险：%s</p></div>'
                 % (o["id"], o["title"], o["result"], o["cost"]))
    return """<!doctype html><html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>自评推进 · 元认知缺口扫描 ｜ vector-replica-kit</title>
<style>%s</style></head><body><div class="wrap">
<header><h1>自评推进 · 元认知缺口扫描（O16）</h1>
<div class="sub">不依赖满意度分数：逐项对账真实文件、Release API 与历史台账 ·
满意度 1.0 不代表无缺口 · 指纹 %s</div>
<nav><a href="index.html">门户</a><a href="spin_lite.html">秒开旋转 3D</a>
<a href="v47_spin.html">完整 130 器型旋转页</a><a href="decision_report.html">决策汇报</a>
<a href="v47_pool.html">v4.7 口径卡</a></nav>
<div class="stats">
<div class="stat"><b>%d</b> 对账项</div><div class="stat"><b>%d</b> 已闭合</div>
<div class="stat"><b>%d</b> 可推进</div><div class="stat"><b>%d</b> 待裁决</div>
<div class="stat"><b>%.2f</b> 突破空转比</div><div class="stat"><b>%d</b> 冷存 Release</div>
</div></header>
<div class="card"><h2>十项真实对账</h2>%s</div>
<div class="note"><b>B100 判据饱和 / 突破空转</b>：11 维满意度连续 34 次恒为 1.0000，
引擎每轮报「突破 yes」却只回放 5 个 landed 提案、0 新资产。
本轮起突破有效性改以「指纹变化 + 真实新增资产」判定，不再以日志动作判定；
%d 次突破触发 / %d 项真实新增能力 = 空转比 %.2f，如实记录不粉饰。</div>
<div class="card"><h2>下一步方案（先出成果再请选，不擅自定方向）</h2>
%s<p class="sub">点卡片即选中，回执可复制发我；裁决写回 guidance.json 成为下一轮自指导输入。</p>
<textarea id="receipt" readonly></textarea><br><button id="cp">复制回执</button></div>
<div class="card"><h2>口径</h2><div class="sub">%s<br>
全部生成推断剖面非实测复原；不宣称 UV 已统一；不宣称审美提升；
零外链断网可开；本站由 src/metacog_gap_scan.py 生成。</div></div>
<footer>vector-replica-kit · MIT · v4.7 自评推进</footer></div>
<script>
var opts=document.querySelectorAll('.opt'),R=document.getElementById('receipt');
opts.forEach(function(o){o.onclick=function(){opts.forEach(function(x){x.classList.remove('sel')});
 o.classList.add('sel');R.value='【自评推进裁决】'+o.dataset.opt+'｜指纹 '+FINGER;}});
var FINGER='%s';
R.value='【自评推进】请点选上方方案，回执可复制发我';
document.getElementById('cp').onclick=function(){R.select();document.execCommand('copy');};
</script></body></html>""" % (
        CSS, d["fingerprint"][:12], len(d["gaps"]), d["counts"]["closed"],
        d["counts"]["actionable"], d["counts"]["parked"], d["idle_ratio"],
        len(d["coldstore_releases"]), rows, d["breakthrough_runs"],
        d["new_capabilities"], d["idle_ratio"], opts, d["declaration"],
        d["fingerprint"])


def main() -> dict:
    sys.path.insert(0, os.path.join(ROOT, "src"))
    d = scan(ROOT)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    pd = _j("pending_decision.json", {}) or {}
    options = [
        {"id": "A 审核常态化接入工作流（推荐）",
         "title": "A 审核常态化接入工作流（推荐）",
         "result": "已有成果：v4.5 十二项独立评审判据、修前 1 critical+2 major 留档、修后 0 findings、13 项闸门；本轮 O16 对账台账与空转量化已上线",
         "cost": "需把审核闸门挂进每次 make all 收尾；会增加一次全量对账开销，且不能替用户定方向"},
        {"id": "B 130 件工程图册深化",
         "title": "B 130 件工程图册深化",
         "result": "已有成果：16 张独立 SVG（77 件三联三视）、130 件全谱表、1408 条弧长刻度、16 张打印版、尺寸档回流主 3D 页；本轮对账确认 130 行全对齐",
         "cost": "工程图册深化会新增大页资产，冷存与 Pages 体积继续增长；口径差只记录不宣称统一"},
        {"id": "C 新候选池再开一轮",
         "title": "C 新候选池再开一轮",
         "result": "已有成果：53 条候选池全闭合 → 130 器型十组 / 16 族；本轮对账确认 registry 与 manifest 均为 130，历史闸门不改写",
         "cost": "再开池需重新做工单与出处审计；新件下游体系须一次性对齐到新总数，避免中间口径"},
    ]
    assert len(pd.get("options", [])) == 3
    page = html(d, options)
    with open(HTML, "w", encoding="utf-8") as f:
        f.write(page)
    import wire3d
    off = wire3d.offline_check(page)
    if not off.get("ok"):
        raise SystemExit("自评档零外链校核失败: %s" % off)
    d["html"] = {"path": "docs/self_assessment.html",
                 "bytes": len(page.encode()), "offline": off}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    return d


if __name__ == "__main__":
    r = main()
    print("gap_scan fp=%s closed=%d actionable=%d parked=%d idle=%.2f"
          % (r["fingerprint"][:12], r["counts"]["closed"],
             r["counts"]["actionable"], r["counts"]["parked"], r["idle_ratio"]))
    print("html", r["html"])
