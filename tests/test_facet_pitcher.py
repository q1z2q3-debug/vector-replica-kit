#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 71 轮升级：五棱流口杯——5 顶点 / R÷a / 等比例剖面 / 三档重算。"""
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
        cls.K = j("examples/v72/kernel.json")
        cls.C = j("examples/v72/case.json")
        cls.M = j("examples/v72/manifest.json")
        cls.B = j("examples/v72/browser_check.json")
        with open(os.path.join(ROOT, "docs/facet_pitcher.html"),
                  encoding="utf-8") as f:
            cls.H = f.read()

    def test_claim_and_boundary(self):
        self.assertEqual(self.M["kind"], "facet_pitcher_reading")
        self.assertEqual(self.M["version"], "7.1")
        self.assertIn("第 71 轮升级", self.M["track"])
        self.assertIn("不是新拓扑", self.M["reading"]["facets"])
        self.assertIn("不焊接面", self.M["reading"]["junction"])
        self.assertIn("只证象不立规", self.M["reading"]["judge"])
        self.assertIn("不并入 130 registry", self.M["declaration"])
        self.assertTrue(self.M["upgrade"]["three_modes_recomputed"])
        self.assertTrue(self.M["upgrade"]["profile_double_state"])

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
        # B188：v7.1 剖面改为「图纸读数反推的线性 r_top→r_bot」，
        # 归一化基准是 r_top，所以相位半径上界≈1、下界≈cos(π/5)·(1−taper_full)；
        # 旧 v7.0 的 (1±taper/2) 口径不再适用（尺子错，不是图错）。
        self.assertAlmostEqual(k["phase_radius_min"],
                               math.cos(math.pi / 5) *
                               (1 - k["taper_full"]), delta=0.002)
        self.assertAlmostEqual(k["phase_radius_max"], 1.0, delta=0.002)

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
        self.assertIn("不放宽", k["criteria"])
        self.assertIn("局部相位扰动", k["spout"]["kind"])
        self.assertEqual(k["profile_ref"], "examples/v71/kernel.json")
        self.assertAlmostEqual(k["H_over_wtop"], 1.0912, delta=0.001)
        self.assertAlmostEqual(k["w_ratio"], 0.7893, delta=0.001)
        self.assertGreater(k["r_top_over_H"], k["r_bot_over_H"])

    def test_revolve_recompute_and_no_new_vertices(self):
        k = self.K
        rows = [(float(v), float(r)) for v, r in k["rows"]]
        V = wire3d.revolve_vertices(rows, k["seg"], facets=5)
        self.assertEqual(V.shape, (30, k["seg"], 3))
        self.assertEqual(V.size, self.C["verts_n_per_mode"] * 3)
        # 两态 × 三档：顶点数一致、共 6 组 sha
        sh = self.C["verts_sha256"]
        self.assertEqual(set(sh.keys()), {"old", "new"})
        for p in sh:
            self.assertEqual(set(sh[p].keys()),
                             {"plain", "spout", "inner"})
        self.assertEqual(len({x for d in sh.values()
                              for x in d.values()}), 6)
        self.assertEqual(self.C["verts_n_per_mode"], 1800)
        self.assertTrue(self.C["no_new_vertices"])
        self.assertTrue(self.C["no_shared_edges"])
        self.assertEqual(self.C["modes"], ["plain", "spout", "full"])
        self.assertEqual(self.C["profiles"], ["old", "new"])
        self.assertTrue(self.C["criteria_not_relaxed"])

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
        self.assertTrue(c["supersedes_notice"])
        self.assertTrue(c["upgrade_numbers"])
        self.assertGreater(c["profile_switch_pixel_diff"], 0)
        self.assertGreater(c["profile_restore_pixel_diff"], 0)
        self.assertTrue(c["key_w_switches_mode"])
        self.assertTrue(c["key_0_switches_profile"])
        self.assertEqual(c["console_errors"], [])

    def test_page_and_overlay(self):
        with open(os.path.join(ROOT, "docs/facet_pitcher_overlay.svg"),
                  encoding="utf-8") as f:
            ET.fromstring(f.read())
        for s in ("五棱流口杯：一套相位场，四张图", "三维立体模型",
                  "同轴对账", "机器读数", "口径边界",
                  "data:image/png;base64,", "data:image/jpeg;base64,",
                  "data:image/svg+xml;base64,", "1.2365", "1.236068",
                  "棱器与圆器是同一线阵两个相位",
                  "口径变更", "facet_pitcher_v70.html",
                  "0.4818", "0.3802", "1.0912"):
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
        u = self.C["upgrade"]
        self.assertEqual(u["round"], 71)
        for key in ("supersedes", "old_kernel", "old_generator",
                    "old_overlay"):
            self.assertTrue(os.path.isfile(os.path.join(ROOT, u[key])), key)
        self.assertIn("只换逐行半径读数", u["single_variable"])
        # 旧 kernel 仍是 v7.0 估值，未被覆盖
        oldk = j("examples/v70/kernel.json")
        self.assertEqual(oldk["version"], "7.0")
        self.assertEqual(oldk["r0_over_H"], 0.235)


if __name__ == "__main__":
    unittest.main()
