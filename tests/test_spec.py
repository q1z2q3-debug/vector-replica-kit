# -*- coding: utf-8 -*-
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from spec import Spec, fmt  # noqa: E402

CFG = os.path.join(os.path.dirname(__file__), "..", "examples", "washbasin", "config.json")


class TestSpec(unittest.TestCase):
    def setUp(self):
        self.s = Spec.from_json(CFG)

    def test_scale_from_anchor(self):
        self.assertAlmostEqual(self.s.scale, 200 / 376, places=6)

    def test_anchor_roundtrip(self):
        self.assertTrue(self.s.check()["anchor_roundtrip"])

    def test_height_chain(self):
        r = self.s.check()["height_chain"]
        self.assertTrue(r["ok"], r)
        self.assertAlmostEqual(r["parts"], r["total"], delta=0.2)

    def test_rim_thickness(self):
        self.assertTrue(self.s.check()["rim_thickness"]["ok"])

    def test_diameter_is_double_radius_scaled(self):
        self.assertAlmostEqual(self.s.D("R_MAX"), 2 * self.s.g("R_MAX") * self.s.scale, delta=0.1)

    def test_fmt(self):
        self.assertEqual(fmt(200.0), "200")
        self.assertEqual(fmt(192.55), "192.6")

    def test_anchor_swap_recomputes_everything(self):
        s2 = Spec(anchor_mm=400.0, anchor_px=376.0, geom=self.s.geom)
        self.assertAlmostEqual(s2.D("R_MAX"), 2 * self.s.D("R_MAX"), delta=0.2)
        self.assertAlmostEqual(s2.scale, 2 * self.s.scale, places=6)


if __name__ == "__main__":
    unittest.main()
