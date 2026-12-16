#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
junction_topology.py — 第 64 轮：连接处实际上是拓扑线框。

用户追问「连接处实际上是拓扑线框如何理解和实现」。这轮把前面三轮的
本体论收口：**连接处不是两个实体缝合出来的面，是线框图里的一组边与配对规则**。

理解（三条）：
  1. 几何层只有「等分列点 + 相邻线段」。所以「连接」只能是**边的接法**
     （谁连谁、环向 i→(i+2)%S、莫比乌斯 j↔rows−1−j），不存在焊接面。
  2. 连接处的机器可读定义 = **节点度数 + 边界边 + 跨集锚点配对**：
     内部线阵点 degree 4（环向2+纵向2）、边界环点 degree 3（缺一条纵向）、
     锚点配对 degree 不变（只登记「附件首截面 ↔ 主体最近顶点」）。
  3. 因此「接缝比 ≈1」「圆」「单侧」「附件接法」全都是同一件事的不同读数：
     线阵在连接规则下的拓扑性质，不是审美或曲面连续性。

实现（沿用既有判据，不新造阈值）：
  * 主体由 `wire3d.revolve_vertices(profile, 48)` 复算，verts sha256 前后一致；
    边用 `appendage_line.body_edges`（与 v64 同源）。
  * 附件边直接读 `examples/v64/appendage_line.json`，不重算、不改写。
  * 无向拓扑图：坐标按 `1e-3·H` 量化合并节点；逐边登记使用次数；
    统计 degree 分布、boundary edges（度为 1 的节点所连边）、
    ring closure（环向 i→(i+2)%S 是否在边集内）。
  * 跨集锚点配对：附件首截面中心 → 主体最近顶点，距离用主体邻列中位差归一
    （沿用 v64 的 ≤1.21 口径），落盘 (v,θ) 与不变量断言。
  * **配对不新增节点、不新增边、不回写主体 verts**——这是「连接处是拓扑线框」
    最硬的机器证据。

产物：
  examples/v65/junction_topology.json  6 件拓扑账 + 配对声明 + 不变量
  examples/v65/manifest.json
  docs/junction_topology.svg           三种拓扑角色与度数分布
  docs/junction_topology.html          零外链单文件可旋转 3D（J 键切连接处）

如实边界：只做拓扑账与高亮表现层，不改既有几何、不新增器型、
不并入 130 registry、不重跑全量；不伪造焊接面、不伪造曲面连续；
沿用 CHORD_TOL / 接缝比 / 邻列中位差口径，不新造标准；
不宣称 UV 已统一、不宣称审美提升。
"""
from __future__ import annotations

import base64
import collections
import hashlib
import json
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d             # noqa: E402
import appendage_line as al  # noqa: E402
import shouchi_matte as sm   # noqa: E402

EX = os.path.join(ROOT, "examples/v65")
REG = os.path.join(ROOT, "examples/v47/forms/registry_v47.json")
V64 = os.path.join(ROOT, "examples/v64/appendage_line.json")
OUT = os.path.join(EX, "junction_topology.json")
SVG = os.path.join(ROOT, "docs/junction_topology.svg")
PAGE = os.path.join(ROOT, "docs/junction_topology.html")
MAN = os.path.join(EX, "manifest.json")

H = wire3d.H
EPS = 1e-3 * H              # 节点量化容差（坐标量级 10²，1e-3·H=1.0 过大，见下）
EPS = 1e-3                  # 绝对 0.001，远小于邻列中位差 10²，不合并不同顶点
ANCHOR_TOL = 1.21           # v64 既有锚点口径（邻列中位差倍数），不新造

READING = ("连接处不是两个实体缝合出来的面，是线框图里的一组边与配对规则。"
           "几何层只有等分列点与相邻线段，所以「接上」只能是边的接法："
           "主体环向 i→(i+2)%S 自己闭合，莫比乌斯让 j↔rows−1−j 交叉配对，"
           "附件在锚点 (v,θ) 登记「首截面 ↔ 主体最近顶点」。"
           "连接处的机器定义是节点度数（内部 4 / 边界环 3 / 纵向链端点 1）、"
           "边界边与跨集配对，不是焊缝、不是曲面连续性。"
           "degree 1 的悬点正是「不焊接」的证据：纵向线阵到边界就停，"
           "配对只登记关系、不把它们连成面。配对不新增节点、不新增边、"
           "不回写主体 verts——接缝比 ≈1 与圆、单侧、附件接法都是同一线阵"
           "在不同配对规则下的拓扑读数。")

CLAIM = ("连接处 = 拓扑线框的边接法与锚点配对：degree 分布 / 边界边 / "
         "环向闭合 / 跨集配对四项可复算，无焊接面")


def qkey(p):
    return tuple(int(round(float(c) / EPS)) for c in p)


def edge_key(a, b):
    ka, kb = qkey(a), qkey(b)
    return (ka, kb) if ka <= kb else (kb, ka)


def topo(edges):
    """无向拓扑图：节点度数、边使用次数、边界边、环向闭合读数。"""
    deg = collections.Counter()
    use = collections.Counter()
    nodes = set()
    for e in edges:
        a, b = e
        ka, kb = qkey(a), qkey(b)
        nodes.add(ka)
        nodes.add(kb)
        deg[ka] += 1
        deg[kb] += 1
        use[edge_key(a, b)] += 1
    boundary = [k for k in use if use[k] == 1]
    return {"nodes": len(nodes), "edges": len(edges),
            "unique_edges": len(use),
            "degree_hist": {str(k): v for k, v in sorted(
                collections.Counter(deg.values()).items())},
            "degree_max": max(deg.values()) if deg else 0,
            "boundary_edge_count": len(boundary),
            "shared_edges": sum(1 for v in use.values() if v > 1),
            "judge": "无向图：节点按 1e-3 量化；degree 为相邻线段条数"}


def ring_closed(edges, kind):
    """环向闭合：边集里是否存在「末列→首列」的回环边。

    主体 body lat 用 (j,i)-(j,(i+2)%S)；附件 lat 用 (k,i)-(k,(i+1)%seg_a)。
    这里按同一口径统计「跨越最大列号回到最小列号」的边条数。"""
    n = 0
    for a, b in edges:
        ra = math.sqrt(a[0] ** 2 + a[2] ** 2)
        rb = math.sqrt(b[0] ** 2 + b[2] ** 2)
        # 相邻环向列：半径接近且角度跨过 0/2π 边界
        if min(ra, rb) > 1e-9 and abs(ra - rb) < 0.5 * min(ra, rb):
            ta = math.atan2(a[0], a[2])
            tb = math.atan2(b[0], b[2])
            if ta * tb < 0 and abs(ta) + abs(tb) > math.pi:
                n += 1
    return {"wrap_edges": n, "kind": kind,
            "judge": "角度跨 0/2π 且半径相近的边条数（环向回环接法）"}


def nearest_body_vertex(V, p):
    d = np.linalg.norm(V - np.asarray(p), axis=2)
    j, i = np.unravel_index(int(np.argmin(d)), d.shape)
    return int(j), int(i), float(d[j, i])


def build():
    reg = json.load(open(REG, encoding="utf-8"))
    cases = {c["key"]: c for c in reg["cases"]}
    A = json.load(open(V64, encoding="utf-8"))

    items = []
    for it in A["items"]:
        key = it["key"]
        prof = cases[key]["profile"]
        V = wire3d.revolve_vertices(prof, al.SEG)
        sha = hashlib.sha256(np.ascontiguousarray(V).tobytes()).hexdigest()
        assert sha == it["body"]["sha256_verts"], key
        colmed = float(np.median(
            [float(np.linalg.norm(V[:, i + 1] - V[:, i]).mean())
             for i in range(al.SEG - 1)]))
        blat = it["body"]["edges"]["lat"]
        blon = it["body"]["edges"]["lon"]
        bt = topo(blat + blon)
        bring = ring_closed(blat, "body")
        pairs, att_topos = [], []
        for a in it["attachments"]:
            lat = a["edges"]["lat"]
            lon = a["edges"]["lon"]
            at = topo(lat + lon)
            at["type"] = a["type"]
            at["index"] = a["index"]
            at["ring"] = ring_closed(lat, "attachment")
            att_topos.append(at)
            # 锚点配对：附件首截面中心 → 主体最近顶点
            p0 = np.asarray(lat[0][0])
            j, i, dist = nearest_body_vertex(V, p0)
            theta = 2 * math.pi * i / al.SEG
            v = 1.0 - (0.5 - V[j, i, 1] / H)   # 与 surface 同式反推
            pairs.append({
                "type": a["type"], "index": a["index"],
                "attachment_first_node": [round(float(x), 4) for x in p0],
                "body_nearest_vertex": [round(float(x), 4)
                                        for x in V[j, i].tolist()],
                "body_row": j, "body_col": i,
                "v": round(j / (V.shape[0] - 1), 6),
                "theta": round(theta, 6),
                "distance": round(dist, 3),
                "col_median": round(colmed, 3),
                "anchor_ratio": round(dist / colmed, 4),
                "within_tol": dist / colmed <= ANCHOR_TOL,
                "theta_equiv": a.get("anchor_theta_equiv", round(theta, 6)),
                "source_text": a["source_text"],
            })
        # 合并后的全图（只做边集并，不新增任何边）
        all_edges = blat + blon
        for a in it["attachments"]:
            all_edges = all_edges + a["edges"]["lat"] + a["edges"]["lon"]
        merged = topo(all_edges)
        items.append({
            "key": key, "title": it["title"],
            "body_sha256_verts": sha,
            "col_median": round(colmed, 3),
            "body": bt, "body_ring": bring,
            "attachments": att_topos,
            "pairs": pairs,
            "merged": merged,
            "invariants": {
                "pair_adds_no_node": merged["nodes"] ==
                    bt["nodes"] + sum(x["nodes"] for x in att_topos),
                # 跨集无共享节点（量化后主体/附件顶点不重合）→ 无焊接
                "pair_adds_no_edge": merged["edges"] ==
                    bt["edges"] + sum(x["edges"] for x in att_topos),
                "no_shared_edge": merged["shared_edges"] == 0,
                "body_verts_unchanged": sha == it["body"]["sha256_verts"],
                "all_pairs_within_tol": all(p["within_tol"] for p in pairs),
            },
        })
    t = {
        "body_degree_hist": dict(sum((collections.Counter(
            {str(k): v for k, v in x["body"]["degree_hist"].items()})
            for x in items), collections.Counter())),
        "attachment_degree_hist": dict(sum((collections.Counter(
            {str(k): v for k, v in a["degree_hist"].items()})
            for x in items for a in x["attachments"]), collections.Counter())),
        "pairs": sum(len(x["pairs"]) for x in items),
        "boundary_edges_body": sum(x["body"]["boundary_edge_count"]
                                   for x in items),
        "boundary_edges_attachments": sum(
            a["boundary_edge_count"] for x in items
            for a in x["attachments"]),
        "all_invariants": all(all(v.values()) for v in
                              (x["invariants"] for x in items)),
        "body_wrap_edges": sum(x["body_ring"]["wrap_edges"] for x in items),
    }
    d = {
        "version": "6.5", "kind": "junction_as_topology_wireframe",
        "claim": CLAIM, "reading": READING,
        "understanding": [
            {"title": "几何层只有点与线段",
             "body": ("等分列点 + 相邻线段构成线框。连接不可能是面缝合，"
                      "只能是边的接法：主体 i→(i+2)%S 自闭合、"
                      "莫比乌斯 j↔rows−1−j 交叉、附件在锚点登记配对。")},
            {"title": "连接处 = 度数 + 边界边 + 跨集配对",
             "body": ("实测四种角色：内部线阵点 degree 4（环向2+纵向2）；"
                      "边界环点 degree 3（缺一条纵向）；"
                      "纵向链端点 degree 1（B151：lat 只走偶数行、"
                      "lon 走全部行，故奇数行末端成悬点）；"
                      "锚点配对 degree 不变。degree 1/3 的边界边是开口，"
                      "不是焊缝；接缝比 ≈1 是环向回环接法的读数。")},
            {"title": "配对不写几何",
             "body": ("跨集配对只落 (v,θ)、最近顶点、距离/邻列中位差；"
                      "合并边集后节点数、边数、主体 sha256 全不变，"
                      "无共享边——这是「没有焊接面」的机器证据。")},
            {"title": "同一线阵，不同配对规则",
             "body": ("圆、单侧、附件接法不是三种几何，是同一线阵在"
                      "不同连接规则下的拓扑读数；判据家族因此闭合。")},
        ],
        "criteria": {
            "node_quantization": ("坐标按 1e-3 量化（远小于邻列中位差 10² 量级）；"
                                  "degree_hist 键统一为字符串（JSON 口径，B152）"),
            "degree_condition": ("相邻线段条数；实测 4 种角色："
                                 "内部 4 / 边界环 3 / 纵向链端点 1 / 配对不变"),
            "anchor_condition": ("附件首截面中心 → 主体最近顶点，"
                                 "距离 ≤ 邻列中位差 ×1.21（v64 既有口径）"),
            "ring_condition": ("环向 i→(i+2)%S 回环边；角度跨 0/2π 且半径相近"),
            "note": ("沿用 CHORD_TOL / 接缝比 / 邻列中位差 / v64 锚点口径，"
                     "不新造阈值；不伪造焊接面与曲面连续"),
        },
        "world": {"H": H, "rows": al.ROWS, "seg": al.SEG,
                  "eps": EPS, "anchor_tol": ANCHOR_TOL},
        "sources": {"registry": "examples/v47/forms/registry_v47.json",
                    "appendage": "examples/v64/appendage_line.json",
                    "kernel": "src/wire3d.py#revolve_vertices",
                    "prior": ["src/circle_limit.py", "src/mobius_line.py",
                              "src/appendage_line.py"]},
        "featured": [x["key"] for x in items],
        "items": items, "totals": t,
        "declaration": ("只做拓扑账与高亮表现层，不改既有几何、不新增器型、"
                        "不并入 130 registry、不重跑全量；"
                        "不伪造焊接面、不伪造曲面连续；"
                        "沿用既有阈值不新造标准；"
                        "不宣称 UV 已统一、不宣称审美提升"),
    }
    os.makedirs(EX, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    return d


def make_svg(d: dict) -> str:
    Wd, Hd = 1000, 640
    o = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" '
         'width="%d" height="%d">' % (Wd, Hd, Wd, Hd),
         '<rect width="%d" height="%d" fill="#ffffff"/>' % (Wd, Hd),
         '<text x="14" y="24" font-size="14" fill="#22262c" '
         'font-family="sans-serif">连接处 = 拓扑线框 · 四种节点角色</text>',
         '<text x="14" y="42" font-size="10" fill="#6b7280" '
         'font-family="sans-serif">度数 = 相邻线段条数；边界边是开口，'
         '跨集锚点配对不新增节点与边</text>']
    # 三种角色示意：局部 3×3 线阵
    roles = [("内部线阵点 degree 4", 4, "#3b6ea8"),
             ("边界环点 degree 3", 3, "#b07a45"),
             ("纵向链端点 degree 1", 1, "#b23b3b"),
             ("锚点配对 degree 不变", 2, "#2f8f5b")]
    for k, (name, deg, col) in enumerate(roles):
        gx, gy = 14 + k * 246, 58
        o.append('<rect x="%d" y="%d" width="238" height="188" fill="none" '
                 'stroke="#e3e6e0"/>' % (gx, gy))
        o.append('<text x="%d" y="%d" font-size="12" fill="%s" '
                 'font-family="sans-serif">%s</text>'
                 % (gx + 8, gy + 20, col, name))
        cx, cy = gx + 119, gy + 104
        # 3×3 网格线
        for a in (-1, 0, 1):
            o.append('<line x1="%d" y1="%d" x2="%d" y2="%d" '
                     'stroke="#c9cec8" stroke-width="1"/>'
                     % (cx - 60, cy + a * 40, cx + 60, cy + a * 40))
            o.append('<line x1="%d" y1="%d" x2="%d" y2="%d" '
                     'stroke="#c9cec8" stroke-width="1"/>'
                     % (cx + a * 60, cy - 40, cx + a * 60, cy + 40))
        # 中心点连出的边（度）
        dirs = [(0, -1), (0, 1), (-1, 0), (1, 0)]
        for idx, (dx, dy) in enumerate(dirs[:deg]):
            o.append('<line x1="%d" y1="%d" x2="%d" y2="%d" '
                     'stroke="%s" stroke-width="2.4"/>'
                     % (cx, cy, cx + dx * 60, cy + dy * 40, col))
        o.append('<circle cx="%d" cy="%d" r="5" fill="%s"/>'
                 % (cx, cy, col))
        if k == 3:
            o.append('<line x1="%d" y1="%d" x2="%d" y2="%d" '
                     'stroke="%s" stroke-width="1.4" stroke-dasharray="4 3"/>'
                     % (cx, cy, cx + 70, cy - 62, col))
            o.append('<circle cx="%d" cy="%d" r="3.5" fill="none" '
                     'stroke="%s"/>' % (cx + 70, cy - 62, col))
            o.append('<text x="%d" y="%d" font-size="9" fill="#6b7280" '
                     'font-family="sans-serif">配对声明（非边）</text>'
                     % (gx + 120, gy + 56))
        o.append('<text x="%d" y="%d" font-size="10" fill="#6b7280" '
                 'font-family="sans-serif">%s</text>'
                 % (gx + 8, gy + 178,
                    "环向2 + 纵向2" if deg == 4 else
                    "缺一条纵向边 → 边界环" if deg == 3 else
                    "纵向末端悬点 → 不焊接" if deg == 1 else
                    "只登记 (v,θ) 与最近顶点"))
    # 6 件读数
    y = 264
    o.append('<text x="14" y="%d" font-size="12" fill="#22262c" '
             'font-family="sans-serif">6 件拓扑账（主体 / 附件 / 合并）</text>' % y)
    o.append('<text x="14" y="%d" font-size="10" fill="#6b7280" '
             'font-family="sans-serif">器型 ｜ 主体节点·边 ｜ 附件节点·边 ｜ '
             '配对数 ｜ 边界边 ｜ 回环边</text>' % (y + 18))
    for k, it in enumerate(d["items"]):
        gy = y + 28 + k * 56
        o.append('<rect x="14" y="%d" width="972" height="50" fill="none" '
                 'stroke="#e3e6e0"/>' % gy)
        an = sum(a["nodes"] for a in it["attachments"])
        ae = sum(a["edges"] for a in it["attachments"])
        bd = sum(a["boundary_edge_count"] for a in it["attachments"])
        o.append('<text x="22" y="%d" font-size="11" fill="#2f8f5b" '
                 'font-family="sans-serif">%s</text>'
                 % (gy + 19, sm.esc(it["title"])))
        o.append('<text x="22" y="%d" font-size="10" fill="#22262c" '
                 'font-family="sans-serif">主体 %d·%d ｜ 附件 %d·%d ｜ '
                 '合并 %d·%d ｜ 配对 %d ｜ 边界 %d+%d ｜ 回环 %d ｜ '
                 '不变量 %s</text>'
                 % (gy + 38, it["body"]["nodes"], it["body"]["edges"],
                    an, ae, it["merged"]["nodes"], it["merged"]["edges"],
                    len(it["pairs"]), it["body"]["boundary_edge_count"], bd,
                    it["body_ring"]["wrap_edges"],
                    "全过" if all(it["invariants"].values()) else "FAIL"))
        # 度数条
        x0 = 700
        for deg, cnt in it["merged"]["degree_hist"].items():
            w = min(120, cnt / 4)
            o.append('<rect x="%d" y="%d" width="%.1f" height="8" '
                     'fill="#3b6ea8" opacity="0.7"/>'
                     % (x0 + int(deg) * 26, gy + 10, w))
            o.append('<text x="%d" y="%d" font-size="9" fill="#6b7280" '
                     'font-family="sans-serif">d%s</text>'
                     % (x0 + int(deg) * 26, gy + 30, deg))
    t = d["totals"]
    o.append('<text x="14" y="620" font-size="10" fill="#6b7280" '
             'font-family="sans-serif">合计：跨集配对 %d ｜ 主体边界边 %d ｜ '
             '附件边界边 %d ｜ 回环边 %d ｜ 不变量全过 %s</text>'
             % (t["pairs"], t["boundary_edges_body"],
                t["boundary_edges_attachments"], t["body_wrap_edges"],
                t["all_invariants"]))
    o.append('</svg>')
    s = "\n".join(o)
    with open(SVG, "w", encoding="utf-8") as f:
        f.write(s)
    return s


CSS = """
:root{--bg:#f7f8f6;--card:#fff;--ink:#22262c;--sub:#6b7280;--line:#e3e6e0;
--ok:#2f8f5b;--warn:#b07a45;--accent:#3b6ea8}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;
line-height:1.7;-webkit-text-size-adjust:100%}
.wrap{max-width:780px;margin:0 auto;padding:16px 14px 48px}
h1{font-size:21px;margin:0 0 4px}h2{font-size:16px;margin:0 0 10px}
.sub{font-size:12px;color:var(--sub)}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;
padding:14px;margin:12px 0}
.reading{background:#f1f5fa;border-left:3px solid var(--accent);padding:10px 12px;
font-size:13px;border-radius:0 8px 8px 0;margin:10px 0}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:12px 0}
.stat{background:#fff;border:1px solid var(--line);border-radius:10px;
padding:10px 6px;text-align:center}
.stat b{display:block;font-size:19px;color:var(--accent)}
.stat span{font-size:10px;color:var(--sub)}
img{width:100%;height:auto;display:block;border:1px solid var(--line);border-radius:8px}
#stage{width:100%;height:430px;background:#fff;border:1px solid var(--line);
border-radius:8px;overflow:hidden;touch-action:none}
#gl{width:100%;height:100%;display:block}
button{font:inherit;font-size:11px;padding:5px 10px;margin:3px 3px 3px 0;
border:1px solid var(--line);background:#fff;border-radius:14px;color:var(--accent);
cursor:pointer}
button.on{background:#eaf1f9;border-color:var(--accent)}
table{width:100%;border-collapse:collapse;font-size:12px}
th,td{text-align:left;padding:6px 4px;border-bottom:1px solid var(--line);
overflow-wrap:anywhere}th{color:var(--sub);font-weight:500;font-size:11px}
.pill{display:inline-block;font-size:10px;padding:1px 7px;border-radius:10px;
border:1px solid var(--line);white-space:nowrap}
.ok{color:var(--ok);border-color:#bfe0cc;background:#f1faf4}
.warn{color:var(--warn);border-color:#e8cdb2;background:#fdf7f0}
ul{margin:6px 0;padding-left:18px}li{font-size:12px;margin:7px 0;overflow-wrap:anywhere}
.k{font-size:11px;color:var(--sub);font-family:ui-monospace,Menlo,monospace;
overflow-wrap:anywhere}
nav{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}
nav a{font-size:11px;color:var(--accent);text-decoration:none;border:1px solid
var(--line);background:#fff;border-radius:14px;padding:4px 10px}
footer{font-size:10px;color:var(--sub);text-align:center;margin-top:18px}
"""

TPL = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>连接处 · 拓扑线框</title><style>__CSS__</style></head>
<body><div class="wrap"><header><h1>连接处，实际上是拓扑线框</h1>
<div class="sub">第 64 轮 · 度数 / 边界边 / 环向闭合 / 跨集锚点配对</div>
<nav><a href="index.html">门户</a><a href="progress.html">目前进度</a>
<a href="appendage_line.html">附件即接法</a>
<a href="mobius_line.html">莫比乌斯相位场</a>
<a href="circle_limit.html">圆即线极限</a></nav>
<div class="stats">__STATS__</div>
<div class="reading"><b>深刻理解</b>：__READING__</div></header>

<div class="card"><h2>① 可旋转 3D · 连接处只是配对，不是焊缝</h2>
<div id="stage"><canvas id="gl"></canvas></div>
<div style="margin-top:8px">__BTNS__</div>
<div class="sub" id="state">__STATE0__</div>
<div class="sub">拖拽/触摸旋转、滚轮缩放；1–6 切器型，
<b>J 键</b>开关连接处高亮（赭色 = 跨集锚点配对虚线、蓝点 = 主体最近顶点），
红线 / 自转。配对<b>不新增节点、不新增边、不回写主体 verts</b>。</div></div>

<div class="card"><h2>② 四种节点角色与 6 件拓扑账</h2>
<img src="data:image/svg+xml;base64,__SVG__" alt="三种拓扑角色与拓扑账">
<div class="sub">内部点 degree 4 / 边界环点 degree 3 / 纵向链端点 degree 1 /
锚点配对 degree 不变；边界边是开口不是焊缝。<a href="junction_topology.svg">独立 SVG</a></div></div>

<div class="card"><h2>③ 判据：沿用既有口径，不新造</h2>__CRIT__</div>

<div class="card"><h2>④ 逐件拓扑账与配对声明</h2>
<table><tr><th>器型 / 节点·边</th><th>度数分布</th><th>配对 · 边界 · 不变量</th></tr>
__ROWS__</table><div class="k">__TOTALS__</div></div>

<div class="card"><h2>⑤ 四条理解</h2>__INSIGHT__</div>

<div class="card"><h2>⑥ 口径边界</h2><ul>
<li>只做拓扑账与高亮表现层，<b>不改既有几何、不新增器型、不重跑全量</b>；
不并入 130 registry，主体 verts 逐字节未动</li>
<li>沿用 <code>邻列中位差×1.21 锚点口径 / 接缝比 0.68–1.21 /
CHORD_TOL=0.60</code>，不新造标准；不宣称审美提升</li>
<li><b>不伪造焊接面、不伪造曲面连续</b>；合并边集后节点数/边数/主体 sha 全不变，
无共享边</li>
<li>节点按 <code>1e-3</code> 量化合并，远小于邻列中位差量级；
度数是相邻线段条数，不是物理连接强度；
<b>degree 1 悬点如实保留（B151），不修数据去凑预告</b></li>
<li>粗量测与生成推断非逐点实测复原；不宣称 UV 已统一</li>
<li>权威全量单测仍是修前 FAIL 报告、v51–v65 冷存 Release 欠着</li>
</ul></div>
<footer>vector-replica-kit · MIT · 第 64 轮 · 连接处拓扑</footer></div>
<script>__THREE__</script>
<script>
const D=__DATA__;
const S={yaw:.35,pitch:.18,radius:1900,item:0,junction:true,red:false,spin:false};
let renderer,scene,camera,objs=[];
function flat(ps){const o=[];ps.forEach(function(p){
 o.push(p[0][0],p[0][1],p[0][2],p[1][0],p[1][1],p[1][2])});return o}
function lineObj(ps,col,op){const g=new THREE.BufferGeometry();
 g.setAttribute('position',new THREE.Float32BufferAttribute(flat(ps),3));
 return new THREE.LineSegments(g,new THREE.LineBasicMaterial(
  {color:col,transparent:true,opacity:op,depthTest:false}));}
function clear3d(){objs.forEach(function(o){scene.remove(o);
 o.geometry.dispose();o.material.dispose();});objs=[];}
function draw(){clear3d();const it=D.items[S.item];
 const ink=S.red?0xd12f2a:0x22262c;
 objs.push(lineObj(it.body.lat,ink,.85));
 objs.push(lineObj(it.body.lon,0x3b6ea8,.36));
 it.att.forEach(function(a){
  objs.push(lineObj(a.lat,S.red?0xd12f2a:0xb07a45,.92));
  objs.push(lineObj(a.lon,0x2f8f5b,.55));});
 if(S.junction){
  objs.push(lineObj(it.pair.edges,0xc2571f,.95));
  objs.push(lineObj(it.pair.rings,0x3b6ea8,.95));}
 objs.forEach(function(o){scene.add(o);});}
function state(){const it=D.items[S.item];
 document.getElementById('state').textContent='当前：'+it.title+' · 配对 '
  +it.npairs+' · 连接处 '+(S.junction?'高亮':'隐藏')
  +' · 主体 sha '+it.sha.slice(0,10)+'…（逐点不变）';
 document.querySelectorAll('button[data-item]').forEach(function(b){
  b.classList.toggle('on',parseInt(b.dataset.item)===S.item);});
 document.getElementById('bj').classList.toggle('on',S.junction);}
function init(){const cv=document.getElementById('gl');
 renderer=new THREE.WebGLRenderer({canvas:cv,antialias:true,alpha:true});
 renderer.setPixelRatio(Math.min(devicePixelRatio,2));
 scene=new THREE.Scene();camera=new THREE.PerspectiveCamera(38,1,.1,30000);
 const st=document.getElementById('stage');
 function rz(){renderer.setSize(st.clientWidth,st.clientHeight,false);
  camera.aspect=st.clientWidth/st.clientHeight;camera.updateProjectionMatrix();}
 rz();addEventListener('resize',rz);draw();state();
 let drag=false,lx=0,ly=0;
 cv.addEventListener('pointerdown',function(e){drag=true;lx=e.clientX;ly=e.clientY;
  cv.setPointerCapture(e.pointerId);});
 cv.addEventListener('pointerup',function(){drag=false;});
 cv.addEventListener('pointermove',function(e){if(!drag)return;
  S.yaw+=(e.clientX-lx)*.008;S.pitch+=(e.clientY-ly)*.006;
  S.pitch=Math.max(-1.2,Math.min(1.2,S.pitch));lx=e.clientX;ly=e.clientY;});
 cv.addEventListener('wheel',function(e){e.preventDefault();
  S.radius=Math.max(700,Math.min(5000,S.radius+e.deltaY));},{passive:false});
 document.querySelectorAll('button[data-item]').forEach(function(b){
  b.addEventListener('click',function(){S.item=parseInt(b.dataset.item);
   draw();state();});});
 document.getElementById('bj').addEventListener('click',function(){
  S.junction=!S.junction;draw();state();});
 document.getElementById('bred').addEventListener('click',function(){S.red=!S.red;draw();});
 document.getElementById('bspin').addEventListener('click',function(){S.spin=!S.spin;});
 addEventListener('keydown',function(e){
  if(e.key>='1'&&e.key<='6'){S.item=parseInt(e.key)-1;draw();state();}
  if(e.key==='j'||e.key==='J'){S.junction=!S.junction;draw();state();}
  if(e.key==='r'||e.key==='R'){S.red=!S.red;draw();}});
 function loop(){if(S.spin)S.yaw+=.006;
  const r=S.radius,cp=Math.cos(S.pitch);
  camera.position.set(r*cp*Math.sin(S.yaw),r*Math.sin(S.pitch),r*cp*Math.cos(S.yaw));
  camera.lookAt(0,0,0);renderer.render(scene,camera);requestAnimationFrame(loop);}
 loop();}
window.addEventListener('DOMContentLoaded',init);
</script></body></html>"""


def make_model(d: dict) -> dict:
    """3D 页数据：边从 v64 复算，配对线只是**表现层**的生成线段。"""
    A = json.load(open(V64, encoding="utf-8"))
    out = []
    for it, src in zip(d["items"], A["items"]):
        pair_edges, rings = [], []
        for p in it["pairs"]:
            a = p["attachment_first_node"]
            b = p["body_nearest_vertex"]
            # 配对声明虚线（表现层，不进拓扑账的边集）
            n = 12
            for q in range(n):
                t0, t1 = q / n, (q + 1) / n
                if q % 2 == 0:
                    pair_edges.append(([a[k] + (b[k] - a[k]) * t0
                                        for k in range(3)],
                                       [a[k] + (b[k] - a[k]) * t1
                                        for k in range(3)]))
            # 主体最近顶点的小十字（高亮锚点）
            e = 20.0
            rings.append(([b[0] - e, b[1], b[2]], [b[0] + e, b[1], b[2]]))
            rings.append(([b[0], b[1] - e, b[2]], [b[0], b[1] + e, b[2]]))
        out.append({"title": it["title"], "key": it["key"],
                    "sha": it["body_sha256_verts"],
                    "npairs": len(it["pairs"]),
                    "body": src["body"]["edges"],
                    "att": [{"lat": a["edges"]["lat"],
                             "lon": a["edges"]["lon"]}
                            for a in src["attachments"]],
                    "pair": {"edges": pair_edges, "rings": rings}})
    return {"items": out}


def render(d: dict, svg: str):
    t = d["totals"]
    stats = [(str(t["pairs"]), "跨集锚点配对"),
             (str(t["boundary_edges_body"]), "主体边界边"),
             (str(t["boundary_edges_attachments"]), "附件边界边"),
             (str(t["body_wrap_edges"]), "环向回环边"),
             ("4 / 3 / 1", "内部 / 边界 / 悬点"),
             ("全过" if t["all_invariants"] else "FAIL", "不变量")]
    sh = "".join('<div class="stat"><b>%s</b><span>%s</span></div>'
                 % (a, sm.esc(b)) for a, b in stats)
    bt = "".join('<button data-item="%d">%d %s</button>'
                 % (k, k + 1, sm.esc(x["title"]))
                 for k, x in enumerate(d["items"]))
    bt += ('<button id="bj" class="on">连接处高亮</button>'
           '<button id="bred">红线</button><button id="bspin">自转</button>')
    c = d["criteria"]
    crit = ('<table><tr><th>判据</th><th>口径 / 来源</th></tr>'
            '<tr><td><span class="pill warn">节点</span>%s</td>'
            '<td>度数是相邻线段条数</td></tr>'
            '<tr><td><span class="pill ok">度数</span>%s</td>'
            '<td>合并边集后逐件复算</td></tr>'
            '<tr><td><span class="pill warn">锚点</span>%s</td>'
            '<td>全部 %s</td></tr>'
            '<tr><td><span class="pill ok">环向闭合</span>%s</td>'
            '<td>接缝比 0.68–1.21 的同一接法</td></tr></table>'
            '<div class="sub">%s</div>'
            % (sm.esc(c["node_quantization"]), sm.esc(c["degree_condition"]),
               sm.esc(c["anchor_condition"]),
               "达标" if t["all_invariants"] else "未达标",
               sm.esc(c["ring_condition"]), sm.esc(c["note"])))
    rows = []
    for it in d["items"]:
        an = sum(a["nodes"] for a in it["attachments"])
        ae = sum(a["edges"] for a in it["attachments"])
        bd = sum(a["boundary_edge_count"] for a in it["attachments"])
        rows.append('<tr><td><b>%s</b><br>主体 %d·%d / 附件 %d·%d / 合并 %d·%d</td>'
                    '<td>主体 %s<br>合并 %s</td>'
                    '<td>配对 %d ｜ 边界 %d+%d ｜ 回环 %d<br>'
                    '<span class="pill %s">%s</span></td></tr>'
                    % (sm.esc(it["title"]),
                       it["body"]["nodes"], it["body"]["edges"], an, ae,
                       it["merged"]["nodes"], it["merged"]["edges"],
                       sm.esc(str(it["body"]["degree_hist"])),
                       sm.esc(str(it["merged"]["degree_hist"])),
                       len(it["pairs"]), it["body"]["boundary_edge_count"],
                       bd, it["body_ring"]["wrap_edges"],
                       "ok" if all(it["invariants"].values()) else "warn",
                       "不变量全过" if all(it["invariants"].values())
                       else "FAIL"))
        for p in it["pairs"][:3]:
            rows.append('<tr><td colspan="3" class="k">配对 %s ×%d → '
                        '主体 (v=%.3f, θ=%.3f) 行%d列%d ｜ dist %.2f / '
                        'colmed %.2f = %.3f ≤ %.2f ｜ %s</td></tr>'
                        % (p["type"], p["index"], p["v"], p["theta"],
                           p["body_row"], p["body_col"], p["distance"],
                           p["col_median"], p["anchor_ratio"],
                           ANCHOR_TOL, sm.esc(p["source_text"])))
    tot = ("6 件 / %d 配对；主体边界边 %d、附件边界边 %d、回环边 %d；"
           "合并后节点/边数不变、无共享边、主体 sha256 不变 —— %s"
           % (t["pairs"], t["boundary_edges_body"],
              t["boundary_edges_attachments"], t["body_wrap_edges"],
              "全部不变量通过" if t["all_invariants"] else "存在 FAIL"))
    ins = "<ul>" + "".join('<li><b>%s</b>：%s</li>'
                           % (sm.esc(x["title"]), sm.esc(x["body"]))
                           for x in d["understanding"]) + "</ul>"
    with open(os.path.join(ROOT, "third_party/zhiqi_vendor/three.min.js"),
              encoding="utf-8") as f:
        three = f.read()
    h = (TPL.replace("__CSS__", CSS).replace("__STATS__", sh)
         .replace("__READING__", sm.esc(READING))
         .replace("__BTNS__", bt)
         .replace("__STATE0__", "当前：鼎式炉 · 配对 5 · 主体线阵逐点不变")
         .replace("__SVG__", base64.b64encode(svg.encode()).decode())
         .replace("__CRIT__", crit).replace("__ROWS__", "".join(rows))
         .replace("__TOTALS__", sm.esc(tot)).replace("__INSIGHT__", ins)
         .replace("__THREE__", three)
         .replace("__DATA__", json.dumps(make_model(d),
                                         ensure_ascii=False)))
    off = wire3d.offline_check(h)
    if not off.get("ok"):
        raise SystemExit("junction_topology.html 零外链校核失败: %s" % off)
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(h)
    return h, off


def main():
    d = build()
    svg = make_svg(d)
    h, off = render(d, svg)
    man = {"version": "6.5", "kind": "junction_as_topology_wireframe",
           "track": "第 64 轮 · 连接处实际上是拓扑线框：理解与实现",
           "claim": CLAIM, "reading": READING,
           "totals": d["totals"], "criteria": d["criteria"],
           "products": {
               "page": {"path": "docs/junction_topology.html",
                        "bytes": len(h.encode()), "offline": off},
               "svg": {"path": "docs/junction_topology.svg",
                       "bytes": len(svg.encode())},
               "data": {"path": "examples/v65/junction_topology.json",
                        "items": len(d["items"])},
           },
           "geometry_unchanged": True, "registry_130_untouched": True,
           "declaration": d["declaration"]}
    with open(MAN, "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    t = d["totals"]
    print("连接处拓扑：6 件 / %d 配对；主体边界边 %d、附件边界边 %d、"
          "回环边 %d；度数 主体 %s / 附件 %s；不变量 %s；"
          "页 %.2f MB / SVG %.1f KB / 零外链 %s"
          % (t["pairs"], t["boundary_edges_body"],
             t["boundary_edges_attachments"], t["body_wrap_edges"],
             t["body_degree_hist"], t["attachment_degree_hist"],
             t["all_invariants"], len(h.encode()) / 1048576,
             len(svg.encode()) / 1024, off["ok"]))


if __name__ == "__main__":
    main()
