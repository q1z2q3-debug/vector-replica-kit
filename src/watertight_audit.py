#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
watertight_audit.py — 忠实移植 jfromaniello/lathe (MIT) 的网格拓扑判据。

来源：https://github.com/jfromaniello/lathe @ 21a3aec1dea1
      third_party/external/lathe_src_test_mesh.ts (analyzeMesh / isWatertight)
      third_party/external/lathe_skills_lathe_SKILL.md (参数体系)
许可：MIT（见 third_party/external/LICENCE.lathe 说明与仓库 LICENSE）

原版判据（README）：每个 preset / gallery / 40 个随机设计都必须生成
「closed mesh with consistently outward normals (edges welded by position,
as a slicer sees them)」。本链 47 轮一直用 sha256 单变量与 Chamfer 做外部锚，
**从没判过网格是否闭合、法线是否朝外** —— 正是「外壁线框壳」欠的那把尺子。

移植纪律：按位置焊接（toFixed(4) 等价 round(4)）→ 有向边计数 →
unmatchedEdges / duplicateEdges / degenerate / signed volume > 0，
四项全过才算 watertight。判据一个数不放宽；不通过就如实记 actionable，
绝不改几何去凑绿（B29 / B16）。
"""
from __future__ import annotations

import json
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REG = os.path.join(ROOT, "examples/v47/forms/registry_v47.json")


def build_lathe_mesh(case: dict):
    """由本链 case 的 profile[v, r] + seg + inner_wall 生成回转三角网格。
    与项目主 3D 页同源数据；这里只做拓扑审计，不改写任何交付几何。"""
    prof = case["profile"]
    seg = int(case.get("seg", 48))
    facets = int(case.get("facets", 0) or 0)
    rows = len(prof)
    rmax = max(r for _, r in prof)
    wall = float((case.get("inner_wall") or {}).get("wall_ratio", 0) or 0)

    def ring(v, r):
        out = []
        for j in range(seg):
            a = 2 * math.pi * j / seg
            # 棱器：用外接圆 cos 修正保持尖角（项目既有口径）
            k = math.cos(math.pi / facets) / math.cos(
                (2 * (j % max(1, seg // facets)) + 1) * math.pi / seg
            ) if facets else 1.0
            out.append((r * math.cos(a) * k, r * math.sin(a) * k, v))
        return out

    pos, idx = [], []

    def add_ring(pts):
        base = len(pos)
        pos.extend(pts)
        return base

    def quad(a, b, c, d):
        # a-b 为下层环相邻点，c-d 为上层环相邻点
        idx.extend([(a, b, d), (a, d, c)])

    outer = [add_ring(ring(v, r)) for v, r in prof]
    for i in range(rows - 1):
        for j in range(seg):
            jn = (j + 1) % seg
            quad(outer[i] + j, outer[i] + jn,
                 outer[i + 1] + j, outer[i + 1] + jn)

    if wall > 0:
        inner = [add_ring(ring(v, max(r - wall * rmax, 1e-4)))
                 for v, r in prof]
        for i in range(rows - 1):
            for j in range(seg):
                jn = (j + 1) % seg
                # 内壁反绕序
                quad(inner[i] + jn, inner[i] + j,
                     inner[i + 1] + jn, inner[i + 1] + j)
        # 口沿连接环（顶）+ 底环
        for j in range(seg):
            jn = (j + 1) % seg
            quad(outer[-1] + j, outer[-1] + jn,
                 inner[-1] + j, inner[-1] + jn)
            quad(inner[0] + j, inner[0] + jn,
                 outer[0] + j, outer[0] + jn)
    return pos, idx


def analyze_mesh(pos, idx) -> dict:
    """与 lathe/src/test/mesh.ts::analyzeMesh 逐项对应。"""
    weld, remap = {}, []
    for i, p in enumerate(pos):
        k = "%.4f,%.4f,%.4f" % (p[0], p[1], p[2])
        w = weld.setdefault(k, i)
        remap.append(w)
    edges, degenerate, volume = {}, 0, 0.0
    for a0, b0, c0 in idx:
        a, b, c = remap[a0], remap[b0], remap[c0]
        if a == b or b == c or a == c:
            degenerate += 1
        for u, v in ((a, b), (b, c), (c, a)):
            edges["%s>%s" % (u, v)] = edges.get("%s>%s" % (u, v), 0) + 1
        ax, ay, az = pos[a]
        bx, by, bz = pos[b]
        cx, cy, cz = pos[c]
        volume += (ax * (by * cz - bz * cy)
                   - ay * (bx * cz - bz * cx)
                   + az * (bx * cy - by * cx)) / 6
    unmatched = duplicate = 0
    for k, n in edges.items():
        if n != 1:
            duplicate += 1
        u, v = k.split(">")
        if "%s>%s" % (v, u) not in edges:
            unmatched += 1
    r = {"triangles": len(idx), "unmatchedEdges": unmatched,
         "duplicateEdges": duplicate, "degenerate": degenerate,
         "volume": round(volume, 8)}
    r["watertight"] = (unmatched == 0 and duplicate == 0
                       and degenerate == 0 and volume > 0)
    return r


def audit_registry() -> dict:
    with open(REG, encoding="utf-8") as f:
        cases = json.load(f)["cases"]
    rows, counts = [], {"watertight": 0, "not_watertight": 0}
    reasons = {}
    na = []  # B55/B82：实测剖面轨无 profile，精确登记例外，不放宽成「有值即可」
    for c in cases:
        if not c.get("profile"):
            na.append(c["key"])
            continue
        pos, idx = build_lathe_mesh(c)
        r = analyze_mesh(pos, idx)
        r["key"] = c["key"]
        r["inner_wall"] = bool(c.get("inner_wall"))
        r["seg"] = c.get("seg")
        r["facets"] = c.get("facets") or 0
        counts["watertight" if r["watertight"] else "not_watertight"] += 1
        if not r["watertight"]:
            for k in ("unmatchedEdges", "duplicateEdges", "degenerate"):
                if r[k]:
                    reasons[k] = reasons.get(k, 0) + 1
            if r["volume"] <= 0:
                reasons["volume<=0"] = reasons.get("volume<=0", 0) + 1
        rows.append(r)
    return {"kind": "watertight_audit", "source": "jfromaniello/lathe MIT",
            "method": "edges welded by position (toFixed 4) → directed edges → "
                      "unmatched/duplicate/degenerate/signed volume>0",
            "total": len(rows), "counts": counts, "failure_reasons": reasons,
            "not_applicable": na,
            "na_note": "实测剖面轨无参数化 profile，不参与网格审计（逐件具名）",
            "rows": rows,
            "declaration": ("判据不放宽、不改几何凑绿；不通过项如实登记为"
                            "实体化缺口，外壁线框壳仍按原口径标注")}


if __name__ == "__main__":
    import sys
    d = audit_registry()
    print("watertight", d["counts"], "reasons", d["failure_reasons"])
    sys.exit(0)
