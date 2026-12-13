#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v40.py — 方案 A+B 双轨硬门槛校核（不达不放行）"""
from __future__ import annotations

import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import v40  # noqa: E402

LEDGER = os.path.join(ROOT, "examples/v40/geometry_ledger.json")
UV = os.path.join(ROOT, "examples/v40/uv_arc.json")
def _load(*cands):
    for c in cands:
        if os.path.exists(c):
            return json.load(open(c, encoding="utf-8"))
    raise SystemExit("缺 manifest: " + str(cands))


MAN_A = _load(os.path.join(ROOT, "out/v40/v40.manifest.json"),
              os.path.join(ROOT, "examples/v40/v40.manifest.json"))
MAN_B = _load(os.path.join(ROOT, "out/v40/v40_atlas.manifest.json"),
              os.path.join(ROOT, "examples/v40/v40_atlas.manifest.json"))
TABLE = os.path.join(ROOT, "examples/v39/全谱三视图与尺寸全表.json")


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def main() -> dict:
    L = json.load(open(LEDGER, encoding="utf-8"))
    U = json.load(open(UV, encoding="utf-8"))
    A, B = MAN_A, MAN_B
    T = json.load(open(TABLE, encoding="utf-8"))
    checks = {}

    # ---- A 侧 ----
    checks["a_counts"] = (L["caveat_total"] == 22 and
                          L["already_parted"] == 8 and
                          L["target_non_part"] == 14 and
                          L["geometric"] == 6 and L["criterion"] == 8 and
                          len(L["items"]) == 14)
    checks["a_all_resolved"] = all(x["resolved"] and x["evidence"]
                                   for x in L["items"])
    checks["a_disposition_table"] = all(
        x["disposition"] == v40.DISPOSITIONS[x["key"]][0] and
        x["action"] == v40.DISPOSITIONS[x["key"]][1]
        for x in L["items"])
    # 外壳 verts 逐点不变（单变量原则，复算而非相信落盘）
    models = v40.v39.load_models()
    fp = v40.shell_fingerprint(models)
    checks["a_shell_single_variable"] = (fp == L["shell_fingerprints"] and
                                         len(fp) == 77)
    geo = [x for x in L["items"] if x["disposition"] == "geometric"]
    checks["a_ring_closure"] = all(
        all(r[0] == r[-1] and len(r) == 49
            for r in v40.ring_vertices(
                __import__("numpy").ascontiguousarray(
                    v40.v39._V({c["key"]: c for c in models}[x["key"]]),
                    dtype="<f8"), x["action"]))
        for x in geo)
    checks["a_part_sha"] = all(
        x["geometry"]["sha256"] == _sha(json.dumps(
            v40.ring_vertices(
                __import__("numpy").ascontiguousarray(
                    v40.v39._V({c["key"]: c for c in models}[x["key"]]),
                    dtype="<f8"), x["action"]),
            separators=(",", ":")).encode())
        for x in geo)
    checks["a_triview_homologous"] = all(
        len(g["geometry"]["triview"]["front"]) ==
        len(g["geometry"]["triview"]["side"]) ==
        len(g["geometry"]["triview"]["top"]) ==
        g["geometry"]["rings"] for g in geo)
    checks["a_manifest"] = (A["track"] == "A" and
                            A["counts"]["geometric"] == 6 and
                            A["shell_fp_count"] == 77)

    # ---- B 侧 ----
    checks["b_families"] = (B["families"] == 16 and
                            len(B["pages"]) == 16 and
                            B["uv_count"] == 77 and
                            U["count"] == 77)
    fam_sizes = {r["family"] for r in T["rows"]}
    checks["b_family_names"] = set(B["pages"]) == fam_sizes
    checks["b_page_sum"] = sum(p["count"] for p in B["pages"].values()) == 77
    pages_ok = True
    for fam, p in B["pages"].items():
        fp2 = os.path.join(ROOT, p["path"])
        if not os.path.exists(fp2):
            pages_ok = False; break
        h = open(fp2, encoding="utf-8").read()
        if (_sha(h.encode()) != p["sha256"] or
                h.count("<svg ") != p["count"] or
                "<script src=" in h or "https://cdn" in h):
            pages_ok = False; break
    checks["b_pages_integrity"] = pages_ok
    idx = open(os.path.join(ROOT, "docs/families.html"),
               encoding="utf-8").read()
    checks["b_index"] = (idx.count("families/") >= 16 and
                         "UV 弧长" in idx and "<script src=" not in idx)
    uv = U["rows"]
    checks["b_uv_covers_criterion"] = all(
        x["key"] in uv for x in L["items"]
        if x["disposition"] == "criterion")
    ds = [x["delta"] for x in uv.values() if x["delta"] is not None]
    # B55：两件实测剖面轨无参数化 profile，弧长口径不适用；
    # 不放宽成「有值即可」，而是精确要求 75 适用 + 2 具名例外
    checks["b_uv_honest"] = (len(ds) == 75 and 0 < min(ds) < max(ds) < 0.5 and
                             abs(B["uv_delta_range"][1] - max(ds)) < 1e-9)
    checks["b_uv_na_declared"] = (
        sorted(U["not_applicable"]) == ["gourd", "meiping"] and
        sorted(B["uv_not_applicable"]) == ["gourd", "meiping"] and
        U["applicable"] == 75 and B["uv_applicable"] == 75 and
        "实测剖面轨" in U["declaration"])
    checks["b_manifest"] = (B["track"] == "B" and
                            B["offline"]["ok"] is True)
    # B20 纪律：A 的 6 构件必须回流到站点，不能只停在 JSON 台账
    geo_by_key = {x["key"]: x["geometry"] for x in L["items"]
                  if x["disposition"] == "geometric"}
    overlay_ok = (sorted(B["geometric_overlay"]) == sorted(geo_by_key))
    for fam, p in B["pages"].items():
        h = open(os.path.join(ROOT, p["path"]), encoding="utf-8").read()
        fam_keys = [k for k in geo_by_key
                    if any(r["key"] == k and r["family"] == fam
                           for r in T["rows"])]
        expect = 1 + sum(3 * geo_by_key[k]["rings"] for k in fam_keys)
        overlay_ok = overlay_ok and h.count("#c0392b") == expect
    checks["b_geo_overlay_reflow"] = overlay_ok
    # 站点导航
    site = open(os.path.join(ROOT, "docs/index.html"),
                encoding="utf-8").read()
    checks["site_nav"] = ('href="families.html"' in site and
                          "族谱矢量册 · 16 族" in site)

    r = {"version": "4.0", "checks": checks, "checks_n": len(checks),
         "passed": all(checks.values()),
         "failed": [k for k, v in checks.items() if not v],
         "a_geo_parts": [x["key"] for x in geo],
         "uv_delta_range": [min(ds), max(ds)]}
    print(json.dumps(r, ensure_ascii=False, indent=2))
    if not r["passed"]:
        sys.exit(1)
    return r


if __name__ == "__main__":
    main()
