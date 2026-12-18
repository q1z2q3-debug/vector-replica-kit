#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
coldstore_release.py — 大页冷存：分片发布到 GitHub Release / 取回合并

沿用《制器尚象》口径：GB 级母本与大页不进仓，挂 Releases
`v-coldstore-*`；包内保留原路径，解压即复原。
GitHub 单资源建议 ≤100 MB，故把完整自举快照切成 ≤90 MB 分片。

    python3 tools/coldstore_release.py split --zip <完整快照> --size 90
    python3 tools/coldstore_release.py publish --tag v-coldstore-v39
    python3 tools/coldstore_release.py fetch --tag v-coldstore-v39 --out <zip>

凭证只读 GITHUB_TOKEN，不落盘、不打印。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, ".coldstore")
REPO = os.environ.get("GITHUB_REPO", "q1z2q3-debug/vector-replica-kit")
API = "https://api.github.com"


def H() -> dict:
    t = os.environ.get("GITHUB_TOKEN", "")
    if not t:
        raise SystemExit("缺 GITHUB_TOKEN")
    return {"Authorization": "Bearer " + t,
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "vault-sync"}


def req(method: str, path: str, body=None, raw: bytes | None = None,
        ctype: str | None = None):
    data = raw if raw is not None else (
        json.dumps(body).encode() if body is not None else None)
    r = urllib.request.Request(path if path.startswith("http") else
                               API + path, data=data, method=method,
                               headers=H())
    if data and ctype:
        r.add_header("Content-Type", ctype)
    elif data:
        r.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(r, timeout=120) as f:
        b = f.read()
    return json.loads(b) if b and ctype != "application/octet-stream" else b


def split(zip_path: str, mb: int) -> dict:
    os.makedirs(WORK, exist_ok=True)
    size = mb * 1024 * 1024
    h = hashlib.sha256()
    parts = []
    with open(zip_path, "rb") as f:
        i = 0
        while True:
            b = f.read(size)
            if not b:
                break
            h.update(b)
            name = "snapshot.part%02d" % i
            with open(os.path.join(WORK, name), "wb") as o:
                o.write(b)
            parts.append({"name": name, "bytes": len(b),
                          "sha256": hashlib.sha256(b).hexdigest()})
            i += 1
    meta = {"tag": "", "zip_name": os.path.basename(zip_path),
            "zip_bytes": os.path.getsize(zip_path),
            "zip_sha256": h.hexdigest(),
            "part_mb": mb, "parts": parts,
            "merge": "cat snapshot.part* > %s" % os.path.basename(zip_path),
            "restore": "python3 src/snapshot.py restore --zip %s --dest ./restored"
                       % os.path.basename(zip_path)}
    with open(os.path.join(WORK, "COLDSTORE.json"), "w",
              encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    return meta


def get_or_create_release(tag: str, digest: str, n: int) -> dict:
    try:
        return req("GET", "/repos/%s/releases/tags/%s" % (REPO, tag))
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
    # B171：原写死 v3.9 / v39.zip，v51 之后每轮发布都会挂错口径卡。
    # 改为按 tag 与 split 落盘的 zip_name 动态生成，不硬造版本。
    meta = json.load(open(os.path.join(WORK, "COLDSTORE.json"),
                          encoding="utf-8"))
    zname = meta.get("zip_name") or "vector-replica-kit_snapshot.zip"
    body = {"tag_name": tag, "name": "冷存 · %s 完整自举快照" % tag,
            "body": ("完整自举快照分片（%d 片，≤90MB/片）。\n\n"
                     "合并：`cat snapshot.part* > %s`\n"
                     "校验：`sha256sum` = `%s`\n"
                     "恢复：`python3 src/snapshot.py restore --zip ... --dest ./restored`\n\n"
                     "包内保留原路径，解压即复原；大页与生成资产按冷存口径不进仓。"
                     % (n, zname, digest)),
            "draft": False, "prerelease": False}
    return req("POST", "/repos/%s/releases" % REPO, body)


def publish(tag: str) -> dict:
    meta = json.load(open(os.path.join(WORK, "COLDSTORE.json"),
                          encoding="utf-8"))
    rel = get_or_create_release(tag, meta["zip_sha256"],
                                len(meta["parts"]))
    # 清掉同名旧资源，避免 422
    try:
        assets = req("GET", "/repos/%s/releases/%s/assets"
                     % (REPO, rel["id"]))
    except Exception:
        assets = []
    names = {p["name"] for p in meta["parts"]} | {"COLDSTORE.json"}
    for a in assets:
        if a["name"] in names:
            req("DELETE", "/repos/%s/releases/assets/%s"
                % (REPO, a["id"]))
    up = "https://uploads.github.com/repos/%s/releases/%s/assets" % (
        REPO, rel["id"])
    done = []
    for p in meta["parts"] + [{"name": "COLDSTORE.json"}]:
        b = open(os.path.join(WORK, p["name"]), "rb").read()
        r = req("POST", up + "?name=" + p["name"], raw=b,
                ctype="application/octet-stream")
        # 上传端 Content-Type 是 octet-stream，但**响应**是 JSON；
        # req() 按请求 ctype 返回 bytes，这里必须显式解析（B51）。
        if isinstance(r, bytes):
            r = json.loads(r)
        done.append({"name": r["name"], "size": r["size"]})
        print("uploaded", r["name"], r["size"])
    meta["tag"] = tag
    json.dump(meta, open(os.path.join(WORK, "COLDSTORE.json"),
                         "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    return {"release": rel["html_url"], "tag": tag,
            "assets": done, "zip_sha256": meta["zip_sha256"]}


def fetch(tag: str, out: str) -> dict:
    rel = req("GET", "/repos/%s/releases/tags/%s" % (REPO, tag))
    # B52：本沙箱对 release-assets.githubusercontent.com 有出站策略，
    # 资产重定向会返回 403 "No policy rule matched the request"。
    # 这是环境网络策略，不是签名失效或权限问题；改用浏览器登录后下载，
    # 或换到放行该域名的环境再跑 fetch。
    assets = {a["name"]: a for a in rel["assets"]}
    parts = sorted(k for k in assets if k.startswith("snapshot.part"))
    if not parts:
        raise SystemExit("Release 无分片资源")
    h = hashlib.sha256()
    with open(out, "wb") as o:
        for n in parts:
            try:
                b = req("GET", assets[n]["browser_download_url"],
                        ctype="application/octet-stream")
            except urllib.error.HTTPError as e:
                raise SystemExit(
                    "取回 %s 失败 HTTP %d：本环境可能限制 "
                    "release-assets.githubusercontent.com 出站（B52）。"
                    "请在浏览器登录 GitHub 后从 Release 页面下载，"
                    "或换到放行该域名的环境再跑 fetch。"
                    % (n, e.code))
            if not isinstance(b, bytes):
                b = json.dumps(b).encode()  # 不应发生
            h.update(b)
            o.write(b)
            print("fetched", n, len(b))
    digest = h.hexdigest()
    meta = None
    if "COLDSTORE.json" in assets:
        meta = json.loads(req("GET",
            assets["COLDSTORE.json"]["browser_download_url"],
            ctype="application/octet-stream"))
    ok = (meta is None or meta["zip_sha256"] == digest)
    print("merged", out, os.path.getsize(out), "bytes | sha256", digest,
          "| verified", ok)
    return {"path": out, "sha256": digest, "verified": ok,
            "parts": len(parts)}


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("split")
    p.add_argument("--zip", required=True)
    p.add_argument("--size", type=int, default=90)
    p = sub.add_parser("publish")
    p.add_argument("--tag", default="v-coldstore-v39")
    p = sub.add_parser("fetch")
    p.add_argument("--tag", default="v-coldstore-v39")
    p.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.cmd == "split":
        m = split(a.zip, a.size)
        print(json.dumps({k: m[k] for k in
                          ("zip_bytes", "zip_sha256", "part_mb")},
                         indent=2), "parts", len(m["parts"]))
    elif a.cmd == "publish":
        print(json.dumps(publish(a.tag), ensure_ascii=False, indent=2))
    else:
        print(json.dumps(fetch(a.tag, a.out), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
