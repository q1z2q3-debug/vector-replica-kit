#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
examples/bore/contour_fit.py — 从参考剪影的轮辋反解身筒参数（傅里叶轮廓法）

借自 bodhi-teapot-3d/deer-3d/数学_轮廓傅里叶.py 的方法：
  ① 掩膜 → find_contours 取外轮廓
  ② 弧长等距重采样 N=512
  ③ 复数轮廓 z(s)=x+iy 的 DFT，低通保留 K 阶重建（谱截断≈Tikhonov 正则，抗单像素噪）
  ④ 离散曲率 κ=|T_{i+1}-T_{i-1}|/(2Δs) → 自动定位形制关键点（檐口、平台、底缘）
  ⑤ 逐行半宽 → 最小二乘拟合 a_base / a_belly / y_eave / 屋面坡线

为什么不继续手调：手调只对单点负责，轮廓法对整条边界负责；且残差可报。

输出：out/bore/contour.json、out/bore/轮廓拟合.png
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from skimage import measure

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "src"))

SRC = "/home/user/.doubao/agent_mode/workspace/.sessions/38459344203890434/attachments/attachment_1797121533_0"
OUT = os.path.join(ROOT, "out", "bore")
N = 512
K = 28
FR = (760, 900)
CX = 380
BASE = 860
UPX = 47.6


def ref_mask():
    a = np.asarray(Image.open(SRC).convert("RGB")).astype(float)
    lum = a.mean(2)
    m = ndimage.binary_opening(lum < 225, np.ones((3, 3)))
    lab, _ = ndimage.label(m)
    mm = lab == lab[400, 300]
    mm[:, 760:] = False
    mm[700:, :] = False
    ys, xs = np.nonzero(mm)
    return mm[ys.min():ys.max() + 1, 40:760]


def norm(sub):
    """归一到 760×900、底边 860、体左缘 380-5U（与 fitcam 同口径）。"""
    ys, xs = np.nonzero(sub)
    hgt = ys.max() - ys.min()
    k = (13.634 * UPX) / hgt
    x0, y0, y1 = xs.min(), ys.min(), ys.max()
    out = np.zeros((900, 760), bool)
    px = np.round((xs - x0) * k + CX - 5.0 * UPX).astype(int)
    py = np.round((ys - y0) * k + BASE - 13.634 * UPX).astype(int)
    ok = (px >= 0) & (px < 760) & (py >= 0) & (py < 900)
    out[py[ok], px[ok]] = True
    return out


def resample(pts, n=N):
    p = np.asarray(pts, float)
    d = np.roll(p, -1, axis=0) - p
    L = np.hypot(d[:, 0], d[:, 1]).cumsum()
    L = np.r_[0.0, L]
    s = np.linspace(0, L[-1], n, endpoint=False)
    out = np.empty((n, 2))
    for j in range(2):
        out[:, j] = np.interp(s, L, np.r_[p[:, j], p[0, j]])
    return out, L[-1]


def fd(c, keep=K):
    z = c[:, 0] + 1j * c[:, 1]
    co = np.fft.fft(z) / len(z)
    kk = np.fft.fftfreq(len(z)) * len(z)
    cm = co.copy()
    cm[np.abs(kk) >= keep] = 0
    zh = np.fft.ifft(cm) * len(z)
    err = float(np.mean(np.hypot(zh.real - z.real, zh.imag - z.imag)))
    return np.c_[zh.real, zh.imag], err


def curvature(c):
    t = np.roll(c, -1, axis=0) - np.roll(c, 1, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
    k = np.linalg.norm(np.roll(t, -1, axis=0) - t, axis=1)
    return k


def main():
    m = norm(ref_mask())
    cs = measure.find_contours(m.astype(float), 0.5)
    c0 = max(cs, key=len)                      # (row, col)
    pts = np.c_[c0[:, 1], c0[:, 0]]            # (x, y)
    r, per = resample(pts)
    smooth, err = fd(r)
    kap = curvature(smooth)
    # 关键点：曲率局部极大，且间隔 > 25 点
    idx = np.argsort(-kap)
    keep = []
    for i in idx:
        if all(min(abs(i - j), N - abs(i - j)) > 25 for j in keep):
            keep.append(int(i))
        if len(keep) >= 8:
            break

    # 逐行半宽（用重建轮廓，抗噪）——只看身筒段（底以上、檐口以下）
    y = smooth[:, 1]
    xl = np.full(900, np.nan)
    xr = np.full(900, np.nan)
    for i in range(N):
        yy = int(round(y[i]))
        if 0 <= yy < 900:
            v = smooth[i, 0]
            xl[yy] = v if np.isnan(xl[yy]) else min(xl[yy], v)
            xr[yy] = v if np.isnan(xr[yy]) else max(xr[yy], v)
    # 取左缘：壶流在右，左缘是干净体缘（右缘在 y>4U 会被流与耳污染）
    rows = [(yy, xl[yy]) for yy in range(900) if not np.isnan(xl[yy])]
    base_y = max(yy for yy, _ in rows)
    body = [(yy, v) for yy, v in rows if base_y - 3.6 * UPX < yy < base_y - 0.8 * UPX]
    hw = np.array([abs(v - CX) / UPX for _, v in body])
    yy = np.array([(BASE - a) / UPX for a, _ in body])
    A = np.c_[np.ones_like(yy), yy]
    coef, *_ = np.linalg.lstsq(A, hw, rcond=None)
    a_base = float(coef[0] + coef[1] * 0.8)
    a_belly = float(coef[0] + coef[1] * 3.0)
    resid = float(np.sqrt(np.mean((A @ coef - hw) ** 2)))

    # 檐口：半宽开始连续收缩的最高一行；平台：收缩停止处
    prof = np.array([abs(v - CX) / UPX for _, v in rows])
    yyall = np.array([(BASE - a) / UPX for a, _ in rows])
    d = np.diff(prof)
    band = np.nonzero((yyall[:-1] > 5.2) & (yyall[:-1] < 8.2) & (d < -0.006))[0]
    shrink = band if len(band) else np.nonzero(d < -0.008)[0]
    y_eave = float(yyall[shrink[0]]) if len(shrink) else 6.2
    res = {
        "unit_px": UPX,
        "fourier_keep": K,
        "fourier_recon_err_px": round(err, 3),
        "key_points_xy": [[round(float(smooth[i, 0]), 1), round(float(smooth[i, 1]), 1)] for i in keep],
        "body_fit": {
            "a_base": round(a_base, 3),
            "a_belly": round(a_belly, 3),
            "slope_per_U": round(float(coef[1]), 4),
            "rms_U": round(resid / 1.0, 4),
        },
        "y_eave": round(y_eave, 3),
        "base_y_px": int(base_y),
    }
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "contour.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)

    # 出图
    im = Image.new("RGB", (760, 900), (250, 249, 246))
    d2 = ImageDraw.Draw(im)
    for kk in range(0, 760, 48):
        d2.line([(kk, 0), (kk, 900)], fill=(238, 236, 231))
    for kk in range(0, 900, 48):
        d2.line([(0, kk), (760, kk)], fill=(238, 236, 231))
    d2.line([(CX, 60), (CX, 860)], fill=(200, 120, 110), width=1)
    d2.line([(CX - 5 * UPX, 60), (CX - 5 * UPX, 860)], fill=(150, 170, 200), width=1)
    poly = [(float(a), float(b)) for a, b in smooth]
    d2.line(poly + [poly[0]], fill=(190, 60, 45), width=3)
    for i in keep:
        a, b = smooth[i]
        d2.ellipse([a - 5, b - 5, a + 5, b + 5], outline=(20, 90, 150), width=3)
    font = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 17)
    fb = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 20)
    d2.text((16, 14), "傅里叶轮廓（K=28）与形制关键点", fill=(30, 32, 36), font=fb)
    d2.text((16, 42), f"重建残差 {err:.3f} px｜身筒半宽 a_base={a_base:.3f} a_belly={a_belly:.3f} 斜度 {coef[1]:+.4f}/U｜檐口 y={y_eave:.2f}｜拟合 rms {resid:.3f}U",
             fill=(110, 105, 98), font=font)
    im.save(os.path.join(OUT, "轮廓拟合.png"))
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()