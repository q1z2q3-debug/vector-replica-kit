#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 58 轮纹饰谱上器页 chromium 实开验收（三档真实像素差）。"""
from __future__ import annotations

import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "docs/deer_pattern.html")
OUT = os.path.join(ROOT, "examples/v60/browser_check.json")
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
        checks["title"] = "纹饰谱上器" in pg.title()
        imgs = [pg.locator("img.xiang").nth(i).evaluate(
            "e=>[e.naturalWidth,e.naturalHeight]")
            for i in range(pg.locator("img.xiang").count())]
        checks["inline_images_decoded"] = (len(imgs) == 2 and
                                           all(x[0] > 0 for x in imgs))
        checks["reading_visible"] = "弧长 UV" in pg.locator(
            ".reading").inner_text()
        m = re.search(r"const M=(\{.*?\});\n", pg.content(), re.S)
        case = json.load(open(os.path.join(ROOT, "examples/v60/case.json"),
                              encoding="utf-8"))
        if m:
            d = json.loads(html.unescape(m.group(1)))
            checks["inline_model_parts"] = (len(d["parts"]) ==
                                            case["part_count"])
            checks["inline_model_pattern"] = all(
                "pattern" in x and len(x["pattern"]) > 20
                for x in d["parts"])
            # 真比对：内联纹饰相必须与 case 逐条一致（不写恒真断言，B142）
            checks["inline_pattern_matches_case"] = all(
                x["pattern"] == y["pattern_edges"]
                for x, y in zip(d["parts"], case["parts"]))
        else:
            checks["inline_model_parts"] = False
            checks["inline_model_pattern"] = False
            checks["inline_pattern_matches_case"] = False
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

        snap("/tmp/v60_p0.png")
        phasepix = {}
        for bid in ("p1", "p2"):
            pg.locator("#" + bid).click()
            pg.wait_for_timeout(450)
            snap("/tmp/v60_%s.png" % bid)
            phasepix[bid] = diff("/tmp/v60_p0.png", "/tmp/v60_%s.png" % bid)
        checks["phase_pixels"] = phasepix
        checks["pattern_visible"] = phasepix["p1"] > 800
        checks["cut_layer_adds"] = phasepix["p2"] > phasepix["p1"]
        pg.locator("#p0").click()
        pg.wait_for_timeout(350)
        snap("/tmp/v60_p0b.png")
        checks["phase_restore_pixels"] = diff("/tmp/v60_p0.png",
                                              "/tmp/v60_p0b.png")
        checks["phase_restore_ok"] = checks["phase_restore_pixels"] < 500
        idx = None
        for i in range(checks["group_buttons"]):
            if "鹿角" in pg.locator("#g%d" % i).inner_text():
                idx = i
                break
        checks["antler_group_found"] = idx is not None
        pg.locator("#g%d" % idx).click()
        pg.wait_for_timeout(350)
        snap("/tmp/v60_no_antler.png")
        d_group = diff("/tmp/v60_p0b.png", "/tmp/v60_no_antler.png")
        checks["group_toggle_pixels"] = d_group
        checks["group_toggle_changed"] = d_group > 500
        pg.locator("#g%d" % idx).click()
        pg.wait_for_timeout(250)
        snap("/tmp/v60_all2.png")
        checks["group_restore_ok"] = diff("/tmp/v60_p0b.png",
                                          "/tmp/v60_all2.png") < d_group * .5
        snap("/tmp/v60_before.png")
        pg.mouse.move(box["x"] + box["width"] / 2,
                      box["y"] + box["height"] / 2)
        pg.mouse.down()
        pg.mouse.move(box["x"] + box["width"] / 2 + 180,
                      box["y"] + box["height"] / 2 + 20, steps=8)
        pg.mouse.up()
        pg.wait_for_timeout(400)
        snap("/tmp/v60_after.png")
        checks["drag_pixels"] = diff("/tmp/v60_before.png",
                                     "/tmp/v60_after.png")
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
                              "phase_pixels", "phase_restore_pixels",
                              "console_errors", "group_buttons"))
    d = {"kind": "deer_pattern_browser_check", "passed": passed,
         "checks": checks,
         "note": "三档真实像素差 + 内联纹饰相数据与 case 一致 + "
                 "组开关 + 拖拽 + scrollIntoView 视口断言"}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    print("纹饰谱上器 chromium 实开：%d 项 → %s | 三档 %s | 组开关 %d | "
          "拖拽 %d | 错误 %d"
          % (len(checks), "PASS" if passed else "FAIL", phasepix,
             checks["group_toggle_pixels"], checks["drag_pixels"], len(errs)))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
