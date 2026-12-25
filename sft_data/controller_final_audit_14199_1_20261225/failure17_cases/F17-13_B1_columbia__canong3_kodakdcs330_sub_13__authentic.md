# F17-13 — B1 `columbia__canong3_kodakdcs330_sub_13__authentic`

- 模式/版本：deep / §14.197 new deep
- 真值（仅离线）：总体 `Real`，局部 `Not tampered`
- raw：`Real` / `Not tampered`（总体正确=True，局部正确=True）
- formal：`SYSTEM_FAILURE` / `SYSTEM_FAILURE`（accepted=False）
- 最终状态：`correction_objective_validation_failed` / `correction_failed`；修复机会：yes（turn5 final纠正；模型v3原样重复）
- 工具顺序：`['probe', 'trufor']`；calls=2；turns=5；attempts=5；retries=0；truncated=0
- 主类：**F3 协议/字段契约歧义 + 潜在未调用PIM负向声明**；次要：F1, F6
- 明确误拒=False；被拒文本确证模型错误=True；协议/预算=True；需人工复核=True；可恢复性=contested_latent_error
- 版本影响：共用validation_pipeline/parser/prompt schema；V1(B1)触发；V0/B0同样存在负向声明漏检（b2ca/51724 A0等）
- 对 A1+B0 影响：共用；B0受negative claim漏洞影响；A1同validation规则

## 首次/最终失败点

- 首次失败候选：`v1` (`deep_formal_verdict`) → `['primary_evidence_unknown', 'primary_evidence_unknown']`
- 最终失败码：`['primary_evidence_unknown', 'primary_evidence_unknown']`；objective_latest=issues；evidence_check=failed；correction_incomplete=objective_validation_failed
- 命中/规则位置：state_machine/validation_pipeline.py:714-810 validate_primary_evidence
- 首次命中片段：

## 逐项校验失败文本（最终候选）

1. [objective_facts/evidence_citation] `primary_evidence_unknown`: primary_evidence 引用了本会话不存在的证据/专家 probe(E-4bcaf25774)。
   - cited=probe(E-4bcaf25774) actual_state=absent
   - 反馈：本会话没有 probe(E-4bcaf25774) 对应的测量记录；请只引用实际投递的 evidence_id/专家，或移除该引用。
2. [objective_facts/evidence_citation] `primary_evidence_unknown`: primary_evidence 引用了本会话不存在的证据/专家 trufor(E-38d64de9a2)。
   - cited=trufor(E-38d64de9a2) actual_state=absent
   - 反馈：本会话没有 trufor(E-38d64de9a2) 对应的测量记录；请只引用实际投递的 evidence_id/专家，或移除该引用。

## 模型原始正式回答（最终候选）

### 候选 v2 (deep_formal_verdict; status=issues; adopted=False; rejected=objective_validation_failed)

```text
<reasoning>
已执行记录中，probe(E-4bcaf25774) 和 trufor(E-38d64de9a2) 均为本会话实际测量的证据，其 token 已在系统中记录。primary_evidence 引用的专家 ID 与已执行记录一致，不存在冲突。系统提示的“LAST CHECK”要求对高响应候选 c1（bbox [262, 490, 336, 581]，可靠性 0.460804）进行复核，但该候选的异常响应可被自然结构解释（位于海报文字区域，响应与文字边缘、光照变化吻合），且未达到强候选标准（响应 0.837938 ≥ 0.75 但可靠性 0.460804 < 0.60），因此不足以支持局部 Tampered。结合原图内容，该候选的异常响应可被解释为自然结构，不影响局部 Not tampered 的结论。

由于 TruFor 的图级分数低、候选区域未达强信号、且异常响应可被自然结构解释，因此局部编辑的疑点不足。根据规则，局部 Not tampered 需要所有材料候选均被解释或无候选支持编辑。当前三个候选区域的异常响应均可被自然结构解释，因此可判定为 Not tampered。

整图真伪由 PROBE 判定为 Real（低档），且局部编辑未被证实，因此整体 verdict 为 Real。局部 Not tampered 与整体 Real 一致，符合规则。

PIM 尚未测量，但根据共享规则，PIM 未在原请求区域复现异常，不能直接否定 TruFor 的独立证据。由于 TruFor 的证据已足够支持 Not tampered，且 PIM 的缺失不影响当前结论，因此无需调用 PIM。

综上，图像整体为真实拍摄，无局部编辑痕迹，结论为 Real。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe(E-4bcaf25774)", "trufor(E-38d64de9a2)"], "report": "图像整体为真实拍摄，无局部编辑痕迹。PROBE 判定整图真伪为 Real（低档），TruFor 的局部编辑检测未发现强信号，其候选区域的异常响应可被自然结构解释，因此判定为 Not tampered。"}
</verdict>
```

### 候选 v3 (evidence_correction; status=issues; adopted=False; rejected=objective_validation_failed)

```text
<reasoning>
已执行记录中，probe(E-4bcaf25774) 和 trufor(E-38d64de9a2) 均为本会话实际测量的证据，其 token 已在系统中记录。primary_evidence 引用的专家 ID 与已执行记录一致，不存在冲突。系统提示的“LAST CHECK”要求对高响应候选 c1（bbox [262, 490, 336, 581]，可靠性 0.460804）进行复核，但该候选的异常响应可被自然结构解释（位于海报文字区域，响应与文字边缘、光照变化吻合），且未达到强候选标准（响应 0.837938 ≥ 0.75 但可靠性 0.460804 < 0.60），因此不足以支持局部 Tampered。结合原图内容，该候选的异常响应可被解释为自然结构，不影响局部 Not tampered 的结论。

由于 TruFor 的图级分数低、候选区域未达强信号、且异常响应可被自然结构解释，因此局部编辑的疑点不足。根据规则，局部 Not tampered 需要所有材料候选均被解释或无候选支持编辑。当前三个候选区域的异常响应均可被自然结构解释，因此可判定为 Not tampered。

整图真伪由 PROBE 判定为 Real（低档），且局部编辑未被证实，因此整体 verdict 为 Real。局部 Not tampered 与整体 Real 一致，符合规则。

PIM 尚未测量，但根据共享规则，PIM 未在原请求区域复现异常，不能直接否定 TruFor 的独立证据。由于 TruFor 的证据已足够支持 Not tampered，且 PIM 的缺失不影响当前结论，因此无需调用 PIM。

综上，图像整体为真实拍摄，无局部编辑痕迹，结论为 Real。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe(E-4bcaf25774)", "trufor(E-38d64de9a2)"], "report": "图像整体为真实拍摄，无局部编辑痕迹。PROBE 判定整图真伪为 Real（低档），TruFor 的局部编辑检测未发现强信号，其候选区域的异常响应可被自然结构解释，因此判定为 Not tampered。"}
</verdict>
```

## 控制器反馈与模型纠正

### feedback:closing_gap_fast (conversation #3)

```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-4bcaf25774）：已测量（数值、方向与分档见上方证据 token）
问题状态：
- 整图真伪（whole_image_origin）
  - 状态：Measured；已测量：probe(E-4bcaf25774)；失败：无；可复核：无
  - probe：已测量（E-4bcaf25774）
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
<reasoning>
PROBE 已测量整图真伪，其原始分数为 0.0005，位于 [0.0, 0.2) 低档，方向为 Real，显著减弱整图 AI 生成嫌疑。该分数未校准，不直接等同于“整图真实”，但其低值表明图像整体更符合真实拍摄特征，而非AI生成。此测量未涉及局部编辑，因此不能排除局部编辑的可能性。当前图像中无明显拼接痕迹或生成式异常，但局部编辑仍需进一步验证。

由于整图真伪已由 PROBE 判定为 Real（低档），且图像内容自然、无明显AI生成迹象，局部编辑的疑点尚未被证实。根据规则，若局部编辑未被证实，且无其他工具测量局部编辑，不能直接判定为 Not tampered。因此，需调用局部编辑工具（trufor 或 pim）进行进一步验证。

调用 trufor 作为首选，因其可提供局部编辑的分数、异常图与置信度图，能更全面地评估是否存在局部编辑。若 trufor 的结果支持局部编辑，则需结合图像内容判断是否为真实编辑（如海报文字、纸张折痕等），并最终决定整体 verdict。若 trufor 未发现异常，则可考虑是否需要 pim 进行二次验证，但当前阶段优先调用 trufor。

调用 trufor 后，将根据其返回的局部编辑分数、异常图与置信度图，结合图像内容，判断是否存在局部编辑。若 trufor 显示无异常，则可判定为 Not tampered；若显示异常，则需结合图像内容判断是否为真实编辑，并最终决定整体 verdict。
</reasoning>
<call_trufor></call_trufor>
```

### feedback:closing_gap_fast (conversation #6)

```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-4bcaf25774）：已测量（数值、方向与分档见上方证据 token）
  - trufor（E-38d64de9a2）：已测量（数值、方向与分档见上方证据 token）
问题状态：
- 整图真伪（whole_image_origin）
  - 状态：Measured；已测量：probe(E-4bcaf25774)；失败：无；可复核：无
  - probe：已测量（E-4bcaf25774）
- 局部编辑与定位（local_manipulation）
  - 状态：Measured；已测量：trufor(E-38d64de9a2)；失败：无；可复核：pim
  - trufor：已测量（E-38d64de9a2）
  - pim：尚未测量
尚可调用（尚未尝试）：pim。已尝试但失败：（无）。
当前阶段/权限：investigation；剩余预算：专家调用 4/5，模型轮次 4/6（预算未耗尽）；动作权限：可调用一个尚未测量的适用工具，或直接结案。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
目前已有有效局部测量（trufor(E-38d64de9a2)）。是否结案取决于具体疑点是否仍影响局部判断；不要求把所有同类工具调用一遍；跳过另一位局部工具时说明它能补充什么、为什么可跳过；若其他局部工具失败，说明缺失测量及能否由其他工具回答。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。局部指标职责与采纳规则见系统提示的共享证据语义。]
```

### feedback:last_check (conversation #10)

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [262, 490, 336, 581]，来源 trufor，可靠性 0.460804）。PROBE 是整图证据，只服务总体 verdict：低档减弱整图 AI 生成嫌疑，不单独建立 Real，也不排除局部编辑；高档增强嫌疑，足够强可支持 Fake；画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独“整图 AI 生成”字段。局部候选沿用 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band`、`per_source`，不得跨专家搬用或把响应与可靠性相乘。`strong_candidate` 是证据强度标记，不是标签或必要条件：TruFor 强=自有响应≥0.75且同区可靠性≥0.60；PIM 强=自有响应≥0.90（无可靠性图）。高响应+中低可靠性仍是有效线索，综合后可支持 Tampered，不得仅因可靠性<0.60 直接判 Not tampered/Uncertain。强候选不自动决定标签，非强候选可结合具体内容、空间与其他有效证据支持 Tampered。同区 TruFor/PIM 响应可相互补充但不证明同一编辑事实；PIM 未同区复现不否定 TruFor 独立证据；不同区域分别判断。排除热区需指出位置形状吻合的具体原图结构；可见水印/logo/时间戳/边框/UI 例外只适用于该候选，自然背景/纹理属于图像内容。判“支持编辑”时局部必须 Tampered 且总体 Fake，不得仅因看不出内容变化而保留局部 Uncertain；所有 material 候选均被解释或没有候选支持编辑时才判局部 Not tampered。最终标签由模型决定；控制器只填兼容的 whole_image_generation 字段。 若需要补测，只输出一个 <call_x>；若仍要 Not tampered，请具体说明这些候选为何不影响局部结论。最终结论仍由你决定。
客观事实校验：你的正式裁决与已执行记录/候选事实存在冲突：
- primary_evidence 引用了本会话不存在的证据/专家 probe(E-4bcaf25774)。
- primary_evidence 引用了本会话不存在的证据/专家 trufor(E-38d64de9a2)。
当前允许的动作：从可调用的 `pim` 中选择一个补测（只输出一个 <call_x>），或基于已有证据修正上述冲突并重新输出正式裁决；最终结论仍由你决定。
控制器不会替你修改标签、报告或候选事实。]
```
模型下一输出：
```text
<reasoning>
已执行记录中，probe(E-4bcaf25774) 和 trufor(E-38d64de9a2) 均为本会话实际测量的证据，其 token 已在系统中记录。primary_evidence 引用的专家 ID 与已执行记录一致，不存在冲突。系统提示的“LAST CHECK”要求对高响应候选 c1（bbox [262, 490, 336, 581]，可靠性 0.460804）进行复核，但该候选的异常响应可被自然结构解释（位于海报文字区域，响应与文字边缘、光照变化吻合），且未达到强候选标准（响应 0.837938 ≥ 0.75 但可靠性 0.460804 < 0.60），因此不足以支持局部 Tampered。结合原图内容，该候选的异常响应可被解释为自然结构，不影响局部 Not tampered 的结论。

由于 TruFor 的图级分数低、候选区域未达强信号、且异常响应可被自然结构解释，因此局部编辑的疑点不足。根据规则，局部 Not tampered 需要所有材料候选均被解释或无候选支持编辑。当前三个候选区域的异常响应均可被自然结构解释，因此可判定为 Not tampered。

整图真伪由 PROBE 判定为 Real（低档），且局部编辑未被证实，因此整体 verdict 为 Real。局部 Not tampered 与整体 Real 一致，符合规则。

PIM 尚未测量，但根据共享规则，PIM 未在原请求区域复现异常，不能直接否定 TruFor 的独立证据。由于 TruFor 的证据已足够支持 Not tampered，且 PIM 的缺失不影响当前结论，因此无需调用 PIM。

综上，图像整体为真实拍摄，无局部编辑痕迹，结论为 Real。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe(E-4bcaf25774)", "trufor(E-38d64de9a2)"], "report": "图像整体为真实拍摄，无局部编辑痕迹。PROBE 判定整图真伪为 Real（低档），TruFor 的局部编辑检测未发现强信号，其候选区域的异常响应可被自然结构解释，因此判定为 Not tampered。"}
</verdict>
```

### feedback:objective_validation (conversation #12)

```text
[System: 客观事实校验：你的正式裁决与已执行记录/候选事实存在冲突：
- primary_evidence 引用了本会话不存在的证据/专家 probe(E-4bcaf25774)。
- primary_evidence 引用了本会话不存在的证据/专家 trufor(E-38d64de9a2)。
当前只允许基于已有证据重写正式裁决（不要调用新专家）；请修正上述与真实记录冲突的断言/引用，保留真实测量状态与证据，最终标签由你决定。
控制器不会替你修改标签、报告或候选事实。]
```

### feedback:final_format_contract (conversation #13)

```text
[System: 结案输出格式：本轮只重写裁决，请输出简短的 <reasoning> 和完整的 <verdict>；如果直接返回结构完整、可解析的裸 <verdict> 也可以接受。不要输出 <call_*>，不要调用任何专家。]
```
模型下一输出：
```text
<reasoning>
已执行记录中，probe(E-4bcaf25774) 和 trufor(E-38d64de9a2) 均为本会话实际测量的证据，其 token 已在系统中记录。primary_evidence 引用的专家 ID 与已执行记录一致，不存在冲突。系统提示的“LAST CHECK”要求对高响应候选 c1（bbox [262, 490, 336, 581]，可靠性 0.460804）进行复核，但该候选的异常响应可被自然结构解释（位于海报文字区域，响应与文字边缘、光照变化吻合），且未达到强候选标准（响应 0.837938 ≥ 0.75 但可靠性 0.460804 < 0.60），因此不足以支持局部 Tampered。结合原图内容，该候选的异常响应可被解释为自然结构，不影响局部 Not tampered 的结论。

由于 TruFor 的图级分数低、候选区域未达强信号、且异常响应可被自然结构解释，因此局部编辑的疑点不足。根据规则，局部 Not tampered 需要所有材料候选均被解释或无候选支持编辑。当前三个候选区域的异常响应均可被自然结构解释，因此可判定为 Not tampered。

整图真伪由 PROBE 判定为 Real（低档），且局部编辑未被证实，因此整体 verdict 为 Real。局部 Not tampered 与整体 Real 一致，符合规则。

PIM 尚未测量，但根据共享规则，PIM 未在原请求区域复现异常，不能直接否定 TruFor 的独立证据。由于 TruFor 的证据已足够支持 Not tampered，且 PIM 的缺失不影响当前结论，因此无需调用 PIM。

综上，图像整体为真实拍摄，无局部编辑痕迹，结论为 Real。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe(E-4bcaf25774)", "trufor(E-38d64de9a2)"], "report": "图像整体为真实拍摄，无局部编辑痕迹。PROBE 判定整图真伪为 Real（低档），TruFor 的局部编辑检测未发现强信号，其候选区域的异常响应可被自然结构解释，因此判定为 Not tampered。"}
</verdict>
```

## 审计七问（本案例）

- **初始模型是否出错？** partial（raw Real/Not tampered=truth且primary_evidence组合写法引用真实证据；但reasoning含“PIM尚未测量，但…PIM未在原请求区域复现异常”，PIM实际未调用，属BA-1/BB-3未调用负向声明漏洞，当前未校验）
- **控制器是否发现问题？** no for primary_evidence_unknown（契约歧义误拒）；同时yes for latent问题但现行校验未检出（未测PIM负向声明漏检）
- **问题是否值得阻止最终裁决？** partial（primary_evidence格式不应拦；未调用PIM却称其未复现异常是真实模型事实错误，冻结前需纳入校验/纠正）
- **反馈是否准确可执行？** partial（反馈只指primary_evidence未知，未指出未调用PIM负向声明；模型纠正原样复述）
- **模型是否有实际修复机会？** yes（turn5 final纠正；模型v3原样重复）
- **最终失败直接原因？** primary_evidence_unknown×2在v1/v2/v3重复，correction_objective_validation_failed；潜在negative_claim未校验
- **是否属于冻结前必须修复工程问题？** yes（primary_evidence契约统一 + 未调用专家负向声明校验；不可仅因GT对就接受）
- **建议修复/处理？** 规范primary_evidence格式并归一化source(ID)；在validate_measurement_state新增未调用专家负向结果声明校验（保留条件/能力/未测说明，排除只写‘未测量/尚未复测’等真实状态），并加51724/columbia13/d63c_B1反例及正例回归；修复后需真实小跑验证
- **raw/form差异与恢复性？** raw Real/Not tampered=truth（总体+局部均判对），但含未校验真实事实错误

原始记录：`sft_data/trufor_full_regression_14198_20261224/deep/B1/orig44_batch1/records.json`；轨迹：`sft_data/trufor_full_regression_14198_20261224/deep/B1/orig44_batch1/traces/forensic_sft_session_20261224_224411_canong3_05_sub_03__authentic.json`
