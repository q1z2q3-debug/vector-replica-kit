#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.9「继续」：全谱三视图与尺寸体系 / 六期闸门 / 口径分叉与投影居中修复。"""
import json
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import v39                         # noqa: E402
import build_3d_page_v39           # noqa: E402
import build_3d_page_ab as ab      # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestFullTable(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.models = v39.full_table()
        cls.g = v39.gate(cls.rows, cls.models)
        cls.t = j("examples/v39/全谱三视图与尺寸全表.json")

    def test_77_rows_eight_groups(self):
        self.assertEqual(len(self.rows), 77)
        self.assertEqual(self.t["count"], 77)
        self.assertEqual(self.g["group_counts"],
                         {"classical": 16, "classical2": 4, "gap": 10,
                          "gap2": 24, "gen4": 4, "gen5": 3,
                          "intake": 11, "legacy": 5})
        self.assertEqual(len(self.g["families"]), 16)

    def test_six_phase_gate(self):
        self.assertEqual(self.g["phase"], 6)
        self.assertEqual(self.g["checks_n"], 14)
        self.assertTrue(self.g["passed"])
        self.assertTrue(all(self.g["checks"].values()))
        self.assertTrue(self.g["checks"]["single_variable"])
        self.assertTrue(self.g["checks"]["triview_from_same_verts"])

    def test_triview_from_same_verts_wellformed(self):
        for x in self.rows:
            t = x["triview"]
            self.assertEqual(len(t["front"]["left"]), x["rows"], x["key"])
            self.assertEqual(len(t["front"]["right"]), x["rows"], x["key"])
            self.assertEqual(len(t["side"]["left"]), x["rows"], x["key"])
            self.assertEqual(len(t["front"]["rings"]), 3, x["key"])
            self.assertEqual(len(t["top"]["rings"]), 2, x["key"])
            self.assertEqual(len(t["top"]["rings"][0]), x["seg"], x["key"])
            self.assertIn("代表环", t["top"]["note"])
            self.assertTrue(x["triview_ok"], x["key"])

    def test_dimensions_formula_and_ranges(self):
        self.assertEqual(self.g["ratio_range"], [1.0449, 5.4632])
        self.assertEqual(self.g["h_px_range"], [375, 1960])
        for x in self.rows:
            self.assertEqual(x["h_px"],
                             int(round(2048 / x["unwrap_ratio"])), x["key"])
            self.assertGreater(x["unwrap_ratio"], 0)
            # 历史案例轨部分件在 registry 里没有标称展开比，如实为 None
            if x["declared_ratio"] is None:
                self.assertIsNone(x["ratio_delta"], x["key"])
            else:
                self.assertIsNotNone(x["ratio_delta"], x["key"])
        self.assertTrue(any(x["declared_ratio"] is None
                            for x in self.rows))

    def test_legacy_exceptions_honest(self):
        ex = self.g["legacy_exceptions"]
        self.assertEqual(len(ex), 3)
        self.assertEqual({x["key"] for x in ex},
                         {"kongxiang", "bodhi", "portrait"})
        self.assertTrue(all(x["ratio"] > 3.2 for x in ex))
        self.assertEqual(self.t["legacy_exceptions"], ex)
        self.assertTrue(self.g["checks"]["legacy_exceptions_honest"])
        self.assertTrue(self.g["checks"]["strict_band_for_new_forms"])


class TestCaveatLedger(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, _ = v39.full_table()
        cls.by = {x["key"]: x for x in cls.rows}

    def test_b45_ledger_is_single_source(self):
        z = self.by["zhutai"]
        self.assertNotIn("不另立构件网格", z["caveat"])
        self.assertIn("已补构件网格", z["caveat"])
        self.assertEqual(z["parts"], 2)
        # 台账消项 8 件：caveat 里都带"推断结构"
        cleared = [x for x in self.rows
                   if "推断结构" in x["caveat"]]
        self.assertEqual(len(cleared), 8)

    def test_non_component_caveats_kept(self):
        txt = " ".join(x["caveat"] for x in self.rows)
        for s in ("弧长参数化", "cos(π/12)", "折沿", "连座", "中心承圈"):
            self.assertIn(s, txt)


class TestProjectionCentering(unittest.TestCase):
    """B46：投影必须围绕视区中心，左右轮廓都在。"""
    def test_left_negative_right_positive(self):
        for x in v39.full_table()[0]:
            t = x["triview"]
            for name in ("front", "side"):
                self.assertTrue(all(p[0] <= 0
                                    for p in t[name]["left"]), x["key"])
                self.assertTrue(all(p[0] >= 0
                                    for p in t[name]["right"]), x["key"])
            ring = t["top"]["rings"][0]
            xs = [p[0] for p in ring]
            self.assertLess(min(xs), 0, x["key"])
            self.assertGreater(max(xs), 0, x["key"])
            self.assertLess(abs((min(xs) + max(xs)) / 2), 2.0, x["key"])


class TestPages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = j("out/v39/v39.manifest.json")

    def test_strong_derivation(self):
        t = build_3d_page_v39.derive_v39_template(ab.TPL)
        for s in ('data-mode="catalog"', "drawCatalog", 'k==="q"',
                  "v3.9 继续", "⑱ 全谱三视图", "⑱ 全谱三视图档",
                  "六期 14 项闸门全绿", "全谱三视图与尺寸体系"):
            self.assertIn(s, t, s)
        with self.assertRaises(ValueError):
            build_3d_page_v39.derive_v39_template("<html>无片段</html>")

    def test_atlas_standalone_offline(self):
        a = self.m["atlas"]
        self.assertTrue(a["offline"]["ok"])
        self.assertEqual(a["rows"], 77)
        with open(os.path.join(ROOT, a["path"]), encoding="utf-8") as f:
            t = f.read()
        for s in ("__TITLE__", "__GATE__", "__TABLE__", "<script src="):
            self.assertNotIn(s, t, s)
        for s in ("全谱三视图与尺寸图册", "六期 14 项闸门全绿",
                  "3 件历史案例轨", "上一页", "切到全表"):
            self.assertIn(s, t, s)

    def test_main_page_offline_and_catalog(self):
        p = self.m["main_page"]
        self.assertTrue(p["offline"]["ok"])
        self.assertEqual(p["models"], 77)
        self.assertEqual(p["catalog_samples"], 6)
        with open(os.path.join(ROOT, p["path"]), encoding="utf-8") as f:
            t = f.read()
        self.assertNotIn("<script src=", t)
        self.assertIn("data:image/jpeg;base64,", t)

    def test_manifest(self):
        self.assertEqual(self.m["version"], "3.9")
        self.assertTrue(self.m["gate"]["passed"])
        self.assertEqual(self.m["gate"]["checks_n"], 14)
        self.assertEqual(self.m["table"]["count"], 77)
        self.assertTrue(self.m["triview"]["homologous"])
        self.assertIn("不宣称审美提升", self.m["declaration"])

    def test_browser_report(self):
        r = j("examples/v39/v39_browser_report.json")
        self.assertTrue(r["ok"])
        a = r["atlas"]
        self.assertEqual(a["rows"], 77)
        self.assertEqual(a["gate"]["checks_n"], 14)
        self.assertEqual(a["exceptions"], 3)
        self.assertEqual(a["cards"], 6)
        self.assertTrue(all(x > 50 for x in r["atlas_zones"]["zones"]))
        self.assertTrue(all(x > 20 for pair in r["atlas_zones"]["sides"]
                            for x in pair))
        self.assertEqual(r["atlas_search"]["n"], 1)
        self.assertEqual(r["atlas_family_filter"]["n"], 6)
        self.assertEqual(r["atlas_table"]["rows"], 77)
        self.assertEqual(r["atlas_table"]["cols"], 11)
        self.assertEqual(r["catalog_view"]["mode"], "catalog")
        s = r["main"]
        self.assertEqual(s["caseN"], 77)
        self.assertEqual(s["catalogN"], 77)
        self.assertEqual(s["samples"], 6)
        self.assertEqual(s["withTube"], 13)
        self.assertTrue(all(r["mode_regression"].values()))
        self.assertEqual(len(set(r["phase_cycle"])), 7)
        self.assertEqual(r["intake_still_clickable"],
                         {"key": "ai_guided_v3", "group": "intake"})
        self.assertTrue(r["drag_changed"])
        self.assertTrue(r["verts_preserved_vs_v36"])
        self.assertEqual(r["console_page_errors"], [])
        self.assertTrue(r["offline_atlas"]["ok"] and
                        r["offline_main"]["ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
