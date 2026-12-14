#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 55 轮：骨架固定到位 + 修剪 + 对照原图创作。"""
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


class TestSkeleton(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.S = j("examples/v57/skeleton.json")
        cls.M = j("examples/v57/manifest.json")

    def test_manifest(self):
        self.assertEqual(self.M["kind"], "fixed_skeleton_trimmed_parts")
        self.assertEqual(self.S["kind"], "fixed_skeleton_anchors")
        self.assertEqual(self.S["part_count"], 19)
        self.assertEqual(len(self.S["groups"]), 7)
        self.assertTrue(self.M["registry_130_untouched"])

    def test_anchors_complete(self):
        for p in self.S["parts"]:
            for k in ("key", "group", "color", "bbox_px", "center_px",
                      "H_px", "half_w_px", "profile_y_px",
                      "tilt_z_deg", "tilt_x_deg", "profile_source"):
                self.assertIn(k, p, p.get("key"))
            self.assertEqual(len(p["bbox_px"]), 4)
            self.assertGreater(p["H_px"], 0)
            self.assertGreater(p["half_w_px"], 0)

    def test_row_width_source(self):
        rw = self.S["row_width_front"]
        self.assertGreater(len(rw), 140)
        self.assertEqual(self.S["row_width_step_px"], 5)
        self.assertAlmostEqual(self.S["px_to_world"], 1000.0 / 998.0,
                               places=5)
        self.assertEqual(self.S["image_total_px"], 998)

    def test_anchoring_rule(self):
        self.assertIn("r_max_norm = half_w_px/H_px", self.S["anchoring_rule"])
        self.assertIn("局部 x 窗", self.S["trim_rule"])
        self.assertIn("CAP", self.S["trim_rule"])

    def test_refinement_recorded(self):
        r = self.S["refinement"]
        self.assertEqual(r["rounds"], 2)
        self.assertTrue(r["bounds_enforced"])
        self.assertTrue(r["kernel_untouched"])
        self.assertLess(r["mae_after_px"], r["mae_before_px"])
        self.assertGreater(r["candidate_count"], 20)
        self.assertGreater(len(r["candidate_log"]), 20)


class TestTrimmedCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.C = j("examples/v57/case.json")

    def test_parts_and_groups(self):
        self.assertEqual(self.C["part_count"], 19)
        self.assertEqual(len(self.C["parts"]), 19)
        self.assertEqual(self.C["groups"],
                         ["头", "身", "四肢", "耳", "鹿角", "脚", "杂"])
        self.assertEqual(self.C["skeleton"],
                         "examples/v57/skeleton.json（装配参数唯一口径）")

    def test_shape_and_endpoints(self):
        for p in self.C["parts"]:
            self.assertEqual(p["rows"], 30)
            self.assertEqual(p["seg"], 48)
            self.assertEqual(len(p["verts"]), 4320)
            self.assertEqual(len(p["profile"]), 30)
            self.assertGreater(p["profile"][0][1], 0)   # 端点不收零
            self.assertGreater(p["profile"][-1][1], 0)
            self.assertEqual(len(p["anchor_sha256"]), 64)
            self.assertEqual(len(p["sha256_verts"]), 64)

    def test_seam_invariant(self):
        import wire3d
        for p in self.C["parts"]:
            self.assertAlmostEqual(p["seam_local"]["seam_ratio"],
                                   p["seam_world"]["seam_ratio"], places=6)
            self.assertAlmostEqual(p["seam_world"]["seam_ratio"], 1.0,
                                   places=4)
            rows = wire3d.sample_profile(p["profile"], 30, "linear")
            self.assertAlmostEqual(wire3d.unwrap_ratio(rows),
                                   p["unwrap_ratio"], places=4)

    def test_rigid_transform(self):
        for p in self.C["parts"]:
            A = np.array(p["verts_local"], float).reshape(30, 48, 3)
            B = np.array(p["verts"], float).reshape(30, 48, 3)
            for (j1, i1, j2, i2) in ((0, 0, 0, 12), (0, 0, 29, 0)):
                d1 = np.linalg.norm(A[j1, i1] - A[j2, i2])
                d2 = np.linalg.norm(B[j1, i1] - B[j2, i2])
                self.assertAlmostEqual(d2 / max(d1, 1e-9), p["scale"],
                                       delta=5e-4)

    def test_profile_trimmed_from_local_window(self):
        """B131：头剖面不应带出耳横向伸出的鼓包（局部窗修剪生效）。"""
        import deer_skeleton as ds
        sk = j("examples/v57/skeleton.json")
        head = next(p for p in sk["parts"] if p["key"] == "head")
        c = next(p for p in self.C["parts"] if p["key"] == "head")
        prof = ds.trimmed_profile(sk, head)
        # 与 case 落盘剖面逐点一致（生成器只读骨架表）
        # 落盘剖面乘过 r_norm 又 round 6 位，容许 1e-6 量化噪声
        for a, b in zip([x[1] for x in prof][:3],
                        [x[1] / c["r_max_norm"] for x in c["profile"][:3]]):
            self.assertAlmostEqual(a, b, delta=2e-6)
        # 局部窗行宽来源确实是 bbox 的 x 范围
        A, wm, bm = ds.masks()
        lw = ds.local_row_width(wm, head["bbox_px"][0],
                                head["bbox_px"][2], 229, 630)
        self.assertGreater(len(lw), 60)


class TestFitCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.F = j("examples/v57/fit_check.json")

    def test_channels_aligned(self):
        self.assertIn("分通道", self.F["reference"])
        self.assertIn("白/蓝部件分组", self.F["program"])
        self.assertIn("B130", self.F["note"])
        self.assertIn("B131", self.F["note"])
        self.assertGreater(self.F["rows_compared"], 100)
        self.assertIn("white", self.F)
        self.assertIn("blue", self.F)

    def test_improvement_honest(self):
        self.assertTrue(self.F["trim_applied"])
        self.assertIsNotNone(self.F["v56_mae_px"])
        self.assertGreater(self.F["improvement_px"], 5.0)
        self.assertAlmostEqual(
            self.F["mae_px"] + self.F["improvement_px"],
            self.F["v56_mae_px"], delta=0.002)
        self.assertGreater(self.F["over_contour_rows"], 0)  # 不藏瑕疵


class TestProducts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.H = text("docs/deer_skeleton.html")
        cls.O = text("docs/deer_skeleton/overlay.svg")

    def test_overlay(self):
        self.assertIn("原图轮廓", self.O)
        self.assertGreaterEqual(self.O.count("<polyline"), 4)
        self.assertIn("#3b6ea8", self.O)     # 原图蓝
        self.assertIn("#b07a45", self.O)     # 程序赭
        self.assertIn("stroke-dasharray", self.O)  # 蓝部件虚线

    def test_page_sections(self):
        for s in ("对照原图", "三维立体模型", "总装三视", "部件角度册",
                  "固定骨架表", "19", "7", "skeleton.json"):
            self.assertIn(s, self.H)
        self.assertEqual(self.H.count("<canvas"), 1)
        self.assertEqual(self.H.count("data:image/svg+xml;base64,"), 3)
        self.assertEqual(self.H.count("data:image/jpeg;base64,"), 3)

    def test_b132_inline_model(self):
        m = re.search(r"const M=(\{.*?\});\n", self.H, re.S)
        self.assertIsNotNone(m)
        d = json.loads(m.group(1))
        c = j("examples/v57/case.json")
        self.assertEqual(len(d["parts"]), 19)
        self.assertEqual(d["parts"][0]["v"][:6], c["parts"][0]["verts"][:6])
        # 明确不是上一轮未锚定的骨架
        v56 = j("examples/v56/case.json")
        self.assertNotEqual(d["parts"][0]["v"][:6],
                            v56["parts"][0]["verts"][:6])

    def test_offline_and_wired(self):
        self.assertTrue(j("examples/v57/manifest.json")[
            "products"]["page"]["offline"]["ok"])
        with open(os.path.join(ROOT, "Makefile"), encoding="utf-8") as f:
            self.assertIn("skeleton:", f.read())
        self.assertIn("deer_skeleton.html", text("docs/index.html"))


if __name__ == "__main__":
    unittest.main()
