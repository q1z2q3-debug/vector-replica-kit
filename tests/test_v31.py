#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.1：经典轨优先、文档锚点对齐、阶段闸门、AI 评议不采纳、成果回流主产物。"""
import json
import os
import sys
import unittest

import numpy as np
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import classical_forms as cf    # noqa: E402
import classical_gate as cg     # noqa: E402
import wire3d_ab                # noqa: E402
import build_3d_page_v31        # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestClassicalCanon(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fs = cf.all_classical()

    def test_fourteen_canonical_forms(self):
        self.assertEqual(len(self.fs), 14)
        keys = [f["key"] for f in self.fs]
        self.assertEqual(len(set(keys)), 14)
        for k in ("gang_long", "meiping_c", "yuhuchun"):
            self.assertIn(k, keys)     # 用户点名三件

    def test_every_form_has_full_dossier(self):
        for f in self.fs:
            self.assertTrue(f["era"] and f["features"] and f["family"], f["key"])
            self.assertEqual(len(f["profile"]), f["n"], f["key"])
            self.assertEqual(len(f["sha256"]), 64, f["key"])
            self.assertIn("生成推断", f["declaration"], f["key"])
            self.assertGreater(f["unroll_ratio"], 0.8, f["key"])
            self.assertLess(f["unroll_ratio"], 2.6, f["key"])
            self.assertTrue(750 <= f["zero_distortion_h_px"] <= 2100,
                            f["key"])

    def test_profiles_monotonic_and_positive(self):
        for f in self.fs:
            p = f["profile"]
            self.assertEqual(p[0][0], 0.0, f["key"])
            self.assertEqual(p[-1][0], 1.0, f["key"])
            self.assertTrue(all(p[i][0] < p[i + 1][0]
                                for i in range(len(p) - 1)), f["key"])
            self.assertTrue(all(r > 0 for _, r in p), f["key"])

    def test_unroll_ratio_matches_2pi_rmax(self):
        for f in self.fs:
            rmax = max(r for _, r in f["ctrl"])
            self.assertAlmostEqual(f["unroll_ratio"], 2 * np.pi * rmax,
                                   places=3, msg=f["key"])
            self.assertEqual(f["zero_distortion_h_px"],
                             int(round(2048 / f["unroll_ratio"])), f["key"])

    def test_doc_anchors_meiping_and_gourd(self):
        """用户文档给的 1.6462→1244 / 1.477→1387 必须自动对齐。"""
        self.assertEqual(cf._h_px(1.6462), 1244)
        self.assertEqual(cf._h_px(1.477), 1387)
        meiping = next(f for f in self.fs if f["key"] == "meiping_c")
        hulu = next(f for f in self.fs if f["key"] == "hulu_c")
        self.assertAlmostEqual(meiping["unroll_ratio"], 1.6462, places=3)
        self.assertAlmostEqual(hulu["unroll_ratio"], 1.477, places=2)
        self.assertEqual(meiping["zero_distortion_h_px"], 1244)
        self.assertEqual(hulu["zero_distortion_h_px"], 1387)

    def test_classical_shapes_are_distinct(self):
        """经典之间必须真的不同：大缸最宽、花觚喇叭口、葫芦双鼓。"""
        by = {f["key"]: f for f in self.fs}
        rmax = {k: max(r for _, r in v["ctrl"]) for k, v in by.items()}
        self.assertEqual(max(rmax, key=rmax.get), "gang_long")
        huagu = by["huagu_c"]["ctrl"]
        self.assertGreater(huagu[0][1] / max(r for _, r in huagu), .95)
        hulu = by["hulu_c"]["ctrl"]
        upper = max(r for v, r in hulu if v < .42)
        waist = min(r for v, r in hulu if .42 <= v <= .55)
        self.assertGreater(upper - waist, .03)

    def test_wall_png_and_review(self):
        p = os.path.join(ROOT, "examples/v31/assets/经典器型谱系墙.png")
        self.assertTrue(os.path.exists(p))
        with Image.open(p) as im:
            self.assertGreater(im.width, 900)
        self.assertEqual(len(cf.REVIEW), 2)
        self.assertEqual({r["key"] for r in cf.REVIEW},
                         {"meiping", "gourd"})


class TestGate(unittest.TestCase):
    def test_nine_checks_all_pass_and_innovation_not_started(self):
        g = cf.gate(cf.all_classical(), cf.REVIEW)
        self.assertEqual(len(g["checks"]), 9)
        self.assertTrue(all(g["checks"].values()))
        self.assertTrue(g["passed"])
        self.assertTrue(g["classical_done"])
        self.assertTrue(g["innovation_unlocked"])
        self.assertFalse(g["innovation_started_this_round"])
        self.assertIn("不启动创新", g["rule"])


class TestAdoptionGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = cg.evaluate()

    def test_same_extractor_same_layout(self):
        self.assertEqual(self.c["method"],
                         "same_extractor_same_layout_same_normalization")
        self.assertTrue(os.path.exists(os.path.join(
            ROOT, self.c["silhouette_input"])))

    def test_my_four_features_all_preserved(self):
        self.assertTrue(all(self.c["mine"]["features"].values()))

    def test_ai_critic_destroys_classical_features(self):
        f = self.c["ai_critic"]["features"]
        self.assertFalse(f["花觚_喇叭口"])
        self.assertFalse(f["葫芦_双鼓束腰"])
        self.assertLess(self.c["ai_critic"]["diversity_l1"],
                        self.c["mine"]["diversity_l1"] * .65)
        self.assertLess(self.c["ai_critic"]["mouth_ratio_std"],
                        self.c["mine"]["mouth_ratio_std"] * .65)

    def test_critic_not_adopted_and_quarantined(self):
        self.assertFalse(self.c["accepted"])
        self.assertEqual(self.c["decision"], "不采纳")
        self.assertEqual(self.c["accepted_suggestions"], 0)
        self.assertGreaterEqual(len(self.c["conflicts"]), 3)
        self.assertIn("另库存疑", self.c["rule"])
        q = os.path.join(ROOT, self.c["quarantine"])
        self.assertTrue(os.path.exists(q))   # 被否稿不销毁

    def test_identical_pair_reported_honestly(self):
        pairs = [list(p) for p in self.c["mine"]["identical_pairs"]]
        self.assertIn([1, 12], pairs)
        self.assertIn("不虚报", self.c["mine"]["identical_note"])

    def test_provenance_three_frozen_assets(self):
        p = self.c["provenance"]
        self.assertEqual(len(p), 3)
        for n, v in p.items():
            self.assertEqual(len(v["sha256"]), 64, n)
            self.assertIn("生成推断", v["declaration"], n)
            self.assertTrue(os.path.exists(os.path.join(cg.ASSETS, n)), n)


class TestMainProduct(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = j("out/v31/v31.manifest.json")

    def test_three_tracks_counts(self):
        c = self.m["registry"]["counts"]
        self.assertEqual(c, {"classical": 16, "legacy": 5,
                             "innovation": 11, "total": 32})
        self.assertEqual(self.m["page"]["models"], 32)
        self.assertEqual(self.m["focus"], "gang_long")

    def test_user_order_recorded(self):
        self.assertIn("大缸", self.m["user_order"])
        self.assertIn("经典做完", self.m["user_order"])
        self.assertIn("再找创新", self.m["user_order"])

    def test_manifest_traceability(self):
        self.assertEqual(len(self.m["classical"]["table"]), 14)
        for x in self.m["classical"]["table"]:
            self.assertEqual(len(x["sha256"]), 64, x["key"])
            self.assertIn("ratio", x) and self.assertIn("h_px", x)
        self.assertFalse(self.m["gate"]["innovation_started_this_round"])
        self.assertEqual(self.m["critic"]["decision"], "不采纳")

    def test_old_six_shells_unchanged(self):
        old = {x["key"]: x["shell_sha256_after"] for x in
               j("out/wire3d_ab/ab.manifest.json")["structure"]}
        ms, _ = wire3d_ab.build_all_ab(
            os.path.join(ROOT, "examples/v31/forms/registry_v31.json"))
        self.assertEqual(len(ms), 32)
        for m in ms:
            if m["key"] in old:
                self.assertEqual(m["structure"]["shell_sha256_after"],
                                 old[m["key"]], m["key"])

    def test_innovation_cases_preserved_not_deleted(self):
        reg = j("examples/v31/forms/registry_v31.json")
        keys = {c["key"] for c in reg["cases"]}
        for k in ("tianqiu", "huagu_g2", "ai_guided_v3"):
            self.assertIn(k, keys)
        self.assertEqual(sum(1 for c in reg["cases"]
                             if c["track"] == "innovation"), 11)

    def test_template_derivation_strong_checked(self):
        with self.assertRaises(ValueError):
            build_3d_page_v31.derive_v31_template(
                "<html>没有目标片段</html>")

    def test_page_offline_and_all_layers(self):
        p = os.path.join(ROOT, "out/v31/经典形制_拓扑线框可旋转3D.html")
        with open(p, encoding="utf-8") as f:
            t = f.read()
        for s in ('data-mode="classical"', 'id="gate"', "drawClassical",
                  "阶段闸门", "不启动创新", "不采纳", "#cases .grp",
                  "button.pend", "gang_long", "yuhuchun",
                  "data:image/jpeg;base64,"):
            self.assertIn(s, t, s)
        self.assertNotIn("<script src=", t)
        self.assertTrue(self.m["page"]["offline"]["ok"])
        self.assertNotIn("http://yb.woa.com", t)   # 溯源只进磁盘 manifest

    def test_browser_report(self):
        r = j("examples/v31/v31_browser_report.json")
        self.assertTrue(r["ok"])
        s = r["runtime"]
        self.assertEqual(s["caseN"], 32)
        self.assertEqual(s["focus"], "gang_long")
        self.assertEqual(s["tracks"], {"classical": 16, "legacy": 5,
                                       "innovation": 11})
        self.assertEqual(s["grpN"], 3)
        self.assertEqual(s["pendN"], 11)
        self.assertEqual(s["classicalN"], 14)
        self.assertEqual(s["meipingH"], 1244)
        self.assertEqual(s["gourdH"], 1387)
        self.assertFalse(s["gateStarted"])
        self.assertEqual(s["criticDecision"], "不采纳")
        self.assertEqual([x["key"] for x in r["named_classics"]],
                         ["gang_long", "meiping_c", "yuhuchun"])
        self.assertTrue(r["classical_view"]["loaded"])
        self.assertEqual(len(r["scroll_cycle"]), 6)
        self.assertTrue(r["drag_changed_pixels"])
        self.assertEqual(r["console_page_errors"], [])
        self.assertTrue(r["offline"]["ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
