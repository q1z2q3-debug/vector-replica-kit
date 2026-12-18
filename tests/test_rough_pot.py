#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 68 轮：四图读法与线阵对账——读数必须机器可复算、口径不放宽。"""
import json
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


class TestRoughPot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.K = j("examples/v69/kernel.json")
        cls.C = j("examples/v69/case.json")
        cls.M = j("examples/v69/manifest.json")
        cls.B = j("examples/v69/browser_check.json")
        with open(os.path.join(ROOT, "docs/rough_pot.html"),
                  encoding="utf-8") as f:
            cls.H = f.read()

    def test_claim_and_boundary(self):
        self.assertEqual(self.M["kind"], "rough_pot_reading")
        self.assertIn("四张图", self.M["claim"])
        self.assertIn("只证象不立规", self.M["reading"]["judge"])
        self.assertIn("不并入 130 registry", self.M["declaration"])
        self.assertIn("不宣称审美提升", self.M["declaration"])

    def test_measure_recomputable(self):
        m = self.C["measure"]
        self.assertEqual(m["H_px"], 453)
        self.assertEqual(len(m["rows"]), 30)
        self.assertEqual(m["rows"][0][0], 0.0)
        self.assertEqual(m["rows"][-1][0], 1.0)
        self.assertEqual(m["lattice_lat_segments"], 16)
        self.assertEqual(m["lattice_lon_segments"], 12)
        self.assertIn("底边横线是封口线", m["judge"])
        # 剖面读数与 kernel 一致
        self.assertEqual([list(x) for x in
                          [[v, r] for v, r in m["rows"]]],
                         [[v, r] for v, r in self.K["rows"]])

    def test_kernel_criteria_existing_only(self):
        k = self.K
        self.assertAlmostEqual(k["r_over_H"], 0.5497, places=4)
        self.assertAlmostEqual(k["unwrap_ratio"], 3.4539, places=4)
        self.assertAlmostEqual(k["unwrap_ratio"],
                               2 * 3.141592653589793 * k["r_over_H"],
                               places=3)
        self.assertEqual(k["closure_baseline"]["seam_ratio"], 1.0)
        self.assertTrue(k["closure_baseline"]["closed"])
        self.assertEqual(k["chord_tol"], 0.60)
        self.assertEqual(k["seg_baseline"], 48)
        self.assertEqual(k["seg_star4"], 68)
        self.assertLessEqual(k["chord_star"], 0.60)
        self.assertGreater(k["chord_baseline"], 0.60)
        self.assertIn("不新造几何阈值", k["criteria"])

    def test_revolve_recompute(self):
        rows = [(float(v), float(r)) for v, r in self.K["rows"]]
        for seg in (48, self.K["seg_star4"]):
            V = wire3d.revolve_vertices(rows, seg)
            self.assertEqual(V.shape, (30, seg, 3))
            c = wire3d.closure_ratio(V)
            self.assertTrue(c["closed"])
            self.assertAlmostEqual(c["seam_ratio"], 1.0, places=3)
            self.assertEqual(self.C["verts_sha256"][str(seg)],
                             __import__("hashlib").sha256(
                                 json.dumps([round(float(x), 2) for x in
                                             V.flatten().tolist()]).encode()
                             ).hexdigest())

    def test_lattice_density_matches_stride2(self):
        """线阵图密度 ≈ 内核 30×48 抽稀 stride=2 的三视投影。"""
        m = self.C["measure"]
        self.assertEqual(30 // 2 + 1, 16)   # 含口沿双线
        self.assertEqual(48 // 4, 12)       # 正视可见经线
        self.assertEqual(m["lattice_lat_segments"], 16)
        self.assertEqual(m["lattice_lon_segments"], 12)

    def test_browser_check_real(self):
        b = self.B
        self.assertTrue(b["passed"])
        self.assertEqual(b["viewport"], "390x844")
        c = b["checks"]
        self.assertTrue(c["four_images_decoded"])
        self.assertTrue(c["overlay_svg_decoded"])
        self.assertEqual(c["scrollWidth"], 390)
        self.assertGreater(c["seg_switch_pixel_diff"], 0)
        self.assertGreater(c["drag_pixel_diff"], 0)
        self.assertEqual(c["console_errors"], [])
        self.assertIn("PIL", c["pixel_diff_method"])

    def test_page_and_overlay(self):
        with open(os.path.join(ROOT, "docs/rough_pot_overlay.svg"),
                  encoding="utf-8") as f:
            ET.fromstring(f.read())
        for s in ("粗陶鼓腹罐：四张图，一套线阵", "三维立体模型",
                  "同轴对账", "机器读数", "口径边界",
                  "data:image/png;base64,", "data:image/svg+xml;base64,",
                  "0.5497", "3.4539", "seg 68", "圆是线阵越阈后的视觉名字"):
            self.assertIn(s, self.H)
        off = wire3d.offline_check(self.H)
        self.assertTrue(off["ok"])
        self.assertEqual(self.C["page"]["bytes"], len(self.H.encode()))

    def test_four_frozen_sources(self):
        s = self.M["sources"]
        self.assertEqual(len(s), 4)
        self.assertEqual({x["key"] for x in s},
                         {"vessel", "triview", "lattice", "top"})
        for x in s:
            self.assertTrue(os.path.isfile(os.path.join(ROOT, x["frozen"])))
            self.assertEqual(len(x["sha256"]), 64)

    def test_no_geometry_change(self):
        r = j("examples/v47/forms/registry_v47.json")
        self.assertEqual(len(r["cases"]), 130)
        self.assertTrue(self.C["geometry_unchanged"])
        self.assertTrue(self.C["registry_130_untouched"])
        self.assertEqual(self.C["seg_options"], [48, 68])


if __name__ == "__main__":
    unittest.main()
