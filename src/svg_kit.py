# -*- coding: utf-8 -*-
"""
svg_kit.py — 零字体依赖的矢量绘图原语

关键决策：所有文字都通过 fontTools 在生成期转成 <path>，
最终 SVG / PDF 里 0 个文字对象，任何设备打开都不会缺字、不会乱码。
这是「可交付性」的根，不是排版偏好。
"""
from __future__ import annotations

import math
import os
from typing import Iterable, List, Sequence, Tuple

from fontTools.ttLib import TTCollection, TTFont
from fontTools.pens.svgPathPen import SVGPathPen

# 字体仅用于「生成期」把字形轮廓算出来，不进入产物
# 端口化（v4.3）：不再硬编码单一发行版的字体路径，按候选表逐个试，找不到才报错。
def _open_font(path: str):
    if path.lower().endswith(".ttc"):
        return TTCollection(path).fonts[0]
    return TTFont(path)


def _first_font(cands: Sequence[str]) -> TTFont:
    for p in cands:
        if os.path.exists(p):
            return _open_font(p)
    raise FileNotFoundError("找不到可用字体，试过：%s" % ", ".join(cands))


CN = _first_font([
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "/System/Library/Fonts/PingFang.ttc",
])
EN = _first_font([
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/opentype/noto/NotoSans-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
])
_CJK = (CN.getBestCmap(), CN.getGlyphSet(), CN["head"].unitsPerEm)
_LAT = (EN.getBestCmap(), EN.getGlyphSet(), EN["head"].unitsPerEm)

Pt = Tuple[float, float]

# 配色（米黄坐标纸 / 墨黑 / 网格灰 / 朱红 / 尺寸赭）
PAPER = "#eee7d9"
GRID = "#dbd2be"
INK = "#2b2824"
MID = "#6f6759"
MESH = "#9a9080"
RED = "#b45a48"
DIM = "#514a40"
DM = "#8a5a3c"
DML = "#b9a58f"


def text_path(x: float, y: float, s: str, size: float, fill: str = INK,
              anchor: str = "start", font: str = "cn", spacing: float = 0) -> str:
    """把字符串渲染为轮廓路径组；返回 SVG 片段，绝不产生 <text>。"""
    cmap, gs, upm = _CJK if font == "cn" else _LAT
    sc = size / upm
    widths = []
    for ch in s:
        n = cmap.get(ord(ch))
        widths.append(gs[n].width * sc + spacing if n else size * .5 + spacing)
    total = sum(widths)
    cur = x - total / 2 if anchor == "middle" else (x - total if anchor == "end" else x)
    out = []
    for ch, w in zip(s, widths):
        n = cmap.get(ord(ch))
        if n:
            pen = SVGPathPen(gs)
            gs[n].draw(pen)
            out.append('<g transform="translate(%.2f %.2f) scale(%.7f %.7f)">'
                       '<path d="%s" fill="%s"/></g>'
                       % (cur, y, sc, -sc, pen.getCommands(), fill))
        cur += w
    return "".join(out)


def line(x1: float, y1: float, x2: float, y2: float, c: str = MID,
         w: float = 1.0, dash: str = "", op: float = 1.0) -> str:
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    return ('<path d="M%.2f %.2f L%.2f %.2f" fill="none" stroke="%s" '
            'stroke-width="%.2f" stroke-opacity="%s"%s/>'
            % (x1, y1, x2, y2, c, w, op, d))


def rectf(x: float, y: float, w: float, h: float, fill: str, rx: float = 0) -> str:
    return '<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" rx="%.2f" fill="%s"/>' % (
        x, y, w, h, rx, fill)


def poly(pts: Sequence[Pt], c: str = INK, w: float = 1.2,
         op: float = 1.0, fill: str = "none", close: bool = False) -> str:
    d = "M" + " L".join("%.2f %.2f" % p for p in pts) + (" Z" if close else "")
    return '<path d="%s" fill="%s" stroke="%s" stroke-width="%.2f" stroke-opacity="%s"/>' % (
        d, fill, c, w, op)


def circle(cx: float, cy: float, r: float, c: str = INK, w: float = 1.4,
           op: float = 1.0, dash: str = "") -> str:
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    return ('<circle cx="%.2f" cy="%.2f" r="%.2f" fill="none" stroke="%s" '
            'stroke-width="%.2f" stroke-opacity="%s"%s/>'
            % (cx, cy, r, c, w, op, d))


def arrow(x1: float, y1: float, x2: float, y2: float,
          c: str = DIM, w: float = 1.0) -> str:
    """实心箭头 + 杆，用于尺寸线端点。"""
    a = math.atan2(y2 - y1, x2 - x1)
    L = 11
    p1 = (x2 - L * math.cos(a - .4), y2 - L * math.sin(a - .4))
    p2 = (x2 - L * math.cos(a + .4), y2 - L * math.sin(a + .4))
    d = "M%.2f %.2f L%.2f %.2f L%.2f %.2f Z" % (p1[0], p1[1], x2, y2, p2[0], p2[1])
    return line(x1, y1, x2, y2, c, w) + '<path d="%s" fill="%s"/>' % (d, c)


class Canvas:
    """收集 SVG 片段并按层导出。层分离让后期可单独改颜色/隐藏标注。"""

    def __init__(self, width: int = 2048, height: int = 1152):
        self.w, self.h = width, height
        self.layers: dict = {}

    def add(self, el: str, layer: str = "base") -> None:
        self.layers.setdefault(layer, []).append(el)

    def extend(self, els: Iterable[str], layer: str = "base") -> None:
        for e in els:
            self.add(e, layer)

    def svg(self) -> str:
        body = "\n".join(
            "<!-- layer: %s -->\n%s" % (k, "\n".join(v))
            for k, v in self.layers.items() if v
        )
        return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
                'viewBox="0 0 %d %d">\n%s\n</svg>'
                % (int(self.w * .75), int(self.h * .75), self.w, self.h, body))

    def export(self, base: str, png_width: int = 2048) -> dict:
        import xml.etree.ElementTree as ET
        import cairosvg
        p_svg = base + ".svg"
        with open(p_svg, "w", encoding="utf-8") as f:
            f.write(self.svg())
        ET.parse(p_svg)  # 结构自检
        cairosvg.svg2pdf(url=p_svg, write_to=base + ".pdf")
        cairosvg.svg2png(url=p_svg, write_to=base + "_preview.png",
                         output_width=png_width,
                         output_height=int(png_width * self.h / self.w))
        return {"svg": p_svg, "pdf": base + ".pdf", "png": base + "_preview.png",
                "bytes": os.path.getsize(base + ".pdf")}


# ---------------- 尺寸标注原语 ----------------
def ext(x1, y1, x2, y2) -> str:
    return line(x1, y1, x2, y2, DML, 0.8, op=0.95)


def dim_v(x, y1, y2, label, fs=16, bg=PAPER) -> str:
    o = [line(x, y1, x, y2, DM, 1.0),
         arrow(x, y1, x, y1 + 13, DM, 1.0),
         arrow(x, y2, x, y2 - 13, DM, 1.0)]
    # 纸色底衬，避免数字与轮廓/网格叠压
    o.append('<g transform="translate(%.1f,%.1f) rotate(-90)">'
             '<rect x="-32" y="-12" width="64" height="18" fill="%s" opacity="0.9"/>%s</g>'
             % (x - 7, (y1 + y2) / 2, bg, text_path(0, 0, label, fs, DM, "middle")))
    return "".join(o)


def dim_h(y, x1, x2, label, fs=16) -> str:
    return (line(x1, y, x2, y, DM, 1.0)
            + arrow(x1, y, x1 + 13, y, DM, 1.0)
            + arrow(x2, y, x2 - 13, y, DM, 1.0)
            + text_path((x1 + x2) / 2, y - 7, label, fs, DM, "middle"))


def leader(pts: Sequence[Pt], label: str, lx: float, ly: float, fs: float = 14) -> str:
    return poly(pts, DM, 0.95, 0.9) + text_path(lx, ly, label, fs, DM)


def seal(x, y, w, h, s: str, rx: float = 7) -> str:
    """竖排黑底白字印章，文字同样是轮廓路径。"""
    o = [rectf(x, y, w, h, INK, rx)]
    fs = min(w * .58, (h - 20) / 4.45)
    for i, ch in enumerate(s):
        o.append(text_path(x + w / 2, y + 16 + fs * (i + .80), ch, fs, PAPER, "middle"))
    return "".join(o)


# ---------------- 旋转体几何 ----------------
def make_revolve(profile: Sequence[Pt], cx: float = 0, k: float = 0.115,
                 meridians: int = 24, phase: float = 0.0):
    """由母线生成旋转体的经纬四边形拓扑网格。

    profile: [(radius_px, y_px)] —— 母线端点；线性插值即保证「直线边缘」。
    cx: 视图中心 x；k: 椭圆压扁系数（纬线在 y 方向的投影比例）。
    返回 (纬线片段, 经线片段, arc 函数, proj 函数)。
    约定：前缘(sin(th)>0)实线、后缘淡，形成可读的拓扑层次。
    """
    def proj(c, r, yc, th):
        return (c + r * math.cos(th), yc + r * k * math.sin(th))

    def arc(c, r, yc, t0, t1, n=60, c_=MESH, w=.85, op=.85, fill="none"):
        return poly([proj(c, r, yc, t0 + (t1 - t0) * i / n)
                     for i in range(n + 1)], c_, w, op, fill)

    lat = []
    for r, yc in profile[1:-1]:
        lat.append(arc(cx, r, yc, 0, math.pi))
        lat.append(arc(cx, r, yc, math.pi, 2 * math.pi, w=.7, op=.42))
    lon = []
    for j in range(meridians):
        th = phase + 2 * math.pi * j / meridians
        pts = [proj(cx, r, yc, th) for r, yc in profile]
        front = math.sin(th) > 0
        lon.append(poly(pts, MESH, .85 if front else .7, .85 if front else .42))
    return lat, lon, arc, proj


def lerp_profile(a: Pt, b: Pt, n: int) -> List[Pt]:
    """严格线性插值 —— 防止缓入缓出把直线边缘画成弧线。"""
    return [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
            for i in range(n + 1)]
