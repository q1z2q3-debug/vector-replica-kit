#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.8：设计基因可量化、AI 意见确实回写、逐代判据不漂移、诚实边界在位。"""
import json
import os
import sys
import unittest

import numpy as np
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import design_genome as dg        # noqa: E402
import wire3d_ab                  # noqa: E402
import build_creative_page as bcp  # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestGenomeExtraction(unittest.TestCase):
    def test_baseline_matches_v26_hardcoded_bands(self):
        g = dg.baseline_genome()
        self.assertEqual(g["band_edges"],
                         [0.0, 0.075, 0.20, 0.32, 0.74, 0.87, 1.0])
        self.assertEqual(dg.BAND_NAMES, [n for _, _, n, _ in
                                         wire3d_ab.SIX_BANDS])

    def test_extract_from_ai_scroll(self):
        p = os.path.join(ROOT, "examples/ai_art/assets/青花六层长卷.png")
        with Image.open(p) as im:
            g = dg.extract_genome(im, "AI 青花")
        for k in ("band_edges", "band_ink", "period_px", "blue_mean",
                  "blue_spread", "edge_density", "negative_ratio"):
            self.assertIn(k, g)
        self.assertEqual(len(g["band_edges"]), 7)
        self.assertEqual(len(g["band_ink"]), 6)
        self.assertEqual(g["band_edges"][0], 0.0)
        self.assertEqual(g["band_edges"][-1], 1.0)
        self.assertTrue(all(g["band_edges"][i] < g["band_edges"][i + 1]
                            for i in range(6)))
        self.assertIn("不是实测", g["judge"])

    def test_ai_edges_differ_from_human_baseline(self):
        """核心：AI 的层节奏意见 ≠ 我原先的硬编码，否则「指导」是假的。"""
        g0 = dg.baseline_genome()
        with Image.open(os.path.join(ROOT,
                        "examples/ai_art/assets/青花六层长卷.png")) as im:
            ga = dg.extract_genome(im, "AI")
        self.assertGreater(dg.genome_delta(g0, ga), 0.5)
        self.assertNotEqual(g0["band_edges"][1], ga["band_edges"][1])


class TestWriteback(unittest.TestCase):
    def test_blend_changes_rules_and_keeps_edges_monotonic(self):
        g0 = dg.baseline_genome()
        with Image.open(os.path.join(ROOT,
                        "examples/ai_art/assets/青花六层长卷.png")) as im:
            ga = dg.extract_genome(im, "AI")
        g1 = dg.blend(g0, ga, .6, "gen1")
        self.assertGreater(dg.genome_delta(g0, g1), 0.5)
        self.assertTrue(all(g1["band_edges"][i] < g1["band_edges"][i + 1]
                            for i in range(6)))
        self.assertEqual(g1["absorbed_from"], "AI")
        self.assertEqual(g1["parent"], g0["name"])

    def test_render_actually_changes_pixels(self):
        g0 = dg.baseline_genome()
        with Image.open(os.path.join(ROOT,
                        "examples/ai_art/assets/青花六层长卷.png")) as im:
            ga = dg.extract_genome(im, "AI")
        r0 = dg.render_from_genome(g0)
        r1 = dg.render_from_genome(dg.blend(g0, ga, .6, "gen1"))
        a = np.asarray(r0["image"].convert("L"), dtype=float)
        b = np.asarray(r1["image"].convert("L"), dtype=float)
        self.assertGreater(float(np.abs(a - b).mean()), 5.0)
        self.assertTrue(dg.offline_safe(r1["data_uri"]) if
                        hasattr(dg, "offline_safe") else
                        r1["data_uri"].startswith("data:image/jpeg;base64,"))

    def test_v26_module_constants_unchanged(self):
        """临时改色后必须恢复，不能污染 v2.6 单变量基线。"""
        r = dg.render_from_genome(dg.baseline_genome())
        self.assertIsNotNone(r)
        self.assertEqual(wire3d_ab.BLUE, (38, 74, 126))
        self.assertEqual(wire3d_ab.BLUE_L, (108, 146, 190))


class TestEvolutionManifest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = j("examples/creative_loop/creative.manifest.json")

    def test_five_generations_with_guidance_provenance(self):
        self.assertEqual(len(self.m["generations"]), 5)
        self.assertEqual(self.m["ai_guidance_events"], 5)
        for t in self.m["generations"]:
            self.assertIn("genome", t)
            self.assertIn("sha256", t)
            self.assertIn("seam", t)
            self.assertIn("calibration", t)

    def test_judge_interval_never_widened(self):
        """B16：逐代判据区间必须都是 0.68–1.21，一个数没动。"""
        for t in self.m["generations"]:
            self.assertEqual(t["calibration"]["judge_interval"],
                             [0.68, 1.21])
            self.assertGreaterEqual(t["seam"]["seam_ratio"], 0.68)
            self.assertLessEqual(t["seam"]["seam_ratio"], 1.21)
            self.assertTrue(t["seam"]["closed"])
        self.assertTrue(self.m["all_generations_in_judge_interval"])
        # 与 v2.6 程序母本同一判据
        ab = j("out/wire3d_ab/ab.manifest.json")
        self.assertTrue(ab["pattern"]["seam"]["closed"])

    def test_absorption_is_measurable_not_slogan(self):
        a = self.m["absorption_proof"]
        self.assertGreater(a["gen0_to_gen4_delta"], 1.0)
        self.assertNotEqual(a["band_edges_gen0"], a["band_edges_gen4"])
        self.assertNotEqual(a["blue_gen0"], a["blue_gen4"])
        pix = [x for x in a["pixel_diffs"] if x is not None]
        self.assertEqual(len(pix), 4)
        self.assertTrue(all(x > 5 for x in pix))

    def test_trajectory_diverges_then_converges(self):
        d = [t["delta_from_gen0"] for t in self.m["generations"]]
        self.assertLess(d[0], d[1])
        self.assertLess(d[1], d[2])
        self.assertGreater(d[2], d[4])     # 终评收敛把过激变化拉回
        self.assertIn("收敛", self.m["stop_reason"])

    def test_three_ai_critics_frozen_with_prompt(self):
        c = self.m["ai_critics"]
        self.assertEqual(len(c), 3)
        for n, v in c.items():
            self.assertIn("prompt", v)
            self.assertEqual(len(v["sha256"]), 64, n)
            self.assertIn("批评", v["declaration"])
            self.assertTrue(os.path.exists(os.path.join(ROOT, v["output"])), n)

    def test_honest_boundary_no_aesthetic_claim(self):
        self.assertIn("不在机器判据内", self.m["declaration"])
        self.assertIn("生成推断", self.m["declaration"])
        self.assertIn("不等于审美提升", self.m["absorption_proof"]["note"])

    def test_stop_rule_has_authority(self):
        self.assertEqual(self.m["stop_rule"]["max_generations"], 4)
        self.assertEqual(len(self.m["generations"]), 5)  # gen0..gen4

    def test_five_gen_pngs_frozen(self):
        for i in range(5):
            p = os.path.join(ROOT, "examples/creative_loop/gens",
                             "gen%d.png" % i)
            self.assertTrue(os.path.exists(p))
            with Image.open(p) as im:
                self.assertEqual(im.size, (2024, 1244))


class TestPageAndBrowser(unittest.TestCase):
    def test_creative_page_offline(self):
        p = os.path.join(ROOT, "out/creative/AI设计闭环_五代进化谱系.html")
        with open(p, encoding="utf-8") as f:
            t = f.read()
        for s in ('id="gens"', 'id="critics"', "D.gens", "data:image/jpeg;base64,",
                  "不宣称审美变得更精进", "回写我的程序化生成器"):
            self.assertIn(s, t, s)
        self.assertNotIn("<script src=", t)
        self.assertNotIn("http://", t.replace("http://www.w3.org", ""))

    def test_overview_png_exists(self):
        p = os.path.join(ROOT, "out/creative/进化谱系总览.png")
        self.assertTrue(os.path.exists(p))
        with Image.open(p) as im:
            self.assertGreater(im.width, 1800)

    def test_browser_report(self):
        r = j("examples/creative_loop/creative_browser_report.json")
        self.assertTrue(r["ok"])
        self.assertEqual(r["runtime"]["gens"], 5)
        self.assertEqual(r["runtime"]["criticLoaded"], 3)
        self.assertEqual(r["generation_switch"]["distinct_src"], 5)
        self.assertTrue(r["runtime"]["intro"])
        self.assertTrue(r["runtime"]["boundary"])
        self.assertEqual(r["console_page_errors"], [])
        self.assertTrue(r["offline"]["ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
