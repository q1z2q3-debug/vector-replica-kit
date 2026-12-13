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
