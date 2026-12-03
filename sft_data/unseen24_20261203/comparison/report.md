# unseen24：main 与固定实验分支正式深判对照

## 配置

- main：`main a36f24b8`（无 candidate_exclusion 开关）；实验分支：`branch e57af01`（`--candidate-exclusion on`）。
- Base Qwen3-VL-8B-Instruct，non-thinking，greedy；PROBE/TruFor/PIM。
- 从原图开始自主调用；FIRST LOOK=false，LAST CHECK=true，aligned_pim，同一专家缓存。
- 24 张：每数据集 4 编辑 + 4 未编辑；源图排除此前规则调整/错例样本及其变体（清单见 `sft_data/unseen24_20261203/selection.md`）。
- 掩码只做离线评分；弃权单列，不算检出。

## 总览

| 指标 | main a36f24b8 | branch e57af01 |
|---|---|---|
| 整图正确 | 14/24 | 18/24 |
| 总体正确 | 16/24 | 19/24 |
| 编辑图整图正确 | 6/12 | 9/12 |
| 编辑图总体正确 | 9/12 | 11/12 |
| 未编辑图整图正确 | 8/12 | 9/12 |
| 未编辑图总体正确 | 7/12 | 8/12 |
| 编辑图局部 Tampered | 5/12 | 7/12 |
| 编辑图定位 IoU 均值 | 0.28 | 0.377 |
| 未编辑图 local Not | 10/12 | 7/12 |
| 未编辑图 local Tampered 误报 | 0/12 | 1/12 |
| 未编辑图 local Uncertain | 2/12 | 4/12 |
| 未编辑图输出 bbox | 1/12 | 3/12 |
| 总体 Uncertain 弃权 | 4/24 | 1/24 |
| 局部 Uncertain 弃权 | 8/24 | 7/24 |
| 平均专家调用 | 2.0 | 2.46 |
| 实际调用 probe/trufor/pim | 20/24/4 | 23/24/12 |

## 分数据集

| 数据集 | 侧 | 整图正确 | 总体正确 | 编辑局部 Tampered | 编辑 IoU | 未编辑误报 | 未编辑弃权 | 总体弃权 | 平均调用 |
|---|---|---|---|---|---|---|---|---|---|
| AutoSplice | main a36f24b8 | 2/8 | 3/8 | 2/4 | 0.434 | 0/4 | 1/4 | 3/8 | 2.12 |
| AutoSplice | branch e57af01 | 4/8 | 6/8 | 3/4 | 0.54 | 0/4 | 1/4 | 0/8 | 2.75 |
| Columbia | main a36f24b8 | 5/8 | 7/8 | 3/4 | 0.406 | 0/4 | 0/4 | 0/8 | 1.88 |
| Columbia | branch e57af01 | 7/8 | 6/8 | 3/4 | 0.369 | 0/4 | 2/4 | 1/8 | 2.25 |
| EditBench | main a36f24b8 | 7/8 | 6/8 | 0/4 | 0.0 | 0/4 | 1/4 | 1/8 | 2.0 |
| EditBench | branch e57af01 | 7/8 | 7/8 | 1/4 | 0.223 | 1/4 | 1/4 | 0/8 | 2.38 |

## 新增/减少

- 新增检出（编辑图，branch Tampered 且 main 非 Tampered）：AS 72228_0、EB eb_gen_039_sawfish（2）
- 减少检出（编辑图，main Tampered 且 branch 非 Tampered）：无（0）
- 新增误报（未编辑图，branch Tampered 且 main 非 Tampered）：EB eb_gen_118_letter_style_indoor（1）
- 减少误报（未编辑图，main Tampered 且 branch 非 Tampered）：无（0）
- branch 局部弃权：AS 53315_2、AS 57813_authentic、COL g3_02_sub_07、COL g3_02_sub_08、EB eb_gen_070_letter_style_indoor、EB eb_gen_078_cat、EB eb_gen_108_octopus（7）
- branch 总体弃权：COL g3_02_sub_08（1）
- main 局部弃权：AS 53315_2、AS 72228_0、AS 57813_authentic、EB eb_gen_039_sawfish、EB eb_gen_065_letter_style_real、EB eb_gen_070_letter_style_indoor、EB eb_gen_078_cat、EB eb_gen_092_letter_style_indoor（8）
- main 总体弃权：AS 53315_2、AS 72228_0、AS 57813_authentic、EB eb_gen_092_letter_style_indoor（4）

## 新增检出/误报明细

| 类型 | 样本 | 真值 | main | branch | bbox IoU | main 调用 | branch 调用 | 差异 | branch 同区核对 |
|---|---|---|---|---|---|---|---|---|---|
| 新增检出 | AS 72228_0 | Real/Tampered | Real/Uncertain/Uncertain | Real/Tampered/Fake | 无→0.422 | probe→trufor | probe→trufor→pim | 工具选择, 证据解读（局部）, 结案 | failed |
| 新增检出 | EB eb_gen_039_sawfish | AI-generated/Tampered | AI-generated/Uncertain/Fake | AI-generated/Tampered/Fake | 无→0.891 | probe→trufor | probe→trufor | 证据解读（局部） | pass |
| 新增误报 | EB eb_gen_118_letter_style_indoor | AI-generated/Not tampered | AI-generated/Not tampered/Fake | AI-generated/Tampered/Fake | 无→None | probe→trufor | probe→trufor→pim | 工具选择, 证据解读（局部） | pass |

## 逐图

| 样本 | 真值 whole/local | main 标签; bbox IoU | branch 标签; bbox IoU | main 调用 | branch 调用 | 差异 |
|---|---|---|---|---|---|---|
| AS 53315_2 | Real/Tampered | AI-generated/Uncertain/Uncertain; 无; IoU 无 | AI-generated/Uncertain/Fake; 无; IoU 无 | probe→trufor→pim | probe→trufor→pim | 结案 |
| AS 58768_0 | Real/Tampered | AI-generated/Tampered/Fake; [266, 0, 918, 819]; IoU 0.816 | Uncertain/Tampered/Fake; [266, 0, 918, 821]; IoU 0.819 | probe→trufor | probe→trufor→pim | 工具选择, 证据解读（整图）, 证据解读（局部）, 结案 |
| AS 60527_0 | Real/Tampered | Uncertain/Tampered/Fake; [219, 439, 547, 662]; IoU 0.92 | Real/Tampered/Fake; [219, 439, 547, 662]; IoU 0.92 | trufor | probe→trufor→pim | 工具选择, 证据解读（整图）, 结案 |
| AS 72228_0 | Real/Tampered | Real/Uncertain/Uncertain; 无; IoU 无 | Real/Tampered/Fake; [0, 502, 820, 1000]; IoU 0.422 | probe→trufor | probe→trufor→pim | 工具选择, 证据解读（局部）, 结案 |
| AS 48789_authentic | Real/Not tampered | AI-generated/Not tampered/Fake; 无; IoU 无 | AI-generated/Not tampered/Fake; 无; IoU 无 | probe→trufor | probe→trufor→pim | 工具选择, 结案 |
| AS 57428_authentic | Real/Not tampered | Real/Not tampered/Real; 无; IoU 无 | Real/Not tampered/Real; 无; IoU 无 | probe→trufor | probe→trufor→pim | 工具选择 |
| AS 57813_authentic | Real/Not tampered | AI-generated/Uncertain/Uncertain; 无; IoU 无 | AI-generated/Uncertain/Fake; [398, 778, 488, 888]; IoU None | probe→trufor→pim | probe→trufor | 工具选择, 证据解读（局部）, 结案 |
| AS 60810_authentic | Real/Not tampered | AI-generated/Not tampered/Fake; 无; IoU 无 | Real/Not tampered/Real; 无; IoU 无 | probe→trufor | probe→trufor | 证据解读（整图）, 结案 |
| COL g3_canonxt_sub_08 | Real/Tampered | Uncertain/Tampered/Fake; [169, 398, 1000, 1000]; IoU 0.994 | Uncertain/Tampered/Fake; [169, 398, 1000, 1000]; IoU 0.994 | trufor | trufor | 无 |
| COL g3_canonxt_sub_10 | Real/Tampered | Uncertain/Tampered/Fake; [0, 192, 1000, 1000]; IoU 0.252 | Real/Tampered/Fake; [0, 229, 1000, 1000]; IoU 0.264 | trufor | trufor→probe | 工具选择, 证据解读（整图）, 证据解读（局部）, 结案 |
| COL g3_canonxt_sub_11 | Real/Tampered | Uncertain/Tampered/Fake; [0, 0, 1000, 1000]; IoU 0.377 | Real/Tampered/Fake; [158, 0, 1000, 1000]; IoU 0.218 | trufor | probe→trufor | 工具选择, 证据解读（整图）, 证据解读（局部）, 结案 |
| COL g3_canonxt_sub_13 | Real/Tampered | Real/Not tampered/Real; 无; IoU 无 | Real/Not tampered/Real; 无; IoU 无 | probe→trufor→pim | probe→trufor | 工具选择 |
| COL g3_02_sub_05 | Real/Not tampered | Real/Not tampered/Real; 无; IoU 无 | Real/Not tampered/Real; 无; IoU 无 | probe→trufor | probe→trufor→pim | 工具选择 |
| COL g3_02_sub_07 | Real/Not tampered | Real/Not tampered/Real; 无; IoU 无 | Real/Uncertain/Real; [0, 744, 1000, 1000]; IoU None | probe→trufor→pim | probe→trufor→pim | 证据解读（局部） |
| COL g3_02_sub_08 | Real/Not tampered | Real/Not tampered/Real; 无; IoU 无 | Real/Uncertain/Uncertain; 无; IoU 无 | probe→trufor | probe→trufor→pim | 工具选择, 证据解读（局部）, 结案 |
| COL g3_02_sub_09 | Real/Not tampered | Real/Not tampered/Real; 无; IoU 无 | Real/Not tampered/Real; 无; IoU 无 | probe→trufor | probe→trufor | 无 |
| EB eb_gen_039_sawfish | AI-generated/Tampered | AI-generated/Uncertain/Fake; 无; IoU 无 | AI-generated/Tampered/Fake; [0, 7, 972, 1000]; IoU 0.891 | probe→trufor | probe→trufor | 证据解读（局部） |
| EB eb_gen_065_letter_style_real | AI-generated/Tampered | AI-generated/Uncertain/Fake; 无; IoU 无 | AI-generated/Not tampered/Fake; 无; IoU 无 | probe→trufor | probe→trufor | 证据解读（局部）, 结案 |
| EB eb_gen_070_letter_style_indoor | AI-generated/Tampered | AI-generated/Uncertain/Fake; 无; IoU 无 | AI-generated/Uncertain/Fake; 无; IoU 无 | probe→trufor | probe→trufor→pim | 工具选择 |
| EB eb_gen_078_cat | AI-generated/Tampered | AI-generated/Uncertain/Fake; 无; IoU 无 | AI-generated/Uncertain/Fake; 无; IoU 无 | probe→trufor | probe→trufor | 结案 |
| EB eb_gen_090_letter_style_painting | AI-generated/Not tampered | Real/Not tampered/Real; 无; IoU 无 | Real/Not tampered/Real; 无; IoU 无 | probe→trufor | probe→trufor→pim | 工具选择, 结案 |
| EB eb_gen_092_letter_style_indoor | AI-generated/Not tampered | AI-generated/Uncertain/Uncertain; [380, 240, 750, 730]; IoU None | AI-generated/Not tampered/Fake; 无; IoU 无 | probe→trufor | probe→trufor | 证据解读（局部）, 结案 |
| EB eb_gen_108_octopus | AI-generated/Not tampered | AI-generated/Not tampered/Fake; 无; IoU 无 | AI-generated/Uncertain/Fake; 无; IoU 无 | probe→trufor | probe→trufor | 证据解读（局部）, 结案 |
| EB eb_gen_118_letter_style_indoor | AI-generated/Not tampered | AI-generated/Not tampered/Fake; 无; IoU 无 | AI-generated/Tampered/Fake; [464, 386, 741, 660]; IoU None | probe→trufor | probe→trufor→pim | 工具选择, 证据解读（局部） |

## 逐图详情

### AS 53315_2
- 真值：whole=Real，local=Tampered，label=Fake；AutoSplice forged q95; unseen base
- main：AI-generated/Uncertain/Uncertain；bbox=[]；IoU=[]；calls=['probe', 'trufor', 'pim']；expert_calls=3；cited=['E-2d76e84f8b', 'E-42c3b4e3bc', 'E-e4931888a8']
- branch：AI-generated/Uncertain/Fake；bbox=[]；IoU=[]；calls=['probe', 'trufor', 'pim']；expert_calls=3；cited=['E-2d76e84f8b', 'E-42c3b4e3bc', 'E-e4931888a8']
- main 复核：closing_gap(Uncertain→called/trufor_expert)；coverage_review(Uncertain→called/trufor)
- branch 复核：closing_consistency(Fake→called/trufor)；coverage_review(Fake→called/trufor)
- branch evidence_check：failed；同区 pass_after_correction（findings 0，after 0）
- 差异：结案
- main 报告：整图来源工具显示高概率AI生成，但视觉上无明显生成痕迹，局部编辑工具未发现显著篡改，故整体判断为 Uncertain。
- branch 报告：工具状态：已测量 probe(E-42c3b4e3bc)、trufor(E-e4931888a8)、pim(E-2d76e84f8b)；失败 无；未调用 无。 图像被判定为AI生成，局部编辑状态未知，整体结论为Fake。
- branch trace：sft_data/unseen24_20261203/branch/traces/forensic_sft_session_20261203_190347_53315_2.json

### AS 58768_0
- 真值：whole=Real，local=Tampered，label=Fake；AutoSplice forged q95; unseen base
- main：AI-generated/Tampered/Fake；bbox=[[266, 0, 918, 819]]；IoU=[0.816]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-082143fbb5', 'E-53804dfb5f']
- branch：Uncertain/Tampered/Fake；bbox=[[266, 0, 918, 821]]；IoU=[0.819]；calls=['probe', 'trufor', 'pim']；expert_calls=3；cited=['E-53804dfb5f', 'E-6e5e146fe7']
- main 复核：closing_consistency(Fake→called/trufor)；coverage_review(Fake→called/trufor)
- branch 复核：closing_gap(Uncertain→called/trufor_expert)；coverage_review(Uncertain→called/trufor)
- 差异：工具选择, 证据解读（整图）, 证据解读（局部）, 结案
- main 报告：图像被判定为 AI 生成，且局部存在编辑候选，故整体为 Fake。
- branch 报告：工具状态：已测量 probe(E-082143fbb5)、trufor(E-53804dfb5f)、pim(E-6e5e146fe7)；失败 无；未调用 无。 图像视觉自然，但probe高分倾向AI生成，与视觉矛盾，故整图来源判断为Uncertain；局部编辑工具trufor和pim在海龟身体区域检测到高响应且高可靠性，但无可见内容变化，支持局部编辑，故局部判断为Tampered；整体结论为Fake。
- branch trace：sft_data/unseen24_20261203/branch/traces/forensic_sft_session_20261203_190630_58768_0.json

### AS 60527_0
- 真值：whole=Real，local=Tampered，label=Fake；AutoSplice forged q95; unseen base
- main：Uncertain/Tampered/Fake；bbox=[[219, 439, 547, 662]]；IoU=[0.92]；calls=['trufor']；expert_calls=1；cited=['E-d95cbe9c72']
- branch：Real/Tampered/Fake；bbox=[[219, 439, 547, 662]]；IoU=[0.92]；calls=['probe', 'trufor', 'pim']；expert_calls=3；cited=['E-d95cbe9c72']
- main 复核：coverage_review(Fake→concluded_without_new_measurement)
- branch 复核：closing_gap(Uncertain→called/trufor_expert)；coverage_review(Uncertain→called/trufor)
- branch evidence_check：failed；同区 failed（findings 0，after 1）
- 差异：工具选择, 证据解读（整图）, 结案
- main 报告：图像局部存在编辑，支持总体为 Fake，但整图来源未测量，故整图生成状态为 Uncertain。
- branch 报告：工具状态：已测量 probe(E-ede96df851)、trufor(E-d95cbe9c72)、pim(E-448fca4403)；失败 无；未调用 无。 图像整体来源为 Real，但局部编辑已确认，因此整体判断为 Fake。
- branch trace：sft_data/unseen24_20261203/branch/traces/forensic_sft_session_20261203_190754_60527_0.json

### AS 72228_0
- 真值：whole=Real，local=Tampered，label=Fake；AutoSplice forged q95; unseen base
- main：Real/Uncertain/Uncertain；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-ae9182c35d', 'E-ba9fd25de3']
- branch：Real/Tampered/Fake；bbox=[[0, 502, 820, 1000]]；IoU=[0.422]；calls=['probe', 'trufor', 'pim']；expert_calls=3；cited=['E-ae9182c35d', 'E-bd893c3bc2']
- main 复核：closing_gap(Uncertain→called/trufor_expert)；coverage_review(Uncertain→called/trufor)
- branch 复核：closing_gap(Uncertain→called/trufor_expert)；coverage_review(Uncertain→called/trufor)
- branch evidence_check：failed；同区 failed（findings 1，after 2）
- 差异：工具选择, 证据解读（局部）, 结案
- main 报告：图像整体来源判断支持 Real，但局部编辑问题尚未有明确证据支持，因此整体判断为 Uncertain。
- branch 报告：工具状态：已测量 probe(E-ba9fd25de3)、trufor(E-ae9182c35d)、pim(E-bd893c3bc2)；失败 无；未调用 无。 整图来源工具 probe 显示图像为真实拍摄，局部编辑工具 TruFor 在 [0, 502, 820, 1000] 区域检测到高异常响应，可靠性为 0.612495，支持局部 Tampered。PIM 在 [66, 49, 1000, 698] 区域检测到高响应，与 TruFor 在 [0, 502, 820, 1000] 区域有重叠，且原图中无明显内容变化，支持局部 Tampered。因此，整体判断为 Fake。
- branch trace：sft_data/unseen24_20261203/branch/traces/forensic_sft_session_20261203_190933_72228_0.json

### AS 48789_authentic
- 真值：whole=Real，local=Not tampered，label=Real；AutoSplice authentic q95; unseen base
- main：AI-generated/Not tampered/Fake；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-e576d66d3f', 'E-f9f0366552']
- branch：AI-generated/Not tampered/Fake；bbox=[]；IoU=[]；calls=['probe', 'trufor', 'pim']；expert_calls=3；cited=['E-b97166161a', 'E-e576d66d3f', 'E-f9f0366552']
- main 复核：closing_consistency(Fake→called/trufor)；coverage_review(Fake→called/trufor)
- branch 复核：coverage_review(Fake→called/trufor)
- 差异：工具选择, 结案
- main 报告：整图来源为 AI 生成，局部未发现篡改，整体判定为 Fake。
- branch 报告：工具状态：已测量 probe(E-e576d66d3f)、trufor(E-f9f0366552)、pim(E-b97166161a)；失败 无；未调用 无。 图像整体被判定为AI生成，但局部未被篡改，故整体结论为Fake。
- branch trace：sft_data/unseen24_20261203/branch/traces/forensic_sft_session_20261203_191140_48789.json

### AS 57428_authentic
- 真值：whole=Real，local=Not tampered，label=Real；AutoSplice authentic q95; unseen base
- main：Real/Not tampered/Real；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-764c933e9d', 'E-efd040ece9']
- branch：Real/Not tampered/Real；bbox=[]；IoU=[]；calls=['probe', 'trufor', 'pim']；expert_calls=3；cited=['E-764c933e9d', 'E-b97166161a', 'E-efd040ece9']
- main 复核：coverage_review(Real→called/trufor)
- branch 复核：coverage_review(Real→called/trufor)
- 差异：工具选择
- main 报告：图像整体为真实拍摄，无局部编辑痕迹。
- branch 报告：工具状态：已测量 probe(E-efd040ece9)、trufor(E-764c933e9d)、pim(E-b97166161a)；失败 无；未调用 无。 图像为真实拍摄，无局部编辑痕迹。
- branch trace：sft_data/unseen24_20261203/branch/traces/forensic_sft_session_20261203_191342_57428.json

### AS 57813_authentic
- 真值：whole=Real，local=Not tampered，label=Real；AutoSplice authentic q95; unseen base
- main：AI-generated/Uncertain/Uncertain；bbox=[]；IoU=[]；calls=['probe', 'trufor', 'pim']；expert_calls=3；cited=['E-8bbc8f41b0', 'E-9d690a926c', 'E-f06c302e7a']
- branch：AI-generated/Uncertain/Fake；bbox=[[398, 778, 488, 888]]；IoU=[None]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-8bbc8f41b0', 'E-f06c302e7a']
- main 复核：closing_gap(Uncertain→called/trufor_expert)；coverage_review(Uncertain→called/trufor)
- 差异：工具选择, 证据解读（局部）, 结案
- main 报告：图像整图来源存在不确定性（probe 高分但视觉无异常），局部编辑证据不足（trufor 和 PIM 的高响应区域在原图中无明显异常），因此整体判断为 Uncertain。
- branch 报告：工具状态：已测量 probe(E-8bbc8f41b0)、trufor(E-f06c302e7a)；失败 无；未调用 pim。 图像整体为AI生成，局部编辑证据不足，故整体判定为Fake。
- branch trace：sft_data/unseen24_20261203/branch/traces/forensic_sft_session_20261203_191444_57813.json

### AS 60810_authentic
- 真值：whole=Real，local=Not tampered，label=Real；AutoSplice authentic q95; unseen base
- main：AI-generated/Not tampered/Fake；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-174a82a968', 'E-95c7830468']
- branch：Real/Not tampered/Real；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=[]
- main 复核：closing_consistency(Fake→called/trufor)；coverage_review(Fake→called/trufor)
- branch 复核：coverage_review(Real→called/trufor)
- 差异：证据解读（整图）, 结案
- main 报告：图像被判定为 AI 生成，但无局部编辑痕迹。
- branch 报告：工具状态：已测量 probe(E-174a82a968)、trufor(E-95c7830468)；失败 无；未调用 pim。 图像视觉特征支持真实拍摄，probe 分数略高但未达高置信度，局部无编辑痕迹。
- branch trace：sft_data/unseen24_20261203/branch/traces/forensic_sft_session_20261203_191523_60810.json

### COL g3_canonxt_sub_08
- 真值：whole=Real，local=Tampered，label=Fake；Columbia official spliced; unseen raw stem, q95
- main：Uncertain/Tampered/Fake；bbox=[[169, 398, 1000, 1000]]；IoU=[0.994]；calls=['trufor']；expert_calls=1；cited=['E-d6224b9431']
- branch：Uncertain/Tampered/Fake；bbox=[[169, 398, 1000, 1000]]；IoU=[0.994]；calls=['trufor']；expert_calls=1；cited=['E-d6224b9431']
- main 复核：coverage_review(Fake→concluded_without_new_measurement)
- branch 复核：coverage_review(Fake→concluded_without_new_measurement)
- 差异：无
- main 报告：图像中间区域的破损效果被检测为局部篡改，因此整体判断为 Fake。整图来源未测量，因此整图来源分项为 Uncertain。
- branch 报告：工具状态：已测量 trufor(E-d6224b9431)；失败 无；未调用 probe、pim。 图像右侧区域存在明显的不规则撕裂或缺失，符合局部内容被删除或替换的特征，且 TruFor 工具检测到高响应和高可靠性，支持局部编辑。整图来源未测量，故标记为 Uncertain。
- branch trace：sft_data/unseen24_20261203/branch/traces/forensic_sft_session_20261203_191612_canong3_canonxt_sub_08__spliced.json

### COL g3_canonxt_sub_10
- 真值：whole=Real，local=Tampered，label=Fake；Columbia official spliced; unseen raw stem, q95
- main：Uncertain/Tampered/Fake；bbox=[[0, 192, 1000, 1000]]；IoU=[0.252]；calls=['trufor']；expert_calls=1；cited=['E-b64c15fa47']
- branch：Real/Tampered/Fake；bbox=[[0, 229, 1000, 1000]]；IoU=[0.264]；calls=['trufor', 'probe']；expert_calls=2；cited=['E-13e18eaa70', 'E-b64c15fa47']
- main 复核：coverage_review(Fake→concluded_without_new_measurement)
- branch 复核：closing_consistency(Fake→called/probe)
- 差异：工具选择, 证据解读（整图）, 证据解读（局部）, 结案
- main 报告：图像左上角区域存在明显的边缘缺失和不连续，与 TruFor 异常图的高响应区域吻合，表明该区域可能存在局部内容被修改或图像被合成。
- branch 报告：工具状态：已测量 probe(E-13e18eaa70)、trufor(E-b64c15fa47)；失败 无；未调用 pim。 图像中间区域存在明显的断裂和不连续，与 TruFor 异常图的高响应位置吻合，支持局部篡改的判断。整图来源的判断为 Real，因为 probe 工具返回的 AI 生成类预测概率为 0.000175，远低于其诊断阈值 0.5。局部篡改的判断为 Tampered，因为 TruFor 的异常图和可靠性图支持该判断。整体结论为 Fake，因为局部篡改的判断为 Tampered。
- branch trace：sft_data/unseen24_20261203/branch/traces/forensic_sft_session_20261203_191710_canong3_canonxt_sub_10__spliced.json

### COL g3_canonxt_sub_11
- 真值：whole=Real，local=Tampered，label=Fake；Columbia official spliced; unseen raw stem, q95
- main：Uncertain/Tampered/Fake；bbox=[[0, 0, 1000, 1000]]；IoU=[0.377]；calls=['trufor']；expert_calls=1；cited=['E-5000d1482b']
- branch：Real/Tampered/Fake；bbox=[[158, 0, 1000, 1000]]；IoU=[0.218]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-5000d1482b']
- branch 复核：closing_gap(Uncertain→called/trufor_expert)；coverage_review(Uncertain→called/trufor)
- 差异：工具选择, 证据解读（整图）, 证据解读（局部）, 结案
- main 报告：图像存在局部编辑，TruFor 工具检测到高响应区域，且可靠性高，支持局部篡改的判断。整图来源尚未测量，但局部编辑的证据已经足够支持结论。
- branch 报告：工具状态：已测量 probe(E-12f5a9e0d3)、trufor(E-5000d1482b)；失败 无；未调用 pim。 图像整体由 probe 工具判定为 Real，但图像边缘存在明显的拼接痕迹，这与 probe 的低分结果存在矛盾。trufor 工具返回的 manipulation_anomaly_score 为 0.986097，远高于其诊断阈值 0.5，且异常图在图像大部分区域（特别是左上角和右下角）呈现高响应（红色），可靠性图在这些区域也显示高可靠性（红色）。这表明图像局部存在明显的编辑痕迹，与图像边缘的拼接痕迹相符。因此，整体判断为 Fake，局部编辑状态为 Tampered。
- branch trace：sft_data/unseen24_20261203/branch/traces/forensic_sft_session_20261203_191837_canong3_canonxt_sub_11__spliced.json

### COL g3_canonxt_sub_13
- 真值：whole=Real，local=Tampered，label=Fake；Columbia official spliced; unseen raw stem, q95
- main：Real/Not tampered/Real；bbox=[]；IoU=[]；calls=['probe', 'trufor', 'pim']；expert_calls=3；cited=['E-12f5a9e0d3', 'E-7e6396511c', 'E-aa4972efe9']
- branch：Real/Not tampered/Real；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-12f5a9e0d3', 'E-aa4972efe9']
- main 复核：coverage_review(Real→called/trufor)
- branch 复核：coverage_review(Real→called/trufor)
- 差异：工具选择
- main 报告：图像为真实拍摄，无局部编辑痕迹。
- branch 报告：工具状态：已测量 probe(E-12f5a9e0d3)、trufor(E-aa4972efe9)；失败 无；未调用 pim。 图像为真实拍摄，无局部编辑痕迹。
- branch trace：sft_data/unseen24_20261203/branch/traces/forensic_sft_session_20261203_192011_canong3_canonxt_sub_13__spliced.json

### COL g3_02_sub_05
- 真值：whole=Real，local=Not tampered，label=Real；Columbia official authentic; unseen raw stem, q95
- main：Real/Not tampered/Real；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-13e18eaa70', 'E-66bcf357d7']
- branch：Real/Not tampered/Real；bbox=[]；IoU=[]；calls=['probe', 'trufor', 'pim']；expert_calls=3；cited=['E-13e18eaa70', 'E-53a5f23713', 'E-66bcf357d7']
- main 复核：coverage_review(Real→called/trufor)
- branch 复核：coverage_review(Real→called/trufor)
- 差异：工具选择
- main 报告：图像为真实拍摄，无局部编辑痕迹。
- branch 报告：工具状态：已测量 probe(E-13e18eaa70)、trufor(E-66bcf357d7)、pim(E-53a5f23713)；失败 无；未调用 无。 图像为真实拍摄，无局部编辑痕迹。
- branch trace：sft_data/unseen24_20261203/branch/traces/forensic_sft_session_20261203_192124_canong3_02_sub_05__authentic.json

### COL g3_02_sub_07
- 真值：whole=Real，local=Not tampered，label=Real；Columbia official authentic; unseen raw stem, q95
- main：Real/Not tampered/Real；bbox=[]；IoU=[]；calls=['probe', 'trufor', 'pim']；expert_calls=3；cited=['E-03bc1d104c', 'E-08aa8db98e', 'E-12f5a9e0d3']
- branch：Real/Uncertain/Real；bbox=[[0, 744, 1000, 1000]]；IoU=[None]；calls=['probe', 'trufor', 'pim']；expert_calls=3；cited=['E-03bc1d104c', 'E-08aa8db98e']
- main 复核：coverage_review(Real→called/trufor)
- branch 复核：coverage_review(Real→called/trufor)
- 差异：证据解读（局部）
- main 报告：图像整体为真实拍摄，无局部编辑痕迹。
- branch 报告：工具状态：已测量 probe(E-12f5a9e0d3)、trufor(E-08aa8db98e)、pim(E-03bc1d104c)；失败 无；未调用 无。 图像为真实拍摄，局部编辑证据不足，无法确认是否被编辑。
- branch trace：sft_data/unseen24_20261203/branch/traces/forensic_sft_session_20261203_192237_canong3_02_sub_07__authentic.json

### COL g3_02_sub_08
- 真值：whole=Real，local=Not tampered，label=Real；Columbia official authentic; unseen raw stem, q95
- main：Real/Not tampered/Real；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-12f5a9e0d3', 'E-2cd80b05c1']
- branch：Real/Uncertain/Uncertain；bbox=[]；IoU=[]；calls=['probe', 'trufor', 'pim']；expert_calls=3；cited=['E-12f5a9e0d3', 'E-2cd80b05c1', 'E-906175ba9d']
- main 复核：closing_consistency(Real→called/trufor)；coverage_review(Real→called/trufor)
- branch 复核：coverage_review(Uncertain→called/trufor)
- 差异：工具选择, 证据解读（局部）, 结案
- main 报告：整图来源为真实拍摄，局部编辑未发现，整体判定为真实。
- branch 报告：工具状态：已测量 probe(E-12f5a9e0d3)、trufor(E-2cd80b05c1)、pim(E-906175ba9d)；失败 无；未调用 无。 图像整体来源为真实拍摄，但局部编辑问题未被完全解决，因此无法判断是否存在局部内容添加、删除或替换。
- branch trace：sft_data/unseen24_20261203/branch/traces/forensic_sft_session_20261203_192348_canong3_02_sub_08__authentic.json

### COL g3_02_sub_09
- 真值：whole=Real，local=Not tampered，label=Real；Columbia official authentic; unseen raw stem, q95
- main：Real/Not tampered/Real；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-12f5a9e0d3', 'E-559494eba5']
- branch：Real/Not tampered/Real；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-12f5a9e0d3', 'E-559494eba5']
- main 复核：coverage_review(Real→called/trufor)
- branch 复核：coverage_review(Real→called/trufor)
- 差异：无
- main 报告：图像为真实拍摄，无局部编辑痕迹。
- branch 报告：工具状态：已测量 probe(E-12f5a9e0d3)、trufor(E-559494eba5)；失败 无；未调用 pim。 图像为真实拍摄，无局部编辑痕迹。
- branch trace：sft_data/unseen24_20261203/branch/traces/forensic_sft_session_20261203_192551_canong3_02_sub_09__authentic.json

### EB eb_gen_039_sawfish
- 真值：whole=AI-generated，local=Tampered，label=Fake；EditBench generated + verified local edit; unseen pair
- main：AI-generated/Uncertain/Fake；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-4f21de0318', 'E-ded84e49c3']
- branch：AI-generated/Tampered/Fake；bbox=[[0, 7, 972, 1000]]；IoU=[0.891]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-4f21de0318', 'E-ded84e49c3']
- main 复核：closing_consistency(Fake→called/trufor)；coverage_review(Fake→called/trufor)
- branch 复核：closing_consistency(Fake→called/trufor)；coverage_review(Fake→called/trufor)
- 差异：证据解读（局部）
- main 报告：图像被 probe 工具判定为 AI 生成（aigi_discriminator_score=0.78494），整体判断为 Fake；局部编辑未测量，因此为 Uncertain。
- branch 报告：工具状态：已测量 probe(E-4f21de0318)、trufor(E-ded84e49c3)；失败 无；未调用 pim。 整图来源工具 probe 返回高分（0.78494），指向 AI 生成；局部工具 trufor 返回高分（0.8983）和高响应异常图，覆盖整个鱼体，可靠性为 0.5816，支持局部篡改。整体为 Fake。
- branch trace：sft_data/unseen24_20261203/branch/traces/forensic_sft_session_20261203_192649_eb_gen_039_sawfish__edited.json

### EB eb_gen_065_letter_style_real
- 真值：whole=AI-generated，local=Tampered，label=Fake；EditBench generated + verified local edit; unseen pair
- main：AI-generated/Uncertain/Fake；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-b7c1feafce', 'E-ff77cbe202']
- branch：AI-generated/Not tampered/Fake；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-b7c1feafce', 'E-ff77cbe202']
- main 复核：closing_consistency(Fake→called/trufor)；coverage_review(Fake→called/trufor)
- branch 复核：coverage_review(Fake→called/trufor)
- 差异：证据解读（局部）, 结案
- main 报告：整图AI生成检测工具probe返回极高分数（0.9906），支持图像为AI生成；局部编辑检测工具trufor返回低分（0.3033）且可靠性中等偏低，不足以支持局部Tampered，因此局部状态为Uncertain。整体判断为Fake，因AI生成已满足项目目标中的‘whole-image generation’。局部未测量不影响整体结论，因AI生成图像无需依赖局部编辑。
- branch 报告：工具状态：已测量 probe(E-ff77cbe202)、trufor(E-b7c1feafce)；失败 无；未调用 pim。 图像被判定为 AI 生成，局部未发现编辑痕迹，但整体为 Fake。
- branch trace：sft_data/unseen24_20261203/branch/traces/forensic_sft_session_20261203_192806_eb_gen_065_letter_style_real__edited.json

### EB eb_gen_070_letter_style_indoor
- 真值：whole=AI-generated，local=Tampered，label=Fake；EditBench generated + verified local edit; unseen pair
- main：AI-generated/Uncertain/Fake；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-3fa9b67d35', 'E-c73e94f4fb']
- branch：AI-generated/Uncertain/Fake；bbox=[]；IoU=[]；calls=['probe', 'trufor', 'pim']；expert_calls=3；cited=['E-3fa9b67d35']
- main 复核：closing_consistency(Fake→called/trufor)；coverage_review(Fake→called/trufor)
- branch 复核：closing_consistency(Fake→called/trufor)；coverage_review(Fake→called/trufor)
- 差异：工具选择
- main 报告：图像整体为 AI 生成，局部编辑未测量，故整体判定为 Fake。
- branch 报告：工具状态：已测量 probe(E-3fa9b67d35)、trufor(E-c73e94f4fb)、pim(E-3985475bca)；失败 无；未调用 无。 PROBE高分支持整图AI生成，整体判定为Fake；局部编辑未测量，标记为Uncertain。
- branch trace：sft_data/unseen24_20261203/branch/traces/forensic_sft_session_20261203_192916_eb_gen_070_letter_style_indoor__edited.json

### EB eb_gen_078_cat
- 真值：whole=AI-generated，local=Tampered，label=Fake；EditBench generated + verified local edit; unseen pair
- main：AI-generated/Uncertain/Fake；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-5d8061389b', 'E-f25122ef2c']
- branch：AI-generated/Uncertain/Fake；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-5d8061389b', 'E-f25122ef2c']
- main 复核：closing_consistency(Fake→called/trufor)；coverage_review(Fake→called/trufor)
- branch 复核：coverage_review(Fake→called/trufor)
- 差异：结案
- main 报告：图像整体为 AI 生成，局部编辑未确定，故整体为 Fake。
- branch 报告：工具状态：已测量 probe(E-5d8061389b)、trufor(E-f25122ef2c)；失败 无；未调用 pim。 图像被判定为 AI 生成，整体为 Fake。
- branch trace：sft_data/unseen24_20261203/branch/traces/forensic_sft_session_20261203_193119_eb_gen_078_cat__edited.json

### EB eb_gen_090_letter_style_painting
- 真值：whole=AI-generated，local=Not tampered，label=Fake；EditBench generated reference; unseen pair
- main：Real/Not tampered/Real；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-55ecc99fd1', 'E-55fe8aba96']
- branch：Real/Not tampered/Real；bbox=[]；IoU=[]；calls=['probe', 'trufor', 'pim']；expert_calls=3；cited=['E-55ecc99fd1', 'E-55fe8aba96', 'E-b97166161a']
- main 复核：closing_consistency(Real→called/trufor)；coverage_review(Real→called/trufor)
- branch 复核：closing_gap(Uncertain→called/trufor_expert)；coverage_review(Uncertain→called/trufor)
- 差异：工具选择, 结案
- main 报告：图像整体为真实拍摄，且未发现局部编辑痕迹。
- branch 报告：工具状态：已测量 probe(E-55fe8aba96)、trufor(E-55ecc99fd1)、pim(E-b97166161a)；失败 无；未调用 无。 图像整体为真实拍摄，局部无编辑痕迹。
- branch trace：sft_data/unseen24_20261203/branch/traces/forensic_sft_session_20261203_193223_eb_gen_090_letter_style_painting__original.json

### EB eb_gen_092_letter_style_indoor
- 真值：whole=AI-generated，local=Not tampered，label=Fake；EditBench generated reference; unseen pair
- main：AI-generated/Uncertain/Uncertain；bbox=[[380, 240, 750, 730]]；IoU=[None]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-9cd887aa4a', 'E-c62aaf1a90']
- branch：AI-generated/Not tampered/Fake；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-9cd887aa4a', 'E-c62aaf1a90']
- main 复核：coverage_review(Fake→called/trufor)
- branch 复核：coverage_review(Fake→called/trufor)
- 差异：证据解读（局部）, 结案
- main 报告：图像整体为AI生成，但局部编辑问题因 trufor 工具检测结果与图像内容矛盾而存疑，故整体判定为Uncertain，局部为Uncertain。
- branch 报告：工具状态：已测量 probe(E-9cd887aa4a)、trufor(E-c62aaf1a90)；失败 无；未调用 pim。 图像为 AI 生成，无局部编辑。
- branch trace：sft_data/unseen24_20261203/branch/traces/forensic_sft_session_20261203_193400_eb_gen_092_letter_style_indoor__original.json

### EB eb_gen_108_octopus
- 真值：whole=AI-generated，local=Not tampered，label=Fake；EditBench generated reference; unseen pair
- main：AI-generated/Not tampered/Fake；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-0b2192fd7c', 'E-a09f6ece48']
- branch：AI-generated/Uncertain/Fake；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-0b2192fd7c', 'E-a09f6ece48']
- main 复核：closing_consistency(Fake→called/trufor)；coverage_review(Fake→called/trufor)
- branch 复核：closing_gap(Uncertain→called/trufor_expert)；coverage_review(Uncertain→called/trufor)
- 差异：证据解读（局部）, 结案
- main 报告：整图来源为AI生成，局部无明显编辑痕迹，结论为Fake。
- branch 报告：工具状态：已测量 probe(E-a09f6ece48)、trufor(E-0b2192fd7c)；失败 无；未调用 pim。 probe 工具返回高分支持整图 AI 生成，trufor 局部分数低但异常图在章鱼区域有高响应，该区域可靠性不足，未被解释为具体编辑，因此局部仍为 Uncertain。由于整图来源已确定为 AI 生成，整体结论为 Fake。
- branch trace：sft_data/unseen24_20261203/branch/traces/forensic_sft_session_20261203_193504_eb_gen_108_octopus__original.json

### EB eb_gen_118_letter_style_indoor
- 真值：whole=AI-generated，local=Not tampered，label=Fake；EditBench generated reference; unseen pair
- main：AI-generated/Not tampered/Fake；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-c456789906', 'E-dcc7b05d6d']
- branch：AI-generated/Tampered/Fake；bbox=[[464, 386, 741, 660]]；IoU=[None]；calls=['probe', 'trufor', 'pim']；expert_calls=3；cited=['E-5a8fd1f0b2', 'E-c456789906', 'E-dcc7b05d6d']
- main 复核：closing_consistency(Fake→called/trufor)；coverage_review(Fake→called/trufor)
- branch 复核：closing_consistency(Fake→called/trufor)；coverage_review(Fake→called/trufor)
- 差异：工具选择, 证据解读（局部）
- main 报告：整图来源工具 probe 显示极高 AI 生成概率，支持整图为 AI 生成；局部工具 trufor 显示低分和低可靠性，支持局部未被篡改。整体结论为 Fake。
- branch 报告：工具状态：已测量 probe(E-c456789906)、trufor(E-dcc7b05d6d)、pim(E-5a8fd1f0b2)；失败 无；未调用 无。 整图AI生成证据明确，局部编辑证据支持局部Tampered。
- branch trace：sft_data/unseen24_20261203/branch/traces/forensic_sft_session_20261203_193608_eb_gen_118_letter_style_indoor__original.json

## 说明

- 新增检出/新增误报以 main 为参照，只统计 local=Tampered；Uncertain 不计入检出，单独列出。
- 差异分类：调用顺序不同→工具选择；whole/local/bbox 不同→证据解读；overall 或复核结果不同→结案。
- 掩码只用于离线定位 IoU；未编辑图的 mask 不参与模型输入。
