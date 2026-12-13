# -*- coding: utf-8 -*-
"""回转体网格：车削 + 正 n 棱车削 + OBJ 导出。

从引擎轨 `src/adapt.py` / `adapt_v13.py` / `facet_proto.py` 三份同名实现里提出来的，
运算一句未改（步长、绕序、法线归一化都照抄），只是把 `Y_TOP / HM / SEG` 三个
模块全局改成显式参数，于是三轨可以共用一份而不再各自维护。

两个口径要记住，改任何一处都会让实测数字对不上：

1. **绕序反向**：每个三角形后两个顶点交换。壳是 cullFace(FRONT) 描边的，
   绕序不反会把壳的正面剔掉，整只瓶只剩描边色（V13 修过的 bug）。
2. **正 n 棱用「面恒定法线 + 弧长补偿」**：顶点半径乘 `cos(half)/cos(φ−k·sector)`，
   让弦面外接圆过棱线；法线取面法线而非顶点法线，否则棱会被抹圆。
"""
import math


def bulge_r(f, r, bulge):
    """观感档腹段微鼓：平滑 bump，端点不动。"""
    if not bulge:
        return r
    t = max(0.0, 1.0 - abs(f - 0.52) / 0.36)
    return r * (1.0 + bulge * (t * t * (3 - 2 * t)))


def R_at(prof, y):
    """剖面在高度 y 处的半径（线性插值，两端钳位）。prof 的 y 自口至足递减。"""
    if y >= prof[0][0]:
        return prof[0][1]
    if y <= prof[-1][0]:
        return prof[-1][1]
    for a, b in zip(prof, prof[1:]):
        lo, hi = min(a[0], b[0]), max(a[0], b[0])
        if lo <= y <= hi:
            return a[1] + (b[1] - a[1]) * ((y - a[0]) / (b[0] - a[0]))
    return 1.0


def _profile(fs, rh, y_top, hm, bulge):
    return [(y_top - f * hm, bulge_r(f, float(rh[i]), bulge) * hm)
            for i, f in enumerate(fs)]


def _arc_table(prof):
    cum = [0.0]
    for a, b in zip(prof, prof[1:]):
        cum.append(cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    return cum, (cum[-1] or 1.0)


def revolution(fs, rh, segs, y_top, hm, bulge=0.0):
    """圆器车削。返回 (info, prof)。"""
    prof = _profile(fs, rh, y_top, hm, bulge)
    cum, tot = _arc_table(prof)
    pos, nrm, uv, part = [], [], [], []
    for j, (a, b) in enumerate(zip(prof, prof[1:])):
        v0, v1 = cum[j] / tot, cum[j + 1] / tot
        for i in range(segs):
            t0, t1 = 2 * math.pi * i / segs, 2 * math.pi * (i + 1) / segs
            u0, u1 = i / segs, (i + 1) / segs

            def P(t, y):
                rr = R_at(prof, y)
                return (rr * math.sin(t), y, rr * math.cos(t))

            p00, p10 = P(t0, a[0]), P(t1, a[0])
            p11, p01 = P(t1, b[0]), P(t0, b[0])
            for px, pu in [(p00, (u0, v0)), (p11, (u1, v1)), (p10, (u1, v0)),
                           (p00, (u0, v0)), (p01, (u0, v1)), (p11, (u1, v1))]:
                n = [px[0], 0.45, px[2]]
                L = math.sqrt(sum(x * x for x in n)) or 1.0
                pos.extend(px)
                nrm.extend([x / L for x in n])
                uv.extend(pu)
                part.append(0)
    return (dict(pos=pos, nrm=nrm, uv=uv, part=part,
                 verts=len(pos) // 3, faces=len(pos) // 9), prof)


def faceted(fs, rh, n, segs, y_top, hm, bulge=0.0):
    """正 n 棱车削：面恒定法线 + 弧长补偿。返回 (info, prof)。"""
    prof = _profile(fs, rh, y_top, hm, bulge)
    cum, tot = _arc_table(prof)
    sector, half = 2 * math.pi / n, math.pi / n
    segf = segs if segs % n == 0 else n * (segs // n + 1)
    pos, nrm, uv, part = [], [], [], []
    for j, (a, b) in enumerate(zip(prof, prof[1:])):
        v0, v1 = cum[j] / tot, cum[j + 1] / tot
        for i in range(segf):
            t0, t1 = 2 * math.pi * i / segf, 2 * math.pi * (i + 1) / segf
            tm = (t0 + t1) * 0.5
            k = int(math.floor((tm + half) / sector))
            nx, nz = math.sin(k * sector), math.cos(k * sector)
            LL = math.sqrt(nx * nx + 0.2025 + nz * nz)
            NN = [nx / LL, 0.45 / LL, nz / LL]

            def P(t, y):
                ph = t - k * sector
                rr = R_at(prof, y) * math.cos(half) / max(math.cos(ph), 1e-6)
                return (rr * math.sin(t), y, rr * math.cos(t))

            def U(t):
                return ((k % n) + (t - k * sector + half) / sector) / n

            p00, p10 = P(t0, a[0]), P(t1, a[0])
            p11, p01 = P(t1, b[0]), P(t0, b[0])
            u0, u1 = U(t0), U(t1)
            for px, pu in [(p00, (u0, v0)), (p11, (u1, v1)), (p10, (u1, v0)),
                           (p00, (u0, v0)), (p01, (u0, v1)), (p11, (u1, v1))]:
                pos.extend(px)
                nrm.extend(NN)
                uv.extend(pu)
                part.append(0)
    return (dict(pos=pos, nrm=nrm, uv=uv, part=part,
                 verts=len(pos) // 3, faces=len(pos) // 9, n=n, seg=segf), prof)


def write_obj(M, path, name):
    """导出 OBJ（顶点 / 法线 / UV 三段，五位小数）。"""
    L = ['# 适配器实测 lathe · ' + name, 'o ' + name]
    for i in range(0, len(M['pos']), 3):
        L.append('v %.5f %.5f %.5f' % tuple(M['pos'][i:i + 3]))
    for i in range(0, len(M['nrm']), 3):
        L.append('vn %.4f %.4f %.4f' % tuple(M['nrm'][i:i + 3]))
    for i in range(0, len(M['uv']), 2):
        L.append('vt %.5f %.5f' % tuple(M['uv'][i:i + 2]))
    open(path, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    return path


def bbox(M):
    xs, ys, zs = M['pos'][0::3], M['pos'][1::3], M['pos'][2::3]
    return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))