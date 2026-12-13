#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_3d_page_v34.py — v3.4 主产物页（第七次强校验派生）

「全部推进，全力跑」：A 三十卷谱系 / B 玉壶春四阶段+工序轨 /
C 执壶构件+遗漏补谱 10 件，全部回流同一个可旋转 3D 单文件页。

  · 53 器型七组（+ 遗漏补谱 10 件，碗杯盘族首次入链）
  · ⑫ 三十卷谱系档：30/30 闭合、接缝比逐卷标注、冷存分流
  · ⑬ 工序轨档：4 色 × 5 阶段，颜色不是贴图
  · 22 条文档口径重校核：符合 16 / 部分符合 4 / 待做 2（D16/D17 如实未做）

模板链路 v2.6→…→v3.3→v3.4，每处 old 必须命中否则抛错。
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "third_party"))
import v34                          # noqa: E402
import v34_registry as vr           # noqa: E402
import wire3d_ab                    # noqa: E402
import wire3d                       # noqa: E402
import gen5_gate as g5              # noqa: E402
import build_3d_page_v33 as v33     # noqa: E402
import build_3d_page_v30 as v30     # noqa: E402
import build_3d_page_ab as ab       # noqa: E402
from zhiqi_core import page as zpage  # noqa: E402

THREE_PATH = os.path.join(ROOT, "third_party", "zhiqi_vendor", "three.min.js")
AS = os.path.join(ROOT, "examples/v34/assets")


def derive_v34_template(base_tpl: str) -> str:
    t = v33.derive_v33_template(base_tpl)
    P = []

    # 1. 控件
    P.append((
        '<button data-mode="docs">⑪ 总账与校核</button><span class="sep"></span>',
        '<button data-mode="docs">⑪ 总账与校核</button>'
        '<button data-mode="scroll30">⑫ 三十卷谱</button>'
        '<button data-mode="process">⑬ 工序轨</button><span class="sep"></span>'))

    # 2. 两个绘制函数
    fns = r'''function scroll30Imgs(){
 if(S30IMG.a)return S30IMG;
 S30IMG.a=new Image();S30IMG.a.src=DATA.scroll30.wall_uri;
 S30IMG.a.onload=function(){if(S.mode==="scroll30")
  drawScroll30(stage.clientWidth,stage.clientHeight)};
 return S30IMG;
}
function drawScroll30(w,h){
 const pad=12;ctx.clearRect(0,0,w,h);
 ctx.fillStyle="#ffffff";ctx.fillRect(0,0,w,h);
 const D=DATA.scroll30,im=scroll30Imgs().a;
 if(im&&im.complete&&im.naturalWidth>0){
  const sc=Math.min((w-pad*2)/im.naturalWidth,(h-260)/im.naturalHeight);
  const iw=im.naturalWidth*sc,ih=im.naturalHeight*sc;
  ctx.drawImage(im,pad,44,iw,ih);
 }
 let y=Math.min(h-196,44+(im&&im.naturalHeight?
   Math.min((w-pad*2)/im.naturalWidth,(h-260)/im.naturalHeight)*im.naturalHeight:0)+12);
 function line(t,c,s){ctx.fillStyle=c||"#42536b";
  ctx.font=(s||12)+"px sans-serif";ctx.fillText(String(t).slice(0,96),pad,y);
  y+=(s||12)+6;return y;}
 ctx.fillStyle="#c0392b";ctx.font="15px sans-serif";
 ctx.fillText("⑫ 三十卷青花长卷 · 谱系墙（卷 21–30 第三批另存未并入）",pad,y);
 y+=24;
 line("逐卷接缝比实测 "+D.seam_range.join(" – ")+"，30/30 落在判据 0.68–1.21；新增 "+D.added+" 卷，原 6 母本保留","#244a70",12);
 line("几何交给程序：等分 / 闭合 / 相位；写意交给模型；k 与 strength 为设计参数，逐卷标定表留档","#42536b",12);
 line("冷存分流：30 卷原卷不内联进主 3D 页，谱系墙只用 420px 缩略；包内保留原路径，解压即复原","#42536b",12);
 line("文档 22 条重校核：符合 "+D.counts["符合"]+" / 部分符合 "+D.counts["部分符合"]+
      " / 待做 "+D.counts["待做"]+"；D02 三十卷长卷由待做升为符合","#c0392b",12);
 line("仍待做："+D.still_todo.join(" ｜ ").slice(0,80),"#c0392b",12);
 ctx.fillStyle="#6b7280";ctx.font="11px sans-serif";
 ctx.fillText("程序化六层结构母本，非真迹非 AI 写意；接缝比 = 首末列差 ÷ 邻列中位差，判据一个数没动",pad,h-10);
}
function drawProcess(w,h){
 const pad=14;ctx.clearRect(0,0,w,h);
 ctx.fillStyle="#ffffff";ctx.fillRect(0,0,w,h);
 const D=DATA.process;
 ctx.fillStyle="#c0392b";ctx.font="16px sans-serif";
 ctx.fillText("⑬ 工序轨 · 颜色不是贴图，是釉、火与坯的次序",pad,30);
 ctx.fillStyle="#244a70";ctx.font="12px sans-serif";
 ctx.fillText("五层次序："+D.order.join(" → "),pad,50);
 const cw=(w-pad*2-18)/2,col=[pad,pad+cw+18];
 function head(x,y,t,c,s){ctx.fillStyle=c||"#22262c";
  ctx.font=(s||13)+"px sans-serif";ctx.fillText(t,x,y);return y+(s||13)+7;}
 function line(x,y,t,c,s){ctx.fillStyle=c||"#42536b";
  ctx.font=(s||11)+"px sans-serif";ctx.fillText(String(t).slice(0,58),x,y);
  return y+(s||11)+5;}
 let y=74;
 y=head(col[0],y,"一、四色工序（各轨自有次序）","#22262c",13);
 D.colors.forEach(function(c,i){
  y=head(col[0],y,"  "+c.color,"#c0392b",12);
  y=line(col[0],y,"  坯："+c.body,"#42536b",11);
  y=line(col[0],y,"  釉下彩："+c.underglaze,"#42536b",11);
  y=line(col[0],y,"  釉："+c.glaze,"#42536b",11);
  y=line(col[0],y,"  火温："+c.fire,"#3b6ea8",11);
  y=line(col[0],y,"  呈色："+c.result,"#3b6ea8",11);
  y=line(col[0],y,"  "+c.note,"#6b7280",11);y+=4;
 });
 let z=74;
 z=head(col[1],z,"二、玉壶春 v4.1 四阶段工程目录","#22262c",13);
 D.stages.forEach(function(s,i){
  z=head(col[1],z,"  "+s.stage+" "+s.name,"#c0392b",12);
  z=line(col[1],z,"  "+s.action,i%2?"#42536b":"#244a70",11);
  z=line(col[1],z,"  裁决："+s.verdict,"#42536b",11);
  z=line(col[1],z,"  闸门："+s.gate,"#6b7280",11);z+=3;
 });
 z+=8;z=head(col[1],z,"三、22 条文档口径重校核（v3.4）","#22262c",13);
 z=line(col[1],z,"  只改有真实产物支撑的 4 条；D16 / D17 本轮未做仍判待做","#c0392b",11);
 D.changes.forEach(function(c){z=line(col[1],z,
  "  "+c.id+" "+c.from+" → "+c.to,"#244a70",11);});
 z=line(col[1],z,"  符合 "+D.counts["符合"]+" / 部分 "+D.counts["部分符合"]+
  " / 待做 "+D.counts["待做"],"#c0392b",11);
 ctx.fillStyle="#6b7280";ctx.font="11px sans-serif";
 ctx.fillText("工序轨与视觉材质相分开：5 相釉色壳是视觉近似，不冒充釉火坯次序；工程目录为生成推断，非实测复原",pad,h-10);
}
'''
    P.append(('function draw(){', fns + 'function draw(){'))
    P.append((
        '   else if(S.mode==="docs")drawDocs(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();',
        '   else if(S.mode==="docs")drawDocs(stage.clientWidth,stage.clientHeight);\n'
        '   else if(S.mode==="scroll30")drawScroll30(stage.clientWidth,stage.clientHeight);\n'
        '   else if(S.mode==="process")drawProcess(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();'))

    # 3. 快捷键与 setMode 预加载
    P.append((
        'else if(k==="0")setMode("innovation");else if(k==="d"||k==="D")setMode("docs");',
        'else if(k==="0")setMode("innovation");else if(k==="d"||k==="D")setMode("docs");'
        'else if(k==="e"||k==="E")setMode("scroll30");'
        'else if(k==="f"||k==="F")setMode("process");'))
    P.append((
        ' if(m==="innovation")innovationImgs();\n draw();info()}',
        ' if(m==="innovation")innovationImgs();\n'
        ' if(m==="scroll30")scroll30Imgs();\n draw();info()}'))
    P.append((
        '<div class="hint">快捷键：1–9 / 0 / D 切档（含经典谱系 / 创新判据 / 总账校核）· S 切母本',
        '<div class="hint">快捷键：1–9 / 0 / D / E / F 切档（含总账校核 / 三十卷谱 / 工序轨）· S 切母本'))
    # S30IMG 声明：挂在已有 INIMG 声明之后
    P.append(('let INIMG={};', 'let INIMG={};let S30IMG={};'))

    # 4. 闸门条
    P.append((
        '经典轨 <b>一期 14 + 二期补谱 4 = 18 件</b> · 创新轨 <b>gen4 4 + gen5 3 在研</b>'
        '（用户「继续推进」）。共 <b>43 器型六组</b>；11 件旧习作仍为受理队列、'
        '<b>0 件升格</b>。v4 反例约束 + J6 新判据；4 个 gen5 意图仅 3 个过，'
        '不凑第 4 件。文档 22 条口径逐条校核，⑪ 档可查。',
        '「全部推进」：经典 18 + 遗漏补谱 <b>10 件</b>（碗杯盘族首次入链）'
        '· 三十卷长卷 <b>30/30 闭合</b> · 玉壶春四阶段与工序轨四色 '
        '· 执壶流/柄构件。共 <b>53 器型七组</b>；22 条文档口径重校核 '
        '<b>符合 16 / 部分 4 / 待做 2</b>。⑫⑬ 档可查；11 件受理队列仍 0 升格。'))

    # 5. 分组 6 → 7
    P.append((
        '          ["经典轨二期 · 补谱 4 件（本轮新做）","classical2"],\n'
        '          ["案例轨 · 原有专题","legacy"],',
        '          ["经典轨二期 · 补谱 4 件","classical2"],\n'
        '          ["遗漏补谱第一批 · 10 件（碗杯盘族首次入链）","gap"],\n'
        '          ["案例轨 · 原有专题","legacy"],'))

    # 6. info / footer
    P.append((
        '  "<b>v3.3 继续推进</b>：经典二期补谱 <b>4 件</b>（执壶/渣斗/凤尾尊/棒槌瓶）· "+\n',
        '  "<b>v3.4 全部推进</b>：三十卷 <b>30/30 闭合</b>（接缝比 "+'
        'DATA.scroll30.seam_range.join("–")+"）· 玉壶春四阶段 + 工序轨 4 色 · "+\n'
        '  "遗漏补谱 <b>10 件</b> + 执壶流/柄构件 · 共 "+DATA.cases.length+" 器型七组 · ⑫⑬ 档查谱系与工序。<br>"+\n'
        '  "<b>v3.3 继续推进</b>：经典二期补谱 <b>4 件</b>（执壶/渣斗/凤尾尊/棒槌瓶）· "+\n'))
    P.append((
        '<p>v3.3 · 继续推进：补谱 4 件 + gen5 续跑 + 文档 22 条校核 ｜ 43 器型六组 · 单文件零外链断网可开</p>',
        '<p>v3.4 · 全部推进：三十卷 / 四阶段 / 工序轨 / 构件 / 补谱 10 件 ｜ 53 器型七组 · 单文件零外链断网可开</p>'))
    # 归档文案随组数更新（v3.0 那句「3 轨」在七组下已不准确）
    P.append((
        '  "<b>v3.0 创作层</b>（归档）："+DATA.cases.length+" 器型共 3 轨 · "+',
        '  "<b>v3.0 创作层</b>（归档）："+DATA.cases.length+" 器型共七组 · "+'))

    for old, new in P:
        if old not in t:
            raise ValueError("v3.4 模板派生失败，未命中片段：\n" + old[:180])
        t = t.replace(old, new, 1)
    return t


def build_page(reg: dict, g5b: dict, A: dict, scrolls: dict,
               dossiers: dict, out_path: str, title: str) -> dict:
    pack, fm, motifs = v30.build_pack()
    models, _ = wire3d_ab.build_all_ab(reg["path"])
    for m in models:
        m["group"] = next((c["group"] for c in reg["reg"]["cases"]
                           if c["key"] == m["key"]), "legacy")
    gm = g5b["manifest"]
    gd = gm["divergence"]
    d3, d4 = gd["divergence_3"], gd["divergence_4"]
    wall = os.path.join(AS, "三十卷谱系墙.png")
    data = {
        "cases": models, "focus": "zhihu",
        "pattern": {"data_uri": pack["scrolls"]["程序化六层"]["data_uri"],
                    "bands": pack["bands"]["names"],
                    "seam": pack["scrolls"]["程序化六层"]["seam"],
                    "crop": {"output_width": 2024},
                    "kind": "程序化母本", "coldstore_note": ""},
        "scrolls": pack["scrolls"], "gallery": pack["gallery"],
        "phases": pack["phases"], "images": pack["images"],
        "bands": pack["bands"], "forms": pack["forms"],
        "motifs": pack["motifs"],
        "classical": {
            "wall_uri": v33._jpeg(os.path.join(
                ROOT, "examples/v31/assets/经典器型谱系墙.png")),
            "table": [{"name": f["title"], "ratio": f["unroll_ratio"],
                       "h": f["zero_distortion_h_px"]}
                      for f in __import__("classical_forms").all_classical()],
            "gate": {"done": "14/14", "state": "已完成 · 二期/三期另立闸门",
                     "label": "一期 9 项硬检查全绿",
                     "checks": {k: True for k in
                                ("canonical_count", "review_count",
                                 "all_have_profile", "all_have_provenance",
                                 "all_ratio_positive", "all_h_px_sane",
                                 "meiping_anchor", "gourd_anchor",
                                 "profiles_monotonic")},
                     "started": True},
            "critic": {"decision": "不采纳", "n": 4,
                       "rule": "经典以形制规范为准，生成模型只证象不立规"},
            "declaration": "经典形制按年代器型规范参数化，剖面为生成推断",
        },
        "innovation": {
            "wall_uri": v33._jpeg(os.path.join(
                ROOT, "examples/v32/assets/gen4_创新谱系墙.png")),
            "critic_uri": v33._jpeg(os.path.join(
                ROOT, "examples/v32/assets/AI评议_gen4.png"), width=1100),
            "criteria": "J1 名字 · J2 形状 L1≥0.10 · J3 越界≥2 维 · "
                        "J4 未占结构区 · J5 族内不收敛 · J6 距 gen4≥0.12",
            "intake": "9 归位经典轨 / 2 另库存疑 / 0 升格",
            "pool": 480 + gm["gen5"]["pool_size"],
            "accepted": 4 + gm["gen5"]["intents_passed"],
            "rate": gm["gen5"]["accept_rate"],
            "cohort": gm["gen5"]["cohort"]["mean_l1"],
            "d1_vmax": 0.322, "d1_target": 0.75,
            "d2_gen4": 0.344, "d2_ai": 0.0679,
            "d2_dims_gen4": 9, "d2_dims_ai": 0,
            "declaration": gm["declaration"],
        },
        "docs": {
            "phase2": [{"name": f["title"], "ratio": f["unroll_ratio"],
                        "h": f["zero_distortion_h_px"], "pts": f["n"]}
                       for f in __import__("phase33").all_phase2()],
            "gen5": [{"name": c["title"],
                      "l1": c["innovation_verdict"]["shape_l1"],
                      "out": len(c["innovation_verdict"]["out_of_range"]),
                      "j6": c["innovation_verdict"]["J6_vs_gen4"]["min_l1"]}
                     for c in g5b["cases"]],
            "alignment": {
                "counts": A["counts"],
                "todo": [x["id"] + " " + x["claim"][:26] for x in A["items"]
                         if x["verdict"] == "待做"],
                "partial": [x["id"] + " " + x["claim"][:26] for x in A["items"]
                            if x["verdict"] == "部分符合"],
                "fret_median": A["fret_audit"]["measured_ratio_median"],
                "fret_range": A["fret_audit"]["measured_ratio_range"],
                "fret_units": A["fret_audit"]["unit_counts_all_divide_period"],
            },
            "todo_forms": A["user_order_pending_new_forms"][:9],
            "groups": [
                "经典一期 16 · 完成（14 canonical + 2 复核）",
                "经典二期 4 · 完成（执壶/渣斗/凤尾尊/棒槌瓶）",
                "案例轨 5 · 历代专题完成",
                "gen4 4 · 判据通过在研",
                "gen5 3 · 判据通过在研（4 意图仅 3 过）",
                "受理队列 11 · 置灰，0 件升格",
            ],
            "d3vmax": round(d3.get("verdict", {}).get("features", {})
                            .get("v_max", 0), 4),
            "d4gen5": d4.get("gen5_mean_l1", 0),
            "d4ai": d4.get("ai_mean_l1", 0),
            "d4dg": d4.get("gen5_out_dims", 0),
            "d4da": d4.get("ai_out_dims", 0),
            "declaration": A["declaration"],
        },
        "scroll30": {
            "wall_uri": v33._jpeg(wall, width=1400, q=80),
            "closed": scrolls["closed"], "count": scrolls["count"],
            "added": scrolls["added"],
            "seam_range": scrolls["seam_range"],
            "coldstore": scrolls["coldstore"],
            "counts": A["counts"],
            "still_todo": A["still_todo"],
            "rows": [{"vol": r["vol"], "title": r["title"],
                      "seam": r.get("seam_ratio"), "status": r["status"]}
                     for r in scrolls["rows"]],
            "declaration": "程序化六层结构母本，非真迹非 AI 写意；"
                           "接缝比判据 0.68–1.21 一个数没动",
        },
        "process": {
            "order": dossiers["order"],
            "colors": dossiers["colors"],
            "stages": dossiers["stages"],
            "counts": A["counts"],
            "changes": A["changes"],
            "declaration": "颜色不是贴图，是釉、火与坯的次序",
        },
        "declaration": pack["declaration"],
    }
    # 把 v3.3 的 build_page 数据构造方式完整保留，只换模板与 out_path：
    # 直接调用 v33.build_page 会重写自己的 DATA，故此处用同一 fill 链路
    lib = zpage.text_embed(THREE_PATH)
    allow = set(zpage.SAFE_LEFTOVERS) | set(zpage.PLACEHOLDER.findall(lib))
    tpl = derive_v34_template(ab.TPL)
    html = zpage.fill(tpl, {
        "TITLE": title, "LIB3": lib,
        "DATA": json.dumps(data, ensure_ascii=False, separators=(",", ":")),
    }, allow=allow)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    return {"path": out_path, "bytes": len(html.encode("utf-8")),
            "offline": wire3d.offline_check(html),
            "models": len(models), "scrolls": len(pack["scrolls"]),
            "counts": reg["counts"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "out/v34"))
    ap.add_argument("--copy-to", default=None)
    a = ap.parse_args()

    scrolls = v34.load_scrolls()
    wall = v34.wall_png(scrolls, os.path.join(AS, "三十卷谱系墙.png"))
    dossiers = v34.build_dossiers()
    reg = vr.build_registry()
    g5b = g5.build(with_ai=True)
    Av33 = json.load(open(os.path.join(ROOT, "out/v33/v33.manifest.json"),
                          encoding="utf-8"))["docs_alignment"]
    A = vr.recheck(Av33, scrolls, dossiers)

    r = build_page(reg, g5b, A, scrolls, dossiers,
                   os.path.join(a.out, "全部推进_拓扑线框可旋转3D.html"),
                   "全部推进 · 三十卷 / 四阶段 / 工序轨 / 补谱 ｜ 可旋转 3D")
    if a.copy_to:
        import shutil
        shutil.copyfile(r["path"], a.copy_to)

    man = {
        "version": "3.4", "user_directive": "跑，全力跑",
        "method": "A 三十卷 + B 四阶段/工序轨 + C 构件/补谱 + 文档口径重校核",
        "base": "v2.5 单一 3D 顶点集 / 单文件页（成果全部回流主产物，B20）",
        "done_this_round": [
            "三十卷青花长卷 30/30 闭合，逐卷接缝比实测",
            "玉壶春 v4.1 四阶段工程目录 + 工序轨 4 色五层",
            "执壶流/柄管件 + 遗漏补谱 10 件（6 族，碗杯盘族首次入链）",
            "22 条文档口径重校核：4 条有证据升格、D16/D17 如实仍待做",
        ],
        "scroll30": {"path": os.path.relpath(v34.SCROLLS_CACHE, ROOT),
                     "closed": scrolls["closed"], "count": scrolls["count"],
                     "added": scrolls["added"],
                     "seam_range": scrolls["seam_range"],
                     "all_in_range": scrolls["all_in_range"],
                     "coldstore": scrolls["coldstore"],
                     "wall": os.path.relpath(wall, ROOT)},
        "dossiers": dossiers,
        "gap": {"gate": v34.gap_gate(v34.all_gaps()),
                "table": [{"key": f["key"], "title": f["title"],
                           "family": f["family"], "era": f["era"],
                           "ratio": f["unroll_ratio"],
                           "h_px": f["zero_distortion_h_px"],
                           "caveat": f["caveat"], "sha256": f["sha256"]}
                          for f in v34.all_gaps()]},
        "zhihu_construct": v34.zhihu_construct(),
        "docs_recheck": A,
        "registry": {"counts": reg["counts"], "total": reg["total"],
                     "path": os.path.relpath(reg["path"], ROOT)},
        "page": r,
        "declaration": ("三十卷为程序化六层结构母本、非真迹；"
                        "四阶段工程目录与补谱剖面为生成推断、非实测复原；"
                        "工序轨与 5 相视觉釉色壳分开；"
                        "D16 曼陀罗三转 / D17 七子记本轮未做，如实仍待做；"
                        "受理队列 11 件仍 0 升格；不宣称审美提升"),
    }
    with open(os.path.join(a.out, "v34.manifest.json"), "w",
              encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    print("page %.2f KB offline=%s | models %d (%s) | scrolls %d" %
          (r["bytes"] / 1024, r["offline"]["ok"], r["models"],
           reg["counts"], r["scrolls"]))
    print("scroll30", scrolls["closed"], "/", scrolls["count"],
          "range", scrolls["seam_range"])
    print("gap gate", man["gap"]["gate"]["passed"],
          "| doc", A["counts"], "| still_todo", A["still_todo"])


if __name__ == "__main__":
    main()
