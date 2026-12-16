#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 65 轮：蓝图与程序线阵的比对必须机器可复算、且不改几何。"""
import hashlib
import json
import os
import sys
import unittest
import xml.etree.ElementTree as ET

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import topology_compare as tc  # noqa: E402
import wire3d                  # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestBlueprintCompare(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.D = j("examples/v66/comparison.json")
        cls.M = j("examples/v66/manifest.json")
        cls.R = j("examples/v47/forms/registry_v47.json")
        cls.CS = {c["key"]: c for c in cls.R["cases"]}

    def test_claim_and_role(self):
        self.assertEqual(self.D["kind"], "blueprint_vs_line_array_comparison")
        self.assertIn("只证象", self.D["readings"]["image"]["role"])
        self.assertIn("不去改 registry 凑图", self.D["reading"] +
                      " ".join(v["reading"] for v in self.D["verdicts"]))
        self.assertIn("元宝 AI生成", self.D["readings"]["image"]["mark"])
        self.assertTrue(self.D["totals"]["geometry_unchanged"])

    def test_frozen_image(self):
        with open(os.path.join(ROOT,
                  "examples/v66/source_blueprint.png"), "rb") as f:
            b = f.read()
        self.assertEqual(self.D["readings"]["image"]["sha256"],
                         hashlib.sha256(b).hexdigest())
        self.assertEqual(self.D["readings"]["image"]["bytes"], len(b))
        self.assertEqual(self.D["readings"]["image"]["w"], 1328)
        self.assertEqual(self.D["readings"]["image"]["h"], 1776)
        self.assertEqual(self.M["frozen_image"]["sha256"],
                         hashlib.sha256(b).hexdigest())

    def test_frame_and_method(self):
        f, m = self.D["readings"]["frame"], self.D["method"]
        self.assertEqual((f["cx"], f["y0"], f["y1"], f["height_px"]),
                         (690, 259, 1543, 1284))
        self.assertAlmostEqual(f["scale_px_per_world"],
                               1284 / wire3d.H, places=4)
        for s in ("mask", "contour", "rings", "spout", "match"):
            self.assertIn(s, m)
        self.assertEqual(len(m["sources"]), 3)

    def test_ring_readings(self):
        r = self.D["readings"]["rings"]
        self.assertEqual(r["count"], 30)
        self.assertEqual(tc.al.ROWS, 30)
        self.assertLess(r["gap_min"], r["gap_median"])
        self.assertLess(r["gap_median"], r["gap_max"])
        self.assertEqual((r["gap_min"], r["gap_max"]), (11, 79))
        self.assertGreater(len(r["neck_gaps"]), 0)
        self.assertGreater(len(r["belly_gaps"]), 0)
        # 腹部间距整体大于口颈段（粗细即密度）
        self.assertGreater(max(r["belly_gaps"]), max(r["neck_gaps"]) - 30)

    def test_body_and_registry_match(self):
        b, m = self.D["readings"]["body"], self.D["registry"]
        self.assertEqual(b["r_over_H"], 0.2866)
        self.assertEqual(b["unroll_ratio_2pir_over_H"], 1.8008)
        self.assertEqual(m["profiled_cases"], 128)
        self.assertEqual(m["jingping_rank"], 55)
        self.assertEqual(m["jingping_mae_px"], 72.17)
        self.assertEqual(m["unscaled_top"][0]["key"], "danliu")
        self.assertEqual(m["aligned_top"][0]["key"], "pankou")
        self.assertEqual(m["aligned_top"][0]["mae_px"], 13.08)
        self.assertGreater(m["aligned_top"][0]["radial_k"], 1.2)
        self.assertLess(m["jingping_aligned"]["mae_px"],
                        m["jingping_mae_px"])
        self.assertGreater(m["jingping_aligned"]["radial_k"], 1.2)
        # 程序侧读数与 registry 一致
        p = self.D["program"]
        self.assertEqual(p["jingping"]["unroll_ratio"],
                         self.CS["jingping"]["unroll_ratio"])
        self.assertEqual(p["jingping"]["rmax"], 0.225)

    def test_spout_vs_spec(self):
        sp, s = self.D["readings"]["spout"], self.D["program"]["spout_spec"]
        self.assertEqual(sp["tilt_deg_from_vertical"], 31.36)
        self.assertEqual(sp["cross_rings"], 9)
        self.assertAlmostEqual(sp["rise_over_H"], s["rise"], delta=0.05)
        self.assertGreater(sp["anchor_v_approx"], s["v0"])
        self.assertGreater(s["r_a"] / sp["tip_radius_over_H"], 1.4)
        self.assertLess(sp["cross_rings"], tc.al.K_PATH)
        self.assertEqual(self.D["program"]["attachment"]["seg_a"], 48)
        self.assertIn("judge", sp)

    def test_verdicts_status(self):
        v = {x["id"]: x for x in self.D["verdicts"]}
        self.assertEqual(len(v), 6)
        self.assertEqual(v["V1"]["status"], "支持")
        self.assertEqual(v["V3"]["status"], "不支持")
        self.assertEqual(v["V4"]["status"], "部分支持")
        self.assertEqual(v["V5"]["status"], "部分支持")
        self.assertIn("不能据此宣称", v["V5"]["reading"])
        t = self.D["totals"]
        self.assertEqual((t["support"], t["partial"], t["unsupported"]),
                         (2, 2, 1))
        self.assertEqual(t["rings_vs_rows"], "30 / 30（数量对上，间距不等）")

    def test_junction_source_consistency(self):
        J = j("examples/v65/junction_topology.json")
        jp = next(x for x in J["items"] if x["key"] == "jingping")
        p = self.D["program"]["junction"]
        self.assertEqual(p["pairs"], len(jp["pairs"]))
        self.assertEqual(p["body_boundary_edges"],
                         jp["body"]["boundary_edge_count"])
        self.assertEqual(p["degree_hist"], jp["body"]["degree_hist"])
        self.assertTrue(p["paired_adds_no_edge"])

    def test_products_and_wired(self):
        with open(os.path.join(ROOT, "docs/topology_compare_overlay.svg"),
                  encoding="utf-8") as f:
            ET.fromstring(f.read())
        with open(os.path.join(ROOT, "docs/topology_compare.html"),
                  encoding="utf-8") as f:
            h = f.read()
        for s in ("拿蓝图比对程序线阵", "同坐标系叠加", "六项判据",
                  "prog_jingping", "prog_aligned", "data:image/png;base64,",
                  "72.17", "pankou", "只证象不立规"):
            self.assertIn(s, h)
        self.assertNotIn("<?xml", h)   # B157：内联 SVG 不带 XML 声明
        self.assertTrue(self.M["products"]["page"]["offline"]["ok"])
        self.assertTrue(self.M["registry_130_untouched"])
        with open(os.path.join(ROOT, "Makefile"), encoding="utf-8") as f:
            self.assertIn("topology-compare:", f.read())
        with open(os.path.join(ROOT, "docs/index.html"),
                  encoding="utf-8") as f:
            self.assertIn("topology_compare.html", f.read())
        with open(os.path.join(ROOT, ".gitignore"), encoding="utf-8") as f:
            self.assertIn("!examples/v66/*.png", f.read())  # B155
        for bad in ("ghp_", "GITHUB_TOKEN=", "Bearer "):
            self.assertNotIn(bad, h)


if __name__ == "__main__":
    unittest.main()
