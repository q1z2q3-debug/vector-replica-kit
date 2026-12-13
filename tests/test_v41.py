#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.1「A」：第十三次强校验派生 / 6 构件环上主 3D 页 / 单变量与叠加层。"""
import hashlib
import json
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "third_party"))
import v40                      # noqa: E402
import verify_v41               # noqa: E402
import wire3d                   # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestThirteenthDerivation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.D, cls.h = verify_v41._data(verify_v41.PAGE)
        cls.D39, _ = verify_v41._data(verify_v41.P39)
        cls.L = j("examples/v40/geometry_ledger.json")
        cls.M = verify_v41.MAN

    def test_gate_passed(self):
        r = verify_v41.main()
        self.assertTrue(r["passed"], r["failed"])
        self.assertEqual(r["checks_n"], 18)

    def test_six_ringed_cases(self):
        ringed = [c for c in self.D["cases"] if c.get("ring_edges")]
        self.assertEqual(len(ringed), 6)
        self.assertEqual(self.M["geometry"]["count"], 6)
        self.assertEqual(len(self.D["geom_rings"]["items"]), 6)

    def test_shell_verts_77_unchanged(self):
        old = {c["key"]: c for c in self.D39["cases"]}
        self.assertEqual(len(self.D["cases"]), 77)
        for c in self.D["cases"]:
            self.assertEqual(c["verts"], old[c["key"]]["verts"])

    def test_ring_edges_match_ledger_sha(self):
        import numpy as np
        models = {c["key"]: c for c in v40.v39.load_models()}
        geo = {x["key"]: x["geometry"] for x in self.L["items"]
               if x["disposition"] == "geometric"}
        actions = {x["key"]: x["action"] for x in self.L["items"]
                   if x["disposition"] == "geometric"}
        for c in self.D["cases"]:
            if not c.get("ring_edges"):
                continue
            V = np.ascontiguousarray(v40.v39._V(models[c["key"]]), dtype="<f8")
            rings = v40.ring_vertices(V, actions[c["key"]])
            self.assertEqual(hashlib.sha256(json.dumps(
                rings, separators=(",", ":")).encode()).hexdigest(),
                geo[c["key"]]["sha256"])
            expect = []
            for ring in rings:
                for a, b in zip(ring[:-1], ring[1:]):
                    expect += list(a) + list(b)
            self.assertEqual(c["ring_edges"], expect)

    def test_template_semantic_integrity(self):
        h = self.h
        # B59：静态片段命中不代表语义没崩，声明行必须保留 renderer/scene/camera
        self.assertIn("let renderer,scene,camera,gridObj,boneObj,innerObj,"
                      "tubeObj,ringObj,meshObj", h)
        self.assertIn("rings:true", h)
        self.assertIn("ring:0xc0392b", h)
        self.assertIn('tog("rings","rings")', h)
        self.assertIn('data-mode="rings">⑲ 构件环', h)
        self.assertIn("第十三次强校验派生", h)

    def test_offline_and_size(self):
        self.assertTrue(wire3d.offline_check(self.h)["ok"])
        self.assertEqual(self.M["main_page"]["bytes"],
                         os.path.getsize(verify_v41.PAGE))
        # 附加层引入，页面只应小幅增长（不重写模板、不重画 77 器型）
        self.assertLess(self.M["main_page"]["bytes"] -
                        os.path.getsize(verify_v41.P39), 200000)


if __name__ == "__main__":
    unittest.main()
