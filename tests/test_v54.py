#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 52 轮：独立件轨（INDEP-01 + 3 独立构件层）。"""
import base64
import hashlib
import json
import os
import re
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


def text(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def sha(rel):
    h = hashlib.sha256()
    with open(os.path.join(ROOT, rel), "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


class TestTrack(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.T = j("examples/v54/independent_track.json")
        cls.P = j("examples/v54/parts.json")
        cls.C = j("examples/v53/case.json")

    def test_track_counts(self):
        self.assertEqual(self.T["kind"], "independent_track")
        self.assertEqual(self.T["counts"]["pieces"], 1)
        self.assertEqual(self.T["counts"]["parts"], 3)
        self.assertEqual(self.T["counts"]["bands"], 5)
        self.assertEqual(self.T["counts"]["instances"], 2)
        self.assertEqual(self.T["counts"]["vertices"], 1440)
        self.assertEqual(self.T["counts"]["coords"], 4320)

    def test_slots_not_fabricated(self):
        ps = self.T["pieces"]
        self.assertEqual(ps[0]["id"], "INDEP-01")
        self.assertIn("留空", ps[1]["status"])
        self.assertIsNone(ps[1]["case"])
        self.assertIsNone(ps[1]["manifest"])
        self.assertEqual(ps[1]["pages"], [])
        self.assertIn("不虚构", self.T["declaration"])

    def test_old_page_untouched(self):
        self.assertEqual(self.T["old_page_untouched"]["sha256"],
                         sha("docs/zhenyan_cup.html"))
        self.assertTrue(self.T["products"]["page"]["offline"]["ok"])
        self.assertIn("docs/independent.html", self.T["pieces"][0]["pages"])

    def test_ai_xiang_provenance(self):
        self.assertEqual(self.T["ai_xiang"]["count"], 2)
        self.assertTrue(self.T["ai_xiang"]["provenance_only_in_manifest"])
        h = text("docs/independent.html")
        m = j("examples/v53/manifest.json")
        for r in m["ai"]:
            self.assertNotIn(r["url"], h)
            self.assertNotIn(r["gen_id"], h)


class TestParts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.P = j("examples/v54/parts.json")
        cls.C = j("examples/v53/case.json")

    def test_shell_unchanged(self):
        self.assertEqual(self.P["kind"], "independent_parts")
        self.assertEqual(self.P["owner"], "INDEP-01")
        self.assertTrue(self.P["shell_unchanged"])
        self.assertEqual(self.P["shell_sha256_verts"],
                         self.C["sha256_verts"])
        self.assertEqual(self.P["shell_sha256_verts"], hashlib.sha256(
            json.dumps(self.C["verts"]).encode()).hexdigest())

    def test_p1_bands(self):
        bs = self.P["p1_bands"]
        self.assertEqual(bs["count"], 5)
        self.assertEqual([x["id"] for x in bs["items"]],
                         ["B1", "B2", "B3", "B4", "B5"])
        b5 = bs["items"][4]
        self.assertTrue(b5["off_surface"])
        self.assertEqual(b5["edges"], [])
        for b in bs["items"]:
            self.assertEqual(len(b["sha256"]), 64)
            self.assertEqual(b["sha256"], hashlib.sha256(
                json.dumps(b["edges"]).encode()).hexdigest())
        self.assertGreater(bs["total_edges"], 10)

    def test_p2_ellipse_patch_not_hole(self):
        e = self.P["p2_ellipse"]
        self.assertEqual(e["seg"], 48)
        self.assertEqual(len(e["ring"]), 49)   # 首末闭合
        self.assertEqual(e["x_half"], round(0.30 * e["rmax"], 3))
        self.assertIn("而非镂空孔", e["note"])
        self.assertIn("贴附", e["note"])
        # 逐点贴前表面：z = sqrt(r² − x²) ≥ 0，且不超出该高度半径
        for i, p in enumerate(e["ring"][:-1]):
            self.assertGreaterEqual(p[2], 0)
            self.assertAlmostEqual(p[0] ** 2 + p[2] ** 2,
                                   self._r_at_y(p[1]) ** 2, delta=1.0)
        self.assertEqual(e["sha256"], hashlib.sha256(
            json.dumps(e["edges"]).encode()).hexdigest())

    def _r_at_y(self, y):
        import numpy as np
        V = np.array(self.C["verts"]).reshape(self.C["rows"], self.C["seg"], 3)
        ys = V[:, 0, 1]
        rr = [float(((V[k, :, 0] ** 2 + V[k, :, 2] ** 2) ** 0.5).max())
              for k in range(V.shape[0])]
        for k in range(len(ys) - 1):
            if ys[k] >= y >= ys[k + 1]:
                t = (ys[k] - y) / (ys[k] - ys[k + 1])
                return rr[k] + t * (rr[k + 1] - rr[k])
        return rr[0] if y >= ys[0] else rr[-1]

    def test_p3_instances(self):
        x = self.P["p3_instances"]
        self.assertEqual(x["count"], 2)
        self.assertTrue(x["same_verts"])
        self.assertEqual(x["cups"], ["left", "right"])
        self.assertEqual(x["band_map"]["left"], ["B1"])
        self.assertEqual(set(x["band_map"]["right"]), {"B2", "B3", "B4"})
        self.assertIn("不是两件新器型", x["note"])

    def test_registry_130_unchanged(self):
        reg = j("examples/v47/forms/registry_v47.json")
        self.assertEqual(len(reg["cases"]), 130)
        self.assertFalse(any(c["key"] == "zhenyan_cup" for c in reg["cases"]))


class TestPartsSVG(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.S = text("docs/zhenyan_cup/parts.svg")

    def test_two_layers(self):
        self.assertIn('xmlns="http://www.w3.org/2000/svg"', self.S)
        self.assertIn('stroke="#42536b"', self.S)   # 外壳黑线族
        self.assertIn('stroke="#9b5b3d"', self.S)   # 构件赭线
        self.assertGreater(self.S.count("<line"), 1000)
        self.assertIn("铭文只作叠加说明层", self.S)

    def test_no_text_geometry(self):
        for t in ("般若波羅蜜多", "大神咒", "唵嘛呢叭咪吽"):
            self.assertNotIn(t, self.S)


class TestPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.H = text("docs/independent.html")

    def test_page_structure(self):
        for s in ("独立件轨", "INDEP-01", "P1 铭文带", "P2 灰椭圆贴附",
                  "P3 双杯实例", "1440", "2.1972", "留空", "不虚构"):
            self.assertIn(s, self.H)
        self.assertEqual(self.H.count("<canvas"), 1)
        self.assertEqual(self.H.count("data:image/svg+xml;base64,"), 1)
        self.assertEqual(self.H.count("<table"), 3)   # 构件/铭文/轨索引
        for bid in ("p1", "p2", "p3", "spin"):
            self.assertIn('id="%s"' % bid, self.H)

    def test_inline_model_and_parts(self):
        m = re.search(r"const M=(\{.*?\});const P=", self.H, re.S)
        self.assertIsNotNone(m)
        d = json.loads(m.group(1))
        self.assertEqual(len(d["verts"]), 4320)
        pm = re.search(r"const P=(\{.*?\});\n", self.H, re.S)
        self.assertIsNotNone(pm)
        pd = json.loads(pm.group(1))
        self.assertEqual(len(pd["bands"]), 5)
        self.assertGreater(len(pd["ellipse_edges"]), 300)
        self.assertGreater(pd["offset_x"], 100)

    def test_browser_check(self):
        d = j("examples/v54/browser_check.json")
        self.assertTrue(d["passed"])
        c = d["checks"]
        self.assertTrue(c["p1_effective"])
        self.assertTrue(c["p2_effective"])
        self.assertTrue(c["p3_effective"])
        self.assertTrue(c["drag_effective"])
        self.assertTrue(c["stage_in_viewport"])
        self.assertEqual(c["console_errors"], [])

    def test_wired(self):
        with open(os.path.join(ROOT, "Makefile"), encoding="utf-8") as f:
            mk = f.read()
        self.assertIn("independent:", mk)
        self.assertIn("independent", mk[mk.index("all:"):mk.index("all:") + 900])
        self.assertIn("independent.html", text("docs/index.html"))


if __name__ == "__main__":
    unittest.main()
