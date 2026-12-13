#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.7「继续」：四档棱线独立页 / 一型六相 / 缺口收口 / B35-B36 修复。"""
import json
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import v37                         # noqa: E402
import build_3d_page_v37           # noqa: E402
import build_3d_page_ab as ab      # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestFacets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ms = v37.facets_models()
        cls.d = v37.tiers_digest(cls.ms)

    def test_four_tiers_same_profile_distinct_geometry(self):
        self.assertEqual(self.d["tiers"], [4, 6, 8, 12])
        self.assertEqual(self.d["count"], 4)
        self.assertTrue(self.d["same_profile"])
        self.assertTrue(self.d["distinct_geometry"])
        self.assertTrue(self.d["seams_in_range"])
        self.assertEqual([m["profile_points"] for m in self.ms],
                         [35] * 4)
        self.assertEqual([len(m["verts"]) // 3 for m in self.ms],
                         [1440] * 4)

    def test_cos_ratios_honest(self):
        self.assertEqual(self.d["edge_ratios"],
                         [.7071, .8660, .9239, .9659])
        for m in self.ms:
            self.assertIn("cos(π/%d)" % m["facets"], m["note"])
            self.assertIn("不强行统一", m["note"])
            self.assertEqual(len(m["sha256"]), 64)

    def test_seams_in_doc_range(self):
        for m in self.ms:
            self.assertGreaterEqual(m["seam"], .68)
            self.assertLessEqual(m["seam"], 1.21)
            self.assertTrue(m["triview"]["ok"])


class TestPhases(unittest.TestCase):
    def test_six_materials_plus_bisque(self):
        ph = v37.phases()
        self.assertEqual(len(ph), 7)
        self.assertEqual(ph[0]["name"], "素坯")
        self.assertEqual(ph[0]["opacity"], .0)
        self.assertEqual([x["name"] for x in ph[1:]],
                         ["汝窑开片", "宜兴紫泥", "德化白瓷",
                          "染付回纹带", "白瓷描金", "几何彩陶"])
        self.assertTrue(all(x["color"].startswith("#") for x in ph))


class TestDocsRecheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = v37.docs_recheck()

    def test_only_evidence_backed_upgrades(self):
        self.assertEqual(self.d["upgraded"], ["D15", "D18"])
        self.assertEqual(self.d["kept"], ["D12", "卷21–30"])
        for x in self.d["items"]:
            if x["id"] in ("D15", "D18"):
                self.assertNotEqual(x["before"], x["after"])
                self.assertTrue(len(x["evidence"]) > 30)
            else:
                self.assertEqual(x["before"], x["after"])

    def test_key_and_coldstore_differences_honest(self):
        d15 = next(x for x in self.d["items"] if x["id"] == "D15")
        self.assertIn("P 键而非 G 键", d15["evidence"])
        d12 = next(x for x in self.d["items"] if x["id"] == "D12")
        self.assertIn("无 Releases 实体", d12["evidence"])


class TestFixes(unittest.TestCase):
    def test_decision_html_version_not_hardcoded(self):
        with open(os.path.join(ROOT, "src/decision_html.py"),
                  encoding="utf-8") as f:
            s = f.read()
        self.assertIn("_kit_version", s)
        self.assertNotIn('pending = {"version": "2.2"', s)
        self.assertIn("out/v37/v37.manifest.json", s)

    def test_guidance_g39_and_history(self):
        g = j("guidance.json")
        # B40 同族：版本与 history 末条会随迭代增长，不写死
        item = next(x for x in g["items"] if x["id"] == "G39")
        self.assertEqual(item["status"], "landed")
        self.assertIn("静默挡掉", item["note"])
        self.assertIn(item["operator"], g["operators"])
        q = j("pending_decision.json")
        self.assertTrue(any(x.get("guidance_item") == "G39"
                            for x in q["history"]))
        ids = [x["id"] for x in g["items"]]
        self.assertEqual(len(ids), len(set(ids)))


class TestPages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = j("out/v37/v37.manifest.json")

    def test_v13_page_offline_and_four_tiers(self):
        v = self.m["v13"]
        self.assertTrue(v["offline"]["ok"])
        self.assertEqual(v["tiers"], [4, 6, 8, 12])
        with open(os.path.join(ROOT, v["path"]), encoding="utf-8") as f:
            t = f.read()
        for s in ("V13 · 4 棱", "V13 · 12 棱", "cos(π/",
                  "__DATA__"):
            if s == "__DATA__":
                self.assertNotIn(s, t, s)
            else:
                self.assertIn(s, t, s)
        self.assertNotIn("<script src=", t)

    def test_main_page_derivation_and_no_semantic_conflict(self):
        t = build_3d_page_v37.derive_v37_template(ab.TPL)
        for s in ('data-mode="engine"', "drawEngine", 'k==="y"',
                  "v3.7 继续", "⑯ 引擎轨四档",
                  "V13 四档独立页与一型六相已补齐",
                  "有真实产物才升格"):
            self.assertIn(s, t, s)
        self.assertNotIn("一型六相第六相仍未做", t)
        with self.assertRaises(ValueError):
            build_3d_page_v37.derive_v37_template("<html>无片段</html>")

    def test_main_page_offline_7phases(self):
        p = self.m["main_page"]
        self.assertTrue(p["offline"]["ok"])
        self.assertEqual(p["phases"], 7)
        self.assertEqual(p["models"], 77)
        self.assertEqual(len(self.m["phases"]), 7)
        self.assertEqual(self.m["docs_recheck"]["upgraded"],
                         ["D15", "D18"])

    def test_browser_report(self):
        r = j("examples/v37/v37_browser_report.json")
        self.assertTrue(r["ok"])
        a, m = r["v13"], r["main"]
        self.assertEqual(a["tiers"], [4, 6, 8, 12])
        self.assertTrue(a["sameProfile"] and a["distinct"])
        self.assertEqual(a["cos"], [.7071, .8660, .9239, .9659])
        self.assertEqual(r["v13_tier_pixels_distinct"], 4)
        self.assertTrue(r["v13_drag_changed"])
        self.assertGreater(abs(r["v13_yaw"] - .62), .3)
        self.assertEqual(m["phasesN"], 7)
        self.assertEqual(m["caseN"], 77)
        self.assertEqual(m["engineN"], 4)
        self.assertNotIn("仍未做", m["gateText"])
        self.assertEqual(r["engine_view"]["mode"], "engine")
        self.assertEqual(len(set(x["name"] for x in r["phase_cycle"])), 7)
        self.assertTrue(all(r["mode_regression"].values()))
        self.assertEqual(r["intake_still_clickable"],
                         {"key": "ai_guided_v3", "group": "intake"})
        self.assertTrue(r["main_drag_changed"])
        self.assertEqual(r["console_page_errors"], [])
        self.assertTrue(r["offline_v13"]["ok"] and r["offline_main"]["ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
