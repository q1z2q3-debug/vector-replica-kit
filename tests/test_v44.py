#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.4「A」：尺寸体系回流主 3D 页 / 第十四次派生 / 打印版逐族实开。"""
import json
import os
import re
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import verify_v44          # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestDimensionReflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.D, cls.h = verify_v44._data(verify_v44.PAGE)
        cls.M = verify_v44.MAN

    def test_gate_passed(self):
        r = verify_v44.main()
        self.assertTrue(r["passed"], r["failed"])
        self.assertEqual(r["checks_n"], 18)

    def test_dims_77_exact(self):
        rows = self.D["dims"]["rows"]
        src = j("examples/v43/dims_ledger.json")["rows"]
        self.assertEqual(len(rows), 77)
        self.assertEqual(self.D["dims"]["ticks_total"], 825)
        self.assertEqual(sorted(self.D["dims"]["na_keys"]),
                         ["gourd", "meiping"])
        for k, d in src.items():
            self.assertEqual(rows[k]["diam"], d["diam"])
            self.assertEqual(rows[k]["H_model"], d["H_model"])
            self.assertEqual(rows[k]["ticks"], d["ticks"])

    def test_single_variable(self):
        D39, _ = verify_v44._data(verify_v44.P39)
        old = {c["key"]: c for c in D39["cases"]}
        for c in self.D["cases"]:
            self.assertEqual(c["verts"], old[c["key"]]["verts"])
        L = j("examples/v43/anchors_ledger.json")
        a = {x["key"]: x["ring_edges"] for x in L["items"]}
        for c in self.D["cases"]:
            if c["key"] in a:
                self.assertEqual(c["ring_edges"], a[c["key"]])
        self.assertTrue(self.M["single_variable"]["shell_verts"])

    def test_fourteenth_derivation(self):
        h = self.h
        self.assertIn('data-mode="dims">⑳ 尺寸体系', h)
        self.assertIn("function drawDims", h)
        self.assertIn('else if(k==="v"||k==="V")setMode("dims")', h)
        self.assertIn("第十四次强校验派生", h)
        self.assertIn("let renderer,scene,camera,gridObj,boneObj,"
                      "innerObj,tubeObj,ringObj,meshObj", h)

    def test_browser_report(self):
        r = j("out/v44/v44_browser_report.json")
        self.assertTrue(r["passed"], r["failed"])
        self.assertEqual(len(r["detail"]["print"]["svgs"]), 16)
        self.assertTrue(all(x["pdf_header"] == "%PDF"
                            for x in r["detail"]["print"]["svgs"]))
        self.assertGreater(r["detail"]["mode20"]["painted"], 3000)

    def test_offline_and_small_delta(self):
        import wire3d
        self.assertTrue(wire3d.offline_check(self.h)["ok"])
        self.assertLess(os.path.getsize(verify_v44.PAGE) -
                        os.path.getsize(verify_v44.P43), 120000)


if __name__ == "__main__":
    unittest.main()
