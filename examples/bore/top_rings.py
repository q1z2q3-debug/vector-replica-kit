"""俯视径向剖面：以盖钮中心为极点，沿若干方向取亮度，找同心环台阶（凹槽=暗、立面=亮）。
输出半径（U）与亮度曲线，用于定「盖缘 / 槽 / 台缘」三个半径。"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fitcam as FC   # noqa: E402

CX, CY, U = 746.5, 1154.0, 54.9


def profile(a, ang_deg, rmax=4.2):
    t = np.radians(ang_deg)
    rs = np.arange(0.05, rmax, 0.01)
    px = (CX + rs * U * np.cos(t)).astype(int)
    py = (CY - rs * U * np.sin(t)).astype(int)
    return rs, a[py, px]


def main():
    a = np.asarray(Image.open(FC.SRC).convert("RGB")).astype(float).mean(2)
    angs = [90, 75, 105, 60, 120]
    curves = [(ang, *profile(a, ang)) for ang in angs]
    fig = Image.new("RGB", (900, 420), "#ffffff")
    dr = ImageDraw.Draw(fig)
    f = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 18)
    dr.text((10, 6), "俯视径向亮度剖面（横轴 r/U 0–4.2，纵轴亮度）", font=f, fill="#222")
    cols = [(214, 90, 74), (58, 110, 168), (60, 140, 90), (150, 110, 40), (120, 60, 160)]
    for (ang, rs, v), c in zip(curves, cols):
        pts = [(30 + (r / 4.2) * 840, 390 - (v - 60) / 200 * 340) for r, v in zip(rs, v)]
        dr.line(pts, fill=c, width=2)
        dr.text((32 + (ang - 45) * 6, 400), str(ang), fill=c)
    for r in (1.0, 2.0, 2.5, 3.0, 4.0):
        x = 30 + (r / 4.2) * 840
        dr.line([(x, 380), (x, 390)], fill="#888")
        dr.text((x - 8, 365), f"{r:.1f}", fill="#555")
    fig.save(os.path.join(os.path.dirname(os.path.dirname(HERE)), "out", "bore", "俯视_径向剖面.png"))
    # 报数：在 2.0–3.4U 区间找局部极值
    for ang, rs, v in curves:
        seg = [(r, vv) for r, vv in zip(rs, v) if 1.8 <= r <= 3.6]
        dv = np.diff([vv for _, vv in seg])
        dark = [seg[i][0] for i in range(len(dv) - 3) if dv[i] < 0 and dv[i + 1] < 0 and dv[i + 2] > 0]
        print(f"ang {ang}: 暗谷 ≈ {[round(x,2) for x in dark]}")


if __name__ == "__main__":
    main()
