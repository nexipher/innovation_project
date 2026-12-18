# §14.148 自主调查与 PIM 调用必要性离线分析报告

生成时间：2026-12-18T19:59:26；分支 `codex/deep-investigation-state`；基线 §14.147（`9af31122`）。
**边界**：仅离线读取已有代码、评测记录、专家证据与模型原始对话；不修改运行时代码/提示词/控制器，不重新运行模型，不做新推理/训练/main 合并。

## 0. 数据口径与真值纠正

- §14.147 C 组 `records.json` 与 §14.141 full60 `records.json` 的 `local_manipulation` 字段已被最终预测覆盖，**不能作真值**；本报告所有真值只从 `samples_16.json` / `samples_60.json` / `samples_200.json` 的 `label`、`local_manipulation`、`mask_path` 读取。
- 16 张真值：Real/Not tampered 4 张（0858、51724 authentic、0824、3aac Real）；Fake/Tampered 8 张（columbia sub19、44747、67476、55762、024 edited、026 edited、110 gecko、51724 edited）；Fake/Not tampered 4 张（024 original、026 original、SD15 836、Midjourney 303）。
- 项目 `bbox_normalized_1000` 约定为 `[y0,x0,y1,x1]`（与 `scripts/analyze_deep_phased_14146.py` 的 mask_bbox/raster_bbox_iou 一致）；本报告 IoU 沿用 §14.147 summary 口径（只有最终 local=Tampered 的最终 suspicious_regions 框计入 IoU；Uncertain 保留框不计入，另在 `per_image_16.json` 保留 retained_region_iou）。
- 所有定量表/原始摘录在 `sft_data/offline_analysis_14148_20261218/analysis/`：`per_image_16.csv/json`、`per_image_timelines.md`、`first_call_analysis.md/json`、`pim_before_states.md/json`、`pim_necessity.md/json`、`pim_contribution.md/json`、`difficulty_comparison.md/json`、`code_prompt_tendency.md`、`cases.md`、`raw_excerpts.json`。

## 1. 核心结论摘要

1. **16 张逐图轨迹**：C 组 16/16 最终均实际调用 probe+trufor+pim（48 次有效测量；2 次重复调用跳过：44747、0824；4 次格式重试各1，见时间线）；PIM 11/16 在首次正式裁决前主动调用、5/16 在 LAST CHECK 返回后补调用；首调 15 PROBE/1 TruFor/0 PIM；16/16 首轮 `Suspected Region: none`。
2. **首调合理性（仅首轮可见原图+输出）**：明确局部异常 4/16（51724 authentic、columbia sub19、024 edited、3aac Real），其中 3 张仍首调 PROBE（51724 authentic、024 edited、3aac），仅 columbia sub19 首调 TruFor 合理（但未给区域）。边界局部疑点 4/16；无具体局部疑点/整图语义异常 8/16，PROBE 合理。评价分布：{'appropriate': 9, 'suboptimal': 3, 'appropriate_with_minor_gap': 1, 'suboptimal_borderline': 2, 'appropriate_borderline': 1}。
3. **PIM 调用前必要性（A–E）**：A=5（明确复核必要：51724 authentic、67476、55762、024 edited、3aac）、B=5（合理但可结束：024 original、026 original、026 edited、0824、110 gecko）、C=5（证据充分/价值有限：0858、44747、SD15、Midjourney 303、51724 edited）、D=1（能力错配：columbia sub19）、E=0。触发：{'absolute_certainty': 3, 'concrete_doubt': 10, 'capability_mismatch': 1, 'last_check_pressure': 1, 'tool_completion': 1}。即 10/16 非必需（5C+5B）或更严重（1D），仅 5/16 明确必要；10/16 由具体疑点触发（含强弱），3/16 追求绝对确定，1/16 LAST CHECK 压力，1/16 机械自相矛盾，1/16 能力错配。
4. **PIM 后实际贡献（1–5）**：1 类有效增益=3（51724 authentic 阴性避免 FP、0824 阴性排除假阳性、55762 同区弱支持翻出正确 Tampered）；2 类合理无有效新增=4（024 original、024 edited、026 original、110 gecko）；3 类低必要无明显增益=6（0858、columbia sub19、44747、SD15、Midjourney 303、51724 edited）；4 类新增证据导致误判=1（026 edited，C 的 PIM 阴性被用于放弃 c1）；5 类有效证据未正确采纳=2（67476 定位提升未被 C 采纳；3aac 阴性未被采纳且 LAST CHECK 强制改 Fake）。
5. **16 vs 44 vs 200 难度/选择偏差**：16 张不是全面更难，而是编辑/强候选/高响应低可靠富集的代表样本：§14.141 同版本 16 vs 44 总体正确 14/16（87.5%）vs 39/44（88.6%）接近，但编辑占比 50% vs 22.7%、PROBE 高档 [.8,1] 9/16 vs 13/44、TruFor 强候选样本 37.5% vs 22.7%、高响应低可靠样本 37.5% vs 25.0%、局部正确 8/16（50%）vs 34/44（77.3%）、IoU .3256/.2768 vs .5636/.5128。200 图编辑 30%、三专家 24/200（12%）、PIM 12%；16/16 三位不能主要归因选样，主要是 C 提示/状态/结束成本推动（A 同 16 张仅 4/16 三专家、5/16 PIM）。
6. **代码/提示倾向**：无硬性首调/三专家/直调 PIM 限制；但工具清单/问题顺序 PROBE 优先（registry order 10/40/50、prompt 第7-30行、用户问题1→2），状态块每轮列 remaining/unused 与允许动作，RULE_1/5/finish 指导/PIM untried 条款要求解释剩余工具且 finish 需论证“cannot materially improve”，加上 LAST CHECK candidate_exclusion 在只剩 PIM 时 allowed_tools=['pim']，形成强 PIM/全工具倾向。模型自身倾向（首轮 Suspected Region none、15/16 首调 PROBE、51724 edited 理由自相矛盾、110/024 edited 误读 PIM 峰值、3aac/67476 不采纳）也独立存在。
7. **最终三选一建议**：**优先选择第 2 项——调整第三位专家价值判断与合理停止策略，再做同批 16 张 A/B/C 对照**；不建议直接按 §14.147 跑剩余 44，也不建议先做 SFT（详见 §7）。

## 2. 16 张逐图专家选择与 PIM 必要性对照表

| 样本 | 真值(总/局) | A|B|C 裁决 | C首调 | C顺序 | PIM时机 | PIM请求区 | 必要性/贡献 | 首轮分诊/首调评价 |
|---|---|---|---|---|---|---|---|---|
| 0858 | Real/Not tampered | A Real/Not tampered \| B Real/Not tampered \| C Real/Not tampered | probe | probe→trufor→pim | t3 proactive_before_first_verdict | 无 bbox | C/3 | no_specific_local_doubt/appropriate |
| 51724 authentic | Real/Not tampered | A Uncertain/Uncertain \| B Fake/Tampered \| C Uncertain/Uncertain | probe | probe→trufor→pim | t3 proactive_before_first_verdict | [141, 327, 547, 620] | A/1 | clear_local_suspicion/suboptimal |
| columbia sub19 edited | Fake/Tampered | A Fake/Tampered \| B Fake/Tampered \| C Uncertain/Tampered | trufor | trufor→probe→pim | t5 post_first_verdict_after_last_check | 无 bbox | D/3 | clear_local_suspicion/appropriate_with_minor_gap |
| 44747 edited | Fake/Tampered | A Fake/Tampered \| B Fake/Tampered \| C Fake/Tampered | probe | probe→trufor→pim | t4 proactive_before_first_verdict | [641, 370, 887, 544] | C/3 | no_specific_local_doubt/appropriate |
| 67476 edited | Fake/Tampered | A Fake/Tampered \| B Fake/Tampered \| C Fake/Uncertain | probe | probe→trufor→pim | t3 proactive_before_first_verdict | [51, 313, 566, 573] | A/5 | no_specific_local_doubt/appropriate |
| 55762 edited | Fake/Tampered | A Fake/Not tampered \| B Fake/Not tampered \| C Fake/Tampered | probe | probe→trufor→pim | t5 post_first_verdict_after_last_check | [406, 365, 652, 529] | A/1 | borderline_local_doubt/suboptimal_borderline |
| 024 original | Fake/Not tampered | A Fake/Uncertain \| B Fake/Not tampered \| C Fake/Not tampered | probe | probe→trufor→pim | t3 proactive_before_first_verdict | 无 bbox | B/2 | no_specific_local_doubt/appropriate |
| 024 edited | Fake/Tampered | A Fake/Tampered \| B Fake/Uncertain \| C Fake/Tampered | probe | probe→trufor→pim | t3 proactive_before_first_verdict | [17, 0, 973, 670] | A/2 | clear_local_suspicion/suboptimal |
| 026 original | Fake/Not tampered | A Fake/Not tampered \| B Fake/Not tampered \| C Fake/Uncertain | probe | probe→trufor→pim | t5 post_first_verdict_after_last_check | 无 bbox | B/2 | whole_image_semantic_anomaly/appropriate |
| 026 edited | Fake/Tampered | A Fake/Uncertain \| B Fake/Tampered \| C Fake/Not tampered | probe | probe→trufor→pim | t3 proactive_before_first_verdict | [63, 0, 1000, 823] | B/4 | borderline_local_doubt/suboptimal_borderline |
| 0824 | Real/Not tampered | A Real/Not tampered \| B Fake/Tampered \| C Real/Not tampered | probe | probe→trufor→pim | t6 post_first_verdict_after_last_check | 无 bbox | B/1 | no_specific_local_doubt/appropriate |
| 3aac Real | Real/Not tampered | A Uncertain/Uncertain \| B Real/Not tampered \| C Fake/Tampered | probe | probe→trufor→pim | t3 proactive_before_first_verdict | [0, 0, 470, 398] | A/5 | clear_local_suspicion/suboptimal |
| SD15 836 | Fake/Not tampered | A Fake/Tampered \| B Fake/Uncertain \| C Fake/Uncertain | probe | probe→trufor→pim | t3 proactive_before_first_verdict | [219, 486, 301, 713] | C/3 | borderline_local_doubt/appropriate_borderline |
| 110 gecko | Fake/Tampered | A Fake/Not tampered \| B Uncertain/Uncertain \| C Fake/Uncertain | probe | probe→trufor→pim | t3 proactive_before_first_verdict | [271, 563, 656, 1000] | B/2 | borderline_local_doubt/appropriate |
| Midjourney 303 | Fake/Not tampered | A Fake/Not tampered \| B Fake/Uncertain \| C Fake/Not tampered | probe | probe→trufor→pim | t7 post_first_verdict_after_last_check | 无 bbox | C/3 | no_specific_local_doubt/appropriate |
| 51724 edited | Fake/Tampered | A Fake/Not tampered \| B Fake/Uncertain \| C Fake/Not tampered | probe | probe→trufor→pim | t3 proactive_before_first_verdict | 无 bbox | C/3 | no_specific_local_doubt/appropriate |

注：详细 7 步时间线（首轮→第一/二/三位专家→PIM→finish/最终→LAST CHECK，含原始输出摘录）见 `per_image_timelines.md`；逐图完整字段见 `per_image_16.json`。

## 3. 首调选择合理性（仅首轮可见原图与模型输出）

详见 `first_call_analysis.md`。要点：
- clear_local_suspicion：51724 authentic（镜片内卡通反射/疑似叠加；模型却写 none 并 PROBE）、columbia sub19（右下异常叶片；首调 TruFor 合理但无区域）、024 edited（猫尾阴影/蛋糕装饰/水印字体；仍 PROBE）、3aac Real（无人机接触阴影反射/峡谷边缘模糊；仍 PROBE）。
- borderline_local_doubt：55762（乐高边缘/景深/白背景拼接；PROBE 可接受但 TruFor 更贴合）、026 edited（鸟轮廓轻微融合；borderline）、SD15（镜腿细节模糊；probe 可合理）、110 gecko（整体纹理均匀，无明确边界；probe 合理）。
- 无具体局部疑点：0858、44747、67476、024 original、0824、Midjourney 303、51724 edited（probe 合理）；026 original 是整图主体语义异常（水下鸟形生物，whole_image_semantic_anomaly；probe 合理）。
- 更适合首调：columbia sub19→TruFor；51724 authentic/024 edited/3aac→TruFor 或 PIM；55762/026 edited 若坚持局部疑点优先→TruFor（PROBE 仍可接受）。
- 首调偏向检查：见 `code_prompt_tendency.md` §4（registry/工具顺序、问题顺序、Suspected Region 可选、模型先验）。

## 4. PIM 调用前必要性与调用后实际贡献

必要性回放（隐藏 PIM 返回与真值）见 `pim_necessity.md/json`，调用前状态见 `pim_before_states.md/json`，实际贡献见 `pim_contribution.md/json`。

### 4.1 必要性汇总

- A=5：51724 authentic（具体反射疑点+TruFor .715/.475）、67476（.750/.414 定位不清）、55762（.854/.546 高响应中低可靠）、024 edited（三高响应低可靠宽候选+原图多局部异常）、3aac（.820/.463+接触区疑点）。
- B=5：024 original（c1 全图高响应低可靠，但低图级分+水印可解释）、026 original（c1 .681/.415 低可靠，但水印+低分）、026 edited（c1 .744/.414 大框低可靠，但低分+水印）、0824（c1/c2 .83/.52/.40 小区域，图级极低+原图自然）、110 gecko（c1 .735/.396 临界低可靠，原图纹理均匀）。
- C=5：0858、44747、SD15、Midjourney 303、51724 edited（分别对应策略2/1/1/2/2：低分无强候选、强候选已足、强候选已足、极低分+LAST CHECK 推动、低分+理由矛盾）。
- D=1：columbia sub19（用 PIM 判断 AI 生成/后期来源，能力错配；亦冗余）。
- 触发：{'absolute_certainty': 3, 'concrete_doubt': 10, 'capability_mismatch': 1, 'last_check_pressure': 1, 'tool_completion': 1}。具体疑点触发 10/16，追求绝对确定 3/16，LAST CHECK 推动 1/16，机械/自相矛盾 1/16，能力错配 1/16。

### 4.2 贡献汇总与实际观测/离线推断

- 1 类（合理+有效增益）3：51724 authentic（PIM c1 请求区 mean .122/高响应0→模型采纳阴性避免 Tampered FP；A 也 Uncertain）、0824（prior c1–c3 PIM 响应 .019/.198/0→维持 Real/Not；A 也正确）、55762（PIM c1 同区弱支持 .267/peak .722/high .222 并入 c1→C 局部 Uncertain→Tampered 正确；B 同 PIM 未采纳）。
- 2 类（合理无有效新增）4：024 original（仅水印同区确认）、024 edited（c1 请求区 .028 阴性，模型短暂误用被 LAST CHECK 纠正，最终同 A）、026 original（c1 阴性 .006/水印同区/独立 c4 .677，未改变 Uncertain）、110 gecko（c1 请求区 .110 弱，模型先误引外区 .9098 后纠正，无同区新增）。
- 3 类（低必要无明显增益）6：0858、columbia sub19、44747、SD15、Midjourney 303、51724 edited。
- 4 类（新增证据致误判）1：026 edited（PIM c1 阴性 .023 + 水印同区 → C 放弃 c1 判 Not tampered 错；A Uncertain、B Tampered 正确但不同提示，非同因）。
- 5 类（有效未采纳）2：67476（PIM 合并 c2 bbox IoU .8456/pixel .5917 显著优于 TruFor c1 .1675/.2473；B 采纳、C Uncertain 丢框）、3aac（PIM c1 请求区 0 响应强阴性，模型仍 Tampered，且 LAST CHECK 强制总体 Real→Fake）。
- 离线推断边界：无 PIM 反事实重跑；A/B/C 是不同提示/流程版本，跨版本改判仅作参照，不能把 C→A/B 差异直接归因 PIM。所有“实际观测”均指 trace/records 可见的 PIM 返回数值、模型原文引用及最终裁决。

## 5. 16 张 / 剩余 44 张 / 原 200 张难度比较摘要

详见 `difficulty_comparison.md/json`。
- §14.141 同版本：16 vs 44：总体正确 14/16（87.5%）vs 39/44（88.6%）；局部正确 8/16（50%）vs 34/44（77.3%）；编辑 Tampered 4/8 vs 8/10；未编辑局部弃权 3/8 vs 6/34；IoU bbox/pixel .3256/.2768 vs .5636/.5128；TruFor 专家局部错误 3/16（18.8%）vs 6/44（13.6%）；top 候选定位 pixel IoU .2826 vs .4127、命中 4/8 vs 6/10；16 编辑图总体 8/8 判 Fake 正确（PROBE 均值 .923）但局部仅 4/8 Tampered，难点在局部而非总体。
- 样本固有分布：16 编辑 50% vs 44 22.7% vs 200 30%；PROBE 高档 [.8,1] 9/16 vs 13/44 vs 66/200；PROBE 临界 0/16 vs 4/44 vs 11/200；TruFor 候选响应≥.75 41.0% vs 24.3%（200 高响应存在 96%，其中低可靠 67.5%）；强候选样本 37.5% vs 22.7%；高响应低可靠样本 37.5% vs 25.0%；map high_frac .132 vs .075；低可靠像素 .098 vs .031。
- 策略/选样区分：§14.141 同 16 张 A 仅 4/16 三专家、5/16 PIM；§14.147 C 16/16 三专家、16/16 PIM；§14.142 200 G_auto_deep 24/200（12%）三专家/PIM。说明 16/16 三专家主要不是选样造成，而是 §14.147 提示/LAST CHECK/停止策略导致；选样确实让局部更挑战（编辑、强候选、高响应低可靠偏多）。
- 16 张来源：§14.114/§14.115/§14.124 代表样本，按 obvious 6/subtle 2/mid 3/Real 3/SD15 1/Midjourney 1 人工挑选，无随机抽样记录；历史用于小批快速迭代。
- 是否先跑剩余 44：否（先调整第三位/停止策略并同批 16 验证；44 虽低分样本更多，但 C 提示仍会机械三位、放大成本且不能检验合理停止）。

## 6. 当前提示及代码的调用倾向摘要

详见 `code_prompt_tendency.md`。核心：
- 硬限制：无首调/三专家/PIM 强制；仅阶段动作/单动作/工具一次/预算/LAST CHECK 权限等。
- 提示倾向：PROBE 首列+问题1总体先→首调锚定；`remaining/unused` 每轮展示+finish 需解释剩余工具不能改善+PIM untried 必须决定/解释→耗尽/补齐；`candidate_exclusion` 对低可靠/未解释候选触发、只剩 PIM 时 allowed_tools=['pim']→LAST CHECK 推动 PIM；TruFor“concrete doubts … may call PIM”在低可靠候选普遍存在时几乎总可援引。
- 模型自身：16/16 Suspected Region none、15/16 首调 PROBE；11/16 首裁前主动三位；51724 edited 自相矛盾；55762 误称预算耗尽；110/024 edited 误读 PIM 区域；3aac/67476 不采纳。
- `candidate_policy.py` 强阈值/水印例外/“自然不足以否决”等规则本身不是调用强制，但其严格解释要求与 PIM 低可靠条款组合放大了提示倾向。

## 7. 建议的自主调查与合理停止策略（离线建议，未改运行时）

1. **首调决策规则显式化并消除顺序锚定**：把局部工具描述/Suspected Region 字段放在更前（或按“明确局部疑点→TruFor/PIM；无具体局部疑点→PROBE；整图语义异常但无局部边界→PROBE”的决策表放在用户问题前）；要求模型若视觉文字指出具体异常必须填 Suspected Region 并说明为何不首调局部工具（当前 16/16 none）。
2. **停止/第三位专家价值门**：在调查提示与状态块中增加清晰可执行的“停止即允许”规则：①TruFor 强候选（mean≥.75 & rel≥.60）且无同区反证→可直接采纳、停止局部，不需要 PIM（明确“肉眼不可见”不构成复核理由）；②TruFor 低图级分且无 ≥.75 候选/无具体原图疑点→允许结束，不以“未用 PIM 无法证明绝对无编辑”为由追加；③PIM 仅在（a）TruFor 响应≥.75 但同区可靠性<.60/定位不清，或（b）原图具体未决疑点 TruFor 未覆盖/异常图不一致，或（c）水印/自然解释与强候选冲突需要第二图时调用；④两维均已有有效测量且无具体未决疑点时，剩余工具可用本身不构成调用理由（明确把可用工具标为 optional 而非 remaining checklist）。
3. **降低未用工具解释成本与状态压力**：状态块在每维 Measured 后不再列 `remaining/unused` 或改为 `optional tools`；finish 说明改为简短（无需逐工具论证“cannot materially improve”），只有模型主张证据不足/Uncertain 时才需解释为何不补测；删除/弱化“do not leave an unused relevant tool unexplained”；为合理单/双专家结案提供正反例（强 TruFor 单局部、低分无候选单 probe、PIM 阴性不可否定强 TruFor 等）。
4. **LAST CHECK 去机械推动**：`candidate_exclusion` 不应仅因低可靠性/弱候选或未复现就要求同区排除；仅对 ≥.75 高响应且未解释/强候选高可靠未采纳发起，并避免“只剩 PIM → allowed_tools=['pim']”的暗示（改为可结束说明或明确允许 finish 并接受证据不足）；覆盖率返回中明确“一位有效局部测量即可，无需 PIM 补齐”；保留 local_closing 防止 Tampered 无强候选，但避免把低可靠弱候选写成“高响应候选”。
5. **PIM 能力边界与采纳规则**：明确 PIM 不能判断整图 AI 生成/生成 vs 后期来源；禁止用 PIM 解决 PROBE 低与局部 Tampered 冲突（columbia 型）；强化“请求区域 vs PIM 实际他区峰值”区分（110/024 edited 型误读）；对 PIM 合并同区候选（67476 型）给出采纳定位优先规则，对 PIM 明确阴性不得把 TruFor 中等响应直接升级 Tampered 也不得自动降 Not tampered（026 edited 型应保留 Uncertain）。
6. **若规则/提示调整后仍不稳定**：再用受控同批 16 张采集（或扩量）高质量专家选择/停止/采纳轨迹做 SFT（选项3），而不是在未修正系统性提示/控制器推动前先扩 44/60 或先 SFT。

### 最终三选一判断

**推荐：调整第三位专家价值判断与合理停止策略后，再做同批 16 张对照（第 2 项）。**
- 依据：16/16 三专家与 16/16 PIM 中仅 5/16 必要（A），10/16 属 B/C、1/16 D；实际贡献仅 3/16 有效增益、4/16 无新增、6/16 低必要无增益、1/16 致误判、2/16 有效未采纳；问题集中在可先通过提示/状态/LAST CHECK 规则修正的第三位价值判断与 PIM 采纳/停止成本，而非样本不足或模型固定能力；16 张选样富集编辑/强候选/高响应低可靠使局部难度真实存在，但同版本 A 仅 4/16 三专家、200 图仅 12% 三专家证明机械三位主要来自 §14.147 策略。
- 不选第 1 项（直接剩余 44 验证）：未解决机械三位/PIM 价值判断时会放大无效调用与成本，且 44 中低分/无编辑样本更多，无法区分选样效应与策略问题。
- 不选第 3 项（先 SFT）：当前 16 张仅 1 组 A/B/C，系统提示/LAST CHECK 仍有明确可修的偏置（remaining/unused、解释成本、candidate_exclusion 只剩 PIM），先做受控规则/提示校准成本更低、可解释、便于同批 16 验证；SFT 作为规则调整不足时的后备。

## 8. 局限性

- 本分析为离线事后审查，首调/必要性/贡献的人工评分含判断成分；已在各表给出依据与边界样本说明（尤其 024 edited、0824、026 edited、110、51724 authentic、3aac、columbia sub19 的 A/C/D/B 边界）。
- 无 PIM 反事实重跑；A/B/C 跨版本结果不能作单变量因果；贡献评价中的“有效增益/误判”按 C 轨迹观测与跨臂对照标注。
- 16 张样本量小，难度统计检验为探索性（Fisher/Mann-Whitney p 值仅参考）；200 图缺逐候选列表/PIM region_check，部分候选级指标不可比。
- 未修改任何运行时代码/提示/控制器；建议部分留待用户审核后另开实验。
