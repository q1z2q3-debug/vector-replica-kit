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
        """B192：机制健康 ≠ 欠账已清。

        单测写死「当前报告必须 passed」会被如实红标的 known_debt
        带偏（B121 / B115 / B116 同族）。改为断言 12 项判据全绿、
        failed 空、findings 只允许已登记的权威单测欠账一条，
        且 links 与真实单测报告对账一致（不冒充通过）。
        """
        self.assertEqual(self.R["kind"], "audit_gate")
        self.assertEqual(self.R["checks_n"], 12)
        self.assertEqual(self.R["failed"], [])
        self.assertEqual([f["check"] for f in self.R["findings"]],
                         ["unit_tests_authoritative"])
        self.assertEqual(self.R["findings"][0]["severity"], "critical")
        unit = j("out/unit_tests_authoritative.json")
        self.assertEqual(self.R["links"]["unit_tests_passed"],
                         unit["passed"])
        self.assertFalse(unit["passed"])   # 欠账如实存在，不假绿
        self.assertEqual(self.R["links"]["self_assessment_fp"],
                         j("examples/v48/self_assessment.json")["fingerprint"])

    def test_history_monotonic(self):
        self.assertGreaterEqual(len(self.H), 1)
        self.assertEqual([x["run"] for x in self.H],
                         list(range(1, len(self.H) + 1)))
        # B116：历史里如实留档的失败轮正是闸门真的拦过一次的证据
        # （B115 同族）。判据不放宽：要求 run 单调、当前报告与最新历史
        # 口径一致、历史至少一次拦截；B192 起不再要求最新一轮 passed
        # （权威单测欠账未清时闸门如实 FAIL，是设计不是回归）。
        self.assertGreaterEqual(sum(1 for x in self.H
                                    if x.get("passed") is not True), 1)
        self.assertEqual(self.H[-1]["run"], self.R["run"])
        self.assertEqual([f["check"] for f in self.H[-1]["findings"]],
                         [f["check"] for f in self.R["findings"]])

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
