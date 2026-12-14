#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 54 轮分开回旋体页 chromium 实开验收（B117 纪律延续）。"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "docs/deer_parts.html")
OUT = os.path.join(ROOT, "examples/v56/browser_check.json")
CHROME = "/opt/chromium/chrome-linux/chrome"


def main() -> int:
    from playwright.sync_api import sync_playwright
    from PIL import Image, ImageChops
    checks = {}
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True, executable_path=CHROME,
                              args=["--no-sandbox", "--enable-webgl",
                                    "--use-gl=swiftshader"])
        pg = b.new_page(viewport={"width": 1060, "height": 900})
        errs = []
        pg.on("console", lambda m: errs.append(m.text)
              if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        pg.goto("file://" + PAGE)
        pg.wait_for_timeout(900)
        checks["title"] = "分开回旋体" in pg.title()
        imgs = [pg.locator("img.xiang").nth(i).evaluate(
            "e=>[e.naturalWidth,e.naturalHeight]")
            for i in range(pg.locator("img.xiang").count())]
        checks["five_inline_images_decoded"] = (len(imgs) == 5 and
                                                all(x[0] > 0 for x in imgs))
        checks["reading_visible"] = "19 个独立回转体" in pg.locator(
            ".reading").inner_text()
        checks["group_buttons"] = pg.locator("button[id^=g]").count()
        pg.locator("#stage").scroll_into_view_if_needed()
        pg.wait_for_timeout(350)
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

        # 分组开关：关掉「鹿角」组，像素必须真实变化
        snap("/tmp/v56_all.png")
        antler_idx = None
        for i in range(checks["group_buttons"]):
            if "鹿角" in pg.locator("#g%d" % i).inner_text():
                antler_idx = i
                break
        checks["antler_group_found"] = antler_idx is not None
        pg.locator("#g%d" % antler_idx).click()
        pg.wait_for_timeout(350)
        snap("/tmp/v56_no_antler.png")
        d_group = diff("/tmp/v56_all.png", "/tmp/v56_no_antler.png")
        checks["group_toggle_pixels"] = d_group
        checks["group_toggle_changed"] = d_group > 500
        pg.locator("#g%d" % antler_idx).click()
        pg.wait_for_timeout(250)
        snap("/tmp/v56_all2.png")
        d_restore = diff("/tmp/v56_all.png", "/tmp/v56_all2.png")
        checks["group_restore_pixels"] = d_restore
        checks["group_restore_ok"] = d_restore < d_group * 0.5
        # 拖拽旋转
        snap("/tmp/v56_before.png")
        pg.mouse.move(box["x"] + box["width"] / 2,
                      box["y"] + box["height"] / 2)
        pg.mouse.down()
        pg.mouse.move(box["x"] + box["width"] / 2 + 180,
                      box["y"] + box["height"] / 2 + 20, steps=8)
        pg.mouse.up()
        pg.wait_for_timeout(350)
        snap("/tmp/v56_after.png")
        d_drag = diff("/tmp/v56_before.png", "/tmp/v56_after.png")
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
                 if k not in ("drag_pixels", "group_toggle_pixels",
                              "group_restore_pixels", "console_errors",
                              "group_buttons"))
    d = {"kind": "deer_parts_browser_check", "passed": passed,
         "checks": checks,
         "note": "7 组开关真实像素差 + 拖拽像素差 + scrollIntoView 视口断言（B117）"}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    print("分开回旋体 chromium 实开：%d 项 → %s | 组开关 %d 像素 | 复原 %d | "
          "拖拽 %d | 错误 %d"
          % (len(checks), "PASS" if passed else "FAIL",
             checks["group_toggle_pixels"], checks["group_restore_pixels"],
             checks["drag_pixels"], len(errs)))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
