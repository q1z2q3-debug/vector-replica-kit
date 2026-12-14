#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 47 轮：审核常态化接入工作流（决策卡 A）。"""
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


class TestAuditGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.R = j("out/audit_gate.json")
        cls.H = j("out/audit_gate_history.json")

    def test_gate_green(self):
        self.assertEqual(self.R["kind"], "audit_gate")
        self.assertTrue(self.R["passed"])
        self.assertEqual(self.R["checks_n"], 12)
        self.assertEqual(self.R["findings"], [])
        self.assertEqual(self.R["failed"], [])
        self.assertTrue(self.R["links"]["unit_tests_passed"])
        self.assertEqual(self.R["links"]["self_assessment_fp"],
                         j("examples/v48/self_assessment.json")["fingerprint"])

    def test_history_monotonic(self):
        self.assertGreaterEqual(len(self.H), 1)
        self.assertEqual([x["run"] for x in self.H],
                         list(range(1, len(self.H) + 1)))
        self.assertTrue(all(x["passed"] for x in self.H))
        self.assertEqual(self.H[-1]["run"], self.R["run"])

    def test_wired_into_all(self):
        with open(os.path.join(ROOT, "Makefile"), encoding="utf-8") as f:
            mk = f.read()
        self.assertIn("audit-gate:", mk)
        self.assertIn("audit-gate", mk[mk.index("all:"):mk.index("all:") + 600])
        self.assertIn("audit-gate", next(l for l in mk.split("\n")
                                         if l.startswith(".PHONY:")))

    def test_failure_injection_detected(self):
        p = subprocess.run([sys.executable, os.path.join(ROOT, "src/audit_gate.py"),
                            "--self-test"], cwd=ROOT, capture_output=True,
                           text=True, timeout=120)
        self.assertEqual(p.returncode, 0)
        self.assertIn("失败注入自检", p.stdout)
        import audit_gate
        r = audit_gate.evaluate(inject=True)
        self.assertFalse(r["passed"])
        self.assertTrue(any(f["check"] == "__self_test_inject__"
                            for f in r["findings"]))

    def test_no_performance_regression(self):
        # B102：常驻闸门不得重跑全量单测
        with open(os.path.join(ROOT, "src/audit_gate.py"),
                  encoding="utf-8") as f:
            src = f.read()
        self.assertNotIn("unittest discover", src)
        self.assertIn("v45_audit.audit()", src)

    def test_report_and_portal_describe_it(self):
        with open(os.path.join(ROOT, "docs/decision_report.html"),
                  encoding="utf-8") as f:
            h = f.read()
        self.assertIn("审核常态化接入工作流", h)
        with open(os.path.join(ROOT, "docs/index.html"),
                  encoding="utf-8") as f:
            idx = f.read()
        self.assertIn("审核常态化", idx)


if __name__ == "__main__":
    unittest.main()
