#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 53 轮：手持弧型磨砂触感层的拓扑三档。"""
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


class TestReading(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.M = j("examples/v55/manifest.json")

    def test_manifest(self):
        self.assertEqual(self.M["kind"], "touch_layer_topology_modes")
        self.assertIn("网格拓扑层", self.M["reading"])
        self.assertEqual(len(self.M["references"]), 3)
        self.assertTrue(self.M["registry_130_untouched"])

    def test_reference_readings(self):
        s = " ".join(x["reading"] for x in self.M["references"])
        for kw in ("等深线", "对角剖分", "曲面片", "不是洞", "非开孔"):
            self.assertIn(kw, s)

    def test_frozen_and_display(self):
        for r in self.M["references"]:
            self.assertTrue(os.path.exists(os.path.join(ROOT, r["frozen"])))
            self.assertEqual(len(r["frozen_sha256"]), 64)
            d = r["display"]
            self.assertTrue(os.path.exists(os.path.join(ROOT, d["path"])))
            self.assertEqual(d["bytes"], os.path.getsize(
                os.path.join(ROOT, d["path"])))
            self.assertIn("mask_box_px_src", d)
        h = text("docs/shouchi_topology.html")
        self.assertEqual(h.count("data:image/jpeg;base64,"), 3)
        self.assertEqual(h.count("data:image/svg+xml;base64,"), 1)


class TestShellAndModes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.C = j("examples/v55/case.json")
        cls.V = j("examples/v54/case.json")

    def test_shell_identical(self):
        self.assertTrue(self.C["shell_identical_to_v54"])
        self.assertEqual(self.C["verts"], self.V["verts"])
        self.assertEqual(self.C["sha256_verts"], self.C["sha256_v54_verts"])
        self.assertEqual(self.C["coords"], 4320)
        self.assertEqual(self.C["vertices"], 1440)
        self.assertEqual(self.C["unroll_ratio"], self.V["unroll_ratio"])
        self.assertEqual(self.C["seam_ratio"], self.V["seam_ratio"])

    def test_mode_params(self):
        m = self.C["modes"]
        self.assertEqual(m["A_iso_rings"]["rings"], 6)
        self.assertEqual(m["A_iso_rings"]["q_levels"],
                         [0.16, 0.32, 0.48, 0.64, 0.80, 0.96])
        self.assertEqual(m["B_tri_matte"]["tri_edges"], 1800)
        self.assertEqual(m["B_tri_matte"]["points"],
                         len(m["B_tri_matte"]["points_xyz"]))
        self.assertEqual(m["C_patch"]["edges"], len(m["C_patch"]["edge_list"]))

    def test_iso_rings_inside_window(self):
        """A 档等深环必须全部落在椭圆触感窗内。"""
        w = self.C["window"]
        for p in self.C["modes"]["A_iso_rings"]["edges"]:
            for x, y, z in p:
                th, v = math.atan2(x, z), 0.5 - y / 1000.0
                q = ((th - w["theta0"]) / w["a"]) ** 2 + ((v - w["v0"]) / w["b"]) ** 2
                self.assertLessEqual(q, 1.0 + 1e-3)

    def test_tri_uses_same_vertex_set(self):
        """B 档三角网端点必须全部来自外壳 verts，不新增顶点。"""
        verts = self.C["verts"]
        known = {(verts[k], verts[k + 1], verts[k + 2])
                 for k in range(0, len(verts), 3)}
        edges = self.C["modes"]["B_tri_matte"]["edges"]
        self.assertGreater(len(edges), 1000)
        for a, b in edges:
            self.assertIn(tuple(a), known)
            self.assertIn(tuple(b), known)

    def test_patch_attached_to_surface(self):
        """C 档弧面片点贴附杯身外侧：内凹量不超过声明的 DMAX。"""
        import shouchi_topology as st
        prof = [tuple(x) for x in self.V["profile"]]
        dmax = self.C["modes"]["C_patch"]["depth_max"]
        checked = 0
        for a, b in self.C["modes"]["C_patch"]["edge_list"]:
            for x, y, z in (a, b):
                th, v = math.atan2(x, z), 0.5 - y / 1000.0
                if not (0 <= v <= 1):
                    continue
                r = st.r_at(prof, v) * 1000.0
                rad = math.hypot(x, z)
                self.assertLessEqual(abs(r - rad), dmax + 8.0)
                checked += 1
        self.assertGreater(checked, 500)

    def test_deterministic(self):
        import shouchi_topology as st
        prof = [tuple(x) for x in self.V["profile"]]
        self.assertEqual(st.iso_rings(prof)[0][0],
                         self.C["modes"]["A_iso_rings"]["edges"][0][0])
        self.assertEqual(st.touch_points_compat(prof) if hasattr(
            st, "touch_points_compat") else st.sm.touch_points(prof),
            self.C["modes"]["B_tri_matte"]["points_xyz"])


class TestTriviewAndPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.S = text("docs/shouchi_topology/triview.svg")
        cls.H = text("docs/shouchi_topology.html")

    def test_triview_annotation(self):
        self.assertIn("非镂空", self.S)
        self.assertIn("拓扑三档为表现层", self.S)
        self.assertEqual(self.S.count("<polyline"), 2)
        self.assertGreater(self.S.count("<line"), 1000)

    def test_page_sections(self):
        for s in ("三张拓扑参考", "三维立体模型", "三视图", "三档参数",
                  "1440", "6", "2.1972", "1.0000", "读图结论"):
            self.assertIn(s, self.H)
        self.assertEqual(self.H.count("<canvas"), 1)
        for x in "ABC":
            self.assertIn('id="m%s"' % x, self.H)
        self.assertIn("e.key==='1'", self.H)
        self.assertIn("e.key==='3'", self.H)

    def test_model_inline(self):
        m = re.search(r"const M=(\{.*?\});\n", self.H, re.S)
        self.assertIsNotNone(m)
        d = json.loads(m.group(1))
        self.assertEqual(len(d["verts"]), 4320)
        self.assertGreater(len(d["A"]), 500)
        self.assertGreater(len(d["B"]), 1000)
        self.assertGreater(len(d["C"]), 1000)
        self.assertGreater(len(d["PTS"]), 1000)

    def test_offline_and_wired(self):
        self.assertTrue(j("examples/v55/manifest.json")[
            "products"]["page"]["offline"]["ok"])
        with open(os.path.join(ROOT, "Makefile"), encoding="utf-8") as f:
            self.assertIn("topology:", f.read())
        self.assertIn("shouchi_topology.html", text("docs/index.html"))


if __name__ == "__main__":
    unittest.main()
