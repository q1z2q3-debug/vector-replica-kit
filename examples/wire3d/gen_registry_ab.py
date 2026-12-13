#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 v2.5 registry 派生 v2.6 AB 配置：只加开关，不改任何剖面/顶点参数。"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "registry.json"), encoding="utf-8") as f:
    reg = json.load(f)

AB = {
    "kongxiang": {"inner_wall": {"wall_ratio": 0.045},
                  "tube_extras": False, "pattern": True},
    "bodhi": {"inner_wall": {"wall_ratio": 0.038},
              "tube_extras": True, "tube_radius": 13.0, "tube_ring": 8,
              "pattern": True},
    "portrait": {"inner_wall": {"wall_ratio": 0.040},
                 "tube_extras": True, "tube_radius": 12.0, "tube_ring": 8,
                 "pattern": True},
    "meiping": {"inner_wall": None, "tube_extras": False, "pattern": True},
    "gourd": {"inner_wall": None, "tube_extras": False, "pattern": True},
    "hexvessel": {"inner_wall": {"wall_ratio": 0.050},
                  "tube_extras": False, "pattern": True},
}
for c in reg["cases"]:
    c.update(AB[c["key"]])
reg["schema"] = 2
reg["note"] = ("v2.6 AB 配置：在 v2.5 单一顶点集上叠加 结构层(inner_wall/tube_extras) "
               "与 装饰层(pattern/UV)。剖面与 seg 未改；推断结构显式开关，不混入 1:1 复刻口径。")
with open(os.path.join(HERE, "registry_ab.json"), "w", encoding="utf-8") as f:
    json.dump(reg, f, ensure_ascii=False, indent=2)
print("wrote registry_ab.json cases", len(reg["cases"]))
