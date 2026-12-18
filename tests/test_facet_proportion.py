#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 70 轮：下窄上宽与高度等比例——读数反推、判据先声明后跑。"""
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


class TestFacetProportion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.M = j("examples/v71/measure.json")
        cls.K = j("examples/v71/kernel.json")
        cls.C = j("examples/v71/case.json")
        cls.D = j("examples/v71/manifest.json")
        cls.B = j("examples/v71/browser_check.json")
        with open(os.path.join(ROOT, "docs/facet_proportion.html"),
                  encoding="utf-8") as f:
            cls.H = f.read()

    def test_claim_and_boundary(self):
        self.assertEqual(self.D["kind"], "facet_proportion_confirm")
        self.assertIn("下窄上宽", self.D["track"])
        self.assertIn("偏瘦近 2 倍", self.D["reading"]["height_ratio"])
        self.assertIn("只证象不立规", self.D["reading"]["judge"])
        self.assertIn("不跨件等比", self.D["declaration"])
        self.assertIn("不并入 130 registry", self.D["declaration"])

    def test_measure_symmetric_and_recomputable(self):
        m = self.M
        self.assertEqual(m["H_px"], 568)
        self.assertAlmostEqual(m["proj_w_top_px"] /
                               m["proj_w_bottom_px"], 1 / 0.7893, places=2)
        self.assertAlmostEqual(m["H_over_wtop"],
                               m["H_px"] / m["proj_w_top_px"], places=4)
        # 落盘量化噪声口径：比判据 TOL=0.01 严 10 倍，不放宽判据
        self.assertAlmostEqual(m["w_ratio"],
                               m["proj_w_bottom_px"] / m["proj_w_top_px"],
                               delta=0.001)
        self.assertLess(m["center_drift"], 3.0)
        # 左右斜率近似对称（B182 排除内壁虚线后）
        # B185：图纸本身左右斜率有 0.0077 轻微不对称（AI 线稿），
        # 中心漂移 <3px 已验证对称；用 delta 不用 places，尺子精确化
        self.assertAlmostEqual(abs(m["fit_left"][0]),
                               abs(m["fit_right"][0]), delta=0.01)
        self.assertGreaterEqual(m["outer_segments"]["left"], 3)
        self.assertIn("B182", m["judge"])

    def test_criteria_declared_then_run(self):
        c, k, m = self.C["criteria"], self.K, self.M
        self.assertTrue(c["both"])
        self.assertTrue(c["P1_下窄上宽"]["pass"])
        self.assertTrue(c["P2_高度等比例"]["pass"])
        self.assertEqual(c["P1_下窄上宽"]["tol"], 0.01)
        self.assertEqual(c["P2_高度等比例"]["tol"], 0.01)
        self.assertLessEqual(c["P1_下窄上宽"]["err"], 0.01)
        self.assertLessEqual(c["P2_高度等比例"]["err"], 0.01)
        self.assertIn("≤ 0.01", k["criteria"]["P1_下窄上宽"])
        self.assertIn("≤ 0.01", k["criteria"]["P2_高度等比例"])

    def test_narrow_bottom_confirmed(self):
        k, m = self.K, self.M
        self.assertLess(m["w_ratio"], 0.95)          # 确实下窄上宽
        self.assertLess(k["r_bot_over_H"], k["r_top_over_H"])
        self.assertAlmostEqual(k["r_bot_over_H"] / k["r_top_over_H"],
                               m["w_ratio"], places=3)
        self.assertGreater(k["taper_full"], 0.15)
        self.assertAlmostEqual(k["program_w_bot"] / k["program_w_top"],
                               m["w_ratio"], delta=0.001)

    def test_height_ratio_confirmed(self):
        k, m, old = self.K, self.M, self.C["old_v70"]
        self.assertAlmostEqual(k["program_H_over_wtop"],
                               m["H_over_wtop"], delta=0.001)
        # 剖面按 4 位落盘量化后的复算噪声（相对 916 约 0.005%%）
        self.assertAlmostEqual(k["program_w_top"], k["target_w_top"],
                               delta=0.1)
        # 旧估值确实偏瘦近 2 倍
        self.assertGreater(old["H_over_wtop"] / m["H_over_wtop"], 1.7)
        self.assertLess(m["H_over_wtop"] / old["H_over_wtop"], 0.6)
        # 等比归一：目标宽 = 图纸宽 / H_px * 1000
        self.assertAlmostEqual(k["target_w_top"],
                               m["proj_w_top_px"] / m["H_px"] * 1000,
                               places=3)

    def test_revolve_recompute(self):
        k = self.K
        rows = [(float(v), float(r)) for v, r in k["rows"]]
        V = wire3d.revolve_vertices(rows, k["seg"], facets=5)
        import numpy as np
        self.assertEqual(V.shape, (30, 60, 3))
        self.assertAlmostEqual(float(np.ptp(V[0, :, 0])),
                               k["program_w_top"], places=2)
        self.assertAlmostEqual(float(np.ptp(V[-1, :, 0])),
                               k["program_w_bot"], places=2)
        self.assertTrue(wire3d.closure_ratio(V)["closed"])
        self.assertAlmostEqual(k["unwrap_ratio"],
                               2 * math.pi * max(r for _, r in rows),
                               places=3)
        self.assertEqual(self.C["verts_n_per_mode"], 1800)
        self.assertTrue(self.C["no_new_vertices"])
        self.assertTrue(self.C["v70_page_preserved"])

    def test_browser_check_real(self):
        b = self.B
        self.assertTrue(b["passed"])
        c = b["checks"]
        self.assertTrue(c["overlay_svg_decoded"])
        self.assertEqual(c["scrollWidth"], 390)
        self.assertTrue(c["conclusion_present"])
        self.assertGreater(c["mode_switch_pixel_diff"], 0)
        self.assertGreater(c["drag_pixel_diff"], 0)
        self.assertEqual(c["console_errors"], [])

    def test_page_and_overlay(self):
        with open(os.path.join(ROOT, "docs/facet_proportion.svg"),
                  encoding="utf-8") as f:
            ET.fromstring(f.read())
        for s in ("下窄上宽，高度等比例已确认", "两项判据",
                  "三维立体模型", "同轴对账", "机器读数", "口径边界",
                  "data:image/svg+xml;base64,", "0.7893", "1.0912",
                  "0.4818", "0.3802", "PASS"):
            self.assertIn(s, self.H)
        self.assertTrue(wire3d.offline_check(self.H)["ok"])
        self.assertEqual(self.C["page"]["bytes"], len(self.H.encode()))

    def test_v70_preserved_and_registry_untouched(self):
        self.assertTrue(os.path.isfile(os.path.join(
            ROOT, "docs/facet_pitcher.html")))
        self.assertTrue(os.path.isfile(os.path.join(
            ROOT, "examples/v70/kernel.json")))
        r = j("examples/v47/forms/registry_v47.json")
        self.assertEqual(len(r["cases"]), 130)
        self.assertTrue(self.C["registry_130_untouched"])


if __name__ == "__main__":
    unittest.main()
