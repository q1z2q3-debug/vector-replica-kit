#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.3 插件接入真实工作流的调用级回归：真调用、可降级、产物不变形。"""
import json
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import plugin_kit        # noqa: E402
import workflow_plugins  # noqa: E402
from structure import build as structure_build  # noqa: E402
from fourier import build as fourier_build      # noqa: E402

HEX = "/data/inputs/CMP_20261212022356497_fb9a9354.png"


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestBridge(unittest.TestCase):
    def test_three_entrypoints_go_through_plugin(self):
        r = workflow_plugins.health_check(ROOT)
        self.assertTrue(r["ok"])
        for c in r["cases"]:
            self.assertEqual(c["source"], "plugin", c["case"])

    def test_fallback_when_registry_missing(self):
        """无注册表的 root → 三接入点均降级且不抛异常。"""
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            r1 = workflow_plugins.route_reference(HEX, d)
            r2 = workflow_plugins.judge_for(HEX, d)
            r3 = workflow_plugins.spectrum_plan(
                os.path.join(ROOT, "out/hex_结构版.svg"), d)
            for r in (r1, r2, r3):
                self.assertEqual(r["source"], "fallback")
                self.assertEqual(r["status"], "ok")
            self.assertEqual(r1["type"], "material_render")
            self.assertEqual(len(r3["per_path"]), 34)


class TestStructureBuildIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.path.exists(HEX):
            raise unittest.SkipTest("参考图不可用")
        cfg = j("examples/hexvessel/structure_config.json")
        r = structure_build(cfg, HEX, os.path.join(ROOT, "out/wf_test_structure"))
        cls.m = r["manifest"]

    def test_plugins_recorded(self):
        p = self.m["plugins"]
        self.assertEqual(p["entry_route"]["source"], "plugin")
        self.assertEqual(p["judge"]["source"], "plugin")
        self.assertEqual(len(p["per_region_judge"]), 3)

    def test_plugin_gate_participates(self):
        g = self.m["plugin_gate_check"]
        self.assertEqual(g["source"], "plugin")
        self.assertTrue(g["ok"])
        self.assertLessEqual(g["observed_px"], g["limit_px"])

    def test_output_unchanged(self):
        self.assertEqual(self.m["path_count"], 34)
        self.assertEqual(len(self.m["layers"]), 11)


class TestFourierBuildIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cfg = j("examples/hexvessel/fourier_config.json")
        r = fourier_build(cfg, HEX, os.path.join(ROOT, "out/wf_test_fourier/f"))
        cls.m = r["manifest"]

    def test_plugin_drives_routing(self):
        p = self.m["plugin_routing"]
        self.assertEqual(p["source"], "plugin")
        self.assertEqual(p["plugin"], "spectrum-router")
        self.assertEqual(p["passthrough"], 34)
        self.assertEqual(p["veto"], 0)

    def test_output_unchanged(self):
        self.assertEqual(self.m["path_count"], 34)


class TestBuildSurvivesPluginFailure(unittest.TestCase):
    """插件整体失效时，build 必须降级完成，不拖垮主链路。"""
    def test_structure_and_fourier_degrade(self):
        orig = plugin_kit.call
        plugin_kit.call = lambda *a, **k: {"status": "error", "reason": "simulated"}
        try:
            cfg = j("examples/hexvessel/structure_config.json")
            r = structure_build(cfg, HEX,
                                os.path.join(ROOT, "out/wf_test_deg/s"))
            self.assertEqual(r["manifest"]["plugins"]["entry_route"]["source"],
                             "fallback")
            self.assertEqual(r["manifest"]["path_count"], 34)
            fc = j("examples/hexvessel/fourier_config.json")
            r2 = fourier_build(fc, HEX,
                               os.path.join(ROOT, "out/wf_test_deg/f"))
            self.assertEqual(r2["manifest"]["plugin_routing"]["source"],
                             "fallback")
            self.assertEqual(r2["manifest"]["path_count"], 34)
        finally:
            plugin_kit.call = orig


if __name__ == "__main__":
    unittest.main(verbosity=2)
