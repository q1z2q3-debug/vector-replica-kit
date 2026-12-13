#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.8 验收：⑰ 构件档 / 11 件注入 / G 开关真实生效 / 单变量 / 回归。"""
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
        pg.on("console", lambda m: errs.append("console:%s:%s" %
                                               (m.type, m.text))
              if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append("pageerror:%s" % e))
        pg.goto("file://" + os.path.abspath(html_path),
                wait_until="load", timeout=300000)
        pg.wait_for_timeout(3600)
        st = pg.evaluate("""() => ({three:THREE.REVISION,renderer:!!renderer,
          grid:!!gridObj,mesh:!!meshObj,glaze:!!glazeObj,bandsObj:!!bandsObj,
          caseN:DATA.cases.length,grpN:document.querySelectorAll(
            '#cases button.grp').length,
          caseBtnN:document.querySelectorAll('#cases button[data-key]').length,
          withTube:DATA.cases.filter(x=>x.tube_edges).map(x=>x.key),
          partsN:DATA.parts.table.length,
          partsEdges:DATA.parts.table.reduce((a,x)=>a+x.edge_segments,0),
          partsGate:DATA.parts.gate,caveat:DATA.parts.caveat,
          gateText:document.querySelector('#gate').textContent.trim(),
          footer:document.querySelector('header p').textContent,
          phasesN:DATA.phases.length,engineN:DATA.engine.models.length,
          atlasN:DATA.atlas.forms.length,
          texW:meshObj&&meshObj.material.map&&meshObj.material.map.image?
               meshObj.material.map.image.naturalWidth:0})""")
        # 单变量：77 件 verts 与 v3.7 页面逐字节一致
        with open(os.path.join(ROOT,
                  "out/v37/继续_拓扑线框可旋转3D.html"),
                  encoding="utf-8") as f:
            h37 = f.read()
        d37 = json.loads(re.search(r"const DATA=(\{.*?\});\n",
                                   h37, re.S).group(1))
        v37 = {c["key"]: c["verts"] for c in d37["cases"]}
        v38 = json.loads(re.search(r"const DATA=(\{.*?\});\n",
                                   open(html_path, encoding="utf-8").read(),
                                   re.S).group(1))
        preserved = all(c["verts"] == v37[c["key"]]
                        for c in v38["cases"] if c["key"] in v37) and \
            len(v37) == len(v38["cases"])

        # ⑰ 构件档
        pg.click('button[data-mode="parts"]')
        pg.wait_for_timeout(900)
        parts_view = pg.evaluate("() => ({mode:S.mode})")
        parts_png = pg.locator("#flat").screenshot()
        if shots_dir:
            os.makedirs(shots_dir, exist_ok=True)
            pg.screenshot(path=os.path.join(shots_dir, "01_构件实体化档.png"),
                          full_page=True)

        # G 管件开关在 7 件抽样上真实生效（S.tubes 默认 true）
        picks = ["xigua", "sixi", "sengmao", "geshi",
                 "guaner", "chuji", "tiliang"]
        toggles = []
        pg.click('button[data-mode="3d"]')
        pg.wait_for_timeout(260)
        for key in picks:
            pg.click('#cases button[data-key="%s"]' % key)
            pg.wait_for_timeout(320)
            on = pg.locator("#gl").screenshot()
            pg.click("#tubes")
            pg.wait_for_timeout(280)
            off = pg.locator("#gl").screenshot()
            pg.click("#tubes")
            pg.wait_for_timeout(200)
            toggles.append({
                "key": key,
                "changed": hashlib.md5(on).hexdigest() !=
                           hashlib.md5(off).hexdigest(),
                "tube_len": pg.evaluate(
                    "() => cur.tube_edges ? cur.tube_edges.length : 0"),
            })
            if shots_dir and key == "sengmao":
                pg.screenshot(path=os.path.join(
                    shots_dir, "02_僧帽壶_构件开.png"), full_page=True)

        # 回归 ⑯ / ⑮ / ⑭ / ⑪
        regress = {}
        for mode, label in (("engine", "⑯"), ("atlas", "⑮"),
                            ("mandala", "⑭"), ("docs", "⑪")):
            pg.click('button[data-mode="%s"]' % mode)
            pg.wait_for_timeout(620)
            regress[label] = pg.evaluate("() => S.mode==='%s'" % mode)

        # 受理队列仍可点
        pg.click('button[data-mode="3d"]')
        pg.click('#cases button[data-key="ai_guided_v3"]')
        pg.wait_for_timeout(300)
        intake = pg.evaluate("() => ({key:cur.key,group:cur.group})")

        # 拖拽（B27 视口护栏）
        pg.click('#cases button[data-key="chuji"]')
        pg.evaluate("() => document.querySelector('#gl').scrollIntoView("
                    "{block:'center'})")
        pg.wait_for_timeout(320)
        box = pg.locator("#gl").bounding_box()
        assert box["y"] >= 0 and box["y"] + box["height"] * .5 < 980, \
            "canvas 未进入视口: %s" % box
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

    off = wire3d.offline_check(open(html_path, encoding="utf-8").read())
    ok = (st["renderer"] and st["mesh"] and st["glaze"] and st["bandsObj"]
          and st["texW"] >= 1024
          and st["caseN"] == 77 and st["caseBtnN"] == 77
          and st["grpN"] == 8
          and set(st["withTube"]) ==
              {"bodhi", "portrait", "xigua", "zhouguan", "sixi",
               "gaiguan", "sengmao", "jitou", "geshi", "zhutai",
               "guaner", "chuji", "tiliang"}
          and st["partsN"] == 11 and st["partsEdges"] == 948
          and st["partsGate"]["checks_n"] == 12
          and st["partsGate"]["passed"] is True
          and st["partsGate"]["common"] == 77
          and st["caveat"]["cleared"] == 8 and st["caveat"]["kept"] == 14
          and "zhutai" in st["caveat"]["upgrade_from_no_mesh"]
          and st["phasesN"] == 7 and st["engineN"] == 4
          and st["atlasN"] == 24
          and "11 件 / 27 构件 / 948 边" in st["gateText"]
          and "caveat 只消 8 件" in st["gateText"]
          and "v3.8" in st["footer"]
          and preserved
          and parts_view["mode"] == "parts" and len(parts_png) > 10000
          and [x["key"] for x in toggles] == picks
          and all(x["changed"] and x["tube_len"] > 0 for x in toggles)
          and all(regress.values())
          and intake == {"key": "ai_guided_v3", "group": "intake"}
          and hashlib.md5(gl1).hexdigest() != hashlib.md5(gl2).hexdigest()
          and abs(yaw - .62) > .3
          and not errs and off["ok"])
    return {"ok": bool(ok), "runtime": st,
            "verts_preserved_vs_v37": bool(preserved),
            "parts_view": {"mode": parts_view["mode"],
                           "png_bytes": len(parts_png)},
            "g_toggles": toggles, "mode_regression": regress,
            "intake_still_clickable": intake,
            "drag_changed": hashlib.md5(gl1).hexdigest() !=
                            hashlib.md5(gl2).hexdigest(),
            "yaw_after_drag": round(yaw, 3),
            "offline": off, "console_page_errors": errs,
            "judge": "chromium 实开：⑰ 构件档 / 11 件注入 / 7 件 G 开关像素变化 / "
                     "77 verts 与 v3.7 逐字节一致 / ⑯⑮⑭⑪ 回归 / "
                     "受理队列 / 拖拽 / 0 错误 / 零外链"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", default=os.path.join(
        ROOT, "out/v38/继续_构件实体化_拓扑线框可旋转3D.html"))
    ap.add_argument("--shots", default=None)
    ap.add_argument("--report", default=os.path.join(
        ROOT, "examples/v38/v38_browser_report.json"))
    a = ap.parse_args()
    r = run(a.html, a.shots)
    os.makedirs(os.path.dirname(a.report), exist_ok=True)
    with open(a.report, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: r[k] for k in
                      ("ok", "verts_preserved_vs_v37", "parts_view",
                       "g_toggles", "console_page_errors")},
                     ensure_ascii=False, indent=2)[:3000])
    print("v3.8 browser verification:", "passed" if r["ok"] else "FAILED")
    sys.exit(0 if r["ok"] else 1)


if __name__ == "__main__":
    main()
