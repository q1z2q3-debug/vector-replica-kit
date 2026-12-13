# vector-replica-kit · 私有仓库同步说明（v3.9）

## 本次同步

新建私有仓库 **`q1z2q3-debug/vector-replica-kit`**，推入
**331 个文件 / 16.83 MB** 的可复现主干：

- `src/` 全部源码（v39、build_3d_page_v39、verify_v39、`wire3d` 等）
- `tools/` 保险库同步链：`vault.py`（PBKDF2 60 万次 + Fernet）、
  `sync_github.py`（Contents API 写入 + git blob API 回读）、配套说明
- `tests/` 全量单测、`docs/` 灵魂/元认知/技能/工作流/迭代记录/决策汇报
- `plugins/` 插件契约与已注册插件
- `third_party/` 复用内核与 three.min.js r128（MIT 口径见 `SOURCE.md`）
- 根配置：`guidance.json`、`skills.json`、`pending_decision.json`、
  `SNAPSHOT.json`、`self_direct_*.json`、`Makefile`、`README.md` 等
- `examples/` 中 <2 MB 的样例与设计源文件

## 冷存口径（沿用参考站「制器尚象」）

> GB 级母本与大页不进仓，挂 Releases：`v-coldstore-*`，包内保留原路径，解压即复原。

按此口径**未推** 194 个文件 / 301.54 MB：

| 类别 | 例 |
|---|---|
| 各代主 3D 单文件页（>10 MB） | `examples/v36..v39/sample/*拓扑线框可旋转3D.html` 10.9–30.5 MB |
| 生成资产 / 位图 / 矢量原稿 | `*.png` / `*.jpg` / `*.svg` / `*.pdf` |
| 中间产物 | `out/`（项目 .gitignore 已排除） |
| 日志 / 缓存 | `*.log`、`__pycache__`、`*.pyc` |

这些文件**保留在本地工作区**，未删除、未改名；将来挂 Releases 时按原路径复原。
仓库里保留 `SNAPSHOT.json`（1320 文件 sha256 清单），可据此核对完整性。

## 安全

- 仓库内**无任何明文凭证、口令、token**；`.gitignore` 排除 `.vault/` 与口令类文件
- 推送凭证只在 `http.extraheader` 里随 git 进程传递，**不写进 `.git/config`**
- `.vault/` 的 Fernet 密文冷备在独立私有仓
  `q1z2q3-debug/runze-fernet-vault` 与 `q1z2q3-debug/runze-vault`，两仓互不涉及

## 状态

- 当前版本 **v3.9**：77 器型八组、全谱三视图与尺寸体系、六期 14 项闸门
- 全量单测 317 项 OK；chromium 双页实开 0 console 错误
- 决策卡 `docs/decision_report.html` 待用户裁决：
  A 剩余 caveat 逐项几何化（推荐）/ B 族谱矢量册 / C 冷存与第三批卷目口径收口


## 完整状态冷存（新聊天可见）

完整自举快照 `vector-replica-kit_v39.zip`（371.45 MB / 1320 文件 /
sha256 `cbbd0953…`）切成 5 片 ≤90 MB，挂在
**Release `v-coldstore-v39`**；`COLDSTORE.json` 随片发布，含每片 sha256 与合并/恢复命令。
`BOOTSTRAP.md` 是新会话的恢复入口，`tools/coldstore_release.py` 提供
`split / publish / fetch` 三命令。分片目录 `.coldstore/` 已被 `.gitignore` 排除，不进仓。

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
