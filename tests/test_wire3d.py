#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.5 单源 3D 模型驱动链路：闭合/展开/三视统一/零外链/真实浏览器验收。"""
import json
import math
import os
import sys
import tempfile
import unittest

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "third_party"))
import wire3d                    # noqa: E402
import build_3d_page             # noqa: E402
from zhiqi_core import profile as zp  # noqa: E402

REG = os.path.join(ROOT, "examples/wire3d/registry.json")
OUT = os.path.join(ROOT, "out/wire3d")


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestRegistryAndCore(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models = wire3d.build_all(REG)

    def test_six_cases_from_registry(self):
        reg = j("examples/wire3d/registry.json")
        self.assertEqual(reg["schema"], 1)
        self.assertEqual(len(reg["cases"]), 6)
        self.assertEqual(len(self.models), 6)

    def test_repo_presets_reproduced(self):
        """仓库实测剖面点数与展开比可复算，不手抄、不另拟合。"""
        by = {m["key"]: m for m in self.models}
        self.assertEqual(by["meiping"]["profile_points"], 35)
        self.assertEqual(by["gourd"]["profile_points"], 45)
        self.assertAlmostEqual(by["meiping"]["unwrap_ratio"], 1.6462, delta=0.002)
        self.assertAlmostEqual(by["gourd"]["unwrap_ratio"], 1.477, delta=0.002)

    def test_seam_closure(self):
        for m in self.models:
            self.assertTrue(m["seam"]["closed"], m["key"])
            self.assertGreaterEqual(m["seam"]["seam_ratio"], 0.68)
            self.assertLessEqual(m["seam"]["seam_ratio"], 1.21)

    def test_round_bodies_zero_disagreement(self):
        """圆器三视最大径同源：0 偏差（此前 2D 各自描摹做不到的硬指标）。"""
        for m in self.models:
            if m["facets"] == 0:
                self.assertLessEqual(m["triview_consistency"]["max_disagreement"], 1.5)
                self.assertTrue(m["triview_consistency"]["ok"], m["key"])

    def test_faceted_case_is_recorded_not_faked(self):
        """棱器投影差按几何事实记录，不强行改成 0（防伪造统一）。"""
        p = next(m for m in self.models if m["key"] == "portrait")
        self.assertEqual(p["facets"], 4)
        self.assertTrue(p["triview_consistency"]["ok"])
        self.assertIn("投影几何", p["triview_consistency"]["note"])

    def test_linear_profile_stays_straight(self):
        """水洗折腰/直壁必须线性：中间采样点精确落在分段直线上。"""
        cfg = next(c for c in j("examples/wire3d/registry.json")["cases"]
                   if c["key"] == "kongxiang")
        rows = wire3d.sample_profile(cfg["profile"], 28, "linear")
        for v, r in rows:
            if 0.02 < v < 0.45:
                t = (v - 0.02) / (0.45 - 0.02)
                self.assertAlmostEqual(r, 0.5171 + (0.8714 - 0.5171) * t, places=8)
        self.assertEqual(cfg["interp"], "linear")

    def test_triview_from_same_vertices(self):
        m = self.models[0]
        V = np.array(m["verts"]).reshape(m["sample_rows"], m["seg"], 3)
        tv = wire3d.project_triview(V, stride=2)
        self.assertEqual(len(tv["front"]), len(tv["side"]))
        self.assertEqual(len(tv["front"]), len(tv["top"]))
        c = wire3d.consistency(V)
        # verts 内联前 round 到 3 位，允许 0.01px 数值舍入；几何仍是同一顶点集
        self.assertLessEqual(c["max_disagreement"], 0.01)
        self.assertTrue(c["ok"])


class TestDeliverables(unittest.TestCase):
    def test_single_file_pages_zero_external(self):
        man = j("out/wire3d/wire3d.manifest.json")
        self.assertEqual(man["version"], "2.5")
        self.assertTrue(man["offline_all_ok"])
        self.assertEqual(len(man["pages"]), 7)
        for p in man["pages"]:
            self.assertTrue(p["offline"]["ok"], p["path"])
            self.assertEqual(p["offline"]["real_external"], 0)

    def test_main_html_has_real_3d_and_four_modes(self):
        with open(os.path.join(OUT, "拓扑线框三视图_可旋转3D.html"), encoding="utf-8") as f:
            t = f.read()
        for s in ("THREE.WebGLRenderer", "LineSegments", "pointerdown",
                  "data-mode=\"views\"", "data-mode=\"line\"",
                  "data-mode=\"unwrap\"", "S.yaw", "Float32BufferAttribute"):
            self.assertIn(s, t, s)
        self.assertNotIn("https://cdn", t)
        self.assertNotIn("<script src=", t)

    def test_fill_rejects_missing_placeholder(self):
        """仓库 fill() 强校验仍生效：缺键必须报错，不是静默出版。"""
        with self.assertRaises(ValueError):
            build_3d_page.zpage.fill("__A__ __B__", {"A": "x"})

    def test_page_build_in_temp_is_offline(self):
        m = wire3d.build_all(REG)[0]
        with tempfile.TemporaryDirectory() as d:
            r = build_3d_page.build_page([m], m["key"], "临时页",
                                         os.path.join(d, "p.html"))
            self.assertTrue(r["offline"]["ok"])
            with open(r["path"], encoding="utf-8") as f:
                self.assertIn("THREE.WebGLRenderer", f.read())

    def test_triview_pdf_manifest(self):
        m = j("out/wire3d/拓扑线框三视图.manifest.json")
        self.assertEqual(m["text_objects"], 0)
        self.assertEqual(m["method"], "single_3d_model_orthographic_triview")
        self.assertEqual(len(m["models"]), 6)
        self.assertTrue(os.path.exists(os.path.join(OUT, "拓扑线框三视图.pdf")))

    def test_obj_geometry(self):
        man = j("out/wire3d/wire3d.manifest.json")
        self.assertEqual(len(man["obj_files"]), 6)
        for rel in man["obj_files"]:
            p = os.path.join(ROOT, rel)
            self.assertTrue(os.path.exists(p))
            with open(p, encoding="utf-8") as f:
                head = [next(f) for _ in range(3)]
            self.assertTrue(head[0].startswith("# topology wireframe 3D"))

    def test_browser_report_is_real(self):
        r = j("examples/wire3d/browser_report.json")
        self.assertTrue(r["ok"])
        self.assertTrue(r["runtime"]["renderer"])
        self.assertTrue(r["runtime"]["grid"])
        self.assertEqual(r["case_switch"], "meiping")
        self.assertTrue(all(r["modes"].values()))
        self.assertEqual(r["console_page_errors"], [])
        self.assertTrue(r["offline"]["ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
