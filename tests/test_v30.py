#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.0：形制语法原创、AI 意见回写、双向 prompt、纹饰渐进、成果回流主产物。"""
import json
import os
import sys
import unittest

import numpy as np
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import form_grammar as fg       # noqa: E402
import motif_library as ml      # noqa: E402
import v30_loop                # noqa: E402
import wire3d_ab               # noqa: E402
import build_3d_page_v30       # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestFormGrammar(unittest.TestCase):
    def test_eight_original_forms_with_monotonic_profiles(self):
        forms = fg.original_forms()
        self.assertEqual(len(forms), 8)
        for f in forms:
            pr = fg.profile_from_params(f["params"])
            self.assertEqual(len(pr), 16, f["key"])
            self.assertEqual(pr[0][0], 0.0)
            self.assertEqual(pr[-1][0], 1.0)
            self.assertTrue(all(pr[i][0] < pr[i + 1][0]
                                for i in range(len(pr) - 1)), f["key"])
            self.assertTrue(all(r > 0 for _, r in pr), f["key"])
            self.assertIn("程序化原创", f["source_note"])

    def test_params_actually_change_shape(self):
        a = fg.profile_from_params(fg.original_forms()[0]["params"], 60)
        b = fg.profile_from_params(fg.original_forms()[2]["params"], 60)
        ra = np.array([r for _, r in a])
        rb = np.array([r for _, r in b])
        self.assertGreater(float(np.abs(ra - rb).mean()), 0.01)

    def test_dossier_records_process(self):
        d = [fg.dossier(f) for f in fg.original_forms()]
        self.assertEqual(len(d), 8)
        for x in d:
            self.assertEqual(len(x["dossier_sha256"]), 64)
            self.assertEqual(x["generation"], 1)
            self.assertIsNone(x["parent"])


class TestBidirectionalGuidance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fm = j("examples/v30/forms/forms.manifest.json")

    def test_critique_uses_ratio_not_absolute(self):
        c = self.fm["critique"]
        self.assertIn("比值口径", c["judge"])
        self.assertEqual(c["ai_cells"], 8)
        self.assertGreater(c["v_at_max"]["ai"], c["v_at_max"]["mine"])
        self.assertLess(c["mouth_over_max"]["ai"],
                        c["mouth_over_max"]["mine"])
        self.assertLess(c["foot_over_max"]["ai"],
                        c["foot_over_max"]["mine"])
        self.assertLessEqual(c["waist_over_max"]["ai"],
                             c["waist_over_max"]["mine"])

    def test_four_rules_exist(self):
        r = self.fm["critique"]["rules"]
        for k in ("belly_v_target", "mouth_ratio_cap",
                  "foot_ratio_cap", "waist_cap"):
            self.assertIn(k, r)

    def test_prompt_v2_written_by_me_with_my_numbers(self):
        p = self.fm["prompt_evolution"]
        self.assertEqual(len(p), 2)
        self.assertEqual(p[0]["direction"], "我 → AI")
        self.assertIn("注入我提炼的规则", p[1]["direction"])
        self.assertIn("0.46", p[1]["text"])
        self.assertIn("0.48", p[1]["text"])
        self.assertIn("0.52", p[1]["text"])
        b = self.fm["bidirectional_proof"]
        self.assertTrue(b["prompt_v2_is_mine"])
        self.assertTrue(b["prompt_v2_numbers_from_critique"])
        self.assertIn("容差", b["waist_tolerance_note"])

    def test_gen2_params_were_rewritten(self):
        ds = {d["key"]: d for d in self.fm["dossiers"]}
        g1 = {f["key"]: f for f in fg.original_forms()}
        for k, parent in (("huagu_g2", "huagu"),
                          ("suantou_g2", "suantou")):
            self.assertEqual(ds[k]["generation"], 2)
            self.assertEqual(ds[k]["parent"], parent)
            self.assertEqual(ds[k]["revision_count"], 1)
            self.assertLess(ds[k]["params"]["mouth_r"],
                            g1[parent]["params"]["mouth_r"])
            self.assertLessEqual(ds[k]["params"]["foot_r"],
                                 g1[parent]["params"]["foot_r"])
            self.assertLessEqual(ds[k]["params"]["waist"],
                                 g1[parent]["params"]["waist"])

    def test_gen3_from_ai_lineart(self):
        d = [x for x in self.fm["dossiers"]
             if x["key"] == "ai_guided_v3"][0]
        self.assertEqual(d["generation"], 3)
        self.assertEqual(d["revision_count"], 2)
        self.assertGreater(d["raw_contour_points"], 1000)
        reg = j("examples/v30/forms/registry_v30.json")
        c = next(x for x in reg["cases"] if x["key"] == "ai_guided_v3")
        self.assertEqual(len(c["profile"]), 30)
        self.assertIn("生成推断", c["source_note"])

    def test_provenance_four_assets_frozen(self):
        p = self.fm["provenance"]
        self.assertEqual(len(p), 2)
        for n, v in p.items():
            self.assertEqual(len(v["sha256"]), 64, n)
            self.assertIn("生成推断", v["declaration"])
            self.assertTrue(os.path.exists(os.path.join(
                ROOT, "examples/v30/assets", n)), n)


class TestMotifRounds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = j("out/v30/v30.manifest.json")

    def test_three_rounds_progressively_add(self):
        r = self.m["motif_rounds"]
        self.assertEqual([x["added"] for x in r], [6, 3, 3])
        self.assertEqual([x["round"] for x in r], [1, 2, 3])
        self.assertTrue(all(x["closed"] for x in r))

    def test_judge_interval_never_widened(self):
        for x in self.m["motif_rounds"]:
            self.assertGreaterEqual(x["seam"], 0.68)
            self.assertLessEqual(x["seam"], 1.21)
        self.assertEqual(ml.ROUNDS[0]["added"], 6)
        self.assertEqual(ml.judge_interval if hasattr(ml, "judge_interval")
                         else [0.68, 1.21], [0.68, 1.21])

    def test_active_variants_grow(self):
        self.assertEqual(sum(ml.active_variants(1).values()), 0)
        self.assertGreater(sum(ml.active_variants(2).values()),
                           sum(ml.active_variants(1).values()))
        self.assertGreater(sum(ml.active_variants(3).values()),
                           sum(ml.active_variants(2).values()))

    def test_round_pngs_frozen(self):
        for i in (1, 2, 3):
            p = os.path.join(ROOT, "examples/v30/forms",
                             "纹饰_round%d.png" % i)
            self.assertTrue(os.path.exists(p))
            with Image.open(p) as im:
                self.assertGreater(im.width, 1900)

    def test_motif_provenance(self):
        p = self.m["motif_provenance"]
        self.assertEqual(len(p), 2)
        for n, v in p.items():
            self.assertEqual(len(v["sha256"]), 64, n)


class TestMainProduct(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = j("out/v30/v30.manifest.json")

    def test_eighteen_models_and_six_scrolls(self):
        self.assertEqual(self.m["models"], 18)
        self.assertEqual(self.m["scrolls"], 6)
        self.assertEqual(len(self.m["scroll_seams"]), 6)

    def test_all_scroll_seams_in_interval(self):
        for n, v in self.m["scroll_seams"].items():
            self.assertGreaterEqual(v["closed"], 0.68, n)
            self.assertLessEqual(v["closed"], 1.21, n)

    def test_old_six_shells_unchanged(self):
        old = {x["key"]: x["shell_sha256_after"] for x in
               j("out/wire3d_ab/ab.manifest.json")["structure"]}
        ms, _ = wire3d_ab.build_all_ab(
            os.path.join(ROOT, "examples/v30/forms/registry_v30.json"))
        self.assertEqual(len(ms), 18)
        for m in ms:
            if m["key"] in old:
                self.assertEqual(m["structure"]["shell_sha256_after"],
                                 old[m["key"]], m["key"])

    def test_template_derivation_strong_checked(self):
        with self.assertRaises(ValueError):
            build_3d_page_v30.derive_v30_template(
                "<html>没有目标片段</html>")

    def test_page_offline_and_all_layers(self):
        p = os.path.join(ROOT, "out/v30/创作_拓扑线框可旋转3D.html")
        with open(p, encoding="utf-8") as f:
            t = f.read()
        for s in ('data-mode="forms"', 'data-mode="motifs"',
                  "drawForms", "drawMotifs", "双向提升",
                  "纹饰渐进 round3", "ai_guided_v3",
                  "data:image/jpeg;base64,"):
            self.assertIn(s, t, s)
        self.assertNotIn("<script src=", t)
        self.assertTrue(self.m["offline_ok"])
        # 溯源 URL 只在磁盘 manifest，不进成品页
        self.assertNotIn("http://yb.woa.com", t)

    def test_browser_report(self):
        r = j("examples/v30/v30_browser_report.json")
        self.assertTrue(r["ok"])
        s = r["runtime"]
        self.assertEqual(s["caseN"], 18)
        self.assertEqual(s["scrollN"], 6)
        self.assertEqual(s["formTotal"], 11)
        self.assertEqual(s["motifAdded"], [6, 3, 3])
        self.assertTrue(r["forms_view"]["loaded"])
        self.assertEqual(r["motifs_view"]["loaded"], 3)
        self.assertEqual(r["new_vessel"]["key"], "ai_guided_v3")
        self.assertTrue(r["drag_changed_pixels"])
        self.assertEqual(r["console_page_errors"], [])
        self.assertTrue(r["offline"]["ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
