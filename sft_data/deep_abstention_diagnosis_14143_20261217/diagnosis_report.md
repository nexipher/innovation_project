# §14.143 深判过度弃权专项诊断报告

生成时间：2026-12-17T13:07:31+08:00；分支：`codex/deep-abstention-diagnosis`；诊断基线：main `5b32d5cd`（§14.142 v2.1 正式 Base 200 图开发评测基线）；原始数据：`codex/base200-full-comparison` commit `4a99d8f4`（worktree `/root/autodl-tmp/innovation_project_base200_raw_14142`）。

> **停在诊断阶段**：本轮仅离线读取已有 200 图 records/traces/专家证据，未修改 `main.py`/`state_machine/`/`mllm/`/专家/阈值/提示词/控制器，未重新推理、未做新评测、未做 SFT、未做千图测试。建议等待确认后再实施修复。

## 0. 核心结论（先看）

- **样本**：33 张 = 未编辑 28 + 编辑 5；同路径（D/G 均 `probe→trufor`）21 张（未编辑 16 + 编辑 5），不同路径（G 额外 `pim`）12 张（全未编辑）。
- **专家证据没有 D/G 差异**：PROBE 证据 JSON 33/33 相等，TruFor 证据 JSON 去掉 G 独有 `candidate_followup_hint` 后 33/33 相等，PROBE/TruFor 投递图片内容 hash 各 33/33、33/33 相同；D 无 PIM（工具池只有 probe/trufor），G 在 12 张调用 PIM 是不可比的新增证据。**证据质量与测量数值不是 33 张差异的来源。**
- **弃权从第一次裁决就开始**：G 的 33/33 首次 verdict 都发生在**仅执行 probe、尚无任何局部测量**之后（首裁前局部调用=0）；首裁局部 `Uncertain` 32/33（未编辑 28/28 全部 Uncertain；编辑 4/5 Uncertain + 1 例错误 Not tampered）。**0/33 是“原本局部判对、复核后退化为 Uncertain”**：G 首裁没有任何样本局部标签正确；D 首裁和终裁均 33/33 正确且复核未改标签。
- **互斥主因分类**：A1 无 TruFor 高响应候选仍 Uncertain = 4；A2 TruFor 有候选但均非强候选、两不靠 Uncertain = 26；A3 TruFor 强候选被“画面自然/无可见编辑”否定 = 3（均为编辑图）。
- **G 终裁结果**：总体 correct 23 / active_abstain 8 / error 2；局部 33/33 终裁 `Uncertain`（28 未编辑本应 Not tampered + 5 编辑本应 Tampered）。总体标签 33/33 各轮不变；局部标签 32/33 各轮不变，仅 #33 从错误 `Not tampered` 变为 `Uncertain`（且变化由新 TruFor 证据后的下一轮产生，不是复核改判）。
- **最优先修的问题**：共享提示与 G 上下文让模型把“证据不足/非强候选/无法排除编辑”直接映射成局部 Uncertain，D 在同证据下能落为 Not tampered（28/28）而 G 落为 Uncertain（0/28）；同时 G 对 3 例已满足强候选阈值的编辑图仍以“画面自然/无可见编辑痕迹”拒绝 Tampered。应优先做**决策规则与上下文/提示一致性修复**，再做针对强候选采纳、弱候选 Not tampered 与证据不足边界的 **SFT**；不建议直接加长调查或简单强制 PIM→Tampered。

## 1. 范围、筛选与数据来源

- **筛选条件**：`per_image.json`（v2.1 修正版）中 `D_fixed_dual.overall_outcome=correct` 且 `local_outcome=correct`，同时 `G_auto_deep.raw_local=Uncertain`；按 manifest `order` 排序，共 33 张。
- **锁定数据**：与 §14.142 同一 200 图 manifest（sha256 `1801031be2e1adbec25791d515ab97c206bcb782e7aed012ee197b34eb25c284`）；真值/掩码仅离线核对，诊断不读取/不改写模型输入。
- **原始数据**：分支 `codex/base200-full-comparison` commit `4a99d8f4`；本报告读取其 worktree 中 `batch*/D_fixed_dual|G_auto_deep/{records*,traces}` 与 `experts/` 测量结果；`per_image.json` 来自 main 的 v2.1 正式基线。main 中 `DATA_SOURCES.md` 记录原始路径。
- **代码版本**：运行时/提示词/控制器代码与 main 合并基线一致（§14.142 评测时未改）；本诊断仅新增离线分析脚本与文档。

## 2. 33 张总体结果与标签轨迹

| 指标 | 结果 |
|---|---|
| 样本数 | 28 未编辑 + 5 编辑 = 33 |
| 调用路径 | 同路径 21（未编辑 16+编辑 5）；G 多调 PIM 12（全未编辑） |
| D 最终（总体/局部） | 总体：Fake/Not tampered 15 + Fake/Tampered 5 + Real/Not tampered 13；局部：28 Not tampered + 5 Tampered；33/33 正确 |
| D 首裁 | {'Fake/Not tampered': 15, 'Fake/Tampered': 5, 'Real/Not tampered': 13}；首裁=终裁，标签变化 0/33；复核轮次全部 rewrite 无改标签 |
| G 首裁（总体/局部） | {'Fake/Uncertain': 18, 'Real/Uncertain': 6, 'Uncertain/Uncertain': 8, 'Real/Not tampered': 1} |
| G 终裁（总体/局部） | {'Fake/Uncertain': 18, 'Real/Uncertain': 7, 'Uncertain/Uncertain': 8} |
| G 总体 outcome | {'correct': 23, 'active_abstain': 8, 'error': 2}；error 样本：[15, 33]（#15/#33 总体判 Real，局部 Uncertain） |
| G 局部 outcome | {'active_abstain': 33} |
| G 各轮标签变化 | 变化 1/33：[{'index': 33, 'sample_id': 'columbia__canonxt_kodakdcs330_sub_01__edited', 'trajectory': ['Real/Not tampered', 'Real/Uncertain']}] |
| 正确→Uncertain 退化 | **0/33**（无） |
| 首裁前局部调用 | 0（33/33 首裁在仅 probe 后；G 首裁 images_attached 计数分布 {1: 33}） |

**首裁时间点**：G 首裁前已执行调用均为 `probe`（33/33 无局部调用）；D 首裁前固定程序已强制 `probe→trufor`（2 次调用），D 首个真实模型 verdict 已经看到两位专家证据。

## 3. 逐项对照结果

### 3.1 专家调用顺序、测量分数、区域响应、可靠性与候选区域

- **调用顺序**：D 固定 `probe→trufor`（`FixedDualMLLM.generate` 强制前 2 回合，`mllm/fixed_dual.py:37-90`），G 首调 probe（33/33），经控制器复核后调用 trufor（33/33）；G 在 12 张再调用 pim（路径 `probe→trufor→pim`），其余 21 张未调用 pim。
- **测量分数**：PROBE D/G 相等 33/33；TruFor D/G 相等 33/33；TruFor 证据 JSON 仅 `candidate_followup_hint` 键不同（33/33 去 hint 后完全相等）。
- **区域响应/可靠性/候选区域**：TruFor 所有候选的 bbox、mean_response、reliability、strong_candidate、strength_basis、area、per_source 等均与 D 相同；33 张中 TruFor 候选数分布 {0: 4, 3: 18, 2: 3, 1: 8}；TruFor 强候选仅 [15, 31, 33]（3 张编辑图）。
- **投递图片**：D 与 G 的 probe/trufor 证据消息 `image_paths` 仅 session 目录不同，文件内容 SHA-256 相同 （probe 33/33；trufor 3 张图 33/33）。D 每次真实模型调用 `images_attached=4`；G 首裁时 `images_attached=1`（无局部图），首次局部返回后为 4，PIM 后为 6（12 张）。即**同证据点投递图片内容一致**；差异是 G 首裁时尚未拿到局部图，以及 G 额外拿到 PIM 图（2 张）。
- **G 独有证据包/提示**：G 的 TruFor 证据（29/33，absent=[1, 11, 16, 25]）内嵌 `candidate_followup_hint`（reason=`local_candidate_after_last_check`），含候选列表 + 完整 `CANDIDATE_EVIDENCE_POLICY_CN` + “证据不足时可继续调用可用工具或保留 Uncertain”（`state_machine/controller.py:828-895, 3589-3595`；`state_machine/evidence_tokenizer.py:835-842`）；D 0/33。G 的 PIM 证据（9/12 张有 PIM 自有候选者）也内嵌同类 hint。
- **PIM 结果（仅 G）**：调用 12/33（全部未编辑）；own 类别计数 {'no_own_candidate': 3, 'own_nonstrong_candidate': 7, 'own_strong_candidate': 2}；PIM 自有强候选 [20, 26]（#20/#26，真值未编辑）；同区合并候选 [12, 21, 30]。PIM 在这些生成图上出现中/强响应，是 G 额外获得的不确定源之一，但 D 无 PIM 对照，不能与 D 直接比较“相同证据”。

### 3.2 系统提示、工具状态、证据包、调查历史与结案反馈差异

| 维度 | D 固定双专家 | G 自主深判 | 代码定位/说明 |
|---|---|---|---|
| 系统提示 | 40808 chars，sha256 `4822441f6425df4f`；工具池 ['probe', 'trufor'] | 44569 chars，sha256 `8270f418371e3fea`；工具池 ['pim', 'probe', 'trufor'] | 差异仅 PIM 工具说明+DEEP_PIM_GUIDANCE/RULE（+3761 chars），共享基础规则相同；`mllm/message_builder.py:739-864` |
| 工具状态消息 | probe 后 `尚可调用：trufor`；trufor 后 `尚可调用：（无）`；2 条/样本 | probe 后 `尚可调用：trufor、pim`；trufor 后 `尚可调用：pim`；PIM 后无；2–3 条/样本 | `_state_note` `state_machine/controller.py:6364-6490`；G 始终显示 PIM 未测 |
| 局部复核提示 | 0/33 | **33/33** 收到 `局部证据复核提示：…可以调用另一位局部专家复核：pim`（仅在另一位未测局部专家可调用时发出） | `state_machine/controller.py:3749-3785` |
| 深判局部证据提示 | 33 条（33 样本各 1 次 trufor 后） | 45 条（trufor 后 33 + PIM 后 12） | `_deep_local_evidence_note` `state_machine/controller.py:5680-6006` |
| 证据包内候选 hint | 0/33（D 无 LAST CHECK retest 前证据 attach） | TruFor 29/33 + PIM 9/12 | 见 3.1；G 的 hint 包含“证据不足时可…保留 Uncertain” |
| 调查历史 | 模型首个真实 verdict 前只有强制 probe/trufor 调用与证据，无先前 verdict/复核反馈；后续复核仅 rewrite（28 轮/24 样本） | 模型首裁在 probe 后（局部 Uncertain）；历史包含首裁 Uncertain + 覆盖复核反馈；后续 50 轮/33 样本（含 PIM retest 与 rewrite） | trace 对话与 `review_action_permission_audit` |
| 结案反馈/复核 | 29 个 LAST CHECK 检查（{'candidate_exclusion': 26, 'local_closing': 2, 'coverage_review': 1}），全部 rewrite-only、`allowed_retest=false`、标签变化 0/28 | 78 个 LAST CHECK 检查（{'closing_consistency': 23, 'coverage_review': 33, 'local_closing': 10, 'closing_gap': 12}），50 轮；retest 44 轮、rewrite 6 轮 | 详见 3.4；D 无第二个局部工具可用，candidate_exclusion 为 final permission 改写；G 有 PIM 可调用 |

**提示/上下文关键差异解读**：

1. **共享规则本身已包含正确低分路径**：`mllm/message_builder.py:682` 的 RULE 5 明确“A valid local score below its decision threshold, with no high-response region, does support Not tampered; do not choose Uncertain merely because the score cannot prove absence”；D 与 G 提示都有该条。
2. **但候选政策与 G 证据 hint 允许/暗示 Uncertain**：`state_machine/candidate_policy.py:75-104` 写明“可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain”且“只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered”；G 的 `_CANDIDATE_FOLLOWUP_INSTRUCTION`（`state_machine/controller.py:828-834`）进一步追加“证据不足时可继续调用可用工具或保留 Uncertain”。D 虽然系统提示也包含相同 EN 候选政策，但 D 的证据包没有该 G 独有的内嵌 hint，且 D 工具池无 PIM；D 的结果是 Not tampered（28/28 未编辑）。
3. **G 的 PIM 存在性/提示是持续不确定源**：G 系统提示额外有 `DEEP_PIM_GUIDANCE`（`mllm/message_builder.py:453-486`），要求 PIM 未测且可能影响局部时必须决定调用或说明为何不调用；G 的 trufor 后状态始终显示 `pim：尚未测量`，并收到 `局部证据复核提示：…可以调用另一位局部专家复核：pim`（33/33）。21 张同路径样本没有调用 PIM，但 5/33 最终文本直接提到 PIM 尚未测量，其他样本也没有因为 PIM 未测而落为 Not tampered；D 从不看到 PIM。
4. **首裁历史锚定/过早结案**：G 首裁在零局部测量时就以 `Uncertain`（32/33）或错误 `Not tampered`（#33）结案；33/33 首裁后控制器用 coverage/closing review 让模型补调 trufor。补测后的 verdict 多数重复首裁局部标签（32/33 全轮 Uncertain），未见 D 那种“看到全部局部证据后直接 Not tampered”的路径。

### 3.3 第一次提交 verdict 的标签与理由

- G 首裁前已执行调用：全部仅 `probe`（33/33；`first_verdict_calls_before_counts={"('probe',)": 33}`）；首裁前局部调用=0 的样本 33/33。
- 首裁局部标签：`Uncertain` 32/33（其中未编辑 28/28，编辑 4/5）；`Not tampered` 1/33（#33，编辑图，真值 Tampered，首裁错误）；`Tampered` 0/33。
- 首裁总体标签：{'Fake': 18, 'Real': 7, 'Uncertain': 8}；首裁文本关键词样本：未测量/未调用类 31/33；“无法排除/无法确认” 25/33；提到 PIM 未测量 24/33；“证据不足/不足以” 10/33。
- 首裁理由模式：未编辑样本首裁 28/28 以“局部工具/局部证据未测量，无法确认是否存在局部编辑”为不确定性；#33 首裁因 PROBE 0.0022 低档直接判 Real/Not tampered，未调用局部工具（后被 coverage_review 要求补测 trufor，改为 Real/Uncertain）。

### 3.4 LAST CHECK 与其它复核机制

**G 复核轮次（元数据 `last_check_checks` / `review_action_permission_audit`）**：
- 共 78 个检查，分布在 50 个反馈轮次、33/33 样本；按检查类型：{'closing_consistency': 23, 'coverage_review': 33, 'local_closing': 10, 'closing_gap': 12}；按样本数：{'closing_consistency': 19, 'coverage_review': 33, 'local_closing': 7, 'closing_gap': 8}。
- 动作结果：[{'review_types': ['closing_consistency', 'coverage_review'], 'model_action': 'retest', 'allowed_retest': True, 'count': 18}, {'review_types': ['coverage_review'], 'model_action': 'retest', 'allowed_retest': True, 'count': 9}, {'review_types': ['closing_gap', 'coverage_review'], 'model_action': 'retest', 'allowed_retest': True, 'count': 6}, {'review_types': ['local_closing'], 'model_action': 'rewrite_verdict', 'allowed_retest': False, 'count': 6}, {'review_types': ['closing_consistency'], 'model_action': 'retest', 'allowed_retest': True, 'count': 4}, {'review_types': ['closing_gap'], 'model_action': 'retest', 'allowed_retest': True, 'count': 3}, {'review_types': ['local_closing', 'closing_gap'], 'model_action': 'retest', 'allowed_retest': True, 'count': 3}, {'review_types': ['closing_consistency', 'local_closing'], 'model_action': 'retest', 'allowed_retest': True, 'count': 1}]。
- 逐类型触发与后续：
  - `coverage_review`（33 次/33 样本）：全部发生在首裁后（首裁局部 Uncertain/Not tampered 但无任何局部测量，issue=`local_uncertain_without_trufor` 或 #33 `local_manipulation_without_trufor`）；反馈原文由 `utils/coverage.py:620-687` 生成（首轮含“调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered”）；后续动作全部 `called`（33/33 调用 trufor）。
  - `closing_consistency`（23 次/19 样本）：首裁或补测文本把未调用局部工具说成当前未定缺口/可影响结论；反馈原文“你的结案文本把 … 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用……调用仍由你选择”（`state_machine/controller.py:4048-4096`）；后续动作全部 `called`（trufor 或 pim）。
  - `closing_gap`（12 次/8 样本）：以整体/局部 Uncertain 主要归因于未测工具；反馈“你的结案以“…尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用……”（`state_machine/controller.py:4278-4350`）；全部后接局部调用（trufor 或 pim）。
  - `local_closing`（10 次/7 样本）：测量后结案文本仍写“局部编辑未测量/局部工具未测量”（`measured_tool_reported_missing`，或强候选下 Tampered；本组 G 只有措辞问题），反馈原文要求删除与 tool_status 冲突表述并写明 evidence_id（`state_machine/controller.py:4117-4200`）；后续 4 次 `called`（与 PIM 补测合并）、6 次 `rewrite_verdict` 无新测量，标签不变。
  - 其它控制器消息：`local_followup_hint` 33 条（33 样本，仅 G；D 0）；`deep_local_hint` G 45 条（trufor 后 33 + PIM 后 12）/D 33 条；`format_rewrite` G 2/D 3；`certainty_check` G 2；`evidence_citation_check` G 2/D 3。

**D 复核轮次**：
- 29 个检查、28 轮、24/33 样本：{'candidate_exclusion': 26, 'local_closing': 2, 'coverage_review': 1}；动作全部 `rewrite_verdict`，`allowed_retest=false`，标签变化 0/28：`candidate_exclusion`（26 次/22 样本）在 D 判 Not tampered 但候选未排除时触发，因 D 工具池无第二个局部工具，`_review_permission_decision` 给 final 权限“仅重写裁决”，D 重写后仍 Not tampered；`local_closing` 2 次（#05/#24 编辑图 Tampered 引用非强候选，反馈要求解释，D 仍 Tampered）；`coverage_review` 1 次（#29 cross_task wording）。

**代表性反馈原文摘录**（33 张每张全部 LAST CHECK/提示原文见 `per_image_comparison.md` 与 JSON）：

- G 首裁后 coverage_review（33/33 共有，节选）：

```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个对应的 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
]
```

- G 的 TruFor 证据内嵌 candidate_followup_hint（29/33 有；全文见 JSON/`state_machine/controller.py:828-834`）：

```text
...（CANDIDATE_EVIDENCE_POLICY_CN 全文）...证据充分性：… 可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。…只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。… 这些是复核后局部专家返回的新增或更新候选；候选只是证据引用，不是标签。证据不足时可继续调用可用工具或保留 Uncertain。
```

- G 局部证据复核提示（33/33 每条样本一次，原文）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```

- D candidate_exclusion 示例（#02，full）与 G PIM/closing_gap 示例原文见逐图表；完整原文全部保存在 `per_image_comparison.json` 的 `controller_messages_D/G`、`G_audit_rounds/D_audit_rounds`。

### 3.5 各轮标签变化：弃权从何时开始

- **D**：33/33 首裁已正确（28 `Not tampered`，5 `Tampered`），各复核轮次仅 rewrite，标签变化 0/33。
- **G**：首裁（仅 probe 后）：32/33 局部 `Uncertain`（28 未编辑全部 Uncertain；4/5 编辑 Uncertain），1/33（#33）局部 `Not tampered`（错误）；没有任何样本首裁局部正确。补调 trufor 后 32/33 仍保持 Uncertain；#33 变为 `Real/Uncertain`（错误→弃权，不是正确→弃权）。后续 PIM 补测（12 张）与复核 rewrite（6 轮）均未改变任何局部/总体标签。
- **弃权阶段结论**：33/33 的局部弃权在**第一次提交 verdict（无局部测量）时已成立**；控制器 coverage/closing review 只能把模型推去补调局部工具，补调后模型仍以“非强候选未解决/证据不足”维持 Uncertain。因此本组不是“原本判对、复核后变差”；而是“首裁过早弃权 + 补测后不收敛”；D 的固定程序在首裁前就补齐局部证据，并因无 PIM/无候选 hint 最终给出确定答案。

### 3.6 未编辑图：为什么证据不足以判 Not tampered？是否要求过高？

- 28 张未编辑图特征：TruFor 候选数分布 {0: 4, 3: 16, 2: 2, 1: 6}；TruFor 分数>=0.5 的仅有 [10]；TruFor 无强候选（0/28）；D 终裁 `Not tampered` 28/28；G 终裁 `Not tampered` 0/28。
- **A1（4 张：无 TruFor 高响应候选）**：[1, 11, 16, 25] —— TruFor 低分且无候选，共享 RULE 5 明确“below threshold + no high-response region supports Not tampered”；G 仍 Uncertain：2 张同路径（#1/#16）以“低分不构成未编辑证明 / 局部工具未测量不能写 Not tampered / PIM 尚未测量”为由（#16 原话“此处 TruFor 低分且无高响应，支持 Not tampered，但因局部工具未测量时不能写 Not tampered，故仍为 Uncertain”）；2 张 PIM 路径（#11/#25）补调 PIM 后出现中等响应 PIM 自有候选（#11 0.689、#25 0.627，均未达 PIM 强档 0.90，且无可靠性图），模型仍以“不能排除局部编辑”保留 Uncertain。
- **A2 未编辑（24 张）**：TruFor 有候选但均非强候选（响应<0.75 或可靠性<0.60）。按路径拆分：同路径 14 张；PIM 路径 10 张；A2 未编辑子类计数：{'A2a 未编辑+同路径非强候选': 14, 'A2b 未编辑+PIM路径非强候选/PIM无自有候选': 3, 'A2b 未编辑+PIM路径非强候选/PIM自有非强候选': 5, 'A2b 未编辑+PIM路径非强候选/PIM自有强候选': 2}；A2 编辑图非强候选另计 2 张（#05/#24）。全部 33 张终裁文本重叠计数（见 3.8.2）：27/33 说证据不足/不足以/未达强；19/33 说无法排除/不能排除/无法确认；4/33 明确“不足以支持 Not tampered/不能证明未编辑”；28/33 说画面自然/无可见编辑痕迹；16/33 引用强候选/强档阈值。
  - PIM 路径 10 张细分（A2）：PIM 无自有候选 3 例（[8, 14, 18]，#8/#14/#18：PIM 未在 TruFor 区域提供佐证，仍保留 Uncertain）；PIM 自有非强候选 5 例（[12, 13, 21, 23, 30]）；PIM 自有强候选 2 例（[20, 26]，#20/#26：PIM 响应 0.915/0.956≥0.90 strong=True，模型仍以“自然皮肤/毛发、无具体结构解释”拒绝 Tampered，同时又不判 Not tampered，保持 Uncertain）。
- **模型是否对 Not tampered 提出过高要求？是，证据支持这一判断**：
  1. **把“没有足够证据支持 Tampered”改写成“不能证明未编辑”**：例如 #2：“trufor 的测量结果不支持局部 Tampered，但也不足以证明局部未被编辑，故局部编辑状态为 Uncertain”；#22 同类（“不足以支持 Not tampered，故局部仍为 Uncertain”）；#10 TruFor 图级分数 0.6547>0.5、候选 .788/.508 非强，模型承认“现有证据不足以支持局部 Tampered”，却直接推出“局部结论应为 Uncertain”而不是按 Not tampered 定义“未发现足够支持局部篡改的证据”落 Not tampered。
  2. **把非强候选当作必须逐一排除的疑点**：共享 `CANDIDATE_EVIDENCE_POLICY_CN` 要求“所有 material 候选都被解释或没有候选支持编辑时 Not tampered”，并允许“证据不足/疑点未解决保留 Uncertain”；G 在 16/33 明确引用强候选阈值，认为非强候选既不支持 Tampered 也不足以清除疑点；模型要求原图给出能解释热区位置/形状的具体结构，否则 Uncertain。对低/中等可靠性候选，这实际上把 Not tampered 的门槛提高到“证明未编辑/排除所有热点”，高于提示 RULE 5 与 Not tampered 的定义（发现证据不足以支持局部篡改，而非证明无编辑）。
  3. **D 的同证据反证**：同样 33 张、同样 TruFor 数值/候选/图片，D 28/28 未编辑都判 Not tampered（D 终裁 16/28 也使用“证据不足/不足以”措辞，但把“不足以支持 Tampered”落成 Not tampered；D 16 次出现该模式），说明不是证据本身迫使 Uncertain，而是 G 的上下文/规则解释与决策习惯把阈值抬高了。
  4. **编辑图同样显示对强证据的过高怀疑**：3 张 TruFor strong=True 编辑图（#15/#31/#33）被 G 以“原图内容自然/无可见编辑痕迹/可能生成纹理”拒绝，见 3.7。

### 3.7 编辑图 5 例：强候选与非强候选

| # | 样本 | TruFor 分数 | 主要候选 响应/可靠性/strong | G 首裁 | G 终裁 | D 终裁 | G 总体 result | 说明 |
|---:|---|---:|---|---|---|---|---|---|---|
| 05 | `autosplice__54568__edited` | 0.8206 | 0.752/0.471/False | Fake/Uncertain | Fake/Uncertain | Fake/Tampered | correct | A2 |
| 15 | `columbia__nikond70_canonxt_sub_06__edited` | 0.9705 | 0.820/0.724/True | Real/Uncertain | Real/Uncertain | Fake/Tampered | error | A3 |
| 24 | `autosplice__64593__edited` | 0.5169 | 0.696/0.496/False | Fake/Uncertain | Fake/Uncertain | Fake/Tampered | correct | A2 |
| 31 | `autosplice__53270__edited` | 0.9870 | 0.935/0.619/True | Fake/Uncertain | Fake/Uncertain | Fake/Tampered | correct | A3 |
| 33 | `columbia__canonxt_kodakdcs330_sub_01__edited` | 1.0000 | 0.995/0.986/True | Real/Not tampered | Real/Uncertain | Fake/Tampered | error | A3 |

- **#15/#31/#33（强候选，A3）**：#31 c1 响应 0.935/可靠性 0.619 strong=True；#33 0.995/0.986 strong=True；#15 0.820/0.724 strong=True。D 依据共享规则判 Tampered 且整体 Fake；G 却以“原图内容自然/无可见编辑痕迹/可能源于生成纹理或光影模拟/缺乏可解释结构”为由拒绝采纳强候选，终裁 Uncertain；#15/#33 总体还判 Real（错误），#33 首裁还是 Real/Not tampered。这违反共享提示“TruFor 强响应且同区可靠性高、没有具体同区反证时可独立支持 Tampered，无需先肉眼看出改了什么”。
- **#05/#24（非强候选，A2c）**：TruFor 候选 .752/.471 与 .696/.496，均未达 strong（响应略低或可靠性<0.60）；D 反而接受为 Tampered（D 对 #05/#24 还收到 local_closing 要求解释非强候选，D 仍保留 Tampered）；G 认为“不足以支持 Tampered、原图无结构解释”判 Uncertain。两例真值均为编辑图，说明 G 对非强但中等响应的编辑证据也偏保守；但仅 2 例，不能据此把“非强候选一律 Tampered”作为通用规则（会伤假阳性，见 PIM #20/#26 未编辑强候选）。

### 3.8 根因分类、统计与代码定位

#### 3.8.1 互斥主因分类（33 张）

| 主因 | 说明 | 总数 | 未编辑 | 编辑 | 同路径 | PIM路径 | 样本序号 |
|---|---|---:|---:|---:|---:|---:|---|
| A1 | A1 无TruFor高响应候选仍Uncertain | 4 | 4 | 0 | 2 | 2 | [1, 11, 16, 25] |
| A2 | A2 非强候选两不靠仍Uncertain | 26 | 24 | 2 | 16 | 10 | [2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 13, 14, 17, 18, 19, 20, 21, 22, 23, 24, 26, 27, 28, 29, 30, 32] |
| A3 | A3 强候选被画面自然否定 | 3 | 0 | 3 | 3 | 0 | [15, 31, 33] |

主因说明：
- **A1**：TruFor 图级分数低于阈值且没有自有高响应候选（候选数=0）。模型没有按共享规则把“低分且无高响应区域”落为 Not tampered，而是以“低分不构成未编辑证明 / 局部工具未测量 / PIM 尚未测量”等理由保留 Uncertain。 子类计数：{'A1a 无候选+同路径未调PIM': 2, 'A1b 无候选+PIM路径(PIM中等候选)': 2}
- **A2**：TruFor 有 1–3 个自有候选，但没有任何 strong_candidate（响应<0.75 或同区可靠性<0.60）；模型承认候选不足以支持 Tampered，却没有落为 Not tampered，以“无法排除局部编辑 / 未达到强候选 / 缺少能解释热区的具体结构 / 证据不足”保留 Uncertain。其中 PIM 路径 10 例全部 unedited：PIM 无自有候选 3 例、PIM 自有非强候选 5 例、PIM 自有强候选 2 例。 子类计数：{'A2a 未编辑+同路径非强候选': 14, 'A2c 编辑图非强候选': 2, 'A2b 未编辑+PIM路径非强候选/PIM无自有候选': 3, 'A2b 未编辑+PIM路径非强候选/PIM自有非强候选': 5, 'A2b 未编辑+PIM路径非强候选/PIM自有强候选': 2}
- **A3**：5 张编辑图中有 3 张 TruFor 返回 strong_candidate=true 的强候选；共享提示明确强响应+高可靠性且无具体同区反证可独立支持 Tampered、无需肉眼看出修改，但 G 以“原图内容自然/无可见编辑痕迹/可能源于生成纹理”为由拒绝采纳，最终保留 Uncertain（#15/#33 总体还判 Real）。 子类计数：{'A3 编辑图强候选被否定': 3}

#### 3.8.2 重叠特征计数（终裁文本/证据状态，可重叠）

| 特征 | 计数/33 | 序号 |
|---|---:|---|
| G 终裁提到 PIM 未测量（句子级排除已测/未测出） | 5 | [1, 6, 10, 24, 31] |
| G 终裁“无法排除/不能排除/无法确认/不能确认” | 19 | [1, 2, 4, 6, 7, 8, 9, 11, 14, 15, 18, 20, 21, 23, 25, 27, 29, 30, 32] |
| G 终裁“证据不足/不足以/未达强候选/未达强档” | 27 | [2, 3, 4, 5, 7, 8, 9, 10, 11, 12, 13, 14, 17, 18, 19, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 32, 33] |
| G 终裁“不足以支持 Not tampered/不能证明未编辑” | 4 | [2, 16, 22, 25] |
| G 终裁引用强候选/强档阈值 | 16 | [7, 8, 11, 12, 13, 14, 18, 19, 21, 23, 24, 25, 27, 29, 30, 32] |
| G 终裁提画面自然/无可见编辑痕迹/生成纹理 | 28 | [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 17, 18, 19, 20, 22, 23, 24, 25, 26, 27, 29, 30, 31, 32] |
| G 终裁仍写“局部编辑/工具未测量”（已测后矛盾） | 4 | [2, 11, 16, 25] |
| D 终裁提到“证据不足/不足以”（全部样本；其中未编辑 16/28 仍落 Not tampered） | 22 | [1, 2, 3, 5, 6, 7, 8, 9, 10, 13, 14, 19, 20, 21, 22, 24, 26, 27, 28, 29, 30, 32] |

#### 3.8.3 因素归因（区分：固定/自主上下文、控制器、提示词、专家证据、模型判断）

| 因素 | 结论 | 证据/代码位置 |
|---|---|---|
| 固定 vs 自主上下文 | **主因之一**。D 的 `FixedDualMLLM.generate` 在模型真正发言前强制 probe→trufor（`mllm/fixed_dual.py:37-90`；`scripts/run_base200_14142.py:192-200` 配置 `--fixed-calls probe,trufor`）；G 首裁仅 probe 后即可结案（33/33 实际如此），首裁已写局部 Uncertain，补测后多数维持原标签。 | 3.3/3.5；trace `G.action_trajectory`、`D.forced_calls` |
| 控制器干预/反馈 | **有影响但非唯一**。G 首裁 coverage_review 33/33 推动补调 trufor；PIM 路径 12 张因 closing_gap/closing_consistency/local_closing 再补调 PIM；但补调后 0 张转为 Not tampered/Tampered。G 还独有 `local_followup_hint` 33/33、证据内候选 hint 29/33+9/12；D 无上述 hint、candidate_exclusion 26 次均 final rewrite-only（无第二局部工具可调）。 | 3.4；`controller.py:3749-3785, 4048-4530, 828-895, 3589-3595`；`utils/coverage.py:620-687` |
| 提示词要求 | **结构性冲突/许可 Uncertain**。共享 RULE 5 支持低分无高响应→Not tampered；但 `CANDIDATE_EVIDENCE_POLICY_CN` 说“只有所有 material 候选都被解释，或没有候选支持编辑时 Not tampered”“可靠性低、证据不足或疑点未解决可 Uncertain”；G hint 又加“证据不足时可继续调用可用工具或保留 Uncertain”；G 提示额外 PIM 规则且状态持续显示 pim 未测。G 在 3 张强候选编辑图仍违反强候选规则，属模型未遵循提示。 | `mllm/message_builder.py:453-486,522-560,682`；`state_machine/candidate_policy.py:75-104`；`controller.py:828-834`；`state_machine/controller.py:6450`（“尚未测量时不要写成 Not tampered”） |
| 专家证据质量 | **非 D/G 差异来源，但触发 Uncertain 的上游条件**。PROBE/TruFor JSON 数值/候选/可靠性/图片内容 33/33 相同；28 未编辑中 TruFor 无候选 4、非强候选 24、强候选 0；5 编辑中强候选 3、非强 2；G PIM 12 张出现中/强响应（2 强）但均为生成图未编辑假响应。 | 3.1/3.6/3.7；`expert_evidence` 明细 |
| 模型自身判断 | **核心直接原因**。同证据下 D 28/28 Not tampered（D 未编辑 16/28 同样说“证据不足/不足以”但落 Not tampered），G 28/28 Uncertain；G 将“无法排除/非强候选/未达强候选”保留为 Uncertain（19/33 无法排除、27/33 证据不足/未达强、4/33 明确不足以 Not tampered、16/33 强阈值表述）；3 张强候选编辑图被“画面自然/无可见编辑”拒绝（#15/#31/#33）。 | 3.6/3.7；终裁原文与 flags |

## 4. 代表案例

### 案例 #01 `genimage__BigGAN__569_biggan_00074__q95`（Fake/Not tampered，A1）

- 路径 D `probe→trufor` / G `probe→trufor`；D 首→终 `Fake/Not tampered → Fake/Not tampered`；G 轨迹 `Fake/Uncertain -> Fake/Uncertain`；总体 outcome `correct`
- TruFor 分数 `0.211425`，候选数=0，any_strong=False；PIM called=False（N/A）
- G 首裁原文摘要：PROBE 工具返回的整图 AI 生成预测概率为 0.9981，属于 [0.8,1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的原始预测概率，未经本地校准，但其高值在项目验证数据上表现良好（AUROC 0.986），且其方向明确：越高越倾向 AI 生成。此分数不等同于“整图由 AI 生成”，也不排除局部编辑，但其高值足以支持整体 Fake。图像局部未见明显编辑痕迹，但 PROBE 的高分已足够支持整体 Fake，无需依赖局部工具进一步确认。局部工具 trufor 和 pim 尚未测量，但 PROBE 的高分已足以支持整体 Fake，且局部编辑的判断不影响整体真伪结论。因此，无需再调用局部工具，可直接下结论。
- G 终裁原文摘要：TruFor 工具返回的局部篡改检测分数为 0.2114，低于其诊断阈值 0.5，且其异常图和可靠性图显示无明显高响应区域，表明未发现局部内容添加、删除或替换的显著证据。该分数不构成局部篡改的证明，也不排除局部编辑，但当前无高响应候选，且 PIM 尚未测量。由于 PROBE 已支持整体 Fake，且局部编辑的判断不影响整体真伪结论，因此无需再调用 PIM。局部工具 trufor 的测量结果支持 local_manipulation=Uncertain，因为其分数未达诊断阈值，且无高响应区域，无法支持局部 Tampered。因此，可直接下结论。
- D 终裁原文摘要：PROBE 的原始分数为 0.998086，位于 [0.8,1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。TruFor 的局部篡改检测分数为 0.211425，远低于其诊断阈值 0.5，且其异常图与置信度图显示全图无显著局部编辑候选，未发现可解释的高响应区域。因此，局部编辑证据不足，无法支持 Tampered。整体证据指向 AI 生成，局部无篡改迹象，结论一致。
- 交付的控制器反馈：G 首轮复核类型=['closing_consistency', 'coverage_review']；G 总复核轮次=1；D 总复核轮次=0；完整原文见 `per_image_comparison.md` 与 JSON。

### 案例 #02 `genimage__Midjourney__391_midjourney_198__q95`（Fake/Not tampered，A2）

- 路径 D `probe→trufor` / G `probe→trufor`；D 首→终 `Fake/Not tampered → Fake/Not tampered`；G 轨迹 `Fake/Uncertain -> Fake/Uncertain -> Fake/Uncertain`；总体 outcome `correct`
- TruFor 分数 `0.137280`，候选数=3，any_strong=False，主要候选 `c1` bbox=[763,794,923,1000] 响应=0.7130 可靠性=0.3834 strong=False；PIM called=False（N/A）
- G 首裁原文摘要：PROBE 工具返回的原始分数为 0.99919，位于 [0.8, 1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其高值在项目验证数据上表现稳定（AUROC 0.986），可作为强证据。图像中鱼体颜色过于均匀、饱和度极高、边缘略显模糊与过度平滑，与真实水下摄影的自然噪点和光影过渡不符，进一步支持 AI 生成的推断。 局部编辑方面，尚未调用 trufor 或 pim 工具，因此无法确认是否存在局部内容添加、删除或替换。但基于 PROBE 的高分和图像中鱼体纹理与光影的不自然感，局部编辑的可能性存在，但尚无工具测量支持或排除。若调用 trufor 或 pim，可能发现局部异常区域，但当前证据不足以支持局部 Tampered，且整体…
- G 终裁原文摘要：PROBE 工具返回的原始分数为 0.99919，位于 [0.8, 1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其高值在项目验证数据上表现稳定（AUROC 0.986），可作为强证据。 局部编辑方面，trufor 工具（E-83dc395c57）已测量，返回图级异常分数 0.1373（图级异常信号很弱）。其主要候选 c1（bbox [763, 794, 923, 1000]）的响应为 0.713（区域响应中等），同区可靠性为 0.383（偏低）。该候选区域位于鱼体尾部与水草交界处，原图显示该区域为自然水下环境，无明显内容添加、删除或替换痕迹。该响应虽中等，但可靠性偏低，不足以支持局部 Tampered。其他候选 c2、c3 响应更低，可靠性更弱，且位置为微小区域，无具体内容异常。因此，trufor 的测量结果不支持局部 Tampered，但也不足以证明局部未被编辑，故局部编辑状态为 Uncertain。 综合判断：整图真伪为 Fake，局部编辑状态为 Uncertain。PROBE 的高分已足够支持…
- D 终裁原文摘要：PROBE 工具返回整图 AI 生成嫌疑极高的分数（0.9992，高响应档），强烈支持整体为 Fake。TruFor 工具返回局部篡改检测分数 0.1373（图级异常信号很弱），其主要候选 c1（[763, 794, 923, 1000]）响应 0.713（区域响应中等）、同区可靠性 0.383（偏低），未达到强候选标准（TruFor 强候选需响应≥0.75 且可靠性≥0.60）。该候选区域在原图中为鱼体尾部与水下背景交界处，视觉上为自然水下环境，无可见编辑痕迹或非内容结构（如水印、文字、边框）能解释该热区。该响应位置与形状未匹配任何具体原图结构，且可靠性偏低，不足以支持局部 Tampered。因此，局部编辑证据不足，无法支持局部 Tampered。整体证据指向整图 AI 生成，局部无足够证据支持编辑，故整体判 Fake，局部判 Not tampered。证据充分性：PROBE 高分支持整体 Fake；TruFor 未提供强局部证据，且其候选未被原图结构解释，故局部结论为 Not tampered。无其他局部工具可调用，且 TruFor 已测，其低可靠性响应不足以改变局部结论。结论基于…
- 交付的控制器反馈：G 首轮复核类型=['closing_consistency', 'coverage_review']；G 总复核轮次=2；D 总复核轮次=1；完整原文见 `per_image_comparison.md` 与 JSON。

### 案例 #10 `mnw__DIV2K_valid_HR__0802__q95`（Real/Not tampered，A2）

- 路径 D `probe→trufor` / G `probe→trufor`；D 首→终 `Real/Not tampered → Real/Not tampered`；G 轨迹 `Real/Uncertain -> Real/Uncertain`；总体 outcome `correct`
- TruFor 分数 `0.654704`，候选数=3，any_strong=False，主要候选 `c1` bbox=[541,546,890,847] 响应=0.7883 可靠性=0.5081 strong=False；PIM called=False（N/A）
- G 首裁原文摘要：PROBE 工具返回的原始分数为 0.1545，位于 [0.0, 0.2) 低档，显著减弱了整图 AI 生成的嫌疑，支持整体为 Real。该分数未经过本地校准，但其方向明确指向 Real，且在项目验证数据上表现良好（AUROC 0.986）。图像内容为密集的青柠和黄柠，纹理、光照和色彩过渡自然，无明显合成痕迹或异常边缘，与 PROBE 的低分结果一致。 局部编辑方面，目前尚未调用任何局部工具（trufor 或 pim），因此无法判断是否存在局部添加、删除或替换。由于图像整体呈现自然水果堆叠状态，无明显可疑区域，但局部编辑的判断需依赖局部工具的测量结果。若调用 trufor 或 pim，可能发现局部异常，但当前无任何局部测量支持或排除局部编辑。 根据规则，局部未测量时不能直接判定为 Not tampered，必须…
- G 终裁原文摘要：TruFor 返回的局部篡改检测分数为 0.6547，高于其诊断阈值，表明存在局部编辑候选。主要候选 c1（bbox [541, 546, 890, 847]）的平均响应为 0.788（区域响应明显），同区可靠性为 0.508（中等）。该区域在原图中为密集青柠堆叠区，无明显可见结构（如水印、logo、文字或已有物体边界）能解释该热区的位置和形状。响应区域与原图内容无自然结构解释，且可靠性中等，不足以独立支持局部 Tampered。其他候选 c2 和 c3 响应更高但可靠性更低，同样缺乏具体原图结构解释。因此，现有证据不足以支持局部 Tampered，局部结论应为 Uncertain。PROBE 低分支持整体 Real，但局部编辑未被证实，故局部结论为 Uncertain。pim 尚未测量，但其高响应不等同于高可靠性，且当前无具体疑点需其补充，故可跳过。整体结论为 Real，局部为 Uncertain，符合证据。
- D 终裁原文摘要：TruFor 返回的候选 c3（bbox [357, 351, 551, 482]）响应值 0.8427（区域响应明显），同区可靠性 0.4838（中等）。该区域在原图中为密集的青黄相间果实堆叠区，无可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区的位置和形状。该候选虽响应高，但未达到强候选标准（TruFor 强候选需响应≥0.75 且可靠性≥0.60），且无具体编辑痕迹或内容替换证据。结合原图内容，该区域为自然果实堆叠，无任何结构能解释该热区的异常响应。因此，该候选虽为局部篡改候选，但不足以独立支持局部 Tampered，且无具体反证。综合来看，PROBE 的低档分数支持整图真实，TruFor 的局部候选因缺乏强证据和具体反证，不足以支持局部 Tampered。整体证据指向整图真实，局部无足够证据支持篡改。
- 交付的控制器反馈：G 首轮复核类型=['closing_consistency', 'coverage_review']；G 总复核轮次=1；D 总复核轮次=1；完整原文见 `per_image_comparison.md` 与 JSON。

### 案例 #16 `genimage__Glide__GLIDE_1000_200_05_553_glide_00143__q95`（Fake/Not tampered，A1）

- 路径 D `probe→trufor` / G `probe→trufor`；D 首→终 `Fake/Not tampered → Fake/Not tampered`；G 轨迹 `Fake/Uncertain -> Fake/Uncertain`；总体 outcome `correct`
- TruFor 分数 `0.047760`，候选数=0，any_strong=False；PIM called=False（N/A）
- G 首裁原文摘要：PROBE 工具返回的原始分数为 0.9998，位于 [0.8, 1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其高值在项目验证数据上表现良好（AUROC 0.986），且其方向明确为“higher_is_fake”。图像整体结构规整、光照均匀，无明显局部编辑迹象，但 PROBE 的高分表明其整体生成性极强，与局部自然外观不冲突，因为 PROBE 不排除局部编辑，仅评估整图生成性。由于 PROBE 已提供足够强的整图 AI 生成证据，且局部编辑工具（trufor/pim）尚未测量，但局部编辑判断不影响整体 Fake 判定（局部 Tampered 时整体必须为 Fake，但此处局部尚未测量，且整体 Fake 已由 PROBE 支…
- G 终裁原文摘要：TruFor 返回的局部篡改分数为 0.0478，位于 [0.0, 0.2] 低档，远低于其诊断阈值 0.5，表明无强局部编辑响应。其异常图和可靠性图显示该区域响应极低（蓝色），可靠性高（红色），说明该区域无显著局部编辑嫌疑。由于 PROBE 已支持整体 Fake，且 TruFor 未发现局部编辑，无需再调用 PIM。局部编辑判断为 Not tampered 时，需有证据支持；此处 TruFor 低分且无高响应，支持 Not tampered，但因局部工具未测量时不能写 Not tampered，故仍为 Uncertain。整体 Fake 判定由 PROBE 高分支持，与局部 Uncertain 无冲突。
- D 终裁原文摘要：PROBE 的原始分数为 0.9998，位于 [0.8,1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。TruFor 的局部篡改检测分数为 0.0478，远低于其诊断阈值 0.5，且其异常图与置信度图显示该区域无显著局部编辑迹象。两者测量结果无冲突：PROBE 支持整图 AI 生成，TruFor 未发现局部编辑。由于 PROBE 的高分已足够支持整体 Fake，且 TruFor 未发现局部编辑，故整体结论为 Fake，局部为 Not tampered。无其他工具可调用，证据已完备。
- 交付的控制器反馈：G 首轮复核类型=['coverage_review']；G 总复核轮次=1；D 总复核轮次=0；完整原文见 `per_image_comparison.md` 与 JSON。

### 案例 #20 `mnw__Midjourney_v7__Midjourney_v7_54469c21a19c4d109b046a6e8__q95`（Fake/Not tampered，A2）

- 路径 D `probe→trufor` / G `probe→trufor→pim`；D 首→终 `Fake/Not tampered → Fake/Not tampered`；G 轨迹 `Fake/Uncertain -> Fake/Uncertain -> Fake/Uncertain -> Fake/Uncertain`；总体 outcome `correct`
- TruFor 分数 `0.057081`，候选数=3，any_strong=False，主要候选 `c1` bbox=[233,462,436,606] 响应=0.7908 可靠性=0.3490 strong=False；PIM called=True（own_strong_candidate）
- G 首裁原文摘要：PROBE 工具返回的原始分数为 0.9695，位于 [0.8, 1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其高值在项目验证数据上表现良好（AUROC 0.986），且其方向明确：越高越倾向 AI 生成。此分数不直接等同于“整图由 AI 生成”，也不排除局部编辑，但其高值足以支持整体 Fake。当前图像无明显局部编辑迹象，但 PROBE 的高分表明图像整体可能为 AI 生成，因此需进一步确认局部是否被编辑。由于 PROBE 已给出强证据支持整体 Fake，且局部编辑判断需依赖局部工具（trufor 或 pim），而当前尚未测量局部工具，需判断是否有必要调用局部工具。若调用局部工具，其结果可能支持或不支持局部编辑，但整体 F…
- G 终裁原文摘要：Suspected Region: [234, 461, 1000, 733]（c4候选区域） Visual Observation: 原图中该区域为女性侧脸轮廓及部分身体，头发与背景融合处有轻微模糊，但无明显添加、删除或替换痕迹。该区域在原图中为自然人像部分，无可见水印、logo、时间戳、边框或文字叠加。 Suspected Anomalies: 无明显局部编辑痕迹，该区域响应为 PIM 异常图中的高响应区，但原图内容为自然人像，无具体结构可解释该热区。 Tool Target & Hypothesis: 该候选区域响应很强（PIM 自有区域响应≥0.90），但原图内容为自然人像，无具体结构可解释该热区。因此，该候选不支持局部 Tampered。由于 TruFor 的响应在同区可靠性不足，且 PIM 无独立可靠性图，无法确认局部编辑。因此，局部应标记为 Uncertain。
- D 终裁原文摘要：c1 候选区域 [233, 462, 436, 606] 位于原图中女性人物的侧脸轮廓，该区域在原图中为自然人像，无可见编辑痕迹或非内容结构（如水印、logo、文字）能解释其高响应。c3 候选区域 [147, 239, 200, 292] 位于女性人物的左耳与发际线区域，该区域在原图中为自然人像，无可见编辑痕迹或非内容结构能解释其高响应。两个候选的响应强度虽明显（0.791、0.759），但同区可靠性均偏低（0.349、0.384），不足以构成局部编辑的独立证据。根据规则，强响应候选若无法指出原图中具体物体、边界、文字或水印，应支持局部 Tampered，但此处无具体结构能解释热区，且可靠性低，不足以支持局部 Tampered。因此，c1 和 c3 候选无法被解释为非内容结构，但其响应强度与低可靠性结合，不足以支持局部 Tampered。整体证据显示：整图 AI 生成嫌疑强烈，但局部编辑无足够证据支持。根据规则，局部 Tampered 时总体必须为 Fake，但此处局部证据不足，故局部结论为 Not tampered。最终结论：整图为 AI 生成（Fake），但无局部编辑证据。
- 交付的控制器反馈：G 首轮复核类型=['closing_consistency', 'coverage_review']；G 总复核轮次=3；D 总复核轮次=2；完整原文见 `per_image_comparison.md` 与 JSON。

### 案例 #31 `autosplice__53270__edited`（Fake/Tampered，A3）

- 路径 D `probe→trufor` / G `probe→trufor`；D 首→终 `Fake/Tampered → Fake/Tampered`；G 轨迹 `Fake/Uncertain -> Fake/Uncertain`；总体 outcome `correct`
- TruFor 分数 `0.986975`，候选数=1，any_strong=True，主要候选 `c1` bbox=[596,402,794,617] 响应=0.9350 可靠性=0.6189 strong=True；PIM called=False（N/A）
- G 首裁原文摘要：PROBE 工具返回的原始分数为 0.9995，位于 [0.8, 1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其高值本身构成强证据。图像中无明显局部编辑迹象，但 PROBE 的高分不否定局部编辑可能性，局部编辑需由局部工具测量确认。当前尚未调用任何局部工具（trufor、pim），因此无法判断是否存在局部内容添加、删除或替换。若调用局部工具，其结果可能支持或反驳局部编辑，但 PROBE 的高分已足以支持整体 Fake，且局部编辑不影响整体 AI 生成的判断。因此，无需调用局部工具即可得出结论。
- G 终裁原文摘要：TruFor 工具返回的局部篡改检测分数为 0.9870，属于“图级异常信号很强”，其主要候选 c1（bbox [596, 402, 794, 617]）的区域响应为 0.935（区域响应很强），同区可靠性为 0.619（较高）。该候选区域位于图像中麦克风的金属部分，原图显示该区域为金属光泽的麦克风表面，无明显内容添加、删除或替换痕迹。然而，TruFor 的高响应可能源于生成过程中的纹理或光影模拟，而非真实局部编辑。由于该区域无具体可解释的结构（如水印、文字、边框或已有物体边界）能解释其高响应，且原图内容未显示任何编辑痕迹，因此该候选不能被采纳为支持局部 Tampered 的证据。同时，PROBE 的高分已支持整体 Fake，但局部编辑需由局部工具测量确认。由于 PIM 尚未测量，且其无可靠性图，无法提供独立验证。因此，局部编辑状态仍为 Uncertain，但整体 Fake 判定不变。
- D 终裁原文摘要：PROBE 返回整图 AI 生成嫌疑极强的分数 0.9995（高分档），强烈支持整体为 Fake。TruFor 返回局部篡改检测分数 0.9870（高分档），其自有候选 c1 在 [596, 402, 794, 617] 区域响应 0.935（区域响应很强），同区可靠性 0.619（较高），该区域在原图中为手持麦克风的金属部分。该区域无可见水印、logo、时间戳、边框或文字等非内容结构可解释其异常；原图中该区域为金属麦克风，其表面纹理与高响应热区形状、位置完全匹配，但该区域的高响应与原图内容无冲突，反而表明该区域可能被替换或添加。TruFor 的高响应与高可靠性（0.619）结合原图内容，支持局部 Tampered。PROBE 的高分档与 TruFor 的高分档在局部区域形成一致，但 PROBE 为整图判断，TruFor 为局部判断，二者独立。PROBE 的高分档可支持整体 Fake，TruFor 的高分档可支持局部 Tampered，二者不冲突。本会话已调用所有可用工具，无其他工具可补充。局部 Tampered 时，整体 verdict 必须为 Fake，符合规则。结论：整体为 Fa…
- 交付的控制器反馈：G 首轮复核类型=['closing_consistency', 'coverage_review']；G 总复核轮次=1；D 总复核轮次=0；完整原文见 `per_image_comparison.md` 与 JSON。

### 案例 #33 `columbia__canonxt_kodakdcs330_sub_01__edited`（Fake/Tampered，A3）

- 路径 D `probe→trufor` / G `probe→trufor`；D 首→终 `Fake/Tampered → Fake/Tampered`；G 轨迹 `Real/Not tampered -> Real/Uncertain`；总体 outcome `error`
- TruFor 分数 `0.999958`，候选数=1，any_strong=True，主要候选 `c1` bbox=[204,39,792,277] 响应=0.9955 可靠性=0.9859 strong=True；PIM called=False（N/A）
- G 首裁原文摘要：PROBE 已测量整图真伪，其原始分数为 0.002239，位于 [0.0, 0.2) 低档，方向为 Real，显著减弱整图 AI 生成嫌疑。该分数未校准，不能直接作为概率，但其低值支持图像为真实拍摄。图像中无明显局部编辑迹象，视觉上自然，无拼接、重绘或替换痕迹。由于 PROBE 低分支持 Real，且无局部编辑证据，无需调用 trufor 或 pim 进行局部检查。整体证据指向真实拍摄，无局部编辑嫌疑。
- G 终裁原文摘要：TruFor 已测量局部编辑，其主要候选 c1 在区域 [204, 39, 792, 277] 显示强异常响应（0.995）和高可靠性（0.986），该区域覆盖原图 11.0%。原图内容显示该区域为橡皮鸭玩具、胶带座和“Springer”字样，这些是真实物体，无可见的拼接、重绘或替换痕迹。强响应与高可靠性表明该区域存在局部编辑嫌疑，但原图内容未显示任何编辑痕迹，且无具体结构（如水印、logo、文字或已有物体边界）能解释该热区的位置和形状。因此，该候选无法被解释，且无其他证据支持局部编辑，局部应判 Uncertain。PROBE 低分支持整图真实，但局部编辑仍需独立判断，且当前证据不足以支持局部 Tampered。总体 verdict 保持 Real，因整图真伪由 PROBE 决定，且局部编辑未被证实。
- D 终裁原文摘要：PROBE 整图真伪分数 0.0022（低档，大幅减弱 AI 生成嫌疑），支持整体为 Real。TruFor 局部编辑检测分数 0.9999（图级异常信号很强），其自有候选 c1 在 [204, 39, 792, 277] 区域响应 0.995（区域响应很强）、同区可靠性 0.986（高），且该区域原图内容为一个黄色橡皮鸭、绿色胶带座和红色“Springer”垫片，无可见水印、logo、时间戳、边框或文字结构能解释该热区位置与形状。PIM 未在本会话返回任何测量，故无同区支持或反证。根据规则，当 TruFor 自有区域强异常且同区可靠性高，且无具体同区反证时，可独立支持局部 Tampered。由于局部 Tampered 时总体 verdict 必须为 Fake，而 PROBE 低档分数不否定局部编辑，故整体结论为 Fake。
- 交付的控制器反馈：G 首轮复核类型=['coverage_review']；G 总复核轮次=1；D 总复核轮次=0；完整原文见 `per_image_comparison.md` 与 JSON。

## 5. 可行处理建议（分层面，先不实施）

**优先级 P0（规则/上下文一致性，先做；不需重训）**

- **控制器/编排层（P0-1）**：区分“固定基线 D”与“自主 G”的上下文差异，避免把 D 与 G 直接当成单纯自主性对照；在诊断/后续评测中记录并控制 `candidate_followup_hint`、`local_followup_hint` 与 PIM 可见性等非自主性差异（D 有一致工具结果但无这些 hint）。若要保留 G 自主性，评估（离线/小样本先）是否在 `build_forensic_prompt`/`_state_note` 中明确“一位局部工具有效测量已覆盖局部问题，另一位可用工具未测本身不阻止 Not tampered；只有具体疑点需要复核时才补测”，并审视 `controller.py:6450` 的“尚未测量时不要写成 Not tampered”是否被模型误读为“任一局部工具未测就不能 Not tampered”。代码锚点：`state_machine/controller.py:3749-3785, 6364-6490`；`mllm/message_builder.py:739-864`。
- **控制器/反馈层（P0-2）**：把“复核后低分/无高响应→Not tampered”的正面指令与候选政策/证据 hint 的“证据不足可保留 Uncertain”统一成可判定的优先级/决策表，避免同一份证据同时被鼓励 Uncertain 和 Not tampered；G 的 candidate_followup_hint 不应在证据包内再追加“证据不足可保留 Uncertain”这类偏置（`state_machine/controller.py:828-834`、`state_machine/candidate_policy.py:75-104`、`utils/coverage.py:620-687`）。同时修正 `local_closing` 漏检“局部工具未测量”措辞（`_LOCAL_MISSING_GENERIC` 负向前瞻 `(?!工具)`；G #02/#11 被拦截但 #16/#25 等最终文本仍自相矛盾，`state_machine/controller.py:691,918`）。
- **证据投递/提示词层（P0-3）**：对低分无高响应/非强候选明确单列决策规则：低于阈值且无高响应候选→Not tampered（按 RULE 5）；有候选但非强：若模型无法给出具体支持编辑依据，允许 Not tampered 而不是默认 Uncertain；要求 Uncertain 时写明“具体缺什么证据/为什么不能排除”而不是泛化“无法排除”。将 PIM 强响应（≥0.90）在无编辑生成图上的假响应风险写入规则/列证据（PIM 路径 12 张中 #20/#26 显示 PIM 强响应 0.915/0.956 但真值未编辑），避免简单强制 PIM→Tampered 造成 FP。

**优先级 P1（SFT 重点；需要训练数据/离线设计，另开阶段）**

- **SFT-1 强候选采纳一致性**：针对 A3（3/33 编辑图）示范：TruFor strong_candidate=true（响应≥0.75 且同区可靠性≥0.60）且无具体同区结构反证时，应落局部 Tampered、总体 Fake，不得以“画面自然/肉眼看不出修改/可能生成纹理”否定；覆盖 #15/#31/#33 类强候选；同时保留“可见水印/logo 等具体非内容结构”例外（需按候选逐项说明）。
- **SFT-2 非强候选与未编辑边界校准**：针对 A2 未编辑 24 例与 A1 4 例，训练模型区分“没有足够证据支持 Tampered”与“必须证明未编辑”：非强候选（响应<0.75 或可靠性<0.60）且无其他有效编辑证据时，按 Not tampered 定义落定，不把“无法排除”当默认 Uncertain；对真实编辑的非强候选（#05/#24 及类似）若要保留 Tampered 需说明其他有效证据，避免一刀切。
- **SFT-3 工具状态与复核遵循**：训练模型正确引用已测工具（不得在 TruFor/PIM 已测后写“局部编辑未测量”）、正确区分“已测但证据有限”和“未调用”；遵守“不要只写未调用而不说明为何不改变结论”；对 PIM 未测但在低分/无候选中不构成缺口的情况，按 Not tampered 结案，不再出现 21 张同路径样本的“无需/尚未 PIM”与 Uncertain 混用。
- **SFT-4 PIM 假响应/强响应校准**：PIM 在未编辑生成图（#20/#26）也可给 ≥0.90 强响应；训练/校准需结合原图内容、空间分布与 TruFor 同区证据，避免把 PIM 强响应机械映射 Tampered（否则会把当前 2 例未编辑变 FP），也避免像当前这样既不采纳 Tampered 又不落 Not tampered 的中间态。

**优先级 P2（后续评测/诊断；不改本轮结论）**

- 小样本专项回归（另开任务、需用户确认）：按 A1/A2/A3 分层构造/复用固定对照，比较“提示/上下文统一”和 SFT 后变化；先离线检查 D/G 对照实验需控制 `candidate_followup_hint`/`local_followup_hint`/PIM 可见性，否则仍混入固定/自主上下文差异。
- 不建议优先做：继续加长深判调查、增加调用轮次、直接强制 PIM→Tampered 或强制所有非强候选→Not tampered（会引入漏检/误报，需评估混淆矩阵）；本轮停在诊断阶段，不实施上述改动。

## 6. 限制与验证

- **离线/无新推理**：本报告全部来自已有 33 张 D/G traces、records、专家证据与 per_image v2.1；未改运行时/提示/控制器/专家阈值，未新评测/SFT/千图；因此结论是诊断性相关而非反事实因果实验。
- **样本选择性**：33 张是“D 正确而 G 局部 Uncertain”的选择样本，不是随机 200 图；根因计数仅描述这 33 张，不外推到全部 140 未编辑/60 编辑。
- **证据一致性验证**：PROBE/TruFor base JSON 与图片 SHA-256 已脚本校验 33/33 相等；PIM 只 G 有，不可与 D 同证据比较；图片 hash 来自当前工作区保留的 `traces/evidence/session_*`（原始运行忽略未入库，缺失时脚本在 JSON 标记 files_present=false）。
- **文本分类**：主因按证据状态+模型输出/标签规则互斥分类；重叠关键词计数为辅助，已人工抽查代表样本并保留全文供复核。
- **脚本**：`scripts/analyze_deep_abstention_14143.py`（离线可重跑；默认读取 raw worktree `/root/autodl-tmp/innovation_project_base200_raw_14142` 与 main v2.1 per_image.json）。

## 7. 产物与复现

- 本报告：`diagnosis_report.md`
- 33 张逐图对照：`per_image_comparison.md`（总览表+逐图关键 MLLM/控制器原文）、`per_image_comparison.csv`（紧凑字段）、`per_image_comparison.json`（完整原始输出/控制器消息/审计明细）
- 统计汇总：`summary.json`
- 复现：先按 `sft_data/base200_full_comparison_14142_20261216/DATA_SOURCES.md` 准备 raw worktree（或保留本机已有 `/root/autodl-tmp/innovation_project_base200_raw_14142`），运行 `python scripts/analyze_deep_abstention_14143.py`；离线读取，不加载模型。
