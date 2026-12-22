# §14.170 独立调查状态只读迁移、Uncertain 原因细分与空间证据事实审计报告

- 日期：2026-12-22
- 分支：`codex/deep-investigation-audit`（基于 `origin/main @ f5d62418`，**未合并 main**）
- 约束：只读审计；不改模型调查、工具调用、verdict/local 标签；不进入 prompt/控制器决策；不启用阶段分离；不新增模型反馈；不新增评测/SFT/新200图；本轮无 GPU 推理。
- 数据：§14.169 D1 完整60图、§14.166 A 原始串行200图；补充 §14.155 保留分支 `codex/deep-investigation-state @ 8c09384f` 的 8 个焦点历史样本用于验证空间/弃权审计能力。
- 产物目录：`sft_data/investigation_audit_14170_20261222/`（逐图审计 JSONL、6类 CSV、实现快照、验证 JSON、`case_study.md`、本报告）。

## 1. 实现与只读边界

### 1.1 新增/迁移模块

| 文件 | 作用 |
|---|---|
| `state_machine/investigation_state.py` | 只读跟踪两目标（overall_truth / local_editing）：4 个可观测状态（unmeasured / measured / measurement_failure / tool_unavailable，另加 status_detail 细分）、`evidence_sufficiency="unknown"` 与测量状态分开、已调用专家/剩余可用专家、候选区域快照、事件/轮次/终止；保留历史 `InvestigationTracker` 接口，但不参与控制器决策。 |
| `state_machine/abstention_reasons.py` | 继承 10 个原因码，新增 5 个上层类别与 12 个细分子类/亚原因；区分总体/局部；记录客观证据旁证、原始模型文本、系统执行异常发生 vs 导致弃权、主/次原因；仅从执行状态+模型显式文本/空间事实归类，不从分数推断动机；无文本线索时记 unknown/other。 |
| `state_machine/spatial_evidence_audit.py` | `audit_only` 空间证据事实审计：MLLM 疑似区域、TruFor/PIM 自有候选（归属/候选ID/bbox/响应/可靠性/证据ID；PIM reliability 恒为 null）、请求区测量、最终 suspicious_regions；IoU/交叠比例/面积/包含/分离关系；语义扩展锚点；强候选未采纳、双非强同区采纳、请求区低响应 vs 独立高响应、请求区混合响应、疑似区域错位、低响应声称区等 finding；复用主分支 `_structured_region_citation_findings`/`_same_region_citation_findings` 并统一为 audit status（clear_fact_error / suspected_issue / reasonable_explanation / neutral_fact）。 |
| `state_machine/investigation_audit.py` | 按真实对话/事件顺序从 conversations + model_calls + evidence_chain + final_verdict 回放：模型轮次、格式重试、首次真实 verdict 请求（当前主分支无 `finish_investigation`，以此作为第一次结案尝试）、专家请求统一归因（first_call / proactive_investigation / post_verdict_autonomous / last_check_retest / correction_retest / unknown_attribution；PIM 对应 first_call / proactive_review / post_verdict_review / passive_review / unknown，另含 requested_bbox）、请求状态（requested/executed/failed/unexecuted/duplicate_skipped/unavailable）、每次专家返回前后快照、反馈分类（investigation_state_note / evidence_interpretation_hint / LAST CHECK 各子类 / validation_feedback / format_correction_feedback / tool_failure_feedback / unavailable_tool_feedback / duplicate_call_feedback / 真实 closing_gap_feedback）、终止；生成 `investigation_state`、`investigation_targets`、`investigation_events`、`first_verdict_attempt`、`abstention_reasons`、`spatial_evidence_audit`、`evidence_audit`。 |
| `state_machine/controller.py` | 仅在独立 synthesis 完成后、`finalize_sft` 前调用只读审计，外层 try/except；字段写入 trace `counters`/`metadata` 与 `run()` 返回结果（与 `final_verdict` 并列，**不写入 `final_verdict`**），不写入 conversation/prompt、不参与 action/min budget/closing。 |
| `scripts/run_perf_14156.py` | 将审计字段复制进未来 records（`investigation_state/targets/events/first_verdict_attempt/abstention_reasons/spatial_evidence_audit/evidence_audit`）。 |
| `tests/test_investigation_audit_14170.py` | 8 项专项测试：两目标/四状态/unknown 充分性、只读 snapshot/默认服务工具、上层类别/子原因/unknown、系统执行发生 vs 导致、空间角色/关系/语义扩展/采纳 finding、请求区低响应/独立高响应/双非强、运行时审计只读且 trace 回放一致、缺失信息不回溯推断。 |
| `scripts/analyze_investigation_audit_14170.py` / `validate_investigation_audit_14170.py` | 离线批量分析与一致性校验（不改源 records）。 |

### 1.2 离线验证结果（`validation_checks.json`）

- 真值对齐：D1 60/60、A 200/200、补充 8/8 按 `sample_id` 对齐；truth/mask 仅在审计重建之后用于评测。
- 回放一致性（0 差异）：expert_calls、model_turns、executed_order、first_tool 与 records/trace 全部一致；final verdict/local 与 trace `final_verdict` 一致；`audit_notes_total=0`（无未被追踪/遗漏反馈事件）；conversation/提示文本中未出现任何审计字段名（D1/A/supplement 均 0）；全部 `mode=audit_only`；`evidence_sufficiency` 均为 `unknown`；PIM 从未伪造可靠性（候选级 `reliability=null`）。
- 仅依赖会话可见内容：无 truth/mask 传入审计函数；无后续证据回溯补写状态。
- 记录体积与离线成本（实测）：
  - D1 60：原 record 均值 342,772 B；新增审计字段序列化均值 **139,710 B**（+40.8%，最小 86,989 / 最大 193,923）；审计独立载荷均值 139,786 B，总计 8.39 MB；离线回放总 0.419 s（均 6.98 ms/图）。
  - A 200：原 record 均值 344,784 B；新增均值 **141,146 B**（+40.9%，最小 87,342 / 最大 212,849）；载荷总计 28.24 MB；离线回放总 1.425 s（均 7.13 ms/图）。
  - 补充历史 8 图：离线总 0.151 s（历史 trace 更大、触发事件更多，均 18.9 ms/图）。
  - 结论：离线成本可忽略；体积主要来自事件/状态快照和 `investigation_state.events` 与顶层 `investigation_events` 的重复保存。后续若长期落盘建议只存一份事件与紧凑摘要（设计建议，不在本轮改）。

## 2. 数据口径与基础指标

- 真值口径沿用 §14.169/§14.166：overall truth = sample `label`（Real/Fake），local truth = `local_manipulation`（Tampered/Not tampered）。**注意**：`whole_image_generation` 字段把 AutoSplice/Columbia 编辑样本标为 `Real`（编辑底图），把 EditBench original 标为 `AI-generated`；本轮按既有 `label` 口径报告，并在附表保留 `truth_whole_image_generation` 供复核。
- D1 60：总体正确 49/60（0.8167），弃权 6（10.0%），错误 5（8.3%）；局部正确 37/60（0.6167），弃权 17（28.3%），错误 6（10.0%）。混淆：总体 Fake→Fake31、Real→Real18、Real→Uncertain4、Fake→Real3、Real→Fake2、Fake→Uncertain2；局部 Not→Not27、Not→Uncertain12、Tampered→Tampered10、Tampered→Uncertain5、Not→Tampered3（FP）、Tampered→Not3（FN）。
- A 200：总体正确 162/200（0.810），弃权 16（8.0%），错误 22（11.0%）；局部正确 130/200（0.650），弃权 41（20.5%），错误 29（14.5%）。混淆：总体 Fake→Fake96、Real→Real66、Fake→Real14、Fake→Uncertain10、Real→Fake8、Real→Uncertain6；局部 Not→Not95、Not→Uncertain35、Tampered→Tampered35、Tampered→Not19、Not→Tampered10（FP）、Tampered→Uncertain6。
- 按数据集（总体/局部 correct/abstain/error）：
  - D1：AutoSplice O 8/1/3、L 7/2/3；Columbia O 10/1/1、L 9/3/0；EditBench O 9/2/1、L 6/5/1；GenImage O 12/0/0、L 6/4/2；MNW O 10/2/0、L 9/3/0。
  - A：AutoSplice O 30/4/6、L 21/11/8；Columbia O 35/1/4、L 37/2/1；EditBench O 23/8/9、L 19/7/14；GenImage O 37/1/2、L 26/10/4；MNW O 37/2/1、L 27/11/2。
- 按编辑标签：D1 Tampered 18（L 正确10/弃权5/错3）、Not tampered 42（L 27/12/3）；A Tampered 60（35/6/19）、Not tampered 140（95/35/10）。

## 3. 六.1 调查自主性

### 3.1 首调专家与首次裁决尝试

| 指标 | D1 60 | A 200 |
|---|---|---|
| first_tool probe / trufor | 56 / 4 | 189 / 11 |
| first_tool=trufor 的来源 | Columbia 3、AutoSplice 1 | Columbia 11（全部编辑样本） |
| first_tool=trufor 最终 executed_order | 全部仅 `trufor`（从未调用 probe） | 全部仅 `trufor`（从未调用 probe） |
| 首调 rationale 可提取（planning/reason excerpt） | 60/60 | 200/200 |
| 首次 verdict 尝试：总体已测/未测 | 56 / 4（93.3% 已测） | 189 / 11（94.5% 已测） |
| 首次 verdict 尝试：局部已测/未测 | 5 / 55（8.3% 已测） | 14 / 186（7.0% 已测） |
| 首次 verdict：局部 Uncertain / Not / Tampered | 40 / 14 / 6 | 130 / 51 / 19 |
| 首次 verdict 在仍有可用工具时提前尝试 | 59/60 | 197/200 |
| 首次 verdict 局部未测却已写明确局部标签 | 15/60 | 56/200 |
| 最终仍全局未测即结案（Fake/Tampered） | 4/60 | 11/200 |
| 最终局部测量状态 | 60/60 measured | 200/200 measured |

- **关键发现**：所有 15 个最终全局未测结案样本都是 first_tool=TruFor 且此后从未调用 PROBE；受“局部 Tampered ⇒ 总体 Fake”规则影响，路径为 `trufor → 直接 Fake/Tampered`。D1 中 1 例 AutoSplice authentic（`51724`）因此整体+局部双错；历史 §14.155 的 9e37 同类路径亦双错。这是首调策略/证据覆盖门禁的确定性工程缺口，优先于模型能力讨论。
- 首调为 PROBE 的 245/260 样本最终全部调用了 TruFor（100%）；D1 60/60、A 200/200 最终均获得局部有效测量，但首次裁决时局部覆盖率仅 5/60、14/200。

### 3.2 复测触发、自主性与预算

| 指标 | D1 60 | A 200 | 补充历史8 |
|---|---|---|---|
| 专家请求总次数 | 123 | 411 | 23 |
| first_call | 60 | 200 | 8 |
| 模型自主追加（首次 verdict 前 / 之后无反馈） | 1 / 2（合计 3） | 4 / 9（合计 13） | 9 / 3（合计 12） |
| LAST CHECK 后补测（last_check_retest） | 60（48.8% 请求） | 198（48.2%） | 3 |
| 证据校验/格式/工具等纠错后补测（correction_retest） | 0 | 0 | 0 |
| 无法确定来源（unknown_attribution） | 0 | 0 | 0 |
| 请求执行结果（executed / failed / unexecuted） | 123 / 0 / 0 | 411 / 0 / 0 | 23 / 0 / 0 |
| 重复跳过 / 不可用工具请求 | 0 / 0 | 1 / 0 | 1 / 0 |
| feedback：LAST CHECK / 标签一致性 / 格式 / 真实 closing_gap / 工具失败 / 证据检查 | 97 / 1 / 4 / 0 / 0 / 2 | 344 / 0 / 9 / 0 / 0 / 6 | 11 / 2 / 2 / 0 / 0 / 3 |
| 信息性提示：常规调查状态 / 证据解释提示 / 其他 | 123 / 127 / 3 | 411 / 422 / 6 | 0 / 24 / 37 |
| 格式重试记录（均最终恢复，无格式失败弃权） | 8 图（8 次） | 22 图（22 次） | 0 |
| 最终仍未完成且有剩余工具 | 0 | 0 | 0 |
| 首裁→最终总体改变 / 其中正确化增益 | 3 / 3 | 25 / 21 | 1 / 0 |
| 首裁→最终局部改变 / 其中正确化增益 | 26 / 21 | 101 / 74 | 1 / 0 |
| 首裁→最终总体转移 | Fake→Fake30、Real→Real21、Uncertain→Uncertain6、Uncertain→Fake2、Real→Fake1 | Fake→Fake86、Real→Real73、Uncertain→Uncertain16、Uncertain→Fake10、Uncertain→Real7、Real→Fake8 | Fake→Fake5、Uncertain→Uncertain2、Uncertain→Fake1 |
| 首裁→最终局部转移 | Uncertain→Not16、Uncertain→Uncertain16、Uncertain→Tampered8、Not→Not13、Tampered→Tampered5、Tampered→Not1、Not→Uncertain1 | Uncertain→Not68、Uncertain→Uncertain37、Not→Not45、Uncertain→Tampered25、Tampered→Tampered17、Not→Tampered3、Tampered→Uncertain1、Tampered→Not1、Not→Uncertain3 | Uncertain→Uncertain4、Tampered→Tampered3、Tampered→Uncertain1 |
| 两个目标均已测后仍追加的专家调用 | 7（全部为 PIM 二次复测） | 22（全部为 PIM；1 主动、21 被动） | 4 |
| duplicate_call_skipped | 0 | 1（eb_gen_043_letter_style_painting__edited 的重复 probe 请求） | 1 |
| 超过两目标已测后的其他过调查 | 0 | 0 | 0 |

- **提前结案**：首裁尝试几乎普遍早于局部测量（55/60、186/200），且 15/60、56/200 在局部未测时给出了明确局部标签（Not tampered/Tampered），随后由 LAST CHECK/证据覆盖反馈纠正。当前 main 的反馈机制把绝大多数拉回正确测量路径（最终局部已测 100%），但仍有 15/260 因 first_tool=TruFor 绕过 PROBE。
- **过度调查**：仅 1 次重复请求被跳过（A 200，eb_gen_043_letter_style_painting__edited），无两目标已测后继续测其他能力；7/22 次“两目标已测后追加”全部是 PIM 第二局部专家复测（按修正后归因：D1 passive_review 5 + post_verdict_review 2；A passive_review 12 + proactive_review 1 + post_verdict_review 9），属于第二意见而非重复工具，不应简单计为浪费；但其收益有限（见 §6）。
- **改变与增益**：首裁→最终局部改变明显（D1 26/60、A 101/200），多数由 Uncertain→Not tampered / Uncertain→Tampered 的正确化带来（D1 +21、A +74 正确化）；总体 D1 仅 3 次改变均正确化（均为 Uncertain/Real→Fake），A 25 次改变中 21 次正确化。注意“增益”按真值判定，不表示推理过程必然更优。

### 3.3 §14.171 审计归因修复（只读口径；不改变模型/工具/裁决行为）

- **修复问题**：`controller.py` 常规状态提示 `[System: 本会话状态 —— 已执行的专家/工具：... 结案前检查：先看哪些问题已有有效测量...]` 中的“结案前检查”被旧 `_feedback_kind` 误判为 `closing_gap_feedback`，导致每次常规工具返回后的状态提示都成为 pending 被动反馈，下一次专家请求被误记为 `passive_review`。同时 PIM 角色的 `proactive_review` 可能来自独立旧逻辑，与普通专家 trigger 口径不一致。
- **修复方式**：先按消息来源前缀/结构化模板区分常规工具返回、证据解释提示（局部证据复核提示/深判/快判局部证据提示/复核后候选核对提示）、常规调查状态（本会话状态）、LAST CHECK 正式复核各子类、标签一致性校验、格式纠错、工具失败/不可用/重复反馈、真实 closing_gap（`你的结案以…尚未调用/未测量`）；LAST CHECK 子类优先按模板标题，缺失时回退 `metadata.last_check_checks` 结构化记录；仅为真实 actionable 反馈设置 pending。普通专家请求与 PIM 调用共用 `_call_trigger`：`first_call` / `proactive_investigation`（首次 verdict 前无真实反馈）/ `post_verdict_autonomous`（首次 verdict 后无真实反馈）/ `last_check_retest` / `correction_retest` / `unknown_attribution`；PIM 角色由同一 trigger 映射。请求事件新增 `request_status`（requested→executed/failed/unexecuted；另记 duplicate_skipped/unavailable），解析器仅在顶层动作解析失败时回退且剥离 planning/reasoning/verdict 块，避免把说明性 `<call_x>` 当实际调用。
- **修复前后统计变化（D1 60 / A 200）**：

| 指标 | D1 修复前 → 修复后 | A 修复前 → 修复后 |
|---|---|---|
| 普通专家 trigger：first / proactive(pre) / last_check_retest / post_verdict_autonomous / correction / unknown | 60/0/60/0/0/0（旧 passive 63）→ 60/1/60/2/0/0 | 200/0/198/0/0/0（旧 passive 211）→ 200/4/198/9/0/0 |
| 反馈：closing_gap_feedback | 123 → **0**（真实 closing_gap 0 条；原 123 条均为常规调查状态误判） | 411 → **0**（真实 closing_gap 0 条；原 411 条均为常规调查状态误判） |
| 反馈：常规调查状态 / 证据解释提示 | 0 / 0 → **123 / 127** | 0 / 0 → **411 / 422** |
| 反馈：LAST CHECK 总数（含 merged/coverage/local_closing/candidate_exclusion/closing_consistency/closing_gap/spatial） | 97（不变） | 344（不变） |
| PIM 角色（实际调用） | passive_review 7 → **passive_review 5 + post_verdict_review 2** | passive_review 21 + proactive_review 1 → **passive_review 12 + proactive_review 1 + post_verdict_review 9** |
| 请求执行状态 executed / failed / unexecuted | 123 / 0 / 0（不变） | 411 / 0 / 0（不变） |

- **重点样本逐图核对（真实事件顺序）**：

| 样本 | 修复前 | 修复后 | 真实事件顺序说明 |
|---|---|---|---|
| AutoSplice `69949` edited（A） | trufor trigger=passive_review；turn1/2 正常状态被记为 closing_gap_feedback | trufor trigger=**proactive_investigation**；反馈为 investigation_state_note + 2×evidence_interpretation_hint | turn1 probe→常规状态；turn2 模型在首次正式 verdict 前自主追加 trufor（无真实复核反馈）→证据→常规状态+2 提示→turn3 首次 verdict Fake/Tampered→turn3 后 LAST CHECK coverage；请求状态 executed |
| EditBench `073_dog` original（A） | trufor trigger=passive_review；PIM trigger=passive_review 但 pim_call_role=proactive_review（自相矛盾）；3 条状态误记 closing_gap | trufor/PIM trigger=**proactive_investigation**（PIM role=**proactive_review**）；状态为 3×investigation_state_note + 3×evidence_interpretation_hint；LAST CHECK candidate_exclusion；结论字段检查 format_correction_feedback | turn1 probe→状态；turn2 自主 trufor→状态+提示；turn3 自主 PIM（首次 verdict 前）→状态+提示；turn4 首次 verdict Uncertain/Not tampered→LAST CHECK 候选排除→turn5 重写→turn6 certainty 字段修正；3/3 请求 executed |
| EditBench `117_letter` original（A） | trufor trigger=passive_review；turn1/2 状态误记 closing_gap | trufor trigger=**proactive_investigation**；状态为 investigation_state_note + 2×evidence_interpretation_hint；LAST CHECK local_closing 在首次 verdict 之后 | turn1 probe→状态；turn2 自主 trufor→状态+2 提示→turn3 首次 verdict Fake/Tampered→LAST CHECK local_closing→turn4 重写；2/2 executed |
| EditBench `016_letter` edited（D1） | trufor trigger=passive_review；turn1/2 状态误记 closing_gap | trufor trigger=**proactive_investigation**；状态为 investigation_state_note + 2×evidence_interpretation_hint；LAST CHECK local_closing 在首次 verdict 之后 | turn1 probe→状态；turn2 自主 trufor→状态+2 提示→turn3 首次 verdict Fake/Tampered→LAST CHECK local_closing→turn4 重写；2/2 executed |

- **口径统一**：旧报告“主动补测为 0”与“PIM 存在主动复核”的矛盾已消除：主动归因现在包含首次 verdict 前自主追加与首次 verdict 后无真实反馈的自主追加（D1 合计 3、A 合计 13；其中 PIM 分别 2/9 次 post_verdict/被动 5/12 等），普通专家与 PIM 使用同一 trigger 映射；仅真实 LAST CHECK/纠错反馈触发被动归因。

## 4. 六.2 弃权原因、细分与合理性

### 4.1 数量与原因分布（60/200 分开）

| 维度/集合 | 弃权数（占全集） | 模型主动弃权 | 系统执行失败导致 | 上层类别（主因映射） | 主原因（primary，可多重旁证） |
|---|---|---|---|---|---|
| D1 总体 | 6（10.0%） | 6 | 0 | unknown3、insufficient_evidence2、unfinished_investigation1 | other3、low_reliability1、insufficient_coverage1、ambiguous_response1 |
| D1 局部 | 17（28.3%） | 17 | 0 | insufficient_evidence12、unfinished_investigation2、unknown2、conflicting_evidence1 | ambiguous_response9、low_reliability3、insufficient_coverage2、other2、conflicting_evidence1 |
| A 总体 | 16（8.0%） | 16 | 0 | insufficient_evidence14、unfinished_investigation1、conflicting_evidence1 | low_reliability9、ambiguous_response5、insufficient_coverage1、conflicting_evidence1 |
| A 局部 | 41（20.5%） | 41 | 0 | insufficient_evidence30、unknown6、unfinished_investigation5 | low_reliability22、ambiguous_response8、other6、insufficient_coverage5 |

- 全部原因（含 secondary，可多重）：D1 总体 low_reliability1/other3/insufficient_coverage1/ambiguous1；D1 局部 ambiguous_response10/insufficient_coverage4/low_reliability3/conflicting_evidence2/other2；A 总体 low_reliability9/ambiguous_response7/insufficient_coverage4/budget_exhausted1/conflicting_evidence1；A 局部 low_reliability22/ambiguous_response22/insufficient_coverage18/other6。
- 细分子类（出现次数）：D1 总体 measured_but_ambiguous2、unknown2；D1 局部 measured_but_ambiguous11、low_response6、high_response_low_reliability2、trufor_pim_conflict1、expert_region_vs_suspected_mismatch1、unknown1；A 总体 measured_but_ambiguous9、probe_visual_conflict2；A 局部 measured_but_ambiguous27、high_response_low_reliability17、low_response14、unknown4、local_expert_visual_conflict2、trufor_pim_conflict1、expert_region_vs_suspected_mismatch1。
- 低响应 vs 低可靠性：D1 低响应条件 1 图、高响应低可靠性 17 图；A 低响应 7 图、高响应低可靠性 78 图；二者分开记录（`low_response_present` / `high_response_low_reliability_present`），不把 PIM 高响应等同可靠性。原始可见 token 的专家“方向相反”冲突 D1/A 均为 0；文本级 TruFor-PIM 冲突各 1；PROBE-视觉冲突 A 2；专家-视觉冲突 A 2。
- 按数据集局部弃权率：D1 AutoSplice 2/12、Columbia 3/12、EditBench 5/12、GenImage 4/12、MNW 3/12；A AutoSplice 11/40、Columbia 2/40、EditBench 7/40、GenImage 10/40、MNW 11/40。
- 按真值/测量状态：所有弃权样本最终均为 `Measured`（无未测量弃权，因为局部/总体工具最终均测；未测的 15 张为明确 Fake/Tampered 结案而非弃权）；无 `unmeasured/measurement_failure/tool_unavailable/format_failure` 主因；A 有 1 张总体 `budget_exhausted` 次级/强制标记（`eb_gen_073_dog_edited`，主因 conflicting_evidence，系统发生但非唯一主因）。剩余可用工具：局部弃权 13/17（D1）与 28/41（A）仍有 PIM 未调用；其余为已调用 PIM 或 PIM 不可再用。

### 4.2 合理性与“过度保守/存在性混淆”

- 按五类评估（局部弃权）：D1 合理弃权10、值得进一步调查4、强证据未采纳3、工程问题0、未知0；A 合理31、值得进一步4、强证据未采纳6、工程0、未知0。总体弃权：D1 合理4/值得2；A 合理6/值得10（全部 measured；总体主因多为 PROBE 中档或视觉冲突）。
- **未编辑局部弃权**（truth Not tampered 但 local Uncertain）：D1 12/42（28.6%；占局部弃权 12/17=70.6%），A 35/140（25.0%；占局部弃权 35/41=85.4%）。这是局部覆盖率/校准的主要损失来源。
- **已充分测量、无明确编辑证据仍过度保守**：`local_conservative_suspected` D1 10/17（且 10/12 未编辑弃权），A 31/41（31/35 未编辑弃权）。
- **“无法确认存在编辑”与“无法确认不存在编辑”混淆的文本线索**：D1 局部 13/17，A 局部 33/41；D1 未编辑局部弃权中 9/12、A 中 29/35 命中。典型原文包括：
  - D1 62b：“无强响应且无具体结构解释，局部编辑判断为 Uncertain”“PIM 尚未测量，无法提供补充证据”。
  - D1 67476 edited：“TruFor 未提供足够强的局部编辑证据，且 PIM 尚未测量，局部编辑判断仍为 Uncertain。”（truth Tampered，属于值得进一步调查）。
  - D1 026 original：“所有候选均被原图内容解释，不支持局部 Tampered……因此局部编辑为 Uncertain。”（合理排除后仍保守）。
  - A `genimage__Real__de2be2cc...`：TruFor c1 0.779/0.413，模型称“无强响应且无具体结构解释，局部编辑判断为 Uncertain”；`VQDM ...00143`：TruFor 0.042 低分、模型称“PIM 尚未测量，但 trufor 的低分已足够支持局部未编辑，无需再调用 PIM”，却仍写 Uncertain。这类是明确逻辑不一致/过度保守，而不是证据真实冲突。
- **弃权属性**：D1 局部 17 全部模型主动、0 系统失败；A 局部 41 全部模型主动、0 系统失败。系统执行异常“发生”但未导致弃权：D1 1 图（Glide 校验反馈后最终明确结案）、A 1 图（`eb_gen_073_dog_edited`，budget_exhausted 次级标记，主因 conflicting_evidence），均正确记 `system_execution_caused_abstention=false`。格式重试 30 图（8+22）最终全部恢复，无 format_failure 主因。
- **卸载到真值的判断**：总体弃权 D1 6 图（truth Real 4/Fake 2）、A 16 图（Real 6/Fake 10）；A 中 10/16 为 worth_further（多为 Fake 但 PROBE 中档/视觉冲突），6 为合理（Real）。局部弃权 truth Tampered 5（D1）/6（A）为漏检风险（worth_further 4/4 + strong 1/2）；truth Not tampered 12/35 中有相当部分合理歧义（高响应中等可靠性），也有 10/31 过度保守。应保留“真实歧义”的 Uncertain 能力，同时减少无证据时的存在性混淆。

## 5. 六.3 局部证据采纳

| 指标 | D1 60 | A 200 |
|---|---|---|
| 强候选存在图数 / 采纳图数 | 16 / 7（43.8%） | 48 / 31（64.6%） |
| 强 TruFor 存在/采纳 | 16 / 7 | 45 / 31 |
| 强 PIM 存在/采纳 | 1 / 1 | 5 / 0 |
| 双专家同区（dual_same_region）存在/采纳 | 1 / 1 | 8 / 1 |
| 高响应低可靠性图数 | 17 | 78 |
| 低响应图数 | 1 | 7 |
| 候选级强候选数/采纳 | 17 / 7 | 53 / 31 |
| 强候选命中真值 mask | 7/17（全部 truth Tampered） | 25/53（全部 truth Tampered） |
| `strong_candidate_not_adopted` finding 数 | 10（候选级） | 22（候选级） |
| 其中候选命中真值 mask | 1/10 | 1/22（合计 2/32） |
| 真编辑（truth Tampered）专家候选命中 mask 图数 | 15/18（83.3%） | 50/60（83.3%） |
| 真编辑专家命中但模型未采纳/定位未命中 | 6 | 21 |
| 最终 suspicious_regions 命中真值 mask（truth Tampered） | 9/18 | 30/60 |
| 局部 FP（truth Not tampered→Tampered） | 3/42（7.1%） | 10/140（7.1%） |
| 局部 FN（truth Tampered→Not tampered） | 3/18 | 19/60 |

注：候选级 `strong_candidate_not_adopted` 共 32 条（D1 10 + A 22），其中仅 2 条强候选 bbox 命中真值 mask（D1 1/10、A 1/22）。大多数强候选不在真实编辑区域，属于生成纹理/水印/自然结构热区，或编辑图上的错定位。

- **强候选未采纳的排除理由（32 finding 主类别，启发式文本归类）**：watermark 15、natural_structure 6、other_non_target 6、generative_texture 3、unexplained_or_vague_exclusion 2。11 条 truth Tampered（其中 5 条最终 local Not tampered、2 条 Uncertain、4 条以其他候选 Tampered），21 条 truth Not tampered（其中 2 条仍最终 Tampered 局部 FP）。因此“未采纳强候选”本身不等于错：多数有明确水印/自然/生成纹理理由；真正需关注的是 2 条模糊排除理由、11 条真编辑未采纳及 2 条 Not tampered 强候选未采纳却仍判 Tampered 的样本。
- **专家定位与模型误读**：真编辑样本中专家候选的定位命中率 D1/A 均 83.3%，但最终定位命中仅 9/18、30/60；专家命中但模型未采纳/定位丢失 D1 6、A 21（其中 A 15 例 final Not tampered、4 Uncertain、1 Tampered 但区域未命中）。这主要是模型证据采纳/解读问题，而非专家定位没找到（尽管专家候选本身有大量非编辑区热区）。
- **局部 FP 来源（D1 3 / A 10）**：
  - D1：SD15（GenImage，生成纹理/边缘，强 TruFor 0.776/0.650 被采纳）、Glide（GenImage，PIM 高响应被动复测引入，见案例）、AutoSplice 51724 authentic（真实镜片反射/卡通影像，TruFor 中等响应 0.715/0.475 被解释为 Tampered）。
  - A：生成纹理 7（EditBench original/GenImage/MNW 等）、水印 1（`eb_gen_017_letter_style_painting__original`，TruFor 强候选命中“Imagen”水印却被判 Tampered）、自然结构 2（GenImage Real 主体/背景边缘）。
  - 共性：TruFor 强/中等热区在 AI 生成纹理、自然主体边缘、水印和反射处仍可触发；PIM 高响应也会在非编辑图引入新 FP（Glide）。这些是专家内在校准局限 + 模型采纳规则共同造成，而非单纯审计问题。

## 6. 六.4 PIM 实际价值

- **共享缓存 vs 实际调用（必须区分）**：
  - 共享缓存中 D1 60/60、A 200/200 均同时存在 TruFor 与 PIM 预计算结果（`shared_cache_both_experts_measured` 100%）；这仅代表离线缓存齐备，**不等于 Agent 实际调用/获得双专家证据**。
  - Agent 实际调用：D1 PIM 7/60、TruFor 60/60、实际双专家 7/60；A PIM 22/200、TruFor 200/200、实际双专家 22/200。
  - PIM 调用角色（§14.171 修复后统一归因）：D1 passive_review 5、post_verdict_review 2（无 proactive/first_call）；A passive_review 12、proactive_review 1、post_verdict_review 9（无 first_call）；请求 bbox 记录 D1 1/7、A 2/22（其余请求 region 未显式给 bbox）。补充历史 §14.155 焦点 8 图全部调用 PIM（proactive_review 5、post_verdict_review 3；显式 requested_bbox 4/8），仅用于验证审计字段可恢复历史事件（含“先 PIM 审查后首次正式 verdict”的阶段分离旧流程），不代表当前 main 行为。
- **实际调用分类（D1 7 + A 22 = 29 次；仅作相关性分类，无充分反事实，不归因因果）**：

| 分类 | D1 | A | 说明 |
|---|---|---|---|
| found_true_edit_region | 1 | 0 | D1 AutoSplice 44747 edited：PIM 候选命中真值 mask，最终 Tampered；TruFor 也命中（非纠正定位） |
| corrected_trufor_localization_error | 0 | 0 | 未观察到“PIM 独有命中且纠正 TruFor 错误定位并最终采纳” |
| effectively_excluded_local_doubt | 0 | 0 | 最终 Not tampered 的 PIM 调用都同时存在与 TruFor 候选重叠（归入 repeated） |
| repeated_existing_evidence | 0 | 7 | PIM 候选与 TruFor 已有候选重叠，未提供新的空间证据 |
| introduced_new_fp | 1 | 0 | D1 Glide：Uncertain→Tampered；truth Not tampered；PIM 高响应被采纳为新局部 FP |
| still_unresolved | 5 | 15 | 调用后仍 Uncertain 或真编辑仍 Not tampered/未解决 |
| undetermined | 0 | 0 | 本轮实际调用无未定 |

  29 次调用中 20 次仍 unresolved、7 次重复已有证据、1 次命中真实编辑区、1 次引入新 FP；PIM 调用样本 truth 分布：D1 7 次中 5 次 Not tampered、2 次 Tampered；A 22 次中 16 次 Not tampered、6 次 Tampered（调用明显偏向不确定/未编辑样本）。不能用调用后标签变化做因果宣称。
- **未调用 PIM 样本的潜在复核价值（只从共享缓存 map 离线分析，不计入实际采纳）**：
  - D1 未调用 PIM 53 图：真编辑且 PIM 缓存 map 命中真值 mask 15/16（93.8%），1 张高响应不在真编辑区，4 张 Not tampered 无高响应；Not tampered 未调用 33 张有高响应（无 mask 判定非目标）。
  - A 未调用 178 图：真编辑缓存命中 48/54（88.9%），5 张高响应不在真编辑区，1 张无高响应；Not tampered 未调用 108 张有高响应、16 张无高响应。
  - 合计真编辑未调用 70 张中缓存 map 命中 63 张（90.0%），提示 PIM 对召回真编辑有潜在价值；但缓存高响应在未编辑图也普遍存在（D1 33 + A 108 有高响应，若无门槛全调会带来可观复核成本/误报风险），且实际调用后采纳率低（20/29 仍 unresolved）。因此建议**定向自主复核**（TruFor 非强但可疑、区域覆盖缺口、强候选被排除后的第二意见等），而不是“全部调用 PIM”或把缓存结果当作已获得证据。

## 7. 六.5 空间引用审计

### 7.1 当前 D1+A（260 图）统计

- 总 finding **41 条**（26 图有 finding），全部 `audit_only`；没有 `clear_fact_error`，状态分布：suspected_issue 36、neutral_fact 3、reasonable_explanation 2。
- 细分：

| finding_code | 状态 | 数量 | 说明/标签关联 |
|---|---|---|---|
| strong_candidate_not_adopted | suspected_issue | 32（D1 10 / A 22） | 强候选未被最终区域采纳；rationale：watermark15、natural6、other6、generative3、vague2；truth Tampered 11 / Not tampered 21；仅 2 候选命中真值 mask，多数属于合理排除/错误热区；5 条 truth Tampered 最终 Not tampered 值得复核。 |
| suspected_region_mismatch | suspected_issue | 3（D1 1 / A 2） | 最终 suspicious_regions 与模型早期 Suspected Region 无交叠；3 条均为 truth Tampered/local Tampered（标签对但定位与自述疑点不一致）。 |
| requested_region_low_independent_high | neutral_fact | 2（D1 1 / A 1） | PIM 请求区低响应/弱高响应占比，但其他区域有独立候选；truth 均 Not tampered、local Uncertain。 |
| requested_region_mixed_independent_candidates | neutral_fact | 1（A 1） | 请求区本身有部分高响应（均值/占比非低）且另有独立候选；不能混为同区支持。 |
| semantic_expansion_explained | reasonable_explanation | 2（A 2） | 最终区域包含候选且有对象/边界等语义扩展说明；允许，不按 bbox 差异判错。 |
| dual_non_strong_same_region_adopted | suspected_issue | 1（A 1） | 两个非强候选同区重叠被共同采纳 Tampered；truth Tampered 但强度依据不足（同区重叠不升级阈值）。 |

- 当前主分支基础引用检查（AD-1 后）未产生 clear_fact_error；空间审计主要捕捉“疑似过度引用/强度升级/定位与自述疑点不一致”，需与合理语义扩展、强候选合理排除区分。未修改任何 bbox/标签/报告。
- 历史补充 8 图（§14.155）：10 条 finding，其中 `strong_candidate_not_adopted` 3、`requested_region_low_independent_high` 2、`suspected_region_mismatch` 1、`requested_region_mixed_independent_candidates` 1、`dual_non_strong_same_region_adopted` 1、`semantic_expansion_explained` 1、`low_response_in_claimed_region` 1；状态 suspected_issue 6、neutral_fact 3、reasonable_explanation 1。历史案例验证了审计能抓出“请求区低响应被写成双专家高可靠”“最终区与原视点错位”“双非强同区升级”“水印强候选排除”等。

### 7.2 代表案例摘要（完整原文对照见 `case_study.md`）

- **67476 edited**：当前 D1 Fake/Uncertain（TruFor 0.750/0.414 非强，PIM 未测）；历史 §14.155 Fake/Tampered，引用“TruFor c1 0.750/0.414 与 PIM c2 0.850 重叠 IoU 0.228 互为支持”→ 审计 `dual_non_strong_same_region_adopted`（非强不因重叠升级）+ `requested_region_mixed_independent_candidates`；真值 Tampered 结果正确但强度表述过度。
- **9e37**：历史首调 TruFor、未调 PROBE，最终 Fake/Tampered（truth Real/Not tampered 双错）；最终 bbox [141,634,628,892] 与模型 Suspected Region [580,130,900,550] IoU=0，PIM 请求区 mean 0.0019/high=0 而独立高响应在 [141,634,628,896] → `suspected_region_mismatch` + `requested_region_low_independent_high`；当前 D1 已改为 Real/Not tampered（无 finding）。
- **026 original**：当前 D1 Fake/Uncertain（强候选 c2 0.889/0.656 位于 Imagen 水印被正确排除，但仍 Uncertain）；历史 Fake/Tampered 局部 FP：声称 TruFor/PIM 均在鸟区高可靠，实测 PIM 请求区 mean 0.086/高响应 4.9%，独立候选 c4 在其他区，最终区域 [280,150,730,580] 包含 c4/c3 → `low_response_in_claimed_region`、`requested_region_low_independent_high`，同时 `semantic_expansion_explained`（合理扩展，与错误引用并存）。
- **Glide**：当前 D1 Fake/Tampered（truth Fake/Not tampered，局部 FP=§14.169 AH-1）：PIM 被动复测后 Uncertain→Tampered，引用 PIM 高响应“与原图完全吻合、无结构可解释”，PIM 无可靠性图；`introduced_new_fp`。历史 §14.155 Uncertain/Uncertain，PIM 0.838<0.90 强档未升级。验证“PIM 高响应被当作强证据”的风险。
- **SD15 / 62b / 026 edited**：详见 `case_study.md`，分别展示强 TruFor 在生成边缘的 FP、双专家同区非强仍 Uncertain 的保守、水印强候选排除与真编辑附近强候选的边界。

## 8. 七 问题清单（按影响样本数/检测效果/修复成本排序）

> 影响样本数来自 D1 60 + A 200（260 图）的离线审计；单独标注补充历史 8 图证据。

### A. 确定性工程问题（优先、低成本）

| 优先级 | 问题 | 影响样本 | 检测效果 | 修复成本 | 证据 |
|---|---|---|---|---|---|
| A1 | first_tool=TruFor 后从未调用 PROBE，局部 Tampered 直接强制总体 Fake，全局真伪未测 | **15/260**（D1 4/60，A 11/200；全部是 trufor-first） | 高：造成未测全局的结案；D1 1 例真实 FP（autosplice 51724），历史 9e37 双错 | 低（首调/覆盖门禁/提示与实际调用约束） | 报告 §3.1；`investigation_per_image.csv` `global_status_detail`；历史 9e37 |
| A2 | 审计落盘重复体积：`investigation_state.events` 与顶层 `investigation_events`/`first_verdict_attempt` 重复保存；单记录约 +140KB（+41%） | 260/260 未来记录 | 中（仅存储/序列化成本，不影响推理） | 低（紧凑 schema/单份事件/按需落盘） | §1.2 实测；D1 8.39MB+A 28.24MB |
| A3 | 局部弃权时仍有未调用 PIM 可用（审计状态显示可用），但模型未调用也未明确解释 | **41/58** 局部弃权（D1 13/17，A 28/41） | 中：潜在复核机会；同时可能引入 FP（Glide） | 低-中（若只做可见状态/提示） | §4.1；`local_remaining_tools` |
| A4 | 格式重试 30/260（D1 8、A 22）但最终全部恢复；无工具失败/不可用；审计零错误 | 30/260 发生，0 最终失败 | 低（当前已被格式修复/反馈吸收） | 低（维持） | §3.2；`format_retries`；`system_execution_caused=0` |
| A5 | 预算/校验类反馈：A 1 张总体 budget_exhausted 与冲突并存；D1 Glide 校验反馈后解决 | 2/260 发生，0 系统导致弃权 | 低 | 低（保持只记录，不强制） | §4.2；`system_execution_occurred_n=1` each |

### B. Prompt / 证据投递优化（中成本、需下一轮评测）

| 优先级 | 问题 | 影响样本 | 检测效果 | 修复成本 | 证据 |
|---|---|---|---|---|---|
| B1 | 测量完成后无强证据仍写 Uncertain，混淆“无法确认存在编辑”与“无法确认不存在” | 局部弃权 **58**（D1 17、A 41）；conservative 41（D1 10、A 31）；conflation 文本线索 46（D1 13、A 33）；未编辑局部弃权 47（D1 12、A 35） | 高：直接影响局部准确率/覆盖率（D1 局部弃权 28.3%，A 20.5%，且未编辑占多数） | 中（可见调查状态+结案依据提示，需下一轮 A/B 评测） | §4.2；`abstention_reasons.csv`；典型 62b、026 original |
| B2 | 已测但未调用 PIM/未利用 PIM 复核；PIM 调用主要为被动且重复/仍未解决 | 实际调用 29（D1 7、A 22）：unresolved 20、repeated 7、found 1、new FP 1；未调用真编辑缓存命中 63/70 | 中高：真编辑召回潜力大；但无门槛全调用会增 FP/成本 | 中（可见“剩余工具/区域覆盖缺口”+定向复核规则，需要评测与反事实对照） | §6；`pim_contribution.csv` |
| B3 | 强候选被排除/未采纳缺少明确可核对理由；部分强候选未采纳造成漏检或与最终 Tampered 不一致 | 32 finding（D1 10、A 22）：watermark15、natural6、other6、generative3、vague2；truth Tampered 11；仅 2 命中真值 mask | 中：多数是合理排除；2 条模糊 + 11 条真编辑未采纳（5 条最终 Not tampered）值得优化 | 中（可见 strength_basis/排除依据检查；不强制标签） | §5；`spatial_citation_audit.csv` |
| B4 | 空间引用混用：请求区低响应 vs 独立候选、双非强同区、最终区域与自述 Suspected Region 错位 | 当前 D1+A 41 finding（suspected 36/neutral3/explained2）：strong32、suspected mismatch3、requested low2、mixed1、dual1、semantic2；历史 8 图 10 finding | 中：当前无 clear_fact_error，但历史 026 original/67476/9e37 可致标签/定位错；当前 3 条 mismatch 真编辑定位不一致 | 中-低（prompt 可见空间事实+引用约束；本轮仅审计） | §7；`case_study.md` |
| B5 | 总体 PROBE 中档/视觉冲突时模型弃权，难以从证据区分“合理不确定”与“应继续调查” | 总体弃权 22（D1 6、A 16）；其中 reasonable 10、worth_further 12 | 中：A Fake 弃权 10/16 可挽回，但真实歧义需保留 | 中（可见证据带/冲突提示+结案规则，不强制） | §4.2 |

### C. SFT（数据/训练，中高成本）

| 优先级 | 问题 | 影响样本 | 检测效果 | 修复成本 | 证据 |
|---|---|---|---|---|---|
| C1 | 局部结案过度保守/存在性混淆：已测无强证据仍 Uncertain；“PIM 尚未测量”作为继续 Uncertain 的理由 | 58 局部弃权中的保守子集 41（D1 10、A 31）；文本线索 46 | 高：能显著减少局部无意义 Uncertain（尤其 truth Not tampered） | 中高（需要带可见状态与正确结案依据的 SFT/偏好样本） | §4.2；`abstention_reasons.csv`；62b、026 original |
| C2 | 局部强证据采纳/排除规则不稳定：同样强 TruFor 有采纳（SD15 当前 FP）与不采纳（026 original 当前合理排除），双非强同区被历史采纳、当前 PIM 引入 FP | 强候选图 16+48；局部 FP 13；强未采纳 finding32；真编辑命中未采纳 27（D1 6+A 21） | 高：直接关系局部 FP/FN | 中高（难例 SFT：生成纹理/水印/语义扩展/双非强/强未采纳） | §5、`case_study.md` |
| C3 | PIM 高响应误用：无可靠性图仍将 PIM 高响应作为独立强证据，或把 PIM 未复现当作否定强候选 | 实际 PIM 调用 29；PIM strong present 6（D1 1/A 5，采纳 D1 1/A 0）；Glide FP | 中：影响少量但高风险样本 | 中高（SFT 中加入 PIM 语义/可靠性缺失/复核条件样例） | §6、Glide/SD15/62b |

### D. 专家内在能力局限（阈值/模型能力，非 prompt 单独可解）

| 优先级 | 问题 | 影响样本 | 检测效果 | 修复成本 | 证据 |
|---|---|---|---|---|---|
| D1 | TruFor 生成纹理/水印/自然结构热区造成局部 FP；强候选精确率有限 | 局部 FP 13（D1 3、A 10）；强候选命中真值 mask 32/70（D1 7/17、A 25/53）；32 强未采纳中多数为水印/自然/生成纹理 | 高：局部 FP 主要来源之一 | 高（需专家阈值/校准/外部证据，不是本轮范围） | §5；`evidence_adoption_candidates.csv` |
| D2 | TruFor 对真实编辑定位仍有漏检/误定位；专家候选命中但最终定位未命中常见 | truth Tampered 78 图中专家候选命中 65（83.3%），最终区域命中 39（50%）；A FN 19/60 | 中高：定位/召回上限 | 高（专家能力/校准/融合） | §5；`local_outcome_basis` |
| D3 | PROBE 中档/方向与视觉冲突导致整体不确定/FP | 总体 FP 10（D1 2、A 8）；总体弃权 22；历史 67476 authentic 等 | 中高：整体准确率上限 | 高（校准/阈值/证据融合） | §2、案例 |

### E. 合理不确定性——保留弃权能力

| 优先级 | 问题 | 影响样本 | 检测效果 | 修复成本 | 证据 |
|---|---|---|---|---|---|
| E1 | 真歧义局部响应（高响应中等可靠性、自然/生成边界）应保留 Uncertain | D1 局部合理弃权10（其中未编辑10含部分真歧义）; A 合理31；truth Tampered 但专家响应弱（如 67476 当前、62b） | 不可用“全部改 Not tampered”一刀切；保留可避免错误 Tampered | 低（保留策略，配合 B1/C1 精确区分） | §4.2；67476/62b |
| E2 | 总体 PROBE 中间档/证据冲突真实存在 | 总体合理弃权 D1 4、A 6；A 6/16；预算/冲突案例 1 | 保留总体 Uncertain 能力，避免假确定 | 低（维持） | §4.2；`overall_assessment` |

## 9. 下一轮优先级建议（结论性排序）

1. **A1 首调/全局测量门禁**（确定性工程，最低成本、高收益）：优先修复 first_tool=TruFor 路径不测 PROBE 即结案（15/260；D1 1 FP，历史 9e37 双错）；可用可见状态/执行覆盖检查确保“局部 Tampered⇒总体 Fake”前总体 target 已有有效测量或明确记录未测原因。无需改专家阈值。
2. **B1+C1 局部结案决策优化（可见调查状态/弃权依据，先 prompt/状态可见，后 SFT）**：直面 58 局部弃权、41 conservative、47 未编辑局部弃权，以及“无法确认存在≠无法确认不存在”的文本/行为；这是局部准确率/覆盖率与用户体验最大收益点，但必须通过下一轮对照评测验证，不能把 Uncertain 一律压成 Not tampered（保留 E1）。
3. **B2+C3 PIM 定向自主复核**：先解决“已测 TruFor 后是否/何时需要 PIM”的可见决策依据；未调用真编辑缓存命中 63/70 说明召回潜力大，但实际调用 20/29 仍 unresolved、1 新 FP，必须设计门槛（强候选未采纳/请求区覆盖缺口/冲突）并做反事实对照，避免把共享缓存结果当作实际证据。
4. **B4/A 空间引用可见事实与引用约束**：把结构化的请求区实测、独立候选、双专家同区强度、语义扩展锚点作为模型可见的“证据事实卡”（不是审计原文），修复历史 026 original/67476/9e37 类混引；当前主分支 clear_fact_error 已少，可排在局部结案之后。
5. **SFT 难例与专家校准（C2/C3/D1/D2）**：在 B/A 小规模评测证实规则收益后，再冻结 SFT 数据（覆盖生成纹理/水印/翻译扩展/双非强/PIM 无可靠性/强候选排除）；专家阈值/校准作为长期项，不在 §14.170 实施。
6. **总体 PROBE 校准/融合（D3/E2）**：保留合理 Uncertain，同时针对总体中档/FP 做校准实验；与局部优化分开评估，避免混淆指标。

## 10. 未来“审计信息→模型可见调查状态/结案依据”设计（仅设计，本轮不实现）

目标：只把少量、稳定、可核对的**调查状态/证据条件**放入模型可见上下文，不暴露原始审计 JSON，不让审计参与控制器强制决策；默认关闭、可回滚、可单测验证标签/调用不变。

1. **可见状态块（每轮或结案前注入，紧凑文本）**：
   - 两目标分别：`status`（unmeasured/measured/measurement_failure/tool_unavailable）、已测工具与 evidence_id、未测/剩余可用工具、最近工具反馈摘要；`evidence_sufficiency` 永远显示 unknown（不伪造）。
   - 候选摘要：`candidate_id / 归属专家 / bbox / mean_response / reliability（仅 TruFor；PIM 显示“无可靠性图”）/ strength_basis（强/非强原因）`；请求区测量单独列出 `requested_bbox / mean_response / high_response_fraction / same_region_support` 与独立候选 ID/bbox，明确“请求区低 ≠ 独立候选低”。
   - 结案依据提示（不是强制规则）：`unmeasured target with available tool -> 先补测或说明原因`；`measured + 无强/已合理解释 -> 允许 Not tampered`；`强候选未采纳 -> 必须给出可核对排除类别（水印/自然结构/语义扩展/不覆盖）`；`同区重叠不改变 strength_basis`；`局部 Tampered 不自动替代整体测量`；`证据冲突/真歧义 -> Uncertain`。
2. **受控输入范围**：仅将预定义字段（白名单、限长）渲染成模板；不将完整 `investigation_events`、原始模型文本或审计 finding 列表全量注入；不注入真值/mask。
3. **与控制器关系**：状态块只读展示；结案门禁仍用现有确定性规则；审计字段仍独立保存，若未来验证通过可作为控制器的“可见状态”计算来源，但需单独立项与 A/B 评测，本轮不改。
4. **评测方案（下一轮）**：D1/A 或新独立小集对照：关闭 vs 开启状态块；指标分开报告整体/局部准确率、弃权率、FP/FN、首调/调用次数、平均轮次、token/时延；检查审计/标签不变性、提示注入安全、无真值泄漏；重点观察 15/260 全局未测、58 局部弃权、41 conservative、PIM 未调用子集。
5. **风险与回退**：状态块过长会增加预填充/轮次成本（当前新增审计约 140KB/图不可直接塞入提示；可见渲染应压到 <1-2KB/轮并缓存）；PIM 无可靠性、专家阈值边界必须明确措辞，避免把“非强”变成“强”；默认 feature flag off，异常/超时回退到现状。

## 11. 交付物与复现

- 实验目录 `sft_data/investigation_audit_14170_20261222/`：
  - `D1_60/`、`A_200/`：`audit_records.jsonl`（逐图完整审计）、`investigation_per_image.csv`、`abstention_reasons.csv`、`abstention_summary.csv`、`spatial_citation_audit.csv`、`evidence_adoption.csv`、`evidence_adoption_candidates.csv`、`pim_contribution.csv`、`summary.json`。
  - 根目录：合并 D1+A 的 `investigation_per_image.csv`、`abstention_reasons.csv`、`abstention_summary.csv`、`spatial_citation_audit.csv`、`evidence_adoption.csv`、`evidence_adoption_candidates.csv`、`pim_contribution.csv`、`combined_summary.json`、`validation_checks.json`、`provenance.json`、`run_meta.json`、`case_study.md`、本报告。
  - `supplement_14155/`：8 个焦点历史样本 `records_8.json`、原始 `traces/`、逐图审计 JSONL 与同结构 CSV。
  - `implementation/`：4 个状态/弃权/空间/审计模块、测试与离线脚本快照、controller/record 集成补丁。
- 复现命令（离线、无 GPU）：
  - `python scripts/analyze_investigation_audit_14170.py`
  - `python scripts/validate_investigation_audit_14170.py`
  - `python -m pytest -q tests/test_investigation_audit_14170.py`
- 测试：专项 `pytest -q tests/test_investigation_audit_14170.py` **8 passed**；全量 `pytest -q` **2025 passed, 6 skipped, 2 warnings in 83.95s**（退出码 0；基线 2017 + 新增 8；实验目录实现快照中的测试以 `.py.snapshot` 保存避免重复收集）。
- 源码与结果提交/推送在分支 `codex/deep-investigation-audit`；未合并 main；未修改 fast/deep 策略；未启用阶段分离；未新增模型反馈/评测/SFT/新200图。
