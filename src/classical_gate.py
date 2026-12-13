#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
classical_gate.py — v3.1：AI 评议的「采纳闸门」

v3.0 我全盘吸收了 AI 评议。但经典器型有**约定形制规范**：
大缸必须矮宽、花觚必须大喇叭口、葫芦必须双鼓束腰、玉壶春必须垂腹偏下。
若 AI 评议把 14 件收敛成同一张细长瓶的脸，那就是把规范带偏了。

所以本轮补上「不采纳权」：
  1. 生成与 AI 评议图**同尺寸同布局、同线宽、无文字**的轮廓底图
  2. 用**同一个提取器**分别反推两谱的 14 条剖面（口径完全一致）
  3. 量化类间离散度 + 4 条关键形制特征是否保留
  4. 闸门判定：冲突则 **不采纳**，原稿另库存疑归档（不销毁）

沿用用户文档「存疑被否的稿不销毁：撤出正式文档，另库另存并标存疑」。
"""
from __future__ import annotations

import hashlib
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import classical_forms as cf  # noqa: E402

ASSETS = os.path.join(ROOT, "examples/v31/assets")
SIZE = (1344, 1744)
COLS, ROWS = 4, 4
CELL_W, CELL_H = SIZE[0] // COLS, SIZE[1] // ROWS

AI_CRITIC = {
    "file": "AI评议_经典谱系墙.png", "seed": 3,
    "kind": "Image2Image(经典谱系墙)", "url": "http://yb.woa.com/B1ZuSTVDrXW",
    "gen_id": "5b6b57c98969",
    "prompt": "把 14 件经典器型整体改得更纤秀高挑、横向收窄三成、最大径上移、口足收细，弱化大缸宽腹与花觚大喇叭口",
    "role": "经典谱系评议（本轮判定不采纳）",
}
XIANG_LAYERS = {
    "象层_大龙缸.png": {"seed": 6, "kind": "Text2Image",
                      "url": "http://yb.woa.com/IfCXxGGKMjy",
                      "gen_id": "029fd39306a5",
                      "prompt": "明代青花大龙缸：大口微撇/深腹/矮宽稳重/六层纹饰绕整圈，3:4 展陈渲染",
                      "role": "象层参照 · 大龙缸（用户第一点名）"},
    "象层_玉壶春瓶.png": {"seed": 8, "kind": "Text2Image",
                        "url": "http://yb.woa.com/EZytlIkMvXf",
                        "gen_id": "59c7197ed2da",
                        "prompt": "元代青花玉壶春瓶：撇口/细长颈/溜肩/垂腹/圈足外撇/S形曲线，3:4 展陈渲染",
                        "role": "象层参照 · 玉壶春瓶（用户第三点名）"},
}


def _sha(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def silhouette_wall(forms: list, out: str) -> str:
    """与 AI 评议图同尺寸同布局的**纯轮廓**底图：无文字、无标签、无刻度。"""
    im = Image.new("RGB", SIZE, (255, 255, 255))
    d = ImageDraw.Draw(im)
    for i, f in enumerate(forms[:14]):
        x, y = (i % COLS) * CELL_W, (i // COLS) * CELL_H
        pr = f["profile"]
        cx, top, bot = x + CELL_W / 2, y + 60, y + CELL_H - 60
        h = bot - top
        sc = h * 0.82
        left = [(cx - r * sc, top + v * h) for v, r in pr]
        right = [(cx + r * sc, top + v * h) for v, r in pr]
        poly = left + right[::-1]
        d.line(poly + [poly[0]], fill=(0, 0, 0), width=3)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    im.save(out)
    return out


def _extract(path: str) -> list:
    """逐格反推 30 点剖面；r 按**格高**归一（第 26 轮口径教训）。"""
    im = cv2.imread(path)
    e = cv2.Canny(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), 25, 90)
    h, w = e.shape
    e[int(h * .93):, int(w * .86):] = 0     # 平台水印清零
    out = []
    for j in range(ROWS):
        for i in range(COLS):
            if j * COLS + i >= 14:
                continue
            sub = e[j * CELL_H + 6:(j + 1) * CELL_H - 6,
                    i * CELL_W + 6:(i + 1) * CELL_W - 6]
            cx, CH = sub.shape[1] / 2, sub.shape[0]
            pts = []
            for yy in range(CH):
                xs = np.where(sub[yy] > 0)[0]
                if len(xs) < 2:
                    continue
                r = min(float(cx - xs.min()), float(xs.max() - cx))
                if r > 0:
                    pts.append((yy / (CH - 1), r / CH))
            if len(pts) < 20:
                out.append(np.zeros(30))
                continue
            ys = np.array([a for a, _ in pts])
            rr = np.array([b for _, b in pts])
            lo, hi = np.percentile(ys, [1, 99])
            k = (ys >= lo) & (ys <= hi)
            ys, rr = ys[k], rr[k]
            v = (ys - lo) / max(hi - lo, 1e-6)
            bins = np.linspace(0, 1, 31)
            pr = np.array([
                float(np.median(rr[(v >= bins[t]) & (v < bins[t + 1])]))
                if ((v >= bins[t]) & (v < bins[t + 1])).any()
                else float(np.median(rr)) for t in range(30)])
            out.append(pr)
    return out


def metrics(profiles: list) -> dict:
    """同口径指标：类间离散度 + 4 条关键形制特征。"""
    P = np.array([p / max(p.max(), 1e-6) for p in profiles])  # 形状归一
    # 两两平均 L1 = 类间离散度
    d = []
    for i in range(14):
        for j in range(i + 1, 14):
            d.append(float(np.abs(P[i] - P[j]).mean()))
    vmax = np.array([float(np.argmax(p) / 29) for p in P])
    mouth = np.array([float(p[0]) for p in P])
    foot = np.array([float(p[-1]) for p in P])
    # 双鼓：上半必须先出现一个鼓峰、其后出现明显腰谷、再升到下鼓。
    # 旧判据只比三段最大值，会把单调上升的 S 形也算成双鼓（判据本身失灵）。
    def twin(p):
        seg = p[8:15]
        pk = int(np.argmax(seg)) + 8
        waist_seg = p[12:18]
        wv = int(np.argmin(waist_seg)) + 12
        if pk >= wv:
            return 0.0
        return float(p[pk] - p[wv])
    identical = [(i, j) for i in range(14) for j in range(i + 1, 14)
                 if float(np.abs(P[i] - P[j]).mean()) < 1e-6]
    return {
        "diversity_l1": round(float(np.mean(d)), 4),
        "diversity_min": round(float(np.min(d)), 4),
        "identical_pairs": identical,
        "identical_note": ("梅瓶与八方梅瓶正视剖面相同（棱数只改环向分面，"
                           "不改正视轮廓），如实记录不虚报类间差异"),
        "v_at_max_std": round(float(vmax.std()), 4),
        "v_at_max_range": [round(float(vmax.min()), 3),
                           round(float(vmax.max()), 3)],
        "mouth_ratio_range": [round(float(mouth.min()), 3),
                              round(float(mouth.max()), 3)],
        "mouth_ratio_std": round(float(mouth.std()), 4),
        "foot_ratio_std": round(float(foot.std()), 4),
        "features": {
            # 全部用归一后的 P，不与未归一的 profiles 混用（第 26 轮同类教训）
            "大龙缸_最宽": int(np.argmax([p.max() for p in profiles])) == 0,
            "花觚_喇叭口": float(P[7][0]) > .65,
            "葫芦_双鼓束腰": twin(P[11]) > .12,
            "玉壶春_垂腹偏下": float(vmax[2]) > .58,
        },
    }


def evaluate() -> dict:
    forms = cf.all_classical()
    mine_png = os.path.join(ASSETS, "经典谱系_纯轮廓底图.png")
    silhouette_wall(forms, mine_png)
    ai_png = os.path.join(ASSETS, AI_CRITIC["file"])
    mine = metrics(_extract(mine_png))
    ai = metrics(_extract(ai_png))

    conflicts = []
    for k, v in ai["features"].items():
        if not v:
            conflicts.append("%s：AI 评议后该特征消失" % k)
    if ai["diversity_l1"] < mine["diversity_l1"] * .65:
        conflicts.append("类间离散度 %.4f → %.4f（14 件被收敛成同一类细长瓶）"
                         % (mine["diversity_l1"], ai["diversity_l1"]))
    if ai["mouth_ratio_std"] < mine["mouth_ratio_std"] * .65:
        conflicts.append("口沿比例离散度 %.4f → %.4f（大小口差异被抹平）"
                         % (mine["mouth_ratio_std"], ai["mouth_ratio_std"]))

    accepted = len(conflicts) == 0
    prov = {AI_CRITIC["file"]: {**{k: v for k, v in AI_CRITIC.items()
                                   if k != "file"},
                                "sha256": _sha(ai_png),
                                "declaration": "生成推断 · 评议稿，本轮不采纳"}}
    for n, meta in XIANG_LAYERS.items():
        p = os.path.join(ASSETS, n)
        prov[n] = {**meta, "sha256": _sha(p),
                   "declaration": "生成推断 · 象层参照，只证象不立规"}
    return {
        "method": "same_extractor_same_layout_same_normalization",
        "silhouette_input": os.path.relpath(mine_png, ROOT),
        "mine": mine, "ai_critic": ai,
        "conflicts": conflicts,
        "accepted": accepted,
        "accepted_suggestions": 0,
        "decision": ("不采纳" if not accepted else "采纳"),
        "rule": ("经典器型以约定形制规范为准；生成模型的评议只证象、不立规。"
                 "与规范冲突的意见进「另库存疑」，不删、不覆盖、不合并"),
        "quarantine": os.path.relpath(
            os.path.join(ASSETS, AI_CRITIC["file"]), ROOT),
        "provenance": prov,
        "declaration": ("两谱用同一提取器、同一 4×4 布局、同一格高归一；"
                        "不采纳不等于拒绝 AI，是经典规范优先"),
    }


if __name__ == "__main__":
    r = evaluate()
    print(json.dumps({k: r[k] for k in ("mine", "ai_critic", "conflicts",
                                        "accepted", "decision")},
                     ensure_ascii=False, indent=2))
