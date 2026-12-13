#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v43b.py — B 轨：尺寸体系深化 / 弧长不等距刻度 / 打印版闸门。"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import v43b_dims as d43     # noqa: E402

def _m(*cands):
    for c in cands:
        if os.path.exists(c):
            return json.load(open(c, encoding="utf-8"))
    raise SystemExit("缺 manifest: " + str(cands))


DIMS = os.path.join(ROOT, "examples/v43/dims_ledger.json")
PRINT = os.path.join(ROOT, "docs/engineering_dims.html")
IDX = os.path.join(ROOT, "docs/engineering.html")
PORTAL = os.path.join(ROOT, "docs/index.html")
EXMAN = os.path.join(ROOT, "examples/v42/export_manifest.json")
MAN = _m(os.path.join(ROOT, "out/v43/v43b.manifest.json"),
         os.path.join(ROOT, "examples/v43/v43b.manifest.json"))
TABLE = os.path.join(ROOT, "examples/v39/全谱三视图与尺寸全表.json")


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def main() -> dict:
    D = json.load(open(DIMS, encoding="utf-8"))
    M = MAN
    EX = json.load(open(EXMAN, encoding="utf-8"))
    T = {r["key"]: r for r in
         json.load(open(TABLE, encoding="utf-8"))["rows"]}
    pr = open(PRINT, encoding="utf-8").read()
    idx = open(IDX, encoding="utf-8").read()
    portal = open(PORTAL, encoding="utf-8").read()
    checks, rows = {}, D["rows"]

    # ---- 1. 尺寸台账与全表口径一致 ----
    checks["dims_77"] = (D["count"] == 77 and len(rows) == 77 and
                         M["count"] == 77)
    checks["na_exactly_2"] = (sorted(D["na_keys"]) ==
                              ["gourd", "meiping"] and
                              sorted(M["na_keys"]) == ["gourd", "meiping"] and
                              sum(1 for x in rows.values() if x["na"]) == 2)
    consistent = True
    for k, r in T.items():
        d = rows[k]
        consistent &= (abs(d["rmax"] - r["rmax"]) < 1e-6 and
                       abs(d["diam"] - 2 * r["rmax"]) < 1e-6 and
                       d["h_px"] == r["h_px"] and
                       abs(d["H_model"] -
                           2 * math.pi * r["rmax"] / r["unwrap_ratio"]) < 1e-3)
    checks["dims_match_table"] = bool(consistent)

    # ---- 2. 弧长刻度不等距（非等行距）、单调、0..1 ----
    mono, nonuniform, tickcount = True, False, 0
    for k, d in rows.items():
        if d["na"]:
            mono &= (d["ticks"] == [] and d["v_arc_full"] is None and
                     d["arc_len"] is None and "不适用" in d["na_reason"])
            continue
        t = d["ticks"]
        mono &= (len(t) == 11 and t[0] == 0 and abs(t[-1] - 1) < 1e-4 and
                 all(t[i] <= t[i + 1] for i in range(10)))
        diffs = [t[i + 1] - t[i] for i in range(10)]
        if max(diffs) - min(diffs) > 0.01:
            nonuniform = True
        tickcount += len(t)
    checks["ticks_monotonic_full"] = bool(mono)
    checks["ticks_not_equidistant"] = bool(nonuniform)
    checks["ticks_total"] = (tickcount == 825 == D["ticks_total"] ==
                             M["ticks_total"])

    # ---- 3. 16 张 SVG 尺寸带精确预算（不新增 polyline）----
    budget, text_ok, na_ok, shas, xml_ok, off = True, True, True, True, True, True
    for fam, p in EX["pages"].items():
        fp = os.path.join(ROOT, p["path"])
        b = open(fp, "rb").read(); s = b.decode("utf-8")
        try:
            ET.fromstring(s)
        except Exception:
            xml_ok = False
        shas &= _sha(b) == p["sha256"]
        refs = [u for u in re.findall(r'https?://[^\s"\'<>)]+', s)
                if "www.w3.org" not in u]
        off &= not refs and "<script" not in s
        # 精确取每个 class="dims" 分组
        groups = re.findall(r'<g class="dims".*?</g>', s, re.S)
        budget &= len(groups) == p["count"]
        for g in groups:
            lines = g.count("<line")
            rects = g.count("<rect")
            # 非 na：1+4+1+2+1+11=20 lines；na：9 lines + 1 rect
            budget &= ((lines == 20 and rects == 0) or
                       (lines == 9 and rects == 1))
            text_ok &= g.count("<text") == 4
        # 逐件数值与口径文字
        fam_rows = [r for r in T.values() if r["family"] == fam]
        for r in fam_rows:
            d = rows[r["key"]]
            text_ok &= ("%.2f" % d["diam"] in s and
                        "%.2f" % d["H_model"] in s and
                        "%spx" % d["h_px"] in s)
            if d["na"]:
                na_ok &= "弧长刻度不适用" in s
            else:
                na_ok &= "非等行距" in s
        budget &= s.count("<polyline") == p["polylines"]
    checks["svg_xml_and_sha"] = bool(xml_ok and shas)
    checks["svg_offline"] = bool(off)
    checks["dim_band_exact_budget"] = bool(budget)
    checks["dim_text_exact"] = bool(text_ok)
    checks["na_no_faked_ticks"] = bool(na_ok)
    checks["polyline_budget_unchanged"] = (EX["polylines"] == 815 ==
                                           M["polylines"])

    # ---- 4. 打印版索引与导航 ----
    checks["print_index_16"] = (pr.count("engineering/") >= 16 and
                                "@media print" in pr and
                                "100% 缩放" in pr and
                                "1 SVG = 1 族" in pr and
                                "不等距" in pr and
                                "不适用" in pr and
                                "不宣称 UV 已统一" in pr)
    # B67：打印索引页**自身**不该链自己，首版断言把它算进去了（尺子错）
    checks["print_nav"] = ('href="engineering.html"' in pr and
                           'href="engineering_dims.html"' in idx and
                           'href="engineering_dims.html"' in portal)
    checks["index_dims_decl"] = ("v4.3 尺寸体系深化" in idx and
                                 "不跨件等比" in idx and
                                 "不等距" in idx)
    checks["portal_v43"] = "v4.3：AB 双轨独立落地" in portal
    checks["declaration"] = ("不宣称 UV 已统一" in D["declaration"] and
                             "不改几何" in D["declaration"] and
                             "不伪造" in D["declaration"])

    r = {"version": "4.3", "track": "B", "checks": checks,
         "checks_n": len(checks), "passed": all(checks.values()),
         "failed": [k for k, v in checks.items() if not v],
         "count": D["count"], "ticks_total": D["ticks_total"],
         "svg_count": EX["families"], "polylines": EX["polylines"]}
    print(json.dumps(r, ensure_ascii=False, indent=2))
    if not r["passed"]:
        sys.exit(1)
    return r


if __name__ == "__main__":
    main()
