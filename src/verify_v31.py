#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.1 主产物页真实浏览器验收：经典轨优先 / 阶段闸门 / ⑨ 谱系档 / 零外链。"""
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
                timeout=200000)
        pg.wait_for_timeout(3200)
        st = pg.evaluate("""() => ({mode:S.mode,key:cur.key,title:cur.title,
          three:THREE.REVISION,renderer:!!renderer,grid:!!gridObj,mesh:!!meshObj,
          glaze:!!glazeObj,bandsObj:!!bandsObj,
          texLoaded:!!(meshObj&&meshObj.material.map&&meshObj.material.map.image&&
                       meshObj.material.map.image.complete),
          texW:meshObj&&meshObj.material.map&&meshObj.material.map.image?
               meshObj.material.map.image.naturalWidth:0,
          caseN:DATA.cases.length,scrollN:Object.keys(DATA.scrolls).length,
          tracks:(function(){const o={};DATA.cases.forEach(
            function(x){o[x.track]=(o[x.track]||0)+1});return o})(),
          focus:DATA.focus,
          gateText:document.querySelector('#gate').textContent.trim(),
          grpN:document.querySelectorAll('#cases button.grp').length,
          pendN:document.querySelectorAll('#cases button.pend').length,
          caseBtnN:document.querySelectorAll('#cases button[data-key]').length,
          classicalN:DATA.classical.table.length,
          meipingRatio:DATA.classical.table[1].ratio,
          meipingH:DATA.classical.table[1].h,
          gourdH:DATA.classical.table[11].h,
          gateChecks:Object.keys(DATA.classical.gate.checks).length,
          gateStarted:DATA.classical.gate.started,
          criticDecision:DATA.classical.critic.decision,
          criticN:DATA.classical.critic.n,
          scrollNow:DATA.scrolls[S.scroll].seam.seam_ratio,
          singleVar:cur.structure.shape_unchanged})""")
        gl1 = pg.locator("#gl").screenshot()
        if shots_dir:
            os.makedirs(shots_dir, exist_ok=True)
            pg.screenshot(path=os.path.join(shots_dir, "01_经典轨_大缸默认.png"),
                          full_page=True)

        # 用户点名三件逐件渲染
        named = []
        for key, expect in (("gang_long", "大龙缸"),
                            ("meiping_c", "梅瓶"),
                            ("yuhuchun", "玉壶春")):
            pg.click('#cases button[data-key="%s"]' % key)
            pg.wait_for_timeout(420)
            named.append(pg.evaluate("""() => ({key:cur.key,title:cur.title,
              verts:cur.verts.length/3,
              w:meshObj&&meshObj.material.map&&meshObj.material.map.image?
                meshObj.material.map.image.naturalWidth:0})"""))
            if shots_dir and key == "yuhuchun":
                pg.screenshot(path=os.path.join(shots_dir, "02_玉壶春瓶.png"),
                              full_page=True)

        # ⑨ 经典谱系档
        pg.click('button[data-mode="classical"]')
        pg.wait_for_timeout(1200)
        cl = pg.evaluate("""() => ({mode:S.mode,
          loaded:!!(CLIMG&&CLIMG.complete&&CLIMG.naturalWidth>0),
          w:CLIMG?CLIMG.naturalWidth:0})""")
        flat_cl = pg.locator("#flat").screenshot()
        if shots_dir:
            pg.screenshot(path=os.path.join(shots_dir, "03_经典谱系_闸门.png"),
                          full_page=True)

        # S 母本 6 个全切
        scroll_cycle = []
        for i in range(6):
            pg.click("#scroll")
            pg.wait_for_timeout(340)
            scroll_cycle.append(pg.evaluate("""() => ({name:S.scroll,
              w:meshObj&&meshObj.material.map&&meshObj.material.map.image?
                meshObj.material.map.image.naturalWidth:0,
              seam:DATA.scrolls[S.scroll].seam.seam_ratio})"""))

        # 创新轨仍可点（挂起不删除），且置灰
        pg.click('button[data-mode="3d"]')
        pg.wait_for_timeout(250)
        pg.click('#cases button[data-key="ai_guided_v3"]')
        pg.wait_for_timeout(400)
        innov = pg.evaluate("""() => ({key:cur.key,track:cur.track,
          title:cur.title})""")

        # 拖拽旋转
        pg.click('#cases button[data-key="gang_long"]')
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
          and st["caseN"] == 32 and st["scrollN"] == 6
          and st["tracks"] == {"classical": 16, "legacy": 5,
                               "innovation": 11}
          and st["focus"] == "gang_long" and st["key"] == "gang_long"
          and "大龙缸" in st["title"]
          and "闸门已开" in st["gateText"] and "不启动创新" in st["gateText"]
          and st["grpN"] == 3 and st["pendN"] == 11
          and st["caseBtnN"] == 32
          and st["classicalN"] == 14
          and abs(st["meipingRatio"] - 1.6462) < .001
          and st["meipingH"] == 1244 and st["gourdH"] == 1387
          and st["gateChecks"] == 9 and st["gateStarted"] is False
          and st["criticDecision"] == "不采纳" and st["criticN"] >= 3
          and st["singleVar"] and 0.68 <= st["scrollNow"] <= 1.21
          and all(x["verts"] > 1000 and x["w"] >= 1024 for x in named)
          and [x["key"] for x in named] ==
              ["gang_long", "meiping_c", "yuhuchun"]
          and cl["mode"] == "classical" and cl["loaded"]
          and cl["w"] > 800 and len(flat_cl) > 10000
          and len(set(x["name"] for x in scroll_cycle)) == 6
          and all(x["w"] >= 1024 and 0.68 <= x["seam"] <= 1.21
                  for x in scroll_cycle)
          and innov["key"] == "ai_guided_v3"
          and len(gl1) > 10000
          and hashlib.md5(gl1).hexdigest() != hashlib.md5(gl2).hexdigest()
          and abs(yaw - .62) > .3
          and not errs and off["ok"])
    return {"ok": bool(ok), "html": os.path.relpath(html_path, ROOT),
            "runtime": st, "named_classics": named,
            "classical_view": {"loaded": cl["loaded"], "w": cl["w"],
                               "png_bytes": len(flat_cl)},
            "scroll_cycle": scroll_cycle, "innovation_still_clickable": innov,
            "drag_changed_pixels": hashlib.md5(gl1).hexdigest() !=
                                   hashlib.md5(gl2).hexdigest(),
            "yaw_after_drag": round(yaw, 3), "offline": off,
            "console_page_errors": errs,
            "judge": ("chromium 实开：32 器型三轨分组 / 用户点名三件渲染 / "
                      "⑨ 经典谱系档 / 闸门未启动创新 / 6 母本解码 / "
                      "拖拽像素变化 / 0 错误 / 零外链")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", default=os.path.join(
        ROOT, "out/v31/经典形制_拓扑线框可旋转3D.html"))
    ap.add_argument("--shots", default=None)
    ap.add_argument("--report", default=os.path.join(
        ROOT, "examples/v31/v31_browser_report.json"))
    a = ap.parse_args()
    r = run(a.html, a.shots)
    with open(a.report, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: r[k] for k in ("ok", "runtime", "named_classics",
                                        "classical_view",
                                        "console_page_errors")},
                     ensure_ascii=False, indent=2)[:3200])
    print("v3.1 browser verification:", "passed" if r["ok"] else "FAILED")
    sys.exit(0 if r["ok"] else 1)


if __name__ == "__main__":
    main()
