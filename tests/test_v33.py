#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.3：继续推进 —— 补谱可判定 / gen5 不凑数 / 校核不自证 / 回流主产物。"""
import json
import os
import sys
import unittest

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import phase33 as p33              # noqa: E402
import gen5_gate as g5             # noqa: E402
import innovation_gate as ig       # noqa: E402
import classical_forms as cf       # noqa: E402
import wire3d_ab                   # noqa: E402
import build_3d_page_v33           # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestPhase2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fs = p33.all_phase2()
        cls.g = p33.gate_phase2(cls.fs)

    def test_four_named_forms_done(self):
        self.assertEqual(len(self.fs), 4)
        self.assertEqual({f["key"] for f in self.fs},
                         {"zhihu", "zhadou", "fengwei", "bangchui"})
        titles = " ".join(f["title"] for f in self.fs)
        for name in ("执壶", "渣斗", "凤尾尊", "棒槌瓶"):
            self.assertIn(name, titles)

    def test_ten_checks_all_green_and_phase1_untouched(self):
        self.assertEqual(len(self.g["checks"]), 10)
        self.assertTrue(all(self.g["checks"].values()))
        self.assertTrue(self.g["passed"])
        self.assertEqual(self.g["canonical_total"], 18)
        self.assertTrue(self.g["checks"]["phase1_gate_still_green"])
        self.assertTrue(self.g["checks"]["doc_anchor_unchanged"])

    def test_each_has_full_dossier_and_ratio(self):
        for f in self.fs:
            self.assertTrue(f["era"] and f["features"] and f["family"], f["key"])
            self.assertEqual(len(f["profile"]), f["n"], f["key"])
            self.assertEqual(len(f["sha256"]), 64, f["key"])
            self.assertAlmostEqual(f["unroll_ratio"],
                                   2 * np.pi * f["r_max_over_h"], places=3)
            self.assertEqual(f["zero_distortion_h_px"],
                             int(round(2048 / f["unroll_ratio"])), f["key"])

    def test_zhihu_caveat_honest(self):
        z = next(f for f in self.fs if f["key"] == "zhihu")
        self.assertIn("流/柄", z["caveat"])
        self.assertIn("待做", z["caveat"])
        self.assertIn("执壶仅立回转主体", self.g["caveat"])

    def test_no_key_collision_with_phase1(self):
        old = {f["key"] for f in cf.all_classical()}
        self.assertTrue(all(f["key"] not in old for f in self.fs))


class TestFretAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = p33.fret_audit()

    def test_measured_not_hardcoded_six(self):
        self.assertEqual(self.a["verdict"], "符合")
        self.assertEqual(len(self.a["rows"]), 14)
        # 文档写 6，本链实测中位不等于 6 → 明确不硬套
        self.assertNotAlmostEqual(self.a["measured_ratio_median"], 6.0,
                                  delta=1.0)
        self.assertFalse(self.a["doc_six_applies_to_this_chain"])
        self.assertIn("不硬套", self.a["honest_note"])

    def test_unit_counts_divide_period_and_no_resize(self):
        self.assertTrue(self.a["unit_counts_all_divide_period"])
        self.assertEqual(self.a["period"], 2024)
        self.assertIn("不缩回", self.a["crossfade_note"])
        self.assertIn(2024, self.a["divisors"])

    def test_reason_is_structure_not_number(self):
        self.assertIn("没有独立颈部回纹带", self.a["chain_design"])


class TestDocsAlignment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.A = j("out/v33/v33.manifest.json")["docs_alignment"]

    def test_twenty_two_items_and_counts(self):
        self.assertEqual(self.A["total"], 22)
        self.assertEqual(len(self.A["items"]), 22)
        self.assertEqual(self.A["counts"],
                         {"符合": 13, "部分符合": 3, "待做": 5, "不适用": 1})

    def test_five_real_gaps_named(self):
        todo = [x["id"] for x in self.A["items"] if x["verdict"] == "待做"]
        self.assertEqual(todo, ["D02", "D16", "D17", "D19", "D20"])
        self.assertIn("差 24 卷", self.A["items"][1]["evidence"])

    def test_browser_ok_not_self_certified(self):
        d22 = next(x for x in self.A["items"] if x["id"] == "D22")
        self.assertIn("v3.2 已落盘", d22["evidence"])
        self.assertIn("独立复验", d22["evidence"])

    def test_coldstore_honest_not_applicable(self):
        d12 = next(x for x in self.A["items"] if x["id"] == "D12")
        self.assertEqual(d12["verdict"], "不适用")
        self.assertIn("不假装有冷存", d12["evidence"])

    def test_partial_not_upgraded_to_conform(self):
        part = [x["id"] for x in self.A["items"]
                if x["verdict"] == "部分符合"]
        self.assertEqual(sorted(part), ["D15", "D18", "D21"])


class TestGen5(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = j("out/v33/v33.manifest.json")
        cls.full = cls.m["gen5"]     # g5.build() 的 manifest 层
        cls.g = cls.full["gen5"]     # gen5 数据表

    def test_four_intents_only_three_pass_no_padding(self):
        self.assertEqual(self.g["intents_attempted"], 4)
        self.assertEqual(self.g["intents_passed"], 3)
        self.assertEqual(len(self.g["cases"]), 3)
        self.assertIn("不补第 4 件", self.g["no_padding_note"])
        self.assertEqual(len(self.g["rejected_intents"]), 1)
        self.assertEqual(self.g["rejected_intents"][0]["id"], "G03")

    def test_J6_new_criterion_recorded(self):
        self.assertIn("J6", self.full["criteria"])
        self.assertIn("0.12", self.full["criteria"]["J6"])
        for c in self.g["cases"]:
            self.assertGreaterEqual(c["J6_min_l1"], g5.GEN4_MIN,
                                    c["key"])

    def test_pool_accept_rate_and_cohort(self):
        self.assertEqual(self.g["pool_size"], 560)
        self.assertAlmostEqual(self.g["accept_rate"], .0054, places=4)
        self.assertTrue(self.g["cohort"]["passed"])
        self.assertGreater(self.g["cohort"]["mean_l1"], ig.COHORT_MIN)

    def test_v4_prompt_has_counterexample_numbers(self):
        e = self.full["prompt_evolution"]
        self.assertEqual([x["version"] for x in e],
                         ["v1", "v2", "v3", "v4"])
        t = e[3]["text"]
        self.assertIn("0.322", t)
        self.assertIn("0.0679", t)
        self.assertIn("不要重犯", t)
        self.assertIn("反例", e[3]["note"])

    def test_two_new_divergences_not_adopted(self):
        d = self.full["divergence"]
        self.assertFalse(d["divergence_3"]["accepted"])
        self.assertLess(d["divergence_3"]["verdict"]["features"]["v_max"],
                        .75)
        self.assertFalse(d["divergence_4"]["accepted"])
        self.assertLess(d["divergence_4"]["ai_mean_l1"],
                        d["divergence_4"]["gen5_mean_l1"] * .65)
        self.assertEqual(d["divergence_4"]["ai_out_dims"], 0)
        for n in d["quarantine"]:
            self.assertTrue(os.path.exists(os.path.join(
                ROOT, "examples/v33/assets", n)), n)

    def test_provenance_three_frozen_assets(self):
        p = self.full["provenance"]
        self.assertEqual(len(p), 3)
        for n, v in p.items():
            self.assertEqual(len(v["sha256"]), 64, n)
            self.assertNotIn("PLACEHOLDER", v["url"], n)
            self.assertTrue(v["frozen_on_disk"], n)


class TestMainProduct(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = j("out/v33/v33.manifest.json")

    def test_six_groups_forty_three_models(self):
        self.assertEqual(self.m["registry"]["counts"],
                         {"classical": 16, "classical2": 4,
                          "legacy": 5, "intake": 11,
                          "gen4": 4, "gen5": 3})
        self.assertEqual(self.m["registry"]["total"], 43)
        self.assertEqual(self.m["page"]["models"], 43)
        self.assertEqual(self.m["focus"], "zhihu")

    def test_done_this_round_recorded(self):
        d = " ".join(self.m["done_this_round"])
        for s in ("补谱 4 件", "gen5", "22 条"):
            self.assertIn(s, d)

    def test_old_six_shells_unchanged(self):
        old = {x["key"]: x["shell_sha256_after"] for x in
               j("out/wire3d_ab/ab.manifest.json")["structure"]}
        ms, _ = wire3d_ab.build_all_ab(
            os.path.join(ROOT, "examples/v33/forms/registry_v33.json"))
        self.assertEqual(len(ms), 43)
        for m in ms:
            if m["key"] in old:
                self.assertEqual(m["structure"]["shell_sha256_after"],
                                 old[m["key"]], m["key"])

    def test_v32_cases_preserved(self):
        a = j("examples/v32/forms/registry_v32.json")
        b = j("examples/v33/forms/registry_v33.json")
        old = {c["key"]: c.get("profile") for c in a["cases"]}
        for c in b["cases"]:
            if c["key"] in old and old[c["key"]] is not None:
                self.assertEqual(c["profile"], old[c["key"]], c["key"])
        self.assertTrue(any(c["group"] == "intake" for c in b["cases"]))

    def test_template_derivation_strong_checked(self):
        with self.assertRaises(ValueError):
            build_3d_page_v33.derive_v33_template(
                "<html>没有目标片段</html>")

    def test_page_offline_and_all_layers(self):
        p = os.path.join(ROOT, "out/v33/继续推进_拓扑线框可旋转3D.html")
        with open(p, encoding="utf-8") as fh:
            t = fh.read()
        for s in ('data-mode="docs"', "drawDocs", "43 器型六组",
                  "经典轨二期", "不凑第 4 件", "文档 22 条",
                  '"classical2"', '"gen5"', "zhihu", "J6",
                  "data:image/jpeg;base64,"):
            self.assertIn(s, t, s)
        self.assertNotIn("<script src=", t)
        self.assertNotIn('z(" ")', t)
        self.assertTrue(self.m["page"]["offline"]["ok"])
        self.assertNotIn("http://yb.woa.com", t)

    def test_browser_report(self):
        r = j("examples/v33/v33_browser_report.json")
        self.assertTrue(r["ok"])
        s = r["runtime"]
        self.assertEqual(s["caseN"], 43)
        self.assertEqual(s["groups"], {"classical": 16, "classical2": 4,
                                       "legacy": 5, "intake": 11,
                                       "gen4": 4, "gen5": 3})
        self.assertEqual(s["grpN"], 6)
        self.assertEqual(s["pendN"], 11)
        self.assertEqual(s["phase2N"], 4)
        self.assertEqual(s["gen5N"], 3)
        self.assertEqual(s["docCounts"], {"符合": 13, "部分符合": 3,
                                          "待做": 5, "不适用": 1})
        self.assertEqual([x["key"] for x in r["phase2"]],
                         ["zhihu", "zhadou", "fengwei", "bangchui"])
        self.assertEqual([x["key"] for x in r["gen5"]],
                         ["g01", "g02", "g04"])
        self.assertEqual(r["docs_view"]["mode"], "docs")
        self.assertTrue(r["innovation_regression_ok"])
        self.assertTrue(r["classical_regression_ok"])
        self.assertTrue(r["drag_changed_pixels"])
        self.assertGreater(abs(r["yaw_after_drag"] - .62), .3)
        self.assertEqual(r["console_page_errors"], [])
        self.assertTrue(r["offline"]["ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
