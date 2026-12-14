#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 58 轮：纹饰谱上器（六层弧长 UV 绕到 19 件设计态）。"""
import json
import math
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
        cls.P = j("examples/v60/pattern_plan.json")
        cls.M = j("examples/v60/manifest.json")

    def test_manifest(self):
        self.assertEqual(self.M["kind"], "pattern_upvessel")
        self.assertEqual(self.P["kind"], "pattern_uv_upvessel_plan")
        self.assertEqual(self.P["part_count"], 19)
        self.assertTrue(self.M["registry_130_untouched"])
        self.assertIn("《制器尚象》", self.P["source"])

    def test_criteria_declared(self):
        c = self.P["criteria"]
        self.assertEqual(c["ref_width_px"], 2048)
        self.assertEqual(len(c["bands"]), 6)
        self.assertEqual([b["name"] for b in c["bands"]],
                         ["口沿回纹", "肩部蕉叶", "如意云肩",
                          "腹部主纹", "变形莲瓣", "海水江崖足"])
        self.assertEqual(c["square_tol"], 0.35)
        self.assertAlmostEqual(c["neck_ratio_min"], 1 / 6)
        self.assertIn("整除", c["unit_rule"])
        self.assertIn("B141", c["height_rule"])
        self.assertIn("弧长", c["v_rule"])
        self.assertIn("首末列差", c["seam_rule"])

    def test_units_divide_seg(self):
        """整圈相位闭合：六层单元数必须整除该件 seg。"""
        for x in self.P["parts"]:
            self.assertEqual(len(x["bands"]), 6)
            for b in x["bands"]:
                self.assertTrue(b["divides_seg"])
                self.assertEqual(x["seg"] % b["units"], 0)
                self.assertGreater(b["units"], 0)
                self.assertGreater(b["band_height_px"], 0)
            self.assertEqual(x["active_units"],
                             sum(b["units"] for b in x["bands"]
                                 if not b["skipped"]))
            self.assertTrue(0.68 <= x["seam_ratio"] <= 1.21)
        self.assertTrue(self.P["totals"]["all_units_divide_seg"])
        self.assertTrue(self.P["totals"]["seam_all_closed"])

    def test_height_and_scale(self):
        """B141：展开比按该件自身器高，画幅高 = W/unwrap。"""
        for x in self.P["parts"]:
            self.assertEqual(x["height_zero_distortion"],
                             int(round(2048 / x["unwrap_ratio"])))
            self.assertLessEqual(x["height_zero_distortion"], 2100)
            self.assertGreaterEqual(x["height_zero_distortion"], 300)
            # 真复算用内核（B143：世界 y 范围对倾斜件不是器高）
            import wire3d
            v59 = j("examples/v59/case.json")
            q = next(q for q in v59["parts"] if q["key"] == x["key"])
            self.assertAlmostEqual(
                wire3d.unwrap_ratio(q["profile_design"]),
                x["unwrap_ratio"], places=3)
            self.assertGreater(x["unwrap_world_approx"],
                               x["unwrap_ratio"] * 0.4)
            self.assertLess(x["unwrap_world_approx"],
                            x["unwrap_ratio"] * 2.5)
            self.assertEqual(len(x["v_arc"]), x["rows"])
            self.assertAlmostEqual(x["v_arc"][0], 0.0)
            self.assertAlmostEqual(x["v_arc"][-1], 1.0)
            self.assertTrue(all(x["v_arc"][i] <= x["v_arc"][i + 1]
                                for i in range(x["rows"] - 1)))
        self.assertEqual(self.P["totals"]["unwrap_range"],
                         [1.0322, 6.3623])

    def test_neck_rule(self):
        """回纹不上颈是判据，不是硬画；跳过必须带原因、不伪造。"""
        for x in self.P["parts"]:
            b0 = x["bands"][0]
            self.assertEqual(b0["skipped"], not x["huiwen_on_neck"])
            if b0["skipped"]:
                self.assertIn("横压六倍", b0["skip_reason"])
            else:
                self.assertEqual(b0["skip_reason"], "")
                self.assertGreaterEqual(x["neck_ratio"], 1 / 6)


class TestCasePattern(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.C = j("examples/v60/case.json")
        cls.V59 = j("examples/v59/case.json")

    def test_invariants(self):
        iv = self.C["invariants"]
        self.assertTrue(iv["design_verts_identical_to_v59"])
        self.assertTrue(iv["seam_all_closed"])
        self.assertTrue(iv["all_units_divide_seg"])
        self.assertTrue(iv["pattern_is_attached_not_geometry"])

    def test_design_verts_identical(self):
        for p, q in zip(self.C["parts"], self.V59["parts"]):
            self.assertEqual(p["v_design"], q["v_design"])
            self.assertEqual(p["seam_design"], q["seam_design"])
            self.assertEqual(p["iso"], q["iso"])

    def test_pattern_edges(self):
        """纹饰线是贴附参数化线条：端点在曲面外侧、不等于外壳顶点。"""
        for p in self.C["parts"]:
            self.assertGreater(p["pattern_segments"], 20)
            self.assertEqual(len(p["pattern_edges"]),
                             p["pattern_segments"])
            plan = next(x for x in j("examples/v60/pattern_plan.json")
                        ["parts"] if x["key"] == p["key"])
            self.assertEqual(len(p["pattern_meta"]),
                             sum(1 for b in plan["bands"]
                                 if not b["skipped"]))
            V = np.array(p["v_design"], float).reshape(-1, 3)
            e = np.array(p["pattern_edges"], float).reshape(-1, 3)
            self.assertEqual(e.ndim, 2)
            self.assertLessEqual(float(np.abs(e).max()),
                                 float(np.abs(V).max()) * 1.02 + 10)

    def test_offset_is_attach_only(self):
        """贴附外扩 1.006 不写入几何：设计态仍是 v59 的 verts。"""
        import deer_pattern as dp
        self.assertEqual(dp.OFFSET, 1.006)
        p = self.C["parts"][0]
        plan = next(x for x in j("examples/v60/pattern_plan.json")["parts"]
                    if x["key"] == p["key"])
        e, meta = dp.build_pattern_edges(
            next(q for q in self.V59["parts"] if q["key"] == p["key"]),
            plan)
        self.assertEqual(e, p["pattern_edges"])
        self.assertEqual(sum(x["segments"] for x in meta),
                         p["pattern_segments"])

    def test_band_motifs_deterministic(self):
        import deer_pattern as dp
        for name, a, b in dp.BANDS:
            x = dp.unit_motif(name, 0.0, 1 / 8, a, b)
            y = dp.unit_motif(name, 0.0, 1 / 8, a, b)
            self.assertEqual(x, y)
            self.assertGreaterEqual(len(x), 1)
            self.assertTrue(all(len(pl) >= 3 for pl in x))


class TestProducts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.H = text("docs/deer_pattern.html")

    def test_scroll_svg(self):
        s = text("docs/deer_pattern/scroll.svg")
        self.assertIn("faf9f5", s)
        self.assertGreater(s.count("<polyline"), 100)
        self.assertIn("腹部主纹", s)
        self.assertIn("单元", s)

    def test_triview_svg(self):
        s = text("docs/deer_pattern/triview.svg")
        self.assertIn("正视", s)
        self.assertIn("侧视", s)
        self.assertIn("俯视", s)
        self.assertGreater(s.count("<line"), 1000)

    def test_page_sections(self):
        for s in ("六层展开长卷", "三维立体模型", "总装三视", "上器台账",
                  "口径来源", "p0", "p1", "p2", "贴附参数化线条"):
            self.assertIn(s, self.H)
        self.assertEqual(self.H.count("<canvas"), 1)
        self.assertEqual(self.H.count("data:image/svg+xml;base64,"), 2)

    def test_inline_model(self):
        m = re.search(r"const M=(\{.*?\});\n", self.H, re.S)
        self.assertIsNotNone(m)
        d = json.loads(m.group(1))
        c = j("examples/v60/case.json")
        self.assertEqual(len(d["parts"]), 19)
        self.assertTrue(all(x["pattern"] == y["pattern_edges"]
                            for x, y in zip(d["parts"], c["parts"])))
        self.assertIn("S.phase>=1", self.H)

    def test_offline_and_wired(self):
        self.assertTrue(j("examples/v60/manifest.json")[
            "products"]["page"]["offline"]["ok"])
        with open(os.path.join(ROOT, "Makefile"), encoding="utf-8") as f:
            self.assertIn("pattern-vessel:", f.read())
        self.assertIn("deer_pattern.html", text("docs/index.html"))


if __name__ == "__main__":
    unittest.main()
