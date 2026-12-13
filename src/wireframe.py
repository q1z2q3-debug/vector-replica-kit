# -*- coding: utf-8 -*-
"""
wireframe.py — 纯线框拓扑三视图渲染器（第二个案例新增）

与 build.py 的关系：复用 svg_kit 的 Canvas / make_revolve / circle / poly / line，
只新增「本案例特有的构件」与「曲线母线生成器」。

【重要的泛化】
第一个案例（水洗）的边缘是直线，于是 lerp_profile() 严格线性插值。
但「参数化」不等于「强制直线」——母线形态必须由参考图决定：
  直线边缘 → lerp_profile()
  曲面边缘 → arc_profile()（椭圆弧 / 正弦型），本文件提供
edge_straightness() 是判断该用哪一种的测量工具，不是硬性设计约束。
"""
from __future__ import annotations

import math
from typing import Callable, List, Sequence

from svg_kit import (Canvas, line, circle, poly, rectf, make_revolve,
                     PAPER, INK, MID, MESH)

Pt = tuple

# 本案例：白底 + 蓝灰细线
WIRE = "#5a6274"
WIRE_LIGHT = "#7d8496"


def arc_profile(y0: float, y1: float, R: float, yc: float, ry,
                n: int = 18, clip_r: float | None = None) -> List[Pt]:
    """椭圆弧母线：r(y) = R·sqrt(1 − ((y−yc)/ry)²)。

    用于球面/鼓腹类旋转体。ry 可为单值或 (ry_up, ry_dn) 元组——上下曲率不同，
    用来复刻「上腹缓、下腹急收」的鼓腹壶身。clip_r 把端部截成平口/平底。
    """
    ry_up, ry_dn = (ry, ry) if isinstance(ry, (int, float)) else ry
    out = []
    for i in range(n + 1):
        y = y0 + (y1 - y0) * i / n
        curv = ry_up if y <= yc else ry_dn
        v = 1 - ((y - yc) / curv) ** 2
        r = R * math.sqrt(max(v, 0.0))
        if clip_r is not None:
            r = max(r, clip_r)
        out.append((r, y))
    return out


def smooth_profile(knots: Sequence[Pt], n: int = 4) -> List[Pt]:
    """余弦插值折线母线：段间平滑过渡，用于葫芦钮等圆润回转体。

    与 poly_profile 的区别：poly_profile 保留折角（适合锥台/棱带），
    smooth_profile 用 (1−cos(πt))/2 消除折角（适合曲面）。
    """
    out = []
    for a, b in zip(knots[:-1], knots[1:]):
        for i in range(n):
            t = (1 - math.cos(math.pi * i / n)) / 2
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    out.append(knots[-1])
    return out


def poly_profile(knots: Sequence[Pt], n: int = 4) -> List[Pt]:
    """折线母线（分段线性，段内可加密）。用于葫芦钮、锥台等由多段构成的形体。"""
    out = []
    for a, b in zip(knots[:-1], knots[1:]):
        for i in range(n):
            t = i / n
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    out.append(knots[-1])
    return out


def revolve(c: Canvas, cx: float, profile: Sequence[Pt], k: float = 0.115,
            meridians: int = 24, layer: str = "mesh",
            col: str = WIRE, w: float = 0.9, phase: float = 0.0):
    """母线 → 经纬四边形拓扑网格，直接落到分层 Canvas。"""
    lat, lon, arc, proj = make_revolve(profile, cx=cx, k=k,
                                       meridians=meridians, phase=phase)
    # make_revolve 用 MESH 配色；此处统一换成案例线色并按层写入
    def recolor(s: str) -> str:
        return s.replace(MESH, col)
    c.extend([recolor(e) for e in lat + lon], layer)
    return arc, proj


def ellipse_band(c: Canvas, cx: float, r: float, y0: float, y1: float,
                 k: float = 0.115, meridians: int = 24,
                 col: str = WIRE, w: float = 0.9, layer: str = "outline"):
    """扁平圆盘边沿：上下两条椭圆 + 短竖线（拓扑带）。返回 proj 供复用。"""
    def proj(th):
        return (cx + r * math.cos(th), (y0 + y1) / 2)

    def arc(y, c_=col, w_=w):
        pts = [(cx + r * math.cos(2 * math.pi * i / 96),
                y + r * k * math.sin(2 * math.pi * i / 96))
               for i in range(97)]
        return poly(pts, c_, w_)
    c.add(arc(y0), layer)
    c.add(arc(y1), layer)
    for j in range(meridians):
        th = 2 * math.pi * j / meridians
        x = cx + r * math.cos(th)
        dy = r * k * math.sin(th)
        c.add(line(x, y0 + dy, x, y1 + dy, col, w * .8), layer)


def tube(c: Canvas, p0: Pt, p1: Pt, r0: float, r1: float,
         segs: int = 8, meridians: int = 8, k: float = 0.115,
         col: str = WIRE, w: float = 0.9, layer: str = "mesh",
         cap: bool = True, cap_k: float | None = None):
    """斜轴锥台：沿 p0→p1 渐缩，画纵向母线 + 横向环线 + 端口椭圆。

    用于壶嘴（正视为斜锥台、俯视为渐扩台）与把手俯视投影。
    """
    ax, ay = p0
    bx, by = p1
    dx, dy = bx - ax, by - ay
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux           # 法向
    # 纵向母线
    for j in range(meridians):
        th = 2 * math.pi * j / meridians
        pts = []
        for i in range(segs + 1):
            t = i / segs
            rad = r0 + (r1 - r0) * t
            ox, oy = nx * rad * math.cos(th), ny * rad * math.cos(th)
            ez = rad * k * math.sin(th)
            pts.append((ax + ux * (L * t) + ox + uy * ez,
                        ay + uy * (L * t) + oy - ux * ez))
        c.add(poly(pts, col, w * .8, .85), layer)
    # 横向环线
    for i in range(1, segs):
        t = i / segs
        rad = r0 + (r1 - r0) * t
        ox, oy = ax + ux * L * t, ay + uy * L * t
        pts = []
        for j in range(49):
            th = 2 * math.pi * j / 48
            ez = rad * k * math.sin(th)
            pts.append((ox + nx * rad * math.cos(th) + uy * ez,
                        oy + ny * rad * math.cos(th) - ux * ez))
        c.add(poly(pts, col, w * .85), layer)
    if cap:
        ck = k if cap_k is None else cap_k
        # 端口位于垂直管轴的平面：长轴沿法向(nx,ny)，短轴沿管轴(ux,uy)。
        # cap_k=1 → 圆；<1 → 椭圆。旧实现把深度全压到 (uy,-ux) 上，
        # 对水平管会退化成一条竖线。
        def cap_ring(rad):
            return [(bx + nx * rad * math.cos(2 * math.pi * j / 48)
                     + ux * rad * ck * math.sin(2 * math.pi * j / 48),
                     by + ny * rad * math.cos(2 * math.pi * j / 48)
                     + uy * rad * ck * math.sin(2 * math.pi * j / 48))
                    for j in range(49)]
        c.add(poly(cap_ring(r1), col, w), "outline")
        c.add(poly(cap_ring(r1 * .74), col, w * .85), "outline")


def d_ring(c: Canvas, cx: float, cy: float, rx: float, ry: float,
           width: float, segs: int = 14, col: str = WIRE,
           w: float = 0.9, layer: str = "mesh"):
    """D 形把手：闭合椭圆环（外/内轮廓）+ 沿角度的横向分段网格。

    参考图为完整闭合的 D 形环，右侧与壶身相接；环体本身不开放。
    """
    n = 96
    def ring(rx_, ry_):
        return [(cx + rx_ * math.cos(2 * math.pi * i / n),
                 cy + ry_ * math.sin(2 * math.pi * i / n))
                for i in range(n + 1)]
    outer, inner = ring(rx, ry), ring(rx - width, ry - width)
    c.add(poly(outer, col, w), "outline")
    c.add(poly(inner, col, w), "outline")
    for i in range(segs + 1):
        k = int(i / segs * n)
        c.add(line(outer[k][0], outer[k][1], inner[k][0], inner[k][1],
                   col, w * .8, op=.85), layer)
    return outer, inner


def d_handle(c: Canvas, cx: float, cy: float, rx: float, ry: float,
             width: float, segs_arc: int = 10, stem_to: float | None = None,
             stem_w: float = 26, col: str = WIRE, w: float = 0.9,
             layer: str = "mesh"):
    """C/D 形把手：左半椭圆环带 + 上下两段短杆接壶身，右侧中间留空。

    参考图里把手不是闭合直边环，而是弧环两端各伸出一段贴到壶身，
    中段能看到纸底。stem_to 为连接段终点 x（壶身侧）。
    """
    n = segs_arc * 4
    def arc(off, rx_, ry_):
        O = cx - off
        return [(O + rx_ * math.cos(math.pi / 2 + math.pi * i / n),
                 cy + ry_ * math.sin(math.pi / 2 + math.pi * i / n))
                for i in range(n + 1)]
    outer, inner = arc(0, rx, ry), arc(width, rx - width, ry - width)
    c.add(poly(outer, col, w), "outline")
    c.add(poly(inner, col, w), "outline")
    # 环带横向拓扑分段
    for i in range(segs_arc + 1):
        k = int(i / segs_arc * n)
        c.add(line(outer[k][0], outer[k][1], inner[k][0], inner[k][1],
                   col, w * .8, op=.85), layer)
    # 上下两端短杆接壶身：上下边必须精确对齐弧环的外/内端点，
    # 否则环带端点悬空，会出现缺口（曾靠缩略图验收漏掉）。
    if stem_to is not None:
        # 环带端点是斜的：外端 (cx, cy∓ry) → 内端 (cx-width, cy∓(ry-width))。
        # 短杆左边界必须沿这条斜线，才能与环带无缝闭合。
        for sign in (-1, 1):
            if sign < 0:
                p_out, p_in = (cx, cy - ry), (cx - width, cy - ry + width)
            else:
                p_out, p_in = (cx, cy + ry), (cx - width, cy + ry - width)
            ya, yb = p_out[1], p_in[1]
            c.add(line(p_out[0], ya, stem_to, ya, col, w), "outline")
            c.add(line(p_in[0], yb, stem_to, yb, col, w), "outline")
            c.add(line(p_out[0], ya, p_in[0], yb, col, w), "outline")
            for i in range(1, 4):
                t = i / 4
                x = p_out[0] + (stem_to - p_out[0]) * t
                c.add(line(x, ya, x, yb, col, w * .8, op=.85), layer)
    return outer, inner


def top_radial_grid(c: Canvas, cx: float, cy: float, r0: float, r1: float,
                    circles: int = 9, rays: int = 28,
                    col: str = WIRE, w: float = 0.85, layer: str = "mesh",
                    ray_phase: float = 0.0):
    """俯视辐射 + 同心拓扑网格。"""
    for i in range(1, circles + 1):
        c.add(circle(cx, cy, r0 + (r1 - r0) * i / circles, col, w * .8, .85), layer)
    for j in range(rays):
        th = ray_phase + 2 * math.pi * j / rays
        c.add(line(cx + r0 * math.cos(th), cy + r0 * math.sin(th),
                   cx + r1 * math.cos(th), cy + r1 * math.sin(th), col, w * .8, op=.85), layer)
