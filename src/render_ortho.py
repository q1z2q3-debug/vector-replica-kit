#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
render_ortho.py — 正交/透视 z-buffer 着色渲染（纯 numpy，无 GL）

用途：把 examples/bore 的实体分件模型渲成正/侧/俯三视与主图，供
  ① 对读（IoU / 三段）② 交付三视 ③ 迭代时肉眼校形
口径：与 wire3d 一致，+y 上、+z 朝观者；视图相机走正交，远近不改变形。

用法
  python3 src/render_ortho.py --model examples/bore/bore_model.json \
      --view front --out out/bore/front.png --w 900 --h 900
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

INK = (34, 38, 44)


def load(model_path):
    d = json.load(open(model_path, encoding="utf-8"))
    V, F, C = [], [], []
    for g in d["groups"]:
        o = len(V)
        V.extend(g["V"])
        F.extend([(a + o, b + o, c + o) for a, b, c in g["F"]])
        col = g.get("color", "#cccccc").lstrip("#")
        rgb = np.array([int(col[i:i + 2], 16) for i in (0, 2, 4)], dtype=float)
        C.extend([rgb] * len(g["F"]))
    return d, np.array(V, dtype=float), np.array(F, dtype=np.int64), np.array(C)


def camera(yaw, pitch, ortho=True):
    """返回 (R, 视觉方向)。yaw 绕 y 轴，pitch 抬头。"""
    cy, sy = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    return Rx @ Ry


def project(V, R, mode="ortho", dist=40.0, fov=32.0):
    W = V @ R.T
    if mode == "ortho":
        return W
    z = W[:, 2] + dist
    k = (fov / 2) / np.tan(np.radians(fov / 2))
    W2 = W.copy()
    W2[:, 0] = W[:, 0] * k / z * 10
    W2[:, 1] = W[:, 1] * k / z * 10
    W2[:, 2] = -z
    return W2


def vertex_normals(V, F):
    """面积加权顶点法线：用于 Gouraud 平滑着色，看曲面是否顺（生硬折面会立刻暴露）。"""
    tri = V[F]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    N = np.zeros_like(V)
    for k in range(3):
        np.add.at(N, F[:, k], n)
    ln = np.linalg.norm(N, axis=1, keepdims=True)
    ln[ln < 1e-12] = 1.0
    return N / ln


def render(V, F, C, R, w, h, scale=None, center=None, bg=(250, 249, 246),
           light=((-0.4, 0.75, 0.6), (0.6, 0.2, 0.9)), ao=True, smooth=False):
    P = V @ R.T
    xy = P[:, :2]
    if center is None:
        center = (xy[:, 0].min() + xy[:, 0].max()) / 2, (xy[:, 1].min() + xy[:, 1].max()) / 2
    if scale is None:
        ex = max(xy[:, 0].max() - xy[:, 0].min(), 1e-6)
        ey = max(xy[:, 1].max() - xy[:, 1].min(), 1e-6)
        scale = min((w - 40) / ex, (h - 40) / ey)
    sx = (xy[:, 0] - center[0]) * scale + w / 2
    sy = h / 2 - (xy[:, 1] - center[1]) * scale
    z = P[:, 2]

    img = np.zeros((h, w, 3), dtype=float)
    img[:] = np.array(bg, dtype=float)
    zbuf = np.full((h, w), -1e9)

    # 面法线与色
    tri = V[F]  # (nf,3,3)
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    ln[ln < 1e-12] = 1.0
    n = n / ln
    # 相机在 +z 方向看向 -z → 可见面法线朝向 +z（旋转后）
    n_world = n @ R.T

    NV = vertex_normals(V, F)
    L = [np.array(l, dtype=float) for l in light]
    L = [l / np.linalg.norm(l) for l in L]
    shade = np.clip(n_world @ L[0], 0, 1) * 0.72 + np.clip(n_world @ L[1], 0, 1) * 0.28
    # 半边光：正面法线 +z 提亮
    shade = 0.30 + 0.62 * shade + 0.14 * np.clip(n_world[:, 2], 0, 1)

    order = np.argsort(-((tri[:, 0, 2] + tri[:, 1, 2] + tri[:, 2, 2]) / 3))  # 远到近
    for fi in order:
        a, b, c = F[fi]
        xs = np.array([sx[a], sx[b], sx[c]])
        ys = np.array([sy[a], sy[b], sy[c]])
        zs = np.array([z[a], z[b], z[c]])
        x0, x1 = int(max(0, math.floor(xs.min()))), int(min(w - 1, math.ceil(xs.max())))
        y0, y1 = int(max(0, math.floor(ys.min()))), int(min(h - 1, math.ceil(ys.max())))
        if x1 < x0 or y1 < y0:
            continue
        px = np.arange(x0, x1 + 1) + 0.5
        py = np.arange(y0, y1 + 1) + 0.5
        gx, gy = np.meshgrid(px, py)
        d = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
        if abs(d) < 1e-9:
            continue
        w0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / d
        w1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / d
        w2 = 1 - w0 - w1
        m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not m.any():
            continue
        zz = w0 * zs[0] + w1 * zs[1] + w2 * zs[2]
        sub = zbuf[y0:y1 + 1, x0:x1 + 1]
        upd = m & (zz > sub)
        if not upd.any():
            continue
        sub[upd] = zz[upd]
        if smooth:
            nvv = NV @ R.T
            nx = w0 * nvv[a, 0] + w1 * nvv[b, 0] + w2 * nvv[c, 0]
            ny = w0 * nvv[a, 1] + w1 * nvv[b, 1] + w2 * nvv[c, 1]
            nz = w0 * nvv[a, 2] + w1 * nvv[b, 2] + w2 * nvv[c, 2]
            nl = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9
            sh = (np.clip((nx * L[0][0] + ny * L[0][1] + nz * L[0][2]) / nl, 0, 1) * 0.72
                  + np.clip((nx * L[1][0] + ny * L[1][1] + nz * L[1][2]) / nl, 0, 1) * 0.28)
            sh = 0.30 + 0.62 * sh + 0.14 * np.clip(nz / nl, 0, 1)
            aa = np.clip((ny / nl + 0.15) * 1.2, 0.45, 1.15) if ao else np.ones_like(sh)
            base = C[fi]
            rgb = base[None, None, :] * (sh * aa)[:, :, None]
            img[y0:y1 + 1, x0:x1 + 1][:, :, :] = np.where(upd[:, :, None], np.clip(rgb, 0, 255),
                                                          img[y0:y1 + 1, x0:x1 + 1])
            continue
        col = C[fi] * shade[fi]
        # AO：朝下法线压暗
        f = np.clip((n_world[fi, 1] + 0.15) * 1.2, 0.45, 1.15) if ao else 1.0
        img[y0:y1 + 1, x0:x1 + 1][upd] = np.clip(col * f, 0, 255)[:3] if np.ndim(col) == 0 else np.clip(col * f, 0, 255)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def views(model_path, outdir, w=900, h=900):
    d, V, F, C = load(model_path)
    os.makedirs(outdir, exist_ok=True)
    out = {}
    for name, yaw, pitch in [("front", 0.0, 0.0), ("side", -math.pi / 2, 0.0), ("top", 0.0, math.pi / 2 - 1e-6)]:
        R = camera(yaw, pitch)
        im = render(V, F, C, R, w, h)
        p = os.path.join(outdir, "%s.png" % name)
        im.save(p)
        out[name] = p
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), "examples/bore/bore_model.json"))
    ap.add_argument("--out", default=None)
    ap.add_argument("--w", type=int, default=900)
    ap.add_argument("--h", type=int, default=900)
    a = ap.parse_args()
    outdir = a.out or os.path.join(os.path.dirname(a.model), "shots")
    if os.path.isfile(outdir) or outdir.endswith(".png"):
        d, V, F, C = load(a.model)
        im = render(V, F, C, camera(0.62, 0.18), a.w, a.h)
        im.save(outdir)
        print("ok", outdir)
    else:
        print(views(a.model, outdir, a.w, a.h))


if __name__ == "__main__":
    main()

def mask_view(V, F, yaw=0.0, pitch=0.0, dist=None, fov=None, w=760, h=900,
              scale_px=None, center=None, base_row=None):
    """只出剪影：正交(dist=None)或透视(fov 度 + dist 单位)。返回 bool 掩膜。"""
    R = camera(yaw, pitch)
    P = V @ R.T
    if dist is None:
        xy = P[:, :2]
        if center is None:
            center = ((xy[:, 0].min() + xy[:, 0].max()) / 2, (xy[:, 1].min() + xy[:, 1].max()) / 2)
        if scale_px is None:
            ex = max(xy[:, 0].max() - xy[:, 0].min(), 1e-6)
            scale_px = (w - 40) / ex
        sx = (xy[:, 0] - center[0]) * scale_px + w / 2
        sy = h / 2 - (xy[:, 1] - center[1]) * scale_px
    else:
        z = P[:, 2] + dist
        f = 1.0 / math.tan(math.radians(fov) / 2)
        x = P[:, 0] * f / z
        y = P[:, 1] * f / z
        if scale_px is None:
            scale_px = (w - 40) / max(x.max() - x.min(), 1e-6)
        sx = (x - (x.min() + x.max()) / 2) * scale_px + w / 2
        sy = h / 2 - (y - (y.min() + y.max()) / 2) * scale_px
    if base_row is not None:
        sy = sy - (sy.max() - base_row)
    im = Image.new("1", (w, h), 0)
    dr = ImageDraw.Draw(im)
    for f_ in F:
        dr.polygon([(sx[i], sy[i]) for i in f_], fill=1)
    return np.array(im, bool)
