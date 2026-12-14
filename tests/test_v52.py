#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 50 轮：AB 第二轮（常态校核仪表盘 / 判据明细打印册）。"""
import csv
import glob
import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestGateDashboard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.D = j("examples/v52/gates_dashboard.json")

    def test_dashboard_green(self):
        self.assertEqual(self.D["kind"], "gate_dashboard")
        self.assertTrue(self.D["passed"])
        self.assertEqual(self.D["findings"], [])
        self.assertEqual(len(self.D["rows"]), 6)
        self.assertTrue(all(x["passed"] for x in self.D["rows"]))
        self.assertTrue(self.D["html"]["offline"]["ok"])

    def test_self_tests_real(self):
        self.assertEqual(len(self.D["self_tests"]), 2)
        self.assertTrue(all(x["detected"] and x["exit"] == 0
                            for x in self.D["self_tests"]))
        self.assertEqual({x["gate"] for x in self.D["self_tests"]},
                         {"audit_gate.py", "external_gate.py"})

    def test_history_monotonic_visualized(self):
        with open(os.path.join(ROOT, "docs/gates.html"),
                  encoding="utf-8") as f:
            h = f.read()
        self.assertIn("<svg class=\"chart\"", h)
        self.assertEqual(h.count("<polyline"), 2)  # 两道闸门各一条折线
        self.assertIn("失败注入自检", h)
        self.assertIn("audit_gate", h)
        self.assertIn("external_gate", h)
        self.assertGreaterEqual(self.D["history"]["audit_gate"], 1)
        self.assertGreaterEqual(self.D["history"]["external_gate"], 1)
        self.assertGreaterEqual(self.D["intercepts"], 1)  # 曾真实拦过

    def test_cross_check_detects_missing(self):
        # B121：不再断言「当前全局报告恰好全绿」——B119 的环境 SIGKILL
        # 会留下 passed=False 的脏报告，那是拦截证据不是当前功能退化。
        # 改成真正的失败注入：临时把一个锚指向不存在的报告，
        # cross_check 必须检出 finding，恢复后不影响其他用例。
        import gate_dashboard as gd
        key, orig = "unit", gd.REPORTS["unit"]
        gd.REPORTS[key] = "out/__injected_missing_report__.json"
        try:
            fs = gd.cross_check()
            self.assertTrue(any(x["check"] == "report_missing" for x in fs))
        finally:
            gd.REPORTS[key] = orig

    def test_wired(self):
        with open(os.path.join(ROOT, "Makefile"), encoding="utf-8") as f:
            mk = f.read()
        self.assertIn("gates-dashboard:", mk)
        self.assertIn("print-atlas:", mk)
        allseg = mk[mk.index("all:"):mk.index("all:") + 900]
        self.assertIn("gates-dashboard", allseg)
        self.assertIn("print-atlas", allseg)


class TestPrintAtlas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.M = j("examples/v52/print_atlas.manifest.json")

    def test_manifest(self):
        self.assertEqual(self.M["kind"], "print_atlas")
        self.assertTrue(self.M["v47_v51_untouched"])
        self.assertEqual(self.M["new_polylines"], 0)
        self.assertEqual(self.M["pdf_count"], 16)
        self.assertEqual(len(self.M["pdfs"]), 16)
        self.assertTrue(self.M["index"]["offline"]["ok"])

    def test_csv_130x12(self):
        self.assertEqual(self.M["csv"]["rows"], 130)
        self.assertEqual(self.M["csv"]["cols"], 12)
        with open(os.path.join(ROOT, "examples/v52/件判据台账.csv"),
                  encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f))
        self.assertEqual(len(rows), 131)
        self.assertEqual(len(rows[0]), 12)
        self.assertEqual(rows[0][0], "key")

    def test_pdfs_real(self):
        for x in self.M["pdfs"]:
            p = os.path.join(ROOT, x["path"])
            self.assertTrue(os.path.exists(p))
            self.assertGreater(x["bytes"], 500)
            with open(p, "rb") as f:
                self.assertTrue(f.read(5).startswith(b"%PDF-"))

    def test_print_index(self):
        with open(os.path.join(ROOT, "docs/engineering_v51_print.html"),
                  encoding="utf-8") as f:
            h = f.read()
        self.assertEqual(h.count('class="pc"'), 16)
        self.assertIn("@media print", h)
        self.assertIn("engineering_v51_print/", h)

    def test_no_fabricated_criteria(self):
        self.assertEqual(len(self.M["not_applicable"]), 2)
        self.assertEqual(len(self.M["precision_retained"]), 5)
        si = j("examples/v50/simplification_report.json")
        self.assertIn("tolerance*2.0", si["criterion"])

    def test_portal_and_report(self):
        with open(os.path.join(ROOT, "docs/index.html"),
                  encoding="utf-8") as f:
            idx = f.read()
        self.assertIn("gates.html", idx)
        self.assertIn("engineering_v51_print.html", idx)
        self.assertIn("AB 第二轮", idx)
        with open(os.path.join(ROOT, "docs/decision_report.html"),
                  encoding="utf-8") as f:
            self.assertIn("第 50 轮", f.read())


if __name__ == "__main__":
    unittest.main()
