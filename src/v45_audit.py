#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v45_audit.py — 独立评审轨：「大佬审核」的可判定化（v4.5 / 第 41 轮）

不靠自评、不靠肉眼。把「请大佬审核」翻译成 12 项机器可判定判据，
每项带证据、失败即产出 finding（severity / evidence / fix）；
修前报告按「被否的稿不销毁」留档为 audit_report_before.json，
修后报告为 examples/v45/audit_report.json，作为优化升级的目标函数。

判据刻意覆盖项目自身的记账链（裁决历史 / 快照 / 版本 / 指导语料），
因为前 40 轮的盲点大多出在「产物做了、账没记」。
"""
from __future__ import annotations

import glob
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import self_direct          # noqa: E402

OUT = os.path.join(ROOT, "examples/v45/audit_report.json")
BEFORE = os.path.join(ROOT, "examples/v45/audit_report_before.json")
DOCS = os.path.join(ROOT, "docs")


def j(rel, default=None):
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p):
        return default if default is not None else {}
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def text(rel):
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p):
        return ""
    with open(p, encoding="utf-8") as f:
        return f.read()


def current_version() -> str:
    return str(j("SNAPSHOT.json").get("state", {}).get("kit_version", "?"))


def _latest_manifest_version():
    """与 decision_html._kit_version 同口径的最新版本（不硬编码轮次）。"""
    import decision_html
    return decision_html._kit_version(ROOT)


def guidance_items():
    return j("guidance.json", {"items": []})["items"]


def history():
    return j("pending_decision.json", {"history": []})["history"]


def audit() -> dict:
    V = current_version()
    g, h, snap = guidance_items(), history(), j("SNAPSHOT.json")
    checks, evidence = {}, {}

    # 1) 版本一致
    vs = {
        "guidance": j("guidance.json").get("version"),
        "skills": j("skills.json").get("version"),
        "pending": j("pending_decision.json").get("version"),
        "snapshot": V,
        # B76：审计器自身也要读最新 manifest，不能硬编码 v44（B35 同族）
        "manifest": _latest_manifest_version(),
    }
    checks["version_consistency"] = all(v == V for v in vs.values())
    evidence["version_consistency"] = vs

    # 2) 指导语料完整性
    ids = [x["id"] for x in g]
    # B71：landed 项允许 path:symbol / path#section 形式，
    # 只校验符号/小节前的真实路径，不把 "src/spec.py:SPEC" 当文件名。
    missing_paths = [os.path.join(ROOT, p) for x in g
                     for p in x.get("landed", [])
                     if not os.path.exists(os.path.join(
                         ROOT, p.split("#")[0].split(":")[0]))]
    checks["guidance_integrity"] = (
        len(ids) == len(set(ids)) and
        all(x.get("status") == "landed" and x.get("landed") for x in g) and
        not missing_paths)
    evidence["guidance_integrity"] = {
        "count": len(g), "dups": len(ids) - len(set(ids)),
        "missing_landed_paths": [os.path.relpath(p, ROOT)
                                 for p in missing_paths[:8]]}

    # 3) 技能注册表
    sk = j("skills.json", {"skills": []})["skills"]
    sids = [x["id"] for x in sk]
    checks["skills_integrity"] = (len(sids) == len(set(sids)) and
                                  all(x.get("landed_asset") for x in sk))
    evidence["skills_integrity"] = {"count": len(sk),
                                    "dups": len(sids) - len(set(sids))}

    # 4) 裁决链覆盖（核心：抓 D1）
    decided = [x["id"] for x in g if x.get("decision_from")]
    recorded = [x.get("guidance_item") for x in h]
    gap = [k for k in decided if k not in recorded]
    checks["decision_journal_coverage"] = not gap
    evidence["decision_journal_coverage"] = {
        "decided_in_guidance": len(decided), "history_len": len(h),
        "gap": gap, "last_history": recorded[-3:]}

    # 5) 历史重复必须有解释（抓 D2）
    dups = [k for k in set(recorded) if recorded.count(k) > 1]
    unexplained = [x for x in h
                   if recorded.count(x.get("guidance_item")) > 1
                   and not x.get("note")]
    checks["history_duplicates_explained"] = not unexplained
    evidence["history_duplicates_explained"] = {
        "duplicate_ids": dups, "unexplained": len(unexplained)}

    # 6) 快照与历史同步
    n = snap.get("state", {}).get("decision_history")
    checks["snapshot_decision_sync"] = n == len(h)
    evidence["snapshot_decision_sync"] = {"snapshot": n, "history": len(h)}

    # 7) 安全：真实凭证不进仓
    toks = []
    src = "/data/inputs/pypi.txt"
    if os.path.exists(src):
        with open(src, encoding="utf-8") as _f:
            for line in _f:
                toks += re.findall(r'"([^"]{16,})"', line)
    hits = []
    for root, ds, fs in os.walk(ROOT):
        if ".git" in root or "__pycache__" in root:
            continue
        for f in fs:
            p = os.path.join(root, f)
            try:
                with open(p, encoding="utf-8", errors="ignore") as _f:
                    t = _f.read()
            except Exception:
                continue
            for x in toks:
                if x in t:
                    hits.append(os.path.relpath(p, ROOT))
    checks["security_no_tokens"] = not hits
    evidence["security_no_tokens"] = {"tokens_checked": len(toks),
                                      "hits": hits[:5]}

    # 8) 站点本地链接可达
    # B190：专家组 P2 已把 docs 页 ../../examples/... 这类
    # 「Pages 口径不可达、仓库口径可达」的证据链按 accepted_risk
    # 逐条落 sha256 与字节数（examples/v67/coverage.json）。
    # 常驻闸门此前没读这份登记，把已按口径边界登记且仓库内可复核的
    # 项反复判 broken（B115/B116 同族：历史留档被误判成当前未通过）。
    # 修法不是放宽判据：只有命中登记 **且** 仓库内文件真实存在、
    # sha256 与字节数逐条对上，才标 known_boundary；未登记、
    # sha 漂移或文件缺失一律仍 broken 拦截。
    boundary = {}
    cov = os.path.join(ROOT, "examples/v67/coverage.json")
    if os.path.exists(cov):
        with open(cov, encoding="utf-8") as _f:
            _c = json.load(_f)
        for e in _c.get("unreachable_evidence", []):
            boundary[(e["page"].split("/")[-1], e["href"])] = e
    bad, known = [], []
    for f in glob.glob(os.path.join(DOCS, "*.html")):
        with open(f, encoding="utf-8") as _f:
            t = _f.read()
        for u in re.findall(r'href="([^"#]+)"', t):
            if u.startswith(("http", "mailto")):
                continue
            p = os.path.join(DOCS, u.replace("%20", " ")
                             .replace("%C2%B7", "·"))
            if os.path.exists(p):
                continue
            key = (os.path.basename(f), u)
            e = boundary.get(key)
            ok = False
            if e and "../../" in u:
                rp = os.path.join(ROOT, u.split("../../")[-1])
                if os.path.isfile(rp):
                    with open(rp, "rb") as _g:
                        h = hashlib.sha256(_g.read()).hexdigest()[:16]
                    ok = (h == e["sha256"] and
                          os.path.getsize(rp) == e["bytes"])
            if ok:
                known.append(key)
            else:
                bad.append(key)
    checks["site_links_local"] = not bad
    evidence["site_links_local"] = {"broken": bad[:8],
                                    "known_boundary": known[:12],
                                    "boundary_ref":
                                    "examples/v67/coverage.json"}

    # 9) 校核器 manifest 回退（主干按冷存口径不含 out/）
    # B72：只有「确实读 out/ 下 manifest」的校核器才必须有回退；
    # 只读 examples/ 的浏览器校核器不需要，函数名 _m / _load / _manifest 均可。
    nofb = []
    for f in glob.glob(os.path.join(ROOT, "src/verify_v4*.py")):
        with open(f, encoding="utf-8") as _f:
            t = _f.read()
        need = bool(re.search(r'out/v4\d/[^"\']*manifest\.json', t))
        has = re.search(r"def _m\(|def _load\(|def _manifest\(", t)
        if need and not has:
            nofb.append(os.path.basename(f))
    checks["verifier_fallback"] = not nofb
    evidence["verifier_fallback"] = {"missing": nofb}

    # 10) 文档新鲜度
    stale = [d for d in ("BOOTSTRAP.md", "SYNC.md", "CHANGELOG.md",
                         "docs/ITERATIONS.md", "docs/PHILOSOPHY.md")
             if V not in text(d)]
    # PHILOSOPHY 是稳定内核，不强制版本号；只看状态/演进类文档
    stale = [d for d in ("BOOTSTRAP.md", "SYNC.md", "CHANGELOG.md",
                         "docs/ITERATIONS.md") if V not in text(d)]
    checks["docs_freshness"] = not stale
    evidence["docs_freshness"] = {"stale": stale, "version": V}

    # 11) 自指导维度含裁决闭环（升级后）
    checks["self_direct_decision_dim"] = "decision_journal" in self_direct.DIMS
    evidence["self_direct_decision_dim"] = {"dims": len(self_direct.DIMS),
                                            "has": "decision_journal" in
                                                   self_direct.DIMS}

    # 12) 核心闸门健康
    import subprocess
    gates = {}
    for v in ("verify_v40.py", "verify_v41.py", "verify_v42.py",
              "verify_v43a.py", "verify_v43b.py", "verify_v44.py"):
        p = os.path.join(ROOT, "src", v)
        try:
            r = subprocess.run([sys.executable, p], cwd=ROOT,
                               capture_output=True, text=True, timeout=180)
            gates[v] = (r.returncode == 0 and
                        '"passed": true' in r.stdout)
        except Exception:
            gates[v] = False
    checks["gates_health"] = all(gates.values())
    evidence["gates_health"] = gates

    sev = {
        "decision_journal_coverage": "critical",
        "history_duplicates_explained": "major",
        "snapshot_decision_sync": "major",
        "self_direct_decision_dim": "major",
        "version_consistency": "major", "docs_freshness": "minor",
        "security_no_tokens": "critical", "gates_health": "critical",
    }
    fixes = {
        "decision_journal_coverage":
            "decision_html.finalize 改为按 guidance.json 增量同步 history（幂等、按 id 去重）",
        "history_duplicates_explained":
            "重复 G 条目加 note 标注 B36 记账残留，不删不伪造",
        "snapshot_decision_sync": "重出 SNAPSHOT.json",
        "self_direct_decision_dim": "satisfaction 加第 11 维 decision_journal",
        "version_consistency": "状态文件统一升版",
        "docs_freshness": "BOOTSTRAP/SYNC/CHANGELOG/ITERATIONS 补当前版本",
        "security_no_tokens": "移除凭证字面值",
        "gates_health": "修校核器",
    }
    findings = [{"id": "F%02d" % (i + 1), "check": k,
                 "severity": sev.get(k, "minor"),
                 "evidence": evidence[k], "fix": fixes.get(k, "复核")}
                for i, k in enumerate([k for k, v in checks.items() if not v])]
    return {"version": V, "kind": "independent_audit",
            "checks": checks, "checks_n": len(checks),
            "passed": all(checks.values()),
            "failed": [k for k, v in checks.items() if not v],
            "findings": findings, "evidence": evidence,
            "declaration": ("审核者是判据不是感觉；修前报告按『被否的稿不销毁』留档，"
                            "修后报告作为升级目标函数；不宣称审美提升")}


if __name__ == "__main__":
    r = audit()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    if "--before" in sys.argv:
        with open(BEFORE, "w", encoding="utf-8") as f:
            json.dump(r, f, ensure_ascii=False, indent=2)
        print("修前报告已留档", os.path.relpath(BEFORE, ROOT))
    else:
        with open(OUT, "w", encoding="utf-8") as f:
            json.dump(r, f, ensure_ascii=False, indent=2)
    print("checks %d | passed %s | failed %s" %
          (r["checks_n"], r["passed"], r["failed"]))
    for x in r["findings"]:
        print(" ", x["id"], x["severity"], x["check"],
              json.dumps(x["evidence"], ensure_ascii=False)[:220])
