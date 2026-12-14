#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 57 轮：细化来设计（曲率剖面 + 实体化切割变形 + 加密等深环）。"""
import json
import os
import re
import sys
import unittest

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


def text(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


class TestPlan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.P = j("examples/v59/refine_plan.json")
        cls.M = j("examples/v59/manifest.json")

    def test_manifest(self):
        self.assertEqual(self.M["kind"], "refined_design_solid_deform")
        self.assertEqual(self.P["kind"], "curvature_refine_plan")
        self.assertEqual(self.P["part_count"], 19)
        self.assertTrue(self.M["registry_130_untouched"])
        self.assertIn("升为设计态实体几何", self.M["regime_change"])

    def test_criteria_declared(self):
        c = self.P["criteria"]
        self.assertEqual(c["refine_factor_max"], 2.0)
        self.assertEqual(c["min_v_gap"], 0.004)
        self.assertEqual(len(c["q_levels_base"]), 6)
        self.assertEqual(len(c["q_levels_refine"]), 12)
        self.assertIn("≥ 2×", c["iso_spacing_rule"])
        self.assertIn("≤", c["not_regressive"])
        self.assertIn("B134", c["monotone"])

    def test_v_distribution(self):
        for x in self.P["parts"]:
            v = x["v_design"]
            self.assertEqual(len(v), x["rows_design"])
            self.assertAlmostEqual(v[0], 0.0, places=6)
            self.assertAlmostEqual(v[-1], 1.0, places=6)
            self.assertTrue(all(v[i] < v[i + 1] for i in range(len(v) - 1)))
            gaps = [v[i + 1] - v[i] for i in range(len(v) - 1)]
            self.assertGreaterEqual(min(gaps), self.P["criteria"]["min_v_gap"]
                                    - 1e-6)
            self.assertGreater(x["rows_design"], x["rows_base"])
        # 非均匀性：曲率分配的相邻间距方差 > 均匀间距方差
        x = self.P["parts"][0]
        g = [x["v_design"][i + 1] - x["v_design"][i]
             for i in range(len(x["v_design"]) - 1)]
        self.assertGreater(np.var(g), 1e-7)
        self.assertGreater(self.P["totals"]["curvature_used"], 10)
        self.assertLessEqual(self.P["totals"]["mae_curvature_mean"],
                             self.P["totals"]["mae_uniform_mean"])


class TestCaseDesign(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.C = j("examples/v59/case.json")
        cls.V58 = j("examples/v58/case.json")

    def test_invariants(self):
        iv = self.C["invariants"]
        self.assertTrue(iv["base_identical_to_v58"])
        self.assertTrue(iv["seam_all_closed"])
        self.assertTrue(iv["watertight_all"])
        self.assertTrue(iv["monotone_refine"])
        self.assertLess(iv["rmax_change_max_pct"], 5.0)

    def test_base_is_v58(self):
        for p, q in zip(self.C["parts"], self.V58["parts"]):
            self.assertEqual(p["v_base"], q["verts"])
            self.assertEqual(p["rows_base"], q["rows"])
            self.assertEqual(p["seg"], q["seg"])
            self.assertEqual(p["unwrap_ratio_base"], q["unwrap_ratio"])

    def test_design_geometry(self):
        for p in self.C["parts"]:
            self.assertEqual(len(p["v_design"]),
                             p["rows_design"] * p["seg"] * 3)
            self.assertEqual(len(p["profile_design"]), p["rows_design"])
            self.assertGreater(p["profile_design"][0][1], 0)
            self.assertGreater(p["profile_design"][-1][1], 0)
            self.assertGreater(p["cut_vertices"], 0)
            self.assertEqual(len(p["q_levels"]), 12)
            self.assertAlmostEqual(p["seam_design"]["seam_ratio"], 1.0,
                                   places=4)
            self.assertTrue(p["watertight"]["watertight"])
            self.assertTrue(p["watertight"]["end_caps"])
            self.assertEqual(p["watertight"]["cap_triangles"], 2 * p["seg"])
            self.assertEqual(p["watertight"]["unmatchedEdges"], 0)
            self.assertEqual(p["watertight"]["duplicateEdges"], 0)
            self.assertEqual(p["watertight"]["degenerate"], 0)

    def test_solid_deform_changes_verts(self):
        """实体化：设计态 verts 与基准态逐点不同（内凹真的写进去了）。"""
        for p in self.C["parts"]:
            self.assertNotEqual(p["v_design"], p["v_base"])

    def test_q_field_and_window(self):
        import deer_refine as dr
        R, S = 12, 48
        q = dr.q_field(R, S, [i / (R - 1) for i in range(R)])
        self.assertEqual(q.shape, (R, S))
        # 离散 (v,θ) 网格不恰好落在窗心，q.min() 是接近 0 的小正数
        self.assertLess(q.min(), 0.05)
        self.assertTrue((q <= 1.0).any())
        self.assertTrue((q > 1.0).any())

    def test_nonuniform_profile_via_kernel(self):
        """设计态剖面仍能由内核复算，展开比可复核。"""
        import wire3d
        for p in self.C["parts"][:4]:
            self.assertAlmostEqual(
                wire3d.unwrap_ratio(p["profile_design"]),
                p["unwrap_ratio_design"], places=4)
            V = wire3d.revolve_vertices(p["profile_design"], p["seg"])
            self.assertEqual(V.shape,
                             (p["rows_design"], p["seg"], 3))
            self.assertAlmostEqual(wire3d.closure_ratio(V)["seam_ratio"],
                                   p["seam_design"]["seam_ratio"], places=4)


class TestFitAndProducts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.F = j("examples/v59/fit_check.json")
        cls.H = text("docs/deer_refine.html")

    def test_fit_not_regressive(self):
        self.assertGreater(self.F["rows_compared"], 100)
        self.assertLessEqual(self.F["mae_px"], self.F["v58_mae_px"] + 0.5)
        self.assertAlmostEqual(self.F["mae_px"] + self.F["delta_px"],
                               self.F["v58_mae_px"], delta=0.002)

    def test_compare_svg(self):
        s = text("docs/deer_refine/compare.svg")
        self.assertIn("均匀剖面 vs 曲率加权剖面", s)
        self.assertGreaterEqual(s.count("<line"), 200)
        self.assertIn("#3b6ea8", s)
        self.assertIn("#b07a45", s)
        self.assertIn("#4f8a5b", s)

    def test_page_sections(self):
        for s in ("细化设计对照", "对照原图", "三维立体模型", "总装三视",
                  "部件角度册", "细化台账", "口径变更", "s0", "s1", "s2"):
            self.assertIn(s, self.H)
        self.assertEqual(self.H.count("<canvas"), 1)
        self.assertEqual(self.H.count("data:image/svg+xml;base64,"), 4)
        self.assertEqual(self.H.count("data:image/jpeg;base64,"), 3)

    def test_inline_two_states(self):
        m = re.search(r"const M=(\{.*?\});\n", self.H, re.S)
        self.assertIsNotNone(m)
        d = json.loads(m.group(1))
        self.assertEqual(len(d["parts"]), 19)
        self.assertTrue(all("lat0" in x and "lat1" in x and
                            "lat" not in x for x in d["parts"]))
        # 两态线框可能同为 15 行抽稀，但内容必须不同（B137）
        self.assertFalse(any(x["lat0"][0] == x["lat1"][0] and
                             x["lat0"][-1] == x["lat1"][-1]
                             for x in d["parts"]))
        self.assertIn("S.state===0?p.lat0:p.lat1", self.H)

    def test_offline_and_wired(self):
        self.assertTrue(j("examples/v59/manifest.json")[
            "products"]["page"]["offline"]["ok"])
        with open(os.path.join(ROOT, "Makefile"), encoding="utf-8") as f:
            self.assertIn("refine-design:", f.read())
        self.assertIn("deer_refine.html", text("docs/index.html"))


if __name__ == "__main__":
    unittest.main()
