# F17-05 — A1 `columbia__canong3_kodakdcs330_sub_13__authentic`

- 模式/版本：fast / §14.197 new fast
- 真值（仅离线）：总体 `Real`，局部 `Not tampered`
- raw：`Real` / `SYSTEM_FAILURE`（总体正确=True，局部正确=N/A (fast无局部正式标签)）
- formal：`SYSTEM_FAILURE` / `SYSTEM_FAILURE`（accepted=False）
- 最终状态：`correction_evidence_reference_failed` / `correction_failed`；修复机会：yes（turn5 final纠正，但任何忠实回归该阈值的改写都会被同规则拒绝）
- 工具顺序：`['probe', 'trufor']`；calls=2；turns=5；attempts=6；retries=1；truncated=0
- 主类：**F2 控制器错误拒绝（合法TruFor分档阈值未识别）**；次要：—
- 明确误拒=True；被拒文本确证模型错误=False；协议/预算=False；需人工复核=False；可恢复性=yes_deterministic
- 版本影响：校验器V0+V1共用；V1 (§14.197) 首次在fast token/prompt暴露TruFor五档方向与0.4边界，故A1(V1)实际触发；A0(V0) fast未投递该档位语义
- 对 A1+B0 影响：A1保留必须修；B0(V0) deep也投递TruFor image_band（V0已有），同一ledger误拒风险仍在，必须纳入共用修复

## 首次/最终失败点

- 首次失败候选：`v2` (`fast_formal_verdict`) → `['misattributed_field']`
- 最终失败码：`['misattributed_field']`；objective_latest=issues；evidence_check=failed；correction_incomplete=evidence_reference_failed
- 命中/规则位置：utils/evidence_ledger.py:_numbers_in/_check_number (role & candidate field match)
- 首次命中片段：TruFor 返回的图级异常分数为 0.2197（较低，低于 0.4 的弱信号阈值）

## 逐项校验失败文本（最终候选）

1. [objective_facts/evidence_citation] `misattributed_field`: 0.4 是 trufor_expert 的 candidate_regions.c2.area_percent，不是句子所称的 score
   - finding: kind=misattributed_field value=0.4 why=0.4 是 trufor_expert 的 candidate_regions.c2.area_percent，不是句子所称的 score
   - 反馈：请只引用本会话实际投递的 evidence_id、数值、专家归属和规则阈值；修正不一致的引用并保留真实测量值。

## 模型原始正式回答（最终候选）

### 候选 v2 (fast_formal_verdict; status=issues; adopted=False; rejected=objective_validation_failed)

```text
<reasoning>
TruFor 返回的图级异常分数为 0.2197（较低，低于 0.4 的弱信号阈值），表明无强局部篡改信号。其候选区域 c1（[262, 490, 336, 581]）响应值 0.8379（高响应）但可靠性仅 0.46（中等），不足以支持局部编辑。结合原图，该区域为海报文字与设备图，无明显拼接或生成痕迹，且高响应区域与自然纹理/文字边缘重叠，可能为正常图像特征。整图 PROBE 分数极低（0.0005）支持 Real，局部无强证据，故总体仍为 Real。
</reasoning>
<verdict>
{"verdict": "Real", "report": "整图 AI 生成概率极低（0.0005），局部 TruFor 无强编辑证据，支持为真实相机拍摄。"}
</verdict>
```

### 候选 v3 (evidence_correction; status=issues; adopted=False; rejected=evidence_reference_failed)

```text
<reasoning>
probe 工具返回整图 AI 生成概率 0.0005（远低于 0.5 阈值），支持 Real。trufor 工具图级异常分数 0.2197（低于 0.4 弱信号阈值），无强局部编辑证据；其候选区域响应虽高但可靠性中等，结合原图内容无明显编辑痕迹。现有测量足以支持总体 Real。
</reasoning>
<verdict>
{"verdict": "Real", "report": "整图 AI 生成概率极低（0.0005），局部无强编辑证据，支持为真实相机拍摄。"}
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
结案前检查：先看已有测量是否足以支持总体结论；只有在剩余测量可能改变总体结论时才补测。已成立的整图 AI-generated → 总体 Fake 不因局部未测、局部未发现编辑或仍有工具可用而改变；准备判 Real 时再按提示检查局部测量。
局部未测只影响局部分项；快判只回答总体。整图 AI-generated 已成立时，总体 Fake 可直接结案；不要为了填局部字段而补测。
下一轮格式：每轮恰好一个动作。证据不足时只输出一个 <call_x>，调用一位尚未测量的可用专家；可以结案时只输出一个 <verdict>（Real/Fake），report 写一句证据依据；证据不足且没有能解决疑点的可用补测时，输出 <verdict> Uncertain，report 写一句原因。]
```
模型下一输出：
```text
<reasoning>
probe 工具返回的整图 AI 生成概率为 0.0005（远低于 0.5 的阈值），明确支持图像为 Real。图像中无任何局部编辑迹象，且无任何工具测量局部内容。根据 FAST MODE 规则，整图 origin 已足够支持总体结论，无需再调用 trufor 或 pim。
</reasoning>
<verdict>
{"verdict": "Real", "report": "整图 AI 生成概率极低（0.0005），且无局部编辑迹象，支持为真实相机拍摄。"}
</verdict>
```

### feedback:fast_real_review (conversation #5)

```text
[System: 快判 Real 复核：当前唯一有效测量是 PROBE 低分，没有有效局部测量。PROBE 低分只支持真实拍摄倾向，不能回答是否存在后续局部编辑。局部编辑可能肉眼难以察觉；画面看起来自然、找不到明显接缝，都不能单独作为排除局部编辑的依据。请判断一次局部测量是否可能改变总体结论：若可能，自主选择一位可用局部专家（`trufor`、`pim`，由你选择，只输出一个 <call_x>）；若你结合本图和已有证据仍坚持 Real，请用一句理由说明并只输出一个 <verdict> Real。若证据不足且无法补测，输出 <verdict> Uncertain 并说明原因。本轮只输出一个动作。同一会话只复核这一次。]
```
模型下一输出：
```text
<planning>
Suspected Region: none
Visual Observation: 图像整体自然，无明显局部编辑痕迹，但 PROBE 低分仅支持真实拍摄倾向，不能排除局部编辑。局部测量可能改变结论。
Tool Target & Hypothesis: <call_trufor></call_trufor> — 用于检测是否存在局部编辑；若返回高响应且高可靠性，可支持 Fake；若无高响应或低可靠性，仍支持 Real。
</planning>
<call_trufor></call_trufor>
```

### feedback:closing_gap_fast (conversation #8)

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
当前阶段/权限：investigation；剩余预算：专家调用 4/5，模型轮次 3/6（预算未耗尽）；动作权限：可调用一个尚未测量的适用工具，或直接结案。每个工具每会话只对整图测量一次：重复请求的返回值与上面已有的 token 相同，系统会跳过执行并白费一轮。
结案前检查：先看已有测量是否足以支持总体结论；只有在剩余测量可能改变总体结论时才补测。已成立的整图 AI-generated → 总体 Fake 不因局部未测、局部未发现编辑或仍有工具可用而改变；准备判 Real 时再按提示检查局部测量。
局部已有有效测量；快判只回答总体。整图 AI-generated 已成立时，总体 Fake 可直接结案；不要为了填局部字段而补测。
下一轮格式：每轮恰好一个动作。证据不足时只输出一个 <call_x>，调用一位尚未测量的可用专家；可以结案时只输出一个 <verdict>（Real/Fake），report 写一句证据依据；证据不足且没有能解决疑点的可用补测时，输出 <verdict> Uncertain，report 写一句原因。]
```

### feedback:evidence_correction (conversation #12)

```text
[System: 你的结论引用了本会话不存在的证据：misattributed_field。已执行的专家/工具：probe（E-4bcaf25774；condition_metadata.region_area_ratio=1, raw_metric=0.000505, strength=0.0005）；trufor（E-38d64de9a2；condition_metadata.region_area_ratio=1, raw_metric=0.219706, strength=0.2197；候选 c1/c2/c3 的详细统计见已投递 token 的 candidate_regions）；本会话未执行的专家/工具：pim。“TruFor 返回的图级异常分数为 0.2197（较低，低于 0.4 的弱信号阈值）…”（0.4 是 trufor_expert 的 candidate_regions.c2.area_percent，不是句子所称的 score）。请只使用上面“已执行”的专家返回过的数值重写结论；如果这些测量不足以判定，就如实说明还缺什么测量，不要为任何未执行的专家编造结果、也不要引用任何 token 里没有的数值，不要自行编造不存在的强档规则或阈值。本轮只接受结案：必须输出可解析的 <verdict>，不要再发起任何工具调用；无法结案时输出 Uncertain 并说明原因。]
```

### feedback:final_format_contract (conversation #13)

```text
[System: 结案输出格式：本轮只重写裁决，请输出简短的 <reasoning> 和完整的 <verdict>；如果直接返回结构完整、可解析的裸 <verdict> 也可以接受。不要输出 <call_*>，不要调用任何专家。]
```
模型下一输出：
```text
<reasoning>
probe 工具返回整图 AI 生成概率 0.0005（远低于 0.5 阈值），支持 Real。trufor 工具图级异常分数 0.2197（低于 0.4 弱信号阈值），无强局部编辑证据；其候选区域响应虽高但可靠性中等，结合原图内容无明显编辑痕迹。现有测量足以支持总体 Real。
</reasoning>
<verdict>
{"verdict": "Real", "report": "整图 AI 生成概率极低（0.0005），局部无强编辑证据，支持为真实相机拍摄。"}
</verdict>
```

## 审计七问（本案例）

- **初始模型是否出错？** no（“图级异常分数0.2197（低于0.4的弱信号阈值）”与TruFor五档边界[0.2,0.4)完全一致）
- **控制器是否发现问题？** no（0.4是TruFor图级分数档位边界，也是句子明确称为“弱信号阈值”的规则阈值；Ledger仅在PROBE上下文允许0.2/0.4/0.6/0.8，且“弱信号阈值”未被_THRESHOLD_PHRASE_AFTER_RE识别，后落到字段匹配，误判为c2.area_percent=0.4）
- **问题是否值得阻止最终裁决？** no（合法阈值引用；raw Real=truth Real）
- **反馈是否准确可执行？** no（反馈错误称0.4是candidate_regions.c2.area_percent而不是score；模型按反馈改写仍保留0.4弱信号阈值，又被同一规则拒绝）
- **模型是否有实际修复机会？** yes（turn5 final纠正，但任何忠实回归该阈值的改写都会被同规则拒绝）
- **最终失败直接原因？** misattributed_field(0.4→c2.area_percent)在v2与v3重复，correction_evidence_reference_failed
- **是否属于冻结前必须修复工程问题？** yes（明确校验误拒；V1 fast已投递TruFor图级五档边界，必须允许合法档位阈值）
- **建议修复/处理？** 将TruFor图级分数五档边界(0.2/0.4/0.6/0.8)纳入legal rule thresholds（限定score/image-level上下文），补充“弱信号阈值/档位阈值/区间边界”阈值短语模式；纠正后二次校验必须复用同一修复，增加0.4 band edge回归测试
- **raw/form差异与恢复性？** raw Real=truth Real（总体判对）

原始记录：`sft_data/trufor_full_regression_14198_20261224/fast/A1/orig44_batch1/records.json`；轨迹：`sft_data/trufor_full_regression_14198_20261224/fast/A1/orig44_batch1/traces/forensic_sft_session_20261224_222048_canong3_05_sub_03__authentic.json`
