#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fusion_3d.py — v2.9：把 AI 生图创新**沉回拓扑线框可旋转 3D 主产物**

前两轮的 AI 成果分别停在「AI 素材页」(v2.7) 与「长卷谱系页」(v2.8)，
用户点名的是「拓扑线框可旋转的 3D」——所以这一层做四件落地：

  1. 第 4 母本：v2.8 的 gen4 设计基因 → 参数化重绘 → 整圈闭合 → UV 上器
  2. 象层对照：2 张 AI 成器渲染图（把长卷绕到瓶上）作为「象」，
     与同一 3D 模型的正视线框「形」并排；线框始终叠层证形没漂
  3. 材质相实时化：v2.7 的四相位图从「旁边看」升级为 **3D 页内实时切釉色壳**，
     模型顶点一个不动（单变量原则）
  4. 设计基因落到几何：gen4 的六层带界投影成 3D 器身 5 条分带环线，
     AI 的层节奏意见第一次改写了几何标注层，而不只是贴图

口径沿用仓库「渲染图证象，线框图证形没漂」；AI 图全部生成推断、
落盘冻结、展示层遮罩平台标记；判据区间 0.68–1.21 一个数不动。
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d_ab      # noqa: E402
import ai_art         # noqa: E402
import design_genome  # noqa: E402

ASSETS = os.path.join(ROOT, "examples/fusion/assets")
CREATIVE = os.path.join(ROOT, "examples/creative_loop/creative.manifest.json")

FUSION_PROVENANCE = {
    "成器象层_梅瓶_gen4.png": {
        "seed": 4, "kind": "Image2Image(gen4 长卷 + 素坯梅瓶)",
        "url": "http://yb.woa.com/Df3eQlzdv6t", "gen_id": "61b297022529",
        "prompt": ("第一张 gen4 六层展开长卷，第二张素白梅瓶；把纹样按器型"
                   "绕成整圈，出 3:4 博物馆展陈渲染；去水印"),
        "role": "象层参照 · 经典梅瓶",
    },
    "成器象层_星棱六瓣瓶.png": {
        "seed": 6, "kind": "Image2Image(概念器型 + gen4 长卷)",
        "url": "http://yb.woa.com/58fTl3jywCd", "gen_id": "22fcdaeb0c7e",
        "prompt": ("第一张星棱六瓣瓶概念图，第二张 gen4 长卷；保留六道棱脊与"
                   "六瓣花口，六层纹样绕成整圈，出 3:4 展陈渲染；去水印"),
        "role": "象层参照 · 生成式器型",
    },
}

# 四相材质：颜色/透明度是**视觉层参数**，不参与任何顶点计算
PHASES = [
    {"name": "素坯", "color": "#ffffff", "opacity": 0.0,
     "note": "原始贴图，无釉色覆盖（基准）"},
    {"name": "汝窑开片", "color": "#a8c6c0", "opacity": 0.30,
     "note": "天青釉色视觉近似，非物理釉面"},
    {"name": "宜兴紫泥", "color": "#6b4436", "opacity": 0.34,
     "note": "深赭紫哑光视觉近似"},
    {"name": "德化白瓷", "color": "#fff4dc", "opacity": 0.26,
     "note": "象牙白高光视觉近似"},
    {"name": "白瓷描金", "color": "#d8b25a", "opacity": 0.24,
     "note": "暖金色调视觉近似"},
]


def _sha(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _jpeg(im: Image.Image, width: int = 900, q: int = 82) -> str:
    im = im.convert("RGB")
    if im.width > width:
        im.thumbnail((width, 2400), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, format="JPEG", quality=q, optimize=True)
    return ("data:image/jpeg;base64," +
            base64.b64encode(b.getvalue()).decode("ascii"))


def provenance() -> dict:
    out = {}
    for name, meta in FUSION_PROVENANCE.items():
        p = os.path.join(ASSETS, name)
        with Image.open(p) as im:
            size = list(im.size)
        out[name] = {**meta, "sha256": _sha(p), "size": size,
                     "frozen_on_disk": True,
                     "watermark": ("生成指令要求去水印但模型未完全执行；"
                                   "展示层统一遮罩，原始冻结图保留标记作证"),
                     "declaration": "生成推断（AI 成器想象图，非实测器物照片）"}
    return out


def gen4_scroll() -> dict:
    """v2.8 终代设计基因 → 参数化重绘 → 闭合 → 作为第 4 个 UV 母本。"""
    with open(CREATIVE, encoding="utf-8") as f:
        m = json.load(f)
    genome = m["generations"][4]["genome"]
    r = design_genome.render_from_genome(genome)
    return {
        "data_uri": r["data_uri"],
        "original_seam": {"seam_ratio": r["seam"]["seam_ratio"],
                          "closed": r["seam"]["closed"],
                          "label": "设计基因参数化生成（无 AI 原卷）"},
        "seam": r["seam"],
        "tile": {"period_px": "程序等分", "unit_count": "—",
                 "unit_width": "—", "output_width": 2024,
                 "note": "层高/密度/主色由 gen4 基因组驱动"},
        "calibration": r["calibration"],
        "bands": r["bands"],
        "genome": genome,
        "declaration": "生成推断的设计基因参数化母本（非真迹、非 AI 位图）",
    }


def image_layers() -> list:
    """2 张 AI 成器图 → 展示层遮罩 → 内联 data URI。"""
    out = []
    for name, meta in FUSION_PROVENANCE.items():
        p = os.path.join(ASSETS, name)
        with Image.open(p) as im:
            clean = Image.fromarray(
                ai_art.remove_watermark(
                    np.asarray(im.convert("RGB")).copy()), "RGB")
            out.append({"name": meta["role"], "data_uri": _jpeg(clean),
                        "source": name,
                        "declaration": "生成推断 · 象层参照，不作几何依据"})
    return out


def band_edges() -> dict:
    with open(CREATIVE, encoding="utf-8") as f:
        m = json.load(f)
    g0 = m["generations"][0]["genome"]
    g4 = m["generations"][4]["genome"]
    return {"edges": g4["band_edges"],
            "baseline_edges": g0["band_edges"],
            "names": ["口沿回纹", "肩部蕉叶", "如意云肩",
                      "腹部主纹", "变形莲瓣", "海水江崖足"],
            "delta": m["absorption_proof"]["gen0_to_gen4_delta"],
            "note": ("gen4 层界投影到 3D 器身高度画 5 条分带环线；"
                     "AI 的层节奏意见改写几何标注层，顶点本身不变")}


def build_pack() -> dict:
    """汇总：4 母本 + 2 象层 + 5 材质相 + 基因分带 + 溯源。"""
    prog = wire3d_ab.build_pattern_pack()
    ai = ai_art.build_all_ai()
    scrolls = {
        "AI 青花六层": {
            "data_uri": ai["scrolls"]["AI 青花六层"]["data_uri"],
            "original_seam": ai["scrolls"]["AI 青花六层"]["original_seam"],
            "seam": ai["scrolls"]["AI 青花六层"]["seam"],
            "tile": ai["scrolls"]["AI 青花六层"]["tile"],
            "calibration": {"k": ai["scrolls"]["AI 青花六层"]["calibration"]["k"],
                            "strength": ai["scrolls"]["AI 青花六层"]["calibration"]["strength"]},
        },
        "AI 星云青花": {
            "data_uri": ai["scrolls"]["AI 星云青花"]["data_uri"],
            "original_seam": ai["scrolls"]["AI 星云青花"]["original_seam"],
            "seam": ai["scrolls"]["AI 星云青花"]["seam"],
            "tile": ai["scrolls"]["AI 星云青花"]["tile"],
            "calibration": {"k": ai["scrolls"]["AI 星云青花"]["calibration"]["k"],
                            "strength": ai["scrolls"]["AI 星云青花"]["calibration"]["strength"]},
        },
        "程序化六层": {
            "data_uri": prog["data_uri"],
            "original_seam": prog["seam"], "seam": prog["seam"],
            "tile": {"period_px": "—", "unit_count": "—",
                     "unit_width": "—",
                     "output_width": prog["crop"]["output_width"]},
            "calibration": {"k": prog["crop"]["k"],
                            "strength": prog["crop"]["strength"]},
        },
        "gen4 · 设计基因终代": gen4_scroll(),
    }
    return {
        "scrolls": scrolls,
        "phases": PHASES,
        "images": image_layers(),
        "bands": band_edges(),
        "provenance": provenance(),
        "gallery": {"phases": [{k: v for k, v in p.items()
                                if k != "data_uri"}
                               for p in ai["gallery"]["phases"]],
                    "max_dev_across_phases": ai["gallery"]["max_dev_across_phases"],
                    "judge": ai["gallery"]["judge"],
                    "note": ai["gallery"]["note"]},
        "judge_interval": [0.68, 1.21],
        "declaration": ("AI 图与基因均为生成推断；象层只证「象」、"
                        "线框证「形没漂」；材质相是视觉层，不改任何顶点"),
    }
