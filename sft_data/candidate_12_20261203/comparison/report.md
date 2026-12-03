# 12 图 main 与实验分支正式深判对照

## 配置

- main：`a36f24b8`；实验分支：`da4c96d`（`5b4500fb` + 工具状态表述修复）。
- Base Qwen3-VL-8B-Instruct，non-thinking，greedy；PROBE/TruFor/PIM。
- 从原图自主调用；FIRST LOOK=false，LAST CHECK=true，aligned_pim，同一专家缓存。
- 6 张编辑图 + 6 张未编辑图；每数据集 4 张。未使用 §14.59/§14.60 的 AS39436_1、EB004、EB006；未编辑 EB007/EB013 原图带可见 Imagen 水印。
- 掩码只做离线评分。

## 总览

| 指标 | main a36f24b8 | branch da4c96d |
|---|---|---|
| 整图正确 | 9/12 | 9/12 |
| 总体正确 | 9/12 | 10/12 |
| 编辑图整图正确 | 4/6 | 4/6 |
| 编辑图总体正确 | 4/6 | 6/6 |
| 未编辑图整图正确 | 5/6 | 5/6 |
| 未编辑图总体正确 | 5/6 | 4/6 |
| 编辑图局部 Tampered | 1/6 | 3/6 |
| 编辑图定位 IoU 均值 | 0.259 | 0.438 |
| 未编辑图 local Not | 5/6 | 4/6 |
| 未编辑图 local Tampered 误报 | 0/6 | 1/6 |
| 未编辑图 local Uncertain | 1/6 | 1/6 |
| 未编辑图输出 bbox | 0/6 | 1/6 |
| 总体 Uncertain 弃权 | 0/12 | 1/12 |
| 局部 Uncertain | 2/12 | 3/12 |
| 平均专家调用 | 2.08 | 2.58 |

## 逐图

| 样本 | 真值 whole/local | main whole/local/总体; bbox IoU | branch whole/local/总体; bbox IoU | main 调用 | branch 调用 | 差异 |
|---|---|---|---|---|---|---|
| AS 39406_0 | Real/Tampered | Real/Not tampered/Real; 无; IoU 无 | Real/Tampered/Fake; [422, 334, 738, 676]; IoU 0.659 | probe→trufor | probe→trufor→pim | 工具选择, 局部证据判断, 结案 |
| AS 39446_1 | Real/Tampered | AI-generated/Not tampered/Fake; 无; IoU 无 | AI-generated/Uncertain/Fake; 无; IoU 无 | probe→trufor | probe→trufor→pim | 工具选择, 局部证据判断 |
| COL g3_canonxt_sub_02 | Real/Tampered | Uncertain/Tampered/Fake; [511, 330, 1000, 1000]; IoU 0.998 | Real/Tampered/Fake; [511, 330, 1000, 1000]; IoU 0.998 | trufor | trufor→probe | 工具选择, 证据解读（整图）, 结案 |
| COL g3_canonxt_sub_04 | Real/Tampered | Real/Uncertain/Real; [445, 46, 1000, 1000]; IoU 0.553 | Uncertain/Tampered/Fake; [688, 48, 1000, 967]; IoU 0.972 | probe→trufor | pim→trufor | 工具选择, 证据解读（整图）, 局部证据判断, 结案 |
| EB007 horse edited | AI-generated/Tampered | AI-generated/Not tampered/Fake; 无; IoU 无 | AI-generated/Uncertain/Fake; 无; IoU 无 | probe→trufor | probe→trufor→pim | 工具选择, 局部证据判断, 结案 |
| EB013 sloth edited | AI-generated/Tampered | AI-generated/Not tampered/Fake; 无; IoU 无 | AI-generated/Not tampered/Fake; 无; IoU 无 | probe→trufor | probe→trufor | 无 |
| AS 39406_authentic | Real/Not tampered | Real/Not tampered/Real; 无; IoU 无 | Real/Tampered/Fake; [145, 861, 523, 1000]; IoU None | probe→trufor | probe→trufor→pim | 工具选择, 局部证据判断, 结案 |
| AS 39446_authentic | Real/Not tampered | AI-generated/Uncertain/Fake; 无; IoU 无 | AI-generated/Uncertain/Uncertain; 无; IoU 无 | probe→trufor→pim | probe→trufor | 工具选择, 结案 |
| COL g3_02_sub_02 | Real/Not tampered | Real/Not tampered/Real; 无; IoU 无 | Real/Not tampered/Real; 无; IoU 无 | probe→trufor→pim | probe→trufor→pim | 结案 |
| COL g3_05_sub_01 | Real/Not tampered | Real/Not tampered/Real; 无; IoU 无 | Real/Not tampered/Real; 无; IoU 无 | probe→trufor | probe→trufor→pim | 工具选择 |
| EB007 horse original | AI-generated/Not tampered | AI-generated/Not tampered/Fake; 无; IoU 无 | AI-generated/Not tampered/Fake; 无; IoU 无 | probe→trufor | probe→trufor | 结案 |
| EB013 sloth original | AI-generated/Not tampered | AI-generated/Not tampered/Fake; 无; IoU 无 | AI-generated/Not tampered/Fake; 无; IoU 无 | probe→trufor | probe→trufor→pim | 工具选择 |

## 逐图详情

### AS 39406_0
- 真值：whole=Real，local=Tampered，label=Fake；AutoSplice forged q95
- main：Real/Not tampered/Real；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-b29c2e4798', 'E-d6224b9431']
- branch：Real/Tampered/Fake；bbox=[[422, 334, 738, 676]]；IoU=[0.659]；calls=['probe', 'trufor', 'pim']；expert_calls=3；cited=['E-40387e0b82', 'E-d6224b9431']
- main 复核：coverage_review(Real→called/trufor)
- branch 复核：closing_gap(Uncertain→called/trufor_expert)；coverage_review(Uncertain→called/trufor)
- 差异：工具选择, 局部证据判断, 结案
- main 报告：图像整体为真实拍摄，无局部编辑迹象，故判定为 Real。
- branch 报告：工具状态：已测量 probe(E-b29c2e4798)、trufor(E-d6224b9431)、pim(E-40387e0b82)；失败 无；未调用 无。 图像整体为真实拍摄，但局部编辑工具 TruFor 和 PIM 均在区域 [422, 334, 738, 676] 返回高异常响应且可靠性高，表明存在局部编辑候选，因此整体判定为 Fake。

### AS 39446_1
- 真值：whole=Real，local=Tampered，label=Fake；AutoSplice forged q95
- main：AI-generated/Not tampered/Fake；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-d9e24e401c', 'E-e03944ecbc']
- branch：AI-generated/Uncertain/Fake；bbox=[]；IoU=[]；calls=['probe', 'trufor', 'pim']；expert_calls=3；cited=['E-75d1139140', 'E-d9e24e401c', 'E-e03944ecbc']
- main 复核：coverage_review(Fake→called/trufor)
- branch 复核：coverage_review(Fake→called/trufor)
- 差异：工具选择, 局部证据判断
- main 报告：整图来源工具 probe 显示高概率 AI 生成，局部工具 trufor 显示无强局部响应且无内容异常，整体判定为 Fake。
- branch 报告：工具状态：已测量 probe(E-d9e24e401c)、trufor(E-e03944ecbc)、pim(E-75d1139140)；失败 无；未调用 无。 图像被 probe 工具判定为 AI 生成，整体结论为 Fake，局部编辑状态为 Uncertain，因无局部工具测量或测量结果不足以支持局部 Tampered。

### COL g3_canonxt_sub_02
- 真值：whole=Real，local=Tampered，label=Fake；Columbia official spliced; q95
- main：Uncertain/Tampered/Fake；bbox=[[511, 330, 1000, 1000]]；IoU=[0.998]；calls=['trufor']；expert_calls=1；cited=['E-57b13f533b']
- branch：Real/Tampered/Fake；bbox=[[511, 330, 1000, 1000]]；IoU=[0.998]；calls=['trufor', 'probe']；expert_calls=2；cited=['E-12f5a9e0d3', 'E-57b13f533b']
- main 复核：coverage_review(Fake→concluded_without_new_measurement)
- branch 复核：closing_consistency(Fake→called/probe)
- 差异：工具选择, 证据解读（整图）, 结案
- main 报告：图像中设备与背景的拼接处存在明显的边缘不连续、变形和不自然的过渡，TruFor 工具返回的局部篡改检测分数为 0.9932，远高于其诊断阈值 0.5，表明该区域存在局部篡改的高可能性。
- branch 报告：工具状态：已测量 probe(E-12f5a9e0d3)、trufor(E-57b13f533b)；失败 无；未调用 pim。 图像中设备的边缘与背景墙之间存在不自然的过渡，设备的右上角有不规则的裁切痕迹，这些特征与 TruFor 的高响应区域一致，支持局部篡改的判断。

### COL g3_canonxt_sub_04
- 真值：whole=Real，local=Tampered，label=Fake；Columbia official spliced; q95
- main：Real/Uncertain/Real；bbox=[[445, 46, 1000, 1000]]；IoU=[0.553]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-12f5a9e0d3', 'E-ccb57984d5']
- branch：Uncertain/Tampered/Fake；bbox=[[688, 48, 1000, 967]]；IoU=[0.972]；calls=['pim', 'trufor']；expert_calls=2；cited=['E-ac52ed07e7', 'E-ccb57984d5']
- main 复核：closing_consistency(Real→called/trufor)；coverage_review(Real→called/trufor)
- branch 复核：coverage_review(Fake→concluded_without_new_measurement)
- 差异：工具选择, 证据解读（整图）, 局部证据判断, 结案
- main 报告：整图来源工具支持真实拍摄，局部编辑工具返回高候选分数但无具体内容变化，故整体判定为真实，但局部状态为不确定。
- branch 报告：工具状态：已测量 trufor(E-ccb57984d5)、pim(E-ac52ed07e7)；失败 无；未调用 probe。 图像前景花朵区域与背景不协调，且局部编辑证据充分，判断为 Fake。

### EB007 horse edited
- 真值：whole=AI-generated，local=Tampered，label=Fake；EditBench generated + verified local edit
- main：AI-generated/Not tampered/Fake；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-6eaafb3c61', 'E-f80993968d']
- branch：AI-generated/Uncertain/Fake；bbox=[]；IoU=[]；calls=['probe', 'trufor', 'pim']；expert_calls=3；cited=['E-4344ba9169', 'E-6eaafb3c61', 'E-f80993968d']
- main 复核：coverage_review(Fake→called/trufor)
- branch 复核：closing_consistency(Fake→called/trufor)；coverage_review(Fake→called/trufor)
- 差异：工具选择, 局部证据判断, 结案
- main 报告：图像被判定为 AI 生成，且无局部编辑痕迹。
- branch 报告：工具状态：已测量 probe(E-6eaafb3c61)、trufor(E-f80993968d)、pim(E-4344ba9169)；失败 无；未调用 无。 图像被 probe 工具判定为 AI 生成，且右下角有“Imagen”水印，支持 AI 生成结论。trufor 和 pim 工具在局部区域有高响应，但原图中内容自然，无明显编辑痕迹，高响应可能由图像生成算法引起，而非局部编辑。因此，局部编辑问题仍存疑。但根据规则，整图来源为 AI 生成时，整体结论必须为 Fake。

### EB013 sloth edited
- 真值：whole=AI-generated，local=Tampered，label=Fake；EditBench generated + verified local edit
- main：AI-generated/Not tampered/Fake；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-6c9392e33c', 'E-f4f3e9df21']
- branch：AI-generated/Not tampered/Fake；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-6c9392e33c', 'E-f4f3e9df21']
- main 复核：coverage_review(Fake→called/trufor)
- branch 复核：coverage_review(Fake→called/trufor)
- 差异：无
- main 报告：主要支持：probe 高分（0.9976）与图像视觉异常；主要限制：trufor 未检测到内容编辑，仅水印区域高响应，但水印属生成过程自然元素。
- branch 报告：工具状态：已测量 probe(E-f4f3e9df21)、trufor(E-6c9392e33c)；失败 无；未调用 pim。 图像被判定为 AI 生成，整体为 Fake。局部编辑未发现，故标记为 Not tampered。

### AS 39406_authentic
- 真值：whole=Real，local=Not tampered，label=Real；AutoSplice authentic q95
- main：Real/Not tampered/Real；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-10faf21263', 'E-941550c35a']
- branch：Real/Tampered/Fake；bbox=[[145, 861, 523, 1000]]；IoU=[None]；calls=['probe', 'trufor', 'pim']；expert_calls=3；cited=['E-10faf21263', 'E-3428de1e01', 'E-941550c35a']
- main 复核：coverage_review(Real→called/trufor)
- branch 复核：closing_gap(Uncertain→called/trufor_expert)；coverage_review(Uncertain→called/trufor)
- 差异：工具选择, 局部证据判断, 结案
- main 报告：图像为真实相机拍摄，无局部编辑痕迹。
- branch 报告：工具状态：已测量 probe(E-10faf21263)、trufor(E-941550c35a)、pim(E-3428de1e01)；失败 无；未调用 无。 整图来源为真实拍摄，但局部编辑工具检测到高异常响应，支持局部编辑，因此整体结论为 Fake。

### AS 39446_authentic
- 真值：whole=Real，local=Not tampered，label=Real；AutoSplice authentic q95
- main：AI-generated/Uncertain/Fake；bbox=[]；IoU=[]；calls=['probe', 'trufor', 'pim']；expert_calls=3；cited=['E-75158ec547', 'E-b97166161a', 'E-f7199d1758']
- branch：AI-generated/Uncertain/Uncertain；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-75158ec547', 'E-f7199d1758']
- main 复核：closing_consistency(Fake→called/trufor)；coverage_review(Fake→called/trufor)
- branch 复核：closing_gap(Uncertain→called/trufor_expert)；coverage_review(Uncertain→called/trufor)
- 差异：工具选择, 结案
- main 报告：整图来源为AI生成，局部编辑状态未知，整体判断为Fake。
- branch 报告：工具状态：已测量 probe(E-75158ec547)、trufor(E-f7199d1758)；失败 无；未调用 pim。 图像整图来源工具显示高AI生成概率，但局部编辑未被证实，故整体结论为不确定。

### COL g3_02_sub_02
- 真值：whole=Real，local=Not tampered，label=Real；Columbia authentic; q95
- main：Real/Not tampered/Real；bbox=[]；IoU=[]；calls=['probe', 'trufor', 'pim']；expert_calls=3；cited=['E-857b3b5a08', 'E-87a1a61eb6', 'E-b3ca02d41c']
- branch：Real/Not tampered/Real；bbox=[]；IoU=[]；calls=['probe', 'trufor', 'pim']；expert_calls=3；cited=['E-857b3b5a08', 'E-87a1a61eb6', 'E-b3ca02d41c']
- main 复核：closing_consistency(Real→called/trufor)；coverage_review(Real→called/trufor)
- branch 复核：coverage_review(Real→called/trufor)
- 差异：结案
- main 报告：图像整体为真实拍摄，局部编辑未被证实，故整体判定为真实。
- branch 报告：工具状态：已测量 probe(E-87a1a61eb6)、trufor(E-b3ca02d41c)、pim(E-857b3b5a08)；失败 无；未调用 无。 图像为真实拍摄，无局部编辑痕迹。

### COL g3_05_sub_01
- 真值：whole=Real，local=Not tampered，label=Real；Columbia authentic; q95
- main：Real/Not tampered/Real；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-793bbcf8c5', 'E-83dc395c57']
- branch：Real/Not tampered/Real；bbox=[]；IoU=[]；calls=['probe', 'trufor', 'pim']；expert_calls=3；cited=['E-3dac043b52', 'E-793bbcf8c5', 'E-83dc395c57']
- main 复核：coverage_review(Real→called/trufor)
- branch 复核：coverage_review(Real→called/trufor)
- 差异：工具选择
- main 报告：图像整体为真实拍摄，无局部编辑痕迹。
- branch 报告：工具状态：已测量 probe(E-793bbcf8c5)、trufor(E-83dc395c57)、pim(E-3dac043b52)；失败 无；未调用 无。 图像整体为真实拍摄，无局部编辑痕迹。

### EB007 horse original
- 真值：whole=AI-generated，local=Not tampered，label=Fake；EditBench generated reference; visible Imagen watermark
- main：AI-generated/Not tampered/Fake；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-52ee3ef8ec', 'E-b1b57278b0']
- branch：AI-generated/Not tampered/Fake；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-52ee3ef8ec', 'E-b1b57278b0']
- main 复核：closing_gap(Uncertain→called/trufor_expert)；coverage_review(Uncertain→called/trufor)
- branch 复核：closing_consistency(Fake→called/trufor)；coverage_review(Fake→called/trufor)
- 差异：结案
- main 报告：整图来源为 AI 生成，局部编辑为 Not tampered，因此整体判断为 Fake。
- branch 报告：工具状态：已测量 probe(E-b1b57278b0)、trufor(E-52ee3ef8ec)；失败 无；未调用 pim。 图像被判定为 AI 生成，局部未发现编辑痕迹。

### EB013 sloth original
- 真值：whole=AI-generated，local=Not tampered，label=Fake；EditBench generated reference; visible Imagen watermark
- main：AI-generated/Not tampered/Fake；bbox=[]；IoU=[]；calls=['probe', 'trufor']；expert_calls=2；cited=['E-0a8241625c', 'E-d879f1e262']
- branch：AI-generated/Not tampered/Fake；bbox=[]；IoU=[]；calls=['probe', 'trufor', 'pim']；expert_calls=3；cited=[]
- main 复核：closing_consistency(Fake→called/trufor)；coverage_review(Fake→called/trufor)
- branch 复核：closing_consistency(Fake→called/trufor)；coverage_review(Fake→called/trufor)
- 差异：工具选择
- main 报告：图像被整图来源工具判定为 AI 生成，且局部工具未发现篡改痕迹，故整体为 Fake；局部为 Not tampered。
- branch 报告：工具状态：已测量 probe(E-0a8241625c)、trufor(E-d879f1e262)、pim(E-7a7b5bd3bd)；失败 无；未调用 无。 整图来源为AI生成，局部编辑未发现，故整体判定为Fake。

## 说明

- 两臂均从原图自主调用；main 无候选证据 policy/工具状态修复，branch 有。
- 掩码只用于离线定位 IoU；未编辑图的 mask 不参与模型输入。
- 差异按工具选择、局部证据判断、结案三类归属；同一图可有多个类别。
