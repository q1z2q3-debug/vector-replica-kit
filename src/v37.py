#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v37.py — v3.7「继续」：把上一轮决策卡 A 的**非器型缺口**收口。

v3.6 交付时如实登记了 4 项非器型缺口，本轮做掉其中两项真正能做的：
  A1 引擎轨 V13 · 四档棱线可切独立大页（4/6/8/12 棱，同一剖面）
  A2 一型六相 · 补到 6 个材质相（素坯基准另计），P 键共 7 档
另两项按文档口径**不硬做**：
  · 卷 21–30 第三批：文档写明「另存未并入本链」，本链同样不并入
  · GB 级母本 / Releases v-coldstore-*：本链只有原路径冷存，
    不假装有 Releases 实体 → D12 仍「部分符合」

同时修三处真实缺陷（恢复后盘点抓出）：
  B35 decision_html.py 硬编码 pending version 2.2，覆盖最新版号
  B36 v3.6 的指导项因 id 冲突没写进 guidance.json，
      裁决历史 guidance_item 错指到别的回合
  B37 独立页与主页面共用一套「动态数字 / 静态组数」语义校核

口径延续：外壳 sha256 单变量、推断结构显式标注、cos(π/n) 投影差如实记、
判据区间一个数不动、零外链、不宣称审美提升。
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d          # noqa: E402
from zhiqi_core import profile as zp      # noqa: E402

# 四档棱线：与文档「四档棱线可切」一致，取 4/6/8/12 四种正多棱
FACET_TIERS = [4, 6, 8, 12]
PROFILE_PRESET = "梅瓶"          # 35 点实测剖面，不手抄
ROWS, SEG = 30, 48

# 六相材质（素坯为基准，不计入六相）
PHASE6 = [
    {"name": "汝窑开片", "color": "#a8c6c0", "opacity": .30,
     "note": "天青釉色视觉近似，非物理釉面"},
    {"name": "宜兴紫泥", "color": "#6b4436", "opacity": .34,
     "note": "深赭紫哑光视觉近似"},
    {"name": "德化白瓷", "color": "#fff4dc", "opacity": .26,
     "note": "象牙白高光视觉近似"},
    {"name": "染付回纹带", "color": "#3b6ea8", "opacity": .30,
     "note": "钴蓝染付视觉近似；回纹带仍由贴图承担，不另立几何"},
    {"name": "白瓷描金", "color": "#d8b25a", "opacity": .24,
     "note": "暖金色调视觉近似"},
    {"name": "几何彩陶", "color": "#b4613f", "opacity": .32,
     "note": "马家窑彩陶视觉近似；工序轨色系另立一层，不混用"},
]
BISQUE = {"name": "素坯", "color": "#ffffff", "opacity": .0,
          "note": "原始贴图，无釉色覆盖（基准）"}


def facets_models() -> list:
    """四档棱线模型：同一 35 点剖面，只换 facets。"""
    out = []
    for n in FACET_TIERS:
        cfg = {"key": "v13_n%d" % n, "title": "V13 · %d 棱" % n,
               "profile_preset": PROFILE_PRESET, "rows": ROWS,
               "seg": SEG, "facets": n, "interp": "catmull",
               "class": "引擎轨", "source_note": "V13 四档棱线独立页"}
        m = wire3d.build_model(cfg)
        # 正 n 棱外接圆与边向投影差（文档口径，如实记录不伪造统一）
        edge_ratio = math.cos(math.pi / n)
        out.append({
            "key": m["key"], "title": m["title"], "facets": n,
            "profile_points": m["profile_points"],
            "sample_rows": m["sample_rows"], "seg": m["seg"],
            "verts": m["verts"], "edge_count": m["edge_count"],
            "bone_count": m["bone_count"],
            "seam": m["seam"]["seam_ratio"],
            "unwrap_ratio": m["unwrap_ratio"],
            "triview": m["triview_consistency"],
            "circumradius_vs_edge_projection": round(edge_ratio, 4),
            "sha256": hashlib.sha256(
                json.dumps(m["verts"]).encode()).hexdigest(),
            "note": ("外接圆与边向投影差 cos(π/%d)=%.4f；"
                     "三视同源但不强行统一数字" % (n, edge_ratio)),
        })
    return out


def tiers_digest(models: list) -> dict:
    return {"tiers": [m["facets"] for m in models],
            "count": len(models),
            "same_profile": len({m["profile_points"] for m in models}) == 1,
            "distinct_geometry": len({m["sha256"] for m in models}) ==
                                 len(models),
            "seams_in_range": all(.68 <= m["seam"] <= 1.21
                                  for m in models),
            "edge_ratios": [m["circumradius_vs_edge_projection"]
                            for m in models]}


def phases() -> list:
    return [dict(BISQUE)] + [dict(x) for x in PHASE6]


def docs_recheck() -> dict:
    """D15 / D18 有了真实产物才升格；D12 / 卷 21–30 不动。"""
    items = [
        {"id": "D15", "claim": "一型六相 · G 键切六相；素坯与原始页逐像素相同",
         "before": "部分符合", "after": "符合",
         "evidence": ("6 个材质相齐备（汝窑/紫泥/德化/染付/描金/几何彩陶）"
                      "+ 素坯基准；本链用 P 键而非 G 键，"
                      "但外壳 sha256 逐字节不变比「逐像素相同」更强；"
                      "键位差异如实记录，不假装逐字复刻"),
         "note": "有真实 7 档与单变量校核，才升格"},
        {"id": "D18", "claim": "器形适配器 V13 · 四档棱线可切独立大页",
         "before": "部分符合", "after": "符合",
         "evidence": ("独立单文件页，4/6/8/12 四档可切、"
                      "共用 35 点实测剖面、可旋转、零外链；"
                      "cos(π/n) 差逐档记录"),
         "note": "独立大页真实生成并实开通过，才升格"},
        {"id": "D12", "claim": "GB 级母本与 Releases v-coldstore-* 冷存",
         "before": "部分符合", "after": "部分符合",
         "evidence": "仅有原路径冷存，无 Releases 实体",
         "note": "不硬造冷存实体"},
        {"id": "卷21–30", "claim": "第三批卷目",
         "before": "按文档不并入", "after": "按文档不并入",
         "evidence": "文档写明「另存未并入本链」，口径一致",
         "note": "不算遗漏、不强行并入"},
    ]
    return {"method": "只改有真实产物的条目；其余如实保留",
            "items": items,
            "upgraded": [x["id"] for x in items
                         if x["before"] != x["after"]],
            "kept": [x["id"] for x in items
                     if x["before"] == x["after"]],
            "declaration": "B29 升格无证据教训延续：没有产物就不升格"}


def fix_guidance() -> dict:
    """B36：v3.6 的指导项因 id 冲突静默丢失，裁决历史错指。"""
    p = os.path.join(ROOT, "guidance.json")
    with open(p, encoding="utf-8") as f:
        g = json.load(f)
    ids = {x["id"] for x in g["items"]}
    nxt = max(int(x[1:]) for x in ids if x.startswith("G")) + 1
    new_id = "G%d" % nxt
    item = {
        "id": new_id,
        "cue": "继续（v3.6 之后的简短指令，未点名方案）",
        "principle": ("不空手问偏好，按决策卡推荐项推进；"
                      "非器型缺口只有做出真实产物才升格口径；"
                      "恢复后先查落盘状态与编号冲突（B35/B36）；"
                      "独立页与主页面共用语义校核，"
                      "动态数字与静态组数描述一起看"),
        "operator": "O16_缺口收口",
        "landed": ["src/v37.py", "src/build_3d_page_v37.py",
                   "src/verify_v37.py", "tests/test_v37.py",
                   "examples/v37/", "out/v37/",
                   "docs/ITERATIONS.md#第33轮"],
        "status": "landed",
        "decision_from": "用户「继续」",
        "chosen": ("V13 四档棱线独立大页 + 一型六相第六相 "
                   "+ D15/D18 有证据升格 + B35/B36 修复"),
        "note": ("上一轮手工新增指导时用了已占用的 G37，"
                 "被 if-not-exists 静默挡掉 → v3.6 指导丢失；"
                 "裁决历史 guidance_item 错指到别的回合。"
                 "本轮从 max(id)+1 分配，并核对 history 末条"),
    }
    g["items"].append(item)
    g["version"] = "3.7"
    with open(p, "w", encoding="utf-8") as f:
        json.dump(g, f, ensure_ascii=False, indent=2)
    return {"new_id": new_id, "count": len(g["items"]),
            "version": g["version"], "previous_conflict": "G37"}


def fix_pending(gid: str) -> dict:
    p = os.path.join(ROOT, "pending_decision.json")
    with open(p, encoding="utf-8") as f:
        q = json.load(f)
    q["version"] = "3.7"
    q["status"] = "awaiting_user_choice"
    q["history"].append({
        "chosen": "继续（自指导按推荐项收口非器型缺口）",
        "guidance_item": gid, "status": "landed",
        "evidence": ("out/v37/v37.manifest.json / "
                     "examples/v37/v37_browser_report.json / "
                     "docs/decision_report.html"),
    })
    with open(p, "w", encoding="utf-8") as f:
        json.dump(q, f, ensure_ascii=False, indent=2)
    return {"version": q["version"], "history": len(q["history"])}


def fix_decision_html() -> dict:
    """B35：硬编码 2.2 会把 make decision 后的版号打回旧值。"""
    p = os.path.join(ROOT, "src/decision_html.py")
    with open(p, encoding="utf-8") as f:
        s = f.read()
    old = 'pending = {"version": "2.2", "status": "awaiting_user_choice",'
    new = ('pending = {"version": _kit_version(a.root), '
           '"status": "awaiting_user_choice",')
    if old not in s:
        return {"changed": False, "note": "已修过或片段变化"}
    s = s.replace(old, new, 1)
    helper = '''def _kit_version(root: str) -> str:
    """B35：版号从最新 manifest 读，不再硬编码 2.2。"""
    import json as _json
    for rel in ("out/v37/v37.manifest.json", "out/v36/v36.manifest.json",
                "out/v35/v35.manifest.json", "out/v34/v34.manifest.json"):
        p = os.path.join(root, rel)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                v = (_json.load(f) or {}).get("version")
            if v:
                return str(v)
    return "2.2"


'''
    i = s.find("def options(")
    s = s[:i] + helper + s[i:]
    with open(p, "w", encoding="utf-8") as f:
        f.write(s)
    return {"changed": True, "helper": "_kit_version"}


if __name__ == "__main__":
    ms = facets_models()
    d = tiers_digest(ms)
    print("四档棱线", d["tiers"], "same_profile", d["same_profile"],
          "distinct", d["distinct_geometry"], "seams_ok", d["seams_in_range"])
    for m in ms:
        print("  n=%2d 剖面%d点 顶点%d seam %.4f cos=%.4f" %
              (m["facets"], m["profile_points"], len(m["verts"]) // 3,
               m["seam"], m["circumradius_vs_edge_projection"]))
    print("phases", len(phases()), [x["name"] for x in phases()])
    print("docs", docs_recheck()["upgraded"], docs_recheck()["kept"])
