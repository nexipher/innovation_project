# AutoSplice 盲审标注核对

输入：用户导出的 `/root/autodl-tmp/autosplice_visible_review_annotations.json`；
匿名 ID 通过 `review/manifest.json` 的 `part1_order` 对回 source ID。坐标按图片宽高换算成像素，再与真值 mask 逐像素核对。

## 总体

| 项目 | 数量 |
|---|---:|
| 盲评图 | 25（20 编辑候选 + 5 未编辑真图） |
| 编辑候选 | 20 |
| 点击落在真值 mask 内（exact） | **14** |
| exact 且 verdict=suspicious | **13** |
| exact 且 verdict=uncertain | 1（A05） |
| 未 exact、但在 mask bbox 内 | 4（A08/A09/A21/A24） |
| 编辑候选未标可疑/无点 | A04（not_suspicious）、A10（点在 bbox 外；17.4 px） |
| 真图对照有标记 | 3 个 uncertain（A16/A22/A23）；A07/A17 未标可疑 |
| 选中测试 | **10 对** |

严格口径：`verdict == suspicious` 且点击点是真值 mask 像素。按此实际符合 **13 对**，不是不足 10 对；从中按疑点清晰度、编辑类型和 mask 大小选 10 对。

## 选中 10 对

| review | source_variant | 用户理由 | 选择理由 |
|---|---|---|---|
| A02 | 62070_0 | 疑似监控浴缸，不该出现熊猫 | 上下文/尺度；exact |
| A03 | 39579_0 | 疑似一辆黄色的车，没有车轮 | 物体边界/尺度；exact |
| A06 | 70091_0 | 车辆奇形怪状，比较突兀 | 上下文/尺度；exact |
| A11 | 54297_0 | 车辆与码头交界位置奇怪 | 接地点/透视；exact |
| A12 | 68471_1 | 海豚边界突兀，有奇怪胡须 | 轮廓/边界；exact |
| A14 | 51264_0 | 字体疑似拼接 | 文字/物体边界；exact |
| A15 | 45269_0 | 车上黄色物品与白色车辆边界模糊 | 边界/尺度；exact |
| A18 | 69776_0 | 好像悬浮，有点突兀 | 轮廓/接地点；exact |
| A19 | 53969_2 | 建筑与下方建筑边界奇怪，有奇怪光影 | 尺度/透视；exact |
| A20 | 41234_0 | 人物悬浮 | 接地点/尺度；exact |

## 未入选的 exact suspicious

- A01 62380_1：点 exact，但理由描述“白色区域上的黄色奇怪形状”，对象不够明确。
- A13 53567_0：点 exact，但理由“哪里都怪”过于泛化。
- A25 65929_0：点 exact，但“车辆没有车轮”与 A03 类型重复，且点在边界。

## 近邻但未计为 exact

- A08 46661_0：点在 bbox 内，距 mask 6.05 px；理由为换脸/手指。
- A09 55413_1：点在 bbox 内，距 mask 19.32 px；理由为动物与鸟中间的透明区。
- A21 54046_0：点在 bbox 内，距 mask 1.38 px，verdict=uncertain。
- A24 54541_1：点在 bbox 内，距 mask 8.45 px；理由为动物脸部。

这些点可能落在编辑边界外侧，未纳入严格 exact 的 10 对；若后续要扩样，可单独复核边缘容差。

## 产物

- 逐项核对：`per_item.csv`
- 机器摘要：`summary.json`
- 入选清单：`selected_for_fast.json`
