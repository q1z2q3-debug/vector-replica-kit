"""定点裁切对读：ref 与模型按同一 U 尺度并排（用于看局部形制，不作判分）。
用法：python3 cmp_crop.py x0 x1 y0 y1 out.png  （U 单位；x 为全器坐标，y 自底）"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, "src"))
import fitcam as FC          # noqa: E402
import render_ortho as RO    # noqa: E402
from score_front import model_colors  # noqa: E402

x0, x1, y0, y1 = map(float, sys.argv[1:5])
out = sys.argv[5]
UPX, BODY_L, BASE = 47.6, 144.0, 690.0          # 参考：体左缘 x=144、底边 y=690、47.6px/U
a = np.asarray(Image.open(FC.SRC).convert("RGB"))
px0 = int(BODY_L + (x0 + 5.0) * UPX); px1 = int(BODY_L + (x1 + 5.0) * UPX)
py1 = int(BASE - y0 * UPX); py0 = int(BASE - y1 * UPX)
ref = Image.fromarray(a[py0:py1, px0:px1])

d, V, F = FC.load_model()
C = model_colors(d)
cam = json.load(open(os.path.join(ROOT, "out", "bore", "fitcam.json")))
S = 60.0
W = int((x1 - x0) * S); H = int((y1 - y0) * S)
img = RO.render(V, F, C, RO.camera(cam["yaw"], cam["pitch"]), W, H, scale=S,
                center=((x0 + x1) / 2, (y0 + y1) / 2), smooth=True)
ref = ref.resize((W, H), Image.LANCZOS)
c = Image.new("RGB", (W * 2 + 24, H + 44), "#ffffff")
fnt = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 24)
dr = ImageDraw.Draw(c)
dr.text((8, 6), "参考", font=fnt, fill="#7a1f1f")
dr.text((W + 32, 6), "模型", font=fnt, fill="#1f4e7a")
c.paste(ref, (0, 40)); c.paste(img, (W + 24, 40))
c.save(out); print(c.size, out)
