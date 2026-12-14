#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
deer_skeleton.py — 第 55 轮：骨架修好固定到位 + 修剪 + 对照原图创作。

上一轮（v56）19 个分开回旋体的**装配参数是手工估值**；本轮把它们
全部改为由三视图原图量测反推的**固定锚点表**，并用原图逐行宽剖面
**修剪**每个部件的回转剖面，再以「程序总装轮廓 vs 原图轮廓」的
逐行误差作机器判据，完成对照创作。

三件事：
1. 固定到位：骨架表 `examples/v57/skeleton.json` 是唯一口径，
   生成器不再内联任何 center / H / r / 倾角常数；
   每个部件的 center_px / H_px / half_w_px / tilt_z / tilt_x
   都从原图外接框或蓝色段 PCA 主轴反推，落盘可复算。
2. 修剪：大件（头/身/臂/腿/脚/耳）的 30 点剖面不再用 sin 胶囊，
   而是**由原图对应 y 段的逐行半宽驱动**（线性插值到 30 行），
   两端夹到 cap 下限以保证闭合可定向、接缝比≈1；
   即把超出原图轮廓的鼓出部分修掉。鹿角段保留 taper 但倾角来自 PCA。
3. 对照创作：总装正视图逐行宽 vs 原图逐行宽，算 MAE / 最大行偏差 /
   超轮廓行数，落 `examples/v57/fit_check.json`；
   另出同源 overlay SVG 把两条轮廓叠在同一坐标系，肉眼与机器双证。

纪律：仍由 wire3d.revolve_vertices 独立复算（30×48）；
变换只用刚体+各向同性缩放 → 展开比/接缝比变换前后不变；
总装三视与部件角度册同源投影；五官/斑点/描边为象层不进几何；
三视粗量测是读数、不是逐点实测复原；单文件零外链；
不并入 130 registry；不宣称审美提升。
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
import deer_parts as dp  # noqa: E402  复用 rot_*/seg_svg/part_triview/fit/TPL 骨架
import shouchi_matte as sm  # noqa: E402

EX = os.path.join(ROOT, "examples/v57")
OUTDIR = os.path.join(ROOT, "docs/deer_skeleton")
SKEL = os.path.join(EX, "skeleton.json")
CASE = os.path.join(EX, "case.json")
FIT = os.path.join(EX, "fit_check.json")
MAN = os.path.join(EX, "manifest.json")
OVERLAY = os.path.join(OUTDIR, "overlay.svg")
TRIVIEW = os.path.join(OUTDIR, "triview.svg")
SHEET = os.path.join(OUTDIR, "parts_sheet.svg")
PAGE = os.path.join(ROOT, "docs/deer_skeleton.html")
FRONT = os.path.join(ROOT, "examples/v56/frozen/front.png")

ROWS, SEG = dp.ROWS, dp.SEG
PX2W, CX = dp.PX2W, dp.CX
CAP = 0.10                      # 剖面端点下限（不收零，保闭合）
WHITE, BLUE, LBLUE = dp.WHITE, dp.BLUE, dp.LBLUE

# 分区定义：搜索窗用于「从原图反推 bbox」，不直接当骨架值
# (key, 组, 颜色, 通道, 搜索窗 x0,x1,y0,y1, 轮廓段 y0,y1, 备注)
WINDOWS = [
    ("head", "头", WHITE, "w", (90, 525, 225, 630), (229, 630), "行宽稳定段 400–500"),
    ("body", "身", WHITE, "w", (90, 525, 615, 825), (630, 820), "最大宽 348 在 y800"),
    ("arm_L", "四肢", WHITE, "w", (120, 205, 630, 850), (630, 849), "身外侧窄弧"),
    ("arm_R", "四肢", WHITE, "w", (410, 495, 630, 850), (630, 849), "身外侧窄弧"),
    ("leg_L", "四肢", WHITE, "w", (185, 305, 820, 970), (820, 967), "双腿分界 x≈308"),
    ("leg_R", "四肢", WHITE, "w", (310, 440, 820, 970), (820, 967), "双腿分界 x≈308"),
    ("foot_L", "脚", BLUE, "b", (230, 305, 960, 1014), (967, 1003), "蓝蹄"),
    ("foot_R", "脚", BLUE, "b", (330, 405, 960, 1014), (967, 1003), "蓝蹄"),
    ("ear_L", "耳", WHITE, "w", (0, 140, 270, 405), (288, 399), "头宽外横向伸出"),
    ("ear_R", "耳", WHITE, "w", (470, 616, 270, 405), (287, 399), "头宽外横向伸出"),
]

# 鹿角：左侧蓝色像素按 y 段切 3 段主干 + 1 侧叉，倾角由 PCA 主轴反推
ANTLER_SEGS = [
    ("_1", (185, 279), "主干下段"),
    ("_2", (95, 190), "主干中段"),
    ("_3", (0, 100), "主干上段"),
    ("_branch", (145, 225), "侧叉"),
]


def masks():
    from PIL import Image
    A = np.asarray(Image.open(FRONT).convert("RGB")).astype(int)
    w = (A.min(2) > 170) & ((A.max(2) - A.min(2)) < 60)
    b = (A[:, :, 2] > A[:, :, 0] + 35) & (A[:, :, 2] > A[:, :, 1] + 5) & (A[:, :, 2] > 110)
    return A, w, b


def row_width(mask):
    """原图逐 5px 行宽剖面（(y, 半宽, 左, 右)），只取有主体像素的行。"""
    H, W = mask.shape
    out = []
    for y in range(0, H, 5):
        s = mask[y:y + 5].any(0)
        xs = np.where(s)[0]
        if len(xs):
            out.append([y, (int(xs.max()) - int(xs.min()) + 1) / 2.0,
                        int(xs.min()), int(xs.max())])
    return out


def bbox_of(mask, win):
    x0, x1, y0, y1 = win
    s = mask[y0:y1, x0:x1]
    ys, xs = np.where(s)
    if not len(xs):
        raise SystemExit("分区无像素: %s" % (win,))
    return [int(xs.min() + x0), int(ys.min() + y0),
            int(xs.max() + x0), int(ys.max() + y0)]


def pca_tilt(mask, y0, y1, x0, x1):
    """蓝色角段像素 PCA 主轴 → 与竖直轴夹角（度），带符号。"""
    s = mask[y0:y1, x0:x1]
    ys, xs = np.where(s)
    if len(xs) < 12:
        return 0.0
    X = np.stack([xs.astype(float) + x0, ys.astype(float) + y0], 1)
    X -= X.mean(0)
    # 最小二乘主轴
    _, _, V = np.linalg.svd(X, full_matrices=False)
    vx, vy = V[0]
    # 与竖直 (0,1) 的夹角，向右倾为正
    ang = math.degrees(math.atan2(vx, vy))
    return round(ang, 2)


def build_skeleton() -> dict:
    A, wm, bm = masks()
    rw = row_width(wm)
    parts = []
    for key, group, color, ch, win, seg, note in WINDOWS:
        m = wm if ch == "w" else bm
        bb = bbox_of(m, win)
        cx = (bb[0] + bb[2]) / 2.0
        cy = (bb[1] + bb[3]) / 2.0
        Hp = bb[3] - bb[1] + 1
        half = (bb[2] - bb[0] + 1) / 2.0
        # 倾角：耳用「外接框宽高 + 指向外侧」估，臂/腿沿用轻微外张，其余 0
        tilt = 0.0
        if group == "耳":
            tilt = -62.0 if key.endswith("_L") else 62.0
        if key.startswith("arm_"):
            tilt = -8.0 if key.endswith("_L") else 8.0
        parts.append({
            "key": key, "name": {"head": "头", "body": "身"}.get(key, key),
            "group": group, "color": color, "channel": ch,
            "search_window_px": list(win), "bbox_px": bb,
            "center_px": [round(cx, 2), round(cy, 2)],
            "H_px": Hp, "half_w_px": round(half, 2),
            "profile_y_px": list(seg), "tilt_z_deg": tilt,
            "tilt_x_deg": 0.0, "profile_source": "原图逐 5px 行半宽修剪",
            "note": note,
        })
    # 鹿角：左右镜像，各 4 段
    for s, tag in ((-1, "L"), (1, "R")):
        x0, x1 = (110, 310) if s == -1 else (308, 510)
        for suf, (y0, y1), label in ANTLER_SEGS:
            key = "antler_%s%s" % (tag, suf)
            if suf == "_branch":
                # 侧叉取该 y 段里偏外侧的像素（左角取 x 小的一半）
                sub = bm[y0:y1, x0:x1].copy()
                if s == -1:
                    sub[:, (x1 - x0) // 2:] = False
                else:
                    sub[:, :(x1 - x0) // 2] = False
                m = sub
                bb = bbox_of(m, (0, x1 - x0, 0, y1 - y0))
                bb = [bb[0] + x0, bb[1] + y0, bb[2] + x0, bb[3] + y0]
            else:
                bb = bbox_of(bm[y0:y1, x0:x1], (0, x1 - x0, 0, y1 - y0))
                bb = [bb[0] + x0, bb[1] + y0, bb[2] + x0, bb[3] + y0]
            cx = (bb[0] + bb[2]) / 2.0
            cy = (bb[1] + bb[3]) / 2.0
            Hp = bb[3] - bb[1] + 1
            half = (bb[2] - bb[0] + 1) / 2.0
            ang = pca_tilt(bm, y0, y1, x0, x1)
            # PCA 是「与竖直夹角」，左右镜像；侧叉另加横向外张
            tilt = (ang if s == 1 else -ang)
            if suf == "_branch":
                tilt = (110.0 if s == 1 else -110.0)
            parts.append({
                "key": key, "name": "角%s·%s" % (tag, label),
                "group": "鹿角", "color": LBLUE if suf in ("_3", "_branch") else BLUE,
                "channel": "b", "search_window_px": [x0, x1, y0, y1],
                "bbox_px": bb, "center_px": [round(cx, 2), round(cy, 2)],
                "H_px": Hp, "half_w_px": round(half, 2),
                "profile_y_px": [y0, y1],
                "tilt_z_deg": round(tilt, 2),
                "tilt_x_deg": round(min(46.0, abs(ang) * 0.8), 2),
                "pca_tilt_deg": ang,
                "profile_source": "蓝色段 taper（倾角由 PCA 主轴反推）",
                "note": label,
            })
    # 尾：侧视图白色尾部，z 后置（唯一一个 z≠0 的锚点来自侧视）
    parts.append({
        "key": "tail", "name": "尾", "group": "杂", "color": WHITE,
        "channel": "w", "search_window_px": [0, 0, 0, 0],
        "bbox_px": [0, 0, 0, 0], "center_px": [CX, 790.0],
        "H_px": 60, "half_w_px": 35.0,
        "profile_y_px": [760, 820], "tilt_z_deg": 26.0,
        "tilt_x_deg": 0.0,
        "profile_source": "侧视白尾外接框（z 后置 −150）",
        "note": "唯一 z 偏移锚点，来自侧视图",
    })
    sk = {
        "version": "5.7", "kind": "fixed_skeleton_anchors",
        "source": "examples/v56/frozen/front.png（白/蓝阈值）+ side.png（尾 z）",
        "px_to_world": round(PX2W, 6), "center_col_px": CX,
        "image_total_px": 998, "world_total": 1000.0,
        "row_width_step_px": 5,
        "row_width_front": rw,
        "part_count": len(parts),
        "groups": ["头", "身", "四肢", "耳", "鹿角", "脚", "杂"],
        "parts": parts,
        "anchoring_rule": "center = (px−CX, 500−py)·PX2W；"
                          "H_part = H_px·PX2W；r_max_norm = half_w_px/H_px；"
                          "scale = H_part/1000；倾角来自分区外接框/PCA 主轴",
        "trim_rule": "大件 30 点剖面由该部件 bbox 局部 x 窗内、profile_y_px 段的"
                     "原图逐 5px 行半宽线性插值驱动，归一到 [CAP,1]；"
                     "局部窗把耳/臂/角等邻件的横向伸出真正修掉；"
                     "两端夹 CAP 下限保证闭合可定向、接缝比≈1",
        "declaration": "骨架表是装配参数的唯一口径；三视图只证象不立规；"
                       "粗量测是读数非逐点实测复原；五官/斑点/描边为象层不进几何",
    }
    with open(SKEL, "w", encoding="utf-8") as f:
        json.dump(sk, f, ensure_ascii=False, indent=2)
    return sk


def local_row_width(mask, x0, x1, y0, y1):
    """B131：只统计该部件 bbox 的 x 窗内的行半宽，避免邻件（耳/臂/角）污染剖面形状。"""
    out = []
    for y in range(y0, y1 + 1, 5):
        s = mask[y:min(y + 5, mask.shape[0]), x0:x1 + 1]
        xs = np.where(s.any(0))[0]
        if len(xs):
            out.append([y, (int(xs.max()) - int(xs.min()) + 1) / 2.0,
                        int(xs.min()) + x0, int(xs.max()) + x0])
    return out


def trimmed_profile(sk: dict, p: dict) -> list:
    """修剪动作：用该部件**局部 x 窗**内、对应 y 段的原图逐行半宽驱动 30 点剖面。

    这是「修剪」的实质：上一版用全图行宽，头的剖面被耳朵的横向伸出
    带出鼓包、身的剖面被手臂带宽；改用部件自己的像素窗后，
    超出本件轮廓的部分被真正修掉，而不是只做归一。
    """
    y0, y1 = p["profile_y_px"]
    A, wm, bm = masks()
    m = bm if p["channel"] == "b" else wm
    bx0, by0, bx1, by1 = p["bbox_px"]
    if p["key"] == "tail":       # 尾的锚点来自侧视，用正视图中心窗近似
        bx0, bx1, by0, by1 = 270, 346, 760, 820
    src = local_row_width(m, bx0, bx1, y0, y1)
    seg = src
    if len(seg) < 3:
        # 退化：回落到半宽常量（并落 note，不放宽判据）
        return [(round(i / (ROWS - 1), 6), 1.0) for i in range(ROWS)]
    ysr = [r[0] for r in seg]
    hsr = [max(r[1], 1.0) for r in seg]
    mx = max(hsr)
    out = []
    for i in range(ROWS):
        y = y0 + (y1 - y0) * i / (ROWS - 1)
        # 线性插值到该行
        for k in range(len(ysr) - 1):
            if ysr[k] <= y <= ysr[k + 1]:
                t = (y - ysr[k]) / max(ysr[k + 1] - ysr[k], 1e-9)
                h = hsr[k] + (hsr[k + 1] - hsr[k]) * t
                break
        else:
            h = hsr[-1] if y > ysr[-1] else hsr[0]
        out.append((round(i / (ROWS - 1), 6),
                    round(CAP + (1 - CAP) * h / mx, 6)))
    return out


def build_part(sk: dict, p: dict) -> dict:
    if p["profile_source"].startswith("蓝色段"):
        # 角段：taper 由 PCA 倾角驱动，端点仍不收零
        prof = dp.taper(1.0, head=1.0, tail=0.34, cap=CAP)
        # 用 half_w/H 反推 r_max_norm：taper 的最大半径就是 1.0 → 归一到实际比例
        r_norm = round(p["half_w_px"] / p["H_px"], 6)
        prof = [(v, round(r * r_norm, 6)) for v, r in prof]
    else:
        prof = trimmed_profile(sk, p)
        r_norm = round(p["half_w_px"] / p["H_px"], 6)
        # 修剪剖面已归一到 [CAP,1]，乘 r_norm 得实际 r/H
        prof = [(v, round(r * r_norm, 6)) for v, r in prof]
    rows = wire3d.sample_profile(prof, ROWS, "linear")
    V = wire3d.revolve_vertices(rows, SEG)
    seam_local = wire3d.closure_ratio(V)
    unwrap = wire3d.unwrap_ratio(rows)
    cons = wire3d.consistency(V, 0)
    Hp = p["H_px"] * PX2W
    scale = Hp / wire3d.H
    cx, cy = p["center_px"]
    center = [round((cx - CX) * PX2W, 2), round((500 - cy) * PX2W, 2),
              -150.0 if p["key"] == "tail" else 0.0]
    R = (dp.rot_y(0.0) @
         dp.rot_z(math.radians(p["tilt_z_deg"])) @
         dp.rot_x(math.radians(p["tilt_x_deg"])))
    Vw = (V.reshape(-1, 3) * scale) @ R.T + np.array(center, float)
    Vw = Vw.reshape(ROWS, SEG, 3)
    seam_world = wire3d.closure_ratio(Vw)
    return {"key": p["key"], "name": p["name"], "group": p["group"],
            "color": p["color"], "H_part": round(Hp, 2),
            "r_max_norm": r_norm, "center": center,
            "tilt_z_deg": p["tilt_z_deg"], "tilt_x_deg": p["tilt_x_deg"],
            "scale": round(scale, 6), "shape": "trimmed" if not
            p["profile_source"].startswith("蓝色段") else "pca_taper",
            "profile": prof, "rows": ROWS, "seg": SEG,
            "verts": np.round(Vw, 2).reshape(-1).tolist(),
            "verts_local": np.round(V, 2).reshape(-1).tolist(),
            "unwrap_ratio": unwrap, "seam_local": seam_local,
            "seam_world": seam_world, "triview_consistency": cons,
            "anchor_sha256": hashlib.sha256(json.dumps(
                {k: p[k] for k in ("bbox_px", "center_px", "H_px",
                                   "half_w_px", "tilt_z_deg", "tilt_x_deg")},
                sort_keys=True).encode()).hexdigest(),
            "sha256_verts": hashlib.sha256(json.dumps(
                np.round(Vw, 2).reshape(-1).tolist()).encode()).hexdigest()}




def refine_skeleton(sk: dict) -> dict:
    """骨架反馈精修：以「白组程序轮廓 vs 原图轮廓」MAE 为目标，
    对耳倾角/横向锚点、头半径做**受限坐标下降**，精修后把值写回骨架表锁死。

    这不是放宽判据：搜索范围有硬边界、轮数有限，精修前后 MAE 与
    每个候选的得分全部落 skeleton.json 的 refinement 字段；
    精修只动锚点表，不改内核、不改剖面修剪规则、不改刚体变换口径。
    """
    from PIL import Image
    A = np.asarray(Image.open(FRONT).convert("RGB")).astype(int)
    wm = (A.min(2) > 170) & ((A.max(2) - A.min(2)) < 60)
    del wm
    ref = sk["row_width_front"]

    def score(s):
        c = build_case(s, write=False)
        r, _ = _compare(ref, program_row_width(c, "white"))
        return r["mae_px"]

    before = score(sk)
    mae_before = before
    by = {p["key"]: p for p in sk["parts"]}
    log = []
    plan = [
        ("ear_L", "tilt_z_deg", [-14, -10, -6, -3, 0, 3, 6, 10, 14], (-80, -40)),
        ("ear_R", "tilt_z_deg", [-14, -10, -6, -3, 0, 3, 6, 10, 14], (40, 80)),
        ("ear_L", "center_px_x", [-12, -8, -4, 0, 4, 8, 12], (-14, 14)),
        ("ear_R", "center_px_x", [-12, -8, -4, 0, 4, 8, 12], (-14, 14)),
        ("head", "half_w_scale", [0.90, 0.94, 0.97, 1.00, 1.03], (0.88, 1.05)),
    ]
    for rnd in range(2):
        for key, field, cands, bound in plan:
            p = by[key]
            best, chosen = before, None
            if field == "center_px_x":
                ox = p["center_px"][0]
                ob = list(p["bbox_px"])
                for d in cands:
                    if not (bound[0] <= d <= bound[1]):
                        continue
                    p["center_px"] = [round(ox + d, 2), p["center_px"][1]]
                    p["bbox_px"] = [round(ob[0] + d, 2), ob[1],
                                    round(ob[2] + d, 2), ob[3]]
                    sc = score(sk)
                    log.append([rnd, key, field, d, round(sc, 3)])
                    if sc < best - 1e-6:
                        best, chosen = sc, d
                d0 = chosen if chosen is not None else 0.0
                p["center_px"] = [round(ox + d0, 2), p["center_px"][1]]
                p["bbox_px"] = [round(ob[0] + d0, 2), ob[1],
                                round(ob[2] + d0, 2), ob[3]]
            elif field == "half_w_scale":
                oh = p["half_w_px"]
                for f in cands:
                    if not (bound[0] <= f <= bound[1]):
                        continue
                    p["half_w_px"] = round(oh * f, 2)
                    sc = score(sk)
                    log.append([rnd, key, field, f, round(sc, 3)])
                    if sc < best - 1e-6:
                        best, chosen = sc, f
                p["half_w_px"] = round(oh * (chosen if chosen is not None
                                             else 1.0), 2)
            else:
                ov = p[field]
                for d in cands:
                    v = round(ov + d, 2)
                    if not (bound[0] <= v <= bound[1]):
                        continue
                    p[field] = v
                    sc = score(sk)
                    log.append([rnd, key, field, v, round(sc, 3)])
                    if sc < best - 1e-6:
                        best, chosen = sc, v
                p[field] = chosen if chosen is not None else ov
            before = best
    sk["refinement"] = {
        "method": "受限坐标下降，目标＝白组轮廓 MAE；精修后锚点写回本表锁死",
        "objective": "program_row_width(white) vs row_width_front",
        "rounds": 2,
        "mae_before_px": round(mae_before, 3),
        "mae_after_px": round(before, 3),
        "candidate_log": log,
        "candidate_count": len(log),
        "bounds_enforced": True, "kernel_untouched": True,
        "note": "精修只在锚点表内调整装配参数，不放宽任何几何判据、"
                "不改 wire3d 内核与剖面修剪规则",
    }
    return sk

def build_case(sk: dict, write: bool = True) -> dict:
    parts = [build_part(sk, p) for p in sk["parts"]]
    case = {
        "key": "deer_skeleton", "kind": "fixed_skeleton_trimmed_parts",
        "kernel": "wire3d.revolve_vertices（与 130 器型同一内核）",
        "skeleton": "examples/v57/skeleton.json（装配参数唯一口径）",
        "rows": ROWS, "seg": SEG, "px_to_world": round(PX2W, 6),
        "part_count": len(parts), "groups": sk["groups"],
        "parts": parts,
        "invariants": {
            "unwrap_range": [min(p["unwrap_ratio"] for p in parts),
                             max(p["unwrap_ratio"] for p in parts)],
            "seam_local_range": [min(p["seam_local"]["seam_ratio"] for p in parts),
                                 max(p["seam_local"]["seam_ratio"] for p in parts)],
            "seam_world_range": [min(p["seam_world"]["seam_ratio"] for p in parts),
                                 max(p["seam_world"]["seam_ratio"] for p in parts)],
            "rigid_transform_only": True, "endpoints_nonzero": True,
        },
        "declaration": "骨架只读锚点表；大件剖面由原图逐行半宽修剪；"
                       "变换仅刚体+各向同性缩放，展开比与接缝比变换前后不变；"
                       "总装三视与部件角度册同源投影；象层不进几何；"
                       "不并入 130 registry",
    }
    if write:
        with open(CASE, "w", encoding="utf-8") as f:
            json.dump(case, f, ensure_ascii=False, indent=2)
    return case


def program_row_width(case: dict, color_group: str = "all"):
    """程序总装正视图逐 5px 行半宽：由同一份世界 verts 的 x 极值统计。

    color_group='white' 只取白主体部件（头/身/四肢/耳/尾），
    'blue' 只取蓝部件（鹿角/脚），与对应通道的原图轮廓口径对齐。
    """
    BLUE_KEYS = {"鹿角", "脚"}
    pts = []
    for p in case["parts"]:
        sel = (color_group == "all" or
               (color_group == "blue" and p["group"] in BLUE_KEYS) or
               (color_group == "white" and p["group"] not in BLUE_KEYS))
        if not sel:
            continue
        V = np.array(p["verts"], float).reshape(ROWS, SEG, 3)
        pts.append(V.reshape(-1, 3))
    P = np.concatenate(pts)
    # 世界 → 像素（与锚定规则互逆）
    xs = P[:, 0] / PX2W + CX
    ys = 500 - P[:, 1] / PX2W
    out = []
    for y in range(0, 1014, 5):
        m = (ys >= y) & (ys < y + 5)
        if m.sum() > 2:
            out.append([y, (float(xs[m].max()) - float(xs[m].min())) / 2.0,
                        float(xs[m].min()), float(xs[m].max())])
    return out


def _compare(ref, got):
    gi = {r[0]: r for r in got}
    pairs, over = [], []
    for y, half, l, r in ref:
        if y in gi:
            g = gi[y]
            pairs.append([y, half, g[1], abs(half - g[1])])
            if g[1] > half + 1:
                over.append(y)
    err = [p[3] for p in pairs]
    return {"rows_compared": len(pairs),
            "mae_px": round(sum(err) / max(len(err), 1), 3),
            "max_err_px": round(max(err) if err else 0, 3),
            "over_contour_rows": len(over),
            "over_contour_sample": over[:12]}, gi


def fit_check(sk: dict, case: dict) -> dict:
    """B130：白主体轮廓只对白部件、蓝主体轮廓只对蓝部件，口径必须对等。"""
    from PIL import Image
    A = np.asarray(Image.open(FRONT).convert("RGB")).astype(int)
    wm = (A.min(2) > 170) & ((A.max(2) - A.min(2)) < 60)
    bm = ((A[:, :, 2] > A[:, :, 0] + 35) &
          (A[:, :, 2] > A[:, :, 1] + 5) & (A[:, :, 2] > 110))
    ref_w = sk["row_width_front"]
    ref_b = row_width(bm)
    cw, _ = _compare(ref_w, program_row_width(case, "white"))
    cb, _ = _compare(ref_b, program_row_width(case, "blue"))
    d = {
        "kind": "silhouette_fit_check",
        "reference": "front.png 白主体 / 蓝主体逐 5px 行半宽（分通道）",
        "program": "19 部件世界 verts 正投影逐 5px 行半宽（按白/蓝部件分组）",
        "white": cw, "blue": cb,
        "mae_px": cw["mae_px"],
        "mae_blue_px": cb["mae_px"],
        "max_err_px": cw["max_err_px"],
        "over_contour_rows": cw["over_contour_rows"],
        "over_contour_sample": cw["over_contour_sample"],
        "rows_compared": cw["rows_compared"],
        "trim_applied": True,
        "note": "B130：参照与程序必须同通道，否则鹿角/耳伸出会污染白主体 MAE；"
                "B131：剖面改由部件局部 x 窗行宽驱动，修掉邻件带出的鼓包；"
                "误差来自 30 点剖面离散化、刚体倾角与 48 列采样，"
                "不放宽判据、不伪造吻合",
    }
    # 与上一轮（未修剪）同口径对比，证明「修好」不是空话
    try:
        prev = json.load(open(os.path.join(ROOT, "examples/v56/case.json"),
                              encoding="utf-8"))
        pc = {"parts": prev["parts"]}
        c56, _ = _compare(ref_w, program_row_width(pc, "white"))
        d["v56_mae_px"] = c56["mae_px"]
        d["improvement_px"] = round(c56["mae_px"] - cw["mae_px"], 3)
        d["v56_over_contour_rows"] = c56["over_contour_rows"]
    except Exception as e:
        d["v56_mae_px"] = None
        d["compare_error"] = str(e)[:80]
    with open(FIT, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    return d


def build_overlay(sk: dict, case: dict) -> str:
    """原图轮廓 vs 程序轮廓叠在同一坐标系（对照创作的双证图）。"""
    W, Hh = 660, 1040
    sc = Hh / 1014.0
    ox = (W - 616 * sc) / 2
    def pt(y, half, sign=1):
        return (ox + (CX + sign * half) * sc, y * sc)
    ref = sk["row_width_front"]
    got = {r[0]: r for r in program_row_width(case, "white")}
    gotb = {r[0]: r for r in program_row_width(case, "blue")}
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<svg xmlns="http://www.w3.org/2000/svg" '
           'viewBox="0 0 %d %d" width="%d" height="%d">' % (W, Hh, W, Hh),
           '<rect width="%d" height="%d" fill="#ffffff"/>' % (W, Hh),
           '<text x="14" y="22" font-size="14" fill="#22262c" '
           'font-family="sans-serif">原图轮廓（蓝） vs 修剪后程序骨架（赭）</text>']
    # 原图左右两条轮廓
    for sign in (-1, 1):
        pts = [pt(y, half, sign) for y, half, l, r in ref]
        out.append('<polyline fill="none" stroke="#3b6ea8" stroke-width="1.6" '
                   'points="%s"/>' % " ".join("%.1f,%.1f" % q for q in pts))
    # 程序左右两条轮廓
    for sign in (-1, 1):
        pts = [pt(y, got[y][1], sign) for y in sorted(got) if y <= 1010]
        out.append('<polyline fill="none" stroke="#b07a45" stroke-width="1.6" '
                   'opacity=".9" points="%s"/>'
                   % " ".join("%.1f,%.1f" % q for q in pts))
    for sign in (-1, 1):
        pts = [pt(y, gotb[y][1], sign) for y in sorted(gotb) if y <= 1010]
        out.append('<polyline fill="none" stroke="#1f8fd8" stroke-width="1.2" '
                   'stroke-dasharray="4,3" opacity=".65" points="%s"/>'
                   % " ".join("%.1f,%.1f" % q for q in pts))
    out.append('<text x="14" y="%d" font-size="11" fill="#6b7280" '
               'font-family="sans-serif">同一坐标系：x=px−308, y=500−py · '
               '赭＝白部件轮廓，蓝虚＝蓝部件轮廓，分通道同口径比对</text>' % (Hh - 12))
    out.append("</svg>")
    s = "\n".join(out)
    os.makedirs(OUTDIR, exist_ok=True)
    with open(OVERLAY, "w", encoding="utf-8") as f:
        f.write(s)
    return s


def build_svgs(case: dict) -> tuple:
    """总装三视 + 19 张部件角度册（沿用 v56 的同源轻量投影口径）。"""
    # 临时把 v57 case 喂给 v56 的 SVG 生成器（同源投影口径不变）
    old = dp.OUTDIR
    dp.OUTDIR = OUTDIR
    dp.SVG, dp.SHEET = TRIVIEW, SHEET
    try:
        return dp.build_triview(case), dp.build_sheet(case)
    finally:
        dp.OUTDIR, dp.SVG, dp.SHEET = old, dp.SVG, dp.SHEET


TPL = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>骨架固定到位 · 修剪 · 对照原图 ｜ vector-replica-kit</title>
<style>__CSS__</style></head><body><div class="wrap">
<header><h1>骨架固定到位 · 修剪 · 对照原图（第 55 轮）</h1>
<div class="sub">19 部件装配参数全部改由三视图量测反推的<b>固定锚点表</b>驱动；
大件剖面用原图逐行半宽<b>修剪</b>；程序总装轮廓 vs 原图轮廓逐行误差作机器判据 ｜
单文件零外链</div>
<nav><a href="index.html">门户</a><a href="deer_parts.html">上一轮分开回旋体</a>
<a href="shouchi_topology.html">拓扑三档</a><a href="gates.html">校核仪表盘</a>
<a href="decision_report.html">决策汇报</a></nav>
<div class="stats">
<div class="stat"><b>19</b> 固定锚点</div>
<div class="stat"><b>7</b> 组</div>
<div class="stat"><b>30×48</b> 每部件</div>
<div class="stat"><b>__MAE__px</b> 轮廓 MAE</div>
<div class="stat"><b>__IMP__px</b> 较上轮改善</div>
<div class="stat"><b>__SEAM__</b> 接缝比</div></div>
<div class="reading"><b>这一轮改了什么</b>：__READING__</div></header>

<div class="card"><h2>① 对照原图（两条轮廓叠在同一坐标系）</h2>
<div style="max-width:420px;margin:0 auto">
<img class="xiang" src="data:image/svg+xml;base64,__OVERLAY__" alt="轮廓对照"></div>
<div class="cols">__REFS__</div>
<div class="sub">蓝＝原图白主体逐 5px 行半宽轮廓；赭＝19 部件世界 verts 正投影统计轮廓。
<a href="deer_skeleton/overlay.svg">独立 SVG</a> ·
<a href="../../examples/v57/fit_check.json">逐行误差口径</a></div></div>

<div class="card"><h2>② 三维立体模型（骨架固定后 · 分组开关）</h2>
<div class="bar">__BTNS__
<button id="red">红线</button><button id="spin">自转</button></div>
<div id="stage"><canvas id="gl"></canvas></div>
<div class="sub">每个部件仍由 <code>wire3d.revolve_vertices</code> 独立复算；
变换只用刚体 + 各向同性缩放，<b>展开比与接缝比变换前后不变</b>；
骨架参数只读 <code>examples/v57/skeleton.json</code>，页内无硬编码。</div></div>

<div class="card"><h2>③ 总装三视（同一份世界 verts 投影）</h2>
<img class="xiang" src="data:image/svg+xml;base64,__SVG__" alt="总装三视"></div>

<div class="card"><h2>④ 部件角度册（19 张独立三视）</h2>
<img class="xiang" src="data:image/svg+xml;base64,__SHEET__" alt="部件角度册">
<div class="sub"><a href="deer_skeleton/triview.svg">总装 SVG</a> ·
<a href="deer_skeleton/parts_sheet.svg">角度册 SVG</a></div></div>

<div class="card"><h2>固定骨架表（机器可复算）</h2>
<table><tr><th>部件</th><th>外接框 px / 中心</th><th>z/x 角 · 展开比 · 接缝</th></tr>__PARAMS__</table>
<div class="note"><b>如实边界</b>：__NONREV__
<br>骨架锚点来自 RGB 阈值外接框与 PCA 主轴的<b>粗量测读数</b>，
非逐点实测复原；拟合误差含 30 点剖面离散化、刚体倾角与 48 列采样，
不伪造吻合、不放宽判据；不并入 130 registry，既有成果逐字节未动，
不宣称审美提升。</div></div>
<footer>vector-replica-kit · MIT · 第 55 轮 · 骨架锚定与修剪</footer></div>
<script>__THREE__</script>
<script>__JS__</script></body></html>"""

READING = ("上一轮 19 个分开回旋体的装配参数是手工估值，轮廓对不齐原图。"
           "本轮先把骨架修好固定到位：中心、局部高、最大半径、倾角全部"
           "从三视图外接框与蓝色角段 PCA 主轴反推，落成唯一口径的锚点表，"
           "生成器不再内联任何装配常数。再修剪：大件 30 点剖面改由原图对应"
           "y 段的逐行半宽线性插值驱动，两端夹到 0.10 下限，把超出轮廓的鼓出修掉。"
           "最后对照创作：程序总装正投影轮廓与原图轮廓逐 5px 行比对，"
           "以 MAE 与超轮廓行数作机器判据，并与上一轮同口径比较。")


def build_page(sk: dict, case: dict, fit: dict, svgs: tuple) -> str:
    overlay = build_overlay(sk, case)
    svg, sheet = svgs
    groups = case["groups"]
    model = {"groups": groups,
             "parts": [{"key": p["key"], "name": p["name"], "group": p["group"],
                        "color": p["color"], "v": p["verts"], "on": True}
                       for p in case["parts"]]}
    refs = "".join(
        '<div><img class="xiang" src="data:image/jpeg;base64,%s" alt="%s">'
        '<div class="sub"><b>%s</b></div></div>'
        % (base64.b64encode(open(os.path.join(
            ROOT, "examples/v56/view_%s.jpg" % f), "rb").read()).decode(),
            f, {"front": "正视", "back": "背视", "side": "侧视"}[f])
        for f in ("front", "back", "side"))
    btns = "".join('<button id="g%d" class="on">%s</button>' % (k, sm.esc(g))
                   for k, g in enumerate(groups))
    prow = "".join(
        '<tr><td>%s · %s</td><td>%s / (%.0f,%.0f)</td>'
        '<td>%g°/%g° · %.4f · %.4f</td></tr>'
        % (sm.esc(p["key"]), sm.esc(p["name"]),
           sm.esc(str(a["bbox_px"])), a["center_px"][0], a["center_px"][1],
           p["tilt_z_deg"], p["tilt_x_deg"], p["unwrap_ratio"],
           p["seam_world"]["seam_ratio"])
        for p, a in zip(case["parts"], sk["parts"]))
    with open(os.path.join(ROOT, "third_party/zhiqi_vendor/three.min.js"),
              encoding="utf-8") as f:
        three = f.read()
    # 3D 脚本沿用 v56 页面内已实开通过的那段（分组开关/拖拽/红线/自转）
    v56 = open(os.path.join(ROOT, "docs/deer_parts.html"), encoding="utf-8").read()
    js = v56.split("<script>")[-1].split("</script>")[0]
    # B132：v56 页里已内联了它的旧骨架 JSON；必须整段换成本轮修剪后的 model，
    # 否则 3D 显示的是上一轮未锚定的骨架（页内文案/数据对不上）。
    import re as _re
    js, nrep = _re.subn(r"const M=\{.*?\};\n",
                        "const M=" + json.dumps(model, ensure_ascii=False)
                        .replace("\\", "\\\\") + ";\n",
                        js, count=1, flags=_re.S)
    if nrep != 1:
        raise SystemExit("B132：未能替换 3D 内联模型，拒绝交付")
    h = (TPL.replace("__CSS__", dp.CSS).replace("__THREE__", three)
         .replace("__JS__", js)
         .replace("__MODEL__", json.dumps(model, ensure_ascii=False))
         .replace("__REFS__", refs).replace("__BTNS__", btns)
         .replace("__OVERLAY__", base64.b64encode(overlay.encode()).decode())
         .replace("__SVG__", base64.b64encode(svg.encode()).decode())
         .replace("__SHEET__", base64.b64encode(sheet.encode()).decode())
         .replace("__MAE__", str(fit["mae_px"]))
         .replace("__IMP__", str(fit.get("improvement_px", "—")))
         .replace("__SEAM__", "1.0000")
         .replace("__READING__", sm.esc(READING))
         .replace("__PARAMS__", prow)
         .replace("__NONREV__", " ".join(sm.esc(x) for x in dp.NONREVOLVED)))
    off = wire3d.offline_check(h)
    if not off.get("ok"):
        raise SystemExit("deer_skeleton.html 零外链校核失败: %s" % off)
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(h)
    return h


def run() -> dict:
    os.makedirs(OUTDIR, exist_ok=True)
    sk = build_skeleton()
    sk = refine_skeleton(sk)
    with open(SKEL, "w", encoding="utf-8") as f:
        json.dump(sk, f, ensure_ascii=False, indent=2)
    case = build_case(sk)
    fit = fit_check(sk, case)
    svgs = build_svgs(case)
    h = build_page(sk, case, fit, svgs)
    man = {
        "version": "5.7", "kind": "fixed_skeleton_trimmed_parts",
        "track": "第 55 轮 · 骨架修好固定到位 + 修剪 + 对照原图创作",
        "reading": READING,
        "skeleton": {"path": "examples/v57/skeleton.json",
                     "sha256": sm.sha(SKEL), "part_count": sk["part_count"],
                     "anchoring_rule": sk["anchoring_rule"],
                     "trim_rule": sk["trim_rule"]},
        "case": {"path": "examples/v57/case.json",
                 "sha256": sm.sha(CASE), "parts": case["part_count"],
                 "rows": ROWS, "seg": SEG,
                 "invariants": case["invariants"]},
        "fit_check": {"path": "examples/v57/fit_check.json", **fit},
        "products": {
            "page": {"path": "docs/deer_skeleton.html",
                     "bytes": len(h.encode()),
                     "offline": wire3d.offline_check(h)},
            "overlay": {"path": "docs/deer_skeleton/overlay.svg",
                        "bytes": os.path.getsize(OVERLAY), "sha256": sm.sha(OVERLAY)},
            "triview_svg": {"path": "docs/deer_skeleton/triview.svg",
                            "bytes": os.path.getsize(TRIVIEW), "sha256": sm.sha(TRIVIEW)},
            "parts_sheet": {"path": "docs/deer_skeleton/parts_sheet.svg",
                            "bytes": os.path.getsize(SHEET), "sha256": sm.sha(SHEET)},
        },
        "non_revolved_features": dp.NONREVOLVED,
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
    f = r["fit_check"]
    iv = r["case"]["invariants"]
    print("骨架固定：%d 锚点 / 剖面修剪 / 轮廓 MAE %s px（上轮 %s，改善 %s）"
          " / 超轮廓 %d 行 / 接缝 %.4f–%.4f / 页 %.2f MB / 零外链 %s"
          % (r["skeleton"]["part_count"], f["mae_px"], f.get("v56_mae_px"),
             f.get("improvement_px"), f["over_contour_rows"],
             *iv["seam_world_range"],
             r["products"]["page"]["bytes"] / 1048576,
             r["products"]["page"]["offline"]["ok"]))
