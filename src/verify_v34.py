#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.4 主产物页真实浏览器验收：53 器型七组 / ⑫⑬ 档 / 全档回归 / B27 护栏。"""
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
        pg.wait_for_timeout(3800)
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
          scroll30Closed:DATA.scroll30.closed,
          scroll30Count:DATA.scroll30.count,
          scroll30Range:DATA.scroll30.seam_range,
          scroll30Rows:DATA.scroll30.rows,
          processColors:DATA.process.colors.length,
          processStages:DATA.process.stages.length,
          processOrder:DATA.process.order.length,
          docCounts:DATA.docs.alignment.counts,
          singleVar:cur.structure.shape_unchanged})""")
        gl1 = pg.locator("#gl").screenshot()
        if shots_dir:
            os.makedirs(shots_dir, exist_ok=True)
            pg.screenshot(path=os.path.join(shots_dir, "01_全部推进_默认.png"),
                          full_page=True)

        # ⑫ 三十卷谱系档
        pg.click('button[data-mode="scroll30"]')
        pg.wait_for_timeout(1300)
        s30 = pg.evaluate("""() => ({mode:S.mode,
          wallOk:!!(S30IMG.a&&S30IMG.a.complete&&S30IMG.a.naturalWidth>0),
          wallW:S30IMG.a?S30IMG.a.naturalWidth:0})""")
        flat30 = pg.locator("#flat").screenshot()
        if shots_dir:
            pg.screenshot(path=os.path.join(shots_dir, "02_三十卷谱系.png"),
                          full_page=True)

        # ⑬ 工序轨档
        pg.click('button[data-mode="process"]')
        pg.wait_for_timeout(900)
        pr = pg.evaluate("""() => ({mode:S.mode})""")
        flatpr = pg.locator("#flat").screenshot()
        if shots_dir:
            pg.screenshot(path=os.path.join(shots_dir, "03_工序轨.png"),
                          full_page=True)

        # ⑪⑩⑨ 档回归
        pg.click('button[data-mode="docs"]')
        pg.wait_for_timeout(800)
        docs_ok = pg.evaluate("() => S.mode==='docs'")
        pg.click('button[data-mode="innovation"]')
        pg.wait_for_timeout(1000)
        iv_ok = pg.evaluate("""() => S.mode==='innovation' &&
          !!(INIMG.a&&INIMG.a.complete&&INIMG.a.naturalWidth>0) &&
          !!(INIMG.b&&INIMG.b.complete&&INIMG.b.naturalWidth>0)""")
        pg.click('button[data-mode="classical"]')
        pg.wait_for_timeout(800)
        cl_ok = pg.evaluate("""() => S.mode==='classical' &&
          !!(CLIMG&&CLIMG.complete&&CLIMG.naturalWidth>0)""")

        # 补谱 10 件逐件可点
        gap_keys = ["liuye", "youchui", "biqi", "guaner", "congshi",
                    "donggua", "chuji", "tiliang", "douli", "sifang"]
        pg.click('button[data-mode="3d"]')
        pg.wait_for_timeout(300)
        gaps = []
        for k in gap_keys:
            pg.click('#cases button[data-key="%s"]' % k)
            pg.wait_for_timeout(200)
            gaps.append(pg.evaluate("""() => ({key:cur.key,group:cur.group,
              verts:cur.verts.length/3})"""))
        if shots_dir:
            pg.click('#cases button[data-key="douli"]')
            pg.wait_for_timeout(300)
            pg.screenshot(path=os.path.join(shots_dir, "04_补谱_斗笠碗.png"),
                          full_page=True)

        # S 母本 6 个
        cycle = []
        for i in range(6):
            pg.click("#scroll")
            pg.wait_for_timeout(260)
            cycle.append(pg.evaluate("""() => ({name:S.scroll,
              w:meshObj&&meshObj.material.map&&meshObj.material.map.image?
                meshObj.material.map.image.naturalWidth:0,
              seam:DATA.scrolls[S.scroll].seam.seam_ratio})"""))

        # 受理队列仍可点
        pg.click('#cases button[data-key="ai_guided_v3"]')
        pg.wait_for_timeout(280)
        intake = pg.evaluate("() => ({key:cur.key,group:cur.group})")

        # 拖拽旋转（B27 护栏：页面变长，必须先滚进视口）
        pg.click('#cases button[data-key="zhihu"]')
        pg.wait_for_timeout(300)
        pg.evaluate("() => document.querySelector('#gl').scrollIntoView("
                    "{block:'center'})")
        pg.wait_for_timeout(300)
        box = pg.locator("#gl").bounding_box()
        assert box["y"] >= 0 and box["y"] + box["height"] * .5 < 980, \
            "canvas 未进入视口（B27 回归）: %s" % box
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
    expected = {"classical": 16, "classical2": 4, "gap": 10,
                "legacy": 5, "intake": 11, "gen4": 4, "gen5": 3}
    rows = st["scroll30Rows"]
    ok = (st["renderer"] and st["grid"] and st["mesh"] and st["glaze"]
          and st["bandsObj"] and st["texLoaded"] and st["texW"] >= 1024
          and st["caseN"] == 53 and st["scrollN"] == 6
          and st["groups"] == expected and st["focus"] == "zhihu"
          and "53 器型七组" in st["gateText"]
          and "30/30 闭合" in st["gateText"]
          and "符合 16 / 部分 4 / 待做 2" in st["gateText"]
          and st["grpN"] == 7 and st["pendN"] == 11
          and st["caseBtnN"] == 53
          and st["scroll30Closed"] == 30 and st["scroll30Count"] == 30
          and len(rows) == 30 and all(r["status"] == "已闭合" for r in rows)
          and all(.68 <= r["seam"] <= 1.21 for r in rows)
          and .68 <= st["scroll30Range"][0] and st["scroll30Range"][1] <= 1.21
          and st["processColors"] == 4 and st["processStages"] == 4
          and st["processOrder"] == 5
          and st["docCounts"] == {"符合": 16, "部分符合": 4, "待做": 2}
          and st["singleVar"] and len(gl1) > 10000
          and s30["mode"] == "scroll30" and s30["wallOk"]
          and s30["wallW"] >= 1000 and len(flat30) > 10000
          and pr["mode"] == "process" and len(flatpr) > 10000
          and docs_ok and iv_ok and cl_ok
          and [x["key"] for x in gaps] == gap_keys
          and all(x["group"] == "gap" and x["verts"] > 1000 for x in gaps)
          and len(set(x["name"] for x in cycle)) == 6
          and all(x["w"] >= 1024 and .68 <= x["seam"] <= 1.21
                  for x in cycle)
          and intake["key"] == "ai_guided_v3"
          and intake["group"] == "intake"
          and hashlib.md5(gl1).hexdigest() != hashlib.md5(gl2).hexdigest()
          and abs(yaw - .62) > .3
          and not errs and off["ok"])
    return {"ok": bool(ok), "html": os.path.relpath(html_path, ROOT),
            "runtime": {k: v for k, v in st.items() if k != "scroll30Rows"},
            "scroll30": {"mode": s30["mode"], "wall_ok": s30["wallOk"],
                         "wall_w": s30["wallW"], "png_bytes": len(flat30)},
            "process": {"mode": pr["mode"], "png_bytes": len(flatpr)},
            "docs_ok": docs_ok, "innovation_regression_ok": iv_ok,
            "classical_regression_ok": cl_ok,
            "gap_cases": gaps, "scroll_cycle": cycle,
            "intake_still_clickable": intake,
            "drag_changed_pixels": hashlib.md5(gl1).hexdigest() !=
                                   hashlib.md5(gl2).hexdigest(),
            "yaw_after_drag": round(yaw, 3), "offline": off,
            "console_page_errors": errs,
            "judge": ("chromium 实开：53 器型七组 / ⑫ 三十卷 30/30 闭合 / "
                      "⑬ 工序轨 4 色 5 阶段 / ⑪⑩⑨ 档回归 / 补谱 10 件逐件 / "
                      "6 母本 / 受理队列仍可点 / 拖拽像素变化 / 0 错误 / 零外链")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", default=os.path.join(
        ROOT, "out/v34/全部推进_拓扑线框可旋转3D.html"))
    ap.add_argument("--shots", default=None)
    ap.add_argument("--report", default=os.path.join(
        ROOT, "examples/v34/v34_browser_report.json"))
    a = ap.parse_args()
    r = run(a.html, a.shots)
    with open(a.report, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: r[k] for k in ("ok", "scroll30", "process",
                                        "console_page_errors")},
                     ensure_ascii=False, indent=2)[:1600])
    print("v3.4 browser verification:", "passed" if r["ok"] else "FAILED")
    sys.exit(0 if r["ok"] else 1)


if __name__ == "__main__":
    main()
