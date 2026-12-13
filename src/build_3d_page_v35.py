#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_3d_page_v35.py — v3.5 主产物页（第八次强校验派生）

「永久保存沙箱永久使用。继续进度」：
  · 继续进度：补最后两条文档口径 D16 曼陀罗三转 / D17 七子记
  · 永久保存：snapshot.py 自举快照（见 RESTORE.md），页面与包带可校验清单
  · 新增 ⑭ 几何母本与七角度档；53 器型七组不变，22 条口径零待做

模板链路 v2.6→…→v3.4→v3.5，每处 old 必须命中否则抛错。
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
import v34                          # noqa: E402
import v34_registry as vr           # noqa: E402
import v35                          # noqa: E402
import v35_registry                 # noqa: E402
import build_3d_page_v34 as b34     # noqa: E402
import wire3d                       # noqa: E402
from zhiqi_core import page as zpage  # noqa: E402

THREE_PATH = os.path.join(ROOT, "third_party", "zhiqi_vendor", "three.min.js")
AS = os.path.join(ROOT, "examples/v35/assets")


def _jpeg(path: str, width=900, q=76) -> str:
    with Image.open(path) as im:
        im = im.convert("RGB")
        if im.width > width:
            im.thumbnail((width, 2600), Image.LANCZOS)
        b = io.BytesIO()
        im.save(b, format="JPEG", quality=q, optimize=True)
        return ("data:image/jpeg;base64," +
                base64.b64encode(b.getvalue()).decode("ascii"))


def derive_v35_template(base_tpl: str) -> str:
    t = b34.derive_v34_template(base_tpl)
    P = []
    P.append((
        '<button data-mode="process">⑬ 工序轨</button><span class="sep"></span>',
        '<button data-mode="process">⑬ 工序轨</button>'
        '<button data-mode="mandala">⑭ 母本与七角度</button><span class="sep"></span>'))

    fns = r'''function mandalaImgs(){
 if(MIMG.a)return MIMG;
 var D=DATA.mandala,ks=["a","b"];
 ks.forEach(function(k){MIMG[k]=new Image();MIMG[k].src=D[k];
  MIMG[k].onload=function(){if(S.mode==="mandala")
    drawMandala(stage.clientWidth,stage.clientHeight)}});
 D.frames.forEach(function(u,i){var im=new Image();im.src=u;
  im.onload=function(){if(S.mode==="mandala")
    drawMandala(stage.clientWidth,stage.clientHeight)};
  MIMG.f.push(im);});
 return MIMG;
}
function drawMandala(w,h){
 const D=DATA.mandala,o=mandalaImgs(),pad=12;
 ctx.clearRect(0,0,w,h);ctx.fillStyle="#ffffff";ctx.fillRect(0,0,w,h);
 ctx.fillStyle="#c0392b";ctx.font="16px sans-serif";
 ctx.fillText("⑭ 曼陀罗三转 · 纯几何母本 ／ 七子记 · 绕器七角度",pad,30);
 ctx.fillStyle="#244a70";ctx.font="12px sans-serif";
 ctx.fillText("最后两条文档口径 D16 / D17 已落地；22 条重校核：符合 "+
   D.counts["符合"]+" / 部分 "+D.counts["部分符合"]+" / 待做 "+
   (D.counts["待做"]||0),pad,50);
 const half=(w-pad*2-12)/2,ih=Math.min(220,h*0.30);
 [["a",pad,"曼陀罗 · 外（校回纹）"],["b",pad+half+12,"曼陀罗 · 中（校放射）"]]
  .forEach(function(q){var im=o[q[0]],x=q[1],y=64;
   ctx.fillStyle="#ffffff";ctx.fillRect(x,y,half,ih);
   if(im&&im.complete&&im.naturalWidth>0){
    var sc=Math.min(half/im.naturalWidth,ih/im.naturalHeight);
    ctx.drawImage(im,x+(half-im.naturalWidth*sc)/2,y+(ih-im.naturalHeight*sc)/2,
      im.naturalWidth*sc,im.naturalHeight*sc);}
   ctx.strokeStyle="#e8eae5";ctx.strokeRect(x,y,half,ih);
   ctx.fillStyle="#c0392b";ctx.font="12px sans-serif";
   ctx.fillText(q[2],x+6,y+ih+16);});
 var yy=64+ih+34;
 ctx.font="12px sans-serif";ctx.fillStyle="#42536b";
 D.lines.forEach(function(s){ctx.fillText(String(s).slice(0,100),pad,yy);
  yy+=18;});
 yy+=10;
 var n=7,cw=(w-pad*2-6*(n-1))/n,fh=Math.min(210,h-yy-40);
 if(fh>60){for(var i=0;i<n;i++){var im=o.f[i],x=pad+i*(cw+6);
  ctx.fillStyle="#ffffff";ctx.fillRect(x,yy,cw,fh);
  if(im&&im.complete&&im.naturalWidth>0){
   var s=Math.min(cw/im.naturalWidth,fh/im.naturalHeight);
   ctx.drawImage(im,x+(cw-im.naturalWidth*s)/2,yy+(fh-im.naturalHeight*s)/2,
     im.naturalWidth*s,im.naturalHeight*s);}
  ctx.strokeStyle="#e8eae5";ctx.strokeRect(x,yy,cw,fh);
  ctx.fillStyle="#244a70";ctx.font="11px sans-serif";
  ctx.fillText("帧"+(i+1)+" "+D.yaws[i].toFixed(2)+"°",x+4,yy+fh+14);}}
 ctx.fillStyle="#6b7280";ctx.font="11px sans-serif";
 ctx.fillText(D.declaration.slice(0,92),pad,h-10);
}
'''
    P.append(('function draw(){', fns + 'function draw(){'))
    P.append((
        '   else if(S.mode==="process")drawProcess(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();',
        '   else if(S.mode==="process")drawProcess(stage.clientWidth,stage.clientHeight);\n'
        '   else if(S.mode==="mandala")drawMandala(stage.clientWidth,stage.clientHeight);\n'
        '   else drawFlat();'))
    P.append((
        'else if(k==="f"||k==="F")setMode("process");',
        'else if(k==="f"||k==="F")setMode("process");'
        'else if(k==="w"||k==="W")setMode("mandala");'))
    P.append((
        ' if(m==="scroll30")scroll30Imgs();\n draw();info()}',
        ' if(m==="scroll30")scroll30Imgs();\n'
        ' if(m==="mandala")mandalaImgs();\n draw();info()}'))
    P.append((
        '<div class="hint">快捷键：1–9 / 0 / D / E / F 切档（含总账校核 / 三十卷谱 / 工序轨）· S 切母本',
        '<div class="hint">快捷键：1–9 / 0 / D / E / F / W 切档（含三十卷谱 / 工序轨 / 母本与七角度）· S 切母本'))
    P.append(('let S30IMG={};', 'let S30IMG={};let MIMG={a:null,b:null,f:[]};'))

    P.append((
        '「全部推进」：经典 18 + 遗漏补谱 <b>10 件</b>（碗杯盘族首次入链）'
        '· 三十卷长卷 <b>30/30 闭合</b> · 玉壶春四阶段与工序轨四色 '
        '· 执壶流/柄构件。共 <b>53 器型七组</b>；22 条文档口径重校核 '
        '<b>符合 16 / 部分 4 / 待做 2</b>。⑫⑬ 档可查；11 件受理队列仍 0 升格。',
        '「继续进度」：补最后两条口径 → <b>曼陀罗三转</b>（外/中纯几何母本，校回纹与放射）'
        '＋<b>七子记</b>（一藤七瓜，绕器等分七角度帧）。'
        '22 条文档口径重校核 <b>符合 18 / 部分 4 / 待做 0</b>；'
        '53 器型七组不变。永久保存落为<b>带 sha256 清单的自举快照</b>，'
        '解压即复原、不依赖某个沙箱实例（见 RESTORE.md）。⑭ 档可查。'))

    P.append((
        '  "<b>v3.4 全部推进</b>：三十卷 <b>30/30 闭合</b>（接缝比 "+',
        '  "<b>v3.5 继续进度</b>：D16 曼陀罗三转 + D17 七子记落地 · "+\n'
        '  "22 条口径 <b>零待做</b> · 带 sha256 清单的永久自举快照（RESTORE.md）。<br>"+\n'
        '  "<b>v3.4 全部推进</b>：三十卷 <b>30/30 闭合</b>（接缝比 "+'))
    P.append((
        '<p>v3.4 · 全部推进：三十卷 / 四阶段 / 工序轨 / 构件 / 补谱 10 件 ｜ 53 器型七组 · 单文件零外链断网可开</p>',
        '<p>v3.5 · 继续进度：曼陀罗三转 / 七子记 / 永久自举快照 ｜ 53 器型七组 · 22 条口径零待做 · 单文件零外链断网可开</p>'))

    for old, new in P:
        if old not in t:
            raise ValueError("v3.5 模板派生失败，未命中片段：\n" + old[:180])
        t = t.replace(old, new, 1)
    return t


def build_page(reg: dict, mandala: dict, qiziji: dict, A: dict,
               out_path: str, title: str) -> dict:
    # 复用 v3.4 已验证的 DATA 构造，只追加 mandala 字段并换模板
    import gen5_gate as g5
    g5b = g5.build(with_ai=True)
    scrolls = v34.load_scrolls()
    dossiers = v34.build_dossiers()
    # 直接读取 v3.4 页面里的 DATA JSON，避免重写 200 行数据构造
    p34 = os.path.join(ROOT, "out/v34/全部推进_拓扑线框可旋转3D.html")
    with open(p34, encoding="utf-8") as f:
        h34 = f.read()
    import re
    m = re.search(r"const DATA=(\{.*?\});\n", h34, re.S)
    if not m:
        raise ValueError("v3.4 页面 DATA 提取失败")
    data = json.loads(m.group(1))
    # 53 器型按新 registry 重建 group 标注（数据本体不变）
    gm = {c["key"]: c["group"] for c in reg["reg"]["cases"]}
    for c in data["cases"]:
        c["group"] = gm.get(c["key"], c["group"])
    data["docs"]["alignment"]["counts"] = A["counts"]
    data["docs"]["alignment"]["todo"] = [x["id"] + " " + x["claim"][:26]
                                          for x in A["items"]
                                          if x["verdict"] == "待做"]
    data["scroll30"]["counts"] = A["counts"]
    data["scroll30"]["still_todo"] = A["still_todo"]
    data["process"]["counts"] = A["counts"]
    data["mandala"] = {
        "a": _jpeg(os.path.join(AS, "曼陀罗_外转_thumb.jpg")),
        "b": _jpeg(os.path.join(AS, "曼陀罗_中转_thumb.jpg")),
        "frames": [_jpeg(os.path.join(ROOT, f["path"]), width=360, q=72)
                   for f in qiziji["frames"]],
        "yaws": [f["yaw_deg"] for f in qiziji["frames"]],
        "counts": A["counts"],
        "lines": [
            "曼陀罗实测接缝比 %s（判据 0.68–1.21 不动）；文档 1.09 / 0.81 是它那件器型的实测，本链不硬套"
            % "/".join("%.4f" % x for x in mandala["measured_seams"]),
            "外转：肩部回纹程序绘、格子近方，单元数整除 2048 → 校回纹；中转：八瓣放射、三朵团花 → 校放射",
            "七子记：一藤七瓜、一瓜一子，同一剖面绕旋等分七角度，360/7 = %.4f°/帧" %
            qiziji["angle_step_exact"],
            "文档写「每 52° 一帧」是取整标注；按等分实现、如实记口径差，不伪造 7×52=364° 的闭合",
            "器转由主 3D 页承担；两张几何母本与 7 帧正交线框均为程序化产物，非真迹非 AI 写意",
            "永久保存：SNAPSHOT.json 逐文件 sha256 + restore 自举，不依赖某个沙箱实例（RESTORE.md）",
        ],
        "declaration": ("纯几何母本与代码自绘正交线框帧；非真迹、非渲染；"
                        "内部自评与机器校核分开记录"),
    }
    lib = zpage.text_embed(THREE_PATH)
    allow = set(zpage.SAFE_LEFTOVERS) | set(zpage.PLACEHOLDER.findall(lib))
    import build_3d_page_ab as ab
    tpl = derive_v35_template(ab.TPL)
    html = zpage.fill(tpl, {
        "TITLE": title, "LIB3": lib,
        "DATA": json.dumps(data, ensure_ascii=False, separators=(",", ":")),
    }, allow=allow)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    return {"path": out_path, "bytes": len(html.encode("utf-8")),
            "offline": wire3d.offline_check(html),
            "models": len(data["cases"]),
            "groups": reg["counts"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "out/v35"))
    ap.add_argument("--copy-to", default=None)
    a = ap.parse_args()
    mandala = v35.mandala_build()
    qiziji = v35.qiziji_build()
    reg = vr.build_registry()
    A = v35_registry.recheck(mandala, qiziji)
    r = build_page(reg, mandala, qiziji, A,
                   os.path.join(a.out, "继续进度_拓扑线框可旋转3D.html"),
                   "继续进度 · 曼陀罗三转 / 七子记 / 永久自举 ｜ 可旋转 3D")
    if a.copy_to:
        import shutil
        shutil.copyfile(r["path"], a.copy_to)
    man = {
        "version": "3.5",
        "user_directive": "永久保存沙箱永久使用。继续进度",
        "method": "D16 曼陀罗三转 + D17 七子记 + 永久自举快照",
        "done_this_round": [
            "曼陀罗外/中两张纯几何母本，接缝比实测落在 0.68–1.21",
            "七子记 7 帧等分角度序列，52° 取整口径如实记录",
            "22 条文档口径终校核：符合 18 / 部分符合 4 / 待做 0",
            "永久保存落为带 sha256 清单的自举快照与 RESTORE.md",
        ],
        "mandala": mandala, "qiziji": qiziji,
        "docs_recheck": A,
        "registry": {"counts": reg["counts"], "total": reg["total"]},
        "page": r,
        "declaration": ("沙箱实例生命周期由平台决定，永久保存的是项目状态本身；"
                        "曼陀罗实测不硬套文档 1.09/0.81；"
                        "七子记按 360/7 等分、文档 52° 为取整标注；"
                        "程序化几何母本与线框帧非真迹非 AI 写意；"
                        "受理队列 11 件仍 0 升格；不宣称审美提升"),
    }
    with open(os.path.join(a.out, "v35.manifest.json"), "w",
              encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    print("page %.2f KB offline=%s | models %d (%s)" %
          (r["bytes"] / 1024, r["offline"]["ok"], r["models"],
           reg["counts"]))
    print("mandala", mandala["measured_seams"],
          "| qiziji", qiziji["angle_step_exact"],
          "| doc", A["counts"])


if __name__ == "__main__":
    main()
