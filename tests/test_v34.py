#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.4：三十卷闭合 / 工序轨 / 补谱闸门 / 口径重校核 / 主产物回流。"""
import json
import os
import sys
import unittest

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import v34                      # noqa: E402
import v34_registry as vr       # noqa: E402
import phase33                  # noqa: E402
import classical_forms as cf    # noqa: E402
import wire3d_ab                # noqa: E402
import build_3d_page_v34        # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestThirtyScrolls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = v34.load_scrolls()
        cls.m = j("out/v34/v34.manifest.json")

    def test_thirty_all_closed_in_range(self):
        self.assertEqual(self.s["count"], 30)
        self.assertEqual(self.s["closed"], 30)
        self.assertTrue(self.s["all_in_range"])
        seams = [r["seam_ratio"] for r in self.s["rows"]]
        self.assertEqual(len(seams), 30)
        self.assertTrue(all(.68 <= x <= 1.21 for x in seams),
                        self.s["seam_range"])
        self.assertEqual(self.s["seam_range"],
                         [round(min(seams), 4), round(max(seams), 4)])

    def test_judge_never_widened(self):
        self.assertTrue(self.s["all_in_range"])
        for r in self.s["rows"]:
            self.assertGreaterEqual(r["scan_total"], 100)
            self.assertGreater(r["scan_valid"], 0)
            self.assertIn(r["k"], (16, 24, 32, 64, 128))
            self.assertTrue(0 <= r["strength"] <= 1)

    def test_coldstore_split(self):
        self.assertIn("不内联进主 3D 页", self.s["coldstore"])
        self.assertIn("保留原路径", self.s["coldstore"])
        for r in self.s["rows"]:
            self.assertTrue(os.path.exists(os.path.join(ROOT, r["original"])))
            self.assertTrue(os.path.exists(os.path.join(ROOT, r["thumb"])))
            self.assertEqual(len(r["sha256"]), 64)
            self.assertEqual(r["width"], 2048 - r["k"])
            self.assertEqual(r["height"], 1244)

    def test_third_batch_not_merged(self):
        self.assertIn("另存未并入", self.s["third_batch"])
        vols = {r["vol"] for r in self.s["rows"]}
        self.assertEqual(len(vols), 30)
        self.assertFalse(vols & {f"{i:02d}" for i in range(21, 31)})

    def test_wall_exists(self):
        self.assertTrue(os.path.exists(os.path.join(
            ROOT, self.m["scroll30"]["wall"])))


class TestDossiers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = v34.build_dossiers()

    def test_four_stages_with_evidence(self):
        self.assertEqual(len(self.d["stages"]), 4)
        self.assertEqual([x["stage"] for x in self.d["stages"]],
                         ["① 取证", "② 判形", "③ 上纹", "④ 成器"])
        for s in self.d["stages"]:
            self.assertTrue(os.path.exists(os.path.join(ROOT, s["evidence"])),
                            s["stage"])
            self.assertTrue(s["verdict"] and s["gate"])

    def test_process_five_layers_four_colors(self):
        self.assertEqual(len(self.d["order"]), 5)
        self.assertEqual(len(self.d["colors"]), 4)
        self.assertEqual({c["color"] for c in self.d["colors"]},
                         {"釉下青花", "釉里红", "龙泉青釉", "马家窑彩陶"})
        for c in self.d["colors"]:
            for k in ("body", "underglaze", "glaze", "fire", "result", "note"):
                self.assertTrue(c[k], (c["color"], k))
        self.assertIn("不是贴图", "".join(c["note"] for c in self.d["colors"]))


class TestGapForms(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fs = v34.all_gaps()
        cls.g = v34.gap_gate(cls.fs)

    def test_ten_forms_six_families(self):
        self.assertEqual(len(self.fs), 10)
        self.assertEqual(len(self.g["families"]), 6)
        self.assertIn("碗杯盘类", self.g["families"])

    def test_gate_all_green_and_history_untouched(self):
        self.assertEqual(len(self.g["checks"]), 10)
        self.assertTrue(all(self.g["checks"].values()))
        self.assertTrue(self.g["passed"])
        self.assertEqual(self.g["canonical_total"], 28)
        self.assertTrue(self.g["checks"]["phase1_and_2_gates_still_green"])
        self.assertTrue(self.g["checks"]["doc_anchor_unchanged"])

    def test_each_dossier_and_ratio(self):
        old = {f["key"] for f in cf.all_classical()} | {
            f["key"] for f in phase33.all_phase2()}
        for f in self.fs:
            self.assertNotIn(f["key"], old)
            self.assertTrue(f["era"] and f["features"])
            self.assertEqual(len(f["profile"]), 30)
            self.assertEqual(len(f["sha256"]), 64)
            self.assertAlmostEqual(f["unroll_ratio"],
                                   2 * np.pi * max(r for _, r in f["ctrl"]),
                                   places=3)
            self.assertEqual(f["zero_distortion_h_px"],
                             int(round(2048 / f["unroll_ratio"])))

    def test_caveats_honest(self):
        z = {f["key"]: f for f in self.fs}
        self.assertIn("附加构件", z["guaner"]["caveat"])
        self.assertIn("cos(π/4)", z["congshi"]["caveat"])
        self.assertIn("敞口浅器", z["douli"]["caveat"])

    def test_zhihu_construct(self):
        c = v34.zhihu_construct()
        self.assertTrue(c["construct"]["ok"])
        self.assertEqual(c["construct"]["paths"], 2)
        self.assertEqual(c["construct"]["edges"], 84)
        self.assertIn("逐字节不变", c["single_variable"])


class TestRecheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.A = j("out/v34/v34.manifest.json")["docs_recheck"]

    def test_counts_and_four_changes(self):
        self.assertEqual(self.A["total"], 22)
        self.assertEqual(self.A["counts"],
                         {"符合": 16, "部分符合": 4, "待做": 2})
        self.assertEqual([(x["id"], x["to"]) for x in self.A["changes"]],
                         [("D02", "符合"), ("D19", "符合"),
                          ("D20", "符合"), ("D12", "部分符合")])

    def test_two_real_gaps_not_upgraded(self):
        self.assertEqual(len(self.A["still_todo"]), 2)
        todo = " ".join(self.A["still_todo"])
        self.assertIn("D16", todo)
        self.assertIn("D17", todo)
        by = {x["id"]: x for x in self.A["items"]}
        self.assertEqual(by["D16"]["verdict"], "待做")
        self.assertEqual(by["D17"]["verdict"], "待做")
        self.assertEqual(by["D12"]["verdict"], "部分符合")
        self.assertIn("未挂 Releases", by["D12"]["evidence"])


class TestMainProduct(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = j("out/v34/v34.manifest.json")

    def test_seven_groups_fiftythree(self):
        self.assertEqual(self.m["registry"]["counts"],
                         {"classical": 16, "classical2": 4, "gap": 10,
                          "legacy": 5, "intake": 11, "gen4": 4, "gen5": 3})
        self.assertEqual(self.m["registry"]["total"], 53)
        self.assertEqual(self.m["page"]["models"], 53)

    def test_old_six_shells_unchanged(self):
        old = {x["key"]: x["shell_sha256_after"] for x in
               j("out/wire3d_ab/ab.manifest.json")["structure"]}
        ms, _ = wire3d_ab.build_all_ab(
            os.path.join(ROOT, "examples/v34/forms/registry_v34.json"))
        self.assertEqual(len(ms), 53)
        for m in ms:
            if m["key"] in old:
                self.assertEqual(m["structure"]["shell_sha256_after"],
                                 old[m["key"]], m["key"])

    def test_v33_cases_preserved(self):
        a = j("examples/v33/forms/registry_v33.json")
        b = j("examples/v34/forms/registry_v34.json")
        old = {c["key"]: c.get("profile") for c in a["cases"]}
        for c in b["cases"]:
            if c["key"] in old and old[c["key"]] is not None:
                self.assertEqual(c["profile"], old[c["key"]], c["key"])

    def test_template_strong_checked(self):
        with self.assertRaises(ValueError):
            build_3d_page_v34.derive_v34_template("<html>无片段</html>")

    def test_page_offline_and_new_panels(self):
        p = os.path.join(ROOT, "out/v34/全部推进_拓扑线框可旋转3D.html")
        with open(p, encoding="utf-8") as fh:
            t = fh.read()
        for s in ('data-mode="scroll30"', 'data-mode="process"',
                  "drawScroll30", "drawProcess", "S30IMG",
                  "53 器型七组", "30/30 闭合", "器型共七组",
                  '"gap"', '"scroll30"', '"process"',
                  "data:image/jpeg;base64,"):
            self.assertIn(s, t, s)
        self.assertNotIn("<script src=", t)
        self.assertNotIn("http://yb.woa.com", t)
        self.assertTrue(self.m["page"]["offline"]["ok"])

    def test_browser_report(self):
        r = j("examples/v34/v34_browser_report.json")
        self.assertTrue(r["ok"])
        s = r["runtime"]
        self.assertEqual(s["caseN"], 53)
        self.assertEqual(s["grpN"], 7)
        self.assertEqual(s["scroll30Closed"], 30)
        self.assertEqual(s["processColors"], 4)
        self.assertEqual(s["processStages"], 4)
        self.assertEqual(s["docCounts"],
                         {"符合": 16, "部分符合": 4, "待做": 2})
        self.assertEqual([x["key"] for x in r["gap_cases"]],
                         ["liuye", "youchui", "biqi", "guaner", "congshi",
                          "donggua", "chuji", "tiliang", "douli", "sifang"])
        self.assertTrue(r["scroll30"]["wall_ok"])
        self.assertTrue(r["docs_ok"])
        self.assertTrue(r["innovation_regression_ok"])
        self.assertTrue(r["classical_regression_ok"])
        self.assertTrue(r["drag_changed_pixels"])
        self.assertGreater(abs(r["yaw_after_drag"] - .62), .3)
        self.assertEqual(r["console_page_errors"], [])
        self.assertTrue(r["offline"]["ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
