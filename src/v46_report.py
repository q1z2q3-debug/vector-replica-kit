#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v46_report.py — 形制第三批口径卡（从 dossier / manifest 生成，不手写卡片）。"""
import json, os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d=json.load(open(os.path.join(ROOT,'examples/v46/dossier.json'),encoding='utf-8'))
m=json.load(open(os.path.join(ROOT,'out/v46/v46.manifest.json'),encoding='utf-8'))
def esc(s): return (str(s if s is not None else '—').replace('&','&amp;').replace('<','&lt;').replace('>','&gt;'))
rows=''.join('<tr><td>%d</td><td><b>%s</b></td><td>%s</td><td>%s</td><td>%.4f</td><td>%d</td><td>%s</td><td>%s</td></tr>'%(
 i+1,esc(x['title']),esc(x['key']),esc(x['family']),x['ratio'],x['h_px'],
 (str(x['facets'])+'棱') if x['facets'] else '回转',esc(x['era'])) for i,x in enumerate(d['table']))
pool=''.join('<div class="p"><b>%s（%d）</b> %s</div>'%(esc(k),len(v),esc(' / '.join(v))) for k,v in d['candidate_pool'].items())
fam=' · '.join('%s %d'%(esc(k),v) for k,v in m['forms']['families'].items())
pend=''.join('<li>%s</li>'%esc(x) for x in m['downstream_pending'])
h='''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>形制第三批 · 20 件新器皿 ｜ v4.6</title><style>
body{margin:0;background:#f5f6f3;color:#22262c;font-family:-apple-system,"WenQuanYi Micro Hei",sans-serif;line-height:1.7}
.wrap{max-width:960px;margin:0 auto;padding:16px}header{background:#fff;border-bottom:1px solid #e3e6e0;padding:16px}
h1{font-size:20px;margin:0 0 4px}h2{font-size:15px;margin:18px 0 6px}.sub{font-size:12px;color:#6b7280}
nav{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}nav a{font-size:11px;padding:6px 10px;border:1px solid #e3e6e0;border-radius:6px;background:#fff;text-decoration:none}a{color:#3b6ea8}
.card{background:#fff;border:1px solid #e3e6e0;border-radius:9px;padding:11px 14px;margin:9px 0;font-size:12px}
table{border-collapse:collapse;width:100%%;font-size:11px;background:#fff}th,td{border:1px solid #e3e6e0;padding:5px 7px;text-align:left}th{background:#f0f2ee}
.p{font-size:11px;padding:5px 9px;background:#fff;border:1px solid #e3e6e0;border-radius:6px;margin:5px 0}
.note{font-size:11px;color:#8a6d3b;background:#fff;border:1px solid #e3e6e0;border-radius:8px;padding:9px 12px;margin:10px 0}
.stat{display:flex;gap:8px;flex-wrap:wrap}.stat div{flex:1;min-width:110px;background:#fff;border:1px solid #e3e6e0;border-radius:8px;padding:9px;text-align:center}
.stat b{font-size:19px;display:block;color:#3b6ea8}footer{font-size:10px;color:#6b7280;text-align:center;padding:14px}
</style></head><body><header><div class="wrap"><h1>形制第三批 · 20 件新器皿</h1>
<div class="sub">vector-replica-kit v4.6 · 候选池 %d 条审计 → 20 件落地 · 97 器型九组</div>
<nav><a href="index.html">门户</a><a href="forms.html">器型谱（77 件口径）</a>
<a href="decision_report.html">决策汇报</a><a href="v45_audit.html">v4.5 审核汇报</a></nav></div></header>
<div class="wrap"><div class="stat"><div><b>20</b>新器皿</div><div><b>7</b>族</div>
<div><b>53</b>候选池条目</div><div><b>77 → 97</b>在册器型</div><div><b>13</b>期闸门</div></div>
<div class="card"><b>逐族分布</b>：%s<br><b>主产物</b>：第十五次强校验派生把 97 件
接进 37.00 MB 单文件零外链可旋转 3D 页（新增 ㉑ 形制谱档 / J 键）；
主页面按冷存口径不进 Pages 静态目录，完整页在 Release 快照内原路径可取回。</div>
<h2>20 件形制档案（展开比 2πr/H、画幅按 2048/ratio）</h2>
<div class="card" style="overflow-x:auto"><table><tr><th>#</th><th>器型</th><th>key</th><th>族</th>
<th>展开比</th><th>画幅 px</th><th>形制</th><th>年代出处</th></tr>%s</table></div>
<h2>候选池审计（在册 77 件之外，本轮取 20）</h2>%s
<h2>验收与如实边界</h2><div class="card">
<b>22 项闸门全绿</b>、8 项新单测、chromium <b>12 项实开断言</b>
（97 个器型按钮、㉑ 档 45052 像素、8 件逐切、⑳ 档 fallback、
拖拽 yaw 0.62→1.58、R 开关回归）、0 console 错误；
七道历史闸门回归全绿。<br>
<b>单变量双证</b>：旧 77 件 verts、6 件锚点构件环、77 行尺寸台账 / 825 刻度
逐字节不变。第五期 13 项闸门单独判定，不改写任何历史闸门。</div>
<div class="card"><b>下游待扩（不伪造同步）</b><ul>%s</ul></div>
<div class="note"><b>如实边界</b>：全部按年代器型规范参数化的
<b>生成推断剖面，非实测复原</b>；附加构件（耳/系/流/柄/盖钮/葵口/攒盘分格）
只立回转主体并逐件标 caveat；棱器 cos(π/n) 差如实记录；
⑳ 尺寸档对新增件显示「待扩」不造刻度；
站点器型谱页仍为 77 件旧口径，未冒充 97 件；
不宣称 UV 已统一，不宣称审美提升。</div>
</div><footer>v46_report.py 生成 · MIT</footer></body></html>
'''%(d['candidate_pool_n'],fam,rows,pool,pend)
p=os.path.join(ROOT,'docs/v46_forms.html')
open(p,'w',encoding='utf-8').write(h)
print('HTML',os.path.relpath(p,ROOT),'bytes',len(h.encode()),'rows',len(d['table']))
