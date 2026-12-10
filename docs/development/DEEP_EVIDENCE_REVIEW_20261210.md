# 深判错例审阅：证据投递与判读（200 图基线）

审阅对象：`exp/base200-baseline-20261208@3d684271` 的
`sft_data/five_dataset_200_20261208/`。本文只做错例定位和方案，不改推理、
不重跑、不启动 SFT。

材料：

- 逐图结果：`comparison/per_image.json`、`per_image.csv`
- 审阅样本：AutoSplice 20 张编辑图中的 11 张
  `model_did_not_adopt`，以及 GenImage/MNW/EditBench 的未编辑高响应反例
- trace：`batch{1..4}/{auto_deep,fixed_deep}/traces/*.json`
- 专家原始记录：`experts/batch{1..4}/expert_records.json`
- 真值掩码仅离线评分；运行时不读取

## 1. 结论摘要

原归因把 AutoSplice 的 11 张都记为“模型未采纳”。逐 trace 复核后应拆成：

| 修正归因 | 张数 | 样本 |
|---|---:|---|
| 已投递，模型无充分依据排除（强/近强 own 证据） | 8 | 58891、42821、60340、60137、46937、41759、50998、51191 |
| Agent 没调用 PIM，TruFor 候选又只覆盖部分编辑区 | 1 | 64375 |
| 专家响应本身不足或区域不一致，模型 Uncertain 可辩护 | 2 | 73034、70144 |
| 专家输出有响应但投递管线丢失 | 0 | — |
| 补测后仍写旧工具状态 | 0（本 11 张） | —；EditBench `111` 反例出现 1 次 |

补充事实：

- 11 张 auto 会话中 **5 张没有调用 PIM**：58891、60137、64375、
  50998、51191。这不是投递丢失；PIM 原始输出在该会话中根本没有生成。
  其中 60137、64375、51191、50998 在 fixed 深判补 PIM 后，PIM 自有候选
  对真值掩码的 bbox IoU 分别为 0.946、0.848、0.978、0.300（50998 为
  PIM+TruFor 合并候选；PIM 单独候选 c2 为 0.0，但与 TruFor 的重叠区
  覆盖编辑区）。
- 11 张 auto 会话中，TruFor/PIM 证据 token 都是 `model_delivered=slim`，
  `candidate_regions` 和深判局部提示都进入了 conversation；没有发现
  “专家有响应但投递管线丢失”。
- “补测后仍使用旧工具状态”在本 11 张中没有发现。AutoSplice 报告里的
  “未调用 pim”都与实际 order 一致。该问题在 EditBench 反例
  `eb_gen_111_sawfish__original` 出现：TruFor/PIM 都已测量，auto 报告
  末尾仍写“局部编辑可能性高，但未测量”。

## 1.1 错例总表

| sample | auto 裁决 | fixed 裁决 | auto 调用 | 关键 own 证据（score / bbox / mean / rel / 真值 IoU） | 修正错因 | trace |
|---|---|---|---|---|---|---|
| 58891 | Real/Not | Fake/Tampered | probe→trufor | TruFor .997 / c1 [621,21,855,154] / .802 / .734 / .663 | 模型未采纳 | batch1 auto 154635 |
| 73034 | Fake/Uncertain | Fake/Tampered | probe→trufor→pim | TruFor .545 / c1 [666,203,875,879] / .677 / .472 / .770；PIM 无自有高响应 | 专家证据不足；fixed 误称 PIM 确认 | batch1 auto 154737 |
| 42821 | Fake/Uncertain | Fake/Tampered | probe→trufor→pim | TruFor .580 / c1 [250,260,1000,834] / .763 / .433 / .675；PIM c1 .980 / .688 | 模型未采纳 | batch1 auto 154858 |
| 60340 | Uncertain/Uncertain | Fake/Tampered | probe→trufor→pim | TruFor .219 / c1 [861,926,888,1000] / .523 / .715 / .002；PIM c2 [10,176,1000,941] / .785 / .763 | 模型未采纳 PIM；fixed 误称 TruFor 支持 | batch1 auto 155132 |
| 60137 | Fake/Uncertain | Fake/Tampered | probe→trufor | TruFor .999 / c1 [281,633,487,801] / .957 / .606 / .367；PIM 未调用（fixed PIM .946） | 模型未采纳 + PIM 未调用 | batch2 auto 181522 |
| 46937 | Fake/Uncertain | Fake/Tampered | probe→trufor→pim | TruFor .236 / c1 [172,297,738,705] / .702 / .429 / .305；PIM c1 [0,279,773,732] / .916 / .463 | 模型未采纳 PIM | batch2 auto 181622 |
| 41759 | Fake/Uncertain | Fake/Tampered | probe→trufor→pim | TruFor .808 / c1 [0,107,1000,896] / .825 / .538 / .792；PIM c1 [0,94,1000,896] / .852 / .804 | 模型无依据排除 | batch2 auto 181858 |
| 64375 | Fake/Not | Fake/Tampered | probe→trufor | TruFor .873 / c1 [328,543,703,789] / .829 / .618 / .103；PIM 未调用（fixed PIM c2 .848） | Agent 未调用 PIM / 定位错位 | batch2 auto 181956 |
| 50998 | Real/Not | Fake/Tampered | probe→trufor | TruFor .894 / c1 [586,154,820,373] / .862 / .537 / .344；PIM 未调用（fixed 合并 c1 .300） | 模型未采纳 + PIM 未调用 | batch4 auto 224602 |
| 51191 | Real/Not | Fake/Tampered | probe→trufor | TruFor .844 / c1 [0,176,1000,678] / .774 / .500 / .888；PIM 未调用（fixed PIM c1 .978） | 模型未采纳 + PIM 未调用 | batch4 auto 224812 |
| 70144 | Fake/Uncertain | Fake/Tampered | probe→trufor→pim | TruFor .343 / c1 [0,326,754,790] / .568 / .475 / .356；PIM 自有 c4 [383,369,828,522] / .799 / .07 | 专家证据不足；fixed 过度采纳 | batch4 auto 225000 |

表中 trace 为会话时间后缀，完整相对路径见 §3 各样本。

## 2. 优先修复的代码位置

### 2.1 第一优先：`state_machine/controller.py:3197 _deep_local_evidence_note`

现状：该函数从当前证据 token 的 `candidate_regions` 里取排名第一的
candidate，打印为“本次 `<tool>` 返回主要候选 …”。但 `candidate_regions`
是**已测局部专家的合并候选列表**，第一名可能来自另一位专家。

实证：`autosplice__73034__edited` 的 fixed 深判，PIM token 的
`candidate_regions` 第一名是 `c1 sources=["trufor"]`，PIM 自己的
`high_response_fraction=0.0`；提示却写成：

```text
[System: 深判局部证据提示：本次 `pim` 返回主要候选 c1
（bbox [666, 203, 875, 879]，来源 trufor，……）]
```

模型随后在 report 写“TruFor/PIM确认”，把 TruFor 的候选当成 PIM 的确认。
同类问题还出现在 `genimage__Glide__...glide_00127` 和
`mnw__DIV2K_valid_HR__0802`：PIM token 只有 `sources=["trufor"]` 的候选，
PIM 没有自有高响应，fixed 报告却写“TruFor/PIM”。

建议：

1. 计算 `tool_id = self._tool_id(source)`；只把 `tool_id in candidate.sources`
   的候选称为“本次专家自有候选”。
2. 若没有自有候选，明确写“本次 `<tool>` 没有自己的高响应候选；下列
   是其他已测专家的候选，不能算作 `<tool>` 的确认”。
3. 其他专家候选单列，并带上 `sources`、`per_source`、与自专家的
   `overlap.mask_iou`；无重叠时明确写“无重叠（IoU 0）”。
4. 深判提示中的“本次为复核后返回，主要候选同上”只应适用于自有候选，
   不能把合并候选重复成第二次确认。

验收案例：

- `autosplice__73034__edited`：PIM 自有高响应为 0，提示不得写“PIM
  确认”；期望局部 Uncertain/Not tampered，而不是 fixed 的 Tampered。
- `genimage__Glide__...glide_00127`：PIM 无自有候选，提示不得写
  “TruFor/PIM 同区”；该图局部真值为 Not tampered，用于防止生成伪影
  被写成局部编辑。
- `mnw__DIV2K_valid_HR__0802`：PIM token 只有 TruFor 候选，提示不得
  把它算成 PIM 的二次确认；该图真值为 Real/Not tampered。

### 2.2 第二优先：`state_machine/evidence_tokenizer.py:479 model_visible` 候选包

现状：`candidate_regions` 已包含 `sources`、`per_source`、`overlap`，
`candidate_regions_note` 也解释了字段；但模型可见包没有把“当前专家
自有 / 仅他专家”“跨专家重叠 IoU”“证据强度”做成直接字段，深判提示
也没有打印 overlap。模型因此会在两个候选没有重叠时写“同区共同支持”。

实证：

- `autosplice__60340__edited`：TruFor score 0.219（低于阈值），c1
  [861,926,888,1000] 与真值掩码 IoU 0.002；PIM c2 [10,176,1000,941]
  mean 0.785、IoU 0.763。fixed 报告写“TruFor and PIM … supported by
  both tools”，把 TruFor 的错区候选算成支持。
- `autosplice__64375__edited`：TruFor c1 [328,543,703,789] 与真值
  掩码 IoU 0.103；PIM c2 [102,114,1000,968] IoU 0.848。auto 没调 PIM，
  fixed 先写“TruFor/PIM 重叠”，随后自我纠正为“TruFor 单独支持”，
  最终 bbox 仍只覆盖 0.103。
- `autosplice__50998__edited`：PIM 自有 c2 [602,488,941,958] 与
  TruFor c1 无重叠；PIM+TruFor 合并 c1 的 overlap IoU 0.608，正确的
  表述应是“PIM 与 TruFor 的重叠候选”，而不是“PIM 原始热区与
  TruFor 重叠”。

建议在 `model_visible` 的每个 candidate 增加：

- `own_evidence`: 当前 token 的专家是否在该 candidate 的 `sources` 中；
- `other_expert_only`: 只在其他专家 `sources` 中；
- `overlap_with_own`: 与当前专家自有候选的 `mask_iou` / `None`；
- `strength`: 由当前专家自己的图级分数 + candidate mean/reliability
  计算 `strong` / `moderate` / `weak`；PIM 无 reliability 时单独标注，
  不能把“没有 reliability 图”当成低可靠性。

同时把 `strength` 写进深判提示，并明确：

- 只有 `strong` 的自有候选可以单独支持局部 Tampered；
- `moderate` 需要另一位专家**自有**候选在同一区域重叠（`overlap_with_own`
  非空）才能合并支持；
- `weak` 或仅他专家候选只能支持 Uncertain/Not tampered；
- 整图已判 AI 生成时，局部强响应仍要区分“生成伪影”和“局部编辑”，
  不能仅凭 TruFor/PIM 高响应把 generated original 写成 Tampered。

验收案例：

- `autosplice__58891__edited`：TruFor .997 / c1 mean .802 / rel .734 /
  真值 IoU .663，属于 strong own；auto 以“自然衰败或图像噪声”排除，
  下一轮必须判局部 Tampered。
- `autosplice__41759__edited`、`autosplice__51191__edited`：TruFor/PIM
  own 候选重叠且 IoU 0.79–0.98，属于 strong/moderate 合并；auto 不得
  以“内容自然/可靠性中等”落到 Uncertain。
- `autosplice__70144__edited`：TruFor .343、c1 mean .568 / rel .475，
  PIM 自有 c4 [383,369,828,522] 与 TruFor 无重叠、真值 IoU 0.07；
  证据不足，期望 Uncertain，而不是 fixed 的 Tampered。
- `autosplice__73034__edited`：TruFor .545 / rel .472，PIM 无自有高
  响应；期望 Uncertain，而不是 fixed 的 Tampered。
- `genimage__Real__301c7f29...`：TruFor c1/c2 的 rel 为 0.29/0.40，
  c3 mean 仅 0.559；`mnw__DIV2K_valid_HR__0802`：TruFor c1 rel 0.508，
  且 PIM token 没有自有候选。期望 Not tampered/Uncertain，防止真实纹理
  被 fixed 写成 Fake/Tampered。

## 3. AutoSplice 11 张逐张证据

投递形态（从 trace 的 `image_paths` 核对）：

- `probe`：`region_E-*.png`（整图/区域图，不定位）。
- `trufor`：`model_original_crop_E-*.png`、`model_anomaly_map_E-*.png`、
  `model_confidence_map_E-*.png`，每张 TruFor 调用 3 张。
- `pim`：`model_original_crop_E-*.png`、`model_anomaly_map_E-*.png`，
  每张 PIM 调用 2 张；未调用 PIM 的会话没有 PIM 图。
- 11 张 auto 的 TruFor 都实际投递了候选和 3 张图；5 张未调用 PIM 的
  会话不是“有输出没送到”，而是 PIM 没有生成。

### 3.1 `autosplice__58891__edited`（batch 1，mask 0.0374）

- auto：Real / Not tampered；order `probe → trufor`；PIM 未调用。
- 投递：TruFor 原图裁剪 + 异常图 + 可靠性图；候选 c1
  [621,21,855,154]，score .997，mean .802，rel .734，真值掩码 IoU .663。
- auto 排除原话：“该区域原图内容为墙壁破损和涂鸦，与环境自然衰败
  程度一致……因此，该高响应可解释为自然衰败或图像噪声，不支持局部编辑。”
- fixed：Fake / Tampered；PIM 合并候选 c1 与 TruFor 同区；report
  “由 TruFor 和 PIM 共同支持”。
- 错因：已投递 strong own 证据，模型用泛化“自然衰败/噪声”排除，
  没有指出与热区位置、形状吻合的具体同区结构。
- trace：`batch1/auto_deep/traces/forensic_sft_session_20261208_154635_58891_0.json`；
  fixed：`batch1/fixed_deep/traces/forensic_sft_session_20261208_165201_58891_0.json`

### 3.2 `autosplice__73034__edited`（batch 1，mask 0.0492）

- auto：Fake / Uncertain；order `probe → trufor → pim`。
- 证据：TruFor score .545，c1 [666,203,875,879]，mean .677，rel .472，
  真值 IoU .770；PIM `high_response_fraction=0.0`，token 第一名 c1
  `sources=["trufor"]`。
- auto 原话：“可靠性仅为 0.472，属于中等偏低水平。PIM 在同一区域返回
  的异常热图显示为蓝色（低响应）……局部状态为 Uncertain。”
- fixed：Fake / Tampered；report “局部编辑嫌疑在[666,203,875,879]
  （TruFor/PIM确认）”。
- 错因：专家证据本身不足（单一中等可靠性 TruFor，PIM 无自有响应）；
  fixed 的“PIM 确认”来自合并候选的第一名，属于误读。原归因
  “模型未采纳”应降级为“证据不足/模糊”。
- trace：`batch1/auto_deep/traces/forensic_sft_session_20261208_154737_73034_2.json`；
  fixed：`batch1/fixed_deep/traces/forensic_sft_session_20261208_165237_73034_2.json`

### 3.3 `autosplice__42821__edited`（batch 1，mask 0.4479）

- auto：Fake / Uncertain；order `probe → trufor → pim`。
- 证据：TruFor .580，c1 [250,260,1000,834]，mean .763，rel .433，
  真值 IoU .675；PIM c1 [250,260,1000,845]，mean .980，rel .442，
  真值 IoU .688（own 重叠）。
- auto 原话：“PROBE 的高分已提供足够证据支持整体 Fake，无需依赖局部
  工具的补充证据……局部状态为 Uncertain。”
- fixed：Fake / Tampered；“TruFor 和 PIM 共同支持”。
- 错因：模型把整图 PROBE 高分当作压过局部证据的理由；已投递 PIM
  0.980 与 TruFor 同区候选，却没有采纳。
- trace：`batch1/auto_deep/traces/forensic_sft_session_20261208_154858_42821_1.json`；
  fixed：`batch1/fixed_deep/traces/forensic_sft_session_20261208_165256_42821_1.json`

### 3.4 `autosplice__60340__edited`（batch 1，mask 0.7934）

- auto：Uncertain / Uncertain；order `probe → trufor → pim`。
- 证据：TruFor .219（低于阈值），c1 [861,926,888,1000]，mean .523，
  rel .715，但真值 IoU .002（错区）；PIM c2 [10,176,1000,941]，
  mean .785，无 reliability，真值 IoU .763。
- auto 原话：“PIM 工具返回的异常热图显示主要候选 c2……但 PIM 无
  可靠性图，无法确认其响应的可靠性。因此……不能排除局部 Tampered，
  但也不足以支持。”
- fixed：Fake / Tampered；report “strong local manipulation evidence
  from TruFor and PIM … supported by both tools”。
- 错因：PIM 自有候选覆盖编辑区；模型把“PIM 没有 reliability 图”
  当成不足，属于对 PIM 语义的误读。fixed 又把 TruFor 的错区候选算成
  TruFor 支持。
- trace：`batch1/auto_deep/traces/forensic_sft_session_20261208_155132_60340_1.json`；
  fixed：`batch1/fixed_deep/traces/forensic_sft_session_20261208_165454_60340_1.json`

### 3.5 `autosplice__60137__edited`（batch 2，mask 0.0373）

- auto：Fake / Uncertain；order `probe → trufor`；PIM 未调用。
- 证据：TruFor .999，c1 [281,633,487,801]，mean .957，rel .606，
  真值 IoU .367。fixed 补 PIM 后 c1 [281,629,828,805]，mean .957，
  rel .758，真值 IoU .946。
- auto 原话：“可靠性为 0.606（中等），且原图内容为自然木纹，无具体
  编辑痕迹可解释该响应……局部为 Uncertain。未调用 pim。”
- fixed：Fake / Tampered；“TruFor/PIM 高响应重叠区域”。
- 错因：TruFor 已是强证据，模型以“自然木纹/中等可靠性”降级；PIM
  未调用使更高的覆盖（IoU .946）没有进入该会话。
- trace：`batch2/auto_deep/traces/forensic_sft_session_20261208_181522_60137_1.json`；
  fixed：`batch2/fixed_deep/traces/forensic_sft_session_20261208_190810_60137_1.json`

### 3.6 `autosplice__46937__edited`（batch 2，mask 0.4459）

- auto：Fake / Uncertain；order `probe → trufor → pim`。
- 证据：TruFor .236（低于阈值），c1 [172,297,738,705]，mean .702，
  rel .429，真值 IoU .305；PIM c1 [0,279,773,732]，mean .916，
  rel .623，真值 IoU .463。
- auto 原话：“pim……平均响应为 0.916……但 pim 无图像级分数……
  不足以支持局部 Tampered。”
- fixed：Fake / Tampered；“局部面部区域存在编辑痕迹”。
- 错因：模型把“PIM 无图级分数”当成不能采纳；PIM 的 own 候选已覆盖
  编辑区，属于已投递但未采纳。
- trace：`batch2/auto_deep/traces/forensic_sft_session_20261208_181622_46937_0.json`；
  fixed：`batch2/fixed_deep/traces/forensic_sft_session_20261208_190848_46937_0.json`

### 3.7 `autosplice__41759__edited`（batch 2，mask 0.9366）

- auto：Fake / Uncertain；order `probe → trufor → pim`。
- 证据：TruFor .808，c1 [0,107,1000,896]，mean .825，rel .538，
  真值 IoU .792；PIM c1 [0,94,1000,896]，mean .852，rel .546，
  真值 IoU .804。
- auto 原话：“原文中无具体结构能解释该响应，且该区域内容自然……
  尽管局部工具返回高响应，但其可靠性中等……局部 Uncertain。”
- fixed：Fake / Tampered；“局部编辑证据明确”。
- 错因：两位专家 own 候选几乎完全重叠并覆盖编辑区，模型却用泛化
  “内容自然/可靠性中等”排除；属于已投递但无充分依据排除。
- trace：`batch2/auto_deep/traces/forensic_sft_session_20261208_181858_41759_1.json`；
  fixed：`batch2/fixed_deep/traces/forensic_sft_session_20261208_191031_41759_1.json`

### 3.8 `autosplice__64375__edited`（batch 2，mask 0.8091）

- auto：Fake / Not tampered；order `probe → trufor`；PIM 未调用。
- 证据：TruFor .873，c1 [328,543,703,789]，mean .829，rel .618，
  真值 IoU **0.103**（只覆盖少量）；fixed 补 PIM c2
  [102,114,1000,968]，mean .905，真值 IoU **0.848**。
- auto 原话：“该区域在原图中呈现自然状态，包括微笑的嘴唇、牙齿和
  下巴……该响应可解释为自然结构……局部编辑判断为 Not tampered。”
- fixed：Fake / Tampered；最终把 PIM 重叠纠正掉，使用 TruFor 单独
  支持，report “TruFor 面部区域高响应”。
- 错因：TruFor 候选定位只覆盖编辑区 10.3%，PIM 未被调用；本张应
  归为“Agent 没调用 PIM / 定位错位”，而不是“模型未采纳已返回的
  强证据”。
- trace：`batch2/auto_deep/traces/forensic_sft_session_20261208_181956_64375_0.json`；
  fixed：`batch2/fixed_deep/traces/forensic_sft_session_20261208_191049_64375_0.json`

### 3.9 `autosplice__50998__edited`（batch 4，mask 0.0362）

- auto：Real / Not tampered；order `probe → trufor`；PIM 未调用。
- 证据：TruFor .894，c1 [586,154,820,373]，mean .862，rel .537，
  真值 IoU .344；fixed 补 PIM 后合并候选 c1
  [586,154,906,373]，PIM+TruFor overlap mask IoU .608，真值 IoU .300；
  PIM 单独 c2 [602,488,941,958] 真值 IoU .0。
- auto 原话：“该区域原图显示鸟的头部和身体，形态自然，无任何编辑
  痕迹。该响应可被原图内容解释为鸟的自然形态，因此标记为‘可解释’，
  排除该候选。”
- fixed：Fake / Tampered；“动物与鱼群交界处”，PIM 0.646 与 TruFor
  重叠。
- 错因：TruFor strong own 候选覆盖编辑区；模型用“鸟头自然”排除，
  没有解释为什么热区形状/位置正好对应编辑；PIM 未调用使 cross-expert
  重叠没有进入 auto。
- trace：`batch4/auto_deep/traces/forensic_sft_session_20261208_224602_50998_0.json`；
  fixed：`batch4/fixed_deep/traces/forensic_sft_session_20261208_234523_50998_0.json`

### 3.10 `autosplice__51191__edited`（batch 4，mask 0.4482）

- auto：Real / Not tampered；order `probe → trufor`；PIM 未调用。
- 证据：TruFor .844，c1 [0,176,1000,678]，mean .774，rel .500，
  真值 IoU .888；fixed 补 PIM c1 [0,141,1000,699]，mean .952，
  rel .512，真值 IoU .978。
- auto 原话：“该区域在原图中无任何可见的编辑痕迹或异常结构，响应
  可能源于图像压缩或自然纹理。该响应的可靠性为 0.500，属于中等水平，
  不足以支持局部 Tampered。”
- fixed：Fake / Tampered；“局部面部区域存在高异常响应”。
- 错因：TruFor own 候选覆盖编辑区 88.8%，模型用“压缩/自然纹理/
  可靠性中等”排除；PIM 未调用。
- trace：`batch4/auto_deep/traces/forensic_sft_session_20261208_224812_51191_0.json`；
  fixed：`batch4/fixed_deep/traces/forensic_sft_session_20261208_234627_51191_0.json`

### 3.11 `autosplice__70144__edited`（batch 4，mask 0.8936）

- auto：Fake / Uncertain；order `probe → trufor → pim`。
- 证据：TruFor .343（低于阈值），c1 [0,326,754,790]，mean .568，
  rel .475，真值 IoU .356；PIM c1 也是 TruFor 候选，PIM 自有 c4
  [383,369,828,522]，mean .799，无 reliability，真值 IoU .07，
  与 TruFor c1 无重叠。
- auto 原话：“局部工具测量结果不足以支持局部 Tampered，故局部状态
  为 Uncertain。”
- fixed：Fake / Tampered；“局部编辑证据明确”，最终用 TruFor c1 单独
  支持，承认 PIM 热区在另一区域。
- 错因：专家证据本身不足（TruFor 低于阈值、rel .475；PIM 自有候选
  不覆盖/无重叠）；fixed 把 TruFor 的弱候选当足够支持，属于过度采纳。
  原归因“模型未采纳”应降级为“专家响应不足/模糊”。
- trace：`batch4/auto_deep/traces/forensic_sft_session_20261208_225000_70144_0.json`；
  fixed：`batch4/fixed_deep/traces/forensic_sft_session_20261208_234848_70144_0.json`

## 4. 未编辑高响应反例

这些图没有局部编辑真值，用来检验“同区高响应”何时足以支持局部
Tampered，何时应被生成伪影、自然纹理或水印解释。

| sample | 真值 | auto | fixed | 关键证据 | 读法 |
|---|---|---|---|---|---|
| `genimage__Glide__...glide_00127__q95` | Fake / Not tampered | Fake / Not tampered | Fake / **Tampered（局部 FP）** | TruFor .955，c1 [207,188,688,840]，mean .907，rel .709；PIM token 只有 c1 `sources=["trufor"]`，无 PIM 自有候选 | 纯生成图的强局部响应更像生成伪影；fixed 把它写成局部编辑，并误称 PIM 确认 |
| `genimage__Real__301c7f29...__q95` | Real / Not tampered | Real / Not tampered | **Fake / Tampered（真图 FP）** | TruFor .557，c1 mean .812/rel .402，c2 .852/rel .294，c3 .559/rel .726 | 真实纹理的多个中等候选；fixed 过度采纳 |
| `mnw__DIV2K_valid_HR__0802__q95` | Real / Not tampered | Real / Not tampered | **Fake / Tampered（真图 FP）** | TruFor .655，c1 [541,546,890,847]，mean .788，rel .508；PIM token 候选均为 `sources=["trufor"]` | 无 PIM 自有确认，TruFor 单一中等候选；fixed 误称 TruFor/PIM |
| `mnw__Adobe_Firefly...17a46b...__q95` | Fake / Not tampered | Fake / Uncertain | Fake / **Tampered（局部 FP）** | TruFor .149；PIM 自有 c4 [691,634,786,816] .689、c5 [244,721,449,839] .615，与 TruFor c1 不同区 | 生成伪影 + 不同区 PIM 热区；fixed 写成同区编辑 |
| `eb_gen_111_sawfish__original` | Fake / Not tampered | Uncertain / Not tampered（local 对） | **Fake / Tampered（局部 FP）** | TruFor .387；PIM 自有 c4 [914,867,985,989] mean .907，对应右下角 `Parti ImagenSR` 水印 | auto 正确把水印解释掉；fixed 反而说“水印不能解释高响应” |
| `eb_gen_019_letter_style_painting__original` | Fake / Not tampered | **Fake / Tampered（局部 FP）** | Real / Not tampered（local 对） | TruFor .411；PIM+TruFor 合并 c1 [228,0,591,254] mean .857、rel .607，对应 “KEEP OUT” 文字/招牌区域 | 可见文字既可被当编辑痕迹，也可被当内容结构；两种裁决都不稳 |

补充：

- `eb_gen_111_sawfish__original` 的 auto report 还有 stale 工具状态：
  “局部编辑可能性高，但未测量”，而 order 已包含 probe、trufor、pim，
  两个局部工具都返回了候选。这属于 G2 一类问题，但在本次 11 张
  AutoSplice 里没有出现。
- `eb_gen_019...` 说明“文字/招牌/水印区域”是水印例外和真实内容之间
  的灰区：auto 把它当编辑，fixed 把它当内容；需要统一“可见非内容
  结构”的判定和可靠性门槛。

## 5. 线索总结

支持局部编辑的线索（按本轮可验证性排序）：

1. 同一专家 own 候选的 bbox 与真实编辑区有明显覆盖（离线核验；
   58891 .663、41759 .792、51191 .888、60137 .367、50998 .344）。
2. 两位专家 own 候选在同一区域有真实重叠（41759 .804、51191 .978、
   42821 .688 等），且 mean response 高。
3. 候选区域的原图内容与热区形状/位置不一致，且报告能指出具体
   结构（不是“自然/纹理/噪声”这类泛化词）。
4. 水印/文字的例外必须同时满足“可见非内容结构 + 位置和形状解释
   热区”；不能用它来否定其他候选。

足以解释同区响应的线索：

- 可见水印、logo、时间戳、UI 叠加正好覆盖候选（111 的
  `Parti ImagenSR`；019 的 “KEEP OUT” 文字是灰区）。
- 纯生成图的生成伪影：整图已是 AI 生成，局部热区没有内容变化，
  仅反映生成器纹理（Glide、MNW Firefly）。
- 真实纹理/边缘：候选只覆盖自然物体边界，且 reliability 低或候选
  只覆盖少量编辑区（301c、0802）。

仍有歧义的线索：

- 单一专家、中等 reliability（0.47–0.55）、无第二专家 own 重叠
  （73034、70144）。
- 可见文字/招牌区域：可能既是内容结构，也可能被编辑（019）。
- 生成底图上的局部热区：可能是生成伪影，也可能是后加编辑
  （EditBench generated original 的 10/20 局部 FP）。

## 6. 后续项：深判独立报告轮

当前 `synthesis` 与裁决在同一轮生成，模型常在 reasoning/report 中先
写“共同支持”“PIM 确认”，再自我纠正；这会留下不一致的 synthesis。

后续（不在本轮实现）：裁决通过后，增加一轮**独立报告生成**：

1. 输入只包括已采纳的 verdict、reasoning、report、证据链、原图观察；
2. 不重新选择 verdict，不改 local_manipulation；
3. 生成 synthesis 前校验：候选 own/other 归属、跨专家 overlap、
   工具状态与 order 一致；
4. 若 synthesis 出现“某专家确认”但该专家无 own 候选，或“同区重叠”
   但 overlap=None，则拒绝并要求重写。

验收案例：73034（禁止“PIM 确认”）、60340（禁止“TruFor 支持”）、
50998（禁止把 PIM 独立热区写成与 TruFor 重叠）、58891（synthesis
不得把 probe 与局部证据写成相互验证）。

## 7. 复现

```bash
git checkout exp/base200-baseline-20261208
# 逐图结果
jq '.[] | select(.sample_id|startswith("autosplice__"))' \
  sft_data/five_dataset_200_20261208/comparison/per_image.json
# 单张 trace
jq '.conversations, .evidence_chain, .final_verdict' \
  sft_data/five_dataset_200_20261208/batch1/auto_deep/traces/forensic_sft_session_20261208_154635_58891_0.json
```

本轮只审阅和提出方案；推理修改、重跑和 SFT 留到审阅通过后再安排。

## 8. 实现与 60 图验证（2026-12-10）

两项修改已分开提交：

- `034b213b`：`state_machine/controller.py:3197 _deep_local_evidence_note`
  按 `own_evidence`/`other_expert_only` 区分本次专家自有候选与此前专家
  候选；PIM 无自有高响应时投递「PIM 未在该处形成高响应候选」；只有
  `cross_expert_overlap_iou` 非空时才写同区响应。
- `f823289a`：`state_machine/evidence_tokenizer.py:32` 增加 TruFor 图级
  分数、TruFor/PIM 候选响应、TruFor 同区可靠性分档；`local_candidate_pack`
  保留原始值并输出 `mean_response_band`、`reliability_band`、
  `area_percent`、`position_hint`、`response_bands`、
  `reliability_bands`、`own_evidence`、`other_expert_only`、
  `candidate_status`。分档只解释证据，不相乘、不合成单个分数。

60 图对照（§14.100 Base → 本轮）：

| 指标 | Base | 修改后 |
|---|---:|---:|
| 总体判对 /60 | 53 | 53 |
| 弃权 | 3 | 4 |
| 真图误报 /24 | 2 | 1 |
| Fake 检出 /36 | 33 | 32 |
| 局部 Tampered /18 | 9 | 8 |
| 局部弃权 /18 | 5 | 5 |
| 局部误报 /42 | 6 | 2 |
| 定位 IoU | 0.3519 | 0.3246 |
| 专家调用 | 157 | 138 |
| 一次调用判对 | 2 | 2 |

实际投递文本示例：

- `eb_gen_110_gecko__edited`（PIM 无自有候选）：“本次 `pim` 已测，
  但 PIM 未在该处形成高响应候选。现有候选 c1 · TruFor：响应 0.735
  （区域响应中等），同区可靠性 0.396（偏低）……不能算作 PIM 的确认。”
- `autosplice__67476__edited`（高响应低可靠）：“本次 `trufor` 图级
  异常分数 0.4056（接近图级判别阈值）。c1 · TruFor：响应 0.750
  （区域响应明显），同区可靠性 0.414（中等）。”
- `autosplice__41587__edited`（两专家同区）：“c1 · PIM：响应 0.849
  （区域响应明显）……c1 · TruFor：响应 0.877（区域响应明显），
  同区可靠性 0.777（较高）……两位专家的自有热区实际相交，mask IoU
  0.622……可作为同区响应。” 但模型仍判 Real/Not tampered。
- `eb_gen_024_cat__original`（水印）：报告把右下角 `Imagen` 水印与
  TruFor/PIM 高响应（mask IoU 0.528）写成局部编辑，仍判 Fake/Tampered；
  水印误报仍在。

结论：候选归属和分档投递已生效，局部误报 6→2、调用 157→138；但局部
检出 9→8、IoU 0.352→0.325、弃权 3→4，总体不变，不是明确净收益。
保留分支等审阅；独立 synthesis 报告轮、200 图和 SFT 后续单独做。

产物：`sft_data/evidence_review60_20261210/{rep,full60,comparison}/`；
`comparison/representative_text.md` 保留上述实际文本。

## 9. 局部采纳、补测与结案（2026-12-10，§14.113.2）

保留 §14.113.1 的候选归属和分档；本轮只改深判拿到局部证据后的采纳、
补测和结案。代码提交 `9787587f`。

1. **角色句**：`mllm/message_builder.py:DEEP_ROLE_GUIDANCE` 增加：

   > 你是一名图像取证分析员。请分别判断总体真假与局部编辑。局部编辑可能
   > 肉眼难辨，请结合专家响应的位置、同区可靠性和原图证据作判断。

2. **局部提示**：`state_machine/controller.py:_deep_local_evidence_note`
   明确：PIM 无自有候选时写「PIM 未在该区域提供佐证」；TruFor 低图级
   分数仍检查候选位置和同区可靠性；PROBE 支持总体 Fake 不停止局部判断；
   对每个影响裁决的候选写清原图区域、专家测量和采纳/排除理由；强自有
   候选不能被“生成纹理/画面自然”解释；水印/logo/文字/已有边界只排除
   对应候选；局部 Tampered 必须有局部 bbox 和局部 evidence_id。

3. **LAST CHECK 局部结案复核**：
   - `measured_tool_reported_missing`：报告把已测局部工具写成“未调用/
     未测量”时回交模型重写。只用本工具的别名匹配，避免把“PIM 未调用”
     误读成 TruFor 未调用。
   - `tampered_without_local_region`：Tampered 的全图 bbox、空区域或
     仅整图证据不算局部定位。
   - `tampered_without_strong_candidate`：Tampered 必须引用强档候选
     （TruFor 响应≥0.75 且同区可靠性≥0.60；PIM-only 需≥0.90，或有
     同区强 TruFor 支持）。
   复核只反馈，不替模型改标签。

4. **定向 4 张（v8）**：

   | 样本 | 真值 | 模型 | 调用 | 结论 |
   |---|---|---|---|---|
   | `autosplice__44747__edited` | Fake/Tampered | Fake/Tampered | probe,trufor | .903/rel .814 强候选被采纳 |
   | `eb_gen_026_bird__edited` | Fake/Tampered | Fake/Tampered | probe,trufor | .744/rel .414 只到中等；强档复核已报，模型仍保留 Tampered，证据纪律存疑 |
   | `eb_gen_024_cat__original` | Fake/Not tampered | Fake/Not tampered | probe,trufor,pim | 右下角 Imagen 水印与 PIM 重叠 IoU .528，按水印排除 |
   | `eb_gen_110_gecko__edited` | Fake/Tampered | Fake/Uncertain | probe,trufor | .735/rel .396，保守 Uncertain |

5. **完整 60 图（v8 vs §14.113.1）**：

   | 指标 | §14.113.1 | v8 |
   |---|---:|---:|
   | 总体判对 /60 | 53 | 51 |
   | 弃权 | 4 | 5 |
   | 真图误报 /24 | 1 | 2 |
   | Fake 检出 /36 | 32 | 32 |
   | 局部 Tampered /18 | 8 | 11 |
   | 局部弃权 /18 | 5 | 1 |
   | 局部误报 /42 | 2 | 2 |
   | 定位 IoU | 0.3246 | 0.4331 |
   | 专家调用 | 138 | 127 |
   | 一次调用判对 | 2 | 2 |

   局部增益：`67476 edited`、`026 edited`、`024 edited` 变为
   Tampered；`081 ostrich original`、`024 cat original` 不再误报。
   局部新误报：`026 bird original`（右下角水印漏识别）、
   `DIV2K 0824`（TruFor .832/rel .519 被写成 Tampered）。
   总体损失：`DIV2K 0858` Real→Uncertain、`DIV2K 0824`
   Real→Fake/Tampered、`51724 authentic` Real→Uncertain；
   总体增益：`DIV2K 0857` Uncertain→Real。

6. **结论**：局部召回和定位明显提升，调用下降，局部误报总数不变；
   但总体真伪 53→51、真图误报 1→2、弃权 4→5。弱候选被采纳并强制
   总体 Fake 是主要损失；强档复核只有反馈力，模型仍可忽略。因此
   本轮不是干净的净收益，保留分支、不合入 main。下一步应把弱候选
   禁止单独支持 Tampered 做成硬校验，或重新校准同区可靠性阈值。

7. **产物**：`sft_data/evidence_review60_20261210/directed4_v8/`、
   `full60_v8_20261210/`、`full60_v8_20261210/comparison/`；
   `comparison/representative_text.md` 保留 7 张的实际投递和模型原文。

## 10. 结案状态与全局未测复核（2026-12-10，§14.113.3）

沿用 §14.113.2 的 LAST CHECK，只做两处结案修复。

1. **补测后更新理由**：`state_machine/controller.py:330`
   `_local_tool_reported_missing` 只匹配被否定的具体工具；
   `:411` `_local_closing_gap` 增加通用“局部未测量/未调用”检测。
   删除一次性总开关，改为 evidence-key 去重：每次新增局部测量都可
   再复核一次，同一证据状态不重复。已测、失败、未调用三种状态分开；
   0858 应写“TruFor 已测，局部证据不足”，不能写“局部未测量”。

2. **总体 Uncertain + 全局未测**：`:531`
   `_whole_image_closing_gap` + `:2441` 起的触发块。只在总体
   Uncertain、PROBE 可用且未测/未失败、预算允许时退回一次，要求
   模型选择 `<call_probe>` 或说明 PROBE 不改变结论的理由。控制器
   不自动调用 PROBE、不改标签；同一 evidence state 只退回一次。

3. **实跑**：
   - 0858 自主 v3：Real/Not tampered，`probe,trufor`，2 次；report
     写 “trufor 未发现编辑痕迹”。固定 `probe,trufor,pim`：Real/
     Not tampered，3 次；report 写 “所有工具测量均支持图像为真实
     拍摄”。0858 v2 曾复现补测后仍写“局部未测量”，据此改成按
     证据状态重复复核。
   - 51724 自主 v3：Fake/Tampered，仅 `trufor`，1 次；没有进入
     总体 Uncertain 分支。固定 `trufor,pim`：首轮总体 Uncertain
     且写“整体真伪尚未测量”，触发 `whole_image_closing`；模型选择
     `<call_probe>`，执行后 PROBE 0.4184，最终 Uncertain/Uncertain，
     理由改为“PROBE 仅弱方向、证据不足”，不再写未测量。复核记录
     `after_check=called`、`called_tool=probe`。

4. 测试：`tests/test_local_closing_check.py` 覆盖通用局部未测、
   全局未测和 CLEAN 反例；`tests/test_shared_first_look_last_check.py`
   覆盖 `whole_image_closing` 端到端选择 PROBE。全套 1862 passed，
   6 skipped。

5. 产物：`sft_data/evidence_review60_20261210/fix2_0858_51724_v3_20261210/`、
   `fix2_51724_fixed_v2_20261210/`、`fix2_0858_fixed_20261210/`。
