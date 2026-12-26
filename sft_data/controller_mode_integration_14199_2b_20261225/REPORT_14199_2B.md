# REPORT_14199_2B — A1 快判集成、B0 深判保持与语言校验补修

- 日期：2026-12-25
- 分支：`codex/controller-objective-validation-fix`（基于 `e65f07a6`，独立 worktree `/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a`）
- 参考（只读）：`codex/trufor-evidence-adoption` @ `91e30ea1`（§14.197/§14.198）；deep B0 正式参照：`baseline-14.196` / `e2ee3d4f`
- 范围：保留 §14.199.2a 全部工程修复；快判采用 §14.197/§14.198 实际 A1 策略；深判保持 §14.196 B0；补修语言校验边界；离线重建 140 图/560 会话模型输入并验证隔离。**未重新运行 MLLM/专家/GPU，未开展 §14.199.2c，未合并 main。**

## 1. 语言校验补修

修改 `state_machine/validation_pipeline.py::_tool_claim_finding`：
- 条件/假设词改为集中 `_CONDITIONAL_WORDS`：排除“当前/当时/当中/当然/适当/相当/应当”等词汇中的“当”，补入“即使/即便/纵然/哪怕/就算/尽管/万一”及合法“当”条件子句；后缀支持“时/的时候/之时/的话/则/就/即”。
- 每条未调用专家阴性结果声明按 `alias_after.finditer` **逐 occurrence** 检查；前一分句条件不再掩盖后一独立事实错误。
- 缺证据因果表达统一为 `_is_causal_lack_of_evidence`：要求命中句为“未返回/提供/给出…证据/结果”、同句存在因果连接词（因为/由于/因/故/因此/所以/因而/从而/由此/鉴于/原因是/是因为），且同句存在同工具的未调用/未测量状态；不会豁免“PIM 未发现异常”等阴性结果声明。
- 结果：
  - 拒绝：`当前 PIM 未发现异常。`、`当前PIM未在该区域复现异常。`、`若 PIM 未发现异常，也不能否定 TruFor，但 PIM 未发现异常。`
  - 允许：`即使 PIM 未发现异常，也不能否定 TruFor。`、`PIM 尚未调用，故 PIM 没有提供任何证据。`
  - 正反例测试覆盖 PIM/TruFor/PROBE 参数化、多专家同句独立错误、因果/条件/规则复述及旧允许/拒绝句；`tests/test_controller_objective_fix_14199_2a.py` 40 passed。
- 560 条历史会话离线 verdict-layer 回放：**pass→pass 521、fail→pass 11、fail→fail 6、pass→fail 22**，与 §14.199.2a V2 完全一致，无新增误拒；`language_boundary_checks.json` 全 pass。

## 2. A1 快判 / B0 深判迁移清单与实现

完整表见 `migration_inventory.csv` / `migration_inventory.md`。摘要：

### 2.1 实际迁移的 A1 快判专属策略
- `mllm/evidence_semantics.py`：新增 §14.197 共享语义常量（TruFor 三指标职责/五档方向、局部证据采纳 6 项、PIM 自主复核、条件式动作/结案措辞）；按原文引入以匹配 A1 系统提示与 token 文案。
- `mllm/message_builder.py`：fast `FAST_GUIDANCE`、`FAST_RULE`、`FAST_LOCAL_EVIDENCE_GUIDANCE/RULE`、`PROMPT_TAIL_RULES_FAST` 全部迁移 A1；fast 分支追加共享证据语义。`mllm/legacy_fast_policy.py::restore_fast_prompt` 更新为 §14.197 版本（保留 PROBE 措辞/FAST_RULE7，不再覆盖已替换的 fast 块）。
- `state_machine/evidence_tokenizer.py`：fast 路径新增 `trufor_score_band_meaning`、图级五档方向 reading、PIM 无图级分数/无可靠性图说明、TruFor 三指标 reading、候选/可靠性/面积说明、artifact_meaning 及显式键顺序（图级概况→候选/空间→视觉附件→followup）。
- `state_machine/controller.py`：fast `_state_line` 改为“已测量（数值、方向与分档见上方证据 token）”；`_fast_local_evidence_note` 改为 A1 短注记（分档 + 条件式动作 + 共享语义）；fast candidate followup 文案使用 §14.197 `CANDIDATE_EVIDENCE_POLICY_CN_FAST`。
- `state_machine/candidate_policy.py`：保留 deep 原常量；新增 `CANDIDATE_EVIDENCE_POLICY_EN_FAST`/`CN_FAST` 供 fast 使用。

### 2.2 如何保证 B0 深判不受影响
- `mllm/message_builder.py`：deep 的 `JOINT_GUIDANCE`、`DEEP_PIM_GUIDANCE/RULE`、`DEEP_LOCAL_EXPLANATION_GUIDANCE/RULE`、`DEEP_CANDIDATE_DECISION_GUIDANCE/RULE`、`PROMPT_TAIL_RULES`、`INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT` 全部保留 §14.196 baseline 原文；共享证据语义**仅 fast 追加**，deep 不获得 A1/ B1 语义。
- `state_machine/evidence_tokenizer.py`：`model_visible` 的 new reading/band meaning/PIM 文案/candidate note/artifact_meaning/键顺序全部仅 `request_mode=="fast"` 生效；deep 返回逐字段、逐键序 baseline B0。
- `state_machine/controller.py`：`_deep_local_evidence_note`、`_local_closing_retest_note`、deep LAST CHECK strong-candidate 反馈、deep state note 分支及 synthesis 调用均保持原 B0 逻辑；deep `_state_line` 保留原数值行；未移植 §14.197 的 B1 deep 简化/改写。
- `state_machine/candidate_policy.py`：deep 仍使用原 `CANDIDATE_EVIDENCE_POLICY_EN/CN`；只有 fast followup 使用 `_FAST` 常量。
- 共享保留：专家池与能力注册、专家阈值/模型权重、实际证据计算、候选生成、空间关系、InvestigationTracker、§14.199.2a 客观校验、失败状态记录、FIRST LOOK/LAST CHECK/生成预算默认配置；未改 `mllm/initial_context.py` 初始任务。

## 3. 离线模型输入一致性对照（140 图 / 560 会话）

脚本：`analysis_scripts/verify_mode_integration_14199_2b.py`；逐会话结果 `per_session_message_comparison.csv`；汇总 `mode_integration_summary.json`、`mode_isolation_checks.json`。

### 3.1 目标历史版本精确匹配
| 集成模式 | 对照历史 | 会话 | system prompt | initial user | 证据 token（含候选/空间字段） | 状态提示 | 局部返回提示 | 综合输入 | 结果 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| fast (A1) | §14.198 A1 | 140/140 | 140/140（`bbe0e3e86fce3431`, 33167 chars） | 140/140 | 241/241 token 全字段+键序一致 | 241/241 | 101/101 | 无（fast 不 synthesis） | **精确一致** |
| deep (B0) | §14.198 B0 | 140/140 | 140/140（`8270f418371e3fea`, 44569 chars） | 140/140 | 282/282 token 全字段+键序一致 | 282/282 | 146/146 | system 140/140 + context 140/140（`aad42ae1eeb5f3dd`） | **精确一致** |

- candidate_regions、spatial_evidence、per_source、artifact_meaning 等均包含在 token 全字段比较中，目标组 0 字段差异。
- 历史 A1 fast 系统提示 hash 与 §14.197 `prompt_after/fast_system_prompt.txt` 相同；B0 deep 与 §14.196 baseline `prompt_before/deep_system_prompt.txt` 相同；B0 synthesis system prompt 与 baseline 相同。
- 结案反馈：历史 A1/B0 反馈消息按类别盘点（`feedback_inventory.json`）：A1 initial 140 / evidence 241 / state 241 / fast_real_review 97 / followup 100 / fast_local_hint 101 / merged_last_check 3 / objective_validation 10 / final_only_format 10；B0 state 282 / deep_hint 146 / followup 137 / last_check 128 / merged_last_check 66 / label_or_certainty 3 / objective_validation 1 / final_only_format 1。A1/B0 的 LAST CHECK/输出格式/结案反馈代码路径未因 §14.197 迁移改变（B1 专用改写明确未移植）。因保留 §14.199.2a 公共校验修复，目标组候选级校验问题码发生预期变化：A1 16 candidates/10 sessions、B0 21 candidates/14 sessions（全四臂 107 candidates，见 `validation_feedback_expected_diff.csv`）；这些是工程修复的预期差异，不是模式迁移回归。

### 3.2 旧 fast A0 / 新 deep B1 作为预期差异对照
| 集成模式 | 非目标历史 | 预期差异 |
|---|---|---|
| fast | A0 §14.196 旧 fast | system hash 7d4b…→bbe0…；token 131 reading/candidate note 差异、98 score/artifact_meaning 差异；270/270 state note 与 130/130 fast hint 按 A1 新文案变化；initial 140/140 相同 |
| deep | B1 §14.197 新 deep | system hash 9f36…→8270…（恢复到 B0）；token 150 reading/candidate note、138 artifact_meaning 差异；285/285 state note 与 150/150 deep hint 按 B0 原文；Synthesis system 0/132 匹配 B0（按设计不使用 B1 新 synthesis prompt），context 132/132 相同；initial 140/140 相同 |

### 3.3 同一进程交替 fast/deep 无污染
`mode_isolation_checks.json`：280 个历史 token 在同一进程内按 fast→deep→fast→deep 交替生成，token 输出迭代稳定 280/280、输入 token 被修改数 0、fast/deep 输出差异 280/280；280 次交替构建 system prompt 稳定 280/280；fast/deep `_state_line` 交替稳定；目标断言 A1/B0 精确匹配均 true。单元测试 `tests/test_mode_integration_14199_2b.py` 6 passed 覆盖 prompt hash、TruFor/PIM token 语义隔离、键序、state line、candidate policy 常量与交替纯度。

## 4. 公共 §14.199.2a 校验保留与回放

- 当前集成分支运行同一 §14.199.2a verdict-layer 回放引擎（输出 `replay560_*`、`failure17_before_after.*`、`certainty_review.csv`、`fast_status_audit.csv`）：**521 pass→pass / 11 fail→pass / 6 fail→fail / 22 pass→fail**；一致性检查 total/arm/category/subset 全 true；A0 137/3、A1 138/2、B0 135/5、B1 122/18。
- 17 失败 last candidate pass 11、仍拒 6（F17-01/02/03/04/07/15）；原 28 条新增拒绝复核分类保持不变（6 certainty + 15 真实事实错误 + 1 语义歧义；6 条条件规则复述已在 V2 放行）。
- 确认 §14.199.2a 的 same-region/primary_evidence/certainty/失败状态/语言校验修复均未被模式集成覆盖。

## 5. 仍存在的协议冲突与遗留问题

1. **无真实模型重跑**：所有一致性为离线重建/verdict-layer 结果，不代表模型实际改判或正式成绩；A1 历史系统失败 6 条中 V2 离线恢复 4 条，仍需 §14.199.3 真实回归确认模型按新提示输出；B0 5 条历史 accepted 现被公共校验拒绝（3 certainty + 2 真实未调用 PIM），也需真实重跑验证模型是否纠正。
2. **A1/B0 提示词差异的残留冲突**：本任务按验收保留 A1 fast 原文与 B0 deep 原文（B0 旧提示中的 strong-candidate/可靠性/同区长段与重复说明仍存在）；`mllm/evidence_semantics.py` 常量文本仍写“shared by fast and deep”，但按本任务仅 fast 注入以免污染 B0，属于 §14.199.2c 提示词/文档整理项（不能改文本否则 A1 prompt hash 不再与 §14.197 A1 一致）。
3. **输出协议/格式遗留**：历史 A1/A0 仍存在大量格式重试与 final-only 反馈（A1 历史盘点 final_only_format 10、objective_validation 10；A0 8/8 等），提示词/parser 协议冲突整理留 §14.199.2c；本轮未改 parser/提示整体/预算/FIRST LOOK/LAST CHECK 默认配置。
4. **未决人工/边界**：F17-04（c2=0.898512 不满足严格 >0.9，边界判定）、B1 `autosplice__51724__edited`（语义歧义，保留拒绝）、1 条放行案例 report 省略“根据规则”措辞等仍按 §14.199.2a 标记；真实回归前不强行改写。
5. **模式选择集中度**：差异已集中在 message_builder/evidence_tokenizer/controller/candidate_policy 少量分支，未复制控制器；仍有跨模块模式选择点，后续可评估单一 mode profile 封装与 legacy 清理（不阻塞本轮）。
6. **B1 未采用**：B1 deep 及其 synthesis/candidate_policy 语义未迁入；历史 B1 对照差异属于预期，不是缺陷。

## 6. 结论与后续

- **可以进入 §14.199.2c（输出协议与提示词整理）**：A1 fast 与 §14.198 A1 的 system prompt、initial task、证据 token/候选/空间字段、状态提示、局部返回提示逐项 140/140 精确一致；B0 deep 与 §14.196 B0 同类 140/140 精确一致（含 140/140 synthesis system/context），且同进程交替无污染；§14.199.2a 公共校验与语言补修生效，560 回放无新增误拒。
- §14.199.2c 应优先整理尚未统一/冲突的输出协议与提示词文本（尤其保留 B0 语义前提下的提示冲突清理、fast/deep shared wording/文档一致性、format 重试协议），并继续保持模式隔离测试；之后进入 §14.199.3 真实模型回归/冻结与必要的完整 140 验证；**本轮不合并 main、不开始 §14.199.2c、不重跑模型**。

## 7. 验证与产物

- 专项/相关测试：`tests/test_controller_objective_fix_14199_2a.py` 40 passed；`tests/test_mode_integration_14199_2b.py` 6 passed；目标集合 **149 passed**。
- 全量 CPU-only `pytest -q`：**2278 passed, 6 skipped, 2 warnings in 66.43s**（完整日志 `regression_tests/full_pytest.log`，摘要 `full_pytest_summary.txt`）。
- 产物目录：`sft_data/controller_mode_integration_14199_2b_20261225/`（本报告、migration_inventory.csv/md、mode_integration_summary.json、per_session_message_comparison.csv、mode_isolation_checks.json、language_boundary_checks.json、feedback_inventory.json、validation_feedback_expected_diff.csv、replay560_*、failure17_before_after.*、certainty_review.csv、fast_status_audit.csv、regression_tests/、analysis_scripts/）。
