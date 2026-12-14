"""量参考正视的左缘 x(y)，换算成 U；与模型同高处的 a(y) 并排。
参考口径：体左缘 BODY_L=144、底边 BASE=690、47.6 px/U（与 fitcam 一致）。"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fitcam as FC                      # noqa: E402

UPX, BASE, BODY_L = 47.6, 690.0, 144.0


def ref_left():
    a = np.asarray(Image.open(FC.SRC).convert("RGB")).astype(float)
    m = ndimage.binary_opening(a.mean(2) < 225, np.ones((3, 3)))
    lab, _ = ndimage.label(m)
    sub = lab == lab[400, 300]
    sub[:, 760:] = False
    sub[700:, :] = False
    out = {}
    for y in range(m.shape[0]):
        xs = np.nonzero(sub[y])[0]
        if len(xs):
            out[(BASE - y) / UPX] = (xs.min() - BODY_L) / UPX
    return out


def model_left():
    """同一口径量模型的左缘：正投影渲染后取每行最左像素。"""
    import json
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "src"))
    import render_ortho as RO
    from score_front import model_colors
    d, V, F = FC.load_model()
    C = model_colors(d)
    S = 47.6
    W, H = 760, 900
    img = RO.render(V, F, C, RO.camera(0.0, 0.0), W, H, scale=S,
                    center=(0.0, 6.8), smooth=True)
    m = np.asarray(img.convert("L")) < 225
    out = {}
    for row in range(H):
        xs = np.nonzero(m[row])[0]
        if len(xs):
            out[(H / 2.0 - row) / S + 6.8 - 0.0] = (xs.min() - W / 2.0) / S
    # 换算成「距体左缘（-5.0）」的 U 值，与 ref 同口径
    return {y: (x + 5.0) for y, x in out.items()}


if __name__ == "__main__":
    L = ref_left()
    ys = sorted(L)
    print(" y(U)  左缘x(U)  →半宽(U)")
    for y in [0.2, 0.5, 1.0, 2.0, 3.0, 4.0, 5.0, 5.6, 5.9, 6.1, 6.3, 6.5, 6.8, 7.0, 7.2]:
        k = min(ys, key=lambda t: abs(t - y))
        print(f"{k:6.2f}  {L[k]:7.2f}  {5.0 - L[k]:7.2f}")
