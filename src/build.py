#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build.py — 主构建程序：配置驱动，一次生成 SVG / PDF / PNG

用法
----
  python src/build.py --config examples/washbasin/config.json --out out/demo
  python src/build.py --config examples/washbasin/config.json --out out/clean --no-dims
  python src/build.py --config examples/washbasin/config.json --out out/trace \
      --ref /path/to/reference.png        # 启用题字逐笔描摹

阶段顺序即 WORKFLOW.md 里的 pipeline，每层独立，方便单独关闭或改色。
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from spec import Spec, fmt                       # noqa: E402
from svg_kit import (Canvas, PAPER, GRID, INK, MID, MESH, RED, DM, DML,      # noqa: E402
                     text_path, line, rectf, poly, circle, arrow, ext,
                     dim_v, dim_h, leader, seal, make_revolve, lerp_profile)

DASH = "11 5 2 5"


# ---------------- 各阶段 ----------------
def stage_paper(c: Canvas, cfg, spec: Spec):
    W, H = cfg["canvas"]
    step = cfg.get("grid_step", 42)
    c.add(rectf(0, 0, W, H, PAPER), "paper")
    for gx in range(57, 1993, step):
        c.add(line(gx, 58, gx, 1107, GRID, .65), "grid")
    for gy in range(58, 1108, step):
        c.add(line(57, gy, 1993, gy, GRID, .65), "grid")


def stage_frame(c: Canvas, cfg):
    f = cfg["frame"]
    for x in f["x"]:
        c.add(line(x, 57, x, 1108, MID, 1.0), "frame")
    for y in f["y"]:
        c.add(line(56, y, 2018 if y > 1000 else 1993, y, MID, 1.0), "frame")
    for hx1, hx2, hy, vx, vy1, vy2 in cfg["corners"]:
        c.add(line(hx1, hy, hx2, hy, RED, 1.15), "corners")
        c.add(line(vx, vy1, vx, vy2, RED, 1.15), "corners")


def stage_axes(c: Canvas, cfg):
    a = cfg["axes"]
    for x in cfg["splits"]:
        c.add(line(x, 58, x, 1106, MID, .9), "splits")
    c.add(line(28, a["h"], 2020, a["h"], MID, .9, DASH, .7), "axes")
    for x in a["v"]:
        c.add(line(x, 290, x, 870, MID, .8, DASH, .6), "axes")
    c.add(line(a["title_axis"], 38, a["title_axis"], 1128, MID, .9, DASH, .7), "axes")


def profile_from_spec(spec: Spec) -> list:
    """母线严格由 SPEC 线性插值生成 —— 直线边缘的唯一保证。"""
    G = spec.geom
    a = lerp_profile((G["R_RIM_OUT"], 410), (G["R_MAX"], 578), 6)
    b = lerp_profile((G["R_MAX"], 590), (G["R_FOOT"], 718), 4)
    return a + [(G["R_MAX"], 584)] + b + [(G["R_FOOT"], 738), (G["R_FOOT"], 758)]


def stage_front_views(c: Canvas, cfg, spec: Spec):
    G = spec.geom
    prof = profile_from_spec(spec)
    for cx in cfg["views"]["front_centers"]:
        lat, lon, arc, proj = make_revolve(prof, cx=cx, meridians=24)
        c.extend(lat + lon, "mesh")
        o = []
        # 口沿内部纸色遮罩 → 挡住后缘网格
        o.append(arc(cx, G["R_RIM_OUT"], 410, 0, 2 * math.pi, 120,
                     c_=PAPER, w=.5, fill=PAPER))
        o.append(arc(cx, G["R_RIM_OUT"], 410, 0, 2 * math.pi, 120, c_=INK, w=1.65))
        o.append(arc(cx, G["R_RIM_IN"], 409, 0, 2 * math.pi, 120, c_=INK, w=1.3))
        o.append(arc(cx, G["R_RIM_IN"] - 13, 404, 0, math.pi, 60, c_=MID, w=1.0, op=.75))
        # 折腰双棱带
        o.append(arc(cx, G["R_MAX"], 578, 0, math.pi, 60, c_=INK, w=1.7))
        o.append(arc(cx, G["R_MAX"], 578, math.pi, 2 * math.pi, 60, c_=MID, w=.9, op=.55))
        o.append(arc(cx, G["R_MAX"], 590, 0, math.pi, 60, c_=INK, w=1.45))
        o.append(arc(cx, G["R_MAX"], 590, math.pi, 2 * math.pi, 60, c_=MID, w=.85, op=.5))
        o.append(arc(cx, G["R_BAND"], 584, 0, math.pi, 60, c_=MID, w=.8, op=.6))
        for th in (0, math.pi):
            p1, p2 = proj(cx, G["R_MAX"], 578, th), proj(cx, G["R_MAX"], 590, th)
            o.append(line(p1[0], p1[1], p2[0], p2[1], INK, 1.6))
        # 圈足
        o.append(arc(cx, G["R_FOOT"], 718, 0, math.pi, 60, c_=INK, w=1.5))
        o.append(arc(cx, G["R_FOOT"], 758, 0, math.pi, 60, c_=INK, w=1.6))
        o.append(arc(cx, G["R_FOOT"], 718, math.pi, 2 * math.pi, 60, c_=MID, w=.8, op=.4))
        for th in (0, math.pi):
            p1, p2 = proj(cx, G["R_FOOT"], 718, th), proj(cx, G["R_FOOT"], 758, th)
            o.append(line(p1[0], p1[1], p2[0], p2[1], INK, 1.6))
        # 左右外轮廓母线（直线）
        for th in (0, math.pi):
            o.append(poly([proj(cx, r, yc, th) for r, yc in prof], INK, 1.7))
        c.extend(o, "outline")


def stage_top_view(c: Canvas, cfg, spec: Spec):
    G = spec.geom
    cx, cy = cfg["views"]["top_center"]
    lo, hi = G["R_CAV2"], G["R_MAX"]
    for j in range(20):
        th = 2 * math.pi * j / 20
        c.add(line(cx + lo * math.cos(th), cy + lo * math.sin(th),
                   cx + hi * math.cos(th), cy + hi * math.sin(th), MESH, .8, op=.7), "mesh")
    for i in range(1, 6):
        c.add(circle(cx, cy, lo + (hi - lo) * i / 6, MESH, .8, .7), "mesh")
    for r, col, w in ((G["R_MAX"], INK, 1.7), (G["R_BAND"], MID, 1.0),
                      (G["R_RIM_OUT"], INK, 1.4), (G["R_RIM_IN"], INK, 1.35),
                      (G["R_CAV"], INK, 1.4), (G["R_CAV2"], MID, .9)):
        c.add(circle(cx, cy, r, col, w), "outline")
    c.add(rectf(cx - 2, cy - 2, 4, 4, MID), "outline")


def stage_title(c: Canvas, cfg, ref_gray=None):
    t = cfg["title"]
    if ref_gray is not None and t.get("trace_box"):
        from trace_glyphs import trace_region
        c.add(trace_region(ref_gray, t["trace_box"],
                           threshold=t.get("trace_threshold", 135),
                           clear_mask=t.get("clear_mask")), "title")
    else:
        c.add(text_path(t["x"], t["y"], t["text"], t.get("size", 40),
                        INK, t.get("anchor", "start")), "title")


def stage_seals(c: Canvas, cfg):
    for s in cfg["seals"]:
        c.add(seal(s["x"], s["y"], s["w"], s["h"], s["text"]), "seals")


def stage_given_label(c: Canvas, cfg, spec: Spec):
    """原图自带的唯一标注，原位保留，文字由 SPEC 生成。"""
    g = cfg["given_label"]
    d = g["dim_line"]
    c.add(line(d["x1"], d["y_start"], d["x1"], d["y"], MID, .9), "given")
    c.add(line(d["x2"], d["y_start"], d["x2"], d["y"], MID, .9), "given")
    c.add(line(d["x1"], d["y"], d["x2"], d["y"], MID, 1.0), "given")
    c.add(arrow(d["x1"], d["y"], d["x1"] + 30, d["y"]), "given")
    c.add(arrow(d["x2"], d["y"], d["x2"] - 30, d["y"]), "given")
    c.add(text_path(g["x"], g["y"],
                    g["text"].replace("{mm}", fmt(spec.anchor_mm)),
                    g["size"], INK, "middle"), "given")


def stage_dimensions(c: Canvas, cfg, spec: Spec):
    """全面标注层：所有数字来自 Spec，禁止手写。"""
    L, V, D = spec.L, spec.V, spec.D
    d = cfg["dim_layout"]
    # 竖向高度链
    for yy in d["ext_y"]:
        c.add(ext(d["ext_x0"], yy, d["ext_x1"], yy), "dims")
    for x, y1, y2, key in d["v_dims"]:
        c.add(dim_v(x, y1, y2, V(key)), "dims")
    c.add(ext(168, 578, 206, 578), "dims")
    c.add(ext(168, 590, 206, 590), "dims")
    c.add(line(196, 578, 196, 590, DM, 1.0), "dims")
    c.add(arrow(196, 584, 182, 584, DM, .9), "dims")
    c.add(arrow(196, 584, 210, 584, DM, .9), "dims")
    c.add(text_path(214, 570, V("h_band") + "  折腰棱帶", 14, DM), "dims")
    # 横向直径链
    for x in d["h_ext_rim"]:
        c.add(ext(x, 410, x, 798), "dims")
    for x in d["h_ext_max"]:
        c.add(ext(x, 578, x, 824), "dims")
    for x in d["h_ext_foot"]:
        c.add(ext(x, 758, x, 850), "dims")
    c.add(dim_h(792, *d["h_rim"], "Ø" + L("R_RIM_OUT") + "  口沿外徑"), "dims")
    c.add(dim_h(818, *d["h_max"], "Ø" + L("R_MAX") + "  最大徑（折腰）"), "dims")
    c.add(dim_h(844, *d["h_foot"], "Ø" + L("R_FOOT") + "  圈足外徑"), "dims")
    c.add(leader([(559, 410), (610, 410), (610, 320), (500, 320)],
                 "口沿唇厚 t = " + V("t_rim"), 400, 314, 14), "dims")
    # 中格等值说明
    c.add(text_path(1024, 340,
                    "= 正視圖  ·  " + V("H") + " / " + V("h_up") + " / " + V("h_band")
                    + " / " + V("h_dn") + " / " + V("h_foot")
                    + "  ·  Ø" + L("R_RIM_OUT") + " / Ø" + L("R_MAX")
                    + " / Ø" + L("R_FOOT"), 14, DM, "middle"), "dims")
    # 俯视：同特征一律引用正视图值，不给第二套数
    cx, cy = cfg["views"]["top_center"]
    a = math.pi / 4
    R = spec.g("R_MAX")
    c.add(leader([(cx - R * math.cos(a), cy + R * math.sin(a)), (1410, 880)],
                 "= 正視 Ø" + L("R_MAX") + "  最大徑", 1400, 898, 14), "dims")
    c.add(leader([(cx + spec.g("R_RIM_OUT") * math.cos(a),
                   cy + spec.g("R_RIM_OUT") * math.sin(a)), (1800, 880)],
                 "= 正視 Ø" + L("R_RIM_OUT") + "  口沿外徑", 1790, 898, 14), "dims")
    c.add(leader([(cx, cy + spec.g("R_CAV2")), (1450, 900), (1450, 1045)],
                 "Ø" + L("R_CAV2") + "  內腔底（推算）", 1400, 1062, 14), "dims")
    c.add(leader([(cx + 174, cy), (1900, 760), (1900, 1045)],
                 "Ø" + fmt(spec.mm(348)) + "  內腔壁環（俯視投影）", 1790, 1062, 14), "dims")


def stage_notes(c: Canvas, spec: Spec):
    for i, t in enumerate(spec.summary_lines() + [
        "幾何保持 1:1 復刻不變，全部尺寸按 s 換算；非實測值",
    ]):
        c.add(text_path(80, 100 + i * 28, t, 13.5, DM), "notes")


# ---------------- 组装 ----------------
def build(cfg: dict, out_base: str, with_dims: bool = True,
          ref_image: str | None = None, with_notes: bool = True) -> dict:
    spec = Spec(anchor_name=cfg["spec"].get("anchor_name", "内径"),
                anchor_mm=cfg["spec"]["anchor_mm"],
                anchor_px=cfg["spec"]["anchor_px"],
                geom={k: float(v) for k, v in cfg["spec"]["geom"].items()})
    ref_gray = None
    if ref_image:
        from measure import load
        _, ref_gray = load(ref_image)

    c = Canvas(*cfg["canvas"])
    stage_paper(c, cfg, spec)
    stage_frame(c, cfg)
    stage_axes(c, cfg)
    stage_front_views(c, cfg, spec)
    stage_top_view(c, cfg, spec)
    stage_title(c, cfg, ref_gray)
    stage_seals(c, cfg)
    if with_dims:
        stage_given_label(c, cfg, spec)
        stage_dimensions(c, cfg, spec)
        if with_notes:
            stage_notes(c, spec)
    os.makedirs(os.path.dirname(out_base) or ".", exist_ok=True)
    files = c.export(out_base)
    # 可审计清单：文字已转路径，数值无法从 SVG 文本反查，故单独落一份
    manifest = {
        "anchor": {"name": spec.anchor_name, "mm": spec.anchor_mm,
                   "px": spec.anchor_px, "scale": round(spec.scale, 6)},
        "diameters_mm": {k: spec.D(k) for k in
                         ("R_MAX", "R_BAND", "R_RIM_OUT", "R_RIM_IN",
                          "R_FOOT", "R_CAV", "R_CAV2")},
        "heights_mm": {k: spec.mm(spec.g(k)) for k in
                       ("H", "h_up", "h_band", "h_dn", "h_foot")},
        "rim_thickness_mm": spec.mm(spec.g("t_rim")),
        "radii_px": {k: spec.g(k) for k in spec.geom if k.startswith("R_")},
        "with_dims": with_dims,
        "layers": {k: len(v) for k, v in c.layers.items()},
        "check": spec.check(),
    }
    with open(out_base + ".manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    files["manifest"] = out_base + ".manifest.json"
    return {"spec": spec, "check": spec.check(), "files": files,
            "layers": manifest["layers"], "manifest": manifest}


def main():
    ap = argparse.ArgumentParser(description="参数化矢量三视图复刻构建器")
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ref", default=None, help="参考图路径，启用题字逐笔描摹")
    ap.add_argument("--no-dims", action="store_true", help="取消全部标注（含原图自带标注）")
    ap.add_argument("--no-notes", action="store_true")
    a = ap.parse_args()
    cfg = json.load(open(a.config, encoding="utf-8"))
    r = build(cfg, a.out, with_dims=not a.no_dims,
              ref_image=a.ref, with_notes=not a.no_notes)
    print("layers:", r["layers"])
    print("check :", r["check"])
    print("files :", r["files"]["pdf"])


if __name__ == "__main__":
    main()
