# §14.136 正常/最终复核 prompt_text 对照

## 汇总

```json
{
  "normal_main_preserved_rounds": 83,
  "normal_main_markers_present": 83,
  "total_rounds": 102,
  "final_forbidden_violations": 0,
  "final_rounds": 6,
  "normal_local_closing_rounds": 13,
  "normal_local_closing_has_skip_reason_req": 13,
  "normal_local_closing_keeps_main_corrections": 13
}
```

## 系统 prompt 对照

```json
{
  "A_14_130": {
    "chars": 41654,
    "sha256": "c5236351e347a021",
    "text_sha256": "c5236351e347a021b7fd5da8340df686c04a6e9954383adc4b35dc7a267af500"
  },
  "C_14_136": {
    "chars": 41654,
    "sha256": "c5236351e347a021",
    "text_sha256": "c5236351e347a021b7fd5da8340df686c04a6e9954383adc4b35dc7a267af500"
  }
}
```

## 分类计数（按轮）

{'normal_main_preserved': 83, 'final_rewrite_only': 6, 'normal_local_closing_adapted': 13}

## 实际反馈分类样例

### genimage__Midjourney__303_midjourney_198__q95 ['closing_consistency', 'coverage_review'] (normal_main_preserved, normal)
- prompt_chars=47017 prompt_sha16=f5c18c15905de64b feedback_in_prompt_text=True
```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

### genimage__Midjourney__303_midjourney_198__q95 ['candidate_exclusion'] (normal_main_preserved, normal)
- prompt_chars=65315 prompt_sha16=e9f32193b59dcf0f feedback_in_prompt_text=True
```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [523, 501, 601, 564]，来源 trufor，可靠性 0.111399）；c2（bbox [139, 384, 160, 427]，来源 trufor，可靠性 0.158875）；c3（bbox [169, 418, 187, 433]，来源 trufor，可靠性 0.299011）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。对局部候选：TruFor 在同一内容区域给出强异常且区域可靠性高，PIM 在该处也有重叠响应，并且没有具体同区反证时，可以直接依据专家证据判局部 Tampered 并输出候选框；若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。无需肉眼先看出改了什么，也无需确定编辑手法。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。热区可靠性偏低、证据不足且疑点未解时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```

### genimage__ADM__161_adm_85__q95 ['coverage_review'] (normal_main_preserved, normal)
- prompt_chars=46352 prompt_sha16=a38c69902f792668 feedback_in_prompt_text=True
```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

### genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95 ['closing_gap', 'coverage_review'] (normal_main_preserved, normal)
- prompt_chars=47232 prompt_sha16=4bc2ece18314e20e feedback_in_prompt_text=True
```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案补测复核）：你的结案以“trufor、pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

### genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95 ['closing_gap'] (normal_main_preserved, normal)
- prompt_chars=58355 prompt_sha16=ea99e1f772833886 feedback_in_prompt_text=True
```text
[System: LAST CHECK（深判结案补测复核）：你的结案以“pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。]
```

### genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95 ['local_closing'] (final_rewrite_only, final)
- prompt_chars=71642 prompt_sha16=1e5e43a0ac5f7077 feedback_in_prompt_text=True
```text
[System: LAST CHECK（深判局部结案复核）：局部 Tampered 的候选未达到强档：TruFor 需响应≥0.75 且同区可靠性≥0.60；PIM-only 需响应≥0.90，或有同区强 TruFor 支持。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。不得把已测工具写成未调用。最终结论仍由你决定。]
```

### genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95 ['candidate_exclusion'] (final_rewrite_only, final)
- prompt_chars=77179 prompt_sha16=c74a8ea0ef0e5fc1 feedback_in_prompt_text=True
```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c5（bbox [744, 270, 863, 392]，来源 pim，可靠性 不可用）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。对局部候选：TruFor 在同一内容区域给出强异常且区域可靠性高，PIM 在该处也有重叠响应，并且没有具体同区反证时，可以直接依据专家证据判局部 Tampered 并输出候选框；若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。无需肉眼先看出改了什么，也无需确定编辑手法。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。热区可靠性偏低、证据不足且疑点未解时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]
```

### mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95 ['local_closing'] (normal_local_closing_adapted, normal)
- prompt_chars=64010 prompt_sha16=07e3c5290d42ac87 feedback_in_prompt_text=True
```text
[System: LAST CHECK（深判局部结案复核）：局部 Tampered 的候选未达到强档：TruFor 需响应≥0.75 且同区可靠性≥0.60；PIM-only 需响应≥0.90，或有同区强 TruFor 支持。 请保留并修正上述全部问题：若需要补测，请从仍适用且可调用的局部工具中选择一个（当前仍可调用：`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接结案，请先按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。若直接结案而不调用仍可用的局部工具（当前仍可调用：`pim`），请结合当前图像、已有证据和该工具能力说明为什么它无法实质解决剩余疑点或补测为何不会改变结论；总体已经明确不能单独作为跳过局部调查的理由。不得把已测工具写成未调用。最终结论仍由你决定。]
```

### mnw__Real__DIV2K_valid_HR__0824__q95 ['closing_consistency'] (normal_main_preserved, normal)
- prompt_chars=62805 prompt_sha16=71dc5fb21787c77b feedback_in_prompt_text=True
```text
[System: LAST CHECK（深判结案一致性复核）：你的结案文本把 `pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。]
```

### mnw__Real__DIV2K_valid_HR__0857__q95 ['coverage_review', 'candidate_exclusion'] (normal_main_preserved, normal)
- prompt_chars=66450 prompt_sha16=997f5f6a3974980c feedback_in_prompt_text=True
```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- 总体 verdict=Real，但整图工具的有效测量指向 Fake（如 PROBE 落在增强/大幅增强档）。PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不是单独的“整图 AI-generated”分项；请重新权衡总体，或说明该分数在本案不适用的具体反证，并把总体改为 Uncertain。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。
LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [407, 459, 556, 529]，来源 trufor，可靠性 0.391058）；c2（bbox [127, 326, 179, 435]，来源 trufor，可靠性 0.43867）；c3（bbox [352, 750, 382, 804]，来源 trufor，可靠性 0.454723）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。对局部候选：TruFor 在同一内容区域给出强异常且区域可靠性高，PIM 在该处也有重叠响应，并且没有具体同区反证时，可以直接依据专家证据判局部 Tampered 并输出候选框；若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。无需肉眼先看出改了什么，也无需确定编辑手法。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。热区可靠性偏低、证据不足且疑点未解时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```

### mnw__Real__DIV2K_valid_HR__0808__q95 ['local_closing', 'candidate_exclusion'] (normal_local_closing_adapted, normal)
- prompt_chars=65272 prompt_sha16=2797d5ebf7856bc8 feedback_in_prompt_text=True
```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-01256c996c），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请保留并修正上述全部问题：若需要补测，请从仍适用且可调用的局部工具中选择一个（当前仍可调用：`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接结案，请先按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。若直接结案而不调用仍可用的局部工具（当前仍可调用：`pim`），请结合当前图像、已有证据和该工具能力说明为什么它无法实质解决剩余疑点或补测为何不会改变结论；总体已经明确不能单独作为跳过局部调查的理由。不得把已测工具写成未调用。最终结论仍由你决定。
LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [478, 58, 574, 188]，来源 trufor，可靠性 0.36298）；c2（bbox [417, 762, 473, 829]，来源 trufor，可靠性 0.351662）；c3（bbox [448, 187, 486, 225]，来源 trufor，可靠性 0.323165）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。对局部候选：TruFor 在同一内容区域给出强异常且区域可靠性高，PIM 在该处也有重叠响应，并且没有具体同区反证时，可以直接依据专家证据判局部 Tampered 并输出候选框；若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。无需肉眼先看出改了什么，也无需确定编辑手法。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。热区可靠性偏低、证据不足且疑点未解时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```

### columbia__canonxt_kodakdcs330_sub_19__edited ['coverage_review'] (final_rewrite_only, final)
- prompt_chars=54360 prompt_sha16=2a86729302a3bce0 feedback_in_prompt_text=True
```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持，且当前没有可用于补测的适用工具或剩余预算。本轮不要输出工具调用；请在不伪造测量、不把未测量写成已调查的前提下修正以下问题，并如实说明测量缺失或限制。
- “后期添加”从异常图断言了具体编辑过程。异常图只是响应候选，不是编辑历史；请改为描述响应位置/强度及其局限。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

### eb_gen_045_letter_style_outdoor__edited ['closing_consistency', 'local_closing'] (normal_local_closing_adapted, normal)
- prompt_chars=64130 prompt_sha16=bd5ae3bb4b2e4e7a feedback_in_prompt_text=True
```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-92a176a25e），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑尚未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请保留并修正上述全部问题：若需要补测，请从仍适用且可调用的局部工具中选择一个（当前仍可调用：`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接结案，请先按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。若直接结案而不调用仍可用的局部工具（当前仍可调用：`pim`），请结合当前图像、已有证据和该工具能力说明为什么它无法实质解决剩余疑点或补测为何不会改变结论；总体已经明确不能单独作为跳过局部调查的理由。不得把已测工具写成未调用。最终结论仍由你决定。]
```

### eb_gen_016_letter_style_real__original ['local_closing', 'closing_gap', 'candidate_exclusion'] (normal_local_closing_adapted, normal)
- prompt_chars=67111 prompt_sha16=0dbd9a08d561a11f feedback_in_prompt_text=True
```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-fd5c372ea4），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑尚未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请保留并修正上述全部问题：若需要补测，请从仍适用且可调用的局部工具中选择一个（当前仍可调用：`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接结案，请先按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id；不能采纳则改为 Uncertain 或 Not tampered，并说明原图中哪个具体结构能解释该候选。若直接结案而不调用仍可用的局部工具（当前仍可调用：`pim`），请结合当前图像、已有证据和该工具能力说明为什么它无法实质解决剩余疑点或补测为何不会改变结论；总体已经明确不能单独作为跳过局部调查的理由。不得把已测工具写成未调用。最终结论仍由你决定。
LAST CHECK（深判结案补测复核）：你的结案以“pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。
LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [995, 949, 1000, 967]，来源 trufor，可靠性 0.786453）；c3（bbox [997, 926, 1000, 931]，来源 trufor，可靠性 0.768601）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。对局部候选：TruFor 在同一内容区域给出强异常且区域可靠性高，PIM 在该处也有重叠响应，并且没有具体同区反证时，可以直接依据专家证据判局部 Tampered 并输出候选框；若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。无需肉眼先看出改了什么，也无需确定编辑手法。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。热区可靠性偏低、证据不足且疑点未解时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。]
```

