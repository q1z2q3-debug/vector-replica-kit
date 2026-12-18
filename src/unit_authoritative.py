#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
unit_authoritative.py — 单次权威全量单测 + 可复用报告（B97）。

背景：make all 里 self_direct 与 make test 各跑一次全量单测，
实测单次 1313s，双重跑超出单次执行上限；self_direct 内
UNIT_TEST_TIMEOUT=1200 也小于实测耗时，造成"单测其实全绿却记未通过"的
假阴性（B77 同族，状态增长导致阈值再次不够）。

做法：全量单测只跑一次，把**真实结果**落成带 tests/ 指纹的报告；
后续 self-direct 与 make test 复用同一份报告，仍标注来源、不冒充新跑。
指纹不匹配或报告未通过时一律回退到真实 subprocess（timeout=1800）。

用法：
    python3 src/unit_authoritative.py            # 真跑并写报告
    python3 src/unit_authoritative.py --reuse   # 报告新鲜且通过则复用
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORT = os.path.join(ROOT, "out", "unit_tests_authoritative.json")
# B174：权威全量单测与 447MB 快照并发时 IO 争用，实测 1800s 被
# subprocess.TimeoutExpired 打断（单测本身无失败痕迹）。提高到 3000s，
# 且收尾链不再与其它重活并发；报告仍只记真实跑过的结果。
TIMEOUT = 3000


def fingerprint() -> str:
    h = hashlib.sha256()
    d = os.path.join(ROOT, "tests")
    for name in sorted(os.listdir(d)):
        if not name.endswith(".py"):
            continue
        with open(os.path.join(d, name), "rb") as f:
            h.update(name.encode())
            h.update(f.read())
    return h.hexdigest()


def fresh_report() -> dict | None:
    if not os.path.exists(REPORT):
        return None
    try:
        with open(REPORT, encoding="utf-8") as f:
            r = json.load(f)
    except Exception:
        return None
    if (r.get("passed") is True and
            r.get("tests_fingerprint") == fingerprint() and
            r.get("ran", 0) > 0):
        return r
    return None


def run() -> dict:
    t0 = time.time()
    p = subprocess.run([sys.executable, "-m", "unittest", "discover",
                        "-s", "tests"], cwd=ROOT,
                       capture_output=True, text=True, timeout=TIMEOUT)
    tail = (p.stderr or "").strip().splitlines()
    ran = 0
    for line in tail:
        if line.startswith("Ran ") and " tests in " in line:
            try:
                ran = int(line.split()[1])
            except ValueError:
                pass
    ok = p.returncode == 0 and any(l.strip() == "OK" for l in tail)
    r = {"kind": "unit_tests_authoritative", "passed": ok, "ran": ran,
         "duration_s": round(time.time() - t0, 3),
         "tests_fingerprint": fingerprint(),
         "returncode": p.returncode, "tail": tail[-4:],
         "failure_lines": [l for l in tail if l.startswith(("FAIL:", "ERROR:"))],
         "note": "自评满意度与实测分数分开记录；报告只记录真实跑过的结果"}
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    return r


def record(ran: int, duration_s: float, tail: list,
           returncode: int = 0) -> dict:
    """B103：外部校核（self_direct 回退真跑）的结果回写成权威报告，
    避免 tests/ 一变、报告就永远失配，每轮自指导都重跑 1376s 全量单测。
    只接受真实 subprocess 的结果，不凭空构造 passed=True。"""
    ok = returncode == 0 and any(l.strip() == "OK" for l in tail)
    r = {"kind": "unit_tests_authoritative", "passed": ok, "ran": ran,
         "duration_s": round(duration_s, 3),
         "tests_fingerprint": fingerprint(), "returncode": returncode,
         "tail": list(tail)[-4:],
         "failure_lines": [l for l in tail if l.startswith(("FAIL:", "ERROR:"))],
         "source": "self_direct_external_check",
         "note": "自评满意度与实测分数分开记录；报告只记录真实跑过的结果"}
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)
    with open(REPORT, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    return r


def main() -> int:
    reuse = "--reuse" in sys.argv
    if reuse:
        r = fresh_report()
        if r:
            print("复用权威单测报告（指纹一致、真实跑过）：Ran %d tests, OK, %.1fs"
                  % (r["ran"], r["duration_s"]))
            print(json.dumps(r, ensure_ascii=False, indent=2))
            return 0
        print("无新鲜报告，回退真实全量单测", flush=True)
    r = run()
    print(json.dumps(r, ensure_ascii=False, indent=2))
    print("权威单测：%s（Ran %d tests in %.1fs）"
          % ("OK" if r["passed"] else "FAILED", r["ran"], r["duration_s"]))
    return 0 if r["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
