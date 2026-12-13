#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.8「继续」：附加构件实体化二期 / 五期闸门 / caveat 只消构件类。"""
import json
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import v38                         # noqa: E402
import build_3d_page_v38           # noqa: E402
import build_3d_page_ab as ab      # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestParts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ps = v38.build_parts()
        cls.sv = v38.single_variable_check()
        cls.cav = v38.caveat_audit()
        cls.g = v38.gate(cls.ps, cls.sv, cls.cav)

    def test_11_keys_27_parts_948_edges(self):
        self.assertEqual(len(self.ps), 11)
        self.assertEqual(sum(p["part_count"] for p in self.ps), 27)
        self.assertEqual(sum(p["edge_segments"] for p in self.ps), 948)
        self.assertEqual(sum(p["path_points"] for p in self.ps), 106)
        self.assertEqual(len({p["key"] for p in self.ps}), 11)

    def test_shared_tube_params_and_distinct_sha(self):
        self.assertTrue(all(p["tube_radius"] == 11.0 and
                            p["tube_ring"] == 6 for p in self.ps))
        self.assertEqual(len({p["parts_sha256"] for p in self.ps}), 11)
        self.assertTrue(all(len(p["parts_sha256"]) == 64 for p in self.ps))
        self.assertTrue(all(p["flat_len"] == p["edge_segments"] * 6
                            for p in self.ps))

    def test_flat_pairs_finite_and_dim3(self):
        for p in self.ps:
            self.assertEqual(len(p["tube_edges"]) % 6, 0)
            self.assertTrue(all(isinstance(x, (int, float))
                                for x in p["tube_edges"]))

    def test_five_phase_gate(self):
        self.assertEqual(self.g["checks_n"], 12)
        self.assertTrue(self.g["passed"])
        self.assertEqual(self.g["phase"], 5)
        self.assertTrue(all(self.g["checks"].values()))

    def test_single_variable_77(self):
        self.assertTrue(self.sv["all_verts_preserved"])
        self.assertTrue(self.sv["sha256_equivalent"])
        self.assertEqual(self.sv["base_models"], 77)
        self.assertEqual(self.sv["now_models"], 77)
        self.assertEqual(self.sv["common"], 77)


class TestCaveatAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = v38.caveat_audit()

    def test_only_8_component_class_cleared(self):
        self.assertEqual(self.c["counts"]["cleared"], 8)
        self.assertEqual(self.c["counts"]["kept"], 14)
        for x in self.c["cleared"]:
            self.assertNotIn(v38.CAVEAT_OLD, x["after"])
            self.assertNotIn(v38.CAVEAT_OLD_ALT, x["after"])
            self.assertIn("推断结构", x["after"])

    def test_zhutai_is_upgrade_from_no_mesh(self):
        u = [x for x in self.c["cleared"]
             if x["kind"] == "upgrade_from_no_mesh"]
        self.assertEqual([x["key"] for x in u], ["zhutai"])
        self.assertIn("不另立构件网格", u[0]["before"])

    def test_non_component_caveats_kept(self):
        txt = " ".join(x["caveat"] for x in self.c["kept"])
        for s in ("弧长参数化", "cos(π/12)", "折沿", "连座",
                  "中心承圈", "盘口", "矮器"):
            self.assertIn(s, txt)

    def test_zhihu_not_recounted(self):
        self.assertNotIn("zhihu", self.c["clearable"])
        self.assertIn("执壶流柄", self.c["declaration"])


class TestPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = j("out/v38/v38.manifest.json")

    def test_strong_derivation(self):
        t = build_3d_page_v38.derive_v38_template(ab.TPL)
        for s in ('data-mode="parts"', "drawParts", 'k==="z"',
                  "v3.8 继续", "⑰ 构件实体化", "⑰ 构件档",
                  "11 件 / 27 构件 / 948 边", "caveat 只消 8 件"):
            self.assertIn(s, t, s)
        with self.assertRaises(ValueError):
            build_3d_page_v38.derive_v38_template("<html>无片段</html>")

    def test_offline_and_13_tube_keys(self):
        p = self.m["page"]
        self.assertTrue(p["offline"]["ok"])
        self.assertEqual(p["models"], 77)
        self.assertEqual(len(p["injected"]), 11)
        self.assertEqual(p["with_tube_edges"], 13)
        with open(os.path.join(ROOT, p["path"]), encoding="utf-8") as f:
            t = f.read()
        self.assertNotIn("<script src=", t)
        self.assertNotIn("http://yb.woa.com", t)
        self.assertIn("data:image/jpeg;base64,", t)

    def test_manifest_numbers(self):
        self.assertEqual(self.m["version"], "3.8")
        self.assertEqual(self.m["parts"]["count"], 11)
        self.assertEqual(self.m["parts"]["total_parts"], 27)
        self.assertEqual(self.m["parts"]["total_edges"], 948)
        self.assertTrue(self.m["gate"]["passed"])
        self.assertIn("不宣称审美提升", self.m["declaration"])

    def test_browser_report(self):
        r = j("examples/v38/v38_browser_report.json")
        self.assertTrue(r["ok"])
        s = r["runtime"]
        self.assertEqual(s["caseN"], 77)
        self.assertEqual(s["partsN"], 11)
        self.assertEqual(s["partsEdges"], 948)
        self.assertEqual(s["partsGate"]["checks_n"], 12)
        self.assertEqual(s["caveat"]["cleared"], 8)
        self.assertEqual(s["caveat"]["kept"], 14)
        self.assertIn("zhutai", s["caveat"]["upgrade_from_no_mesh"])
        self.assertEqual(len(s["withTube"]), 13)
        self.assertTrue(r["verts_preserved_vs_v37"])
        self.assertEqual(r["parts_view"]["mode"], "parts")
        self.assertEqual([x["key"] for x in r["g_toggles"]],
                         ["xigua", "sixi", "sengmao", "geshi",
                          "guaner", "chuji", "tiliang"])
        self.assertTrue(all(x["changed"] and x["tube_len"] > 0
                            for x in r["g_toggles"]))
        self.assertTrue(all(r["mode_regression"].values()))
        self.assertEqual(r["intake_still_clickable"],
                         {"key": "ai_guided_v3", "group": "intake"})
        self.assertTrue(r["drag_changed"])
        self.assertEqual(r["console_page_errors"], [])
        self.assertTrue(r["offline"]["ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
