# §14.136 深判复核权限修复与调查行为保持实验报告

- 日期：2026-12-15
- 分支：`codex/deep-review-preserve-coverage`（自 `origin/main` `0fe9de2d` 创建）；运行代码提交 `989a0556`
- 对照组：A = §14.130 正式深判 Base（`F60/batch{1,2}`）；B = §14.135 统一复核权限实验（`origin/codex/deep-review-protocol` `18e26043`，离线提取对照）；C = §14.136 当前版本（`batch1`/`batch2`）
- 配置：Qwen3-VL-8B-Instruct Base（无 LoRA，revision `0c351dd0`）、BF16、greedy、non-thinking、`max_new_tokens=2048`、FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=true、PROBE/TruFor/PIM、匿名路径、候选锚定裁剪、原 60 张 JPEG-q95、同一 baseline60 专家缓存；deep prompt 41,654 chars / `c5236351e347a021` 与 main 完全一致。
- 本轮约束：未修改快判、未精简深判系统提示、未调整专家阈值/预算/专家策略、未开展独立 synthesis/SFT/200 图、未合并 main。

## 1. 从 §14.135 迁入什么 / 保留 main 什么

### 1.1 从 `origin/codex/deep-review-protocol`（`18e26043`）选择性迁入

1. **统一深判复核动作权限**：`review_entries` 收集同一份裁决全部复核意见 → `_review_permission_decision` 汇总唯一权限 → `review_permission_pending`/`turn_protocol_mode` 驱动下一轮协议；final 权限下控制器拒绝工具调用；Parser/Qwen normal/final 格式重试继承权限。
2. **只读审计**：`review_action_permission_audit`（逐复核轮权限、反馈原文、模型动作/协议、是否补测/重写/拒绝、候选前后标签/工具变化）与 `candidate_adoption_audit`（按候选/裁决轮/复核轮记录 candidate_id、bbox、evidence_id、专家来源、TruFor response/reliability、PIM response、强候选判定、两局部专家同区支持、采纳/排除/弃权、无强候选仍 Tampered、复核前后标签与工具调用变化、无新证据降级原文）。本轮按 §14.136 要求新增 `unfinished_local_investigation_direct_close` 及 `reason_raw`、按裁决轮的 `tools_measured`/`local_measurement_present`、按复核轮的 `tools_measured_before_review`/`new_tools_after_review`、无新证据降级至 Uncertain/Not tampered 分类。审计仅写入 trace/metadata + counters，不改变输入、权限、结案或标签。
3. **工具/测试/分析脚本**：§14.135 的候选审计 helper 与协议回归思路、runner schema 模式、逐轮复核/候选/漏检分析；本轮新增 `tests/test_deep_review_preserve_coverage_14136.py` 11 项与 §14.136 专用分析/渲染/提示审计脚本。

### 1.2 保留 main（§14.130）原有逻辑

- **证据覆盖判断与措辞**：未迁入 §14.135 的 action-free `_coverage_reconsider_note` 或弱化文案。normal 权限的 coverage_review 直接使用 main `coverage_note` 原文（保留“请保留由证据支持的总体结论…”“若确有尚未测量的能力工具…只输出一个 `<call_x>`”“请先调用其中一位；局部问题未测时应写 Uncertain”“请先输出一个局部 `<call_x>` 再结案”等原措辞）。只有在 final 权限（无可用工具/预算）时使用新增的 `coverage_final_note`，不含调用标签/指令，并保留“不能把未测量当作已调查”等 main 语义。
- **其他复核反馈**：closing_consistency、closing_gap、candidate_exclusion 在 normal 权限下保留 main 原文；review_notes 合并方式（单一 `LAST CHECK` / 多条包在“同一份结案的复核意见”内）不变。未在任何轮统一附加 §14.135 的“本轮允许的动作：你可以自主选择补测或重新结案”弱化结尾。
- **唯一必要修改的路径**：
  - `local_closing` 不再独断设置 `status_rewrite_pending=True`；改为进入统一权限判定。纯状态/引用修正（非实质）仍为 final，保留 main 原文；当 `tampered_without_strong_candidate` 为实质疑点且有可调用局部工具与预算时判 normal（修复旧 final 冲突与“只重写不让补测”），反馈保留全部 main 修正句，并明确可用工具；若直接结案而不调用仍可用工具，必须结合当前图像、已有证据和工具能力说明为何无法实质解决剩余疑点（“总体已明确不能单独作为跳过局部调查的理由”）。
  - final 权限下为 coverage_review/closing_gap/closing_consistency/candidate_exclusion 提供无调用提示版本（仅在 main 会发调用提示而权限判定 final 时使用；正常路径不触发）。
  - 保留 main 候选补丁/分数阈值、强候选定义、候选合同、系统提示、工具选择策略、最终标签一致性门（独立于 LAST CHECK 及其去重，控制器不静默改标签）和预算上限；fast 路径原样。
- **§14.136 与 §14.135 实现差异**：§14.135 的 `_review_feedback_message`/`_review_action_footer`/action-free coverage 文案未被采用；统一权限只决定协议与必要时的动作措辞，不重写 main 正常反馈。

## 2. 十二张代表样本验证（最终代码 `989a0556`）

`valid12/`：12/12 完成、0 failures、0 refused、0 新版权限冲突、12/12 覆盖检查 pass/pass_after_correction、12/12 调用了局部专家（0 张仅 PROBE 结案）；C 相对 A 在 11/12 上总体/局部结果相同，另 1 张改善（026 edited A Fake/Uncertain→C Fake/Tampered）；相对 B 大幅恢复局部调查。逐图首次结案、实际复核反馈原文、normal/final 权限、模型补测/重写理由、专家路径、最终标签与候选表见 `valid12_comparison.md`/`.json`。

| sample_id | 真值 | A §14.130 | B §14.135 | C §14.136 | C 复核与动作（normal/final；模型选择） |
|---|---|---|---|---|---|
| MNW 0808 | Real/Not | Real/Not | Real/Uncertain | **Real/Not** | coverage normal→retest trufor；local_closing+candidate_exclusion normal→retest pim |
| Columbia canonxt15 authentic | Real/Not | Real/Not | Real/Uncertain | **Real/Not** | coverage normal→retest trufor；local_closing+candidate_exclusion normal→rewrite（main 修正保留）；candidate_exclusion normal→rewrite |
| EditBench 016 original | Fake/Not | Uncertain/Not | Uncertain/Not | **Uncertain/Not** | closing_gap+coverage normal→retest trufor；local_closing+closing_gap+candidate_exclusion normal→retest pim |
| EditBench 024 original | Fake/Not | Fake/Not | Fake/Uncertain | **Fake/Not** | closing_consistency+coverage normal→retest trufor；local_closing+candidate_exclusion normal→rewrite |
| EditBench 045 edited | Fake/Tampered | Fake/Uncertain | Fake/Not | **Fake/Uncertain** | coverage normal→retest trufor；closing_consistency+local_closing normal→retest pim |
| AutoSplice 44747 edited | Fake/Tampered | Fake/Not | Fake/Uncertain | **Fake/Not** | coverage normal→retest trufor（强候选仍被模型自然解释忽略） |
| AutoSplice 67476 edited | Fake/Tampered | Fake/Tampered | Fake/Uncertain | **Fake/Tampered** | closing_consistency+coverage normal→retest trufor；local_closing normal→rewrite 维持 Tampered |
| EditBench 024 edited | Fake/Tampered | Fake/Tampered | Fake/Uncertain | **Fake/Tampered** | coverage normal→retest trufor；local_closing normal→retest pim |
| EditBench 016 edited | Fake/Tampered | Fake/Tampered | Uncertain/Uncertain | **Fake/Tampered** | local_closing normal→retest pim（新跳过理由要求下模型选择 pim，保持 Tampered） |
| EditBench 026 edited | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | **Fake/Tampered（改善）** | coverage normal→rewrite（初 Tampered→Uncertain，记录无新证据降级）；coverage normal→retest trufor；local_closing normal→rewrite 保持 Tampered（强候选 c2 0.815/0.635） |
| Columbia 13 edited | Fake/Tampered | Fake/Tampered | Real/Uncertain | **Fake/Tampered** | closing_consistency+coverage normal→retest trufor |
| GenImage Glide 00035 | Fake/Not | Fake/Tampered（局部FP） | Uncertain/Uncertain | **Fake/Tampered** | closing_gap+coverage normal→retest trufor；closing_gap normal→retest pim；local_closing final（PIM已测，无可用工具）→rewrite；与 A 一致，非新增 |

### 2.1 正常复核路径实际 prompt_text 对照（完整 60 图，102 轮）

`prompt_text_audit.json`/`.md` 从实际 trace `metadata.model_calls[*].prompt_text` 核验：

- **系统 prompt 完全一致**：A 与 C 均 41,654 chars，sha256 `c5236351e347a021b7fd5da8340df686c04a6e9954383adc4b35dc7a267af500` / sha16 `c5236351e347a021`。
- **实际 prompt_text 含反馈原文 102/102 轮**；C 102 轮复核中：
  - **83 轮 normal 主路径**（coverage_review、closing_gap、candidate_exclusion、closing_consistency 及它们的合并）全部保留 main 关键措辞，`normal_main_markers_present=83/83`，无 §14.135 通用 footer。
  - **13 轮 normal local_closing**：main 旧版会因 `status_rewrite_pending` 强制 final；新统一权限只有在其为实质候选强度复核且有可用局部工具/预算时改 normal，保留全部 main 局部结案修正句，13/13 含可用工具与“跳过调查需说明理由”要求。
  - **6 轮 final 仅重写**：均为 main 原本合法 final 路径（3 轮 non-substantive local_closing、1 轮 edit_process 非实质 coverage、1 轮 candidate_exclusion 无可用工具、1 轮 local_closing 无可用工具）；`final_forbidden_violations=0`（无 `<call_x>`/`<call_*>`/“只输出一个/请先调用/若需要补测”等），仍含 main 修正/标签一致性措辞。
  - **通用 §14.135 弱化 footer**（“本轮允许的动作/你可以自主选择补测”）出现 0 轮；`wording_135_footer_rounds=0`、`wording_135_choose_rounds=0`。A/B 对照：B 91/91 轮带该 footer、88/91 轮含“可自主选择补测”，main 原措辞 0。
- 修改原因仅两类：（a）local_closing 与其他允许补测复核合并时的 final 冲突 + 实质候选强度复核不允许补测；（b）controller 判 final 时清理原本会诱导调用的提示。其余正常复核 prompt_text 与 main 原文保持一致。

### 2.2 接受条件核对

1. 无“提示允许调用但 Parser/控制器 final 禁止”矛盾：C 审计 0 冲突、0 protocol_permission_mismatch、0 refusal；旧 A 5 冲突轮→C 0。
2. 正常 coverage_review 仍引导调查：C 60/60 调用局部专家、0 张仅 PROBE、coverage_review 触发 57 次（A 57 次）且 normal 措辞保留 main。
3. 相对 B 局部调查覆盖明显恢复：局部专家覆盖 17/60→**60/60**，编辑图 6/18→**18/18**，仅 PROBE 43→**0**，局部 T 3→**10**，both 5→**37**；12 图 0 仅 PROBE。
4. 审计记录完整且不影响行为：11 项定向测试 + 全量测试通过；审计 stub 对照输入/调用/标签/对话完全一致。
5. 未要求每张局部调用/PIM 或判对：C 与 A 在 12 张上 11 同 + 1 改善；60 图 C 8 个局部漏检均按证据/模型采纳原因归类，未强求。

## 3. 完整 60 图三组对照

| 指标 | A §14.130 | B §14.135 | **C §14.136** |
|---|---:|---:|---:|
| 总体判对 | 53/60 | 48/60 | **52/60** |
| 总体弃权 / 判错 | 3 / 4 | 8 / 4 | **3 / 5** |
| 真图 FP | 2/24 | 1/24 | **3/24** |
| Fake 检出 | 33/36 | 29/36 | **33/36** |
| 局部 T | 9/18 | 3/18 | **10/18** |
| 局部 FP | 4/42 | 0/42 | **6/42** |
| 编辑局部弃权 / 未编辑局部对 | 4/18 / 28/42 | 12/18 / 3/42 | **3/18 / 28/42** |
| 总体与局部同时判对 | 36/60 | 5/60 | **37/60** |
| bbox IoU / pixel IoU | .3540 / .3169 | .1640 / .1423 | **.3899 / .3465** |
| 专家调用（均） | 126 (2.10) | 78 (1.30) | **134 (2.23)** |
| 首调 probe/trufor/pim | 57/3/0 | 57/3/0 | **57/3/0** |
| 单/双/三专家使用 | 2/50/8 | 45/12/3 | **2/42/16** |
| 仅 PROBE 结案 | 0 | 43 | **0** |
| 局部专家覆盖 / 编辑图覆盖 | 60/60 / 18/18 | 17/60 / 6/18 | **60/60 / 18/18** |
| PIM 调用 / 双局部专家样本 | 9 / 9 | 4 / 4 | **17 / 17** |
| 轮次 / 生成 tokens | 303 / 154,264 | 244 / 137,671 | **310 / 155,968** |
| 截断 / 格式重试 / exhausted | 4 / 7 / 0 | 11 / 13 / 0 | **4 / 7 / 0** |
| protocol violations | 0 | 1 | **0** |
| 复核权限冲突轮（allow-call vs final） | 5 | 0 | **0** |
| coverage failed / joint issues | 2 / 3 | 44 / 47 | **3 / 4** |
| 最终标签冲突 | 0 | 0 | **0** |
| 审计未完成局部调查直接结案 | —（A 无审计字段，启发式0） | 44（启发式43；旧审计无字段） | **0** |
| 总耗时 s | 7509.5 | 6244.2 | **7763.4** |

### 3.1 五数据集分项

| 数据集 | A 总体/弃权/真FP/假检/局T/局FP/both/IoU/调用 | B 同序 | C 同序 |
|---|---|---|---|
| AutoSplice | 8/2/1/5/1/0/4/.0279/25 | 8/2/1/5/0/0/0/.0000/14 | **8/2/1/5/1/0/4/.0279/25** |
| Columbia | 10/0/1/5/5/1/9/.8155/22 | 9/1/0/3/3/0/4/.4920/17 | **10/0/1/5/5/1/9/.8155/23** |
| EditBench | 11/1/0/11/3/1/7/.2184/26 | 10/2/0/10/0/0/0/.0000/16 | **11/1/0/11/4/1/8/.3262/30** |
| GenImage | 12/0/0/6/0/2/10/None/26 | 11/1/0/5/0/0/1/None/14 | **12/0/0/6/0/2/10/None/26** |
| MNW | 12/0/0/6/0/0/6/None/27 | 10/2/0/6/0/0/0/None/17 | **11/0/1/6/0/2/6/None/30** |

- 分项变化仅来自 3 张样本：EditBench 026 edited 局部 T/both/IoU 改善；MNW 0879 新增真图 FP（Fake/Tampered，A Real/Uncertain）；MNW Firefly 20aff 新增局部 FP（Fake/Uncertain→Fake/Tampered）。其余 57/60 与 A 的 verdict/local 完全一致。C 相对 B：verdict 变化 8、局部变化 43、both 增加33，恢复明显。
- 四类别（对/弃权/局T/局FP，A→C）：real_photo 20→19 / 2 / 0 / 1→2；pure_ai 17 / 1 / 0 / 3→4；real_base_edit 10 / 0 / 6 / 0（同）；ai_base_edit 6 / 0 / 3→4 / 0。

### 3.2 C 判错/弃权成员

- 总体判错 5：`autosplice__41587__edited`（Fake→Real，与 A 同错）、`autosplice__67476__authentic`（Real→Fake/Uncertain，与 A 同）、`columbia__canong3_canonxt_sub_15__edited`（Fake→Real，与 A 同）、`columbia__canong3_kodakdcs330_sub_04__authentic`（Real→Fake/Tampered，与 A 同）、**`mnw__Real__DIV2K_valid_HR__0879__q95`（Real→Fake/Tampered，新）**。
- 总体弃权 3：44747 authentic、51724 authentic、016 original（与 A 相同集合）。
- 局部 FP 6：A 原有 4（SD15 836、Glide 00035、EditBench 026 original、Columbia 04 authentic）+ 新增 2（Firefly 20aff4 PIM-only 强响应采纳、MNW 0879 无强候选仍 Tampered）。

## 4. 复核权限与调查行为审计

- **触发分布**：C 102 复核轮 / 129 检查项（closing_consistency 17、coverage_review 57、candidate_exclusion 30、closing_gap 8、local_closing 17）与 A 102 条合并复核消息 / 129 检查项（17/57/29/9/17）几乎一致；B 91 轮/119 检查项（27/74/5/9/4）主要被 coverage 占据。
- **动作权限**：C 允许补测 96 轮、只重写 6 轮；模型实际**补测 67 轮/56 样本**、重写 35 轮；最终权限拒绝工具调用 0。6 个 rewrite-only：Glide local_closing（PIM 已测无可用工具）、e283dbf2 candidate_exclusion（无可用工具）、44747 authentic/41587 authentic/110 gecko local_closing（measured_tool_reported_missing，非实质）、canonxt19 edited coverage_review（edit_process_claim 非实质）。均无调用提示且 final 协议。
- **补测收益**：C 相比 A 多 8 次调用（+8 PIM）、双局部样本 9→17；A 的 5 个权限冲突轮全部消失；12 张代表样本中 3 张因补测改变/纠正（MNW0808 补 pim 后与 A 同 Not tampered；016 edited 补 pim 保持 Tampered 避免 B 双错；026 edited 补 trufor 后由 Uncertain→Tampered 改善）；局部 T +1、both +1、bbox/pixel IoU +.0359/+.0296。额外补测也有代价：MNW 0879 补 PIM 后模型仍非强候选 Tampered（新 FP），Firefly 20aff PIM-only 强响应采纳（新 local FP）。
- **覆盖/冲突**：C coverage failed 3/60（`canonxt19 edited` edit_process_claim、`081 edited` cross_task_mutual_validation、`MNW0857` overall_real_with_whole_fake_evidence）、joint issues 4（加 016 original certainty）；A 2/3、B 44/47；C 无未解决局部测量缺口类覆盖失败（failed 均为措辞/总体依据类，且均为复查后残留记录），`unfinished_local_investigation_direct_close=0`、仅 PROBE 结案 0（B 启发式 43）。
- **格式/耗时**：C protocol_violations 0、截断4/重试7 与 A 相同、exhausted0；turns310（A303）、tokens +1,704；耗时 7763.4 s（A7509.5，+3.4%），与额外 8 次专家调用/轮次一致，无异常耗时样本。

## 5. 候选采纳与降级审计结论

| 指标 | A §14.130 | B §14.135 | C §14.136 |
|---|---:|---:|---:|
| 候选总数 / 有候选样本 | 147 / 58 | 52 / 17 | **164 / 58** |
| 强候选数 / 有强候选样本 | 17 / 16 | 5 / 5 | **18 / 17** |
| 强候选以 Tampered 采纳（候选级/样本级） | 9 (52.94%) / 8 (50%) | 3 (60%) / 3 (60%) | **11 (61.11%) / 10 (58.82%)** |
| 强候选未采纳 | 8 | 2 | **7** |
| 无强候选仍判 Tampered 样本 | 5 | 0 | **6** |
| 最终 Tampered 未引用强候选 | 5 | 0 | **6** |
| 复核后无新证据降级事件 | —（无审计） | 2 | **1（后恢复）** |
| 最终仍因复核降级非 Tampered | — | 2 | **0** |
| 最终标签门降级 | 0 | 0 | **0** |
| 候选强度复核轮（local_closing） | — | 1 | **9** |
| 未完成局部调查直接结案 | 0（启发式） | 43（启发式；审计字段缺失） | **0** |

- **强候选采纳 11 个（10 样本）**：7 个候选/7 个真实 Tampered 正确采纳（Columbia 04/13/18/canonxt11/canonxt19 edited，EditBench 081/026 edited；TruFor 0.815–0.993、可靠性 0.635–0.988）；4 个候选/3 个未编辑样本误采纳（SD15 c1/c2 太阳镜框连接处强 TruFor；Firefly 20aff c4 PIM-only 0.925；026 original c2 右下角 0.889/0.656+PIM 0.818，原图该处为 Imagen 水印区域）。后 3 例同时构成局部 FP/（026 original 与 A 同为旧 FP，Firefly 为新 FP）。
- **强候选未采纳 7 个**：真实编辑 `41587 edited`（c1 0.877/0.777，模型以自然车头解释，specific_rule_hit）、`44747 edited`（c1 0.903/0.814，自然毛发/光照解释 exclusion_basis_only）；未编辑 5 个：016 original（c1 水印排除）、081 original（c1 水印排除）、e283dbf2（c1 边缘规则命中）、eb70b946（自然边缘 other_reference）、024 original（other_reference）。自然结构解释对错未用关键词判定，原文保留于 `candidate_adoption_audit.json` / `C_candidate_adoption_candidates.csv`。
- **无强候选仍判 Tampered 6**：67476 edited（真 Tampered，非强 TruFor 候选，A 相同）、016 edited（真 Tampered，A 相同）、024 edited（真 Tampered，A 相同）、Glide（未编辑，A 相同 FP）、Columbia 04 authentic（未编辑，A 相同 FP）、**MNW 0879（未编辑，新增 FP）**。
- **复核降级**：C 只有 1 个无新证据降级事件：`eb_gen_026_bird__edited` round0 initial Fake/Tampered（未测局部）→coverage_review 后 Fake/Uncertain；随后 coverage_review 要求补测 trufor，模型调用并得到强候选 c2 0.815/0.635，最终恢复 Fake/Tampered（真值正确）。因此最终仍降级 0（B 最终降级 2）。C 的 026 original（未编辑）在初审/后续仍 Tampered 且 strong c2 采纳（旧 A 同）；016 edited 通过补测 PIM 保持 Tampered，避免 B 的双错。
- **未完成局部调查直接结案**：C 0/60（每条最终记录均有有效局部能力测量；`unfinished_local_investigation_direct_close_samples=[]`，审计记录 `local_capability_measured=true`、final local 均有局部测量；审计 raw reason 字段保留为 null 表示无此情况）；B 启发式 43/60（旧审计字段缺失但 trace 无局部测量且局部 Uncertain 43 张）；A 0/60。审计记录按候选/裁决轮/复核轮完整，不改变行为由测试与 stub 对照验证。

## 6. 18 张编辑图漏检归因（离线掩码核对，掩码不入模型输入）

候选命中定义：候选 bbox 与真实 mask 的 bbox IoU ≥0.1 或候选 bbox 像素 IoU ≥0.1。主因优先级 5>1>4>3>2>6，multi_flags 保留多因。

| 主因 | A | B | **C** |
|---|---:|---:|---:|
| local_correct（正确 Tampered） | 9 | 3 | **10** |
| local_miss | 9 | 15 | **8** |
| 1 未调用局部专家 | 0 | 11 | **0** |
| 2 已调用但候选未命中真实区 | 3 | 0 | **3** |
| 3 候选命中但响应/可靠性不足 | 3 | 2 | **3** |
| 4 候选命中且强但模型未采纳 | 2 | 0 | **2** |
| 5 原先 Tampered 经复核无新证据降级（最终） | 1 | 2 | **0** |
| 6 其他格式/预算/控制器 | 0 | 0 | **0** |

C 8 张漏检明细：
- 类别4（强命中未采纳，2）：`44747 edited`（c1 0.903/0.814，bbox IoU .803）、`41587 edited`（c1 0.877/0.777，bbox IoU .659）——模型以自然结构/车头纹理解释，仍漏检；与 A 相同，属于模型证据采纳/SFT 问题而非专家能力。
- 类别2（调用但未命中，3）：`63067 edited`、`51724 edited`、`55762 edited` —— TruFor 候选 bbox/pixel IoU 最高 0.001–0.048 <0.1，专家定位失败/候选未覆盖真实编辑区。
- 类别3（命中但弱，3）：`canonxt15 edited`（最高 IoU .358/.362，TruFor 候选响应/可靠性未达强档）、`045 edited`（IoU .598/.685，但 TruFor 帧级/候选未达强档，模型未采纳）、`110 gecko`（IoU .183/.194，弱候选）。
- 类别1 未调用局部专家 0；类别5 最终 0（026 中间降级后恢复，计入 local_correct）；类别6 0。
- 与 A 对比：C 只恢复 026 edited（A 类别5→C 正确）；其余 8 漏检集合与 A 完全一致（A 的 9 漏 = C 的 8 + 026 降级）。与 B 对比：B 12 张未调用局部专家导致的漏检在 C 全部消失。
- 适合改进方向：类别2（63067/51724/55762）属专家定位能力/热图覆盖；类别3（canonxt15e/045e/110e）属专家响应/可靠性校准或候选锚定；类别4（44747e/41587e）属模型证据采纳（SFT/反证边界），非专家定位。

## 7. 42 张未编辑图高响应/误报来源

C 局部 FP 6/42（A4、B0），高响应/候选分布（启发式标签，原文保留）：
- 高响应候选覆盖 40/42 未编辑样本，标签计数：水印/文字/logo 28、自然边缘/纹理 35、生成纹理/光照 6、反射/高光 2、PIM-only 12（同一样本可多标签；B 仅 11 样本有候选，不能与 C 比较绝对来源）。
- 6 个局部 FP 逐例：
  1. `SD15 836`（Strong TruFor c1 0.776/0.650、c2 0.757/0.799，太阳镜镜腿/镜框连接处；A 同 FP）→ 专家强响应落在自然物体边界/附件，模型采纳；专家误报+阈值/反证校准。
  2. `Glide 00035`（PIM-only c1 0.838 覆盖主体，TruFor 全图低分；A 同 FP）→ PIM 全物体高响应无可靠性约束，模型采用（非 strong: PIM-only<0.90 但最终 Tampered）；证据投递需强化 PIM-only 弱证据约束。
  3. `026 original`（Strong c2 0.889/0.656 + PIM 0.818 在右下角 Imagen 水印区域；A 同 FP）→ 水印处强候选误采纳；专家误报/水印非内容结构排除（虽与 016 original 水印排除相反）。
  4. `Columbia 04 authentic`（TruFor c1 0.666/0.607 等非强；A 同 FP）→ 非强候选被模型维持 Tampered；证据/阈值采纳问题。
  5. `Firefly 20aff4`（**C 新增**；PIM-only c4 [767,74,1000,318] 0.925 达到 PIM-only 强档 ≥.90，模型采纳，truth 未编辑）→ 专家/证据阈值误报（PIM-only 强档在无同区第二专家支持时仍误报），需校准 PIM-only 阈值/同区支持要求（本轮不改阈值）。
  6. `MNW 0879`（**C 新增**；TruFor 候选 c1 0.765/0.410、c2 0.690/0.286、c3 0.775/0.231，PIM 0.549；无强候选，模型经补测后仍判 Tampered，导致总体 Fake/局部 Tampered）→ 模型未遵守候选强度复核结论（无强候选仍 Tampered），属证据采纳/控制器软复核残留。
- 误报来源归因：专家侧（SD15 强边界、026 水印、Firefly PIM-only、Glide 全物体 PIM 等）占多数；模型侧（Columbia04auth/MNW0879 非强仍采纳）；B 的局部 FP0 是因为 39/42 未编辑图未做局部测量（局部 Uncertain），不代表误报机制改善。
- 改进分工：**专家改进**（水印/边界/PIM-only 假热区、PIM 可靠性）；**证据投递**（热图/可靠性/同区支持与候选位置更清晰、PIM-only 约束信息）；**控制器修复**（MNW0879/Col04auth 无强候选仍 Tampered 的软复核/最终记录；权限冲突已修复，本轮不提高阈值）；**SFT**（自然结构 vs 强候选采纳边界、水印/反射/边框排除、非强候选降级与 PIM-only 谨慎）。

## 8. 相对 A/B 变化与结论建议

- C vs A：verdict 变化1（026e 局部改善不计 verdict；MNW0879 Real/Uncertain→Fake/Tampered）、局部变化3（026e 改善、Firefly 20aff FP、MNW0879 FP）、整体正确 53→52（-1）、真图 FP2→3、局部 FP4→6、局部 T9→10、both36→37、IoU .354→.390/.317→.347、调用126→134、PIM9→17、耗时 +3.4%。C 权限冲突 5→0、coverage failed 2→3、协议违规0、截断/重试不变。
- C vs B：verdict 变化8、局部变化43、both 5→37、局部 T3→10、调用78→134、PIM4→17、局部覆盖17→60、仅 PROBE 43→0、coverage failed 44→3、权限冲突0、没有 B 的通用弱结尾；C 基本恢复 A 调查行为且修复冲突，并在 026e 上有额外改善。
- **合入建议：建议合入 main（有条件）**。§14.136 达成了核心目标：消除旧 5 个动作权限冲突、保留 main 覆盖/调查语义与措辞、恢复 §14.130 的局部调查覆盖（60/60、0 仅 PROBE）与模型自主工具选择，同时局部检出 +1、both +1、IoU 提升、强候选采纳率 52.9%→61.1%，仅用额外 8 次调用/+3.4% 时间；但相对 A 出现总体 53→52、真图 FP 2→3、局部 FP 4→6，均来自 MNW0879（新增 FP）和 Firefly 20aff（PIM-only 强档误报），另有 026 original/Columbia04auth 旧 FP 保留。建议合并说明中明确这些残余；若团队要求总体不降，先对 MNW0879/Firefly 的模型采纳与 PIM-only 强档做离线/SFT 复核后再合入。本轮不合并 main。

## 9. 产物与测试

- 数据：`sft_data/deep_review_preserve_coverage_14136_20261215/`：`run_config.json`、4 份 samples、`valid12/`、`batch1/`、`batch2/`（records/records.jsonl/failures/traces/run_meta，均 0 failures；batch 均运行于 `989a0556`）、日志、`analysis/`（本报告、`conclusion.md`、`valid12_comparison.{json,md}`、`summary.json`、`per_image_3way.{json,csv}`、`review_permission_audit.{json,md}`、`prompt_text_audit.{json,md}`、`candidate_adoption_audit.{json,md}`、`edited_miss_causes.{json,md}`、`unedited_fp_sources.{json,md}`、`changes_C_vs_{A,B}.csv`、候选/复核 CSV）。
- 代码：`state_machine/controller.py`、`utils/coverage.py`；测试 `tests/test_deep_review_preserve_coverage_14136.py`（11 项）；脚本 `scripts/run_deep_review_preserve_14136.py`、`analyze_valid12_14136.py`、`analyze_14_136.py`、`render_14_136_reports.py`、`audit_prompt_text_14136.py`。
- 定向/全量回归：`tests/test_deep_review_preserve_coverage_14136.py` 11 项通过；全量 `pytest -q` **1890 passed, 6 skipped, 2 warnings in 86.12s**（退出码 0）。
