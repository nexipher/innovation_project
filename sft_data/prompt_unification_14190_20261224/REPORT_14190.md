# §14.190 控制器残留清理、提示词统一与分阶段真实对照报告

## 1. 版本、范围与固定配置

| 版本 | 代码来源 | 用途 | 本轮是否改动 |
|---|---|---|---|
| **A0** | 正式 main `fbe1c65b`（§14.187） | 16/60 正式主基线；200 图 B0 需按同配置运行 | 不改 |
| **A1** | `d1d347cf`（§14.188+§14.189，完整提交 `c71881e2`） | 独立保留的 §14.189 候选基线；16/60 复用已有结果 | 不改 |
| **A2** | 本轮 §14.190 运行时代码 `573f2f18` | 本轮整理版本；16 图同配置重跑，通过后自动补 44/60，再按门槛决定 200 | 代码整理/提示词统一 |

固定推理配置（与 §14.185–§14.189 相同，未改权重/专家/阈值）：Qwen3-VL-8B-Instruct revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`；vLLM 0.35.0；BF16；并发 4；Prefix Cache on；Batch Invariance on；FLASH_ATTN；seed 0；max_model_len 65536；gpu_memory_utilization 0.78；max_num_seqs 4；max_num_batched_tokens 8192；limit_images 16；mm_processor_cache_gb 4.0；同 JPEG-q95 16/60/200 清单；同专家 cache 与 probe_cache；独立 synthesis；不加载 LoRA、不修改专家阈值/权重、不合并 main、不 SFT。
A0/A1 16图复用：`sft_data/validation_pipeline_14189_20261223/real_compare/A0_16`、`A1_16`；A2 16图：`sft_data/prompt_unification_14190_20261224/real_compare/A2_16`。

## 2. 控制器与提示词现状分析（基于 §14.189 A1 实际运行输入）

实际读取 A1_16 的 16 条 traces（`metadata.system_prompt.text`、`conversations`、`metadata.model_calls[].prompt_text`、state note、局部证据提示、LAST CHECK、synthesis 输入）与源码，不只看字符串常量。A1 实际深判 system prompt **44,569 字符**（sha16 `8270f418371e3fea`）；fast **27,754 字符**（sha16 `7d4bfa117fab7a84`）。A1_16 实际用户消息：初始任务 16×71；状态注记 32 条，平均 1,083.2 字符；深判局部证据提示 18 条，平均 1,727.8 字符；LAST CHECK 反馈 18 条，平均 1,061.9 字符（最大 1,973）；局部复核提示 16×146；证据 JSON：PROBE 14 条均值 1,988，TruFor 16 条均值 11,991（最大 14,274，含 4 面板 layout/candidate 固定说明），PIM 2 条均值 14,478（最大 15,564）。

### 2.1 规则来源、层级、重复与冲突

| 实际模型可见块 | 来源/函数 | 规则类别 | A1 实际文本/长度 | 重复/冲突与处理 |
|---|---|---|---|---|
| **System Prompt – Actions** | `build_forensic_prompt` + `capability_registry.json` + `score_semantics.json` + `_tool_text` | 协议 + 专家能力/阈值 + 策略 | 4,682（probe/trufor/pim）+ FORBIDDEN/PROMPT_MID 3,258 | 每工具 Provides/Condition/model_note 重复 PROBE 五档与局部使用原则；fast 冻结依赖 `FAST_PROBE_ACTION_CURRENT` 原串，**保留 shared actions 不变（保 fast hash）**；把深判语义收拢到下述统一块 |
| **System Prompt – PROMPT_MID / Structure A/B + schema** | `message_builder.PROMPT_MID` + `JOINT_VERDICT_JSON` | 输出协议 | 3,258（deep 用 replace 换 schema/一致性句） | 仍靠字符串 replace 但输出协议明确、测试钉住；本轮不重写 schema；协议/工具合法性仍由 Parser/client 负责 |
| **JOINT_GUIDANCE（deep）** | `message_builder.JOINT_GUIDANCE` | 鉴伪策略 + 调查建议 + 协议 | 5,362 → **3,543** | 与 PROBE 五档、local 规则、报告规则、CANDIDATE_EVIDENCE_POLICY 重复至少 4 处；重写为单一 DEEP TASK 段：保留总体/局部定义、Uncertain 条件、多局部工具独立性、artifact 颜色/用法、同任务/跨任务互证边界；删除重复 PROBE 五档与候选阈值表 |
| **DEEP_REPORT_GUIDANCE** | `message_builder.DEEP_REPORT_GUIDANCE` | 输出报告协议/策略 | 496 不变 | 唯一报告写作要求；删除重复的 `DEEP_REPORT_RULE`（275）不再进入 prompt |
| **PIM EVIDENCE（deep）** | `message_builder.DEEP_PIM_GUIDANCE` | 专家能力/鉴伪策略 | 2,173 → **1,854** | 保留实际位置/请求区域/支持冲突/不否定 TruFor/高响应非可靠性；删重复噪音；删除重复 `DEEP_PIM_RULE`（308） |
| **LOCAL EVIDENCE EXPLANATION（deep）** | `message_builder.DEEP_LOCAL_EXPLANATION_GUIDANCE` | 调查建议/解释协议 | 1,631 → **1,363** | 保留自然句解释、热点解释范围、PROBE 总结句锚点；删除重复 `DEEP_LOCAL_EXPLANATION_RULE`（697） |
| **CANDIDATE_EVIDENCE_POLICY_EN** | `state_machine/candidate_policy.py`（阈值常量单一来源） | 鉴伪策略 + 阈值 + 输出审计 | 4,886 → **2,960** | 原与 `CANDIDATE_DECISION_GUIDANCE` 前缀、`RULE14`、动态 LAST CHECK 中文版四处重复；阈值改为 `TRUFOR_STRONG_MEAN_RESPONSE/RELIABILITY`、`PIM_STRONG_MEAN_RESPONSE` 单一定义；保留 TruFor/PIM 同区互证、跨任务不互证、水印只排除该候选、强/中低可靠性原则 |
| **CANDIDATE DECISION（deep）** | `message_builder.DEEP_CANDIDATE_DECISION_GUIDANCE` + `DEEP_CANDIDATE_DECISION_RULE` | 输出协议/调查建议 | 7,241+3,350=10,591 → **2,960+1,484+888**（policy 单次 + 指南 + 精简规则） | 指南只保留逐候选 `支持编辑/可解释/仍存疑` 清单与字段引用；规则只保留审计/不同区域/状态记录，不再复述阈值/完整策略；总减约 5.9k |
| **TAIL_BASE / 通用 RULES 1–8** | `message_builder.PROMPT_TAIL_BASE/PROMPT_TAIL_RULES`（共享 fast） | 输出协议 + 证据阅读 + 策略 | 4,710 / 8,801 | fast 文本冻结，不改 PROMPT_TAIL_RULES 原文；deep 仅在 `_deep_tail_rules()` 对 rule7 做作用域替换：禁止整图+局部跨任务互证，允许 TruFor/PIM 同任务同区（实际空间支持时）；其余规则 1–8 保留 |
| **TAIL rule 9 / DEEP_OVERALL_RULES** | `message_builder.DEEP_OVERALL_RULES` | 标签语义/策略 | 2,747 → **2,673** | 删除重复总体/局部段落与 PROBE 多次复述；保留 `certainty`、OVERALL LABEL、Target local tampering、Authentic capture 共存、Local Tampered→overall Fake、维度 Uncertain 不强迫总体 Uncertain 等全部语义及测试锚点 |
| **Investigation State note** | `controller._state_note` | 动态状态（§14.4） | 平均 1,083 → 实测见 §6 | 删除每轮重复的长篇 PROBE 段落与冗长结案检查；只保留 tracker 状态/证据 ID/失败/可调用/预算动作权限/局部输出约束与短结案检查；完整能力/阈值/schema 不重复 |
| **Deep local evidence hint** | `controller._deep_local_evidence_note` | 当前证据事实 + 必要局部说明 | 实测 1,727.8 → 见 §6 | 删固定政策长段，保留真实候选/响应/可靠性/空间关系/复核候选/PIM 请求区域；保留采纳/排除关键原则与必答主要候选；避免再复述完整候选阈值表 |
| **Evidence JSON** | `EvidenceTokenizer.model_visible` + candidate pack | 实际测量事实 + 必要读法 | TruFor 平均 11,991，PIM 14,478 | 保留 evidence_id/expert/capability/measurement/status/scope/score/reading 测量事实、candidate/per_source/bbox/响应/可靠性/visual_artifacts 归属、地图颜色与边界；显著压缩已由 system prompt 说明的候选阈值/水印长文、artifact layout 逐面板重复说明、artifact_meaning 固定规则 |
| **LAST CHECK 反馈** | controller 各路径 + `utils/coverage.coverage_note/final_note` + `CANDIDATE_EVIDENCE_POLICY_CN` | 当前裁决问题 + 动作权限 + 调查建议 | 18 条均值 1,061.9 → 见 §6 | 保留客观/主观合并、label 优先、rewrite-only/retest 权限；候选政策中文版 1,671→**843**；删除 stale 状态重复反馈（归 ValidationPipeline）；反馈仍逐轮记录，合并一次发送 |
| **客观事实反馈** | `validation_pipeline.format_objective_feedback` / `merge_feedback_parts` + controller | 客观事实（独立 LAST CHECK） | 26 项测试/真实 A1 0 运行 issue | 统一承接测量状态/证据引用/标签/label支持派生；只列冲突+真实状态+允许动作；不替模型改标签/报告 |
| **Independent Synthesis Prompt** | `message_builder.INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT` + `synthesis_report.py` | 独立说明写作（不改标签） | 改语义（事实范围/互证边界），不重设计风格 | 将“整图与局部不能互证”限定给跨任务；TruFor/PIM 同任务在实际重叠时可写局部同区支持；补 PROBE 高分不证明整图全 AI/不能区分底图与后续编辑；保留冻结字段与真实测量口径 |
| **Final-only / forced / 格式重试提示** | controller `_request_conclusion` / client format correction | 输出协议 | 未改预算/次数；保留 | 明确当前禁止工具、依据已有证据、唯一额外 final-only；A1 16图 0 validation failure，A2 检查见 §6 |
| **FAST prompt** | `build_forensic_prompt(request_mode="fast")` + `legacy_fast_policy` | fast 策略冻结 | **27,754 / sha16 `7d4bfa117fab7a84` 不变** | 未混入 deep 调查目标/字段；共用客观事实/候选语义不改变 fast 文本与预算 |

### 2.2 冲突语义修正（§5.5 / §5.2）

- **修复互证语义冲突**：旧 RULE 7 全局禁止“相互支持/相互印证/交叉验证”，但 `CANDIDATE_EVIDENCE_POLICY_EN/CN`、deep hint、LAST CHECK、synthesis 又要求 TruFor/PIM 同区可互证。现统一为：**跨任务（PROBE/整图 与 TruFor/PIM/局部）不得互证**；**同任务局部专家 TruFor+PIM 只有在实际掩码/空间事实支持同一区域时可为同区局部互证**；不同区域分别评价；无法可靠识别对象时仅审计记录，不强制退回（`coverage._mutual_validation_findings` + `cross_task_mutual_validation_ambiguous` severity audit 不进入 actionable）。
- **PROBE 语义边界**：明确 PROBE 高分是整图造假/AI生成嫌疑，可支持总体 Fake；不是“整张图所有内容均由 AI 生成”的证明，也不能区分原始底图来源与后续局部编辑；低分减弱嫌疑但不单独 Real/不排除局部；PROBE 不定位、不判断局部。同步到系统 prompt、候选政策、独立 synthesis。

## 3. §14.189 残留清理与代码量

已实际删除/迁移（不是只加包装）：
1. **`_normalize_measured_tool_status()` 删除**：从 `controller.py` 删除该废弃正则改写函数及旧候选 follow-up 测试；运行期报告原文保留不变，历史 trace 读取字段不变。连带清理 `TOOLS` 旧状态修正逻辑引用。
2. **`_local_closing_gap` 去重**：删除 `measured_tool_reported_missing` 及其专用 `_local_tool_reported_missing()`、`_LOCAL_MISSING_GENERIC` 正则；`_local_closing_gap` 仅保留主观局部结案项（Tampered 未 grounded/local region、未引用强候选）。所有“已测称未测/未调用/工具失败/可用工具称耗尽”统一由 `validation_pipeline.validate_measurement_state` + tracker snapshot 给出，LAST CHECK 不再重复判断；相关旧测试改为验证 pipeline，而不是删除覆盖。
3. **`coverage_issues` 分层**：`utils/coverage.py` 增加 `layer="all|objective|last_check"`（兼容默认 `all` 保留旧调用/旧回放读取）。运行期 `controller` 的 `coverage_review` 统一传 `layer="last_check"`，不再重复判断标签逻辑、确定局部所需测量、工具状态；客观事实由 `ValidationPipeline` 唯一裁决。`overall_real_with_whole_fake_evidence/overall_fake_without_support/overall_real_with_unmeasured_whole/local_uncertain_without_trufor` 保留为 LAST CHECK 的充分性/调查价值复核；标签冲突与确定局部无测量由 pipeline 常开判定并映射为兼容 `coverage_review` 检查记录/权限（`_objective_to_coverage_review_issue`），旧 trace/分析字段继续可读。`_REVIEW_SUBSTANTIVE_COVERAGE_CODES` 复用兼容码。
4. **互证检查去噪**：`coverage_issues` 的 `MUTUAL_STRONG` 改为句子级 →对象识别 `_mutual_validation_findings`，不再因“同时调用过 PROBE 和局部专家”就把所有局部互证措辞判错。
5. **旧提示词常量/死逻辑删除**：删除 `TOOL_ACTIONS`、`JOINT_RULE_10`、`DEEP_REPORT_RULE`、`DEEP_PIM_RULE`、`DEEP_LOCAL_EXPLANATION_RULE` 等不再进入正式运行路径的提示常量；删除 `TOOL_MEASURES` 中已由 registry 覆盖的 probe/trufor 死条目；删除 controller 未使用的 `config.SYSTEM_PROMPT` 导入；保留历史 `legacy_fast_policy.py` 与 `BASELINE_SYSTEM_PROMPT` 作为冻结对照，不改写历史 trace。
6. **提示/反馈单源化**：候选阈值单一来源 `candidate_policy.py`（0.75/0.60/0.90 常量 f-string 注入 EN/CN 文本）；删除 deep 报告/局部解释/PIM 的重复 RULE 段落；系统提示统一块保留语义与测试锚点并重钉 deep hash。
7. **动态提示精简**：state note 去除每轮 PROBE 长段；deep local hint 去除重复 2.1k 长政策段落改约 1.46k；EvidenceTokenizer 缩短已由 system prompt 说明的 candidate note/artifact note/reading 固定说明，保留全部测量事实/归属/图和视觉附件。

**代码量统计（功能提交 `573f2f18`，仅运行时代码，不含新增测试/分析脚本/实验产物）**：`controller.py` +151/−203（净 −52 行）、`mllm/message_builder.py` +190/−296（净 −106）、`state_machine/evidence_tokenizer.py` +69/−181（净 −112）、`state_machine/candidate_policy.py` +73/−106（净 −33）、`synthesis_report.py` +8/−7（+1）、`utils/coverage.py` +144/−29（净 +115，新增分层/作用域判定），合计净约 **−187 行**；系统 deep prompt 44,569→34,343 字符（−22.94%）；中文候选政策 1,671→843；实际运行消息/输入 token 变化见 §6。
**兼容字段/读取边界**：`evidence_check`、`coverage_check`、`certainty_check`、`verdict_validation`、`last_check_unresolved` 等旧字段仍保留以读历史 trace/分析脚本；运行期 objective 事实以 `validation_pipeline.objective_facts` 为唯一权威，`coverage_check` 现在只记录 LAST CHECK 层 review（含由 pipeline finding 派生映射的兼容项），`verdict_validation` 保留 label-conflict 优先级/纠正/预算审计，`evidence_check` 保留纠正前后 provenance 与 adopted/reason；`last_check_unresolved` 由最终剩余 coverage/label 问题派生并保持 label-conflict 第一位。未做完整 FinalizationSnapshot/PromptBuilder 大迁移，仍留给后续整理/SFT 前置。

## 4. 专项测试与历史离线验证

- **专项测试**：新增 `tests/test_prompt_unification_14190.py` 7 项覆盖 stale 测量/合理措辞、coverage layer 不重复客观事实、同任务/跨任务互证、prompt 缩减+fast hash 冻结、阈值单源/政策长度、token 事实保留与固定说明缩短、state note 精简。§14.189 既有 `tests/test_validation_pipeline_14189.py` 及清理相关旧测试同步更新（stale 归 pipeline、无 `_normalize`/`_LOCAL_MISSING_GENERIC` 旧 helper）。
- **全量 pytest**：最终运行 **2161 passed, 6 skipped, 2 warnings in 86.23s**（日志 `pytest_full_14190.log`）；`12.24.md` 已移至 `docs/development/12.24.md` 以通过根文档布局测试。
- **历史回放**：复用 `scripts/replay_validation_pipeline_14189.py` 对 §14.188 核心 556 会话/扩展 1340 会话只读重放，输出 `analysis/replay_after_14190/`。清理前后 **pipeline objective 判定逐轮一致**（3042 轮 `objective_status/objective_issue_codes/objective_by_category` diff=0；任意客观问题 543 轮/450 会话；通过 2499 轮/890 会话；重复同证据 55 事件；57 历史纠正案例标签差分 0）。旧兼容 baseline 的回放因删除 `_local_closing_gap` stale 正则导致 “new vs old baseline” 计数变化（原 7/8 新检出→清理后 legacy baseline 少掉 95 条旧 stale 覆盖），这是删除重复旧判断的预期结果，不是 pipeline 变化；历史判定差异以旧 §14.189 objective 结果为准逐轮一致。

## 5. 16 图自动推进条件定义

（见 `analysis/summary_16.json.gate`）工程稳定（16/16、0 failures、0 validation failed/silent report/label rewrite）、总体正确≥12/16、局部正确≥8/16、局部 TP≥5/8、局部 FP≤3/8、实际定位命中≥3/8、真图误报≤2/4、无调查/成本异常（first verdict before local 不退化>2 且总输入/耗时≤A1的1.30x）。通过则自动补 44/60；否则保留结果并停止。

## 6. 第一阶段：原16张代表样本真实对照（A0/A1/A2）

### 6.1 运行与配置核对（含一次环境纠偏）

- **A0/A1**：直接复用 §14.189 的 `real_compare/A0_16`、`A1_16`（各 16/16 records、0 failures；A0 wall 707.995s、A1 wall 587.163s）。
- **A2 最终有效运行**：`573f2f18` 代码，16/16 records、0 failures，wall **657.493s**，server startup 53.09s，wall total 710.583s；`run_meta` 与 `vllm_server.log` 确认 vLLM **0.35.0**（`/root/autodl-tmp/vllm_env_14164/bin/vllm`）、Qwen3-VL-8B@`0c351dd0`、BF16、并发4、Prefix Cache on、Batch Invariant on、FLASH_ATTN、seed0、同 cache/probe_cache、同 manifest。
- **试跑环境纠偏（如实披露）**：A2 首次试跑因 `run_vllm_14160.py` 当前仓库默认 `DEFAULT_VLLM_BIN` 指向旧 env `vllm_env_14160`，实际启动 vLLM **0.13.0**（非固定 0.35.0）；通过 `run_meta.vllm_version`/server log 发现后，按“运行环境实质变化需补跑”原则，将该次试跑整体归档到仓库外 `/root/autodl-tmp/prompt_unification_14190_A2_16_wrong_vllm_diag` 并排除所有统计，随后显式指定 `--vllm-bin /root/autodl-tmp/vllm_env_14164/bin/vllm` 重新运行得到上述最终有效结果；后续批次脚本已固定该路径。本报告所有 A2 数字均来自最终 0.35.0 运行。

### 6.2 检测性能（16张，预测为 adopted final verdict）

| 指标 | A0 (main fbe1c65b) | A1 (§14.188+189 d1d347cf) | A2 (§14.190 573f2f18) | A2 vs A1 |
|---|---:|---:|---:|---:|
| 总体判对 | 13/16 (81.25%) | 13/16 (81.25%) | **11/16 (68.75%)** | **−2** |
| 总体错误 / 弃权 | 1 / 2 | 2 / 1 | 2 / 3 | 错误持平，弃权 +2 |
| 真图正确 / FP / 弃权 (n=4) | 2 / 1 / 1 | 2 / 2 / 0 | **1 / 2 / 1** | 正确 −1，FP 持平，弃权 +1 |
| 局部判对 | 6/16 (37.5%) | 9/16 (56.25%) | **3/16 (18.75%)** | **−6** |
| 局部 TP / FP / FN / Uncertain | 2 / 2 / 6 / 8 | 6 / 3 / 2 / 2 | **3 / 4 / 5 / 7** | TP −3，FP +1，FN +3，弃权 +5 |
| 局部 Precision / Recall / F1 | .5000 / .2500 / .3333 | .6667 / .7500 / .7059 | **.4286 / .3750 / .4000** | F1 −.3059 |
| 实际定位命中 loc_hit | 2/8 | 4/8 | **2/8** | **−2** |
| bbox IoU / mask IoU（编辑样本） | .2246 / .1721 | .4159 / .3251 | **.2096 / .1753** | 退化至接近 A0 |
| 总体+局部同时判对 | 6/16 | 9/16 | **3/16** | **−6** |

**逐图变化（A1→A2）**：
- **总体变化 3 张**：`3aac` Real/Not tampered → Fake/Tampered（正确→新 Real FP+局部 FP）；`0824` Fake/Tampered → Uncertain/Uncertain（消掉 Fake/Tampered FP，但变为弃权，仍不对）；`303` Fake/Not tampered → Uncertain/Uncertain（正确→弃权）。
- **局部变化 11 张**：lost correct：`0858` Not tampered→Uncertain、`44747` Tampered→Uncertain、`67476` Tampered→Not tampered、`026_bird edited` Tampered→Uncertain、`3aac` Not tampered→Tampered、`303` Not tampered→Uncertain；A1 已错误但形态变化：`024_cat original` Uncertain→Tampered、`026_bird original` Uncertain→Tampered、`0824` Tampered→Uncertain、`836_SD15` Tampered→Uncertain、`gecko` Not tampered→Uncertain；保持：`columbia_edited`、`55762_edited`、`024_cat edited`、`51724 authentic`、`51724 edited`。
- **A2 的局部正确 3 张全部来自编辑图 TP**（columbia、55762、024 cat edited）；8 张未编辑图 A2 局部正确数为 **0**，其中 4 张被误报 Tampered（51724 authentic、3aac、024 cat original、026 bird original），4 张 Uncertain（0858、0824、836、303）。

### 6.3 重点核对样本（按 12.24 指定）

| 样本 | A1 | A2 | 结果与原因（A2 trace 实际输出/反馈） |
|---|---|---|---|
| **51724 authentic**（镜片反射误报） | Fake/Tampered | **Fake/Tampered** | **未改善**；A2 仍以“镜片反射卡通图与真实环境不匹配、无自然结构解释”判 Fake/Tampered，Real FP+局部 FP 保持；专家调用同 A1。 |
| **0824**（自然结构误报） | Fake/Tampered | **Uncertain/Uncertain** | Fake/Tampered FP 消除，但变成整体+局部弃权（truth Real/Not tampered）；模型认为“风格理想化但 PROBE 证据不足、trufor 候选未达强候选”，无有效定位。 |
| **67476 edited**（双专家定位） | Fake/Tampered, IoU .8449, PIM+TruFor | **Fake/Not tampered**, IoU 0, 无 PIM | **严重退化**：A2 未调用 PIM；以 TruFor 图级 0.4056 低、“主要候选 c1 与原图内容无冲突”改判 Not tampered；丢失局部检出与定位；期间触发 coverage_review/candidate_exclusion 仍未保留 Tampered。 |
| **55762 edited**（标签对定位差） | Fake/Tampered, IoU .0409, loc_hit=false | **Fake/Tampered**, IoU .0409, loc_hit=false | 标签保持正确，定位差问题仍在。 |
| **024 cat edited**（保留有效定位） | Fake/Tampered, IoU .6443 | **Fake/Tampered**, IoU .6443 | 保留；A2 report 引用 c1 [17,0,973,670] 响应明显；过程 5 turns/反馈2 多于 A1 4/1。 |
| **024 cat original**（水印排除） | Fake/Uncertain | **Fake/Tampered** | **退化**：把“Imagen”水印/全图候选 c1 当局部篡改；还宣称 PIM c2 与 TruFor c1 有实际掩码交叠（实际 disjoint，c2 在右下小区域），触发 region/evidence_candidate_mismatch + ledger `misattributed_value`（0.7546 为 PROBE 分数却被该 legacy 规则误归属到候选 c1，存在校验误报）；预算边界 extra final-only 修正后仍同时含三项错误，**validation_failed=true，synthesis skipped_invalid_verdict**。 |
| **026 bird original**（水印排除） | Fake/Uncertain | **Fake/Tampered** | **退化**：未正确排除水印/主体响应，LAST CHECK `tampered_without_strong_candidate` 已提示引用候选非强，模型仍坚持 Tampered，最终局部 FP。 |
| **026 bird edited**（主体 vs 水印） | Fake/Tampered（强候选 c2 0.815/0.635 已采纳，PIM+TruFor） | **Fake/Uncertain** | **退化**：未调用 PIM；strong c2 未采纳，report 称“TruFor 测量未达强档要求”（与结构化 strong_candidate 事实不一致）；丢失 TP（IoU A1/A2 均 0，但标签正确→Uncertain）。 |
| **44747 edited**（强局部证据） | Fake/Tampered（strong c1 .903/.814 采纳，IoU .8053） | **Fake/Uncertain** | **退化**：明确拒绝 strong c1，report 写“TruFor 高响应区域无内容篡改证据，暂定 Uncertain”；丢失局部 TP、定位命中及 IoU（→0）。 |
| **3aac Real**（合理排除） | Real/Not tampered | **Fake/Tampered** | **退化**：新增 Real FP+局部 FP；采纳 TruFor c1 0.820/0.463（中低可靠性）并以“无人机阴影过渡生硬”支持 Tampered；中间出现 label conflict 触发一次 `local_tampered_overall_not_fake` 反馈后模型自行改为一致 Fake/Tampered，但结论仍错误。 |

### 6.4 候选级采纳、PIM 与状态/结案/成本

- **严格候选采纳**（去重按 candidate_id+bbox；强候选按 candidate_strength_assessment）：A0 强采纳 3/7、中低可靠(响应≥.75且可靠性<.60)采纳1/9、弱证据采纳0/24；A1 强 4/7、中低 4/10、弱 1/25；**A2 强采纳 1/7、中低 4/9、弱 2/23**。A2 强候选被拒集中在 44747、026 edited、836（836 属真实未编辑，拒绝了局部 FP，但未给出正确 Not tampered）；中低可靠性采纳出现在 3aac、024 original 等导致新 FP；显示候选证据采纳原则在压缩后不稳定（并非只变保守）。
- **PIM**：A0 调用 4/16；A1 2/16（67476、026 edited，均帮助 TP/定位）；**A2 仅 1/16（024 original，truth 未编辑），未帮助检测且该例 validation failed**；A2 上 PIM 的局部复核收益未保留。
- **调查/状态**：first verdict before local measurement A0 10→A1 6→A2 8；probe-only first verdict 10→6→8；A2 proactive retest rounds 9（A1 6），expert calls 31（A1 32），model turns 70（A1 66）；tracker state accuracy 32/32=100%，measured-but-claims-unmeasured 0，report/tool_status contradiction 0，tool_status 与 evidence 全一致，dimension state 16/16 local & 14/14 measured global match；A2 offline objective issue sessions 1（024 original）。A2 overall Uncertain 3（low_reliability2/insufficient2 cause重叠统计），local Uncertain 7（low_reliability5/insufficient6/ambiguous1/other1）；较 A1 的 2 个 local Uncertain 明显增加。
- **结案/验证**：feedback turns A1 18→A2 **23**；last_check checks 19→22；kinds A2 coverage_review 9、local_closing 7、closing_gap 3、candidate_exclusion 2、closing_consistency 1；merged feedback 6（与 A0 一样偏串行，A1 为2）；proactive retest 6→9；repeated same-evidence feedback 1→3；candidate adopted 16→15、rejected 18→24；1 次 evidence correction pass_after_correction（303 fabricated PIM claim），1 次 validation failed（024 original extra final-only correction 失败）；A2 silent report rewrite 0、controller prefix 0、label rewrite 0（A0 16/16 prefix改写）；synthesis 15 completed、1 skipped_invalid_verdict（024 original；frozen/evidence字段仍保留）。
- **提示词/消息长度实际变化**（A1 实测 vs A2 实测）：system deep 44,569→34,343（−22.94%）；state note 平均 1,083.2→918.4（−15.2%）；deep local hint 18条均1,727.8→17条均1,292.7（−25.2%）；TruFor evidence JSON 16条均11,990.7→8,309.9（−30.7%）；PIM evidence JSON 2条均14,477.5→1条10,902（−24.7%）；LAST CHECK feedback 18条均1,061.9→19条均727.5（−31.5%）；initial user 71 不变；local review hint 146 不变。fast prompt 27,754/sha `7d4bfa117fab7a84` 未变。
- **成本**：investigation input 1,092,677→1,007,542（−7.79%）；visual image tokens 167,064→181,658（+8.74%，与调用/重试/图像投递路径变化有关，需后续复核）；调查生成 25,502→35,292（**+38.39%**）；all input 1,229,062→1,130,727（−8.00%）；all generated 29,029→38,477（**+32.55%**）；synthesis input 136,385→123,185（−9.68%，少1次完成）；elapsed合计 2,089.8→2,435.84s（+16.56%，mean130.61→152.24，max214.735→381.707）；wall 587.163→657.493s（+11.98%）；吞吐 98.10→87.60 图/h（−10.7%）；Prefix cache hit 81.17→82.55%；GPU util mean 96.57→95.93%；GPU mem max 49,092.1MB 同；server startup 47.056→53.09s。
- **独立 synthesis**：A2 15/16 completed（1 skipped_invalid_verdict），完成者与最终裁决/frozen/evidence 一致，未重新决定标签；未发生静默报告/标签改写。

### 6.5 16图门禁逐项结果（自动停止于此）

| 条件 | 结果 |
|---|---|
| 工程稳定：无格式/上下文/校验失败/静默改写/运行失败 | **不通过**：0 failures、silent/label rewrite 0，但 validation_failed 1（024 original，extra final correction failed）且 synthesis skipped 1 |
| 总体正确 ≥12/16 | **不通过**：11/16 |
| 局部正确 ≥8/16 | **不通过**：3/16 |
| 局部 TP ≥5/8 | **不通过**：3/8 |
| 局部 FP ≤3/8 | **不通过**：4/8 |
| 实际定位命中 ≥3/8 | **不通过**：2/8 |
| 真图误报 ≤2/4 | 通过：2/4 |
| 无明显调查退化/异常成本增长 | **不通过**（如实判定）：local Uncertain 2→7、first verdict before local 6→8、feedback turns 18→23、generated tokens +32.55%、max elapsed +77.8%；虽 input −8.0% 提速目标未转化为稳定推理，生成与结案轮次增加 |
| **总门禁** | **失败 → 按 12.24 §八 停止，不补 44/60，不开展 200，不反复改提示词/筛选重跑** |

**结论**：本轮 §14.190 工程清理、测试与提示词去重已完成，但 A2 压缩后的真实 16 图出现明显局部检测/定位和候选采纳退化，并伴随验证失败与推理生成成本上升。依任务约定保留全部结果、分析上述退化样本后停止；§14.191/§14.192 未执行。

## 7. 审核工作台与产物

- 统一审核工作台：`workbench_14190_16.html`（16 个样本/193 个资产，约3.7MB，支持数据集、类别、改善/退化类型、版本筛选；并排展示原图+GT+各版本 suspicious_regions、TruFor 异常/可靠性图、PIM 响应图、候选/测量事实和各版本最终回答）。
- 实验目录 `sft_data/prompt_unification_14190_20261224/`：`REPORT_14190.md`、`pytest_full_14190.log`、`real_compare_config.json`、`real_compare_summary.json`、`analysis/`（`summary_16.json`、`per_image_16.json/.csv`、`cases_16.json`、`gate_16.json`、`degradation_cases_16.json`、`candidate_adoption_16.json`、`message_stats_16.json`、`prompt_compare_before_after.json`、`validation_failures_16.json`、A1/A2 prompt 文本与 diff、`replay_after_14190/`）、`real_compare/A2_16/`（records/traces/perf_calls/run_meta/gpu_samples/logs）、`manifests/`（200/remaining44 清单副本或绝对路径适配版）；脚本 `scripts/analyze_prompt_unification_14190.py`、`scripts/analyze_real_14190.py`、`scripts/analyze_candidates_14190.py`、`scripts/workbench_14190.py`、`scripts/run_stage_14190.py`。
- 历史兼容说明：`12.24.md` 为满足仓库根文档布局规则已原样移到 `docs/development/12.24.md`；A0/A1 历史 §14.189 结果未修改；未合并 main、未 SFT、未改模型权重/专家阈值、未运行新260/千图。

## 8. 最终回答（对应 12.24 十问）

1. **实际删除/合并/替换了哪些重复或矛盾逻辑？** 删除了 `_normalize_measured_tool_status()`、`_local_tool_reported_missing()`、`_LOCAL_MISSING_GENERIC` 和 `_local_closing_gap` 中已测称未测/未调用重复正则（统一由 ValidationPipeline+tracker 判定）；`coverage_issues` 分层为运行期 LAST CHECK 层与客观事实层，运行期不再重复标签/测量/来源判断，客观 finding 派生兼容 coverage 审计/权限记录；删除旧 `JOINT_RULE_10`/`DEEP_REPORT_RULE`/`DEEP_PIM_RULE`/`DEEP_LOCAL_EXPLANATION_RULE`/`TOOL_ACTIONS` 与死 probe/trufor TOOL_MEASURES 条目及未用 `config.SYSTEM_PROMPT` 导入；统一候选阈值单一来源并缩减 EN/CN 政策；修正跨任务互证措辞冲突（PROBE/整图↔局部禁止互证，TruFor/PIM 同区任务允许实际空间支持时互证）和 PROBE 语义边界（高分支持总体 Fake 嫌疑≠证明整图全 AI/不能区分底图与后续编辑）；统一 state note/deep local hint/evidence JSON/synthesis 的重复固定规则。运行时代码净约 −187 行，系统提示 −22.94%。
2. **模型实际收到的规则和证据减少了多少重复内容？** 实际 deep system prompt 44,569→34,343 字符（−22.94%，sha `8270f418…`→`d40d338a…`）；A1→A2 实测 state note 均1,083.2→918.4（−15.2%）、deep local hint 1,727.8→1,292.7（−25.2%）、TruFor evidence JSON 11,990.7→8,309.9（−30.7%）、LAST CHECK 1,061.9→727.5（−31.5%）；fast prompt 27,754/sha `7d4bfa117fab7a84` 严格不变；实际总输入 token −8.00%，但调查生成 token +38.39%、all generated +32.55%、elapsed +16.56%、wall +11.98%（输入长度下降未等比例转化为成本下降，且结案/fb轮次增加）。
3. **是否保留 §14.189 局部检出、定位和主动调查收益？** **没有**。A2 相对 A1 local correct 9→3、TP6→3、loc_hit4→2、bbox IoU .4159→.2096、mask .3251→.1753、both_correct9→3；A1 strong 采纳4/7→A2 1/7，PIM 调用2→1且未帮助检测；first verdict before local 6→8；虽 proactive retest rounds 6→9，但主要转为 Uncertain/反馈增加，未保住 A1 局部收益。
4. **真图误报、局部误报及合理弃权是否改善？** 真图 FP 2/4→2/4 未改善（消除0824 FP 但新增3aac FP、保留51724 authentic FP）；局部 FP 3→4加重；局部 Uncertain 2→7，合理弃权明显变为过度弃权；同时水印/自然结构误报（024/026 original、3aac）增加；没有净改善。
5. **局部专家证据采纳、不同候选独立分析及 PIM 复核是否改善？** 未改善、整体变差：强候选采纳 4/7→1/7（44747、026 edited 强候选被否定直接影响 TP），同时中低可靠证据在 3aac/024 original 被采纳造成新 FP；PIM 调用 2→1且唯一调用例(024 original)仍 validation failed；不同候选/空间事实引用在 024 original 出现“把 disjoint 的 PIM c2 写成与 TruFor c1 交叠”的 region/evidence_candidate_mismatch；836 等强候选被拒虽减少个别 FP 但模型仍给 Uncertain 而非 Not tampered。
6. **客观事实校验和 LAST CHECK 是否仍存在重复、失效或权限矛盾？** 分层/权限核心已统一，但本轮真实运行暴露：① 024 original 的 legacy EvidenceLedger `misattributed_value` 存在合理引用误报（0.7546 是 PROBE 分数且有明确 PROBE 标注，却被判属于候选 c1），并在预算边界 extra final-only 与真实 region/evidence_candidate_mismatch 合并后仍失败 → validation_failed/synthesis skipped，说明校验修复仍有边界误报且失败路径需要后续清理；② LAST CHECK 与 pipeline 派生记录并存但运行期已不再重复客观判断（coverage_review 记录由 pipeline finding 派生，旧接口保留读取）；③ feedback 轮次23、repeated same-evidence 3、merged6 表明反馈合并/去重仍有优化空间；④ 无 silent report/label rewrite，权限与 final-only 计数无越界；⑤ 部分旧测试已同步测试新契约，仍保留 legacy 兼容字段待清理。
7. **16图、60图和200图的改善方向是否一致？** 60/200 未执行（16图门禁失败，按约定停止），不能比较；已有历史 §14.187 60 基线与本轮 A2 16 图出现相反退化趋势，不能外推。
8. **A0、A1、A2 中哪个最适合作为下一版正式基线？** 在本轮 A2 16图验证未通过情况下，**A1（d1d347cf，§14.188+§14.189）仍是更合适的候选运行基线**（保留局部检出/定位/主动调查收益）；A0 为正式 main 稳定基线；A2 工程清理和提示压缩需返工/评审，不能作为下一版基线。若要正式合并/定基线仍需修复 A2 退化并重新验证。
9. **哪些问题仍值得工程修复，哪些应留给 SFT？** 工程后续优先：A2 提示压缩导致候选采纳/局部决策原则不稳（应定位是结构压缩/PROBE/候选规则强调丢失还是模型敏感性，修复后小规模验证）；EvidenceLedger `misattributed_value` 误报；validation failure synthesis skipped 路径与失败反馈；过度 Uncertain/反馈合并去重/LAST CHECK 轮次；旧兼容字段/legacy helper/regex 清理（AX-10/11）；提示词/系统提示仍可进一步模块化但勿再盲目大删。留给 SFT/模型策略：视觉误报（51724 authentic 镜片反射）、水印/自然结构解释（024/026 original、0824）、弱/强候选校准与合理弃权、局部专家证据采纳策略（44747/67476/026 edited）、PIM 融合与多区域判断、XY/YX/新数据；不要用硬规则改标签或用规则替代模型采纳策略。
10. **是否建议合并 main，并进入正式 SFT 数据准备阶段？** **不建议**。A2 16图门禁多项失败且出现 validation failure，不能合并 main，也不进入 SFT 数据准备；按 12.24 要求停止在 16 图、保留 A0/A1/A2 独立版本和复现入口，等待用户审核后再决定返工/回退/进入提示词清理或 SFT。
