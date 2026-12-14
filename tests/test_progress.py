#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""进度总览页：数字来自真实台账，失败报告如实显示，入口全为真实文件。"""
import json
import os
import re
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import progress_dashboard as pd  # noqa: E402


class TestProgress(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = pd.collect()
        with open(os.path.join(ROOT, "docs/progress.html"),
                  encoding="utf-8") as f:
            cls.h = f.read()

    def test_data_driven_counts(self):
        self.assertEqual(self.c["guidance"], 63)
        self.assertEqual(self.c["skills"], 51)
        self.assertEqual(len(self.c["checks"]), 9)
        self.assertTrue(all(x["passed"] for x in self.c["checks"]))
        self.assertFalse(self.c["authoritative"]["passed"])
        self.assertEqual(self.c["authoritative"]["ran"], 438)

    def test_links_all_real_and_complete(self):
        """入口不得列不存在的页，也不得静默漏掉已有页。"""
        files = {f for f, _, _ in self.c["links"]}
        self.assertEqual(files, set(self.c["pages"]))
        for f in files:
            self.assertTrue(os.path.isfile(os.path.join(pd.DOCS, f)))
        for f, _, _ in self.c["links"]:
            self.assertIn('href="%s"' % f, self.h)

    def test_failure_shown_not_greenwashed(self):
        """权威单测报告是 FAIL，页面必须如实显示 FAIL 与失败用例。"""
        self.assertIn("权威全量单测", self.h)
        self.assertIn(">FAIL<", self.h)
        self.assertIn("test_cross_check_detects_missing", self.h)
        self.assertIn("修前旧报告", self.h)
        self.assertIn("不冒充通过", self.h)

    def test_debts_declared(self):
        for t in ("权威全量单测未拿到 EXIT=0", "v51–v61 冷存 Release 未发"):
            self.assertIn(t, self.h)
        self.assertIn("v-coldstore-v50", self.h)
        self.assertGreaterEqual(self.h.count('未完成'), 2)

    def test_bids_machine_extracted(self):
        ids = self.c["bids"]
        self.assertEqual(ids[0], "1")
        self.assertEqual(ids[-1], "145")
        self.assertIn("B144", self.h)
        self.assertIn("B145", self.h)
        self.assertIn("B141", self.h)
        self.assertIn("130 个", self.h)

    def test_sections(self):
        for s in ("当前结论", "验收状态", "鹿项目链推进轨迹", "欠账",
                  "线上入口", "口径边界", "一型六相", "第 59 轮"):
            self.assertIn(s, self.h)

    def test_offline_and_wired(self):
        import wire3d
        self.assertTrue(wire3d.offline_check(self.h)["ok"])
        with open(os.path.join(ROOT, "Makefile"), encoding="utf-8") as f:
            self.assertIn("progress:", f.read())
        with open(os.path.join(ROOT, "docs/index.html"),
                  encoding="utf-8") as f:
            idx = f.read()
        self.assertIn("progress.html", idx)

    def test_no_secrets(self):
        for bad in ("ghp_", "GITHUB_TOKEN=", "Bearer "):
            self.assertNotIn(bad, self.h)


if __name__ == "__main__":
    unittest.main()
