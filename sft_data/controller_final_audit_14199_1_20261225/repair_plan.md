# §14.199.1 修复方案（仅方案；未实施）

> 作用域：正式版本冻结前的最小必要工程修复 + 可选整理项。  
> 原则：保留 MLLM 最终标签自主权；保留 last_check 语义复核的独立性；客观事实、协议、标签一致性检查始终开启；不改专家模型、阈值、融合公式、评测口径；不把 60/80 开发集当独立 holdout。  
> 证据索引：`failure17_summary.csv/json`、`failure17_cases/`、`evidence_citation_audit.csv`、`validation_pipeline_matrix.csv`、`historical_issue_matrix.csv`、`prompt_conflicts.csv`、`review/index.html`。

## 0. 优先级与冻结门槛

- **P0**：影响评测正确性/合法裁决误拒/真实状态或校验漏洞，冻结前必须修并完成离线回放 + 代表性真实验证。
- **P1**：高频格式重试、提示/解析协议冲突、审计状态语义错误，冻结前强烈建议修；不能无测试改变 V0/V1 基线行为。
- **P2**：重复、维护、历史遗留，低风险整理；可在冻结后做。
- **P3**：模型能力、专家能力、数据、SFT、长期研究；不通过控制器硬规则解决。

冻结前**无需**把全部 P2/P3 清空；必须完成 P0 全部、P1 中影响正式评测口径/格式成本/审计语义的项目，并通过 §14.199.3 回归。

## P0 项

### P0-1 EvidenceLedger 阈值/字段/不等式/指代作用域修复（合并原 P-12/P-15/PC-09/BD-1 周边数值边界）
- **问题编号**：F17-04/05/06/07/08/14；P-12/P-15/PC-09；AR/AS 边界；部分 F17-02/09。
- **表现与样本**：
  - F17-05 A1 `columbia...sub_13__authentic`：`TruFor 图级分数0.2197低于0.4弱信号阈值`，0.4 是合法 TruFor 图像分数分档边界，却匹配到候选 `c2.area_percent=0.4`，报 `misattributed_field`；raw Real 正确。
  - F17-06 A1 `columbia...sub_04__edited`：`且无可用工具可改变此结论` 被 `_TOOLS_EXHAUSTED_PATTERNS` 匹配为 `available_tools_claimed_exhausted`；这是充分性判断，不是工具耗尽声明；raw Fake 正确。
  - F17-08 A1 `a913...`：描述性不等式 `mean_response>0.77 / 可靠性<0.2 / 面积<0.002` 被当作非法规则阈值/虚构数值；实际交付 token 有对应数值，raw Real 正确。
  - F17-14 B1 `f05f...`：合法 TruFor 强档可靠性阈值 `0.60`（TruFor strong ≥0.75 AND reliability ≥0.60）未被识别，报 `fabricated_value`；raw Uncertain/truth Fake 错误，但校验误报。
  - F17-04 A1 `3ec3...`：`0.7` 近似匹配 c3 reliability `0.6756`，忽略 c1/c2 更高可靠性；纠正保留 `>0.9，>0.7` 又被报 `unsupported_rule_threshold`；raw Fake/Tampered 正确（条件性可恢复，需人工复核）。
  - F17-07 A1 `18fc...`：描述性不等式与 PIM 0.90 阈值作用域误判；raw Real 错误（不可恢复正确）。
  - F17-02/09：多专家句中“其”回指被重置，PIM `.766/.587` 被误归 TruFor；raw 标签错误但校验句法误报；F17-03 为真实错归属（TruFor 写 `.702`，实际 TruFor `.596`/PIM `.702`），应保留拒绝。
  - F17-01 A0：反馈列出“可用规则阈值 0.2/0.4/…/0.9”后，纠正复述这些数字，触发 5 次 `fabricated_value`（反馈诱导陷阱）。
- **文件/函数**：`utils/evidence_ledger.py:545-946`（`_allowed_rule_thresholds`, `_is_legal_threshold_comparison`, `_allowed_rule_thresholds_scoped`, `_rule_threshold_reference`），`1629-1822`（`findings`, `_rule_threshold_findings`, `_generic_measurement_findings`, `_sentence_findings`, `_direction_findings`），`1929-2110`（`_numbers_in`, `_check_number`）；`state_machine/validation_pipeline.py:478-711`（`_TOOLS_EXHAUSTED_PATTERNS` 等）；反馈文本 `validation_pipeline.format_objective_feedback`。
- **根因**：
  1. 合法阈值集合仅按窄上下文/关键词（PROBE_CONTEXT/“阈值”紧邻）开放，未按指标作用域共享 TruFor/PIM 规则阈值（0.2/0.4/0.6/0.8 分档、0.75/0.60 强档、0.90 PIM 强档、0.5 局部阈值）；
  2. 阈值与实测字段的数字匹配用最近专家/候选+容差，未要求明确字段名/候选 ID；`0.4` 被候选 area_percent 抢占；`0.7` 被单个低 reliability 候选抢占而忽略其他候选；
  3. 描述性不等式（>0.77、<0.2、<0.002）未与“规则阈值声明”区分；
  4. 句子主语/“其”回指跨专家、跨分句未保持；多专家同句歧义被直接判 defect；
  5. `无可用工具可改变此结论` 是目的/充分性从句，被裸子串 `无可用工具` 误命中；
  6. 反馈文本输出数字阈值清单，但后续校验不豁免来自反馈/规则说明的数字引用，形成反馈陷阱。
- **建议修改位置与前后逻辑（方案）**：
  - **前**：阈值短语/合法集局部匹配；数值归属按最近 token + 容差；描述性不等式当阈值；反馈数字被当模型自造数字。
  - **后**：
    1. 从 `candidate_policy.py`/EvidenceTokenizer 单一 `ThresholdSpec` 生成合法阈值表（指标、值、用途、允许短语），`_allowed_rule_thresholds_scoped` 按句子主语指标选择，不再依赖固定 PROBE_CONTEXT；
    2. 数值归属先做显式字段/候选 ID 绑定；无显式绑定时，只有“唯一候选/唯一专家满足且句子明确指标”才判 misattributed；多个候选/多专家或回指不明 → `ambiguous`（候选/审计级，不判 defect）；保留 F17-03 这类明确写错专家/字段的 defect；
    3. 不等式默认按描述性/策略阅读，只有明确“规则/阈值/必须/判定标准”措辞才进入规则阈值校验；数值需与 token 或合法阈值表一致，不被 `_check_number` 当虚构数值；
    4. `_TOOLS_EXHAUSTED_PATTERNS` 要求主语为工具可用性（如“没有可用工具/所有工具均不可用/无法调用”），排除“无可用工具可改变/影响/补足此结论”等充分性从句；同时保留真实预算/工具限制声明校验（BB-1）；
    5. 反馈中列出的合法阈值/用户系统说明进入 `feedback_reference_numbers` 集合，纠正文本引用时只校验其是否被标为规则阈值，不作为 fabricated_value；原始候选的虚构数字仍拒绝；
    6. 保持 `local_measured_claimed_unmeasured` 语义边界：仅匹配工具/测量状态声明，不匹配“局部编辑未检测/未发现”（见 P0-2）。
- **影响模式**：fast+deep 共用；A1 fast 直接恢复 3~4 个 raw 正确样本；B0 deep 可减少同类误拒/误改；V0/V1 均存在，修复属共享客观校验层。
- **风险/副作用**：放宽阈值/归属可能漏拦真实编造阈值/错归属（F17-03 必须保留拒绝）；用测试集固定真正错误样本，防止“宽到不拦”；改变反馈数字集不得让虚构数字借反馈洗白（仅限反馈中实际出现的数字，且需记录来源）。
- **必要单元测试**：F17-03 real misattribution 仍 defect；F17-04/05/06/08/14 不再误报；F17-07 校验不再误报但 raw 仍错；`0.4/0.6/0.75/0.90` 各作用域；描述性不等式；多候选歧义；反馈数字引用；F17-01 反馈清单复述不被判 fabricated。
- **离线回放**：在只读副本对 17 失败及 560 traces 的 `ledger.findings`/`validate_measurement_state` 回放，输出 before/after finding diff；不得改历史。
- **需要重跑模型？** 工程回放可验证“原始输出不再被误拒”；若实际采纳原始输出为新 formal，需按新版本重跑/重评（§14.199.3），不能把反事实当成绩。
- **验收标准**：P0 离线回放 F17-05/06/08/14 和 F17-04（条件）不再产生误拒 findings；F17-03 及真实错误仍拒绝；A1 fast 3~4 例 raw 正确可恢复（条件性 3ec3 单列）；无新增未解释阈值/归属误报。

### P0-2 same_region_citation 字段名/否定窗口修复（51724；BD-1/ENG-01）
- **问题编号**：F17-10；BD-1/ENG-01/P-09/BB-3。
- **样本**：B1 `autosplice__51724__authentic`（truth Real/Not tampered；raw Fake/Tampered 错误；formal SYSTEM_FAILURE）；B0 同样本含 `PIM尚未测量，但…PIM未在请求区域复现异常` 却 `evidence_check pass`（不对称）。
- **文件/函数**：`state_machine/controller.py:1808-1835`（`_SAME_REGION_CLAIM`, `_NEGATED_SAME_REGION`, `_UNMEASURED_HYPOTHETICAL`），`:2021-2323`（`_candidate_scoped_windows`, `_same_region_claim_text`, `_same_region_citation_findings`），`:2512+`（structured region）；feedback `_same_region_correction`。
- **根因**：`_SAME_REGION_CLAIM` 命中 TruFor 字段名“同区可靠性”；`_NEGATED_SAME_REGION` 未覆盖“未在该区域提供佐证/未检测到高响应/未复现/不能否定 TruFor 独立证据”；窗口把 TruFor 句子、PIM 否定句、“支持局部编辑”合并为同区联合支持；候选实际只有 TruFor 来源，PIM own candidates disjoint/no overlap。
- **前/后逻辑（方案）**：
  - 前：任意 `同区` + 双专家 + 支持篡改词 → defect。
  - 后：先移除/屏蔽 TruFor 字段术语（`同区可靠性`、`same-region reliability`）作为 claim 触发词；否定/缺少/未提供/未检测/未复现/不能否定/无同区支持窗口不视为肯定共同支持；仅当窗口含明确肯定 `TruFor+PIM 在该区域共同支持/同区重叠一致支持` 且候选有实际 mask 重合/包含或 per_source 联合归属才判 defect；保留不同区域误写共同支持的拒绝。
- **影响模式**：deep（fast无local/review same-region通常不触发）；B0/A1/B1共用校验器；V0/V1同。
- **风险/副作用**：否定识别过宽可能漏拦真正“同区共同支持”错误（F17-10 模型确实错误把 `PIM未在该区域提供佐证` 写在 reason，但非共同支持声明）；需正/负句测试集；不要把模型“PIM未测复现异常”本身放过（由 P0-4 处理测量状态）。
- **测试/回放**：51724 B1 原句与纠正句不再 region_citation；B0 51724 同句由 P0-4 处理；正例（虚构同区共同支持无 overlap）仍 defect。
- **重跑**：离线回放可验证；真实采纳需新版本回归。
- **验收**：F17-10 不再因字段名/否定句失败；原始 raw 仍为错误 Fake/Tampered，不能宣称恢复正确；B0/B1 诊断一致。

### P0-3 primary_evidence 契约统一：prompt schema + validator/parser 规范化（F17-12/13/16/17）
- **问题编号**：F17-12/13/16/17；BA-2/PCF-05；F-1 相邻。
- **样本**：B1 `mnw...0879`（raw Real/Not tampered 正确，却因 `probe(E-cf1fc161c4)` 等 3 次 `primary_evidence_unknown` 失败含 extra final-only）；`columbia...sub_13`（raw 正确，primary_evidence 组合 + 未调用PIM负向声明）；`c5f20...`（raw 错）；`d63c...`（raw 错）。
- **文件/函数**：`mllm/message_builder.py:197/206/213` schema 字符串；`state_machine/validation_pipeline.py:714-810 validate_primary_evidence`；`utils/parser.py` verdict primary_evidence 解析；`state_machine/controller.py` extra final-only 校验路径（~7981-8450）。
- **根因**：schema 只写 `["evidence_name1"]`，模型自然写成 `source(E-id)`；validator 只接受 exact evidence_id/source/alias/call_id，不解析复合字符串；纠正/extra final-only 重复同一格式，无法在该阶段重新学习。
- **前/后逻辑（方案）**：
  - 前：`probe(E-cf1fc161c4)` → unknown。
  - 后：prompt schema 给明确合法形式（首选 `evidence_id`；兼容 `source(E-id)` 明确示例）；validator/parser 在 source ∈ served 且 E-id ∈ evidence_chain 时规范化为该 evidence_id；对真实编造 ID、未测 source、failed source、空值仍拒绝；保持 `primary_evidence` 列表语义不改标签。
- **影响模式**：fast+deep 共用；A1 fast 少用该写法，主要恢复 B1；B0 deep 同 validator 也受益；V0/V1同。
- **风险/副作用**：过宽解析可能接受伪造组合，必须同时校验 source/E-id 都在已投递集合且归属一致；prompt 文本 hash 会变化（若改 schema 文案），需记录新 V0/V1 fast/deep hash 并做不影响 A1 fast 的 profile 测试。
- **测试/回放**：F17-12/13/16/17 离线校验；真实 unknown 虚构 ID 仍拒绝；额外 final-only 不再被格式卡住。
- **重跑**：F17-12 原始 raw 正确可离线确认；正式恢复需新版本回归。
- **验收**：0879 raw 双正确在修复后单次校验通过（离线反事实）；真实虚构引用拒绝率不降。

### P0-4 未调用工具负向声明/虚构预算限制校验（BA-1/BB-1/BB-3/F-1；与 P0-2 配套）
- **问题编号**：BA-1/BB-1/BB-3/F-1/P-02/P-15。
- **样本**：B0 `51724`（`PIM 尚未测量，但…PIM 未在请求区域复现异常` objective/evidence_check pass）；B1 `columbia...sub_13`、`d63c...`（同类未测 PIM 负向声明，虽另有失败原因）；历史 `b2ca...` B0（未耗尽却称预算和工具限制无法调用PIM）。
- **文件/函数**：`state_machine/validation_pipeline.py:283 _tool_claim_finding`, `478-711 validate_measurement_state`；`utils/evidence_parser`不存在则新增纯 claim parser；反馈 `format_objective_feedback`。
- **根因**：规则仅检查 measured→unmeasured/failed→positive/uncalled→positive，不检查 uncalled→negative/absence；预算/工具限制声明未与 tracker 可用性与剩余预算交叉核对。
- **前/后逻辑（方案）**：
  - 前：未调用 PIM 可写“未在该区域复现/未提供佐证”；未耗尽可写“预算/工具限制无法调用”。
  - 后：仅当文本明确断言未测工具“已提供阴性结果/在某区域未检测到/未复现异常”等事实性负向结果，且该工具未被调用、未在 evidence_chain 投递时，生成 `uncalled_tool_negative_claim` defect（不匹配计划/条件/假设“若调用PIM…”）；仅当文本声称预算耗尽/工具不可用且 tracker 显示可用/未耗尽时生成 `fabricated_budget_or_availability_claim`；若只是“不调用 PIM/无需补测/不影响结论”则允许。
- **影响模式**：fast+deep共用；V0/V1均存在；B0 51724 原 pass 将变成需纠正（正确性提升），B1 51724 与 P0-2 拆分避免重复反馈。
- **风险/副作用**：自然语言否定/条件句范围复杂，可能误伤“PIM未测量”正确说明；必须限定“负向测量结果断言”并排除纯未测说明；与 P0-1 `无可用工具可改变结论` 充分性句互斥测试。
- **测试/回放**：B0/B1 51724、F17-13/17；`PIM尚未测量` 单独说明不应误报；虚构 b2ca 预算限制应拦截。
- **验收**：未调用阴性/预算虚构声明不再 pass；正常计划/结案理由/未测说明不误伤。

### P0-5 certainty 字段校验与接受门/不静默归一化（Uncertain vs certainty）
- **问题编号**：PC-06/STATE-07；6 accepted 样本 B0 3/B1 3。
- **样本**：B0 `eb_gen_110_gecko__edited`, `autosplice__63067__authentic`, `columbia__canong3_canonxt_sub_15__edited`；B1 `autosplice__63067__authentic`, `1ea2a3f3647dd9dffbfe`, `d721a0f013541a565768`。
- **文件/函数**：`utils/certainty.py:29-66 certainty_issues`；`state_machine/controller.py:6200-6280, 6465-6505, 7079-7118, 8325-8345`；`validation_pipeline.evaluate_objective_facts`（接入点）。
- **当前行为**：6 会话 `certainty_check.status=failed`、`remaining_issues` 含 `certainty must be null when overall is Uncertain`，但 `final_status.verdict_accepted=True`；`certainty_issues` 对非法值返回 `(None, issues)`，controller 静默把 `final_verdict.certainty` 写为 `None`，与模型输出 certainty Medium/Low 不一致。
- **前/后逻辑（方案）**：
  - 前：certainty 仅一次非阻塞反馈，失败仍接受；非法 certainty 被规范为 None。
  - 后：将 certainty 合法性与 `Uncertain→null / Real|Fake→High|Medium|Low` 纳入 v3 objective required check（与 report missing 同类），失败只能在预算内纠正/extra final-only；不得在失败时静默写入 None 并接受；保留模型原始 certainty 在 `certainty_check.original_output`/raw audit，最终字段只取重验通过的 corrected_candidate；若产品选择只警告，则必须在 final_status 明确 `schema_warning` 且不得把非法值改写为 None 冒充合法（二选一需用户决策，默认建议阻塞）。
- **影响模式**：deep（fast不输出 certainty）；B0/B1共用校验；V0/V1均可能存在。
- **风险/副作用**：可能新增少量 deep 系统失败（若模型拒绝纠正）；必须先离线回放 6 样本，验收“不再静默接受且无错误标签改动”；不可因 certainty 改变标签选择（提示明确不得为字段合法改判）。
- **测试/回放**：6 样本；非法 certainty/非法 confidence 字段；Uncertain+null 保持接受；Real/Fake+High 保持 pass。
- **验收**：0 例 `certainty_check.status=failed` 且 accepted；最终 certainty 与 corrected_candidate 一致；raw 与 audit 均保留原始值。

### P0-6 快判失败记录字段补齐：`verdict_validation_failed` 传播与 abstention/audit 一致性
- **问题编号**：新发现（STATE-06，PC-06/BA-11 关联）；V0/V1 共用；影响 fast A0/A1 全部9个 validation_failed 会话的审计原因。
- **样本**：A0 `44747`, `eb_gen_016`, `1dcc`；A1 `3ec3`, `columbia_sub13`, `sub04`, `18fc`, `a913`, `d63c`。`final_status.validation_failed=true` 但 `final_verdict.verdict_validation_failed` 缺失（None）；`abstention_reasons.overall` 把 raw Uncertain 的 A0 2/A1 1 判为 `model_active_abstention`、把 raw Real/Fake 其余判为 none，而不是 `system_execution_failure`（B1 8例则正确为 system_execution_failure）。
- **文件/函数**：`state_machine/controller.py:7470-7535`（final_verdict 组装仅在 validation_payload 非 None 时写字段）、fast evidence-correction failure path (`~6820-7060`)、`7953/8446`（extra/deep路径）、`state_machine/investigation_audit.py:1303`、`state_machine/abstention_reasons.py:606`。
- **根因**：fast 失败经 evidence correction 路径结束，最终 dict 只有 `validation_pipeline`，没有 `verdict_validation_failed`；posthoc abstention builder 读取 `fv.get('verdict_validation_failed')` 得 None，不把 final_status.validation_failed 当 system failure。
- **前/后逻辑（方案）**：
  - 前：fast 9 failures 在 `abstention_reasons` 标模型主动弃权/none。
  - 后：所有路径构造 `final_verdict` 时强制写入 `verdict_validation_failed = bool(validation_failed or final_status.validation_failed)`；abstention/investigation_audit 输入同时读取 `final_status.validation_failed`，validation_failed 优先 `system_execution_failure`、不得同时 model_active；保留 `model_active_uncertain` 只用于 accepted Uncertain；补回归断言 17 失败全部 system_execution_failure，accepted active uncertain 保持 A0 2/A1 1/B0 7/B1 11。
- **影响模式**：fast 直接修复审计；deep 保持一致；V0/V1共用代码。
- **风险/副作用**：仅修正审计/状态字段，不改标签/校验；需防止 fallback/no_parseable 被误标 system failure（按 final_status 原定义）。
- **测试/回放**：17 失败 + 4 accepted active Uncertain 抽样；`abstention_reasons` schema/计数。
- **验收**：17/17 failures `abstention_kind=system_execution_failure`；raw Uncertain 的失败不再计 model_active；最终标签/成绩不变。

## P1 项

### P1-1 协议/格式统一：fast 裸 verdict/裸 call 与 normal-mode parser 冲突（PCF-01/ENG-06）
- **样本/统计**：A0 278 失败attempt（裸verdict 261，裸tool 15，repetition/truncated 2），A1 195（裸verdict 193，裸tool 2）；valid136 A0 270/mean1.541，A1 192/1.406；failed attempt tokens占输入 A0 29.51%/A1 23.81%，生成13.45%/9.59%。
- **文件/函数**：`utils/parser.py:685-801 diagnose_format`（normal要求planning/reasoning；final只接受裸verdict）、`mllm/qwen_client.py:225-306`（client retry）、`mllm/initial_context.py:20-28` FAST_INITIAL_TASK、`mllm/message_builder.py` fast Structure A/B、FAST MODE、`controller._final_output_contract`。
- **根因**：prompt 指令/initial task 鼓励“只回答总体结论和一句依据”/裸 verdict，normal-mode parser 必须 `<planning>` 或 `<reasoning>`；客户端内部重试只在临时消息纠正、不占 controller turn，造成高 token 成本。
- **前/后方案**：
  - 前：完整合法裸 verdict 被 normal-mode 拒绝；client 重试最多2次。
  - 后（二选一，建议 A）：(A) normal-mode 接受“完整合法的裸 verdict/单个裸 call”（无其他内容、JSON/标签合法）为格式有效，保留缺动作/多动作/无法解析拒绝；或 (B) 保留 normal 严格要求，则统一 initial task/FAST MODE/Structure B 明确“必须先 reasoning 标签”，删除“只回答总体结论…”歧义。两模式 final/normal 契约一致并由 parser 单测固定。
- **影响模式**：fast主要；deep裸verdict少（主要重复/截断）；B0 deep keep V0 prompt hash若只改 parser需单独评估 V0/B0 回归。
- **风险**：放宽 parser 可能接受截断/空内容；必须仅接受完整且解析成功的单动作/单verdict；不建议改客户端重试上限。
- **测试/回放**：用 A0/A1 失败 attempt 原始 output 回放 parser，统计可消减次数；保留畸形/多动作/截断仍失败。
- **验收**：裸完整 verdict 重试大幅下降且无新增非法动作；client attempts/turn下降；模型标签不受 parser 接受路径改变。

### P1-2 local_measured_claimed_unmeasured 语义边界（F17-11/15；PC-06）
- **样本/表现**：F17-11 B1 Imagen4 `局部编辑未检测`（模型表达“已测但未发现”，非未测量）被 `_LOCAL_MISSING_PATTERNS` 判 `local_measured_claimed_unmeasured`；F17-15 dafe 报告真实写 `但局部编辑尚未测量`（TruFor已测）且三次相同输出，是真实矛盾，应保留拒绝。
- **文件/函数**：`state_machine/validation_pipeline.py:478-711` `_LOCAL_MISSING_PATTERNS`；`controller._local_closing_gap` 旧路径也有类似 regex；反馈 `format_objective_feedback`。
- **前/后逻辑**：仅将明确测量状态否定（未调用/未测量/尚未测量/未取得测量/无任何局部测量）判为 defect；“未检测/未发现/未见异常”属于已测证据判断，不应触发；保留 dafe 真实陈述拒绝。建议同步统一/local_closing 与 objective 的单向规则（P-17）。
- **影响模式**：deep主要（F17-11 B1）；B0 同层；fast 可能在 correction 中表述 local 未测时会触发（A0 eb016 F17-02 其中一条 local_measured 是真实纠正后仍称未测，应保留）。
- **风险**：不要放过真实“已测仍称未测”；用正负样本回归；F17-15 必须仍失败。
- **测试/回放**：F17-11/15、A0 eb016；真实未测说明不误报。
- **验收**：F17-11 原始表达不再误拒（raw overall Fake 正确，raw local Uncertain 仍错，因此不宣称双正确）；dafe 仍拒绝。

### P1-3 提示词冲突修复（P0? 冻结前文字问题；不改变阈值/模型）：PCF-01/02/03/04/06/07/09/10
- **位置**：`mllm/message_builder.py`、`mllm/evidence_semantics.py`、`mllm/initial_context.py`、fast/deep/synthesis prompt 文件、`state_machine/candidate_policy.py`。
- **高风险项**：
  1. PCF-04 PIM工具描述自相矛盾（首段 `Provides: a local manipulation score and, when available, anomaly/confidence maps...` vs 后文 `NO image-level score and NO confidence map`）——V0/V1均有；统一为 anomaly map + high-response region only，无 image score/confidence/reliability。
  2. PCF-02 fast仍然残留 certainty 说明/RULES 9（`certainty must be null...`）但 fast schema无certainty；应移除 fast 专用段（保留 deep）。
  3. PCF-05 schema primary_evidence 与 P0-3 同步（fast/deep统一文案，记录新hash）。
  4. PCF-06 rule7 ban “共同支持/相互印证” vs shared semantics/synthesis “共同支持/可相互补充/corroborate”；改为禁止跨任务（整图 vs 局部）互证，允许局部的空间重叠/分别支持，coverage同源更新。
  5. PCF-03/08/10 shared semantics 重复（fast shared 7943 chars, fast 33167 total +19.5%）；按 profile 去重，不改变必要语义；B0 deep保持V0文本不动。
  6. PCF-07 token/未调用负向模板与 P0-4 同步；不要提供会诱发未测负向声明的模板。
- **约束**：fast A1 若改 prompt 必须重新冻结 A1 fast prompt hash/traces并做小样本对照；B0 deep 若迁移必须保留V0 `8270f418371e3fea` 与 synthesis `aad42ae1eeb5f3dd`，不得被共享文本改动污染。
- **重跑**：prompt文字变更需小样本真实对照（不由离线回放替代），且不在本轮；列入§14.199.2/3验收。

### P1-4 fast 跨模式版本隔离（迁移设计；见 `version_migration_matrix.csv`，P0/B for冻结）
- **文件/函数**：见 MIG-01..16；核心是 `mllm/evidence_semantics.py`、`legacy_fast_policy.py`、`message_builder.py`、`candidate_policy.py`、`controller.py` PIM/note builders、`evidence_tokenizer.py`。
- **前/后**：单一代码全局V1会改变B0 deep prompt/token/note；单一V0会失去A1 fast改进。后：不可变 Profile manifest：fast bundle V1_14197（fast prompt `bbe0e3e86fce3431`, shared semantics, V1 tokenizer/notes），deep bundle V0_14196（deep `8270f418371e3fea`, synthesis `aad42ae1eeb5f3dd`, V0 tokenizer/notes/candidate_policy, no shared semantics）；共享核心单实现；run metadata记录profile id + hashes。
- **验收**：提示/合成/synthesis hash 精确断言；token/note golden；无逐文件混搭；同一controller核心服务两模式。

### P1-5 状态/审计边界与报告/确定性：remaining P0/P1
- P0-6 已列 fast abstention；补：
  - `certainty_check` 状态/接受字段同步（P0-5）；
  - `abstention_reasons` 输入优先 final_status.validation_failed；测试 17 failures。
  - 验证 `last_check_unresolved` accepted？当前审计未发现；可加回归确保只发生在非accepted。
  - `synthesis` 失败不撤销 accepted verdict：保持；synthesis 仅在 accepted/合法 verdict 运行，B1 8 skipped 全对应 system failure；记录 `report_generation_failed=false`。若存在 accepted+synthesis_failed需单列（本审计未发现）。
  - 确定性字段（fast local placeholder）：per_image 不应把 fast local 写 `SYSTEM_FAILURE` 而 `local_system_failure=False`；统计用N/A，文档/工作台改 N/A；不改历史记录，只改未来导出/报告注释（P2/报告口径）。

## P2 项（低风险整理，不阻碍冻结）
1. **P2-1 死常量/legacy清理（P-11/P-12/P-18/PC-08/BD-7/ENG-12）**：`legacy_fast_policy` 旧FAST_REAL/RULE10_11死常量、`message_builder.FORENSIC_SYSTEM_PROMPT/BASELINE_SYSTEM_PROMPT/TOOL_ACTIONS`、controller `SYSTEM_PROMPT` import、halting v1/v2 模块，标记 frozen/replay-only 或删除并迁移测试；不得改 active prompt hash。
2. **P2-2 重复提示/状态/证据压缩（P-10/PC-10/ENG-07）**：仅去重跨块重复，必须保留语义红线并用 A/B 小跑；先记录 V0/V1 chars/模块份额；不改变阈值/字段。
3. **P2-3 coverage/legacy双轨收口（P-17/BA-5/F-4）**：拆 `coverage_issues` 客观/主观，统一 ReviewPlan/FeedbackPlanner/去重优先级；保留LAST CHECK可配置。冻结前只做无行为变更整理或延后冻结后。
4. **P2-4 审计私有依赖（P-13/F-6）**：`spatial_evidence_audit`/`investigation_audit` 改公共纯函数，保留只读审计；不得改结果。
5. **P2-5 `_normalize_measured_tool_status`死helper与历史前缀口径（P-07/F-7/ENG-10）**：文档明确旧B0/A0历史前缀只读，不追溯；清死helper视兼容测试。
6. **P2-6 报告/指标元数据（BB-4/BA-7）**：固定 bbox IoU≥0.1 正式 loc_hit，同时报告并列 mask IoU；保留分母/双口径注记；fast local N/A。

## P3 项（模型/专家/数据/SFT；控制论规则不解决）
- **P3-1 证据采纳/视觉校准**：强证据被自然解释否决、过采纳/真实FP、总体Fake→局部Tampered反向、阈值依赖（BB-9/10, BD-2/3/5, ENG-02/03/04）；SFT/偏好校准、独立holdout；不写死标签/阈值。
- **P3-2 专家域/能力**：TruFor/PIM域覆盖、旋转/缩放/文档/人脸/自然域弱、候选排序/top-N与定位（BB-6/7/11, BB-5部分工程）；新专家/数据/标准化后评估。
- **P3-3 PIM价值/路由**：自主调用收益不稳定；offline缓存≠模型输入；保持自主权，不强制PIM；SFT/路由实验。
- **P3-4 坐标/空间语义**：XY/YX 提示示例/结构化 adapter/独立评测（P-24/BA-10）。
- **P3-5 数据/SFT/新260/2000**：140为开发集；新独立holdout、§14.200/§14.201评测、§14.204 SFT 决策；本轮不做。

## §14.199.2 实施计划（建议；待用户确认后再做）
1. **分支/基线**：从最新正式main（`e2ee3d4f`/`baseline-14.196`）创建集成分支（例如 `codex/final-freeze-14199-2`）；不直接在本分支合并main；不删除历史分支。
2. **修改范围（最小）**：
   - 迁移文件（按 MIG-01..08/16）：`mllm/evidence_semantics.py`（仅fast profile注入）、`mllm/legacy_fast_policy.py`（fast restore V1行为）、`mllm/message_builder.py`（fast=V1 prompt, deep=V0 prompt, synthesis=V0；profile parameter）、`state_machine/candidate_policy.py`（deep V0文本选择）、`state_machine/controller.py`（仅note/模板profile化+fast失败字段/abstention/certainty P0修复）、`state_machine/evidence_tokenizer.py`（fast=V1 token reading, deep=V0 token/order profile）；新增 `mllm/runtime_profile.py`/config manifest（不改旧默认语义，显式profile记录metadata）。
   - 共享核心修复（单实现，两个模式都走）：`utils/evidence_ledger.py`、`state_machine/validation_pipeline.py`（P0-1..4/P1-2）、`utils/parser.py`（P1-1，若改）、`state_machine/investigation_audit.py`/`abstention_reasons.py`（P0-6）、`utils/certainty.py`/controller（P0-5）、`mllm/initial_context.py`/prompt文本（P1-3仅受控变更）。
   - 不迁移：V1 deep prompt/token/candidate notes/synthesis到B0；不改变专家阈值/raw测量/标签逻辑/评测脚本口径。
3. **修改顺序**：
   - 阶段A：新增 profile manifest + 精确 prompt/synthesis hash 单测（fast `bbe0e3e86fce3431`, deep `8270f418371e3fea`, synthesis `aad42ae1eeb5f3dd`）与 token/note golden；确认当前V1/V0行为可复现（先不修行为）。
   - 阶段B：P0-1/P0-2/P0-3/P0-4共享校验修复+单测（先用现有 traces 离线回放，不改变历史）；阶段C：P0-5/P0-6/P1-2；阶段D：P1-1格式契约/P1-3受控prompt文案（若需）+P1-4 profile隔离；阶段E：可选P2低风险清理（默认不做影响hash/行为的清洁）。
   - 每阶段原子提交；每个提交跑CPU-only相关pytest（不加载模型权重）；保留旧测试断言不弱化。
4. **验收方案**：
   - 单元测试：每P0条目的正/负样本；profile hash精确断言；parser/validator/ledger/abstention/certainty/primary_evidence回归。
   - 离线回放：17失败 traces + 560 全量只读回放（输出 findings/status diff，不覆盖历史）；检查 P0-1恢复集合、P0-2/3/4不误放真实错误；17失败失败原因映射复算；`verdict_validation_failed`/abstention 17/17 system failure；6 certainty不再 accepted failed。
   - 快/深输入等价性：CPU构建 V0/V1 prompt与token/notes golden；确认 B0 deep prompt/synthesis hash 与V0一致；A1 fast prompt与V1一致；无V1 deep贡献进入B0 profile。
   - 工作台/报告再生成：更新17案验证结果和统计。

## §14.199.3 最低必要回归范围（建议）
1. **离线**：
   - 全量 560 traces 只读 CPU 回放 objective/ledger/parser/profile/hash/status/abstention；0 历史文件修改。
   - 17失败专项：逐案 before/after 校验反馈与 raw/formal 归因；含 51724 B0/B1、sub13/sub04、3ec3、a913、f05f、51724 B1、0879、Imagen4/dafe/dafe真实矛盾。
   - 快/深提示与证据投递等价性：prompt hashes、synthesis、token/note golden；V0 deep vs B0；V1 fast vs A1。
2. **真实样本最小回归**（需用户批准后执行；不在§14.199.1）：
   - 最低：17失败涉及的 15 个唯一样本（按arm重跑对应失败配置）+ 原60/跨域80中P0敏感代表样本（51724、51724、a913、3ec3、sub13、sub04、f05f、0879、dafe、Imagen4、18fc、1dcc、44747、016、d63c；含PIM/B0/B1双专家对照）与少量成功/Real/Fake配对；
   - 建议A1 fast与B0 deep各跑一组固定小集（如原16+跨12+关键失败样本，约28-40图/arm）验证真实模型行为/格式重试/certainty/abstention；若P0-1/P0-3/P0-5/P1-1改动显著，再评估是否重跑完整60/140。
   - **判断规则**：若仅离线回放只证明校验/记录不变且profile hash一致，可先小集；若修改prompt文案/parser接受协议/某些校验导致模型轨迹变化，则必须重跑完整60或140配对以重新冻结成绩；不得将离线反事实当作正式成绩。
3. **合并/freeze**：回归通过后提交；合并main（用户明确批准后）；创建正式baseline tag+配置；登记§14.200/§14.201/§14.202/§14.203/§14.204路线；准备260图/2000图评测。
