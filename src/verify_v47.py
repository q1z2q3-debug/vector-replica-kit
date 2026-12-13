#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v47.py — 候选池闭合 + A 轨下游对齐硬门槛（不达不放行）"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUSH = os.path.join(os.path.dirname(ROOT), "_push_vector_replica_kit")
sys.path.insert(0, os.path.join(ROOT, "src"))
import v47_forms      # noqa: E402
import v47_downstream as ds  # noqa: E402


def _m(*cands):
    for c in cands:
        if os.path.exists(c):
            with open(c, encoding="utf-8") as f:
                return json.load(f)
    raise SystemExit("缺 JSON: " + str(cands))


MAN = _m(os.path.join(ROOT, "out/v47/v47.manifest.json"),
         os.path.join(ROOT, "examples/v47/v47.manifest.json"))
DMAN = _m(os.path.join(ROOT, "examples/v47/v47_downstream.manifest.json"))
PAGE = os.path.join(ROOT, MAN["main_page"]["path"])
P46 = os.path.join(ROOT, "out/v46/继续_形制第三批_拓扑线框可旋转.html")
REG46 = os.path.join(ROOT, "examples/v46/forms/registry_v46.json")
REG47 = os.path.join(ROOT, "examples/v47/forms/registry_v47.json")
TAB47 = os.path.join(ROOT, "examples/v47/全谱三视图与尺寸全表_v47.json")
DIMS47 = os.path.join(ROOT, "examples/v47/dims_ledger_v47.json")
UV47 = os.path.join(ROOT, "examples/v47/uv_arc_v47.json")
LED43 = os.path.join(ROOT, "examples/v43/anchors_ledger.json")

# 历史下游文件：与 git HEAD（v4.6 已发布态）逐字节比对
HISTORY = [
    "examples/v39/全谱三视图与尺寸全表.json",
    "examples/v43/dims_ledger.json",
    "examples/v40/uv_arc.json",
    "docs/forms.html", "docs/families.html", "docs/engineering.html",
    "docs/engineering_dims.html",
    "out/v44/继续_尺寸体系回流_拓扑线框可旋转.html",
    "out/v46/继续_形制第三批_拓扑线框可旋转.html",
]
HISTORY_DIRS = ["docs/families", "docs/engineering"]


def _data(p):
    h = open(p, encoding="utf-8").read()
    m = re.search(r"const DATA=(\{.*?\});\n", h, re.S)
    if not m:
        raise SystemExit("DATA 提取失败: " + p)
    return json.loads(m.group(1)), h


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def history_untouched() -> tuple:
    """与 v4.6 已发布 git HEAD 比对：进仓的历史文件一律不改写。

    B90：大页与某些产物目录按冷存口径本就不进仓（.gitignore 排除），
    把「不在 HEAD」判成「被改写」是验收器口径错。
    正确做法是取 HEAD 文件全集，对**确实进仓**的历史路径逐字节比对；
    本地新增的 v47 目录不属于历史文件，不参与比对。
    """
    bad = []
    if not os.path.isdir(os.path.join(PUSH, ".git")):
        return False, ["推送副本不是 git 仓库"]
    r = subprocess.run(["git", "-c", "safe.directory=*", "-C", PUSH,
                        "ls-tree", "-r", "--name-only", "HEAD"],
                       capture_output=True, text=True, timeout=120)
    head = set(x.strip() for x in r.stdout.splitlines() if x.strip())
    targets = set()
    for rel in HISTORY:
        if rel in head:
            targets.add(rel)
    for d in HISTORY_DIRS:
        targets |= {x for x in head if x.startswith(d + "/")}
    if not targets:
        return False, ["HEAD 无任何历史文件可比"]
    for rel in sorted(targets):
        g = subprocess.run(["git", "-c", "safe.directory=*", "-C", PUSH,
                            "show", "HEAD:" + rel],
                           capture_output=True, timeout=120)
        lp = os.path.join(ROOT, rel)
        if not os.path.exists(lp):
            bad.append(rel + " (本地缺失)")
            continue
        with open(lp, "rb") as f:
            local = f.read()
        if _sha(g.stdout) != _sha(local):
            bad.append(rel)
    return (not bad), bad


def main() -> dict:
    D, h = _data(PAGE)
    D46, h46 = _data(P46)
    R46 = json.load(open(REG46, encoding="utf-8"))["cases"]
    R47 = json.load(open(REG47, encoding="utf-8"))["cases"]
    T = json.load(open(TAB47, encoding="utf-8"))
    dl = json.load(open(DIMS47, encoding="utf-8"))
    U = json.load(open(UV47, encoding="utf-8"))
    L = json.load(open(LED43, encoding="utf-8"))
    fs = v47_forms.all_forms()
    gate = v47_forms.gap4_gate(fs)
    checks = {}

    # ---- 1. 候选池闭合 ----
    checks["forms_33"] = (len(fs) == 33 == MAN["forms"]["count"] and
                          D["gap4"]["count"] == 33 and
                          len(D["gap4"]["forms"]) == 33)
    checks["pool_closed"] = (v47_forms.pool_closed() and
                             D["gap4"]["pool_closed"] and
                             D["gap4"]["pool_n"] == 53 and
                             MAN["pool"] == {"total": 53, "v46": 20,
                                             "v47": 33, "closed": True})
    checks["gate_14"] = (gate["passed"] and len(gate["checks"]) == 14 ==
                         D["gap4"]["gate"]["checks_n"] and
                         D["gap4"]["gate"]["passed"] and
                         MAN["forms"]["gate_passed"])
    checks["provenance_and_caveat"] = (
        all(f["era"] and f["features"] and f["caveat"] and f["sha256"]
            for f in fs) and
        len({f["key"] for f in fs}) == 33)
    checks["family_counts"] = (D["gap4"]["families"] ==
                               gate["family_counts"] ==
                               MAN["forms"]["families"] and
                               sum(gate["family_counts"].values()) == 33)

    # ---- 2. registry 130 十组、旧 97 不变 ----
    checks["registry_130"] = (len(R47) == 130 and len(R46) == 97 and
                              len(D["cases"]) == 130 ==
                              MAN["main_page"]["models"] and
                              MAN["main_page"]["groups"] == 10)
    old46 = {c["key"]: c for c in R46}
    EX = {"meiping", "gourd"}
    prof = [c for c in R47 if c["key"] in old46 and c["key"] not in EX]
    checks["registry_old_97_preserved"] = (
        len(prof) == 95 and
        all(c["profile"] == old46[c["key"]]["profile"] for c in prof) and
        all("profile" not in c for c in R47 if c["key"] in EX))
    old46d = {c["key"]: c for c in D46["cases"]}
    checks["page_old_97_verts"] = all(
        c["verts"] == old46d[c["key"]]["verts"]
        for c in D["cases"] if c["key"] in old46d)
    checks["page_new_keys"] = (set(c["key"] for c in D["cases"]) -
                               set(old46d) == {f["key"] for f in fs})
    anchors = {x["key"]: x["ring_edges"] for x in L["items"]}
    checks["anchored_rings_6"] = (
        len(anchors) == 6 and
        sum(1 for c in D["cases"] if "ring_edges" in c) == 6 and
        all(next(c for c in D["cases"] if c["key"] == k)["ring_edges"] == e
            for k, e in anchors.items()) and
        D["geom_rings"]["count"] == 6 and D["geom_rings"] == D46["geom_rings"])
    checks["gap3_unchanged"] = D["gap3"] == D46["gap3"]

    # ---- 3. A 轨下游对齐 ----
    checks["table_130"] = (T["count"] == 130 == len(T["rows"]) and
                           T["families"] == 16 and
                           DMAN["table"]["count"] == 130 and
                           DMAN["table"]["old_77_triview_drift"] == [])
    oldtab = {r["key"]: r for r in
              json.load(open(os.path.join(ROOT, ds.OLD_TABLE),
                             encoding="utf-8"))["rows"]}
    KEYS = ("triview", "unwrap_ratio", "rmax", "h_px", "family",
            "era", "facets", "interp", "seam", "triview_ok",
            "max_disagreement", "caveat", "parts", "source_note")
    newtab = {r["key"]: r for r in T["rows"]}
    checks["table_old_77_exact"] = all(
        all(newtab[k][q] == oldtab[k][q] for q in KEYS) for k in oldtab)
    checks["dims_130_1408"] = (
        dl["count"] == 130 == len(dl["rows"]) and
        dl["ticks_total"] == 1408 ==
        sum(len(x["ticks"]) for x in dl["rows"].values()) and
        D["dims"]["count"] == 130 == len(D["dims"]["rows"]) and
        D["dims"]["ticks_total"] == 1408 and
        sorted(dl["na_keys"]) == ["gourd", "meiping"] and
        all(x["na"] for x in dl["rows"].values()
            if x["na"]) and
        dm_na_ok(dl))
    checks["dims_no_fake_ticks"] = (
        all(not dl["rows"][k]["ticks"] for k in dl["na_keys"]) and
        all(len(dl["rows"][k]["ticks"]) == 11 for k in dl["rows"]
            if k not in dl["na_keys"]))
    checks["uv_130"] = (U["count"] == 130 == len(U["rows"]) and
                        sum(1 for v in U["rows"].values()
                            if v["delta"] is None) == 2)
    checks["every_case_has_dims"] = all(
        c["key"] in D["dims"]["rows"] for c in D["cases"])
    checks["families_16_pages"] = (
        len(DMAN["families"]["pages"]) == 16 ==
        len(DMAN["families"]["svgs"]) == DMAN["families"]["count"] and
        all(os.path.exists(os.path.join(ROOT, p))
            for p in DMAN["families"]["pages"] + DMAN["families"]["svgs"]) and
        all(os.path.exists(os.path.join(ROOT, p)) for p in DMAN["pages"]))
    # B94：目录文件集必须恰好等于 manifest 列举的集合，防孤儿产物漏检
    checks["no_orphan_artifacts"] = (
        set(os.listdir(os.path.join(ROOT, "docs/families_v47"))) ==
        {os.path.basename(p) for p in DMAN["families"]["pages"]} and
        set(os.listdir(os.path.join(ROOT, "docs/engineering_v47"))) ==
        {os.path.basename(p) for p in DMAN["families"]["svgs"]})
    checks["svg_legal"] = all(
        (lambda s: s.startswith('<?xml version="1.0"') and
         'xmlns="http://www.w3.org/2000/svg"' in s and
         "<script" not in s and "http://" not in s.replace(
             'xmlns="http://www.w3.org/2000/svg"', "") and s.endswith("</svg>"))
        (open(os.path.join(ROOT, p), encoding="utf-8").read())
        for p in DMAN["families"]["svgs"])
    forms = open(os.path.join(ROOT, "docs/forms_v47.html"),
                 encoding="utf-8").read()
    checks["site_forms_130"] = ("器型谱 v4.7 · 130 件" in forms and
                                forms.count('"key":') == 130 and
                                "77 件历史谱" in forms)

    # ---- 4. 历史文件不改写（与 v4.6 发布态逐字节比对）----
    ok, bad = history_untouched()
    checks["history_untouched"] = ok
    checks["history_bad_empty"] = (not bad)

    # ---- 5. 第十六次派生完整性 ----
    checks["decl_semantic"] = ("let renderer,scene,camera,gridObj,boneObj,"
                               "innerObj,tubeObj,ringObj,meshObj" in h and
                               "rings:true" in h)
    checks["mode_22"] = ('data-mode="gap4">㉒ 候选池闭合' in h and
                         "function drawGap4" in h and
                         'setMode("gap4")' in h and
                         'S.mode==="gap4")drawGap4' in h and
                         '["候选池闭合 · 第四批 33 件（53 条全消化）","gap4"]' in h)
    checks["key_k"] = ('else if(k==="k"||k==="K")setMode("gap4")' in h and
                       "/ K 切档" in h)
    checks["dims_fallback_hardened"] = (
        "台账缺件（不应发生）" in h and
        "不得用「待扩」文案掩盖" in h and
        "尺寸体系待扩" not in h)
    checks["version_text"] = ("v4.7 · 候选池闭合 + A 轨下游对齐" in h and
                              "第十六次强校验派生" in h and
                              "130 器型十组" in h)

    # ---- 6. 零外链与体积 ----
    import wire3d
    off = wire3d.offline_check(h)
    checks["offline"] = bool(off["ok"]) and MAN["main_page"]["offline"]["ok"]
    checks["page_bytes"] = MAN["main_page"]["bytes"] == os.path.getsize(PAGE)
    checks["growth_bounded"] = (os.path.getsize(PAGE) -
                                os.path.getsize(P46)) < 16 * 1048576

    # ---- 7. 历史闸门回归 ----
    gates = {}
    for v in ("verify_v40.py", "verify_v41.py", "verify_v42.py",
              "verify_v43a.py", "verify_v43b.py", "verify_v44.py",
              "verify_v45.py", "verify_v46.py"):
        r = subprocess.run([sys.executable, os.path.join(ROOT, "src", v)],
                           cwd=ROOT, capture_output=True, text=True,
                           timeout=300)
        gates[v] = (r.returncode == 0 and '"passed": true' in r.stdout)
    checks["historical_gates"] = all(gates.values())
    checks["manifest_decl"] = (MAN["version"] == "4.7" and
                               MAN["kind"] ==
                               "candidate_pool_closed_downstream_aligned" and
                               MAN["single_variable"]["old_97_verts"] and
                               MAN["forms"]["gate_passed"] and
                               "不宣称审美提升" in MAN["declaration"])

    r = {"version": "4.7", "checks": checks, "checks_n": len(checks),
         "passed": all(checks.values()),
         "failed": [k for k, v in checks.items() if not v],
         "forms": MAN["forms"]["count"], "models": len(D["cases"]),
         "pool_closed": v47_forms.pool_closed(),
         "downstream": {"table": T["count"], "dims": dl["count"],
                        "ticks": dl["ticks_total"], "families": 16},
         "page_bytes": os.path.getsize(PAGE),
         "vs_v46_delta_bytes": os.path.getsize(PAGE) - os.path.getsize(P46),
         "history_bad": bad, "gates": gates}
    print(json.dumps(r, ensure_ascii=False, indent=2))
    if not r["passed"]:
        sys.exit(1)
    return r


def dm_na_ok(dl: dict) -> bool:
    return all(x["na_reason"] for x in dl["rows"].values() if x["na"])


if __name__ == "__main__":
    main()
