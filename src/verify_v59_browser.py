#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 57 轮细化设计页 chromium 实开验收（双态切换真实像素差）。"""
from __future__ import annotations

import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "docs/deer_refine.html")
OUT = os.path.join(ROOT, "examples/v59/browser_check.json")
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
        checks["title"] = "细化来设计" in pg.title()
        imgs = [pg.locator("img.xiang").nth(i).evaluate(
            "e=>[e.naturalWidth,e.naturalHeight]")
            for i in range(pg.locator("img.xiang").count())]
        checks["seven_inline_images_decoded"] = (len(imgs) == 7 and
                                                 all(x[0] > 0 for x in imgs))
        checks["reading_visible"] = "口径变更" in pg.locator(
            ".reading").inner_text()
        # 内联模型双态数据必须与本轮 case 一致
        m = re.search(r"const M=(\{.*?\});\n", pg.content(), re.S)
        case = json.load(open(os.path.join(ROOT, "examples/v59/case.json"),
                              encoding="utf-8"))
        if m:
            d = json.loads(html.unescape(m.group(1)))
            checks["inline_model_parts"] = (len(d["parts"]) ==
                                            case["part_count"])
            checks["inline_model_has_two_states"] = all(
                "lat0" in x and "lat1" in x and "lat" not in x
                for x in d["parts"])
            # 抽稀线框两态行数可能同为 15（st=max(1,R//15)），
            # 但内容必须不同：比首个坐标串，不比长度（B137）
            checks["inline_model_design_not_base"] = all(
                x["lat1"][0] != x["lat0"][0] or
                x["lat1"][-1] != x["lat0"][-1] for x in d["parts"])
        else:
            checks["inline_model_parts"] = False
            checks["inline_model_has_two_states"] = False
            checks["inline_model_design_not_base"] = False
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

        # 双态三档逐档真实像素差
        snap("/tmp/v59_s0.png")
        statepix = {}
        for bid in ("s1", "s2"):
            pg.locator("#" + bid).click()
            pg.wait_for_timeout(450)
            snap("/tmp/v59_%s.png" % bid)
            statepix[bid] = diff("/tmp/v59_s0.png", "/tmp/v59_%s.png" % bid)
        checks["state_pixels"] = statepix
        checks["state_switches_visible"] = (statepix["s1"] > 800 and
                                            statepix["s2"] > statepix["s1"])
        pg.locator("#s0").click()
        pg.wait_for_timeout(350)
        snap("/tmp/v59_s0b.png")
        checks["state_restore_pixels"] = diff("/tmp/v59_s0.png",
                                              "/tmp/v59_s0b.png")
        checks["state_restore_ok"] = checks["state_restore_pixels"] < 500
        # 分组开关
        idx = None
        for i in range(checks["group_buttons"]):
            if "鹿角" in pg.locator("#g%d" % i).inner_text():
                idx = i
                break
        checks["antler_group_found"] = idx is not None
        pg.locator("#g%d" % idx).click()
        pg.wait_for_timeout(350)
        snap("/tmp/v59_no_antler.png")
        d_group = diff("/tmp/v59_s0b.png", "/tmp/v59_no_antler.png")
        checks["group_toggle_pixels"] = d_group
        checks["group_toggle_changed"] = d_group > 500
        pg.locator("#g%d" % idx).click()
        pg.wait_for_timeout(250)
        snap("/tmp/v59_all2.png")
        checks["group_restore_ok"] = diff("/tmp/v59_s0b.png",
                                          "/tmp/v59_all2.png") < d_group * .5
        # 拖拽
        snap("/tmp/v59_before.png")
        pg.mouse.move(box["x"] + box["width"] / 2,
                      box["y"] + box["height"] / 2)
        pg.mouse.down()
        pg.mouse.move(box["x"] + box["width"] / 2 + 180,
                      box["y"] + box["height"] / 2 + 20, steps=8)
        pg.mouse.up()
        pg.wait_for_timeout(400)
        snap("/tmp/v59_after.png")
        checks["drag_pixels"] = diff("/tmp/v59_before.png",
                                     "/tmp/v59_after.png")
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
                              "state_pixels", "state_restore_pixels",
                              "console_errors", "group_buttons"))
    d = {"kind": "deer_refine_browser_check", "passed": passed,
         "checks": checks,
         "note": "双态三档真实像素差 + 内联模型双态数据与 case 一致 + "
                 "组开关 + 拖拽 + scrollIntoView 视口断言"}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    print("细化设计 chromium 实开：%d 项 → %s | 双态 %s | 组开关 %d | "
          "拖拽 %d | 错误 %d"
          % (len(checks), "PASS" if passed else "FAIL", statepix,
             checks["group_toggle_pixels"], checks["drag_pixels"], len(errs)))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
