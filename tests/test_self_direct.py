#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""自指导引擎、指导语料、技能注册表与插件契约的单测（v2.0）。"""
import json
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import self_direct  # noqa: E402
import plugin_kit   # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestSatisfaction(unittest.TestCase):
    def test_dims_and_range(self):
        s = self_direct.satisfaction(self_direct.load(ROOT))
        self.assertEqual(set(s) - {"total"}, set(self_direct.DIMS))
        for d in self_direct.DIMS:
            self.assertGreaterEqual(s[d], 0.0)
            self.assertLessEqual(s[d], 1.0)
        self.assertAlmostEqual(s["total"],
                               sum(s[d] for d in self_direct.DIMS) / len(self_direct.DIMS),
                               places=4)

    def test_threshold_and_stop_constants(self):
        self.assertGreaterEqual(self_direct.SATISFY_THRESHOLD, 0.9)
        self.assertGreaterEqual(self_direct.MAX_NO_GAIN, 1)


class TestGuidance(unittest.TestCase):
    def test_all_items_have_principle_operator_landed(self):
        for it in j("guidance.json")["items"]:
            self.assertTrue(it.get("principle"), it["id"])
            self.assertTrue(it.get("operator"), it["id"])
            self.assertTrue(it.get("landed"), it["id"])
            self.assertIn(it["operator"], j("guidance.json")["operators"])

    def test_landed_assets_exist(self):
        """landed 必须指向真实文件（允许 #锚点 后缀），否则不算沉淀。"""
        for it in j("guidance.json")["items"]:
            if it["status"] != "landed":
                continue
            for a in it["landed"]:
                path = a.split("#")[0].split(":")[0]   # 支持 文件:符号 与 #锚点
                self.assertTrue(os.path.exists(os.path.join(ROOT, path)),
                                "%s -> %s" % (it["id"], path))


class TestSkillRegistry(unittest.TestCase):
    def test_contract_fields(self):
        need = j("skills.json")["contract"]["required_fields"]
        for s in j("skills.json")["skills"]:
            for k in need:
                self.assertIn(k, s, s["id"])
            self.assertIn(s["kind"], j("skills.json")["contract"]["kinds"])
            self.assertTrue(s["tools"], s["id"])
            self.assertTrue(s["verification"], s["id"])

    def test_has_cognitive_and_meta_skills(self):
        kinds = {s["kind"] for s in j("skills.json")["skills"]}
        self.assertEqual(kinds, {"engineering", "cognitive", "meta"})


class TestPluginContract(unittest.TestCase):
    def test_validate_ok_and_bad(self):
        good = plugin_kit.new_spec(id="x", name="x", version="1", trigger="t",
                                   entry="plugins/x.py", provides=["a"],
                                   health_check="hc")
        self.assertTrue(plugin_kit.validate(good)[0])
        bad = dict(good); bad.pop("provides")
        self.assertFalse(plugin_kit.validate(bad)[0])

    def test_registry_specs_valid(self):
        for p in plugin_kit.load_registry(ROOT)["plugins"]:
            self.assertTrue(plugin_kit.validate(p)[0], p["id"])

    def test_auto_router_if_landed(self):
        reg = plugin_kit.load_registry(ROOT)
        if not any(p["id"] == "auto-router" for p in reg["plugins"]):
            self.skipTest("auto-router 尚未由突破模式生成")
        pr = plugin_kit.probe(ROOT, "auto-router")
        self.assertTrue(pr["ok"], pr["reason"])
        self.assertTrue(pr["cases"])


class TestBreakthroughAssets(unittest.TestCase):
    def test_proposals_if_present(self):
        p = os.path.join(ROOT, "plugins/proposals.json")
        if not os.path.exists(p):
            self.skipTest("尚未进入突破模式")
        d = j("plugins/proposals.json")
        self.assertTrue(d.get("skill_proposals"))
        self.assertTrue(d.get("plugin_proposals"))
        for x in d["skill_proposals"] + d["plugin_proposals"]:
            self.assertTrue(x.get("acceptance"), x["id"])
            # v2.2：用户选 A 后提案应已落地；proposed 只允许作为尚未裁决的状态
            self.assertIn(x["status"], ("proposed", "landed"))
            if x["status"] == "landed":
                self.assertTrue(x["verification"]["ok"], x["id"])


class TestNoSelfProof(unittest.TestCase):
    def test_report_separates_self_eval_and_external(self):
        rp = os.path.join(ROOT, "docs/SELF_DIRECT_REPORT.md")
        if os.path.exists(rp):
            with open(rp, encoding="utf-8") as f:
                txt = f.read()
        else:
            txt = ""
        if not txt:
            self.skipTest("报告尚未生成")
        self.assertIn("内部自评", txt)
        self.assertIn("外部锚", txt)

    def test_log_if_present(self):
        p = os.path.join(ROOT, "self_direct_log.json")
        if not os.path.exists(p):
            self.skipTest("引擎尚未运行")
        d = j("self_direct_log.json")
        self.assertIn("external_check", d)
        self.assertGreaterEqual(d["final_satisfaction"]["total"],
                                d["baseline"]["total"] - 1e-6)


if __name__ == "__main__":
    unittest.main(verbosity=2)


class TestDecisionGate(unittest.TestCase):
    """v2.1 阶段 16：决策前置汇报的硬门槛。"""
    def setUp(self):
        sys.path.insert(0, os.path.join(ROOT, "src"))
        import decision_html
        self.dh = decision_html
        with open(os.path.join(ROOT, "docs/decision_report.html"), encoding="utf-8") as f:
            self.html = f.read()

    def test_self_contained(self):
        self.assertIn("<html", self.html)
        self.assertIn("<script>", self.html)
        self.assertNotIn("http://", self.html)
        self.assertNotIn("https://", self.html)

    def test_options_with_results_and_risks(self):
        self.assertEqual(self.html.count('class="card"'), 3)
        self.assertIn("已作出的成果", self.html)
        self.assertIn("代价", self.html)
        self.assertIn('id="receipt"', self.html)

    def test_pending_state(self):
        p = os.path.join(ROOT, "pending_decision.json")
        self.assertTrue(os.path.exists(p))
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        # 状态合法迁移：待裁决 → 已裁决 → 新一轮待裁决
        self.assertIn(d["status"], ("awaiting_user_choice", "decided"))
        self.assertEqual(len(d["options"]), 3)
        if d["status"] == "decided":
            self.assertEqual(d["chosen"], "A 落地提案（推荐）")

    def test_soul_contains_clause_7_and_MD_ME(self):
        with open(os.path.join(ROOT, "docs/PHILOSOPHY.md"), encoding="utf-8") as f:
            soul = f.read()
        self.assertIn("## 7. 不达目的不罢休", soul)
        self.assertIn("M-D 决策前置", soul)
        self.assertIn("M-E HTML 为裁决载体", soul)
        self.assertIn("1 > 2 > 3 > 4 > 5 > 6 > 7", soul)

    def test_guidance_has_new_items(self):
        ids = {x["id"] for x in j("guidance.json")["items"]}
        for k in ("G21", "G22", "G23", "G24"):
            self.assertIn(k, ids)


class TestOperatorAndBlindSpots(unittest.TestCase):
    def test_meta_doc_has_O15_and_B12(self):
        with open(os.path.join(ROOT, "docs/METACOGNITION.md"), encoding="utf-8") as f:
            t = f.read()
        self.assertIn("O15", t)
        self.assertIn("B12", t)

    def test_workflow_has_stage16(self):
        with open(os.path.join(ROOT, "docs/WORKFLOW.md"), encoding="utf-8") as f:
            t = f.read()
        self.assertIn("16 决策前置汇报", t)
