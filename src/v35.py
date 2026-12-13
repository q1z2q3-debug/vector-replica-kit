#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v35.py — v3.5「继续进度」数据层：补最后两条文档口径

用户「永久保存沙箱永久使用。继续进度」：
  ① 永久保存：见 snapshot.py（可自举恢复快照，不依赖某个沙箱实例）
  ② 继续进度：把 v3.4 重校核剩下的 2 条待做做完
     D16 曼陀罗三转（外 1.09 / 中 0.81）纯几何母本，校回纹与放射
     D17 七子记 · 一藤七瓜，绕器七角度，每 52° 一帧

诚实口径（延续 B26）：文档给的 1.09 / 0.81 / 52° 是**它那件器型**的实测或取整标注，
本链自己的实测值如实记录，不硬套、不改判据 0.68–1.21。
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d_ab as wab      # noqa: E402
import v34                   # noqa: E402
import classical_forms as cf  # noqa: E402

AS = os.path.join(ROOT, "examples/v35/assets")
FO = os.path.join(ROOT, "examples/v35/forms")
W, H = 2048, 1244
BAND_EDGES = v34.BAND_EDGES


def _sha(p: str) -> str:
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


# ---------------- D16 曼陀罗三转：纯几何母本 ----------------
def mandala_outer(seed=20261214) -> Image.Image:
    """外转：肩部回纹程序绘、格子近方；等分交给程序（整除 period）。"""
    im = Image.new("L", (W, H), 250)
    d = ImageDraw.Draw(im)
    period = W
    # 肩部带（v∈[0.20,0.32]）回纹，单元数整除 2048 → 格子近方
    y0, y1 = int(.20 * H), int(.32 * H)
    n = 64
    step = period / n
    cell_h = y1 - y0
    # 近方：step=32px，按带高反推画方螺旋
    s = min(step * .78, cell_h * .78)
    for j in range(-1, n + 1):
        x = j * step
        for q in range(3):
            r = s * (1 - .26 * q) / 2
            d.rectangle([x + step / 2 - r, (y0 + y1) / 2 - r,
                         x + step / 2 + r, (y0 + y1) / 2 + r],
                        outline=100, width=2)
    # 其余五层用整除 period 的等分几何（放射/莲瓣/海水），保持六层结构
    for bi in (0, 1, 3, 4, 5):
        ya, yb = int(BAND_EDGES[bi] * H), int(BAND_EDGES[bi + 1] * H)
        nb = [128, 32, 16, 64, 128][[0, 1, 3, 4, 5].index(bi)]
        st = period / nb
        for j in range(-1, nb + 1):
            x = j * st + st / 2
            if bi == 3:   # 腹部主纹：团花放射
                r = min(st * .30, (yb - ya) * .22)
                d.ellipse([x - r, (ya + yb) / 2 - r,
                           x + r, (ya + yb) / 2 + r], outline=105, width=2)
            else:
                r = min(st * .34, (yb - ya) * .40)
                d.arc([x - r, (ya + yb) / 2 - r,
                       x + r, (ya + yb) / 2 + r],
                      start=200, end=520, fill=110, width=2)
    return im.convert("RGB")


def mandala_middle(seed=20261214) -> Image.Image:
    """中转：八瓣放射，三朵团花；纯几何母本，校放射角度。"""
    im = Image.new("L", (W, H), 250)
    d = ImageDraw.Draw(im)
    period = W
    # 八瓣放射：8 个主瓣 × 256px 周期，每瓣 45°
    nb = 8
    step = period / nb
    cy = H * .53
    R = min(step * .44, H * .30)
    for j in range(-1, nb + 1):
        cx = j * step + step / 2
        for a in range(8):
            th = 2 * math.pi * a / 8
            ex, ey = cx + R * math.cos(th), cy + R * math.sin(th)
            d.line([(cx, cy), (ex, ey)], fill=100, width=2)
            d.ellipse([ex - R * .16, ey - R * .16,
                       ex + R * .16, ey + R * .16], outline=100, width=2)
        d.ellipse([cx - R * .38, cy - R * .38,
                   cx + R * .38, cy + R * .38], outline=95, width=2)
    # 三朵团花：在 3 个等分位（整除 2048 → 用 2048/8×3 的近似位，如实记）
    for cx in (W * .125, W * .5, W * .875):
        for ring in (.18, .28, .38):
            r = R * ring
            d.ellipse([cx - r, H * .18 - r, cx + r, H * .18 + r],
                      outline=110, width=2)
    # 六层带界仍画水平结构线，保证与长卷口径一致
    for e in BAND_EDGES[1:-1]:
        d.line([(0, int(e * H)), (W, int(e * H))], fill=225, width=1)
    return im.convert("RGB")


def mandala_build() -> dict:
    os.makedirs(AS, exist_ok=True)
    os.makedirs(FO, exist_ok=True)
    rows = []
    for name, fn, doc_seam, role in (
        ("外", mandala_outer, 1.09, "肩部回纹程序绘，格子近方 → 校回纹"),
        ("中", mandala_middle, 0.81, "八瓣放射，三朵团花 → 校放射"),
    ):
        im = fn()
        scan = v34.close_scan(im)     # 同一 105 组标定网格，判据不动
        if scan["best"] is None:
            rows.append({"name": name, "status": "未通过接缝判据",
                         "role": role, "doc_seam": doc_seam,
                         "scan_valid": scan["n_valid"]})
            continue
        b = scan["best"]
        out, _ = wab.close_seam(im, k=b["k"], strength=b["strength"])
        r = wab.seam_ratio(out)
        p = os.path.join(AS, f"曼陀罗_{name}转.jpg")
        out.save(p, quality=76, optimize=True)
        thumb = out.copy(); thumb.thumbnail((560, 340), Image.LANCZOS)
        tp = os.path.join(AS, f"曼陀罗_{name}转_thumb.jpg")
        thumb.save(tp, quality=72, optimize=True)
        rows.append({
            "name": name, "status": "已闭合", "role": role,
            "doc_seam": doc_seam, "seam_ratio": r["seam_ratio"],
            "k": b["k"], "strength": b["strength"],
            "scan_valid": scan["n_valid"], "scan_total": scan["n_total"],
            "width": out.width, "height": out.height,
            "original": os.path.relpath(p, ROOT),
            "thumb": os.path.relpath(tp, ROOT),
            "sha256": _sha(p),
            "declaration": "纯几何母本（等分/闭合/相位交给程序），非真迹非 AI 写意",
        })
    ok = [r for r in rows if r["status"] == "已闭合"]
    return {
        "count": len(rows), "closed": len(ok),
        "turns": "三转：外 / 中 / 器（器转由 3D 主页面承担，本链只立两张几何母本）",
        "doc_seams": [r["doc_seam"] for r in rows],
        "measured_seams": [r["seam_ratio"] for r in ok],
        "judge": [0.68, 1.21],
        "all_in_range": all(.68 <= r["seam_ratio"] <= 1.21 for r in ok),
        "rows": rows,
        "honest": ("文档 1.09 / 0.81 是它那件器型的接缝实测；"
                   "本链两张母本自己的实测值另记，**不硬套、不改判据**"),
        "role": "同一链路上的纯几何母本，用来校回纹与放射",
    }


# ---------------- D17 七子记：绕器七角度帧 ----------------
def qiziji_frame(profile, k: int, W=360, Hh=470):
    """一藤七瓜，一瓜一子：同一器型绕旋 7 个角度，代码自绘正交线框帧。"""
    im = Image.new("RGB", (W, Hh), (250, 249, 245))
    d = ImageDraw.Draw(im)
    cx, top, bot = W / 2, 40, Hh - 70
    h = bot - top
    rmax = max(r for _, r in profile) or 1
    sc = min((W - 90) / (2 * rmax), h)
    yaw = 2 * math.pi * k / 7
    # 环向分面：按 yaw 取 12 条经线，正交投影只画可见半圈，产生角度帧差异
    seg = 12
    lines = []
    for s in range(seg):
        th = 2 * math.pi * s / seg + yaw
        vis = math.cos(th)
        if vis < -0.05:
            continue
        shrink = .55 + .45 * max(vis, 0)
        left = [(cx - r * sc * shrink, top + vv * h)
                for vv, r in profile]
        right = [(cx + r * sc * shrink, top + vv * h)
                 for vv, r in profile]
        lines.append((vis, left + right[::-1]))
    lines.sort(key=lambda x: x[0])
    for vis, poly in lines:
        col = (43, 48, 56) if vis > .75 else (150, 156, 166)
        d.line(poly + [poly[0]], fill=col, width=1)
    # 水平结构线（六层带界）随角度投影
    for e in BAND_EDGES[1:-1]:
        yy = top + e * h
        d.line([(cx - rmax * sc, yy), (cx + rmax * sc, yy)],
               fill=(214, 218, 212), width=1)
    # 中轴线
    d.line([(cx, 28), (cx, Hh - 60)], fill=(201, 79, 61), width=1)
    return im, math.degrees(yaw)


def qiziji_build() -> dict:
    os.makedirs(AS, exist_ok=True)
    os.makedirs(FO, exist_ok=True)
    f = next(x for x in cf.all_classical() if x["key"] == "hulu_c")
    profile = f["profile"]
    frames = []
    for k in range(7):
        im, deg = qiziji_frame(profile, k)
        p = os.path.join(AS, f"七子记_帧{k+1:02d}.png")
        im.save(p)
        frames.append({
            "frame": k + 1, "yaw_deg": round(deg, 4),
            "path": os.path.relpath(p, ROOT),
            "sha256": _sha(p), "size": list(im.size),
        })
    step = 360 / 7
    return {
        "title": "七子记 · 一藤七瓜，一瓜一子",
        "frames": frames, "n_frames": 7,
        "angle_step_exact": round(step, 4),
        "doc_label": 52,
        "honest": ("文档写「每 52° 一帧」；360/7 = %.4f°，"
                   "52° 是取整标注。**按等分七角度实现、如实记录口径差**，"
                   "不伪造 7×52=364° 的闭合" % step),
        "cumulative_last": round(step * 6, 4),
        "form": f["title"], "profile_key": f["key"],
        "profile_points": f["n"],
        "declaration": "代码自绘正交线框帧，同一剖面绕旋七角度；非渲染、非真迹",
    }


if __name__ == "__main__":
    m = mandala_build()
    print("mandala", m["count"], "closed", m["closed"],
          "measured", m["measured_seams"], "doc", m["doc_seams"],
          "all_in_range", m["all_in_range"])
    q = qiziji_build()
    print("qiziji", q["n_frames"], "step", q["angle_step_exact"],
          "doc", q["doc_label"], "last", q["cumulative_last"])
