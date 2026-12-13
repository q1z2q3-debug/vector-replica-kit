#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.6 主产物页真实浏览器验收：77 器型八组 / ⑮ 总谱 / 补谱二批 / 回归。"""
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
                timeout=300000)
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
          atlasN:DATA.atlas.forms.length,
          atlasGate:DATA.atlas.gate,
          atlasFamily:DATA.atlas.family_line,
          atlasGapsN:DATA.atlas.gaps.length,
          scrollNow:DATA.scrolls[S.scroll].seam.seam_ratio,
          singleVar:cur.structure.shape_unchanged})""")
        gl1 = pg.locator("#gl").screenshot()
        if shots_dir:
            os.makedirs(shots_dir, exist_ok=True)
            pg.screenshot(path=os.path.join(shots_dir, "01_全部跑_默认.png"),
                          full_page=True)

        # 第二批 24 件逐族抽 7 件渲染
        picks = ["zhuiba", "xigua", "lianzuo", "sengmao",
                 "gaozu", "shierleng", "geshi"]
        rendered = []
        for key in picks:
            pg.click('#cases button[data-key="%s"]' % key)
            pg.wait_for_timeout(300)
            rendered.append(pg.evaluate("""() => ({key:cur.key,title:cur.title,
              group:cur.group,verts:cur.verts.length/3,
              w:meshObj&&meshObj.material.map&&meshObj.material.map.image?
                meshObj.material.map.image.naturalWidth:0})"""))
            if shots_dir and key == "gaozu":
                pg.screenshot(path=os.path.join(shots_dir, "02_补谱_高足杯.png"),
                              full_page=True)

        # ⑮ 器型总谱档
        pg.click('button[data-mode="atlas"]')
        pg.wait_for_timeout(1100)
        atlas_view = pg.evaluate("""() => ({mode:S.mode})""")
        flat_atlas = pg.locator("#flat").screenshot()
        if shots_dir:
            pg.screenshot(path=os.path.join(shots_dir, "03_器型总谱.png"),
                          full_page=True)
        # 回归 ⑭ / ⑬ / ⑫ / ⑪ 档
        regress = {}
        for mode, label in (("mandala", "⑭"), ("process", "⑬"),
                            ("scroll30", "⑫"), ("docs", "⑪")):
            pg.click('button[data-mode="%s"]' % mode)
            pg.wait_for_timeout(720)
            regress[label] = pg.evaluate(
                "() => S.mode==='%s'" % mode)

        # S 母本 6 全切
        cycle = []
        for i in range(6):
            pg.click("#scroll")
            pg.wait_for_timeout(280)
            cycle.append(pg.evaluate("""() => ({name:S.scroll,
              w:meshObj&&meshObj.material.map&&meshObj.material.map.image?
                meshObj.material.map.image.naturalWidth:0,
              seam:DATA.scrolls[S.scroll].seam.seam_ratio})"""))

        # 受理队列仍可点
        pg.click('button[data-mode="3d"]')
        pg.wait_for_timeout(250)
        pg.click('#cases button[data-key="ai_guided_v3"]')
        pg.wait_for_timeout(320)
        intake = pg.evaluate("() => ({key:cur.key,group:cur.group})")

        # 拖拽（B27：先滚进视口）
        pg.click('#cases button[data-key="zhuiba"]')
        pg.wait_for_timeout(300)
        pg.evaluate("() => document.querySelector('#gl').scrollIntoView("
                    "{block:'center'})")
        pg.wait_for_timeout(320)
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
          and st["caseN"] == 77 and st["scrollN"] == 6
          and st["groups"] == {"classical": 16, "classical2": 4,
                               "legacy": 5, "intake": 11, "gen4": 4,
                               "gen5": 3, "gap": 10, "gap2": 24}
          and st["grpN"] == 8 and st["pendN"] == 11
          and st["caseBtnN"] == 77
          and "77 器型八组" in st["gateText"]
          and "第二批 24 件 / 7 族" in st["gateText"]
          and "V13 四档棱线独立大页" in st["gateText"]
          and st["atlasN"] == 24 and st["atlasGate"]["checks_n"] == 12
          and st["atlasGate"]["passed"] is True
          and st["atlasGate"]["canonical_total"] == 52
          and "碗杯盘类 6" in st["atlasFamily"]
          and st["atlasGapsN"] >= 5
          and st["singleVar"] and 0.68 <= st["scrollNow"] <= 1.21
          and [x["key"] for x in rendered] == picks
          and all(x["group"] == "gap2" and x["verts"] > 1000
                  and x["w"] >= 1024 for x in rendered)
          and atlas_view["mode"] == "atlas" and len(flat_atlas) > 10000
          and all(regress.values())
          and len(set(x["name"] for x in cycle)) == 6
          and all(x["w"] >= 1024 and 0.68 <= x["seam"] <= 1.21
                  for x in cycle)
          and intake == {"key": "ai_guided_v3", "group": "intake"}
          and len(gl1) > 10000
          and hashlib.md5(gl1).hexdigest() != hashlib.md5(gl2).hexdigest()
          and abs(yaw - .62) > .3
          and not errs and off["ok"])
    return {"ok": bool(ok), "html": os.path.relpath(html_path, ROOT),
            "runtime": st, "rendered_gap2": rendered,
            "atlas_view": {"mode": atlas_view["mode"],
                           "png_bytes": len(flat_atlas)},
            "mode_regression": regress, "scroll_cycle": cycle,
            "intake_still_clickable": intake,
            "drag_changed_pixels": hashlib.md5(gl1).hexdigest() !=
                                   hashlib.md5(gl2).hexdigest(),
            "yaw_after_drag": round(yaw, 3), "offline": off,
            "console_page_errors": errs,
            "judge": ("chromium 实开：77 器型八组 / ⑮ 器型总谱 / "
                      "补谱二批 7 族抽样渲染 / ⑭⑬⑫⑪ 档回归 / "
                      "6 母本 / 受理队列仍可点 / 拖拽像素变化 / "
                      "0 错误 / 零外链")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", default=os.path.join(
        ROOT, "out/v36/全部跑_拓扑线框可旋转3D.html"))
    ap.add_argument("--shots", default=None)
    ap.add_argument("--report", default=os.path.join(
        ROOT, "examples/v36/v36_browser_report.json"))
    a = ap.parse_args()
    r = run(a.html, a.shots)
    with open(a.report, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: r[k] for k in ("ok", "runtime",
                                        "rendered_gap2", "atlas_view",
                                        "console_page_errors")},
                     ensure_ascii=False, indent=2)[:3400])
    print("v3.6 browser verification:", "passed" if r["ok"] else "FAILED")
    sys.exit(0 if r["ok"] else 1)


if __name__ == "__main__":
    main()
