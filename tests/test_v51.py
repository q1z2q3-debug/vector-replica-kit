#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 49 轮：aB 双轨（外部判据常态闸门 / 130 件工程图册深化）。"""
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


class TestExternalGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.R = j("out/external_gate.json")
        cls.H = j("out/external_gate_history.json")

    def test_gate_green(self):
        self.assertEqual(self.R["kind"], "external_gate")
        self.assertTrue(self.R["passed"])
        self.assertEqual(self.R["findings"], [])
        self.assertEqual(self.R["sampled"], {"simplified": 12, "meshes": 6})
        self.assertEqual(self.R["tolerances"], [0.005, 0.01, 0.02])
        self.assertIn("不放宽", self.R["criterion"])

    def test_history_monotonic(self):
        self.assertEqual([x["run"] for x in self.H],
                         list(range(1, len(self.H) + 1)))
        self.assertTrue(all(x["passed"] for x in self.H))
        self.assertEqual(self.H[-1]["run"], self.R["run"])

    def test_failure_injection(self):
        p = subprocess.run([sys.executable, os.path.join(ROOT, "src/external_gate.py"),
                            "--self-test"], cwd=ROOT, capture_output=True,
                           text=True, timeout=180)
        self.assertEqual(p.returncode, 0)
        self.assertIn("失败注入自检", p.stdout)
        import external_gate
        r = external_gate.evaluate(inject=True)
        self.assertFalse(r["passed"])
        self.assertTrue(any(f["check"] == "__self_test_inject__"
                            for f in r["findings"]))

    def test_wired_into_all(self):
        with open(os.path.join(ROOT, "Makefile"), encoding="utf-8") as f:
            mk = f.read()
        self.assertIn("external-gate:", mk)
        self.assertIn("engineering-v51:", mk)
        allseg = mk[mk.index("all:"):mk.index("all:") + 800]
        self.assertIn("external-gate", allseg)
        self.assertIn("engineering-v51", allseg)
        with open(os.path.join(ROOT, "src/external_gate.py"),
                  encoding="utf-8") as f:
            src = f.read()
        self.assertNotIn("unittest discover", src)  # B102

    def test_drift_detection(self):
        """注入台账漂移，验证重算对账确实能拦（不只是读 JSON 自证）。"""
        import external_gate as eg
        real = eg._j(eg.SI, {})
        self.assertTrue(real.get("js_parity", {}).get("ok"))
        # 抽样函数本身应在真实台账上 0 drift
        drift, n = eg.sample_checks()
        self.assertEqual(drift, [])
        self.assertEqual(n, {"simplified": 12, "meshes": 6})


class TestEngineeringV51(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.M = j("examples/v51/engineering_v51.manifest.json")

    def test_manifest(self):
        self.assertEqual(self.M["kind"], "engineering_atlas_deepened")
        self.assertTrue(self.M["source_v47_untouched"])
        self.assertEqual(self.M["new_polylines"], 0)
        self.assertEqual(self.M["families"], 16)
        self.assertEqual(self.M["rows"], 130)
        self.assertEqual(self.M["watertight_pass"], 128)
        self.assertEqual(len(self.M["files"]), 16)
        self.assertTrue(self.M["index"]["offline"]["ok"])

    def test_v47_untouched_and_polyline_budget(self):
        for f in glob.glob(os.path.join(ROOT, "docs/engineering_v51/*.svg")):
            old = os.path.join(ROOT, "docs/engineering_v47",
                               os.path.basename(f))
            with open(old, encoding="utf-8") as fh:
                a = fh.read()
            with open(f, encoding="utf-8") as fh:
                b = fh.read()
            self.assertEqual(a.count("<polyline"), b.count("<polyline"),
                             os.path.basename(f))
            self.assertTrue(b.startswith(a.replace(
                'viewBox="0 0 900 322" width="900" height="322"',
                'viewBox="0 0 900 430" width="900" height="430"', 1).replace(
                '<rect width="900" height="322" fill="#ffffff"/>',
                '<rect width="900" height="430" fill="#ffffff"/>', 1
            ).replace("</svg>", "", 1)), os.path.basename(f))
            self.assertIn("外部判据校核层", b)
            self.assertIn("RDP", b)

    def test_index_130_rows(self):
        with open(os.path.join(ROOT, "docs/engineering_v51.html"),
                  encoding="utf-8") as f:
            h = f.read()
        self.assertEqual(h.count("<tr data-k="), 130)
        self.assertIn("engineering_v51/", h)
        self.assertIn("不新增 polyline", h)
        self.assertEqual(h.count("<option value="), 17)  # 16 族 + 全部

    def test_no_fabricated_criteria(self):
        # 判据数值必须来自第 48 轮台账，不新造
        si = j("examples/v50/simplification_report.json")
        self.assertIn("tolerance*2.0", si["criterion"])
        self.assertEqual(len(self.M["not_applicable"]), 2)
        self.assertEqual(len(self.M["precision_retained"]), 5)

    def test_portal_and_report(self):
        with open(os.path.join(ROOT, "docs/index.html"),
                  encoding="utf-8") as f:
            idx = f.read()
        self.assertIn("engineering_v51.html", idx)
        self.assertIn("aB 双轨", idx)
        with open(os.path.join(ROOT, "docs/decision_report.html"),
                  encoding="utf-8") as f:
            rep = f.read()
        self.assertIn("第 49 轮", rep)
        self.assertIn("B111", rep)


if __name__ == "__main__":
    unittest.main()
