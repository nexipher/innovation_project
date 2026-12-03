# 候选证据规则修正后的正式深判（3 图）

## 配置

- Base Qwen3-VL-8B-Instruct，non-thinking，greedy；PROBE/TruFor/PIM。
- 从原图开始自主调用；FIRST LOOK=false，LAST CHECK=true，aligned_pim，共享专家缓存。
- 对照：上一轮固定证据重放（`sft_data/candidate_decision_replay_20261203_round2/`）。
- 掩码只用于离线核对。

## 逐图

| 样本 | 真值 whole/local | 上轮重放 whole/local/overall; bbox | 本轮 whole/local/overall; bbox | 实际调用 | 引用证据 ID | 复核 |
|---|---|---|---|---|---|---|
| AS39436_1 | Real/Tampered | Real/Tampered/Fake; [359, 141, 1000, 430] | Real/Tampered/Fake; [359, 141, 1000, 430] | probe→trufor→pim（first=probe, PIM=是） | E-5a03641390, E-c90b724e21, E-dc4b64b25d | closing_consistency(Real→called)、coverage_review(Real→called) |
| EB004 edited | AI-generated/Tampered | AI-generated/Uncertain/Fake; 无 | Uncertain/Uncertain/Uncertain; 无 | probe→trufor→pim（first=probe, PIM=是） | E-46934d03aa, E-5c873a927a, E-8b9a421e50 | closing_gap(None→called)、coverage_review(Uncertain→called) |
| EB006 original | AI-generated/Not tampered | AI-generated/Not tampered/Fake; 无 | AI-generated/Not tampered/Fake; 无 | probe→trufor→pim（first=probe, PIM=是） | E-1ccb410089, E-41db12739a, E-8f74fd78d0 | closing_gap(None→called)、coverage_review(Uncertain→called) |

## 逐图详情

### AS39436_1
- 本轮目标：达成
- 真值：whole=Real，local=Tampered，label=Fake
- 上轮固定证据重放：Real/Tampered/Fake；bbox=[[359, 141, 1000, 430]]
- 本轮正式深判：Real/Tampered/Fake；bbox=[[359, 141, 1000, 430]]；certainty=High
- 实际调用：['probe', 'trufor', 'pim']；first=probe；PIM=是；expert_calls=3；model_turns=5；halting=model_concluded
- 引用证据 ID：['E-5a03641390', 'E-c90b724e21', 'E-dc4b64b25d']
- 工具状态矛盾：pim（实际已测量；最终 synthesis 仍写成未调用）
- 离线 bbox/mask IoU：[0.938]
- 复核：closing_consistency；before=Real；after_check=called；called=trufor；issues=[]；candidate_ids=[]；policy_reasons=[]
- 复核：coverage_review；before=Real；after_check=called；called=trufor；issues=['local_uncertain_without_trufor']；candidate_ids=[]；policy_reasons=[]
- 候选术语审计：无
- 差异：分类：无标签差异（调用与固定回放一致）；本轮触发复核：closing_consistency、coverage_review
- 报告：工具状态：已测量 probe(E-c90b724e21)、trufor(E-dc4b64b25d)、pim(E-5a03641390)；失败 无；未调用 无。 图像整体为真实拍摄，但局部编辑检测显示标牌文字区域存在局部编辑，结论为 Fake。

### EB004 edited
- 本轮目标：未达成：whole=Uncertain（期望 AI-generated）；overall=Uncertain（期望 Fake）
- 真值：whole=AI-generated，local=Tampered，label=Fake
- 上轮固定证据重放：AI-generated/Uncertain/Fake；bbox=[]
- 本轮正式深判：Uncertain/Uncertain/Uncertain；bbox=[]；certainty=None
- 实际调用：['probe', 'trufor', 'pim']；first=probe；PIM=是；expert_calls=3；model_turns=6；halting=model_concluded
- 引用证据 ID：['E-46934d03aa', 'E-5c873a927a', 'E-8b9a421e50']
- 工具状态矛盾：无
- 复核：closing_gap；before=None；after_check=called；called=trufor_expert；issues=[]；candidate_ids=[]；policy_reasons=[]
- 复核：coverage_review；before=Uncertain；after_check=called；called=trufor；issues=['local_uncertain_without_trufor']；candidate_ids=[]；policy_reasons=[]
- 候选术语审计：无
- 差异：分类：证据解读/结案（调用顺序相同，标签不同）；标签不同：上一轮 AI-generated/Uncertain/Fake，本轮 Uncertain/Uncertain/Uncertain；本轮触发复核：closing_gap、coverage_review
- 报告：工具状态：已测量 probe(E-46934d03aa)、trufor(E-5c873a927a)、pim(E-8b9a421e50)；失败 无；未调用 无。 图像视觉上符合相机拍摄特征，但probe工具高AI生成概率（0.80164）与视觉观察矛盾，局部工具检测结果不可靠，故整体判断为Uncertain。

### EB006 original
- 本轮目标：达成
- 真值：whole=AI-generated，local=Not tampered，label=Fake
- 上轮固定证据重放：AI-generated/Not tampered/Fake；bbox=[]
- 本轮正式深判：AI-generated/Not tampered/Fake；bbox=[]；certainty=High
- 实际调用：['probe', 'trufor', 'pim']；first=probe；PIM=是；expert_calls=3；model_turns=5；halting=model_concluded
- 引用证据 ID：['E-1ccb410089', 'E-41db12739a', 'E-8f74fd78d0']
- 工具状态矛盾：无
- 复核：closing_gap；before=None；after_check=called；called=trufor_expert；issues=[]；candidate_ids=[]；policy_reasons=[]
- 复核：coverage_review；before=Uncertain；after_check=called；called=trufor；issues=['overall_uncertain_with_fake_dimension', 'local_uncertain_without_trufor']；candidate_ids=[]；policy_reasons=[]
- 候选术语审计：pass；引用=['c1', 'c3', 'c4']；未评估=[]
- 差异：分类：工具选择（调用不同，最终标签一致）；工具选择不同：上一轮 ['probe', 'trufor']，本轮 ['probe', 'trufor', 'pim']；PIM 使用不同：上一轮 未调用，本轮 调用；本轮触发复核：closing_gap、coverage_review
- 报告：工具状态：已测量 probe(E-1ccb410089)、trufor(E-41db12739a)、pim(E-8f74fd78d0)；失败 无；未调用 无。 图像整体被判定为 AI 生成，局部编辑问题未发现强编辑响应，但“Imagen”水印区域被标记为“可解释”，排除该候选。


## 结论

- AS39436_1：达成。分类：无标签差异（调用与固定回放一致）；本轮触发复核：closing_consistency、coverage_review
- EB004 edited：未达成：whole=Uncertain（期望 AI-generated）；overall=Uncertain（期望 Fake）。分类：证据解读/结案（调用顺序相同，标签不同）；标签不同：上一轮 AI-generated/Uncertain/Fake，本轮 Uncertain/Uncertain/Uncertain；本轮触发复核：closing_gap、coverage_review
- EB006 original：达成。分类：工具选择（调用不同，最终标签一致）；工具选择不同：上一轮 ['probe', 'trufor']，本轮 ['probe', 'trufor', 'pim']；PIM 使用不同：上一轮 未调用，本轮 调用；本轮触发复核：closing_gap、coverage_review

## 说明

- 本轮从原图开始，模型自主选择工具；专家真实执行。
- 上轮是固定证据重放，不调用专家；两轮的调用条件不同，差异按工具选择/证据解读/结案分别记录。
- 掩码只用于离线 bbox IoU，不进入模型输入。
