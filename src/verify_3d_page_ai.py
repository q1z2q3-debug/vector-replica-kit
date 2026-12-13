#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.7 AI 轨真实浏览器验收：母本切换、材质相档、生成式器型、零外链。"""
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
        pg = b.new_page(viewport={"width": 1200, "height": 900})
        pg.on("console", lambda m: errs.append("console:%s:%s" % (m.type, m.text))
              if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append("pageerror:%s" % e))
        pg.goto("file://" + os.path.abspath(html_path), wait_until="load",
                timeout=120000)
        pg.wait_for_timeout(2600)
        st = pg.evaluate("""() => ({mode:S.mode,scroll:S.scroll,key:cur.key,
          three:THREE.REVISION,renderer:!!renderer,grid:!!gridObj,
          mesh:!!meshObj,
          texW:meshObj&&meshObj.material.map&&meshObj.material.map.image?
               meshObj.material.map.image.naturalWidth:0,
          texLoaded:!!(meshObj&&meshObj.material.map&&meshObj.material.map.image&&
                       meshObj.material.map.image.complete),
          scrollKeys:Object.keys(DATA.scrolls),
          galleryN:DATA.gallery.phases.length,
          modelKeys:DATA.cases.map(function(x){return x.key}),
          seamNow:DATA.scrolls[S.scroll].seam.seam_ratio,
          seamOriginal:DATA.scrolls[S.scroll].original_seam.seam_ratio,
          maxDev:DATA.gallery.max_dev_across_phases})""")
        gl1 = pg.locator("#gl").screenshot()
        if shots_dir:
            os.makedirs(shots_dir, exist_ok=True)
            pg.screenshot(path=os.path.join(shots_dir, "01_AI三维.png"),
                          full_page=True)
        # S 母本循环切换三次，每次等内联图解码
        scrolls = []
        for i in range(3):
            pg.click("#scroll")
            pg.wait_for_timeout(450)
            scrolls.append(pg.evaluate("""() => ({name:S.scroll,
              w:meshObj&&meshObj.material.map&&meshObj.material.map.image?
                 meshObj.material.map.image.naturalWidth:0,
              seam:DATA.scrolls[S.scroll].seam.seam_ratio})"""))
            if shots_dir and i == 1:
                pg.screenshot(path=os.path.join(shots_dir, "02_AI星云母本.png"))
        # ⑤ 材质相档：4 图必须真实解码
        pg.click('button[data-mode="gallery"]')
        pg.wait_for_timeout(1200)
        gal = pg.evaluate("""() => ({mode:S.mode,n:GAL.length,
          loaded:GAL.filter(function(x){return x.complete&&x.naturalWidth>0}).length,
          widths:GAL.map(function(x){return x.naturalWidth})})""")
        if shots_dir:
            pg.screenshot(path=os.path.join(shots_dir, "03_一型四相材质.png"))
        # ④ 展开 UV 档（当前母本双接缝比）
        pg.click('button[data-mode="unwrap"]')
        pg.wait_for_timeout(500)
        unwrap_ok = pg.evaluate("() => S.mode==='unwrap'")
        if shots_dir:
            pg.screenshot(path=os.path.join(shots_dir, "04_AI展开UV.png"))
        # 生成式器型：第 7 个案例按钮
        pg.click("#cases button:nth-child(7)")
        pg.wait_for_timeout(350)
        vessel = pg.evaluate("""() => ({key:cur.key,verts:cur.verts.length/3,
          title:cur.title,src:cur.source_note})""")
        pg.click('button[data-mode="3d"]')
        pg.wait_for_timeout(400)
        # 拖拽旋转
        box = pg.locator("#stage").bounding_box()
        pg.mouse.move(box["x"] + box["width"] * .5,
                      box["y"] + box["height"] * .5)
        pg.mouse.down()
        pg.mouse.move(box["x"] + box["width"] * .72,
                      box["y"] + box["height"] * .62, steps=8)
        pg.mouse.up()
        pg.wait_for_timeout(280)
        gl2 = pg.locator("#gl").screenshot()
        yaw = float(pg.evaluate("() => S.yaw"))
        b.close()
    with open(html_path, encoding="utf-8") as f:
        html = f.read()
    off = wire3d.offline_check(html)
    ok = (st["renderer"] and st["grid"] and st["mesh"] and st["texLoaded"]
          and st["texW"] >= 1024 and len(st["scrollKeys"]) == 3
          and st["galleryN"] == 4 and len(st["modelKeys"]) == 7
          and "ai_nebula_vase" in st["modelKeys"]
          and 0.68 <= st["seamNow"] <= 1.21
          and all(s["w"] >= 1024 and 0.68 <= s["seam"] <= 1.21
                  for s in scrolls)
          and len(set(s["name"] for s in scrolls)) == 3
          and gal["mode"] == "gallery" and gal["n"] == 4
          and gal["loaded"] == 4
          and unwrap_ok
          and vessel["key"] == "ai_nebula_vase" and vessel["verts"] > 1000
          and "生成推断" in vessel["src"]
          and len(gl1) > 10000
          and hashlib.md5(gl1).hexdigest() != hashlib.md5(gl2).hexdigest()
          and abs(yaw - .62) > .3
          and not errs and off["ok"])
    return {"ok": bool(ok), "html": os.path.relpath(html_path, ROOT),
            "runtime": st, "scroll_cycle": scrolls, "gallery": gal,
            "unwrap_ok": unwrap_ok, "ai_vessel": vessel,
            "gl_png_bytes": len(gl1),
            "drag_changed_pixels": hashlib.md5(gl1).hexdigest() !=
                                   hashlib.md5(gl2).hexdigest(),
            "yaw_after_drag": round(yaw, 3), "offline": off,
            "console_page_errors": errs,
            "judge": ("chromium 实开：3 母本切换贴图解码 + 4 材质相解码 + "
                      "生成式器型 + 拖拽像素变化 + 0 错误 + 零外链")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", default=os.path.join(
        ROOT, "out/ai_art/AI_拓扑线框可旋转3D.html"))
    ap.add_argument("--shots", default=None)
    ap.add_argument("--report", default=os.path.join(
        ROOT, "examples/ai_art/ai_browser_report.json"))
    a = ap.parse_args()
    r = run(a.html, a.shots)
    with open(a.report, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: r[k] for k in ("ok", "runtime", "scroll_cycle",
                                        "gallery", "ai_vessel",
                                        "console_page_errors")},
                     ensure_ascii=False, indent=2)[:2600])
    print("AI browser verification:", "passed" if r["ok"] else "FAILED")
    sys.exit(0 if r["ok"] else 1)


if __name__ == "__main__":
    main()
