#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.3「AB」：约束锚点升级（A）与尺寸体系深化（B）双轨独立验收。"""
import hashlib
import json
import os
import sys
import unittest
import xml.etree.ElementTree as ET

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import verify_v43a       # noqa: E402
import verify_v43b       # noqa: E402
import v43a_anchors      # noqa: E402
import v43b_dims         # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestTrackA(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.L = j("examples/v43/anchors_ledger.json")

    def test_gate_a(self):
        r = verify_v43a.main()
        self.assertTrue(r["passed"], r["failed"])
        self.assertEqual(r["checks_n"], 16)

    def test_source_audit_honest(self):
        a = self.L["source_audit"]
        self.assertFalse(a["measured"])
        self.assertEqual(a["status"], "no_authoritative_measured_source")
        self.assertIn("方法范例", a["method_exemplar"]["role"])
        self.assertIn("不伪造实测", a["declaration"])
        self.assertEqual(len(a["items"]), 6)

    def test_anchors_recompute_and_distinct(self):
        import numpy as np
        import v40
        models = {c["key"]: c for c in v40.v39.load_models()}
        seen = []
        for it in self.L["items"]:
            V = np.ascontiguousarray(
                v40.v39._V(models[it["key"]]), dtype="<f8")
            a = v43a_anchors.derive_anchors(V, it["part"])
            self.assertEqual(a["anchors_sha256"], it["anchors_sha256"])
            rings = v43a_anchors.rings_from_anchors(a)
            self.assertEqual(hashlib.sha256(json.dumps(
                rings, separators=(",", ":")).encode()).hexdigest(),
                it["sha256"])
            self.assertEqual(v43a_anchors.edges_from_rings(rings),
                             it["ring_edges"])
            seen.append(tuple(x["radius"] for x in it["anchors"]))
        self.assertEqual(len(set(seen)), 6)

    def test_structure_and_single_variable(self):
        L40 = j("examples/v40/geometry_ledger.json")
        geo40 = {x["key"]: x["geometry"] for x in L40["items"]
                 if x["disposition"] == "geometric"}
        for it in self.L["items"]:
            self.assertEqual(it["rings"], geo40[it["key"]]["rings"])
            self.assertNotEqual(it["sha256"], it["v40_sha256"])
            self.assertTrue(it["single_variable"])
        self.assertEqual(self.L["shell_fingerprints"],
                         L40["shell_fingerprints"])

    def test_geometry_sane_b64(self):
        for it in self.L["items"]:
            q = it["inputs"]
            for a in it["anchors"]:
                self.assertLessEqual(a["radius"], 1.25 * q["rmax"])
                self.assertGreater(a["radius"], 0)
                if a["absolute_y"] > q["ytop"]:
                    self.assertEqual(it["part"], "flared_rim")
                    self.assertLessEqual(a["absolute_y"] - q["ytop"],
                                         0.12 * q["H"])


class TestTrackB(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.D = j("examples/v43/dims_ledger.json")
        cls.EX = j("examples/v42/export_manifest.json")

    def test_gate_b(self):
        r = verify_v43b.main()
        self.assertTrue(r["passed"], r["failed"])
        self.assertEqual(r["checks_n"], 17)

    def test_ticks_not_equidistant_and_na(self):
        self.assertEqual(sorted(self.D["na_keys"]), ["gourd", "meiping"])
        self.assertEqual(self.D["ticks_total"], 825)
        nonuniform = False
        for k, d in self.D["rows"].items():
            if d["na"]:
                self.assertEqual(d["ticks"], [])
                continue
            t = d["ticks"]
            self.assertEqual(len(t), 11)
            self.assertEqual(t[0], 0)
            diffs = [t[i + 1] - t[i] for i in range(10)]
            if max(diffs) - min(diffs) > 0.01:
                nonuniform = True
        self.assertTrue(nonuniform)

    def test_dim_band_exact_budget(self):
        import re
        for fam, p in self.EX["pages"].items():
            s = open(os.path.join(ROOT, p["path"]), encoding="utf-8").read()
            ET.fromstring(s)
            groups = re.findall(r'<g class="dims".*?</g>', s, re.S)
            self.assertEqual(len(groups), p["count"], fam)
            for g in groups:
                self.assertIn((g.count("<line"), g.count("<rect")),
                              [(20, 0), (9, 1)], fam)
                self.assertEqual(g.count("<text"), 4)
            self.assertEqual(s.count("<polyline"), p["polylines"])

    def test_print_index_and_nav(self):
        s = open(os.path.join(ROOT, "docs/engineering_dims.html"),
                 encoding="utf-8").read()
        self.assertIn("@media print", s)
        self.assertIn("100% 缩放", s)
        self.assertGreaterEqual(s.count("engineering/"), 16)
        portal = open(os.path.join(ROOT, "docs/index.html"),
                      encoding="utf-8").read()
        self.assertIn("v4.3：AB 双轨独立落地", portal)


if __name__ == "__main__":
    unittest.main()
