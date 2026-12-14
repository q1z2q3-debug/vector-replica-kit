"""俯视盖区径向量测（圆心取图上十字线交叉点）。
沿多条射线取亮度，找 1.5–3.2U 内最暗环（盖外缘）与 0.9–1.4U 内最暗环（内台阶）。
"""
import os, sys, math
import numpy as np
from PIL import Image
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import fitcam as FC  # noqa

a = np.asarray(Image.open(FC.SRC).convert("L")).astype(float)
# 参考俯视 bbox
m = ndimage.binary_opening(a < 225, np.ones((3, 3)))
lab, _ = ndimage.label(m)
sub = lab == lab[1154, 746]
ys, xs = np.nonzero(sub)
x0, x1, y0 = xs.min(), xs.max(), ys.min()
# 十字线：在 bbox 内找最长暗线和最长暗竖线
reg = a[y0:ys.max() + 1, x0:x1 + 1]
col_dark = (reg < 210).sum(0); row_dark = (reg < 210).sum(1)
cx = x0 + int(np.argmax(col_dark)); cy = y0 + int(np.argmax(row_dark))
print("十字心", (cx, cy), "bbox", (x0, y0, x1, ys.max()))
U = 54.9  # 俯视 1U
for ang in (200, 215, 230, 245, 250, 290, 305, 320, 335):
    th = math.radians(ang)
    rs = np.arange(40, 190, 0.5)
    px = cx + rs * math.cos(th); py = cy + rs * math.sin(th)
    ok = (px >= 0) & (px < a.shape[1]) & (py >= 0) & (py < a.shape[0])
    v = np.full(len(rs), 255.0)
    v[ok] = a[py[ok].astype(int), px[ok].astype(int)]
    k = np.ones(7) / 7
    vs = np.convolve(v, k, mode="same")
    # 环 1：1.5–3.2U
    s1 = (rs > 1.5 * U) & (rs < 3.2 * U)
    r1 = rs[s1][np.argmin(vs[s1])]
    # 环 2：0.8–1.5U
    s2 = (rs > 0.8 * U) & (rs < 1.5 * U)
    r2 = rs[s2][np.argmin(vs[s2])]
    print("ang %3d  外环 %.2fU  内环 %.2fU" % (ang, r1 / U, r2 / U))
