#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.2 用户选择 A 后，五项提案落地的硬验收。"""
import json
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "plugins"))   # 故意与 src 同时进 path，测命名冲突
import plugin_kit      # noqa: E402
import adaptive_judge  # noqa: E402
import guidance_compile  # noqa: E402
from src import spectrum_router  # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestDecisionWrittenBack(unittest.TestCase):
    def test_pending_decided(self):
        """裁决历史必须有 A 落地记录；瞬时状态可为新一轮 awaiting_user_choice。"""
        d = j("pending_decision.json")
        self.assertIn(d["status"], ("decided", "awaiting_user_choice"))
        a = [h for h in d.get("history", []) if "落地提案" in str(h.get("chosen"))]
        self.assertTrue(a, "裁决历史丢失")
        self.assertEqual(a[0]["status"], "landed")

    def test_g25_in_guidance(self):
        g = j("guidance.json")
        x = next(i for i in g["items"] if i["id"] == "G25")
        self.assertEqual(x["status"], "landed")
        self.assertEqual(x["chosen"], "A 落地提案")
        for a in x["landed"]:
            self.assertTrue(os.path.exists(
                os.path.join(ROOT, a.split("#")[0].split(":")[0])), a)


class TestProposalsLanded(unittest.TestCase):
    def test_all_landed_with_passing_verification(self):
        d = j("plugins/proposals.json")
        items = d["skill_proposals"] + d["plugin_proposals"]
        self.assertEqual(len(items), 5)
        for x in items:
            self.assertEqual(x["status"], "landed", x["id"])
            self.assertTrue(x["verification"]["ok"], x["id"])
            self.assertTrue(os.path.exists(os.path.join(ROOT, x["landed_asset"])))


class TestAdaptiveJudge(unittest.TestCase):
    def test_three_cases(self):
        r = adaptive_judge.health_check(ROOT)
        self.assertTrue(r["ok"])
        self.assertEqual(len(r["cases"]), 3)
        self.assertTrue(all(c["gates_with_reason"] for c in r["cases"]))

    def test_gate_not_infinite(self):
        """filled_block 跨参数门槛必须按案例标定，不能用默认无穷放水。"""
        g = adaptive_judge.JUDGE_TABLE["filled_block"]["gates"]
        self.assertIn("cross_param_max_deviation_px", g)
        self.assertLess(g["cross_param_max_deviation_px"], 1e8)


class TestSpectrumRouter(unittest.TestCase):
    def test_no_name_collision_recursion(self):
        """src 与 plugins 同时进 sys.path 时插件自检不得递归。"""
        self.assertTrue(plugin_kit.probe(ROOT, "spectrum-router")["ok"])

    def test_polygon_passthrough_zero_loss(self):
        r = spectrum_router.route_svg(os.path.join(ROOT, "out/hex_结构版.svg"))
        self.assertEqual(r["design"], 0)
        self.assertEqual(r["veto"], 0)
        self.assertLessEqual(r["passthrough_max_deviation_px"], 1e-4)

    def test_curves_budget_and_bounded_deviation(self):
        r = spectrum_router.route_svg(os.path.join(ROOT, "out/refine_final/refined.svg"))
        self.assertGreater(r["design"], 0)
        self.assertGreater(r["param_change"], 0)
        self.assertLessEqual(r["design_max_deviation_px"], 30.0)
        self.assertEqual(r["veto"], 0)


class TestGuidanceCompile(unittest.TestCase):
    def test_five_cues(self):
        self.assertTrue(guidance_compile.health_check(ROOT)["ok"])

    def test_no_fake_landed(self):
        r = guidance_compile.compile_cue("随便一句新方向")
        self.assertTrue(r["landed"])
        for a in r["landed"]:
            self.assertTrue(os.path.exists(os.path.join(ROOT, a)))


class TestRegistry(unittest.TestCase):
    def test_three_plugins_valid_and_healthy(self):
        reg = plugin_kit.load_registry(ROOT)
        self.assertEqual(len(reg["plugins"]), 3)
        for p in reg["plugins"]:
            self.assertTrue(plugin_kit.validate(p)[0])
            self.assertTrue(plugin_kit.probe(ROOT, p["id"])["ok"], p["id"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
