#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
verify.py — 校核闭环：不接受「看起来对」，只接受机器验过

检查项
------
1. PDF 文字对象数 = 0（无字体依赖）
2. PDF 矢量路径数 > 阈值（不是位图塞进 PDF）
3. SVG 结构合法、主轮廓圆半径全部 ∈ SPEC
4. 高度链闭合、唇厚与口径差一致、基准回算一致
5. 同一特征在不同视图不出现第二个数值
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spec import Spec  # noqa: E402
from svg_kit import MESH  # noqa: E402


def verify_wireframe(out_base: str, cfg: dict, min_paths: int = 200) -> dict:
    """纯线框分支：无给定基准、无标注，校核版式锚点与零字体依赖。"""
    import fitz
    svg_p, pdf_p = out_base + ".svg", out_base + ".pdf"
    mf_p = out_base + ".manifest.json"
    report = {"style": "wireframe",
              "files_exist": all(os.path.exists(p) for p in (svg_p, pdf_p, mf_p))}
    if not report["files_exist"]:
        return report
    ET.parse(svg_p)
    svg = open(svg_p, encoding="utf-8").read()
    report["svg_valid"] = True
    report["text_elements_in_svg"] = svg.count("<text")

    d = fitz.open(pdf_p); pg = d[0]
    report["pdf"] = {"pages": len(d), "text_objects": len(pg.get_text().strip()),
                     "vector_paths": len(pg.get_drawings()),
                     "kb": os.path.getsize(pdf_p) // 1024}
    report["pdf"]["ok"] = (report["pdf"]["text_objects"] == 0
                           and report["pdf"]["vector_paths"] >= min_paths)

    mf = json.load(open(mf_p, encoding="utf-8"))
    # manifest 声明的主轮廓圆必须真实出现在产物里
    radii = {round(float(r), 1) for r in re.findall(r'<circle[^>]* r="([\d.]+)"', svg)}
    allowed = {float(v) for v in mf["main_radii_px"]}
    report["top_circles"] = {"declared": sorted(allowed), "present": sorted(allowed & radii),
                             "ok": bool(allowed) and allowed <= radii}
    # 三视图中心等距、正视半径与俯视半径一致
    c = mf["front_centers"] + [mf["top_center"][0]]
    gaps = [round(c[i + 1] - c[i], 1) for i in range(len(c) - 1)]
    report["layout"] = {"centers": c, "gaps": gaps,
                        "body_vs_top": (mf["body_R_px"], mf["top_r_body_px"]),
                        "ok": max(gaps) - min(gaps) < 60
                        and abs(mf["body_R_px"] - mf["top_r_body_px"]) <= 10}
    report["no_extra_dims"] = mf.get("no_text_no_dims", False)
    report["passed"] = all([report["svg_valid"], report["text_elements_in_svg"] == 0,
                            report["pdf"]["ok"], report["top_circles"]["ok"],
                            report["layout"]["ok"], report["no_extra_dims"]])
    return report


def verify_trace(out_base: str, cfg: dict, min_paths: int = 200) -> dict:
    """直接描摹分支：几何来自参考图线像素，重点验零字体依赖与几何级精度。"""
    import fitz
    svg_p, pdf_p, mf_p = (out_base + ".svg", out_base + ".pdf",
                          out_base + ".manifest.json")
    report = {"method": "direct_line_trace",
              "files_exist": all(os.path.exists(p) for p in (svg_p, pdf_p, mf_p))}
    if not report["files_exist"]:
        return report
    ET.parse(svg_p)
    svg = open(svg_p, encoding="utf-8").read()
    report["svg_valid"] = True
    report["text_elements_in_svg"] = svg.count("<text")
    d = fitz.open(pdf_p); pg = d[0]
    report["pdf"] = {"pages": len(d), "text_objects": len(pg.get_text().strip()),
                     "vector_paths": len(pg.get_drawings()),
                     "kb": os.path.getsize(pdf_p) // 1024}
    report["pdf"]["ok"] = (report["pdf"]["text_objects"] == 0
                           and report["pdf"]["vector_paths"] >= min_paths)
    mf = json.load(open(mf_p, encoding="utf-8"))
    f = mf["fidelity"]
    gates = cfg.get("gates", {})
    cmax = gates.get("chamfer_max", 1.0)
    cmin = gates.get("coverage_min", 0.98)
    report["fidelity"] = {"chamfer": f["chamfer"],
                          "ref_covered": f["coverage"]["ref_covered"],
                          "out_supported": f["coverage"]["out_supported"],
                          "gates": {"chamfer_max": cmax, "coverage_min": cmin},
                          "ok": f["chamfer"] <= cmax
                          and f["coverage"]["ref_covered"] >= cmin}
    report["layers"] = mf["layers"]
    report["path_count"] = mf.get("path_count", mf.get("kept_paths"))
    # v1.4：把「瑕疵审核」纳入机器验收，而不只看像不像
    report["defect_audit"] = {
        "pixel_ratio": f["pixel_ratio"],
        "width_ok": abs(f["pixel_ratio"] - 1.0) <= 0.10,
        "support_mean": mf.get("support_mean", 1.0),
        "median_path_len": mf.get("median_path_len"),
        "raw_path_count": mf.get("raw_path_count"),
        "path_reduction": (round(1 - mf["path_count"] / mf["raw_path_count"], 3)
                           if mf.get("raw_path_count") else None),
    }
    is_refined = mf.get("method") == "direct_line_trace_refined"
    report["defect_audit"]["scope"] = "v1.4 refined" if is_refined else "informational only"
    report["defect_audit"]["ok"] = (
        (report["defect_audit"]["width_ok"]
         and report["defect_audit"]["support_mean"] >= 0.98
         and (report["defect_audit"]["path_reduction"] or 0) >= 0.20)
        if is_refined else True)
    # 阶段 9b 只验 1:1；阶段 10 的瑕疵门槛对优化版强制生效
    report["passed"] = all([report["svg_valid"], report["text_elements_in_svg"] == 0,
                            report["pdf"]["ok"], report["fidelity"]["ok"],
                            report["defect_audit"]["ok"]])
    return report


def verify(out_base: str, config_path: str, min_paths: int = 200) -> dict:
    cfg = json.load(open(config_path, encoding="utf-8"))
    if (str(cfg.get("method", "")).startswith("direct_line_trace")
            or str(cfg.get("method", "")) in
               ("redraw_from_delivered_svg", "fillblock_enhanced",
                "fourier_synth")):
        return verify_trace(out_base, cfg, min_paths)
    if cfg.get("style") == "wireframe":
        return verify_wireframe(out_base, cfg, min_paths)
    spec = Spec(anchor_mm=cfg["spec"]["anchor_mm"],
                anchor_px=cfg["spec"]["anchor_px"],
                geom={k: float(v) for k, v in cfg["spec"]["geom"].items()})
    svg_p, pdf_p = out_base + ".svg", out_base + ".pdf"
    report = {"files_exist": all(os.path.exists(p) for p in (svg_p, pdf_p)),
              "scale": round(spec.scale, 6), "spec_check": spec.check()}
    if not report["files_exist"]:
        return report

    ET.parse(svg_p)
    report["svg_valid"] = True
    svg = open(svg_p, encoding="utf-8").read()

    # 3. 主轮廓圆半径 ∈ SPEC（网格圆用 MESH 色，单独排除）
    circles = re.findall(r'<circle[^>]* r="([\d.]+)"[^>]*stroke="([^"]+)"', svg)
    allowed = {float(v) for v in spec.geom.values() if v > 100}
    main = {round(float(r), 1) for r, col in circles if col.lower() != MESH.lower()}
    mesh = {round(float(r), 1) for r, col in circles if col.lower() == MESH.lower()}
    report["rings"] = {"main": sorted(main), "mesh": sorted(mesh),
                       "ok": len(main) >= 4 and main <= allowed}
    report["text_elements_in_svg"] = svg.count("<text")

    # 1/2. PDF 属性
    try:
        import fitz
        d = fitz.open(pdf_p)
        pg = d[0]
        report["pdf"] = {"pages": len(d),
                         "text_objects": len(pg.get_text().strip()),
                         "vector_paths": len(pg.get_drawings()),
                         "kb": os.path.getsize(pdf_p) // 1024}
        report["pdf"]["ok"] = (report["pdf"]["text_objects"] == 0
                               and report["pdf"]["vector_paths"] >= min_paths)
    except ImportError:
        report["pdf"] = {"skipped": "pymupdf 未安装"}

    # 5. 数值唯一性 / 可审计性：从 manifest 校验，而不是从已转路径的 SVG 文本里找
    mf_p = out_base + ".manifest.json"
    report["manifest"] = os.path.exists(mf_p)
    if report["manifest"]:
        mf = json.load(open(mf_p, encoding="utf-8"))
        d = mf["diameters_mm"]
        report["dimensions"] = {
            "max": d["R_MAX"], "rim_out": d["R_RIM_OUT"], "foot": d["R_FOOT"],
            "single_source": (d["R_FOOT"] == d["R_RIM_IN"]
                              and mf["rim_thickness_mm"]
                              == round((d["R_RIM_OUT"] - d["R_RIM_IN"]) / 2, 1)),
            "anchor_consistency": abs(round(mf["anchor"]["px"] * mf["anchor"]["scale"], 1)
                                      - mf["anchor"]["mm"]) < 0.05,
        }
    report["passed"] = all([
        report["svg_valid"],
        report["rings"]["ok"],
        report["text_elements_in_svg"] == 0,
        report["pdf"].get("ok", False),
        report["spec_check"].get("height_chain", {}).get("ok", True),
        report["spec_check"].get("rim_thickness", {}).get("ok", True),
        report["spec_check"]["anchor_roundtrip"],
        report["manifest"],
        report.get("dimensions", {}).get("single_source", False),
    ])
    return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--ref", default=None,
                    help="参考图；给出时把复刻精度也纳入机器验收")
    ap.add_argument("--chamfer-max", type=float, default=6.5,
                    help="允许的最大 Chamfer 距离(px)")
    a = ap.parse_args()
    r = verify(a.out, a.config)
    if a.ref:
        from compare import score
        s = score(a.ref, a.out + "_preview.png")
        r["fidelity"] = {"chamfer": s["chamfer"], "max": a.chamfer_max,
                         "coverage": s["coverage"],
                         "ok": s["chamfer"] <= a.chamfer_max}
        r["passed"] = bool(r.get("passed")) and r["fidelity"]["ok"]
    print(json.dumps(r, ensure_ascii=False, indent=2))
    sys.exit(0 if r.get("passed") else 1)


if __name__ == "__main__":
    main()
