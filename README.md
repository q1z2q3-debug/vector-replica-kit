# vector-replica-kit

**把一张参考图，变成一套可复用、可校核、零字体依赖的矢量三视图工程。**

这不是一个"AI 出图脚本"，是一套**方法论 + 可运行代码**：从原图像素反推版式锚点，用单一数据源驱动几何与尺寸标注，把文字全部转成轮廓路径，最后用机器校核闭环验收。原本靠多轮对话反复纠错的过程，被固化成配置驱动的一条命令。

---

## 灵魂（七条内核）

| # | 原则 | 违反后的典型症状 |
|---|---|---|
| 1 | **单一数据源**：几何与标注同源 | 正视 Ø610、俯视 Ø556，同一特征两个值 |
| 2 | **忠实优先于美观**：原图没有的绝不添加 | 自己加比例尺、角注、尺寸链，变成"再创作" |
| 3 | **可追溯**：每个数值都能回溯到图面像素或给定基准 | 说不清 350 是哪来的，换算系数前后不一致 |
| 4 | **交付零依赖**：文字在生成期转轮廓 | 手机打不开、缺字体、中文乱码 |
| 5 | **校核闭环**：不接受"看起来对" | 弧线当直线、尺寸链差 2mm 靠"取整"糊过去 |
| 6 | **参数化而非描图**：器形由母线生成 | 改一个尺寸要重画整张图 |

完整论述见 [`docs/PHILOSOPHY.md`](docs/PHILOSOPHY.md)。

---

## 快速开始

```bash
pip install -r requirements.txt

# 完整版（含全套尺寸标注）
python src/build.py --config examples/washbasin/config.json --out out/demo

# 无标注版（只留图形本身）
python src/build.py --config examples/washbasin/config.json --out out/clean --no-dims

# 校核（不通过会返回非零退出码，可接 CI）
python src/verify.py --out out/demo --config examples/washbasin/config.json

# 有参考图时，启用题字逐笔描摹（而不是字体替换）
python src/build.py --config examples/washbasin/config.json --out out/trace --ref ref.png

# 案例二：纯线框拓扑三视图（白底蓝线、曲面旋转体、无任何标注）
python src/build_wireframe.py --config examples/teapot/config.json --out out/teapot
python src/verify.py --out out/teapot --config examples/teapot/config.json

# 差异量化 / 归因诊断 / 自动迭代 / 精度报告（v1.2 元认知闭环）
python src/compare.py --ref ref.png --out out/teapot_preview.png --heatmap heat.png
python src/diagnose.py --ref ref.png --out out/teapot_preview.png
python src/optimize.py --config examples/teapot/config_directed.json     --space examples/teapot/search_space.json --ref ref.png --iters 120 --out out/opt120
python src/report.py --ref ref.png --final out/opt120/optimized     --config out/opt120/optimized_config.json --conv out/opt120/convergence.json     --baseline 7.81 --dest docs/REPORT.md --heatmap heat_final.png
```

输出：`out/demo.svg`（可编辑分层路径）、`out/demo.pdf`（全矢量）、`out/demo_preview.png`（手机直接看）、`out/demo.manifest.json`（可审计尺寸清单）。

---

## 目录

```
src/
  spec.py          单一数据源：基准反推 scale、换算、一致性断言
  svg_kit.py       绘图原语 + 分层 Canvas + 旋转体网格 + 尺寸标注原语
  measure.py       从参考图测锚点：网格/图框/角标/印块/同心圆/直线度
  trace_glyphs.py  题字逐笔描摹为路径
  build.py         配置驱动主程序（--no-dims 可关闭全部标注）
  wireframe.py     曲线母线 + 线框构件库（锥台/把手/俯视辐射网格）
  build_wireframe.py 纯线框三视图构建器
  verify.py        校核闭环（含 wireframe 分支）
  compare.py       双向 Chamfer 差异量化 + 红/青差异热图
  diagnose.py      构件锚点差值，把总分差归因到 config 字段
  optimize.py      差异驱动的自动迭代（随机坐标下降 + 贪心接受）
  report.py        复刻精度报告生成器
  trace_lines.py   直接描摹：线像素 → 骨架 → 连续折线 → 分层可改色矢量
  audit.py         瑕疵审核清单（以原图掩膜为裁判）
  refine.py        瑕疵优化 + 收敛循环 + 相对基线硬门槛
  redraw.py        完全重绘：读回已交付 SVG → 曲线化重建 → 收敛
  fillblocks.py    含实心填充参考图的增强层（结构块轮廓化）
  fourier.py       频域设计：DFT/DCT 双基、算子、守恒校验、收敛
  structure.py     渲染图分支：结构边缘裁判 + 规则几何拟合（阶段14）
  self_direct.py   自指导引擎：满意度 / 动作 / 护栏 / 突破（阶段15）
  plugin_kit.py    插件契约、注册与独立案例自检
  decision_html.py 决策前置：方案+成果→HTML汇报→用户裁决（阶段16）
  spectrum_router.py  SP02：多边形直通/曲线DCT的显式路由与拓扑护栏
  guidance_compile.py SP03：一句指导→原则/算子/落地候选
  workflow_plugins.py 插件接入生产链路：真调用+降级+manifest证据
  wire3d.py            单源 3D 模型：剖面→拓扑网格→三视投影/闭合/展开比
  build_3d_page.py     单文件零外链可旋转 3D 页（内联 three.js）
  verify_3d_page.py    真实浏览器验收与报告
  wire3d_ab.py         A 双层内壁/管件 + B 六层纹带闭合/UV
  build_3d_page_ab.py  四层开关单文件 3D 页
  verify_3d_page_ab.py A+B 浏览器验收
  ai_art.py            AI 素材溯源/色层分离/等分闭合/轮廓反推
  build_3d_page_ai.py  三母本 + 材质相 + 生成式器型单文件页
  verify_3d_page_ai.py AI 轨浏览器验收
  design_genome.py     设计基因提取/回写/参数化重绘
  creative_loop.py     五代 AI 指导闭环（seed/bridge/evolve）
  build_creative_page.py 进化谱系页 + 总览拼图
  verify_creative_page.py 谱系页浏览器验收
  fusion_3d.py         4 母本/象层/材质相/基因分带数据层
  build_3d_page_fusion.py 融合 3D 主页面（二次强校验派生）
  fusion_overview.py   象层 vs 线框纯对照图
  verify_fusion.py     融合页浏览器验收
  form_grammar.py      10 参数形制语法 + 创作档案 + 谱系线图
  motif_library.py     六层 × 3 单元库 + 三轮渐进
  v30_loop.py          AI 评议量化 / 参数回写 / 双向 prompt 演化
  build_3d_page_v30.py 18 器型主 3D 页（三次强校验派生）
  v30_overview.py      创作过程总览图
  verify_v30.py        v3.0 浏览器验收
  classical_forms.py   14 件经典 canonical / 2πr/H 展开比 / 阶段闸门
  classical_gate.py    同口径双谱提取 / 不采纳权 / 另库存疑
  build_3d_page_v31.py 32 器型三轨主 3D 页（四次强校验派生）
  v31_overview.py      经典三器「象与形」对照总览
  verify_v31.py        v3.1 浏览器验收
  innovation_gate.py   5 条创新判据 / 受理裁决 / 480 池 gen4 搜索
  v32_loop.py          v3 prompt 双向续跑 / 两条分歧不采纳留档
  build_3d_page_v32.py 36 器型四组主 3D 页（五次强校验派生）
  v32_overview.py      判据与分歧总览
  verify_v32.py        v3.2 浏览器验收
docs/
  PHILOSOPHY.md    灵魂
  WORKFLOW.md      八阶段工作流程
  SKILLS.md        技能栈与踩坑
  ITERATIONS.md    多轮思考总结升级（版本演进 + 每轮教训）
  CHECKLIST.md     复用检查清单
  REPORT.md        复刻精度报告（自动生成）
examples/washbasin/ 案例一：「舍利子空相水洗」图纸复刻（含尺寸体系）
examples/teapot/    案例二：拓扑线框茶壶（纯线框、曲面旋转体、无标注）
tests/             基准换算与闭合性单测
```

---

## 换一个器物怎么复用

1. 用 `measure.py` 测新参考图，把锚点写进一份新 `config.json`
2. 在 `spec` 里给定**唯一实测基准**（`anchor_mm` / `anchor_px`），其余全按图面 px 填 `geom`
3. 跑 `build.py` → `verify.py`，照 `CHECKLIST.md` 逐项勾
4. 改尺寸只动 `geom` 一处，全图几何与标注同步

---

## 元认知闭环（v1.2）

前七个版本的"1:1"是形容词，v1.2 把它变成数：

`compare.py` 给双向 Chamfer 标量 → `diagnose.py` 把差值归因到具体参数 →
定向修正 → `optimize.py` 自动迭代收敛 → `report.py` 出可复现精度报告。

**第一次测量就暴露了盲点**：原图线像素量是产物的 1.37 倍，覆盖率仅 63%——
主要不是形状错，而是网格密度不够。按归因改一次参数，Chamfer 降 16%，证实归因正确。
同时修掉隐含假设"两格严格全等"：AI 生成的两格并不全等，新增 `front_overrides` 每格独立覆写。

## 两条路线（v1.3）

| | 参数化复刻 | 直接描摹 |
|---|---|---|
| 几何来源 | `Spec` 母线 / 构件参数 | 原图线像素掩膜 |
| Chamfer | 5.616 px | **0.737 px** |
| 3px 覆盖率 | 72.9% | **99.06%** |
| 改形体 | 改一处全图同步 | 需重新描摹 |
| 语义分层 | 天然按构件 | 按分区/构件自动归 13 层 |

要**像**用描摹版（含纯红线版），要**可编辑可推演**用参数化版。

## 第三个案例：跨品类复用（v1.6）

`examples/deer` 是卡通小鹿角色三视图（正/侧/背、含深蓝实心填充块）。
完整跑通十一阶段后暴露出**审核判据盲区**（粗线骨架毛刺有像素支持、support_ratio 失效），
补上拓扑剪枝与 `fillblocks.py` 增强层。

| 版本 | Chamfer | 覆盖率 |
|---|---|---|
| 描摹 | 0.711 | 97.85% |
| 瑕疵优化 | 0.765 | 97.39% |
| 完全重绘 | 0.765 | 97.39% |
| **适用边界增强** | **0.511** | **99.56%** |

新图接入只需配置 `bands` / `centers` / `threshold` / `layer_mode` / `gates`。

## 四条路线（v1.7）

| 路线 | 输入 / 表示 | 换的是什么 |
|---|---|---|
| 参数化 | `Spec` / config | 参数 |
| 直接描摹 | 原图位图线像素 | 输入来源 |
| 完全重绘 | 已交付 SVG 路径 | 输入来源 |
| **频域设计** | **正交基系数** | **表示空间** |

## 三条输入路线（v1.5）

| 路线 | 输入 | 产物 |
|---|---|---|
| 参数化 | `Spec` / config | 可改一处全图同步 |
| 直接描摹 | 原图位图线像素 | 几何级 1:1（红线版） |
| **完全重绘** | **已交付 SVG 路径** | **曲线化、无阶梯锯齿** |

重绘阶段原图只作裁判，不取几何。1803/2208 条路径转为三次贝塞尔，
Chamfer 0.883 / 覆盖率 98.82%，相对来源回放几乎无损。

## 瑕疵审核闭环（v1.4，常驻阶段 10）

达到 1:1 之后仍有线宽偏差与路径碎片化。审核以**原图掩膜支持率**为裁判，
先确认「伪影毛刺 = 0」，再修真正的问题：

| 项 | 优化前 | 优化后 |
|---|---|---|
| 路径数 | 3806 | **2208**（−42%） |
| 中位路径长 | 7.0 px | **19.38 px** |
| 线像素比 | 1.555 | **1.016** |
| Chamfer / 覆盖率 | 0.737 / 99.06% | 0.845 / 98.84% |

覆盖率微降是合并后 round cap 减少的真实 trade-off，由 `veto()` 相对基线
有界硬门槛约束并显式记录，不为"干净"牺牲忠实度。

## 两个案例验证了什么

| | 案例一 水洗 | 案例二 茶壶 |
|---|---|---|
| 版式 | 米黄坐标纸、图框、题字、六印 | 纯白、无框无字 |
| 母线 | **直线**（折腰钵） | **弧线**（鼓腹球） |
| 标注 | 全套尺寸链，单一基准换算 | 零标注 |
| 构件 | 旋转体 + 同心圆 | 旋转体 + 盖/钮/嘴/把 |

同一套 `spec / svg_kit / measure / verify` 基础设施，只换 config 与构件渲染器即可复用。
案例二还暴露并修掉了一个隐式假设：**"直线边缘"是案例特定选择，不是 kit 的硬约束**（见 `docs/ITERATIONS.md` 第 7 轮）。

## 适用 / 不适用

**适合**：工程线描三视图、拓扑线框展示、器物图纸复刻、需要放大不糊且可导进 AI/CDR 的矢量交付。

**不适合**：可旋转的 3D 模型（OBJ/STEP/GLB）、几何级 CAD 精度、真实开模尺寸（本套数值是按图面比例推算，非实测）。

---

## 实测产物指标（本案例）

| 项 | 水洗·完整标注 | 水洗·无标注 | 茶壶·线框 |
|---|---|---|---|
| PDF 文字对象 | 0 | 0 | 0 |
| PDF 矢量路径 | 719 | 303 | 391 |
| PDF 体积 | 174 KB | 41 KB | 52 KB |
| 校核 | passed | passed | passed |
| Chamfer / 覆盖率 | — | — | 5.616 px / 72.9% |

直接描摹定稿：**0.737 px / 99.06%**，3806 条路径、13 个语义层、PDF 0 文字对象。
瑕疵优化定稿：**0.845 px / 98.84%**，2208 条路径、线像素比 1.016、中位长 19.38px。
完全重绘定稿：**0.883 px / 98.82%**，1803 条贝塞尔曲线、线像素比 0.990。

---

MIT License
