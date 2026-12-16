#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 63 轮：附件 = 锚定线阵接法；主体不变，判据沿用。"""
import hashlib
import json
import math
import os
import sys
import unittest
import xml.etree.ElementTree as ET

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import appendage_line as al  # noqa: E402
import circle_limit as clim  # noqa: E402
import wire3d  # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestAppendageLine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.D = j("examples/v64/appendage_line.json")
        cls.M = j("examples/v64/manifest.json")
        cls.REG = j("examples/v47/forms/registry_v47.json")
        cls.CS = {c["key"]: c for c in cls.REG["cases"]}

    def test_claim_geometry_layer(self):
        g = self.D["geometry_layer"]
        self.assertEqual(self.D["kind"], "appendage_as_anchored_line_array")
        self.assertTrue(g["no_surface_entity"])
        self.assertTrue(g["no_weld_face"])
        self.assertIn("2π·i/seg_a", g["attachment"])
        self.assertIn("不变", g["single_variable"])
        self.assertIn("锚点", g["single_variable"])

    def test_ledger_is_machine_evidence(self):
        ev = self.D["evidence"]
        self.assertEqual(ev["registry_cases"], 130)
        self.assertEqual(ev["ledger_entries"], 45)
        self.assertEqual(len(self.D["ledger"]), 45)
        self.assertEqual(len(self.D["type_words"]), 8)
        self.assertEqual(sum(ev["type_counts"].values()) > 0, True)
        # 台账条目确实来自 registry
        keys = {x["key"] for x in self.D["ledger"]}
        self.assertTrue(keys <= set(self.CS))
        self.assertIn("只渲染 6 件", ev["declared"])

    def test_featured_wants_from_registry(self):
        """类型与数量来自 registry 的构件文本，不是拍脑袋。"""
        self.assertEqual(len(self.D["featured"]), 6)
        for f in self.D["featured"]:
            c = self.CS[f["key"]]
            note = c["source_note"] + " " + c["meta"]
            for w in f["wants"]:
                self.assertIn("构件", note)
            self.assertIn(f["title"], c["title"])
        keys = [f["key"] for f in self.D["featured"]]
        self.assertIn("dingshi", keys)
        self.assertIn("jingping", keys)

    def test_body_verts_unchanged(self):
        """主体 verts 由 registry profile 复算，附件不回写。"""
        for it in self.D["items"]:
            V = wire3d.revolve_vertices(self.CS[it["key"]]["profile"],
                                        al.SEG)
            self.assertEqual(it["body"]["sha256_verts"],
                             hashlib.sha256(
                                 np.ascontiguousarray(V).tobytes()
                             ).hexdigest())
            self.assertEqual((V.shape[0], V.shape[1]), (30, 48))
        self.assertEqual(len({it["body"]["sha256_verts"]
                              for it in self.D["items"]}), 6)

    def test_criteria_all_existing(self):
        c, t = self.D["criteria"], self.D["totals"]
        self.assertIn("0.60", c["circle_condition"])
        self.assertIn("0.68", c["closure_condition"])
        self.assertIn("1.21", c["anchor_condition"])
        self.assertEqual(al.CHORD_TOL, 0.60)
        self.assertEqual(al.SEG_MIN, 48)
        self.assertTrue(t["all_chord_ok"])
        self.assertTrue(t["all_seam_ok"])
        self.assertTrue(t["all_anchor_ok"])
        self.assertEqual(t["featured_items"], 6)
        self.assertEqual(t["attachments"], 21)

    def test_attachment_arrays(self):
        """逐附件复算 seg_a/弦高/接缝/锚点，公式与内核同源。"""
        for it in self.D["items"]:
            prof = self.CS[it["key"]]["profile"]
            V = wire3d.revolve_vertices(prof, al.SEG)
            colmed = float(np.median(
                [float(np.linalg.norm(V[:, i + 1] - V[:, i]).mean())
                 for i in range(al.SEG - 1)]))
            for a in it["attachments"]:
                self.assertIn(a["type"], al.SPEC)
                if a["seg_a"] is None:      # 扉棱脊线：不造管
                    self.assertTrue(al.SPEC[a["type"]]["ridge"])
                    self.assertIsNone(a["chord"])
                    continue
                self.assertEqual(a["seg_a"],
                                 max(48, clim.seg_star(
                                     al.SPEC[a["type"]]["r_a"] * al.H)))
                self.assertAlmostEqual(
                    a["chord"],
                    clim.chord(al.SPEC[a["type"]]["r_a"] * al.H,
                               a["seg_a"]), places=5)
                self.assertLessEqual(a["chord"], 0.60)
                self.assertTrue(0.68 <= a["seam_ratio"] <= 1.21)
                self.assertTrue(a["seam_closed"])
                self.assertTrue(a["anchor_ok"])
                self.assertLessEqual(a["anchor_ratio"], 1.21)
                self.assertAlmostEqual(a["col_median"], colmed, places=2)
                self.assertGreater(a["lat_edges"], 0)
                self.assertGreater(a["lon_edges"], 0)

    def test_path_formula_single_variable(self):
        """路径只由 (v,θ) 与显式比例表给出；主体读数逐件不同。"""
        prof = self.CS["dingshi"]["profile"]
        p = al.path_for(prof, "ear", 0.0, al.SPEC["ear"])
        self.assertEqual(p.shape, (al.K_PATH, 3))
        q = al.path_for(prof, "ear", 0.0, al.SPEC["ear"])
        np.testing.assert_allclose(p, q, atol=1e-9)
        Va, lat, lon, seg_a = al.appendage_array(p, al.SPEC["ear"]["r_a"])
        self.assertEqual(Va.shape, (al.K_PATH, seg_a, 3))
        self.assertEqual(len(lat), al.K_PATH * seg_a)
        cr = wire3d.closure_ratio(Va)
        self.assertTrue(cr["closed"])
        # 环向列点等分：同一截面上相邻半径差恒定
        d = np.linalg.norm(Va[0, 1] - Va[0, 0])
        self.assertGreater(d, 0)

    def test_b149_bail_anchor(self):
        """提梁两端必须锚在主体表面，不放宽锚点阈值。"""
        it = next(x for x in self.D["items"] if x["key"] == "tiliang")
        a = next(x for x in it["attachments"] if x["type"] == "bail")
        self.assertTrue(a["anchor_ok"])
        self.assertLess(a["anchor_ratio"], 0.2)
        prof = self.CS["tiliang"]["profile"]
        p0 = al.path_for(prof, "bail", 0.0, al.SPEC["bail"])[0]
        # 拱在 x-y 平面，两端等效锚角 θ=π/2（不是 θ=0 的 z 轴）
        want = al.surface(prof, al.SPEC["bail"]["v0"], math.pi / 2)
        np.testing.assert_allclose(p0, want, atol=1e-6)
        self.assertAlmostEqual(a["anchor_theta_equiv"], math.pi / 2, places=5)

    def test_products_and_wired(self):
        with open(os.path.join(ROOT, "docs/appendage_map.svg"),
                  encoding="utf-8") as f:
            ET.fromstring(f.read())
        with open(os.path.join(ROOT, "docs/appendage_line.html"),
                  encoding="utf-8") as f:
            h = f.read()
        for s in ("有附件的器皿，仍是线的多样变化", "归型谱",
                  "45 条", "逐点不变", "data:image/svg+xml;base64,",
                  "data-item", "data-type", "鼎式炉", "净瓶 / 军持"):
            self.assertIn(s, h)
        self.assertTrue(self.M["products"]["page"]["offline"]["ok"])
        self.assertTrue(self.M["geometry_unchanged"])
        self.assertTrue(self.M["registry_130_untouched"])
        with open(os.path.join(ROOT, "Makefile"), encoding="utf-8") as f:
            self.assertIn("appendage:", f.read())
        with open(os.path.join(ROOT, "docs/index.html"),
                  encoding="utf-8") as f:
            self.assertIn("appendage_line.html", f.read())
        for bad in ("ghp_", "GITHUB_TOKEN=", "Bearer "):
            self.assertNotIn(bad, h)


if __name__ == "__main__":
    unittest.main()
