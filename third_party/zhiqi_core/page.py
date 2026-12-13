# -*- coding: utf-8 -*-
"""单文件页：内嵌、占位符强校验、零外链自检。

三轨各写了十几份 `b64f()` 与 `rp()`，还各自漏过占位符没替换干净的情况
（`three.min.js` 里本身有全局变量 `__THREE__`，肉眼搜 "__" 会误报）。这里统一：

    fill(tpl, {...})        一次性替换全部 __KEY__，缺键、键名打错、残留占位符都立刻报错
    data_uri(path)          读文件转 data URI
    external_refs(html)     找出 http(s):// 引用（零外链自检用）
    assert_offline(html)    不是零外链就抛异常
"""
import base64
import mimetypes
import os
import re

PLACEHOLDER = re.compile(r'__[A-Z][A-Z0-9_]*__')   # 单字母键也要抓（__A__）
# three.min.js 内部有三处 __THREE__ 全局变量，属正常内容，不算残留
SAFE_LEFTOVERS = {'__THREE__'}

_MIME = {
    '.js': 'text/javascript', '.css': 'text/css', '.html': 'text/html',
    '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.json': 'application/json',
    '.woff2': 'font/woff2', '.ttf': 'font/ttf',
}


def data_uri(path, mime=None):
    ext = os.path.splitext(path)[1].lower()
    mime = mime or _MIME.get(ext) or mimetypes.guess_type(path)[0] or 'application/octet-stream'
    b = open(path, 'rb').read()
    if ext in ('.js', '.css', '.svg', '.json'):
        return 'data:%s;base64,%s' % (mime, base64.b64encode(b).decode('ascii'))
    return 'data:%s;base64,%s' % (mime, base64.b64encode(b).decode('ascii'))


def text_embed(path):
    """把纯文本（three.min.js 之类）直接塞进去，省掉 base64 的 33% 膨胀。"""
    with open(path, encoding='utf-8') as f:
        return f.read()


def fill(tpl, mapping, allow=SAFE_LEFTOVERS, counts=None):
    """替换全部 __KEY__。缺键或残留会抛 ValueError，不再静默出版。"""
    s = tpl
    for k, v in mapping.items():
        key = k if k.startswith('__') else '__%s__' % k
        if key not in s:
            raise ValueError('模板里没有占位符 %s（键名拼错？）' % key)
        if counts is not None:
            counts[key] = s.count(key)
        s = s.replace(key, v)
    left = set(PLACEHOLDER.findall(s)) - set(allow)
    if left:
        raise ValueError('占位符未替换：%s' % '、'.join(sorted(left)))
    return s


def external_refs(html):
    """返回 http(s) 引用列表；正常应为空。"""
    return re.findall(r'https?://[^\s"\'<>)]+', html)


# 门户级放行名单：w3 是 SVG/XML 命名空间（不算真外链），github.com 与自家 Pages
# 是同项目的并排仓入口。成品页仍须零外链——这三个域只对「总站首页」这类门户页放行。
HOUSE_HOSTS = ('www.w3.org', 'github.com', 'q1z2q3-debug.github.io')


def assert_offline(html, allow_hosts=()):
    bad = [u for u in external_refs(html)
           if not any(h in u for h in allow_hosts)]
    if bad:
        raise ValueError('成品页不是零外链，共 %d 处：%s' % (len(bad), bad[:3]))
    return True


def size_report(path):
    n = os.path.getsize(path)
    return '%.2f MB' % (n / 1048576.0)