# §14.199.2c 报告：输出协议统一、提示词与控制器整理

日期：2026-12-25；分支：`codex/controller-objective-validation-fix`；基线：`c6ea971f`（代码提交 `186539bc`）；未合并 main，未重新运行任何 MLLM/专家/GPU，未改专家阈值/模型权重/推理配置/预算，未开展 SFT/260/2000/§14.199.3。完整离线证据与脚本位于本目录 `analysis_scripts/`；历史 §14.198 轨迹只读，目标/回归测试保存在 `regression_tests/`。

## 1. 结论摘要

- **输出协议统一**：新增 `mllm/output_protocol.py` 作为普通动作/结案/重写/强制结案/extra final-only 协议反馈与 JSON schema 的单源；Parser、MLLM Client、Controller、objective/certainty/ledger/coverage/region 纠正提示共用同一套协议字符串；`format_error_correction_cn` 使 client 与 controller 的格式纠正不再漂移。
- **重要收紧（不放宽 Parser）**：normal 仍要求 `planning/reasoning + 唯一动作`；final/结案/重写轮改为要求 `<reasoning>...</reasoning> + 完整、JSON 合法的 <verdict>`，拒绝裸 verdict、裸 call、仅 `<planning>`+verdict 和工具调用；快判 JSON 仅 `verdict/report`，深判保持 `verdict/local_manipulation/suspicious_regions/certainty/primary_evidence/report`；`repair_structural_output` 按 `request_mode` 校验快判/深判 schema（只为完整 payload 补闭合标签，不猜测内容）。
- **提示词清理**：修正 fast 旧“只回答总体结论”被误读为可省略协议、fast certainty 残留、PIM 工具描述/registry/model_note 自相矛盾、`primary_evidence` 示例与校验器不一致、rule7 与同区局部佐证/综合报告措辞冲突、`evidence_semantics.py` 文内“shared by fast and deep”不实标签；保留 A1 快判证据采纳/自主停止与 B0 深判双项判断/局部证据/候选引用/PIM 自主复核/综合报告要求。不追求 §14.114 所警示的激进压缩。
- **控制器逻辑整理**：确认/删除死代码 `_normalize_measured_tool_status`、`TOOL_ACTIONS`、`SYSTEM_PROMPT` 未使用导入、`legacy_lenient_normal`（scripted/旧 client 裸 verdict 宽松回退）、`legacy_fast_policy` 的 `FAST_REAL_*`/`FAST_RULE10_11_*` 死常量；修复 certainty 重写轮 `status_rewrite_pending` 从未置 True 的问题；所有 LAST CHECK/客观校验/结案/extra final-only 反馈追加与实际执行权限一致的统一协议 footer，合并反馈只加一次；保留 `_local_closing_gap`（深判 LAST CHECK 活动路径，已有 dedup）、objective 与 LAST CHECK 去重、measured/failed 兼容视图和预算边界一次 extra final-only。
- **离线回放**：560 会话/2750 次历史模型调用尝试中，历史有效 2251 条全部仍有效（**合法输出新增误拒 0**），历史无效 499 条仍全部无效（**非法输出错误放行 0**）；1173 条历史候选裁决全部仍有效；17 次历史客观校验失败与 560 条客观回放保持 §14.199.2b 的 **521/11/6/22** 与 last-candidate 11 pass / 6 still fail。
- **A1 格式重试归因**：A1 195 次历史格式失败全部是首 attempt（121/140 会话）：**193 条完整裸 verdict + 2 条裸 `<call_trufor>`**。前者来自 fast 提示/初始任务“只回答/最终只交付 verdict”与 normal parser 要求 prose wrapper 的协议冲突；后者两条均出现在 controller 旧“快判 Real 复核”提示“只输出一个 `<call_x>`”（未要求 planning wrapper）之后。不是随机格式错误；A0 同类 276 条（261 裸 verdict + 15 裸 call，140/140 会话）加 2 条 repetition；B0/B1 14/12 条均为 repetition_degenerate/truncated 生成退化。
- **模式隔离/策略一致性**：新 fast/deep prompt 分别稳定 hash `eca8554513fb3487` / `21814714f746a70f`；A1 token 241/241、state 241/241、hint 101/101 与历史精确一致；B0 token 282/282、state 282/282、hint 146/146、synthesis system/context 140/140 精确一致；fast initial 因统一协议更新、deep initial 不变、synthesis prompt 不变；同进程 280 次交替 prompt/token/state/protocol 构建稳定、输入修改 0、fast/deep 输出不同 280/280。
- **测试**：专项 355 passed/1 skipped；全量 CPU-only **2288 passed, 6 skipped**（较 2b 2278 增 13 项新协议测试、减 3 项死 helper 旧测试）。
- **是否具备 §14.199.3 条件**：具备进入 §14.199.3 真实回归的离线工程前提；所有真实模型/专家/GPU 验证、格式重试预期收益与准确率/速度结论均未在本轮产生，必须留待 §14.199.3。当前停在 §14.199.2c 等待审核。

## 2. 修改前后统一输出协议表

| 阶段 | 修改前（冲突/不一致） | 修改后（统一协议） | 代码/提示落点 | 验证 |
|---|---|---|---|---|
| 普通工具调用轮 | Structure A 要求 `<planning>`+call，但 normal parser 允许 planning 或 reasoning；fast 旧文案易被理解为“只输出 verdict”；controller/registry 文案有局部裸 call 引导 | `<planning>...</planning>` 后唯一 `<call_x>`；不混 verdict；normal parser 兼容历史合法 `<reasoning>`+call（A0 4/B0 24/B1 20 条仍接受，不新增误拒）；提示明确 wrapper 必填 | `mllm/output_protocol.py`、`message_builder.py` PROMPT_MID/FAST_ACTION_*、initial_context、controller/registry | `test_protocol_cleanup_14199_2c.py`、专项/全量 |
| 正常裁决轮（快判） | fast prompt 旧 `FAST MODE`/tail 只强调 verdict+report，`initial_context`“只回答总体结论和一句依据”；normal parser 却要求 planning/reasoning；旧 certainty 说明残留；`FAST_VERDICT_JSON` 无 certainty 但 rule9 仍写 certainty | `<reasoning>...</reasoning>` + 完整 `<verdict>{"verdict","report"}</verdict>`；JSON **仅** `verdict`/`report`；report 一句简短依据；用户可见交付仍然是总体结论+简短依据，不省略内部协议结构；删除 fast certainty 规则 | `message_builder.py` FAST_GUIDANCE/ACTION_PROTOCOL/RULE/FAST_TAIL_RULE9、`initial_context.py` FAST_INITIAL_TASK、`output_protocol.FAST_VERDICT_JSON` | 新测试断言 fast 无 `certainty` 规则/无深判字段；prompt hash 更新 |
| 正常裁决轮（深判） | 旧 final 概念混淆；`primary_evidence` schema 仅 `evidence_name1` 与校验器接受的 `source(E-id)`/evidence_id/实测 expert/call id 不一致；final 接受裸 verdict；某些 normal 提示允许省略 wrapper 的表述 | `<reasoning>...</reasoning>` + 完整 `<verdict>`（`verdict/local_manipulation/suspicious_regions/certainty/primary_evidence/report`）；`primary_evidence` 示例改为 `evidence_id or source(E-id) or measured expert/call id`，与 §14.199.2a 校验规范化一致；保留 certainty_v1 与 B0 规则文本 | `output_protocol.DEEP_VERDICT_JSON`、`message_builder.py`、`parser.py` | 新测试断言 deep schema/示例；候选裁决 1173/1173 仍有效 |
| 允许继续调查的 LAST CHECK（normal 权限） | controller 合并反馈无统一 footer；不同 entry 文案有的只提 call、有的只说重写；与权限/可调用工具不完全对应；合并多条时格式要求可能缺项 | 合并为一条 LAST CHECK 反馈后统一追加 `normal_review_contract_cn(request_mode, allowed_tools)`：允许 `<planning>...</planning>`+唯一 `<call_x>`（仅当前仍可调用工具）**或** `<reasoning>...</reasoning>`+完整 `<verdict>`；不得裸输出/混动作；保留原 entry 语义与 A1/B1 路径 | `controller.py` `_append_protocol_footer`/`_review_permission_decision`/`_local_closing_retest_note`、`coverage_note`、`candidate_policy` | 新集成测试断言 normal LAST CHECK footer 与 normal client 调用一致；旧 §14.136 测试通过 |
| 仅纠正客观错误的重写轮 | `format_objective_feedback` 仅有零散“只允许重写/不要调用新专家”，未统一要求 `<reasoning>`+完整 `<verdict>`；certainty/ledger/region/structured/objective 反馈格式不一；`status_rewrite_pending` 永远 False | 统一 `closing_contract_cn(request_mode, stage="objective_correction")`：`<reasoning>...</reasoning>` + 完整合法 `<verdict>`（按快/深 schema），禁止调用工具/新专家、禁止裸 verdict/重新调查；controller 合并消息时 `include_contract=False` 避免重复 footer，外层只追加一次；certainty 重写设置 `status_rewrite_pending=True` 使下一轮进入 final 协议；`_request_conclusion` 统一追加 closing contract | `validation_pipeline.format_objective_feedback`、`utils/certainty.py`、`utils/evidence_ledger.py`、controller `_final_validation_feedback`/`_same_region_correction`/`_structured_region_correction`/certainty branch | 新测试覆盖 certainty final 强制、objective rewrite/retest/extra 合同、client/controller 共享格式纠正 |
| 强制结案 / extra final-only | `_final_output_contract` 明说“也接受裸 <verdict>”，final parser 也接受裸 verdict；budget/conflict 文案直接要求“输出 <verdict>”；extra final-only 用“不重新开放调查、不调用专家”与普通 final 措辞不同；某些 controller final 反馈仍带 call 引导 | 全部使用 `closing_contract_cn(..., stage="forced_closing"/"extra_final_only"/"closing")`：`<reasoning>...</reasoning>` + 完整合法 `<verdict>`；**禁止调用工具或重新调查**；extra final-only 保留“这是本会话唯一一次额外的 final-only 正式裁决纠正机会：本轮不重新开放调查、不调用专家、不执行普通结案复核”并追加统一 closing 协议；final parser 严格要求 `<reasoning>` 块；final 反馈 footer 用 `mention_call_tag=False` 避免在仅重写提示中引入 call 标签引导 | `output_protocol.closing_contract_cn`、controller `_final_output_contract`/`_request_conclusion`/`_final_validation_feedback`/extra branch/budget/conflict notes、parser final branch | 新测试覆盖 forced/extra 合同；旧最终协议测试按新契约更新；历史 final 有效输出 63/63 均有 `<reasoning>` 无新增误拒 |
| Client 格式重试 / 记录 | client 自带一套旧纠正文案，final 文案接受裸 verdict；controller `_format_correction` 维护另一套；重复检测文案在诊断消息与 helper 间重复；`legacy_lenient_normal` 允许无 `_last_attempt_valid` 的 scripted/旧 client 在 normal 接受裸 verdict | client 与 controller 都调用 `format_error_correction_cn`；normal/final/repetition/buried call 按 mode 生成统一文案；去掉重复语句（保留旧测试要求的“停止重复/不要重复调用已执行专家/已保留”关键字）；删除 `legacy_lenient_normal`，所有 client 共用 strict Parser；client `attempt` 同 turn 递增、controller `model_turn_count` 每 generate 一次，trace 记录 attempts/turn/format_diagnoses 一致性已加测试 | `mllm/qwen_client.py`、`controller._format_correction`、`parser.py` | 新 `test_client_retry_and_controller_turn_accounting_are_consistent`：3 attempts/2 turns、attempt 0/1 同 turn、format_diagnoses 每 turn 一条 |

## 3. 规则清单：删除 / 合并 / 保留 / 暂缓

### 3.1 已删除（确认失效/矛盾）
- `mllm/legacy_fast_policy.py`：`FAST_REAL_OLD`、`FAST_REAL_CURRENT`、`FAST_RULE10_11_OLD`、`FAST_RULE10_11_CURRENT`（`restore_fast_prompt` 从未替换它们）。
- `mllm/message_builder.py`：无引用的 `TOOL_ACTIONS` 字典；新增模块中未使用的 `normal_protocol_en`（避免再次形成第二份协议文本）。
- `state_machine/controller.py`：未使用 `SYSTEM_PROMPT` 导入；死函数 `_normalize_measured_tool_status`（运行时无调用，仅 3 个直接测试）；`legacy_lenient_normal` 宽松回退（改用统一 strict Parser；trace 字段保留为 `false/contract_enforced:true` 供读者兼容）；final/裸 verdict 接受语句（`也接受...裸 <verdict>`）从 Parser/Client/Controller/同区纠正中删除。
- 提示词/规则：fast `certainty` 规则（旧 rule9）与 certainty schema 说明；fast `FAST MODE`/initial 只输出结论而无 wrapper 的表述；`evidence_semantics.py` 三处“shared by fast and deep”不实标签（改为 fast mode A1）；PIM `provides`/`model_description`/`model_note` 的“有分数/无可靠性”矛盾语句（统一为仅 anomaly heatmap + high-response region，无 image-level score/confidence/reliability）。

### 3.2 已合并/单源化
- 新 `mllm/output_protocol.py`：fast/deep verdict JSON schema 与字段清单；`closing_contract_cn`（closing/rewrite_only/objective_correction/forced_closing/extra_final_only）；`normal_review_contract_cn`；`format_error_correction_cn`（client/controller 共用）。
- `utils/parser.py`：`_verdict_fields_complete(request_mode)` 与 `repair_structural_output(request_mode)` 统一快/深 schema；final 诊断要求 `<reasoning>`+完整 verdict；`diagnose_format`/`validate_tag_structure` 继续由同一实现驱动。
- `state_machine/controller.py`：`_append_protocol_footer` 统一把协议 footer 放入 `[System: ...]`；deep LAST CHECK 多条 entry 合并后只加一次 footer；objective 反馈合并在外层时 `include_contract=False`；`_final_validation_feedback` 使用统一 closing contract；`format_objective_feedback` 增加 `request_mode/include_contract` 供调用方控制重复 footer。
- `utils/coverage.py`：`_mutual_validation_findings` 合并两处重复的跨任务互证检查；作用域限定为整图↔局部，局部 TruFor/PIM 同区支持不再误报；同句显式否定“共同支持总体判断，但不能互相证明”允许，synthesis 口径一致。
- `utils/certainty.py` / `utils/evidence_ledger.py` / `_same_region_correction` / `_structured_region_correction`：统一要求 `<reasoning>`+完整 `<verdict>`、不裸 verdict、不调用工具；保留其原语义与关键字。

### 3.3 保留（有效设计/策略）
- 客观事实校验常开、独立于 LAST CHECK；LAST CHECK 语义复核；模型自主调用/自主结案；控制器不静默修改裁决；预算边界最多一次 extra final-only；normal 严格规划/推理+单动作；格式重试 `_max_retries` 与保守结构修复；历史 trace `model_calls`/`prompt_text`/repair/verdict 记录字段。
- A1 fast：A1 共享证据语义仅 fast 注入、TruFor/PIM 证据采纳与自主停止/自主复核、fast 局部证据提示、`restore_fast_prompt` 两个历史替换块（PROBE action 与 raw_band rule7），`candidate_policy._FAST`；B0 deep：深判双项判断、局部证据分析、候选引用、PIM 自主复核、报告要求、synthesis prompt/context 全部保持。
- `_local_closing_gap`（深判 local closing LAST CHECK 活动路径）保留；`_objective_issues_for_review` 继续剥离已由 local_closing 覆盖的 measurement_state 重复项与 label conflict 特判；`measured_sources`/`failed_sources` 兼容字段继续由 tracker 同步维护（`_sync_tracker_views`）；统一状态快照/审计字段不变。
- A1/B0 候选策略阈值 `0.75/0.60/0.90`、专家阈值/权重/推理配置/预算边界均未改。

### 3.4 暂缓（记录，避免行为敏感改写）
- **PCF-10 阈值单一源重构**：候选策略与提示词仍复述 0.75/0.60/0.90；本轮不改阈值/语义生成，仅记录留待后续（有 prompt hash/测试锁定）。
- **PCF-07 tokenizer 旧模板**：`evidence_tokenizer.py` 未改（保持 A1/B0 证据 token 精确一致）；未调用 PIM 负向声明由 §14.199.2a/2b 语言校验覆盖；模板措辞本身留待真实回归后决定。
- **PCF-08 深判重复长块**：按 §14.114 教训与 B0 保持要求，不激进删减 B0 重复语义/阈值解释；仅清理协议与新增重复。
- **PCF-03/综合报告措辞**：synthesis system prompt 保持原 hash（`aad42ae1eeb5f3dd`）；其中“可分别或共同支持总体判断，但不能互相证明”已明确否定互证，与 scoped rule7 一致，coverage 校验也对显式否定放行；未改 synthesis 文本。
- **Parser 历史宽容**：`_RE_CALL_ANY` 对缺 `</call_x>` 的 legacy 容忍、normal 历史 `<planning>`+verdict 兼容保留（历史有效输出中 A0 22/B0 34/B1 2 条 planning+verdict 合法；若强删会造成新增误拒）。final/closing 已严格 `<reasoning>`。
- **`_local_closing_gap` 与 validation_pipeline measurement 检查的完全合并**、**measured/failed 兼容字段的最终移除**：当前有 dedup/同步与测试保护，删除或改结构属于行为敏感项，留待后续。

## 4. `CONTROLLER_AUDIT.md` 历史问题最新状态

| 编号 | 最新状态 | 说明/证据 |
|---|---|---|
| PCF-01 | **已修（离线）** | fast/deep prompt/initial/LAST CHECK/纠正/final 统一 wrapper；A1 193 裸 verdict +2 裸 call 归因协议冲突；historical 2251 valid 无误拒、499 invalid 无放行；`test_protocol_cleanup_14199_2c.py`、`protocol_replay_summary.json` |
| PCF-02 | **已修** | fast rule9 改为 schema/整体标签约束，无 certainty 规则/残留说明；deep certainty 保留；prompt diff/hash 更新 |
| PCF-03 | **部分一致性已修，压缩暂缓** | `evidence_semantics.py` 标签改 fast-only；提示仍保留 A1 共享语义+B0 guidance（按策略保留，未激进压缩）；测试/隔离确认 fast 注入、deep 不注入 |
| PCF-04 | **已修** | capability_registry 三处 PIM 描述统一 map-only，无 score/confidence/reliability；fast/deep rendered prompt 均断言；`test_pcf04_...` |
| PCF-05 | **已修** | schema 示例与 validator 接受形式一致（`evidence_id or source(E-id) or measured expert/call id`）；§14.199.2a 规范化不变；1173 candidate schema complete 1173 |
| PCF-06 | **已修** | rule7 作用域限定 whole-image↔local 互证；同区 TruFor/PIM 局部支持允许；coverage helper 去重+同句显式否定放行；局部 local-local 与 whole/local 正反测试；synthesis 原 hash 保留 |
| PCF-07 | **已缓解，模板暂缓** | 语言校验覆盖未调用工具负向声明（2b）；tokenizer 保持以保证据 token 241/282 精确一致，模板措辞未改 |
| PCF-08 | **暂缓（策略保留）** | B0 深判长文本/重复语义块不改以保持 §14.196 B0 策略与 token/state/hints 一致；仅协议/反馈重复清理 |
| PCF-09 | **已修（核心死代码清理）** | 死常量/TOOL_ACTIONS/SYSTEM_PROMPT 导入/死 helper/legacy_lenient_normal 删除；`restore_fast_prompt` 保留为 A1 活动两替换块；测试断言删除 |
| PCF-10 | **暂缓** | 阈值仍由 `candidate_policy` 权威并复述于提示；本轮不改阈值/策略；后续可单源模板化 |
| 其他历史项 | **已处理/核实保留** | `_normalize_measured_tool_status` 删除；certainty `status_rewrite_pending` 置 True 修正；client retry/turn 记录一致测试；objective/LAST CHECK dedup 保留；`_local_closing_gap` 保留且有 dedup；measured/failed 兼容视图同步保留；coverage/closing/candidate_exclusion 合并反馈统一 footer 无重复 |

## 5. 历史轨迹离线回放（协议 + 客观校验）

数据：§14.198 560 会话（A0/A1/B0/B1 各 140），2750 条 model_call attempts（含 retries），1173 条候选裁决；只读回放，无模型/专家/GPU 重跑。

### 5.1 协议回放（`historical_protocol_attempts.csv`、`protocol_class_matrix.csv`、`protocol_replay_summary.json`）

| 臂 | attempts | 历史 valid | 历史 invalid | 新 valid | 新 invalid | valid→invalid | invalid→valid | 无效分类 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| A0 | 793 | 515 | 278 | 515 | 278 | 0 | 0 | 261 裸 verdict；15 裸 call；2 repetition_degenerate |
| A1 | 686 | 491 | 195 | 491 | 195 | 0 | 0 | 193 裸 verdict；2 裸 call |
| B0 | 634 | 620 | 14 | 620 | 14 | 0 | 0 | 14 repetition_degenerate（均含未闭合 reasoning，truncated） |
| B1 | 637 | 625 | 12 | 625 | 12 | 0 | 0 | 12 repetition_degenerate（11 未闭合 reasoning +1 未闭合 planning，truncated） |
| 合计 | 2750 | 2251 | 499 | 2251 | 499 | **0** | **0** | 合法输出无误拒、非法输出无放行 |

- 历史有效输出 wrapper 分布：A1 normal planning+call 240 / reasoning+call 1 / reasoning+verdict 250；final reasoning+verdict 10（历史 final 63/63 全有 reasoning；新 parser 严格 reasoning 后无新增拒绝）。A0 normal planning+verdict 22、reasoning+call 4 等历史合法输出全保留；B0 normal planning+reasoning+verdict 34、planning+verdict 1、reasoning+call 24 等保留。这解释 normal 兼容 planning/reasoning、final 严格的边界。
- 裸 verdict/裸 call：A1 193+2、A0 261+15，全部旧 `missing_required_block`；新 parser 回放仍拒绝（0 放行），提示/初始/反馈已改为明确要求 wrapper。
- closing 缺失：28 条历史输出存在缺闭合标签（B0 14、B1 12、A0 2），**全部与 repetition_degenerate/truncated 共现**，干净仅缺 closing 的历史样本 0；这些输出新 parser 仍 invalid（0 放行）。另以 10 条受控 closing-missing 用例回放结构修复（`closing_missing_replay.json`）：缺失 `</planning>`/`</reasoning>`/`</verdict>` 的完整 payload 按可修复规则处理；快判 schema-aware `</verdict>` 修复为 2c 新能力，deep schema 不误修快判 payload；裸 verdict 无 reasoning 不可修复。已知 legacy 容忍：`<planning>`+裸 `<call_x>` 无 `</call_x>` 仍被 Parser 接受（既有 `_RE_CALL_ANY` 可选闭合），未在本轮改动以避免影响历史注释/兼容性，记为剩余项。
- 非法工具调用：历史 0 条未知 call tag；3 条历史 buried call（B0 1/B1 2，均在 prose 中提及/合法解析，不影响有效输出）复核无新增拒绝。
- 1173 条历史候选裁决（`historical_candidate_verdicts.csv`）：新 parser valid 1173/1173、invalid 0；schema complete 1173/1173；entry 分布 fast_formal 477 / deep_formal 663 / evidence_correction 29 / extra_final_only 3 / closing_turn 1；wrapper reasoning+verdict 1114、planning+verdict 23、planning+reasoning+verdict 36。

### 5.2 A1 格式重试原因（`a1_format_retry_analysis.json`）

| 臂 | 无效 attempts | retry attempts | 受影响会话 | 首/各 turn 分布 | 原因分类 |
|---|---:|---:|---:|---|---|
| A1 | 195 | 195 | 121/140 | turn1 107、turn2 85、turn3 3 | 193 裸 verdict（fast prompt/initial“只回答/仅结论” vs normal parser 要求 planning/reasoning 的协议冲突）+ 2 裸 call（均出现在旧“快判 Real 复核”只输出一个 `<call_x>` 提示之后） |
| A0 | 278 | 278 | 140/140 | turn1 140、turn2 121、turn3 16、turn4 1 | 261 裸 verdict + 15 裸 call（同类协议冲突）+ 2 repetition_degenerate（截断生成退化，非协议冲突） |
| B0 | 14 | 14 | 14/140 | 全 turn2 | 模型生成退化 repetition_degenerate/truncated，均缺闭合 reasoning |
| B1 | 12 | 12 | 11/140 | turn2 9、turn3 1、turn4 2 | 模型生成退化 repetition_degenerate/truncated |

A1 的 195 次 invalid 全为 attempt=0，且随后均有 client retry（195 次 retry），`correction_from_previous_attempt` 为空；无第二次重试失败。归因证据来自提示词/初始任务文本、裸 call 上文的“快判 Real 复核”消息与历史 raw output。此归因是离线根因分析，不代表新 prompt 的真实模型遵循率已验证。

### 5.3 客观事实校验回放（复用原 17 失败与 560 回放；`replay560_*`、`failure17_before_after.*`、`cert*`、`fast_status_audit.csv`）

- 当前代码（含 2c 协议整理）重放 560 会话/1173 候选：**pass→pass 521、fail→pass 11、fail→fail 6、pass→fail 22**，与 §14.199.2b 完全一致；一致性检查全 true。分臂：A0 137/3、A1 138/2、B0 135/5、B1 122/18（pass/fail 口径同前）。
- 17 次历史失败：last candidate now pass 11（F17-05/06/08/09/10/11/12/13/14/16/17），仍 fail 6（F17-01/02/03/04/07/15）；失败状态/纠正权限与 §14.199.2b 一致；新协议 footer 不改变客观校验判定、不静默修改标签；`validation_feedback_expected_diff.csv` 仍为 107 candidates（A0 2/A1 16/B0 21/B1 68），仅 §14.199.2a 已知反馈码变化。
- 结论：§14.199.2c 仅改协议/提示/控制器反馈路径，不改变客观校验结果；不将离线 pass 当真实模型准确率。

## 6. A1/B0 策略一致性、模式隔离与提示词差异

- **提示词 before/after**（`prompt_before/`、`prompt_after/`、`prompt_diff/`、`mode_integration_summary.json`）：
  - fast system：33167→34191 chars（+1024），sha16 `bbe0e3e86fce3431`→`eca8554513fb3487`；差异集中在 PIM/TruFor 工具描述、统一协议段、FAST_GUIDANCE/ACTION_PROTOCOL、rule7 scoped、rule9 fast schema（删除 certainty）、rule13 wrapper 要求及 initial task；A1 fast 核心证据采纳/自主停止/PIM review 语义文本保留。
  - deep system：44569→45721 chars（+1152），sha16 `8270f418371e3fea`→`21814714f746a70f`；差异集中在统一协议段、PIM/TruFor 描述、primary_evidence schema、rule7 scoped、rule13/协议措辞与反馈 wrapper；B0 深判双项/局部/候选/PIM/综合报告规则保留。
  - synthesis system：1865 chars、hash `aad42ae1eeb5f3dd` 不变；deep initial 63 chars/task hash `0b467349a8676bec` 不变；fast initial task 58→196 chars（`fcc1d57126eb6a80`→`abeb321d96b5d2b9`，含 `<image>` 消息 66→204），用户可见交付仍是一句总体结论+简短依据。
- **历史精确对照**（`mode_integration_summary.json`）：
  - A1：140/140 使用新 fast prompt（hash `eca8554513fb3487`），历史 2b 基线 140/140 匹配 `prompt_before`；historical system/initial 变化为预期（0/140）；token 241/241、state 241/241、hint 101/101 精确一致；tokens mismatch fields 空。
  - B0：140/140 使用新 deep prompt（`21814714f746a70f`），2b 基线 140/140 匹配 `prompt_before`；deep initial 140/140 匹配（不变）；token 282/282、state 282/282、hint 146/146、synthesis system 140/140、synthesis context 140/140 精确一致。
  - A0/B1 预期差异：A0 token 139/270、reading 131/candidate note 131/score 98/artifact 98 变化，state/hint 0；B1 token 135/285、reading 150/candidate note 150/artifact 138 变化，state/hint 0、synthesis system 0/132、context 132/132 仍匹配；均为旧 fast/new deep 未迁移臂的既有差异。
- **模式隔离**（`mode_isolation_checks.json`、新测试）：同进程 280 次交替构建 prompt 稳定 280/280（`eca8554513fb3487`/`21814714f746a70f`）；token 交替稳定 280/280、输入修改 0、fast/deep token 输出不同 280/280；initial task/protocol contract 交替稳定 280/280；state line fast sha `5602866b17c92273`/deep `f58d6f2f9f70e177` 交替稳定；`evidence_semantics.py` 仅 fast 注入且标签明确 fast mode A1，deep 不含 shared block；`candidate_policy` 未改。
- **策略一致性确认**：专家证据 token 逐字一致（A1 241/B0 282）、state/hint/synthesis 一致意味着工具权限、证据投递、候选语义、PIM 自主复核、B0 综合报告输入未变；仅系统提示协议文本与 fast initial 变更；没有引入新鉴伪策略/阈值/权重/推理配置。

## 7. 成本分析（离线字符/token，非推理收益）

Token 为本地可用 Qwen3-VL tokenizer 对文本的代理计数（排除 chat template、特殊 token、图像 token），不是 Qwen2.5-VL 实际推理 token；详见 `cost_analysis.json`、`cost_comparison.csv`。

| 项目 | 修改前 chars | 修改后 chars | Δchars | 修改前 token proxy | 修改后 token proxy | Δtoken proxy |
|---|---:|---:|---:|---:|---:|---:|
| fast system prompt | 33167 | 34191 | +1024 | 7173 | 7419 | +246 |
| deep system prompt | 44569 | 45721 | +1152 | 9526 | 9780 | +254 |
| fast initial task（不含 `<image>` 包装） | 58 | 196 | +138 | 37 | 101 | +64 |
| deep initial task | 63 | 63 | 0 | 38 | 38 | 0 |
| 证据提示（560 会话 1078 条，平均/条） | 6556.8 | 6556.8 | 0 | 1969.7 | 1969.7 | 0 |
| 状态提示（1078 条，平均/条） | 954.6 | 954.6 | 0 | 551.8 | 551.8 | 0 |
| client normal generic 格式纠正 | 108 | 705 | +597 | 58 | 271 | +213 |
| client normal repetition | 304 | 839 | +535 | 179 | 354 | +175 |
| client final generic | 157 | 709 | +552 | 90 | 259 | +169 |
| client final repetition | 398 | 950 | +552 | 246 | 406 | +160 |
| client final fast | 157 | 373 | +216 | 90 | 158 | +68 |
| controller normal generic/repetition | 90 | 689 | +599 | 46/56 | 260/269 | +214/+213 |
| controller final | 90 | 694 | +604 | 46 | 248 | +202 |
| final output contract | 115 | 665 | +550 | 61 | 233 | +172 |
| certainty note | 349 | 569 | +220 | 148 | 241 | +93 |
| coverage note / final | 1117 / 860 | 1208 / 976 | +91 / +116 | 591 / 446 | 632 / 506 | +41 / +60 |
| objective feedback（rewrite / retest / extra） | 169 / 179 / 217 | 831 / 829 / 835 | +662 / +650 / +618 | 107 / 110 / 121 | 341 / 330 / 339 | +234 / +220 / +218 |
| final validation feedback（普通 / extra） | 614 / 697 | 1236 / 1264 | +622 / +567 | 298 / 340 | 518 / 534 | +220 / +194 |
| ledger correction（verdict_only / normal） | 309 / 246 | 376 / 246 | +67 / 0 | 177 / 142 | 204 / 142 | +27 / 0 |
| same-region / structured region | 252 / 491 | 267 / 535 | +15 / +44 | 156 / 235 | 160 / 257 | +4 / +22 |
| evidence_semantics 共享块（fast only） | — | — | — | 既有 A1 文本保留 | — | — |

- **历史实际重试开销（基线事实，不是本修改收益）**：A1 历史 195 次 failed attempt 生成 8,987 tokens；195 次 retry 输入 1,738,730 tokens（含 283 次图像 attach）、生成 31,079 tokens；A0 278/2,306,414/44,584；B0 14/189,078/3,830；B1 12/174,966/5,410（`input_stats/generation_stats` 原记录）。
- **与预期收益的区分**：统一协议使模型可见格式要求与 Parser/Client/Controller 一致，预期减少“合法理解但被格式检查重试”的失败；但本轮**没有真实模型调用**，无法证明未来重试率下降或速度/准确率提升。若仅作离线上限示意，A1 历史 195 次 retry 是待避免的目标，但不得将历史回放/假设当成真实提速或准确率提升。
- 成本取舍：系统提示与纠正反馈 chars 有增加（明确 wrapper/schema 的代价），证据/状态提示为 0 变化；未做激进压缩以满足协议清晰与 A1/B0 策略保持（§14.114）。

## 8. 测试与验证

- 新增/回归测试：`tests/test_protocol_cleanup_14199_2c.py`（13 项）覆盖：统一协议五阶段合同；fast/deep prompt 与 schema；fast initial；parser normal/final/fast schema/closing 修复；client/controller 格式纠正共享；controller certainty final 重写+turn 统计；client retry/controller turn 一致性；forced/extra final-only；fast/deep 交替稳定与语义隔离；PCF-04/05/06/07；LAST CHECK normal/final footer 权限；objective feedback 权限一致合同；死代码删除断言。
- 既有测试有意更新（均因旧行为与新统一协议/清理后的 prompt 矛盾，记录于提交说明）：
  - `test_final_protocol_14_130.py`、`test_engineering_fixes_14163.py`、`test_engineering_fixes_14164.py`、`test_deep_review_preserve_coverage_14136.py`：final 裸 verdict 从接受改为拒绝；retry fixture 改为 `<reasoning>`+verdict。
  - `test_fast_real_guard.py`：fast normal 裸 verdict 从“无需 reasoning”改为格式错误并重试。
  - `test_controller_v3.py`、`test_dual_expert_loop.py`：某些 scripted verdict fixture 增加 `<reasoning>` 包装，避免依赖已删除的 legacy_lenient_normal。
  - `test_candidate_followups.py`：删除 3 项仅测试死 helper `_normalize_measured_tool_status` 的旧测试。
  - `test_legacy_fast_policy.py`、`test_message_builder.py`、`test_mode_integration_14199_2b.py`、`test_original_image_context_14185.py`：更新刻意变化的 prompt hash/FAST_INITIAL_TASK 长度断言。
- 专项：`regression_tests/targeted_pytest.log` → **355 passed, 1 skipped**（20 个相关测试模块）。
- 全量 CPU-only：`regression_tests/full_pytest.log` → **2288 passed, 6 skipped, 2 warnings**（65.71s；比 2b 2278 增加 13 新测试、减少 3 死 helper 测试）。
- 产物：`protocol_replay_summary.json`、`historical_protocol_attempts.csv`、`protocol_class_matrix.csv`、`historical_candidate_verdicts.csv`、`candidate_verdict_class_matrix.csv`、`a1_format_retry_analysis.json`、`closing_missing_replay.json`、`replay560_*`、`failure17_before_after.*`、`certainty_review.csv`、`fast_status_audit.csv`、`mode_integration_summary.json`、`mode_isolation_checks.json`、`per_session_message_comparison.csv`、`validation_feedback_expected_diff.csv`、`feedback_inventory.json`、`language_boundary_checks.json`、`cost_analysis.json`、`cost_comparison.csv`、`prompt_before/`、`prompt_after/`、`prompt_diff/`、`analysis_scripts/`、`regression_tests/`。

## 9. 当前剩余问题与 §14.199.3 条件

**剩余问题（未以离线结果掩盖）**：
1. 未真实运行 MLLM/专家/GPU；新提示/协议是否降低 A1 重试率、是否改变 A1/B0 真实标签或误判率均未测量。
2. 17 历史失败仍 6 条 last candidate 被拒（含 F17-04 近似边界、F17-07 真实 area 错误等），22 例 §14.199.2a 新漏检需模型按真实状态重述；部分 F17 raw 标签本身错误需真实回归。
3. PCF-02/04/05/06/09 已修/验证；PCF-03/08/10 长文本/阈值单源/模板重构按策略保留或暂缓；PCF-07 tokenizer 模板保留。
4. Parser 仍有 legacy 容忍（`_RE_CALL_ANY` 可选 `</call_x>`、normal 兼容 `planning`+verdict）；final 已严格 reasoning；未为收紧而放弃历史合法兼容。
5. `A1/A0` 历史回放归因是离线证据；预期推理收益不等同真实提速/准确率；没有运行时 SFT/模型权重/专家阈值/推理配置变更。

**进入 §14.199.3 条件**：本轮已完成协议/提示/控制器整理、孤立与兼容验证、历史 560/1173/17 回放、模式隔离/成本记录和全量测试，**具备进入 §14.199.3 真实回归的离线工程前提**；建议在 §14.199.3 先复核 A1/B0 真实输出/格式重试与 17 失败/22 漏检纠正，再决定合并冻结。当前严格停止在 §14.199.2c，等待用户审核。
