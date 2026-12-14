#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
src/sdf3d.py — 隐式场（SDF）轨道：把「分件拼装」升级为「一体壳」

为什么要这一层（借自 wanyou-lingzhu/projects/prajna-handle-teapot 的工程口径）：
  分件拼装只能回答「看着像不像」；SDF + 布尔 + Marching Cubes 才能回答
  「壁厚多少、孔通不通、是不是一个水密的壳」。

原语：
  poly_prism   —— 任意凸多边形按高度缩放放样（本件身筒 + 屋面用它，一个式子出整器）
  rbox         —— 圆角方截面沿轴（壶流用它，正是「楔形圆角方口」）
  sphere / torus
算子：
  smin(k) 平滑并（壶流根部与肩壁自然过渡，不留贴片）
  sub     差集（抽壳 = 实体 − 内腔；贯通孔 = 内腔与流道并起来一起减）
体例：
  距离为正 = 体外，为负 = 体内（与 marching_cubes 的 level=0 一致）
"""
from __future__ import annotations

import math
from typing import List, Sequence, Tuple

import numpy as np


# ---------- 平面多边形 → 半平面组 ----------
def face_offsets(plan: Sequence[Tuple[float, float]]):
    """凸多边形（逆时针）→ [(nx, nz, h)]，满足 n·p <= h 即在内。"""
    out = []
    n = len(plan)
    for i in range(n):
        x1, z1 = plan[i]
        x2, z2 = plan[(i + 1) % n]
        dx, dz = x2 - x1, z2 - z1
        L = math.hypot(dx, dz) + 1e-12
        nx, nz = dz / L, -dx / L          # 外法线（逆时针多边形）
        h = nx * x1 + nz * z1
        out.append((nx, nz, h))
    return out


def scaled_plan(plan, k):
    return [(x * k, z * k) for x, z in plan]


class PolyPrism:
    """按高度缩放的凸多边形棱柱。单位平面取面法线 (nx,nz,h0)，该高度缩放 k(y) 后
    面方程即 nx*x + nz*z = h0*k(y) —— 于是「直壁 + 屋面收分」是同一个式子，
    且全程向量化（8 个面各一次数组运算）。"""

    def __init__(self, plan, y0, y1, scale_at=None, ybot=None, ytop=None):
        self.faces = face_offsets(plan)
        self.y0, self.y1 = y0, y1
        self.scale_at = scale_at or (lambda y: np.ones_like(y) if hasattr(y, "shape") else 1.0)
        self.ybot, self.ytop = ybot, ytop

    def __call__(self, P):
        x, y, z = P
        yc = np.clip(y, self.y0, self.y1)
        k = np.asarray(self.scale_at(yc), dtype=np.float64)
        if k.ndim == 0:
            k = np.full_like(x, float(k))
        d = np.full(x.shape, -1e9)
        for nx, nz, h0 in self.faces:
            d = np.maximum(d, nx * x + nz * z - h0 * k)
        if self.ytop is not None:
            d = np.maximum(d, y - self.ytop)
        if self.ybot is not None:
            d = np.maximum(d, self.ybot - y)
        return d


def rbox(P, origin, axis, hy, hz, r=0.12, L=None):
    """圆角方截面沿 axis 扫掠（axis 为单位向量）。L 给定时两端夹断。"""
    x, y, z = P
    ox, oy, oz = origin
    ax = np.asarray(axis, float)
    ax = ax / np.linalg.norm(ax)
    vx, vy, vz = x - ox, y - oy, z - oz
    s = vx * ax[0] + vy * ax[1] + vz * ax[2]
    # 垂直基：u 在 x-y 平面内向上，w = z
    ux, uy = -ax[1], ax[0]
    u = vx * ux + vy * uy
    w = vz
    qx = np.abs(u) - (hy - r)
    qz = np.abs(w) - (hz - r)
    d = np.minimum(np.maximum(qx, qz), 0.0) + np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) - r
    if L is not None:
        d = np.maximum(d, np.maximum(-s, s - L))
    return d


def sphere(P, c, r):
    x, y, z = P
    return np.sqrt((x - c[0]) ** 2 + (y - c[1]) ** 2 + (z - c[2]) ** 2) - r


def smin(a, b, k=0.15):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def sub(a, b):
    """a − b"""
    return np.maximum(a, -b)


def grid(bbox, step):
    xs = np.arange(bbox[0][0], bbox[0][1] + step, step)
    ys = np.arange(bbox[1][0], bbox[1][1] + step, step)
    zs = np.arange(bbox[2][0], bbox[2][1] + step, step)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    return X, Y, Z, (xs, ys, zs)