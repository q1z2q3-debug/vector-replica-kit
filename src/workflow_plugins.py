#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
workflow_plugins.py — 插件接入真实工作流（v2.3，阶段 14/13 生产链路）

用户从 HTML 汇报选择「接入工作流」后的落地：
把 v2.2 三个只在 health_check 里活着的插件，接进**实际 build 调用**。

设计约束（对应上一轮 HTML 写明的代价）：
  - 通过 plugin_kit.call() 动态调用，不改插件自身逻辑
  - **插件失败必须降级**，绝不拖垮主链路：返回 source=fallback 与原因
  - 调用结果写进 manifest（`plugins` / `plugin_routing`），可被校核器与报告复查
  - 降级路径使用与插件同源的内置实现，保证行为一致、可复现

三个接入点：
  阶段 14 入口 → auto-router        （素材类型分类）
  阶段 14 裁判 → adaptive-judge     （判据/门槛/分区/跨参数）
  阶段 13 频域 → spectrum-router    （每条路径的直通/设计路由）
"""
from __future__ import annotations

import os
import sys

import cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plugin_kit  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DEFAULT_JUDGE = {
    "judge": "extract_wire", "gates": {}, "gate_reasons": "插件不可用时的内置默认判据",
    "per_region_judge": [], "cross_param": {"ok": True, "note": "degraded"},
}


def _fallback(reason: str, data: dict) -> dict:
    return {"status": "ok", "source": "fallback", "reason": reason, **data}


def route_reference(image_path: str, root: str = ROOT) -> dict:
    """阶段 14 入口：调用 auto-router 做素材类型分类。"""
    r = plugin_kit.call(root, "auto-router", image_path=image_path)
    if r.get("status") == "ok" and r.get("type"):
        return {"status": "ok", "source": "plugin", "plugin": "auto-router",
                "type": r["type"], "route": r["route"], "metrics": r["metrics"],
                "judge": r.get("judge", "")}
    # 内置降级：与插件同源的暗段统计
    A = cv2.imread(image_path)
    if A is None:
        return _fallback("cannot read image", {"type": "unknown", "route": "none",
                                              "metrics": {}})
    g = cv2.cvtColor(A, cv2.COLOR_BGR2GRAY)
    dark = g < 235
    import numpy as np
    runs = []
    for y in range(0, dark.shape[0], 5):
        xs = np.where(dark[y, :])[0]
        if len(xs) < 2:
            continue
        st, pr = xs[0], xs[0]
        for x in xs[1:]:
            if x - pr > 1:
                runs.append(pr - st + 1)
                st = x
            pr = x
        runs.append(pr - st + 1)
    med = float(np.median(runs)) if runs else 0.0
    big = float((np.array(runs) > 20).mean()) if runs else 0.0
    ratio = float(dark.mean())
    typ = "material_render" if (med > 12 or big > 0.35 or ratio > 0.20) else "line_wire"
    return _fallback(r.get("reason", "plugin unavailable"),
                     {"type": typ, "route": "structure.py" if typ == "material_render"
                      else "trace_lines.py", "metrics": {
                          "median_dark_run_px": round(med, 2),
                          "big_run_ratio": round(big, 4), "dark_ratio": round(ratio, 4)}})


def judge_for(image_path: str, root: str = ROOT) -> dict:
    """阶段 14 裁判：调用 adaptive-judge 得判据、带理由门槛、分区与跨参数重测。"""
    r = plugin_kit.call(root, "adaptive-judge", image_path=image_path)
    if r.get("status") == "ok" and r.get("judge"):
        return {"status": "ok", "source": "plugin", "plugin": "adaptive-judge",
                "material_type": r["material_type"], "judge": r["judge"],
                "gates": r["gates"], "gate_reasons": r["gate_reasons"],
                "operator": r["operator"], "per_region_judge": r["per_region_judge"],
                "cross_param": r["cross_param"]}
    return _fallback(r.get("reason", "plugin unavailable"), dict(DEFAULT_JUDGE))


def spectrum_plan(svg_path: str, root: str = ROOT) -> dict:
    """阶段 13：调用 spectrum-router 得每条路径的直通/设计路由。"""
    r = plugin_kit.call(root, "spectrum-router", svg_path=svg_path)
    if r.get("status") == "ok" and "per_path" in r:
        return {"status": "ok", "source": "plugin", "plugin": "spectrum-router",
                "per_path": r["per_path"], "passthrough": r["passthrough"],
                "design": r["design"], "basis_recommendation": r["basis_recommendation"],
                "K_hint": r["K_hint"], "veto": r["veto"],
                "param_change": r["param_change"]}
    # 内置降级：用同源函数逐路径算
    try:
        from redraw import read_svg
        from spectrum_router import route_path
        _, _, paths = read_svg(svg_path)
        rows = [route_path(q["pts"]) for q in paths]
        return _fallback(r.get("reason", "plugin unavailable"),
                         {"per_path": rows,
                          "passthrough": sum(x["passthrough"] for x in rows),
                          "design": sum(not x["passthrough"] for x in rows),
                          "basis_recommendation": "dct", "K_hint": 5, "veto": 0})
    except Exception as e:
        return _fallback("%s: %s" % (r.get("reason", ""), e),
                         {"per_path": [], "passthrough": 0, "design": 0,
                          "basis_recommendation": "dct", "K_hint": 5, "veto": 0})


def health_check(root: str) -> dict:
    """调用级自检：三个接入点都必须走 plugin 分支且结果自洽。"""
    cases = [
        ("route_reference", "/data/inputs/CMP_20261212022356497_fb9a9354.png",
         lambda: route_reference("/data/inputs/CMP_20261212022356497_fb9a9354.png", root),
         lambda r: r["source"] == "plugin" and r["type"] == "material_render"),
        ("judge_for", "/data/inputs/CMP_20261212022356497_fb9a9354.png",
         lambda: judge_for("/data/inputs/CMP_20261212022356497_fb9a9354.png", root),
         lambda r: r["source"] == "plugin" and bool(r["gates"])
         and bool(r["gate_reasons"]) and len(r["per_region_judge"]) == 3),
        ("spectrum_plan", "out/hex_结构版.svg",
         lambda: spectrum_plan(os.path.join(root, "out/hex_结构版.svg"), root),
         lambda r: r["source"] == "plugin" and len(r["per_path"]) == 34
         and r["veto"] == 0),
    ]
    out = []
    for name, path, fn, ok in cases:
        fp = path if os.path.isabs(path) else os.path.join(root, path)
        if not os.path.exists(fp):
            out.append({"case": name, "skipped": True})
            continue
        try:
            r = fn()
            out.append({"case": name, "source": r["source"], "ok": bool(ok(r)),
                        "plugin": r.get("plugin")})
        except Exception as e:
            out.append({"case": name, "ok": False, "reason": str(e)})
    checked = [c for c in out if not c.get("skipped")]
    return {"ok": len(checked) == 3 and all(c["ok"] for c in checked),
            "cases": out, "reason": "" if len(checked) == 3 else "案例不足 3"}


if __name__ == "__main__":
    import argparse
    import json
    ap = argparse.ArgumentParser(description="工作流插件调用级自检")
    ap.add_argument("--root", default=ROOT)
    a = ap.parse_args()
    r = health_check(a.root)
    print(json.dumps(r, ensure_ascii=False, indent=2))
    print("workflow plugin integration:", "passed" if r["ok"] else "FAILED")
    sys.exit(0 if r["ok"] else 1)
