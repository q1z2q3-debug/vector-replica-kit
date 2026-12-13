#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""auto_router 插件 — 由 self_direct.breakthrough() 生成并注册。

把 v1.8 阶段 14 里一次性的「素材类型路由」抽成可复用、可自检的插件：
输入一张参考图，用连续暗段统计判定它是线框图还是材质渲染图，
从而决定后续该用 extract_wire 骨架路线还是 split_judge 结构拟合路线。
"""
import cv2
import numpy as np


def classify(image_path, thresh=235):
    A = cv2.imread(image_path)
    if A is None:
        return {"status": "error", "reason": "cannot read " + str(image_path)}
    g = cv2.cvtColor(A, cv2.COLOR_BGR2GRAY)
    dark = (g < thresh)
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
    runs = np.array(runs, float)
    med = float(np.median(runs)) if len(runs) else 0.0
    big = float((runs > 20).mean()) if len(runs) else 0.0
    ratio = float(dark.mean())
    # 实证阈值：线框图中位暗段 1-3px；材质渲染图中位 32px、>20px 占 55.7%
    typ = "material_render" if (med > 12 or big > 0.35 or ratio > 0.20) else "line_wire"
    return {"status": "ok", "type": typ,
            "route": "structure.py" if typ == "material_render" else "trace_lines.py",
            "metrics": {"median_dark_run_px": round(med, 2),
                        "big_run_ratio": round(big, 4),
                        "dark_ratio": round(ratio, 4)},
            "judge": "dark-run statistics; empirical thresholds from REPORT.md"}


def run(**kwargs):
    return classify(kwargs["image_path"], kwargs.get("thresh", 235))


def health_check(root):
    """两个已标注案例必须被正确分类，否则插件不算可用。"""
    cases = [
        ("/data/inputs/CMP_20261211233804397_8214e8c2.png", "line_wire"),
        ("/data/inputs/CMP_20261212022356497_fb9a9354.png", "material_render"),
    ]
    out = []
    import os
    for p, expect in cases:
        if not os.path.exists(p):
            out.append({"case": os.path.basename(p), "skipped": True})
            continue
        r = classify(p)
        out.append({"case": os.path.basename(p), "expect": expect,
                    "got": r.get("type"), "ok": r.get("type") == expect,
                    "metrics": r.get("metrics")})
    checked = [c for c in out if not c.get("skipped")]
    return {"ok": bool(checked) and all(c["ok"] for c in checked),
            "cases": out, "reason": "" if checked else "no reference cases available"}
