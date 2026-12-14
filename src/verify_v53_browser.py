#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 51 轮真言品茗杯专题页 chromium 实开验收。

B27/B83 纪律：页面变长后必须先 scrollIntoView + 视口断言，
否则 #stage 中心落到视口外，鼠标事件进不了 canvas（B117 本轮重演）。
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "docs/zhenyan_cup.html")
OUT = os.path.join(ROOT, "examples/v53/browser_check.json")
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
        checks["title"] = "真言（咒）品茗杯" in pg.title()
        imgs = [pg.locator("img.xiang").nth(i).evaluate(
            "e=>[e.naturalWidth,e.naturalHeight]") for i in range(3)]
        checks["ai_images_decoded"] = imgs[0][0] > 0 and imgs[1][0] > 0
        checks["triview_svg_decoded"] = imgs[2][0] > 0
        pg.locator("#stage").scroll_into_view_if_needed()
        pg.wait_for_timeout(300)
        box = pg.locator("#gl").bounding_box()
        checks["stage_in_viewport"] = (0 <= box["y"] and
                                       box["y"] + box["height"] <= 902)
        clip = {"x": box["x"], "y": box["y"],
                "width": box["width"], "height": box["height"]}
        pg.screenshot(path="/tmp/v53_before.png", clip=clip)
        pg.mouse.move(box["x"] + box["width"] / 2,
                      box["y"] + box["height"] / 2)
        pg.mouse.down()
        pg.mouse.move(box["x"] + box["width"] / 2 + 180,
                      box["y"] + box["height"] / 2 + 20, steps=8)
        pg.mouse.up()
        pg.wait_for_timeout(350)
        pg.screenshot(path="/tmp/v53_after.png", clip=clip)
        a = Image.open("/tmp/v53_before.png").convert("RGB")
        c = Image.open("/tmp/v53_after.png").convert("RGB")
        diff = sum(1 for px in ImageChops.difference(a, c).getdata()
                   if px != (0, 0, 0))
        checks["drag_pixels_changed"] = diff > 1000
        checks["drag_pixels"] = diff
        for bid in ("red", "spin", "dens"):
            pg.locator("#" + bid).click()
            pg.wait_for_timeout(120)
        checks["buttons_toggled"] = all(
            pg.locator("#" + x).get_attribute("class") == "on"
            for x in ("red", "spin", "dens"))
        checks["console_errors"] = errs
        checks["zero_console_errors"] = len(errs) == 0
        b.close()
    passed = all(v for k, v in checks.items()
                 if k not in ("drag_pixels", "console_errors"))
    d = {"kind": "zhenyan_browser_check", "passed": passed,
         "checks": checks,
         "note": "B117：scrollIntoView + 视口断言修版式带偏验收器（B27/B83 同族）"}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    print("真言专题页 chromium 实开：%s → %s | 拖拽像素 %d | 错误 %d"
          % (len(checks), "PASS" if passed else "FAIL",
             checks["drag_pixels"], len(errs)))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
