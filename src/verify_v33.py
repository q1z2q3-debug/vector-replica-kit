#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.3 主产物页真实浏览器验收：补谱 / gen5 / ⑪ 总账校核 / 全档回归。"""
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
        pg = b.new_page(viewport={"width": 1280, "height": 980})
        pg.on("console", lambda m: errs.append("console:%s:%s" % (m.type, m.text))
              if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append("pageerror:%s" % e))
        pg.goto("file://" + os.path.abspath(html_path), wait_until="load",
                timeout=240000)
        pg.wait_for_timeout(3600)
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
          phase2N:DATA.docs.phase2.length,
          phase2Keys:DATA.docs.phase2.map(function(x){return x.name.slice(0,2)}),
          gen5N:DATA.docs.gen5.length,
          docCounts:DATA.docs.alignment.counts,
          docTodoN:DATA.docs.alignment.todo.length,
          docPartialN:DATA.docs.alignment.partial.length,
          fretMedian:DATA.docs.alignment.fret_median,
          fretUnits:DATA.docs.alignment.fret_units,
          d3vmax:DATA.docs.d3vmax,
          d4gen5:DATA.docs.d4gen5,d4ai:DATA.docs.d4ai,
          todoFormsN:DATA.docs.todo_forms.length,
          scrollNow:DATA.scrolls[S.scroll].seam.seam_ratio,
          singleVar:cur.structure.shape_unchanged})""")
        gl1 = pg.locator("#gl").screenshot()
        if shots_dir:
            os.makedirs(shots_dir, exist_ok=True)
            pg.screenshot(path=os.path.join(shots_dir, "01_继续推进_执壶默认.png"),
                          full_page=True)

        # 补谱 4 件逐件渲染
        phase2 = []
        for key in ("zhihu", "zhadou", "fengwei", "bangchui"):
            pg.click('#cases button[data-key="%s"]' % key)
            pg.wait_for_timeout(380)
            phase2.append(pg.evaluate("""() => ({key:cur.key,title:cur.title,
              group:cur.group,verts:cur.verts.length/3,
              w:meshObj&&meshObj.material.map&&meshObj.material.map.image?
                meshObj.material.map.image.naturalWidth:0})"""))
            if shots_dir and key == "fengwei":
                pg.screenshot(path=os.path.join(shots_dir, "02_补谱_凤尾尊.png"),
                              full_page=True)

        # gen5 3 件逐件渲染
        gen5 = []
        for key in ("g01", "g02", "g04"):
            pg.click('#cases button[data-key="%s"]' % key)
            pg.wait_for_timeout(380)
            gen5.append(pg.evaluate("""() => ({key:cur.key,title:cur.title,
              group:cur.group,verts:cur.verts.length/3})"""))

        # ⑪ 总账校核档（纯 canvas 文字，检查不报错且有像素）
        pg.click('button[data-mode="docs"]')
        pg.wait_for_timeout(900)
        docs = pg.evaluate("""() => ({mode:S.mode})""")
        flat_docs = pg.locator("#flat").screenshot()
        if shots_dir:
            pg.screenshot(path=os.path.join(shots_dir, "03_总账与文档校核.png"),
                          full_page=True)

        # ⑩ 创新判据档 与 ⑨ 经典谱系档 回归
        pg.click('button[data-mode="innovation"]')
        pg.wait_for_timeout(1100)
        iv_ok = pg.evaluate("""() => S.mode==="innovation" &&
          !!(INIMG.a&&INIMG.a.complete&&INIMG.a.naturalWidth>0) &&
          !!(INIMG.b&&INIMG.b.complete&&INIMG.b.naturalWidth>0)""")
        pg.click('button[data-mode="classical"]')
        pg.wait_for_timeout(900)
        cl_ok = pg.evaluate("""() => S.mode==="classical" &&
          !!(CLIMG&&CLIMG.complete&&CLIMG.naturalWidth>0)""")

        # S 母本 6 个全切
        scroll_cycle = []
        for i in range(6):
            pg.click("#scroll")
            pg.wait_for_timeout(320)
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

        # 拖拽旋转：v3.3 页面变长，stage 中心会落到视口外，
        # 鼠标事件收不到 → yaw 假不变。先滚进视口再取 bbox（验收器自身调试）。
        pg.click('#cases button[data-key="zhihu"]')
        pg.wait_for_timeout(350)
        pg.evaluate("() => document.querySelector('#gl').scrollIntoView("
                    "{block:'center'})")
        pg.wait_for_timeout(350)
        box = pg.locator("#gl").bounding_box()
        assert box["y"] >= 0 and box["y"] + box["height"] * .5 < 980, \
            "canvas 未进入视口: %s" % box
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
          and st["caseN"] == 43 and st["scrollN"] == 6
          and st["groups"] == {"classical": 16, "classical2": 4,
                               "legacy": 5, "intake": 11,
                               "gen4": 4, "gen5": 3}
          and st["focus"] == "zhihu" and st["key"] == "zhihu"
          and "18 件" in st["gateText"] and "43 器型六组" in st["gateText"]
          and "不凑第 4 件" in st["gateText"]
          and st["grpN"] == 6 and st["pendN"] == 11
          and st["caseBtnN"] == 43
          and st["phase2N"] == 4 and st["gen5N"] == 3
          and st["docCounts"] == {"符合": 13, "部分符合": 3,
                                  "待做": 5, "不适用": 1}
          and st["docTodoN"] == 5 and st["docPartialN"] == 3
          and 0.5 < st["fretMedian"] < 3.0 and st["fretUnits"] is True
          and st["d3vmax"] < .75 and st["d4ai"] < st["d4gen5"] * .65
          and st["todoFormsN"] >= 8
          and st["singleVar"] and 0.68 <= st["scrollNow"] <= 1.21
          and [x["key"] for x in phase2] ==
              ["zhihu", "zhadou", "fengwei", "bangchui"]
          and all(x["group"] == "classical2" and x["verts"] > 1000
                  and x["w"] >= 1024 for x in phase2)
          and [x["key"] for x in gen5] == ["g01", "g02", "g04"]
          and all(x["group"] == "gen5" and x["verts"] > 1000 for x in gen5)
          and docs["mode"] == "docs" and len(flat_docs) > 10000
          and iv_ok and cl_ok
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
            "runtime": st, "phase2": phase2, "gen5": gen5,
            "docs_view": {"mode": docs["mode"],
                          "png_bytes": len(flat_docs)},
            "innovation_regression_ok": iv_ok,
            "classical_regression_ok": cl_ok,
            "scroll_cycle": scroll_cycle, "intake_still_clickable": intake,
            "drag_changed_pixels": hashlib.md5(gl1).hexdigest() !=
                                   hashlib.md5(gl2).hexdigest(),
            "yaw_after_drag": round(yaw, 3), "offline": off,
            "console_page_errors": errs,
            "judge": ("chromium 实开：43 器型六组 / 补谱 4 件 / gen5 3 件 / "
                      "⑪ 总账校核档 / ⑩⑨ 档回归 / 6 母本 / 受理队列仍可点 / "
                      "拖拽像素变化 / 0 错误 / 零外链")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", default=os.path.join(
        ROOT, "out/v33/继续推进_拓扑线框可旋转3D.html"))
    ap.add_argument("--shots", default=None)
    ap.add_argument("--report", default=os.path.join(
        ROOT, "examples/v33/v33_browser_report.json"))
    a = ap.parse_args()
    r = run(a.html, a.shots)
    with open(a.report, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: r[k] for k in ("ok", "runtime", "phase2",
                                        "gen5", "docs_view",
                                        "console_page_errors")},
                     ensure_ascii=False, indent=2)[:3600])
    print("v3.3 browser verification:", "passed" if r["ok"] else "FAILED")
    sys.exit(0 if r["ok"] else 1)


if __name__ == "__main__":
    main()
