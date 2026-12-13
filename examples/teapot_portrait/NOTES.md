# 案例：般若自在烧壶 · 竖版三视图（v2.4）

参考图：`/data/inputs/CMP_20261212071718885_b3195289.png`，1440×1486，白底黑线工程线稿。

**图像内容**：正视图（左上）——方圆身提梁壶、右侧壶嘴、顶部缠藤提梁、盖钮、左侧椭圆印「般若自在烧壶」、底部横向尺寸线与高度尺寸线；侧视图（右上）——提梁侧视为带螺旋纹竖条、壶身与盖沿；俯视图（下方居中）——圆角方壶身、同心圆盖、横跨提梁、右下壶嘴椭圆端口；各视图含中心点划轴线与「正视图／侧视图／俯视图」标注文字。

**入口路由（阶段 14，插件真实调用）**
- auto-router：`line_wire`（中位暗段 4.0px、big_run_ratio 0.0159、dark_ratio 0.039）→ `trace_lines.py`
- adaptive-judge：`extract_wire + support_ratio`，gates `chamfer_max=1.0 / coverage_min=0.97`；
  换 3 组 Canny 参数独立重测，最大偏差 5.0px（>3.0px 的渲染图门槛不适用于本类，
  line_wire 分支门槛为 chamfer/coverage，理由写在 `gate_reasons`）

**版式差异（B14 版式盲点）**
框架原隐含「三视图横版、按 x 分三带」（BANDS=(40,700),(700,1360),(1360,2000)）。
本图为竖版：正视左上 / 侧视右上 / 俯视下方居中。已升级 `trace_lines.py` 支持
`regions` 任意矩形分区 + `region_names` / `region_subbands` 语义分层，
未配置 regions 时旧行为不变（茶壶、小鹿案例不受影响）。

**三个版本（均为真实产物，全部通过插件 gates）**

| 版本 | Chamfer | 覆盖率 | 路径 | 备注 |
|---|---|---|---|---|
| 1:1 描摹版 | 0.641 | 0.9838 | 1999 折线 / 11 层 | 分区 0.584 / 0.766 / 0.625 |
| 完全红线版 | 0.644 | 0.9837 | 1999 折线 | 同路径换色，不重画 |
| 曲线化重绘版 | **0.585** | **0.9861** | 1335/1999 贝塞尔 | veto 0，精度最优 |

**如实说明**
- 全部为 2D 矢量路径，不是可旋转 3D 模型；描摹/曲线化版不具参数化「改一处全图同步」能力。
- 原图无给定尺寸数值；尺寸线与视图名文字按 1:1 描摹，**不做 mm 换算、不伪造精度**。
- 提梁缠藤纹、椭圆印文字按原图线像素忠实描摹，未替换为字体，未额外创作。
- 分区 Chamfer 曾因 preview 为 2048 宽未缩回原尺寸而假性爆表（76–153px），
  已修 `trace_lines.py` 并写入第 20 轮迭代记录。

**复现**
```bash
python src/trace_lines.py --ref <原图> --config examples/teapot_portrait/trace_config.json --out out/teapot_portrait/复刻版
python src/trace_lines.py --ref <原图> --config examples/teapot_portrait/trace_config_red.json --out out/teapot_portrait/红线版
python src/redraw.py --source out/teapot_portrait/复刻版.svg --ref <原图> --out out/teapot_portrait/redraw --rounds 12
```
