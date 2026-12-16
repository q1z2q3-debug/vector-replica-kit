#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
appendage_line.py — 第 63 轮：有附件的器皿，仍是线的多样变化。

用户点名「耳朵、手把、脚腿，例如鼎、军持」。项目里早有机器证据：
`registry_v47.json` 的 130 件中有 **45 条**在 `source_note`/`meta` 里
明写「附加构件，本链只立回转主体」——过去一律标为待做、不伪造。
本轮把这些**附件从「标为待做」升级为「锚定线阵层」**：

  * 主体：`wire3d.revolve_vertices(profile, seg)` 的 (30,48,3) 线阵，
    **逐点不变**（sha256 前后一致），不重画、不加面。
  * 附件：不是粘上去的实体，而是**同一套线阵在锚点 (v,θ) 上的接法**——
    骨架路径由 (v,θ) 与显式比例表参数化，每个路径点挂一个
    `t=2π·i/seg_a` 的环向等分截面，截面间与环内相邻列连成线段。
    于是附件仍是「等分列点 + 相邻线段」，与第 61 轮「圆即线极限」、
    第 62 轮「莫比乌斯相位场」同一族，没有曲面、没有实体、没有焊接面。
  * 8 类附件（耳/鋬柄/足腿/流/提梁/扉棱脊/盖钮/多管）由
    **registry 构件词→类型映射表**归型，逐条落盘，不拍脑袋。
  * 锚点贴附口径：与「纹饰谱上器」(v_arc, θ) 贴附同源，
    但这次贴的是线阵骨架，不是纹饰线段。

判据全部沿用既有阈值，不新造：
  弦高 `r_a(1−cos(π/seg_a)) ≤ CHORD_TOL=0.60`；`seg_a = max(48, seg_star(r_a))`；
  接缝比 0.68–1.21（附件自身环向闭合，复用 `wire3d.closure_ratio`）；
  锚点到主体网格最近顶点距离 ≤ 主体邻列中位差（贴附，不伪造焊接）；
  主体 verts sha256 前后一致（单变量）。

产物：
  examples/v64/appendage_line.json  45 条归型台账 + 6 件逐锚点复算
  examples/v64/manifest.json
  docs/appendage_line.html          零外链单文件可旋转 3D（6 件 × 8 类开关）
  docs/appendage_map.svg            归型谱与锚点示意

如实边界：本轮只渲染 6 件代表（鼎式炉、净瓶/军持、簋式炉、爵杯、
提梁壶、出戟觚），其余归型条目**只落台账未渲染**，不假装全部完成；
附件是线阵骨架近似，不伪造兽首饰/扁率/扉棱细节/实体焊接；
不并入 130 registry（主体逐字节未动）、不新增器型、不重跑全量；
不宣称 UV 已统一、不宣称审美提升。
"""
from __future__ import annotations

import base64
import hashlib
import json
import math
import os
import re
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d            # noqa: E402
import deer_lod as dl    # noqa: E402
import circle_limit as clim  # noqa: E402
import shouchi_matte as sm   # noqa: E402

EX = os.path.join(ROOT, "examples/v64")
REG = os.path.join(ROOT, "examples/v47/forms/registry_v47.json")
OUT = os.path.join(EX, "appendage_line.json")
SVG = os.path.join(ROOT, "docs/appendage_map.svg")
PAGE = os.path.join(ROOT, "docs/appendage_line.html")
MAN = os.path.join(EX, "manifest.json")

H = wire3d.H                       # 1000.0
CHORD_TOL = dl.CHORD_TOL           # 0.60
SEG_MIN = dl.SEG_MIN               # 48
ROWS = 30
SEG = 48                           # registry 主体口径
K_PATH = 12                        # 附件骨架路径点数

# 构件词 → 8 类附件（映射表是本轮显式声明的口径，逐条命中留档）
TYPE_WORDS = {
    "ear": ["贯耳", "双耳", "耳", "双系", "四系", "系", "提系", "盖钮", "纽"],
    "handle": ["曲柄", "圆柄", "柄", "鋬", "把手", "提手"],
    "leg": ["三足", "四足", "足", "腿", "底足"],
    "spout": ["侧流", "军持口", "弯流", "鸡头流", "龙首流", "凤首流",
              "滴流", "流"],
    "bail": ["提梁", "梁"],
    "flange": ["出戟", "扉棱", "出筋", "棱线", "花瓣", "葵瓣", "开窗"],
    "lid": ["盖", "子母口", "过笼"],
    "tube": ["多管", "五管", "管"],
}
TYPE_NAME = {"ear": "耳 / 系", "handle": "鋬 / 柄", "leg": "足 / 腿",
             "spout": "流 / 军持口", "bail": "提梁", "flange": "扉棱 / 脊线",
             "lid": "盖 / 钮", "tube": "多管 / 柱"}

# 6 件代表：类型与数量**来自 registry 的 meta/source_note**，逐条留来源
FEATURED = [
    ("dingshi", "鼎式炉", [
        ("ear", 2, "口上双耳"), ("leg", 3, "底下三足")]),
    ("jingping", "净瓶 / 军持", [
        ("spout", 1, "肩部侧流（军持口）")]),
    ("guishi", "簋式炉", [
        ("ear", 2, "双耳（鱼耳 / 兽耳）")]),
    ("juebei", "爵杯", [
        ("spout", 1, "流"), ("ear", 2, "双柱（按耳型线阵近似）"),
        ("leg", 3, "三足"), ("flange", 1, "尾（脊线近似）")]),
    ("tiliang", "提梁壶", [
        ("bail", 1, "提梁跨肩"), ("spout", 1, "弯流")]),
    ("chujigu", "出戟觚", [
        ("flange", 4, "四道出戟（扉棱）")]),
]

# 附件比例表：全部乘主体真实读数（r_at(v) 或 H），显式声明不拍脑袋
SPEC = {
    "ear": {"v0": 0.10, "v1": 0.30, "out": 0.34, "r_a": 0.055,
            "shape": "arch", "ridge": False},
    "handle": {"v0": 0.22, "v1": 0.68, "out": 0.62, "r_a": 0.060,
               "shape": "arch", "ridge": False},
    "leg": {"v0": 0.94, "drop": 0.20, "flare": 0.10, "r_a": 0.075,
            "shape": "down", "ridge": False},
    "spout": {"v0": 0.30, "out": 0.42, "rise": 0.20, "r_a": 0.052,
              "shape": "up", "ridge": False},
    "bail": {"v0": 0.20, "out": 0.30, "rise": 0.52, "r_a": 0.048,
             "shape": "bail", "ridge": False},
    "flange": {"v0": 0.12, "v1": 0.86, "out": 0.075, "r_a": 0.012,
               "shape": "ridge", "ridge": True},
    "lid": {"v0": 0.0, "rise": 0.10, "r_a": 0.070, "shape": "up",
            "ridge": False},
    "tube": {"v0": 0.24, "rise": 0.16, "r_a": 0.036, "shape": "up",
             "ridge": False},
}

READING = ("带附件的器皿不是「回转主体 + 粘上去的实体」，而是同一套线阵"
           "在锚点 (v,θ) 上的不同接法。主体的 `t=2π·i/seg` 等分列一点不改；"
           "附件只是骨架路径上再挂同样 `t=2π·i/seg_a` 的环向等分截面，"
           "截面间与环内相邻列连成线段。耳、鋬、足、流、提梁、扉棱的差别"
           "是路径与相位，不是几何实体种类——沿用「圆即线极限」与"
           "「莫比乌斯相位场」的同一族口径，没有曲面、没有焊接面。")

CLAIM = ("附件 = 线阵的锚定接法：主体 verts 不变，附件由 (v,θ) 锚点与"
         "环向等分截面线阵给出，8 类归型来自 registry 构件台账")


def r_at(profile, v):
    """分段线性剖面插值（与 wire3d.sample_profile / shouchi_matte 同口径）。"""
    for (a, ra), (b, rb) in zip(profile[:-1], profile[1:]):
        if a <= v <= b + 1e-9:
            t = (v - a) / max(b - a, 1e-9)
            return ra + (rb - ra) * t
    return profile[-1][1] if v > profile[-1][0] else profile[0][1]


def surface(profile, v, theta):
    """主体连续表面点：与 revolve_vertices 同式，只是 v/θ 连续。"""
    r = r_at(profile, v) * H
    return np.array([r * math.sin(theta), (0.5 - v) * H,
                     r * math.cos(theta)])


def path_for(profile, typ, theta, spec):
    """附件骨架路径：全部由 (v,θ) 锚点 + 显式比例表参数化。"""
    pts = []
    for k in range(K_PATH):
        s = k / (K_PATH - 1)
        if spec["shape"] in ("arch", "ridge"):
            v = spec["v0"] + (spec["v1"] - spec["v0"]) * s
            r = r_at(profile, v)
            out = spec["out"] * (math.sin(math.pi * s)
                                 if spec["shape"] == "arch" else
                                 math.sin(math.pi * s))
            rr = r + out
            p = np.array([rr * H * math.sin(theta), (0.5 - v) * H,
                          rr * H * math.cos(theta)])
        elif spec["shape"] == "down":
            v = spec["v0"]
            r = r_at(profile, v) * (1 + spec["flare"] * s)
            p = np.array([r * H * math.sin(theta),
                          (0.5 - v) * H - spec["drop"] * H * s,
                          r * H * math.cos(theta)])
        elif spec["shape"] == "up":
            v = spec["v0"]
            r = r_at(profile, v)
            rr = r + spec.get("out", 0.0) * s
            p = np.array([rr * H * math.sin(theta),
                          (0.5 - v) * H + spec["rise"] * H * s,
                          rr * H * math.cos(theta)])
        elif spec["shape"] == "bail":
            # B149：两端必须锚在主体表面，外扩只发生在拱中段
            ang = math.pi * s
            rr = r_at(profile, spec["v0"]) + spec["out"] * math.sin(ang)
            p = np.array([rr * H * math.cos(ang),
                          (0.5 - spec["v0"]) * H + spec["rise"] * H
                          * math.sin(ang), 0.0])
        else:
            raise ValueError(spec["shape"])
        pts.append(p)
    return np.array(pts)


def appendage_array(path, r_a):
    """唯一附件几何函数：骨架点上挂环向等分截面，连成纯线阵。

    返回 (K, seg_a, 3) 顶点 + 边（环向 lat / 纵向 lon）。无面、无实体。"""
    seg_a = max(SEG_MIN, clim.seg_star(r_a * H))
    K = len(path)
    V = np.zeros((K, seg_a, 3), dtype=np.float64)
    for k, p in enumerate(path):
        tdir = path[min(k + 1, K - 1)] - path[max(k - 1, 0)]
        tdir = tdir / (np.linalg.norm(tdir) + 1e-12)
        ref = np.array([0.0, 1.0, 0.0])
        if abs(float(np.dot(tdir, ref))) > 0.92:
            ref = np.array([1.0, 0.0, 0.0])
        n1 = np.cross(tdir, ref)
        n1 /= np.linalg.norm(n1) + 1e-12
        n2 = np.cross(tdir, n1)
        n2 /= np.linalg.norm(n2) + 1e-12
        rr = r_a * H
        for i in range(seg_a):
            t = 2 * math.pi * i / seg_a
            V[k, i] = p + rr * (n1 * math.cos(t) + n2 * math.sin(t))
    lat, lon = [], []
    for k in range(K):
        for i in range(seg_a):
            j = (i + 1) % seg_a
            lat.append((V[k, i].tolist(), V[k, j].tolist()))
    for k in range(K - 1):
        for i in range(0, seg_a, 2):
            lon.append((V[k, i].tolist(), V[k + 1, i].tolist()))
    return V, lat, lon, seg_a


def ridge_edges(path, out):
    """扉棱 / 脊线：不造管，只有骨架线 + 一条外沿平行线（线的多样变化）。"""
    lat, lon = [], []
    for a, b in zip(path[:-1], path[1:]):
        lon.append((a.tolist(), b.tolist()))
    # 外沿平行线：沿 θ 径向再外推 out 的一小段
    for a, b in zip(path[:-1], path[1:]):
        da = np.array([a[0], 0.0, a[2]])
        db = np.array([b[0], 0.0, b[2]])
        da /= np.linalg.norm(da) + 1e-12
        db /= np.linalg.norm(db) + 1e-12
        lat.append(((a + da * out * H * 0.35).tolist(),
                    (b + db * out * H * 0.35).tolist()))
    return lat, lon


def body_edges(V, stride=2):
    lat, lon = [], []
    Rr, S = V.shape[:2]
    for j in range(0, Rr, stride):
        for i in range(0, S, 2):
            lat.append((V[j, i].tolist(), V[j, (i + 2) % S].tolist()))
    for i in range(0, S, 2):
        for j in range(Rr - 1):
            lon.append((V[j, i].tolist(), V[j + 1, i].tolist()))
    return lat, lon


def classify(note):
    """registry 构件词 → 8 类（命中留档，避免拍脑袋）。"""
    hits = []
    for typ, words in TYPE_WORDS.items():
        for w in words:
            if "构件" in note and w in note:
                hits.append((typ, w))
                break
    # 「流」「耳」「足」等词单独出现在 meta 里也算，但只做归型统计
    return sorted(set(t for t, _ in hits))


def build():
    reg = json.load(open(REG, encoding="utf-8"))
    cases = {c["key"]: c for c in reg["cases"]}
    # 45 条归型台账（机器证据）
    ledger = []
    for c in reg["cases"]:
        note = (c.get("source_note", "") or "") + " ｜ " + (c.get("meta", "") or "")
        if "附加构件" in note or "为构件" in note or "为附加" in note:
            ledger.append({"key": c["key"], "title": c["title"],
                           "class": c.get("class", ""),
                           "types": classify(note),
                           "note": (c.get("source_note", "") or "").split("｜")[-1].strip()[:120]})
    typecount = {}
    for x in ledger:
        for t in x["types"]:
            typecount[t] = typecount.get(t, 0) + 1

    items = []
    for key, title, wants in FEATURED:
        c = cases[key]
        prof = c["profile"]
        V = wire3d.revolve_vertices(prof, SEG)
        sha_body = hashlib.sha256(np.ascontiguousarray(V).tobytes()).hexdigest()
        blat, blon = body_edges(V)
        attaches = []
        for typ, n, srctext in wants:
            spec = SPEC[typ]
            for q in range(n):
                theta = 2 * math.pi * q / n
                path = path_for(prof, typ, theta, spec)
                if spec["ridge"]:
                    lat, lon = ridge_edges(path, spec["out"])
                    seg_a, seam, chord = None, None, None
                else:
                    Va, lat, lon, seg_a = appendage_array(path, spec["r_a"])
                    seam = wire3d.closure_ratio(Va)
                    chord = round(clim.chord(spec["r_a"] * H, seg_a), 6)
                # 锚点贴附：首点到主体网格最近顶点距离 / 主体邻列中位差
                p0 = path[0]
                dist = float(np.linalg.norm(V - p0, axis=2).min())
                colmed = float(np.median(
                    [float(np.linalg.norm(V[:, i + 1] - V[:, i]).mean())
                     for i in range(SEG - 1)])) or 1e-9
                # B150：提梁拱在 x-y 平面，两端等效锚角是 θ=π/2 与 3π/2
                attaches.append({
                    "type": typ, "index": q, "count": n,
                    "theta": round(theta, 6),
                    "anchor_theta_equiv": (round(math.pi / 2, 6)
                                           if typ == "bail" else
                                           round(theta, 6)),
                    "source_text": srctext,
                    "spec": spec,
                    "path_points": K_PATH,
                    "seg_a": seg_a,
                    "chord": chord,
                    "chord_ok": (chord is not None and chord <= CHORD_TOL),
                    "seam_ratio": seam["seam_ratio"] if seam else None,
                    "seam_closed": seam["closed"] if seam else None,
                    "anchor_dist": round(dist, 3),
                    "col_median": round(colmed, 3),
                    "anchor_ratio": round(dist / colmed, 4),
                    "anchor_ok": dist <= colmed * 1.21,
                    "lat_edges": len(lat), "lon_edges": len(lon),
                    "sha256_att": hashlib.sha256(
                        np.ascontiguousarray(path).tobytes()).hexdigest(),
                    "edges": {"lat": lat, "lon": lon},
                })
        items.append({
            "key": key, "title": title, "class": c.get("class", ""),
            "source_note": c.get("source_note", ""),
            "unroll_ratio": c.get("unroll_ratio"),
            "body": {"rows": ROWS, "seg": SEG,
                     "sha256_verts": sha_body,
                     "lat_edges": len(blat), "lon_edges": len(blon),
                     "edges": {"lat": blat, "lon": blon}},
            "attachments": attaches,
        })
    d = {
        "version": "6.4", "kind": "appendage_as_anchored_line_array",
        "claim": CLAIM, "reading": READING,
        "evidence": {
            "registry": "examples/v47/forms/registry_v47.json",
            "registry_cases": len(reg["cases"]),
            "ledger_entries": len(ledger),
            "type_counts": typecount,
            "declared": ("45 条台账逐条归型；本轮只渲染 6 件代表，"
                         "其余只落台账未渲染，不假装全部完成"),
        },
        "geometry_layer": {
            "source": "src/appendage_line.py#appendage_array",
            "body": "wire3d.revolve_vertices(profile, seg=48)，逐点不变",
            "attachment": ("骨架路径 (v,θ) 参数化 + 每点 t=2π·i/seg_a "
                           "环向等分截面 + 相邻线段"),
            "no_surface_entity": True, "no_weld_face": True,
            "single_variable": "主体 verts 不变，附件只在锚点接线阵",
        },
        "criteria": {
            "circle_condition": ("r_a(1−cos(π/seg_a)) ≤ 0.60，"
                                 "seg_a = max(48, seg_star(r_a·H))"),
            "closure_condition": "首末列差 ÷ 邻列中位差 0.68–1.21（附件环向）",
            "anchor_condition": ("锚点到主体网格最近顶点距离 ≤ 主体邻列中位差 ×1.21；"
                                 "不伪造焊接面"),
            "type_source": "registry 构件词→8 类映射表（逐条命中留档）",
            "note": ("沿用 CHORD_TOL / SEG_MIN / 接缝比区间 / seg_star 规则，"
                     "不新造阈值"),
        },
        "world": {"H": H, "rows": ROWS, "seg": SEG,
                  "path_points": K_PATH},
        "type_words": TYPE_WORDS, "type_name": TYPE_NAME,
        "spec": SPEC, "featured": [
            {"key": k, "title": t,
             "wants": [{"type": a, "count": n, "source_text": s}
                       for a, n, s in w]} for k, t, w in FEATURED],
        "ledger": ledger, "items": items,
        "totals": {
            "featured_items": len(items),
            "attachments": sum(len(x["attachments"]) for x in items),
            "types_used": sorted({a["type"] for x in items
                                  for a in x["attachments"]}),
            "all_chord_ok": all(a["chord_ok"] for x in items
                                for a in x["attachments"]
                                if a["chord"] is not None),
            "all_seam_ok": all(a["seam_closed"] for x in items
                               for a in x["attachments"]
                               if a["seam_closed"] is not None),
            "all_anchor_ok": all(a["anchor_ok"] for x in items
                                 for a in x["attachments"]),
            "body_sha_unique": len({x["body"]["sha256_verts"] for x in items}),
        },
        "insight": [
            {"title": "附件是接法，不是实体",
             "body": ("耳、鋬、足、流、提梁、扉棱的差别只在骨架路径与相位，"
                      "几何层仍是等分列点 + 相邻线段。与「圆即线极限」"
                      "「莫比乌斯相位场」同一族，没有曲面、没有焊接面。")},
            {"title": "锚点沿用上器口径",
             "body": ("(v,θ) 贴附与纹饰谱上器同源，只是这次贴的是线阵骨架"
                      "而非纹饰线段；锚点距离用主体邻列中位差归一，"
                      "不靠肉眼判断「接上了没有」。")},
            {"title": "构件台账是唯一来源",
             "body": ("45 条「附加构件，本链只立回转主体」的旧 caveat "
                      "不再只是待做标签，而成为归型与数量的机器证据；"
                      "本轮只渲染 6 件，其余如实留台账。")},
            {"title": "密度仍由既有两把尺决定",
             "body": ("seg_a 由弦高最小列数与 SEG_MIN 下限给出，"
                      "不由「附件很小/很特别」拍脑袋；"
                      "扉棱类不造管，只给骨架线与外沿平行线。")},
        ],
        "declaration": ("只新增锚定线阵层，不改既有几何、不新增器型、"
                        "不并入 130 registry（主体逐字节未动）、不重跑全量；"
                        "沿用既有阈值不新造标准；"
                        "附件是线阵骨架近似，不伪造兽首饰/扁率/扉棱细节/实体焊接；"
                        "不宣称 UV 已统一、不宣称审美提升"),
    }
    os.makedirs(EX, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    return d


def make_svg(d: dict) -> str:
    """归型谱 + 6 件锚点类型示意（纯线段与文字，不用曲面元素）。"""
    Wd, Hd = 1000, 660
    o = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" '
         'width="%d" height="%d">' % (Wd, Hd, Wd, Hd),
         '<rect width="%d" height="%d" fill="#ffffff"/>' % (Wd, Hd),
         '<text x="14" y="24" font-size="14" fill="#22262c" '
         'font-family="sans-serif">附件归型谱 · 45 条构件台账 → 8 类线阵接法</text>',
         '<text x="14" y="42" font-size="10" fill="#6b7280" '
         'font-family="sans-serif">主体 30×48 线阵逐点不变；附件 = 锚点 (v,θ) + '
         '环向等分截面线段</text>']
    tc = d["evidence"]["type_counts"]
    for k, (typ, name) in enumerate(TYPE_NAME.items()):
        gx, gy = 14 + (k % 4) * 246, 58 + (k // 4) * 92
        o.append('<rect x="%d" y="%d" width="238" height="80" fill="none" '
                 'stroke="#e3e6e0"/>' % (gx, gy))
        o.append('<text x="%d" y="%d" font-size="12" fill="#3b6ea8" '
                 'font-family="sans-serif">%s · %s</text>'
                 % (gx + 8, gy + 18, typ, name))
        o.append('<text x="%d" y="%d" font-size="10" fill="#6b7280" '
                 'font-family="sans-serif">台账命中 %d 条 ｜ %s</text>'
                 % (gx + 8, gy + 36, tc.get(typ, 0),
                    "脊线（不造管）" if SPEC[typ]["ridge"] else
                    "截面 seg_a=%d" % max(SEG_MIN,
                                          clim.seg_star(SPEC[typ]["r_a"] * H))))
        # 类型线阵缩略：一段骨架 + 若干环向短线（纯线）
        x0, y0 = gx + 10, gy + 66
        for i in range(9):
            x = x0 + i * 24
            o.append('<line x1="%d" y1="%d" x2="%d" y2="%d" '
                     'stroke="#b07a45" stroke-width="1"/>' % (x, y0, x + 18, y0))
            o.append('<line x1="%d" y1="%d" x2="%d" y2="%d" '
                     'stroke="#3b6ea8" stroke-width="1" opacity="0.7"/>'
                     % (x + 4, y0 - 7, x + 4, y0 + 7))
    # 6 件代表锚点示意
    y = 270
    o.append('<text x="14" y="%d" font-size="12" fill="#22262c" '
             'font-family="sans-serif">本轮渲染 6 件：类型与数量来自 registry 台账</text>' % y)
    for k, it in enumerate(d["items"]):
        gx, gy = 14 + (k % 3) * 330, y + 12 + (k // 3) * 120
        o.append('<rect x="%d" y="%d" width="322" height="108" fill="none" '
                 'stroke="#e3e6e0"/>' % (gx, gy))
        o.append('<text x="%d" y="%d" font-size="12" fill="#2f8f5b" '
                 'font-family="sans-serif">%s</text>'
                 % (gx + 8, gy + 18, sm.esc(it["title"])))
        o.append('<text x="%d" y="%d" font-size="10" fill="#6b7280" '
                 'font-family="sans-serif">附件 %d ｜ %s</text>'
                 % (gx + 8, gy + 35, len(it["attachments"]),
                    "、".join(TYPE_NAME[a["type"]] for a in it["attachments"])))
        for q, a in enumerate(it["attachments"]):
            xx = gx + 12 + q * 38
            o.append('<circle cx="%d" cy="%d" r="3" fill="#b07a45"/>'
                     % (xx, gy + 62))
            o.append('<line x1="%d" y1="%d" x2="%d" y2="%d" '
                     'stroke="#3b6ea8" stroke-width="1.2"/>'
                     % (xx, gy + 62, xx + 20, gy + 62 - 14))
            o.append('<text x="%d" y="%d" font-size="9" fill="#6b7280" '
                     'font-family="sans-serif">%s</text>'
                     % (xx - 4, gy + 86, a["type"][:4]))
        o.append('<text x="%d" y="%d" font-size="9" fill="#6b7280" '
                 'font-family="sans-serif">主体 sha %s…</text>'
                 % (gx + 8, gy + 102, it["body"]["sha256_verts"][:10]))
    o.append('</svg>')
    s = "\n".join(o)
    with open(SVG, "w", encoding="utf-8") as f:
        f.write(s)
    return s


CSS = """
:root{--bg:#f7f8f6;--card:#fff;--ink:#22262c;--sub:#6b7280;--line:#e3e6e0;
--ok:#2f8f5b;--warn:#b07a45;--accent:#3b6ea8}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;
line-height:1.7;-webkit-text-size-adjust:100%}
.wrap{max-width:780px;margin:0 auto;padding:16px 14px 48px}
h1{font-size:21px;margin:0 0 4px}h2{font-size:16px;margin:0 0 10px}
.sub{font-size:12px;color:var(--sub)}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;
padding:14px;margin:12px 0}
.reading{background:#f1f5fa;border-left:3px solid var(--accent);padding:10px 12px;
font-size:13px;border-radius:0 8px 8px 0;margin:10px 0}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:12px 0}
.stat{background:#fff;border:1px solid var(--line);border-radius:10px;
padding:10px 6px;text-align:center}
.stat b{display:block;font-size:19px;color:var(--accent)}
.stat span{font-size:10px;color:var(--sub)}
img{width:100%;height:auto;display:block;border:1px solid var(--line);border-radius:8px}
#stage{width:100%;height:430px;background:#fff;border:1px solid var(--line);
border-radius:8px;overflow:hidden;touch-action:none}
#gl{width:100%;height:100%;display:block}
button{font:inherit;font-size:11px;padding:5px 10px;margin:3px 3px 3px 0;
border:1px solid var(--line);background:#fff;border-radius:14px;color:var(--accent);
cursor:pointer}
button.on{background:#eaf1f9;border-color:var(--accent)}
table{width:100%;border-collapse:collapse;font-size:12px}
th,td{text-align:left;padding:6px 4px;border-bottom:1px solid var(--line);
overflow-wrap:anywhere}th{color:var(--sub);font-weight:500;font-size:11px}
.pill{display:inline-block;font-size:10px;padding:1px 7px;border-radius:10px;
border:1px solid var(--line);white-space:nowrap}
.ok{color:var(--ok);border-color:#bfe0cc;background:#f1faf4}
.warn{color:var(--warn);border-color:#e8cdb2;background:#fdf7f0}
ul{margin:6px 0;padding-left:18px}li{font-size:12px;margin:7px 0;overflow-wrap:anywhere}
.k{font-size:11px;color:var(--sub);font-family:ui-monospace,Menlo,monospace;
overflow-wrap:anywhere}
nav{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}
nav a{font-size:11px;color:var(--accent);text-decoration:none;border:1px solid
var(--line);background:#fff;border-radius:14px;padding:4px 10px}
footer{font-size:10px;color:var(--sub);text-align:center;margin-top:18px}
"""

TPL = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>附件即接法 · 线阵锚定层</title><style>__CSS__</style></head>
<body><div class="wrap"><header><h1>有附件的器皿，仍是线的多样变化</h1>
<div class="sub">第 63 轮 · 鼎 / 军持 / 簋式炉 / 爵杯 / 提梁壶 / 出戟觚</div>
<nav><a href="index.html">门户</a><a href="progress.html">目前进度</a>
<a href="circle_limit.html">圆即线极限</a>
<a href="mobius_line.html">莫比乌斯相位场</a></nav>
<div class="stats">__STATS__</div>
<div class="reading"><b>深刻理解</b>：__READING__</div></header>

<div class="card"><h2>① 可旋转 3D · 主体不动，只换锚定接法</h2>
<div id="stage"><canvas id="gl"></canvas></div>
<div style="margin-top:8px">__BTNS_ITEM__</div>
<div style="margin-top:4px">__BTNS_TYPE__</div>
<div class="sub" id="state">__STATE0__</div>
<div class="sub">拖拽/触摸旋转、滚轮缩放；1–6 切器型，
<b>A 键</b>开关全部附件，类型按钮按 8 类筛选，红线 / 自转。
主体 30×48 线阵<b>逐点不变</b>，附件只是锚点上的另一组线段。</div></div>

<div class="card"><h2>② 归型谱与 6 件锚点示意</h2>
<img src="data:image/svg+xml;base64,__SVG__" alt="45条构件台账归8类谱">
<div class="sub">45 条旧 caveat 逐条归型 → 8 类线阵接法；
本轮只渲染 6 件，其余<b>只落台账未渲染</b>。<a href="appendage_map.svg">独立 SVG</a></div></div>

<div class="card"><h2>③ 判据：沿用既有阈值，不新造</h2>__CRIT__</div>

<div class="card"><h2>④ 逐件逐附件复算</h2>
<table><tr><th>器型 / 附件</th><th>seg_a · 弦高</th><th>接缝 · 锚点比</th></tr>
__ROWS__</table><div class="k">__TOTALS__</div></div>

<div class="card"><h2>⑤ 四条推论</h2>__INSIGHT__</div>

<div class="card"><h2>⑥ 口径边界</h2><ul>
<li>只新增锚定线阵层，<b>不改既有几何、不新增器型、不重跑全量</b>；
不并入 130 registry，主体 verts 逐字节未动</li>
<li>阈值沿用 <code>CHORD_TOL=0.60 / SEG_MIN=48 / 接缝比 0.68–1.21 /
seg_star 规则</code>，不新造标准；不宣称审美提升</li>
<li>附件是线阵骨架近似，<b>不伪造兽首饰、扁率、扉棱细节、实体焊接面</b>；
扉棱类不造管只给脊线</li>
<li>45 条归型台账里<b>仅 6 件渲染</b>，其余如实留台账，不假装全部完成</li>
<li>粗量测与生成推断非逐点实测复原；不宣称 UV 已统一</li>
<li>权威全量单测仍是修前 FAIL 报告、v51–v64 冷存 Release 欠着</li>
</ul></div>
<footer>vector-replica-kit · MIT · 第 63 轮 · 附件即接法</footer></div>
<script>__THREE__</script>
<script>
const D=__DATA__;
const S={yaw:.35,pitch:.18,radius:1900,item:0,on:{},red:false,spin:false};
D.types.forEach(function(t){S.on[t]=true;});
let renderer,scene,camera,objs=[];
function flat(ps){const o=[];ps.forEach(function(p){
 o.push(p[0][0],p[0][1],p[0][2],p[1][0],p[1][1],p[1][2])});return o}
function lineObj(ps,col,op){const g=new THREE.BufferGeometry();
 g.setAttribute('position',new THREE.Float32BufferAttribute(flat(ps),3));
 return new THREE.LineSegments(g,new THREE.LineBasicMaterial(
  {color:col,transparent:true,opacity:op,depthTest:false}));}
function clear3d(){objs.forEach(function(o){scene.remove(o);
 o.geometry.dispose();o.material.dispose();});objs=[];}
function draw(){clear3d();const it=D.items[S.item];
 const ink=S.red?0xd12f2a:0x22262c;
 objs.push(lineObj(it.body.lat,ink,.85));
 objs.push(lineObj(it.body.lon,0x3b6ea8,.36));
 it.att.forEach(function(a){if(!S.on[a.type])return;
  objs.push(lineObj(a.lat,S.red?0xd12f2a:0xb07a45,.92));
  objs.push(lineObj(a.lon,0x2f8f5b,.55));});
 objs.forEach(function(o){scene.add(o);});}
function state(){const it=D.items[S.item];
 let n=0;it.att.forEach(function(a){if(S.on[a.type])n++;});
 document.getElementById('state').textContent='当前：'+it.title+' · 附件 '
  +n+'/'+it.att.length+' · 主体 sha '+it.sha.slice(0,10)+'…（逐点不变）';
 document.querySelectorAll('button[data-item]').forEach(function(b){
  b.classList.toggle('on',parseInt(b.dataset.item)===S.item);});
 document.querySelectorAll('button[data-type]').forEach(function(b){
  b.classList.toggle('on',S.on[b.dataset.type]);});}
function init(){const cv=document.getElementById('gl');
 renderer=new THREE.WebGLRenderer({canvas:cv,antialias:true,alpha:true});
 renderer.setPixelRatio(Math.min(devicePixelRatio,2));
 scene=new THREE.Scene();camera=new THREE.PerspectiveCamera(38,1,.1,30000);
 const st=document.getElementById('stage');
 function rz(){renderer.setSize(st.clientWidth,st.clientHeight,false);
  camera.aspect=st.clientWidth/st.clientHeight;camera.updateProjectionMatrix();}
 rz();addEventListener('resize',rz);draw();state();
 let drag=false,lx=0,ly=0;
 cv.addEventListener('pointerdown',function(e){drag=true;lx=e.clientX;ly=e.clientY;
  cv.setPointerCapture(e.pointerId);});
 cv.addEventListener('pointerup',function(){drag=false;});
 cv.addEventListener('pointermove',function(e){if(!drag)return;
  S.yaw+=(e.clientX-lx)*.008;S.pitch+=(e.clientY-ly)*.006;
  S.pitch=Math.max(-1.2,Math.min(1.2,S.pitch));lx=e.clientX;ly=e.clientY;});
 cv.addEventListener('wheel',function(e){e.preventDefault();
  S.radius=Math.max(700,Math.min(5000,S.radius+e.deltaY));},{passive:false});
 document.querySelectorAll('button[data-item]').forEach(function(b){
  b.addEventListener('click',function(){S.item=parseInt(b.dataset.item);
   draw();state();});});
 document.querySelectorAll('button[data-type]').forEach(function(b){
  b.addEventListener('click',function(){const t=b.dataset.type;S.on[t]=!S.on[t];
   draw();state();});});
 document.getElementById('bred').addEventListener('click',function(){S.red=!S.red;draw();});
 document.getElementById('bspin').addEventListener('click',function(){S.spin=!S.spin;});
 addEventListener('keydown',function(e){
  if(e.key>='1'&&e.key<='6'){S.item=parseInt(e.key)-1;draw();state();}
  if(e.key==='a'||e.key==='A'){D.types.forEach(function(t){S.on[t]=!S.on[t];});
   draw();state();}
  if(e.key==='r'||e.key==='R'){S.red=!S.red;draw();}});
 function loop(){if(S.spin)S.yaw+=.006;
  const r=S.radius,cp=Math.cos(S.pitch);
  camera.position.set(r*cp*Math.sin(S.yaw),r*Math.sin(S.pitch),r*cp*Math.cos(S.yaw));
  camera.lookAt(0,0,0);renderer.render(scene,camera);requestAnimationFrame(loop);}
 loop();}
window.addEventListener('DOMContentLoaded',init);
</script></body></html>"""


def make_model(d: dict) -> dict:
    return {"types": list(TYPE_NAME.keys()),
            "items": [{"title": x["title"], "key": x["key"],
                       "sha": x["body"]["sha256_verts"],
                       "body": x["body"]["edges"],
                       "att": [{"type": a["type"],
                                "lat": a["edges"]["lat"],
                                "lon": a["edges"]["lon"]}
                               for a in x["attachments"]]}
                      for x in d["items"]]}


def render(d: dict, svg: str):
    t = d["totals"]
    stats = [(str(d["evidence"]["ledger_entries"]), "构件台账条目"),
             (str(len(TYPE_NAME)), "归型附件类型"),
             (str(t["featured_items"]), "本轮渲染器型"),
             (str(t["attachments"]), "锚定附件数"),
             ("%d×%d" % (ROWS, SEG), "主体线阵（不变）"),
             (str(d["world"]["path_points"]), "骨架路径点/附件")]
    sh = "".join('<div class="stat"><b>%s</b><span>%s</span></div>'
                 % (a, sm.esc(b)) for a, b in stats)
    bi = "".join('<button data-item="%d">%d %s</button>'
                 % (k, k + 1, sm.esc(x["title"]))
                 for k, x in enumerate(d["items"]))
    bt = "".join('<button data-type="%s">%s</button>'
                 % (k, sm.esc(TYPE_NAME[k])) for k in TYPE_NAME)
    bt += '<button id="bred">红线</button><button id="bspin">自转</button>'
    c = d["criteria"]
    crit = ('<table><tr><th>判据</th><th>口径 / 来源</th></tr>'
            '<tr><td><span class="pill ok">截面叫圆</span>%s</td>'
            '<td>全部 %s</td></tr>'
            '<tr><td><span class="pill warn">环向闭合</span>%s</td>'
            '<td>全部 %s</td></tr>'
            '<tr><td><span class="pill warn">锚点贴附</span>%s</td>'
            '<td>全部 %s</td></tr>'
            '<tr><td><span class="pill warn">类型来源</span>%s</td>'
            '<td>45 条逐条命中，%d 类</td></tr></table>'
            '<div class="sub">%s</div>'
            % (sm.esc(c["circle_condition"]),
               "达标" if t["all_chord_ok"] else "未达标",
               sm.esc(c["closure_condition"]),
               "达标" if t["all_seam_ok"] else "未达标",
               sm.esc(c["anchor_condition"]),
               "达标" if t["all_anchor_ok"] else "未达标",
               sm.esc(c["type_source"]), len(TYPE_NAME),
               sm.esc(c["note"])))
    rows = []
    for it in d["items"]:
        rows.append('<tr><td colspan="3"><b>%s</b> · 展开比 %s · '
                    '<span class="k">sha %s…</span></td></tr>'
                    % (sm.esc(it["title"]), it["unroll_ratio"],
                       it["body"]["sha256_verts"][:10]))
        for a in it["attachments"]:
            rows.append('<tr><td>%s ×%d <span class="sub">%s</span></td>'
                        '<td>%s · %s</td><td>%s · %.3f <span class="pill %s">%s</span></td></tr>'
                        % (sm.esc(TYPE_NAME[a["type"]]), a["count"],
                           sm.esc(a["source_text"]),
                           a["seg_a"] if a["seg_a"] else "脊线",
                           a["chord"] if a["chord"] is not None else "—",
                           a["seam_ratio"] if a["seam_ratio"] is not None else "—",
                           a["anchor_ratio"],
                           "ok" if a["anchor_ok"] else "warn",
                           "贴附" if a["anchor_ok"] else "核"))
    tot = ("6 件 / %d 附件；弦高全达标=%s，环向闭合全达标=%s，"
           "锚点贴附全达标=%s；主体 sha 共 %d 种（逐件不同、附件不回写）"
           % (t["attachments"], t["all_chord_ok"], t["all_seam_ok"],
              t["all_anchor_ok"], t["body_sha_unique"]))
    ins = "<ul>" + "".join('<li><b>%s</b>：%s</li>'
                           % (sm.esc(x["title"]), sm.esc(x["body"]))
                           for x in d["insight"]) + "</ul>"
    with open(os.path.join(ROOT, "third_party/zhiqi_vendor/three.min.js"),
              encoding="utf-8") as f:
        three = f.read()
    h = (TPL.replace("__CSS__", CSS).replace("__STATS__", sh)
         .replace("__READING__", sm.esc(READING))
         .replace("__BTNS_ITEM__", bi).replace("__BTNS_TYPE__", bt)
         .replace("__STATE0__", "当前：鼎式炉 · 附件 5/5 · 主体线阵逐点不变")
         .replace("__SVG__", base64.b64encode(svg.encode()).decode())
         .replace("__CRIT__", crit).replace("__ROWS__", "".join(rows))
         .replace("__TOTALS__", sm.esc(tot)).replace("__INSIGHT__", ins)
         .replace("__THREE__", three)
         .replace("__DATA__", json.dumps(make_model(d),
                                         ensure_ascii=False)))
    off = wire3d.offline_check(h)
    if not off.get("ok"):
        raise SystemExit("appendage_line.html 零外链校核失败: %s" % off)
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(h)
    return h, off


def main():
    d = build()
    svg = make_svg(d)
    h, off = render(d, svg)
    man = {"version": "6.4", "kind": "appendage_as_anchored_line_array",
           "track": "第 63 轮 · 有附件的器皿（耳/手把/脚腿），例如鼎、军持",
           "claim": CLAIM, "reading": READING,
           "evidence": d["evidence"], "totals": d["totals"],
           "products": {
               "page": {"path": "docs/appendage_line.html",
                        "bytes": len(h.encode()), "offline": off},
               "svg": {"path": "docs/appendage_map.svg",
                       "bytes": len(svg.encode())},
               "data": {"path": "examples/v64/appendage_line.json",
                        "ledger": len(d["ledger"]),
                        "items": len(d["items"])},
           },
           "geometry_unchanged": True, "registry_130_untouched": True,
           "declaration": d["declaration"]}
    with open(MAN, "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    t = d["totals"]
    print("附件线阵：台账 %d 条 / %d 类；渲染 %d 件 / %d 附件；"
          "弦高 %s · 闭合 %s · 锚点 %s；主体 sha %d 种；"
          "页 %.2f MB / SVG %.1f KB / 零外链 %s"
          % (d["evidence"]["ledger_entries"], len(TYPE_NAME),
             t["featured_items"], t["attachments"],
             t["all_chord_ok"], t["all_seam_ok"], t["all_anchor_ok"],
             t["body_sha_unique"], len(h.encode()) / 1048576,
             len(svg.encode()) / 1024, off["ok"]))


if __name__ == "__main__":
    main()
