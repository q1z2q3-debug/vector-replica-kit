#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen5_gate.py — v3.3「继续推进」后半：gen5 续跑（当前决策卡 A 的推荐项）

上一轮明确「**不为『续跑成功』硬造 gen5**」。用户这轮说「继续推进」，
就是授权进入下一代——但仍按规矩来：

  · v4 prompt：把 v3.2 两条分歧的**数字反写成显式反例**，
    不是重写一句好听的话（AI 上轮最大腹径 0.322 未达 ≥0.75；
    族内离散度 0.0679 未达 ≥0.08）
  · 新增 **J6 与 gen4 的最小形状 L1 ≥ 0.12**：
    gen5 不能只是 gen4 的抖动复制，否则「推进」是假的
  · 4 个**新**结构意图（不是复用 gen4 那 4 个），固定 seed 抖动过判据
  · AI 两条意见仍与判据冲突 → 不采纳、分歧留档（第三、第四条）
  · 程序化 gen5 本身是真实过判据的成果，**不依赖 AI 是否照做**

诚实点：AI 照不照数值约束不由我保证；不采纳也要进步，
进步写在「反例约束进了 prompt、J6 进了判据、4 件真过了闸门」。
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import innovation_gate as ig   # noqa: E402
import form_grammar as fg      # noqa: E402
import v32_loop as v32         # noqa: E402
import v30_loop                # noqa: E402
import ai_art                  # noqa: E402

ASSETS = os.path.join(ROOT, "examples/v33/assets")
FORMS = os.path.join(ROOT, "examples/v33/forms")
GEN4_MIN = 0.12
SEED = 20261213
PER_INTENT = 140

V4_LINEART = "AI按v4反例约束_线稿.png"
V4_CRITIC = "AI评议_gen5.png"
V4_XIANG = "象层_gen5_G01.png"


def _sha(p: str) -> str:
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


# ---------------- v4 prompt：反例约束（数字来自 v3.2 分歧实测） ----------------
def v4_prompt(bounds: dict, div: dict) -> str:
    d1 = div["divergence_1"]["verdict"]["features"]["v_max"]
    d2 = div["divergence_2"]["ai_mean_l1"]
    return (
        "严格按以下数值约束设计一件**不是任何已知经典器型**的回转体瓷器"
        "（判据来自 14 件经典形制谱实测边界）。器高归一为 1："
        "① 最大腹径位置 v ≥ %.2f（经典谱上限）；"
        "② 圈足半径/最大半径 ≤ %.2f（经典谱下限 %.2f）；"
        "③ 肩部 v=0.30 处半径/最大半径 ≤ %.2f；"
        "④ 中腰收腰深度 ≥ 0.18。"
        "【显式反例，上一版失败记录】"
        "上一版 AI 画成了丰肩收胫的常规瓶，最大腹径实测只有 %.3f，"
        "**不要重犯**；上一版多件形制被收敛得几乎一样，"
        "族内离散度只有 %.4f，**这一版必须彼此结构不同**；"
        "不要画成梅瓶/玉壶春/天球/葫芦/花觚/大缸/蒜头/观音/胆/橄榄/赏瓶/"
        "将军罐或任何经典瓶型，尤其不要收敛到将军罐。"
        "纯白底黑色均匀线描、左右对称、只画外轮廓与口沿圈足两条水平线，"
        "无文字无水印。"
        % (bounds["v_max"][1], bounds["foot"][0], bounds["foot"][0],
           bounds["shoulder"][0], d1, d2))


def prompt_evolution(bounds: dict, div: dict) -> list:
    e = [dict(x) for x in v32.prompt_evolution(bounds)]
    e.append({
        "version": "v4", "direction": "我 → AI（把不采纳的数字反写成显式反例）",
        "text": v4_prompt(bounds, div),
        "asset": None, "ai_output": V4_LINEART, "seed": 14,
        "numbers_from": "v3.2 两条分歧实测 0.322 / 0.0679 + 经典谱边界",
        "note": ("B25：v3 只写正向阈值，AI 没照做；v4 第一次写"
                 "「上一版失败记录 + 不要重犯」的反例约束"),
    })
    return e


# ---------------- J6：不能只是 gen4 的抖动复制 ----------------
INTENTS5 = [
    {"id": "G01", "name": "G01 · 悬垂细足",
     "intent": "最大径极靠下(v≥0.80)且圈足极细，重心比 N01 更下沉",
     "base": dict(mouth_r=.070, neck_v=.34, shoulder_v=.52, shoulder_r=.100,
                  belly_v=.87, belly_r=.315, waist=0.0, foot_r=.055,
                  mouth_style="straight", foot_style="straight", facets=0)},
    {"id": "G02", "name": "G02 · 敛口反喇叭",
     "intent": "口极细、足极张，中段更细；与花觚『口足皆张』反向",
     "base": dict(mouth_r=.055, neck_v=.16, shoulder_v=.28, shoulder_r=.095,
                  belly_v=.66, belly_r=.235, waist=.10, foot_r=.285,
                  mouth_style="straight", foot_style="splayed", facets=0)},
    {"id": "G03", "name": "G03 · 三段阶颈",
     "intent": "颈/肩/腹三处阶跃，肩部半径压到经典谱下限以下",
     "base": dict(mouth_r=.095, neck_v=.30, shoulder_v=.38, shoulder_r=.075,
                  belly_v=.60, belly_r=.300, waist=.02, foot_r=.070,
                  mouth_style="straight", foot_style="straight", facets=0)},
    {"id": "G04", "name": "G04 · 宽肩急收细足",
     "intent": "肩部很宽但足极细、腹部急收，与梅瓶丰肩收胫的缓收相反",
     "base": dict(mouth_r=.075, neck_v=.12, shoulder_v=.22, shoulder_r=.330,
                  belly_v=.36, belly_r=.325, waist=0.0, foot_r=.060,
                  mouth_style="straight", foot_style="straight", facets=0)},
]

RNG = np.random.default_rng(SEED)
JITTER = {"mouth_r": .020, "neck_v": .040, "shoulder_v": .045,
          "shoulder_r": .030, "belly_v": .055, "belly_r": .030,
          "waist": .020, "foot_r": .018}


def judge5(title: str, profile, cs, bounds, gen4_shapes) -> dict:
    v = ig.judge(title, profile, cs, bounds)
    shape = ig._resample(profile)
    d4, near4 = min((float(np.abs(shape - s).mean()), i)
                    for i, s in enumerate(gen4_shapes))
    v["J6_vs_gen4"] = {"min_l1": round(d4, 4),
                       "nearest_gen4_index": near4,
                       "threshold": GEN4_MIN}
    v["checks"]["J6_not_gen4_copy"] = d4 >= GEN4_MIN
    v["passed"] = all(v["checks"].values())
    return v


def search_gen5(gen4_cases: list) -> dict:
    cs, bounds = ig.classic_shapes(), ig.classic_bounds()
    gen4_shapes = [ig._resample(c["profile"]) for c in gen4_cases]
    pool, winners, rejected = [], [], []
    for it in INTENTS5:
        hits, intent_pool = [], []
        for _ in range(PER_INTENT):
            p = dict(it["base"])
            for k, amp in JITTER.items():
                p[k] = float(p[k] + RNG.normal(0, amp))
            p["facets"] = int(it["base"]["facets"])
            p["mouth_style"] = it["base"]["mouth_style"]
            p["foot_style"] = it["base"]["foot_style"]
            prof = fg.profile_from_params(p, 60)
            v = judge5(it["name"], prof, cs, bounds, gen4_shapes)
            row = {"intent": it, "params": p, "profile": prof, "verdict": v}
            pool.append(row); intent_pool.append(row)
            if v["passed"]:
                hits.append(row)
        rank = lambda r: (-len(r["verdict"]["out_of_range"]),
                          -r["verdict"]["shape_l1"],
                          -r["verdict"]["J6_vs_gen4"]["min_l1"])
        hits.sort(key=rank)
        intent_pool.sort(key=rank)
        if hits:
            winners.append({"intent": it, "row": hits[0],
                            "n_pass": len(hits)})
        else:
            best = intent_pool[0]
            rejected.append({
                "intent": it, "row": best,
                "failed_checks": [k for k, ok in
                                  best["verdict"]["checks"].items() if not ok],
                "note": ("该结构意图在 %d 次抖动内没有一件过全部 6 条判据；"
                         "**不补第 4 件凑数**，最优候选另库存疑"
                         % PER_INTENT),
            })
    reject = {}
    for r in pool:
        for k, ok in r["verdict"]["checks"].items():
            if not ok:
                reject[k] = reject.get(k, 0) + 1
    shapes = [ig._resample(w["row"]["profile"]) for w in winners]
    ds = [float(np.abs(shapes[i] - shapes[j]).mean())
          for i in range(len(shapes)) for j in range(i + 1, len(shapes))]
    return {"seed": SEED, "per_intent": PER_INTENT,
            "pool_size": len(pool), "accepted": len(winners),
            "intents_attempted": len(INTENTS5),
            "rejected_intents": rejected,
            "accept_rate": round(len(winners) / max(len(pool), 1), 4),
            "reject_reasons": reject, "winners": winners,
            "J6_threshold": GEN4_MIN,
            "cohort": {"mean_l1": round(float(np.mean(ds)), 4) if ds else 0,
                       "min_l1": round(float(np.min(ds)), 4) if ds else 0,
                       "passed": bool(ds) and
                                 float(np.mean(ds)) >= ig.COHORT_MIN},
            "bounds": bounds}


def gen5_cases(search: dict) -> list:
    out = []
    for w in search["winners"]:
        it, row, v = w["intent"], w["row"], w["row"]["verdict"]
        out.append({
            "key": it["id"].lower(), "title": it["name"],
            "class": "创新轨 · gen5", "meta": it["intent"],
            "source_note": ("程序化创新 gen5（反例约束 v4 + J6 新判据，"
                            "seed %d）｜ 形状 L1 %.4f · 越界 %d 维 · "
                            "距 gen4 %.4f ｜ 生成推断剖面，非实测"
                            % (SEED, v["shape_l1"],
                               len(v["out_of_range"]),
                               v["J6_vs_gen4"]["min_l1"])),
            "interp": "catmull", "rows": 30, "seg": 48,
            "facets": int(row["params"]["facets"]),
            "profile": fg.profile_from_params(row["params"], 30),
            "inner_wall": {"wall_ratio": .035}, "tube_extras": False,
            "pattern": True, "track": "gen5", "generation": 5,
            "innovation_verdict": v, "intent": it,
        })
    return out


def wall_png(cases: list, out: str, rejected: list | None = None) -> str:
    font = ImageFont.truetype(
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc", 17)
    small = ImageFont.truetype(
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc", 12)
    CW, CH, cols = 280, 340, 4
    W, H = CW * cols, CH + 92
    im = Image.new("RGB", (W, H), (250, 249, 245))
    d = ImageDraw.Draw(im)
    d.text((14, 12), "v3.3 · gen5 创新谱系（v4 反例约束 + J6 新判据筛选后）",
           fill=(32, 36, 42), font=font)
    # 通过的在前，未过判据的最优候选照画但**标存疑、不进成果册**
    grid = [(c["title"], c["profile"], c["innovation_verdict"], False)
            for c in cases]
    for rj in (rejected or []):
        grid.append((rj["intent"]["name"], rj["row"]["profile"],
                     rj["row"]["verdict"], True))
    for i, (title, pr, v, suspect) in enumerate(grid[:4]):
        x, y = i * CW, 58
        d.rectangle([x + 5, y, x + CW - 5, y + CH - 8],
                    fill=(255, 255, 255), outline=(227, 230, 224))
        cx, top, bot = x + CW / 2, y + 28, y + CH - 70
        h = bot - top
        rmax = max(r for _, r in pr) or 1
        sc = min(80 / rmax, h)
        left = [(cx - r * sc, top + vv * h) for vv, r in pr]
        right = [(cx + r * sc, top + vv * h) for vv, r in pr]
        poly = left + right[::-1]
        d.line(poly + [poly[0]],
               fill=(150, 156, 166) if suspect else (43, 48, 56), width=2)
        d.line([(cx, y + 20), (cx, y + CH - 60)],
               fill=(201, 79, 61), width=1)
        d.text((x + 10, y + CH - 56),
               title + ("（未过判据 · 存疑）" if suspect else ""),
               fill=(192, 57, 43) if suspect else (34, 38, 44), font=small)
        d.text((x + 10, y + CH - 38),
               "L1 %.4f ｜ 越界 %d ｜ 距gen4 %.3f" %
               (v["shape_l1"], len(v["out_of_range"]),
                v["J6_vs_gen4"]["min_l1"]),
               fill=(59, 110, 168), font=small)
        d.text((x + 10, y + CH - 20),
               ("未通过：%s" % "/".join(k for k, ok in
                                        v["checks"].items() if not ok))[:20]
               if suspect else "判据 6/6 全绿",
               fill=(107, 114, 128), font=small)
    d.text((14, H - 18),
           "J6：与 gen4 最小形状 L1 ≥ 0.12，防止把「推进」做成抖动复制 ｜ 4 意图仅 %d 过，不凑第 4 件" % len(cases),
           fill=(192, 57, 43), font=small)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    im.save(out)
    return out


def divergence_v4(search: dict) -> dict:
    cs, bounds = ig.classic_shapes(), ig.classic_bounds()
    gen4 = ig.gen4_cases(ig.search_gen4())
    g4shapes = [ig._resample(c["profile"]) for c in gen4]
    # 分歧③：AI 按 v4 反例约束画的线稿，是否真满足了数字
    p = os.path.join(ASSETS, V4_LINEART)
    if os.path.exists(p):
        prof = ai_art.profile_from_lineart(p)
        v = judge5("AI 按 v4 重画", prof["profile"], cs, bounds, g4shapes)
        d3 = {"verdict": v,
              "conflicts": [k for k, ok in v["checks"].items() if not ok],
              "accepted": v["passed"],
              "note": ("v4 写了「上一版最大腹径 0.322 不要重犯」，"
                       "本轮实测 %.3f，是否照做如实记" %
                       v["features"]["v_max"])}
    else:
        d3 = {"accepted": None, "note": "AI 资产未生成，不预填结论"}
    # 分歧④：AI 评议 gen5 是否又把 4 件收敛成一张脸
    q = os.path.join(ASSETS, V4_CRITIC)
    if os.path.exists(q):
        cells = v32._extract_4cell(q)
        shapes = [ig._resample(x) for x in cells]
        ds = [float(np.abs(shapes[i] - shapes[j]).mean())
              for i in range(4) for j in range(i + 1, 4)]
        g5shapes = [ig._resample(c["profile"])
                    for c in gen5_cases(search)]
        g5ds = [float(np.abs(g5shapes[i] - g5shapes[j]).mean())
                for i in range(len(g5shapes))
                for j in range(i + 1, len(g5shapes))]
        ai_mean, g5_mean = float(np.mean(ds)), float(np.mean(g5ds))
        conf = []
        if ai_mean < g5_mean * .65:
            conf.append("族内离散度 %.4f → %.4f（又被收敛）" %
                        (g5_mean, ai_mean))
        d4 = {"gen5_mean_l1": round(g5_mean, 4),
              "ai_mean_l1": round(ai_mean, 4),
              "gen5_out_dims": sum(len(c["innovation_verdict"]["out_of_range"])
                                   for c in gen5_cases(search)),
              "ai_out_dims": sum(len(v["out_of_range"]) for v in
                                 (judge5("c%d" % i, cells[i], cs, bounds,
                                         g4shapes) for i in range(4))),
              "conflicts": conf, "accepted": len(conf) == 0,
              "note": "B23 第三次重演检验；收敛则判不采纳"}
    else:
        d4 = {"accepted": None, "note": "AI 评议资产未生成，不预填结论"}
    return {"divergence_3": d3, "divergence_4": d4,
            "quarantine": [V4_LINEART, V4_CRITIC],
            "rule": ("分歧连同数值证据另库存疑，不删不覆盖不合并；"
                     "程序化 gen5 是真实过判据的成果，不依赖 AI 是否照做"),
            "declaration": "同口径 30 点重采样、各自 rmax 归一后只比形状"}


def provenance() -> dict:
    meta = {
        V4_LINEART: {"seed": 14, "kind": "Text2Image(v4 反例约束)",
                     "url": "http://yb.woa.com/AWl04Wdk4L9", "gen_id": "c8eb4f7450ba",
                     "role": "分歧③证据"},
        V4_CRITIC: {"seed": 7, "kind": "Image2Image(gen5 谱系墙)",
                    "url": "http://yb.woa.com/CYipOwDbYEU", "gen_id": "9d6e125ed530",
                    "role": "分歧④证据"},
        V4_XIANG: {"seed": 10, "kind": "Text2Image",
                   "url": "http://yb.woa.com/G9pjztvzBqA", "gen_id": "20578d64a591",
                   "role": "gen5 G01 象层（只证象不立规）"},
    }
    out = {}
    for n, m in meta.items():
        p = os.path.join(ASSETS, n)
        if not os.path.exists(p):
            continue
        with Image.open(p) as im:
            size = list(im.size)
        out[n] = {**m, "sha256": _sha(p), "size": size,
                  "frozen_on_disk": True,
                  "declaration": "生成推断 · AI 线稿/评议/象层，非实测非真迹"}
    return out


def build(with_ai: bool = True) -> dict:
    g4 = ig.gen4_cases(ig.search_gen4())
    s = search_gen5(g4)
    cases = gen5_cases(s)
    os.makedirs(ASSETS, exist_ok=True)
    os.makedirs(FORMS, exist_ok=True)
    wall = wall_png(cases, os.path.join(ASSETS, "gen5_创新谱系墙.png"),
                    s["rejected_intents"])
    with open(os.path.join(ROOT, "examples/v32/forms/v32.manifest.json"),
              encoding="utf-8") as f:
        v32m = json.load(f)
    evo = prompt_evolution(s["bounds"], v32m["divergence"])
    div = divergence_v4(s) if with_ai else {
        "divergence_3": {"accepted": None, "note": "AI 未接入"},
        "divergence_4": {"accepted": None, "note": "AI 未接入"},
        "quarantine": [], "rule": "AI 未接入，不预填结论",
        "declaration": ""}
    man = {
        "version": "3.3-gen5", "user_directive": "继续推进",
        "prompt_evolution": evo,
        "criteria": {**{k: v for k, v in v32m["criteria"].items()
                        if k != "bounds"},
                     "J6": "与 gen4 最小形状 L1 ≥ %.2f（防抖动复制）" % GEN4_MIN,
                     "bounds": s["bounds"]},
        "gen5": {
            "cases": [{"key": c["key"], "title": c["title"],
                       "intent": c["intent"]["intent"],
                       "shape_l1": c["innovation_verdict"]["shape_l1"],
                       "out_dims": [x["dim"] for x in
                                    c["innovation_verdict"]["out_of_range"]],
                       "J6_min_l1": c["innovation_verdict"]["J6_vs_gen4"]["min_l1"],
                       "facets": c["facets"]} for c in cases],
            "pool_size": s["pool_size"], "accept_rate": s["accept_rate"],
            "intents_attempted": s["intents_attempted"],
            "intents_passed": len(cases),
            "rejected_intents": [
                {"id": r["intent"]["id"], "name": r["intent"]["name"],
                 "failed_checks": r["failed_checks"], "note": r["note"]}
                for r in s["rejected_intents"]],
            "reject_reasons": s["reject_reasons"], "cohort": s["cohort"],
            "seed": SEED, "wall": os.path.relpath(wall, ROOT),
            "no_padding_note": ("4 个结构意图只有 %d 个过全部 6 条判据；"
                                "**不补第 4 件凑数**，最优候选另库存疑"
                                % len(cases)),
        },
        "divergence": div, "provenance": provenance() if with_ai else {},
        "declaration": ("gen5 为程序化生成推断剖面；AI 意见与判据冲突时"
                        "不采纳并留档；不宣称审美提升"),
    }
    with open(os.path.join(FORMS, "v33_gen5.manifest.json"), "w",
              encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    return {"manifest": man, "search": s, "cases": cases,
            "wall": os.path.relpath(wall, ROOT)}


if __name__ == "__main__":
    r = build(with_ai=False)
    m = r["manifest"]
    print("prompt", [x["version"] for x in m["prompt_evolution"]])
    print("pool", m["gen5"]["pool_size"], "accepted",
          len(m["gen5"]["cases"]), "rate", m["gen5"]["accept_rate"])
    for c in m["gen5"]["cases"]:
        print("  %-6s L1 %.4f out %d J6 %.4f" %
              (c["key"], c["shape_l1"], len(c["out_dims"]), c["J6_min_l1"]))
    print("cohort", m["gen5"]["cohort"])
