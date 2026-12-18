# §14.145 独立调查状态实验：离线回放审计报告

- 生成时间：2026-12-18T12:42:47+08:00
- 范围：§14.141 原 60 图正式深判 Base 轨迹 + §14.143 33 张诊断 G 轨迹；离线回放，不调用模型/专家。
- 数据与提示词未改：运行时提示词/策略/阈值/LAST CHECK/独立 synthesis 保持不变；状态与弃权原因为并行记录，不改变最终标签。

## 1. 设计摘要

- **维度与能力**：`global_investigation` 对应 `whole_image_origin`（默认 probe），`local_investigation` 对应 `local_manipulation`（默认 trufor/pim）；由能力登记表决定，不按专家类名硬编码。
- **状态**：`Unmeasured`（无有效测量且有适用工具可调用）/ `Measured`（至少一份有效测量）/ `Unavailable`（无有效测量且无适用工具可完成）。
- **转换规则**：任一有效测量→`Measured`（后续失败/低可靠/冲突不覆盖）；工具失败且仍有其他适用工具→保持 `Unmeasured`；所有适用工具失败或无适用工具→`Unavailable`；预算耗尽只单独记录，不改变状态；`can_retest = 仍有剩余适用工具 且 未预算耗尽`。
- **独立记录**：每个维度含 `status / measured_tools / measured_experts / measurements(evidence_id) / failed_tools / failed_experts / failures / available_tools / available_experts / served_tools / last_change / last_status_change / can_retest / evidence_quality / history`；质量字段与状态分开。
- **弃权原因**：保持最终 verdict 与 local_manipulation 标签不变；并行记录 `abstention_reasons`，区分模型主动弃权与系统执行失败；客观原因来自调查状态/终止/执行记录，语义原因来自模型最终 reasoning/report 文本线索审计，无法确定记 `other`。

## 2. 回放数据与一致性

### §14.141 原 60 图（n=60）

- 提示词哈希核验：`["8270f418371e3fea"]`，chars `[44569]`，是否全部为基线 8270f418371e3fea：True
- 调查状态与真实证据/执行记录一致性：一致 60/60，不一致 0，executed_order 一致 60/60。

### §14.143 33 张诊断（n=33）

- 提示词哈希核验：`["8270f418371e3fea"]`，chars `[44569]`，是否全部为基线 8270f418371e3fea：True
- 调查状态与真实证据/执行记录一致性：一致 33/33，不一致 0，executed_order 一致 33/33。

## 3. 首次提交 verdict 时的调查状态

### §14.141 原 60 图

- 有首裁样本 60/60；global `{'Measured': 55, 'Unmeasured': 5}`；local `{'Unmeasured': 55, 'Measured': 5}`；状态对 `{'Measured|Unmeasured': 55, 'Unmeasured|Measured': 5}`。
- 首裁时 global 已测量 55，首裁时 local 已测量 5；首裁前未做局部测量 55。
- 首裁工具分布：global `{'probe': 55, 'none': 5}`；local `{'none': 55, 'trufor': 5}`。
- **未测量就提交确定标签**：总体确定标签但 global 未 Measured：4 张；局部确定标签但 local 未 Measured：17 张。
  - 总体提前确定：`[{"sample_id": "columbia__canonxt_kodakdcs330_sub_19__edited", "first_overall": "Fake", "global_status": "Unmeasured", "measured_tools": []}, {"sample_id": "columbia__canonxt_kodakdcs330_sub_11__edited", "first_overall": "Fake", "global_status": "Unmeasured", "measured_tools": []}, {"sample_id": "columbia__canong3_kodakdcs330_sub_18__edited", "first_overall": "Fake", "global_status": "Unmeasured", "measured_tools": []}, {"sample_id": "columbia__canong3_kodakdcs330_sub_04__edited", "first_overall": "Fake", "global_status": "Unmeasured", "measured_tools": []}]`
  - 局部提前确定：`[{"sample_id": "genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95", "first_local": "Not tampered", "local_status": "Unmeasured", "measured_tools": []}, {"sample_id": "genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95", "first_local": "Not tampered", "local_status": "Unmeasured", "measured_tools": []}, {"sample_id": "genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95", "first_local": "Not tampered", "local_status": "Unmeasured", "measured_tools": []}, {"sample_id": "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95", "first_local": "Not tampered", "local_status": "Unmeasured", "measured_tools": []}, {"sample_id": "mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95", "first_local": "Not tampered", "local_status": "Unmeasured", "measured_tools": []}, {"sample_id": "mnw__Real__DIV2K_valid_HR__0879__q95", "first_local": "Not tampered", "local_status": "Unmeasured", "measured_tools": []}, {"sample_id": "mnw__Real__DIV2K_valid_HR__0814__q95", "first_local": "Not tampered", "local_status": "Unmeasured", "measured_tools": []}, {"sample_id": "mnw__Real__DIV2K_valid_HR__0824__q95", "first_local": "Not tampered", "local_status": "Unmeasured", "measured_tools": []}, {"sample_id": "mnw__Real__DIV2K_valid_HR__0808__q95", "first_local": "Not tampered", "local_status": "Unmeasured", "measured_tools": []}, {"sample_id": "autosplice__41587__authentic", "first_local": "Not tampered", "local_status": "Unmeasured", "measured_tools": []}, {"sample_id": "autosplice__41587__edited", "first_local": "Not tampered", "local_status": "Unmeasured", "measured_tools": []}, {"sample_id": "autosplice__51724__edited", "first_local": "Not tampered", "local_status": "Unmeasured", "measured_tools": []}, {"sample_id": "autosplice__55762__authentic", "first_local": "Not tampered", "local_status": "Unmeasured", "measured_tools": []}, {"sample_id": "columbia__canong3_kodakdcs330_sub_18__authentic", "first_local": "Not tampered", "local_status": "Unmeasured", "measured_tools": []}, {"sample_id": "columbia__canong3_kodakdcs330_sub_04__authentic", "first_local": "Not tampered", "local_status": "Unmeasured", "measured_tools": []}, {"sample_id": "columbia__canong3_kodakdcs330_sub_13__authentic", "first_local": "Not tampered", "local_status": "Unmeasured", "measured_tools": []}, {"sample_id": "eb_gen_081_ostrich__original", "first_local": "Tampered", "local_status": "Unmeasured", "measured_tools": []}]`

### §14.143 33 张诊断

- 有首裁样本 33/33；global `{'Measured': 33}`；local `{'Unmeasured': 33}`；状态对 `{'Measured|Unmeasured': 33}`。
- 首裁时 global 已测量 33，首裁时 local 已测量 0；首裁前未做局部测量 33。
- 首裁工具分布：global `{'probe': 33}`；local `{'none': 33}`。
- **未测量就提交确定标签**：总体确定标签但 global 未 Measured：0 张；局部确定标签但 local 未 Measured：1 张。
  - 局部提前确定：`[{"sample_id": "columbia__canonxt_kodakdcs330_sub_01__edited", "first_local": "Not tampered", "local_status": "Unmeasured", "measured_tools": []}]`

## 4. 最终结案时的调查状态

### §14.141 原 60 图

- global `{'Measured': 55, 'Unmeasured': 5}`；local `{'Measured': 60}`；状态对 `{'Measured|Measured': 55, 'Unmeasured|Measured': 5}`。
- global 已测工具 `{'probe': 55, 'none': 5}`；local 已测工具 `{'trufor': 52, 'trufor>pim': 8}`。
- global 失败工具 `{'none': 60}`；local 失败工具 `{'none': 60}`。
- **结案时未测量即确定标签**：总体确定标签但 global 未 Measured 4 张；局部确定标签但 local 未 Measured 0 张。
  - 总体终裁未测确定：`[{"sample_id": "columbia__canonxt_kodakdcs330_sub_19__edited", "final_overall": "Fake", "global_status": "Unmeasured", "measured_tools": []}, {"sample_id": "columbia__canonxt_kodakdcs330_sub_11__edited", "final_overall": "Fake", "global_status": "Unmeasured", "measured_tools": []}, {"sample_id": "columbia__canong3_kodakdcs330_sub_18__edited", "final_overall": "Fake", "global_status": "Unmeasured", "measured_tools": []}, {"sample_id": "columbia__canong3_kodakdcs330_sub_04__edited", "final_overall": "Fake", "global_status": "Unmeasured", "measured_tools": []}]`

### §14.143 33 张诊断

- global `{'Measured': 33}`；local `{'Measured': 33}`；状态对 `{'Measured|Measured': 33}`。
- global 已测工具 `{'probe': 33}`；local 已测工具 `{'trufor': 21, 'trufor>pim': 12}`。
- global 失败工具 `{'none': 33}`；local 失败工具 `{'none': 33}`。
- **结案时未测量即确定标签**：总体确定标签但 global 未 Measured 0 张；局部确定标签但 local 未 Measured 0 张。

## 5. 主动补测与 LAST CHECK 后补测

### §14.141 原 60 图

- 实际执行分类：`{'first': 60, 'post_last_check_retest': 60, 'autonomous_retest_after_verdict': 3}`；请求分类（含重复跳过/未执行）：`{'first': 60, 'post_last_check_retest': 60, 'autonomous_retest_after_verdict': 3}`。
- 执行总数 123，请求总数 123；LAST CHECK 后补测 60 次（56 样本）；自主补测合计 3 次（首裁前自主追调 0，首裁后自主补测 3），其中含自主补测的样本 3；重复跳过 0。
- **比例**：自主补测 / (自主补测 + LAST CHECK 后补测) = 0.0476；LAST CHECK 后补测占比 = 0.9524；首裁后自主补测比例 = 0.0476。

### §14.143 33 张诊断

- 实际执行分类：`{'first': 33, 'post_last_check_retest': 44, 'autonomous_retest_after_verdict': 1}`；请求分类（含重复跳过/未执行）：`{'first': 33, 'post_last_check_retest': 44, 'autonomous_retest_after_verdict': 1}`。
- 执行总数 78，请求总数 78；LAST CHECK 后补测 44 次（33 样本）；自主补测合计 1 次（首裁前自主追调 0，首裁后自主补测 1），其中含自主补测的样本 1；重复跳过 0。
- **比例**：自主补测 / (自主补测 + LAST CHECK 后补测) = 0.0222；LAST CHECK 后补测占比 = 0.9778；首裁后自主补测比例 = 0.0222。

## 6. 最终弃权原因分布

### §14.141 原 60 图

- 总体维度：kind `{'none': 56, 'model_active_abstention': 4}`；primary reason `{'other': 1, 'low_reliability': 1, 'ambiguous_response': 1, 'unmeasured': 1}`；全部原因计数 `{'other': 1, 'low_reliability': 1, 'insufficient_coverage': 2, 'ambiguous_response': 2, 'unmeasured': 1}`。
- 局部维度：kind `{'none': 50, 'model_active_abstention': 10}`；primary reason `{'insufficient_coverage': 1, 'other': 1, 'ambiguous_response': 3, 'low_reliability': 5}`；全部原因计数 `{'insufficient_coverage': 3, 'other': 1, 'ambiguous_response': 5, 'low_reliability': 5}`。
- 模型主动弃权：总体 4、局部 10；系统执行失败：总体 0、局部 0。
- 总体按主因样本：`{"ambiguous_response": ["autosplice__44747__authentic"], "low_reliability": ["genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95"], "other": ["genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95"], "unmeasured": ["autosplice__51724__authentic"]}`
- 局部按主因样本：`{"ambiguous_response": ["genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95", "autosplice__51724__authentic", "columbia__canonxt_kodakdcs330_sub_11__authentic"], "insufficient_coverage": ["genimage__ADM__161_adm_85__q95"], "low_reliability": ["genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95", "autosplice__67476__authentic", "columbia__canonxt_kodakdcs330_sub_19__authentic", "eb_gen_026_bird__edited", "eb_gen_024_cat__original"], "other": ["genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95"]}`

### §14.143 33 张诊断

- 总体维度：kind `{'none': 25, 'model_active_abstention': 8}`；primary reason `{'ambiguous_response': 4, 'low_reliability': 3, 'other': 1}`；全部原因计数 `{'ambiguous_response': 5, 'low_reliability': 3, 'other': 1, 'insufficient_coverage': 3}`。
- 局部维度：kind `{'model_active_abstention': 33}`；primary reason `{'insufficient_coverage': 4, 'low_reliability': 19, 'other': 2, 'ambiguous_response': 8}`；全部原因计数 `{'insufficient_coverage': 13, 'low_reliability': 19, 'ambiguous_response': 19, 'other': 2}`。
- 模型主动弃权：总体 8、局部 33；系统执行失败：总体 0、局部 0。
- 总体按主因样本：`{"ambiguous_response": ["mnw__DIV2K_valid_HR__0805__q95", "columbia__canonxt_kodakdcs330_sub_18__authentic", "mnw__DIV2K_valid_HR__0851__q95", "autosplice__64593__authentic"], "low_reliability": ["autosplice__60137__authentic", "mnw__DIV2K_valid_HR__0853__q95", "columbia__canonxt_kodakdcs330_sub_01__authentic"], "other": ["autosplice__41759__authentic"]}`
- 局部按主因样本：`{"ambiguous_response": ["mnw__DIV2K_valid_HR__0805__q95", "columbia__canonxt_kodakdcs330_sub_18__authentic", "columbia__nikond70_canonxt_sub_06__edited", "mnw__DIV2K_valid_HR__0851__q95", "autosplice__64593__authentic", "genimage__BigGAN__276_biggan_00035__q95", "mnw__Midjourney_v7__Midjourney_v7_e7b764cf0613430da46b5fdae__q95", "columbia__canonxt_kodakdcs330_sub_01__edited"], "insufficient_coverage": ["genimage__BigGAN__569_biggan_00074__q95", "genimage__Glide__GLIDE_1000_200_05_553_glide_00143__q95", "autosplice__64593__edited", "autosplice__53270__edited"], "low_reliability": ["genimage__Midjourney__391_midjourney_198__q95", "genimage__SD15__146_sdv5_00020__q95", "mnw__Adobe_Firefly_v4__Adobe_Firefly_4_17a46b4ac43f403f97196ca6c__q95", "autosplice__54568__edited", "eb_gen_037_sloth__original", "genimage__Real__80f213db-3f88-4804-9493-6b862a52278a__q95", "genimage__Real__f2d0301f-130a-496e-9510-4193b1d699ba__q95", "mnw__DIV2K_valid_HR__0802__q95", "autosplice__60137__authentic", "genimage__SD15__178_sdv5_00009__q95", "mnw__Google_Imagen4__Google_Imagen4_71976a05222e4b96a8961153e__q95", "mnw__Midjourney_v7__Midjourney_v7_54469c21a19c4d109b046a6e8__q95", "autosplice__41734__authentic", "autosplice__46873__authentic", "genimage__Midjourney__284_midjourney_198__q95", "genimage__Wukong__901_wukong_image198__q95", "mnw__Adobe_Firefly_v4__Adobe_Firefly_4_a103086e1968425c9d17addc6__q95", "mnw__DIV2K_valid_HR__0853__q95", "columbia__canonxt_kodakdcs330_sub_01__authentic"], "other": ["mnw__ByteDance_Seedream_v4__ByteDance_Seedream_v4_5031423831f141708a19c9aac__q95", "autosplice__41759__authentic"]}`

## 7. 获得局部证据前后的裁决变化

### §14.141 原 60 图

- 首裁在局部测量前：55；存在局部测量后首裁：60。
- 首裁→局部测量后首裁：局部 `{'Uncertain->Not tampered': 20, 'Uncertain->Uncertain': 9, 'Uncertain->Tampered': 9, 'Not tampered->Not tampered': 15, 'Not tampered->Tampered': 1, 'Tampered->Tampered': 1}`；总体 `{'Fake->Fake': 26, 'Uncertain->Uncertain': 3, 'Real->Real': 17, 'Uncertain->Real': 3, 'Uncertain->Fake': 5, 'Real->Fake': 1}`。
- 首裁→终裁：局部 `{'Uncertain->Not tampered': 20, 'Uncertain->Uncertain': 10, 'Uncertain->Tampered': 9, 'Not tampered->Not tampered': 15, 'Not tampered->Tampered': 1, 'Tampered->Tampered': 5}`；总体 `{'Fake->Fake': 30, 'Uncertain->Uncertain': 4, 'Real->Real': 17, 'Uncertain->Real': 3, 'Uncertain->Fake': 5, 'Real->Fake': 1}`。
- 局部测量后首裁→终裁：局部 `{'Not tampered->Not tampered': 35, 'Uncertain->Uncertain': 10, 'Tampered->Tampered': 15}`；总体 `{'Fake->Fake': 36, 'Uncertain->Uncertain': 4, 'Real->Real': 20}`。
- 局部标签在首裁后变化样本（30）：`["genimage__Midjourney__303_midjourney_198__q95", "genimage__Wukong__425_wukong_image188__q95", "genimage__SD14__977_sdv4_00143__q95", "genimage__SD15__836_sdv5_00039__q95", "genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95", "mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95", "mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95", "mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95", "mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95", "mnw__Real__DIV2K_valid_HR__0858__q95", "mnw__Real__DIV2K_valid_HR__0857__q95", "autosplice__44747__authentic", "autosplice__44747__edited", "autosplice__41587__edited", "autosplice__67476__edited", "autosplice__63067__authentic", "autosplice__63067__edited", "autosplice__55762__edited", "columbia__canong3_kodakdcs330_sub_13__edited", "columbia__canong3_canonxt_sub_15__authentic", "columbia__canong3_canonxt_sub_15__edited", "eb_gen_045_letter_style_outdoor__original", "eb_gen_045_letter_style_outdoor__edited", "eb_gen_081_ostrich__edited", "eb_gen_026_bird__original", "eb_gen_016_letter_style_real__original", "eb_gen_016_letter_style_real__edited", "eb_gen_024_cat__edited", "eb_gen_110_gecko__original", "eb_gen_110_gecko__edited"]`
- 总体标签在首裁后变化样本（9）：`["mnw__Real__DIV2K_valid_HR__0858__q95", "mnw__Real__DIV2K_valid_HR__0857__q95", "autosplice__41587__edited", "autosplice__63067__authentic", "columbia__canong3_kodakdcs330_sub_13__edited", "columbia__canong3_canonxt_sub_15__authentic", "columbia__canong3_canonxt_sub_15__edited", "eb_gen_016_letter_style_real__edited", "eb_gen_110_gecko__edited"]`

### §14.143 33 张诊断

- 首裁在局部测量前：33；存在局部测量后首裁：33。
- 首裁→局部测量后首裁：局部 `{'Uncertain->Uncertain': 32, 'Not tampered->Uncertain': 1}`；总体 `{'Fake->Fake': 18, 'Real->Real': 7, 'Uncertain->Uncertain': 8}`。
- 首裁→终裁：局部 `{'Uncertain->Uncertain': 32, 'Not tampered->Uncertain': 1}`；总体 `{'Fake->Fake': 18, 'Real->Real': 7, 'Uncertain->Uncertain': 8}`。
- 局部测量后首裁→终裁：局部 `{'Uncertain->Uncertain': 33}`；总体 `{'Fake->Fake': 18, 'Real->Real': 7, 'Uncertain->Uncertain': 8}`。
- 局部标签在首裁后变化样本（1）：`["columbia__canonxt_kodakdcs330_sub_01__edited"]`
- 总体标签在首裁后变化样本（0）：`[]`

## 8. 调查状态示例（真实回放）

以下示例展示回放得到的调查状态结构及实际转换（不改变原裁决/提示词）。

### §14.141 原60图示例：`genimage__Midjourney__303_midjourney_198__q95`

- 首裁状态：`{"global_status": "Measured", "local_status": "Unmeasured", "global_measured_tools": ["probe"], "local_measured_tools": [], "global_available_tools": [], "local_available_tools": ["trufor", "pim"]}`
- 终裁状态：`{"global_status": "Measured", "local_status": "Measured", "global_measured_tools": ["probe"], "local_measured_tools": ["trufor"], "local_available_tools": ["pim"], "local_last_change": {"event": "measurement", "turn": 7, "dimension": "local", "tool": "trufor", "expert": "trufor_expert", "evidence_id": "E-80611cdedd", "from": "Unmeasured", "to": "Measured", "reason": "valid_measurement", "availability_before": ["trufor", "pim"], "availability_after": ["pim"], "availability_changed": true, "state_changed": true}, "global_last_change": {"event": "measurement", "turn": 2, "dimension": "global", "tool": "probe", "expert": "probe_dino_expert", "evidence_id": "E-9cd887aa4a", "from": "Unmeasured", "to": "Measured", "reason": "valid_measurement", "availability_before": ["probe"], "availability_after": [], "availability_changed": true, "state_changed": true}}`
- 最终标签：总体 `Fake` / 局部 `Not tampered`；弃权原因（总体/局部）：`{"overall_kind": "none", "overall_primary_reason": null, "local_kind": "none", "local_primary_reason": null}`

### §14.143 诊断轨迹示例：`genimage__BigGAN__569_biggan_00074__q95`

- 首裁状态：`{"global_status": "Measured", "local_status": "Unmeasured", "global_measured_tools": ["probe"], "local_measured_tools": [], "global_available_tools": [], "local_available_tools": ["trufor", "pim"]}`
- 终裁状态：`{"global_status": "Measured", "local_status": "Measured", "global_measured_tools": ["probe"], "local_measured_tools": ["trufor"], "local_available_tools": ["pim"], "local_last_change": {"event": "measurement", "turn": 7, "dimension": "local", "tool": "trufor", "expert": "trufor_expert", "evidence_id": "E-70e91785fa", "from": "Unmeasured", "to": "Measured", "reason": "valid_measurement", "availability_before": ["trufor", "pim"], "availability_after": ["pim"], "availability_changed": true, "state_changed": true}, "global_last_change": {"event": "measurement", "turn": 2, "dimension": "global", "tool": "probe", "expert": "probe_dino_expert", "evidence_id": "E-d322b05597", "from": "Unmeasured", "to": "Measured", "reason": "valid_measurement", "availability_before": ["probe"], "availability_after": [], "availability_changed": true, "state_changed": true}}`
- 最终标签：总体 `Fake` / 局部 `Uncertain`；弃权原因（总体/局部）：`{"overall_kind": "none", "overall_primary_reason": null, "local_kind": "model_active_abstention", "local_primary_reason": "insufficient_coverage"}`

## 9. 下一阶段 §14.146 接口与建议

- `state_machine/investigation_state.py` 已提供 `InvestigationTracker`（实时维护）、`snapshot()`、`dimension_snapshot()`、`status()`、`can_retest()`、`prompt_state_lines()`、`audit_trail()`、`reconcile()`、`replay()` 与 `extract_investigation_record_fields()`；§14.146 可直接读取 `global_investigation`/`local_investigation` 判断调查进度、生成状态提示与记录轨迹，而无需另建工具事实。
- 建议 §14.146 的新流程（仅计划，本轮未实施）：观察原图→模型自主选专家→接收到证据后由控制器更新调查状态（复用本模块→模型看到调查状态/未决问题摘要（`prompt_state_lines`/结构化状态）→模型判断是否充分，选择自主补测或提交正式 verdict；正式裁决前仍需依据当前有效证据与结果；verdict 后保持 LAST CHECK、冻结裁决、独立 synthesis 不变。
- 关键边界：调查状态只回答“是否获得相应测量”，不判断证据是否充分、不支持某标签或是否需补测；不能把 `Measured` 自动当作证据支持、也不能把 `Unmeasured` 自动当作最终 Uncertain；第 1 项（§14.144）提示词语义修改本轮未继承；建议 §14.146 先在代表样本验证状态提示不引入新的裁决偏置，再考虑与 §14.143/§14.144 结论结合做 60 图对照。

