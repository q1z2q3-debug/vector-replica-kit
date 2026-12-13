#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v41.py — 方案 A 第十三次派生硬门槛（不达不放行）"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "third_party"))
import v40                             # noqa: E402


def _manifest():
    for p in (os.path.join(ROOT, "out/v41/v41.manifest.json"),
              os.path.join(ROOT, "examples/v41/v41.manifest.json")):
        if os.path.exists(p):
            return json.load(open(p, encoding="utf-8"))
    raise SystemExit("缺 v41.manifest.json")


MAN = _manifest()
PAGE = os.path.join(ROOT, MAN["main_page"]["path"])
P39 = os.path.join(ROOT, "out/v39/继续_全谱三视图_拓扑线框可旋转3D.html")
LEDGER = os.path.join(ROOT, "examples/v40/geometry_ledger.json")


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
    L = json.load(open(LEDGER, encoding="utf-8"))
    D, h = _data(PAGE)
    D39, h39 = _data(P39)
    import numpy as np
    checks = {}

    # ---- 几何台账一致性 ----
    geo = {x["key"]: x["geometry"] for x in L["items"]
           if x["disposition"] == "geometric"}
    ringed = [c for c in D["cases"] if c.get("ring_edges")]
    checks["six_rings"] = (len(geo) == 6 and len(ringed) == 6 and
                          sorted(c["key"] for c in ringed) == sorted(geo))
    checks["manifest_keys"] = (sorted(MAN["geometry"]["keys"]) ==
                               sorted(geo) and
                               MAN["geometry"]["count"] == 6)

    # 环边与台账 sha256 逐项复算（转成 rings 再比）
    rings_ok, edge_ok = True, True
    models = {c["key"]: c for c in v40.v39.load_models()}
    for c in ringed:
        g = geo[c["key"]]
        V = np.ascontiguousarray(v40.v39._V(models[c["key"]]), dtype="<f8")
        action = next(x for x in L["items"]
                      if x["key"] == c["key"])["action"]
        rings = v40.ring_vertices(V, action)
        rings_ok &= _sha(rings) == g["sha256"]
        expect = []
        for ring in rings:
            for a, b in zip(ring[:-1], ring[1:]):
                expect += list(a) + list(b)
        edge_ok &= (c["ring_edges"] == expect and
                    len(c["ring_edges"]) % 6 == 0 and
                    c["ring_kind"] == g["part"])
    checks["ring_sha_recomputed"] = bool(rings_ok)
    checks["ring_edges_exact"] = bool(edge_ok)

    # ---- 单变量：77 件外壳 verts 与 v3.9 逐点一致 ----
    old = {c["key"]: c for c in D39["cases"]}
    same = len(D["cases"]) == len(D39["cases"]) == 77 and all(
        c["verts"] == old[c["key"]]["verts"] for c in D["cases"])
    checks["shell_77_single_variable"] = same
    fp = {c["key"]: _sha(np.ascontiguousarray(
        v40.v39._V(c), dtype="<f8").tobytes()) for c in D["cases"]}
    checks["shell_fp_vs_ledger"] = (fp == L["shell_fingerprints"] and
                                    len(fp) == 77)

    # ---- 模板派生完整性（第十三次） ----
    checks["state_rings"] = "rings:true" in h
    checks["color_ring"] = "ring:0xc0392b" in h
    # B59：第十三次派生首版把 renderer/scene/camera 从声明行弄丢了，
    # 页面 initGL 直接抛 ReferenceError —— 校核器自身也必须能抓到这类
    # 「静态字符串命中但语义崩坏」的缺陷。
    checks["decl_ringobj"] = ("let renderer,scene,camera,gridObj,boneObj,"
                              "innerObj,tubeObj,ringObj,meshObj" in h)
    checks["clear3d_recycle"] = ("tubeObj,ringObj,meshObj,glazeObj,bandsObj]"
                                ".forEach" in h and
                                "=ringObj=meshObj" in h)
    checks["refresh3d_overlay"] = ("if(S.rings&&cur.ring_edges)" in h and
                                   "COL.ring,.95,cur.ring_edges" in h)
    checks["flat_overlay"] = ('seg(e,S.red?"#d12f2a":"#c0392b",1.15,.95)' in h)
    checks["toggle_and_key"] = ('tog("rings","rings")' in h and
                                'id="rings"' in h and
                                '#rings").click()' in h)
    checks["mode_19"] = ('data-mode="rings">⑲ 构件环' in h and
                         'function drawRingCatalog' in h and
                         'setMode("rings")' in h)
    checks["catalog_data"] = (D["geom_rings"]["count"] == 6 and
                              sorted(D["geom_rings"]["items"]) ==
                              sorted(geo))
    checks["no_v39_only_text"] = ("v4.1 · A：" in h and
                                  "第十三次强校验派生" in h)

    # ---- 零外链 ----
    import wire3d
    off = wire3d.offline_check(h)
    checks["offline"] = bool(off["ok"]) and MAN["main_page"]["offline"]["ok"]
    checks["manifest_decl"] = (MAN["version"] == "4.1" and
                               MAN["geometry"]["shell_single_variable"] and
                               MAN["geometry"]["shell_fp_count"] == 77)

    r = {"version": "4.1", "checks": checks, "checks_n": len(checks),
         "passed": all(checks.values()),
         "failed": [k for k, v in checks.items() if not v],
         "ringed": [c["key"] for c in ringed],
         "page_bytes": os.path.getsize(PAGE),
         "vs_v39_delta_bytes": os.path.getsize(PAGE) - os.path.getsize(P39)}
    print(json.dumps(r, ensure_ascii=False, indent=2))
    if not r["passed"]:
        sys.exit(1)
    return r


if __name__ == "__main__":
    main()
