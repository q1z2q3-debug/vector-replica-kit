#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
report.py — 把「超越」落成可复现的量化精度报告

原图只是一张位图；本 kit 交付的是「分层矢量 + 参数化配置 + 校核 + 精度报告」。
报告记录：迭代收敛曲线、最终分区差异、线像素覆盖率、剩余偏差归因。
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compare import score, heatmap  # noqa: E402
from verify import verify  # noqa: E402


def build_report(ref: str, final_base: str, config: str,
                 conv: str | None, baseline: float | None, dest: str,
                 stages: str | None = None) -> str:
    s = score(ref, final_base + "_preview.png")
    v = verify(final_base, config)
    lines = [
        "# 复刻精度报告",
        "",
        "本报告由 `src/report.py` 自动生成，可复现：`compare.chamfer` 为双向距离变换均值（px），越小越像。",
        "",
        "## 迭代收敛",
        "",
    ]
    if baseline is not None:
        lines.append(f"- 初始基线 Chamfer：**{baseline:.3f} px**")
    if conv and os.path.exists(conv):
        h = json.load(open(conv, encoding="utf-8"))
        acc = sum(1 for x in h[1:] if x["accepted"])
        lines.append(f"- 自动迭代轮数：{len(h) - 1}；接受改进 {acc} 次")
        lines.append(f"- 迭代末目标值：{h[-1]['score']:.4f}（半分辨率口径）")
        marks = [0, len(h) // 4, len(h) // 2, 3 * len(h) // 4, len(h) - 1]
        lines.append("")
        lines.append("| 轮次 | 目标值 |")
        lines.append("|---|---|")
        for i in marks:
            lines.append(f"| {h[i]['iter']} | {h[i]['score']:.4f} |")
    if stages and os.path.exists(stages):
        st = json.load(open(stages, encoding="utf-8"))
        lines += ["", "## 迭代阶段（全分辨率 Chamfer）", "",
                  "| 阶段 | 轮数 | Chamfer | 关键动作 |", "|---|---|---|---|"]
        for x in st:
            lines.append(f"| {x['stage']} | {x['iters']} | {x['chamfer']} | {x['note']} |")
    lines += [
        "",
        "## 最终差异（全分辨率）",
        "",
        f"- 整体 Chamfer：**{s['chamfer']} px**",
        f"- 三格分区：正视 {s['bands']['view_1']} / 侧视 {s['bands']['view_2']} / 俯视 {s['bands']['view_3']}；最差 {s['worst_band']}",
        f"- 3px 容差覆盖率：原图线被覆盖 {s['coverage']['ref_covered'] * 100:.1f}%，产物线有依据 {s['coverage']['out_supported'] * 100:.1f}%",
        f"- 线像素比（产物/原图）：{s['pixel_ratio']}",
        "",
        "## 产物校核",
        "",
        f"- 校核结论：`{'passed' if v.get('passed') else 'FAILED'}`",
    ]
    if "pdf" in v:
        p = v["pdf"]
        lines.append(f"- PDF：{p.get('pages')} 页 / {p.get('text_objects')} 文字对象 / {p.get('vector_paths')} 矢量路径 / {p.get('kb')} KB")
    if "layout" in v:
        lines.append(f"- 版式：三格中心 {v['layout']['centers']}，间距 {v['layout']['gaps']}")
    lines += [
        "",
        "## 剩余偏差与口径",
        "",
        "- 参考图为 AI 生成位图，两格并非严格全等、局部网格相位有随机性；本 kit 以参数化母线与规则拓扑网格拟合，"
        "不逐像素临摹随机相位，故覆盖率存在上限。",
        "- 右下角平台水印未复刻；两图统一掩膜，不参与评分。",
        "- 原图无给定尺寸，全部数值为图面 px 锚点，**不做 mm 换算**，不伪造精度。",
        "",
        "## 超越原图的部分",
        "",
        "原图是不可编辑位图；交付物为分层矢量（可隐藏/改色）、配置驱动（改一处全图同步）、"
        "零字体依赖（0 文字对象）、带机器校核与本报告。",
        "",
    ]
    text = "\n".join(lines)
    open(dest, "w", encoding="utf-8").write(text)
    return dest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--final", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--conv", default=None)
    ap.add_argument("--baseline", type=float, default=None)
    ap.add_argument("--dest", required=True)
    ap.add_argument("--heatmap", default=None)
    ap.add_argument("--stages", default=None)
    a = ap.parse_args()
    print(build_report(a.ref, a.final, a.config, a.conv, a.baseline, a.dest,
                       a.stages))
    if a.heatmap:
        print(heatmap(a.ref, a.final + "_preview.png", a.heatmap))


if __name__ == "__main__":
    main()
