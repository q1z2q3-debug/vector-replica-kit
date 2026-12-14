#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 48 轮：外部开源内核接入（不限于自有仓库）。"""
import json
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestExternalUpgrade(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.S = j("examples/v50/external_sources.json")
        cls.SI = j("examples/v50/simplification_report.json")
        cls.W = j("examples/v50/watertight_report.json")
        cls.U = j("examples/v50/external_upgrade.json")

    def test_six_repos_audited(self):
        self.assertEqual(len(self.S["sources"]), 6)
        self.assertEqual(self.S["counts"], {"adopted": 2,
                                            "retrieved_not_adopted": 3,
                                            "evaluated_not_taken": 1})
        for s in self.S["sources"]:
            self.assertIn("commit", s)
            self.assertIn("license", s)
            self.assertTrue(s["url"].startswith("https://github.com/"))
            self.assertNotIn("q1z2q3-debug", s["repo"])

    def test_js_parity_real_run(self):
        p = self.SI["js_parity"]
        self.assertTrue(p["ok"])
        self.assertEqual(p["compared"], 120)
        self.assertEqual(p["mismatches"], [])
        self.assertIn("node", p["source"])

    def test_simplification_criterion_not_relaxed(self):
        self.assertIn("tolerance*2.0", self.SI["criterion"])
        self.assertEqual(self.SI["tolerances"], [0.005, 0.01, 0.02])
        self.assertEqual(self.SI["violations"], [])
        self.assertTrue(self.SI["passed"])
        # 实测轨/历史案例轨精确具名，不放宽成「有值即可」
        self.assertEqual(self.SI["not_applicable"], ["meiping", "gourd"])
        self.assertEqual(len(self.SI["precision_retained"]), 5)
        self.assertEqual({x["key"] for x in self.SI["precision_retained"]},
                         {"kongxiang", "bodhi", "portrait", "hexvessel", "ai_nebula_vase"})
        self.assertGreaterEqual(self.SI["best_compress"], 10.0)

    def test_hausdorff_is_polyline_metric(self):
        import external_simplify as es
        a = [(i / 10, 0.3 + 0.02 * (i % 3)) for i in range(11)]
        b = es.simplify(a, 0.005)
        self.assertLessEqual(es.hausdorff(a, b), 0.005 * 2.0)
        with open(os.path.join(ROOT, "src/external_simplify.py"),
                  encoding="utf-8") as f:
            self.assertIn("B110", f.read())

    def test_watertight_port(self):
        self.assertEqual(self.W["counts"]["watertight"], 128)
        self.assertEqual(self.W["counts"]["not_watertight"], 0)
        self.assertEqual(self.W["total"], 128)
        self.assertEqual(self.W["not_applicable"], ["meiping", "gourd"])
        self.assertIn("jfromaniello/lathe", self.W["source"])
        self.assertIn("signed volume>0", self.W["method"])
        self.assertEqual(self.W["failure_reasons"], {})

    def test_third_party_files_present(self):
        for f in ("simplify.js", "LICENSE.simplify", "earcut.js",
                  "LICENSE.earcut", "flatbush.js", "LICENSE.flatbush",
                  "lathe_src_test_mesh.ts", "lathe_skills_lathe_SKILL.md",
                  "SOURCES.md"):
            self.assertTrue(os.path.exists(os.path.join(
                ROOT, "third_party/external", f)), f)

    def test_wired_and_online(self):
        with open(os.path.join(ROOT, "Makefile"), encoding="utf-8") as f:
            mk = f.read()
        self.assertIn("external-audit:", mk)
        self.assertIn("external-audit", mk[mk.index("all:"):mk.index("all:") + 700])
        with open(os.path.join(ROOT, "docs/external.html"),
                  encoding="utf-8") as f:
            h = f.read()
        self.assertIn("外部取经", h)
        self.assertIn("120", h)
        self.assertTrue(self.U["html"]["offline"]["ok"])
        with open(os.path.join(ROOT, "docs/index.html"),
                  encoding="utf-8") as f:
            self.assertIn("外部取经", f.read())


if __name__ == "__main__":
    unittest.main()
