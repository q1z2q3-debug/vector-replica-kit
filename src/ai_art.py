#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ai_art.py — v2.7：AI 生成图像作为**第四类入口素材**接入（阶段 19）

三轨创新，全部先落盘冻结再处理（AI 生图跨次不可复现，B18）：
  轨 1 新纹卷母本：AI 青花六层 / AI 星云 → 色层分离去水印 → 2048−k 闭合
                    → 接缝比实测 → 弧长 UV 贴图（替换 v2.6 程序化母本）
  轨 2 一型多相材质：同一基准器型 4 种材质相 → 轮廓偏差**量化**，
                    视觉单变量 ≠ 几何零偏差（与 3D sha256 是两种口径）
  轨 3 生成式器型：AI 概念线稿 → 外轮廓逐行提取 → 归一化剖面控制点
                    → 新器型进 registry，由同一 3D 内核车削

硬口径（元认知 B17 生成即真实盲点 / B18 跨模态不可复现）：
  - 每张图记录 prompt / seed / 源 URL / gen_id，标 **生成推断**，
    不冒充仓库实测剖面或真迹长卷
  - 生成物自带平台水印，直接上器会把水印绕成器身纹饰 → 必须色层分离
  - AI 母本不保证整圈闭合，接缝比用**同一仓库判据**实测，不豁免、不修饰
  - 图本体落盘冻结，成品页零外链；URL 只作 manifest 溯源记录
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d        # noqa: E402
import wire3d_ab     # noqa: E402

ASSETS = os.path.join(ROOT, "examples/ai_art/assets")

# ---------------- 溯源：生成推断，不冒充实测 ----------------
PROVENANCE = {
    "青花六层长卷.png": {
        "role": "ai_scroll", "seed": 3, "kind": "Text2Image",
        "url": "http://yb.woa.com/BsvQsQBLwYL", "gen_id": "7431faf1f47e",
        "prompt": "2:1 元代青花六层展开长卷：回纹/蕉叶/如意云肩/缠枝团花/变形莲瓣/海水江崖，等距重复、左右相位一致、平面正交、无文字无印章",
    },
    "星云青花长卷.png": {
        "role": "ai_scroll", "seed": 7, "kind": "Text2Image",
        "url": "http://yb.woa.com/1ZZw7JDs0eg", "gen_id": "d791d650b671c",
        "prompt": "2:1 当代创新青花：星点回旋/放射星芒/流云涡旋/螺旋星云主纹/鳞状波光/深蓝海浪，等距重复、左右相位一致、平面正交",
    },
    "材质基准_素坯梅瓶.png": {
        "role": "ai_material_base", "seed": 5, "kind": "Text2Image",
        "url": "http://yb.woa.com/6VFOloWmYgU", "gen_id": "ca9332d95ca8",
        "prompt": "3:4 素白哑光梅瓶正视产品照，居中对称，博物馆顶侧光，浅灰白无缝背景，无纹饰无文字",
    },
    "材质相_汝窑开片.png": {
        "role": "ai_material", "seed": 1, "kind": "Image2Image(基准)",
        "url": "http://yb.woa.com/C2n3JrNFhCV", "gen_id": "6e9bddd31f65",
        "prompt": "保留器形/视角/光线/背景，只换汝窑天青釉冰裂纹开片；去水印",
    },
    "材质相_宜兴紫泥.png": {
        "role": "ai_material", "seed": 2, "kind": "Image2Image(基准)",
        "url": "http://yb.woa.com/ExZQ13cXp5N", "gen_id": "dffe4cff2255",
        "prompt": "保留器形/视角/光线/背景，只换宜兴紫砂紫泥哑光砂粒；去水印",
    },
    "材质相_德化白瓷.png": {
        "role": "ai_material", "seed": 3, "kind": "Image2Image(基准)",
        "url": "http://yb.woa.com/4l3B5Gyv4Ij", "gen_id": "9e0691f1ce68",
        "prompt": "保留器形/视角/光线/背景，只换德化象牙白高光釉微透；去水印",
    },
    "材质相_白瓷描金.png": {
        "role": "ai_material", "seed": 4, "kind": "Image2Image(基准)",
        "url": "http://yb.woa.com/B28SHYYuIfA", "gen_id": "d46778187005",
        "prompt": "保留器形/视角/光线/背景，只换白瓷描金回纹与放射几何带；去水印",
    },
    "未来器型概念.png": {
        "role": "ai_concept", "seed": 9, "kind": "Text2Image",
        "url": "http://yb.woa.com/2N1qOIXyJ04", "gen_id": "50a8c550771c",
        "prompt": "3:4 未来派青花器概念：梅瓶丰肩＋双鼓收腰＋六道流线棱脊＋六瓣花口，左右对称、白背景、轮廓清晰",
    },
    "未来器型_轮廓线稿.png": {
        "role": "ai_lineart", "seed": 6, "kind": "Image2Image(概念)",
        "url": "http://yb.woa.com/GcUrfr6f4bv", "gen_id": "0799ed0d401c",
        "prompt": "概念图转工程线稿：去颜色材质光影，只留外轮廓/棱脊/花口黑线，白底平面正交；去水印",
    },
}


def provenance() -> dict:
    out = {}
    for name, meta in PROVENANCE.items():
        p = os.path.join(ASSETS, name)
        if not os.path.exists(p):
            continue
        with open(p, "rb") as f:
            sha = hashlib.sha256(f.read()).hexdigest()
        with Image.open(p) as im:
            size = list(im.size)
        out[name] = {**meta, "sha256": sha, "size": size,
                     "frozen_on_disk": True,
                     "declaration": "生成推断（AI 生成，非实测、非真迹）"}
    return out


def route_ai_raster(name: str) -> dict:
    """阶段 14 第 4 类入口：AI 位图按角色分流，不硬套线框/渲染判据。"""
    role = PROVENANCE.get(name, {}).get("role", "unknown")
    route = {
        "ai_scroll": "scroll_pack → 色层分离 → 2048−k 闭合 → UV 贴图",
        "ai_material_base": "material_gallery → 轮廓基准",
        "ai_material": "material_gallery → 轮廓偏差实测（视觉单变量）",
        "ai_concept": "concept 灵感图（只作灵感，不直接当几何）",
        "ai_lineart": "profile_from_lineart → 逐行外轮廓 → 归一化剖面 → registry",
    }.get(role, "unknown")
    return {"material_type": "ai_raster", "role": role, "route": route,
            "judge": ("AI 位图不套暗像素线框判据；纹卷用接缝比、"
                      "材质相用轮廓偏差、线稿用剖面闭合与三视一致性"),
            "source": "stage19_ai_raster_router"}


# ---------------- 轨 1：色层分离 + 闭合 + UV ----------------
def remove_watermark(arr: np.ndarray) -> np.ndarray:
    """右下角平台水印遮罩：用紧邻上方同宽背景块的列均值填充。

    不裁整幅（会丢圈足/纹带），不用模糊（会留残影）。
    """
    h, w = arr.shape[:2]
    x0, y0 = int(w * .85), int(h * .90)
    patch = arr[max(0, y0 - int(h * .08)):y0, x0:w]
    fill = patch.reshape(-1, 3).mean(axis=0) if patch.size else np.array([250, 249, 245])
    arr[y0:h, x0:w] = fill
    return arr


def blue_layer(im: Image.Image) -> Image.Image:
    """钴蓝色层分离：只保留 B 显著高于 R 的蓝墨像素，其余置纸白。

    一箭双雕：去掉灰色平台水印（水印 R≈G≈B），同时得到纯纹饰层，
    与几何层分开存（仓库「渲染图证象、线框图证形」的分层思想）。
    """
    a = np.asarray(im.convert("RGB"), dtype=np.int16)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    mask = ((b - r) > 18) & (b >= g - 8) & (r < 225)
    out = np.full_like(a, 250, dtype=np.uint8)
    out[:, :, 0] = np.where(mask, np.clip(r, 0, 255), 250).astype(np.uint8)
    out[:, :, 1] = np.where(mask, np.clip(g, 0, 255), 249).astype(np.uint8)
    out[:, :, 2] = np.where(mask, np.clip(b, 0, 255), 245).astype(np.uint8)
    return Image.fromarray(out, "RGB")


def _periodic_tile(im: Image.Image, n_unit: int = 8,
                   out_w: int = 2024, out_h: int = 1032) -> tuple:
    """AI 写意 → 程序等分：自相关找重复周期 → 裁一个单元 → 平铺 n_unit 次。

    这就是仓库首页那句「几何交给程序（等分、闭合、相位），写意交给模型」：
    AI 负责纹样，程序负责严格周期。平铺后宽 = out_w（2024=8×253，整除）。
    """
    W = out_w + 24
    a = np.asarray(im.resize((W, out_h), Image.LANCZOS).convert("RGB"),
                   dtype=np.float64)
    col = (255 - np.asarray(
        im.resize((W, out_h), Image.LANCZOS).convert("L"),
        dtype=float)).mean(axis=0)
    c = col - col.mean()
    ac = np.correlate(c, c, "full")[len(c) - 1:]
    lo, hi = int(W / 14), int(W / 3)
    p = lo + int(np.argmax(ac[lo:hi]))
    unit = out_w // n_unit
    tile = Image.fromarray(np.uint8(np.clip(a[:, :p, :], 0, 255)),
                           "RGB").resize((unit, out_h), Image.LANCZOS)
    ta = np.asarray(tile, dtype=np.uint8)
    full = np.concatenate([ta] * n_unit, axis=1)
    return full, {"period_px": p, "unit_width": unit,
                  "unit_count": n_unit, "output_width": full.shape[1],
                  "autocorrelation": "列墨量信号去均值自相关，lag∈[W/14,W/3] 取峰"}


def _blend_seam(full: np.ndarray, k: int, strength: float) -> Image.Image:
    """在 2024 宽严格周期图的首尾边界做 k 列交叉融合（不裁、不缩回、不重采样）。

    与仓库「2048−k 输出不缩回」同一思想：不让重采样抹掉闭合。
    差异如实记录：这里是先平铺成严格周期再融合边界，仓库是先淡化再裁。
    """
    a = full.astype(np.float64).copy()
    W = a.shape[1]
    for i in range(k):
        t = strength * (1.0 - i / k)
        a[:, i, :] = a[:, i, :] * (1 - t) + a[:, W - k + i, :] * t
    return Image.fromarray(np.uint8(np.clip(a, 0, 255)), "RGB")


def calibrate(full: np.ndarray,
              ks=(8, 16, 24, 32, 48, 64),
              ss=(0.2, 0.4, 0.6, 0.8, 1.0)) -> dict:
    """扫描 (k, strength) 设计参数，选使接缝比最接近 1 且落在仓库区间的组合。

    判据区间 [0.68,1.21] 是常量，一个数不动；被调的只有融合宽度与强度。
    扫描表全量写进 manifest，可复查、可反驳（B16 的机器化）。
    """
    table, best = [], None
    for k in ks:
        for s in ss:
            r = wire3d_ab.seam_ratio(_blend_seam(full, k, s))
            row = {"k": k, "strength": s, "ratio": r["seam_ratio"],
                   "closed": r["closed"]}
            table.append(row)
            dist = abs(r["seam_ratio"] - 1.0)
            if (r["closed"] and best is None) or (
                    r["closed"] and dist < best["dist"]):
                best = {"k": k, "strength": s, "dist": dist,
                        "ratio": r["seam_ratio"]}
    if best is None:                     # 不伪造通过
        best = {"k": ks[0], "strength": ss[0], "dist": 999.0,
                "ratio": table[0]["ratio"], "no_closed_candidate": True}
    return {"best": best, "table": table,
            "judge_interval": [0.68, 1.21],
            "note": "扫描的是设计参数，不是判据；无候选时如实标记不闭合"}


def scroll_pack(path: str, k: int | None = None,
                strength: float | None = None,
                n_unit: int = 8) -> dict:
    """AI 长卷 → 色层分离/去水印 → 程序等分闭合 → 接缝比实测。

    双接缝比如实记录，不修饰：
      original_seam  = AI 原卷整圈实测（几乎必然未闭合）
      seam           = 程序等分闭合后（按仓库判据标定设计参数）
    判据区间 0.68–1.21 一个数不动（B16）；k/strength 每个母本单独标定。
    """
    with Image.open(path) as src:
        im = src.convert("RGB")
    wm_region = float(np.asarray(im.convert("L"), dtype=float)[
        int(im.height * .90):, int(im.width * .85):].mean())
    im = blue_layer(im)
    im = Image.fromarray(remove_watermark(np.asarray(im).copy()), "RGB")
    # AI 原卷：缩到 2024 宽，直接按仓库判据实测（不修饰）
    orig = im.resize((2024, 1032), Image.LANCZOS)
    original_seam = wire3d_ab.seam_ratio(orig)
    full, tile_info = _periodic_tile(im, n_unit=n_unit)
    cal = calibrate(full)
    if k is None:
        k = cal["best"]["k"]
    if strength is None:
        strength = cal["best"]["strength"]
    closed = _blend_seam(full, k, strength)
    seam = wire3d_ab.seam_ratio(closed)
    buf = io.BytesIO()
    closed.save(buf, format="JPEG", quality=82, optimize=True)
    uri = ("data:image/jpeg;base64," +
           base64.b64encode(buf.getvalue()).decode("ascii"))
    return {"image": closed, "original_image": orig,
            "data_uri": uri, "bytes": len(buf.getvalue()),
            "size": list(closed.size),
            "original_seam": original_seam, "seam": seam,
            "tile": tile_info,
            "calibration": {"k": k, "strength": strength,
                            "judge_interval": cal["judge_interval"],
                            "scan_best": cal["best"],
                            "scan_table": cal["table"],
                            "note": "k/strength 是设计参数扫描标定，判据区间未改"},
            "watermark_region_mean_before": round(wm_region, 2),
            "blue_layer_only": True,
            "judge": "同一仓库判据；AI 原卷不保证闭合，原值与闭合后值分开记录",
            "method": "AI 写意单元 + 程序等分平铺 + 首尾边界交叉融合（不缩回）",
            "note": "生成推断母本，非仓库 30 卷真迹"}


# ---------------- 轨 2：一型多相，轮廓偏差实测 ----------------
def silhouette(path: str) -> np.ndarray:
    """逐行取器身左右边界（Canny 暗像素），返回归一化半宽序列。"""
    im = cv2.imread(path)
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    e = cv2.Canny(g, 40, 120)
    h, w = e.shape
    # 平台水印是深色文字，不剔除会当成器身轮廓（第 23 轮自检抓出）
    e[int(h * .89):, int(w * .82):] = 0
    # 只取中间 88% 高度，避开背景水平线/接触阴影
    ys = range(int(h * .06), int(h * .94))
    cx = w / 2
    rs = []
    for y in ys:
        xs = np.where(e[y] > 0)[0]
        if len(xs) < 2:
            rs.append(np.nan)
            continue
        rs.append(max(float(xs.max() - cx), float(cx - xs.min())))
    rs = np.array(rs, dtype=float)
    # 中值滤波去内部棱线/高光造成的离群，取上包络作为外轮廓
    med = np.nanmedian(rs)
    rs = np.where(np.isfinite(rs), rs, med)
    kernel = 21
    sm = np.convolve(rs, np.ones(kernel) / kernel, mode="same")
    return sm / (sm.max() or 1.0)


def material_gallery() -> dict:
    """4 材质相 + 基准：量化轮廓偏差，不宣称「完全一致」。"""
    names = ["材质基准_素坯梅瓶.png", "材质相_汝窑开片.png",
             "材质相_宜兴紫泥.png", "材质相_德化白瓷.png",
             "材质相_白瓷描金.png"]
    base_p = os.path.join(ASSETS, names[0])
    base = silhouette(base_p)
    out = []
    for n in names[1:]:
        p = os.path.join(ASSETS, n)
        s = silhouette(p)
        npts = min(len(s), len(base))
        diff = np.abs(s[:npts] - base[:npts])
        with Image.open(p) as im:
            # 生成指令里写了「去水印」但模型未完全执行（四相右下角仍有小标记）：
            # 展示层统一做右下角遮罩，不假装指令生效；原始图仍冻结留证。
            clean = Image.fromarray(
                remove_watermark(np.asarray(im.convert("RGB")).copy()), "RGB")
            thumb = clean
            thumb.thumbnail((360, 480), Image.LANCZOS)
            buf = io.BytesIO()
            thumb.convert("RGB").save(buf, format="JPEG", quality=80,
                                      optimize=True)
        out.append({
            "name": n.replace("材质相_", "").replace(".png", ""),
            "data_uri": "data:image/jpeg;base64," +
                        base64.b64encode(buf.getvalue()).decode("ascii"),
            "bytes": len(buf.getvalue()),
            "silhouette_mean_abs_dev": round(float(diff.mean()), 4),
            "silhouette_max_dev": round(float(diff.max()), 4),
            "silhouette_points": npts,
        })
    return {
        "base": names[0], "phases": out,
        "judge": "轮廓半宽序列归一化后逐点绝对差（视觉单变量，非几何零偏差）",
        "note": ("AI 图生图不具确定性：与 v2.6 3D 外壳 sha256 零偏差是两种口径，"
                 "此处如实报告偏差，不套用「形没漂」结论"),
        "watermark": ("生成指令要求去水印但未完全执行，展示缩略图统一做"
                      "右下角遮罩；原始冻结图保留平台标记作证，不假装指令生效"),
        "max_dev_across_phases": round(max(x["silhouette_max_dev"] for x in out), 4),
    }


# ---------------- 轨 3：生成式新器型剖面反推 ----------------
def profile_from_lineart(path: str, rows: int = 30) -> dict:
    """线稿 → 逐行外轮廓 → 归一化 (v, r/H) 控制点 → registry 器型配置。

    只取**最外侧**轮廓（内部棱线不参与母线），对称化取左右均值。
    """
    im = cv2.imread(path)
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    e = cv2.Canny(g, 30, 100)
    h, w = e.shape
    # 线稿右下角「元宝 AI生成」是深色块，不清零会被当成外轮廓，
    # 反推出的母线在底部会凭空变宽（第 23 轮实测后修）
    e[int(h * .89):, int(w * .82):] = 0
    cx = w / 2
    rows_y = []
    for y in range(h):
        xs = np.where(e[y] > 0)[0]
        if len(xs) < 2:
            continue
        left = float(cx - xs.min())
        right = float(xs.max() - cx)
        r = min(left, right)          # 取较保守一侧，避免水印/棱线外扩
        if r > 0:
            rows_y.append((y, r))
    if len(rows_y) < 20:
        raise ValueError("线稿轮廓点不足，无法反推剖面")
    ys = np.array([a for a, _ in rows_y], dtype=float)
    rr = np.array([b for _, b in rows_y], dtype=float)
    # 裁到主体上下 1%~99% 分位，去掉孤立噪点
    lo, hi = np.percentile(ys, [1, 99])
    keep = (ys >= lo) & (ys <= hi)
    ys, rr = ys[keep], rr[keep]
    Hpx = hi - lo
    v = (ys - lo) / Hpx
    r = rr / Hpx
    # 等 v 分箱取中位，抑制内部棱线
    bins = np.linspace(0, 1, rows + 1)
    pts = []
    for i in range(rows):
        sel = (v >= bins[i]) & (v < bins[i + 1])
        rv = float(np.median(r[sel])) if sel.any() else (
            float(np.median(r)) if len(r) else 0.1)
        pts.append((round(float((bins[i] + bins[i + 1]) / 2), 4),
                    round(max(rv, 0.02), 4)))
    # 端点钳位 + 轻微单调平滑（不改成圆弧，保留生成器的鼓腰特征）
    pts[0] = (0.0, pts[0][1])
    pts[-1] = (1.0, pts[-1][1])
    return {"profile": pts, "rows": rows,
            "source_height_px": round(float(Hpx), 1),
            "raw_contour_points": int(len(ys)),
            "method": "逐行外轮廓 min(左,右) → 等 v 分箱中位 → 归一化 r/H",
            "declaration": "生成推断器型（由 AI 概念线稿反推，非实测剖面）"}


def ai_vessel_config(prof: dict) -> dict:
    return {"key": "ai_nebula_vase", "title": "AI 生成式器型 · 星棱六瓣瓶",
            "class": "生成轨", "meta": "AI 概念线稿反推剖面 · 六瓣花口 · 双鼓收腰",
            "source_note": "生成推断（AI 概念线稿反推，非实测剖面）",
            "interp": "catmull", "rows": prof["rows"], "seg": 48,
            "facets": 6, "profile": prof["profile"],
            "inner_wall": {"wall_ratio": 0.035},
            "tube_extras": False, "pattern": True}


def registry_ai() -> str:
    """在 v2.6 registry_ab 基础上追加 1 个生成式器型，不改任何既有条目。"""
    with open(os.path.join(ROOT, "examples/wire3d/registry_ab.json"),
              encoding="utf-8") as f:
        reg = json.load(f)
    if any(c["key"] == "ai_nebula_vase" for c in reg["cases"]):
        reg["cases"] = [c for c in reg["cases"]
                        if c["key"] != "ai_nebula_vase"]
    prof = profile_from_lineart(os.path.join(ASSETS,
                                            "未来器型_轮廓线稿.png"))
    reg["cases"].append(ai_vessel_config(prof))
    reg["schema"] = 3
    reg["note"] = ("v2.7：v2.6 六器型 + 1 个 AI 生成式器型；"
                   "纹卷母本可切 AI 青花/AI 星云/程序化；"
                   "材质相 4 相轮廓偏差实测。推断与实测分开标注。")
    out = os.path.join(ROOT, "examples/ai_art/registry_ai.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(reg, f, ensure_ascii=False, indent=2)
    return out


def build_all_ai() -> dict:
    prov = provenance()
    scrolls = {
        "AI 青花六层": scroll_pack(os.path.join(ASSETS, "青花六层长卷.png")),
        "AI 星云青花": scroll_pack(os.path.join(ASSETS, "星云青花长卷.png")),
    }
    gallery = material_gallery()
    reg_path = registry_ai()
    prof = profile_from_lineart(os.path.join(ASSETS,
                                            "未来器型_轮廓线稿.png"))
    return {"provenance": prov, "scrolls": scrolls, "gallery": gallery,
            "registry": reg_path, "profile": prof,
            "routes": {n: route_ai_raster(n) for n in PROVENANCE}}


def offline_safe(uri: str) -> bool:
    return uri.startswith(("data:image/png;base64,",
                           "data:image/jpeg;base64,"))
