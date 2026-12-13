# 插件目录

插件 = 有契约、可注册、可调用、可自检的能力单元。契约见 `src/plugin_kit.py` 与 `docs/SELF_DIRECT.md`。

| 文件 | 作用 |
|---|---|
| `registry.json` | 已注册插件的 spec 列表（机器可读） |
| `auto_router.py` | 素材类型路由插件：暗段统计判定线框图 / 材质渲染图 |
| `proposals.json` | 突破模式生成的技能提案与插件提案（`status=proposed`，不算已落地） |

## 契约速查

spec 必含：`id, name, version, trigger, entry, provides, health_check, registered_at`。
模块必导出：`run(**kwargs) -> dict`（含 `status`）、`health_check(root) -> dict`（含 `ok`、`cases`）。

```bash
python -c "import sys; sys.path.insert(0,'src'); import plugin_kit; \
print(plugin_kit.probe('.', 'auto-router'))"
python -c "import sys; sys.path.insert(0,'src'); import plugin_kit; \
print(plugin_kit.call('.', 'auto-router', image_path='你的图.png'))"
```

## 新增插件的最小流程

1. 从 `proposals.json` 挑一条 `status=proposed`
2. 写模块（导出 `run` 与 `health_check`，自检用**独立案例**）
3. `plugin_kit.register(root, spec)` 注册
4. `plugin_kit.probe` 通过后才把 `proposals.json` 里对应项改为 `landed`
5. 更新 `skills.json` 与 `CHANGELOG.md`

**只写提案不落地的，不计入 `satisfaction()` 的技能落地率。**
