#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 59 轮：鹿项目设计升级（一型六相 + 象层兑现 + 四阶段）。"""
import hashlib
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


class TestSixPhases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.C = j("examples/v61/case.json")
        cls.M = j("examples/v61/manifest.json")
        cls.V60 = j("examples/v60/case.json")

    def test_manifest(self):
        self.assertEqual(self.M["kind"], "design_upgrade_six_phases")
        self.assertEqual(self.C["kind"], "design_upgrade_six_phases")
        self.assertEqual(len(self.C["phases"]), 6)
        self.assertEqual(self.M["phases"],
                         ["素白瓷", "青花", "釉里红", "汝窑开片",
                          "描金", "几何彩陶"])
        self.assertTrue(self.M["registry_130_untouched"])
        self.assertIn("yaw0.35", self.C["view_suffix"])

    def test_single_variable(self):
        """六相只换色相与装饰：几何一份，逐件与 v60 完全一致。"""
        self.assertEqual(self.C["part_count"], self.V60["part_count"])
        for p, q in zip(self.C["parts"], self.V60["parts"]):
            self.assertEqual(p["v_design"], q["v_design"])
            self.assertEqual(p["pattern_edges"], q["pattern_edges"])
            self.assertEqual(p["iso"], q["iso"])
        for ph in self.C["phases"]:
            self.assertTrue(set(("body", "ink", "cut", "xiang", "orn"))
                            <= set(ph))
            for k in ("lat", "verts", "grid", "v_design"):
                self.assertNotIn(k, ph)
            self.assertTrue(ph["ink"].startswith("#"))
        # 色相互异
        self.assertEqual(len({x["ink"] for x in self.C["phases"]}), 6)

    def test_view_suffix_written(self):
        """视角光线写死同一后缀（单变量原则）。"""
        self.assertEqual(self.C["view_suffix"],
                         "yaw0.35_pitch0.12_light_fixed")


class TestLocks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.L = j("examples/v61/locks.json")
        cls.V59 = j("examples/v59/case.json")

    def test_fields_declared(self):
        self.assertEqual(self.L["fields"],
                         ["sha256_verts", "unwrap_ratio", "seam_ratio",
                          "watertight", "center", "rows_design", "seg"])
        self.assertIn("逐条点名", self.L["principle"])
        self.assertEqual(self.L["view_suffix"],
                         "yaw0.35_pitch0.12_light_fixed")

    def test_locks_match_v59(self):
        """锁定项逐条点名，且逐件 sha256 与 v59 可复算一致。"""
        self.assertEqual(len(self.L["parts"]), 19)
        self.assertTrue(self.L["all_match_v59"])
        for x, q in zip(self.L["parts"], self.V59["parts"]):
            self.assertTrue(x["sha256_matches_v59"])
            h = hashlib.sha256(np.array(q["v_design"],
                                        dtype=np.float64).tobytes()).hexdigest()
            self.assertEqual(x["sha256_verts"], h)
            self.assertAlmostEqual(x["unwrap_ratio"],
                                   q["unwrap_ratio_design"], places=4)
            self.assertAlmostEqual(x["seam_ratio"], 1.0, places=4)
            self.assertTrue(x["watertight"])
            self.assertEqual(x["rows_design"], q["rows_design"])
            self.assertEqual(x["seg"], q["seg"])
            self.assertEqual(x["center"], q["center"])


class TestStages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.S = j("examples/v61/stages.json")

    def test_four_stages(self):
        self.assertEqual(self.S["stage_count"], 4)
        self.assertEqual([x["name"] for x in self.S["stages"]],
                         ["取证", "判形", "上纹", "成器"])
        for x in self.S["stages"]:
            self.assertGreater(len(x["evidence"]), 0)
            self.assertGreater(len(x["rule"]), 10)
            self.assertGreater(len(x["verdict"]), 5)
            self.assertGreater(len(x["sha256"]), 0)
            for v in x["sha256"].values():
                self.assertEqual(len(v), 64)

    def test_evidence_sha_live(self):
        """证据 sha256 必须与当前文件一致（不是写死的旧值）。"""
        for x in self.S["stages"]:
            for rel, h in x["sha256"].items():
                p = os.path.join(ROOT, rel.split("#")[0])
                self.assertTrue(os.path.isfile(p))
                with open(p, "rb") as f:
                    self.assertEqual(hashlib.sha256(f.read()).hexdigest(), h)


class TestXiangAnchors(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.A = j("examples/v61/xiang_anchors.json")
        cls.C = j("examples/v61/case.json")

    def test_measured_not_hand_typed(self):
        """B144：相对窗 + 通道自适应，逐窗落命中数可复算。"""
        self.assertEqual(self.A["caliber"],
                         "骨架口径 616×1014（measurements.json 同口径）")
        self.assertEqual(len(self.A["windows"]), 6)
        for w in self.A["windows"]:
            self.assertIn("rel", w)
            self.assertIn("box_abs_px", w)
            self.assertEqual(len(w["box_abs_px"]), 4)
            self.assertIn("channel_hits", w)
            self.assertIn("channel_selected", w)
            self.assertIn("channel_adaptive_used", w)
            self.assertGreater(w["measured_pixels"], 0)
            self.assertGreaterEqual(w["channel_hits"].get(
                w["channel_selected"], 0), 8)
            for a in w["anchors"]:
                self.assertGreaterEqual(a["v_arc"], 0.0)
                self.assertLessEqual(a["v_arc"], 1.0)
                self.assertGreaterEqual(a["theta_deg"], -90)
                self.assertLessEqual(a["theta_deg"], 90)
                self.assertGreater(a["hits"], 0)
        # 语义通道优先，只有 1 窗触发兜底
        self.assertEqual(sum(1 for w in self.A["windows"]
                             if w["channel_adaptive_used"]), 1)

    def test_xiang_attached_not_geometry(self):
        """象层贴附相：线段端点在曲面外侧，v_design 未被改写。"""
        self.assertGreater(self.C["totals"]["xiang_segments"], 100)
        self.assertEqual(self.C["totals"]["xiang_segments"],
                         sum(len(v) for v in self.C["xiang_edges"].values()))
        v60 = j("examples/v60/case.json")
        self.assertEqual(self.C["parts"][0]["v_design"],
                         v60["parts"][0]["v_design"])
        for k, e in self.C["xiang_edges"].items():
            p = next(x for x in self.C["parts"] if x["key"] == k)
            V = np.array(p["v_design"], float)
            E = np.array(e, float).reshape(-1, 3)
            self.assertLessEqual(float(np.abs(E).max()),
                                 float(np.abs(V).max()) * 1.02 + 10)

    def test_fourth_class_not_faked(self):
        """第 4 类（真实曲率/叶形）如实登记为逼近，不伪造精确曲面。"""
        self.assertIn("逼近", self.A["not_geometric"])


class TestProducts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.H = text("docs/deer_upgrade.html")

    def test_materials_svg(self):
        s = text("docs/deer_upgrade/materials.svg")
        self.assertIn("一型六相", s)
        self.assertGreaterEqual(s.count("<polygon"), 6)
        for name in ("素白瓷", "青花", "釉里红", "汝窑开片",
                     "描金", "几何彩陶"):
            self.assertIn(name, s)
        self.assertGreater(s.count("<circle"), 40)

    def test_triview_svg(self):
        s = text("docs/deer_upgrade/triview.svg")
        self.assertIn("唯一结构基准", s)
        self.assertIn("正视", s)
        self.assertIn("侧视", s)
        self.assertIn("俯视", s)
        self.assertGreater(s.count("<line"), 1000)

    def test_page_sections(self):
        for s in ("一型六相", "三维立体模型", "唯一结构基准",
                  "锁定项逐条点名", "四阶段工程台账", "口径",
                  "d0", "d1", "d2", "d3", "m0", "m5"):
            self.assertIn(s, self.H)
        self.assertEqual(self.H.count("<canvas"), 1)
        self.assertEqual(self.H.count("data:image/svg+xml;base64,"), 2)

    def test_inline_model(self):
        m = re.search(r"const M=(\{.*?\});\n", self.H, re.S)
        self.assertIsNotNone(m)
        d = json.loads(m.group(1))
        c = j("examples/v61/case.json")
        self.assertEqual(len(d["parts"]), 19)
        self.assertEqual(len(d["phases"]), 6)
        self.assertTrue(all(x["pattern"] == y["pattern_edges"]
                            for x, y in zip(d["parts"], c["parts"])))
        self.assertTrue(all(x["xiang"] == c["xiang_edges"].get(
            x["key"], []) for x in d["parts"]))
        self.assertIn("const ph=M.phases[S.phase]", self.H)
        self.assertIn("if(S.doc>=1)", self.H)
        self.assertIn("if(S.doc>=3&&p.xiang.length)", self.H)
        self.assertIn("e.key.toLowerCase()==='m'", self.H)

    def test_offline_and_wired(self):
        self.assertTrue(j("examples/v61/manifest.json")[
            "products"]["page"]["offline"]["ok"])
        with open(os.path.join(ROOT, "Makefile"), encoding="utf-8") as f:
            self.assertIn("design-upgrade:", f.read())
        self.assertIn("deer_upgrade.html", text("docs/index.html"))


if __name__ == "__main__":
    unittest.main()
