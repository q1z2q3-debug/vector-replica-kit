# BOOTSTRAP.md · 新聊天恢复入口

> 「永久保存沙盘，开新聊天也能看到」——本文件就是那个**入口**。
> 新会话里把仓库地址发出来（或直接说「按 BOOTSTRAP 恢复」），
> 助手读本文件即可从空目录回到 v3.9 完整可运行状态。

## 一眼可见（无需 clone）

**站点：https://q1z2q3-debug.github.io/vector-replica-kit/**
门户有状态数字，器型谱 77 件可搜索，决策汇报可点选。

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

## GitHub Pages 站点（已上线）

**https://q1z2q3-debug.github.io/vector-replica-kit/** ｜ 源 `main /docs`，build_type `legacy`，
最新构建 `status: built`（API 核验）。

- `index.html`：门户，6 个状态数字、10 条导航、口径如实说明
- `forms.html`：**77 器型谱**，数据直取 `examples/v36/forms/registry_v36.json`，
  可搜索 / 按 8 组与 16 族筛选，逐件展开比与零畸变画幅
- `decision_report.html`：自指导决策汇报，可点选复制回执
- `.nojekyll`：禁用 Jekyll，避免下划线文件与 md 被处理

由 `tools/mkdocs_site.py` 生成（站点由脚本生成、谱系由 registry 生成，
沿用参考站做法），**零外链、无 CDN**；chromium 本地实开两页、
搜索「僧帽」命中 1 件、碗杯盘族筛出 7 件、0 console 错误。

**B53 谱系分组交错**：registry 按轮次追加、组是交错的，
首版渲染出 10 个小标题 / 8 组；改按「组序 → key」排序后为 8 个，标题唯一。

**B54 环境域名策略**（B52 同族）：本沙箱直连
`q1z2q3-debug.github.io` 返回 403 `No policy rule matched the request`，
连参考站同样 403 —— 是出站策略，不是 Pages 没起来。
改用独立取回通道核验：门户 / 器型谱 / 决策汇报三页内容均正确在线。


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
