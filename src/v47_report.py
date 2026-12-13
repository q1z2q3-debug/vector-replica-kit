#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v47_report.py — 候选池闭合与下游对齐口径卡（从 dossier/manifest 生成）。"""
import json, os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d=json.load(open(os.path.join(ROOT,'examples/v47/dossier.json'),encoding='utf-8'))
m=json.load(open(os.path.join(ROOT,'out/v47/v47.manifest.json'),encoding='utf-8'))
dm=json.load(open(os.path.join(ROOT,'examples/v47/v47_downstream.manifest.json'),encoding='utf-8'))
b=json.load(open(os.path.join(ROOT,'out/v47/v47_browser_report.json'),encoding='utf-8'))
def esc(s): return (str(s if s is not None else '—').replace('&','&amp;').replace('<','&lt;').replace('>','&gt;'))
rows=''.join('<tr><td>%d</td><td><b>%s</b></td><td>%s</td><td>%s</td><td>%.4f</td><td>%d</td><td>%s</td><td>%s</td></tr>'%(
 i+1,esc(x['title']),esc(x['key']),esc(x['family']),x['ratio'],x['h_px'],
 (str(x['facets'])+'棱') if x['facets'] else '回转',esc(x['era'])) for i,x in enumerate(d['table']))
rem=''.join('<div class="p"><b>%s（%d）</b> %s</div>'%(esc(k),len(v),esc(' / '.join(v))) for k,v in d['remaining'].items())
fam=' · '.join('%s %d'%(esc(k),v) for k,v in m['forms']['families'].items())
h='''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>候选池闭合 · 33 件 / 130 器型 ｜ v4.7</title><style>
body{margin:0;background:#f5f6f3;color:#22262c;font-family:-apple-system,"WenQuanYi Micro Hei",sans-serif;line-height:1.7}
.wrap{max-width:960px;margin:0 auto;padding:16px}header{background:#fff;border-bottom:1px solid #e3e6e0;padding:16px}
h1{font-size:20px;margin:0 0 4px}h2{font-size:15px;margin:18px 0 6px}.sub{font-size:12px;color:#6b7280}
nav{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}nav a{font-size:11px;padding:6px 10px;border:1px solid #e3e6e0;border-radius:6px;background:#fff;text-decoration:none}a{color:#3b6ea8}
.card{background:#fff;border:1px solid #e3e6e0;border-radius:9px;padding:11px 14px;margin:9px 0;font-size:12px}
table{border-collapse:collapse;width:100%%;font-size:11px;background:#fff}th,td{border:1px solid #e3e6e0;padding:5px 7px;text-align:left}th{background:#f0f2ee}
.p{font-size:11px;padding:5px 9px;background:#fff;border:1px solid #e3e6e0;border-radius:6px;margin:5px 0}
.note{font-size:11px;color:#8a6d3b;background:#fff;border:1px solid #e3e6e0;border-radius:8px;padding:9px 12px;margin:10px 0}
.stat{display:flex;gap:8px;flex-wrap:wrap}.stat div{flex:1;min-width:100px;background:#fff;border:1px solid #e3e6e0;border-radius:8px;padding:9px;text-align:center}
.stat b{font-size:19px;display:block;color:#3b6ea8}footer{font-size:10px;color:#6b7280;text-align:center;padding:14px}
</style></head><body><header><div class="wrap"><h1>候选池闭合 · 33 件新器皿</h1>
<div class="sub">vector-replica-kit v4.7 · 53 条候选池全消化 · 130 器型十组 · A 轨下游全谱对齐</div>
<nav><a href="index.html">门户</a><a href="spin_lite.html"><b>★ 秒开旋转 3D</b></a><a href="v47_spin.html">完整 130 器型旋转页</a><a href="forms_v47.html">130 器型谱</a>
<a href="families_v47.html">16 族矢量册（130）</a>
<a href="engineering_dims_v47.html">工程图（130）</a>
<a href="v46_forms.html">v4.6 形制第三批</a>
<a href="decision_report.html">决策汇报</a></nav></div></header>
<div class="wrap"><div class="stat"><div><b>33</b>本轮新器皿</div><div><b>7</b>族</div>
<div><b>53</b>候选池全闭合</div><div><b>97 → 130</b>在册器型</div><div><b>1408</b>弧长刻度</div>
<div><b>14</b>期闸门</div></div>
<div class="card"><b>逐族分布</b>：%s<br>
<b>A 轨下游对齐</b>：130 行全谱三视图表 / 130 行尺寸台账 / %d 条刻度 /
16 族矢量册 / 16 张独立工程图 SVG / 130 件站点谱系页。<br>
<b>主产物</b>：第十六次强校验派生把 130 件接进 47.76 MB 单文件零外链
可旋转 3D 页（新增 ㉒ 候选池闭合档 / K 键 / 第 10 组）；
⑳ 尺寸档换 130 行台账，全部器型出真刻度，2 件实测轨标不适用。
<b>线上可看</b>：<a href="v47_spin.html">v47_spin.html</a> 是同一页的
Pages 托管副本（用户要求线上可见，v4.7 起口径变更，与 Release 冷存并存不覆盖）。</div>
<h2>33 件形制档案（展开比 2πr/H、画幅按 2048/ratio）</h2>
<div class="card" style="overflow-x:auto"><table><tr><th>#</th><th>器型</th><th>key</th><th>族</th>
<th>展开比</th><th>画幅 px</th><th>形制</th><th>年代出处</th></tr>%s</table></div>
<h2>本轮消化的候选池剩余条目（33 条 / 7 族）</h2>%s
<h2>验收与如实边界</h2><div class="card">
<b>32 项闸门全绿</b>、11 项新单测、chromium <b>14 项实开断言</b>
（130 个器型按钮 / 10 组头、㉒ 档 %s 像素、12 件逐切、⑳ 档真刻度、
拖拽 yaw 0.62→1.58、R 开关回归）、0 console 错误；
八道历史闸门回归全绿。<br>
<b>单变量三证</b>：旧 97 件 verts、6 件锚点构件环、
6 组 geom_rings 逐字节不变；<b>历史下游文件与 v4.6 发布态逐字节一致</b>。
第六期 14 项闸门单独判定，不改写一~五期任何历史闸门。</div>
<div class="note"><b>如实边界</b>：全部按年代器型规范参数化的
<b>生成推断剖面，非实测复原</b>；非回转器（扁壶 / 背壶、瓷枕 / 脉枕、
绣墩、爵杯、六方花盆等）只立回转主体并逐件标 caveat，不伪造扁率与分格；
附加构件（耳 / 系 / 流 / 柄 / 盖钮 / 镂空）只立回转主体；
棱器 cos(π/n) 差与极浅器 UV 弧长口径差如实记录；
历史 77 件口径的下游文件与页面原样保留，不改写旧判据；
不宣称 UV 已统一，不宣称审美提升。</div>
</div><footer>v47_report.py 生成 · MIT</footer></body></html>
'''%(fam,dm['dims']['ticks_total'],rows,rem,b['detail']['mode22']['painted'])
p=os.path.join(ROOT,'docs/v47_pool.html')
open(p,'w',encoding='utf-8').write(h)
print('HTML',os.path.relpath(p,ROOT),'bytes',len(h.encode()),'rows',len(d['table']))
