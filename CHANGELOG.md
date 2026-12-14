# CHANGELOG

## v3.2 — 按闸门启动创新轨 · 判据 / gen4 / 分歧留档（阶段 24）
- 用户点选决策卡 **A 按闸门启动创新轨**；抓出 **B24 启动即虚报盲点**：
  闸门解锁后最容易把旧习作改状态就算启动，或又造经典变体当原创
- `src/innovation_gate.py`：**5 条机器可判定创新判据**
  （J1 名字不含经典器型名 / J2 形状 L1≥0.10 / J3 五维特征越界≥2 维 /
  J4 经典谱未占结构区 / J5 族内不收敛）；比较前各自 rmax 归一、只比形状
- **11 件 v3.0 习作转「在研」= 进受理队列留裁决**：
  **9 归位经典轨 / 2 另库存疑 / 0 件升格**；连 gen3 双向提升瓶也未过判据，
  如实记录，判据不是摆设；两仓并排、不删不覆盖不合并
- **gen4**：4 个结构意图（倒肩反鼓 / 双峰深束 / 阔口锥收 / 颈肩阶跃）
  × 120 抖动（seed 20261212）= **480 候选池** → 判据接受 **4 件**
  （接受率 **0.83%**），被拒原因分布留档；族内离散度 **0.345**
- `src/v32_loop.py`：**双向提升续跑**。prompt 演化
  v1 自由评议 → v2 我写 4 条数值规则 → **v3 我写创新判据**
  （0.75/0.33/0.22/0.18 全部来自 `classic_bounds()`）；
  第一次把「什么算创新」写成 AI 生成约束
- **两条分歧都判不采纳、都留档**：① AI 按 v3 判据画的线稿最大腹径
  **0.322** 未达 ≥0.75；② AI 评议 gen4 把 4 件收敛成几乎相同的经典瓶
  （族内离散度 **0.344→0.0679**、越界维度 **9→0**、最近经典全为将军罐）。
  **不为「续跑成功」硬造 gen5**；被否稿另库存疑，象层只证象不立规
- `src/build_3d_page_v32.py`：模板**五次强校验派生**
  （v2.6→v2.7→v2.9→v3.0→v3.1→v3.2）；**36 器型四组**
  （经典 16 / 案例 5 / gen4 在研 4 / 受理队列 11 置灰）、
  ⑩ 创新判据档、闸门条改为「已启动 · gen4 在研」、默认焦点 n01
- `src/v32_overview.py` 判据与分歧总览；`src/verify_v32.py` chromium 实开
  36 器型 / gen4 四件 / ⑩ 档双图 / ⑨ 档回归 / 6 母本 / 0 错误 / 零外链
- **六处自我纠错**：**4 格评议图被格子边框污染**（读出恒定 r=0.32 的矩形，
  越界维度虚高到 11，错误数据差点支撑正确结论）→ 中心窗口 + 满行
  过滤 + r 上下限后复跑才采纳数字；`ig.all_classical` 误调；
  单测 ndarray 真值歧义；引擎轨 case 无 `profile` 键；
  HTML 模板 `%` 未转义；`json.load(open())` 句柄告警
- 旧 6 器型 sha256、v3.1 的 30 件带 profile case 逐点不变；
  B24、灵魂推论「创新要先有判据」、第 28 轮、规律 32；
  `tests/test_v32.py` 24 项；全套文档、HTML 汇报（新三方案）、
  Makefile `v32`/`verify-v32` 同步；**204 单测**

## v3.1 — 先把经典形制做扎实，再谈创新（阶段 23）
- 用户「设计大缸、梅瓶、玉壶春瓶等经典器型形制；**经典都做完之后，
  然后再去找创新器型**」；抓出 **B22 越级创新 / 冒名原创盲点**：
  v3.0 跳过经典谱直接做「原创 8 形制」，而那 8 个名字几乎全是经典器型名
- `src/classical_forms.py`：**14 件经典 canonical**（缸罐 / 瓶 / 尊觚 / 棱器
  4 类，含用户点名大缸 / 梅瓶 / 玉壶春），逐件写年代出处与形制特征；
  按 **2πr/H** 算展开比、反算零畸变画幅高；
  梅瓶 **1.6462→1244**、葫芦 **1.477→1387** 自动对齐文档锚点；
  原有 `meiping`/`gourd` 按文档口径复核、顶点一个不动
- **阶段闸门**：9 项硬检查全绿才算「经典做完」；本轮**只开闸门、
  不启动创新**；v3.0 的 11 件习作按「两仓并排、不覆盖不合并」挂起
- `src/classical_gate.py`：第一次行使**不采纳权**（B23 规范被评议带偏）。
  同尺寸同布局纯轮廓底图 + 同一提取器 → 双谱同口径比对：
  我方 4/4 形制特征保留，AI 评议稿 2/4 被破坏；
  类间离散度 0.2278→0.1183、口沿离散度 0.2450→0.0683 → **不采纳**
  （4 条冲突），评议稿另库存疑不销毁；如实记录梅瓶/八方梅瓶
  正视剖面相同、不虚报类间差异；梅瓶象层缺位**如实留白不补造**
- 2 张 AI 成器象层（大缸 / 玉壶春）落盘冻结 + 溯源四件套；象层只证象
- `src/build_3d_page_v31.py`：模板**四次强校验派生**
  （v2.6→v2.7→v2.9→v3.0→v3.1）；32 器型三轨分组（经典 16 / 案例 5 /
  创新 11 置灰挂起）、⑨ 经典谱系档、闸门条、默认焦点大缸
- `src/v31_overview.py` 经典三器「象与形」对照总览；`src/verify_v31.py`
  chromium 实开 32 器型 / 点名三件 / ⑨ 档 / 6 母本 / 拖拽 / 0 错误 / 零外链
- **七处自我纠错**：谱系墙文字重叠；双鼓判据把 S 形误判；归一化 P 与
  profiles 混用；如实记 identical_pairs；CSS 锚点 8px/6px 被强校验拦下；
  ab.TPL 无 #intro 改静态闸门条且补 id；单测 cls.c / tuple 断言写反
- 旧 6 器型 sha256 逐字节不变；B22 / B23、灵魂推论「先立后破、规范优先」、
  第 27 轮、规律 31；`tests/test_v31.py` 22 项；全套文档、HTML 汇报
  （新三方案）、Makefile `v31`/`verify-v31` 同步；**180 单测**

## v3.0 — 我创作形制 · 纹饰渐进 · AI 互相提升（阶段 22）
- 用户「直接去创作各种形制、丰富创作过程、纹饰慢慢丰富、借助 AI 互相提升」；
  按灵魂第 7 条不先问偏好；抓出 **B21 单向提升盲点**（v2.8 只有 AI→我）
- `src/form_grammar.py`：10 参数形制语法 → 30 点归一化剖面；
  **我原创 8 个器形**（天球/六棱胆/双鼓收腰/撇口观音/八方蒜头/束腰花觚/
  直筒锐肩罐/橄榄），每个带创作档案（代际/父形/参数/指导事件/修订/sha256）
- `src/v30_loop.py`：
  - 谱系底图交 AI 评议（4×2 网格）→ 逐格反推 → **比值口径**量化 4 条意见
    （最大腹径 0.40→0.46 / 口 0.61→0.48 / 足 0.61→0.52 / 收腰 0.065→0.003）
  - ① 回写参数 → **2 个 gen2 改良形制**（特意选确实违反意见的花觚/蒜头瓶）
  - ② **我把 4 条规则原文写进 v2 prompt** → AI 按我的约束画线稿 → 反推
    → **1 个 gen3 双向提升瓶**（1440 顶点）；prompt 演化链与容差口径进 manifest
- `src/motif_library.py`：六层 × 3 候选 = 18 个程序化纹样单元，
  **三轮渐进 6→9→12**，接缝比 1.1202 / 0.9126 / 1.0728 逐轮同判据实测；
  round2/round3 成为第 5、第 6 母本
- `src/build_3d_page_v30.py`：模板**三次强校验派生**（v2.6→v2.7→v2.9→v3.0），
  18 器型 / 6 母本 / ⑦ 形制谱系档 / ⑧ 纹饰渐进档，**全部在同一个可旋转 3D 单文件页**
- `src/v30_overview.py` 创作过程总览图；`src/verify_v30.py` 浏览器实开验收
- **六处自我纠错**：评议图归一化口径重复（rmax=198px 荒谬值）；
  gen2 选了已达标 parent 导致参数没真改；溯源 URL 进页面破坏零外链；
  验收脚本截断 prompt 造成假 FAILED；改文案误改 old_string 被强校验拦下；
  三代谱系图漏画 gen3
- 旧 6 器型 sha256 逐字节不变；B21 盲点、灵魂推论「互相提升必须是双向约束流」、
  第 26 轮、规律 30；`tests/test_v30.py` 20 项；全套文档、HTML 汇报（新三方案）、
  Makefile `v30`/`verify-v30` 同步；158 单测

## v2.9 — AI 生图创新沉回「拓扑线框可旋转 3D」主产物（阶段 21）
- 用户点名主产物「拓扑线框可旋转的 3D，再通过 AI 生图创新去丰富和落地」；
  抓出 **B20 成果旁挂盲点**：v2.7 素材页 / v2.8 谱系页都是独立页，
  gen4 母本没进 3D 贴图槽位、材质相只是并排位图、基因只影响长卷
- 新增 2 张 AI 成器象层渲染（gen4 长卷绕梅瓶 / 绕星棱六瓣瓶），
  落盘冻结 + 溯源四件套；平台标记展示层遮罩、原始图留证
- `src/fusion_3d.py`：4 母本（含 gen4 设计基因终代，接缝 0.8889）、
  5 材质相视觉参数、2 象层、gen4 六层带界 → 5 分带环
- `src/build_3d_page_fusion.py`：模板**二次强校验派生**（v2.6 TPL → v2.7 → v2.9），
  新增 ⑥ 象层对照 / P 材质实时切 / B 基因分带；象层档**自动对齐器型**
- `src/fusion_overview.py`：纯「象 vs 形」对照图（代码自绘，不交给生图）
- `src/verify_fusion.py`：chromium 实开 4 母本贴图解码、5 相釉色变化、
  分带环 480 顶点开关、象层/线框同型、拖拽像素变化、0 错误、零外链
- **五处自我纠错**：漏传 `max_dev_across_phases` 触发 15 次 pageerror；
  验收把相位循环首位当素坯造成假 FAILED；**象层梅瓶配水洗线框的口径错配**
  （改自动对齐 + 验收锁死 alignedKey）；遮罩单测判据方向写反（改验 std 抹平）；
  对照图线段元组格式混用
- 7 器型外壳 sha256 全部一致（材质相只改视觉层）；
  B20 盲点、灵魂推论「落地以用户点名的产物为裁判」、第 25 轮、规律 29
- `tests/test_fusion.py` 12 项；全套文档、HTML 汇报（新三方案）、
  Makefile `fusion`/`verify-fusion` 同步；138 单测

## v2.8 — AI 设计指导 ⇄ 设计基因回写：五代创造性闭环（阶段 20）
- 用户给方向性元指令「让 AI 生成能力与设计能力融合，不断吸收 AI 指导精进创造性」；
  按灵魂第 7 条不先问偏好，自指导落成可运行机制；选择写回 G31
- `src/design_genome.py`：设计基因组 7 字段（六层带界/每层墨量/周期/主色/分水/
  边缘复杂度/留白率），`extract_genome` 从 AI 图实测反推、`blend` 按权重回写、
  `render_from_genome` 参数化重绘；不改 v2.6 任何常量（临时改色后恢复，单测验证）
- `src/creative_loop.py`：`seed`（gen0-2）→ `bridge`（gen3 落盘）→ `evolve`（gen3-4）。
  终评基于**已吸收批评的 gen3**，闭环真的合上第二圈；
  5 代 / 5 次 AI 指导 / Δ 2.0659→1.8045（先发散后收敛）
- 3 张 AI 设计批评图（疏朗留白 / 节奏重排 / 终评收敛）落盘冻结，
  prompt/seed/sha256 可溯；3 张批评的层界意见确实互不相同
- `src/build_creative_page.py`：五代进化谱系单文件页（零外链）+ 代码自绘总览拼图；
  修 JS 多行字符串漏 `+` 导致 ASI 让文案只渲染第一段（浏览器验收抓出，单测没抓到）
- `src/verify_creative_page.py`：chromium 实开 5 代逐代切换全解码、3 批评图解码、
  轨迹表、诚实边界、0 错误
- **诚实边界**：逐代接缝比 1.1384/1.0593/1.0172/1.0017/0.8889 全在
  0.68–1.21，判据一个数没动；主色被 AI 图偏灰影响改为浅灰蓝也**不修正回去**，
  不挑顺眼的吸收；只承诺规则被改写与轨迹可复查，不宣称审美提升
- 停止权 `max_generations=4` + 出区间即停；B19 创造性空泛化盲点、
  灵魂推论「创造性也要被闭环化」、第 24 轮、规律 28
- `tests/test_creative_loop.py` 17 项；全套文档、HTML 汇报（新三方案）、
  Makefile `creative`/`verify-creative` 同步；126 单测

## v2.7 — AI 生图创新：第四类入口素材（阶段 19，灵魂第 8 条）
- 用户「用ai生图创新推进更多」→ 按灵魂第 7 条**不先问偏好**，自指导主动三轨，
  先出成果再用 HTML 汇报交回裁决；选择写回 `guidance.json`（G30）
- 新增 9 张 AI 生成图（`examples/ai_art/assets/`）：2 长卷 / 1 材质基准 /
  4 材质相 / 1 概念图 / 1 线稿，全部落盘冻结并记 prompt/seed/源 URL/gen_id/sha256
- `src/ai_art.py`：
  - `route_ai_raster()` 5 类角色分流；`provenance()` 溯源四件套 + 生成推断声明
  - `blue_layer()` 钴蓝色层分离（去灰水印 + 纹饰层独立）；`remove_watermark()` 遮罩
  - `_periodic_tile()` 列墨量自相关找周期 → AI 写意单元 → 8×253 程序等分平铺
  - `calibrate()` 扫描 30 组 (k,strength) 设计参数，判据区间不动；
    双接缝比如实记录（原卷 1.3184/8.3558 → 闭合 1.0656/0.8025）
  - `material_gallery()` 四相轮廓偏差量化（max 0.1294），不套 sha256 零偏差口径
  - `profile_from_lineart()` 1602 行外轮廓 → 30 点归一化剖面 → `registry_ai.json` 第 7 器型
- `src/build_3d_page_ai.py`：从 v2.6 模板**强校验精确替换派生**（缺片段抛错），
  新增 S 母本三切换 / ⑤ 材质相档 / 生成式器型；2 页零外链、内联 3 母本 + 4 相
- `src/verify_3d_page_ai.py`：chromium 实开 3 母本贴图解码、4 相解码、
  7 器型、生成式器型 1440 顶点、拖拽像素变化、0 错误
- 修 `wire3d_ab.build_all_ab` 硬编码读 v2.5 registry 导致新器型被静默丢弃；
  旧 6 器型 sha256 回归全绿
- `tests/test_ai_art.py` 15 项；新增 B17 生成即真实 / B18 跨模态不可复现盲点、
  灵魂第 8 条内核「生成即推断」、心智第 9 条纪律、第 23 轮、规律 27
- 全套文档、HTML 汇报（三方案）、Makefile `ai`/`verify-ai` 目标同步；109 单测

## v2.6 — A 内壁与构件实体化 ＋ B 纹饰上器 UV（用户「AB推进」）
- 用户同时选 A、B，**两套独立落地不折中**；选择写回 `guidance.json`（G29）与裁决历史
- `src/wire3d_ab.py`：
  - A：`inner_shell()` 由外壳剖面派生内壁 + 口沿连接环；`tubes()` 折线构件 →
    管状四边形网格；`sha_verts()` 前后比对证明外壳逐字节不变
  - B：六层程序纹带（口沿回纹/肩部蕉叶/如意云肩/腹部主纹/变形莲瓣/海水江崖足）、
    `close_seam()` 2048→2024 不缩回、`seam_ratio()` 仓库判据、
    `uv_for_model()` 弧长 UV + 2πr/H 反算画幅高、`png_data_uri()` 内联
  - 单元数整除 period=2024；三角波分水底；单元边界留白
- `examples/wire3d/registry_ab.json` + `gen_registry_ab.py`：只加开关，不改剖面/seg
- `src/build_3d_page_ab.py`：单文件零外链 7 页，四层开关 I/G/T/M、
  四档视图、贴图 mesh（UV 弧长）、内壁/管件淡线、单变量线框叠层
- `src/verify_3d_page_ab.py`：chromium 实开，四层开关真实生效、贴图 2024px 解码、
  拖拽像素变化、四档/器型切换、0 错误
- 交付：主页面 + 6 独立页、六层纹带 PNG（2024×1244）、含内壁三视 PDF（72 路径 / 0 文字对象）、6 OBJ
- `tests/test_wire3d_ab.py` 16 项：接缝标定、周期整除、UV 反算、sha256 单变量、
  推断结构按配置、零外链、浏览器报告
- **接缝比五次定位修正**：21.7264（不周期）→ 4.2766（分带左边框）→ 2.6514
  （淡化方向反）→ 0.0000（过度闭合）→ **1.0258**（按仓库判据标定 strength=0.20）
- 新增 B16 判据挪用盲点、第 22 轮迭代、规律 26；
  WORKFLOW 阶段 18 / SKILLS 22 / CHECKLIST / METACOGNITION / AGENT_MIND /
  GUIDANCE / REPORT / SELF_DIRECT / HTML 汇报同步

## v2.5 — 单源 3D 模型驱动可旋转三视（阶段 17）
- 引入 `q1z2q3-debug/zhiqi-shangxiang`（MIT，commit `4a68f07`）方法内核到
  `third_party/zhiqi_core/`：`profile.py`（35/45 点实测剖面、Catmull-Rom）、
  `mesh.py`（正 n 棱弧长补偿）、`page.py`（占位符强校验 / 零外链自检）、
  内联 `three.min.js`（MIT, r128）；`SOURCE.md` 注明来源、许可与口径继承
- 新增 `src/wire3d.py`：**几何只解一次** → 剖面采样（linear / catmull 显式配置）→
  回转/棱柱车削 → 拓扑四边形边 → 同一顶点集的正/侧/俯正交投影与展开 UV；
  闭合比（首末列差÷邻列中位差）、展开比（2πr/H）、三视一致性校核
- `examples/wire3d/registry.json`（6 器型：水洗/菩提壶/般若壶/梅瓶/葫芦/六棱）
  由 `gen_registry.py` 生成；实测剖面与图面推断分开标注
- `src/build_3d_page.py`：单文件零外链 HTML（三档仓库视图 + 新增三视档），
  内联 three.js 与全部模型数据；拖拽/触摸旋转、滚轮缩放、网格密度、红线、自转、
  V 键托碟、下载 PNG；`page.fill()` 强校验 + `offline_check()`（w3 命名空间按仓库口径放行）
- 交付：主页面 + 6 个独立单文件页、全路径 0 文字对象三视矢量 PDF（54 条路径）、
  6 个 OBJ 面网格（可导入 Blender）
- `src/verify_3d_page.py` + `examples/wire3d/browser_report.json`：chromium 实开验收，
  renderer/grid/bone 全在、拖拽像素变化、yaw 0.62→2.146、四档/器型切换、0 console 错误
- `tests/test_wire3d.py` 14 项：展开比复算（梅瓶 1.6467 / 葫芦 1.4765）、闭合区间、
  圆器三视 0 偏差、棱器如实记录、直线母线不弧化、零外链、浏览器报告
- 新增 B15 维度盲点、第 21 轮迭代、规律 25；WORKFLOW 阶段 17、SKILLS 21、
  METACOGNITION/AGENT_MIND/GUIDANCE/REPORT/CHECKLIST/HTML 汇报同步

## v2.4 — 新素材端到端：竖版三视图（第 20 轮）
- 新案例 `examples/teapot_portrait/`：般若自在烧壶 1440×1486 竖版三视图
- 阶段 14 插件真实调用：auto-router → `line_wire`；adaptive-judge → gates（≤1.0 / ≥0.97）+ 独立重测
- **B14 版式盲点**：`trace_lines.py` 新增 `regions` 任意矩形分区 + `region_names` /
  `region_subbands` 语义分层；未配置 regions 时旧横版行为不变（旧案例回归通过）
- 修分区评分缺陷：preview 默认 2048 宽，切片前须 resize 回参考图尺寸，
  否则分区 Chamfer 假性爆表（76–153px → 0.584/0.766/0.625）
- 三版真实成果：描摹版 0.641/0.9838（1999 折线 11 层）、红线版 0.644/0.9837、
  曲线化重绘版 **0.585/0.9861**（1335/1999 贝塞尔、veto 0）；全部通过插件 gates
- `examples/teapot_portrait/case_report.json` 记录路由、判据、gates 与三版指标；
  `docs/decision_report.html` 更新为三方案 + 新素材诊断段，裁决权交回用户
- `tests/test_portrait_case.py`：regions 通用化、旧 BANDS 不变、分区评分、插件 gates、三版交付物、HTML 反映案例
- 64 项单测全绿（`-W error::ResourceWarning`）；新增 B14 盲点、第 20 轮、规律 24、G27、补记十一

## v2.3 — 插件接入真实工作流（阶段 14/13 生产链路）
- 用户选择「接入工作流」写回 `guidance.json`（G26）与 `pending_decision.json` 裁决历史
- 新增 `src/workflow_plugins.py` 桥接器：经 `plugin_kit.call()` 动态调用三插件，
  `route_reference` / `judge_for` / `spectrum_plan` 三接入点，**失败自动降级**（同源内置兜底）
- `structure.build`：manifest 新增 `plugins`（entry_route/judge/per_region_judge）；
  插件 gates 真实参与 `plugin_gate_check`（3.0px 限，实测 2.0px 通过）
- `fourier.build`：`spectrum-router` 的 `per_path` 路由驱动 `is_line`，
  `enumerate(paths)` 对齐，内嵌判据降为最终兜底；manifest 新增 `plugin_routing`
- `make workflow-plugins` 调用级自检；`tests/test_workflow_integration.py` 含
  三接入点、无注册表降级、两 build 真调用、模拟插件整体失效回归
- 56 项单测全绿（`-W error::ResourceWarning`）；顺手修 `svg_kit.export` 裸 open 警告
- `make all` 纳入 `structure` 目标：全量回归真实覆盖阶段 14 生产链路，不漏掉接入点
- 新增盲点 B13 集成盲点、第 19 轮迭代记录、通用规律 23；
  WORKFLOW / SKILLS / CHECKLIST / METACOGNITION / AGENT_MIND / REPORT / README / GUIDANCE / SELF_DIRECT 同步
- HTML 汇报更新为「接入工作流 已落地」段 + 新一轮三方案，裁决历史保留 2 条

## v2.2 — 用户选择 A：提案落地（阶段 16 闭环）
- 选择写回 `guidance.json`（G25）与 `pending_decision.json`（decided → 新一轮 awaiting_user_choice + history）
- SP01/PP01 → `plugins/adaptive_judge.py`：3 类素材判据自适应、gates 带理由、三格分区裁判、换 3 组 Canny 参数独立重测
- SP02/PP02 → `src/spectrum_router.py` + `plugins/spectrum_router.py`：多边形恒等直通 / 曲线 DCT K=5、拓扑护栏
- SP03 → `src/guidance_compile.py`：一句指导自动编译为原则/算子/落地候选/status
- 3 插件按契约注册（validate + probe 全通过）；`plugins/proposals.json` 5/5 landed 并附 verification
- `skills.json` 增 S14/S15/M14 至 29 条；新增 `tests/test_proposals.py`；48 项单测全绿
- 自检抓出并修 4 个真缺陷：直通被谐波增益变形（115.7px→0）、filled_block 门槛放水（1e9→8.0px）、
  插件与 src 模块同名递归（改绝对路径 importlib）、历史快照断言过时 + `redraw.py` 裸 open 警告
- `decision_html.py` 新增「上一轮裁决：A 已落地」段与新一轮三方案；汇报选项全部带真实成果与代价
- `ITERATIONS.md` 第 18 轮、通用规律 21/22；`REPORT.md` 补记九；其余文档同步
- 第 5 个自我纠错：引擎 `breakthrough()` 原会把已 landed 提案覆盖回 proposed，破坏自身沉淀；
  现保留 landed 并只累加 `breakthrough_reruns`

## v2.1 — 迭代义务与决策前置（阶段 16）
- 灵魂新增**第 7 条内核「不达目的不罢休」**：未达标不宣告完成 / 卡住即突破 / 达标不空转的三态机
- 新增元裁决 **M-D 决策前置，人机协同** 与 **M-E HTML 为裁决载体**；冲突排序扩为 1>2>3>4>5>6>7 + 五条元裁决
- 新增 `src/decision_html.py`：读引擎状态/manifest/提案/指导语料，生成**自包含 HTML 汇报**
  （KPI、三套方案的真实成果与代价、可点选卡片、可复制回执、迭代状态、十维自评、沟通规则）
- 新增 `docs/decision_report.html` 与 `pending_decision.json`（awaiting_user_choice）；
  工作流新增**阶段 16 不可跳过闸门**
- 元认知扩到 O1–O15、盲点 B11 裁决盲点 / B12 空转盲点；技能扩到 26 条（M11/M12/M13）；
  指导语料扩到 24 条（G21–G24）；`GUIDANCE.md` 新增第六组
- `make decision` / `make all` 含汇报生成；Makefile、CHECKLIST、SELF_DIRECT.md、AGENT_MIND.md、
  PHILOSOPHY.md、REPORT.md、README.md、ITERATIONS.md 同步
- 统一过期表述（七条内核 / 26 条技能 / O1–O15 / 十一类缺陷）；历史轮次数字保留不改

## v2.0 — 心智层与自指导（阶段 15）
- 新增 `docs/AGENT_MIND.md`：五层心智结构、六个思维算子、七条纪律、九类心智缺陷、三条元裁决
- 新增 `docs/METACOGNITION.md`：12 个可执行元认知算子 O1–O12、B1–B10 盲点分类学、循环与满意定义
- 新增 `guidance.json`（20 条用户指导→原则/算子/落地资产/status）与 `docs/GUIDANCE.md`（五组抽象 + 升级对应表）
- 新增 `skills.json`（23 条技能：13 工程 / 7 认知 / 3 元，带契约）与 `src/plugin_kit.py` 插件契约/注册/自检
- 新增 `src/self_direct.py` 自指导引擎：10 维满意度、有限幂等动作集、单调护栏、停止判据、独立单测、突破模式
- 新增 `docs/SELF_DIRECT.md` 协议、`docs/SELF_DIRECT_REPORT.md` 报告、`self_direct_log.json` 日志、`tests/test_self_direct.py`
- 突破真实落地 `plugins/auto_router.py`（素材类型路由插件，2 个独立案例自检通过）；
  `plugins/proposals.json` 含 3 项技能提案 + 2 项插件提案（均 proposed，不算 landed）
- 实测：满意度 0.9000 → **1.0000**，10 轮动作 0 否决，外部单测通过；修「仅达标才突破」造成的死锁
- 工作流新增阶段 15；CHECKLIST / WORKFLOW / ITERATIONS / SKILLS / PHILOSOPHY / REPORT / README 同步
- 全量 `make all` 日志暴露 ResourceWarning（引擎/单测裸 open），按「校核器自身也要被调试」原则修复；
  `-W error::ResourceWarning` 下引擎与 30 项单测均干净通过

## v1.8 — 素材类型路由（阶段 14）
- 新增案例 `examples/hexvessel`：半透明磨砂玻璃六棱柱渲染三视图
- 新增 `src/structure.py`：Canny + Hough 角度吸附 + 轮廓外接框拟合 → 34 条参数化结构路径、11 语义层
- 新增 `split_judge` 裁判分层（规则几何 / 材质纹理，纹理占比 60.76% 单独记账）
- 新增 `geometry_score`：语义关键点 + **换 3 组 Canny 参数交叉验证**防自证（自拟合 0.0px、跨参数 2.0px）
- `fourier.py` 增加 `linearity` / 带长度门槛的 `piecewise_linear` 直通：修长直线端点收缩 24.8px、六边形低通变圆弧；茶壶回归 0.783（原 0.781）
- `tests/test_fourier.py` 扩到 11 项；全量 18 项单测 OK
- 工作流新增阶段 14 入口路由；SKILLS / PHILOSOPHY / CHECKLIST / ITERATIONS / REPORT 同步
- 如实声明：材质渐变、高光、花体字不可线框化，铭牌花体标用参数化星形近似

## v1.7 — 傅里叶矢量设计（阶段 13）
- 新增 `src/fourier.py`：弧长重采样 → DFT 描述子 / DCT-II 双基 → 低通与设计算子 → 曲线化重建 → 分层网格收敛
- 设计算子全部在频域：旋转 / 缩放 / 平移 / 镜像 / 指定阶谐波增益；`.fourier.json` 为可编辑设计源文件
- 科学工具落地：`scipy.fft`、帕塞瓦尔守恒校验、Lanczos/高斯窗、频谱累计能量、曲率带宽、参数预算—精度帕累托前沿
- 新增 `tests/test_fourier.py` 8 项数学不变量（守恒、全阶完美重建、变换等价、低通抑高频、等距采样）
- 修 3 个自身缺陷：旋转绕全局原点导致崩版（22.304）、系数预算统计与 `write_coeff` 耦合、窗函数迷信
- 实测：茶壶定稿 **0.781 / 98.92%**、22080 实参数（−15.4%）；小鹿 **0.750 / 97.71%**（−9.67%）
- 工作流新增阶段 13；CHECKLIST / SKILLS / PHILOSOPHY / ITERATIONS / REPORT 同步

## v1.6 — 跨品类复用：审核盲区修复与适用边界扩展
- 新增案例 `examples/deer`：卡通小鹿角色三视图（正/侧/背），完整跑通十一阶段
- **口径统一**：`score(extract_thresh=...)` 让评分与提取共用同一阈值；修掉历史"提取235、评分225"的跨口径比较
- **通用化**：`bands`/`centers`/`layer_mode=height`/`gates` 配置化；碎片基准与门槛基线改为相对/自动标定；消除茶壶硬编码
- 新增 `prune_skeleton()`：按骨架拓扑剪末端毛刺（support_ratio 对粗线骨架伪影失效的修复）
- 新增 `fillblocks.py`：含实心填充参考图的增强层——深蓝块独立轮廓化、剔除块内乱线、可一键隐藏
- `redraw.py` 扩展线宽网格并加入邻域精修；`verify.py` 兼容新分支
- 实测（threshold=230）：描摹 0.711 → 优化 0.765 → 重绘 0.765 → **增强 0.511 / 覆盖率 99.56%**
- 文档新增阶段 12、跨案例复用清单、第 13 轮与第 14 条通用规律

## v1.5 — 完全重绘：以已交付矢量为输入
- 新增 `redraw.py`：`read_svg` 读回层与路径 → RDP 预简化 → Catmull-Rom 三次贝塞尔 → 重新分层渲染 → 24 轮分层网格收敛
- **第三条输入来源**：几何来自本 kit 已交付 SVG；原图仅作量化裁判
- 修采样护栏：等步长切片漏掉整个线宽维度 → 改为按 `stroke_width` 分层抽样（目标 1.1943→1.0091）
- 归因纠错：俯视中心"碎弧"在来源折线版同样存在、局部过冲 0.0003 → 判定非曲线化伪影，不做无谓修复
- `verify.py` 兼容 `redraw_from_delivered_svg`；`WORKFLOW.md` 新增阶段 11；PHILOSOPHY / SKILLS / ITERATIONS 同步
- 实测：1803/2208 条路径曲线化（81.6%）、Chamfer 0.883、覆盖率 98.82%、线像素比 0.990；
  相对来源回放（0.845/98.84%）几乎无损，消除像素骨架阶梯

## v1.4 — 瑕疵审核闭环（常驻工作流阶段 10）
- 新增 `audit.py`：以原图掩膜支持率为裁判，量化伪影毛刺、路径碎片、线宽偏差、阶梯锯齿度、分区均衡
- 新增 `refine.py`：端点邻接拼接（距离 + 方向双条件）、二次简化、分层网格收敛、`veto` 相对基线硬门槛
- `verify.py` 增加 `defect_audit` 分支：线宽、支持率、路径下降率纳入机器验收；兼容 `direct_line_trace_refined`
- `WORKFLOW.md` 新增**阶段 10「审核→归因→优化→收敛→验收」常驻闭环**；CHECKLIST / PHILOSOPHY / SKILLS 同步
- 审核纠正了 v1.3 的误判：伪影毛刺为 0，真瑕疵是线宽与路径碎片
- 实测：路径 3806 → 2208（−42%）、中位长 7 → 19.38px、线像素比 1.555 → 1.016；
  Chamfer 0.845、覆盖率 98.84%（相对基线退化有界并显式记录）
- 文档新增第 11 轮（"代价也要审核"）与第 12 条通用规律

## v1.3 — 直接描摹路线（红线版）
- 新增 `trace_lines.py`：原图线像素 → 骨架化 → 节点间连续边追踪 → 折线简化 → 分层 stroke 矢量
- 修掉首版"交点处截断成碎点虚线"：改为按节点（deg≠2）切分完整边，并加 `stroke-linecap/linejoin=round`
- `verify.py` 增加 `direct_line_trace` 分支：把几何级精度（Chamfer ≤1.0、覆盖率 ≥98%）纳入机器验收
- 13 个语义层（三格 × 钮/盖/身/把/嘴），路径可改色；`line_color` 一行切换即得纯红线版
- 实测：Chamfer 5.616 → **0.737**、3px 覆盖率 72.9% → **99.06%**、三格差异 0.735/0.734/0.742
- 文档新增第 10 轮（中间量即答案）与第 11 条通用规律；两条路线并存的取舍说明

## v1.2 — 元认知闭环：差异量化、归因诊断、自动迭代
- 新增 `compare.py`：双向 Chamfer + 三格分区得分 + 3px 覆盖率 + 红/青差异热图；分区/水印坐标随图像尺寸缩放
- 新增 `diagnose.py`：构件锚点差值，把总分差归因到 config 字段
- 新增 `optimize.py`：随机坐标下降 + 贪心接受 + 半分辨率加速；加 `structural_guard` 防指标过拟合
- 新增 `report.py`：复刻精度报告（收敛曲线、最终差异、剩余偏差口径）
- `verify.py` 增加 `--ref` / `--chamfer-max`，把复刻精度纳入机器验收
- `build_wireframe.py` 支持 `front_overrides` 每格独立覆写（AI 图两格非全等）
- `wireframe.py` 修两处构件 bug：D 形把手斜端点闭合、锥台端口椭圆（`cap_k=1` 为圆）；新增经线/辐射线相位参数
- 迭代实测：Chamfer 7.81 → 6.464（归因定向修正）→ 5.616（护栏迭代 + 小步长精修）；3px 覆盖率 63.4% → 72.0%
- 文档新增第 8/9 轮（测量闭环、验收工具失灵）、第 9/10 条通用规律、十阶段流程

## v1.1 — 首次跨案例复用（茶壶线框三视图）
- 新增 `wireframe.py`：`arc_profile()` 椭圆弧母线（支持上下非对称曲率、clip_r）、`smooth_profile()` 余弦插值、`tube` 斜锥台、`d_handle` C/D 形把手、`top_radial_grid` 俯视辐射网格、`ellipse_band` 盖沿
- 新增 `build_wireframe.py` 配置驱动纯线框构建器；新增 `examples/teapot/`
- `verify.py` 增加 wireframe 分支：无基准无标注时校核版式锚点（三格等距、正视/俯视最大半径一致、主圆声明值存在）
- **修掉隐式假设**："直线边缘"降级为案例特定选择；参数化不等于强制直线，母线形态由参考图决定
- README / PHILOSOPHY / SKILLS / ITERATIONS 同步更新；Makefile 增加 teapot 目标

## v1.0 — 校核闭环与工程化
- 分层 Canvas：标注层可整体开关，`--no-dims` 一刀切
- 新增 `manifest.json`：文字转路径后仍可审计全部尺寸数值
- 新增 `verify.py`：PDF 文字对象 / 矢量路径 / 主轮廓半径 / 闭合性 / 单源一致性硬门槛
- 校核与单测调试中修掉四处自身缺陷：端点余量漏算、网格圆误判、"在 SVG 文本里搜数值"设计错误、`from_json` 不兼容完整 config
- 补齐 `PHILOSOPHY` / `WORKFLOW` / `SKILLS` / `ITERATIONS` / `CHECKLIST` 五份文档与单测

## v0.9 — 减法
- 清掉全部自加元素（角注、尺寸体系、基准表、引出标注、CL 标记）
- 只保留参考图上实际存在的元素

## v0.8 — 基准可替换
- `anchor_mm` / `anchor_px` 成为唯一可变基准，全图标注自动重算
- 支持以「最大半径 200mm」重定标

## v0.7 — 单一数据源
- 抽出 `Spec`，三视图几何与全部标注同源
- 俯视半径改为与正视母线端点同源，消除正视/俯视最大径冲突
- 俯视标注改为等值引用

## v0.6 — 回退与纠错
- 回退 v0.5 因基准算错而改坏的数值
- 修正原图误标：250 → 158、200 → 470（按 s = 1.000）

## v0.5 — 首次一致性校核
- 查出尺寸链不闭合、同特征双值、换算前提矛盾
- ⚠️ 本版基准取错（1.006，应为 1.000），已由 v0.6 回退

## v0.4 — 全尺寸标注
- 尺寸链、引出线、箭头、底衬、等值说明体系

## v0.3 — 直线边缘
- 母线严格线性插值，残差 12px → 0.5px
- 新增边缘直线度校核

## v0.2 — 1:1 复刻
- 参考图锚点实测、题字逐笔描摹

## v0.1 — 可交付性
- 文字转轮廓路径，PDF 0 文字对象
- SVG / PDF / PNG 三件套

## v4.0 · 继续推进 AB（双轨独立落地）

- A：14 项非构件类 caveat 逐项裁决 → 6 件真实环线构件 + 8 条口径闭合；
  77 件外壳 verts sha256 逐点不变（单变量机器可证）
- B：16 族单文件零外链矢量三视册、77 件三联 SVG、UV 弧长对照
  Δ 0.0001–0.23644（75 适用 + meiping/gourd 2 件实测剖面轨不适用）
- A 成果以赭色叠加回流 B 的族谱册，站点导航接入；`verify_v40` 19 项闸门全绿
- 新增 `tests/test_v40.py` 11 项；chromium 7 页实开 0 console 错误
- 修 B55（全谱默认套参数化剖面）/ B56（叠加层归一不同源）
- 决策卡新一轮：A 构件上主 3D 页（推荐）/ B 族谱册工程化导出 / C 冷存与第三批卷目收口


## v4.1 · A 构件上主 3D 页

- 第十三次强校验派生：6 组构件环以 `ring_edges` 附加层进入
  30.52 MB 单文件零外链 3D 主页；77 件外壳 verts 逐点不变
- R 键 / 按钮开关在 3D、三视、线稿同步生效；⑲ 构件环档 + U 键
- `verify_v41` 18 项闸门全绿、`test_v41.py` 6 项；
  chromium 实开 R 增减 / yaw 0.62→1.28 / 三视赭色 1191→0 / 0 console 错误
- 修 B58（指纹只算 6 件比 77 件台账）、B59（声明行丢 renderer，initGL 崩溃）
- 决策卡新一轮：A 族谱册工程化导出（推荐）/ B 构件环实测化 / C 冷存与第三批卷目收口


## v4.2 · 继续 A · 族谱册工程化导出

- 16 张独立可分发的 SVG 矢量工程图（77 件 / 815 polyline / 426 KB），
  逐件三联三视 + 展开比/画幅/棱数/UVΔ/接缝/caveat 工程标注
- `docs/engineering.html` 索引 + 门户/族谱索引导航；口径另立（独立文件非单文件页）
- `verify_v42` 21 项闸门全绿、`test_v42.py` 7 项；chromium 实开 0 console 错误
- 修 B61（命名空间误判外链）、B62（文案字面 URL）、B63（gitignore 放行链滞后）
- 决策卡新一轮：A 构件环实测化（推荐）/ B 工程图尺寸体系深化 /
  C 冷存与第三批卷目口径收口


## v4.3 · AB 双轨独立落地

- A：来源审计如实登记 6 件无实测源；锚点从全域常数升级为逐件可证约束
  （公式 / 输入 / sha 落盘）；三处产物同步，77 件外壳 verts 逐点不变
- B：77 件尺寸台账、825 条弧长不等距刻度、16 张 SVG 尺寸带、
  `engineering_dims.html` 打印版索引；polyline 预算 815 不变
- `verify_v43a` 16 项 + `verify_v43b` 17 项闸门全绿、`test_v43.py` 9 项；
  chromium 实开 0 console 错误
- 修 B64（折沿锚点几何失控）/ B65（边界不贴合外翻语义）/
  B66（rect 参数不匹配）/ B67（断言链向自身）
- 决策卡新一轮：A 尺寸体系回流主 3D 页（推荐）/ B 实测源缺口清单化 /
  C 冷存与第三批卷目口径收口


## v4.4 · A 尺寸体系回流主 3D 页

- 第十四次强校验派生：77 件尺寸台账与 825 条弧长不等距刻度作为
  `DATA.dims` 进入 30.54 MB 单文件主 3D 页；新增 ⑳ 尺寸体系档 / V 键
- 打印版逐族实开：16 张 SVG chromium emulate print 生成 PDF、打印索引 @media print 复核
- `verify_v44` 18 项闸门全绿、`test_v44.py` 6 项、chromium 9 项实开断言 0 错误
- 77 件外壳 verts 与 6 件锚点构件环逐字节不变（单变量双证）
- 决策卡新一轮：A 实测源缺口清单化（推荐）/ B ⑳ 档交互深化 /
  C 冷存与第三批卷目口径收口


## v4.5 · 大佬审核与优化升级

- 独立评审轨 `v45_audit.py`：12 项机器可判定判据 + severity/finding
- 修前留档 1 critical（B68 裁决链 G42–G46 断链）+ 2 major
  （B69 重复 G37 未解释、B70 自指导缺裁决闭环维度）
- `decision_html.sync_history` 以 guidance.json 为唯一口径幂等增量同步；
  裁决历史 18→24 与快照同步；重复项加 note 存疑标注不伪造
- `self_direct` 升 11 维 `decision_journal` + A11 动作
- `verify_v45` 13 项闸门、`test_v45.py` 9 项、`docs/v45_audit.html` 审核汇报页
- 审核器自身 B71/B72/B73/B74/B76/B77 六处精确修，不放宽判据；
  B77 修外部单测 300s 超时导致的假阴性（改 UNIT_TEST_TIMEOUT=1200）
- 几何资产逐字节未动；不宣称审美提升
- 决策卡新一轮：A 审核常态化接入工作流（推荐）/ B 裁决链可视化 /
  C 冷存与第三批卷目口径收口


## v4.6 · 形制第三批 20 件新器皿

- 形制候选池审计 53 条 / 7 族（在册 77 件之外），按出处/可回转/不冲突筛 20 件
- 逐件 30 点剖面、2πr/H 展开比、零畸变画幅、caveat、sha256
- `registry_v46` 77 → 97 件九组；旧 77 件 profile 逐点不变
- 第十五次强校验派生：97 件进 37.00 MB 主 3D 页，
  新增 ㉑ 形制谱档 / J 键 / 第 9 器型组 / `DATA.gap3`
- ⑳ 尺寸档 fallback：新增件显示待扩、不伪造刻度
- `verify_v46` 22 项闸门、`test_v46.py` 8 项、chromium 12 项实开断言 0 错误；
  七道历史闸门回归全绿
- 自查 B80–B85（含 B81 替换 cases 静默丢附加层；
  B85 历史闸门版本硬编码导致 v4.6 升版后假失败）
- 下游深度体系仍 77 件口径，如实列 3 条待扩，不伪造同步、不宣称审美提升
- 决策卡新一轮：A 新 20 件下游体系对齐（推荐）/ B 审核常态化 /
  C 裁决链可视化


## v4.7 · 候选池闭合 + A 轨下游全谱对齐

- 候选池剩余 33 条全部落地，53 条全消化（v4.6 取 20 + 本轮 33）
- `registry_v47` 97 → 130 件十组；旧 97 件 profile 逐点不变
- A 轨下游体系一次性对齐：130 行全谱表 / 130 行尺寸台账 /
  1408 刻度 / 16 族矢量册 / 16 张工程图 SVG / 130 件站点谱系页
- **历史下游文件与 v4.6 发布态逐字节一致，旧判据不放宽**
- 第十六次强校验派生：130 件进 47.76 MB 主 3D 页，
  新增 ㉒ 候选池闭合档 / K 键 / 第 10 组；⑳ 档全器型出真刻度
- `verify_v47` 32 项闸门、`test_v47.py` 11 项、chromium 14 项实开断言 0 错误；
  八道历史闸门回归全绿
- 自查 B86–B92（含 B88 全谱表口径漂移致旧 77 行全漂、16 族塌成 8 族）
- 决策卡新一轮：A 审核常态化接入工作流（推荐）/ B 130 件工程图册深化 /
  C 新候选池再开一轮

## 线上可旋转 3D（v4.7 口径变更）

用户要求「线上可以看到旋转图」→ 47.76 MB 单文件零外链主 3D 页
以 `docs/v47_spin.html` 进 Pages 静态目录：
https://q1z2q3-debug.github.io/vector-replica-kit/v47_spin.html

- 130 器型十组、拖拽旋转、㉒ 候选池闭合档 / K 键、⑳ 尺寸真刻度
- 与 `out/v47/` 原页**逐字节相同**；冷存 Release 快照仍保留原路径，并存不覆盖
- 门户与口径卡加入口，文案如实提醒首次加载约 48 MB、手机流量
- 这是**明确的口径变更**（原惯例「大页不进 Pages」被用户指令覆盖），
  已写进 `docs/ITERATIONS.md` 第 44 轮与规律 49

## v4.7 收尾（完成未完成的）

- 全量 `make all` **EXIT=0**；权威单测 `Ran 384 tests in 1366.262s / OK`
  （`out/unit_tests_authoritative.json` 带 tests/ 指纹，self-direct 与 make test 复用）
- 修 B96（闸门 32→33 导致单测假失败）、B97（双重跑超时与 1200s 假阴性），
  清 7 处裸 open 的 ResourceWarning
- 贴回《制器尚象》全文后做 22 条终校核再校核：
  **D12 部分符合 → 符合**（仅冷存 Release 半条，有 7 个真实实体才升格；
  GB 级母本规模不适用仍如实标注）→ `符合 19 / 部分符合 3`，零待做
- 线上：spin_lite.html（0.85 MB 秒开旋转）、v47_spin.html（47.76 MB 完整 130 器型）
  均已进 Pages；冷存 `v-coldstore-v47` 6 资源在线

## 自评推进（v4.7 · O17 状态对账式缺口扫描）

- `make self-assessment` → `examples/v48/self_assessment.json`
  （10 项真实对账 / 输入指纹 / 空转比 5.83）与
  `docs/self_assessment.html`（可点选、可复制回执、零外链）
- 突破有效性以「指纹变化 + 真实新增资产」判定，空转如实记
  `breakthrough_effective=false`；修前台账另存 `self_assessment_before.json`
- 修 B100 判据饱和、B101 自指指纹、B102 接入性能反噬、B103 校核结果回写
- 新算子 O17、指导 G50、技能 M23；决策汇报与门户均加入口

## 继续推进（第 47 轮 · 审核常态化）

- 补齐 `v-coldstore-v48` 冷存（6 资源，sha `ecdc64fe…`）；统一 O16→O17 文案，修前证据保留
- 新增 `src/audit_gate.py` 挂进 `make all` 收尾：12 项独立评审常态重判 +
  权威单测 / O17 自评台账三方对账，findings 非零即停，`--self-test` 失败注入自检
- `out/audit_gate.json` / `audit_gate_history.json`；`tests/test_v49.py` 6 项；
  当前 #1 = 12 项全绿 / 0 findings
- 指导 G51、技能 M24、决策汇报与门户同步

## 外部取经（第 48 轮 · 不限于自有仓库）

- 审计 6 个外部开源仓库（许可 / commit / 处置）：采纳 2、取回未并入 3、仅评估 1
- 采纳 `mourner/simplify-js` (BSD-2) → `src/external_simplify.py`：
  **120 组 node 跨语言比对 0 偏差**，128 件剖面三档简化最佳 **15.0×**、0 违规
- 采纳 `jfromaniello/lathe` (MIT) → `src/watertight_audit.py`：
  **128/128 watertight、法线朝外**，本链第一次判网格闭合
- 修 B109 近亲复用盲点、B110 测量尺度自纠错；判据先声明后跑、一个数不放宽
- `make external-audit` 挂进 `make all`；`docs/external.html` 上线；
  `third_party/external/SOURCES.md` 与 `examples/v50/*.json` 可复查
- 指导 G52、技能 M25、门户与决策汇报同步

## aB 双轨（第 49 轮）

- A `src/external_gate.py` 挂进 `make all` 收尾：12+6 抽样真跑与台账对账、
  四方外部锚、findings 非零即停、`--self-test` 失败注入、单调历史；
  当前 #1 = 0 findings。修 B111「出报告 ≠ 闸门」
- B `docs/engineering_v51/` 16 张新版 + `engineering_v51.html` 130 件索引：
  RDP 简化轮廓对照层，**v47 图形层一字未动、新增 polyline 0**
- 修 B112 族字段具名回退；`tests/test_v51.py` 10 项；G53 / M26 同步
- 判据数值沿用第 48 轮、一个数不放宽；不新增器型、不宣称审美提升

## AB 第二轮（第 50 轮）

- A `src/gate_dashboard.py` → [gates.html](gates.html)：6 份报告对账、
  两道闸门单调历史折线、两道失败注入真跑、findings 非零即停；当前 0 findings
- B `src/v52_print_atlas.py`：130 行 × 12 列判据台账 CSV、
  16 张 chromium 实开打印 PDF、打印索引；v47/v51 图形层不动、0 新增 polyline
- `make gates-dashboard` / `make print-atlas` 挂进收尾；`tests/test_v52.py` 11 项；
  G54 / M27、门户与决策汇报同步；判据数值读既有台账、不放宽

## 象层专题（第 51 轮）

- 手绘「真言（咒）品茗杯」→ 2 张 [AI 象层与 3D 三视](zhenyan_cup.html)
  （同 seed 图生图、URL 只在 manifest、平台标记展示层遮罩）
- 30 点剖面 → 1440 顶点回转网格，展开比 2.1972 / 画幅 932 / 接缝 1.0000；
  正/侧/俯同源投影，铭文只作叠加层；单文件页 1.71 MB 零外链
- AI 把灰椭圆渲染成镂空孔、杯身略矮胖，均登记偏差不回写几何；
  **不并入 130 registry**
- `make zhenyan` 挂进收尾；`tests/test_v53.py` 15 项；G55 / M28 同步；
  B117 版式带偏验收器由 scrollIntoView 修

## 独立件轨（第 52 轮）

- 「独立件推进」立轨：[independent.html](independent.html) —— 不并入 130 registry，
  自带几何/象层/构件/三视/尺寸/溯源；INDEP-01 已立档，INDEP-02..08 留空不虚构
- 3 个独立构件层：5 条曲面铭文带（文字只作叠加说明层）、
  灰椭圆按草图补成逐点贴曲面的贴附 patch（**不是挖孔**）、
  同 verts 双实例并置；各自 sha256，外壳 verts 一字不动
- 旧页 `zhenyan_cup.html` 逐字节不变；`make independent` 挂进收尾；
  `tests/test_v54.py` 15 项；G56 / M29、门户与决策汇报同步；
  构件开关逐个单变量像素验收、0 console 错误

## 新项目 · 触感层（第 52 轮）

- 用户裁决「中间不是镂空，是一个手持弧型手感磨砂」→
  [手持弧型磨砂触感层专题](shouchi_matte.html)
- 2 张 AI 象层按裁决重出；外壳 1440 顶点与 v5.3 逐点一致、不挖孔
- 椭圆窗 θ±0.62 / v±0.19 内 2076 个确定性磨砂点、96 段赭色边界，
  T 键真实开关；三视赭色虚线标注「非镂空」；触感层不参与任何几何计算
- 被否稿不销毁：v5.3 页追加 supersedes 裁决条；
  `make shouchi`、`tests/test_v54.py` 15 项、G56 / M29 同步
- 自查 B121 失败注入改判、B122 幂等状态、B123 gitignore 放行链

## 拓扑三档（第 53 轮）

- 用户贴回 3 张线框/网格图 → [触感层拓扑三档](shouchi_topology.html)
- A 6 条 q 等深环 / B 1800 三角边（同顶点集）+2076 磨砂点 /
  C 10×48 弧面片 1488 边；1/2/3 键真实切换
- 外壳 1440 顶点与 v5.4 逐点一致，三档不参与任何几何计算，
  弧面片贴附曲面外侧非开孔；三视赭色虚线标注「非镂空」
- `make topology`、`tests/test_v55.py` 13 项、G57 / M30 同步；
  B125 manifest 计数过滤、B126 Makefile 接线被并行轨覆盖

## 分开回旋体（第 54 轮）

- 三视粗量测 → [19 个独立回转体](deer_parts.html)（头/身/四肢/耳/鹿角/脚/尾，7 组）
- 各 30 点剖面 × 48 环向列，刚体+各向同性缩放，
  z/x 双轴倾角多段串出鹿角弯钩；展开比 1.0053–4.7498、
  接缝比局部/世界皆 1.0000（变换前后不变）
- 总装三视 + 19 张部件角度册同源投影；4.93 MB 单文件页（7 组开关、0 console 错误）
- `make deer-parts`、`tests/test_v56.py` 14 项、G58 / M31 同步；
  B127 wheel 语法、B128 自查脚本坐标累加、B129 量化噪声

## 骨架锚定与修剪（第 55 轮）

- 19 部件装配参数改由三视图外接框 + PCA 主轴反推的
  [固定锚点表](deer_skeleton.html)驱动，生成器不再内联装配常数
- 剖面用部件局部 x 窗逐行半宽修剪（B131），分通道轮廓比对（B130），
  受限坐标下降精修后写回锚点表锁死
- 白组轮廓 MAE 29.533 → 14.945 px（改善 14.588）；
  接缝比局部/世界皆 1.0000，刚体口径不变
- `make skeleton`、`tests/test_v57.py` 16 项、G59 / M32 同步；
  B132 复用 3D 脚本时内联模型未换、B133 决策模板 % 冲突

## 自适应颗粒度与切割变形（第 56 轮）

- 按拓扑线图三种网格语言定判据：MAE 决定 rows、近方网格+弦高决定 seg，
  [逐件自适应骨架](deer_lod.html)（rows 30 达标 / seg 11 档 / 27360→63600 顶点）
- 椭圆窗切割变形：切中 3590 顶点、等深内凹，派生等深环/三角剖分/弧面片三层，
  3D 四档可切；派生层不回写外壳、不进几何判据
- 3D 与三视投影全部自适应 R/S；锚点 sha256 与 v57 逐件一致，
  接缝比 1.0000；白组 MAE 14.999 vs 14.945（Δ −0.054）
- `make lod`、`tests/test_v58.py` 16 项、G60 / M33 同步；
  B134 细化单调下限、B135 抽样行、B136 派生层线框密度

## 细化来设计（第 57 轮）

- 口径变更显式登记：切割变形由派生表现层升为**设计态实体几何**，
  [双态可切页](deer_refine.html)，基准态与 v58 逐点一致、历史页不销毁
- 剖面 v 维按二阶差分曲率非均匀加行（30→60、15/19 更优），
  等深环由切中数加密到 12 条；设计态 127200 顶点、实体切中 6745
- 平头/平底胶囊补两片端盖后 19/19 全过 watertight；
  接缝比仍 1.0000、rmax 变化 0.482％；
  白组 MAE 14.999 → 14.103 px（改善 0.896）
- `make refine-design`、`tests/test_v59.py` 14 项、G61 / M34 同步；
  B137 双态引用、B138 端盖、B139 % 模板、B140 q.min 尺子

## 纹饰谱上器（第 58 轮）

- 把《制器尚象》门户上器口径规模化接到 19 件设计态：
  [逐件零畸变画幅高与六层弧长 UV](deer_pattern.html)
- 展开比 1.0322–6.3623 / 画幅高 322–1984 px；
  单元数整除 seg 保证整圈相位；近方格子 109/114 带；
  回纹不上颈判据 0 件触发，如实登记
- 3264 单元 / 17860 纹饰线段贴附曲面外侧 1.006，
  不回写几何；设计态 verts 与 v59 逐点一致、接缝比 1.0000
- `make pattern-vessel`、`tests/test_v60.py` 15 项、G62 / M35 同步；
  B141 世界尺度陷阱、B142 恒真断言、B143 倾斜件尺子

## 鹿项目设计升级（第 59 轮）

- 把门户「方法与边界」真正用到 19 件设计态：
  [一型六相 · 四档可切页](deer_upgrade.html)
- 6 相材质共用同一份 verts、视角光线写死同一后缀；
  7 项锁定逐件点名（全部与 v59 一致）；渲染象层与线框形层分文件存
- 四阶段证据链 13 份实时 sha256；象层锚点 11 个（14909 px）
  RGB 阈值真实量测后贴附，176 条线段不回写几何
- `make design-upgrade`、`tests/test_v61.py` 15 项、G63 / M36 同步；
  B144 象层窗口尺子错（收敛为相对窗＋通道自适应）、
  B145 像素计数不证「六种」（补平均色差）
