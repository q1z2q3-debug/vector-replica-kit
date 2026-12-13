#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_3d_page_v36.py — v3.6 主产物页（第九次强校验派生）

「全部跑」：把上一轮遗漏审计里**剩余的器型**全部补谱后回流主产物。
  · 第二批 24 件 / 7 族（碗杯盘族补成整族 7 件）
  · 77 器型八组，全在同一可旋转 3D 单文件页
  · ⑮ 器型总谱档：24 件轮廓 + 族统计 + 非器型缺口如实登记
  · 四期闸门单独判定，一/二/三期闸门与旧 53 件 profile 逐点不变

模板链路 v2.6→…→v3.5→v3.6，每处 old 必须命中否则抛错。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "third_party"))
import wire3d                         # noqa: E402
import wire3d_ab                      # noqa: E402
import v36                            # noqa: E402
import v34                            # noqa: E402
import build_3d_page_v35 as b35       # noqa: E402
import build_3d_page_ab as ab         # noqa: E402
from zhiqi_core import page as zpage   # noqa: E402

THREE_PATH = os.path.join(ROOT, "third_party", "zhiqi_vendor", "three.min.js")
REG36 = os.path.join(ROOT, "examples/v36/forms/registry_v36.json")


def derive_v36_template(base_tpl: str) -> str:
    t = b35.derive_v35_template(base_tpl)
    P = []

    # 1. 控件 ⑮
    P.append((
        '<button data-mode="mandala">⑭ 母本与七角度</button><span class="sep"></span>',
        '<button data-mode="mandala">⑭ 母本与七角度</button>'
        '<button data-mode="atlas">⑮ 器型总谱</button><span class="sep"></span>'))

    # 2. ⑮ 绘制函数（轮廓由 DATA.atlas.profiles 代码自绘，不用位图）
    fns = r'''function drawAtlas(w,h){
 const D=DATA.atlas,pad=12;ctx.clearRect(0,0,w,h);
 ctx.fillStyle="#ffffff";ctx.fillRect(0,0,w,h);
 ctx.fillStyle="#c0392b";ctx.font="16px sans-serif";
 ctx.fillText("⑮ 器型总谱 · 遗漏补谱第二批 24 件 / 7 族",pad,28);
 ctx.fillStyle="#244a70";ctx.font="12px sans-serif";
 ctx.fillText("四期闸门 "+D.gate.checks_n+" 项全绿；77 器型八组；旧 53 件 profile 逐点不变",
              pad,48);
 ctx.fillStyle="#6b7280";ctx.font="11px sans-serif";
 ctx.fillText(D.declaration.slice(0,96),pad,66);
 const cols=8,rows=3,gap=6,cw=(w-pad*2-gap*(cols-1))/cols,
       top=80,ch=Math.min((h-top-205)/rows,104);
 D.forms.forEach(function(f,i){
  var c=i%cols,r=Math.floor(i/cols),x=pad+c*(cw+gap),y=top+r*(ch+22);
  ctx.fillStyle="#ffffff";ctx.fillRect(x,y,cw,ch);
  ctx.strokeStyle="#e8eae5";ctx.strokeRect(x,y,cw,ch);
  var pr=f.profile,cx=x+cw/2,hh=ch-20,rm=1;
  pr.forEach(function(q){if(q[1]>rm)rm=q[1]});
  var sc=Math.min((cw-18)/(2*rm),hh),L=[],R=[];
  pr.forEach(function(q){L.push([cx-q[1]*sc,y+8+q[0]*hh]);
                          R.push([cx+q[1]*sc,y+8+q[0]*hh])});
  ctx.beginPath();ctx.moveTo(L[0][0],L[0][1]);
  L.forEach(function(q){ctx.lineTo(q[0],q[1])});
  R.reverse().forEach(function(q){ctx.lineTo(q[0],q[1])});
  ctx.closePath();ctx.strokeStyle="#2b3038";ctx.lineWidth=1.4;ctx.stroke();
  ctx.strokeStyle="#c94f3d";ctx.lineWidth=.7;ctx.beginPath();
  ctx.moveTo(cx,y+4);ctx.lineTo(cx,y+ch-8);ctx.stroke();
  ctx.fillStyle="#22262c";ctx.font="10px sans-serif";
  ctx.fillText(f.title.slice(0,7),x+3,y+ch+13);
  ctx.fillStyle="#3b6ea8";
  ctx.fillText(f.ratio.toFixed(3),x+3,y+ch+25);
 });
 var yy=top+rows*(ch+22)+38;
 ctx.fillStyle="#c0392b";ctx.font="12px sans-serif";
 ctx.fillText("族分布："+D.family_line,pad,yy);yy+=18;
 ctx.font="11px sans-serif";ctx.fillStyle="#42536b";
 D.gaps.forEach(function(s){ctx.fillText(String(s).slice(0,100),pad,yy);yy+=16;});
 ctx.fillStyle="#6b7280";
 ctx.fillText("轮廓为生成推断剖面（非实测复原）；附加构件只立回转主体并逐件标 caveat",
              pad,h-10);
}
'''
    P.append(('function draw(){', fns + 'function draw(){'))
    P.append((
        '   else if(S.mode==="mandala")drawMandala(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();',
        '   else if(S.mode==="mandala")drawMandala(stage.clientWidth,stage.clientHeight);\n'
        '   else if(S.mode==="atlas")drawAtlas(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();'))

    # 3. 快捷键 X
    P.append((
        'else if(k==="w"||k==="W")setMode("mandala");',
        'else if(k==="w"||k==="W")setMode("mandala");'
        'else if(k==="x"||k==="X")setMode("atlas");'))
    P.append((
        '<div class="hint">快捷键：1–9 / 0 / D / E / F / W 切档（含三十卷谱 / 工序轨 / 母本与七角度）',
        '<div class="hint">快捷键：1–9 / 0 / D / E / F / W / X 切档（含三十卷谱 / 工序轨 / 母本与七角度 / 器型总谱）'))

    # 4. 分组 7 → 8
    P.append((
        '          ["遗漏补谱第一批 · 10 件（碗杯盘族首次入链）","gap"],',
        '          ["遗漏补谱第一批 · 10 件（碗杯盘族首次入链）","gap"],\n'
        '          ["遗漏补谱第二批 · 24 件（7 族，碗杯盘补成整族）","gap2"],'))

    # 5. 闸门条
    P.append((
        '<div class="gate" id="gate"><b>阶段闸门</b>：经典轨 <b>14/14</b> 件全绿 → '
        '「继续进度」：补最后两条口径 → <b>曼陀罗三转</b>（外/中纯几何母本，'
        '校回纹与放射）＋<b>七子记</b>（一藤七瓜，绕器等分七角度帧）。'
        '22 条文档口径重校核 <b>符合 18 / 部分 4 / 待做 0</b>；53 器型七组不变。'
        '永久保存落为<b>带 sha256 清单的自举快照</b>，解压即复原、不依赖某个沙箱实例'
        '（见 RESTORE.md）。⑭ 档可查。</div>',
        '<div class="gate" id="gate"><b>阶段闸门</b>：经典轨 14/14 全绿 → '
        '「全部跑」把遗漏审计剩余项补完：<b>第二批 24 件 / 7 族</b>'
        '（瓶 5 / 罐 4 / 尊觚 1 / 壶 3 / 碗杯盘 6 / 棱器 1 / 杂器 4），'
        '四期 12 项闸门单独判定，一/二/三期历史闸门与旧 53 件 profile 逐点不变。'
        '共 <b>77 器型八组</b>；22 条口径零待做；'
        '<b>V13 四档棱线独立大页 / 一型六相第六相仍未做</b>，如实登记不升格。'
        '⑮ 器型总谱档可查。</div>'))

    # 6. info / footer
    P.append((
        '  "<b>v3.5 继续进度</b>：D16 曼陀罗三转 + D17 七子记落地 · "+\n',
        '  "<b>v3.6 全部跑</b>：遗漏审计剩余 <b>24 件 / 7 族</b>补谱完成 · "+\n'
        '  "四期 12 项闸门全绿 · 共 <b>"+DATA.cases.length+" 器型八组</b> · "\n'
        '  +"⑮ 器型总谱档；非器型缺口如实登记不升格。<br>"+\n'
        '  "<b>v3.5 继续进度</b>：D16 曼陀罗三转 + D17 七子记落地 · "+\n'))
    P.append((
        '<p>v3.5 · 继续进度：曼陀罗三转 / 七子记 / 永久自举快照 ｜ 53 器型七组 · '
        '22 条口径零待做 · 单文件零外链断网可开</p>',
        '<p>v3.6 · 全部跑：遗漏补谱第二批 24 件 / 7 族 ｜ 77 器型八组 · '
        '22 条口径零待做 · 单文件零外链断网可开</p>'))
    # B28：info 里 DATA.cases.length 是动态值，v3.6 会变成 77，
    # 但 v3.4 那行静态写「器型七组」会变成"77 器型七组"的错话。改成历史定值。
    P.append((
        '"遗漏补谱 <b>10 件</b> + 执壶流/柄构件 · 共 "+'
        'DATA.cases.length+" 器型七组 · ⑫⑬ 档查谱系与工序。<br>"+',
        '"遗漏补谱 <b>10 件</b> + 执壶流/柄构件 · 当时 53 器型七组 · '
        '⑫⑬ 档查谱系与工序。<br>"+'))

    for old, new in P:
        if old not in t:
            raise ValueError("v3.6 模板派生失败，未命中片段：\n" + old[:200])
        t = t.replace(old, new, 1)
    return t


def build_page(reg: dict, out_path: str, title: str) -> dict:
    models, _ = wire3d_ab.build_all_ab(reg["path"])
    gm = {c["key"]: c["group"] for c in reg["reg"]["cases"]}
    for m in models:
        m["group"] = gm.get(m["key"], "legacy")
    # 复用 v3.5 页面里已验证的 DATA，避免重写 300 行数据构造
    p35 = os.path.join(ROOT, "out/v35/继续进度_拓扑线框可旋转3D.html")
    with open(p35, encoding="utf-8") as f:
        h35 = f.read()
    m = re.search(r"const DATA=(\{.*?\});\n", h35, re.S)
    if not m:
        raise ValueError("v3.5 页面 DATA 提取失败")
    data = json.loads(m.group(1))
    data["cases"] = models
    gate = v36.gap2_gate(v36.all_forms())
    fam = gate["family_counts"]
    data["atlas"] = {
        "forms": [{"title": f["title"], "family": f["family"],
                   "ratio": f["unroll_ratio"],
                   "profile": [[round(v, 4), round(r, 4)]
                               for v, r in f["profile"]]}
                  for f in v36.all_forms()],
        "gate": {"checks_n": len(gate["checks"]),
                 "passed": gate["passed"],
                 "canonical_total": gate["canonical_total"]},
        "family_line": " / ".join("%s %d" % (k, v) for k, v in fam.items()),
        "gaps": ["非器型缺口（如实登记、不计入器型数）："] +
                ["· %s：%s —— %s" % (x["item"], x["status"], x["note"][:44])
                 for x in gate["non_form_gaps"]],
        "declaration": v36.dossier()["declaration"],
    }
    lib = zpage.text_embed(THREE_PATH)
    allow = set(zpage.SAFE_LEFTOVERS) | set(zpage.PLACEHOLDER.findall(lib))
    tpl = derive_v36_template(ab.TPL)
    html = zpage.fill(tpl, {
        "TITLE": title, "LIB3": lib,
        "DATA": json.dumps(data, ensure_ascii=False, separators=(",", ":")),
    }, allow=allow)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".",
                exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    return {"path": out_path, "bytes": len(html.encode("utf-8")),
            "offline": wire3d.offline_check(html),
            "models": len(models), "counts": reg["counts"],
            "scrolls": len(data["scrolls"])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "out/v36"))
    ap.add_argument("--copy-to", default=None)
    a = ap.parse_args()

    fs = v36.all_forms()
    gate = v36.gap2_gate(fs)
    if not gate["passed"]:
        raise SystemExit("v3.6 四期闸门未过：" +
                         str([k for k, v in gate["checks"].items() if not v]))
    os.makedirs(os.path.join(ROOT, "examples/v36/forms"), exist_ok=True)
    reg = v36.registry(os.path.join(
        ROOT, "examples/v34/forms/registry_v34.json"), REG36)
    r = build_page(reg, os.path.join(a.out, "全部跑_拓扑线框可旋转3D.html"),
                   "全部跑 · 77 器型八组 ｜ 可旋转 3D")
    if a.copy_to:
        import shutil
        shutil.copyfile(r["path"], a.copy_to)
    man = {
        "version": "3.6", "user_directive": "全部跑",
        "method": "gap_audit_remainder + phase4_gate + ninth_template_derivation",
        "base": "v3.5 53 器型七组 / 单文件零外链",
        "done_this_round": [
            "遗漏审计剩余 24 件 / 7 族全部补谱（碗杯盘族补成整族）",
            "四期 12 项闸门单独判定，一/二/三期闸门不动",
            "77 器型八组回流同一可旋转 3D 页，新增 ⑮ 器型总谱档",
            "非器型缺口（V13 四档 / 六相）如实登记、不升格",
        ],
        "gap2": {"gate": gate, "dossier": v36.dossier()},
        "registry": {"counts": reg["counts"], "total": reg["total"],
                     "old_53_profiles_preserved":
                         reg["old_53_profiles_preserved"],
                     "path": os.path.relpath(reg["path"], ROOT)},
        "page": r,
        "declaration": ("全部为生成推断剖面、非实测复原；"
                        "附加构件只立回转主体并逐件标 caveat；"
                        "V13 四档棱线独立大页与一型六相第六相仍未做；"
                        "受理队列 11 件仍 0 升格；不宣称审美提升"),
    }
    with open(os.path.join(a.out, "v36.manifest.json"), "w",
              encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    print("page %.2f KB offline=%s | models %d | counts %s | scrolls %d" %
          (r["bytes"] / 1024, r["offline"]["ok"], r["models"],
           r["counts"], r["scrolls"]))
    print("gate", gate["passed"], len(gate["checks"]), "checks |",
          gate["family_counts"])
    print("old 53 profiles preserved", reg["old_53_profiles_preserved"])


if __name__ == "__main__":
    main()
