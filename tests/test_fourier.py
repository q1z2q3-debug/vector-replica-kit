#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""傅里叶描述子的数学不变量：帕塞瓦尔守恒与频域变换等价性。"""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from fourier import (resample, reflect_extend, descriptors, synth,
                     parseval_error, transform_coeffs, spectral_window,
                     retained_energy)


class TestFourier(unittest.TestCase):
    def setUp(self):
        t = np.linspace(0, 2 * np.pi, 48, endpoint=False)
        self.z = 3 * np.cos(t) + 1j * 2 * np.sin(t) + (7 - 4j)

    def test_parseval(self):
        self.assertLess(parseval_error(self.z), 1e-10)
        ze, N = reflect_extend(self.z)
        self.assertLess(parseval_error(ze), 1e-10)

    def test_reflect_extend_length(self):
        z = self.z[:30]
        ze, N = reflect_extend(z)
        self.assertEqual(N, 30)
        self.assertEqual(len(ze), 2 * 30 - 2)
        self.assertEqual(ze[0], z[0])
        self.assertEqual(ze[-1], z[1])

    def test_perfect_reconstruction_high_K(self):
        c = descriptors(self.z)
        z2 = synth(c, K=len(c), window="none", N=len(self.z))
        self.assertLess(np.max(np.abs(z2 - self.z)), 1e-9)

    def test_rotation_is_coeff_multiply(self):
        c = descriptors(self.z)
        theta = 0.7
        z_rot = self.z * np.exp(1j * theta)
        c_rot = descriptors(z_rot)
        c_pred = transform_coeffs(c, theta=theta)
        self.assertLess(np.max(np.abs(c_rot - c_pred)), 1e-9)

    def test_scale_shift(self):
        c = descriptors(self.z)
        z2 = self.z * 2.5 + (3 + 4j)
        c2 = descriptors(z2)
        cp = transform_coeffs(c, scale=2.5, shift=3 + 4j)
        self.assertLess(np.max(np.abs(c2 - cp)), 1e-9)

    def test_window_dc_preserved(self):
        for k in ("none", "lanczos", "gauss"):
            w = spectral_window(64, 6, k)
            self.assertAlmostEqual(w[0], 1.0)
            self.assertGreater(retained_energy(descriptors(self.z), 6, k), 0.5)

    def test_lowpass_removes_high_freq(self):
        z = self.z + 0.35 * np.exp(1j * 19 * np.arange(len(self.z)))
        c = descriptors(z)
        z4 = synth(c, K=4, window="lanczos", N=len(z))
        zfull = synth(c, K=len(c), window="none", N=len(z))
        self.assertGreater(np.mean(np.abs(np.diff(zfull, 2))),
                           np.mean(np.abs(np.diff(z4, 2))))

    def test_resample_arclength(self):
        pts = np.array([[0., 0.], [10., 0.], [10., 10.]])
        z = resample(pts, step=1.0, min_N=4, max_N=64)
        self.assertGreaterEqual(len(z), 4)
        self.assertLessEqual(len(z), 64)
        # 相邻采样间距应近似等距；跨越直角顶点时弦长略短于弧长，
        # 这是折线路径的几何事实，容差按实测 0.067 标定为 0.10
        d = np.abs(np.diff(z))
        self.assertLess(np.std(d) / max(np.mean(d), 1e-9), 0.10)


if __name__ == "__main__":
    unittest.main(verbosity=2)


class TestStraightPassthrough(unittest.TestCase):
    """v1.8：长直线在 DCT 低通下会端点收缩，必须直通。"""
    def test_linearity_detects_line(self):
        from fourier import linearity, resample, dct_encode, transform_dct, dct_decode
        z = resample(np.array([[142., 350.], [721., 350.]]), 2.0, 8, 64)
        self.assertLess(linearity(z), 1e-6)
        zc = resample(np.array([[0., 0.], [50., 0.], [100., 40.], [150., 0.]]),
                      2.0, 8, 64)
        self.assertGreater(linearity(zc), 0.01)

    def test_full_order_preserves_endpoints(self):
        from fourier import resample, dct_encode, dct_decode
        z = resample(np.array([[142., 350.], [721., 350.]]), 2.0, 8, 64)
        cx, cy, l, N = dct_encode(z, len(z))
        z2 = dct_decode(cx, cy, N)
        self.assertLess(np.max(np.abs(z2 - z)), 1e-9)

    def test_lowpass_shrinks_long_line(self):
        """记录该缺陷本身，防止未来误把低通当万能。"""
        from fourier import resample, dct_encode, dct_decode
        z = resample(np.array([[142., 350.], [721., 350.]]), 2.0, 8, 64)
        cx, cy, l, N = dct_encode(z, 5)
        cx[5:] = 0; cy[5:] = 0
        z2 = dct_decode(cx, cy, N)
        self.assertGreater(abs(z2[0] - z[0]), 10.0)
