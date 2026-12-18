#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 69 轮：五棱流口杯——5 顶点 / R÷a / 相位场 / 流口不新增顶点。"""
import json
import math
import os
import sys
import unittest
import xml.etree.ElementTree as ET

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d  # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestFacetPitcher(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.K = j("examples/v70/kernel.json")
        cls.C = j("examples/v70/case.json")
        cls.M = j("examples/v70/manifest.json")
        cls.B = j("examples/v70/browser_check.json")
        with open(os.path.join(ROOT, "docs/facet_pitcher.html"),
                  encoding="utf-8") as f:
            cls.H = f.read()

    def test_claim_and_boundary(self):
        self.assertEqual(self.M["kind"], "facet_pitcher_reading")
        self.assertIn("不是新拓扑", self.M["reading"]["facets"])
        self.assertIn("不焊接面", self.M["reading"]["junction"])
        self.assertIn("只证象不立规", self.M["reading"]["judge"])
        self.assertIn("不并入 130 registry", self.M["declaration"])

    def test_five_vertices_stable(self):
        m = self.C["measure"]
        self.assertEqual(m["facet_stability"], [5, 5, 5, 5])
        self.assertEqual(len(m["poly_outer"]), 5)
        self.assertEqual(len(m["poly_inner"]), 5)
        self.assertIn("5 顶点", m["judge"])
        self.assertGreaterEqual(len(m["spout_extra_vertex"]), 1)

    def test_R_over_a_matches_formula(self):
        """图纸外接/内切半径比 = 内核 facets 弧长补偿公式。"""
        m, k = self.C["measure"], self.K
        f = 1 / math.cos(math.pi / 5)
        self.assertAlmostEqual(m["formula_R_over_a"], f, places=5)
        self.assertAlmostEqual(k["formula_R_over_a"], f, places=5)
        self.assertLess(m["outer_rel_err"], 0.005)
        self.assertLess(abs(m["inner_R_over_a"] - f) / f, 0.005)
        # B180：相位半径含剖面 taper，不能拿裸 cos(π/5) 比（尺子错）
        self.assertAlmostEqual(k["phase_radius_min"],
                               math.cos(math.pi / 5) *
                               (1 - k["taper"] / 2), places=2)
        self.assertAlmostEqual(k["phase_radius_max"],
                               1 + k["taper"] / 2, places=2)

    def test_kernel_existing_criteria_only(self):
        k = self.K
        self.assertEqual(k["facets"], 5)
        self.assertEqual(k["seg"] % 5, 0)
        self.assertEqual(k["rows_n"], 30)
        self.assertTrue(k["closure"]["closed"])
        self.assertGreaterEqual(k["closure"]["seam_ratio"], 0.68)
        self.assertLessEqual(k["closure"]["seam_ratio"], 1.21)
        self.assertAlmostEqual(k["unwrap_ratio"],
                               2 * math.pi * max(r for _, r in k["rows"]),
                               places=3)
        self.assertIn("不新造几何阈值", k["criteria"])
        self.assertIn("局部相位扰动", k["spout"]["kind"])

    def test_revolve_recompute_and_no_new_vertices(self):
        k = self.K
        rows = [(float(v), float(r)) for v, r in k["rows"]]
        V = wire3d.revolve_vertices(rows, k["seg"], facets=5)
        self.assertEqual(V.shape, (30, k["seg"], 3))
        self.assertEqual(V.size, self.C["verts_n_per_mode"] * 3)
        # 三档顶点数一致
        self.assertEqual(len(set(self.C["verts_sha256"].values())), 3)
        self.assertTrue(self.C["no_new_vertices"])
        self.assertTrue(self.C["no_shared_edges"])
        self.assertEqual(self.C["modes"], ["plain", "spout", "full"])

    def test_browser_check_real(self):
        b = self.B
        self.assertTrue(b["passed"])
        c = b["checks"]
        self.assertTrue(c["four_images_decoded"])
        self.assertTrue(c["overlay_svg_decoded"])
        self.assertEqual(c["scrollWidth"], 390)
        self.assertGreater(c["spout_pixel_diff"], 0)
        self.assertGreater(c["full_pixel_diff"], 0)
        self.assertGreater(c["drag_pixel_diff"], 0)
        self.assertEqual(c["console_errors"], [])

    def test_page_and_overlay(self):
        with open(os.path.join(ROOT, "docs/facet_pitcher_overlay.svg"),
                  encoding="utf-8") as f:
            ET.fromstring(f.read())
        for s in ("五棱流口杯：一套相位场，四张图", "三维立体模型",
                  "同轴对账", "机器读数", "口径边界",
                  "data:image/png;base64,", "data:image/jpeg;base64,",
                  "data:image/svg+xml;base64,", "1.2365", "1.236068",
                  "棱器与圆器是同一线阵两个相位"):
            self.assertIn(s, self.H)
        self.assertTrue(wire3d.offline_check(self.H)["ok"])
        self.assertEqual(self.C["page"]["bytes"], len(self.H.encode()))

    def test_four_frozen_sources(self):
        s = self.M["sources"]
        self.assertEqual(len(s), 4)
        self.assertEqual({x["key"] for x in s},
                         {"vessel", "triview", "linework", "top"})
        for x in s:
            self.assertTrue(os.path.isfile(os.path.join(ROOT, x["frozen"])))
            self.assertEqual(len(x["sha256"]), 64)

    def test_no_geometry_change(self):
        r = j("examples/v47/forms/registry_v47.json")
        self.assertEqual(len(r["cases"]), 130)
        self.assertTrue(self.C["geometry_unchanged"])
        self.assertTrue(self.C["registry_130_untouched"])


if __name__ == "__main__":
    unittest.main()
