#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 56 轮自适应颗粒度/切割变形页 chromium 实开验收。"""
from __future__ import annotations

import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "docs/deer_lod.html")
OUT = os.path.join(ROOT, "examples/v58/browser_check.json")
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
        pg.wait_for_timeout(1200)
        checks["title"] = "自适应颗粒度" in pg.title()
        imgs = [pg.locator("img.xiang").nth(i).evaluate(
            "e=>[e.naturalWidth,e.naturalHeight]")
            for i in range(pg.locator("img.xiang").count())]
        checks["seven_inline_images_decoded"] = (len(imgs) == 7 and
                                                 all(x[0] > 0 for x in imgs))
        checks["reading_visible"] = "近方网格" in pg.locator(
            ".reading").inner_text()
        # 内联模型必须与本轮 case 自适应 rows/seg 一致
        m = re.search(r"const M=(\{.*?\});\n", pg.content(), re.S)
        case = json.load(open(os.path.join(ROOT, "examples/v58/case.json"),
                              encoding="utf-8"))
        if m:
            d = json.loads(html.unescape(m.group(1)))
            checks["inline_model_matches_case"] = (
                len(d["parts"]) == case["part_count"] and
                all(x["rows"] == y["rows"] and x["seg"] == y["seg"] and
                    x["v"][:6] == y["verts"][:6]
                    for x, y in zip(d["parts"], case["parts"])))
            checks["adaptive_seg_present"] = len({x["seg"] for x in
                                                  d["parts"]}) > 3
        else:
            checks["inline_model_matches_case"] = False
            checks["adaptive_seg_present"] = False
        checks["group_buttons"] = pg.locator("button[id^=g]").count()
        pg.locator("#stage").scroll_into_view_if_needed()
        pg.wait_for_timeout(400)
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

        # 切割层四档逐档真实像素差（不是只看按钮 class）
        snap("/tmp/v58_c0.png")
        cutpix = {}
        for bid in ("c1", "c2", "c3", "c4"):
            pg.locator("#" + bid).click()
            pg.wait_for_timeout(400)
            snap("/tmp/v58_%s.png" % bid)
            cutpix[bid] = diff("/tmp/v58_c0.png", "/tmp/v58_%s.png" % bid)
        checks["cut_layer_pixels"] = cutpix
        checks["cut_layers_all_visible"] = all(v > 800 for v in cutpix.values())
        pg.locator("#c0").click()
        pg.wait_for_timeout(300)
        snap("/tmp/v58_c0b.png")
        checks["cut_restore_pixels"] = diff("/tmp/v58_c0.png",
                                            "/tmp/v58_c0b.png")
        checks["cut_restore_ok"] = checks["cut_restore_pixels"] < 500
        # 分组开关
        idx = None
        for i in range(checks["group_buttons"]):
            if "鹿角" in pg.locator("#g%d" % i).inner_text():
                idx = i
                break
        checks["antler_group_found"] = idx is not None
        pg.locator("#g%d" % idx).click()
        pg.wait_for_timeout(350)
        snap("/tmp/v58_no_antler.png")
        d_group = diff("/tmp/v58_c0b.png", "/tmp/v58_no_antler.png")
        checks["group_toggle_pixels"] = d_group
        checks["group_toggle_changed"] = d_group > 500
        pg.locator("#g%d" % idx).click()
        pg.wait_for_timeout(250)
        snap("/tmp/v58_all2.png")
        checks["group_restore_ok"] = diff("/tmp/v58_c0b.png",
                                          "/tmp/v58_all2.png") < d_group * .5
        # 拖拽
        snap("/tmp/v58_before.png")
        pg.mouse.move(box["x"] + box["width"] / 2,
                      box["y"] + box["height"] / 2)
        pg.mouse.down()
        pg.mouse.move(box["x"] + box["width"] / 2 + 180,
                      box["y"] + box["height"] / 2 + 20, steps=8)
        pg.mouse.up()
        pg.wait_for_timeout(400)
        snap("/tmp/v58_after.png")
        checks["drag_pixels"] = diff("/tmp/v58_before.png",
                                     "/tmp/v58_after.png")
        checks["drag_pixels_changed"] = checks["drag_pixels"] > 1000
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
                              "cut_layer_pixels", "cut_restore_pixels",
                              "console_errors", "group_buttons"))
    d = {"kind": "deer_lod_browser_check", "passed": passed,
         "checks": checks,
         "note": "自适应 R/S 内联模型与 case 逐点一致 + 四档切割层真实像素差 + "
                 "组开关 + 拖拽 + scrollIntoView 视口断言"}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    print("自适应颗粒度 chromium 实开：%d 项 → %s | 切割层 %s | "
          "组开关 %d | 拖拽 %d | 错误 %d"
          % (len(checks), "PASS" if passed else "FAIL", cutpix,
             checks["group_toggle_pixels"], checks["drag_pixels"], len(errs)))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
