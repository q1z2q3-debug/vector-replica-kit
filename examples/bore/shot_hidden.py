#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""examples/bore/shot_hidden.py —— 拍「分区显隐」的实拍验证图。

用法：python3 examples/bore/shot_hidden.py <html> <out.png> [要关掉的分区名...]

无参数时默认关掉「盖」——用来确认盖真能单独取掉、口部露出来。
分区的按钮由页面自己生成（#parts 下），所以这里按文字精确点击。
"""
import asyncio
import sys
from playwright.async_api import async_playwright


async def main(html, out, names):
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/local/bin/chromium",
                                    args=["--use-gl=angle", "--use-angle=swiftshader",
                                          "--enable-unsafe-swiftshader", "--no-sandbox"])
        pg = await b.new_page(viewport={"width": 1280, "height": 960})
        pg.on("pageerror", lambda e: print("[pageerror]", str(e)[:300]))
        await pg.goto("file://" + html)
        await pg.wait_for_timeout(3500)
        # 机位（默认俯视：取掉盖之后才看得见口）
        cam = sys.argv[4] if len(sys.argv) > 4 else "俯视"
        await pg.evaluate("""(nm) => {
            const b = [...document.querySelectorAll('button')].find(x => x.textContent.trim() === nm);
            if (b) { b.click(); return true; } return false;
        }""", cam)
        await pg.wait_for_timeout(600)
        for nm in names:
            hit = await pg.evaluate("""(nm) => {
                const el = [...document.querySelectorAll('#parts *')].find(x => x.textContent.trim() === nm);
                if (el) { el.click(); return true; }
                return false;
            }""", nm)
            print(("clicked " if hit else "MISS ") + nm)
        await pg.wait_for_timeout(900)
        await pg.screenshot(path=out)
        await b.close()


if __name__ == "__main__":
    ns = [sys.argv[3]] if len(sys.argv) > 3 and sys.argv[3] != "-" else ["盖"]
    asyncio.run(main(sys.argv[1], sys.argv[2], ns))
    print("ok", sys.argv[2], ns)