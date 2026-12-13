#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.5 主产物页浏览器验收：⑭ 档双母本 + 7 帧 / 全档回归 / 快照自举。"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d   # noqa: E402
import snapshot  # noqa: E402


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
        st = pg.evaluate("""() => ({mode:S.mode,key:cur.key,
          renderer:!!renderer,grid:!!gridObj,mesh:!!meshObj,
          texLoaded:!!(meshObj&&meshObj.material.map&&meshObj.material.map.image&&
                       meshObj.material.map.image.complete),
          caseN:DATA.cases.length,
          groups:(function(){const o={};DATA.cases.forEach(
            function(x){o[x.group]=(o[x.group]||0)+1});return o})(),
          gateText:document.querySelector('#gate').textContent.trim(),
          grpN:document.querySelectorAll('#cases button.grp').length,
          mandalaCounts:DATA.mandala.counts,
          mandalaYaws:DATA.mandala.yaws,
          mandalaLines:DATA.mandala.lines.length,
          docCounts:DATA.docs.alignment.counts,
          singleVar:cur.structure.shape_unchanged})""")
        gl1 = pg.locator("#gl").screenshot()
        if shots_dir:
            os.makedirs(shots_dir, exist_ok=True)
            pg.screenshot(path=os.path.join(shots_dir, "01_继续进度_默认.png"),
                          full_page=True)

        # ⑭ 几何母本与七角度档
        pg.click('button[data-mode="mandala"]')
        pg.wait_for_timeout(1600)
        md = pg.evaluate("""() => ({mode:S.mode,
          aOk:!!(MIMG.a&&MIMG.a.complete&&MIMG.a.naturalWidth>0),
          bOk:!!(MIMG.b&&MIMG.b.complete&&MIMG.b.naturalWidth>0),
          frames:MIMG.f.length,
          frameOk:MIMG.f.filter(function(x){return x.complete&&
            x.naturalWidth>0}).length})""")
        flat_md = pg.locator("#flat").screenshot()
        if shots_dir:
            pg.screenshot(path=os.path.join(shots_dir, "02_母本与七角度.png"),
                          full_page=True)

        # ⑫⑬⑪⑩⑨ 回归
        pg.click('button[data-mode="scroll30"]')
        pg.wait_for_timeout(1100)
        s30 = pg.evaluate("""() => S.mode==='scroll30' &&
          !!(S30IMG.a&&S30IMG.a.complete&&S30IMG.a.naturalWidth>0)""")
        pg.click('button[data-mode="process"]')
        pg.wait_for_timeout(700)
        pr = pg.evaluate("() => S.mode==='process'")
        pg.click('button[data-mode="docs"]')
        pg.wait_for_timeout(600)
        docs = pg.evaluate("() => S.mode==='docs'")
        pg.click('button[data-mode="innovation"]')
        pg.wait_for_timeout(900)
        iv = pg.evaluate("""() => S.mode==='innovation' &&
          !!(INIMG.a&&INIMG.a.complete&&INIMG.a.naturalWidth>0)""")
        pg.click('button[data-mode="classical"]')
        pg.wait_for_timeout(700)
        cl = pg.evaluate("""() => S.mode==='classical' &&
          !!(CLIMG&&CLIMG.complete&&CLIMG.naturalWidth>0)""")

        # 快捷键 W 与 6 母本
        pg.click('button[data-mode="3d"]')
        pg.keyboard.press("w")
        pg.wait_for_timeout(400)
        keyW = pg.evaluate("() => S.mode")
        cycle = []
        for i in range(6):
            pg.click("#scroll")
            pg.wait_for_timeout(220)
            cycle.append(pg.evaluate("""() => ({name:S.scroll,
              seam:DATA.scrolls[S.scroll].seam.seam_ratio})"""))

        # 拖拽（B27 视口护栏）：W 快捷键后 mode 仍是 mandala，
        # #gl 为 display:none 导致 bbox=None → 验收器自身缺陷，先切回 3d。
        pg.click('button[data-mode="3d"]')
        pg.wait_for_timeout(250)
        pg.click('#cases button[data-key="zhihu"]')
        pg.wait_for_timeout(280)
        pg.evaluate("() => document.querySelector('#gl').scrollIntoView("
                    "{block:'center'})")
        pg.wait_for_timeout(300)
        box = pg.locator("#gl").bounding_box()
        assert box["y"] >= 0 and box["y"] + box["height"] * .5 < 980, \
            "canvas 未进视口（B27 回归）: %s" % box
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
    ok = (st["renderer"] and st["grid"] and st["mesh"] and st["texLoaded"]
          and st["caseN"] == 53 and st["groups"] == expected
          and "待做 0" in st["gateText"]
          and "自举快照" in st["gateText"]
          and "53 器型七组" in st["gateText"]
          and st["grpN"] == 7
          and st["docCounts"] == {"符合": 18, "部分符合": 4}
          and st["mandalaCounts"] == {"符合": 18, "部分符合": 4}
          and len(st["mandalaYaws"]) == 7
          and abs(st["mandalaYaws"][1] - 360 / 7) < .01
          and st["mandalaLines"] >= 6
          and st["singleVar"] and len(gl1) > 10000
          and md["mode"] == "mandala" and md["aOk"] and md["bOk"]
          and md["frames"] == 7 and md["frameOk"] == 7
          and len(flat_md) > 10000
          and s30 and pr and docs and iv and cl
          and keyW == "mandala"
          and len(set(x["name"] for x in cycle)) == 6
          and all(.68 <= x["seam"] <= 1.21 for x in cycle)
          and hashlib.md5(gl1).hexdigest() != hashlib.md5(gl2).hexdigest()
          and abs(yaw - .62) > .3
          and not errs and off["ok"])
    return {"ok": bool(ok), "html": os.path.relpath(html_path, ROOT),
            "runtime": st, "mandala_view": md,
            "mandala_png_bytes": len(flat_md),
            "regressions": {"scroll30": s30, "process": pr, "docs": docs,
                            "innovation": iv, "classical": cl,
                            "key_W": keyW},
            "scroll_cycle": cycle,
            "drag_changed_pixels": hashlib.md5(gl1).hexdigest() !=
                                   hashlib.md5(gl2).hexdigest(),
            "yaw_after_drag": round(yaw, 3), "offline": off,
            "console_page_errors": errs,
            "judge": ("chromium 实开：⑭ 双母本 + 7 帧全解码 / 22 条零待做 / "
                      "⑫⑬⑪⑩⑨ 档回归 / W 快捷键 / 6 母本 / 拖拽像素变化 / "
                      "0 错误 / 零外链")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", default=os.path.join(
        ROOT, "out/v35/继续进度_拓扑线框可旋转3D.html"))
    ap.add_argument("--shots", default=None)
    ap.add_argument("--report", default=os.path.join(
        ROOT, "examples/v35/v35_browser_report.json"))
    a = ap.parse_args()
    r = run(a.html, a.shots)
    with open(a.report, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: r[k] for k in ("ok", "mandala_view",
                                        "regressions",
                                        "console_page_errors")},
                     ensure_ascii=False, indent=2)[:1500])
    print("v3.5 browser verification:", "passed" if r["ok"] else "FAILED")
    sys.exit(0 if r["ok"] else 1)


if __name__ == "__main__":
    main()
