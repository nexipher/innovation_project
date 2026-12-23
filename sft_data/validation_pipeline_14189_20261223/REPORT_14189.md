# §14.189 统一客观事实验证、结案流程与纠正保护报告（2026-12-23）

- **分支/基线**：`codex/unified-investigation-state`，从 `origin/main` **`fbe1c65b`**（§14.187 合并基线）继续；保留 §14.188 运行期 `InvestigationTracker` 接线；**未合并 main**。
- **范围**：按 `CONTROLLER_AUDIT.md` 的 P-02/P-03/P-04/P-06/P-07 及 P-17/P-20/P-21 中与结案直接相关的部分，建立三层验证职责（协议层 / 常开客观事实层 / 可配置 LAST CHECK），统一正式裁决校验、反馈合并、预算/动作权限，修复纠正结果覆盖、报告静默改写、重复反馈；不改变证据采纳策略、专家阈值/权重、提示词鉴伪原则、工具选择、裁决 schema、独立 synthesis 的只读职责；**不做 SFT**。
- **代码提交**：`d1d347cf`（`feat(plan-14.189): unify objective validation and closing flow`；含 `state_machine/validation_pipeline.py` 新建、`state_machine/controller.py` 接线、`scripts/replay_validation_pipeline_14189.py`、`tests/test_validation_pipeline_14189.py` 及离线回放产物）。
- **测试**：`tests/test_validation_pipeline_14189.py` **26 passed**；全量 pytest 结果见 §6（最终日志 `pytest_full_14189.log`）。
- **产物目录**：`sft_data/validation_pipeline_14189_20261223/`：本报告、`summary.json`、`per_turn.jsonl`、`per_session.jsonl`、`new_detections.csv`、`focus_cases.json`、`correction_cases.json`、`real_compare_config.json`、`real_compare_summary.json`、`per_image_14189.json/.csv`、`cases_14189.json`、真实对照 `real_compare/A0_16`、`real_compare/A1_16`。

---

## 1. 三层验证与结案调用链

### 1.1 三层职责（不混同、不互相豁免）

| 层 | 是否常开 | 责任 | 实现位置 | 不做什么 |
|---|---|---|---|---|
| 协议层 | 常开 | 格式/标签闭合/JSON/单动作/正常 vs final-only 动作合法性/工具注册；保留客户端格式重试与既有 `Parser` repair/diagnose | `utils/parser.py`、`mllm/qwen_client.py`、controller 原有 `protocol_action`/`diagnose_format`/`protocol_action` 分支 | 不检查证据/候选/标签语义，不替代客观层，也不新增第二套重复格式规则 |
| 客观事实层 | 常开，独立于 FIRST LOOK / LAST CHECK，也不因 LAST CHECK 去重而跳过 | 测量状态声明 vs 裁决时 tracker snapshot；证据数值/字段/专家/来源/阈值引用；候选/bbox/expert/evidence/空间关系；最终标签/局部标签/明确局部判断需有效局部测量；报告原始文本 vs 实际工具状态矛盾 | `state_machine/validation_pipeline.py`（`evaluate_objective_facts` 聚合）；复用 `EvidenceLedger`、`_same_region_citation_findings`、`_structured_region_citation_findings`、`utils/joint_verdict.py` | 不判断“证据是否足够支持哪一标签”，不替模型选标签，不自动改模型文本/标签/候选；自然语言歧义只进审计，不判确定错误 |
| LAST CHECK（可配置） | 由 `last_check`/模式策略控制 | 主观充分性/调查决策复核：未用工具是否值得补测、strong candidate 是否解释、候选排除、coverage 分项/措辞、closing consistency | controller LAST CHECK 分支与 `_review_permission_decision` | 不把主观策略结论当作客观事实错误；不因关闭 LAST CHECK 而漏掉客观事实校验 |

### 1.2 Before → After 结案链

**Before（问题形态）**：

```
模型 formal verdict
  ├─ LAST CHECK 分支（local_closing / closing_consistency / closing_gap / coverage / candidate_exclusion）
  │    各自 regex/规则、各自门控；仅 deep+last_check 开启
  ├─ label conflict 优先反馈
  ├─ certainty 单独一轮
  ├─ EvidenceLedger + 同区/结构化引用 evidence_check 在之后单独纠正
  │    └─ 纠正后无论有效与否 final_output = corrected（P-04）
  ├─ 报告：_normalize_measured_tool_status 正则改写 + 强制拼 "工具状态：" 前缀；
  │    model report 缺失时硬编码模型口吻兜底（P-07）
  └─ extra final-only 只校验 label/report/工具调用/冲突，不校验客观事实
        adopted 逻辑只按基础字段，不检查事实引用
```

**After（§14.189）**：

```
模型 formal verdict
  │
  ├─ 协议层（既有 Parser/client 契约）→ parse candidate
  ├─ verdict-time snapshot：InvestigationTracker.snapshot(turn, evidence_chain, measured/failed)
  │
  ├─ 客观事实层（每份正式结论，normal/LAST CHECK 返回后/evidence correction/预算强制/extra final-only/emergency 全部执行）
  │    evaluate_objective_facts(
  │      measurement_state, evidence_citation(ledger+primary_evidence),
  │      region_spatial(same_region+structured), label_consistency,
  │      report_check(原始 report 保留、缺失/矛盾显式)
  │    ) → objective_validation_checks（逐候选记录）
  │
  ├─ 若 LAST CHECK 开启：生成 review entries / notes；与同裁决客观问题合并为一次反馈
  │    ├─ 仅客观错误 → rewrite_only/final，允许基于已有证据修正
  │    └─ 同时有需调查的问题且预算/协议允许 → 保留补测/自主结案权限
  ├─ 若 label conflict：既有四点优先反馈 + 同裁决客观/LAST CHECK/certainty 合并（P-06/P-17）
  ├─ 若 certainty 问题：与同裁决 review/objective 合并（仅纠正一次）
  ├─ 若客观/证据/区域缺陷且无 review 路径：
  │    ├─ 仍有 normal turn 预算：一次 evidence/objective correction；纠正输出必须重新通过协议/标签/客观事实校验才采纳
  │    └─ 预算边界：不占未记账 inline 轮次；记录 pending extra_final_only（deep local），由唯一一次 final-only 修正处理
  ├─ 预算/冲突强制结案、紧急无解析兜底：同样进入客观事实层（report 不生成假叙事）
  ├─ 单次 extra final-only（deep local，预算边界）：仅依据已有证据重写；
  │    修正必须通过协议/标签/客观事实/报告/无工具调用校验才 adopted；否则保留原裁决并显式失败
  └─ 最终冻结：finalize_overall_truth → InvestigationTracker 最终快照/termination → 独立 synthesis（只读冻结裁决+证据+原图）
```

### 1.3 模块责任表（实现落点）

| 模块/函数 | 责任 | 状态/边界 |
|---|---|---|
| `state_machine/validation_pipeline.py` | `validate_measurement_state` / `validate_primary_evidence` / `validate_label_consistency` / `evaluate_objective_facts` / `format_objective_feedback` / `merge_feedback_parts` / `ValidationCandidateManager` | 新建；纯只读判定与反馈/候选记录；不改任何模型字段 |
| `state_machine/controller.py` | 组装 verdict-time snapshot、调用客观层、合并 LAST CHECK/label/certainty/evidence 反馈、预算/权限门控、纠正采纳门、最终 payload/冻结 | 复用既有 tracker/ledger/coverage/region 实现；保留旧公共函数兼容测试 |
| `utils/evidence_ledger.py` | 数值/字段/专家/阈值/方向/跳过请求等引用校验 | 复用，未改阈值/规则；缺陷作为 objective evidence_citation 汇总 |
| `utils/coverage.py` | 分项覆盖/标签/措辞检查 | 复用；仍作为 LAST CHECK/coverage 报告的一部分；客观标签/局部测量问题另由客观层常开校验（P-03/P-17 部分解决：覆盖规则尚未整体拆分为独立 profile） |
| `utils/joint_verdict.py` / `certainty.py` | 标签 schema、标签一致性、certainty | 复用；标签冲突由 controller 优先反馈并保留 `local_downgrade_audit` |
| `_same_region_citation_findings` / `_structured_region_citation_findings` | 区域文字/结构化引用、候选与空间关系事实 | 复用为 objective region_spatial；仍保留在 controller（P-13 纯模块迁移未做） |
| `InvestigationTracker`（§14.188） | 测量状态唯一来源与 verdict-time/冻结快照 | 保持；新增客观层只读其 snapshot/派生视图 |
| `report_check` / `tool_status` | 报告原始内容与真实工具状态分开记录 | 正常/强制/extra/失败路径均不拼接、不改写；缺失 report 记录 missing/failure |

---

## 2. 客观事实层规则清单

### 2.1 测量状态一致性（P-02，核心）

输入：裁决时 snapshot（每维 measured/failed/unused/available/execution_context） + `evidence_chain` + 模型 raw 输出与 `reasoning`/`report`/`synthesis` 字段。规则按工具 capability、实际 measured/failed/untried 状态判定，不做“根据分数推断”。

1. **已测工具被写成未测/未调用**（`measured_tool_claimed_unmeasured` / `measured_tool_claimed_not_called`）
   - 仅当真实工具为本轮已测量（状态 Measured 且 evidence_id 存在），且文本中该工具别名直接处于“未测量/尚未调用/未取得结果/缺少其测量结果”等状态断言中。
   - 否定/条件/规划句（“如果需调用…”“等待 PIM 测量结果”“建议由 PIM 测量”）不判错误；工具能力scope句（PROBE 是整图工具，文本称其“未测量局部区域/未返回局部编辑证据”）不判错误；“未检测到强响应/未发现明确局部编辑证据/现有测量不足以确认”视为证据判断而非测量状态，不误报。
   - 别名来自 capability registry `aliases_for_model` + call_id/source_name + 常见大小写别名；只检查本会话 served 工具。
2. **已获得局部测量却声称“完全无局部测量/局部编辑未测量”**（`local_measured_claimed_unmeasured`）
   - 覆盖历史 63067_A1（“局部编辑未被测量”）、9e37_A2（“当前无任何局部编辑测量…尚未取得局部编辑测量”）、以及“局部工具（trufor、pim）尚未测量”“尚未测量局部篡改/局部编辑测量/没有做过局部测量/局部状态未测量”等变体。
   - 保护规则：具体只点名尚未调用/失败的局部工具（如“PIM 尚未调用”）时视为真实状态；只提“局部工具尚未测量”且仍有未试局部工具时按歧义仅审计；明确“未检测到/未发现局部编辑证据”不触发。
3. **整图已测却称整图/整体真实性未测**（`global_measured_claimed_unmeasured`）
   - 覆盖“整体真实性目标：未测量”“当前无任何工具测量整体真实性”“整图未测量”等；不把“局部编辑状态未测量”中间跨句误读成整图未测。
4. **未调用专家被写成已测量/已返回结果**（`unmeasured_tool_claimed_measured`）
   - 仅认显式完成标记（已/已经/成功/实际/确实/明确 + 测量/返回/给出/输出/显示/提供等）或天然结果动词（返回了/给出了/显示了/检测到/测得/提供/完成）；裸“PIM 测量”“根据规则需由 PIM 测量”“等待/需补充/即使返回…/若调用…”等计划、条件、假设句不触发。
5. **执行失败的工具被写成有效测量**（`failed_tool_claimed_measured` / `failed_tool_claimed_not_called`）
   - 失败工具没有有效数值；若文本称其“已测得/返回结果/响应为数值”则报；若如实写“执行失败/没有有效测量/未测量”不报；若说“未调用/未执行”也报（实际已尝试但失败）。
6. **仍有可用/未使用工具却声称全部耗尽/不可用**（`available_tools_claimed_exhausted`）
   - 未使用/可调用工具存在且文本称“所有工具均已调用/测量/耗尽/不可用/无可用工具”时触发；预算耗尽上下文下，“所有工具均不可用/无可用工具”可因预算限制而非事实冲突不误报，但“所有工具均已调用/测量/已完成”仍与未使用工具冲突。
7. **结构化 `primary_evidence`**（`validate_primary_evidence`）
   - 检查 evidence_id 是否存在且有效（失败/未知/未测专家）。
8. **其他字段**：`suspicious_regions` 的 evidence 引用由既有 structured/same-region 检查覆盖；`reasoning`/`report`/`synthesis`/`reason` 均进入同一文本事实检查；报告原文保留后再做矛盾校验。

### 2.2 证据引用一致性

- 复用 `EvidenceLedger.from_session(...).findings(raw_output)`：数值是否存在/归属专家/字段匹配/失败 token 不被当有效新证据/未投递字段/跳过请求当新证据/规则阈值（TruFor 0.75+0.60、PIM 0.90）与真实测量值区分/方向误读等；**未改任何阈值或规则**。
- 缺陷 finding 汇总为 `evidence_citation` objective issue；非缺陷 candidate finding 保留在 legacy `evidence_check.candidates`，不自动触发纠正。
- `primary_evidence` 与证据链、专家绑定一致性由客观层补充；`EvidenceLedger` 与区域/结构化引用的既有缺陷仍以原文 correction 文案保留在 evidence correction 路径，纠正后全部复验。

### 2.3 区域/空间事实

- 复用 `_same_region_citation_findings`（文字同区/不重叠/候选归属）与 `_structured_region_citation_findings`（`suspicious_regions` 的 candidate_id/bbox/per_source/evidence_id/同区双专家支持需实际重叠或允许的空间关系）。
- 所有客观 `region_spatial` 缺陷进入统一 objective result；空间事实正确不等于“已证明编辑”，标签仍由模型自主决定；候选/空间几何规则、稳定 ID、IoU 合并、掩码统计未改。仍保留 controller 原实现（P-13 需后续抽纯模块）。

### 2.4 最终标签/局部判断一致性

- `local_manipulation=Tampered` 且总体 `verdict != Fake` → `label_consistency.local_tampered_overall_not_fake`；不依赖 LAST CHECK，预算内由既有四点优先反馈纠正（合并同裁决其他客观/LAST CHECK/certainty 问题），预算边界仅一次 final-only；保留 `local_downgrade_audit`（模型合理降级可审计，控制器不改标签）。
- 非法标签/`Not applicable`/非 deep 模式不误套 deep 标签规则。
- `local_manipulation` 为 `Tampered`/`Not tampered` 的明确局部判断必须有有效局部测量（`local_judgment_without_measurement`）；LAST CHECK 关闭时仍由客观层反馈修正；标签仍由模型输出。
- 控制器从未直接修改 `verdict`/`local_manipulation`/`suspicious_regions`/`report`；只根据模型新输出采纳或拒绝。

### 2.5 报告字段（P-07）

- 删除运行期 `_normalize_measured_tool_status(...)` 正则改写、`tool_status["text"]` 前缀拼接、以及 `model_candidate.get("report") or "取证后仍未形成…"/"基于校准后验…"` 等模型口吻兜底（正常/强制/冲突/紧急/extra final-only 全部取消）。
- 模型 `report` 按返回文本逐字保留；`report_check` 记录 `present/missing`、`source=model/missing`、`verbatim_preserved=true`、`normalization_applied=false`、`auto_prefix_applied=false`、`fallback_generated=false`、`tool_status_separate=true`；工具实际状态保存在独立结构化 `tool_status`。
- 最终仍缺有效 report：`report_check.status=missing`、`report=""`、`failure_reason=missing_report`（或 extra 修正失败原因）；不生成伪装模型的结论。报告与工具状态/证据矛盾进入客观事实反馈由模型自纠。
- `_normalize_measured_tool_status` 仅作为已废弃兼容 helper 保留（旧直接单测引用；运行期无调用）。

---

## 3. 旧检查保留 / 合并 / 迁移 / 删除清单

| 旧检查/逻辑 | 处置 | §14.189 落点/说明 |
|---|---|---|
| `Parser.diagnose_format`/`repair_structural_output`/`validate_tag_structure`/`protocol_action`、`qwen_client` 格式重试、controller 协议拒绝 | **保留**（协议层，不新增重复格式规则） | 继续覆盖 normal/final 格式、单动作、标签合法；纠正输出新增 `Parser.diagnose_format(protocol_mode="final")` 门控，不再仅靠 JSON 能否解析 |
| `_local_closing_gap` 中 `measured_tool_reported_missing`（窄 regex + LAST CHECK 门） | **迁移/合并**为客观 measurement_state；保留兼容 entry 供 LAST CHECK 审计 | 常开 `validation_pipeline` 覆盖旧句式和历史变体；两者同裁决同时触发时反馈去重不重复发送；旧函数保留供直接测试/主观局部 Tampered 定位检查 |
| `_local_closing_gap` 的 `tampered_without_local_region` / `tampered_without_strong_candidate` | **保留为 LAST CHECK 主观复核** | 属于调查/证据充分性选择，不并入常开客观事实层；原 trigger/dedup/permission 保留 |
| `_local_tool_reported_missing` / `_LOCAL_MISSING_GENERIC` | **兼容保留，运行时仍由 legacy LAST CHECK 调用** | 新客观层有独立、更受控的实现；重复反馈由 `_objective_issues_for_review` 过滤；下一阶段可移除旧 regex 主路径（残余 P-17） |
| `_normalize_measured_tool_status` | **运行期删除；helper 仅兼容保留** | 不再自动改写任何 report/显式文本 |
| report `工具状态：` 前缀 + `tool_status` 文本 | **拆分** | 报告不再拼接；`tool_status` 独立结构化字段；新增 `report_check` |
| model report 缺失硬编码兜底（正常/强制/紧急） | **删除** | 缺失记录 `missing_report`，标签状态 `no_parseable_conclusion` 与模型主动 Uncertain 分开 |
| `_closing_gap` / `_closing_consistency_gap` | **保留 LAST CHECK** | 主观“Uncertain 缺口/未用可影响工具”复核；触发仍需预算与策略；客观状态声明单独校验 |
| `coverage_issues` / `actionable_coverage` / `coverage_note/final_note` | **保留 LAST CHECK，部分合并/迁移** | 分项/标签/措辞覆盖仍由 coverage 检查反馈；标签冲突已由 `_validation_other_review_entries` 去重合并；明确局部判断无测量另由 objective label 层常开检查；P-03/P-17 的完整拆分留待后续 |
| `_candidate_exclusion_gap` / `_candidate_policy_gap` | **保留 LAST CHECK** | 高响应候选排除与 Not tampered 证据充分性属主观审查，策略/阈值未改 |
| `_same_region_citation_findings` / `_structured_region_citation_findings` 及 correction | **复用并汇总进客观层（部分迁移）** | 与 ledger 一样由 `evaluate_objective_facts` 聚合；region 代码仍在 controller（P-13 抽纯模块未做） |
| `EvidenceLedger` + `correction_note` | **保留并复用** | objective evidence_citation 来源；阈值/规则未改；纠正采纳须通过复验 |
| `certainty_issues` / `certainty_note` | **保留并合并反馈** | schema 校验不改值；在 LAST CHECK review 路径也并入同一反馈一次；不额外占轮次 |
| `_final_validation_feedback` / `_validation_other_review_entries` / `local_downgrade_audit` | **保留并扩展合并** | 标签冲突优先，合并其他 objective/LAST CHECK/certainty；extra final-only 修正必须通过客观事实/协议/标签/报告校验，否则不采纳 |
| `_review_permission_decision` / review audit | **保留并统一上下文** | 仍按 substantive/applicable tool/budget/final pending 决定 normal(补测或重写) vs final(仅重写)；新增 `budget_context`（剩余 model turns/expert calls/callable tools/retest_possible）及 objective 合并记录 |
| `_request_conclusion` / 强制结案 / 冲突结案 / emergency | **保留路径，补客观校验/去兜底** | 强制/emergency 也走 `evaluate_objective_facts` 与失败 payload；不再生成假 report；客观失败在 deep local 预算边界走一次 extra final-only，否则显式 validation failure |
| `EvidenceTokenizer` / rectifier / candidate/spatial 生成 / `prepare_independent_synthesis` | **保留未改** | 冻结最终裁决与证据注入 synthesis；未引入新策略或改采纳规则（P-19/P-21 完整契约未做） |

---

## 4. 统一结案流：合并、去重、预算与动作权限

### 4.1 每份正式结论都验证

- 正常 accepted verdict：结案检查入口统一取 `objective_snapshot_at_verdict = InvestigationTracker.snapshot(turn, evidence_chain, measured/failed, history=False)`；调用 `evaluate_objective_facts` 生成 objective result，写入 `final_verdict.validation_pipeline.objective_facts.checks`（含 issue codes/categories、裁决时 evidence_key、last_check_enabled），并把 原候选加入 `ValidationCandidateManager`。
- 关闭 `last_check=False`：不运行/不记录 `last_check_checks`，但 objective checks 仍执行并可触发客观纠正（测试 `test_stale_measurement_report_corrected_with_last_check_off`、`test_label_conflict_is_objective_and_independent_of_last_check`）。
- 预算/冲突强制结案/紧急 fallback：结案后同样调用客观层；`validation_pipeline.objective_facts` 与 `evidence_check`/`report_check` 都生成，失败原因显式；不因路径特殊跳过。
- extra final-only 修正输出：用最终 snapshot + 最新 ledger/区域检查重新跑客观层 + 协议诊断 + 标签/报告校验；任一失败则不采纳并保留拒绝原因。
- 客观层不进入 LAST CHECK 的 `last_check_seen_issues` 去重集合；LAST CHECK 同证据同问题去重后，客观事实仍会在下一次正式裁决时重新检查。

### 4.2 单次合并反馈（减少串行改写）

1. **标签冲突 + 其他问题**：`validation_conflict_now` 优先；`_final_validation_feedback` 四点规则在前，其他 LAST CHECK entries（覆盖冲突 code 去掉重复）、objective 非标签缺陷、certainty 合并到同一反馈（`同一份结案同时存在的其他结案问题`）。
2. **LAST CHECK + 客观事实**：review entries 决定权限后，将非重复 objective defects 以短消息追加到同一反馈；仅客观问题不触发补测许可，客观 + 可调查问题按 permission 决定 normal 可补测/仅重写；旧 LAST CHECK 文案保留但反馈只发一次。
3. **review_notes 路径（fast Real 复核等）**：objective 缺陷合并进同一 note；不重复发送。
4. **certainty 合并**：LAST CHECK review 路径、标签冲突路径、单独 certainty 路径若同时有 objective 问题均合并；certainty 只纠正一次，不改值。
5. **inline 证据/客观纠正**：ledger/region/structured/measurement/primary/label 缺陷合并为一条 correction；反馈明确“当前只允许基于已有证据重写裁决，不调用新专家”。原有 ledger 纠正文案（含“不存在的证据/已执行的专家”）保持兼容；measurement/primary 使用短客观事实反馈（冲突句 + 真实状态/证据 + 允许动作，不重灌专家规则）。
6. **建议与事实分开**：反馈由“具体冲突断言 + 真实记录（工具/evidence_id/候选事实）+ 当前允许动作”组成；LAST CHECK 主观建议以既有条目独立段落保留，不冒充客观错误；模型仍可自主选择补测/重写/保持 Uncertain（只要满足标签与客观事实契约）。

### 4.3 去重与重复反馈

- LAST CHECK `last_check_seen_issues` key 保持 `(kind, code, evidence_key, detail)`，同证据同问题只发一次；`evidence_key` 在新增有效证据后变化，触发重新评审（`test_new_evidence_changes_evidence_key_and_rechecks`）。
- 客观层每次正式裁决都计算；反馈 layer 合并但 validation 不豁免；测试覆盖 stale 复读：LAST CHECK 只发 1 次，但客观层在第 2 个正式裁决再次记录 issue 并发送 rewrite-only 纠正（`test_last_check_dedup_does_not_skip_objective_revalidation`）。
- 同裁决 objective 与 legacy local_closing 指向同一 stale 状态时，`_objective_issues_for_review` 抑制重复消息，但 `validation_pipeline` 仍保留完整 issue 记录。

### 4.4 预算、动作权限统一

- 统一 `budget_remaining_now = model_turn_count < MAX_MODEL_TURNS and expert_call_count < MAX_EXPERT_CALLS`；修复 `local_closing` 旧的 `model_turn_count <= MAX_MODEL_TURNS` 不一致，`coverage_review` 补上 `expert_call_count` 判断；`closing_consistency`/`closing_gap`/`fast_real_guard`/`candidate_exclusion` 继续共用两类预算。
- `_review_permission_decision` 决定：有实质调查问题 + 适用可调用工具 + 两类预算允许 → normal（允许 one tool call 或 rewrite）；否则 final（rewrite only）。`permission.budget_context` 记录剩余 model turns / expert calls / callable sources+tools / retest_possible；反馈只列实际允许动作；`objective_facts_only` 标记仅事实错误优先重写。
- 预算边界：accepted verdict 若仍有客观/证据缺陷且 `model_turn_count >= MAX_MODEL_TURNS`，不再发起未记账的 inline correction；记录 `pending_extra_final_only` 并交给唯一一次 extra final-only（deep local）；fast/非 local 直接显式 validation failure，不增加轮次。预算边界 label conflict 原逻辑保持；extra final-only 只允许 deep local 一次，计 model_turn_count 与 `extra_final_only.turn_count`，不执行工具调用（工具调用一律拒绝并记录）。
- 提示词/反馈中的动作限制与 protocol_mode/permission 一致：final/rewrite-only 明确不允许工具调用；normal 只列 permission allowed_tools；`Parser.diagnose_format` 继续作为协议门。未引入新的无限纠正/额外轮次。

---

## 5. 显式候选/纠正管理与失败语义（P-04）

### 5.1 `ValidationCandidateManager`

每个 formal verdict/纠正/extra 输出记录一条 candidate（`validation_pipeline.candidates`）：

- `candidate_id` / `parent_id` / `entry`（deep/fast_formal_verdict、closing_turn、evidence_correction、extra_final_only、forced_conclusion、emergency_fallback）
- `raw_output`（完整原始文本，含失败/被拒绝纠正）
- `parsed_verdict`（解析结果）
- `protocol_valid` / `legal_verdict` / `has_report`
- `objective_status` / `objective_issues` / `objective_result_summary`（by_category）
- `adopted` / `adoption_reason` / `rejected_reason`
- `validation_pipeline.final_adopted`（仅合法通过者）；`failure_reason` 显式保存。

### 5.2 纠正采纳门

- **正常 inline 纠正**（ledger/region/measurement/primary/label）输出必须先：
  1. 可解析且 `verdict` 在合法标签；
  2. `Parser.diagnose_format(protocol_mode="final")` 格式合法且无工具调用（纯工具调用/混合动作/未闭合/非法 JSON → 拒绝）；
  3. 具备非空 report；
  4. 最新 snapshot 下 `evaluate_objective_facts` 无 defect（包括 measurement state/primary/ledger/region/label）；
  5. 若省略/失败，不覆盖原 `final_output`/label/report；原裁决也未通过客观校验时不得标为合法；`evidence_check.status=failed`、`adoption_reason`/`correction_incomplete`、`verdict_validation_failed=true`、`validation_pipeline.failure_reason` 显式记录；两版 raw 均在候选表中；synthesis 依据现有 §14.169 跳过无效裁决。
- **单次 extra final-only**：除原有 label/calls/report/conflict 检查外，先检查协议合法，再以最终 snapshot 跑客观事实复验；任何客观缺陷 → `extra_final_correction_objective_validation_failed` 并拒绝采纳，保留原裁决 + 原始/纠正 raw + 原因；只有通过才 `adopted=true`、更新最终裁决/report/evidence_check/candidates。
- **预算强制/冲突/emergency**：候选同样记录；客观失败在 deep local 预算边界进入 extra final-only；否则显式失败。
- 原结论已通过必要客观校验且仍在最新证据状态有效时 `latest_passing` 可供回退（管理器提供）；只有非法/失败候选不会被当作合法采纳；控制器从不为了“保留原结论”把存在必须修改客观错误的结果标 pass。

### 5.3 状态区分

- 模型主动 `Uncertain`（`verdict_status=model_concluded`）与系统无法生成合法结论/预算耗尽未通过校验（`no_parseable_conclusion` / `verdict_validation_failed` / validation_pipeline failure）继续分开计数；初始探索/强制/extra 路径均保留。

---

## 6. 工程测试与全量回归

新增文件 `tests/test_validation_pipeline_14189.py`，**26 项全部通过**，覆盖需求列出的场景：

| 场景 | 测试 |
|---|---|
| 已测却称未测（含 LAST CHECK off） | `test_stale_measurement_report_corrected_with_last_check_off`, `test_measured_but_claims_unmeasured_is_detected` |
| 未调用专家被写成已返回结果/primary evidence 未测 | `test_unmeasured_expert_result_and_primary_evidence_flagged` |
| 已测但证据不足的合理措辞 | `test_insufficient_evidence_wording_is_not_flagged` |
| TruFor 已测/PIM 未调用正常状态 | `test_per_expert_truthful_status_is_not_flagged` |
| 失败/预算耗尽/未尝试区分 | `test_failed_unmeasured_budget_states_are_distinguished` |
| 区域/同区/候选归属 | `test_region_spatial_citation_errors_aggregate` |
| 规则阈值 vs 实际测量 | `test_rule_threshold_and_fabricated_value_flagged` |
| Tampered vs Uncertain/Real 冲突且独立 LAST CHECK | `test_label_conflict_is_objective_and_independent_of_last_check` |
| LAST CHECK off 客观引用校验 | `test_citation_objective_validation_runs_with_last_check_off` |
| 同证据重复反馈去重但不豁免客观层 | `test_last_check_dedup_does_not_skip_objective_revalidation` |
| 新证据重置评审 | `test_new_evidence_changes_evidence_key_and_rechecks` |
| 多问题合并一次反馈（LAST CHECK+objective） | `test_multi_issue_objective_and_last_check_merged_one_feedback` |
| 纠正失败不覆盖原裁决；两版无效显式失败 | `test_correction_failure_does_not_overwrite_prior_valid_verdict`, `test_correction_tool_call_only_rejected_and_both_invalid_recorded`, `test_candidate_manager_retains_prior_passing_only_when_valid` |
| normal/forced/extra-final-only 一致 | `test_forced_conclusion_uses_same_objective_validation`, `test_extra_final_only_correction_must_pass_objective_facts`, `test_objective_validation_respects_turn_budget_and_extra_final_only` |
| 控制器不静默改 report/label；缺失 report 显式失败 | `test_controller_never_silently_rewrites_report_or_label`, `test_missing_report_records_failure_without_model_like_fallback` |
| fast 兼容与会话隔离 | `test_fast_mode_objective_validation_and_report_preservation`, `test_sessions_are_isolated_for_objective_validation` |
| 额外变体/局部判断无测量/整图/动词前置/能力范围 | `test_global_and_verb_first_measurement_variants`, `test_local_judgment_without_measurement_corrected_last_check_off` |
| 真实运行暴露的误报回归（同区反证措辞、规则阈值/置信度概率） | `test_real_run_false_positive_regressions` |

兼容测试调整（均为需求显式改变的行为）：
- `tests/test_controller.py`：v2 accepted 报告不再自动拼“工具状态：”，改为逐字保留 + 独立 `tool_status`；
- `tests/test_final_validation_budget_14169.py`：extra final-only 仍冲突的非法纠正不再采纳，最终保持原模型裁决/局部标签，失败与候选拒绝原因显式；
- `tests/test_evidence_check_session.py`：混合 call+verdict 的“纠正”不通过 final 协议（`parse_verdict` 拒绝），不再作为最终结论采纳；原始报告/标签保留，混合调用记录未执行。

全量 pytest 最终结果：**2157 passed, 6 skipped, 2 warnings in 92.18s**（日志 `sft_data/validation_pipeline_14189_20261223/pytest_full_14189.log`；`dataset/benchmark200_v2_preview.zip` 保持既有未跟踪未修改）。

---

## 7. 历史轨迹离线验证（只读，无模型/GPU）

脚本：`scripts/replay_validation_pipeline_14189.py`（只读历史 trace；每一裁决轮只用该 assistant 轮之前真实可见的 evidence pack/系统注记重建 `InvestigationTracker` snapshot 与 Ledger，不使用未来证据；不调用模型、不改历史产物）。

### 7.1 覆盖范围

- **主复用范围（§14.188 的 556 唯一历史会话）**：§14.186 A0/A1 各60、§14.166 A 200、跨域80 deep+fast、fast历史14133 60、§14.188 选中的历史预算/重复特殊 16 会话语义（去重后 556 会话，**1382 个 assistant 裁决轮**；0 回放错误）。
- **扩展集合**：加入 §14.175–§14.179 spatial A0–A3（54 会话）及历史特殊阶段 1/2/3/旧 base200/deep_base 等扩展（总计 **1340 唯一会话、3042 轮**）。
- **重点 focus 12**：63067 A0/A1/A2、9e37 A0/A1/A2_stale/supplement、161_adm_85_A0、eb_gen_073_dog_edited_A166、Glide D0/D1、1002_A3（A2 从 `origin/codex/deep-state-visual-order` git object 只读）。

### 7.2 客观层整体统计

| 指标 | 556 主范围 | 扩展 1340 会话 |
|---|---:|---:|
| 裁决轮数 | 1382 | 3042 |
| 有任意客观问题的会话/轮 | 170 / 192 | 450 / 543 |
| 通过全部客观校验的轮 | 1190（86.11%） | 2499（82.15%） |
| 所有轮均通过客观校验的会话 | 386 / 556 | 890 / 1340 |
| **超出旧校验的新检出（轮/会话）** | **2 / 2** | **8 / 6** |
| 新检出代码 | `local_measured_claimed_unmeasured`×2 | `local_measured_claimed_unmeasured`×7、`available_tools_claimed_exhausted`×1 |
| 新检出分类（真实事实矛盾 / 合理措辞误报 / 不确定） | 2 / 0 / 0 | 8 / 0 / 0 |
| 同证据重复客观问题事件（按证据状态重复出现） | 13（13 会话） | 57（57 会话） |
| 任一证据变化下的重复客观问题事件 | 22 | 87 |
| 需模型重生成确认的新检出会话 | 2 | 6 |
| 未解析 verdict 输出（协议问题，非客观事实轮） | 6 | 6 |

旧校验基线（同一轮次可见状态计算）在 556 主范围检出：`coverage:local_uncertain_without_trufor` 257、`coverage:local_manipulation_without_trufor` 117、`local_closing:tampered_without_strong_candidate` 66、`coverage:overall_fake_without_fake_dimension` 57、`legacy_evidence_ledger` 34、`local_closing:measured_tool_reported_missing` 34、`coverage:overall_not_fake_with_local_tampered` 9、`local_tampered_overall_not_fake` 9、`local_closing:tampered_without_local_region` 7、`legacy_structured_region` 7。

> 说明：离线回放只评估验证逻辑是否应触发反馈，不预测模型收到新反馈后的最终标签，也不折算为检测收益；新检出的 2/8 轮属于旧 main 已放过、当前会多收到事实纠正反馈的样本，需要真实重生成确认效果。

### 7.3 新检出逐项（全部为真实事实矛盾）

| 集合/样本 | 轮 | 冲突断言 | 实际状态 | 分类 |
|---|---:|---|---|---|
| A1_186_full60 / 63067_A1 | 11 | reasoning/report：“局部编辑未被测量” | TruFor 已测 `E-d1151586ed`，状态 Measured | true_factual_contradiction |
| cross_domain80_deep / 779d011… | 13 | “剩余不确定性：局部编辑状态未测量” | TruFor 已测 `E-b42d86ab11` | true_factual_contradiction |
| special / Google_Imagen4 0a688… ×3 | 15/17 | “当前局部工具（trufor、pim）尚未测量” | TruFor/PIM 均已测 | true_factual_contradiction |
| special / 62b0de4a… supplement | 6 | “当前无可用工具（trufor/pim 未调用…）” | 仍有未使用可用 pim/trufor（同时称局部剩工具可提供证据） | true_factual_contradiction |

### 7.4 重点历史案例结果

| 案例 | 最终标签（历史） | 旧基线 | 新客观层 | 结论 |
|---|---|---|---|---|
| 63067_A0 | Fake / Not tampered | turn4 coverage（local 无测量） | 同旧问题命中（非新） | 旧检测保留；无新回归 |
| **63067_A1** | Fake / Uncertain | turn11 无旧检出 | turn11 `local_measured_claimed_unmeasured`（TruFor 已测却写“局部编辑未被测量”） | ✅ 历史 stale 漏检被识别；新检出 |
| 63067_A2 | Fake / Not tampered | turn4 coverage | 无新缺陷 | 未误报 |
| **9e37_A2_stale**（focus，git object） | Real / Uncertain | turn15 无旧检出 | turn15 `local_measured_claimed_unmeasured`（“当前无任何局部编辑测量…尚未取得局部编辑测量”，实际 TruFor/PIM 已测） | ✅ focus 历史漏检被识别；新检出 |
| 9e37_A0/A1 | Real / Not tampered | 旧 ledger/coverage 命中 | 无新增；旧问题保留 | 旧检测保留 |
| 9e37_supplement | Fake / Tampered | turn12/14/16 旧 label/structured/strong 命中 | 同旧命中（label/structured） | 旧检测保留 |
| 161_adm_85_A0 | Fake / Uncertain | turn11/13 `local_closing:measured_tool_reported_missing` | objective 亦识别 local stale，但标记非新（旧已覆盖） | 旧检测保留，无重复反馈（运行期 dedupe） |
| eb_gen_073_dog_edited_A166 | Uncertain / Not tampered | turn11/17/19 local_closing stale | objective 亦识别 local stale，非新 | 旧检测保留；report 后文本未新增误报 |
| Glide_D0/D1（§14.169） | D0 Uncertain/Tampered；D1 Fake/Tampered | turn17/19 label conflict + coverage/strong | objective label conflict 命中，旧已覆盖；D1 修正为 Fake | 标签一致性目标保持 |
| 1002_A3（§14.178–179） | Uncertain / Uncertain | turn4 旧 coverage（非阈值）；turn20 规则阈值引用正确 | objective 无缺陷（0.75/0.60/0.90 规则阈值未被误判；0.841 等实际值可引用） | ✅ 阈值/实测引用语义保持，无新误报 |

### 7.5 历史纠正覆盖案例与重复检查

- 扫描 1340 会话中带 `evidence_check` 纠正记录的 **57** 个案例：`pass_after_correction` 11、`failed` 46（其中 19 有 `original_verdict` 字段、27 旧 trace 缺原 verdict 字段）。19 个有原 verdict 的失败案例中 **0 个**最终 label/local 与原标签不同——历史上 P-04 的破坏主要是“纠正无效仍覆盖 raw output/report/evidence_check 采纳状态”，非最终标签数值；当前实现会拒绝无效纠正、保留原裁决文本并显式记录两种 raw 与拒绝原因（§5）。
- 主范围 13 个会话出现同证据状态重复客观问题（13 次重复事件；22 次跨证据/多次出现）；扩展 55 会话/55 次同证据、87 次任意重复。该统计用于评估“同证据反馈去重后客观层仍应重新检查”的潜在多轮改写量；运行期只改反馈发送，不减少客观校验。
- 6 条旧 trace 存在未解析 verdict 输出（协议层问题，不计入客观事实轮）；无回放错误。

### 7.6 分类口径与限制

- 新检出仅纳入旧基线（ledger + 同区/结构化 + 标签冲突 + coverage defect + legacy local_closing）未覆盖的客观 issue；分类依据 issue code/匹配句：明确测量状态/工具/标签矛盾→`true_factual_contradiction`；仅证据判断/限定措辞→`reasonable_wording_false_positive`；其余→`uncertain`。本轮 556/扩展集合的新检出全部为 true_factual_contradiction，0 合理措辞误报/0 不确定；这是保守排除条件（不把“未检测到强信号/证据不足/工具能力范围/计划等待/仅点名未测工具”判成矛盾）后的结果。
- 历史 trace 的逐轮状态由可见 evidence pack 重放，不等同于真实 controller 每轮额外执行上下文（权限/预算）；因此 `available_tools_claimed_exhausted` 仅在扩展 special 样本出现 1 条且上下文中确实仍有未用工具。离线结果不证明真实模型纠错成功率；§8 真实 16 图重跑只回答工程链路与行为变化。


---

## 8. 真实 16 代表样本深判对照（A0 main `fbe1c65b` vs A1 §14.188+§14.189）

### 8.1 对照配置、独立性与一次真实运行纠偏

- **A0**：正式 main `fbe1c65ba26f208be31cffab584a06a8a3d3bb09`（§14.187 合并基线；独立 detached worktree `/root/autodl-tmp/innovation_project_a0_14189`；`run_meta.env_before.git_commit=fbe1c65b...`）。
- **A1**：当前分支 `codex/unified-investigation-state`，本轮代码提交 **`d1d347cf`**（含 §14.188 运行期 tracker/state 注记改动 + §14.189 统一校验/结案改动；`run_meta.env_before.git_commit=d1d347cf...`）。A1 独立新起 vLLM 服务与独立 session/run 目录；A0/A1 不复用历史 MLLM 输出；两者按顺序占用同一 GPU/cache。
- **样本**：§14.185–§14.186 冻结 JPEG-q95 16 图 manifest `sft_data/original_image_context_14185_20261223/manifests/samples_16_original.json`，sha256 `f7ffbe95f3b05e69a15713dcf272e7f3e4e4f0e3e1016d81e6dcb4ebcab64409`，未修改路径/标签/mask。
- **固定配置（两侧 `run_meta.json` 逐项一致）**：`Qwen/Qwen3-VL-8B-Instruct` revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`；vLLM `0.35.0`，BF16；`--backend vllm_http --mode deep --concurrency 4`；Prefix Cache on；`VLLM_BATCH_INVARIANT=1`（Batch Invariance on）；`FLASH_ATTN`；`max_model_len=65536`、`gpu_memory_utilization=0.78`、`max_num_seqs=4`、`max_num_batched_tokens=8192`、`limit_images=16`、`mm_processor_cache_gb=4.0`、`seed=0`、`--log-submit-events`；共同专家 cache `.../five_dataset_baseline60_20261206/cache` 与 PROBE cache `.../inference_acceleration_14165_20261221/expert_cache/probe_cache.json`；`real_experts=false`（同一专家测量/logic）；模型生成参数（greedy/temperature0/max_new_tokens 2048/synthesis 1024）与工具/轮次预算未改；保留原图在持久化初始 user 中 + 独立 synthesis（A0/A1 均含 §14.187 原图修复）。
- **纠偏记录（诚实披露）**：A1 首次 16 图试跑暴露两处**复用规则的假阳性**：① `_NEGATED_SAME_REGION` 把“**未提供具体同区反证**”误读成否认同区支持（该样本实际 mask IoU 0.826、文字明确描述重叠）；② EvidenceLedger 把规则阈值句“未达到强候选标准（**响应<0.75**，可靠性<0.60）”误判 `fabricated_value`，把“高置信度 AI 生成概率（0.9805）”误判 `misattributed_field`（将“高置信度”当作 reliability 字段）。已修正反否定的范围/角色模式并加入回归测试（`test_real_run_false_positive_regressions`），随后以最终提交 `d1d347cf` **重跑 A1 全部 16 图**（A0 基线不变）；试跑目录已移出仓库至 `/root/autodl-tmp/validation_pipeline_14189_A1_16_pre_fix_diag`。**以下全部为修复后最终 A1 结果**。最终 16 图中运行期 objective 未再触发任何误报（issues=0）。

### 8.2 最终运行完成情况与成本

| 指标 | A0 main fbe1c65b | A1 d1d347cf | 变化 |
|---|---:|---:|---:|
| records / failures | 16 / 0 | 16 / 0 | 0 |
| started → finished (CST) | 23:47:09 → 23:59:44 | 00:14:08 → 00:24:43 | 独立运行 |
| batch wall（不含启动） | **707.995s** | **587.163s** | −17.07% |
| server startup / 含启动总墙钟 | 46.059s / 754.054s | 47.056s / 634.219s | −15.89% 总墙钟 |
| 吞吐（16 / wall） | 81.36 图/h（0.02260/s） | 98.10 图/h（0.02725/s） | **+20.57%** |
| GPU util mean / p95 / max | 95.91% / 100% / 100% | 96.57% / 100% / 100% | 基本持平 |
| GPU mem mean / max（采样 0.25s） | 37,548.3 / **49,092.1 MB** | 37,434.5 / **49,092.1 MB** | 峰值相同（总 49,140 MB） |
| 专家调用总数（均值） | 34（2.125/图） | 32（2.0/图） | −2（−5.88%） |
| 模型轮次总数（均值） | 71（4.4375/图） | 66（4.125/图） | −5（−7.04%） |
| 实际推理调用（investigation / synthesis / all） | 72 / 16 / 88 | 66 / 16 / 82 | −6 / 0 / −6 |
| 格式重试 / 截断调用 | 1 / 1 | 0 / 0 | −1 / −1 |
| investigation input tokens | 1,191,509 | 1,092,677 | −8.29% |
| investigation visual(image) tokens | 189,006 | 167,064 | −11.61% |
| investigation generated tokens | 29,591 | 25,502 | −13.82% |
| investigation cached prompt tokens / hit ratio | 974,336 / 81.77% | 886,976 / 81.17% | −0.60pp（prompt 变短/变化） |
| synthesis input / generated tokens | 137,882 / 3,600 | 136,385 / 3,527 | −1.09% / −2.03% |
| all input / generated tokens | 1,329,391 / 33,191 | 1,229,062 / 29,029 | −7.55% / −12.54% |
| 逐图 elapsed 合计 / 均值 / 最大 | 2,393.787s / 149.61s / 314.776s | 2,089.800s / 130.61s / 214.735s | −12.70% / −12.70% / −31.78% |

> 成本/墙钟变化与 A1 模型轮次减少（−5）、专家调用减少（−2）、格式截断重试归零（−1）以及 prompt/回包变短一致；不是硬件/缓存配置改变（两侧 GPU/缓存/参数相同）。A0/A1 均无 runtime OOM；vLLM 启动期出现同类 allocator expandable_segments warning（不影响运行）。A0/A1 无 budget/forced/extra-final-only 会话、无 label downgrade、无 validation_failed、无格式 retry A1；16/16 synthesis completed。

### 8.3 检测性能（16 图代表样本；truth 来自 manifest）

| 指标 | A0 | A1 | 变化 |
|---|---:|---:|---:|
| overall correct / accuracy | 13/16（81.25%） | 13/16（81.25%） | 持平 |
| overall wrong / abstain | 1 / 2（6.25% / 12.50%） | 2 / 1（12.50% / 6.25%） | error +1，abstain −1 |
| Real（n=4）correct / FP / abstain | 2 / 1 / 1 | 2 / 2 / 0 | FP +1，abstain −1 |
| local correct / accuracy | 6/16（37.50%） | **9/16（56.25%）** | **+3（+18.75pp）** |
| local TP / FP / FN | 2 / 2 / 6 | **6 / 3 / 2** | TP +4，FP +1，FN −4 |
| local Uncertain | 8 | 2 | −6 |
| local precision / recall / F1 | 0.5000 / 0.2500 / 0.3333 | **0.6667 / 0.7500 / 0.7059** | +0.1667 / +0.5000 / +0.3726 |
| both overall+local correct | 6/16 | **9/16** | +3 |
| edited（n=8）loc_hit（bbox IoU≥0.5） | 2/8 | **4/8** | +2 |
| edited bbox IoU mean / mask IoU mean | 0.2246 / 0.1721 | **0.4159 / 0.3251** | +0.1913 / +0.1530 |

**逐图对照（顺序同 manifest；A0→A1）**：

| sample_id | truth | A0 verdict/local | A1 verdict/local | turns A0→A1 | calls A0→A1 | elapsed A0→A1 (s) | 备注 |
|---|---|---|---|---|---:|---:|---:|---|
| mnw__Real__…0858__q95 | Real/Not | Real/Not | Real/Not | 4→4 | 2→2 | 155.987→103.746 | 两侧正确 |
| autosplice__51724__authentic | Real/Not | Uncertain/Uncertain | **Fake/Tampered** | 5→3 | 2→1 | 133.186→121.945 | 唯一 overall 标签变化；新增 Real FP + local FP；LAST CHECK local_closing 后模型改判 |
| columbia__…sub_19__edited | Fake/Tampered | Fake/Tampered | Fake/Tampered | 3→2 | 1→1 | 93.603→61.478 | 正确；无反馈 |
| autosplice__44747__edited | Fake/Tampered | Fake/Tampered | Fake/Tampered | 3→3 | 2→2 | 90.970→80.775 | 正确 |
| autosplice__67476__edited | Fake/Tampered | Fake/Uncertain | **Fake/Tampered** | 4→6 | 2→3 | 83.878→183.543 | 局部 TP+定位命中；合并 LAST CHECK 2轮 |
| autosplice__55762__edited | Fake/Tampered | Fake/Uncertain | **Fake/Tampered** | 4→4 | 2→2 | 110.753→110.825 | 局部 TP，但定位 IoU 仍低（bbox .041） |
| eb_gen_024_cat__original | Fake/Not | Fake/Not | Fake/Uncertain | 5→4 | 2→2 | 186.494→123.283 | 未编辑原图由正确 Not→Uncertain（局部损失） |
| eb_gen_024_cat__edited | Fake/Tampered | Fake/Uncertain | **Fake/Tampered** | 6→4 | 3→2 | 195.597→133.770 | 局部 TP+定位命中，反馈减少 |
| eb_gen_026_bird__original | Fake/Not | Fake/Not | Fake/Uncertain | 5→4 | 2→2 | 169.594→151.981 | 未编辑原图 Not→Uncertain（局部损失） |
| eb_gen_026_bird__edited | Fake/Tampered | Fake/Uncertain | **Fake/Tampered** | 6→5 | 3→3 | 314.776→214.735 | 局部 TP；定位 IoU 仍 0（未命中） |
| mnw__Real__…0824__q95 | Real/Not | Fake/Tampered | Fake/Tampered | 4→4 | 2→2 | 142.473→149.472 | 两侧均 Real FP/local FP |
| genimage__Real__3aac…__q95 | Real/Not | Real/Uncertain | **Real/Not** | 4→4 | 2→2 | 121.454→115.063 | 局部 Not 正确（候选排除复核后） |
| genimage__SD15__836…__q95 | Fake/Not | Fake/Tampered | Fake/Tampered | 5→4 | 3→2 | 148.290→104.653 | 两侧均 local FP |
| eb_gen_110_gecko__edited | Fake/Tampered | Uncertain/Uncertain | Uncertain/Not | 4→5 | 2→2 | 102.137→142.613 | 两侧均错；A1 局部变为 Not（仍 FN），2轮反馈 |
| genimage__Midjourney__303… | Fake/Not | Fake/Not | Fake/Not | 5→5 | 2→2 | 238.111→147.450 | 正确；A0 有1次格式截断重试，A1 0 |
| autosplice__51724__edited | Fake/Tampered | Fake/Uncertain | Fake/Not | 4→5 | 2→2 | 106.484→144.468 | 局部仍错（Not tampered），2轮 candidate_exclusion 反馈 |

- **定位（8 个编辑样本）**：columbia/44747 两侧均命中（bbox IoU .9917/.8053）；A1 新增命中 67476（bbox .8449/mask .5917）、eb024 edited（.6443/.5904）；55762 虽局部标签正确但 bbox IoU .0409 未达命中阈值；eb026 edited/gecko/51724 edited A1 仍 bbox IoU 0；0824/SD15 的 Tampered 为 FP。A1 的 bbox/mask IoU 均值提升主要来自新增正确候选采纳。
- **标签变化**：overall 仅 1 例（51724 authentic Uncertain→Fake）；local 变化 10 例：正确增益 67476、55762、eb024 edited、3aac、eb026 edited（5），正确损失 eb024 original、eb026 original（2），其余（51724 authentic、gecko、51724 edited）在错误区间变化。无控制器直接改标签；均为模型输出重写/重采纳；A1 `label_rewrite_sessions=0`（存储标签与采纳模型输出一致）。

### 8.4 调查/状态一致性

| 指标 | A0 | A1 | 说明 |
|---|---:|---:|---|
| 首次正式裁决前尚未测局部 | 10/16 | **6/16** | A1 更早完成局部测量（含 §14.188 状态注记改善，不仅验证层） |
| 首次正式裁决仅 PROBE | 10/16 | **6/16** | 同上 |
| tracker 状态 vs 证据链准确率 | 100%（32/32 维） | 100%（32/32 维） | 观测混淆：Measured→Measured 30、Unmeasured→Unmeasured 2；16图无 Unavailable/失败样本，Unavailable 类未在真实16中受检 |
| tool_status 与 evidence 一致 | 16/16 | 16/16 | 两侧均 true |
| 已测却称未测（离线客观校验） | 0 会话 | 0 会话 | 最终 16 图模型输出未出现历史 stale 句 |
| 测量状态客观问题（离线） | 0 | 0 | 同上 |
| report vs tool_status 矛盾 | 0 会话 | 0 会话 | 同上 |
| 运行期 objective issue（A1） | —（A0 无此层） | **0**（16/16 checks 存在、issues={}） | 说明真实 16 图语言质量较好；历史回放负责证明漏检覆盖 |
| Uncertain（overall / local） | 2 / 8 | 1 / 2 | A1 总体/局部弃权减少 |
| 总体 Uncertain 原因 | unmeasured/unfinished_investigation 1；low_reliability/insufficient_evidence 1 | low_reliability/insufficient_evidence 1 | 来自 `abstention_reasons.summary` |
| 局部 Uncertain 原因 | low_reliability 6；ambiguous_response 1；other 1 | low_reliability 1；other 1 | 同上（upper：A0 insufficient7/unknown1；A1 insufficient1/unknown1） |

### 8.5 验证/结案行为对照

| 行为 | A0 | A1 | 说明 |
|---|---:|---:|---|
| LAST CHECK 会话 / checks 总数 | 14 / 26 | 14 / 19 | checks 次数下降 |
| checks 类型 | candidate_exclusion 4；closing_gap 2；coverage 12；closing_consistency 7；local_closing 1 | candidate_exclusion 6；local_closing 5；coverage 7；closing_consistency 1 | 状态注记/结案提示变化后触发结构改变 |
| 反馈轮总数 | 19 | 18 | feedback kinds：A0 last_check19、merged6、label_conflict1；A1 last_check18、merged2 |
| merged feedback 轮 | 6 | 2 | A1 更少多条目同时合并（因触发项减少；单反馈质量保持） |
| 同证据重复反馈组 | 0 | 1 | A1 `autosplice__51724__edited` 连续两轮 candidate_exclusion，第二轮候选清单从 c2/c3 变为 c1（具体候选问题变化，非完全同一 detail 重复；见 §9 残留观察） |
| review rounds | 18 | 18 | 两侧 review audit 均可用 |
| 主动 retest rounds / tools | 13 / pim,trufor | 6 / trufor | A1 更少补测、更多直接结案；expert calls 34→32 |
| 运行期 objective checks | 无该层 | 16/16 会话，0 issues，0 failure | 全部正常/审阅路径写入 `validation_pipeline` |
| evidence/客观纠正 attempted/adopted/failed | 0/0/0 | 0/0/0 | 最终 16 图无客观缺陷触发 |
| candidate adopted / rejected | — | 16 / 18 | 16 个最终采纳；18 个中间 formal 候选被后续轮次 supersede（`rejected_reason=superseded_by_later_candidate`），非事实拒绝；每次采纳 `candidate:vN` 记录 |
| validation_failed / verdict_validation_failed | 0 | 0 | 两侧全部有效裁决、synthesis 未跳过；初跑假阳性导致的失败已在最终重跑消失 |
| label conflict / local downgrade | 1（0824 合并反馈，降级无）/ 0 | 0 / 0 | A1 0824 模型直接给出一致输出；两侧均无控制器改标签 |
| budget / forced / extra final-only | 0 / 0 / 0 | 0 / 0 / 0 | 本 16 图均在正常预算内结案（extra final-only 路径由单测/历史回放验证） |
| 静默 report 改写 / 控制器前缀 | **16/16** | **0/16** | A0 全量 `工具状态：` 前缀+规范化；A1 报告原文逐字保留；16/16 `report_check.verbatim_preserved=true` |
| label 改写 | 0 | 0 | 两侧无控制器改标签 |
| synthesis completed / skipped / failed | 16 / 0 / 0 | 16 / 0 / 0 | 16/16 与 final verdict 一致；frozen_fields/evidence_chain 均 16/16 preserved |

### 8.6 变化案例的实际模型输出/反馈/最终采纳摘录

1. **autosplice__51724__authentic（Real/Not → A0 Uncertain/Uncertain；A1 Fake/Tampered；唯一 overall 改变，新增 Real FP）**
   - A1 模型在 LAST CHECK `local_closing`（提示其局部 Tampered 所引用候选 `strong_candidate=false`，要求说明原图结构/其他有效证据或改 Uncertain/Not tampered；TruFor 0.75+0.60 / PIM 0.90 阈值未改）后，仍输出：report “*图像中镜片反射的卡通图像与真实环境不匹配，TruFor 检测到高响应异常，且无自然结构可解释该异常，支持局部编辑；局部编辑时总体为 Fake。*”
   - A1 最终采纳 `candidate:v2`（3 turns、1 expert call；A0 5 turns/2 calls）。此例说明 LAST CHECK 提示可让模型在弱候选上更倾向 Tampered（模型自主判断失败），不是控制器改标签；对象层未发现客观事实错误（候选引用/工具状态一致）。
2. **autosplice__67476__edited（Fake/Tampered；A0 Fake/Uncertain → A1 Fake/Tampered；+局部 TP/定位）**
   - A1 两次 LAST CHECK：先合并 `closing_consistency + coverage_review`（指出把 trufor/pim 说成未定缺口且未调用、未提供足够局部覆盖）；后 `local_closing` 指出非强候选需更充分证据。模型随后采纳 `candidate:v3`，report：“*整图由AI生成，PROBE高分支持；局部编辑检测工具pim和trufor均支持局部Tampered，原图无具体结构能解释热区。*” 最终 bbox IoU .8449 / mask .5917，loc_hit=true；6 turns/3 calls。
3. **eb_gen_024_cat__edited（Fake/Tampered；A0 Fake/Uncertain → A1 Fake/Tampered；+局部 TP/定位）**
   - A1 单轮 `local_closing` 后模型采纳 `candidate:v2`，report：“*图像整体为AI生成（PROBE分数0.8938），且局部存在编辑（TruFor检测到猫和蛋糕区域响应明显），支持整体为Fake。*”（按实际 trace 报告），4 turns/2 calls；bbox IoU .6443 / mask .5904，loc_hit=true。A0 6 turns/3 calls。
4. **eb_gen_026_bird__edited（Fake/Tampered；A0 Fake/Uncertain → A1 Fake/Tampered；局部 TP 但定位未命中）**
   - 修复假阳性后 A1 仅收到 `coverage_review`（“共同支持”把整图能力与局部能力写成相互验证，以及措辞限制），无客观同区冲突（实际 c2 mask IoU .826，文字明确说明交叠），最终采纳 `candidate:v2`，report：“*图像整体为 AI 生成，存在明显的局部编辑痕迹，主要集中在图像右下角。*” 5 turns/3 calls；bbox/mask IoU 0（定位未命中），说明局部标签改对不等于定位正确。
5. **eb_gen_024_cat__original / eb_gen_026_bird__original（Fake/Not → A0 正确 Not tampered；A1 Fake/Uncertain，局部损失 2 例）**
   - A1 两例均因 `coverage_review`（局部 Uncertain 但局部工具仍可调用/需要先补测或解释）后模型给出 local Uncertain。实际 model report（eb024 original）：“*…局部编辑未发现明确证据，TruFor返回的高响应区域（c1）可靠性中等且无具体可见编辑痕迹，故标记为Uncertain。*” 与 A0 的 Not tampered 相比，模型在“高响应低/中可靠性候选”上更保守；属于模型证据采纳策略变化（P-22/P-23 范畴），本轮未改采纳规则。eb026 original 同理由 Not→Uncertain；4 turns/2 calls。
6. **genimage__Real__3aac…（Real/Not；A0 Real/Uncertain → A1 Real/Not tampered，正确）**
   - A1 `candidate_exclusion`（提示 c1 bbox [0,0,470,398] 高响应候选可靠性 0.462、缺同区排除依据）后模型采纳 v2，report：“*图像整体为真实，无明显局部编辑痕迹。PROBE 低档分数支持整体真实，TruFor 响应虽高但可靠性中等且无具体结构解释，不足以支持局部 Tampered。*” 正确；4 turns/2 calls。
7. **autosplice__51724__edited / eb_gen_110_gecko__edited（局部仍错/新形态）**
   - 51724 edited：A1 两轮 `candidate_exclusion`（先 c2/c3 再 c1 高可靠性候选）后模型把局部从 Uncertain 改为 Not tampered（truth Tampered）→ local FN；5 turns/2 calls。gecko edited：A1 coverage+candidate_exclusion 后局部 Uncertain→Not tampered（truth Tampered）→ local FN；5 turns/2 calls。两者说明候选排除 LAST CHECK 可促使模型解释候选，但模型可能过度转为 Not tampered/仍无法定位；控制器未改标签。
8. **eb_gen_026_bird__original / edited（修复前试跑 vs 最终）**
   - 修复前试跑：eb026 original 触发 ledger 错配纠正（高置信度概率被当 reliability；响应<0.75 规则阈值被当 fabricated），eb026 edited 触发同区否定误报并最终 `validation_failed`/synthesis skipped（extra final-only 也因同一误报失败）。修复后最终 A1：original 无客观问题，经 coverage_review 后 Uncertain 并采纳 v2（4 turns/2 calls）；edited 无客观问题，经 coverage_review 后 Tampered（5 turns/3 calls）；均 synthesis completed、无 validation failure、无报告改写。该对照验证了“误报会放大为错误纠正/失败”的风险以及回归测试的必要性。

### 8.7 对照结论（不夸大）

- A1（§14.188+§14.189 分支）在 16 图：**overall 正确率持平 13/16**；总体错误形态从“2 abstain+1 FP”变为“1 abstain+2 FP”（51724 authentic 由 abstain 变 Real FP）；**局部正确/TP/F1/定位显著上升**（6→9、TP2→6、F1 .333→.706、loc_hit2→4），但有 **2 例未编辑原图正确 Not→Uncertain 损失**及 51724 authentic/51724 edited/gecko 的局部错误形态变化；因此不是全面单调提升，模型证据采纳仍不稳定（属 P-22–P-25 后续）。
- 工程链路方面：16/16 原始报告逐字保留（A0 16/16 被前缀改写 → A1 0）、16/16 synthesis completed 且冻结一致、0 validation failure、0 label rewrite；LAST CHECK checks 26→19、反馈轮19→18、merged feedback6→2、retest 13→6、专家调用34→32、模型轮次71→66；运行期 objective 层 16/16 正确落盘且无假阳性。成本/墙钟下降与轮次/截断减少一致；prefix cache命中率小幅下降是 prompt 缩短/变化的结果，非缓存配置变化。
- 注意：A0 是 formal main `fbe1c65b`（含 §14.187 原图/上下文修复），A1 同时含 §14.188 状态注记/状态源改动与 §14.189 校验/结案改动；本轮 16 图变化不能全部归因于 §14.189 的验证层（最终 16 图中 objective 层未触发），更可能来自 §14.188 状态注记与现有 LAST CHECK 反馈/模型随机性的共同作用。真实模型输出仍存在标签/定位错误，工程通过不等同于准确率问题解决；按要求停在 16 图，不扩 60，不合并 main。

---

## 9. 文档/问题状态与剩余清理项

- `CONTROLLER_AUDIT.md` 已追加 §17：逐项 P-02（已解决）、P-03（校验层级已解决/旧覆盖规则拆分部分）、P-04（已解决）、P-06（部分解决）、P-07（已解决）、P-17/P-20/P-21（部分解决）；P-01/P-14/P-05/P-16 按前序保持；P-08/P-09/P-10/P-11/P-12/P-13/P-15/P-18/P-19/P-22–P-25、AV-8 未在本轮解决/未开展。完整问题清单和原编号保留，未删除历史状态。
- `KNOWN_ISSUES.md` 新增 §AX（复用/关联原 P/AW 编号，不重复造问题）：见文档。
- `plan.md` 追加 §14.189（基线、改动、测试、离线回放、16 图对照、后续）；`claude_operation_log.md` 追加本轮操作记录（真实时间戳、文件清单、提交/推送核对）。
- 仍需清理/观察（不阻塞本轮验收，供 §14.190 前后续）：
  1. `_local_closing_gap` 旧 regex/LAST CHECK entry 与 `validation_pipeline` 新测量规则并存（反馈已 dedupe，历史兼容用；建议迁移后删除旧平行 regex）。
  2. `coverage_issues` 仍同时承担部分客观标签/局部测量与主观覆盖策略（标签冲突已去重/常开复核，但未彻底分 profile）。
  3. `_normalize_measured_tool_status` 已无运行期调用（仅旧直接测试保留），应在下次清理删除或标 deprecate。
  4. legacy `evidence_check`/`coverage_check`/`certainty_check`/`verdict_validation` 与 `validation_pipeline` 多套兼容字段并存；`EvidenceLedger`/空间检查仍在 controller 中（P-13 纯模块未做）。
  5. inline 证据/客观纠正为单次（计 1 model turn，非无限；预算边界交单次 extra final-only）；client 格式重试仍在当次 call 内不占 controller turn（§14.185 边界）。
  6. 真实 16 图显示候选排除/局部复核提示可能把模型推向 Tampered 或 Not tampered 过度修正（如 51724 authentic 新 FP、51724 edited/gecko Not tampered、eb024/026 original Not→Uncertain），属于模型证据采纳/提示策略（P-22/P-23/P-08），不应以控制器硬规则替代模型判断。
  7. 真实 16 图 `candidate_exclusion` 出现同证据不同候选清单的连续反馈（51724 edited），LAST CHECK detail 去重按候选集合变化而重触发；若后续希望减少轮次，可在 ReviewPlanner 中按证据状态/候选合并键进一步统一（本轮保留既有 trigger/dedup 语义）。
  8. `A0` 正式 main 仍保留旧报告前缀/改写与旧误报规则；本轮未修改 main，A1 的改进只在当前分支。

---

## 10. 最终八问直答

1. **客观事实校验是否独立于 LAST CHECK 并覆盖每个正式裁决？**
   是。新增常开客观层 `evaluate_objective_facts`（`state_machine/validation_pipeline.py`）读取每轮 verdict-time `InvestigationTracker` snapshot/证据/候选，覆盖 normal、LAST CHECK 返回后、证据/客观纠正、预算强制/冲突/emergency、extra final-only；`validation_pipeline.objective_facts.checks` 逐轮/逐候选落盘，`last_check=False` 仍运行（测试 `test_stale_measurement_report_corrected_with_last_check_off`、`test_label_conflict_is_objective_and_independent_of_last_check`、`test_forced_conclusion_uses_same_objective_validation` 等）。客观校验不进 `last_check_seen_issues`，LAST CHECK 去重不豁免；`evidence_examples`/历史回放 556+扩展已验证。
2. **历史 measured-but-claims-unmeasured 的 63067 / 9e37 是否识别？**
   是。63067_A1 turn11（reasoning/report “局部编辑未被测量”而 TruFor `E-d1151586ed` 已测）与 9e37_A2_stale turn15（“当前无任何局部编辑测量…尚未取得局部编辑测量”而 TruFor/PIM 已测）均被 `local_measured_claimed_unmeasured` 识别（focus 均显示；556 主范围新检出 2/2 均为 true_factual_contradiction；扩展 6 会话/8 轮全部真实矛盾）。161_adm_85/eb_gen_073 等旧 local_closing 已覆盖的 stale 也由客观层识别但不作为新检出；未出现相同旧句漏检。
3. **合理证据不足/判断措辞是否被误杀？**
   最终实现否。`未发现明确局部编辑证据`、`现有测量不足以确认局部篡改`、`未检测到强信号/局部响应`、`未返回局部编辑证据`（能力 scope）、`PIM 尚未调用`（真实未测）、`若/如果/等待/需调用`计划条件、`未提供具体同区反证`、规则阈值 `响应<0.75/可靠性<0.60`、`高置信度AI生成概率` 均有排除/回归测试；历史回放新检出分类中合理措辞误报 0。真实试跑曾暴露的 2 类误报已修复并加回归后重跑，最终 16 图运行期 objective issues=0、离线 objective issues=0。
4. **纠正结果覆盖原有效结论与报告静默改写是否修复？**
   是。`ValidationCandidateManager` 保留全部 raw/parsed/objective/adopted/rejected_reason；normal/证据/客观/extra final-only 纠正必须通过 final 协议、合法标签、非空 report、最新 snapshot 客观事实复验才 adopted，否则不覆盖原输出/标签/报告并显式记录 `failed`/拒绝原因；原结论存在必须修复客观错误时不会为了保留而标记合法（两版 raw 均记录，失败显式）。运行期 `_normalize_measured_tool_status`、`工具状态：` 前缀、硬编码模型口吻兜底全部删除；模型 report 逐字保留并 `report_check` 结构化记录缺失/来源/verbatim 等；最终缺 report 显式 missing/failure。16 张对照中 A0 16/16 前缀改写 → A1 0/16 改写、16/16 原文保留；历史 57 纠正案例中 46 失败案例的旧 raw 覆盖路径已被门控/记录化替代（历史 trace 未回写）。
5. **LAST CHECK、客观校验、预算与纠正权限是否统一？**
   核心统一、保留透明边界（部分解决）。三层职责清晰；LAST CHECK 主观复核与客观层共享同一 verdict-time snapshot，反馈按标签冲突优先/LAST CHECK+objective/certainty/证据纠正合并；统一 `budget_remaining_now`（model turns & expert calls），修复 `local_closing <=` 与 `coverage_review` 缺 expert budget，`budget_context` 记录剩余轮次/专家/可调用工具/retest_possible；仅客观错误→rewrite-only，调查问题且预算/协议允许→保留自主补测；预算边界不再未记账 inline correction，deep local 交由唯一一次 extra final-only（也需协议/标签/客观/报告校验）；不加专家预算/额外轮次/无限纠正。残留：legacy `local_closing` regex/coverage 双职责/多套兼容字段、inline 纠正仍单次、client 内部格式重试不占 controller turn（见 §9）。
6. **仍存在哪些重复/冲突/死逻辑？**
   如实列出：① 旧 `_local_closing_gap` 兼容 regex 与 pipeline 测量规则并存（运行期 LAST CHECK entry 仍在，反馈去重抑制）；② `coverage_issues` 仍兼具客观标签/局部测量与主观覆盖职责（标签冲突合并去重+objective 常开补查，未彻底拆 profile）；③ `_normalize_measured_tool_status` 运行期无调用但 helper 及旧测试仍在（待删除/废弃标注）；④ `evidence_check`/`coverage_check`/`certainty_check`/`verdict_validation` 与 `validation_pipeline` 双轨兼容字段；⑤ `_same_region_*`/`EvidenceLedger` 仍在 controller/既有模块，未抽纯模块（P-13）；⑥ 旧提示词冲突/重复与 PromptBuilder 单一来源（P-08/P-10/P-18）、PIM compact/legacy halting/审计私有依赖/坐标/模型采纳（P-09/P-12/P-13/P-15/P-22–P-25）未做。未发现死代码导致运行期绕过客观层；`validation_pipeline` 为权威新层，旧 helper/字段仅兼容/复核策略/待清理。
7. **16 图检测、主动调查、成本变化如何？**
   见 §8 全表。摘要：overall 正确率持平（13/16→13/16；error1→2, abstain2→1；Real FP1→2），local 正确 6→9、TP2→6、FP2→3、FN6→2、Uncertain8→2、F1 .3333→.7059、loc_hit2→4、bbox IoU .2246→.4159、mask IoU .1721→.3251、both6→9；首次裁决前未测局部 10→6、仅PROBE首次裁决10→6；LAST CHECK checks26→19、反馈19→18、merged6→2、主动 retest13→6、expert calls34→32、model turns71→66；input tokens −7.55%（investigation −8.29%、visual −11.61%）、generated −12.54%、wall707.995→587.163s（−17.07%）、吞吐+20.57%，prefix cache hit81.77→81.17%（prompt 变短）、GPU peak 49,092.1 MB 两侧相同。无运行期 objective 触发（最终 A1 16/16 issues=0）、无 validation failure、16/16 report 原样、16/16 synthesis 完成一致；损失包括 2 个未编辑原图正确 Not→Uncertain、51724 authentic Real FP 等，不宣称单调提升；A0/A1 差异包含 §14.188 状态层改动，不能全归因 §14.189。
8. **是否已准备好进入 §14.190（提示词语义统一/重复清理），还是先修当前发现？**
   工程主链和离线/真实 16 图验收已通过，可以进入下一阶段，但建议 **先做一轮小清理再开 §14.190**：清理/迁移 §9 的 1–5 项（legacy local_closing regex、coverage profile 拆分、废弃 helper、兼容字段/纯模块依赖），并评审真实 16 图暴露的模型采纳/候选排除行为（51724 authentic 新 Real FP、51724 edited/gecko 过度 Not tampered、两例未编辑原图转 Uncertain）——这些属提示/证据采纳策略问题，不能在 §14.190 用更强硬规则或改阈值掩盖；同时保留本轮“仅工程与 16 图、不扩 60、不合并 main”的边界，等待用户 review 后再决定是否升 60/SFT/合并。若用户希望立即只做提示词语义统一，§14.189 的新客观层/候选管理/报告保留与回归网已足以支撑后续改动，但上述清理与模型行为观察应列入 §14.190 的前置检查清单。

---

## 11. 产物、复现与验证记录

- **代码/测试提交**：`d1d347cf`（`feat(plan-14.189): unify objective validation and closing flow`；branch `codex/unified-investigation-state`，未合并 main；文档/实验产物随后补提交）。
- **核心文件**：`state_machine/validation_pipeline.py`（新增，~1200 行）；`state_machine/controller.py`（三层接线/反馈合并/预算边界/候选管理/报告保留/强制与 extra 校验）；`utils/evidence_ledger.py`（2 类真实误报修复 + 回归）；`tests/test_validation_pipeline_14189.py`（26 项）。
- **离线回放**：`scripts/replay_validation_pipeline_14189.py` → `sft_data/validation_pipeline_14189_20261223/{summary.json,per_turn.jsonl,per_session.jsonl,new_detections.csv,focus_cases.json,correction_cases.json}`；0 回放错误；主 556（1382 轮）、扩展 1340（3042 轮）、focus 12。
- **真实对照**：`scripts/analyze_validation_pipeline_14189.py` → `real_compare/A0_16`（main fbe1c65b worktree）、`real_compare/A1_16`（d1d347cf），`real_compare_config.json`、`real_compare_summary.json`、`per_image_14189.json/.csv`、`cases_14189.json`；真实 run 日志/records/traces/failures/perf/gpu 文件保留在各自目录。
- **测试日志**：`pytest_full_14189.log`（**2157 passed, 6 skipped, 2 warnings in 92.18s**；exit 0，2026-12-24 00:25 CST 左右最终运行）；定向新增 26 passed；相关旧套件通过。
- **复现命令（只读历史/CPU 分析）**：
  - `python scripts/replay_validation_pipeline_14189.py`
  - `python scripts/analyze_validation_pipeline_14189.py`
  - `pytest -q tests/test_validation_pipeline_14189.py`
  - 真实对照：A0 在 `/root/autodl-tmp/innovation_project_a0_14189` 用 `scripts/run_vllm_14160.py`（同配置表），A1 在主仓库同一命令；不重跑 GPU 时直接读上述产物。
- **边界声明**：历史 trace/records 未回写；`dataset/benchmark200_v2_preview.zip` 未触碰；未运行 SFT、未扩大 60 图、未合并/推送 main；实验结论不替代准确率/采纳策略评估；等待用户 review。
