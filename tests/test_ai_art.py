#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.7 AI 生图轨：溯源、色层分离、双接缝比、轮廓偏差、剖面反推、模板强校验。"""
import json
import os
import sys
import unittest

import numpy as np
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import ai_art                  # noqa: E402
import wire3d_ab               # noqa: E402
import build_3d_page_ai        # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestProvenanceAndRouting(unittest.TestCase):
    def test_nine_frozen_assets_with_sha(self):
        p = ai_art.provenance()
        self.assertEqual(len(p), 9)
        for n, m in p.items():
            self.assertEqual(len(m["sha256"]), 64, n)
            self.assertTrue(m["frozen_on_disk"], n)
            self.assertIn("生成推断", m["declaration"], n)
            self.assertTrue(m["url"] and m["prompt"] and m["seed"], n)

    def test_four_role_routes(self):
        r = ai_art.build_all_ai()["routes"]
        roles = set(x["role"] for x in r.values())
        self.assertEqual(roles, {"ai_scroll", "ai_material_base",
                                 "ai_material", "ai_concept", "ai_lineart"})
        for x in r.values():
            self.assertEqual(x["material_type"], "ai_raster")
            self.assertNotIn("unknown", x["route"])

    def test_blue_layer_removes_grey_watermark(self):
        a = np.full((20, 20, 3), 250, dtype=np.uint8)
        a[5:15, 5:15] = (140, 140, 140)      # 灰色水印
        a[2:4, 2:18] = (40, 80, 150)         # 钴蓝
        out = np.asarray(ai_art.blue_layer(Image.fromarray(a, "RGB")))
        self.assertEqual(tuple(out[8, 8]), (250, 249, 245))
        self.assertEqual(tuple(out[3, 5]), (40, 80, 150))

    def test_watermark_mask(self):
        a = np.full((100, 100, 3), 250, dtype=np.uint8)
        a[92:, 88:] = (30, 30, 30)
        out = ai_art.remove_watermark(a.copy())
        self.assertGreater(float(out[95:, 90:].mean()), 200)


class TestScrollClosure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.man = j("out/ai_art/ai.manifest.json")

    def test_two_scrolls_dual_seam_recorded(self):
        s = self.man["scrolls"]
        self.assertEqual(len(s), 2)
        for n, v in s.items():
            self.assertIn("original_seam", v)
            self.assertIn("seam", v)
            self.assertTrue(v["seam"]["closed"], n)
            self.assertGreaterEqual(v["seam"]["seam_ratio"], 0.68)
            self.assertLessEqual(v["seam"]["seam_ratio"], 1.21)
            # AI 原卷不保证闭合：原值与闭合后值必须分开记录，不能悄悄覆盖
            self.assertNotEqual(v["original_seam"]["seam_ratio"],
                                v["seam"]["seam_ratio"], n)

    def test_calibration_is_design_param_not_criterion(self):
        for n, v in self.man["scrolls"].items():
            c = v["calibration"]
            self.assertEqual(c["scan_rows"], 30, n)
            self.assertIn("k", c) and self.assertIn("strength", c)
        # 判据区间常量未改（与 v2.6 程序母本一致）
        ab = j("out/wire3d_ab/ab.manifest.json")
        self.assertTrue(ab["pattern"]["seam"]["closed"])

    def test_period_divides_output_width(self):
        for n, v in self.man["scrolls"].items():
            t = v["tile"]
            self.assertEqual(t["unit_width"] * t["unit_count"],
                             t["output_width"], n)
            self.assertEqual(t["output_width"], 2024, n)

    def test_scroll_jpg_files_frozen(self):
        d = os.path.join(ROOT, "out/ai_art")
        self.assertTrue(os.path.exists(os.path.join(
            d, "母本_AI 青花六层_闭合版.jpg")))
        self.assertTrue(os.path.exists(os.path.join(
            d, "母本_AI 星云青花_AI原卷.jpg")))


class TestGalleryAndVessel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.man = j("out/ai_art/ai.manifest.json")

    def test_four_phases_with_honest_deviation(self):
        g = self.man["gallery"]
        self.assertEqual(len(g["phases"]), 4)
        self.assertGreater(g["max_dev_across_phases"], 0.0)
        self.assertIn("不套用", g["note"])
        self.assertIn("遮罩", g["watermark"])
        for p in g["phases"]:
            self.assertGreaterEqual(p["silhouette_max_dev"],
                                    p["silhouette_mean_abs_dev"])

    def test_profile_from_ai_lineart(self):
        pr = self.man["ai_vessel"]["profile"]
        pts = pr["profile"]
        self.assertEqual(len(pts), 30)
        self.assertEqual(pts[0][0], 0.0)
        self.assertEqual(pts[-1][0], 1.0)
        self.assertTrue(all(pts[i][0] < pts[i + 1][0]
                            for i in range(len(pts) - 1)))
        self.assertTrue(all(r > 0 for _, r in pts))
        self.assertIn("生成推断", pr["declaration"])
        self.assertGreater(pr["raw_contour_points"], 1000)

    def test_registry_ai_has_seven_cases(self):
        reg = j("examples/ai_art/registry_ai.json")
        self.assertEqual(reg["schema"], 3)
        self.assertEqual(len(reg["cases"]), 7)
        self.assertTrue(any(c["key"] == "ai_nebula_vase"
                            for c in reg["cases"]))

    def test_old_six_shells_unchanged(self):
        """v2.7 改 build_all_ab 从传入 registry 生成，旧 6 器型 verts 不变。"""
        old = {x["key"]: x["shell_sha256_after"] for x in
               j("out/wire3d_ab/ab.manifest.json")["structure"]}
        ai = ai_art.build_all_ai()
        ms, _ = wire3d_ab.build_all_ab(ai["registry"])
        self.assertEqual(len(ms), 7)
        for m in ms:
            if m["key"] in old:
                self.assertEqual(m["structure"]["shell_sha256_after"],
                                 old[m["key"]], m["key"])


class TestPageAndBrowser(unittest.TestCase):
    def test_template_derivation_is_strong_checked(self):
        with self.assertRaises(ValueError):
            build_3d_page_ai.derive_template("<html>没有目标片段</html>")

    def test_main_page_offline_and_content(self):
        m = self_man = j("out/ai_art/ai.manifest.json")
        self.assertTrue(m["offline_all_ok"])
        self.assertEqual(m["model_count"], 7)
        self.assertEqual(len(m["pages"]), 2)
        with open(os.path.join(ROOT, "out/ai_art/AI_拓扑线框可旋转3D.html"),
                  encoding="utf-8") as f:
            t = f.read()
        for s in ('id="scroll"', 'data-mode="gallery"', "drawGallery",
                  "DATA.scrolls[S.scroll]", "AI 生成式器型",
                  "data:image/jpeg;base64,"):
            self.assertIn(s, t, s)
        self.assertNotIn("<script src=", t)
        self.assertNotIn("https://cdn", t)
        for r in m["pages"]:
            self.assertEqual(r["offline"]["real_external"], 0)

    def test_browser_report(self):
        r = j("examples/ai_art/ai_browser_report.json")
        self.assertTrue(r["ok"])
        self.assertEqual(len(r["runtime"]["scrollKeys"]), 3)
        self.assertEqual(len(r["runtime"]["modelKeys"]), 7)
        self.assertEqual(r["gallery"]["loaded"], 4)
        self.assertEqual(r["ai_vessel"]["key"], "ai_nebula_vase")
        self.assertTrue(all(s["w"] >= 1024 for s in r["scroll_cycle"]))
        self.assertEqual(r["console_page_errors"], [])
        self.assertTrue(r["offline"]["ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
