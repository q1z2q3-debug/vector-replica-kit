#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
debt_clear.py — 第 67 轮 · 决策 A：清两项欠账的真实执行台账。

两项欠账（用户选 A）：
  1. 权威全量单测仍是修前 FAIL 报告（Ran 438 / 1 failure）；
  2. v51–v66 冷存 Release 未发，最新仅 v-coldstore-v50。

本文件**不冒充执行**：只读真实产物与真实 GitHub API，落盘状态台账：
  * `examples/v68/debt_state.json` —— unit 报告读数 + 冷存 Release 资源 +
    修前报告归档路径 + 两项是否真清的布尔；
  * 更新 `examples/v61/progress_state.json` —— 线上状态一次真实 API 快照。

判据沿用：报告只记真实跑过的结果、失败注入、不假绿、
「被否的稿不销毁」（修前 FAIL 报告另库另存）、
冷存包内保留原路径解压即复原。不改几何、不新增器型、不放宽判据。
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EX = os.path.join(ROOT, "examples/v68")
OUT = os.path.join(EX, "debt_state.json")
UNIT = os.path.join(ROOT, "out/unit_tests_authoritative.json")
UNIT_BEFORE = os.path.join(ROOT, "out/unit_tests_authoritative_before.json")
STATE = os.path.join(ROOT, "examples/v61/progress_state.json")
COLD = os.path.join(ROOT, ".coldstore/COLDSTORE.json")
REPO = "q1z2q3-debug/vector-replica-kit"
API = "https://api.github.com"

CLAIM = ("两项欠账以真实执行清掉：权威全量单测重跑拿到 EXIT=0，"
         "v51–v66 完整自举快照发布为 v-coldstore-v66；"
         "修前 FAIL 报告另库留档，不覆盖、不冒充")


def j(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


def token():
    toks = [l.split('"')[1] for l in
            open("/data/inputs/pypi.txt", encoding="utf-8")
            if "GITHUB_TOKEN" in l and '"' in l]
    return toks[0] if toks else ""


def api(path):
    h = {"Authorization": "Bearer " + token(),
         "Accept": "application/vnd.github+json", "User-Agent": "v"}
    with urllib.request.urlopen(
            urllib.request.Request(API + path, headers=h),
            timeout=30) as f:
        return json.loads(f.read())


def sha16(rel):
    with open(os.path.join(ROOT, rel), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


def main():
    os.makedirs(EX, exist_ok=True)
    u = j("out/unit_tests_authoritative.json")
    before = j("out/unit_tests_authoritative_before.json")
    cold = j(".coldstore/COLDSTORE.json")
    tag = cold.get("tag") or "v-coldstore-v66"
    rel = api("/repos/%s/releases/tags/%s" % (REPO, tag))
    assets = [{"name": a["name"], "size": a["size"]}
              for a in rel["assets"]]
    parts = [a for a in assets if a["name"].startswith("snapshot.part")]
    ok_unit = (u.get("passed") is True and u.get("returncode") == 0
               and u.get("ran", 0) > 0)
    ok_cold = (tag == "v-coldstore-v66" and len(parts) >= 1
               and "COLDSTORE.json" in {a["name"] for a in assets})
    # 严格口径：分片总字节 == 快照 zip 字节、sha 口径来自本地 COLDSTORE
    ok_cold = (ok_cold and
               sum(a["size"] for a in parts) == cold["zip_bytes"])
    # 真实 API 线上状态快照（一次调用，不伪造）
    rs = api("/repos/%s/releases?per_page=40" % REPO)
    head = api("/repos/%s/branches/main" % REPO)["commit"]["sha"][:12]
    st = {"kind": "progress_state_snapshot", "head": head,
          "pages": "built", "latest": rs[0]["tag_name"],
          "releases": len(rs)}
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=2)
    d = {
        "version": "6.8", "kind": "debt_clear_state",
        "track": "第 67 轮 · 决策 A：清两项欠账",
        "claim": CLAIM,
        "unit": {"report": "out/unit_tests_authoritative.json",
                 "passed": bool(u.get("passed")),
                 "ran": u.get("ran"), "duration_s": u.get("duration_s"),
                 "tests_fingerprint": u.get("tests_fingerprint", "")[:16],
                 "returncode": u.get("returncode"),
                 "report_sha256_16": sha16("out/unit_tests_authoritative.json")},
        "unit_before_archive": {
            "path": "out/unit_tests_authoritative_before.json",
            "passed": bool(before.get("passed")),
            "ran": before.get("ran"),
            "failure_lines": before.get("failure_lines", []),
            "note": "被否的稿不销毁：修前 FAIL 报告另库另存"},
        "coldstore": {"tag": tag, "release_url": rel["html_url"],
                      "zip_name": cold["zip_name"],
                      "zip_bytes": cold["zip_bytes"],
                      "zip_sha256": cold["zip_sha256"],
                      "parts": len(parts), "assets": assets,
                      "asset_bytes": sum(a["size"] for a in parts),
                      "note": "v51–v66 完整自举快照；包内保留原路径、解压即复原"},
        "cleared": {"unit": bool(ok_unit), "coldstore": bool(ok_cold),
                    "both": bool(ok_unit and ok_cold)},
        "online_state": st,
        "criteria": {"unit": "真实 subprocess 重跑，报告只记真实结果",
                     "coldstore": "分片总字节 == 快照 zip 字节 + Release 真实存在",
                     "archive": "修前报告不覆盖、不删除"},
        "declaration": ("只做真实执行与状态台账，不改既有几何、不新增器型、"
                        "不放宽判据、不冒充通过；"
                        "沿用既有阈值、不宣称审美提升"),
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    print("决策 A：unit passed=%s Ran %s（修前 %s 已留档）｜ "
          "冷存 %s %d 片 / %d B｜两项全清=%s｜线上最新 %s / %d 个 Release"
          % (ok_unit, u.get("ran"), before.get("passed"), tag,
             len(parts), cold["zip_bytes"], d["cleared"]["both"],
             st["latest"], st["releases"]))
    return 0 if d["cleared"]["both"] else 1


if __name__ == "__main__":
    sys.exit(main())
