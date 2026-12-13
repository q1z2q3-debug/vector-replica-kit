#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.8 进化谱系页真实浏览器验收：五代切换、批评图解码、零外链。"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import wire3d  # noqa: E402


def run(html_path: str, shots_dir: str | None = None) -> dict:
    from playwright.sync_api import sync_playwright
    errs = []
    with sync_playwright() as p:
        exe = "/usr/local/bin/chromium" if os.path.exists("/usr/local/bin/chromium") else None
        b = p.chromium.launch(headless=True, executable_path=exe,
                              args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": 1280, "height": 1000})
        pg.on("console", lambda m: errs.append("console:%s:%s" % (m.type, m.text))
              if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append("pageerror:%s" % e))
        pg.goto("file://" + os.path.abspath(html_path), wait_until="load",
                timeout=90000)
        pg.wait_for_timeout(1600)
        st = pg.evaluate("""() => ({gens:D.gens.length,critics:D.critics.length,
          events:D.guidance_events,absorption:D.absorption,peak:D.peak,
          interval:D.all_in_interval,
          bigLoaded:(function(){const x=document.querySelector('#big');
            return !!(x&&x.complete&&x.naturalWidth>0)})(),
          bigW:(function(){const x=document.querySelector('#big');
            return x?x.naturalWidth:0})(),
          tableRows:document.querySelectorAll('#trace tr').length,
          criticLoaded:(function(){const a=[].slice.call(
            document.querySelectorAll('#critics img'));
            return a.filter(function(x){return x.complete&&x.naturalWidth>0}).length})(),
          intro:document.querySelector('#intro').textContent.indexOf('回写')>=0,
          boundary:document.querySelector('#boundary').textContent.indexOf('不宣称')>=0})""")
        src0 = pg.evaluate("() => document.querySelector('#big').src")
        if shots_dir:
            os.makedirs(shots_dir, exist_ok=True)
            pg.screenshot(path=os.path.join(shots_dir, "01_进化谱系_gen0.png"),
                          full_page=True)
        # 逐代切换：src 必须每次不同，且图片都能解码
        srcs = [src0]
        for i in range(1, 5):
            pg.click("#gens button:nth-child(%d)" % (i + 1))
            pg.wait_for_timeout(260)
            srcs.append(pg.evaluate("""() => ({src:document.querySelector('#big').src,
              w:document.querySelector('#big').naturalWidth,
              on:document.querySelector('#gens button.on').textContent})"""))
            if shots_dir and i == 4:
                pg.screenshot(path=os.path.join(shots_dir, "02_进化谱系_gen4.png"),
                              full_page=True)
        # 键盘逐代浏览
        pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(200)
        wrapped = pg.evaluate("() => cur")
        b.close()
    with open(html_path, encoding="utf-8") as f:
        html = f.read()
    off = wire3d.offline_check(html)
    ok = (st["gens"] == 5 and st["critics"] == 3 and st["events"] == 5
          and st["interval"] == "是" and st["bigLoaded"] and st["bigW"] > 600
          and st["tableRows"] == 6 and st["criticLoaded"] == 3
          and st["intro"] and st["boundary"]
          and all(x["w"] > 600 for x in srcs[1:])
          and len(set([src0] + [x["src"] for x in srcs[1:]])) == 5
          and wrapped == 0 and not errs and off["ok"])
    return {"ok": bool(ok), "html": os.path.relpath(html_path, ROOT),
            "runtime": st,
            "generation_switch": {"distinct_src": len(set(
                [src0] + [x["src"] for x in srcs[1:]])),
                "widths": [x["w"] for x in srcs[1:]]},
            "keyboard_wrap_to_gen0": wrapped,
            "offline": off, "console_page_errors": errs,
            "judge": ("chromium 实开：5 代图全解码且逐代不同、3 批评图解码、"
                      "轨迹表 6 行、诚实边界声明在位、0 错误、零外链")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", default=os.path.join(
        ROOT, "out/creative/AI设计闭环_五代进化谱系.html"))
    ap.add_argument("--shots", default=None)
    ap.add_argument("--report", default=os.path.join(
        ROOT, "examples/creative_loop/creative_browser_report.json"))
    a = ap.parse_args()
    r = run(a.html, a.shots)
    with open(a.report, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: r[k] for k in ("ok", "runtime",
                                        "generation_switch",
                                        "console_page_errors")},
                     ensure_ascii=False, indent=2))
    print("creative-loop browser verification:",
          "passed" if r["ok"] else "FAILED")
    sys.exit(0 if r["ok"] else 1)


if __name__ == "__main__":
    main()
