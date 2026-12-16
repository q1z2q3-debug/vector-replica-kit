#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 66 轮：专家组队元认知审核——机制、覆盖、处置证据必须机器可复核。"""
import hashlib
import json
import os
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import expert_panel as ep  # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestExpertPanel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.D = j("examples/v67/panel_audit.json")
        cls.B = j("examples/v67/panel_audit_before.json")
        cls.C = j("examples/v67/coverage.json")
        cls.M = j("examples/v67/manifest.json")

    def test_claim_and_mechanism(self):
        self.assertEqual(self.D["kind"], "expert_panel_metacognitive_audit")
        self.assertEqual(self.D["mode"], "after")
        self.assertIn("8 位独立专家", self.D["claim"])
        self.assertIn("审核审核器", self.D["reading"])
        self.assertIn("审核接线", self.D["reading"])
        m = self.D["mechanism"]
        for k in ("independent", "chair", "disposition", "archive",
                  "self_test", "stop"):
            self.assertIn(k, m)
        self.assertIn("不新造几何阈值", self.D["criteria"]["new"])

    def test_eight_experts_independent(self):
        e = self.D["experts"]
        self.assertEqual(len(e), 8)
        self.assertEqual([x["id"] for x in e],
                         ["E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8"])
        self.assertEqual(e[7]["discipline"], "元认知·覆盖与自指")
        self.assertTrue(all(x["passed"] for x in e))
        self.assertTrue(all(x["verdict"] == "通过" for x in e))
        self.assertEqual(self.D["totals"]["checks"], 48)
        self.assertEqual(self.D["totals"]["checks_passed"], 48)
        self.assertEqual(self.D["totals"]["verdicts_pass"], 8)

    def test_before_archive_and_after(self):
        self.assertEqual(self.B["mode"], "before")
        self.assertEqual(self.B["totals"]["open"], 5)
        self.assertEqual(self.D["totals"]["open"], 0)
        self.assertTrue(self.M["archive"].startswith("examples/v67/"))
        self.assertIn("被否的稿不销毁", self.D["mechanism"]["archive"])

    def test_findings_and_dispositions(self):
        f = {x["id"]: x for x in self.D["findings"]}
        self.assertEqual(len(f), 5)
        self.assertEqual(set(f), {"P1", "P2", "P3", "P4", "P5"})
        self.assertEqual(f["P1"]["severity"], "critical")
        self.assertEqual(f["P1"]["disposition"], "fixed")
        self.assertIn("内容已到 v", f["P1"]["evidence"])
        self.assertEqual(f["P2"]["disposition"], "accepted_risk")
        self.assertIn("不伪造可达", f["P2"]["resolution_evidence"])
        self.assertEqual(f["P3"]["disposition"], "known_debt")
        self.assertIn("不冒充解决", f["P3"]["resolution_evidence"])
        self.assertEqual(f["P4"]["disposition"], "verifier_bug_fixed")
        self.assertEqual(f["P5"]["disposition"], "fixed")
        self.assertIn("撞上老目标", f["P5"]["evidence"])
        self.assertTrue(all(x["status"] == "resolved" for x in f.values()))
        self.assertEqual(self.D["totals"]["critical"], 1)
        self.assertEqual(self.D["totals"]["major"], 3)
        self.assertEqual(self.D["totals"]["minor"], 1)

    def test_cross_check(self):
        c = self.D["cross_check"]
        self.assertEqual(len(c), 3)
        self.assertTrue(all(c.values()))
        with open(os.path.join(ROOT, "docs/expert_panel.html"),
                  encoding="utf-8") as f:
            self.assertIn("主席重算", f.read())

    def test_coverage_all_content(self):
        c, q = self.C, self.D["totals"]["coverage"]
        self.assertGreaterEqual(q["docs"], 38)
        self.assertGreaterEqual(q["src"], 155)
        self.assertGreaterEqual(q["tests"], 50)
        self.assertEqual(q["vdirs"], 37)
        self.assertEqual(q["out"], 93)
        self.assertEqual(q["guidance"], 69)
        self.assertEqual(q["skills"], 57)
        self.assertEqual(q["checks"], 48)
        self.assertGreaterEqual(q["B"], 143)
        self.assertEqual(len(c["docs_html"]), q["docs"])
        self.assertEqual(len(c["src_py"]), q["src"])
        self.assertEqual(len(c["browser_checks"]), 9)
        self.assertEqual(len(c["unreachable_evidence"]), 10)
        self.assertTrue(all("sha256" in x for x in
                            c["unreachable_evidence"]))

    def test_exact_wiring_no_shadow(self):
        with open(os.path.join(ROOT, "Makefile"), encoding="utf-8") as f:
            mk = f.read()
        self.assertIn("topology-compare:", mk)
        self.assertIn("panel:", mk)
        self.assertIn("src/topology_compare.py", mk)
        self.assertIn("src/expert_panel.py", mk)
        all_line = [l for l in mk.splitlines() if l.startswith("all:")][0]
        self.assertIn("topology-compare panel", all_line)
        with open(os.path.join(ROOT, "tests/test_compare.py"),
                  encoding="utf-8") as f:
            t = f.read()
        self.assertIn("topology-compare:", t)
        self.assertTrue(self.D["experts"][1]["checks"]["exact_wiring_targets"])

    def test_metacognition_checks(self):
        e2, e8 = self.D["experts"][1], self.D["experts"][7]
        self.assertTrue(e2["checks"]["failure_injection_proven"])
        self.assertTrue(e2["checks"]["history_intercept_retained"])
        self.assertTrue(e2["checks"]["unquote_ruler_fixed"])
        self.assertTrue(e8["checks"]["coverage_gap_detected"])
        self.assertTrue(e8["checks"]["panel_wired"])
        self.assertTrue(e8["checks"]["no_shadowed_target"])
        self.assertGreater(e8["evidence"]["content_max_v"],
                           e8["evidence"]["old_gate_max_v"])

    def test_self_test_failure_injection(self):
        p = os.path.join(ROOT, "src/expert_panel.py")
        r = subprocess.run([sys.executable, p, "--self-test"],
                           cwd=ROOT, capture_output=True, text=True,
                           timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("检出=True", r.stdout)

    def test_products_and_wired(self):
        with open(os.path.join(ROOT, "docs/expert_panel.svg"),
                  encoding="utf-8") as f:
            ET.fromstring(f.read())
        with open(os.path.join(ROOT, "docs/expert_panel.html"),
                  encoding="utf-8") as f:
            h = f.read()
        for s in ("专家组队，审核所有内容", "覆盖矩阵与元认知四轴",
                  "8 位专家独立结论", "findings 与处置证据",
                  "交叉复核与已知欠账", "data:image/svg+xml;base64,",
                  "FAIL", "不冒充通过", "P1", "P5"):
            self.assertIn(s, h)
        self.assertNotIn("<?xml", h)
        self.assertTrue(self.M["products"]["page"]["offline"]["ok"])
        self.assertTrue(self.M["geometry_unchanged"])
        self.assertTrue(self.M["registry_130_untouched"])
        for f in ("docs/index.html", "docs/progress.html",
                  "docs/decision_report.html"):
            with open(os.path.join(ROOT, f), encoding="utf-8") as fh:
                self.assertIn("expert_panel.html", fh.read())
        for bad in ("ghp_", "GITHUB_TOKEN=", "Bearer "):
            self.assertNotIn(bad, h)

    def test_readonly_no_geometry_change(self):
        """审核不改 registry：130 件与 21 配对仍是历史读数。"""
        r = j("examples/v47/forms/registry_v47.json")
        v = j("examples/v65/junction_topology.json")
        self.assertEqual(len(r["cases"]), 130)
        self.assertEqual(v["totals"]["pairs"], 21)
        self.assertIn("不改既有几何", self.D["declaration"])


if __name__ == "__main__":
    unittest.main()
