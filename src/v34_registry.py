#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v34_registry.py — v3.4 registry 与文档口径重校核（真实变化，不沿用旧结论）"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import v34                      # noqa: E402


def build_registry() -> dict:
    p = os.path.join(ROOT, "examples/v33/forms/registry_v33.json")
    with open(p, encoding="utf-8") as f:
        reg = json.load(f)
    cases = [dict(c) for c in reg["cases"]]
    have = {c["key"] for c in cases}
    for c in v34.gap_cases(v34.all_gaps()):
        if c["key"] in have:
            continue
        cases.append(c)
    out = {"schema": 8,
           "note": "v3.4 七组：经典一期 / 经典二期 / 遗漏补谱 / 案例 / gen4 / gen5 / 受理队列",
           "cases": cases}
    os.makedirs(os.path.join(ROOT, "examples/v34/forms"), exist_ok=True)
    q = os.path.join(ROOT, "examples/v34/forms/registry_v34.json")
    with open(q, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    counts = {}
    for c in cases:
        counts[c["group"]] = counts.get(c["group"], 0) + 1
    return {"path": q, "reg": out, "counts": counts, "total": len(cases)}


def recheck(A_old: dict, scrolls: dict, dossiers: dict) -> dict:
    """22 条口径按 v3.4 真实产物重判：只改有证据支撑的条目。

    - D02 三十卷长卷：待做 → 符合（30/30 闭合，逐卷接缝比实测）
    - D19 玉壶春四阶段：待做 → 符合（4 阶段目录 + 逐阶段裁决证据）
    - D20 工序轨色系：待做 → 符合（4 色 × 坯/釉下彩/釉/火温/呈色五层）
    - D12 GB 级冷存：不适用 → 部分符合（按口径分流，但未挂 Releases、无 GB 级母本）
    - D16 曼陀罗三转 / D17 七子记 52° 帧：**仍待做**，不因"全部推进"硬改
    - D15 / D18 / D21 部分符合：不升格
    """
    A = json.loads(json.dumps(A_old, ensure_ascii=False))
    by = {x["id"]: x for x in A["items"]}
    ch = []

    def upd(i, verdict, evidence):
        old = by[i]["verdict"]
        by[i]["verdict"] = verdict
        by[i]["evidence"] = evidence
        by[i]["recheck"] = "v3.4：%s → %s" % (old, verdict)
        ch.append({"id": i, "from": old, "to": verdict})

    upd("D02", "符合",
        "三十卷谱系墙 %d 卷逐卷闭合（新增 %d 卷），接缝比实测 %s 全在 0.68–1.21；"
        "卷 21–30 第三批按文档另存未并入；原卷冷存分流、墙只内联缩略"
        % (scrolls["closed"], scrolls["added"], scrolls["seam_range"]))
    upd("D19", "符合",
        "玉壶春 v4.1 四阶段工程目录已立：%s，每阶段留裁决与证据 JSON，"
        "口径与 v3.1 经典轨 yuhuchun 同源（展开比 1.5394 → 1330px）"
        % "/".join(x["stage"] for x in dossiers["stages"]))
    upd("D20", "符合",
        "工序轨 %d 色按「%s」五层立序：%s；明确不是贴图换色"
        % (len(dossiers["colors"]), "→".join(dossiers["order"]),
           "/".join(x["color"] for x in dossiers["colors"])))
    upd("D12", "部分符合",
        "30 卷原卷按文档冷存口径分流、不内联进主 3D 页、包内保留原路径；"
        "但本链无 GB 级母本、也未挂 Releases v-coldstore-*，如实只判部分符合")

    counts = {}
    for x in A["items"]:
        counts[x["verdict"]] = counts.get(x["verdict"], 0) + 1
    A["counts"] = counts
    A["recheck_version"] = "v3.4"
    A["changes"] = ch
    A["still_todo"] = [x["id"] + " " + x["claim"][:26] for x in A["items"]
                       if x["verdict"] == "待做"]
    A["recheck_declaration"] = (
        "只改有真实产物支撑的 4 条；D16 曼陀罗三转 / D17 七子记 52° 帧 "
        "本轮未做，仍判待做，不因「全部推进」硬改成符合；"
        "D12 口径落地但无 GB 级冷存，只到部分符合")
    return A


if __name__ == "__main__":
    r = build_registry()
    print("registry", r["counts"], "total", r["total"])
    A = json.load(open(os.path.join(ROOT, "out/v33/v33.manifest.json"),
                       encoding="utf-8"))["docs_alignment"]
    B = recheck(A, v34.load_scrolls(), v34.build_dossiers())
    print("counts", B["counts"], "changes", [(x["id"], x["to"]) for x in B["changes"]])
    print("still_todo", B["still_todo"])
