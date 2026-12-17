#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
examples/bore/build.py — 般若自在燒壺 · 提梁方圓版：实体分件模型（单源）

数据源：zhiqi-shangxiang/cases/bore/源/形制规格_v5.md §二（26 项实测，U=体宽/10）
产物：bore_model.json（V/F/groups/geo）、bore.obj、out/bore/*.png（三视）

纪律（vector-replica-kit 灵魂）：
  ① 单一数据源：几何与标注同源，标注数字全部由本文件 P 表反算
  ② 忠实优先：原图没有的不加（无托碟、无刻花、无额外把件）
  ③ 可追溯：每个参数带出处（实测/推断）
"""
from __future__ import annotations

import json
import math
import os
import hashlib
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "src"))
import numpy as np  # noqa: E402
import parts3d as P3  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))

# ============ 参数表（U）============
P = {
    # 平面
    "W": 10.000, "ratio_dz": 0.911, "cut_x": 0.020, "cut_z": 0.022, "fillet": 1.90,
    # 身筒
    "y_base": 0.0, "y_eave": 6.176, "a_base": 4.880, "a_belly": 4.930,
    # 屋面（直坡 30°，收到平台）
    "y_platform": 7.552, "a_platform": 2.520, "roof_k": 1.00, "roof_n": 20,
    # 盖
    "lid_r": 2.060, "y_lid_top": 7.615, "y_lid_face": 7.615, "y_lid_bot": 7.480,
    "lid_step_r": 1.420,
    # 短颈 + 球钮
    "neck_r": 0.200, "y_neck_top": 7.930,
    "knob_r": 0.440, "y_knob_c": 8.330,
    # 挂钩耳
    "ear_x": 3.980, "ear_w": 1.560, "ear_y0": 6.300, "ear_y1": 8.620,
    "ear_t": 0.760, "ear_top_r": 0.700, "ear_hole_w": 0.950, "ear_hole_h": 0.840, "ear_hole_y": 7.600,
    "ear_foot_w": 1.640, "ear_foot_t": 0.620, "ear_foot_h": 0.300,
    "hook_R": 0.780, "hook_r": 0.0, "hook_rz": 0.295, "hook_sq": 0.920, "hook_cusp": 0.220, "hook_rise": 0.10, "hook_cusp_pow": 3.0,
    "eye_R": 0.360, "eye_r": 0.250,
    # 提梁
    "bail_leg_x": 3.980, "bail_head_cy": 9.350,
    "foot_h": 0.160, "foot_w": 0.300, "sp_embed": 0.020, "skirt_z": 1.000,
    "bail_front_z": 0.700, "bail_dip_y0": 9.000, "bail_dip_y1": 8.300,
    "bail_bend_r": 0.420, "bail_bore_y": 8.020,
    "bail_tip_drop": 0.560, "bail_tip_land": -0.420, "bail_tip_z": -0.420,
    "pin_r": 0.300, "pin_z0": 1.000, "pin_z1": -0.500,
    "bail_R": 4.630, "bail_cy": 8.926, "bail_cx": 0.10, "bail_r": 0.300, "bail_r_end": 0.158,
    "bail_apex": 13.553,
    # 缠绳
    "rope_len": 8.500, "rope_R": 0.375, "rope_a": 0.195, "rope_b": 0.170,
    "rope_pitch": 0.2835, "rope_Rend": 0.330, "rope_ramp": 0.42,
    "rope_k": 0.12, "rope_taper": 2.8,
    "collar_R": 0.385, "collar_r": 0.215, "collar_w": 0.340,
    # 壶流
    "sp_ang": 53.0, "sp_root_y": 4.800, "sp_tip_x": 6.55, "sp_tip_y": 6.90,
    "sp_root_r": 0.860, "sp_mouth_r": 0.660, "sp_bore_r": 0.290,
    "sp_lip_r": 0.085, "sp_port": 50.0, "sp_port_p": 2.0, "sp_root_p": 2.0, "sp_root_hy": 1.380, "sp_root_hz": 1.080, "sp_port_py": 0.530, "sp_port_pz": 0.430, "sp_pull": -0.12,
    # 印
    "seal_x": -2.206, "seal_y": 3.761, "seal_w": 1.050, "seal_h": 3.067,
    # 铆钉
    "rivet_r": 0.085, "vent_r": 0.160,
}
P["D"] = P["W"] * P["ratio_dz"]
SEG = 64          # 环向分段（外廓）
RING_SEG = 48


def rrect(a, b, r, n=48):
    """圆角矩形（x–z 平面，逆时针），按弧长等分成 n 点。
    近方形平面不能用 fillet_poly（切角边太短，圆角被夹住），必须直接造形。"""
    r = max(1e-4, min(r, min(a, b) * 0.98))
    ax, bz = a - r, b - r
    k = 24
    dense = []
    dense += [(a, -bz + 2 * bz * i / (k - 1)) for i in range(k)]          # 右边 ↑
    dense += [(ax + r * math.cos(math.pi / 2 * i / (k - 1)),
               bz + r * math.sin(math.pi / 2 * i / (k - 1))) for i in range(1, k)]
    dense += [(ax - 2 * ax * i / (k - 1), b) for i in range(1, k)]         # 上边 ←
    dense += [(-ax + r * math.cos(math.pi / 2 + math.pi / 2 * i / (k - 1)),
               bz + r * math.sin(math.pi / 2 + math.pi / 2 * i / (k - 1))) for i in range(1, k)]
    dense += [(-a, bz - 2 * bz * i / (k - 1)) for i in range(1, k)]        # 左边 ↓
    dense += [(-ax + r * math.cos(math.pi + math.pi / 2 * i / (k - 1)),
               -bz + r * math.sin(math.pi + math.pi / 2 * i / (k - 1))) for i in range(1, k)]
    dense += [(-ax + 2 * ax * i / (k - 1), -b) for i in range(1, k)]       # 下边 →
    dense += [(ax + r * math.cos(1.5 * math.pi + math.pi / 2 * i / (k - 1)),
               -bz + r * math.sin(1.5 * math.pi + math.pi / 2 * i / (k - 1))) for i in range(1, k)]
    # 弧长等分
    cum = [0.0]
    for i in range(1, len(dense)):
        cum.append(cum[-1] + math.hypot(dense[i][0] - dense[i - 1][0],
                                        dense[i][1] - dense[i - 1][1]))
    total = cum[-1]
    out = []
    j = 0
    for i in range(n):
        d = total * i / n
        while j < len(cum) - 2 and cum[j + 1] < d:
            j += 1
        t = 0.0 if cum[j + 1] == cum[j] else (d - cum[j]) / (cum[j + 1] - cum[j])
        out.append((dense[j][0] + (dense[j + 1][0] - dense[j][0]) * t,
                    dense[j][1] + (dense[j + 1][1] - dense[j][1]) * t))
    return out


def plan(a, b, cx=0.0, cz=0.0, sub=6, fk=1.0, blend=0.0):
    """圆角八角平面：先出八边硬角，再给八个角加圆角（半径按 a 等比，随收分自动缩）。
    参考稿的平面是「圆角方 + 四角大削角」，不是棱柱。"""
    R = P["fillet"] * a / 5.0 * fk
    if P["cut_x"] < 0.05:
        pts = rrect(a, b, R, n=8 * max(3, sub))
    else:
        base = P3.oct_plan(a, b, cx, cz, P["cut_x"], P["cut_z"], sub=1)
        pts = P3.fillet_poly(base, R, n_arc=max(3, sub))
    if blend > 0.0:
        # 八边轮廓按同一方向混合到内接椭圆：屋面靠上处化圆，彻底消掉棱线
        out = []
        for (x, z) in pts:
            r = math.hypot(x / a, z / b) or 1e-9
            ex, ez = x / r, z / r
            out.append((cx + x * (1 - blend) + ex * blend,
                        cz + z * (1 - blend) + ez * blend))
        return out
    return pts


def orient(V, F):
    """按符号体积统一为外向绕序（闭合实体）"""
    v = np.asarray(V, dtype=float); f = np.asarray(F, dtype=np.int64)
    t = v[f]
    vol = np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6
    if vol < 0:
        F = [(a, c, b) for (a, b, c) in F]
    return V, F


def build_body():
    """身筒 + 屋面 + 平台封顶：一张连续放样（同拓扑八角圈）"""
    b = P["W"] * P["ratio_dz"] / 2
    a_eave, a0 = P["a_belly"], P["a_base"]
    secs = []
    # 底：坐在圈足上（圈足另建，见 build_foot），此处只留一条极浅的内缩防拼缝
    secs.append((P["foot_h"], plan(a0 * 0.998, b * 0.998)))
    secs.append((P["foot_h"] + 0.120, plan(a0, b)))
    # 直壁微鼓
    for t, yy in [(0.18, 1.200), (0.42, 2.600), (0.66, 3.900), (0.86, 5.100)]:
        aa = a0 + (a_eave - a0) * (t ** 0.62)
        secs.append((yy, plan(aa, b * aa / a_eave)))
    secs.append((P["y_eave"], plan(a_eave, b)))
    # 檐口圆角：墙面到屋面的转折不能是硬棱（参考件这一圈是软的高光带）
    RE = 0.155
    for k in range(1, 4):
        th = (k / 3.0) * (math.pi / 2.0)
        secs.append((P["y_eave"] - RE + RE * math.sin(th),
                     plan(a_eave - RE + RE * math.cos(th),
                          b - RE + RE * math.cos(th), sub=6)))
    # 屋面：微凸穹面 + 肩部化圆（轮廓在靠上处渐变为内接椭圆 → 棱线消失）
    ap = P["a_platform"]
    bp = P["a_platform"] * P["ratio_dz"]
    y0 = P["y_eave"] - RE + RE
    a0 = a_eave - RE
    b0 = b - RE
    n = int(P["roof_n"])
    g_a = P["roof_k"]
    for k in range(1, n + 1):
        t = k / n
        yy = y0 + (P["y_platform"] - y0) * t
        w = (1.0 - t) ** g_a                  # 穹面：中段半径留在线性之外
        a_t = ap + (a0 - ap) * w
        b_t = bp + (b0 - bp) * w
        # 屋面到顶**完全化圆**：参考俯视里屋面平顶是一个大圆（不是方台），
        # 旧 blend 上限 0.72（内接椭圆）→ 平顶仍是方的
        secs.append((yy, plan(a_t, b_t, blend=min(1.0, 1.0 * (t ** 1.15)))))
    # 盖座：平台上再起一圈小台，让盖从台里长出来 —— 否则盖板从 90°/270° 看是「浮板」
    dz = P["ratio_dz"]
    # 盖座（圆口）：叠圈实测盖缘在 2.06U，台缘 2.52U —— 两者之间还有一圈缓坡，
    # 起一圈圆口小台把盖坐进去（方口盖座已撤，盖是圆的）
    for ra, dy, bl in ((2.320, 0.010, 0.86), (2.170, 0.030, 0.96), (2.100, 0.048, 1.00)):
        secs.append((P["y_platform"] + dy, plan(ra, ra * dz, blend=bl)))
    # 顶面不封：中心这一圈要留给「口」当孔。封了就是一块平板，取掉盖只能看见板。
    V, F = P3.loft_y(secs, cap_bottom=True, cap_top=False)
    return V, F


def build_foot():
    """圈足：外壁与身筒齐平，内壁内缩 foot_w，脚沿小圆角；底面抬到 foot_h。
    仰视于是看到「一圈脚 + 内凹的底」，不再是一整块平板 —— 这是全视角里最扎眼的不成立。
    典型铸铁壶底就是一圈脚圈着地、底心凹进去。"""
    a0, b = P["a_base"], P["W"] * P["ratio_dz"] / 2
    hf, wf = P["foot_h"], P["foot_w"]
    lv = [(hf, 1.000), (hf * 0.30, 1.000), (0.000, 0.994)]
    V, F = [], []
    ringO, ringI = [], []
    for (yy, s_) in lv:
        O = plan(a0 * s_, b * s_)
        I = plan((a0 - wf) * s_, (b - wf) * s_)
        o0 = len(V); V.extend([(x, yy, z) for (x, z) in O])
        ringO.append(list(range(o0, o0 + len(O))))
        o1 = len(V); V.extend([(x, yy, z) for (x, z) in I])
        ringI.append(list(range(o1, o1 + len(I))))
    n = len(ringO[0])
    for k in range(len(lv) - 1):
        A, B = ringO[k], ringO[k + 1]
        for i in range(n):
            j = (i + 1) % n
            F.append((A[i], A[j], B[j])); F.append((A[i], B[j], B[i]))
        A, B = ringI[k], ringI[k + 1]
        for i in range(n):
            j = (i + 1) % n
            F.append((A[i], B[j], A[j])); F.append((A[i], B[i], B[j]))
    O1, I1 = ringO[-1], ringI[-1]
    for i in range(n):                                  # 脚沿环面
        j = (i + 1) % n
        F.append((O1[i], I1[i], I1[j])); F.append((O1[i], I1[j], O1[j]))
    O0, I0 = ringO[0], ringI[0]
    for i in range(n):                                  # 顶面环（被身筒底盖住，仍闭合）
        j = (i + 1) % n
        F.append((O0[i], O0[j], I0[j])); F.append((O0[i], I0[j], I0[i]))
    return orient(V, F)


def build_mouth():
    """口腔：**真孔真腔**。

    v5.7 的「口」只是坐在顶板上的一只 0.55U 浅碗 —— 顶板没开孔，取掉盖看见的还是平板。
    这里改成：身筒顶面 cap_top=False 留出 φ4.20 的孔，口件从孔沿（yp+0.048）一路做到
    yp−2.40 的腔底（深 2.45U ≈ 29mm），腔心封底。口沿外径与身筒顶圈同形（超椭圆 blend=1），
    略放大 0.004 咬住缝。

    绕序：loft 按 y 递增由底到沿做，得到的是「腔的外表面」朝向，需整体翻面才朝腔内。
    """
    yp = P["y_platform"]
    dz = P["ratio_dz"]
    ra = 2.104
    rows = [(yp + 0.048, ra, 1.00), (yp + 0.006, 2.082, 1.00), (yp - 0.150, 2.045, 0.94),
            (yp - 0.470, 1.975, 0.62), (yp - 0.900, 1.880, 0.26), (yp - 1.400, 1.740, 0.06),
            (yp - 1.900, 1.470, 0.0), (yp - 2.240, 1.020, 0.0), (yp - 2.400, 0.480, 0.0),
            (yp - 2.440, 0.001, 0.0)]
    secs = []
    for (yy, r, bl) in rows:
        secs.append((yy, plan(r, r * dz, blend=bl, sub=8)))
    V, F = P3.loft_y(list(reversed(secs)), cap_bottom=True, cap_top=False)
    F = [(a, c, b) for (a, b, c) in F]      # 翻面：法线朝腔内（朝上、朝中心）
    return V, F


def build_lid():
    """盖：**圆盘**（我们自己的参考俯视图证据：多道同心圆环，非圆角方）。
    v4.14 曾改成圆角方盘，是**分数陷阱**：方盖在四角多占剪影面积，正视 IoU 反而涨 0.0014，
    但俯视图直接推翻。形制优先，回到圆。
    剖面：立边 → 薄缘 → 面（台缘 2.06 / 内台阶 1.58 / 极浅起拱）。"""
    t, b, R = P["y_lid_face"], P["y_lid_bot"], P["lid_r"]
    prof = [(0.00, t + 0.024), (0.62, t + 0.023), (P["lid_step_r"] - 0.10, t + 0.020),
            (P["lid_step_r"], t + 0.012), (P["lid_step_r"] + 0.04, t + 0.004),
            (R - 0.14, t + 0.002), (R - 0.06, t - 0.006),
            (R, t - 0.030), (R + 0.010, t - 0.055), (R - 0.02, b + 0.010),
            (R - 0.08, b), (0.00, b)]
    return P3.lathe(prof, SEG)


def build_lid_seam():
    """盖与平台之间的一圈缝：暗色薄环，让「盖」在渲染里读得出来"""
    R = P["lid_r"] + 0.012
    prof = [(R - 0.055, P["y_lid_face"] - 0.060), (R, P["y_lid_face"] - 0.070),
            (R + 0.02, P["y_platform"] + 0.004), (R + 0.02, P["y_platform"] - 0.02),
            (R - 0.05, P["y_platform"] - 0.02)]
    return P3.lathe(prof, SEG)


def build_neck_knob():
    V1, F1 = P3.lathe([(P["neck_r"], P["y_lid_top"] - 0.01), (P["neck_r"], P["y_neck_top"])], 32)
    V2, F2 = P3.sphere(P["knob_r"], (0, P["y_knob_c"], 0), 40, 22)
    return [(V1, F1), (V2, F2)]


def stadium(w, h, cy, n=28):
    """竖放圆角矩形轮廓（宽 w 高 h 中心 cy），逆时针 n 点"""
    r = w / 2
    y0, y1 = cy - h / 2, cy + h / 2
    cs = [(0, y0 + r, -math.pi / 2, 0.0), (0, y1 - r, 0.0, math.pi / 2),
          (0, y1 - r, math.pi / 2, math.pi), (0, y0 + r, math.pi, 1.5 * math.pi)]
    per = max(2, n // 4)
    pts = []
    for (cx, cyy, a0, a1) in cs:
        for i in range(per):
            a = a0 + (a1 - a0) * i / per
            pts.append((cx + r * math.cos(a), cyy + r * math.sin(a)))
    return pts


def cap_outline(w, h, cy, rt, n=40):
    """方脸圆头轮廓：两侧直边 + 顶部一段半径 rt 的圆弧过渡 + 近平的顶。
    （参考耳柱不是胶囊：顶是"圆角方头"，侧脸平、有一条明显的顶肩线。）"""
    rt = min(rt, w / 2, h * 0.9)
    x0, x1 = -w / 2, w / 2
    yb, yt = cy - h / 2, cy + h / 2
    pts = []
    n_arc = max(4, n // 2)
    n_flat = max(2, n // 6)
    for i in range(n_arc + 1):                      # 左顶角
        a = math.pi - (math.pi / 2) * i / n_arc
        pts.append((x0 + rt + rt * math.cos(a), yt - rt + rt * math.sin(a)))
    for i in range(1, n_flat + 1):                  # 顶平段
        pts.append((x0 + rt + (w - 2 * rt) * i / n_flat, yt))
    for i in range(1, n_arc + 1):                   # 右顶角
        a = math.pi / 2 - (math.pi / 2) * i / n_arc
        pts.append((x1 - rt + rt * math.cos(a), yt - rt + rt * math.sin(a)))
    pts.append((x1, yb))                            # 右侧下到底
    for i in range(1, n_flat * 3 + 1):               # 底边**必须加密**：只有两个端点时，
        pts.append((x1 + (x0 - x1) * i / (n_flat * 3 + 1), yb))   # 按角度缝孔环面会横跨 120° 把孔下半遮死
    return pts


def ring_plate(outer, cx, cy, hw, hh, z0, z1):
    """带孔板沿 z 拉伸。**按极角配对**而非按索引比例 ——
    外轮廓（方脸圆头）点数在直边段稀疏、在圆头段密集，按 k*ni/no 映射会交叉穿透，
    孔的环面就会出黑三角。改成：外轮廓按绕孔心的角度排序，内孔点由同一角度解析求出，
    两者一一对应，缝合必不交叉。"""
    pts = []
    for (x, y) in outer:
        a = math.atan2(y - cy, x - cx) % (2 * math.pi)
        pts.append((a, x, y))
    pts.sort()
    ang = [t[0] for t in pts]
    O = [(t[1], t[2]) for t in pts]
    I = [(cx + hw * math.cos(t), cy + hh * math.sin(t)) for t in ang]
    n = len(O)
    V, F = [], []
    for z in (z0, z1):
        V.extend([(x, y, z) for (x, y) in O])
        V.extend([(x, y, z) for (x, y) in I])
    O0 = list(range(0, n)); I0 = list(range(n, 2 * n))
    O1 = list(range(2 * n, 3 * n)); I1 = list(range(3 * n, 4 * n))
    for i in range(n):
        j = (i + 1) % n
        F.append((O0[i], O0[j], O1[j])); F.append((O0[i], O1[j], O1[i]))   # 外壁
        F.append((I0[i], I1[j], I0[j])); F.append((I0[i], I1[i], I1[j]))   # 孔壁
        F.append((O0[i], I0[j], O0[j])); F.append((O0[i], I0[i], I0[j]))   # 前环面
        F.append((O1[i], O1[j], I1[j])); F.append((O1[i], I1[j], I1[i]))   # 后环面
    return orient(V, F)


def build_ear(side):
    """耳＝肩上一块圆头**竖板**，板中开**沿 x 横向贯穿**的椭圆孔，提梁竖直从孔中穿过。
    建模在局部 x-y 平面（x=板的横向宽度、z=板厚），最后统一绕 y 轴转 90°：
        (x,y,z) -> (z, y, -x)
    于是「横向宽度」变成 z 向（正面看到的宽）、「板厚」变成 x 向（侧面看到的窄），
    孔自然沿 x 贯穿 —— 竖直的梁才可能真正穿过去。竖直梁穿竖平面里的孔是插，不是穿。"""
    x = side * P["ear_x"]
    w, y0, y1 = P["ear_w"], P["ear_y0"], P["ear_y1"]
    cy = (y0 + y1) / 2
    outer = [(x + px, py) for (px, py) in cap_outline(w, y1 - y0, cy, w / 2 * 0.985, 168)]
    hw, hh = P["ear_hole_w"] / 2, P["ear_hole_h"] / 2
    if P["ear_hole_w"] < 1e-6:                      # 无孔：实心棱柱并封盖
        V1, F1 = prism(outer, -P["ear_t"] / 2, P["ear_t"] / 2)
    else:
        V1, F1 = ring_plate(outer, x, P["ear_hole_y"], hw, hh,
                            -P["ear_t"] / 2, P["ear_t"] / 2)
    # 柱础：柱根一圈外扩的过渡肉，落到肩面上（参考件柱根是「鼓脚」不是直切）
    V2, F2 = ear_foot(x, w, y0)
    V1, F1 = orient(V1, F1); V2, F2 = orient(V2, F2)
    P3.add_all(V1, F1, V2, F2)
    return V1, F1


def ccw(pts):
    """把平面多边形统一为逆时针（面积>0），避免封盖法线朝内。"""
    ar = 0.0
    for i in range(len(pts)):
        x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
        ar += x1 * y2 - x2 * y1
    return list(pts) if ar > 0 else list(reversed(pts))


def prism(pts, z0, z1):
    """闭合平面多边形沿 z 拉伸成实心棱柱（侧面 + 两端扇形封盖）。"""
    pts = ccw(pts)
    n = len(pts)
    V = [(x, y, z0) for (x, y) in pts] + [(x, y, z1) for (x, y) in pts]
    F = []
    for i in range(n):
        j = (i + 1) % n
        F.append((i, j, n + j)); F.append((i, n + j, n + i))
    for i in range(1, n - 1):
        F.append((0, i + 1, i))
    for i in range(1, n - 1):
        F.append((n, n + i, n + i + 1))
    return orient(V, F)


def ear_foot(x, w, y0):
    """柱础：柱截面 → 三段渐变外扩 → 压进肩面。
    单级台阶会在斜视里露出一圈硬坎（参考是「长出来」的连续肉），故用 3 环 loft。"""
    wf, tf, hf = P["ear_foot_w"], P["ear_foot_t"], P["ear_foot_h"]
    rings = []
    for t, dy, s in ((0.00, 0.12, 1.00), (0.42, -0.02, 1.10), (0.72, -0.14, 1.24), (1.00, -hf, 1.00)):
        hw = (w / 2) * (1 + (wf / w - 1) * min(1.0, t * 1.15)) * (1 if t < 0.99 else wf / w / (1 + (wf / w - 1)))
        hd = (P["ear_t"] / 2) * (1 + (tf / P["ear_t"] - 1) * min(1.0, t * 1.15))
        # 截面必须与板同形（圆角矩），用椭圆会让柱础在板脚下"缩成一个圆台"——
        # 斜视就读作一块方牌贴在一块圆墩上，正是「方盒插肩」的来源
        ring = [(x + px, y0 + dy, pz) for (px, pz) in plan(hw, hd, blend=0.30)]
        rings.append(ring)
    n = len(rings[0])          # 环点数必须由 plan 决定，写死 28 会让扇面只封一半 → 漏面
    V, F = [], []
    for r in rings:
        o = len(V)
        V.extend(r)
        if o:
            p0 = o - n
            for i in range(n):
                j = (i + 1) % n
                F.append((p0 + i, p0 + j, o + j)); F.append((p0 + i, o + j, o + i))
    top = 0
    for i in range(1, n - 1):
        F.append((top, i + 1, i))
    base = (len(rings) - 1) * n
    for i in range(1, n - 1):
        F.append((base, base + i, base + i + 1))
    return orient(V, F)


def _round_corner(p_prev, p, p_next, r, n=18):
    """(y,z) 平面单个拐角的圆角（二次贝塞尔近似）。"""
    v1 = (p_prev[0] - p[0], p_prev[1] - p[1]); L1 = math.hypot(*v1) or 1.0
    v2 = (p_next[0] - p[0], p_next[1] - p[1]); L2 = math.hypot(*v2) or 1.0
    u1 = (v1[0] / L1, v1[1] / L1); u2 = (v2[0] / L2, v2[1] / L2)
    rr = min(r, L1 * 0.48, L2 * 0.48)
    A = (p[0] + u1[0] * rr, p[1] + u1[1] * rr)
    B = (p[0] + u2[0] * rr, p[1] + u2[1] * rr)
    out = [A]
    for k in range(1, n):
        t = k / n
        out.append(((1 - t) ** 2 * A[0] + 2 * (1 - t) * t * p[0] + t * t * B[0],
                    (1 - t) ** 2 * A[1] + 2 * (1 - t) * t * p[1] + t * t * B[1]))
    out.append(B)
    return out


def bail_curve(n=1000):
    """拱门曲线 ＋ 两端**斜穿耳孔**（v5.2）。
    竖直杆穿不过竖平面里的孔，只会"插进洞里"；真穿过要沿孔轴钻过板厚。
    做法：梁到耳处先移到板前 z=+0.50（板面之外，不撞板），在孔口上方 y=8.10 处
    圆角转向，**斜着**钻过孔（板厚 0.80）到板后 z=-0.86 收口。
    斜穿只有一处圆角、且转角小，比在孔里拐 90° 干净得多；正视能直接读出"穿"。"""
    lx, hy = P["bail_leg_x"], P["bail_head_cy"]
    zb, yb, ya = P["bail_front_z"], P["bail_dip_y0"], P["bail_dip_y1"]
    yc, zt = P["bail_bore_y"], P["bail_tip_z"]
    pts = []
    m = 26
    for i in range(m + 1):
        pts.append((hy + (yb - hy) * i / m, 0.0))
    for i in range(1, 25):
        t = i / 24.0
        pts.append((yb + (ya - yb) * t, zb * (t * t * (3 - 2 * t))))
    m2 = 20
    for i in range(1, m2 + 1):
        pts.append((ya + (yc - ya) * i / m2, zb))
    # v5.13：不再斜切。竖直腿在板前 z=zb 下到孔上，**90° 圆角**弯成水平，
    # 沿 z 从孔里直穿过去（孔沿 x 贯穿但板厚只有 0.76，z 向是全通的），
    # 前后各露一段，端头补半球 —— 这才是「一根圆棒穿过耳洞」。
    yflat = yc - P["bail_tip_drop"]
    for i in range(1, m2 + 1):        # 竖直落到底，不做折弯：穿孔交给横销
        pts.append((ya + (yflat - ya) * i / m2, zb))
    right = [(lx, y, z) for (y, z) in pts]
    head = []
    for i in range(1, 181):
        aa = math.pi * i / 180
        head.append((lx * math.cos(aa), hy + lx * math.sin(aa), 0.0))
    left = [(-x, y, z) for (x, y, z) in reversed(right)]
    allp = list(reversed(right)) + head + left[1:]
    acc = [0.0]
    for i in range(1, len(allp)):
        acc.append(acc[-1] + math.dist(allp[i], allp[i - 1]))
    L = acc[-1]
    out = []
    for i in range(n + 1):
        s_ = L * i / n
        j = min(len(allp) - 2, max(0, int(np.searchsorted(acc, s_)) - 1))
        seg = acc[j + 1] - acc[j]
        t = 0.0 if seg < 1e-9 else (s_ - acc[j]) / seg
        q = tuple(allp[j][k] + (allp[j + 1][k] - allp[j][k]) * t for k in range(3))
        tx = allp[j + 1][0] - allp[j][0]; ty = allp[j + 1][1] - allp[j][1]; tz = allp[j + 1][2] - allp[j][2]
        ln = math.sqrt(tx * tx + ty * ty + tz * tz) or 1.0
        T = (tx / ln, ty / ln, tz / ln)
        nx, ny = T[1], -T[0]
        nl = math.hypot(nx, ny) or 1.0
        out.append((q, T, (nx / nl, ny / nl, 0.0)))
    return out, L


_BAIL = {}


def bail_at(u):
    """按归一化弧长 u∈[0,1] 取 (P,T,N) 与总长。"""
    if "c" not in _BAIL:
        _BAIL["c"] = bail_curve()
    cv, L = _BAIL["c"]
    f = min(1.0, max(0.0, u)) * (len(cv) - 1)
    i = min(len(cv) - 2, int(f)); t = f - i
    (p0, t0, n0), (p1, t1, n1) = cv[i], cv[i + 1]
    lerp = lambda a, b: tuple(a[k] + (b[k] - a[k]) * t for k in range(3))
    P_ = lerp(p0, p1); T_ = lerp(t0, t1); N_ = lerp(n0, n1)
    ln = math.hypot(T_[0], T_[1]) or 1.0
    T_ = (T_[0] / ln, T_[1] / ln, 0.0); N_ = (T_[1], -T_[0], 0.0)
    return P_, T_, N_, L


def build_bail():
    """拱门主杆 + 两端眼环（环套在耳柱上，杆端在环顶收细埋入）。"""
    out = []
    y_join = (P["ear_hole_y"] + P["hook_R"] * P["hook_sq"] * (1.0 + P["hook_rise"])
              - 0.16)
    pts, radii, prev = [], [], None
    n = 220
    L = bail_at(0.0)[3]
    u0 = 0.0
    for i in range(n + 1):
        u = u0 + (1.0 - 2 * u0) * i / n
        Pq = bail_at(u)[0]
        pts.append(Pq)
        ds = 0.0 if prev is None else math.dist(Pq, prev)
        prev = Pq
        s_end = min(ds * i if False else 0, 0)      # 占位，下面按弧长算
    # 端点渐细：按**弧长**（旧版按角度，腿伸直后角度法会失效）
    # 末端（落进横销那一头）收成圆头，接口才不露方切面
    taper_tip = 0.55
    r_tip = 0.16
    radii, prev, acc = [], None, 0.0
    accs = []
    for Pq in pts:
        if prev is not None:
            acc += math.dist(Pq, prev)
        accs.append(acc); prev = Pq
    Lent = accs[-1]
    for k, acc_s in enumerate(accs):
        d = min(1.0, max(0.0, (Lent - acc_s) / taper_tip))
        t = d * d * (3 - 2 * d)
        radii.append(r_tip + (P["bail_r"] - r_tip) * t)
    Vb, Fb = P3.sweep(pts, P["bail_r"], 16, cap=True, radii=radii)
    out.append((Vb, [(a, c, b) for (a, b, c) in Fb]))
    # v5.13：壶耳处改「圆销穿孔」。竖直腿落到孔心高度，接一枚**沿 z 的圆柱销**
    # 横穿耳孔（孔沿 x 贯穿但板厚仅 0.76，z 向是全通的），销前端藏进腿里、
    # 后端穿出板面留一段圆头 —— 侧面能直接读出一根圆棒穿过耳洞。
    yflat = P["bail_bore_y"] - P["bail_tip_drop"]
    zp0, zp1 = P["pin_z0"], P["pin_z1"]
    for sx in (-1, 1):
        ax = sx * P["bail_leg_x"]
        npin = 14
        path = [(ax, yflat, zp0 + (zp1 - zp0) * i / npin) for i in range(npin + 1)]
        Vp, Fp = P3.sweep(path, P["pin_r"], 18, cap=True)
        out.append((Vp, Fp))
        Vs, Fs = P3.sphere(P["pin_r"] * 0.999, (ax, yflat, zp1), 20, 12)   # 只留穿出那端
        out.append((Vs, Fs))
    for sx in (-1, 1) if P.get("hook_r", 0) > 1e-6 else ():
        ax = sx * P["ear_x"]
        yr = P["ear_hole_y"]
        V0, F0 = P3.torus(P["hook_R"], P["hook_r"], 44, 14, (ax, yr, 0.0), "xy")
        k_c = P["hook_cusp"]; m_r = P["hook_rise"]
        V1 = []
        for v in V0:
            u = (v[1] - yr) / (P["hook_R"] * P["hook_sq"])
            w = max(0.0, u) ** P["hook_cusp_pow"]
            V1.append((ax + (v[0] - ax) * (1.0 - k_c * w),
                       yr + (v[1] - yr) * (1.0 + m_r * w), v[2]))
        out.append((V1, F0))
    V = []; F = []
    for v, f in out:
        P3.add_all(V, F, v, f)
    return V, F


def build_rope():
    """扁平辫绳：沿拱门曲线缠绕（同一条 bail_at 曲线，绳必贴杆）。"""
    half_s = P["rope_len"] / 2.0
    _, _, _, L = bail_at(0.0)
    half = half_s / L
    turns = P["rope_len"] / P["rope_pitch"]
    n = max(8, int(turns * 24))
    a0, b0 = P["rope_a"], P["rope_b"]
    Rc, Rend = P["rope_R"], P["rope_Rend"]
    rf, k = P["rope_ramp"], P["rope_k"]
    edge = P["rope_taper"] / turns
    SEG = 16
    V = []
    for i in range(n + 1):
        t = i / n
        u = 0.5 - half + 2 * half * t
        uu = t - (k / (2 * math.pi)) * math.sin(2 * math.pi * t)
        phi = 2 * math.pi * turns * uu
        s1 = min(1.0, max(0.0, min(t, 1.0 - t) / rf))
        s1 = s1 * s1 * (3 - 2 * s1)
        rc = Rend + (Rc - Rend) * s1
        d = min(t, 1.0 - t) / edge
        d = 0.0 if d <= 0 else (1.0 if d >= 1 else d * d * (3 - 2 * d))
        kk = 0.82 + 0.18 * d
        ca, cb = a0 * kk, b0 * kk
        cu = 0.5 - half + 2 * half * uu
        cen, T, N, _ = bail_at(cu)
        cph, sph = math.cos(phi), math.sin(phi)
        e_r = (N[0] * cph, N[1] * cph, sph)
        e_t = (N[0] * sph, N[1] * sph, -cph)
        e_a = (e_t[1] * e_r[2] - e_t[2] * e_r[1],
               e_t[2] * e_r[0] - e_t[0] * e_r[2],
               e_t[0] * e_r[1] - e_t[1] * e_r[0])
        for j in range(SEG):
            ang = 2 * math.pi * j / SEG
            oa, orr = math.cos(ang) * ca, math.sin(ang) * cb
            V.append((cen[0] + (rc + orr) * e_r[0] + oa * e_a[0],
                      cen[1] + (rc + orr) * e_r[1] + oa * e_a[1],
                      cen[2] + (rc + orr) * e_r[2] + oa * e_a[2]))
    V = np.array(V, float)
    F = []
    for i in range(n):
        for j in range(SEG):
            a = i * SEG + j; b = i * SEG + (j + 1) % SEG
            c = (i + 1) * SEG + (j + 1) % SEG; dd = (i + 1) * SEG + j
            F.append((a, b, c)); F.append((a, c, dd))
    c0 = len(V); p0 = bail_at(0.5 - half)[0]
    V = np.vstack([V, [p0]])
    c1 = len(V); p1 = bail_at(0.5 + half)[0]
    V = np.vstack([V, [p1]])
    F = np.array(F, int)
    for j in range(SEG):
        F = np.vstack([F, [(c0, (j + 1) % SEG, j)]])
        F = np.vstack([F, [(c1, n * SEG + j, n * SEG + (j + 1) % SEG)]])
    V, F = orient(V, F)
    return [tuple(float(x) for x in q) for q in np.asarray(V)], [tuple(int(x) for x in q) for q in np.asarray(F)]


def build_collar():
    """两端绳箍：绕梁杆一圈的扁环，位置沿拱门曲线取（贴绳头）。"""
    _, _, _, L = bail_at(0.0)
    half = P["rope_len"] / 2.0 / L
    Cr, cr, cw = P["collar_R"], P["collar_r"], P["collar_w"]
    SEG, TSEG = 40, 14
    Vout, Fout = [], []
    for sgn in (-1, 1):
        cen, T, N, _ = bail_at(0.5 + sgn * (P["rope_len"] / 2.0 + 0.55 * cw) / L)
        o = len(Vout)
        V = []
        for j in range(SEG):
            ph = 2 * math.pi * j / SEG
            cph, sph = math.cos(ph), math.sin(ph)
            e_r = (N[0] * cph, N[1] * cph, sph)
            for k in range(TSEG):
                ps = 2 * math.pi * k / TSEG
                rr = Cr + cr * math.cos(ps)
                ax = 0.5 * cw * math.sin(ps)
                V.append((cen[0] + rr * e_r[0] + ax * T[0],
                          cen[1] + rr * e_r[1] + ax * T[1],
                          cen[2] + rr * e_r[2]))
        Vout.extend(V)
        for j in range(SEG):
            for k in range(TSEG):
                a = o + j * TSEG + k
                b = o + j * TSEG + (k + 1) % TSEG
                c = o + ((j + 1) % SEG) * TSEG + (k + 1) % TSEG
                d = o + ((j + 1) % SEG) * TSEG + k
                Fout.append((a, b, c)); Fout.append((a, c, d))
    V, F = orient(Vout, Fout)
    return [tuple(float(x) for x in q) for q in np.asarray(V)], [tuple(int(x) for x in q) for q in np.asarray(F)]


def rot_x(v, ang):
    c, s = math.cos(ang), math.sin(ang)
    return (v[0], v[1] * c - v[2] * s, v[1] * s + v[2] * c)


def rot_z(v, ang, c=(0, 0, 0)):
    x, y, z = v[0] - c[0], v[1] - c[1], v[2] - c[2]
    ca, sa = math.cos(ang), math.sin(ang)
    return (c[0] + x * ca - y * sa, c[1] + x * sa + y * ca, c[2] + z)


def body_x_at(y):
    """该高度处 +X 面的 x 坐标（直壁段与屋面段同一式子）。
    壶嘴根部要贴着它长，而不是贴在一个平面壁上 —— 这是「融合」的关键。"""
    a0, ae = P["a_base"], P["a_belly"]
    if y <= P["y_eave"]:
        t = min(1.0, max(0.0, y / P["y_eave"]))
        return a0 + (ae - a0) * (t ** 0.62)
    t = min(1.0, (y - P["y_eave"]) / (P["y_platform"] - P["y_eave"]))
    return ae + (P["a_platform"] - ae) * t


def body_a_at(y):
    """该高度处平面半宽 a（直壁段与屋面段同一式子）。"""
    a0, ae = P["a_base"], P["a_belly"]
    if y <= P["y_eave"]:
        t = min(1.0, max(0.0, y / P["y_eave"]))
        return a0 + (ae - a0) * (t ** 0.62)
    t = min(1.0, (y - P["y_eave"]) / (P["y_platform"] - P["y_eave"]))
    return ae + (P["a_platform"] - ae) * t


def body_x_at_z(y, z):
    """给定 (y, z) 求壁面的 |x|。**必须带 z** —— 平面是圆角矩，
    |z| 超出直边段后 x 会往里收。旧版只用 body_x_at(y)，根环在四角处就跑到壁外，
    背后看是贴在壁上的一片薄片（240°/300° 那个「薄片」的真身就是壶嘴本身）。"""
    a = body_a_at(y)
    b = a * P["ratio_dz"]
    Rr = P["fillet"] * a / 5.0
    zz = abs(z)
    if zz <= max(0.0, b - Rr):
        return a
    d = min(zz - (b - Rr), Rr)
    return a - Rr + math.sqrt(max(0.0, Rr * Rr - d * d))


def build_spout():
    """壶流：四边形直纹放样（root 方环在 +X 壁面内埋 0.03 → 端口斜切方环，母线严格直线）。
    依据：docs/02c_直纹壶嘴彻底复刻报告（上缘 dx/dy=+0.796、下缘 −0.806，皆为直线；
    端口是斜切方口，非圆管）+ wanyou-lingzhu 壶型DNA spout_type=wedge_faceted_taper。
    """
    tip_x, tip_y = P["sp_tip_x"], P["sp_tip_y"]
    wall_x = P["W"] / 2
    root_x = wall_x - 0.030                      # 内埋 0.03，交界处天然连续
    # 根心固定、尖端单独定高：两者解耦，才能"只降嘴尖、不动嘴根"
    root_y = P["sp_root_y"]
    ang = math.atan2(tip_y - root_y, tip_x - wall_x)
    hy, hz = P["sp_root_hy"], P["sp_root_hz"]        # 根**椭圆**：竖 2.00 / 深 1.48（p=2.0 真椭圆，不是方环）
    py, pz = P["sp_port_py"], P["sp_port_pz"]      # 端口椭圆
    ang_p = math.radians(P["sp_port"])
    px_, py_ = -math.sin(ang_p), math.cos(ang_p)

    def root_ring(scale=1.0, out=0.0, deep=False):
        """椭圆根环，逐点落到壁面。out>0 时离壁外张 —— 形成「椭圆喇叭」的裙脚。"""
        pts = []
        for (dy, dz) in P3.rounded_sq_ring(hy * scale, hz * scale, 44, P["sp_root_p"]):
            if deep:                       # 埋深环：缩到 0.42 压进体内，出壁是一段肉
                y2, z2 = root_y + dy * 0.42, dz * 0.42
                pts.append((body_x_at_z(y2, z2) - 0.62, y2, z2))
            else:
                yy, zz = root_y + dy, dz
                pts.append((body_x_at_z(yy, zz) - P["sp_embed"] + out, yy, zz))
        return pts

    A1 = root_ring()                        # 椭圆根环：贴壁
    # 融接带外缘：只比根环大 2%、离壁 0.040。v5.10 曾用 1.12/0.100（沿用 v5.5 的口径），
    # 但根宽从 2.29 收到 2.00 之后，那 12% 的放大在根部形成一圈**硬箍**（像套了个环又伸出锥），
    # 与参考的平顺过渡不符。鼓出量改由主放样的缓动给，不再靠这一环撑。
    A0 = root_ring(deep=True)               # 埋深环（体内）
    A1b = root_ring(1.10, out=0.000)
    B = [(tip_x + px_ * y + P["sp_pull"], tip_y + py_ * y, z)
         for (y, z) in P3.rounded_sq_ring(py, pz, 44, P["sp_port_p"])]
    # 三段：埋深短管 → 椭圆喇叭裙（贴壁→离壁外张）→ 主体锥 → 端口
    V, F, rings = P3.ruled_loft(A1b, B, 22, ease_first=0.10, ease_pow=1.0)
    Vd, Fd, _ = P3.ruled_loft(A1, A1b, 4, ease_first=0.0, ease_pow=1.0)
    Vc, Fc, _ = P3.ruled_loft(A0, A1, 8, ease_first=0.0, ease_pow=1.0)
    P3.add_all(V, F, Vd, Fd)
    P3.add_all(V, F, Vc, Fc)
    # 端口：双层圆角方口 —— 外唇沿抬起 → 斜口面 → 喉口内收 → 流道下潜 → 腔底
    nrm = (py_, -px_)                      # 口面外法线（朝上-右）
    def ring(scale, off):
        return [((tip_x + px_ * y + P["sp_pull"]) + nrm[0] * off, (tip_y + py_ * y) + nrm[1] * off, z)
                for (y, z) in P3.rounded_sq_ring(py * scale, pz * scale, 44, P["sp_port_p"])]
    # 参考的端口是「平切面 + 大半径倒圆」：外缘不倒薄唇、孔也小，所以看着是厚口不是刀口。
    # 旧版 1.160 薄唇 + 0.720 大孔，唇宽 0.44 而只抬 0.01 —— 一张纸片，正视必然成刀。
    B2 = ring(1.000, 0.000)             # 端口外缘：与扇面同尺寸，不外扩（不留唇边）
    B2b = ring(0.910, 0.036)            # 倒圆第一环
    B2c = ring(0.780, 0.098)            # 倒圆第二环（口面外沿）
    B3 = ring(0.745, 0.104)             # 口面（平，微退，避免与外沿共面）
    b2 = len(V)
    for pt in B2: V.append(pt)
    r2 = list(range(b2, b2 + 44))
    P3.quad_strip(V, F, rings[-1], r2)                     # 端口外壁 → 外缘
    b2b = len(V)
    for pt in B2b: V.append(pt)
    r2b = list(range(b2b, b2b + 44))
    P3.quad_strip(V, F, r2, r2b)                           # 倒圆 ①
    b2c = len(V)
    for pt in B2c: V.append(pt)
    r2c = list(range(b2c, b2c + 44))
    P3.quad_strip(V, F, r2b, r2c)                          # 倒圆 ②
    b3 = len(V)
    for pt in B3: V.append(pt)
    r3 = list(range(b3, b3 + 44))
    P3.quad_strip(V, F, r2c, r3)                           # 口面（平切面，窄环）
    # 流道：喉口 → 下潜 → 收口腔底
    D = ring(0.400, -0.58)
    b4 = len(V)
    for pt in D: V.append(pt)
    r4 = list(range(b4, b4 + 44))
    P3.quad_strip(V, F, r3, r4)
    c2 = len(V)
    V.append((tip_x + px_ * 0 + 0.02 + nrm[0] * -0.52, tip_y + nrm[1] * -0.52, 0.0))
    P3.fan(V, F, r4, c2, flip=False)
    return V, F


def stele(cx, cy, w, h, t=0.0, n_arc=18):
    """碑形轮廓（圆顶方底），向内偏移 t。参数化固定，便于多环缝合。"""
    r = w / 2 - t
    yb = cy - h / 2 + t
    yt = cy + h / 2 - (w / 2)
    pts = [(cx + r, yb), (cx + r, yt)]
    for i in range(1, n_arc + 1):                 # 半圆顶：0° → 180°
        a = math.pi * i / n_arc
        pts.append((cx + r * math.cos(a), yt + r * math.sin(a)))
    pts.append((cx - r, yb))
    return pts


def build_seal():
    """印面：**碑形实心面板**（圆顶方底）浅凸一圈倒角。
    参考是碑形阴刻边框 + 「般若自在燒」一列竖排；无 CSG 刻不出阴文，
    故几何只做面板本体，铭文与边框线由页面的 canvas 贴片落（OBJ 里无字，已在文档记明）。"""
    z0 = P["W"] * P["ratio_dz"] / 2           # +z 是正视机位看得见的那一面（原先放在 -z，正视看不到）
    cx, cy, w, h = P["seal_x"], P["seal_y"], P["seal_w"], P["seal_h"]
    A = stele(cx, cy, w, h, 0.000)
    B = stele(cx, cy, w, h, 0.030)
    n = len(A)
    V = [(x, y, z0 + 0.006) for (x, y) in A] + [(x, y, z0 + 0.020) for (x, y) in B]
    F = []
    for i in range(n):
        j = (i + 1) % n
        F.append((i, j, n + j)); F.append((i, n + j, n + i))
    c = len(V)
    V.append((cx, cy, z0 + 0.020))
    for i in range(n):
        j = (i + 1) % n
        F.append((n + i, n + j, c))
    return orient(V, F)


def build_vents(bodyV):
    """出气孔（v5.14）：六枚**凸起的亮铆钉** → 肩面上**贴面的暗孔**。
    走过的两条弯路（都否）：
      ① 沉孔漏斗：屋面是穹面，法向与表面高度都只能近似，偏十几度就有一侧翘出尖刺；
      ② 压入暗球：几何上不突出，但侧看仍是个"黑球"，读不成孔。
    定版用**局部顶点云拟合真法向**：在孔位附近取身筒 60 个顶点做 SVD，最小方差方向
    即局部法向、质心即局部表面；再沿法向贴一枚厚 0.008 的暗色薄盘。
    正看是暗圆、侧看是一条几乎不可见的细线，几何轮廓上绝不凸起。"""
    out = []
    BV = np.array(bodyV, dtype=float)
    for sx in (-1, 1):
        for az, dy in ((23.0, 0.26), (38.0, 0.44), (53.0, 0.22)):
            y = P["y_eave"] + 0.30 + dy
            a = body_x_at(y)
            b = a * P["ratio_dz"]
            pts = rrect(a, b, P["fillet"] * a / 5.0, n=240)
            th = math.radians(az)
            px, pz = min(pts, key=lambda q: abs(math.atan2(q[1], q[0]) - th))
            base = np.array([sx * px * 0.994, y, pz * 0.994])
            d2 = ((BV - base) ** 2).sum(1)
            idx = np.argsort(d2)[:60]
            Q = BV[idx]
            c = Q.mean(0)
            _, _, vt = np.linalg.svd(Q - c)
            n = vt[2]
            if float(n @ (base - c)) < 0:
                n = -n
            vr = P["vent_r"]
            # 盘面高度取邻域顶点在法向上的 95 分位 —— 用质心会被表面对齐进实体里，看不见
            h = float(np.percentile((Q - c) @ n, 95))
            face = c + n * h
            p0 = face + n * 0.003
            p1 = face - n * 0.013
            V, F = P3.sweep([tuple(p0), tuple(p1)], vr, 26, cap=True,
                            radii=[vr, vr * 0.98])
            out.append((V, F))
    return out


def build():
    groups = []
    groups.append(("足", *build_foot(), "#c9c0b2"))
    groups.append(("身筒", *build_body(), "#cdc4b6"))
    groups.append(("盖", *build_lid(), "#d6cec1"))
    groups.append(("口", *build_mouth(), "#7d7362"))
    for i, (V, F) in enumerate(build_neck_knob()):
        groups.append(("钮" if i else "颈", V, F, "#d2cabd"))
    for sx in (-1, 1):
        groups.append(("耳", *build_ear(sx), "#c8bfb0"))
    groups.append(("梁", *build_bail(), "#c2b8a8"))
    groups.append(("绳", *build_rope(), "#8a7358"))
    groups.append(("绳箍", *build_collar(), "#7d6748"))
    groups.append(("流", *build_spout(), "#cdc4b6"))
    groups.append(("印", *build_seal(), "#b6ab98"))
    for V, F in build_vents(groups[1][1]):
        groups.append(("气孔", V, F, "#4c453b"))
    return [(n, *orient(v, f), c) for (n, v, f, c) in groups]


def geo_of(groups):
    """26 项 landmark 中可由模型自算的部分（其余取参数表）"""
    g = {}
    g["体宽"] = P["W"]
    g["体高_肩线"] = P["y_eave"]
    g["体高_平台"] = P["y_platform"]
    g["总高_含梁"] = P["bail_cy"] + P["bail_R"] + P["bail_r"]
    g["平台宽"] = 2 * P["a_platform"]
    g["盖宽"] = 2 * P["lid_r"]
    g["球钮φ"] = 2 * P["knob_r"]
    g["球钮心高"] = P["y_knob_c"]
    g["印宽"] = P["seal_w"]
    g["印高"] = P["seal_h"]
    g["流轴角"] = P["sp_ang"]
    g["流口φ"] = 2 * P["sp_mouth_r"]
    g["流孔φ"] = 2 * P["sp_bore_r"]
    g["流根φ_垂直轴"] = 2 * P["sp_root_r"]
    dx = P["sp_tip_x"] - P["W"] / 2
    g["流露长"] = dx / math.cos(math.radians(P["sp_ang"]))
    g["流壁上落脚"] = g["流露长"]
    g["平面宽"] = P["W"]
    g["平面深"] = P["D"]
    g["印心x"] = P["seal_x"]
    g["印心高"] = P["seal_y"]
    g["耳心x"] = P["ear_x"]
    g["耳顶高"] = P["ear_y1"]
    g["耳宽"] = P["ear_w"]
    g["平面深宽比"] = P["ratio_dz"]
    g["梁弧R"] = P["bail_R"]
    g["梁弧心高"] = P["bail_cy"]
    g["梁顶点高"] = g["总高_含梁"] - P["bail_r"]
    g["梁端点x"] = P["ear_x"] - 0.18
    g["梁弧心x"] = P["bail_cx"]
    g["绳段长"] = P["rope_len"]
    g["绳带外径"] = 2 * (P["rope_R"] + P["rope_b"])
    g["绳径"] = 2 * P["rope_a"]
    g["流尖x"] = P["sp_tip_x"]
    g["流尖高"] = P["sp_tip_y"]
    return g


def write_obj(groups, path):
    V, F = [], []
    for (name, v, f, col) in groups:
        o = len(V)
        V.extend(v)
        F.extend((a + o, b + o, c + o) for a, b, c in f)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("# 般若自在燒壺 · 提梁方圓版 · vector-replica-kit\n")
        fh.write("# units: U (body width = 10) · +y up · -z front\n")
        for p in V:
            fh.write("v %.6f %.6f %.6f\n" % p)
        for (a, b, c) in F:
            fh.write("f %d %d %d\n" % (a + 1, b + 1, c + 1))
    return len(V), len(F)


def ray_ao(idx_pts, groups, Pv, N, nsamp=40, rmax=3.2):
    """对指定顶点做半球射线遮蔽（真遮挡，不是局部曲率）。

    KD-tree 的邻居式遮蔽只在"贴得很近"时有效；口腔深 0.55U、底心离壁近 2U，
    靠邻居永远算不出"底下是黑的"。所以对「口」这一件单独跑射线：
    每顶点在法线半球内发 nsamp 条射线，命中任一面即记遮蔽，权重按最近命中距离衰减。
    """
    tris = []
    for (n, v, f, c) in groups:
        if n in ("盖", "钮", "颈"):
            continue          # 盖是可摘件，遮蔽基准里不能有它，否则腔永远是黑的
        for (a, b, cc) in f:
            tris.append((v[a], v[b], v[cc]))
    T = np.asarray(tris, dtype=float)
    e1 = T[:, 1] - T[:, 0]
    e2 = T[:, 2] - T[:, 0]
    pv = np.cross(e1, e2)
    out = np.ones(len(idx_pts))
    # 半球方向（Fibonacci）
    dirs = []
    ga = np.pi * (3.0 - np.sqrt(5.0))
    for k in range(nsamp):
        z = 1.0 - (k + 0.5) / nsamp          # 只取上半球
        rr = np.sqrt(max(0.0, 1.0 - z * z))
        th = ga * k
        dirs.append((rr * np.cos(th), z, rr * np.sin(th)))
    dirs = np.asarray(dirs)
    for m, i in enumerate(idx_pts):
        p = Pv[i]
        nrm = N[i]
        # 该点若法线朝下（内腔底面朝上，法线向上）这里不需要额外处理
        a = np.array([1.0, 0.0, 0.0])
        if abs(nrm @ a) > 0.9:
            a = np.array([0.0, 0.0, 1.0])
        t1 = np.cross(nrm, a); t1 /= np.linalg.norm(t1)
        t2 = np.cross(nrm, t1)
        D = dirs[:, 0:1] * t1 + dirs[:, 1:2] * nrm + dirs[:, 2:3] * t2
        occ = 0.0
        for d in D:
            h = np.cross(d, e2)
            det = np.einsum("ij,ij->i", e1, h)
            ok = np.abs(det) > 1e-9
            if not ok.any():
                continue
            inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
            s0 = p - T[:, 0]
            u = np.einsum("ij,ij->i", s0, h) * inv
            q = np.cross(s0, e1)
            vv = (q @ d) * inv
            t = np.einsum("ij,ij->i", e2, q) * inv
            hit = ok & (u >= 0) & (u <= 1) & (vv >= 0) & (u + vv <= 1) & (t > 1e-4) & (t < rmax)
            if hit.any():
                tt = t[hit].min()
                occ += 1.0 - 0.55 * (tt / rmax)      # 近的挡得更狠
        out[m] = max(0.20, 1.0 - 0.95 * occ / nsamp)
    return out


def compute_ao_all(groups, r=0.22, gain=1.00, lo=0.28):
    """全器一次算 AO（跨组），再按组切回。

    为什么不用「按组曲率」：组与组之间的遮蔽（嘴根贴壁、耳根压肩、盖压在台面上）
    是本件最需要的那部分暗，按组独立算一律看不到。
    做法：合并全部顶点建 KD-tree，在半径 r 内找邻点，凡落在自身法线半球内的都算遮蔽，
    权重 = (1 − dist/r) · cos。gain 控制浓度（口径靠它调，不影响几何）。

    「口」组另叠一条深度衰减：腔底是平底，遮蔽给不出"平但很深"的暗。
    """
    from scipy.spatial import cKDTree
    Pv = []
    off = []
    for (n, v, f, c) in groups:
        off.append(len(Pv))
        Pv.extend(v)
    Pv = np.asarray(Pv, dtype=float)
    N = np.zeros_like(Pv)
    for gi, (n, v, f, c) in enumerate(groups):
        o = off[gi]
        for (a, b, cc) in f:
            pa, pb, pc = Pv[o + a], Pv[o + b], Pv[o + cc]
            cr = np.cross(pb - pa, pc - pa)
            N[o + a] += cr; N[o + b] += cr; N[o + cc] += cr
    ln = np.linalg.norm(N, axis=1)
    ln[ln < 1e-12] = 1.0
    N = N / ln[:, None]
    # 固定 k 近邻，不是固定半径。
    # 半径法有个结构性毛病：顶点密的地方（`plan(blend→1)` 化圆处、绳圈、耳孔内壁）邻点上百，
    # 稀的地方只有几个，同一个 r 在两种地方统计量完全不可比 —— 表现出来就是屋面一片低频云斑、
    # 嘴根忽然跳白。kNN 的邻居数恒定，密度差被消掉，这是那一版云斑的真正源头。
    tree = cKDTree(Pv)
    K = 14
    dist, idx = tree.query(Pv, k=K + 1)
    # 尺度用**全局**中位第 K 近邻距离，不是每个点自己的。
    # 用各自的 dmax 时，稀疏处（铆钉、印面边）dmax 被放得很大，遮蔽权重衰减得极慢，
    # 于是小件周围糊出一圈大暗晕 —— 台面那些"污点"就是这么来的。
    dmax = float(np.percentile(dist[:, K], 92)) * 1.05
    ao = np.ones(len(Pv))
    for i in range(len(Pv)):
        dd = dist[i, 1:]
        ids = idx[i, 1:]
        m = dd > 1e-6
        if not m.any():
            continue
        dd, ids = dd[m], ids[m]
        u = (Pv[ids] - Pv[i]) / dd[:, None]
        cosv = u @ N[i]
        h = cosv > 0.12
        if not h.any():
            continue
        w = np.clip(1.0 - dd[h] / dmax, 0.0, None) * cosv[h]
        # 软饱和：密集处不会一路压到黑，稀疏处也不会忽然跳白
        ao[i] = min(1.0, max(lo, 1.0 - gain * (1.0 - math.exp(-float(w.sum()) / 2.7))))
    # 邻接平滑一次：AO 是逐顶点的、面是逐面着色的，高对比会在三角面内插出斑块
    adj = [[] for _ in range(len(Pv))]
    for gi, (n, v, f, c) in enumerate(groups):
        o = off[gi]
        for (a, b, cc) in f:
            adj[o + a].append(o + b); adj[o + b].append(o + a)
            adj[o + b].append(o + cc); adj[o + cc].append(o + b)
            adj[o + cc].append(o + a); adj[o + a].append(o + cc)
    for _ in range(2):                       # 两次邻接平滑：顶点色是按面插值的，陡边会显斑
        sm = ao.copy()
        for i in range(len(Pv)):
            if adj[i]:
                sm[i] = 0.55 * ao[i] + 0.45 * float(np.mean(ao[adj[i]]))
        ao = sm
    yp = P["y_platform"]
    out = []
    for gi, (n, v, f, c) in enumerate(groups):
        a = ao[off[gi]: off[gi] + len(v)].copy()
        if n == "口":                       # 口腔：射线遮蔽 + 深度衰减双管
            ii = np.arange(off[gi], off[gi] + len(v))
            ck = os.path.join(HERE, "ao_cache_%s.json" % n)
            key = hashlib.md5(np.asarray(v, dtype=float).tobytes()).hexdigest()[:16] + "_%d" % len(v)
            if os.path.exists(ck):
                cc = json.load(open(ck, encoding="utf-8"))
                if cc.get("key") == key:
                    rr = np.asarray(cc["rr"], dtype=float)
                else:
                    rr = None
            else:
                rr = None
            if rr is None:
                rr = ray_ao(ii, groups, Pv, N)
                json.dump({"key": key, "rr": [round(float(x), 4) for x in rr]},
                          open(ck, "w", encoding="utf-8"))
            ys = Pv[ii, 1]
            t = np.clip((ys - (yp - 2.44)) / 2.50, 0.0, 1.0)
            a = a * (0.34 + 0.66 * t ** 1.5)      # 射线遮蔽在凹壁上会把口腔糊成死黑，弃用；只留深度渐变
        out.append([round(float(x), 3) for x in a])
    return out


def main():
    groups = build()
    AOS = compute_ao_all(groups)
    data = {
        "case": "bore",
        "title": "般若自在燒壺 · 提梁方圓版",
        "unit": "U = 体宽/10",
        "params": P,
        "groups": [{"name": n, "color": c, "V": v, "F": f, "AO": ao}
                   for (n, v, f, c), ao in zip(groups, AOS)],
        "geo": geo_of(groups),
    }
    out = os.path.join(HERE, "bore_model.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False)
    nv, nf = write_obj(groups, os.path.join(HERE, "bore.obj"))
    print("groups=%d  V=%d  F=%d  -> %s" % (len(groups), nv, nf, out))
    for (n, v, f, c) in groups:
        print("  %-4s V=%5d F=%5d" % (n, len(v), len(f)))


if __name__ == "__main__":
    main()