"""俯视壶嘴平面剖面：按 x 站点读掩膜在 z 向的张开宽度（单位 U）。
参考与模型都在「归一到 640px 宽、质心居中」的同一坐标系里量，口径与 topview_iou 一致。"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, "src"))
import topview_iou as TI  # noqa

A = TI.norm(TI.ref_mask()); B = TI.norm(TI.model_mask())
U = TI.W / 10.0            # 640px = 10U
print("站点x(U)   参考开口(U)   模型开口(U)")
for u in (4.6, 4.9, 5.2, 5.6, 6.0, 6.4, 6.8, 7.1):
    col = int(round(TI.W / 2 + u * U))
    if col >= TI.W: col = TI.W - 1
    def span(m):
        ys = np.nonzero(m[:, col])[0]
        return 0.0 if len(ys) == 0 else (ys.max() - ys.min() + 1) / U
    print("%.1f        %.2f          %.2f" % (u, span(A), span(B)))
