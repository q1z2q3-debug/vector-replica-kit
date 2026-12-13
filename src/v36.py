#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v36.py — v3.6「全部跑」：把上一轮遗漏审计里**剩余的器型**全部补谱。

上一轮交付了 53 器型七组（v3.5），审计里点名的第一批 10 件
已由 v3.4 落地。本轮按同一口径补**第二批 24 件 / 7 族**：
  瓶类 5 / 缸罐类 4 / 尊觚类 1 / 壶类 3 / 碗杯盘类 6 /
  棱器类 1 / 杂器类 4（共 7 族）—— 碗杯盘族从「只有斗笠碗」补成整整一族。

硬口径（延续 B25/B26）：
  · 逐件年代出处 + 形制特征 + 2πr/H 展开比 + 零畸变画幅
  · 四期闸门**单独判定**，不覆盖一/二/三期任何历史闸门
  · 附加构件（耳、系、盖钮、流、提梁）只立回转主体，如实标待做
  · 碗杯盘类展开比按同式计算，但 UV 弧长口径差如实写进 caveat
  · 棱器外接圆与边向投影差按 cos(π/n) 记录，不伪造统一
  · 非器型项（V13 四档棱线独立大页 / 一型六相第六相）只登记缺口，
    不算进器型数、不假称已做
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import classical_forms as cf   # noqa: E402
import phase33 as p33          # noqa: E402
import v34                    # noqa: E402

W_PX = 2048

# 命名口径：key 不与一期/二期/三期任何件冲突（由闸门硬检）
FORMS = [
    # ---- 瓶类 5 ----
    dict(key="zhuiba", title="锥把瓶", family="瓶类",
         era="康熙锥把瓶 · 豇豆红", facets=0, interp="catmull",
         features="细长锥把颈 · 小口 · 圆鼓扁腹 · 矮圈足，颈长近器高一半",
         ctrl=[(0, .050), (.12, .046), (.34, .052), (.46, .078),
               (.60, .175), (.74, .215), (.88, .170), (.96, .095), (1, .092)]),
    dict(key="zhichui", title="纸槌瓶", family="瓶类",
         era="宋汝窑 / 明清仿纸槌瓶", facets=0, interp="linear",
         features="盘口短直颈 · 折肩 · 直筒腹微收 · 平底，形如纸槌",
         ctrl=[(0, .118), (.06, .082), (.16, .076), (.22, .165),
               (.34, .200), (.60, .198), (.80, .188), (.94, .180), (1, .178)],
         caveat="盘口为口沿外翻，本链按直口近似，如实记录"),
    dict(key="denglong", title="灯笼瓶", family="瓶类",
         era="乾隆灯笼瓶", facets=0, interp="catmull",
         features="短颈 · 圆肩 · 筒状鼓腹如灯笼 · 圈足，腹高占器身大半",
         ctrl=[(0, .082), (.10, .078), (.20, .100), (.30, .200),
               (.50, .230), (.70, .228), (.86, .190), (.95, .108), (1, .105)]),
    dict(key="taibai", title="太白尊 / 莱菔尊", family="瓶类",
         era="康熙太白尊 · 豇豆红文房具", facets=0, interp="catmull",
         features="小口短颈 · 半球形宽肩 · 腹下急收 · 平底，矮圆如莱菔",
         ctrl=[(0, .065), (.10, .062), (.20, .092), (.32, .225),
               (.48, .265), (.66, .250), (.82, .190), (.94, .128), (1, .125)],
         caveat="太白尊为矮器，展开比口径仍按 2πr/H 同算"),
    dict(key="pankou", title="盘口瓶", family="瓶类",
         era="六朝青瓷 / 唐盘口瓶", facets=0, interp="catmull",
         features="大盘口 · 长束颈 · 丰肩 · 鼓腹下收 · 平底",
         ctrl=[(0, .185), (.08, .098), (.20, .076), (.36, .092),
               (.50, .210), (.66, .230), (.82, .182), (.94, .108), (1, .105)],
         caveat="盘口按口沿外撇半径近似，非独立盘口构件"),
    # ---- 缸罐类 4 ----
    dict(key="xigua", title="西瓜罐", family="缸罐类",
         era="清中期西瓜罐", facets=0, interp="catmull",
         features="小口 · 圆鼓腹近球 · 矮圈足，盖钮为附加构件",
         ctrl=[(0, .085), (.10, .092), (.22, .150), (.38, .245),
               (.54, .275), (.72, .255), (.86, .190), (.95, .118), (1, .115)],
         caveat="盖钮为附加构件，本链只立回转主体"),
    dict(key="zhouguan", title="粥罐", family="缸罐类",
         era="清中期粥罐", facets=0, interp="linear",
         features="直口 · 短颈 · 筒腹近等径 · 圈足，矮阔",
         ctrl=[(0, .185), (.10, .180), (.22, .196), (.40, .210),
               (.60, .212), (.78, .205), (.90, .180), (.96, .150), (1, .148)],
         caveat="双耳为附加构件，本链只立回转主体"),
    dict(key="sixi", title="四系罐", family="缸罐类",
         era="六朝至唐四系罐", facets=0, interp="catmull",
         features="直口 · 丰肩 · 鼓腹 · 平底，肩部四系为附加构件",
         ctrl=[(0, .105), (.10, .100), (.24, .150), (.38, .230),
               (.56, .245), (.74, .210), (.88, .150), (.96, .115), (1, .112)],
         caveat="四系为附加构件，本链只立回转主体"),
    dict(key="gaiguan", title="盖罐", family="缸罐类",
         era="明宣德 / 清盖罐", facets=0, interp="catmull",
         features="直口 · 丰肩 · 鼓腹下收 · 圈足，宝珠顶盖为附加构件",
         ctrl=[(0, .100), (.10, .098), (.22, .155), (.38, .225),
               (.56, .238), (.74, .205), (.88, .150), (.95, .112), (1, .110)],
         caveat="宝珠顶盖为附加构件，本链只立回转主体"),
    # ---- 尊觚类 1 ----
    dict(key="lianzuo", title="觚形连座器", family="尊觚类",
         era="明清觚形连座供器", facets=0, interp="catmull",
         features="大喇叭口 · 长细颈 · 中鼓腹 · 高台座外撇，口足皆张",
         ctrl=[(0, .270), (.14, .175), (.30, .072), (.44, .098),
               (.58, .190), (.72, .205), (.84, .140), (.94, .205), (1, .250)],
         caveat="连座按连续剖面近似，座与觚的分段台面未另立环线"),
    # ---- 壶类 3 ----
    dict(key="sengmao", title="僧帽壶", family="壶类",
         era="明宣德 / 紫砂僧帽壶", facets=0, interp="catmull",
         features="僧帽口沿 · 短颈 · 鼓腹 · 圈足，流与曲柄为附加构件",
         ctrl=[(0, .135), (.10, .110), (.22, .092), (.36, .165),
               (.54, .220), (.72, .215), (.86, .170), (.95, .112), (1, .110)],
         caveat="僧帽口阶、流、柄均为附加构件，本链只立回转主体"),
    dict(key="jitou", title="鸡头壶", family="壶类",
         era="六朝越窑鸡头壶", facets=0, interp="catmull",
         features="盘口 · 细颈 · 圆鼓腹 · 平底，鸡头流与圆柄为附加构件",
         ctrl=[(0, .145), (.10, .082), (.24, .075), (.38, .150),
               (.54, .215), (.70, .220), (.86, .180), (.95, .120), (1, .118)],
         caveat="鸡头流与圆柄为附加构件，本链只立回转主体"),
    dict(key="tuohu", title="唾壶", family="壶类",
         era="六朝至宋唾壶 / 渣斗近亲", facets=0, interp="catmull",
         features="大撇口 · 极短束颈 · 扁圆腹 · 矮圈足，矮阔",
         ctrl=[(0, .270), (.12, .185), (.24, .088), (.36, .140),
               (.52, .245), (.70, .250), (.86, .195), (.95, .125), (1, .120)],
         caveat="与渣斗形近，按器高归一后独立成件，不合并"),
    # ---- 碗杯盘类 6（本轮把这一族补成整族）----
    dict(key="gaozu", title="高足杯", family="碗杯盘类",
         era="元明高足杯 / 马上杯", facets=0, interp="catmull",
         features="撇口深腹 · 腹下骤收 · 细高足外撇，足长近器高四成",
         ctrl=[(0, .310), (.14, .255), (.30, .175), (.44, .118),
               (.56, .078), (.72, .062), (.86, .072), (.95, .145), (1, .160)],
         caveat="敞口浅器：展开比按 2πr/H 同算，UV 需弧长参数化"),
    dict(key="yashou", title="压手杯", family="碗杯盘类",
         era="明永乐压手杯", facets=0, interp="catmull",
         features="撇口 · 深弧腹 · 矮圈足，口沿厚而重心稳",
         ctrl=[(0, .330), (.14, .280), (.30, .215), (.46, .165),
               (.62, .135), (.78, .120), (.90, .108), (.97, .100), (1, .098)],
         caveat="敞口浅器：展开比按 2πr/H 同算，UV 需弧长参数化"),
    dict(key="jigang", title="鸡缸杯", family="碗杯盘类",
         era="明成化鸡缸杯", facets=0, interp="linear",
         features="敞口 · 浅斜直壁 · 卧足，矮阔近坦口",
         ctrl=[(0, .340), (.14, .310), (.30, .265), (.46, .225),
               (.62, .190), (.78, .160), (.90, .145), (.97, .138), (1, .135)],
         caveat="敞口浅器：展开比按 2πr/H 同算，UV 需弧长参数化"),
    dict(key="zhantuo", title="盏托", family="碗杯盘类",
         era="宋影青 / 建窑盏托", facets=0, interp="linear",
         features="浅盘托面外张 · 中心承圈微凸 · 矮圈足，极扁",
         ctrl=[(0, .360), (.14, .345), (.30, .320), (.46, .275),
               (.62, .220), (.78, .165), (.90, .125), (.97, .112), (1, .110)],
         caveat="中心承圈未另立环线；极扁器展开比偏大，如实记录"),
    dict(key="dunshi", title="墩式碗", family="碗杯盘类",
         era="明墩式碗", facets=0, interp="catmull",
         features="直口 · 深直壁近筒 · 下腹圆收 · 矮圈足",
         ctrl=[(0, .290), (.14, .288), (.30, .280), (.46, .268),
               (.62, .240), (.78, .190), (.90, .135), (.97, .110), (1, .108)],
         caveat="敞口深器：展开比按 2πr/H 同算"),
    dict(key="dapan", title="大盘", family="碗杯盘类",
         era="元明青花大盘", facets=0, interp="linear",
         features="折沿大口 · 浅弧壁 · 矮圈足，径高比极大",
         ctrl=[(0, .395), (.14, .375), (.30, .340), (.46, .295),
               (.62, .240), (.78, .180), (.90, .130), (.97, .118), (1, .115)],
         caveat="折沿按连续斜壁近似；极扁器展开比最大，如实记录不裁掉"),
    # ---- 棱器类 1 ----
    dict(key="shierleng", title="十二棱瓶", family="棱器类",
         era="明清十二棱瓶", facets=12, interp="catmull",
         features="直口 · 丰肩 · 鼓腹下收 · 十二棱环向分面",
         ctrl=[(0, .082), (.10, .080), (.22, .150), (.36, .215),
               (.54, .228), (.72, .205), (.86, .155), (.95, .105), (1, .102)],
         caveat="12 棱外接圆与边向投影差按 cos(π/12) 如实记录"),
    # ---- 杂器类 4 ----
    dict(key="geshi", title="鬲式炉", family="杂器类",
         era="宋龙泉鬲式炉", facets=0, interp="catmull",
         features="宽折沿 · 短颈 · 扁圆腹 · 三足（本链只立回转主体）",
         ctrl=[(0, .300), (.12, .245), (.26, .185), (.40, .230),
               (.56, .255), (.72, .230), (.86, .175), (.95, .130), (1, .125)],
         caveat="三足与出筋为附加构件，本链只立回转主体"),
    dict(key="bitong", title="笔筒", family="杂器类",
         era="明末清初笔筒", facets=0, interp="linear",
         features="直口 · 直筒腹等径 · 平底 / 浅圈足，无颈无肩",
         ctrl=[(0, .215), (.14, .212), (.30, .210), (.46, .208),
               (.62, .206), (.78, .204), (.90, .202), (.97, .200), (1, .198)],
         caveat="纯筒形：展开比按最大半径（近等径）同算"),
    dict(key="huapen", title="花盆", family="杂器类",
         era="明宣德 / 清花盆", facets=0, interp="linear",
         features="大折沿 · 斜直壁下收 · 矮圈足，口大于足近一倍",
         ctrl=[(0, .330), (.14, .310), (.30, .280), (.46, .250),
               (.62, .220), (.78, .190), (.90, .165), (.97, .155), (1, .152)],
         caveat="折沿按连续斜壁近似"),
    dict(key="zhutai", title="烛台", family="杂器类",
         era="明清瓷烛台", facets=0, interp="catmull",
         features="小承盘 · 细长柱 · 中鼓节 · 大高足外撇",
         ctrl=[(0, .175), (.10, .095), (.24, .055), (.40, .060),
               (.56, .115), (.72, .078), (.86, .145), (.95, .245), (1, .255)],
         caveat="承盘与烛扦按连续剖面近似，不另立构件网格"),
]

# 非器型项：登记缺口，不计入器型数、不假称已做
NON_FORM_GAPS = [
    {"item": "引擎轨 V13 四档棱线独立大页",
     "status": "未做",
     "note": "本链 facets 参数支持 6/8/12/4 棱，但无四档可切独立大页；"
             "文档口径 D18 仍为「部分符合」，不升格"},
    {"item": "一型六相 · 第六相（几何彩陶 / 骨瓷 / 摩洛哥彩陶）",
     "status": "未做",
     "note": "本链 P 键 5 相视觉釉色壳；sha256 零偏差比逐像素相同更强，"
             "但相数与口径不同，D15 仍为「部分符合」"},
    {"item": "卷 21–30 第三批",
     "status": "按文档口径不并入",
     "note": "文档写明「另存未并入本链」，本链同样不并入，口径一致，不算遗漏"},
    {"item": "GB 级母本 / 冷存 Releases",
     "status": "部分符合",
     "note": "30 卷原卷按原路径冷存在 examples/v34/assets/scrolls/，"
             "但无 Releases v-coldstore-* 实体；如实保留 D12 部分符合"},
]


def enrich(f: dict) -> dict:
    rmax = max(r for _, r in f["ctrl"])
    ratio = round(2 * math.pi * rmax, 4)
    return {**f, "unroll_ratio": ratio,
            "zero_distortion_h_px": int(round(W_PX / ratio)),
            "r_max_over_h": round(rmax, 4),
            "n": 30, "profile": cf._interp(f["ctrl"], 30),
            "sha256": hashlib.sha256(
                json.dumps(f["ctrl"], ensure_ascii=False).encode()).hexdigest(),
            "phase": 4, "caveat": f.get("caveat", ""),
            "declaration": "经典形制特征参数化（生成推断剖面，非实测）"}


def all_forms() -> list:
    return [enrich(f) for f in FORMS]


def gap2_cases(fs: list) -> list:
    out = []
    for f in fs:
        c = p33.case_from_phase2(f)
        c.update({"group": "gap2", "family": f["family"],
                  "phase": 4, "track": "gap2",
                  "facets": f["facets"], "interp": f["interp"],
                  "source_note": ("%s ｜ 遗漏补谱第二批 · 展开比 %.4f · "
                                  "画幅 %d ｜ %s"
                                  % (f["era"], f["unroll_ratio"],
                                     f["zero_distortion_h_px"],
                                     f.get("caveat") or "生成推断剖面，非实测")),
                  "rows": 30, "seg": 48})
        out.append(c)
    return out


def gap2_gate(fs: list) -> dict:
    keys = ({f["key"] for f in cf.all_classical()} |
            {f["key"] for f in p33.all_phase2()} |
            {f["key"] for f in v34.all_gaps()})
    fams = {f["family"] for f in fs}
    checks = {
        "count": len(fs) == 24,
        "families_covered": len(fams) == 7,
        "bowl_family_completed": sum(f["family"] == "碗杯盘类"
                                     for f in fs) == 6,
        "no_collision_with_any_phase": all(f["key"] not in keys for f in fs),
        "all_provenance": all(f["era"] and f["features"] for f in fs),
        "all_profile_30": all(len(f["profile"]) == 30 for f in fs),
        "ratio_sane": all(.8 <= f["unroll_ratio"] <= 3.2 for f in fs),
        "h_px_sane": all(600 <= f["zero_distortion_h_px"] <= 2400 for f in fs),
        "monotonic": all(all(f["profile"][i][0] < f["profile"][i + 1][0]
                             for i in range(29)) for f in fs),
        "doc_anchor_unchanged": cf._h_px(1.6462) == 1244 and
                                cf._h_px(1.477) == 1387,
        "phase1_2_3_gates_still_green":
            cf.gate(cf.all_classical(), cf.REVIEW)["passed"] and
            p33.gate_phase2(p33.all_phase2())["passed"] and
            v34.gap_gate(v34.all_gaps())["passed"],
        "non_form_gaps_honest": all(x["status"] != "已完成"
                                    for x in NON_FORM_GAPS),
    }
    return {"checks": checks, "passed": all(checks.values()),
            "phase": 4, "canonical_total": 18 + 10 + len(fs),
            "families": sorted(fams),
            "family_counts": {x: sum(f["family"] == x for f in fs)
                              for x in sorted(fams)},
            "non_form_gaps": NON_FORM_GAPS,
            "note": ("四期 12 项闸门单独判定，不覆盖一/二/三期任何历史闸门；"
                     "碗杯盘族补成 7 件（含三期斗笠碗）；"
                     "非器型项只登记、不计入器型数")}


def registry(reg34_path: str, out_path: str) -> dict:
    with open(reg34_path, encoding="utf-8") as f:
        r = json.load(f)
    old = [dict(c) for c in r["cases"]]
    new = gap2_cases(all_forms())
    cases = old + new
    out = {"schema": 9,
           "note": "v3.6 八组：经典一期/二期/案例/gen4/gen5/受理/补谱一批/补谱二批",
           "cases": cases}
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    counts = {}
    for c in cases:
        counts[c["group"]] = counts.get(c["group"], 0) + 1
    # 旧 53 件逐点不变
    oldprof = {c["key"]: c.get("profile") for c in old}
    preserved = all(c["profile"] == oldprof[c["key"]]
                    for c in cases if c["key"] in oldprof
                    and oldprof[c["key"]] is not None)
    return {"path": out_path, "reg": out, "counts": counts,
            "total": len(cases), "old_53_profiles_preserved": preserved}


def dossier() -> dict:
    fs = all_forms()
    return {
        "count": len(fs), "families": gap2_gate(fs)["family_counts"],
        "table": [{"key": f["key"], "title": f["title"],
                   "family": f["family"], "era": f["era"],
                   "features": f["features"], "ratio": f["unroll_ratio"],
                   "h_px": f["zero_distortion_h_px"],
                   "facets": f["facets"], "caveat": f["caveat"],
                   "sha256": f["sha256"]} for f in fs],
        "declaration": ("全部按年代器型规范参数化的生成推断剖面，"
                        "非实测复原；附加构件只立回转主体并如实标注；"
                        "碗杯盘族 UV 弧长口径差、棱器 cos(π/n) 差均如实记录"),
    }


if __name__ == "__main__":
    fs = all_forms()
    g = gap2_gate(fs)
    print("v3.6 第二批补谱", len(fs), "件 /", len(g["families"]), "族")
    print("闸门", "passed" if g["passed"] else "FAILED",
          "checks", len(g["checks"]))
    print("family_counts", g["family_counts"])
    for f in fs:
        print("  %-12s %-14s %-10s %.4f H=%d 棱%d" %
              (f["key"], f["title"][:12], f["family"][:8],
               f["unroll_ratio"], f["zero_distortion_h_px"], f["facets"]))
    if not g["passed"]:
        raise SystemExit("闸门未过：" + str([k for k, v in
                                           g["checks"].items() if not v]))
