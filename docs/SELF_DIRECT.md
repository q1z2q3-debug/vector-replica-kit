# 自指导推进协议

> 目标：把「深度思考 → 元认知 → 反思 → 突破」变成**不需要用户逐步指挥**的循环，
> 并且有明确的满意判据、停止判据与突破判据。实现：`src/self_direct.py`。

---

## 一、为什么需要协议

前十五轮里，每一轮升级几乎都由用户的一句话触发（见 `GUIDANCE.md`）。
这说明能力在增长，但**方向仍依赖外部指令**。自指导要解决的正是这一点：
把方向本身也编译进机制，让引擎读自己的状态、找自己的缺口、补自己的资产。

关键不是"自动跑很多轮"，而是**每一轮都必须有可指认的产出**，
且满意度是单调的、可复现的、能被外部校核反驳的。

---

## 二、循环定义

```
S0  读状态     guidance.json / skills.json / plugins/registry.json / docs / src / tests
S1  自评        satisfaction() → 10 维标量（不是心情）
S2  缺口        逐动作 verify，未通过者列为候选
S3  实施        apply 真实补齐资产（幂等、不覆盖已有高质量文档）
S4  校核        verify 再检查 + 单调护栏（下降即 veto 并记日志）
S5  停止        满意度 ≥0.95 且连续 2 轮无增益 → 退出动作循环
S6  外部校核    跑 unittest（自评与实测分开记录，禁止互相替代）
S7  突破        达标或连续无改进 → 生成新技能提案 + 落地新插件 + 自检
S8  沉淀        self_direct_log.json / SELF_DIRECT_REPORT.md / CHANGELOG / ITERATIONS
S9  裁决闸门    需要用户决定 → 先出方案与成果 → HTML 汇报 → 用户选择 → 回写指导
```

**S9 是 v2.1 新增的不可跳过闸门**（灵魂第 7 条 + M-D/M-E）：
达标之后"下一步走哪条"属于方向决策，agent 不擅自定，也不空手问偏好。

**S4 的单调护栏**对应 `PHILOSOPHY #5`：不接受"看起来更好"。
**S6 的分离记录**对应元裁决 M-B：未经独立重测的自评不算精度。

---

## 三、10 维满意度

| 维度 | 检查什么 | 证据 |
|---|---|---|
| guidance_coverage | 用户指导里 landed 且有落地资产的比例 | `guidance.json` |
| skill_landing | 技能注册表中已落实为资产的比例 | `skills.json` |
| verification | 校核/审核/差异裁判齐备 | `verify.py`/`audit.py`/`compare.py` |
| anti_self_proof | 存在跨参数独立重测 | `structure.py:geometry_score` |
| boundary_declaration | 文档含显式边界声明 | `AGENT_MIND.md`/`PHILOSOPHY.md` |
| reproducibility | Makefile/报告/变更日志 | 根目录与 docs |
| stop_criterion | 引擎有阈值与无改进退出 | `SATISFY_THRESHOLD`/`MAX_NO_GAIN` |
| breakthrough_criterion | 引擎有突破函数 | `def breakthrough` |
| plugin_contract | 契约 + 注册表 + 合法 spec | `plugin_kit.py`/`registry.json` |
| test_effectiveness | 单测数量与通过 | `tests/` + S6 实跑 |

满意阈值 **0.95**；单调不下降；连续 2 轮无增益即停止动作循环。

---

## 四、动作集的性质

`ACTIONS` 是**预定义、有限、可校验**的（当前 10 个），不是任意代码生成：
每个含 `id / dim / desc / verify / apply`。

- `apply` 幂等，只在缺失时补最小骨架，**不覆盖已有高质量文档**（忠实 / 减法）
- `verify` 是真实检查（文件存在、含关键标记、JSON 合法）
- 不能填出 `landed` 资产的动作不计入满意度（沉淀判据）
- 引擎**不会为了刷分自我膨胀**：满意度不升即记 no_gain，连续无增益就停

这是"自指导"与"自我放任"的分界线。

---

## 五、突破判据与产出

达标后（或未达标但连续无改进、存在结构性缺口时）进入突破模式：

1. **落地一个真实插件**：`plugins/auto_router.py`
   把 v1.8 阶段 14 里一次性写的「素材类型路由诊断」抽成可注册、可调用、可自检的能力单元。
2. **注册并自检**：`plugin_kit.register` + `probe`，两个已标注参考图必须分类正确。
3. **生成提案**：`plugins/proposals.json`
   技能提案 SP01–SP03（判据自适应适配器 / 拓扑保持的频域简化 / 指导增量编译），
   插件提案 PP01–PP02（adaptive_judge / spectrum_router）。
4. **提案状态为 `proposed`**，不算 landed；下一轮必须按契约实现并通过 health_check。

突破的价值判据：**组合现有技能去覆盖尚未覆盖的触发条件**，而非凭空造名词。
每条提案都写明 `composes`（组合了哪些已有技能/算子）与 `acceptance`（怎么算成）。

---

## 六、插件契约

`src/plugin_kit.py` 规定：spec 必含
`id / name / version / trigger / entry / provides / health_check / registered_at`；
插件模块必须导出 `run(**kwargs) -> dict`（含 status）与 `health_check(root) -> dict`（含 ok、cases）。

`call()` 用 importlib 动态加载，插件异常不会拖垮引擎；
`probe()` 用**独立案例**自检，而不是让插件自己报告自己没问题（防自证）。

---

## 六之二、决策前置（v2.1）

`src/decision_html.py` 是 S9 的实现：读引擎状态、manifest、提案、指导语料与插件自检，
生成**自包含 HTML**（`docs/decision_report.html`）：KPI、三套方案的成果/代价/推荐度、
可点选卡片与可复制回执、迭代状态、十维自评、沟通规则。
同时落 `pending_decision.json`（`status=awaiting_user_choice`）。

规则：
- 每个选项必须带**真实跑出的成果**与如实代价，数值来自 manifest / 引擎状态
- HTML 无外部依赖，手机可直接点开
- 用户选择写回 `guidance.json` 成为下一条自指导输入；未回写前本轮不计沉淀
- 未达标不宣告完成；卡住即突破；达标不空转（第 7 条内核三态机）

## 七、诚实边界

- 引擎是 **CLI**（`make self-direct` / 工作流收尾触发），不存在脱离执行的持续意识。
- 满意度是**项目内部自评**；Chamfer、覆盖率、跨参数偏差等 L1 实测值才是外部锚，分开记录。
- 提案不等于能力；`proposed` 未落地前不计入技能落地率。
- 10 维评分可能被"把检查项写齐"讨好，所以 S6 保留独立单测、S7 保留独立案例自检作为反驳通道。
- **达标不等于有权替用户决定方向**：S9 把裁决权交回用户，且要求先交出可比较的实物。
- **创新要先有判据，启动不等于虚报**（v3.2）：闸门解锁后先写
  机器可判定的「什么算创新」，再往谱系未占结构区搜索；
  「转在研」只是进受理队列留裁决，不等于升格成果；
  不采纳的意见连同数值证据留档，**不为「续跑成功」硬造下一代**。
  提取器/判据本身也会失灵，错误数据支撑正确结论最危险。
- **先立后破，规范优先**（v3.1）：用户给了先后就别跳阶段；
  「做完」要写成可判定的闸门，闸门打开也不等于顺手启动下一阶段；
  「重写经典」不等于原创。经典以约定形制规范为准，
  生成模型只证象、不立规；与规范冲突的意见要有**不采纳权**，
  被否稿另库存疑不销毁，象层缺位如实留白。
- **互相提升必须是双向约束流**（v3.0）：AI 意见回写我的参数，
  我提炼的规则也要写进 AI 的生成 prompt；只做前者是「我听 AI 的」。
  创作主体先分清，过程要像成品一样有档案、可逐代对照。
- **落地以用户点名的主产物为裁判**（v2.9）：每轮问
  「上一轮成果有没有回流到主链路」；独立新页不算落地；
  对照视图必须机器校验两侧同一对象。
- **创造性必须参数化才算被吸收**（v2.8）：抽象元指令翻译成
  「可回写基因 + 多代循环 + 停止权」；闭环要合第二圈（改完再交回 AI）；
  明确写出机器没证明什么，尤其不宣称审美提升。
- **生成即推断**（v2.7）：AI 产出必须溯源四件套 + 落盘冻结；
  写意交给模型、等分闭合交给程序；跨模态只量化偏差，
  不套确定性零偏差口径；生成物的逼真不是出处。
- **调设计参数 ≠ 改判据**（v2.6）：不达标先标定参数并留标定表，
  验收区间一个数不动；「完美值」也可能落在区间外。
- **维度也是可检验的入口假设**（v2.5）：三视图可由同一 3D 模型投影；
  「可旋转」须以真实浏览器渲染与拖拽像素变化为证，字符串存在不算。
- **自检通过不等于已集成**（v2.3）：插件/技能需出现在实际 build 调用栈；
  `make workflow-plugins` + manifest 证据 + 失效降级回归构成调用级反驳通道。

---

## 八、下一轮怎么继续

```
make self-direct                 # 重跑循环，检查满意度是否仍达标
python src/self_direct.py --rounds 12
cat plugins/proposals.json       # 挑一条 proposed，按契约实现
python -c "import sys; sys.path.insert(0,'src'); import plugin_kit; \
    print(plugin_kit.probe('.', 'auto-router'))"
```

实现提案后：更新 `skills.json`（新技能）、`plugins/registry.json`（新插件）、
`guidance.json`（若产生了新原则）、`ITERATIONS.md`（本轮暴露哪类盲点），
再跑一次引擎。**若本轮结束没有任何文件变化，按 `AGENT_MIND.md` 第七节：这轮没有发生过。**
