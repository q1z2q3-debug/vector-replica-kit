#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v38.py — v3.8「继续」：附加构件实体化二期（上一轮决策卡推荐项 A）。

v3.6 第二批补谱 24 件里，有 8 件带「附加构件，本链只立回转主体」的
caveat；v3.4 第一批也有 3 件同类（贯耳瓶 / 出戟尊 / 提梁壶）。
本轮把其中 **11 件** 的构件用 v2.6 的 `wire3d_ab.tubes()`
（沿折线路径正交基取环）补成管状四边形网格边，作为**附加层**注入，
外壳 verts 一个不动，逐件过 sha256 单变量校核。

诚实边界：
  · 构件是**推断结构**，显式标注，不混入 1:1 复刻
  · 只消「附加构件」类 caveat；盘口近似 / UV 弧长 / cos(π/n) /
    折沿近似 / 连座台面 / 中心承圈 等**不是构件**，如实保留
  · 执壶流/柄在 v3.4 已做，不重复计入本轮构件数
  · 不新增器型、不改 77 器型八组、不宣称审美提升
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d_ab   # noqa: E402

H = 1000.0          # wire3d 统一器高
REG = os.path.join(ROOT, "examples/v36/forms/registry_v36.json")
TUBE_RADIUS = 11.0
TUBE_RING = 6


# 折线路径全部按 wire3d 坐标系：y=(0.5-v)*H，v=0 口沿(+500)、v=1 圈足(-500)。
# 半径 r*H，最大腹径约 230~280。构件贴着器身外侧，不穿透主体轮廓。
PARTS = {
    # ---- v3.6 第二批 8 件 ----
    "xigua": [
        {"name": "盖钮", "pts": [[0, 530, 0], [0, 566, 0], [0, 590, 0]]},
    ],
    "zhouguan": [
        {"name": "双耳·左",
         "pts": [[-205, 400, 0], [-238, 408, 0], [-240, 350, 0],
                 [-205, 342, 0]]},
        {"name": "双耳·右",
         "pts": [[205, 400, 0], [238, 408, 0], [240, 350, 0],
                 [205, 342, 0]]},
    ],
    "sixi": [
        {"name": "四系·前左",
         "pts": [[-120, 400, 175], [-132, 424, 198], [-120, 396, 205]]},
        {"name": "四系·前右",
         "pts": [[120, 400, 175], [132, 424, 198], [120, 396, 205]]},
        {"name": "四系·后左",
         "pts": [[-120, 400, -175], [-132, 424, -198], [-120, 396, -205]]},
        {"name": "四系·后右",
         "pts": [[120, 400, -175], [132, 424, -198], [120, 396, -205]]},
    ],
    "gaiguan": [
        {"name": "宝珠顶盖钮",
         "pts": [[0, 522, 0], [0, 556, 0], [0, 578, 0]]},
        {"name": "盖沿环",
         "pts": [[-108, 516, 0], [0, 516, 108], [108, 516, 0],
                 [0, 516, -108], [-108, 516, 0]]},
    ],
    "sengmao": [
        {"name": "僧帽口阶",
         "pts": [[-140, 500, 0], [-138, 536, 0], [0, 548, 0],
                 [138, 536, 0], [140, 500, 0]]},
        {"name": "弯流",
         "pts": [[195, 330, 0], [238, 356, 0], [262, 414, 0],
                 [254, 452, 0]]},
        {"name": "曲柄",
         "pts": [[-185, 350, 0], [-238, 336, 0], [-262, 250, 0],
                 [-224, 178, 0], [-180, 166, 0]]},
    ],
    "jitou": [
        {"name": "鸡头流",
         "pts": [[170, 368, 0], [212, 392, 0], [230, 440, 0],
                 [206, 466, 0]]},
        {"name": "圆柄",
         "pts": [[-160, 380, 0], [-222, 372, 0], [-244, 288, 0],
                 [-206, 220, 0], [-160, 212, 0]]},
    ],
    "geshi": [
        {"name": "三足·前",
         "pts": [[0, -470, 150], [0, -520, 162], [0, -548, 150]]},
        {"name": "三足·左后",
         "pts": [[-130, -470, -75], [-140, -520, -81],
                 [-130, -548, -75]]},
        {"name": "三足·右后",
         "pts": [[130, -470, -75], [140, -520, -81],
                 [130, -548, -75]]},
    ],
    "zhutai": [
        {"name": "上承盘沿",
         "pts": [[-176, 500, 0], [0, 500, 176], [176, 500, 0],
                 [0, 500, -176], [-176, 500, 0]]},
        {"name": "烛扦",
         "pts": [[0, 500, 0], [0, 560, 0], [0, 596, 0]]},
    ],
    # ---- v3.4 第一批 3 件 ----
    "guaner": [
        {"name": "贯耳·左",
         "pts": [[-92, 452, 0], [-124, 452, 0], [-124, 372, 0],
                 [-92, 372, 0]]},
        {"name": "贯耳·右",
         "pts": [[92, 452, 0], [124, 452, 0], [124, 372, 0],
                 [92, 372, 0]]},
    ],
    "chuji": [
        {"name": "出戟·前",
         "pts": [[0, 400, 232], [0, 180, 232], [0, -80, 232],
                 [0, -300, 232]]},
        {"name": "出戟·后",
         "pts": [[0, 400, -232], [0, 180, -232], [0, -80, -232],
                 [0, -300, -232]]},
        {"name": "出戟·左",
         "pts": [[-232, 400, 0], [-232, 180, 0], [-232, -80, 0],
                 [-232, -300, 0]]},
        {"name": "出戟·右",
         "pts": [[232, 400, 0], [232, 180, 0], [232, -80, 0],
                 [232, -300, 0]]},
    ],
    "tiliang": [
        {"name": "提梁",
         "pts": [[-145, 452, 0], [-150, 566, 0], [-90, 640, 0],
                 [0, 656, 0], [90, 640, 0], [150, 566, 0],
                 [145, 452, 0]]},
        {"name": "弯流",
         "pts": [[170, 330, 0], [214, 356, 0], [238, 410, 0],
                 [228, 448, 0]]},
    ],
}

# 逐件旧 caveat 中「只立回转主体」替换为构件已补的声明。
# 其他 caveat（近似 / UV / cos / 台面）一律不动。
CAVEAT_OLD = "本链只立回转主体"
CAVEAT_NEW = "构件已补（推断结构，显式标注，不混入 1:1 复刻）"
# 烛台当时写的是「不另立构件网格」，本轮补了就是升级，
# 若留着会与「已补构件」构成 B38 同类语义冲突，必须一起消项并标升级来源。
CAVEAT_OLD_ALT = "不另立构件网格"
CAVEAT_NEW_ALT = "承盘与烛扦已补构件网格（推断结构，显式标注）"

# 哪些 key 属于「附加构件类 caveat 可消项」
CLEARABLE = set(PARTS)


def build_parts() -> list:
    """逐件生成管状四边形网格边（flat pairs）与档案。"""
    out = []
    for key, parts in PARTS.items():
        extras = [{"pts": p["pts"]} for p in parts]
        edges = wire3d_ab.tubes(extras, radius=TUBE_RADIUS,
                                ring=TUBE_RING)
        flat = wire3d_ab.flat_pairs(edges)
        digest = hashlib.sha256(json.dumps(
            [p["pts"] for p in parts], ensure_ascii=False).encode()).hexdigest()
        out.append({
            "key": key, "parts": [p["name"] for p in parts],
            "part_count": len(parts),
            "path_points": sum(len(p["pts"]) for p in parts),
            "edge_segments": len(edges),
            "flat_len": len(flat),
            "tube_radius": TUBE_RADIUS, "tube_ring": TUBE_RING,
            "parts_sha256": digest,
            "tube_edges": [round(x, 3) for x in flat],
            "declaration": ("沿折线路径正交基取环（复用 wire3d_ab.tubes）；"
                            "构件为推断结构、附加层，外壳 verts 未改动"),
        })
    return out


def single_variable_check() -> dict:
    """77 件外壳 sha256 与 v3.6 基线逐字节一致；旧 6 器型另比。"""
    models, _ = wire3d_ab.build_all_ab(REG)
    with open(os.path.join(ROOT, "out/v36/v36.manifest.json"),
                 encoding="utf-8") as f:
        base = json.load(f)
    base_digest = base["gap2"]["gate"]["checks"]  # 闸门在，外壳由 build 现算
    # 用 v3.6 页面的 DATA 里的 verts 做基线
    p36 = os.path.join(ROOT, "out/v36/全部跑_拓扑线框可旋转3D.html")
    import re
    with open(p36, encoding="utf-8") as f:
        h = f.read()
    m = re.search(r"const DATA=(\{.*?\});\n", h, re.S)
    d36 = json.loads(m.group(1))
    old = {c["key"]: c["verts"] for c in d36["cases"]}
    now = {c["key"]: c["verts"] for c in models}
    common = sorted(set(old) & set(now))
    preserved = all(old[k] == now[k] for k in common)
    return {"base_models": len(old), "now_models": len(now),
            "common": len(common), "all_verts_preserved": preserved,
            "sha256_equivalent": preserved and len(common) == len(old),
            "note": ("构件只写入 tube_edges 附加层，不进 verts；"
                     "77 件外壳逐字节不变，形没漂")}


def caveat_audit() -> dict:
    """只消「附加构件」类 caveat，其他如实保留。"""
    import v36
    forms = v36.all_forms()
    with open(REG, encoding="utf-8") as f:
        reg = json.load(f)
    regmap = {c["key"]: c for c in reg["cases"]}
    cleared, kept = [], []
    for f in forms:
        c = f["caveat"]
        if not c:
            continue
        if f["key"] in CLEARABLE and CAVEAT_OLD in c:
            cleared.append({"key": f["key"], "title": f["title"],
                            "before": c,
                            "after": c.replace(CAVEAT_OLD, CAVEAT_NEW),
                            "kind": "component_class"})
        elif f["key"] in CLEARABLE and CAVEAT_OLD_ALT in c:
            cleared.append({"key": f["key"], "title": f["title"],
                            "before": c,
                            "after": c.replace(CAVEAT_OLD_ALT,
                                               CAVEAT_NEW_ALT),
                            "kind": "upgrade_from_no_mesh"})
        else:
            kept.append({"key": f["key"], "title": f["title"],
                         "caveat": c,
                         "reason": ("非构件类／非本轮范围，如实保留")})
    # 第一批 3 件从 registry 的 source_note 读取，不动源文件，只在档案里记
    first_batch = []
    for k in ("guaner", "chuji", "tiliang"):
        c = regmap.get(k)
        if c:
            first_batch.append({"key": k,
                               "title": c.get("title", k),
                               "source_note": c.get("source_note", "")[:90]})
    return {"cleared": cleared, "kept": kept,
            "clearable": sorted(CLEARABLE),
            "first_batch": first_batch,
            "counts": {"cleared": len(cleared), "kept": len(kept),
                       "total_parts": sum(len(v) for v in PARTS.values()),
                       "keys": len(PARTS)},
            "declaration": ("只消「本链只立回转主体」这一类；"
                            "盘口近似 / UV 弧长 / cos(π/n) / 折沿近似 / "
                            "连座台面 / 中心承圈 全部如实保留；"
                            "执壶流柄 v3.4 已做，不重复计数")}


def gate(parts: list, sv: dict, cav: dict) -> dict:
    checks = {
        "keys_11": len(parts) == 11,
        "no_duplicate_key": len({p["key"] for p in parts}) == len(parts),
        "all_have_edges": all(p["edge_segments"] > 0 and
                              p["flat_len"] == p["edge_segments"] * 6
                              for p in parts),
        "all_have_sha": all(len(p["parts_sha256"]) == 64 for p in parts),
        "distinct_parts_sha":
            len({p["parts_sha256"] for p in parts}) == len(parts),
        "tube_radius_ring_shared": all(p["tube_radius"] == TUBE_RADIUS and
                                       p["tube_ring"] == TUBE_RING
                                       for p in parts),
        "single_variable": sv["sha256_equivalent"] and
                           sv["all_verts_preserved"],
        "caveat_only_component_class":
            all(CAVEAT_OLD in x["before"] or CAVEAT_OLD_ALT in x["before"]
                for x in cav["cleared"]),
        "no_semantic_conflict_in_caveat":
            all(CAVEAT_OLD not in x["after"] and
                CAVEAT_OLD_ALT not in x["after"] for x in cav["cleared"]),
        "no_unsupported_clear": len(cav["cleared"]) == 8,
        "non_component_caveats_kept": len(cav["kept"]) >= 10,
        "zhihu_not_recounted": "zhihu" not in {p["key"] for p in parts},
    }
    return {"checks": checks, "passed": all(checks.values()),
            "phase": 5, "checks_n": len(checks),
            "declaration": cav["declaration"]}


if __name__ == "__main__":
    ps = build_parts()
    sv = single_variable_check()
    cav = caveat_audit()
    g = gate(ps, sv, cav)
    print("构件", len(ps), "件 /", sum(p["part_count"] for p in ps),
          "个构件 /", sum(p["edge_segments"] for p in ps), "条边")
    for p in ps:
        print("  %-10s %-18s 构件%d 边%d" %
              (p["key"], "/".join(p["parts"])[:16],
               p["part_count"], p["edge_segments"]))
    print("单变量", sv["all_verts_preserved"], sv["common"],
          "/", sv["base_models"])
    print("caveat 消项", cav["counts"])
    print("五期闸门", g["passed"], len(g["checks"]), "项")
    if not g["passed"]:
        raise SystemExit(str([k for k, v in g["checks"].items() if not v]))
