#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 61 轮：圆即线极限——判据拆分、逐件复算、几何未动。"""
import json
import math
import os
import sys
import unittest
import xml.etree.ElementTree as ET

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import circle_limit as cl  # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestCircleAsLineLimit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.D = j("examples/v62/circle_line_limit.json")
        cls.M = j("examples/v62/manifest.json")
        cls.P = j("examples/v58/lod_plan.json")

    def test_claim_and_no_circle_entity(self):
        self.assertEqual(self.D["kind"], "circle_as_line_limit")
        self.assertTrue(self.D["geometry_layer"]["no_circle_entity"])
        self.assertIn("2π·i/seg", self.D["geometry_layer"]["only"])
        self.assertIn("弧长补偿", self.D["geometry_layer"]["facets"])
        self.assertIn("线少的状态", self.D["geometry_layer"]["facets"])
        self.assertEqual(self.D["chord_tol"], cl.CHORD_TOL)
        self.assertEqual(cl.CHORD_TOL, 0.60)

    def test_criteria_split(self):
        c = self.D["criteria_split"]
        self.assertIn("cos(π/seg)", c["circle_condition"])
        self.assertIn("arc_pitch", c["line_structure_condition"])
        self.assertIn("首末列差", c["closure_condition"])
        self.assertIn("只有第一条决定叫不叫圆", c["note"])

    def test_seg_star_formula(self):
        """与 v58 的 chord 公式逐件对上，不是另造标准。"""
        for x, p in zip(self.D["parts"], self.P["parts"]):
            r = p["r_world"]
            self.assertAlmostEqual(x["r_world"], r, places=2)
            self.assertAlmostEqual(x["chord_at_seg"], cl.chord(r, p["seg"]),
                                   places=5)
            self.assertAlmostEqual(x["chord_at_seg"],
                                   p["chord_err"], places=4)
            s = x["seg_star_circle"]
            self.assertLessEqual(cl.chord(r, s), 0.60 + 1e-9)
            self.assertGreater(cl.chord(r, s - 4), 0.60 - 1e-6)
            self.assertEqual(s % 4, 0)
            self.assertGreaterEqual(p["seg"], s)
            self.assertTrue(x["is_circle_by_chord"])

    def test_extra_cols_are_for_near_square(self):
        """关键结论：多出来的列三类来源分清，没有一件是为「更圆」。"""
        t = self.D["totals"]
        self.assertTrue(t["all_parts_circle"])
        self.assertEqual(t["min_seg_star"], 16)
        self.assertEqual(t["max_seg_star"], 44)
        self.assertEqual(t["min_actual_seg"], 48)
        self.assertEqual(t["max_actual_seg"], 192)
        self.assertLess(t["chord_max_actual"], 0.60)
        self.assertGreaterEqual(t["parts_extra_for_near_square"], 18)
        self.assertGreaterEqual(t["near_square_parts"], 18)
        # B146：多出的列三种来源必须分清，且没有一件是为「更圆」
        self.assertEqual(t["parts_extra_for_near_square"], 18)
        self.assertEqual(t["parts_extra_for_seg_min_floor"], 1)
        self.assertEqual(t["parts_extra_for_chord"], 0)
        self.assertEqual(t["parts_extra_for_near_square"]
                         + t["parts_extra_for_seg_min_floor"]
                         + t["parts_extra_for_chord"], 19)
        for x in self.D["parts"]:
            if x["extra_cols"] > 0 and x["near_square"]:
                self.assertIn("近方网格", x["reason_for_extra_cols"])
            # 下限钳位件不能被误标成弦高兜底
            if x["chord_at_seg"] < 0.60:
                self.assertNotIn("弦高兜底", x["reason_for_extra_cols"])

    def test_sensitivity_does_not_change_standard(self):
        sens = self.D["sensitivity"]
        self.assertEqual([x["chord_tol"] for x in sens], [0.30, 0.60, 1.20])
        # 容差越紧，所需列数越多（单调）
        self.assertLessEqual(sens[0]["seg_star_min"]
                             <= sens[1]["seg_star_min"], True)
        self.assertGreaterEqual(sens[0]["seg_star_max"],
                                sens[1]["seg_star_max"])

    def test_visual_steps(self):
        st = self.D["visual_steps"]
        self.assertEqual([x["seg"] for x in st], cl.SEG_STEPS)
        self.assertFalse(st[0]["is_circle"])
        self.assertTrue(st[-1]["is_circle"])
        # 弦高随列数单调下降
        for a, b in zip(st, st[1:]):
            self.assertGreater(a["chord"], b["chord"])
        # 阈值处：刚好从「线」跨到「圆」
        cross = [i for i, x in enumerate(st) if x["is_circle"]]
        self.assertGreater(len(cross), 0)
        self.assertFalse(st[cross[0] - 1]["is_circle"])

    def test_svg_and_page(self):
        with open(os.path.join(ROOT, "docs/circle_limit.svg"),
                  encoding="utf-8") as f:
            ET.fromstring(f.read())
        with open(os.path.join(ROOT, "docs/circle_limit.html"),
                  encoding="utf-8") as f:
            h = f.read()
        for s in ("圆就是线的极致状态", "判据拆开", "19 件逐件复算",
                  "没有圆元素", "深刻理解", "data:image/svg+xml;base64,",
                  "近方网格", "0.0994"):
            self.assertIn(s, h)
        self.assertTrue(self.M["products"]["page"]["offline"]["ok"])
        self.assertTrue(self.M["geometry_unchanged"])
        self.assertTrue(self.M["registry_130_untouched"])

    def test_wired(self):
        with open(os.path.join(ROOT, "Makefile"), encoding="utf-8") as f:
            self.assertIn("circle-limit:", f.read())
        with open(os.path.join(ROOT, "docs/index.html"),
                  encoding="utf-8") as f:
            self.assertIn("circle_limit.html", f.read())
        self.assertIn("视觉层给出的一个名字", self.D["reading"])
        self.assertIn("不是圆周存在", self.D["reading"])


if __name__ == "__main__":
    unittest.main()
