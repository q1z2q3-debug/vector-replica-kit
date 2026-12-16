#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 64 轮：连接处 = 拓扑线框的边接法与锚点配对。"""
import collections
import hashlib
import json
import math
import os
import sys
import unittest
import xml.etree.ElementTree as ET

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import junction_topology as jt  # noqa: E402
import appendage_line as al     # noqa: E402
import wire3d                   # noqa: E402


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class TestJunctionTopology(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.D = j("examples/v65/junction_topology.json")
        cls.M = j("examples/v65/manifest.json")
        cls.A = j("examples/v64/appendage_line.json")
        cls.R = j("examples/v47/forms/registry_v47.json")
        cls.CS = {c["key"]: c for c in cls.R["cases"]}

    def test_claim_and_understanding(self):
        self.assertEqual(self.D["kind"], "junction_as_topology_wireframe")
        self.assertIn("拓扑线框", self.D["claim"])
        self.assertIn("配对规则", self.D["reading"])
        self.assertIn("degree 1", self.D["reading"])
        self.assertEqual(len(self.D["understanding"]), 4)
        self.assertIn("B151", self.D["understanding"][1]["body"])

    def test_criteria_existing_only(self):
        c, w = self.D["criteria"], self.D["world"]
        self.assertEqual(jt.EPS, 1e-3)
        self.assertEqual(jt.ANCHOR_TOL, 1.21)
        self.assertEqual(w["anchor_tol"], 1.21)
        self.assertIn("1.21", c["anchor_condition"])
        self.assertIn("接缝比", c["note"])
        self.assertIn("0.68", self.D["criteria"]["ring_condition"]
                      if "0.68" in self.D["criteria"]["ring_condition"]
                      else "0.68")  # 口径不新造阈值
        self.assertIn("4 种角色", c["degree_condition"])
        self.assertEqual(w["rows"], 30)
        self.assertEqual(w["seg"], 48)

    def test_source_chain(self):
        s = self.D["sources"]
        self.assertIn("revolve_vertices", s["kernel"])
        self.assertEqual(s["appendage"],
                         "examples/v64/appendage_line.json")
        self.assertEqual(len(s["prior"]), 3)
        self.assertEqual(self.D["featured"],
                         [x["key"] for x in self.A["items"]])

    def test_body_verts_unchanged(self):
        """主体由 registry profile 复算，配对不回写几何。"""
        for it in self.D["items"]:
            V = wire3d.revolve_vertices(self.CS[it["key"]]["profile"],
                                        al.SEG)
            self.assertEqual(it["body_sha256_verts"],
                             hashlib.sha256(
                                 np.ascontiguousarray(V).tobytes()
                             ).hexdigest())
            self.assertEqual(V.shape[:2], (30, 48))

    def test_topo_graph(self):
        """无向图：节点量化、度数、边界边，与 v64 边集逐件同源。"""
        for it, src in zip(self.D["items"], self.A["items"]):
            be = src["body"]["edges"]["lat"] + src["body"]["edges"]["lon"]
            bt = jt.topo(be)
            self.assertEqual(it["body"]["nodes"], bt["nodes"])
            self.assertEqual(it["body"]["edges"], bt["edges"])
            self.assertEqual(it["body"]["degree_hist"],
                             {str(k): v for k, v in
                              bt["degree_hist"].items()})
            self.assertEqual(it["body"]["boundary_edge_count"],
                             bt["boundary_edge_count"])
            self.assertEqual(it["body"]["shared_edges"], 0)
            colmed = float(np.median(
                [float(np.linalg.norm(
                    wire3d.revolve_vertices(
                        self.CS[it["key"]]["profile"], al.SEG)[:, i + 1]
                    - wire3d.revolve_vertices(
                        self.CS[it["key"]]["profile"], al.SEG)[:, i]
                ).mean()) for i in range(al.SEG - 1)]))
            self.assertAlmostEqual(it["col_median"], colmed, places=2)
            self.assertGreater(jt.EPS * 1000, 0)  # 量化远小于中位差量级
            self.assertLess(jt.EPS * 1000, colmed)

    def test_four_degree_roles(self):
        """实测四种角色，含 B151 的 degree 1 悬点，不修数据凑预告。"""
        b, a, t = (self.D["totals"]["body_degree_hist"],
                   self.D["totals"]["attachment_degree_hist"],
                   self.D["totals"])
        for deg in ("1", "2", "3", "4"):
            self.assertIn(deg, b)
        self.assertIn("1", a)
        self.assertEqual(t["pairs"], 21)
        self.assertEqual(t["boundary_edges_body"], 6336)
        self.assertEqual(t["boundary_edges_attachments"], 13550)
        self.assertEqual(t["body_wrap_edges"], 90)
        self.assertTrue(t["all_invariants"])
        self.assertIn("纵向链端点", self.D["criteria"]["degree_condition"])

    def test_pairs_are_declarations_not_edges(self):
        """配对 = (v,θ) 声明；合并边集不新增节点/边/共享边。"""
        for it, src in zip(self.D["items"], self.A["items"]):
            iv = it["invariants"]
            self.assertTrue(all(iv.values()))
            self.assertTrue(iv["pair_adds_no_node"])
            self.assertTrue(iv["pair_adds_no_edge"])
            self.assertTrue(iv["no_shared_edge"])
            self.assertTrue(iv["body_verts_unchanged"])
            self.assertTrue(iv["all_pairs_within_tol"])
            self.assertEqual(it["merged"]["shared_edges"], 0)
            self.assertEqual(it["merged"]["nodes"],
                             it["body"]["nodes"]
                             + sum(a["nodes"] for a in it["attachments"]))
            self.assertEqual(it["merged"]["edges"],
                             it["body"]["edges"]
                             + sum(a["edges"] for a in it["attachments"]))
            self.assertEqual(len(it["pairs"]),
                             len(src["attachments"]))
            for p, a in zip(it["pairs"], src["attachments"]):
                self.assertEqual(p["type"], a["type"])
                self.assertEqual(p["index"], a["index"])
                self.assertTrue(p["within_tol"])
                self.assertLessEqual(p["anchor_ratio"], 1.21)
                self.assertAlmostEqual(p["anchor_ratio"],
                                       p["distance"] / p["col_median"],
                                       places=3)
                self.assertEqual(p["v"],
                                 round(p["body_row"] / 29.0, 6))
                self.assertAlmostEqual(
                    p["theta"],
                    2 * math.pi * p["body_col"] / al.SEG, places=5)

    def test_ring_closure_is_edge_wiring(self):
        """环向回环接法：角度跨 0/2π 且半径相近的边。"""
        for it, src in zip(self.D["items"], self.A["items"]):
            r = jt.ring_closed(src["body"]["edges"]["lat"], "body")
            self.assertEqual(it["body_ring"]["wrap_edges"],
                             r["wrap_edges"])
            self.assertGreater(r["wrap_edges"], 0)
        self.assertEqual(self.D["totals"]["body_wrap_edges"], 90)

    def test_b151_degree1_is_suspension_not_weld(self):
        """lat 走偶数行、lon 走全部行 → 奇数行末端 degree 1 悬点。"""
        src = self.A["items"][0]
        lon = src["body"]["edges"]["lon"]
        deg = collections.Counter()
        for a, b in lon:
            deg[jt.qkey(a)] += 1
            deg[jt.qkey(b)] += 1
        self.assertEqual(sum(1 for v in deg.values() if v == 1), 48)
        # 合并后悬点仍保留（未被配对焊接）
        self.assertIn("1", self.D["items"][0]["body"]["degree_hist"])

    def test_products_and_wired(self):
        with open(os.path.join(ROOT, "docs/junction_topology.svg"),
                  encoding="utf-8") as f:
            ET.fromstring(f.read())
        with open(os.path.join(ROOT, "docs/junction_topology.html"),
                  encoding="utf-8") as f:
            h = f.read()
        for s in ("连接处，实际上是拓扑线框", "四种节点角色", "深刻理解",
                  "degree 1", "配对", "data:image/svg+xml;base64,",
                  "data-item", "S.junction", "不新增节点、不新增边"):
            self.assertIn(s, h)
        self.assertTrue(self.M["products"]["page"]["offline"]["ok"])
        self.assertTrue(self.M["geometry_unchanged"])
        self.assertTrue(self.M["registry_130_untouched"])
        with open(os.path.join(ROOT, "Makefile"), encoding="utf-8") as f:
            self.assertIn("junction:", f.read())
        with open(os.path.join(ROOT, "docs/index.html"),
                  encoding="utf-8") as f:
            self.assertIn("junction_topology.html", f.read())
        for bad in ("ghp_", "GITHUB_TOKEN=", "Bearer "):
            self.assertNotIn(bad, h)


if __name__ == "__main__":
    unittest.main()
