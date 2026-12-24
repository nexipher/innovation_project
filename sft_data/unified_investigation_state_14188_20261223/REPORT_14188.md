# §14.188 统一调查态运行期接入与历史离线回放报告（2026-12-23）

- **分支/基线**：`codex/unified-investigation-state`，从 `origin/main` **`fbe1c65b`**（§14.187 合并基线）新建；本轮不合并 main。
- **范围**：把既有 `InvestigationTracker` 正式接入 controller 运行期，作为调查测量状态的统一来源；严格区分客观测量状态（`Unmeasured`/`Measured`/`Unavailable`）与最终法证裁决（`Uncertain`/`Tampered`/`Not tampered`/`Real`/`Fake`）；保留既有取证策略、模型自主权、提示词/原则/证据规则/工具选择/裁决 schema、LAST CHECK 触发/去重/权限/预算；**未迁移 §14.146–§14.155 三阶段研究**；**未运行 GPU/MLLM/专家评测，未做 SFT，未优化策略/阈值/权重/提示词**；离线回放只读历史 trace/records，历史产物未回写。
- **测试**：新增 `tests/test_unified_investigation_state_14188.py` **23 passed**；全量 `pytest -q` **2131 passed, 6 skipped, 2 warnings in 86.57s**（日志 `pytest_full_14188.log`）。
- **产物目录**：`sft_data/unified_investigation_state_14188_20261223/`（本报告、`summary.json`、`per_session.jsonl`、`per_session.csv`、`set_summary.csv`、`focus_cases.json`、`pytest_full_14188.log`）；回放脚本 `scripts/replay_unified_investigation_state_14188.py`。

---

## 1. 代码审计与范围边界（旧状态 vs 原始事实 vs 离线）

阅读并核对：`state_machine/investigation_state.py`（既有 tracker）、`investigation_audit.py`、`abstention_reasons.py`、`controller.py`（`run()` 会话循环、专家执行、LAST CHECK/closing、最终组装、独立 synthesis）、`utils/evidence_ledger.py`、`utils/coverage.py`、`state_machine/evidence_tokenizer.py`、`state_machine/synthesis_report.py`、`utils/logger.py`。

| 数据/状态 | 旧来源与用途 | 分类 | §14.188 处理 |
|---|---|---|---|
| `evidence_chain` | controller 追加每个真实 token/失败 token；ledger、coverage、synthesis、audit 读取 | **原始事实（保留）** | 保持不变，仍是数值/候选/artifact 的原始记录 |
| `measured_sources` | `run()` 内 dict `source→evidence_id`；重复跳过、状态注记、tool_status、closing 检查 | 旧运行期派生状态 | 保留为**兼容派生视图**；tracker 每次真实成功测量后 sync 覆盖；token 完成前仅作临时兼容映射，不由其单独决定最终状态 |
| `failed_sources` | `run()` 内 set；状态注记/失败反馈、tool_status、closing | 旧运行期派生状态 | 保留为兼容派生视图；由 tracker failure 事件派生 |
| `skipped_duplicate_calls`/`skipped_sources` | 执行前重复跳过计数与提示 | 执行事件 | 保留计数；同时写 tracker `duplicate_call_skipped` 事件，不增加测量 |
| `unavailable_tool_calls`/`failed_tool_calls` | trace/计数/提示 | 执行事件 | 保留；tracker 写 `request_not_executed`/`failure`，不增加测量 |
| `_state_note` | 每次现场从 token 重算 failed/remaining，local_note 对已测/未测不分叉地写“已有一份局部证据” | 旧派生提示 | 改为读取 tracker snapshot；显示维度状态、已测工具/evidence_id、失败/不可用原因、可调用/可复核工具、剩余预算/权限；local 文案按状态分支 |
| `_tool_status` | 最终再从 served/measured/failed 重算 | 旧派生报告 | 改为读取冻结 snapshot（`derive_tool_views`）；兼容旧自定义源回退 |
| `coverage_review`/`closing_gap`/`local_closing`/`candidate_exclusion` | 分别读 token/dict 或局部变量 | 旧多处读取 | 保留原触发/去重/反馈权限/预算；统一读取 `check_views`/tracker snapshot 派生视图；`coverage_issues` 新增可选 `tool_state` |
| `EvidenceLedger` | 从 evidence_chain 校验数值/字段/方向/引用 | 原始证据校验（保留未改） | 仍读取原始 evidence_chain（值与引用权威，不是测量进度源）；未改规则/阈值 |
| `EvidenceTokenizer`/rectifier/candidate/space | 原始 token 投影与候选计算 | 原始证据处理（保留未改） | 本轮不变 |
| `synthesis_report.prepare_independent_synthesis` | 自己从 evidence_chain 重算 measured/failed | 旧派生输入 | 新增 `investigation_state` 参数；deep 会话传入冻结最终 snapshot，以 snapshot 的 measured/failed 为权威，原 evidence_chain 仍提供实际值与 artifact |
| `InvestigationTracker` | 仅测试和 `investigation_audit.py` 事后回放，运行期从未创建 | 仅离线审计 | **提升为运行期每会话唯一测量状态机**；新增执行事件/上下文/派生视图/事件 seq；离线回放复用同一转移 API |
| 最终 Uncertain/Tampered 等 | 模型输出/裁决 schema | 最终裁决（不混同测量态） | 未改 schema/标签；`abstention_reasons` 增加因果归类 audit 字段，不改标签 |

**原则**：`Unmeasured`/`Measured`/`Unavailable` 只表达客观测量进度（不表达证据充分性，也不表示应结案/应弃权）；`Measured` 后模型仍可复核、保留 Uncertain；`Uncertain` 是最终标签，不因“未测量”自动出现。没有增加强制调用或禁止结案规则。

---

## 2. Before / After 架构与运行期接线点

### Before

```
expert execution ──► evidence_chain / measured_sources / failed_sources / skip counters
                         │
        ┌────────────────┼──────────────────┬─────────────────┐
        ▼                ▼                  ▼                 ▼
   _state_note       _tool_status      coverage/ledger   synthesis_report
   现场重算 failed/   现场重算           各自从 token 重算  自己重算 measured/failed
   remaining；local 文案不区分已测/未测
                         │
              investigation_audit.build_session_investigation_audit（事后另建 tracker 回放）
```

### After（§14.188）

```
run() 会话开始：InvestigationTracker(registry, 实际 served experts/capabilities)
  ├─ update_execution_context(phase/tools_allowed/allowed_tools/forced_closure/budget/...)
  ├─ 真实工具事件：measurement / failure / duplicate_call_skipped / request_not_executed
  │                 / budget_exhausted / termination(closure_kind, forced, extra_final_only)
  ├─ 每轮/事件后快照 → trace metadata.investigation_state_snapshots（含 event_seq）
  └─ 最终冻结：final_investigation_snapshot（frozen=true, consistency, event history）
             │
             ├─ measured_sources / failed_sources（兼容派生视图，自 tracker sync）
             ├─ _state_note（读 snapshot）
             ├─ LAST CHECK/closing checks + coverage_issues(tool_state=check_views)
             ├─ _tool_status（读冻结 snapshot）
             ├─ _run_independent_synthesis → prepare_independent_synthesis(investigation_state=冻结 snapshot)
             ├─ build_session_investigation_audit(runtime_investigation_state=冻结 snapshot)
             │    └─ 离线 replay/审计共享同一 tracker transition；报告 runtime_vs_offline_consistency
             └─ counters.investigation_state_runtime + 结果/记录
```

**运行期接线点（`state_machine/controller.py`，当前行号）**：
- 每会话初始化：`controller.py:3800`（`_new_session_tracker` 3515；初始化上下文、`session_start` 快照；每轮 `turn_start` 上下文更新约 3927+）。
- 真实工具事件：不可用请求 `:4391`；执行前重复跳过 `:4429`；执行失败 `:4496`；重复 evidence_id 忽略 `:4598`；成功测量（token 完整后）`:4998`；每次事件后 `_sync_tracker_views` 同步兼容视图。
- 结算/最终：`check_views = self._sync_tracker_views(...)` `:5437`；coverage `tool_state=check_views` `:5775`、`:6610`（extra final correction 前另取 `derive_tool_views`）；`_tool_status` 冻结 snapshot `:7528`；终止/预算/closure 事件 `:7473`；冻结状态 `:7496-7512`；synthesis `:7608-7611`（`_run_independent_synthesis` `:8618`）；audit runtime 状态 `:7747`；快照/运行元数据写入 counters `:7836`。
- 状态注记/状态工具：`_tool_status` `:8851`；`_state_note` `:8945`。
- 模块辅助：`state_machine/investigation_state.py` `record_duplicate_skipped` `:569`、`record_request_not_executed` `:610`、`record_termination` `:707`、`measurement_availability` `:942`、`replay` `:1201`、`derive_tool_views` `:1278`、`trim_snapshot_for_trace` `:1383`；`investigation_audit.py` runtime 合并 `:1108-1150`、离线事件记录 `:708/:725/:991`；`utils/coverage.py` `_state_sources` `:87`、`coverage_issues(...tool_state)` `:177/:331`；`synthesis_report.py` `:812-824`。

**旧变量保留/合并/替换**：
- **保留**：`evidence_chain`（原始）、`skipped_duplicate_calls`/`unavailable_tool_calls`/`failed_tool_calls` 等 trace 计数、提示/策略行为。
- **合并为派生视图**：`measured_sources`/`failed_sources`（成功/失败/重复/预算事件后由 tracker snapshot 同步；`_state_note`/`_tool_status`/closing/coverage/synthesis 不再自行重算）。
- **替换**：`_state_note` 内部 failed/remaining 重算、`_tool_status` 内部测算、`coverage_issues` 由 controller 传入统一视图；离线 audit 消费 runtime 冻结状态而不是继续作为唯一真相。
- **未改/仍保留独立逻辑（透明记录）**：`EvidenceLedger` 的数值/字段/引用规则、`EvidenceTokenizer`/rectifier/candidate 空间逻辑、`_local_closing_gap` 等 LAST CHECK 文本检查、报告 `_normalize_measured_tool_status`+前缀（P-07 未修）、`_tool_status`/`_state_note` 对未注册旧自定义源的兼容回退。

---

## 3. 测量状态转移契约与六类示例

状态规则（每维度独立，按 capability registry）：`Unmeasured`=无有效测量且仍有未尝试/未失败的适用工具；`Measured`=≥1 有效测量（其他工具失败/重复跳过/预算耗尽不丢失测量）；`Unavailable`=无有效测量且无可用适用工具（无服务工具或全部适用工具失败/不可用）。`available_tools` 由执行上下文（阶段/权限/预算/强制结案）即时过滤；`unused_tools` 保留从未尝试事实；`blocking_reason`/`measurement_availability.budget_limited` 区分“工具不可用/全失败”与“仍可补测但预算/权限受限”。失败/跳过/拒绝/请求未执行永不计数为成功测量。

| 场景 | global (`whole_image_origin`) | local (`local_manipulation`) | 关键事件/字段 |
|---|---|---|---|
| 会话开始（PROBE/TruFor/PIM 注册） | Unmeasured；available `probe` | Unmeasured；available `trufor,pim` | init 事件；`available_tools` |
| PROBE 成功后 | **Measured**；measured `probe(E-...)` | Unmeasured；available `trufor,pim` | `measurement`，global 不丢 local 进度 |
| TruFor 成功、PIM 未调 | 保持原状态 | **Measured** `trufor(E-...)`；PIM `available_for_review`/`unused=pim`，可重测 true | 测量保留；状态注记显示“可复核：pim” |
| TruFor 失败、PIM 仍可调 | 保持 | **Unmeasured**；failed `trufor(reason)`；available `pim`；status_detail `unmeasured_with_measurement_failure` | `failure` 事件；失败不是阴性证据 |
| TruFor 成功后 PIM 失败 | 保持 | **Measured** 保留 `trufor(E-...)`；failed `pim(reason)`；status_detail `measured_with_partial_failure` | 新失败不覆盖有效测量 |
| 两个局部工具均失败/无适用工具 | 保持 | **Unavailable**；`unavailable_reason=all_applicable_tools_failed` 或 `no_applicable_tools_served` | 无可用工具原因 |
| PIM 先、TruFor 后（顺序无关） | 独立 | 最终 **Measured**；两个 evidence_id 与 source 归属保留，顺序仅作事件历史 | 参数化测试覆盖两种顺序 |
| 重复调用（已测工具） | 不变 | 不变 | `duplicate_call_skipped`，`measurement_counted=false`，`prior_evidence_id` |
| 请求未执行（不可用/最终权限拒绝/强制结案/extra 纠正） | 不新增测量 | 不新增测量；工具不因此变 failed | `request_not_executed`，`executed=false`；不改变状态 |
| 预算耗尽 | 状态保留；未测工具 `available_tools=[]`，`blocking_reason=budget_exhausted`，`budget_limited=true`（不误标为工具不可用） | 同左；已测仍 Measured | `budget_exhausted` + `termination` 事件；预算与工具不可用区分 |
| 正常/强制/extra final-only 结案 | 状态不变 | 状态不变 | `termination.closure_kind`：`normal` / `forced_conclusion` / `extra_final_only` / `extra_final_only_after_forced_closure`；`forced_conclusion_turns` / `extra_final_only_used` |
| LAST CHECK 退回后补测 | 依新事件更新 | 从 Unmeasured→Measured，state note 随之更新 | LAST CHECK 读同一 snapshot；原触发/去重/权限/预算未改 |

**Uncertain 因果归类（`abstention_reasons.py`，仅 audit，不改标签）**：保留原有 10 个 reason code，不新增重复 code；新增 `cause_kind`（`model_active_abstention` / `incomplete_investigation` / `system_execution_failure`）与 `cause_group`（8 组映射：`measurement_not_done`、`tool_failure_or_unavailable`、`budget_exhausted`、`insufficient_evidence_after_measurement`、`unresolved_multi_expert_conflict`、`ambiguous_region_response`、`format_protocol_validation_failure`、`other_unknown`）。现有 upper_category/subreason 保留；active abstention、未完成调查、系统执行失败在 summary 中并排可见；`system_execution_occurred` 与 `system_execution_caused_abstention` 继续分离。

---

## 4. 状态注记 Before / After 可见示例

以 §14.186 A0 `63067_edited` 的 PROBE 后、TruFor 返回前的真实状态为例（`A0_remaining44/batch2/traces/forensic_sft_session_20261223_213847_63067_0.json` 第一条 state note）：

**Before（历史 trace 原文节选）**：
```
问题状态：
- 整图真伪（whole_image_origin）
  - probe：已测量（E-b7d4a53f99）
- 局部编辑与定位（local_manipulation）
  - trufor：尚未测量
  - pim：尚未测量
尚可调用（尚未尝试）：trufor、pim。已尝试但失败：（无）。
...
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。...
已有一份局部证据，是否结案取决于具体疑点是否仍影响局部判断；...
```
问题：同一段注记同时说 `trufor：尚未测量` 与“已有一份局部证据”（局部未测却声称已有局部证据）；也没有显式 objective 维度状态或预算/权限字段。

**After（同一状态用新 tracker snapshot 渲染）**：
```
问题状态：
- 整图真伪（whole_image_origin）
  - 状态：Measured；已测量：probe(E-b7d4a53f99)；失败：无；可复核：无
  - probe：已测量（E-b7d4a53f99）
- 局部编辑与定位（local_manipulation）
  - 状态：Unmeasured；已测量：无；失败：无；可调用：trufor、pim
  - trufor：尚未测量
  - pim：尚未测量
尚可调用（尚未尝试）：trufor、pim。已尝试但失败：（无）。
当前阶段/权限：investigation；剩余预算：专家调用 4/5，模型轮次 5/6（预算未耗尽）；动作权限：可调用一个尚未测量的适用工具，或直接结案。
...
局部问题只能由局部能力工具的测量回答；尚未测量时不要写成 Not tampered。...是否结案取决于具体疑点是否仍影响局部判断；...若局部工具尚未尝试且预算允许，先补测；...
```
TruFor 返回后新注记改为：`状态：Measured；已测量：trufor(E-d1151586ed)；失败：无；可复核：pim`，并只写“目前已有有效局部测量（trufor(E-d1151586ed)）”，不再出现“尚未测量时…”与“已有局部测量”并存的矛盾。失败场景注记为 `状态：Unmeasured；失败：trufor(原因)；可调用：pim`；预算耗尽场景显示 `预算已耗尽` 与 `尚未尝试但当前不可调用：…（预算已耗尽）`，与工具不可用的 `不可用原因：…` 分开。原有格式检查/结案前检查/原则语句保留；测试断言旧可见关键字仍满足。

---

## 5. 历史离线回放

脚本：`scripts/replay_unified_investigation_state_14188.py`（只读；无 MLLM/专家/GPU；历史 trace/records 未修改）。对每个 trace 调 `audit_from_trace`（共享 `InvestigationTracker` 转移，含新增 duplicate/request/termination 转移），与旧 controller/token 派生状态逐事件/逐会话比较；focus A2 trace 从历史分支 `origin/codex/deep-state-visual-order` 的 git object 只读读取（当前工作区没有该文件）。

### 5.1 实际可用集合与数量

| 集合 | 优先级 | 实际回放 trace | 说明 |
|---|---:|---:|---|
| §14.186 A0 完整60 | 1 | 60 | deep；A0_16+A0_remaining44 |
| §14.186 A1 完整60 | 1 | 60 | deep；A1_16+A1_remaining44 |
| §14.166 历史200图 deep | 2 | 200 | `inference_acceleration_14166/A/batch1..4` |
| §14.171–173 跨域80 Agent（deep） | 3 | 80 | pilot50 E_deep 50 + eval30 E_deep 30 |
| §14.171–173 跨域80 Agent（fast） | 3 | 80 | pilot50 D_fast 50 + eval30 D_fast 30 |
| §14.171–173 fast历史 | 4 | 60 | `fast_anonymous_14133` |
| 历史预算耗尽特殊案例 | 4 | 10 | 旧 base200/deep_base 等 `halting_reason=budget_exhausted` |
| 历史重复跳过特殊案例 | 4 | 11 | 旧 D0/D1/supplement等 `skipped_duplicate_calls>0` |
| **去重后合计** | | **556** | 预算/重复特殊集重叠 5 条已去重；416 deep + 140 fast；0 回放错误 |
| 重点案例（单列，不重复计入） | focus | 7 | 63067_A0/A1/A2、9e37_A0/A1/A2_stale/supplement |

注：§14.166/跨域/历史 fast 的 trace 未存 `investigation_state`（§14.170 审计前的历史产物）；回放只读重建。历史可用 trace 中未发现带 `failed` token 或 unavailable/未执行请求的会话（实际可用失败工具历史=0；运行时失败/不可用/拒绝/强制结案/extra final-only 由新增测试覆盖；预算历史可用=10 条特殊集/去重后 12 会话含预算标签）。

### 5.2 逐事件/逐会话对比结果（556 唯一会话）

| 指标 | 结果 |
|---|---|
| 有效测量 expert 集合 old vs new 相等 | **556/556**（0 diff） |
| evidence_id/source 归属 equal | **556/556**（0 diff） |
| evidence_chain 测量映射 = tracker 视图 | **556/556** |
| failed 集合相等 | **556/556**（0 diff） |
| 多专家（≥2 measured）证据保留 | **489/489**（全部 evidence_id 保留在 tracker measurements，且 source→evidence_id 与 token 一致） |
| tracker history old→new 事件数 | 2798 → 2815（+17）；全部为显式 `duplicate_call_skipped` 事件 |
| raw `skipped_duplicate_calls` vs tracker duplicate events | raw 15 vs tracker 17；**2 条历史 metadata 少计**（E60 `51724`、`eb_gen_045_..._edited` 实际重复事件被旧 metadata 记 0，新 tracker 记 1）；其余一致；无重复被计为测量 |
| tracker `request_not_executed` 事件 | 历史集 0（无此类历史记录；运行时事件契约由测试覆盖） |
| unavailable 请求会话 | 0（历史集无记录） |
| budget_exhausted 会话 | 12（含旧预算特殊集和 A0/A166 预算样本） |
| 最终 global/local 状态分布 | global Measured 531/Unmeasured 25；local Measured 513/Unmeasured 43；无工具失败/Unavailable 样本致 Unavailable 0（历史无失败 trace） |
| 旧离线 `investigation_state` 存在集合 | 281 会话（A0/A1 120 + 跨域 deep/fast160 + 1 special）；old/new measured 相等 281/281，failed 相等 281/281 |
| 旧存储 abstention primary reason vs 新 | 281/281 一致（0 改码），新增 cause_kind/cause_group 字段 |
| 最终 `tool_status` 存在/一致 | 555/556 存在（1 条旧 base200 trace 无该字段），**0 不匹配** |
| old state notes 总数 / 含矛盾表述 | 1115 条 notes；**394 条**（394 个会话，均 deep）旧 note 在局部未测时出现“已有一份局部证据”；新渲染按状态分支消除；old remaining claim mismatch 1 条旧 schema 样本（73258） |
| 历史模型输出 stale local claim（局部状态 Measured 但最终文本仍称未测） | **4 会话**：A0 `161_adm_85`、A1 `63067_edited`、A166 `eb_gen_073_dog_edited`、special duplicate 旧 `63067_edited`；另 focus A2 `9e37` 1 条；这些是历史模型原始输出，状态层不静默改判，仍待 §14.189 事实声明校验 |

### 5.3 Uncertain 原因分布（556 唯一会话；新审计字段）

- 总体 `verdict=Uncertain`：**46**；`local_manipulation=Uncertain`：**95**。
- 总体 primary_reason：`low_reliability` 16、`ambiguous_response` 12、`other` 10、`insufficient_coverage` 3、`unmeasured` 2、`conflicting_evidence` 1、`format_failure` 2。
- 总体 cause_kind：`model_active_abstention` 39、`incomplete_investigation` 5、`system_execution_failure` 2；cause_group：`insufficient_evidence_after_measurement` 16、`ambiguous_region_response` 12、`other_unknown` 10、`measurement_not_done` 5、`format_protocol_validation_failure` 2、`unresolved_multi_expert_conflict` 1。
- 局部 primary_reason：`low_reliability` 44、`ambiguous_response` 29、`other` 12、`insufficient_coverage` 7、`conflicting_evidence` 3；cause_kind：`model_active_abstention` 88、`incomplete_investigation` 7；cause_group：`insufficient_evidence_after_measurement` 44、`ambiguous_region_response` 29、`other_unknown` 12、`measurement_not_done` 7、`unresolved_multi_expert_conflict` 3。
- 分集合（overall/local Uncertain 数）：A0 6/18，A1 5/18，A166 16/41，cross-domain deep 7/16，cross-domain fast 4/0，fast 历史 2/0，预算特殊 3/0，重复特殊 4/2（特殊集有重叠，overall 以去重 556 为准）。完整分布见 `summary.json.uncertain_reasons_by_set`、`per_session.csv`。

### 5.4 重点案例

**63067 edited（GT edited）**
- A0 trace：final `Fake / Not tampered`；global/local 均 **Measured**：`probe(E-b7d4a53f99)`、`trufor(E-d1151586ed)`；PIM 未测（available review）；tool_status 与状态一致；旧 state note 2 条中 1 条矛盾；新注记明确 Measured/evidence_id/失败无/可复核 pim；无重复/失败事件；最终模型正确提到 trufor 已测；漏检属专家/模型证据采纳与定位问题，非状态层可修。
- A1 trace：final `Fake / Uncertain`；同一测量状态（probe+trufor Measured，pim 未测）；旧注记 1 条矛盾；模型最终 report 写“局部编辑未被测量”但 TruFor 已测（stale local claim=true），被 `_local_closing_gap`/现有报告校验漏过；新 tracker 快照、tool_status、状态注记均正确且一致；local Uncertain 归类 `ambiguous_response` / `model_active_abstention` / `ambiguous_region_response`。说明状态层修好事实源，但模型自然语言不实声明仍需客观 claim 校验（P-02/P-03/P-07）。
- A2 trace（历史分支只读）：同一状态测得 probe+trufor，final Fake/Not tampered；状态/tool_status 一致；旧分支注释已改进（无旧句式矛盾），仍未改变 GT 编辑漏检结论。

**9e373e39 历史“已测局部却称未测”**
- A0/A1 当前 full60 traces：global+local 均 Measured（`probe(E-13e18eaa70)`、`trufor(E-2a76a323b1)`，PIM 未测）；final Real/Not tampered；旧首条 state note 含“已有一份局部证据”矛盾 1 条；新注记明确 Measured 两维与证据 ID。
- **A2 stale trace**（`origin/codex/deep-state-visual-order` 中 `..._181359_9e373e39...json`，只读）：final `Real / Uncertain`；global+local **Measured**：`probe(E-13e18eaa70)`、`trufor(E-2a76a323b1)`、`pim(E-f39d0ddcf8)`；tool_status 与状态一致；旧分支最后一条 note 已含“当前已取得trufor、pim的局部测量”，但模型最终 reasoning 仍写“当前无任何局部编辑测量……尚未取得局部编辑测量”（stale local reasoning/text=true），local Uncertain 归类 `ambiguous_response` / `model_active_abstention` / `ambiguous_region_response`。**状态层修复**：单一 tracker 给出正确 Measured 状态、evidence_id、可用工具、预算权限；新状态注记/冻结快照/tool_status/离线审计一致；**未修复**：模型输出的自然语言事实校验/纠正采纳（本 case 的 stale claim 仍不在本轮改动范围，留给 §14.189）。
- 历史 supplement 9e37（2026-12-19）：global **Unmeasured**（probe 确实未调用），local **Measured**（trufor+pim），final Fake/Tampered；模型“整体真实性未测量/PROBE 未被调用”与状态一致，说明统一 tracker 能区分未测全局与已测局部，而非把任何“未测”都当错误。

> 离线状态修复只验证测量事实/状态源一致性，**不作为检测性能提升**；历史最终标签/证据采纳/GT 结果未变。

---

## 6. 测试覆盖与验证

新增 `tests/test_unified_investigation_state_14188.py`（23 tests）：
- Tracker 六状态/顺序：PROBE 先、PIM/TruFor 两种顺序、TruFor 失败/PIM 可用、TruFor 成功+PIM 失败、两局部全失败 Unavailable、重复跳过、请求未执行、预算受限 vs 工具不可用、replay 新事件、`derive_tool_views`。
- Controller 运行期：PROBE 先快照/注记、TruFor/PIM 两顺序、失败事件与注记、重复跳过、失败后重测解决、成功后其他专家失败保留、不可用工具请求、预算耗尽 termination/blocking_reason、extra final-only、LAST CHECK 退回补测状态更新、强制结案调用未执行、fast/deep 与并发会话隔离、最终 `_tool_status`/状态注记/独立 synthesis 输入/日志一致。
- Abstention：cause_kind/cause_group 映射与原有 reason 码复用、Unmeasured/失败/已测不足/冲突/格式失败分类。

测试结果：
- 定向：`tests/test_unified_investigation_state_14188.py` **23 passed**；既有相关套件（controller/controller_v3/dual/candidate/local_closing/deep_review/independent_synthesis/final_validation_budget/last_check_dedup/fast_real_guard/deep_local_hint/investigation_audit）通过。
- 全量：**2131 passed, 6 skipped, 2 warnings in 86.57s**（本轮前 2108 passed/6 skipped + 新增 23）。

---

## 7. 仍未解决的控制器问题与状态边界

**已解决/已落地（state-source 层）**：
- Runtime tracker 成为每会话唯一测量状态源；成功/失败/重复跳过/请求未执行/预算/正常/强制/extra final-only 均有事件与事件 seq；每轮及最终快照入 trace metadata；最终冻结状态供 tool_status/coverage/synthesis/audit 使用。
- `_state_note` 不再自算 failed/remaining，不再在 local 未测时声称“已有一份局部证据”；明确显示 Unmeasured/Measured/Unavailable、evidence_id、失败原因、可调用/可复核、剩余预算/动作权限。
- 离线 audit 与 runtime 共享 tracker transition；runtime snapshot 合并到 `investigation_state` 并带 `runtime_vs_offline_consistency`；历史 trace 未改。
- Abstention 增加 cause_kind/cause_group 审计归类，不新增重复 reason code、不改标签。

**部分解决**：
- P-05/P-16（统一 Investigation State）：测量状态/快照/提示/工具状态/合成/审计已统一；但 `measured_sources`/`failed_sources` 仍保留为兼容派生变量（token 完成前有临时映射），`EvidenceLedger`/Tokenizer/rectifier/candidate/space 仍读原始 evidence_chain 做值与候选校验（职责不同，未迁入 tracker）；`coverage.py` 仍保留无 `tool_state` 的旧回退。
- P-17/P-19/P-20/P-21：LAST CHECK/coverage/closing 已读同一 snapshot，但 ValidationPipeline/FeedbackPlanner/ToolOutcome 全枚举/完整 FinalizationSnapshot/report 自主权 contract 未做；`_state_note` 以外的提示词体系未重构；未迁 §14.146–§14.155。
- P-02/P-03（模型输出 stale 事实声明校验）：状态源与注记正确，但 controller 尚未新增常开的自然语言事实声明校验/纠正流程；历史 63067_A1、A2 9e37 与另外 3 个主集合 stale case 仍保留原输出；`_local_closing_gap` 仍为旧窄 regex + LAST CHECK gate。
- P-07（报告静默改写/前缀）：未改；`_normalize_measured_tool_status` 和 tool_status 前缀仍在，raw reasoning 仍未检查；本轮只保证最终状态一致，未改模型输出文本。

**仍待后续（不重复造编号，沿用既有）**：
- P-04 纠正失败回滚保护；P-06 反馈/校验合并与预算边界；P-08/P-10/P-18 提示词冲突/重复/PromptBuilder；P-09/P-13/P-15 空间/审计依赖/正则；P-12 legacy halting；P-22–P-25 模型证据采纳、PIM 融合、XY/YX、SFT/服务性能。
- 快判完整真实运行回归（AV-8）仍未开展；本轮无 GPU/真实模型评测，不将离线回放或工程状态修复等同检测提升。
- 下一步建议 §14.189：在统一 runtime snapshot 之上实现常开客观事实校验（tool_status/evidence ID/source/候选归属/声明与状态一致性）、纠正采纳保护与统一 closing/feedback flow；随后再考虑真实模型对照、提示词整理与 SFT。

**分支/提交注意**：当前分支由 `git checkout -b ... origin/main` 创建，git 默认 upstream 指向 `origin/main`；推送时使用显式 `git push -u origin codex/unified-investigation-state`，不推送/不合并 main。
