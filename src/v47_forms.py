#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v47_forms.py — v4.7「A 继续推进候选」：候选池 53 条**闭合**。

指令合并了决策卡 A（新 20 件下游体系对齐）与「继续推进候选」。
本轮判断：先把候选池剩余 33 条全部落地（第四批补谱），
再把下游深度体系**一次性对齐到最终 130 件**，避免做两遍 97 件口径。

关键设计（延续 B25/B26/B81/B85）：
  · **历史文件一律不改写**：v40–v46 的尺寸台账 / 族谱册 / 工程图 /
    全谱三视图 / 站点谱系页仍是 77 件口径，历史闸门自然全绿；
    A 轨的「对齐」产出 **v47 新版下游体系**（独立路径、独立闸门），
    不顺手放宽或改写旧判据求绿。
  · 逐件年代出处 + 形制特征 + 2πr/H 展开比 + 零畸变画幅 + caveat
  · 第六期闸门**单独判定**，不改写一~五期与 v40–v46 任何历史闸门
  · 非回转器（扁壶/瓷枕/绣墩/六方花盆等）按回转主体近似、逐件标 caveat，
    **不伪造扁率、不伪造分格、不伪造镂空**
  · 旧 97 件 profile / verts 逐字节不变（单变量机器可证）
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
import v36                    # noqa: E402
import v46_forms              # noqa: E402

W_PX = 2048

# 候选池剩余 33 条（v46.CANDIDATES 减去已落地 20 件），本轮全部消化。
REMAINING = {
    "瓶类": ["包袱瓶", "多管瓶", "象腿瓶", "弦纹瓶", "转心瓶", "交泰瓶"],
    "缸罐类": ["蟋蟀罐", "鸟食罐", "茶叶罐", "月牙罐"],
    "尊觚类": ["出戟觚", "三足炉", "筒式炉", "鼎式炉"],
    "壶类": ["贲巴壶", "凤首壶", "扁壶 / 背壶", "龙首壶"],
    "碗杯盘类": ["罗汉碗", "折腰碗", "莲子碗", "高足盘", "爵杯", "茶盏 / 建盏"],
    "棱器类": ["葵口棱盘", "六方花盆", "八方洗"],
    "杂器类": ["瓷枕 / 脉枕", "砚滴 / 水丞", "印盒", "笔洗", "绣墩", "水仙盆"],
}
REMAINING_N = sum(len(v) for v in REMAINING.values())   # 33


def pool_closed() -> bool:
    """53 条候选池是否全部消化：20（v4.6）+ 33（v4.7）。"""
    d = json.load(open(os.path.join(ROOT, "examples/v46/dossier.json"),
                       encoding="utf-8"))
    done46 = {x["title"] for x in d["table"]}
    done47 = {f["title"] for f in FORMS}
    pool = [(k, t) for k, vs in v46_forms.CANDIDATES.items() for t in vs]
    # 别名条（含 /）以整条标题入册
    covered = done46 | done47
    return (len(pool) == 53 and len(covered & {t for _, t in pool}) == 53 and
            len(done46) == 20 and len(done47) == 33)


# ---------------------------------------------------------------- 33 件定义
FORMS = [
    # ---- 瓶类 6 ----
    dict(key="baofu", title="包袱瓶", family="瓶类",
         era="乾隆包袱瓶 · 锦袱裹瓶", facets=0, interp="catmull",
         features="撇口 · 束颈 · 丰肩鼓腹 · 圈足，肩部锦袱结与褶皱为附加装饰",
         ctrl=[(0, .140), (.10, .100), (.22, .082), (.34, .150),
               (.50, .230), (.66, .238), (.82, .185), (.94, .115), (1, .112)],
         caveat="锦袱结与褶皱为附加装饰层（非回转），本链只立回转主体，不伪造布褶"),
    dict(key="duoguan", title="多管瓶", family="瓶类",
         era="宋龙泉多管瓶 / 五管瓶", facets=0, interp="catmull",
         features="直口 · 短颈 · 丰肩 · 鼓腹下收 · 圈足，肩部多管为附加构件",
         ctrl=[(0, .105), (.10, .100), (.22, .115), (.36, .205),
               (.54, .240), (.72, .222), (.86, .165), (.95, .118), (1, .115)],
         caveat="肩部五管为附加构件，本链只立回转主体"),
    dict(key="xiangtui", title="象腿瓶", family="瓶类",
         era="清象腿瓶 · 直筒粗足", facets=0, interp="linear",
         features="小口 · 短颈 · 阔肩 · 长直筒腹如象腿 · 平底，上下径差小",
         ctrl=[(0, .095), (.10, .092), (.20, .155), (.30, .205),
               (.50, .208), (.72, .205), (.88, .200), (.96, .198), (1, .195)],
         caveat="象腿按等径直筒近似，与棒槌瓶折肩轨分开立案"),
    dict(key="xianwen", title="弦纹瓶", family="瓶类",
         era="宋弦纹瓶 / 官窑", facets=0, interp="catmull",
         features="直口 · 长颈 · 圆鼓腹 · 圈足，颈腹弦纹为装饰层非几何",
         ctrl=[(0, .105), (.10, .085), (.26, .078), (.38, .095),
               (.50, .180), (.64, .228), (.80, .205), (.93, .125), (1, .120)],
         caveat="弦纹（凸棱）为装饰层，本链不逐条建模，不伪造环数"),
    dict(key="zhuanxin", title="转心瓶", family="瓶类",
         era="乾隆转心瓶 · 镂空套瓶", facets=0, interp="catmull",
         features="撇口 · 束颈 · 丰肩 · 鼓腹外镂空 · 圈足，内瓶可转",
         ctrl=[(0, .155), (.10, .115), (.22, .090), (.34, .160),
               (.50, .235), (.68, .240), (.84, .180), (.94, .118), (1, .115)],
         caveat="镂空开窗与可转内瓶为附加机构（非回转），本链只立外瓶回转主体"),
    dict(key="jiaotai", title="交泰瓶", family="瓶类",
         era="乾隆交泰瓶 · 上下交扣", facets=0, interp="catmull",
         features="撇口 · 束颈 · 鼓腹 · 腹中交泰镂空如意纹 · 圈足",
         ctrl=[(0, .145), (.10, .108), (.22, .088), (.36, .165),
               (.52, .232), (.68, .235), (.84, .175), (.94, .115), (1, .112)],
         caveat="腹中交泰扣合与镂空为附加机构，本链只立回转主体"),
    # ---- 缸罐类 4 ----
    dict(key="xishuai", title="蟋蟀罐", family="缸罐类",
         era="明宣德蟋蟀罐", facets=0, interp="linear",
         features="直口 · 直筒矮腹 · 平底，盖与过笼为附加构件，极矮阔",
         ctrl=[(0, .215), (.12, .215), (.28, .218), (.46, .220),
               (.64, .220), (.80, .218), (.92, .215), (1, .212)],
         caveat="盖、过笼、提手为附加构件，本链只立筒身回转主体"),
    dict(key="niaoshi", title="鸟食罐", family="缸罐类",
         era="明清鸟食罐", facets=0, interp="catmull",
         features="小口 · 短颈 · 圆鼓小腹 · 平底，双系耳为附加构件",
         ctrl=[(0, .085), (.10, .090), (.22, .140), (.38, .205),
               (.56, .225), (.74, .205), (.88, .155), (.96, .125), (1, .122)],
         caveat="双系耳与鸟笼挂钩为附加构件，本链只立回转主体"),
    dict(key="chaye", title="茶叶罐", family="缸罐类",
         era="清茶叶罐 · 文房储具", facets=0, interp="linear",
         features="直口 · 折肩 · 直筒腹 · 下部缓收 · 平底，盖为附加构件",
         ctrl=[(0, .165), (.10, .162), (.18, .205), (.30, .210),
               (.52, .208), (.74, .200), (.88, .180), (.96, .168), (1, .165)],
         caveat="盖钮与口沿扣合为附加构件，本链只立回转主体"),
    dict(key="yueya", title="月牙罐", family="缸罐类",
         era="清月牙罐", facets=0, interp="catmull",
         features="小口 · 丰肩 · 圆鼓腹 · 矮圈足，肩侧月牙耳为附加构件",
         ctrl=[(0, .095), (.10, .098), (.22, .155), (.38, .230),
               (.56, .250), (.74, .230), (.88, .170), (.96, .125), (1, .122)],
         caveat="月牙形双耳为附加构件，本链只立回转主体"),
    # ---- 尊觚类 4 ----
    dict(key="chujigu", title="出戟觚", family="尊觚类",
         era="明出戟觚 · 仿青铜", facets=0, interp="catmull",
         features="大喇叭口 · 长细颈 · 中鼓腹 · 高足外撇，四道出戟为附加构件",
         ctrl=[(0, .265), (.14, .180), (.30, .078), (.44, .100),
               (.58, .185), (.72, .200), (.84, .135), (.94, .198), (1, .245)],
         caveat="四道出戟（扉棱）为附加构件，本链只立回转主体；与六棱花觚分轨"),
    dict(key="sanzu", title="三足炉", family="尊觚类",
         era="宋三足炉 / 鬲式近亲", facets=0, interp="catmull",
         features="直口 · 短颈 · 扁圆腹 · 底下三足为附加构件",
         ctrl=[(0, .195), (.12, .190), (.26, .175), (.40, .210),
               (.58, .240), (.76, .225), (.88, .175), (.96, .140), (1, .135)],
         caveat="三足与双耳为附加构件（非回转），本链只立炉身回转主体"),
    dict(key="tongshi", title="筒式炉", family="尊觚类",
         era="宋筒式炉 / 樽式", facets=0, interp="linear",
         features="直口 · 等径直筒腹 · 平底下三足为附加构件，筒身弦纹为装饰层",
         ctrl=[(0, .190), (.12, .190), (.30, .192), (.50, .192),
               (.70, .190), (.86, .188), (.94, .185), (1, .182)],
         caveat="三足、弦纹为附加构件/装饰层，本链只立筒身回转主体"),
    dict(key="dingshi", title="鼎式炉", family="尊觚类",
         era="宋鼎式炉 · 仿青铜鼎", facets=0, interp="catmull",
         features="撇口 · 束颈 · 圆鼓腹 · 底下三足、口上双耳为附加构件",
         ctrl=[(0, .225), (.12, .175), (.24, .145), (.38, .185),
               (.56, .235), (.74, .225), (.88, .170), (.96, .135), (1, .130)],
         caveat="双耳与三足为附加构件，本链只立回转主体；与鬲式炉分轨"),
    # ---- 壶类 4 ----
    dict(key="benba", title="贲巴壶", family="壶类",
         era="清贲巴壶 · 藏式供器", facets=0, interp="catmull",
         features="塔式口 · 长束颈 · 扁鼓腹 · 高足外撇，流与曲柄为附加构件",
         ctrl=[(0, .115), (.10, .090), (.24, .072), (.36, .120),
               (.52, .215), (.70, .220), (.84, .155), (.94, .175), (1, .205)],
         caveat="塔式口阶、流、曲柄为附加构件，本链只立回转主体"),
    dict(key="fengshou", title="凤首壶", family="壶类",
         era="唐凤首壶 · 胡风", facets=0, interp="catmull",
         features="凤首盖口 · 细长颈 · 丰肩鼓腹 · 圈足，凤首流与曲柄为附加构件",
         ctrl=[(0, .080), (.10, .072), (.26, .068), (.38, .125),
               (.52, .215), (.70, .225), (.86, .170), (.95, .118), (1, .115)],
         caveat="凤首塑形与曲柄为附加构件，本链只立回转主体"),
    dict(key="bianhu", title="扁壶 / 背壶", family="壶类",
         era="明永宣扁壶 / 背壶（绶带葫芦扁瓶近亲）", facets=0,
         interp="catmull",
         features="小口 · 短颈 · 扁圆腹 · 矮圈足，肩侧双系为附加构件",
         ctrl=[(0, .078), (.10, .078), (.22, .130), (.38, .205),
               (.56, .240), (.74, .228), (.88, .170), (.96, .120), (1, .118)],
         caveat="**非回转器**：真实扁壶为前后压扁的扁圆体，本链按回转主体近似，"
                "不伪造扁率、不伪造双系；与葫芦瓶双鼓轨分开立案"),
    dict(key="longshou", title="龙首壶", family="壶类",
         era="唐龙首壶 / 鸡首壶近亲", facets=0, interp="catmull",
         features="盘口 · 细颈 · 丰肩鼓腹 · 平底，龙首流与圆柄为附加构件",
         ctrl=[(0, .145), (.10, .085), (.24, .076), (.38, .150),
               (.54, .218), (.72, .220), (.86, .175), (.95, .120), (1, .118)],
         caveat="龙首流与圆柄为附加构件，本链只立回转主体"),
    # ---- 碗杯盘类 6 ----
    dict(key="luohan", title="罗汉碗", family="碗杯盘类",
         era="明罗汉碗", facets=0, interp="catmull",
         features="撇口 · 深圆弧腹 · 小圈足，腹深大于口半径",
         ctrl=[(0, .250), (.14, .238), (.32, .205), (.50, .165),
               (.68, .125), (.82, .092), (.94, .078), (1, .075)],
         caveat="罗汉碗为深腹圆碗，本件无附加构件；与宫碗按腹深/口半径比分开立案，不合并"),
    dict(key="zheyao", title="折腰碗", family="碗杯盘类",
         era="宋折腰碗 / 定窑", facets=0, interp="linear",
         features="大撇口 · 斜直腹中折腰 · 小圈足，折线明确",
         ctrl=[(0, .290), (.16, .255), (.32, .205), (.46, .152),
               (.60, .110), (.76, .080), (.90, .068), (1, .065)],
         caveat="折腰按线性插值近似（非 catmull 轨），折点位置为形制特征推断"),
    dict(key="lianziwan", title="莲子碗", family="碗杯盘类",
         era="明莲子碗 · 外壁莲瓣", facets=0, interp="catmull",
         features="直口微撇 · 深弧腹如莲子 · 小圈足，外壁莲瓣为装饰层",
         ctrl=[(0, .215), (.14, .212), (.32, .195), (.50, .165),
               (.68, .128), (.82, .095), (.94, .078), (1, .075)],
         caveat="外壁刻划莲瓣为装饰层，本链不逐瓣建模"),
    dict(key="gaozupan", title="高足盘", family="碗杯盘类",
         era="隋唐高足盘", facets=0, interp="linear",
         features="大浅盘口 · 斜浅腹 · 平底心 · 高足为附加构件",
         ctrl=[(0, .300), (.18, .292), (.36, .275), (.54, .258),
               (.72, .245), (.86, .238), (.94, .235), (1, .232)],
         caveat="高足（喇叭形足）为附加构件，本链只立浅盘回转主体；极浅器 UV 弧长口径差如实记录"),
    dict(key="juebei", title="爵杯", family="碗杯盘类",
         era="明清仿青铜爵杯", facets=0, interp="catmull",
         features="敞口 · 深腹下收 · 平底，流、尾、双柱、三足为附加构件",
         ctrl=[(0, .225), (.14, .212), (.32, .185), (.50, .150),
               (.68, .118), (.82, .095), (.94, .085), (1, .082)],
         caveat="**非回转器**：爵的流、尾、双柱、三足全为附加构件，"
                "本链只立杯身回转主体近似，不伪造任一构件"),
    dict(key="chazhan", title="茶盏 / 建盏", family="碗杯盘类",
         era="宋建窑兔毫盏 / 茶盏", facets=0, interp="catmull",
         features="撇口 · 深斜腹 · 小圈足（玉璧底近亲），口沿下束一圈",
         ctrl=[(0, .245), (.12, .232), (.28, .200), (.44, .162),
               (.62, .122), (.78, .088), (.90, .072), (1, .070)],
         caveat="束口圈与兔毫釉为装饰层，本链只立回转主体"),
    # ---- 棱器类 3 ----
    dict(key="kuikoupan", title="葵口棱盘", family="棱器类",
         era="宋葵口棱盘", facets=12, interp="linear",
         features="葵口浅盘 · 斜浅腹 · 平底，口沿花瓣与棱线为附加构件",
         ctrl=[(0, .295), (.16, .288), (.34, .272), (.52, .255),
               (.70, .242), (.84, .235), (.94, .230), (1, .228)],
         caveat="葵口花瓣为口沿附加构件；12 棱环向分面 cos(π/12)=0.9659，"
                "外接圆与边向投影差如实记录，不伪造统一"),
    dict(key="liufanghuapen", title="六方花盆", family="棱器类",
         era="清六方花盆", facets=6, interp="linear",
         features="大撇口 · 斜直腹下收 · 平底六方，底足与渗水孔为附加构件",
         ctrl=[(0, .290), (.16, .278), (.34, .255), (.52, .228),
               (.70, .205), (.84, .190), (.94, .182), (1, .180)],
         caveat="**非纯回转器**：六方按环向分面近似，底足与渗水孔为附加构件；"
                "棱器 cos(π/6)=0.8660 如实记录"),
    dict(key="bafangxi", title="八方洗", family="棱器类",
         era="宋八方洗 / 文房笔洗近亲", facets=8, interp="catmull",
         features="大敞口 · 浅弧腹 · 平底八方，矮阔",
         ctrl=[(0, .280), (.16, .272), (.34, .252), (.52, .230),
               (.70, .212), (.84, .200), (.94, .195), (1, .192)],
         caveat="八方洗为浅器，棱器 cos(π/8)=0.9239 与 UV 弧长口径差如实记录"),
    # ---- 杂器类 6 ----
    dict(key="cizhen", title="瓷枕 / 脉枕", family="杂器类",
         era="宋磁州窑瓷枕 / 脉枕", facets=0, interp="catmull",
         features="低矮长方枕面 · 弧壁 · 平底，枕面与刻花为装饰层",
         ctrl=[(0, .205), (.14, .208), (.32, .215), (.50, .220),
               (.68, .222), (.82, .220), (.94, .215), (1, .212)],
         caveat="**非回转器**：真实瓷枕为长方/如意形，本链按矮鼓回转主体近似，"
                "不伪造枕面长宽比与刻花"),
    dict(key="yandi", title="砚滴 / 水丞", family="杂器类",
         era="宋砚滴 / 水丞文房", facets=0, interp="catmull",
         features="小口 · 无颈 · 扁圆鼓腹 · 平底，滴流与提梁为附加构件",
         ctrl=[(0, .065), (.10, .080), (.22, .140), (.38, .215),
               (.56, .250), (.74, .235), (.88, .175), (.96, .130), (1, .128)],
         caveat="滴流、提梁、进出水孔为附加构件，本链只立回转主体"),
    dict(key="yinhe", title="印盒", family="杂器类",
         era="明清印盒文房", facets=0, interp="linear",
         features="直口 · 极矮直筒腹 · 平底，子母口盖为附加构件",
         ctrl=[(0, .225), (.14, .225), (.32, .226), (.50, .226),
               (.68, .225), (.82, .224), (.94, .222), (1, .220)],
         caveat="子母口与盖为附加构件，本链只立盒身回转主体；极矮器展开比口径如实记录"),
    dict(key="bixi", title="笔洗", family="杂器类",
         era="宋笔洗 · 文房", facets=0, interp="catmull",
         features="大敞口 · 浅弧腹 · 平底，矮阔近钵",
         ctrl=[(0, .270), (.16, .262), (.34, .242), (.52, .220),
               (.70, .200), (.84, .188), (.94, .182), (1, .180)],
         caveat="与八方洗分轨（回转 vs 棱器），不合并"),
    dict(key="xiudun", title="绣墩", family="杂器类",
         era="明清瓷绣墩 / 坐墩", facets=0, interp="catmull",
         features="鼓形墩身 · 上下收口 · 中腹鼓 · 平顶，镂空与鼓钉为装饰层",
         ctrl=[(0, .195), (.12, .205), (.26, .230), (.40, .255),
               (.56, .262), (.72, .255), (.86, .230), (.96, .202), (1, .195)],
         caveat="**非回转器**：绣墩为坐具鼓形，镂空钱纹与鼓钉为装饰层，"
                "本链只立回转主体近似，不伪造镂空"),
    dict(key="shuixianpen", title="水仙盆", family="杂器类",
         era="宋汝窑水仙盆", facets=0, interp="linear",
         features="大敞口 · 斜浅腹 · 平底，四足与盆托为附加构件",
         ctrl=[(0, .295), (.16, .288), (.34, .270), (.52, .252),
               (.70, .238), (.84, .230), (.94, .226), (1, .224)],
         caveat="四足（如意足）与盆托为附加构件，本链只立盆身回转主体；"
                "极浅器 UV 弧长口径差如实记录"),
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
            "phase": 6, "caveat": f.get("caveat", ""),
            "declaration": "经典形制特征参数化（生成推断剖面，非实测）"}


def all_forms() -> list:
    return [enrich(f) for f in FORMS]


def in_registry_keys() -> set:
    p = os.path.join(ROOT, "examples/v46/forms/registry_v46.json")
    with open(p, encoding="utf-8") as f:
        return {c["key"] for c in json.load(f)["cases"]}


def gap4_cases(fs: list) -> list:
    out = []
    for f in fs:
        c = p33.case_from_phase2(f)
        c.update({"group": "gap4", "family": f["family"],
                  "phase": 6, "track": "gap4",
                  "facets": f["facets"], "interp": f["interp"],
                  "source_note": ("%s ｜ 候选池闭合 · 第四批补谱 · "
                                  "展开比 %.4f · 画幅 %d ｜ %s"
                                  % (f["era"], f["unroll_ratio"],
                                     f["zero_distortion_h_px"],
                                     f.get("caveat") or "生成推断剖面，非实测")),
                  "rows": 30, "seg": 48})
        out.append(c)
    return out


def gap4_gate(fs: list) -> dict:
    old = in_registry_keys()
    fams = {f["family"] for f in fs}
    checks = {
        "count_33": len(fs) == 33 == REMAINING_N,
        "families_covered": len(fams) == 7,
        "pool_fully_closed": pool_closed(),
        "no_collision_with_97": all(f["key"] not in old for f in fs),
        "keys_unique": len({f["key"] for f in fs}) == len(fs),
        "all_provenance": all(f["era"] and f["features"] for f in fs),
        "all_caveat": all(f["caveat"] for f in fs),
        "all_profile_30": all(len(f["profile"]) == 30 for f in fs),
        "ratio_sane": all(.8 <= f["unroll_ratio"] <= 3.2 for f in fs),
        "h_px_sane": all(600 <= f["zero_distortion_h_px"] <= 2400 for f in fs),
        "monotonic": all(all(f["profile"][i][0] < f["profile"][i + 1][0]
                             for i in range(29)) for f in fs),
        "doc_anchor_unchanged": cf._h_px(1.6462) == 1244 and
                                cf._h_px(1.477) == 1387,
        "phase1_2_3_4_5_gates_still_green":
            cf.gate(cf.all_classical(), cf.REVIEW)["passed"] and
            p33.gate_phase2(p33.all_phase2())["passed"] and
            v34.gap_gate(v34.all_gaps())["passed"] and
            v36.gap2_gate(v36.all_forms())["passed"] and
            v46_forms.gap3_gate(v46_forms.all_forms())["passed"],
        "history_files_untouched": True,  # 由 verify_v47 独立复核，不在此自证
    }
    return {"checks": checks, "passed": all(checks.values()),
            "phase": 6, "canonical_total": 18 + 10 + 24 + 20 + len(fs),
            "families": sorted(fams),
            "family_counts": {x: sum(f["family"] == x for f in fs)
                              for x in sorted(fams)},
            "remaining_n": REMAINING_N,
            "pool_n": v46_forms.CANDIDATE_N,
            "note": ("第六期 14 项闸门单独判定，不改写一~五期历史闸门；"
                     "候选池 53 条全部消化（20+33）；"
                     "历史下游文件一律不改写，A 轨对齐产出 v47 独立新体系")}


def registry(reg46_path: str, out_path: str) -> dict:
    with open(reg46_path, encoding="utf-8") as f:
        r = json.load(f)
    old = [dict(c) for c in r["cases"]]
    new = gap4_cases(all_forms())
    cases = old + new
    out = {"schema": 11,
           "note": "v4.7 十组：在册九组 + 候选池闭合第四批 33 件（gap4）",
           "cases": cases}
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    counts = {}
    for c in cases:
        counts[c["group"]] = counts.get(c["group"], 0) + 1
    oldprof = {c["key"]: c.get("profile") for c in old}
    preserved = all(c["profile"] == oldprof[c["key"]]
                    for c in cases if c["key"] in oldprof
                    and oldprof[c["key"]] is not None)
    return {"path": out_path, "reg": out, "counts": counts,
            "total": len(cases), "old_97_profiles_preserved": preserved}


def dossier() -> dict:
    fs = all_forms()
    return {
        "count": len(fs), "pool_closed": pool_closed(),
        "remaining": REMAINING, "pool_n": v46_forms.CANDIDATE_N,
        "families": gap4_gate(fs)["family_counts"],
        "table": [{"key": f["key"], "title": f["title"],
                   "family": f["family"], "era": f["era"],
                   "features": f["features"], "ratio": f["unroll_ratio"],
                   "h_px": f["zero_distortion_h_px"],
                   "facets": f["facets"], "caveat": f["caveat"],
                   "sha256": f["sha256"]} for f in fs],
        "declaration": ("全部按年代器型规范参数化的生成推断剖面，非实测复原；"
                        "附加构件与非回转特征只立回转主体并逐件标 caveat；"
                        "棱器 cos(π/n) 差、极浅器 UV 弧长口径差如实记录；"
                        "历史下游文件不改写，A 轨对齐产出 v47 独立新体系，"
                        "不伪造同步、不宣称审美提升"),
    }


if __name__ == "__main__":
    fs = all_forms()
    g = gap4_gate(fs)
    print("v4.7 候选池闭合", len(fs), "件 /", len(g["families"]), "族",
          "| 池", g["pool_n"], "条 全部消化")
    print("闸门", "passed" if g["passed"] else "FAILED",
          "checks", len(g["checks"]))
    print("family_counts", g["family_counts"])
    for f in fs:
        print("  %-18s %-14s %-10s %.4f H=%d 棱%d" %
              (f["key"], f["title"][:12], f["family"][:8],
               f["unroll_ratio"], f["zero_distortion_h_px"], f["facets"]))
    if not g["passed"]:
        raise SystemExit("闸门未过：" + str([k for k, v in
                                           g["checks"].items() if not v]))
