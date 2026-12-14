#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 54 轮：分开回旋体（头/身/四肢/耳/鹿角/脚）。"""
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


class TestReading(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.M = j("examples/v56/manifest.json")

    def test_manifest(self):
        self.assertEqual(self.M["kind"], "separate_solids_of_revolution")
        self.assertEqual(self.M["part_count"], 19)
        self.assertEqual(len(self.M["groups"]), 7)
        self.assertEqual(self.M["rows"], 30)
        self.assertEqual(self.M["seg"], 48)
        self.assertTrue(self.M["registry_130_untouched"])

    def test_measurements_exist(self):
        d = j("examples/v56/measurements.json")
        self.assertEqual(set(d), {"front", "back", "side"})
        for k, v in d.items():
            self.assertEqual(len(v["white_bbox"]), 4)
            self.assertGreater(v["white_h"], 600)
            self.assertGreater(len(v["row_width"]), 40)
        self.assertAlmostEqual(self.M["measurements"]["px_to_world"],
                               1000.0 / 998.0, places=5)

    def test_references(self):
        self.assertEqual(len(self.M["references"]), 3)
        for r in self.M["references"]:
            self.assertTrue(os.path.exists(os.path.join(ROOT, r["frozen"])))
            self.assertTrue(os.path.exists(os.path.join(ROOT, r["display"])))
            self.assertEqual(len(r["frozen_sha256"]), 64)
        h = text("docs/deer_parts.html")
        self.assertEqual(h.count("data:image/jpeg;base64,"), 3)
        self.assertEqual(h.count("data:image/svg+xml;base64,"), 2)

    def test_non_revolved_declared(self):
        s = " ".join(self.M["non_revolved_features"])
        for kw in ("五官", "臂章", "描边", "多段回转体"):
            self.assertIn(kw, s)


class TestParts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.C = j("examples/v56/case.json")

    def test_part_shape(self):
        self.assertEqual(self.C["part_count"], 19)
        self.assertEqual(len(self.C["parts"]), 19)
        groups = [p["group"] for p in self.C["parts"]]
        self.assertEqual(groups.count("头"), 1)
        self.assertEqual(groups.count("身"), 1)
        self.assertEqual(groups.count("四肢"), 4)
        self.assertEqual(groups.count("耳"), 2)
        self.assertEqual(groups.count("鹿角"), 8)
        self.assertEqual(groups.count("脚"), 2)
        for p in self.C["parts"]:
            self.assertEqual(p["rows"], 30)
            self.assertEqual(p["seg"], 48)
            self.assertEqual(len(p["verts"]), 30 * 48 * 3)
            self.assertEqual(len(p["profile"]), 30)
            self.assertGreater(p["profile"][0][1], 0)   # 端点不收零
            self.assertGreater(p["profile"][-1][1], 0)

    def test_seam_invariant_under_rigid_transform(self):
        """展开比/接缝比在刚体变换前后不变（分体不破内核判据）。"""
        import wire3d
        for p in self.C["parts"]:
            self.assertAlmostEqual(p["seam_local"]["seam_ratio"],
                                   p["seam_world"]["seam_ratio"], places=6)
            self.assertAlmostEqual(p["seam_world"]["seam_ratio"], 1.0, places=4)
            self.assertTrue(0.68 <= p["seam_world"]["seam_ratio"] <= 1.21)
            rows = wire3d.sample_profile(p["profile"], 30, "linear")
            self.assertAlmostEqual(wire3d.unwrap_ratio(rows),
                                   p["unwrap_ratio"], places=4)

    def test_transform_is_rigid_plus_uniform_scale(self):
        """世界 verts 的局部距离 = 原距离 × 各向同性 scale。"""
        for p in self.C["parts"]:
            A = np.array(p["verts_local"], float).reshape(30, 48, 3)
            B = np.array(p["verts"], float).reshape(30, 48, 3)
            d1 = np.linalg.norm(A[0, 0] - A[0, 12])
            d2 = np.linalg.norm(B[0, 0] - B[0, 12])
            # 坐标落盘取 2 位小数，比例误差 ~1e-4 是量化噪声不是几何退化
            self.assertAlmostEqual(d2 / max(d1, 1e-9), p["scale"], delta=5e-4)
            d3 = np.linalg.norm(A[0, 0] - A[29, 0])
            d4 = np.linalg.norm(B[0, 0] - B[29, 0])
            self.assertAlmostEqual(d4 / max(d3, 1e-9), p["scale"], delta=5e-4)

    def test_center_and_scale(self):
        by = {p["key"]: p for p in self.C["parts"]}
        self.assertAlmostEqual(by["head"]["H_part"] / 1000.0,
                               by["head"]["scale"], places=5)
        self.assertEqual(by["head"]["center"][0], 0.0)
        self.assertEqual(by["arm_L"]["tilt_z_deg"], -8.0)
        self.assertEqual(by["ear_R"]["tilt_z_deg"], 65.0)
        self.assertEqual(by["antler_L_3"]["group"], "鹿角")
        self.assertEqual(by["antler_L_1"]["tilt_x_deg"], 6.0)
        self.assertEqual(by["antler_R_3"]["tilt_x_deg"], 44.0)
        self.assertEqual(self.C["parts"][0]["tilt_x_deg"], 0.0)
        self.assertEqual(by["tail"]["center"][2], -150.0)

    def test_unwrap_range(self):
        u = [p["unwrap_ratio"] for p in self.C["parts"]]
        self.assertAlmostEqual(min(u), 1.0053, places=3)
        self.assertAlmostEqual(max(u), 4.7498, places=3)
        self.assertEqual(self.C["invariants"] if "invariants" in self.C else
                         j("examples/v56/manifest.json")["invariants"][
                             "unwrap_range"], [round(min(u), 4), round(max(u), 4)])

    def test_light_projection_matches_wire3d_mapping(self):
        """抽稀投影的映射口径与 wire3d.project_triview 一致。"""
        import deer_parts as dp
        import wire3d
        p = self.C["parts"][0]
        V = np.array(p["verts"], float).reshape(30, 48, 3)
        a, b = V[8, 5], V[8, 6]
        f = {"front": lambda q: (q[0], -q[1]),
             "side": lambda q: (q[2], -q[1]),
             "top": lambda q: (q[0], q[2])}
        for k, ff in f.items():
            ax, ay = ff(a)
            bx, by = ff(b)
            seg = dp.part_triview(V)[k]
            self.assertTrue(any(abs(x1 - ax) < .01 and abs(y1 - ay) < .01 and
                                abs(x2 - bx) < .01 and abs(y2 - by) < .01
                                for x1, y1, x2, y2 in seg))
        self.assertEqual(wire3d.H, 1000.0)


class TestSVGAndPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.S = text("docs/deer_parts/triview.svg")
        cls.T = text("docs/deer_parts/parts_sheet.svg")
        cls.H = text("docs/deer_parts.html")

    def test_triview(self):
        for lb in ("正视（x, −y）", "侧视（z, −y）", "俯视（x, z）"):
            self.assertIn(lb, self.S)
        self.assertIn("19 个分开回旋体", self.S)
        self.assertGreater(self.S.count("<line"), 10000)
        self.assertIn('stroke="#1f8fd8"', self.S)

    def test_parts_sheet(self):
        self.assertEqual(self.T.count("角 z"), 19)
        self.assertEqual(self.T.count("展开比"), 19)
        for lb in ("正", "侧", "俯"):
            self.assertIn(">" + lb + "</text>", self.T)
        self.assertGreater(self.T.count("<line"), 10000)

    def test_page(self):
        for s in ("三视参考", "三维立体模型", "总装三视", "部件角度册",
                  "部件台账", "19", "7", "1.0000"):
            self.assertIn(s, self.H)
        self.assertEqual(self.H.count("<canvas"), 1)
        m = re.search(r"const M=(\{.*?\});\n", self.H, re.S)
        self.assertIsNotNone(m)
        d = json.loads(m.group(1))
        self.assertEqual(len(d["groups"]), 7)
        self.assertEqual(len(d["parts"]), 19)
        self.assertEqual(len(d["parts"][0]["v"]), 4320)
        self.assertTrue(all(x["on"] for x in d["parts"]))

    def test_offline_and_wired(self):
        self.assertTrue(j("examples/v56/manifest.json")[
            "products"]["page"]["offline"]["ok"])
        with open(os.path.join(ROOT, "Makefile"), encoding="utf-8") as f:
            self.assertIn("deer-parts:", f.read())
        self.assertIn("deer_parts.html", text("docs/index.html"))


if __name__ == "__main__":
    unittest.main()
