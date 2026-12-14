"""俯视剪影 IoU（第二机位判据）。

参考：原图俯视图 → 亮度掩膜 → 取含 (1154,746.5) 的连通域 → 裁到 bbox。
模型：正交俯视渲染（fov 1.2 / dist 4000）→ 掩膜。
对齐：两图各自按 bbox 宽度归一到 640px、按掩膜质心居中对齐，
再做「旋转（±10°，步 2°）× 缩放（0.94–1.06，步 0.02）」搜索，取 IoU 最大。

已知偏置：参考俯视是带透视的渲染，近侧略大，理论上限到不了 1.0；
故该分数只用于**同一口径下比较模型版本**，不与正视 IoU 互比。
"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, "src"))
import fitcam as FC          # noqa: E402
import render_ortho as RO    # noqa: E402

OUT = os.path.join(ROOT, "out", "bore")
CX, CY = 746.5, 1154.0
W = 640


def ref_mask():
    a = np.asarray(Image.open(FC.SRC).convert("RGB")).astype(float)
    # 5×5 开运算去掉图上的虚线十字（细线约 1–2px，会污染 bbox 与开口读数）
    m = ndimage.binary_opening(a.mean(2) < 225, np.ones((5, 5)))
    m = ndimage.binary_closing(m, np.ones((5, 5)))
    lab, _ = ndimage.label(m)
    sub = lab == lab[int(CY), int(CX)]
    ys, xs = np.nonzero(sub)
    sub = sub[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    # 去掉底部「俯视图」三字：从最后一行往上找，行宽骤降到 <55% 最大宽处截断
    wr = sub.sum(1).astype(float)
    wmax = wr.max()
    cut = len(wr)
    for i in range(len(wr) - 1, -1, -1):
        if wr[i] < 0.55 * wmax:
            cut = i
        else:
            break
    return sub[:cut]


def model_mask():
    d, V, F = FC.load_model()
    m = RO.mask_view(V, F, 0.0, 1.5707, dist=4000, fov=1.2, w=900, h=900)
    ys, xs = np.nonzero(m)
    return m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def norm(m, wh=W):
    """按宽度归一到 wh、置中到 wh×wh，返回 float 掩膜与缩放后宽度"""
    p = Image.fromarray((m * 255).astype(np.uint8))
    k = wh / m.shape[1]
    p = p.resize((int(m.shape[1] * k), int(m.shape[0] * k)), Image.BILINEAR)
    a = np.asarray(p) > 127
    out = np.zeros((wh, wh), bool)
    y0 = (wh - a.shape[0]) // 2
    out[y0:y0 + a.shape[0], :] = a
    return out


def iou(a, b):
    u = (a | b).sum()
    return float((a & b).sum() / u) if u else 0.0


def main():
    A = norm(ref_mask())
    B0 = norm(model_mask())
    best = (0, 0, 0)
    for rot in range(-18, 19, 2):
        for s in np.arange(0.90, 1.121, 0.02):
            B = np.asarray(Image.fromarray((B0 * 255).astype(np.uint8)).rotate(
                rot, resample=Image.BILINEAR, center=(W / 2, W / 2))) > 127
            if abs(s - 1) > 1e-6:
                im = Image.fromarray((B * 255).astype(np.uint8))
                nw = int(W * s)
                im = im.resize((nw, nw), Image.BILINEAR)
                off = (nw - W) // 2
                im = im.crop((off, off, off + W, off + W))
                B = np.asarray(im) > 127
            v = iou(A, B)
            if v > best[0]:
                best = (v, rot, float(s))
    # 差异图
    B = np.asarray(Image.fromarray((B0 * 255).astype(np.uint8)).rotate(
        best[1], resample=Image.BILINEAR, center=(W / 2, W / 2))) > 127
    img = np.full((W, W, 3), 250, np.uint8)
    img[A] = [214, 90, 74]
    img[B] = [58, 110, 168]
    img[A & B] = [70, 72, 68]
    im = Image.fromarray(img)
    fnt = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 20)
    ImageDraw.Draw(im).text((14, 10), "俯视剪影 IoU %.3f  rot %d°  scale %.2f"
                            % (best[0], best[1], best[2]), fill=(30, 32, 36), font=fnt)
    im.save(os.path.join(OUT, "俯视_对读_剪影.png"))
    json.dump({"iou": round(best[0], 4), "rot": best[1], "scale": best[2]},
              open(os.path.join(OUT, "topview_iou.json"), "w"), indent=1)
    print("top IoU %.4f  rot %d  scale %.2f" % best)


if __name__ == "__main__":
    main()
