#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
sync_github.py — 把 .vault 的两件产物同步到 GitHub（Contents API，标准库）

只同步：
    .vault/salt.bin   16B 随机盐（非密文，但恢复必需）
    .vault/store.enc  Fernet token，仅密文
绝不同步：口令、明文记录、日志、临时文件。

环境变量（都不落盘、不打印）：
    GITHUB_TOKEN   必填，repo 权限的 PAT
    GITHUB_REPO    必填，owner/repo
    GITHUB_BRANCH  可选，默认 main
    GITHUB_PREFIX  可选，默认 .vault
    GITHUB_API     可选，默认 https://api.github.com

用法：
    python3 sync_github.py check            # 只查配置，不联网
    python3 sync_github.py status          # 看远端两件的 sha/size
    python3 sync_github.py push            # 本地 → 远端
    python3 sync_github.py pull            # 远端 → 本地（权限 600）
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import stat
import sys
import urllib.error
import urllib.request

VAULT_DIR = "/data/workspace/.vault"
NAMES = ("salt.bin", "store.enc")


def cfg() -> dict:
    return {"token": os.environ.get("GITHUB_TOKEN", ""),
            "repo": os.environ.get("GITHUB_REPO", ""),
            "branch": os.environ.get("GITHUB_BRANCH", "main"),
            "prefix": os.environ.get("GITHUB_PREFIX", ".vault").strip("/"),
            "api": os.environ.get("GITHUB_API",
                                  "https://api.github.com").rstrip("/")}


def missing(c: dict) -> list:
    return [k for k in ("token", "repo") if not c[k]]


def req(c: dict, method: str, path: str, body=None):
    url = c["api"] + path
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(url, data=data, method=method)
    r.add_header("Authorization", "Bearer " + c["token"])
    r.add_header("Accept", "application/vnd.github+json")
    r.add_header("X-GitHub-Api-Version", "2022-11-28")
    r.add_header("User-Agent", "vault-sync")
    if data:
        r.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(r, timeout=30) as f:
        raw = f.read()
    return json.loads(raw) if raw else {}


def content_path(c: dict, name: str) -> str:
    return ("/repos/%s/contents/%s/%s"
            % (c["repo"], c["prefix"], name))


def remote_get(c: dict, name: str):
    try:
        return req(c, "GET", content_path(c, name) +
                   "?ref=" + c["branch"])
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def remote_blob(c: dict, d: dict) -> bytes:
    """B50：Contents API 的 `content` 字段把二进制先按 UTF-8 解码，
    非法字节被替换成 U+FFFD 后再 base64 —— 16B 随机盐回读会膨胀成 28B，
    导致 pull 后的 vault 永远解不开。`size`/`sha` 仍是对的。
    原始字节必须走 git blob API（返回的 content 才是无损耗 base64）。"""
    b = req(c, "GET", "/repos/%s/git/blobs/%s" % (c["repo"], d["sha"]))
    raw = base64.b64decode(b["content"].replace("\n", ""))
    if len(raw) != d["size"]:
        raise SystemExit("blob 尺寸不符：%d ≠ %d" % (len(raw), d["size"]))
    return raw


def read_local(name: str) -> bytes:
    p = os.path.join(VAULT_DIR, name)
    if not os.path.exists(p):
        raise SystemExit("本地缺少 " + p + "，先跑 vault.py init")
    with open(p, "rb") as f:
        return f.read()


def local_guard() -> dict:
    """落盘前先验证本地两件符合规格，不把坏文件推上去。"""
    s, t = read_local("salt.bin"), read_local("store.enc")
    modes = {n: oct(stat.S_IMODE(os.stat(
        os.path.join(VAULT_DIR, n)).st_mode)) for n in NAMES}
    r = {"salt_bytes": len(s), "store_bytes": len(t),
         "store_is_fernet_token": t.startswith(b"gAAAAA"),
         "modes": modes,
         "extra_files": sorted(set(os.listdir(VAULT_DIR)) - set(NAMES))}
    r["spec_ok"] = (r["salt_bytes"] == 16 and
                    r["store_is_fernet_token"] and
                    not r["extra_files"])
    r["mode_enforced"] = all(v == "0o600" for v in modes.values())
    r["fs_note"] = ("底层不保留 POSIX mode bits（已请求 600 未生效）；"
                    "Contents API 本身也不带权限位，远端无权限概念"
                    if not r["mode_enforced"] else "mode 位正常生效")
    # 操作可行性用 spec_ok；严格口径另列 strict_ok，不静默放宽
    r["ok"] = r["spec_ok"]
    r["strict_ok"] = r["spec_ok"] and r["mode_enforced"]
    return r


def write_local(name: str, data: bytes):
    p = os.path.join(VAULT_DIR, name)
    os.makedirs(VAULT_DIR, mode=0o700, exist_ok=True)
    os.chmod(VAULT_DIR, 0o700)
    with open(p, "wb") as f:
        f.write(data)
    os.chmod(p, 0o600)


def cmd_check(c):
    m = missing(c)
    print("配置：", json.dumps({k: (v if k != "token" else
                                 "<set>" if v else "<missing>")
                               for k, v in c.items()}, ensure_ascii=False))
    print("本地规格：", json.dumps(local_guard(), ensure_ascii=False))
    if m:
        print("缺环境变量：", ", ".join(m), "→ 同步脚本已就绪，但未实际联网")
    else:
        print("配置齐全，可执行 status / push / pull")


def cmd_status(c):
    for n in NAMES:
        d = remote_get(c, n)
        print(n, "->", ("sha %s / %s bytes" %
                        (d["sha"], d["size"])) if d else "远端不存在")


def cmd_push(c):
    g = local_guard()
    if not g["spec_ok"]:
        raise SystemExit("本地规格不合格，拒绝推送：" + json.dumps(g))
    if not g["mode_enforced"]:
        print("注意：" + g["fs_note"])
    for n in NAMES:
        old = remote_get(c, n)
        body = {"message": "vault sync: " + n,
                "content": base64.b64encode(read_local(n)).decode(),
                "branch": c["branch"]}
        if old:
            body["sha"] = old["sha"]
        d = req(c, "PUT", content_path(c, n), body)
        print("pushed", n, d.get("content", {}).get("sha", "?"))


def cmd_pull(c):
    # 先都取下来、校验通过再落盘，避免拉一半留下坏文件
    got = {}
    for n in NAMES:
        d = remote_get(c, n)
        if not d:
            raise SystemExit("远端缺少 " + n + "，未改动本地")
        got[n] = remote_blob(c, d)
    if len(got["salt.bin"]) != 16 or \
            not got["store.enc"].startswith(b"gAAAAA"):
        raise SystemExit("远端文件格式不符，未改动本地")
    for n in NAMES:
        write_local(n, got[n])
        print("pulled", n, len(got[n]), "bytes, mode 600")


def cmd_verify_remote(c):
    """端到端：远端 git blob 原始字节 == 本地文件，且 git blob sha 可复算。"""
    import hashlib
    ok = True
    for n in NAMES:
        d = remote_get(c, n)
        if not d:
            print(n, "远端不存在")
            ok = False
            continue
        r = remote_blob(c, d)
        l = read_local(n)
        hdr = b"blob " + str(len(l)).encode() + b"\0"
        sha = hashlib.sha1(hdr + l).hexdigest()
        print(n, {"bytes": [len(r), len(l)],
                  "sha256_equal": hashlib.sha256(r).hexdigest() ==
                                 hashlib.sha256(l).hexdigest(),
                  "git_blob_sha_equal": sha == d["sha"],
                  "raw_bytes_equal": r == l})
        ok = ok and r == l and sha == d["sha"]
    print("verify_remote", "passed" if ok else "FAILED")
    if not ok:
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser(description="vault ↔ GitHub 同步")
    ap.add_argument("cmd", choices=("check", "status", "push",
                                    "pull", "verify-remote"))
    a = ap.parse_args()
    c = cfg()
    if a.cmd == "check":
        return cmd_check(c)
    m = missing(c)
    if m:
        raise SystemExit("缺环境变量：%s；设置后再执行 %s"
                         % (", ".join(m), a.cmd))
    {"status": cmd_status, "push": cmd_push,
     "pull": cmd_pull,
     "verify-remote": cmd_verify_remote}[a.cmd](c)


if __name__ == "__main__":
    main()
