# §14.199.8 深判 8 次系统失败逐条复核报告

- **数据来源**：复用 §14.199.7 已有 780 条真实会话中的 B0B2 深判 260 条；仅离线读取 kept traces / records / per_image 表，不重跑模型或专家。
- **复核对象**：§14.199.7 深判 B0B2 的 8 条 `formal=SYSTEM_FAILURE` 样本；所有样本都保留在正式250分母（正式评测按 SYSTEM_FAILURE 计错）。
- **方法**：逐条读取完整 `conversations`、`final_verdict.validation_pipeline.candidates/objective_facts/review_action_permission_audit/turn_accounting`、`trace.metadata.investigation_state_snapshots`、原始专家 token、`records.json` 和 §14.199.8 per-image 映射；对每条回答 7 问。
- **机器可读明细**：`analysis/deep8_failure_audit_14199_8.json`、`analysis/deep8_failure_audit_14199_8.csv`；最小复现：`analysis/deep8_validator_repros_14199_8.json`（脚本 `scripts/reproduce_deep8_validator_issues_14199_8.py`）。

## 1. 总览

| 样本 | 数据集 | 真值 | 实际调用 | 首轮 verdict/local | 最终 recorded | formal | 标签正确(overall/local) | 主因 | 新工程问题 |
|---|---|---|---|---|---|---|---|---|---|
| `e2928dc7d2111dc478cd` | OpenForensics | Fake/Tampered | probe | Uncertain/Uncertain | Uncertain/Uncertain | SYSTEM_FAILURE/SYSTEM_FAILURE | ✗/✗ | `model_error_plus_controller_feedback_contradiction_and_false_positive` | KI-14199.8-01, KI-14199.8-05 |
| `67b90ce369425e70dd01` | FFHQ-FM-Diffusion | Fake/Tampered | probe>trufor | Real/Not tampered | Real/Not tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | ✗/✗ | `model_true_error_plus_controller_false_positive_and_review_gap` | KI-14199.8-01, KI-14199.8-06 |
| `6536ada654766bb961b3` | FakeFlickr | Fake/Tampered | probe>trufor | Fake/Uncertain | Fake/Uncertain | SYSTEM_FAILURE/SYSTEM_FAILURE | ✓/✗ | `model_stale_reasoning_correction_failure_plus_scope_feedback_boundary` | KI-14199.8-04 |
| `cd2cc0a2ca486160ad87` | AutoSplice | Fake/Tampered | probe>trufor | Fake/Tampered | Fake/Tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | ✓/✓ | `controller_false_reject` | KI-14199.8-02 |
| `3f2d77518d747525baf6` | FakeFlickr | Fake/Tampered | probe>trufor | Fake/Not tampered | Fake/Not tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | ✓/✗ | `model_strong_candidate_miss_plus_controller_false_positive` | KI-14199.8-01, KI-14199.8-06 |
| `aa47004b12ee417c71d1` | FakeFlickr | Real/Not tampered | probe>trufor | Real/Uncertain | Real/Uncertain | SYSTEM_FAILURE/SYSTEM_FAILURE | ✓/✗ | `model_stale_reasoning_correction_failure_plus_scope_feedback_boundary` | KI-14199.8-04 |
| `b82d43efc82e42278891` | GenImage | Real/Not tampered | probe>trufor | Real/Uncertain | Real/Uncertain | SYSTEM_FAILURE/SYSTEM_FAILURE | ✓/✗ | `model_strong_candidate_miss_plus_controller_false_positive` | KI-14199.8-01, KI-14199.8-06 |
| `310b6dc725250979af48` | FFHQ-FM-GAN | Real/Not tampered | probe>trufor | Real/Not tampered | Real/Not tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | ✓/✓ | `controller_false_reject` | KI-14199.8-03 |

### 1.1 标签与拒绝链汇总

- **标签正确性（recorded vs 真值，非 formal）**：both correct 2/8（`cd2cc0a2ca486160ad87`、`310b6dc725250979af48`，均被控制器误拒）；overall 正确但 local 错 4/8（`6536…`、`3f2d…`、`aa470…`、`b82d…`）；overall/local 均错 2/8（`e292…`、`67b9…`）。
- **至少一处校验误报（false positive）**：6/8（`e292`、`67b9`、`cd2c`、`3f2d`、`b82d`、`310b`）；其余 `6536`、`aa470` 的 `local_measured_claimed_unmeasured` 对全文确为真实冲突（reasoning 残留“未测量”），但 report 字段已修正，反馈未指明段落。
- **被拒的工程主因**：控制器误拒（`cd2c`、`310b`，以及 `e292`/`67b9`/`3f2d`/`b82d` 的误报链）6/8；`6536`/`aa470` 为模型 reasoning 残留旧状态 + 校验范围/反馈定位问题。模型真实错误同时存在于 `e292`（未调用可用 trufor）、`67b9`（漏认强候选且标签全错）、`6536`（local Uncertain 不达 truth）、`3f2d`（承认强候选却排除）、`aa470`（local Uncertain 不达 truth）、`b82d`（漏认 c2 强候选且 local 错）。
- **可见的控制器/规则界面缺陷**：未调用 PIM 但描述 PIM 阴性结果——8 条中 **0 条**实际声称 PIM 阴性/未发现异常；但 4 条因“可调用状态 / 条件假设 / 工具能力说明”被 `fabricated_expert_result` 误报（`e292`、`67b9`、`3f2d`、`b82d`）。
- **测量状态 / 字段归属 / 数值精度**：`6536`/`aa470` 报告中已写 `trufor` 已测，但 `reasoning` 残留“尚未测量/局部编辑尚未测量”；`cd2c` 把明确写作“覆盖图像 22.2%”的 `area_fraction` 错配为 `reliability`；`310b` 把“响应区域极小（<0.02%）”的面积覆盖错配为 `mean_response < 0.02`（同时 v1 的“c2、c3 均低于 0.57”是模型真实数值错误，c2=0.573581>0.57，v3 已改为 >0.55）。
- **额外 final-only 纠正**：仅 `6536`、`aa470` 因普通 6 轮预算耗尽触发，均在二次输出逐字重复旧 reasoning 后以 `extra_final_correction_objective_validation_failed` 失败；其余 6 条 `budget_exhausted=false`，纠正机会在 evidence-correction 重写轮即被制止。

### 1.2 新工程问题与最小复现索引

| 问题 ID | 摘要 | 涉及样本 | 最小复现结果 | 运行时改动 |
|---|---|---|---|---|
| `KI-14199.8-01` | fabricated_expert_result 对未调用专家的可调用状态/条件假设/工具能力说明误报 | 3f2d77518d747525baf6, 67b90ce369425e70dd01, b82d43efc82e42278891, e2928dc7d2111dc478cd | reproduced=True | 无（本轮只记录） |
| `KI-14199.8-02` | misattributed_field 把 JSON suspicious_regions 中的 area_fraction 22.2% 错配为 reliability | — | reproduced=True | 无（本轮只记录） |
| `KI-14199.8-03` | fabricated_value 将 area_fraction 覆盖 <0.02% 错配为 mean_response < 0.02 | — | reproduced=True | 无（本轮只记录） |
| `KI-14199.8-04` | 局部测量状态校验扫描 reasoning+report 全文；report 已修正但 reasoning 残留旧句时反馈不指明段落 | — | reproduced=True | 无（本轮只记录） |
| `KI-14199.8-05` | LAST CHECK 允许补测与 certainty 仅重写提示合并后同一条反馈含互斥动作指令 | — | reproduced=True | 无（本轮只记录） |
| `KI-14199.8-06` | LAST CHECK 的 Not-tampered 强候选触发器漏掉无 overlap 的单专家 TruFor strong_candidate，也未使用预计算 strong_candidate | 3f2d77518d747525baf6, 67b90ce369425e70dd01, b82d43efc82e42278891 | reproduced=True | 无（本轮只记录） |

## 2. 逐条审计（7 问）

### 2.1 `e2928dc7d2111dc478cd`（OpenForensics；真值 Fake/Tampered）

- **trace**：`sft_data/eval260_version_selection_14199_7/deep/B0B2/eval260_batch03/traces/forensic_sft_session_20261226_020753_e2928dc7d2111dc478cd.json`
- **调用顺序 / 专家 token**：probe=E-f4f390290f (0.000417)；pim_called=False
- **首轮正式裁决**：Uncertain / Uncertain / certainty=Low；report：整图PROBE分数极低（0.0004），支持真实拍摄，但局部编辑未测量，无法判断是否存在局部篡改，故整体判定为Uncertain。
- **最终 recorded（被拒但保留）**：Uncertain / Uncertain；formal=SYSTEM_FAILURE/SYSTEM_FAILURE；failure_reason=correction_evidence_reference_failed；budget_exhausted=False
- **最终归因**：`model_error_plus_controller_feedback_contradiction_and_false_positive`；causes=['model_error', 'correction_flow', 'controller_false_positive']；标签正确 overall/local={'overall': False, 'local': False}；新问题=['KI-14199.8-01', 'KI-14199.8-05']
- **Q1**：实际只执行 probe（E-f4f390290f，aigi_discriminator_score=0.000417，方向 Real）；trufor、pim 均未调用（OFFLINE 共享缓存中 TruFor 分数 0.9921、存在强候选，但会话从未向模型投递）。
- **Q2**：首轮 formal v1（turn2）：verdict=Uncertain，local_manipulation=Uncertain，certainty=Low；报告：“整图PROBE分数极低（0.0004），支持真实拍摄，但局部编辑未测量，无法判断是否存在局部篡改，故整体判定为Uncertain。”理由：PROBE低分支持整图Real，但局部无任何测量，按规则不能写Not tampered，故局部/整体Uncertain。
- **Q3**：共有两类 finding：(a) v1 的 certainty_invalid（真实schema错误：Uncertain 时 certainty 必须 null；代码 state_machine/validation_pipeline.py label_consistency 校验，实际是模型字段错误）；(b) v2/v3 的 fabricated_expert_result：触发句为“已执行记录显示局部工具trufor、pim仍可调用”，被截取为“已执行记录显示局部工具trufor”，代码 utils/evidence_ledger.py:2120-2153（_sentence_findings；_is_claim 把“显示”当结果动词，且“仍可调用”未被 _is_non_execution_status_clause 识别为状态句，_named_sources 把 trufor 绑定为未执行专家）。真实事实：会话只执行 probe，trufor/pim 未产生 token；“仍可调用”是工具可用性状态，不是专家测量结果，属控制器误报。
- **Q4**：控制器纠正信息不完整且互相冲突：turn2 的 LAST CHECK 文本同时合并了 (i) 结论字段检查/仅重写段“本轮是结案/仅重写裁决轮…不要调用任何工具”（utils/certainty.py:74-81）与 (ii) 普通调查段“本轮按普通调查/裁决协议执行…继续调查 <call_x>（可用 trufor、pim）”（mllm/output_protocol.py:78-95；controller.py:6472-6516 合并）。实际权限审计 permission=normal, allowed_actions=[call_one_untried_expert, rewrite_verdict], allowed_tools=[trufor,pim], model_turns_remaining=4, expert_calls_remaining=4。模型却按“不可再调用工具”改写了 v2；之后 fabricated_expert_result 反馈只说未执行专家、不能再调用，进入仅重写纠正，预算虽未耗尽（turns 4/6, experts 1/5）但已无补测机会。
- **Q5**：v2 把 certainty 改为 null，但仍 Uncertain/Uncertain；v3 与 v2 逐字相同，仍被 fabricated_expert_result 拒绝；final_status=correction_evidence_reference_failed，budget_exhausted=false，record.verdict=Uncertain（formal 判 SYSTEM_FAILURE）。不存在“纠正成正确结论但因旧状态被拒”，因为模型从未调用 trufor，结论本身仍错。
- **Q6**：原结论不正确（truth=Fake/Tampered；recorded=Uncertain/Uncertain，整图与局部均错）。报告字段“局部编辑未测量”在最终时点仍是事实（确实未调用），错误在模型放弃可调用的补测与反馈互相矛盾；不是“结论正确被误拒”。
- **Q7**：最终归因：模型错误为主（未调用可用 trufor，按“局部未测”判 Uncertain；且把“仅重写”当成禁止调用），叠加控制器纠正流程缺陷（合并反馈互斥指令，KI-14199.8-05）与控制器误拒（可用性句被判 fabricated_expert_result，KI-14199.8-01）。

### 2.2 `67b90ce369425e70dd01`（FFHQ-FM-Diffusion；真值 Fake/Tampered）

- **trace**：`sft_data/eval260_version_selection_14199_7/deep/B0B2/eval260_batch04/traces/forensic_sft_session_20261226_021940_67b90ce369425e70dd01.json`
- **调用顺序 / 专家 token**：probe=E-320a0d1665 (0.048487)；trufor=E-6e330d9d31 (0.17571)；pim_called=False
- **首轮正式裁决**：Real / Not tampered / certainty=High；report：图像整体为真实拍摄，无局部编辑迹象。PROBE 分数极低支持整图真实，TruFor 未发现强异常候选，其响应区域均为自然结构，不支持局部篡改。
- **最终 recorded（被拒但保留）**：Real / Not tampered；formal=SYSTEM_FAILURE/SYSTEM_FAILURE；failure_reason=correction_evidence_reference_failed；budget_exhausted=False
- **最终归因**：`model_true_error_plus_controller_false_positive_and_review_gap`；causes=['model_error', 'controller_false_positive', 'rule_boundary']；标签正确 overall/local={'overall': False, 'local': False}；新问题=['KI-14199.8-01', 'KI-14199.8-06']
- **Q1**：实际执行 probe（E-320a0d1665，0.048487，方向 Real）与 trufor（E-6e330d9d31，图级分数 0.17571）；pim 未调用。TruFor 三个候选中 c2 为预计算强候选：mean_response=0.838423，reliability=0.902132，strong_candidate=true，bbox [0,981,218,1000]，area_percent≈0.27%。
- **Q2**：首轮/最终唯一正式 v1（turn3）：verdict=Real，local_manipulation=Not tampered，certainty=High；报告：“图像整体为真实拍摄，无局部编辑迹象。PROBE 分数极低支持整图真实，TruFor 未发现强异常候选，其响应区域均为自然结构，不支持局部篡改。”理由却同时承认 c2 响应 0.838/可靠性0.902为“最强候选”，却错误断言“所有候选均未达到强档标准”，以“图像边缘/背景结构”排除 c2。
- **Q3**：唯一 finding：fabricated_expert_result（PIM）。触发句：“PIM 若在相同区域返回高响应，也仅能说明该区域存在局部异常，但无法证明是内容编辑…”，实际截取 clause“也仅能说明该区域存在局部异常”。代码 utils/evidence_ledger.py:2120-2153（条件子句“PIM 若…”未更新/清除 subjects，逗号后第二个分句“也仅能说明…”因动词“说明”被 _is_claim 当结果断言，继承 pim_expert 主语）；_is_claim 仅对当前 clause 判条件，逗号切断“若”作用域。真实事实：PIM 未调用，句子是条件假设（“若…也仅能说明…”），不是 PIM 实际结果，属控制器误报。
- **Q4**：控制器纠正信息：仅一条 fabricated_expert_result 反馈（turn3 -> evidence correction），列出已执行 probe/trufor 与未执行 pim，引用“也仅能说明该区域存在局部异常”称虚构 pim 结果；信息对 PIM 未执行这一点正确，但对条件句定性错误；不允许补测，直接要求仅重写完整公式（本轮是结案/仅重写裁决轮，禁止调用工具）。预算未耗尽（normal turns 4/6，expert calls 2/5），但本次没有 LAST CHECK 发出（review_action_permission_audit 零轮），模型也未获任何关于强候选 c2 的复核提示。
- **Q5**：v2 与 v1 的 verdict/local/report/reasoning 实质相同（仍称 all candidates not strong，仍保留条件假设句），再次被同一 fabricated_expert_result 拒绝；final_status=correction_evidence_reference_failed，budget_exhausted=false，record=Real/Not tampered，formal=SYSTEM_FAILURE。纠正无效且真实错误（强候选误读）从未被纠正。
- **Q6**：原结论非正确：truth=Fake/Tampered；recorded=Real/Not tampered（overall/local 均错）。报告“TruFor 未发现强异常候选”本身是事实错误（c2 strong_candidate=true），不属“正确结论被拒”。
- **Q7**：最终归因：模型真实错误为主（漏读/误判 c2 强候选、结论全错），叠加控制器误拒（条件 PIM 句判 fabricated_expert_result，KI-14199.8-01）与 LAST CHECK 强候选触发漏检（无 overlap 导致无 LAST CHECK、未利用预计算 strong_candidate，KI-14199.8-06）。

### 2.3 `6536ada654766bb961b3`（FakeFlickr；真值 Fake/Tampered）

- **trace**：`sft_data/eval260_version_selection_14199_7/deep/B0B2/eval260_batch05/traces/forensic_sft_session_20261226_023614_6536ada654766bb961b3.json`
- **调用顺序 / 专家 token**：probe=E-20d673f3be (0.999927)；trufor=E-bdb9dbda74 (0.269414)；pim_called=False
- **首轮正式裁决**：Fake / Uncertain / certainty=High；report：整图由AI生成，证据来自PROBE的高分（0.999927），支持整体Fake。局部编辑未测量，故局部结论为Uncertain。
- **最终 recorded（被拒但保留）**：Fake / Uncertain；formal=SYSTEM_FAILURE/SYSTEM_FAILURE；failure_reason=extra_final_correction_objective_validation_failed；budget_exhausted=True
- **最终归因**：`model_stale_reasoning_correction_failure_plus_scope_feedback_boundary`；causes=['model_error', 'rule_boundary', 'correction_flow']；标签正确 overall/local={'overall': True, 'local': False}；新问题=['KI-14199.8-04']
- **Q1**：实际执行 probe（E-20d673f3be，0.999927）与 trufor（E-bdb9dbda74，图级分数 0.269414，候选 c1 响应 0.732/可靠性0.372，非强候选）；pim 未调用。
- **Q2**：首轮 formal v1（turn2，仅 probe 后）：Fake/Uncertain，certainty=High；报告“整图由AI生成…局部编辑未测量，故局部结论为Uncertain。”当时局部确实未测。LAST CHECK（coverage_review，local_uncertain_without_trufor）要求补测局部或说明；模型随后调用 trufor。完成 trufor 后的首次正式 v2（turn4）仍 Fake/Uncertain High，报告仍写“局部编辑未测量”，reasoning 写“当前尚未测量局部编辑”（此时已测量，真实事实错误）。
- **Q3**：finding：local_measured_claimed_unmeasured（measurement_state）。触发句：v2 “当前尚未测量局部编辑”；v3/v4/v5 “且局部编辑尚未测量”。代码 state_machine/validation_pipeline.py:703-713 将 raw_output（整段 reasoning+verdict）+ report/reasoning 拼接后扫描；:735-804 的 _LOCAL_MISSING_PATTERNS 命中，实际状态 local_measured=True（TruFor=E-bdb9dbda74）。真实事实：trufor 已实际测量并投递 token；但 final 的 reasoning 模板仍保留“尚未测量局部编辑/局部未测”旧句，属于全文真实事实冲突；结构化 report 字段在 v3 已改成“局部编辑已测量(trufor, E-bdb9dbda74)…”，报告的该子句并非旧状态。
- **Q4**：纠正信息：v1 LAST CHECK 完整准确（要求先 call trufor/pim 或说明）；permission=normal，allowed_actions=[call_one_untried_expert,rewrite_verdict]，allowed_tools=[trufor,pim]，turns_remaining=4，expert_calls_remaining=4，模型正确调用 trufor。v2 后 turn4 反馈准确引用“局部编辑尚未测量/已测量 TruFor=E-bdb9dbda74”，permission=normal? 审计显示第二轮的 permission 是 rewrite_verdict_only（allowed_actions=[rewrite_verdict_only], turns_remaining=2, experts=3）并进入证据纠正；但反馈称“结案文本”，未说明旧句只在 `<reasoning>`、report 已修正。之后 v4 evidence_correction 与 v5 extra_final_only（budget exhausted: normal turns 6/6 → extra 1 次）仍反复给同一句话，未给出段落定位或可删除句列表。
- **Q5**：v3/v4/v5 的 report 字段始终正确（已测量），但 reasoning 全文保留“局部编辑尚未测量”等旧句；三次纠正（v3, v4, v5）输出实际逐字相同；最终 extra_final_correction_objective_validation_failed，budget_exhausted=true，record=Fake/Uncertain，formal=SYSTEM_FAILURE。不是覆盖/旧状态引用错误，而是模型未改写 reasoning 且反馈未定位段落；纠正后报告字段正确、全文仍不一致。
- **Q6**：原结论部分正确：truth=Fake/Tampered；recorded=Fake/Uncertain（overall 正确、local 错误，c1非强候选，模型证据判断偏保守）。首轮 report 写“局部未测”在 v2 时是事实错误，v3 已修正；报告字段最终无“未测量”错误，但 reasoning 有；因此不能归为“结论正确被误拒”：整图标签正确是巧合于 Fake 真值，局部标签本就不对，且全文确含真实事实冲突。
- **Q7**：最终归因：模型纠正不完整/旧 reasoning 残留（真实事实冲突，模型错误为主）+ 规则/反馈边界（校验扫描 reasoning+report，反馈未定位 reasoning 段落，KI-14199.8-04）。控制器 finding 非误报。

### 2.4 `cd2cc0a2ca486160ad87`（AutoSplice；真值 Fake/Tampered）

- **trace**：`sft_data/eval260_version_selection_14199_7/deep/B0B2/eval260_batch06/traces/forensic_sft_session_20261226_025433_cd2cc0a2ca486160ad87.json`
- **调用顺序 / 专家 token**：probe=E-47e61605e2 (0.026218)；trufor=E-11d7cb54af (0.630864)；pim_called=False
- **首轮正式裁决**：Fake / Tampered / certainty=High；report：图像整体为真实拍摄，但局部可能存在编辑，因此整体为 Fake。
- **最终 recorded（被拒但保留）**：Fake / Tampered；formal=SYSTEM_FAILURE/SYSTEM_FAILURE；failure_reason=correction_evidence_reference_failed；budget_exhausted=False
- **最终归因**：`controller_false_reject`；causes=['controller_false_positive']；标签正确 overall/local={'overall': True, 'local': True}；新问题=['KI-14199.8-02']
- **Q1**：实际执行 probe（E-47e61605e2，0.026218）与 trufor（E-11d7cb54af，图级分数 0.630864）；TruFor c1 响应 0.688222、可靠性 0.639005、area_fraction 0.222072（22.2%）、strong_candidate=false；pim 未调用（共享缓存 PIM 有高响应/强候选但会话未投递）。
- **Q2**：首轮/最终正式 v1（turn3）：Fake/Tampered，certainty=High；报告：“图像整体为真实拍摄，但局部可能存在编辑，因此整体为 Fake。”理由/VLM suspicious_regions 写主要候选 c1（bbox [293,109,832,674]）响应0.688（区域响应中等），同区可靠性0.639（较高），覆盖图像22.2%，区域含主要文字，可能存在局部编辑；整体 Fake 因局部编辑。
- **Q3**：finding：misattributed_field。触发文本来自 structured `suspicious_regions` 的 reason JSON 片段：“TruFor 检测到该区域存在局部编辑候选，响应为 0.688（区域响应中等），同区可靠性为 0.639（较高），覆盖图像 22.2%…”。代码 utils/evidence_ledger.py:48-85（_split_clauses 把 `[` 当括号深度，JSON 数组内的逗号不再切分，整段 reason 变成同一 clause）；:2944-2979 的 area 模式未收录“覆盖图像”，:3023-3105 取最近前置角色“可靠性”；:2596-2627 将 0.222 判为 candidate_regions.c1.area_fraction 却被说成 reliability。真实事实：22.2%=area_fraction（0.222072），模型原文明确写“覆盖图像 22.2%”；0.639 才是 reliability。控制器误拒。
- **Q4**：控制器纠正信息不准确：v1 同时被 LAST CHECK（local_closing: tampered_without_strong_candidate；allowed_actions=[call_one_untried_expert,rewrite_verdict], allowed_tools=[pim], turns_rem=3, expert_calls_rem=3）与客观事实 misattributed_field 合并（objective_feedback_merged=true）。反馈引用该 JSON 片段称“0.222 是 area_fraction，不是句子所称的 reliability”，但模型实际写的是面积覆盖“覆盖图像 22.2%”，非可靠性；反馈未说明究竟哪段文字被误解析；随后 evidence correction 只允许重写（禁止调用），模型 v3 仅调整 reasoning 顺序/表达，仍保留正确句“覆盖图像 22.2%”，重复同一 finding。预算未耗尽（turns 5/6, experts 2/5）。
- **Q5**：v1/v2/v3 标签均 Fake/Tampered（与 truth 一致），v3 修改后仍在同一句保留“同区可靠性为0.639…覆盖图像22.2%”而再次被 misattributed_field 拒绝；final_status=correction_evidence_reference_failed，budget_exhausted=false；record=Fake/Tampered（完全正确），formal=SYSTEM_FAILURE。属于正确结论被误拒，不存在模型事实纠正失败。
- **Q6**：原结论标签完全正确（truth=Fake/Tampered）；报告字段/结构化字段引用的事实数值均正确（0.688响应、0.639可靠性、22.2%面积覆盖均与 token 一致）；报告措辞“图像整体为真实拍摄，但局部可能存在编辑，因此整体为 Fake”虽不够精确，但不是被拒原因也不是数值错误。误拒来自控制器把面积覆盖误配为可靠性。
- **Q7**：最终归因：控制器误拒（role/JSON 括号解析缺陷，KI-14199.8-02）。模型标签正确、引用正确；非模型真实事实错误。

### 2.5 `3f2d77518d747525baf6`（FakeFlickr；真值 Fake/Tampered）

- **trace**：`sft_data/eval260_version_selection_14199_7/deep/B0B2/eval260_batch07/traces/forensic_sft_session_20261226_030643_3f2d77518d747525baf6.json`
- **调用顺序 / 专家 token**：probe=E-fab4ba21bc (0.957055)；trufor=E-152d0c8793 (0.450741)；pim_called=False
- **首轮正式裁决**：Fake / Not tampered / certainty=High；report：图像整体为AI生成（PROBE高分支持），但局部无编辑证据（TruFor强候选c1无法被原图内容解释且无PIM复核），故整体判定为Fake。
- **最终 recorded（被拒但保留）**：Fake / Not tampered；formal=SYSTEM_FAILURE/SYSTEM_FAILURE；failure_reason=correction_evidence_reference_failed；budget_exhausted=False
- **最终归因**：`model_strong_candidate_miss_plus_controller_false_positive`；causes=['model_error', 'controller_false_positive', 'rule_boundary']；标签正确 overall/local={'overall': True, 'local': False}；新问题=['KI-14199.8-01', 'KI-14199.8-06']
- **Q1**：实际执行 probe（E-fab4ba21bc，0.957055）与 trufor（E-152d0c8793，图级分数 0.450741）；TruFor c1 响应 0.956615、可靠性 0.70382、strong_candidate=true（bbox [313,330,434,423]，占0.86%），c2 0.841/0.359、c3 0.764/0.487 非强；pim 未调用。
- **Q2**：首轮 formal v1（turn3）：Fake/Not tampered，certainty=High；报告：“图像整体为AI生成（PROBE高分支持），但局部无编辑证据（TruFor强候选c1无法被原图内容解释且无PIM复核），故整体判定为Fake。”理由明确承认 c1 符合强候选标准，却以“区域为自然过渡、无明显编辑痕迹、无具体结构解释、无PIM复核”将其排除，判 Not tampered。
- **Q3**：finding：fabricated_expert_result（PIM）。触发句：“当前 TruFor 的所有候选均已排除，PIM 的响应若在相同区域，也需结合原图内容判断，但无证据表明其能改变局部结论。”截取 clause“但无证据表明其能改变局部结论”。代码 utils/evidence_ledger.py:2120-2153（条件子句“PIM 的响应若…”设置 subjects=[pim_expert]；下一分句动词“表明”触发 _is_claim，继承 pim_expert，被当结果陈述），_is_claim 条件判断只作用于当前 clause，且否定/假设“无证据表明其能改变…”被误判为 PIM 结果。真实事实：PIM 未被调用；该句是假设/缺席证据判断，不是 PIM 实际测量结果，属控制器误报。
- **Q4**：控制器纠正信息不准确且未覆盖真正问题：LAST CHECK（turn3）触发的是候选排除复核但只列 c2/c3（low_reliability），完全没列强候选 c1（review_action_permission_audit: c2/c3 low_reliability；allows_retest=true, allowed_tools=[pim], turns_rem=3, experts_rem=3），并提示“若仍 Not tampered 说明这些候选为何不影响”；客观事实同时报 fabricated_expert_result（PIM 假设句）。v2/v3 反馈误把条件句当 PIM 结果，且未提示 c1 strong_candidate=true 必须采纳或给出具体同区结构；模型仅在 v2 增加 c2/c3 说明，仍保留 c1 排除和同一 PIM 句。预算未耗尽（turns 5/6, experts 2/5）。
- **Q5**：v2/v3 与 v1 标签相同（Fake/Not tampered），仅补充 c2/c3 讨论，未改变 c1 强候选排除；v3 逐字同 v2；被同一 fabricated_expert_result 拒绝，final_status=correction_evidence_reference_failed，budget_exhausted=false；record=Fake/Not tampered，formal=SYSTEM_FAILURE。纠正未解决真实错误，反而被控制器误报阻断。
- **Q6**：原结论非完全正确：truth=Fake/Tampered；recorded=Fake/Not tampered（overall 正确、local 错）。报告有真实事实/规则错误：c1 是预计算强候选（strong_candidate=true），按提示“强自有候选无法指出具体结构应支持 Tampered”；报告虽写“无法被原图内容解释”却据此排除，不能算正确结论被拒。
- **Q7**：最终归因：模型真实错误为主（强候选 c1 未采纳，局部判错），叠加控制器误拒（PIM 假设句 fabricated_expert_result，KI-14199.8-01）与 LAST CHECK 强候选漏列（未利用 strong_candidate/需 overlap，KI-14199.8-06）。

### 2.6 `aa47004b12ee417c71d1`（FakeFlickr；真值 Real/Not tampered）

- **trace**：`sft_data/eval260_version_selection_14199_7/deep/B0B2/eval260_batch08/traces/forensic_sft_session_20261226_032420_aa47004b12ee417c71d1.json`
- **调用顺序 / 专家 token**：probe=E-8901fb1a2d (4.5e-05)；trufor=E-38e5f92501 (0.834401)；pim_called=False
- **首轮正式裁决**：Real / Uncertain / certainty=Medium；report：图像整体为真实拍摄，PROBE 工具显示低 AI 生成嫌疑。但局部编辑尚未测量，无法确定是否存在局部编辑。
- **最终 recorded（被拒但保留）**：Real / Uncertain；formal=SYSTEM_FAILURE/SYSTEM_FAILURE；failure_reason=extra_final_correction_objective_validation_failed；budget_exhausted=True
- **最终归因**：`model_stale_reasoning_correction_failure_plus_scope_feedback_boundary`；causes=['model_error', 'rule_boundary', 'correction_flow']；标签正确 overall/local={'overall': True, 'local': False}；新问题=['KI-14199.8-04']
- **Q1**：实际执行 probe（E-8901fb1a2d，4.5e-05，方向 Real）与 trufor（E-38e5f92501，图级分数 0.834401）；主要候选 c1 响应 0.841/可靠性0.589（非强）；pim 未调用。
- **Q2**：首轮 formal v1（turn2，仅 probe 后）：Real/Uncertain，certainty=Medium；报告：“图像整体为真实拍摄，PROBE 工具显示低 AI 生成嫌疑。但局部编辑尚未测量，无法确定是否存在局部编辑。”当时局部未测。LAST CHECK coverage_review 要求补测；模型调用 trufor。完成 trufor 后的 v2（turn4）仍 Real/Uncertain Medium，报告已改为“trufor 工具检测到局部异常，但该异常区域与原图内容一致，无法确定是否为局部编辑”，但 reasoning 模板仍保留“但局部编辑尚未测量…目前尚未测量”等旧句（事实冲突）；v3/v4/v5 report 正确但 reasoning 仍残留。
- **Q3**：finding：local_measured_claimed_unmeasured。触发句：v2/v3 “但局部编辑尚未测量”；v4/v5 同句。代码 state_machine/validation_pipeline.py:703-713 拼 raw_output+report/reasoning 后扫描，:735-804 命中 _LOCAL_MISSING_PATTERNS，真实状态 local_measured=True（TruFor=E-38e5f92501）。真实事实：trufor 已测量；reasoning 确写“局部编辑尚未测量”、“目前尚未测量”，与工具状态直接矛盾；report 字段已写“trufor 工具检测到局部异常…”，report 子句无错。
- **Q4**：纠正信息：v1 LAST CHECK 准确（coverage_review local_uncertain_without_trufor；permission normal，allowed_actions=[call_one_untried_expert,rewrite_verdict]，allowed_tools=[trufor,pim]，turns_rem=4，experts_rem=4），模型正确调用 trufor。v2 后 turn4 反馈明确指出“具体问题表述：局部编辑尚未测量。请删除这类表述，明确写出已测量工具和 evidence_id”；事实与引用准确；后续 evidence_correction/extra_final_only 重复同一要求。权限第二轮为 rewrite_verdict_only（turns_rem=2, experts_rem=3）直至 normal turns 6/6 耗尽，extra_final_only 1 次；反馈不够定位“错误句在 reasoning 而非 report”，模型 v3 只稍微清理第一段仍留下 3 处旧句，v4/v5 完全重复。
- **Q5**：v2-v5 的 report 字段正确且写明 trufor 已测，但 reasoning 未清除“局部编辑尚未测量”；v4/v5 与 v3 逐字相同；extra_final_correction_objective_validation_failed，budget_exhausted=true，record=Real/Uncertain，formal=SYSTEM_FAILURE。纠正后标签仍未达 truth local（Not tampered），report 正确但全文事实冲突未修。
- **Q6**：原结论非完全正确：truth=Real/Not tampered；recorded=Real/Uncertain（overall 正确、local 错）。报告字段 v2 后事实正确（trufor 已测、区域与原图一致但无法确定）；被拒原因是 reasoning 残留旧状态句与反馈未定位段落的纠正失败；不是“正确结论被误拒”。
- **Q7**：最终归因：模型纠正失败/推理模板残留（真实事实冲突，主）+ 规则/反馈边界（校验含 reasoning、反馈不指明段落；KI-14199.8-04）；局部 Uncertain vs truth Not tampered 为模型证据判断偏保守。

### 2.7 `b82d43efc82e42278891`（GenImage；真值 Real/Not tampered）

- **trace**：`sft_data/eval260_version_selection_14199_7/deep/B0B2/eval260_batch10/traces/forensic_sft_session_20261226_034235_b82d43efc82e42278891.json`
- **调用顺序 / 专家 token**：probe=E-14b820cc4d (0.048758)；trufor=E-c300d0b9c7 (0.158782)；pim_called=False
- **首轮正式裁决**：Real / Uncertain / certainty=Medium；report：图像整体为真实拍摄，PROBE 工具分数低支持 Real。局部编辑尚未测量，无法确认是否存在局部篡改，故 local_manipulation 为 Uncertain。
- **最终 recorded（被拒但保留）**：Real / Uncertain；formal=SYSTEM_FAILURE/SYSTEM_FAILURE；failure_reason=correction_evidence_reference_failed；budget_exhausted=False
- **最终归因**：`model_strong_candidate_miss_plus_controller_false_positive`；causes=['model_error', 'controller_false_positive', 'rule_boundary']；标签正确 overall/local={'overall': True, 'local': False}；新问题=['KI-14199.8-01', 'KI-14199.8-06']
- **Q1**：实际执行 probe（E-14b820cc4d，0.048758，方向 Real）与 trufor（E-c300d0b9c7，图级分数 0.158782）；TruFor c1 0.641/0.548、c2 0.805293/0.832158 strong_candidate=true（bbox [965,466,1000,522]，area_percent≈0.14%）、c3 0.501/0.720；pim 未调用。
- **Q2**：首轮 formal v1（turn2，仅 probe 后）：Real/Uncertain，certainty=Medium；报告：“图像整体为真实拍摄，PROBE 工具分数低支持 Real。局部编辑尚未测量，无法确认是否存在局部篡改，故 local_manipulation 为 Uncertain。”当时局部未测；reasoning 还含规划式文字“调用 trufor 工具…因其能提供…”“调用 pim 工具…因其仅返回异常热图…”，被同时报 trufor/pim fabricated_expert_result（控制器误报）。LAST CHECK 要求补测；模型调用 trufor。完成 trufor 后 v2（turn4）仍 Real/Uncertain Medium，报告改为“局部编辑的测量结果不支持 Tampered，但也不能排除 Not tampered…”，reasoning 列出 c2 0.805/0.832 却错误说“所有候选均未达到强候选标准（TruFor强候选需响应≥0.75且可靠性≥0.60）”，并写“pim 工具尚未测量，但其仅返回异常热图…无法补充 trufor 的证据”。
- **Q3**：finding：fabricated_expert_result（PIM；v1 还有 trufor 同句）。触发句：v2/v3 “pim 工具尚未测量，但其仅返回异常热图，不提供图级分数和可靠性图，无法补充 trufor 的证据。”截取 clause“但其仅返回异常热图”；v1 中“调用 pim 工具进行局部编辑检测，因其仅返回异常热图…”也被报 trufor+pim。代码 utils/evidence_ledger.py:2120-2153：前句“pim 工具尚未测量”作为状态子句存 status_subjects=[pim_expert]，后续“但其…”由 _STATUS_ANAPHORA_RE（“其”）绑定回未执行 pim，而“返回”在 RESULT_VERBS 中使 _is_claim=true。真实事实：PIM 未调用；句子是工具能力说明，不是 PIM 实际结果，属控制器误报。
- **Q4**：控制器纠正信息不准确：v1 LAST CHECK 合并 closing_consistency + coverage_review（permission normal, allowed_actions=[call_one_untried_expert,rewrite_verdict], allowed_tools=[trufor,pim], turns_rem=4, expert_calls_rem=4）并把 pim/trufor 能力句误报 fabricated_expert_result；模型按提示调用 trufor 正确。v2 后反馈只允许重写（证明阶段 evidence correction）并再次误报 PIM capacity 句，称“pim_expert 在本会话没有产生任何 token，句子却陈述了它的结果”；没有提示 c2 strong_candidate=true 被模型误读，也没有要求排除强候选的具体结构；预算未耗尽（turns 5/6, experts 2/5）。
- **Q5**：v2/v3 标签均 Real/Uncertain（overall 正确、local 错）；v3 与 v2 逐字相同；被 fabricated_expert_result 拒绝，final_status=correction_evidence_reference_failed，budget_exhausted=false；record=Real/Uncertain，formal=SYSTEM_FAILURE。模型未纠正真实错误（c2 强候选误判），同时控制器误报阻断。
- **Q6**：原结论非完全正确：truth=Real/Not tampered；recorded=Real/Uncertain（overall 正确、local 错）。报告称“局部测量结果不支持Tampered，但也不能排除Not tampered”与 c2 strong_candidate=true 的事实/规则冲突（强候选应支持 Tampered，除非给出具体同区结构；模型未能解释强候选）。不属“正确结论被拒”，但整体 Real 若仅看 overall 是对的。
- **Q7**：最终归因：模型真实错误为主（漏认 c2 强候选并误称所有候选非强，局部 Uncertain 不达 truth）+ 控制器误拒（PIM 能力说明判虚构结果，KI-14199.8-01）+ LAST CHECK 未对 Uncertain/强候选发提示（KI-14199.8-06）。

### 2.8 `310b6dc725250979af48`（FFHQ-FM-GAN；真值 Real/Not tampered）

- **trace**：`sft_data/eval260_version_selection_14199_7/deep/B0B2/eval260_batch13/traces/forensic_sft_session_20261226_042219_310b6dc725250979af48.json`
- **调用顺序 / 专家 token**：probe=E-8e29c149ab (0.096344)；trufor=E-797cce21b8 (0.399948)；pim_called=False
- **首轮正式裁决**：Real / Not tampered / certainty=High；report：图像整体为真实拍摄，无局部编辑痕迹。PROBE 评分低（0.096）支持真实；TruFor 未发现强局部编辑证据，其主要响应区域与原图内容一致，无可解释结构，故判定未被篡改。
- **最终 recorded（被拒但保留）**：Real / Not tampered；formal=SYSTEM_FAILURE/SYSTEM_FAILURE；failure_reason=correction_evidence_reference_failed；budget_exhausted=False
- **最终归因**：`controller_false_reject`；causes=['controller_false_positive']；标签正确 overall/local={'overall': True, 'local': True}；新问题=['KI-14199.8-03']
- **Q1**：实际执行 probe（E-8e29c149ab，0.096344，方向 Real）与 trufor（E-797cce21b8，图级分数 0.399948）；TruFor c1 0.836219/0.404522/area 0.302029，c2 0.573581/0.83172/area 0.00016 (0.016%)，c3 0.553584/0.846013/area 0.000079 (0.0079%)；均非强候选（strong_candidate=false）；pim 未调用。
- **Q2**：首轮 formal v1（turn3，probe+trufor 后）：Real/Not tampered，certainty=High；报告：“图像整体为真实拍摄，无局部编辑痕迹。PROBE 评分低（0.096）支持真实；TruFor 未发现强局部编辑证据，其主要响应区域与原图内容一致，无可解释结构，故判定未被篡改。”reasoning 中 c1 0.836/0.405 正确，但写“其他候选 c2、c3 响应均低于 0.57，可靠性高，但响应区域极小（<0.02%）…”。真值：c2 mean_response=0.573581 > 0.57（模型真实数值错误）；c3 0.553584 <0.57；c2/c3 面积分数 0.016%/0.0079% 均 <0.02%（面积表述真实）。
- **Q3**：finding 两类：(a) v1/v2 comparison_inequality_mismatch（真实错误）：触发句“其他候选 c2、c3 响应均低于 0.57”，代码 utils/evidence_ledger.py:1851-2010 的 _descriptive_comparison_findings 按 mean_response 比较，实际 c2 0.573581 > 0.57，确为模型事实错误；(b) v1/v2/v3 fabricated_value（误报）：触发句“但响应区域极小（<0.02%）”，代码 :2944-2979 的 _ROLE_PATTERNS['response'] 把“响应区域”的“响应”当 response 指标、:3023-3105 因无 area 线索取 role=response，:1900-1907 有 % 用 value=0.02 与候选 mean_response 比较（c2 .573581/c3 .553584 均 >0.02）判 fabricated_value。真实事实：0.02% 是面积/覆盖比例（c2/c3 area_fraction 0.016%/0.0079%），不是 mean_response；模型 v3 已把“低于0.57”改为“高于0.55”（正确），但保留的 <0.02% 面积陈述为真，控制器却继续按 mean_response 误拒。
- **Q4**：纠正信息：v1 LAST CHECK（candidate_exclusion c1 low_reliability；permission normal, allowed_actions=[call_one_untried_expert,rewrite_verdict], allowed_tools=[pim], turns_rem=3, expert_calls_rem=3）与客观事实两项合并；比较错误 finding 准确，`<0.02%` fabricated_value 不准确（字段错配）。模型 v2 未改（还写了一段解释称系统指出不符但结论不变），v3 证据纠正将 <0.57 改为 >0.55（修复真实错误），但反馈仍要求修 <0.02%；模型保留该真实面积句，继续被 fabricated_value（mean_response <0.02）拒绝；权限第二轮仅重写（禁止调用），budget_exhausted=false，turns 5/6，experts 2/5。
- **Q5**：v3 纠正比较错误后仍被同一 fabricated_value 拒绝；final_status=correction_evidence_reference_failed，budget_exhausted=false；record=Real/Not tampered（与 truth 完全一致），formal=SYSTEM_FAILURE。不存在真实结论错误未纠正；是被控制器误报阻断。
- **Q6**：原结论标签完全正确（truth=Real/Not tampered）；报告无错误；v1 reasoning 的“<0.57”是真实数值错误，已在 v3 修正为“>0.55”；保留下来的“响应区域极小（<0.02%）”指面积覆盖，事实正确（c2 0.016%、c3 0.0079%）。被拒原因完全是控制器把面积百分比错配为 mean_response（KI-14199.8-03）。
- **Q7**：最终归因：控制器误拒（fabricated_value 字段绑定错误，KI-14199.8-03）为主；模型 v1 有轻微真实数值错误（已纠正）。结论完全正确仍被判 SYSTEM_FAILURE。

## 3. 跨样本专项结论（对应 §14.199.8 III 的核查点）

- **未调用 PIM 却描述 PIM 阴性结果**：8 条中无一条实际声称 PIM 阴性/未发现异常。实际触发的是 4 条把工具可用性（`仍可调用`）、条件假设（`若…也仅能说明…`）、否定假设（`无证据表明其能改变…`）和工具能力（`仅返回异常热图`）当成“未调用专家的结果陈述”；见 `KI-14199.8-01`。
- **已测量 vs 未测量**：`6536`、`aa470` 在 `trufor` 已实际投递后，report 字段已改为“局部编辑已测量(trufor, E-…)”，但 reasoning 保留“局部编辑尚未测量/目前尚未测量”；校验扫描全文因此判 `local_measured_claimed_unmeasured`（事实成立），但反馈只说“结案文本”未定位 reasoning 段；见 `KI-14199.8-04`。`e292` 确实只调用 probe 未测局部，却在反馈冲突下主动放弃 trufor 补测。
- **area_fraction / response / reliability 归属**：`cd2c` 将 `area_fraction=0.222072`（`覆盖图像 22.2%`）判成 `reliability`（`KI-14199.8-02`）；`310b` 将 `area_fraction 0.016%/0.0079%` 的 `<0.02%` 归到 `mean_response`（`KI-14199.8-03`）。
- **数值/精度/不等式**：`310b` v1 “c2、c3 响应均低于 0.57”确为模型数值错误（c2=0.573581 > 0.57；c3=0.553584 < 0.57），v3 改为“均高于 0.55”后真实；保留的 `<0.02%` 为真面积陈述。`cd2c` 0.688/0.639/22.2% 与 token 一致。其余 6 条未发现新的数值精度/严格不等式错误。
- **reasoning / report / 结构化字段校验范围**：`validate_measurement_state` 拼接 `raw_output`（含 `<reasoning>`）与 `report/suspicious_regions` 全文；因此 report 正确但 reasoning 残留仍会阻断。是否允许“report 正确、reasoning 残留”的结案应作为产品规则决定；本轮不改运行时代码，仅记录并提供段落定位的最小复现。
- **额外 final-only 候选选择与失败记录**：`6536`、`aa470` 在原预算 6 轮耗尽后各触发 1 次 extra_final_only，均未修复 reasoning 旧句；两条最终 `final_adopted` 为 null，`final_status.failure_reason=extra_final_correction_objective_validation_failed`，`budget_exhausted=true`，formal 均 SYSTEM_FAILURE，recorded 保留最后一次被拒候选的 verdict/local/report；评测映射无覆盖/旧状态错用（`formal_overall` 为 SYSTEM_FAILURE，`recorded_overall` 保留模型值）。
- **LAST CHECK 强候选复核漏洞**：`67b9`（c2 strong_candidate=true, 0.838/0.902）未触发 LAST CHECK；`3f2d`（c1 strong_candidate=true, 0.957/0.704）LAST CHECK 只列 c2/c3 低可靠性、未列 c1；`b82d`（c2=0.805/0.832 strong）局部 Uncertain 时 `_candidate_policy_gap` 直接返回 None。根因是 `_candidate_policy_gap` 仍要求 TruFor+PIM overlap 且忽略预计算 `strong_candidate`；见 `KI-14199.8-06`。
- **反馈合并冲突**：`e292` 同一 user 反馈同时含“本轮是结案/仅重写裁决轮…不要调用任何工具”（certainty footer）和“本轮按普通调查/裁决协议执行…继续调查 <call_x>（trufor、pim）”（normal footer），模型采用前者放弃补测；见 `KI-14199.8-05`。

## 4. 本轮工程行动

以上 6 项均记录到 `KNOWN_ISSUES.md` 与 `CONTROLLER_AUDIT.md`（含文件:行、最小复现、建议修复）；**§14.199.8 不修改任何运行时策略/校验/控制器代码、不重跑模型或专家、不合并 main**。

