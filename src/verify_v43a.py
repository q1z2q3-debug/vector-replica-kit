#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v43a.py — A 轨：约束锚点升级 / 来源审计 / 三处产物同步闸门。"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import v40                  # noqa: E402
import v43a_anchors as a43  # noqa: E402

def _m(*cands):
    """仓库主干按冷存口径不含 out/，manifest 回退 examples/。"""
    for c in cands:
        if os.path.exists(c):
            return json.load(open(c, encoding="utf-8"))
    raise SystemExit("缺 manifest: " + str(cands))


LED = os.path.join(ROOT, "examples/v43/anchors_ledger.json")
LED40 = os.path.join(ROOT, "examples/v40/geometry_ledger.json")
MANA = _m(os.path.join(ROOT, "out/v43/v43a.manifest.json"),
          os.path.join(ROOT, "examples/v43/v43a.manifest.json"))
MAN3D = _m(os.path.join(ROOT, "out/v43/v43_main3d.manifest.json"),
           os.path.join(ROOT, "examples/v43/v43_main3d.manifest.json"))
ATLAS_MAN = _m(os.path.join(ROOT, "out/v40/v40_atlas.manifest.json"),
               os.path.join(ROOT, "examples/v40/v40_atlas.manifest.json"))
EXPORT_MAN = os.path.join(ROOT, "examples/v42/export_manifest.json")


def _sha(b) -> str:
    return hashlib.sha256(
        b if isinstance(b, bytes) else
        json.dumps(b, separators=(",", ":")).encode()).hexdigest()


def main() -> dict:
    L = json.load(open(LED, encoding="utf-8"))
    L40 = json.load(open(LED40, encoding="utf-8"))
    A, M3, AT = MANA, MAN3D, ATLAS_MAN
    EX = json.load(open(EXPORT_MAN, encoding="utf-8"))
    geo40 = {x["key"]: x["geometry"] for x in L40["items"]
             if x["disposition"] == "geometric"}
    models = {c["key"]: c for c in v40.v39.load_models()}
    V = {k: np.ascontiguousarray(v40.v39._V(c), dtype="<f8")
         for k, c in models.items()}
    checks = {}

    # ---- 1. 来源审计如实 ----
    au = L["source_audit"]
    checks["audit_no_measured"] = (
        au["measured"] is False and
        au["status"] == "no_authoritative_measured_source" and
        L["count"] == 6 and
        all(not x["measured"] for x in L["items"]) and
        all(x["source_status"] == "inferred_from_shell_profile_only"
            for x in L["items"]))
    checks["audit_searched_chain_and_doc"] = (
        any("registry_v36" in s for s in au["searched"]) and
        any("zhiqi-shangxiang" in s for s in au["searched"]) and
        "方法范例" in au["method_exemplar"]["role"] and
        len(au["items"]) == 6)
    checks["audit_declares_no_fabrication"] = (
        "不伪造实测" in au["declaration"] and
        "不升格到实测" in au["declaration"] and
        "不是实测化完成" in au["declaration"])
    checks["manifest_measured_false"] = (A["measured"] is False and
                                          A["source_status"] ==
                                          au["status"])

    # ---- 2. 锚点由该件自身量反推、逐件不同、可复算 ----
    recalc, formula_ok, distinct = True, True, True
    radii_seen = []
    for it in L["items"]:
        a = a43.derive_anchors(V[it["key"]], it["part"])
        rings = a43.rings_from_anchors(a)
        edges = a43.edges_from_rings(rings)
        recalc &= (a["anchors_sha256"] == it["anchors_sha256"] and
                   _sha(rings) == it["sha256"] and
                   edges == it["ring_edges"] and
                   len(rings) == it["rings"])
        f = json.dumps(it["formula"], ensure_ascii=False)
        formula_ok &= ("r_row" in f and "y_row" in f and
                       "explicit_coeff" in f and "derived_from" in f)
        radii_seen.append(tuple(x["radius"] for x in it["anchors"]))
    distinct = len(set(radii_seen)) == 6
    checks["anchors_recomputed"] = bool(recalc)
    checks["formula_from_self_profile"] = bool(formula_ok)
    checks["anchors_distinct_per_case"] = bool(distinct)
    checks["sha_changed_from_v40"] = (
        sum(x["sha_changed"] for x in L["items"]) == 6 and
        all(x["sha256"] != x["v40_sha256"] for x in L["items"]))

    # ---- 3. 结构不变（下游预算不被破坏）----
    checks["structure_unchanged"] = all(
        x["rings"] == geo40[x["key"]]["rings"] and
        x["edges"] == geo40[x["key"]]["rings"] * 48 and
        len(x["triview"]["front"]) == x["rings"] and
        len(x["triview"]["top"]) == x["rings"]
        for x in L["items"])

    # ---- 4. 几何合理性（B64：折沿不得涨到 1.35 rmax）----
    # B65：盘口外翻环按定义在口沿**上方**，拿器身 ytop+0.1H 硬卡会误判
    # pankou（603.45 vs 600）。修法不是把边界整体放宽，而是精确限定：
    # 仅 flared_rim 允许口沿上方 ≤0.12H 的外翻，其余件仍守原界。
    sane = True
    for it in L["items"]:
        q = it["inputs"]
        for an in it["anchors"]:
            ok = (0 < an["radius"] <= 1.25 * q["rmax"] and
                  q["ybot"] - 0.1 * q["H"] <= an["absolute_y"] <=
                  q["ytop"] + 0.15 * q["H"])
            if an["absolute_y"] > q["ytop"]:
                ok &= (it["part"] == "flared_rim" and
                       an["absolute_y"] - q["ytop"] <= 0.12 * q["H"])
            sane &= ok
    checks["geometry_sane_b64"] = bool(sane)

    # ---- 5. 单变量：77 件外壳 verts 逐点一致 ----
    fp = v40.shell_fingerprint(list(models.values()))
    checks["shell_77_single_variable"] = (
        fp == L["shell_fingerprints"] == L40["shell_fingerprints"] and
        len(fp) == 77 and M3["geometry"]["shell_single_variable"] and
        M3["geometry"]["shell_fp_count"] == 77)

    # ---- 6. 三处产物同步（B45 纪律：下游读最新台账）----
    checks["consumer_ledger_paths"] = (
        "examples/v43/anchors_ledger.json" in open(
            os.path.join(ROOT, "src/v40_atlas.py"), encoding="utf-8").read() and
        "examples/v43/anchors_ledger.json" in open(
            os.path.join(ROOT, "src/v42_export.py"), encoding="utf-8").read() and
        M3["geometry"]["anchor_ledger"] ==
        "examples/v43/anchors_ledger.json")
    checks["atlas_pages_sha"] = all(
        _sha(open(os.path.join(ROOT, p["path"]), "rb").read()) ==
        p["sha256"] for p in AT["pages"].values())
    checks["export_svg_sha"] = all(
        _sha(open(os.path.join(ROOT, p["path"]), "rb").read()) ==
        p["sha256"] for p in EX["pages"].values())
    h3 = open(os.path.join(ROOT, M3["main_page"]["path"]),
              encoding="utf-8").read()
    d3 = json.loads(re.search(r"const DATA=(\{.*?\});\n", h3, re.S).group(1))
    checks["main3d_ring_exact"] = all(
        next(c for c in d3["cases"] if c["key"] == x["key"])["ring_edges"] ==
        x["ring_edges"] for x in L["items"])
    checks["main3d_declares_inferred"] = (
        "非实测" in M3["declaration"] and
        "不混入 1:1 复刻" in M3["declaration"])

    r = {"version": "4.3", "track": "A", "checks": checks,
         "checks_n": len(checks), "passed": all(checks.values()),
         "failed": [k for k, v in checks.items() if not v],
         "measured": False, "items": L["count"],
         "sha_changed": sum(x["sha_changed"] for x in L["items"])}
    print(json.dumps(r, ensure_ascii=False, indent=2))
    if not r["passed"]:
        sys.exit(1)
    return r


if __name__ == "__main__":
    main()
