#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
mkdocs_site.py — 从仓库内真实数据生成 GitHub Pages 站点（docs/）

沿用参考站「制器尚象」的做法：站点由脚本生成、谱系由 registry 生成，
不手写卡片、不复制大页、零外部依赖（无 CDN / 无外链 CSS·JS）。

产物：
    docs/index.html      门户（状态数字 + 导航）
    docs/forms.html      77 器型谱（数据来自 examples/v36/forms/registry_v36.json）
    docs/.nojekyll       禁用 Jekyll，避免下划线文件与 md 被处理

用法：python3 tools/mkdocs_site.py   （在仓库根目录运行）
"""
from __future__ import annotations

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
REG = os.path.join(ROOT, "examples/v36/forms/registry_v36.json")
GITHUB = "https://github.com/q1z2q3-debug/vector-replica-kit"
RELEASE = GITHUB + "/releases/tag/v-coldstore-v39"

GROUP_LABEL = {
    "classical": "经典轨一期", "classical2": "经典轨二期",
    "gap": "补谱第一批", "gap2": "补谱第二批",
    "legacy": "案例轨", "gen4": "创新轨 gen4",
    "gen5": "创新轨 gen5", "intake": "受理队列",
}
GROUP_ORDER = ["classical", "classical2", "gap", "gap2",
               "legacy", "gen4", "gen5", "intake"]

CSS = """
:root{--bg:#f5f6f3;--ink:#22262c;--sub:#6b7280;--line:#e3e6e0;
 --red:#c0392b;--blue:#3b6ea8;--gold:#8a6d3b}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
 font-family:-apple-system,BlinkMacSystemFont,"WenQuanYi Micro Hei",sans-serif;
 line-height:1.7}
.wrap{max-width:960px;margin:0 auto;padding:18px}
header{padding:22px 18px;background:#fff;border-bottom:1px solid var(--line)}
h1{font-size:22px;margin:0 0 6px}h2{font-size:16px;margin:22px 0 8px}
.sub{font-size:13px;color:var(--sub)}
.stats{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0}
.stat{background:#fff;border:1px solid var(--line);border-radius:8px;
 padding:9px 13px;min-width:104px}
.stat b{display:block;font-size:21px;color:var(--red);line-height:1.2}
.stat span{font-size:11px;color:var(--sub)}
.card{background:#fff;border:1px solid var(--line);border-radius:8px;
 padding:13px 15px;margin-bottom:10px}
a{color:var(--blue)}a:hover{color:var(--red)}
nav{display:flex;flex-wrap:wrap;gap:7px;margin:12px 0}
nav a{font-size:12px;padding:7px 11px;border:1px solid var(--line);
 border-radius:6px;background:#fff;text-decoration:none}
.note{font-size:12px;color:var(--gold);background:#fff;
 border:1px solid var(--line);border-radius:8px;padding:10px 13px;margin:10px 0}
.bar{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}
button,input,select{font:inherit;font-size:12px;padding:7px 10px;
 border:1px solid var(--line);border-radius:6px;background:#fff;color:var(--ink)}
input{flex:1;min-width:160px}button{cursor:pointer}
#grid{display:grid;grid-template-columns:repeat(2,1fr);gap:9px}
.f{background:#fff;border:1px solid var(--line);border-radius:8px;padding:9px 11px}
.f h3{font-size:13px;margin:0 0 3px}
.f .k{font-size:10px;color:var(--sub)}
.f .d{font-size:11px;color:#42536b;margin-top:4px}
.f .c{font-size:10px;color:var(--gold);margin-top:3px}
.sec{font-size:13px;font-weight:600;color:var(--blue);
 margin:16px 0 7px;border-bottom:1px solid var(--line);padding-bottom:4px}
footer{font-size:11px;color:var(--sub);padding:16px 18px 30px;text-align:center}
code{background:#eef0ec;padding:1px 5px;border-radius:4px;font-size:11px}
@media(max-width:640px){#grid{grid-template-columns:1fr}.stat{min-width:88px}}
"""


def load_forms() -> list:
    with open(REG, encoding="utf-8") as f:
        cases = json.load(f)["cases"]
    rows = []
    for c in cases:
        rows.append({
            "key": c["key"], "title": c["title"],
            "group": c["group"], "gl": GROUP_LABEL.get(c["group"], c["group"]),
            "family": c.get("family") or c.get("class") or "—",
            "cls": c.get("class", "—"),
            "ratio": c.get("unroll_ratio"),
            "h": c.get("zero_distortion_h_px"),
            "facets": int(c.get("facets", 0)),
            "meta": (c.get("meta") or "")[:70],
            "caveat": (c.get("caveat") or "")[:70],
            "source": (c.get("source_note") or "").split("｜")[0][:48],
            "interp": c.get("interp", "—"),
        })
    return rows


def index_html(n: int, families: int) -> str:
    return f"""<!doctype html><html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>vector-replica-kit · 制器尚象工具链</title><style>{CSS}</style></head><body>
<header><div class="wrap">
<h1>vector-replica-kit</h1>
<div class="sub">把一张参考图，变成一套可复用、可校核、可自指导的工具链 ·
形 · 象 · 工 · 灵魂 · 元认知</div>
<div class="stats">
<div class="stat"><b>v4.7</b><span>当前版本</span></div>
<div class="stat"><b>130</b><span>在册器型</span></div>
<div class="stat"><b>{families}</b><span>族</span></div>
<div class="stat"><b>33</b><span>硬门槛闸门</span></div>
<div class="stat"><b>0</b><span>console 错误</span></div>
<div class="stat"><b>MIT</b><span>开源许可</span></div>
</div></div></header>
<div class="wrap">
<nav>
<a href="forms.html">器型谱 · 77 件</a>
<a href="families.html">族谱矢量册 · 16 族</a>
<a href="v41_main.html">v4.1 主 3D 页说明</a>
<a href="engineering.html">族谱工程图 · 16 族 SVG</a>
<a href="engineering_dims.html">打印版索引</a>
<a href="v44_dims.html">v4.4 尺寸档说明</a>
<a href="v45_audit.html">v4.5 大佬审核汇报</a>
<a href="v46_forms.html">v4.6 形制第三批 20 件</a>
<a href="v47_pool.html">v4.7 候选池闭合 33 件</a>
<a href="spin_lite.html"><b>★ 秒开旋转 3D（0.85 MB）</b></a>
<a href="v47_spin.html"><b>完整 130 器型旋转页（47.76 MB）</b></a>
<a href="self_assessment.html"><b>自评推进 · 缺口扫描（O17）</b></a>
<a href="external.html"><b>外部取经 · 6 仓开源内核</b></a>
<a href="engineering_v51.html"><b>工程图册深化 v5.1</b></a>
<a href="gates.html"><b>常态校核仪表盘</b></a>
<a href="zhenyan_cup.html"><b>真言品茗杯 · AI 象层 + 3D 三视</b></a>
<a href="shouchi_matte.html"><b>手持弧型磨砂 · 触感层新专题</b></a>
<a href="shouchi_topology.html"><b>手持弧型磨砂 · 拓扑三档</b></a>
<a href="deer_parts.html"><b>分开回旋体 · 卡通鹿 19 部件</b></a>
<a href="deer_skeleton.html"><b>骨架固定到位 · 修剪 · 对照原图</b></a>
<a href="deer_lod.html"><b>自适应颗粒度骨架 · 切割变形</b></a>
<a href="deer_refine.html"><b>细化来设计 · 实体化切割</b></a>
<a href="deer_pattern.html"><b>纹饰谱上器 · 六层弧长 UV</b></a>
<a href="deer_upgrade.html"><b>设计升级 · 一型六相</b></a>
<a href="progress.html"><b>目前进度 · 状态快照</b></a>
<a href="circle_limit.html"><b>圆即线极限 · 判据拆分</b></a>
<a href="mobius_line.html"><b>莫比乌斯 · 线阵相位场</b></a>
<a href="appendage_line.html"><b>附件即接法 · 鼎与军持</b></a>
<a href="junction_topology.html"><b>连接处 · 拓扑线框</b></a>
<a href="topology_compare.html"><b>蓝图比对 · 图 vs 程序线阵</b></a>
<a href="expert_panel.html"><b>专家组队 · 元认知审核所有内容</b></a>
<a href="progress.html"><b>决策 A · 两项欠账已清</b></a>
<a href="rough_pot.html"><b>粗陶鼓腹罐 · 四图线阵对账</b></a>
<a href="facet_pitcher.html"><b>五棱流口杯 · 相位场对账</b></a>
<a href="facet_proportion.html"><b>下窄上宽 · 高度等比例确认</b></a>
<a href="facet_pitcher_v70.html"><b>五棱流口杯 v7.0 留档（旧估值）</b></a>
<a href="independent.html"><b>独立件轨 · INDEP-01</b></a>
<a href="engineering_v51_print.html"><b>打印校核册 v5.2</b></a>
<a href="forms_v47.html">130 器型谱</a>
<a href="families_v47.html">16 族矢量册（130）</a>
<a href="decision_report.html">自指导决策汇报</a>
<a href="{GITHUB}">GitHub 仓库</a>
<a href="{RELEASE}">冷存 v-coldstore-v39</a>
<a href="PHILOSOPHY.md">灵魂</a>
<a href="METACOGNITION.md">元认知</a>
<a href="SKILLS.md">技能</a>
<a href="WORKFLOW.md">工作流</a>
<a href="ITERATIONS.md">迭代记录</a>
<a href="REPORT.md">精度报告</a>
</nav>

<div class="card"><h2>这里是什么</h2>
<p style="font-size:13px;margin:6px 0">从「边缘是直线你怎么是弧线」开始，
经三视图统一、傅里叶频域设计、红线描摹、审核闭环，到拓扑线框可旋转 3D、
77 器型八组与全谱三视图尺寸体系。每一轮的盲点、判据、裁决与自我纠错
都写成文件，<b>没沉淀成代码结构或硬约束的改进不算升级</b>。</p>
<p style="font-size:13px;margin:6px 0"><b>线上旋转 3D（两个入口）</b>：
<a href="spin_lite.html">spin_lite.html</a> 是 0.85 MB 秒开预览（8 件代表器型、
同一套 V/pairs 内核、同源 verts），手机直接拖拽即转；
<a href="v47_spin.html">v47_spin.html</a> 是 47.76 MB 单文件零外链完整主页。<br>
<a href="v47_spin.html">v47_spin.html</a> 是 47.76 MB 单文件零外链可旋转主 3D 页的
<b>Pages 托管副本</b>（130 器型十组、拖拽旋转、㉒ 候选池闭合档、⑳ 尺寸真刻度）。
按用户「线上可以看到旋转图」的要求，v4.7 起把大页副本放进 Pages 静态目录，
这属于<b>冷存口径的明确变更</b>：原页仍在 out/v47/，完整快照仍挂 Releases，
两者并存不覆盖。首次打开需下载约 48 MB，手机流量与加载时间如实提醒。</p>
<p style="font-size:13px;margin:6px 0"><b>独立件轨（第 52 轮）</b>：
「独立件推进」立 <a href="independent.html">独立件轨</a>——不并入 130 registry，
自带几何/象层/构件/三视/尺寸/溯源。INDEP-01 把草图要素做成
<b>3 个独立构件层</b>：5 条铭文带（文字只作叠加说明层）、
灰椭圆按草图补成 <b>逐点 z=sqrt(r(y)²−x²) 真贴曲面的贴附 patch（不是挖孔）</b>、
双杯并置为同一份 verts 的两个实例；各自 sha256 可复算，
外壳 verts 一字不动，八件器物其余槽位留空不虚构。</p>
<p style="font-size:13px;margin:6px 0"><b>五棱流口杯升级（第 71 轮）</b>：
按 <a href="facet_proportion.html">等比确认剖面</a>把
<a href="facet_pitcher.html">三档全部重算</a>（素五棱／带流口／流口+内壁），
页内 <b>0/1 切剖面双态</b>（旧估值瘦高 vs 等比例 v7.1）、q/w/e 切三档；
两态共用同一相位场结构、只换逐行半径读数，
流口扰动与内壁层规则一个数没动、判据不放宽。
旧页 <a href="facet_pitcher_v70.html">v7.0 留档</a>、旧 kernel 与旧生成器不销毁，
页面顶部有口径变更条。</p>
<p style="font-size:13px;margin:6px 0"><b>下窄上宽 · 高度等比例确认（第 70 轮）</b>：
按裁决从三视线稿 Hough 拟合最外侧壁，机器确认外壁线性收分
（<a href="facet_proportion.html">底/口投影宽 0.7893</a>）、
图纸 H/口宽 <b>1.0912</b> 按 H=1000 等比归一后程序精确对上
（两项误差 ≤0.01）；旧 v7.0 估值 H/口宽约 2.07 偏瘦近 2 倍，
剖面修正为 r_top/H 0.4818 → r_bot/H 0.3802（收分 21.07%），
旧页与 kernel 不销毁、只登记口径变更。</p>
<p style="font-size:13px;margin:6px 0"><b>五棱流口杯 · 相位场与连接处对账（第 69 轮）</b>：
四张无字图分象层与形层，俯视<a href="facet_pitcher.html">双轮廓各 5 顶点</a>
（eps 0.01–0.05 稳定），外接/内切半径比 <b>1.2365</b> 对上内核
facets=5 弧长补偿 <b>1/cos(π/5)=1.236068</b>（误差 0.035%）——
<b>棱器就是既有相位场，不是新拓扑</b>。
流口是局部相位扰动（不新增顶点）、虚线内壁是同一相位场缩一档的第二层线阵，
连接处只配对不焊接面。接缝比 0.8736、三档共用 1800 顶点，1/2/3 可切。</p>
<p style="font-size:13px;margin:6px 0"><b>粗陶鼓腹罐 · 四图读法与线阵对账（第 68 轮）</b>：
四张无字图是同一件器的<a href="rough_pot.html">象层 / 三视轮廓 / 线阵拓扑 / 俯视口径</a>。
正侧同形是回转体图纸证据、俯视三重同心圆是腹径/口外径/口内径三层读数；
逐行半宽量得 <b>r/H 0.5497、展开比 3.4539、接缝比 1.0000</b>，
线阵图 16 纬 / 12 经恰等于内核 30×48 抽稀 stride=2 三视投影密度，
<b>不是新拓扑</b>。弦高 seg48 超 0.60、seg*=68 达标，两档可切。
图只证象不立规，不并入 130 registry。</p>
<p style="font-size:13px;margin:6px 0"><b>决策 A · 清两项欠账（第 67 轮）</b>：
不再是红标挂账——<a href="progress.html">权威全量单测真实重跑拿到 EXIT=0</a>
（修前 FAIL 报告另库留档、不覆盖），
v51–v66 完整自举快照分片发布为 <b>v-coldstore-v66</b>，
包内保留原路径、解压即复原；历史冷存 Release 全部保留。
状态台账 <code>examples/v68/debt_state.json</code> 与进度页、
<a href="expert_panel.html">专家组</a> 的欠账口径同步改成
「状态与报告、Release 三方一致」，<b>不写死欠账也不冒充通过</b>。</p>
<p style="font-size:13px;margin:6px 0"><b>专家组队审核所有内容（第 66 轮）</b>：
按元认知能力组队：<a href="expert_panel.html">8 位独立专家 + 元认知主席</a>，
判据先声明后跑、互不通气；主席专审「审核覆盖面是否追上内容增长」、
尺子会不会自己错、欠账有没有被冒充成完成、接线有没有被同名目标遮蔽。
抓出 <b>P1 critical：旧闸门只到 v51 而内容已到 v66</b>，
以 <code>make panel</code> 挂进收尾 + 全量覆盖清单修掉；
<b>P5 major</b>：模糊断言 <code>compare:</code> 撞上同名老目标，
<code>topology_compare.py</code> 从未进 all，改精确目标名。
P2 十条证据链按口径边界登记 sha、P3 单测 FAIL 与冷存欠账原样显示、
P4 八条 URL 编码链接是尺子错改 unquote。
每条 finding 必须绑定真实处置证据才标 resolved。</p>
<p style="font-size:13px;margin:6px 0"><b>蓝图与程序线阵比对（第 65 轮）</b>：
拿一张蓝底青色拓扑线框图与程序复算线框叠在同一坐标系，
<a href="topology_compare.html">逐项对账环数、间距谱、展开比、半宽 MAE、流轴与连接处</a>。
图<b>30 条纬线</b>恰对内核 rows=30，但间距 11–79 px 不等距（曲率加权密度）；
图 r/H=0.2866 / 2πr/H=1.8008，jingping 0.225 / 1.4137，
半宽 MAE 72.17 px（第 55/128）；(k,dv) 对齐后 pankou 13.08。
结论：<b>拓扑语言同构，差在粗细与相位，不改 registry 凑图</b>；
6 项判据 2 支持 / 2 部分支持 / 1 不支持。</p>
<p style="font-size:13px;margin:6px 0"><b>连接处是拓扑线框（第 64 轮）</b>：
接住「连接处实际上是拓扑线框」——<a href="junction_topology.html">连接处不是焊缝，是边接法与锚点配对</a>。
几何层只有等分列点与相邻线段，所以「接上」只能是边的接法：
主体环向 <code>i→(i+2)%S</code> 自闭合、莫比乌斯 <code>j↔rows−1−j</code> 交叉、
附件在锚点 (v,θ) 登记「首截面 ↔ 主体最近顶点」。
机器定义为<b>节点度数 + 边界边 + 跨集配对</b>：实测四种角色
内部 4 / 边界环 3 / 纵向链端点 1 / 配对不变；
6 件 21 配对、主体边界边 6336、附件边界边 13550、回环边 90。
配对不新增节点、不新增边、不回写主体 verts，<b>无共享边</b>。</p>
<p style="font-size:13px;margin:6px 0"><b>附件即接法（第 63 轮）</b>：
把「耳 / 手把 / 脚腿」从待做标签升级为<a href="appendage_line.html">锚定线阵层</a>。
registry 130 件里 <b>45 条</b>明写「附加构件，本链只立回转主体」，
逐条归型到 <b>8 类</b>；本轮渲染 6 件代表（鼎式炉、净瓶/军持、簋式炉、
爵杯、提梁壶、出戟觚）共 21 个附件。主体 30×48 线阵<b>逐点不变</b>，
附件只是锚点 (v,θ) 上再挂 <code>t=2π·i/seg_a</code> 环向等分截面线段。
弦高 / 接缝比 / 锚点贴附三项判据全部沿用既有阈值，不新造。</p>
<p style="font-size:13px;margin:6px 0"><b>莫比乌斯线阵（第 62 轮）</b>：
接住「不规则器皿同样也是线的多样变化」——<a href="mobius_line.html">莫比乌斯环</a>
不是扭过的曲面实体，而是线阵的<b>相位场</b> <code>φ(t)=twist·t/2</code>：
同一份 30×184 顶点、只改 twist，就从双侧双边界跃迁为单侧单边界
（边界环 2→1、法向 +1.00→−1.00、接缝比 1.000→1.021）。
seg 仍由上一轮拆开的弦高与近方网格两把尺给出，多出的 120 列
仍是为近方、不是为「更扭」。单侧曲面不可单值展开，如实标「不适用」。</p>
<p style="font-size:13px;margin:6px 0"><b>圆即线极限（第 61 轮）</b>：
采用「圆就是线的极致状态下的视觉效果」——几何层只有等分列点与线段，
圆是线阵越过弦高阈值后的视觉命名；把一直被混叫「颗粒度」的
<a href="circle_limit.html">弦高判据与近方网格判据拆开</a>。
19 件全部满足圆条件，seg* 仅 16–44 而实际 48–192，
多出的列是为格子近方、不是为「更圆」。</p>
<p style="font-size:13px;margin:6px 0"><b>设计升级（第 59 轮）</b>：
把门户「方法与边界」真正用到 19 件设计态——
<a href="deer_upgrade.html">一型六相单变量</a>（只换材质与装饰、
视角光线写死同一后缀）、<b>7 项锁定逐件点名</b>、
四阶段证据链、象层锚点由 RGB 阈值真实量测后贴附不回写几何；
四档 × 六相可切、M 键换相。</p>
<p style="font-size:13px;margin:6px 0"><b>纹饰谱上器（第 58 轮）</b>：
把《制器尚象》门户的六层叙事口径规模化接到 19 件设计态——
<a href="deer_pattern.html">逐件反算展开比与零畸变画幅高</a>、弧长 UV、
单元数整除 seg 保证整圈相位、近方格子 109/114 带、回纹不上窄颈判据，
<b>3264 单元 / 17860 纹饰线段</b>贴附在曲面外侧而不回写几何。</p>
<p style="font-size:13px;margin:6px 0"><b>细化来设计（第 57 轮）</b>：
剖面 v 维按曲率非均匀加行（30→60）、内凹<b>直接写进设计态 verts</b>
成实体化切割变形、等深环由切中数加密到 12 条；
<a href="deer_refine.html">双态可切页</a>，基准态与 v58 逐点一致，
设计态 127200 顶点 / 19 件全水密 / 白组 MAE 14.103 px。</p>
<p style="font-size:13px;margin:6px 0"><b>自适应颗粒度与切割变形（第 56 轮）</b>：
按拓扑线图的三种网格语言（近方四边网／对角剖分／等深环弧面片），
把 19 件一律 30×48 升级成<a href="deer_lod.html">逐件自适应 rows×seg</a>；
判据先声明后跑，<b>63600 顶点</b>（基线 27360）、窗内切中 <b>3590</b>，
四档切割层可切，白组轮廓 MAE 14.999 px 与 v57 持平。</p>
<p style="font-size:13px;margin:6px 0"><b>骨架锚定与修剪（第 55 轮）</b>：
19 部件装配参数改由三视图量测反推的<a href="deer_skeleton.html">固定锚点表</a>驱动，
大件剖面用原图局部窗逐行半宽修剪，受限坐标下降对照原图精修后锁死；
白组轮廓 MAE <b>14.945 px</b>（上轮 29.533，改善 14.588），
接缝比仍 1.0000、刚体变换口径不变。</p>
<p style="font-size:13px;margin:6px 0"><b>分开回旋体（第 54 轮）</b>：
正/背/侧三视粗量测 → <a href="deer_parts.html">19 个独立回转体</a>
（头/身/四肢/耳/鹿角/脚/尾，各 30 点剖面 × 48 列），
7 组可分开、双轴倾角拼出鹿角弯钩；展开比与接缝比在刚体变换前后不变，
总装三视与 19 张部件角度册同源投影。</p>
<p style="font-size:13px;margin:6px 0"><b>拓扑三档（第 53 轮）</b>：
用户贴回 3 张拓扑参考图 → <a href="shouchi_topology.html">等深环 / 三角网点阵 / 贴附弧面片</a>；
外壳 1440 顶点与 v5.4 <b>逐点一致</b>，三档只是表现层、不参与任何几何计算，
三角网由同一顶点集对角剖分不新增顶点，弧面片贴附曲面外侧非开孔。</p>
<p style="font-size:13px;margin:6px 0"><b>新项目 · 触感层（第 52 轮）</b>：
用户裁决「中间不是镂空，是一个手持弧型手感磨砂」→
<a href="shouchi_matte.html">2 张重出象层 + 表面触感层专题</a>；
外壳 1440 顶点与 v5.3 <b>逐点一致、不挖孔</b>，
椭圆窗 θ±0.62 / v±0.19 内 2076 个确定性磨砂点，T 键真实开关；
三视赭色虚线标注「非镂空」，触感层不参与任何几何计算。</p>
<p style="font-size:13px;margin:6px 0"><b>象层专题（第 51 轮）</b>：
手绘草图「真言（咒）品茗杯」→ 2 张 <a href="zhenyan_cup.html">AI 成器象层</a>
→ 30 点生成推断剖面 → 1440 顶点回转网格 → <b>正/侧/俯同源三视</b>；
AI 象层只证象不立规（灰椭圆被渲染成镂空孔如实登记），
URL 只在 manifest、原始冻结图留平台标记作证、展示层同色遮罩。</p>
<p style="font-size:13px;margin:6px 0"><b>AB 第二轮（第 50 轮）</b>：
A <a href="gates.html">常态校核仪表盘</a>把三闸门四方锚放到线上
（6 份报告对账、单调历史折线、两道失败注入真跑、findings 非零即停）；
B <a href="engineering_v51_print.html">130 件判据明细册与 16 张打印 PDF</a>，
chromium 实开生成，v47/v51 图形层一字未动、新增 polyline 0。</p>
<p style="font-size:13px;margin:6px 0"><b>aB 双轨（第 49 轮）</b>：
A 外部判据常态闸门 <code>external_gate.py</code> 挂进 <code>make all</code> 收尾
（12+6 抽样重算 + 四方对账，findings 非零即停、失败注入自检）；
B 出 <a href="engineering_v51.html">16 张 v51 工程图与 130 件校核索引</a>，
含 RDP 简化轮廓对照，<b>v47 图形层一字未动、新增 polyline 0</b>。
两轨各自独立校核、不折中合并。</p>
<p style="font-size:13px;margin:6px 0"><b>外部取经（第 48 轮）</b>：
真拉 6 个外部仓库源码与许可，采纳 <a href="external.html">simplify-js 空域简化</a>
（120 组 JS 跨语言比对 0 偏差、最佳 15.0× 压缩）与
lathe 的 watertight 判据（128/128 闭合、法线朝外）；
取回未并入 3 仓、仅评估 1 仓如实登记，不假装用了。</p>
<p style="font-size:13px;margin:6px 0"><b>审核常态化（决策卡 A）</b>：
12 项独立评审从「一次性」变成 <code>make all</code> 收尾的常驻闸门，
三方对账（审核 / 权威单测 / O17 自评台账），findings 非零即停，
失败注入自检可验证闸门不假绿。</p>
<p style="font-size:13px;margin:6px 0"><b>自评推进（O17）</b>：
11 维满意度连续 34 次恒 1.0000，引擎仍反复报「突破」却 0 新资产（B100）。
新增 <a href="self_assessment.html">状态对账式缺口扫描</a>：
10 项真实对账、输入指纹、空转比（读台账、逐轮如实增长），突破有效性以
「指纹变化 + 真实新增资产」判定，空转如实记录，方向交回用户裁决。</p>
<p style="font-size:13px;margin:6px 0">v4.7：候选池 <b>53 条全闭合</b>
（v4.6 取 20 + 本轮 33）→ <b>130 器型十组 / 16 族</b>；
A 轨一次性把全谱表 / 尺寸台账 / 16 族矢量册 / 16 张工程图 / 站点谱系页
对齐到 <b>130 件 / 1408 刻度</b>；第十六次强校验派生把 130 件接进
47.76 MB 单文件可旋转主 3D 页，新增 ㉒ 档 / K 键；
⑳ 档对全部器型出真刻度（2 件实测轨标不适用）。
32 项闸门全绿、11 项单测、chromium 14 项实开断言、0 console 错误；
<b>历史下游文件与发布态逐字节一致、不改写旧判据</b>。</p>
<p style="font-size:13px;margin:6px 0">v4.6：形制第三批 —— 53 条 / 7 族候选池审计
→ 20 件新器皿（逐件出处 / 30 点剖面 / 2πr/H 展开比 / 画幅 / sha256），
registry_v46 <b>77 → 97 件九组</b>；第十五次强校验派生把 97 件接进
37 MB 单文件可旋转主 3D 页，新增 ㉑ 形制谱档 / J 键。
22 项闸门全绿、8 项单测、chromium 12 项实开断言、0 console 错误；
旧 77 件 verts 与尺寸台账逐字节不变。
<b>本站器型谱页仍为 77 件旧口径</b>，下游深度体系如实列待扩，不伪造同步。</p>
<p style="font-size:13px;margin:6px 0">v4.5：大佬审核与优化升级 ——
12 项机器可判定判据独立评审，修前留档抓出 1 critical（裁决链 G42–G46 断链）
+ 2 major（重复 G37 未解释、自指导缺裁决闭环维度），三项全修；
裁决历史 18→24 与快照同步、自指导升 11 维、审核器自身 5 处误判精确修；
修后 0 findings、13 项闸门全绿。<b>本轮不新增器型、不改画质，不宣称审美提升</b>。</p>
<p style="font-size:13px;margin:6px 0">v4.4：A 已落地，尺寸体系做第十四次
强校验派生回流 30.54 MB 单文件主 3D 页，新增 ⑳ 尺寸体系档 / V 键；
77 件尺寸台账与 825 条弧长不等距刻度进主页，外壳 verts 与构件环逐字节不变；
16 张打印版逐族实开、18 项闸门全绿、chromium 0 错误。</p>
<p style="font-size:13px;margin:6px 0">v4.3：AB 双轨独立落地 ——
A 把 6 件构件环的全域常数锚点升级为逐件可证约束锚点（来源审计如实登记无实测源、不伪造），
三处产物 sha 同步；B 在 16 张工程图上补直径尺寸线 / 器高反推 / 弧长不等距刻度与打印版索引。</p>
<p style="font-size:13px;margin:6px 0">v4.2：族谱册工程化导出，
16 张独立可分发的 SVG 矢量工程图（77 件三联三视 + 工程标注），
UV 弧长Δ 与 2 件实测剖面轨例外逐件保留；导出物是独立矢量文件、口径另立。</p>
<p style="font-size:13px;margin:6px 0">v4.1：A 已落地，6 组真实构件环以
R 附加层进入 30.52 MB 单文件可旋转 3D 主页，77 件外壳 verts 逐点不变；
18 项闸门全绿、chromium 实开 0 错误。</p>
<p style="font-size:13px;margin:6px 0">v4.0 双轨：<b>A</b> 14 条非构件类 caveat 逐项裁决
（6 件补真实环线构件、8 条由 UV 弧长口径闭合，外壳 verts 逐点不变）；
<b>B</b> 16 族矢量三视册 + 77 件 UV 弧长对照。</p>
<p style="font-size:13px;margin:6px 0">内核：单一数据源 · 忠实优先于美观 ·
可追溯 · 交付零依赖 · 校核闭环 · 参数化而非描图 · 不达目的不罢休。</p></div>

<div class="card"><h2>新聊天怎么接上</h2>
<p style="font-size:13px;margin:6px 0">clone 本仓库 → 读 <code>BOOTSTRAP.md</code>
→ <code>make all</code> → <code>make self-direct</code>。
<code>SNAPSHOT.json</code> 是 1320 文件逐项 sha256 清单；
大页与生成资产按冷存口径挂 Release，包内保留原路径、解压即复原。</p></div>

<div class="note"><b>口径如实</b>：数值按图面比例推算，非实测；
AI 生成图全标「生成推断」，非真迹；内部自评与外部锚（Chamfer／覆盖率／
接缝比／浏览器验收）分开记录；不宣称审美提升。
Fernet 密文冷备在独立私有仓，不在本站。</div>

<div class="card"><h2>本站怎么生成</h2>
<p style="font-size:12px;margin:4px 0">
<code>python3 tools/mkdocs_site.py</code> → <code>docs/index.html</code> /
<code>docs/forms.html</code> / <code>docs/.nojekyll</code>；
器型谱数据直接来自 <code>examples/v36/forms/registry_v36.json</code>，
站点零外链、无 CDN，Pages 源为 <code>main /docs</code>。</p></div>
</div>
<footer>制器尚象 · vector-replica-kit ｜ MIT ｜ 由 {GITHUB} 与 mkdocs_site.py 生成</footer>
</body></html>
"""


def forms_html(rows: list) -> str:
    # B53：registry 原始顺序按轮次追加、组是交错的；
    # 直接渲染会让同一组出现多个小标题（实测 10 个 sec / 8 组）。
    # 谱系页按「组序 → key」排序，保证每组连续、标题唯一。
    rows = sorted(rows, key=lambda x: (
        GROUP_ORDER.index(x["group"]) if x["group"] in GROUP_ORDER
        else 99, x["key"]))
    data = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
    group_opts = "".join(
        '<option value="%s">%s</option>' % (g, GROUP_LABEL[g])
        for g in GROUP_ORDER)
    fams = sorted({r["family"] for r in rows})
    fam_opts = "".join('<option value="%s">%s</option>' % (f, f)
                       for f in fams)
    return f"""<!doctype html><html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>器型谱 · 77 件 ｜ vector-replica-kit</title><style>{CSS}</style></head><body>
<header><div class="wrap"><h1>器型谱 · {len(rows)} 件</h1>
<div class="sub">八组 / {len(fams)} 族 · 经典轨 → 案例轨 → 创新轨 → 受理队列 ·
数据来自 registry_v36.json，逐件标展开比与零畸变画幅</div>
<nav><a href="index.html">← 门户</a>
<a href="decision_report.html">决策汇报</a>
<a href="{GITHUB}">仓库</a></nav></div></header>
<div class="wrap">
<div class="bar"><input id="q" placeholder="搜器型 / key / 形制特征">
<select id="grp"><option value="">全部组</option>{group_opts}</select>
<select id="fam"><option value="">全部族</option>{fam_opts}</select>
<button id="rst">重置</button><span class="sub" id="cnt"></span></div>
<div id="out"></div>
<div class="note">展开比按 <b>2πr/H</b> 口径；画幅 = 2048 / 展开比。
棱器投影差按 cos(π/n) 如实记录，不强行统一。
受理队列 11 件仍 0 升格；gen4 / gen5 为在研创新轨。
所有剖面为按形制规范写的生成推断，非逐件实测复原。</div>
</div>
<footer>vector-replica-kit · mkdocs_site.py 生成 · 零外链</footer>
<script>"use strict";
const D={data};
const $=s=>document.querySelector(s);
const GL=__GL__;
function esc(s){{return String(s==null?'—':s).replace(/[&<>"]/g,c=>
 ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}}[c]))}}
function render(){{
 const q=$("#q").value.trim().toLowerCase(),g=$("#grp").value,f=$("#fam").value;
 const F=D.filter(x=>(!g||x.group===g)&&(!f||x.family===f)&&
  (!q||(x.title+" "+x.key+" "+x.meta+" "+x.family+" "+x.cls).toLowerCase().indexOf(q)>=0));
 $("#cnt").textContent="命中 "+F.length+" / "+D.length+" 件";
 let h="",cur="";
 F.forEach(x=>{{
  if(x.group!==cur){{cur=x.group;h+='<div class="sec">'+GL[cur]+
   ' · '+F.filter(y=>y.group===cur).length+' 件</div><div id="grid">'}}
  h+='<div class="f"><h3>'+esc(x.title)+'</h3>'+
   '<div class="k">'+esc(x.key)+' · '+esc(x.gl)+' · '+esc(x.family)+
   (x.facets?' · '+x.facets+' 棱':'')+'</div>'+
   '<div class="d">展开比 <b>'+(x.ratio==null?'—':Number(x.ratio).toFixed(4))+
   '</b> · 画幅 <b>'+(x.h==null?'—':x.h)+'</b>px · '+esc(x.interp)+'</div>'+
   '<div class="d">'+esc(x.meta)+'</div>'+
   (x.caveat?'<div class="c">口径：'+esc(x.caveat)+'</div>':'')+
   '<div class="k">'+esc(x.source)+'</div></div>';
  // 每组结束由下一组 sec 前关闭
  const nxt=F[F.indexOf(x)+1];
  if(!nxt||nxt.group!==cur)h+='</div>';
 }});
 $("#out").innerHTML=h||'<div class="card">无命中</div>';
}}
$("#q").oninput=render;$("#grp").onchange=render;$("#fam").onchange=render;
$("#rst").onclick=()=>{{$("#q").value="";$("#grp").value="";$("#fam").value="";render()}};
render();
</script></body></html>
""".replace("__GL__", json.dumps(GROUP_LABEL, ensure_ascii=False))


def main() -> dict:
    rows = load_forms()
    os.makedirs(DOCS, exist_ok=True)
    idx = index_html(len(rows), len({r["family"] for r in rows}))
    forms = forms_html(rows)
    with open(os.path.join(DOCS, "index.html"), "w",
              encoding="utf-8") as f:
        f.write(idx)
    with open(os.path.join(DOCS, "forms.html"), "w",
              encoding="utf-8") as f:
        f.write(forms)
    with open(os.path.join(DOCS, ".nojekyll"), "w",
              encoding="utf-8") as f:
        f.write("")
    # 零外链自检：不得有外部 script/link/img src
    bad = []
    for name, h in (("index.html", idx), ("forms.html", forms)):
        for pat in ("<script src=", "<link rel=\"stylesheet\"",
                    "https://cdn", "<img src=\"http"):
            if pat in h:
                bad.append((name, pat))
    r = {"forms": len(rows),
         "families": len({x["family"] for x in rows}),
         "groups": len({x["group"] for x in rows}),
         "index_bytes": len(idx.encode()), "forms_bytes": len(forms.encode()),
         "nojekyll": True, "external_deps": bad}
    if bad:
        raise SystemExit("零外链自检失败：" + str(bad))
    return r


if __name__ == "__main__":
    print(json.dumps(main(), ensure_ascii=False, indent=2))
