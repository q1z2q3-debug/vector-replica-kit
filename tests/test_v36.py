#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.6「全部跑」：遗漏补谱第二批 / 四期闸门 / 77 器型八组 / 缺口诚实。"""
import json
import os
import sys
import unittest

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import v36                        # noqa: E402
import v34                        # noqa: E402
import phase33 as p33             # noqa: E402
import classical_forms as cf      # noqa: E402
import wire3d_ab                  # noqa: E402
import build_3d_page_v36          # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestGap2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fs = v36.all_forms()
        cls.g = v36.gap2_gate(cls.fs)

    def test_24_forms_7_families(self):
        self.assertEqual(len(self.fs), 24)
        self.assertEqual(len(self.g["families"]), 7)
        self.assertEqual(self.g["family_counts"],
                         {"壶类": 3, "尊觚类": 1, "杂器类": 4,
                          "棱器类": 1, "瓶类": 5, "碗杯盘类": 6,
                          "缸罐类": 4})
        self.assertEqual(sum(self.g["family_counts"].values()), 24)

    def test_12_checks_all_green_and_history_untouched(self):
        self.assertEqual(len(self.g["checks"]), 12)
        self.assertTrue(all(self.g["checks"].values()))
        self.assertTrue(self.g["passed"])
        self.assertEqual(self.g["phase"], 4)
        self.assertEqual(self.g["canonical_total"], 52)  # 18 + 10 + 24
        self.assertTrue(self.g["checks"]["phase1_2_3_gates_still_green"])
        self.assertTrue(self.g["checks"]["doc_anchor_unchanged"])

    def test_bowl_family_completed(self):
        # 三期只有斗笠碗，本批补 6 件 → 7 件
        old = [f for f in v34.all_gaps() if f["family"] == "碗杯盘类"]
        new = [f for f in self.fs if f["family"] == "碗杯盘类"]
        self.assertEqual(len(old), 1)
        self.assertEqual(len(new), 6)
        self.assertEqual(len(old) + len(new), 7)
        self.assertTrue(self.g["checks"]["bowl_family_completed"])

    def test_each_has_full_dossier(self):
        for f in self.fs:
            self.assertTrue(f["era"] and f["features"] and f["family"],
                            f["key"])
            self.assertEqual(len(f["profile"]), 30, f["key"])
            self.assertEqual(len(f["sha256"]), 64, f["key"])
            self.assertAlmostEqual(f["unroll_ratio"],
                                   2 * np.pi * f["r_max_over_h"], places=3)
            self.assertEqual(f["zero_distortion_h_px"],
                             int(round(2048 / f["unroll_ratio"])), f["key"])
            self.assertTrue(all(f["profile"][i][0] <
                                f["profile"][i + 1][0] for i in range(29)),
                            f["key"])

    def test_no_collision_with_any_earlier_phase(self):
        keys = ({f["key"] for f in cf.all_classical()} |
                {f["key"] for f in p33.all_phase2()} |
                {f["key"] for f in v34.all_gaps()})
        self.assertTrue(all(f["key"] not in keys for f in self.fs))

    def test_caveats_honest(self):
        cav = [f for f in self.fs if f["caveat"]]
        self.assertGreaterEqual(len(cav), 14)
        txt = " ".join(f["caveat"] for f in cav)
        for s in ("只立回转主体", "弧长参数化", "cos(π/12)", "如实记录"):
            self.assertIn(s, txt)

    def test_non_form_gaps_not_upgraded(self):
        gaps = self.g["non_form_gaps"]
        self.assertEqual(len(gaps), 4)
        self.assertTrue(all(x["status"] != "已完成" for x in gaps))
        t = " ".join(x["item"] for x in gaps)
        for s in ("V13 四档棱线独立大页", "一型六相",
                  "卷 21–30 第三批", "GB 级母本"):
            self.assertIn(s, t)
        self.assertTrue(self.g["checks"]["non_form_gaps_honest"])


class TestRegistry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = j("out/v36/v36.manifest.json")
        cls.reg = j("examples/v36/forms/registry_v36.json")

    def test_77_eight_groups(self):
        self.assertEqual(self.m["registry"]["counts"],
                         {"classical": 16, "classical2": 4, "legacy": 5,
                          "intake": 11, "gen4": 4, "gen5": 3,
                          "gap": 10, "gap2": 24})
        self.assertEqual(self.m["registry"]["total"], 77)
        self.assertEqual(len(self.reg["cases"]), 77)
        self.assertEqual(self.m["page"]["models"], 77)

    def test_old_53_profiles_preserved(self):
        self.assertTrue(self.m["registry"]["old_53_profiles_preserved"])
        old = {c["key"]: c.get("profile") for c in
               j("examples/v34/forms/registry_v34.json")["cases"]}
        for c in self.reg["cases"]:
            if c["key"] in old and old[c["key"]] is not None:
                self.assertEqual(c["profile"], old[c["key"]], c["key"])

    def test_old_six_shells_unchanged(self):
        old = {x["key"]: x["shell_sha256_after"] for x in
               j("out/wire3d_ab/ab.manifest.json")["structure"]}
        ms, _ = wire3d_ab.build_all_ab(
            os.path.join(ROOT, "examples/v36/forms/registry_v36.json"))
        self.assertEqual(len(ms), 77)
        for mm in ms:
            if mm["key"] in old:
                self.assertEqual(mm["structure"]["shell_sha256_after"],
                                 old[mm["key"]], mm["key"])

    def test_intake_still_zero_upgrade(self):
        self.assertEqual(sum(c["group"] == "intake"
                             for c in self.reg["cases"]), 11)


class TestPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = j("out/v36/v36.manifest.json")

    def test_strong_derivation(self):
        import build_3d_page_ab as ab
        t = build_3d_page_v36.derive_v36_template(ab.TPL)
        for s in ('data-mode="atlas"', "drawAtlas", 'k==="x"',
                  '"gap2"', "77 器型八组", "v3.6 全部跑",
                  "当时 53 器型七组", "V13 四档棱线独立大页"):
            self.assertIn(s, t, s)
        with self.assertRaises(ValueError):
            build_3d_page_v36.derive_v36_template("<html>无片段</html>")

    def test_offline_and_no_external(self):
        p = os.path.join(ROOT, "out/v36/全部跑_拓扑线框可旋转3D.html")
        with open(p, encoding="utf-8") as f:
            t = f.read()
        self.assertTrue(self.m["page"]["offline"]["ok"])
        self.assertNotIn("<script src=", t)
        self.assertNotIn("http://yb.woa.com", t)
        self.assertIn("data:image/jpeg;base64,", t)
        self.assertNotIn('"共 "+DATA.cases.length+" 器型七组', t)

    def test_done_this_round_and_declaration(self):
        d = " ".join(self.m["done_this_round"])
        for s in ("24 件 / 7 族", "四期 12 项闸门", "77 器型八组",
                  "非器型缺口"):
            self.assertIn(s, d)
        self.assertIn("V13 四档棱线独立大页", self.m["declaration"])

    def test_browser_report(self):
        r = j("examples/v36/v36_browser_report.json")
        self.assertTrue(r["ok"])
        s = r["runtime"]
        self.assertEqual(s["caseN"], 77)
        self.assertEqual(s["grpN"], 8)
        self.assertEqual(s["pendN"], 11)
        self.assertEqual(s["caseBtnN"], 77)
        self.assertEqual(s["atlasN"], 24)
        self.assertEqual(s["atlasGate"]["checks_n"], 12)
        self.assertTrue(s["atlasGate"]["passed"])
        self.assertEqual(s["atlasGate"]["canonical_total"], 52)
        self.assertEqual([x["key"] for x in r["rendered_gap2"]],
                         ["zhuiba", "xigua", "lianzuo", "sengmao",
                          "gaozu", "shierleng", "geshi"])
        self.assertTrue(all(x["group"] == "gap2" and x["verts"] > 1000
                            for x in r["rendered_gap2"]))
        self.assertEqual(r["atlas_view"]["mode"], "atlas")
        self.assertTrue(all(r["mode_regression"].values()))
        self.assertEqual(len(set(x["name"] for x in r["scroll_cycle"])), 6)
        self.assertEqual(r["intake_still_clickable"],
                         {"key": "ai_guided_v3", "group": "intake"})
        self.assertTrue(r["drag_changed_pixels"])
        self.assertGreater(abs(r["yaw_after_drag"] - .62), .3)
        self.assertEqual(r["console_page_errors"], [])
        self.assertTrue(r["offline"]["ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
