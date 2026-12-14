#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""examples/bore/shot_page.py —— 用 Playwright + SwiftShader 给单文件页拍一张实拍图（无头校验用）。
用法：python3 examples/bore/shot_page.py <html> <out.png>
"""
import asyncio
import sys
from playwright.async_api import async_playwright


async def main(html, out):
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/local/bin/chromium",
                                    args=["--use-gl=angle", "--use-angle=swiftshader",
                                          "--enable-unsafe-swiftshader", "--no-sandbox"])
        pg = await b.new_page(viewport={"width": 1280, "height": 960})
        pg.on("pageerror", lambda e: print("[pageerror]", str(e)[:300]))
        await pg.goto("file://" + html)
        await pg.wait_for_timeout(3500)
        await pg.screenshot(path=out)
        await b.close()


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], sys.argv[2]))
    print("ok", sys.argv[2])
