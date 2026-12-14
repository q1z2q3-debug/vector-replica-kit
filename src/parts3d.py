# -*- coding: utf-8 -*-
"""
parts3d.py — 实体分件几何原语（v4.3 新增，服务「形制复刻」轨）

与 wire3d.py 的分工：
  wire3d  = 旋转体 + 折线 extras，出的是**拓扑线框**（可校核，不可当复刻看）
  parts3d = 放样 / 车削 / 扫掠 / 环 / 螺旋 五类原语，出的是**闭合实体**（可着色、可出 OBJ、可算体积）
两者共用同一套单位与坐标：x 右、y 上、z 前(+z 朝观者)，原点在器底中心，单位 U=体宽/10。

返回一律 (V, F)：V 为 [(x,y,z)...]，F 为 [(i,j,k)...] 三角面，索引全局 0 起。
"""
from __future__ import annotations

import math
from typing import List, Sequence, Tuple

Vec = Tuple[float, float, float]


# ---------- 基础 ----------
def _v(p) -> Vec:
    return (float(p[0]), float(p[1]), float(p[2]))


def add_all(V: List[Vec], F: List[tuple], v: Sequence, f: Sequence):
    o = len(V)
    V.extend(_v(p) for p in v)
    F.extend((a + o, b + o, c + o) for a, b, c in f)


def quad_strip(V, F, ring_a, ring_b, closed=True, flip=False):
    """两圈等长点之间连四边形；ring 为点序列（已在本函数的全局坐标里）。"""
    n = len(ring_a)
    m = n if closed else n - 1
    for i in range(m):
        j = (i + 1) % n
        a0, a1 = ring_a[i], ring_a[j]
        b0, b1 = ring_b[i], ring_b[j]
        if flip:
            F.append((a0, a1, b1)); F.append((a0, b1, b0))
        else:
            F.append((a0, b0, b1)); F.append((a0, b1, a1))


def fan(V, F, ring, center, flip=False):
    n = len(ring)
    for i in range(n):
        j = (i + 1) % n
        if flip:
            F.append((center, ring[j], ring[i]))
        else:
            F.append((center, ring[i], ring[j]))


# ---------- 一、放样：给定若干「同一拓扑圈」，逐层连面 ----------
def loft(sections: Sequence[Sequence[Sequence[float]]], cap_bottom=True,
         cap_top=True, flip=False) -> Tuple[List[Vec], List[tuple]]:
    """
    sections: [[ [x,z], ... ] , ...]，每圈点数相同、首尾不重复（自动闭合）
    y 由 sections_y 给：见 loft_y()
    """
    raise NotImplementedError


def loft_y(sections_y: Sequence[Tuple[float, Sequence[Sequence[float]]]],
           cap_bottom=True, cap_top=True) -> Tuple[List[Vec], List[tuple]]:
    """sections_y: [(y, [[x,z],...]), ...] 由下到上。"""
    V: List[Vec] = []
    F: List[tuple] = []
    rings = []
    for y, pts in sections_y:
        base = len(V)
        for x, z in pts:
            V.append((float(x), float(y), float(z)))
        rings.append([base + i for i in range(len(pts))])
    for k in range(len(rings) - 1):
        quad_strip(V, F, rings[k], rings[k + 1])
    if cap_bottom:
        c = len(V)
        y0, pts = sections_y[0]
        V.append((sum(p[0] for p in pts) / len(pts), float(y0), sum(p[1] for p in pts) / len(pts)))
        fan(V, F, rings[0], c, flip=False)
    if cap_top:
        c = len(V)
        y1, pts = sections_y[-1]
        V.append((sum(p[0] for p in pts) / len(pts), float(y1), sum(p[1] for p in pts) / len(pts)))
        fan(V, F, rings[-1], c, flip=True)
    return V, F


# ---------- 二、车削：剖面 (r,y) 绕 y 轴 ----------
def lathe(profile: Sequence[Tuple[float, float]], seg: int = 48,
          center: Tuple[float, float, float] = (0, 0, 0),
          axis: str = "y", close_bottom=True, close_top=True,
          phase: float = 0.0) -> Tuple[List[Vec], List[tuple]]:
    cx, cy, cz = center
    V: List[Vec] = []
    F: List[tuple] = []
    rings = []
    for (r, h) in profile:
        ring = []
        for i in range(seg):
            a = phase + 2 * math.pi * i / seg
            ring.append(len(V))
            if axis == "y":
                V.append((cx + r * math.cos(a), cy + h, cz + r * math.sin(a)))
            elif axis == "z":
                V.append((cx + r * math.cos(a), cy + h * 0 + r * math.sin(a), cz + 0))
            else:
                V.append((cx + h, cy + r * math.cos(a), cz + r * math.sin(a)))
        rings.append(ring)
    for k in range(len(rings) - 1):
        quad_strip(V, F, rings[k], rings[k + 1])
    if close_bottom and profile[0][0] > 1e-9:
        c = len(V)
        r0, h0 = profile[0]
        V.append((cx, cy + h0, cz))
        fan(V, F, rings[0], c, flip=True)
    elif close_bottom and profile[0][0] <= 1e-9:
        # 尖点：直接封到一个公共点
        pass
    if close_top and profile[-1][0] > 1e-9:
        c = len(V)
        r1, h1 = profile[-1]
        V.append((cx, cy + h1, cz))
        fan(V, F, rings[-1], c)
    return V, F


# ---------- 三、扫掠：沿任意三维路径扫一个圆 ----------
def sweep(path: Sequence[Sequence[float]], radius: float, seg: int = 12,
          cap: bool = True, closed: bool = False, radii: Sequence[float] | None = None
          ) -> Tuple[List[Vec], List[tuple]]:
    P = [_v(p) for p in path]
    n = len(P)
    V: List[Vec] = []
    F: List[tuple] = []
    rings = []
    prev_n = None
    for i, p in enumerate(P):
        if closed:
            a = P[(i - 1) % n]; b = P[(i + 1) % n]
        else:
            a = P[max(i - 1, 0)]; b = P[min(i + 1, n - 1)]
        tx, ty, tz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        L = math.sqrt(tx * tx + ty * ty + tz * tz) or 1.0
        T = (tx / L, ty / L, tz / L)
        # 旋转最小化标架（真平行输运）：把上一环的法线投影到本次法平面再归一。
        # 旧写法按 |T[1]|<0.9 在 (0,1,0)/(1,0,0) 之间切参考轴，切线趋竖直时会整环滚 90°，
        # 管子被拧出内非法线 —— 提梁贴耳那段发黑就是这个。
        N = None
        if prev_n is not None:
            d = sum(prev_n[k] * T[k] for k in range(3))
            cand = (prev_n[0] - T[0] * d, prev_n[1] - T[1] * d, prev_n[2] - T[2] * d)
            LC = math.sqrt(sum(c * c for c in cand))
            if LC > 1e-6:
                N = (cand[0] / LC, cand[1] / LC, cand[2] / LC)
        if N is None:
            ref = (0.0, 1.0, 0.0) if abs(T[1]) < 0.9 else (1.0, 0.0, 0.0)
            N = (T[1] * ref[2] - T[2] * ref[1], T[2] * ref[0] - T[0] * ref[2],
                 T[0] * ref[1] - T[1] * ref[0])
            LN = math.sqrt(sum(c * c for c in N)) or 1.0
            N = (N[0] / LN, N[1] / LN, N[2] / LN)
        B = (T[1] * N[2] - T[2] * N[1], T[2] * N[0] - T[0] * N[2], T[0] * N[1] - T[1] * N[0])
        prev_n = N
        r = radius if radii is None else radii[i]
        ring = []
        for s in range(seg):
            ang = 2 * math.pi * s / seg
            ca, sa = math.cos(ang), math.sin(ang)
            ring.append(len(V))
            V.append((p[0] + r * (N[0] * ca + B[0] * sa),
                      p[1] + r * (N[1] * ca + B[1] * sa),
                      p[2] + r * (N[2] * ca + B[2] * sa)))
        rings.append(ring)
    for k in range(len(rings) - 1):
        quad_strip(V, F, rings[k], rings[k + 1])
    if closed and len(rings) > 2:
        quad_strip(V, F, rings[-1], rings[0])
    elif cap:
        c0 = len(V); V.append(P[0]); fan(V, F, rings[0], c0, flip=True)
        c1 = len(V); V.append(P[-1]); fan(V, F, rings[-1], c1)
    return V, F


# ---------- 四、环：大半径 R、丝径 r，可任意朝向 ----------
def torus(Rc: float, r: float, seg: int = 64, rseg: int = 12,
          center=(0, 0, 0), plane: str = "xy", arc: Tuple[float, float] = (0, 2 * math.pi),
          twist: float = 0.0) -> Tuple[List[Vec], List[tuple]]:
    cx, cy, cz = center
    a0, a1 = arc
    n = seg if abs(a1 - a0) >= 2 * math.pi - 1e-9 else seg + 1
    closed = abs(a1 - a0) >= 2 * math.pi - 1e-9
    rings = []
    V: List[Vec] = []
    F: List[tuple] = []
    for i in range(n):
        t = a0 + (a1 - a0) * (i / seg if closed else i / (seg - 1 if seg > 1 else 1))
        if plane == "xy":
            base = (cx + Rc * math.cos(t), cy + Rc * math.sin(t), cz)
            out = (math.cos(t), math.sin(t), 0.0)
            nz = (0.0, 0.0, 1.0)
        elif plane == "yz":
            base = (cx, cy + Rc * math.cos(t), cz + Rc * math.sin(t))
            out = (0.0, math.cos(t), math.sin(t))
            nz = (1.0, 0.0, 0.0)
        else:  # xz
            base = (cx + Rc * math.cos(t), cy, cz + Rc * math.sin(t))
            out = (math.cos(t), 0.0, math.sin(t))
            nz = (0.0, 1.0, 0.0)
        ring = []
        for s in range(rseg):
            a = 2 * math.pi * s / rseg + twist
            ring.append(len(V))
            V.append((base[0] + r * (out[0] * math.cos(a) + nz[0] * math.sin(a)),
                      base[1] + r * (out[1] * math.cos(a) + nz[1] * math.sin(a)),
                      base[2] + r * (out[2] * math.cos(a) + nz[2] * math.sin(a))))
        rings.append(ring)
    for k in range(len(rings) - 1):
        quad_strip(V, F, rings[k], rings[k + 1])
    if closed:
        quad_strip(V, F, rings[-1], rings[0])
    else:
        c0 = len(V); V.append(_v((cx + Rc * math.cos(a0), cy + Rc * math.sin(a0), cz)) if plane == "xy" else _v((cx, cy + Rc * math.cos(a0), cz + Rc * math.sin(a0))))
        fan(V, F, rings[0], c0, flip=True)
        c1 = len(V); V.append(_v((cx + Rc * math.cos(a1), cy + Rc * math.sin(a1), cz)) if plane == "xy" else _v((cx, cy + Rc * math.cos(a1), cz + Rc * math.sin(a1))))
        fan(V, F, rings[-1], c1)
    return V, F


def sphere(r: float, center=(0, 0, 0), seg: int = 40, rings: int = 22):
    cx, cy, cz = center
    prof = [(r * math.sin(math.pi * k / rings), -r * math.cos(math.pi * k / rings)) for k in range(rings + 1)]
    prof[0] = (0.0, -r)
    prof[-1] = (0.0, r)
    V, F = lathe(prof, seg=seg, center=(cx, cy, cz))
    return V, F


# ---------- 五、平面轮廓（八角/圆角矩形）----------
def oct_plan(a: float, b: float, cx: float = 0.0, cz: float = 0.0,
             cut_x: float = 0.48, cut_z: float = 0.48, sub: int = 4) -> List[Tuple[float, float]]:
    """八边形平面轮廓：a 半宽(x)，b 半深(z)，cut_* 为切角占半边的比例。"""
    ax, az = a * cut_x, b * cut_z
    pts = [(a, -(b - az)), (a, (b - az)), (a - ax, b), (-(a - ax), b),
           (-a, b - az), (-a, -(b - az)), (-(a - ax), -b), (a - ax, -b)]
    out = []
    m = len(pts)
    for i in range(m):
        p, q = pts[i], pts[(i + 1) % m]
        for s in range(sub):
            t = s / sub
            out.append((cx + p[0] + (q[0] - p[0]) * t, cz + p[1] + (q[1] - p[1]) * t))
    return out


def circle_plan(r: float, cx: float = 0.0, cz: float = 0.0, n: int = 64) -> List[Tuple[float, float]]:
    return [(cx + r * math.cos(2 * math.pi * i / n), cz + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def resample_closed(pts: Sequence[Tuple[float, float]], n: int) -> List[Tuple[float, float]]:
    """把闭合折线按弧长重采样成 n 点（用于不同拓扑圈之间的放样）。"""
    m = len(pts)
    segs = []
    total = 0.0
    for i in range(m):
        p, q = pts[i], pts[(i + 1) % m]
        d = math.hypot(q[0] - p[0], q[1] - p[1])
        segs.append((total, d, p, q))
        total += d
    out = []
    for k in range(n):
        s = total * k / n
        for (s0, d, p, q) in segs:
            if s <= s0 + d or (s0, d, p, q) == segs[-1]:
                t = 0.0 if d < 1e-12 else (s - s0) / d
                out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
                break
    return out

# ---------- 六、四边形直纹放样（楔形流/直纹附件） ----------
def sq_ring(hy: float, hz: float, n: int = 16, cy: float = 0.0, cz: float = 0.0):
    """Chebyshev 方形边界：max(|fy|,|fz|)=1 → 真四直边（不是超椭圆鼓边）。
    n=16 时四个角正好落在 i=2,6,10,14。"""
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        m = max(abs(c), abs(s))
        out.append((cy + c / m * hy, cz + s / m * hz))
    return out


def ruled_loft(ring_a, ring_b, nsec: int = 13, ease_first: float = 0.0, ease_pow: float = 1.0):
    """两端环定、中间插值。默认线性（母线严格直线 = 直纹面）；
    给 ease_first/ease_pow 时，前段按 t**ease_pow 缓出（凹曲蹼/相切离壁），后段线性接到端口。"""
    V: List[Vec] = []
    F: List[tuple] = []
    n = len(ring_a)
    rings = []
    for j in range(nsec):
        t = j / (nsec - 1)
        if ease_first > 0.0 and t < ease_first:
            t = ease_first * (t / ease_first) ** ease_pow
        base = len(V)
        for k in range(n):
            ax, ay, az = ring_a[k]
            bx, by, bz = ring_b[k]
            V.append((ax + (bx - ax) * t, ay + (by - ay) * t, az + (bz - az) * t))
        rings.append([base + i for i in range(n)])
    for j in range(nsec - 1):
        quad_strip(V, F, rings[j], rings[j + 1])
    return V, F, rings


def rounded_sq_ring(hy: float, hz: float, n: int = 24, p: float = 3.4):
    """超椭圆方环：p 越大越方，p=2 为椭圆。端口「圆角方口」用它。"""
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        k = (abs(c) ** p + abs(s) ** p) ** (-1.0 / p)
        out.append((c * k * hy, s * k * hz))
    return out


def fillet_poly(pts, r: float, n_arc: int = 5):
    """给凸多边形每个角加圆角（半径 r）。尺寸按边 clamp，转得太急也不会翻。
    用于把硬八角身筒改成参考稿那样的「圆角方 + 大削角」。"""
    m = len(pts)
    out = []
    for i in range(m):
        p = pts[i - 1]
        q = pts[i]
        s = pts[(i + 1) % m]
        v1 = (p[0] - q[0], p[1] - q[1])
        v2 = (s[0] - q[0], s[1] - q[1])
        l1 = math.hypot(*v1)
        l2 = math.hypot(*v2)
        if l1 < 1e-9 or l2 < 1e-9:
            out.append(q)
            continue
        u1 = (v1[0] / l1, v1[1] / l1)
        u2 = (v2[0] / l2, v2[1] / l2)
        cosang = max(-1.0, min(1.0, u1[0] * u2[0] + u1[1] * u2[1]))
        ang = math.acos(cosang)
        if ang > math.pi - 1e-6:
            out.append(q)
            continue
        rr = min(r, 0.45 * l1, 0.45 * l2)
        t = rr / math.tan(ang / 2)          # 切点到角点的距离
        A = (q[0] + u1[0] * t, q[1] + u1[1] * t)
        B = (q[0] + u2[0] * t, q[1] + u2[1] * t)
        bis = (u1[0] + u2[0], u1[1] + u2[1])
        bl = math.hypot(*bis)
        if bl < 1e-9:
            out.append(q)
            continue
        bis = (bis[0] / bl, bis[1] / bl)
        cdist = rr / math.sin(ang / 2)
        C = (q[0] + bis[0] * cdist, q[1] + bis[1] * cdist)
        a0 = math.atan2(A[1] - C[1], A[0] - C[0])
        a1 = math.atan2(B[1] - C[1], B[0] - C[0])
        da = a1 - a0
        while da > math.pi:
            da -= 2 * math.pi
        while da < -math.pi:
            da += 2 * math.pi
        for k in range(n_arc + 1):
            a = a0 + da * k / n_arc
            out.append((C[0] + rr * math.cos(a), C[1] + rr * math.sin(a)))
    return out
