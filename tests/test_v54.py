#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 52 轮：手持弧型手感磨砂触感层（用户口径纠正 B121）。"""
import hashlib
import json
import math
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


class TestCorrection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.M = j("examples/v54/manifest.json")

    def test_correction_is_authoritative(self):
        self.assertIn("中间不是镂空", self.M["correction"])
        self.assertIn("手持弧型手感磨砂", self.M["correction"])
        self.assertIn("supersedes", self.M["supersedes"])
        self.assertTrue(self.M["registry_130_untouched"])

    def test_v53_page_tagged_not_destroyed(self):
        h = text("docs/zhenyan_cup.html")
        self.assertIn("后续裁决（第 52 轮）", h)
        self.assertIn("shouchi_matte.html", h)
        self.assertIn("不挖孔", h)
        self.assertTrue(self.M["products"]["v53_correction_present"])

    def test_divergence_registered(self):
        s = " ".join(self.M["divergence"])
        for kw in ("缺口", "去水印 prompt 未生效", "不回写几何", "不是物理喷砂"):
            self.assertIn(kw, s)

    def test_ai_provenance(self):
        self.assertEqual(len(self.M["ai"]), 2)
        for r in self.M["ai"]:
            self.assertTrue(os.path.exists(os.path.join(ROOT, r["frozen"])))
            self.assertEqual(len(r["frozen_sha256"]), 64)
            self.assertEqual(r["seed"], 7)
            self.assertIn("磨砂", r["prompt"])
        h = text("docs/shouchi_matte.html")
        for r in self.M["ai"]:
            self.assertNotIn(r["url"], h)
            self.assertNotIn(r["gen_id"], h)


class TestShellUnchanged(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.C = j("examples/v54/case.json")
        cls.V = j("examples/v53/case.json")

    def test_shell_identical(self):
        self.assertTrue(self.C["shell_identical_to_v53"])
        self.assertEqual(self.C["verts"], self.V["verts"])
        self.assertEqual(self.C["sha256_verts"], self.C["sha256_v53_verts"])
        self.assertEqual(self.C["coords"], 4320)
        self.assertEqual(self.C["vertices"], 1440)

    def test_geometry_values_unchanged(self):
        self.assertEqual(self.C["unroll_ratio"], self.V["unroll_ratio"])
        self.assertEqual(self.C["seam_ratio"], self.V["seam"]["seam_ratio"])
        self.assertEqual(self.C["triview_consistency"],
                         self.V["triview_consistency"])
        self.assertEqual(self.C["sha256_verts"], hashlib.sha256(
            json.dumps(self.C["verts"]).encode()).hexdigest())

    def test_touch_layer_not_geometry(self):
        t = self.C["touch_layer"]
        self.assertFalse(t["participates_in_geometry"])
        self.assertIn("非几何开孔", t["kind"])
        self.assertEqual(t["lcg_seed"], 20261214)
        self.assertEqual(t["v_range"], [0.34, 0.72])
        self.assertEqual(len(t["points_xyz"]), t["points"])
        self.assertEqual(len(t["arc_xyz"]), t["arc_segments"] + 1)

    def test_points_inside_ellipse_window(self):
        """磨砂点阵必须全部落在声明的椭圆触感窗内（不是随手撒点）。"""
        t = self.C["touch_layer"]
        a, b, th0, v0, H = t["a"], t["b"], t["theta0"], t["v0"], 1000.0
        for x, y, z in t["points_xyz"]:
            th = math.atan2(x, z)
            v = 0.5 - y / H
            q = ((th - th0) / a) ** 2 + ((v - v0) / b) ** 2
            self.assertLessEqual(q, 1.0 + 1e-6)

    def test_deterministic(self):
        import shouchi_matte as sm
        a = sm.touch_points([tuple(x) for x in self.C["profile"]])
        b = sm.touch_points([tuple(x) for x in self.C["profile"]])
        self.assertEqual(a, b)
        self.assertEqual(a, self.C["touch_layer"]["points_xyz"])


class TestTriviewSVG(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.S = text("docs/shouchi_matte/triview.svg")

    def test_annotation_is_not_geometry(self):
        self.assertIn("手持弧型磨砂触感区", self.S)
        self.assertIn("非镂空", self.S)
        self.assertIn('stroke="#b07a45"', self.S)
        self.assertIn("stroke-dasharray", self.S)
        self.assertEqual(self.S.count("<polyline"), 2)  # 正视 + 侧视
        self.assertGreater(self.S.count("<line"), 1000)

    def test_three_views(self):
        for lb in ("正视（x, −y）", "侧视（z, −y）", "俯视（x, z）"):
            self.assertIn(lb, self.S)
        self.assertIn("同源 verts：30 行 × 48 列", self.S)


class TestPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.H = text("docs/shouchi_matte.html")

    def test_sections_and_stats(self):
        for s in ("口径纠正", "AI 象层", "三维立体模型", "三视图",
                  "1440", "2.1972", "1.0000", "触感层参数"):
            self.assertIn(s, self.H)
        self.assertEqual(self.H.count("data:image/jpeg;base64,"), 2)
        self.assertEqual(self.H.count("data:image/svg+xml;base64,"), 1)
        self.assertEqual(self.H.count("<canvas"), 1)

    def test_matte_toggle_wired(self):
        self.assertIn('id="matte"', self.H)
        self.assertIn("e.key==='t'", self.H)
        self.assertIn("ptsObjMake", self.H)
        self.assertIn("arcObjMake", self.H)
        m = re.search(r"const M=(\{.*?\});\n", self.H, re.S)
        self.assertIsNotNone(m)
        d = json.loads(m.group(1))
        self.assertEqual(len(d["verts"]), 4320)
        self.assertGreater(len(d["touch_points"]), 1000)
        self.assertEqual(len(d["touch_arc"]), 97)

    def test_offline(self):
        self.assertTrue(j("examples/v54/manifest.json")[
            "products"]["page"]["offline"]["ok"])

    def test_wired(self):
        with open(os.path.join(ROOT, "Makefile"), encoding="utf-8") as f:
            mk = f.read()
        self.assertIn("shouchi:", mk)
        idx = text("docs/index.html")
        self.assertIn("shouchi_matte.html", idx)
        self.assertIn("第 52 轮", idx)


if __name__ == "__main__":
    unittest.main()
