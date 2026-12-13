# 第三方来源：制器尚象 · 青花纹饰谱与上器

来源仓库：`q1z2q3-debug/zhiqi-shangxiang`（MIT）
站点：https://q1z2q3-debug.github.io/zhiqi-shangxiang
快照 commit：`4a68f07`（2026-12-12 拉取，`git clone --depth 1`）

本目录仅收录**方法内核**，不复制大页、纹饰母本与贴图：

| 文件 | 原路径 | 用途 |
|---|---|---|
| `profile.py` | `core/profile.py` | Catmull-Rom 器形剖面；MEIPING 35 点 / GOURD 45 点实测控制点；展开比 = 2π·rmax/H |
| `mesh.py` | `core/mesh.py` | 回转体/正 n 棱车削的「面恒定法线 + 弧长补偿」半径公式；OBJ 导出口径 |
| `page.py` | `core/page.py` | 单文件页占位符强校验、零外链自检、data URI 工具 |
| `LICENSE` | `LICENSE` | 原仓库 MIT 许可全文 |
| `../zhiqi_vendor/three.min.js` | `cases/yuhuchun/vendor/three.min.js` | three.js（MIT，Copyright 2010-2021 Three.js Authors），内联进单文件 3D 页 |

**口径继承（写进方法与边界，不另造一套）**
- 剖面点数：梅瓶 35 / 葫芦 45；展开比梅瓶 1.6462、葫芦 1.477（由 2π·rmax/H 复算）
- 接缝闭合：`首末列差 ÷ 邻列中位差`，1 附近即闭合；本项目的 3D 环向闭合为同类判据，实测记录不修饰
- 正 n 棱：`rr = r·cos(π/n)/cos(θ−k·sector)`，棱线保留、不抹圆
- 交付：单文件、零外链、断网可开；三档视图（展开／线稿／三维）＋本项目新增「三视」档
- `www.w3.org` 仅出现在 three.js 的 XML 命名空间常量里，按原仓库 `page.HOUSE_HOSTS` 口径不算真外链

**推断与实测分开标注**：仓库的 35/45 点剖面为实测控制点；本项目新增的水洗/壶/六棱剖面为按图面锚点推导，标注为「推断」，不冒充仓库实测。
