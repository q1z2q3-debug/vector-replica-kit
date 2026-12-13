#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.6 A+B：接缝闭合、UV 口径、单变量原则、推断结构标注、浏览器实开。"""
import json
import math
import os
import sys
import unittest

import numpy as np
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d                 # noqa: E402
import wire3d_ab              # noqa: E402
import build_3d_page_ab       # noqa: E402

OUT = os.path.join(ROOT, "out/wire3d_ab")


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestPatternUV(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = wire3d_ab.build_pattern_pack()

    def test_six_bands(self):
        self.assertEqual(self.pack["bands"], ["口沿回纹", "肩部蕉叶", "如意云肩",
                                              "腹部主纹", "变形莲瓣", "海水江崖足"])

    def test_seam_closed_by_repo_criterion(self):
        s = self.pack["seam"]
        self.assertTrue(s["closed"])
        self.assertGreaterEqual(s["seam_ratio"], 0.68)
        self.assertLessEqual(s["seam_ratio"], 1.21)
        self.assertAlmostEqual(s["seam_ratio"], 1.0258, places=3)

    def test_crop_never_resampled_back(self):
        c = self.pack["crop"]
        self.assertEqual(c["original_width"], 2048)
        self.assertEqual(c["output_width"], 2024)
        self.assertFalse(c["resampled_back"])
        self.assertIn("0.20", json.dumps(c["strength_calibration"]))

    def test_strength_is_design_param_not_criterion_change(self):
        """标定表证明：改的是交叉淡化强度，判据区间始终是 0.68–1.21。"""
        im = wire3d_ab.make_pattern(k=24)
        ratios = []
        for s in (0.0, 0.20, 0.40, 1.0):
            c, _ = wire3d_ab.close_seam(im, 24, strength=s)
            ratios.append(wire3d_ab.seam_ratio(c)["seam_ratio"])
        self.assertGreater(ratios[0], 1.21)       # 未淡化：不闭合
        self.assertTrue(0.68 <= ratios[1] <= 1.21)  # 标定值：闭合
        self.assertAlmostEqual(ratios[3], 0.0, places=3)  # 过度闭合也不在区间

    def test_unit_counts_divide_period(self):
        period = 2024
        for n in (8, 11, 22, 23, 44, 46, 88, 92, 184, 253):
            self.assertEqual(period % n, 0)
        self.assertIn(wire3d_ab.fit_n(14, period), wire3d_ab.PERIOD_DIVISORS)

    def test_inline_data_uri(self):
        self.assertTrue(wire3d_ab.offline_safe(self.pack["data_uri"]))
        self.assertLess(self.pack["png_bytes"], 200 * 1024)   # 不进 GB 级冷存
        self.assertIn("程序化", self.pack["kind"])
        self.assertIn("Releases", self.pack["coldstore_note"])

    def test_uv_height_from_profile_radius(self):
        core = wire3d.build_all(os.path.join(ROOT, "examples/wire3d/registry.json"))[0]
        uv = wire3d_ab.uv_for_model(core, 2024)
        expected = 2024 / core["unwrap_ratio"]
        self.assertAlmostEqual(uv["height_zero_distortion"] / expected, 1.0,
                               delta=0.02)
        self.assertEqual(len(uv["v_arc_length"]), core["sample_rows"])
        self.assertEqual(len(uv["u_equal"]), core["seg"] + 1)
        self.assertAlmostEqual(uv["v_arc_length"][0], 0.0)
        self.assertAlmostEqual(uv["v_arc_length"][-1], 1.0, places=3)


class TestStructureSingleVariable(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models, _ = wire3d_ab.build_all_ab(
            os.path.join(ROOT, "examples/wire3d/registry_ab.json"))

    def test_six_cases_shell_unchanged(self):
        for m in self.models:
            self.assertEqual(m["structure"]["shell_sha256_before"],
                             m["structure"]["shell_sha256_after"], m["key"])
            self.assertTrue(m["structure"]["shape_unchanged"], m["key"])
            self.assertTrue(m["structure"]["inferred"], m["key"])

    def test_inner_wall_only_where_configured(self):
        by = {m["key"]: m for m in self.models}
        for k in ("kongxiang", "bodhi", "portrait", "hexvessel"):
            self.assertTrue(by[k]["structure"]["inner_wall"], k)
            self.assertTrue(len(by[k]["inner_edges"]) > 0, k)
            self.assertTrue(len(by[k]["lip_edges"]) > 0, k)
        for k in ("meiping", "gourd"):
            self.assertFalse(by[k]["structure"]["inner_wall"], k)
            self.assertNotIn("inner_edges", by[k])

    def test_tubes_only_where_configured(self):
        by = {m["key"]: m for m in self.models}
        for k in ("bodhi", "portrait"):
            self.assertTrue(by[k]["structure"]["tube_extras"], k)
            self.assertTrue(len(by[k]["tube_edges"]) > 0, k)
        self.assertFalse(by["kongxiang"]["structure"]["tube_extras"])

    def test_triview_consistency_preserved(self):
        """叠层不破坏 v2.5 的三视同源 0 偏差。"""
        for m in self.models:
            if m["facets"] == 0:
                self.assertLessEqual(
                    m["triview_consistency"]["max_disagreement"], 1.5, m["key"])


class TestDeliverables(unittest.TestCase):
    def test_ab_manifest(self):
        m = j("out/wire3d_ab/ab.manifest.json")
        self.assertEqual(m["version"], "2.6")
        self.assertTrue(m["offline_all_ok"])
        self.assertTrue(m["single_variable_ok"])
        self.assertEqual(len(m["pages"]), 7)
        self.assertEqual(len(m["obj_files"]), 6)
        self.assertTrue(m["pattern"]["data_uri_inline"])
        self.assertTrue(m["pattern"]["seam"]["closed"])
        for r in m["pages"]:
            self.assertEqual(r["offline"]["real_external"], 0)

    def test_page_has_four_layer_toggles(self):
        with open(os.path.join(OUT, "AB_拓扑线框可旋转3D.html"),
                  encoding="utf-8") as f:
            t = f.read()
        for s in ('id="inner"', 'id="tubes"', 'id="tex"', 'id="single"',
                  "texMesh", "v_arc_length", "flipY=false",
                  "data:image/png;base64,", "shape_unchanged"):
            self.assertIn(s, t, s)
        self.assertNotIn("<script src=", t)
        self.assertNotIn("https://cdn", t)

    def test_triview_pdf_has_inner_layers(self):
        m = j("out/wire3d_ab/AB_三视图含内壁.manifest.json")
        self.assertEqual(m["text_objects"], 0)
        self.assertIn("inner_wall", m["method"])
        layers = " ".join(m["layers"].keys())
        self.assertIn("inner_", layers)
        self.assertIn("tube_", layers)
        self.assertTrue(os.path.exists(os.path.join(OUT, "AB_三视图含内壁.pdf")))

    def test_browser_report(self):
        r = j("examples/wire3d/ab_browser_report.json")
        self.assertTrue(r["ok"])
        self.assertTrue(r["runtime"]["texLoaded"])
        self.assertEqual(r["runtime"]["texW"], 2024)
        self.assertTrue(r["runtime"]["singleVar"])
        self.assertEqual(r["tube_case"]["key"], "bodhi")
        self.assertTrue(r["tube_case"]["tube"])
        self.assertTrue(all(r["modes"].values()))
        self.assertEqual(r["console_page_errors"], [])
        self.assertTrue(r["offline"]["ok"])

    def test_pattern_png_exists(self):
        p = os.path.join(OUT, "六层纹饰带_闭合版.png")
        self.assertTrue(os.path.exists(p))
        with Image.open(p) as im:
            self.assertEqual(im.size, (2024, 1244))


if __name__ == "__main__":
    unittest.main(verbosity=2)
