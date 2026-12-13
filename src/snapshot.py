#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
snapshot.py — v3.5「永久保存、永久使用」的工程化落地

用户要「永久保存沙箱永久使用」。如实口径：
**沙箱实例的生命周期由平台决定，我无法承诺某个沙箱永远在线**；
能永久保存、永久使用的是**项目状态本身**：
一份带 sha256 清单的自举快照，解压即复原全部源码、资产、文档、
裁决历史、工作流与指导语料，不依赖任何单个运行环境。

  make snapshot          → 生成 zip + SNAPSHOT.json（含逐文件 sha256）
  make restore ZIP=...   → 解压并逐项校验，输出恢复报告
  RESTORE.md             → 最短自举路径

沿用文档冷存口径：包内保留原路径，解压即复原；
「存疑被否的稿不销毁」→ 快照里保留。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXCLUDE_DIRS = {"__pycache__", ".git", ".pytest_cache", ".mypy_cache",
                # B99：冷存分片是快照自身切出来的派生分发产物，
                # 重出快照时若纳入会形成自引用膨胀（418M 分片再进包，
                # zip 一路涨到 800M+）。分发放 Release、不进自举快照。
                ".coldstore"}
EXCLUDE_SUFFIX = (".pyc", ".pyo", ".log", ".tmp", ".swp")
# 快照产物自身不进包（防止自引用）
EXCLUDE_FILES = {"SNAPSHOT.json"}


def _sha(p: str) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


SKIPPED_IO: list = []


def inventory() -> list:
    """B43：make all 与快照并发时，正在写入的中间文件会 OSError。
    跳过并**如实记录**到 SKIPPED_IO，不隐藏、不放宽 sha256 判据。"""
    out = []
    SKIPPED_IO.clear()
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
        for name in sorted(files):
            if name in EXCLUDE_FILES or name.endswith(EXCLUDE_SUFFIX):
                continue
            p = os.path.join(base, name)
            if not os.path.isfile(p):
                continue
            rel = os.path.relpath(p, ROOT)
            try:
                out.append({"path": rel, "size": os.path.getsize(p),
                            "sha256": _sha(p)})
            except OSError as e:
                SKIPPED_IO.append({"path": rel, "reason": str(e)})
    out.sort(key=lambda x: x["path"])
    return out


def state_summary() -> dict:
    def load(rel, default=None):
        p = os.path.join(ROOT, rel)
        if not os.path.exists(p):
            return default
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    g = load("guidance.json", {}) or {}
    q = load("pending_decision.json", {}) or {}
    # B34 状态摘要滞后：硬编码读 v35，v3.6 落地后仍报 kit_version 3.5 / 53 器型。
    # 改为按最新 manifest 优先、逐代回退。
    m, src = {}, None
    for rel in ("out/v47/v47.manifest.json", "examples/v47/v47.manifest.json",
                        "out/v46/v46.manifest.json", "examples/v46/v46.manifest.json",
                "out/v45/v45.manifest.json", "examples/v45/v45.manifest.json",
                "out/v44/v44.manifest.json", "examples/v44/v44.manifest.json",
                "out/v43/v43b.manifest.json", "examples/v43/v43b.manifest.json",
                "out/v43/v43a.manifest.json", "examples/v43/v43a.manifest.json",
                "out/v42/v42.manifest.json", "examples/v42/v42.manifest.json",
                "out/v41/v41.manifest.json", "out/v40/v40.manifest.json",
                "examples/v40/v40.manifest.json",
                "out/v39/v39.manifest.json", "out/v38/v38.manifest.json", "out/v37/v37.manifest.json", "out/v36/v36.manifest.json", "out/v35/v35.manifest.json",
                "out/v34/v34.manifest.json"):
        cand = load(rel, {}) or {}
        if cand.get("version"):
            m, src = cand, rel
            break
    # B98：终校核再校核后，旧回退链会把 docs_recheck_counts 读回
    # v3.4/3.5 的 18/4，docs_recheck_note 更是硬编码「v3.6 零待做」。
    # 优先读 v4.7 终校核台账（唯一口径），回退链仅作历史兼容。
    fin = load("examples/v47/docs_recheck_final.json", {}) or {}
    return {
        "guidance_version": g.get("version"),
        "guidance_count": len(g.get("items", [])),
        "decision_history": len(q.get("history", [])),
        "pending_status": q.get("status"),
        "kit_version": m.get("version"),
        "manifest_source": src,
        # B39：v3.7 manifest 不改器型、没有 registry 字段，
        # 单读最新 manifest 会报 null → 逐代回退取器型总数。
        "registry_total": (
            (((m.get("main_page") or {}).get("models"))
             or ((m.get("downstream") or {}).get("table_rows")))
            or next(
            ((((load(r, {}) or {}).get("registry") or {}).get("total"))
             for r in ("out/v47/v47.manifest.json",
                        "examples/v47/v47.manifest.json",
                        "out/v46/v46.manifest.json",
                       "examples/v46/v46.manifest.json",
                       "out/v45/v45.manifest.json",
                       "examples/v45/v45.manifest.json",
                       "out/v44/v44.manifest.json",
                       "examples/v44/v44.manifest.json",
                       "out/v43/v43b.manifest.json",
                       "examples/v43/v43b.manifest.json",
                       "out/v43/v43a.manifest.json",
                       "examples/v43/v43a.manifest.json",
                       "out/v42/v42.manifest.json",
                       "examples/v42/v42.manifest.json",
                       "out/v41/v41.manifest.json",
                       "out/v40/v40.manifest.json",
                       "examples/v40/v40.manifest.json",
                       "out/v39/v39.manifest.json",
                       "out/v38/v38.manifest.json",
                       "out/v37/v37.manifest.json",
                       "out/v36/v36.manifest.json",
                       "out/v35/v35.manifest.json",
                       "out/v34/v34.manifest.json")
             if (((load(r, {}) or {}).get("registry") or {}).get("total"))),
            None)),
        "docs_recheck_counts": (fin.get("counts")
                                or ((m.get("docs_recheck") or {}).get("counts"))
                                or ((load("out/v35/v35.manifest.json", {}) or {})
                                    .get("docs_recheck") or {}).get("counts")
                                or None),
        "docs_recheck_note": fin.get("declaration")
                             or "22 条口径终校核在 v3.5 完成，v3.6 未改口径（零待做）",
        "unit_tests_authoritative": (
            (load("out/unit_tests_authoritative.json", {}) or {}).get("passed")),
        "declaration": "内部自评与机器校核分开记录；"
                       "满意度是内部自评，Chamfer/接缝比/浏览器验收才是外部锚",
    }


def make_snapshot(out: str) -> dict:
    inv = inventory()
    meta = {
        "schema": 1, "kind": "self_bootstrapping_snapshot",
        "project": "vector-replica-kit",
        "note": "永久保存的是项目状态，不是某个沙箱实例；解压即复原",
        "file_count": len(inv),
        "total_bytes": sum(x["size"] for x in inv),
        "state": state_summary(),
        "restore": "python3 src/snapshot.py restore --zip <本包> --dest <目录>",
        "files": inv,
        "skipped_io": list(SKIPPED_IO),
        "skipped_note": "并发写入的中间文件跳过且如实登记，非交付物、不影响 sha256 判据",
    }
    # 清单同时落盘在项目内，便于 diff 与查阅
    with open(os.path.join(ROOT, "SNAPSHOT.json"), "w",
              encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED,
                         compresslevel=6) as z:
        for x in inv:
            z.write(os.path.join(ROOT, x["path"]), arcname=x["path"])
        z.writestr("SNAPSHOT.json", json.dumps(meta, ensure_ascii=False,
                                               indent=2))
    with open(out, "rb") as fh:
        digest = hashlib.sha256(fh.read()).hexdigest()
    return {"path": out, "bytes": os.path.getsize(out),
            "file_count": len(inv), "total_bytes": meta["total_bytes"],
            "state": meta["state"], "digest": digest}


def restore(zip_path: str, dest: str) -> dict:
    os.makedirs(dest, exist_ok=True)
    with zipfile.ZipFile(zip_path) as z:
        names = z.namelist()
        if "SNAPSHOT.json" not in names:
            raise ValueError("不是自举快照：缺少 SNAPSHOT.json")
        meta = json.loads(z.read("SNAPSHOT.json"))
        z.extractall(dest)
    mismatches, missing = [], []
    for x in meta["files"]:
        p = os.path.join(dest, x["path"])
        if not os.path.exists(p):
            missing.append(x["path"])
        elif _sha(p) != x["sha256"]:
            mismatches.append(x["path"])
    ok = not mismatches and not missing
    rep = {"ok": ok, "dest": dest, "expected": len(meta["files"]),
           "missing": missing, "mismatch": mismatches,
           "kind": meta["kind"], "state": meta.get("state"),
           "next": "cd %s && make all && make self-direct" % dest}
    with open(os.path.join(dest, "RESTORE_REPORT.json"), "w",
              encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=2)
    return rep


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("make")
    a.add_argument("--out", default="/data/workspace/vector-replica-kit_v35.zip")
    b = sub.add_parser("restore")
    b.add_argument("--zip", required=True)
    b.add_argument("--dest", default="/data/workspace/restored")
    c = sub.add_parser("check")
    c.add_argument("--zip", required=True)
    args = ap.parse_args()
    if args.cmd == "make":
        r = make_snapshot(args.out)
        print("snapshot %.2f MB | %d files | digest %s" %
              (r["bytes"] / 1048576, r["file_count"], r["digest"][:16]))
        print("state", json.dumps(r["state"], ensure_ascii=False))
    elif args.cmd == "restore":
        r = restore(args.zip, args.dest)
        print("restore", "passed" if r["ok"] else "FAILED",
              "expected", r["expected"], "missing", len(r["missing"]),
              "mismatch", len(r["mismatch"]))
        sys.exit(0 if r["ok"] else 1)
    else:
        with zipfile.ZipFile(args.zip) as z:
            meta = json.loads(z.read("SNAPSHOT.json"))
        print("snapshot kind", meta["kind"], "files", meta["file_count"],
              "state", json.dumps(meta.get("state"), ensure_ascii=False))


if __name__ == "__main__":
    main()
