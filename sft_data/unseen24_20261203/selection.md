# unseen24 样本选择（2026-12-03）

- 目标：每数据集 4 张编辑 + 4 张未编辑，共 24 张；清单在任何深判运行前冻结。
- 随机种子：`20261203`；按源图选择，编辑/未编辑不使用同一源图。
- 排除依据：`sft_data/**/samples.json`、`sft_data/**/cases.json` 中出现过的
  全部源图及其变体，加 EditBench dev20 manifest 的 20 个 pair。这样排除了
  §14.57–§14.62 的规则调整/错例分析样本，以及最近的 3 图和 12 图开发回归。
- AutoSplice：从现有 q95 池选 4 个有 forged+mask+authentic 的源图和 4 个
  authentic 源图，均不在上述规则/错例样本清单中。选中源图可能出现在通用
  SFT split 或更早的基准清单里，但没有参与本轮规则调整或错例分析。
- EditBench：选 8 个未在规则/错例清单和 dev20 中的 pair；4 个取 edited，
  4 个取 original，编辑/未编辑源图不重叠。
- Columbia：现有 curated q95 池中未参与规则/错例清单的 authentic 不足 4 张；
  从官方 raw 中选 4 个 spliced + 4 个 authentic 源图，要求 `sft_data` 文本
  记录中无任何引用，再用与既有 Columbia 输入相同的 q95（quality 95,
  subsampling 2）和 camera2 mask 流程生成。新文件在
  `sft_data/unseen24_20261203/columbia/`。
- 掩码只用于离线定位 IoU/误报评分，不进入模型输入。

## 选中样本

| 数据集 | 编辑 | 未编辑 |
|---|---|---|
| AutoSplice | 53315_2, 58768_0, 60527_0, 72228_0 | 48789, 57428, 57813, 60810 |
| Columbia | canonxt_sub_08, canonxt_sub_10, canonxt_sub_11, canonxt_sub_13 | canong3_02_sub_05, _07, _08, _09 |
| EditBench | eb_gen_039_sawfish, 065_letter_style_real, 070_letter_style_indoor, 078_cat | eb_gen_090_letter_style_painting, 092_letter_style_indoor, 108_octopus, 118_letter_style_indoor |
