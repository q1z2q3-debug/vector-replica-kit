#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v47_browser.py — 130 器型主页面 chromium 实开（非静态断言）。"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from playwright.sync_api import sync_playwright  # noqa: E402

PAGE = os.path.join(ROOT, "out/v47/继续_候选池闭合_拓扑线框可旋转.html")
OUT = os.path.join(ROOT, "out/v47/v47_browser_report.json")


def painted(pg):
    return pg.evaluate("""() => {const c=document.getElementById('flat'),
      d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;
      for(let i=0;i<d.length;i+=4)if(d[i]<230)n++;return n}""")


def main() -> dict:
    errs, res = [], {}
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True,
                               executable_path="/usr/local/bin/chromium",
                               args=["--no-sandbox", "--enable-webgl",
                                     "--use-gl=swiftshader"])
        pg = b.new_page(viewport={"width": 1100, "height": 860})
        pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        pg.on("console", lambda m: errs.append("console:" + m.text)
              if m.type == "error" else None)
        pg.goto("file://" + PAGE, wait_until="load", timeout=300000)
        pg.wait_for_timeout(2200)
        res["boot"] = pg.evaluate("""() => ({title:document.title,
          renderer:!!renderer,cases:DATA.cases.length,dims:DATA.dims.count,
          ticks:DATA.dims.ticks_total,dimsRows:Object.keys(DATA.dims.rows).length,
          gap3:DATA.gap3.count,gap4:DATA.gap4.count,
          poolClosed:DATA.gap4.pool_closed,poolN:DATA.gap4.pool_n,
          gap4Gate:DATA.gap4.gate.passed,
          caseButtons:document.querySelectorAll('#cases button[data-key]').length,
          groupButtons:document.querySelectorAll('#cases button.grp').length,
          modes:document.querySelectorAll('#modes button[data-mode]').length,
          ringed:DATA.cases.filter(c=>c.ring_edges).length,
          everyCaseInDims:DATA.cases.every(c=>!!DATA.dims.rows[c.key]),
          naKeys:DATA.cases.filter(c=>DATA.dims.rows[c.key].na).map(c=>c.key)})""")
        # B83：长页 canvas 落到视口外，交互验收前先 scrollIntoView + 视口断言
        pg.evaluate('() => document.getElementById("stage").scrollIntoView({block:"center"})')
        pg.wait_for_timeout(400)
        inview = pg.evaluate("""() => {const r=document.getElementById('gl').getBoundingClientRect();
          return r.top>=0 && r.bottom<=innerHeight && r.width>100}""")
        res["canvas_in_view"] = inview
        if not inview:
            raise RuntimeError("canvas 仍不在视口内，验收器不可信")
        # K 键 → ㉒ 候选池闭合档
        pg.keyboard.press("k"); pg.wait_for_timeout(700)
        res["mode22"] = {"mode": pg.evaluate("() => S.mode"),
                         "painted": painted(pg)}
        # J 键 ㉑ 档回归
        pg.keyboard.press("j"); pg.wait_for_timeout(500)
        res["mode21_regression"] = {"mode": pg.evaluate("() => S.mode"),
                                    "painted": painted(pg)}
        # 逐件切：新 33 件抽 8 + 旧件 2 + 不适用 2
        keys = ("baofu", "zhuanxin", "sanzu", "bianhu", "juebei",
                "kuikoupan", "xiudun", "shuixianpen",
                "zhichui", "meiping", "gourd", "yaoling")
        cases = {}
        for key in keys:
            pg.evaluate("(k) => setCase(k)", key); pg.wait_for_timeout(300)
            cases[key] = {
                "key": pg.evaluate("() => cur.key"),
                "group": pg.evaluate("() => cur.group"),
                "facets": pg.evaluate("() => cur.facets"),
                "verts": pg.evaluate("() => cur.verts.length"),
                "in_dims": pg.evaluate("() => !!DATA.dims.rows[cur.key]"),
                "ticks": pg.evaluate("() => DATA.dims.rows[cur.key].ticks.length"),
                "na": pg.evaluate("() => DATA.dims.rows[cur.key].na"),
            }
        res["per_case"] = cases
        # ⑳ 档：新件出真刻度 / 旧件正常 / 2 件不适用不伪造
        dims = {}
        for key in ("baofu", "zhichui", "meiping", "gourd"):
            pg.evaluate('(k) => {setCase(k);setMode("dims")}', key)
            pg.wait_for_timeout(450)
            dims[key] = {"mode": pg.evaluate("() => S.mode"),
                         "painted": painted(pg)}
        res["dims"] = dims
        # 3D 拖拽 + R 回归（B84：在有环旧件上测）
        pg.evaluate('() => {setCase("baofu");setMode("3d")}')
        pg.wait_for_timeout(900)
        pg.evaluate('() => document.getElementById("stage").scrollIntoView({block:"center"})')
        pg.wait_for_timeout(350)
        y0 = pg.evaluate("() => S.yaw")
        box = pg.evaluate("""() => {const r=document.getElementById('gl').getBoundingClientRect();
          return {x:r.x+r.width/2,y:r.y+r.height/2}}""")
        pg.mouse.move(box["x"], box["y"])
        pg.mouse.down(); pg.mouse.move(box["x"] + 160, box["y"] + 30, steps=12)
        pg.mouse.up(); pg.wait_for_timeout(400)
        y1 = pg.evaluate("() => S.yaw")
        res["drag"] = {"yaw0": y0, "yaw1": y1, "changed": abs(y1 - y0) > .05}
        res["R_no_ring"] = pg.evaluate(
            "() => ({key:cur.key,rings:S.rings,ringObj:!!ringObj,"
            "hasEdges:!!cur.ring_edges})")
        pg.evaluate('() => setCase("zhichui")'); pg.wait_for_timeout(350)
        pg.click("#rings"); pg.wait_for_timeout(300)
        r_off = pg.evaluate("() => ({rings:S.rings,ringObj:!!ringObj})")
        pg.click("#rings"); pg.wait_for_timeout(300)
        r_on = pg.evaluate("() => ({rings:S.rings,ringObj:!!ringObj})")
        res["R_toggle"] = {"off": r_off, "on": r_on}
        pg.close(); b.close()

    checks = {
        "boot_130": (res["boot"]["cases"] == 130 and
                     res["boot"]["caseButtons"] == 130 and
                     res["boot"]["groupButtons"] == 10 and
                     res["boot"]["renderer"] is True and
                     res["boot"]["dims"] == 130 and
                     res["boot"]["dimsRows"] == 130 and
                     res["boot"]["ticks"] == 1408 and
                     res["boot"]["gap3"] == 20 and
                     res["boot"]["gap4"] == 33 and
                     res["boot"]["poolN"] == 53 and
                     res["boot"]["poolClosed"] is True and
                     res["boot"]["gap4Gate"] is True and
                     res["boot"]["ringed"] == 6 and
                     res["boot"]["everyCaseInDims"] is True and
                     sorted(res["boot"]["naKeys"]) == ["gourd", "meiping"]),
        "canvas_in_view": res["canvas_in_view"],
        "mode22": (res["mode22"]["mode"] == "gap4" and
                   res["mode22"]["painted"] > 4000),
        "mode21_regression": (res["mode21_regression"]["mode"] == "gap3" and
                              res["mode21_regression"]["painted"] > 4000),
        "per_case_12": (len(res["per_case"]) == 12 and
                        all(x["key"] == k and x["verts"] > 1000
                            for k, x in res["per_case"].items())),
        "new_group_gap4": all(res["per_case"][k]["group"] == "gap4"
                              for k in ("baofu", "zhuanxin", "sanzu",
                                        "bianhu", "juebei", "kuikoupan",
                                        "xiudun", "shuixianpen")),
        "new_all_have_dims_and_ticks": all(
            res["per_case"][k]["in_dims"] and res["per_case"][k]["ticks"] == 11
            for k in ("baofu", "zhuanxin", "sanzu", "bianhu",
                      "juebei", "kuikoupan", "xiudun", "shuixianpen")),
        "na_no_fake_ticks": (res["per_case"]["meiping"]["na"] is True and
                             res["per_case"]["gourd"]["na"] is True and
                             res["per_case"]["meiping"]["ticks"] == 0 and
                             res["per_case"]["gourd"]["ticks"] == 0),
        "facets": (res["per_case"]["kuikoupan"]["facets"] == 12 and
                   res["per_case"]["juebei"]["facets"] == 0),
        "dims_all_real": (all(x["mode"] == "dims" and x["painted"] > 2500
                              for x in res["dims"].values()) and
                          res["dims"]["baofu"]["painted"] !=
                          res["dims"]["meiping"]["painted"]),
        "drag": res["drag"]["changed"],
        "R_no_ring_honest": (res["R_no_ring"]["key"] == "baofu" and
                             res["R_no_ring"]["hasEdges"] is False and
                             res["R_no_ring"]["ringObj"] is False),
        "R_toggle": (res["R_toggle"]["off"]["rings"] is False and
                     res["R_toggle"]["off"]["ringObj"] is False and
                     res["R_toggle"]["on"]["rings"] is True and
                     res["R_toggle"]["on"]["ringObj"] is True),
        "no_console_errors": not errs,
    }
    out = {"version": "4.7", "checks": checks,
           "passed": all(checks.values()),
           "failed": [k for k, v in checks.items() if not v],
           "errors": errs, "detail": res}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps({"passed": out["passed"], "failed": out["failed"],
                      "checks": checks, "errors": errs,
                      "mode22_painted": res["mode22"]["painted"],
                      "yaw": res["drag"]}, ensure_ascii=False, indent=2))
    if not out["passed"]:
        sys.exit(1)
    return out


if __name__ == "__main__":
    main()
