"""壶嘴「竖直高度」三档对读：同一水平伸出，只改竖向。

用户口径是正视图里嘴要高，不是向外伸得更长。这里固定 tip_x=6.55（≈参考的伸出量），
只动根心下移量、根竖半高、尖端高度、端口竖半高，看高到哪一档还与参考读得通。
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)               # HERE 必须优先，否则 import 到 src/build.py
import importlib.util as _iu
_spec = _iu.spec_from_file_location("bore_build", os.path.join(HERE, "build.py"))
B = _iu.module_from_spec(_spec); _spec.loader.exec_module(B)
import fitcam as FC                    # noqa: E402
import render_ortho as RO              # noqa: E402
from score_front import model_colors   # noqa: E402

VAR = [  # tag, root_y, hy, hz, tip_y, port_py, port_pz
    ("A 低（≈参考）", 5.116, 1.060, 1.147, 6.52, 0.400, 0.426),
    ("B 中",          4.980, 1.240, 1.020, 6.72, 0.470, 0.400),
    ("C 高",          4.860, 1.380, 0.960, 6.90, 0.530, 0.380),
]
UPX, BODY_L, BASE = 47.6, 144.0, 690.0
x0, x1, y0, y1 = 1.0, 7.2, 2.6, 7.6
a = np.asarray(Image.open(FC.SRC).convert("RGB"))
px0 = int(BODY_L + (x0 + 5.0) * UPX); px1 = int(BODY_L + (x1 + 5.0) * UPX)
py1 = int(BASE - y0 * UPX); py0 = int(BASE - y1 * UPX)
cam = json.load(open(os.path.join(ROOT, "out", "bore", "fitcam.json")))
S = 52.0
W = int((x1 - x0) * S); H = int((y1 - y0) * S)
ref = Image.fromarray(a[py0:py1, px0:px1]).resize((W, H), Image.LANCZOS)

tiles = [("参考", ref)]
for (tag, ry, hy, hz, ty, ppy, ppz) in VAR:
    B.P.update({"sp_root_y": ry, "sp_root_hy": hy, "sp_root_hz": hz,
                "sp_tip_x": 6.55, "sp_tip_y": ty,
                "sp_port_py": ppy, "sp_port_pz": ppz})
    groups = B.build()
    V, F, C = [], [], []
    for (n, v, f, c) in groups:
        o = len(V); V.extend(v); F.extend([(p + o, q + o, r + o) for (p, q, r) in f])
        C.extend([tuple(int(x * 255) for x in (1, 1, 1))] * len(f))
    V = np.array(V, dtype=float)
    img = RO.render(V, np.array(F), np.array(C, dtype=float),
                    RO.camera(cam["yaw"], cam["pitch"]), W, H, scale=S,
                    center=((x0 + x1) / 2, (y0 + y1) / 2), smooth=True)
    tiles.append((tag, img))

pad, top = 14, 46
c = Image.new("RGB", (W * len(tiles) + pad * (len(tiles) + 1), H + top + pad), "#ffffff")
fnt = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 26)
dr = ImageDraw.Draw(c)
for i, (tag, im) in enumerate(tiles):
    x = pad + i * (W + pad)
    c.paste(im, (x, top))
    dr.text((x + 6, 10), tag, font=fnt, fill="#7a1f1f" if i == 0 else "#1f4e7a")
c.save(sys.argv[1]); print("ok", sys.argv[1], c.size)
