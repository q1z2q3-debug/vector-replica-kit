#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v42.py — 族谱册工程化导出硬门槛（不达不放行）"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import v40_atlas   # noqa: E402


def _manifest():
    for p in (os.path.join(ROOT, "out/v42/v42.manifest.json"),
              os.path.join(ROOT, "examples/v42/v42.manifest.json")):
        if os.path.exists(p):
            return json.load(open(p, encoding="utf-8"))
    raise SystemExit("缺 v42.manifest.json")


MAN = _manifest()
EX = MAN["export"]
TABLE = os.path.join(ROOT, "examples/v39/全谱三视图与尺寸全表.json")
UV = os.path.join(ROOT, "examples/v40/uv_arc.json")
LEDGER = os.path.join(ROOT, "examples/v40/geometry_ledger.json")
INDEX = os.path.join(ROOT, "docs/engineering.html")
SITE_INDEX = os.path.join(ROOT, "docs/index.html")
FAM_INDEX = os.path.join(ROOT, "docs/families.html")


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def main() -> dict:
    T = json.load(open(TABLE, encoding="utf-8"))
    U = json.load(open(UV, encoding="utf-8"))
    L = json.load(open(LEDGER, encoding="utf-8"))
    idx = open(INDEX, encoding="utf-8").read()
    site = open(SITE_INDEX, encoding="utf-8").read()
    famidx = open(FAM_INDEX, encoding="utf-8").read()
    checks = {}

    pages = EX["pages"]
    # ---- 覆盖与数量 ----
    fams = {r["family"] for r in T["rows"]}
    checks["16_families"] = (EX["families"] == 16 and
                             set(pages) == fams and len(pages) == 16)
    checks["77_forms"] = (EX["forms"] == 77 and
                          sum(p["count"] for p in pages.values()) == 77)
    checks["manifest_counts"] = (MAN["version"] == "4.2" and
                                 EX["polylines"] ==
                                 sum(p["polylines"] for p in pages.values()))

    # ---- 每张 SVG 都是合法可分发独立文件 ----
    ok_parse, ok_sha, ok_off, ok_head, ok_poly = True, True, True, True, True
    for fam, p in pages.items():
        fp = os.path.join(ROOT, p["path"])
        if not os.path.exists(fp):
            ok_parse = ok_sha = ok_off = ok_head = ok_poly = False
            break
        b = open(fp, "rb").read()
        s = b.decode("utf-8")
        try:
            root = ET.fromstring(s)
            ok_parse &= root.tag.endswith("}svg") or root.tag == "svg"
        except Exception:
            ok_parse = False
        ok_sha &= _sha(b) == p["sha256"]
        # B61：w3.org 是 XML 命名空间，不是外链
        refs = [u for u in re.findall(r'https?://[^\s"\'<>)]+', s)
                if "www.w3.org" not in u]
        ok_off &= (not refs and "<script" not in s and "<image" not in s)
        ok_head &= s.startswith('<?xml version="1.0"') and "viewBox=" in s
        # polyline 数 = 外壳三联 + 构件叠加，且不少于该族件数×3
        ok_poly &= (s.count("<polyline") == p["polylines"] and
                    p["polylines"] >= p["count"] * 3)
    checks["svg_xml_wellformed"] = bool(ok_parse)
    checks["svg_sha_exact"] = bool(ok_sha)
    checks["svg_offline_no_ns_false_alarm"] = bool(ok_off)
    checks["svg_standalone_header"] = bool(ok_head)
    checks["svg_polylines_honest"] = bool(ok_poly)

    # ---- 口径不抹平 ----
    checks["uv_75_plus_2"] = (U["applicable"] == 75 and
                              sorted(U["not_applicable"]) ==
                              ["gourd", "meiping"] and
                              EX["uv_applicable"] == 75 and
                              sorted(EX["uv_not_applicable"]) ==
                              ["gourd", "meiping"])
    na_declared = True
    for fam, p in pages.items():
        s = open(os.path.join(ROOT, p["path"]), encoding="utf-8").read()
        for k in p["uv_na"]:
            na_declared &= ("不适用·实测剖面轨" in s or k in s)
    checks["na_marked_in_svg"] = bool(na_declared)
    checks["index_declares_no_uv_unify"] = ("不宣称 UV 已统一" in idx and
                                            "不适用" in idx and
                                            "独立 .svg" in idx)
    checks["delta_range_recorded"] = ("%.5f" % min(
        v["delta"] for v in U["rows"].values()
        if v["delta"] is not None)) in idx

    # ---- 构件环叠加延续（B56 / B20） ----
    geo = {x["key"]: x["geometry"] for x in L["items"]
           if x["disposition"] == "geometric"}
    checks["geo_overlay_6"] = (sorted(EX["geometric_overlay"]) ==
                               sorted(geo) and
                               sum(p["geo"] for p in pages.values()) == 6)
    # 叠加层与外壳共用同一 fit：含赭色的族，其 polyline 数必须严格 >
    # 该族件数×3（仅外壳时的基准）
    # 逐族精确预算：基础 = 轮廓 + 代表环 + 构件环
    exact = True
    for fam, p in pages.items():
        rs = [r for r in T["rows"] if r["family"] == fam]
        base = 0
        for r in rs:
            tv = r["triview"]
            base += 1 + 1                      # 正视 / 侧视 轮廓
            base += len(tv["front"]["rings"]) + len(tv["side"]["rings"])
            base += len(tv["top"]["rings"])
            if r["key"] in geo:
                pl = geo[r["key"]]["triview"]
                base += len(pl["front"]) + len(pl["side"]) + len(pl["top"])
        exact &= base == p["polylines"]
    checks["polyline_budget_exact"] = bool(exact)
    checks["b56_same_fit"] = "atlas._fit" in open(
        os.path.join(ROOT, "src/v42_export.py"), encoding="utf-8").read()

    # ---- 站点接入 ----
    checks["site_nav"] = ('href="engineering.html"' in site and
                          "族谱工程图 · 16 族 SVG" in site and
                          "v4.2：族谱册工程化导出" in site)
    checks["family_index_nav"] = 'href="engineering.html"' in famidx
    checks["index_links_16"] = idx.count("engineering/") >= 16
    link_ok = True
    for fam, p in pages.items():
        link_ok &= ('href="engineering/%s"' % p["href"]) in idx
    checks["index_links_exact"] = bool(link_ok)
    checks["index_offline"] = ("<script src=" not in idx and
                               "https://cdn" not in idx)
    checks["declaration"] = ("独立矢量文件" in EX["declaration"] and
                             "不抹平" in EX["declaration"])

    r = {"version": "4.2", "checks": checks, "checks_n": len(checks),
         "passed": all(checks.values()),
         "failed": [k for k, v in checks.items() if not v],
         "families": EX["families"], "forms": EX["forms"],
         "polylines": EX["polylines"],
         "svg_bytes": sum(p["bytes"] for p in pages.values())}
    print(json.dumps(r, ensure_ascii=False, indent=2))
    if not r["passed"]:
        sys.exit(1)
    return r


if __name__ == "__main__":
    main()
