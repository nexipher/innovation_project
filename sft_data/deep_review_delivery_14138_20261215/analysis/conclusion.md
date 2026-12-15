# §14.138 结论、剩余问题与合入建议

运行提交：`986a6c3d`（2026-12-15）；配置：Qwen3-VL-8B-Instruct Base（revision `0c351dd0`，无 LoRA）、BF16、greedy、non-thinking、`max_new_tokens=2048`、FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=true、PROBE/TruFor/PIM、匿名证据路径、原 60 JPEG-q95、同一 baseline60 专家缓存。deep prompt 44,752 chars / sha16 `bfe6923235173c17`；fast prompt 未改（sha16 `7d4bfa117fab7a84`）。

## 1. 五项修改实现摘要

1. **候选强度预计算与投递**：`state_machine/candidate_policy.py` 统一阈值与依据（TruFor 自有区域响应≥0.75 且同区可靠性≥0.60；PIM 自有响应≥0.90；双专家分别判定）；`evidence_tokenizer.local_candidate_pack` 对每个候选及 `per_source` 投递 `source`、`response_band`、`strong_candidate`、`strength_basis`，保留原 `candidate_id/bbox_normalized_1000/sources/mean_response/reliability/area_fraction/per_source/overlap`；`controller._candidate_is_strong` 委托同一实现，审计增加 `strength_basis/per_source_strength/strong_candidate_per_source`。强标记只表示证据强度，不直接决定标签。
2. **统一 PIM 独立证据语义**：`mllm/message_builder.py`（`DEEP_PIM_GUIDANCE`、`DEEP_CANDIDATE_DECISION_GUIDANCE`、`DEEP_CANDIDATE_DECISION_RULE`）、`candidate_policy` 中英文、`controller` local_closing/反馈/投递说明、`evidence_tokenizer` 能力说明统一为：TruFor 强响应+高同区可靠性无具体反证可独立支持 Tampered；TruFor 高响应但可靠性中低需结合原图/位置/结构/其他专家；PIM 独立强响应是重要局部异常证据，但无可靠性图、高响应≠高可靠性，结合区域/空间分布/其他可见证据可独立支持 Tampered；同区 TruFor+PIM 可互相印证；PIM 未在原复核区域复现异常只说明缺少第二位专家同区支持，不能否定 TruFor 独立证据；不同区域分别评价不得写成同区互证；无自然结构解释不能把弱证据升级为强证据；保留 TruFor/PIM 均可首调与单专家独立支持，不要求双专家确认。删除旧“PIM-only 无可靠性→Uncertain”和旧 `reliability>=0.7` 阈值文案。
3. **local_closing 会话级限制移除**：删除 `local_closing_check_sent` 初始化/判断/赋值；改由 `_last_check_issue_key` 按证据状态去重，并按**单个实质问题**分别去重（首轮合并反馈只修好措辞时不会在相同证据状态重复剩余问题）；`_last_check_evidence_key` 忽略失败 token，重复/失败/纯文本重写不产生新证据状态，新增有效专家证据后可重新检查；保持 §14.136 统一动作权限与合并反馈，不增轮次/专家预算、不静默改标签、不强制调用专家；最终标签一致性校验保持独立。
4. **PIM 请求区域响应投递**：`controller._pim_region_check` 在候选构建/合并后对 deep PIM 生成 `pim_region_check/1` token 字段：有请求框时记录实际请求 bbox、匹配候选 ID、`mean_response`、`peak_response`、`high_response_fraction`、`high_response_pixels`、`same_region_support` 及依据（优先匹配合并候选）；无请求框时不虚构请求区域，改为列出既有 TruFor 候选区域（`prior_candidate_regions`，来源标记 `prior_trufor_candidate`）；另列 `independent_candidates`/详情与 `actual_high_response`；数值复用真实 PIM 热图（`PIMExpert.region_summary`），不改专家推理/原图/候选排序/裁剪；投递模型可见候选笔记并纳入 ledger 可引用字段。
5. **数值引用校验修复**：`utils/evidence_ledger.py` 剥离合法分数区间（如 `[0.6,0.8)`、`0.6–0.8`）避免误报 `fabricated_value`；识别规则阈值上下文，合法阈值（PROBE 档位边界 0.2/0.4/0.6/0.8；局部 0.5/0.6/0.75/0.9）不误报，模型自创阈值（如 `>0.3`）即使证据中恰好有 0.3% 也报 `unsupported_rule_threshold`；区分专家/候选/字段角色与绑定，全局 raw metric 不绑定邻近候选，候选/字段错配报 `misattributed_value/misattributed_field`；科学计数法（如 `6.3e-05`）作为单个数值解析；保留浮点舍入容差、百分比/面积比例/bbox/尺寸/调用标签处理；PIM 请求区域数值纳入 ledger，派生候选 `area_percent`；仅 defect 触发一次纠正，不自动改标签，不把所有失败统一升级为阻断。

**回归测试**：`tests/test_deep_review_delivery_14138.py` 14 项（含首轮完整 60 图后补充的科学计数法、明确否定同区表述、local_closing 合并问题部分修复后去重回归）；全量 `pytest -q` **1904 passed, 6 skipped, 2 warnings in 95.87s**（最终提交前）。新增 `scripts/run_deep_review_14138.py`、`scripts/analyze_14_138.py`、`scripts/analyze_valid12_14138.py`、`scripts/render_14_138_reports.py`。

## 2. 12 样本专项验证（A=§14.130 / B=§14.136 / C=§14.138）

| 指标 | A | B | C |
|---|---:|---:|---:|
| 总体判对 | 9 | 8 | **10** |
| 总体弃权 | 1 | 1 | 1 |
| 真图 FP | 1 | 2 | **0** |
| Fake 检出 | 7 | 7 | 7 |
| 局部 T（5 编辑） | 2 | 3 | **2** |
| 局部 FP（7 未编辑） | 3 | 5 | **1** |
| 未编辑局部对 | 2 | 2 | **6** |
| both | 3 | 4 | **7** |
| 专家调用 / PIM 调用 | 27 / 3 | 33 / 9 | **28 / 4** |
| 轮次 / tokens | 66 / 39,811 | 70 / 40,222 | **66 / 31,014** |
| 截断 / 重试 / 协议违规 | 2 / 5 / 0 | 2 / 5 / 0 | **1 / 1 / 0** |
| 耗时 s | 1940.9 | 2062.1 | **1695.7** |

- C 修复了 B 的两例新增局部 FP（MNW0879→Real/Not tampered、Firefly20aff→Fake/Not tampered）和两例旧 FP（026orig、Columbia04auth），12 样本局部 FP 降至 1（016orig Fake/Tampered，truth Not tampered，新局部 FP）；保留 026e/016e 局部 Tampered；代价是 081e 从 Tampered 降为 Not tampered、44747e 从 Not tampered 变为 Uncertain（两例均局部漏检），41587e 仍为 Real/Not tampered 强候选未采纳。
- 候选强度投递 39/39 候选、42/42 per_source 字段完整，strong 标记核对 0 不一致；local_closing 2 次/2 样本，重复同证据未再触发；12/12 `evidence_check` pass；PIM 4/4 token 可见，请求区域 2/2（44747e、016orig）高响应且同区支持，raw-map 核对 2/2 无差异；证据 JSON、MLLM 输出与 LAST CHECK 原文见 `valid12_typical_evidence.json`、`valid12_typical_cases.md`、`valid12/traces/`。

## 3. 完整 60 图回归（C vs A/B）

| 指标 | A §14.130 | B §14.136 | C §14.138 |
|---|---:|---:|---:|
| 总体判对 / 弃权 | 53 / 3 | 52 / 3 | **51 / 5** |
| 真图 FP | 2/24 | 3/24 | **2/24** |
| Fake 检出 | 33/36 | 33/36 | **31/36** |
| 局部 T（18 编辑） | 9 | 10 | **8** |
| 局部 FP（42 未编辑） | 4 | 6 | **2** |
| 编辑局部弃权 | 4 | 3 | **2** |
| 未编辑局部对 | 28 | 28 | **32** |
| both | 36 | 37 | **37** |
| bbox / pixel IoU | .3540 / .3169 | .3899 / .3465 | **.3472 / .2998** |
| 专家调用 / PIM 调用 | 126 / 9 | 134 / 17 | **126 / 9** |
| 首调 probe/trufor | 57/3 | 57/3 | **56/4** |
| 轮次 / tokens | 303 / 154,264 | 310 / 155,968 | **296 / 149,074** |
| 截断 / 重试 / 协议违规 | 4 / 7 / 0 | 4 / 7 / 0 | **5 / 7 / 0** |
| 复核权限冲突轮 | 5 | 0 | **0** |
| coverage failed / joint issues | 2 / 3 | 3 / 4 | **3 / 5** |
| 最终标签冲突 / format exhausted | 0 / 0 | 0 / 0 | **0 / 0** |
| 仅 PROBE 结案 / 未完成局部调查直接结案 | 0 / — | 0 / 0 | **0 / 0** |
| 耗时 s | 7509.5 | 7763.4 | **7491.5** |

- 五数据集 C：AutoSplice 9/12（局部 T0/6、局部 FP0/6）、Columbia 11/12（局部 T5/6、局部 FP0/6）、EditBench 10/12（局部 T3/6、局部 FP1/6）、GenImage 10/12（局部 FP0/12）、MNW 11/12（真图 FP1/6、局部 FP1/12）。四类别 C：real_photo 20/24（FP1）、pure_ai 16/18（FP1）、real_base_edit 10/12（局部 T5/6）、ai_base_edit 5/6（局部 T3/3）。
- 变化：C 相对 A 总体改善 3 例（51724 authentic、Columbia04auth、016orig）、退化 5 例（081orig、110e edited、Glide、062b0、0857）；局部 FP 4→2（修复 SD15、Glide、026orig、Columbia04auth；新增 0857、016orig）。C 保留 local 覆盖 60/60、编辑覆盖 18/18、权限冲突 0、最终标签冲突 0、无静默降级、无未完成局部调查直接结案。

### 新增审计与复核

- **候选强度字段**：57 样本投递 171 个候选条目，171/171 顶层字段完整；177/177 `per_source` 条目字段完整；strong 标记核对 0 不一致。strong 候选 17 个/16 样本；采纳 7（41.2% / 7 样本 43.8%），低于 A 9（52.9%）与 B 11（61.1%）；未采纳 10 个/9 样本，含真编辑 41587e、44747e、081e 与真图/水印候选 024orig、026orig、081orig、e283、eb70b946、SD15。拒采纳使 SD15/026orig/Glide 等旧局部 FP 消失，但强候选漏采纳仍压低局部 T。
- **local_closing**：C 8 次/8 样本（A/B 各 17），同证据状态重复反馈 0；本批 60 图无“新增有效专家证据后再次 local_closing”事件（0），该路径由单元测试 `test_local_closing_rechecks_after_new_evidence_and_dedups_same_state` 覆盖；024e 合并问题部分修复后不再重复剩余实质问题（单元测试覆盖）。复核权限 103 轮（允许补测 93/仅重写 10；模型实际补测 55 轮/重写 48 轮）；旧式冲突 0、协议不匹配 0、retest_or_rewrite/rewrite_only 一致；无新证据降级 0。
- **数值引用校验**：C 存储 `evidence_check` **58 pass + 2 pass_after_correction + 0 failed**（A 8 failed、B 7 failed）。2 例纠正：0814 `misattributed_value`（PIM c4=0.793 误作所指候选）纠正后清除；024orig `misattributed_field`（TruFor 响应 0.83 被称 reliability）纠正后清除。合法区间不被误报（A/B/C 各 5/5/2 例最终文本含 `[0.6,0.8)` 类型，0 例误报 fabricated_value）；C 无视规则阈值漏检（B 有 1 例 0879 的 >0.3 阈值离线漏检）；离线复检 C 仅剩 1 样本（062b0）3 条 `direction_conflict` candidate 级记录（Probe 中间区间方向措辞，非 defect，不触发纠正）。
- **PIM 请求区域投递**：9 次 PIM 全部有 `pim_region_check` 且模型可见；4 次带请求框（44747e、Columbia13e、045e、016orig）全部匹配到候选且请求区有高响应、同区支持；4/4 与原始 PIM map 复算一致、0 差异；5 次无请求框均只列既有候选摘要、未虚构请求区域；无独立候选或独立候选列表均按实际投递；`independent_candidates` 5 样本有值。PIM 调用仍保留首调独立能力（9 次中无缺失检查）。
- **PIM 实际贡献（9 次）**：026orig Tampered→Not tampered 纠正局部 FP；024e Uncertain→Tampered 确立正确局部 T；Columbia13e 确立正确 Tampered；016orig 导致局部 FP（请求 c1 有高响应但真值 Not tampered，强候选/水印区误采纳）；045e Uncertain→Not tampered（局部漏检更明确）；44747e 请求 c1 高响应且同区支持 true 但仍 Uncertain（强候选未采纳）；0814、0808、024orig 维持正确判断。相较 §14.137（0 纠正、4 误导），请求区响应投递提高了 PIM 可解释性与贡献（2 例纠正+1 例确立正确），但仍存在误采纳与强候选未采纳问题，尚不足以单独支撑扩大 PIM 覆盖。
- **18 编辑漏检归因 C**：局部漏检 10：类别 4 强命中未采纳 2（44747e 0.903/0.814 + PIM 0.918 同区仍 Uncertain；41587e 0.877/0.777 仍 Not tampered）；类别 3 命中但响应/可靠性不足 5（67476e、045e、081e、canonxt15e、110e）；类别 2 已调用未命中 3（63067e、51724e、55762e）。无未调用局部专家、无无新证据复核降级。
- **42 未编辑误报来源 C**：局部 FP 仅 2（0857、016orig）：
  - 0857（Real/Not tampered）：c1 0.791/0.391 非强，模型以“无自然结构解释”维持 Tampered；candidate_strength 复核 1 次仍维持，构成局部/总体 FP（A/B 为正确 Real）。
  - 016orig（Fake/Not tampered，truth 同）：强候选 c1 0.896/0.655 位于右下角水印区且被采纳，PIM 请求 c1 有高响应但非重叠的 c4 也被模型写进 suspicious_regions 证据；A/B 为 Uncertain/Not tampered，C 变为 Fake/Tampered 局部 FP。该文本用否定词“不重叠”规避了同区引用检查，暴露模型在 suspicious_regions 中借用异区 PIM evidence_id 的残余检查缺口。
- **运行健康**：60/60 成功、0 failure、0 协议违规、0 最终标签冲突、0 format exhausted；1 例 loop_protection（026orig 重复 PIM 请求，模型随后自行结案）；截断 5（A/B 4）、重试 7（同 A/B）。

## 4. 12 样本重点观察

- 0879：A Real/Uncertain、B Fake/Tampered、C Real/Not tampered；强候选 false 字段完整，模型正确拒绝弱候选并给出 Real；无编造 >0.3 阈值，evidence_check pass。
- Firefly20aff：A Fake/Uncertain、B Fake/Tampered、C Fake/Not tampered；PIM-only 旧误报消除，强字段准确，局部 Not tampered。
- 44747e：A/B Fake/Not tampered、C Fake/Uncertain；PIM 请求 c1 实测 mean .514/peak .996/高响应 52.7%，合并候选同区支持 true（mask IoU .897），但模型以“毛发自然、无具体内容变化”仍判 Uncertain，属于强候选采纳/SFT 残余。
- 41587e：A/B/C 均 Real/Not tampered；强候选 c1 0.877/0.777 未采纳，仍为强候选遗漏重点例。
- 026orig：A/B Fake/Tampered、C Fake/Not tampered；PIM 无请求框时投递 prior 候选摘要并帮助纠正局部 FP，local_closing 无误重复。
- 026e：A Fake/Uncertain、B/C Fake/Tampered；local_closing 1 次 `tampered_without_strong_candidate` 反馈后保留 Tampered 并补足非强证据说明。
- 016orig：A/B Uncertain/Not tampered、C Fake/Tampered；强候选+请求区 PIM 响应被采纳为局部 FP，同时暴露异区 PIM evidence_id 引用检查缺口。
- 016e：A/B/C Fake/Tampered；local_closing 1 次（非强候选）后保持；coverage_check 存储 failed（文本互证措辞），未改标签。
- 081e：A/B Fake/Tampered、C Fake/Not tampered；强候选 c2 在水印区被排除，c1 弱候选自然纹理解释导致局部漏检。
- Glide：A/B Fake/Tampered、C Uncertain/Not tampered；局部 FP 消除但总体 Fake→Uncertain 丢判。
- Columbia04auth：A/B Fake/Tampered、C Real/Not tampered；原局部/真图 FP 修复。
- 0808：A/B/C Real/Not tampered；PIM 无请求框摘要与最终判断稳定。

## 5. 剩余问题与合入建议

1. **总体/召回代价明显**：C 总体 51 低于 A 53/B 52；Fake 检出 31 低于 A/B 33；局部 T 8 低于 A 9/B 10；bbox/pixel IoU 下降（.3472/.2998 vs A .354/.3169、B .3899/.3465）；新增总体退化 5 例（081orig、110e edited、Glide、062b0、0857）超过改善 3 例。核心问题是模型在“强候选字段已明确投递”的情况下仍经常拒采纳强候选（44747e、41587e、081e），以及非强候选时向 Uncertain/Not tampered 摆动，说明仅靠结构化投递与规则统一不足以解决语义采纳，需要提示/训练（SFT 配对）或进一步控制策略。
2. **新增局部 FP 与引用检查缺口**：0857（非强候选升级 Tampered）与 016orig（强水印区误采纳 + suspicious_regions 借用异区 PIM evidence_id，但文本用“不重叠”句规避同区检查）需后续处理；同区引用检查对“先声称不重叠、后仍把 PIM id 写入区域证据”的组合尚不敏感。
3. **PIM 价值有限**：9 次中 2 纠正+1 确立正确、2 造成/加深错误、1 未解决强候选、3 维持；请求区域高响应投递正确且 raw-map 一致，但模型仍可能误用或无视；建议后续结合 SFT/校准，不宜以扩大 PIM 调用作为主改进手段。
4. **覆盖/文本一致性**：coverage failed 3（41587e、081orig、016e）、joint issues 5（比 A 3/B 4 多），以 cross_task_mutual_validation / certainty 类措辞为主；未改覆盖语义，建议后续随提示精简或 SFT 处理。
5. **运行/重试**：截断 5（A/B 4），026orig 触发 loop_protection；无协议冲突、无权限冲突、无最终标签冲突；local_closing 新证据后重检仅在单元测试覆盖，60 图未自然触发。
6. **合入建议：不建议直接合入 main**。本轮交付在局部精确率（局部 FP 4→2、未编辑局部对 28→32、both 37）、权限一致性（冲突 0）、数值引用校验（failed 8/7→0、无区间/阈值误漏报）、PIM 请求区域实测投递和审计完整性上改善明显；但总体判对 53→51、Fake 检出 33→31、局部 T 9→8、IoU 下降、强候选采纳率降至 41.2% 且两重点强候选仍未解决，直接合入会带来总体和召回退化。建议保留在当前实验分支（`codex/deep-review-preserve-coverage`），先修复强候选采纳/新增局部 FP（含 016orig 引用缺口）并完成配对 SFT 或提示策略评估，再决定是否合入 main。本轮未合并 main，未改快判/阈值/IoU/裁剪，未做系统提示整体精简、独立 synthesis、SFT 或 200 图评测。
