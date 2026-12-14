"""俯视壶嘴专区：参考 vs 模型 等尺度并置 + 掩膜叠合。"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, "src"))
import fitcam as FC, render_ortho as RO, topview_iou as TI  # noqa
OUT = os.path.join(ROOT, "out", "bore")

# 参考：原图俯视 bbox
a = np.asarray(Image.open(FC.SRC).convert("RGB")).astype(float)
m = ndimage.binary_opening(a.mean(2) < 225, np.ones((3, 3)))
lab, _ = ndimage.label(m)
sub = lab == lab[1154, 746]
ys, xs = np.nonzero(sub)
y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
# 截掉底部「俯视图」三字
wr = sub[y0:y1 + 1, x0:x1 + 1].sum(1).astype(float)
cut = len(wr)
for i in range(len(wr) - 1, -1, -1):
    if wr[i] < 0.55 * wr.max():
        cut = i
    else:
        break
y1 = y0 + cut
ref = Image.open(FC.SRC).convert("RGB").crop((x0, y0, x1 + 1, y1))
# 模型：正交俯视
MDL = os.path.join(HERE, "bore_model.json")
d, V, F, C = RO.load(MDL)
PIT = 1.5707
img = RO.render(V, F, C, RO.camera(0.0, PIT), 900, 900, smooth=True)
mm = RO.mask_view(V, F, 0.0, PIT, w=900, h=900)
yy, xx = np.nonzero(mm)
mdl = img.crop((xx.min(), yy.min(), xx.max() + 1, yy.max() + 1))
# 等尺度：模型归一到参考 bbox 宽
k = ref.width / mdl.width
mdl = mdl.resize((ref.width, int(mdl.height * k)), Image.LANCZOS)
H = max(ref.height, mdl.height)
panel = Image.new("RGB", (ref.width * 2 + 18, H + 30), (250, 250, 248))
panel.paste(ref, (0, 30)); panel.paste(mdl, (ref.width + 18, 30))
fnt = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 17)
dr = ImageDraw.Draw(panel)
dr.text((6, 6), "参考 俯视", fill=(150, 60, 50), font=fnt)
dr.text((ref.width + 24, 6), "模型 俯视（等尺度）", fill=(40, 90, 150), font=fnt)
panel.save(os.path.join(OUT, "俯视_壶嘴_并置.png"))
print("ref bbox", (x0, y0, x1, y1), "size", ref.size, "model scaled h", mdl.height)
