#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.7 自评推进：O17 状态对账、B100 突破有效性、B101 自指指纹。"""
import json
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestSelfAssessment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.D = j("examples/v48/self_assessment.json")
        cls.B = j("examples/v48/self_assessment_before.json")
        cls.P = j("plugins/proposals.json")

    def test_ten_real_checks(self):
        self.assertEqual(len(self.D["checks"]), 10)
        self.assertEqual(len(self.D["gaps"]), 10)
        self.assertEqual(self.D["counts"],
                         {"closed": 8, "actionable": 0, "parked": 2})
        self.assertEqual(self.D["operator"], "O17_状态对账式缺口扫描")
        self.assertTrue(all(x["ok"] for x in self.D["checks"].values()))
        self.assertGreater(self.D["idle_ratio"], 0)

    def test_before_archive_honest(self):
        self.assertGreaterEqual(self.B["counts"]["actionable"], 1)
        self.assertNotEqual(self.B["fingerprint"], self.D["fingerprint"])

    def test_breakthrough_effective_wired(self):
        with open(os.path.join(ROOT, "src/self_direct.py"),
                  encoding="utf-8") as f:
            src = f.read()
        self.assertIn("metacog_gap_scan", src)
        self.assertIn("breakthrough_effective", src)
        self.assertIn("gap_scan", self.P)
        self.assertIn("breakthrough_effective", self.P)
        self.assertIn("idle_note", self.P)
        self.assertIn("fingerprint", self.P["gap_scan"])

    def test_no_self_referential_fingerprint(self):
        with open(os.path.join(ROOT, "src/metacog_gap_scan.py"),
                  encoding="utf-8") as f:
            src = f.read()
        self.assertIn("B101", src)
        seg = src[src.index("srcs = ["):src.index("srcs = [") + 700]
        self.assertNotIn('"plugins/proposals.json"', seg)
        self.assertNotIn('"self_direct_history.json"', seg)
        self.assertIn('"new_capabilities"', src)

    def test_html_offline_and_options(self):
        with open(os.path.join(ROOT, "docs/self_assessment.html"),
                  encoding="utf-8") as f:
            h = f.read()
        self.assertIn("自评推进 · 元认知缺口扫描", h)
        self.assertIn("复制回执", h)
        for t in ("A 审核常态化接入工作流", "B 130 件工程图册深化",
                  "C 新候选池再开一轮"):
            self.assertIn(t, h)
        self.assertEqual(self.D["html"]["offline"]["external_refs"], 0)
        self.assertTrue(self.D["html"]["offline"]["ok"])


if __name__ == "__main__":
    unittest.main()
