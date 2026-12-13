#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.4 竖版三视图案例：regions 通用化、分区评分、插件 gates、三版真实指标。"""
import json
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import trace_lines      # noqa: E402
import workflow_plugins # noqa: E402
import numpy as np      # noqa: E402
from compare import chamfer, extract_wire  # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestRegionsGeneralization(unittest.TestCase):
    def test_config_has_regions_and_subbands(self):
        c = j("examples/teapot_portrait/trace_config.json")
        self.assertEqual(len(c["regions"]), 3)
        self.assertEqual(c["layer_mode"], "region")
        self.assertEqual(len(c["region_subbands"]), 3)
        # 竖版：俯视区域在下方，与横版 x 分带不同
        self.assertGreater(c["regions"][2][1], c["regions"][0][3])

    def test_old_bands_default_unchanged(self):
        """未配置 regions 时仍走按 x 分带，旧案例不被破坏。"""
        self.assertEqual(trace_lines.BANDS, [(40, 700), (700, 1360), (1360, 2000)])

    def test_region_chamfer_scaled_preview_bug(self):
        """分区评分若用未缩放的 2048 宽 preview 会假性爆表；修复后应 ≤1.0。"""
        m = j("out/teapot_portrait/复刻版.manifest.json")
        self.assertIn("regions", m["fidelity"])
        self.assertLessEqual(max(m["fidelity"]["regions"].values()), 1.0)


class TestPluginGates(unittest.TestCase):
    def test_judge_gates_and_three_variants_pass(self):
        cr = j("examples/teapot_portrait/case_report.json")
        self.assertEqual(cr["material_type"], "line_wire")
        self.assertEqual(cr["router_source"], "plugin")
        self.assertEqual(cr["judge_source"], "plugin")
        self.assertTrue(cr["gate_reasons"])
        self.assertEqual(len(cr["variants"]), 3)
        for name, v in cr["variants"].items():
            self.assertTrue(v["gate_ok"], name)
            self.assertLessEqual(v["chamfer"], cr["gates"]["chamfer_max"], name)
            self.assertGreaterEqual(v["coverage"], cr["gates"]["coverage_min"], name)

    def test_curve_variant_best_and_has_bezier(self):
        cr = j("examples/teapot_portrait/case_report.json")
        c = cr["variants"]["曲线化版"]
        self.assertGreater(c["bezier"], 0)
        self.assertLessEqual(c["chamfer"], min(
            cr["variants"][k]["chamfer"] for k in ("描摹版", "红线版")))

    def test_bridge_still_alive(self):
        self.assertTrue(workflow_plugins.health_check(ROOT)["ok"])


class TestDeliverables(unittest.TestCase):
    def test_three_pdfs_exist(self):
        for p in ("out/teapot_portrait/复刻版.pdf",
                  "out/teapot_portrait/红线版.pdf",
                  "out/teapot_portrait/redraw/redrawn.pdf"):
            self.assertTrue(os.path.exists(os.path.join(ROOT, p)), p)
            self.assertGreater(os.path.getsize(os.path.join(ROOT, p)), 1000)

    def test_decision_report_reflects_case(self):
        with open(os.path.join(ROOT, "docs/decision_report.html"), encoding="utf-8") as f:
            t = f.read()
        self.assertIn("般若自在烧壶", t)
        # 汇报会随轮次升级：只校验「三方案 + 当前升维段」的结构，不写死历史方案名
        self.assertIn("单源 3D 模型驱动", t)
        self.assertEqual(t.count('class="card"'), 3)
        self.assertNotIn("https://", t)


if __name__ == "__main__":
    unittest.main(verbosity=2)
