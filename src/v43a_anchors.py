#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v43a_anchors.py — 方案 A：构件环「实测化」的诚实推进（v4.3 / 第 39 轮 A 轨）

上一轮决策卡 A「构件环实测化」的 risk 写得很死：
**没有实物三视或权威剖面数据就只能是「换一组推断」，不伪造实测**。
用户贴来的《制器尚象 · 青花纹饰谱与上器》门户给的是
「梅瓶 35 点剖面 / 葫芦双鼓按 φ 反推 / 回纹按带高反推间距、按整宽回算单元数」
这类**形制约束反推的方法范例**，不是这 6 件的实测锚点。

所以本轨做两件可证的事，不虚报升格：
1. **来源审计**：逐件搜本链 registry / 全表 / 台账与用户提供的站点文档，
   如实登记「无实物三视、无权威剖面」→ `measured: false`，不升格到 1:1 复刻。
2. **锚点升级**：把 v4.0 的全域固定常数（1.00/1.09/1.18、0.016H 等）
   换成**由该件自身 verts 逐行半径 / 高度反推的形制约束锚点**
   （公式、输入量、导出值全部落盘、sha256 可复算）。
   环数 / 边数 / 结构不变，只换锚点数值 → 下游三处产物同步、sha 可复核。

产物：examples/v43/anchors_ledger.json、out/v43/v43a.manifest.json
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
import v40                     # noqa: E402  复用 shell_fingerprint / triview_of_part
import v40_atlas               # noqa: E402  仅用于口径确认，不写文件

LEDGER40 = os.path.join(ROOT, "examples/v40/geometry_ledger.json")
TABLE = os.path.join(ROOT, "examples/v39/全谱三视图与尺寸全表.json")
REG = os.path.join(ROOT, "examples/v36/forms/registry_v36.json")
OUT = os.path.join(ROOT, "examples/v43/anchors_ledger.json")
MAN = os.path.join(ROOT, "out/v43/v43a.manifest.json")
SEG = 48

# 用户提供的《制器尚象》门户：方法范例来源，明确不是这 6 件的实测数据
METHOD_EXEMPLAR = {
    "site": "q1z2q3-debug.github.io/zhiqi-shangxiang",
    "role": "形制约束反推的方法范例（非本 6 件实测源）",
    "examples": [
        "梅瓶 35 点剖面、展开比 1.6462；葫芦 45 点、双鼓按 φ 反推、展开比 1.477",
        "回纹按带高反推间距、按整宽回算单元数；回纹不上颈部（圆周仅肩部六分之一）",
        "接缝闭合以首末列差÷邻列中位差实测，画幅先按 2πr 算高再贴",
    ],
}


def _sha(b) -> str:
    return hashlib.sha256(
        b if isinstance(b, bytes) else
        json.dumps(b, separators=(",", ":")).encode()).hexdigest()


def shell_vectors(models: dict) -> dict:
    return {k: np.ascontiguousarray(v40.v39._V(c), dtype="<f8")
            for k, c in models.items()}


def profile_quantities(V: np.ndarray) -> dict:
    """该件自身可证的逐行量：无任何全域常数。"""
    R, S = V.shape[:2]
    rr = np.sqrt(V[:, :, 0] ** 2 + V[:, :, 2] ** 2)
    r_row = [float(x) for x in rr.max(axis=1)]
    y_row = [float(V[j, 0, 1]) for j in range(R)]
    rmax, rmin = max(r_row), min(r_row)
    return {
        "R": R, "S": S,
        "r_row": [round(x, 4) for x in r_row],
        "y_row": [round(x, 4) for x in y_row],
        "rmax": round(rmax, 4), "rmin": round(rmin, 4),
        "jmax": int(np.argmax(r_row)), "jmin": int(np.argmin(r_row)),
        "H": round(max(y_row) - min(y_row), 4),
        "dy": round((max(y_row) - min(y_row)) / (R - 1), 4),
        "ybot": round(min(y_row), 4), "ytop": round(max(y_row), 4),
    }


def derive_anchors(V: np.ndarray, kind: str) -> dict:
    """由该件 verts 逐行量反推每道环的 (radius, lift)，公式与输入全落盘。

    与 v4.0 的区别：v4.0 是「全域固定 radius 倍率 / H 倍率」；
    这里是「该件 r_row / y_row / rmax / rmin / dy 反推」，逐件不同、可复算。
    仍属**推断**（显式系数在 formula 里写明），不是实测。
    """
    q = profile_quantities(V)
    R = q["R"]
    r = q["r_row"]
    y = q["y_row"]
    n = v40.GEOM_PARTS[kind]["rings"]
    anchors, formula = [], {}

    if kind == "flared_rim":
        j0, jn = 0, q["jmin"]
        base_r, base_y = r[j0], y[j0]
        dflare = q["rmax"] - r[j0]                 # 口沿→最大径差
        dy_neck = y[j0] - y[jn]                    # 口沿→最窄行高度差
        formula = {
            "radius": "r_row[0] + (rmax - r_row[0]) * 0.5 * k/(n-1)",
            "lift": "(y_row[0] - y_row[jmin]) * 0.5 * k/(n-1)",
            "explicit_coeff": "0.5（外翻幅度取口沿→最大径差之半；抬升取口沿→最窄行高差之半）",
            "derived_from": ["r_row[0]", "rmax", "y_row[0]", "y_row[jmin]"],
        }
        for k in range(n):
            t = k / (n - 1)
            anchors.append({
                "k": k, "radius": round(base_r + dflare * 0.5 * t, 4),
                "lift": round(dy_neck * 0.5 * t, 4),
                "absolute_y": round(base_y + dy_neck * 0.5 * t, 4),
            })
    elif kind == "folded_rim":
        jm = q["jmax"]
        base_r, base_y = r[jm], y[jm]
        jnext = min(jm + 1, R - 1)
        # 折沿是最大径环处的局部外折：用该环与下一剖面行的**半径收缩量**
        # 反推外扩幅度（局部斜率），而不是拿底半径去比——后者会让大盘/花盆
        # 的折沿环涨到 1.35 倍 rmax，几何上不成立（B64）。
        shrink = r[jm] - r[jnext]
        fold = shrink * 3
        step = y[jm] - y[jnext]                   # 相邻剖面行高度差
        formula = {
            "radius": "r_row[jmax] + (r_row[jmax] - r_row[jmax+1]) * 3 * k/(n-1)",
            "lift": "-(y_row[jmax] - y_row[jmax+1]) * 2 * k/(n-1)",
            "explicit_coeff": "折沿外扩取局部收缩量 ×3、沿剖面下行 2 行距",
            "derived_from": ["r_row[jmax]", "r_row[jmax+1]", "y_row[jmax]",
                             "y_row[jmax+1]"],
        }
        for k in range(n):
            t = k / (n - 1)
            anchors.append({
                "k": k, "radius": round(base_r + fold * t, 4),
                "lift": round(-step * 2 * t, 4),
                "absolute_y": round(base_y - step * 2 * t, 4),
            })
    elif kind == "pedestal_steps":
        # 直接取该件剖面底部三行的自身半径与高度：零任意系数
        formula = {
            "radius": "r_row[R-1-(n-1)+k]（该件剖面逐行半径，无系数）",
            "lift": "y_row[R-1-(n-1)+k] - y_row[R-1]（相对底环）",
            "explicit_coeff": "无",
            "derived_from": ["r_row[R-3..R-1]", "y_row[R-3..R-1]"],
        }
        for k in range(n):
            j = R - 1 - (n - 1) + k
            anchors.append({
                "k": k, "j": j, "radius": round(r[j], 4),
                "lift": round(y[j] - y[-1], 4),
                "absolute_y": round(y[j], 4),
            })
    elif kind == "center_ring":
        base_y = q["ybot"]
        r_in = q["rmin"]
        dy = q["dy"]
        formula = {
            "radius": "r_row[jmin] * (1 + 0.12*k)（承圈内外径差取内径 12%）",
            "lift": "dy * (1 + 2*k)，dy = H/(R-1)（剖面行距）",
            "explicit_coeff": "0.12 承圈内外径差、1+2k 行距倍数（显式写清，非实测）",
            "derived_from": ["r_row[jmin]", "H/(R-1)", "y_row.min()"],
        }
        for k in range(n):
            anchors.append({
                "k": k, "radius": round(r_in * (1 + 0.12 * k), 4),
                "lift": round(dy * (1 + 2 * k), 4),
                "absolute_y": round(base_y + dy * (1 + 2 * k), 4),
            })
    else:
        raise ValueError(kind)
    return {"kind": kind, "rings": n, "formula": formula,
            "inputs": q, "anchors": anchors,
            "anchors_sha256": _sha({"formula": formula, "inputs": q,
                                    "anchors": anchors})}


def rings_from_anchors(a: dict, seg: int = SEG) -> list:
    """与 v40.ring_vertices 同格式：首末闭合、round 3、seg 环向点。"""
    rings = []
    for x in a["anchors"]:
        rad, yy = x["radius"], x["absolute_y"]
        ring = [[round(rad * math.cos(2 * math.pi * i / seg), 3),
                 round(yy, 3),
                 round(rad * math.sin(2 * math.pi * i / seg), 3)]
                for i in range(seg)]
        ring.append(list(ring[0]))
        rings.append(ring)
    return rings


def edges_from_rings(rings: list) -> list:
    e = []
    for ring in rings:
        for p, q in zip(ring[:-1], ring[1:]):
            e += list(p) + list(q)
    return e


def source_audit(rows: dict, reg: dict, L40: dict) -> dict:
    """逐件搜本链与用户提供文档，有无实测三视 / 权威剖面。如实登记。"""
    hits, items = [], {}
    for k in ["zhichui", "pankou", "lianzuo", "zhantuo", "dapan", "huapen"]:
        r = rows[k]
        c = reg.get(k, {})
        texts = [r.get("source_note", ""), r.get("caveat", ""),
                 c.get("source_note", ""), c.get("meta", "")]
        measured_marks = [t for t in texts
                          if "逐行实测" in t or "实测剖面" in t
                          or "TEA-01" in t or "实物三视" in t]
        # 受理队列 / 案例轨里确有逐件实测剖面（如空相水洗 50 点），但不含这 6 件
        items[k] = {
            "title": r["title"],
            "measured": False,
            "source_status": "inferred_from_shell_profile_only",
            "measured_marks_in_chain": measured_marks,
            "finding": "registry / 全表 / v3.8 消项台账均无该件实物三视或权威剖面；"
                       "本链另有逐行实测剖面轨（如 meiping/gourd），但不覆盖这 6 件",
        }
        hits += measured_marks
    return {
        "measured": False,
        "status": "no_authoritative_measured_source",
        "searched": [
            "examples/v36/forms/registry_v36.json（profile / source_note）",
            "examples/v39/全谱三视图与尺寸全表.json（source_note / caveat）",
            "examples/v40/geometry_ledger.json（v3.8 消项台账）",
            "out/v38 页面 cases（外壳 verts）",
            METHOD_EXEMPLAR["site"] + "（用户提供，方法范例）",
        ],
        "finding": "6 件均无实物三视或权威剖面数据；"
                   "用户提供站点给的是形制约束反推的方法范例，不是这 6 件的实测锚点",
        "method_exemplar": METHOD_EXEMPLAR,
        "upgrade": "constraint_derived_anchors（由该件 verts 逐行半径/高度反推，可复算、非实测）",
        "declaration": "不伪造实测、不升格到实测、不混入 1:1 复刻；"
                       "本轮是推断锚点从全域常数升级为逐件可证约束，不是实测化完成",
        "items": items,
    }


def build() -> dict:
    L40 = json.load(open(LEDGER40, encoding="utf-8"))
    rows = {r["key"]: r for r in
            json.load(open(TABLE, encoding="utf-8"))["rows"]}
    reg = {c["key"]: c for c in
           json.load(open(REG, encoding="utf-8"))["cases"]}
    models = {c["key"]: c for c in v40.v39.load_models()}
    V = shell_vectors(models)
    geo40 = {x["key"]: x["geometry"] for x in L40["items"]
             if x["disposition"] == "geometric"}
    assert len(geo40) == 6
    audit = source_audit(rows, reg, L40)

    items = []
    for key, g in sorted(geo40.items()):
        kind = next(x for x in L40["items"]
                    if x["key"] == key)["action"]
        a = derive_anchors(V[key], kind)
        rings = rings_from_anchors(a)
        edges = edges_from_rings(rings)
        tv = v40.triview_of_part(rings)
        assert a["rings"] == g["rings"], ("环数变化会破坏下游预算", key)
        assert len(edges) // 6 == a["rings"] * SEG, (
            "边数与环数×seg 不符，会破坏下游预算", key)
        items.append({
            "key": key, "title": rows[key]["title"],
            "part": kind, "label": v40.GEOM_PARTS[kind]["label"],
            "rings": a["rings"], "seg": SEG,
            "vertices": sum(len(x) for x in rings),
            "edges": len(edges) // 6,
            "measured": False,
            "source_status": audit["items"][key]["source_status"],
            "formula": a["formula"], "inputs": a["inputs"],
            "anchors": a["anchors"],
            "anchors_sha256": a["anchors_sha256"],
            "ring_edges": edges,
            "sha256": _sha(rings),
            "v40_sha256": g["sha256"],
            "sha_changed": _sha(rings) != g["sha256"],
            "triview": tv,
            "shell_verts_sha256": L40["shell_fingerprints"][key],
            "single_variable": True,
        })
    fp = v40.shell_fingerprint(list(models.values()))
    assert fp == L40["shell_fingerprints"], "外壳 verts 被改写，违反单变量"
    ledger = {
        "version": "4.3", "track": "A",
        "kind": "geometric_anchor_ledger",
        "source_of_truth": "examples/v40/geometry_ledger.json（caveat 唯一口径）"
                           " + out/v38 页面 cases（外壳 verts）",
        "upgrade": "constraint_derived_anchors",
        "method": "由该件 verts 逐行最大半径 r_row / 行高 y_row / rmax / rmin / "
                  "H / dy 反推锚点；公式与输入量逐件落盘、sha256 可复算",
        "source_audit": audit,
        "count": len(items),
        "shell_fingerprints": fp,
        "items": items,
        "declaration": ("环数/边数/结构不变，只把全域固定常数锚点升级为逐件可证约束锚点；"
                        "77 件外壳 verts 逐点不变；无实测来源如实登记不伪造；"
                        "不混入 1:1 复刻，不宣称审美提升"),
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(ledger, f, ensure_ascii=False, indent=2)
    os.makedirs(os.path.dirname(MAN), exist_ok=True)
    with open(MAN, "w", encoding="utf-8") as f:
        json.dump({"version": "4.3", "track": "A",
                   "ledger": os.path.relpath(OUT, ROOT),
                   "ledger_bytes": os.path.getsize(OUT),
                   "count": len(items),
                   "measured": False,
                   "source_status": audit["status"],
                   "sha_changed": sum(x["sha_changed"] for x in items),
                   "shell_fp_count": len(fp),
                   "declaration": ledger["declaration"]},
                  f, ensure_ascii=False, indent=2)
    return ledger


def geo_view() -> dict:
    """下游消费者统一入口：与 v4.0 台账 geometry 同构的 key→geometry 视图。
    B45 纪律：台账类下游必须读最新台账，禁止绕开重读旧源表。"""
    L = json.load(open(OUT, encoding="utf-8"))
    return {x["key"]: {
        "part": x["part"], "label": x["label"], "rings": x["rings"],
        "seg": x["seg"], "vertices": x["vertices"],
        "sha256": x["sha256"], "triview": x["triview"],
        "shell_verts_sha256": x["shell_verts_sha256"],
        "single_variable": True,
    } for x in L["items"]}


def rings_for(key: str) -> list:
    """下游消费者统一入口：复算该件环并核对台账 sha。"""
    L = json.load(open(OUT, encoding="utf-8"))
    it = next(x for x in L["items"] if x["key"] == key)
    models = {c["key"]: c for c in v40.v39.load_models()}
    a = derive_anchors(
        np.ascontiguousarray(v40.v39._V(models[key]), dtype="<f8"),
        it["part"])
    rings = rings_from_anchors(a)
    assert _sha(rings) == it["sha256"], ("锚点复算与台账不一致", key)
    return rings


if __name__ == "__main__":
    d = build()
    print("items", d["count"], "| measured", d["source_audit"]["measured"],
          "| upgrade", d["upgrade"])
    for x in d["items"]:
        print(" ", x["key"], x["part"], "rings", x["rings"],
              "sha", x["sha256"][:12], "changed", x["sha_changed"],
              "| anchors", [a["radius"] for a in x["anchors"]])
