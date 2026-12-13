# -*- coding: utf-8 -*-
"""
compare.py — 元认知闭环的核心：把「看起来像」变成可优化的标量

之前所有轮次都有一个盲点：measure.py 只测原图锚点，从不把**产物**与原图
做像素级比对，于是"迭代"靠肉眼。本模块补上这一环：
  - 双向 Chamfer 距离（线像素到最近对方线像素的平均距离）
  - 三格分区得分（定位是哪一格拖后腿）
  - 掩膜/线宽归一化（避免线宽差异污染形状分数）
  - 差异热图（红=原图有线、青=产物有线、白=重合）

有了标量，才能真正做「不断迭代直到收敛」的参数优化，而不是口头迭代。
"""
from __future__ import annotations

import argparse
import json
from typing import Dict, List

import cv2
import numpy as np

# 与参考图一致的分区（三格中心 405 / 1032 / 1680）
DEFAULT_BANDS = [(40, 700), (700, 1360), (1360, 2000)]
# 右下角平台水印区域，双方统一掩掉
WATERMARK = (1880, 1030, 2048, 1152)


def _scaled_boxes(shape) -> tuple:
    """把 2048×1152 基准坐标系的分区/水印框缩放到当前图像尺寸。

    优化器用半分辨率迭代，若不缩放会切出空分区导致 chamfer=inf。
    """
    h, w = shape[:2]
    sx, sy = w / 2048.0, h / 1152.0
    bands = [(int(x0 * sx), int(x1 * sx)) for x0, x1 in DEFAULT_BANDS]
    x0, y0, x1, y1 = WATERMARK
    wm = (int(x0 * sx), int(y0 * sy), int(x1 * sx), int(y1 * sy))
    return bands, wm


def extract_wire(img: np.ndarray, thresh: int = 225) -> np.ndarray:
    """提取线像素：白底上的深色细线。返回 bool 图。"""
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    w = g < thresh
    _, wm = _scaled_boxes(img.shape)
    x0, y0, x1, y1 = wm
    w[y0:y1, x0:x1] = False
    return w


def _dt(w: np.ndarray) -> np.ndarray:
    """每个像素到最近「线像素」的距离：线为 0，其余为 1，交给 distanceTransform。"""
    return cv2.distanceTransform((~w).astype(np.uint8), cv2.DIST_L2, 3)


def chamfer(a: np.ndarray, b: np.ndarray) -> float:
    """双向对称 Chamfer 距离（px）。越小越像。"""
    da, db = _dt(a), _dt(b)
    if a.sum() == 0 or b.sum() == 0:
        return float("inf")
    return float(da[b].mean() + db[a].mean())


def band_scores(a: np.ndarray, b: np.ndarray,
                bands: List[tuple] = None) -> Dict[str, float]:
    bands = bands or _scaled_boxes(a.shape)[0]
    out = {}
    for i, (x0, x1) in enumerate(bands):
        s = chamfer(a[:, x0:x1], b[:, x0:x1])
        out["view_%d" % (i + 1)] = round(s, 3)
    return out


def coverage(a: np.ndarray, b: np.ndarray, tol: int = 3) -> Dict[str, float]:
    """在 tol 像素容差内被对方覆盖的线像素比例（召回/精确）。"""
    da, db = _dt(a), _dt(b)
    return {"ref_covered": round(float((db[a] <= tol).mean()), 4),
            "out_supported": round(float((da[b] <= tol).mean()), 4)}


def score(ref_path: str, out_path: str, thresh: int | None = None,
          bands: List[tuple] | None = None,
          extract_thresh: int | None = None) -> dict:
    """extract_thresh 用于裁判掩膜；默认与 thresh 一致，避免「提取 235、评分 225」
    这类跨口径比较（v1.6 修正）。thresh 仅为兼容保留的旧位置参数。"""
    if extract_thresh is None:
        extract_thresh = thresh if thresh is not None else 225
    thresh = extract_thresh
    A, B = cv2.imread(ref_path), cv2.imread(out_path)
    if A is None or B is None:
        raise FileNotFoundError((ref_path, out_path))
    if A.shape != B.shape:
        B = cv2.resize(B, (A.shape[1], A.shape[0]))
    a, b = extract_wire(A, thresh), extract_wire(B, thresh)
    band = band_scores(a, b, bands)
    return {
        "chamfer": round(chamfer(a, b), 3),
        "bands": band,
        "worst_band": max(band, key=band.get),
        "coverage": coverage(a, b),
        "wire_pixels": {"ref": int(a.sum()), "out": int(b.sum())},
        "pixel_ratio": round(float(b.sum() / max(a.sum(), 1)), 3),
    }


def heatmap(ref_path: str, out_path: str, dest: str, thresh: int = 225) -> str:
    """红=原图独有，青=产物独有，白/灰=重合；叠在浅灰底上。"""
    A, B = cv2.imread(ref_path), cv2.imread(out_path)
    if B.shape != A.shape:
        B = cv2.resize(B, (A.shape[1], A.shape[0]))
    a, b = extract_wire(A, thresh), extract_wire(B, thresh)
    # 膨胀 1px 让细线可见
    aa = cv2.dilate(a.astype(np.uint8), np.ones((2, 2), np.uint8)) > 0
    bb = cv2.dilate(b.astype(np.uint8), np.ones((2, 2), np.uint8)) > 0
    canvas = np.full((*a.shape, 3), 248, np.uint8)
    both, only_a, only_b = aa & bb, aa & ~bb, bb & ~aa
    canvas[both] = (60, 60, 60)
    canvas[only_a] = (60, 60, 235)     # BGR 红
    canvas[only_b] = (190, 160, 60)    # BGR 青蓝
    x0, y0, x1, y1 = _scaled_boxes(a.shape)[1]
    canvas[y0:y1, x0:x1] = 248
    cv2.imwrite(dest, canvas)
    return dest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--heatmap", default=None)
    ap.add_argument("--extract-thresh", type=int, default=None,
                    help="裁判掩膜阈值；应与描摹配置 threshold 一致")
    a = ap.parse_args()
    th = a.extract_thresh or 225
    r = score(a.ref, a.out, extract_thresh=th)
    print(json.dumps(r, ensure_ascii=False, indent=2))
    if a.heatmap:
        print("heatmap:", heatmap(a.ref, a.out, a.heatmap, thresh=th))


if __name__ == "__main__":
    main()
