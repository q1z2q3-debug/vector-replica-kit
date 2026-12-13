#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.6 形制第三批 20 件：候选池审计 / 97 件九组 / 单变量 / 下游诚实。"""
import json
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import verify_v46    # noqa: E402
import v46_forms     # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestThirdBatchForms(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.D, cls.h = verify_v46._data(verify_v46.PAGE)
        cls.M = verify_v46.MAN

    def test_gate_passed(self):
        r = verify_v46.main()
        self.assertTrue(r["passed"], r["failed"])
        self.assertEqual(r["checks_n"], 22)

    def test_20_forms_7_families(self):
        fs = v46_forms.all_forms()
        self.assertEqual(len(fs), 20)
        self.assertEqual(len({f["family"] for f in fs}), 7)
        self.assertEqual(v46_forms.CANDIDATE_N, 53)
        self.assertTrue(v46_forms.gap3_gate(fs)["passed"])
        for f in fs:
            self.assertEqual(len(f["profile"]), 30)
            self.assertTrue(f["era"] and f["features"])
            self.assertGreater(f["unroll_ratio"], .8)

    def test_candidate_pool_audited(self):
        p = v46_forms.CANDIDATES
        self.assertEqual(len(p), 7)
        self.assertEqual(sum(len(v) for v in p.values()), 53)
        self.assertIn("摇铃尊", p["瓶类"])
        self.assertIn("帽筒", p["杂器类"])

    def test_registry_97_old_preserved(self):
        r = j("examples/v46/forms/registry_v46.json")["cases"]
        old = {c["key"]: c for c in
               j("examples/v36/forms/registry_v36.json")["cases"]}
        self.assertEqual(len(r), 97)
        exempt = {"meiping", "gourd"}
        for c in r:
            if c["key"] in old and c["key"] not in exempt:
                self.assertEqual(c["profile"], old[c["key"]]["profile"])

    def test_single_variable(self):
        D44, _ = verify_v46._data(verify_v46.P44)
        old = {c["key"]: c for c in D44["cases"]}
        for c in self.D["cases"]:
            if c["key"] in old:
                self.assertEqual(c["verts"], old[c["key"]]["verts"])
        self.assertEqual(self.D["dims"]["rows"], D44["dims"]["rows"])
        self.assertEqual(self.D["geom_rings"], D44["geom_rings"])
        self.assertTrue(self.M["single_variable"]["old_77_verts"])

    def test_fifteenth_derivation(self):
        h = self.h
        for k in ('data-mode="gap3">㉑ 形制谱', "function drawGap3",
                  'else if(k==="j"||k==="J")setMode("gap3")',
                  "第十五次强校验派生", "尺寸体系待扩",
                  "let renderer,scene,camera,gridObj,boneObj,"):
            self.assertIn(k, h)

    def test_browser_report(self):
        r = j("out/v46/v46_browser_report.json")
        self.assertTrue(r["passed"], r["failed"])
        self.assertEqual(r["detail"]["boot"]["cases"], 97)
        self.assertGreater(r["detail"]["mode21"]["painted"], 4000)
        self.assertTrue(r["detail"]["drag"]["changed"])

    def test_downstream_honest(self):
        self.assertEqual(len(self.D["gap3"]["downstream_pending"]), 3)
        self.assertIn("不伪造同步", self.M["declaration"])
        self.assertIn("不宣称审美提升", self.M["declaration"])


if __name__ == "__main__":
    unittest.main()
