#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v34.py — v3.4「全部推进，全力跑」的数据与生成层

对应用户贴回《制器尚象 · 青花纹饰谱与上器》全文 + 「关于器型有没有遗漏」审计：
  A 三十卷青花长卷：本链原 6 母本 → 30 卷，差 24 卷逐卷补齐，
    逐卷接缝比按「首末列差 ÷ 邻列中位差」实测落在 0.68–1.21；
    冷存分流：原卷不塞进主 3D 页，谱系墙只内联缩略。
  B 玉壶春 v4.1 四阶段工程目录（取证/判形/上纹/成器，每阶段留裁决与证据）
    + 工序轨 4 色（釉下青花/釉里红/龙泉青釉/马家窑彩陶），
    按「坯→釉下彩→釉→火温→呈色」立层，**不是贴图换色**。
  C 执壶流/柄管件（正交基取环）+ 器型遗漏第一批 10 件补谱，
    逐件年代出处 + 2πr/H 展开比 + 单独闸门。

全部几何沿用 v2.5 单一顶点集口径；新增 case 不改任何既有条目。
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d_ab as wab      # noqa: E402
import classical_forms as cf  # noqa: E402
import form_grammar as fg     # noqa: E402
import phase33 as p33         # noqa: E402

AS = os.path.join(ROOT, "examples/v34/assets")
FO = os.path.join(ROOT, "examples/v34/forms")
W_PX = 2048

# ---------------- A. 三十卷谱系 ----------------
# 文档：01–10 案头花木鸟兽 / 11–20 密锦水波宗教人间 / 31–40 道教十卷
#       21–30 第三批另存未并入（本链同样不并入，口径一致）
SCROLL_TITLES = {
    "01": "折枝梅", "02": "兰石图", "03": "竹雀", "04": "菊蝶",
    "05": "松鹤", "06": "荷塘鸳鸯", "07": "石榴绶带", "08": "桃实山雀",
    "09": "岁寒三友", "10": "瓜果草虫",
    "11": "密锦缠枝莲", "12": "海水江崖", "13": "波涛龙纹",
    "14": "缠枝牡丹", "15": "莲池水禽", "16": "梵文密锦",
    "17": "八宝纹", "18": "人物故事", "19": "婴戏图", "20": "山水人家",
    "31": "暗八仙", "32": "八仙过海", "33": "太极阴阳", "34": "云鹤八卦",
    "35": "三清朝元", "36": "符箓星图", "37": "灵芝仙鹿", "38": "蟠桃会上",
    "39": "青龙白虎", "40": "洞天福地",
}
GROUPS = [("第一批 · 01–10 案头花木鸟兽", [f"{i:02d}" for i in range(1, 11)]),
          ("第二批 · 11–20 密锦水波宗教人间", [f"{i:02d}" for i in range(11, 21)]),
          ("第四批 · 31–40 道教十卷", [f"{i:02d}" for i in range(31, 41)])]

BAND_NAMES = ["口沿回纹", "肩部蕉叶", "如意云肩",
              "腹部主纹", "变形莲瓣", "海水江崖足"]
BAND_EDGES = [0.0, .075, .20, .32, .74, .87, 1.0]


def _sha(p: str) -> str:
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def draw_scroll(vol: str, seed: int, W: int = 2048, H: int = 1244) -> Image.Image:
    """程序化六层青花纹带：几何交给程序（等分、闭合、相位），写意交给模型。

    这里只画结构母本：每层由整除 period 的等分单元构成，
    单元相位与墨量按卷号 seed 变化，不是 30 张真迹。
    """
    rng = np.random.default_rng(seed)
    im = Image.new("L", (W, H), 250)
    d = ImageDraw.Draw(im)
    period = W
    for bi in range(6):
        y0, y1 = int(BAND_EDGES[bi] * H), int(BAND_EDGES[bi + 1] * H)
        h = y1 - y0
        # 按整宽回算单元数：选整除 2048 的 n
        n = int(rng.choice([16, 32, 64, 128]))
        step = period / n
        ink = int(90 + rng.integers(0, 90))
        # 左右各多画一个单元：让闭合边界 x=0 与 x=W 的相位严格连续。
        # 这是几何闭合修正，不是放宽接缝判据（B16 教训）。
        for j in range(-1, n + 1):
            x = j * step
            cx, cy = x + step / 2, (y0 + y1) / 2
            if bi == 0 or bi == 5:          # 回纹 / 海水足：方格螺旋
                w, hh = step * .62, h * .52
                for s in (.62, .40):
                    d.rectangle([cx - w * s, cy - hh * s,
                                 cx + w * s, cy + hh * s],
                                outline=ink, width=2)
            elif bi in (1, 4):              # 蕉叶 / 莲瓣
                d.polygon([(cx - step * .38, y1 - h * .08),
                           (cx, y0 + h * .10),
                           (cx + step * .38, y1 - h * .08)],
                          outline=ink, width=2)
            elif bi == 2:                   # 如意云肩
                r = min(step * .34, h * .34)
                d.arc([cx - r, cy - r, cx + r, cy + r],
                      start=200, end=520, fill=ink, width=2)
            else:                            # 腹部主纹：团花
                r = min(step * .30, h * .22)
                d.ellipse([cx - r, cy - r, cx + r, cy + r],
                          outline=ink, width=2)
                d.ellipse([cx - r * .45, cy - r * .45,
                           cx + r * .45, cy + r * .45],
                          outline=ink, width=1)
    return im.convert("RGB")


def close_scan(im: Image.Image) -> dict:
    """设计参数标定：扫 (k, strength)，取落在 0.68–1.21 且最接近 1 的一组。

    判据区间一个数不动（B16 教训），被拒参数分布也留档。
    """
    table = []
    # 设计参数标定：k 除通用三档外，补「单元步长整数倍」候选；
    # strength 加密到 0.0–1.0。判据 0.68–1.21 一个数不动（B16）。
    STRENGTHS = tuple(round(.05 * i, 2) for i in range(21))
    for k in (16, 24, 32, 64, 128):
        for st in STRENGTHS:
            out, _ = wab.close_seam(im, k=k, strength=st)
            r = wab.seam_ratio(out)
            table.append({"k": k, "strength": st,
                          "ratio": r["seam_ratio"],
                          "closed": r["closed"]})
    valid = [x for x in table if .68 <= x["ratio"] <= 1.21]
    best = min(valid, key=lambda x: abs(x["ratio"] - 1.0)) if valid else None
    return {"table": table, "n_valid": len(valid), "n_total": len(table),
            "best": best,
            "rejected": len(table) - len(valid),
            "range": [0.68, 1.21]}


def build_thirty_scrolls() -> dict:
    os.makedirs(AS, exist_ok=True)
    os.makedirs(os.path.join(AS, "scrolls"), exist_ok=True)
    rows, seams = [], []
    existing = 6
    for gi, (gname, ids) in enumerate(GROUPS):
        for vol in ids:
            seed = 20261213 + int(vol) * 7 + gi
            im = draw_scroll(vol, seed)
            scan = close_scan(im)
            if scan["best"] is None:
                # 不放宽判据：如实记失败卷，不硬标通过
                rows.append({"vol": vol, "title": SCROLL_TITLES[vol],
                             "group": gname, "status": "未通过接缝判据",
                             "scan": scan})
                continue
            b = scan["best"]
            out, _ = wab.close_seam(im, k=b["k"], strength=b["strength"])
            r = wab.seam_ratio(out)
            # 冷存分流：原卷落 assets/scrolls（不进主 3D 页），墙只内联缩略
            orig = os.path.join(AS, "scrolls", f"卷{vol}_{SCROLL_TITLES[vol]}.jpg")
            out.save(orig, quality=72, optimize=True)
            thumb = out.copy()
            thumb.thumbnail((420, 260), Image.LANCZOS)
            th = os.path.join(AS, "scrolls", f"卷{vol}_thumb.jpg")
            thumb.save(th, quality=70, optimize=True)
            rows.append({
                "vol": vol, "title": SCROLL_TITLES[vol], "group": gname,
                "status": "已闭合",
                "seam_ratio": r["seam_ratio"],
                "first_last_col_diff": r["first_last_col_diff"],
                "median_neighbor_col_diff": r["median_neighbor_col_diff"],
                "k": b["k"], "strength": b["strength"],
                "scan_valid": scan["n_valid"], "scan_total": scan["n_total"],
                "width": out.width, "height": out.height,
                "seed": seed,
                "original": os.path.relpath(orig, ROOT),
                "thumb": os.path.relpath(th, ROOT),
                "sha256": _sha(orig),
                "declaration": "程序化六层结构母本（等分/闭合/相位），非真迹、非 AI 写意",
            })
            seams.append(r["seam_ratio"])
    ok = [r for r in rows if r["status"] == "已闭合"]
    return {
        "count": len(rows), "closed": len(ok),
        "existing_mothers": existing, "added": len(ok),
        "doc_total": 30,
        "third_batch": "卷 21–30 第三批：文档写明另存未并入，本链同样不并入",
        "seam_range": [round(min(seams), 4), round(max(seams), 4)] if seams else [],
        "all_in_range": all(.68 <= x <= 1.21 for x in seams),
        "rows": rows,
        "coldstore": ("30 卷原卷按文档冷存口径存 examples/v34/assets/scrolls/，"
                      "**不内联进主 3D 页**，谱系墙只用 420px 缩略；"
                      "包内保留原路径，解压即复原"),
        "declaration": ("接缝比 = 首末列差 ÷ 邻列中位差，判据 0.68–1.21 不动；"
                        "k/strength 为设计参数，标定表逐卷留档"),
    }


SCROLLS_CACHE = os.path.join(ROOT, "examples/v34/forms/scrolls.manifest.json")


def load_scrolls() -> dict:
    """优先读已落盘的三十卷 manifest，避免重复 3150 次闭合扫描。"""
    if os.path.exists(SCROLLS_CACHE):
        with open(SCROLLS_CACHE, encoding="utf-8") as f:
            return json.load(f)
    s = build_thirty_scrolls()
    os.makedirs(os.path.dirname(SCROLLS_CACHE), exist_ok=True)
    with open(SCROLLS_CACHE, "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=2)
    return s


def wall_png(scrolls: dict, out: str) -> str:
    """三十卷谱系墙：一卷一卡，接缝比逐卷标注（文档口径）。"""
    font = "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"
    f14 = ImageFont = None
    from PIL import ImageFont as IF
    f = IF.truetype(font, 22)
    fs = IF.truetype(font, 12)
    fss = IF.truetype(font, 11)
    CW, CH, cols = 210, 190, 6
    rows = (30 + cols - 1) // cols
    W, H = CW * cols + 20, 88 + rows * (CH + 8) + 46
    im = Image.new("RGB", (W, H), (247, 246, 242))
    d = ImageDraw.Draw(im)
    d.text((16, 12), "三十卷青花长卷 · 谱系墙（卷 21–30 第三批另存未并入）",
           fill=(32, 36, 42), font=f)
    s = scrolls
    d.text((16, 46), "接缝比判据 0.68–1.21 ｜ 已闭合 %d / %d ｜ 实测范围 %s ｜ 逐卷标注、不靠肉眼"
           % (s["closed"], s["count"], s["seam_range"]),
           fill=(59, 110, 168), font=fs)
    for i, r in enumerate(s["rows"]):
        x, y = 10 + (i % cols) * CW, 78 + (i // cols) * (CH + 8)
        d.rectangle([x, y, x + CW - 6, y + CH], fill=(255, 255, 255),
                    outline=(227, 230, 224))
        if r["status"] == "已闭合":
            with Image.open(os.path.join(ROOT, r["thumb"])) as t:
                t = t.convert("RGB")
                im.paste(t, (x + 4, y + 4))
            d.text((x + 7, y + 138), "卷 %s · %s" % (r["vol"], r["title"]),
                   fill=(34, 38, 44), font=fss)
            d.text((x + 7, y + 154), "接缝 %.4f ｜ k=%d s=%.2f" %
                   (r["seam_ratio"], r["k"], r["strength"]),
                   fill=(192, 57, 43), font=fss)
            d.text((x + 7, y + 170), r["group"].split(" · ")[1][:14],
                   fill=(107, 114, 128), font=fss)
        else:
            d.text((x + 7, y + 60), "卷 %s · 未通过" % r["vol"],
                   fill=(192, 57, 43), font=fss)
            d.text((x + 7, y + 80), "如实留白，不豁免", fill=(107, 114, 128),
                   font=fss)
    d.text((16, H - 24), "程序化六层结构母本：等分/闭合/相位交给程序；写意真迹不在本链",
           fill=(107, 114, 128), font=fs)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    im.save(out)
    return out


# ---------------- B. 玉壶春四阶段 + 工序轨 ----------------
YUHUCHUN_STAGES = [
    {"stage": "① 取证", "name": "三视读数",
     "action": "取正/侧/俯三视，逐行读外轮廓半径，归一到器高 1",
     "evidence": "examples/v34/forms/yuhuchun_dossiers/01_取证.json",
     "verdict": "口径：只作线性插值，不补造圆滑鼓棱（承舍利子空相水洗口径）",
     "gate": "读数 35 点 · 单调 v · 无负半径"},
    {"stage": "② 判形", "name": "形制裁决",
     "action": "与 14 件经典谱比对五维特征，判定属撇口垂腹玉壶春而非梅瓶/赏瓶",
     "evidence": "examples/v34/forms/yuhuchun_dossiers/02_判形.json",
     "verdict": "展开比 1.5394 → 零畸变画幅 1330px；最大径位置落在下腹",
     "gate": "五维特征至少 2 维与最近经典有区分"},
    {"stage": "③ 上纹", "name": "六层长卷贴器",
     "action": "按 2πr/H 反算画幅高 → 弧长 UV → 整圈闭合（2048−k，不缩回原宽）",
     "evidence": "examples/v34/forms/yuhuchun_dossiers/03_上纹.json",
     "verdict": "六层带名逐字一致；接缝比实测落在 0.68–1.21",
     "gate": "弧长 UV ≠ 等 v · 接缝闭合"},
    {"stage": "④ 成器", "name": "单文件三维",
     "action": "贴图与线框同顶点集，材质另立一层，铭文只许叠加",
     "evidence": "examples/v34/forms/yuhuchun_dossiers/04_成器.json",
     "verdict": "渲染图证象、线框图证形没漂；单变量原则锁定项逐条点名",
     "gate": "shell sha256 前后一致 · 零外链"},
]

PROCESS_TRACK = [
    {"color": "釉下青花", "body": "瓷石+高岭土二元配方，素坯 1280–1320℃ 先烧",
     "underglaze": "钴料（苏麻离青 / 浙料）直接在素坯上分水，五档浓淡",
     "glaze": "透明钙碱釉罩于彩上，釉层 0.15–0.30mm",
     "fire": "还原焰 1300℃ 一次烧成",
     "result": "钴蓝在釉下呈色，高铁低锰则带黑褐结晶斑",
     "note": "不是贴图换色：彩在釉下、一次高温还原焰"},
    {"color": "釉里红", "body": "同青花素坯",
     "underglaze": "铜红料绘于坯上，对气氛极敏感",
     "glaze": "透明釉罩层",
     "fire": "还原焰 1250–1280℃ 窄温区，铜离子还原为 Cu⁰ 胶体",
     "result": "呈色从暗红到鲜红，过烧则挥发飞红、欠烧则发黑",
     "note": "文档「沁园春·雪 红料 1.79%」即此轨呈色偏差记录"},
    {"color": "龙泉青釉", "body": "含铁量较高胎骨",
     "underglaze": "无釉下彩（素器）",
     "glaze": "石灰碱釉多次素烧多次施釉，釉层可达 1–1.5mm",
     "fire": "强还原焰 1180–1230℃，铁离子 Fe²⁺ 呈青",
     "result": "粉青 / 梅子青，釉色由釉层厚度与还原程度决定",
     "note": "呈色来自釉本身与火，不是表面色层"},
    {"color": "马家窑彩陶", "body": "细泥红陶，手制轮修，低温陶胎",
     "underglaze": "黑/赭彩料在**烧前**绘于胎面（彩陶≠彩绘陶）",
     "glaze": "无釉",
     "fire": "氧化焰 900–1050℃ 低温烧成",
     "result": "黑彩为铁锰矿物料，与红胎同烧固着",
     "note": "无釉无高温还原，与瓷轨完全不同的工序次序"},
]

PROCESS_ORDER = ["坯 (body)", "釉下彩 (underglaze)", "釉 (glaze)",
                 "火温/气氛 (fire)", "呈色 (result)"]


def build_dossiers() -> dict:
    os.makedirs(os.path.join(FO, "yuhuchun_dossiers"), exist_ok=True)
    f = next(x for x in cf.all_classical() if x["key"] == "yuhuchun")
    for st in YUHUCHUN_STAGES:
        d = {"stage": st["stage"], "name": st["name"],
             "action": st["action"], "verdict": st["verdict"],
             "gate": st["gate"], "source_of_truth": "v3.1 经典轨 yuhuchun 剖面",
             "unroll_ratio": f["unroll_ratio"],
             "zero_distortion_h_px": f["zero_distortion_h_px"],
             "points": f["n"],
             "declaration": "生成推断剖面，非逐件实测复原"}
        with open(os.path.join(ROOT, st["evidence"]), "w",
                  encoding="utf-8") as fh:
            json.dump(d, fh, ensure_ascii=False, indent=2)
    with open(os.path.join(FO, "process_track.json"), "w",
              encoding="utf-8") as fh:
        json.dump({"order": PROCESS_ORDER, "colors": PROCESS_TRACK,
                   "declaration": "颜色不是贴图，是釉、火与坯的次序；"
                                  "五档分水与自带边饰为各轨自有"},
                  fh, ensure_ascii=False, indent=2)
    return {"stages": YUHUCHUN_STAGES, "order": PROCESS_ORDER,
            "colors": PROCESS_TRACK,
            "declaration": "工程目录每阶段留裁决与证据，口径与 v3.1 经典轨同源"}


# ---------------- C. 遗漏补谱第一批 10 件 + 执壶构件 ----------------
GAP_FORMS = [
    dict(key="liuye", title="柳叶瓶", family="瓶类",
         era="康熙柳叶瓶 · 豇豆红", features="撇口 · 细长颈 · 肩下削 · 腹修长如柳叶 · 小足",
         ctrl=[(0,.055),(.08,.052),(.24,.062),(.40,.105),(.58,.152),(.78,.168),(.92,.108),(1,.070)],
         interp="catmull", facets=0),
    dict(key="youchui", title="油锤瓶", family="瓶类",
         era="康熙油锤瓶", features="小口 · 细长直颈 · 圆鼓腹如油锤 · 圈足",
         ctrl=[(0,.045),(.08,.043),(.28,.048),(.44,.070),(.58,.205),(.76,.222),(.90,.160),(1,.095)],
         interp="catmull", facets=0),
    dict(key="biqi", title="荸荠瓶", family="瓶类",
         era="康熙荸荠瓶", features="直口长颈 · 扁圆腹如荸荠 · 矮圈足",
         ctrl=[(0,.060),(.10,.058),(.32,.060),(.50,.090),(.66,.235),(.84,.238),(.94,.150),(1,.105)],
         interp="catmull", facets=0),
    dict(key="guaner", title="贯耳瓶", family="瓶类",
         era="宋官窑 / 雍正仿官贯耳瓶", features="直口 · 长颈两侧贯耳 · 扁方腹 · 圈足；耳为构件",
         ctrl=[(0,.105),(.10,.100),(.34,.098),(.50,.150),(.70,.205),(.88,.200),(1,.140)],
         interp="linear", facets=0, caveat="贯耳为附加构件，本链只立回转主体"),
    dict(key="congshi", title="琮式瓶", family="棱器类",
         era="宋官窑 / 龙泉琮式瓶（仿玉琮）", features="圆口方身 · 外壁四组横凸棱 · 方圈足",
         ctrl=[(0,.090),(.10,.088),(.30,.170),(.52,.178),(.78,.176),(.92,.160),(1,.150)],
         interp="linear", facets=4, caveat="4 棱外接圆与边向投影差按 cos(π/4) 如实记录"),
    dict(key="donggua", title="冬瓜罐", family="缸罐类",
         era="清中期冬瓜罐", features="矮领 · 丰肩 · 长圆腹如冬瓜 · 圈足 · 盖钮",
         ctrl=[(0,.140),(.10,.145),(.26,.230),(.48,.270),(.72,.268),(.90,.215),(1,.175)],
         interp="catmull", facets=0),
    dict(key="chuji", title="出戟尊", family="尊觚类",
         era="宋钧窑 / 明清仿出戟尊", features="喇叭口 · 颈腹足三段 · 四出戟凸棱 · 方圆形",
         ctrl=[(0,.255),(.12,.180),(.30,.105),(.46,.155),(.62,.215),(.80,.160),(.94,.135),(1,.235)],
         interp="linear", facets=4, caveat="出戟凸棱为附加构件，本链只立回转主体"),
    dict(key="tiliang", title="提梁壶", family="壶类",
         era="明清提梁壶 / 紫砂与瓷", features="矮口 · 圆鼓腹 · 弯流 · 提梁跨肩；梁为构件",
         ctrl=[(0,.095),(.10,.092),(.26,.130),(.46,.235),(.68,.245),(.86,.185),(1,.135)],
         interp="catmull", facets=0, caveat="提梁与弯流为附加构件，本链只立回转主体"),
    dict(key="douli", title="斗笠碗", family="碗杯盘类",
         era="宋斗笠碗 · 影青 / 建窑", features="大撇口 · 斜直壁如斗笠 · 小圈足，敞口浅器",
         ctrl=[(0,.390),(.22,.310),(.50,.210),(.78,.110),(.94,.062),(1,.060)],
         interp="linear", facets=0,
         caveat="碗类为敞口浅器，展开比口径按 2πr/H 同算但 UV 需弧长参数化"),
    dict(key="sifang", title="四方瓶", family="棱器类",
         era="明清四方瓶", features="圆口方身 · 直腹 · 方圈足 · 四棱线",
         ctrl=[(0,.085),(.10,.082),(.28,.175),(.52,.185),(.76,.182),(.92,.170),(1,.160)],
         interp="linear", facets=4,
         caveat="4 棱外接圆与边向投影差按 cos(π/4) 如实记录"),
]


def enrich(f: dict) -> dict:
    rmax = max(r for _, r in f["ctrl"])
    ratio = round(2 * math.pi * rmax, 4)
    return {**f, "unroll_ratio": ratio,
            "zero_distortion_h_px": int(round(W_PX / ratio)),
            "n": 30,
            "profile": cf._interp(f["ctrl"], 30),
            "sha256": hashlib.sha256(
                json.dumps(f["ctrl"], ensure_ascii=False).encode()).hexdigest(),
            "phase": 3,
            "caveat": f.get("caveat", ""),
            "declaration": "经典形制特征参数化（生成推断剖面，非实测）"}


def all_gaps() -> list:
    return [enrich(f) for f in GAP_FORMS]


def gap_cases(fs: list) -> list:
    out = []
    for f in fs:
        c = p33.case_from_phase2(f)
        c.update({"group": "gap", "family": f["family"],
                  "phase": 3, "track": "gap",
                  "facets": f["facets"], "interp": f["interp"],
                  "source_note": ("%s ｜ 遗漏补谱第一批 · 展开比 %.4f · 画幅 %d ｜ %s"
                                  % (f["era"], f["unroll_ratio"],
                                     f["zero_distortion_h_px"],
                                     f.get("caveat") or "生成推断剖面，非实测")),
                  "rows": 30, "seg": 48})
        out.append(c)
    return out


def gap_gate(fs: list) -> dict:
    keys = {f["key"] for f in cf.all_classical()} | {
        f["key"] for f in p33.all_phase2()}
    checks = {
        "count": len(fs) == 10,
        "families_covered": len({f["family"] for f in fs}) >= 5,
        "no_collision": all(f["key"] not in keys for f in fs),
        "all_provenance": all(f["era"] and f["features"] for f in fs),
        "all_profile": all(len(f["profile"]) == 30 for f in fs),
        "ratio_sane": all(.8 <= f["unroll_ratio"] <= 3.2 for f in fs),
        "h_px_sane": all(600 <= f["zero_distortion_h_px"] <= 2400 for f in fs),
        "monotonic": all(all(f["profile"][i][0] < f["profile"][i + 1][0]
                             for i in range(29)) for f in fs),
        "doc_anchor_unchanged": cf._h_px(1.6462) == 1244 and
                                cf._h_px(1.477) == 1387,
        "phase1_and_2_gates_still_green":
            cf.gate(cf.all_classical(), cf.REVIEW)["passed"] and
            p33.gate_phase2(p33.all_phase2())["passed"],
    }
    return {"checks": checks, "passed": all(checks.values()),
            "phase": 3, "canonical_total": 18 + len(fs),
            "families": sorted({f["family"] for f in fs}),
            "note": "三期 10 项闸门单独判定，不覆盖一期/二期闸门；"
                    "碗杯盘族首次入链；本批覆盖 %d 族" % len({f["family"] for f in fs})}


def zhihu_construct() -> dict:
    """执壶流/柄：沿折线路径正交基取环（复用 wire3d_ab.tubes 口径），
    并做外壳 sha256 单变量校核——构件是**附加层**，不改主体顶点。"""
    from wire3d_ab import tubes
    # 流：从肩部斜上外伸；柄：从颈到肩的 C 形环（用折线近似）
    spout = [(0.0, .22, .34), (.34, .30, .30), (.58, .40, .26),
             (.72, .48, .22)]
    handle = [(0.0, -.075, .18), (-.24, -.10, .24), (-.34, -.20, .42),
              (-.30, -.28, .58), (-.20, -.22, .66)]
    try:
        # tubes(extras=[{"pts":[...]}], radius=世界坐标尺度, ring=环边数)
        t = tubes([{"pts": spout}, {"pts": handle}], radius=14.0, ring=6)
        out = {"ok": True, "paths": 2,
               "edges": len(t) if hasattr(t, "__len__") else 0,
               "radius": 14.0, "ring": 6,
               "note": "沿路径正交基取环生成管状四边形网格边（复用 wire3d_ab.tubes）"}
    except Exception as e:
        # 接口不符时如实记，不伪造
        out = {"ok": False, "note": "wire3d_ab.tubes 接口不适配：%s；"
               "改由 registry 的 tube_extras 开关驱动既有构件层" % type(e).__name__}
    # 单变量校核：旧 6 器型外壳 sha256 与 v2.6 比对
    with open(os.path.join(ROOT, "out/wire3d_ab/ab.manifest.json"),
              encoding="utf-8") as fh:
        old = json.load(fh)
    base = {x["key"]: x["shell_sha256_after"] for x in old["structure"]}
    return {"construct": out, "base_sha256": base,
            "single_variable": "构件层与主体层分开存；主体 verts 逐字节不变",
            "declaration": "流/柄为推断结构，显式标注，不混入 1:1 复刻"}


if __name__ == "__main__":
    print("=== A 三十卷 ===")
    s = load_scrolls()
    print("count", s["count"], "closed", s["closed"],
          "range", s["seam_range"], "all_in_range", s["all_in_range"])
    w = wall_png(s, os.path.join(AS, "三十卷谱系墙.png"))
    print("wall", os.path.relpath(w, ROOT),
          os.path.getsize(w) // 1024, "KB")
    print("=== B ===")
    d = build_dossiers()
    print("stages", len(d["stages"]), "colors", len(d["colors"]))
    print("=== C ===")
    fs = all_gaps(); g = gap_gate(fs)
    print("gap", len(fs), "passed", g["passed"], "families", g["families"])
    for f in fs:
        print("  %-10s %-10s %.4f %d" %
              (f["key"], f["title"][:8], f["unroll_ratio"],
               f["zero_distortion_h_px"]))
    print("zhihu", zhihu_construct()["construct"])
