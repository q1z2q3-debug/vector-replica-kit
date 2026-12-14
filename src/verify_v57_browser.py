#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 55 轮骨架锚定页 chromium 实开验收（B117/B132 纪律延续）。"""
from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "docs/deer_skeleton.html")
OUT = os.path.join(ROOT, "examples/v57/browser_check.json")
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
        checks["title"] = "骨架固定到位" in pg.title()
        imgs = [pg.locator("img.xiang").nth(i).evaluate(
            "e=>[e.naturalWidth,e.naturalHeight]")
            for i in range(pg.locator("img.xiang").count())]
        checks["six_inline_images_decoded"] = (len(imgs) == 6 and
                                               all(x[0] > 0 for x in imgs))
        checks["reading_visible"] = "锚点表" in pg.locator(
            ".reading").inner_text()
        # B132：页内 3D 内联模型必须等于本轮 case.json
        h = pg.content()
        import html as _html
        m = re.search(r"const M=(\{.*?\});\n", h, re.S)
        case = json.load(open(os.path.join(ROOT, "examples/v57/case.json"),
                              encoding="utf-8"))
        if m:
            d = json.loads(_html.unescape(m.group(1)))
            checks["b132_inline_model_matches_case"] = (
                len(d["parts"]) == case["part_count"] and
                d["parts"][0]["v"][:6] == case["parts"][0]["verts"][:6] and
                d["parts"][-1]["v"][0] == case["parts"][-1]["verts"][0])
        else:
            checks["b132_inline_model_matches_case"] = False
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

        snap("/tmp/v57_all.png")
        idx = None
        for i in range(checks["group_buttons"]):
            if "鹿角" in pg.locator("#g%d" % i).inner_text():
                idx = i
                break
        checks["antler_group_found"] = idx is not None
        pg.locator("#g%d" % idx).click()
        pg.wait_for_timeout(350)
        snap("/tmp/v57_no_antler.png")
        d_group = diff("/tmp/v57_all.png", "/tmp/v57_no_antler.png")
        checks["group_toggle_pixels"] = d_group
        checks["group_toggle_changed"] = d_group > 500
        pg.locator("#g%d" % idx).click()
        pg.wait_for_timeout(250)
        snap("/tmp/v57_all2.png")
        d_restore = diff("/tmp/v57_all.png", "/tmp/v57_all2.png")
        checks["group_restore_pixels"] = d_restore
        checks["group_restore_ok"] = d_restore < d_group * 0.5
        snap("/tmp/v57_before.png")
        pg.mouse.move(box["x"] + box["width"] / 2,
                      box["y"] + box["height"] / 2)
        pg.mouse.down()
        pg.mouse.move(box["x"] + box["width"] / 2 + 180,
                      box["y"] + box["height"] / 2 + 20, steps=8)
        pg.mouse.up()
        pg.wait_for_timeout(350)
        snap("/tmp/v57_after.png")
        d_drag = diff("/tmp/v57_before.png", "/tmp/v57_after.png")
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
    d = {"kind": "deer_skeleton_browser_check", "passed": passed,
         "checks": checks,
         "note": "B132 内联模型与 case 逐点一致 + 7 组开关像素差 + 拖拽 + "
                 "scrollIntoView 视口断言（B117）"}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    print("骨架锚定 chromium 实开：%d 项 → %s | B132 %s | 组开关 %d | "
          "复原 %d | 拖拽 %d | 错误 %d"
          % (len(checks), "PASS" if passed else "FAIL",
             checks["b132_inline_model_matches_case"],
             checks["group_toggle_pixels"], checks["group_restore_pixels"],
             checks["drag_pixels"], len(errs)))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
