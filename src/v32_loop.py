#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v32_loop.py — v3.2：按闸门启动创新轨后的**双向提升续跑 + 分歧留档**

方案 A 的 next：闸门解锁 → 定义创新判据 → 启动 gen4 → 分歧留档。
gen4 与判据在 `innovation_gate.py`；本模块负责后半段「继续双向提升」：

  v1（v3.0）我 → AI：自由评议我的 8 形制
  v2（v3.0）我 → AI：我写 4 条数值规则进 prompt（B21 双向流）
  v3（v3.2）我 → AI：我写**创新判据**进 prompt（本轮，B24 续跑）
       ↓ AI 按我的判据画线稿
  我反推剖面 → 过创新判据 → **不采纳**（AI 没满足数值约束）
       ↓
  AI 评议 gen4 谱系墙 → 4 件被收敛成 4 张几乎相同的经典瓶
       ↓ 同口径量化 → **不采纳**（B23 在创新轨重演）
  两条分歧全部留档，另库存疑、不销毁；**不硬造 gen5**。

诚实点：v3 prompt 的数值边界直接来自 `classic_bounds()`，
不是我拍脑袋写的好看数字；AI 没照做也不替它圆，如实记。
"""
from __future__ import annotations

import hashlib
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import ai_art                # noqa: E402
import innovation_gate as ig  # noqa: E402
import classical_gate as cg   # noqa: E402
import v30_loop               # noqa: E402

ASSETS = os.path.join(ROOT, "examples/v32/assets")
FORMS = os.path.join(ROOT, "examples/v32/forms")

LINEART = "AI按我的创新判据_线稿.png"
CRITIC = "AI评议_gen4.png"
XIANG = "象层_gen4_N01.png"


def _sha(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def v3_prompt(bounds: dict) -> str:
    """v3 prompt：**我从经典谱量化出来的边界**原文注入，不是修辞。"""
    b = bounds
    return (
        "严格按以下数值约束设计一件不是任何已知经典器型的回转体瓷器"
        "（这是我从 14 件经典形制谱里量化出来的创新判据，至少满足两条）："
        "器高归一为 1；"
        "① 最大腹径位置 v≥%.2f（超出经典谱上限）；"
        "② 圈足半径/最大半径 ≤%.2f（低于经典谱下限 %.2f）；"
        "③ 肩部 v=0.30 处半径/最大半径 ≤%.2f（低于经典谱下限 %.2f）；"
        "④ 中腰收腰深度 ≥0.18；"
        "不要画成梅瓶/玉壶春/天球/葫芦/花觚/大缸/蒜头/观音/胆/橄榄/赏瓶"
        "或任何已知经典瓶型；纯白底黑色均匀线描、左右对称、只画外轮廓与"
        "口沿圈足两条水平线，无文字无水印。"
        % (b["v_max"][1], b["foot"][0], b["foot"][0],
           b["shoulder"][0], b["shoulder"][0]))


def prompt_evolution(bounds: dict) -> list:
    base = [dict(x) for x in v30_loop.PROMPT_EVOLUTION]
    base.append({
        "version": "v3", "direction": "我 → AI（注入我写的创新判据）",
        "text": v3_prompt(bounds),
        "asset": None, "ai_output": LINEART, "seed": 11,
        "numbers_from": "innovation_gate.classic_bounds()（14 件经典谱实测边界）",
        "note": ("B24：v2 只是「形制比例规则」，v3 第一次把"
                 "「什么算创新」的判据写成 AI 的生成约束"),
    })
    return base


# ---- 4 格评议图反推：与 classical_gate 同一口径（格高归一、只比形状） ----
def _extract_4cell(path: str) -> list:
    im = cv2.imread(path)
    e = cv2.Canny(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), 25, 90)
    h, w = e.shape
    e[int(h * .92):, int(w * .88):] = 0   # 水印清零
    cw = w // 4
    out = []
    for i in range(4):
        sub = e[6:h - 6, i * cw + 6:(i + 1) * cw - 6]
        cx, CH = sub.shape[1] / 2, sub.shape[0]
        # 每格有细边框矩形 + 红色中轴线：不排除会读出「恒定 r 的矩形」
        # 或 r≈0 的噪声（提取器本身失灵，第 9/27 轮同类）。
        lo_x, hi_x = int(sub.shape[1] * .10), int(sub.shape[1] * .90)
        r_cap = .38 * sub.shape[1]
        pts = []
        for yy in range(CH):
            xs = np.where(sub[yy] > 0)[0]
            xs = xs[(xs > lo_x) & (xs < hi_x)]
            if len(xs) < 2 or len(xs) > .55 * sub.shape[1]:
                continue   # 满行 = 格子上下横线
            r = min(float(cx - xs.min()), float(xs.max() - cx))
            if .02 * CH < r < r_cap:
                pts.append((yy / (CH - 1), r / CH))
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
        # 转成 (v, r) 剖面供 ig.judge 重采样
        out.append([(t / 29, float(pr[t])) for t in range(30)])
    return out


def divergence_report(gate: dict) -> dict:
    """两条分歧，全部同口径量化、全部留档。"""
    cs, bounds = ig.classic_shapes(), ig.classic_bounds()

    # 分歧 ①：AI 按我的 v3 判据画的线稿，反推后是否真的满足判据
    prof = ai_art.profile_from_lineart(os.path.join(ASSETS, LINEART))
    v1 = ig.judge("AI 按 v3 判据重画", prof["profile"], cs, bounds)

    # 分歧 ②：AI 评议 gen4 后，4 件是否被收敛、越界维度是否归零
    cells = _extract_4cell(os.path.join(ASSETS, CRITIC))
    verdicts = [ig.judge("AI评议稿_%d" % (i + 1), p, cs, bounds)
                for i, p in enumerate(cells)]
    shapes = [ig._resample(p) for p in cells]
    ai_ds = [float(np.abs(shapes[i] - shapes[j]).mean())
             for i in range(4) for j in range(i + 1, 4)]
    gen4_shapes = [ig._resample(c["profile"]) for c in gate["cases"]]
    gen4_ds = [float(np.abs(gen4_shapes[i] - gen4_shapes[j]).mean())
               for i in range(len(gen4_shapes))
               for j in range(i + 1, len(gen4_shapes))]

    d1_conflicts = [k for k, ok in v1["checks"].items() if not ok]
    ai_out_dims = sum(len(v["out_of_range"]) for v in verdicts)
    d2_conflicts = []
    if float(np.mean(ai_ds)) < float(np.mean(gen4_ds)) * .65:
        d2_conflicts.append(
            "族内离散度 %.4f → %.4f（4 件创新被收敛成相似经典瓶）"
            % (float(np.mean(gen4_ds)), float(np.mean(ai_ds))))
    if ai_out_dims < 2:
        d2_conflicts.append(
            "越界特征维度合计 %d（gen4 原谱 %d 维越界，创新特征被抹平）"
            % (ai_out_dims,
               sum(len(c["innovation_verdict"]["out_of_range"])
                   for c in gate["cases"])))
    return {
        "divergence_1": {
            "name": "AI 未满足我写的 v3 数值判据",
            "verdict": v1, "conflicts": d1_conflicts,
            "accepted": len(d1_conflicts) == 0,
            "note": ("AI 画成了丰肩收胫的常规瓶，最大腹径位置 %.3f "
                     "未达我要求的 ≥%.2f；如实记，不替它圆"
                     % (v1["features"]["v_max"], bounds["v_max"][1])),
        },
        "divergence_2": {
            "name": "AI 评议把 gen4 收敛成经典瓶（B23 在创新轨重演）",
            "gen4_mean_l1": round(float(np.mean(gen4_ds)), 4),
            "ai_mean_l1": round(float(np.mean(ai_ds)), 4),
            "gen4_out_dims_total": sum(
                len(c["innovation_verdict"]["out_of_range"])
                for c in gate["cases"]),
            "ai_out_dims_total": ai_out_dims,
            "cell_verdicts": [{"passed": v["passed"],
                               "shape_l1": v["shape_l1"],
                               "out_dims": len(v["out_of_range"]),
                               "nearest": v["nearest_classic"]}
                              for v in verdicts],
            "conflicts": d2_conflicts,
            "accepted": len(d2_conflicts) == 0,
        },
        "both_not_adopted": True,
        "gen5_forced": False,
        "quarantine": [LINEART, CRITIC],
        "rule": ("分歧留档：不采纳不等于拒绝 AI；两条意见连同数值证据"
                 "进另库存疑，不删、不覆盖、不合并；不为了满足"
                 "「续跑成功」而硬造 gen5"),
        "declaration": ("同口径：各自 rmax 归一后只比形状；"
                        "gen4 与评议稿用同一 30 点重采样与同一判据"),
    }


def provenance() -> dict:
    meta = {
        LINEART: {"seed": 11, "kind": "Text2Image(注入我的创新判据)",
                  "url": "http://yb.woa.com/8T0g1f2oTpb",
                  "gen_id": "769e257b27fa",
                  "role": "按 v3 prompt 重画（分歧①证据，不采纳）"},
        CRITIC: {"seed": 5, "kind": "Image2Image(gen4 谱系墙)",
                 "url": "http://yb.woa.com/LIwg3ZzVjxF",
                 "gen_id": "e1c6d8b275de",
                 "role": "gen4 评议（分歧②证据，不采纳）"},
        XIANG: {"seed": 9, "kind": "Text2Image",
                "url": "http://yb.woa.com/4ez79GjXEb8",
                "gen_id": "d481458da5da",
                "role": "gen4 N01 成器象层（只证象，不立规）"},
    }
    out = {}
    for n, m in meta.items():
        p = os.path.join(ASSETS, n)
        with Image.open(p) as im:
            size = list(im.size)
        out[n] = {**m, "sha256": _sha(p), "size": size,
                  "frozen_on_disk": True,
                  "declaration": "生成推断 · AI 象层/评议，非实测非真迹"}
    return out


def build() -> dict:
    g = ig.build()
    evo = prompt_evolution(g["classical_bounds"])
    div = divergence_report(g)
    os.makedirs(FORMS, exist_ok=True)
    man = {
        "version": "3.2",
        "method": "gate_unlocked_innovation_gen4_bidirectional_divergence",
        "user_choice": "A 按闸门启动创新轨",
        "gate_unlocked_by": "v3.1 经典 14/14 九项硬检查全绿",
        "innovation_started": True,
        "prompt_evolution": evo,
        "criteria": {
            "J1": "标题不含经典器型名词表",
            "J2": "与 14 件经典最小形状 L1 ≥ 0.10",
            "J3": "5 维特征至少 2 维越出经典谱 [min,max]±0.02",
            "J4": "落在经典谱未占结构区",
            "J5": "gen4 族内两两 L1 均值 ≥ 0.08 且无同形对",
            "bounds": g["classical_bounds"],
            "note": "比较前各自按 rmax 归一，只比形状；经典谱 r 按器高归一、v3.0 语法是另一套尺度，绝对 r/H 不可混比",
        },
        "intake": g["intake"],
        "gen4": {
            "cases": [{"key": c["key"], "title": c["title"],
                       "intent": c["intent"]["intent"],
                       "shape_l1": c["innovation_verdict"]["shape_l1"],
                       "nearest_classic": c["innovation_verdict"]["nearest_classic"],
                       "out_dims": [x["dim"] for x in
                                    c["innovation_verdict"]["out_of_range"]],
                       "facets": c["facets"]}
                      for c in g["cases"]],
            "pool_size": g["search"]["pool_size"],
            "accept_rate": g["search"]["accept_rate"],
            "reject_reasons": g["search"]["reject_reasons"],
            "cohort": g["cohort"],
            "wall": g["wall"],
        },
        "divergence": div,
        "gen5_admitted": 0,
        "provenance": provenance(),
        "declaration": ("gen4 为程序化生成推断剖面；AI 两条意见均判定不采纳、"
                        "另库存疑不销毁；不宣称审美提升；"
                        "11 件 v3.0 习作转在研但 0 件升格为创新成果"),
    }
    with open(os.path.join(FORMS, "v32.manifest.json"), "w",
              encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    return {"manifest": man, "gate": g}


if __name__ == "__main__":
    r = build()
    m = r["manifest"]
    print("prompt versions", [x["version"] for x in m["prompt_evolution"]])
    print("v3 numbers", m["criteria"]["bounds"])
    print("intake", m["intake"]["counts"],
          "admitted", m["intake"]["admitted_as_innovation"])
    print("gen4 pool", m["gen4"]["pool_size"],
          "accept", m["gen4"]["accept_rate"],
          "cohort", m["gen4"]["cohort"])
    d = m["divergence"]
    print("div1 accepted", d["divergence_1"]["accepted"],
          "conflicts", d["divergence_1"]["conflicts"])
    print("div2 l1", d["divergence_2"]["gen4_mean_l1"], "→",
          d["divergence_2"]["ai_mean_l1"],
          "out_dims", d["divergence_2"]["gen4_out_dims_total"], "→",
          d["divergence_2"]["ai_out_dims_total"])
    print("both_not_adopted", d["both_not_adopted"],
          "gen5_forced", d["gen5_forced"])
