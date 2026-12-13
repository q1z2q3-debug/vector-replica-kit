#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
innovation_gate.py — v3.2：按闸门正式启动创新轨（用户选 A）

方案 A 的 next 写明：「闸门解锁 → **定义创新判据（不在经典谱内）** →
启动 gen4 → 分歧留档」。所以本轮第一件事不是又造几件器，
而是先把「什么算创新」写成**机器可判定的规则**——
否则就会重蹈 B22：起几个经典器型名、改改参数，又当成原创。

五条硬判据（全部只比**形状**，先各自按 rmax 归一，口径无关）：
  J1 name_clean        标题不含经典器型名词表
  J2 shape_distance    与 14 件经典的最小 L1 ≥ 0.10（防「参数微调冒充原创」）
  J3 feature_novelty   5 维特征向量至少 2 维越出经典谱 [min,max]±margin
  J4 structural_intent 落在经典谱未占结构区（由 J3 的越界方向显式命名）
  J5 cohort_diversity  gen4 一批两两 L1 均值 ≥ 0.08、无 identical pair
                       （防 B23：被 AI 收敛成同一张脸）

对 v3.0 的 11 件习作：**转「在研」= 进受理队列并留裁决**，
不等于升格为创新成果。名字是经典名的归位、形状太近的存疑，
都如实记录。两仓并排、不覆盖不合并的口径继续生效。
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import classical_forms as cf   # noqa: E402
import form_grammar as fg      # noqa: E402
import v30_loop                # noqa: E402

N_SAMPLE = 60
DIST_MIN = 0.10
NOVELTY_DIMS_MIN = 2
MARGIN = 0.02
COHORT_MIN = 0.08

# 经典器型名词表：出现即判「归位」，不进创新轨成果
CLASSIC_NAMES = [
    "大缸", "龙缸", "缸", "梅瓶", "玉壶春", "天球", "蒜头", "观音",
    "胆瓶", "花觚", "觚", "橄榄", "赏瓶", "将军罐", "葫芦", "六方",
    "八方", "棱瓶", "尊", "罐", "水洗", "菩提", "壶", "执壶", "渣斗",
    "凤尾", "棒槌", "梅瓶",
]

FEATURES = ["v_max", "mouth", "foot", "waist", "shoulder"]


def _resample(profile, n=N_SAMPLE) -> np.ndarray:
    """任意长度剖面 → n 点；先按各自 rmax 归一，**只比形状不比绝对尺度**。

    经典谱 r 按器高归一（rmax≈0.26~0.37），v3.0 语法 r 是另一套尺度，
    绝对 r/H 不可直接比（第 26 轮口径教训）。
    """
    v = np.array([a for a, _ in profile], dtype=float)
    r = np.array([b for _, b in profile], dtype=float)
    o = np.argsort(v)
    uv, idx = np.unique(v[o], return_index=True)
    ur = r[o][idx]
    rr = np.interp(np.linspace(0, 1, n), uv, ur)
    rr = np.maximum(rr, 1e-6)
    return rr / rr.max()


def feature_vec(shape: np.ndarray) -> dict:
    n = len(shape)
    imax = int(np.argmax(shape))
    mid = shape[int(n * .46):int(n * .56)]
    return {
        "v_max": round(float(imax / (n - 1)), 4),
        "mouth": round(float(shape[0]), 4),
        "foot": round(float(shape[-1]), 4),
        "waist": round(float(1.0 - float(mid.min())), 4),
        "shoulder": round(float(shape[int(n * .30)]), 4),
    }


def classic_shapes() -> list:
    out = []
    for f in cf.all_classical():
        out.append({"key": f["key"], "title": f["title"],
                    "shape": _resample(f["profile"]),
                    "vec": feature_vec(_resample(f["profile"]))})
    return out


def classic_bounds() -> dict:
    cs = classic_shapes()
    b = {}
    for k in FEATURES:
        vals = [c["vec"][k] for c in cs]
        b[k] = [round(min(vals) - MARGIN, 4),
                round(max(vals) + MARGIN, 4)]
    return b


def distance(shape: np.ndarray, cs: list) -> tuple:
    ds = sorted((float(np.abs(shape - c["shape"]).mean()), c["key"])
                for c in cs)
    return round(ds[0][0], 4), ds[0][1], round(ds[1][0], 4)


def judge(title: str, profile: list, cs=None, bounds=None) -> dict:
    """单件创新判据裁决，全部可复算。"""
    cs = cs or classic_shapes()
    bounds = bounds or classic_bounds()
    shape = _resample(profile)
    vec = feature_vec(shape)
    d, near, d2 = distance(shape, cs)
    hit = [n for n in CLASSIC_NAMES if n in title]
    out_of = []
    for k in FEATURES:
        lo, hi = bounds[k]
        if vec[k] < lo or vec[k] > hi:
            out_of.append({"dim": k, "value": vec[k],
                           "classic_range": [lo, hi],
                           "side": "低" if vec[k] < lo else "高"})
    checks = {
        "J1_name_clean": len(hit) == 0,
        "J2_shape_distance": d >= DIST_MIN,
        "J3_feature_novelty": len(out_of) >= NOVELTY_DIMS_MIN,
        "J4_structural_intent": len(out_of) >= NOVELTY_DIMS_MIN and d >= DIST_MIN,
    }
    return {
        "title": title, "shape_l1": d, "nearest_classic": near,
        "second_distance": d2, "features": vec,
        "classic_names_hit": hit, "out_of_range": out_of,
        "checks": checks,
        "passed": all(checks.values()),
        "sha256": hashlib.sha256(
            json.dumps([round(float(x), 5) for x in shape],
                       ensure_ascii=False).encode()).hexdigest(),
    }


# ---------------- 对 v3.0 的 11 件习作做受理裁决 ----------------
def review_v30_intake() -> dict:
    """转「在研」= 进受理队列 + 留裁决；**不是**升格为创新成果。"""
    with open(os.path.join(ROOT, "examples/v30/forms/registry_v30.json"),
              encoding="utf-8") as fh:
        reg = json.load(fh)
    innovation_keys = {"tianqiu", "danliu", "shuanggu", "guanyin",
                       "suantou", "huagu", "ruijian", "ganlan",
                       "huagu_g2", "suantou_g2", "ai_guided_v3"}
    cs, bounds = classic_shapes(), classic_bounds()
    out = []
    for c in reg["cases"]:
        if c["key"] not in innovation_keys:
            continue
        v = judge(c["title"], c["profile"], cs, bounds)
        if v["classic_names_hit"]:
            status = "归位经典轨"
            reason = "标题命中经典器型名：" + "/".join(v["classic_names_hit"])
        elif not v["passed"]:
            status = "另库存疑"
            reason = "形状距最近经典仅 %.4f（<%s）或越界维度不足" % (
                v["shape_l1"], DIST_MIN)
        else:
            status = "受理通过"
            reason = "判据全绿"
        out.append({"key": c["key"], "title": c["title"],
                    "status": status, "reason": reason,
                    "shape_l1": v["shape_l1"],
                    "nearest_classic": v["nearest_classic"],
                    "checks": v["checks"],
                    "out_of_range_dims": [x["dim"] for x in v["out_of_range"]]})
    counts = {}
    for x in out:
        counts[x["status"]] = counts.get(x["status"], 0) + 1
    return {
        "intake_state": "under_review",
        "previous_state": "pending（v3.1 挂起待启）",
        "note": ("按方案 A 从「挂起」转为「在研」；转状态 ≠ 升格成果。"
                 "11 件全部进受理队列并留裁决，两仓并排、不覆盖不合并"),
        "items": out, "counts": counts, "total": len(out),
        "admitted_as_innovation": counts.get("受理通过", 0),
    }


# ---------------- gen4：往经典谱未占区定向搜索 ----------------
INTENTS = [
    {"id": "N01", "name": "N01 · 倒肩反鼓",
     "intent": "最大径极靠下(v>0.78)，上部细收，与梅瓶/玉壶春的肩位相反",
     "base": dict(mouth_r=.085, neck_v=.30, shoulder_v=.50, shoulder_r=.115,
                  belly_v=.84, belly_r=.30, waist=0.0, foot_r=.10,
                  mouth_style="straight", foot_style="straight", facets=0)},
    {"id": "N02", "name": "N02 · 双峰深束",
     "intent": "上下双鼓 + 极深束腰，束腰深度超出经典谱（葫芦/花觚之外）",
     "base": dict(mouth_r=.20, neck_v=.10, shoulder_v=.26, shoulder_r=.30,
                  belly_v=.72, belly_r=.31, waist=.17, foot_r=.22,
                  mouth_style="petal", foot_style="splayed", facets=0)},
    {"id": "N03", "name": "N03 · 阔口锥收",
     "intent": "口极大而足极小、近单调锥收，经典谱里没有敞口锥体",
     "base": dict(mouth_r=.29, neck_v=.07, shoulder_v=.16, shoulder_r=.29,
                  belly_v=.30, belly_r=.28, waist=0.0, foot_r=.09,
                  mouth_style="flared", foot_style="recessed", facets=0)},
    {"id": "N04", "name": "N04 · 颈肩阶跃",
     "intent": "极细长颈后肩部陡然外扩，形成阶跃节奏（非经典溜肩/丰肩渐变）",
     "base": dict(mouth_r=.075, neck_v=.34, shoulder_v=.40, shoulder_r=.33,
                  belly_v=.62, belly_r=.33, waist=0.0, foot_r=.11,
                  mouth_style="straight", foot_style="straight", facets=6)},
]

RNG = np.random.default_rng(20261212)
JITTER = {"mouth_r": .022, "neck_v": .045, "shoulder_v": .05,
          "shoulder_r": .035, "belly_v": .06, "belly_r": .035,
          "waist": .025, "foot_r": .022}


def search_gen4(per_intent: int = 120) -> dict:
    """每个结构意图附近抖动采样 → 判据筛选 → 取最优 1 件。

    候选池规模 / 接受率 / 被拒原因分布全部留档（过程即资产）。
    """
    cs, bounds = classic_shapes(), classic_bounds()
    pool, accepted = [], []
    for it in INTENTS:
        hits = []
        for _ in range(per_intent):
            p = dict(it["base"])
            for k, amp in JITTER.items():
                p[k] = float(p[k] + RNG.normal(0, amp))
            p["facets"] = int(it["base"]["facets"])
            p["mouth_style"] = it["base"]["mouth_style"]
            p["foot_style"] = it["base"]["foot_style"]
            prof = fg.profile_from_params(p, 60)
            v = judge(it["name"], prof, cs, bounds)
            row = {"intent": it["id"], "params": p, "profile": prof,
                   "verdict": v}
            pool.append(row)
            if v["passed"]:
                hits.append(row)
        # 取「越界维度多、且形状离经典最远」的一件，而不是随机第一件
        hits.sort(key=lambda r: (-len(r["verdict"]["out_of_range"]),
                                 -r["verdict"]["shape_l1"]))
        if hits:
            accepted.append({"intent": it, "row": hits[0],
                             "n_pass": len(hits)})
    reject = {}
    for r in pool:
        for k, ok in r["verdict"]["checks"].items():
            if not ok:
                reject[k] = reject.get(k, 0) + 1
    return {
        "seed": 20261212, "per_intent": per_intent,
        "pool_size": len(pool), "accepted": len(accepted),
        "accept_rate": round(len(accepted) / max(len(pool), 1), 4),
        "reject_reasons": reject,
        "winners": accepted,
        "bounds": bounds,
        "thresholds": {"DIST_MIN": DIST_MIN,
                       "NOVELTY_DIMS_MIN": NOVELTY_DIMS_MIN,
                       "MARGIN": MARGIN, "COHORT_MIN": COHORT_MIN},
        "classic_names": CLASSIC_NAMES,
    }


def cohort_check(search: dict) -> dict:
    """J5：gen4 一批不能被收敛成同一张脸（B23 教训延续）。"""
    shapes = [_resample(w["row"]["profile"]) for w in search["winners"]]
    ds = [float(np.abs(shapes[i] - shapes[j]).mean())
          for i in range(len(shapes)) for j in range(i + 1, len(shapes))]
    return {
        "pairs": len(ds),
        "mean_l1": round(float(np.mean(ds)), 4) if ds else 0.0,
        "min_l1": round(float(np.min(ds)), 4) if ds else 0.0,
        "passed": bool(ds) and float(np.mean(ds)) >= COHORT_MIN
                  and float(np.min(ds)) > 1e-6,
        "note": "同口径形状归一；防 AI 评议把创新收敛成一张脸",
    }


def gen4_cases(search: dict) -> list:
    out = []
    for w in search["winners"]:
        it, row, v = w["intent"], w["row"], w["row"]["verdict"]
        out.append({
            "key": it["id"].lower(), "title": it["name"],
            "class": "创新轨 · gen4",
            "meta": it["intent"],
            "source_note": ("程序化创新（经典谱未占区定向搜索，seed 20261212）"
                            " ｜ 形状 L1 %.4f · 越界 %d 维 ｜ 生成推断剖面，非实测"
                            % (v["shape_l1"], len(v["out_of_range"]))),
            "interp": "catmull", "rows": 30, "seg": 48,
            "facets": int(row["params"]["facets"]),
            "profile": fg.profile_from_params(row["params"], 30),
            "inner_wall": {"wall_ratio": 0.035},
            "tube_extras": False, "pattern": True,
            "track": "innovation", "generation": 4,
            "innovation_verdict": v, "intent": it,
        })
    return out


def wall_png(cases: list, out: str) -> str:
    """gen4 谱系墙：精确轮廓，交给 AI 评议的输入底图。"""
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-microhei.ttc", 17)
    small = ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-microhei.ttc", 12)
    CW, CH, cols = 280, 340, 4
    rows = max(1, math.ceil(len(cases) / cols))
    W, H = CW * cols, CH * rows + 92
    im = Image.new("RGB", (W, H), (250, 249, 245))
    d = ImageDraw.Draw(im)
    d.text((14, 12), "v3.2 · gen4 创新谱系（经典谱未占区定向搜索，判据筛选后）",
           fill=(32, 36, 42), font=font)
    for i, c in enumerate(cases):
        x, y = (i % cols) * CW, 58 + (i // cols) * CH
        d.rectangle([x + 5, y, x + CW - 5, y + CH - 8],
                    fill=(255, 255, 255), outline=(227, 230, 224))
        pr = c["profile"]
        cx, top, bot = x + CW / 2, y + 28, y + CH - 70
        h = bot - top
        rmax = max(r for _, r in pr) or 1
        sc = min(80 / rmax, h)
        left = [(cx - r * sc, top + v * h) for v, r in pr]
        right = [(cx + r * sc, top + v * h) for v, r in pr]
        poly = left + right[::-1]
        d.line(poly + [poly[0]], fill=(43, 48, 56), width=2)
        d.line([(cx, y + 20), (cx, y + CH - 60)],
               fill=(201, 79, 61), width=1)
        v = c["innovation_verdict"]
        d.text((x + 10, y + CH - 56), c["title"], fill=(34, 38, 44),
               font=small)
        d.text((x + 10, y + CH - 38), "距最近经典 %.4f ｜ 越界 %d 维" %
               (v["shape_l1"], len(v["out_of_range"])),
               fill=(59, 110, 168), font=small)
        d.text((x + 10, y + CH - 20), c["intent"]["intent"][:18],
               fill=(107, 114, 128), font=small)
    d.text((14, H - 18), "判据：J1 名字不含经典器型名 · J2 形状 L1≥0.10 · J3 越界≥2 维 · J5 族内不收敛",
           fill=(192, 57, 43), font=small)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    im.save(out)
    return out


def build() -> dict:
    intake = review_v30_intake()
    search = search_gen4()
    cohort = cohort_check(search)
    cases = gen4_cases(search)
    os.makedirs(os.path.join(ROOT, "examples/v32/assets"), exist_ok=True)
    wall = wall_png(cases, os.path.join(
        ROOT, "examples/v32/assets/gen4_创新谱系墙.png"))
    return {"intake": intake, "search": search, "cohort": cohort,
            "cases": cases, "wall": os.path.relpath(wall, ROOT),
            "classical_bounds": search["bounds"],
            "declaration": ("创新判据由经典谱反推，形状比较先各自 rmax 归一；"
                            "gen4 为生成推断剖面，非实测非真迹")}


if __name__ == "__main__":
    r = build()
    i, s, c = r["intake"], r["search"], r["cohort"]
    print("intake", i["total"], i["counts"], "admitted", i["admitted_as_innovation"])
    for x in i["items"]:
        print("  %-16s %-8s L1=%.4f near=%s" %
              (x["key"], x["status"], x["shape_l1"], x["nearest_classic"]))
    print("pool", s["pool_size"], "accepted", s["accepted"],
          "rate", s["accept_rate"], "reject", s["reject_reasons"])
    for w in s["winners"]:
        v = w["row"]["verdict"]
        print("  %-14s L1=%.4f out=%d %s" %
              (w["intent"]["id"], v["shape_l1"],
               len(v["out_of_range"]),
               [x["dim"] for x in v["out_of_range"]]))
    print("cohort", c)
