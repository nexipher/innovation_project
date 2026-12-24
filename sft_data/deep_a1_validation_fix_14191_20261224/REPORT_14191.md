# §14.191 EvidenceLedger 数值归属修复、结案状态统一与双口径评测离线报告

- **分支/基线**：从 §14.189 A1 完整提交 `c71881e2` 新建 `codex/deep-a1-validation-fix`；运行时代码以 `d1d347cf` 为基础，只做数值归属/空间引用校验与结案状态投影/评测口径修复；**不继承** §14.190 A2 的提示词、候选策略、证据 JSON 压缩、状态提示或专家返回提示；不改专家权重/阈值、不改模型裁决/标签/报告、不合并 main、不运行 60/80 真实评测（留待后续节点）、未回写历史 trace。
- **候选版本**：A1-Fix（本轮工程修复后的 `codex/deep-a1-validation-fix` HEAD；后续 60/80 复用同一提交）。
- **产物目录**：`sft_data/deep_a1_validation_fix_14191_20261224/`（本报告、`offline_validation.json`、`audit_stdout.txt`、`offline_replay_14189/`、后续进度与 60/80 结果）。

## 1. 024 original 根因与修复

真实 §14.190 A2 trace `forensic_sft_session_20261224_012026_eb_gen_024_cat__original.json`（旧分支 commit `8ac2c249`）中，报告：
> 整图AI生成嫌疑高（PROBE 0.7546），局部篡改证据强（TruFor c1 响应0.830，覆盖全图；PIM c2 与之交叠），支持整体为AI生成图像且局部被篡改。

原流程把整句/JSON 中后出现的候选 `c1` 作为 `sentence_cands` 回退作用域，套到句中所有数值上；第一条分句的 `PROBE 0.7546` 没有 field role，落到 `candidate_ids=['c1']`，在主专家 PROBE 匹配失败后从 TruFor 的 `candidate_regions.c1` 找到 0.830 等字段，而 0.7546 又只在 PROBE `raw_metric`，于是被错误报成 `misattributed_value`（把全局分数绑到局部候选）。同时真实空间错误（PIM c2 与 TruFor c1 实际 disjoint）仍由区域/结构化校验另行检出。

修复为通用上下文绑定，不写样本特判：
1. `utils/evidence_ledger.py`
   - 候选上下文改为**顺序**继承（仅之前分句），不再用整句未来候选回退；显式候选保持可报错；从句继承候选只保留主专家实际拥有者。
   - 候选/字段增加**来源归属** `field_owners`：`per_source.<expert>`、顶层候选响应/可靠性（多来源合并为 `__multiple__`；`reliability_source` 明确时按真实来源）、空间关系区域统计、`cross_expert_trufor`、`region_summary`、`pim_region_check` 等按实际专家校验；同一候选两位专家可分别引用各自响应/可靠性，不能互相借用；支持跨 token 合并候选快照中属于主专家的字段。
   - 分句切分改为括号/方括号感知：`（响应0.830，可靠性0.620）` 保持同一候选语义；候选列表 `c1、c2、c3` 保持列表；括号后的顶层逗号仍切分；空格说明性引用（`（见 c1 ...）`）不作为数值候选作用域；跨逗号候选不回溯作用前值。
   - 数值提取/角色：裸专家数值片段 `PROBE 0.7546` / `PROBE（0.7546）` 也进入校验；`iou` 仅按英文词边界识别（避免 `suspicious_regions` 误判 overlap）；识别 `覆盖全图/覆盖画面/area` 等面积表述；引号内长整数（如手写数字“31803055”）不当作测量；括号逗号列表中共享尾随提示的第二值不强绑首值 role；多专家同分句无法唯一确定归属时记录 `ambiguous_attribution`（candidate 级非 defect），单专家或明确候选错误仍正常报 defect。
   - 保留 §14.178–§14.179 实测值与规则阈值区分（`unsupported_rule_threshold` 逻辑未放宽）。
2. `state_machine/controller.py`
   - 同区空间声明识别补充“交叠/overlap”并把括号内分号作为同句整体处理；仍复用实际 mask/候选归属校验拒绝虚假同区支持，不改变阈值或采纳策略。

## 2. 裁决状态统一（§3）

新增 `state_machine/final_status.py`（schema `final_status_14191/1`），由 controller 在最终裁决/合成完成后写入 `final_verdict["final_status"]`，**只做确定性投影，不改 `verdict`/`local_manipulation`/`reason`/`report`**。字段：
`model_submitted`、`model_verdict_legal`、`model_active_uncertain`、`validation_status`（`not_validated`/`failed`/`pass_after_correction`/`pass`）、`validation_failed`、`verdict_accepted`、`failure_reason`、`failure_category`（`none`/`format_or_unparseable`/`correction_failed`/`budget_exhausted_no_legal_verdict`/`objective_validation_failed`/`verdict_not_accepted_other`）、`correction_attempted`、`correction_adopted`、`budget_exhausted`、`synthesis_status`、`synthesis_completed`、`report_generation_failed`。
- 正常合法结案与模型主动 Uncertain（已被接受）均为 `none`，主动 Uncertain 单列 `model_active_uncertain=true`。
- 格式/无法解析、预算耗尽无合法裁决分离；客观校验失败与纠正后仍失败分离；接受裁决但 synthesis 单独失败保留接受状态与检测指标，仅 `report_generation_failed=true`。
- 024 original：`model_submitted=true, validation_status=failed, verdict_accepted=false, failure_category=correction_failed, failure_reason=extra_final_correction_objective_validation_failed, correction_attempted=true, correction_adopted=false, budget_exhausted=true, synthesis_status=skipped_invalid_verdict`；原始输出/裁决/纠正检查全部保留。

## 3. 双口径评测（§3.2）

新增 `utils/eval_metrics.py`（schema `dual_metrics_14191/1`）：
- **raw_model_verdict**：模型实际提交的可解析裁定（合法标签；未解析格式失败作为 raw 系统失败，不能伪装成主动弃权），保留校验失败样本供历史比较。
- **system_formally_valid**：仅正式接受裁决可计对；主动 Uncertain 留在分母为弃权；客观/格式/运行失败留在分母为系统失败；未通过校验的原始正确标签不计正式正确；接受但 synthesis 失败保留鉴权/检测指标并单列报告生成失败。
- 两种口径采用同一批样本与分母：局部保留 Precision、Recall、F1、未编辑 FP 率、编辑检出率、弃权、系统失败、bbox/mask IoU、定位命中；IoU/命中分母统一为全部 edited 图，缺失/失败按 0，不删样本抬高均值。
- `scripts/analyze_validation_pipeline_14189.py` 新增 `detection_dual` 与逐行最终状态投影；`scripts/analyze_original_image_context_14185.py` 的 summary 增加 `quality.dual_metrics`。`scripts/audit_validation_fix_14191.py` 为统一离线审计入口（读取旧/新回放与 §14.190 旧分支对象，只读）。

## 4. 离线验证结果

### 4.1 024 original 复现（`offline_validation.json → case_024_original`）
- 修复后对原输出/stored report：`ledger_defects=[]`；不再将 PROBE 0.7546 判为 c1/局部错误值；TruFor c1 响应 0.830 正确绑定。
- 真实空间错误仍在：原输出与存储报告均检出 `same_region_support_missing` / `evidence_candidate_mismatch`（objective defects: `region_citation`, `evidence_candidate_mismatch`），未削弱区域/候选引用校验。
- 4 个离线断言全部 true（`probe_07546_no_longer_misattributed`, `trufor_c1_response_clean`, `false_pim_c2_trufor_c1_overlap_still_detected`, `stored_report_numeric_attribution_clean`）。

### 4.2 历史回放（§14.188–189 资料；重叠集合分别报告，不累加）
- **范围**：`scripts/replay_validation_pipeline_14189.py --out sft_data/deep_a1_validation_fix_14191_20261224/offline_replay_14189`，只读回放；0 错误。
  - 核心 556 会话/1382 轮（六优先集合 + §14.188 选中的 16 特殊会话；与扩展 1340 重叠）；
  - 扩展 1340 会话/3042 轮（去重并集）；
  - §14.178–179 的 1111 轮引用记录（394 会话）是扩展集合的子集，按 trace_path+round_index 逐轮核对，不另算独立样本。
- **旧（§14.189 基线）→ 新（A1-Fix）**：3042 轮中 22 轮/13 会话发生变化：移除 `misattributed_value` 15 次、`misattributed_field` 8 次（含 hotfix 2 的实测值+括号比较阈值 role 误报 6 次）；**唯一新增为 malformed JSON 样本 026_bird edited 的真实 `region_citation`**（region bbox c1 只有 TruFor 却引用 PIM 证据，同时仍有 structured `evidence_candidate_mismatch`），无新增合法引用误报、无新增 fabricated/阈值误报、无新增 misattributed。核心 556：通过 1190→**1192/1382**，issues 192→190；扩展 1340：通过 2499→**2515/3042**，issues 543→527；新检出仍为 2 会话/2 轮（核心）与 6 会话/8 轮（扩展），全部真实事实矛盾。
- **1111 轮子集**：old→new 仅 2 轮 `misattributed_value` 修复，`issue_to_pass=2`, `pass_to_issue=0`；未新增 threshold / fabricated / misattributed / region 类误报；阈值类旧计数保持（unsupported_rule_threshold 2 不变）。
- **历史纠正**：57 个历史纠正案例（11 pass_after_correction / 46 failed），19 有 original verdict 的失败案例 0 标签翻转；新实现保留 raw/原裁决与显式拒绝原因（见 `offline_replay_14189/summary.json` 与 `REPORT_14189.md`）。
- **历史判对与系统校验**：1340 最终存储记录中旧 `final_verdict_validation_failed` 共 1 条（special_history Glide_D0，原标签 Uncertain/Tampered，非已接受）；旧 `evidence_check.failed` 46 条中大量为旧 ledger 误报（如 §14.178 阈值误报），新回放已修复。A2 16 图 024 original 是明确的“原始总体判对但正式校验失败”案例（见下）。

### 4.3 A0/A1/A2 16 图统一口径更正
- A0 main `fbe1c65b` 与 A1 original `d1d347cf`（各16，含 §14.189 A0/A1 结果）：全部 accepted，raw==valid；A0 overall 13/16、local 6/16；A1 overall 13/16、local 9/16（历史口径无需更正）。
- A2 §14.190 16 图：accepted 15、correction_failed 1（024 original）、model_active_uncertain 3、synthesis_completed 15/skipped 1。按统一口径：
  - raw：overall 11/16 (.6875)，local 3/16，TP3/FP4/FN2/TN0，precision .4286/recall .375/F1 .400，unedited FP .50，local uncertain 7，loc_hit 2/8，bbox IoU .2096，mask IoU .1753；
  - formal valid：overall **10/16 (.625)**，overall system failure 1；local correct 3/16 不变但 local system failure 1；TP3/FP**3**/FN2/TN0，precision .50/recall .375/F1 .4286，unedited FP .375（024 由 raw FP 变为正式系统失败）；loc_hit/IoU 分母仍为 8 张 edited，数值不变。
  - 即 A2 门禁历史指标中 overall 11→10 需更正；local precision/F1/FP/unedited FP 因 024 拒绝需同时标注 raw 与 formal 两版本；正式文本应报告双口径，不能把 024 的 raw Fake 计为有效判对。
- 原始 60 A0/A1 与跨域80历史记录在旧最终 `verdict_validation_failed` 上为 0；后续 §14.192/§14.193 新跑统一使用 `utils/eval_metrics.py` 双口径。

### 4.4 Hotfix 2：实测值后括号比较阈值的 role 误判（B1 跨域 pilot50 暴露）
- 发现：B1 `1002b0012ba52394e29a` 原输出 “PROBE 工具返回整图 AI 生成类预测概率 0.251（低于其诊断阈值 0.5）…” 被旧 ledger 判 `misattributed_field`（0.251 raw_metric 被当 threshold），历史旧代码同样存在；导致 B1 pilot50 该样本 extra correction 失败。该问题是 §14.191 区分实测值与规则阈值的必要修复，非策略变更。
- 修复：`_number_field_role` 忽略紧跟在实测值后、含比较词（低于/高于/…）的括号阈值提示作为该数值的 role；0.5 仍由 `_rule_threshold_reference` 合法阈值处理。新增回归测试覆盖 PROBE/TruFor 概率/分数句与“（符合强候选标准）”。
- 复验：024 断言不变；历史回放变化扩为 22 轮/13 会话，移除 15 misattributed_value + 8 misattributed_field，唯一新增仍真实 region_citation；扩展通过 2499→**2515/3042**，issues 543→527；1111 轮子集仍仅 2 轮误报修复，无新增误报；B1 1002 原输出/final output defects=[]。A1-Fix 60 与 B1 pilot50 其余49条均无 validated-trigger 路径，不受该修复影响；1002 将用修复版重跑（记录于 §14.193）。

## 5. 测试与验收
- 新增 `tests/test_evidence_ledger_binding_14191.py`（16 项：全部 §2.3 场景、024 原句、歧义、裸值、括号/引号/面积回归等）。
- 新增 `tests/test_final_status_metrics_14191.py`（10 项：7 类结案状态、raw_and_valid_labels、双口径分母/失败/弃权/IoU）。
- 更新 `tests/test_validation_pipeline_14189.py` 增加 controller 注入 final_status（不改 verdict/report）与纠正失败集成测试。
- 全量 `pytest -q`：**2185 passed, 6 skipped, 2 warnings in 88.89s**（本目录 `pytest_full_14191.log`；§14.191 基线 2157 + 28 新增/更新）。

## 6. 结论与后续
- §14.191 离线验收通过：024 数值归属误报消失、真实空间错误/真实错误值/阈值与引用区分保留、历史回放无新增合法引用误报、状态与双口径指标可用；A1-Fix 运行时冻结（新分支当前 HEAD）。
- 下一步按用户任务继续 §14.192：A1-Fix 完整60图分 16/remaining22/remaining22 三批真实深判（显式 `--vllm-bin /root/autodl-tmp/vllm_env_14164/bin/vllm`），与 main 60 及 A1 原16对照；之后 §14.193 跨域80图 B0 main vs B1 A1-Fix 四批配对。暂不合并 main、不跑原200/新260/SFT。
