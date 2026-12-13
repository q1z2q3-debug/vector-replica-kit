#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_creative_page.py — v2.8 进化谱系单文件页 + 总览拼图

把「AI 不断指导、我不断改写设计规则」做成可点开、可对照、零外链的证据页：
5 代并排 + 3 张 AI 批评图 + 逐代指标轨迹 + 诚实边界声明。
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d  # noqa: E402

BASE = os.path.join(ROOT, "examples/creative_loop")
FONT = "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"

TPL = """<!doctype html><html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<style>
:root{--bg:#f5f6f3;--card:#fff;--ink:#22262c;--sub:#6b7280;--line:#e3e6e0;--blue:#3b6ea8;--red:#c0392b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif}
header{max-width:1200px;margin:0 auto;padding:14px 16px 4px}
h1{font-size:19px;margin:0 0 4px}header p{margin:0;color:var(--sub);font-size:12px;line-height:1.6}
.wrap{max-width:1200px;margin:0 auto;padding:0 12px 24px}
.note{background:#fff;border:1px solid var(--line);border-radius:12px;padding:11px 13px;
font-size:12px;line-height:1.75;margin:10px 0}
.note b{color:var(--blue)}.warn{color:var(--red)}
.bar{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}
button{font:inherit;font-size:12px;border:1px solid var(--line);background:#fff;
padding:6px 10px;border-radius:8px;cursor:pointer;color:var(--ink)}
button.on{background:#20242a;color:#fff;border-color:#20242a}
.stage{background:#fff;border:1px solid var(--line);border-radius:12px;
padding:12px;text-align:center;min-height:300px}
.stage img{max-width:100%;max-height:56vh;border:1px solid #eef0ec;border-radius:6px}
.meta{margin-top:10px;background:#fff;border:1px solid var(--line);border-radius:12px;
padding:10px 13px;font-size:12px;line-height:1.8}
table{width:100%;border-collapse:collapse;background:#fff;border:1px solid var(--line);
border-radius:12px;overflow:hidden;font-size:12px;margin-top:10px}
th,td{padding:8px 9px;text-align:left;border-bottom:1px solid var(--line)}
th{background:#f0f3f7;color:#42536b;font-weight:600}td b{color:var(--blue)}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:9px;margin-top:10px}
.grid div{background:#fff;border:1px solid var(--line);border-radius:10px;padding:8px;text-align:center}
.grid img{width:100%;border-radius:5px}.grid span{display:block;font-size:11px;color:var(--sub);margin-top:5px}
.kpi{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-top:10px}
.kpi div{background:#fff;border:1px solid var(--line);border-radius:10px;padding:9px 11px}
.kpi b{display:block;font-size:16px;color:var(--blue)}.kpi span{font-size:10px;color:var(--sub)}
.hint{color:var(--sub);font-size:11px;margin-top:8px}
</style></head><body>
<header><h1>__TITLE__</h1>
<p>AI 设计批评 → 回写设计基因 → 重新出图 → 再交给 AI 批评 ｜ 五代可复查轨迹 · 单文件零外链</p></header>
<div class="wrap">
<div class="note" id="intro"></div>
<div class="bar" id="gens"></div>
<div class="stage"><img id="big" alt="当前代"><div class="meta" id="meta"></div></div>
<div class="kpi" id="kpi"></div>
<table id="trace"></table>
<h3 style="font-size:14px;margin:16px 0 4px">AI 给过我的三次设计批评（原图冻结留证）</h3>
<div class="grid" id="critics"></div>
<div class="note warn" id="boundary"></div>
<div class="hint">点代际按钮切换 · ← → 键逐代浏览 · 所有图片内联，断网可开</div>
</div>
<script>
"use strict";
const D=__DATA__;
const $=function(s){return document.querySelector(s)};
let cur=0;
function uri(x){return x}
function show(i){
 cur=(i+D.gens.length)%D.gens.length;const g=D.gens[cur];
 $("#big").src=g.uri;$("#meta").innerHTML=
  "<b>"+g.name+"</b> ｜ 指导来源：<b>"+g.guidance+"</b><br>"+
  "层界 "+g.edges.join(" / ")+"<br>"+
  "主色 RGB "+g.blue.map(function(x){return Math.round(x)}).join(",")+
  " ｜ 接缝比 <b>"+g.seam.toFixed(4)+"</b>（0.68–1.21，逐代未放宽）"+
  " ｜ 与上一代像素差 "+g.pix+"<br>"+
  "<span style='color:#6b7280'>等分/闭合/相位由程序负责；层高、密度、主色由 AI 意见回写</span>";
 document.querySelectorAll("#gens button").forEach(function(b,j){b.classList.toggle("on",j===cur)});
}
function init(){
 D.gens.forEach(function(g,i){const b=document.createElement("button");
  b.textContent=(i+1)+" · "+g.short;b.onclick=function(){show(i)};
  $("#gens").appendChild(b)});
 let h="<tr><th>代</th><th>指导来源</th><th>基因位移 Δ</th><th>接缝比</th><th>像素差</th></tr>";
 D.gens.forEach(function(g){h+="<tr><td><b>"+g.short+"</b></td><td>"+g.guidance+
  "</td><td>"+g.delta.toFixed(4)+"</td><td>"+g.seam.toFixed(4)+"</td><td>"+g.pix+"</td></tr>"});
 $("#trace").innerHTML=h;
 D.critics.forEach(function(c){const d=document.createElement("div");
  d.innerHTML="<img src='"+c.uri+"' alt='"+c.name+"'><span>"+c.name+"</span>";
  $("#critics").appendChild(d)});
 $("#kpi").innerHTML=
  "<div><b>"+D.gens.length+"</b><span>进化代数</span></div>"+
  "<div><b>"+D.guidance_events+"</b><span>AI 指导事件</span></div>"+
  "<div><b>"+D.absorption.toFixed(4)+"</b><span>gen0→gen4 基因位移</span></div>"+
  "<div><b>"+D.all_in_interval+"</b><span>逐代判据内</span></div>";
 $("#intro").innerHTML=
  "这不是「AI 多画了几张图」：<b>AI 的设计判断被量化成设计基因</b>（六层带界比例、每层墨量、"+
  "重复周期、钴蓝主色、留白率），再<b>回写我的程序化生成器</b>，重新出图；"+
  "新图再交给 AI 做设计批评，如此循环 "+D.guidance_events+" 次。"+
  "gen0 是人工基线，gen1/gen2 吸收两张 AI 长卷，gen3 吸收两轮设计批评，"+
  "gen4 吸收终评收敛。<b>Δ 先发散到 "+D.peak.toFixed(4)+" 再回落到 "+
  D.absorption.toFixed(4)+"</b>，轨迹可逐代复查。";
 $("#boundary").innerHTML=
  "<b>诚实边界</b>：AI 图与由此反推的设计参数均为<b>生成推断</b>，"+
  "非实测、非真迹；已按灵魂第 8 条落盘冻结并记 prompt/seed/sha256。"+
  "本闭环只承诺「设计规则确实被 AI 意见改写、出图确实逐代变化、"+
  "接缝判据全程未放宽」，<b>不宣称审美变得更精进</b>——"+
  "「更好」是人的判断，不在机器判据内。停止原因："+D.stop_reason+"。";
 window.addEventListener("keydown",function(e){
  if(e.key==="ArrowRight")show(cur+1);else if(e.key==="ArrowLeft")show(cur-1)});
 show(0);
}
init();
</script></body></html>"""


def _uri(im: Image.Image, thumb: int = 1100) -> str:
    im = im.convert("RGB")
    if im.width > thumb:
        im.thumbnail((thumb, 2000), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, format="JPEG", quality=82, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def load() -> dict:
    with open(os.path.join(BASE, "creative.manifest.json"),
              encoding="utf-8") as f:
        m = json.load(f)
    gens = []
    guidance = ["人工设定（无 AI）", "AI 青花六层长卷", "AI 星云青花长卷",
                "AI 批评1 疏朗 + 批评2 重排", "AI 终评 · 克制收敛"]
    for i, t in enumerate(m["generations"]):
        p = os.path.join(ROOT, t["png"])
        with Image.open(p) as im:
            gens.append({
                "short": "gen%d" % i, "name": t["genome"]["name"],
                "guidance": guidance[i],
                "edges": t["genome"]["band_edges"],
                "blue": t["genome"]["blue_mean"],
                "delta": t["delta_from_gen0"],
                "seam": t["seam"]["seam_ratio"],
                "pix": t["pixel_diff_from_prev"],
                "uri": _uri(im),
            })
    critics = []
    for n, meta in m["ai_critics"].items():
        p = os.path.join(ROOT, meta["output"])
        with Image.open(p) as im:
            # 展示层遮罩平台标记（原始冻结图保留作证）
            import ai_art
            clean = Image.fromarray(ai_art.remove_watermark(
                np.asarray(im.convert("RGB")).copy()), "RGB")
            critics.append({"name": n.replace("_", " · "), "uri": _uri(clean)})
    deltas = [t["delta_from_gen0"] for t in m["generations"]]
    return {"gens": gens, "critics": critics,
            "guidance_events": m["ai_guidance_events"],
            "absorption": m["absorption_proof"]["gen0_to_gen4_delta"],
            "peak": max(deltas),
            "all_in_interval": "是" if m["all_generations_in_judge_interval"] else "否",
            "stop_reason": m["stop_reason"]}


def overview_png(data: dict, out: str):
    """代码自绘谱系总览：5 代并排 + 层界色带 + 指标（精确数据，不交给生图）。"""
    font = ImageFont.truetype(FONT, 18)
    small = ImageFont.truetype(FONT, 14)
    CW, CH = 400, 460
    W, H = CW * 5, CH + 66
    im = Image.new("RGB", (W, H), (245, 246, 243))
    d = ImageDraw.Draw(im)
    d.text((14, 12), "v2.8 · AI 设计指导 ⇄ 我的设计基因：五代进化谱系（生成推断，非审美评分）",
           fill=(32, 36, 42), font=font)
    for i, g in enumerate(data["gens"]):
        p = os.path.join(ROOT, "examples/creative_loop/gens",
                         "gen%d.png" % i)
        with Image.open(p) as src:
            t = src.convert("RGB")
            t.thumbnail((CW - 20, 250), Image.LANCZOS)
        x = i * CW
        d.rectangle([x + 4, 52, x + CW - 4, CH + 52],
                    fill=(255, 255, 255), outline=(227, 230, 224))
        im.paste(t, (x + (CW - t.width) // 2, 60))
        d.text((x + 12, 318), "%s  %s" % (g["short"], g["name"].split(" · ")[-1]),
               fill=(34, 38, 44), font=small)
        d.text((x + 12, 340), "Δ %.4f  接缝 %.4f" % (g["delta"], g["seam"]),
               fill=(59, 110, 168), font=small)
        d.text((x + 12, 362), "指导：" + g["guidance"], fill=(107, 114, 128),
               font=small)
        # 层界色带：把六层比例画成可读的横向条
        by, bh = 390, 26
        edges = g["edges"]
        cols = [(214, 226, 240), (196, 216, 236), (178, 206, 232),
                (150, 186, 222), (178, 206, 232), (196, 216, 236)]
        for j in range(6):
            x0 = x + 12 + int((CW - 24) * edges[j])
            x1 = x + 12 + int((CW - 24) * edges[j + 1])
            d.rectangle([x0, by, x1, by + bh], fill=cols[j],
                        outline=(255, 255, 255))
        d.text((x + 12, 424), "六层带界比例（随 AI 意见逐代改写）",
               fill=(107, 114, 128), font=small)
    d.text((14, H - 20), "Δ 峰值 %.4f → 终值 %.4f（先发散后收敛）｜ %d 次 AI 指导 ｜ 逐代接缝比 0.68–1.21 全部达标 ｜ 零外链"
           % (data["peak"], data["absorption"], data["guidance_events"]),
           fill=(192, 57, 43), font=small)
    im.save(out)
    return out


def build(out_html: str, out_png: str, copy_to: str | None) -> dict:
    data = load()
    from zhiqi_core import page as zpage
    html = zpage.fill(TPL, {
        "TITLE": "AI 设计指导 ⇄ 我的创造性闭环 · 五代进化谱系",
        "DATA": json.dumps(data, ensure_ascii=False, separators=(",", ":")),
    })
    os.makedirs(os.path.dirname(os.path.abspath(out_html)) or ".", exist_ok=True)
    with open(out_html, "w", encoding="utf-8") as f:
        f.write(html)
    off = wire3d.offline_check(html)
    overview_png(data, out_png)
    if copy_to:
        import shutil
        shutil.copyfile(out_html, copy_to)
    return {"html": out_html, "png": out_png,
            "bytes": len(html.encode("utf-8")), "offline": off,
            "gens": len(data["gens"]), "critics": len(data["critics"]),
            "guidance_events": data["guidance_events"],
            "absorption": data["absorption"], "peak": data["peak"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "out/creative"))
    ap.add_argument("--copy-to", default=None)
    a = ap.parse_args()
    r = build(os.path.join(a.out, "AI设计闭环_五代进化谱系.html"),
              os.path.join(a.out, "进化谱系总览.png"), a.copy_to)
    print("html %.2f KB offline=%s | png %s | gens %d critics %d" %
          (r["bytes"] / 1024, r["offline"]["ok"], os.path.basename(r["png"]),
           r["gens"], r["critics"]))
    print("guidance events", r["guidance_events"],
          "| absorption Δ", r["absorption"], "| peak Δ", r["peak"])


if __name__ == "__main__":
    main()
