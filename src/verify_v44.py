#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v44.py — A 尺寸体系回流主 3D 页硬门槛（不达不放行）"""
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
    for c in cands:
        if os.path.exists(c):
            return json.load(open(c, encoding="utf-8"))
    raise SystemExit("缺 manifest: " + str(cands))


MAN = _m(os.path.join(ROOT, "out/v44/v44.manifest.json"),
         os.path.join(ROOT, "examples/v44/v44.manifest.json"))
PAGE = os.path.join(ROOT, MAN["main_page"]["path"])
P39 = os.path.join(ROOT, "out/v39/继续_全谱三视图_拓扑线框可旋转3D.html")
P43 = os.path.join(ROOT, "out/v43/继续_构件环上主3D页_拓扑线框可旋转.html")
DIMS = os.path.join(ROOT, "examples/v43/dims_ledger.json")
LED43 = os.path.join(ROOT, "examples/v43/anchors_ledger.json")
EXMAN = os.path.join(ROOT, "examples/v42/export_manifest.json")


def _data(p):
    h = open(p, encoding="utf-8").read()
    m = re.search(r"const DATA=(\{.*?\});\n", h, re.S)
    if not m:
        raise SystemExit("DATA 提取失败: " + p)
    return json.loads(m.group(1)), h


def _sha(b) -> str:
    return hashlib.sha256(
        b if isinstance(b, bytes) else
        json.dumps(b, separators=(",", ":")).encode()).hexdigest()


def main() -> dict:
    D, h = _data(PAGE)
    D39, _ = _data(P39)
    D43, h43 = _data(P43)
    dims = json.load(open(DIMS, encoding="utf-8"))
    L43 = json.load(open(LED43, encoding="utf-8"))
    EX = json.load(open(EXMAN, encoding="utf-8"))
    anchors = {x["key"]: x["ring_edges"] for x in L43["items"]}
    checks = {}

    # ---- 1. 尺寸台账回流完整、逐件一致 ----
    rows = D["dims"]["rows"]
    checks["dims_77"] = (D["dims"]["count"] == 77 and len(rows) == 77 and
                         MAN["dims"]["count"] == 77)
    checks["dims_ticks_fams"] = (
        D["dims"]["ticks_total"] == 825 == MAN["dims"]["ticks_total"] and
        sorted(D["dims"]["na_keys"]) == ["gourd", "meiping"] and
        len(D["dims"]["families"]) == 16 and
        MAN["dims"]["cases_with_ticks"] == 75)
    exact = True
    for k, d in dims["rows"].items():
        r = rows[k]
        exact &= (r["diam"] == d["diam"] and r["H_model"] == d["H_model"] and
                  r["h_px"] == d["h_px"] and r["ticks"] == d["ticks"] and
                  r["na"] == d["na"] and r["arc_len"] == d["arc_len"] and
                  r["family"] == d["family"])
    checks["dims_row_exact"] = bool(exact)
    checks["dims_criterion"] = ("按该件自身极值归一" in
                                json.dumps(D["dims"]["criterion"],
                                           ensure_ascii=False) and
                                "不等距" in D["dims"]["declaration"])

    # ---- 2. 单变量：77 件外壳 verts + 6 件构件环 ----
    old = {c["key"]: c for c in D39["cases"]}
    checks["shell_77_single_variable"] = (
        len(D["cases"]) == 77 and
        all(c["verts"] == old[c["key"]]["verts"] for c in D["cases"]) and
        all(c["verts"] == d["verts"] for c, d in
            zip(D["cases"], D43["cases"])))
    fp = {c["key"]: _sha(np.ascontiguousarray(
        v40.v39._V(c), dtype="<f8").tobytes()) for c in D["cases"]}
    checks["shell_fp_vs_ledger"] = (fp == L43["shell_fingerprints"] and
                                    len(fp) == 77)
    checks["anchored_rings_6"] = (
        len(anchors) == 6 and
        all(next(c for c in D["cases"] if c["key"] == k)["ring_edges"] == e
            for k, e in anchors.items()))

    # ---- 3. 第十四次派生完整性（B59 语义断言延续）----
    checks["decl_semantic"] = ("let renderer,scene,camera,gridObj,boneObj,"
                               "innerObj,tubeObj,ringObj,meshObj" in h and
                               "rings:true" in h)
    checks["mode_20"] = ('data-mode="dims">⑳ 尺寸体系' in h and
                         'function drawDims' in h and
                         'setMode("dims")' in h and
                         'S.mode==="dims")drawDims' in h)
    checks["key_v"] = ('else if(k==="v"||k==="V")setMode("dims")' in h and
                       "/ V 切档" in h)
    checks["drawdims_geometry"] = (
        "D.rows[cur.key]" in h and
        "d.diam.toFixed(2)" in h and
        "d.H_model.toFixed(2)" in h and
        "d.ticks.forEach" in h and
        "弧长刻度不适用" in h and
        "Object.keys(D.families).sort()" in h)
    checks["no_equidistant_claim"] = ("非等行距" in h and
                                      "不跨件等比" in h and
                                      "不宣称 UV 已统一" in h)
    checks["version_text"] = ("v4.4 · A：尺寸体系回流主 3D 页" in h and
                              "第十四次强校验派生" in h and
                              "⑳ 尺寸体系档" in h)

    # ---- 4. 零外链 ----
    import wire3d
    off = wire3d.offline_check(h)
    checks["offline"] = bool(off["ok"]) and MAN["main_page"]["offline"]["ok"]
    checks["page_bytes"] = (MAN["main_page"]["bytes"] ==
                            os.path.getsize(PAGE))
    checks["small_delta"] = (os.path.getsize(PAGE) -
                             os.path.getsize(P43)) < 120000

    # ---- 5. 打印版与下游产物未破 ----
    checks["svg_sha_unchanged"] = all(
        _sha(open(os.path.join(ROOT, p["path"]), "rb").read()) ==
        p["sha256"] for p in EX["pages"].values())
    checks["manifest_decl"] = (MAN["version"] == "4.4" and
                               MAN["single_variable"]["shell_verts"] and
                               MAN["single_variable"]["anchored_rings"] and
                               MAN["single_variable"]["ring_count"] == 6 and
                               "不宣称审美提升" in MAN["declaration"])

    r = {"version": "4.4", "checks": checks, "checks_n": len(checks),
         "passed": all(checks.values()),
         "failed": [k for k, v in checks.items() if not v],
         "dims": MAN["dims"], "page_bytes": os.path.getsize(PAGE),
         "vs_v43_delta_bytes": os.path.getsize(PAGE) - os.path.getsize(P43)}
    print(json.dumps(r, ensure_ascii=False, indent=2))
    if not r["passed"]:
        sys.exit(1)
    return r


if __name__ == "__main__":
    main()
