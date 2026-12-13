#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.7 验收：V13 独立页四档 + 主页面 ⑯ 档 / 7 相 / 回归。"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d  # noqa: E402


def run(v13_path: str, main_path: str,
        shots_dir: str | None = None) -> dict:
    from playwright.sync_api import sync_playwright
    errs = []
    with sync_playwright() as p:
        exe = "/usr/local/bin/chromium" if os.path.exists("/usr/local/bin/chromium") else None
        b = p.chromium.launch(headless=True, executable_path=exe,
                              args=["--enable-webgl", "--use-gl=angle",
                                    "--use-angle=swiftshader",
                                    "--enable-unsafe-swiftshader",
                                    "--ignore-gpu-blocklist", "--no-sandbox"])
        # ---- 独立页 ----
        pg = b.new_page(viewport={"width": 1180, "height": 900})
        pg.on("console", lambda m: errs.append("v13:console:%s" % m.text)
              if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append("v13:pageerror:%s" % e))
        pg.goto("file://" + os.path.abspath(v13_path),
                wait_until="load", timeout=240000)
        pg.wait_for_timeout(2200)
        st13 = pg.evaluate("""() => ({three:THREE.REVISION,renderer:!!renderer,
          obj:!!obj,tier:tier,n:DATA.models.length,
          tiers:DATA.models.map(x=>x.facets),
          sameProfile:new Set(DATA.models.map(x=>x.profile_points)).size===1,
          distinct:new Set(DATA.models.map(x=>x.sha256)).size===4,
          seams:DATA.models.map(x=>x.seam),
          cos:DATA.models.map(x=>x.circumradius_vs_edge_projection),
          btnN:document.querySelectorAll('#tiers button').length,
          hud:document.querySelector('#hud').textContent.slice(0,80),
          gate:document.querySelector('#gate').textContent.slice(0,100)})""")
        shots = []
        tier_pix = []
        for i in range(4):
            pg.click('#tiers button:nth-child(%d)' % (i + 1))
            pg.wait_for_timeout(420)
            tier_pix.append(pg.locator("#gl").screenshot())
            if shots_dir and i in (0, 3):
                os.makedirs(shots_dir, exist_ok=True)
                q = os.path.join(shots_dir, "v13_%d棱.png" % [4, 6, 8, 12][i])
                pg.screenshot(path=q, full_page=True)
                shots.append(q)
        # 拖拽
        box = pg.locator("#gl").bounding_box()
        pg.mouse.move(box["x"] + box["width"] * .5,
                      box["y"] + box["height"] * .5)
        pg.mouse.down()
        pg.mouse.move(box["x"] + box["width"] * .72,
                      box["y"] + box["height"] * .58, steps=8)
        pg.mouse.up()
        pg.wait_for_timeout(260)
        v13_yaw = float(pg.evaluate("() => yaw"))
        v13_after = pg.locator("#gl").screenshot()
        pg.close()

        # ---- 主页面 ----
        pg = b.new_page(viewport={"width": 1280, "height": 980})
        pg.on("console", lambda m: errs.append("main:console:%s" % m.text)
              if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append("main:pageerror:%s" % e))
        pg.goto("file://" + os.path.abspath(main_path),
                wait_until="load", timeout=300000)
        pg.wait_for_timeout(3600)
        st = pg.evaluate("""() => ({renderer:!!renderer,grid:!!gridObj,
          mesh:!!meshObj,glaze:!!glazeObj,bandsObj:!!bandsObj,
          caseN:DATA.cases.length,groups:(function(){const o={};
            DATA.cases.forEach(x=>o[x.group]=(o[x.group]||0)+1);return o})(),
          phasesN:DATA.phases.length,phaseNames:DATA.phases.map(x=>x.name),
          engineN:DATA.engine.models.length,
          engineCos:DATA.engine.models.map(x=>x.circumradius_vs_edge_projection),
          atlasN:DATA.atlas.forms.length,
          gateText:document.querySelector('#gate').textContent.trim(),
          footer:document.querySelector('header p').textContent,
          grpN:document.querySelectorAll('#cases button.grp').length,
          caseBtnN:document.querySelectorAll('#cases button[data-key]').length,
          texW:meshObj&&meshObj.material.map&&meshObj.material.map.image?
               meshObj.material.map.image.naturalWidth:0})""")
        # ⑯ 档
        pg.click('button[data-mode="engine"]')
        pg.wait_for_timeout(900)
        eng = pg.evaluate("() => ({mode:S.mode})")
        eng_png = pg.locator("#flat").screenshot()
        if shots_dir:
            pg.screenshot(path=os.path.join(shots_dir, "main_16引擎轨.png"),
                          full_page=True)
        # P 相 7 档全切
        cycle = []
        for i in range(7):
            pg.click("#phase")
            pg.wait_for_timeout(220)
            cycle.append(pg.evaluate(
                "() => ({i:S.phase,name:DATA.phases[S.phase].name})"))
        # 回归 ⑮ / ⑭ / ⑪
        regress = {}
        for mode, label in (("atlas", "⑮"), ("mandala", "⑭"),
                            ("docs", "⑪")):
            pg.click('button[data-mode="%s"]' % mode)
            pg.wait_for_timeout(600)
            regress[label] = pg.evaluate("() => S.mode==='%s'" % mode)
        # 受理队列
        pg.click('button[data-mode="3d"]')
        pg.click('#cases button[data-key="ai_guided_v3"]')
        pg.wait_for_timeout(300)
        intake = pg.evaluate("() => ({key:cur.key,group:cur.group})")
        # 拖拽（B27 护栏）
        pg.click('#cases button[data-key="zhuiba"]')
        pg.evaluate("() => document.querySelector('#gl').scrollIntoView("
                    "{block:'center'})")
        pg.wait_for_timeout(300)
        box = pg.locator("#gl").bounding_box()
        gl1 = pg.locator("#gl").screenshot()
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

    off13 = wire3d.offline_check(open(v13_path, encoding="utf-8").read())
    off = wire3d.offline_check(open(main_path, encoding="utf-8").read())
    ok = (st13["renderer"] and st13["obj"] and st13["n"] == 4
          and st13["tiers"] == [4, 6, 8, 12] and st13["sameProfile"]
          and st13["distinct"] and st13["btnN"] >= 7
          and all(.68 <= x <= 1.21 for x in st13["seams"])
          and st13["cos"] == [.7071, .8660, .9239, .9659]
          and "cos" in st13["gate"]
          and len(set(hashlib.md5(x).hexdigest() for x in tier_pix)) == 4
          and hashlib.md5(tier_pix[3]).hexdigest() !=
              hashlib.md5(v13_after).hexdigest()
          and abs(v13_yaw - .62) > .3
          and st["renderer"] and st["mesh"] and st["glaze"]
          and st["bandsObj"] and st["texW"] >= 1024
          and st["caseN"] == 77 and st["caseBtnN"] == 77
          and st["phasesN"] == 7 and st["engineN"] == 4
          and st["engineCos"] == [.7071, .8660, .9239, .9659]
          and st["atlasN"] == 24 and st["grpN"] == 8
          and "V13 四档独立页与一型六相已补齐" in st["gateText"]
          and "有真实产物才升格" in st["gateText"]
          and "仍未做" not in st["gateText"]
          and "v3.7" in st["footer"]
          and eng["mode"] == "engine" and len(eng_png) > 10000
          and len(set(x["name"] for x in cycle)) == 7
          and [x["name"] for x in cycle] ==
              ["汝窑开片", "宜兴紫泥", "德化白瓷", "染付回纹带",
               "白瓷描金", "几何彩陶", "素坯"]
          and all(regress.values())
          and intake == {"key": "ai_guided_v3", "group": "intake"}
          and hashlib.md5(gl1).hexdigest() != hashlib.md5(gl2).hexdigest()
          and abs(yaw - .62) > .3
          and not errs and off13["ok"] and off["ok"])
    return {"ok": bool(ok), "v13": st13, "v13_yaw": round(v13_yaw, 3),
            "v13_tier_pixels_distinct":
                len(set(hashlib.md5(x).hexdigest() for x in tier_pix)),
            "v13_drag_changed": hashlib.md5(tier_pix[3]).hexdigest() !=
                                hashlib.md5(v13_after).hexdigest(),
            "main": st, "engine_view": {"mode": eng["mode"],
                                        "png_bytes": len(eng_png)},
            "phase_cycle": cycle, "mode_regression": regress,
            "intake_still_clickable": intake,
            "main_drag_changed": hashlib.md5(gl1).hexdigest() !=
                                 hashlib.md5(gl2).hexdigest(),
            "yaw_after_drag": round(yaw, 3),
            "offline_v13": off13, "offline_main": off,
            "console_page_errors": errs,
            "shots": shots,
            "judge": "chromium 双页实开：4 档独立页 / ⑯ 档 / 7 相 / "
                     "⑮⑭⑪ 回归 / 受理队列 / 双拖拽像素变化 / 0 错误 / 零外链"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--v13", default=os.path.join(
        ROOT, "out/v37/V13四档棱线独立页.html"))
    ap.add_argument("--main", default=os.path.join(
        ROOT, "out/v37/继续_拓扑线框可旋转3D.html"))
    ap.add_argument("--shots", default=None)
    ap.add_argument("--report", default=os.path.join(
        ROOT, "examples/v37/v37_browser_report.json"))
    a = ap.parse_args()
    r = run(a.v13, a.main, a.shots)
    os.makedirs(os.path.dirname(a.report), exist_ok=True)
    with open(a.report, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: r[k] for k in ("ok", "v13", "v13_yaw",
                                        "v13_tier_pixels_distinct",
                                        "main", "engine_view",
                                        "console_page_errors")},
                     ensure_ascii=False, indent=2)[:3400])
    print("v3.7 browser verification:", "passed" if r["ok"] else "FAILED")
    sys.exit(0 if r["ok"] else 1)


if __name__ == "__main__":
    main()
