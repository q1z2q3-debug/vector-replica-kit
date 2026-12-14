#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 52 轮手持弧型磨砂专题页 chromium 实开验收（B117 纪律延续）。"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "docs/shouchi_matte.html")
OUT = os.path.join(ROOT, "examples/v54/browser_check.json")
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
        checks["title"] = "手持弧型手感磨砂" in pg.title()
        imgs = [pg.locator("img.xiang").nth(i).evaluate(
            "e=>[e.naturalWidth,e.naturalHeight]") for i in range(3)]
        checks["ai_images_decoded"] = imgs[0][0] > 0 and imgs[1][0] > 0
        checks["triview_svg_decoded"] = imgs[2][0] > 0
        checks["correction_visible"] = "中间不是镂空" in pg.locator(
            ".correction").inner_text()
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

        # T 相：开→关，磨砂点阵与赭色边界必须真实消失
        snap("/tmp/v54_matte_on.png")
        pg.keyboard.press("t")
        pg.wait_for_timeout(300)
        snap("/tmp/v54_matte_off.png")
        d_matte = diff("/tmp/v54_matte_on.png", "/tmp/v54_matte_off.png")
        checks["matte_toggle_pixels"] = d_matte
        checks["matte_toggle_changed"] = d_matte > 500
        checks["matte_button_off"] = "on" not in (
            pg.locator("#matte").get_attribute("class") or "")
        pg.keyboard.press("T")
        pg.wait_for_timeout(250)
        checks["matte_button_on"] = "on" in (
            pg.locator("#matte").get_attribute("class") or "")
        # 拖拽旋转
        snap("/tmp/v54_before.png")
        pg.mouse.move(box["x"] + box["width"] / 2,
                      box["y"] + box["height"] / 2)
        pg.mouse.down()
        pg.mouse.move(box["x"] + box["width"] / 2 + 180,
                      box["y"] + box["height"] / 2 + 20, steps=8)
        pg.mouse.up()
        pg.wait_for_timeout(350)
        snap("/tmp/v54_after.png")
        d_drag = diff("/tmp/v54_before.png", "/tmp/v54_after.png")
        checks["drag_pixels"] = d_drag
        checks["drag_pixels_changed"] = d_drag > 1000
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
                 if k not in ("drag_pixels", "matte_toggle_pixels",
                              "console_errors"))
    d = {"kind": "shouchi_matte_browser_check", "passed": passed,
         "checks": checks,
         "note": "T 键磨砂相真实开关 + 拖拽像素差 + scrollIntoView 视口断言（B117）"}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    print("磨砂专题 chromium 实开：%d 项 → %s | 磨砂开关 %d 像素 | 拖拽 %d 像素 | 错误 %d"
          % (len(checks), "PASS" if passed else "FAIL",
             checks["matte_toggle_pixels"], checks["drag_pixels"], len(errs)))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
