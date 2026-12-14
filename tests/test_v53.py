#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 51 轮：真言（咒）品茗杯 · AI 象层 + 3D 三视专题档。"""
import base64
import hashlib
import json
import os
import re
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


def text(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


class TestProvenance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.M = j("examples/v53/manifest.json")
        cls.C = j("examples/v53/case.json")

    def test_manifest(self):
        self.assertEqual(self.M["kind"], "ai_xiang_plus_3d_triview")
        self.assertTrue(self.M["registry_130_untouched"])
        self.assertEqual(len(self.M["ai"]), 2)
        self.assertEqual(self.M["input"]["role"].count("基准图"), 1)
        self.assertIn("不进成品页", self.M["declaration"])

    def test_ai_records_complete(self):
        for r in self.M["ai"]:
            self.assertIn("gen_id", r)
            self.assertTrue(r["url"].startswith("http"))
            self.assertEqual(r["seed"], 7)
            self.assertTrue(os.path.exists(os.path.join(ROOT, r["frozen"])))
            self.assertEqual(len(r["frozen_sha256"]), 64)
            self.assertIn("mask_box_px_src", r["display"])
            self.assertIn("保留原图", r["prompt"])

    def test_url_not_in_page(self):
        h = text("docs/zhenyan_cup.html")
        for r in self.M["ai"]:
            self.assertNotIn(r["url"], h)
            self.assertNotIn(r["gen_id"], h)
        self.assertIn("data:image/jpeg;base64,", h)
        self.assertIn("data:image/svg+xml;base64,", h)

    def test_display_mask_and_offline(self):
        self.assertTrue(self.M["products"]["page"]["offline"]["ok"])
        for r in self.M["ai"]:
            d = r["display"]
            self.assertTrue(os.path.exists(os.path.join(ROOT, d["path"])))
            self.assertEqual(d["bytes"], os.path.getsize(
                os.path.join(ROOT, d["path"])))
            self.assertEqual(len(d["mask_rgb"]), 3)

    def test_divergence_registered(self):
        s = " ".join(self.M["divergence"])
        self.assertIn("镂空", s)
        self.assertIn("不拿象层立规", s)
        self.assertIn("以用户手绘图为准", s)
        self.assertIn("平台标记", s)
        self.assertEqual(len(self.M["inscriptions"]), 5)


class TestGeometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.C = j("examples/v53/case.json")
        cls.M = j("examples/v53/manifest.json")

    def test_profile_30(self):
        self.assertEqual(self.C["profile_points"], 30)
        self.assertEqual(len(self.C["profile"]), 30)
        self.assertEqual(self.C["profile"][0][0], 0.0)
        self.assertEqual(self.C["profile"][-1][0], 1.0)
        self.assertEqual(self.C["rows"], 30)
        self.assertEqual(self.C["seg"], 48)

    def test_vertices_and_ratio(self):
        self.assertEqual(len(self.C["verts"]), 4320)      # 1440 顶点 × 3
        self.assertEqual(self.C["rows"] * self.C["seg"], 1440)
        self.assertAlmostEqual(self.C["unroll_ratio"], 2.1972, places=4)
        self.assertEqual(self.C["zero_distortion_h_px"], round(
            2048 / self.C["unroll_ratio"]))
        self.assertAlmostEqual(self.C["seam"]["seam_ratio"], 1.0000, places=4)
        self.assertEqual(self.C["sha256_verts"], hashlib.sha256(
            json.dumps(self.C["verts"]).encode()).hexdigest())

    def test_triview_consistency(self):
        cons = self.C["triview_consistency"]
        self.assertTrue(cons.get("ok", True))
        self.assertEqual(self.M["case"]["vertices"], 1440)
        self.assertEqual(self.M["case"]["coords"], 4320)

    def test_registry_130_unchanged(self):
        reg = j("examples/v47/forms/registry_v47.json")
        self.assertEqual(len(reg["cases"]), 130)
        self.assertFalse(any(c["key"] == "zhenyan_cup" for c in reg["cases"]))


class TestTriviewSVG(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.S = text("docs/zhenyan_cup/triview.svg")

    def test_same_source_projection(self):
        self.assertIn('xmlns="http://www.w3.org/2000/svg"', self.S)
        for lb in ("正视（x, −y）", "侧视（z, −y）", "俯视（x, z）"):
            self.assertIn(lb, self.S)
        self.assertIn("同源 verts", self.S)
        self.assertGreater(self.S.count("<line"), 1000)

    def test_no_text_geometry(self):
        # 铭文只作 HTML 叠加说明，SVG 内除视图标签/口径行外无铭文
        for t in ("般若波羅蜜多", "大神咒", "唵嘛呢叭咪吽"):
            self.assertNotIn(t, self.S)


class TestPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.H = text("docs/zhenyan_cup.html")

    def test_stats_and_sections(self):
        for s in ("AI 象层", "三维立体模型", "三视图", "1440", "4320",
                  "2.1972", "1.0000"):
            self.assertIn(s, self.H)
        self.assertEqual(self.H.count("<canvas"), 1)
        self.assertEqual(self.H.count("data:image/jpeg;base64,"), 2)
        self.assertEqual(self.H.count("data:image/svg+xml;base64,"), 1)

    def test_model_inline(self):
        m = re.search(r"const M=(\{.*?\});\n", self.H, re.S)
        self.assertIsNotNone(m)
        d = json.loads(m.group(1))
        self.assertEqual(d["key"], "zhenyan_cup")
        self.assertEqual(len(d["verts"]), 4320)

    def test_inscriptions_overlay_only(self):
        for t in ("般若波羅蜜多", "大神咒", "唵嘛呢叭咪吽", "大明咒"):
            self.assertIn(t, self.H)
        self.assertIn("不进几何", self.H)

    def test_wired(self):
        with open(os.path.join(ROOT, "Makefile"), encoding="utf-8") as f:
            mk = f.read()
        self.assertIn("zhenyan:", mk)
        idx = text("docs/index.html")
        self.assertIn("zhenyan_cup.html", idx)


if __name__ == "__main__":
    unittest.main()
