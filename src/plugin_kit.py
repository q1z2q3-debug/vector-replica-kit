#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
plugin_kit.py — 插件契约、注册与健康检查（v2.0）

自指导引擎要能"突破出更好的技能与插件"，前提是插件不是一段随笔，
而是**有契约、可注册、可调用、可自检**的能力单元。

契约（plugins/registry.json 每条 spec 必含）：
  id, name, version, trigger, entry, provides, health_check, registered_at
  - entry: 相对于仓库根的模块路径，如 "plugins/auto_router.py"
  - 插件模块必须导出 run(**kwargs) -> dict 与 health_check(root) -> dict
  - run 返回必须含 status 字段；health_check 返回必须含 ok 与 cases

加载用 importlib.util.spec_from_file_location，不依赖包安装、不改 sys.path 全局。
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
from datetime import datetime

REQUIRED = ["id", "name", "version", "trigger", "entry",
            "provides", "health_check", "registered_at"]


def registry_path(root: str) -> str:
    return os.path.join(root, "plugins", "registry.json")


def load_registry(root: str) -> dict:
    p = registry_path(root)
    if not os.path.exists(p):
        return {"version": "2.0", "plugins": []}
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def validate(spec: dict) -> tuple:
    miss = [k for k in REQUIRED if k not in spec]
    if miss:
        return False, "missing fields: " + ",".join(miss)
    if not isinstance(spec["provides"], list) or not spec["provides"]:
        return False, "provides must be a non-empty list"
    return True, "ok"


def register(root: str, spec: dict) -> dict:
    ok, msg = validate(spec)
    if not ok:
        raise ValueError(msg)
    reg = load_registry(root)
    reg["plugins"] = [p for p in reg["plugins"] if p["id"] != spec["id"]]
    reg["plugins"].append(spec)
    os.makedirs(os.path.dirname(registry_path(root)), exist_ok=True)
    with open(registry_path(root), "w", encoding="utf-8") as f:
        json.dump(reg, f, ensure_ascii=False, indent=2)
    return reg


def load_module(root: str, spec: dict):
    path = os.path.join(root, spec["entry"])
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    name = "vrk_plugin_" + spec["id"].replace("-", "_")
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    sys.modules[name] = m
    s.loader.exec_module(m)
    return m


def call(root: str, plugin_id: str, **kwargs) -> dict:
    reg = load_registry(root)
    spec = next((p for p in reg["plugins"] if p["id"] == plugin_id), None)
    if spec is None:
        return {"status": "error", "reason": "plugin not registered: " + plugin_id}
    ok, msg = validate(spec)
    if not ok:
        return {"status": "error", "reason": msg}
    try:
        m = load_module(root, spec)
        r = m.run(**kwargs)
        if not isinstance(r, dict) or "status" not in r:
            return {"status": "error", "reason": "run() must return dict with status"}
        r["plugin"] = plugin_id
        return r
    except Exception as e:                      # 插件失败不能拖垮引擎
        return {"status": "error", "reason": "%s: %s" % (type(e).__name__, e)}


def probe(root: str, plugin_id: str) -> dict:
    """调用插件自检；返回 {'ok','cases','reason'}。"""
    try:
        reg = load_registry(root)
        spec = next((p for p in reg["plugins"] if p["id"] == plugin_id), None)
        if spec is None:
            return {"ok": False, "cases": [], "reason": "not registered"}
        m = load_module(root, spec)
        r = m.health_check(root)
        return {"ok": bool(r.get("ok")), "cases": r.get("cases", []),
                "reason": r.get("reason", "")}
    except Exception as e:
        return {"ok": False, "cases": [], "reason": "%s: %s" % (type(e).__name__, e)}


def new_spec(**kw) -> dict:
    d = {k: kw.get(k) for k in REQUIRED}
    d["registered_at"] = kw.get("registered_at") or datetime.now().isoformat(timespec="seconds")
    return d
