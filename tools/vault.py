#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
vault.py — 本地加密保险库（Fernet / AES-128-CBC + HMAC-SHA256）

密钥派生：PBKDF2-HMAC-SHA256，600000 次迭代，随机 16 字节 salt
落盘：
    /data/workspace/.vault/salt.bin   16B 随机盐（权限 600）
    /data/workspace/.vault/store.enc  Fernet token，仅密文（权限 600）
目录权限 700。口令只从 VAULT_PASSPHRASE 或 TTY 读入，绝不写文件。

用法：
    VAULT_PASSPHRASE=... python3 vault.py init [--force]
    VAULT_PASSPHRASE=... python3 vault.py put KEY VALUE [--stdin]
    VAULT_PASSPHRASE=... python3 vault.py get KEY
    VAULT_PASSPHRASE=... python3 vault.py list
    VAULT_PASSPHRASE=... python3 vault.py rm KEY
    VAULT_PASSPHRASE=... python3 vault.py verify
"""
from __future__ import annotations

import argparse
import base64
import getpass
import json
import os
import stat
import sys
import tempfile

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

VAULT_DIR = "/data/workspace/.vault"
SALT_PATH = os.path.join(VAULT_DIR, "salt.bin")
STORE_PATH = os.path.join(VAULT_DIR, "store.enc")
ITERATIONS = 600_000
SALT_BYTES = 16
KEY_LENGTH = 32
ALLOWED_FILES = {"salt.bin", "store.enc"}


# ---------------- 口令与密钥 ----------------
def passphrase() -> str:
    p = os.environ.get("VAULT_PASSPHRASE")
    if p:
        return p
    if sys.stdin.isatty():
        return getpass.getpass("vault passphrase: ")
    raise SystemExit("缺少口令：设置 VAULT_PASSPHRASE 或在终端交互输入")


def derive_key(salt: bytes, pw: str) -> bytes:
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=KEY_LENGTH,
                     salt=salt, iterations=ITERATIONS)
    return base64.urlsafe_b64encode(kdf.derive(pw.encode("utf-8")))


def fernet(salt: bytes, pw: str) -> Fernet:
    return Fernet(derive_key(salt, pw))


# ---------------- 落盘（原子写 + 权限） ----------------
def ensure_dir():
    os.makedirs(VAULT_DIR, mode=0o700, exist_ok=True)
    os.chmod(VAULT_DIR, 0o700)


def write_secure(path: str, data: bytes):
    ensure_dir()
    d = os.path.dirname(path)
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".tmp-")
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
        os.chmod(path, 0o600)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def read_salt() -> bytes:
    if not os.path.exists(SALT_PATH):
        raise SystemExit("salt.bin 不存在，请先 init")
    with open(SALT_PATH, "rb") as f:
        s = f.read()
    if len(s) != SALT_BYTES:
        raise SystemExit("salt.bin 长度异常：%d ≠ %d" % (len(s), SALT_BYTES))
    return s


def read_store() -> bytes:
    if not os.path.exists(STORE_PATH):
        raise SystemExit("store.enc 不存在，请先 init")
    with open(STORE_PATH, "rb") as f:
        return f.read()


# ---------------- 记录读写 ----------------
def decrypt_store(salt: bytes, pw: str) -> dict:
    token = read_store()
    try:
        plain = fernet(salt, pw).decrypt(token)
    except InvalidToken:
        raise SystemExit("解密失败：口令不对或密文被篡改（HMAC 校验未过）")
    d = json.loads(plain.decode("utf-8"))
    if not isinstance(d, dict):
        raise SystemExit("保险库结构异常")
    return d


def encrypt_store(salt: bytes, pw: str, data: dict):
    plain = json.dumps(data, ensure_ascii=False,
                       separators=(",", ":")).encode("utf-8")
    write_secure(STORE_PATH, fernet(salt, pw).encrypt(plain))


def mode600(p: str) -> int:
    return stat.S_IMODE(os.stat(p).st_mode)


def verify() -> dict:
    r = {"dir_mode": oct(mode600(VAULT_DIR)),
         "salt_bytes": len(read_salt()),
         "salt_mode": oct(mode600(SALT_PATH)),
         "store_mode": oct(mode600(STORE_PATH)),
         "store_bytes": len(read_store()),
         "iterations": ITERATIONS,
         "extra_files": sorted(set(os.listdir(VAULT_DIR)) - ALLOWED_FILES),
         "mode_requested": {"dir": "0o700", "files": "0o600"}}
    tok = read_store()
    r["store_is_fernet_token"] = (
        tok.startswith(b"gAAAAA") and
        _b64url_ok(tok))
    # 明文残留检查：store 里不许出现 vault 结构关键字
    r["no_plaintext_leak"] = not any(
        x in tok for x in (b'"', b":", b"{", b"}"))
    # 本环境 /data/workspace 是 virtiofs，不保留 POSIX mode bits：
    # chmod 600 已请求但 stat 恒为 777。如实分列，不把"已请求"当"已生效"。
    r["mode_enforced"] = (r["dir_mode"] == "0o700" and
                          r["salt_mode"] == "0o600" and
                          r["store_mode"] == "0o600")
    r["fs_note"] = ("底层文件系统不保留 POSIX mode bits；"
                    "chmod 600/700 已调用但未生效"
                    if not r["mode_enforced"] else "mode 位正常生效")
    r["spec_ok"] = (r["salt_bytes"] == SALT_BYTES and
                    r["store_is_fernet_token"] and
                    r["no_plaintext_leak"] and
                    not r["extra_files"] and
                    r["iterations"] == 600_000)
    r["ok"] = r["spec_ok"] and r["mode_enforced"]
    return r


def _b64url_ok(tok: bytes) -> bool:
    try:
        base64.urlsafe_b64decode(tok + b"=" * (-len(tok) % 4))
        return True
    except Exception:
        return False


# ---------------- CLI ----------------
def main():
    ap = argparse.ArgumentParser(description="Fernet 本地加密保险库")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init", help="生成随机 salt 与空密文库")
    p.add_argument("--force", action="store_true",
                   help="已存在时重建（会丢弃现有记录）")
    p = sub.add_parser("put", help="写入一条")
    p.add_argument("key")
    p.add_argument("value", nargs="?")
    p.add_argument("--stdin", action="store_true")
    p = sub.add_parser("get", help="读取一条")
    p.add_argument("key")
    sub.add_parser("list", help="只列键名，不打印明文值")
    p = sub.add_parser("rm", help="删除一条")
    p.add_argument("key")
    sub.add_parser("verify", help="权限/格式/派生参数自检")
    a = ap.parse_args()
    pw = passphrase()

    if a.cmd == "init":
        ensure_dir()
        if os.path.exists(SALT_PATH) and not a.force:
            raise SystemExit("已初始化；如需重建加 --force（会丢弃现有记录）")
        write_secure(SALT_PATH, os.urandom(SALT_BYTES))
        encrypt_store(read_salt(), pw, {})
        print("init ok; salt 16B, store Fernet token")
        print(json.dumps(verify(), ensure_ascii=False, indent=2))
        return

    salt = read_salt()
    if a.cmd == "verify":
        print(json.dumps(verify(), ensure_ascii=False, indent=2))
        if not verify()["ok"]:
            sys.exit(1)
        return

    d = decrypt_store(salt, pw)
    if a.cmd == "list":
        for k in sorted(d):
            print(k)
        print("count %d" % len(d))
    elif a.cmd == "get":
        if a.key not in d:
            raise SystemExit("键不存在：" + a.key)
        print(d[a.key])
    elif a.cmd == "put":
        v = sys.stdin.read().rstrip("\n") if a.stdin else a.value
        if v is None:
            raise SystemExit("需要 VALUE 或 --stdin")
        d[a.key] = v
        encrypt_store(salt, pw, d)
        print("put ok; count %d" % len(d))
    elif a.cmd == "rm":
        if a.key not in d:
            raise SystemExit("键不存在：" + a.key)
        del d[a.key]
        encrypt_store(salt, pw, d)
        print("rm ok; count %d" % len(d))


if __name__ == "__main__":
    main()
