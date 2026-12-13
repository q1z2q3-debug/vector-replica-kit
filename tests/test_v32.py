#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.2：按闸门启动创新轨 —— 判据可判定 / 受理不虚报 / 分歧不硬造。"""
import json
import os
import sys
import unittest

import numpy as np
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import innovation_gate as ig    # noqa: E402
import v32_loop as loop         # noqa: E402
import wire3d_ab                # noqa: E402
import build_3d_page_v32        # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestInnovationCriteria(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cs = ig.classic_shapes()
        cls.bounds = ig.classic_bounds()

    def test_five_dimensions_and_bounds_from_classic_canon(self):
        self.assertEqual(len(self.cs), 14)
        self.assertEqual(set(ig.FEATURES),
                         {"v_max", "mouth", "foot", "waist", "shoulder"})
        for k in ig.FEATURES:
            lo, hi = self.bounds[k]
            self.assertLess(lo, hi, k)

    def test_shape_comparison_is_scale_free(self):
        """先各自 rmax 归一，绝对尺度不同也能只比形状。"""
        import classical_forms as cf
        p = cf.all_classical()[0]["profile"]
        a = ig._resample([(v, r * 3.7) for v, r in p])
        b = ig._resample(p)
        self.assertAlmostEqual(float(np.abs(a - b).mean()), 0.0, places=6)
        self.assertAlmostEqual(float(a.max()), 1.0, places=6)

    def test_classic_form_fails_innovation_gate(self):
        """经典器型自己必须过不了创新判据（防判据形同虚设）。"""
        f = ig.classic_forms_probe() if hasattr(ig, "classic_forms_probe") \
            else None
        import classical_forms as cf
        for c in cf.all_classical()[:4]:
            v = ig.judge(c["title"], c["profile"], self.cs, self.bounds)
            self.assertFalse(v["passed"], c["key"])
            self.assertTrue(v["classic_names_hit"] or
                            v["shape_l1"] < ig.DIST_MIN, c["key"])

    def test_name_blacklist_catches_classic_names(self):
        import classical_forms as cf
        for name in ("梅瓶", "玉壶春瓶", "花觚", "八方蒜头瓶", "大龙缸"):
            v = ig.judge(name, cf.all_classical()[1]["profile"],
                         self.cs, self.bounds)
            self.assertFalse(v["checks"]["J1_name_clean"], name)

    def test_judge_is_deterministic(self):
        import classical_forms as cf
        p = cf.all_classical()[0]["profile"]
        a = ig.judge("N99 · 测试", p, self.cs, self.bounds)
        b = ig.judge("N99 · 测试", p, self.cs, self.bounds)
        self.assertEqual(a["sha256"], b["sha256"])
        self.assertEqual(a["shape_l1"], b["shape_l1"])


class TestIntake(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.i = ig.review_v30_intake()
        cls.m = j("out/v32/v32.manifest.json")

    def test_all_eleven_moved_to_under_review(self):
        self.assertEqual(self.i["total"], 11)
        self.assertEqual(self.i["previous_state"], "pending（v3.1 挂起待启）")
        self.assertEqual(self.i["intake_state"], "under_review")
        self.assertEqual(len(self.i["items"]), 11)

    def test_zero_upgraded_as_innovation(self):
        """转在研 ≠ 升格成果：B22 不重演。"""
        self.assertEqual(self.i["admitted_as_innovation"], 0)
        self.assertEqual(self.m["intake"]["admitted_as_innovation"], 0)
        self.assertEqual(self.i["counts"],
                         {"归位经典轨": 9, "另库存疑": 2})

    def test_every_item_has_reason_and_checks(self):
        for x in self.i["items"]:
            self.assertTrue(x["reason"], x["key"])
            self.assertIn(x["status"],
                          ("归位经典轨", "另库存疑", "受理通过"), x["key"])
            self.assertGreaterEqual(len(x["checks"]), 4, x["key"])


class TestGen4(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = j("out/v32/v32.manifest.json")

    def test_pool_and_accept_rate(self):
        g = self.m["gen4"]
        self.assertEqual(g["pool_size"], 480)
        self.assertEqual(len(g["cases"]), 4)
        self.assertAlmostEqual(g["accept_rate"], 0.0083, places=4)
        self.assertGreater(len(g["reject_reasons"]), 0)

    def test_four_winners_all_pass_criteria(self):
        import classical_forms as cf
        cs, b = ig.classic_shapes(), ig.classic_bounds()
        reg = j("examples/v32/forms/registry_v32.json")
        gen4 = [c for c in reg["cases"] if c.get("group") == "gen4"]
        self.assertEqual(len(gen4), 4)
        for c in gen4:
            v = ig.judge(c["title"], c["profile"], cs, b)
            self.assertTrue(v["passed"], c["key"])
            self.assertGreaterEqual(v["shape_l1"], ig.DIST_MIN, c["key"])
            self.assertGreaterEqual(len(v["out_of_range"]), 2, c["key"])

    def test_cohort_not_converged(self):
        c = self.m["gen4"]["cohort"]
        self.assertTrue(c["passed"])
        self.assertGreaterEqual(c["mean_l1"], ig.COHORT_MIN)
        self.assertGreater(c["min_l1"], 0)

    def test_gen4_names_avoid_classic_canon(self):
        reg = j("examples/v32/forms/registry_v32.json")
        for c in reg["cases"]:
            if c.get("group") == "gen4":
                for name in ig.CLASSIC_NAMES:
                    self.assertNotIn(name, c["title"], c["key"])


class TestBidirectionalAndDivergence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = j("out/v32/v32.manifest.json")

    def test_prompt_evolution_three_versions_v3_is_mine(self):
        e = self.m["prompt_evolution"]
        self.assertEqual([x["version"] for x in e], ["v1", "v2", "v3"])
        self.assertIn("我 → AI", e[2]["direction"])
        self.assertEqual(e[2]["numbers_from"],
                         "innovation_gate.classic_bounds()（14 件经典谱实测边界）")
        self.assertIn("0.75", e[2]["text"])
        self.assertIn("0.33", e[2]["text"])

    def test_divergence_1_ai_did_not_meet_my_numbers(self):
        d = self.m["divergence"]["divergence_1"]
        self.assertFalse(d["accepted"])
        self.assertLess(d["verdict"]["features"]["v_max"],
                        self.m["criteria"]["bounds"]["v_max"][1])
        self.assertIn("J3_feature_novelty", d["conflicts"])

    def test_divergence_2_converged_and_not_adopted(self):
        d = self.m["divergence"]["divergence_2"]
        self.assertFalse(d["accepted"])
        self.assertLess(d["ai_mean_l1"], d["gen4_mean_l1"] * .65)
        self.assertEqual(d["ai_out_dims_total"], 0)
        self.assertGreaterEqual(d["gen4_out_dims_total"], 8)
        self.assertEqual(len(d["cell_verdicts"]), 4)
        self.assertTrue(all(not v["passed"] for v in d["cell_verdicts"]))

    def test_no_forced_gen5_and_quarantine_kept(self):
        d = self.m["divergence"]
        self.assertTrue(d["both_not_adopted"])
        self.assertFalse(d["gen5_forced"])
        self.assertEqual(self.m["gen5_admitted"], 0)
        for n in d["quarantine"]:
            self.assertTrue(os.path.exists(os.path.join(
                ROOT, "examples/v32/assets", n)), n)

    def test_provenance_three_assets_frozen(self):
        p = self.m["provenance"]
        self.assertEqual(len(p), 3)
        for n, v in p.items():
            self.assertEqual(len(v["sha256"]), 64, n)
            self.assertTrue(v["frozen_on_disk"], n)
            self.assertTrue(os.path.exists(os.path.join(
                ROOT, "examples/v32/assets", n)), n)


class TestMainProduct(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = j("out/v32/v32.manifest.json")

    def test_four_groups_and_thirty_six_models(self):
        self.assertEqual(self.m["registry"]["counts"],
                         {"classical": 16, "legacy": 5,
                          "intake": 11, "gen4": 4})
        self.assertEqual(self.m["registry"]["total"], 36)
        self.assertEqual(self.m["page"]["models"], 36)
        self.assertEqual(self.m["focus"], "n01")

    def test_old_six_shells_unchanged(self):
        old = {x["key"]: x["shell_sha256_after"] for x in
               j("out/wire3d_ab/ab.manifest.json")["structure"]}
        ms, _ = wire3d_ab.build_all_ab(
            os.path.join(ROOT, "examples/v32/forms/registry_v32.json"))
        self.assertEqual(len(ms), 36)
        for m in ms:
            if m["key"] in old:
                self.assertEqual(m["structure"]["shell_sha256_after"],
                                 old[m["key"]], m["key"])

    def test_v31_classical_cases_untouched(self):
        a = j("examples/v31/forms/registry_v31.json")
        b = j("examples/v32/forms/registry_v32.json")
        # meiping / gourd 是引擎轨，剖面走别的字段，不参与此比对
        old = {c["key"]: c["profile"] for c in a["cases"]
               if "profile" in c}
        for c in b["cases"]:
            if c["key"] in old and c.get("group") != "intake":
                self.assertEqual(c["profile"], old[c["key"]], c["key"])
        self.assertEqual(len(old), 30)

    def test_intake_cases_preserved_not_deleted(self):
        reg = j("examples/v32/forms/registry_v32.json")
        intake = [c for c in reg["cases"] if c.get("group") == "intake"]
        self.assertEqual(len(intake), 11)
        self.assertTrue(all("v3.2 受理裁决" in c["source_note"]
                            for c in intake))

    def test_template_derivation_strong_checked(self):
        with self.assertRaises(ValueError):
            build_3d_page_v32.derive_v32_template(
                "<html>没有目标片段</html>")

    def test_page_offline_and_all_layers(self):
        p = os.path.join(ROOT, "out/v32/创新轨_拓扑线框可旋转3D.html")
        with open(p, encoding="utf-8") as fh:
            t = fh.read()
        for s in ('data-mode="innovation"', 'drawInnovation', "已启动 · gen4 在研",
                  "0 件升格", "五条判据", "不硬造 gen5", '"gen4"', '"intake"',
                  "n01", "族内离散度", "data:image/jpeg;base64,"):
            self.assertIn(s, t, s)
        self.assertNotIn("<script src=", t)
        self.assertTrue(self.m["page"]["offline"]["ok"])
        self.assertNotIn("http://yb.woa.com", t)

    def test_browser_report(self):
        r = j("examples/v32/v32_browser_report.json")
        self.assertTrue(r["ok"])
        s = r["runtime"]
        self.assertEqual(s["caseN"], 36)
        self.assertEqual(s["groups"], {"classical": 16, "legacy": 5,
                                       "intake": 11, "gen4": 4})
        self.assertEqual(s["grpN"], 4)
        self.assertEqual(s["pendN"], 11)
        self.assertEqual(s["gen4BtnPend"], 0)
        self.assertEqual(s["pool"], 480)
        self.assertEqual(s["d2da"], 0)
        self.assertEqual([x["key"] for x in r["gen4"]],
                         ["n01", "n02", "n03", "n04"])
        self.assertTrue(r["innovation_view"]["a"])
        self.assertTrue(r["innovation_view"]["b"])
        self.assertTrue(r["classical_regression_ok"])
        self.assertEqual(r["intake_still_clickable"]["group"], "intake")
        self.assertTrue(r["drag_changed_pixels"])
        self.assertEqual(r["console_page_errors"], [])
        self.assertTrue(r["offline"]["ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
