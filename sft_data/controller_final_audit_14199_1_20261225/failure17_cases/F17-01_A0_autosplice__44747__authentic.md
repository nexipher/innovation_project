# F17-01 — A0 `autosplice__44747__authentic`

- 模式/版本：fast / §14.196 baseline fast
- 真值（仅离线）：总体 `Real`，局部 `Not tampered`
- raw：`Uncertain` / `SYSTEM_FAILURE`（总体正确=False，局部正确=N/A (fast无局部正式标签)）
- formal：`SYSTEM_FAILURE` / `SYSTEM_FAILURE`（accepted=False）
- 最终状态：`correction_evidence_reference_failed` / `correction_failed`；修复机会：yes（turn3 final-only可用；模型未删除0.7，反而新增括号说明与阈值清单）
- 工具顺序：`['probe']`；calls=1；turns=3；attempts=5；retries=2；truncated=0
- 主类：**F5 初始模型错误 + 纠正提示/规则使纠正更难**；次要：F1
- 明确误拒=False；被拒文本确证模型错误=True；协议/预算=True；需人工复核=False；可恢复性=no_raw_wrong
- 版本影响：V0+V1共用EvidenceLedger/纠正反馈路径；A0(V0)实际触发，V1提示未改该阈值逻辑
- 对 A1+B0 影响：以B0为深判时，同一ledger/纠正缺陷仍在（若A1快判保留也受影响）

## 首次/最终失败点

- 首次失败候选：`v1` (`fast_formal_verdict`) → `['unsupported_rule_threshold']`
- 最终失败码：`['unsupported_rule_threshold', 'fabricated_value', 'fabricated_value', 'fabricated_value', 'fabricated_value', 'fabricated_value']`；objective_latest=issues；evidence_check=failed；correction_incomplete=evidence_reference_failed
- 命中/规则位置：utils/evidence_ledger.py:_check_number (return fabricated_value); utils/evidence_ledger.py:_generic_measurement_findings; utils/evidence_ledger.py:_rule_threshold_findings; utils/evidence_ledger.py:_rule_threshold_reference/_threshold_word_before/_allowed_rule_thresholds_scoped
- 首次命中片段：但未达到“足够强”的标准（如 >0.7）

## 逐项校验失败文本（最终候选）

1. [objective_facts/evidence_citation] `unsupported_rule_threshold`: 0.7 被写成强档/阈值规则，但当前专家/指针对应的规则阈值不包含该值（可用规则阈值：0.2, 0.4, 0.5, 0.6, 0.75, 0.8, 0.9）；不能把证据中的百分比或其他字段数值当作规则阈值
   - finding: kind=unsupported_rule_threshold value=0.7 why=0.7 被写成强档/阈值规则，但当前专家/指针对应的规则阈值不包含该值（可用规则阈值：0.2, 0.4, 0.5, 0.6, 0.75, 0.8, 0.9）；不能把证据中的百分比或其他字段数值当作规则阈值
   - 反馈：请只引用本会话实际投递的 evidence_id、数值、专家归属和规则阈值；修正不一致的引用并保留真实测量值。
2. [objective_facts/evidence_citation] `fabricated_value`: 句子给出的数值在本会话的任何 token 中都不存在
   - finding: kind=fabricated_value value=0.4 why=句子给出的数值在本会话的任何 token 中都不存在
   - 反馈：请只引用本会话实际投递的 evidence_id、数值、专家归属和规则阈值；修正不一致的引用并保留真实测量值。
3. [objective_facts/evidence_citation] `fabricated_value`: 句子给出的数值在本会话的任何 token 中都不存在
   - finding: kind=fabricated_value value=0.6 why=句子给出的数值在本会话的任何 token 中都不存在
   - 反馈：请只引用本会话实际投递的 evidence_id、数值、专家归属和规则阈值；修正不一致的引用并保留真实测量值。
4. [objective_facts/evidence_citation] `fabricated_value`: 句子给出的数值在本会话的任何 token 中都不存在
   - finding: kind=fabricated_value value=0.75 why=句子给出的数值在本会话的任何 token 中都不存在
   - 反馈：请只引用本会话实际投递的 evidence_id、数值、专家归属和规则阈值；修正不一致的引用并保留真实测量值。
5. [objective_facts/evidence_citation] `fabricated_value`: 句子给出的数值在本会话的任何 token 中都不存在
   - finding: kind=fabricated_value value=0.8 why=句子给出的数值在本会话的任何 token 中都不存在
   - 反馈：请只引用本会话实际投递的 evidence_id、数值、专家归属和规则阈值；修正不一致的引用并保留真实测量值。
6. [objective_facts/evidence_citation] `fabricated_value`: 句子给出的数值在本会话的任何 token 中都不存在
   - finding: kind=fabricated_value value=0.9 why=句子给出的数值在本会话的任何 token 中都不存在
   - 反馈：请只引用本会话实际投递的 evidence_id、数值、专家归属和规则阈值；修正不一致的引用并保留真实测量值。

## 模型原始正式回答（最终候选）

### 候选 v1 (fast_formal_verdict; status=issues; adopted=False; rejected=objective_validation_failed)

```text
<reasoning>
probe 工具返回的 aigi_discriminator_score 为 0.5214，方向为“AI-generated”，略高于阈值 0.5，表明模型倾向于判定为 AI 生成。但该分数是未经校准的原始预测概率，且其性能基于历史验证数据，不能直接作为校准后的置信度。图像中无明显局部编辑迹象，但 probe 未测量局部内容，无法排除局部篡改。整图 AI 生成倾向虽存在，但未达到“足够强”的标准（如 >0.7），且无局部编辑证据支持，不足以直接判定为 Fake。当前证据不足以支持明确结论，需进一步测量局部编辑情况以排除或确认 AI 生成或局部篡改。
</reasoning>
<verdict>
{"verdict": "Uncertain", "report": "整图AI生成倾向略高于阈值但未达强证据，且局部编辑未测，无法排除真实拍摄或局部篡改。"}
</verdict>
```

### 候选 v2 (evidence_correction; status=issues; adopted=False; rejected=evidence_reference_failed)

```text
<reasoning>
probe 工具返回的 aigi_discriminator_score 为 0.5214，方向为“AI-generated”，略高于阈值 0.5，表明模型倾向于判定为 AI 生成。但该分数是未经校准的原始预测概率，且其性能基于历史验证数据，不能直接作为校准后的置信度。图像中无明显局部编辑迹象，但 probe 未测量局部内容，无法排除局部篡改。整图 AI 生成倾向虽存在，但未达到“足够强”的标准（如 >0.7）——此“0.7”为规则阈值，但当前专家返回的规则阈值不包含该值（可用规则阈值：0.2, 0.4, 0.5, 0.6, 0.75, 0.8, 0.9），因此不能引用该数值。当前证据不足以支持明确结论，需进一步测量局部编辑情况以排除或确认 AI 生成或局部篡改。
</reasoning>
<verdict>
{"verdict": "Uncertain", "report": "整图AI生成倾向略高于阈值但未达强证据，且局部编辑未测，无法排除真实拍摄或局部篡改。"}
</verdict>
```

## 控制器反馈与模型纠正

### feedback:closing_gap_fast (conversation #3)

```text
[System: 本会话状态 —— 已执行的专家/工具：
  - probe（E-0e124d9159）：aigi_discriminator_score=0.521387（该值的方向：AI-generated）
问题状态：
- 整图真伪（whole_image_origin）
  - 状态：Measured；已测量：probe(E-0e124d9159)；失败：无；可复核：无
  - probe：已测量（E-0e124d9159）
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
probe 工具返回的 aigi_discriminator_score 为 0.5214，方向为“AI-generated”，略高于阈值 0.5，表明模型倾向于判定为 AI 生成。但该分数是未经校准的原始预测概率，且其性能基于历史验证数据，不能直接作为校准后的置信度。图像中无明显局部编辑迹象，但 probe 未测量局部内容，无法排除局部篡改。整图 AI 生成倾向虽存在，但未达到“足够强”的标准（如 >0.7），且无局部编辑证据支持，不足以直接判定为 Fake。当前证据不足以支持明确结论，需进一步测量局部编辑情况以排除或确认 AI 生成或局部篡改。
</reasoning>
<verdict>
{"verdict": "Uncertain", "report": "整图AI生成倾向略高于阈值但未达强证据，且局部编辑未测，无法排除真实拍摄或局部篡改。"}
</verdict>
```

### feedback:evidence_correction (conversation #5)

```text
[System: 你的结论引用了本会话不存在的证据：unsupported_rule_threshold。已执行的专家/工具：probe（E-0e124d9159；condition_metadata.region_area_ratio=1, raw_metric=0.521387, strength=0.5214）；本会话未执行的专家/工具：pim, trufor。“但未达到“足够强”的标准（如 >0.7）…”（0.7 被写成强档/阈值规则，但当前专家/指针对应的规则阈值不包含该值（可用规则阈值：0.2, 0.4, 0.5, 0.6, 0.75, 0.8, 0.9）；不能把证据中的百分比或其他字段数值当作规则阈值）。请只使用上面“已执行”的专家返回过的数值重写结论；如果这些测量不足以判定，就如实说明还缺什么测量，不要为任何未执行的专家编造结果、也不要引用任何 token 里没有的数值，不要自行编造不存在的强档规则或阈值。本轮只接受结案：必须输出可解析的 <verdict>，不要再发起任何工具调用；无法结案时输出 Uncertain 并说明原因。]
```

### feedback:final_format_contract (conversation #6)

```text
[System: 结案输出格式：本轮只重写裁决，请输出简短的 <reasoning> 和完整的 <verdict>；如果直接返回结构完整、可解析的裸 <verdict> 也可以接受。不要输出 <call_*>，不要调用任何专家。]
```
模型下一输出：
```text
<reasoning>
probe 工具返回的 aigi_discriminator_score 为 0.5214，方向为“AI-generated”，略高于阈值 0.5，表明模型倾向于判定为 AI 生成。但该分数是未经校准的原始预测概率，且其性能基于历史验证数据，不能直接作为校准后的置信度。图像中无明显局部编辑迹象，但 probe 未测量局部内容，无法排除局部篡改。整图 AI 生成倾向虽存在，但未达到“足够强”的标准（如 >0.7）——此“0.7”为规则阈值，但当前专家返回的规则阈值不包含该值（可用规则阈值：0.2, 0.4, 0.5, 0.6, 0.75, 0.8, 0.9），因此不能引用该数值。当前证据不足以支持明确结论，需进一步测量局部编辑情况以排除或确认 AI 生成或局部篡改。
</reasoning>
<verdict>
{"verdict": "Uncertain", "report": "整图AI生成倾向略高于阈值但未达强证据，且局部编辑未测，无法排除真实拍摄或局部篡改。"}
</verdict>
```

## 审计七问（本案例）

- **初始模型是否出错？** yes（把不存在规则阈值>0.7写成“足够强”标准；raw=Uncertain，truth=Real）
- **控制器是否发现问题？** yes（0.7确实不是交付规则阈值）
- **问题是否值得阻止最终裁决？** yes（禁止编造规则阈值）
- **反馈是否准确可执行？** partial（反馈正确指出0.7非规则阈值，但列出“可用规则阈值：0.2..0.9”后模型把清单写进推理，被同校验器判为5个fabricated_value，形成反馈诱导陷阱）
- **模型是否有实际修复机会？** yes（turn3 final-only可用；模型未删除0.7，反而新增括号说明与阈值清单）
- **最终失败直接原因？** 纠正输出仍保留unsupported_rule_threshold 0.7，并引入0.4/0.6/0.75/0.8/0.9 fabricated_value；correction_evidence_reference_failed
- **是否属于冻结前必须修复工程问题？** yes（反馈与校验规则冲突：反馈列出的合法阈值被下一轮当作未在token中出现的虚构数值）
- **建议修复/处理？** 数值校验应区分“模型自述测量值”与“规则阈值引用/反馈所列合法阈值”；纠正反馈不要以可被下一轮判 fabricated 的裸数字清单投递，或校验器应允许合法规则阈值引用
- **raw/form差异与恢复性？** raw Uncertain vs truth Real，即使接受也判错

原始记录：`sft_data/trufor_full_regression_14198_20261224/fast/A0/orig44_batch1/records.json`；轨迹：`sft_data/trufor_full_regression_14198_20261224/fast/A0/orig44_batch1/traces/forensic_sft_session_20261224_220112_44747.json`
