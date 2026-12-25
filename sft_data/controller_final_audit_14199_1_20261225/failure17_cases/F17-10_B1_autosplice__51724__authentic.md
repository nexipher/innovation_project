# F17-10 — B1 `autosplice__51724__authentic`

- 模式/版本：deep / §14.197 new deep
- 真值（仅离线）：总体 `Real`，局部 `Not tampered`
- raw：`Fake` / `Tampered`（总体正确=False，局部正确=False）
- formal：`SYSTEM_FAILURE` / `SYSTEM_FAILURE`（accepted=False）
- 最终状态：`correction_evidence_reference_failed` / `correction_failed`；修复机会：yes（turn5 final纠正）
- 工具顺序：`['trufor', 'pim']`；calls=2；turns=5；attempts=5；retries=0；truncated=0
- 主类：**F2 控制器错误拒绝（同区可靠性字段/否定PIM句误判同区联合支持）**；次要：F1
- 明确误拒=True；被拒文本确证模型错误=False；协议/预算=False；需人工复核=False；可恢复性=no_raw_wrong
- 版本影响：same_region逻辑V0+V1共用；B1(V1)因提示/证据与PIM调用实际触发；B0(V0)51724输出含未调用PIM负向句却未被同区校验拦截（BA-1），说明逻辑覆盖仍不对称
- 对 A1+B0 影响：共用逻辑必须修复；B0当前未失败不等于语义正确

## 首次/最终失败点

- 首次失败候选：`v2` (`deep_formal_verdict`) → `['region_citation']`
- 最终失败码：`['region_citation']`；objective_latest=issues；evidence_check=failed；correction_incomplete=evidence_reference_failed
- 命中/规则位置：state_machine/controller.py:2021-2094 _candidate_scoped_windows; state_machine/controller.py:2097-2114 _same_region_claim_text; state_machine/controller.py:2208-2323 _same_region_citation_findings
- 首次命中片段：{"verdict": "Fake"，"local_manipulation": "Tampered"，"suspicious_regions": [{"bbox": [141, 327, 547, 620], "reason": "镜片反射内容与真实环境不匹配，TruFor 检测到中等强度异常响应（mean_response=0.71523），同区可靠性为中等（reliability=0.47549），虽未达强档（strong_candidate=false），但结合视觉观察（反射图像与真实环境不匹配）支持局部编辑。PIM 未在该区域提供佐证但不能否定 TruFor 的独立证据。", "ev

## 逐项校验失败文本（最终候选）

1. [objective_facts/region_spatial] `region_citation`: c1 [141, 327, 547, 620] 只有 TruFor 来源（E-ed6eec74f0）；当前候选证据未确认 c1 与 PIM 热区有足够的热区重叠（overlap 为空/0，且无允许的实际掩码同区重合/包含支持）。两位都已调用或 PIM 在请求框内有响应，不能代替实际同区/包含支持。
   - finding: kind=same_region_citation value=None why=c1 [141, 327, 547, 620] 只有 TruFor 来源（E-ed6eec74f0）；当前候选证据未确认 c1 与 PIM 热区有足够的热区重叠（overlap 为空/0，且无允许的实际掩码同区重合/包含支持）。两位都已调用或 PIM 在请求框内有响应，不能代替实际同区/包含支持。
   - 反馈：请按实际候选 bbox、专家归属和空间关系修正区域文字引用；不同区域结果不能写成同区支持。

## 模型原始正式回答（最终候选）

### 候选 v2 (deep_formal_verdict; status=issues; adopted=False; rejected=objective_validation_failed)

```text
<reasoning>
TruFor 在镜片反射区域（候选 c1，bbox [141, 327, 547, 620]）检测到中等强度的异常响应（mean_response=0.71523），且同区可靠性为中等（reliability=0.47549），其 strong_candidate 为 false（未达强档要求：区域响应<0.75 且同区可靠性<0.60）。PIM 在该区域未检测到高响应（peak_response=0.32549，high_response_pixels_global=0），但 PIM 无图级分数和可靠性图，其结果不能否定 TruFor 的独立证据。视觉上，镜片反射内容（卡通图像）与真实环境（人脸、背景）存在明显不匹配，符合局部编辑的特征。尽管该候选未达强档，但其响应强度、中等可靠性以及视觉观察共同支持局部编辑。因此，采纳该候选作为局部 Tampered 的依据。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [141, 327, 547, 620], "reason": "镜片反射内容与真实环境不匹配，TruFor 检测到中等强度异常响应（mean_response=0.71523），同区可靠性为中等（reliability=0.47549），虽未达强档（strong_candidate=false），但结合视觉观察（反射图像与真实环境不匹配）支持局部编辑。PIM 未在该区域提供佐证但不能否定 TruFor 的独立证据。", "evidence": ["E-ed6eec74f0"]}], "certainty": "High", "primary_evidence": ["trufor"], "report": "图像中镜片反射内容与真实环境不匹配，局部取证检测在该区域呈现中等强度异常响应，结合视觉观察支持存在局部编辑。"}
</verdict>
```

### 候选 v3 (evidence_correction; status=issues; adopted=False; rejected=evidence_reference_failed)

```text
<reasoning>
TruFor 在镜片反射区域（候选 c1，bbox [141, 327, 547, 620]）检测到中等强度的异常响应（mean_response=0.71523），同区可靠性为中等（reliability=0.47549），虽未达强档（strong_candidate=false），但结合视觉观察（反射图像与真实环境不匹配）支持局部编辑。PIM 在该区域未检测到高响应（peak_response=0.32549，high_response_pixels_global=0），但 PIM 无图级分数和可靠性图，其结果不能否定 TruFor 的独立证据。因此，采纳 TruFor 的证据作为局部 Tampered 的依据。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [141, 327, 547, 620], "reason": "镜片反射内容与真实环境不匹配，TruFor 检测到中等强度异常响应（mean_response=0.71523），同区可靠性为中等（reliability=0.47549），虽未达强档（strong_candidate=false），但结合视觉观察（反射图像与真实环境不匹配）支持局部编辑。PIM 未在该区域提供佐证但不能否定 TruFor 的独立证据。", "evidence": ["E-ed6eec74f0"]}], "certainty": "High", "primary_evidence": ["trufor"], "report": "图像中镜片反射内容与真实环境不匹配，局部取证检测在该区域呈现中等强度异常响应，结合视觉观察支持存在局部编辑。"}
</verdict>
```

## 控制器反馈与模型纠正

### feedback:closing_gap_fast (conversation #3)

```text
[System: 本会话状态 —— 已执行的专家/工具：
  - trufor（E-ed6eec74f0）：已测量（数值、方向与分档见上方证据 token）
问题状态：
- 整图真伪（whole_image_origin）
  - 状态：Unmeasured；已测量：无；失败：无；可调用：probe
  - probe：尚未测量
- 局部编辑与定位（local_manipulation）
  - 状态：Measured；已测量：trufor(E-ed6eec74f0)；失败：无；可复核：pim
  - trufor：已测量（E-ed6eec74f0）
  - pim：尚未测量
尚可调用（尚未尝试）：probe、pim。已尝试但失败：（无）。
当前阶段/权限：investigation；剩余预算：专家调用 5/5，模型轮次 5/6（预算未耗尽）；动作权限：可调用一个尚未测量的适用工具，或直接结案。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
目前已有有效局部测量（trufor(E-ed6eec74f0)）。是否结案取决于具体疑点是否仍影响局部判断；不要求把所有同类工具调用一遍；跳过另一位局部工具时说明它能补充什么、为什么可跳过；若其他局部工具失败，说明缺失测量及能否由其他工具回答。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。局部指标职责与采纳规则见系统提示的共享证据语义。]
```

### feedback:closing_gap_fast (conversation #8)

```text
[System: 本会话状态 —— 已执行的专家/工具：
  - trufor（E-ed6eec74f0）：已测量（数值、方向与分档见上方证据 token）
  - pim（E-b97166161a）：已测量（数值、方向与分档见上方证据 token）
问题状态：
- 整图真伪（whole_image_origin）
  - 状态：Unmeasured；已测量：无；失败：无；可调用：probe
  - probe：尚未测量
- 局部编辑与定位（local_manipulation）
  - 状态：Measured；已测量：trufor(E-ed6eec74f0)、pim(E-b97166161a)；失败：无；可复核：无
  - trufor：已测量（E-ed6eec74f0）
  - pim：已测量（E-b97166161a）
尚可调用（尚未尝试）：probe。已尝试但失败：（无）。
当前阶段/权限：investigation；剩余预算：专家调用 4/5，模型轮次 4/6（预算未耗尽）；动作权限：可调用一个尚未测量的适用工具，或直接结案。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看哪些问题已有有效测量、哪些仍未解决；若未解决的问题可由尚未尝试的工具回答，且预算允许，先补测；若只用一个工具结案，说明为什么第二个测量不会实质改变结论；若无法继续调查，说明是工具失败、无适用工具还是预算限制。
目前已有有效局部测量（trufor(E-ed6eec74f0)、pim(E-b97166161a)）。是否结案取决于具体疑点是否仍影响局部判断；不要求把所有同类工具调用一遍；跳过另一位局部工具时说明它能补充什么、为什么可跳过；若其他局部工具失败，说明缺失测量及能否由其他工具回答。局部输出只能是 Tampered、Not tampered 或 Uncertain；局部 Tampered 时总体 verdict 必须是 Fake。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake；低档只减弱生成嫌疑，不单独建立 Real，也不排除局部编辑。它不等同于“整图由 AI 生成”，也不产生单独的整图生成分项。局部指标职责与采纳规则见系统提示的共享证据语义。]
```

### feedback:last_check (conversation #11)

```text
[System: LAST CHECK（深判局部结案复核）：局部 Tampered 所引用候选的预计算 strong_candidate 均为 false。strong_candidate 只是证据强度标记，不是标签，也不是必要条件：TruFor 强档要求自有区域响应≥0.75 且同区可靠性≥0.60；PIM 强响应要求自有区域响应≥0.90（PIM 无可靠性图，高响应不等同于高可靠性）。高响应+中低可靠性仍可能是有效证据，不得仅因未达强档或可靠性<0.60 自动否定。若保留 Tampered，请逐项引用候选的响应、可靠性、strong_candidate 与 strength_basis，并说明原图内容、空间分布、同区或其他专家响应等有效依据；若结合这些证据仍不足，再改为 Uncertain 或 Not tampered。没有找到自然结构解释本身不能把弱证据升级为强证据。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id，并说明 strong_candidate/strength_basis 与支持 Tampered 的其他有效证据；不采纳则说明原图中与其位置形状吻合的具体结构，或改为 Uncertain（证据不足/疑点未解）或 Not tampered（已排除）。不得把已测工具写成未调用。最终结论仍由你决定。]
```
模型下一输出：
```text
<reasoning>
TruFor 在镜片反射区域（候选 c1，bbox [141, 327, 547, 620]）检测到中等强度的异常响应（mean_response=0.71523），且同区可靠性为中等（reliability=0.47549），其 strong_candidate 为 false（未达强档要求：区域响应<0.75 且同区可靠性<0.60）。PIM 在该区域未检测到高响应（peak_response=0.32549，high_response_pixels_global=0），但 PIM 无图级分数和可靠性图，其结果不能否定 TruFor 的独立证据。视觉上，镜片反射内容（卡通图像）与真实环境（人脸、背景）存在明显不匹配，符合局部编辑的特征。尽管该候选未达强档，但其响应强度、中等可靠性以及视觉观察共同支持局部编辑。因此，采纳该候选作为局部 Tampered 的依据。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [141, 327, 547, 620], "reason": "镜片反射内容与真实环境不匹配，TruFor 检测到中等强度异常响应（mean_response=0.71523），同区可靠性为中等（reliability=0.47549），虽未达强档（strong_candidate=false），但结合视觉观察（反射图像与真实环境不匹配）支持局部编辑。PIM 未在该区域提供佐证但不能否定 TruFor 的独立证据。", "evidence": ["E-ed6eec74f0"]}], "certainty": "High", "primary_evidence": ["trufor"], "report": "图像中镜片反射内容与真实环境不匹配，局部取证检测在该区域呈现中等强度异常响应，结合视觉观察支持存在局部编辑。"}
</verdict>
```

### feedback:same_region_correction (conversation #13)

```text
[System: 同区证据引用核对：你的结论把两位局部专家写成同一区域的一致支持，但候选证据不支持这个引用。
- c1 [141, 327, 547, 620] 只有 TruFor 来源（E-ed6eec74f0）；当前候选证据未确认 c1 与 PIM 热区有足够的热区重叠（overlap 为空/0，且无允许的实际掩码同区重合/包含支持）。两位都已调用或 PIM 在请求框内有响应，不能代替实际同区/包含支持。
请分别说明 TruFor 和 PIM 各自在哪一区域测到了什么；只有实际热区交集才能写成同区一致支持。单专家证据仍可独立支持结案，不要把另一位专家的不同热区借给该候选。请输出简短的 <reasoning> 和完整的 <verdict>；也接受结构完整、可解析的裸 <verdict>。不要再调用专家；最终标签由你决定。]
```

### feedback:final_format_contract (conversation #14)

```text
[System: 结案输出格式：本轮只重写裁决，请输出简短的 <reasoning> 和完整的 <verdict>；如果直接返回结构完整、可解析的裸 <verdict> 也可以接受。不要输出 <call_*>，不要调用任何专家。]
```
模型下一输出：
```text
<reasoning>
TruFor 在镜片反射区域（候选 c1，bbox [141, 327, 547, 620]）检测到中等强度的异常响应（mean_response=0.71523），同区可靠性为中等（reliability=0.47549），虽未达强档（strong_candidate=false），但结合视觉观察（反射图像与真实环境不匹配）支持局部编辑。PIM 在该区域未检测到高响应（peak_response=0.32549，high_response_pixels_global=0），但 PIM 无图级分数和可靠性图，其结果不能否定 TruFor 的独立证据。因此，采纳 TruFor 的证据作为局部 Tampered 的依据。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [141, 327, 547, 620], "reason": "镜片反射内容与真实环境不匹配，TruFor 检测到中等强度异常响应（mean_response=0.71523），同区可靠性为中等（reliability=0.47549），虽未达强档（strong_candidate=false），但结合视觉观察（反射图像与真实环境不匹配）支持局部编辑。PIM 未在该区域提供佐证但不能否定 TruFor 的独立证据。", "evidence": ["E-ed6eec74f0"]}], "certainty": "High", "primary_evidence": ["trufor"], "report": "图像中镜片反射内容与真实环境不匹配，局部取证检测在该区域呈现中等强度异常响应，结合视觉观察支持存在局部编辑。"}
</verdict>
```

## 审计七问（本案例）

- **初始模型是否出错？** yes raw label Fake/Tampered vs truth Real/Not tampered（弱证据/自然解释过度采纳）；但被拒的same_region_citation句并非同区联合支持声明
- **控制器是否发现问题？** no（句子含“同区可靠性”是TruFor单专家指标名；“PIM未在该区域提供佐证但不能否定TruFor独立证据”是否定/无同区支持声明；_NEGATED_SAME_REGION未覆盖“未...提供佐证/不能否定”，_SAME_REGION_CLAIM匹配“同区”，窗口含TruFor+PIM+支持局部编辑，误判为两位同区共同支持）
- **问题是否值得阻止最终裁决？** no（该same_region校验是误报；但模型raw conclusion本身是错的，应由模型校准/另案评估，不应靠校验器误拦）
- **反馈是否准确可执行？** no（反馈要求分别说明各自区域，但模型已明确说PIM未提供佐证；纠正复述仍被同一缺陷拒绝）
- **模型是否有实际修复机会？** yes（turn5 final纠正）
- **最终失败直接原因？** region_citation/same_region_citation误报在v2/v3重复，correction_evidence_reference_failed
- **是否属于冻结前必须修复工程问题？** yes（ENG-01/BD-1明确同区引用误判，B1 1例；V0/B0也存在类似未测PIM负向声明但未触发同区校验）
- **建议修复/处理？** _same_region_claim_text需排除：①“同区可靠性/同区可靠性分位”作为TruFor字段名；②明确否定/缺少PIM同区佐证（含“未提供佐证/未复现/不能否定/无同区支持”）；仅在肯定性‘两位专家同区共同支持/重叠支持’时触发；增加51724与B0类似句回归测试
- **raw/form差异与恢复性？** raw Fake/Tampered vs truth Real/Not tampered，接受也判错

原始记录：`sft_data/trufor_evidence_adoption_14197_20261224/deep/B1/records.json`；轨迹：`sft_data/trufor_evidence_adoption_14197_20261224/deep/B1/traces/forensic_sft_session_20261224_204035_51724.json`
