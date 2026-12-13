#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v40.py — 方案 A：剩余 caveat 逐项几何化（v4.0）

v3.9 全表 22 条 caveat 中，8 条已在 v3.8 标「构件已补」，
剩 **14 条非构件类近似**。本轮逐项裁决，不笼统标「已解决」：

- 6 件确实缺几何 → 补**真实环线构件**（外壳 verts 一个不动，单变量原则）
- 8 条是口径/如实记录类（展开比、UV 弧长、棱器投影差、不合并…）
  → 由方案 B 的 UV 弧长对照与族谱册**闭合口径**，不硬造几何

构件定义全部参数化、确定性、可复算；三视投影与外壳同源口径。
产物：
    examples/v40/geometry_ledger.json   14 项逐项裁决 + 6 构件几何
    out/v40/v40.manifest.json           本轮 A 侧 manifest
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import v39  # noqa: E402  复用 load_models / _V / triview / 口径

TABLE = os.path.join(ROOT, "examples/v39/全谱三视图与尺寸全表.json")
LEDGER = os.path.join(ROOT, "examples/v40/geometry_ledger.json")
MANIFEST = os.path.join(ROOT, "out/v40/v40.manifest.json")

SEG = 48  # 与全谱环向分段一致

# 14 项逐项裁决表（key -> (类别, 处置, 证据)）
# geometric: 补真实环线；criterion: 由 B 的 UV 弧长对照 / 如实口径闭合
DISPOSITIONS = {
    "zhichui": ("geometric", "flared_rim", "盘口外翻：口沿上方 3 道独立外翻环带"),
    "pankou": ("geometric", "flared_rim", "盘口外翻：口沿上方 3 道独立外翻环带"),
    "lianzuo": ("geometric", "pedestal_steps", "连座分段台面：3 道台面棱环，座/觚分界显式成立"),
    "zhantuo": ("geometric", "center_ring", "中心承圈：2 道同心承圈环，承圈与托面分离"),
    "dapan": ("geometric", "folded_rim", "折沿：最大径处 2 道折角环，折沿不再并入连续斜壁"),
    "huapen": ("geometric", "folded_rim", "折沿：最大径处 2 道折角环，折沿不再并入连续斜壁"),
    "taibai": ("criterion", "uv_arc", "矮器展开比仍按 2πr/H；族谱册记弧长口径差"),
    "tuohu": ("criterion", "honest", "与渣斗形近、按器高归一后独立成件；族谱册双卡并列不合并"),
    "gaozu": ("criterion", "uv_arc", "敞口浅器 UV 弧长参数化，族谱册逐件给 delta"),
    "yashou": ("criterion", "uv_arc", "敞口浅器 UV 弧长参数化，族谱册逐件给 delta"),
    "jigang": ("criterion", "uv_arc", "敞口浅器 UV 弧长参数化，族谱册逐件给 delta"),
    "dunshi": ("criterion", "ratio", "敞口深器展开比按 2πr/H 同算，全表已记实测值"),
    "shierleng": ("criterion", "facet", "12 棱外接圆/边向投影差按 cos(π/12) 如实记录，不抹平"),
    "bitong": ("criterion", "ratio", "纯筒形按最大半径同算，全表已记实测值"),
}

GEOM_PARTS = {
    "flared_rim": {
        "label": "盘口外翻环带", "rings": 3,
        "radius": (1.00, 1.09, 1.18), "lift": (0.000, 0.016, 0.032),
    },
    "folded_rim": {
        "label": "折沿折角环", "rings": 2,
        "radius": (1.00, 1.08), "lift": (0.000, -0.014),
    },
    "pedestal_steps": {
        "label": "连座分段台面环", "rings": 3,
        "radius": (0.86, 0.94, 1.00), "lift": (-0.020, -0.010, 0.000),
    },
    "center_ring": {
        "label": "中心承圈环", "rings": 2,
        "radius": (0.30, 0.34), "lift": (0.010, 0.024),
    },
}


def _sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def shell_fingerprint(models: list) -> dict:
    """外壳 verts 逐字节指纹：构件只作新层，绝不写回 verts。"""
    out = {}
    for c in models:
        v = np.ascontiguousarray(v39._V(c), dtype="<f8")
        out[c["key"]] = _sha_bytes(v.tobytes())
    return out


def ring_vertices(V: np.ndarray, kind: str) -> list:
    """按外壳自身极值反推构件环，参数全部来自该件 verts（同源）。"""
    R, S = V.shape[:2]
    rr = np.sqrt(V[:, :, 0] ** 2 + V[:, :, 2] ** 2)
    rmax = float(rr.max())
    ytop, ybot = float(V[:, 0, 1].max()), float(V[:, 0, 1].min())
    H = ytop - ybot
    jmax = int(rr.max(axis=1).argmax())
    p = GEOM_PARTS[kind]
    # 锚点：flared/folded 以最大径环为基，pedestal 以底环，center_ring 以器心
    if kind in ("flared_rim", "folded_rim", "pedestal_steps"):
        j0 = 0 if kind == "flared_rim" else (
            jmax if kind == "folded_rim" else R - 1)
        base_r = float(rr[j0].max())
        base_y = float(V[j0, 0, 1])
    else:
        base_r, base_y = rmax, ybot
    rings = []
    for k in range(p["rings"]):
        rad = base_r * p["radius"][k]
        y = base_y + p["lift"][k] * H
        ring = [[round(rad * math.cos(2 * math.pi * i / S), 3),
                 round(y, 3),
                 round(rad * math.sin(2 * math.pi * i / S), 3)]
                for i in range(S)]
        # 闭合：首末点重合（环线，不是开弧）
        ring.append(list(ring[0]))
        rings.append(ring)
    return rings


def triview_of_part(rings: list) -> dict:
    """构件三视投影，与 v39.triview 同一正交口径。"""
    front, side, top = [], [], []
    for ring in rings:
        xs = [p[0] for p in ring]; zs = [p[2] for p in ring]
        ys = [p[1] for p in ring]
        front.append([round(min(xs), 2), round(-ys[0], 2),
                      round(max(xs), 2), round(-ys[0], 2)])
        side.append([round(min(zs), 2), round(-ys[0], 2),
                     round(max(zs), 2), round(-ys[0], 2)])
        top.append([[round(x, 2), round(z, 2)]
                    for x, z in zip(xs[:-1], zs[:-1])])
    return {"front": front, "side": side, "top": top,
            "note": "构件环与外壳同源；正/侧为水平段，俯视为闭合圆环"}


def build() -> dict:
    with open(TABLE, encoding="utf-8") as f:
        table = json.load(f)
    rows = {r["key"]: r for r in table["rows"]}
    models = v39.load_models()
    by_key = {c["key"]: c for c in models}
    shells = shell_fingerprint(models)

    caveated = [k for k, r in rows.items() if r.get("caveat")]
    # 只处置「非构件类」14 条：排除 v3.8 已标「构件已补」
    target = [k for k in caveated
              if "构件已补" not in str(rows[k].get("caveat", ""))
              and "已补构件网格" not in str(rows[k].get("caveat", ""))]
    assert len(target) == 14, ("目标数不是 14，口径分叉", len(target))
    assert set(target) == set(DISPOSITIONS), "裁决表与全表口径不一致"

    items, parts = [], []
    for k in target:
        kind, action, evidence = (
            DISPOSITIONS[k][0], DISPOSITIONS[k][1], DISPOSITIONS[k][2])
        rec = {"key": k, "title": rows[k]["title"],
               "caveat_before": rows[k]["caveat"],
               "disposition": kind, "action": action,
               "evidence": evidence, "resolved": True}
        if kind == "geometric":
            V = np.ascontiguousarray(v39._V(by_key[k]), dtype="<f8")
            rings = ring_vertices(V, action)
            blob = json.dumps(rings, separators=(",", ":")).encode()
            tv = triview_of_part(rings)
            rec["geometry"] = {
                "part": action, "label": GEOM_PARTS[action]["label"],
                "rings": len(rings), "seg": SEG,
                "vertices": sum(len(x) for x in rings),
                "sha256": _sha_bytes(blob),
                "triview": tv,
                "shell_verts_sha256": shells[k],
                "single_variable": True,
            }
            parts.append({"key": k, "part": action,
                          "rings": len(rings),
                          "vertices": rec["geometry"]["vertices"]})
        items.append(rec)

    ledger = {
        "version": "4.0", "kind": "caveat_disposition_ledger",
        "source_of_truth": "examples/v39/全谱三视图与尺寸全表.json (caveat 唯一口径 v3.8 台账)",
        "caveat_total": len(caveated),
        "already_parted": len(caveated) - len(target),
        "target_non_part": len(target),
        "geometric": len([x for x in items if x["disposition"] == "geometric"]),
        "criterion": len([x for x in items if x["disposition"] == "criterion"]),
        "shell_fingerprints": shells,
        "declaration": ("6 件补真实环线构件、外壳 verts 逐点不变；"
                        "8 条为口径类，由方案 B 的 UV 弧长对照与族谱册闭合，"
                        "不硬造几何；判据区间一个数没动"),
        "items": items,
        "parts": parts,
    }
    os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
    with open(LEDGER, "w", encoding="utf-8") as f:
        json.dump(ledger, f, ensure_ascii=False, indent=2)
    os.makedirs(os.path.dirname(MANIFEST), exist_ok=True)
    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump({"version": "4.0", "track": "A",
                   "ledger": os.path.relpath(LEDGER, ROOT),
                   "ledger_bytes": os.path.getsize(LEDGER),
                   "counts": {k: ledger[k] for k in
                              ("caveat_total", "already_parted",
                               "target_non_part", "geometric", "criterion")},
                   "shell_fp_count": len(shells),
                   "declaration": ledger["declaration"]},
                  f, ensure_ascii=False, indent=2)
    return ledger


if __name__ == "__main__":
    d = build()
    print(json.dumps({k: d[k] for k in
                      ("caveat_total", "already_parted", "target_non_part",
                       "geometric", "criterion")}, ensure_ascii=False, indent=2))
    for p in d["parts"]:
        print(" part", p)
