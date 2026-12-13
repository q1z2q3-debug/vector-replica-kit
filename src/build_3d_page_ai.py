#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_3d_page_ai.py — v2.7 单文件 3D 页（AI 生图创新轨）

不重写 400 行模板：从 `build_3d_page_ab.TPL` 派生，用**占位符强校验式
精确替换**（每个 old 必须命中，否则抛错，和仓库 page.fill() 同一纪律），
注入三条 AI 能力：
  S 母本切换：程序化六层 / AI 青花六层 / AI 星云青花（双接缝比如实显示）
  ⑤ 材质相档：4 相并排 + 轮廓偏差实测（视觉单变量 ≠ 几何零偏差）
  ⑦ 生成式器型：registry_ai 追加的 AI 反推剖面器型进同一 3D 内核

零外链：所有图片内联 data URI；溯源 URL 只在 manifest，不进成品页。
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "third_party"))
import wire3d                 # noqa: E402
import wire3d_ab              # noqa: E402
import ai_art                 # noqa: E402
import build_3d_page_ab as ab  # noqa: E402
from zhiqi_core import page as zpage  # noqa: E402

THREE_PATH = os.path.join(ROOT, "third_party", "zhiqi_vendor", "three.min.js")


def derive_template(tpl: str) -> str:
    """精确替换派生模板；每处必须命中（强校验），不静默降级。"""
    P = []
    P.append((
        '<button data-mode="unwrap">④ 展开 UV</button><span class="sep"></span>',
        '<button data-mode="unwrap">④ 展开 UV</button>'
        '<button data-mode="gallery">⑤ 材质相</button><span class="sep"></span>'
        '<button id="scroll">S 母本：AI 青花六层</button>'))
    P.append((
        ' saucer:true,drag:false,lx:0,ly:0,inner:true,tubes:true,tex:true,single:true};',
        ' saucer:true,drag:false,lx:0,ly:0,inner:true,tubes:true,tex:true,single:true,\n'
        ' scroll:"AI 青花六层"};'))
    # 贴图源改为当前母本
    P.append(('const img=new Image();img.src=DATA.pattern.data_uri;',
              'const img=new Image();img.src=DATA.scrolls[S.scroll].data_uri;'))
    P.append((' const img=new Image();img.src=DATA.pattern.data_uri;',
              ' const img=new Image();img.src=DATA.scrolls[S.scroll].data_uri;'))
    # 展开档显示当前母本的双接缝比与溯源
    P.append((
        ' const s=DATA.pattern.seam;\n ctx.fillText("首末列差 ÷ 邻列中位差 = "+s.seam_ratio.toFixed(4)+\n'
        '   "（仓库区间 0.68–1.21，1 附近即闭合）",x0,y0+uh*.78+20);',
        ' const sc=DATA.scrolls[S.scroll];\n'
        ' ctx.fillText("母本 "+S.scroll+" ｜ AI 原卷 "+sc.original_seam.seam_ratio.toFixed(4)+\n'
        '   " → 程序闭合 "+sc.seam.seam_ratio.toFixed(4)+\n'
        '   "（区间 0.68–1.21，不修饰）",x0,y0+uh*.78+20);'))
    P.append((
        ' ctx.fillText("2048 → "+c.output_width+" 宽（k="+c.k+"，strength="+c.strength+\n'
        '   "），不缩回原宽 · 画幅高 "+cur.uv.height_zero_distortion+" px 按 2πr/H 反算",\n'
        '   x0,y0+uh*.78+38);\n'
        ' ctx.fillText(DATA.pattern.kind+" · "+DATA.pattern.coldstore_note,x0,y0+uh*.78+54);',
        ' ctx.fillText("AI 写意单元 "+sc.tile.period_px+"px → 等分 "+sc.tile.unit_count+\n'
        '   " 份 × "+sc.tile.unit_width+"px ＝ "+sc.tile.output_width+\n'
        '   " 宽 · 标定 k="+sc.calibration.k+" s="+sc.calibration.strength+\n'
        '   " · 画幅高 "+cur.uv.height_zero_distortion+" px 按 2πr/H 反算",\n'
        '   x0,y0+uh*.78+38);\n'
        ' ctx.fillText("生成推断母本 · 色层分离去水印 · 非仓库真迹 · 图本体已落盘冻结",\n'
        '   x0,y0+uh*.78+54);'))
    # 新增材质相档绘制函数 + draw 分支
    P.append((
        'function draw(){\n if(S.mode==="3d"){gl.style.display="block";flat.style.display="none";render3d()}\n'
        ' else{gl.style.display="none";flat.style.display="block";drawFlat()}\n}',
        '''let GAL=[];
function galleryImgs(){
 if(GAL.length)return GAL;
 DATA.gallery.phases.forEach(function(p){const im=new Image();im.src=p.data_uri;
   im.onload=function(){if(S.mode==="gallery")drawFlat()};GAL.push(im)});
 return GAL;
}
function drawGallery(w,h){
 const ims=galleryImgs(),n=ims.length;
 const pad=14,cw=(w-pad*2)/2,ch=(h-pad*2-70)/2;
 ims.forEach(function(im,k){
   const x=pad+(k%2)*cw,y=pad+Math.floor(k/2)*ch;
   ctx.fillStyle="#ffffff";ctx.fillRect(x,y,cw-8,ch-8);
   if(im.complete&&im.naturalWidth){
     const s=Math.min((cw-20)/im.naturalWidth,(ch-42)/im.naturalHeight);
     const dw=im.naturalWidth*s,dh=im.naturalHeight*s;
     ctx.drawImage(im,x+(cw-8-dw)/2,y+4,dw,dh);
   }
   const p=DATA.gallery.phases[k];
   ctx.fillStyle="#22262c";ctx.font="13px sans-serif";
   ctx.fillText(p.name,x+8,y+ch-24);
   ctx.fillStyle="#6b7280";ctx.font="11px sans-serif";
   ctx.fillText("轮廓偏差 mean "+p.silhouette_mean_abs_dev.toFixed(4)+
     " / max "+p.silhouette_max_dev.toFixed(4),x+8,y+ch-9);
 });
 ctx.fillStyle="#22262c";ctx.font="13px sans-serif";
 ctx.fillText("一型四相 · 只换材质与装饰，视角光线写死同一后缀",pad,h-40);
 ctx.fillStyle="#c0392b";ctx.font="12px sans-serif";
 ctx.fillText(DATA.gallery.judge+" ｜ 最大偏差 "+
   DATA.gallery.max_dev_across_phases.toFixed(4),pad,h-22);
 ctx.fillStyle="#6b7280";ctx.font="11px sans-serif";
 ctx.fillText(DATA.gallery.note,pad,h-6);
}
function draw(){
 if(S.mode==="3d"){gl.style.display="block";flat.style.display="none";render3d()}
 else{gl.style.display="none";flat.style.display="block";
   if(S.mode==="gallery")drawGallery(stage.clientWidth,stage.clientHeight);
   else drawFlat();
 }
}'''))
    P.append((
        ' if(S.mode==="unwrap"){drawUnwrap(w,h);return}',
        ' if(S.mode==="gallery"){drawGallery(w,h);return}\n if(S.mode==="unwrap"){drawUnwrap(w,h);return}'))
    # KPI / info 增加 AI 口径
    P.append((
        '  "<div><b>"+DATA.pattern.seam.seam_ratio.toFixed(4)+"</b><span>纹带接缝比</span></div>"+',
        '  "<div><b>"+DATA.scrolls[S.scroll].seam.seam_ratio.toFixed(4)+"</b><span>当前母本接缝比（闭合后）</span></div>"+'))
    P.append((
        '  "<b>B 装饰层</b>：六层程序纹带，接缝比 <b>"+DATA.pattern.seam.seam_ratio.toFixed(4)+\n'
        '  "</b>（"+(DATA.pattern.seam.closed?"闭合":"未闭合")+"），UV 弧长参数化，画幅高按 2πr/H 反算。<br>"+',
        '  "<b>AI 创新层</b>：母本 <b>"+S.scroll+"</b>，AI 原卷接缝比 <b>"+\n'
        '  DATA.scrolls[S.scroll].original_seam.seam_ratio.toFixed(4)+\n'
        '  "</b>（未闭合）→ 程序等分闭合 <b>"+\n'
        '  DATA.scrolls[S.scroll].seam.seam_ratio.toFixed(4)+\n'
        '  "</b>；AI 写意单元 "+DATA.scrolls[S.scroll].tile.period_px+\n'
        '  "px 自相关定位，等分 "+DATA.scrolls[S.scroll].tile.unit_count+\n'
        '  " 份；UV 弧长参数化，画幅高按 2πr/H 反算。<br>"+\n'
        '  "材质相 4 张：轮廓最大偏差 <b>"+DATA.gallery.max_dev_across_phases.toFixed(4)+\n'
        '  "</b>（视觉单变量，不套用 3D 的 sha256 零偏差口径）。<br>"+'))
    P.append((
        '  "纹带是程序化母本，非仓库 30 卷青花真迹；GB 级真迹母本挂 Releases 冷存。</span><br>"+',
        '  "AI 图均为生成推断，prompt/seed/源 URL/sha256 记在 manifest；非实测、非真迹。'
        ' 生成物自带平台水印已由色层分离去除，否则会绕成器身纹饰。</span><br>"+'))
    P.append((
        'function setMode(m){S.mode=m;if(m==="3d")refresh3d();draw();info()}',
        'function setMode(m){S.mode=m;if(m==="3d")refresh3d();\n'
        ' if(m==="gallery")galleryImgs();draw();info()}'))
    P.append((
        ' $("#dens").onclick=function(){S.dens=S.dens%3+1;refresh3d();draw();info()};',
        ''' $("#scroll").onclick=function(){
   const ks=Object.keys(DATA.scrolls);S.scroll=ks[(ks.indexOf(S.scroll)+1)%ks.length];
   $("#scroll").textContent="S 母本："+S.scroll;refresh3d();draw();info()};
 $("#dens").onclick=function(){S.dens=S.dens%3+1;refresh3d();draw();info()};'''))
    P.append((
        '  else if(k==="4")setMode("unwrap");else if(k==="i")$("#inner").click();',
        '  else if(k==="4")setMode("unwrap");else if(k==="5")setMode("gallery");\n'
        '  else if(k==="s")$("#scroll").click();else if(k==="i")$("#inner").click();'))
    P.append((
        '<div class="hint">快捷键：1/2/3/4 切档 · I 内壁 · G 管件 · T 贴图 · M 单变量 · W 网格 · C 红线 · 空格自转 · R 重置 · V 托碟</div>',
        '<div class="hint">快捷键：1/2/3/4/5 切档（含材质相）· S 切母本 · I 内壁 · G 管件 · T 贴图 · M 单变量 · W 网格 · C 红线 · 空格自转 · R 重置 · V 托碟</div>'))
    P.append((
        '<p>A 内壁与构件实体化 ＋ B 纹饰上器 UV ｜ 单源 3D 模型 · 单变量原则 · 零外链断网可开</p>',
        '<p>v2.7 AI 生图创新：AI 写意母本 ＋ 程序等分闭合 · 一型四相材质 · 生成式新器型 ｜ 零外链断网可开</p>'))
    for old, new in P:
        if old not in tpl:
            raise ValueError("模板派生失败，未命中片段：\n" + old[:120])
        tpl = tpl.replace(old, new, 1)
    return tpl


def build_page(models: list, pack: dict, ai: dict, focus: str | None,
               title: str, out_path: str) -> dict:
    scrolls = {}
    for name, s in ai["scrolls"].items():
        scrolls[name] = {"data_uri": s["data_uri"],
                         "original_seam": s["original_seam"],
                         "seam": s["seam"], "tile": s["tile"],
                         "calibration": {"k": s["calibration"]["k"],
                                         "strength": s["calibration"]["strength"]}}
    # 第三个母本：v2.6 程序化六层（对照基准）
    prog = wire3d_ab.build_pattern_pack()
    scrolls["程序化六层"] = {
        "data_uri": prog["data_uri"],
        "original_seam": prog["seam"], "seam": prog["seam"],
        "tile": {"period_px": "—", "unit_count": "—",
                 "unit_width": "—", "output_width": prog["crop"]["output_width"]},
        "calibration": {"k": prog["crop"]["k"],
                        "strength": prog["crop"]["strength"]}}
    data = {"cases": models, "focus": focus or models[0]["key"],
            "pattern": {"data_uri": prog["data_uri"],
                        "bands": prog["bands"], "seam": prog["seam"],
                        "crop": prog["crop"], "kind": prog["kind"],
                        "coldstore_note": prog["coldstore_note"]},
            "scrolls": scrolls,
            "gallery": {k: v for k, v in ai["gallery"].items()}}
    lib = zpage.text_embed(THREE_PATH)
    allow = set(zpage.SAFE_LEFTOVERS) | set(zpage.PLACEHOLDER.findall(lib))
    tpl = derive_template(ab.TPL)
    html = zpage.fill(tpl, {
        "TITLE": title, "LIB3": lib,
        "DATA": json.dumps(data, ensure_ascii=False, separators=(",", ":")),
    }, allow=allow)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    off = wire3d.offline_check(html)
    return {"path": out_path, "bytes": len(html.encode("utf-8")),
            "offline": off, "models": len(models),
            "focus": data["focus"], "scrolls": list(scrolls)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "out/ai_art"))
    ap.add_argument("--copy-to", default=None)
    a = ap.parse_args()
    ai = ai_art.build_all_ai()
    models, pack = wire3d_ab.build_all_ab(ai["registry"])
    reports = [build_page(models, pack, ai, None,
                          "AI 生图创新 · 拓扑线框可旋转 3D",
                          os.path.join(a.out, "AI_拓扑线框可旋转3D.html"))]
    for m in models:
        if m["key"] == "ai_nebula_vase":
            reports.append(build_page([m], pack, ai, m["key"],
                                      "%s · 生成式器型" % m["title"],
                                      os.path.join(a.out, "AI_生成式器型.html")))
    # 落盘 AI 母本与对照图
    for name, s in ai["scrolls"].items():
        s["image"].save(os.path.join(a.out, "母本_%s_闭合版.jpg" % name),
                        quality=88)
        s["original_image"].save(os.path.join(a.out, "母本_%s_AI原卷.jpg" % name),
                                 quality=88)
    if a.copy_to:
        import shutil
        shutil.copyfile(reports[0]["path"], a.copy_to)
    man = {
        "version": "2.7",
        "method": "ai_generated_assets + programmatic_periodic_closure",
        "source_repo": "q1z2q3-debug/zhiqi-shangxiang @4a68f07 (MIT)",
        "provenance": ai["provenance"],
        "routes": ai["routes"],
        "scrolls": {n: {"original_seam": s["original_seam"],
                        "seam": s["seam"], "tile": s["tile"],
                        "calibration": {"k": s["calibration"]["k"],
                                        "strength": s["calibration"]["strength"],
                                        "scan_rows": len(s["calibration"]["scan_table"])},
                        "bytes": s["bytes"], "size": s["size"],
                        "blue_layer_only": s["blue_layer_only"]}
                    for n, s in ai["scrolls"].items()},
        "gallery": {"max_dev_across_phases": ai["gallery"]["max_dev_across_phases"],
                    "phases": [{k: v for k, v in p.items() if k != "data_uri"}
                               for p in ai["gallery"]["phases"]],
                    "judge": ai["gallery"]["judge"], "note": ai["gallery"]["note"],
                    "watermark": ai["gallery"]["watermark"]},
        "ai_vessel": {"profile": ai["profile"],
                      "config": ai_art.ai_vessel_config(ai["profile"])},
        "pages": reports,
        "model_count": len(models),
        "offline_all_ok": all(r["offline"]["ok"] for r in reports),
        "declaration": ("全部 AI 图为生成推断；非实测、非真迹；"
                        "图本体落盘冻结，URL 仅作溯源，不进成品页"),
    }
    with open(os.path.join(a.out, "ai.manifest.json"), "w",
              encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    for r in reports:
        print("%-36s %7.2f KB offline=%s" %
              (os.path.basename(r["path"]), r["bytes"] / 1024,
               r["offline"]["ok"]))
    for n, s in ai["scrolls"].items():
        print("母本 %-12s 原卷 %.4f → 闭合 %.4f (k=%s s=%s)" %
              (n, s["original_seam"]["seam_ratio"], s["seam"]["seam_ratio"],
               s["calibration"]["k"], s["calibration"]["strength"]))
    print("models", len(models), "| gallery max_dev",
          ai["gallery"]["max_dev_across_phases"],
          "| all offline", man["offline_all_ok"])


if __name__ == "__main__":
    main()
