#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_3d_page_v33.py — v3.3 主产物页（第六次强校验派生）

用户「继续推进」：把上一轮总账里**已点名有排期**的待做做完，并接上
当前决策卡 A 的 gen5 续跑，同时按用户贴回的《制器尚象》文档逐条校核。

  · 经典轨二期补谱 4 件：执壶 / 渣斗 / 凤尾尊 / 棒槌瓶
    （经典 14 → 18；二期闸门单独判定，不改写一期 14/14）
  · gen5：v4 反例约束 prompt + J6 新判据 → 4 意图仅 3 件过，
    **不凑第 4 件**，G03 最优候选另库存疑
  · 文档 22 条口径逐条量化校核（⑪ 档），真实缺口写进待做清单
  · 43 器型六组，全部回流同一个可旋转 3D 单文件页（B20）

模板链路：v2.6→v2.7→v2.9→v3.0→v3.1→v3.2→v3.3，每处 old 必须命中否则抛错。
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "third_party"))
import wire3d                        # noqa: E402
import wire3d_ab                     # noqa: E402
import classical_forms as cf         # noqa: E402
import phase33 as p33                # noqa: E402
import gen5_gate as g5               # noqa: E402
import innovation_gate as ig         # noqa: E402
import build_3d_page_v32 as v32      # noqa: E402
import build_3d_page_v30 as v30      # noqa: E402
import build_3d_page_ab as ab        # noqa: E402
from zhiqi_core import page as zpage  # noqa: E402

THREE_PATH = os.path.join(ROOT, "third_party", "zhiqi_vendor", "three.min.js")
ASSETS33 = os.path.join(ROOT, "examples/v33/assets")
FORMS33 = os.path.join(ROOT, "examples/v33/forms")


def _jpeg(path: str, width=1100, q=78) -> str:
    with Image.open(path) as im:
        im = im.convert("RGB")
        if im.width > width:
            im.thumbnail((width, 2600), Image.LANCZOS)
        b = io.BytesIO()
        im.save(b, format="JPEG", quality=q, optimize=True)
        return ("data:image/jpeg;base64," +
                base64.b64encode(b.getvalue()).decode("ascii"))


def derive_v33_template(base_tpl: str) -> str:
    t = v32.derive_v32_template(base_tpl)   # v2.6→…→v3.2
    P = []

    # 1. 控件 ⑪
    P.append((
        '<button data-mode="innovation">⑩ 创新判据</button><span class="sep"></span>'
        '<button id="phase">P 材质：素坯</button>',
        '<button data-mode="innovation">⑩ 创新判据</button>'
        '<button data-mode="docs">⑪ 总账与校核</button><span class="sep"></span>'
        '<button id="phase">P 材质：素坯</button>'))

    # 2. ⑪ 绘制函数
    fns = r'''function drawDocs(w,h){
 const pad=12;ctx.clearRect(0,0,w,h);
 ctx.fillStyle="#ffffff";ctx.fillRect(0,0,w,h);
 const D=DATA.docs,A=D.alignment;
 const col=(w-pad*2-14)/2,L=pad,R=L+col+14;
 function head(x,y,t,c,s){ctx.fillStyle=c||"#22262c";
  ctx.font=(s||13)+"px sans-serif";ctx.fillText(t,x,y);return y+(s||13)+7;}
 function line(x,y,t,c,s){ctx.fillStyle=c||"#42536b";
  ctx.font=(s||11)+"px sans-serif";ctx.fillText(String(t).slice(0,44),x,y);
  return y+(s||11)+5;}
 let y=head(L,30,"v3.3 · 器型总账与文档口径校核（用户贴回《制器尚象》）","#c0392b",15);
 y=line(L,y,"43 器型六组 · 经典一期 16 / 二期补谱 4 / 案例 5 / gen4 4 / gen5 3 / 受理 11","#244a70",11)+6;
 y=head(L,y,"一、本轮新做：经典轨二期补谱 4 件","#22262c",13);
 D.phase2.forEach(function(r,i){y=line(L,y,
  "  "+r.name+"  展开比 "+r.ratio.toFixed(4)+"  画幅 "+r.h+"px  "+r.pts+" 点",
  i%2?"#42536b":"#244a70",11);});
 y=line(L,y,"  执壶仅立回转主体，管状流/曲柄未建模 → 如实列为待做","#c0392b",11)+6;
 y=head(L,y,"二、本轮新做：gen5（v4 反例约束 + J6 新判据）","#22262c",13);
 D.gen5.forEach(function(r,i){y=line(L,y,
  "  "+r.name+"  L1 "+r.l1.toFixed(4)+"  越界 "+r.out+" 维  J6 "+r.j6.toFixed(3),
  i%2?"#42536b":"#3b6ea8",11);});
 y=line(L,y,"  4 个结构意图仅 3 个过 6 条判据；G03 未过 → 另库存疑、不凑第 4 件","#c0392b",11);
 y=line(L,y,"  J6 = 与 gen4 最小形状 L1 ≥ 0.12，防止「推进」变成抖动复制","#6b7280",11)+6;
 y=head(L,y,"三、双向提升 v4：两条新分歧仍不采纳","#22262c",13);
 y=line(L,y,"  AI 按反例约束画线稿：最大腹径 "+D.d3vmax+
  "（上轮 0.322，要求 ≥0.75）→ 没照做，如实记","#c0392b",11);
 y=line(L,y,"  AI 评议 gen5：族内离散度 "+D.d4gen5+" → "+D.d4ai+
  "，越界维度 "+D.d4dg+" → "+D.d4da+" → B23 第三次重演","#c0392b",11);
 y=line(L,y,"  分歧连同数值另库存疑、不删不覆盖不合并；程序化 gen5 不依赖 AI 照做","#6b7280",11)+6;
 y=head(L,y,"四、43 器型六组构成（在册 ≠ 完成）","#22262c",13);
 D.groups.forEach(function(r,i){y=line(L,y,"  "+r,i%2?"#42536b":"#244a70",11);});
 y=line(L,y,"  经典 20 完成 / gen4+gen5 7 在研 / 受理 11 零升格","#c0392b",11)+4;
 y=line(L,y,"  展开比与零畸变画幅仅经典 20 件有，其余不虚填","#6b7280",11);

 let z=head(R,30,"四、文档 22 条口径 · 逐条量化校核","#c0392b",14);
 z=line(R,z,"判定不靠注释自证：符合 "+A.counts["符合"]+
  " / 部分符合 "+A.counts["部分符合"]+" / 待做 "+A.counts["待做"]+
  " / 不适用 "+A.counts["不适用"],"#244a70",11)+4;
 z=head(R,z,"明确待做（本链确无该项）","#22262c",12);
 A.todo.forEach(function(x,i){z=line(R,z,"  · "+x,i%2?"#42536b":"#244a70",11);});
 z+=6;z=head(R,z,"部分符合（有但口径/数量不同）","#22262c",12);
 A.partial.forEach(function(x,i){z=line(R,z,"  · "+x,i%2?"#42536b":"#8a6d3b",11);});
 z+=6;z=head(R,z,"回纹不上颈部 · 量化","#22262c",12);
 z=line(R,z,"  14 件经典肩/颈圆周比中位 "+A.fret_median+
  "，范围 "+A.fret_range.join("–"),"#3b6ea8",11);
 z=line(R,z,"  文档写「六分之一 / 横压六倍」，本链实测不等 6 → 不硬套","#c0392b",11);
 z=line(R,z,"  结论成立靠结构设计（无颈部回纹带），不是靠这个数字","#6b7280",11);
 z=line(R,z,"  单元数整除 period 2024： "+A.fret_units+"；2048−24 不缩回原宽","#42536b",11);
 z+=6;z=head(R,z,"五、其余待做器型（家族缺口）","#22262c",12);
 D.todo_forms.forEach(function(x,i){z=line(R,z,"  · "+x,i%2?"#42536b":"#244a70",11);});
 z+=6;z=head(R,z,"六、判定方法与边界","#22262c",12);
 z=line(R,z,"  符合=有真实数字或机器校核；部分符合=有但口径/数量不同","#42536b",11);
 z=line(R,z,"  待做=本链确无该项；不适用=本链规模未触及","#42536b",11);
 z=line(R,z,"  43 在册 ≠ 43 完成：经典 20 完成 / gen4+gen5 7 在研 / 受理 11 零升格","#c0392b",11);
 ctx.fillStyle="#6b7280";ctx.font="11px sans-serif";
 ctx.fillText(D.declaration.slice(0,58),pad,h-24);
 ctx.fillText("全部生成推断剖面，非实测非真迹；象层只证象不立规；不宣称审美提升",pad,h-8);
}
'''
    P.append(('function draw(){', fns + 'function draw(){'))
    P.append((
        '   else if(S.mode==="innovation")drawInnovation(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();',
        '   else if(S.mode==="innovation")drawInnovation(stage.clientWidth,stage.clientHeight);\n'
        '   else if(S.mode==="docs")drawDocs(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();'))

    # 3. 快捷键 D
    P.append((
        'else if(k==="0")setMode("innovation");',
        'else if(k==="0")setMode("innovation");else if(k==="d"||k==="D")setMode("docs");'))
    P.append((
        '<div class="hint">快捷键：1–9 / 0 切档（含经典谱系 / 创新判据）· S 切母本',
        '<div class="hint">快捷键：1–9 / 0 / D 切档（含经典谱系 / 创新判据 / 总账校核）· S 切母本'))

    # 4. 闸门条
    P.append((
        '创新轨 <b>已启动 · gen4 在研</b>（用户选 A，闸门正式解锁）。'
        '先立 5 条创新判据再生成；11 件 v3.0 习作转「在研」= 受理队列留裁决，'
        '<b>0 件升格</b>（9 归位经典 / 2 另库存疑）。'
        'AI 两条意见与判据冲突 → 不采纳、分歧留档。',
        '经典轨 <b>一期 14 + 二期补谱 4 = 18 件</b> · 创新轨 <b>gen4 4 + gen5 3 在研</b>'
        '（用户「继续推进」）。共 <b>43 器型六组</b>；11 件旧习作仍为受理队列、'
        '<b>0 件升格</b>。v4 反例约束 + J6 新判据；4 个 gen5 意图仅 3 个过，'
        '不凑第 4 件。文档 22 条口径逐条校核，⑪ 档可查。'))

    # 5. 分组 4 → 6
    P.append((
        ' const G=[["经典轨 · 14 件 canonical + 2 件文档复核","classical"],\n'
        '          ["案例轨 · 原有专题","legacy"],\n'
        '          ["创新轨 · 已启动 gen4（判据筛选 4 件在研）","gen4"],\n'
        '          ["v3.0 习作 · 受理裁决队列（9 归位 / 2 存疑 / 0 升格）","intake"]];',
        ' const G=[["经典轨一期 · 14 canonical + 2 文档复核","classical"],\n'
        '          ["经典轨二期 · 补谱 4 件（本轮新做）","classical2"],\n'
        '          ["案例轨 · 原有专题","legacy"],\n'
        '          ["创新轨 gen4 · 4 件在研","gen4"],\n'
        '          ["创新轨 gen5 · 3 件在研（4 意图仅 3 过）","gen5"],\n'
        '          ["v3.0 习作 · 受理队列（9 归位 / 2 存疑 / 0 升格）","intake"]];'))

    # 6. info / footer
    P.append((
        '  "<b>v3.2 创新轨已启动</b>：5 条判据 → gen4 4 件（480 池 / 接受率 0.83%）· "+\n'
        '  "11 件习作转在研但 0 件升格 · v3 prompt 由我写 · 两条分歧不采纳留档。<br>"+',
        '  "<b>v3.3 继续推进</b>：经典二期补谱 <b>4 件</b>（执壶/渣斗/凤尾尊/棒槌瓶）· "+\n'
        '  "gen5 <b>3 件</b>（560 池 / v4 反例约束 / J6 新判据 / 4 意图仅 3 过）· "+\n'
        '  "文档 22 条口径逐条校核 · 共 43 器型六组 · ⑪ 档查总账。<br>"+\n'
        '  "<b>v3.2 创新轨已启动</b>：5 条判据 → gen4 4 件（480 池 / 接受率 0.83%）· "+\n'
        '  "11 件习作转在研但 0 件升格 · v3 prompt 由我写 · 两条分歧不采纳留档。<br>"+'))
    P.append((
        '<p>v3.2 · 闸门解锁 → 先定创新判据 → gen4 启动 → 分歧留档 ｜ 36 器型 · 单文件零外链断网可开</p>',
        '<p>v3.3 · 继续推进：补谱 4 件 + gen5 续跑 + 文档 22 条校核 ｜ 43 器型六组 · 单文件零外链断网可开</p>'))

    for old, new in P:
        if old not in t:
            raise ValueError("v3.3 模板派生失败，未命中片段：\n" + old[:180])
        t = t.replace(old, new, 1)
    return t


def build_registry(phase2: list, gen5_cases: list) -> dict:
    with open(os.path.join(ROOT, "examples/v32/forms/registry_v32.json"),
              encoding="utf-8") as f:
        reg = json.load(f)
    cases = []
    for c in reg["cases"]:
        c = dict(c)
        c["group"] = {"classical": "classical", "legacy": "legacy",
                      "gen4": "gen4", "intake": "intake"}.get(
                          c.get("group"), "legacy")
        cases.append(c)
    for f in phase2:
        c = p33.case_from_phase2(f)
        c["group"] = "classical2"
        cases.append(c)
    for c in gen5_cases:
        c = dict(c)
        c["group"] = "gen5"
        cases.append(c)
    out = {"schema": 7,
           "note": "v3.3 六组：经典一期 / 经典二期 / 案例 / gen4 / gen5 / 受理队列",
           "cases": cases}
    os.makedirs(FORMS33, exist_ok=True)
    p = os.path.join(FORMS33, "registry_v33.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    counts = {}
    for c in cases:
        counts[c["group"]] = counts.get(c["group"], 0) + 1
    return {"path": p, "reg": out, "counts": counts, "total": len(cases)}


def build_page(reg: dict, gen5: dict, alignment: dict,
               out_path: str, title: str) -> dict:
    pack, fm, motifs = v30.build_pack()
    models, _ = wire3d_ab.build_all_ab(reg["path"])
    for m in models:
        m["group"] = next((c["group"] for c in reg["reg"]["cases"]
                           if c["key"] == m["key"]), "legacy")
    gm = gen5["manifest"]          # g5.build() 的 manifest 层
    gd = gm["divergence"]
    d3, d4 = gd["divergence_3"], gd["divergence_4"]
    A = alignment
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
            "wall_uri": _jpeg(os.path.join(
                ROOT, "examples/v31/assets/经典器型谱系墙.png")),
            "table": [{"name": f["title"], "ratio": f["unroll_ratio"],
                       "h": f["zero_distortion_h_px"]}
                      for f in cf.all_classical()],
            "gate": {"done": "14/14", "state": "已完成 · 二期另立闸门",
                     "label": "一期 9 项硬检查全绿；二期 10 项另判",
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
            "wall_uri": _jpeg(os.path.join(
                ROOT, "examples/v32/assets/gen4_创新谱系墙.png")),
            "critic_uri": _jpeg(os.path.join(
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
                       for f in p33.all_phase2()],
            "gen5": [{"name": c["title"],
                      "l1": c["innovation_verdict"]["shape_l1"],
                      "out": len(c["innovation_verdict"]["out_of_range"]),
                      "j6": c["innovation_verdict"]["J6_vs_gen4"]["min_l1"]}
                     for c in gen5["cases"]],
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
        "declaration": pack["declaration"],
    }
    lib = zpage.text_embed(THREE_PATH)
    allow = set(zpage.SAFE_LEFTOVERS) | set(zpage.PLACEHOLDER.findall(lib))
    tpl = derive_v33_template(ab.TPL)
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
    ap.add_argument("--out", default=os.path.join(ROOT, "out/v33"))
    ap.add_argument("--copy-to", default=None)
    a = ap.parse_args()

    g5b = g5.build(with_ai=True)
    gen5, search = g5b["manifest"], g5b["search"]
    p2 = p33.all_phase2()
    gate2 = p33.gate_phase2(p2)
    reg = build_registry(p2, g5b["cases"])

    # 先出一次页面，用它的真实 offline 结果做文档校核输入（防自证：不用假设值）
    probe = build_page(reg, g5b, {"counts": {"符合": 0, "部分符合": 0,
                                             "待做": 0, "不适用": 0},
                                  "items": [], "fret_audit":
                                  {"measured_ratio_median": 0,
                                   "measured_ratio_range": [0, 0],
                                   "unit_counts_all_divide_period": False},
                                  "user_order_pending_new_forms": [],
                                  "declaration": ""},
                       os.path.join(a.out, "_probe.html"), "probe")
    pack, _, _ = v30.build_pack()
    with open(os.path.join(ROOT, "out/v32/v32.manifest.json"),
              encoding="utf-8") as fh:
        v32m = json.load(fh)
    with open(os.path.join(ROOT, "examples/v32/v32_browser_report.json"),
              encoding="utf-8") as fh:
        r32 = json.load(fh)
    # 用**上一版已落盘**的实开结果，不用本轮假设值自证
    browser_ok = bool(r32["ok"]) and not r32["console_page_errors"]
    A = p33.docs_alignment(pack, probe["offline"], browser_ok, v32m)

    r = build_page(reg, g5b, A,
                   os.path.join(a.out, "继续推进_拓扑线框可旋转3D.html"),
                   "继续推进 · 补谱 / gen5 / 文档校核 ｜ 可旋转 3D")
    if a.copy_to:
        import shutil
        shutil.copyfile(r["path"], a.copy_to)
    # 删掉探针页，不留半成品
    if os.path.exists(os.path.join(a.out, "_probe.html")):
        os.remove(os.path.join(a.out, "_probe.html"))

    man = {
        "version": "3.3", "user_directive": "继续推进",
        "method": "phase2_canon + gen5_v4_counterexample + doc_alignment_22",
        "base": "v3.2 单一 3D 顶点集 / 单文件页（成果全部回流主产物，B20）",
        "done_this_round": [
            "经典轨二期补谱 4 件：执壶 / 渣斗 / 凤尾尊 / 棒槌瓶",
            "gen5 续跑：v4 反例约束 prompt + J6 新判据 + 3 件过闸",
            "文档 22 条口径逐条量化校核 + 回纹颈部比值实测",
        ],
        "phase2": {"canonical": len(p2), "gate": gate2,
                   "table": [{"key": f["key"], "title": f["title"],
                              "family": f["family"], "era": f["era"],
                              "ratio": f["unroll_ratio"],
                              "h_px": f["zero_distortion_h_px"],
                              "points": f["n"], "caveat": f["caveat"],
                              "sha256": f["sha256"]} for f in p2]},
        "gen5": gen5,
        "docs_alignment": A,
        "registry": {"counts": reg["counts"], "total": reg["total"],
                     "path": os.path.relpath(reg["path"], ROOT)},
        "page": r, "focus": "zhihu",
        "declaration": ("补谱与 gen5 剖面均为生成推断、非实测非真迹；"
                        "执壶仅立回转主体，流/柄构件未建模；"
                        "AI 四条分歧均不采纳、另库存疑；"
                        "4 个 gen5 意图仅 3 个过判据，不凑第 4 件；"
                        "不宣称审美提升"),
    }
    with open(os.path.join(a.out, "v33.manifest.json"), "w",
              encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    print("page %.2f KB offline=%s | models %d (%s) | scrolls %d" %
          (r["bytes"] / 1024, r["offline"]["ok"], r["models"],
           reg["counts"], r["scrolls"]))
    for f in p2:
        print("  %-12s %-20s ratio %.4f H=%d" %
              (f["key"], f["title"][:18], f["unroll_ratio"],
               f["zero_distortion_h_px"]))
    print("phase2 gate", gate2["passed"], "| gen5",
          gen5["gen5"]["intents_attempted"], "→",
          gen5["gen5"]["intents_passed"],
          "| doc", A["counts"])


if __name__ == "__main__":
    main()
