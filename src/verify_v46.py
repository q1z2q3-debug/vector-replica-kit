#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v46.py — 形制第三批 20 件回流硬门槛（不达不放行）"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import v46_forms               # noqa: E402


def _m(*cands):
    for c in cands:
        if os.path.exists(c):
            return json.load(open(c, encoding="utf-8"))
    raise SystemExit("缺 manifest: " + str(cands))


MAN = _m(os.path.join(ROOT, "out/v46/v46.manifest.json"),
         os.path.join(ROOT, "examples/v46/v46.manifest.json"))
PAGE = os.path.join(ROOT, MAN["main_page"]["path"])
P44 = os.path.join(ROOT, "out/v44/继续_尺寸体系回流_拓扑线框可旋转.html")
REG36 = os.path.join(ROOT, "examples/v36/forms/registry_v36.json")
REG46 = os.path.join(ROOT, "examples/v46/forms/registry_v46.json")
LED43 = os.path.join(ROOT, "examples/v43/anchors_ledger.json")
DOSSIER = os.path.join(ROOT, "examples/v46/dossier.json")


def _data(p):
    h = open(p, encoding="utf-8").read()
    m = re.search(r"const DATA=(\{.*?\});\n", h, re.S)
    if not m:
        raise SystemExit("DATA 提取失败: " + p)
    return json.loads(m.group(1)), h


def main() -> dict:
    D, h = _data(PAGE)
    D44, _ = _data(P44)
    R36 = json.load(open(REG36, encoding="utf-8"))["cases"]
    R46 = json.load(open(REG46, encoding="utf-8"))["cases"]
    L = json.load(open(LED43, encoding="utf-8"))
    dos = json.load(open(DOSSIER, encoding="utf-8"))
    anchors = {x["key"]: x["ring_edges"] for x in L["items"]}
    fs = v46_forms.all_forms()
    gate = v46_forms.gap3_gate(fs)
    checks = {}

    # ---- 1. 20 件与候选池 ----
    checks["forms_20"] = (len(fs) == 20 == MAN["forms"]["count"] and
                          D["gap3"]["count"] == 20 and
                          len(D["gap3"]["forms"]) == 20 and
                          len(dos["table"]) == 20)
    checks["candidate_pool"] = (
        D["gap3"]["candidate_pool_n"] == 53 == v46_forms.CANDIDATE_N and
        len(D["gap3"]["candidate_pool"]) == 7 and
        MAN["forms"]["candidate_pool_n"] == 53)
    checks["gate_13"] = (gate["passed"] and
                         len(gate["checks"]) == 13 ==
                         D["gap3"]["gate"]["checks_n"] and
                         D["gap3"]["gate"]["passed"])
    checks["provenance"] = (all(f["era"] and f["features"] and
                                f["caveat"] is not None for f in fs) and
                            all(x["sha256"] for x in dos["table"]))
    checks["family_counts"] = (D["gap3"]["families"] ==
                               gate["family_counts"] ==
                               MAN["forms"]["families"] and
                               sum(gate["family_counts"].values()) == 20)

    # ---- 2. registry 97 件九组、旧 77 逐点不变 ----
    checks["registry_97"] = (len(R46) == 97 and len(R36) == 77 and
                             len(D["cases"]) == 97 ==
                             MAN["main_page"]["models"] and
                             MAN["main_page"]["groups"] == 9)
    old36 = {c["key"]: c for c in R36}
    # B82：meiping / gourd 是实测剖面轨、registry 里本就无 profile（B55），
    # 精确要求 75 适用 + 2 具名例外，不放宽成「有值即可」。
    EXEMPT = {"meiping", "gourd"}
    profiled = [c for c in R46 if c["key"] in old36 and
                c["key"] not in EXEMPT]
    checks["registry_old_preserved"] = (
        len(profiled) == 75 and
        all("profile" in c and c["profile"] == old36[c["key"]]["profile"]
            for c in profiled) and
        EXEMPT <= set(old36) and
        all("profile" not in c for c in R46 if c["key"] in EXEMPT))
    old44 = {c["key"]: c for c in D44["cases"]}
    checks["page_old_verts"] = all(
        c["verts"] == old44[c["key"]]["verts"]
        for c in D["cases"] if c["key"] in old44)
    checks["page_new_keys"] = (
        set(c["key"] for c in D["cases"]) -
        set(old44) == {f["key"] for f in fs})
    checks["anchored_rings_6"] = (
        len(anchors) == 6 and
        all(next(c for c in D["cases"] if c["key"] == k)["ring_edges"] == e
            for k, e in anchors.items()) and
        sum(1 for c in D["cases"] if "ring_edges" in c) == 6)
    checks["dims_and_geoms_untouched"] = (
        D["dims"]["count"] == 77 and D["dims"]["ticks_total"] == 825 and
        D["dims"]["rows"] == D44["dims"]["rows"] and
        D["geom_rings"]["count"] == 6 and
        D["geom_rings"] == D44["geom_rings"])

    # ---- 3. 第十五次派生完整性 ----
    checks["decl_semantic"] = ("let renderer,scene,camera,gridObj,boneObj,"
                               "innerObj,tubeObj,ringObj,meshObj" in h and
                               "rings:true" in h)
    checks["mode_21"] = ('data-mode="gap3">㉑ 形制谱' in h and
                         "function drawGap3" in h and
                         'setMode("gap3")' in h and
                         'S.mode==="gap3")drawGap3' in h and
                         '["形制第三批补谱 · 20 件（7 族 / 53 条候选池筛出）","gap3"]' in h)
    checks["key_j"] = ('else if(k==="j"||k==="J")setMode("gap3")' in h and
                       "/ J 切档" in h)
    checks["dims_fallback"] = ('if(!d){' in h and
                               "尺寸体系待扩" in h and
                               "本轮不伪造刻度" in h)
    checks["version_text"] = ("v4.6 · 形制第三批补谱 20 件" in h and
                              "第十五次强校验派生" in h and
                              "97 器型九组" in h)

    # ---- 4. 零外链与体积 ----
    import wire3d
    off = wire3d.offline_check(h)
    checks["offline"] = bool(off["ok"]) and MAN["main_page"]["offline"]["ok"]
    checks["page_bytes"] = MAN["main_page"]["bytes"] == os.path.getsize(PAGE)
    checks["growth_bounded"] = (os.path.getsize(PAGE) -
                                os.path.getsize(P44)) < 9 * 1048576

    # ---- 5. 下游口径诚实 ----
    checks["downstream_honest"] = (
        len(D["gap3"]["downstream_pending"]) == 3 and
        any("77 件" in s for s in D["gap3"]["downstream_pending"]) and
        "不伪造同步" in MAN["declaration"] and
        "不宣称审美提升" in MAN["declaration"])

    # ---- 6. 历史闸门回归 ----
    gates = {}
    for v in ("verify_v40.py", "verify_v41.py", "verify_v42.py",
              "verify_v43a.py", "verify_v43b.py", "verify_v44.py",
              "verify_v45.py"):
        r = subprocess.run([sys.executable, os.path.join(ROOT, "src", v)],
                           cwd=ROOT, capture_output=True, text=True,
                           timeout=300)
        gates[v] = (r.returncode == 0 and '"passed": true' in r.stdout)
    checks["historical_gates"] = all(gates.values())
    checks["manifest_decl"] = (MAN["version"] == "4.6" and
                               MAN["kind"] == "form_expansion" and
                               MAN["single_variable"]["old_77_verts"] and
                               MAN["forms"]["gate_passed"])

    r = {"version": "4.6", "checks": checks, "checks_n": len(checks),
         "passed": all(checks.values()),
         "failed": [k for k, v in checks.items() if not v],
         "forms": MAN["forms"]["count"], "models": len(D["cases"]),
         "page_bytes": os.path.getsize(PAGE),
         "vs_v44_delta_bytes": os.path.getsize(PAGE) - os.path.getsize(P44),
         "gates": gates}
    print(json.dumps(r, ensure_ascii=False, indent=2))
    if not r["passed"]:
        sys.exit(1)
    return r


if __name__ == "__main__":
    main()
