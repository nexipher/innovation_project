# §14.145 独立调查状态实验（原 60 图 + §14.143 33 图离线回放 + 3 图真实 smoke）

## 范围与边界
- 分支 `codex/deep-investigation-state`，从最新 `origin/main`（`5b32d5cd`，§14.141 正式深判 Base）新建；不继承 §14.144 的运行时代码与提示词修改。
- 实施路线图第 2 项：独立维护/记录/审计 `global_investigation`（`whole_image_origin`）与 `local_investigation`（`local_manipulation`），并新增独立 `abstention_reasons`（不改变最终 `verdict` / `local_manipulation` 标签集合）。
- 不修改快判、深判裁决策略、专家阈值、LAST CHECK、独立 synthesis、模型可见提示词、动作标签及 verdict 提交时机；不做 SFT、200 图复测、千图或合并 main。
- 提示词核验：深判 44,569 chars / sha16 `8270f418371e3fea`；快判 27,754 / `7d4bfa117fab7a84`；独立 synthesis 1,865 / `aad42ae1eeb5f3dd`（均未改）。

## 核心实现
- `state_machine/investigation_state.py`：`InvestigationTracker`，按能力登记表分维度；状态 `Unmeasured / Measured / Unavailable`；转换规则：有效测量→Measured（后续失败/低可靠/冲突不覆盖），一位局部失败另一位可用→仍 Unmeasured/可补测，全部适用工具失败或无适用工具→Unavailable，预算耗尽独立记录不改状态，`can_retest = 剩余适用工具且未预算耗尽`；每维度记录 measured/evidence_id/failed/available/last_change/history/evidence_quality 等；提供 `snapshot/dimension_snapshot/status/can_retest/prompt_state_lines/reconcile/audit_trail/replay/extract_investigation_record_fields`。
- `state_machine/abstention_reasons.py`：10 类原因码（`unmeasured/measurement_failure/tool_unavailable/low_reliability/conflicting_evidence/ambiguous_response/insufficient_coverage/budget_exhausted/format_failure/other`）；overall/local 分开；`abstention_kind` 区分 `model_active_abstention` / `system_execution_failure` / `none`；客观原因来自控制器状态/执行/预算/终止记录，语义原因仅从模型最终 reasoning/report 句级审计并保存片段，无法确定记 `other`。
- `state_machine/controller.py`：复用既有 evidence token/`measured_sources`/`failed_sources` 更新 tracker，最终快照写入 trace `metadata`（`investigation_state/global_investigation/local_investigation/abstention_reasons`）与 `run()` 返回，不写入 `final_verdict`；
- `scripts/run_independent_synthesis_14141.py`、`scripts/run_agent200_14142.py`：将同字段复制到评测记录顶层（`global_investigation`、`local_investigation`、`investigation_state`、`abstention_reasons`、`abstention_reason_overall/local`、`abstention_kind_overall/local`）。
- `tests/test_investigation_state_14145.py`：14 项回归测试（状态 1–8、接口、提示词 hash、控制器成功/失败路径）；全量 `pytest -q` 1947 passed, 6 skipped, 2 warnings（96.53s）。

## 离线回放统计（不调用模型/专家；提示词未改）
- 数据：§14.141 原 60 图（60/60）与 §14.143 33 张 G 轨迹（33/33）；状态与真实 evidence/executed_order 一致 **60/60、33/33**。
- 首次 verdict：§14.141 `global Measured 55 / Unmeasured 5`，`local Unmeasured 55 / Measured 5`，55/60 首裁前未测局部；首裁总体确定但 global 未测 **4**（4 张 columbia edited 首调 trufor 直接 Fake），局部确定但 local 未测 **17**（16 Not +1 Tampered）。§14.143 33/33 为 `Measured|Unmeasured`（仅 probe 后首裁），总体提前确定 0，局部提前确定 **1**（`columbia__canonxt_kodakdcs330_sub_01__edited` 错误 Not tampered）。
- 结案：§14.141 global Measured 55/Unmeasured 5（5 张全程未调 probe），local Measured 60；结案总体确定但 global 未测 **4**（4 张 columbia edited），局部 0。§14.143 global/local 33/33 Measured；结案未测确定 0。
- 主动补测 vs LAST CHECK 后补测：§14.141 实际调用 123 = 首调 60 + LAST CHECK 后 60（56 样本）+ 首裁后自主 3（3 样本）；自主比例 **0.0476**，LAST CHECK 占比 **0.9524**。§14.143 78 = 首调 33 + LAST CHECK 后 44（33 样本）+ 首裁后自主 1；自主比例 **0.0222**，LAST CHECK 占比 **0.9778**。
- 最终弃权原因（均模型主动、系统失败 0）：§14.141 总体 4（low 1 / ambiguous 1 / unmeasured 1 / other 1），局部 10（low 5 / ambiguous 3 / coverage 1 / other 1）；§14.143 总体 8（ambiguous 4 / low 3 / other 1），局部 33（low 19 / ambiguous 8 / coverage 4 / other 2）。语义线索为可审计启发式，片段保留在 `per_sample_*.json`。
- 局部证据前后：§14.141 55/60 首裁在局部测量前；首裁→局部测量后首裁局部 Uncertain→Not tampered 20、Uncertain→Tampered 9、Uncertain→Uncertain 9、Not→Not 15、Not→Tampered 1、Tampered→Tampered 1；局部测量后首裁→终裁 0 变化。§14.143 33/33 首裁在局部测量前，局部证据后仅 #33 Not→Uncertain；终裁 33/33 局部 Uncertain、总体不变。

## 真实运行 smoke3（3 张代表样本）
- 样本：`autosplice__44747__edited`、`genimage__SD15__836_sdv5_00039__q95`、`mnw__Real__DIV2K_valid_HR__0879__q95`；原正式 deep 配置 + baseline60 缓存；2026-12-18 12:42–12:48 CST。
- 结果：3/3 完成、0 failures、0 protocol/validation/evidence_check 失败；提示词 44569/`8270f418371e3fea`；trace metadata 与 records 顶层字段全部存在；`state_consistency` 3/3 一致；**3/3 最终标签、调用顺序、模型轮次与 §14.141 基线完全相同**；synthesis 3/3 completed、冻结字段/证据链保持。
- 示例状态：样本1 `global Measured(probe, available=[]); local Measured(trufor, available=[pim], can_retest=true)`；样本2 `global Measured(probe); local Measured(trufor+pim, available=[], can_retest=false)`；样本3 `global Measured(probe); local Measured(trufor, available=[pim], can_retest=true)`。
- 注：smoke 运行时 §14.145 修改尚未提交，`run_meta` 的 `git_commit` 记基础 `5b32d5cd`。

## 文件入口
- `analysis/report.md`：完整设计与回放报告（含状态设计、首次/结案状态、未测确定标签、补测比例、弃权原因分布、局部证据前后变化、状态示例、§14.146 建议）。
- `analysis/summary.json`：机器可读汇总；`analysis/per_sample_14141.csv/json`、`analysis/per_sample_14143.csv/json`：逐样本回放记录（含首裁/终裁状态与标签）。
- `reference_14143_selection.json`：§14.143 诊断 33 样本选择与来源（诊断分支 commit `5108e474`）。
- `smoke3/`：3 张真实运行 samples/records/traces/run_meta/prompt/smoke_summary.json。
- 脚本：`scripts/analyze_investigation_state_14145.py`；模块：`state_machine/investigation_state.py`、`state_machine/abstention_reasons.py`；测试：`tests/test_investigation_state_14145.py`。
- 复现离线回放：`python scripts/analyze_investigation_state_14145.py`。

## 状态
本轮完成独立调查状态设计/实现/测试、§14.141 原 60 图与 §14.143 33 图离线回放、3 图真实 smoke 验证后停止；不实施 §14.146 调查与裁决分离、SFT、200 图复测或千图，不合并 main；等待审核。
