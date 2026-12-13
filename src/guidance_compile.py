#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
guidance_compile.py — SP03 指导增量编译（v2.2）

由用户选择「A 落地提案」后实现。组合 M08 指导语料化 / M09 自指导推进 / guidance.json。

解决：用户给出新方向性指令时，不能只把原话存进聊天记录；
要自动编译成「原则 + 算子 + 落地资产候选 + status」的自指导输入。

验收（proposals.json SP03 acceptance）：
  新原则自动获得 operator 与 landed 字段（且 landed 指向真实文件）。
"""
from __future__ import annotations

import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 关键词 → 算子 / 原则骨架 / 落地候选。规则来自 guidance.json 已沉淀的 25 条。
RULES = [
    ("不要额外创作|复刻|1:1|取消所有|减法", "O5_减法",
     "原图没有的不加；新参考图=基准重置+减法；减法要可一键执行",
     ["docs/PHILOSOPHY.md#2", "src/build.py"]),
    ("统一|基准|尺寸|标注|数据", "O6_口径统一",
     "统一落到生成源；基准唯一且可指认；错了回退到分歧点",
     ["src/spec.py", "docs/PHILOSOPHY.md#1"]),
    ("元认知|深度思考|反思|不断迭代|不罢休", "O15_迭代义务",
     "未达标不宣告完成；卡住即突破；达标不空转；每轮改变状态",
     ["docs/PHILOSOPHY.md#7", "src/self_direct.py"]),
    ("html|汇报|让我选择|沟通|方案|成果", "O13_决策前置",
     "需决定时先出方案与成果，用自包含 HTML 汇报由用户点选；不空手要偏好",
     ["docs/PHILOSOPHY.md#M-D", "src/decision_html.py"]),
    ("傅里叶|数学工具|表示空间|科学工具", "O9_表示空间切换",
     "换表示空间比换输入来源更根本；数学工具提供可校验不变量与可组合算子",
     ["src/fourier.py", "tests/test_fourier.py"]),
    ("看看|审核|比对|瑕疵|归因", "O3_判据有效性",
     "无明确指令时先诊断归因；口头代价要量化审核；修对了对象才算优化",
     ["src/structure.py", "src/audit.py"]),
    ("重新画|根据你画的|再来用一遍|复用", "O8_输入来源切换",
     "输入来源是设计选择；跨案例复用检验通用性，专找被当成默认值的局部选择",
     ["src/redraw.py", "src/wireframe.py"]),
    ("红线|中间量|直接用", "O10_中间量复用",
     "拟合遇天花板时回头检查诊断阶段已拿到的素材；答案可能一直在手里",
     ["src/trace_lines.py", "docs/ITERATIONS.md"]),
    ("灵魂|技能|github|项目|agent", "O12_沉淀判据",
     "改进必须沉淀为代码结构或硬约束；心智层也要成为可校验资产",
     ["docs/AGENT_MIND.md", "skills.json"]),
    ("自证|独立|重测|确认", "O7_防自证",
     "拟合与验收不得同源；换独立参数重测，自评与实测分开记录",
     ["src/structure.py", "plugins/adaptive_judge.py"]),
    ("提案|落地|插件|突破", "O14_成果先行",
     "提案不等于能力；须按契约实现并通过独立 health_check 才算 landed",
     ["src/plugin_kit.py", "plugins/registry.json"]),
]

FALLBACK = ("O12_沉淀判据", "把方向抽象成原则并沉淀为可校验资产",
            ["docs/GUIDANCE.md", "guidance.json"])


def compile_cue(cue: str, item_id: str | None = None) -> dict:
    """一句用户指导 → 自指导条目候选（status=proposed，landed 已校验存在）。"""
    hit = next((r for r in RULES if re.search(r[0], cue)), None)
    op, principle, assets = (hit[1], hit[2], list(hit[3])) if hit else FALLBACK
    # 落地候选必须真实存在，否则降为 open 候选而不是伪造 landed
    real = [a for a in assets
            if os.path.exists(os.path.join(ROOT, a.split("#")[0].split(":")[0]))]
    return {"id": item_id or "AUTO", "cue": cue, "principle": principle,
            "operator": op, "landed": real,
            "status": "proposed" if real else "open",
            "note": "自动编译候选；landed 字段已做文件存在性校验，status 需人工或引擎确认"}


def append_to_guidance(cue: str, item_id: str, confirm: bool = True) -> dict:
    """编译并可选写回 guidance.json（幂等，按 id 去重）。"""
    p = os.path.join(ROOT, "guidance.json")
    with open(p, encoding="utf-8") as f:
        d = json.load(f)
    item = compile_cue(cue, item_id)
    if confirm:
        item["status"] = "landed"
        item.pop("note", None)
    d["items"] = [x for x in d["items"] if x["id"] != item_id]
    d["items"].append(item)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    return item


def health_check(root) -> dict:
    """独立案例：已知 cue 必须映射到正确算子，且 landed 候选真实存在。"""
    cases = [
        ("不要额外创作，1:1 复刻", "O5_减法"),
        ("统一三视图标注和数据", "O6_口径统一"),
        ("通过 html 汇报让我选择", "O13_决策前置"),
        ("调用元认知不断迭代直到满意", "O15_迭代义务"),
        ("数学工具用起来，傅里叶设计", "O9_表示空间切换"),
    ]
    out = []
    for cue, expect in cases:
        r = compile_cue(cue)
        ok = (r["operator"] == expect and bool(r["landed"])
              and all(os.path.exists(os.path.join(ROOT, a.split("#")[0].split(":")[0]))
                      for a in r["landed"]))
        out.append({"case": cue[:16], "expect": expect, "got": r["operator"],
                    "landed": r["landed"], "ok": ok})
    return {"ok": all(c["ok"] for c in out), "cases": out, "reason": ""}


def run(**kwargs):
    return compile_cue(kwargs["cue"], kwargs.get("item_id"))


if __name__ == "__main__":
    import sys
    print(json.dumps(compile_cue(sys.argv[1] if len(sys.argv) > 1
                                 else "不要额外创作"), ensure_ascii=False, indent=2))
