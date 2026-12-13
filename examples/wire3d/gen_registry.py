#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 examples/wire3d/registry.json（一次性；之后 registry 本身即唯一数据源）。

剖面来源标注：
  - 实测：梅瓶 35 点 / 葫芦 45 点，来自 third_party/zhiqi_core/profile.py
  - 推断：水洗/菩提壶/般若壶/六棱，按本项目历史图面锚点推导（不冒充仓库实测）
"""
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "third_party"))
from zhiqi_core import profile as zp  # noqa: E402


def ring(y, r, n=40, cx=0.0, cz=0.0, phase=0.0):
    return [[cx + r * math.sin(2 * math.pi * i / n + phase), y,
             cz + r * math.cos(2 * math.pi * i / n + phase)] for i in range(n + 1)]


def arc(cx, cy, rx, ry, a0, a1, n=36, z=0.0):
    return [[cx + rx * math.cos(a0 + (a1 - a0) * i / n),
             cy + ry * math.sin(a0 + (a1 - a0) * i / n), z] for i in range(n + 1)]


def knurl(a0, a1, cx, cy, rx, ry, n=54, z=0.0):
    """提梁缠藤：沿拱线每步画一条短横带（3D 线框折线）。"""
    out = []
    for i in range(n):
        a = a0 + (a1 - a0) * i / n
        b = a0 + (a1 - a0) * (i + .45) / n
        x, y = cx + rx * math.cos(a), cy + ry * math.sin(a)
        xb, yb = cx + rx * math.cos(b), cy + ry * math.sin(b)
        out.append([[x, y - 18, z], [xb, yb - 18, z], [xb, yb + 18, z],
                    [x, y + 18, z], [x, y - 18, z]])
    return out


extras_bodhi = [
    {"name": "盖钮", "pts": ring(525, 62, 36), "toggle": None},
    {"name": "壶嘴上沿", "pts": [[470, 170, 0], [610, 250, 0], [745, 345, 0]], "toggle": None},
    {"name": "壶嘴下沿", "pts": [[470, 20, 0], [600, 120, 0], [705, 300, 0]], "toggle": None},
    {"name": "壶嘴端口", "pts": ring(330, 46, 28, 725, 0, 0.0), "toggle": None},
    {"name": "提梁把手", "pts": arc(-500, 120, 170, 300, math.pi * .5, math.pi * 1.5, 44), "toggle": None},
    {"name": "托碟", "pts": ring(-540, 700, 48), "toggle": "V"},
]

extras_portrait = [
    {"name": "提梁外弧", "pts": arc(0, 470, 500, 330, 0, math.pi, 56), "toggle": None},
    {"name": "提梁内弧", "pts": arc(0, 470, 470, 300, 0, math.pi, 56), "toggle": None},
]
extras_portrait += [
    {"name": "缠藤%02d" % k, "pts": p, "toggle": None}
    for k, p in enumerate(knurl(0, math.pi, 0, 470, 485, 315, 46))
]

registry = {
    "schema": 1,
    "note": "器形谱唯一数据源：单文件 3D 页的每一格由本册生成。剖面标注 实测/推断 分开；"
            "几何只解一次，可旋转 3D / 三视 / 线稿 / 展开 共用同一顶点集。",
    "cases": [
        {"key": "kongxiang", "title": "舍利子空相水洗", "class": "器形轨",
         "meta": "直线折腰母线 · 口径基准 内径200mm", "source_note": "推断（图面锚点）",
         "interp": "linear", "rows": 28, "seg": 48, "facets": 0,
         "profile": [[0.00, .5171], [0.02, .5171], [0.45, .8714], [0.48, .8714],
                     [0.50, .8457], [0.88, .4714], [0.90, .4714], [1.00, .4714]]},
        {"key": "bodhi", "title": "菩提無礙壺", "class": "器形轨",
         "meta": "鼓腹壶身 · 嘴/把/盖钮/托碟 · V 键切托碟", "source_note": "推断（三视锚点）",
         "interp": "catmull", "rows": 30, "seg": 48, "facets": 0,
         "profile": [[0.00, .18], [.05, .22], [.12, .30], [.25, .42], [.40, .50],
                     [.55, .52], [.70, .48], [.82, .40], [.90, .32], [.96, .28], [1.00, .28]],
         "extras": extras_bodhi},
        {"key": "portrait", "title": "般若自在烧壶", "class": "器形轨",
         "meta": "方圆身分段棱线 · 缠藤提梁 · 四档棱线可切", "source_note": "推断（竖版三视图）",
         "interp": "linear", "rows": 28, "seg": 48, "facets": 4,
         "profile": [[0.00, .30], [.05, .36], [.15, .52], [.30, .60], [.70, .60],
                     [.88, .52], [.95, .46], [1.00, .46]],
         "extras": extras_portrait},
        {"key": "meiping", "title": "梅瓶 · 35 点剖面", "class": "引擎轨",
         "meta": "仓库实测剖面 · 展开比 1.6462 · 零畸变 2048×1244", "source_note": "实测（仓库 core/profile.py）",
         "interp": "catmull", "rows": 35, "seg": 48, "facets": 0,
         "profile_preset": "梅瓶"},
        {"key": "gourd", "title": "葫芦瓶 · 45 点剖面", "class": "引擎轨",
         "meta": "双鼓按 φ 反推 · 展开比 1.477 · 比 φ 窄 9%", "source_note": "实测（仓库 core/profile.py）",
         "interp": "catmull", "rows": 45, "seg": 48, "facets": 0,
         "profile_preset": "葫芦"},
        {"key": "hexvessel", "title": "六棱容器", "class": "结构轨",
         "meta": "正六棱车削 · 面恒定法线 + 弧长补偿 · 60° 吸附", "source_note": "推断（结构拟合案例）",
         "interp": "linear", "rows": 26, "seg": 48, "facets": 6,
         "profile": [[0.00, .30], [.03, .32], [.10, .42], [.50, .42],
                     [.90, .42], [.97, .40], [1.00, .40]]},
    ],
}
# 自检：仓库预设可导入且点数与仓库口径一致
assert len(zp.MEIPING) == 35 and len(zp.GOURD) == 45
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "registry.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(registry, f, ensure_ascii=False, indent=2)
print("wrote", out, "cases", len(registry["cases"]))
