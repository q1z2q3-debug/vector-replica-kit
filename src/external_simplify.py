#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
external_simplify.py — 忠实移植 mourner/simplify-js (BSD-2-Clause)。

来源：https://github.com/mourner/simplify-js @ 0777f8ac6f81
      third_party/external/simplify.js + LICENSE.simplify
算法：radial-distance 预处理 + Ramer-Douglas-Peucker，tolerance 为平方距离阈值口径
      （sqTolerance = tolerance²），highest_quality=True 时跳过径向预处理。

为什么需要外部内核：本链既有 spectrum_router 是**频域**简化（截断傅里叶系数），
对多边形尖角有效，但对 30 点形制剖面/三视 polyline 没有**空域、带保证偏差**的
简化能力。RDP 给出的是「每点到保留线段的距离 ≤ tolerance」的硬上界，
可与 Chamfer/Hausdorff 形成互补的双口径（O9 表示空间切换 / O8 输入来源切换）。

移植纪律：函数结构、距离公式、递归顺序与 JS 原版逐行对应，不做「优化」改写；
跨语言一致性由 verify_js_parity() 用 node 加载原版 simplify.js 对同一批点实跑比对。
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = os.path.join(ROOT, "third_party/external/simplify.js")


def get_sq_dist(p1, p2) -> float:
    return (p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2


def get_sq_seg_dist(p, p1, p2) -> float:
    x, y = p1[0], p1[1]
    dx, dy = p2[0] - x, p2[1] - y
    if dx != 0 or dy != 0:
        t = ((p[0] - x) * dx + (p[1] - y) * dy) / (dx * dx + dy * dy)
        if t > 1:
            x, y = p2[0], p2[1]
        elif t > 0:
            x += dx * t
            y += dy * t
    return (p[0] - x) ** 2 + (p[1] - y) ** 2


def simplify_radial_dist(points, sq_tolerance: float):
    prev = points[0]
    out = [prev]
    point = prev
    for p in points[1:]:
        point = p
        if get_sq_dist(p, prev) > sq_tolerance:
            out.append(p)
            prev = p
    if prev is not point:
        out.append(point)
    return out


def simplify_dp_step(points, first, last, sq_tolerance, simplified):
    max_sq = sq_tolerance
    index = None
    for i in range(first + 1, last):
        sq = get_sq_seg_dist(points[i], points[first], points[last])
        if sq > max_sq:
            index, max_sq = i, sq
    if max_sq > sq_tolerance and index is not None:
        if index - first > 1:
            simplify_dp_step(points, first, index, sq_tolerance, simplified)
        simplified.append(points[index])
        if last - index > 1:
            simplify_dp_step(points, index, last, sq_tolerance, simplified)


def simplify_douglas_peucker(points, sq_tolerance: float):
    last = len(points) - 1
    simplified = [points[0]]
    simplify_dp_step(points, 0, last, sq_tolerance, simplified)
    simplified.append(points[last])
    return simplified


def simplify(points, tolerance: float = 1.0, highest_quality: bool = False):
    """points: [(x, y)]；返回同构的简化点列。"""
    if len(points) <= 2:
        return list(points)
    sq = tolerance * tolerance if tolerance is not None else 1.0
    pts = list(points) if highest_quality else simplify_radial_dist(points, sq)
    return simplify_douglas_peucker(pts, sq)


def hausdorff(a, b) -> float:
    """双向点到**折线**最近距离的上确界（B110 修正）。

    RDP 保证的是「每点到保留线段的距离 ≤ tolerance」，
    用点到点集距离去量会把 0.0035 误读成 0.173（383 项假违规）。
    改为逐段 get_sq_seg_dist（与 JS 原版同一距离函数），
    判据数值与放宽系数一律不动，只修测量器自身的尺度。
    """
    def p2poly(p, poly):
        return min(get_sq_seg_dist(p, poly[i], poly[i + 1]) ** 0.5
                   for i in range(len(poly) - 1))
    return max(max(p2poly(p, b) for p in a),
               max(p2poly(p, a) for p in b))


def verify_js_parity(samples: list, tolerances=(0.002, 0.005, 0.01)) -> dict:
    """用 node 加载原版 simplify.js，对同一批点实跑，逐点比对（跨语言真跑，不靠注释自证）。"""
    js = """
const simplify = require(%s);
const data = JSON.parse(process.argv[1]);
const out = [];
for (const s of data.samples) {
  const pts = s.map(p => ({x: p[0], y: p[1]}));
  for (const t of data.tolerances) {
    out.push(simplify(pts, t).map(p => [p.x, p.y]));
  }
}
process.stdout.write(JSON.stringify(out));
""" % json.dumps(JS)
    payload = json.dumps({"samples": samples, "tolerances": list(tolerances)})
    p = subprocess.run(["node", "-e", js, payload], capture_output=True,
                       text=True, timeout=120)
    if p.returncode != 0:
        raise RuntimeError("node parity 失败: %s" % p.stderr[-400:])
    js_out = json.loads(p.stdout)
    k = 0
    mismatches = []
    for s in samples:
        for t in tolerances:
            py = simplify(s, t)
            jv = [tuple(x) for x in js_out[k]]
            k += 1
            if len(py) != len(jv) or any(
                    abs(a[0] - b[0]) > 1e-12 or abs(a[1] - b[1]) > 1e-12
                    for a, b in zip(py, jv)):
                mismatches.append({"n": len(s), "tol": t,
                                   "py": len(py), "js": len(jv)})
    return {"ok": not mismatches, "compared": k, "mismatches": mismatches,
            "source": "node + third_party/external/simplify.js"}


if __name__ == "__main__":
    r = verify_js_parity([[(i / 29, 0.36 + 0.02 * math.sin(i / 3))
                           for i in range(30)]])
    print("JS 一致性", r)
    sys.exit(0 if r["ok"] else 1)
