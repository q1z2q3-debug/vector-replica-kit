#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.9 验收：独立图册翻页/搜索/族筛选/全表 + 主页面 ⑱ 档 + 回归。"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d  # noqa: E402


def run(atlas_path: str, main_path: str,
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
        # ---- 图册页 ----
        pg = b.new_page(viewport={"width": 1280, "height": 1000})
        pg.on("console", lambda m: errs.append("atlas:console:%s" % m.text)
              if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append("atlas:pageerror:%s" % e))
        pg.goto("file://" + os.path.abspath(atlas_path),
                wait_until="load", timeout=240000)
        pg.wait_for_timeout(1200)
        a = pg.evaluate("""() => ({rows:DATA.rows.length,
          gate:DATA.gate,groups:DATA.groups,
          exceptions:DATA.legacy_exceptions.length,
          cards:document.querySelectorAll('#grid .card').length,
          canvases:document.querySelectorAll('#grid canvas').length,
          famN:document.querySelectorAll('#fam option').length,
          pinfo:document.querySelector('#pinfo').textContent,
          gateText:document.querySelector('#gate').textContent,
          foot:document.querySelector('#foot').textContent})""")
        # canvas 真的画了东西（非全白）
        cv_pixels = []
        for i in range(min(3, a["canvases"])):
            cv_pixels.append(len(pg.locator(
                "#grid canvas").nth(i).screenshot()))
        # B46：三视区都要有墨线，且正/侧视区中心两侧都要有轮廓
        # （只画右半边也会"有像素"，必须查左右分布）
        zones = pg.evaluate("""() => {
          const cv=document.querySelector('#grid canvas'),
                c=cv.getContext('2d'),w=cv.width,h=cv.height,cw=w/3,
                d=c.getImageData(0,0,w,h).data;
          const z=[0,0,0],s=[[0,0],[0,0],[0,0]];
          for(let y=0;y<h;y++)for(let x=0;x<w;x++){
            const i=(y*w+x)*4;
            if(d[i]<100&&d[i+1]<100&&d[i+2]<100){
              const k=Math.min(2,Math.floor(x/cw));z[k]++;
              s[k][x<cw*k+cw/2?0:1]++;
            }}
          return {zones:z,sides:s,w:w,h:h};
        }""")
        if shots_dir:
            os.makedirs(shots_dir, exist_ok=True)
            pg.screenshot(path=os.path.join(shots_dir, "01_图册首页.png"),
                          full_page=True)
        # 翻页
        pg.click("#next")
        pg.wait_for_timeout(400)
        p2 = pg.evaluate("""() => ({info:document.querySelector('#pinfo')
          .textContent,first:document.querySelector('#grid .card h3')
          .textContent})""")
        pg.click("#prev")
        pg.wait_for_timeout(300)
        p1 = pg.evaluate("() => document.querySelector('#pinfo').textContent")
        # 搜索
        pg.fill("#q", "僧帽")
        pg.wait_for_timeout(400)
        search = pg.evaluate("""() => ({n:document.querySelectorAll(
          '#grid .card').length,
          title:document.querySelector('#grid .card h3').textContent,
          info:document.querySelector('#pinfo').textContent})""")
        pg.fill("#q", "")
        pg.wait_for_timeout(300)
        # 族筛选
        pg.select_option("#fam", "碗杯盘类")
        pg.wait_for_timeout(400)
        fam = pg.evaluate("""() => ({n:document.querySelectorAll(
          '#grid .card').length,info:document.querySelector('#pinfo')
          .textContent,
          famText:document.querySelector('#grid .card .k').textContent})""")
        pg.select_option("#fam", "")
        pg.wait_for_timeout(300)
        # 全表模式
        pg.click("#mode")
        pg.wait_for_timeout(500)
        tbl = pg.evaluate("""() => ({rows:document.querySelectorAll(
          '#table tbody tr').length,
          cols:document.querySelectorAll('#table thead th').length,
          visible:getComputedStyle(document.querySelector('#table')).display,
          gridHidden:getComputedStyle(document.querySelector('#grid')).display})""")
        if shots_dir:
            pg.screenshot(path=os.path.join(shots_dir, "02_图册全表.png"),
                          full_page=True)
        pg.click("#mode")
        pg.wait_for_timeout(300)
        # 键盘翻页
        pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(300)
        kb = pg.evaluate("() => document.querySelector('#pinfo').textContent")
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
          caseN:DATA.cases.length,
          caseBtnN:document.querySelectorAll('#cases button[data-key]').length,
          grpN:document.querySelectorAll('#cases button.grp').length,
          catalogN:DATA.catalog.count,samples:DATA.catalog.sample.length,
          catalogGate:DATA.catalog.gate,
          phasesN:DATA.phases.length,engineN:DATA.engine.models.length,
          atlasN:DATA.atlas.forms.length,partsN:DATA.parts.table.length,
          withTube:DATA.cases.filter(x=>x.tube_edges).length,
          gateText:document.querySelector('#gate').textContent.trim(),
          footer:document.querySelector('header p').textContent,
          texW:meshObj&&meshObj.material.map&&meshObj.material.map.image?
               meshObj.material.map.image.naturalWidth:0})""")
        pg.click('button[data-mode="catalog"]')
        pg.wait_for_timeout(950)
        cat_view = pg.evaluate("() => ({mode:S.mode})")
        cat_png = pg.locator("#flat").screenshot()
        if shots_dir:
            pg.screenshot(path=os.path.join(shots_dir, "03_主页面18档.png"),
                          full_page=True)
        regress = {}
        for mode, label in (("parts", "⑰"), ("engine", "⑯"),
                            ("atlas", "⑮"), ("mandala", "⑭"),
                            ("docs", "⑪")):
            pg.click('button[data-mode="%s"]' % mode)
            pg.wait_for_timeout(560)
            regress[label] = pg.evaluate("() => S.mode==='%s'" % mode)
        # P 相 7 档仍全切
        cycle = []
        for i in range(7):
            pg.click("#phase")
            pg.wait_for_timeout(180)
            cycle.append(pg.evaluate(
                "() => DATA.phases[S.phase].name"))
        # 受理队列
        pg.click('button[data-mode="3d"]')
        pg.click('#cases button[data-key="ai_guided_v3"]')
        pg.wait_for_timeout(280)
        intake = pg.evaluate("() => ({key:cur.key,group:cur.group})")
        # 拖拽
        pg.click('#cases button[data-key="shierleng"]')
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

    off_a = wire3d.offline_check(open(atlas_path,
                                     encoding="utf-8").read())
    off = wire3d.offline_check(open(main_path, encoding="utf-8").read())
    # verts 与 v3.6 基线逐点一致
    with open(main_path, encoding="utf-8") as f:
        d = json.loads(re.search(r"const DATA=(\{.*?\});\n",
                                 f.read(), re.S).group(1))
    with open(os.path.join(ROOT, "out/v36/全部跑_拓扑线框可旋转3D.html"),
              encoding="utf-8") as f:
        d36 = json.loads(re.search(r"const DATA=(\{.*?\});\n",
                                   f.read(), re.S).group(1))
    v36map = {x["key"]: x["verts"] for x in d36["cases"]}
    preserved = all(x["verts"] == v36map.get(x["key"])
                    for x in d["cases"]) and len(v36map) == len(d["cases"])

    ok = (a["rows"] == 77 and a["gate"]["passed"] is True
          and a["gate"]["checks_n"] == 14 and a["exceptions"] == 3
          and a["cards"] == 6 and a["canvases"] == 6
          and a["famN"] >= 16 and "1 / 13" in a["pinfo"]
          and "六期 14 项闸门全绿" in a["gateText"]
          and "3 件历史案例轨" in a["gateText"]
          and "v3.9" in a["foot"]
          and all(x > 3000 for x in cv_pixels)
          and all(x > 50 for x in zones["zones"])
          and all(x > 20 for x in zones["sides"][0])
          and all(x > 20 for x in zones["sides"][1])
          and all(x > 20 for x in zones["sides"][2])
          and "2 / 13" in p2["info"] and "1 / 13" in p1
          and "1 / 13" not in p2["info"]
          and search["n"] == 1 and "僧帽" in search["title"]
          and fam["n"] == 6 and "碗杯盘类" in fam["famText"]
          and tbl["rows"] == 77 and tbl["cols"] == 11
          and tbl["visible"] == "block" and tbl["gridHidden"] == "none"
          and "2 / 13" in kb
          and st["renderer"] and st["mesh"] and st["glaze"]
          and st["bandsObj"] and st["texW"] >= 1024
          and st["caseN"] == 77 and st["caseBtnN"] == 77
          and st["grpN"] == 8 and st["catalogN"] == 77
          and st["samples"] == 6 and st["catalogGate"]["checks_n"] == 14
          and st["phasesN"] == 7 and st["engineN"] == 4
          and st["atlasN"] == 24 and st["partsN"] == 11
          and st["withTube"] == 13
          and "全谱三视图与尺寸体系" in st["gateText"]
          and "六期 14 项闸门全绿" in st["gateText"]
          and "v3.9" in st["footer"]
          and cat_view["mode"] == "catalog" and len(cat_png) > 10000
          and all(regress.values())
          and len(set(cycle)) == 7
          and intake == {"key": "ai_guided_v3", "group": "intake"}
          and hashlib.md5(gl1).hexdigest() != hashlib.md5(gl2).hexdigest()
          and abs(yaw - .62) > .3 and preserved
          and not errs and off_a["ok"] and off["ok"])
    return {"ok": bool(ok), "atlas": a,
            "atlas_canvas_png_bytes": cv_pixels,
            "atlas_zones": zones,
            "atlas_paging": {"next": p2, "back": p1, "keyboard": kb},
            "atlas_search": search, "atlas_family_filter": fam,
            "atlas_table": tbl,
            "main": st, "catalog_view": {
                "mode": cat_view["mode"], "png_bytes": len(cat_png)},
            "mode_regression": regress, "phase_cycle": cycle,
            "intake_still_clickable": intake,
            "drag_changed": hashlib.md5(gl1).hexdigest() !=
                            hashlib.md5(gl2).hexdigest(),
            "yaw_after_drag": round(yaw, 3),
            "verts_preserved_vs_v36": bool(preserved),
            "offline_atlas": off_a, "offline_main": off,
            "console_page_errors": errs,
            "judge": "chromium 双页实开：77 行全表 / 翻页 / 搜索 / 族筛选 / "
                     "全表切换 / 6 canvas 真实绘制 / ⑱ 档 / ⑰⑯⑮⑭⑪ 回归 / "
                     "7 相 / 受理队列 / 拖拽 / verts 不变 / 0 错误 / 零外链"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--atlas", default=os.path.join(
        ROOT, "out/v39/全谱三视图与尺寸图册.html"))
    ap.add_argument("--main", default=os.path.join(
        ROOT, "out/v39/继续_全谱三视图_拓扑线框可旋转3D.html"))
    ap.add_argument("--shots", default=None)
    ap.add_argument("--report", default=os.path.join(
        ROOT, "examples/v39/v39_browser_report.json"))
    a = ap.parse_args()
    r = run(a.atlas, a.main, a.shots)
    os.makedirs(os.path.dirname(a.report), exist_ok=True)
    with open(a.report, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: r[k] for k in
                      ("ok", "atlas_canvas_png_bytes", "atlas_paging",
                       "atlas_search", "atlas_family_filter",
                       "atlas_table", "catalog_view",
                       "console_page_errors")},
                     ensure_ascii=False, indent=2)[:3200])
    print("v3.9 browser verification:", "passed" if r["ok"] else "FAILED")
    sys.exit(0 if r["ok"] else 1)


if __name__ == "__main__":
    main()
