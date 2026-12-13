#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v46_browser.py — 97 器型主页面 chromium 实开（非静态断言）。"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from playwright.sync_api import sync_playwright  # noqa: E402

PAGE = os.path.join(ROOT, "out/v46/继续_形制第三批_拓扑线框可旋转.html")
OUT = os.path.join(ROOT, "out/v46/v46_browser_report.json")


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
        pg.goto("file://" + PAGE, wait_until="load", timeout=240000)
        pg.wait_for_timeout(1800)
        res["boot"] = pg.evaluate("""() => ({title:document.title,
          renderer:!!renderer,cases:DATA.cases.length,dims:DATA.dims.count,
          gap3:DATA.gap3.count,pool:DATA.gap3.candidate_pool_n,
          gap3Gate:DATA.gap3.gate.passed,
          caseButtons:document.querySelectorAll('#cases button[data-key]').length,
          groupButtons:document.querySelectorAll('#cases button.grp').length,
          modes:document.querySelectorAll('#modes button[data-mode]').length,
          ringed:DATA.cases.filter(c=>c.ring_edges).length})""")
        # J 键 → ㉑ 形制谱档
        pg.keyboard.press("j"); pg.wait_for_timeout(600)
        res["mode21"] = {"mode": pg.evaluate("() => S.mode"),
                         "painted": painted(pg)}
        # 逐件切 6 件新增 + 2 件旧件：3D 与 ⑳ fallback
        cases = {}
        for key in ("yaoling", "juban", "zanpan", "bafang_hulu",
                    "maotong", "wudang", "meiping", "zhichui"):
            pg.evaluate("(k) => setCase(k)", key); pg.wait_for_timeout(350)
            cases[key] = {
                "key": pg.evaluate("() => cur.key"),
                "title": pg.evaluate("() => cur.title"),
                "verts": pg.evaluate("() => cur.verts.length"),
                "facets": pg.evaluate("() => cur.facets"),
                "group": pg.evaluate("() => cur.group"),
                "in_dims": pg.evaluate("() => !!DATA.dims.rows[cur.key]"),
            }
        res["per_case"] = cases
        # ⑳ fallback（新增件）与正常尺寸档（旧件）
        pg.evaluate('() => {setCase("yaoling");setMode("dims")}')
        pg.wait_for_timeout(450)
        res["dims_fallback_painted"] = painted(pg)
        pg.evaluate('() => {setCase("zhichui");setMode("dims")}')
        pg.wait_for_timeout(450)
        res["dims_normal_painted"] = painted(pg)
        # 3D 拖拽 + R 回归
        pg.evaluate('() => {setCase("yaoling");setMode("3d")}')
        pg.wait_for_timeout(900)
        # B83：页面变长后 canvas 落到视口外（B27 同族），鼠标事件进不去。
        # 尺子被带偏、不是功能坏：先 scrollIntoView + 视口断言再测交互。
        pg.evaluate('() => document.getElementById("stage").scrollIntoView({block:"center"})')
        pg.wait_for_timeout(350)
        in_view = pg.evaluate("""() => {const r=document.getElementById('gl').getBoundingClientRect();
          return r.top>=0 && r.bottom<=innerHeight && r.width>100}""")
        if not in_view:
            raise RuntimeError("canvas 仍不在视口内，验收器不可信")
        y0 = pg.evaluate("() => S.yaw")
        box = pg.evaluate("""() => {const r=document.getElementById('gl').getBoundingClientRect();
          return {x:r.x+r.width/2,y:r.y+r.height/2,w:r.width,h:r.height}}""")
        pg.mouse.move(box["x"], box["y"])
        pg.mouse.down(); pg.mouse.move(box["x"] + 160, box["y"] + 30, steps=12)
        pg.mouse.up(); pg.wait_for_timeout(400)
        y1 = pg.evaluate("() => S.yaw")
        res["drag"] = {"yaw0": y0, "yaw1": y1, "changed": abs(y1 - y0) > .05}
        # B84：验收器隐含「当前器型有环」前提。新增件 yaoling 本就无
        # ring_edges，S.rings 可开但 ringObj 应为 false（正确行为）。
        # R 开关回归必须在有环旧件 zhichui 上做，另留一条无环件断言。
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
        "boot_97": (res["boot"]["cases"] == 97 and
                    res["boot"]["caseButtons"] == 97 and
                    res["boot"]["renderer"] is True and
                    res["boot"]["gap3"] == 20 and
                    res["boot"]["pool"] == 53 and
                    res["boot"]["gap3Gate"] is True and
                    res["boot"]["groupButtons"] == 9 and
                    res["boot"]["ringed"] == 6),
        "mode21": (res["mode21"]["mode"] == "gap3" and
                   res["mode21"]["painted"] > 4000),
        "per_case_8": (len(res["per_case"]) == 8 and
                       all(x["key"] == k and x["verts"] > 1000
                           for k, x in res["per_case"].items())),
        "new_group_gap3": all(res["per_case"][k]["group"] == "gap3"
                              for k in ("yaoling", "juban", "zanpan",
                                        "bafang_hulu", "maotong", "wudang")),
        "new_not_in_dims": all(not res["per_case"][k]["in_dims"]
                               for k in ("yaoling", "juban", "zanpan",
                                         "bafang_hulu", "maotong", "wudang")),
        "old_in_dims": all(res["per_case"][k]["in_dims"]
                           for k in ("meiping", "zhichui")),
        "dims_fallback": (res["dims_fallback_painted"] > 1000 and
                          res["dims_normal_painted"] > 3000 and
                          res["dims_fallback_painted"] !=
                          res["dims_normal_painted"]),
        "facets": (res["per_case"]["juban"]["facets"] == 12 and
                   res["per_case"]["bafang_hulu"]["facets"] == 8),
        "drag": res["drag"]["changed"],
        "R_no_ring_honest": (res["R_no_ring"]["key"] == "yaoling" and
                             res["R_no_ring"]["hasEdges"] is False and
                             res["R_no_ring"]["ringObj"] is False),
        "R_toggle": (res["R_toggle"]["off"]["rings"] is False and
                     res["R_toggle"]["off"]["ringObj"] is False and
                     res["R_toggle"]["on"]["rings"] is True and
                     res["R_toggle"]["on"]["ringObj"] is True),
        "no_console_errors": not errs,
    }
    out = {"version": "4.6", "checks": checks,
           "passed": all(checks.values()),
           "failed": [k for k, v in checks.items() if not v],
           "errors": errs, "detail": res}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps({"passed": out["passed"], "failed": out["failed"],
                      "checks": checks, "errors": errs,
                      "mode21_painted": res["mode21"]["painted"],
                      "yaw": res["drag"]}, ensure_ascii=False, indent=2))
    if not out["passed"]:
        sys.exit(1)
    return out


if __name__ == "__main__":
    main()
