#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.6 A+B 真实浏览器验收：四层开关、贴图、内壁、管件、单变量、拖拽、四档。"""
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
                                    "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                                    "--ignore-gpu-blocklist", "--no-sandbox"])
        pg = b.new_page(viewport={"width": 1200, "height": 900})
        pg.on("console", lambda m: errs.append("console:%s:%s" % (m.type, m.text))
              if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append("pageerror:%s" % e))
        pg.goto("file://" + os.path.abspath(html_path), wait_until="load", timeout=90000)
        pg.wait_for_timeout(2200)   # 等内联 PNG 解码
        st = pg.evaluate("""() => ({mode:S.mode,key:cur.key,three:THREE.REVISION,
          renderer:!!renderer,grid:!!gridObj,bone:!!boneObj,inner:!!innerObj,
          tube:!!tubeObj,mesh:!!meshObj,meshVisible:meshObj?meshObj.visible:false,
          texLoaded:!!(meshObj&&meshObj.material.map&&meshObj.material.map.image&&
                       meshObj.material.map.image.complete),
          texW:meshObj&&meshObj.material.map&&meshObj.material.map.image?
               meshObj.material.map.image.naturalWidth:0,
          verts:cur.verts.length/3,edges:cur.edge_count,
          singleVar:cur.structure.shape_unchanged,
          seam:DATA.pattern.seam.seam_ratio,seamClosed:DATA.pattern.seam.closed,
          uvH:cur.uv.height_zero_distortion})""")
        gl1 = pg.locator("#gl").screenshot()
        if shots_dir:
            os.makedirs(shots_dir, exist_ok=True)
            pg.screenshot(path=os.path.join(shots_dir, "01_AB三维_贴图与线框.png"),
                          full_page=True)
        # T 关 → mesh 隐藏；再开
        pg.click("#tex")
        pg.wait_for_timeout(250)
        tex_off = pg.evaluate("() => meshObj?meshObj.visible:'none'")
        pg.click("#tex")
        pg.wait_for_timeout(250)
        tex_on = pg.evaluate("() => meshObj.visible")
        # I 关 → innerObj 移除；再开
        pg.click("#inner")
        pg.wait_for_timeout(250)
        inner_off = pg.evaluate("() => !!innerObj")
        pg.click("#inner")
        pg.wait_for_timeout(250)
        inner_on = pg.evaluate("() => !!innerObj")
        # M 关（且 tex 开）→ 线框隐藏，验证单变量对照层
        pg.click("#single")
        pg.wait_for_timeout(200)
        single_off = pg.evaluate("() => !!gridObj")
        pg.click("#single")
        pg.wait_for_timeout(200)
        # 拖拽旋转像素变化
        box = pg.locator("#stage").bounding_box()
        pg.mouse.move(box["x"] + box["width"] * .5, box["y"] + box["height"] * .5)
        pg.mouse.down()
        pg.mouse.move(box["x"] + box["width"] * .72,
                      box["y"] + box["height"] * .62, steps=8)
        pg.mouse.up()
        pg.wait_for_timeout(280)
        gl2 = pg.locator("#gl").screenshot()
        yaw = float(pg.evaluate("() => S.yaw"))
        modes = {}
        for mode in ("views", "line", "unwrap"):
            pg.click('button[data-mode="%s"]' % mode)
            pg.wait_for_timeout(400)
            modes[mode] = bool(pg.evaluate("() => S.mode==='%s'" % mode))
            if shots_dir:
                pg.screenshot(path=os.path.join(shots_dir, {
                    "views": "02_AB三视图含内壁.png", "line": "03_AB线稿.png",
                    "unwrap": "04_AB展开UV纹带.png"}[mode]))
        # 管件是案例级开关：kongxiang 未启用（配置事实，不是缺陷），
        # 必须切到 bodhi 上校验 G 层真实存在且可切换。
        pg.click("#cases button:nth-child(2)")
        pg.wait_for_timeout(300)
        tube_case = pg.evaluate("() => ({key:cur.key,tube:!!tubeObj,cfg:cur.structure.tube_extras})")
        pg.click("#tubes")
        pg.wait_for_timeout(200)
        tube_toggled_off = pg.evaluate("() => !!tubeObj")
        pg.click("#tubes")
        pg.wait_for_timeout(200)
        pg.click("#cases button:nth-child(4)")
        pg.wait_for_timeout(250)
        switched = pg.evaluate("() => cur.key")
        b.close()
    html = open(html_path, encoding="utf-8").read()
    off = wire3d.offline_check(html)
    ok = (st["renderer"] and st["grid"] and st["bone"] and st["inner"]
          and st["mesh"] and st["texLoaded"]
          and st["texW"] == 2024 and st["singleVar"]
          and 0.68 <= st["seam"] <= 1.21 and st["seamClosed"]
          and tube_case["key"] == "bodhi" and tube_case["cfg"] is True
          and tube_case["tube"] is True and tube_toggled_off is False
          and tex_off is False and tex_on is True
          and inner_off is False and inner_on is True
          and single_off is False
          and len(gl1) > 10000
          and hashlib.md5(gl1).hexdigest() != hashlib.md5(gl2).hexdigest()
          and abs(yaw - .62) > .3
          and all(modes.values()) and switched == "meiping"
          and not errs and off["ok"])
    return {"ok": bool(ok), "html": os.path.relpath(html_path, ROOT),
            "runtime": st, "toggles": {
                "tex_off_visible": tex_off, "tex_on_visible": tex_on,
                "inner_off_present": inner_off, "inner_on_present": inner_on,
                "single_off_grid_present": single_off},
            "tube_case": tube_case, "tube_toggled_off_present": tube_toggled_off,
            "gl_png_bytes": len(gl1),
            "drag_changed_pixels": hashlib.md5(gl1).hexdigest() !=
                                   hashlib.md5(gl2).hexdigest(),
            "yaw_after_drag": round(yaw, 3), "modes": modes,
            "case_switch": switched, "offline": off,
            "console_page_errors": errs,
            "judge": ("chromium 实开：贴图/内壁/管件/单变量四层真实生效 + "
                      "纹带 2024px 内联解码 + 拖拽像素变化 + 四档切换 + 0 错误")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", default=os.path.join(ROOT, "out/wire3d_ab/AB_拓扑线框可旋转3D.html"))
    ap.add_argument("--shots", default=None)
    ap.add_argument("--report", default=os.path.join(ROOT, "examples/wire3d/ab_browser_report.json"))
    a = ap.parse_args()
    r = run(a.html, a.shots)
    with open(a.report, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: r[k] for k in ("ok", "runtime", "toggles",
                                        "yaw_after_drag", "modes",
                                        "case_switch", "console_page_errors")},
                     ensure_ascii=False, indent=2))
    print("AB browser verification:", "passed" if r["ok"] else "FAILED")
    sys.exit(0 if r["ok"] else 1)


if __name__ == "__main__":
    main()
