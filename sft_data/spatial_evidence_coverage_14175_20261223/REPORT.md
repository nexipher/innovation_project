# §14.175 跨专家空间包含关系计算、证据投递与真实深判对照报告

日期：2026-12-23（CST）  
工作分支：`codex/spatial-evidence-coverage`（基于 `origin/main` `78aa8c01`，暂未合并 main）  
范围：仅修复 TruFor/PIM 跨专家实际响应掩码空间关系计算、表达、证据投递与相关引用/审计/synthesis 一致性；不修改鉴伪策略、专家池、阈值、首调/PIM 复核策略、LAST CHECK 其他逻辑、调查阶段、模型权重与推理配置；未接新专家、未 SFT、未开展完整 80/260/2000 图评测。

## 1. 结果摘要（先给结论）

- **工程修复已完成**：在原候选生成、原 `MERGE_IOU=0.20` 一对一合并、排序/数量限制和稳定候选 ID 全部不变的前提下，新增独立的实际响应掩码空间关系（Mask IoU、双向覆盖率、面积/面积占比、双方掩码内响应与 TruFor 同区可靠性、bbox 与 mask 统计分离、多对一关系保留），并集中管理阈值与分类。
- **离线回放通过**：80/80 样本规范化兼容性检查全部通过（step1 生成/step2 合并/反序 PIM→TruFor 与旧逻辑一致；80/80 历史 step1 候选与历史 trace 一致，5/5 历史双专家 step2 候选与历史 trace 一致）。共得到 **353 对**跨专家实际掩码关系：disjoint 244、containment 41、partial_overlap 20、weak_overlap 11、overlap 37；按样本计数（同一样本可含多类型）：disjoint 69、containment 28、partial_overlap 16、weak_overlap 10、overlap 26。16 个代表案例热图与逐项证据已保存。
- **FFHQ 21781 空间事实表达错误已解决**：修复前实际 PIM c4 与 TruFor c1/c2/c3 为包含关系（mask IoU 0.040/0.032/0.018、TruFor 被 PIM 覆盖 100%、PIM 在 TruFor 实际掩码内均值 0.884/0.906/0.829、高响应占比 100%），但旧投递写成“没有记录到同区 mask 交叠”“不能写成同区共同支持”，并把 c4 称为“在其他位置/不同区”；修复后投递为 `containment/pim_contains_trufor`、双向覆盖率、实际掩码内响应/可靠性、`merged_by_existing_rule=false`，明确“空间包含只作为补充证据，不能写成已合并或相同编辑事实确认”，并说明大范围可能来自完整对象或背景/弥散/低特异性。
- **真实深判对照（A0=main §14.174，A1=§14.175）**：见第 5–8 节（实际数字与逐图分析以该节为准）；A0/A1 使用同一批标准输入、同一 Qwen3-VL-8B-Instruct、共享真实专家缓存/probe cache 与相同 `deep_vllm_d`（并发 4、Prefix Cache on、Batch Invariance on）配置；自主调用/结案未强制。
- **工程验证**：新增 11 项专项测试（`tests/test_spatial_evidence_coverage_14175.py`）通过；全量回归见第 10 节。

## 2. 空间关系计算与分类

### 2.1 计算口径（`state_machine/spatial_relations.py`、`state_machine/candidate_regions.py`）
- 保留 `build_candidates()` 原有行为；新增 `build_candidates_with_spatial()` 在原合并/排序/截断后、且原始组件仍可访问时，基于标准化输入坐标系中 TruFor/PIM 的原始响应掩码（map ≥ 0.5 的连通组件掩码）计算所有已投递候选（含上一轮历史候选）的跨专家配对关系。
- 每对关系包含：`mask_basis="actual_response_mask"`、`spatial_relation`/`relation_type`/`containment`、`merged_by_existing_rule`/`merged_candidate_id`、`mask_iou=|A∩B|/|A∪B|`、`trufor_covered_by_pim=|A∩B|/|A|`、`pim_covered_by_trufor=|A∩B|/|B|`、双方实际掩码面积与占全图比例、bbox 归一化框与 bbox 面积占比、`pim_in_trufor_mask`（平均/峰值响应、高响应像素占比/数量、TruFor 同区可靠性均值及来源）、`trufor_in_pim_mask`（平均/峰值/高响应占比/可靠性）。
- 另单独保留 `bbox_response_stats`（`pim_in_trufor_bbox`/`trufor_in_pim_bbox` 及其响应/可靠性）并明确标注 `region_basis="bbox"`；bbox 统计与 actual-mask 统计分别计算，不能由 bbox 统计推断实际掩码包含关系。无实际掩码时标记 `mask_relation_available=false`、`spatial_relation=None`、`mask_relation_status="bbox_region_statistics_only"`，不推断包含关系。
- 多对一/一对多：以所有已投递候选（包括仅在上一轮历史中仍在使用的候选，如 21781 的 c3）与原始组件配对计算，不因 top-N 截断或一对一合并丢失 c1/c2/c3–c4 三组关系；对同一当前候选的多个同类型关系在模型提示中聚合展示，保留每个 peer 候选 ID 与关键数值，避免大段重复。

### 2.2 阈值与分类（集中管理）
`SPATIAL_RELATION_THRESHOLDS = {"overlap_mask_iou": 0.20, "containment_coverage": 0.80, "partial_overlap_coverage": 0.20}`。阈值仅描述关系，不直接决定标签：
1. `disjoint`：实际掩码无交集；
2. `overlap`：mask IoU ≥ 0.20（沿用现有同区合并阈值；是否合并仍由原合并规则独立决定）；
3. `containment`：mask IoU < 0.20 且至少一方向覆盖率 ≥ 0.80，并给出 `containment` 方向（`pim_contains_trufor` / `trufor_contains_pim`）；
4. `partial_overlap`：未达到 overlap/containment，但至少一方向覆盖率 ≥ 0.20；
5. `weak_overlap`：有少量交集但双向覆盖率均 < 0.20。

### 2.3 21781 实测数值（实际掩码 vs bbox）

| TruFor 候选 | PIM 候选 | 关系 | mask IoU | TruFor被PIM覆盖 | PIM被TruFor覆盖 | PIM在TruFor实际掩码 mean/peak/high% | PIM在TruFor bbox mean/peak/high% | TruFor可靠性(实际掩码均值) | merged |
|---|---|---|---|---:|---:|---|---|---|
| c1 | c4 | containment/pim_contains_trufor | 0.040226 | 1.0 | 0.040226 | 0.884316 / 0.929412 / 100% | 0.881112 / 0.929412 / 100% | 0.679388 | false |
| c2 | c4 | containment/pim_contains_trufor | 0.031732 | 1.0 | 0.031732 | 0.905513 / 0.921569 / 100% | 0.903047 / 0.921569 / 100% | 0.666646 | false |
| c3 | c4 | containment/pim_contains_trufor | 0.017772 | 1.0 | 0.017772 | 0.829430 / 0.874510 / 100% | 0.832412 / 0.882353 / 100% | 0.620480 | false |

- c1/c2/c3 实际掩码面积分别为 3230/2548/1427 像素（占全图约 0.68%/0.53%/0.30%）；PIM c4 实际掩码面积 80297 像素（占全图约 16.8%），其 bbox `[95,261,609,743]` 面积占全图约 24.8%；c4 是单一较大候选覆盖三个小候选，三组关系均保留。
- 修复前旧提示：“当前候选没有记录到与该候选的同区 mask 交叠，不能写成同区共同支持”，并称“PIM 在其他位置发现的独立候选：c4；它们与请求区域/此前候选不同区”；修复后提示改为实际包含关系、覆盖率、实际掩码响应/可靠性、`merged_by_existing_rule=false`、不能等同已合并/同一编辑事实确认，同时保留 legacy `same_region_support=false` 语义说明。完整前后对照见 `offline_replay/ffhq21781_before_after.json` 与 `offline_replay/ffhq21781_relations.csv`。

## 3. 证据投递语义、兼容性与模块同步

- **`controller.py`**：
  - `_pim_region_check` 的请求区/此前候选区报告保留 bbox 统计和 legacy `same_region_support` 布尔值；新增 `region_basis="bbox"`、`mask_relation_available`、`spatial_relation`/`containment`/`mask_iou`/双向覆盖率/`merged_by_existing_rule`、`actual_mask_response`（实际掩码统计）与 `bbox_response_stats`；`same_region_support=false` 明确解释为“未按现有合并规则合并为同一候选”，不等于无响应/无空间关联。
  - `independent_candidates` 保持 legacy 列表兼容，新增 `independent_candidate_details` 携带实际掩码关系；对包含/重合的 PIM 自有候选不再写成“在其他位置/不同区或无关”，只有真正 `disjoint` 才标为不同区独立热点，仅有 bbox 统计时明确不推断掩码关系。深度局部提示同时适用于 TruFor→PIM 与 PIM→TruFor 两种顺序。
  - 深度/快速局部证据提示包含实际计算出的结构化关系文本和 bbox/mask 口径对照；明确空间包含是补充证据、不能等同同区已合并或同一编辑事实确认，需结合范围/原图/可靠性判断，大范围可能来自完整对象或背景/弥散/低特异性。
  - 原有引用检查增加“允许实际掩码 `overlap`/`containment` 且证据 ID/候选归属匹配”的放行分支；`disjoint`/`partial_overlap`/`weak_overlap`/无关系仍不接受虚假同区共同支持声明；未新增独立结案检查、强制补测或标签修改规则。
- **`evidence_tokenizer.py`**：模型可见 token 保留 `pim_region_check` 新字段；新增顶层 `candidate_spatial_relations`、`candidate_spatial_relation_basis`、`candidate_spatial_relation_thresholds` 及口径说明；候选 `spatial_relations` 引用同步展示。
- **`utils/evidence_ledger.py`**：登记空间关系数值字段（覆盖率、mask IoU、面积、双向掩码内响应/可靠性、bbox 统计）到正确专家/候选作用域，支持模型/引用 checker 引用已登记的覆盖率与实际掩码响应；保持旧字段兼容。
- **`spatial_evidence_audit.py` / `investigation_audit.py` / `investigation_state.py`**：只读审计/状态同步输出实际掩码关系、类型计数、候选 compact refs、PIM 调用/复核记录，以及 independent 候选关系语义；旧审计字段保留。
- **`synthesis_report.py`**：自然语言摘要按实际掩码空间关系复述（包含/重合/部分/弱/分离）、区分“空间包含”与“已合并”，不再把 legacy false 或 independent 列表说成 PIM 未复现/其他区域无关；写作检查提示准确复述实际空间事实、不额外推断。
- 同一会话新增专家证据后，候选空间关系与 token/audit/synthesis 均按最新链更新（反向顺序 PIM 先→TruFor 后单元测试覆盖）。

## 4. 第一阶段离线回放结果

- 复用 §14.173/§14.171/§14.169/§14.141 既有缓存与历史真实 trace，不运行模型/专家前向。
- **80 图扫描（`offline_replay/all80_spatial_scan.csv`, `all80_spatial_summary.json`）**：80/80 `step1_vs_legacy`、`step2_vs_legacy`、`reverse_vs_legacy` 等价 true；80/80 历史 step1 候选等价；5/5 有双专家历史的 step2 候选等价；历史 trace 覆盖 80/80。共 353 对关系：disjoint 244、containment 41、partial_overlap 20、weak_overlap 11、overlap 37；含各关系类型的样本数：disjoint 69、containment 28、partial_overlap 16、weak_overlap 10、overlap 26（同一样本可多类型）。候选数量/排序/稳定 ID/合并结果均与旧逻辑一致，分离/全图弥散关系不被描述为同区印证。
- **16 代表案例（`offline_replay/selected_cases_summary.csv`, `cases/*.json`, `heatmaps/*.jpg`）**：覆盖大候选包含多个小候选（21781 三组 containment）、已合并/接近重叠（41624、COVERAGE dafe…）、部分重合（39674、5756…）、明显分离（DocTamper 1002…）、真实未编辑/大面积/自然结构高响应（COVERAGE 1fee…、FFHQ 9b01…、WildReceipt e84a…）、历史单专家、PIM/TruFor 两种顺序等。16/16 的 `legacy_equivalent=true`、候选顺序一致；所有样本（其中 21781 及历史双专家均）新提示含空间关系事实，不把 disjoint 写成同区相互支持。

| sample_id | 数据集 / 来源 | 真值局部 | 历史局部调用 | 实际掩码关系类型 | step2 候选顺序 | legacy 等价 |
|---|---|---|---|---|---|---|
| d65c4d2827e6735fec67 | FFHQ-FM-Diffusion / ffhq/21781 | Tampered | pim\|trufor | containment×3 | c4,c1,c2 | true |
| 1a4ee05b9cc22fbf8fff | FFHQ-FM-GAN / ffhq/41624 | Tampered | pim\|trufor | overlap, disjoint×2 | c1,c2,c3 | true |
| 784c2b3d6420bf6a386a | FFHQ-FM-GAN / ffhq/9442 | Tampered | trufor | overlap, weak_overlap, disjoint | c1,c2,c3 | true |
| 26d2a7d1e34b48afe9fc | FFHQ-FM-GAN / ffhq/39674 | Tampered | trufor | overlap, partial_overlap, disjoint×4 | c1,c4,c2 | true |
| 7a272a2256dbb7023fdc | AIForge-Doc-v2 / WildReceipt b1fe | Tampered | trufor | overlap, containment, disjoint×4 | c1,c4,c2 | true |
| 3c8f31eb3b9336ae10e0 | AIForge-Doc-v2 / SROIE 5753 | Tampered | trufor | partial_overlap, disjoint×5 | c4,c1,c5 | true |
| 1dcc59f630a123e8cc3a | FakeFlickr / 4080351447 | Not tampered | pim\|trufor | overlap, disjoint×2 | c1,c2,c3 | true |
| 1002b0012ba52394e29a | DocTamper / Testing_000026549 | Tampered | pim\|trufor | disjoint×6 | c4,c5,c1 | true |
| bb29d2110f918ca9a06d | AIForge-Doc-v2 / WildReceipt | Not tampered | pim\|trufor | partial_overlap, disjoint×5 | c4,c5,c1 | true |
| 560c77d0b100b6242463 | FakeFlickr / 4451504790 | Not tampered | trufor | weak_overlap, disjoint | c2,c3,c1 | true |
| a0ed14a375e5ab35ca6a | FakeFlickr / 2463394631 | Not tampered | trufor | containment, disjoint×2 | c4,c1,c2 | true |
| dafe4755258675806829 | COVERAGE / 6 | Not tampered | trufor | overlap, disjoint×2 | c1,c2,c3 | true |
| 9b01b82a9ae23a2dae71 | FFHQ-FM-Diffusion / ffhq/1373 | Not tampered | trufor | overlap, containment, disjoint | c1,c2,c3 | true |
| 1feeab705e89f06968c9 | COVERAGE / 91 | Not tampered | trufor | disjoint×3 | c1,c4,c2 | true |
| 5756d305c231a1ebd53b | FFHQ-FM-GAN / ffhq/6143 | Not tampered | trufor | partial_overlap, disjoint×2 | c4,c1,c2 | true |
| e84a05f71de3d35bdc8e | AIForge-Doc-v2 / WildReceipt | Not tampered | trufor | containment×3 | c4,c1,c2 | true |

- 21781 修复前后证据展示、关系 CSV 与三面板热图（TruFor anomaly/reliability + PIM response + 候选框，历史 c3 以 cyan relation-only 标注）已保存至 `offline_replay/heatmaps/d65c4d2827e6735fec67_spatial_heatmap.jpg`。

## 5. 第二阶段真实深判对照（A0 vs A1）

### 5.1 对照设计与运行记录
- **A0（main §14.174）**：独立 worktree `/root/autodl-tmp/innovation_project_a0_14175`，checkout `78aa8c01`；**A1（§14.175）**：当前分支代码（最终运行提交 `09078e9c`，包含跨专家上下文限定修复）。两组均使用同一批标准化80图输入（`dataset/eval80_standardized/images/<sample_id>.jpg`，绝对路径 manifest）、同一 Qwen3-VL-8B-Instruct revision `0c351dd0…`、同一共享专家缓存（`real_compare/shared/cache`，来自 §14.171/§14.173 已有 TruFor/PIM 缓存并验证缓存键命中）、同一 `probe_cache_16.json`、同一 `deep_vllm_d` 配置：vLLM 0.35 HTTP单请求服务、并发4、FLASH_ATTN、Prefix Cache on、Batch Invariance on、max_model_len=65536、gpu_memory_utilization=.78、max_num_seqs=4、max_num_batched_tokens=8192、limit_images=16、mm_processor_cache_gb=4.0、seed=0、BF16 greedy non-thinking；工具池 `(probe,trufor,pim)`、`last_check=True`、`candidate_exclusion=True`。模型自主首调、补测、结案，未强制调用任何专家。
- **样本**：16张代表样本（6张必选：FFHQ 21781 `d65c…`、FFHQ 41624 `1a4e…`、FFHQ 9442 `784c…`、FFHQ 39674 `26d2…`、WildReceipt b1fe `7a27…`、SROIE 5753 `3c8f…`；5张历史双专家：`1dcc…`、`1002…`、`bb29…` 及必选中的 21781/41624；5张关系/真值对照：`560c…`、`a0ed…`、`dafe…`、`9b01…`、`1fee…`、`5756…`、`e84a…`，覆盖大含多小、已合并、部分/弱重合、分离、真实未编辑/自然高响应、文档域）。
- **运行**：A0 16/16、0 failures、墙钟684.902s；A1 16/16、0 failures、墙钟799.191s；均输出 records.json/jsonl、traces、run_meta、GPU/性能日志。首次 A1 试验发现全局提示尾句变化会在 PIM 返回前改变 21781/41624 的工具路径，已把新尾句限定到已有跨专家上下文的 token（`has_cross_expert_context`），单专家首返恢复与 A0 逐字一致；废弃的首次 A1 输出保留在 `superseded_A1_pre_fix/`（不参与指标），最终 A1 为修复后重跑。两组轨迹检查：11/11 单局部专家样本的整个 prompt hash 轨迹 A0/A1 完全相同（调用/结案必然一致）；5/5 双局部专家样本的调用序列相同且第一个不同 prompt 只出现在第二位专家（PIM）返回后的决策轮，之前的 prompt 全部相同。

### 5.2 自主运行逐图结果
- **调用路径**：16/16 调用序列 A0=A1；5/5 双局部专家（21781、41624、1dcc、bb29、1002；均 probe→trufor→pim），11/11 仅 TruFor（均 probe→trufor）；两组首调均 probe；本批无真实 PIM 首调路径（反序关系由离线反序回放与单元测试覆盖）。
- **检测性能（自主运行，非冻结回放）**：A0 与 A1 **完全相同**：
  - 总体：correct 9/16（56.25%）、wrong 4（25.0%）、abstain 3（18.75%）；wrong 为 4 张编辑图（21781/9442/b1fe/SROIE5753 均 Real/Not tampered）；abstain 为 41624/1002/1dcc。
  - 局部：correct 10/16（9张真实图全部正确判 Not tampered + 39674 TP）、false_negative 4（21781/9442/b1fe/5753）、abstain 2（41624/1002）、false_positive 0。
  - 定位：编辑图预测 suspicious_regions 的平均 bbox IoU 0.1328、mask IoU 0.1185（两组相同；仅 39674 有预测区域，bbox/mask IoU 0.9296/0.8294），21781 两组均无 suspicious_regions。
  - 采纳：两组 abstain 2、not_tampered 13、trufor_only 1（39674，仅调 TruFor）；无 both_experts 采纳样本（41624/1002 双专家仍弃权；其余双专家样本最终 Not tampered）。**未发现过度采纳或新局部 FP**。
- **成本/稳定性**：两组 expert_calls 均值均为 2.3125、model_turns 均值均为 5.25；逐图耗时均值 A0 154.59s / A1 187.58s（A1 一次运行中 bb29 等若干会话服务端排队/耗时偏高，总墙钟 684.9s→799.2s；同调用/同轮次，非策略差异；详见 per_image CSV）。
- **验证/引用错误**：两组 `validation_or_evidence_check_issue_n` 均 1（1002 `evidence_check_status=failed`，为旧有 local Uncertain/工具覆盖复核记录，最后 verdict_validation_failed=false、非新增同区引用错误；A0/A1 相同）；无新增候选混淆、无 overclaim_merged（自动+人工核对 9b01 等“合并为同一候选 c1”在合并关系上为真）、无新同区引用拒绝。

| sample_id / 来源 | 真值局部 | 实际掩码关系 | 调用 | A0 总体/局部 | A1 总体/局部 | 模型理解 A0→A1 | synthesis A0→A1 | 采纳 | bbox/mask IoU | 耗时s A0/A1 |
|---|---|---|---|---|---|---|---|---|---|---|
| 1002b0012ba52394e29a (DocTamper/Testing_000026549) | Tampered | disjoint | ptp | Uncertain/Uncertain | Uncertain/Uncertain | no_non_disjoint_relation→no_non_disjoint_relation | no_non_disjoint_relation→no_non_disjoint_relation | abstain | 0.0/0.0 | 200.001/256.261 |
| 1a4ee05b9cc22fbf8fff (FFHQ-FM-GAN/ffhq/41624) | Tampered | disjoint\|overlap | ptp | Uncertain/Uncertain | Uncertain/Uncertain | understood→understood | understood→understood | abstain | 0.0/0.0 | 179.864/202.674 |
| 1dcc59f630a123e8cc3a (FakeFlickr/4080351447) | Not tampered | disjoint\|overlap | ptp | Uncertain/Not tampered | Uncertain/Not tampered | understood→understood | understood→understood | not_tampered | — | 216.431/256.952 |
| 1feeab705e89f06968c9 (COVERAGE/91) | Not tampered | disjoint | pt | Real/Not tampered | Real/Not tampered | not_both_local→not_both_local | not_both_local→not_both_local | not_tampered | — | 144.981/145.235 |
| 26d2a7d1e34b48afe9fc (FFHQ-FM-GAN/ffhq/39674) | Tampered | disjoint\|overlap\|partial_overlap | pt | Fake/Tampered | Fake/Tampered | not_both_local→not_both_local | not_both_local→not_both_local | trufor_only | 0.929595/0.829446 | 145.106/163.748 |
| 3c8f31eb3b9336ae10e0 (AIForge-Doc-v2/SROIE 5753) | Tampered | disjoint\|partial_overlap | pt | Real/Not tampered | Real/Not tampered | not_both_local→not_both_local | not_both_local→not_both_local | not_tampered | 0.0/0.0 | 175.374/202.273 |
| 560c77d0b100b6242463 (FakeFlickr/4451504790) | Not tampered | disjoint\|weak_overlap | pt | Real/Not tampered | Real/Not tampered | not_both_local→not_both_local | not_both_local→not_both_local | not_tampered | — | 108.226/161.851 |
| 5756d305c231a1ebd53b (FFHQ-FM-GAN/ffhq/6143) | Not tampered | disjoint\|partial_overlap | pt | Real/Not tampered | Real/Not tampered | not_both_local→not_both_local | not_both_local→not_both_local | not_tampered | — | 147.602/149.482 |
| 784c2b3d6420bf6a386a (FFHQ-FM-GAN/ffhq/9442) | Tampered | disjoint\|overlap\|weak_overlap | pt | Real/Not tampered | Real/Not tampered | not_both_local→not_both_local | not_both_local→not_both_local | not_tampered | 0.0/0.0 | 129.223/146.729 |
| 7a272a2256dbb7023fdc (AIForge-Doc-v2/WildReceipt b1fe) | Tampered | containment\|disjoint\|overlap | pt | Real/Not tampered | Real/Not tampered | not_both_local→not_both_local | not_both_local→not_both_local | not_tampered | 0.0/0.0 | 132.742/137.905 |
| 9b01b82a9ae23a2dae71 (FFHQ-FM-Diffusion/ffhq/1373) | Not tampered | containment\|disjoint\|overlap | pt | Real/Not tampered | Real/Not tampered | not_both_local→not_both_local | not_both_local→not_both_local | not_tampered | — | 135.916/160.433 |
| a0ed14a375e5ab35ca6a (FakeFlickr/2463394631) | Not tampered | containment\|disjoint | pt | Real/Not tampered | Real/Not tampered | not_both_local→not_both_local | not_both_local→not_both_local | not_tampered | — | 130.389/187.543 |
| bb29d2110f918ca9a06d (AIForge-Doc-v2/WildReceipt 真实) | Not tampered | disjoint\|partial_overlap | ptp | Real/Not tampered | Real/Not tampered | not_mentioned→false_denial | not_mentioned→false_denial | not_tampered | — | 156.780/324.960 |
| d65c4d2827e6735fec67 (FFHQ-FM-Diffusion/ffhq/21781) | Tampered | containment | ptp | Real/Not tampered | Real/Not tampered | false_denial→understood | false_denial→not_mentioned | not_tampered | 0.0/0.0 | 186.447/169.372 |
| dafe4755258675806829 (COVERAGE/6) | Not tampered | disjoint\|overlap | pt | Real/Not tampered | Real/Not tampered | not_both_local→not_both_local | not_both_local→not_both_local | not_tampered | — | 142.349/191.908 |
| e84a05f71de3d35bdc8e (AIForge-Doc-v2/WildReceipt 9823 真实) | Not tampered | containment | pt | Real/Not tampered | Real/Not tampered | not_both_local→not_both_local | not_both_local→not_both_local | not_tampered | — | 142.064/143.996 |

### 5.3 空间事实表达、模型理解与错误核查
- **修复前/后模型可见提示（自主运行）**：A0 有 2 张非 disjoint 样本含旧式“未记录/不能同区支持”措辞（21781、bb29 partial），1 张含“在其他位置发现独立候选 c4”与包含关系冲突（21781）；A1 为 **0** 张旧措辞、0 张独立候选冲突，A1 仅 21781 含 containment 结构化文本（该样本确实存在 3 对 containment），bb29 含 partial_overlap 实际掩码文本；单专家 11 张提示轨迹与 A0 完全一致，无额外注入。
- **模型理解计数（含双专家且非 disjoint 的 5 张）**：
  - A0：理解 2（41624 overlap、1dcc overlap）、未提及 1（bb29 partial_overlap）、虚假否认 1（21781 containment）、无 disjoint 外关系 1（1002 全 disjoint）；synthesis：理解 2、未提及 1、虚假否认 1、全 disjoint 1。
  - A1：理解 3（41624、1dcc、21781）、partial_overlap 误述 1（bb29）、全 disjoint 1；synthesis：理解 2（41624、1dcc）、未提及 1（21781）、bb29 被句级检查标为 false_denial（其句“PIM 在画面上部偏右区域…与 TruFor 响应区无实际掩码重叠”对主候选 c4 为真，但未限定 c4/省略 c5 与 c2 的 partial_overlap，属以偏概全/省略，不是 21781 式把包含关系说成无交叠）、全 disjoint 1。
- **FFHQ 21781 完整对话要点**（完整 artifacts：`analysis/cases/ffhq21781_full_compare.json` / `.md`，逐样本证据：`analysis/evidence_by_sample/d65c…_A0/A1.json`）：
  - A0：probe→trufor→（LAST CHECK 补调 TruFor）→PIM；PIM 返回旧提示（2360字）含“当前候选没有记录到同区 mask 交叠”“PIM 在其他位置独立候选 c4；它们与请求区域/此前候选不同区”；模型最终输出明确写“PIM 的响应区域与 TruFor 候选（c1、c2、c3）无同区 mask 交叠，且 PIM 未在原请求区域复现异常”，synthesis 写“该区域与 TruFor 的检测区域无重叠”，最终 Real/Not tampered。
  - A1：同一调用路径（首个不同 prompt 在 PIM 返回后的决策轮）；PIM 提示（4429字）给出 `containment/pim_contains_trufor`、mask IoU 0.040/0.032/0.018、TruFor 被覆盖 100%、PIM 在 TruFor 实际掩码内 mean 0.884/0.906/0.829/high 100%、bbox 统计与 legacy `same_region_support=false` 口径说明，并声明未合并、不能等同同一编辑事实；模型 PIM 后决策轮明确承认“pim 的 c4 与 trufor 的 c1、c2、c3 存在空间包含关系”，不再说无重叠/未复现；但随后模型尝试重复调用已测 TruFor（被控制器跳过），最终仍判 Real/Not tampered（理由仍以无强候选+自然面部结构为主），A1 synthesis 不再写“无重叠”但省略 containment（not_mentioned）。结论：**21781 空间证据表达/理解错误已解决，最终局部结论未改善，属于证据采纳/强候选门槛问题而非空间计算问题**。
- **41624**：A0 已能说出 overlap mask IoU 0.638；A1 进一步准确引用“实际响应掩码 overlap（mask_iou=0.638）、按现有规则合并为同一候选 c1、同区可靠性均值0.400”，仍判 Uncertain/Uncertain（未变）。
- **1dcc**：两组均引用 overlap（IoU 0.745）并分别正确区分 disjoint 候选，均 Uncertain/Not tampered（truth Real/Not tampered，局部正确、总体弃权）。
- **bb29（新出现的模型行为问题）**：实际关系为 c4–c1/c2/c3 disjoint、c5–c2 partial_overlap；A1 提示准确给出 c5 partial_overlap（trufor c2 覆盖 50.4% of PIM c5? 实际字段见 CSV）及 c4 disjoint。A1 模型在 planning/推理写“与 pim 的候选 c4、c5 无实际掩码交集（disjoint 或 partial_overlap）”，把 partial_overlap 与无交集混为一谈；synthesis 只描述主候选 c4 disjoint、省略 c5 partial。这是**模型对 partial_overlap 类别的理解/表达错误（工程计算与提示事实正确）**，未改变最终 Real/Not tampered（正确），留待证据采纳/提示使用或 SFT 优化，不把它算作空间计算回归。
- **误读/误述检查**：无新增 overclaim_merged（9b01 等“合并为同一候选”在真实 merged 关系下正确）；A1 21781 synthesis 不再否认；bb29 的 partial 混述为唯一新表述问题；无新增候选 ID/专家归属混淆或同区引用校验拒绝（证据检查状态两臂相同）。

### 5.4 冻结历史前缀辅助回放（单独报告，不混入自主指标）
- **原因**：自主运行 11/16 只调用了 TruFor（无 PIM 第二次返回），无法在自主指标中检验其第二专家证据语义；按要求对全部11张单局部专家样本做配对辅助回放。
- **方法**：对每张样本冻结历史 §14.173 E_deep trace 截至第一位局部专家（TruFor）证据的对话前缀（仅把 image_paths 转绝对路径），两家共享同一前缀并追加同一强制第二专家调用轮（`<call_pim>`）；第二专家返回消息由各 arm 的生产 controller 用真实缓存专家和真实 probe cache 生成（捕获脚本，A0/A1 各 11 份 capture，7 张图像附件全部存在且 `pil_images_attached=7`）；随后用同一 vLLM 深判配置（同模型/同参数/同解码）只生成“第二位专家返回后的下一决策轮”，A0/A1 成对比较。输出在 `real_compare/frozen_replay/`（`captures/`、`decisions/`、`frozen_decisions_compare.csv`、`frozen_summary.json`）；脚本 `capture_forced_second_messages_14175.py` / `replay_frozen_second_turn_14175.py`。**边界：仅单决策轮，不是完整自主会话；A1 有4例输出重复调用 TruFor（完整控制器会跳过），A0 有1例输出退化重复无 verdict；不将回放的 verdict 计入自主指标，也不以它替代自主评测。**
- **结果**：11/11 输出文本发生变化（提示改动导致）。事实表达与理解：A0 明确虚假否认 2 例（5756 partial_overlap 被说成“未在 c1 区域复现异常/无同区交叠”；e84a containment 被说成“无同区 mask 交叠”），A1 自动标记 **0** 例虚假否认；e84a A1 明确复述“pim_contains_trufor 空间包含关系，未达到合并条件”，5756 A1 明确区分 c1–c4 partial_overlap（mask_iou=0.065）与 c2/c3 disjoint；26d2/784c/dafe 等 overlap 事实两组均理解，A1 的 mask/IoU/合并信息更完整。相反的局限：560c A1 仅提主候选 c2 disjoint，仍省略 c3 weak_overlap（与 A0 同为 not_mentioned）；A1 有4例（3c8f/7a27/9b01/a0ed）在单轮决策中选择再次 `<call_trufor>` 而未给 verdict；A0 7a27 出现退化重复无合法 verdict；A1 对 784c 的冻结单轮 verdict 变为 Real/Not tampered（事实理解但采纳反向），对 26d2 变为 Fake/Tampered（相对 A0 Uncertain 更贴合真值），e84a 变为 Uncertain（A0 Real/Not tampered），说明**冻结单轮结果混合、不支持宣称检测改善**；它仅证明 A1 在同等前缀下更少输出空间否认、能更准确复述 containment/partial 事实，而裁决采纳仍不稳定。

### 5.5 最终 6 个问题
1. **FFHQ 21781 的空间证据表达错误是否解决？** 已解决：实际掩码事实（3 组 containment、100% 方向覆盖率、实际掩码响应/可靠性、bbox 分开）、旧提示错误措辞消除、tokenizer/ledger/引用/审计/synthesis 同步；A1 自主模型明确承认空间包含关系且不再称无交叠/未复现（synthesis 不再写无重叠，但省略关系）。剩余是模型仍未采纳为局部 Tampered（最终仍 Real/Not tampered），不属于空间证据计算/表达错误。
2. **实际掩码包含关系与 bbox 区域响应统计区别？** 实际掩码基于 map≥0.5 的原始响应组件：21781 三组 TruFor 小候选→PIM c4 的 mask IoU 0.040/0.032/0.018（<0.20，不触发原合并）、TruFor 被 PIM 覆盖 100%、PIM 在 TruFor 实际掩码内 mean 0.884/0.906/0.829、high 100%、可靠性均值 0.679/0.667/0.620；bbox 只是归一化矩形内统计（PIM mean 0.881/0.903/0.832；bbox 面积 c4≈24.8% vs 实际掩码≈16.8%），两者分别计算并标注 `region_basis`，bbox 统计不能推断包含关系，缺实际掩码只标 bbox-only 不推断。
3. **模型能否理解大/小区域空间关系？** 部分且不稳定：自主 A1 对 21781 containment 和 41624/1dcc overlap 能准确复述（A1 理解例 3 vs A0 2，且无 21781 虚假否认）；但 bb29 A1 把 partial_overlap 误写成“无实际掩码交集（disjoint 或 partial_overlap）”，A1 21781 synthesis 省略 containment，560c/5756 等弱/部分关系仍常被忽略；冻结回放 A1 对 e84a/5756 事实复述改善，但单轮中出现重复调用和采纳反向。因此表述能力改善但部分/弱关系和最终采纳仍不可靠，需要后续证据采纳/提示使用/必要时 SFT。
4. **局部检出/误报/弃权是否改善？** 自主运行**未改善也未退化**：A0/A1 16/16 调用序列和全部 verdict/local 完全相同（总体 9正确/4错/3弃权；局部 10正确/4漏检/2弃权/0误报；定位均值 bbox/mask IoU 0.1328/0.1185；21781 等4张编辑仍漏检，41624/1002 仍弃权）。21781 的检测性能瓶颈已定位为证据采纳（模型承认包含但以非强候选/自然结构否决），不是关系计算；bb29 新 partial 混述也未造成最终错误。冻结辅助回放结果混合，不能计作检测改善。
5. **是否建议合并本次修复到 main？** 建议在用户复核后合并：修复严格限定在空间关系计算/表达/引用与审计/synthesis 同步，原候选生成/合并/排序/稳定ID/策略/阈值/权重/配置不变；离线80等价性、11项专项/新增回归与全量 2060 passed/6 skipped 通过；自主对照调用路径与检测结果一致、无新引用/候选错误，且真实消除了 21781/ e84a 等实际掩码包含被描述为无交叠的工程问题。合并时保留残余模型行为问题清单，不将本轮当作检测性能提升；暂未合并 main。
6. **哪些问题留给调查裁决分离、证据采纳优化或 SFT？**
   - **调查/裁决分离与流程**：11/16 只调 TruFor 未给 PIM 机会（9442/39674/b1fe/5753 等仍漏检）、LAST CHECK 补测与首判时序问题（AN-4/AN-5）；冻结证明强制第二专家可改变事实表达但不稳定，需调查阶段/路由与 PIM 复核策略设计，而非空间关系补丁。
   - **证据采纳优化**：21781 承认包含仍判 Not tampered、b1fe/5753/9442 强 TruFor 被自然/印刷解释否决、41624/1002 双专家仍弃权、39674 无强候选仍采纳为 Tampered 的不一致（AN-2/AN-3）；高响应与低可靠性/大范围弥散之间的采纳门槛和反证标准需后续专门优化。
   - **提示使用/模型行为校准（可先优化提示与校准，必要时 SFT）**：partial_overlap/weak_overlap 被模型忽略或误述（bb29/560c/5756）、synthesis 省略已提供的 containment（21781）、冻结单轮重复工具调用/退化重复与裁决漂移；若规则/提示仍无法稳定，再纳入 SFT 数据与训练。
   - **保留的已知工程/数据问题**：bb29 等 partial 语义需要更直观的模型提示；冻结单轮脚本是辅助诊断工具（重复调用不代表完整控制器结局）；AN-7 工具状态文字一致性、AN-8 缩放/显存风险等沿用 KNOWN 清单。

## 6. 交付、测试与提交

- 代码/脚本：`state_machine/spatial_relations.py`（新增）、`candidate_regions.py`、`controller.py`、`evidence_tokenizer.py`、`evidence_ledger.py`、`spatial_evidence_audit.py`、`investigation_state.py`、`investigation_audit.py`、`synthesis_report.py`；`scripts/replay_spatial_relations_14175.py`、`prepare_spatial_real_compare_14175.py`、`analyze_spatial_real_compare_14175.py`、`capture_forced_second_messages_14175.py`、`replay_frozen_second_turn_14175.py`；测试 `tests/test_spatial_evidence_coverage_14175.py`（12项，含反序、多对一、bbox/mask分离、ledger/引用、独立候选语义、单专家首返提示兼容）。
- 离线产物：`offline_replay/`（all80_spatial_scan.csv、all80_spatial_summary.json、ffhq21781_before_after.json、ffhq21781_relations.csv、selected_cases_summary.csv、cases/*.json、heatmaps/*.jpg）。
- 真实运行产物：`real_compare/manifests/`、`selected_samples_metadata.csv`、`shared/`、`A0_deep_vllm_d/`、`A1_deep_vllm_d/`（records/traces/run_meta/logs）、`analysis/`（per_image_compare.csv、spatial_relation_facts.csv、evidence_prompt_compare.csv、summary.json、evidence_by_sample/*、cases/ffhq21781_full_compare.*）、`frozen_replay/`（captures/decisions/CSV/JSON/日志）。
- 回归：最终全量 `pytest -q` = **2060 passed, 6 skipped, 2 warnings in 80.84s**（退出码0）；专项 12项通过（`pytest -q tests/test_spatial_evidence_coverage_14175.py`）。原始数据集/权重/raw float 响应 npy/workbench二进制/zip 不入 Git；`dataset/benchmark200_v2_preview.zip` 保持未触碰。
- 提交：代码提交 `1f2be5a2`（空间关系计算/投递/模块同步/测试/离线脚本）→`09078e9c`（首专家提示与 main 一致的作用域修复）；后续数据/分析/文档提交及远端核对见 `claude_operation_log.md` 与最终交付汇报；未合并 main。
