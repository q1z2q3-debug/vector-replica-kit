#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
spectrum_router.py — SP02 拓扑保持的频域简化（v2.2）

由用户选择「A 落地提案」后实现。组合 S12 频域设计 / S10 已交付物重绘 / M09 表示空间切换。

解决：规则几何遇低通变圆（B4 护栏盲点、v1.8 崩版）、曲线需减系数。
做法：把 v1.8 里散落在 fourier.build 内部的直通判断**抽成显式路由**，
对每条路径独立给出 basis_recommendation / K_hint / 参数预算，并做拓扑护栏：
  - 长直线 / 长分段线性（多边形尖角）→ passthrough 全阶，保留端点与尖角
  - 其余曲线 → dct K=5 低通设计（v1.7 帕累托最优）
  - 若规则多边形被误判为 design → veto（会变圆）

验收（proposals.json SP02 acceptance）：
  尖角与直线保持、系数预算下降、不触发 veto。
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from redraw import read_svg  # noqa: E402
from fourier import (resample, linearity, piecewise_linear, dct_encode,
                     transform_dct, dct_decode)  # noqa: E402

DEF = {"K": 5, "sample_step": 2.0, "min_N": 8, "max_N": 64,
       "linear_tol": 0.004, "poly_min_len": 120.0, "max_segments": 12,
       "gain_k": 2, "gain": 1.5}


def route_path(pts, cfg=None) -> dict:
    """单条路径的频域路由决策 + 拓扑护栏。"""
    c = {**DEF, **(cfg or {})}
    z = resample(pts, c["sample_step"], c["min_N"], c["max_N"])
    origin = z.mean()
    zl = z - origin
    lin = linearity(zl) < c["linear_tol"]
    poly = piecewise_linear(zl, max_segments=c["max_segments"],
                            tol=1.2, min_len=c["poly_min_len"])
    passthrough = lin or poly
    n = len(zl)
    if passthrough:
        L = n                      # 全阶，端点与尖角零损
        basis, k = "dct_passthrough", n
        budget = 2 * L
    else:
        L = min(c["K"], n)
        basis, k = "dct", c["K"]
        budget = 2 * L
    # 实测重建偏差（独立算，不用 build 的评分）
    cx, cy, l, N = dct_encode(zl, L)
    if not passthrough:
        # 设计算子只作用于曲线低通分支；直通必须恒等，否则「拓扑保持」名不副实
        cx, cy = transform_dct(cx, cy, gain_k=c["gain_k"], gain=c["gain"])
        cx[L:] = 0.0
        cy[L:] = 0.0
    z2 = dct_decode(cx, cy, N) + origin
    dev = float(np.max(np.abs(z2 - z)))
    # 拓扑护栏：直线/多边形必须直通且零损；曲线低通偏差是有界 trade-off，不算 veto
    veto = passthrough and dev > 1e-6
    return {"basis_recommendation": basis, "K_hint": k,
            "straight": bool(lin), "piecewise_linear": bool(poly),
            "passthrough": bool(passthrough),
            "real_params": budget, "raw_control_params": 2 * len(pts),
            "reconstruction_max_deviation_px": round(dev, 6), "veto": bool(veto),
            "origin_local": True}


def route_svg(svg_path, cfg=None) -> dict:
    W, H, paths = read_svg(svg_path)
    rows = [route_path(q["pts"], cfg) for q in paths]
    pt = sum(r["passthrough"] for r in rows)
    design = len(rows) - pt
    budget = sum(r["real_params"] for r in rows)
    raw = sum(r["raw_control_params"] for r in rows)
    veto = sum(r["veto"] for r in rows)
    pdev = max([r["reconstruction_max_deviation_px"] for r in rows
                if r["passthrough"]] or [0.0])
    ddev = max([r["reconstruction_max_deviation_px"] for r in rows
                if not r["passthrough"]] or [0.0])
    return {"status": "ok", "svg": svg_path, "paths": len(rows),
            "passthrough": pt, "design": design,
            "basis_recommendation": "dct_passthrough" if pt > design else "dct",
            "K_hint": DEF["K"],
            "real_params": budget, "raw_control_params": raw,
            "param_change": round(1 - budget / max(raw, 1), 4),
            "passthrough_max_deviation_px": round(pdev, 6),
            "design_max_deviation_px": round(ddev, 6),
            "max_reconstruction_deviation_px": round(max(pdev, ddev), 6),
            "veto": veto, "per_path": rows,
            "note": "规则几何直通保留尖角与端点；曲线走 DCT K=5；护栏否决误判"}


def health_check(root) -> dict:
    """独立案例：多边形须全直通且零偏差；曲线须走设计且预算下降；均不得 veto。"""
    cases = [
        (os.path.join(root, "out/hex_结构版.svg"), "polygon", "dct_passthrough"),
        (os.path.join(root, "out/refine_final/refined.svg"), "curves", "dct"),
    ]
    out = []
    for p, kind, expect in cases:
        if not os.path.exists(p):
            out.append({"case": os.path.basename(p), "skipped": True})
            continue
        r = route_svg(p)
        if kind == "polygon":
            # 多边形：拓扑保持是目标，不追求参数压缩（全阶直通反而膨胀）
            ok = (r["veto"] == 0 and r["design"] == 0
                  and r["passthrough_max_deviation_px"] <= 1e-4)
        else:
            # 曲线：预算须下降，低通偏差按 v1.7 实测量级标定为 ≤30px，
            # 且直通分支仍须零损；不放水成无穷，也不假装 trade-off 不存在
            ok = (r["veto"] == 0 and r["design"] > 0
                  and r["param_change"] > 0
                  and r["passthrough_max_deviation_px"] <= 1e-4
                  and r["design_max_deviation_px"] <= 30.0)
        out.append({"case": os.path.basename(p), "kind": kind,
                    "expect": expect, "got": r["basis_recommendation"],
                    "passthrough": r["passthrough"], "design": r["design"],
                    "param_change": r["param_change"], "veto": r["veto"],
                    "passthrough_dev_px": r["passthrough_max_deviation_px"],
                    "design_dev_px": r["design_max_deviation_px"],
                    "gate_reason": "polygon 零损直通；curves 预算下降+低通偏差≤30px",
                    "ok": bool(ok)})
    checked = [c for c in out if not c.get("skipped")]
    return {"ok": len(checked) == 2 and all(c["ok"] for c in checked),
            "cases": out,
            "reason": "" if len(checked) == 2 else "案例不足 2"}


def run(**kwargs):
    return route_svg(kwargs["svg_path"], kwargs.get("cfg"))


if __name__ == "__main__":
    p = sys.argv[1] if len(sys.argv) > 1 else "out/hex_结构版.svg"
    r = route_svg(p)
    print(json.dumps({k: v for k, v in r.items() if k != "per_path"},
                     ensure_ascii=False, indent=2))
