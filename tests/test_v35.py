#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.5：曼陀罗 / 七子记 / 零待做 / 永久自举快照 / 主产物回流。"""
import json
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import v35                       # noqa: E402
import v34_registry as vr        # noqa: E402
import snapshot                  # noqa: E402
import build_3d_page_v35         # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestMandala(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = j("out/v35/v35.manifest.json")["mandala"]

    def test_two_pure_geometry_mothers(self):
        self.assertEqual(self.m["count"], 2)
        self.assertEqual(self.m["closed"], 2)
        self.assertTrue(self.m["all_in_range"])
        self.assertEqual(self.m["judge"], [0.68, 1.21])

    def test_measured_not_hardcoded_doc_values(self):
        # 文档 1.09 / 0.81 是它那件器型实测，本链另记，不硬套
        self.assertEqual(self.m["doc_seams"], [1.09, 0.81])
        for s in self.m["measured_seams"]:
            self.assertTrue(.68 <= s <= 1.21)
        self.assertNotEqual(self.m["measured_seams"], self.m["doc_seams"])
        self.assertIn("不硬套", self.m["honest"])

    def test_roles_and_assets(self):
        roles = " ".join(r["role"] for r in self.m["rows"])
        self.assertIn("校回纹", roles)
        self.assertIn("校放射", roles)
        for r in self.m["rows"]:
            self.assertEqual(r["status"], "已闭合")
            self.assertTrue(os.path.exists(os.path.join(ROOT, r["original"])))
            self.assertTrue(os.path.exists(os.path.join(ROOT, r["thumb"])))
            self.assertEqual(len(r["sha256"]), 64)
            self.assertEqual(r["width"], 2048 - r["k"])
            self.assertEqual(r["height"], 1244)


class TestQiziji(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.q = j("out/v35/v35.manifest.json")["qiziji"]

    def test_seven_frames_equal_angles(self):
        self.assertEqual(self.q["n_frames"], 7)
        self.assertEqual(len(self.q["frames"]), 7)
        self.assertAlmostEqual(self.q["angle_step_exact"], 360 / 7, places=3)
        self.assertEqual(self.q["frames"][0]["yaw_deg"], 0)
        self.assertAlmostEqual(self.q["frames"][1]["yaw_deg"],
                               360 / 7, places=3)
        self.assertAlmostEqual(self.q["cumulative_last"], 6 * 360 / 7,
                               places=3)

    def test_doc_52_is_rounding_not_faked_closure(self):
        self.assertEqual(self.q["doc_label"], 52)
        self.assertIn("取整标注", self.q["honest"])
        self.assertIn("不伪造", self.q["honest"])
        self.assertNotAlmostEqual(self.q["angle_step_exact"], 52, delta=.5)

    def test_frames_real_files(self):
        for f in self.q["frames"]:
            self.assertTrue(os.path.exists(os.path.join(ROOT, f["path"])))
            self.assertEqual(len(f["sha256"]), 64)
            self.assertEqual(f["size"], [360, 470])


class TestFinalRecheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.A = j("out/v35/v35.manifest.json")["docs_recheck"]

    def test_zero_todo(self):
        self.assertEqual(self.A["total"], 22)
        self.assertEqual(self.A["counts"],
                         {"符合": 18, "部分符合": 4})
        self.assertEqual(self.A["still_todo"], [])

    def test_only_two_upgrades_with_evidence(self):
        self.assertEqual([x["id"] for x in self.A["changes"]],
                         ["D16", "D17"])
        by = {x["id"]: x for x in self.A["items"]}
        self.assertEqual(by["D16"]["verdict"], "符合")
        self.assertEqual(by["D17"]["verdict"], "符合")
        self.assertIn("不硬套", by["D16"]["evidence"])
        self.assertIn("不伪造", by["D17"]["evidence"])
        # 部分符合不升格
        for i in ("D12", "D15", "D18", "D21"):
            self.assertEqual(by[i]["verdict"], "部分符合", i)


class TestSnapshot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = os.path.join(ROOT, "SNAPSHOT.json")

    def test_inventory_and_manifest(self):
        self.assertTrue(os.path.exists(self.p))
        with open(self.p, encoding="utf-8") as f:
            meta = json.load(f)
        self.assertEqual(meta["kind"], "self_bootstrapping_snapshot")
        self.assertGreater(meta["file_count"], 200)
        self.assertEqual(len(meta["files"]), meta["file_count"])
        for x in meta["files"]:
            self.assertEqual(len(x["sha256"]), 64)
            self.assertTrue(os.path.exists(os.path.join(ROOT, x["path"])))
        # B40：版本不能写死，随指导语料真实版本走
        with open(os.path.join(ROOT, "guidance.json"),
                  encoding="utf-8") as gf:
            self.assertEqual(meta["state"]["guidance_version"],
                             json.load(gf)["version"])

    def test_restore_bootstrap(self):
        z = "/data/workspace/vector-replica-kit_v35.zip"
        if not os.path.exists(z):
            self.skipTest("快照 zip 未生成")
        rep = snapshot.restore(z, "/data/workspace/_restore_check")
        self.assertTrue(rep["ok"])
        self.assertEqual(len(rep["missing"]), 0)
        self.assertEqual(len(rep["mismatch"]), 0)
        # B40：旧快照包有它自己的清单；工作区清单会随迭代增长，
        # 拿工作区 file_count 去比旧包必然假失败。
        import zipfile as _zf
        with _zf.ZipFile(z) as _z:
            _pkg = json.loads(_z.read("SNAPSHOT.json"))
        self.assertEqual(rep["expected"], _pkg["file_count"])
        self.assertTrue(os.path.exists(
            "/data/workspace/_restore_check/RESTORE.md"))
        self.assertTrue(os.path.exists(
            "/data/workspace/_restore_check/src/snapshot.py"))


class TestMainProduct(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = j("out/v35/v35.manifest.json")

    def test_page_and_offline(self):
        p = os.path.join(ROOT, "out/v35/继续进度_拓扑线框可旋转3D.html")
        with open(p, encoding="utf-8") as f:
            t = f.read()
        for s in ('data-mode="mandala"', "drawMandala", "MIMG",
                  "待做 0", "自举快照", "53 器型七组",
                  "(D.counts[\"待做\"]||0)", "data:image/jpeg;base64,"):
            self.assertIn(s, t, s)
        self.assertNotIn("<script src=", t)
        self.assertTrue(self.m["page"]["offline"]["ok"])
        self.assertEqual(self.m["page"]["models"], 53)

    def test_template_strong_checked(self):
        with self.assertRaises(ValueError):
            build_3d_page_v35.derive_v35_template("<html>无片段</html>")

    def test_browser_report(self):
        r = j("examples/v35/v35_browser_report.json")
        self.assertTrue(r["ok"])
        self.assertEqual(r["mandala_view"]["frames"], 7)
        self.assertEqual(r["mandala_view"]["frameOk"], 7)
        self.assertTrue(all(r["regressions"].values()))
        self.assertTrue(r["drag_changed_pixels"])
        self.assertEqual(r["console_page_errors"], [])
        self.assertTrue(r["offline"]["ok"])

    def test_registry_unchanged(self):
        self.assertEqual(self.m["registry"]["total"], 53)
        self.assertEqual(self.m["registry"]["counts"],
                         {"classical": 16, "classical2": 4, "gap": 10,
                          "legacy": 5, "intake": 11, "gen4": 4, "gen5": 3})


if __name__ == "__main__":
    unittest.main(verbosity=2)
