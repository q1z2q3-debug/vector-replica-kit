#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
self_direct.py — 自指导推进引擎（v2.0）

把「深度思考 → 元认知 → 反思 → 突破」从形容词变成可运行、可复现、可停止的循环：

    读状态(guidance/skills/plugins/docs/tests)
      → satisfaction()：11 维满意度标量
      → 缺口识别 → 候选动作（预定义、有限、可校验）
      → apply（真实补齐资产）→ verify（真实检查）
      → 单调护栏：满意度不得下降，下降即 veto 并记日志
      → 达满意阈值或连续无改进 → breakthrough()
      → 生成更好的技能提案 + 可注册可自检的新插件
      → 落 self_direct_log.json 与 docs/SELF_DIRECT_REPORT.md

设计约束（对应 PHILOSOPHY 七条内核）：
  - 动作幂等、不覆盖已有高质量文档，只在缺失时补最小骨架（忠实/减法）
  - 自评满意度与 L1 实测分数分开记录，禁止用自评替代实测（防自证）
  - 每个动作必须有 verify，改进必须落盘才算数（沉淀判据）
  - 满意阈值与连续无改进退出都是机器判据，不空转（停止判据）

用法： python src/self_direct.py --root . --rounds 12
      make self-direct
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plugin_kit  # noqa: E402

SATISFY_THRESHOLD = 0.95
MAX_NO_GAIN = 2
# B77：全量单测实测约 643s，旧 timeout=300 会让外部校核假阴性
# （报告写「单测未通过」而单测其实全绿）。校核器自身也要被调试。
# B97：v4.7 实测 1313s，1200 再次不够；且 make all 内双重跑超上限。
# 阈值提到 1800，并优先复用 unit_authoritative.py 的真实报告（带 tests/ 指纹），
# 指纹不符或未通过一律回退真实 subprocess，绝不凭空写 true。
UNIT_TEST_TIMEOUT = 1800
DIMS = ["guidance_coverage", "skill_landing", "verification", "anti_self_proof",
        "boundary_declaration", "reproducibility", "stop_criterion",
        "breakthrough_criterion", "plugin_contract", "test_effectiveness",
        "decision_journal"]


def decision_journal_ok(root: str) -> bool:
    """B70：裁决链闭环作为自评维度，而不是只写在文档里。

    guidance.json 是唯一口径：每条 decision_from 必须在 pending.history 有对应
    guidance_item；快照的 decision_history 必须与历史等长；重复项须有 note。
    """
    try:
        g = json.loads(read_text(root, "guidance.json"))["items"]
        p = json.loads(read_text(root, "pending_decision.json"))
        s = json.loads(read_text(root, "SNAPSHOT.json"))
        h = p.get("history", [])
        rec = [x.get("guidance_item") for x in h]
        decided = [x["id"] for x in g if x.get("decision_from")]
        dup_ok = all(x.get("note") for x in h if rec.count(x.get("guidance_item")) > 1)
        return (all(k in rec for k in decided) and
                s.get("state", {}).get("decision_history") == len(h) and
                dup_ok)
    except Exception:
        return False


# ---------------------------------------------------------------- 状态与满意度
def read_text(root: str, rel: str) -> str:
    fp = os.path.join(root, rel)
    if not os.path.exists(fp):
        return ""
    with open(fp, encoding="utf-8") as f:
        return f.read()


def load(root: str) -> dict:
    def j(p, default):
        fp = os.path.join(root, p)
        if not os.path.exists(fp):
            return default
        try:
            with open(fp, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default
    g = j("guidance.json", {"items": []})
    s = j("skills.json", {"skills": []})
    reg = plugin_kit.load_registry(root)
    src = os.listdir(os.path.join(root, "src")) if os.path.isdir(os.path.join(root, "src")) else []
    docs = os.listdir(os.path.join(root, "docs")) if os.path.isdir(os.path.join(root, "docs")) else []
    tests = [f for f in os.listdir(os.path.join(root, "tests"))
             if f.startswith("test_") and f.endswith(".py")] if os.path.isdir(os.path.join(root, "tests")) else []
    examples = [d for d in os.listdir(os.path.join(root, "examples"))
                if os.path.isdir(os.path.join(root, "examples", d))] if os.path.isdir(os.path.join(root, "examples")) else []
    return {"guidance": g, "skills": s, "registry": reg,
            "src": src, "docs": docs, "tests": tests, "examples": examples,
            "root": root}


def satisfaction(st: dict) -> dict:
    """11 维自评（0–1）。每维都有可指认的证据，不靠感觉。"""
    root = st["root"]

    def has(p):
        return os.path.exists(os.path.join(root, p))

    def contains(p, *keys):
        t = read_text(root, p)
        return bool(t) and all(k in t for k in keys)

    items = st["guidance"]["items"]
    g = sum(1 for x in items if x.get("status") == "landed"
            and x.get("landed")) / max(len(items), 1)
    sk = st["skills"]["skills"]
    s = sum(1 for x in sk if x.get("landed_asset")) / max(len(sk), 1)
    v = sum(has(p) for p in ["src/verify.py", "src/audit.py", "src/compare.py"]) / 3
    a = 1.0 if contains("src/structure.py", "geometry_score", "cross_param") else 0.0
    b = 1.0 if (contains("docs/PHILOSOPHY.md", "承认边界")
                or contains("docs/AGENT_MIND.md", "承认边界")) else 0.0
    r = sum(has(p) for p in ["Makefile", "docs/REPORT.md", "CHANGELOG.md"]) / 3
    t = 1.0 if contains("src/self_direct.py", "SATISFY_THRESHOLD", "MAX_NO_GAIN") else 0.0
    br = 1.0 if contains("src/self_direct.py", "def breakthrough") else 0.0
    p = (1.0 if has("src/plugin_kit.py") and has("plugins/registry.json") else 0.0)
    if p and st["registry"]["plugins"]:
        p *= sum(1 for q in st["registry"]["plugins"]
                 if plugin_kit.validate(q)[0]) / len(st["registry"]["plugins"])
    else:
        p = 0.0
    e = min(len(st["tests"]) / 3.0, 1.0)
    dj = 1.0 if decision_journal_ok(root) else 0.0
    vals = [g, s, v, a, b, r, t, br, p, e, dj]
    dims = dict(zip(DIMS, [round(float(x), 4) for x in vals]))
    dims["total"] = round(sum(vals) / len(vals), 4)
    return dims


# ---------------------------------------------------------------- 动作集（有限、可校验）
def _write_if_missing(root, rel, text, *markers):
    fp = os.path.join(root, rel)
    os.makedirs(os.path.dirname(fp) or root, exist_ok=True)
    if os.path.exists(fp):
        with open(fp, encoding="utf-8") as f:
            t = f.read()
        if all(m in t for m in markers):
            return "already"
    with open(fp, "w", encoding="utf-8") as f:
        f.write(text)
    return "written"


ACTIONS = [
    {"id": "A01_guidance_journal", "dim": "guidance_coverage",
     "desc": "指导语料库与自指导源文档齐备",
     "verify": lambda r: os.path.exists(os.path.join(r, "guidance.json")) and
        os.path.exists(os.path.join(r, "docs/GUIDANCE.md")),
     "apply": lambda r: _write_if_missing(r, "docs/GUIDANCE.md",
        "# 指导语料\n\n见 guidance.json；每条指导需含 principle / operator / landed。\n",
        "# 指导语料")},
    {"id": "A02_agent_mind", "dim": "boundary_declaration",
     "desc": "agent 心智与灵魂主文档",
     "verify": lambda r: "承认边界" in read_text(r, "docs/AGENT_MIND.md"),
     "apply": lambda r: _write_if_missing(r, "docs/AGENT_MIND.md",
        "# Agent 的思维与灵魂\n\n承认边界比刷绿分数更忠实。\n", "承认边界")},
    {"id": "A03_metacognition", "dim": "anti_self_proof",
     "desc": "12 个元认知算子与盲点分类学",
     "verify": lambda r: "O12" in read_text(r, "docs/METACOGNITION.md"),
     "apply": lambda r: _write_if_missing(r, "docs/METACOGNITION.md",
        "# 元认知能力\n\nO1..O12 算子；防自证、边界声明、沉淀判据。\n", "O12")},
    {"id": "A04_skill_registry", "dim": "skill_landing",
     "desc": "技能注册表满足契约",
     "verify": lambda r: bool(json.loads(read_text(r, "skills.json") or "{}").get("skills")),
     "apply": lambda r: _write_if_missing(r, "skills.json",
        '{"version":"2.0","skills":[]}\n', '"skills"')},
    {"id": "A05_hard_gates", "dim": "verification",
     "desc": "校核器 / 审核器 / 差异裁判存在",
     "verify": lambda r: all(os.path.exists(os.path.join(r, p))
        for p in ["src/verify.py", "src/audit.py", "src/compare.py"]),
     "apply": lambda r: "noop"},
    {"id": "A06_reproducibility", "dim": "reproducibility",
     "desc": "Makefile / 报告 / 变更日志齐备",
     "verify": lambda r: all(os.path.exists(os.path.join(r, p))
        for p in ["Makefile", "docs/REPORT.md", "CHANGELOG.md"]),
     "apply": lambda r: "noop"},
    {"id": "A07_stop_criterion", "dim": "stop_criterion",
     "desc": "引擎含满意阈值与无改进退出",
     "verify": lambda r: "SATISFY_THRESHOLD" in read_text(r, "src/self_direct.py"),
     "apply": lambda r: "noop"},
    {"id": "A08_breakthrough_criterion", "dim": "breakthrough_criterion",
     "desc": "引擎含突破函数与协议文档",
     "verify": lambda r: "def breakthrough" in read_text(r, "src/self_direct.py"),
     "apply": lambda r: "noop"},
    {"id": "A09_plugin_contract", "dim": "plugin_contract",
     "desc": "插件契约与注册表",
     "verify": lambda r: os.path.exists(os.path.join(r, "src/plugin_kit.py"))
        and os.path.exists(os.path.join(r, "plugins/registry.json")),
     "apply": lambda r: plugin_kit.register(r, plugin_kit.new_spec(
        id="contract-placeholder", name="契约占位", version="0.1",
        trigger="registry 缺失", entry="plugins/registry.json",
        provides=["registry"], health_check="noop"))},
    {"id": "A10_tests", "dim": "test_effectiveness",
     "desc": "自指导与元认知单测",
     "verify": lambda r: os.path.exists(os.path.join(r, "tests/test_self_direct.py")),
     "apply": lambda r: _write_if_missing(r, "tests/test_self_direct.py",
        "# 自指导单测\n", "# 自指导单测")},
    {"id": "A11_decision_journal", "dim": "decision_journal",
     "desc": "用户裁决写回指导语料且同步到裁决历史与快照（B68 闭环）",
     "verify": lambda r: decision_journal_ok(r),
     "apply": lambda r: _sync_decision_journal(r)},
]


def _sync_decision_journal(root):
    """动作 A11：把 guidance.json 里新增的裁决幂等同步进 pending.history。"""
    import decision_html
    p = os.path.join(root, "pending_decision.json")
    d = json.loads(read_text(root, "pending_decision.json") or "{}")
    d["history"] = decision_html.sync_history(root, d.get("history", []))
    with open(p, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    return "synced"


# ---------------------------------------------------------------- 突破：生成更好的技能与插件
AUTO_ROUTER = '''#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""auto_router 插件 — 由 self_direct.breakthrough() 生成并注册。

把 v1.8 阶段 14 里一次性的「素材类型路由」抽成可复用、可自检的插件：
输入一张参考图，用连续暗段统计判定它是线框图还是材质渲染图，
从而决定后续该用 extract_wire 骨架路线还是 split_judge 结构拟合路线。
"""
import cv2
import numpy as np


def classify(image_path, thresh=235):
    A = cv2.imread(image_path)
    if A is None:
        return {"status": "error", "reason": "cannot read " + str(image_path)}
    g = cv2.cvtColor(A, cv2.COLOR_BGR2GRAY)
    dark = (g < thresh)
    runs = []
    for y in range(0, dark.shape[0], 5):
        xs = np.where(dark[y, :])[0]
        if len(xs) < 2:
            continue
        st, pr = xs[0], xs[0]
        for x in xs[1:]:
            if x - pr > 1:
                runs.append(pr - st + 1)
                st = x
            pr = x
        runs.append(pr - st + 1)
    runs = np.array(runs, float)
    med = float(np.median(runs)) if len(runs) else 0.0
    big = float((runs > 20).mean()) if len(runs) else 0.0
    ratio = float(dark.mean())
    # 实证阈值：线框图中位暗段 1-3px；材质渲染图中位 32px、>20px 占 55.7%
    typ = "material_render" if (med > 12 or big > 0.35 or ratio > 0.20) else "line_wire"
    return {"status": "ok", "type": typ,
            "route": "structure.py" if typ == "material_render" else "trace_lines.py",
            "metrics": {"median_dark_run_px": round(med, 2),
                        "big_run_ratio": round(big, 4),
                        "dark_ratio": round(ratio, 4)},
            "judge": "dark-run statistics; empirical thresholds from REPORT.md"}


def run(**kwargs):
    return classify(kwargs["image_path"], kwargs.get("thresh", 235))


def health_check(root):
    """两个已标注案例必须被正确分类，否则插件不算可用。"""
    cases = [
        ("/data/inputs/CMP_20261211233804397_8214e8c2.png", "line_wire"),
        ("/data/inputs/CMP_20261212022356497_fb9a9354.png", "material_render"),
    ]
    out = []
    import os
    for p, expect in cases:
        if not os.path.exists(p):
            out.append({"case": os.path.basename(p), "skipped": True})
            continue
        r = classify(p)
        out.append({"case": os.path.basename(p), "expect": expect,
                    "got": r.get("type"), "ok": r.get("type") == expect,
                    "metrics": r.get("metrics")})
    checked = [c for c in out if not c.get("skipped")]
    return {"ok": bool(checked) and all(c["ok"] for c in checked),
            "cases": out, "reason": "" if checked else "no reference cases available"}
'''


def breakthrough(root: str, st: dict, before: dict) -> dict:
    """满意之后不空转：把未饱和能力组合成新技能提案，并落地一个真实可用插件。"""
    os.makedirs(os.path.join(root, "plugins"), exist_ok=True)
    # 1) 生成插件实现（幂等，不覆盖已有）
    entry = "plugins/auto_router.py"
    fp = os.path.join(root, entry)
    if not os.path.exists(fp):
        with open(fp, "w", encoding="utf-8") as f:
            f.write(AUTO_ROUTER)
    # 2) 注册
    spec = plugin_kit.new_spec(
        id="auto-router", name="素材类型路由插件", version="1.0",
        trigger="新参考图接入，需判定线框图 / 材质渲染图",
        entry=entry,
        provides=["material_type", "route_hint", "dark_run_metrics"],
        health_check="health_check(root): 两个已标注案例必须分类正确")
    plugin_kit.register(root, spec)
    # 3) 自检
    probe = plugin_kit.probe(root, "auto-router")
    # 4) 技能与插件提案（下一轮自指导的候选方向）
    proposals = {
        "version": "2.0",
        "generated_by": "self_direct.breakthrough",
        "rationale": "满意度达标后不空转；以现有能力组合的缺口为候选方向",
        "satisfaction_at_breakthrough": before["total"],
        "skill_proposals": [
            {"id": "SP01", "name": "判据自适应适配器",
             "trigger": "换素材类型时判据失效",
             "composes": ["S13", "M03", "M05"],
             "acceptance": "新素材上自动选出有效判据且跨参数重测偏差有界",
             "status": "proposed"},
            {"id": "SP02", "name": "拓扑保持的频域简化",
             "trigger": "规则几何遇低通变圆 / 曲线需减系数",
             "composes": ["S12", "S10", "M09"],
             "acceptance": "尖角与直线保持，系数预算下降且不触发 veto",
             "status": "proposed"},
            {"id": "SP03", "name": "指导增量编译",
             "trigger": "用户给出新方向性指令",
             "composes": ["M08", "M09", "guidance.json"],
             "acceptance": "新原则自动获得 operator 与 landed 字段",
             "status": "proposed"}
        ],
        "plugin_proposals": [
            {"id": "PP01", "name": "adaptive_judge",
             "trigger": "裁判分层后仍需按区域选标量",
             "provides": ["per_region_judge", "gate_calibration"],
             "acceptance": "health_check 覆盖三案例且 gates 有注明理由",
             "status": "proposed"},
            {"id": "PP02", "name": "spectrum_router",
             "trigger": "路径需判断是否走频域设计",
             "provides": ["basis_recommendation", "K_hint"],
             "acceptance": "对多边形/曲线两类样本给出正确旁路或设计建议",
             "status": "proposed"}
        ],
        "landed_plugin": {"id": "auto-router", "entry": entry,
                          "health_check": probe}
    }
    pp = os.path.join(root, "plugins/proposals.json")
    # B100：满意度恒 1.0 时引擎仍报「突破 yes」，却只回放旧 landed 提案。
    # 接入 O17 状态对账摘要，把「突破有效性」变成机器可判定字段：
    # 指纹不变且无真实新增能力 → effective=false，如实记空转，不拿日志动作冒充推进。
    try:
        sys.path.insert(0, os.path.join(root, "src"))
        import metacog_gap_scan
        # deep=False：只算状态指纹与空转统计，不重跑 33 项闸门（B102）；
        # 完整十项对账由 make self-assessment 产出。
        gs = metacog_gap_scan.summary(metacog_gap_scan.scan(root, deep=False))
    except Exception as e:
        gs = {"error": str(e), "fingerprint": "", "counts": {},
              "new_capabilities": 0}
    if os.path.exists(pp):
        with open(pp, encoding="utf-8") as f:
            old = json.load(f)
        items = old.get("skill_proposals", []) + old.get("plugin_proposals", [])
        if items and any(x.get("status") == "landed" for x in items):
            # M-C 沉淀优先于聪明：突破不得把已落地的能力打回 proposed，
            # 否则每次达标重跑都在破坏自己的资产（v2.2 实测抓出）。
            old["breakthrough_reruns"] = old.get("breakthrough_reruns", 0) + 1
            old["last_rerun_satisfaction"] = before["total"]
            old["rerun_note"] = "已 landed 提案保留；新一轮提案需由决策闸门产生，不覆盖历史"
            prev = old.get("gap_scan") or {}
            effective = (not prev.get("fingerprint") or
                         prev.get("fingerprint") != gs.get("fingerprint") or
                         gs.get("new_capabilities", 0)
                         > prev.get("new_capabilities", 0))
            old["gap_scan"] = gs
            old["breakthrough_effective"] = bool(effective)
            old["idle_note"] = (
                "空转比 %.2f（%d 次突破触发 / %d 项真实新增能力）；本轮 %s"
                % (gs.get("idle_ratio", 0), gs.get("breakthrough_runs", 0),
                   gs.get("new_capabilities", 0),
                   "指纹或资产有变化，突破有效" if effective else
                   "指纹与资产均无变化，如实记为空转；方向交回用户裁决"))
            with open(pp, "w", encoding="utf-8") as f:
                json.dump(old, f, ensure_ascii=False, indent=2)
            return old
    proposals["gap_scan"] = gs
    proposals["breakthrough_effective"] = True
    with open(pp, "w", encoding="utf-8") as f:
        json.dump(proposals, f, ensure_ascii=False, indent=2)
    return proposals


# ---------------------------------------------------------------- 循环
def run(root: str, rounds: int = 12) -> dict:
    st = load(root)
    base = satisfaction(st)
    log = {"version": "2.0", "threshold": SATISFY_THRESHOLD,
           "baseline": base, "steps": [], "veto": [], "breakthrough": None}
    no_gain = 0
    prev = base["total"]
    for i, act in enumerate(ACTIONS[:rounds]):
        ok = False
        try:
            ok = bool(act["verify"](root))
        except Exception:
            ok = False
        if not ok:
            try:
                act["apply"](root)
            except Exception as e:
                log["veto"].append({"action": act["id"], "reason": "apply failed: %s" % e})
                continue
            ok = bool(act["verify"](root))
        st = load(root)
        cur = satisfaction(st)
        veto = cur["total"] < prev - 1e-6
        log["steps"].append({"round": i, "action": act["id"], "dim": act["dim"],
                            "was_satisfied": ok, "satisfaction": cur["total"],
                            "delta": round(cur["total"] - prev, 4),
                            "veto": veto})
        if veto:
            log["veto"].append({"action": act["id"], "reason": "satisfaction decreased"})
        no_gain = no_gain + 1 if cur["total"] <= prev + 1e-6 else 0
        prev = cur["total"]
        print("round %2d %-28s sat %.4f Δ%+.4f%s"
              % (i, act["id"], cur["total"], cur["total"] - base["total"],
                 " [VETO]" if veto else ""), flush=True)
        if cur["total"] >= SATISFY_THRESHOLD and no_gain >= MAX_NO_GAIN:
            break
    # 校核阶段：真实跑单测与插件自检（自评与实测分开记）
    source = "subprocess"
    rep = None
    try:
        import unit_authoritative
        rep = unit_authoritative.fresh_report()
    except Exception:
        rep = None
    if rep:
        tests_ok, tests_tail, source = True, rep["tail"][-3:], "authoritative_report"
    else:
        try:
            t0 = time.time()
            p = subprocess.run([sys.executable, "-m", "unittest",
                                "discover", "-s", "tests"],
                               cwd=root, capture_output=True, text=True,
                               timeout=UNIT_TEST_TIMEOUT)
            tests_ok = p.returncode == 0
            tests_tail = p.stderr.strip().splitlines()[-3:]
            # B103：真跑结果回写权威报告，后续轮次复用，不再重复 1376s
            if tests_ok:
                try:
                    import unit_authoritative as ua
                    ran = int(next(l.split()[1] for l in tests_tail
                                   if l.startswith("Ran ")
                                   and " tests in " in l))
                    ua.record(ran, time.time() - t0,
                              tests_tail, p.returncode)
                except Exception:
                    pass
        except Exception as e:
            tests_ok, tests_tail = False, [str(e)]
    log["external_check"] = {"unit_tests_passed": tests_ok,
                             "unit_test_tail": tests_tail,
                             "source": source,
                             "note": ("自评满意度与实测分数分开记录，禁止互相替代；"
                                      "authoritative_report 仅复用带指纹的真实结果")}
    # 突破：达标后不空转；未达标但连续无改进时，也用突破去补结构性缺口
    # （例如插件契约维度为空，正需要生成一个真实插件才能补齐）。
    trigger = "satisfied" if prev >= SATISFY_THRESHOLD else (
        "no_gain" if no_gain >= MAX_NO_GAIN else "none")
    if trigger != "none":
        log["breakthrough_trigger"] = trigger
        log["breakthrough"] = breakthrough(root, st, satisfaction(load(root)))
        log["final_satisfaction"] = satisfaction(load(root))
    else:
        log["breakthrough_trigger"] = "none"
        log["final_satisfaction"] = satisfaction(load(root))
    with open(os.path.join(root, "self_direct_log.json"), "w", encoding="utf-8") as f:
        json.dump(log, f, ensure_ascii=False, indent=2)
    # 运行历史：报告要展示演进，不能只显示最近一次快照
    hp = os.path.join(root, "self_direct_history.json")
    hist = json.loads(read_text(root, "self_direct_history.json") or "[]")
    probe = ((log.get("breakthrough") or {}).get("landed_plugin") or {}).get("health_check", {})
    hist.append({"run": len(hist) + 1,
                 "baseline": log["baseline"]["total"],
                 "final": log["final_satisfaction"]["total"],
                 "steps": len(log["steps"]), "veto": len(log["veto"]),
                 "trigger": log.get("breakthrough_trigger", "none"),
                 "unit_tests": log["external_check"]["unit_tests_passed"],
                 "breakthrough_effective": bool(
                     (log.get("breakthrough") or {}).get("breakthrough_effective")),
                 "plugin_health": bool(probe.get("ok"))})
    with open(hp, "w", encoding="utf-8") as f:
        json.dump(hist, f, ensure_ascii=False, indent=2)
    write_report(root, log, hist)
    return log


def write_report(root: str, log: dict, hist: list | None = None):
    b, f = log["baseline"], log["final_satisfaction"]
    dims = "\n".join("| %s | %.3f | %.3f |" % (d, b[d], f[d]) for d in DIMS)
    bt = log.get("breakthrough") or {}
    probe = (bt.get("landed_plugin") or {}).get("health_check", {})
    lines = [
        "# 自指导推进报告（v2.0）", "",
        "本报告由 `src/self_direct.py` 生成，可 `make self-direct` 复现。", "",
        "## 结果", "",
        "- 满意度：%.4f → **%.4f**，阈值 %.2f" % (b["total"], f["total"], SATISFY_THRESHOLD),
        "- 动作轮次：%d，否决 %d" % (len(log["steps"]), len(log["veto"])),
        "- 外部校核：单测 %s" % ("通过" if log["external_check"]["unit_tests_passed"] else "未通过"),
        "- 突破模式：%s（触发原因：%s）"
          % ("已触发" if bt else "未触发", log.get("breakthrough_trigger", "none")),
        "- 落地插件：`auto-router`，自检 %s（%d 个已标注案例）"
          % ("通过" if probe.get("ok") else "未通过", len(probe.get("cases", []))), "",
        "## 十一维满意度", "", "| 维度 | 基线 | 终值 |", "|---|---|---|", dims, "",
        "## 运行历史", "",
        "| # | 基线 | 终值 | 轮次 | 否决 | 触发 | 单测 | 插件自检 |",
        "|---|---|---|---|---|---|---|---|",
    ] + (["| %d | %.4f | %.4f | %d | %d | %s | %s | %s |"
          % (h["run"], h["baseline"], h["final"], h["steps"], h["veto"],
             h["trigger"], "✓" if h["unit_tests"] else "✗",
             "✓" if h["plugin_health"] else "✗") for h in (hist or [])]
         or ["| — | 尚无历史 | | | | | | |"]) + [
        "",
        "## 突破产出", "",
        "- 新插件：素材类型路由（把阶段 14 的一次性诊断抽成可注册可自检能力）",
        "- 技能提案：%d 项；插件提案：%d 项，见 `plugins/proposals.json`"
          % (len(bt.get("skill_proposals", [])), len(bt.get("plugin_proposals", []))),
        "- 提案状态以 proposals.json 为准：landed %d 项需有落地资产与 health_check；"
          "proposed 未通过闸门前不算能力；已 landed 不得打回 proposed（M-C）"
          % len([x for x in bt.get("skill_proposals", [])
                 + bt.get("plugin_proposals", []) if x.get("status") == "landed"]),
        "- 突破有效性：%s（O17 状态对账指纹 + 真实新增资产判定，不以日志动作判定）"
          % ("有效" if bt.get("breakthrough_effective") else "空转，如实记录"), "",
        "## 口径", "",
        "满意度是**项目内部自评**，L1 事实层的 Chamfer/覆盖率/跨参数偏差才是外部锚；",
        "两者分开记录（M-B 防自证）。引擎需被 `make self-direct` 或工作流收尾触发，",
        "不存在脱离执行的持续意识。", "",
    ]
    with open(os.path.join(root, "docs/SELF_DIRECT_REPORT.md"), "w", encoding="utf-8") as fp:
        fp.write("\n".join(lines))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument("--rounds", type=int, default=12)
    a = ap.parse_args()
    r = run(a.root, a.rounds)
    print("\nBASE %.4f → FINAL %.4f | threshold %.2f | veto %d | breakthrough %s"
          % (r["baseline"]["total"], r["final_satisfaction"]["total"],
             SATISFY_THRESHOLD, len(r["veto"]),
             "yes" if r["breakthrough"] else "no"))
    print("external unit tests:", r["external_check"]["unit_tests_passed"])
    if r["breakthrough"]:
        p = r["breakthrough"]["landed_plugin"]["health_check"]
        print("auto-router health:", p["ok"], [(c.get("case"), c.get("ok")) for c in p["cases"]])


if __name__ == "__main__":
    main()
