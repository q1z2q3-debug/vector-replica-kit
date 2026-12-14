#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 59 轮设计升级页 chromium 实开验收（四档 × 六相 + 单变量结构断言）。"""
from __future__ import annotations

import html
import json
import numpy as np
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "docs/deer_upgrade.html")
OUT = os.path.join(ROOT, "examples/v61/browser_check.json")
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
        checks["title"] = "设计升级" in pg.title()
        imgs = [pg.locator("img.xiang").nth(i).evaluate(
            "e=>[e.naturalWidth,e.naturalHeight]")
            for i in range(pg.locator("img.xiang").count())]
        checks["inline_images_decoded"] = (len(imgs) == 2 and
                                           all(x[0] > 0 for x in imgs))
        checks["reading_visible"] = "一型六相" in pg.locator(
            ".reading").inner_text()
        checks["six_phase_buttons"] = pg.locator("button[id^=m]").count()
        checks["four_doc_buttons"] = pg.locator("button[id^=d]").count()
        checks["lock_rows"] = pg.locator("table").first.locator("tr").count()
        checks["stage_rows"] = pg.locator("table").last.locator("tr").count()
        m = re.search(r"const M=(\{.*?\});\n", pg.content(), re.S)
        case = json.load(open(os.path.join(ROOT, "examples/v61/case.json"),
                              encoding="utf-8"))
        if m:
            d = json.loads(html.unescape(m.group(1)))
            checks["inline_model_parts"] = (len(d["parts"]) ==
                                            case["part_count"])
            checks["inline_six_phases"] = len(d["phases"]) == 6
            # 单变量结构：几何数据只有一份，六相仅是色相表
            checks["single_variable_structure"] = all(
                set(("lat", "grid", "pattern", "iso", "patch", "xiang"))
                <= set(x) and "phase" not in x
                for x in d["parts"])
            checks["inline_pattern_matches_case"] = all(
                x["pattern"] == y["pattern_edges"]
                for x, y in zip(d["parts"], case["parts"]))
            checks["inline_xiang_matches_case"] = all(
                x["xiang"] == case["xiang_edges"].get(x["key"], [])
                for x in d["parts"])
            checks["phase_only_colors"] = all(
                set(("body", "ink", "cut", "xiang", "orn")) <= set(x)
                and not any(k in x for k in ("lat", "verts", "grid"))
                for x in d["phases"])
        else:
            for k in ("inline_model_parts", "inline_six_phases",
                      "single_variable_structure",
                      "inline_pattern_matches_case",
                      "inline_xiang_matches_case", "phase_only_colors"):
                checks[k] = False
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

        def meandiff(a, c):
            """平均 RGB L1 差（B145：像素计数只证『变了』，不证『变成六种』）。"""
            q = np.asarray(ImageChops.difference(
                Image.open(a).convert("RGB"),
                Image.open(c).convert("RGB")), dtype=np.float64)
            return round(float(q.sum() / 3 / max(q.shape[0] * q.shape[1], 1)), 4)

        snap("/tmp/v61_d0.png")
        docpix = {}
        for bid in ("d1", "d2", "d3"):
            pg.locator("#" + bid).click()
            pg.wait_for_timeout(420)
            snap("/tmp/v61_%s.png" % bid)
            docpix[bid] = diff("/tmp/v61_d0.png", "/tmp/v61_%s.png" % bid)
        checks["doc_pixels"] = docpix
        checks["four_docs_visible"] = (docpix["d1"] > 800 and
                                       docpix["d2"] > docpix["d1"] and
                                       docpix["d3"] >= docpix["d2"])
        # 六相：在象层全开档下换相，逐相真实像素差
        pg.locator("#d3").click()
        pg.wait_for_timeout(350)
        snap("/tmp/v61_p0.png")
        phpix, phmean = {}, {}
        for k in range(1, 6):
            pg.locator("#m%d" % k).click()
            pg.wait_for_timeout(300)
            snap("/tmp/v61_ph%d.png" % k)
            phpix["P%d" % k] = diff("/tmp/v61_p0.png",
                                    "/tmp/v61_ph%d.png" % k)
            phmean["P%d" % k] = meandiff("/tmp/v61_p0.png",
                                         "/tmp/v61_ph%d.png" % k)
        checks["phase_pixels"] = phpix
        checks["phase_mean_color_diff"] = phmean
        checks["six_phases_visible"] = all(v > 500 for v in phpix.values())
        # B145：色相必须真的不同（平均色差至少 4 个互异值），
        # 不能只靠「线像素都被改色」把计数凑成同一个数
        checks["six_phases_are_distinct"] = (len(set(phmean.values())) >= 4
                                             and min(phmean.values()) > 0.05)
        # M 键换相
        before = pg.locator("#phname").inner_text()
        pg.keyboard.press("m")
        pg.wait_for_timeout(250)
        checks["m_key_switches_phase"] = (pg.locator("#phname").inner_text()
                                          != before)
        pg.locator("#m0").click()
        pg.locator("#d0").click()
        pg.wait_for_timeout(350)
        snap("/tmp/v61_d0b.png")
        checks["doc_restore_pixels"] = diff("/tmp/v61_d0.png",
                                            "/tmp/v61_d0b.png")
        checks["doc_restore_ok"] = checks["doc_restore_pixels"] < 500
        idx = None
        for i in range(checks["group_buttons"]):
            if "鹿角" in pg.locator("#g%d" % i).inner_text():
                idx = i
                break
        checks["antler_group_found"] = idx is not None
        pg.locator("#g%d" % idx).click()
        pg.wait_for_timeout(350)
        snap("/tmp/v61_no_antler.png")
        d_group = diff("/tmp/v61_d0b.png", "/tmp/v61_no_antler.png")
        checks["group_toggle_pixels"] = d_group
        checks["group_toggle_changed"] = d_group > 500
        pg.locator("#g%d" % idx).click()
        pg.wait_for_timeout(250)
        snap("/tmp/v61_all2.png")
        checks["group_restore_ok"] = diff("/tmp/v61_d0b.png",
                                          "/tmp/v61_all2.png") < d_group * .5
        snap("/tmp/v61_before.png")
        pg.mouse.move(box["x"] + box["width"] / 2,
                      box["y"] + box["height"] / 2)
        pg.mouse.down()
        pg.mouse.move(box["x"] + box["width"] / 2 + 180,
                      box["y"] + box["height"] / 2 + 20, steps=8)
        pg.mouse.up()
        pg.wait_for_timeout(400)
        snap("/tmp/v61_after.png")
        checks["drag_pixels"] = diff("/tmp/v61_before.png",
                                     "/tmp/v61_after.png")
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
    skip = ("drag_pixels", "group_toggle_pixels", "doc_pixels",
            "phase_pixels", "doc_restore_pixels", "console_errors",
            "group_buttons", "six_phase_buttons", "four_doc_buttons",
            "lock_rows", "stage_rows")
    passed = all(v for k, v in checks.items() if k not in skip)
    d = {"kind": "deer_upgrade_browser_check", "passed": passed,
         "checks": checks,
         "note": "四档 × 六相真实像素差 + M 键 + 单变量结构断言"
                 "（几何一份、phases 仅色相）+ 组开关 + 拖拽"}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    print("设计升级 chromium 实开：%d 项 → %s | 四档 %s | 六相 %s | "
          "组开关 %d | 拖拽 %d | 错误 %d | 色差 %s"
          % (len(checks), "PASS" if passed else "FAIL", docpix, phpix,
             checks["group_toggle_pixels"], checks["drag_pixels"], len(errs),
             phmean))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
