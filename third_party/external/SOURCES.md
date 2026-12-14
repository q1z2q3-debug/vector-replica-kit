# 外部开源来源审计（第 48 轮）

不限于自有仓库；采纳 / 取回未并入 / 仅评估 分开登记。

## mourner/simplify-js · BSD-2-Clause · https://github.com/mourner/simplify-js

- commit `0777f8ac6f81`，2388 stars
- 取回：simplify.js (3195 B) + LICENSE
- 状态：**adopted**
- radial-distance + RDP 空域简化 → src/external_simplify.py；node 加载原版做跨语言一致性；与 spectrum_router 频域简化互补
- 理由：零依赖 IIFE、3.2KB、BSD-2 与本项目 MIT 兼容、判据可复现
- 文件 sha256 见 `examples/v50/external_sources.json` 与仓库内原文件

## jfromaniello/lathe · MIT · https://github.com/jfromaniello/lathe

- commit `21a3aec1dea1`，0 stars
- 取回：src/test/mesh.ts, src/lib/shape.ts 摘录, skills/lathe/SKILL.md
- 状态：**adopted**
- analyzeMesh/isWatertight 判据 → src/watertight_audit.py；profile 7 点 Catmull-Rom / squareness / ribs / lobes / twist 参数体系作为形制语法外部参照
- 理由：MIT；README 明确「每个 preset/40 个随机设计必须生成闭合网格、法线一致（按位置焊接边）」，正是本链缺的实体化验收尺子
- 文件 sha256 见 `examples/v50/external_sources.json` 与仓库内原文件

## mapbox/earcut · ISC · https://github.com/mapbox/earcut

- commit `934e54d8bed8`，2640 stars
- 取回：src/earcut.js (44625 B) + LICENSE
- 状态：**retrieved_not_adopted**
- 
- 理由：master 为 2026 大改版（44KB / ESM 风格），与本链零外链单文件页及现有回转面构造不冲突但无即时收益；先登记不并入
- 文件 sha256 见 `examples/v50/external_sources.json` 与仓库内原文件

## mourner/flatbush · ISC · https://github.com/mourner/flatbush

- commit `0701b9d18649`，1633 stars
- 取回：index.js (25328 B) + LICENSE
- 状态：**retrieved_not_adopted**
- 
- 理由：空间索引可加速最近邻/Chamfer，但当前 130 件规模 O(n²) 已秒级，引入新依赖反噬（B102 纪律）；登记备用
- 文件 sha256 见 `examples/v50/external_sources.json` 与仓库内原文件

## d3/d3-contour · ISC · https://github.com/d3/d3-contour

- commit `6e2fa9cd2eaa`，526 stars
- 取回：src/contours.js 摘录 (6973 B)
- 状态：**retrieved_not_adopted**
- 
- 理由：ESM 依赖 d3-array 等多个模块，破坏零外链口径；marching squares 思路留作后续入口路由候选
- 文件 sha256 见 `examples/v50/external_sources.json` 与仓库内原文件

## mbloch/mapshaper · MPL-2.0 (NOASSERTION) · https://github.com/mbloch/mapshaper

- commit `897acfc31d15`，4222 stars
- 取回：未取源码，仅审计
- 状态：**evaluated_not_taken**
- 
- 理由：拓扑保持简化（Visvalingam）很强，但 MPL 文件级 copyleft 与本项目 MIT 交付口径需单独评估；不擅自引入
- 文件 sha256 见 `examples/v50/external_sources.json` 与仓库内原文件


## 口径

本项目 MIT，主交付为单文件零外链；外部代码只在 `third_party/external/` 留档，采纳项以 Python 忠实移植进 `src/`，逐项带跨语言或判据自检。
