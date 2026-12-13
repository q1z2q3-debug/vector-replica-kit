#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v45.py — 大佬审核与优化升级硬门槛（不达不放行）"""
from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import v45_audit               # noqa: E402
import self_direct             # noqa: E402
import decision_html           # noqa: E402


def _m(*cands):
    for c in cands:
        if os.path.exists(c):
            with open(c, encoding="utf-8") as f:
                return json.load(f)
    raise SystemExit("缺 manifest: " + str(cands))


MAN = _m(os.path.join(ROOT, "out/v45/v45.manifest.json"),
         os.path.join(ROOT, "examples/v45/v45.manifest.json"))
BEFORE = os.path.join(ROOT, "examples/v45/audit_report_before.json")
AFTER = os.path.join(ROOT, "examples/v45/audit_report.json")
PENDING = os.path.join(ROOT, "pending_decision.json")
GUID = os.path.join(ROOT, "guidance.json")
SNAP = os.path.join(ROOT, "SNAPSHOT.json")


def skills_ver() -> str:
    with open(os.path.join(ROOT, "skills.json"), encoding="utf-8") as f:
        return json.load(f)["version"]


def main() -> dict:
    A = json.load(open(AFTER, encoding="utf-8"))
    B = json.load(open(BEFORE, encoding="utf-8"))
    P = json.load(open(PENDING, encoding="utf-8"))
    G = json.load(open(GUID, encoding="utf-8"))
    S = json.load(open(SNAP, encoding="utf-8"))
    fresh = v45_audit.audit()
    checks = {}

    # ---- 1. 修前/修后审核报告真实存在 ----
    checks["before_report_archived"] = (
        B["passed"] is False and
        {x["check"] for x in B["findings"]} ==
        {"decision_journal_coverage", "history_duplicates_explained",
         "self_direct_decision_dim"} and
        any(x["severity"] == "critical" for x in B["findings"]))
    checks["after_report_all_green"] = (
        A["passed"] is True and A["checks_n"] == 12 and
        not A["findings"] and not A["failed"])
    checks["fresh_audit_green"] = fresh["passed"] and fresh["checks_n"] == 12

    # ---- 2. 裁决链闭环（F01）----
    decided = [x["id"] for x in G["items"] if x.get("decision_from")]
    rec = [h.get("guidance_item") for h in P["history"]]
    checks["decision_journal_coverage"] = (
        all(k in rec for k in decided) and len(P["history"]) >= 23 and
        # B92（B35/B60/B76/B85 同族）：归档审核报告是**冻结快照**，
        # 裁决历史会持续单调增长，不能要求快照追上当前值。
        # 判据不放宽：仍要求归档完整（gap 空）、归档规模不超过当前状态、
        # 当前 decided 全部在册，即证明只增长、不倒退。
        A["evidence"]["decision_journal_coverage"]["history_len"] <= len(rec) and
        A["evidence"]["decision_journal_coverage"]["decided_in_guidance"]
        <= len(decided) and
        any(h.get("guidance_item") == "G46" for h in P["history"]) and
        A["evidence"]["decision_journal_coverage"]["gap"] == [])

    # ---- 3. 同步幂等（不重复追加）----
    synced = decision_html.sync_history(ROOT, [dict(h) for h in P["history"]])
    checks["sync_idempotent"] = len(synced) == len(P["history"])

    # ---- 4. 重复项如实标注（F02）----
    dups = [h for h in P["history"]
            if rec.count(h.get("guidance_item")) > 1]
    checks["duplicates_explained"] = (
        len(dups) == 2 and all(h.get("note") and "不伪造编号" in h["note"]
                               for h in dups))

    # ---- 5. 快照同步 ----
    # B85：历史闸门把「当前版本」写死 4.5，版本一推进就假失败
    #（B35/B60/B76 同族）。判据本身不放宽：仍要求状态文件与最新
    # manifest 版本一致，只是不再硬编码轮次号。MAN 是 v4.5 历史产物，
    # 保留其自身版本即可。
    CUR = decision_html._kit_version(ROOT)
    checks["snapshot_decision_sync"] = (
        S["state"]["decision_history"] == len(P["history"]) and
        S["state"]["kit_version"] == CUR and
        S["state"]["guidance_version"] == CUR)

    # ---- 6. 第 11 维自指导（F03）----
    dims = self_direct.satisfaction(self_direct.load(ROOT))
    checks["self_direct_11_dims"] = (
        len(self_direct.DIMS) == 11 and
        self_direct.DIMS[-1] == "decision_journal" and
        len(self_direct.ACTIONS) == 11 and
        self_direct.decision_journal_ok(ROOT) and
        dims["decision_journal"] == 1.0 and
        set(dims) - {"total"} == set(self_direct.DIMS))
    rep_path = os.path.join(ROOT, "docs/SELF_DIRECT_REPORT.md")
    if os.path.exists(rep_path):
        with open(rep_path, encoding="utf-8") as f:
            rep = f.read()
    else:
        rep = ""
    checks["report_11_dims"] = "十一维满意度" in rep

    # ---- 7. 自身误判已修（B71/B72）----
    with open(os.path.join(ROOT, "src/v45_audit.py"), encoding="utf-8") as f:
        src = f.read()
    checks["auditor_self_debug"] = (
        "B71" in src and "B72" in src and
        "path:symbol" in src and "def _manifest" in src)

    # ---- 8. 版本一致 ----
    checks["version_consistency"] = (
        MAN["version"] == "4.5" and
        G["version"] == CUR and
        skills_ver() == CUR and
        P["version"] == CUR)

    # ---- 9. 升级不破坏历史产物 ----
    import subprocess
    gates = {}
    for v in ("verify_v40.py", "verify_v41.py", "verify_v42.py",
              "verify_v43a.py", "verify_v43b.py", "verify_v44.py"):
        r = subprocess.run([sys.executable, os.path.join(ROOT, "src", v)],
                           cwd=ROOT, capture_output=True, text=True,
                           timeout=240)
        gates[v] = (r.returncode == 0 and '"passed": true' in r.stdout)
    checks["historical_gates"] = all(gates.values())
    checks["manifest_decl"] = ("不宣称审美提升" in MAN["declaration"] and
                               MAN["kind"] == "audit_upgrade")

    r = {"version": "4.5", "checks": checks, "checks_n": len(checks),
         "passed": all(checks.values()),
         "failed": [k for k, v in checks.items() if not v],
         "before_findings": len(B["findings"]),
         "after_findings": len(A["findings"]),
         "history": len(P["history"]), "dims": len(self_direct.DIMS)}
    print(json.dumps(r, ensure_ascii=False, indent=2))
    if not r["passed"]:
        sys.exit(1)
    return r


if __name__ == "__main__":
    main()
