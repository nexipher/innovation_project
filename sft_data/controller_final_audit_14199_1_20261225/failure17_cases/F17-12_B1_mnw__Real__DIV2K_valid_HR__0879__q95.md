# F17-12 — B1 `mnw__Real__DIV2K_valid_HR__0879__q95`

- 模式/版本：deep / §14.197 new deep
- 真值（仅离线）：总体 `Real`，局部 `Not tampered`
- raw：`Real` / `Not tampered`（总体正确=True，局部正确=True）
- formal：`SYSTEM_FAILURE` / `SYSTEM_FAILURE`（accepted=False）
- 最终状态：`extra_final_correction_objective_validation_failed` / `correction_failed`；修复机会：yes（两次：turn6 final纠正与turn7 extra final-only）
- 工具顺序：`['probe', 'trufor', 'pim']`；calls=3；turns=7；attempts=7；retries=0；truncated=0
- 主类：**F3 协议/字段契约歧义（primary_evidence组合写法被拒）**；次要：F6
- 明确误拒=False；被拒文本确证模型错误=False；协议/预算=True；需人工复核=False；可恢复性=yes_protocol_fix
- 版本影响：V0+V1共用validation_pipeline/parser/prompt schema（prompt的primary_evidence schema V0/V1均未定义组合格式）；B1(V1)触发
- 对 A1+B0 影响：共用；A1 fast schema无primary_evidence字段但parser仍可能接受；B0可触发同问题

## 首次/最终失败点

- 首次失败候选：`v1` (`deep_formal_verdict`) → `['primary_evidence_unknown', 'primary_evidence_unknown']`
- 最终失败码：`['primary_evidence_unknown', 'primary_evidence_unknown', 'primary_evidence_unknown']`；objective_latest=issues；evidence_check=failed；correction_incomplete=budget_exhausted_pending_extra_final_only
- 命中/规则位置：state_machine/validation_pipeline.py:714-810 validate_primary_evidence
- 首次命中片段：

## 逐项校验失败文本（最终候选）

1. [objective_facts/evidence_citation] `primary_evidence_unknown`: primary_evidence 引用了本会话不存在的证据/专家 probe(E-cf1fc161c4)。
   - cited=probe(E-cf1fc161c4) actual_state=absent
   - 反馈：本会话没有 probe(E-cf1fc161c4) 对应的测量记录；请只引用实际投递的 evidence_id/专家，或移除该引用。
2. [objective_facts/evidence_citation] `primary_evidence_unknown`: primary_evidence 引用了本会话不存在的证据/专家 trufor(E-e0422ff03b)。
   - cited=trufor(E-e0422ff03b) actual_state=absent
   - 反馈：本会话没有 trufor(E-e0422ff03b) 对应的测量记录；请只引用实际投递的 evidence_id/专家，或移除该引用。
3. [objective_facts/evidence_citation] `primary_evidence_unknown`: primary_evidence 引用了本会话不存在的证据/专家 pim(E-72ce384a05)。
   - cited=pim(E-72ce384a05) actual_state=absent
   - 反馈：本会话没有 pim(E-72ce384a05) 对应的测量记录；请只引用实际投递的 evidence_id/专家，或移除该引用。

## 模型原始正式回答（最终候选）

### 候选 v3 (deep_formal_verdict; status=issues; adopted=False; rejected=objective_validation_failed_budget_exhausted)

```text
<reasoning>
已执行的测量记录中，probe(E-cf1fc161c4)、trufor(E-e0422ff03b) 和 pim(E-72ce384a05) 均为真实测量，其证据 token 已被系统记录。在裁决中，primary_evidence 引用的专家名称与证据 ID 与系统记录一致，不存在冲突。对于候选 c1（[782,492,861,535]）和 c2（[786,392,824,423]），其响应虽明显，但可靠性不足（0.4099 和 0.2864），且无法与原图中建筑的自然结构（如窗户、浮雕、光影）匹配。PIM 的 c4 候选（[394,375,475,403]）位于建筑中部，响应为 0.5495，但未达到强候选标准，且与 TruFor 候选无实际掩码交集。所有候选区域的异常响应均无法与具体自然结构匹配，因此无法确认为局部编辑。图像在视觉上自然，且 PROBE 的全局真伪分数极低（0.0063），支持整图真实。局部编辑证据不足，且无明确编辑痕迹，因此局部判断为 Not tampered。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe(E-cf1fc161c4)", "trufor(E-e0422ff03b)", "pim(E-72ce384a05)"], "report": "图像整体呈现自然真实，PROBE 全局真伪分数极低（0.0063），支持整图真实。TruFor 和 PIM 的局部编辑检测均未发现可确认的编辑痕迹，其候选区域响应虽存在但可靠性不足，且无法与原图自然结构匹配，故支持局部未被编辑。"}
</verdict>
```

### 候选 v4 (extra_final_only; status=issues; adopted=False; rejected=extra_final_correction_objective_validation_failed)

```text
<reasoning>
已执行的测量记录中，probe(E-cf1fc161c4)、trufor(E-e0422ff03b) 和 pim(E-72ce384a05) 均为真实测量，其证据 token 已被系统记录。在裁决中，primary_evidence 引用的专家名称与证据 ID 与系统记录一致，不存在冲突。对于候选 c1（[782,492,861,535]）和 c2（[786,392,824,423]），其响应虽明显，但可靠性不足（0.4099 和 0.2864），且无法与原图中建筑的自然结构（如窗户、浮雕、光影）匹配。PIM 的 c4 候选（[394,375,475,403]）位于建筑中部，响应为 0.5495，但未达到强候选标准，且与 TruFor 候选无实际掩码交集。所有候选区域的异常响应均无法与具体自然结构匹配，因此无法确认为局部编辑。图像在视觉上自然，且 PROBE 的全局真伪分数极低（0.0063），支持整图真实。局部编辑证据不足，且无明确编辑痕迹，因此局部判断为 Not tampered。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe(E-cf1fc161c4)", "trufor(E-e0422ff03b)", "pim(E-72ce384a05)"], "report": "图像整体呈现自然真实，PROBE 全局真伪分数极低（0.0063），支持整图真实。TruFor 和 PIM 的局部编辑检测均未发现可确认的编辑痕迹，其候选区域响应虽存在但可靠性不足，且无法与原图自然结构匹配，故支持局部未被编辑。"}
</verdict>
```

## 控制器反馈与模型纠正

### feedback:closing_gap_fast (conversation #3)

```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-cf1fc161c4）：已测量（数值、方向与分档见上方证据 token）
问题状态：
- 整图真伪（whole_image_origin）
  - 状态：Measured；已测量：probe(E-cf1fc161c4)；失败：无；可复核：无
  - probe：已测量（E-cf1fc161c4）
- 局部编辑与定位（local_manipulation）
  - 状态：Unmeasured；已测量：无；失败：无；可调用：trufor、pim
  - trufor：尚未测量
  - pim：尚未测量
尚可调用（尚未尝试）：trufor、pim。已尝试但失败：（无）。
当前阶段/权限：investigation；剩余预算：专家调用 5/5，模型轮次 5/6（预算未耗尽）；动作权限：可调用一个尚未测量的适用工具，或直接结案。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
局部尚未测量时不要写成 Not tampered。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。局部指标职责与采纳规则见系统提示的共享证据语义。是否结案取决于具体疑点是否仍影响局部判断；不要求调用全部同类工具；跳过时说明它能补充什么、为什么可跳过；若局部工具尚未尝试且预算允许，先补测；若已失败，说明缺失测量并检查其他工具能否回答部分问题。]
```
模型下一输出：
```text
<planning>
Suspected Region: none
Visual Observation: 图像整体呈现高清晰度，建筑细节、人物、天空和地面纹理均自然，无明显拼接或异常区域。金色圆顶与白色墙体的光影过渡自然，符合真实拍摄特征。
Suspected Anomalies: 无可见的局部编辑痕迹，如添加、删除或替换内容。但为全面评估，需进一步检查是否存在局部编辑。
Tool Target & Hypothesis: <call_trufor></call_trufor> —— 调用局部编辑检测工具，以确认图像中是否存在局部内容被添加、删除或替换的情况，即使肉眼难辨。
</planning>
<call_trufor></call_trufor>
```

### feedback:closing_gap_fast (conversation #6)

```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-cf1fc161c4）：已测量（数值、方向与分档见上方证据 token）
  - trufor（E-e0422ff03b）：已测量（数值、方向与分档见上方证据 token）
问题状态：
- 整图真伪（whole_image_origin）
  - 状态：Measured；已测量：probe(E-cf1fc161c4)；失败：无；可复核：无
  - probe：已测量（E-cf1fc161c4）
- 局部编辑与定位（local_manipulation）
  - 状态：Measured；已测量：trufor(E-e0422ff03b)；失败：无；可复核：pim
  - trufor：已测量（E-e0422ff03b）
  - pim：尚未测量
尚可调用（尚未尝试）：pim。已尝试但失败：（无）。
当前阶段/权限：investigation；剩余预算：专家调用 4/5，模型轮次 4/6（预算未耗尽）；动作权限：可调用一个尚未测量的适用工具，或直接结案。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
目前已有有效局部测量（trufor(E-e0422ff03b)）。是否结案取决于具体疑点是否仍影响局部判断；不要求把所有同类工具调用一遍；跳过另一位局部工具时说明它能补充什么、为什么可跳过；若其他局部工具失败，说明缺失测量及能否由其他工具回答。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。局部指标职责与采纳规则见系统提示的共享证据语义。]
```

### feedback:last_check (conversation #10)

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [782, 492, 861, 535]，来源 trufor，可靠性 0.409908）；c2（bbox [786, 392, 824, 423]，来源 trufor，可靠性 0.286408）；c3（bbox [871, 418, 901, 451]，来源 trufor，可靠性 0.230788）。PROBE 是整图证据，只服务总体 verdict：低档减弱整图 AI 生成嫌疑，不单独建立 Real，也不排除局部编辑；高档增强嫌疑，足够强可支持 Fake；画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独“整图 AI 生成”字段。局部候选沿用 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band`、`per_source`，不得跨专家搬用或把响应与可靠性相乘。`strong_candidate` 是证据强度标记，不是标签或必要条件：TruFor 强=自有响应≥0.75且同区可靠性≥0.60；PIM 强=自有响应≥0.90（无可靠性图）。高响应+中低可靠性仍是有效线索，综合后可支持 Tampered，不得仅因可靠性<0.60 直接判 Not tampered/Uncertain。强候选不自动决定标签，非强候选可结合具体内容、空间与其他有效证据支持 Tampered。同区 TruFor/PIM 响应可相互补充但不证明同一编辑事实；PIM 未同区复现不否定 TruFor 独立证据；不同区域分别判断。排除热区需指出位置形状吻合的具体原图结构；可见水印/logo/时间戳/边框/UI 例外只适用于该候选，自然背景/纹理属于图像内容。判“支持编辑”时局部必须 Tampered 且总体 Fake，不得仅因看不出内容变化而保留局部 Uncertain；所有 material 候选均被解释或没有候选支持编辑时才判局部 Not tampered。最终标签由模型决定；控制器只填兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。
客观事实校验：你的正式裁决与已执行记录/候选事实存在冲突：
- primary_evidence 引用了本会话不存在的证据/专家 probe(E-cf1fc161c4)。
- primary_evidence 引用了本会话不存在的证据/专家 trufor(E-e0422ff03b)。
当前允许的动作：从可调用的 `pim` 中选择一个补测（只输出一个 <call_x>），或基于已有证据修正上述冲突并重新输出正式裁决；最终结论仍由你决定。
控制器不会替你修改标签、报告或候选事实。]
```
模型下一输出：
```text
<planning>
Suspected Region: none
Visual Observation: 图像整体呈现高清晰度，建筑细节、人物、天空和地面纹理均自然，无明显拼接或异常区域。金色圆顶与白色墙体的光影过渡自然，符合真实拍摄特征。
Suspected Anomalies: 无可见的局部编辑痕迹，如添加、删除或替换内容。但为全面评估，需进一步检查是否存在局部编辑。
Tool Target & Hypothesis: <call_pim></call_pim> —— 调用局部编辑检测工具，以确认图像中是否存在局部内容被添加、删除或替换的情况，即使肉眼难辨。
</planning>
<call_pim></call_pim>
```

### feedback:closing_gap_fast (conversation #13)

```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-cf1fc161c4）：已测量（数值、方向与分档见上方证据 token）
  - trufor（E-e0422ff03b）：已测量（数值、方向与分档见上方证据 token）
  - pim（E-72ce384a05）：已测量（数值、方向与分档见上方证据 token）
问题状态：
- 整图真伪（whole_image_origin）
  - 状态：Measured；已测量：probe(E-cf1fc161c4)；失败：无；可复核：无
  - probe：已测量（E-cf1fc161c4）
- 局部编辑与定位（local_manipulation）
  - 状态：Measured；已测量：trufor(E-e0422ff03b)、pim(E-72ce384a05)；失败：无；可复核：无
  - trufor：已测量（E-e0422ff03b）
  - pim：已测量（E-72ce384a05）
尚可调用（尚未尝试）：（无）。已尝试但失败：（无）。
当前阶段/权限：investigation；剩余预算：专家调用 3/5，模型轮次 2/6（预算未耗尽）；动作权限：可调用一个尚未测量的适用工具，或直接结案。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
目前已有有效局部测量（trufor(E-e0422ff03b)、pim(E-72ce384a05)）。是否结案取决于具体疑点是否仍影响局部判断；不要求把所有同类工具调用一遍；跳过另一位局部工具时说明它能补充什么、为什么可跳过；若其他局部工具失败，说明缺失测量及能否由其他工具回答。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。局部指标职责与采纳规则见系统提示的共享证据语义。]
```

### feedback:last_check (conversation #16)

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [782, 492, 861, 535]，来源 trufor，可靠性 0.409908）；c2（bbox [786, 392, 824, 423]，来源 trufor，可靠性 0.286408）。PROBE 是整图证据，只服务总体 verdict：低档减弱整图 AI 生成嫌疑，不单独建立 Real，也不排除局部编辑；高档增强嫌疑，足够强可支持 Fake；画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独“整图 AI 生成”字段。局部候选沿用 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band`、`per_source`，不得跨专家搬用或把响应与可靠性相乘。`strong_candidate` 是证据强度标记，不是标签或必要条件：TruFor 强=自有响应≥0.75且同区可靠性≥0.60；PIM 强=自有响应≥0.90（无可靠性图）。高响应+中低可靠性仍是有效线索，综合后可支持 Tampered，不得仅因可靠性<0.60 直接判 Not tampered/Uncertain。强候选不自动决定标签，非强候选可结合具体内容、空间与其他有效证据支持 Tampered。同区 TruFor/PIM 响应可相互补充但不证明同一编辑事实；PIM 未同区复现不否定 TruFor 独立证据；不同区域分别判断。排除热区需指出位置形状吻合的具体原图结构；可见水印/logo/时间戳/边框/UI 例外只适用于该候选，自然背景/纹理属于图像内容。判“支持编辑”时局部必须 Tampered 且总体 Fake，不得仅因看不出内容变化而保留局部 Uncertain；所有 material 候选均被解释或没有候选支持编辑时才判局部 Not tampered。最终标签由模型决定；控制器只填兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。
客观事实校验：你的正式裁决与已执行记录/候选事实存在冲突：
- primary_evidence 引用了本会话不存在的证据/专家 probe(E-cf1fc161c4)。
- primary_evidence 引用了本会话不存在的证据/专家 trufor(E-e0422ff03b)。
- primary_evidence 引用了本会话不存在的证据/专家 pim(E-72ce384a05)。
当前只允许基于已有证据重写正式裁决（不要调用新专家）；请修正上述与真实记录冲突的断言/引用，保留真实测量状态与证据，最终标签由你决定。
控制器不会替你修改标签、报告或候选事实。]
```
模型下一输出：
```text
<reasoning>
已执行的测量记录中，probe(E-cf1fc161c4)、trufor(E-e0422ff03b) 和 pim(E-72ce384a05) 均为真实测量，其证据 token 已被系统记录。在裁决中，primary_evidence 引用的专家名称与证据 ID 与系统记录一致，不存在冲突。对于候选 c1（[782,492,861,535]）和 c2（[786,392,824,423]），其响应虽明显，但可靠性不足（0.4099 和 0.2864），且无法与原图中建筑的自然结构（如窗户、浮雕、光影）匹配。PIM 的 c4 候选（[394,375,475,403]）位于建筑中部，响应为 0.5495，但未达到强候选标准，且与 TruFor 候选无实际掩码交集。所有候选区域的异常响应均无法与具体自然结构匹配，因此无法确认为局部编辑。图像在视觉上自然，且 PROBE 的全局真伪分数极低（0.0063），支持整图真实。局部编辑证据不足，且无明确编辑痕迹，因此局部判断为 Not tampered。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe(E-cf1fc161c4)", "trufor(E-e0422ff03b)", "pim(E-72ce384a05)"], "report": "图像整体呈现自然真实，PROBE 全局真伪分数极低（0.0063），支持整图真实。TruFor 和 PIM 的局部编辑检测均未发现可确认的编辑痕迹，其候选区域响应虽存在但可靠性不足，且无法与原图自然结构匹配，故支持局部未被编辑。"}
</verdict>
```

### feedback:objective_validation (conversation #18)

```text
[System: 客观事实校验：你的正式裁决与已执行记录/候选事实存在冲突：
- primary_evidence 引用了本会话不存在的证据/专家 probe(E-cf1fc161c4)。
- primary_evidence 引用了本会话不存在的证据/专家 trufor(E-e0422ff03b)。
- primary_evidence 引用了本会话不存在的证据/专家 pim(E-72ce384a05)。
这是本会话唯一一次额外的 final-only 正式裁决纠正机会：本轮不重新开放调查、不调用专家，只依据已有证据修正上述冲突并重新输出完整 <reasoning>、report 和 <verdict>，不要输出 <call_x>。
控制器不会替你修改标签、报告或候选事实。]
```

### feedback:final_format_contract (conversation #19)

```text
[System: 结案输出格式：本轮只重写裁决，请输出简短的 <reasoning> 和完整的 <verdict>；如果直接返回结构完整、可解析的裸 <verdict> 也可以接受。不要输出 <call_*>，不要调用任何专家。]
```
模型下一输出：
```text
<reasoning>
已执行的测量记录中，probe(E-cf1fc161c4)、trufor(E-e0422ff03b) 和 pim(E-72ce384a05) 均为真实测量，其证据 token 已被系统记录。在裁决中，primary_evidence 引用的专家名称与证据 ID 与系统记录一致，不存在冲突。对于候选 c1（[782,492,861,535]）和 c2（[786,392,824,423]），其响应虽明显，但可靠性不足（0.4099 和 0.2864），且无法与原图中建筑的自然结构（如窗户、浮雕、光影）匹配。PIM 的 c4 候选（[394,375,475,403]）位于建筑中部，响应为 0.5495，但未达到强候选标准，且与 TruFor 候选无实际掩码交集。所有候选区域的异常响应均无法与具体自然结构匹配，因此无法确认为局部编辑。图像在视觉上自然，且 PROBE 的全局真伪分数极低（0.0063），支持整图真实。局部编辑证据不足，且无明确编辑痕迹，因此局部判断为 Not tampered。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe(E-cf1fc161c4)", "trufor(E-e0422ff03b)", "pim(E-72ce384a05)"], "report": "图像整体呈现自然真实，PROBE 全局真伪分数极低（0.0063），支持整图真实。TruFor 和 PIM 的局部编辑检测均未发现可确认的编辑痕迹，其候选区域响应虽存在但可靠性不足，且无法与原图自然结构匹配，故支持局部未被编辑。"}
</verdict>
```

## 审计七问（本案例）

- **初始模型是否出错？** no（三项均写“probe(E-cf1fc161c4)”等，专家名与证据ID均在会话存在且一一对应；模型明确认为引用一致）
- **控制器是否发现问题？** no（validate_primary_evidence只接受裸evidence_id或专家名/call_id；prompt schema仅写primary_evidence:["evidence_name1"]未规定格式，未禁止“专家(ID)”组合；解析器不归一化）
- **问题是否值得阻止最终裁决？** no（引用真实有效证据；raw Real/Not tampered均=truth）
- **反馈是否准确可执行？** partial（反馈说本会话没有probe(E-id)对应记录并请引用实际ID/专家，但模型把“专家(ID)”视为已引用两者，且未告知需拆成裸ID；模型v3与extra final都原样重复）
- **模型是否有实际修复机会？** yes（两次：turn6 final纠正与turn7 extra final-only）
- **最终失败直接原因？** primary_evidence_unknown×3在v1/v2/v3与extra final v4持续；extra_final_correction_objective_validation_failed
- **是否属于冻结前必须修复工程问题？** yes（明确的提示schema/validator/parser契约不一致；且extra final-only被同问题阻塞）
- **建议修复/处理？** 统一primary_evidence契约：prompt明确允许格式（建议裸evidence_id或专家名二选一并给示例）；validate_primary_evidence解析并规范化source(E-id)/evidence_name(E-id)，仅当组件不存在才报unknown；或parser归一化并保留原值；补复合写法正反例测试
- **raw/form差异与恢复性？** raw Real/Not tampered=truth（总体+局部均判对）

原始记录：`sft_data/trufor_full_regression_14198_20261224/deep/B1/orig44_batch1/records.json`；轨迹：`sft_data/trufor_full_regression_14198_20261224/deep/B1/orig44_batch1/traces/forensic_sft_session_20261224_223746_0879.json`
