#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 53 轮拓扑三档页 chromium 实开验收（B117 纪律延续）。"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "docs/shouchi_topology.html")
OUT = os.path.join(ROOT, "examples/v55/browser_check.json")
CHROME = "/opt/chromium/chrome-linux/chrome"


def main() -> int:
    from playwright.sync_api import sync_playwright
    from PIL import Image, ImageChops
    checks = {}
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True, executable_path=CHROME,
                              args=["--no-sandbox", "--enable-webgl",
                                    "--use-gl=swiftshader"])
        pg = b.new_page(viewport={"width": 1000, "height": 900})
        errs = []
        pg.on("console", lambda m: errs.append(m.text)
              if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        pg.goto("file://" + PAGE)
        pg.wait_for_timeout(700)
        checks["title"] = "拓扑三档" in pg.title()
        imgs = [pg.locator("img.xiang").nth(i).evaluate(
            "e=>[e.naturalWidth,e.naturalHeight]")
            for i in range(pg.locator("img.xiang").count())]
        checks["four_inline_images_decoded"] = (len(imgs) == 4 and
                                                all(x[0] > 0 for x in imgs))
        checks["reading_visible"] = "网格拓扑层" in pg.locator(
            ".reading").inner_text()
        pg.locator("#stage").scroll_into_view_if_needed()
        pg.wait_for_timeout(300)
        box = pg.locator("#gl").bounding_box()
        checks["stage_in_viewport"] = (0 <= box["y"] and
                                       box["y"] + box["height"] <= 902)
        clip = {"x": box["x"], "y": box["y"],
                "width": box["width"], "height": box["height"]}

        def snap(path):
            pg.screenshot(path=path, clip=clip)

        def diff(a, c):
            return sum(1 for px in ImageChops.difference(
                Image.open(a).convert("RGB"),
                Image.open(c).convert("RGB")).getdata() if px != (0, 0, 0))

        # 三档真实切换：A→B→C→A，逐档像素差 + .on 状态
        diffs = {}
        snap("/tmp/v55_a.png")
        for m, key in (("B", "2"), ("C", "3"), ("A", "1")):
            pg.keyboard.press(key)
            pg.wait_for_timeout(300)
            snap("/tmp/v55_%s.png" % m.lower())
            prev = {"B": "a", "C": "b", "A": "c"}[m]
            diffs[m] = diff("/tmp/v55_%s.png" % prev,
                            "/tmp/v55_%s.png" % m.lower())
            checks["mode_%s_on" % m] = "on" in (
                pg.locator("#m" + m).get_attribute("class") or "")
        checks["mode_diffs"] = diffs
        checks["three_modes_visually_distinct"] = all(
            v > 500 for v in diffs.values())
        # 点击按钮也生效
        pg.locator("#mB").click()
        pg.wait_for_timeout(250)
        checks["button_click_works"] = "on" in (
            pg.locator("#mB").get_attribute("class") or "")
        # 拖拽旋转
        snap("/tmp/v55_before.png")
        pg.mouse.move(box["x"] + box["width"] / 2,
                      box["y"] + box["height"] / 2)
        pg.mouse.down()
        pg.mouse.move(box["x"] + box["width"] / 2 + 180,
                      box["y"] + box["height"] / 2 + 20, steps=8)
        pg.mouse.up()
        pg.wait_for_timeout(350)
        snap("/tmp/v55_after.png")
        d_drag = diff("/tmp/v55_before.png", "/tmp/v55_after.png")
        checks["drag_pixels"] = d_drag
        checks["drag_pixels_changed"] = d_drag > 1000
        for bid in ("red", "spin"):
            pg.locator("#" + bid).click()
            pg.wait_for_timeout(120)
        checks["buttons_toggled"] = all(
            pg.locator("#" + x).get_attribute("class") == "on"
            for x in ("red", "spin"))
        checks["console_errors"] = errs
        checks["zero_console_errors"] = len(errs) == 0
        b.close()
    passed = all(v for k, v in checks.items()
                 if k not in ("drag_pixels", "mode_diffs", "console_errors"))
    d = {"kind": "shouchi_topology_browser_check", "passed": passed,
         "checks": checks,
         "note": "1/2/3 三档真实切换 + 拖拽像素差 + scrollIntoView 视口断言（B117）"}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    print("拓扑三档 chromium 实开：%d 项 → %s | 三档差 %s | 拖拽 %d 像素 | 错误 %d"
          % (len(checks), "PASS" if passed else "FAIL",
             diffs, checks["drag_pixels"], len(errs)))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
