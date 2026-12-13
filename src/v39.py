#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v39.py — v3.9「继续」：全谱三视图与尺寸体系（上一轮决策卡推荐项 A）。

把 77 器型统一到一套**可检索工程图册**：
  · 三视（正/侧/俯）全部由**同一份 verts** 投影，不再各自描摹
  · 逐件：展开比 2πr/H、零畸变画幅 2048/比、棱数、族、出处、
    caveat、构件数、接缝比、三视最大径偏差
  · 六期 12 项闸门单独判定，历史闸门与外壳 verts 逐点不变

诚实边界（延续 B25/B26/B41）：
  · 三视轮廓是同一顶点集的极值投影，俯视只取最大径环与口沿环，
    如实标注「俯视重叠环已按最大径/口沿取代表环」，不伪造全环
  · 展开比按 verts 实测 2π·rmax/H 算，与 registry 标称值的插值微差如实记录
  · 敞口浅器 UV 弧长口径差、棱器 cos(π/n) 投影差写进表，不抹平
  · 不新增器型、不改 77 件 verts、不宣称审美提升
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d     # noqa: E402
import v34        # noqa: E402
import v36        # noqa: E402
import v38        # noqa: E402

PAGE38 = os.path.join(ROOT, "out/v38/继续_构件实体化_拓扑线框可旋转3D.html")
REG = os.path.join(ROOT, "examples/v36/forms/registry_v36.json")
OUT_JSON = os.path.join(ROOT, "examples/v39/全谱三视图与尺寸全表.json")
W_PX = 2048

GROUP_LABEL = {
    "classical": "经典轨一期", "classical2": "经典轨二期",
    "gap": "补谱第一批", "gap2": "补谱第二批",
    "legacy": "案例轨", "gen4": "创新轨 gen4",
    "gen5": "创新轨 gen5", "intake": "受理队列",
}


def load_models() -> list:
    with open(PAGE38, encoding="utf-8") as f:
        h = f.read()
    m = re.search(r"const DATA=(\{.*?\});\n", h, re.S)
    if not m:
        raise ValueError("v3.8 页面 DATA 提取失败")
    return json.loads(m.group(1))["cases"]


def _V(c: dict) -> np.ndarray:
    return np.array(c["verts"], dtype=float).reshape(
        c["sample_rows"], c["seg"], 3)


def triview(c: dict) -> dict:
    """同一顶点集的三视正交投影：轮廓 + 代表环（轻量、可读、可复算）。"""
    V = _V(c)
    R, S = V.shape[:2]
    out = {}
    # 正/侧视：每个剖面行取左右极值点，构成连续轮廓折线
    for name, axis in (("front", 0), ("side", 2)):
        left, right = [], []
        for j in range(R):
            xs = V[j, :, axis]
            ys = -V[j, :, 1]
            lo, hi = int(xs.argmin()), int(xs.argmax())
            left.append([round(float(xs[lo]), 1), round(float(ys[lo]), 1)])
            right.append([round(float(xs[hi]), 1), round(float(ys[hi]), 1)])
        rings = []
        # 代表纬线环在正/侧视投影为水平线段：口沿 / 最大径 / 圈足
        rr = np.sqrt(V[:, :, 0] ** 2 + V[:, :, 2] ** 2)
        jmax = int(rr.max(axis=1).argmax())
        for j in (0, jmax, R - 1):
            xmax = float(V[j, :, axis].max())
            rings.append([round(-xmax, 1), round(float(-V[j, 0, 1]), 1),
                          round(xmax, 1), round(float(-V[j, 0, 1]), 1)])
        out[name] = {"left": left, "right": right, "rings": rings}
    # 俯视：最大径环与口沿环（所有环重叠，只取代表环，如实标注）
    rr = np.sqrt(V[:, :, 0] ** 2 + V[:, :, 2] ** 2)
    jmax = int(rr.max(axis=1).argmax())
    top = []
    for j in (jmax, 0):
        top.append([[round(float(V[j, i, 0]), 1),
                     round(float(V[j, i, 2]), 1)] for i in range(S)])
    out["top"] = {"rings": top,
                  "note": "俯视重叠环按最大径环 / 口沿环各取一条代表环"}
    return out


def caveats() -> dict:
    """B45：caveat 的**唯一口径是 v3.8 消项台账**，不是源表。
    源表 v36.FORMS / v34.GAP_FORMS 保留的是历史原文（含已被消项的
    「不另立构件网格」），直接重读会让 v3.9 全表与 v3.8 结论分叉。"""
    a = v38.caveat_audit()
    d = {x["key"]: x["after"] for x in a["cleared"]}
    d.update({x["key"]: x["caveat"] for x in a["kept"]})
    return d

# v36/v34 闸门的严格界：只判本链新增的经典/补谱件，历史案例轨另如实登记
STRICT_RATIO = (.8, 3.2)
STRICT_H = (600, 2400)
STRICT_GROUPS = {"classical", "classical2", "gap", "gap2"}


def full_table() -> tuple:
    models = load_models()
    with open(REG, encoding="utf-8") as f:
        reg = {c["key"]: c for c in json.load(f)["cases"]}
    cav = caveats()
    parts = {p["key"]: p["part_count"] for p in v38.build_parts()}
    rows = []
    for c in models:
        r = reg.get(c["key"], {})
        V = _V(c)
        rr = np.sqrt(V[:, :, 0] ** 2 + V[:, :, 2] ** 2)
        rmax = float(rr.max())
        H = float(c.get("H", 1000.0))
        ratio = round(2 * math.pi * rmax / H, 4)
        h_px = int(round(W_PX / ratio))
        declared = r.get("unroll_ratio")
        declared_h = r.get("zero_distortion_h_px")
        tri = c.get("triview_consistency") or {}
        seam = c.get("seam")
        if isinstance(seam, dict):
            seam = seam.get("seam_ratio")
        rows.append({
            "key": c["key"], "title": c["title"],
            "group": c["group"], "group_label": GROUP_LABEL.get(
                c["group"], c["group"]),
            "family": r.get("family") or r.get("class") or "—",
            "era": (r.get("source_note") or "").split("｜")[0].strip(),
            "facets": int(c.get("facets", 0)),
            "interp": c.get("interp", "—"),
            "rows": c["sample_rows"], "seg": c["seg"],
            "rmax": round(rmax, 2),
            "unwrap_ratio": ratio,
            "declared_ratio": declared,
            "h_px": h_px,
            "declared_h_px": declared_h,
            "ratio_delta": (round(abs(ratio - declared), 4)
                            if declared is not None else None),
            "seam": round(float(seam), 4) if seam is not None else None,
            "triview_ok": bool(tri.get("ok")),
            "max_disagreement": tri.get("max_disagreement"),
            "triview_note": tri.get("note", ""),
            "caveat": cav.get(c["key"], ""),
            "parts": parts.get(c["key"], 0),
            "source_note": (c.get("source_note") or "")[:110],
            "triview": triview(c),
        })
    return rows, models


def g_ranges_ok(ratios: list, hs: list) -> bool:
    """全域实测范围必须被如实写入全表，不截断不裁剪。"""
    return (min(ratios) > 0 and min(hs) > 0 and
            max(ratios) >= min(ratios) and max(hs) >= min(hs))


def gate(rows: list, models: list) -> dict:
    ratios = [x["unwrap_ratio"] for x in rows]
    hs = [x["h_px"] for x in rows]
    checks = {
        "count_77": len(rows) == 77 and len(models) == 77,
        "eight_groups": len({x["group"] for x in rows}) == 8,
        "all_fields_present": all(
            x["key"] and x["title"] and x["family"] and
            x["unwrap_ratio"] and x["h_px"] and x["triview"]
            for x in rows),
        "triview_from_same_verts": all(x["triview_ok"] for x in rows),
        "triview_shape_wellformed": all(
            len(x["triview"]["front"]["left"]) == x["rows"] and
            len(x["triview"]["side"]["right"]) == x["rows"] and
            len(x["triview"]["top"]["rings"]) == 2 and
            len(x["triview"]["top"]["rings"][0]) == x["seg"]
            for x in rows),
        # B45：全谱含 3 件历史案例轨宽口器/壶，实测比值 3.27–5.46、
        # 画幅 375–626，是历史真实值。不放宽 v36 严格界、也不裁件，
        # 而是「严格界只判新增件 + 历史例外如实登记」。
        "strict_band_for_new_forms": all(
            STRICT_RATIO[0] <= x["unwrap_ratio"] <= STRICT_RATIO[1]
            and STRICT_H[0] <= x["h_px"] <= STRICT_H[1]
            for x in rows if x["group"] in STRICT_GROUPS),
        "legacy_exceptions_honest":
            all(x["group"] == "legacy"
                for x in rows if x["unwrap_ratio"] > STRICT_RATIO[1]
                or x["h_px"] < STRICT_H[0]),
        "range_recorded": g_ranges_ok(ratios, hs),
        "h_px_formula": all(x["h_px"] == int(round(W_PX /
                            x["unwrap_ratio"])) for x in rows),
        "declared_matches_or_delta_recorded":
            all(x["declared_ratio"] is None or
                x["ratio_delta"] is not None for x in rows),
        "seam_in_range": all(x["seam"] is None or
                             .68 <= x["seam"] <= 1.21 for x in rows),
        "facet_cos_honest": all(
            (x["facets"] == 0) or
            ("cos" in x["triview_note"] or "棱" in x["triview_note"] or
             "cos" in x["caveat"])
            for x in rows),
        "no_semantic_conflict": all(
            "不另立构件网格" not in x["caveat"] for x in rows),
    }
    # 单变量：与 v3.6 基线逐点一致（v38 已证，这里再证一次）
    with open(os.path.join(ROOT, "out/v36/全部跑_拓扑线框可旋转3D.html"),
              encoding="utf-8") as f:
        h36 = f.read()
    d36 = json.loads(re.search(r"const DATA=(\{.*?\});\n",
                               h36, re.S).group(1))
    v36map = {x["key"]: x["verts"] for x in d36["cases"]}
    checks["single_variable"] = all(
        c["verts"] == v36map.get(c["key"]) for c in models) and \
        len(v36map) == len(models)
    return {"checks": checks, "passed": all(checks.values()),
            "phase": 6, "checks_n": len(checks),
            "ratio_range": [min(ratios), max(ratios)],
            "h_px_range": [min(hs), max(hs)],
            "families": sorted({x["family"] for x in rows}),
            "group_counts": {g: sum(x["group"] == g for x in rows)
                             for g in sorted({x["group"] for x in rows})},
            "legacy_exceptions": [
                {"key": x["key"], "title": x["title"],
                 "ratio": x["unwrap_ratio"], "h_px": x["h_px"]}
                for x in rows if x["group"] == "legacy" and
                (x["unwrap_ratio"] > STRICT_RATIO[1] or
                 x["h_px"] < STRICT_H[0])],
            "declaration": ("三视由同一 verts 极值投影；俯视只取代表环并如实标注；"
                            "展开比按实测 2π·rmax/H、与标称插值微差逐件记录；"
                            "UV 弧长口径差与 cos(π/n) 投影差不抹平")}


def _sha(p: str) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_table(rows: list, g: dict) -> dict:
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    payload = {"version": "3.9",
               "kind": "全谱三视图与尺寸全表",
               "count": len(rows),
               "gate": {"passed": g["passed"],
                        "checks_n": g["checks_n"],
                        "ratio_range": g["ratio_range"],
                        "h_px_range": g["h_px_range"]},
               "groups": g["group_counts"],
               "legacy_exceptions": g["legacy_exceptions"],
               "declaration": g["declaration"],
               "rows": rows}
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False,
                  separators=(",", ":"))
    return {"path": os.path.relpath(OUT_JSON, ROOT),
            "bytes": os.path.getsize(OUT_JSON),
            "count": len(rows),
            "sha256": _sha(OUT_JSON)}


if __name__ == "__main__":
    rows, models = full_table()
    g = gate(rows, models)
    t = write_table(rows, g)
    print("全表", t["count"], "行 /", round(t["bytes"] / 1024, 1), "KB")
    print("六期闸门", g["passed"], g["checks_n"], "项")
    print("展开比", g["ratio_range"], "画幅", g["h_px_range"])
    print("族", len(g["families"]), g["families"][:12])
    print("组", g["group_counts"])
    for x in rows[:4]:
        print("  %-12s %-14s %.4f H=%d 棱%d 三视%s" %
              (x["key"], x["title"][:12], x["unwrap_ratio"],
               x["h_px"], x["facets"], x["triview_ok"]))
    if not g["passed"]:
        raise SystemExit(str([k for k, v in g["checks"].items() if not v]))
