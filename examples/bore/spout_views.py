"""壶嘴四视：只看嘴的形态，不做 IoU。"""
import sys, os, json, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
import render_ortho as RO
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(HERE, "bore_model.json"), encoding="utf-8"))
V, F = [], []
for g in d["groups"]:
    if g["name"] in ("足",):        # 只看上半，脚不参与
        continue
    o = len(V); V.extend(g["V"]); F.extend([(a + o, b + o, c + o) for (a, b, c) in g["F"]])
V = np.array(V, dtype=float); F = np.array(F)
C = np.tile(np.array([[205.0, 197.0, 184.0]]), (len(F), 1))

outs = []
for (yaw, pitch) in [(-1.5707, 0.12), (-0.95, 0.30), (-0.45, 0.55), (0.0, 1.50)]:
    R = RO.camera(yaw, pitch)
    img = RO.render(V, F, C, R, 520, 520, scale=30, center=(0.0, 6.2), bg=(250, 249, 246), smooth=True)
    outs.append(img if isinstance(img, Image.Image) else Image.fromarray(img.astype(np.uint8)))
W = sum(i.width for i in outs); H = max(i.height for i in outs)
board = Image.new("RGB", (W, H), (250, 249, 246))
x = 0
for i in outs:
    board.paste(i, (x, 0)); x += i.width
board.save(sys.argv[1])
print("ok", sys.argv[1], board.size)
