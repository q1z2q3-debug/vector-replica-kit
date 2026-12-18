#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 71 轮升级契约：三档按等比例剖面重算、双态单变量、旧页留档。"""
import hashlib
import json
import math
import os
import re
import sys
import unittest

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d  # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


def model_from_page(html):
    m = re.search(r"const M=(\{.*?\});\nconst S=", html, re.S)
    assert m, "页面内联模型缺失"
    return json.loads(m.group(1))


class TestFacetPitcherUpgrade(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.K = j("examples/v72/kernel.json")
        cls.C = j("examples/v72/case.json")
        cls.M = j("examples/v72/manifest.json")
        cls.B = j("examples/v72/browser_check.json")
        cls.V71 = j("examples/v71/kernel.json")
        cls.V70 = j("examples/v70/kernel.json")
        with open(os.path.join(ROOT, "docs/facet_pitcher.html"),
                  encoding="utf-8") as f:
            cls.H = f.read()
        cls.MODEL = model_from_page(cls.H)

    def test_page_verts_equal_v71_profile(self):
        """页面内联 verts 的新态 plain 必须与 v7.1 剖面逐点复算一致。"""
        mo, k = self.MODEL, self.K
        self.assertEqual(mo["rows"], 30)
        self.assertEqual(mo["seg"], 60)
        self.assertEqual(mo["facets"], 5)
        self.assertEqual(mo["profiles"], ["old", "new"])
        self.assertEqual(mo["modes"], ["plain", "spout", "full"])
        rows = [(float(v), float(r)) for v, r in k["rows"]]
        V = wire3d.revolve_vertices(rows, mo["seg"], facets=mo["facets"])
        got = np.array(mo["verts"]["new"]["plain"]).reshape(V.shape)
        self.assertTrue(np.allclose(V, got, atol=0.01),
                        "新态 plain 未按 v7.1 等比例剖面重算")

    def test_page_old_state_equal_v70_kernel(self):
        """旧估值态必须与留档的 v7.0 kernel 逐点一致（单变量对照有效）。"""
        mo = self.MODEL
        rows = [(float(v), float(r)) for v, r in self.V70["rows"]]
        V = wire3d.revolve_vertices(rows, mo["seg"], facets=mo["facets"])
        # v7.0 kernel 的 rows 是 4 位量化值；生成器按同样量化口径复算
        rq = [(round(float(v), 4), round(float(r), 4)) for v, r in rows]
        Vq = wire3d.revolve_vertices(rq, mo["seg"], facets=mo["facets"])
        got = np.array(mo["verts"]["old"]["plain"]).reshape(V.shape)
        self.assertTrue(np.allclose(Vq, got, atol=0.01))

    def test_two_states_single_variable(self):
        """两态×三档共用结构；流口/内壁派生规则完全一致。"""
        mo = self.MODEL
        shapes = set()
        for p in ("old", "new"):
            for mode in ("plain", "spout", "inner"):
                a = np.array(mo["verts"][p][mode])
                shapes.add(a.shape)
                self.assertEqual(a.size, 1800 * 3)
        self.assertEqual(len(shapes), 1)
        for p in ("old", "new"):
            pl = np.array(mo["verts"][p]["plain"])
            inn = np.array(mo["verts"][p]["inner"])
            sp = np.array(mo["verts"][p]["spout"])
            # 内壁层规则：inner = plain × 0.92
            self.assertTrue(np.allclose(inn, pl * 0.92, atol=0.02))
            # 流口扰动只落在口沿行（v < 0.24）
            d = np.abs(sp - pl).reshape(30, 60, 3)
            self.assertGreater(d[:8].max(), 0)
            self.assertEqual(d[8:].max(), 0.0)

    def test_shas_match_page_verts(self):
        """case 里的 6 组 sha256 必须与页面内联 verts 逐一对账。"""
        mo, sh = self.MODEL, self.C["verts_sha256"]
        for p in sh:
            for mode, h in sh[p].items():
                b = json.dumps(mo["verts"][p][mode]).encode()
                self.assertEqual(hashlib.sha256(b).hexdigest(), h)

    def test_criteria_not_relaxed(self):
        k, o = self.K, self.V70
        self.assertTrue(k["closure"]["closed"])
        self.assertGreaterEqual(k["closure"]["seam_ratio"], 0.68)
        self.assertLessEqual(k["closure"]["seam_ratio"], 1.21)
        self.assertAlmostEqual(k["unwrap_ratio"],
                               2 * math.pi * max(r for _, r in k["rows"]),
                               places=3)
        self.assertIn("不放宽", k["criteria"])
        self.assertTrue(self.C["criteria_not_relaxed"])
        # 旧 kernel 未被覆盖
        self.assertEqual(o["version"], "7.0")
        self.assertEqual(o["r0_over_H"], 0.235)

    def test_supersedes_and_archive(self):
        with open(os.path.join(ROOT, "docs/facet_pitcher_v70.html"),
                  encoding="utf-8") as f:
            old = f.read()
        self.assertNotIn("口径变更", old)
        self.assertIn("口径变更", self.H)
        self.assertIn("facet_pitcher_v70.html", self.H)
        u = self.C["upgrade"]
        for key in ("supersedes", "old_kernel", "old_generator",
                    "old_overlay"):
            self.assertTrue(os.path.isfile(os.path.join(ROOT, u[key])))
        self.assertEqual(self.M["upgrade"]["supersedes"],
                         "docs/facet_pitcher_v70.html")

    def test_equivalence_numbers_in_page(self):
        t = self.H
        for s in ("1.0912", "0.7891", "0.4818", "0.3802",
                  "H/口宽", "底/口", "0/1 双态", "q/w/e"):
            self.assertIn(s, t)
        self.assertEqual(self.K["version"], "7.1")
        self.assertAlmostEqual(self.K["r_top_over_H"],
                               self.V71["r_top_over_H"], places=4)
        self.assertAlmostEqual(self.K["r_bot_over_H"],
                               self.V71["r_bot_over_H"], places=4)

    def test_browser_check_upgrade_items(self):
        b = self.B
        self.assertTrue(b["passed"])
        c = b["checks"]
        self.assertTrue(c["supersedes_notice"])
        self.assertTrue(c["upgrade_numbers"])
        self.assertGreater(c["profile_switch_pixel_diff"], 0)
        self.assertGreater(c["profile_restore_pixel_diff"], 0)
        self.assertTrue(c["key_w_switches_mode"])
        self.assertTrue(c["key_0_switches_profile"])
        self.assertEqual(c["console_errors"], [])

    def test_no_new_geometry_assets(self):
        r = j("examples/v47/forms/registry_v47.json")
        self.assertEqual(len(r["cases"]), 130)
        self.assertTrue(self.C["registry_130_untouched"])
        self.assertTrue(self.C["no_new_vertices"])
        self.assertTrue(self.C["no_shared_edges"])
        self.assertIn("不跨件等比", self.M["declaration"])


if __name__ == "__main__":
    unittest.main()
