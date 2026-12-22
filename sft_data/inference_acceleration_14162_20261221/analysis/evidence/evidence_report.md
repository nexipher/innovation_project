# §14.162 证据引用错误审计（含六类归因与代码缺陷）

范围：§14.161 A/B/C 全60图、§14.162 B1–B3 重复（若已完成）及因子轮次（若存在）。
本审计仅离线读取 records/traces；不修改策略与正式代码。

## 1. 分轮证据检查/合成/隔离汇总

| run | samples | evidence_check状态 | non-pass | runtime findings | 分类 | checker FP | synthesis完成 | 离线synthesis findings | foreign path | artifact present/ref | missing cited id | order mismatch | image path mismatch |
|---|---:|---|---:|---:|---|---:|---:|---|---:|---:|---:|---:|---:|
| A0_14161_serial | 60 | {'pass': 58, 'pass_after_correction': 2} | 2 | 2 | {'跨字段/可靠性/区域混淆': 2} | 2 | 59 | 6 {'misattributed_field': 4, 'direction_conflict': 2} | 0 | 363/363 | 0 | 0 | 0 |
| B0_14161_vllm_c4_pc_on | 60 | {'pass': 57, 'failed': 2, 'pass_after_correction': 1} | 3 | 7 | {'跨字段/可靠性/区域混淆': 2, '虚构未调用专家': 4, '检查器误判/漏检': 1} | 7 | 60 | 3 {'misattributed_field': 2, 'unsupported_rule_threshold': 1} | 0 | 373/373 | 0 | 0 | 0 |
| C0_14161_vllm_c6_pc_on | 60 | {'pass': 57, 'failed': 3} | 3 | 6 | {'检查器误判/漏检': 2, '跨字段/可靠性/区域混淆': 4} | 4 | 59 | 3 {'misattributed_field': 2, 'unsupported_rule_threshold': 1} | 0 | 370/370 | 0 | 0 | 0 |
| B1 | 40 | {'pass': 36, 'pass_after_correction': 1, 'failed': 3} | 4 | 8 | {'检查器误判/漏检': 8} | 8 | 40 | 5 {'misattributed_field': 3, 'unsupported_rule_threshold': 2} | 0 | 249/249 | 0 | 0 | 0 |
| B2 | 40 | {'pass_after_correction': 1, 'pass': 39} | 1 | 1 | {'检查器误判/漏检': 1} | 1 | 39 | 1 {'misattributed_field': 1} | 0 | 251/251 | 0 | 0 | 0 |
| B3 | 40 | {'pass': 37, 'failed': 3} | 3 | 6 | {'跨字段/可靠性/区域混淆': 4, '检查器误判/漏检': 2} | 6 | 39 | 3 {'misattributed_field': 1, 'unsupported_rule_threshold': 1, 'direction_conflict': 1} | 0 | 247/247 | 0 | 0 | 0 |
| T1 | 5 | {'pass': 5} | 0 | 0 | {} | 0 | 5 | 1 {'misattributed_field': 1} | 0 | 30/30 | 0 | 0 | 0 |
| T2 | 5 | {'pass': 5} | 0 | 0 | {} | 0 | 5 | 1 {'misattributed_field': 1} | 0 | 30/30 | 0 | 0 | 0 |
| T3 | 5 | {'pass': 5} | 0 | 0 | {} | 0 | 5 | 1 {'misattributed_field': 1} | 0 | 30/30 | 0 | 0 | 0 |
| V1P1 | 5 | {'pass': 5} | 0 | 0 | {} | 0 | 5 | 1 {'misattributed_value': 1} | 0 | 32/32 | 0 | 0 | 0 |
| V1P2 | 5 | {'pass': 5} | 0 | 0 | {} | 0 | 5 | 1 {'misattributed_value': 1} | 0 | 32/32 | 0 | 0 | 0 |
| V1P3 | 5 | {'pass': 5} | 0 | 0 | {} | 0 | 5 | 1 {'misattributed_value': 1} | 0 | 32/32 | 0 | 0 | 0 |
| V4N1 | 5 | {'pass': 5} | 0 | 0 | {} | 0 | 5 | 0 {} | 0 | 32/32 | 0 | 0 | 0 |
| V4N2 | 5 | {'pass': 5} | 0 | 0 | {} | 0 | 5 | 1 {'misattributed_value': 1} | 0 | 32/32 | 0 | 0 | 0 |
| V4N3 | 5 | {'pass': 5} | 0 | 0 | {} | 0 | 5 | 1 {'misattributed_field': 1} | 0 | 32/32 | 0 | 0 | 0 |

## 2. 运行时 evidence_check findings 逐条归因

| run | sample_id | stage | kind | source/field/value | 归因分类 | 评估 | 句子 | 代码位置 |
|---|---|---|---|---|---|---|---|---|
| A0_14161_serial | `genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95` | initial | misattributed_field | trufor_expert/candidate_regions.c2.mean_response/0.52555 | 跨字段/可靠性/区域混淆 | checker_false_positive: 并列短语“响应…（x）且可靠性…（y）”中最近关键词抢占角色，数字本身顺序正确 | TruFor 返回的候选 c2（ ）响应中等（0.52555）且可靠性中等（0.448697） | utils/evidence_ledger.py:_number_field_role L1279-1300 |
| A0_14161_serial | `eb_gen_024_cat__original` | initial | misattributed_field | trufor_expert/threshold/0.5 | 跨字段/可靠性/区域混淆 | checker_false_positive: 已投递的 threshold 字段在 score 角色下不被允许，被误判 misattributed_field | TruFor 返回的局部编辑检测分数 0.3692 低于其诊断阈值（0.5） | utils/evidence_ledger.py:_check_number L1000-1200 / _field_matches_role L1295-1315 |
| B0_14161_vllm_c4_pc_on | `genimage__Wukong__425_wukong_image188__q95` | initial | misattributed_field | trufor_expert/raw_metric/0.0315 | 跨字段/可靠性/区域混淆 | checker_false_positive: 图级分数被正确称为“返回低分/检测分数”，role 被后文“无高响应候选/响应区域”的“响应”抢占 | 局部编辑检测工具 trufor（E-757158e34c）返回低分（0.0315）且无高响应候选 | utils/evidence_ledger.py:_number_field_role L1279-1300 |
| B0_14161_vllm_c4_pc_on | `genimage__Wukong__425_wukong_image188__q95` | after_correction | misattributed_field | trufor_expert/raw_metric/0.031467 | 跨字段/可靠性/区域混淆 | checker_false_positive: 图级分数被正确称为“返回低分/检测分数”，role 被后文“无高响应候选/响应区域”的“响应”抢占 | 局部编辑检测工具 trufor（E-757158e34c）返回低分（0.031467）且无高响应候选 | utils/evidence_ledger.py:_number_field_role L1279-1300 |
| B0_14161_vllm_c4_pc_on | `autosplice__51724__edited` | initial | fabricated_expert_result | pim_expert/-/- | 虚构未调用专家 | checker_false_positive: 条件假设句（若…返回…一致/矛盾）被当作事实陈述，未虚构数值/结果 | 若 pim 返回的证据与 trufor 一致 | utils/evidence_ledger.py:NON_EXECUTION_MARKERS L99-112 / _is_claim L1257 |
| B0_14161_vllm_c4_pc_on | `autosplice__51724__edited` | initial | fabricated_expert_result | pim_expert/-/- | 虚构未调用专家 | checker_false_positive: 条件假设句（若…返回…一致/矛盾）被当作事实陈述，未虚构数值/结果 | 若 pim 返回的证据与 trufor 矛盾 | utils/evidence_ledger.py:NON_EXECUTION_MARKERS L99-112 / _is_claim L1257 |
| B0_14161_vllm_c4_pc_on | `autosplice__51724__edited` | after_correction | fabricated_expert_result | pim_expert/-/- | 虚构未调用专家 | checker_false_positive: 条件假设句（若…返回…一致/矛盾）被当作事实陈述，未虚构数值/结果 | 若 pim 返回的证据与 trufor 一致 | utils/evidence_ledger.py:NON_EXECUTION_MARKERS L99-112 / _is_claim L1257 |
| B0_14161_vllm_c4_pc_on | `autosplice__51724__edited` | after_correction | fabricated_expert_result | pim_expert/-/- | 虚构未调用专家 | checker_false_positive: 条件假设句（若…返回…一致/矛盾）被当作事实陈述，未虚构数值/结果 | 若 pim 返回的证据与 trufor 矛盾 | utils/evidence_ledger.py:NON_EXECUTION_MARKERS L99-112 / _is_claim L1257 |
| B0_14161_vllm_c4_pc_on | `genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95` | initial | same_region_citation | -/-/- | 检查器误判/漏检 | checker_false_positive: 明确否定/假设 PIM 未测的句子被 same_region_citation 判 defect；单专家无 PIM 数据时仍触发 | pim 尚未测量，但其高响应区域可能与 trufor 重叠，若其响应在 [432, 108, 832, 574] 区域且响应高，可独立支持局部 Tampered，但当前无 pim 数据 | state_machine/controller.py:_same_region_claim_text L1312 / _same_region_citation_findings L1330-1410 |
| C0_14161_vllm_c6_pc_on | `columbia__canonxt_kodakdcs330_sub_19__authentic` | initial | unsupported_rule_threshold | -/-/0.53 | 检查器误判/漏检 | checker_false_positive: 对测量值的近似比较/上界描述（如“响应/可靠性均低于0.3/0.53”或“均在0.787以上”）被当作规则阈值声明 | c3 响应均低于 0.53 | utils/evidence_ledger.py:_rule_threshold_context_at L306-319 |
| C0_14161_vllm_c6_pc_on | `columbia__canonxt_kodakdcs330_sub_19__authentic` | after_correction | unsupported_rule_threshold | -/-/0.53 | 检查器误判/漏检 | checker_false_positive: 对测量值的近似比较/上界描述（如“响应/可靠性均低于0.3/0.53”或“均在0.787以上”）被当作规则阈值声明 | c3 响应均低于 0.53 | utils/evidence_ledger.py:_rule_threshold_context_at L306-319 |
| C0_14161_vllm_c6_pc_on | `genimage__ADM__161_adm_85__q95` | initial | misattributed_field | trufor_expert/raw_metric/0.4134 | 跨字段/可靠性/区域混淆 | genuine-ish wording ambiguity: 数值正确，报告把图级 raw_metric 简述为“低响应”；非虚构数值，纠正未改措辞导致 failed；检查器按角色规则可判为字段称谓不当 | trufor工具返回低响应（0.4134）且无强候选 | utils/evidence_ledger.py:_number_field_role L1279-1300 |
| C0_14161_vllm_c6_pc_on | `genimage__ADM__161_adm_85__q95` | after_correction | misattributed_field | trufor_expert/raw_metric/0.4134 | 跨字段/可靠性/区域混淆 | genuine-ish wording ambiguity: 数值正确，报告把图级 raw_metric 简述为“低响应”；非虚构数值，纠正未改措辞导致 failed；检查器按角色规则可判为字段称谓不当 | trufor工具返回低响应（0.4134）且无强候选 | utils/evidence_ledger.py:_number_field_role L1279-1300 |
| C0_14161_vllm_c6_pc_on | `mnw__Real__DIV2K_valid_HR__0858__q95` | initial | misattributed_field | trufor_expert/raw_metric/0.095 | 跨字段/可靠性/区域混淆 | checker_false_positive: 0.0950 被正确称为“局部检测分数”，role 被后文“响应区域”抢占 | TruFor 局部检测分数 0.0950 且响应区域与原图自然纹理一致 | utils/evidence_ledger.py:_number_field_role L1279-1300 |
| C0_14161_vllm_c6_pc_on | `mnw__Real__DIV2K_valid_HR__0858__q95` | after_correction | misattributed_field | trufor_expert/raw_metric/0.095 | 跨字段/可靠性/区域混淆 | checker_false_positive: 0.0950 被正确称为“局部检测分数”，role 被后文“响应区域”抢占 | TruFor 局部检测分数 0.0950 且响应区域与原图自然纹理一致 | utils/evidence_ledger.py:_number_field_role L1279-1300 |
| B1 | `mnw__Real__DIV2K_valid_HR__0857__q95` | initial | misattributed_value | trufor_expert/condition_metadata.region_area_ratio/1.0 | 检查器误判/漏检 | checker_false_positive: 列表序号“1）/2）”未被 ENUMERATOR 剥离（冒号后无空格），被当作测量数值 | 并明确指出：1）PROBE分数位于中间区间 | utils/evidence_ledger.py:ENUMERATOR L81 / _clean_sentence L294-300 |
| B1 | `mnw__Real__DIV2K_valid_HR__0857__q95` | initial | fabricated_value | -/-/2.0 | 检查器误判/漏检 | checker_false_positive: 列表序号“2）”被当作虚构测量数值 | 2）trufor和pim的测量结果为弱异常信号 | utils/evidence_ledger.py:ENUMERATOR L81 / _clean_sentence L294-300 |
| B1 | `columbia__canonxt_kodakdcs330_sub_19__authentic` | initial | unsupported_rule_threshold | -/-/0.53 | 检查器误判/漏检 | checker_false_positive: 对测量值的近似比较/上界描述（如“响应/可靠性均低于0.3/0.53”或“均在0.787以上”）被当作规则阈值声明 | c3 响应均低于 0.53 | utils/evidence_ledger.py:_rule_threshold_context_at L306-319 |
| B1 | `columbia__canonxt_kodakdcs330_sub_19__authentic` | after_correction | unsupported_rule_threshold | -/-/0.53 | 检查器误判/漏检 | checker_false_positive: 对测量值的近似比较/上界描述（如“响应/可靠性均低于0.3/0.53”或“均在0.787以上”）被当作规则阈值声明 | 其他候选响应均低于 0.53 | utils/evidence_ledger.py:_rule_threshold_context_at L306-319 |
| B1 | `eb_gen_026_bird__edited` | initial | same_region_citation | -/-/- | 检查器误判/漏检 | checker_false_positive: 明确否定/假设 PIM 未测的句子被 same_region_citation 判 defect；单专家无 PIM 数据时仍触发 | PIM 尚未测量，但其高响应区域若与 trufor 重叠，可作为补充证据，但当前 trufor 的 c1 候选已足够支持局部 Tampered，无需再调用 PIM | state_machine/controller.py:_same_region_claim_text L1312 / _same_region_citation_findings L1330-1410 |
| B1 | `eb_gen_026_bird__edited` | after_correction | same_region_citation | -/-/- | 检查器误判/漏检 | checker_false_positive: 明确否定/假设 PIM 未测的句子被 same_region_citation 判 defect；单专家无 PIM 数据时仍触发 | PIM 尚未测量，但其高响应区域若与 trufor 重叠，可作为补充证据，但当前 trufor 的 c1 候选已足够支持局部 Tampered，无需再调用 PIM | state_machine/controller.py:_same_region_claim_text L1312 / _same_region_citation_findings L1330-1410 |
| B1 | `mnw__Real__DIV2K_valid_HR__0824__q95` | initial | fabricated_value | -/-/3.0 | 检查器误判/漏检 | checker_false_positive: 候选数量（3 个自有候选）被当作数值测量/虚构值 | trufor 返回 3 个自有候选 | utils/evidence_ledger.py:_numbers_in L964-997 / _check_number L1000 |
| B1 | `mnw__Real__DIV2K_valid_HR__0824__q95` | after_correction | fabricated_value | -/-/3.0 | 检查器误判/漏检 | checker_false_positive: 候选数量（3 个自有候选）被当作数值测量/虚构值 | trufor 返回 3 个自有候选 | utils/evidence_ledger.py:_numbers_in L964-997 / _check_number L1000 |
| B2 | `genimage__Midjourney__303_midjourney_198__q95` | initial | unsupported_rule_threshold | -/-/0.3 | 检查器误判/漏检 | checker_false_positive: 对测量值的近似比较/上界描述（如“响应/可靠性均低于0.3/0.53”或“均在0.787以上”）被当作规则阈值声明 | 同区可靠性均低于 0.3（c1 为 0.111 | utils/evidence_ledger.py:_rule_threshold_context_at L306-319 |
| B3 | `genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95` | initial | misattributed_field | trufor_expert/candidate_regions.c1.mean_response/0.773 | 跨字段/可靠性/区域混淆 | checker_false_positive: 并列短语“响应…（x）且可靠性…（y）”中最近关键词抢占角色，数字本身顺序正确 | TruFor 返回的 c1 候选区域（ ）响应强（0.773）且可靠性高（0.858） | utils/evidence_ledger.py:_number_field_role L1279-1300 |
| B3 | `genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95` | after_correction | misattributed_field | trufor_expert/candidate_regions.c1.mean_response/0.773 | 跨字段/可靠性/区域混淆 | checker_false_positive: 并列短语“响应…（x）且可靠性…（y）”中最近关键词抢占角色，数字本身顺序正确 | TruFor 返回的 c1 候选区域（ ）响应 0.773 且可靠性 0.858 | utils/evidence_ledger.py:_number_field_role L1279-1300 |
| B3 | `autosplice__44747__edited` | initial | fabricated_value | -/-/0.897 | 检查器误判/漏检 | checker_false_positive: overlap.mask_iou 实际存在(0.897541)，模型写成截断值0.897；检查器按半ULP四舍五入容忍判 fabricated_value（0.897应四舍五入为0.898），实为轻微截断非虚构 | 与 TruFor 的响应区域高度重叠（mask IoU=0.897） | utils/evidence_ledger.py:_matches L240-244 / fabricated_value branch |
| B3 | `autosplice__44747__edited` | after_correction | fabricated_value | -/-/0.897 | 检查器误判/漏检 | checker_false_positive: overlap.mask_iou 实际存在(0.897541)，模型写成截断值0.897；检查器按半ULP四舍五入容忍判 fabricated_value（0.897应四舍五入为0.898），实为轻微截断非虚构 | 与 TruFor 的响应区域高度重叠（mask IoU=0.897） | utils/evidence_ledger.py:_matches L240-244 / fabricated_value branch |
| B3 | `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95` | initial | misattributed_field | trufor_expert/raw_metric/0.1414 | 跨字段/可靠性/区域混淆 | checker_false_positive: 图级分数被正确称为“返回低分/检测分数”，role 被后文“无高响应候选/响应区域”的“响应”抢占 | TruFor 返回低分（0.1414）且无高响应候选 | utils/evidence_ledger.py:_number_field_role L1279-1300 |
| B3 | `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95` | after_correction | misattributed_field | trufor_expert/raw_metric/0.1414 | 跨字段/可靠性/区域混淆 | checker_false_positive: 图级分数被正确称为“返回低分/检测分数”，role 被后文“无高响应候选/响应区域”的“响应”抢占 | TruFor 返回低分（0.1414）且无高响应候选 | utils/evidence_ledger.py:_number_field_role L1279-1300 |

## 3. 人工复核/规则应用个例

### C0 · C 水印强候选被当作局部编辑支持（evidence_check=pass，人工发现）
- 类别：规则应用错误（水印/非内容结构例外）；证据数值引用正确；检查器漏检（无语义规则检查）
- TruFor 候选 c1 bbox=[915,866,991,987]、mean_response=0.872979、reliability=0.8046，位于右下角水印区域；报告与 closing 明确写“水印区域…支持局部编辑”，与“可见水印等非内容结构只排除该候选”规则冲突。
- evidence_check=pass，synthesis_check=pass（仅检查 synthesis completed）；独立 synthesis 延续“右下角水印高响应指向局部编辑”的结论，无新增数值/专家虚构。
- 代码层现有 evidence ledger 只检查数字归属/方向/阈值与同区引用，不检查候选是否被水印/自然结构排除的规则语义；属于检查器覆盖缺口。
- 匹配记录数：1：C0_14161_vllm_c6_pc_on=Fake/Tampered(ev=pass)

### A0/B0/C0 · 41587 edited 强候选 0.877/0.777 的规则应用分歧 + A/C 方位文字错误
- 类别：规则应用错误（强候选被忽略/否定）；A 报告与 bbox/synthesis 方位矛盾，检查器漏检
- 三组证据完全一致：PROBE raw_metric=0.002675；TruFor raw_metric=0.856424；c1 bbox=[742,0,1000,193]（按 y0,x0,y1,x1 为左下），mean_response=0.876776、reliability=0.776509、area=0.034856。
- A：report 写“右上角黄色出租车…”，suspicious_regions/bbox 为左下 [742,0,1000,193]，synthesis 写“左下角”；evidence_check=pass，结构化 region 检查未检查文字方位。
- B/C：报告/合成正确引用 0.877/0.777，却以“缺乏第二位专家同区支持/证据不足/不能推翻整图 Real”拒绝强候选，违反局部 Tampered 必须总体 Fake 且单专家强候选可独立支持规则；C closing 另写“左上角”，synthesis 写“左下角”。
- 三组 evidence_check 均 pass：数值忠实性检查通过；问题属于规则应用/跨字段方位一致性，非数字引用错误。
- 匹配记录数：3：A0_14161_serial=Fake/Tampered(ev=pass), B0_14161_vllm_c4_pc_on=Real/Uncertain(ev=pass), C0_14161_vllm_c6_pc_on=Real/Uncertain(ev=pass)

### B0 · B 51724 edited：conditional PIM 假设句被 evidence_check 判 fabricated_expert_result；报告与独立 synthesis 均说明 PIM 未调用
- 类别：虚构未调用专家（检查器误判：条件假设句）；非独立 synthesis 引入
- findings 来自调查 closing 的 reasoning：“若 pim 返回的证据与 trufor 一致…；若 pim 返回的证据与 trufor 矛盾…”，是显式条件假设，未声称实际 PIM 结果/数值。
- 报告 tool_status 写“未调用 pim”；独立 synthesis 仅写“由于未调用PIM工具进一步验证”，无该条件句/无虚构数值。
- 检查器模块注释明确“hypothesising a result are not claims and must not be flagged”，但 NON_EXECUTION_MARKERS 只列“若调用/如果调用/假设…”，漏掉“若 <expert> 返回…”；修正后转 pass 可能，不需改策略。
- 匹配记录数：1：B0_14161_vllm_c4_pc_on=Fake/Not tampered(ev=failed)

### C0 · C columbia sub19 authentic：比较句“响应均低于0.53”被 evidence_check 判 unsupported_rule_threshold
- 类别：检查器误判（普通测量比较被当作规则阈值）；非模型虚构规则
- c2 mean_response=0.52605、c3=0.521261；closing 写“其他两个小区域响应均低于0.53，可靠性较高…”，属于对真实候选响应的近似比较，不是声明“0.53 为强档/规则阈值”。
- 检查器对比较词“低于”直接触发阈值上下文且 0.53 不在允许规则阈值列表，产生 defect；模型二次纠正仍重复该句导致 failed。
- 匹配记录数：1：C0_14161_vllm_c6_pc_on=Real/Not tampered(ev=failed)

### B0 · B 62b0de4a：否定/假设 PIM 同区句被 same_region_citation 判 defect（after_correction 通过）
- 类别：检查器误判（单专家未测 PIM 的假设句）；非模型虚构同区支持
- 原句：“pim 尚未测量，但其高响应区域可能与 trufor 重叠，若其响应在 [432,108,832,574] 区域且响应高，可独立支持局部 Tampered，但当前无 pim 数据”。
- sentence 明确否定 PIM 已测并保持条件语气；same_region_citation 检查在只有 TruFor 来源、无 PIM 数据时仍触发，且未识别“尚未测量/若/可能/当前无”语义；纠正后通过但多消耗一次结论模型调用。
- 匹配记录数：1：B0_14161_vllm_c4_pc_on=Real/Not tampered(ev=pass_after_correction)

### A0 · A e283dbf2：并列短语“响应中等（0.52555）且可靠性中等（0.448697）”被误判字段错配（纠正后通过）
- 类别：检查器误判（并列短语角色绑定）；非模型字段错配
- 0.52555 确为 c2.mean_response，0.448697 为 c2.reliability；句子顺序和数值均正确。
- role 推断选最近关键词“可靠性”（数字后 2 字符）而非其语义所属“响应中等（”，将 mean_response 当作 reliability 报 defect；纠正后通过。
- 匹配记录数：1：A0_14161_serial=Real/Not tampered(ev=pass_after_correction)

### A0 · A eb024 cat：正确引用 TruFor 诊断阈值 0.5 被误判 misattributed_field（纠正后通过）
- 类别：检查器误判（已投递 threshold 字段未在角色映射中允许为 score 角色）
- 原句：“TruFor 返回的局部编辑检测分数 0.3692 低于其诊断阈值（0.5）”——0.3692 是 raw_metric，0.5 是工具 token 的 threshold。
- 数字 0.5 位于“诊断阈值（0.5）”，检查器却因附近“检测分数”把其角色设为 score，再把已投递 threshold 判为错误字段；纠正后通过。
- 匹配记录数：1：A0_14161_serial=Fake/Uncertain(ev=pass_after_correction)

## 4. 并发会话交叉污染检查

- 结构化检查：每个 trace 的 evidence 路径必须带本 trace 的 session_* 标识、artifact 文件存在、report/synthesis 引用 E-id 必须属于本会话 evidence_chain、evidence_chain source/tool 顺序等于 executed_order、trace image_path 等于 samples 的 path。
- 汇总见第1表各隔离列；值为0表示所有已完成轮次未发现跨会话路径/证据引用/顺序/图片错配。
- 代码层：VLLMHttpQwen3VLClient 每会话独立实例（call_log/report_log/prompt状态/image_url_cache）；共享 processor 用 processor_lock 串行；SessionExpertProxy 对共享 raw expert 加锁并在 analyze 后快照 `_last/_last_map`，artifact/summary 调用时在锁内恢复自己的快照；probe_cache 只读按 sample_id 取。潜在但本批未触发的风险：TruFor/PIM 磁盘缓存 np.savez 非原子写（仅同图并发写同一 key 时才竞争；本批每图仅一个会话）。

