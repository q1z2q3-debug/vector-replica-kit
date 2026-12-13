#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.2 主产物页真实浏览器验收：创新轨已启动 / ⑩ 判据档 / 分歧留档。"""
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
                timeout=220000)
        pg.wait_for_timeout(3400)
        st = pg.evaluate("""() => ({mode:S.mode,key:cur.key,title:cur.title,
          three:THREE.REVISION,renderer:!!renderer,grid:!!gridObj,mesh:!!meshObj,
          glaze:!!glazeObj,bandsObj:!!bandsObj,
          texLoaded:!!(meshObj&&meshObj.material.map&&meshObj.material.map.image&&
                       meshObj.material.map.image.complete),
          texW:meshObj&&meshObj.material.map&&meshObj.material.map.image?
               meshObj.material.map.image.naturalWidth:0,
          caseN:DATA.cases.length,scrollN:Object.keys(DATA.scrolls).length,
          groups:(function(){const o={};DATA.cases.forEach(
            function(x){o[x.group]=(o[x.group]||0)+1});return o})(),
          focus:DATA.focus,
          gateText:document.querySelector('#gate').textContent.trim(),
          grpN:document.querySelectorAll('#cases button.grp').length,
          pendN:document.querySelectorAll('#cases button.pend').length,
          caseBtnN:document.querySelectorAll('#cases button[data-key]').length,
          gen4BtnPend:document.querySelectorAll(
            '#cases button[data-key^="n0"].pend').length,
          pool:DATA.innovation.pool,rate:DATA.innovation.rate,
          cohort:DATA.innovation.cohort,
          intake:DATA.innovation.intake,
          d1vmax:DATA.innovation.d1_vmax,d1target:DATA.innovation.d1_target,
          d2gen4:DATA.innovation.d2_gen4,d2ai:DATA.innovation.d2_ai,
          d2dg:DATA.innovation.d2_dims_gen4,d2da:DATA.innovation.d2_dims_ai,
          classicalDone:DATA.classical.gate.done,
          scrollNow:DATA.scrolls[S.scroll].seam.seam_ratio,
          singleVar:cur.structure.shape_unchanged})""")
        gl1 = pg.locator("#gl").screenshot()
        if shots_dir:
            os.makedirs(shots_dir, exist_ok=True)
            pg.screenshot(path=os.path.join(shots_dir, "01_创新轨_gen4默认.png"),
                          full_page=True)

        # gen4 四件逐件渲染
        gen4 = []
        for key in ("n01", "n02", "n03", "n04"):
            pg.click('#cases button[data-key="%s"]' % key)
            pg.wait_for_timeout(400)
            gen4.append(pg.evaluate("""() => ({key:cur.key,title:cur.title,
              group:cur.group,verts:cur.verts.length/3,
              w:meshObj&&meshObj.material.map&&meshObj.material.map.image?
                meshObj.material.map.image.naturalWidth:0})"""))
            if shots_dir and key == "n02":
                pg.screenshot(path=os.path.join(shots_dir, "02_gen4_N02.png"),
                              full_page=True)

        # ⑩ 创新判据档
        pg.click('button[data-mode="innovation"]')
        pg.wait_for_timeout(1300)
        iv = pg.evaluate("""() => ({mode:S.mode,
          a:!!(INIMG.a&&INIMG.a.complete&&INIMG.a.naturalWidth>0),
          b:!!(INIMG.b&&INIMG.b.complete&&INIMG.b.naturalWidth>0),
          wa:INIMG.a?INIMG.a.naturalWidth:0,
          wb:INIMG.b?INIMG.b.naturalWidth:0})""")
        flat_iv = pg.locator("#flat").screenshot()
        if shots_dir:
            pg.screenshot(path=os.path.join(shots_dir, "03_创新判据_分歧留档.png"),
                          full_page=True)

        # ⑨ 经典谱系档仍可用（回归）
        pg.click('button[data-mode="classical"]')
        pg.wait_for_timeout(900)
        cl_ok = pg.evaluate("""() => S.mode==="classical" &&
          !!(CLIMG&&CLIMG.complete&&CLIMG.naturalWidth>0)""")

        # S 母本 6 个全切
        scroll_cycle = []
        for i in range(6):
            pg.click("#scroll")
            pg.wait_for_timeout(330)
            scroll_cycle.append(pg.evaluate("""() => ({name:S.scroll,
              w:meshObj&&meshObj.material.map&&meshObj.material.map.image?
                meshObj.material.map.image.naturalWidth:0,
              seam:DATA.scrolls[S.scroll].seam.seam_ratio})"""))

        # 受理队列仍可点（不删不覆盖不合并）
        pg.click('button[data-mode="3d"]')
        pg.wait_for_timeout(250)
        pg.click('#cases button[data-key="ai_guided_v3"]')
        pg.wait_for_timeout(380)
        intake = pg.evaluate("""() => ({key:cur.key,group:cur.group})""")

        # 拖拽旋转
        pg.click('#cases button[data-key="n01"]')
        pg.wait_for_timeout(350)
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
          and st["caseN"] == 36 and st["scrollN"] == 6
          and st["groups"] == {"classical": 16, "legacy": 5,
                               "intake": 11, "gen4": 4}
          and st["focus"] == "n01" and st["key"] == "n01"
          and "已启动" in st["gateText"] and "gen4 在研" in st["gateText"]
          and "0 件升格" in st["gateText"]
          and st["grpN"] == 4 and st["pendN"] == 11
          and st["gen4BtnPend"] == 0 and st["caseBtnN"] == 36
          and st["pool"] == 480 and abs(st["rate"] - .0083) < .0002
          and st["cohort"] >= .08
          and "9 归位" in st["intake"] and "0 升格" in st["intake"]
          and st["d1vmax"] < st["d1target"]
          and st["d2ai"] < st["d2gen4"] * .65
          and st["d2dg"] >= 8 and st["d2da"] == 0
          and st["classicalDone"] == "14/14"
          and st["singleVar"] and 0.68 <= st["scrollNow"] <= 1.21
          and [x["key"] for x in gen4] ==
              ["n01", "n02", "n03", "n04"]
          and all(x["group"] == "gen4" and x["verts"] > 1000
                  and x["w"] >= 1024 for x in gen4)
          and iv["mode"] == "innovation" and iv["a"] and iv["b"]
          and iv["wa"] > 800 and iv["wb"] > 800
          and len(flat_iv) > 10000 and cl_ok
          and len(set(x["name"] for x in scroll_cycle)) == 6
          and all(x["w"] >= 1024 and 0.68 <= x["seam"] <= 1.21
                  for x in scroll_cycle)
          and intake["key"] == "ai_guided_v3"
          and intake["group"] == "intake"
          and len(gl1) > 10000
          and hashlib.md5(gl1).hexdigest() != hashlib.md5(gl2).hexdigest()
          and abs(yaw - .62) > .3
          and not errs and off["ok"])
    return {"ok": bool(ok), "html": os.path.relpath(html_path, ROOT),
            "runtime": st, "gen4": gen4,
            "innovation_view": {"a": iv["a"], "b": iv["b"],
                                "wa": iv["wa"], "wb": iv["wb"],
                                "png_bytes": len(flat_iv)},
            "classical_regression_ok": cl_ok,
            "scroll_cycle": scroll_cycle, "intake_still_clickable": intake,
            "drag_changed_pixels": hashlib.md5(gl1).hexdigest() !=
                                   hashlib.md5(gl2).hexdigest(),
            "yaw_after_drag": round(yaw, 3), "offline": off,
            "console_page_errors": errs,
            "judge": ("chromium 实开：36 器型四组 / gen4 四件渲染 / "
                      "⑩ 创新判据档双图解码 / ⑨ 经典档回归 / 6 母本 / "
                      "受理队列仍可点 / 拖拽像素变化 / 0 错误 / 零外链")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", default=os.path.join(
        ROOT, "out/v32/创新轨_拓扑线框可旋转3D.html"))
    ap.add_argument("--shots", default=None)
    ap.add_argument("--report", default=os.path.join(
        ROOT, "examples/v32/v32_browser_report.json"))
    a = ap.parse_args()
    r = run(a.html, a.shots)
    with open(a.report, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: r[k] for k in ("ok", "runtime", "gen4",
                                        "innovation_view",
                                        "console_page_errors")},
                     ensure_ascii=False, indent=2)[:3400])
    print("v3.2 browser verification:", "passed" if r["ok"] else "FAILED")
    sys.exit(0 if r["ok"] else 1)


if __name__ == "__main__":
    main()
