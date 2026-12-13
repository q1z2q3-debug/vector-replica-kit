#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.9 融合页真实浏览器验收：4 母本 / 5 材质相 / 基因分带 / 象层对照 / 可旋转。"""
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
                timeout=150000)
        pg.wait_for_timeout(2800)
        st = pg.evaluate("""() => ({mode:S.mode,scroll:S.scroll,phase:S.phase,
          bands:S.bands,key:cur.key,three:THREE.REVISION,renderer:!!renderer,
          grid:!!gridObj,mesh:!!meshObj,glaze:!!glazeObj,bandsObj:!!bandsObj,
          glazeVisible:glazeObj?glazeObj.visible:null,
          glazeColor:glazeObj?glazeObj.material.color.getHexString():null,
          glazeOpacity:glazeObj?glazeObj.material.opacity:null,
          bandVerts:bandsObj?bandsObj.geometry.attributes.position.count:0,
          seg:cur.seg,
          texW:meshObj&&meshObj.material.map&&meshObj.material.map.image?
               meshObj.material.map.image.naturalWidth:0,
          texLoaded:!!(meshObj&&meshObj.material.map&&meshObj.material.map.image&&
                       meshObj.material.map.image.complete),
          scrollKeys:Object.keys(DATA.scrolls),
          phaseN:DATA.phases.length,imageN:DATA.images.length,
          bandEdges:DATA.bands.edges.length,
          modelKeys:DATA.cases.map(function(x){return x.key}),
          seamNow:DATA.scrolls[S.scroll].seam.seam_ratio,
          singleVar:cur.structure.shape_unchanged,
          declaration:DATA.declaration})""")
        gl1 = pg.locator("#gl").screenshot()
        if shots_dir:
            os.makedirs(shots_dir, exist_ok=True)
            pg.screenshot(path=os.path.join(shots_dir, "01_融合3D_四母本.png"),
                          full_page=True)

        # S 母本：4 个全切一遍，每次贴图必须解码
        scroll_cycle = []
        for i in range(4):
            pg.click("#scroll")
            pg.wait_for_timeout(420)
            scroll_cycle.append(pg.evaluate("""() => ({name:S.scroll,
              w:meshObj&&meshObj.material.map&&meshObj.material.map.image?
                 meshObj.material.map.image.naturalWidth:0,
              seam:DATA.scrolls[S.scroll].seam.seam_ratio})"""))
            if shots_dir and i == 3:
                pg.screenshot(path=os.path.join(shots_dir, "02_融合3D_gen4母本.png"))

        # P 材质相：5 相循环，glaze 颜色/透明度必须真实变化
        phases = []
        for i in range(5):
            pg.click("#phase")
            pg.wait_for_timeout(220)
            phases.append(pg.evaluate("""() => ({name:DATA.phases[S.phase].name,
              color:glazeObj?glazeObj.material.color.getHexString():null,
              opacity:glazeObj?glazeObj.material.opacity:null,
              visible:glazeObj?glazeObj.visible:null})"""))
            if shots_dir and i == 1:
                pg.screenshot(path=os.path.join(shots_dir, "03_融合3D_汝窑相.png"))

        # B 基因分带开关：关时对象移除，开时顶点数 = 5*seg*2
        pg.click("#bands")
        pg.wait_for_timeout(220)
        bands_off = pg.evaluate("() => !!bandsObj")
        pg.click("#bands")
        pg.wait_for_timeout(220)
        bands_on = pg.evaluate("""() => ({present:!!bandsObj,
          verts:bandsObj?bandsObj.geometry.attributes.position.count:0})""")

        # ⑥ 象层对照：2 图解码 + 右半线框有像素
        pg.click('button[data-mode="image"]')
        pg.wait_for_timeout(1100)
        img = pg.evaluate("""() => ({mode:S.mode,n:IMG.length,
          alignedKey:cur.key,
          loaded:IMG.filter(function(x){return x.complete&&x.naturalWidth>0}).length,
          widths:IMG.map(function(x){return x.naturalWidth})})""")
        flat_png = pg.locator("#flat").screenshot()
        if shots_dir:
            pg.screenshot(path=os.path.join(shots_dir, "04_象层对照_证象与证形.png"))

        # 切到生成式器型，象层应换到第 2 张
        pg.click("#cases button:nth-child(7)")
        pg.wait_for_timeout(500)
        vessel = pg.evaluate("""() => ({key:cur.key,verts:cur.verts.length/3,
          src:cur.source_note})""")
        if shots_dir:
            pg.screenshot(path=os.path.join(shots_dir, "05_生成式器型_象层.png"))

        # 回 3D 拖拽旋转
        pg.click('button[data-mode="3d"]')
        pg.wait_for_timeout(450)
        box = pg.locator("#stage").bounding_box()
        pg.mouse.move(box["x"] + box["width"] * .5,
                      box["y"] + box["height"] * .5)
        pg.mouse.down()
        pg.mouse.move(box["x"] + box["width"] * .74,
                      box["y"] + box["height"] * .60, steps=8)
        pg.mouse.up()
        pg.wait_for_timeout(280)
        gl2 = pg.locator("#gl").screenshot()
        yaw = float(pg.evaluate("() => S.yaw"))
        b.close()

    with open(html_path, encoding="utf-8") as f:
        html = f.read()
    off = wire3d.offline_check(html)
    ok = (st["renderer"] and st["grid"] and st["mesh"] and st["glaze"]
          and st["bandsObj"] and st["texLoaded"] and st["texW"] >= 1024
          and len(st["scrollKeys"]) == 4 and st["phaseN"] == 5
          and st["imageN"] == 2 and st["bandEdges"] == 7
          and len(st["modelKeys"]) == 7
          and "ai_nebula_vase" in st["modelKeys"]
          and 0.68 <= st["seamNow"] <= 1.21 and st["singleVar"]
          and st["bandVerts"] == 5 * st["seg"] * 2
          and all(s["w"] >= 1024 and 0.68 <= s["seam"] <= 1.21
                  for s in scroll_cycle)
          and len(set(s["name"] for s in scroll_cycle)) == 4
          and len(set(p["color"] for p in phases)) >= 4
          and any(p["visible"] is True for p in phases)
          # 循环从 S.phase=0 点第一次 → 汝窑(1)，绕一圈末位才回到素坯(0)
          and phases[-1]["visible"] is False
          and bands_off is False and bands_on["present"] is True
          and bands_on["verts"] == 5 * st["seg"] * 2
          and img["mode"] == "image" and img["n"] == 2 and img["loaded"] == 2
          and img["alignedKey"] == "meiping"   # 梅瓶象层必须配梅瓶线框
          and len(flat_png) > 10000
          and vessel["key"] == "ai_nebula_vase" and vessel["verts"] > 1000
          and "生成推断" in vessel["src"]
          and len(gl1) > 10000
          and hashlib.md5(gl1).hexdigest() != hashlib.md5(gl2).hexdigest()
          and abs(yaw - .62) > .3
          and not errs and off["ok"])
    return {"ok": bool(ok), "html": os.path.relpath(html_path, ROOT),
            "runtime": st, "scroll_cycle": scroll_cycle,
            "phase_cycle": phases,
            "bands_toggle": {"off_present": bands_off, "on": bands_on},
            "image_layer": img, "flat_png_bytes": len(flat_png),
            "ai_vessel": vessel, "gl_png_bytes": len(gl1),
            "drag_changed_pixels": hashlib.md5(gl1).hexdigest() !=
                                   hashlib.md5(gl2).hexdigest(),
            "yaw_after_drag": round(yaw, 3), "offline": off,
            "console_page_errors": errs,
            "judge": ("chromium 实开：4 母本贴图解码 + 5 材质相釉色真实变化 + "
                      "基因分带 5 环开关 + 象层/线框并排 + 生成式器型 + "
                      "拖拽像素变化 + 0 错误 + 零外链")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", default=os.path.join(
        ROOT, "out/fusion/融合_拓扑线框可旋转3D.html"))
    ap.add_argument("--shots", default=None)
    ap.add_argument("--report", default=os.path.join(
        ROOT, "examples/fusion/fusion_browser_report.json"))
    a = ap.parse_args()
    r = run(a.html, a.shots)
    with open(a.report, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: r[k] for k in ("ok", "runtime", "scroll_cycle",
                                        "phase_cycle", "bands_toggle",
                                        "image_layer", "ai_vessel",
                                        "console_page_errors")},
                     ensure_ascii=False, indent=2)[:3200])
    print("fusion browser verification:", "passed" if r["ok"] else "FAILED")
    sys.exit(0 if r["ok"] else 1)


if __name__ == "__main__":
    main()
