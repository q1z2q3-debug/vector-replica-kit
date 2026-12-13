#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.2「继续 A」：族谱册工程化导出 / 16 张独立 SVG / 口径另立。"""
import hashlib
import json
import os
import sys
import unittest
import xml.etree.ElementTree as ET

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import verify_v42        # noqa: E402
import v42_export        # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestVectorExport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.E = verify_v42.EX
        cls.T = j("examples/v39/全谱三视图与尺寸全表.json")
        cls.U = j("examples/v40/uv_arc.json")

    def test_gate_passed(self):
        r = verify_v42.main()
        self.assertTrue(r["passed"], r["failed"])
        self.assertEqual(r["checks_n"], 21)

    def test_16_svg_77_forms(self):
        self.assertEqual(self.E["families"], 16)
        self.assertEqual(self.E["forms"], 77)
        self.assertEqual(sum(p["count"] for p in self.E["pages"].values()), 77)

    def test_each_svg_wellformed_and_sha(self):
        for fam, p in self.E["pages"].items():
            fp = os.path.join(ROOT, p["path"])
            b = open(fp, "rb").read()
            s = b.decode("utf-8")
            root = ET.fromstring(s)
            self.assertTrue(root.tag.endswith("}svg"))
            self.assertEqual(hashlib.sha256(b).hexdigest(), p["sha256"])
            self.assertTrue(s.startswith('<?xml version="1.0"'))
            self.assertIn("viewBox=", s)
            self.assertEqual(s.count("<polyline"), p["polylines"])

    def test_no_real_external_refs(self):
        import re
        for fam, p in self.E["pages"].items():
            s = open(os.path.join(ROOT, p["path"]), encoding="utf-8").read()
            refs = [u for u in re.findall(r'https?://[^\s"\'<>)]+', s)
                    if "www.w3.org" not in u]
            self.assertEqual(refs, [], fam)
            self.assertNotIn("<script", s)

    def test_uv_na_not_faked(self):
        self.assertEqual(sorted(self.E["uv_not_applicable"]),
                         ["gourd", "meiping"])
        self.assertEqual(self.E["uv_applicable"], 75)
        for fam, p in self.E["pages"].items():
            s = open(os.path.join(ROOT, p["path"]), encoding="utf-8").read()
            for k in p["uv_na"]:
                self.assertIn("不适用", s)

    def test_polyline_budget_exact(self):
        L = j("examples/v40/geometry_ledger.json")
        geo = {x["key"]: x["geometry"] for x in L["items"]
               if x["disposition"] == "geometric"}
        for fam, p in self.E["pages"].items():
            base = 0
            for r in self.T["rows"]:
                if r["family"] != fam:
                    continue
                tv = r["triview"]
                base += 2 + len(tv["front"]["rings"]) + \
                    len(tv["side"]["rings"]) + len(tv["top"]["rings"])
                if r["key"] in geo:
                    pl = geo[r["key"]]["triview"]
                    base += len(pl["front"]) + len(pl["side"]) + len(pl["top"])
            self.assertEqual(base, p["polylines"], fam)

    def test_index_links_and_declaration(self):
        s = open(os.path.join(ROOT, "docs/engineering.html"), encoding="utf-8").read()
        for fam, p in self.E["pages"].items():
            self.assertIn('href="engineering/%s"' % p["href"], s)
        self.assertIn("不宣称 UV 已统一", s)
        self.assertIn("独立 .svg", s)
        site = open(os.path.join(ROOT, "docs/index.html"), encoding="utf-8").read()
        self.assertIn('href="engineering.html"', site)


if __name__ == "__main__":
    unittest.main()
