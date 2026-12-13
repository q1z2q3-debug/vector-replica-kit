# 案例：舍利子空相水洗

`config.json` 是本套方法的一次完整实例，全部锚点从参考图实测得到。

## 基准
原图唯一给定标注「内径200mm」，引线端点 x1503→1879 = 376px
⇒ `scale = 200/376 = 0.5319 mm/px`。

## 换算结果（mm）
| 项 | 值 |
|---|---|
| 总高 | 186.2 |
| 上腹 / 棱带 / 下腹 / 圈足 | 89.4 / 6.4 / 68.1 / 21.3 |
| 最大径 Ø | 324.5 |
| 口沿外径 Ø | 192.6 |
| 口沿内 / 圈足 Ø | 175.5 |
| 内腔底 Ø | 136.2 |
| 唇厚 | 8.5 |

## 已知的原图固有误差
参考图的俯视外圈与正视最大径按图面比例并不一致（属原图绘制误差）。本套按「忠实优先」处理：**几何 1:1 保留不改，三视图标注统一引用 `Spec` 的同一组半径**，并在角注写明。

## 运行
```bash
python3 src/build.py --config examples/washbasin/config.json --out out/demo
python3 src/build.py --config examples/washbasin/config.json --out out/clean --no-dims
python3 src/verify.py --out out/demo --config examples/washbasin/config.json
```

有原始参考图时可加 `--ref <path>` 启用题字逐笔描摹；缺省时题字用 `text_path()` 转轮廓路径，同样零字体依赖。

## 口径
除给定内径 200mm 外，均为按图面 1:1 投影比例推算，**非实测尺寸**，不可直接用于开模。

## 附：样例产物
`sample/` 下放了完整标注版与无标注版的 PDF、预览 PNG、manifest，可直接打开对照，无需先跑构建。
