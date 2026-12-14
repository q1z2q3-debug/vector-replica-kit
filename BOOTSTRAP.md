# BOOTSTRAP.md · 新聊天恢复入口

> 「永久保存沙盘，开新聊天也能看到」——本文件就是那个**入口**。
> 新会话里把仓库地址发出来（或直接说「按 BOOTSTRAP 恢复」），
> 助手读本文件即可从空目录回到 v3.9 完整可运行状态。

## 如实口径

**沙箱实例由平台管理，我不能承诺某个运行环境永远在线。**
永久保存的是**项目状态**：源码、77 器型八组、全谱三视图与尺寸体系、
30 卷长卷、工序轨、灵魂/元认知/技能/工作流、指导语料、裁决历史、
逐文件 sha256 清单与浏览器验收报告。

本仓库（`q1z2q3-debug/vector-replica-kit`，private）存**主干与状态指针**；
大页与生成资产按《制器尚象》冷存口径挂在
**Release `v-coldstore-v39`**，分片 ≤90 MB，包内保留原路径、解压即复原。

## 状态一眼可见

- `SNAPSHOT.json`：1320 文件 / 906137739 字节，逐文件 `path`/`size`/`sha256`
- `state`：kit v3.9、guidance 41 条、裁决历史 18 条、器型 77、
  pending `awaiting_user_choice`、22 条文档口径（符合 18 / 部分符合 4）
- `docs/decision_report.html`：当前待裁决三方案
- `SYNC.md`：推送范围与冷存口径；`RESTORE.md`：自举纪律

## 最短恢复（新聊天照抄）

```bash
git clone https://github.com/q1z2q3-debug/vector-replica-kit.git
cd vector-replica-kit
python3 src/snapshot.py check --zip <冷存包>     # 校验快照身份
python3 src/snapshot.py restore --zip <冷存包> --dest ./restored
cd restored && make all && make self-direct
```

冷存包取回（需 `GITHUB_TOKEN`，或浏览器直接下 Release 资源）：

```bash
python3 tools/coldstore_release.py fetch --tag v-coldstore-v39 \
  --out vector-replica-kit_v39.zip
sha256sum vector-replica-kit_v39.zip    # 与 Release 说明里的 digest 比对
```

`make all` 从源码重建全部产物，`make self-direct` 从 `guidance.json`
重新编译指导语料——**只拿到这个仓库＋冷存包，就能从空目录回到完整状态**，
不依赖任何历史沙箱。

## 三条纪律

- 一轮结束没有任何文件变化 = 这轮没有发生过（灵魂第七节）
- 满意度是内部自评；Chamfer / 覆盖率 / 接缝比 / 浏览器验收才是外部锚
- 提案不等于已落地，未过 health_check 前不算能力

## 取回限制（B52，如实）

Release **发布与清单核验成功**（6 个资源全在），但本沙箱执行
`coldstore_release.py fetch` 时，资产重定向到
`release-assets.githubusercontent.com` 被出站策略拒绝：
`403 {"title":"Request denied","detail":"No policy rule matched the request"}`。
这是**环境网络策略**，不是签名失效、不是 token 权限不足。

因此新聊天/新环境取冷存包的可靠路径是：
**浏览器登录 `q1z2q3-debug` → Release `v-coldstore-v39` → 下载 5 片**，
或换到放行该域名的环境再跑 `fetch`。
仓库主干（`SNAPSHOT.json` 1320 文件清单、`BOOTSTRAP.md`、源码与
`make all`）不依赖该域名，任何环境 clone 即可「看到」完整状态与恢复指令。

## 开源状态（公开）

`q1z2q3-debug/vector-replica-kit` 已由 private 改为 **public**，
License **MIT**（仓库内含 `LICENSE`）。匿名 GET 仓库首页返回 200，
任意新聊天/路人都能 clone 到主干与 `BOOTSTRAP.md`。

公开前全量审计：主干 271 文件逐字节扫过真实 token / 口令值 → **0 命中**
（唯一 `ghp_...` 是文档示例占位）；冷存快照 1320 项文本扫描同样 0 命中。
**Release `v-coldstore-v39` 随仓库一并公开**（371.5 MB / 6 资源），
其中包含各代大页与生成资产；两个 Fernet 密文仓
`runze-fernet-vault` / `runze-vault` **仍为 private**，密文与盐不在此公开仓库内。

`/data/inputs/pypi.txt` 的明文凭证从未进过任何仓库或快照，
但曾进入对话 —— 仍建议轮换三个 token。

## v4.0 · 继续推进 AB（站点与主干同步）

用户「继续推进AB」双轨独立落地，已同步到本仓库与 Pages：

- **A**：22 条 caveat → 已补 8 → **14 项逐项裁决**：6 件真实环线构件
  （盘口外翻 2 / 折沿 2 / 连座台面 1 / 中心承圈 1）+ 8 条口径闭合；
  77 件外壳 verts sha256 逐点一致
- **B**：**16 族单文件矢量三视册**（`docs/families/`）、77 件三联 SVG、
  UV 弧长Δ 0.0001–0.23644（75 适用 + `meiping`/`gourd` 2 件实测剖面轨不适用）
- A 的 6 组构件环以赭色叠加回流 B 的族谱册；`docs/families.html` 索引、
  门户导航、新一轮决策汇报已上线
- `verify_v40` **19 项闸门全绿**、`tests/test_v40.py` 11 项、
  chromium 7 页实开 0 console 错误
- 修 **B55**（全谱默认套参数化剖面）/ **B56**（叠加层归一不同源）/
  **B57**（站点条 https 字面破坏零外链断言）
- **如实边界**：构件环尚未进 31 MB 主 3D 页，列为下一轮推荐项 A；
  弧长口径差只记录，不宣称 UV 已统一

新一轮决策卡：**A 构件上主 3D 页（推荐）/ B 族谱册工程化导出 /
C 冷存与第三批卷目口径收口**。


## 当前冷存已升到 v4.0

完整自举快照 `vector-replica-kit_v40.zip`（389.66 MB / 1354 文件 /
sha256 `a06b4605…`）切成 5 片 ≤90 MB，挂在
**Release `v-coldstore-v40`**；`SNAPSHOT.json` 已同步为 v4.0（42 条指导）。
`v-coldstore-v39` 作为历史版本保留，不覆盖、不删除。
取回仍受 B54/B52 环境域名策略限制：浏览器登录 GitHub 下载 5 片最稳，
或换到放行 `release-assets.githubusercontent.com` 的环境跑 `fetch`。

## v4.1 · A 构件上主 3D 页（本轮）

用户「A」：把 v4.0 只停在台账/族谱册叠加层的 **6 组真实构件环**，
按 B20 纪律接回点名的**可旋转 3D 单文件主页**。

- **第十三次强校验派生**：`ring_edges` 附加层写进 DATA，
  30.52 MB 单文件零外链主页（较 v3.9 仅 +50 KB），
  **77 件外壳 verts 逐点一致**
- R 键 / 按钮在 3D、三视图、线稿三处同步；⑲ 构件环档 + U 键；
  clear3d 完整回收 ringObj
- `verify_v41` **18 项闸门全绿**、`test_v41.py` 6 项；
  chromium 实开 R 增减 / yaw 0.62→1.28 / 三视赭色 1191→0 / 0 console 错误
- 修 **B58**（指纹只算 6 件比 77 件台账）、**B59**（声明行丢
  renderer/scene/camera，initGL 抛 ReferenceError；
  静态片段全绿也抓不到，必须浏览器实开）
- **如实边界**：构件环是推断结构、不混入 1:1 复刻，不宣称审美提升；
  主 3D 大页按冷存口径不进 Pages 静态目录，
  `docs/v41_main.html` 是口径卡，完整页在 Release `v-coldstore-v41` 快照内

新一轮决策卡：**A 族谱册工程化导出（推荐）/ B 构件环实测化 /
C 冷存与第三批卷目口径收口**。

## 当前冷存已升到 v4.1

完整自举快照 `vector-replica-kit_v41.zip`（378.22 MB / 1361 文件 /
sha256 `3953a0a0…`）切成 5 片 ≤90 MB，挂 **Release `v-coldstore-v41`**；
`SNAPSHOT.json` 已同步为 v4.1（43 条指导，`kit_version` 由
`out/v41/v41.manifest.json` 读取，修 B60 状态摘要滞后）。
`v-coldstore-v39/v40` 作为历史版本保留，不覆盖、不删除。
v4.1 的 30.52 MB 主 3D 页按冷存口径在快照内原路径可取回，不进 Pages 静态目录。

## 当前冷存已升到 v4.2

完整自举快照 `vector-replica-kit_v42.zip`（378.39 MB / 1384 文件 /
sha256 `3bd365fc…`）切成 5 片 ≤90 MB，挂 **Release `v-coldstore-v42`**；
`SNAPSHOT.json` 已同步为 v4.2（44 条指导，`kit_version` 由
`out/v42/v42.manifest.json` 读取）。`v-coldstore-v39/v40/v41` 作为历史版本保留，
不覆盖、不删除。v4.2 的 16 张独立 SVG 工程图随主干进仓、可直接访问。

## v4.3 · AB 双轨独立落地（本轮）

用户「AB」：同时选中 A 构件环实测化与 B 工程图尺寸体系深化，独立落地、各自校核。

- **A 诚实实测化**：来源审计确认 6 件均无实物三视 / 权威剖面；
  用户贴来的《制器尚象》门户登记为**方法范例而非实测源**，
  如实 `measured=false`、不伪造实测。落地的是锚点升级：全域固定常数 →
  由该件 verts 逐行半径 / 高度反推的可证约束锚点（公式 / 输入 / sha 落盘），
  三处产物 sha 同步、77 件外壳 verts 逐点不变
- **B 尺寸体系深化**：77 件尺寸台账（直径 / 器高反推 / 画幅）、
  **825 条弧长不等距刻度**、16 张 SVG 尺寸带（不新增 polyline，815 预算不变）、
  `engineering_dims.html` 打印版索引；尺寸线按该件自身极值归一、不跨件等比，
  2 件实测剖面轨标「不适用」不伪造刻度
- `verify_v43a` **16 项** + `verify_v43b` **17 项**闸门全绿、`test_v43.py` 9 项、
  历史 v40/v41/v42 闸门回归全绿；chromium 实开 0 console 错误
- 修 **B64**（折沿锚点几何失控）/ **B65**（边界不贴合外翻语义）/
  **B66**（rect 参数不匹配）/ **B67**（断言链向自身）
- **如实边界**：仍是推断结构，不宣称实测化完成、不宣称 UV 已统一、
  不宣称审美提升

新一轮决策卡：**A 尺寸体系回流主 3D 页（推荐）/ B 实测源缺口清单化 /
C 冷存与第三批卷目口径收口**。

## 当前冷存已升到 v4.3

完整自举快照 `vector-replica-kit_v43.zip`（385.12 MB / 1398 文件 /
sha256 `8bd1d01a…`）切成 5 片 ≤90 MB，挂 **Release `v-coldstore-v43`**；
`SNAPSHOT.json` 已同步为 v4.3（45 条指导，`kit_version` 由
`out/v43/v43b.manifest.json` 读取）。`v-coldstore-v39/v40/v41/v42` 作为历史版本保留，
不覆盖、不删除。v4.3 主 3D 页按冷存口径在快照内原路径可取回，不进 Pages 静态目录；
16 张带尺寸带的 SVG 工程图与打印版索引随主干进仓、可直接访问。

## v4.4 · A 尺寸体系回流主 3D 页（本轮）

用户「A」：把 v4.3 B 轨的独立 SVG 可量标注，按 B20 纪律接回点名的
**30.54 MB 单文件零外链可旋转 3D 主页**。

- **第十四次强校验派生**：`DATA.dims` 挂 77 件尺寸台账、
  **825 条弧长不等距刻度**、16 族概览；新增 **⑳ 尺寸体系档 / V 键**，
  按当前器型画直径尺寸线 / 器高反推 / 不等距刻度与口径声明
- **打印版逐族实开**：16 张 SVG 逐一 chromium emulate print 生成 PDF，
  打印索引 @media print 复核（nav 隐藏、16 卡保留）
- `verify_v44` **18 项闸门全绿**、`test_v44.py` 6 项、
  chromium **9 项实开断言**（⑳ 档 23570 像素 / 不适用件零刻度 /
  R 开关回归 / 16 张 PDF）、0 console 错误
- **单变量双证**：77 件外壳 verts 与 v3.9 逐点一致、
  6 件锚点构件环逐字节一致；页面较 v4.3 仅 +25.9 KB
- **如实边界**：标注深化不改几何、不跨件等比、2 件不适用不伪造；
  不宣称 UV 已统一、不宣称审美提升。主 3D 大页按冷存口径不进 Pages 静态目录，
  `docs/v44_dims.html` 是口径卡，完整页在 Release `v-coldstore-v44` 快照内

新一轮决策卡：**A 实测源缺口清单化（推荐）/ B ⑳ 档交互深化 /
C 冷存与第三批卷目口径收口**。

## 当前冷存已升到 v4.4

完整自举快照 `vector-replica-kit_v44.zip`（391.80 MB / 1408 文件 /
sha256 `d6638393…`）切成 5 片 ≤90 MB，挂 **Release `v-coldstore-v44`**；
`SNAPSHOT.json` 已同步为 v4.4（46 条指导，`kit_version` 由
`out/v44/v44.manifest.json` 读取）。`v-coldstore-v39/v40/v41/v42/v43` 作为历史版本保留，
不覆盖、不删除。v4.4 的 30.54 MB 主 3D 页与浏览器实开报告按冷存口径在快照内
原路径可取回，不进 Pages 静态目录；`docs/v44_dims.html` 是口径卡。

## v4.5 · 大佬审核与优化升级（本轮）

用户「先检查一下这个项目，请大佬审核和优化，升级」→
**12 项机器可判定判据**的独立评审轨（`src/v45_audit.py`），
修前报告按「被否的稿不销毁」留档、修后报告作为升级目标函数。

- 修前抓出 **1 critical + 2 major**：
  **B68** 裁决链断链（G42–G46 五次裁决进了 guidance.json 却没进
  pending.history / SNAPSHOT，旧兜底只在空历史触发）；
  **B69** 两条 G37 重复记账无解释；
  **B70** 自指导 10 维缺「裁决闭环」维度，引擎永远发现不了 B68
- 三项全修：`sync_history` 以 guidance.json 为唯一口径幂等增量同步；
  重复项加 note 存疑标注不删不伪造；自指导升 **11 维**并加 A11 动作
- 裁决历史 **18 → 24** 与 `SNAPSHOT.decision_history` 同步；
  修后 **0 findings**、`verify_v45` **13 项闸门全绿**、
  六道历史闸门回归全绿
- 审核器自身 **B71/B72/B73/B74/B76** 五处误判精确修；
  B74 是「EXIT=0 但静默不记账」，靠查 generated_at 抓出
- `docs/v45_audit.html` 审核汇报页（从报告生成）已上线
- **如实边界**：本轮不新增器型、不改画质、几何资产逐字节未动、
  不宣称审美提升；升级的是元认知与记账链的可判定性

新一轮决策卡：**A 审核常态化接入工作流（推荐）/ B 裁决链可视化 /
C 冷存与第三批卷目口径收口**。

## v4.6 · 形制第三批 20 件新器皿（本轮）

用户「形制，器皿上还有哪些可以推进的？继续推 20 个新器皿」→
**53 条 / 7 族候选池审计**（在册 77 件之外的常见器型逐族列全），
按有出处 / 可回转可棱 / key 不冲突筛出 **20 件**：

- 瓶类 5（摇铃尊、苹果尊、马蹄尊、菊瓣瓶、净瓶·军持）
- 缸罐类 3（天字罐、莲子罐、壮罐）
- 尊觚类 2（无挡尊、簋式炉）· 壶类 3（鸡冠壶、穿带壶、多穆壶）
- 碗杯盘类 4（葵口碗、宫碗、卧足碗、攒盘）
- 棱器类 2（六棱花觚、八方葫芦瓶）· 杂器类 1（帽筒）

每件带年代出处、30 点剖面、2πr/H 展开比、零畸变画幅、caveat、sha256。
`registry_v46` **77 → 97 件九组**；**第十五次强校验派生**把 97 件
接进 37.00 MB 单文件可旋转主 3D 页，新增 ㉑ 形制谱档 / J 键。
`verify_v46` **22 项闸门全绿**、8 项单测、chromium **12 项实开断言**
（97 按钮 / ㉑ 档 45052 像素 / 拖拽 yaw 0.62→1.58 / R 回归）、0 console 错误。
**旧 77 件 verts、6 件构件环、77 行尺寸台账逐字节不变**；七道历史闸门回归全绿。
自查 B80–B84，其中 B81 是替换 cases 静默丢构件环附加层。
**如实边界**：生成推断剖面非实测；下游尺寸台账 / 族谱册 / 工程图
仍 77 件口径，不伪造同步；不宣称审美提升。

新一轮决策卡：**A 新 20 件下游体系对齐（推荐）/ B 审核常态化接入工作流 /
C 裁决链可视化**。

## v4.7 · 候选池闭合 + A 轨下游全谱对齐（本轮）

用户「A继续推进候选」→ 把决策卡 A 与候选池合并跑：
**53 条候选池全闭合**（v4.6 取 20 + 本轮 33），
**130 器型十组 / 16 族**。

落地 33 件：瓶 6（包袱瓶、多管瓶、象腿瓶、弦纹瓶、转心瓶、交泰瓶）、
缸罐 4（蟋蟀罐、鸟食罐、茶叶罐、月牙罐）、
尊觚 4（出戟觚、三足炉、筒式炉、鼎式炉）、
壶 4（贲巴壶、凤首壶、扁壶/背壶、龙首壶）、
碗杯盘 6（罗汉碗、折腰碗、莲子碗、高足盘、爵杯、茶盏/建盏）、
棱器 3（葵口棱盘、六方花盆、八方洗）、
杂器 6（瓷枕/脉枕、砚滴/水丞、印盒、笔洗、绣墩、水仙盆）。

**A 轨一次性对齐到 130 件**：130 行全谱三视图表 / 130 行尺寸台账 /
**1408 条弧长不等距刻度** / 16 族矢量册 / 16 张独立工程图 SVG /
130 件站点谱系页。**历史下游文件与 v4.6 发布态逐字节一致，旧判据不放宽**。

第十六次强校验派生把 130 件接进 **47.76 MB 单文件可旋转主 3D 页**，
新增 ㉒ 候选池闭合档 / K 键；⑳ 尺寸档全器型出真刻度，
2 件实测轨标不适用，fallback 升级为显式缺件报错。

`verify_v47` **32 项闸门全绿**、11 项单测、chromium **14 项实开断言**
（130 按钮 / 10 组头 / ㉒ 档 37112 像素 / 拖拽 yaw 0.62→1.58 / R 回归）、
0 console 错误；八道历史闸门回归全绿。
**旧 97 件 verts、6 件构件环逐字节不变**。自查 B86–B92。

**如实边界**：生成推断剖面非实测；非回转器只立回转主体并逐件标 caveat；
不宣称 UV 已统一、不宣称审美提升。

新一轮决策卡：**A 审核常态化接入工作流（推荐）/ B 130 件工程图册深化 /
C 新候选池再开一轮**。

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
