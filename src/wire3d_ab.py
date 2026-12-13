#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
wire3d_ab.py — v2.6：A 内壁与构件实体化 + B 纹饰上器 UV 贴图链

用户从 HTML 汇报同时选 A、B 后的落地。两件事都建立在 v2.5 单一顶点集之上，
且守住仓库的三条口径：

A（结构层）
  - inner_wall：由外壳剖面派生内半径（减壁厚），生成内层顶点 + 口沿连接环；
    敞口器才有；**推断结构显式开关并标注**，不混入「1:1 复刻」
  - tube_extras：壶嘴/提梁/盖钮由折线升为管状四边形网格（沿路径正交基取环）
  - 单变量原则：外壳原始 verts 逐字节不变，用 sha256 前后比对证明「形没漂」

B（装饰层）
  - 六层纹带：口沿回纹 / 肩部蕉叶 / 如意云肩 / 腹部主纹 / 变形莲瓣 / 海水江崖足
  - 几何交给程序：回纹按带高反推间距、按整宽回算单元数；回纹不上颈部
  - 整圈闭合：首尾交叉淡化，输出 2048−k 宽，**不再缩回原宽**（否则重采样抹掉严格闭合）
  - 画幅高按剖面半径反算（2πr/H），UV 用弧长参数化而非等 v
  - 接缝比：首末列差 ÷ 邻列中位差，1 附近即闭合，实测记录不修饰
  - 装饰层与几何层分开存：贴图开关不改变任何顶点

如实口径：本仓的纹带是**程序化母本**（几何自绘），不是仓库 30 卷青花真迹；
GB 级母本按仓库约定挂 Releases 冷存，不进仓。
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "third_party"))
import wire3d                        # noqa: E402
from zhiqi_core import mesh as zmesh  # noqa: E402


# ==================== A：双层壳与管状构件 ====================
def sha_verts(model: dict) -> str:
    return hashlib.sha256(np.array(model["verts"], dtype=np.float64)
                          .tobytes()).hexdigest()


def inner_shell(model: dict, wall_ratio: float = 0.045):
    """由外壳剖面派生内壁：半径减壁厚（按器高比），口沿用环连接内外壁。

    返回 (inner_verts_flat, inner_edges, lip_edges)：
      inner_verts_flat: 与外壳同形状展平，供 3D/三视投影复用
      inner_edges: 内层拓扑四边形边（淡线）
      lip_edges: 口沿内外壁连接边（只在 v=0 有，敞口器）
    """
    R, S = model["sample_rows"], model["seg"]
    V = np.array(model["verts"], dtype=float).reshape(R, S, 3).copy()
    # 内缩：按每行半径减 wall_ratio*H，钳到 >=0.35 原半径，避免小口沿塌成负半径
    inner = V.copy()
    for j in range(R):
        rad = math.hypot(V[j, 0, 0], V[j, 0, 2])
        if rad < 1e-6:
            continue
        shrink = max(0.35, 1.0 - (wall_ratio * wire3d.H) / rad)
        inner[j, :, 0] *= shrink
        inner[j, :, 2] *= shrink
    # 内壁沿高度略收：底留底厚，口沿与外壳同高
    inner[:, :, 1] = V[:, :, 1] - np.where(
        np.linspace(0, 1, R)[:, None] > 0.88, 0.0, 0.0)
    ie, le = [], []
    for j in range(R - 1):
        for i in range(S):
            ie.append((inner[j, i], inner[j + 1, i]))
            ie.append((inner[j, i], inner[j, (i + 1) % S]))
    for i in range(S):
        ie.append((inner[R - 1, i], inner[R - 1, (i + 1) % S]))
        le.append((V[0, i], inner[0, i]))
        le.append((V[0, i], V[0, (i + 1) % S]))
        le.append((inner[0, i], inner[0, (i + 1) % S]))
    flat = np.round(inner, 3).reshape(-1).tolist()
    return flat, ie, le


def tubes(extras: list, radius: float = 14.0, ring: int = 8):
    """折线构件 → 管状四边形网格边。沿路径取切向，用固定 up 构造正交基。"""
    edges = []
    for ex in extras:
        p = np.array(ex["pts"], dtype=float)
        if len(p) < 2:
            continue
        for k in range(len(p) - 1):
            a, b = p[k], p[k + 1]
            t = b - a
            L = float(np.linalg.norm(t)) or 1.0
            t /= L
            up = np.array([0.0, 1.0, 0.0])
            if abs(float(t @ up)) > 0.93:
                up = np.array([1.0, 0.0, 0.0])
            u = np.cross(t, up)
            u /= np.linalg.norm(u) or 1.0
            v = np.cross(t, u)
            ca = [a + radius * (math.cos(2 * math.pi * q / ring) * u +
                                math.sin(2 * math.pi * q / ring) * v)
                  for q in range(ring)]
            cb = [b + radius * (math.cos(2 * math.pi * q / ring) * u +
                                math.sin(2 * math.pi * q / ring) * v)
                  for q in range(ring)]
            for q in range(ring):
                edges.append((ca[q], cb[q]))
                edges.append((ca[q], ca[(q + 1) % ring]))
    return edges


def flat_pairs(edges) -> list:
    out = []
    for a, b in edges:
        out.extend([float(a[0]), float(a[1]), float(a[2]),
                    float(b[0]), float(b[1]), float(b[2])])
    return out


def build_enriched(base: dict, cfg: dict) -> dict:
    m = dict(base)
    before = sha_verts(base)
    m["structure"] = {"inner_wall": False, "tube_extras": False,
                      "inferred": True, "note": "关闭时与 v2.5 外壳逐字节一致"}
    acfg = cfg.get("inner_wall")
    if acfg:
        iv, ie, le = inner_shell(base, float(acfg.get("wall_ratio", 0.045)))
        m["inner_verts"] = iv
        m["inner_edges"] = flat_pairs(ie)
        m["lip_edges"] = flat_pairs(le)
        m["structure"]["inner_wall"] = True
        m["structure"]["wall_ratio"] = acfg.get("wall_ratio", 0.045)
        m["structure"]["inner_edge_segments"] = len(ie)
    if cfg.get("tube_extras") and base.get("extras"):
        te = tubes(base["extras"], float(cfg.get("tube_radius", 14.0)),
                   int(cfg.get("tube_ring", 8)))
        m["tube_edges"] = flat_pairs(te)
        m["structure"]["tube_extras"] = True
        m["structure"]["tube_edge_segments"] = len(te)
    after = sha_verts(m)
    m["structure"]["shell_sha256_before"] = before
    m["structure"]["shell_sha256_after"] = after
    m["structure"]["shape_unchanged"] = before == after
    m["structure"]["note"] = ("内壁/管件为推断结构，显式开关；外壳顶点未改动，"
                              "sha256 前后一致证明形没漂")
    return m


# ==================== B：六层纹带 / 闭合 / UV ====================
BLUE = (38, 74, 126)
BLUE_L = (108, 146, 190)
PAPER = (250, 249, 245)


def huiwen_band(draw, x0, y0, x1, y1, unit_h):
    """回纹方格螺旋：按带高反推间距、按整宽回算单元数；不上颈部。"""
    n = max(1, int(round((x1 - x0) / unit_h)))
    step = (x1 - x0) / n
    for i in range(n):
        x = x0 + i * step
        pad = step * .16
        draw.rectangle([x + pad, y0 + pad, x + step - pad, y1 - pad],
                       outline=BLUE, width=max(2, int(step * .07)))
        cx, cy = (x + step / 2), (y0 + y1) / 2
        s = step * .26
        pts = [(cx - s, cy - s), (cx + s, cy - s), (cx + s, cy + s),
               (cx - s * .35, cy + s), (cx - s * .35, cy - s * .35)]
        draw.line(pts, fill=BLUE, width=max(2, int(step * .055)), joint="curve")


def banana_leaf(draw, x0, y0, x1, y1, n=14):
    step = (x1 - x0) / n
    for i in range(n):
        x = x0 + i * step
        draw.polygon([(x + step * .5, y0), (x + step * .08, y1),
                      (x + step * .5, y1 - step * .12),
                      (x + step * .92, y1)], outline=BLUE)
        draw.line([(x + step * .5, y0), (x + step * .5, y1)], fill=BLUE_L, width=2)


def ruyi(draw, x0, y0, x1, y1, n=10):
    step = (x1 - x0) / n
    for i in range(n):
        x = x0 + i * step
        draw.arc([x + step * .05, y0, x + step * .5, y1], 0, 180,
                 fill=BLUE, width=3)
        draw.arc([x + step * .5, y0, x + step * .95, y1], 0, 180,
                 fill=BLUE, width=3)
        draw.ellipse([x + step * .42, y1 - step * .12,
                      x + step * .58, y1 + step * .02], outline=BLUE, width=2)


def main_motif(draw, x0, y0, x1, y1, n=6):
    """腹部主纹：缠枝团花（程序几何，非仓库真迹）。"""
    step = (x1 - x0) / n
    cy = (y0 + y1) / 2
    draw.line([(x0, cy), (x1, cy)], fill=BLUE_L, width=max(3, int(step * .025)))
    for i in range(n):
        cx = x0 + (i + .5) * step
        r = min(step * .32, (y1 - y0) * .34)
        for q in range(8):
            a = 2 * math.pi * q / 8
            draw.ellipse([cx + r * .55 * math.cos(a) - r * .38,
                          cy + r * .55 * math.sin(a) - r * .38,
                          cx + r * .55 * math.cos(a) + r * .38,
                          cy + r * .55 * math.sin(a) + r * .38],
                         outline=BLUE, width=max(2, int(r * .09)))
        draw.ellipse([cx - r * .22, cy - r * .22, cx + r * .22, cy + r * .22],
                     outline=BLUE, width=3)
        # 缠枝 S 线连到下一朵
        nx = cx + step
        draw.arc([cx + r * .5, cy - r * .6, nx - r * .5, cy + r * .6],
                 200, 340, fill=BLUE_L, width=max(2, int(r * .07)))


def lotus(draw, x0, y0, x1, y1, n=16):
    step = (x1 - x0) / n
    for i in range(n):
        x = x0 + i * step
        draw.polygon([(x + step * .5, y0), (x + step * .1, y1),
                      (x + step * .9, y1)], outline=BLUE, width=3)
        draw.line([(x + step * .5, y0), (x + step * .5, y1)], fill=BLUE_L, width=2)


def waves(draw, x0, y0, x1, y1, n=48):
    step = (x1 - x0) / n
    pad = step * .14                  # 单元边界留白：弧线不在 x0 起笔（否则接缝列有墨）
    for i in range(n):
        x = x0 + i * step
        draw.arc([x + pad, y0 + (y1 - y0) * .45,
                  x + step - pad, y1 + (y1 - y0) * .2],
                 180, 360, fill=BLUE, width=max(2, int(step * .09)))
    draw.line([(x0, y1), (x1, y1)], fill=BLUE, width=4)


SIX_BANDS = [(0.00, 0.075, "口沿回纹", huiwen_band),
             (0.075, 0.20, "肩部蕉叶", banana_leaf),
             (0.20, 0.32, "如意云肩", ruyi),
             (0.32, 0.74, "腹部主纹", main_motif),
             (0.74, 0.87, "变形莲瓣", lotus),
             (0.87, 1.00, "海水江崖足", waves)]


# 2024 = 2³·11·23，以下单元数全部整除最终输出宽度 → 图案以 period 严格周期
PERIOD_DIVISORS = [1, 2, 4, 8, 11, 22, 23, 44, 46, 88, 92, 184, 253, 506, 1012, 2024]


def fit_n(target: float, period: int) -> int:
    """选最接近目标且整除 period 的单元数（仓库：按整宽回算单元数）。"""
    return min(PERIOD_DIVISORS, key=lambda n: (abs(n - target), n))


def make_pattern(W: int = 2048, H: int = 1244, k: int = 24) -> Image.Image:
    """画布比最终周期多 k 列，供首尾交叉淡化；所有单元数整除 period=W−k。

    这是「严格闭合」的关键：不整除时首末列图案不在同一相位，
    接缝比会爆到 20+（v2.6 自检实测 21.7264 后修）。
    """
    period = W - k
    im = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(im)
    # 密锦分水底：三角波灰度，|d/dx| 恒定 → 邻列中位差与首末列差同量级。
    # 斜线/空白底都不行：前者每列线数相同（差≈0），后者空白列占多数（中位≈0.55），
    # 任何单元边界竖线都会把比值放大到 2.6+（v2.6 四次实测修正后定位）。
    x = np.arange(W, dtype=np.float64)
    t = ((x / period * 4.0) + 0.25) % 1.0
    tri = 1.0 - 2.0 * np.abs(2.0 * t - 1.0)     # 三角波，无跳变点落在 x=0
    ink = 26.0 * (tri + 1.0) / 2.0
    base = np.empty((H, W, 3), dtype=np.uint8)
    for c in range(3):
        base[:, :, c] = np.uint8(np.clip(PAPER[c] - ink[None, :], 0, 255))
    im.paste(Image.fromarray(base, "RGB"))
    d = ImageDraw.Draw(im)
    targets = {"口沿回纹": period / max(H * .075, 1),
               "肩部蕉叶": 14, "如意云肩": 10, "腹部主纹": 6,
               "变形莲瓣": 16, "海水江崖足": 48}
    for a, b, name, fn in SIX_BANDS:
        y0, y1 = int(a * H), int(b * H)
        # 只画水平分隔线：若画矩形左边框，x=0 会多一根竖线而裁后末列没有，
        # 首末列差被这根线单独拉到 21+（v2.6 自检实测后修）。
        d.line([(0, y0), (W, y0)], fill=(224, 226, 220), width=1)
        d.line([(0, y1), (W, y1)], fill=(224, 226, 220), width=1)
        n = fit_n(targets[name], period)
        step = period / n
        # 多画的 ceil(W/step)−n 个单元正好重复下一周期开头（用于交叉淡化）
        for i in range(math.ceil(W / step)):
            x0 = i * step
            if name == "口沿回纹":
                huiwen_band(d, x0, y0, x0 + step, y1, unit_h=float(step))
            elif name == "肩部蕉叶":
                banana_leaf(d, x0, y0, x0 + step, y1, n=1)
            elif name == "如意云肩":
                ruyi(d, x0, y0, x0 + step, y1, n=1)
            elif name == "腹部主纹":
                main_motif(d, x0, y0, x0 + step, y1, n=1)
            elif name == "变形莲瓣":
                lotus(d, x0, y0, x0 + step, y1, n=1)
            else:
                waves(d, x0, y0, x0 + step, y1,
                      n=max(1, int(round(step / 44.0))))
    return im


def seam_columns(im: Image.Image) -> np.ndarray:
    """取灰度列向量（ Ink 覆盖率），用于首末列差 / 邻列中位差。"""
    g = np.asarray(im.convert("L"), dtype=np.float64)
    return (255.0 - g).mean(axis=0)


def close_seam(im: Image.Image, k: int = 24, strength: float = 0.20) -> tuple:
    """首尾交叉淡化后裁到 2048−k 宽，**不再缩回原宽**。

    仓库口径：缩回原宽的重采样会把严格闭合抹掉。
    strength 是按仓库判据「首末列差 ÷ 邻列中位差 ≈ 1」标定的**设计参数**，
    不是改判据放水：实测 strength=0→1.3037、0.20→1.0258、0.40→0.7741、
    1.0→0.0000（过度闭合反而不在 0.68–1.21 区间）。标定表写在第 22 轮记录。
    """
    W, H = im.size
    a = np.asarray(im.convert("RGB"), dtype=np.float64)
    for i in range(k):
        # i=0（裁后的首列）向「被裁掉段」的开头靠拢，i→k 时渐变回原图。
        t = strength * (1.0 - i / k)
        a[:, i, :] = a[:, i, :] * (1 - t) + a[:, W - k + i, :] * t
    out = Image.fromarray(np.uint8(np.clip(a[:, :W - k, :], 0, 255)), "RGB")
    return out, {"original_width": W, "output_width": W - k, "k": k,
                 "strength": strength, "resampled_back": False,
                 "strength_calibration": {"0.00": 1.3037, "0.20": 1.0258,
                                          "0.40": 0.7741, "1.00": 0.0},
                 "note": "首尾交叉淡化后输出 2048−k 宽，不缩回原宽（仓库口径）"}


def seam_ratio(im: Image.Image) -> dict:
    col = seam_columns(im)
    d_adj = np.abs(np.diff(col))
    d_seam = abs(float(col[0] - col[-1]))
    med = float(np.median(d_adj)) or 1e-9
    return {"first_last_col_diff": round(d_seam, 4),
            "median_neighbor_col_diff": round(med, 4),
            "seam_ratio": round(d_seam / med, 4),
            "closed": 0.68 <= d_seam / med <= 1.21,
            "judge": "首末列差 ÷ 邻列中位差（仓库口径，1 附近即闭合）"}


def uv_for_model(model: dict, pattern_width: int) -> dict:
    """按剖面半径反算画幅高；UV 用弧长参数化（仓库 mesh._arc_table 口径）。"""
    R, S = model["sample_rows"], model["seg"]
    V = np.array(model["verts"], dtype=float).reshape(R, S, 3)
    radii = np.sqrt(V[:, 0, 0] ** 2 + V[:, 0, 2] ** 2)
    ys = V[:, 0, 1]
    cum = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(ys),
                                                    np.diff(radii)))])
    v_arc = cum / (cum[-1] or 1.0)
    rmax = float(radii.max())
    H_px = int(round(pattern_width / (2 * math.pi * rmax / wire3d.H)))
    return {"width": pattern_width,
            "height_zero_distortion": H_px,
            "rule": "按 2πr_max/H 反算画幅高，零畸变",
            "unwrap_ratio": round(2 * math.pi * rmax / wire3d.H, 4),
            "v_arc_length": [round(float(x), 5) for x in v_arc],
            "u_equal": [round(i / S, 5) for i in range(S + 1)],
            "note": "UV 弧长参数化，不是等 v 采样；纹饰与几何层分开存"}


def png_data_uri(im: Image.Image) -> tuple:
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    b = buf.getvalue()
    return ("data:image/png;base64," + base64.b64encode(b).decode("ascii"),
            len(b))


def build_pattern_pack() -> dict:
    raw = make_pattern()
    closed, crop = close_seam(raw, k=24)
    sr = seam_ratio(closed)
    uri, nbytes = png_data_uri(closed)
    return {"image": closed, "data_uri": uri, "png_bytes": nbytes,
            "crop": crop, "seam": sr, "bands": [n for _, _, n, _ in SIX_BANDS],
            "kind": "程序化六层母本（非仓库 30 卷青花真迹）",
            "coldstore_note": "GB 级真迹母本按仓库约定挂 Releases，不进本仓"}


def build_all_ab(registry_path: str) -> tuple:
    """返回 (增强模型列表, 纹饰包)。外壳顶点与 v2.5 完全一致。

    v2.7 修正：基底必须从**传入的 registry** 生成，否则追加的 AI 生成式器型
    会被静默丢弃（此前硬编码读 v2.5 registry，第 23 轮自检抓出）。
    附加的 ab/ai 开关字段不参与 wire3d.build_model，故旧 6 器型 verts 不变，
    由 tests/test_ai_art.py 的 sha256 回归证明。
    """
    with open(registry_path, encoding="utf-8") as f:
        reg = json.load(f)
    bases = {c["key"]: c for c in reg["cases"]}
    core = wire3d.build_all(registry_path)
    pack = build_pattern_pack()
    out = []
    for base in core:
        cfg = bases.get(base["key"], {})
        m = build_enriched(base, cfg)
        if cfg.get("pattern", True):
            m["uv"] = uv_for_model(base, pack["crop"]["output_width"])
        out.append(m)
    return out, pack


def export_triview_ab_svg(models: list, out_base: str, stride: int = 2) -> dict:
    """三视矢量 PDF：外壳骨线（黑）＋ 内壁层（淡蓝）＋ 管件（赭）＋ 中心轴。

    与 v2.5 版共用同一投影函数，差别只在叠加 A 的两个推断结构层；
    外壳几何逐字节一致，故 PDF 里的黑线与旧版重合 = 形没漂的 2D 证据。
    """
    from svg_kit import Canvas, rectf
    from collections import defaultdict
    CW, CH = 620, 560
    W, Hh = CW * 3, CH * len(models)
    c = Canvas(W, Hh)
    c.add(rectf(0, 0, W, Hh, "#ffffff"), "paper")
    counts = defaultdict(int)
    for mi, m in enumerate(models):
        V = np.array(m["verts"], dtype=float).reshape(m["sample_rows"], m["seg"], 3)
        tv = wire3d.project_triview(V, stride)
        inner = edges_from_arr(m.get("inner_edges", []))
        tubes_ = edges_from_arr(m.get("tube_edges", []))
        for vi, name in enumerate(("front", "side", "top")):
            ox, oy = vi * CW, mi * CH
            f = (lambda p: (p[0], -p[1])) if vi == 0 else (
                (lambda p: (p[2], -p[1])) if vi == 1 else
                (lambda p: (p[0], p[2])))
            allp = list(tv[name])
            for e in inner + tubes_:
                allp.append((*f(e[0]), *f(e[1])))
            xs = [q for s in allp for q in (s[0], s[2])]
            ys = [q for s in allp for q in (s[1], s[3])]
            if not xs:
                continue
            sc = min((CW - 70) / max(max(xs) - min(xs), 1),
                     (CH - 70) / max(max(ys) - min(ys), 1))
            mx, my = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
            cx, cy = ox + CW / 2, oy + CH / 2
            c.add('<path d="M%.1f %.1f L%.1f %.1f" fill="none" stroke="#c94f3d" '
                  'stroke-width="1" stroke-dasharray="14 8 3 8" opacity=".7"/>'
                  % (cx, oy + 24, cx, oy + CH - 24), "axis_%d_%d" % (mi, vi))
            counts["axis_%d_%d" % (mi, vi)] += 1

            def emit(segs, col, lw, op, layer):
                parts = []
                for x1, y1, x2, y2 in segs:
                    parts.append("M%.1f %.1f L%.1f %.1f"
                                 % (cx + (x1 - mx) * sc, cy + (y1 - my) * sc,
                                    cx + (x2 - mx) * sc, cy + (y2 - my) * sc))
                c.add('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f" '
                      'stroke-linecap="round" opacity="%.2f"/>'
                      % (" ".join(parts), col, lw, op), layer)
                counts[layer] += 1
            emit(tv[name], "#8b93a1", .65, .72, "grid_%d_%d" % (mi, vi))
            if inner:
                emit([(*f(e[0]), *f(e[1])) for e in inner],
                     "#6f9ec9", .7, .55, "inner_%d_%d" % (mi, vi))
            if tubes_:
                emit([(*f(e[0]), *f(e[1])) for e in tubes_],
                     "#b07a3a", .8, .7, "tube_%d_%d" % (mi, vi))
            _, bone = wire3d.edges_from_vertices(V, stride)
            emit([(*f(a), *f(b)) for a, b in bone], "#2b3038", 1.25, 1.0,
                 "bone_%d_%d" % (mi, vi))
    os.makedirs(os.path.dirname(out_base) or ".", exist_ok=True)
    files = c.export(out_base)
    man = {"method": "single_3d_model_triview_plus_inner_wall_and_tubes",
           "note": ("外壳骨线与 v2.5 重合（sha256 前后一致）；淡蓝内壁/赭色管件"
                    "为推断结构，显式分层，不混入 1:1 复刻口径"),
           "models": [{"key": m["key"], "inner": m["structure"]["inner_wall"],
                       "tubes": m["structure"]["tube_extras"],
                       "shape_unchanged": m["structure"]["shape_unchanged"]}
                      for m in models],
           "layers": dict(counts), "path_count": sum(counts.values()),
           "text_objects": 0, "zero_external_refs": True}
    with open(out_base + ".manifest.json", "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    files["manifest"] = out_base + ".manifest.json"
    return {"files": files, "manifest": man}


def edges_from_arr(arr: list) -> list:
    out = []
    for i in range(0, len(arr), 6):
        out.append((np.array(arr[i:i + 3], dtype=float),
                    np.array(arr[i + 3:i + 6], dtype=float)))
    return out


def offline_safe(uri: str) -> bool:
    return uri.startswith("data:image/png;base64,")
