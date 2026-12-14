#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
examples/bore/build_shell.py — 一体壳：身筒 + 屋面 + 壶流 · 双层壁厚 · 贯通流道

与 build.py 的分工：
  build.py       分件实体（17 组），给剪影对读、给 OBJ
  build_shell.py 一体壳（SDF→Marching Cubes），给壁厚、通孔、水密与体积

口径（借 wanyou-lingzhu 工程假設與缺口清單）：
  身壁 0.30U（U=12mm → 3.6mm）｜底厚 0.34U｜流道口径 0.52U｜根部 smin 0.12U
  这些是**显式设计假设**，不是烧成数据；收缩率/泥料/烧成曲线一律不填。

输出：out/bore/shell.obj、out/bore/shell_qc.json、out/bore/shell_剖切.png
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from skimage import measure

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "src"))
import parts3d as P3      # noqa: E402
import render_ortho as RO  # noqa: E402
import sdf3d as S          # noqa: E402

OUT = os.path.join(ROOT, "out", "bore")

# ---- 与 build.py 同源的形体参数（U）----
A_BASE, A_BELLY = 4.880, 4.930
Y_EAVE = 6.176
A_PLAT = 2.626          # 平台半宽（观测 5.252 / 2）
Y_PLAT = 7.542
CUT_X, CUT_Z = 0.48, 0.44

WALL = 0.30             # 身壁
BOT = 0.34              # 底厚
_P = json.load(open(os.path.join(HERE, "bore_model.json"), encoding="utf-8"))["params"]
SP_ANG = float(_P["sp_ang"])
SP_TIP = (float(_P["sp_tip_x"]), float(_P["sp_tip_y"]))
SP_ROOT_HY, SP_ROOT_HZ = 1.000, 1.320
SP_PORT_HY, SP_PORT_HZ = 0.360, 0.500
BORE_K = 0.62           # 流道 = 外形 ×0.62
STEP = 0.055


def scale_body(y):
    """0→檐口：直壁微扩；檐口→平台：线性收分。"""
    y = np.asarray(y, dtype=np.float64)
    k_body = A_BASE + (A_BELLY - A_BASE) * np.clip(y, 0, Y_EAVE) / Y_EAVE
    t = np.clip((y - Y_EAVE) / (Y_PLAT - Y_EAVE), 0, 1)
    return (k_body * (1 - t) + A_PLAT * t) / A_BASE


def spout_sdf(P, shrink=1.0, into=0.0):
    """圆角方截面沿 36° 轴收分（root→port 线性）——「楔形圆角方口」。"""
    x, y, z = P
    ang = math.radians(SP_ANG)
    ax = np.array([math.cos(ang), math.sin(ang), 0.0])
    tx, ty = SP_TIP
    wall = A_BELLY
    root_y = ty - math.tan(ang) * (tx - wall)
    origin = np.array([wall, root_y, 0.0])
    v = np.stack([x - origin[0], y - origin[1], z - origin[2]])
    s = v[0] * ax[0] + v[1] * ax[1]
    u = -v[0] * ax[1] + v[1] * ax[0]
    w = v[2]
    L = (tx - wall) / math.cos(ang)
    t = np.clip(s / L, 0, 1)
    hy = (SP_ROOT_HY + (SP_PORT_HY - SP_ROOT_HY) * t) * shrink
    hz = (SP_ROOT_HZ + (SP_PORT_HZ - SP_ROOT_HZ) * t) * shrink
    r = 0.16 * shrink
    qx = np.abs(u) - (hy - r)
    qz = np.abs(w) - (hz - r)
    d = np.minimum(np.maximum(qx, qz), 0.0) + np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) - r
    d = np.maximum(d, np.maximum(-(s + into), s - L))
    return d


def main():
    plan = P3.oct_plan(A_BASE, A_BASE * 0.911, 0, 0, CUT_X, CUT_Z)
    ys = np.linspace(0, Y_PLAT, 60)
    ks = np.array([float(scale_body(v)) for v in ys])

    solid = S.PolyPrism(plan, 0.0, Y_PLAT, scale_at=lambda y: np.interp(y, ys, ks),
                        ybot=0.0, ytop=Y_PLAT)
    # 内腔 = 同一形体按 (a-WALL)/a 收缩 + 上下让开底厚与台厚
    solid_out = lambda P: solid(P)
    cav = S.PolyPrism(plan, 0.0, Y_PLAT,
                      scale_at=lambda y: np.interp(y, ys, ks) * (1 - WALL / A_BASE),
                      ybot=BOT, ytop=Y_PLAT - WALL)

    X, Y, Z, axes = S.grid(((-5.35, 7.35), (-0.30, 7.85), (-5.35, 5.35)), STEP)
    P = (X, Y, Z)
    body = solid_out(P)
    sp = spout_sdf(P)
    bore = spout_sdf(P, shrink=BORE_K, into=0.95)
    inner = cav(P)

    f_solid = S.smin(body, sp, 0.12)          # 流与肩壁平滑并入（不是贴片）
    f_cavity = S.smin(inner, bore, 0.05)      # 内腔与流道并起来 → 壁厚处自然成孔
    f = S.sub(f_solid, f_cavity)

    v, tris, _, _ = measure.marching_cubes(f, level=0.0, spacing=(STEP, STEP, STEP))
    v[:, 0] += axes[0][0]
    v[:, 1] += axes[1][0]
    v[:, 2] += axes[2][0]

    # ---- 体检 ----
    tri = v[tris]
    e1 = tri[:, 1] - tri[:, 0]
    e2 = tri[:, 2] - tri[:, 0]
    vol = float(np.abs(np.einsum("ij,ij->i", tri[:, 0], np.cross(e1, e2)).sum()) / 6.0)
    # 欧拉特征（顶点去重后）
    vv = np.round(v, 6)
    uniq, inv = np.unique(vv, axis=0, return_inverse=True)
    F = inv[tris]
    edges = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    edges.sort(axis=1)
    ue, cnt = np.unique(edges, axis=0, return_counts=True)
    euler = len(uniq) - len(ue) + len(F)
    open_edges = int((cnt == 1).sum())
    nonmani = int((cnt > 2).sum())
    qc = {
        "unit": "U (1U = 12 mm, 按参考稿 A=120mm/10U)",
        "voxel_step": STEP,
        "V": int(len(uniq)), "F": int(len(F)),
        "euler_chi": int(euler),
        "open_edges": open_edges,
        "nonmanifold_edges": nonmani,
        "watertight": bool(open_edges == 0),
        "volume_U3": round(vol, 3),
        "volume_mm3": round(vol * 12 ** 3, 1),
        "assumptions": {"wall_body": WALL, "wall_bottom": BOT,
                        "spout_wall_ratio": BORE_K, "smin_root": 0.12,
                        "_status": "DESIGN ASSUMPTIONS — 非烧成数据"},
    }
    with open(os.path.join(OUT, "shell_qc.json"), "w", encoding="utf-8") as fh:
        json.dump(qc, fh, ensure_ascii=False, indent=2)

    # ---- OBJ ----
    with open(os.path.join(OUT, "shell.obj"), "w", encoding="utf-8") as fh:
        fh.write("# bore shell (SDF + marching cubes)  unit=U\n")
        for p in uniq:
            fh.write(f"v {p[0]:.5f} {p[1]:.5f} {p[2]:.5f}\n")
        for a, b, c in F + 1:
            fh.write(f"f {a} {b} {c}\n")

    # ---- 剖切渲染：只留 z<0.02 的背面，看壁厚与流道 ----
    keep = tri[:, :, 2].max(axis=1) < 0.02
    Vc = v.reshape(-1, 3)
    Fc = tris[keep]
    use = np.unique(Fc)
    remap = {o: i for i, o in enumerate(use)}
    Fc2 = np.array([[remap[a] for a in f] for f in Fc])
    C = np.tile(np.array([196, 188, 174.0]), (len(Fc2), 1))
    RO.render(Vc[use], Fc2, C, RO.camera(0.15, 0.06), 900, 900,
              center=(0, 4.0, 0), scale=78).save(os.path.join(OUT, "shell_剖切.png"))

    print(json.dumps(qc, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()