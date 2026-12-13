#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_wireframe.py — 配置驱动的「纯线框拓扑三视图」构建器

与 build.py 共用 spec / svg_kit / measure / verify 基础设施，
差异只在渲染阶段：本案例白底蓝线、无图框无题字无标注，形体为曲面旋转体 + 附件。

用法
----
  python src/build_wireframe.py --config examples/teapot/config.json --out out/teapot
  python src/verify.py --out out/teapot --config examples/teapot/config.json

「不要额外创作」：config 里 style=wireframe 时，不生成任何图上没有的元素。
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from svg_kit import Canvas, rectf, circle, line, poly, PAPER, INK, MID  # noqa: E402
from wireframe import (WIRE, arc_profile, poly_profile, smooth_profile, revolve, ellipse_band,
                       tube, d_handle, top_radial_grid)  # noqa: E402


def build_front(c: Canvas, cfg, cx: float, override: dict | None = None):
    """正/侧视一格：壶身 + 盖沿 + 盖面 + 葫芦钮 + 壶嘴 + D 形把。

    override: 每格独立微调。参考图为 AI 生成，两格并非严格全等，
    因此「两格共用同一组参数」本身是一个隐含假设，必须允许覆写。
    """
    F = dict(cfg["front"])
    if override:
        F.update(override)
    k, col, w = F["k"], WIRE, F["wire_w"]
    merid = F["meridians"]

    # 0) 把手：左侧 D 形环（先画，使右侧与壶身的连接被壶身覆盖）
    d_handle(c, cx - F["handle_dx"], F["handle_cy"],
             F["handle_rx"], F["handle_ry"], F["handle_w"],
             segs_arc=F["handle_segs_arc"], stem_to=cx - F["handle_stem_to"],
             stem_w=F["handle_stem_w"], col=col, w=w, layer="handle")

    # 1) 壶身：椭圆弧母线（曲面，非直线）
    prof = arc_profile(F["body_y0"], F["body_y1"], F["body_R"],
                       F["body_yc"], F["body_ry"], F["body_rings"],
                       clip_r=F.get("body_clip_r"))
    revolve(c, cx, prof, k=k, meridians=merid, col=col, w=w, layer="body_mesh",
            phase=F.get("meridian_phase", 0.0))
    # 壶身外轮廓母线（左右两条）
    arc, proj = revolve(c, cx, prof, k=k, meridians=0, col=col, w=w, layer="_tmp")
    c.layers.pop("_tmp", None)
    for th in (0, math.pi):
        c.add(poly([proj(cx, r, y, th) for r, y in prof], col, w * 1.25), "outline")
    # 底缘椭圆弧（前缘实、后缘淡）
    r_bot, y_bot = prof[-1]
    for t0, t1, op in ((0, math.pi, 1.0), (math.pi, 2 * math.pi, .5)):
        pts = [(cx + r_bot * math.cos(t0 + (t1 - t0) * i / 60),
                y_bot + r_bot * k * math.sin(t0 + (t1 - t0) * i / 60))
               for i in range(61)]
        c.add(poly(pts, col, w * 1.2, op), "outline")

    # 2) 盖沿：扁平圆盘双线 + 短竖拓扑
    ellipse_band(c, cx, F["lid_R"], F["lid_y0"], F["lid_y1"],
                 k=k, meridians=merid, col=col, w=w, layer="lid")
    # 3) 盖面：由盖沿外缘弧面收到钮座
    lid_prof = poly_profile([
        (F["lid_R"], F["lid_y0"]),
        (F["lid_R"] * .62, F["lid_y0"] - 18),
        (F["knob_base_R"], F["lid_y0"] - 34),
    ], 2)
    revolve(c, cx, lid_prof, k=k, meridians=merid, col=col, w=w, layer="lid",
            phase=F.get("meridian_phase", 0.0))
    # 4) 葫芦钮
    knob_prof = smooth_profile([
        (F["knob_base_R"], F["lid_y0"] - 34),
        (F["knob_waist_R"], F["knob_y"] + 22),
        (F["knob_belly_R"], F["knob_y"]),
        (F["knob_waist_R"] + 6, F["knob_y"] - 18),
        (F["knob_top_R"], F["knob_top_y"]),
    ], 3)
    revolve(c, cx, knob_prof, k=k, meridians=merid, col=col, w=w, layer="knob",
            phase=F.get("meridian_phase", 0.0))
    _, kproj = revolve(c, cx, knob_prof, k=k, meridians=0, col=col, w=w, layer="_tmp")
    c.layers.pop("_tmp", None)
    for th in (0, math.pi):
        c.add(poly([kproj(cx, r, y, th) for r, y in knob_prof], col, w * 1.25), "outline")

    # 5) 壶嘴：右侧斜锥台
    tube(c, (cx + F["spout_x0"], F["spout_y0"]),
         (cx + F["spout_x1"], F["spout_y1"]),
         F["spout_r0"], F["spout_r1"],
         segs=F["spout_segs"], meridians=F["spout_meridians"], k=k,
         col=col, w=w, layer="spout")
    # 6) 把手：左侧 D 形环（先于壶身绘制的连接段由壶身网格自然覆盖）


def build_top(c: Canvas, cfg):
    T = cfg["top"]
    cx, cy = T["center"]
    col, w = WIRE, T["wire_w"]
    # 辐射 + 同心拓扑网格
    top_radial_grid(c, cx, cy, T["r_core"], T["r_body"],
                    circles=T["circles"], rays=T["rays"], col=col, w=w,
                    layer="top_mesh", ray_phase=T.get("ray_phase", 0.0))
    # 主轮廓圆（双线盖沿）
    for r in (T["r_body"], T["r_lid"], T["r_lid_in"], T["r_knob"], T["r_core"]):
        c.add(circle(cx, cy, r, col, w * 1.25), "top_outline")
    c.add(rectf(cx - 2, cy - 2, 4, 4, MID), "top_outline")
    # 左：把手俯视投影（胶囊形 + 横网格）
    a, b = T["handle_x0"], T["handle_x1"]
    r = T["handle_r"]
    c.add(poly([(a, cy - r), (b, cy - r)], col, w), "top_outline")
    c.add(poly([(a, cy + r), (b, cy + r)], col, w), "top_outline")
    c.add(circle(a, cy, r, col, w), "top_outline")
    for i in range(1, T["handle_segs"]):
        x = a + (b - a) * i / T["handle_segs"]
        c.add(line(x, cy - r, x, cy + r, col, w * .8, op=.85), "top_mesh")
    # 右：壶嘴俯视投影（渐扩锥台 + 端口环）
    tube(c, (T["spout_x0"], cy), (T["spout_x1"], cy),
         T["spout_r0"], T["spout_r1"], segs=T["spout_segs"],
         meridians=T["spout_meridians"], k=.115, col=col, w=w,
         layer="top_mesh", cap_k=1.0)


def build(cfg: dict, out_base: str, png_width: int | None = None,
          write_manifest: bool = True) -> dict:
    c = Canvas(*cfg["canvas"])
    c.add(rectf(0, 0, *cfg["canvas"], cfg.get("paper", "#ffffff")), "paper")
    ovs = cfg.get("front_overrides", [{} for _ in cfg["front_centers"]])
    for i, cx in enumerate(cfg["front_centers"]):
        build_front(c, cfg, cx, ovs[i] if i < len(ovs) else {})
    build_top(c, cfg)
    os.makedirs(os.path.dirname(out_base) or ".", exist_ok=True)
    files = c.export(out_base, png_width=png_width or cfg["canvas"][0])
    if not write_manifest:
        return {"files": files, "layers": {k: len(v) for k, v in c.layers.items()}}

    manifest = {
        "style": "wireframe",
        "note": "本图无任何给定尺寸标注，故不做 px→mm 换算；下列均为实测图面锚点(px)",
        "canvas": cfg["canvas"],
        "front_centers": cfg["front_centers"],
        "top_center": cfg["top"]["center"],
        "body_R_px": cfg["front"]["body_R"],
        "top_r_body_px": cfg["top"]["r_body"],
        "main_radii_px": [cfg["top"][k] for k in
                          ("r_body", "r_lid", "r_lid_in", "r_knob", "r_core")],
        "profile_type": "elliptic arc (曲面旋转体，非直线母线)",
        "layers": {k: len(v) for k, v in c.layers.items()},
        "no_text_no_dims": True,
    }
    with open(out_base + ".manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    files["manifest"] = out_base + ".manifest.json"
    return {"files": files, "manifest": manifest}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    cfg = json.load(open(a.config, encoding="utf-8"))
    r = build(cfg, a.out)
    print("layers:", r["manifest"]["layers"])
    print("main radii px:", r["manifest"]["main_radii_px"])
    print("pdf:", r["files"]["pdf"])


if __name__ == "__main__":
    main()
