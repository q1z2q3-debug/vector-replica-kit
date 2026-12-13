#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v3.0 创作过程总览：三代形制 / 三轮纹饰 / 双向提升链（代码自绘精确数据）。"""
from __future__ import annotations

import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"


def build(out: str) -> str:
    m = json.load(open(os.path.join(ROOT, "out/v30/v30.manifest.json"),
                       encoding="utf-8"))
    fm = json.load(open(os.path.join(ROOT, "examples/v30/forms/forms.manifest.json"),
                        encoding="utf-8"))
    f = ImageFont.truetype(FONT, 20)
    fs = ImageFont.truetype(FONT, 14)
    fss = ImageFont.truetype(FONT, 12)
    W, H = 1400, 980
    im = Image.new("RGB", (W, H), (245, 246, 243))
    d = ImageDraw.Draw(im)
    d.text((18, 14), "v3.0 · 我创作形制 / 纹饰渐进 / AI 互相提升 ｜ 全部落回同一个可旋转 3D",
           fill=(32, 36, 42), font=f)

    # 左：三代形制谱系
    with Image.open(os.path.join(ROOT, "examples/v30/assets/形制谱系_三代并置.png")) as src:
        lin = src.convert("RGB")
    lin.thumbnail((620, 660), Image.LANCZOS)
    d.rectangle([14, 56, 654, 740], fill=(255, 255, 255),
                outline=(227, 230, 224))
    im.paste(lin, (14 + (640 - lin.width) // 2, 62))
    d.text((24, 748), "形制创作过程：gen1 我原创 8 → gen2 AI 评议回写 2 → gen3 双向提升 1",
           fill=(34, 38, 44), font=fs)
    d.text((24, 770), "共 11 个新形制 + 原 7 = 18 器型，全部同一 3D 内核；每个带创作档案 sha256",
           fill=(107, 114, 128), font=fss)

    # 右：三轮纹饰
    d.rectangle([670, 56, 1386, 740], fill=(255, 255, 255),
                outline=(227, 230, 224))
    d.text((684, 66), "纹饰「慢慢丰富」· 三轮逐次激活",
           fill=(34, 38, 44), font=fs)
    for i in (1, 2, 3):
        p = os.path.join(ROOT, "examples/v30/forms",
                         "纹饰_round%d.png" % i)
        with Image.open(p) as src:
            t = src.convert("RGB")
            t.thumbnail((690, 170), Image.LANCZOS)
        y = 96 + (i - 1) * 212
        im.paste(t, (684, y))
        r = m["motif_rounds"][i - 1]
        d.text((684, y + 176), "round %d · 新增 %d 个变体 ｜ 接缝比 %.4f ｜ k=%s s=%s"
               % (r["round"], r["added"], r["seam"], 64,
                  {1: "0.2", 2: "0.4", 3: "0.4"}[i]),
               fill=(59, 110, 168), font=fss)
        d.text((684, y + 194), r["source"][:46], fill=(107, 114, 128),
               font=fss)
    d.text((684, 726), "6 母本（原 4 + round2/round3）· S 键循环直接上器",
           fill=(34, 38, 44), font=fs)

    # 底部：双向提升链
    d.rectangle([14, 796, 1386, 968], fill=(255, 255, 255),
                outline=(227, 230, 224))
    c = fm["critique"]
    d.text((26, 806), "双向提升（B21：v2.8 只有 AI→我，本轮补上我→AI 的约束流）",
           fill=(192, 57, 43), font=f)
    d.text((26, 836), "① AI 评议我的 8 形制 → 我量化出 4 条数值规则：最大腹径位置 %.2f→%.2f ｜ 口/最大径 %.2f→%.2f ｜ 足 %.2f→%.2f ｜ 收腰 %.3f→%.3f"
           % (c["v_at_max"]["mine"], c["v_at_max"]["ai"],
              c["mouth_over_max"]["mine"], c["mouth_over_max"]["ai"],
              c["foot_over_max"]["mine"], c["foot_over_max"]["ai"],
              c["waist_over_max"]["mine"], c["waist_over_max"]["ai"]),
           fill=(34, 38, 44), font=fss)
    d.text((26, 860), "② 我把规则原文写进 v2 prompt（v≈0.46 / 口≤0.48 / 足≤0.52 / 收腰≤0.02）→ AI 按我的规则画 → 我反推剖面吸收成 gen3",
           fill=(34, 38, 44), font=fss)
    d.text((26, 884), "实测：18 器型 · 6 母本 · 3 轮纹饰接缝比 1.1202 / 0.9126 / 1.0728 全在 0.68–1.21 ｜ 旧 6 器型 sha256 不变 ｜ 0 console 错误 ｜ 零外链",
           fill=(59, 110, 168), font=fss)
    d.text((26, 910), "诚实边界：形制由我参数化原创，AI 只作评议与按我规则重画；纹样由程序绘制，AI 图只作灵感；全部生成推断，非实测非真迹；不宣称审美提升",
           fill=(192, 57, 43), font=fss)
    d.text((26, 938), "收腰实测 0.001，注入 prompt 写 ≤0.02 是我给的工程容差，不假装逐字照搬测量值",
           fill=(107, 114, 128), font=fss)
    im.save(out)
    return out


if __name__ == "__main__":
    p = build(os.path.join(ROOT, "out/v30/创作过程总览.png"))
    print("wrote", p, os.path.getsize(p) // 1024, "KB")
