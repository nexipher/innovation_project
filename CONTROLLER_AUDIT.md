# 图像取证 Agent 控制器全面代码审计（§14.184）

- **审计日期**：2026-12-23
- **工作分支**：`codex/deep-state-visual-order`，审计时 HEAD `146db257`（与 `origin/codex/deep-state-visual-order` 一致）；正式基线 `main @ 7a353523`
- **审计边界**：仅代码阅读、历史修复记录核对、既有轨迹（A0/A1/A2 60 图、历史 fast trace、§14.178/179 回放、§14.183 坐标/PIM 审计）离线分析；**未修改任何运行时代码、提示词、测试或配置，未运行新模型/专家评测或训练，未合并 main**。
- **核心结论**：当前系统不是“一个控制器 + 少量校验”，而是**同一事实被多套派生状态、多个提示词块、多层校验器分别解释**。最严重的问题不是单条正则漏匹配，而是：①首轮之后原图和初始任务被真实模型上下文丢弃（且快判首轮实际收到深判默认任务）；②“是否已测量”的事实权威分散在 `evidence_chain`、`measured_sources`、`failed_sources`、`_state_note`、`_tool_status`、`EvidenceLedger`、`coverage_issues` 与仅在审计期回放的 `InvestigationTracker` 中；③客观事实校验与主观证据充分性校验被混在 LAST CHECK 开关和若干独立代码块里；④提示词内部对“相互印证/可见痕迹/直接结案/单专家”存在相反指令。结果是 `9e37` 这类“已测局部专家却被写成未测量”的旧文本能穿过全部线上校验，也造成不同模式/不同预算边界下校验行为不一致。

---

## 1. 执行摘要与问题台账

### 1.1 最重要的发现（按风险排序）

1. **真实模型上下文的首轮缺陷（P-01，S1）**：`controller.run()` 把 `conversation` 初始化为空列表，从不放入 logger 的初始 user 任务；首轮由 `build_messages()` 因 `history` 为空而临时补一条**硬编码深判默认任务**和原图。此后 controller 只把模型输出追加到自己的 `conversation`，第二轮起传给 `build_messages()` 的历史**不含初始 user 轮**：既无原图，也无任务文本；图片只随证据 artifact 用户轮附带。快判会话首轮因此收到“深判默认任务 + 快判系统提示”，且 logger 里记录的 `conversations[0]` 与实际发送 prompt 不一致。A2 60 条 trace 的首轮 prompt 均有原图与深判默认任务；第 2 轮起无该初始任务、通常也无原图（仅 artifact 图）；历史 fast trace 也证实 `prompt_text` 首轮 user 是深判默认句。
2. **“已测局部工具被说成未测量”没有结构化校验（P-02，S1）**：`9e37…` 第 5 轮最终 reasoning 写“当前无任何局部编辑测量……尚未取得局部编辑测量”，但 `tool_status` 已有 probe/trufor/pim。`_local_closing_gap()` 的通用正则 `_LOCAL_MISSING_GENERIC` 只接受“局部编辑未测量/尚未测量”等窄句式，既不含“无任何局部编辑测量”，也不接受“尚未**取得**局部编辑测量”；带 alias 的 `_local_tool_reported_missing()` 要求工具名紧邻否定词，而 stale 句子没有工具名。该检查本身还只在 `last_check=True + deep + accepted + turn<=MAX_MODEL_TURNS` 下运行。报告最终被 `_normalize_measured_tool_status()`/前缀包装“修正”了工具状态句，但 reasoning 与正文中的旧状态未被检查，`verdict_validation` 仍为 `pass`。**只扩展正则不是根本修复**；根本修复要让“测量事实声明”由统一状态机生成/校验，而不是继续枚举自然语言否定式。
3. **客观事实校验被拆散并受模式/开关影响（P-03，S1）**：stale unmeasured 检查只在 LAST CHECK 的 `local_closing`；`closing_consistency`、`local_closing`、`coverage_review`、`candidate_exclusion` 都是 deep+`last_check` 的 LAST CHECK 项；`EvidenceLedger` 与同区/结构化引用检查则在裁决之后才运行且只覆盖数值、阈值、方向、字段和候选归属；fast 模式禁用 deep LAST CHECK，只保留 `closing_gap` 与固定 Real 复核。同一份“工具已测/未测、是否引用可用工具、证据 ID/区域归属”的客观事实没有独立、总是开启的验证层。
4. **多套状态权威导致的行为不一致（P-05，S1）**：运行期真正用于分支的是 `evidence_chain`、`measured_sources`、`failed_sources`、`experts` 及局部 `candidates`；`_state_note()` 每次现场重算 failed/remaining，`_tool_status()` 最终再重算一份，`EvidenceLedger` 和 `coverage_issues` 又各自从 token 重算。`InvestigationTracker` 在 `state_machine/investigation_state.py` 里定义了完整 Unmeasured/Measured/Unavailable、事件、目标、reconcile、提示块，但**运行期 controller 从未实例化或更新它**；只有测试与 `investigation_audit.py` 在事后从 conversation/evidence 回放它。最终 `Uncertain` 是模型标签，`Unmeasured` 是审计 tracker 状态，二者没有共享语义对象，导致“未测量”“不足”“失败”“未调用”“无信号”继续在提示词中混写。
5. **校验反馈/预算/去重不对称，可能多轮重写同一裁决（P-06，S1）**：`coverage_review` 只门控 `model_turn_count < MAX_MODEL_TURNS`，不检查 `expert_call_count < MAX_EXPERT_CALLS`；`local_closing` 用 `<= MAX_MODEL_TURNS`，其余 LAST CHECK 项用 `< MAX_MODEL_TURNS`；`closing_gap` 另看 `last_check`/`preclose_checks`。正常路径可把多个 review entry 合并为一次反馈，但 label conflict 会清空 review entries、certainty 单独一轮、evidence_check 在之后又单独纠正；客户端格式重试（最多 2 次）发生在一次 controller turn 内部、不占模型轮次且不在 controller 记录中显式区分。去重键是 `(kind, code, evidence_key, detail)`，`evidence_key` 是有效证据 ID 排序元组；同一证据状态下的同一问题不会重复，但新证据会重置全部问题，且不同 kind 的同一根因可以各发一次反馈。`9e37` 第 2 轮 `coverage_review` 触发、退回后调用 TruFor，但之后未再触发 stale 检查。
6. **报告/裁决被静默改写与硬编码兜底（P-07，S1）**：`_normalize_measured_tool_status()` 对模型 report 做正则替换（把“X 未调用/未测量”改成“X 已测量”），随后把 `tool_status["text"]` 机械拼到 report 前面；`model_candidate` 无 report 时使用硬编码叙事（如“取证后仍未形成可判定方向……”“基于校准后验与已获取证据的判定”），把 no-parseable 失败伪装成自然结论。原始 report 只在 `tool_status_corrections` 计数/部分字段中留痕，reasoning 完全未同样处理。即使最终标签不改，这已属于**自然语言事实内容的静默修改**，违反“控制器只做格式/事实校验并让模型自纠”的原则。
7. **提示词内部冲突与重度重复（P-08，P-10，S1/S2）**：深判局部提示与 `CANDIDATE_EVIDENCE_POLICY` 明说 TruFor/PIM 同区可“相互印证”，但 `PROMPT_TAIL_RULES` 禁止“交叉验证/相互验证/共同支持/相互支持”，`coverage_issues()` 的 `MUTUAL_STRONG` 正则会标 `cross_task_mutual_validation`，独立 synthesis 系统提示还明确“不要写成相互印证”；动态 state note 允许“若决定直接结案，应说明为什么……”，随后 coverage/LOCAL CHECK 又把仅 PROBE 后 Uncertain 当覆盖缺陷退回；多处要求“结合原图/可见痕迹”，但 P-01 使第 2 轮起原图不在上下文；`CANDIDATE_EVIDENCE_POLICY_EN`、JOINT_GUIDANCE、DEEP_CANDIDATE_DECISION_GUIDANCE/RULE、`_deep_local_evidence_note()` 在多处重复完整阈值/排除策略。深判系统提示 45,669 字符，每次局部返回还追加约 1.7k 字符固定政策；A2 60 条中 `deep_local_note` 共 84 条/144,922 字符，`state_note` 138 条/119,753 字符，`evidence_json` 138 条/1,207,836 字符。
8. **历史修复有效但不稳定（P-22–P-24，D）**：§14.154/§14.178/§14.179 的标签一致性、阈值引用、实际测量声明修复均在；但 `44747` 强 TruFor 被自然语言否决、`55762` 同区证据未采纳、`3aac/0824` 中低可靠+错误视觉框误报、`0808` PIM 阴性/弃权、`9e37` 旧未测量文本复现、黄色鸭/`sub19` XY 坐标偏差等仍说明：工程状态/提示冲突不先解决，直接做证据采纳优化或 SFT 会把系统噪声学进去。

### 1.2 问题台账（统一编号，含位置、触发、证据、影响与处置）

> 类别：**A** 确认的工程缺陷（应优先修）；**B** 可清理的重复/历史遗留；**C** 架构重构；**D** 模型能力/证据采纳/SFT 议题；**E** 合理保留（单列于 1.3）。严重度：S1 高（影响判决/事实正确性或核心行为）、S2 中（影响一致性/成本/可维护性）、S3 低。优先级 P0 先于 P1 先于 P2。动作列中：保留/合并/删除/迁移/重写；依赖指前置问题或工作流。

| 编号 | 类别/严重度/优先级 | 问题描述与代码位置 | 触发与真实/代码证据 | 影响 | 建议动作与依赖 |
|---|---|---|---|---|---|
| **P-01** | A / S1 / P0 | 首轮后原图与初始任务丢失；快判首轮收到深判默认任务。`state_machine/controller.py:3594`（`conversation=[]`）、`:3720-3809`（只追加 gpt，后续 `_generate_model`）、`:8515-8531`；`mllm/message_builder.py:1049-1112`（空 history 才补硬编码深判任务+原图；非空历史只按 `image_paths` 放 artifact）；`utils/logger.py:94-101`（logger 另存 fast/deep 初始 user）；`mllm/qwen_client.py:365-373`。 | 每个会话：首轮后原图/任务不在 prompt；fast 首轮 user 文本为“请分析这张图像的真实性……多轮质证”而非 logger 中的快判句。A2 60 trace 第 0 轮含原图+默认任务，第 1+ 轮无任务/无原图；历史 fast trace `sft_data/autosplice_visible_fast_20261201/fast_run/traces/forensic_sft_session_20261201_124443_54297.json` 的 `model_calls[0].prompt_text` 也是深判默认任务。 | 高：多轮“结合原图观察/复核”缺乏图像基础，快/深提示串线；logger conversation 与实际 prompt 不一致，污染审计与 SFT。 | **重写**会话初始化：controller 与 logger 共享同一初始 user/task 对象，由 mode 构造；每轮显式保留原图/任务锚点或明确声明只看 artifact；补 prompt 断言测试。P0 独立先做。 **§14.187 状态：已解决并合并 main（合并提交 `0cc939c1`；运行时修复 `546b18d2`；全量测试 2108 passed/6 skipped；full60 A1 281/281 保留初始任务+唯一原图、60/60 首轮一致、0 完整性违规；见 §15 与 `REPORT_14186.md`）。** |
| **P-02** | A / S1 / P0 | 已测局部工具被写成未测量未被发现；窄正则且受开关门控。`controller.py:1298-1395` `_local_closing_gap`、`:341-359` `_local_tool_reported_missing`、`:1570-1576` `_LOCAL_MISSING_GENERIC`、`:1547-1561` `_normalize_measured_tool_status`、`:5145-5155` gate。 | 9e37 A2 记录（`A2_remaining44/records.json`、trace `…9e37….json`）：probe/trufor/pim 已测，最终 reasoning“当前无任何局部编辑测量……尚未取得局部编辑测量”；`_LOCAL_MISSING_GENERIC.findall` 实测 `[]`；report 仅被前缀改写为“工具状态：已测量…”，`verdict_validation.status=pass`，无 local_closing。 | 高：与结构化工具状态矛盾的陈述进入最终 reasoning/报告与 SFT；模型被错误状态误导。 | **重写**为基于统一状态的事实声明校验（非枚举更多中文句式）：从 state 生成规范事实，检查“未测/未调用/失败/阴性”分类；保留客观检查为 LAST CHECK 之外常开。依赖 C-01/C-02；正则补丁仅作临时缓解。 **§14.188 状态：部分（统一 tracker 状态源/状态注记/tool_status 已接入，模型自然语言 stale 声明客观校验仍未做，历史 63067_A1/A2 9e37 stale 仍保留；见 §16）。** |
| **P-03** | A / S1 / P0 | 客观事实校验与 LAST CHECK/模式混绑。`controller.py:5060-5530`（closing_consistency/local_closing/coverage_review/candidate_exclusion 均要求 `self._last_check` 且 deep）；`:5244-5280` fast Real guard；`:5780-5920` `EvidenceLedger.from_session` + 引用检查在裁决后；`:6145-6185` final coverage；fast/deep 构造见 `main.py:81-110,243-249`、`scripts/run_vllm_14160.py:328-332,375-379`。 | fast 默认 `last_check=False`、`candidate_exclusion=False`；deep A2 `last_check=True`。stale-status、未测工具/能力覆盖、候选归属、证据 ID/数值阈值等客观项分属不同层；关闭 LAST CHECK 时 `local_closing`/`coverage_review`/候选排除不运行；EvidenceLedger 不检查“已测写成未测”。 | 高：同一成稿在不同 mode/配置下接受不同事实校验；客观错误可能被放过或重复反馈。 | **重写**校验分层：客观事实校验（状态、ID、数值、归属、标签关系、预算/格式）恒定运行；主观充分性/策略检查放可配置 LAST CHECK；统一反馈聚合。依赖 C-01/C-02；先于证据采纳优化。 **§14.188 状态：部分（LAST CHECK/coverage/closing 已读统一 snapshot，客观校验常开/ValidationPipeline 仍未做；见 §16）。** |
| **P-04** | A / S1 / P1 | `evidence_check` 纠正结果无条件覆盖终稿；纠正失败可能丢掉原合法裁决。`controller.py:5800-5925`（`final_output = corrected` 无条件；`evidence_check.status=failed` 但最终解析继续用 corrected），`:5910-5965`（`model_candidate = Parser.parse_verdict(final_output)`，无回退原候选），`:6000-6120`（label/extra final 仅处理特定冲突）。 | 代码路径：模型给出合法候选→Ledger/区域引用发现 defect→`_request_conclusion` 返回无/坏 verdict 或 tool_call_only→`final_output=corrected`→`model_candidate` 空→v3 得 `verdict=Uncertain, verdict_status=no_parseable_conclusion`；原候选只留 `evidence_check.original_verdict`。 | 高：一次格式失败/纠正失败使合法标签变为解析失败，且后续 coverage/label 逻辑基于坏输出。 | **重写**纠正采纳契约：只有 corrected 通过同一格式+事实校验才替换；否则保留原裁决并把 evidence_check 记失败/待审，明确 `adopted_from` 与回滚审计。依赖 C-02/C-05。 |
| **P-05** | A / S1 / P1 | 多套并行派生状态；`InvestigationTracker` 运行期不使用。`controller.py:3597-3610`、`:4140-4305`（更新 evidence_chain/measured_sources/failed_sources）、`:4720-4815`、`:8147-8455`（`_tool_status`/`_state_note` 现场重算）、`:7031-7080`（事后审计）；`state_machine/investigation_state.py:189-1060`（tracker/reconcile/prompt_state_block）；`state_machine/investigation_audit.py:552-1020`。 | 全仓 grep：controller 无 `InvestigationTracker(` 调用；仅 `investigation_audit.py` 与测试调用。`_state_note` 自算 `failed_sources`/`remaining`，`_tool_status` 再按 served/measured/failed 重算；`coverage.py`/`evidence_ledger.py`/`synthesis_report.py` 各自重算；`abstention_reasons` 基于回放状态。 | 高：状态语义漂移、失败/未测/未调用/无信号混淆、重复代码与难审计；无法用 tracker 做运行期结论。 | **迁移+重写**：将 tracker 提升为运行期单一 `InvestigationState`（含 raw evidence ledger 引用），删除并行派生计算；`prompt_state_block` 作为状态唯一来源经 PromptBuilder 投影。依赖 P-01/P-03；是 C-01 核心。 **§14.188 状态：部分解决（runtime InvestigationTracker 已接入并驱动 measured/failed 派生视图、状态注记、tool_status、coverage、synthesis、runtime audit 与 trace 快照；兼容变量/ledger/tokenizer/candidate 与部分 fallback 仍保留；见 §16）。** |
| **P-06** | A / S1 / P1 | 校验门控/预算/去重不对称；同裁决可能多轮反馈或漏反馈。`controller.py:5060-5078`（closing_consistency 双预算）、`:5145-5155`（local_closing `<=MAX_MODEL_TURNS` 只查 model turn）、`:5244-5280`（fast Real guard）、`:5305-5360`（closing_gap）、`:5390-5455`（coverage 只查 turn<MAX）、`:5460-5530`（candidate_exclusion 双预算）、`:5570-5735`（label conflict 清空 entries/权限）、`:5755-5770`（certainty）、`:5780-5925`（ledger correction）；`utils/coverage.py:54-70,309-470`；`controller.py:1459-1471` 去重键。 | 9e37 第 2 轮 coverage_review 触发补测 TruFor；sub13 历史多次 coverage/status 重写耗轮（§14.153）。正常同 verdict 多 entry 合并一次，但 label conflict 先清 entries，certainty 与 evidence correction 各自可再占一轮；`coverage_review` 可在 expert 预算耗尽后仍要求 rewrite。 | 中高：预算浪费、反馈口径前后不一、同一问题重复改写或过期不重查。 | **合并**校验执行器：统一 budget/decision table；所有 issue 先汇总成一个 `ReviewPlan`，再按优先级（标签一致性>证据事实>覆盖/候选>确定性）一次性给模型；去重按“证据状态+问题根因+verdict 状态”，新证据触发重评。依赖 C-01/C-02。 |
| **P-07** | A / S1 / P1 | 报告静默替换/前缀与硬编码兜底；reasoning 不检查。`controller.py:1547-1561` `_normalize_measured_tool_status`；`:6202-6214` report fallback + prefix；`:6630-6645` extra final 同样处理；`:6015-6035` 默认 `Uncertain/no_parseable`；`utils/logger.py` 保存的是改写后最终字段。 | 9e37 report 原文“未检测到局部编辑……”被前缀“工具状态：已测量…”覆盖/包装，最终 report 与 raw reasoning 冲突；无 report 时自动生成固定句，而非保留空/失败状态。 | 中高：自然语言事实被静默改写且难追溯；训练样本/审计看到控制器的润色而非模型原话；与模型自主权冲突。 | **重写**为“只校验不改写”：模型原文保留于 raw_report；状态前缀作为结构化 metadata（若保留需在 UI 显式标注非模型文字）；冲突返回纠错反馈，不就地替换词句；删硬编码叙事，保留明确空值/failure_reason。依赖 P-03/C-06。 **§14.188 状态：未改（仍保留报告归一化/前缀；状态层仅保证 snapshot/tool_status 一致，未改自然语言；见 §16）。** |
| **P-08** | A / S1 / P0 | 提示词规则相互冲突/缺失。`mllm/message_builder.py:264-361` JOINT_GUIDANCE、`:506-650` PIM/候选决策、`:735-780` PROMPT_TAIL_RULES、`:741-780` DEEP_OVERALL_RULES、`:929-1004` synthesis prompt；`state_machine/controller.py:8273-8425` `_state_note` 动态 local_note、`:7410-7843` `_deep_local_evidence_note`；`utils/coverage.py:37-43` MUTUAL_STRONG、`:264-280,440-452` cross_task_mutual_validation；`state_machine/candidate_policy.py` CANDIDATE_EVIDENCE_POLICY_CN/EN。 | 深判提示：“TruFor 与 PIM 在同一区域…可相互印证”；TAIL rule7 禁“相互验证/共同支持/相互支持”，coverage 正则又匹配“相互印证”；synthesis 明说“不要写成相互印证”。state note 允许“若决定直接结案…”，coverage 又对“仅 PROBE 后 Uncertain”发 `local_uncertain_without_trufor`。多处要求“原图中具体结构/可见痕迹”，但 P-01 第 2 轮起无原图。单/双专家表述在 `DEEP_LOCAL_EXPLANATION_GUIDANCE` 与 `DEEP_CANDIDATE_DECISION_GUIDANCE` 中门槛/例外重复且口径不同。 | 高：模型收到相反指令；行为随提示位置/长度漂移；9e37、3aac/0824、0808 等与这些冲突/不确定性相关。 | **重写+合并** PromptBuilder：规则单一来源、按 mode/工具能力生成；统一术语（交叉比较 vs 相互印证；unmeasured vs insufficient vs negative；可见痕迹≠必要条件但需说明反证）；把客观阈值移出重复自然语言，引用结构化字段/策略 ID。先于 XY/YX 提示修复与证据采纳优化。 |
| **P-09** | A / S2 / P1 | PIM 区域检查/紧凑投递丢失空间语义；legacy `same_region_support` 与实际 mask relation 并存。`state_machine/evidence_tokenizer.py:110-170` `_compact_pim_region_check_for_model`、`:172-254` `local_candidate_pack`；`controller.py:417-725` `_pim_region_check`、`:728-1017` 空间措辞、`:2003-2088` `_spatial_relation_refs_for_candidate`/`_relation_ref_summary`；`state_machine/candidate_regions.py:349-570` build_candidates_with_spatial；`state_machine/spatial_relations.py:44-79,187-349`；`state_machine/spatial_evidence_audit.py:97-397`。 | 历史 21781/bb29：模型把 containment/partial_overlap 说成 disjoint/同区失败；`_compact_pim_region_check_for_model` 保留 `independent_candidates` 与 legacy 字段，actual-mask relation 在另一个 `spatial_evidence`/token 级字段，模型易只读前者。`_spatial_relation_refs_for_candidate`、候选快照、synthesis/audit 各自实现关系摘要。 | 中高：模型误读同区/独立/包含关系，导致错误排除或虚假互证；修提示不修投递结构会继续复现。 | **合并+重写**：唯一 Space/Candidate Fact 模块输出一份紧凑、显式语义版本（relation 类型、IoU、覆盖、方向、来源、current_expert 归属），所有提示/合成/审计读取同一结构；删除 legacy `same_region_support` 或标注 deprecated。依赖 C-04。 |
| **P-10** | B / S2 / P2 | 提示词/状态/证据文本严重重复，上下文负担大。`mllm/message_builder.py` 常量区；`controller.py:7410-7843`、`:8194-8455`；`utils/evidence_tokenizer.py` model_visible。 | 实测：deep system 45,669 字符（sha16 `ba276e6075883936`）、fast 27,754（`7d4bfa117fab7a84`）、deep+FIRST_LOOK 46,524（`d9e99a496390811e`）；deep 中 `strong_candidate`×5、`same-region`×20、`watermark`×14、`PIM has no reliability`×3、`Uncertain`×39。A2 60：平均每次 model call prompt 58,742.7 字符（最大 91,074），平均附图 2.55；`evidence_json` 138 条/1,207,836 字符，`state_note` 138/119,753，`deep_local_note` 84/144,922，`last_check_feedback` 76/76,796，`local_followup_hint` 60/8,760；A2 平均输入 token 79,359/会话。 | 成本上升、上下文稀释；重复政策在每次局部返回复述，互相覆盖关注点（“lost in middle”风险）。 | **合并**：系统提示仅保留模式级必要规则与字段契约；固定策略单次出现，可由策略 ID 引用；状态改为紧凑结构化状态块；删除 `_deep_local_evidence_note` 中整段政策复述（改为短阅读提示+引用）。依赖 C-03；保持 §14.114/§14.115 经验：语义必要项不可过度删简。 |
| **P-11** | B / S3 / P2 | 死/遗留提示常量与配置。`mllm/message_builder.py:52-70`（`TOOL_ACTIONS` 未被引用；`TOOL_MEASURES` 仅旧非 registry 工具；`TOOL_ORDER` 6 工具默认）、`:148-196` `PROMPT_MID` 旧 Structure A 被 replace、`:197-214` `LEGACY_STRUCTURE_A_BLOCK`、`:927` `FORENSIC_SYSTEM_PROMPT=build_forensic_prompt()` 6 工具默认、`:1049-1050` `build_messages` 默认参数即此旧 prompt；`:48,923` `restore_fast_prompt`；`controller.py:30` 导入 `config.SYSTEM_PROMPT` 未用；`config.py:174` 旧 SYSTEM_PROMPT。 | grep/AST/import 检查：controller 用 `_system_texts` 与 client system prompt，未使用 config.SYSTEM_PROMPT；`TOOL_ACTIONS` 无引用；`FORENSIC_SYSTEM_PROMPT` 仅作 build_messages 默认，真实 client `_system_prompt` 由 build_pipeline 注入；`PROMPT_MID` 旧块仅用于 fast 或被深判替换。 | 维护者误以为旧常量仍生效；默认参数在无 client system_prompt 的旧调用中回退到 6 工具旧 prompt，产生配置串扰。 | **删除/迁移**：删除死常量与未用导入；`build_messages` 必须显式接收 mode/system prompt（不再隐式旧默认）；旧 replay/legacy client 测试保留在 `legacy_fast_policy.py` 明确命名并标注兼容边界。依赖 C-03。 |
| **P-12** | B / S3 / P2 | 旧 halting v1/v2/HaltingChecker 与 v3 遗留 confidence 字段共存。`state_machine/halting.py:1-171`；`state_machine/halting_v2.py`；`state_machine/halting_v3.py:47-50,82-137,211-229`；`controller.py` v1 shortcut/v2 override/v3 分支（约 `4820-5010`、`6300-6400`）。 | `HALTING_POLICY` 默认 v3（`config.py:54`）；v2/v1 仍可由环境变量启用，controller 保留 `HaltingChecker`、`decision.posterior/confidence`、`MODEL_CONFIDENCE_FALLBACK=0.5`；深判 certainty 已独立成字段，v3 仍写 `confidence` 字段给旧消费者。 | 阅读/测试面扩大，配置可意外打开旧后验策略；confidence/certainty 双轨易误读。 | **保留兼容但隔离**：把 v1/v2 标为 frozen replay，仅在显式 replay 入口加载；v3 删除无消费者的 confidence fallback（或仅审计保留旧字段名映射）；新增策略版本断言测试。依赖 C-05。 |
| **P-13** | B / S2 / P2 | 只读审计模块复制运行期规则并反向 import controller 私有函数。`state_machine/spatial_evidence_audit.py:1-30,397-897`（延迟 import `_structured_region_citation_findings`/`_same_region_citation_findings` 等）；`state_machine/investigation_audit.py:514-1235`；`state_machine/abstention_reasons.py:1-200,433-720`；`state_machine/synthesis_report.py:802-1701`；`utils/bbox_review.py`；`controller.py:1147-1295` 等本地快照函数与 `candidate_regions.py`/`spatial_relations.py` 重复。 | 多处相同几何/IoU/关系/候选匹配/状态分类各写一份；审计输出与运行期判断可能随代码漂移；controller 与 audit 存在反向依赖/私有 API 耦合。 | 中：审计结果与线上判定不一致、改动需改多处、单元测试难覆盖。 | **合并**：抽出纯函数共享核心（geometry/candidate/relations/claim validation），运行期与审计共同消费；audit 只读调用公共 API，禁止 import controller 私有函数。依赖 C-01/C-04。 |
| **P-14** | B / S2 / P2 | 双 conversation/日志源与 trace 真值歧义。`utils/logger.py:58-133`（`init_sft_session` 写初始 user；`add_system_message` 只进 logger）；`controller.py:3594,3808-3809`（controller conversation 自建）；`mllm/qwen_client.py:229-260`（model_calls raw/effective/prompt）；`scripts/analyze...` 与审计脚本分别读 trace conversation / record model_calls。 | A2 trace `conversations` 含初始 user，但 `model_calls[0..n].prompt_text` 的实际历史从第 2 轮起不含初始 user；logger `add_system_message` 与 controller `conversation.append` 双写但无一致性校验；trace 同时保存 raw_output 与有效 repaired_output。 | 中：审计/分析若用 `conversations` 会误判模型看过什么；SFT 数据与真实上下文不一致风险。 | **合并**：单一 turn 事件日志（role/content/images/system_injected/raw/effective/protocol_mode/round）作为 trace 真值，派生展示视图；保存实际发送 prompt 的 hash/摘要并校验与 conversation 一致。依赖 P-01/C-05。 **§14.187 状态：已解决（含边界说明）并合并 main（合并提交 `0cc939c1`；运行时修复 `546b18d2`；controller/logger/trace/model_calls 统一且 full60 0 一致性违规；见 §15 与 `REPORT_14186.md`）。** |
| **P-15** | B / S3 / P2 | 大量自然语言正则累积，难维护且互斥困难。`controller.py:1570-1576,1636-1716,1980-2670`；`utils/coverage.py:37-70,155-470`；`utils/evidence_ledger.py` 多类正则；`state_machine/abstention_reasons.py:166-248`；`state_machine/synthesis_report.py` 自然化正则。 | 9e37 证明“未测量”句式变化即漏检；提示词同时要求模型自由自然语言说明，控制器却用有限正则反推事实。§14.178/179 修复阈值语义后仍有余留非阈值误判；多处 negation/exclusion 规则各写。 | 中：规则脆弱、误报/漏报随措辞漂移，修改一条正则可能影响另一条。 | **迁移**：只在“自然语言结论必须被审核”的场景保留少量高精度模式；把可结构化的事实（工具状态、数值、ID、bbox、关系、标签、预算）改为 schema/引用/结构化校验；用表格记录残留 regex 及 owner。依赖 C-02/C-04。 |
| **P-16** | C / S1 / P1 | 统一 Investigation State 与 Evidence Ledger 缺失。`state_machine/investigation_state.py:1-1060` 仅审计；`controller.py` 运行期变量与 `utils/evidence_ledger.py`、`utils/coverage.py` 分离。 | 需要回答：raw 事实（token 状态/值/候选/地图/artifact）→ 测量状态（Measured/Unmeasured/Unavailable/Failed）→ 结论状态（Model Uncertain/Failed）没有单对象；检查/提示/合成各自重建。 | 高：无法保证提示、校验、报告、synthesis 读同一事实；Unmeasured 与 Uncertain 永远纠缠。 | **重写** C-01：运行期 `InvestigationState`（唯一事实权威，含 event log/revision）+ `EvidenceLedger`（数值/引用权威）+ `ToolOutcome`；所有视图由它派生。保留纯数据兼容 JSON snapshot。 **§14.188 状态：部分解决（运行期 tracker + 冻结快照 + 事件 seq + 离线共享转移已落地；EvidenceLedger/数值声明/候选等尚未全部并入统一对象；见 §16）。** |
| **P-17** | C / S1 / P1 | 统一校验架构缺失：客观/主观/策略/纠正层次未分。`controller.py:5050-6360`（多检查块与多个 continue/correction），`utils/coverage.py`、`utils/evidence_ledger.py`、`utils/certainty.py`、`utils/bbox_review.py`。 | 同 verdict 可触发 LAST CHECK 多 kind、label conflict、certainty、evidence correction；检查顺序与门控决定是否合并、是否重跑、是否覆盖；extra final-only 只修标签冲突不重跑其他。 | 高：不可预测的多轮行为与遗漏；新增规则易产生旁路。 | **重写** C-02：`ValidationPipeline` 返回 problem list（含 severity/kind/objective/subjective/needs_tool/feedback/owner），统一排序聚合；客观项常开；主观项由 LAST CHECK policy 配置；纠正后重跑受影响校验；输出单一 `feedback_plan`。依赖 P-16。 **§14.188 状态：部分（closing/coverage 读取同一 snapshot；统一 ValidationPipeline/FeedbackPlanner 未做；见 §16）。** |
| **P-18** | C / S2 / P1 | Prompt 构成非单一来源，mode/配置/legacy 串扰。`mllm/message_builder.py:792-927` build_forensic_prompt 拼接/替换，`controller.py:8458-8468` `_system_texts`，`main.py:210-249` 构造，`scripts/run_vllm_14160.py:328-332`；`controller.py:3720-3736` protocol_mode 选择。 | fast/deep 共享大部分常量再 replace；first_look 仅提示块开关；`restore_fast_prompt` 可再次改 fast 文本；build_messages 空历史硬编码 deep 任务；系统提示与初始 user 无同一 mode 来源。 | 中高：一处改动跨 mode 泄漏；无法局部 A/B；prompt hash 与行为难对应。 | **重写** C-03 PromptBuilder：`PromptSpec(mode, tools, flags, schema_version)` 单一生成 system+initial_user+state/evidence/feedback 模板；分公共工程规则与 mode 策略；删除隐式默认与 replace 拼装。依赖 P-01/P-08/P-10/P-11。 **§14.188 状态：未改（PromptBuilder/提示词单一来源未做；见 §16）。** |
| **P-19** | C / S2 / P1 | Tool Executor/Evidence 接口不统一，状态分类不显式。`controller.py:4040-4815`（工具调用/失败/重复/artifact/candidate）、`:8147-8191`；`state_machine/evidence_tokenizer.py:255-760`；`state_machine/evidence_rectifier.py:82-266`；`utils/evidence_consistency.py:71-250`；`experts/capabilities.py`、`experts/capability_registry.json`。 | `status` 只有 measured/failed（token），但服务层还区分未调用/不可用/重复跳过/超预算；无信号是 measured+低值；`evidence_injection` 有 text+image/text/image/none 四轴；模型可见包经过 tokenizer、rectifier、consistency、artifact layout 多层改写；失败 token 无 raw_metric。 | 中高：分类在提示/状态/报告中无法自动一致；观测到失败/阴性/未调用被模型混写（9e37、0808）；调试难定位哪层改写。 | **重写** C-04：定义 `ToolRequest → ToolOutcome(kind=success_signal|success_no_signal|failed|unavailable|duplicate|budget_denied, raw, token_id, artifacts, error)`；执行器只写 outcome/ledger；EvidenceTokenizer 为纯 projection；rectifier 改为版本化 policy 并在 token/原文留痕；提示/校验只读 projection。 **§14.188 状态：部分（tracker 已显式记录 measurement/failure/duplicate/request_not_executed/budget/termination，工具 outcome 枚举/Tokenizer/Rectifier 未改；见 §16）。** |
| **P-20** | C / S2 / P2 | Halting/Closing/Synthesis/Audit 生命周期未统一。`controller.py:4820-5050`（halting）、`:5050-6360`（closure）、`:6380-6855`（extra final）、`:6880-7085`（synthesis/audit）、`:7935-8145`；`state_machine/synthesis_report.py:802-1701`。 | 正常裁决、强制结论、最终标签冲突、extra final-only、synthesis 各自路径；synthesis 冻结部分字段但最终 verdict 之后仍可能被 extra final 修改（extra final 在 synthesis 前执行，但 synthesis 只验证 frozen/preserved）；失败 synthesis 返回空字符串；审计 build 仅事后读 conversation/record。 | 中：终态语义（谁拥有最终字段、何时冻结、失败时如何回退）难以证明；审计与线上状态不一致。 | **迁移** C-05：定义 `FinalizationSnapshot`（verdict/report/reasoning/state_revision/evidence_digest），只有 Finalize 阶段可写；Halting 只决定是否结束/允许动作；Synthesis 只读 snapshot；Audit 从同一 snapshot+event log 重建。依赖 P-16/P-17。 **§14.188 状态：部分（调查状态已冻结并供 synthesis/audit 读取；完整 FinalizationSnapshot/统一生命周期未做；见 §16）。** |
| **P-21** | C / S2 / P2 | 模型自主权边界与“控制器可改写内容”没有契约。`controller.py` 输出改写点：`_normalize_measured_tool_status`、report fallback/prefix、`EvidenceRectifier`、`EvidenceConsistencyChecker.enforce`、`synthesis_report._naturalize_text`、`joint_verdict.finalise_overall_truth`；`mllm/message_builder.py:929-1004` synthesis prompt 也声称只解释不改判。 | 控制器多数地方保留标签，但会改 report/token 文本/补兼容字段；某些兜底会静默生成报告；没有一份“format repair/objective metadata/prose rewrite/factual judgment/final label”分级清单在代码中强制。 | 中高：审计者/训练者无法区分模型原话与控制器文字；未来改动易越过“不改 auth label/自然语言判断”红线。 | **重写** C-06 契约模块：枚举允许的 mutation 类型与记录格式；默认仅格式修复+结构化元数据/校验反馈；自然语言改动一律保留 raw+diff+reason，不静默替换；禁止控制器改 label/local/certainty。依赖 P-07/P-20。 **§14.188 状态：部分/未改（状态层不改标签；report 静默改写/自主权 contract 未修；见 §16）。** |
| **P-22** | D / S1 / P1 | 模型证据采纳/视觉判断不稳定，不能靠控制器硬规则替代。历史案例 44747（强 TruFor .903/.814 onGT .805 被自然连贯否决为 Not tampered）、55762（TruFor .854/.546+PIM 同区但 GT IoU .041→Uncertain）、3aac/0824（视觉错误框+中低可靠 TruFor .820/.463、.846/.519→Real FP）、0808（PIM 阴性/弃权）、67476（PIM 同区支持正确 Tampered）。 | A2 60 归因：PIM 阴性/过早停止/过度弃权 14 例；正向证据采纳仅 6；中低可靠+视觉异常误采纳 2；强 TruFor 高可靠 16 例中仍 1 例错误否决；双专家交叠/包含 13 例中 3 采纳/3弃权/7未编辑弃权。 | 高：直接决定局部 TP/FP/弃权与总体；工程修复只能减少噪声，不能替代校准/SFT。 | **保留自主权+后续 SFT/策略实验**；建议先修 P-01/P-03/P-08/P-09/P-16/P-17，再用受控单因素实验测提示/SFT；不要把个案写成控制器标签规则。 |
| **P-23** | D / S2 / P1 | PIM 价值判断、阴性/独立/同区语义与弃权校准。`state_machine/candidate_policy.py`、`mllm/message_builder.py:506-650`、`controller.py:417-1017,7410-7843`；§14.183 人工复核 23 张新增 PIM 图。 | 新增23张 A0→A2 总体18→18、局部16→7、局部弃权6→15；10 张 Not→Uncertain 主因 H4（PIM 前首裁已 U）、B3、C2、F1；PIM 有效阳性2、有效阴性4、有效空间复核3、无效冗余5、干扰误导8、合理保留不确定1；返回后使用正确7/部分4/错误不足12。 | 中高：PIM 调用增加但采纳/弃权质量下降；部分源于模型，部分源于提示/投递（P-08/P-09）。 | **先修投递与规则一致性，后做调用价值/采纳实验+SFT**；报告区分有效阴性/独立候选/请求区；建立 PIM 单因素评价指标（改变判断/新FP/新弃权），不将“调用次数”当质量。依赖 P-09/P-18。 |
| **P-24** | D / S2 / P1 | MLLM 区域坐标 XY/YX 顺序偏差与空间语义。§14.183 离线审计（`sft_data/deep_state_visual_order_14181_20261223/analysis/coordinate_pim_14183/`、`review_14183/`）；`mllm/message_builder.py:215-247` DEEP_STRUCTURE_A_BLOCK、`utils/parser.py:157-240,275-360`、`state_machine/controller.py:362-403` `_bbox_iou`、`state_machine/evidence_tokenizer.py:84-108` position_hint、`state_machine/spatial_relations.py`。 | 代码链路全 YX 一致；但 A2 60 图 40 条唯一 MLLM bbox 中 19 自行（14 具体+4 全图+1 跨轮），9 非歧义自行框仅 2 框；交换 XY 后 mask .005→.678、bbox .008→.831、hit0→2；人工文字 19 自行框偏 XY7/偏 YX1/对称或不可区分5/inconclusive2/全图4；duck/sub19 强 XY，sub13 偏 XY。 | 中高：模型自选区域与专家/最终区域错位，影响定位/证据匹配与后续采纳；修 controller 坐标链路本身不够，需模型输入/提示/adapter+评测。 | **作为独立前置/并行工作项**：先做输入契约与提示示例（明确 YX 顺序/命名/转换规则）及可选 adapter/坐标校验，再评测；不要在没有基线验证时改 controller 内部一致 YX 约定。与 P-18 提示整理协调，但不与 Unmeasured/证据采纳混成一个实验。 |
| **P-25** | D / S2 / P2 | SFT/校准数据与评测口径的长期能力项。历史 §14.145–155、§14.180–183；`DEEP_STRATEGY_REVIEW.md` C/D 类；A0/A1/A2 结果。 | 过拟合 16/60 风险、PIM/水印/自然结构反证、生成纹理 vs 局部编辑、强档采纳、Uncertain 校准、原图视觉核验等都需要轨迹训练与跨域 hold-out；历史多次证明控制器提示/规则硬编码换指标会带来过拟合/退化。 | 中高：不解决则长期上限受模型能力限制；过早 SFT 会固化工程噪声。 | **工程稳定后开展**：固定 state/prompt/validation 版本，建立新 200 图跨域 hold-out，构造采纳/反证/弃权/坐标轨迹；不以原 60/200 训练混测。依赖 P-16–P-18、P-22–P-24。 |

### 1.3 E 类：合理保留（不是缺陷，整理时不得误删）

| 编号 | 保留项 | 位置/语义 | 理由与整理边界 |
|---|---|---|---|
| **E-01** | `EvidenceLedger` 数值/字段/方向/引用缺陷校验 + 一次纠正 | `utils/evidence_ledger.py`；`controller.py:5780-5925` | 防捏造/错引/把规则阈值当实测值；§14.178/179 已验证。保留并扩展到结构化状态声明，但纠正采纳需修复 P-04。 |
| **E-02** | 最终标签一致性（local Tampered ⇒ overall Fake）+ 不改标签 + 预算边界最多一次 extra final-only | `controller.py:5535-5670,6025-6120,6520-6800` | §14.154 修复有效，直接解决冲突与预算；保留语义，合并进统一审查计划，extra final-only 只能修正标签/报告且须重跑相关校验（不得静默改标签）。 |
| **E-03** | 深判 LAST CHECK 的实质性项（coverage substantive、candidate exclusion/policy、closing consistency、local closing）与快判固定 Real 复核 | `controller.py:5060-5530`；`_fast_low_probe_without_local` `:7845-7914`；`main.py` fast/deep 配置 | 这些检查针对真实历史错例（未测局部仍结案、强候选未解释、低 PROBE 早停 Real），是模式策略/证据充分性提醒，值得保留但统一状态/去重/预算与反馈聚合。 |
| **E-04** | 结构修复/格式诊断、协议单动作、重复动作/无效动作/预算停止、强制结案审计 | `utils/parser.py:275-360,452-790,861-897`；`mllm/qwen_client.py:171-330`；`state_machine/halting_v3.py:62-231`；`controller.py:3720-5050` | §14.163 格式工程有效；保留解析器确定性修复与预算/循环保护，但 client 2 次重试与 controller repair 双层需统一记账/日志，不应静默吞掉轮次。 |
| **E-05** | 只读审计与独立 synthesis 冻结/证据保全 | `state_machine/investigation_state.py`、`investigation_audit.py`、`abstention_reasons.py`、`spatial_evidence_audit.py`；`synthesis_report.py:802-1701`；`controller.py:6880-7085,7935-8145` | 只读可观测性/事后解释有价值，§14.145–155 验证风险低；保留输出 schema 与 frozen/evidence digest 检查，但改为消费统一状态/公共纯函数（P-13），并明确失败时不得伪造 synthesis。 |
| **E-06** | 关键语义必要性（whole/local 独立、未测量≠阴性、PIM 无可靠性图、not tampered 非证明、原始图观察、suspicious_regions 语义） | `mllm/message_builder.py` DEEP_OVERALL_RULES / JOINT_GUIDANCE / PIM 规则；`state_machine/candidate_policy.py` | §14.114/§14.115 经验表明过度精简会损害局部检测；保留语义，但压缩重复措辞、消除相反指令，不能把必要规则删成一句口号。 |

---

## 2. 实际执行流程还原（fast / deep）

> 说明：以下以**当前分支实际运行代码**为准，标注共享、模式专属、配置开关。`HALTING_POLICY` 默认 `v3`；`MAX_MODEL_TURNS=6`、`MAX_EXPERT_CALLS=5`、`MAX_TURN_COST_WEIGHT=0.5`（`config.py:35-54`）；工具默认 `probe/trufor/pim`。`FIRST_LOOK` 当前只是提示词块开关（`build_forensic_prompt`），不是 controller 阶段。  
> 重要前提（P-01）：controller 的 `conversation` 初始为空，`run()` 不把 `logger` 的初始 user 放进 conversation；首轮调用 `build_messages` 时因 history 为空追加硬编码深判默认任务+原图；之后只把模型输出追加到 conversation。

### 2.1 共享启动与单轮骨架

```text
main.py/run_vllm_14160.py 构造 ForensicStateMachine(request_mode, experts, last_check, candidate_exclusion, ...)
  └─ __init__ (controller.py:3384-3491)
       ├─ 校验 request_mode ∈ {fast, deep}; evidence_injection ∈ {text+image,text,image,none}
       ├─ capability_registry 建立 call_id ↔ source_name 反向表；_known_parser_tools
       ├─ _uses_reference = uses_reference_posterior(HALTING_POLICY)；v3 不加载校准表
       └─ 保存 _last_check / _candidate_exclusion / _fast_real_guard（fast_real_guard 仅保留兼容，不再门控）
run(image_path, ground_truth) (controller.py:3558)
  ├─ mllm.reset(); 载图/尺寸; logger.init_sft_session(...)  ← logger 写入 mode 专属初始 user，但 controller 不用它
  ├─ conversation = []  (P-01)
  ├─ while model_turn_count < MAX_MODEL_TURNS + 1:  (controller.py:3720)
  │    ├─ protocol_mode 选择: verdict_validation_pending→final；
  │    │   deep 有 review_permission_pending→其 protocol_mode；status_rewrite_pending→final；否则 normal
  │    ├─ raw = _generate_model(image_path, conversation, protocol_mode)  → client.generate(...)  (qwen_client.py:171)
  │    │     ├─ qwen/vllm client: _build_messages → message_builder.build_messages(system_prompt, history)
  │    │     ├─ 首轮(history空): build_messages 加 [原图 + 硬编码深判默认任务]；fast 也如此（P-01）
  │    │     ├─ 后续(history非空): 仅 system + conversation 中 gpt/user 轮；user 轮只附加该轮 image_paths artifact（最多4张）；无初始原图/任务
  │    │     └─ client 内部格式重试最多 2 次（_max_retries=2, qwen_client.py:202-320），每次 _inference；
  │    │        attempt 记录 raw_output/effective_output/repaired_output/prompt_text/input_stats；
  │    │        重试消息追加为临时 user correction（不进入 controller conversation）；耗尽返回最后 effective_output 且 _last_attempt_valid=False
  │    ├─ controller 再调 Parser.repair_structural_output(...) 做确定性补闭合/结构修复，记录 controller_format_repairs
  │    ├─ Parser.diagnose_format(...); legacy_lenient_normal 兼容无 _last_attempt_valid 的脚本 client
  │    ├─ logger.add_conversation_turn("gpt", raw_output); conversation.append(gpt, raw_output)
  │    ├─ Parser.protocol_action(raw_output, _known_parser_tools) → calls / verdict / 结构错误
  │    ├─ 若 fast_real_review_pending: 独立分支检查本轮响应（合法局部 call 或 verdict；否则回退 pre-review Real）
  │    ├─ 若协议违规/多动作/未闭合/权限拒绝: 记录 protocol_violations/refusal，注入 System 反馈，continue 或处理
  │    ├─ 若有 calls:
  │    │    ├─ 未知/不可用工具 → unavailable_tool_calls + notice；已测 source → skipped_duplicate_calls（不执行、不扣预算；v3 会算 no_progress/repeated）→ notice；continue 前仍走状态/halting 更新
  │    │    ├─ 否则 expert_call_count += 1；expert.analyze(image)（整图，bbox 只是区域请求）
  │    │    ├─ 异常 → failed token(E-failed-…, status=failed, failure_kind/reason) + notice/state_note（不写 measured_sources/failed_sources.add）
  │    │    ├─ 成功 → calibration(uses_reference 时) → EvidenceTokenizer.tokenize(global scope, diagnostic bbox/region_normalized, call_id/capability)
  │    │    │        → EvidenceRectifier.rectify(prefer_registry=not uses_reference)（可能改 token support/interpretation_text）
  │    │    │        → EvidenceConsistencyChecker.enforce（失败时 token.support="Uncertain" + consistency block）
  │    │    │        → post-hoc duplicate evidence_id 抑制；更新 seen_evidence_ids / measured_sources / failed_sources.discard
  │    │    │        → 持久化 artifacts（区域 crop/异常图/可靠性图/对齐 PIM board）；候选 build_candidates_with_spatial(previous candidates, max3, mask IoU≥0.20 merge...)
  │    │    │        → 计算 candidate_followup_hint / 更新 candidate_history / PIM _pim_region_check
  │    │    │        → token append evidence_chain + logger；model_delivered slim；向 conversation 注入 evidence JSON 文本或 artifact images（取决于 evidence_injection）
  │    │    │        → _state_note(...)（每次重算 measured/failed/remaining；deep 动态 local_note）；必要时 local_followup_hint 一次性；fast _fast_local_evidence_note / deep _deep_local_evidence_note（大段政策）
  │    │    └─ continue 回主循环（下一轮模型）
  │    ├─ 若无 calls/verdict: 格式修正（fast 总是强制；deep 按 format_invalid/validate_tag_structure）→ 注入 correction → 下一轮
  │    ├─ halting:
  │    │    ├─ v2/v3: turns_without_new_evidence; action_signature/repeated_action_turns/invalid_action_turns；
  │    │    │   v3 HaltingPolicyV3.decide -> legal verdict immediate halt(model_concluded)；illegal label continue+protocol note；
  │    │    │   invalid_actions>=3 format_failure；repeated>=2 loop_protection；turns>=6 或 calls>=5 budget_exhausted；
  │    │    │   continue 时可发一次 advisory（仅参考估计）
  │    │    ├─ accepted = v3: legal label + report；v2: policy accepted reason
  │    │    ├─ audit verdict round 记录（deep accepted）
  │    │    ├─ 进入 verdict checks / LAST CHECK / 审查反馈 / 纠正块（见 §6）
  │    │    ├─ v1 分支（仅 HALTING_POLICY="v1"）：旧 HaltingChecker；VERDICT_OUTPUT break；预算/冲突强制 _request_conclusion（见 P-12）
  │    ├─ 最终裁决组装:
  │    │    ├─ adoption: accepted 且有 report → raw_output/candidate；否则 _conclusion_note + _request_conclusion 强制结案（model_turn_count++, forced_conclusion_turns++，calls 不执行，adopted_from=closing_turn）
  │    │    ├─ EvidenceLedger.from_session + same_region/structured region findings；有 defect 时一次 _request_conclusion 纠正（不执行 calls）；final_output=corrected（P-04）
  │    │    ├─ final_label/verdict_status（v3: legal→model_concluded，否则 Uncertain/no_parseable_conclusion）
  │    │    ├─ certainty 校验/状态；coverage_issues 最终审计；last_check_unresolved；joint_fields extract_overall；joint_issues
  │    │    ├─ bbox_review.review_flags；report fallback + _normalize_measured_tool_status + tool_status 前缀（P-07）
  │    │    ├─ final_verdict 字典（tool_status/verdict_validation/evidence_check/coverage_check/certainty_check/conclusion/candidate_assessment/turn_accounting...）→ break
  │    └─ 循环结束后的后处理:
  │         ├─ final_verdict None → fallback Uncertain/no_parseable_conclusion
  │         ├─ fallback hard consistency audit (deep local conflict → pending extra final-only)
  │         ├─ extra final-only（仅 v3 deep 有 local + verdict_validation_failed + 未用过）：一次 protocol_mode=final，允许合法 verdict/report、禁止 calls；采纳/失败均记审计；不重跑普通 LAST CHECK，只重算 coverage/certainty（P-06/P-17）
  │         ├─ _run_independent_synthesis（仅 deep 有 local capability；冻结 verdict/state 字段；失败返回空 synthesis，记录 synthesis_check）
  │         ├─ build_session_investigation_audit（事后 replay tracker + abstention + spatial audit）
  │         ├─ counters/SFT save/return
```

### 2.2 fast 模式流程（共享骨架下的差异）

```text
request_mode="fast"；A2历史/常规构造: last_check=False, candidate_exclusion=False（main build_pipeline: candidate_exclusion 默认 fast=False）
  ├─ system prompt: build_forensic_prompt(request_mode="fast", allowed_tools=...) = 27,754 字符 (sha16 7d4bfa117fab7a84)
  ├─ 初始 user: P-01 导致实际首轮发给模型的是 build_messages 硬编码深判默认任务；logger 里“请快速判断这张图像…”未进入 model prompt
  ├─ tools: 通常 probe/trufor/pim；schema fast（仅 verdict+report，无需 local/certainty/joint fields）
  ├─ 第一轮：模型看原图 + 默认任务 → 输出 <planning>? + 单 call 或 verdict
  ├─ 工具执行/失败/重复/证据投递：与共享路径相同；但 candidate/followup 与本地 note 使用 _fast_local_evidence_note（简要候选，不带 deep 政策）
  ├─ 裁决后检查（fast 实际启用项）:
  │    ├─ closing_consistency: 不启用（deep+last_check）
  │    ├─ local_closing: 不启用（deep+last_check）
  │    ├─ fixed fast Real review（R-fast-real）：if v3+fast+accepted+verdict Real+未 sent+turn<MAX+calls<MAX+_fast_low_probe_without_local（仅整图且低方向）→ 发送固定复核提示；下一轮只接受合法局部 call 或 verdict；非法响应回退 pre-review Real（core lines 5244-5280, 3886-3925, 7851-7914）。不受 last_check 开关影响（fast_real_guard 字段已不控制）。
  │    ├─ closing_gap（R-closing-gap）：仅当 last_check=False 时依赖 not preclose_checks（一次机会），fast 可用；检查 Uncertain 文本引用未试专家；turn<MAX、calls<MAX；无 deep review_entry 机制（review entry 只在 deep 创建），反馈为 review_notes 直接消息。
  │    ├─ coverage_review/candidate_exclusion：不启用（deep+last_check）
  │    ├─ label conflict：不启用（deep）
  │    ├─ certainty：不启用（deep）
  │    ├─ evidence_check：启用（strict_local_aliases=True）；仍检查 ledger 数值/字段/引用 + same_region/structured citations；defect 一次纠正（P-04）
  │    └─ 最终 label：v3 model_candidate 合法标签→model_concluded；候选无 report 时 _conclusion_note 强制结案；无 cautious；无 deep joint coverage 终审（coverage_check 仅 deep）；bbox review flags 不用于 fast
  ├─ 独立 synthesis：不启用（仅 deep 有 local capability）
  └─ 审计/记录: SFT record + trace；investigation_audit 仍可事后构建; fast 既无 LAST CHECK 大部分客观检查，也有固定 Real 复核与 closing_gap（模式策略）
```

**fast 关键不对称**：①首轮初始任务错成 deep 默认；②deep 的 coverage/local_closing/candidate_exclusion 等检查全部关闭；③固定 Real 复核只在“仅整图低分且 local 未测”时触发，不是通用 last_check；④`closing_gap` 在 fast 仍依赖 `last_check` 与否决定是否只一次 `preclose_checks`；⑤无 synthesis、无 certainty、无标签冲突检查（最终标签非法仍会由 v3 fallback 为 Uncertain/no_parseable）。

### 2.3 deep 模式流程（A2 60 实际采用配置）

```text
request_mode="deep"；A2 60: fast_real_guard=False, first_look=False, fast_first_look=False, last_check=True, candidate_exclusion=True (run_vllm_14160.py:328-332, 375-379)
  ├─ system prompt: 45,669 字符 (ba276e6075883936)；若 first_look=True 则 +855=46,524 (d9e99a496390811e)
  ├─ 初始 user：P-01 同上，首轮 build_messages 硬编码 deep 默认任务+原图；logger 初始 user 未进模型上下文
  ├─ schema: JOINT_VERDICT_JSON + local_manipulation/suspicious_regions/certainty/primary_evidence/report；DEEP_STRUCTURE_A_BLOCK 要求首轮 Visual Observation→Anomalies→Region→Target/Hypothesis（但 controller 无强制 phase）
  ├─ 工具/失败/重复/证据投递共享路径；deep 额外执行 _deep_local_evidence_note（每次局部返回大段政策）、PIM region/spatial 提示；local_followup_hint 全局一次性（任意模式）
  ├─ 裁决后（accepted v3 后，进入 LAST CHECK，按下列顺序执行；每项触发可能生成 review_entries/notes，最后统一权限/反馈）:
  │    1) closing_consistency (R-CC): deep+last_check+overall!=Uncertain+turn<MAX+calls<MAX；文本说某未试可用专家能补 Uncertain 分项→issue key ("closing_consistency","closing_gap",evidence_key,cited_tools) 去重；substantive=True；review entry。
  │    2) local_closing (R-LC): deep+last_check+已有 measured_local_sources+turn<=MAX（不查 calls<MAX）；_local_closing_gap 三类 issues：measured_tool_reported_missing（alias-specific/generic regex）、tampered_without_local_region（Tampered 无局部 bbox/local evidence_id）、tampered_without_strong_candidate（cited candidates 无 strong）；issue key 按 issue 独立去重；仅 tampered_without_strong_candidate 为 substantive，可用 local tools；其余仅重写。9e37 因 generic regex 不匹配而漏掉。
  │    3) fast Real review：deep 不走（仅 fast）
  │    4) closing_gap (R-CG): (fast or last_check)+if last_check else not preclose_checks+turn<MAX+calls<MAX；Uncertain 文本引未试 served expert；deep+last_check 时 issue key ("closing_gap","uncertain_tool_gap",evidence_key,untried_tools) 去重、substantive=True；fast/non-last_check 只进 preclose_checks/notes。
  │    5) coverage_review (R-COV): deep+accepted+last_check；coverage_issues(overall_schema=True) 可行动项 filtered by issue key ("coverage",code,evidence_key,(field,tools))；gate turn<MAX（无 calls<MAX）；substantive codes 仅 5 个（whole_image_without_probe/local_manipulation_without_trufor/local_uncertain_without_trufor/overall_real_with_unmeasured_whole/overall_fake_without_support）；其他 actionable 只反馈/不提供工具；coverage_check_sent 标志。
  │    6) candidate_exclusion (R-CE): deep+last_check+candidate_exclusion+local_manipulation==Not tampered+turn<MAX+calls<MAX；先 _candidate_policy_gap（TruFor mean≥.5 & rel≥.7 & overlap high pixels，或 weak rel<.5；有具体 watermark/seam 排除词可豁免）否则 _candidate_exclusion_gap（未解释 material local candidate）；issue key 按 candidate_ids；substantive=True，可用 local tools。
  │    7) label conflict (R-LBL): deep+v3+has local；local==Tampered & overall!=Fake；独立 last_check/dedup，优先于普通 review；若 turn<MAX → 合并 other review entries (剔除 coverage 中重复/冲突项) + 未发送 certainty 提示成一份 _final_validation_feedback，设置 verdict_validation_pending，清空 review entries/notes，continue；若已到边界 → 记录 pending extra final-only，不立即改标签。
  │    8) deep review_entries 权限 (R-PERM): 合并所有 entries；substantive + 有可调用 applicable_tool + budget_remaining→protocol_mode normal（允许 call_one_untried_expert 或 rewrite_verdict）；否则 final（只重写）；写 review_action_permission_audit；注入合并 feedback；continue。
  │    9) certainty (R-CERT): deep+accepted；certainty_issues(candidate, verdict) 违规且未发送且 turn<MAX → 一次 feedback/continue，独立于 last_check。
  │    10) evidence ledger + citation check (R-EV): 所有 adopted conclusion（candidate/closing/correction）都过 EvidenceLedger.from_session；检查 defect（数值/阈值/方向/归属/未投递字段/跳过调用当新证据等）+ _same_region_citation_findings + _structured_region_citation_findings（bbox/候选归属/交叉引用）；有 defect 则一次 _request_conclusion 纠正（额外 model_turn_count，不算强制/extra），纠正后 final_output=corrected 无条件（P-04），记录 evidence_check；不重跑 LC/CC/CG/COV/CE。
  │    11) 最终组装（R-FINAL）：v3 label/certainty_issues；joint extract_overall；final coverage_issues/actionable + last_check_unresolved（reason budget_exhausted 或 not_repeated_same_evidence）；bbox review flags；report fallback/normalize/prefix；candidate_assessment；local_downgrade audit；final_verdict + 字典字段；break
  ├─ 后处理:
  │    ├─ fallback/forced conclusion 未走正常块 → hard consistency audit；冲突记 pending extra final-only
  │    ├─ extra final-only (R-EXTRA): deep+v3+local+verdict_validation_failed+extra_turn_count==0；protocol_mode=final，发 _final_validation_feedback(extra_final_only=True)；只接受合法 label/report且无 calls；采纳则更新 label/local/certainty/report/coverage/certainty_check；否则记 failure_reason；不重跑普通 LAST CHECK/ledger/结构化引用（只重算 coverage/certainty）
  │    ├─ independent synthesis (R-SYN): deep+local capability；冻结 verdict/local/certainty/report/reasoning/suspicious_regions/verdict_status/whole_image_generation 等 protected keys；只读 evidence_chain/measured/failed/served；自然化文本仅作“调查阶段文字说明（仅用于理解裁决理由）”；失败/无接口→synthesis=""，synthesis_check 记 failed/skipped；不覆盖冻结字段
  │    ├─ investigation_audit (R-AUDIT): build_session_investigation_audit 从 conversations/evidence_chain 回放 InvestigationTracker、targets、events、first_verdict_attempt、abstention_reasons、spatial_evidence_audit、evidence_audit；counters/result 带回
  │    └─ counters/SFT save（logger conversations 与 model_calls 分存）
```

### 2.4 共享 / 模式专属 / 配置开关矩阵

| 能力/阶段 | fast | deep | 配置开关/默认 | 说明 |
|---|---|---|---|---|
| 工具集合 | probe/trufor/pim（默认） | 同 | `build_pipeline(tools=...)` | registry 决定 call_id/capability；历史 6 工具仍可显式传 |
| 系统提示 | `build_forensic_prompt(fast)` | `build_forensic_prompt(deep)` | `first_look`/`fast_first_look` | FIRST LOOK 仅追加提示词，不建 phase；`restore_fast_prompt` 可改 fast 文本（P-11） |
| 初始 user | 代码意图快判句（logger）但实际首轮错成 deep 硬编码 | 硬编码 deep 默认任务 | `build_messages` history 空分支 | P-01 |
| 结构/输出 schema | verdict+report，无 certainty/joint | overall+local+suspicious_regions+certainty+report | `request_mode` | parser 支持可选标签/别名；协议 action 校验 |
| 格式重试 | client max 2 次 + controller repair | 同 | client `_max_retries=2` | client 重试不占 controller turn；P-14/E-04 |
| FIRST LOOK | 仅当 `first_look=True` 或 `fast_first_look=True` 追加 `FIRST_LOOK` 到 mid | 仅当 `first_look=True` 追加 | 默认 False | 当前 A2 first_look=False；无 controller 首轮视觉门控 |
| 工具 missing/duplicate/failure | 共享 | 共享 | 无 | unavailable_tool_calls/skipped_duplicate_calls/failed_tool_calls |
| evidence injection | 共享四种 | 共享 | `evidence_injection` 默认 text+image | none/image/text/text+image；计划只执行 tool，仍记 token |
| 固定 fast Real review | 启用 | 不启用 | `fast_real_guard` 字段保留但不再门控 | 仅低整图+仅整图+local callable+未试 |
| closing_gap | 启用（last_check=False 时只 preclose 一次） | 启用（last_check=True 时参与去重/entry；关闭时 not preclose_checks） | `last_check` | fast/deep 共用 helper，权限只有 deep entry |
| coverage_review/local_closing/closing_consistency/candidate_exclusion | 不启用 | 仅 `last_check=True` | `last_check`；candidate_exclusion 另有开关 | deep A2 全开 |
| label conflict | 不启用 | 启用（deep+local capability） | 无 last_check 依赖 | 独立优先级、合并 feedback |
| certainty | 不启用 | 启用 | 无 last_check 依赖 | 一次机会 |
| EvidenceLedger/citation | 启用（strict_local_aliases=True） | 启用 | 无 last_check 依赖 | 裁决后；一次 correction；P-04 |
| extra final-only | 不启用 | deep+v3+local+validation failed | `MAX_MODEL_TURNS` 边界 | 只修 label conflict；不重跑全部检查 |
| synthesis | 不启用 | deep+local capability | 模型接口是否提供 `generate_independent_report` | 冻结字段/失败为空 |
| investigation audit | 事后可选 | 事后构建 | trace/result 写入 | tracker 不参与运行时 |

---

## 3. 控制规则全量清单

> 规则编号与 §6/§8 对应；`LC` = LAST CHECK 开关（`self._last_check`）门控；“行”为当前文件行号（审计时）。`Dedup` 指是否写入 `last_check_seen_issues` 及键；`生效` 指当前默认配置（v3）下的实际行为。

| 规则 | 名称/目的 | 文件:函数:行 | 模式/触发 | 动作与反馈 | LAST CHECK? | 去重/次数 | 生效/历史/建议 |
|---|---|---|---|---|---|---|---|
| **R-INIT** | 会话重置/载图/logger/初始 conversation | `controller.py:3558-3610`；`logger.py:58-107` | 所有；每次 run | 重置 mllm；logger 写 mode 初始 user；controller conversation=[]（P-01） | 否（非检查） | 1 次/会话 | 生效；建议重写为共享初始状态/任务 |
| **R-MSG** | prompt 构造与图片历史 | `message_builder.py:1049-1112`；`qwen_client.py:365-373` | 每次 generate | 空 history 补 deep 默认任务+原图；非空只看 history/artifact 图；client system prompt 由 build_pipeline 注入 | 否 | 每次 | 生效但有 P-01/P-11；重写 builder |
| **R-CLIENT-FMT** | client 格式校验/重试/结构修复 | `qwen_client.py:171-330`（`_max_retries=2`）；`parser.py:576-740` | 每次 model 输出 | 诊断→repair→重试（最多2次）→耗尽返回 effective + `_last_attempt_valid=False`；临时 correction 不进入 controller history | 否（隐藏层） | 同一次 controller turn 内最多3次生成 | 生效；保留格式工程，统一日志/计数（E-04/P-14） |
| **R-CTRL-REPAIR** | controller 确定性结构补闭合 | `controller.py:3742-3778`；`parser.py:576-740` | 所有（若 client 未修） | `repair_structural_output`，记录 controller_format_repairs；不改变语义字段 | 否 | 每次输出一次 | 生效；保留（E-04） |
| **R-FMT-DIAG** | 格式诊断/legacy lenient | `controller.py:3779-3815`；`parser.py:742-897` | 每轮 | format_invalid（除非 legacy_lenient_normal）；不合法/无动作→format correction | 否 | 每轮 | 生效；保留 |
| **R-ACTION** | 协议单动作/标签解析 | `parser.py:193-240,275-360,452-575` | 所有 | 仅允许一个 <call_*>（可带 bbox）或一个 <verdict>；多动作/未闭合/未知工具→protocol_violations/refusal；tag normalize | 否 | 每轮 | 生效；保留（E-04） |
| **R-V1** | v1 立即裁决旧路径 | `controller.py` v1 shortcut/v1 loop附近（约 3820-3850, 6360-6400）；`halting.py` | 仅 `HALTING_POLICY=v1` | 旧 HaltingChecker：verdict output/budget/conflict/info gain；强制 `_request_conclusion` | 否 | 旧 | 遗留；冻结/隔离（P-12） |
| **R-V2** | v2 后验/参考策略 | `halting_v2.py`；`controller.py` v2 分支 | 仅 `HALTING_POLICY=v2`/replay | 后验校准、conflict override、advisory；v3 不加载 reference 表 | 否 | 旧 | 遗留；冻结/隔离（P-12） |
| **R-V3-HALT** | v3 停止策略 | `halting_v3.py:62-231`；`controller.py:4830-5000` | 所有默认 v3 | legal verdict→halt/model_concluded；illegal label→continue+protocol；invalid_actions>=3→format_failure；repeated>=2→loop_protection；turns>=6 或 calls>=5→budget_exhausted；optional advisory once | 否 | 每轮 | 生效；删死 confidence 字段/统一 halting（P-12/C-05） |
| **R-UNCALLED-TOOL** | 未服务/未知工具请求处理 | `controller.py:4040-4160` | 有 call | unavailable_tool_calls + notice；不计执行；继续 | 否 | 每次请求 | 生效；保留但统一 outcome 分类（P-19） |
| **R-DUP-CALL** | 重复已测工具请求 | `controller.py:4090-4165` | source 已 in measured_sources | skipped_duplicate_calls++；不执行不扣 expert budget；notice；v3 no_progress/repeated_action 计入 | 否 | 每次请求 | 生效；提示“AT MOST ONCE/返回同 token”一致；保留 |
| **R-TOOL-FAIL** | 专家执行失败 token/通知 | `controller.py:4160-4205` | expert.analyze 异常 | failed token `E-failed-...`, status=failed, failure_kind/reason；`failed_sources.add(source_name)`（代码 4180）；notice/state_note；不写 measured_sources | 否 | 每次执行 | 生效；保留但 schema outcome 化（P-19） |
| **R-TOOL-EXEC** | 专家执行成功/token/证据链更新 | `controller.py:4210-4305,4500-4670` | 成功结果 | calibration(可选)→EvidenceTokenizer.tokenize→rectify→consistency.enforce→seen/measured_sources 更新/去重 evidence_id→artifact/persisted layout→evidence_chain.append | 否 | 每次成功 | 生效；注意 rectifier/consistency 会改 token 文本/support（§7） |
| **R-CAND** | 候选/空间关系统一构建 | `controller.py:4580-4720`；`candidate_regions.py:349-570`；`spatial_relations.py:187-349`；`spatial_evidence_audit.py` | 局部地图/候选 | build C1..C3 合并（IoU≥.20 greedy）；spatial relation（overlap IoU≥.20/coverage≥.80 containment/partial≥.20 weak/disjoint）；stable ID；PIM region check；followup hint；更新 candidate_history | 否 | 每 token | 生效；多处重复，合并（P-09/P-13） |
| **R-EVID** | 证据投递（JSON/图/无） | `controller.py:4660-4820` | 成功 token | model_visible slim JSON 或 artifact images 或 none；image cap 4；local followup hint 一次；fast/deep local note；deep state_note | 否 | 每 token | 生效；重复文本多（P-10）；投递须消费统一 projection（P-19） |
| **R-STATE** | 每轮状态提示 | `controller.py:8194-8455`；`:4200-4220,4720-4770` | 每次工具返回/状态变化 | `_state_note` 重算 measured/failed/remaining；§14.181 dynamic local_note；calls_allowed 参数；fast/deep 措辞不同；System 注入 | 否 | 每次 | 生效；状态提示与覆盖检查存在直接结案 vs 必须补测冲突（P-08），迁移为 state projection（P-05/C-01） |
| **R-LOCAL-HINT** | 局部 follow-up/证据提示 | `controller.py:4750-4815,7329-7843`；`local_followup_hint_sent` | local 返回 | 一次性 local_followup_hint（任意 mode）；fast 简短提示；deep 大段政策+候选解释；candidate_followup_hint | 否 | followup 全局一次；deep note 每次 local | 生效；建议压缩去重（P-10/P-18） |
| **R-CC** | closing_consistency LAST CHECK | `controller.py:248-338,5060-5140` | v3+deep+LC+accepted+overall!=Uncertain+turn<MAX+calls<MAX | 文本把未试可用工具说成 Uncertain 缺口→review entry substantive；feedback；next turn permission（normal call/rewrite 或 final rewrite） | **是**（LC 内） | 是；key `(closing_consistency,closing_gap,evidence_key,cited_tools)`；同 evidence 不重发 | 生效（A2 LC on）；保留语义但纳入统一校验（P-17/E-03） |
| **R-LC** | local_closing LAST CHECK | `controller.py:1298-1395,5145-5240` | v3+deep+LC+accepted+measured_local_sources+turn<=MAX（**无 calls<MAX**） | `_local_closing_gap`：measured_tool_reported_missing/tampered_without_local_region/tampered_without_strong_candidate；issue 独立 dedup；仅 strong 项 substantive+可用 local tools；其余 final rewrite | **是**（LC 内） | 是；每 issue key `(local_closing,issue,evidence_key,tools)` | 生效；9e37 漏检因用窄 regex（P-02）；应改状态校验并修 gate 不对称（P-03/P-06） |
| **R-FAST-REAL** | fixed fast Real review | `controller.py:5244-5280,3886-3925,7845-7914` | v3+fast+accepted+verdict Real+未 sent+turn<MAX+calls<MAX+仅整图低分且 local 未测 | 发固定复核提示；pending；next turn 只允许合法局部 call 或 verdict；非法响应回退 pre-review Real；每会话一次 | 否（独立，固定 fast） | `fast_real_review_sent` 一次 | 生效；历史 §14.72/14.74；保留但作为显式 fast strategy（E-03） |
| **R-CG** | closing_gap 结案补测 | `controller.py:209-227,5300-5365` | v3+accepted+(fast or LC)+(LC 为真则 True，否则 `not preclose_checks`)+turn<MAX+calls<MAX | Uncertain 文本引用未试 served 专家→notice/review entry（仅 deep）；deep+LC 时 entry substantive；key `(closing_gap,uncertain_tool_gap,evidence_key,untried_tools)` | 混合（fast 非 LC；deep 仅 LC 时进 LAST CHECK） | deep+LC yes；fast 仅 preclose 一次 | 生效；gate 复杂/不对称（P-06）；统一到验证计划 |
| **R-COV** | coverage_review（证据覆盖） | `utils/coverage.py:37-70,155-470,504-720`；`controller.py:5385-5455` | v3+deep+accepted+LC+turn<MAX（**无 calls<MAX**） | `coverage_issues(overall_schema=True)` actionable filtered dedup；coverage_check_sent；substantive 5 codes；normal/final note 合并权限；反馈 | **是**（LC 内） | 是；key `(coverage,code,evidence_key,(field,tools))`；同一 evidence 不重发 | 生效；含 wording codes (MUTUAL_STRONG/edit_process_claim) 与 substantive 混合；须统一校验/术语（P-08/P-17） |
| **R-CE** | candidate_exclusion/candidate_policy LAST CHECK | `controller.py:1636-1716,5455-5530` | v3+deep+accepted+LC+candidate_exclusion+local==Not tampered+turn<MAX+calls<MAX | `_candidate_policy_gap` 强/弱候选豁免条件；否则未解释 material local candidates；issue key candidate_ids；substantive True；feedback 含 CANDIDATE_EVIDENCE_POLICY_CN | **是**（LC 内） | 是；key `(candidate_exclusion,unexplained_candidates,evidence_key,candidate_ids)` | 生效；A2 LC on；保留语义，合并策略文本/空间结构（P-08/P-09/P-10） |
| **R-LBL** | final label consistency gate | `controller.py:1020-1120,5525-5670,6025-6120` | v3+deep+has local；local Tampered & overall!=Fake（独立 LC/dedup） | 优先合并 other review + certainty 成 `_final_validation_feedback`；turn<MAX→pending final feedback（协议 final 只重写/改标签）；边界→pending extra final-only；**不改标签** | 否（独立于 LAST CHECK） | 优先/每 verdict 重新判断；certainty 可并入一次 | 生效；§14.154/§14.169；保留（E-02），但清空 entries 与后续多层反馈需统一（P-06） |
| **R-PERM** | deep review permission | `controller.py:2704-2768,5650-5735` | deep 有 review_entries | 合并 entries；substantive+applicable callable+budget→normal protocol（call_one_untried_expert/rewrite_verdict）；否则 final（rewrite only）；写 review_action_permission_audit；反馈合并 | 承接 LC 检查 | 每轮一次合并 | 生效；保留机制，进入统一 ReviewPlan（P-17） |
| **R-CERT** | certainty 格式一致性 | `utils/certainty.py`；`controller.py:5755-5780,5950-6000` | v3+deep+accepted；Uncertain 必须 certainty null；Real/Fake High/Med/Low；不自动修复 | 未发送且 turn<MAX→一次 certainty_note 反馈/continue；最终记录 certainty_check pass/pass_after/failed/not_corrected；不发明 certainty | 否（独立） | `certainty_check_sent` 一次/会话 | 生效；§14.169；保留语义，可并入统一反馈（P-06/P-17） |
| **R-EV-CHECK** | EvidenceLedger + same-region + structured citation | `utils/evidence_ledger.py:1589-2095`；`controller.py:2091-2670,5780-5925` | v3 accepted 后（fast/deep；所有 adopted conclusion） | ledger findings 分 defect/candidate；same-region 文本核实（dual experts 同区声明）；structured region 引用/候选归属/bbox/evidence id/失败 id；defect→一次 `_request_conclusion` correction；recheck ledger/region；final_output=corrected 无条件（P-04）；evidence_check 记 pass/pass_after/failed | 否（LAST CHECK 外） | 一次 correction；candidate findings 只审计不纠正 | 生效；E-01 保留；但 stale-status/未测声明不在 ledger（P-02/P-03）；纠正失败回滚需修 |
| **R-FINAL** | 最终标签/ certainty / coverage / bbox flags / 组装 | `controller.py:5910-6360,7214-7236`；`utils/joint_verdict.py`；`utils/bbox_review.py` | 所有 accepted/forced | v3 最终 label 来自 adopted model（非法→Uncertain/no_parseable，不静默选）；certainty 校验；extract_overall；final coverage/actionable/last_check_unresolved；bbox review flags 只记录不改 bbox；report fallback/normalize/prefix；candidate_assessment；final_verdict | 否（终局审计） | 一次 | 生效；P-07（silent rewrite/fallback）、P-04；保留标签不改原则 |
| **R-FORCED** | 强制/预算结案 | `controller.py:5890-5915`（`_request_conclusion`）、`:6430-6520`（fallback hard audit） | 无合法 accepted/预算边界/冲突 | `_conclusion_note` + `_request_conclusion`；model_turn_count++/forced_conclusion_turns++；calls 不执行（adopted_from=closing_turn）；fallback 硬一致性审计；不改标签 | 否（除非后续 label conflict） | 每轮边界一次 | 生效；E-02/E-04 保留；补丁路径与正常路径校验不一致（P-03/P-06） |
| **R-EXTRA** | extra final-only 修正 | `controller.py:6520-6800` | v3+deep+has local+verdict_validation_failed+extra_turn_count==0 | protocol final 发一次 feedback；只接收合法 label/report 无 calls；采纳→更新 fields/report/coverage/certainty_check；失败记 failure_reason；不重跑普通 LAST CHECK/ledger/结构化引用 | 否（特殊预算后路径） | 1 次/会话（extra_turn_count） | 生效；§14.154；保留但纳入 FinalizationSnapshot 统一重验（P-20） |
| **R-NOPARSE** | no_parseable fallback/紧急 fallback | `controller.py:5925-5965,6420-6470,6880-6900` | 最后仍无合法 verdict | v3: Uncertain + verdict_status=no_parseable_conclusion；v1/v2: policy_label；report fallback；最终 labels 不伪造成 abstention | 否 | 一次 | 生效；与 Uncertain 分离是优点（E-02/E-04）；删硬编码自然叙述（P-07） |
| **R-REPORT-NORM** | measured tool status 报告纠偏 | `controller.py:1547-1561,6202-6214,6630-6645` | 最终 report 含“X 未测/未调用”等模式 | 正则替换为“X 已测量”；tool_status 前缀拼接；记录 tool_status_corrections 计数 | 否（终局） | 每 report 一次 | 生效；P-07：应从“静默改自然语言”改为结构化状态+模型自纠 |
| **R-SYN** | 独立 synthesis | `synthesis_report.py:802-1701`；`controller.py:6880-7008,7935-8145` | deep+has local capability；正常合法/非 no_parseable/validation 未 failed | prepare 冻结字段+证据事实+自然化调查文字；调用 client.generate_independent_report；不触碰 protected keys/evidence_chain；验证 frozen/evidence digest；失败返回空 synthesis+synthesis_check failed/skipped | 否（post-verdict） | 一次 | 生效；保留冻结/证据保全（E-05），但要消费统一状态与明确失败策略（P-20） |
| **R-AUDIT** | 事后 investigation/abstention/spatial audit | `controller.py:7031-7203`；`investigation_audit.py:514-1235`；`abstention_reasons.py`；`spatial_evidence_audit.py:397-897` | 每次 run 后（trace/result/counters） | 从 conversation/evidence replay InvestigationTracker；生成 investigation_state/targets/events/first_verdict_attempt/abstention_reasons/spatial_evidence_audit/evidence_audit；**不回流控制器** | 否 | 每次 run 一次 | 生效但只读；P-05/P-13：应与运行期共享 source，否则仅解释不可控制 |

### 3.1 隐藏控制点（客户端/解析器/工具适配/报告/异常处理）

- **客户端层**：`mllm/qwen_client.py:171-330` 的格式重试最多 2 次（`_max_retries` 默认2）在单次 controller turn 内隐式发生；耗尽返回 last `effective_output` 并置 `_last_attempt_valid=False`；每次 attempt 记录 `raw_output/effective_output/repaired_output/prompt_text/prompt_sha256/images_attached/input_stats/generation_stats/messages_len`。`mllm/vllm_client.py`、`mllm/qwen3_client.py` 继承同 generate/retry/report；`_build_messages` 透传 `build_messages`（P-01/P-11）。`mllm/mock_client.py`/`base.py` 用于测试，不代表线上。
- **解析器层**：`utils/parser.py` 的 `_scan_top_level` 把 `<planning>/<reasoning>/<verdict>` 内文本视为 opaque，避免把 JSON 内标签当动作；`extract_all_calls` 仅接受 `CALLABLE_TOOLS`/controller known_tools，bbox 可选（正则）；`repair_structural_output` 是插入闭合标签的修复，不改语义；`diagnose_format` 输出 valid/code/flags/truncated/repetition/missing_required_block/invalid_json；`validate_tag_structure` 对 protocol_mode 检查；`parse_planning_fields`（§14.181）按字段名兼容新/旧顺序；`parse_verdict` 只保证 JSON dict，不检查字段语义（语义检查散落 controller）。**隐藏控制**：parser 不认识的标签不会成为 call；normal 模式 legacy lenient 条件可放行缺 required block 的脚本 client；repair 可把看似截断的输出补成合法动作，需与 client attempt 记录对账。
- **工具适配/能力注册**：`experts/capability_registry.json` 定义 probe(whole)、trufor(local, artifacts anomaly/conf)、pim(local map-only, model_note)、npr/univfd(whole)、legacy freq/noise/jpeg；`experts/capabilities.py` 解析 call_id/capability/source/artifacts/model_note；`CURRENT_TOOL_TAGS=(probe,trufor,pim)`、`HISTORICAL_TOOL_TAGS=(probe,npr,univfd)`；`_known_parser_tools` 合并静态 CALLABLE_TOOLS + registry call ids + experts。**隐藏控制**：registry 的 model_note/artifact 配置决定 prompt 文本和投递图种类；旧 `TOOL_MEASURES` 仅对非 registry 或空 model_note 工具生效（P-11）；`CURRENT/HISTORICAL` 与 `TOOL_ORDER` 6 工具默认不一致。
- **证据/报告层**：`EvidenceTokenizer.model_visible()` 生成模型可见 slim pack（单 score/direction/threshold/reading/map coords/bbox/artifact layout）；`_compact_pim_region_check_for_model()` 压缩 PIM 复核（只保留 legacy independent_candidates 等）；`EvidenceRectifier.rectify()` 可改写 token `support/direction/interpretation_text/reasoning/phenomenon`（原值 *_raw）；`EvidenceConsistencyChecker.enforce()` 可把 `support` 降为 `Uncertain`；`_normalize_measured_tool_status()`/`_state_note()`/`synthesis_report._naturalize_text()` 改写或自然化文本；`joint_verdict.finalise_overall_truth()` 自动补 `output_schema/whole_image_generation_semantics`/把 overall 复制到 whole_image_generation（兼容字段）。这些不是“检查”，是非显式输出写入点，详见 §7。
- **异常/兜底层**：专家 `analyze()` 异常→failed token（不抛出）；`unavailable_tool_calls` 未调用不计入 failed；client `generate` 异常可能上抛至 runner（`run_vllm_14160.py` per-sample try/except，记录 failure 而非伪造 verdict）；synthesis 输入构建/推理异常被捕获后返回 `synthesis=""` + record failure；controller 结果解析 `Parser.parse_verdict` 失败走 no_parseable；`evidence_check` 纠正失败仍继续（P-04）；extra final-only 解析/格式失败保留原 verdict+失败原因；investigation audit 失败包 `schema: investigation_audit_error`（`controller.py:7084-7100` 附近），不应影响主结果。
- **日志/记录层**：logger 的 `conversations` 包含 logger 自存初始 user 和 `add_system_message` 插入的 System 消息；controller `conversation` 不含初始 user（P-01）；client `call_log` 逐 attempt 保存 prompt/raw/effective；trace final_verdict 与 record 顶层字段是分析脚本常用真值，但两者字段不完全一致（如 record 顶层取 final_verdict 扁平化，trace 保留完整 audit）；比较时应以 `model_calls.prompt_text`/`evidence_chain`/`final_verdict` 为准并校验一致性（P-14）。

---

## 4. 提示词来源、规则对比与上下文长度

### 4.1 提示词来源清单（当前源码实测长度）

> `mllm/message_builder.py` 通过 `build_forensic_prompt(allowed_tools, request_mode, capability_registry, fast_first_look, first_look)` 拼装；工具说明段由 `experts/capability_registry.json` + `_registry_tool_text()` 生成，`TOOL_MEASURES` 仅用于无 registry 记录/无 model_note 的旧工具。

| 常量/来源 | 行号 | 字符数 | 生效条件 | 内容要点/重复风险 |
|---|---:|---:|---|---|
| `PROMPT_HEAD` | 147 | 125 | 所有 | 强制精确格式，禁止自由文本 |
| `PROMPT_MID`（旧 Structure A/verdict 模板） | 148-196 | 3,258 | 所有（fast 原样；deep 用 replace 替换结构块/verdict/一致性句） | 旧整图字段模板 + 旧 fast 禁用标签说明；deep 替换依赖字符串精确匹配，脆弱（P-11） |
| `LEGACY_STRUCTURE_A_BLOCK` | 197-214 | 983 | fast 使用；deep 被 replace | 旧 fast 规划/结构；fast 无 deep 视觉顺序 |
| `DEEP_STRUCTURE_A_BLOCK` | 215-247 | 2,083 | deep | §14.181 Visual Observation→Suspected Anomalies→Suspected Region→Tool Target/Hypothesis；具体异常需 0-1000 bbox；可框完整物体；首轮仅原图；两位局部可首调 |
| `DEEP_ROLE_GUIDANCE` | 259-263 | 65 | deep | 双目标角色说明 |
| `JOINT_GUIDANCE` | 264-338 | 5,362 | deep + local tool served | 联合 verdict schema、suspicious_regions、certainty、whole/local 独立、同区/证据/报告要求；与后续 PIM/候选块大量重叠 |
| `JOINT_RULE_10` | 339-361 | 1,520 | deep + local served | 第 10 条：报告必须覆盖整体支持/限制、局部区域、各候选逐项评估、工具状态、未测工具说明；与 JOINT_GUIDANCE 重叠 |
| `FAST_GUIDANCE` | 365-405 | 2,651 | fast | 快速判断/单句报告/单工具足够/不要求 whole/local/certainty；与 FAST_ACTION_PROTOCOL/RULE 重叠 |
| `FAST_RULE` | 406-426 | 1,419 | fast | 快判规则补充 |
| `FAST_LOCAL_EVIDENCE_GUIDANCE` | 427-444 | 1,320 | fast | 局部证据/候选解释 |
| `FAST_LOCAL_EVIDENCE_RULE` | 445-453 | 593 | fast | 局部证据规则 |
| `FAST_ACTION_PROTOCOL` | 454-467 | 684 | fast | 单动作/协议措辞 |
| `FAST_ACTION_RULE` | 468-476 | 493 | fast | 动作规则 |
| `FIRST_LOOK`（= `FAST_FIRST_LOOK`） | 477-492 | 855 | `first_look=True`（fast/deep 都加）或 `fast_first_look=True`（fast） | 物理支撑/透视/边界/首轮区域观察；只是提示词，controller 无 phase/first-look 门控 |
| `DEEP_REPORT_GUIDANCE` / `DEEP_REPORT_RULE` | 493-505 | 496 / 275 | deep + local | 联判报告写作与规则 |
| `DEEP_PIM_GUIDANCE` / `DEEP_PIM_RULE` | 506-539 | 2,173 / 308 | deep + pim served + env `FORENSIC_DEEP_PIM_GUIDANCE!=0` | PIM 无图级分数/无独立可靠性；自有区域响应、同区与独立候选；≥.90 可独立支持 Tampered；同区可“相互印证”；与 TAIL_RULES/coverage/synthesis 冲突（P-08） |
| `DEEP_LOCAL_EXPLANATION_GUIDANCE` / `DEEP_LOCAL_EXPLANATION_RULE` | 540-574 | 1,631 / 697 | deep + local + env `FORENSIC_DEEP_LOCAL_REVIEW!=0` | 局部解释/采纳原则（强候选、原图结构反证、同区） |
| `DEEP_CANDIDATE_DECISION_GUIDANCE` / `DEEP_CANDIDATE_DECISION_RULE` | 575-654 | 7,241 / 3,350 | deep + local + env | 内嵌完整 `CANDIDATE_EVIDENCE_POLICY_EN`(4,886) + 候选逐项评估、阈值、采纳/排除示例；RULE 再重复同政策（P-10） |
| `CANDIDATE_EVIDENCE_POLICY_EN` / `_CN` | `candidate_policy.py` | 4,886 / 1,671 | EN 进入 deep system prompt；CN 进入 deep local/followup/candidate_exclusion 反馈 | 同套阈值/例外多次重复；EN/CN 个别措辞不完全等价 |
| `PROMPT_TAIL_BASE` | 655-734 | 4,710 | 所有 | token 字段解释（score/reading/artifact_layout/visual_artifacts/scope/raw_band） |
| `PROMPT_TAIL_RULES` | 735-740 | 8,801 | fast 原版；deep 被 `_deep_tail_rules()` 替换后半段 | 1-9 规则：先查工具/每工具一次/单动作/不捏造/Uncertain 非默认/只看可见/跨工具比较且禁中文“交叉验证、相互验证、共同支持、相互支持”/视觉伪影非原因/anomaly map 非编辑史/不实测压缩噪声/certainty 语义/whole-local 独立/overall 标签；deep 用 `DEEP_OVERALL_RULES` 替换从 whole-local 开始的后半段 |
| `DEEP_OVERALL_RULES` | 741-782 | 2,747 | deep | deep 的 overall/local 标签、whole/local 独立、不输出 whole_image_generation、报告一致性；与 mid/JOINT_GUIDANCE 重复 |
| `INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT` | 929-1004 | 1,865 | deep local synthesis | 仅解释不改判；证据口径；明确“不能互相证明，不要写成相互印证”；说明未调用/失败/无候选区别；禁止内部编号/坐标/工具标签；与 deep 同区“相互印证”指引冲突 |
| `_state_note`（动态） | `controller.py:8194-8455` | 约 2k-4k/次运行期 | 每次 evidence 后 | 工具状态/问题状态/尚可调用/失败说明；§14.181 deep dynamic local_note；含“可直接结案”与覆盖检查相反措辞 |
| `_deep_local_evidence_note` | `controller.py:7410-7843` | 约 3k-6k/次局部返回 | deep 每次 local 成功 | 候选阅读+几乎整段固定政策复述+other_local_clause；A2 84 条/144,922 字符 |
| `_fast_local_evidence_note` | `controller.py:7329-7408` | 约 1k/次局部返回 | fast 每次 local | 主要候选+空间关系+快判局部规则 |
| `_candidate_followup_hint` / `local_followup_hint` | `controller.py:1502-1544,4750-4815` | 视候选 | 新/更新候选或仍有未测局部 | CN policy + followup 候选；全局一次 local_followup_hint；各次 candidate_followup 每次可能 |
| `coverage_note` / `coverage_final_note` | `utils/coverage.py:504-720` | 视 issue | deep LAST CHECK / final rewrite | 覆盖问题模板；与 state note/TAIL_RULES 有重复 |
| `_final_validation_feedback` | `controller.py:1037-1082` | 固定模板 | label conflict / extra final | 四点式修正+合并 other_feedback；不提供标签 |
| `_conclusion_note` / `_final_output_contract` | `controller.py:8471-8513,8534-8539` | 固定模板 | forced/extra final | 强制结案说明/最终输出契约 |

**当前系统提示总长/哈希（工具 probe/trufor/pim，first_look 默认 False）**：

| 条件 | 字符数 | sha256 前16 | 主要关键词计数（子串） |
|---|---:|---|---|
| fast | 27,754 | `7d4bfa117fab7a84` | Uncertain 36；same-region 7；watermark 2；PIM has no reliability 1 |
| fast + first_look | 28,609 | `0862b76472bb9bd0` | 同上（+FIRST_LOOK） |
| deep | 45,669 | `ba276e6075883936` | Uncertain 39；strong_candidate 5；same-region 20；watermark 14；PIM has no reliability 3 |
| deep + first_look | 46,524 | `d9e99a496390811e` | 同上（+FIRST_LOOK） |

### 4.2 既有轨迹中的提示/上下文负担（A0/A1/A2 60 图）

| 指标 | A0 | A1 | A2（§14.181） | 说明 |
|---|---:|---:|---:|---|
| 平均 model calls / 会话 | 4.88 | 4.92 | 4.73 | A2 trace `model_calls` 实际生成调用（含 controller turn + 内部重试计数口径按既有分析） |
| 平均每次 prompt 字符 | 55,608 | 61,551 | 58,742.7 | A2 最大 91,074；A1 含长 user request（§14.180） |
| 平均每次附图数 | — | — | 2.55 | 仅计算实际 `images_attached` |
| 平均输入 token / 生成 token | 77,155 / — | 85,259 / — | 79,359 / 1,600.2 | 输出输出 token 为既有分析字段汇总 |
| user 消息类型（A2 60 共计数/字符） |  |  |  |  |
| initial_user_task | — | 77,700 / 1,295/样本（§14.180 长请求） | 60 / 2,100 | A2 来自 logger/默认短句；真实 prompt 首轮见 P-01 |
| evidence_json | 123 / 998,861 | — | 138 / 1,207,836 | 每条证据完整 JSON 文本 |
| state_note | 123 / 111,690 | — | 138 / 119,753 | 每次重算的状态块 |
| last_check_feedback | 96 / 91,719 | — | 76 / 76,796 | A2 反馈更集中 |
| local_followup_hint | 60 / 8,760 | — | 60 / 8,760 | 每会话一次 |
| deep_local_note | 67 / 115,232 | — | 84 / 144,922 | 每次局部返回大段政策 |
| certainty_feedback | 4 / — | — | 6 / 2,094 | 一次格式纠正 |
| other_system | — | — | 2 / 631 | 其他系统注入 |

> 结论：A2 比 A0 调用略少，但**局部返回后的提示总量与每条证据文本仍很大**；重复政策块占局部 note 大部分，且与 system prompt 的候选/同区政策重复。压缩必须保留 §14.114/§14.115 证明有必要的语义（分数不是校准概率、Uncertain≠未测/阴性、whole/local 独立、PIM 无可靠性图、强候选门槛、同区/独立候选区别、原图反证要求），不能简单删成一句。

### 4.3 提示词规则冲突/歧义对比

| 冲突/歧义编号 | 规则 A（主张） | 规则 B/校验（相反或易误读） | 位置 | 案例/后果 | 建议统一口径 |
|---|---|---|---|---|---|
| **PC-01 相互印证** | deep 局部 PIM/候选政策：“TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证” | `PROMPT_TAIL_RULES` 规则7 禁止“交叉验证/相互验证/共同支持/相互支持”；`coverage.MUTUAL_STRONG` 匹配“相互印证/互相印证/交叉验证/共同支持/相互支持/同时高分/均高/corroborat/high agreement”；synthesis prompt 明说“不能互相证明，不要写成相互印证” | `message_builder.py:735-780,506-650`；`coverage.py:37-43,264-280,440-452`；`message_builder.py:929-1004` | 模型只要如实写“同区相互印证”就可能被 coverage 标 `cross_task_mutual_validation`；反之被禁后放弃同区证据表述。历史 9e37/deep local note 与报告口径不一致。 | 区分 **同能力两位局部专家（TruFor/PIM）空间同区支持** 与 **跨任务（whole-image vs local）互证**：前者允许“同区支持/响应重合”，后者禁止“互证”；统一术语表与 checker，禁止在自然语言中混用“印证/互证/验证”。 |
| **PC-02 直接结案 vs 必须补测** | `_state_note` deep：“若决定直接结案，应说明为什么现有可用工具无法实质改善判断……” | `PROMPT_TAIL_RULES` 规则5：“Uncertain is not a default when a tool is still available… Do not write I did not call X…”；`coverage_issues` `local_uncertain_without_trufor` 将“仅 PROBE 后 local=Uncertain 且局部工具可调用”标 defect 并 LAST CHECK 退回；`coverage_note` 要求“请先输出一个局部 <call_x> 再结案” | `controller.py:8273-8425`；`message_builder.py:735-780`；`coverage.py:253-263,429-439,558-575` | 模型在 state note 获得“可带理由结案”许可，但随后被覆盖检查视为未调查；9e37 第2轮即 coverage 退回补 TruFor；0808/PIM 阴性后弃权争议。 | 明确“直接结案”的门槛：若 local 未测且工具可调用、预算足 → 不是可自由结案的充分理由，只允许说明为何该工具不适用/不会改变结论，否则应补测；把“直接结案提示”从 state note 删除或加前置条件。 |
| **PC-03 单专家 vs 双专家** | 多处允许单专家结案：“一位专家足以支持局部 Tampered”“不要求双专家确认”“不确定时由你决定补测”；single-tool conclusion allowed if explain | `DEEP_LOCAL_EVIDENCE_NOTE`/`_state_note` 多次“另一位局部专家可能改变局部结论，由你决定是否补测”；`closing_consistency` 检查文本把未试可用工具说成缺口；`coverage_review` 要求至少一位有局部测量即可（但仍会被 LAST CHECK 退回至有一次局部测量）；模型常把“另一位可用”解释为必须调用（历史 PIM 23图/0808 等）或反之弃权 | `message_builder.py:540-654,735-780`；`controller.py:7410-7843,248-338,8194-8455`；`coverage.py` | 2026-12-23 PIM 23图：PIM 返回后使用正确7/部分4/错误/不足12；80/90 系列存在冗余调用与过早弃权；9e37 首裁后 coverage 退回。 | 写清“充分性由当前证据决定；另一位专家不是默认必须项；只有当你的证词/Uncertain 理由明确依赖该未测问题时才触发 closing_consistency/local deficiency”；删除重复“另一位专家”施压句。 |
| **PC-04 强证据独立支持 vs 可见痕迹/具体内容** | `DEEP_CANDIDATE_DECISION_GUIDANCE`/`DEEP_LOCAL_EVIDENCE_NOTE`：强 TruFor/PIM 可支持 Tampered；具体内容区充分专家证据时即使肉眼无明显痕迹也可 Tampered；水印/logo/已有结构可解释则排除 | `JOINT_GUIDANCE`/其他段落要求“具体内容变化的支持”“可见伪影/纹理描述”“未找到自然解释不能升级弱证据”；`PROMPT_TAIL_BASE` 规则6 要求分开写原图可见/异常/可靠性；`DEEP_OVERALL_RULES` 要求“具体视觉或测量反例”才能 Uncertain | `message_builder.py:264-361,506-654,655-782`；`controller.py:7410-7843` | 44747 强 TruFor .903/.814 被“画面自然、无可见编辑过程”否决改 Not tampered；55762 同区证据未采纳；3aac/0824 用视觉疑点过度采纳中低可靠。 | 明确“可见痕迹不是局部 Tampered 必要条件；但排除强候选必须有具体同区结构（水印/既有边界/纹理等），不能用笼统自然感/生成纹理”；把这条作为候选级 policy 与覆盖检查一致；避免在别处重复相反句。 |
| **PC-05 PIM 无可靠性 vs 强响应独立支持** | PIM 无图级分数、无独立可靠性图；PIM 强响应 ≥.90 可独立支持 Tampered；不得以“无图级分数”跳过、不得以请求区阴性否定 TruFor 独立证据 | 模型仍把 PIM negative 当反证（21781/bb29）、把 PIM 高响应当可靠证据（Seedream dfe .955 局部 FP）、把请求区低响应与独立候选混淆；compact view 只显示 legacy independent_candidates/缺少 relation | `message_builder.py:506-650`；`controller.py:417-1017,7410-7843`；`evidence_tokenizer.py:110-169`；`coverage.py` | PIM 23 图新增：有效阳性2、有效阴性4、空间复核3、冗余5、干扰误导8、合理保留1；决策脱节。 | 统一 PIM 语义表：无可靠性图≠无证据；强响应需结合区域内容；阴性仅降同区支持、不等同否定 TruFor/PIM 独立响应；投递必须显式给 relation 类型+请求区/独立候选/actual high response。 |
| **PC-06 Unmeasured vs 阴性 vs Uncertain** | 多处强调“failed/missing 不是阴性证据”“Uncertain 不是默认”；state note 将“尚未测量”与“局部 Uncertain”并置；coverage 把 local Uncertain 且未测当 defect | 模型经常把“未测/失败”说成“未发现编辑/Not tampered”或“证据不足 Uncertain”；9e37 reasoning 旧“未测量”与已测冲突；abstention 审计无法区分早期未测 vs 最终已测 | `state_machine/investigation_state.py` 状态定义；`controller.py:8194-8455`；`coverage.py:241-263,415-439`；`abstention_reasons.py` | 报告/裁决/审计对同一词映射不同事实；Unmeasured/Measured/Unavailable 仅在 audit tracker，最终 Uncertain 完全独立。 | 定义独立枚举并映射：测量状态 {Unmeasured, Measured, Unavailable/Failed}；结论 {Real,Fake,Uncertain,NoParseable}；文本必须引用状态名/evidence id；Uncertain 必须带具体缺失/限制；禁止把 Unmeasured 写成 Not tampered/negative。 |
| **PC-07 fast/deep 共享串扰** | 共用 `build_forensic_prompt`、`FIRST_LOOK`、`_state_note`、fast/deep local notes、`build_messages` 默认任务 | fast 首轮实际收到 deep 默认任务（P-01）；`_state_note` fast local_note 提“局部未测只影响局部分项；快判只回答总体”，但 fast 无 local 字段；fast system 含大量 deep 才用的概念/工具说明静态共享常量；`first_look` 同时加在 fast/deep，语义不同 | `message_builder.py:792-927,477-492`；`controller.py:8194-8455`；`main.py:101-110` | fast trace 首轮任务错；fast 输出/状态提示不必要复杂；模式 A/B 难隔离。 | PromptBuilder 按 mode 生成独立 system/initial task；公共规则抽公共函数但不隐式共享可变模板；fast state note 只暴露 fast 字段。 |
| **PC-08 工具/字段命名与可识别性** | 工具说明来自 registry，字段名 evidence_id/expert/capability/score/reading；parser 识别 `call_<id>`/别名；controller 提供 `tool_status`/`state_note` | 旧常量 `TOOL_ACTIONS`/config.SYSTEM_PROMPT/FORENSIC_SYSTEM_PROMPT 仍存在但未用于真实会话；`TOOL_ORDER` 6 工具默认 vs `CURRENT_TOOL_TAGS`；`_compact_pim_region_check_for_model` legacy 字段 vs token 级 `spatial_evidence` | `message_builder.py:52-70,821-923`；`config.py:174`；`controller.py:417-725`（`_pim_region_check`）；`evidence_tokenizer.py:110-169` | 维护者/旧脚本可能误用旧 prompt；模型可能引用 legacy `same_region_support` 而忽略实际 relation。 | 清理旧常量/强制显式 prompt；结构化交付统一字段（见 P-09/C-04）；prompt 中列出实际 served 工具与字段 schema，不用自然语言重复实现 schema。 |
| **PC-09 阈值/政策位置** | 政策阈值（TruFor mean≥.75/rel≥.60、PIM≥.90、policy strong mean≥.5 rel≥.7 等）同时写在 system prompt EN、CN 反馈、local note、candidate_policy、controller judge 常量 | 模型看到多份阈值，controller check 用代码常量；文本修改与代码不一致风险；`strong_candidate` vs label confusion 靠重复提醒 | `candidate_policy.py`；`controller.py:1298-1395,1636-1716`；`message_builder.py:575-654,741-7843` | 模型自行“记阈值”易漂移；误判强/弱案例（026_bird、44747）。 | 阈值唯一在 `candidate_policy.py` + 结构化 token 字段（strong_candidate/strength_basis）；prompt 只解释字段阅读，不复制数值或仅显示 policy_version；checks 引用同一 policy 对象。 |
| **PC-10 上下文长度/重复** | 冗余规则块/状态/证据 JSON/局部 note 叠加 | deep system 45.7k 字符；每次局部返回 +3-6k；A2 总输入 token 79k/会话；重复关键词 see §4.1 | 见 §4.2 | 关键规则被埋没、注意力分散、成本高；历史 §14.114/115 又证明过度简化会伤检测。 | 压缩重复不改语义：system 保留规则与字段，证据给紧凑 projection/按需字段；状态 note 简短；政策移出每次 note；评测约束（如保留必要语义断言+单因素 A/B）。 |

### 4.4 必须保留的语义必要性（整理红线）

来自历史 §14.114/§14.115 与当前代码/案例，以下语义不能因压缩而删除或弱化：
1. **分数含义**：每 token 一个 score；direction 与 direction_for_this_value 区别；raw score 非校准概率；不同工具不可平均/排序；PROBE 低分不排除局部编辑，高分支持总体 Fake 不等同整图生成；
2. **两目标独立**：whole-image 与 local 独立；local Not applicable 非法；local Tampered ⇒ overall Fake；whole AI-generated ⇒ overall Fake；不能仅因 local 未测/阴性把 overall 降 Uncertain 或把 local 改 Not tampered；
3. **Uncertain 语义**：Uncertain 必须说明缺什么/为何无法继续；未测/失败不是阴性；Not tampered 不是证明不存在；低分有效且无高响应可支持 Not tampered；
4. **局部候选/阈值**：strong candidate 只是证据强度标记不是标签；强 TruFor/PIM 可独立支持 Tampered（允许无可见修改痕迹）；排除需具体同区结构（水印/边界/纹理/已有物体），不能用泛泛“自然/生成纹理”；弱候选不能靠“找不到自然解释”升级；
5. **PIM 语义**：无图级分数/无独立可靠性图；热图区域响应需结合内容；请求区阴性只缺少同区支持、不能否定 TruFor 独立证据；PIM ≥.90 独立支持；同区/containment/partial/disjoint 必须区分；
6. **工具状态**：measured/failed/not-called 区分；已测工具不得写成未调用；未调用工具在可调用且影响结论时应说明为何不测/不会改变；failed 是缺失不是阴性；
7. **视觉观察**：调用前只描述可见内容；不能看到 SRM/DCT/传感器噪声；anomaly map 是响应不是编辑史；不臆造编辑方式；视觉/位置/专家归属以结构事实为准；
8. **安全/格式**：单动作、JSON verdict 字段 schema、不捏造 evidence_id/数值/阈值、报告一致性、suspicious_regions 合法 bbox/scope 规则。

---

## 5. 调查状态与证据数据流

### 5.1 数据层：原始事实、派生状态与消费者

```text
[Raw tool execution] (controller.run ~4040-4670)
  ├─ expert.analyze(image_path) → result(raw score/metrics/maps/artifacts/failure)
  ├─ evidence_chain token (controller.py:4183 failure token / 4662 success token)
  │    fields: evidence_id, source, call_id, capability, measurement, status(measured/failed),
  │            raw_metric/strength/support/direction, calibrated_likelihood?, threshold?,
  │            scope, region?, model_visible? / candidate_regions[], candidate_spatial_relations[],
  │            pim_region_check?, visual_artifacts[], artifact_display_map?, model_image_layout?,
  │            failure_kind/reason (failed), ...
  ├─ measured_sources: Dict[source→evidence_id]  (success only; line 4299)
  ├─ failed_sources: set[source]                 (failure; line 4180)
  ├─ seen_evidence_ids: set (duplicate evidence suppression; line 4297)
  ├─ candidate_history / latest candidates (candidate_regions.py; controller 4580-4720)
  ├─ experts/served (dict order) + capability registry (static)
  └─ conversation: List[{from:gpt/user, value, image_paths?}] + logger._conversations (separate)
       └─ client model_calls[i]: prompt_text, images_attached, input_stats, generation_stats,
                                raw_output/effective_output/repaired_output, attempts...

[Derived views — currently computed independently]
  ├─ _state_note(evidence_chain, served, measured_sources) → recomputes failed_sources/remaining/line statuses
  ├─ _tool_status(evidence_chain, measured_sources, failed_sources) → measured/failed/not_called + text
  ├─ EvidenceLedger.from_session(evidence_chain, skipped_sources, served, system_texts, tool_names, strict_local_aliases)
  │    → value/threshold/direction/field/citation findings; summary
  ├─ coverage_issues(candidate, text, evidence_chain, served, registry)
  ├─ certainty_issues(model_candidate, label)
  ├─ candidate/spatial structures (token.candidate_regions / spatial_relations; _pim_region_check)
  ├─ final_verdict tool_status/report/coverage_check/evidence_check/verdict_validation/...
  ├─ synthesis prepare_independent_synthesis(final_verdict, final_output, evidence_chain, served,
  │      measured_sources, failed_sources, halting_reason)
  └─ post-hoc InvestigationTracker/abstention_reasons/spatial_evidence_audit
        built by investigation_audit from conversation/evidence_chain/model_calls/final_verdict
```

### 5.2 原始事实与派生状态的边界

| 数据 | 性质 | 写入点 | 读取消费者 | 一致性问题 |
|---|---|---|---|---|
| `evidence_chain` token 的 `status=measured/failed`、`raw_metric/strength/support/direction`、`evidence_id`、artifact 路径、候选/spatial 字段 | **原始事实载体**（虽经 tokenizer/rectifier 格式化） | `controller.py:4160-4670`；`evidence_tokenizer.py:255-760`；`rectifier/consistency` 可改派生文本/support | 所有下游（state note、tool_status、ledger、coverage、synthesis、audit） | rectifier/consistency 会原地改 token 文本/support（原文 *_raw 保留）；token 中 model_visible 可能只是投递副本，与 raw token 字段存在差异；失败 token 无 raw_metric |
| `measured_sources` / `failed_sources` / `seen_evidence_ids` | **派生运行状态**（可重建） | 成功/失败/去重处（`4297-4300`、`4180` 等） | 工具跳过/执行、`_state_note`、`_tool_status`、LAST CHECK gate、review permission、synthesis/audit 参数 | 与 evidence_chain 可能漂移：`_state_note` 自己重算 failed/remaining；`failed_sources` 在异常/dedup/失败路径的更新需与 token 保持同步；`measured_sources` 不含失败；工具改名/registry overlay 时 source 与 call_id 映射需一致 |
| candidates / `candidate_history` / spatial relations / `_pim_region_check` | **派生几何/证据结构** | `candidate_regions.py:349-570`；`controller.py:417-725,4580-4720` | prompt local note、state note、coverage/candidate_exclusion、evidence ledger 同区检查、synthesis、spatial audit | 候选合并/stable ID/空间关系在 controller helper、candidate_regions、spatial_relations、synthesis、spatial_audit 多处复算；legacy `same_region_support` 与 actual-mask relation 并存（P-09） |
| `tool_status`（最终） | **派生状态快照** | `controller.py:8147-8191`（终局） | final_verdict/report/trace/audit | 只在终局计算，不在运行期作为唯一来源；`_state_note` 与它算法相近但不同 |
| `EvidenceLedger` / `coverage_issues` | **派生规则/事实检查** | `utils/evidence_ledger.py:1107-2095`；`coverage.py:309-720` | controller 检查、feedback、final audit | 两者各自从 evidence_chain 重算 measured/failed/served，且不读取 `_state_note`/tracker；ledger 不检查“已测写成未测”；coverage 的 `MUTUAL_STRONG` 与提示词冲突 |
| `InvestigationTracker` 快照 | **派生审计状态（当前仅事后）** | `investigation_audit.py:552-1020`（回放）；`investigation_state.py:189-1060` API | trace/result/counters/审计报告；不参与运行时分支 | 运行期从未实例化/更新；状态为 Unmeasured/Measured/Unavailable 仅审计语义，与最终 Uncertain/Not tampered/失败不直接映射；`prompt_state_block` 从未被 controller 调用（测试注释明示 interface retained, not called by main） |
| `abstention_reasons` / `first_verdict_attempt` / `investigation_targets` / `investigation_events` | **事后解释审计** | `investigation_audit.py:117-306,514-1235`；`abstention_reasons.py:433-780` | 报告/分析；不回流 | 基于最终状态+文本 regex 推断原因；早期未测/已测轨迹可能被最终状态覆盖；分类含 `other`/`ambiguous_response` fallback，非权威运行时事实 |
| `candidate_adoption_audit` / `spatial_evidence_audit` / `evidence_audit` | **事后审计** | `controller.py:2974-3330`；`spatial_evidence_audit.py:397-896`；`investigation_audit.py:117-306` | trace/result/报告 | 只读；依赖 controller private helpers/重复几何逻辑；不反馈给模型 |

### 5.3 关键问题逐项回答

1. **`InvestigationTracker` 到底控制什么？**  
   **不控制任何运行时决策。** 全仓搜索没有 controller 的 `InvestigationTracker(...)` 调用；仅测试与 `investigation_audit.py` 的事后 `build_session_investigation_audit` replay 使用。`prompt_state_block()`/`prompt_state_lines()` 接口保留但运行期未调用。运行期真正控制分支的是 `evidence_chain`、`measured_sources`、`failed_sources`、candidate/spatial、`model_turn_count`、`expert_call_count`、`review_permission_pending`、`verdict_validation_pending` 等局部状态。故 tracker 的 Unmeasured/Measured/Unavailable 只是**审计描述**，不是运行时状态机；最终模型输出 `Uncertain` 是标签，与 tracker 状态无共享类型/校验。P-05 的核心问题即“有状态机但没接入控制流”。

2. **`evidence_chain` / `measured_sources` / `failed_sources` / served / remaining 如何区分？**  
   - `evidence_chain`：每次实际成功/失败尝试的 token 历史（含 derived 展示、候选、artifact、失败原因）；可多个 token 但策略上每专家至多一次成功；失败 token `status=failed`，成功 `measured`（默认缺省也视作 measured）。  
   - `measured_sources`：`source_name → evidence_id`，只在成功纳入 measured 后写入；由它决定“已测/可跳过重复/LAST CHECK measured_local”。  
   - `failed_sources`：执行失败的 source 集合；失败后该 source 从可调用集合移除（不能重复调用）；`_state_note`/`_tool_status` 又会从 evidence_chain 重算 failed（排除已 measured）。  
   - served：`self._experts` 的键（实际传入专家 + registry binding）；remaining/callable：served 中既非 measured 也非 failed；但重复请求/预算不足/协议 permission 可能再限制。`skipped_duplicate_calls` 是“已 measured 仍请求”的重复计数；`unavailable_tool_calls` 是请求未服务/未知工具；两者都不等于失败。  
   - **源不一致风险**：`failed_sources`、token status、`_state_note` 自算、`_tool_status` 重算、ledger/synthesis 重算之间未做一次统一 reconcile（tracker 的 `reconcile()` 只在 audit 里跑）。

3. **是否 prompts / checks / report / synthesis 共享同一事实源？**  
   **没有单一源。** prompts 的 state note 读 evidence_chain+measured_sources（现场重算）；report 前缀/工具状态读 `_tool_status(evidence_chain, measured_sources, failed_sources)`；evidence_check 读 `EvidenceLedger.from_session(evidence_chain...)`；coverage 读 `evidence_chain`+`model_candidate/raw_output`；synthesis 读 `final_verdict`+`evidence_chain`+`measured/failed`；audit 读 conversation/model_calls/evidence_chain 回放 tracker。字段有部分同源（都最终来自 token），但**派生规则/时刻/输入集合不同**，尤其 `conclusion`/correction/extra-final/synthesis 后 `final_verdict` 与原始 evidence/模型输出可能多版本。TTS/SFT 若用 `final_verdict.report` 会读到控制器改写的报告（P-07）。

4. **Unmeasured / Measured / Unavailable 与最终 Uncertain 的关系？**  
   - Tracker 定义（`investigation_state.py:10-20`）：`Unmeasured`=尚无有效测量且仍有适用可调用工具/预算；`Measured`=至少一个有效测量；`Unavailable`=无有效测量且无可用工具可补（工具不服务/失败/预算耗尽等）。仅审计。  
   - 运行期/最终标签：`Uncertain` 是模型给出的 overall/local label；`no_parseable_conclusion` 是解析失败（`verdict_status`）；`Not tampered` 是模型 local 标签；`failed` 是 token 状态；`not_called` 是 `_tool_status` 集合。它们不是同一枚举，也没有运行期映射表；因此 `Unmeasured` 的审计含义可能与模型说的“局部未测量/证据不足/Uncertain”不一致，报告可能把“未测（Unmeasured）”写成“不确定（Uncertain）”、把“failed”写成“阴性”，或反之。  
   - 代码 / 提示中“Unmeasured”“未测量”“Uncertain”混用：`_state_note` 写“尚未测量/未取得有效局部测量时局部分项只能保持 Uncertain”，coverage 把 local Uncertain+unmeasured 当 defect；模型文本仍可 stale 声称未测（9e37），因为 checker 不读 tracked state。  
   - 最终报告中的 `Uncertain` 应由模型按证据给出，且必须区分“缺测量（未测/失败/不可用）”与“已测但不足/冲突”；当前无统一字段强制此映射，只能靠 prompt/SFT。

5. **failure / success-no-signal / not-called / unavailable 的实际表示与混淆点？**

| 概念 | 运行期事实表示 | 模型可见/提示 | 最终记录 | 混淆/漏洞 |
|---|---|---|---|---|
| 成功有信号 | 成功 token（status=measured），score/support/direction、candidates/artifacts 可用 | JSON slim pack + artifacts + state_note + deep local note | evidence_chain token；measured_sources；tool_status.measured | rectifier/consistency 可能把 support 降 Uncertain；模型可能高估/低估 |
| 成功无信号（no-signal negative） | 成功 token，低分/无高响应/空候选；仍有 raw_metric（PIM 无图级 score 则 score null，但 map-only） | reading/direction/threshold；local note 给候选/无候选；coverage 区分 local score below threshold 支持 Not tampered | measured_sources 有；state_note 已测量；tool_status.measured | 与 failure/未测/Uncertain 易混；PIM 无图级 score 但实际有 map 证据；模型可能说“PIM 阴性=没有证据” |
| 执行失败 failure | failed token（`status=failed`, `failure_kind/reason`, 无 raw score）；`failed_sources.add`；failed_tool_calls；`_tool_status.failed` | notice“执行失败，这是缺失的测量，不能当阴性证据”；state_note failed line | failed_sources；evidence_chain failed token；`tool_status.failed`；`last_check_unresolved`/audit failure | `_state_note` 从 chain 重算 failed；模型可能把失败写成未测或阴性/不确定；synthesis 需区分 failed/not called |
| 未调用/可调用但未测 not-called | served 中不在 measured_sources/failed_sources；`unavailable_tool_calls` 只是请求未服务；`skipped_duplicate_calls` 是重复跳过（已测） | state_note“尚可调用（尚未尝试）”；local hints 提示另一位可选；coverage 可标 defect | tool_status.not_called；`coverage_check`；abstention audit；not called reason 由 survey/audit | 与 Unmeasured tracker 对应但运行期只用计算式；模型可能写“未调用 X”作 Uncertain 理由，触发 closing_gap/consistency；重复请求“已测”被跳过的工具不是 not-called |
| 不可用/未提供 unavailable | 不在 `self._experts`（未服务/旧工具）；请求→`unavailable_tool_calls`+notice；registry/专家不可用时 build 阶段拒绝加载而非运行时静默缩减 | prompt 只列 served actions（subset note）；请求未知标签不被 parser 当 call | unavailable_tool_calls；trace；不是 failed/measured | 与 failed 混淆（不可用≠执行失败）；fast/deep 工具集合默认差异；`UNAVAILABLE` 仅 tracker audit 状态 |

6. **`abstention_reasons` 与最终 `Uncertain` 的关系**  
   `abstention_reasons.py` 是只读解释器：`classify_dimension/classify_abstention_reasons` 依据 tracker 最终状态、evidence_audit、文本 regex、budget/format 信号分类（`unmeasured/measurement_failure/tool_unavailable/low_reliability/conflicting_evidence/ambiguous_response/insufficient_coverage/budget_exhausted/format_failure/other`，再归上 `model_active_abstention/system_failure` 等）；**不决定判决**。风险：用最终 tracker 状态回推某轮早期 uncertain 原因会失真；正则分类常有 `other/ambiguous_response` fallback；不能拿它当运行时“为什么 Uncertain”的权威事实，只能作审计线索。

7. **证据注入路径**  
   成功 token 先由 `EvidenceTokenizer.tokenize` 生成完整 token；`model_visible(..., request_mode)` 生成模型友好 slim pack（`score` 等），artifact 显示路径/布局单独保存。注入由 `evidence_injection` 控制：`text+image`（默认）给 JSON 文本 + artifact images（每 user 轮最多4张）；`text` 仅文本；`image` 仅 artifact 图+中性提示；`none` 不展示但工具仍执行/记录。即使 `none`，`_state_note`/local hints 也可能仍注入（由代码条件判断；注意检查 `evidence_injection in ("text+image","text")` 的 deep note 条件，但 state note 通常仍会注入——设计上“none”仍保留状态提示，研究审计时须确认）。`candidate_followup_hint`/`local_followup_hint`/`_deep_local_evidence_note` 是额外系统消息，与 evidence JSON 叠加；这是上下文膨胀的主要来源之一。

---

## 6. LAST CHECK 内部与外部检查清单

### 6.1 LAST CHECK 的定义

当前代码没有单一 `last_check()` 函数；它是 `controller.run()` 内一段由 `HALTING_POLICY=="v3"`、`accepted`（v3 合法 label + 非空 report）、模式/开关与预算条件共同门控的 verdict-check 区域（约 `controller.py:5050-5760`），再加 `review_permission_pending` 的下一轮权限。语义上：

- **LAST CHECK 内部** = 仅在 `self._last_check=True` 且 `request_mode=="deep"` 下执行的证据充分性/覆盖/候选/结案一致性复核（`closing_consistency`、`local_closing`、`coverage_review`、`candidate_exclusion`；`closing_gap` 在 LC 下也进入 LAST CHECK，在 fast/LC关闭时是独立 preclose 检查）。
- **固定 fast Real review** 独立于 `last_check`（`fast_real_guard` 已不控制，fast 总是运行），语义上是 fast 模式策略而非 LAST CHECK。  
- **非 LAST CHECK** = 协议/格式/结构检查、最终标签一致性、certainty、EvidenceLedger+引用、最终 coverage/审计、报告规范化、强制/extra final-only、synthesis/audit。它们在同一个大循环里穿插，但**不受 `last_check` 开关控制**（至少不是全部受控）。

### 6.2 LAST CHECK 内部检查

| 检查 | 位置 | 门控（缺一不可，除注明） | 触发条件 | 反馈/处置 | 去重与次数 | 合理保留/整理 |
|---|---|---|---|---|---|---|
| **closing_consistency** | `controller.py:248-338,5060-5140` | v3 + accepted + `last_check` + deep + overall != Uncertain + `model_turn_count<MAX_MODEL_TURNS` + `expert_call_count<MAX_EXPERT_CALLS` | 文本把某个未试但可用工具说成 Uncertain 分项的缺口/可改变分项的证据 | 生成 review entry（substantive=True）/note 与 final_note；进入权限决策（可 return 调用或 final rewrite） | `last_check_seen_issues` key `(closing_consistency, closing_gap, evidence_key, cited_tools)`；同 evidence key 内同 cited_tools 一次 | 保留语义（结案文本与工具状态一致），并入统一校验；需与 PC-02/03 一致化 |
| **local_closing** | `controller.py:1298-1395,5145-5240` | v3 + accepted + `last_check` + deep + `measured_local_sources` + `model_turn_count <= MAX_MODEL_TURNS`（**不查 expert_call_count**） | `_local_closing_gap` 返回任一：①已测局部工具被说未调用/未测量（alias-specific 或 `_LOCAL_MISSING_GENERIC`）；②local Tampered 无局部 bbox/local evidence_id（非全图且非 global_range）；③local Tampered 且 cited candidates 无 strong | 组合 sentence feedback（含”不得保留局部编辑未测量“等）；仅 strong 项 substantive+可用 local tools，其余 final rewrite；review entry note | 每 issue 独立 key `(local_closing, issue, evidence_key, tuple(tools))`；所有 keys 写入 seen；同 evidence 下同 issue 不重发 | **核心缺陷 P-02**：应检查状态事实而非窄 regex；gate `<=` 与其余 `<` 不一致（P-06）；保留“Tampered 需局部定位/强候选或反证解释”语义（E-03） |
| **coverage_review** | `utils/coverage.py:309-470,504-720`；`controller.py:5385-5455` | v3 + accepted + deep + `last_check` + `new_coverage` + `model_turn_count<MAX_MODEL_TURNS`（**不查 expert_call_count**） | `coverage_issues(overall_schema=True)` 产生 actionable 且未被 `last_check_seen_issues` 过滤 | coverage_note/final_note（改标题为 LAST CHECK…）；substantive 代码才给工具权限；coverage_check_sent=True；feedback 合并；review entry | key `(coverage, code, evidence_key, (field, tuple(tools)))`；`coverage_check_sent` 标志只在最终审计用 | 保留覆盖检查（5 个 substantive），但当前把 wording（MUTUAL_STRONG/edit_process_claim）与事实/覆盖混在一个 actionable 集合（P-08/P-17）；应拆客观/主观/措辞 |
| **candidate_exclusion / candidate_policy** | `controller.py:1636-1716,5455-5530` | v3 + accepted + `last_check` + `candidate_exclusion` + deep + local==Not tampered + `model_turn_count<MAX_MODEL_TURNS` + `expert_call_count<MAX_EXPERT_CALLS` | `_candidate_policy_gap`（强 TruFor mean≥.5 & rel≥.7 & overlap high pixels，或 rel<.5；有非否定 watermark/seam 具体排除可豁免）优先；否则 `_candidate_exclusion_gap`（未被解释的 material local candidates；需在同句出现候选 id/bbox/解释词） | 反馈列候选 bbox/source/reliability + `CANDIDATE_EVIDENCE_POLICY_CN`；substantive=True，可用 local tools；final_note 去工具指引 | key `(candidate_exclusion, unexplained_candidates, evidence_key, candidate_ids)`；同 evidence+candidates 一次 | 保留语义（Not tampered 必须解释高响应候选）；反馈政策文本过长且提示阈值多源（P-08/P-10）；应改结构化候选事实+短反馈 |
| **closing_gap（conditional）** | `controller.py:209-227,5300-5365` | v3 + accepted + (fast or `last_check`) + (`last_check` 时 True，否则 `not preclose_checks`) + `model_turn_count<MAX_MODEL_TURNS` + `expert_call_count<MAX_EXPERT_CALLS` | Uncertain 文本把未试 served/适用专家列为缺口（`_cited_untried_experts`/alias 正则） | notice note；deep 下生成 review entry（substantive=True）；fast/非 LC 只 preclose_checks+notes（不进 permission） | deep+LC: key `(closing_gap, uncertain_tool_gap, evidence_key, untried_tools)`；fast/非LC: preclose_checks 仅一次 | 语义合理但门控/模式分散（P-06）；统一成通用“文本引用未试可用工具”的 objective/sufficiency 检查 |

### 6.3 LAST CHECK 外部检查（含客观/协议/终局/审计）

| 检查/层 | 位置 | 门控/触发 | 处置 | 与 LAST CHECK 重叠/关系 |
|---|---|---|---|---|
| 客户端格式重试 | `qwen_client.py:171-330` | 每次 generate，`_max_retries=2` | 内部再生成/追加临时 correction；失败返回 last effective + `_last_attempt_valid=False` | 不进 controller conversation/turn；不记录为独立 model turn；不参与 LAST CHECK 去重（P-06/P-14） |
| Controller 结构修复 | `parser.py:576-740`；`controller.py:3742-3778` | 每次 model 输出 | 确定性补闭合/修复并记录 `controller_format_repairs` | 与 client repair 双重；可能把截断输出修成合法，需审计（E-04） |
| 格式诊断 / legacy lenient / protocol action / refusal | `parser.py:742-897,193-360,452-575`；`controller.py:3779-4040` | 每轮 | invalid/多动作/未知工具/未闭合 → `protocol_violations`/refusal/format note；不把格式错当语义 verdict | 总是开启，优先于 LAST CHECK；保留（E-04） |
| **fast 固定 Real review** | `controller.py:5244-5280,3886-3925,7851-7914` | v3+fast+accepted+Real+未sent+turn<MAX+calls<MAX+`_fast_low_probe_without_local`（仅整图低方向 + 无其他能力测量） | 固定复核提示；下一轮只接受合法局部 call 或 verdict；非法响应回退 pre-review Real；每会话一次 | **独立于 `last_check`**；fast 策略保留（E-03），不要误归入 deep LC |
| **final label consistency** | `controller.py:5525-5670,6025-6120` | v3+deep+local capability；local Tampered & overall != Fake | 合并 other review entries（过滤重复 coverage 项）+ certainty；turn<MAX 发 `_final_validation_feedback`；边界记 pending extra final；不改标签 | 独立于 LC/dedup（E-02）；与 coverage `overall_not_fake_with_local_tampered` 可能同源重复，代码用 `_validation_other_review_entries` 去重（P-06/P-17） |
| **certainty 校验** | `utils/certainty.py:36-62`；`controller.py:5755-5780,5950-6000` | v3+deep+accepted；certainty 与 label 不符（Uncertain≠null；Real/Fake 非 High/Medium/Low；数字 confidence 拒绝等） | 一次 certainty_note/continue；最终 status pass/pass_after/failed/not_corrected；不静默修值 | 独立于 LC；可被 label conflict 合并或单独一轮（P-06） |
| **EvidenceLedger + 引用校验** | `utils/evidence_ledger.py:1107-2095`；`controller.py:2091-2670,5780-5925` | 所有 adopted conclusion（candidate/closing_turn/correction；v3 正常） | ledger defects（unsupported_rule_threshold/fabricated_value/fabricated_expert_result/direction_from_neutral_value/direction_conflict/direction_overread/misattributed_field/misattributed_value/undelivered_field_reference/text_value_as_measurement/skipped_request_as_new_evidence 等）+ same-region 文本+structured region findings；有 defect→一次 `_request_conclusion` correction；`final_output=corrected` 无条件（P-04）；candidate findings 仅审计 | LAST CHECK 外；**不检查 stale measured/unmeasured 状态句**（P-02）；纠正后不重跑 LAST CHECK/coverage（P-06/P-17） |
| final label/certainty/coverage/bbox 审查 | `controller.py:5910-6360`；`utils/joint_verdict.py:154-219`；`utils/bbox_review.py:45-113` | 每次终局（deep/fast 按模式） | v3 label 合法→model_concluded/非法→Uncertain(no_parseable)；certainty/coverage final 重算；`last_check_unresolved`（LC on 且 actionable）；bbox review_flags 只记录不改 bbox；joint_issues | 终局审计；label conflict/coverage 的最终一致性，但与 LAST CHECK 的同一个 coverage 代码在两处执行（P-06）；无自动改标签 |
| report 兜底/规范化/前缀 | `controller.py:6198-6214,6630-6645,1547-1561` | 每次终局+extra final | 无 report 时硬编码句；`_normalize_measured_tool_status` 正则替换；拼 `tool_status["text"]` 前缀；记 tool_status_corrections | 修改自然语言 report（P-07）；不是校验，是输出写入点 |
| 强制结案 / fallback | `controller.py:5890-5915,6420-6520`；`_conclusion_note` `:8471-8513` | 无 accepted verdict 或预算/冲突停止 | `_request_conclusion` 追加一轮（model_turn_count++/forced++；calls 不执行）；fallback Uncertain/no_parseable 或 v2 policy label；对 deep 做 hard consistency audit | 强制路径不重跑普通 LAST CHECK；后续仅 fallback consistency/coverage/label 相关项；防伪造（E-02/E-04） |
| extra final-only | `controller.py:6520-6800` | v3+deep+local+`verdict_validation_failed`+extra_turn==0 | protocol final 发一次 feedback；只接受合法 label/report 且无 calls；采纳/失败写 `verdict_validation` extra块；重算 coverage/certainty；不重跑 LC/ledger/structured citation | 预算边界专用，不触发常规 LAST CHECK（P-06/P-17/P-20）；保留但需统一 FinalizationSnapshot 重验 |
| synthesis | `synthesis_report.py:802-1701`；`controller.py:6880-7008,7935-8145` | deep+local+合法非失败 verdict | 冻结字段/证据摘要；prepare context+images；独立调用；验证冻结字段/evidence_chain 未变；失败 synthesis=""+record failed/skipped | 事后，不参与 LAST CHECK；保留只读/冻结（E-05），但自然化文本和旧调查文字可能含冲突（P-05/P-13/P-20） |
| 事后 investigation/spatial/abstention audit | `controller.py:7031-7203`；`investigation_audit.py:514-1266`；`abstention_reasons.py:433-780`；`spatial_evidence_audit.py:397-896` | 每次 run 后 | 回放 tracker/events/targets/abstention/spatial/evidence audit；写入 counters/result/trace；不回流控制 | 只读审计（E-05）；P-05/P-13 需共享 source |

### 6.4 LAST CHECK 关键问题逐项回答

1. **有多少检查在 LAST CHECK 外？哪些合理、哪些应统一？**  
   代码级检查类别约 **15 类在 LAST CHECK 外**（client 重试、controller repair、格式/协议、fast Real review、label conflict、certainty、EvidenceLedger+引用、final label/certainty/coverage/bbox、report normalization、forced/fallback、extra final-only、synthesis、audit、gateway 参数校验），LAST CHECK 内约 **5 类**（closing_consistency、local_closing、coverage_review、candidate_exclusion、条件性 closing_gap）。  
   - **合理留在外面**：协议/格式/结构、预算与 halting、强制结案 / extra final-only、最终标签不改/合法性、EvidenceLedger 数值/ID 事实、synthesis 冻结、只读审计、fast 固定 Real review（模式策略）。这些不是“证据充分性主观复评”，而是硬契约或后处理。  
   - **应统一而非继续散落**：①stale/measured/unmeasured、未调用工具声明等**客观状态事实**应从 `local_closing` 移出为常开事实校验；②final coverage 与 LAST CHECK coverage 重复计算应统一一次事实/覆盖检查、按阶段记录反馈；③label conflict 与 coverage `overall_not_fake_with_local_tampered`、certainty 反馈合并进统一 problem plan；④fast closing_gap 与 deep closing_gap 共享同一定义和预算表；⑤extra final-only 采纳后必须按同一校验管线重跑受影响项，不能只重算 coverage/certainty；⑥报告改写点从“校验”中剥离，不能混在 LAST CHECK 反馈里。

2. **重复反馈/同问题多路径？**  
   存在：①label conflict 会收集 `review_entries` 的 other_feedback + certainty_note（`_final_validation_feedback`），但若某些 condition 未合并，certainty 仍有独立分支（`certainty_check_sent` 避免重复一次，但同字段在 label conflict 合并和后面 final certainty 评估/记录可能双写）；②coverage 的 `overall_not_fake_with_local_tampered` 与 label conflict 的 local Tampered/overall!=Fake 是同一冲突的两种表达，`_validation_other_review_entries()` 在合并时过滤 coverage 重复项（`controller.py:1085-1120`），但 coverage 仍先入 `last_check_seen_issues`，且若进入不同路径可能各自发反馈；③closing_gap 的 Uncertain 未试专家、closing_consistency 的“文本说未试可用工具是缺口”、coverage `local_uncertain_without_trufor` 三者在语义上高度重叠（不同 kind 各自 dedup）；④`_normalize_measured_tool_status` 改 report 与 `local_closing` 要求模型删除 stale 句是同一问题的“检测”和“静默补丁”两路径（9e37 只有后者）。建议统一为单 problem id 映射多来源 detector，合并成一份 feedback_plan，模型一次自纠；保留 raw/所有检测证据用于审计。

3. **同一裁决是否多轮？**  
   会。只要 model 输出合法 verdict/report 触发 `accepted`，controller 每轮都重新跑检查/权限：若存在 substantive review entry 且 budget 允许，`_review_permission_decision` 设置 normal 权限并 continue，模型可再次调用或重写；下一轮若又是 verdict，会再评。相同 evidence 状态下相同 issue 由 `last_check_seen_issues` 抑制（防无限循环），但：①不同 kind 的同一根因可各一次；②新证据改变 evidence_key 后全部重新可触发；③label conflict 独立且会清空 review_entries（下一步反馈重新组织）；④certainty 一次/会话；⑤evidence_check 的 correction 不计入 forced/extra 且可再加一轮；⑥extra final-only 一次，仅修 label conflict。`local_closing` 2026-12-23 9e37 并未触发，所以其未补救不是 dedup 导致；sub13 历史则因 coverage/label conflict 多次重写耗轮（§14.153）。

4. **去重依据？**  
   - `evidence_key = tuple(sorted(str(token.evidence_id) for non-failed tokens))`（`controller.py:1459-1465`）：只表示“有效证据集合”，不含 verdict/文本/时间/候选变化（若候选由同 evidence 重建但文本变化，键相同）。  
   - `issue_key = (kind, code, evidence_key, tuple(detail))`（`:1468-1471`）：closing_consistency detail=cited_tools；local_closing detail=(issue,tools)；closing_gap detail=untried_tools；coverage detail=(field,tools)；candidate_exclusion detail=candidate_ids。  
   - 结果：同一 evidence 下同一具体 issue 只反馈一次；但**同一根因换 kind/换 detail 不去重**；同一 evidence 下“模型改了别的措辞但仍同一问题”会被抑制（不会重复提醒），可能遗留；模型新写不同候选/不同 issue 可再触发。新证据（即使相关性与旧 issue 无关）改变 evidence_key，会让所有旧 issue 重新可发（“全等重置”）。建议按 `(problem_root_cause, evidence_revision, target_field, cited_entities)` 去重，并在最终仍存在时写 unresolved reason（已有 `last_check_unresolved` 仅 coverage）。

5. **新证据后是否重评？**  
   - LAST CHECK 的 issue key 含 evidence_key：新证据进来后可再评（旧问题可能重新出现）。  
   - 但证据纠正/最终裁决路径：`evidence_check` correction 只重算 ledger/region findings；不重跑 `local_closing/coverage_review/closing_consistency/candidate_exclusion`。extra final-only 只重算 coverage/certainty_check，不重跑 LAST CHECK/evidence_check/structured citation。强制 `_request_conclusion` 走 `EvidenceLedger` 但无 LAST CHECK（若 accepted=False 不进入 LAST CHECK 区域）。  
   - 因此当前不存在“统一新证据/新裁决 revised state 触发全量重评”的保证；P-17 要求所有 validation 由 versioned `(state_revision, verdict_id)` 驱动，新证据或重写产生新 revision 后重评受影响项，旧 unresolved 保留历史。

6. **normal / rewrite / budget / extra-final-only 是否同一套校验？**  
   - **normal 首裁 accepted**：完整 LAST CHECK（若 deep+LC）+ label conflict + certainty + ledger/引用 + final audit（受各自 gating）。  
   - **review 后 rewrite（normal 权限）**：再次进入同一 accepted 流程，会重跑（受 dedup/budget 限制）；**final 权限只重写**：仍可进 accepted 流程/检查，但 tool 权限限制来自 `review_permission_pending`，调用会被拒绝/协议处理；certainty/ledger 仍可能触发。  
   - **budget/forced closing**：若 `accepted=False`（无合法 candidate/report）→ LAST CHECK 各块不执行；`_request_conclusion` 强制生成 `closing_turn`，然后 `EvidenceLedger`+引用检查（一次纠正）、final label/coverage（deep）、fallback hard audit；不完整等同 normal。如果预算边界上 model 仍输出合法 accepted，LAST CHECK 中要求 `< MAX` 的项跳过，但 `local_closing` 用 `<=` 仍可能触发（P-06 的不对称）。  
   - **extra final-only**：只针对 deep local tampered/overall!=Fake 冲突且 normal 边界失败；协议 final、禁 calls；检查仅核对 corrected label 合法性/报告/冲突/调用、重算 coverage/certainty；不跑普通 LAST CHECK、不重跑 ledger/structured citation；失败保留原裁决+失败原因。  
   结论：当前**不同路径校验集合不同**，属于 P-03/P-06/P-20；目标是同一 `FinalizationSnapshot` 上按统一 issue set 重验（至少标签/事实/引用/状态一致性常开；主观充分性按配置）。

7. **LAST CHECK 关闭后还会做什么检查？**  
   若 `_last_check=False`（fast 或 deep 配置关闭）：LAST CHECK 内四类不执行；fast 固定 Real review 仍执行、`closing_gap`（fast 或 deep with not preclose_checks 首次）可执行；label conflict（deep local）、certainty（deep）、EvidenceLedger+引用（fast/deep）、final label/coverage（deep）、bbox flags、forced/extra-final（deep）、synthesis/audit 仍执行。若 deep `last_check=True` 但在某轮 LAST CHECK 已关闭/完成（例如 accepted=False、预算边界、已通过后进入 correction/extra），后续仍执行 final coverage/label/certainty audit 与 synthesis audit；**不会回到 LAST CHECK 重开调查**（除 normal review permission 明确继续下一轮）。“LAST CHECK 已关闭后出现纠正”只在 final label/coverage/certainty/ledger 纠正路径，非完整 LAST CHECK 重跑。

8. **客观事实 vs 主观分歧是否共享路径？**  
   当前混合：①`closing_consistency/closing_gap`（文本说未试工具缺口）是客观工具状态+主观充分性混合；②`local_closing` 的 stale-status/Tampered 无局部定位偏客观，`tampered_without_strong_candidate` 偏证据强度主观；③`coverage_review` 中 `local_uncertain_without_trufor`/`local_manipulation_without_trufor` 客观测量缺失，`overall_real_with_unmeasured_whole` 客观，`overall_fake_without_support`/`local...strong` 偏主观，`cross_task_mutual_validation`/`edit_process_claim` 是措辞；④`EvidenceLedger`/同区引用偏客观；⑤`candidate_exclusion` 偏主观但候选事实客观。  
   目标：**共享同一报告/调度层但分两条校验语义线**。客观事实校验（tool_status、evidence_id、数值/阈值与实测值、bbox/候选归属、标签关系、未测量/失败陈述、调用/预算）不依赖 LAST CHECK 开关、不因历史去重关闭，必须返回确定性 feedback/自纠；主观充分性（是否需再测、Uncertain 是否合理、强候选采纳/自然解释）属于可配置 LAST CHECK/策略专家，给建议与证据提示，不静默改标签/内容。模型自主权：两者都只返回 correction/review 文本与结构化问题，不修改最终 auth label。

---

## 7. 输出修改与模型自主权审计

### 7.1 修改分级与逐点清单

> 目标原则（用户要求）：MLLM 拥有最终标签；控制器可校验事实/工具/预算并返回纠错；不得静默改 auth label；优先模型自纠；预算失败保留 raw output 并记录失败。以下区分 **格式修复 / 客观元数据 / 自然语言正文 / 事实判断 / 最终标签**。

| 修改点 | 位置 | 实际修改行为 | 分级 | 是否静默/留痕 | 风险与建议 |
|---|---|---|---|---|---|
| `Parser.repair_structural_output`（client + controller） | `parser.py:576-740`；`qwen_client.py:209-216`；`controller.py:3742-3778` | 对完整唯一动作/verdict 缺失闭合标签做插入式补全；保留 raw_output/effective_output/repaired_output 到 model_calls/controller_format_repairs | **格式修复** | 非静默（双记录；client raw/effective 分开；controller_record 记原始/修复） | 可接受；但 client 修复结果作为 effective 进入 controller，controller 可能再次 repair；需统一记录一次影响（E-04/P-14） |
| `Parser.diagnose_format/validate_tag_structure` | `parser.py:742-897` | 不发修改，返回 valid/code/flags；`legacy_lenient_normal` 对有/无 `_last_attempt_valid` 的 client 放宽 missing_required_block | 格式判断 | 记录 format_diagnoses | 合理兼容；建议 legacy 路径显式标记/只用于离线脚本 |
| `EvidenceTokenizer.tokenize/model_visible` | `evidence_tokenizer.py:255-760` | 生成 token 与模型可见 slim pack；可补 `model_visible`/`score`/reading/layout 字段；可能对缺失字段设默认 | **客观元数据投影**（含字段裁剪/展示化） | 存 token；model_visible 是投递字段；raw 字段保留 | 投影需版本化；确保模型可见字段与 raw 字段可核对；PIM 无 score 不发明；P-09/P-19 |
| `EvidenceRectifier.rectify` | `evidence_rectifier.py:82-266` | 依据 calibration/registry 改写 token 的 `support/direction/direction_source/interpretation_text`，并可能改写 `reasoning/phenomenon` 中矛盾句；原文存 `*_raw` | **客观元数据 + 自然语言正文改写** | 部分留痕（*_raw）；但下游只读改后 token，模型看不到 raw 文本 | 高风险：用正则改专家自然语言解释；应将方向/支持作为结构化字段+保留原文，不直接改 prose/evaluator 文本（P-07/P-21） |
| `EvidenceConsistencyChecker.enforce` | `utils/evidence_consistency.py:71-250` | 检查 support/direction/reasoning 一致性；不通过时 `token["consistency"]=fail` 且 `token["support"]="Uncertain"`（原地） | **客观元数据降级** | 有 consistency 记录；仍会改变下游 support | 可保留为“校验失败标记”，但不应静默改 support 让下游误当“模型判断 Uncertain”；应写 `measurement_consistency_status`，由模型/报告显式处理（P-19/C-06） |
| `joint_verdict.finalise_overall_truth` / `extract_overall` | `utils/joint_verdict.py:154-219` | 把 overall verdict 复制到 legacy `whole_image_generation`；加 `output_schema`/`whole_image_generation_semantics`；规范化 suspicious_regions/evidence_ids；可能补默认字段 | **客观元数据/兼容字段** | 代码注释与 final fields 可审计；模型 prompt 要求不输出 whole_image_generation | 可接受但需 schema 版本/审计标明 derived；不要把它用于改变 label；P-21 |
| `_normalize_measured_tool_status` | `controller.py:1547-1561` | 对 report 中“X 未调用/未使用/未测量/未执行”等模式替换成“X 已测量”；返回 corrections 计数 | **自然语言正文事实修改** | 仅计数/局部留痕；raw report 未在主字段保存（9e37） | 违反“优先模型自纠/不静默改自然语言”；应改为检测→反馈模型重写，或在结构化 tool_status 字段标注，不替换 report 正文（P-07） |
| report fallback + `tool_status` 前缀 | `controller.py:6198-6214,6630-6645` | 无 report 时写入固定句；把 `_tool_status` 的整段文本拼到 report 前 | **自然语言正文注入 + 元数据前缀** | 前缀计入 final report，原始 report 不易分离；tool_status 另存 | “工具状态已测量/失败/未调用”是控制器客观元数据，可保留为独立字段/结构化前缀并标明来源；固定叙事句应删除，保留空 report/failure reason（P-07/P-21） |
| `_state_note` / `_deep_local_evidence_note` / `_fast_local_evidence_note` / hints / feedback / coverage_note | `controller.py` 多处；`coverage.py` | 生成 `[System: ...]` 用户消息追加到 conversation；不改模型输出，但改变后续模型输入 | **系统反馈/提示（非输出修改）** | 记录在 logger/conversation；部分 hints 只在 note 字段/feedback 审计 | 合法纠正渠道，但重复/冲突/长文本需整理（P-08/P-10/P-18）；反馈不得暗示标签或替代模型判断 |
| `synthesis_report._naturalize_text` | `synthesis_report.py:258-425` | 将 report/reasoning 中 bbox 坐标/候选 id 自然化，放入“调查阶段文字说明（仅用于理解裁决理由）”；不是修改冻结 report 本身 | **自然语言展示转换（合成输入）** | prepare 存 original/mapping；冻结 report untouched | 可保留；但合成输入包含可能过时的调查文字，需与结构事实明确优先级/必要时删除旧文字（P-20） |
| `_attach_joint_fields` / `review_region_flags` | `controller.py:7214-7236`；`bbox_review.py:45-113` | 附加 joint 兼容字段；对 suspicious_regions 生成 review_flags（不改 bbox） | **客观元数据/审计标记** | 写入 final_verdict；审计可见 | 合理保留（E-02/E-05），确保 flags 不驱动静默改 bbox |
| forced conclusion / extra final-only / correction adoption | `controller.py:5890-5925,6520-6800,8541-8557` | 请求模型重写（模型新输出替换 final_output）；若纠正失败 P-04 仍替换；extra final 可更新 label/local/report（来自模型新输出，非控制器改标签） | **模型自纠输出替换** | 记录 original_output/current/correction/failure_reason；但 P-04/P-07 补丁需完善 | 合法路径但需条件采纳/不丢原有效裁决；extra final 仅接受模型合法输出且不改标签本身；保留 raw/失败（E-02） |
| `synthesis` 冻结/证据保全 | `controller.py:7935-8145` | 检查 protected keys/evidence digest 前后一致；不改 verdict；失败 synthesis="" | 审计保护 | 明确记录 frozen_fields_preserved/evidence_chain_preserved | 合理保留（E-05）；需与统一 FinalizationSnapshot 对齐 |
| `build_session_investigation_audit` | `investigation_audit.py:514-1266` | 事后生成 tracker/abstention/spatial/evidence audit，不改 verdict | 只读审计 | mode=audit_only，写入 trace/result | 合理保留；须修 P-05/P-13 共享事实源 |

### 7.2 模型自主权评估：控制器是否过度干预？

**结论：总体方向正确（不静默改 auth label；绝大多数字段来自模型；控制器以 System 反馈让模型自纠），但在三处越界/易越界：**

1. **自然语言输出被静默改写**（P-07）：`_normalize_measured_tool_status` 替换 report、`tool_status` 前缀拼接到 report、硬编码 report fallback；`EvidenceRectifier` 改 token reasoning/phenomenon、`EvidenceConsistencyChecker` 改 token support 为 Uncertain，虽不是最终 auth label，但会改变模型看到/报告的事实叙事与审计真值。建议：格式修复/兼容元数据明确标注 derived；自然语言改写一律改为检测→反馈模型；如确需归一化，保留原始+diff 并标注“控制器注入”，不冒充模型原话。
2. **控制器用规则诱导/约束标签选择**：`local_closing`/`coverage`/`candidate_policy` 反馈写了较详细的“應改 Uncertain/Not tampered/Tampered”建议，尽管最后说“最终结论仍由你决定”。这通常合理（证据规则提醒），但需避免把单一规则写成强制标签；历史 §14.155 反馈驱动降级导致过保守/弃权↑（策略复盘 E 类已建议放弃整套结束语义）；保留事实提醒与候选解释要求，减少“必须改为 X”的句式，让模型基于证据自判。
3. **控制范围/预算与重试层隐式改变模型行动空间**：client 格式重试在单 turn 内最多 2 次，不在 controller 轮次可见；`evidence_check` correction 额外增加 model_turn_count 但不算 forced/extra；review permission final 禁止 calls 但可能仍进入某些检查；这会让“模型自主选择 vs 控制器实际允许动作”不透明。应将限制显式写入 state/prompt 与 turn_accounting，并统一预算/权限表。

合理保留的自主权：最终 auth label 从未被 controller 改写为相反标签（`validation_conflict` 只反馈让模型自己改；extra final-only 只采纳模型合法输出；v3 final label 直接来自 adopted model）；工具选择/停止权原则上归模型（除了协议拒绝非法动作和 budget 硬上限）。应继续坚守这一红线，清理静默文本替换与重复规则即可显著提升自主权与可审计性。

---

## 8. 重复、冲突、失效与历史遗留清单

### 8.1 重复/重叠（按对象分组）

**A. 规则与提示词重复**

1. **整体/局部标签、报告、覆盖要求**同时出现在 `PROMPT_MID`（JOINT_GUIDANCE 前）、`JOINT_GUIDANCE`（5,362 字符）、`JOINT_RULE_10`（1,520）、`PROMPT_TAIL_RULES`/`DEEP_OVERALL_RULES`、`DEEP_REPORT_GUIDANCE/RULE`、`DEEP_LOCAL_EXPLANATION_GUIDANCE/RULE`；同一语义（Uncertain 条件/whole-local 独立/报告一致性/不要臆造）反复至少 4-6 次。
2. **候选/阈值政策**：`CANDIDATE_EVIDENCE_POLICY_EN`（4,886）嵌入 `DEEP_CANDIDATE_DECISION_GUIDANCE`（7,241），`DEEP_CANDIDATE_DECISION_RULE`（3,350）再重复；`CANDIDATE_EVIDENCE_POLICY_CN`（1,671）进入 `_candidate_followup_hint`、`_deep_local_evidence_note`、candidate_exclusion feedback；`strong_candidate`/阈值/水印例外在 system 与每轮 note 重复。
3. **局部证据阅读规则**在 `_deep_local_evidence_note`（每次 local 成功都带完整固定政策，A2 84 条/144,922 字符）、`DEEP_PIM_GUIDANCE/RULE`、`DEEP_CANDIDATE_DECISION_*`、`JOINT_GUIDANCE` 重复；`_fast_local_evidence_note` 与 `FAST_LOCAL_EVIDENCE_GUIDANCE/RULE` 重叠。
4. **状态与错误提示**：`_state_note` 每次重算失败/剩余并输出长 local note；`coverage_note`/`coverage_final_note` 与 state note/TAIL_RULES 重复；`_conclusion_note`/`_final_validation_feedback`/extra final feedback 模板相互覆盖。
5. **模式串扰**：`build_forensic_prompt` 共享 `PROMPT_MID`/`PROMPT_TAIL_BASE`/`PROMPT_TAIL_RULES`/`FIRST_LOOK` 再 replace/append；fast 里残留 deep 概念（whole/local 字段说明、局部 note、certainty 相关禁句）或 deep 里保留 fast 禁用标签句；`build_messages` 硬编码 deep 默认任务用于 fast（P-01）。

**B. 校验/状态重复**

1. **标签冲突双检**：`label conflict`（`_local_tampered_overall_conflict`/`_final_validation_feedback`）与 `coverage_issues` 的 `overall_not_fake_with_local_tampered`（`coverage.py:155-230`）语义重叠；合并时 `_validation_other_review_entries` 过滤重复（`controller.py:1085-1120`），但两者仍各自进入 `last_check_seen_issues`/反馈路径。
2. **未测局部/关闭缺口三检**：`closing_gap`（Uncertain 文本引用未试专家）、`closing_consistency`（文本说未试工具是 Uncertain 缺口）、`coverage` 的 `local_uncertain_without_trufor` 对“仅 PROBE 后 Uncertain”可重叠触发，但 kind/去重独立。
3. **stale 已测声明双路径**：`local_closing` 的 `measured_tool_reported_missing` 检测原文 + `_normalize_measured_tool_status` 终局静默改 report；两者不共享问题 id，9e37 只触发后者（prefix 修复），模型未被纠正。
4. **certainty 双路径**：label conflict 分支把 `certainty_note` 合并进 `other_feedback` 并设 `certainty_check_sent`；独立 certainty 分支也可发；最终 certainty 再由最终 label 重新评估/记录（状态一致但反馈可能重复/被合并）。
5. **coverage 两阶段**：LAST CHECK `coverage_review` 调 `coverage_issues`，终局 `R-FINAL` 再调一次并重算 `actionable_coverage`；同一函数/规则，但门控/去重/反馈/状态分别维护；`coverage_check_sent` 只是标志。
6. **evidence/citation 多层**：`EvidenceLedger`（数值/字段/方向/归属）、同区文本 claim、structured region citation 三类在同一 correction 块拼接，但各自 regex/几何/归属规则独立；`_same_region_citation_findings`/`_structured_region_citation_findings` 又被 `spatial_evidence_audit` 延迟 import 复用。
7. **状态计算多处**：`measured_sources`/`failed_sources`（run 内）、`_state_note` 内部 failed/remaining、`_tool_status`、`coverage._measured_sources/_failed_sources`、`EvidenceLedger.from_session`、`synthesis_report`、`investigation_audit` replay；无单一 reconcile 运行期保证。

**C. 几何/候选/空间重复**

1. `controller.py`：`_bbox_iou`（362-369）、`_candidate_is_strong`（406-414）、`_latest_candidate_regions`（1451-1456）、`_spatial_relation_refs_for_candidate`（2003-2045）、`_relation_ref_summary`（2070-2088）、`_candidate_snapshots`（2243-2285）、`_region_bbox_iou`/`_match_region_candidate`（2294-2335）、`_pim_region_check`（417-725）自己实现几何/统计/关系读取。
2. `state_machine/candidate_regions.py`（合并、stable ID、spatial build）、`state_machine/spatial_relations.py`（IoU/containment/partial/weak、mask/bbox stats、format）、`state_machine/spatial_evidence_audit.py`（`_bbox_relation` `:43-71`、`_candidate_snapshots` `:97-135`、`_strong_assessment` `:319-370`）各自实现相近逻辑。
3. `synthesis_report.py`（`_bbox_iou` `:157-171`、`_natural_location`、`_format_candidate_natural`、`_format_pim_check_natural`）再实现自然化/候选摘要；`utils/bbox_review.py` 再一套 bbox 校验/flag。
4. `_compact_pim_region_check_for_model`（tokenizer:110-169）输出 legacy independent_candidates/部分字段，而 token 级 `candidate_spatial_relations`/`spatial_evidence` 是另一结构；synthesis/audit 又读 `pim_region_check` 原生结构（P-09）。

**D. 日志/记录重复**

- `logger._conversations`（含初始 user + system messages）与 controller `conversation`（无初始 user）、`logger.evidence_chain` 与 controller `evidence_chain` 引用/拷贝、client `model_calls`（每 attempt raw/effective/prompt）与控制台 trace `conversations`/record `model_calls` 并存；`synthesis_check` 与 `synthesis`/record 字段并存。需要单一事件源（P-14/P-20）。

### 8.2 冲突清单（汇总索引）

| 冲突 | 简表 | 详细 |
|---|---|---|
| 同区“相互印证” vs 禁“互证”/coverage 正则 vs synthesis 禁写 | 旧/新政策跨模块冲突 | §4.3 PC-01 |
| 可“直接结案带理由” vs coverage/coverage_note 强制补测 | state_note 与 coverage | PC-02 |
| 单专家足够 vs 反复提醒另一位局部专家/结案一致性 | prompt/local notes | PC-03 |
| 强证据可独立支持（无需可见痕迹）vs 多处要求具体内容变化/可见伪影/自然反证 | candidate policy vs guidance | PC-04 |
| PIM 无可靠性图但强响应独立支持 vs 模型/反馈把 negative/请求区当反证 | PIM policy/token/notes | PC-05 |
| Unmeasured/Failed/Not-called/Insufficient/Uncertain 混用 | state/prompt/coverage/audit | PC-06 |
| fast/deep 共享常量/默认任务/state note 串扰 | builder/controller | PC-07 |
| legacy compact PIM 字段 vs actual spatial relation | tokenizer/controller | PC-08/P-09 |
| 阈值多处自然语言复制 vs 代码常量 | candidate policy/notes | PC-09 |
| 上下文重复膨胀 vs 过度简化历史退化 | prompt system/notes | PC-10/P-10 |

### 8.3 失效/死代码与历史遗留（处置建议）

| 对象 | 位置 | 现状/证据 | 处置 |
|---|---|---|---|
| `TOOL_ACTIONS` | `message_builder.py:52-59` | 未被真实 prompt 构建引用（actions 由 registry `_registry_tool_text` 生成） | **删除**（测试/旧文档同步） |
| `TOOL_MEASURES` 中 probe/trufor/pim 条目 | `message_builder.py:60-69,854-858` | 构建时因 `call_id in REGISTRY_TAGS` 或 model_note 被过滤；仅旧 freq/jpeg 等可能命中 | **迁移/删除死条目**，旧工具说明随历史 replay 冻结在 legacy 模块 |
| `config.SYSTEM_PROMPT`；`controller.py:30` 导入 | `config.py:174-...`；controller import | controller 未使用（真实 system prompt 来自 `build_forensic_prompt`）；旧 6 工具描述与当前 registry prompt 不一致 | **删除/标注仅供 legacy** |
| `PROMPT_MID` 中旧 Structure A / 旧 verdict / 旧一致性段（deep 被 replace；fast 用旧块）；`LEGACY_STRUCTURE_A_BLOCK` | `message_builder.py:148-214,865-915` | deep 替换依赖精确字符串匹配；保留旧整图字段字段说明；fast 仍使用旧结构 | **重写为 mode 模板**，不靠 replace；保留旧 fast 快照在测试 fixture 供历史对照，不运行时拼接 |
| `FORENSIC_SYSTEM_PROMPT`（default `build_forensic_prompt()` 6 工具）与 `build_messages` 默认参数 | `message_builder.py:927,1049-1050` | 仅无 system_prompt 的旧调用使用；真实 client `_system_prompt` 来自 build_pipeline；6 工具默认与当前 probe/trufor/pim 不一致 | **删除默认 fallback**；要求显式 system_prompt/mode；旧测试显式传 legacy prompt |
| `restore_fast_prompt` legacy fast policy | `mllm/legacy_fast_policy.py`；`message_builder.py:48,923` | fast 构建末尾再重写文本，可能覆盖新规则产生隐性旧规则（应逐条比对；至少属隐藏改写点） | **冻结到显式 legacy FastPolicy**（历史 test/replay 专用）；当前 mode 不隐式调用，如需兼容须版本化并记录 prompt hash |
| `TOOL_ORDER` 6 工具默认 / `FIRST_LOOK=FAST_FIRST_LOOK` 别名 | `message_builder.py:70-72,477-492` | `TOOL_ORDER` 包含 npr/univfd/noise/freq/jpeg，而默认 pipeline 使用 CURRENT_TOOL_TAGS probe/trufor/pim；`FIRST_LOOK` 与 fast 历史别名同对象 | **删除默认 6 工具假设**；`first_look`/`fast_first_look` 明确 legacy alias 并仅保留历史 API |
| Halting v1/v2 / `HaltingChecker` / `MODEL_CONFIDENCE_FALLBACK` / v3 confidence 字段 | `halting.py`、`halting_v2.py`、`halting_v3.py:47-50,211-229`、controller v1/v2 分支 | 默认 v3；旧路径仍可被 env 打开；v3 deep certainty 与 confidence 双轨 | **冻结/隔离 v1/v2 replay**；v3 移除/标注 confidence fallback；只留 certainty schema（P-12） |
| `fast_real_guard` 字段及其 docstring“retained for replay compatibility... no longer enables” | controller `__init__`:3384-3453；`main.py:87-110` | 字段保留但不控制分支（fast 总做固定复核）；注释/配置 API 仍让调用者以为开关有效 | **保留兼容参数但明确 deprecated**，后续从新 API 移除；文档同步 |
| `last_check` docstring 中“fast Real guard / deep evidence review”旧描述 | controller `__init__` 3426-3435 | 代码中 fast Real guard 固定运行，`last_check` fast 只影响 closing_gap；注释已部分更新但仍有歧义 | **重写注释/配置文档**，拆为 `deep_last_check`/`fast_real_review` 清晰策略项（保持旧参数兼容） |
| `_uses_reference`/ReliabilityTable/calibration | controller init 3455-3463；`evidence_rectifier` | v3 无读者，代码已确保“关闭就不加载”；旧 v1/v2 replay 才使用；rectifier 的 `prefer_registry=not uses_reference` | **保留 frozen replay**；v3 路径显式 `prefer_registry=True`，避免混合两条阈值语义 |
| 旧 `PROMPT_TAIL_RULES` 后半段（whole/local 独立/certainty/overall）在 deep 被 `_deep_tail_rules` 替换 | `message_builder.py:735-782` | 实际 deep 只取前半段+`DEEP_OVERALL_RULES`；两套文本同时维护，修改一处易漏另一处 | **拆分公共规则与 mode 规则**，删除 dead 后半段或合并成单一函数（P-18） |
| `TOOL_READ_NOTES = {}` | `message_builder.py:733` | 空字典、旧说明已移入 registry prompt_note | **删除**空 legacy 常量 |
| 旧 6 工具/旧 grader 兼容逻辑、旧 fast trace 配置 | `experts/capability_registry.json`、`CURRENT_TOOL_TAGS`/`HISTORICAL_TOOL_TAGS`、`scripts/*` | 历史 npr/univfd/freq/noise/jpeg 仍由 registry 支持以复算历史；非当前主线 | **保留 registry 兼容条目但标注 historical**；新 prompt/新 run 不默认启用 |
| `spatial_evidence_audit` 延迟 import controller 私有函数 | `spatial_evidence_audit.py:1-30,397-...` | 审计模块反向依赖 controller 私有实现；controller 导入 audit 在 run 内延迟 import | **迁移**共享纯函数到公共 `state_machine/facts/` 或 `utils/evidence_facts.py`，审计不再 import controller（P-13） |

---

## 9. 典型案例与历史修复追踪

### 9.1 9e373e39 完整路径：为什么没有触发 `measured_tool_reported_missing`

**样本/配置**：`genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95`（A2 60 之一，GT Real / 局部 Not tampered 未编辑）；`request_mode=deep`，A2 配置 `last_check=True`、`candidate_exclusion=True`、`fast_real_guard=False`、`first_look=False`。A2 trace：`model_turns=5`、`expert_calls=3`、`executed_order=['probe','trufor','pim']`；`halting_reason=model_concluded`；最终 `verdict=Real, local_manipulation=Uncertain, certainty=High`；`tool_status.measured=probe(E-13e18eaa70),trufor(E-2a76a323b1),pim(E-f39d0ddcf8)`；`last_check_checks` 只有一条：turn 2 `coverage_review` issues `["local_uncertain_without_trufor"]`，`after_check="called"`, called_tool=trufor。

**逐轮时间线**：
1. **turn 1**：首轮（经 P-01 的 build_messages 空 history 注入原图+deep 默认任务）。模型 `<planning>` 观察石墙/黄椅，暂发 `<call_probe>`；工具返回 probe raw=0.000208（低档 Real），state note 显示 whole measured, local 均尚未测量。
2. **turn 2**：模型输出 `<verdict>` Real / local Uncertain，reasoning 已写“当前无任何局部编辑测量……由于尚未测量局部工具……局部分项必须为 Uncertain”，report 说“整图证据支持真实拍摄，但未检测到局部编辑，因此局部状态为不确定”。  
   - v3 `accepted=True`；LAST CHECK 各项：
     * `closing_consistency`: 该检查要求 overall != Uncertain；本例 overall=Real，gate 通过；`_closing_consistency_gap` 找文本说未试专家是缺口/能影响 Uncertain 分项：文本未点名具体专家（只写“尚未测量局部工具”），`untried_now=[trufor,pim]`，helper 的 alias/regex 未匹配→gap None。
     * `local_closing`: 要求 `measured_local_sources` 非空；此时无局部测量→不触发（合理，尚无人被错说已测）。
     * `closing_gap`: overall Real（非 Uncertain）→不触发。
     * `coverage_review`: deep+LC；`coverage_issues` 得 `local_uncertain_without_trufor`（local Uncertain 且 local 工具可调用未测），actionable/新 issue→记录 `coverage_review`、`coverage_check_sent=True`、`last_check_seen_issues` 加 key `(coverage,local_uncertain_without_trufor,(E-13e18eaa70,),('local_manipulation',('trufor','pim')))`，生成 review entry substantive/applicable_tools=[trufor,pim]；permission normal 允许 call_one_untried_expert 或 rewrite；反馈要求先输出局部 call。
     * `candidate_exclusion`: local!=Not tampered→不触发。`label conflict`: local!=Tampered→no。`certainty`: Real High valid→no。`ledger`: 原文无 defect（数值引用 probe 正确）→pass。  
   - 结果为 turn 3 注入 coverage feedback。

3. **turn 3**：模型响应 coverage feedback，输出 `<planning>` 含 Suspected Region `[300,100,700,500]`（黄椅位置）+ `<call_trufor>` 带 bbox。控制器执行 TruFor（成功，token E-2a76a323b1；score raw .139287 图级低但候选 c1 .615 mean/rel .743 bbox [964,334,1000,394]、c2、c3）。state note + local followup hint + deep local note 注入。
   - 注：`last_check_checks` 记录 coverage_review `after_check="called"` 在下一轮相应处理处回填（审计字段）。
4. **turn 4**：模型输出 `<planning>` 引用 c1 bbox [964,334,1000,394]，并 `<call_pim>`（可解释为对 TruFor 局部证据/同区复核的自主/状态提示下补测）；PIM 成功（token E-f39d0ddcf8；无图级 score，候选 c4 PIM 响应 .817 bbox [141,634,628,892]，与 TruFor c1 disjoint；请求区 bbox 被设为 c1 [964...]，请求区 PIM actual response 近零/无 high response，独立 c4 为另一区域）。state note + deep local note 注入。
5. **turn 5**：模型输出最终 `<reasoning>` + `<verdict>`，但 reasoning **复述 turn 2 旧文**：“PROBE 已测量整图…当前无任何局部编辑测量，因此无法判断是否存在局部内容添加、删除或替换…由于尚未取得局部编辑测量，无法确认…局部分项必须为 Uncertain”；`verdict` Real / local Uncertain / suspicious_regions=[] / certainty High / primary_evidence=["E-13e18eaa70"] / report“整图证据支持真实拍摄，但未检测到局部编辑，因此局部状态为不确定。”此时 `model_turn_count=5`、`expert_call_count=3`。

**turn 5 各校验为何全通过/为何不触发 `measured_tool_reported_missing`**：
1. **LAST CHECK 开关不是原因**：`last_check=True`、`deep`、v3、`accepted=True`（Real+非空 report）、`measured_local_sources=[trufor_expert,pim_expert]`、`model_turn_count=5 <= MAX_MODEL_TURNS=6` → `local_closing` 的 gate **全部满足**，代码确实调用 `_local_closing_gap(raw_output, candidate_verdict, ...)`。
2. **匹配范围/正则问题**：`_local_closing_gap` 对每个 measured local source：  
   - alias-specific 分支要求句子含 alias（TruFor/PIM/trufor_expert/pim_expert等，及 call_id）→ stale 句“当前无任何局部编辑测量”“尚未取得局部编辑测量”不含任何工具名，循环直接 `continue`，不调用 `_local_tool_reported_missing` 命中；即使含工具名，该 helper 也要求否定词紧邻工具名（未调用/测量+alias 或 alias+未调用），旧句是“无任何局部编辑测量”而非“未测量 TruFor”。  
   - generic 分支 `_LOCAL_MISSING_GENERIC` 只有两条交替模式（`controller.py:1570-1576`）：`局部…(尚未|未|没有|并未|不曾)(测量|验证|执行)` 或 `(尚未|未|没有|并未|不曾)(测量|验证|执行)…局部…`。第一句“无任何局部编辑测量”没有 局部？有“局部编辑测量”但前面是“无任何”，无“尚未/未/没有/并未/不曾”调用动词（“无”未列、“任何”阻断）；第二句“尚未取得局部编辑测量”在“尚未”和“测量”之间多“取得”且“局部”在动词后，两条都不匹配。实测 `_LOCAL_MISSING_GENERIC.findall(output)==[]`（引模块验证）。  
   - 因 `issues=[]`，`_local_closing_gap` 直接 return None；既无 review entry/feedback，也无 `last_check_seen_issues` 新增项。
3. **evidence state**：TruFor/PIM 已加入 `measured_sources`，`local_closing` 的 measured_local_sources 非空；但 `_local_closing_gap` 的 issues 判断只看文本 regex/候选结构，不读取“模型句子的语义是否与 measured_sources 矛盾”的结构化 claim。  
4. **dedup 不是漏检原因**：turn 2 只记录了 coverage issue 的 key；turn 5 的 evidence_key 已变为 `(E-13e18...,E-2a76...,E-f39d...)`，即使同一 kind 也不会被旧 key 抑制；真正原因是 gap=None。  
5. **其他检查**：  
   - `closing_consistency` gate overall Real passes，但 `_closing_consistency_gap` 只在文本把未试可用工具列为缺口；turn 5 所有工具均已 measure（untried=[]），不触发。  
   - `closing_gap` 仅针对 overall Uncertain，这里 Real，不触发。  
   - `coverage_review`：`coverage_issues` 检查 local uncertain 但已测 local（trufor/pim 在 evidence_chain 有效）→不再报 `local_uncertain_without_trufor`；other actionable 无；不触发。注意：coverage 不会检查“reasoning 自相矛盾地写未测”。  
   - `candidate_exclusion`：local=Uncertain 非 Not tampered，不触发。  
   - `label conflict`：local 非 Tampered，不触发。  
   - `certainty`：Real+High 合法，不触发。  
   - `EvidenceLedger` + 同区/结构化引用：ledger 检查数值/字段/方向/阈值/归属；reasoning 里 probe 数值 0.000208 正确；“未测量”不是 ledger finding 类型（无 stale status 检查）；同区 claim 检查要求 dual expert 同区声明，文本无；structured region 无 suspicious_regions/候选引用；`evidence_check.status=pass`，findings=[]。  
6. **turn budget / final report 路径**：turn 5 后 `model_turn_count=5<6`、`expert_call_count=3<5`；`verdict_validation` pass（label Real/local Uncertain 无冲突），`verdict_validation_failed=False`，无 extra final-only；`final_verdict` 直接采纳 raw_output 的 `model_candidate`（Original raw reasoning/report 存入 `verdict_validation.original_output/final_output`）。随后最终组装：  
   - report 原文被 `_normalize_measured_tool_status`（无 alias 模式命中，changes 0）处理后，拼上 `tool_status["text"]` 前缀，得到 trace 里“工具状态：已测量 probe(...)、trufor(...)、pim(...)... 整图证据支持真实拍摄，但未检测到局部编辑，因此局部状态为不确定。”；reasoning 完全未改，仍保留 stale “无任何局部编辑测量/尚未取得局部编辑测量”。  
   - final coverage 重算：无 local 未测 issue（已测），报告无 wording issue；`last_check_unresolved` 空；`coverage_check.status=pass_after_correction`（来自 turn2 的 sent+最终无 actionable；注意其实 turn2 只 coverage，不是 correction）。  
   - `synthesis` 后续生成可能引用 PIM .817/TruFor .615 但仍保留 Local Uncertain，无法回改 auth reasoning；SFT record 里 report 有前缀，reasoning 留旧矛盾。  
7. **为何不是“仅扩正则”**：①模型可换任何自然语言表述（“没有做过局部检测/局部结果还没出来/局部专家尚未返回”…）；②同一事实在 reasoning/report/synthesis 三处，controller 只改 report 部分，纯 regex 永远落后；③若在 `_normalize_measured_tool_status` 扩大正则，会变成更大规模静默改写自然语言，违背自主权/可审计；④如果把 regex 塞进 `local_closing`，仍受 last_check 开关/预算 gate 影响，fast 或关闭 LC 仍漏。根本方案：统一 `InvestigationState` 产生结构化 tool_status/measurement claims，模型/解析器输出受控字段（如 `measurement_status_claims` 或要求引用 state revision/evidence IDs），客观校验检查“文本声明 vs state”或至少从结构化声明生成摘要，并把 stale 校验设为 LAST CHECK 外常开；保留该例作为回归 fixture（原文+变体）。短期可把 9e37 句式加入测试并扩 narrow patterns 作为止血，但不能作为终态。

### 9.2 其他代表案例

| 案例 | 结果/现象（既有轨迹） | 归因分类 | 对应问题/后续 |
|---|---|---|---|
| **1002** | 旧阈值引用误报；§14.178/179 后 1002 A0–A3 全 0 异常；历史 1111 轮回放 A1→A2 0 回归；合法 .75/.90 阈值不误判 | 已修复工程（阈值/实测声明语义）；保留 E-01 | 验证了证据规则可修；说明需保留 ledger 并加回归；不是 9e37 同类（9e37 是状态声明） |
| **21781 / bb29** | 跨专家空间包含/partial/弱关系被模型/摘要写成 disjoint/同区失败或遗漏；2031 修复/compact 后仍有误读 | 工程投递/术语（P-09）+模型阅读（D/P-22） | 需统一 SpaceFacts + 明确 relation 名/阈值/请求区；不要把 legacy `same_region_support=false` 暴露为主字段 |
| **44747** | 强 TruFor .903/.814 onGT .805，模型以“画面自然、无可见修改”判 Not tampered/Real | D 类模型能力/证据采纳（P-22）；PC-04 语义冲突 | 工程不应硬写标签；通过统一提示（强候选+具体结构反证要求）+SFT 校准；保留反例为 eval |
| **55762** | TruFor .854/.546 + PIM 同区（但 GT IoU .041）最终 Uncertain；证据未采纳/空间错位 | D/P-22 + P-09/PC-05 | 检查同区 relation 是否被 compact 丢失；用受控实验区分模型 vs 投递；不要用“必须 Tampered”规则 |
| **0808** | PIM 阴性/早停/局部弃权；A2 中 PIM 返回后未正确使用或过度 Uncertain | D/P-23 + P-08/PC-02/05 | PIM 语义/证据采纳优化；PIM 单因素实验；SFT |
| **3aac / 0824** | 视觉 bbox 错误 + 中低可靠 TruFor .820/.463、.846/.519 被过度采纳→Real FP（及局部 FP） | D/P-22/P-24 + PC-04/09 | 坐标/视觉观察输入与阈值理解；不要只靠控制器降级；先修 P-01/P-18/P-24 后复测 |
| **Columbia yellow duck / sub19** | MLLM 自行 bbox 强 XY 偏置/坐标错位；交换 XY 后 GT IoU 显著提升；duck/sub19 强 XY | D/P-24（§14.183） | 独立坐标工作项：输入契约/提示示例/adapter 校验/评测；先于证据采纳优化或至少冻结基线 |
| **9e37** | 见 §9.1：A0 Real/Not；A1 Fake/Tampered(错)；A2 Real/Uncertain；PIM/旧 reasoning 覆盖导致过度弃权 | A 工程（P-01/P-02/P-03/P-07/P-09）+D/P-23 | 先修状态/提示/校验，再谈采纳；不能仅扩 regex |
| **67476 / 41587** | PIM 同区支持/新候选带来正确局部 Tampered（正向案例） | 专家有效 + 系统若能正确投递/采纳 | 保护正向能力，不能全盘删 PIM/过度谨慎；E-03 提示需允许强证据独立支持 |

### 9.3 历史修复与回归追踪（§14.54–§14.183）

> 说明：以下按用户点名区间追踪；“状态”分：已入 main 保留 / 仅分支保留 / 历史分支未合并/放弃 / 仅离线分析。当前 branch 基于 `main 7a353523` 加 §14.181 三文件改动；旧 §14.146 三阶段运行时未进当前分支。

| 历史区间/主题 | 修复内容与关键提交（文档记载） | 当前代码状态（audit HEAD） | 是否丢失/变形 | 复现/残留问题 |
|---|---|---|---|---|
| **§14.54–63** 候选排除/LAST CHECK 聚合/tool status | candidate exclusion、LAST CHECK aggregation、tool_status 提示；早期 B7/LAST CHECK 修复 | 已在 main/当前 branch：`candidate_exclusion`、`_tool_status`、`last_check` 机制存在；§14.181 加动态 state note | 机制保留；聚合/提示已扩展并变重 | stale measured 声明仍可漏（9e37/P-02）；候选/空间/水印豁免规则过宽或过窄（44747/026/P-08） |
| **§14.113–115** stale post-local conclusion / duplicate rules / controller simplification | 防止局部返回后仍保留旧未测结论；精简重复；§14.114 过度简化曾伤局部检测 | `local_closing`、`_deep_local_evidence_note` 等在 main；state note deep dynamic 在 branch | 规则保留但**又叠加重复**（multi-layer notes）；stale 只查窄范围 | 9e37 再次出现旧文；§14.114 证明不能过度精简（§4.4 红线） |
| **§14.121–130** 标签一致性/格式冲突/预算 | 格式诊断/修复、labels/预算修复前身 | 已演进为 §14.163 格式诊断、§14.154/14.169 标签冲突与 extra final-only；在当前 main/branch | 保留，但实现叠加多层（client repair + controller repair + multiple corrections） | P-04/P-06/P-14；同裁决多轮反馈；预算边界不同检查不同 |
| **§14.135–141** evidence citation/closing review permission/independent synthesis | 引用校验、review permission、独立 synthesis 基线 | main/当前存在：`EvidenceLedger`+citation、`review_permission_decision`、`synthesis_report`；§14.169 迁移/更新 | 保留；synthesis 冻结/证据保全有效 | 引用仍靠 regex/几何混合（P-13/P-15）；synthesis 可能省略/忽略关键候选（21781/bb29 历史；当前仍依模型） |
| **§14.145** InvestigationTracker/Abstention audit | tracker、abstention_reasons、snapshot/reconcile；a25f9640；只读验证 | 当前 main/branch 文件存在，但**运行期不接入**；investigation_audit 事后 replay | “只读审计版”已入；未变运行状态机 | 明明有状态机的 Unmeasured/Measured/Unavailable，却被误读为已控制；P-05/P-16 |
| **§14.146** 阶段分离（三阶段） | 旧分支 investigation/finish_investigation/verdict 阶段、9 轮预算等；DEEP_STRATEGY_REVIEW E 类放弃 | **当前 controller 无 phase 运行时**；当前分支 policy 保留旧三阶段不迁移 | 丢失/有意放弃（历史分支实验未过 A/B 且成本高） | 不重启；只保留其经验（首轮观察/LAST CHECK 只读 tracker）；避免重造 phase 复杂度 |
| **§14.149–155** 60 图实验、首调/停止、证据采纳、标签一致性/结束语义/空间引用 | DEEP_STRATEGY_REVIEW 记录：C/D60 结果、§14.154 标签一致性+extra final、§14.155 空间引用事实校验+结束语义 | §14.154 语义已通过 §14.169 进当前 main/branch；§14.155 纯事实校验部分在（`_structured_region_citation_findings` 等），整套结束语义/降级返回未整体采用 | 部分迁移；策略部分放弃/不迁 | 结束语义过保守/强采纳下降历史提醒不要用大反馈强迫改判；当前 P-02/P-08/PC-02~05 仍有新形态冲突 |
| **§14.169–174** 最终校验/调查审计迁移 | 迁移 §14.154 标签一致性与预算、audit 只读；最终 validation payload、local_downgrade/turn_accounting | 当前 main/branch 有 `verdict_validation`、`extra_final_only`、`local_downgrade_audit`、`investigation_audit` | 保留；扩展但未统一 | P-06/P-17/P-20：extra final 不重跑普通检查；审计与运行期双轨 |
| **§14.175–177** 空间包含/compact delivery/scope 修复 | candidate_regions/spatial_relations、compact delivery、主候选/全部候选表述、tokenizer model_visible | 当前 main 保留；`candidate_regions.py`/`spatial_relations.py`/`evidence_tokenizer.py` | 保留；旧 legacy字段与 compact path 部分共存 | 21781/bb29 仍有误读；P-09/P-13/P-15；需要统一 SpaceFacts |
| **§14.178–179** 阈值/实际测量声明优先 | evidence_ledger 规则阈值/实测值语义修复；1002 修复；回放 0 回归 | 当前 main 保留；`EvidenceLedger` 修复；测试 `tests/test_evidence_threshold_citation_14178.py` | 保留 | 9e37 不是阈值，而是 stale status；ledger 无 stale-status finding（P-02/P-15） |
| **§14.180** 主动调查/PIM/长请求实验 | A0/A1 对照（A1 长 user request 77,700 chars/60 samples；§14.180 历史） | 仅评测/分析，不改运行时；当前代码中无 §14.180 运行时开关（long request 来自实验调用/脚本） | 评测产物保留；非运行时代码 | A1 提示更长但准确率/采纳不稳定；不得把实验长请求默认合入；P-18 提示统一需小心 |
| **§14.181** 深判动态状态提示/视觉优先规划顺序 | 当前 branch 的三个 runtime 文件改动：message_builder DEEP_STRUCTURE_A_BLOCK 2,083；parser parse_planning_fields；controller `_state_note` 动态 local_note/calls_allowed、`_deep_local_evidence_note` conditional、`other_local` 动态 | **仅在 `codex/deep-state-visual-order`，未合 main**；A2 60 使用该版本；`fix` tests 2100 passed 历史 | 生效于 branch；相对 main 是增量；未入正式 main | 状态冲突工程上 A2 0/138（有效），但质量退化（总体49→47、局部37→30、FP3→6/真图FP2→5）；剩余 P-02/P-08/P-09/P-10 仍需统一重构；是否合并待审计/后续决策 |
| **§14.182** 完整60图/A2结果与归因 | A2_remaining44 + 60 图三臂、证据采纳/PIM/状态统计、归因 | 分析产物/文档（未改运行时） | 保留作为审计基线 | 退化主因 PIM阴性/过早停/弃权14、正向采纳6、视觉/中低可靠误采纳5、专家 offGT/水印4、强高可靠被自然否定2、双同区仍弃权1等；支持先修工程/提示再 SFT |
| **§14.183** XY/YX离线审计 + PIM 23图复核 | 坐标链路全 YX 一致；9 非歧义自行框 2 hit→交换后显著改善；PIM 23 新增/10 Not→Uncertain；人工审查 HTML | 离线产物/报告（未改运行时） | 保留；作为 P-24/P-23 输入 | MLLM XY 偏置仍需 adapter/提示/测试；PIM 调用价值/返回使用低；9e37 归因 F/H/E（见 §9.1） |

**“已修但反复”的机制总结**：
1. **修复点停留在某个正则/提示块/开关路径**：如 stale post-local 在 §14.113 有修，但新增“无任何/尚未取得”句式绕过；coverage/label conflict 多次补路径却没合并成统一 problem graph。
2. **策略性提示改动副作用被计数为工程修复**：§14.155 结束语义/返回改变强证据采纳与弃权，策略复盘明确建议放弃整套；但纯事实校验保留后，现在又出现跨模块指引冲突（PC-01/02/04）。
3. **只读审计被当成运行时状态**：§14.145 tracker 不接入流程，仍被误认为 Unmeasured/Measured 分离已完成；导致 P-05/P-16。
4. **测试覆盖固定句式/固定案例，而非结构不变量**：9e37 这类模型改写句式不可能靠单测正则穷举；需要状态/契约/结构化断言。
5. **模型能力/视觉/采纳问题被反复用于论证“再加规则”**：44747/55762/0808 等更接近 D 类；需在工程噪声清除后做受控实验/SFT，而非持续在 controller 写自然语言规则。

---

## 10. 建议的统一控制器架构

### 10.1 目标分层与 9 项职责映射

> 目标不是把 `controller.py` 重写成另一个巨型类，而是把“事实/执行/提示/校验/策略/终局/解释”拆成可单测的接口；`controller.run()` 只保留薄编排。所有组件共享一个不可变 `InvestigationState` + 追加式 `EvidenceLedger` + 事件日志。

```text
┌──────────────────────────── Orchestrator（controller.run 薄层）────────────────────────────┐
│  init SessionSpec(PromptSpec/PolicyProfile/CapabilityRegistry) → loop: generate → parse →      │
│  dispatch(ToolExecutor | verdict) → VerdictValidation/LAST CHECK/ReviewAggregator → Halting   │
│  → FinalizationSnapshot → Synthesis → Audit；所有事件写入 TraceRecorder                       │
└───────────────┬───────────────────────┬──────────────────────┬─────────────────────────────┘
                │                       │                      │
      ┌─────────▼────────┐    ┌─────────▼─────────┐    ┌───────▼────────────┐
      │ InvestigationState│◄──►│ EvidenceLedger   │    │ PromptBuilder      │
      │ (唯一事实/状态)    │    │ (raw/append-only)│    │ (mode/policy/xml)  │
      └─────────┬─────────┘    └─────────┬─────────┘    └───────┬────────────┘
                │                        │                      │
      ┌─────────▼─────────┐    ┌─────────▼─────────┐    ┌───────▼────────────┐
      │ ToolExecutor       │    │ VerdictValidation│    │ LAST CHECK         │
      │ (outcome/失败/预算)│    │ (objective 常开)  │    │ (subjective 配置)  │
      └─────────┬─────────┘    └─────────┬─────────┘    └───────┬────────────┘
                │                        │                      │
                └──────────────► ReviewAggregator / FeedbackPlanner ◄──┘
                                         │
                                ┌────────▼────────┐
                                │ HaltingPolicy   │
                                └────────┬────────┘
                                         │
                                ┌────────▼────────┐
                                │ Finalization    │
                                │ Snapshot        │
                                └───┬─────────┬───┘
                            ┌───────▼──┐  ┌───▼────────┐
                            │ Synthesis│  │ Audit      │
                            └──────────┘  └────────────┘
```

| # | 职责 | 唯一输入/输出（建议接口） | 负责/不负责 | 当前对应与迁移 |
|---|---|---|---|---|
| 1 | **Investigation State** | 输入：事件（tool_requested/completed/failed/duplicate/unavailable/budget/skipped、verdict_submitted、review_issued、correction）；输出：`StateSnapshot(revision, session, dims, tool_outcomes, counters, budget, pending_permissions, finalization)` + `state_projection()`。 | 负责：测量状态（Unmeasured/Measured/Unavailable；outcome 细节 signal/no_signal/failed/not_called/duplicate/budget_denied）、evidence 引用、预算/轮次、事件版本；不负责：标签推断、证据数值质量、提示文本、输出改写。`Uncertain` 是 verdict 字段，不是 state status；`no_parseable_conclusion` 是 finalization status。 | `state_machine/investigation_state.py` tracker 升为运行时核心（或 thin adapter）；替换 run 内并行变量；保留旧 snapshot JSON schema 给审计/测试；`_state_note`/`_tool_status` 改读 `state_projection()`。P-05/P-16。 |
| 2 | **Evidence Ledger** | 输入：ToolOutcome + raw expert result/artifacts；输出：append-only `MeasurementRecord`（证据 ID、source/call/capability、raw score/metric、status、scope、region、artifacts、model_visible projection、raw prose）、`DerivedFacts`（候选、空间关系、PIM region check）、`EvidenceSnapshot(revision)`。 | 负责：测量事实/数值/方向/阈值/证据归属/原文保全；不负责：决定标签/生成自然语言结论/静默改原文。`EvidenceRectifier` 降为带版本的“阅读语义 projection”，保留 raw 字段；`EvidenceConsistencyChecker` 输出 consistency flag 不直接充当模型 Uncertain。 | `evidence_chain`/`evidence_tokenizer.py`/`evidence_rectifier.py`/`candidate_regions.py`/`spatial_relations.py` 合并统一 schema；`utils/evidence_ledger.py` 作为查询/校验 API，逐步吸收状态查询；保留既有 token 字段兼容输出。P-19/C-04。 |
| 3 | **Tool Executor** | 输入：`ToolRequest(call_id, bbox?, raw_tag)` + State + Registry + experts；输出：`ToolOutcome(kind=success_signal/success_no_signal/failed/unavailable/duplicate_suppressed/budget_denied, raw_result, token/artifacts, error, timing)` + events。 | 负责：能力解析、权限/重复/预算前置检查、整图调用、异常捕获、artifact 持久化、outcome 分类；不负责：写 prompt/反馈文本、改标签、推导证据结论；不静默跳过不可用（返回 kind）。 | 抽出 `controller.run` 的 call dispatch/execution/artifact 块（约 4040-4815）；`unavailable_tool_calls`/`skipped_duplicate_calls`/`failed_tool_calls` 变成 outcome 事件派生统计；保留 legacy 工具 registry 适配。P-19。 |
| 4 | **Prompt Builder** | 输入：`PromptSpec(mode, served_tools, flags, policy_version, schema_version)` + `StateProjection` + `EvidenceProjection(compact)` + `FeedbackPlan`（初始 user 也由此生成）；输出：system prompt/messages/initial task/image specs、prompt hash 与分段清单。 | 负责：公共规则块+模式策略组合、模式专属初始任务、原图/证据图片布局、结构化状态/证据紧凑渲染、反馈合并；不负责：动态决定校验结果/改标签、隐式 legacy replace（legacy 用显式 LegacyPromptPolicy）。 | 重写 `mllm/message_builder.py` 构建路径；删除 TOOL_ACTIONS/config.SYSTEM_PROMPT/FORENSIC_SYSTEM_PROMPT 默认等；将 deep/fast policy 拆为 `PolicyProfile`；保留 §4.4 语义必要性并用 prompt 快照测试防退化。P-01/P-08/P-10/P-11/P-18。 |
| 5 | **Verdict Validation** | 输入：`VerdictCandidate(raw_output/effective, parsed fields, state_revision, evidence_revision, protocol_mode)`；输出：`Problem[]`（id、class=objective_fact/objective_protocol/objective_schema/subjective_sufficiency/wording、severity、root_cause、evidence_refs、feedback_hint、requires_tool、can_block、owner）；不直接输出新 verdict/report 文本。 | 负责：**常开**协议/格式/schema、标签关系、tool_status/未测/失败/未调用声明、证据 ID/数值/阈值/实际测量值/归属、bbox/候选/空间引用、预算/格式失败、certainty schema；不负责：主观“是否应再测/Uncertain 是否合理”的充分性（交 LAST CHECK）。返回问题不修改模型文本/标签。 | 吸收 `_local_closing_gap` 的客观状态部分、`closing_consistency`/`closing_gap` 的客观引用部分、`EvidenceLedger`/same-region/structured region、`certainty_issues`、label conflict/schema/coverage 客观部分；P-02/P-03/P-04/P-06/P-17。 |
| 6 | **LAST CHECK** | 输入：`ReviewContext(verdict_candidate, state_projection, evidence_snapshot, capabilities, policy_profile)`；输出：`SubjectiveFinding[]`（如 need_local_retest、candidate_needs_exclusion、closing_explanation_needed、coverage_sufficiency） + optional review entries/allowed actions；不负责：改写事实/标签、绕过 objective validation。 | 负责：**可配置主观充分性/策略**（deep `last_check`、fast fixed Real review、candidate policy、coverage substantive、closing consistency 的“是否建议补测”）；可给工具重试机会与建议但模型自主决定；每次按证据/verdict revision 重评，按根因去重。 | 把当前 LC 四类中的主观部分迁入策略模块（`policy_profile.last_check_checks`）；fast Real review 作为 fast profile 的固定策略；客观 measurement claims 移出到 #5；目前 LC 的 review_permission/audit 结构可保留为接口输出。P-03/P-06/P-08/P-17。 |
| 7 | **Halting** | 输入：state counters、action_signature、candidate legality、policy_profile（v3）、budget；输出：`HaltDecision(action=continue|halt, reason, legal_labels, advisory, remaining_budget, allowed_actions_hint)`；无 prompt/标签修改。 | 负责：合法 verdict 终止、非法 label/格式/重复/预算保护、forced closing 判定；不负责：生成结论/修改标签；v1/v2 replay 走独立 legacy adapter。 | `halting_v3.py` 提纯为纯函数；controller v1/v2/HaltingChecker 隔离；删 confidence fallback（P-12/C-05）；预算表集中定义 `BudgetPolicy`。 |
| 8 | **Synthesis** | 输入：不可变 `FinalizationSnapshot` + EvidenceLedger projection + served/failure状态 + image specs；输出：`SynthesisResult(text|empty, status, failure_reason, prompt_hash, preservation checks)`；不写 final_verdict 核心字段。 | 负责：独立自然语言解释、自然化展示、事实优先级声明、冻结/证据 digest 检查、失败显式；不负责重新判定/修改 verdict/report/label/stale reasoning 原样；不应把旧调查文字当权威。 | 保留 `state_machine/synthesis_report.py` 与 `_run_independent_synthesis` 接口与冻结校验；输入改 FinalizationSnapshot；失败策略可选（保留空+失败记录，不伪造）；P-20。 |
| 9 | **Audit** | 输入：append-only `TraceEvent[]`（含 state revisions、prompt/raw/effective/repaired、validation problems、review decisions、finalization snapshot、evidence outcomes）+ registry；输出：investigation/abstention/spatial/evidence audit、SFT trace、report 数据；只读。 | 负责：可信时间线、可复现 replay、指标统计、事后诊断；不负责：运行期控制、通知模型、改 verdict；`InvestigationTracker` 可作为同一状态类的 replay 视图，不再维护第二套分类逻辑。 | 统一 TraceRecorder；`investigation_audit.py`/`abstention_reasons.py`/`spatial_evidence_audit.py` 消费公共 facts API，移除 private controller import；保留 `schema: audit_only` 与旧字段兼容；P-05/P-13/P-14。 |

**共享横切组件**：`ReviewAggregator/FeedbackPlanner`（合并同一 verdict 的 objective+subjective problems 为一次反馈；按 `root_cause + state_revision + verdict_revision + target_refs` 去重；objective 问题不得因历史主观去重而关闭；记录 unresolved/已发次数）；`Finalization`（提交模型原始 verdict/report/reasoning 快照，controller 只加 derived metadata/tool status 独立字段；失败保留 raw+原因）；`BudgetPolicy`（统一 turn/expert/retry/extra final 计数）；`TraceRecorder`（单一事件源）。

### 10.2 设计决策逐条回应要求

1. **客观事实校验独立于 LAST CHECK 开关**：`VerdictValidation` 的 `objective_*` 问题不读取 `last_check`/`candidate_exclusion`；任何模式/轮次（正常、重写、预算、extra final-only）都运行（至少格式/schema/状态声明/证据引用/标签关系/预算）。LAST CHECK 只决定是否运行主观充分性/策略 reviewer，且其问题只作为 feedback/review 建议，不静默改标签/正文。
2. **主观充分性留在可配置 LAST CHECK**：deep `PolicyProfile` 明确列出启用项（candidate_exclusion、coverage substantive、closing consistency、local evidence sufficiency 等）；fast profile 用固定 Real review；可 A/B 关闭某项而不影响客观事实校验，符合历史策略实验需要（E-03/PC-02–04）。
3. **同一 verdict 多问题合并反馈**：`FeedbackPlanner` 从 objective + subjective + label conflict + certainty + ledger defects 收集 `Problem[]`，按优先级（label/事实阻塞→工具状态/引用→覆盖/候选解释→措辞/确定性）合并成一条 `FeedbackPlan`（含合并的保留意见、是否可重试工具、允许动作）。每个 problem 保留来源/编号/是否可自纠/是否 unresolved；模型一轮内收到统一反馈，避免多轮零散重写（P-06）。
4. **主观 review 去重与重评**：主观 finding 去重键建议 `(check_id, root_cause, state_revision, evidence_revision, verdict_revision, target_ids)`；只要新证据/新 verdict/新 revision 就重评；同状态同问题不重复轰炸；最终仍存在且未修的写 `unresolved` 审计，不无限循环；客观问题按客观键（独立于主观去重历史）每次仍有问题就保留在 blocking/feedback，直到修正或预算终止（不因“之前提醒过”而被抑制）。
5. **统一 Investigation State 为单一来源**：prompt state projection、`_tool_status`、coverage/ledger、review permission、synthesis、audit 全部从 `InvestigationState` + `EvidenceLedger` 读；删除各自重算；旧 `evidence_chain` 作为 ledger 的兼容导出/导入（schema adapter），新代码不再直接扫描散列表推断状态。
6. **保留模型自主权**：控制器只做格式/协议修复与结构化 metadata/反馈；不静默改 label/local/certainty/report 正文；`_normalize_measured_tool_status`/report prefix/硬编码 fallback 删除或改为独立 derived 字段；`EvidenceRectifier` 读语义投影保留 raw 不直接伪改原文；`EvidenceConsistencyChecker` 标记而不静默降 support；任何标签纠正都通过反馈让模型重写；extra final-only 只采纳模型合法新输出，失败保留原+失败原因（P-07/P-21/C-06）。
7. **避免无限自然语言正则**：结构化：工具状态/测量声明/evidence id/bbox/数值/阈值/标签/预算/候选/spatial relation 全部走 schema/对象/lookup；自然语言只保留少量高精度、明确 owner 的 residual 检测（如禁用过程声明/无根据互证措辞），且有版本/样例/复盘；模型输出中增加结构化 claims 字段或引用 state revision（若 schema 可行），至少让 stale 声明由结构化差异触发而非枚举句子；9e37 回归集覆盖变体。
8. **fast/deep 共享工程 vs 独立策略**：共享 `InvestigationState`/`EvidenceLedger`/`ToolExecutor`/`ProtocolParser`/`VerdictValidation`/`Finalization`/`TraceRecorder`；独立 `PolicyProfile/PromptSpec`：fast 单 verdict+report、快速单工具说明、fixed Real review、无 deep LAST CHECK/synthesis；deep 联合 schema、LAST CHECK 配置集、certainty、synthesis；共享代码用显式参数/能力查询，禁止隐式默认 prompt 或共享静态字符串 replace 产生 crosstalk（P-18/PC-07）。
9. **分阶段、无强制大重写**：优先做“门面层/事实视图”并保持旧输出 schema/tests/offline replay；先将 `run` 内部调用切到新组件，旧方法作为适配器；每阶段以重放/单测/16→60 控制实验验收；历史 legacy replay（v1/v2、旧 prompt、旧 trace）冻结并在单独目录/入口保留，避免破坏历史可复现性。不要求一次性重写全部 controller。

---

## 11. 迁移映射表（现有函数/规则 → 目标模块）

| 现有代码/符号（行号） | 目标模块 | 处置动作 | 依赖/验收测试 |
|---|---|---|---|
| `ForensicStateMachine.run`（`controller.py:3558-7208`） | Orchestrator + Finalization | **拆分/重写**为薄编排；先原样搬迁逻辑后逐步替换；保留公共 `run` 返回结构 schema | 基线测试全通过；旧 trace 兼容；P-01/P-14 先修 |
| `InvestigationTracker`（`investigation_state.py:189-1060`）、`prompt_state_block`/`replay` | InvestigationState（runtime）+ Audit replay | **迁移**：升为运行期单一状态；旧 tracker 作为 replay/兼容视图；保留 `investigation_state/1` 输出字段 | 状态单测+事件/reconcile 测试；9e37 回放；P-05/P-16 |
| run 内 `evidence_chain`/`measured_sources`/`failed_sources`/`seen_evidence_ids`/`skipped_sources` | InvestigationState + EvidenceLedger + TraceRecorder | **合并**：state 持有 status/outcome，ledger 持有原始测量；保留派生 `evidence_chain` export | 状态不变量测试（measured/failed/disjoint/outcome）；P-05/P-19 |
| `_state_note`（`:8194-8455`）、`_tool_status`（`:8147-8191`）、`_state_line`（`:103-135`） | PromptBuilder state projection + Audit view | **重写/合并**：均由 StateProjection 生成，不再扫描/重算；删 duplicate helpers | prompt snapshot/状态语义断言；A2 trace 对比 state_note 一致率；P-05/P-10 |
| `_closing_consistency_gap`（`:248-338`）、`_closing_gap`（`:209-227`）、`_local_closing_gap`（`:1298-1395`）、`_local_tool_reported_missing`（`:341-359`）、`_LOCAL_MISSING_GENERIC`（`:1570-1576`）、`_candidate_exclusion_gap`/`_candidate_policy_gap`（`:1636-1716`） | VerdictValidation（客观） + LAST CHECK（主观） | **重写/拆分**：工具状态/未测声明/Tampered 无局部定位→Verification objective；need-retest/强候选政策/候选解释→LAST CHECK subjective；删窄 regex 主逻辑（仅留明确 residual） | 9e37 原句+变体必被抓；主观关闭不影响客观；P-02/P-03/P-17 |
| `_closing_gap` 中 `_cited_untried_experts`（`:156-206`） | VerdictValidation（客观引用）或 LAST CHECK（建议） | **拆分**：文本引用未试工具是客观状态声明（常开）；是否建议补测/返回由 LAST CHECK 策略决定 | 文本/状态测试；fast/deep 单测；P-06 |
| `coverage_issues`/`_coverage_issues_overall`/`actionable_coverage`/`coverage_note/final_note`（`coverage.py:155-720`） | VerdictValidation（客观/标签/措辞规则）+ LAST CHECK（充分性 policy） | **拆分/合并**：标签关系、能力未测等客观 code 常开；主观覆盖充分性 code 进 LAST CHECK profile；措辞规则独立 residual/owner；统一 issue id/术语 | 规则表测试；A2 60 离线回放差异说明；P-03/P-08/P-17 |
| `certainty_issues/certainty_note`（`certainty.py:36-62`） | VerdictValidation（schema）+ FeedbackPlanner | **迁移**：保留语义，合并反馈；不改值 | certainty 单测；label conflict 合并路径；P-06 |
| `_local_tampered_overall_conflict`/`_final_validation_feedback`/`_validation_other_review_entries`（`:1020-1120`） | VerdictValidation（标签规则）+ FeedbackPlanner | **合并**：label conflict 成为 objective rule（deep local），反馈由 planner 合并 other/certainty；去掉重复 coverage 路径 | 冲突三例回归+unit；P-06/E-02 |
| `EvidenceLedger.from_session/findings/correction_note`（`evidence_ledger.py:1107-2095`） | EvidenceLedger + VerdictValidation（objective） | **保留并扩展**：接统一 State/Ledger API；增加测量状态 claim 校验；纠正只返回 feedback，采纳受 P-04 约束 | 阈值回归 1002 + 9e37 stale 新测；P-02/P-04/E-01 |
| `_same_region_citation_findings`/`_structured_region_citation_findings`/correction（`:1980-2692`）、`_candidate_snapshots` 等 | EvidenceFacts/SpaceFacts + VerdictValidation | **迁移/合并**：共享纯函数；删除 controller/audit 重复；见下 | 空间/引用规则单测；21781/bb29 fixture；P-09/P-13 |
| `_pim_region_check`（`:417-725`）、`_spatial_relation_note_hint`（`:728-971`）、`candidate_regions.build_candidates_with_spatial`、`spatial_relations.py`、`spatial_evidence_audit.py`、`synthesis_report._collect_candidates/_collect_spatial_relations/_format_pim_check_natural` | EvidenceFacts/SpaceFacts（single pure module） | **合并**：一套几何/候选/关系/紧凑渲染数据源；legacy field 适配层，供旧 trace 读；输出带 relation 类型/IoU/coverage/方向/来源/current_expert 的结构 | 几何随机/边界单测；稳定 ID 测试；PIM compact 输出快照；P-09/P-13 |
| `EvidenceTokenizer`（`evidence_tokenizer.py:255-1208`）、`EvidenceRectifier`（`evidence_rectifier.py`）、`EvidenceConsistencyChecker`（`evidence_consistency.py`） | EvidenceLedger projection + validators | **保留+改造**：token/model_visible raw 分离；rectifier 结果标 projection_version 不改 raw prose；consistency 输出 flag/event，不静默改 support；model_visible 由统一 SpaceFacts/Policy 读 | token fixture 测试；raw/effective 引用一致性；P-07/P-19/P-21 |
| `Tool Request` dispatch/execution/artifact block（`:4040-4815`） | ToolExecutor + InvestigationState + EvidenceLedger | **拆分迁移**：抽出 outcome，权限/重复/预算集中，异常→failed outcome，artifact→ledger；保留 execution order/counters | ToolExecutor 单测（unavailable/duplicate/failed/no-signal/budget）；P-19 |
| `message_builder` constants + `build_forensic_prompt`（`:52-927`）、`build_messages`（`:1049-1112`）、`restore_fast_prompt`、`legacy_fast_policy.py` | PromptBuilder + PromptSpec + legacy frozen adapter | **重写/清理**：删除死常量/默认；mode 策略显式；initial user/task 与 mode 同源；保留旧 prompt 仅在 legacy fixture 测试；初始任务/原图每轮保留策略验证成本 | prompt snapshot/hash tests；fast/deep crosstalk tests；P-01/P-08/P-10/P-11/P-18 |
| `Parser` 方法（`utils/parser.py:157-897`） | ProtocolParser + schema/claim extractor | **保留为主**：仅加统一 protocol_mode/schema 版本/结构化 claims 支持（若设计），不负责语义标签；repair 记录统一 | parser/repair/diagnose 回归；E-04 |
| halting v3（`halting_v3.py`）、v1/v2/`HaltingChecker`/`MODEL_CONFIDENCE_FALLBACK`/controller legacy branches | HaltingPolicy + legacy replay adapters | **提纯/隔离**：v3 纯函数；旧策略迁移 frozen；删 confidence fallback；统一 BudgetPolicy | halting 单测/预算边界；P-12/P-20 |
| `_review_permission_decision`（`:2704-2768`）/review entries/audit（`:2974-3330` 等） | LAST CHECK/ReviewPlanner + PolicyProfile | **简化**：权限表集中定义（normal/final 允许动作）；保留 review audit schema；与 FeedbackPlanner 对接 | 权限/拒绝/重试测试；review audit schema 兼容；P-06/P-17 |
| `_request_conclusion`/`_conclusion_note`/forced/fallback/extra final（`:5890-6120,6380-6800,8471-8557`） | Finalization + Halting + FeedbackPlanner | **迁移**：`FinalizationSnapshot`，纠正只采纳合法新输出；extra final 受同一客观校验重验；失败保留 raw+原因；删硬编码报告 | 标签冲突/预算边界/纠错失败/extra final 测试；P-04/P-07/P-20/E-02 |
| `_normalize_measured_tool_status`/report prefix/fallback（`:1547-1561,6202-6214,6630-6645`） | ReportRenderer/Trace metadata（非校验） | **删除改写/重写**：raw report 保留；tool_status 独立结构化字段（或明确标注 controller prefix）；fallback 不生成叙事 | raw preservation 测试；报告字段 schema；P-07/P-21 |
| `synthesis_report.prepare_independent_synthesis`（`:802-1701`）、`_run_independent_synthesis`（`controller.py:7935-8145`） | Synthesis（read-only snapshot consumer） | **保留/迁移**：输入 FinalizationSnapshot；冻结/证据 digest；失败显式；自然化仅展示；去旧调查权威化 | synthesis 单测/失败隔离/冻结字段断言；P-20/E-05 |
| `investigation_audit.build_*`（`:514-1266`）、`abstention_reasons.py`、`spatial_evidence_audit.py`、`bbox_review.py`、`joint_verdict.py` | Audit + shared schema utilities | **迁移消费公共 facts/state**；`joint_verdict`/`bbox_review` 保留为 schema utilities；audit 不 import controller private；旧输出字段兼容 | audit schema/旧 trace 回放测试；P-05/P-13 |
| `logger.py` conversation/model_log 与 controller/model_calls | TraceRecorder + SFT/audit adapters | **合并**：单一事件日志；保存 raw/effective/prompt hash/state revision/mutations；SFT schema 兼容适配 | trace 一致性测试（prompt 实际内容 vs conversation）；P-01/P-14 |
| `config.SYSTEM_PROMPT`/`TOOL_ACTIONS`/`TOOL_MEASURES` 死条目/`FORENSIC_SYSTEM_PROMPT` 旧默认/`TOOL_READ_NOTES={}`/旧 `PROMPT_MID`/`TOOL_ORDER` 6 工具默认/`fast_real_guard` 误导注释 | 删除/legacy frozen | **删除/标注 deprecated**；不改历史 trace/旧 fixture | grep/import 检查；legacy tests explicit；P-11/P-12 |

---

## 12. 分阶段实施计划与验收标准（建议；待用户审核后另行开分支实施）

> 本轮只提交审计文档与计划记录，**不实施以下代码修改**；实施时每一步单独 commit、可回滚，先测试后 A/B。以下阶段仅作建议路线，不要求一次性大重写。

### 12.1 阶段划分

**Phase 0：基线与特征化（不改行为）**
- 固化现有行为基线：A0/A1/A2 trace/统计、prompt snapshot 与 hash、9e37/44747/55762/3aac/0824/0808/1002/21781/bb29/duck 回归 fixtures；编写“实际 prompt 含首轮任务/原图”“raw report 未被改”“state/trace 一致”等失败测试（先红后绿）。
- 输出接口/事件 schema 草案（InvestigationState/EvidenceLedger/Problem/FeedbackPlan/FinalizationSnapshot），复用现有 `investigation_state` JSON 字段兼容。
- 验收：不改变运行行为；既有测试（§14.181 记录 2100 passed，6 skipped）仍通过；新增回归测试能准确复现 P-01/P-02/P-04/P-07 的代码级失败（预期先在现码红）；prompt/hash 差异有清单。

**Phase 1：最小止血（低风险、高收益，先解除核心事实错误）**
1. **P-01/P-14 会话上下文与 trace 单一来源**：controller 初始化采用 mode 同源 initial task；确保后续每轮包含任务与原图/明确视觉锚点（用成本受控策略并测量 token 增量）；logger/model_calls/conversation 一致性。  
   验收：首轮及后续 prompt 均含正确 task+原图（或明确受控策略）；fast 首轮不是 deep 默认；trace 的 `prompt_text` 与 event log 相符；单测+一条真实模型冒烟（经批准后才跑）。
2. **P-02/P-03 objective state check 常开 + P-07 停止静默改自然语言 + P-04 纠正采纳保护**：先用 `EvidenceStateView`（包裹现状 evidence_chain/measured/failed，后续被 InvestigationState 替换）生成结构化状态声明检查；9e37 原句和 10 个变体必须产生确定 feedback；report raw 保留，`tool_status` 独立 metadata；evidence correction 仅在新输出通过格式/事实校验时替换，否则保留原+failed。  
   验收：9e37 回归被检出且一条反馈让模型自纠（离线 mock/回放）；报告/推理 raw 不丢；纠正失败不丢合法标签；last_check=False 下客观 stale 检查仍工作；所有已测工具误写未测句被检测。
3. **P-06 基本门控/合并修复 + P-08 核心提示冲突消除**：统一 turn/expert budget 表（修 coverage 无 expert cap、local_closing<= / 其他< 不一致）；label conflict/coverage/certainty/ledger 问题合并为一次 feedback（可先保守仅合并同 verdict 的确定性组）；修正“相互印证/互证/直接结案/单专家/可见痕迹”冲突口径，保留 §4.4 语义红线；不删必要规则。  
   验收：同一 verdict 多问题只发一条 feedback；9e37/0808/44747 相关 prompt 规则不再互相矛盾；§14.181 状态一致性测试不回归；prompt snapshot/长度记录；单元测试覆盖预算边界。
4. **P-11 立即清理死代码/默认**：删 config.SYSTEM_PROMPT 导入/旧默认 prompt/TOOL_ACTIONS/空 READ_NOTES；build_messages 强制显式 system_prompt/mode；旧 legacy 测试显式引用 frozen prompt fixture。  
   验收：grep 无死引用；prompt 构建唯一入口；legacy 测试通过；真实 run system_prompt hash 与预期一致。

**Phase 2：统一状态/证据/校验架构（P-05/P-09/P-10/P-16/P-17/P-18/P-19）**
- 把 `InvestigationTracker`/run 状态合并为运行期 `InvestigationState`，EvidenceLedger 接入 raw/append-only，删除 `measured_sources`/`_state_note`/`_tool_status` 多处独立重算；`_state_note` 由 `StateProjection` 生成；ToolExecutor outcome 化；SpaceFacts 合并候选/空间/compact/pim check 为单模块；PromptBuilder 单源生成 mode system/initial/evidence compact/feedback，压缩重复政策（目标：在保留语义断言前提下减少系统提示与 local note 重复≥可测量比例，具体阈值由 A/B 设定）；LAST CHECK 变成 `PolicyProfile` 主观审查器，objective validation 常开；ReviewAggregator/FeedbackPlanner 统一去重/合并/重评。
- 验收：状态/ledger 不变量单测（无并行源）；A2 60 离线 replay 能重放且状态/tool_status 与现 trace 差异逐项解释（若行为有意变化则记录）；9e37 必检；新证据触发 revision 重评；同根因不重复反馈；客观检查不受 last_check/去重影响；fast/deep 隔离测试；prompt snapshot/成本统计记录；既有 2100+新测试全绿。

**Phase 3：终局/合成/审计与自动权契约（P-12/P-20/P-21/P-13/P-15）**
- FinalizationSnapshot 冻结 + ReportRenderer 不修改 raw、不伪造 fallback；extra final-only 走同一客观校验重验；Synthesis/audit 只读统一 snapshot/event log；删/隔离 legacy halting v1/v2、旧 confidence、旧 restore_fast_prompt 隐式改写；审计模块去 controller private import；剩余 regex 建立 owner/精度/测试清单并尽量结构化。
- 验收：所有 mutation 点有审计日志/分类；冻结字段/证据 digest 检查通过；failed synthesis 明确不伪造；旧 trace schema 兼容；audit 从 event log 重建与 runtime state 一致；legacy replay 独立通过。

**Phase 4：坐标、Unmeasured 语义与模型能力优化（P-22/P-23/P-24/P-25）**
- **坐标（P-24）**：输入契约/提示示例/解析与 adapter 校验（如 YX 明确标签/转换）、离线 19 框复测、固定其余变量的 16→60 控制实验；坐标修复前冻结 prompt/state 版本，避免与 Phase 1/2 混淆。
- **Unmeasured 分离落地**：Phase 2 状态模型已提供 Unmeasured/Measured/Unavailable/Failed/Not-called/No-signal 与 Uncertain 独立枚举；在提示、schema、报告和审计中显式映射；用 §14.183 10 张 PIM 弃权与 9e37 验证语义一致性；不得用自然语言 regex 替代状态对象。
- **证据采纳/PIM/弃权优化（P-22/P-23/P-25）**：工程噪声/提示冲突/坐标基线稳定后，单因素实验（强 TruFor/PIM 采纳、同区/独立/请求区、阴性/弃权、水印/自然结构反证），再建新 200 跨域 hold-out SFT；不要用控制器硬规则替代模型判断，不以原 60/200 训练混测。
- 验收：坐标指标（交换前后 GT IoU/hit、非歧义框命中）改善且不损其他；Unmeasured/Uncertain/失败在 prompt/报告/审计一致（统计冲突=0 目标）；证据采纳/F1/FP/弃权有受控提升且无过度弃权；SFT 在独立 holdout 上验证，工程/提示版本冻结可追溯。

### 12.2 实施顺序、可并行项与依赖

**顺序（严格依赖）**：  
`Phase 0 基线/回归` → `Phase 1.1 P-01/P-14/P-11` → `Phase 1.2 P-02/P-03/P-04/P-07` → `Phase 1.3 P-06/P-08` → `Phase 2 P-05/P-16/P-17/P-18/P-19/P-09/P-10` → `Phase 3 P-20/P-21/P-12/P-13/P-15` → `Phase 4 P-24 坐标 → Unmeasured 语义落地 → P-22/P-23/P-25 采纳/SFT`。  
理由：P-01/P-14 不改，后续无法判断模型是否看到正确上下文；P-02/P-07/P-04 不改，审计/SFT 数据含静默改写/旧状态；P-08/P-10 提示清理需在统一状态/validator 前/同步做，否则双重文档；P-09/P-18 影响投递/提示，是证据采纳实验前提；P-24 坐标修复若在提示/状态重构中间做会被其他变量混淆，需冻结基线后独立做。

**可同时进行（并行工作流，避免同文件冲突）**：
- **A 轨（安全修正/上下文）**：P-01+P-14+P-11（`controller.py`/`message_builder.py`/`logger.py`/`qwen_client.py`）与 P-07 的 raw 报告保留接口可同一小步；单独 commit。
- **B 轨（事实校验/账本接口）**：P-02/P-03/P-04 的 `EvidenceStateView`/objective validator/ledger 扩展与测试；可基于当前 evidence_chain 不等待完整 InvestigationState（先 façade，随后合并进 Phase 2）。
- **C 轨（纯模块/几何/空间）**：P-09 SpaceFacts 纯函数与单测、P-13 audit 公共 API、P-24 离线坐标分析/adapter 设计（不改 controller 主流程），可与 A/B 并行开发、最后集成。
- **D 轨（提示词文档/回归资产）**：P-08/P-10 规则清单/术语表、prompt snapshot、9e37/1002/44747 等 fixture、审计报告模板可与 A/B 并行准备；实际 prompt 合并到 Phase 1.3/2 避免频繁变更 hash。
- **不要并行**：多个分支同时改 `state_machine/controller.py` 主循环/`message_builder.py` 主构建路径；Phase 2 状态架构与 Phase 4 模型实验不能同时启动（否则归因污染）。

### 12.3 三个前置依赖问题的直接回答

1. **哪些修改先于 XY/YX 修复（P-24）？**  
   先完成/冻结：**P-01（真实模型每轮任务与原图上下文正确）**、**P-07（不再静默改 report/原始模型输出可追溯）**、**P-14（trace 真值一致，能准确测量模型 bbox）**、**P-18/P-11（提示来源单一、去除隐式默认/旧 fast/deep crosstalk）**、**P-16/P-17 的状态/校验基础（至少 StateProjection/objective validation façade）**，并保证坐标修复实验时其他 prompt/state 变量冻结。否则 XY 交换效果会被“模型没看到原图/提示串线/报告被改/trace 不一致”混淆。坐标工作本身可先做离线分析/纯 adapter 测试（不碰运行流程）。

2. **哪些修改先于 Unmeasured 分离？**  
   必须先有 **P-05/P-16 统一 InvestigationState（运行期）**、**P-19 ToolOutcome/outcome 分类**、**P-01/P-14 上下文与 trace 单一来源**、**P-18 提示/字段 schema（mode 同源）**；P-02 的 stale 声明校验与 P-03 的客观层常开应作为同一状态模型的消费者先/同批落地。否则 Unmeasured/Measured/Unavailable 仍只是审计 tracker 的字符串，无法在提示/检查/报告中作为结构事实传播，“分离”会退化为更多自然语言规则。

3. **哪些修改先于证据采纳优化（P-22/P-23 及 SFT）？**  
   先完成 **P-01/P-14/P-07（模型真实上下文、可追溯原始输出）**、**P-02/P-03/P-04（状态/事实校验与纠正不丢结果）**、**P-06（统一反馈/预算/去重）**、**P-08/P-10/P-18（提示冲突/重复清理）**、**P-09（候选/空间/PIM 投递结构）**、**P-16/P-17（统一状态/校验）**、以及 **P-24 坐标基线修复/至少冻结**。否则优化证据采纳会把工程噪声（旧状态、缺失原图、提示相反、错误坐标）当作模型能力问题学习；§14.182/183 的退化归因也已显示 PIM 阴性/弃权/视觉错误与工程链路耦合，需先降噪再单因素实验/SFT。

---

## 13. 最终七问直答（与正文对应）

1. **确认的代码冲突/失效/死逻辑**：P-01 首轮后原图/任务丢失+fast 收到 deep 默认任务；P-02 stale “未测量”声明无结构化校验且 9e37 漏检；P-03 客观事实检查被 LAST CHECK/mode 拆分；P-04 evidence_check 纠正失败覆盖合法终稿；P-06 检查门控/预算/去重/多次反馈不对称；P-07 report 静默改写/前缀/硬编码兜底；P-08 提示词相反规则（相互印证/直接结案/单专家/可见痕迹/PIM）；P-09 PIM compact/legacy 空间语义丢失；B 类 P-10–P-15 重复/死常量/旧 halting/审计私有依赖/日志双源/正则累积（详见 §1.2、§8）。
2. **已修复但反复出现的历史问题**：§14.113–115 stale post-local 结论声明→9e37 以新句式复现；§14.154/169 标签一致性/预算→多路径反馈/extra final 校验不全；§14.155 空间引用事实修复→21781/bb29 及 PIM 23 图误读仍在；§14.175–177 空间/紧凑投递→P-09 的 legacy/compact 语义仍在；§14.145 tracker 被当成运行时状态，实际仅审计；§14.178–179 阈值/实际测量声明已修（1002 未复现），但不覆盖 stale 状态声明；§14.146 三阶段已放弃；§14.181 动态状态/规划顺序工程有效（A2 state conflict 0/138）但整体质量退化，未解决核心状态/提示冲突。
3. **LAST CHECK 外检查数量与合理/应统一**：约 15 类在外部、5 类在内部（详见 §6.4）。合理外置：格式/协议、client retry/controller repair、fast 固定 Real 复核、最终标签冲突、certainty schema、EvidenceLedger 数值/引用、强制/extra final、synthesis/audit；应统一：stale/measurement 状态声明（常开 objective）、coverage 两阶段/标签冲突重叠、closing_gap/consistency/coverage 未测工具重叠、certainty 合并、纠正后受影响校验重跑、报告改写从校验剥离。
4. **控制器是否过度干预**：不改变 auth label 的红线总体守住（模型输出是最终标签来源；extra final 只接受模型合法输出）；但存在越界风险/事实上的过度干预：静默改 report/token 自然语言（P-07、rectifier/consistency）、反馈中较强制标签措辞（P-08/E-03）、隐藏的 client 重试/额外 correction 轮/权限限制（P-06/P-14）。应保留“只返回反馈自纠、原始输出留痕、标签不静默改”，清理所有 prose/metadata 混写。
5. **模块保留/删除/合并/重构**：**保留/增强**：EvidenceLedger、Parser 结构修复、capability registry、halting_v3 提纯、certainty/joint/bbox schema、synthesis 只读冻结、审计 schema；**删除或冻结 legacy**：TOOL_ACTIONS/config.SYSTEM_PROMPT/旧默认 prompt/空 TOOL_READ_NOTES/旧 PROMPT_MID 拼接、halting v1/v2/confidence fallback、隐式 restore_fast_prompt（保留显式 legacy replay）；**合并**：tracker→运行期 InvestigationState、并行状态计算→单一 state projection、candidate/spatial/audit/synthesis 几何→SpaceFacts、多检查→ValidationPipeline/ReviewAggregator、日志→TraceRecorder；**重构/拆分**：controller.py 巨型类拆为 Orchestrator+各组件、PromptBuilder 单源、FinalizationSnapshot、EvidenceOutcome/ToolExecutor。
6. **实施顺序与可同时做**：Phase 0 回归/接口 → Phase 1 P-01/P-14/P-11 → P-02/P-03/P-04/P-07 → P-06/P-08 → Phase 2 P-05/P-16/P-17/P-18/P-19/P-09/P-10 → Phase 3 P-20/P-21/P-12/P-13/P-15 → Phase 4 P-24 坐标→Unmeasured 落地→P-22/P-23/P-25 采纳/SFT。可并行：A 会话/上下文与 trace（P-01/P-14/P-11），B 事实校验/账本 façade（P-02/P-03/P-04/P-07），C 纯几何/SpaceFacts/坐标离线（P-09/P-13/P-24 预研），D 规则清单/prompt snapshot/回归 fixtures；不要并行改 controller 主循环或同时起模型实验。详见 §12。
7. **三个前置关系**：见 §12.3：XY/YX 前需 P-01/P-07/P-14/P-18/P-16–17 基线冻结；Unmeasured 分离前需 P-05/P-16/P-19/P-01/P-14/P-18/P-02/P-03；证据采纳优化前需 P-01/P-14/P-07/P-02/P-03/P-04/P-06/P-08/P-10/P-18/P-09/P-16/P-17 + P-24 坐标基线。核心一句：先把“模型看到正确上下文、状态单一权威、客观校验常开、反馈合并、原始输出不失真”做对，再做坐标、Unmeasured 语义整理、证据采纳与 SFT。

---

## 14. §14.185 修复注记：P-01 / P-14 实际处理情况与剩余问题

> 分支 `codex/fix-original-image-context`（从 `origin/main` `7a353523` 新建，不继承 §14.180–§14.183 实验性提示/运行时）；代码/测试提交 `546b18d2`；完整实验报告见 `sft_data/original_image_context_14185_20261223/REPORT_14185.md`。

### 14.1 P-01（已处理）

- **实际修复**：
  1. 新增 `mllm/initial_context.py` 唯一初始用户消息入口：`build_initial_user_message(request_mode)` 返回 `<image>\n<task>`；深判任务逐字采用 A0 首轮真实收到的 63 字符任务（`DEEP_INITIAL_TASK`），快判任务采用现有 58 字符快判句（`FAST_INITIAL_TASK`）；系统提示 `build_forensic_prompt` 未改（deep 44,569 chars/sha16 `8270f418371e3fea`，fast 27,754 `7d4bfa117fab7a84`）。
  2. `controller.run()` 以该消息初始化 `conversation=[initial_user_message]` 并贯穿整个会话；`utils/logger.init_sft_session` 使用同一构造器/消息，`finalize_sft(conversation=conversation)` 把 controller 会话作为 trace `conversations` 唯一来源。
  3. `mllm/message_builder.build_messages_with_audit` 只在第一条 user 消息附带原图（每轮仅一次，不附到 assistant/后续证据轮）；专家 `image_paths` 按原顺序与 4 张上限继续投递；`build_messages` 保留兼容返回；原图/附件加载失败显式进入 `load_failures`；匿名可见路径机制不变；`with_image_marker()` 只标记首个 user，不再标记 assistant/first-only history。
  4. `request_mode` 经 `main.py`、`QwenVLClient/Qwen3VLClient/VLLMHttpQwen3VLClient/SessionQwen3VLClient` 传递；默认快判/深判任务与系统提示一致。
- **验证**：新增 `tests/test_original_image_context_14185.py` 16 项覆盖首轮唯一原图/任务、PROBE 后续轮、TruFor 角色归属、TruFor+PIM 顺序、LAST CHECK/格式纠错/强制结案/extra final-only、快/深任务、logger/controller/模型输入一致、串行/vLLM/SharedBackend 结构、并发隔离、无路径/标签泄露、原图加载失败、历史 A0/A2 风格前后对照与独立 synthesis 原图；全量 pytest **2108 passed, 6 skipped, 2 warnings**；历史 A2_16/A2_60 重放验证 16/16、60/60 恢复初始任务+唯一原图。**A0/A1 16 图同环境对照**：A1 72/72 attempt 初始任务+原图、0 重复/0 加载失败、153 附件 evidence_id/角色归属正确、0 跨会话/渲染/记录一致性违规；16/16 首轮 prompt 及输出与 A0 逐字相同；总体正确率 A0/A1 均 13/16（81.25%），但**局部正确 7→6/16、TP 4→2、Recall 0.50→0.25、F1 0.571→0.333、新增 0824 Real→Fake/Tampered FP**；按用户门禁（局部明显退化）停止，**未运行 remaining44/完整60**，详见 `REPORT_14185.md` §5–§7。
- **保留未动**：PROBE/TruFor/PIM、阈值/权重、候选/空间/视觉包、FIRST LOOK/LAST CHECK 默认、标签一致性、证据引用校验、预算、独立 synthesis、串行/vLLM 配置、鉴伪策略。

### 14.2 P-14（已处理/部分设计边界）

- **实际修复**：controller 所有持久轮次（初始 user、assistant、证据/状态/LAST CHECK 反馈、格式纠正、强制结案、extra final-only）进入同一 `conversation` 并完整写入 trace；每个真实模型调用/attempt 的 `model_calls[].context_audit`（`build_context_audit`）记录 model_turn/attempt/protocol_mode/request_mode、initial_task_present/matches_mode、original_image{loaded,count,message_index,history_turn,error}、original_occurrences、expert_attachments[{role,source,call_id,evidence_id,evidence_turn,model_turn,message_index,history_turn,visible_path}]、expert_attachment_count、images_total/image_roles/image_order、message_roles/messages_len、prompt_sha256/chars、input_tokens/image_tokens/pil_images_attached、temporary_feedback 列表；`model_log.context_audit_summary` 汇总检查；`prompt_text` 保留每次 attempt 实际发送模板（含临时格式纠正）；trace/records 字段保持兼容；历史 trace 未回写。
- **边界/剩余**：client 内部临时格式纠正（最多 2 次）仍只存在于当次 `generate` 的 `messages` 与 `model_calls[].context_audit.temporary_feedback`/`prompt_text` 中，**不回写** controller 持久 conversation/logger conversations（保持模型真实重试语义；可由 model_calls 完整还原）；独立 synthesis 仍使用自身冻结的独立构造（已验证原图第一张存在，未改逻辑）；`context_audit` 仅记录安全元数据/匿名可见路径，不复制原图数据。

### 14.3 仍未处理（§14.184 其他问题，明确不在本轮范围）

- **P-02/P-03/P-04/P-07**：stale “已测写成未测”结构化校验（9e37）、客观校验常开、evidence_check 纠正失败回滚、report 静默改写/前缀仍留；本轮只修上下文，未改规则/反馈/输出改写。
- **P-05/P-16/P-17/P-18/P-19/P-20/P-21**：InvestigationTracker 运行期接入、统一状态/ValidationPipeline/FeedbackPlanner、PromptBuilder 重构、SpaceFacts/ToolOutcome、FinalizationSnapshot、自主权 contract 均留待后续。
- **P-08/P-09/P-10/P-12/P-13/P-15**：提示词冲突/重复、PIM compact 语义、旧 halting/legacy、审计私有依赖与自然语言 regex 未改。
- **P-22–P-25**：模型证据采纳/视觉判断/弃权/PIM 服务与 XY/YX 坐标问题仅由本轮 A0/A1 16 图对照观察：总体持平但局部 TP/F1/IoU 明显下降（55762、026 edited TP→Uncertain；0824 Real→Fake/Tampered 新 FP；51724 authentic FP→Uncertain；024/026 original 由 Uncertain→Not tampered 正确），不以规则替代模型判断；详见 `REPORT_14185.md` §5–§7；remaining44/完整60 未运行（门禁停止），非本轮其他审计问题未处理。

## 15. §14.187 正式合并与 P-01/P-14 状态更新（2026-12-23，main）

- **合并记录**：正式 main 合并前 `7a353523`；`codex/fix-original-image-context` 分支最新提交 `9c6743c5`（运行时修复提交 `546b18d2`）；使用 `git merge --no-ff` 生成合并提交 **`0cc939c1`**（`merge(plan-14.187): preserve original image and initial task across multi-turn inference`，父提交 `7a353523` + `9c6743c5`）；保留实验分支及历史提交；未创建 PR；后续文档提交位于 main 上并推送。验证记录见 `plan.md §14.187`、`KNOWN_ISSUES.md §AV`、`sft_data/original_image_context_14185_20261223/REPORT_14185.md`/`REPORT_14186.md`/`workbench_14186.html`。
- **P-01（多轮推理中原始图像和初始用户任务丢失）—状态：已解决，正式纳入 main 基线**：
  - 修复提交 `546b18d2` 通过 `mllm/initial_context.py` 唯一初始消息构造入口区分 deep（63字符，逐字采用 A0 首轮任务）与 fast（58字符）任务，controller conversation 从首轮起持久保存初始 user，`build_messages_with_audit` 仅在第一 user 附原图一次、专家附件按证据轮次保持顺序≤4、加载失败显式记录；`with_image_marker` 只标记首个 user。
  - 全量测试 **2108 passed, 6 skipped, 2 warnings**；历史 A2_16/A2_60 重建恢复16/16、60/60。
  - §14.186 完整60图验收：A1 **281/281 attempt** 保留任务+唯一原图（221/221 follow-up保留、0重复/0加载失败/601附件归属0违规），60/60首轮prompt与输出同A0逐字一致、首轮input/visual tokens全等，首次差异均call2；A0对照233/233 follow-up丢失；A1正式深判Base 60图参考 overall **50/60**、local **38/60**、both **36/60**（A0→A1 详见 `plan.md §14.187`）。
- **P-14（双 conversation/日志源与 trace 真值歧义）—状态：已解决并保留设计边界**：
  - 修复提交 `546b18d2`：controller 全部持久轮次（初始user、assistant、证据/状态/LAST CHECK/格式纠正/强制结案/extra final-only）写入同一 conversation；`finalize_sft(conversation=...)` 以 controller 会话为 trace `conversations` 唯一来源；每个 model_call attempt 记录 `context_audit`（任务、原图count/position、专家附件角色/evidence_id/evidence_turn、images_total/order、message_roles/len、prompt hash/chars、tokens、temporary_feedback），汇总 `context_audit_summary`；A1 full60 `validation_integrity_A1_60`/`validation_prompt_render_A1_60` 均0违规、trace `model_calls` 与 records 60/60一致。
  - 边界：client 内部临时格式纠正仍只在当次 prompt_text + temporary_feedback（可还原，不反写 controller conversation）；独立 synthesis 保持自身冻结构造；`context_audit` 仅安全元数据/匿名可见路径、不复制原图。
- **仍未处理（不在 §14.187 合并范围）**：P-02/P-03/P-04/P-07 测量事实/状态断言/客观校验常开/纠正失败回滚/报告改写风险；P-05/P-16–P-21 统一 investigation state、ValidationPipeline/FeedbackPlanner、PromptBuilder、FinalizationSnapshot/自主权 contract；P-08/P-09/P-10/P-11/P-12/P-13/P-15/PC-07 提示词冲突重复/旧 halting/legacy/审计私有依赖/坐标/服务；P-22–P-25 模型证据采纳/视觉/弃权/PIM融合/XY-YX（full60实测：strong onGT采纳6/7、midlow onGT采纳1/5、18编辑图9正确定位/6专家定位未采纳/3专家未定位、41587强证据自然解释否决、0824新FP、AutoSplice局部下降、PIM无净收益、63067 stale未测陈述）；快判完整真实运行回归尚未开展（仅工程测试覆盖，不将深判结果外推快判）。后续路线见 `plan.md §14.187-4` 与 `KNOWN_ISSUES.md §AV`。

---

## 16. §14.188 统一调查态运行期接入状态更新（2026-12-23，分支 `codex/unified-investigation-state`）

- **基线/范围**：从 `origin/main` `fbe1c65b`（§14.187）新建 `codex/unified-investigation-state`；未合并 main；无 GPU/MLLM/专家评测、无 SFT、无策略/阈值/提示词/裁决 schema 改动；历史 trace/records 未回写。详见 `sft_data/unified_investigation_state_14188_20261223/REPORT_14188.md`、`plan.md §14.188`、`KNOWN_ISSUES.md §AW`。
- **已解决（state-source 层）**：
  - **P-05/P-16（运行期统一测量状态源，部分解决）**：`InvestigationTracker` 每会话创建并接入真实事件（成功/失败/重复跳过/请求未执行/预算/正常/强制/extra final-only），事件带 seq/执行上下文/`measurement_counted`；`_state_note`、`_tool_status`、LAST CHECK/closing（coverage/local_closing/closing_gap/candidate_exclusion）读取同一 snapshot/派生视图；`measured_sources`/`failed_sources` 改为兼容派生视图并由 tracker sync；冻结最终 snapshot 供 `_tool_status`、独立 synthesis（`prepare_independent_synthesis(investigation_state=...)`）和 `build_session_investigation_audit(runtime_investigation_state=...)` 使用；每轮/最终快照 + `investigation_state_runtime` 写入 trace metadata；离线 `investigation_audit` 共享 tracker transition 记录 duplicate/request/termination 并计算 `runtime_vs_offline_consistency`。
  - **状态/裁决语义分离**：`Unmeasured`/`Measured`/`Unavailable` 仅客观测量进度（`evidence_sufficiency=unknown`，不推断充分性/不强制调用/不禁止结案）；最终裁决 schema 不变；预算受限（`blocking_reason=budget_exhausted`/`budget_limited=true`）与工具不可用/全失败（`unavailable_reason`）区分；失败/重复/请求未执行不增加测量，已测证据在其他专家失败/重复/预算后保留。
  - **状态注记矛盾修复**：旧 note 对 local 未测/已测一律追加“已有一份局部证据”；新 note 按 local 状态分支并显示两维状态、已测工具/evidence_id、失败/不可用原因、可复核/可调用工具、剩余预算/动作权限；历史 1115 条旧 notes 中 394 条（394 会话）的该矛盾由回放确认并在新渲染消除；原有原则/结案前提示保留。
  - **Abstention 审计**：复用原 10 个 reason code/upper category/subreason，新增 `cause_kind`（model_active_abstention/incomplete_investigation/system_execution_failure）与 `cause_group` 8 组，不改标签；556 唯一历史会话得到 cause 分布（见 REPORT §5.3）。
- **部分/未解决的完整问题清单（沿用编号，不重复登记）**：
  - **P-02/P-03/P-07（仍待核心）**：模型自然语言 stale 事实声明校验与纠正采纳流程未实现；63067_A1、A2 9e37 等 5 条历史 stale 输出保持原样；`_local_closing_gap` 仍为窄 regex+LAST CHECK gate；`_normalize_measured_tool_status`/report 前缀与硬编码兜底未改；无统一客观 ValidationPipeline/FeedbackPlanner（P-17 部分解决：checks 读 snapshot 但校验层级未统一）。
  - **P-04/P-06**：纠正失败回滚与反馈/预算边界未改。
  - **P-08/P-10/P-18**：提示词冲突/重复/PromptBuilder 单一来源未改。
  - **P-19/P-20/P-21**：tracker 事件已覆盖 request/duplicate/unavailable/budget/closure 与部分 ToolOutcome 语义，但 ToolExecutor outcome 枚举/Tokenizer/Rectifier 未改；仅调查状态冻结，完整 FinalizationSnapshot/生命周期与自主权 mutation contract 未建；report 静默改写未修。
  - **P-09/P-12/P-13/P-15**：空间/legacy halting/审计反向依赖/残余 regex 未改。
  - **P-22–P-25、AV-8**：模型证据采纳/视觉/弃权/PIM融合/XY-YX/SFT、快判真实运行回归均未开展；离线状态一致性不作检测收益。
- **验证**：新增 `tests/test_unified_investigation_state_14188.py` 23 passed；全量 `pytest -q` **2131 passed, 6 skipped, 2 warnings in 86.57s**；历史回放实际 556 唯一会话（+focus 7），0 回放错误；old/new measured/failed/attribution 均 556/556 一致，多专家证据保留 489/489，tool_status 0 不匹配，tracker +17 duplicate 事件且无重复计测量。分支上游当前指向 `origin/main`，推送须显式 `git push -u origin codex/unified-investigation-state`，不得推送/合并 main。

---

## 17. §14.189 统一客观事实验证与结案流程状态更新（2026-12-23/24，分支 `codex/unified-investigation-state`，未合并 main）

- **范围/产物**：基于 §14.188 运行期 `InvestigationTracker`，本轮集中处理 **P-02/P-03/P-04/P-06/P-07** 以及 **P-17/P-20/P-21** 中与结案直接相关的部分；不改变取证策略/证据采纳规则/阈值/提示词/权重/裁决 schema/独立 synthesis 只读职责，不做 SFT，不合并 main。代码/测试提交 `d1d347cf`（`feat(plan-14.189): unify objective validation and closing flow`）；实验/报告目录 `sft_data/validation_pipeline_14189_20261223/`（`REPORT_14189.md`、`summary.json`、回放/真实 A0/A1 对照产物）；历史 trace/records 未回写。真实 16 图对照细节见 `REPORT_14189.md §8` 与 `real_compare_summary.json`。

### 17.1 逐问题状态（沿用原 P 编号）

| 编号 | 状态 | 本轮实际处理 | 剩余边界/未做 |
|---|---|---|---|
| **P-02** | **已解决（本轮核心）** | 新增 `state_machine/validation_pipeline.py:validate_measurement_state`；按 verdict-time tracker snapshot 的 measured/failed/served/unused/available 检查：已测工具被写成未测/未调用、失败工具被写成有效测量/未调用、未调用工具被写成已返回结果、已有局部测量却称完全无测量、整图已测却称未测、仍有工具却称全部耗尽/不可用；覆盖历史 63067_A1、9e37_A2 stale 及变体（无任何局部编辑测量/尚未取得局部编辑测量/局部编辑未被测量/尚无测量结果/动词前置等）；区分证据判断（未发现明确证据/不足以确认/未检测到强信号）、能力范围句（PROBE 不测局部）、计划/条件/假设句、仅点名真实未测工具；自然语言歧义仅审计。全部正式裁决（normal、LAST CHECK 后、证据/客观纠正后、forced、extra final-only、emergency）都执行，独立于 LAST CHECK 开关/去重。 | 不追求枚举所有中文表述；不把可解释的合理措辞/证据判断判为错误；观察层仍保留旧 `_local_closing_gap` 兼容 entry（下一阶段清理 regex 平行实现，见 P-17）。 |
| **P-03** | **已解决（校验层级）/部分（旧规则拆分）** | 建立三层职责：协议层保留既有 Parser/client 契约；客观事实层常开（measurement_state + evidence_citation/ledger+primary + region_spatial + label_consistency + report 矛盾）；LAST CHECK 保留可配置的主观充分性复核。`evaluate_objective_facts` 是唯一聚合入口；每份正式结论写 `validation_pipeline.objective_facts.checks` 与按候选 `ValidationCandidateManager`；LAST CHECK off 时 objective 仍工作；客观 issue 不进入 `last_check_seen_issues` 去重集合。 | `coverage_issues` 仍含标签/覆盖规则并在 LAST CHECK 中呈现，虽然标签冲突已去重合并、明确局部判断无测量另由 objective 补查，但覆盖规则尚未拆为独立客观/主观 profile（P-17）。区域/ledger 检查仍复用 controller 既有函数，未抽成纯模块（P-13 未做）。 |
| **P-04** | **已解决** | 新增 `ValidationCandidateManager`（`validation_pipeline.py:1070`）：逐候选保留 raw_output/parsed_verdict/protocol_valid/legal_verdict/has_report/objective_status/issues/adopted/rejected_reason；`final_adopted` 显式。normal inline 纠正、label/证据纠正、extra final-only 修正输出必须先通过 final 协议诊断、合法标签、非空 report、最新 snapshot 全部客观校验才 adopted，否则不覆盖原 final_output/label/report；原结论自身有必须修改客观错误时不标记合法（保留模型原始标签作记录，`validation_failed`/`failure_reason` 显式）；两版 raw 均保存；预算边界不再发未记账 inline correction，转唯一 extra final-only；混合 call+verdict/纯工具调用/缺失 verdict/格式失败/客观残留均拒绝并记录原因；`latest_passing` 供有合法前序候选时回退。 | 极端组合（如非客观触发路径下的旧开放纠正）保持 legacy 语义；完整 FinalizationSnapshot 生命周期尚未单独抽象（P-20 部分）。 |
| **P-06** | **部分解决（核心预算/反馈统一）** | 统一 `budget_remaining_now = model_turns < MAX && expert_calls < MAX`；修复 `local_closing` 旧 `<= MAX_MODEL_TURNS`、`coverage_review` 补 expert budget 检查；`_review_permission_decision` 增加 `budget_context`（剩余 model turns/expert calls/callable sources+tools/retest_possible）与 objective 合并记录；仅客观错误→rewrite-only，有调查问题且预算/协议允许→保留自主补测；objective 短反馈只列实际允许动作；预算边界客观失败转单次 extra final-only，不增加额外轮次/专家预算/无限纠正；同裁决 label conflict/LAST CHECK/objective/certainty/证据纠正按路径合并为一次反馈，避免串行多轮重写。 | 既有 inline 证据纠正仍为一次机会（在预算内且计入 model turn），非 §14.169 之外的额外轮次；client 内部格式重试仍只存在 model_calls/context_audit，不占 controller turn（延续 §14.185 设计）；正常 label conflict 走的 rewrite-only 只门控 model turns（不需要专家预算），与补测权限分开；证据/客观纠正未改成无限循环。 |
| **P-07** | **已解决** | 运行期删除 `_normalize_measured_tool_status` 正则改写、report `工具状态：` 前缀拼接、缺失 report 的硬编码模型口吻兜底（normal/强制/冲突/emergency/extra final-only 全部）；模型 report 逐字保留，`report_check` 结构化记录 present/missing、source、verbatim_preserved、normalization/auto_prefix/fallback=false、tool_status_separate；工具实际状态独立 `tool_status`；report 与工具状态/证据矛盾走统一客观反馈由模型自纠；最终仍缺 report 显式 failure_reason=missing_report（extra 修正失败分别记录），不生成假叙事；独立 synthesis 继续只读冻结裁决/证据/原图。 | `_normalize_measured_tool_status` helper 仅因旧直接单测保留（运行期无调用，标注废弃）；历史旧 trace 的已改写 report 未回写（只读历史）。 |
| **P-17** | **部分解决** | 抽出的 `ValidationPipeline`/`evaluate_objective_facts` 与 `ValidationCandidateManager` 承担统一客观聚合/反馈条目/候选采纳；多路径反馈合并与去重（label 优先、LAST CHECK+objective、certainty、review_notes、extra final-only）；状态读 §14.188 同一 snapshot。 | 控制器仍有旧函数兼容入口/legacy 窄 regex（`_local_closing_gap` 等）、`coverage_issues` 双角色、`_normalize_*` 废弃 helper；未做完整 ReviewPlan/FeedbackPlanner 单一框架/代码清理。 |
| **P-20** | **部分解决** | 结案生命周期校验单明确记录 `validation_pipeline`（objective checks/candidates/final_adopted/failure_reason）、`report_check`、`verdict_validation`（含 extra final-only/失败原因）、冻结 tracker snapshot/termination；强制/冲突/emergency/extra 同客观层；纠正失败显式且不伪造合法 verdict。 | 完整 `FinalizationSnapshot` 独立对象/生命周期类型与自主权 mutation contract 仍未重构；现有 schema 保持兼容。 |
| **P-21** | **部分解决** | 报告静默改写/前缀已取消，原始 model output/report/候选在 candidate 管理器与 trace 中保存；`tool_status` 与 report 分离；缺 report 显式失败；冻结字段仍保护 synthesis 不改写。 | EvidenceTokenizer/Rectifier/候选空间投影与旧 evidence_chain 读取路径未重构为统一 projection；未修改 SFT/训练数据 schema。 |

### 17.2 状态保持/未处理的完整问题清单（不重复登记，沿用编号）

- **P-01/P-14/P-05/P-16**：按 §14.187/§14.188 保持已解决/部分解决；本轮未改上下文/日志/状态源行为，仅消费 tracker snapshot。
- **P-08/P-10/P-11/P-18**：提示词内部相反/重复规则、PromptBuilder 单一来源、旧默认/死常量清理未做。
- **P-09/P-12/P-13/P-15**：PIM compact/legacy 空间语义、legacy halting v1/v2/confidence fallback、审计反向依赖与残余 regex 未做；区域/ledger 仍未抽独立纯模块。
- **P-19**：ToolExecutor outcome 枚举/统一执行器未重构（tracker 事件已有兼容覆盖）。
- **P-22–P-25 / AV-8**：局部证据采纳策略、视觉误判、合理弃权、多区域融合、PIM 路由/融合、坐标 XY/YX、SFT 与新数据集、快判完整真实回归未改/未开展；真实 16 图对照仅评估 §14.189 工程改动影响，不将其等同于采纳策略提升。
- **剩余重复/冲突/死逻辑（Q6 如实列出）**：① `_local_closing_gap` 窄 regex 与 `validation_pipeline` 新测量规则在 LAST CHECK 开启时并存（反馈去重合并、old entry 兼容保留，待迁移）；② `coverage_issues` 同时有客观标签/局部判断与主观覆盖职责（标签冲突在合并路径去重，objective 另常开复查）；③ `_normalize_measured_tool_status` 为废弃 helper 仍在仓库（无运行调用）；④ legacy `coverage_check`/`certainty_check`/`verdict_validation`/`evidence_check` 多套兼容字段与 `validation_pipeline` 并存（用于旧 trace/测试兼容，新权威为 `validation_pipeline`）；⑤ inline 证据/客观纠正仍为单次机会而非按剩余 normal turns 持续循环（故意不增加轮次；预算边界由 extra final-only 兜底）；⑥ client 内部格式重试仍记在 model_calls/context_audit 而不占 controller model turn（§14.185 边界）。

### 17.3 本轮验证记录（补充）

- **测试**：`tests/test_validation_pipeline_14189.py` 26 passed；相关旧套件按新契约修订；全量 `pytest -q` **2157 passed, 6 skipped, 2 warnings in 92.18s**（日志 `sft_data/validation_pipeline_14189_20261223/pytest_full_14189.log`）。
- **历史回放**：core 556 会话/1382 轮：通过全客观校验1190轮(86.11%)、新检出2会话/2轮均真实矛盾；extended 1340会话/3042轮：通过2499轮(82.15%)、新检出6会话/8轮全部真实矛盾/0合理措辞误报/0不确定；57纠正案例0标签差分；无回放错误。
- **真实16图（A0 main fbe1c65b vs A1 d1d347cf，同配置）**：16/16无失败；A0/A1 overall 13/16持平，local 正确6→9/TP2→6/FP2→3/FN6→2/F1 .333→.706/定位命中2→4/bbox IoU .225→.416；墙钟707.995→587.163s（−17.07%），generated−12.54%，expert calls34→32、turns71→66；A1运行期 objective issues=0、纠正/验证失败0、report静默改写16→0、synthesis16/16一致；损失含51724 authentic新Real FP与eb024/026 original Not→Uncertain。A1首次试跑两误报已修复+回归并重跑；16图同时含§14.188状态差异，不单独归因§14.189、不作采纳策略收益证明；停止在16图，不扩60/不合并main。

---

## 18. §14.194 全面重审：§14.188–§14.193 后的控制器状态、剩余问题与快判影响（2026-12-24，分支 `codex/deep-a1-validation-fix`，未合并 main）

> 只读审计，未改运行时代码；数据来源：原60 A0/A1-Fix、跨域80 B0/B1 全部 trace/records、`sft_data/deep_validation_review_14194_20261224/analysis/controller_reaudit.json` 与 `REPORT_14194.md`。原 P-01..P-25 编号保留，状态标记为：已完全修复 / 部分修复 / 仍然存在 / 已失效但代码仍保留（标注于对应项）/ 应交由模型能力或SFT解决。**25项统计：已完全修复4（P-01/04/07/14）、部分修复11（P-02/03/05/06/09/16/17/19/20/21/23）、仍然存在7（P-08/10/11/12/13/15/18）、应交由模型能力或SFT解决3（P-22/24/25）。**

### 18.1 逐项状态与原编号核对（具体位置/剩余边界/建议）

| 编号 | 状态 | 本轮实际证据 + 剩余边界（文件/函数/触发/风险/建议） |
|---|---|---|
| P-01 | 已完全修复 | `mllm/initial_context.py` 与 controller 会话单源；60/60 首轮 prompt/output A0==A1；deep prompt 44,569 chars sha16 `8270f418371e3fea`、fast 27,754 `7d4bfa117fab7a84`；快判真实回归仍缺（见18.4）。 |
| P-02 | 部分修复 | `state_machine/validation_pipeline.py:478 validate_measurement_state` 已接入 `evaluate_objective_facts`，历史 stale 表述被覆盖；**但新 gap：51724 authentic A1 未调用 PIM（无 PIM token）却输出“PIM尚未测量，但…PIM未在请求区域复现异常”，`validation_pipeline.py:283 _tool_claim_finding` 不检查 uncalled→negative，objective_facts status=pass、evidence_check status=pass、final accepted**；`controller.py:1387 _local_closing_gap` 窄 regex 与 validation_pipeline 并行（触发时重复/不一致风险）。建议：结构化 claims 或扩展未测专家否定结果语义校验；保留能力句/条件句排除；逐步迁移 `_local_closing_gap`。 |
| P-03 | 部分修复 | `validation_pipeline.py:902 evaluate_objective_facts` 为唯一聚合入口，normal/evidence correction/forced-emergency/extra final-only 全走；`utils/coverage.py:327 coverage_issues` 仍兼客观标签/覆盖与主观充分性，legacy `local_closing`/`evidence_check` 字段仍并存（P-17）；fast 真跑未回归（18.4）。建议拆 coverage profile、ReviewPlan/FeedbackPlanner。 |
| P-04 | 已完全修复 | `validation_pipeline.py:1082 ValidationCandidateManager` 逐候选保留 raw/parsed/protocol/legal/report/objective/adopted/rejected_reason；只有合法标签+协议+非空report+最新snapshot objective pass 才 adopt；60/80 0 validation_failed/0 system failure。极端 forced/extra 字段仍待 FinalizationSnapshot（P-20）。 |
| P-05 | 部分修复 | `state_machine/investigation_state.py:1278` tracker/snapshot 为主来源；`controller.py:3681-3708` `_sync_tracker_views` 覆盖兼容变量，但 `controller.py:4750` 仍直接写 measured/failed 兼容变量；EvidenceLedger 从 evidence_chain 重建，candidate_regions/spatial_relations 重算，`investigation_audit.py` 自建离线 tracker。60/80 最终 snapshot 0 mismatch，但同步间隙读写可能短暂滞后。建议 measured/failed 变只读派生或移除。 |
| P-06 | 部分修复 | `controller.py:2824 _review_permission_decision` 统一审批/budget_context；label conflict+LAST CHECK+objective+certainty 合并；extra final-only 单次；`mllm/qwen_client.py _max_retries=2` 内部重试只记 model_calls/context_audit，不占 controller turn；A1Fix60 format retries6↔attempts257、B1 80 retries7↔attempts357。风险：成本/预算需分看 attempts/turns；建议显式统一记账说明/ReviewPlan。 |
| P-07 | 已完全修复 | 无静默 report 前缀/归一化/硬编码 fallback；`report_check` A1 60/60、B1 80/80 verbatim=True/auto_prefix=False/fallback=False；旧 B0 80/80、A0 60/60 前缀只读历史；`_normalize_measured_tool_status` `controller.py:1636` 为**已失效但代码仍保留**（仅 tests 引用），`controller.py:30 SYSTEM_PROMPT` 未使用（P-11）。建议清理死 helper 并保留显式测试或删除旧测试依赖。 |
| P-08 | 仍然存在 | `mllm/message_builder.py` 与 main `fbe1c65b` 逐字相同；prompt 冲突计数：相互印证1、相互验证1、共同支持3、交叉验证1、不要写成相互印证1；影响模型“同区/自然解释/强证据”口径一致性（自然15 d079/118750 vs FP 0824/51724/Glide）。风险：采纳标准摇摆；建议单一 PromptBuilder 来源、统一同区/反证/强候选语义、用对照小跑验证，不改控制器硬规则。 |
| P-09 | 部分修复 | `state_machine/evidence_tokenizer.py`/候选投递仍可合并跨专家候选：51724 A0 PIM token `candidate_regions` 仅 c1/c2 且 `sources=['trufor']`，PIM phenomenon high area=0/peak .3255；PIM 无可靠性图却可能被当独立支持（Glide）；legacy `same_region_support` 并存。建议 PIM token 仅展示自有候选并明确 merged candidates 仅作空间关系、PIM无可靠性显式标注。 |
| P-10 | 仍然存在 | 提示/状态/证据文本重复严重（`_state_note`、coverage、synthesis 等），上下文负担大；未做 PromptBuilder 压缩/单源（P-18）。风险：token/注意力分散、反馈优先级难维护；建议独立重构并用离线回放/66/80小样本验证。 |
| P-11 | 仍然存在 | 死/遗留提示常量：`state_machine/controller.py:30` 导入 `SYSTEM_PROMPT` 未用；`mllm/message_builder.py:55 TOOL_ACTIONS` 未引用；`mllm/message_builder.py:876 FORENSIC_SYSTEM_PROMPT`、`:878 INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT`、`:954 BASELINE_SYSTEM_PROMPT`、`:1051/:1281/:1375` 默认参数旧常量；`config.py:174 SYSTEM_PROMPT`；`mllm/legacy_fast_policy.py restore_fast_prompt` 仍调用。风险：mode/配置/legacy 串扰；建议集中清理/显式标记 legacy-only，不改变当前实际 message_builder 行为。 |
| P-12 | 仍然存在 | `state_machine/halting.py`、`halting_v2.py` 与 `halting_v3.py` 及 legacy confidence 字段共存；无消费者 v1/v2 字段仍被 record/schema 保留。风险：审计字段歧义、统计旧 confidence 误用；建议标记 frozen/replay only，v3 移除无消费者字段或显式映射。 |
| P-13 | 仍然存在 | `state_machine/spatial_evidence_audit.py:577` lazy import controller 私有函数（`_structured_region_citation_findings`/`_same_region_citation_findings` 等），审计模块复制规则；风险：私有实现变更静默破坏审计/测试耦合；建议抽公共纯函数 geometry/claim validation，审计仅依赖公共 API。 |
| P-14 | 已完全修复 | conversation/日志/trace 单源；`finalize_sft(conversation=...)`；A1/B1 context audit 0 violations、0 load failures；保留设计边界不影响 trace 可重建性。 |
| P-15 | 仍然存在 | `controller.py:1387 _local_closing_gap`、`validation_pipeline.py` 多处中文 regex、EvidenceLedger 文本绑定等累积；51724 负向未测声明漏检说明自然语言覆盖不全；风险：误报/漏报/互斥困难；建议结构化 claims/引用为主、regex 高精度兜底、建立残留规则清单/owner。 |
| P-16 | 部分修复 | 仍无单一 InvestigationState 对象；tracker snapshot、EvidenceLedger、candidate/spatial、outcome 多来源重建；60/80 最终一致但实现分散。建议单一 snapshot 对象含 raw facts/ledger/candidates/outcomes，审计只读。 |
| P-17 | 部分修复 | `validation_pipeline.py` 新客观层与 legacy `coverage_issues`/`_local_closing_gap`/`evidence_check`/`certainty_check`/`verdict_validation` 并行；反馈合并/去重已做（`_final_validation_feedback` controller.py:1056、`_objective_issues_for_review`:1104）。风险：同证据多反馈/轮次与优先级差异；建议 ReviewPlan/FeedbackPlanner 单一框架、拆 coverage、逐步删并行 entry。 |
| P-18 | 仍然存在 | Prompt 构成非单一来源：`mllm/message_builder.py`、`config.py`、`legacy_fast_policy.py`、controller 默认常量；mode/配置/legacy 串扰；建议 PromptBuilder 单一来源并输出 prompt hash 记录（当前 deep/fast hash 已记录，hash 一致不等于来源单一）。 |
| P-19 | 部分修复 | ToolExecutor/Evidence 接口未统一，状态分类未显式（tracker 事件覆盖兼容；EvidenceTokenizer/Rectifier 版本化纯 projection 未做）；建议 ToolOutcome 枚举/统一执行器、tokenizer/rectifier 版本化。 |
| P-20 | 部分修复 | `final_investigation_snapshot` 冻结+synthesis fields/evidence checks 60/80 100%；但完整 `FinalizationSnapshot` 生命周期/单一写入口未成对象，`final_status` 在 synthesis 后 derive，candidate/spatial 仍从链重建。建议显式 FinalizationSnapshot 生命周期。 |
| P-21 | 部分修复 | 报告静默改写/前缀取消、raw/report/candidate 保留；但无显式 mutation contract；`_attach_joint_fields` controller.py:9082 仍规范化兼容字段，`utils/joint_verdict.py:214 finalise_overall_truth` 仅写整图兼容 `whole_image_generation`，`synthesis_report.py:259 _naturalize_text` 只清理 synthesis 输入（不改 final report）。建议显式 raw/diff/reason 契约与兼容投影边界。 |
| P-22 | 应交由模型能力/SFT解决 | 证据采纳/视觉判断不稳定（自然15 d079/118750/815/7f16强/有效证据被自然解释拒绝；FP 0824/51724/Glide弱/自然反光升级；80 26张定位正确未采纳）；不能靠控制器硬规则替代；提示/SFT校准优先（C/D类）。 |
| P-23 | 部分修复 | PIM 价值判断/阴性/独立/同区语义：51724 未调用却称未复现异常（F-1）；Glide PIM无可靠性被采纳；51724 A0 PIM候选合并 TruFor；PIM 反事实 60 5例/80主指标15例明确价值未调用但历史缓存≠必改判；历史PIM同区强仍被B1自然解释拒（d079/118750）。建议先修负向声明校验与候选语义，再提示/路由/SFT，不硬编码PIM调用规则。 |
| P-24 | 应交由模型能力/SFT解决 | 区域坐标 XY/YX/空间语义需提示示例/结构化适配/独立评测；本轮未改内部 YX 约定；建议独立基线后再改。 |
| P-25 | 应交由模型能力/SFT解决 | SFT/校准数据与长期评测口径；本轮只做分析未训练/未评测新200/260；建议工程稳定后新 hold-out，不以60/80混训。 |

### 18.2 十二项重点核查（逐项回答；证据行号见 `controller_reaudit.json`）

1. **多模块独立状态？** 部分。runtime tracker 是主来源；`_state_note/_tool_status/coverage(tool_state)/validation_pipeline/synthesis` 均读 snapshot/derive views；但 `controller.py:4750` 仍写 `measured_sources/failed_sources` 兼容变量（`_sync_tracker_views` 3681-3708 覆盖），EvidenceLedger 重建，candidate/spatial 由链重算，`investigation_audit.py` 自建离线 tracker，`abstention_reasons` 读 offline evidence_conditions；非单一对象（P-05/P-16）。
2. **measured_sources/failed_sources 与 tracker 冲突？** 结束时一致（60/80 0 mismatch，最终 snapshot 权威）；但两次同步之间若 legacy 读取可能短暂滞后；coverage/ledger fallback 仍使用旧参数；建议只读 property 或移除。
3. **客观校验与 LAST CHECK 重复？** 有残留：objective 常开聚合 measurement/primary/evidence/region/label；LAST CHECK 仍保留 local_closing/coverage_review/closing_gap/candidate_exclusion/closing_consistency；`local_closing.measured_tool_reported_missing` 与 `validate_measurement_state` 重叠，`_objective_issues_for_review` 仅在存在 local_closing entry 时去重；coverage 仍兼客观与主观（P-03/P-17）。
4. **coverage/closing_gap/local_closing/candidate_exclusion 矛盾？** 存在残留风险：同裁决 entries 经 `merge_feedback_parts`/`_final_validation_feedback` 合并，label conflict 优先；但语义交叠，如 118750 B1 `candidate_exclusion` 后模型仍可用自然语言拒强候选；836/Glide/0824 `local_closing`/`candidate_exclusion` 与模型自主权边界不清。60图未出现同轮重复串行（checks 111→77），但互斥/覆盖依赖优先级与去重键。建议 ReviewPlan 显式冲突优先级与单一主观/客观归属。
5. **静默修改报告/工具状态/标签？** 分支运行期已无（A1/B1 `report_check` verbatim=True/auto_prefix=False/fallback=False，`report_check_counts` A1 60/60、B1 80/80 `(True,False,False)`）；`finalise_overall_truth` 仅写兼容 `whole_image_generation`；`_attach_joint_fields` 规范化合法字段并记录 issues；标签只在模型纠正输出通过校验后替换。残留：`_normalize_measured_tool_status` 死函数无调用；`_naturalize_text` 仅 synthesis 输入；B0/A0 旧 main 前缀/旧失败只读历史。
6. **纠正/重试/强制结案/预算统一校验？** v3 normal(5619)、evidence correction(6837)、forced/emergency(7720)、extra final-only(8131) 均重跑 `evaluate_objective_facts`+`ValidationCandidateManager`；borderline 单次 extra final-only；forced/emergency 不再开工具；fast 无 extra final-only；client retry 不占 controller turn。差异：normal 可在剩余轮内纠正并消耗 model turn（fast 受 5619→6837 影响，见18.4）。
7. **client 重试 vs controller turn？** `mllm/qwen_client.py _max_retries=2` 只记录 `model_calls[].attempt`/`model_call_attempts`/`context_audit.temporary_feedback`，不增 `model_turn_count`、不占 normal_turn_budget；60/80 format retries 6/7 vs attempts 257/357；预算按 controller turns/expert calls 控制；审计/成本必须分看 attempts/turns，不能混为预算消耗。
8. **normal/forced/extra/emergency 采纳标准？** 统一客观门槛（合法标签+协议+非空report+最新 snapshot objective pass）才 adopted；normal/extra 为 model_concluded 且可纠正；forced/emergency 无合法输出时 `verdict_status=no_parseable_conclusion/policy_label`，不伪造合法模型标签；emergency 空 report 被 `report_missing_forced` 拒绝；fast 不触发 extra；`_attach_joint_fields`/`finalise_overall_truth` 兼容整图字段但不改标签。
9. **synthesis 过期状态/错误候选/未采纳裁决？** `final_investigation_snapshot` 在 closure（含 extra）后冻结；`prepare_independent_synthesis` 传 frozen investigation_state；`frozen_fields_preserved/evidence_chain_preserved` 60/80 100%；未通过校验 skip synthesis（`skipped_invalid_verdict`）；残留：最终 verdict 失败/forced fallback 仍带原模型标签（仅 raw/audit），`final_status` 在 synthesis 后 derive，candidate/spatial 仍由链重建（P-20/P-16）。
10. **死函数/废弃 regex/硬编码兜底/冲突 prompt？** 存在：`controller.py:1636 _normalize_measured_tool_status` 无运行调用（仅 tests）；`TOOL_ACTIONS` 无引用；`controller.py:30 SYSTEM_PROMPT` 未用；`FORENSIC_SYSTEM_PROMPT`/`config.py:174 SYSTEM_PROMPT`/`restore_fast_prompt` 仍留；`state_machine/halting.py/v2` 与 v3 遗留；`_local_closing_gap`/`_LOCAL_MISSING_GENERIC` regex 与 validation_pipeline 平行；`_format_correction` 格式兜底有保留理由（格式层，不静默改写）；prompt 冲突见 P-08。
11. **数值/证据/区域/空间边界？** (a) 51724 负向未测 PIM 声明漏检（P-02/F-1）；(b) PIM token candidate_regions 可包含合并 TruFor 候选（sources 显式但易误读，51724 A0）；(c) region/same_region citation findings 仍基于启发式文本+bbox/关系，强候选自然解释排除不可验证（118750/d079/081 original）；(d) local_closing 与 validation_pipeline 两套 regex 可能给出不同 issue；(e) synthesis naturalization 只影响合成输入，会隐藏原文差异于中间态但审计原文保留。
12. **快判是否受深判重构意外影响？** **是（未回归影响）**：① `_state_note` fast/deep 共用，fast 模型可见 state 提示已改；② `evaluate_objective_facts` 在 `controller.py:5619` 对所有 v3 accepted（含 fast）常开，objective 缺陷进入证据纠正 6837 并消耗 fast model turn/记录 validation failure；③ validation_pipeline/candidate manager/final_status 对 fast 记录新增字段；④ `fast_real_review` 改固定路径但兼容字段保留。单测仅覆盖结构（`test_validation_pipeline_14189.py:752`/`test_legacy_fast_policy`），本轮未有真实 fast 推理回归；**合并前必须补真实 fast 小跑对照**。

### 18.3 本轮新发现/剩余高风险（具体文件-调用路径-触发-风险-建议）

- **F-1（高）未测专家负向声明漏检**：`state_machine/validation_pipeline.py:283 _tool_claim_finding`（仅检查 measured→unmeasured/failed→有效/uncalled→positive；不检查 uncalled→negative）→ `validate_measurement_state:478` → `evaluate_objective_facts:902` → controller 5619/6837/7720/8131。触发：51724 authentic A1（order trufor，无 PIM token）report/reasoning“PIM尚未测量，但…PIM未在请求区域复现异常”；objective_facts status=pass/evidence_check pass/final accepted。风险：模型虚构未调用专家阴性结果可绕过状态/证据校验；建议结构化 claims 或扩展未测工具否定语义（排除“不测局部/尚未测量/计划调用”能力/条件句）。
- **F-2（高）fast 回归缺失+objective 常开**：`controller.py:5619` evaluate_objective_facts 无 mode gate；`_state_note` 共用；fast 缺陷进入 6837 重写、消耗 turn/记录 validation failure；建议合并前 fast 小跑同集对照并决定 fast 校验范围/预算隔离。
- **F-3（中）Prompt 冲突/重复/死常量**：prompt 计数（相互印证1/相互验证1/共同支持3/交叉验证1/不要写成相互印证1）；`mllm/message_builder.py`、`config.py:174`、`controller.py:30`、`mllm/legacy_fast_policy.py restore_fast_prompt`；`TOOL_ACTIONS`、`FORENSIC_SYSTEM_PROMPT` 默认参数；风险：采纳/自然解释口径不一致、上下文负担；建议 PromptBuilder 单源 + 清死常量 + 统一同区/反证语义，并配对验证。
- **F-4（中）coverage/legacy 双轨与 FinalizationSnapshot 缺失**：`utils/coverage.py:327 coverage_issues` 兼客观/主观；`controller.py:1387 _local_closing_gap` 与 validation_pipeline 并行；`controller.py:1056/1104` 合并优先级去重；`state_machine/synthesis_report.py:259 _naturalize_text` 仅 synthesis 输入；`utils/joint_verdict.py:214` 仅兼容整图字段。风险：同证据多反馈/时序差异/生命周期不一致；建议 ReviewPlan/FeedbackPlanner + FinalizationSnapshot 单写入口，旧字段兼容投影。
- **F-5（中）PIM 候选语义/无可靠性**：51724 A0 PIM token candidate_regions 仅 TruFor 合并候选（sources=['trufor']）；Glide PIM c1 .838 area16.4% strong=false 无可靠性图却采纳；建议 PIM token 仅暴露自有候选/明确 merged candidates 仅空间支持、无可靠性显示，并在提示/校验层标注。
- **F-6（中）审计反向依赖/legacy halting**：`state_machine/spatial_evidence_audit.py:577` lazy import controller 私有函数；`state_machine/halting.py/v2` 与 `halting_v3.py` 字段共存；建议抽公共纯模块、legacy 字段 frozen only。
- **F-7（观测，非缺陷）旧 main 记录口径**：B0 80/80、A0 60/60 report 带“工具状态：”前缀；B0 stored status pass78/pass_after1/failed1；B1/A1 0前缀、report_check 全 `(True,False,False)`、0 system failure；报告/审计需注明不能把旧 main 旧校验通过率当新分支行为。

### 18.4 快判（fast）专项风险与合并前门禁

1. **模型可见文本已变**：`controller.py:_state_note` 为 fast/deep 共用，§14.188 改为显式 `状态：Measured/Unmeasured/Unavailable`、可调用/权限/预算；旧 fast 轨迹若含旧措辞/提示，真实行为可能变；本轮无 fast 真实运行对照。
2. **校验路径已变**：`controller.py:5619` objective 常开含 fast（v3 accepted），缺陷会进入 6837 证据纠正并消耗 fast model turn，记 validation failure；fast 无 extra final-only，纠正失败/预算边界行为需验证。
3. **记录/审计已增字段**：validation_pipeline/candidate manager/final_status 对 fast 记录新增字段；`verdict_validation`/`fast_real_review` 兼容字段仍在；需确认下游分析/日志不把空/旧字段当失败。
4. **门禁建议（A类）**：合并 main 前至少跑真实 fast 小集（与旧 main 同输入/缓存），比较标签/报告/轮次/turn/预算/失败率/context audit，并加 fast 状态注记与 objective 转向回归测试；若 fast 不应走深判客观层，需显式 mode gate 而非默认常开。

---

## 19. §14.196 正式基线合并后的控制器状态更新（2026-12-24，main `71f71ee3` / `baseline-14.196`）

> 本节仅补充 §14.188–§14.195 工程修复在正式基线的处理状态、代码位置、验证依据与剩余边界；不重写 §1–§18 原问题定义/编号。运行时以 `7fc5e05b` 为准，与合并后 `71f71ee3` 的 `state_machine utils mllm experts config.py main.py` 树一致。

### 19.1 已纳入基线的控制器修复与验证

| 问题族（旧编号） | 处理状态 | 代码位置 | 验证依据 | 仍未解决边界 |
|---|---|---|---|---|
| 统一调查态（AW/AX/AY/AZ；P-01/P-14 后继） | 已修复+单测+离线回放+真实运行（版本注记见基线） | `state_machine/investigation_state.py`、`investigation_audit.py`、`controller.py`、`synthesis_report.py`、`abstention_reasons.py`、`utils/coverage.py` | 专项 158 passed；`replay_unified` 556 sessions：旧/新测量/Failed/归因/主判定 0 差异、证据保留 556/556、多专家 489/489、tool_status mismatch 0、旧状态注记矛盾 394；A1 60/B1 80 真实运行 | `_state_note` 模型可见文字变化 fast 未实测（BA-2）；旧兼容字段/分支仍在；负向/资源限制声明未校验 |
| 客观事实校验与统一结案（AX；P-02/P-04/P-07/P-14/P-15/P-23） | 已修复+单测+离线回放+真实运行 | `state_machine/validation_pipeline.py`、`controller.py`（含 `controller.py:5619` 统一入口；`6837` 证据纠正路径） | `test_validation_pipeline_14189.py`、`test_final_validation_budget_14169.py` 等；`replay_validation` 1340 sessions/3042 rounds 新检出 6 sessions/8 rounds 均真事实矛盾（核心 556/1382 新检出2真矛盾）、correction 57、errors0；A1/B1 0 system failure | 与 LAST CHECK 职责仍有重叠；`validation_pipeline.py:283 _tool_claim_finding` 缺未测负向/虚构预算限制（BA-1/BB-1/BB-3）；复杂自然语言边界未扩大 |
| 纠正采纳/报告原文保护（P-04/P-07/P-14） | 已修复+单测+真实运行 | `state_machine/controller.py` `ValidationCandidateManager`、synthesis/report 路径、`final_status.py` | 候选须通过协议/格式/标签/事实校验；无效纠正不覆盖有效裁决；A1 60/60、B1 80/80 report_check `(True,False,False)`、0 前缀；synthesis 不改判决 | 旧 A0/B0 历史前缀只读；单写入口/mutation contract 未完全冻结（BA-5/6） |
| 数值归属与引用（AY-1/AY-2/AZ-1） | 已修复+单测+离线回放+真实运行（1002 hotfix2 重跑） | `utils/evidence_ledger.py`（`_number_field_role` 等）、`controller.py` | `test_evidence_ledger_binding_14191.py`；1340 回放移除 misattributed_value 15 + misattributed_field 8、新增真实 region_citation 1、0 错误；1002 accepted/pass | 复杂自然语言隐含归属/多句指代边界持续收集，不无测试扩解析器 |
| 最终状态/双口径评测（AY-3/AY-4；§2.5） | 已修复+单测+离线回放 | `state_machine/final_status.py`（`final_status_14191/1`）、`utils/eval_metrics.py`（`dual_metrics_14191/1`，离线统计，运行期未导入） | `test_final_status_metrics_14191.py`；60/80 raw=formal、0 system failure；区分主动 Uncertain/未决/工具/格式/引用/标签失败/预算/超时/强制结案/纠正 | 历史旧记录口径（B0 stored pass78/pass_after1/failed1、旧 evidence_check、前缀）须注记，不追溯改历史 |
| 预算/反馈合并/extra final-only（P-23/AZ） | 已修复+单测 | `controller.py`、`validation_pipeline.py` | `test_final_validation_budget_14169.py`；`replay_validation` 预算/纠正边界 errors0 | fast 预算/turn 真实行为未测（BA-2）；旧 `halting.py/v2` 与 v3 confidence 字段仍并存（BA-6） |
| 原图上下文/匿名路径（AX-1；P-01/P-14） | 已修复+离线/真实运行验证 | `mllm/message_builder.py`、`controller.py` | 60/80 context audit 0 violations/0 load failures | 历史旧 full visual_artifacts 路径泄露旧版本只读登记；新运行沿用匿名路径 |

### 19.2 §14.194/§14.195 复核发现的仍开放控制器/工程项（不在本轮修）

1. **BA-1 / BB-1 / BB-3（高，未解决）**：未调用工具的负向声明与虚构预算/工具限制漏检（51724 A1、b2ca7 B0 均实际通过）；需结构化 claims + tracker 可调用/预算事实核对，保留条件/未测表述，补正反例单测+回放。
2. **BA-2（高，部分解决，合并后必须实测）**：fast 共用 `_state_note`、objective 常开与候选/报告/状态记录变化无当前版本真实运行对照；§14.198 需 fast/deep 配对与预算/轮次/失败/报告回归，再决定是否加 mode gate（不默认关校验来掩盖问题）。
3. **BA-3 / BB-5（中，未解决）**：PIM token `candidate_regions` 合并来源语义、PIM 无可靠性图暴露、候选 top-N/排序/合并投递丢失正确命中（815）；不改标签规则，列为 §14.197 校准/工程核对。
4. **BA-4（中，未解决；本轮明确不改提示）**：Prompt 非单源、死常量、同区/反证措辞冲突仍存在；后续 §14.197 优先替换冲突提示，不新增大量控制器规则。
5. **BA-5 / BA-6（中，部分解决/整理项）**：`utils/coverage.py:327 coverage_issues` 双角色、`controller.py:1387 _local_closing_gap` 与 validation 并行、legacy 字段并存、`spatial_evidence_audit.py` lazy import 私有函数、FinalizationSnapshot 未单一；需独立重构提交+回放。
6. **BA-7 / BB-2 / BB-4 / BB-10（中，口径边界）**：混合版本注记、eval30 resize confound、d721 bbox/mask 口径、实际调用 vs 离线缓存、坐标 XY/YX 启发式；已在文档/工作台标注，评测透明并列，不改历史。
7. **F-7（观测保留）**：旧 main B0/A0 报告前缀/stored status 与旧 evidence_check 口径不得当新分支行为；新基线 0 前缀/0 system failure。

### 19.3 §14.196 验收结论

- 运行时差异仅 §14.188/§14.189/§14.191+hotfix2 的工程修复；`message_builder.py`/`legacy_fast_policy.py`/`config.py`/`candidate_policy.py`/`evidence_tokenizer.py`/`spatial_relations.py`/experts/`main.py` 与 main 一致；无 §14.190/未采纳策略污染。
- 合并前后全量 pytest 各 2193 passed/6 skipped；专项 158 passed；离线回放只读且 errors0；合并后运行时树未变。
- 控制器仍存在上述明确边界，尤其 BA-1/BB-1 校验漏洞与 fast 未实测属于下一阶段优先工程/回归事项；不能因合并基线将这些问题标为已解决。

---

## 20. §14.197 TruFor 证据语义与采纳方式调整后的控制器状态（2026-12-24，分支 `codex/trufor-evidence-adoption`，未合并 main）

> 本节补充 §14.197 对控制器模型可见文本/证据投递的改动与边界；不重写 §1–§19 原问题定义/编号。运行时基于 `baseline-14.196`（`e2ee3d4f`），实验提交 `d8599964` + `fca1e19e`；未改任何控制器阈值/验证/采纳/预算逻辑。

### 20.1 本轮控制器/提示层实际改动与验证
| 项 | 处理 | 代码位置 | 验证 | 剩余边界 |
|---|---|---|---|---|
| 三指标职责共享语义 | 新增共享模块，注入 fast/deep prompt | `mllm/evidence_semantics.py`；`mllm/message_builder.py::build_forensic_prompt` | 13 tests、专项/全量2206 passed；真实 d079 缓存 token→model_visible→build_messages 渲染 | 模型校准仍不稳定（见下）；共享文本约+5.4k fast/+1.3k deep 系统提示，靠删旧重复抵消 |
| TruFor/PIM token 正文与分档 | fast/deep 均暴露五档方向，PIM 无分/无可靠声明，候选 note/artifact reliability 语义更正，局部 token 键顺序整理（视觉附件不变） | `state_machine/evidence_tokenizer.py::trufor_score_band_meaning/model_visible/local_candidate_pack` | test_evidence_tokenizer 等；实际 A0/A1 fast trace 显示 A1 `band_note`/五档方向，A0 无 | 无新 token 键；`band_note` 为既有键扩展至 fast；读取可靠性低不自动无效仍可能被模型过度应用 |
| 局部返回/状态提示去重与条件化动作 | 删除 `本轮必须在verdict…`强制语句，改 `CONDITIONAL_ACTION_CN`；返回提示只给候选ID/分档与 token 指针；状态行不再复述数值；LAST CHECK strong 文案对齐 | `controller.py::_fast_local_evidence_note/_deep_local_evidence_note/_state_line/_state_note`、`_local_closing_retest_note`、LAST CHECK local feedback | `test_deep_local_hint/test_fast_real_guard/test_controller_v3/test_unified_investigation_state_14188` 等；运行时 deep TruFor hint 1673.9→459、PIM 2159→619.5、状态1083→946 chars；fast hint414→214、状态898→815 | fast note 自有候选归属变化可能影响 trace 元数据（仅文本/审计字段，无标签逻辑）；_state_line 数值去重依赖上方 token，若调用方裁剪 token 需保留 token |
| 共享候选策略文字 | 压缩并统一 strong 非必要/高响应中低可靠可用/同区非证明/水印作用域 | `state_machine/candidate_policy.py` | `test_evidence_semantics_14197`、`test_deep_review_delivery_14138` 等；阈值函数未改 | 业务话术仍需模型校准；不能凭此宣称强证据采纳问题解决 |
| fast legacy restore | 仅保留 §14.84 PROBE 工具说明与 raw_band 注记恢复；停止旧 FAST_REAL/RULE10_11 覆盖新共享语义 | `mllm/legacy_fast_policy.py::restore_fast_prompt` | fast prompt hash `bbe0e3e86fce3431`（33,167 chars）；test_legacy_fast_policy 更新 | 历史旧常量仍在文件内；legacy 清理属 BA-4/BD-7 |
| synthesis prompt | 三指标职责与“不乘/不当独立专家/非强与中低可靠高响应仍可支持”补充 | `mllm/message_builder.py::INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT` | 1,865→1,992 chars；`test_independent_synthesis_14141` pass；B1 synthesis 15/16（1例因系统失败跳过） | 未改 synthesis 输入结构/裁决；报告仍可能在模型错误推理基础上生成 |

### 20.2 §14.197 新发现/仍开放控制器项
1. **BD-1（高，既有校验器边界，未改）**：B1 `51724_authentic` 中 `same_region_citation` 被“同区可靠性”字段措辞 + “PIM 未在该区域提供佐证…不能否定 TruFor”同窗口触发，纠正重试复述后 `correction_evidence_reference_failed`（formal系统失败，raw仍错误）。位于 `controller.py::_same_region_citation_findings` / `_same_region_claim_text`；本轮按任务要求保留校验/采纳保护未修改；后续需独立修复并补字段术语/否定窗口测试，当前报告 raw/valid 并列。
2. **BD-2/BD-3（高，模型证据理解/过采纳/视觉否决；提示校准问题）**：跨域118750/81a9/3ec3/3c8f 强证据采纳修正（强 onGT 0/6→5/6），但 d079 仅到 Uncertain（仍称毛绒质感自然/无结构解释）；9160/b2ca/7f161 仍拒绝；9b01 真图高响应中低可靠 c1 .827/.535 过度采纳为 Fake/Tampered；16图 3aac真图 .820/.463 新FP、303生成未编辑新FP、024cat编辑变Not tampered；模型偶发反向逻辑（303 “overall Fake→local Tampered”）。本轮不新增控制器规则/不第二轮提示调整，留待§14.198完整回归判断。
3. **BD-4/BD-5（中，真实图弃权与中低可靠利用）**：1feeab/ba155 真图转 Uncertain；high-response/lower-rel 采纳率 8/16→4/15、正确采纳4→1；b2ca/7f161 仍拒。提示“可支持”需模型校准/SFT或后续协议调整，不用硬代码替代。
4. **BD-6（中，PIM 自主复核）**：新增3次 PIM 无明确正确收益、移除2次无损；1feeab LAST CHECK PIM disjoint→Uncertain 无净收益；PIM 历史缓存仍仅离线参考，实际调用/预算事实由 tracker/状态提示保留。
5. **BD-7/BD-8（中，兼容/评测）**：旧 FAST_REAL 常量、旧 coverage/verdict_validation 字段等未清理；16图 B1 1系统失败/2截断、跨域快深小样本；raw/valid 同分母报告，系统失败不混入主动弃权；完整60/80待§14.198。

### 20.3 §14.197 验收结论
- 无新增控制器阈值/强制调用/检查项/采纳门/弃权条件/正则/JSON字段/融合公式/轮次；专家/候选/校验/采纳/报告原文保护逻辑不变；全量 pytest 2206 passed/6 skipped。
- 代表样本上快判跨域9→11/12无新增真实FP；深判强证据采纳/定位显著改善（跨域TP0→4、强onGT5/6、loc_hit0→5），但真实图新FP、弃权、局部F1(16图下降)与既有校验边界表明模型层收益混合；**建议保留分支修改进入§14.198完整60/80配对回归，不合并main/不定版**；若完整回归明显恶化则回退/再校准。

## 21. §14.199.1 冻结前最终审计：全部历史问题当前状态（2026-12-25，只读审计，未改运行时代码）
> 本节保留 §1–§20 全部原编号/原内容，不重写；逐项复核见 `sft_data/controller_final_audit_14199_1_20261225/historical_issue_matrix.csv`（完整列含 V0/V1/修复阶段证据/生产调用链/测试/真实会话/重复实现/边界/建议），主报告 `CONTROLLER_FINAL_AUDIT.md`、`REPORT_14199_1.md`、`repair_plan.md`。状态定义：A=已修复+真实运行验证；B=已修复/代码或离线验证，或行为固定但有残余设计债；C=仍存在/部分修复且影响正确性/有效性/权限；D=重复/遗留/无当前运行影响；E=专家/模型/数据/训练限制。**partial 不作 fixed。**

**总计 87 项：A 4、B 6、C 41、D 12、E 24。** 原 P-01..P-25：A4（P-01/P-04/P-07/P-14）、B5、C10、D3、E3；原 PC-01..PC-10：C9、D1；后续 F/BA/BB/BD/ENG 52项状态见下表。重点：P-02/P-03部分修复仍C；P-04/P-07已真实运行验证A；P-05行为固定但仍多来源B；P-16–P-21为B/C/D混合；PC 9项仍C；新发现 fast 9失败 `verdict_validation_failed` 缺失/abstention错分映射 PC-06/BA-11/P-06（P0-6），certainty 6 accepted failed映射 PC-06/P0-5。

| issue_id | 当前状态 | completion | V0状态 | V1状态 | 当前摘要/风险 | 复核依据/本轮引用 | 与A1fast+B0deep关系 | 建议动作 |
|---|---|---|---|---|---|---|---|---|
| P-01 | A | fixed | conversation/initial image fixed? current V0 initial context single-source; verified 140/140 prompt hashes; all arms include original image and mode task | same as V0; initial_context.py unchanged; 140/140 A1 fast hash verified | fixed+real verified | initial_context.py; traces 560 conversations first turn original image+mode task; audit_common state audit STATE-10; §14.196 baseline | fixed both modes; fast reuses task text; no regression | keep; add context regression to freeze suite |
| P-02 | C | partial | objective validate_measurement_state always-on catches measured->unmeasured/failed/uncalled positive; V0 failures still present in A0 3 (1 local_measured in correction) | V1/current shared layer active; B1 local_measured_claimed_unmeasured 2; uncalled negative not covered; local未检测 false positive | partially fixed; do not mark complete | validation_pipeline.py:478-711; failure17 F17-01/02/11/13/15/17; evidence_citation_audit E-CIT-02/04/10/12 | affects both; false positives and uncalled-negative holes remain | P0/P1 fix regex/negative scope; keep always-on layer; add regression 51724/Imagen4/dafe/sub04 |
| P-03 | C | partial | objective layer implemented & active fast/deep; last_check checks still deep+last_check; fast lacks extra final-only; coverage dual role | same shared validation core; V1 not change validation; 17 failures show objective blocking active in both modes | core fixed, architecture residual | validation_pipeline.py:902-1007; controller.py:5617,6820-7050,7130-7330; failure17; validation_pipeline_matrix.csv | objective always-on fixed; residual LAST CHECK/coverage & fast boundary impact | keep objective always-on; do not re-tie to LAST CHECK; separately fix fast boundary/coverage overlap (P-17/BA-5) |
| P-04 | A | fixed | ValidationCandidateManager adopts only pass; failed corrections recorded not overwritten; 560 real traces final_status correct (17 failed keep raw separately) | same shared ValidationCandidateManager; B1 8/A1 6/A0 3 failed corrections all rejected without silent overwrite | fixed; note no fallback to defective prior candidate by design | validation_pipeline.py:1082; failure17 cases candidate chain; failure17_summary; metric_reconciliation per_image vs trace 0 mismatch | fixed both; 17 failures are explicit system failures not silent overwrite | keep; add regression for correction failure no-overwrite |
| P-05 | B | partial | tracker runtime snapshot integrated; consistency 560/560 consistent; legacy sync still present | V1 same; runtime 560 consistent; no single object | behavior fixed; architecture residual | investigation_state_audit.csv STATE-01/03; runtime_usage_summary; controller tracker sync | tracker authoritative both; legacy duplicate variables remain | keep single runtime snapshot; finish P-16 cleanup later, regression only |
| P-06 | C | partial | review permission unified, client retry separate from turns; fast lacks extra final-only, client retries hidden, 17 failures include fast boundary (F17-01/03) | V1 same; B1 extra final-only 3 all failed; forced 1; fast format retry 278/195 bad attempts; certainty nonblocking | partially fixed; budget/permission asymmetry remains | controller.py:2821,4025,6535,6801,7578,7631,8058; budget_analysis.csv; format_retry_analysis.csv | affects both; fast boundary/format retry and deep extra/certainty gaps remain | fix format/action contract and fast boundary policy; document worst-case; certainty gate decision |
| P-07 | A | fixed | report verbatim/no prefix/no fallback; report_check 560/560 (present,True,False,False); dead normalize helper only | V1 same; 560/560 verbatim preserved; no silent report rewrite | fixed+real verified | controller.py report_check; runtime_usage_summary report_check all arms (present,True,False,False); failure17 report_check | fixed both; dead helper/legacy history only | keep verbatim; remove dead helper later with tests |
| P-08 | C | partial | V0 conflicts; V1 shared semantics added but conflicts remain (fast bare verdict vs Structure B, PIM tool description self-contradiction, rule7 vs corroborate, stale certainty rule, length growth) | V1 partial improvement but conflicts still measurable; prompt hashes verified | prompt conflicts still active; V1 deep not selected | prompt_conflicts.csv PCF-01..10; prompt_inventory.csv; failure17 F17-06 etc; hash checks | A1 fast uses V1 with conflicts; B0 deep keeps V0 conflicts; isolate profiles then fix text | P1 fix PCF-01/04/05/06/07; keep semantic core; no threshold changes without tests |
| P-09 | C | partial | tokenizer has spatial evidence/candidate_status; but 51724 same-region false positive and merged PIM candidates 12/55; legacy compact keys remain | V1 token adds candidate_status/band_meaning but same_region validator unchanged; PIM merged candidate issue persists | active false positive/merged boundary | evidence_citation_audit E-CIT-01/02/15; pim_permission_audit; failure17 F17-10; candidate tokenizer.py:900-980 | A1 fast no local same_region checks normally; B0 deep same_region validator shared; PIM merged candidates affect both | B0 deep must keep V0 tokens; fix validator/shared semantics without changing tokens |
| P-10 | C | partial | duplicated prompt/state notes; V1 fast chars +5413 (+19.50%) despite some dedupe; state note msgs 270/241/282/285 | V1 changes wording/dedup but duplication remains; fast 33,167 chars | duplication persists; cost/attention risk | prompt_inventory.csv; prompt_conflicts PCF-03/08; format_retry_analysis state counts | A1 fast burst cost; B0 V0 deep 44.6k chars; keep per-profile text frozen until measured | P2 compress duplicates only after hash/behaviour tests; don't change V0/V1 baseline payloads silently |
| P-11 | D | not_applicable | dead constants remain (legacy_fast_policy, message_builder FORENSIC_SYSTEM_PROMPT etc); not in active prompt | V1 retains old constants; fast prompt hash excludes them; no runtime effect | legacy only | prompt_inventory hash matches; legacy_fast_policy.py; message_builder constants; PCF-09 | no active effect; isolate/remove later | quarantine/delete dead constants with tests; do not touch active prompt hashes |
| P-12 | D | not_applicable | HALTING_POLICY=v3 active; v1/v2 not executed 560; legacy confidence fields absent in v3 deep/fast records | V1 same; 0 execution of legacy halting; schema v3 | legacy only | budget_analysis config; runtime 560 halting v3; halting_v3.py; controller legacy branch | no active effect | replay-only quarantine; remove legacy confidence from active schemas later |
| P-13 | D | open_architecture | spatial_evidence_audit/investigation_audit still audit-only copies/private imports; our audit uses own pure helpers and does not alter runtime | V1 unchanged; audit-only risk not active failure | architecture/audit risk | state_machine/spatial_evidence_audit.py; investigation_audit.py; audit_common.py | audit-only; no current runtime effect | extract shared pure claim functions later; keep audit read-only until then |
| P-14 | A | fixed | single conversation/trace source; context audit 0 violations 560; initial tasks/images preserved | V1 same; 560/560 context consistent | fixed+real verified | investigation_state_audit STATE-10; traces; context audit; initial_context.py | fixed both | keep; no action required in freeze except regression |
| P-15 | C | open | regexes still active; 17 failures majority regex/scope issues (F17-02/04/05/06/07/08/09/10/11/14); uncalled negative hole | V1 shared validation unchanged; V1 prompt/evidence wording changes trigger some (e.g. 51724 B1 vs B0) | still affects correctness/validity | failure17_summary; evidence_citation_audit; validation_pipeline_matrix; rule inventory B rules | A1/B0 shared regex bugs; must fix before freeze | P0/P1 high-precision structured claim fixes + regression; no broad regex expansion without tests |
| P-16 | B | partial | runtime tracker used & consistent 560, but snapshots/ledger/candidate/outcome rebuilt in multiple places; no single object | V1 unchanged architecture; fast/deep shared state core | behavior fixed; architecture open | investigation_state_audit STATE-01..04; runtime tracker consistency 560 | behavior consistent; architecture debt; preserve runtime tracker | do not refactor before freeze; only add pure projection helpers if needed for fixes |
| P-17 | C | partial | objective layer unified but LAST CHECK/coverage/local_closing/evidence_check still parallel; coverage dual role; double feedback risk | V1 same validation code; V1 notes only; 560 real runs have LAST CHECK counts huge (coverage 97/96, etc.) | active overlap/multiple feedback | validation_pipeline_matrix; runtime_usage_summary last_check_kinds; controller.py:2821/5669/5744; failure17 | both modes share; A1 fast only preclose/fixed Real review not LAST CHECK; B0 has full LAST CHECK | P1 define single ReviewPlan/FeedbackPlanner; delete duplicate legacy paths after regression |
| P-18 | B | partial | prompt still assembled message_builder+config+legacy restore+controller notes; V1 adds evidence_semantics; hashes recorded per prompt | V1 has more sources (evidence_semantics/candidate_policy); fast/deep unified via request_mode but no explicit profile; migration needs profiles | prompt source fragmentation active but controlled by hashes | prompt_inventory.csv; version_migration_matrix MIG-02/08/16; git diff 6 files | must add explicit profile isolation for A1fast+B0deep; no single PromptBuilder yet | P1 implement profile manifest/PromptSpec before freeze; keep V0/V1 exact hashes |
| P-19 | C | partial | tool dispatch/status/tokenizer/rectifier logic works 560 with 0 unavailable/duplicate/failure; token schema still many keys; no ToolOutcome enum | V1 changes PIM/token notes only; interface split remains; versioning needed for profiles | partial; tokenizer/notes version coupling | runtime_usage_summary all arms; evidence_citation_audit E-CIT-15; migration MIG-06/07 | A1 fast uses V1 tokenizer; B0 V0; merged PIM candidate risk active | keep current interfaces; add profile parameter & golden tokens; don't rewrite executor before freeze |
| P-20 | B | partial | final snapshot frozen, synthesis fields/evidence checks present 560; no single FinalizationSnapshot lifecycle | V1 same; synthesis executes deep only; B1 132 completed/8 skipped failed verdicts | behavior fixed; architecture residual | investigation_state_audit; runtime_usage_summary synthesis B0 140/B1 132; controller._run_independent_synthesis | behavior present; lifecycle object not formed | keep read-only finalization ordering; no big-bang object before freeze |
| P-21 | B | partial | report verbatim verified 560; synthesis naturalize only input; compatibility whole_image_generation attached; mutation contract not explicitly documented | V1 report unchanged; same shared code | behavior fixed; contract documentation residual | report_check 560; controller._attach_joint_fields; synthesis_report.py; failure17 report fields | no silent report edit in new runs; contract docs still pending | document frozen-field contract in final design; keep report verbatim |
| P-22 | E | open | model behavior remains; §14.198 17 failures largely engineering but ENG-03/04 and adoption issues; B1 85 vs B0 94 | V1 improved strong recall but over-adoption/real FP; model capability issue | model capability/data limitation | failure17 summary (raw correctness etc); ENG-03/04; §14.198 summary merged136; KNOWN_ISSUES BA-8/BB-9 | model/calibration limitation; not controller fix | SFT/calibration/new holdout after engineering freeze; no hardcoded labels |
| P-23 | C | partial | V0 PIM semantics fragmented; uncalled negative missed; merged candidate; V1 shared PIM review adds autonomy but 12/55 merged candidate and B1 51724 false same-region remain | V1 fast PIM 33→1 (prompt/autonomy, permission same); B0 9→B1 12; no PIM-first; offline cache not model-visible | engineering + model partial | pim_permission_audit.csv; evidence_citation_audit E-CIT-01/02/04/15; failure17 F17-10/13/17; prompt conflicts PCF-04/07 | both modes share negative/merged bugs; V1 deep changes PIM notes (not selected if B0 kept) | P1 fix uncalled negative + merged candidate semantics; keep autonomous permission; no forced PIM |
| P-24 | E | open | internal YX convention unchanged; no new coordinate fix in 14.198; bbox outputs sometimes wrong vs GT (BB-4/BB-11) | V1 shared spatial evidence semantics changed; coordinate convention unchanged; B0 keep V0 | model/data limitation | KNOWN_ISSUES BA-10/BB-4/BB-11; evidence_citation_audit curated rows; §14.198 loc_hit | model/domain limitation; not 17-failure root cause | defer prompt example/structured adapter/independent eval; no freeze change |
| P-25 | E | open | no SFT performed; 260/2000 not run; 140 dev set reused; cross80 observation-only 4 samples | same; no training; SFT deferred after freeze | SFT/data limitation | all | model/data/SFT limitation; keep 140 as dev not holdout | defer SFT/new holdout to §14.204; freeze engineering first |
| PC-01 | C | partial | V0 conflict exists; V1 shared semantics uses corroborate/strengthen support but rule7 still bans 共同支持; synthesis V1 still says 可分别或共同支持 | V1 changed text but conflict persists; prompt hashes verified | active prompt conflict | prompt_conflicts PCF-06; evidence_citation_audit E-CIT-01; prompt_before/after rule7+synthesis lines | A1 fast/B0 deep both have rule conflicts; no direct F17 system failure causality alone | unify terminology: allow separate support/overlap, forbid cross-task mutual proof; adjust coverage/rule7/test |
| PC-02 | C | partial | V0 state note + coverage; V1 conditional action wording but fast still no LAST CHECK; deep LAST CHECK closing_gap 7/12, coverage 97/96 checks | V1 text softened; same checkers; runtime LAST CHECK still many | active semantic tension / feedback volume | runtime_usage_summary last_check_kinds; validation_pipeline_matrix; prompt_inventory state note; controller.py:5630/5906/5985 | B0 deep affected by closing_gap/coverage (7/12,97/96); A1 fast only preclose one-shot | keep LAST CHECK semantic; unify closing criteria and budget; avoid forcing calls; policy docs |
| PC-03 | C | partial | V0 repeated local hints; V1 adds conditional action/PIM autonomous; still LAST CHECK local hints; no forced PIM observed | V1 fast/deep PIM calls dropped/autonomy; B0 9 PIM; model sometimes over/under calls | policy tension partially mitigated | pim_permission_audit; prompt_inventory; runtime_usage_summary expert_calls/single_expert | A1 fast single expert 40/140; B0 deep single 7/140; permission unchanged | clarify sufficiency conditions; remove duplicated pressure; keep model autonomy; no PIM hard rules |
| PC-04 | C | partial | V0 contradictory lines; V1 shared semantics explicitly allows strong independent support; still specific counter-evidence requirements | V1 improves strong recall but over-adoption/visual reject remains (BD-2/BD-3/ENG-03/04) | prompt/model boundary | prompt_conflicts PCF-03/08/10; failure17 F17-05/10; KNOWN_ISSUES BD-2/3 | A1 fast uses V1 semantics; B0 uses V0 (old conflict) if migrated | isolate profiles; keep semantic redline; do not hardcode labels; calibrate/SFT later |
| PC-05 | C | partial | V0/V1 prompt PIM tool description self-contradictory; PIM token no reliability; V1 shared PIM review; merged candidate ambiguity | V1 did not fix tool text; PIM fast 33→1; deep 9→12; PIM first 0 | active prompt conflict + candidate semantics | prompt_conflicts PCF-04/07; pim_permission_audit; failure17 F17-10/13/17; evidence_citation_audit E-CIT-15 | both V0/V1 prompts; B0 V0 PIM text must be corrected if shared fix; permission same | fix PIM tool description contradiction; explicit own vs merged; keep no forced PIM |
| PC-06 | C | partial | V0 mixed; V1 state notes updated; shared validation now distinguishes measured/failed, but uncalled negative missing and certainty nonblocking; fast abstention audit misclassification | same + V1 PIM autonomy; 6 accepted certainty failures; fast 9 failures missing verdict_validation_failed | active validity/audit issue | investigation_state_audit STATE-05/06/07; failure17; evidence_citation_audit E-CIT-02/04/10/12 | shared state/validation; fast audit bug plus uncalled negative; B0 deep LAST CHECK also mixed | P1 fix verdict_validation_failed propagation & certainty acceptance; unify state enum; no silent normalization |
| PC-07 | C | partial | V0 shared builder/constants; V1 mode-specific prompt assembly improved but shared semantics/candidate notes/tokenizer files couple modes; fast prompt 33.2k includes deep concepts/certainty remnant | V1 fast/deep prompts differ but shared modules; mixing profiles will crosstalk; needs profile switch | active cross-mode risk | prompt_conflicts PCF-01/02/03/08; version_migration_matrix MIG-02/05/06/07/08/16 | A1/B0 migration must isolate profiles; don't use V1 deep or V1 candidate_policy for B0 | implement explicit immutable profile manifest; hash tests; fast/deep separate builders |
| PC-08 | D | not_applicable | V0 legacy constants/compact keys; V1 part cleaned but old constants still; new token keys/candidate_status; legacy same_region_support still possible | V1 tokenizer adds band_meaning/candidate_status, scope field order; names mostly consistent; dead constants remain | legacy/naming debt | prompt_conflicts PCF-09; prompt_inventory; migration MIG-06/07; legacy_fast_policy.py | legacy/no current failure; preserve names in profile migration | clean dead constants after freeze; version token schema in frozen profiles |
| PC-09 | C | open | V0 thresholds duplicated; V1 shared semantics repeats 0.75/0.60/0.90 across modules; ledger legal threshold scope bug causes F17-04/05/07/08/14 | V1 adds shared text with thresholds; code candidate_policy unchanged; false threshold findings active | active threshold validation bugs | prompt_conflicts PCF-10; evidence_citation_audit E-CIT-05..08; evidence_ledger.py:545-946; failure17 | A1/B0 both share ledger bugs; prompt repeated values increase model quoting risk | P0/P1 single threshold source + ledger scope fix; tests for 0.4/0.6/0.75/0.9/inequalities |
| PC-10 | C | partial | V0 deep 44.6k/fast27.8k; V1 deep45.8k/fast33.2k (+19.5% fast); duplicate blocks/shared semantics; state/evidence token repeated | V1 prompt chars grew on both modes; no new compression; fast retry adds failed attempt tokens | cost/context active; no isolated label causality | prompt_inventory.csv section shares; prompt_conflicts PCF-03/08; format_retry_analysis token pct | A1 fast context burden; B0 V0 large; keep frozen until measured; compression candidate | P2 compression later with prompt hash/regression; do not change V0/V1 payload in freeze fix without A/B |
| F-1 | C | open | 未修；V0/V1 shared | same shared | active duplicate of BA-1 (preserve F-1 id) | failure17 F17-13/17; evidence_citation_audit E-CIT-02/04; KNOWN_ISSUES BA-1/BB-3 | same as BA-1 | fix uncalled negative claim check |
| F-2 | C | partial | fast回归已由§14.198 A0/A1 all140补上；fast objective active → 9 fast system failures | same trajectory affects A1 fast | real fast regression now present; boundary residual | failure17 A0 3/A1 6; format_retry_analysis; metric_reconciliation | A1 fast has 9 formal failures (incl false rejects); B0 deep 0 failures | fix false rejects; keep fast real regression gate |
| F-3 | C | partial | V1 partly reduces duplicates but conflicts/dead constants persist | V1 changed text; conflicts remain | active duplicate of BA-4 | prompt_conflicts PCF-01..10; prompt_inventory; legacy_fast_policy | A1 uses V1 fast; B0 must use V0 text | fix PCF list; isolate profile; clean dead constants |
| F-4 | C | partial | not fixed; coverage dual role + legacy regex parallel | V1 same validation code | active architecture/overlap | validation_pipeline_matrix; runtime_usage_summary LAST CHECK; controller coverage | B0 deep heavy coverage checks 97/96; A1 fast preclose | unify ReviewPlan/coverage split after freeze |
| F-5 | C | partial | 51724 A0 merged candidates; V1 token adds candidate_status but 12/55 PIM calls merged | V1 tokenizer notes changed; merged candidates persist | active duplicate of BA-3 | evidence_citation_audit E-CIT-15; pim_permission_audit; failure17 F17-10 | A1/B0; merged risk 12/55 calls | fix PIM own/merged semantics in profile-safe tokenizer |
| F-6 | D | not_applicable | audit modules still import private controller helpers; halting v1/v2 inactive | V1 unchanged | legacy/no current runtime impact | spatial_evidence_audit.py; halting_v2.py; runtime 0 legacy execution | no active failure | quarantine/refactor audit helpers later |
| F-7 | D | not_applicable | old B0/A0 history only; new A1/B1/re-run report_check 560 all verbatim | V1 same new behavior | historical observation | runtime_usage_summary report_check; metric_reconciliation cross discrepancy; old history read-only | no current impact if historical records labeled old | document only; do not rewrite history |
| BA-1 | C | open | 未修 shared | same shared active | active high | failure17 F17-13/17; E-CIT-02/04; STATE audit; B0 51724 pass | affects A1/B0 equally | fix validator claim scope; test 51724/B0/B1 |
| BA-2 | C | partial | §14.198 A0/A1 140 real run completed; 9 fast formal failures incl false reject and boundary | V1 fast same objective/format issues | regression now completed, boundary residual | format_retry_analysis; failure17 A0 3/A1 6; budget_analysis | A1 fast inherits format/boundary/false rejects; B0 deep 0 failures | fix P0/P1 fast false rejects/format; keep regression |
| BA-3 | C | partial | merged candidate 12/55 in §14.198; V1 candidate_status not eliminate | V1 tokenizer changed; merged boundary persists | active | evidence_citation_audit E-CIT-15; pim audit; failure17 F17-10 | B0/V0 and A1/V1 both | fix own/merged token semantics with profile tests |
| BA-4 | C | partial | V1 partially changes; still conflicts/dead constants; lengths increased | V1 partial | active | prompt_conflicts; prompt_inventory; migration MIG-16 | A1 V1 fast conflicts; B0 V0 deep conflicts | fix PCF priority; add profile manifest; clean dead constants |
| BA-5 | C | partial | not fixed; objective active plus LAST CHECK parallel; counts high | V1 same validation; notes only | active | validation_pipeline_matrix; runtime_usage_summary; STATE-08 | B0 deep coverage 97/96; A1 fast preclose/RReal | unify objective vs semantic review; split coverage |
| BA-6 | D | not_applicable | legacy halting inactive; no mutation contract explicit; report verbatim verified | V1 same | legacy/architecture | budget_analysis; report_check; migration MIG-09-15 | no current runtime failure; architecture residual | quarantine old; document contract |
| BA-7 | D | not_applicable | §14.198 adds 140 paired data; still dev set, old records mixed; cross12/64/76 solved | V1 same | evaluation boundary | metric_reconciliation; summary.json document; evidence_citation_audit | no runtime effect; apply dual口径 consistently | document and use independent holdout later |
| BA-8 | E | open | models still misadopt/reject; §14.198 B1 formal 85 vs B0 94 and ENG-03/04 | V1 improved strong recall but over-adoption/tradeoff | model limitation | summary.json; failure17 raw; KNOWN_ISSUES ENG-03/04; BD-2/3 | model capability, not controller fix; B0 baseline preferred for deep? note combo doesn't fix | SFT/calibration/new data; no hardcoded labels |
| BA-9 | E | open | domain weaknesses persist (doc/face/natural/resized); cross80 performance low | V1 prompt doesn't fix expert domain | expert/data limitation | §14.198 summary cross80; KNOWN_ISSUES BB-6/7/8 | expert/data limitation | new experts/datasets/standardization; not freeze controller rule |
| BA-10 | E | open | no coordinate convention change; spatial heuristics/text remain | V1 adds spatial note semantics only | model limitation | KNOWN_ISSUES BB-4/BB-11; evidence audit; loc_hit metrics | model/prompt limitation; watch bbox IoU | prompt example/structured adapter/independent eval after freeze |
| BA-11 | C | partial | abstention reasons present; new fast audit bug misclassifies validation failures; accepted Uncertain B0 7/B1 11 | V1 same model/abstention; audit fast gap | active audit bug | investigation_state_audit STATE-05/06/07; runtime_usage_summary active_uncertain | affects A0/A1 fast audit; B1 failures correctly system failure | fix verdict_validation_failed propagation; keep active vs system separation |
| BA-12 | E | open | not done; 260/2000 not run; 140 dev reused | same; SFT deferred | SFT/data limitation | metric_reconciliation; KNOWN_ISSUES | deferred; no SFT this round | SFT later with new holdout; no mixing 60/80 |
| BB-1 | C | open | not fixed; validator still lacks budget/tool-availability claim check; strict 14.198 scan 0 hits but historical real case | V1 shared validation unchanged; same gap | active under-check | evidence_citation_audit E-CIT-11; KNOWN_ISSUES BB-1/ENG-05; failure17 F17-06 | affects both; hidden under-check | add structured budget/tool availability claims; exclude sufficiency sentences |
| BB-2 | B | fixed | audit now separates actual calls/offline cache; pim_invocations 55 independent verified; offline_visible False | V1 same; audit/workbench separation implemented in our audit | audit fixed/verified; offline cache diagnostic | pim_permission_audit; metric_reconciliation; evidence_citation_audit GT isolation; independent event count 55 match | use actual call flags; offline potential never model visible | keep separation in workbench/report; no runtime change |
| BB-3 | C | open | not fixed; B1 51724 failed same_region (over-check) and B0 51724 passed with uncalled negative | V1 same validator; B0/V1 trace evidence | active | failure17 F17-10; E-CIT-02/04; STATE audit; B0/B1 51724 | same as BA-1/BD-1; B0 B1 asymmetry | fix uncalled negative + same_region scope together |
| BB-4 | D | not_applicable | single bbox threshold remains project rule; mask not formal loc_hit | V1 same | evaluation boundary | KNOWN_ISSUES BB-4; metric_reconciliation loc_hit defined bbox IoU>=0.1; §14.198 loc_hit | metric definition boundary; no runtime change | document both bbox/mask metrics in reports; keep primary rule |
| BB-5 | C | open | candidate delivery still top-N/merge; PIM merged 12/55; no token ranking redesign | V1 tokenizer reorder fields but not candidate selection | active evidence boundary | E-CIT-15; pim audit; KNOWN_ISSUES BB-5 | both modes; evidence loss risk | audit candidate top-k/rank merge boundary; preserve full candidate audit; profile-safe |
| BB-6 | E | open | not fixed; expert model/data limitation | V1 prompt not change experts | expert/data limitation | KNOWN_ISSUES BB-6; §14.198 cross80 low recall; expert outputs | expert limitation; not controller fix | new expert/data later |
| BB-7 | E | open | not fixed; thresholds intentionally unchanged; offline correlation | V1 shared semantics changes prompt only; threshold functions unchanged | expert/threshold limitation | KNOWN_ISSUES BB-7; prompt conflicts PCF-10; summary loc | expert/threshold limitation; no runtime threshold change | research/calibration later; don't hardcode labels |
| BB-8 | E | open | 140 dev reused, 4 observation-only excluded; no new holdout | V1 same | data limitation | metric_reconciliation denominator_note; KNOWN_ISSUES BB-8 | data limitation; keep denominator labels | new independent data/holdout later |
| BB-9 | E | open | model behavior errors remain; §14.198 ENG-03/04; 17 failures some raw wrong | V1 improves strong recall but introduces over-adoption/real FP | model limitation | summary.json; failure17; KNOWN_ISSUES ENG-03/04 | model limitation | SFT/calibration; no hardcoded label rules |
| BB-10 | E | open | model behavior remains; 73/136 mention non-strong | V1 shared semantics may reduce but still threshold dependence | model limitation | KNOWN_ISSUES BB-10; summary.json; prompt conflicts PCF-10 | model limitation | calibrate/SFT; clarify non-strong not necessary; no label rule |
| BB-11 | E | open | model citation/location errors; PIM 0 new hit actual calls vs offline potential | V1 token semantics changed but citation errors persist | model/citation limitation | evidence_citation_audit; pim_permission_audit; §14.198 localization | model/citation limitation; offline potential not causal | SFT/audit; keep actual vs offline separation |
| BD-1 | C | open | V0/V1 same validator; B1 failure; B0 similar pass; active | V1 used V1 prompt/token but validator unchanged; false positive | active high | failure17 F17-10; evidence_citation_audit E-CIT-01; B0/B1 51724; controller.py:1808-1835,2021-2323 | A1 fast? same_region only deep local? fast has no local/same_region checks normally; shared function active deep; B0 deep also risk | fix field-name/negation scope + regression |
| BD-2 | E | open | model behavior limitation; V1 improved strong recall but still rejects some | V1 partial prompt semantic change; not engineering fix | model limitation | KNOWN_ISSUES BD-2; summary.json; ENG-04 | model limitation; B0 baseline deep has own visual reject issue too | SFT/calibration; no controller label rules |
| BD-3 | E | open | model behavior; V1 new real FP | V1 prompt may increase over-adoption; model issue | model limitation | KNOWN_ISSUES BD-3; summary.json; ENG-03 | model limitation; A1 fast uses V1 prompt but fast no local; deep B0 V0 not V1 | calibrate; no hard labels; evaluate in new holdout |
| BD-4 | E | open | model behavior; not fixed | V1 changes abstention calibration | model limitation | KNOWN_ISSUES BD-4; summary abstain | model limitation | SFT/calibration |
| BD-5 | E | open | not fixed; model behavior | V1 more open prompt but recall/F1 still low | model limitation | KNOWN_ISSUES BD-5; summary local metrics | model limitation | calibrate/SFT; no hardcoded response*reliability |
| BD-6 | E | open | PIM calls fast 33→1, deep 9→12; 55 calls; 12/55 merged; offline potential not causal | V1 autonomy text changes calls; no net proven benefit | model/routing limitation | pim_permission_audit; summary PIM | model/routing; permission same; don't force PIM | keep autonomy; audit calls; no forced PIM rule |
| BD-7 | C | partial | V1 adds shared module but duplicates remain, old constants remain; prompt hashes verified | V1 partial; legacy constants still | active prompt/maintenance | prompt_conflicts; prompt_inventory; migration MIG-16 | A1 uses V1 fast; B0 must use V0 text | single source/profile manifest; clean dead constants later |
| BD-8 | E | open | §14.198 provides 140 paired; still dev subset, B1 failures/truncations; raw/valid both reported; old failures skipped_b1 | V1 same; 17 failures correctly raw/formal separated | data/eval limitation | metric_reconciliation; summary.json; failure17 | evaluation/data limitation; don't call cross12 generalization | keep dual口径; new holdout later |
| BD-9 | E | open | not executed; deferred | V1 same | deferred limitation | KNOWN_ISSUES BD-9; metric_reconciliation | deferred research/data | new holdout/SFT later |
| ENG-01 | C | open | active; same as BD-1 | same validator shared | active | failure17 F17-10; E-CIT-01 | B0/A1 shared risk; B0 51724 similar sentence passed | fix same_region field/negation; regression |
| ENG-02 | E | open | model behavior; no controller rule enforces overall Fake->local Tampered; prompt only local Tampered->overall Fake; truth Fake/Not tampered cases | V1 prompt semantics changes but issue persists | model/prompt calibration | summary.json; KNOWN_ISSUES BE.2; failure17? none directly (not validation failures) | model logic/calibration; audit prompt ambiguity; not a false-reject validator bug | clarify local/overall conditional rules; calibrate; no hard labels |
| ENG-03 | E | open | model behavior; 17 failure not directly but many raw wrong; summary | V1 prompt more open; still mixed | model limitation | summary.json; KNOWN_ISSUES BE.2 | model limitation | SFT/calibration; no hard labels |
| ENG-04 | E | open | model behavior; persists in B0/B1 | V1 partial prompt improvement | model limitation | summary.json; KNOWN_ISSUES BE.2 | model limitation | SFT/calibration; no hard labels |
| ENG-05 | C | open | validator gap remains despite 0 strict hits in 14.198; BB-1 historical | V1 same gap | active under-check gap (no 14.198 hit yet) | evidence_citation_audit E-CIT-11; STATE; KNOWN_ISSUES BB-1/ENG-05 | shared under-check; add structured budget/tool claim | fix claim validation; avoid loose keyword false positives |
| ENG-06 | C | open | active; V0/V1 both; bare verdict normal-mode rejection; client retries succeed | V1 195 vs V0 278; still high | active high cost/format | format_retry_analysis.csv; prompt_conflicts PCF-01; budget_analysis | A1 fast directly; B0 deep unaffected (14/12 repetition) | fix normal/final bare-verdict contract/prompt; measure tokens |
| ENG-07 | C | open | active; V1 fast prompt growth | V1 only (A0 old) | cost active; no isolated label causality | prompt_inventory; PCF-03; format_retry_analysis | A1 fast uses bigger prompt; B0 V0 deep 44569; compression deferred | compress/dedup later with hash+regression; don't change freeze V1/V0 text without tests |
| ENG-08 | D | not_applicable | active generation truncation but all recovered by retries; no formal failure | V1 12 vs V0 14; recovered | observed no formal impact | format_retry_analysis; runtime_usage_summary truncated_calls | no formal failure; model/backend output limitation; monitor | keep retry/audit; don't change budget; investigate if formal failures |
| ENG-09 | E | open | model/routing behavior; fast 33→1, deep9→12; offline potential not causal | V1 autonomy prompt changed PIM usage | model/routing limitation | pim_permission_audit; summary PIM | model/routing; permission same | audit/calibrate; no forced PIM rule |
| ENG-10 | D | not_applicable | old main records only; new 560 verbatim; no current runtime effect | V1 same | historical observation | runtime_usage_summary report_check; F-7/BB-2 | historical only | document old vs new; no rewrite |
| ENG-11 | C | open | active; merged candidate 12/55 actual §14.198 PIM calls; tokenizer unchanged structurally | V1 tokenizer changes notes but merged persists | active | evidence_citation_audit E-CIT-15; pim_permission_audit; failure17 F17-10 | both modes; fix profile-safe tokenizer/candidate semantics | explicit own/merged candidates + reliability absence; tests |
| ENG-12 | D | not_applicable | still open; legacy inactive, duplicate state validated consistent 560 | V1 same | legacy/duplicate debt | investigation_state_audit STATE-01..04; prompt legacy constants; migration MIG-09..15 | no current runtime failure; architecture cleanup after freeze | quarantine legacy, add profile; avoid refactor before freeze |
| ENG-13 | C | open | V0 A0 3; V1 A1 6/B1 8; shared validator root causes; 9 false rejects; all technical cause mapped F1-F9 | V1 14 failures vs V0 3; new V1 prompt/tokenizer changes affect failures but validator shared | active top priority | failure17_summary/cases; REPORT_14199_1; repair_plan | A1 6 failures incl 4 raw correct false reject; B1 8 (1 clear protocol/primary, others mixed) | P0 fix 17 breakdown root causes; replay; acceptance rerun; keep all failure records |

**本轮新增/更新结论**：17 formal failures逐案见 `failure17_summary.json`/`failure17_cases/`；LAST CHECK/权限/提示/预算/统计/迁移见同名CSV；工作台 `sft_data/controller_final_audit_14199_1_20261225/review/index.html` + ZIP sha；冻结前修复清单 `repair_plan.md`。本轮未实现任何修复，等待用户确认后再进入§14.199.2。
