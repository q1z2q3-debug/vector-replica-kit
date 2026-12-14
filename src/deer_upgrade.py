#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
deer_upgrade.py — 第 59 轮：把《制器尚象》「方法与边界」真正用到鹿项目。

前五轮（v56–v60）把 19 件分体回旋体从拆分→骨架锁死→颗粒度→实体化
切割→六层弧长 UV 一路推上来，但门户里最硬的两条**还没落到鹿项目**：

1. **一型六相 · 材质另立一层**（附·材质谱）：
   「器形只解一次，材质另立一层：单变量原则（只换材质与装饰，
   视角光线写死同一后缀）、锁定项逐条点名（不说『壶型不变』）、
   唯一结构基准（六款线框共用同一张校正版三视图，铭文只许叠加）。
   渲染图证『象』，线框图证『形没漂』，两层分开存。」
   → 本轮六相材质层共用同一份 19 件设计态 verts；逐件 sha256 点名；
   材质谱 SVG 与校正版三视 SVG 分文件存；只换色相与装饰线不碰几何。

2. **案例轨四阶段**（取证→判形→上纹→成器）：
   「每一步的裁决与证据都留在 cases/yuhuchun/docs/」。
   → 本轮出 stages.json，四阶段各自列证据文件、口径、裁决与 sha256。

3. **兑现 NONREVOLVED 里一直标「象层叠加待做」的 4 类**：
   额上水滴/眉眼/腮红/嘴鼻、腹部点斑与臂章、白描边与尖角下颌、
   鹿角弯钩与耳尖叶形。前 3 类做成**参数化贴附相**——锚点由原图
   RGB 阈值在骨架口径下真实量测（不是拍脑袋坐标），落到 (v_arc, θ)
   参数空间贴到曲面外侧，沿用 v60 贴附口径**不回写几何**；
   第 4 类（真实曲率/叶形）如实登记为多段回转体逼近，不伪造精确曲面。

纪律：单变量是机器可证的（逐件 sha256 + 展开比 + 接缝 + 水密 +
锚点 + rows + seg 七项锁定），六相切换不产生任何几何差异；
视角光线写死同一后缀；象层与几何层分开存、不进判据；
程序化色相非 30 卷青花真迹；不并入 130 registry；不宣称审美提升。
"""
from __future__ import annotations

import base64
import hashlib
import json
import math
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d             # noqa: E402
import deer_parts as dp   # noqa: E402
import deer_skeleton as ds  # noqa: E402
import deer_lod as dl     # noqa: E402
import deer_refine as dr  # noqa: E402
import deer_pattern as dpat  # noqa: E402
import shouchi_matte as sm  # noqa: E402

EX = os.path.join(ROOT, "examples/v61")
OUTDIR = os.path.join(ROOT, "docs/deer_upgrade")
CASE = os.path.join(EX, "case.json")
STAGES = os.path.join(EX, "stages.json")
LOCKS = os.path.join(EX, "locks.json")
ANCH = os.path.join(EX, "xiang_anchors.json")
MAN = os.path.join(EX, "manifest.json")
MATSVG = os.path.join(OUTDIR, "materials.svg")
TRISVG = os.path.join(OUTDIR, "triview.svg")
PAGE = os.path.join(ROOT, "docs/deer_upgrade.html")
V60 = os.path.join(ROOT, "examples/v60/case.json")
V59 = os.path.join(ROOT, "examples/v59/case.json")
SKEL = os.path.join(ROOT, "examples/v57/skeleton.json")
FRONT = os.path.join(ROOT, "examples/v56/view_front.jpg")

# ---- 六相材质（程序化色层，只换材质与装饰；视角光线写死同一后缀） ----
SIX_PHASES = [
    {"id": "P0", "name": "素白瓷", "body": "#f2efe6", "ink": "#8d8a80",
     "cut": "#b07a45", "xiang": "#b9b4a6", "orn": "素坯，仅轮廓线",
     "crackle": 0, "speck": 0},
    {"id": "P1", "name": "青花", "body": "#f4f1e8", "ink": "#1f4f8f",
     "cut": "#3b6ea8", "xiang": "#1f4f8f", "orn": "六层弧长 UV 纹带",
     "crackle": 0, "speck": 0},
    {"id": "P2", "name": "釉里红", "body": "#f6f0e8", "ink": "#a4382c",
     "cut": "#c26a4a", "xiang": "#a4382c", "orn": "红料主纹＋淡描边",
     "crackle": 0, "speck": 0},
    {"id": "P3", "name": "汝窑开片", "body": "#dfe7df", "ink": "#6f8579",
     "cut": "#9aaf9f", "xiang": "#7d9387", "orn": "程序化开片网＋蟹爪纹",
     "crackle": 1, "speck": 0},
    {"id": "P4", "name": "描金", "body": "#26262a", "ink": "#d8b25e",
     "cut": "#e0c079", "xiang": "#d8b25e", "orn": "金线回纹＋点金",
     "crackle": 0, "speck": 1},
    {"id": "P5", "name": "几何彩陶", "body": "#e8d3b4", "ink": "#9c4b32",
     "cut": "#6f7a52", "xiang": "#9c4b32", "orn": "三角折线＋圆点带",
     "crackle": 1, "speck": 1},
]
VIEW_SUFFIX = "yaw0.35_pitch0.12_light_fixed"   # 单变量：视角光线写死

# 象层搜索窗：相对窗（按该件 bbox_px 归一）+ 通道自适应。
# B144：首版用拍脑袋的绝对坐标与固定通道，嘴鼻窗落在纯白区、
# 腹部点斑窗用 blue 而实际是深色象层 → 两处「0 命中」是尺子错，
# 不是「原图没有象层」。改为数据驱动：三通道在相对窗内比命中数，
# 语义 hint 命中 ≥8 就用 hint（防邻件色块串窗带偏锚点），
# 不足 8 才取三通道最多者兜底；逐窗落 channel_hits 可复算。
XIANG_WINDOWS = [
    {"key": "head", "kind": "额上蓝色水滴", "rel": [0.32, 0.00, 0.68, 0.30],
     "hint": "blue", "n": 1},
    {"key": "head", "kind": "眉眼", "rel": [0.12, 0.24, 0.88, 0.56],
     "hint": "dark", "n": 2},
    {"key": "head", "kind": "腮红", "rel": [0.04, 0.34, 0.96, 0.72],
     "hint": "pink", "n": 2},
    {"key": "head", "kind": "嘴鼻", "rel": [0.28, 0.52, 0.72, 0.92],
     "hint": "dark", "n": 1},
    {"key": "body", "kind": "腹部点斑与泪滴", "rel": [0.10, 0.20, 0.90, 0.88],
     "hint": "dark", "n": 7},
    {"key": "arm_L", "kind": "臂上圆形臂章", "rel": [0.05, 0.20, 0.95, 0.80],
     "hint": "blue", "n": 1},
]

LOCK_FIELDS = ["sha256_verts", "unwrap_ratio", "seam_ratio",
               "watertight", "center", "rows_design", "seg"]

READING = ("前五轮把 19 件分体回旋体从拆分、骨架锁死、颗粒度、实体化切割"
           "推到六层弧长 UV，但门户里最硬的两条还没落到鹿项目："
           "一型六相的单变量原则（只换材质与装饰、视角光线写死、"
           "锁定项逐条点名、渲染图证象线框图证形没漂两层分开存），"
           "以及案例轨的四阶段证据链。本轮把这两条接上，"
           "同时兑现 NONREVOLVED 里一直标「象层叠加待做」的前三类："
           "锚点由原图 RGB 阈值在骨架口径下真实量测，"
           "落到 (v_arc, θ) 参数空间贴附而不回写几何；"
           "第四类真实曲率/叶形如实登记为多段回转体逼近，不伪造。")


def sha_file(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def measure_anchors(sk: dict) -> dict:
    """象层锚点：原图 RGB 阈值在骨架口径 616×1014 下真实量测。"""
    with Image.open(FRONT) as _im:
        im = _im.convert("RGB").resize((616, 1014), Image.LANCZOS)
    a = np.asarray(im, dtype=np.int16)
    R, G, B = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    masks = {
        "blue": (B > R + 28) & (B > G + 12) & (B > 105),
        "dark": (R < 95) & (G < 95) & (B < 110),
        "pink": (R > G + 22) & (R > B + 14) & (R > 135),
    }
    parts = {p["key"]: p for p in sk["parts"]}
    out = []
    for w in XIANG_WINDOWS:
        p0 = parts[w["key"]]
        bx0, by0, bx1, by1 = p0["bbox_px"]
        r = w["rel"]
        x0 = int(bx0 + (bx1 - bx0) * r[0]); x1 = int(bx0 + (bx1 - bx0) * r[2])
        y0 = int(by0 + (by1 - by0) * r[1]); y1 = int(by0 + (by1 - by0) * r[3])
        # 语义通道优先，量测兜底（B144 收敛）
        chits = {k: int(v[y0:y1, x0:x1].sum()) for k, v in masks.items()}
        if chits[w["hint"]] >= 8:
            chan, adaptive = w["hint"], False
        else:
            cand = max(chits, key=lambda k: chits[k])
            chan, adaptive = (cand, True) if chits[cand] >= 8 else (None, True)
        m = (masks[chan][y0:y1, x0:x1] if chan else
             np.zeros((y1 - y0, x1 - x0), bool))
        yy, xx = np.nonzero(m)
        xp, yp = (xx + x0), (yy + y0)
        # 网格质心聚类：按 n 目标把窗内命中点按 x 分箱取质心
        bins = np.linspace(x0, x1, w["n"] + 1)
        centers = []
        for k in range(w["n"]):
            sel = (xp >= bins[k]) & (xp < bins[k + 1])
            if sel.any():
                centers.append([round(float(xp[sel].mean()), 1),
                                round(float(yp[sel].mean()), 1),
                                int(sel.sum())])
        # 量测不到就如实登记 0 命中，不伪造坐标
        p = p0
        cx, cy = p["center_px"]
        py0, py1 = p["profile_y_px"]
        half = p["half_w_px"]
        anchors = []
        for cxp, cyp, hits in centers:
            v = float(np.clip((cyp - py0) / max(py1 - py0, 1e-6), 0, 1))
            sn = float(np.clip((cxp - cx) / max(half, 1e-6), -0.98, 0.98))
            anchors.append({"px": [cxp, cyp], "hits": hits,
                            "v_arc": round(v, 4),
                            "theta_deg": round(math.degrees(math.asin(sn)), 2),
                            "rule": "y→v_arc 线性归一；asin((x−cx)/half_w)→正面半圈 θ"})
        out.append({**w, "box_abs_px": [x0, y0, x1, y1],
                    "channel_hits": chits, "channel_selected": chan,
                    "channel_hint_was": w["hint"],
                    "channel_adaptive_used": adaptive,
                    "measured_pixels": int(m.sum()),
                    "centers_found": len(centers), "anchors": anchors,
                    "source": "view_front.jpg resize→(616,1014)，RGB 阈值分色",
                    "note": "相对窗按该件 bbox_px 归一；语义 hint 命中 ≥8 "
                            "优先、不足才取三通道最多者兜底；"
                            "粗量测读数非逐点实测复原；"
                            "命中为 0 时该窗不产贴附相"})
    return {"kind": "xiang_anchor_measurements",
            "image": "examples/v56/view_front.jpg",
            "caliber": "骨架口径 616×1014（measurements.json 同口径）",
            "thresholds": {"blue": "B>R+28 & B>G+12 & B>105",
                           "dark": "R,G<95 & B<110",
                           "pink": "R>G+22 & R>B+14 & R>135"},
            "windows": out,
            "total_anchors": sum(len(x["anchors"]) for x in out),
            "total_pixels": sum(x["measured_pixels"] for x in out),
            "not_geometric": dp.NONREVOLVED[3]}


def xiang_edges(c: dict, plan: dict, anchors: dict) -> dict:
    """象层贴附相：锚点 → (v_arc,θ) 小环/点簇，贴曲面外侧不回写几何。"""
    bykey = {p["key"]: p for p in c["parts"]}
    plby = {x["key"]: x for x in plan["parts"]}
    out = {}
    for w in anchors["windows"]:
        p = bykey[w["key"]]
        pl = plby[w["key"]]
        V = np.array(p["v_design"], float).reshape(p["rows_design"],
                                                   p["seg"], 3)
        # 骨架锚点 → 世界中心（与 deer_parts.world_transform 同口径）
        skp = next(x for x in json.load(open(SKEL, encoding="utf-8"))
                   ["parts"] if x["key"] == w["key"])
        cxp, cyp = skp["center_px"]
        center_w = np.array([(cxp - dp.CX) * dp.PX2W,
                             (500 - cyp) * dp.PX2W, 0.0], float)
        e = []
        for an in w["anchors"]:
            u = (math.radians(an["theta_deg"]) / (2 * math.pi)) % 1.0
            v = an["v_arc"]
            rad = min(0.020, 0.32 / max(p["rows_design"] - 1, 1))
            ring = []
            for k in range(16):
                ph = 2 * math.pi * k / 16
                ring.append(dpat.surf(V, center_w, pl["v_arc"],
                                     u + rad * math.cos(ph),
                                     min(1.0, max(0.0, v + rad * 4 *
                                                  math.sin(ph)))))
            e += [[ring[k], ring[(k + 1) % 16]] for k in range(16)]
        out[w["key"]] = out.get(w["key"], []) + e
    return out


def build_locks(c: dict, plan: dict) -> dict:
    """锁定项逐条点名：不说「形没漂」，逐件列 7 项可复算值。"""
    v59 = json.load(open(V59, encoding="utf-8"))
    rows = []
    for p, q in zip(c["parts"], v59["parts"]):
        rows.append({
            "key": p["key"],
            "sha256_verts": hashlib.sha256(np.array(
                p["v_design"], float).tobytes()).hexdigest(),
            "unwrap_ratio": q["unwrap_ratio_design"],
            "seam_ratio": p["seam_design"]["seam_ratio"],
            "watertight": q["watertight"]["watertight"],
            "center": q["center"],
            "rows_design": p["rows_design"], "seg": p["seg"],
            "sha256_matches_v59": hashlib.sha256(np.array(
                p["v_design"], float).tobytes()).hexdigest() ==
            hashlib.sha256(np.array(q["v_design"], float).tobytes()).hexdigest(),
        })
    return {"kind": "single_variable_locks",
            "principle": "锁定项逐条点名（不说『壶型不变』）；"
                         "六相只换材质与装饰，视角光线写死同一后缀",
            "view_suffix": VIEW_SUFFIX,
            "fields": LOCK_FIELDS, "parts": rows,
            "declared_invariant": "六相切换前后 locks 集合完全相同",
            "all_match_v59": all(x["sha256_matches_v59"] for x in rows)}


def build_stages() -> dict:
    """案例轨四阶段：每步列证据、口径、裁决与 sha256。"""
    ev = [
        ("取证", "原图三视 RGB 阈值分白/蓝主体，逐 5px 行半宽；"
         "象层分色量测", ["examples/v56/measurements.json",
                        "examples/v57/skeleton.json#row_width_front",
                        "examples/v61/xiang_anchors.json"],
         "粗量测读数为口径非逐点实测复原；命中 0 的窗不产贴附相"),
        ("判形", "19 件骨架固定锚点 + 局部窗行半宽修剪 + "
         "曲率加权非均匀剖面", ["examples/v57/skeleton.json",
                              "examples/v59/refine_plan.json",
                              "examples/v59/case.json"],
         "剖面 30→60 行单调细化；曲率 MAE ≤ 均匀，4 件如实退回均匀加行"),
        ("上纹", "六层叙事按弧长 UV 绕整圈；单元数整除 seg；"
         "近方格子与回纹上颈判据", ["examples/v60/pattern_plan.json",
                                  "examples/v60/case.json",
                                  "docs/deer_pattern/scroll.svg"],
         "3264 单元 / 17860 线段贴附曲面外侧，不回写几何"),
        ("成器", "实体化切割 + 端盖闭合 + 一型六相材质层 + "
         "单变量锁定项", ["examples/v61/case.json",
                        "examples/v61/locks.json",
                        "docs/deer_upgrade/materials.svg",
                        "docs/deer_upgrade/triview.svg"],
         "渲染象层与线框形层分开存；19/19 水密、接缝 1.0000"),
    ]
    out = []
    for i, (name, rule, files, verdict) in enumerate(ev, 1):
        sig = {}
        for f in files:
            p = os.path.join(ROOT, f.split("#")[0])
            if os.path.isfile(p):
                sig[f] = sha_file(p)
        out.append({"stage": i, "name": name, "rule": rule,
                    "evidence": files, "sha256": sig, "verdict": verdict})
    return {"kind": "case_track_four_stages",
            "source": "《制器尚象》案例轨：取证、判形、上纹、成器，"
                      "每一步的裁决与证据都留在工程目录",
            "stages": out, "stage_count": 4}


def materials_svg() -> str:
    """渲染象层：六相程序化材质谱（与线框形层分文件存）。"""
    W, H = 3 * 300, 2 * 250
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<svg xmlns="http://www.w3.org/2000/svg" '
           'viewBox="0 0 %d %d" width="%d" height="%d">' % (W, H, W, H),
           '<rect width="%d" height="%d" fill="#ffffff"/>' % (W, H),
           '<text x="12" y="20" font-size="13" fill="#22262c" '
           'font-family="sans-serif">一型六相 · 同一套 19 件设计态 verts</text>']
    for i, ph in enumerate(SIX_PHASES):
        gx, gy = (i % 3) * 300, (i // 3) * 250 + 28
        out.append('<rect x="%d" y="%d" width="296" height="218" '
                   'fill="%s" stroke="#e3e6e0"/>' % (gx, gy, ph["body"]))
        # 器形示意（同一条轮廓，六相完全相同 → 证「一型」）
        prof = [(0.0, .16), (.08, .22), (.18, .28), (.30, .33),
                (.45, .34), (.60, .30), (.74, .22), (.86, .14), (1., .12)]
        pts = []
        for v, r in prof:
            pts.append((gx + 148 - r * 190, gy + 18 + v * 178))
        for v, r in reversed(prof):
            pts.append((gx + 148 + r * 190, gy + 18 + v * 178))
        out.append('<polygon fill="none" stroke="%s" stroke-width="1.6" '
                   'points="%s"/>' % (ph["ink"],
                                      " ".join("%.1f,%.1f" % q for q in pts)))
        # 六层带（同一 v_arc 分区，只换色）
        for a, b in ((.075, .20), (.32, .74), (.87, 1.0)):
            y0, y1 = gy + 18 + a * 178, gy + 18 + b * 178
            out.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" '
                       'stroke="%s" stroke-width="1" opacity=".55"/>'
                       % (gx + 6, y0, gx + 290, y0, ph["ink"]))
            for k in range(8):
                x = gx + 10 + k * 35
                out.append('<circle cx="%d" cy="%.1f" r="3" fill="none" '
                           'stroke="%s" stroke-width=".9" opacity=".7"/>'
                           % (x, (y0 + y1) / 2, ph["ink"]))
        # 开片网 / 点金：程序化装饰，只在象层
        if ph["crackle"]:
            for k in range(7):
                x = gx + 20 + k * 38
                out.append('<polyline fill="none" stroke="%s" '
                           'stroke-width=".7" opacity=".42" '
                           'points="%d,%d %d,%d %d,%d"/>'
                           % (ph["ink"], x, gy + 20, x + 14, gy + 100,
                              x - 8, gy + 200))
        if ph["speck"]:
            for k in range(18):
                x = gx + 14 + (k * 47) % 270
                y = gy + 24 + (k * 71) % 180
                out.append('<circle cx="%d" cy="%d" r="1.7" fill="%s" '
                           'opacity=".8"/>' % (x, y, ph["ink"]))
        out.append('<text x="%d" y="%d" font-size="12" fill="%s" '
                   'font-family="sans-serif">%s · %s</text>'
                   % (gx + 8, gy + 212, ph["ink"],
                      sm.esc(ph["id"]), sm.esc(ph["name"])))
        out.append('<text x="%d" y="%d" font-size="9" fill="%s" '
                   'font-family="sans-serif">%s</text>'
                   % (gx + 8, gy + 228, ph["ink"], sm.esc(ph["orn"])))
    out.append("</svg>")
    s = "\n".join(out)
    with open(MATSVG, "w", encoding="utf-8") as f:
        f.write(s)
    return s


def triview_svg(c: dict) -> str:
    """唯一结构基准：六款线框共用同一张校正版三视。"""
    W, Hh = 3 * 360, 620
    edges, views = [], {"front": [], "side": [], "top": []}
    for p in c["parts"]:
        V = np.array(p["v_design"], float).reshape(p["rows_design"],
                                                   p["seg"], 3)
        e = dl.part_triview(V)
        edges.append(e)
        for k in views:
            views[k] += e[k]
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<svg xmlns="http://www.w3.org/2000/svg" '
           'viewBox="0 0 %d %d" width="%d" height="%d">' % (W, Hh, W, Hh),
           '<rect width="%d" height="%d" fill="#ffffff"/>' % (W, Hh),
           '<text x="10" y="20" font-size="12" fill="#3b6ea8" '
           'font-family="sans-serif">唯一结构基准 · 六相共用同一张校正版三视'
           '（形没漂，与材质层分开存）</text>']
    labels = {"front": "正视（x, −y）", "side": "侧视（z, −y）",
              "top": "俯视（x, z）"}
    for i, k in enumerate(("front", "side", "top")):
        gx = i * 360
        out.append('<rect x="%d" y="30" width="359" height="%d" '
                   'fill="none" stroke="#e3e6e0"/>' % (gx, Hh - 30))
        out.append('<text x="%d" y="46" font-size="11" fill="#6b7280" '
                   'font-family="sans-serif">%s</text>' % (gx + 10, labels[k]))
        sc, ox, oy = dp.fit(views[k], 360, Hh - 30, 14)
        for e, p in zip(edges, c["parts"]):
            out.append('<g transform="translate(%d,30)">%s</g>'
                       % (gx, dl.seg_svg(e[k], sc, ox, oy,
                                         p["color"], .72, .40)))
    out.append("</svg>")
    s = "\n".join(out)
    with open(TRISVG, "w", encoding="utf-8") as f:
        f.write(s)
    return s


CSS = dp.CSS + """
.legend{font-size:11px;color:var(--sub);margin:6px 0}
"""

TPL = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>设计升级 · 一型六相与象层兑现 ｜ vector-replica-kit</title>
<style>__CSS__</style></head><body><div class="wrap">
<header><h1>鹿项目设计升级（第 59 轮）</h1>
<div class="sub">把《制器尚象》「方法与边界」真正用到 19 件设计态：
一型六相单变量、锁定项逐条点名、四阶段证据链、
象层锚点真实量测后贴附不回写几何 ｜ 单文件零外链</div>
<nav><a href="index.html">门户</a><a href="deer_pattern.html">上一轮上器</a>
<a href="deer_refine.html">细化设计</a><a href="gates.html">校核仪表盘</a>
<a href="decision_report.html">决策汇报</a></nav>
<div class="stats">
<div class="stat"><b>6</b> 相材质</div>
<div class="stat"><b>19</b> 件锁定</div>
<div class="stat"><b>7</b> 项逐件点名</div>
<div class="stat"><b>4</b> 阶段证据</div>
<div class="stat"><b>__ANCH__</b> 象层锚点</div>
<div class="stat"><b>__XIANG__</b> 贴附线段</div></div>
<div class="reading"><b>升级口径</b>：__READING__</div></header>

<div class="card"><h2>① 一型六相 · 材质谱（渲染象层，与形层分文件存）</h2>
<img class="xiang" src="data:image/svg+xml;base64,__MATS__" alt="六相材质谱">
<div class="legend">六相共用同一条器形轮廓与同一套 19 件 verts；
只换材质色相与装饰线，视角光线写死后缀 <code>__SUFFIX__</code>。
<a href="deer_upgrade/materials.svg">独立 SVG</a></div></div>

<div class="card"><h2>② 三维立体模型（四档 × 六相可切 · M 键换相）</h2>
<div class="bar">__BTNS__
<button id="red">红线</button><button id="spin">自转</button></div>
<div class="bar"><b>档：</b>
<button id="d0" class="on">0 素器</button><button id="d1">1 六层纹饰</button>
<button id="d2">2 纹饰＋切割</button><button id="d3">3 象层全开</button></div>
<div class="bar"><b>相：</b>__PHASES__
<span id="phname" style="font-size:11px;color:var(--sub)"></span></div>
<div id="stage"><canvas id="gl"></canvas></div>
<div class="sub">四档与六相都只换<b>色相与贴附层</b>；几何取自同一份
设计态 verts，逐件 sha256 在 <a href="../../examples/v61/locks.json">
锁定项台账</a> 可复算，六相切换不产生任何几何差异。</div></div>

<div class="card"><h2>③ 唯一结构基准 · 校正版三视（线框形层）</h2>
<img class="xiang" src="data:image/svg+xml;base64,__TRI__" alt="校正版三视">
<div class="legend"><a href="deer_upgrade/triview.svg">独立 SVG</a> ·
六款线框共用这一张；渲染图证「象」，线框图证「形没漂」。</div></div>

<div class="card"><h2>④ 锁定项逐条点名（不说「壶型不变」）</h2>
<table><tr><th>部件</th><th>sha256_verts（前 16） · 展开比</th>
<th>接缝 · 水密 · 行 × 列 · 中心</th></tr>__LOCKS__</table>
<div class="sub"><a href="../../examples/v61/stages.json">四阶段证据链</a> ·
<a href="../../examples/v61/xiang_anchors.json">象层锚点量测</a> ·
<a href="../../examples/v61/locks.json">完整锁定项</a></div></div>

<div class="card"><h2>⑤ 四阶段工程台账（案例轨口径）</h2>
<table><tr><th>阶段</th><th>口径与裁决</th><th>证据 / sha256</th></tr>__STAGES__</table>
<div class="note"><b>如实边界</b>：__NONREV__
<br>象层锚点是 RGB 阈值粗量测读数，非逐点实测复原；
命中 0 的窗不产贴附相，如实登记；
程序化色相非 30 卷青花真迹；贴附外扩是视觉近似；
象层与几何层分开存、不进展开比/接缝比/水密判据；
不并入 130 registry，既有成果逐字节未动，不宣称审美提升。</div></div>
<footer>vector-replica-kit · MIT · 第 59 轮 · 设计升级</footer></div>
<script>__THREE__</script>
<script>
const M=__MODEL__;
const S={yaw:.35,pitch:.12,radius:1900,red:false,spin:false,doc:0,phase:0};
let renderer,scene,camera,objs=[];
const COL={bone:0x22262c,red:0xd12f2a,iso:0x3b6ea8};
function hex(s){return parseInt(s.slice(1),16)}
function flat(ps){const o=[];ps.forEach(function(p){
 o.push(p[0][0],p[0][1],p[0][2],p[1][0],p[1][1],p[1][2])});return o}
function lineObj(ps,col,op){const gg=new THREE.BufferGeometry();
 gg.setAttribute('position',new THREE.Float32BufferAttribute(flat(ps),3));
 return new THREE.LineSegments(gg,new THREE.LineBasicMaterial(
  {color:col,transparent:true,opacity:op,depthTest:false}));}
function clear3d(){objs.forEach(function(o){scene.remove(o);
 o.geometry.dispose();o.material.dispose();});objs=[];}
function draw(){clear3d();const ph=M.phases[S.phase];
 const ink=hex(ph.ink),cut=hex(ph.cut),xi=hex(ph.xiang);
 M.parts.forEach(function(p){if(!p.on)return;
  objs.push(lineObj(p.lat,S.red?COL.red:ink,.9));
  objs.push(lineObj(p.grid,ink,.50));
  if(S.doc>=1)objs.push(lineObj(p.pattern,ink,.85));
  if(S.doc>=2){objs.push(lineObj(p.iso,cut,.9));
   objs.push(lineObj(p.patch,cut,.7));}
  if(S.doc>=3&&p.xiang.length)objs.push(lineObj(p.xiang,xi,.95));
 });objs.forEach(function(o){scene.add(o);});}
function init(){const cv=document.getElementById('gl');
 renderer=new THREE.WebGLRenderer({canvas:cv,antialias:true,alpha:true});
 renderer.setPixelRatio(Math.min(devicePixelRatio,2));
 scene=new THREE.Scene();camera=new THREE.PerspectiveCamera(38,1,.1,30000);
 const st=document.getElementById('stage');
 function rz(){renderer.setSize(st.clientWidth,st.clientHeight,false);
  camera.aspect=st.clientWidth/st.clientHeight;camera.updateProjectionMatrix();}
 rz();addEventListener('resize',rz);
 function nm(){document.getElementById('phname').textContent=
  '当前：'+M.phases[S.phase].name+' · '+M.phases[S.phase].orn;}
 nm();draw();
 let drag=false,lx=0,ly=0;
 cv.addEventListener('pointerdown',function(e){drag=true;lx=e.clientX;ly=e.clientY;
  cv.setPointerCapture(e.pointerId);});
 cv.addEventListener('pointerup',function(){drag=false;});
 cv.addEventListener('pointermove',function(e){if(!drag)return;
  S.yaw+=(e.clientX-lx)*.008;S.pitch+=(e.clientY-ly)*.006;
  S.pitch=Math.max(-1.2,Math.min(1.2,S.pitch));lx=e.clientX;ly=e.clientY;});
 cv.addEventListener('wheel',function(e){e.preventDefault();
  S.radius=Math.max(900,Math.min(6000,S.radius+e.deltaY));},{passive:false});
 M.groups.forEach(function(g,k){document.getElementById('g'+k).onclick=function(){
  const on=!this.classList.contains('on');this.classList.toggle('on',on);
  M.parts.forEach(function(p){if(p.group===g)p.on=on;});draw();};});
 [['d0',0],['d1',1],['d2',2],['d3',3]].forEach(function(q){
  document.getElementById(q[0]).onclick=function(){S.doc=q[1];
   ['d0','d1','d2','d3'].forEach(function(x){
    document.getElementById(x).classList.remove('on');});
   this.classList.add('on');draw();};});
 M.phases.forEach(function(ph,k){document.getElementById('m'+k).onclick=function(){
  S.phase=k;M.phases.forEach(function(_,j){
   document.getElementById('m'+j).classList.remove('on');});
  this.classList.add('on');nm();draw();};});
 document.getElementById('red').onclick=function(){S.red=!S.red;
  this.classList.toggle('on',S.red);draw();};
 document.getElementById('spin').onclick=function(){S.spin=!S.spin;
  this.classList.toggle('on',S.spin);};
 window.addEventListener('keydown',function(e){
  if(e.key.toLowerCase()==='m'){
   S.phase=(S.phase+1)%M.phases.length;
   document.getElementById('m'+S.phase).click();}});
 function loop(){requestAnimationFrame(loop);if(S.spin)S.yaw+=.006;
  camera.position.set(Math.sin(S.yaw)*S.radius*Math.cos(S.pitch),
   Math.sin(S.pitch)*S.radius,Math.cos(S.yaw)*S.radius*Math.cos(S.pitch));
  camera.lookAt(0,0,0);renderer.render(scene,camera);}
 loop();}
init();
</script></body></html>"""


def build_page(case, anchors, locks, stages, svgs):
    mat, tri = svgs
    model = {"groups": case["groups"], "phases": SIX_PHASES,
             "parts": []}
    for p in case["parts"]:
        V = np.array(p["v_design"], float).reshape(p["rows_design"],
                                                   p["seg"], 3)
        model["parts"].append({
            "key": p["key"], "group": p["group"], "color": p["color"],
            "on": True, "lat": dr.lattice_edges(V, 1),
            "grid": dr.lattice_edges(V, 2),
            "pattern": p["pattern_edges"],
            "iso": p["iso"], "patch": p["patch"],
            "xiang": case["xiang_edges"].get(p["key"], [])})
    btns = "".join('<button id="g%d" class="on">%s</button>'
                   % (k, sm.esc(g)) for k, g in enumerate(case["groups"]))
    phases = "".join('<button id="m%d" class="%s">%s</button>'
                     % (k, "on" if k == 0 else "", sm.esc(x["name"]))
                     for k, x in enumerate(SIX_PHASES))
    lrow = "".join(
        '<tr><td>%s</td><td><code>%s</code> · %.4f</td>'
        '<td>%.2f · %s · %d×%d · %s</td></tr>'
        % (sm.esc(x["key"]), x["sha256_verts"][:16], x["unwrap_ratio"],
           x["seam_ratio"], "是" if x["watertight"] else "否",
           x["rows_design"], x["seg"],
           "/".join(str(round(v, 1)) for v in x["center"][:2]))
        for x in locks["parts"])
    srow = "".join(
        '<tr><td>%d %s</td><td>%s<br><b>裁决</b>：%s</td>'
        '<td>%s<br>%d 份 sha256</td></tr>'
        % (x["stage"], sm.esc(x["name"]), sm.esc(x["rule"]),
           sm.esc(x["verdict"]),
           "<br>".join(sm.esc(q) for q in x["evidence"]),
           len(x["sha256"]))
        for x in stages["stages"])
    with open(os.path.join(ROOT, "third_party/zhiqi_vendor/three.min.js"),
              encoding="utf-8") as f:
        three = f.read()
    h = (TPL.replace("__CSS__", CSS).replace("__THREE__", three)
         .replace("__MODEL__", json.dumps(model, ensure_ascii=False))
         .replace("__BTNS__", btns).replace("__PHASES__", phases)
         .replace("__MATS__", base64.b64encode(mat.encode()).decode())
         .replace("__TRI__", base64.b64encode(tri.encode()).decode())
         .replace("__ANCH__", str(anchors["total_anchors"]))
         .replace("__XIANG__", str(case["totals"]["xiang_segments"]))
         .replace("__SUFFIX__", VIEW_SUFFIX)
         .replace("__READING__", sm.esc(READING))
         .replace("__LOCKS__", lrow).replace("__STAGES__", srow)
         .replace("__NONREV__", " ".join(sm.esc(x) for x in dp.NONREVOLVED)))
    off = wire3d.offline_check(h)
    if not off.get("ok"):
        raise SystemExit("deer_upgrade.html 零外链校核失败: %s" % off)
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(h)
    return h


def run():
    os.makedirs(EX, exist_ok=True)
    os.makedirs(OUTDIR, exist_ok=True)
    sk = json.load(open(SKEL, encoding="utf-8"))
    src = json.load(open(V60, encoding="utf-8"))
    plan = json.load(open(os.path.join(ROOT,
                     "examples/v60/pattern_plan.json"), encoding="utf-8"))
    anchors = measure_anchors(sk)
    with open(ANCH, "w", encoding="utf-8") as f:
        json.dump(anchors, f, ensure_ascii=False, indent=2)
    xe = xiang_edges(src, plan, anchors)
    case = {
        "version": "6.1", "kind": "design_upgrade_six_phases",
        "source_case": "examples/v60/case.json（设计态 verts 逐点一致）",
        "part_count": src["part_count"], "groups": src["groups"],
        "parts": src["parts"], "phases": SIX_PHASES,
        "view_suffix": VIEW_SUFFIX,
        "xiang_edges": xe,
        "totals": {
            "design_vertices": src["totals"]["design_vertices"],
            "phases": len(SIX_PHASES),
            "xiang_anchors": anchors["total_anchors"],
            "xiang_segments": sum(len(v) for v in xe.values()),
            "xiang_pixels_measured": anchors["total_pixels"],
        },
        "declaration": "六相材质层只换色相与装饰、视角光线写死同一后缀；"
                       "几何取自同一份设计态 verts，逐件 sha256 锁定；"
                       "象层锚点由 RGB 阈值粗量测后贴附，不回写几何；"
                       "渲染象层与线框形层分文件存；"
                       "不并入 130 registry",
    }
    with open(CASE, "w", encoding="utf-8") as f:
        json.dump(case, f, ensure_ascii=False, indent=2)
    locks = build_locks(case, plan)
    with open(LOCKS, "w", encoding="utf-8") as f:
        json.dump(locks, f, ensure_ascii=False, indent=2)
    # stages 需在 products 落盘后生成才含完整 sha256
    svgs = (materials_svg(), triview_svg(case))
    h = build_page(case, anchors, locks,
                   {"stages": []}, svgs)
    stages = build_stages()
    with open(STAGES, "w", encoding="utf-8") as f:
        json.dump(stages, f, ensure_ascii=False, indent=2)
    h = build_page(case, anchors, locks, stages, svgs)
    man = {
        "version": "6.1", "kind": "design_upgrade_six_phases",
        "track": "第 59 轮 · 鹿项目设计升级（一型六相 + 象层兑现 + 四阶段）",
        "reading": READING,
        "phases": [x["name"] for x in SIX_PHASES],
        "view_suffix": VIEW_SUFFIX,
        "anchors": {"path": "examples/v61/xiang_anchors.json",
                    "total": anchors["total_anchors"],
                    "pixels": anchors["total_pixels"],
                    "sha256": sha_file(ANCH)},
        "locks": {"path": "examples/v61/locks.json",
                  "fields": LOCK_FIELDS, "parts": len(locks["parts"]),
                  "all_match_v59": locks["all_match_v59"],
                  "sha256": sha_file(LOCKS)},
        "stages": {"path": "examples/v61/stages.json",
                   "count": stages["stage_count"],
                   "evidence_sha256": sum(len(x["sha256"])
                                          for x in stages["stages"])},
        "case": {"path": "examples/v61/case.json",
                 "parts": case["part_count"], "totals": case["totals"],
                 "sha256": sha_file(CASE)},
        "products": {
            "page": {"path": "docs/deer_upgrade.html",
                     "bytes": len(h.encode()),
                     "offline": wire3d.offline_check(h)},
            **{k: {"path": "docs/deer_upgrade/%s.svg" % k,
                   "bytes": os.path.getsize(os.path.join(OUTDIR, k + ".svg"))}
               for k in ("materials", "triview")},
        },
        "non_revolved_features": dp.NONREVOLVED,
        "registry_130_untouched": True,
        "declaration": case["declaration"] + "；程序化色相非 30 卷真迹；"
                       "粗量测非逐点实测复原；不宣称审美提升",
    }
    with open(MAN, "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    return man


if __name__ == "__main__":
    r = run()
    t = r["case"]["totals"]
    print("设计升级：6 相 / 19 件 / 7 项逐件锁定（全匹配 v59 %s）/ "
          "4 阶段 %d 份证据 sha / 象层锚点 %d（量测 %d px）/ "
          "贴附 %d 线段 / 页 %.2f MB / 零外链 %s"
          % (r["locks"]["all_match_v59"], r["stages"]["evidence_sha256"],
             t["xiang_anchors"], t["xiang_pixels_measured"],
             t["xiang_segments"],
             r["products"]["page"]["bytes"] / 1048576,
             r["products"]["page"]["offline"]["ok"]))
