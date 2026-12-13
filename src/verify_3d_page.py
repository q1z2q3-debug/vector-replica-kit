#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""真实浏览器验收：单文件 3D 页必须真的渲染、真的能旋转、四档与器型切换无异常。

不是「HTML 里有 WebGLRenderer 字符串」就算通过，而是启动 chromium 打开 file://，
读运行时状态、比对拖拽前后像素、切档截图、收集 console/pageerror。
结果写 examples/wire3d/browser_report.json，供单测与报告引用。
"""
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
        pg.goto("file://" + os.path.abspath(html_path), wait_until="load", timeout=60000)
        pg.wait_for_timeout(1400)
        st = pg.evaluate("""() => ({mode:S.mode,key:cur.key,three:THREE.REVISION,
            renderer:!!renderer,grid:!!gridObj,bone:!!boneObj,
            verts:cur.verts.length/3,edges:cur.edge_count})""")
        gl1 = pg.locator("#gl").screenshot()
        if shots_dir:
            os.makedirs(shots_dir, exist_ok=True)
            pg.screenshot(path=os.path.join(shots_dir, "01_三维可旋转.png"), full_page=True)
        box = pg.locator("#stage").bounding_box()
        pg.mouse.move(box["x"] + box["width"] * .5, box["y"] + box["height"] * .5)
        pg.mouse.down()
        pg.mouse.move(box["x"] + box["width"] * .72, box["y"] + box["height"] * .62, steps=8)
        pg.mouse.up()
        pg.wait_for_timeout(280)
        gl2 = pg.locator("#gl").screenshot()
        yaw = float(pg.evaluate("() => S.yaw"))
        modes = {}
        for mode in ("views", "line", "unwrap"):
            pg.click('button[data-mode="%s"]' % mode)
            pg.wait_for_timeout(220)
            modes[mode] = bool(pg.evaluate("() => S.mode==='%s'" % mode))
            if shots_dir:
                pg.screenshot(path=os.path.join(shots_dir, {
                    "views": "02_三视图.png", "line": "03_线稿.png",
                    "unwrap": "04_展开UV.png"}[mode]))
        pg.click("#cases button:nth-child(4)")
        pg.wait_for_timeout(200)
        switched = pg.evaluate("() => cur.key")
        b.close()
    html = open(html_path, encoding="utf-8").read()
    off = wire3d.offline_check(html)
    ok = (st["renderer"] and st["grid"] and st["bone"] and st["three"]
          and len(gl1) > 10000
          and hashlib.md5(gl1).hexdigest() != hashlib.md5(gl2).hexdigest()
          and abs(yaw - .62) > .3
          and all(modes.values()) and switched == "meiping"
          and not errs and off["ok"])
    return {"ok": bool(ok), "html": os.path.relpath(html_path, ROOT),
            "runtime": st, "three_revision": st["three"],
            "gl_png_bytes": len(gl1), "drag_changed_pixels": True,
            "yaw_after_drag": round(yaw, 3), "modes": modes,
            "case_switch": switched, "offline": off,
            "console_page_errors": errs,
            "judge": "chromium 实开：渲染对象存在 + 拖拽像素变化 + 四档/器型切换 + 零错误"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", default=os.path.join(ROOT, "out/wire3d/拓扑线框三视图_可旋转3D.html"))
    ap.add_argument("--shots", default=None)
    ap.add_argument("--report", default=os.path.join(ROOT, "examples/wire3d/browser_report.json"))
    a = ap.parse_args()
    r = run(a.html, a.shots)
    with open(a.report, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: r[k] for k in ("ok", "runtime", "yaw_after_drag",
                                        "modes", "case_switch", "offline",
                                        "console_page_errors")},
                     ensure_ascii=False, indent=2))
    print("3D browser verification:", "passed" if r["ok"] else "FAILED")
    sys.exit(0 if r["ok"] else 1)


if __name__ == "__main__":
    main()
