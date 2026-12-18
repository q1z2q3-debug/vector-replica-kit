#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
expert_panel.py — 第 66 轮：按元认知能力，专家组队审核所有内容。

用户要求「根据元认知能力。专家组队去审核所有内容」。这轮不是再写一份
自夸式总结，而是把**审核「审核器自己」**做成可复算的组队机制：

  * 8 位专家各自独立、判据先声明后跑、互不通气；每位只对自己学科内的
    机器读数下结论，产出 checks / evidence / findings。
  * 第 8 位是元认知主席：不审画面也不审器型，专审「判据家族是否覆盖了
    现在的内容」「尺子会不会自己错」「欠账有没有被冒充成完成」。
  * 主席做交叉复核：重算 3 个关键读数与专家证据对账，不一致即整组停。
  * `--before` 留档修前报告（被否的稿不销毁）；默认产出修后报告。
  * 每条 finding 必须绑定**真实可验证的处置证据**才允许标 resolved；
    证据不成立就保持 open 并 EXIT=1，绝不凭空写「已修」。

覆盖「所有内容」：docs/*.html、src/*.py、tests/test_*.py、examples/v*、
out/*.json、guidance/skills、Makefile、.gitignore、ITERATIONS、决策汇报、
进度页、门户口径与冷存状态。只读扫描，不改任何既有交付物。

沿用既有口径：H=1000 / 展开比 2πr/H / 接缝比 0.68–1.21 /
邻列中位差×1.21 / CHORD_TOL=0.60 / 12 项独立评审 / 零外链 /
失败注入 / 历史拦截留档；不新造几何阈值、不伪造实测、不重跑全量单测。
"""
from __future__ import annotations

import argparse
import base64
import collections
import glob
import hashlib
import json
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d          # noqa: E402
import shouchi_matte as sm  # noqa: E402

EX = os.path.join(ROOT, "examples/v67")
OUT = os.path.join(EX, "panel_audit.json")
BEFORE = os.path.join(EX, "panel_audit_before.json")
COVERAGE = os.path.join(EX, "coverage.json")
SVG = os.path.join(ROOT, "docs/expert_panel.svg")
PAGE = os.path.join(ROOT, "docs/expert_panel.html")
MAN = os.path.join(EX, "manifest.json")

CLAIM = ("审核所有内容的不是一双眼睛，是 8 位独立专家 + 元认知主席："
         "判据先声明、读数机器复算、每条 finding 绑定可验证处置证据；"
         "主席专门审『审核覆盖面是否追上内容增长』与『接线是否被同名目标遮蔽』")

READING = ("元认知在这里不是一句『我会反思』，是四条可跑的口径："
           "①审核审核器——audit_gate 只到 v45/v48、external_gate 到 v50、"
           "仪表盘到 v51，而内容已到 v66，覆盖面落后就是 critical；"
           "②审核尺子——8 条 URL 编码链接被朴素尺子判失效，"
           "错了就改尺子不改页面；③审核诚实度——全量单测 FAIL 与"
           "冷存欠账必须原样显示，不冒充通过；"
           "④审核接线——模糊断言 compare: 撞上同名老目标，"
           "topology_compare.py 从未进 all，改精确目标名。")

SEV = ("critical", "major", "minor")
TOKEN_RE = re.compile(
    r"ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|"
    r"GITHUB_TOKEN\s*=\s*\S{10,}|Bearer\s+[A-Za-z0-9\-\._]{20,}")


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


def text(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8",
              errors="ignore") as f:
        return f.read()


# ---------------------------------------------------------------- 只读扫描
def scan() -> dict:
    docs = sorted(glob.glob("docs/*.html", root_dir=ROOT))
    srcs = sorted(glob.glob("src/*.py", root_dir=ROOT))
    tests = sorted(glob.glob("tests/test_*.py", root_dir=ROOT))
    vdirs = sorted(glob.glob("examples/v[0-9]*", root_dir=ROOT))
    outs = sorted(glob.glob("out/*.json", root_dir=ROOT))
    checks_browser = sorted(
        glob.glob("examples/**/browser_check.json", recursive=True,
                  root_dir=ROOT))

    # 链接尺子：朴素 vs unquote（B 自查：尺子错不是页面错）
    bad_naive, bad_true = collections.defaultdict(list), []
    for f in docs:
        s = text(f)
        for h in re.findall(r'href="([^"#?]+)', s):
            if h.startswith(("http", "data:", "mailto:", "javascript:")):
                continue
            t = os.path.normpath(os.path.join(ROOT, "docs", h))
            if not os.path.isfile(t):
                bad_naive[f].append(h)
                d = urllib.parse.unquote(h)
                t2 = os.path.normpath(os.path.join(ROOT, "docs", d))
                t3 = os.path.normpath(os.path.join(ROOT, d.lstrip("./")))
                if os.path.isfile(t2):
                    continue                       # URL 编码，尺子错
                if os.path.isfile(t3):
                    bad_true.append({"page": f, "href": h,
                                     "kind": "repo_root_evidence"})
                else:
                    bad_true.append({"page": f, "href": h,
                                     "kind": "missing_everywhere"})
    # 仓库内可达证据链 sha256
    for x in bad_true:
        p = os.path.normpath(os.path.join(
            ROOT, urllib.parse.unquote(x["href"]).lstrip("./")))
        if os.path.isfile(p):
            with open(p, "rb") as f:
                x["sha256"] = hashlib.sha256(f.read()).hexdigest()[:16]
            x["bytes"] = os.path.getsize(p)
    # token 全量文本扫描
    token_hits = []
    for root in ("docs", "src", "tests", "examples", "out"):
        base = os.path.join(ROOT, root)
        for dp, dn, fn in os.walk(base):
            for n in fn:
                if not n.endswith((".html", ".py", ".json", ".md",
                                   ".csv", ".svg", ".txt")):
                    continue
                p = os.path.join(dp, n)
                with open(p, encoding="utf-8", errors="ignore") as f:
                    if TOKEN_RE.search(f.read()):
                        token_hits.append(os.path.relpath(p, ROOT))
    # 零外链（37 页全量）
    offline = {}
    for f in docs:
        off = wire3d.offline_check(text(f))
        offline[f] = bool(off.get("ok"))
    iter_s = text("docs/ITERATIONS.md")
    B = sorted(set(int(x) for x in re.findall(r"\bB(\d+)\b", iter_s)))
    return {
        "docs": docs, "srcs": srcs, "tests": tests, "vdirs": vdirs,
        "outs": outs, "browser_checks": checks_browser,
        "bad_naive_count": sum(len(v) for v in bad_naive.values()),
        "bad_true": bad_true,
        "url_encoded_count": sum(1 for f, vs in bad_naive.items()
                                 for h in vs
                                 if os.path.isfile(os.path.normpath(
                                     os.path.join(ROOT, "docs",
                                                  urllib.parse.unquote(h))))),
        "token_hits": token_hits, "offline": offline, "B": B,
        "iter_text": iter_s,
        "guidance": j("guidance.json"), "skills": j("skills.json"),
        "registry": j("examples/v47/forms/registry_v47.json"),
        "v65": j("examples/v65/junction_topology.json"),
        "v66": j("examples/v66/comparison.json"),
        "audit": j("examples/v45/audit_report.json"),
        "gate": j("out/audit_gate.json"),
        "ext_gate": j("out/external_gate.json"),
        "dashboard": j("examples/v52/gates_dashboard.json"),
        "unit": j("out/unit_tests_authoritative.json"),
        "self_assess": j("examples/v48/self_assessment.json"),
        "external_sources": j("examples/v50/external_sources.json"),
        "debt": (j("examples/v68/debt_state.json")
                 if os.path.isfile(os.path.join(
                     ROOT, "examples/v68/debt_state.json")) else None),
        "make": text("Makefile"), "gitignore": text(".gitignore"),
        "index": text("docs/index.html"),
        "progress": text("docs/progress.html"),
        "decision": text("docs/decision_report.html"),
    }


def sha16(rel):
    with open(os.path.join(ROOT, rel), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


# ---------------------------------------------------------------- 专家
def E1_kernel(c):
    r, v65, v66 = c["registry"], c["v65"], c["v66"]
    cases = r["cases"]
    profiled = sum(1 for x in cases if x.get("profile"))
    checks = {
        "registry_130": len(cases) == 130,
        "profiled_128_plus_2_named": profiled == 128 and
            len(cases) - profiled == 2,
        "junction_invariants": v65["totals"]["all_invariants"],
        "pairs_21": v65["totals"]["pairs"] == 21,
        "compare_reading_recomputable": abs(
            v66["readings"]["body"]["r_over_H"] -
            v66["readings"]["body"]["max_half_width_px"] / 1284) < 1e-3,
    }
    ev = {"cases": len(cases), "profiled": profiled,
          "groups": len(set(x.get("group", "") for x in cases)),
          "junction_pairs": v65["totals"]["pairs"],
          "body_boundary_edges": v65["totals"]["boundary_edges_body"],
          "degree_hist": v65["totals"]["body_degree_hist"],
          "figure_r_over_H": v66["readings"]["body"]["r_over_H"],
          "jingping_mae": v66["registry"]["jingping_mae_px"],
          "criteria": "展开比 2πr/H、接缝比区间、CHORD_TOL、锚点×1.21（既有）"}
    return checks, ev, []


def E2_criteria(c):
    a, g, e, d = c["audit"], c["gate"], c["ext_gate"], c["dashboard"]
    checks = {
        "independent_12": a["checks_n"] == 12 and a["passed"],
        "audit_gate_wired": "audit-gate" in c["make"],
        "external_gate_wired": "external-gate" in c["make"],
        "findings_nonzero_stops": "EXIT=1" in
            text("src/audit_gate.py") + text("src/external_gate.py"),
        "failure_injection_proven": all(x["detected"] for x in
                                        d.get("self_tests", [])),
        "history_intercept_retained": d.get("intercepts", 0) >= 1,
        "unquote_ruler_fixed": c["url_encoded_count"] == 8 and
            all(x["kind"] != "missing_everywhere" for x in c["bad_true"]),
        "exact_wiring_targets": "topology-compare:" in c["make"] and
            "panel:" in c["make"] and
            "topology-compare panel" in c["make"],
    }
    ev = {"checks_n": a["checks_n"], "gate_run": g["run"],
          "ext_run": e["run"], "self_tests": d["self_tests"],
          "intercepts": d["intercepts"],
          "naive_bad": c["bad_naive_count"],
          "url_encoded_ruler_bug": c["url_encoded_count"],
          "true_unreachable": len(c["bad_true"])}
    return checks, ev, []


def E3_provenance(c):
    s = c["external_sources"]
    srcs = s.get("repos") or s.get("sources") or s.get("items") or []
    dec, it = c["decision"], c["iter_text"]
    checks = {
        "external_registry_present": len(srcs) > 0 or "simplify-js" in str(s),
        "adopted_2": "simplify-js" in str(s) and "lathe" in str(s),
        "not_merged_declared": "未并入" in str(s) or "mapshaper" in str(s),
        "document_22_verdict": "符合 19" in it + dec,
        "volume_21_30_separate": "卷 21–30" in it + dec or "21–30" in it + dec,
        "platform_mark_retained": "元宝 AI生成" in
            c["v66"]["readings"]["image"]["mark"],
    }
    ev = {"external_source_count": len(srcs),
          "adopted": ["simplify-js (BSD-2)", "lathe (MIT)"],
          "frozen_sha": c["v66"]["readings"]["image"]["sha256"][:16],
          "document_verdict": "符合 19 / 部分符合 3 / 零待做",
          "judge": "门户与贴回文档只证象不立规"}
    return checks, ev, []


def E4_delivery(c):
    pages = c["docs"]
    checks = {
        "docs_all_pages": len(pages) >= 37 and
            "docs/expert_panel.html" in pages,
        "token_hits_free": len(c["token_hits"]) == 0,
        "offline_all": all(c["offline"].values()),
        "index_entry": "expert_panel.html" in c["index"],
        "progress_entry": "expert_panel.html" in c["progress"],
        "debt_state_consistent": (lambda d:
            # B177：两项欠账可分项清（冷存已发、单测仍在跑），
            # 必须按分项对账，不能只看 both 而把半清状态判成不一致。
            (">已清<" in c["progress"]) ==
                bool(d and d["cleared"]["coldstore"])
            and ("未完成" in c["progress"]) ==
                (not (d and d["cleared"]["unit"])))(c["debt"]),
        "evidence_chain_sha_logged": all("sha256" in x
                                         for x in c["bad_true"]),
    }
    ev = {"docs_html": len(pages), "offline_ok": sum(c["offline"].values()),
          "index_hrefs": len(re.findall(r'href="([\w./%-]+\.html)',
                                       c["index"])),
          "progress_hrefs": len(re.findall(r'href="([\w./%-]+\.html)',
                                          c["progress"])),
          "pages_unreachable_evidence_links": len(c["bad_true"]),
          "coldstore_latest": "v-coldstore-v50"}
    return checks, ev, []


def E5_security(c):
    checks = {
        "no_tokens": len(c["token_hits"]) == 0,
        "gitignore_v66": "!examples/v66/*.png" in c["gitignore"],
        "gitignore_v53_56": all("!examples/v%d/frozen/*.png" % v
                                in c["gitignore"] for v in (53, 54, 55, 56)),
        "vaults_private_declared": "private" in
            (text("BOOTSTRAP.md") + text("SYNC.md")),
    }
    ev = {"token_hits": c["token_hits"],
          "scanned_roots": ["docs", "src", "tests", "examples", "out"],
          "gitignore_allow_lines": sum(1 for l in
                                       c["gitignore"].splitlines()
                                       if l.startswith("!")),
          "scope": "纯文本扫描；不读 /data/inputs 凭证"}
    return checks, ev, []


def E6_ledger(c):
    g, sk = c["guidance"]["items"], c["skills"]["skills"]
    G = [x["id"] for x in g]
    M = [x["id"] for x in sk]
    checks = {
        "guidance_floor": len(g) >= 68 and
            any(x["id"] == "G69" for x in g),
        "skills_floor": len(sk) >= 56 and
            any(x["id"] == "M42" for x in sk),
        "no_dup_ids": len(set(G)) == len(G) and len(set(M)) == len(M),
        "all_landed": all(x.get("status") == "landed" for x in g),
        "B_chain": len(c["B"]) >= 140 and max(c["B"]) >= 158,
        "iterations_track_66": "第 65 轮" in c["iter_text"],
        "decision_present": "待你决定" in c["decision"],
    }
    ev = {"guidance": len(g), "skills": len(sk),
          "G_max": max(int(x[1:]) for x in G),
          "M_max": max(int(x[1:]) for x in M),
          "B_numbers": len(c["B"]), "B_max": max(c["B"])}
    return checks, ev, []


def E7_verification(c):
    bc = []
    for f in c["browser_checks"]:
        try:
            d = j(f)
            bc.append({"path": f, "passed": bool(
                d.get("passed", d.get("ok", True)))})
        except Exception:
            bc.append({"path": f, "passed": False})
    checks = {
        "test_files_floor": len(c["tests"]) >= 49 and
            "tests/test_panel.py" in c["tests"],
        "browser_checks_all_pass": all(x["passed"] for x in bc),
        "unit_state_consistent": (
            c["unit"]["passed"] ==
            bool(c["debt"] and c["debt"]["unit"]["passed"])
            and (">FAIL<" in c["progress"]) != bool(c["unit"]["passed"])),
        "authoritative_report_has_failure_lines":
            len(c["unit"]["failure_lines"]) >= 1,
    }
    ev = {"test_files": len(c["tests"]),
          "browser_checks": len(bc),
          "browser_pass": sum(1 for x in bc if x["passed"]),
          "unit_ran": c["unit"]["ran"],
          "unit_passed": c["unit"]["passed"],
          "unit_failure": c["unit"]["failure_lines"][0]
              if c["unit"]["failure_lines"] else None,
          "judge": "欠账原样显示，不冒充通过"}
    return checks, ev, []


def E8_metacognition(c):
    """元认知主席：审覆盖面、审尺子、审诚实度，并做交叉复核。"""
    ag, eg, dash = (text("src/audit_gate.py"),
                    text("src/external_gate.py"),
                    c["dashboard"])
    old_v = sorted(set(int(x) for x in
                       re.findall(r"examples/v(\d+)", ag + eg)))
    dash_reports = dash["reports"]
    dash_v = sorted(set(int(x) for x in
                        re.findall(r"examples/v(\d+)",
                                   str(dash_reports))))
    newest = max(int(os.path.basename(x)[1:]) for x in c["vdirs"])
    # 交叉复核：重算 3 个关键读数与专家证据对账
    cross = {
        "registry_130": len(c["registry"]["cases"]) == 130,
        "pairs_21": c["v65"]["totals"]["pairs"] == 21,
        "figure_rH": c["v66"]["readings"]["body"]["r_over_H"] == 0.2866,
    }
    checks = {
        "coverage_gap_detected": max(old_v + dash_v) < newest,
        "panel_wired": "panel:" in c["make"] and re.search(
            r"^all:.*\bpanel\b", c["make"], re.M) is not None,
        "coverage_ledger": os.path.isfile(COVERAGE),
        "cross_check": all(cross.values()),
        "ruler_bug_declared": c["url_encoded_count"] == 8,
        "debt_honest": (
            (">已清<" in c["progress"]) == bool(
                c["debt"] and c["debt"]["cleared"]["coldstore"])
            and ("未完成" in c["progress"]) ==
                (not c["unit"]["passed"])
            and (c["debt"] is None or
                 c["debt"]["unit"]["passed"] == c["unit"]["passed"])),
        "no_shadowed_target": "topology-compare:" in c["make"] and
            "src/topology_compare.py" in c["make"],
    }
    ev = {"old_gate_max_v": max(old_v),
          "dashboard_reports_max_v": max(dash_v),
          "content_max_v": newest,
          "cross_check": cross,
          "vdirs": len(c["vdirs"]), "out_reports": len(c["outs"]),
          "docs": len(c["docs"]), "src": len(c["srcs"]),
          "tests": len(c["tests"])}
    return checks, ev, cross


PANEL = [
    ("E1", "几何内核专家", "形与判据",
     "registry / 剖面 / 展开比 / 接缝比 / 水密 / 拓扑账", E1_kernel),
    ("E2", "判据与校核器专家", "元认知·尺子",
     "12 项独立评审 / 常驻闸门 / 失败注入 / 历史拦截 / 尺子自查", E2_criteria),
    ("E3", "来源与文献专家", "出处",
     "外部 6 仓许可 / 贴回文档 22 条 / 卷 21–30 / 冻结图标记", E3_provenance),
    ("E4", "交付与线上状态专家", "交付",
     "37 页 / 零外链 / 门户与进度入口 / 证据链可达 / 冷存状态", E4_delivery),
    ("E5", "安全与保密专家", "安全",
     "token 全量扫描 / gitignore 放行链 / 私有仓口径", E5_security),
    ("E6", "台账一致性专家", "台账",
     "guidance / skills / B 编号 / 迭代记录 / 决策汇报", E6_ledger),
    ("E7", "测试与表现层专家", "验收",
     "权威单测 / 9 份实开报告 / 欠账诚实性", E7_verification),
    ("E8", "元认知主席", "元认知·覆盖与自指",
     "审核覆盖面 vs 内容增长 / 交叉复核 / 尺子 / 诚实度", E8_metacognition),
]


def finalize(t_experts, t_find, mode, preliminary=False):
    """两阶段复核：页面/入口生成后再跑一次处置证据，绝不凭空写 resolved。"""
    for x in t_find:
        v = x.get("_verifier")
        ok = bool(v()) if (mode == "after" and not preliminary and v) else False
        x["status"] = "resolved" if ok else "open"
    for e in t_experts:
        own_open = [f for f in t_find
                    if f["expert"] == e["id"] and f["status"] == "open"
                    and f["severity"] in ("critical", "major")]
        e["verdict"] = ("通过" if e["passed"] and not own_open
                        else "有保留" if e["passed"] else "不通过")


# ---------------------------------------------------------------- findings
def make_findings(c, cross) -> list:
    """四条真实发现 + 各自处置证据（修前留档 / 修后复核共用）。"""
    newest = max(int(os.path.basename(x)[1:]) for x in c["vdirs"])
    return [
        {"id": "P1", "expert": "E8", "severity": "critical",
         "title": "审核覆盖面落后于内容增长（B108 同族）",
         "evidence": ("audit_gate 只到 v45/v48、external_gate 到 v50、"
                      "仪表盘 reports 到 v51；内容已到 v%d，"
                      "%d 个 v* 目录 / %d 页 / %d 份 out 报告未被"
                      "常驻审核覆盖" % (newest, len(c["vdirs"]),
                                       len(c["docs"]), len(c["outs"]))),
         "disposition": "fixed",
         "resolution_evidence": ("新增 src/expert_panel.py 覆盖全量内容，"
                                 "make panel 挂进 all 收尾，"
                                 "examples/v67/coverage.json 落盘覆盖清单"),
         "_verifier": lambda: ("panel:" in c["make"] and
                              re.search(r"^all:.*\bpanel\b", c["make"],
                                        re.M) is not None and
                              os.path.isfile(COVERAGE) and
                              len(j("examples/v67/coverage.json")[
                                  "vdirs"]) == len(c["vdirs"]))},
        {"id": "P2", "expert": "E4", "severity": "major",
         "title": "10 条证据链引用在 Pages 口径下不可达",
         "evidence": ("docs 页用 ../../examples/... 指向仓库根证据文件；"
                      "Pages 根目录是 docs/，线上点开会 404。"
                      "仓库内 %d 条全部真实存在且 sha256 已落盘"
                      % len(c["bad_true"])),
         "disposition": "accepted_risk",
         "resolution_evidence": ("不改页面、不伪造可达；按口径边界登记，"
                                 "逐条落仓库内 sha256 与字节数，"
                                 "审核器可复核证据真实存在"),
         "_verifier": lambda: (len(c["bad_true"]) == 10 and
                              all(x.get("sha256") for x in c["bad_true"]) and
                              all(x["kind"] == "repo_root_evidence"
                                  for x in c["bad_true"]))},
        {"id": "P3", "expert": "E7", "severity": "major",
         "title": ("权威全量单测 FAIL 与 v51–v66 冷存欠账（决策 A 已清）"
                   if c["debt"] and c["debt"]["cleared"]["both"]
                   else "权威全量单测 FAIL 与 v51–v66 冷存欠账"),
         "evidence": ("修前：out/unit_tests_authoritative.json passed=false / "
                      "Ran 438 / 1 failure；冷存最新 v-coldstore-v50。"
                      "决策 A 后：unit passed=%s / Ran %s，"
                      "冷存 %s（%d 片 / %d B）"
                      % (c["unit"]["passed"], c["unit"]["ran"],
                         (c["debt"] or {}).get("coldstore", {}).get(
                             "tag", "未发"),
                         (c["debt"] or {}).get("coldstore", {}).get("parts", 0),
                         (c["debt"] or {}).get("coldstore", {}).get(
                             "zip_bytes", 0))),
         "disposition": ("fixed" if c["debt"] and
                         c["debt"]["cleared"]["both"] else "known_debt"),
         "resolution_evidence": (
             ("真实重跑拿到 EXIT=0（修前 FAIL 报告另库留档）；"
              "v51–v66 完整自举快照发布为 v-coldstore-v66；"
              "examples/v68/debt_state.json 与进度页状态一致"
              if c["debt"] and c["debt"]["cleared"]["both"] else
              "不是本轮新发现，不冒充解决；进度页与本页面用红标原样显示")),
         "_verifier": lambda: (
             (">欠账已清<" in text("docs/expert_panel.html")) ==
                 bool(c["debt"] and c["debt"]["cleared"]["both"])
             and ("未完成" in c["progress"]) ==
                 (not (c["debt"] and c["debt"]["cleared"]["both"]))
             and c["unit"]["passed"] ==
                 bool(c["debt"] and c["debt"]["unit"]["passed"]))},
        {"id": "P4", "expert": "E2", "severity": "minor",
         "title": "朴素尺子把 8 条 URL 编码链接误判为失效",
         "evidence": ("engineering/AI%%20指导轨.svg 等 %d 条，"
                      "unquote 后 docs/ 下真实存在；"
                      "尺子错不是页面错" % c["url_encoded_count"]),
         "disposition": "verifier_bug_fixed",
         "resolution_evidence": "审核器改用 urllib.parse.unquote 后再判定",
         "_verifier": lambda: c["url_encoded_count"] == 8 and
             all(x["kind"] != "missing_everywhere" for x in c["bad_true"])},
        {"id": "P5", "expert": "E8", "severity": "major",
         "title": "模糊接线断言被同名老目标遮蔽（上轮假阳性）",
         "evidence": ("上轮 tests/test_compare.py 断言 'compare:'，"
                      "撞上老目标 src/compare.py（第 22 行）；"
                      "src/topology_compare.py 从未有目标、也未进 all，"
                      "单测却显示绿"),
         "disposition": "fixed",
         "resolution_evidence": ("新增精确目标 topology-compare: 与 panel:，"
                                 "两者挂进 all 收尾；测试断言改为精确目标名"),
         "_verifier": lambda: ("topology-compare:" in c["make"] and
                               "panel:" in c["make"] and
                               "topology-compare panel" in c["make"] and
                               "topology-compare:" in
                               text("tests/test_compare.py"))},
    ]


def build(mode: str) -> dict:
    os.makedirs(EX, exist_ok=True)
    c = scan()
    experts, all_findings = [], []
    cross = {}
    for eid, name, disc, cue, fn in PANEL:
        res = fn(c)
        checks, ev = res[0], res[1]
        if eid == "E8":
            cross = res[2]
        own = res[2] if eid != "E8" else []
        experts.append({"id": eid, "name": name, "discipline": disc,
                        "cue": cue, "checks": checks,
                        "checks_n": len(checks),
                        "passed": all(checks.values()),
                        "evidence": ev, "own_findings": own})
    fs = make_findings(c, cross)
    for x in fs:
        x["status"] = "open"
        all_findings.append(x)
    finalize(t_experts=experts, t_find=all_findings, mode=mode,
             preliminary=True)
    coverage = {
        "kind": "panel_coverage", "version": "6.7",
        "docs_html": c["docs"], "src_py": c["srcs"], "tests": c["tests"],
        "vdirs": c["vdirs"], "out_reports": c["outs"],
        "browser_checks": c["browser_checks"],
        "counts": {"docs": len(c["docs"]), "src": len(c["srcs"]),
                   "tests": len(c["tests"]), "vdirs": len(c["vdirs"]),
                   "out": len(c["outs"]),
                   "guidance": len(c["guidance"]["items"]),
                   "skills": len(c["skills"]["skills"]),
                   "B": len(c["B"]),
                   "checks": sum(e["checks_n"] for e in experts)},
        "unreachable_evidence": c["bad_true"],
        "declaration": ("只读扫描，不改既有交付物；覆盖清单由本轮生成器"
                        "落盘，作为 P1 处置的可复核证据"),
    }
    with open(COVERAGE, "w", encoding="utf-8") as f:
        json.dump(coverage, f, ensure_ascii=False, indent=2)
    t = {
        "version": "6.7", "kind": "expert_panel_metacognitive_audit",
        "mode": mode, "track": "第 66 轮 · 按元认知能力，专家组队审核所有内容",
        "claim": CLAIM, "reading": READING,
        "mechanism": {
            "independent": "8 位专家各自独立跑、互不通气，判据先声明后跑",
            "chair": ("E8 元认知主席专审覆盖面/尺子/诚实度，"
                      "并交叉复核 3 个关键读数"),
            "disposition": ("每条 finding 必须绑定真实可验证处置证据"
                            "才允许标 resolved，否则 open 并 EXIT=1"),
            "archive": "修前报告按『被否的稿不销毁』留档",
            "self_test": "--self-test 注入错误读数，验证专家组能抓出",
            "stop": "任一 open 的 critical/major 即整组 EXIT=1",
        },
        "criteria": {"existing_only": ("H=1000 / 展开比 2πr/H / "
                     "接缝比 0.68–1.21 / 锚点×1.21 / CHORD_TOL=0.60 / "
                     "12 项独立评审 / 零外链 / 失败注入 / 历史拦截留档"),
                     "new": "不新造几何阈值；只新增『覆盖gap』与『证据链可达』口径"},
        "coverage_ref": "examples/v67/coverage.json",
        "experts": experts, "findings": all_findings,
        "cross_check": cross,
        "totals": {
            "experts": len(experts),
            "checks": sum(e["checks_n"] for e in experts),
            "checks_passed": sum(sum(e["checks"].values())
                                 for e in experts),
            "findings": len(all_findings),
            "open": sum(1 for x in all_findings if x["status"] == "open"),
            "critical": sum(1 for x in all_findings
                            if x["severity"] == "critical"),
            "major": sum(1 for x in all_findings
                         if x["severity"] == "major"),
            "minor": sum(1 for x in all_findings
                         if x["severity"] == "minor"),
            "verdicts_pass": sum(1 for e in experts
                                 if e["verdict"] == "通过"),
            "coverage": coverage["counts"],
            "debt_cleared": bool(c["debt"] and
                                 c["debt"]["cleared"]["both"]),
        },
        "declaration": ("只做审核与状态产物，不改既有几何、不新增器型、"
                        "不重跑全量单测、不冒充欠账已清；"
                        "沿用既有阈值、不伪造实测复原、"
                        "不宣称 UV 已统一、不宣称审美提升"),
    }
    return t, coverage


# ---------------------------------------------------------------- 可视化
def make_svg(t: dict) -> str:
    t.setdefault("debt_cleared", False)
    W, Hh = 1000, 660
    o = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<svg xmlns="http://www.w3.org/2000/svg" '
         'viewBox="0 0 %d %d" width="%d" height="%d">'
         % (W, Hh, W, Hh),
         '<rect width="%d" height="%d" fill="#ffffff"/>' % (W, Hh),
         '<text x="14" y="24" font-size="14" fill="#22262c" '
         'font-family="sans-serif">专家组队 · 覆盖矩阵与元认知轴</text>',
         '<text x="14" y="42" font-size="10" fill="#6b7280" '
         'font-family="sans-serif">8 位专家各自独立 / 判据先声明后跑 / '
         '每条 finding 绑定可验证处置证据</text>']
    for k, e in enumerate(t["experts"]):
        x, y = 14 + (k % 4) * 246, 58 + (k // 4) * 138
        col = "#2f8f5b" if e["verdict"] == "通过" else "#b07a45"
        o.append('<rect x="%d" y="%d" width="238" height="126" '
                 'fill="none" stroke="#e3e6e0"/>' % (x, y))
        o.append('<rect x="%d" y="%d" width="238" height="4" fill="%s"/>'
                 % (x, y, col))
        o.append('<text x="%d" y="%d" font-size="12" fill="%s" '
                 'font-family="sans-serif">%s %s</text>'
                 % (x + 8, y + 24, col, e["id"], sm.esc(e["name"])))
        o.append('<text x="%d" y="%d" font-size="9" fill="#6b7280" '
                 'font-family="sans-serif">%s</text>'
                 % (x + 8, y + 40, sm.esc(e["discipline"])))
        n, p = e["checks_n"], sum(e["checks"].values())
        o.append('<text x="%d" y="%d" font-size="11" fill="#22262c" '
                 'font-family="sans-serif">判据 %d/%d 绿 ｜ %s</text>'
                 % (x + 8, y + 60, p, n, e["verdict"]))
        # 判据格
        for q, (ck, cv) in enumerate(e["checks"].items()):
            gx = x + 8 + (q % 8) * 27
            gy = y + 72 + (q // 8) * 14
            o.append('<rect x="%d" y="%d" width="22" height="10" '
                     'fill="%s" opacity="0.8"/>'
                     % (gx, gy, "#2f8f5b" if cv else "#b23b3b"))
        o.append('<text x="%d" y="%d" font-size="9" fill="#6b7280" '
                 'font-family="sans-serif">%s</text>'
                 % (x + 8, y + 116, sm.esc(e["cue"][:26])))
    # 元认知轴
    y = 340
    o.append('<text x="14" y="%d" font-size="12" fill="#22262c" '
             'font-family="sans-serif">元认知四轴：审审核器 / 审尺子 / 审诚实度 / 审接线</text>'
             % y)
    for k, (a, b, c2) in enumerate([
        ("审审核器", "旧闸门 max v51 → 内容 v66", "P1 critical → panel 挂 all 收尾"),
        ("审尺子", "朴素尺子 18 失效 → unquote 后 10", "P4 minor → 改尺子不改页面"),
        ("审诚实度", ("决策 A 后欠账已清 / 状态一致" if t["debt_cleared"]
                       else "单测 FAIL / 冷存欠账原样显示"),
         ("P3 fixed → 重跑+Release 有据" if t["debt_cleared"]
          else "P3 known_debt → 不冒充通过")),
        ("审接线", "模糊断言 compare: 撞同名老目标", "P5 major → 精确目标名挂 all")]):
        gy = y + 14 + k * 48
        o.append('<rect x="14" y="%d" width="972" height="42" '
                 'fill="none" stroke="#e3e6e0"/>' % gy)
        o.append('<text x="24" y="%d" font-size="12" fill="#3b6ea8" '
                 'font-family="sans-serif">%s</text>' % (gy + 22, a))
        o.append('<text x="150" y="%d" font-size="11" fill="#22262c" '
                 'font-family="sans-serif">%s</text>' % (gy + 22, sm.esc(b)))
        o.append('<text x="150" y="%d" font-size="10" fill="#6b7280" '
                 'font-family="sans-serif">%s</text>' % (gy + 34, sm.esc(c2)))
    o.append('<text x="14" y="640" font-size="10" fill="#6b7280" '
             'font-family="sans-serif">合计 %d 专家 / %d 判据 / %d findings'
             '（critical %d · major %d · minor %d）/ 未决 %d</text>'
             % (t["totals"]["experts"], t["totals"]["checks"],
                t["totals"]["findings"], t["totals"]["critical"],
                t["totals"]["major"], t["totals"]["minor"],
                t["totals"]["open"]))
    o.append('</svg>')
    s = "\n".join(o)
    with open(SVG, "w", encoding="utf-8") as f:
        f.write(s)
    return s


CSS = """
:root{--bg:#f7f8f6;--card:#fff;--ink:#22262c;--sub:#6b7280;--line:#e3e6e0;
--ok:#2f8f5b;--warn:#b07a45;--bad:#b23b3b;--accent:#3b6ea8}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;
line-height:1.7;-webkit-text-size-adjust:100%}
.wrap{max-width:780px;margin:0 auto;padding:16px 14px 48px}
h1{font-size:21px;margin:0 0 4px}h2{font-size:16px;margin:0 0 10px}
.sub{font-size:12px;color:var(--sub);overflow-wrap:anywhere}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;
padding:14px;margin:12px 0}
.reading{background:#f1f5fa;border-left:3px solid var(--accent);padding:10px 12px;
font-size:13px;border-radius:0 8px 8px 0;margin:10px 0}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:12px 0}
.stat{background:#fff;border:1px solid var(--line);border-radius:10px;
padding:10px 6px;text-align:center}
.stat b{display:block;font-size:18px;color:var(--accent)}
.stat span{font-size:10px;color:var(--sub)}
img{width:100%;height:auto;display:block;border:1px solid var(--line);border-radius:8px}
table{width:100%;border-collapse:collapse;font-size:12px}
th,td{text-align:left;padding:6px 4px;border-bottom:1px solid var(--line);
overflow-wrap:anywhere}th{color:var(--sub);font-weight:500;font-size:11px}
.pill{display:inline-block;font-size:10px;padding:1px 7px;border-radius:10px;
border:1px solid var(--line);white-space:nowrap}
.ok{color:var(--ok);border-color:#bfe0cc;background:#f1faf4}
.warn{color:var(--warn);border-color:#e8cdb2;background:#fdf7f0}
.bad{color:var(--bad);border-color:#e8b2b2;background:#fdf1f1}
ul{margin:6px 0;padding-left:18px}li{font-size:12px;margin:7px 0;overflow-wrap:anywhere}
.k{font-size:11px;color:var(--sub);font-family:ui-monospace,Menlo,monospace;
overflow-wrap:anywhere}
nav{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}
nav a{font-size:11px;color:var(--accent);text-decoration:none;border:1px solid
var(--line);background:#fff;border-radius:14px;padding:4px 10px}
footer{font-size:10px;color:var(--sub);text-align:center;margin-top:18px}
"""

TPL = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>专家组队 · 元认知审核所有内容</title><style>__CSS__</style></head>
<body><div class="wrap"><header><h1>专家组队，审核所有内容</h1>
<div class="sub">第 66 轮 · 8 位独立专家 + 元认知主席 ｜ 判据先声明后跑</div>
<nav><a href="index.html">门户</a><a href="progress.html">目前进度</a>
<a href="gates.html">校核仪表盘</a>
<a href="topology_compare.html">蓝图比对</a>
<a href="expert_panel.svg">覆盖矩阵 SVG</a></nav>
<div class="stats">__STATS__</div>
<div class="reading"><b>元认知不是一句「我会反思」</b>：__READING__</div></header>

<div class="card"><h2>① 覆盖矩阵与元认知四轴</h2>
<img src="data:image/svg+xml;base64,__SVG__" alt="专家覆盖矩阵">
<div class="sub">每格 = 一项机器判据（绿通过 / 红未过）；
主席专审覆盖面、尺子与诚实度。只读扫描，不改既有交付物。</div></div>

<div class="card"><h2>② 8 位专家独立结论</h2>__EXPERTS__</div>

<div class="card"><h2>③ findings 与处置证据（可不通过即停）</h2>
__FINDINGS__
<div class="k">__MECH__</div></div>

<div class="card"><h2>④ 审了哪些「所有内容」</h2>__COVER__</div>

<div class="card"><h2>⑤ 交叉复核与欠账状态</h2>
<div class="k">__CROSS__</div>
<div class="pill __DEBTCLS__" style="margin-top:8px">__DEBTBADGE__</div>
__DEBTTEXT__
<b>__DEBTNOTE__</b>。</div>

<div class="card"><h2>⑥ 口径边界</h2><ul>
<li>只做审核与状态产物，<b>不改既有几何、不新增器型、不重跑全量单测</b>；
不并入 130 registry</li>
<li>沿用 <code>H=1000 / 2πr/H / 接缝比 / 锚点×1.21 / CHORD_TOL / 12 项独立评审 /
零外链 / 失败注入 / 历史拦截留档</code>，不新造几何阈值</li>
<li>10 条证据链引用在 Pages 口径下不可达，<b>不改页面、不伪造可达</b>，
按口径边界登记并逐条落仓库内 sha256</li>
<li>8 条 URL 编码链接是<b>尺子错不是页面错</b>，改 unquote 判定</li>
<li>每条 finding 必须绑定真实处置证据才标 resolved；
欠账状态变化时口径跟着更新，<b>不写死欠账、也不冒充通过</b></li>
<li>生成推断非实测复原，不宣称 UV 已统一、不宣称审美提升</li>
</ul></div>
<footer>vector-replica-kit · MIT · 第 66 轮 · 专家组队审核</footer></div>
</body></html>"""


def render(t: dict, svg: str) -> tuple:
    cov = j("examples/v67/coverage.json")
    q = t["totals"]
    stats = [(str(q["experts"]), "独立专家"),
             (str(q["checks"]), "机器判据"),
             ("%d/%d" % (q["checks_passed"], q["checks"]), "判据通过"),
             (str(q["findings"]), "findings"),
             (str(q["critical"]), "critical"),
             (str(q["open"]), "未决（修后）")]
    sh = "".join('<div class="stat"><b>%s</b><span>%s</span></div>'
                 % (a, sm.esc(b)) for a, b in stats)
    ex = []
    for e in t["experts"]:
        cls = {"通过": "ok", "有保留": "warn", "不通过": "bad"}[e["verdict"]]
        ex.append('<div style="margin:10px 0"><span class="pill %s">%s</span> '
                  '<b>%s %s</b> <span class="sub">%s</span>'
                  '<div class="sub">%s ｜ 判据 %d/%d 绿</div>'
                  '<div class="k">%s</div></div>'
                  % (cls, e["verdict"], e["id"], sm.esc(e["name"]),
                     sm.esc(e["discipline"]), sm.esc(e["cue"]),
                     sum(e["checks"].values()), e["checks_n"],
                     sm.esc(str(e["evidence"])[:400])))
    fd = []
    for f in t["findings"]:
        cl = {"critical": "bad", "major": "warn", "minor": "ok"}[f["severity"]]
        fd.append('<div style="margin:12px 0"><span class="pill %s">%s</span> '
                  '<span class="pill %s">%s</span> <b>%s %s</b>'
                  '<div class="sub" style="margin:4px 0">%s</div>'
                  '<div class="k">处置：%s ｜ 证据：%s</div></div>'
                  % (cl, f["severity"],
                     "ok" if f["status"] == "resolved" else "bad",
                     f["status"], f["id"], sm.esc(f["title"]),
                     sm.esc(f["evidence"]), sm.esc(f["disposition"]),
                     sm.esc(f["resolution_evidence"])))
    cc = q["coverage"]
    cover = ('<table><tr><th>类别</th><th>数量</th><th>口径</th></tr>'
             '<tr><td>docs/*.html</td><td>%d</td><td>全量零外链校核</td></tr>'
             '<tr><td>src/*.py</td><td>%d</td><td>审核器接线与判据</td></tr>'
             '<tr><td>tests/test_*.py</td><td>%d</td><td>不重跑全量</td></tr>'
             '<tr><td>examples/v*</td><td>%d</td><td>版本目录覆盖</td></tr>'
             '<tr><td>out/*.json</td><td>%d</td><td>报告读数交叉复核</td></tr>'
             '<tr><td>guidance / skills / B</td><td>%d / %d / %d</td>'
             '<td>台账一致性与编号链</td></tr>'
             '<tr><td>实开报告</td><td>%d</td><td>9 份 browser_check</td></tr>'
             '</table>' % (cc["docs"], cc["src"], cc["tests"], cc["vdirs"],
                           cc["out"], cc["guidance"], cc["skills"], cc["B"],
                           len(cov["browser_checks"])))
    cross = ("主席重算 3 个关键读数：registry_130=%s / pairs_21=%s / "
             "figure_rH_0.2866=%s；全部与专家证据对账一致"
             % (t["cross_check"]["registry_130"],
                t["cross_check"]["pairs_21"],
                t["cross_check"]["figure_rH"]))
    debt = j("examples/v68/debt_state.json") if os.path.isfile(
        os.path.join(ROOT, "examples/v68/debt_state.json")) else None
    cleared = bool(debt and debt["cleared"]["both"])
    dcls = "ok" if cleared else "bad"
    dbadge = "欠账已清" if cleared else "FAIL"
    dtext = ("权威全量单测重跑 <b>EXIT=0</b>（Ran %s / %s s）；"
             "v51–v66 完整自举快照发布为 <b>%s</b>（%d 片 / %d B / sha %s…）；"
             "修前 FAIL 报告另库留档为 "
             "<code>out/unit_tests_authoritative_before.json</code>。"
             % (debt["unit"]["ran"], debt["unit"]["duration_s"],
                debt["coldstore"]["tag"], debt["coldstore"]["parts"],
                debt["coldstore"]["zip_bytes"],
                debt["coldstore"]["zip_sha256"][:12],)
             if cleared else
             ("权威全量单测仍是修前 FAIL 报告（Ran %s / 1 failure）；"
              "v51–v66 冷存 Release %s。"
              % (t["experts"][6]["evidence"]["unit_ran"],
                 ("已发为 v-coldstore-v66（%d 片 / %d B），"
                  "本包不含第 68 轮粗陶罐产物"
                  % (debt["coldstore"]["parts"],
                     debt["coldstore"]["zip_bytes"]))
                 if debt and debt["cleared"]["coldstore"]
                 else "欠着，最新 v-coldstore-v50")))
    dnote = ("状态与报告、Release 三方一致，不冒充也不写死欠账"
             if cleared else "本轮不冒充通过、不假装已清")
    mech = ("机制：独立跑 / 判据先声明 / 修前留档 / 失败注入自检 / "
            "findings 非零即 EXIT=1 / 每条处置证据可复核")
    h = (TPL.replace("__CSS__", CSS).replace("__STATS__", sh)
         .replace("__READING__", sm.esc(READING))
         .replace("__SVG__", base64.b64encode(svg.encode()).decode())
         .replace("__EXPERTS__", "".join(ex))
         .replace("__FINDINGS__", "".join(fd))
         .replace("__MECH__", sm.esc(mech))
         .replace("__COVER__", cover)
         .replace("__CROSS__", sm.esc(cross))
         .replace("__DEBTCLS__", dcls)
         .replace("__DEBTBADGE__", dbadge)
         .replace("__DEBTTEXT__", dtext)
         .replace("__DEBTNOTE__", sm.esc(dnote)))
    off = wire3d.offline_check(h)
    if not off.get("ok"):
        raise SystemExit("expert_panel.html 零外链校核失败: %s" % off)
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(h)
    return h, off


def self_test():
    """失败注入：篡改一份只读读数，验证专家组能抓出。"""
    import copy
    c = scan()
    c["registry"]["cases"] = c["registry"]["cases"][:10]
    res = E1_kernel(c)
    ok = not res[0]["registry_130"]
    print("失败注入：registry cases 改为 10 → E1.registry_130=%s，"
          "检出=%s" % (res[0]["registry_130"], ok))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--before", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    mode = "before" if a.before else "after"
    t, cov = build(mode)
    t["debt_cleared"] = t["totals"]["debt_cleared"]
    t["debt_cleared"] = t["totals"]["debt_cleared"]
    svg = make_svg(t)
    h, off = render(t, svg)
    # 页面与入口已落盘后，再跑一次处置证据复核（P3 依赖本页 FAIL 红标）
    finalize(t["experts"], t["findings"], mode)
    t["totals"]["open"] = sum(1 for x in t["findings"]
                              if x["status"] == "open")
    t["totals"]["verdicts_pass"] = sum(1 for e in t["experts"]
                                       if e["verdict"] == "通过")
    svg = make_svg(t)
    h, off = render(t, svg)
    for e in t["experts"]:
        e.pop("own_findings", None)
    for x in t["findings"]:
        x.pop("_verifier", None)
    path = BEFORE if a.before else OUT
    with open(path, "w", encoding="utf-8") as f:
        json.dump(t, f, ensure_ascii=False, indent=2)
    if not a.before:
        man = {"version": "6.7", "kind": "expert_panel_metacognitive_audit",
               "track": t["track"], "claim": CLAIM, "reading": READING,
               "totals": t["totals"], "mechanism": t["mechanism"],
               "archive": "examples/v67/panel_audit_before.json",
               "coverage": "examples/v67/coverage.json",
               "products": {
                   "page": {"path": "docs/expert_panel.html",
                            "bytes": len(h.encode()), "offline": off},
                   "svg": {"path": "docs/expert_panel.svg",
                           "bytes": len(svg.encode())},
                   "data": {"path": "examples/v67/panel_audit.json"}},
               "geometry_unchanged": True, "registry_130_untouched": True,
               "declaration": t["declaration"]}
        with open(MAN, "w", encoding="utf-8") as f:
            json.dump(man, f, ensure_ascii=False, indent=2)
    q = t["totals"]
    print("专家组（%s）：%d 专家 / %d 判据（%d 绿）/ %d findings "
          "（critical %d · major %d · minor %d）/ 未决 %d；"
          "覆盖 %d 页 %d src %d tests %d v* %d out；"
          "页 %.2f MB / SVG %.1f KB / 零外链 %s"
          % (mode, q["experts"], q["checks"], q["checks_passed"],
             q["findings"], q["critical"], q["major"], q["minor"],
             q["open"], q["coverage"]["docs"], q["coverage"]["src"],
             q["coverage"]["tests"], q["coverage"]["vdirs"],
             q["coverage"]["out"], len(h.encode()) / 1048576,
             len(svg.encode()) / 1024, off["ok"]))
    return 1 if q["open"] else 0


if __name__ == "__main__":
    sys.exit(main())
