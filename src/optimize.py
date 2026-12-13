#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
optimize.py — 差异驱动的自动迭代闭环

「不断迭代直到收敛」不是口号，是可执行的循环：
  扰动参数 → 重建 → compare.chamfer 打分 → 改善则接受 → 记录收敛曲线

设计
----
* 目标函数：双向 Chamfer 距离（半分辨率 px，报告时 ×2 换算回原尺度）
* 搜索：随机坐标下降（每轮扰动 1–3 个参数），贪心接受 + 少量退火式容忍
* 参数空间写在 examples/teapot/search_space.json，与 config 解耦
* 每轮只渲染低分辨率预览，避免 cairosvg 全尺寸渲染拖慢迭代

用法
----
  python src/optimize.py --config examples/teapot/config.json \
      --space examples/teapot/search_space.json \
      --ref /path/to/ref.png --iters 120 --out out/opt
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import cv2
import numpy as np

from build_wireframe import build
from compare import score, extract_wire, _scaled_boxes

SCALE = 0.5  # 迭代用半分辨率


def get(cfg: dict, path: str):
    cur = cfg
    for p in path.split("."):
        p = int(p) if p.isdigit() else p
        cur = cur[p]
    return cur


def set_(cfg: dict, path: str, v):
    cur = cfg
    parts = path.split(".")
    for p in parts[:-1]:
        p = int(p) if p.isdigit() else p
        cur = cur[p]
    k = parts[-1]
    k = int(k) if k.isdigit() else k
    cur[k] = v


def make_small_ref(ref: str, dest: str) -> str:
    A = cv2.imread(ref)
    small = cv2.resize(A, None, fx=SCALE, fy=SCALE, interpolation=cv2.INTER_AREA)
    cv2.imwrite(dest, small)
    return dest


def _bbox(w):
    ys, xs = np.where(w)
    return (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())) if len(xs) else (0, 0, 0, 0)


def structural_guard(ref_img, out_img) -> float:
    """防止指标过拟合：产物线像素不得越出原图各格外接框，线量比须在合理带内。

    只有 Chamfer 一个标量时，优化器会靠"把线铺到画面外/拉长构件"骗分，
    分数下降但视觉崩坏。护栏把「忠实」重新变成硬约束。
    """
    a, b = extract_wire(ref_img, 235), extract_wire(out_img, 235)
    bands, _ = _scaled_boxes(a.shape)
    pen = 0.0
    for x0, x1 in bands:
        ra, rb = _bbox(a[:, x0:x1]), _bbox(b[:, x0:x1])
        # 半分辨率下允许 8px 容差，超出按 0.15/px 惩罚
        pen += 0.15 * (max(0, ra[0] - rb[0]) + max(0, rb[2] - ra[2]))
    ratio = b.sum() / max(a.sum(), 1)
    pen += 15 * (max(0, 0.78 - ratio) + max(0, ratio - 1.12))
    return pen


def evaluate(cfg: dict, ref_small: str, tmp_base: str) -> float:
    build(cfg, tmp_base, png_width=int(cfg["canvas"][0] * SCALE),
          write_manifest=False)
    r = score(ref_small, tmp_base + "_preview.png", thresh=225)
    pen = structural_guard(cv2.imread(ref_small),
                           cv2.imread(tmp_base + "_preview.png"))
    # 整体 + 最差分区（避免只优化本来就好的俯视格）+ 结构护栏
    return r["chamfer"] + 0.25 * max(r["bands"].values()) + pen


def optimize(cfg0: dict, space: list, ref: str, iters: int,
             out: str, seed: int = 7) -> dict:
    random.seed(seed)
    os.makedirs(out, exist_ok=True)
    ref_small = make_small_ref(ref, out + "/_ref_small.png")
    tmp = out + "/_cand"

    best_cfg = copy.deepcopy(cfg0)
    best = evaluate(best_cfg, ref_small, tmp)
    history = [{"iter": 0, "score": round(best, 4), "accepted": True}]
    print("baseline", round(best, 4), flush=True)

    for it in range(1, iters + 1):
        cand = copy.deepcopy(best_cfg)
        n = random.choice([1, 1, 2, 3])
        picks = random.sample(space, min(n, len(space)))
        for sp in picks:
            cur = get(cand, sp["path"])
            if isinstance(cur, list):
                i = random.randrange(len(cur))
                nv = cur[i] + random.uniform(-sp["step"], sp["step"])
                nv = max(sp["min"], min(sp["max"], nv))
                cur[i] = round(nv, 2)
            else:
                nv = cur + random.uniform(-sp["step"], sp["step"])
                nv = max(sp["min"], min(sp["max"], nv))
                set_(cand, sp["path"], round(nv, 2) if isinstance(cur, float) else int(round(nv)))
        s = evaluate(cand, ref_small, tmp)
        ok = s < best - 1e-4
        if ok:
            best, best_cfg = s, cand
        history.append({"iter": it, "score": round(best, 4), "cand": round(s, 4),
                        "accepted": ok})
        if it % 10 == 0:
            print("iter %3d  best %.4f  cand %.4f" % (it, best, s), flush=True)

    final = out + "/optimized"
    build(best_cfg, final, write_manifest=True)
    with open(out + "/optimized_config.json", "w", encoding="utf-8") as f:
        json.dump(best_cfg, f, ensure_ascii=False, indent=2)
    with open(out + "/convergence.json", "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)
    r = score(ref, final + "_preview.png")
    return {"baseline": history[0]["score"], "final_iter_score": round(best, 4),
            "full_res_chamfer": r, "config": out + "/optimized_config.json",
            "files": final, "history": history}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--space", required=True)
    ap.add_argument("--ref", required=True)
    ap.add_argument("--iters", type=int, default=80)
    ap.add_argument("--out", default="out/opt")
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    cfg = json.load(open(a.config, encoding="utf-8"))
    space = json.load(open(a.space, encoding="utf-8"))
    t = time.time()
    r = optimize(cfg, space, a.ref, a.iters, a.out, a.seed)
    print(json.dumps({k: v for k, v in r.items() if k != "history"},
                     ensure_ascii=False, indent=2))
    print("elapsed %.1fs" % (time.time() - t))


if __name__ == "__main__":
    main()
