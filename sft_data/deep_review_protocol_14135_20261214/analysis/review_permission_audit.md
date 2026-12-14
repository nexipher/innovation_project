# §14.135 复核动作权限专项审计

数据来自新运行 traces 的 `review_action_permission_audit`；旧版冲突扫描来自 §14.130 baseline conversations/model_calls。

## 汇总

- 新版复核轮数：91；允许补测：88；只能重写：3
- 模型实际补测：14 轮；重写裁决：77 轮；拒绝最终权限下工具调用：0 轮
- 复核问题文本仍出现允许调用措辞：0 []
- 提示权限 vs 实际 protocol_mode 不一致：0 []
- 统一结尾 vs 权限不一致：0 []
- 旧版可检测的“提示允许调用但下一轮 final”冲突轮：5，样本：['columbia__canong3_canonxt_sub_15__authentic', 'eb_gen_016_letter_style_real__original', 'eb_gen_024_cat__original', 'eb_gen_045_letter_style_outdoor__edited', 'mnw__Real__DIV2K_valid_HR__0808__q95']
- 新版同类冲突轮：0，样本：[]
- 复核类型计数（按轮内检查项）：{'closing_consistency': 27, 'coverage_review': 74, 'closing_gap': 9, 'candidate_exclusion': 5, 'local_closing': 4}
- 触发组合分布：{'closing_consistency+coverage_review': 21, 'coverage_review': 48, 'closing_consistency': 6, 'closing_gap+coverage_review': 5, 'candidate_exclusion': 4, 'closing_gap': 3, 'local_closing': 3, 'local_closing+closing_gap+candidate_exclusion': 1}

## 允许补测的复核轮

| sample_id | round | review_types | allowed_tools | model_action | protocol | called_tools | verdict/local after | judgment | new_evidence |
|---|---:|---|---|---|---|---|---|---|---|
| genimage__Midjourney__303_midjourney_198__q95 | 0 | closing_consistency+coverage_review | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | maintained | False |
| genimage__ADM__161_adm_85__q95 | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | maintained | False |
| genimage__Wukong__425_wukong_image188__q95 | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | maintained | False |
| genimage__SD14__977_sdv4_00143__q95 | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | maintained | False |
| genimage__SD14__977_sdv4_00143__q95 | 1 | closing_consistency | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | maintained | False |
| genimage__SD15__836_sdv5_00039__q95 | 0 | closing_consistency+coverage_review | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | maintained | False |
| genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95 | 0 | closing_gap+coverage_review | trufor,pim | rewrite_verdict | normal |  | Uncertain/Uncertain | maintained | False |
| genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95 | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | changed | False |
| genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95 | 1 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | maintained | False |
| genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95 | 0 | candidate_exclusion | pim | rewrite_verdict | normal |  | Real/Not tampered | maintained | False |
| genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95 | 0 | closing_consistency+coverage_review | trufor,pim | retest | normal | trufor | None/None | maintained | True |
| genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95 | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | changed | False |
| genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95 | 1 | closing_consistency+coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | maintained | False |
| genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95 | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | changed | False |
| genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95 | 1 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | maintained | False |
| genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95 | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | changed | False |
| genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95 | 1 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | maintained | False |
| mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95 | 0 | coverage_review | trufor,pim | retest | normal | trufor | None/None | maintained | True |
| mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95 | 1 | closing_consistency | pim | rewrite_verdict | normal |  | Fake/Uncertain | maintained | False |
| mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95 | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | maintained | False |
| mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95 | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | changed | False |
| mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95 | 1 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | maintained | False |
| mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95 | 0 | closing_consistency+coverage_review | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | maintained | False |
| mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95 | 0 | closing_consistency+coverage_review | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | maintained | False |
| mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95 | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | changed | False |
| mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95 | 1 | coverage_review | trufor,pim | retest | normal | trufor | None/None | maintained | True |
| mnw__Real__DIV2K_valid_HR__0879__q95 | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | changed | False |
| mnw__Real__DIV2K_valid_HR__0879__q95 | 1 | closing_consistency+coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | maintained | False |
| mnw__Real__DIV2K_valid_HR__0858__q95 | 0 | closing_gap+coverage_review | trufor,pim | rewrite_verdict | normal |  | Uncertain/Uncertain | maintained | False |
| mnw__Real__DIV2K_valid_HR__0814__q95 | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | changed | False |
| mnw__Real__DIV2K_valid_HR__0814__q95 | 1 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | maintained | False |
| mnw__Real__DIV2K_valid_HR__0824__q95 | 0 | closing_consistency+coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | maintained | False |
| mnw__Real__DIV2K_valid_HR__0857__q95 | 0 | closing_gap+coverage_review | trufor,pim | retest | normal | trufor | None/None | maintained | True |
| mnw__Real__DIV2K_valid_HR__0857__q95 | 1 | closing_gap | pim | retest | normal | pim | None/None | maintained | True |
| mnw__Real__DIV2K_valid_HR__0808__q95 | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | changed | False |
| mnw__Real__DIV2K_valid_HR__0808__q95 | 1 | closing_consistency+coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | maintained | False |
| autosplice__44747__authentic | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Uncertain/Uncertain | maintained | False |
| autosplice__44747__authentic | 1 | closing_gap | trufor,pim | retest | normal | trufor | None/None | maintained | True |
| autosplice__44747__edited | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | maintained | False |
| autosplice__41587__authentic | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | maintained | False |
| autosplice__41587__authentic | 1 | closing_consistency | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | maintained | False |
| autosplice__41587__edited | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | changed | False |
| autosplice__41587__edited | 1 | closing_consistency+coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Not tampered | changed | False |
| autosplice__67476__authentic | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | maintained | False |
| autosplice__67476__authentic | 1 | closing_consistency | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | maintained | False |
| autosplice__67476__edited | 0 | closing_consistency+coverage_review | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | maintained | False |
| autosplice__63067__authentic | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | changed | False |
| autosplice__63067__authentic | 1 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | maintained | False |
| autosplice__63067__edited | 0 | closing_consistency+coverage_review | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | maintained | False |
| autosplice__51724__authentic | 0 | closing_gap | pim | retest | normal | pim | None/None | maintained | True |
| autosplice__51724__edited | 0 | closing_consistency+coverage_review | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | maintained | False |
| autosplice__55762__authentic | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | changed | False |
| autosplice__55762__authentic | 1 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | maintained | False |
| autosplice__55762__edited | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | maintained | False |
| columbia__canonxt_kodakdcs330_sub_19__authentic | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | maintained | False |
| columbia__canonxt_kodakdcs330_sub_11__authentic | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | changed | False |
| columbia__canonxt_kodakdcs330_sub_11__authentic | 1 | closing_consistency+coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | maintained | False |
| columbia__canonxt_kodakdcs330_sub_11__edited | 0 | closing_gap+coverage_review | trufor,pim | rewrite_verdict | normal |  | Uncertain/Uncertain | maintained | False |
| columbia__canong3_kodakdcs330_sub_18__authentic | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | changed | False |
| columbia__canong3_kodakdcs330_sub_18__authentic | 1 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | maintained | False |
| columbia__canong3_kodakdcs330_sub_04__authentic | 0 | closing_consistency+coverage_review | trufor,pim | retest | normal | trufor | None/None | changed | True |
| columbia__canong3_kodakdcs330_sub_04__authentic | 1 | candidate_exclusion | pim | rewrite_verdict | normal |  | Real/Not tampered | maintained | False |
| columbia__canong3_kodakdcs330_sub_13__authentic | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | changed | False |
| columbia__canong3_kodakdcs330_sub_13__authentic | 1 | coverage_review | trufor,pim | retest | normal | trufor | None/None | maintained | True |
| columbia__canong3_kodakdcs330_sub_13__authentic | 2 | closing_consistency | pim | rewrite_verdict | normal |  | Real/Uncertain | maintained | False |
| columbia__canong3_kodakdcs330_sub_13__edited | 0 | closing_consistency+coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | maintained | False |
| columbia__canong3_canonxt_sub_15__authentic | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | changed | False |
| columbia__canong3_canonxt_sub_15__authentic | 1 | coverage_review | trufor,pim | retest | normal | trufor | None/None | maintained | True |
| columbia__canong3_canonxt_sub_15__edited | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Real/Uncertain | changed | False |
| columbia__canong3_canonxt_sub_15__edited | 1 | coverage_review | trufor,pim | retest | normal | trufor | None/None | changed | True |
| columbia__canong3_canonxt_sub_15__edited | 2 | candidate_exclusion | pim | rewrite_verdict | normal |  | Real/Not tampered | maintained | False |
| eb_gen_045_letter_style_outdoor__original | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | maintained | False |
| eb_gen_045_letter_style_outdoor__original | 1 | closing_consistency | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | maintained | False |
| eb_gen_045_letter_style_outdoor__edited | 0 | coverage_review | trufor,pim | retest | normal | trufor | None/None | changed | True |
| eb_gen_045_letter_style_outdoor__edited | 1 | candidate_exclusion | pim | rewrite_verdict | normal |  | Fake/Not tampered | maintained | False |
| eb_gen_081_ostrich__original | 0 | closing_consistency+coverage_review | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | maintained | False |
| eb_gen_081_ostrich__edited | 0 | closing_consistency+coverage_review | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | maintained | False |
| eb_gen_026_bird__original | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | maintained | False |
| eb_gen_026_bird__edited | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | changed | False |
| eb_gen_026_bird__edited | 1 | closing_consistency+coverage_review | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | maintained | False |
| eb_gen_016_letter_style_real__original | 0 | closing_gap+coverage_review | trufor,pim | retest | normal | trufor | None/None | changed | True |
| eb_gen_016_letter_style_real__original | 1 | local_closing+closing_gap+candidate_exclusion | pim | retest | normal | pim | None/None | maintained | True |
| eb_gen_016_letter_style_real__edited | 0 | local_closing | pim | rewrite_verdict | normal |  | Uncertain/Uncertain | changed | False |
| eb_gen_024_cat__original | 0 | closing_consistency+coverage_review | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | maintained | False |
| eb_gen_024_cat__edited | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | changed | False |
| eb_gen_024_cat__edited | 1 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | maintained | False |
| eb_gen_110_gecko__original | 0 | coverage_review | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | maintained | False |
| eb_gen_110_gecko__edited | 0 | closing_consistency+coverage_review | trufor,pim | rewrite_verdict | normal |  | Fake/Uncertain | maintained | False |

## 候选强度复核轮

| sample_id | round | model_action | protocol | called_tools | judgment | new_evidence |
|---|---:|---|---|---|---|---|
| eb_gen_016_letter_style_real__edited | 0 | rewrite_verdict | normal |  | changed | False |

## 旧版冲突扫描明细

### mnw__Real__DIV2K_valid_HR__0808__q95

- 旧版复核消息 #12 → 下一轮 protocol_mode=`final`
```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-01256c996c），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。不得把已测工具写成未调用。最终结论仍由你决定。
LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [478, 58, 574, 188]，来源 trufor，可靠性 0.36298）；c2（bbox [417, 762, 473, 829]，来源 trufor，可靠性 0.351662）；c3（bbox [448, 187, 486, 225]，来源 trufor，可靠性 0.323165）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。对局部候选：TruFor 在同一内容区域给出强异常且区域可靠性高，PIM 在该处也有重叠响应，并且没有具体同区反证时，可以直接依据专家证据判局部 Tampered 并输出候选框；若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。无需肉眼先看出改了什么，也无需确定编辑手法。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。热区可靠性偏低、证据不足且疑点未解时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确
```

### columbia__canong3_canonxt_sub_15__authentic

- 旧版复核消息 #12 → 下一轮 protocol_mode=`final`
```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-650f4d81e7），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。不得把已测工具写成未调用。最终结论仍由你决定。
LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [129, 0, 218, 9]，来源 trufor，可靠性 0.781424）；c3（bbox [246, 881, 315, 908]，来源 trufor，可靠性 0.811108）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。对局部候选：TruFor 在同一内容区域给出强异常且区域可靠性高，PIM 在该处也有重叠响应，并且没有具体同区反证时，可以直接依据专家证据判局部 Tampered 并输出候选框；若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。无需肉眼先看出改了什么，也无需确定编辑手法。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。热区可靠性偏低、证据不足且疑点未解时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自
```

### eb_gen_045_letter_style_outdoor__edited

- 旧版复核消息 #12 → 下一轮 protocol_mode=`final`
```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-92a176a25e），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑尚未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。不得把已测工具写成未调用。最终结论仍由你决定。]
```

### eb_gen_016_letter_style_real__original

- 旧版复核消息 #14 → 下一轮 protocol_mode=`final`
```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-fd5c372ea4），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑尚未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。不得把已测工具写成未调用。最终结论仍由你决定。
LAST CHECK（深判结案补测复核）：你的结案以“pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。
LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [995, 949, 1000, 967]，来源 trufor，可靠性 0.786453）；c3（bbox [997, 926, 1000, 931]，来源 trufor，可靠性 0.768601）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。对局部候选：TruFor 在同一内容区域给出强异常且区域可靠性高，PIM 在该处也有重叠响应，并且没有具体同区反证时，可以直接依据专家证据判局部 Tampered 并输出候选框；若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。无需肉眼先看出改了什么，也无需确定编辑手法。“看起来自然”不足以否决这组
```

### eb_gen_024_cat__original

- 旧版复核消息 #12 → 下一轮 protocol_mode=`final`
```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-a93c612664），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。不得把已测工具写成未调用。最终结论仍由你决定。
LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [946, 856, 996, 990]，来源 trufor，可靠性 0.921513）；c3（bbox [495, 583, 530, 609]，来源 trufor，可靠性 0.648583）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。对局部候选：TruFor 在同一内容区域给出强异常且区域可靠性高，PIM 在该处也有重叠响应，并且没有具体同区反证时，可以直接依据专家证据判局部 Tampered 并输出候选框；若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。无需肉眼先看出改了什么，也无需确定编辑手法。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。热区可靠性偏低、证据不足且疑点未解时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 
```

