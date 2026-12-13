# -*- coding: utf-8 -*-
"""
trace_glyphs.py — 把参考图上的题字/小字逐笔描摹成矢量路径

为什么不直接用字体替换：书法题字的笔锋、连带、收笔是字形的一部分，
字体替换会「像但不是那个字」。描摹保留笔迹，同时产物仍是可编辑路径。
"""
from __future__ import annotations

import cv2
import numpy as np


def trace_region(gray, box, threshold: int = 135, eps: float = 0.55,
                 min_area: float = 3.0, hole_fill: str = "#eee7d9",
                 ink: str = "#2b2824", clear_mask=None) -> str:
    """描摹一个矩形区域。

    box: (x0,y0,x1,y1)；clear_mask: 可选 [(x0,y0,x1,y1)] 相对坐标，
         用于擦掉混入的相邻图形（例如俯视圆边缘斜线混入小字区）。
    返回两个 <path>：外轮廓(墨) + 孔洞(纸色)。
    """
    x0, y0, x1, y1 = box
    sub = gray[y0:y1, x0:x1].copy()
    mask = (sub < threshold).astype(np.uint8) * 255
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((2, 2), np.uint8))
    if clear_mask:
        for cx0, cy0, cx1, cy1 in clear_mask:
            mask[cy0:cy1, cx0:cx1] = 0
    cnts, hier = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    parts, holes = [], []
    for i, c in enumerate(cnts):
        if cv2.contourArea(c) < min_area:
            continue
        p = cv2.approxPolyDP(c, eps, True).reshape(-1, 2)
        if len(p) < 3:
            continue
        d = "M" + " L".join("%.1f %.1f" % (x + x0, y + y0) for x, y in p) + " Z"
        (holes if hier[0][i][3] != -1 else parts).append(d)
    return ('<path d="%s" fill="%s"/>' % (" ".join(parts), ink)
            + ('<path d="%s" fill="%s"/>' % (" ".join(holes), hole_fill) if holes else ""))


def preview(gray, box, threshold=135, out="glyph_check.png", scale=2) -> str:
    """描摹自检图：确认没有把邻近图形或网格线一起描进来。"""
    x0, y0, x1, y1 = box
    sub = gray[y0:y1, x0:x1]
    mask = (sub < threshold).astype(np.uint8) * 255
    cnts, hier = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    prev = np.full((y1 - y0, x1 - x0, 3), 238, np.uint8)
    cv2.drawContours(prev, cnts, -1, (40, 40, 40), -1, hierarchy=hier)
    cv2.imwrite(out, cv2.resize(prev, None, fx=scale, fy=scale))
    return out
