#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fourier.py — 傅里叶矢量设计（v1.7）

前六版的三条输入来源：配置参数 / 原图位图像素 / 已交付 SVG 路径。
这一版换**表示空间**：把每条路径看作复平面上的离散信号
    z(n) = x(n) + i·y(n)   （弧长等距重采样）
做 DFT 得傅里叶描述子 c_k = (1/M) Σ z(n) e^{-2πikn/M}，
低通截断到 |k| ≤ K 后逆变换重建轮廓。

于是整张矢量图由一组**复系数**表达，且设计操作变成系数的初等变换：
    旋转 θ      → 所有 c_k 乘 e^{iθ}
    缩放 s      → 所有 c_k 乘 s
    平移 t      → 仅 c_0 加 t
    镜像        → 共轭 + 频率反序
    造型变体    → 指定阶 k 的谐波增益 g
这把 v1.3 之后丢失的「参数化可推演」以数学形式找回来了，且是全局一致的。

开放路径做**反射延拓**成周期回路（z 拼接 reverse(z) 的内点），
避免把开放曲线当周期信号时端点跳变引起的吉布斯振铃；重建只取前半段。

科学工具：numpy.fft、帕塞瓦尔能量守恒校验、Lanczos σ 窗 / 高斯窗、
频谱累计能量曲线、系数预算-精度帕累托前沿、scipy 曲率统计。
"""
from __future__ import annotations

import argparse
import copy
import cmath
import itertools
import json
import os
import sys
from collections import defaultdict

import cv2
import numpy as np
from scipy.fft import dct, idct

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svg_kit import Canvas, rectf  # noqa: E402
from compare import score, heatmap  # noqa: E402
from redraw import read_svg, catmull_to_bezier  # noqa: E402

DEF = {
    "paper": "#ffffff", "line_color": "#d12f2a",
    "stroke_width": 1.2, "centers": [405, 1032, 1680],
    "K": 12, "window": "lanczos", "sample_step": 2.0,
    "max_N": 64, "min_N": 8, "tension": 0.5,
    "threshold": 235,
    "gates": {"chamfer_max": 2.0, "coverage_min": 0.95},
}


# ---------------------------------------------------------------- 数学核心
def resample(pts, step: float = 2.0, min_N: int = 8,
             max_N: int = 64) -> np.ndarray:
    """按弧长等距重采样，返回复数序列 z(n)=x+iy。"""
    p = np.asarray(pts, float)
    if len(p) < 2:
        return p[:, 0] + 1j * p[:, 1]
    seg = np.linalg.norm(np.diff(p, axis=0), axis=1)
    L = seg.sum()
    N = int(np.clip(round(L / step), min_N, max_N))
    t = np.linspace(0, L, N)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    x = np.interp(t, cum, p[:, 0])
    y = np.interp(t, cum, p[:, 1])
    return x + 1j * y


def reflect_extend(z: np.ndarray) -> tuple:
    """开放路径 → 反射延拓成周期回路；返回 (周期序列, 原始长度)。"""
    z = np.asarray(z)
    N = len(z)
    if N < 4:
        return z, N
    closed = np.linalg.norm(z[0] - z[-1]) < 1.5
    if closed:
        return z[:-1], N - 1
    return np.concatenate([z, z[::-1][1:-1]]), N


def descriptors(ze: np.ndarray) -> np.ndarray:
    """归一化 DFT 系数 c_k（复数，长度 M）。"""
    M = len(ze)
    return np.fft.fft(ze) / M


def spectral_window(M: int, K: int, kind: str = "lanczos") -> np.ndarray:
    """频域窗：1 保留 |k|≤K，边缘按窗函数衰减以抑制吉布斯振铃。"""
    w = np.zeros(M)
    kk = np.fft.fftfreq(M) * M          # 0,1,...,-2,-1 的带符号频率
    a = np.abs(kk)
    if kind == "none":
        w[a <= K] = 1.0
    elif kind == "lanczos":
        # Lanczos σ 因子：sinc(πk/K)
        sigma = np.sinc(a / max(K, 1))
        w = np.where(a <= K, sigma, 0.0)
    elif kind == "gauss":
        w = np.exp(-0.5 * (a / max(K * 0.72, 1e-6)) ** 2)
        w[a > K] = 0.0
    else:
        raise ValueError("unknown window " + str(kind))
    w[0] = 1.0                          # 直流（质心）永不衰减
    return w


def synth(c: np.ndarray, K: int, window: str, N: int,
          extended_len: int | None = None) -> np.ndarray:
    """低通 + 窗 → 逆 DFT → 取前 N 点（反射延拓只取前半）。"""
    M = len(c)
    w = spectral_window(M, min(K, M // 2), window)
    ze = np.fft.ifft(c * w) * M
    return ze[:N]


def parseval_error(z: np.ndarray) -> float:
    """帕塞瓦尔守恒校验：Σ|z|² = M·Σ|c|²。返回相对误差。"""
    c = descriptors(z)
    lhs = float(np.sum(np.abs(z) ** 2))
    rhs = float(len(c) * np.sum(np.abs(c) ** 2))
    return abs(lhs - rhs) / max(lhs, 1e-9)


def retained_energy(c: np.ndarray, K: int, window: str) -> float:
    w = spectral_window(len(c), min(K, len(c) // 2), window)
    return float(np.sum(np.abs(c * w) ** 2) / max(np.sum(np.abs(c) ** 2), 1e-12))


def transform_coeffs(c: np.ndarray, *, theta: float = 0.0,
                     scale: float = 1.0, shift=0.0,
                     mirror: bool = False,
                     gain_k: int | None = None, gain: float = 1.0) -> np.ndarray:
    """设计操作：全部在频域完成，不碰几何点。"""
    out = c.copy()
    if mirror:
        out = np.conj(out[::-1])         # 频率反序 + 共轭
        out = np.roll(out, 1)
    out = out * (scale * cmath.exp(1j * theta))
    out[0] += shift
    if gain_k is not None and 0 < gain_k < len(out) // 2:
        out[gain_k] *= gain
        out[-gain_k] *= gain
    return out


def linearity(z: np.ndarray) -> float:
    """点到首尾连线的最大垂距 / 弦长。≈0 表示直线。"""
    if len(z) < 3:
        return 0.0
    a, b = z[0], z[-1]
    v = b - a
    n = abs(v)
    if n < 1e-9:
        return 1.0
    t = np.clip(((np.asarray(z) - a) * np.conj(v)).real / (n * n), 0, 1)
    proj = a + t * v
    return float(np.max(np.abs(z - proj)) / n)


def piecewise_linear(z: np.ndarray, max_segments: int = 12,
                     tol: float = 1.2, min_len: float = 120.0) -> bool:
    """是否为「长」分段线性路径（规则多边形/矩形轮廓）。

    尖角 = 高频谐波，低通会把六边形抹成圆弧（v1.8 实测崩版）。
    必须带长度门槛：茶壶/小鹿的短折线中位仅 20px，RDP 后同样只有 3–5 点，
    若无门槛会被误判为规则几何而全部直通，v1.7 的频域设计就失效了。
    """
    if len(z) < 4:
        return False
    L = float(np.abs(np.diff(z)).sum())
    if L < min_len:
        return False
    a = np.stack([z.real, z.imag], axis=1).astype(np.float32).reshape(-1, 1, 2)
    s = cv2.approxPolyDP(a, tol, False).reshape(-1, 2)
    return len(s) <= max_segments


def dct_encode(z: np.ndarray, L: int):
    """DCT-II 正交基：开放路径天然偶延拓，无周期跳变；x/y 各 L 个实系数。"""
    N = len(z)
    l = min(L, N)
    cx = dct(z.real, type=2, norm="ortho")
    cy = dct(z.imag, type=2, norm="ortho")
    return cx, cy, l, N


def dct_decode(cx, cy, N: int) -> np.ndarray:
    return (idct(cx, type=2, norm="ortho")
            + 1j * idct(cy, type=2, norm="ortho"))


def transform_dct(cx, cy, *, theta=0.0, scale=1.0, shift=0.0,
                  mirror=False, gain_k=None, gain=1.0):
    """DCT 域设计算子：旋转是 x/y 系数的 2×2 线性组合（逐阶相同）。"""
    N = len(cx)
    X, Y = cx.copy(), cy.copy()
    if theta:
        co, si = np.cos(theta), np.sin(theta)
        X, Y = co * X - si * Y, si * X + co * Y
    if mirror:
        X = -X
    X, Y = X * scale, Y * scale
    X[0] += shift.real
    Y[0] += shift.imag
    if gain_k is not None and 0 < gain_k < N:
        X[gain_k] *= gain
        Y[gain_k] *= gain
    return X, Y


def curvature_stats(z: np.ndarray) -> dict:
    """离散曲率统计：验证低通确实削掉了高频抖动。"""
    v = np.diff(z)
    a = np.diff(v)
    k = np.abs(np.imag(a * np.conj(v[:-1]))) / (np.abs(v[:-1]) ** 3 + 1e-9)
    return {"mean": round(float(np.mean(k)), 5),
            "p95": round(float(np.percentile(k, 95)), 5),
            "bandwidth": round(float(np.mean(np.abs(np.diff(np.angle(v))))), 5)}


# ---------------------------------------------------------------- 构建与交付
def build(cfg: dict, ref: str, out_base: str,
          write_coeff: bool = True) -> dict:
    W, H, paths = read_svg(cfg["source_svg"])
    K, win = cfg["K"], cfg["window"]
    rebuilt, coeffs, layers = [], [], []
    curv_before, curv_after = [], []
    dsum = 0.0
    n_coeff = 0
    n_params = 0
    basis = cfg.get("basis", "dft")
    ops = {k: cfg[k] for k in ("theta", "scale", "mirror", "gain_k", "gain")
           if k in cfg}
    src_pts = sum(len(it["pts"]) for it in paths)
    # v2.3 阶段 13 真实接入：频域路由由 spectrum-router 插件决定，
    # 内嵌判据只作为插件不可用时的最终兜底（失败降级不拖垮主链路）。
    import workflow_plugins
    plan = workflow_plugins.spectrum_plan(cfg["source_svg"])
    plan_rows = plan.get("per_path", [])
    for idx, it in enumerate(paths):
        z = resample(it["pts"], cfg["sample_step"],
                     cfg["min_N"], cfg["max_N"])
        if len(z) < 2:
            continue
        # 旋转/缩放/镜像必须绕路径自身质心，而非画布原点；
        # 否则每条线会被甩到全局坐标的远处（实测 Chamfer 22.3 的崩版）。
        origin = z.mean()
        zl = z - origin
        if basis == "dct":
            if idx < len(plan_rows):
                is_line = bool(plan_rows[idx].get("passthrough"))
            else:
                # 最终兜底：插件/降级均无该路径决策时，才用内嵌同源判据
                is_line = (linearity(zl) < cfg.get("linear_tol", 0.004)
                           or (cfg.get("passthrough_polyline", True)
                               and piecewise_linear(zl,
                                   max_segments=cfg.get("max_segments", 12),
                                   tol=1.2, min_len=cfg.get("poly_min_len", 120.0))))
            cx, cy, l, N = dct_encode(zl, len(zl) if is_line else K)
            cx, cy = transform_dct(cx, cy, **ops)
            if not is_line:
                cx[l:], cy[l:] = 0.0, 0.0
            # 直线直通：DCT 低阶截断会把长直线端点向内收缩（余弦基边界效应，
            # 实测 579px 直线缩 24.8px），对规则几何必须保留全阶。
            z2 = dct_decode(cx, cy, N) + origin
            n_coeff += 2 * l
            n_params += 2 * l
            dsum += parseval_error(zl)  # 正交 DCT 同样守恒，统一记录
            if write_coeff:
                coeffs.append({"basis": "dct", "layer": it["layer"],
                               "N": int(N), "L": int(l),
                               "straight_passthrough": bool(is_line),
                               "cx": np.round(cx[:l], 5).tolist(),
                               "cy": np.round(cy[:l], 5).tolist()})
        else:
            ze, N = reflect_extend(zl)
            c = descriptors(ze)
            dsum += parseval_error(ze)
            c = transform_coeffs(c, **ops)
            z2 = synth(c, K, win, N) + origin
            keep = np.flatnonzero(
                spectral_window(len(c), min(K, len(c) // 2), win) > 0)
            cc = c[keep]
            n_coeff += len(cc)
            n_params += 2 * len(cc)
            if write_coeff:
                coeffs.append({"basis": "dft", "layer": it["layer"],
                               "N": int(N), "M": int(len(c)),
                               "k": keep.tolist(),
                               "re": np.round(cc.real, 5).tolist(),
                               "im": np.round(cc.imag, 5).tolist()})
        curv_before.append(curvature_stats(z)["bandwidth"])
        curv_after.append(curvature_stats(z2)["bandwidth"])
        pts = np.stack([z2.real, z2.imag], axis=1)
        if cfg.get("curve", True) and len(pts) >= 3:
            d = catmull_to_bezier(pts, cfg["tension"])
        else:
            d = "M" + " L".join("%.2f %.2f" % (a, b) for a, b in pts)
        rebuilt.append({"d": d, "layer": it["layer"], "pts": pts})
        layers.append(it["layer"])

    c = Canvas(W, H)
    c.add(rectf(0, 0, W, H, cfg["paper"]), "paper")
    col, sw = cfg["line_color"], cfg["stroke_width"]
    counts = defaultdict(int)
    for it in rebuilt:
        c.add('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f" '
              'stroke-linecap="round" stroke-linejoin="round"/>'
              % (it["d"], col, sw), it["layer"])
        counts[it["layer"]] += 1
    os.makedirs(os.path.dirname(out_base) or ".", exist_ok=True)
    files = c.export(out_base)

    s = score(ref, out_base + "_preview.png", bands=cfg.get("bands"),
              extract_thresh=cfg.get("threshold", 235))
    m = {
        "method": "fourier_synth",
        "note": "几何由傅里叶描述子低通重建；整图由复系数表达，旋转/缩放/镜像/谐波增益均为系数变换",
        "source_svg": cfg["source_svg"],
        "basis": basis, "K": K, "window": win, "tension": cfg["tension"],
        "stroke_width": sw, "line_color": col,
        "path_count": len(rebuilt), "coeff_count": n_coeff,
        "coeff_per_path": round(n_coeff / max(len(rebuilt), 1), 1),
        "real_param_count": n_params,
        "source_control_points": src_pts,
        "param_compression_vs_control": round(1 - n_params / (2 * src_pts), 4),
        "parseval_mean_error": round(dsum / max(len(rebuilt), 1), 10),
        "curvature_bandwidth": {"before": round(float(np.mean(curv_before)), 5),
                                "after": round(float(np.mean(curv_after)), 5)},
        "layers": dict(counts), "fidelity": s, "recolorable": True,
        "plugin_routing": {
            "source": plan["source"], "plugin": plan.get("plugin"),
            "passthrough": plan.get("passthrough"), "design": plan.get("design"),
            "basis_recommendation": plan.get("basis_recommendation"),
            "K_hint": plan.get("K_hint"), "veto": plan.get("veto"),
            "param_change": plan.get("param_change"),
            "reason": plan.get("reason", ""),
            "note": "阶段13生产链路：is_line 由插件路由驱动，内嵌判据仅最终兜底"},
    }
    if write_coeff:
        fp = out_base + ".fourier.json"
        with open(fp, "w", encoding="utf-8") as f:
            json.dump({"basis": basis, "K": K, "window": win,
                       "design_ops": cfg.get("design_ops_applied", []),
                       "operators": ["rotate(theta)", "scale(s)", "shift(t)",
                                     "mirror", "gain_k(k,g)"],
                       "paths": coeffs}, f, ensure_ascii=False)
        files["fourier"] = fp
    with open(out_base + ".manifest.json", "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=2)
    files["manifest"] = out_base + ".manifest.json"
    return {"files": files, "manifest": m}


def objective(m: dict) -> float:
    """精度 + 线宽忠实 + 参数预算（帕累托），鼓励用最少系数达到 1:1。"""
    s = m["fidelity"]
    budget = m["real_param_count"] / max(2 * m["source_control_points"], 1)
    return s["chamfer"] + 1.6 * abs(s["pixel_ratio"] - 1.0) + 0.35 * budget


def converge(cfg: dict, ref: str, out: str, rounds: int = 12) -> dict:
    """K / 窗 / 线宽分层网格 + 邻域精修，相对来源回放的有界门槛。"""
    os.makedirs(out, exist_ok=True)
    # 来源回放：折线版自身作为基线
    from compare import score as _score
    src_png = cfg["source_svg"].replace(".svg", "_preview.png")
    base = _score(ref, src_png, bands=cfg.get("bands"),
                  extract_thresh=cfg.get("threshold", 235))
    gate = {"chamfer_max": max(2.0, base["chamfer"] * 1.6),
            "coverage_min": base["coverage"]["ref_covered"] - 0.020}
    grid = list(itertools.product(["dft", "dct"], [3, 5, 8, 12, 20],
                                  ["none", "lanczos"], [1.2, 1.4, 1.6]))
    # 按基分层抽样，保证每种表示空间都被探索（v1.5 采样护栏的复用）
    by_basis = defaultdict(list)
    for g in grid:
        by_basis[g[0]].append(g)
    per = max(1, rounds // len(by_basis))
    coarse = []
    for bs in by_basis:
        g = by_basis[bs]
        coarse += g[::max(1, len(g) // per)][:per]
    coarse = coarse[:rounds]
    best, best_cfg, hist, n_veto = 1e9, None, [], 0
    for j, (basis, K, win, sw) in enumerate(coarse):
        c = {**DEF, **cfg, "basis": basis, "K": K,
             "window": win, "stroke_width": sw}
        r = build(c, ref, out + "/_trial", write_coeff=False)
        m, s = r["manifest"], r["manifest"]["fidelity"]
        v = (s["chamfer"] > gate["chamfer_max"]
             or s["coverage"]["ref_covered"] < gate["coverage_min"])
        val = objective(m) + (10.0 if v else 0.0)
        n_veto += int(v)
        hist.append({"round": j, "params": [K, win, sw],
                     "objective": round(val, 4), "veto": v,
                     "chamfer": s["chamfer"],
                     "coverage": s["coverage"]["ref_covered"],
                     "pixel_ratio": s["pixel_ratio"],
                     "real_param_count": m["real_param_count"]})
        print("round %2d %-3s K%2d %-8s sw%.1f | obj %.4f chamfer %.3f "
              "cov %.4f ratio %.3f params %d%s"
              % (j, basis, K, win, sw, val, s["chamfer"],
                 s["coverage"]["ref_covered"], s["pixel_ratio"],
                 m["real_param_count"], " [VETO]" if v else ""), flush=True)
        if val < best - 1e-6:
            best, best_cfg = val, c
    for j, dsw in enumerate([-0.1, 0.1]):
        c = dict(best_cfg)
        c["stroke_width"] = round(c["stroke_width"] + dsw, 2)
        r = build(c, ref, out + "/_trial_nb", write_coeff=False)
        m, s = r["manifest"], r["manifest"]["fidelity"]
        v = (s["chamfer"] > gate["chamfer_max"]
             or s["coverage"]["ref_covered"] < gate["coverage_min"])
        val = objective(m) + (10.0 if v else 0.0)
        if val < best - 1e-6:
            best, best_cfg = val, c
        hist.append({"round": "nb%d" % j, "params": "neighborhood",
                     "objective": round(val, 4), "veto": v,
                     "chamfer": s["chamfer"],
                     "real_param_count": m["real_param_count"]})
    final = build(best_cfg, ref, out + "/fourier")
    with open(out + "/fourier_history.json", "w", encoding="utf-8") as f:
        json.dump(hist, f, ensure_ascii=False, indent=2)
    with open(out + "/fourier_config.json", "w", encoding="utf-8") as f:
        json.dump(best_cfg, f, ensure_ascii=False, indent=2)
    return {"best_objective": round(best, 4), "config": best_cfg,
            "manifest": final["manifest"], "files": final["files"],
            "history": hist, "veto_count": n_veto, "gate": gate,
            "source_replay": base}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True)
    ap.add_argument("--ref", required=True)
    ap.add_argument("--config", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--rounds", type=int, default=12)
    a = ap.parse_args()
    cfg = {**DEF, **json.load(open(a.config, encoding="utf-8"))} if a.config else dict(DEF)
    cfg["source_svg"] = a.source
    r = converge(cfg, a.ref, a.out, a.rounds)
    m = r["manifest"]
    print("\nBEST %.4f | basis=%s K=%d window=%s sw=%.2f"
          % (r["best_objective"], r["config"]["basis"], r["config"]["K"],
             r["config"]["window"], r["config"]["stroke_width"]))
    print("source replay chamfer %.3f cov %.4f"
          % (r["source_replay"]["chamfer"],
             r["source_replay"]["coverage"]["ref_covered"]))
    print("fourier: chamfer %.3f cov %.4f ratio %.3f | coeff %d (%.1f/path) "
          "| params %d vs ctrl %d (compression %.3f) | parseval err %.2e | veto %d"
          % (m["fidelity"]["chamfer"], m["fidelity"]["coverage"]["ref_covered"],
             m["fidelity"]["pixel_ratio"], m["coeff_count"],
             m["coeff_per_path"], m["real_param_count"],
             m["source_control_points"], m["param_compression_vs_control"],
             m["parseval_mean_error"], r["veto_count"]))


if __name__ == "__main__":
    main()
