#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PP02 spectrum_router 插件：SP02 能力的插件化封装（v2.2）。

按 plugin_kit 契约导出 run(**kwargs) 与 health_check(root)；
核心实现在 src/spectrum_router.py，插件只负责被注册表发现与独立自检。

注意：插件名与 src 模块同名。若 src 与 plugins 同时进入 sys.path，
普通 `import spectrum_router` 会拿到本文件自身并无限递归。
因此这里按**绝对路径**用 importlib 加载核心，消除命名歧义。
"""
import importlib.util
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CORE_PATH = os.path.join(ROOT, "src", "spectrum_router.py")


def _core():
    spec = importlib.util.spec_from_file_location("vrk_src_spectrum_router", CORE_PATH)
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m
    spec.loader.exec_module(m)
    return m


core = _core()


def run(**kwargs):
    return core.route_svg(kwargs["svg_path"], kwargs.get("cfg"))


def health_check(root):
    return core.health_check(root)


if __name__ == "__main__":
    print(json.dumps(health_check(ROOT), ensure_ascii=False, indent=2))
