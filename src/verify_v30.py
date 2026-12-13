#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.0 主产物页真实浏览器验收：18 器型 / 6 母本 / ⑦⑧ 过程档 / 可旋转。"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d  # noqa: E402


def run(html_path: str, shots_dir: str | None = None) -> dict:
    from playwright.sync_api import sync_playwright
    errs = []
    with sync_playwright() as p:
        exe = "/usr/local/bin/chromium" if os.path.exists("/usr/local/bin/chromium") else None
        b = p.chromium.launch(headless=True, executable_path=exe,
                              args=["--enable-webgl", "--use-gl=angle",
                                    "--use-angle=swiftshader",
                                    "--enable-unsafe-swiftshader",
                                    "--ignore-gpu-blocklist", "--no-sandbox"])
        pg = b.new_page(viewport={"width": 1280, "height": 940})
        pg.on("console", lambda m: errs.append("console:%s:%s" % (m.type, m.text))
              if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append("pageerror:%s" % e))
        pg.goto("file://" + os.path.abspath(html_path), wait_until="load",
                timeout=180000)
        pg.wait_for_timeout(3000)
        st = pg.evaluate("""() => ({mode:S.mode,scroll:S.scroll,key:cur.key,
          three:THREE.REVISION,renderer:!!renderer,grid:!!gridObj,mesh:!!meshObj,
          glaze:!!glazeObj,bandsObj:!!bandsObj,
          texLoaded:!!(meshObj&&meshObj.material.map&&meshObj.material.map.image&&
                       meshObj.material.map.image.complete),
          texW:meshObj&&meshObj.material.map&&meshObj.material.map.image?
               meshObj.material.map.image.naturalWidth:0,
          caseN:DATA.cases.length,scrollN:Object.keys(DATA.scrolls).length,
          phaseN:DATA.phases.length,imageN:DATA.images.length,
          formCounts:DATA.forms.counts,formTotal:DATA.forms.total_new,
          dossierN:DATA.forms.dossiers.length,
          motifN:DATA.motifs.rounds.length,
          motifAdded:DATA.motifs.rounds.map(function(x){return x.added}),
          motifSeams:DATA.motifs.rounds.map(function(x){return x.seam.seam_ratio}),
          promptV2:DATA.forms.prompt[1].text,
          critiqueAI:DATA.forms.critique.v_at_max.ai,
          singleVar:cur.structure.shape_unchanged,
          seamNow:DATA.scrolls[S.scroll].seam.seam_ratio})""")
        gl1 = pg.locator("#gl").screenshot()
        if shots_dir:
            os.makedirs(shots_dir, exist_ok=True)
            pg.screenshot(path=os.path.join(shots_dir, "01_创作3D_18器型.png"),
                          full_page=True)

        # S 母本 6 个全切，每次贴图解码
        scroll_cycle = []
        for i in range(6):
            pg.click("#scroll")
            pg.wait_for_timeout(380)
            scroll_cycle.append(pg.evaluate("""() => ({name:S.scroll,
              w:meshObj&&meshObj.material.map&&meshObj.material.map.image?
                 meshObj.material.map.image.naturalWidth:0,
              seam:DATA.scrolls[S.scroll].seam.seam_ratio})"""))
            if shots_dir and i == 5:
                pg.screenshot(path=os.path.join(shots_dir, "02_纹饰round3母本.png"))

        # ⑦ 形制谱系档
        pg.click('button[data-mode="forms"]')
        pg.wait_for_timeout(1100)
        forms = pg.evaluate("""() => ({mode:S.mode,
          loaded:!!(FORMSIMG&&FORMSIMG.complete&&FORMSIMG.naturalWidth>0),
          w:FORMSIMG?FORMSIMG.naturalWidth:0,
          text:(function(){const c=document.querySelector('#flat');
            return c?c.textContent.slice(0,0):''})()})""")
        flat_forms = pg.locator("#flat").screenshot()
        if shots_dir:
            pg.screenshot(path=os.path.join(shots_dir, "03_形制谱系_三代过程.png"),
                          full_page=True)

        # ⑧ 纹饰渐进档
        pg.click('button[data-mode="motifs"]')
        pg.wait_for_timeout(1100)
        motifs = pg.evaluate("""() => ({mode:S.mode,n:MOTIFIMG.length,
          loaded:MOTIFIMG.filter(function(x){return x.complete&&x.naturalWidth>0}).length,
          widths:MOTIFIMG.map(function(x){return x.naturalWidth})})""")
        flat_motifs = pg.locator("#flat").screenshot()
        if shots_dir:
            pg.screenshot(path=os.path.join(shots_dir, "04_纹饰渐进_三轮.png"),
                          full_page=True)

        # 新器型可渲染：点第 18 个（双向提升瓶）
        pg.click('button[data-mode="3d"]')
        pg.wait_for_timeout(300)
        pg.click("#cases button:nth-child(18)")
        pg.wait_for_timeout(450)
        vessel = pg.evaluate("""() => ({key:cur.key,title:cur.title,
          verts:cur.verts.length/3,src:cur.source_note})""")
        if shots_dir:
            pg.screenshot(path=os.path.join(shots_dir, "05_双向提升瓶.png"))

        # 拖拽旋转
        box = pg.locator("#stage").bounding_box()
        pg.mouse.move(box["x"] + box["width"] * .5,
                      box["y"] + box["height"] * .5)
        pg.mouse.down()
        pg.mouse.move(box["x"] + box["width"] * .73,
                      box["y"] + box["height"] * .60, steps=8)
        pg.mouse.up()
        pg.wait_for_timeout(300)
        gl2 = pg.locator("#gl").screenshot()
        yaw = float(pg.evaluate("() => S.yaw"))
        b.close()

    with open(html_path, encoding="utf-8") as f:
        html = f.read()
    off = wire3d.offline_check(html)
    ok = (st["renderer"] and st["grid"] and st["mesh"] and st["glaze"]
          and st["bandsObj"] and st["texLoaded"] and st["texW"] >= 1024
          and st["caseN"] == 18 and st["scrollN"] == 6
          and st["phaseN"] == 5 and st["imageN"] == 2
          and st["formTotal"] == 11 and st["dossierN"] == 11
          and st["formCounts"]["gen1"] == 8
          and st["formCounts"]["gen2"] == 2
          and st["formCounts"]["gen3"] == 1
          and st["motifN"] == 3
          and st["motifAdded"] == [6, 3, 3]
          and all(0.68 <= x <= 1.21 for x in st["motifSeams"])
          and "0.46" in st["promptV2"] and st["critiqueAI"] > 0.40
          and st["singleVar"] and 0.68 <= st["seamNow"] <= 1.21
          and len(set(x["name"] for x in scroll_cycle)) == 6
          and all(x["w"] >= 1024 and 0.68 <= x["seam"] <= 1.21
                  for x in scroll_cycle)
          and forms["mode"] == "forms" and forms["loaded"]
          and len(flat_forms) > 10000
          and motifs["mode"] == "motifs" and motifs["n"] == 3
          and motifs["loaded"] == 3 and len(flat_motifs) > 10000
          and vessel["key"] == "ai_guided_v3" and vessel["verts"] > 1000
          and "生成推断" in vessel["src"]
          and len(gl1) > 10000
          and hashlib.md5(gl1).hexdigest() != hashlib.md5(gl2).hexdigest()
          and abs(yaw - .62) > .3
          and not errs and off["ok"])
    return {"ok": bool(ok), "html": os.path.relpath(html_path, ROOT),
            "runtime": st, "scroll_cycle": scroll_cycle,
            "forms_view": {"loaded": forms["loaded"],
                           "png_bytes": len(flat_forms)},
            "motifs_view": {"loaded": motifs["loaded"], "n": motifs["n"],
                            "png_bytes": len(flat_motifs)},
            "new_vessel": vessel,
            "drag_changed_pixels": hashlib.md5(gl1).hexdigest() !=
                                   hashlib.md5(gl2).hexdigest(),
            "yaw_after_drag": round(yaw, 3), "offline": off,
            "console_page_errors": errs,
            "judge": ("chromium 实开：18 器型 / 6 母本贴图解码 / 三代形制谱系 / "
                      "三轮纹饰渐进 / 双向提升瓶渲染 / 拖拽像素变化 / 0 错误 / 零外链")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", default=os.path.join(
        ROOT, "out/v30/创作_拓扑线框可旋转3D.html"))
    ap.add_argument("--shots", default=None)
    ap.add_argument("--report", default=os.path.join(
        ROOT, "examples/v30/v30_browser_report.json"))
    a = ap.parse_args()
    r = run(a.html, a.shots)
    with open(a.report, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: r[k] for k in ("ok", "runtime", "forms_view",
                                        "motifs_view", "new_vessel",
                                        "console_page_errors")},
                     ensure_ascii=False, indent=2)[:3000])
    print("v3.0 browser verification:", "passed" if r["ok"] else "FAILED")
    sys.exit(0 if r["ok"] else 1)


if __name__ == "__main__":
    main()
