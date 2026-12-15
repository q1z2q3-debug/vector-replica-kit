#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""全视角普查板：8 方位（平视）+ 4 俯角 + 4 仰角，等尺度等中心。

用途：找一个件在「哪个角度不成立」——穿模、薄肉、硬坎、悬空、断面。
没有参考的视角不能比 IoU，只能看实体自洽。这是**探索器，不是判分器**。
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "src"))
import render_ortho as RO          # noqa: E402
from PIL import Image, ImageDraw, ImageFont   # noqa: E402

FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
CELL = 380


def main(out_path):
    data, V, F, C = RO.load(os.path.join(HERE, "bore_model.json"))
    rows = [
        ("平视", [(0, 0.06), (45, 0.06), (90, 0.06), (135, 0.06),
                 (180, 0.06), (225, 0.06), (270, 0.06), (315, 0.06)]),
        ("俯30", [(0, 0.52), (90, 0.52), (180, 0.52), (270, 0.52)]),
        ("俯60", [(0, 1.02), (90, 1.02), (180, 1.02), (270, 1.02)]),
        ("仰20", [(0, -0.34), (90, -0.34), (180, -0.34), (270, -0.34)]),
    ]
    ncol = 8
    nrow = len(rows)
    W, H = CELL * ncol, CELL * nrow + 26 * nrow
    sheet = Image.new("RGB", (W, H), (248, 248, 246))
    dr = ImageDraw.Draw(sheet)
    try:
        f = ImageFont.truetype(FONT, 15)
    except Exception:
        f = ImageFont.load_default()
    for r, (label, views) in enumerate(rows):
        y0 = r * (CELL + 26)
        dr.text((8, y0 + 5), label, fill=(30, 30, 30), font=f)
        for c, (yaw, pitch) in enumerate(views):
            im = RO.render(V, F, C, RO.camera(math.radians(yaw), pitch),
                           CELL, CELL, smooth=True)
            sheet.paste(im, (c * CELL, y0 + 26))
            dr.text((c * CELL + 6, y0 + 28),
                    "%d° pitch%.0f" % (yaw, math.degrees(pitch)),
                    fill=(150, 60, 40), font=f)
    sheet.save(out_path)
    print("ok", out_path, sheet.size)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "out/bore/全视角_v52.png")