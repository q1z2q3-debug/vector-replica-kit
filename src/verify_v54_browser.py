#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 52 轮独立件轨页 chromium 实开验收。

B27/B83/B117 纪律：页面变长先 scrollIntoView + bbox 视口断言，
否则鼠标事件进不了 canvas，误判「3D 不转」。
每个构件开关都要用**像素变化**证真生效，不能只看按钮 class 变 on。
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "docs/independent.html")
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
        checks["title"] = "独立件轨" in pg.title()
        imgs = pg.locator("img").evaluate_all(
            "es=>es.map(e=>[e.naturalWidth,e.naturalHeight])")
        checks["triview_decoded"] = bool(imgs) and imgs[0][0] > 0
        checks["tables"] = pg.locator("table").count()
        pg.locator("#stage").scroll_into_view_if_needed()
        pg.wait_for_timeout(300)
        box = pg.locator("#gl").bounding_box()
        checks["stage_in_viewport"] = (0 <= box["y"] and
                                       box["y"] + box["height"] <= 902)
        clip = {"x": box["x"], "y": box["y"],
                "width": box["width"], "height": box["height"]}

        def snap(tag):
            path = "/tmp/v54_%s.png" % tag
            pg.screenshot(path=path, clip=clip)
            return Image.open(path).convert("RGB")

        def delta(a, c):
            return sum(1 for px in ImageChops.difference(a, c).getdata()
                       if px != (0, 0, 0))

        base = snap("base")
        diffs = {}
        for bid in ("p1", "p2", "p3"):
            pg.locator("#" + bid).click()
            pg.wait_for_timeout(260)
            d = delta(base, snap(bid))
            diffs[bid] = d
            checks[bid + "_pixels"] = d
            checks[bid + "_effective"] = d > 1000
            pg.locator("#" + bid).click()   # 关回，逐个单变量测
            pg.wait_for_timeout(180)
        # 拖拽旋转
        pg.mouse.move(box["x"] + box["width"] / 2,
                      box["y"] + box["height"] / 2)
        pg.mouse.down()
        pg.mouse.move(box["x"] + box["width"] / 2 + 180,
                      box["y"] + box["height"] / 2 + 20, steps=8)
        pg.mouse.up()
        pg.wait_for_timeout(350)
        drag = delta(base, snap("drag"))
        checks["drag_pixels"] = drag
        checks["drag_effective"] = drag > 1000
        pg.locator("#spin").click()
        pg.wait_for_timeout(150)
        checks["spin_on"] = pg.locator("#spin").get_attribute("class") == "on"
        checks["console_errors"] = errs
        checks["zero_console_errors"] = len(errs) == 0
        b.close()
    passed = all(v for k, v in checks.items()
                 if not k.endswith("_pixels") and k not in
                 ("console_errors", "tables"))
    d = {"kind": "independent_browser_check", "passed": passed,
         "checks": checks,
         "note": "三构件开关逐个单变量像素验收；B117 scrollIntoView + 视口断言"}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    print("独立件轨页实开：%d 项 → %s | 构件像素 %s | 拖拽 %d | 错误 %d"
          % (len(checks), "PASS" if passed else "FAIL",
             diffs, checks["drag_pixels"], len(errs)))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
