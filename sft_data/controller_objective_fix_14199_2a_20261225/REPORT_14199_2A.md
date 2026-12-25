# REPORT_14199_2A — 控制器客观事实校验、引用、测量状态、裁决接受与失败状态修复（V2 补修）

- 日期：2026-12-25（补修基于 `c896c724`）
- 基线：`origin/main` / `baseline-14.196` = `e2ee3d4f8107c8e69ef24d762b543c0e2eb428bd`
- 分支：`codex/controller-objective-validation-fix`（独立 worktree `/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a`，从正式 main 起点，未继承 §14.197/§14.199.1 运行时改动）
- 审计依据（只读复用）：`codex/trufor-evidence-adoption` @ `91e30ea1`，审计目录 `sft_data/controller_final_audit_14199_1_20261225/`，§14.198 目录 `sft_data/trufor_full_regression_14198_20261224/`
- **边界**：本轮仅补修客观校验与统计；**未改鉴伪策略、专家阈值、提示词整体，未集成 §14.197 快判，未运行 MLLM/专家/GPU，未运行 260/2000，未 SFT，未合并 main，未开展 §14.199.2b**。

## 1. 本轮补修内容（相对 `c896c724`）

| 问题 | 修复 | 验证 |
|---|---|---|
| 未调用专家阴性结果校验 | `validation_pipeline._tool_claim_finding` 按分句边界、条件关系（如果/若/…时）、缺证据原因（未返回证据因为未调用）及显式规则复述（先写尚未测量/未被调用 + 根据规则/系统提示 + 后缀不能否定 TruFor）豁免；前句真实状态/不能确认不豁免后句独立虚假声明 | 指定 5 允许/4 拒绝句全过；TruFor/PROBE 同类参数化；原 22 条逐条复核：15 真实事实错误仍拒、6 条件规则复述放行、1 语义歧义保留人工、0 缺证据说明 |
| F17-09 跨专家指代 | `evidence_ledger._numbers_in` 继承/回指解析：结合候选 ID、主语、比较对象、实际投递字段，优先解析为 PIM c4；显式错误仍拒；等值真歧义只记 `ambiguous_attribution` candidate audit | F17-09 V2 pass；显式“TruFor c1 响应为 0.587”仍 `misattributed_value`；歧义测试通过 |
| F17-07 字段归属与反馈 | `_number_field_role` 将“面积分数”映射为 `area_fraction`（不再当 score）；可靠性 `<0.2` 描述性不等式不再误作规则阈值；`_descriptive_comparison_findings` 保留字段/候选/实际值 why；`validation_pipeline` 反馈包含字段/候选/实际值 | F17-07 仍拒 `<0.002`（c1=.002334/c2=.000565/c3=.00026），feedback 指名字段与候选值；可靠性/响应范围通过 |
| 附加数值边界 | `强支持(>0.8)` 等规则/分档语境纳入规则阈值作用域，避免 A1 0857 等正常规则复述被误判；同时保持 F17-07 `但可靠性极低(<0.2)` 的描述性判断 | 目标/历史测试通过；A1 0857 V2 pass |
| 回放统计与审核 | V1 归档到 `replay_versions/V1_c896c724/`；`replay560_summary.json` 全部由逐会话 CSV 派生并断言 total/arm/category/subset 一致；`false_reject` 改为实际 False/True/`uncertain` + `manual_review_needed`；原 28 条逐条复核；修正 V1 报告正文 514 vs CSV 515 不一致；V0/V1/V2 三版本对比 | 一致性检查全部 true；工作台 V2 45 卡 Node `checks_match=true` |

## 2. V0 / V1 / V2 三版本离线回放

口径：V0=§14.196 原始正式接受状态（从 §14.198 冻结 traces 读取）；V1=`c896c724` 首版修复；V2=本次补修。均为 verdict-layer 离线回放，**不是重新运行模型的正式成绩**。

| 版本 | pass | fail | 分类 |
|---|---|---|---|
| V0（§14.196 原始 main） | 543 | 17 | 原始正式接受 543 vs 17 系统失败 |
| V1（c896c724） | 524 | 36 | pass→pass 515 / fail→pass 9 / fail→fail 8 / pass→fail 28 |
| V2（本次补修） | 532 | 28 | pass→pass 521 / fail→pass 11 / fail→fail 6 / pass→fail 22 |

### 2.1 按 A0/A1/B0/B1（560 条逐会话统计）

| arm | V0 pass/fail | V1 pass/fail | V2 pass/fail | V2 状态变化（相对原始正式状态） |
|---|---|---|---|---|
|A0|137/3|137/3|137/3|{'pass->pass': 137, 'fail->fail': 3}|
|A1|134/6|137/3|138/2|{'pass->pass': 134, 'fail->fail': 2, 'fail->pass': 4}|
|B0|140/0|135/5|135/5|{'pass->pass': 135, 'pass->fail': 5}|
|B1|132/8|115/25|122/18|{'pass->pass': 115, 'pass->fail': 17, 'fail->pass': 7, 'fail->fail': 1}|

一致性检查（全部 true）：总数 560、每 arm 140、分类求和 560、子集 orig60=240/cross80=320；V1/V2 均与各自 per-session CSV 交叉校验。V1→V2 共 8 会话变化：6 条 V1 pass→fail 的条件规则复述放行 + 2 条 V1 fail→fail 误拒消除（F17-09、F17-13）；无新增 pass→fail。

## 3. 17 条原失败逐条变化

见 `failure17_before_after.csv/json`、`failure17_cases/`。V2 last candidate pass **11**（F17-05/06/08/09/10/11/12/13/14/16/17），仍拒 **6**（F17-01/02/03/04/07/15）。

| F17 | arm | before → after（last candidate） | V2 复核结论 |
|---|---|---|---|
|F17-01|A0|['fabricated_value', 'unsupported_rule_threshold'] → ['fabricated_value', 'unsupported_rule_threshold']|仍拒：真实模型错误/未测量矛盾保留|
|F17-02|A0|['local_measured_claimed_unmeasured'] → ['local_measured_claimed_unmeasured']|仍拒：真实模型错误/未测量矛盾保留|
|F17-03|A0|['misattributed_value'] → ['misattributed_value']|仍拒：真实模型错误/未测量矛盾保留|
|F17-04|A1|['unsupported_rule_threshold'] → ['fabricated_value']|仍拒：`c1/c2 响应>0.9` 中 c2=0.898512 不满足严格 >0.9，边界精度需人工|
|F17-05|A1|['misattributed_field'] → []|误拒消除/已通过（离线）|
|F17-06|A1|['available_tools_claimed_exhausted'] → []|误拒消除/已通过（离线）|
|F17-07|A1|['unsupported_rule_threshold'] → ['fabricated_value']|仍拒：可靠性<0.2 已通过；真实错误为面积分数<0.002（c1=.002334/c2=.000565/c3=.00026），feedback 已正确指向字段/候选/实际值|
|F17-08|A1|['unsupported_rule_threshold'] → []|误拒消除/已通过（离线）|
|F17-09|A1|['misattributed_value'] → []|误拒消除/已通过（离线）|
|F17-10|B1|['region_citation'] → []|误拒消除/已通过（离线）|
|F17-11|B1|['local_measured_claimed_unmeasured'] → []|误拒消除/已通过（离线）|
|F17-12|B1|['primary_evidence_unknown'] → []|误拒消除/已通过（离线）|
|F17-13|B1|['primary_evidence_unknown'] → []|误拒消除/已通过（离线）|
|F17-14|B1|['fabricated_value'] → []|误拒消除/已通过（离线）|
|F17-15|B1|['local_measured_claimed_unmeasured'] → ['local_measured_claimed_unmeasured']|仍拒：真实模型错误/未测量矛盾保留|
|F17-16|B1|['primary_evidence_unknown'] → []|误拒消除/已通过（离线）|
|F17-17|B1|['primary_evidence_unknown'] → []|误拒消除/已通过（离线）|

## 4. 原 28 条新增拒绝逐条复核 + 本次其他新增拒绝

V1（`c896c724`）28 条 pass→fail：6 例 certainty 旧漏洞 + 22 例未调用 PIM 阴性声明。V2 逐条复核：

| 分类 | 数量 | V2 处理 |
|---|---|---|
| certainty 旧漏洞（Uncertain 但 certainty 非 null） | 6 | 仍拒绝，非误拒 |
| 未调用 PIM 阴性声明：真实事实错误 | 15 | 仍拒绝，非误拒 |
| 未调用 PIM 阴性声明：条件规则复述 | 6 | V2 放行（V1 误拒，false_reject=True） |
| 未调用 PIM 阴性声明：缺少证据说明 | 0 | — |
| 未调用 PIM 阴性声明：语义歧义 | 1 | 仍拒绝，false_reject=`uncertain`，`manual_review_needed=True` |

因此 V2 当前 pass→fail 共 **22** 条（6 certainty + 15 真实事实错误 + 1 语义歧义）；**本次无其他新增 pass→fail**（V1→V2 只减少 6 条 pass→fail，无新增）。完整逐条结论见 `original28_review.csv`、`new_rejections_review.csv/md`、`released_false_rejections.csv/md`。

| arm | sample_id | V1 codes | V2 结论 | review_category | false_reject | manual |
|---|---|---|---|---|---|---|
|B0|autosplice__51724__authentic|unmeasured_tool_claimed_negative_result|V2 仍拒绝|真实事实错误|False|False|
|B0|autosplice__63067__authentic|certainty_invalid|V2 仍拒绝|真实schema违规（certainty旧漏洞）|False|False|
|B0|columbia__canong3_canonxt_sub_15__edited|certainty_invalid|V2 仍拒绝|真实schema违规（certainty旧漏洞）|False|False|
|B0|eb_gen_081_ostrich__edited|unmeasured_tool_claimed_negative_result|V2 仍拒绝|真实事实错误|False|False|
|B0|eb_gen_110_gecko__edited|certainty_invalid|V2 仍拒绝|真实schema违规（certainty旧漏洞）|False|False|
|B1|genimage__SD15__836_sdv5_00039__q95|unmeasured_tool_claimed_negative_result|V2 仍拒绝|真实事实错误|False|False|
|B1|autosplice__51724__edited|unmeasured_tool_claimed_negative_result|V2 仍拒绝（待人工判断）|语义歧义|uncertain|True|
|B1|columbia__canonxt_kodakdcs330_sub_19__edited|unmeasured_tool_claimed_negative_result|V2 仍拒绝|真实事实错误|False|False|
|B1|eb_gen_110_gecko__edited|unmeasured_tool_claimed_negative_result|V2 放行（V1 误拒消除）|条件规则复述|True|False|
|B1|11875088637fdf1f488b|unmeasured_tool_claimed_negative_result|V2 放行（V1 误拒消除）|条件规则复述|True|False|
|B1|genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95|unmeasured_tool_claimed_negative_result|V2 放行（V1 误拒消除）|条件规则复述|True|False|
|B1|mnw__Real__DIV2K_valid_HR__0857__q95|unmeasured_tool_claimed_negative_result|V2 仍拒绝|真实事实错误|False|False|
|B1|columbia__canong3_kodakdcs330_sub_18__authentic|unmeasured_tool_claimed_negative_result|V2 放行（V1 误拒消除）|条件规则复述|True|True|
|B1|columbia__canong3_kodakdcs330_sub_18__edited|unmeasured_tool_claimed_negative_result|V2 仍拒绝|真实事实错误|False|False|
|B1|columbia__canong3_kodakdcs330_sub_13__edited|unmeasured_tool_claimed_negative_result|V2 仍拒绝|真实事实错误|False|False|
|B1|eb_gen_045_letter_style_outdoor__original|unmeasured_tool_claimed_negative_result|V2 仍拒绝|真实事实错误|False|False|
|B1|genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95|unmeasured_tool_claimed_negative_result|V2 仍拒绝|真实事实错误|False|False|
|B1|autosplice__63067__authentic|certainty_invalid|V2 仍拒绝|真实schema违规（certainty旧漏洞）|False|False|
|B1|autosplice__55762__authentic|unmeasured_tool_claimed_negative_result|V2 放行（V1 误拒消除）|条件规则复述|True|False|
|B1|columbia__canonxt_kodakdcs330_sub_11__edited|unmeasured_tool_claimed_negative_result|V2 仍拒绝|真实事实错误|False|False|
|B1|eb_gen_016_letter_style_real__edited|unmeasured_tool_claimed_negative_result|V2 仍拒绝|真实事实错误|False|False|
|B1|b7c353b12da9700419bd|unmeasured_tool_claimed_negative_result|V2 仍拒绝|真实事实错误|False|False|
|B1|81500121f77e9da1c737|unmeasured_tool_claimed_negative_result|V2 仍拒绝|真实事实错误|False|False|
|B1|70706d647efa67fa45d8|unmeasured_tool_claimed_negative_result|V2 仍拒绝|真实事实错误|False|False|
|B1|932c46ed28c751e3cfcb|unmeasured_tool_claimed_negative_result|V2 仍拒绝|真实事实错误|False|False|
|B1|1ea2a3f3647dd9dffbfe|certainty_invalid|V2 仍拒绝|真实schema违规（certainty旧漏洞）|False|False|
|B1|d721a0f013541a565768|certainty_invalid|V2 仍拒绝|真实schema违规（certainty旧漏洞）|False|False|
|B1|779d011aa66b4a08b65e|unmeasured_tool_claimed_negative_result|V2 放行（V1 误拒消除）|条件规则复述|True|False|

6 条 V2 放行的条件规则复述：`B1 11875088637fdf1f488b`、`B1 779d011aa66b4a08b65e`、`B1 autosplice__55762__authentic`、`B1 eb_gen_110_gecko__edited`、`B1 genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95`、`B1 columbia__canong3_kodakdcs330_sub_18__authentic`（reasoning 放行；其 verdict.report 省略“根据规则”措辞，已标人工确认）。1 条语义歧义：`B1 autosplice__51724__edited`（`PIM 未在原请求区域复现异常，但 PIM 未测量…` 自相矛盾）。

## 5. 是否出现真实错误被错误放行 / 合理表达被错误拒绝

- **真实错误被错误放行：未发现（离线回放口径）。** V2 放行的 6 条均是显式“尚未测量/未被调用 + 根据规则/系统提示 + 不能否定 TruFor”的条件规则复述，不是既成测量结果；15 条真实未调用 PIM 阴性声明、6 条 certainty schema 违规、F17-04 数值边界、F17-07 面积分数错误均继续拒绝。
- **合理表达被错误拒绝：V1 有 6 条条件规则复述被误拒，V2 已消除；V2 当前复核未见其他明确合理表达误拒。** F17-09、F17-13 误拒已消除；F17-04 属 0.898512 与 >0.9 的精度边界，保留拒绝并标人工；B1 `autosplice__51724__edited` 自相矛盾保留拒绝并标人工；1 条放行案例 report 措辞省略“根据规则”标人工。
- 说明：以上为离线 verdict-layer 判断；V2 未运行模型，不能据此宣称模型已纠正或正式成绩提升。

## 6. A1 快判 / B0 深判单独汇总

| arm（模式） | V0 pass/fail | V1 pass/fail | V2 pass/fail | V2 分类 | 结论 |
|---|---|---|---|---|---|
| A1（fast 快判） | 134/6 | 137/3 | 138/2 | {'pass->pass': 134, 'fail->fail': 2, 'fail->pass': 4} | pass→fail 0；4 fail→pass=F17-05/06/08/09；仍拒 F17-04（c2=.898512 不满足>0.9，人工边界）/F17-07（面积分数<0.002 真实错误） |
| B0（deep 深判） | 140/0 | 135/5 | 135/5 | {'pass->pass': 135, 'pass->fail': 5} | 5 pass→fail = 3 certainty schema 违规 + 2 未调用 PIM 真实事实错误；无 fail→pass（V0 无系统失败），无 pass→fail 误拒 |

A1 fast 其他校验：9 例原 fast 系统失败（A0 3/A1 6）在修复字段投影后全部 `system_execution_failure=True`、accepted=False；fast local 280/280 投影 N/A（非局部系统失败）。B0 deep 的 5 条 pass→fail 均为历史验证缺口，需要真实回归让模型按真实状态重述；不能把这些离线拒绝当正式评测成绩。

**集成条件判断**：A1 快判与 B0 深判在 V2 离线回放中均未发现 pass→fail 误拒；A1 pass→fail=0 且消除 4 例误拒，B0 5 例 pass→fail 全为真实问题。工程条件基本具备进入后续集成评估，但须保留 F17-04 边界人工确认、B1 语义歧义人工复核，并在 §14.199.3 通过真实模型回归确认模型纠正；本轮不集成、不合并 main。

## 7. 测试、一致性与产物

- 专项 `tests/test_controller_objective_fix_14199_2a.py`：39 passed；目标回归（含 controller_v3/validation_pipeline/evidence_threshold）：103 passed。
- 全量 CPU-only `pytest -q`：**2271 passed, 6 skipped**（日志 `regression_tests/full_pytest.log`；无模型权重加载；本地测试用受保护数据 symlink，不入 Git）。
- `replay560_summary.json` 统计由 `replay560_per_session.csv` 派生，`consistency_checks` 全部 true；`three_version_comparison.json` 的一致性检查全部 true；V1 结果保留于 `replay_versions/V1_c896c724/`（含对旧报告 514→515 的勘误说明，原 CSV/summary 未改动）。
- `baseline_reproduction.json`：原始 543 accepted / 17 system failures（A0 3/A1 6/B1 8）复现一致。
- 工作台：`review/index.html` + `wb_data.js` + 本地 assets；V2 45 卡 = 17 F17（11 误拒消除 + 6 仍失败）+ 22 当前 pass→fail（6 certainty + 15 未调用工具真实错误 + 1 语义歧义）+ 6 V1 误拒已放行；计数 total45/B1 31/false_reject14/manual4/requires_rerun32；Node 验证 `checks_match=true`（f17_fixed=11、f17_system_fail=6、certainty=6、uncalled_true=15、uncalled_ambiguous=1、released=6、search_51724=3）。需人工判断 4 例：F17-04、F17-11、B1 `autosplice__51724__edited`、B1 `columbia__canong3_kodakdcs330_sub_18__authentic`（report 措辞复核）。
- 独立 ZIP `review_14199_2a.zip`（9.0MB，394 entries，含 V2 全部产物与 260 资产）+ `.sha256`（`9a25acf1bffd708c5479b3e34843aa3a76c115f55cfd3acf61e97d8807f13d9c`）；assets 与 ZIP 本体由 `.gitignore` 排除，只提交 sha。
- 非目标未改：未改 prompt/system/initial/tool池/专家/阈值/候选排序/图像/预算/synthesis/评测分母/GT；未运行模型/专家/GPU；未合并 main；未开展 §14.199.2b。
- 归档状态文档已移至 `docs/development/CONTROLLER_FINAL_AUDIT_REPAIR_STATUS_14199_2A.md`（根目录文档布局测试要求）。
