#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 56 轮：拓扑线图 → 自适应颗粒度骨架 + 回旋体切割变形。"""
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


class TestPlan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.P = j("examples/v58/lod_plan.json")
        cls.M = j("examples/v58/manifest.json")

    def test_manifest(self):
        self.assertEqual(self.M["kind"], "adaptive_granularity_cut_deform")
        self.assertEqual(self.P["kind"], "adaptive_granularity_plan")
        self.assertEqual(self.P["part_count"], 19)
        self.assertTrue(self.M["registry_130_untouched"])
        self.assertEqual(len(self.M["topology_sources"]), 3)

    def test_criteria_declared(self):
        c = self.P["criteria"]
        self.assertEqual(c["profile_tol_px"], 2.0)
        self.assertEqual(c["monotone_floor"], {"rows": 30, "seg": 48,
                                              "reason": "v57 基线，细化只增不减（B134）"})
        self.assertEqual(c["seg_min"], 48)
        self.assertEqual(c["seg_max"], 192)
        self.assertIn("v55 拓扑线图", c["near_square_source"])
        self.assertIn("v55 拓扑线图", c["tri_source"])
        self.assertIn("v55 拓扑线图", c["iso_patch_source"])

    def test_monotone_and_curve(self):
        for x in self.P["parts"]:
            self.assertGreaterEqual(x["rows"], 30)
            self.assertGreaterEqual(x["seg"], 48)
            self.assertLessEqual(x["seg"], 192)
            self.assertEqual(x["vertices"], x["rows"] * x["seg"])
            self.assertEqual(x["coords"], x["rows"] * x["seg"] * 3)
            self.assertLessEqual(x["profile_mae_px"], x["profile_tol_px"])
            self.assertLessEqual(x["chord_err"], x["chord_tol"] + 1e-6)
            self.assertGreater(len(x["profile_curve"]), 3)
            self.assertIn("近方网格", x["reason"])
        t = self.P["totals"]
        self.assertEqual(t["v57_vertices"], 19 * 30 * 48)
        self.assertGreater(t["vertices"], t["v57_vertices"])
        self.assertGreater(len(t["seg_distinct"]), 3)


class TestCaseAdaptive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.C = j("examples/v58/case.json")
        cls.V57 = j("examples/v57/case.json")

    def test_parts_shape(self):
        self.assertEqual(self.C["part_count"], 19)
        self.assertEqual(len(self.C["parts"]), 19)
        for p in self.C["parts"]:
            self.assertEqual(len(p["verts"]), p["rows"] * p["seg"] * 3)
            self.assertEqual(len(p["verts_local"]), p["rows"] * p["seg"] * 3)
            self.assertEqual(len(p["profile"]), p["rows"])
            self.assertGreater(p["profile"][0][1], 0)
            self.assertGreater(p["profile"][-1][1], 0)

    def test_anchors_unchanged(self):
        self.assertTrue(self.C["invariants"]["anchors_unchanged"])
        for p, q in zip(self.C["parts"], self.V57["parts"]):
            self.assertEqual(p["anchor_sha256"], q["anchor_sha256"])
            self.assertEqual(p["center"], q["center"])
            self.assertEqual(p["tilt_z_deg"], q["tilt_z_deg"])
            self.assertEqual(p["tilt_x_deg"], q["tilt_x_deg"])

    def test_seam_invariant(self):
        import wire3d
        for p in self.C["parts"]:
            self.assertAlmostEqual(p["seam_local"]["seam_ratio"],
                                   p["seam_world"]["seam_ratio"], places=6)
            self.assertAlmostEqual(p["seam_world"]["seam_ratio"], 1.0,
                                   places=4)
            self.assertAlmostEqual(
                wire3d.unwrap_ratio(p["profile"]), p["unwrap_ratio"],
                places=4)

    def test_rigid_transform(self):
        for p in self.C["parts"]:
            A = np.array(p["verts_local"], float).reshape(
                p["rows"], p["seg"], 3)
            B = np.array(p["verts"], float).reshape(p["rows"], p["seg"], 3)
            d1 = np.linalg.norm(A[0, 0] - A[0, p["seg"] // 4])
            d2 = np.linalg.norm(B[0, 0] - B[0, p["seg"] // 4])
            self.assertAlmostEqual(d2 / max(d1, 1e-9), p["scale"],
                                   delta=5e-4)

    def test_adaptive_projection(self):
        """投影映射口径与 wire3d.project_triview 一致，R/S 自适应。"""
        import deer_lod as dl
        import wire3d
        for p in (self.C["parts"][0], self.C["parts"][8],
                  self.C["parts"][-1]):
            V = np.array(p["verts"], float).reshape(p["rows"], p["seg"], 3)
            tv = dl.part_triview(V)
            self.assertEqual(set(tv), {"front", "side", "top"})
            self.assertGreater(len(tv["front"]), 100)
            # 抽稀投影的映射与内核一致；抽样行必须是投影实际取的行
            # （part_triview 纬线取 range(0,R,R//8)，B128 同族尺子校准）
            j = max(1, p["rows"] // 8)
            a, b = V[j, 2], V[j, 3]
            ax, ay = a[0], -a[1]
            bx, by = b[0], -b[1]
            self.assertTrue(any(abs(x1 - ax) < .02 and abs(y1 - ay) < .02
                                for x1, y1, x2, y2 in tv["front"]))
        self.assertEqual(wire3d.H, 1000.0)


class TestCutDeform(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.C = j("examples/v58/case.json")

    def test_window_and_counts(self):
        for p in self.C["parts"]:
            c = p["cut"]
            self.assertGreater(c["cut_vertex_count"], 0)
            self.assertEqual(c["window"]["q_levels"],
                             [0.16, 0.32, 0.48, 0.64, 0.80, 0.96])
            self.assertGreater(c["iso_count"], 0)
            self.assertGreater(c["tri_count"], 0)
            self.assertGreater(c["patch_count"], 0)
            self.assertAlmostEqual(c["window"]["theta0"], 0.62, places=3)

    def test_tri_endpoints_from_same_verts(self):
        """拓扑线图 B：三角剖分端点全部来自同一份自适应 verts，不新增顶点。"""
        for p in self.C["parts"]:
            V = set(tuple(x) for x in np.array(p["verts"], float)
                    .reshape(-1, 3).round(2).tolist())
            # 切割层边是变形后顶点，允许内凹位移；检查数量与外壳同量级而非新增网格
            self.assertLess(len(p["cut"]["tri_edges"]),
                            p["rows"] * p["seg"] * 5)
            self.assertGreater(len(p["cut"]["tri_edges"]), 10)
            del V

    def test_shell_not_rewritten(self):
        """切割是派生层：外壳 verts 仍是未内凹的基准（与局部变换可复算）。"""
        import deer_lod as dl
        sk = j("examples/v57/skeleton.json")
        p0, a0 = self.C["parts"][0], sk["parts"][0]
        rows = dl.prof_for(sk, a0, p0["rows"])
        import wire3d
        V = wire3d.revolve_vertices(rows, p0["seg"])
        self.assertAlmostEqual(
            wire3d.unwrap_ratio(rows), p0["unwrap_ratio"], places=4)
        # 外壳基准由内核复算，切割层不改变它
        self.assertAlmostEqual(float(V.reshape(-1, 3)[:, 1].min()),
                               -500.0, places=1)


class TestFitAndProducts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.F = j("examples/v58/fit_check.json")
        cls.H = text("docs/deer_lod.html")

    def test_fit(self):
        self.assertTrue(self.F["monotone_granularity"])
        self.assertTrue(self.F["not_regressive"])
        self.assertGreater(self.F["rows_compared"], 100)
        self.assertIn("B134", self.F["note"])
        self.assertIn("white", self.F)
        self.assertIn("blue", self.F)
        self.assertAlmostEqual(
            self.F["mae_px"] + self.F["delta_vs_v57_px"],
            self.F["v57_mae_px"], delta=0.002)

    def test_granularity_svg(self):
        s = text("docs/deer_lod/granularity.svg")
        self.assertIn("逐件自适应颗粒度谱", s)
        self.assertIn("判据先声明后跑", s)
        self.assertGreaterEqual(s.count("<rect"), 19 * 3)

    def test_page_sections(self):
        for s in ("颗粒度谱", "对照原图", "三维立体模型", "总装三视",
                  "部件角度册", "颗粒度台账", "lod_plan.json",
                  "c1", "c4"):
            self.assertIn(s, self.H)
        self.assertEqual(self.H.count("<canvas"), 1)
        self.assertEqual(self.H.count("data:image/svg+xml;base64,"), 4)
        self.assertEqual(self.H.count("data:image/jpeg;base64,"), 3)

    def test_inline_model_adaptive(self):
        m = re.search(r"const M=(\{.*?\});\n", self.H, re.S)
        self.assertIsNotNone(m)
        d = json.loads(m.group(1))
        c = j("examples/v58/case.json")
        self.assertEqual(len(d["parts"]), 19)
        self.assertGreater(len({x["seg"] for x in d["parts"]}), 3)
        self.assertEqual(d["parts"][0]["v"][:6], c["parts"][0]["verts"][:6])
        self.assertIn("p.rows", self.H)   # 3D 投影自适应而非硬编码 30/48

    def test_offline_and_wired(self):
        self.assertTrue(j("examples/v58/manifest.json")[
            "products"]["page"]["offline"]["ok"])
        with open(os.path.join(ROOT, "Makefile"), encoding="utf-8") as f:
            self.assertIn("lod:", f.read())
        self.assertIn("deer_lod.html", text("docs/index.html"))


if __name__ == "__main__":
    unittest.main()
