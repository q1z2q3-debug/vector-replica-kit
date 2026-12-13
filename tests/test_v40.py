#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4.0「继续推进AB」：14 项 caveat 逐项裁决 / 6 构件 / 16 族册 / UV 弧长口径。"""
import hashlib
import json
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import v40            # noqa: E402
import v40_atlas      # noqa: E402
import verify_v40     # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


def jm(name):
    """仓库主干按冷存口径不含 out/，manifest 回退 examples/v40/。"""
    for rel in ("out/v40/" + name, "examples/v40/" + name):
        if os.path.exists(os.path.join(ROOT, rel)):
            return j(rel)
    raise FileNotFoundError(name)


class TestDispositionLedger(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.L = j("examples/v40/geometry_ledger.json")
        cls.T = j("examples/v39/全谱三视图与尺寸全表.json")

    def test_14_target_6_geo_8_criterion(self):
        self.assertEqual((self.L["caveat_total"], self.L["already_parted"],
                          self.L["target_non_part"]), (22, 8, 14))
        self.assertEqual(self.L["geometric"], 6)
        self.assertEqual(self.L["criterion"], 8)
        self.assertEqual(len(self.L["items"]), 14)

    def test_every_item_has_disposition_and_evidence(self):
        for x in self.L["items"]:
            self.assertTrue(x["resolved"] and x["evidence"])
            self.assertEqual(x["disposition"],
                             v40.DISPOSITIONS[x["key"]][0])
            self.assertEqual(x["action"], v40.DISPOSITIONS[x["key"]][1])

    def test_shell_verts_single_variable(self):
        models = v40.v39.load_models()
        self.assertEqual(v40.shell_fingerprint(models),
                         self.L["shell_fingerprints"])
        self.assertEqual(len(self.L["shell_fingerprints"]), 77)

    def test_rings_closed_and_homologous(self):
        import numpy as np
        models = {c["key"]: c for c in v40.v39.load_models()}
        for x in self.L["items"]:
            if x["disposition"] != "geometric":
                continue
            V = np.ascontiguousarray(v40.v39._V(models[x["key"]]), dtype="<f8")
            rings = v40.ring_vertices(V, x["action"])
            self.assertEqual(len(rings), x["geometry"]["rings"])
            for r in rings:
                self.assertEqual(r[0], r[-1])
                self.assertEqual(len(r), 49)
            tv = v40.triview_of_part(rings)
            for k in ("front", "side", "top"):
                self.assertEqual(len(tv[k]), len(rings))
            self.assertEqual(x["geometry"]["sha256"], hashlib.sha256(
                json.dumps(rings, separators=(",", ":")).encode()).hexdigest())

    def test_caveat_source_is_v39_table(self):
        rows = {r["key"]: r for r in self.T["rows"]}
        for x in self.L["items"]:
            self.assertEqual(x["caveat_before"], rows[x["key"]]["caveat"])


class TestAtlas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.B = jm("v40_atlas.manifest.json")
        cls.U = j("examples/v40/uv_arc.json")
        cls.L = j("examples/v40/geometry_ledger.json")

    def test_16_families_77_forms(self):
        self.assertEqual(self.B["families"], 16)
        self.assertEqual(len(self.B["pages"]), 16)
        self.assertEqual(sum(p["count"] for p in self.B["pages"].values()), 77)

    def test_pages_sha_and_svg_count(self):
        for fam, p in self.B["pages"].items():
            h = open(os.path.join(ROOT, p["path"]), encoding="utf-8").read()
            self.assertEqual(hashlib.sha256(h.encode()).hexdigest(),
                             p["sha256"])
            self.assertEqual(h.count("<svg "), p["count"])

    def test_uv_arc_75_plus_2_named_exceptions(self):
        ds = [x["delta"] for x in self.U["rows"].values()
              if x["delta"] is not None]
        self.assertEqual(len(ds), 75)
        self.assertEqual(self.U["applicable"], 75)
        self.assertEqual(sorted(self.U["not_applicable"]),
                         ["gourd", "meiping"])
        self.assertEqual(self.U["declaration"].find("实测剖面轨") >= 0, True)
        self.assertGreater(min(ds), 0)
        self.assertLess(max(ds), 0.5)

    def test_geometric_overlay_reflows_into_site(self):
        self.assertEqual(len(self.B["geometric_overlay"]), 6)
        geo = {x["key"]: x["geometry"] for x in self.L["items"]
               if x["disposition"] == "geometric"}
        rows = j("examples/v39/全谱三视图与尺寸全表.json")["rows"]
        for fam, p in self.B["pages"].items():
            h = open(os.path.join(ROOT, p["path"]), encoding="utf-8").read()
            fam_keys = [k for k in self.B["geometric_overlay"]
                        if any(r["key"] == k and r["family"] == fam
                               for r in rows)]
            expect = 1 + sum(3 * geo[k]["rings"] for k in fam_keys)
            self.assertEqual(h.count("#c0392b"), expect,
                             "叠加层数量不符 " + fam)

    def test_index_and_offline(self):
        h = open(os.path.join(ROOT, "docs/families.html"),
                 encoding="utf-8").read()
        self.assertGreaterEqual(h.count("families/"), 16)
        self.assertTrue(self.B["offline"]["ok"])
        self.assertNotIn("<script src=", h)


class TestGate(unittest.TestCase):
    def test_verify_v40_passed(self):
        r = verify_v40.main()
        self.assertTrue(r["passed"], r["failed"])
        self.assertEqual(r["checks_n"], 19)


if __name__ == "__main__":
    unittest.main()
