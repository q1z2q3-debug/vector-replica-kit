#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v44_browser.py — ⑳ 档 chromium 实开 + 打印版逐族 @media print 复核。

产物：out/v44/v44_browser_report.json（实开证据，不进 Pages 静态目录口径）
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from playwright.sync_api import sync_playwright   # noqa: E402

PAGE = os.path.join(ROOT, "out/v44/继续_尺寸体系回流_拓扑线框可旋转.html")
DOCS = os.path.join(ROOT, "docs")
EX = json.load(open(os.path.join(ROOT, "examples/v42/export_manifest.json"),
                    encoding="utf-8"))
OUT = os.path.join(ROOT, "out/v44/v44_browser_report.json")


def painted(pg, selector="#flat"):
    return pg.evaluate("""(sel) => {const c=document.querySelector(sel),
      d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;
      for(let i=0;i<d.length;i+=4)if(d[i]<230)n++;return n}""", selector)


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
        pg.goto("file://" + PAGE, wait_until="load", timeout=180000)
        pg.wait_for_timeout(1600)
        res["boot"] = pg.evaluate("""() => ({title:document.title,
          renderer:!!renderer,cases:DATA.cases.length,dims:DATA.dims.count,
          ticks:DATA.dims.ticks_total,fams:Object.keys(DATA.dims.families).length,
          modes:document.querySelectorAll('#modes button[data-mode]').length,
          ringed:DATA.cases.filter(c=>c.ring_edges).length})""")
        # V 键 → ⑳ 档
        pg.keyboard.press("v"); pg.wait_for_timeout(600)
        res["mode20"] = {"mode": pg.evaluate("() => S.mode"),
                         "painted": painted(pg)}
        # 逐件切：有刻度件 / na 件，画布像素应不同且文案不同
        cases = {}
        for key in ("zhichui", "meiping", "gourd", "dapan"):
            pg.evaluate("(k) => setCase(k)", key); pg.wait_for_timeout(400)
            pg.evaluate('() => setMode("dims")'); pg.wait_for_timeout(400)
            cases[key] = {
                "painted": painted(pg),
                "d": pg.evaluate("""() => {const d=DATA.dims.rows[cur.key];
                  return {diam:d.diam,H:d.H_model,ticks:d.ticks.length,na:d.na}}"""),
                "flat_text": pg.evaluate("""() => {const c=document.getElementById('flat');
                  return c.toDataURL().length}"""),
            }
        res["per_case"] = cases
        # A 轨回归：R 开关仍生效
        pg.evaluate('() => {setCase("zhichui");setMode("3d")}')
        pg.wait_for_timeout(600)
        pg.click("#rings"); pg.wait_for_timeout(350)
        res["R_off"] = pg.evaluate("() => ({rings:S.rings,ringObj:!!ringObj})")
        pg.click("#rings"); pg.wait_for_timeout(350)
        res["R_on"] = pg.evaluate("() => ({rings:S.rings,ringObj:!!ringObj})")
        pg.close()
        b.close()

        # ---- 打印版逐族实开 ----
        b = pw.chromium.launch(headless=True,
                               executable_path="/usr/local/bin/chromium",
                               args=["--no-sandbox"])
        pg = b.new_page()
        pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        prints = []
        for fam, p in sorted(EX["pages"].items()):
            fp = os.path.join(ROOT, p["path"])
            pg.goto("file://" + fp, wait_until="load", timeout=60000)
            pg.emulate_media(media="print")
            pg.wait_for_timeout(120)
            pdf = pg.pdf(format="A4", landscape=True,
                         print_background=True, margin={"top": "12mm"})
            info = pg.evaluate("""() => ({polylines:document.querySelectorAll('polyline').length,
              dimsGroups:document.querySelectorAll('g.dims').length,
              dimLines:document.querySelectorAll('g.dims line').length,
              rects:document.querySelectorAll('g.dims rect').length,
              viewBox:document.querySelector('svg').getAttribute('viewBox'),
              naText:document.documentElement.textContent.includes('弧长刻度不适用')})""")
            prints.append({"family": fam, "pdf_bytes": len(pdf),
                           "pdf_header": pdf[:4].decode("latin1"), **info})
        # 打印索引 emulate print：nav 应隐藏
        pg.goto("file://" + os.path.join(DOCS, "engineering_dims.html"),
                wait_until="load")
        pg.emulate_media(media="print"); pg.wait_for_timeout(200)
        idx = pg.evaluate("""() => ({cards:document.querySelectorAll('.card').length,
          navDisplay:getComputedStyle(document.querySelector('nav')).display,
          bodyBg:getComputedStyle(document.body).backgroundColor,
          noteText:document.querySelector('.note').textContent.slice(0,60)})""")
        idx_pdf = pg.pdf(format="A4", landscape=True, print_background=True)
        res["print"] = {"families": len(prints), "svgs": prints,
                        "index": idx, "index_pdf_bytes": len(idx_pdf)}
        pg.close(); b.close()

    # ---- 断言 ----
    checks = {
        "mode20": res["mode20"]["mode"] == "dims" and
                  res["mode20"]["painted"] > 3000,
        "per_case_4": len(res["per_case"]) == 4 and
                      all(x["painted"] > 3000 for x in
                          res["per_case"].values()),
        "na_cases_zero_ticks": all(res["per_case"][k]["d"]["ticks"] == 0
                                   and res["per_case"][k]["d"]["na"]
                                   for k in ("meiping", "gourd")),
        "ticks_11": res["per_case"]["zhichui"]["d"]["ticks"] == 11,
        "R_toggle": (res["R_off"]["rings"] is False and
                     res["R_off"]["ringObj"] is False and
                     res["R_on"]["rings"] is True and
                     res["R_on"]["ringObj"] is True),
        "print_16": len(res["print"]["svgs"]) == 16 and
                    all(x["pdf_header"] == "%PDF" and x["pdf_bytes"] > 3000
                        for x in res["print"]["svgs"]),
        "print_svg_dims": all(x["dimsGroups"] ==
                              next(p["count"] for f, p in EX["pages"].items()
                                   if f == x["family"])
                              for x in res["print"]["svgs"]),
        "print_index_css": res["print"]["index"]["navDisplay"] == "none" and
                           res["print"]["index"]["cards"] == 16 and
                           res["print"]["index_pdf_bytes"] > 3000,
        "no_console_errors": not errs,
    }
    out = {"version": "4.4", "checks": checks,
           "passed": all(checks.values()),
           "failed": [k for k, v in checks.items() if not v],
           "errors": errs, "detail": res}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps({"passed": out["passed"], "failed": out["failed"],
                      "checks": checks, "errors": errs,
                      "mode20_painted": res["mode20"]["painted"],
                      "pdf_total_bytes": sum(x["pdf_bytes"] for x in
                                             res["print"]["svgs"])},
                     ensure_ascii=False, indent=2))
    if not out["passed"]:
        sys.exit(1)
    return out


if __name__ == "__main__":
    main()
