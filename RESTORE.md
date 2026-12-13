# RESTORE.md · 永久保存与自举恢复

> 对应用户指令「永久保存沙箱永久使用」

## 如实口径（先说边界）

**沙箱实例本身的生命周期由平台决定，我无法承诺某个运行环境永远在线。**
能永久保存、永久使用的是**项目状态**：
源码、53 器型档案、30 卷长卷、工序轨、文档、裁决历史、
工作流、指导语料（`guidance.json`）、决策回执（`pending_decision.json`）、
元认知与灵魂文档——全部装进一份带逐文件 sha256 清单的自举快照。

沿用《制器尚象》冷存口径：**包内保留原路径，解压即复原**；
「存疑被否的稿不销毁」→ 快照里同样保留，不清理、不覆盖、不合并。

## 最短自举路径

```bash
# 1) 校验快照身份与状态
python3 tools/coldstore_release.py fetch --tag v-coldstore-v39 \
  --out vector-replica-kit_v39.zip
python3 src/snapshot.py check --zip vector-replica-kit_v39.zip

# 2) 解压并逐项校验 sha256
python3 src/snapshot.py restore --zip vector-replica-kit_v39.zip --dest ./restored
# → restore passed，输出 RESTORE_REPORT.json

# 3) 恢复全部校核与自指导
cd ./restored && make all && make self-direct
```

`make all` 会从源码重建全部产物；`make self-direct` 让元认知引擎从
`guidance.json` 重新编译指导语料。所以**即使只拿到这个 zip，
也能从空目录回到完整可运行状态**，不依赖任何历史沙箱。

## 生成新快照

```bash
make snapshot                      # 完整自举快照（v39 为 371.45 MB / 1320 文件）
python3 src/snapshot.py make --out /your/path/xxx.zip
```

`SNAPSHOT.json` 会同时落在项目根与 zip 内，含：
- `file_count` / `total_bytes`
- 逐文件 `path` / `size` / `sha256`
- `state`：guidance 版本与条数、裁决历史长度、kit 版本、器型总数、
  22 条文档口径判定，以及「内部自评与外部锚分开」声明

## 纪律

- **一轮结束没有任何文件变化 = 这轮没有发生过**（灵魂第七节）
- 快照是**状态**，不是"意识"；自指导需 `make self-direct` 或工作流收尾触发
- 满意度是内部自评；Chamfer／覆盖／接缝比／跨参数偏差／浏览器验收才是外部锚
- 提案不等于已落地，未过 health_check 前不算能力
- 每次升级先跑 `make all` 再 `make snapshot`，让快照里的清单与真实产物一致

## 新聊天入口

`BOOTSTRAP.md` 是给**新会话**的最短恢复卡：状态一眼可见、冷存包取回命令、
从空目录回到 `make all && make self-direct` 的完整路径。
沙箱实例不永久，永久的是这份状态与仓库＋Release 冷存。

## 工作流位置

阶段 17「永久保存与自举」（收尾执行）：
`make all` → `make self-direct` → `make snapshot` → `restore` 抽样校验 →
更新 `docs/ITERATIONS.md` 与 `guidance.json`。


## 当前冷存已升到 v4.0

完整自举快照 `vector-replica-kit_v40.zip`（389.66 MB / 1354 文件 /
sha256 `a06b4605…`）切成 5 片 ≤90 MB，挂在
**Release `v-coldstore-v40`**；`SNAPSHOT.json` 已同步为 v4.0（42 条指导）。
`v-coldstore-v39` 作为历史版本保留，不覆盖、不删除。
取回仍受 B54/B52 环境域名策略限制：浏览器登录 GitHub 下载 5 片最稳，
或换到放行 `release-assets.githubusercontent.com` 的环境跑 `fetch`。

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

## 当前冷存已升到 v4.3

完整自举快照 `vector-replica-kit_v43.zip`（385.12 MB / 1398 文件 /
sha256 `8bd1d01a…`）切成 5 片 ≤90 MB，挂 **Release `v-coldstore-v43`**；
`SNAPSHOT.json` 已同步为 v4.3（45 条指导，`kit_version` 由
`out/v43/v43b.manifest.json` 读取）。`v-coldstore-v39/v40/v41/v42` 作为历史版本保留，
不覆盖、不删除。v4.3 主 3D 页按冷存口径在快照内原路径可取回，不进 Pages 静态目录；
16 张带尺寸带的 SVG 工程图与打印版索引随主干进仓、可直接访问。

## 当前冷存已升到 v4.4

完整自举快照 `vector-replica-kit_v44.zip`（391.80 MB / 1408 文件 /
sha256 `d6638393…`）切成 5 片 ≤90 MB，挂 **Release `v-coldstore-v44`**；
`SNAPSHOT.json` 已同步为 v4.4（46 条指导，`kit_version` 由
`out/v44/v44.manifest.json` 读取）。`v-coldstore-v39/v40/v41/v42/v43` 作为历史版本保留，
不覆盖、不删除。v4.4 的 30.54 MB 主 3D 页与浏览器实开报告按冷存口径在快照内
原路径可取回，不进 Pages 静态目录；`docs/v44_dims.html` 是口径卡。
