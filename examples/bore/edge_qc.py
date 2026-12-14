#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""edge_qc.py —— 逐组统计「只被一个面用到」的边（边界边＝洞），以及非流形边（>2 面）。
用法：python3 examples/bore/edge_qc.py
孔板这类改法最怕漏环面：漏了就会在渲染里看见"黑三角"或透洞。
极点开口（盖/钮/钉的极点扇形）历来报告为边界边，被体面挡住，不算缺陷。"""
import os, sys, json
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(HERE, "bore_model.json"), encoding="utf-8"))
bad = 0
print(f"{'组':<10}{'V':>7}{'F':>7}{'边界边':>8}{'非流形':>7}")
for g in d["groups"]:
    c = Counter()
    for (a, b, cc) in g["F"]:
        for e in ((a, b), (b, cc), (cc, a)):
            c[(min(e), max(e))] += 1
    b1 = sum(1 for v in c.values() if v == 1)
    b2 = sum(1 for v in c.values() if v > 2)
    flag = "" if (b1 == 0 and b2 == 0) else ("  ←漏面" if b2 else "  ·极点")
    if b2:
        bad += 1
    print(f"{g['name']:<10}{len(g['V']):>7}{len(g['F']):>7}{b1:>8}{b2:>7}{flag}")
print("非流形组数:", bad)
sys.exit(1 if bad else 0)
