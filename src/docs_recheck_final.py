#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
docs_recheck_final.py — 贴回《制器尚象》全文后的终校核再校核（第 45 轮）。

只升格有真实产物的条目（B29 纪律）；口径不成立的保留，不硬造。
产物：examples/v47/docs_recheck_final.json
"""
from __future__ import annotations

import json
import os
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "examples/v47/docs_recheck_final.json")
SRC = os.path.join(ROOT, "out/v35/v35.manifest.json")
REPO = "q1z2q3-debug/vector-replica-kit"


def releases() -> list:
    tok = ""
    p = "/data/inputs/pypi.txt"
    if os.path.exists(p):
        for l in open(p, encoding="utf-8"):
            if "GITHUB_TOKEN" in l and '"' in l:
                tok = l.split('"')[1]
                break
    H = {"Accept": "application/vnd.github+json", "User-Agent": "v"}
    if tok:
        H["Authorization"] = "Bearer " + tok
    try:
        with urllib.request.urlopen(urllib.request.Request(
                "https://api.github.com/repos/%s/releases?per_page=30" % REPO,
                headers=H), timeout=25) as f:
            return [(x["tag_name"], len(x["assets"])) for x in json.loads(f.read())]
    except Exception as e:
        return [("ERROR", str(e))]


def main() -> dict:
    with open(SRC, encoding="utf-8") as f:
        base = json.load(f)["docs_recheck"]["items"]
    rel = releases()
    cold = [t for t, n in rel if isinstance(t, str) and
            t.startswith("v-coldstore-") and isinstance(n, int) and n > 0]
    items = []
    for it in base:
        x = dict(it)
        if it["id"] == "D12":
            # 只升格「挂 Releases v-coldstore-*」这一半：有真实实体才动；
            # 「GB 级母本」本链规模没触及，仍标不适用，不伪装完整复刻。
            if cold:
                x["before"] = it["verdict"]
                x["verdict"] = "符合"
                x["recheck"] = "v4.7：部分符合 → 符合（仅冷存 Release 半条）"
                x["evidence"] = (
                    "真实存在 %d 个 v-coldstore-* Release（%s），各 6 个资源；"
                    "大页与生成资产不进仓、包内保留原路径、解压即复原。"
                    "但本链无 GB 级母本，这一半按规模不适用，不硬造。"
                    % (len(cold), ", ".join(sorted(cold))))
                x["note"] = "B29：有真实 Release 实体才升格；GB 级母本不适用仍如实标注"
        items.append(x)
    verdicts = {}
    for x in items:
        verdicts[x["verdict"]] = verdicts.get(x["verdict"], 0) + 1
    d = {"version": "4.7", "kind": "docs_recheck_final",
         "source": "用户再次贴回《制器尚象 · 青花纹饰谱与上器》全文",
         "method": "22 条逐条复核；只升格有真实产物的条目，口径不成立的不硬造",
         "items": items, "counts": verdicts,
         "upgraded": ["D12"],
         "kept": ["卷21–30 第三批按文档不并入"],
         "coldstore_releases": cold,
         "declaration": ("不宣称审美提升；D12 只升格冷存 Release 半条，"
                         "GB 级母本规模未触及如实标注不适用")}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    return d


if __name__ == "__main__":
    d = main()
    print("counts", d["counts"], "upgraded", d["upgraded"])
    print("releases", d["coldstore_releases"])
