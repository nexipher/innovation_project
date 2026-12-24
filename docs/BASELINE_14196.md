# BASELINE_14196 — §14.196 正式工程基线

- **冻结日期**：2026-12-24（§14.196）
- **基线提交**：以 annotated tag `baseline-14.196` 指向的最终 main 提交为准（合并提交 `71f71ee36af5d21427757c5867a3161dae80113f`；其后的文档/基线提交仅包含文档与 `sft_data/baseline_14196_20261224/` 紧凑验证摘要，不改变运行时代码）。
- **运行时代码**：与 §14.191 hotfix2 提交 `7fc5e05b` 完全一致；相对合并前 main `fbe1c65b` 的运行时差异见下文第 1 节。
- **用途**：固定下一阶段 §14.197 快判/深判优化、§14.198 原 60/跨域 80 回归及后续综合评测的正式 main 基线。本基线未调整任何快判/深判鉴伪策略、阈值、专家配置或系统提示策略。

## 1. Git 版本与恢复方式

| 项目 | 提交 |
|---|---|
| 合并前 main | `fbe1c65b`（§14.187 文档/基线提交；main 自 §14.188 起无独立修改） |
| 合并前实验分支 `codex/deep-a1-validation-fix` | `8abc1d954955ea17de023f789d5c7c87c7ad9bd8` |
| 最后实际修改运行时代码的提交（§14.191 hotfix2） | `7fc5e05b` |
| 运行时代码关键纳入提交 | `7cabd4cb`（§14.188 统一调查态接入）、`d1d347cf`（§14.189 客观验证与结案）、`9b9f8227`（§14.191 数值归属/双口径统计）、`7fc5e05b`（hotfix2 实测概率不误判为阈值角色） |
| 非快进合并提交 | `71f71ee36af5d21427757c5867a3161dae80113f`（父提交 `fbe1c65b` + `8abc1d95`，保留全部分支历史） |
| 最终文档/基线提交 | 合并提交之后的 docs 提交（记录计划/问题清单/基线/操作日志与紧凑验证摘要）；`baseline-14.196` 指向该提交 |
| §14.195 离线分析资产 | 已在 `8abc1d95` 之前提交入 main，随合并在 main 中保留 |

**准确恢复基线**：

```bash
git fetch origin --tags
git checkout baseline-14.196
# 或固定提交：
git checkout 71f71ee36af5d21427757c5867a3161dae80113f   # 合并后的运行时代码快照
git diff 7fc5e05b..71f71ee3 -- state_machine utils mllm experts config.py main.py   # 应为空
```

- 运行时代码检查：`git diff 7fc5e05b..8abc1d95 -- state_machine utils mllm experts config.py main.py` 为空；`71f71ee3` 的运行时树与分支树一致。
- 相对 `fbe1c65b` 的运行时改动文件仅：`state_machine/{abstention_reasons,controller,final_status,investigation_audit,investigation_state,synthesis_report,validation_pipeline}.py`、`utils/{coverage,eval_metrics,evidence_ledger}.py`。
- `utils/eval_metrics.py` 仅作离线双口径统计工具，运行期控制器/模型/专家均不导入；实际运行期变化集中在 `state_machine/` 与 `utils/coverage.py`、`utils/evidence_ledger.py`。
- 与 main 保持完全一致、未被修改的文件：`mllm/message_builder.py`、`mllm/legacy_fast_policy.py`、`config.py`、`state_machine/candidate_policy.py`、`state_machine/evidence_tokenizer.py`、`state_machine/spatial_relations.py`、`experts/trufor.py`、`experts/pim.py`、`experts/capabilities.py`、`main.py`。
- §14.190（`f6fabbe2`）不是本分支祖先，其提示词/调查实验改动未纳入；未纳入强制 PIM、最低专家调用、新阈值、证据采纳规则、专家融合、视觉反证、Thinking、LoRA、SFT。

## 2. 模型与专家版本

| 角色 | 标识/权重 | 说明 |
|---|---|---|
| MLLM | `Qwen/Qwen3-VL-8B-Instruct`，revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b` | BF16；Instruct 非 Thinking；不加载 LoRA/SFT 权重 |
| PROBE | `/root/autodl-tmp/third_party/probe/DINOv2_best_model_step_34999.pth` | SHA-256 `c8caa9bad54c029e4d22e1909c4673e46a239d8419a986e0ab461d423a450156`；仅视觉探针，不计入局部专家测量统计 |
| TruFor | 权重 SHA-256 `ac1d90e329a72e0d66e8665e123a19e94bfae3209c3ef8a4f9ca3b91578c7844` | recipe `trufor-v1`；历史实验标识 `trufor_ph3` |
| PIM | 权重 SHA-256 `ee57e86d542f85552f628207c5a3ebc6c723aba30d693d68551ac7bf0a5b6882` | recipe `pim-v1` |
| 注册工具池 | `probe`、`trufor`、`pim` | CAT-Net、DTD 等第四专家未注册/未启用 |

专家缓存按“实际输入 BGR 字节 + 权重 SHA + recipe”键控；缓存命中只代表离线可复算，不等于模型在该轨迹中实际调用过专家。

## 3. 快判（fast）配置

- 策略版本：`HALTING_POLICY="v3"`；与合并前 main 相比无策略/阈值/提示词文本改动。
- 默认值：`FIRST LOOK=false`、`fast_first_look=false`、`fast_real_guard=false`、`last_check=false`、`candidate_exclusion=false`（`request_mode=="deep"` 时 deep 默认 `last_check`/`candidate_exclusion` 为 true；正式 deep 配置显式 `last_check=True`、`candidate_exclusion=True`）。
- 运行时变化（相对原 main，仅工程协议/状态一致性）：共享 `_state_note` 显式区分 Measured/Unmeasured/Unavailable 及权限/预算（模型可见的实际测量状态纠错）；正式裁决常开客观事实校验（`controller.py:5619`，`entry="fast_formal_verdict"`）；校验候选管理、原始报告逐字保护与失败状态记录；不改变 FIRST LOOK/LAST CHECK 鉴伪语义或专家调用策略。
- 预算与轮次：`MAX_MODEL_TURNS=6`、`MAX_EXPERT_CALLS=5`；实际调用按工具权限与模型自主决定。
- 生成参数：fast `max_new_tokens=1024`；正式评测 greedy / `temperature=0` / `do_sample=false`；BF16；非 Thinking。
- 提示词 hash（模板 `build_forensic_prompt(["probe","trufor","pim"], request_mode="fast")`）：系统提示 27,754 字符，SHA-256 前 16 位 `7d4bfa117fab7a84`；初始 user task 66 字符，SHA-16 `fcc1d57126eb6a80`。合并前后未变。
- 运行配置：
  - 原始串行：Transformers 后端串行，`default_serial` / concurrency 1。
  - 已验证批量：`fast_batch_c6`（batch 并发 6，shared batch；历史 §14.158 fast_batch_c6 B 为 53/60）。
  - 当前正式基线尚无在完全一致代码上重跑的 fast 成绩；引用历史快判参考时必须标注旧版本与差异（见第 6 节）。

## 4. 深判（deep）配置

- 策略版本：`HALTING_POLICY="v3"`；`MAX_MODEL_TURNS=6`、`MAX_EXPERT_CALLS=5`。
- 已纳入能力：
  - **InvestigationTracker**（§14.188）：每会话独立状态、实际工具执行事件更新、成功测量/失败/重复/未执行/不可用/预算受限区分，Unmeasured/Measured/Unavailable 与最终 Uncertain 分离，状态快照与离线审计一致，最终冻结态与证据链一致。
  - **客观事实校验与统一结案**（§14.189+）：独立于 LAST CHECK 开关且不受语义复核去重影响；覆盖正常裁决、LAST CHECK 重交、证据纠正、forced conclusion、extra final-only、emergency 等路径；检查测量声明、工具状态、证据归属、候选引用、最终标签、局部 Tampered 与总体 Fake 一致性；按剩余预算合并反馈；必要时使用已实现的单次 extra final-only；不静默修改模型标签；未通过时保留原始输出并记录失败。
  - **纠正采纳与报告原文保护**：纠正结果须通过协议/格式/标签/事实校验才可采纳，无效纠正不得覆盖先前有效裁决；保留原始 report/reason/verdict 与审计，消除报告前缀静默添加和工具状态静默改写；独立 synthesis 不得改变既有裁决。
  - **数值归属与引用**（§14.191+hotfix2）：区分实际测量值与规则阈值、图级分数/区域响应/可靠性/面积比例、TruFor/PIM 归属、候选区域归属、bbox/候选 ID/阈值/实测值；实测概率不再误判为阈值角色。
  - **失败与统计**（§2.5）：`final_status`（`final_status_14191/1`）与 `eval_metrics`（`dual_metrics_14191/1`）区分正常有效裁决、模型主动 Uncertain、未决、工具失败、格式失败、引用校验失败、标签校验失败、预算耗尽、超时/推理失败、强制结案/额外纠正；raw 与 system_formally_valid 同分母，不排除失败，不制造提升。
  - 保留既有 LAST CHECK 鉴伪语义、MLLM 自主调用与最终决策权限；未新增人工证据采纳门槛。
- 最终裁决/report：独立 synthesis 保持既有裁决；正式运行 synthesis `max_new_tokens=1024`，调查轮 `max_new_tokens=2048`；`do_sample=false` / greedy。
- 系统提示 hash（模板 `build_forensic_prompt(["probe","trufor","pim"], request_mode="deep")`）：44,569 字符，SHA-16 `8270f418371e3fea`；初始 user task 71 字符，SHA-16 `a5ea475da695c1f0`；独立 synthesis prompt 1,865 字符，SHA-16 `aad42ae1eeb5f3dd`。轨迹 A1/B1 系统提示与当前构建一致（44,569 / `8270f418371e3fea`）。合并前后无策略文本变化。
- 推理环境（正式 60/80 历史运行）：
  - vLLM `0.35.0` HTTP 后端，`concurrency=4`；`--enable-prefix-caching` 开；Batch Invariance 开；`--attention-backend FLASH_ATTN`；`max_model_len=65536`；`--gpu-memory-utilization 0.78`；`--max-num-seqs 4`；`--max-num-batched-tokens 8192`；`--limit-mm-per-prompt {"image":16}`；`--mm-processor-cache-gb 4.0`；`seed=0`；`--dtype bfloat16`；kv_cache_dtype 默认 auto；`enforce_eager=false`。
  - 历史运行时 profile 对照：A = Transformers 串行；C = vLLM c4、prefix 开、BI 关；D = vLLM c4、prefix 开、BI 开。正式 A0/A1/B0/B1 的 60/80 成绩为 D 配置（vLLM c4，prefix on，BI on）。

## 5. 数据处理与评测口径

- 图像统一：历史匿名化输入采用 JPEG quality 95（subsampling 2）；`eval30` 标准化细节为最长边 ≤2048、总像素 ≤2,359,296，仅下采样使用 LANCZOS，重编码 JPEG q95/subsampling 2，mask 最近邻；eval30 中 14 张发生缩放、16 张未变。
- 匿名路径：模型/专家输入采用匿名 evidence 路径，不暴露 edited/original/authentic、生成器名或样本标签。
- GT/mask 隔离：GT 与 mask 仅在线下评分时按 `sample_id` 关联，不传入模型或专家；专家缓存键使用实际输入 BGR 字节 + 权重 SHA + recipe。
- 正式指标：
  - 总体准确率 = 正确 / n；Uncertain 与错误均不计正确，弃权单列；系统失败单独追踪，不与主动弃权混同；失败不排除出分母。
  - 局部：TP = 编辑图判定 Fake 且定位 IoU 达阈；FP = 未编辑图判 Fake；FN = 编辑图未正确判 Fake（含 Uncertain/系统失败）；Precision = TP/(TP+FP)，Recall = TP/edited_n，F1 按二者调和；`local_correct = (TP+TN)/n`（Uncertain 单列）；IoU 分母为全部 edited 图（缺失/失败记 0）；loc_hit = bbox IoU ≥0.1；both_correct = 总体与局部均正确。
  - raw 与 formally valid 同分母、同口径。

**可复用清单/路径**：

- 原 60 图正式清单与结果：`sft_data/original_image_context_14185_20261223/`（`analysis/full60_summary.json`、`config_14185.json` 等清单/配置）。
- 跨域 80 图清单/结果：`sft_data/deep_a1_validation_fix_14191_20261224/cross_domain80/`（`analysis/summary.json`、`cumulative_stats.json` 等）。
- §14.191/192/193 A1-Fix 60 图：`sft_data/deep_a1_validation_fix_14191_20261224/final_stats_14192_14193.json` 等。
- §14.195 专家离线数据/清单：`sft_data/expert_evidence_calibration_14195_20261224/`（`data_manifest.csv/json`、`REPORT_14195.md`、`CASE_REVIEW_14195.md` 等）。
- 本基线紧凑验证记录：`sft_data/baseline_14196_20261224/`（pytest 文本、离线回放 summary JSON），不含大体积原始数据/权重/日志。

## 6. 性能记录（历史真实运行，不补造）

以下均为 deep 正式记录；60 图为 A0/A1Fix，80 图为 B0/B1 的 primary76（附 all80）。A1Fix/B1 存在版本注记，引用时须保留。

### 6.1 原 60 图（deep）

| 指标 | A0（原 main 参考，runtime `fbe1c65b`） | A1Fix（`9b9f8227` 首跑；离线回放证明与 hotfix2 60 图 0 差异） |
|---|---:|---:|
| 总体准确率 | 50/60 = 0.8333 | 51/60 = 0.8500 |
| 总体错误 / 弃权 | 5 / 5 | 4 / 5 |
| 真实图误报 | 3/24 | 3/24 |
| 局部正确率 | 38/60 = 0.6333 | 36/60 = 0.6000 |
| 局部 TP / FP / FN / Uncertain | 9 / 2 / 9 / 18 | 13 / 5 / 5 / 15（编辑1/未编辑14） |
| 局部 P / R / F1 | 0.8182 / 0.5000 / 0.6207 | 0.7222 / 0.7222 / 0.7222 |
| bbox IoU / mask IoU | 0.3765 / 0.3271 | 0.4750 / 0.4047 |
| both_correct / loc_hit | 36 / 9 | 34 / 11 |
| 平均专家调用 | 124 / 60 = 2.0667 | 121 / 60 = 2.0167 |
| PIM 调用 | 8（LAST CHECK 6、post_auto 2） | 6（LAST CHECK 2、post_auto 3、proactive 1） |
| 平均模型轮次 | 4.65 | 4.1833 |
| 运行失败 / 校验失败 | 0 / 0 | 0 / 0 |
| synthesis 完成 | 60/60 | 60/60 |
| 输入 / 生成 tokens | 4,790,606 / 108,116（attempts 281） | 4,180,041 / 97,206（attempts 257） |
| 耗时 | 总 8875.173 s，均 147.9196 s；wall 2402.214 s；吞吐 89.92 图/h | 总 7810.654 s，均 130.1776 s；wall 2194.034 s；吞吐 98.45 图/h |

- A0 环境：vLLM 0.35.0 c4 prefix on BI on（profile D），BF16；A1Fix 同环境。A1Fix 首跑在 hotfix2 前（`9b9f8227`），但离线重放确认 hotfix2 未改变 60 图任何结果；当前运行时为 `7fc5e05b`（与 `9b9f8227` 运行时差异仅 hotfix2 数值归属修复）。
- A1 另有工具统计：first_tools probe 56 / trufor 4；local before verdict 31；only-probe 29；proactive 28 calls / 27 samples；LAST CHECK feedback 67 / checks 77 / retest 30；format retries 6；protocol/validation failures 0；label_right_loc_wrong 2。

### 6.2 跨域 80 图（deep；B0 与 B1 的 primary76 正式口径，all80 补充）

| 指标 | B0 main（runtime `fbe1c65b`） | B1 A1Fix（`9b9f8227` + `7fc5e05b` 混合；离线证明其余样本不受 hotfix2 影响） |
|---|---:|---:|
| 总体准确率 | 40/76 = 0.5263（all80 40/80 = 0.5000） | 43/76 = 0.5658（all80 43/80 = 0.5375） |
| 总体弃权 | primary 4（all80 5） | primary 2（all80 2） |
| 真实图误报 | 0 | 0 |
| 局部正确率 | 37/76 = 0.4868（all80 37/80 = 0.4625） | 36/76 = 0.4737（all80 36/80 = 0.4500） |
| 局部 TP / FP / FN / Uncertain | 11 / 0 / 35 / 11（all80 FP2、UNC13） | 10 / 0 / 36 / 11（all80 FP1、UNC12） |
| 局部 P / R / F1 | 1.0000 / 0.2391 / 0.3859（all80 F1 0.3728） | 1.0000 / 0.2174 / 0.3572（all80 F1 0.3509） |
| bbox IoU / mask IoU | 0.1432 / 0.1200 | 0.1262 / 0.1124 |
| both_correct / loc_hit | 33 / 9 | 33 / 9 |
| 平均专家调用 | 154 / 76 = 2.0263 | 153 / 76 = 2.0132 |
| PIM 调用 | 2（LAST CHECK 2） | 3（post_auto 2、LAST CHECK 1） |
| 平均模型轮次 | 4.8289 | 4.6053 |
| accepted / pass / pass_after / sys failure / synthesis | 76 / 74 / 2 / 0 / 76 | 76 / 75 / 1 / 0 / 76 |
| 输入 / 生成 tokens | 6,236,311 / 147,267（attempts 376，retries 9） | 5,919,023 / 126,667（attempts 357，retries 7） |
| 耗时 | 总 11369.531 s，均 149.599 s | 总 10061.743 s，均 132.391 s |

- 两臂均在 vLLM 0.35.0、c4、prefix on、BI on（profile D）运行；B1 的 1002 retest 与 eval30 使用 hotfix2，离线验证确认其余样本不受影响。all80 指标用于完整性核对，正式主表为 primary76。

### 6.3 快判（fast）当前基线状态与历史参考（不可冒充当前基线）

- **当前 `baseline-14.196` 尚无完全一致代码上的 fast 真实重跑结果**；§14.198 将开展 fast/deep 配对回归。下两行仅为历史参考，均早于 §14.188/§14.189，且当时无局部 TP/FP/FN、bbox IoU 等局部指标，**不得**作为当前基线成绩引用：
  - §14.133 fast 60 图 Base（提交 `4c6fb46b` / runtime `27a5afff`）：总体 52/60 = 0.8667，错误 6，主动弃权 2，真实图误报 4/24，假图漏检 3，平均专家调用 1.55，平均耗时 20.71 s。
  - §14.158 fast A serial（同旧版系）：51/60 = 0.8500；fast_batch_c6 B：53/60 = 0.8833。
- 当前 fast 相对原 main 的运行时差异已在第 3 节列明（状态注记、客观验证、候选/报告保护、失败统计），真实行为影响需 §14.198 实测确认。

### 6.4 §14.195 专家离线分析与 Agent 成绩分离记录

- §14.195 为对 340 张唯一图（336 有效监督样本：编辑 124、未编辑 212 = 真实 129 + 纯生成 83；CORD 4 观察排除）的专家证据/阈值/双专家/MLLM 采纳离线分析，**不是**当前 Agent 的新检测评测。专家缓存 340/340 完整，有效 mask 124/124，TruFor/PIM 元数据 SHA 与权重匹配 340/340；原始组件 TruFor 8878、PIM 1483、空间候选对 44543。
- 当前主要 Agent 检测成绩仅对应 §14.195 登记的 136 条主轨迹（A1Fix 60 + B1 primary 76），与上表 60/80 对应；离线 336 样本上的阈值/规则对照须与 Agent 分数严格分开（详见 `REPORT_14195.md` 及 `§十二` 补充口径）。

## 7. 已知局限与注意事项

- 60/80 为开发/历史基准，已多轮使用，不能代表独立泛化；跨域 80 仅 76 主样本且局部召回低（~0.22–0.24）。
- A1Fix/B1 轨迹含版本注记（60：`9b9f8227` 首跑 + 离线证明 hotfix2 无差异；80：混合 `9b9f8227`/`7fc5e05b` + 离线证明）。当前运行时以 `7fc5e05b` 为准。
- 历史评测原始 records/traces/GT/专家测量值保持不变；离线回放仅新增只读摘要输出，未重写历史文件。
- §14.195 统计为观察/相关性分析：相关性受候选面积/数量不均衡影响，不能证明可靠性独立因果贡献；专家/阈值规则不得直接固化为运行时标签规则。
- 当前没有 fast 在当前版本上的实测成绩；fast 真实行为变化未验证，是 §14.198 的必测项。
- 历史路径匿名化问题及旧版残留问题见 `KNOWN_ISSUES.md`；复杂自然语言数值归属/引用边界、旧兼容分支清理等仍在本基线中保留边界，见 `KNOWN_ISSUES.md §BC` 与 `CONTROLLER_AUDIT.md §19`。
