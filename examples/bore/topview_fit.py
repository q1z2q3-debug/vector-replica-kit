"""俯视独立判据：极坐标外轮廓半径签名（不经 IoU）。
把参考俯视与模型俯视各自按「体宽 10U」归一 → 以平面中心为极点在 0–360° 每 5° 取外缘半径，
逐角比对，输出平均/最大偏差（U）与最差角。避开壶嘴扇区（±40° 附近）与提梁投影。
"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "src"))
import render_ortho as RO  # noqa: E402

SRC = "/home/user/.doubao/agent_mode/workspace/.sessions/38459344203890434/attachments/attachment_1797121533_0"
OUT = os.path.join(ROOT, "out", "bore")
CX_REF, CY_REF, UPX_TOP = 746.5, 1154.0, 54.9      # 俯视中心与像素/ U（0.5U 标尺实测）


def ref_top_mask():
    a = np.asarray(Image.open(SRC).convert("RGB")).astype(float)
    m = ndimage.binary_opening(a.mean(2) < 225, np.ones((3, 3)))
    lab, n = ndimage.label(m)
    sub = lab == lab[int(CY_REF), int(CX_REF)]
    sub[: int(CY_REF) - 420, :] = False      # 上方提梁不入
    sub[int(CY_REF) + 380:, :] = False
    sub[:, : int(CX_REF) - 420] = False
    sub[:, int(CX_REF) + 420] = False
    return sub


def polar_r(mask, cx, cy, upx, angles):
    ys, xs = np.nonzero(mask)
    r = np.hypot(xs - cx, ys - cy)
    th = np.degrees(np.arctan2(-(ys - cy), xs - cx)) % 360
    out = {}
    for a in angles:
        d = np.abs(((th - a + 180) % 360) - 180)
        sel = d < 1.6
        out[a] = float(r[sel].max() / upx) if sel.any() else np.nan
    return out


def main():
    angles = list(range(0, 360, 5))
    ref = polar_r(ref_top_mask(), CX_REF, CY_REF, UPX_TOP, angles)

    d = json.load(open(os.path.join(HERE, "bore_model.json"), encoding="utf-8"))
    V, F = [], []
    for g in d["groups"]:
        if g["name"] not in ("身筒", "盖", "颈", "钮"):      # 只取器的本体，壶嘴/提梁/绳不入平面判据
            continue
        o = len(V)
        V.extend(g["V"])
        F.extend([(a + o, b + o, c + o) for a, b, c in g["F"]])
    V = np.array(V, float); F = np.array(F, int)
    m = RO.mask_view(V, F, 0.0, -1.5707, dist=4000, fov=1.2, w=900, h=900)
    ys, xs = np.nonzero(m)
    # 以体宽 10U 归一：取掩膜最大宽度（俯视里体最宽即 10U）
    cx = (xs.min() + xs.max()) / 2.0
    cy = (ys.min() + ys.max()) / 2.0
    upx = (xs.max() - xs.min()) / 10.0
    mod = polar_r(m, cx, cy, upx, angles)

    # 尺度无关化：各自除以「左右向半宽」(r(0)+r(180))/2，消掉 bbox/中心口径差
    def scale_of(dd):
        a, b = dd.get(90, np.nan), dd.get(270, np.nan)
        return (a + b) / 2.0 if not (np.isnan(a) or np.isnan(b)) else np.nan
    sr, sm = scale_of(ref), scale_of(mod)
    ref = {k: (v / sr if not np.isnan(v) else v) for k, v in ref.items()}
    mod = {k: (v / sm if not np.isnan(v) else v) for k, v in mod.items()}
    # 参考掩膜含壶嘴：只取归一后 r<=1.12 的角（本体自轮廓），并做平面转角搜索
    def score_of(shift):
        ds, ws = [], []
        for a in angles:
            rv = ref[a]
            if np.isnan(rv) or rv > 1.12:
                continue
            mv = mod[(a + shift) % 360]
            if np.isnan(mv):
                continue
            ds.append(abs(mv - rv)); ws.append((abs(mv - rv), a, rv, mv))
        return (float(np.mean(ds)) if ds else 9.9), ds, ws
    best = (9.9, 0, [], [])
    for sh in range(-20, 21, 5):
        mean, ds, ws = score_of(sh)
        if mean < best[0]:
            best = (mean, sh, ds, ws)
    diffs, worst = best[2], sorted(best[3], reverse=True)
    worst.sort(reverse=True)
    res = {"plan_rot_deg": best[1], "scale_ref_U": round(float(sr),3), "scale_mod_U": round(float(sm),3), "n_angles": len(diffs),
           "mean_abs_U": round(float(np.mean(diffs)), 3),
           "max_abs_U": round(float(np.max(diffs)), 3),
           "worst": [(a, round(rv, 2), round(mv, 2)) for _, a, rv, mv in worst[:5]],
           "ref": {a: round(v, 2) for a, v in ref.items() if not np.isnan(v)},
           "model": {a: round(v, 2) for a, v in mod.items() if not np.isnan(v)}}
    json.dump(res, open(os.path.join(OUT, "topview_fit.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(json.dumps({k: res[k] for k in ("n_angles", "mean_abs_U", "max_abs_U", "worst")},
                     ensure_ascii=False))
    return res


if __name__ == "__main__":
    main()
