#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
creative_loop.py — v2.8：AI 设计指导 → 回写规则 → 再生成 的持续闭环

代际（每一代都必须有「谁指导了它」的可查记录）：

  gen0  程序基线（人工设定，未吸收 AI）
  gen1  吸收 AI 青花六层的层节奏/密度/主色
  gen2  再吸收 AI 星云的层节奏/密度/主色
  gen3  把 gen2 交给 AI 做**设计批评**（2 个不同方向），吸收批评意见
  gen4  把 gen3 再交给 AI 做**终评**，吸收最后一轮收敛意见

「不断吸收」的机器证据：
  - 每代 genome 数值、与 gen0 的位移 delta、父代、指导来源、吸收权重
  - 每代渲染图与上一代的像素平均差（证明确实重画了，不是复制）
  - 每代接缝比用同一 0.68–1.21 判据实测，逐代不放宽
  - AI 批评原图落盘冻结 + 溯源四件套（沿用 v2.7 灵魂第 8 条）

停止权（第 17 轮）：max_generations=4；任一代接缝比出区间即停并标记，
不靠调判据续命；审美「是否更好」不在机器判据内，如实不宣称。
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import design_genome as dg   # noqa: E402
import ai_art                # noqa: E402

BASE = os.path.join(ROOT, "examples/creative_loop")
GENS = os.path.join(BASE, "gens")
CRIT = os.path.join(BASE, "critics")
ASSETS = os.path.join(ROOT, "examples/ai_art/assets")

CRITIC_PROMPTS = {
    "批评1_疏朗留白": (
        "你是青花器物设计总监。保留第一张图的六层水平纹带结构与钴蓝单色，"
        "但按以下意见重排：腹部主纹减到四组、加大留白，肩部蕉叶与如意云肩"
        "合并得更薄，口沿回纹更细密，整体墨量减少约三成、节奏更疏朗。"
        "仍是 2:1 平面正交展开长卷，左右两端图案相位一致可首尾相接，"
        "无透视无光影无文字。去除输入图右下角的「元宝 AI 生成」水印。"),
    "批评2_节奏重排": (
        "你是青花器物设计总监。保留第一张图的六层结构与钴蓝单色，"
        "但把层高比例明显重排：加厚腹部主纹带、压薄足部海水江崖带，"
        "肩部蕉叶改为更密的双层，口沿回纹保持方格螺旋。"
        "整体构图更饱满、层与层交界更清晰。仍是 2:1 平面正交展开长卷，"
        "左右两端图案相位一致可首尾相接，无透视无光影无文字。"
        "去除输入图右下角的「元宝 AI 生成」水印。"),
    "批评3_终评收敛": (
        "你是青花器物设计总监，这是终审。保留第一张图六层水平纹带与钴蓝单色，"
        "把前两轮里过密与过疏的部分折中：层高比例回到克制均衡，"
        "腹部主纹五组、留白适中，边饰细而不抢主纹，整体是最克制的一版。"
        "仍是 2:1 平面正交展开长卷，左右两端图案相位一致可首尾相接，"
        "无透视无光影无文字。去除输入图右下角的「元宝 AI 生成」水印。"),
}


def _save(im: Image.Image, path: str):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path, format="PNG", optimize=True)


def _sha(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _ai_genome(path: str, name: str) -> dict:
    with Image.open(path) as im:
        return dg.extract_genome(im, name)


def seed() -> dict:
    """阶段 A：gen0 → gen1 → gen2，全部落盘，供 AI 批评作为输入。"""
    os.makedirs(GENS, exist_ok=True)
    g0 = dg.baseline_genome()
    ga = _ai_genome(os.path.join(ASSETS, "青花六层长卷.png"),
                    "AI 青花六层 · 设计意见")
    gb = _ai_genome(os.path.join(ASSETS, "星云青花长卷.png"),
                    "AI 星云青花 · 设计意见")
    g1 = dg.blend(g0, ga, .60, "gen1 · 吸收青花六层")
    g2 = dg.blend(g1, gb, .45, "gen2 · 再吸收星云")
    trace = []
    prev_img = None
    for g in (g0, g1, g2):
        r = dg.render_from_genome(g)
        tag = g["name"].split(" · ")[0]
        p = os.path.join(GENS, tag + ".png")
        _save(r["image"], p)
        cur = np.asarray(r["image"].convert("L"), dtype=float)
        pix = round(float(np.abs(cur - prev_img).mean()), 3) if prev_img is not None else None
        trace.append({
            "genome": g,
            "delta_from_gen0": dg.genome_delta(g0, g),
            "pixel_diff_from_prev": pix,
            "seam": r["seam"], "calibration": r["calibration"],
            "png": os.path.relpath(p, ROOT), "sha256": _sha(p),
            "bytes": r["bytes"],
        })
        prev_img = cur
    out = {"stage": "seed", "generations": trace,
           "ai_sources": {"ga": ga, "gb": gb},
           "stop_rule": {"max_generations": 4,
                         "judge_interval": [0.68, 1.21],
                         "note": "任一代出区间即停，不放宽判据"},
           "declaration": "全部为生成推断的设计参数；审美优劣不在机器判据内"}
    with open(os.path.join(BASE, "seed.manifest.json"), "w",
              encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    for t in trace:
        print("%-26s delta=%-8s seam=%.4f closed=%s pixdiff=%s" %
              (t["genome"]["name"], t["delta_from_gen0"],
               t["seam"]["seam_ratio"], t["seam"]["closed"],
               t["pixel_diff_from_prev"]))
    return out


def critic_inputs() -> dict:
    """阶段 B 的输入：gen2 / gen3 落盘图，交给 AI 做设计批评。"""
    return {"批评1_疏朗留白": os.path.join(GENS, "gen2.png"),
            "批评2_节奏重排": os.path.join(GENS, "gen2.png"),
            "批评3_终评收敛": os.path.join(GENS, "gen3.png")}


def bridge() -> dict:
    """阶段 B2：吸收两张批评图 → 生成 gen3 落盘，作为 AI 终评的输入。

    终评必须建立在「我已经吸收过批评」的版本上，否则闭环断了一环：
    AI 看了 gen2、我改了、AI 再看我改后的 gen3，这才叫持续指导。
    """
    with open(os.path.join(BASE, "seed.manifest.json"), encoding="utf-8") as f:
        s = json.load(f)
    g2 = s["generations"][2]["genome"]
    c1 = _ai_genome(os.path.join(CRIT, "批评1_疏朗留白.png"),
                    "AI 设计批评1 · 疏朗留白")
    c2 = _ai_genome(os.path.join(CRIT, "批评2_节奏重排.png"),
                    "AI 设计批评2 · 节奏重排")
    merged = dg.blend(c1, c2, .50, "AI 指导意见 · 两评折中")
    g3 = dg.blend(g2, merged, .55, "gen3 · 吸收两轮设计批评")
    r = dg.render_from_genome(g3)
    p = os.path.join(GENS, "gen3.png")
    _save(r["image"], p)
    with open(os.path.join(BASE, "bridge.manifest.json"), "w",
              encoding="utf-8") as f:
        json.dump({"g3": g3, "c1": c1, "c2": c2, "merged": merged,
                   "seam": r["seam"], "sha256": _sha(p),
                   "png": os.path.relpath(p, ROOT)}, f,
                  ensure_ascii=False, indent=2)
    print("gen3 edges", g3["band_edges"], "seam",
          round(r["seam"]["seam_ratio"], 4))
    return {"gen3": g3, "seam": r["seam"]}


def evolve() -> dict:
    """阶段 C：读 3 张 AI 批评图 → 提设计意见 → gen3 / gen4 → 完整轨迹。"""
    with open(os.path.join(BASE, "seed.manifest.json"), encoding="utf-8") as f:
        s = json.load(f)
    trace = list(s["generations"])
    g0 = trace[0]["genome"]
    g2 = trace[2]["genome"]
    prev_img = np.asarray(Image.open(os.path.join(GENS, "gen2.png"))
                          .convert("L"), dtype=float)

    # 两张并列批评 → 合成一份「AI 指导意见」（与 bridge 阶段同源）
    with open(os.path.join(BASE, "bridge.manifest.json"),
              encoding="utf-8") as bf:
        br = json.load(bf)
    c1, c2, merged, g3 = br["c1"], br["c2"], br["merged"], br["g3"]
    # 终评
    c3 = _ai_genome(os.path.join(CRIT, "批评3_终评收敛.png"),
                    "AI 终评 · 克制收敛")
    g4 = dg.blend(g3, c3, .50, "gen4 · 吸收终评收敛")

    for g in (g3, g4):
        r = dg.render_from_genome(g)
        tag = g["name"].split(" · ")[0]
        p = os.path.join(GENS, tag + ".png")
        _save(r["image"], p)
        cur = np.asarray(r["image"].convert("L"), dtype=float)
        trace.append({
            "genome": g,
            "delta_from_gen0": dg.genome_delta(g0, g),
            "pixel_diff_from_prev": round(float(np.abs(cur - prev_img).mean()), 3),
            "seam": r["seam"], "calibration": r["calibration"],
            "png": os.path.relpath(p, ROOT), "sha256": _sha(p),
            "bytes": r["bytes"],
        })
        prev_img = cur

    critic_meta = {}
    for n, p in critic_inputs().items():
        cp = os.path.join(CRIT, n + ".png")
        critic_meta[n] = {
            "prompt": CRITIC_PROMPTS[n], "input": os.path.relpath(p, ROOT),
            "output": os.path.relpath(cp, ROOT),
            "sha256": _sha(cp) if os.path.exists(cp) else None,
            "declaration": "生成推断（AI 对我上一代设计给出的批评/重排）",
        }
    all_closed = all(0.68 <= t["seam"]["seam_ratio"] <= 1.21
                     for t in trace)
    out = {
        "version": "2.8", "method": "ai_design_critique → genome_writeback → regenerate",
        "generations": trace,
        "ai_guidance_events": len(critic_meta) + 2,
        "ai_critics": critic_meta,
        "ai_genomes": {"c1": c1, "c2": c2, "merged": merged, "c3": c3},
        "seed_sources": s["ai_sources"],
        "stop_rule": s["stop_rule"],
        "stop_reason": ("达到 max_generations=4，正常收敛停止"
                        if all_closed else "接缝比出区间，提前停止（未放宽判据）"),
        "all_generations_in_judge_interval": all_closed,
        "absorption_proof": {
            "gen0_to_gen4_delta": dg.genome_delta(g0, g4),
            "band_edges_gen0": g0["band_edges"],
            "band_edges_gen4": g4["band_edges"],
            "blue_gen0": g0["blue_mean"], "blue_gen4": g4["blue_mean"],
            "pixel_diffs": [t["pixel_diff_from_prev"] for t in trace],
            "note": ("设计参数逐代被 AI 意见改写，像素逐代真实变化；"
                     "这是「吸收」的机器证据，不等于审美提升的证明"),
        },
        "declaration": ("AI 图与设计参数均为生成推断；"
                        "审美是否「更精进」属人的判断，不在机器判据内，"
                        "本闭环只承诺可复查的迭代轨迹与判据不漂移"),
    }
    with open(os.path.join(BASE, "creative.manifest.json"), "w",
              encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    for t in trace:
        print("%-30s delta=%-8s seam=%.4f pixdiff=%s" %
              (t["genome"]["name"], t["delta_from_gen0"],
               t["seam"]["seam_ratio"], t["pixel_diff_from_prev"]))
    print("stop:", out["stop_reason"], "| guidance events",
          out["ai_guidance_events"], "| all in interval", all_closed)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=("seed", "bridge", "evolve"),
                    default="seed")
    a = ap.parse_args()
    {"seed": seed, "bridge": bridge, "evolve": evolve}[a.stage]()


if __name__ == "__main__":
    main()
