#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
external_gate.py — 决策卡 A：外部判据常态化接入工作流（第 49 轮）。

第 48 轮把两把外部尺子（simplify-js RDP / lathe watertight）接进了
`make external-audit`，但那只是**出报告**：报告写得再绿，也没有「不绿就停」的闸门。
与第 47 轮 audit_gate 修掉的 B108 同族 —— **跑过判据 ≠ 判据常态拦得住**。

本闸门：
- 每次 `make all` 收尾重判：抽样真跑 RDP（跨语言一致性 + 折线 hausdorff 与台账比对）
  与 watertight（重建网格与台账比对），不是只读 JSON 自证；
- 与三份外部锚对账：权威单测报告 / O17 自评台账 / 常驻审核闸门；
- findings 非零或抽样不一致 → EXIT=1，make all 直接停，不假绿；
- 只抽样、不重跑全量单测、不重跑 128 件全网格（B102 纪律）；
- `out/external_gate_history.json` 单调追加；`--self-test` 失败注入自检。

判据数值全部沿用第 48 轮先声明后跑的口径（tolerance×2.0 / 四项全过），一个数不放宽。
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import external_simplify as es  # noqa: E402
import watertight_audit as wa  # noqa: E402
import external_bridge as eb  # noqa: E402

OUT = os.path.join(ROOT, "out/external_gate.json")
HIST = os.path.join(ROOT, "out/external_gate_history.json")
REG = os.path.join(ROOT, "examples/v47/forms/registry_v47.json")
SI = os.path.join(ROOT, "examples/v50/simplification_report.json")
WR = os.path.join(ROOT, "examples/v50/watertight_report.json")

SAMPLE_N = 12      # 剖面抽样（跨 3 档 tolerance）
MESH_N = 6         # 网格抽样
TOLS = tuple(eb.TOLS)
FACTOR = eb.HAUSDORFF_FACTOR


def _j(p, default=None):
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def sample_checks() -> list:
    """抽样真跑：与第 48 轮台账逐项对账，不一致即 finding。"""
    cases = {c["key"]: c for c in _j(REG, {"cases": []})["cases"]}
    si = _j(SI, {})
    wr = _j(WR, {})
    si_rows = {r["key"]: r for r in si.get("rows", [])}
    wr_rows = {r["key"]: r for r in wr.get("rows", [])}
    bad = []

    prof_keys = [k for k, c in cases.items() if c.get("profile")
                 and c.get("track") != "legacy"]
    step = max(1, len(prof_keys) // SAMPLE_N)
    picked = prof_keys[::step][:SAMPLE_N]
    for k in picked:
        pts = [tuple(p) for p in cases[k]["profile"]]
        row = si_rows.get(k)
        if not row:
            bad.append({"check": "simplification_ledger_missing",
                        "severity": "major", "evidence": k})
            continue
        for t in TOLS:
            out = es.simplify(pts, t)
            hd = es.hausdorff(pts, out)
            ref = row.get("t%.3f" % t)
            if not ref:
                bad.append({"check": "tol_column_missing",
                            "severity": "major", "evidence": "%s t=%.3f" % (k, t)})
                continue
            if len(out) != ref["n_out"] or abs(hd - ref["hausdorff"]) > 1e-5:
                bad.append({"check": "rdp_recompute_drift", "severity": "critical",
                            "evidence": "%s t=%.3f 重算 n=%d hd=%.7f / 台账 n=%d hd=%s"
                            % (k, t, len(out), hd, ref["n_out"], ref["hausdorff"])})
            if not (len(out) < len(pts) and hd <= t * FACTOR):
                bad.append({"check": "rdp_criterion_violation",
                            "severity": "critical",
                            "evidence": "%s t=%.3f n=%d hd=%.7f bound=%.5f"
                            % (k, t, len(out), hd, t * FACTOR)})

    mesh_keys = [r["key"] for r in wr.get("rows", [])]
    step = max(1, len(mesh_keys) // MESH_N)
    for k in mesh_keys[::step][:MESH_N]:
        pos, idx = wa.build_lathe_mesh(cases[k])
        got = wa.analyze_mesh(pos, idx)
        ref = wr_rows.get(k)
        if not ref:
            bad.append({"check": "watertight_ledger_missing",
                        "severity": "major", "evidence": k})
            continue
        for f in ("triangles", "unmatchedEdges", "duplicateEdges",
                  "degenerate", "volume"):
            if abs(float(got[f]) - float(ref[f])) > 1e-5:
                bad.append({"check": "watertight_recompute_drift",
                            "severity": "critical",
                            "evidence": "%s %s 重算=%s 台账=%s" % (k, f, got[f], ref[f])})
        if not got["watertight"]:
            bad.append({"check": "watertight_criterion_violation",
                        "severity": "critical", "evidence": k})
    return bad, {"simplified": len(picked), "meshes": len(mesh_keys[::step][:MESH_N])}


def cross_check() -> list:
    bad = []
    u = _j(os.path.join(ROOT, "out/unit_tests_authoritative.json"), {}) or {}
    sa = _j(os.path.join(ROOT, "examples/v48/self_assessment.json"), {}) or {}
    ag = _j(os.path.join(ROOT, "out/audit_gate.json"), {}) or {}
    si = _j(SI, {}) or {}
    wr = _j(WR, {}) or {}
    if u.get("passed") is not True:
        bad.append({"check": "unit_tests_authoritative", "severity": "critical",
                    "evidence": "权威单测报告未通过"})
    if sa.get("counts", {}).get("actionable", 1) != 0:
        bad.append({"check": "self_assessment_actionable", "severity": "major",
                    "evidence": "O17 台账仍有 actionable"})
    if ag.get("passed") is not True:
        bad.append({"check": "audit_gate", "severity": "critical",
                    "evidence": "常驻审核闸门未通过"})
    if not si.get("js_parity", {}).get("ok") or si.get("violations"):
        bad.append({"check": "simplification_report", "severity": "critical",
                    "evidence": "跨语言一致性或 0 违规口径不成立"})
    if wr.get("counts", {}).get("not_watertight", 1) != 0:
        bad.append({"check": "watertight_report", "severity": "critical",
                    "evidence": "台账存在非 watertight 项"})
    return bad


def evaluate(inject: bool = False) -> dict:
    drift, n = sample_checks()
    findings = drift + cross_check()
    if inject:
        findings.insert(0, {"check": "__self_test_inject__",
                            "severity": "critical",
                            "evidence": "失败注入自检：闸门必须返回非零"})
    return {"kind": "external_gate", "version": "5.1",
            "passed": not findings, "findings": findings,
            "sampled": n, "tolerances": list(TOLS),
            "criterion": "RDP 点数减少且 hausdorff <= tolerance*%.1f；"
                         "watertight 四项全过（数值沿用第 48 轮，不放宽）" % FACTOR,
            "note": "外部判据常态化：抽样真跑与台账对账 + 四方外部锚；"
                    "findings 非零即 EXIT=1；不重跑全量单测（B102）"}


def main() -> int:
    inject = "--self-test" in sys.argv
    r = evaluate(inject=inject)
    if inject:
        print("失败注入自检：passed=%s findings=%d"
              % (r["passed"], len(r["findings"])))
        return 0 if (not r["passed"] and any(
            f["check"] == "__self_test_inject__" for f in r["findings"])) else 1
    hist = _j(HIST, []) or []
    r["run"] = len(hist) + 1
    r["ts"] = time.strftime("%Y-%m-%d %H:%M:%S")
    r["fingerprint"] = hashlib.sha256(json.dumps(
        [r["findings"], r["sampled"], r["criterion"]], sort_keys=True,
        ensure_ascii=False).encode()).hexdigest()
    prev = {f.get("check") for f in (hist[-1].get("findings") or [])} if hist else set()
    cur = {f.get("check") for f in r["findings"]}
    r["new_findings"], r["resolved_findings"] = sorted(cur - prev), sorted(prev - cur)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    hist.append({k: r[k] for k in ("run", "ts", "passed", "findings",
                                   "fingerprint", "sampled", "new_findings",
                                   "resolved_findings")})
    with open(HIST, "w", encoding="utf-8") as f:
        json.dump(hist, f, ensure_ascii=False, indent=2)
    print("外部判据闸门 #%d：抽样 %s / findings %d → %s"
          % (r["run"], r["sampled"], len(r["findings"]),
             "PASS" if r["passed"] else "FAIL"))
    return 0 if r["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
