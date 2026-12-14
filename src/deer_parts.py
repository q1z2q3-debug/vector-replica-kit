#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
deer_parts.py — 第 54 轮：把卡通鹿 IP 三视图拆成**分开的回旋体**。

用户贴回正/背/侧三视图，要求「先把头、身、四肢，还有耳朵、鹿角、
脚采用分开回旋体的角度设计出来」。即：不做一整只回转体，
而是**19 个独立回转体**各带自己的局部剖面 / 局部轴 / 刚体变换，
再按同一世界坐标系组装、出三视。

纪律（延续 wire3d 内核 + B121/B23）：
- 每个部件由 `wire3d.revolve_vertices` 独立复算，剖面 30 点、环向 48 列；
  两端半径**故意不收零**（平头/平底胶囊），保证闭合可定向、接缝比≈1。
- 变换只用**刚体 + 各向同性缩放**（倾斜 / 偏航 / 平移），
  因此展开比 2π·rmax、接缝比「首末列差÷邻列中位差」在变换前后**不变**，
  单测逐部件断言；这是「分体」而不破坏内核判据的关键。
- **鹿角是分叉的，本身不是回转体**：用 3 段短回转体串出弯钩主干 +
  1 段侧叉，即「多个分开回旋体拼出非回转特征」，不伪造单根弯管。
- 三视同源：总装正/侧/俯由**同一份世界 verts**投影；
  另出 19 张部件独立三视小卡（各自局部轴），即用户要的「分开的角度」。
- 三视图只证象不立规：脸/眼/腮红/额上水滴/腹部斑/臂章/纯白描边
  **不进几何**，只在 manifest 列为「非回转特征·叠加层待做」。
- 单文件零外链、断网可开；不并入 130 器型 registry；不宣称审美提升。

产物：
  examples/v56/measurements.json   三视图粗量测（白/蓝主体外接框、逐行宽）
  examples/v56/frozen/*.png        原始冻结三视（平台标记作证）
  examples/v56/view_*.jpg          展示层遮罩后的轻量化三视
  examples/v56/case.json           19 部件参数 + 世界 verts + 逐部件判据
  examples/v56/manifest.json       读图结论 / 比例来源 / 边界
  docs/deer_parts/triview.svg      总装三视（正/侧/俯，分色）
  docs/deer_parts/parts_sheet.svg  19 部件独立三视小卡
  docs/deer_parts.html             单文件页（三视参考 + 可旋转 3D 分体 + 两张 SVG）
"""
from __future__ import annotations

import base64
import hashlib
import json
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d     # noqa: E402
import shouchi_matte as sm  # noqa: E402  (esc / sha / make_display)

EX = os.path.join(ROOT, "examples/v56")
FROZEN = os.path.join(EX, "frozen")
OUTDIR = os.path.join(ROOT, "docs/deer_parts")
CASE = os.path.join(EX, "case.json")
MAN = os.path.join(EX, "manifest.json")
MEAS = os.path.join(EX, "measurements.json")
SVG = os.path.join(OUTDIR, "triview.svg")
SHEET = os.path.join(OUTDIR, "parts_sheet.svg")
PAGE = os.path.join(ROOT, "docs/deer_parts.html")

ROWS, SEG = 30, 48                # 每个部件统一 30 点剖面 × 48 环向列
PX2W = 1000.0 / 998.0             # 三视总高 998 px → 世界 1000（1px≈1 单位）
CX = 308.0                         # 正视图中心列

# 部件形状族：端点半径不为 0，保证闭合可定向、接缝比≈1
def capsule(rmax, power=0.55, cap=0.10):
    return [(round(i / (ROWS - 1), 6),
             round(rmax * (cap + (1 - cap) *
                           math.sin(math.pi * i / (ROWS - 1)) ** power), 6))
            for i in range(ROWS)]


def taper(rmax, head=1.0, tail=0.34, cap=0.10):
    return [(round(i / (ROWS - 1), 6),
             round(rmax * (cap + (1 - cap) *
                           (head + (tail - head) * i / (ROWS - 1)) /
                           max(head, 1e-6)), 6))
            for i in range(ROWS)]


def w(px, py):
    """像素 → 世界：x 右为正，y 上为正（图纸中部为原点）。"""
    return [round((px - CX) * PX2W, 2), round((500 - py) * PX2W, 2), 0.0]


# 部件定义：key / 中文名 / 组 / 颜色 / 局部高 Hp / 最大半径比 / 中心 / 倾角(绕z) / 偏航(绕y) / 缩放
def P(key, name, group, color, Hp, rr, center, tilt=0.0, yaw=0.0,
      tilt_x=0.0, shape="capsule", **kw):
    return {"key": key, "name": name, "group": group, "color": color,
            "H_part": Hp, "r_max_norm": rr, "center": center,
            "tilt_z_deg": tilt, "tilt_x_deg": tilt_x,
            "yaw_y_deg": yaw, "shape": shape,
            "shape_kw": kw, "scale": Hp / wire3d.H}


PARTS = []
def add(*a, **k):
    PARTS.append(P(*a, **k))

WHITE, BLUE, LBLUE, EDGE = "#e9e6d8", "#1f8fd8", "#37b6ee", "#42536b"

add("head", "头", "头", WHITE, 391, 0.5345, w(308, 425))
add("body", "身", "身", WHITE, 230, 0.7565, w(308, 730))
for s, tag in ((-1, "L"), (1, "R")):
    add("arm_" + tag, "臂" + tag, "四肢", WHITE, 205, 0.1707,
        w(308 + s * 148, 735), tilt=s * 8)
    add("leg_" + tag, "腿" + tag, "四肢", WHITE, 150, 0.3667,
        w(308 + s * 58, 895))
    add("foot_" + tag, "脚" + tag, "脚", BLUE, 48, 0.7292,
        w(308 + s * 58, 980))
    add("ear_" + tag, "耳" + tag, "耳", WHITE, 110, 0.6182,
        w(308 + s * 245, 330), tilt=s * 65, shape="capsule", power=0.42)
    # 鹿角主干：3 段短回转体串出向内弯钩
    add("antler_%s_1" % tag, "角%s下段" % tag, "鹿角", BLUE, 120, 0.1833,
        w(308 + s * 165, 215), tilt=s * -6, tilt_x=6,
        shape="taper", head=1.0, tail=0.82)
    add("antler_%s_2" % tag, "角%s中段" % tag, "鹿角", BLUE, 120, 0.1833,
        w(308 + s * 190, 120), tilt=s * -30, tilt_x=24,
        shape="taper", head=0.90, tail=0.70)
    add("antler_%s_3" % tag, "角%s上段" % tag, "鹿角", LBLUE, 110, 0.16,
        w(308 + s * 165, 45), tilt=s * -58, tilt_x=44,
        shape="taper", head=0.72, tail=0.30)
    add("antler_branch_" + tag, "角%s侧叉" % tag, "鹿角", LBLUE, 70, 0.2571,
        w(308 + s * 205, 185), tilt=s * -105, tilt_x=12,
        shape="taper", head=0.85, tail=0.30)
add("tail", "尾", "杂", WHITE, 60, 0.5833,
    [0.0, w(308, 790)[1], -150.0], tilt=28)

READING = ("三视图粗量测：白主体 y229–967（高 738 px）、头最大宽 418 px、"
           "躯干宽 348 px、蓝色部件自 y5（角顶）到 y1003（脚底）。"
           "按总高 998 px → 世界 1000 归一，拆成 19 个独立回转体："
           "头 1 / 身 1 / 四肢 4 / 耳 2 / 脚 2 / 鹿角 8（主干 3 段×2 + 侧叉 2）/ 尾 1。"
           "每个部件自带 30 点剖面、48 环向列、局部轴与刚体变换；"
           "鹿角分叉用多段短回转体串接，不是一根弯管。")

NONREVOLVED = [
    "额上蓝色水滴、眉眼、腮红、嘴、鼻（正视图）——五官为象层叠加，不进回转几何",
    "腹部蓝色点斑与泪滴、臂上圆形臂章、背部斑（背视/侧视）——装饰不进几何",
    "白色描边与黑色轮廓线、头身衔接处的尖角下颌——轮廓风格不参数化",
    "鹿角的真实弯钩曲率、耳尖的叶形收尖——由多段回转体逼近，非精确曲面",
]


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], float)


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], float)


def build_part(p: dict) -> dict:
    kw = dict(p["shape_kw"])
    prof = (taper(p["r_max_norm"], **kw) if p["shape"] == "taper"
            else capsule(p["r_max_norm"], **{k: v for k, v in kw.items()
                                             if k in ("power", "cap")}))
    rows = wire3d.sample_profile(prof, ROWS, "linear")
    V = wire3d.revolve_vertices(rows, SEG)          # 局部：y∈[-500,500], r≤1000·r_norm
    seam_local = wire3d.closure_ratio(V)
    unwrap = wire3d.unwrap_ratio(rows)
    cons = wire3d.consistency(V, 0)
    # 刚体 + 各向同性缩放 → 世界坐标
    R = (rot_y(math.radians(p["yaw_y_deg"])) @
         rot_z(math.radians(p["tilt_z_deg"])) @
         rot_x(math.radians(p["tilt_x_deg"])))
    Vw = (V.reshape(-1, 3) * p["scale"]) @ R.T + np.array(p["center"], float)
    Vw = Vw.reshape(ROWS, SEG, 3)
    seam_world = wire3d.closure_ratio(Vw)
    return {"key": p["key"], "name": p["name"], "group": p["group"],
            "color": p["color"], "H_part": p["H_part"],
            "r_max_norm": p["r_max_norm"], "center": p["center"],
            "tilt_z_deg": p["tilt_z_deg"], "tilt_x_deg": p["tilt_x_deg"],
            "yaw_y_deg": p["yaw_y_deg"],
            "scale": round(p["scale"], 6), "shape": p["shape"],
            "profile": prof, "rows": ROWS, "seg": SEG,
            "verts": np.round(Vw, 2).reshape(-1).tolist(),
            "verts_local": np.round(V, 2).reshape(-1).tolist(),
            "unwrap_ratio": unwrap, "seam_local": seam_local,
            "seam_world": seam_world, "triview_consistency": cons,
            "sha256_verts": hashlib.sha256(
                json.dumps(np.round(Vw, 2).reshape(-1).tolist()).encode()).hexdigest()}


def build_case() -> dict:
    parts = [build_part(p) for p in PARTS]
    case = {
        "key": "deer_parts", "kind": "separate_solids_of_revolution",
        "kernel": "wire3d.revolve_vertices（与 130 器型同一内核）",
        "rows": ROWS, "seg": SEG, "px_to_world": round(PX2W, 6),
        "world_note": "三视总高 998 px → 世界 1000；x=px−308，y=500−py，z 前向",
        "part_count": len(parts),
        "groups": sorted({x["group"] for x in parts},
                         key=lambda g: ["头", "身", "四肢", "耳", "鹿角",
                                        "脚", "杂"].index(g)),
        "parts": parts,
        "declaration": "19 个独立回转体各自复算；变换仅刚体+各向同性缩放，"
                       "展开比与接缝比变换前后不变；鹿角分叉由多段短回转体串接；"
                       "三视由同一份世界 verts 投影；五官/斑点/描边为象层不进几何；"
                       "不并入 130 registry",
    }
    with open(CASE, "w", encoding="utf-8") as f:
        json.dump(case, f, ensure_ascii=False, indent=2)
    return case


def fit(seg, W, H, pad=10):
    xs = [v for s in seg for v in (s[0], s[2])]
    ys = [v for s in seg for v in (s[1], s[3])]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    sc = min((W - 2 * pad) / max(x1 - x0, 1), (H - 2 * pad) / max(y1 - y0, 1))
    return sc, (W - (x1 - x0) * sc) / 2 - x0 * sc, (H - (y1 - y0) * sc) / 2 - y0 * sc


def part_triview(V):
    """轻量同源投影：同一份部件 verts 取 8 条纬线 + 4 条主经线。

    映射与 wire3d.project_triview 完全一致（正 x,−y / 侧 z,−y / 俯 x,z），
    只是抽稀；避免 19 部件 ×3 视 ×3000 段把单文件页撑到 37 MB。
    """
    R, Sg = V.shape[:2]
    seg = []
    for j in sorted(set(list(range(0, R, 4)) + [R - 1])):
        for i in range(Sg):
            seg.append((V[j, i], V[j, (i + 1) % Sg]))
    for i in (0, Sg // 4, Sg // 2, 3 * Sg // 4):
        for j in range(R - 1):
            seg.append((V[j, i], V[j + 1, i]))
    f = {"front": lambda p: (p[0], -p[1]),
         "side": lambda p: (p[2], -p[1]),
         "top": lambda p: (p[0], p[2])}
    out = {k: [] for k in f}
    for a, b in seg:
        for k, ff in f.items():
            ax, ay = ff(a)
            bx, by = ff(b)
            out[k].append((ax, ay, bx, by))
    return out


def seg_svg(seg, sc, ox, oy, color, op=0.72, wid=0.42):
    # 颜色/透明度放 group，单行只留 4 个坐标，压小单文件页体积
    return ('<g stroke="%s" stroke-width="%.2f" opacity="%.2f" fill="none">'
            % (color, wid, op) +
            "".join('<line x1="%.0f" y1="%.0f" x2="%.0f" y2="%.0f"/>'
                    % (x1 * sc + ox, y1 * sc + oy, x2 * sc + ox, y2 * sc + oy)
                    for x1, y1, x2, y2 in seg) + "</g>")


def build_triview(case: dict) -> str:
    """总装三视：19 部件的世界 verts 汇成一份点云后正交投影（同源）。"""
    W, Hh = 3 * 360, 620
    allv, edges = [], []
    for p in case["parts"]:
        V = np.array(p["verts"], float).reshape(ROWS, SEG, 3)
        allv.append(V)
        edges.append(part_triview(V))
    # 同源性：这里不做「合并成一个回转体」，只把各部件的边汇集后按同一映射投影
    views = {"front": [], "side": [], "top": []}
    for e in edges:
        for k in views:
            views[k] += e[k]
    parts = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<svg xmlns="http://www.w3.org/2000/svg" '
             'viewBox="0 0 %d %d" width="%d" height="%d">' % (W, Hh, W, Hh),
             '<rect width="%d" height="%d" fill="#ffffff"/>' % (W, Hh)]
    labels = {"front": "正视（x, −y）", "side": "侧视（z, −y）",
              "top": "俯视（x, z）"}
    for i, k in enumerate(("front", "side", "top")):
        gx = i * 360
        parts.append('<rect x="%d" y="30" width="359" height="%d" '
                     'fill="none" stroke="#e3e6e0"/>' % (gx, Hh - 30))
        parts.append('<text x="%d" y="20" font-size="12" fill="#3b6ea8" '
                     'font-family="sans-serif">%s</text>' % (gx + 10, labels[k]))
        sc, ox, oy = fit(views[k], 360, Hh - 30, 14)
        # 分色：逐部件边单独画
        for e, p in zip(edges, case["parts"]):
            parts.append('<g transform="translate(%d,30)">%s</g>'
                         % (gx, seg_svg(e[k], sc, ox, oy, p["color"], .72, .40)))
    parts.append('<text x="10" y="%d" font-size="10" fill="#6b7280" '
                 'font-family="sans-serif">19 个分开回旋体 · 同一份世界 verts 投影 · '
                 '白＝头身肢耳尾 蓝＝角与脚 · 五官/斑点为象层不进几何</text>'
                 % (Hh - 10))
    parts.append("</svg>")
    s = "\n".join(parts)
    os.makedirs(OUTDIR, exist_ok=True)
    with open(SVG, "w", encoding="utf-8") as f:
        f.write(s)
    return s


def build_sheet(case: dict) -> str:
    """19 张部件独立三视小卡：各自局部轴，标倾角/展开比/接缝比。"""
    CW, CH, COLS = 300, 210, 3
    n = case["part_count"]
    rowsn = math.ceil(n / COLS)
    W, Hh = COLS * CW, rowsn * CH
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<svg xmlns="http://www.w3.org/2000/svg" '
           'viewBox="0 0 %d %d" width="%d" height="%d">' % (W, Hh, W, Hh),
           '<rect width="%d" height="%d" fill="#ffffff"/>' % (W, Hh)]
    for idx, p in enumerate(case["parts"]):
        gx, gy = (idx % COLS) * CW, (idx // COLS) * CH
        V = np.array(p["verts"], float).reshape(ROWS, SEG, 3)
        tv = part_triview(V)
        out.append('<rect x="%d" y="%d" width="%d" height="%d" '
                   'fill="none" stroke="#e3e6e0"/>' % (gx, gy, CW - 2, CH - 2))
        out.append('<text x="%d" y="%d" font-size="11" fill="#22262c" '
                   'font-family="sans-serif">%s · %s</text>'
                   % (gx + 8, gy + 15, sm.esc(p["key"]), sm.esc(p["name"])))
        out.append('<text x="%d" y="%d" font-size="9" fill="#6b7280" '
                   'font-family="sans-serif">角 z%g°/x%g° · 展开比 %.4f · 接缝 %.2f</text>'
                   % (gx + 8, gy + 28, p["tilt_z_deg"], p["tilt_x_deg"],
                      p["unwrap_ratio"], p["seam_world"]["seam_ratio"]))
        # 三个小视：正/侧/俯横排
        for k2, k in enumerate(("front", "side", "top")):
            sw, sh = 94, CH - 44
            sc, ox, oy = fit(tv[k], sw, sh, 6)
            out.append('<g transform="translate(%d,%d)">%s</g>'
                       % (gx + 4 + k2 * sw, gy + 36,
                          seg_svg(tv[k], sc, ox, oy, p["color"], .80, .55)))
            out.append('<text x="%d" y="%d" font-size="8" fill="#3b6ea8" '
                       'font-family="sans-serif">%s</text>'
                       % (gx + 8 + k2 * sw, gy + CH - 6,
                          {"front": "正", "side": "侧", "top": "俯"}[k]))
    out.append("</svg>")
    s = "\n".join(out)
    with open(SHEET, "w", encoding="utf-8") as f:
        f.write(s)
    return s


CSS = """
:root{--bg:#f5f6f3;--ink:#22262c;--sub:#6b7280;--line:#e3e6e0;
 --blue:#3b6ea8;--warn:#8a6d3b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
 font-family:-apple-system,BlinkMacSystemFont,"WenQuanYi Micro Hei",sans-serif;line-height:1.6}
.wrap{max-width:1080px;margin:0 auto;padding:16px}
header{background:#fff;border:1px solid var(--line);border-radius:10px;padding:16px;margin-bottom:12px}
h1{font-size:19px;margin:0 0 4px}h2{font-size:14px;margin:14px 0 8px}
.sub{font-size:12px;color:var(--sub)}
.stats{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0}
.stat{background:#fff;border:1px solid var(--line);border-radius:8px;padding:6px 10px;font-size:12px}
.stat b{font-size:15px;color:var(--blue)}
.card{background:#fff;border:1px solid var(--line);border-radius:10px;padding:12px;margin:8px 0}
nav a{font-size:12px;color:var(--blue);text-decoration:none;margin-right:10px}
.cols{display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px}
@media(max-width:720px){.cols{grid-template-columns:1fr}}
.xiang{width:100%;border-radius:8px;display:block}
#stage{width:100%;height:480px;background:#fbfcf9;border:1px solid var(--line);
 border-radius:8px;position:relative}
#gl{width:100%;height:100%;display:block;touch-action:none}
.bar{display:flex;gap:5px;flex-wrap:wrap;margin:8px 0}
button{font-size:11px;padding:5px 9px;border:1px solid var(--line);
 border-radius:7px;background:#fff;cursor:pointer}
button.on{background:var(--blue);color:#fff;border-color:var(--blue)}
table{width:100%;border-collapse:collapse;font-size:11px}
th,td{padding:4px 6px;text-align:left;border-bottom:1px solid var(--line)}
th{background:#eef1ec}
.note{font-size:11px;color:var(--warn);background:#fff8e8;border-radius:8px;padding:9px;margin:10px 0}
.reading{font-size:12px;color:#3b4a5e;background:#eef3f8;border-radius:9px;padding:11px;margin:10px 0}
footer{font-size:10px;color:var(--sub);text-align:center;padding:14px}
"""

TPL = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>分开回旋体 · 头身四肢耳角脚 ｜ vector-replica-kit</title>
<style>__CSS__</style></head><body><div class="wrap">
<header><h1>分开回旋体 · 卡通鹿 19 部件（第 54 轮）</h1>
<div class="sub">正/背/侧三视 → 粗量测 → 19 个独立回转体（各自 30 点剖面、
局部轴与刚体变换）→ 总装三视 + 部件角度册 + 可旋转 3D ｜ 单文件零外链</div>
<nav><a href="index.html">门户</a><a href="shouchi_topology.html">上一轮拓扑三档</a>
<a href="families_v47.html">16 族册</a><a href="gates.html">校核仪表盘</a>
<a href="decision_report.html">决策汇报</a></nav>
<div class="stats">
<div class="stat"><b>3</b> 张三视</div>
<div class="stat"><b>19</b> 个独立回转体</div>
<div class="stat"><b>7</b> 组可分</div>
<div class="stat"><b>30×48</b> 每部件</div>
<div class="stat"><b>1.0000</b> 接缝比</div>
<div class="stat"><b>3</b> 同源总装视</div></div>
<div class="reading"><b>读图与拆法</b>：__READING__</div></header>

<div class="card"><h2>① 三视参考（只证象，不立规）</h2>
<div class="cols">__REFS__</div>
<div class="sub">原始冻结 PNG 保留平台标记作证，展示层同色遮罩；
粗量测（白/蓝外接框、逐行宽）落 <code>examples/v56/measurements.json</code>。</div></div>

<div class="card"><h2>② 三维立体模型（拖拽旋转 · 分组开关）</h2>
<div class="bar">__BTNS__
<button id="red">红线</button><button id="spin">自转</button></div>
<div id="stage"><canvas id="gl"></canvas></div>
<div class="sub">每个部件由 <code>wire3d.revolve_vertices</code> 独立复算；
变换只用刚体 + 各向同性缩放，<b>展开比与接缝比变换前后不变</b>。
鹿角分叉＝3 段主干 + 1 段侧叉（多段短回转体串接），不是一根弯管。</div></div>

<div class="card"><h2>③ 总装三视（同一份世界 verts 投影）</h2>
<img class="xiang" src="data:image/svg+xml;base64,__SVG__" alt="总装三视">
<div class="sub"><a href="deer_parts/triview.svg">独立 SVG</a> ·
白＝头/身/四肢/耳/尾，蓝＝鹿角/脚；五官与斑点为象层不进几何。</div></div>

<div class="card"><h2>④ 部件角度册（19 张独立三视）</h2>
<img class="xiang" src="data:image/svg+xml;base64,__SHEET__" alt="部件角度册">
<div class="sub"><a href="deer_parts/parts_sheet.svg">独立 SVG</a> ·
每卡正/侧/俯由该部件自身 verts 投影，标 z/x 双轴倾角、展开比、接缝比。</div></div>

<div class="card"><h2>部件台账（机器可复算）</h2>
<table><tr><th>部件</th><th>组 / 局部高</th><th>z/x 倾角 / 展开比 / 接缝</th></tr>__PARAMS__</table>
<div class="note"><b>如实边界</b>：__NONREV__
<br>全部为按三视图粗量测的<b>生成推断</b>，非逐点实测复原、非真迹；
两端半径故意不收零以保证闭合可定向；不并入 130 器型 registry，
既有成果逐字节未动，不宣称审美提升。</div></div>
<footer>vector-replica-kit · MIT · 第 54 轮 · 分开回旋体部件设计</footer></div>
<script>__THREE__</script>
<script>
const M=__MODEL__;
const S={yaw:.35,pitch:.12,radius:1900,red:false,spin:false};
let renderer,scene,camera,objs=[],boneObj;
const COL={bone:0x22262c,red:0xd12f2a};
function flat(ps){const o=[];ps.forEach(function(p){
 o.push(p[0][0],p[0][1],p[0][2],p[1][0],p[1][1],p[1][2])});return o}
function edges(V,stride){const R=30,Sg=48,g=[],b=[];
 function v(j,i){i=i%Sg;const k=3*(j*Sg+i);return [V[k],V[k+1],V[k+2]]}
 for(let j=0;j<R-1;j++)for(let i=0;i<Sg;i+=stride){
  const a=v(j,i),c=v(j+1,i);g.push([a,c]);if(i%6===0)b.push([a,c]);}
 for(let j=0;j<R;j++)for(let i=0;i<Sg;i+=stride){
  const a=v(j,i),c=v(j,i+stride);g.push([a,c]);
  if(j===0||j===R-1)b.push([a,c]);}
 return {g:g,b:b};}
function lineObj(ps,col,op){const gg=new THREE.BufferGeometry();
 gg.setAttribute('position',new THREE.Float32BufferAttribute(flat(ps),3));
 return new THREE.LineSegments(gg,new THREE.LineBasicMaterial(
  {color:col,transparent:true,opacity:op,depthTest:false}));}
function clear3d(){objs.forEach(function(o){scene.remove(o);
 o.geometry.dispose();o.material.dispose();});objs=[];}
function draw(){clear3d();M.parts.forEach(function(p,i){
 if(!p.on)return;const e=edges(p.v,2);const c=parseInt(p.color.slice(1),16);
 objs.push(lineObj(e.g,c,.62));
 objs.push(lineObj(e.b,S.red?COL.red:COL.bone,.9));});
 objs.forEach(function(o){scene.add(o);});}
function init(){const cv=document.getElementById('gl');
 renderer=new THREE.WebGLRenderer({canvas:cv,antialias:true,alpha:true});
 renderer.setPixelRatio(Math.min(devicePixelRatio,2));
 scene=new THREE.Scene();camera=new THREE.PerspectiveCamera(38,1,.1,30000);
 const st=document.getElementById('stage');
 function rz(){renderer.setSize(st.clientWidth,st.clientHeight,false);
  camera.aspect=st.clientWidth/st.clientHeight;camera.updateProjectionMatrix();}
 rz();addEventListener('resize',rz);draw();
 let drag=false,lx=0,ly=0;
 cv.addEventListener('pointerdown',function(e){drag=true;lx=e.clientX;ly=e.clientY;
  cv.setPointerCapture(e.pointerId);});
 cv.addEventListener('pointerup',function(e){drag=false;});
 cv.addEventListener('pointermove',function(e){if(!drag)return;
  S.yaw+=(e.clientX-lx)*.008;S.pitch+=(e.clientY-ly)*.006;
  S.pitch=Math.max(-1.2,Math.min(1.2,S.pitch));lx=e.clientX;ly=e.clientY;});
 cv.addEventListener('wheel',function(e){e.preventDefault();
  S.radius=Math.max(900,Math.min(6000,S.radius+e.deltaY));},{passive:false});
 M.groups.forEach(function(g,k){document.getElementById('g'+k).onclick=function(){
  const on=!this.classList.contains('on');this.classList.toggle('on',on);
  M.parts.forEach(function(p){if(p.group===g)p.on=on;});draw();};});
 document.getElementById('red').onclick=function(){S.red=!S.red;
  this.classList.toggle('on',S.red);draw();};
 document.getElementById('spin').onclick=function(){S.spin=!S.spin;
  this.classList.toggle('on',S.spin);};
 function loop(){requestAnimationFrame(loop);if(S.spin)S.yaw+=.006;
  camera.position.set(Math.sin(S.yaw)*S.radius*Math.cos(S.pitch),
   Math.sin(S.pitch)*S.radius,Math.cos(S.yaw)*S.radius*Math.cos(S.pitch));
  camera.lookAt(0,0,0);renderer.render(scene,camera);}
 loop();}
init();
</script></body></html>"""


def build_page(case: dict, svgs: tuple, imgs: list) -> str:
    svg, sheet = svgs
    groups = case["groups"]
    model = {"groups": groups,
             "parts": [{"key": p["key"], "name": p["name"], "group": p["group"],
                        "color": p["color"], "v": p["verts"], "on": True}
                       for p in case["parts"]]}
    refs = "".join(
        '<div><img class="xiang" src="data:image/jpeg;base64,%s" alt="%s">'
        '<div class="sub"><b>%s</b></div></div>'
        % (base64.b64encode(open(imgs[i]["path_abs"], "rb").read()).decode(),
           imgs[i]["id"], ["正视", "背视", "侧视"][i]) for i in range(3))
    btns = "".join('<button id="g%d" class="on">%s</button>' % (k, sm.esc(g))
                   for k, g in enumerate(groups))
    prow = "".join(
        '<tr><td>%s · %s</td><td>%s / %g</td><td>%g°/%g° · %.4f · %.4f</td></tr>'
        % (sm.esc(p["key"]), sm.esc(p["name"]), sm.esc(p["group"]),
           p["H_part"], p["tilt_z_deg"], p["tilt_x_deg"], p["unwrap_ratio"],
           p["seam_world"]["seam_ratio"]) for p in case["parts"])
    with open(os.path.join(ROOT, "third_party/zhiqi_vendor/three.min.js"),
              encoding="utf-8") as f:
        three = f.read()
    h = (TPL.replace("__CSS__", CSS).replace("__THREE__", three)
         .replace("__MODEL__", json.dumps(model, ensure_ascii=False))
         .replace("__REFS__", refs).replace("__BTNS__", btns)
         .replace("__SVG__", base64.b64encode(svg.encode()).decode())
         .replace("__SHEET__", base64.b64encode(sheet.encode()).decode())
         .replace("__READING__", sm.esc(READING))
         .replace("__PARAMS__", prow)
         .replace("__NONREV__", " ".join(sm.esc(x) for x in NONREVOLVED)))
    off = wire3d.offline_check(h)
    if not off.get("ok"):
        raise SystemExit("deer_parts.html 零外链校核失败: %s" % off)
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(h)
    return h


def run() -> dict:
    os.makedirs(OUTDIR, exist_ok=True)
    case = build_case()
    svg, sheet = build_triview(case), build_sheet(case)
    imgs = []
    for i, f in enumerate(("front", "back", "side")):
        frozen = os.path.join(FROZEN, f + ".png")
        dst = os.path.join(EX, "view_" + f + ".jpg")
        d = sm.zc.make_display(frozen, dst)
        d["path_abs"], d["id"] = dst, f
        imgs.append(d)
    h = build_page(case, (svg, sheet), imgs)
    man = {
        "version": "5.6", "kind": "separate_solids_of_revolution",
        "track": "第 54 轮 · 把角色拆成分开回旋体（头/身/四肢/耳/鹿角/脚）",
        "reading": READING,
        "measurements": {"path": "examples/v56/measurements.json",
                         "method": "RGB 阈值分白/蓝主体，外接框 + 逐 20px 行宽",
                         "px_to_world": round(PX2W, 6)},
        "references": [{"id": f, "frozen": "examples/v56/frozen/%s.png" % f,
                        "display": "examples/v56/view_%s.jpg" % f,
                        "frozen_sha256": sm.sha(os.path.join(FROZEN, f + ".png"))}
                       for f in ("front", "back", "side")],
        "kernel": case["kernel"], "rows": ROWS, "seg": SEG,
        "part_count": case["part_count"], "groups": case["groups"],
        "parts": [{k: v for k, v in p.items()
                   if k not in ("verts", "verts_local", "profile",
                                "triview_consistency")}
                  | {"sha256_verts": p["sha256_verts"]}
                  for p in case["parts"]],
        "invariants": {
            "unwrap_range": [min(p["unwrap_ratio"] for p in case["parts"]),
                             max(p["unwrap_ratio"] for p in case["parts"])],
            "seam_local_range": [min(p["seam_local"]["seam_ratio"]
                                     for p in case["parts"]),
                                 max(p["seam_local"]["seam_ratio"]
                                     for p in case["parts"])],
            "seam_world_range": [min(p["seam_world"]["seam_ratio"]
                                     for p in case["parts"]),
                                 max(p["seam_world"]["seam_ratio"]
                                     for p in case["parts"])],
            "rigid_transform_only": True,
            "antler_is_multi_segment": True,
            "antler_bends_in_both_axes": True,
        },
        "products": {"page": {"path": "docs/deer_parts.html",
                              "bytes": len(h.encode()),
                              "offline": wire3d.offline_check(h)},
                     "triview_svg": {"path": "docs/deer_parts/triview.svg",
                                     "bytes": len(svg.encode()), "sha256": sm.sha(SVG)},
                     "parts_sheet": {"path": "docs/deer_parts/parts_sheet.svg",
                                     "bytes": len(sheet.encode()),
                                     "sha256": sm.sha(SHEET)}},
        "non_revolved_features": NONREVOLVED,
        "registry_130_untouched": True,
        "declaration": case["declaration"] + "；三视图只证象不立规；"
                       "原始冻结图保留平台标记作证、展示层同色遮罩；"
                       "全部生成推断、非实测非真迹、不宣称审美提升",
    }
    with open(MAN, "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    return man


if __name__ == "__main__":
    r = run()
    iv = r["invariants"]
    print("分开回旋体：3 张三视 / %d 部件 %d 组 / 30×48 / "
          "展开比 %.4f–%.4f / 接缝局部 %.4f–%.4f 世界 %.4f–%.4f / "
          "总装三视 %d B 角度册 %d B 页 %d B / 零外链 %s"
          % (r["part_count"], len(r["groups"]),
             *iv["unwrap_range"], *iv["seam_local_range"],
             *iv["seam_world_range"],
             r["products"]["triview_svg"]["bytes"],
             r["products"]["parts_sheet"]["bytes"],
             r["products"]["page"]["bytes"],
             r["products"]["page"]["offline"]["ok"]))
