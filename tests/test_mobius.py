#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 62 轮：莫比乌斯 = 线阵相位场；单侧单边由接法给出。"""
import json
import math
import os
import sys
import unittest
import xml.etree.ElementTree as ET

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import mobius_line as ml  # noqa: E402
import circle_limit as clim  # noqa: E402
import wire3d  # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestMobiusLine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.D = j("examples/v63/mobius_line.json")
        cls.M = j("examples/v63/manifest.json")

    def test_claim_geometry_layer(self):
        g = self.D["geometry_layer"]
        self.assertEqual(self.D["kind"], "mobius_as_line_phase_field")
        self.assertTrue(g["no_surface_entity"])
        self.assertTrue(g["no_new_vertex_type"])
        self.assertIn("2π·i/seg", g["only"])
        self.assertIn("twist", g["single_variable"])
        self.assertIn("φ(t)=twist·t/2", self.D["reading"])

    def test_seg_from_existing_criteria(self):
        """密度不因「莫比乌斯很特别」拍脑袋，沿用两把尺。"""
        d = self.D["seg_decision"]
        self.assertEqual(d["seg"], 184)
        self.assertEqual(d["seg_star_circle"],
                         clim.seg_star(ml.R_EFF))
        self.assertEqual(d["seg"], max(d["seg_star_circle"],
                                       d["seg_near_square"]))
        self.assertLessEqual(d["chord"], ml.CHORD_TOL)
        self.assertTrue(d["near_square"])
        self.assertAlmostEqual(d["chord"],
                               clim.chord(ml.R_EFF, d["seg"]), places=5)
        self.assertEqual(d["extra_cols"], d["seg"] - d["seg_star_circle"])
        self.assertIn("近方网格", d["note"])

    def test_line_array_formula(self):
        V = ml.line_array(ml.ROWS, self.D["world"]["seg"], 1.0)
        self.assertEqual(V.shape, (30, 184, 3))
        # 与解析式逐点一致（t=2πi/seg, φ=twist·t/2）
        seg = V.shape[1]
        for j, i in ((0, 0), (15, 40), (29, seg - 1)):
            t = 2 * math.pi * i / seg
            u = j / (ml.ROWS - 1) - 0.5
            phi = 1.0 * t / 2
            rr = ml.R + u * ml.W * math.cos(phi)
            want = np.array([rr * math.sin(t), u * ml.W * math.sin(phi),
                             rr * math.cos(t)])
            np.testing.assert_allclose(V[j, i], want, atol=1e-8)

    def test_single_variable(self):
        c = self.D["compare"]
        self.assertTrue(c["single_variable_ok"])
        self.assertEqual(c["ordinary_loop"]["twist"], 0.0)
        self.assertEqual(c["mobius"]["twist"], 1.0)
        steps = self.D["steps"]
        self.assertEqual(len({s["vertices"] for s in steps}), 1)
        self.assertEqual(len({s["chord"] for s in steps}), 1)
        self.assertEqual(len({s["aspect"] for s in steps}), 1)
        # 相位场只改坐标，不改顶点数；逐档 sha 不同
        self.assertEqual(len({s["sha256_verts"] for s in steps}), len(steps))

    def test_topology_jump(self):
        c = self.D["compare"]
        self.assertEqual(c["ordinary_loop"]["boundary_loops"], 2)
        self.assertEqual(c["mobius"]["boundary_loops"], 1)
        self.assertAlmostEqual(c["ordinary_loop"]["normal_dot"], 1.0, places=2)
        self.assertAlmostEqual(c["mobius"]["normal_dot"], -1.0, places=2)
        m = next(s for s in self.D["steps"] if s["twist"] == 1.0)
        self.assertTrue(m["boundary"]["single_boundary"])
        self.assertTrue(m["normal"]["orientation_reversing"])
        self.assertEqual(m["boundary"]["nodes_per_loop"],
                         m["boundary"]["boundary_edge_nodes"])
        self.assertAlmostEqual(m["phase_accum"], math.pi, places=5)

    def test_seam_pairing_is_correct_not_relaxed(self):
        c = next(s for s in self.D["steps"] if s["twist"] == 0.0)
        m = next(s for s in self.D["steps"] if s["twist"] == 1.0)
        self.assertIn("j↔j", c["seam"]["pairing"])
        self.assertIn("j↔rows−1−j", m["seam"]["pairing"])
        for s in (c, m):
            self.assertTrue(s["seam"]["closed"])
            self.assertGreaterEqual(s["seam"]["seam_ratio"], 0.68)
            self.assertLessEqual(s["seam"]["seam_ratio"], 1.21)
            self.assertIn(wire3d.closure_ratio(
                ml.line_array(ml.ROWS, self.D["world"]["seg"], 0.0))["judge"],
                s["seam"]["judge"])

    def test_middle_steps_are_phase_diagrams(self):
        mids = [s for s in self.D["steps"]
                if s["twist"] not in (0.0, 1.0)]
        self.assertEqual(len(mids), 3)
        for s in mids:
            self.assertFalse(s["closed_line_array"])
        self.assertEqual([s["twist"] for s in self.D["steps"]],
                         ml.TWIST_STEPS)

    def test_upvessel_honest(self):
        u = self.D["upvessel"]
        self.assertEqual(u["status"], "不适用")
        self.assertIsNone(u["unwrap_ratio"])
        self.assertIsNone(u["zero_distortion_canvas"])
        self.assertIn("不可单值零畸变展开", u["reason"])
        self.assertIn("不是单值 UV", u["double_cover_canvas"]["note"])

    def test_products_and_wired(self):
        with open(os.path.join(ROOT, "docs/mobius_phase.svg"),
                  encoding="utf-8") as f:
            ET.fromstring(f.read())
        with open(os.path.join(ROOT, "docs/mobius_line.html"),
                  encoding="utf-8") as f:
            h = f.read()
        for s in ("不规则，也是线的多样变化", "相位场", "边界环",
                  "深刻理解", "data:image/svg+xml;base64,",
                  "S.twist.toFixed(2)", "不适用", "相图"):
            self.assertIn(s, h)
        self.assertTrue(self.M["products"]["page"]["offline"]["ok"])
        self.assertTrue(self.M["geometry_unchanged"])
        self.assertTrue(self.M["registry_130_untouched"])
        with open(os.path.join(ROOT, "Makefile"), encoding="utf-8") as f:
            self.assertIn("mobius:", f.read())
        with open(os.path.join(ROOT, "docs/index.html"),
                  encoding="utf-8") as f:
            self.assertIn("mobius_line.html", f.read())
        for bad in ("ghp_", "GITHUB_TOKEN=", "Bearer "):
            self.assertNotIn(bad, h)


if __name__ == "__main__":
    unittest.main()
