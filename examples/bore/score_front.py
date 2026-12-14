"""正视同机位整器 IoU（快，约 2s）。口径：fitcam 的 norm_ref/norm_model 归一，
掩膜 = 渲染图亮度<225。注意：与 §17.4 记录的旧口径不同，跨轮只可比同类量。"""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, "src"))
import fitcam as FC          # noqa: E402
import render_ortho as RO    # noqa: E402


def model_colors(d):
    cols = []
    for g in d["groups"]:
        c = np.array([int(g["color"][i:i + 2], 16) for i in (1, 3, 5)], float)
        cols.append((len(g["F"]), c))
    return np.concatenate([np.tile(c, (n, 1)) for n, c in cols])


def main():
    cam = json.load(open(os.path.join(ROOT, "out", "bore", "fitcam.json")))
    ref, _ = FC.norm_ref(FC.ref_front_mask())
    d, V, F = FC.load_model()
    C = model_colors(d)
    img = RO.render(V, F, C, RO.camera(cam["yaw"], cam["pitch"]), 760, 900,
                    scale=FC.UPX, center=(0.0, 6.8), smooth=True)
    m = np.asarray(img.convert("L")) < 225
    got, _ = FC.norm_model(m)
    v = FC.iou(ref, got)
    json.dump({"iou": round(v, 4)},
              open(os.path.join(ROOT, "out", "bore", "front_iou.json"), "w", encoding="utf-8"))
    print("%.4f" % v)


if __name__ == "__main__":
    main()
