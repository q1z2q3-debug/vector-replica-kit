#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.7 候选池闭合 + A 轨下游对齐：130 件 / 16 族 / 1408 刻度 / 历史不动。"""
import json
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import verify_v47    # noqa: E402
import v47_forms     # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestPoolClosed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.D, cls.h = verify_v47._data(verify_v47.PAGE)
        cls.M = verify_v47.MAN

    def test_hard_gate(self):
        r = verify_v47.main()
        self.assertTrue(r["passed"], r["failed"])
        # B96：B94 补 no_orphan_artifacts 后闸门为 33 项；单测以 verify
        # 实际 checks 集合为唯一口径，不再写死旧数导致状态增长即假失败。
        self.assertEqual(r["checks_n"], len(r["checks"]))
        self.assertGreaterEqual(r["checks_n"], 33)
        self.assertTrue(r["checks"]["no_orphan_artifacts"])

    def test_33_forms_and_pool_closed(self):
        fs = v47_forms.all_forms()
        self.assertEqual(len(fs), 33)
        self.assertEqual(len({f["family"] for f in fs}), 7)
        self.assertTrue(v47_forms.pool_closed())
        self.assertTrue(v47_forms.gap4_gate(fs)["passed"])
        for f in fs:
            self.assertEqual(len(f["profile"]), 30)
            self.assertTrue(f["era"] and f["features"] and f["caveat"])
            self.assertGreater(f["unroll_ratio"], .8)

    def test_pool_accounting(self):
        self.assertEqual(v47_forms.REMAINING_N, 33)
        self.assertEqual(v46_n(), 53)
        self.assertEqual(v47_forms.REMAINING_N + 20, 53)

    def test_registry_130(self):
        r = j("examples/v47/forms/registry_v47.json")["cases"]
        old = {c["key"]: c for c in
               j("examples/v46/forms/registry_v46.json")["cases"]}
        self.assertEqual(len(r), 130)
        exempt = {"meiping", "gourd"}
        for c in r:
            if c["key"] in old and c["key"] not in exempt:
                self.assertEqual(c["profile"], old[c["key"]]["profile"])

    def test_downstream_130(self):
        t = j("examples/v47/全谱三视图与尺寸全表_v47.json")
        d = j("examples/v47/dims_ledger_v47.json")
        u = j("examples/v47/uv_arc_v47.json")
        self.assertEqual(t["count"], 130)
        self.assertEqual(len(t["rows"]), 130)
        self.assertEqual(t["families"], 16)
        self.assertEqual(d["count"], 130)
        self.assertEqual(d["ticks_total"], 1408)
        self.assertEqual(sorted(d["na_keys"]), ["gourd", "meiping"])
        self.assertEqual(u["count"], 130)
        self.assertEqual(sum(1 for x in u["rows"].values()
                             if x["delta"] is None), 2)

    def test_old_77_exact(self):
        old = {r["key"]: r for r in
               j("examples/v39/全谱三视图与尺寸全表.json")["rows"]}
        new = {r["key"]: r for r in
               j("examples/v47/全谱三视图与尺寸全表_v47.json")["rows"]}
        KEYS = ("triview", "unwrap_ratio", "rmax", "h_px", "family",
                "era", "facets", "interp", "seam", "triview_ok",
                "max_disagreement", "caveat", "parts", "source_note")
        for k in old:
            for q in KEYS:
                self.assertEqual(new[k][q], old[k][q], (k, q))

    def test_single_variable(self):
        D46, _ = verify_v47._data(verify_v47.P46)
        old = {c["key"]: c for c in D46["cases"]}
        for c in self.D["cases"]:
            if c["key"] in old:
                self.assertEqual(c["verts"], old[c["key"]]["verts"])
        self.assertEqual(self.D["geom_rings"], D46["geom_rings"])
        self.assertEqual(self.D["gap3"], D46["gap3"])
        ok, bad = verify_v47.history_untouched()
        self.assertTrue(ok, bad)

    def test_16th_derivation(self):
        h = self.h
        for k in ('data-mode="gap4">㉒ 候选池闭合', "function drawGap4",
                  'else if(k==="k"||k==="K")setMode("gap4")',
                  "第十六次强校验派生", "台账缺件（不应发生）",
                  "let renderer,scene,camera,gridObj,boneObj,"):
            self.assertIn(k, h)
        self.assertNotIn("尺寸体系待扩", h)

    def test_every_case_has_dims(self):
        self.assertTrue(all(c["key"] in self.D["dims"]["rows"]
                            for c in self.D["cases"]))
        na = [k for k, v in self.D["dims"]["rows"].items() if v["na"]]
        self.assertEqual(sorted(na), ["gourd", "meiping"])

    def test_browser_report(self):
        r = j("out/v47/v47_browser_report.json")
        self.assertTrue(r["passed"], r["failed"])
        self.assertEqual(r["detail"]["boot"]["cases"], 130)
        self.assertGreater(r["detail"]["mode22"]["painted"], 4000)
        self.assertTrue(r["detail"]["drag"]["changed"])

    def test_manifest_declaration(self):
        self.assertEqual(self.M["version"], "4.7")
        self.assertTrue(self.M["pool"]["closed"])
        self.assertIn("不宣称审美提升", self.M["declaration"])


def v46_n():
    import v46_forms
    return v46_forms.CANDIDATE_N


if __name__ == "__main__":
    unittest.main()
