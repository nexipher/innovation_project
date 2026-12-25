# 图像取证 Agent 控制器最终设计（§14.199.1）

> 本文**严格区分**“当前实际实现（as-is）”与“建议设计（to-be）”。当前实现行号/行为见 `CONTROLLER_FINAL_AUDIT.md` 与 `sft_data/controller_final_audit_14199_1_20261225/` 审计产物；本文推荐设计**尚未落地**，不描述为现有功能。目标是最小改动、保留模型最终决策权、冻结前可验证。

## 1. 当前实际架构（as-is）

```
main.py / runner
  ├─ config.py: MAX_MODEL_TURNS=6, MAX_EXPERT_CALLS=5, TURN_COST_WEIGHT=0.5
  ├─ mllm/runtime_profiles.py: fast batch c6; deep vLLM c4 (max_model_len65536, seq4, batch8192, prefix cache, gpu .78)
  ├─ mllm/initial_context.py: FAST_INITIAL_TASK / DEEP_INITIAL_TASK / artifact匿名
  ├─ mllm/message_builder.py: build_forensic_prompt (V0/V1 fast/deep) + synthesis prompt
  ├─ mllm/qwen_client.py / vllm_client.py: generate(); client max_retries=2; 格式诊断; 独立synthesis generate_independent_report
  ├─ state_machine/controller.py ForensicStateMachine.run:
  │    loop(<MAX_MODEL_TURNS+1) → protocol_mode(normal/final) → _generate_model → Parser.diagnose/parse
  │    → tool dispatch (expert registry probe/trufor/pim; duplicate/unavailable/failure checks)
  │    → EvidenceTokenizer + EvidenceRectifier/Consistency + candidate_regions + InvestigationTracker
  │    → model-visible token/images/state note/hints → next turn
  │    → verdict: 标签一致性gate / evaluate_objective_facts(always-on) / LAST CHECK(deep last_check; fast fixed preclose+Real review)
  │    → feedback merge / review permission / inline correction / forced closing / emergency / extra final-only(deep local)
  │    → ValidationCandidateManager / final_verdict / final_status / snapshot
  │    → _run_independent_synthesis (deep only) → records/trace/audit/eval
  ├─ state_machine/validation_pipeline.py: validate_measurement_state/primary_evidence/label_consistency/evaluate_objective_facts/ValidationCandidateManager
  ├─ utils/evidence_ledger.py: numeric/threshold/attribution/direction findings
  ├─ utils/coverage.py / certainty.py / parser.py / eval_metrics.py / joint_verdict.py
  ├─ state_machine/investigation_state.py / investigation_audit.py / abstention_reasons.py / final_status.py / halting_v3.py
  └─ state_machine/candidate_policy.py / evidence_semantics.py(V1) / legacy_fast_policy.py / synthesis_report.py
```

**实际职责混杂点**：
- `controller.py` 同时做 loop/protocol/tool dispatch/状态提示/反馈合并/objective调用/LAST CHECK/纠正/采纳/最终记录（约 5,200+ 行主 `run` 及 helpers）。
- `coverage.coverage_issues` 同时输出客观标签/覆盖与主观充分性（P-03/BA-5/F-4）。
- `_local_closing_gap`（controller）与 `validate_measurement_state`（validation_pipeline）并行 regex：同类状态可能出现不同 issue。
- `_state_note` / `_tool_status` / `EvidenceLedger` / `coverage` / `LAST CHECK` / synthesis 从同一 tracker snapshot 派生但各自重算；runtime tracker 一致（560/560）但没有单一对象。
- V0/V1 提示/证据/候选/note 差异落在同一组模块常量与代码路径中（6文件）；无显式 profile 机制；全局应用 V1 会改变 B0 deep。
- fast/deep 失败记录字段不完全一致：fast 失败路径缺 `verdict_validation_failed`，abstention 审计错分（P0-6）。
- certainty_check 不阻塞且最终 certainty 被归一 None（P0-5）。
- PIM 工具描述自相矛盾；PIM merged candidate 12/55 调用；未调用 PIM 负向句验证缺失（P0-4/PCF-04/BA-3/ENG-11）。

## 2. 推荐最终职责划分（to-be，围绕十项职责，不强制大重构）

保持现有模块，新增**薄接口/策略选择**并逐步收口，不把 controller 重写成新框架。

| # | 职责 | 推荐模块/接口 | 当前已有可复用 | 需要最小整理 | 明确不做什么 |
|---|---|---|---|---|---|
|1|Request / Mode Configuration|不可变 `RuntimeProfile` manifest（fast=V1_14197 bundle；deep=V0_14196 bundle）+ main/runner 解析；记录profile id/hashes到metadata|main.py/config/runtime_profiles/tests|新增profile参数与hash断言；逐步替换环境开关隐式读取|不在每session动态混搭profile；不改专家阈值/模型|
|2|Investigation State|`InvestigationTracker` runtime snapshot为唯一事实源；提供只读 views供 state_note/tool_status/Ledger/coverage/LAST CHECK/synthesis/audit；显式事件枚举（requested/executed/measured/failed/duplicate/unavailable/budget/closure）|investigation_state.py已实现tracker+events+snapshot；560一致|移除/legacy兼容变量只写；`measured_sources/failed_sources` 改只读view；fast `verdict_validation_failed`传播到final_status/abstention|不再从evidence_chain重复推测测量状态（允许缓存/审计重建但标记offline）|
|3|Evidence Representation|`EvidenceToken`/`EvidenceView`（raw measurement、candidate、bbox/mask、spatial relations、per_source、own/merged边界、reading/note版本）；`EvidenceLedger`为纯函数客观事实检查器|EvidenceTokenizer/candidate_regions/rectifier/consistency/Ledger已实现|PIM token显式`own_candidate` vs `merged_spatial_relation`；P0-1阈值/归属/不等式/指代修复；profile化tokenizer V1/V0；token/notes golden|不改原始专家数值/mask/空间关系算法；不把LLM文本当测量|
|4|Prompt Construction|按profile构建 system/initial/user-state/hints/correction/forced/extra/synthesis；共享语义仅fast V1；deep V0精确保持；单一来源/模块份额可统计|message_builder/evidence_semantics/legacy_fast_policy/initial_context|不可变profile bundle与精确hash/synthesis hash测试；P1-3消除PIM描述矛盾/fast certainty残留/rule7术语；清理死常量；提示模板版本化|不改 B0 deep/synthesis 文本；不在prompt里新增硬编码阈值复制；不解除/增加工具权限|
|5|Action Protocol|统一协议层：normal/final动作契约（单动作、call/verdict互斥、裸verdict接受策略统一）、Parser格式诊断与客户端重试分离于controller turn|utils/parser.py + qwen_client|P1-1统一normal/final裸verdict与initial/FAST文案；保留格式失败重试但明确attempt/stage和成本；不要多动作放宽|不让parser改标签/补字段；不静默修复语义|
|6|Objective Validation（always-on必要）|`evaluate_objective_facts`单一入口：measurement state、primary_evidence、EvidenceLedger、same_region/structured region、label consistency、report missing、certainty(deep)；`ValidationCandidateManager`只adopt pass|validation_pipeline/evidence_ledger/controller objective wiring|P0-1..4/P0-5/P1-2修复；错误分类为defect/ambiguous/warning；精确反馈数字来源豁免；不通过LAST CHECK开关关闭|不把视觉充分性/补测判断硬编码为标签规则；不以GT改规则|
|7|LAST CHECK（语义复核）|`PolicyProfile.last_check`可配置：closing_consistency/local_closing/closing_gap/coverage_review(仅主观部分)/candidate_exclusion；输出review entry，不直接改标签；fast profile固定preclose/fixed Real review（非deep LAST CHECK）|controller LAST CHECK helpers/_review_permission_decision|把`local_closing`与objective测量状态重叠部分归一到objective；coverage拆客观/主观；`ReviewPlan/FeedbackPlanner`按issue key合并去重，明确阻塞/建议/仅重写|不把客观事实/标签一致性放进可关闭LAST CHECK；不强迫模型采纳某标签；不无限重复同证据反馈|
|8|Finalization|显式 `FinalizationSnapshot`/采纳链：候选(raw/parsed/protocol/legal/objective/adopted/rejected_reason)保留；纠正只采纳重验pass；forced/extra边界清晰；fast/deep字段一致；report verbatim/report_check；final_status/abstention统一|ValidationCandidateManager/final_status/controller correction/forced/extra|P0-6字段修复/abstention；P0-5 certainty采纳边界；预算边界文档+测试；明确mutation contract（仅兼容投影写whole；raw/report不动）；不默认要求所有P2清完|不静默改标签/report；不以纠正失败丢弃可审计raw；不把反事实当正式成绩|
|9|Independent Synthesis|deep只有合法accepted verdict才调一次独立synthesis；输入冻结 verdict/report/evidence digest/原图；不改变final标签/report/evidence；失败/跳过单列synthesis_status/report_generation_failed|controller._run_independent_synthesis / synthesis_report / message_builder|保持V0 synthesis prompt给B0；记录synthesis与final字段digest；失败不影响已accepted检测指标（单列）|不让synthesis改判、补引用或覆盖report；不对fast运行synthesis|
|10|Audit / Evaluation|只读：trace/audit/abstention_reasons/investigation_audit/evidence_audit/dual metrics/工作台；运行时审计模块不反向依赖controller私有函数|investigation_audit/abstention_reasons/final_status/eval_metrics/scripts|P0-6 abstention修复；抽公共纯函数依赖；`abstention_reasons`显式读取validation_failed；eval dual口径文档化（raw/formal/SF/active Uncertain/offline cache分离）|不让审计回流决策；不改历史records/traces/GT/mask/cache；不把offline PIM potential当模型输入|

## 3. 规则归属决策（保留/转LAST CHECK/转审计/删除兼容）

- **必须保留为强制（always-on objective/protocol/label）**：结构/协议/标签枚举/单动作/final拒call；measurement_state（实测/未测/失败）；primary_evidence存在性；EvidenceLedger数值/阈值归属/方向；same_region/structured region事实引用；local Tampered→overall Fake一致性；report missing；P0-5 certainty（建议纳入）；强制/extra/emergency同套客观校验。
- **保留为 LAST CHECK 语义复核（可配置，不直接改标签）**：未试工具解释/closing_consistency、closing_gap、candidate_exclusion、coverage主观充分性、local_closing语义部分、fast fixed Real review/preclose（fast profile固定）。这些输出 review entry + permission，模型自主决定改判/补测/解释。
- **仅审计不阻塞**：candidate_adoption_audit、local_downgrade_audit、review_action_permission_audit、investigation_audit/abstention_reasons、evidence_audit/spatial_evidence_audit、PIM增量/离线potential、synthesis检查（失败记录不撤销accepted）。注意：其中审计字段要修真实错误（P0-6）但不能反向阻塞标签。
- **可安全合并/统一**：`validate_measurement_state` 与 `_local_closing_gap` 测量缺失分支；同区/structured region共享纯 claim 函数；feedback合并/去重统一ReviewPlan；coverage拆客观/主观；`measured_sources/failed_sources` 兼容变量与tracker统一只读views；`candidate_status own/other/merged`单一语义源。
- **暂保留兼容/历史（冻结不阻塞）**：halting v1/v2/legacy confidence（replay only）；`_normalize_measured_tool_status`死helper（测试兼容）；legacy_fast_policy旧FAST_REAL/RULE10_11死常量；`FORENSIC_SYSTEM_PROMPT/BASELINE_SYSTEM_PROMPT`未用常量；旧B0/A0历史前缀/旧字段只读；`spatial_evidence_audit`私有import（审计只读）。
- **不应继续用控制器规则解决（P3）**：强证据 vs 自然视觉解释、过采纳/真实图FP、阈值依赖/合理弃权、总体Fake→局部Tampered反向、专家域定位弱、PIM自主调用价值、坐标XY/YX惯例、PIM/专家阈值本身、SFT/数据独立性。这些用提示校准/SFT/新专家/新数据/独立评测，不写硬编码标签规则。

## 4. A1 fast + B0 deep 安全分离设计（推荐）

### 4.1 Profile manifest（尚待 §14.199.2 实现）

```json
{
  "profile_id": "combo_a1fast_b0deep_14199",
  "fast": {
    "prompt_version": "v1_14197",
    "fast_prompt_sha16": "bbe0e3e86fce3431",
    "prompt_chars": 33167,
    "shared_semantics": "v1_14197",
    "tokenizer_profile": "v1_14197",
    "controller_notes_profile": "v1_14197",
    "candidate_policy_profile": "v1_14197 (unused for fast deep policy)",
    "synthesis_profile": "not_run",
    "synthesis_prompt_sha16": null
  },
  "deep": {
    "prompt_version": "v0_14196",
    "deep_prompt_sha16": "8270f418371e3fea",
    "prompt_chars": 44569,
    "shared_semantics": "none_v0",
    "tokenizer_profile": "v0_14196",
    "controller_notes_profile": "v0_14196",
    "candidate_policy_profile": "v0_14196",
    "synthesis_profile": "v0_14196",
    "synthesis_prompt_sha16": "aad42ae1eeb5f3dd",
    "synthesis_prompt_chars": 1865
  },
  "shared_core": "single_controller_validation_core + P0/P1 shared fixes"
}
```
- Profile在run开始解析为不可变对象；**必须记录到 trace/records metadata**（profile_id +每个hash/字符数 + code commit）。缺/错manifest应启动失败（不静默fallback）。
- fast/deep不共享可变全局常量：`build_forensic_prompt` 接收 `prompt_profile` 或拆 `build_fast_prompt_v1/build_deep_prompt_v0/build_synthesis_v0`；`EvidenceTokenizer(profile=...)`；controller note helpers按profile选择；`candidate_policy`文本按profile选择；`evidence_semantics`仅fast profile拼接，deep不import/不拼。
- 共享核心 `validation_pipeline/evidence_ledger/parser/final_status/halting_v3/investigation_state/abstention/coverage/certainty/candidate_regions/rectifier/synthesis_report` 保持单实现；P0/P1修复同时作用于fast/deep，版本差异只通过显式profile，不做两个controller拷贝。
- 不直接复制整个controller；不按session per call临时混搭；不把V1 tokenizer/notes用于B0；不把V1 deep/synthesis引入B0。

### 4.2 迁移清单（摘要，详见 `version_migration_matrix.csv`）

| 文件/区域 | 当前V0→V1 | 迁移原则 |
|---|---|---|
|mllm/evidence_semantics.py|无→新增7943 chars|仅fast profile注入；deep不使用|
|mllm/legacy_fast_policy.py restore_fast_prompt|旧FAST_REAL/RULE10_11→仅PROBE/raw_band恢复|fast V1保留；旧常量标记legacy；deep不调用|
|mllm/message_builder.py build_forensic_prompt/常量/synthesis|fast/deep/synthesis prompt均变化|profile化，fast=V1 exact hash bbe0e3e86fce3431；deep=V0 exact 8270f418371e3fea；synth=V0 aad42ae1eeb5f3dd；P1-3修改需新hash与对照|
|state_machine/candidate_policy.py 文本|长→压缩改写；阈值函数不变|deep保持V0文本；fast false/deep策略不误用；阈值函数统一给ledger|
|state_machine/controller.py note helpers/核心|PIM/local notes文案变；控制流/validation同|仅note/template profile化；核心单实现；P0-6/P0-5在此修复并回归两模式|
|state_machine/evidence_tokenizer.py|新增band_meaning/reading/字段顺序/note|tokenizer profile化；fast V1，deep V0 golden；结构ID/数值不变|
|共享validation/utils/parser/state/audit|V0=V1字节一致|保持单实现；P0-1..4/P0-6/P1-1/P1-2在此修；回归fast+deep|
|config/main/profile manifest|无显式profile|新增不可变manifest+metadata+启动hash校验；默认freeze profile=combo_a1fast_b0deep；不改预算/阈值|

### 4.3 不混入其他分支实验/验收方法
- 迁移来源仅允许 `baseline-14.196` + §14.197 fast bundle + 本审计P0/P1修复提交；禁止夹带§14.190等未过回归实验、第四专家、CAT-Net、DTE/新阈值/融合公式/SFT。
- CPU-only验收（§14.199.3）：fast/deep/synthesis prompt hash精确断言（分别 `bbe0e3e8...`, `8270f418...`, `aad42ae1...`）；fast/deep token/note golden；profile manifest记录；旧V0/V1 traces可回放；共享核心测试双模式覆盖。
- 真实小集回归（用户批准后）：17失败+关键成功/PIM/双专家/Real/Fake代表样本，A1 fast与B0 deep各一组；若P0/P1改变prompt/parser协议/校验接受而可能改变模型轨迹，按计划重跑完整60/140配对后正式冻结；反事实仅离线参考。
- 只有回归通过后才合并main并打新baseline tag；保留所有历史records/traces/cache/datasets不变。

## 5. 最小改动顺序（建议；不在本轮实施）

1. 建集成分支（最新main/baseline-14.196）；先加profile manifest+hash/golden单测，不改行为。
2. 共享客观校验修复：P0-1 ledger作用域、P0-2 same_region、P0-3 primary_evidence、P0-4 uncalled negative/budget、P1-2 local_未检测；离线回放17失败+560。
3. Finalization/state修复：P0-5 certainty、P0-6 fast verdict_validation_failed/abstention；单测+17失败回放。
4. Profile隔离迁移：MIG-01..08/16（仅fast V1 bundle注入；deep V0原样）；hash/golden验收。
5. 协议/提示：P1-1 normal/final裸verdict统一（若改parser/prompt），P1-3受控文案修复（hash记录，B0文本保留）；小集真实验证。
6. 真实验证/可选完整回归→合并main→冻结tag/config→260/2000测评准备；P2/P3后置。
