#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B190：审核闸门接专家组口径边界登记，不放宽 site_links_local 判据。"""
import hashlib
import json
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import v45_audit  # noqa: E402

COV = "examples/v67/coverage.json"


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestBoundaryLinks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.C = j(COV)
        cls.R = v45_audit.audit()
        cls.G = j("out/audit_gate.json")

    def test_registry_sha_and_bytes_recomputable(self):
        ev = self.C["unreachable_evidence"]
        self.assertEqual(len(ev), 10)
        for e in ev:
            self.assertEqual(e["kind"], "repo_root_evidence")
            self.assertIn("../../examples/", e["href"])
            p = os.path.join(ROOT, e["href"].split("../../")[-1])
            self.assertTrue(os.path.isfile(p), p)
            with open(p, "rb") as f:
                h = hashlib.sha256(f.read()).hexdigest()[:16]
            self.assertEqual(h, e["sha256"])
            self.assertEqual(os.path.getsize(p), e["bytes"])

    def test_panel_resolution_is_accepted_risk(self):
        panel = j("examples/v67/panel_audit.json")
        p2 = [x for x in panel["findings"] if x["id"] == "P2"]
        self.assertEqual(len(p2), 1)
        f = p2[0]
        self.assertEqual(f["disposition"], "accepted_risk")
        self.assertEqual(f["status"], "resolved")
        self.assertIn("不伪造可达", f["resolution_evidence"])
        self.assertIn("sha256", f["resolution_evidence"])

    def test_check_passes_with_known_boundary(self):
        checks, ev = self.R["checks"], self.R["evidence"]
        self.assertEqual(checks["site_links_local"], True)
        d = ev["site_links_local"]
        self.assertEqual(d["broken"], [])
        self.assertEqual(d["boundary_ref"], COV)
        self.assertGreater(len(d["known_boundary"]), 0)
        uniq = {(x["page"].split("/")[-1], x["href"])
                for x in self.C["unreachable_evidence"]}
        self.assertEqual({tuple(x) for x in d["known_boundary"]}, uniq)

    def test_gate_only_debt_remains(self):
        g = self.G
        self.assertEqual(g["checks_n"], 12)
        self.assertEqual(g["failed"], [])
        self.assertEqual([x["check"] for x in g["findings"]],
                         ["unit_tests_authoritative"])
        self.assertEqual(g["findings"][0]["severity"], "critical")

    def test_unregistered_or_drifted_still_blocked(self):
        """失败注入：改坏一条登记的 sha → 仍判 broken，不放宽判据。"""
        path = os.path.join(ROOT, COV)
        with open(path, "rb") as f:
            raw = f.read()
        d = json.loads(raw)
        victim = d["unreachable_evidence"][0]["href"]
        d["unreachable_evidence"][0]["sha256"] = "0" * 16
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(d, f, ensure_ascii=False, indent=2)
            r = v45_audit.audit()
            checks, ev = r["checks"], r["evidence"]
            self.assertFalse(checks["site_links_local"])
            bad = [u for _, u in ev["site_links_local"]["broken"]]
            self.assertIn(victim, bad)
        finally:
            with open(path, "wb") as f:
                f.write(raw)
        self.assertTrue(v45_audit.audit()["checks"]["site_links_local"])


if __name__ == "__main__":
    unittest.main()
