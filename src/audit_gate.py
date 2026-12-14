#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
audit_gate.py — 审核常态化接入工作流（第 47 轮「继续推进」/ 决策卡 A）。

v4.5 的 12 项独立评审此前只在 `make v45` 里跑一次，是一次性审核：
之后 40+ 个文件、器型从 77 涨到 130、指导从 47 涨到 50，
审核结论却没在每次收尾重新判定 —— 这正是 B100「判据饱和」的邻居：
**有过审核 ≠ 审核在常态运行**。

本工具把独立评审做成 `make all` 收尾的常驻闸门：
- 只调 v45_audit.audit()（纯文件读取，秒级），不重跑全量单测，
  不重跑 33 项闸门（B102 判据接入的性能反噬纪律）；
- 与权威单测报告、O17 自评台账联动对账，三者口径不一致即 finding；
- 输出 out/audit_gate.json + out/audit_gate_history.json（单调追加）；
- 有 finding 或判据不全绿 → EXIT=1，make all 直接停，不假绿。

失败注入自检：--self-test 会临时让 audit 返回一条 critical finding，
验证闸门确实返回非零；不改任何落盘状态。
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import v45_audit  # noqa: E402

OUT = os.path.join(ROOT, "out/audit_gate.json")
HIST = os.path.join(ROOT, "out/audit_gate_history.json")


def _j(rel, default=None):
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def fingerprint() -> str:
    """与 O17 同口径：只覆盖状态资产，不覆盖本闸门自己每轮写的文件。"""
    rels = ["guidance.json", "skills.json", "pending_decision.json",
            "SNAPSHOT.json", "examples/v45/audit_report.json",
            "examples/v48/self_assessment.json",
            "out/unit_tests_authoritative.json"]
    h = hashlib.sha256()
    for rel in rels:
        p = os.path.join(ROOT, rel)
        h.update(rel.encode())
        if os.path.exists(p):
            with open(p, "rb") as f:
                for c in iter(lambda: f.read(1 << 20), b""):
                    h.update(c)
    return h.hexdigest()


def cross_check(a: dict) -> list:
    """审核结论与外部锚的一致性；不一致即 finding（M-B 防自证）。"""
    bad = []
    u = _j("out/unit_tests_authoritative.json", {}) or {}
    sa = _j("examples/v48/self_assessment.json", {}) or {}
    g = _j("guidance.json", {}) or {}
    if u.get("passed") is not True:
        bad.append({"check": "unit_tests_authoritative", "severity": "critical",
                    "evidence": "权威单测报告未通过或缺失"})
    if sa.get("counts", {}).get("actionable", 1) != 0:
        bad.append({"check": "self_assessment_actionable", "severity": "major",
                    "evidence": "O17 台账仍有 actionable 项"})
    if a.get("evidence", {}).get("guidance_integrity", {}).get("count") != len(
            g.get("items", [])):
        bad.append({"check": "guidance_count_drift", "severity": "major",
                    "evidence": "审核快照的指导条数与当前语料不一致"})
    return bad


def evaluate(inject: bool = False) -> dict:
    a = v45_audit.audit()
    findings = list(a.get("findings") or [])
    if inject:
        findings.append({"check": "__self_test_inject__", "severity": "critical",
                         "evidence": "失败注入自检：闸门必须返回非零"})
    findings += cross_check(a)
    failed = [k for k, v in (a.get("checks") or {}).items() if not v]
    passed = (a.get("passed") is True and
              a.get("checks_n") == 12 and
              not findings and not failed)
    return {"kind": "audit_gate", "version": "4.7",
            "passed": passed, "checks_n": a.get("checks_n"),
            "failed": failed, "findings": findings,
            "fingerprint": fingerprint(),
            "links": {"unit_tests_passed": (_j(
                          "out/unit_tests_authoritative.json", {}) or {}).get("passed"),
                      "self_assessment_fp": (_j(
                          "examples/v48/self_assessment.json", {}) or {}).get("fingerprint"),
                      "audit_report": "examples/v45/audit_report.json"},
            "note": ("审核常态化：每次 make all 收尾重判 12 项独立评审；"
                     "只做纯文件对账，不重跑全量单测（B102）；"
                     "findings 非零即 EXIT=1，不假绿")}


def main() -> int:
    inject = "--self-test" in sys.argv
    r = evaluate(inject=inject)
    if inject:
        print("失败注入自检：passed=%s findings=%d exit=%s"
              % (r["passed"], len(r["findings"]), 0 if r["passed"] else 1))
        return 0 if (not r["passed"] and any(
            f["check"] == "__self_test_inject__" for f in r["findings"])) else 1

    hist = _j("out/audit_gate_history.json", []) or []
    prev = r["links"].get("audit_report")
    prev_fp = hist[-1].get("fingerprint") if hist else None
    prev_find = {f.get("check") for f in (hist[-1].get("findings") or [])} if hist else set()
    cur_find = {f.get("check") for f in r["findings"]}
    r["run"] = len(hist) + 1
    r["new_findings"] = sorted(cur_find - prev_find)
    r["resolved_findings"] = sorted(prev_find - cur_find)
    r["state_changed"] = prev_fp != r["fingerprint"]
    r["ts"] = time.strftime("%Y-%m-%d %H:%M:%S")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    hist.append({k: r[k] for k in ("run", "ts", "passed", "findings",
                                   "fingerprint", "checks_n", "new_findings",
                                   "resolved_findings")})
    with open(HIST, "w", encoding="utf-8") as f:
        json.dump(hist, f, ensure_ascii=False, indent=2)
    print("常驻审核闸门 #%d：checks %s / findings %d / state_changed %s → %s"
          % (r["run"], r["checks_n"], len(r["findings"]),
             r["state_changed"], "PASS" if r["passed"] else "FAIL"))
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0 if r["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
