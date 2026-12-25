# REPORT_14199_2A — 控制器客观事实校验、引用、测量状态、裁决接受与失败状态修复

- 日期：2026-12-25
- 基线：`origin/main` / `baseline-14.196` = `e2ee3d4f8107c8e69ef24d762b543c0e2eb428bd`
- 新分支：`codex/controller-objective-validation-fix`（独立 worktree `/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a`，运行时起点为正式 main，未继承 §14.197/§14.199.1 运行时改动）
- 审计依据（只读复用）：`codex/trufor-evidence-adoption` @ `91e30ea1`，审计目录 `sft_data/controller_final_audit_14199_1_20261225/`，§14.198 目录 `sft_data/trufor_full_regression_14198_20261224/`
- 范围：仅客观校验/引用/测量状态/certainty/失败状态传播与对应测试/离线回放/工作台/文档；**未集成 §14.197 快判，未改提示词整体，未改专家/策略/阈值/图像/预算/评测 GT/分母，未运行 MLLM/专家/GPU，未合并 main，未 PR。**

## 1. 修改文件与函数

| 文件 | 修改要点 |
|---|---|
| `utils/evidence_ledger.py` | 新增描述性不等式校验 `_descriptive_comparison_findings`；收紧/扩展阈值作用域（TruFor 图级分档 0.2/0.4/0.6/0.8、弱信号阈值、复合强候选 `0.75+0.60`、PIM 0.90）；区分实测声明 vs 规则阈值；多候选/字段作用域按字段名限定，排除 spatial/prior 候选；符号不等式保留 `fabricated_value` 兼容码，中文范围用 `comparison_inequality_mismatch`；精简 unsupported_rule_threshold 反馈，不再倾倒无关阈值清单；规则阈值列表引用识别 |
| `state_machine/validation_pipeline.py` | 新增 `normalize_primary_evidence_reference` 并扩展 `validate_primary_evidence`（接受 `source(E-id)`，校验 evidence/source/measured/failed，保留原始值并记录 audit，不自动改专家名）；`validate_measurement_state`：区分价值判断与工具耗尽，增加 `fabricated_budget_or_tool_limitation` 与 `unmeasured_tool_claimed_negative_result`；新增 `_local_missing_is_evidence_judgment` 区分“局部未检测/未发现”与“局部未测量”；`validate_label_consistency` 增加 deep `certainty_invalid` objective defect；`evaluate_objective_facts` 输出 `primary_evidence_audit` |
| `state_machine/controller.py` | `same_region`：排除“同区可靠性”字段术语和“同区反证”，限定否定窗口不跨句，修复 51724 误判且保留真正共同支持拒绝；certainty 非法时保留模型原始 certainty 不静默改 null；v3 final_verdict 为 fast/deep 统一构造 validation payload/`verdict_validation_failed`/`turn_accounting`，并在 fallback/forced/emergency 路径安全传播 |
| `utils/eval_metrics.py` | fast 无局部正式字段时 `project_prediction` 返回 `raw_local/valid_local=None`、`local_applicable=False`（N/A），不再记成局部 SYSTEM_FAILURE |
| `tests/test_controller_objective_fix_14199_2a.py` | 新增 31 个正反例测试（数值/阈值/不等式/多候选/单专家、价值判断/预算/未调用阴性、local未检测、primary组合/冲突/未知、same-region、certainty、fast失败状态/abstention、fast local N/A） |
| `tests/test_controller_v3.py` | 更新 2 个依赖旧错误行为的 certainty 断言：原断言要求非法 certainty 静默归一为 null；新预期保留模型原始值、`certainty_check=failed`、`verdict_accepted=False`（原因：§14.199.2a P0-5 禁止静默改写并接受） |

## 2. P0/P1 解决状态

| 项 | 状态 | 说明 |
|---|---|---|
| P0-1 数值/阈值/指标归属 | 已修（代码+单测+离线回放；未真实运行模型） | F17-05/06/08/14 等误拒消除；F17-03 真实错归属仍拒；F17-04/07 仍拒绝（真实不准确不等式/规则误用）；见 failure17_before_after |
| P0-1补充 工具可用性/价值判断 | 已修 | F17-06 消除；同时新增 false budget/tool limitation 检测 |
| P0-2 同区引用误判 | 已修 | F17-10 51724 不再误判；正例真正共同支持仍拒绝；B0 026 bird counter-evidence 误 negation 已修复 |
| P0-3 primary_evidence | 已修 | 组合写法规范化+审计；F17-12/16/17 last candidate pass；F17-13 仍因未调用PIM负向失败（真实事实错误，不因修字段放行） |
| P0-4 未测量专家虚假负向声明 | 已修 | 560回放新增 22 例历史 accepted 漏检识别（B0 2/B1 20）；与 certainty 共 28 pass→fail；复核均非新误拒 |
| P0-5 certainty | 已修 | 6 例历史 accepted certainty 异常全部被新校验识别为 `certainty_invalid`；raw 值保留不静默归一；单测覆盖 |
| P0-6 快判失败状态/弃权归因 | 已修 | fast/deep 统一 validation payload/失败标志/turn_accounting；9 例历史 fast 失败投影为 system_execution_failure；fast local N/A 280/280；单测验证 fast controller 失败传播 |
| P1-2 local 未检测语义边界 | 已修 | F17-11“局部编辑未检测”不再误判未测量；F17-15 dafe“局部编辑尚未测量”继续拒绝 |
| P1-1/1-3/1-4 等 | 未做（按任务留 §14.199.2b/c） | 格式重试/提示整体整理/A1fast+B0deep profile 迁移不在本轮 |

## 3. 17次历史失败逐条修复前后对照

见 `failure17_before_after.csv/json`、`failure17_cases/`。摘要：

| F17 | arm | 关键 before → after（last candidate） | 结论 |
|---|---|---|---|
|01|A0|fabricated_value+unsupported_rule_threshold → unsupported_rule_threshold|仍拒（0.7 非法规则阈值；raw Uncertain≠Real，真实错误）|
|02|A0|local_measured_claimed_unmeasured → 同|仍拒（纠正后仍写局部尚未测量；raw Real≠Fake）|
|03|A0|misattributed_value → 同|仍拒（TruFor/PIM .702 真实错归属）|
|04|A1|unsupported_rule_threshold → fabricated_value|仍拒（`响应>0.9` 实际 c2 .8985 不成立；条件性恢复不成立，需人工）|
|05|A1|misattributed_field → 无|误拒消除（0.4 TruFor 分档阈值不再归 area_percent）|
|06|A1|available_tools_claimed_exhausted → 无|误拒消除（价值判断不再读为工具耗尽）|
|07|A1|unsupported_rule_threshold ×3 → fabricated_value+unsupported_rule_threshold|仍拒（面积<0.002等不成立/规则误用；raw Real≠Fake）|
|08|A1|unsupported_rule_threshold → 无|误拒消除（描述性不等式 c1..c3 满足）|
|09|A1|misattributed_value → 同|仍拒（PIM .587 误归 TruFor；raw Uncertain≠Fake）|
|10|B1|region_citation → 无|同区误判消除（raw Fake/Tampered 本身错，不宣称更正）|
|11|B1|local_measured_claimed_unmeasured → 无|误读消除；raw 局部 Uncertain 本身错，仍需模型判断|
|12|B1|primary_evidence_unknown → 无|组合引用已合法解析；raw 双正确可离线恢复（需真实验证）|
|13|B1|primary_evidence_unknown → unmeasured_tool_claimed_negative_result|仍拒（未调用PIM却写未在原请求区域复现异常，真实漏检识别）|
|14|B1|fabricated_value → 无|合法0.60阈值误拒消除（raw Uncertain 仍非正确，不是误拒恢复准确率）|
|15|B1|local_measured_claimed_unmeasured → 同|仍拒（TruFor已测却写局部尚未测量，持续重复，真实模型错误）|
|16|B1|primary_evidence_unknown → 无|组合引用消除；raw Real≠Fake 仍错，需模型判断|
|17|B1|primary_evidence_unknown → 无|组合引用消除；last correction 未再含未测PIM负向；raw Real≠Fake 仍错|

## 4. 560条历史会话离线回放（verdict层）

见 `replay560_manifest.csv`、`replay560_per_session.csv`、`replay560_per_verdict.jsonl`、`replay560_summary.json`、`changed_validation_cases.csv`。

- **pass→pass 515、fail→pass 9、fail→fail 8、pass→fail 28、无法完整复现 0**（560/560 trace 支持 verdict层回放；完整controller/policy重放不在本轮，因不重新调用模型）。
- 按 arm：A0 pass→pass 137/fail→fail 3；A1 134/3/3；B0 135/pass→fail 5；B1 109/pass→fail 23/fail→pass 6/fail→fail 2。
- **fail→pass 9** = A1 3（F17-05/06/08）+ B1 6（F17-10/11/12/14/16/17 last candidate）；A0 0/B0 0。
- **pass→fail 28**：6 certainty旧漏洞（B0 3/B1 3）+ 22 未调用工具负向声明漏检（B0 2/B1 20）；已逐条复核（`new_rejections_review.md`），均为历史验证缺口，不是新误拒；均需模型按真实状态重述/后续真实回归，不得当作正式成绩。
- 基线复现：从§14.198冻结 traces 读取原正式结果，17例系统失败 A0 3/A1 6/B1 8 复现一致（`baseline_reproduction.json`）。

## 5. certainty / fast状态 / 非目标不变

- `certainty_review.csv`：6 例原 accepted certainty failed 全部识别为 `certainty_invalid`（pass→fail）；新校验不再允许 failed 被 accepted；原始 certainty 保留，不静默改 null。
- `fast_status_audit.csv`：9 例原 fast 系统失败（A0 3/A1 6）原 abstention_kind 为 model_active 3/none 6；用修复字段投影后全部 `system_execution_failure=True`、accepted=False。`fast_local_na_summary.json`：280/280 fast 会话投影 local N/A null。
- 非目标未变：git diff 仅 5 个文件（controller/validation_pipeline/evidence_ledger/eval_metrics + 旧测试预期说明）；prompt/system/initial/tool池/专家/阈值/候选排序/图像/预算/synthesis/评测分母/GT 均未改；无模型/专家/GPU 运行。

## 6. 测试与剩余边界

- 新增专项 31 passed；历史相关 240 passed；全量 `2255 passed, 6 skipped`（CPU-only，日志 `regression_tests/full_pytest.log`；测试目录通过本地 symlink 复用受保护的 test fixtures，未入 Git，不改数据/权重）。
- 剩余边界：offline verdict-layer 回放使用裁决轮可见证据重建，不是完整 controller 重放；F17-04/07/11/13/15 仍需人工/模型重跑；22 例新漏检需模型纠正或真实回归；P1-1 格式重试、提示整体整理、A1fast+B0deep profile 迁移、LAST CHECK 全量整理、legacy 清理留 §14.199.2b/2c/后续；本阶段未宣称真实模型验证通过。

## 7. 审核工作台

- 路径 `sft_data/controller_objective_fix_14199_2a_20261225/review/index.html`
- 45 卡片 = 17 F17（8 仍拒+9 误拒消除）+ 28 pass→fail（6 certainty+22 未调用工具负向）；筛选 arm/修复类型/实验组/误拒/人工/raw正确/需重跑/搜索；Node验证 `checks_match=true`；assets 260 文件本地/ ZIP，未入 Git。
- 独立 ZIP `review_14199_2a.zip` + `.sha256`（assets 与 ZIP 本体由 `.gitignore` 排除，只提交 sha）。


---
归档勘误（2026-12-25 补修）：上一版报告正文曾误写 pass→pass 514，与同版 CSV/summary 实际 515 不一致；此处已更正为 515，回放 CSV/summary 未改动。
