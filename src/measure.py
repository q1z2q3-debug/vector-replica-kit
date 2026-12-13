# -*- coding: utf-8 -*-
"""
measure.py — 从参考图反推版式锚点（1:1 复刻的起点）

不要「看着差不多」就下笔。所有框线、分割线、印章位置、圆半径、尺寸线端点，
都从原图像素测出来，写进 config。这一步决定了后面能不能叫「复刻」。
"""
from __future__ import annotations

from collections import Counter
from typing import Dict, List, Tuple

import cv2
import numpy as np


def load(path: str):
    img = cv2.imread(path)
    if img is None:
        raise FileNotFoundError(path)
    return img, cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)


def grid_period(gray, thresh: int = 8) -> int:
    """通过行/列差分周期投票，得到坐标网格间距。"""
    votes = []
    for v in (gray[150, :].astype(float), gray[:, 300].astype(float)):
        d = np.abs(np.diff(v))
        idx = np.where(d > thresh)[0]
        votes += [int(x) for x in np.diff(idx) if 35 < x < 50]
    return Counter(votes).most_common(1)[0][0] if votes else 42


def long_lines(gray, min_len: int = 400) -> Dict[str, list]:
    """霍夫直线：找双线图框、三格分割线、水平/垂直尺寸线。"""
    edges = cv2.Canny(gray, 50, 150)
    ls = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=300,
                         minLineLength=min_len, maxLineGap=20)
    H, V = set(), set()
    if ls is not None:
        for x1, y1, x2, y2 in ls[:, 0]:
            if abs(y1 - y2) < 3:
                H.add((min(x1, x2), max(x1, x2), int(y1)))
            if abs(x1 - x2) < 3:
                V.add((min(y1, y2), max(y1, y2), int(x1)))
    return {"H": sorted(H, key=lambda z: z[2]), "V": sorted(V, key=lambda z: z[2])}


def split_columns(gray, dark_th: int = 140, min_hits: int = 400) -> List[int]:
    """列投影找贯穿全高的分割线。"""
    dark = gray < dark_th
    return [x for x in range(gray.shape[1])
            if dark[60:1105, x].sum() > min_hits]


def red_corners(img) -> Dict:
    """朱红角标 bbox，用于按原位置复刻四角 L 形。"""
    b, g, r = cv2.split(img)
    R, G, B = r.astype(int), g.astype(int), b.astype(int)
    red = ((R - G) > 20) & ((R - B) > 20) & (R > 100)
    ys, xs = np.where(red)
    return {"bbox": (int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())),
            "count": int(red.sum())}


def seals(gray, dark_th: int = 60, min_area: int = 3000,
          min_h: int = 100) -> List[Tuple[int, int, int, int, int]]:
    """连通域找黑底竖印，返回 (x,y,w,h,area)。"""
    solid = (gray < dark_th).astype(np.uint8) * 255
    _, _, stats, _ = cv2.connectedComponentsWithStats(solid, 8)
    out = [tuple(map(int, (x, y, w, h, a))) for x, y, w, h, a in stats[1:]
           if a > min_area and h > min_h]
    return sorted(out, key=lambda z: (z[1], z[0]))


def concentric_radii(gray, cx: int, cy: int, r_min: int = 90,
                     r_max: int = 300, step_deg: int = 5,
                     grad: float = 16) -> List[int]:
    """多方向径向梯度投票找同心圆半径，比单次霍夫圆稳定。"""
    g = gray.astype(float)
    hits = []
    for deg in range(0, 360, step_deg):
        th = np.deg2rad(deg)
        cs, sn = np.cos(th), np.sin(th)
        vals = [g[int(round(cy + r * sn)), int(round(cx + r * cs))]
                for r in range(r_min, r_max)]
        d = np.abs(np.diff(vals))
        for i in range(2, len(d) - 2):
            if d[i] > grad and d[i] >= d[i - 1] and d[i] >= d[i + 1]:
                hits.append(i + r_min + 1)
    c = Counter([r // 3 * 3 for r in hits])
    return sorted({r for r in hits if c[r // 3 * 3] >= 8})


def edge_straightness(gray, y0: int, y1: int, x0: int, x1: int,
                      bands: List[Tuple[str, int, int]]) -> Dict:
    """校核外轮廓是不是直线：逐行取最外侧边缘点，做线性拟合并报残差。

    这一项专门用来防止「母线画成弧线」——最大残差 > 3px 就说明有缓入缓出。
    """
    ed = cv2.Canny(gray, 40, 120)
    pts = []
    for y in range(y0, y1, 5):
        xs = np.where(ed[y, x0:x1])[0] + x0
        if len(xs):
            pts.append((y, int(xs.min())))
    out = {}
    for name, a, b in bands:
        q = [(y, x) for y, x in pts if a <= y <= b]
        if len(q) < 5:
            continue
        ys = np.array([p[0] for p in q])
        xs = np.array([p[1] for p in q])
        k, c = np.polyfit(ys, xs, 1)
        res = np.abs(xs - (k * ys + c))
        out[name] = {"slope": round(float(k), 3),
                     "max_dev_px": round(float(res.max()), 1),
                     "straight": bool(res.max() <= 3)}
    return out


def dim_endpoints(gray, y: int, x0: int, x1: int,
                  dark_th: int = 130) -> Tuple[int, int]:
    """水平尺寸线上暗像素的起止端点 → 得到标注对应的图面 px 长度。"""
    xs = np.where((gray < dark_th)[y, x0:x1])[0] + x0
    return (int(xs.min()), int(xs.max())) if len(xs) else (0, 0)
