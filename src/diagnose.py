#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
diagnose.py — 元认知的「观察」环节：把差异归因到具体参数

Chamfer 只给一个总分，不能告诉该改哪个参数。本模块对参考图与产物
分别测同一组构件锚点，输出对照差值，直接指向 config 里的字段。

这是「测量驱动修正」，比 72 维盲搜高效得多：先归因、再定向修、最后微调。
"""
from __future__ import annotations

import argparse
import json

import cv2
import numpy as np

from compare import extract_wire

BANDS = [(40, 700), (700, 1360), (1360, 2000)]


def bbox(w: np.ndarray) -> tuple:
    ys, xs = np.where(w)
    return (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())) if len(xs) else (0, 0, 0, 0)


def probe(img: np.ndarray) -> dict:
    w = extract_wire(img, 235)
    out = {"overall": bbox(w), "views": []}
    for i, (x0, x1) in enumerate(BANDS):
        s = w[:, x0:x1]
        bb = bbox(s)
        # 转换为全局坐标
        bb = (bb[0] + x0, bb[1], bb[2] + x0, bb[3])
        d = {"bbox": bb, "center_x": (bb[0] + bb[2]) / 2,
             "wire_count": int(s.sum())}
        if i < 2:
            # 钮顶：中心 ±45 列内的最高线像素
            cx = (bb[0] + bb[2]) / 2
            col = w[:, int(cx - 45):int(cx + 45)]
            ys, _ = np.where(col)
            d["knob_top_y"] = int(ys.min()) if len(ys) else None
            # 壶身底部：中心 ±120 列内最低线像素
            col2 = w[:, int(cx - 120):int(cx + 120)]
            ys2, _ = np.where(col2)
            d["body_bottom_y"] = int(ys2.max()) if len(ys2) else None
            # 盖沿水平线：y 450~500 内每行线像素数最多的行
            rows = w[440:510, int(cx - 160):int(cx + 160)].sum(axis=1)
            d["lid_peak_y"] = int(440 + int(np.argmax(rows)))
            # 把手区（左侧 1/3）与壶嘴区（右上）
            hl = w[400:720, x0:int(cx - 120)]
            sr = w[430:620, int(cx + 120):x1]
            d["handle_bbox"] = bbox(hl)  # 局部
            d["handle_global_x"] = (bbox(hl)[0] + x0, bbox(hl)[2] + x0)
            d["spout_bbox"] = (bbox(sr)[0] + int(cx + 120), bbox(sr)[1],
                               bbox(sr)[2] + int(cx + 120), bbox(sr)[3])
        else:
            d["wire_count_top"] = int(s.sum())
        out["views"].append(d)
    return out


def diff(ref: np.ndarray, out: np.ndarray) -> dict:
    a, b = probe(ref), probe(out)
    d = {"ref": a, "out": b, "deltas": []}
    for i in range(3):
        for k in ("center_x", "knob_top_y", "body_bottom_y", "lid_peak_y"):
            if k in a["views"][i] and k in b["views"][i]:
                va, vb = a["views"][i][k], b["views"][i][k]
                if va is not None and vb is not None:
                    d["deltas"].append({"view": i + 1, "key": k,
                                        "ref": va, "out": vb, "delta(out-ref)": round(vb - va, 1)})
        for k in ("handle_global_x", "spout_bbox"):
            if k in a["views"][i]:
                va, vb = a["views"][i][k], b["views"][i][k]
                d["deltas"].append({"view": i + 1, "key": k, "ref": va, "out": vb})
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    d = diff(cv2.imread(a.ref), cv2.imread(a.out))
    print(json.dumps(d["deltas"], ensure_ascii=False, indent=2))
    print("\nview bboxes ref:", [v["bbox"] for v in d["ref"]["views"]])
    print("view bboxes out:", [v["bbox"] for v in d["out"]["views"]])
    print("wire counts ref:", [v["wire_count"] for v in d["ref"]["views"]])
    print("wire counts out:", [v["wire_count"] for v in d["out"]["views"]])


if __name__ == "__main__":
    main()
