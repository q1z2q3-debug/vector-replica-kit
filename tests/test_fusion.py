#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.9：AI 成果回主产物、象层/线框同型、材质相不改顶点、判据不漂移。"""
import json
import os
import sys
import unittest

import numpy as np
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import fusion_3d             # noqa: E402
import build_3d_page_fusion  # noqa: E402
import wire3d_ab             # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestPack(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pack = fusion_3d.build_pack()
        cls.man = j("out/fusion/fusion.manifest.json")

    def test_four_scrolls_all_in_judge_interval(self):
        self.assertEqual(len(self.pack["scrolls"]), 4)
        for n, s in self.pack["scrolls"].items():
            self.assertTrue(s["seam"]["closed"], n)
            self.assertGreaterEqual(s["seam"]["seam_ratio"], 0.68, n)
            self.assertLessEqual(s["seam"]["seam_ratio"], 1.21, n)
        self.assertEqual(self.pack["judge_interval"], [0.68, 1.21])

    def test_gen4_scroll_traces_back_to_creative_manifest(self):
        g = self.pack["scrolls"]["gen4 · 设计基因终代"]
        cm = j("examples/creative_loop/creative.manifest.json")
        self.assertEqual(g["genome"]["name"],
                         cm["generations"][4]["genome"]["name"])
        self.assertIn("设计基因", g["declaration"])
        self.assertIn("无 AI 原卷", g["original_seam"]["label"])

    def test_gen4_band_edges_rewrite_baseline(self):
        b = self.pack["bands"]
        self.assertEqual(len(b["edges"]), 7)
        self.assertNotEqual(b["edges"], b["baseline_edges"])
        self.assertTrue(all(b["edges"][i] < b["edges"][i + 1]
                            for i in range(6)))
        self.assertGreater(b["delta"], 1.0)
        self.assertEqual(self.man["gene_bands"]["ring_count"], 5)

    def test_five_phases_are_visual_only(self):
        p = self.pack["phases"]
        self.assertEqual(len(p), 5)
        self.assertEqual(p[0]["name"], "素坯")
        self.assertEqual(p[0]["opacity"], 0.0)
        self.assertEqual(len(set(x["color"] for x in p)), 5)
        for x in p:
            self.assertIn("note", x)

    def test_two_image_layers_with_provenance(self):
        ims = self.pack["images"]
        self.assertEqual(len(ims), 2)
        for x in ims:
            self.assertTrue(x["data_uri"].startswith("data:image/jpeg;base64,"))
            self.assertIn("象层参照", x["name"])
            self.assertIn("不作几何依据", x["declaration"])
        prov = self.pack["provenance"]
        self.assertEqual(len(prov), 2)
        for n, v in prov.items():
            self.assertEqual(len(v["sha256"]), 64, n)
            self.assertIn("生成推断", v["declaration"])
            self.assertIn("遮罩", v["watermark"])
            self.assertTrue(os.path.exists(os.path.join(
                fusion_3d.ASSETS, n)), n)

    def test_watermark_masked_in_display_layer(self):
        p = os.path.join(fusion_3d.ASSETS, "成器象层_梅瓶_gen4.png")
        with Image.open(p) as im:
            a = np.asarray(im.convert("RGB"))
        h, w = a.shape[:2]
        import ai_art
        clean = ai_art.remove_watermark(a.copy())
        raw = a[int(h * .92):, int(w * .87):].astype(float)
        masked = clean[int(h * .92):, int(w * .87):].astype(float)
        # 遮罩取邻近背景均值填充：水印是浅灰字，均值未必升高，
        # 但文字带来的局部对比必须被抹平（std → 0）。
        self.assertGreater(float(raw.std()), 12.0)
        self.assertLess(float(masked.std()), 1.0)


class TestSingleVariable(unittest.TestCase):
    def test_all_seven_shells_unchanged_from_v26(self):
        """融合层只增层：旧 6 器型 verts 必须逐字节不变。"""
        old = {x["key"]: x["shell_sha256_after"] for x in
               j("out/wire3d_ab/ab.manifest.json")["structure"]}
        import ai_art
        ms, _ = wire3d_ab.build_all_ab(ai_art.build_all_ai()["registry"])
        self.assertEqual(len(ms), 7)
        for m in ms:
            if m["key"] in old:
                self.assertEqual(m["structure"]["shell_sha256_after"],
                                 old[m["key"]], m["key"])

    def test_manifest_declares_visual_only(self):
        m = j("out/fusion/fusion.manifest.json")
        self.assertTrue(m["single_variable_ok"])
        self.assertIn("不改任何顶点", m["declaration"])


class TestPage(unittest.TestCase):
    def test_template_derivation_strong_checked(self):
        with self.assertRaises(ValueError):
            build_3d_page_fusion.derive_fusion_template(
                "<html>没有目标片段</html>")

    def test_fusion_page_offline_and_controls(self):
        p = os.path.join(ROOT, "out/fusion/融合_拓扑线框可旋转3D.html")
        with open(p, encoding="utf-8") as f:
            t = f.read()
        for s in ('id="phase"', 'id="bands"', 'data-mode="image"',
                  "makeGlaze", "makeBandRings", "drawImageLayer",
                  "gen4 · 设计基因终代", "自动对齐器型",
                  "data:image/jpeg;base64,"):
            self.assertIn(s, t, s)
        self.assertNotIn("<script src=", t)
        self.assertNotIn("https://cdn", t)
        m = j("out/fusion/fusion.manifest.json")
        self.assertTrue(m["offline_all_ok"])
        for r in m["pages"]:
            self.assertEqual(r["offline"]["real_external"], 0)

    def test_overview_png(self):
        p = os.path.join(ROOT, "out/fusion/象层与线框_对照.png")
        self.assertTrue(os.path.exists(p))
        with Image.open(p) as im:
            self.assertEqual(im.size, (1080, 800))


class TestBrowser(unittest.TestCase):
    def test_report_all_gates(self):
        r = j("examples/fusion/fusion_browser_report.json")
        self.assertTrue(r["ok"])
        s = r["runtime"]
        self.assertEqual(len(s["scrollKeys"]), 4)
        self.assertEqual(s["phaseN"], 5)
        self.assertEqual(s["imageN"], 2)
        self.assertEqual(len(s["modelKeys"]), 7)
        self.assertEqual(s["bandVerts"], 5 * s["seg"] * 2)
        self.assertTrue(s["glaze"] and s["bandsObj"])
        self.assertTrue(s["singleVar"])
        self.assertEqual(len(set(x["name"] for x in r["scroll_cycle"])), 4)
        self.assertGreaterEqual(len(set(p["color"]
                                        for p in r["phase_cycle"])), 4)
        self.assertTrue(r["bands_toggle"]["on"]["present"])
        self.assertFalse(r["bands_toggle"]["off_present"])
        self.assertEqual(r["image_layer"]["alignedKey"], "meiping")
        self.assertEqual(r["image_layer"]["loaded"], 2)
        self.assertEqual(r["ai_vessel"]["key"], "ai_nebula_vase")
        self.assertTrue(r["drag_changed_pixels"])
        self.assertEqual(r["console_page_errors"], [])
        self.assertTrue(r["offline"]["ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
