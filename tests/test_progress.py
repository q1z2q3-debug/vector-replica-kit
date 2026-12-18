#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""进度总览页：数字来自真实台账，失败报告如实显示，入口全为真实文件。

B175：原用例把 guidance/skills/B 编号/欠账文案/页脚轮次写死，
状态每增长一轮就假失败（B96 同族）。改为相对下限 + 存在性 +
与真实台账/报告对账，判据精确化不放宽。
"""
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
        with open(os.path.join(ROOT, "guidance.json"), encoding="utf-8") as f:
            cls.g = json.load(f)
        with open(os.path.join(ROOT, "skills.json"), encoding="utf-8") as f:
            cls.sk = json.load(f)

    def test_data_driven_counts(self):
        """统计数字必须与真实台账一致，不写死快照值。"""
        self.assertEqual(self.c["guidance"], len(self.g["items"]))
        self.assertEqual(self.c["skills"], len(self.sk["skills"]))
        self.assertGreaterEqual(self.c["guidance"], 70)
        self.assertGreaterEqual(self.c["skills"], 58)
        self.assertEqual(len(self.c["checks"]), 9)
        self.assertTrue(all(x["passed"] for x in self.c["checks"]))
        au = self.c["authoritative"]
        self.assertGreater(au["ran"], 0)
        # 状态色必须由 passed 决定
        self.assertEqual(">FAIL<" in self.h, not au["passed"])

    def test_links_all_real_and_complete(self):
        """入口不得列不存在的页，也不得静默漏掉已有页。"""
        files = {f for f, _, _ in self.c["links"]}
        self.assertEqual(files, set(self.c["pages"]))
        for f in files:
            self.assertTrue(os.path.isfile(os.path.join(pd.DOCS, f)))
        for f, _, _ in self.c["links"]:
            self.assertIn('href="%s"' % f, self.h)

    def test_failure_shown_not_greenwashed(self):
        """权威单测报告为 FAIL 时必须如实显示 FAIL 与失败用例。"""
        self.assertIn("权威全量单测", self.h)
        au = self.c["authoritative"]
        if not au["passed"]:
            self.assertIn(">FAIL<", self.h)
            for line in au.get("failure_lines", []):
                self.assertIn(line.split(" ")[-1].strip("()"), self.h)
            self.assertIn("修前旧报告", self.h)
            self.assertIn("不冒充通过", self.h)
        else:
            self.assertIn("重跑 EXIT=0", self.h)

    def test_debts_state_consistent(self):
        """欠账块按真实状态生成：没清标红、清了标绿，不写死。"""
        au, st = self.c["authoritative"], self.c["state"]
        u_ok = au["passed"]
        c_ok = st.get("latest", "") >= "v-coldstore-v66"
        self.assertEqual((">已清<" in self.h), c_ok or u_ok)
        self.assertGreaterEqual(self.h.count("未完成"),
                                int(not u_ok) + int(not c_ok))
        if c_ok:
            self.assertIn("v-coldstore-v66", self.h)
            self.assertIn("v51–v66 冷存 Release 已发", self.h)
        if not u_ok:
            self.assertIn("权威全量单测未拿到 EXIT=0", self.h)
        self.assertGreaterEqual(st.get("releases", 0), 11)

    def test_bids_machine_extracted(self):
        ids = self.c["bids"]
        self.assertEqual(ids[0], "1")
        self.assertGreaterEqual(int(ids[-1]), 174)
        with open(os.path.join(ROOT, "docs/ITERATIONS.md"),
                  encoding="utf-8") as f:
            it = f.read()
        real = sorted(set(re.findall(r"\bB(\d+)\b", it)), key=int)
        self.assertEqual(ids, real)
        self.assertIn("B174", self.h)
        self.assertIn("B173", self.h)
        self.assertIn("%d 个" % len(ids), self.h)

    def test_sections_and_round(self):
        for s in ("当前结论", "验收状态", "鹿项目链推进轨迹", "欠账",
                  "线上入口", "口径边界", "一型六相"):
            self.assertIn(s, self.h)
        r = self.c["rounds"][-1] if self.c["rounds"] else "59"
        self.assertIn("截至第 %s 轮" % r, self.h)
        self.assertIn("状态快照 · 第 %s 轮" % r, self.h)

    def test_offline_and_wired(self):
        import wire3d
        self.assertTrue(wire3d.offline_check(self.h)["ok"])
        with open(os.path.join(ROOT, "Makefile"), encoding="utf-8") as f:
            self.assertIn("progress:", f.read())
        with open(os.path.join(ROOT, "docs/index.html"),
                  encoding="utf-8") as f:
            idx = f.read()
        self.assertIn("progress.html", idx)
        self.assertIn("rough_pot.html", idx)

    def test_no_secrets(self):
        for bad in ("ghp_", "GITHUB_TOKEN=", "Bearer "):
            self.assertNotIn(bad, self.h)


if __name__ == "__main__":
    unittest.main()
