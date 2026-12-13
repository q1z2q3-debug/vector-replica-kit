#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.5「大佬审核」：12 判据 / 修前留档 / 三项真缺陷闭环 / 11 维自指导。"""
import json
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import verify_v45        # noqa: E402
import v45_audit         # noqa: E402
import decision_html     # noqa: E402
import self_direct       # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestIndependentAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.B = j("examples/v45/audit_report_before.json")
        cls.A = j("examples/v45/audit_report.json")
        cls.P = j("pending_decision.json")
        cls.G = j("guidance.json")

    def test_gate_passed(self):
        r = verify_v45.main()
        self.assertTrue(r["passed"], r["failed"])
        self.assertEqual(r["checks_n"], 13)

    def test_before_archive_honest(self):
        self.assertFalse(self.B["passed"])
        self.assertEqual({x["check"] for x in self.B["findings"]},
                         {"decision_journal_coverage",
                          "history_duplicates_explained",
                          "self_direct_decision_dim"})
        self.assertTrue(any(x["severity"] == "critical"
                            for x in self.B["findings"]))
        self.assertIn("archive_note", self.B)

    def test_after_all_green(self):
        self.assertTrue(self.A["passed"])
        self.assertEqual(self.A["checks_n"], 12)
        self.assertEqual(self.A["findings"], [])

    def test_decision_journal_closed(self):
        rec = [h.get("guidance_item") for h in self.P["history"]]
        decided = [x["id"] for x in self.G["items"]
                   if x.get("decision_from")]
        for k in decided:
            self.assertIn(k, rec)
        self.assertIn("G46", rec)
        self.assertIn("G47", rec)
        self.assertEqual(j("SNAPSHOT.json")["state"]["decision_history"],
                         len(self.P["history"]))

    def test_sync_idempotent(self):
        h = decision_html.sync_history(ROOT, [dict(x) for x in
                                             self.P["history"]])
        self.assertEqual(len(h), len(self.P["history"]))

    def test_duplicates_noted_not_deleted(self):
        rec = [h.get("guidance_item") for h in self.P["history"]]
        dups = [h for h in self.P["history"]
                if rec.count(h.get("guidance_item")) > 1]
        self.assertEqual(len(dups), 2)
        for h in dups:
            self.assertIn("不伪造编号", h["note"])

    def test_eleven_dims(self):
        self.assertEqual(len(self_direct.DIMS), 11)
        self.assertEqual(self_direct.DIMS[-1], "decision_journal")
        self.assertEqual(len(self_direct.ACTIONS), 11)
        self.assertTrue(self_direct.decision_journal_ok(ROOT))
        d = self_direct.satisfaction(self_direct.load(ROOT))
        self.assertEqual(d["decision_journal"], 1.0)
        self.assertEqual(set(d) - {"total"}, set(self_direct.DIMS))

    def test_auditor_self_debug(self):
        s = open(os.path.join(ROOT, "src/v45_audit.py"),
                 encoding="utf-8").read()
        for k in ("B71", "B72", "B76", "_latest_manifest_version"):
            self.assertIn(k, s)

    def test_fresh_audit_green(self):
        r = v45_audit.audit()
        self.assertTrue(r["passed"], r["failed"])


if __name__ == "__main__":
    unittest.main()
