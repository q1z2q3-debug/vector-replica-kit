"""转台：等尺度等中心转 360°，出联络表（探索用，不是判分）。
固定三维中心 + 全程最大外廓 => 各帧不跳、可直接横向比形。
用法：python3 turntable.py [n] [out.png]
"""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "src"))
import render_ortho as RO  # noqa

N = int(sys.argv[1]) if len(sys.argv) > 1 else 16
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "out", "bore", "转台_360.png")
W = H = 520
PITCH = 0.12

d, V, F, C = RO.load(os.path.join(HERE, "bore_model.json"))
lo, hi = V.min(0), V.max(0)
C3 = (lo + hi) / 2
# 全程最大外廓 → 统一 scale
ex = ey = 0.0
for i in range(N):
    R = RO.camera(2 * math.pi * i / N, PITCH)
    xy = V @ R.T
    ex = max(ex, xy[:, 0].max() - xy[:, 0].min())
    ey = max(ey, xy[:, 1].max() - xy[:, 1].min())
SC = min((W - 30) / ex, (H - 30) / ey)

cols = 6 if N > 12 else 4
rows = (N + cols - 1) // cols
sheet = Image.new("RGB", (cols * W, rows * H + 34), (250, 249, 246))
fnt = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 16)
dr = ImageDraw.Draw(sheet)
dr.text((12, 9), "转台 360°（%d 帧，等尺度等中心；俯角 %.0f°）" % (N, math.degrees(PITCH)), fill=(40, 42, 46), font=fnt)
for i in range(N):
    yaw = 2 * math.pi * i / N
    R = RO.camera(yaw, PITCH)
    cen = (C3 @ R.T)[:2]
    im = RO.render(V, F, C, R, W, H, scale=SC, center=cen, smooth=True)
    x0, y0 = (i % cols) * W, (i // cols) * H + 34
    sheet.paste(im, (x0, y0))
    ImageDraw.Draw(sheet).text((x0 + 8, y0 + 6), "%d°" % round(math.degrees(yaw)), fill=(150, 60, 50), font=fnt)
sheet.save(OUT)
print("ok", OUT, sheet.size, "scale=%.1f" % SC)
