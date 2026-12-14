"""在参考俯视图上叠同心圈（U 为单位），目检盖环半径。"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE); import fitcam as FC
OUT = os.path.join(ROOT, "out", "bore")
CX, CY, U = 746.5, 1154.0, 54.9
im = Image.open(FC.SRC).convert("RGB")
dr = ImageDraw.Draw(im)
fnt = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 15)
for r, tag in [(1.58, "1.58"), (2.06, "2.06"), (2.47, "2.47"), (2.65, "2.65")]:
    R = r * U
    dr.ellipse([CX - R, CY - R, CX + R, CY + R], outline=(220, 30, 30), width=2)
    dr.text((CX + R + 2, CY - 7), tag, fill=(220, 30, 30), font=fnt)
dr.line([CX - 6, CY, CX + 6, CY], fill=(30, 120, 30), width=2)
dr.line([CX, CY - 6, CX, CY + 6], fill=(30, 120, 30), width=2)
im.crop((CX - 160, CY - 160, CX + 160, CY + 160)).resize((640, 640), Image.LANCZOS).save(
    os.path.join(OUT, "俯视_盖环_目检.png"))
print("ok")
