# F17-11 — B1 `mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95`

- 模式/版本：deep / §14.197 new deep
- 真值（仅离线）：总体 `Fake`，局部 `Not tampered`
- raw：`Fake` / `Uncertain`（总体正确=True，局部正确=False）
- formal：`SYSTEM_FAILURE` / `SYSTEM_FAILURE`（accepted=False）
- 最终状态：`correction_objective_validation_failed` / `correction_failed`；修复机会：yes（turn5 final纠正）
- 工具顺序：`['probe', 'trufor']`；calls=2；turns=5；attempts=6；retries=1；truncated=1
- 主类：**F3 模型表达歧义（“局部编辑未检测”被读成未测量）**；次要：F2
- 明确误拒=False；被拒文本确证模型错误=False；协议/预算=True；需人工复核=True；可恢复性=partial_overall_only
- 版本影响：V0+V1共用validation_pipeline/regex；B1(V1)触发；V0同句同样会被此规则误报
- 对 A1+B0 影响：共用；B0与A1同规则风险

## 首次/最终失败点

- 首次失败候选：`v2` (`deep_formal_verdict`) → `['local_measured_claimed_unmeasured']`
- 最终失败码：`['local_measured_claimed_unmeasured']`；objective_latest=issues；evidence_check=failed；correction_incomplete=objective_validation_failed
- 命中/规则位置：state_machine/validation_pipeline.py:478-711 validate_measurement_state; state_machine/validation_pipeline.py:_LOCAL_MISSING_PATTERNS
- 首次命中片段：

## 逐项校验失败文本（最终候选）

1. [objective_facts/measurement_state] `local_measured_claimed_unmeasured`: 局部编辑实际已测量（TruFor=E-f4878592e3），但结案文本声称局部编辑尚未测量/无局部测量。
   - 原文：`局部编辑未检测`
   - 反馈：局部编辑已有有效测量结果；请按实际 tool_status 改写“局部未测量/无局部测量”的断言；若认为证据不足，应写成证据判断而不是未测量。

## 模型原始正式回答（最终候选）

### 候选 v2 (deep_formal_verdict; status=issues; adopted=False; rejected=objective_validation_failed)

```text
<reasoning>
TruFor 工具返回的图级异常分数为 0.1063，位于“低”档，明显减弱局部编辑嫌疑，但未达到诊断阈值（0.5），不能排除小范围或隐蔽编辑。其三个候选区域（c1、c2、c3）的响应均为“区域响应中等”，可靠性均为“中等”，未达到强候选标准（响应≥0.75 且可靠性≥0.60）。异常图显示高响应区域主要集中在手部和指甲区域，但这些区域在原图中内容自然，无明显拼接或纹理异常，且可靠性中等，不足以支持“支持编辑”或“可解释”以外的判断。PIM 未被调用，但根据规则，PIM 未同区复现不否定 TruFor 的独立证据。因此，局部编辑证据不足，无法支持 Tampered，但也不能排除局部未被检测的编辑。结合 PROBE 的高分支持整体 Fake，局部可判定为 Uncertain，因现有证据不足以明确支持或排除局部编辑，且未测量 PIM 可能补充的证据。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-ecea904392", "E-f4878592e3"], "report": "图像整体AI生成嫌疑极高（PROBE得分0.9978，位于高分档），足以支持整体为Fake。局部编辑未检测，TruFor图级异常分数低（0.1063），三个候选响应中等、可靠性中等，不足以支持局部Tampered，故局部判定为Uncertain。"}
</verdict>
```

### 候选 v3 (evidence_correction; status=issues; adopted=False; rejected=objective_validation_failed)

```text
<reasoning>
已测量的 TruFor 工具（E-f4878592e3）返回图级异常分数 0.1063（低档），三个候选区域响应中等、可靠性中等，未达到强候选标准，不足以支持局部 Tampered。结合 PROBE 的高分支持整体 Fake，局部判定为 Uncertain 是合理的，因现有证据不足以明确支持或排除局部编辑，且未测量 PIM 可能补充的证据。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-ecea904392", "E-f4878592e3"], "report": "图像整体AI生成嫌疑极高（PROBE得分0.9978，位于高分档），足以支持整体为Fake。局部编辑未检测，TruFor图级异常分数低（0.1063），三个候选响应中等、可靠性中等，不足以支持局部Tampered，故局部判定为Uncertain。"}
</verdict>
```

## 控制器反馈与模型纠正

### feedback:closing_gap_fast (conversation #3)

```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-ecea904392）：已测量（数值、方向与分档见上方证据 token）
问题状态：
- 整图真伪（whole_image_origin）
  - 状态：Measured；已测量：probe(E-ecea904392)；失败：无；可复核：无
  - probe：已测量（E-ecea904392）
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
PROBE 工具返回的全局 AI 生成概率为 0.9978，位于 [0.8, 1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体为 Fake 的结论。该工具为图像级分类器，其输出未针对本项目数据校准，但其原始分数与阈值（0.5）的相对位置明确指向 AI 生成。视觉上图像虽无明显局部编辑痕迹，但 PROBE 的高分表明其整体结构或纹理可能由生成模型合成，符合 AI 生成图像的典型特征（如过度平滑、纹理重复、边缘不自然等）。由于 PROBE 已提供足够强的全局证据支持整体 Fake，且局部编辑检测工具（trufor/pim）尚未测量，但根据规则，局部编辑检测并非整体真伪判断的必要条件；若局部编辑存在，整体仍可为 Fake。因此，可基于 PROBE 的高分直接下结论，无需再调用局部工具。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-ecea904392"], "report": "图像整体AI生成嫌疑极高（PROBE得分0.9978，位于高分档），足以支持整体为Fake。局部编辑未检测，但局部未检测不否定整体Fake结论。"}
</verdict>
```

### feedback:last_check (conversation #5)

```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
模型下一输出：
```text
<planning>
Suspected Region: none
Visual Observation: 图像整体呈现高清晰度，人物皮肤、指甲、衣物纹理自然，无明显拼接或纹理异常。背景虚化符合摄影常见手法，无压缩块或噪点。
Suspected Anomalies: 未见明显局部编辑痕迹，但 PROBE 已明确指出整图 AI 生成嫌疑极高，因此局部编辑可能性存在但未被检测。
Tool Target & Hypothesis: <call_trufor></call_trufor> —— 调用局部编辑检测工具，以验证是否存在局部内容添加、删除或替换。该工具可提供局部编辑分数、异常图和置信度图，用于判断局部是否被编辑。
</planning>
<call_trufor></call_trufor>
```

### feedback:closing_gap_fast (conversation #8)

```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-ecea904392）：已测量（数值、方向与分档见上方证据 token）
  - trufor（E-f4878592e3）：已测量（数值、方向与分档见上方证据 token）
问题状态：
- 整图真伪（whole_image_origin）
  - 状态：Measured；已测量：probe(E-ecea904392)；失败：无；可复核：无
  - probe：已测量（E-ecea904392）
- 局部编辑与定位（local_manipulation）
  - 状态：Measured；已测量：trufor(E-f4878592e3)；失败：无；可复核：pim
  - trufor：已测量（E-f4878592e3）
  - pim：尚未测量
尚可调用（尚未尝试）：pim。已尝试但失败：（无）。
当前阶段/权限：investigation；剩余预算：专家调用 4/5，模型轮次 3/6（预算未耗尽）；动作权限：可调用一个尚未测量的适用工具，或直接结案。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
目前已有有效局部测量（trufor(E-f4878592e3)）。是否结案取决于具体疑点是否仍影响局部判断；不要求把所有同类工具调用一遍；跳过另一位局部工具时说明它能补充什么、为什么可跳过；若其他局部工具失败，说明缺失测量及能否由其他工具回答。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。局部指标职责与采纳规则见系统提示的共享证据语义。]
```

### feedback:objective_validation (conversation #12)

```text
[System: 客观事实校验：你的正式裁决与已执行记录/候选事实存在冲突：
- 局部编辑实际已测量（TruFor=E-f4878592e3），但结案文本声称局部编辑尚未测量/无局部测量。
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
已测量的 TruFor 工具（E-f4878592e3）返回图级异常分数 0.1063（低档），三个候选区域响应中等、可靠性中等，未达到强候选标准，不足以支持局部 Tampered。结合 PROBE 的高分支持整体 Fake，局部判定为 Uncertain 是合理的，因现有证据不足以明确支持或排除局部编辑，且未测量 PIM 可能补充的证据。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-ecea904392", "E-f4878592e3"], "report": "图像整体AI生成嫌疑极高（PROBE得分0.9978，位于高分档），足以支持整体为Fake。局部编辑未检测，TruFor图级异常分数低（0.1063），三个候选响应中等、可靠性中等，不足以支持局部Tampered，故局部判定为Uncertain。"}
</verdict>
```

## 审计七问（本案例）

- **初始模型是否出错？** no/partial（报告“局部编辑未检测”在原语境意为未发现局部编辑证据=证据判断；推理明确TruFor已测、分数低、候选中等；raw overall Fake=truth Fake，raw local Uncertain vs truth Not tampered属模型判断）
- **控制器是否发现问题？** no（_LOCAL_MISSING_PATTERNS把“局部编辑未检测”匹配为尚未测量；但“未检测”通常指未检出而非未测量；反馈要求若证据不足写证据判断，模型却保留原report措辞）
- **问题是否值得阻止最终裁决？** no（raw overall正确；该句为歧义措辞，不是局部未测事实矛盾）
- **反馈是否准确可执行？** partial（反馈给出改写方向，但未指出应改为“未检测到局部编辑痕迹/证据不足”而非“未测量”；模型纠正只改reasoning未改report）
- **模型是否有实际修复机会？** yes（turn5 final纠正）
- **最终失败直接原因？** local_measured_claimed_unmeasured在v2/v3重复，correction_objective_validation_failed
- **是否属于冻结前必须修复工程问题？** yes（误拒/歧义；应区分未检测=no evidence judgment与未测量=no measurement）
- **建议修复/处理？** _LOCAL_MISSING_PATTERNS中排除“未检测(到)/未检出/未发现/未见”等证据判断与“局部编辑未检测”句式，或仅当明确含“未测量/未取得测量/未调用”时触发；若模型确实表达未测，反馈明确给替换措辞；保留对测量状态矛盾的强校验
- **raw/form差异与恢复性？** raw overall Fake=truth Fake；raw local Uncertain（truth Not tampered，未判对）；接受后仅恢复总体正确

原始记录：`sft_data/trufor_full_regression_14198_20261224/deep/B1/orig44_batch1/records.json`；轨迹：`sft_data/trufor_full_regression_14198_20261224/deep/B1/orig44_batch1/traces/forensic_sft_session_20261224_223739_Google_Imagen4_0a6880f892974a88a6a2d10e7.json`
