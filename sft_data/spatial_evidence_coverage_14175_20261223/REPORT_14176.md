# §14.176 精简跨专家空间证据投递与限定 synthesis 提示作用域报告

日期：2026-12-23（CST）  
分支：`codex/spatial-evidence-coverage`（基于 §14.175 `63d3770a`，本轮代码提交 `ceb7c4dc` → `b087d10f` → `6b08f932`；未合并 main）  
范围：仅精简模型可见空间证据表达、清理重复字段、限定 synthesis 空间提示作用域；**空间关系计算、双向覆盖率、分类阈值/规则、原 IoU 合并、候选数量/排序/稳定 ID、专家权重/阈值/首调/PIM 复核/证据采纳策略、LAST CHECK/最终标签校验/调查流程/工具预算、快判/模型权重/推理配置全部保持不变**。

## 1. 工程改动摘要

### 1.1 后端完整记录与 MLLM 可见证据分离
- **后端保留完整**：`evidence_token`（`candidate_spatial_relations` 全字段、精确数值、`bbox_response_stats`、阈值、`pim_region_check` 完整副本、候选 compact refs）继续原样进入 `evidence_chain`、trace、ledger 数值登记与调查/空间审计；`build_candidates_with_spatial` 与 `compute_spatial_relation` 未改动。
- **MLLM 可见统一紧凑表达**（`state_machine/spatial_relations.py::format_spatial_evidence_compact`、`evidence_tokenizer.py::model_visible`）：
  - 仅当 token 存在跨专家实际掩码关系时，模型可见 token 新增唯一 `spatial_evidence` 字段：`basis="actual_response_mask"` + 唯一一份 `legend`（containment/overlap/partial_overlap/weak_overlap/disjoint 中文含义、合并规则说明、未合并≠无交集、交集≠同一编辑事实确认、bbox 统计独立说明）+ `relations`（每个非 disjoint 关系一条紧凑字符串）+ `disjoint`（按候选 ID 归组，不再逐对展开）。
  - 每条关系保持：候选 ID/专家归属、关系类型与包含方向（如 `TruFor c1 ⊂ PIM c4（containment/pim_contains_trufor）`）、实际掩码 IoU、双向覆盖率、双方实际掩码内 mean/peak/high 响应及 TruFor 可靠性、是否按现有 IoU 规则合并；bbox 统计留在紧凑 `pim_region_check` 并以 `region_basis="bbox"` 明确区分，不再把 bbox 数值重复塞进关系对象。
  - 模型可见 `candidate_regions` 去除每候选 `spatial_relations` 引用；当本 token 存在紧凑 `spatial_evidence` 时，同时移除候选层面 legacy `overlap` 完整关系对象及派生的 `cross_expert_overlap_iou`/`cross_expert_overlap_bbox`（后端候选字段保持不变），候选 note 改为指向 `spatial_evidence`，消除合并候选（41624/1dcc）的重复关系字段。模型可见 `pim_region_check` 只保留 bbox 口径的 requested/prior 响应与候选元信息，移除重复的 `candidate_spatial_relations`、`spatial_relation_thresholds`、每项 `actual_mask_response`/`bbox_response_stats`/`spatial_relations` 与全套关系字段；旧 `candidate_spatial_relations_note` 长说明删除。
  - 模型可见 JSON 中不再存在 `candidate_spatial_relations` 顶层字段、全量关系数组或重复 `merged_by_existing_rule` 字段；关系事实只在 `spatial_evidence.relations`/`disjoint` 出现一次，定义只在 `legend` 出现一次。
- **深度/快速证据提示**（`controller.py`）：提示只保留“见 `spatial_evidence`”的短指针与必要语义提醒（overlap 的旧兼容短语、containment/partial 的补充证据与不能等同同一编辑事实、不得写成 PIM 未响应除非 disjoint），不再重复 relation 数值/覆盖率/响应数组；PIM 区域说明仅指向 `pim_region_check` 的 bbox 统计与 `spatial_evidence` 的实际掩码关系；独立候选只保留 legacy ID/列表口径说明并指向 `spatial_evidence`（避免 bb29 中把 partial_overlap 当无交集）。
- **状态/结案校验反馈**（`utils/evidence_ledger.py::Ledger.summary`）：修正提示/结案反馈不再罗列每个 `candidate_regions.*`/`pim_region_check.*`/`candidate_spatial_relations.*` 字段值，只保留专家核心指标 + 候选 ID 列表 + 空间关系组数/候选对引用 + 指向已投递 token 的 `candidate_regions`/`spatial_evidence`/`pim_region_check` 的说明（不再指向模型不可见的旧 `candidate_spatial_relations` 字段名）；完整数值仍保留在 ledger 记录与 token 中，模型引用校验能力不变。

### 1.2 synthesis 空间提示作用域（`state_machine/synthesis_report.py`）
- `_collect_spatial_relations(evidence_chain)` 为空（仅 TruFor、仅 PIM 或没有任何跨专家空间关系记录）时：
  - 恢复 A0/main 的 `【局部区域测量汇总】` 通用句（“只有实际热区重叠才算同区响应…”）；
  - 恢复 A0/main 的 `【写作检查】` 两专家句（“提到两专家同区响应时写明 TruFor 与 PIM 是否在该区域实际重叠…”）；
  - `_format_pim_check_natural` 走 main 旧分支，不输出 `bbox 区域统计`/`mask_relation_available`/空间口径新句；
  - 底部 PIM 复核说明/独立候选提示恢复 main 旧文案；
  - 不输出空间关系 block/口径 line，返回 dict 不新增 `spatial_relation_count` 字段。
- 存在实际跨专家空间关系（双局部专家样本）时：
  - synthesis 上下文只输出一块紧凑 `spatial_evidence` 表达（与 MLLM 证据共用同一 formatter：legend 一次 + 非 disjoint 每条一行 + disjoint 按候选 ID 归组），不再逐对罗列全部候选/重复 bbox 数组；同时抑制候选自然摘要中旧的 `overlap` 重叠句（避免在 compact block 之外重复 IoU/覆盖率），保留既有区域测量汇总与 bbox 统计；
  - PIM 复核区域/先前候选只保留 bbox 响应与 legacy `same_region_support` 合并状态并指向后文空间关系汇总；独立候选只保留自有候选位置/响应并指向空间关系，不再写“其他位置不同区”；
  - 保留独立 synthesis 生成链路与 frozen 裁决/reason/report/视觉观察/真实工具证据，不重判标签；`_relation_natural_sentence` 等旧辅助函数保留作兼容测试使用。

## 2. 离线验证（复用 §14.175 80 图回放）
- 复用 §14.175 `all80_spatial_scan.csv` 与 16 代表案例缓存/trace，不运行模型/专家；运行 `scripts/verify_spatial_offline_14176.py` 结果保存 `real_compare/analysis_14176/offline_calculation_check.json`：
  - 80/80 样本候选数量/顺序/稳定 ID/合并计数/关系类型与计数/反序关系均与 §14.175 一致（`mismatch_count=0`）；
  - 16 个保存案例的 62 条完整关系字段（去掉 evidence ID/candidate 快照等非几何字段）与 §14.175 案例 JSON 完全一致；
  - 证明本轮未改变实际掩码关系计算、候选生成/合并/排序与分类标准。

## 3. 三组真实深判对照（A0=§14.174 main，A1=§14.175，A2=§14.176）

### 3.1 配置与复用
- 16 张代表样本、同一 manifest 顺序、同一 shared cache/probe cache、同一 Base Qwen3-VL-8B-Instruct revision `0c351dd0…` 与 `deep_vllm_d`（vLLM0.35 HTTP、并发4、Prefix Cache on、Batch Invariance on、FLASH_ATTN、65536/0.78/4/8192/16/4.0/seed0/BF16 greedy non-thinking、工具池 probe/trufor/pim、last_check=True、candidate_exclusion=True）。
- A0=§14.174 main（`innovation_project_a0_14175` @`78aa8c01`）复用已有结果；A1=§14.175 @`09078e9c` 复用已有结果；A2=本轮最终代码 @`6b08f932` 新跑同一批16样本（输出 `real_compare/A2_deep_vllm_d/`，0 failures）。
- **最终 A2 重跑原因**：首轮 @`ceb7c4dc` 对照中发现 41624/1dcc 的模型可见 `candidate_regions` 仍内嵌 legacy `overlap` 完整关系对象（1 次 `mask_iou`/`spatial_relation`/`merged_by_existing_rule` 重复），且双专家 synthesis 候选摘要仍输出旧 `两专家热区…重叠程度…` 句重复 compact 关系；`b087d10f` 仅对存在 `spatial_evidence` 的 token 去除候选 `overlap`/派生摘要并更新候选 note，`6b08f932` 在双专家 synthesis 抑制该旧 overlap 句，单专家行为/输入保持 A0。随后删除未交付的首轮 A2 产物，以最终 @`6b08f932` 完整重跑 16 样本，以下均为最终重跑结果。

### 3.2 精简效果与 token/时间对照
- **运行结果**：A2 最终 @`6b08f932` 16/16 records、0 failures，开始 2026-12-23 11:46:30 CST、结束 11:59:07 CST，墙钟 **705.733s**；同 manifest/顺序/shared cache/probe_cache/Qwen3-VL-8B-Instruct `0c351dd0…`/`deep_vllm_d` 配置（vLLM0.35 HTTP、并发4、Prefix Cache on、Batch Invariance on、FLASH_ATTN、65536/0.78/4/8192/16/4.0/seed0/BF16 greedy non-thinking），无格式重试/截断/失败。A0（main §14.174 @`78aa8c01`，已有）16/16、0 fail、墙钟 684.902s；A1（§14.175 @`09078e9c`，已有）16/16、0 fail、墙钟 799.191s。

#### 三组总体指标（16图汇总；A2 vs A1 / A2 vs A0）

| 指标 | A0 | A1 | A2 | A2−A1 | A2−A0 |
|---|---:|---:|---:|---:|---:|
| 累计输入 token | 1,443,007 | 1,590,361 | 1,443,267 | −147,094（−9.25%） | +260（+0.02%） |
| 末轮输入 token 合计 | 411,487 | 501,507 | 410,790 | −90,717（−18.09%） | −697（−0.17%） |
| 生成 token 合计 | 31,136 | 31,857 | 31,927 | +70（+0.22%） | +791（+2.54%） |
| synthesis 输入 token 合计 | 149,890 | 156,352 | 152,313 | −4,039（−2.58%） | +2,423（+1.62%） |
| 模型轮次合计 | 84 | 84 | 84 | 0 | 0 |
| 专家调用合计 | 37 | 37 | 37 | 0 | 0 |
| 单图 elapsed 合计（s） | 2,473.495 | 3,001.322 | 2,568.894 | −432.428（−14.41%） | +95.399（+3.86%） |
| 并发墙钟（s） | 684.902 | 799.191 | 705.733 | −93.458（−11.69%） | +20.831（+3.04%） |
| 平均输入 token/图 | 90,187.94 | 99,397.56 | 90,204.19 | −9,193.38 | +16.25 |
| 平均末轮输入/图 | 25,717.94 | 31,344.19 | 25,674.38 | −5,669.81 | −43.56 |
| 平均 synthesis 输入/图 | 9,368.13 | 9,772.00 | 9,519.56 | −252.44 | +151.44 |
| 平均模型轮次/图 | 5.25 | 5.25 | 5.25 | 0 | 0 |
| 平均专家调用/图 | 2.3125 | 2.3125 | 2.3125 | 0 | 0 |
| 平均 elapsed/图（s） | 154.59 | 187.58 | 160.56 | −27.03 | +5.96 |

- **A2 峰值单轮输入**：16图最大末轮输入 **37,432 tokens（41624）**，A0 为 37,508（41624）、A1 为 59,606（1002）；A2 全部远低于 65,536 上下文窗口。A2 末轮输入较 A1 的下降集中在双专家样本（21781 41,484→29,872；41624 50,458→37,432；1dcc 46,899→34,025；1002 59,606→28,415；bb29 52,779→30,765）。
- **单/双专家分解**：
  - **11张单专家样本**：A0/A1/A2 输入 token 完全相同（合计 836,816），调用序列、raw outputs、verdict/local、synthesis prompt SHA、synthesis 文本、report 全部 11/11 相同（9项 checks 全 11/11，`single_expert_equality_14176.csv`）；A2 synthesis 输入合计恢复为 A0 的 95,924（A1 为 96,364，每图多 40 tokens），确认 synthesis 作用域修复使单专家完全回到 main 输入。单图 elapsed 的差异只来自服务端调度。
  - **5张双专家样本**：累计输入 A0 606,191 / A1 753,545 / A2 606,451（A2−A1 −147,094，−19.52%；A2−A0 +260，+0.04%）；synthesis 输入 A0 53,966 / A1 59,988 / A2 56,389（A2−A1 −3,599，−6.00%；A2−A0 +2,423，+4.49%）。A2 比 A0 多出的输入主要是新增 compact 空间事实（A0 没有完整双向覆盖率/包含方向/实际掩码内响应；21781 等同时出现模型重写差异）；A2 相对 A1 的下降来自删除重复数组/提示/反馈。

#### 5张双专家：PIM 可见交付与最后 prompt 压缩（A2 相对 A1；括号内为字符数）

| 样本 | A2 PIM 可见 JSON（A1→A2） | A2 PIM 提示 note（A1→A2） | A2 最后 prompt（A1→A2） | 最后 prompt `spatial_relation`/`merged_by_existing_rule`/`mask_iou`（A1→A2） |
|---|---:|---:|---:|---:|
| 21781 | 46,467→15,289（−67.1%） | 4,429→2,244（−49.3%） | 120,671→89,700（−25.7%） | 54/27/37→0/0/0 |
| 41624 | 46,603→15,521（−66.7%） | 3,673→1,904（−48.2%） | 120,638→87,787（−27.2%） | 49/25/34→0/0/0 |
| 1dcc | 46,395→15,519（−66.5%） | 3,663→1,906（−48.0%） | 123,322→90,689（−26.5%） | 49/25/34→0/0/0 |
| 1002 | 67,920→14,845（−78.1%） | 3,890→2,289（−41.2%） | 175,297→89,412（−49.0%） | 393/42/73→0/0/0 |
| bb29 | 68,507→15,079（−78.0%） | 4,144→2,291（−44.7%） | 145,099→89,490（−38.3%） | 77/42/59→0/0/0 |
| **5图合计** | **275,892→76,253（−72.36%）** | **19,799→10,634（−46.29%）** | **685,027→447,078（−34.74%）** | 全部降为 0 |

- A2 的 5 个双专家 token 均只在顶层出现一块 `spatial_evidence`（legend 每 token 恰好 1 次；`candidate_spatial_relations`、`candidate_spatial_relations_note`、`spatial_relations`、`merged_by_existing_rule` 字段均为 0 次），最末 prompt 中 legacy 关系数组/重复字段计数归零。A0 的 41624/1dcc 因旧候选 `overlap` 对象的 `mask_iou` 仍有 1 次；A2 同时去除了该候选层重复对象（后端保留）。
- A2 PIM 可见 JSON 字符数合计 76,253 与 A0 的 75,173 基本相当（+1,080，+1.44%）：A0 没有完整 actual-mask 空间关系，A2 用紧凑格式加入了必要的包含/部分/重叠事实，并没有把 A1 的重复结构带回来；PIM note 合计比 A0 还少 1,238（−10.43%）。A2 的 1002 最后 prompt 甚至短于 A0（89,412 vs 95,240），因为反馈不再重投候选数组。

#### 双专家逐图指标（输入/末轮/生成/synthesis 输入/轮次/调用/墙钟）

| 样本 | 组 | 累计输入 | 末轮输入 | 生成 | synthesis 输入 | 轮次 | 专家调用 | elapsed(s) | 最终 Verdict/Local |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| 21781 | A0 | 109,338 | 29,222 | 2,194 | 7,665 | 6 | 3 | 186.447 | Real/Not tampered |
| 21781 | A1 | 135,238 | 41,484 | 1,689 | 9,186 | 6 | 3 | 169.372 | Real/Not tampered |
| 21781 | A2 | 110,569 | 29,872 | 2,447 | 8,518 | 6 | 3 | 205.367 | Real/Not tampered |
| 41624 | A0 | 133,130 | 37,508 | 1,940 | 18,351 | 6 | 3 | 179.864 | Uncertain/Uncertain |
| 41624 | A1 | 146,080 | 50,458 | 1,991 | 19,279 | 6 | 3 | 202.674 | Uncertain/Uncertain |
| 41624 | A2 | 133,054 | 37,432 | 1,970 | 18,795 | 6 | 3 | 181.117 | Uncertain/Uncertain |
| 1dcc | A0 | 121,414 | 34,086 | 2,728 | 12,516 | 6 | 3 | 216.431 | Uncertain/Not tampered |
| 1dcc | A1 | 134,227 | 46,899 | 2,724 | 13,416 | 6 | 3 | 256.952 | Uncertain/Not tampered |
| 1dcc | A2 | 121,353 | 34,025 | 2,740 | 12,979 | 6 | 3 | 220.682 | Uncertain/Not tampered |
| 1002 | A0 | 128,956 | 30,106 | 2,591 | 6,583 | 7 | 3 | 200.001 | Uncertain/Uncertain |
| 1002 | A1 | 180,086 | 59,606 | 2,674 | 7,703 | 7 | 3 | 256.261 | Uncertain/Uncertain |
| 1002 | A2 | 127,371 | 28,415 | 2,559 | 6,837 | 7 | 3 | 204.364 | Uncertain/Uncertain |
| bb29 | A0 | 113,353 | 30,284 | 1,816 | 8,851 | 6 | 3 | 156.780 | Real/Not tampered |
| bb29 | A1 | 157,914 | 52,779 | 2,912 | 10,404 | 6 | 3 | 324.960 | Real/Not tampered |
| bb29 | A2 | 114,104 | 30,765 | 2,344 | 9,260 | 6 | 3 | 192.045 | Real/Not tampered |

#### 11张单专家逐图（A0=A1=A2）

| 样本（数据集/真值） | 输入 | 末轮 | 生成 | synthesis(A0=A2) | A1 synthesis | 轮次 | 调用 | 三组 Verdict/Local |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 1fee（COVERAGE/Real） | 72,127 | 20,677 | 2,014 | 5,227 | 5,267 | 5 | 2 | Real/Not tampered |
| 26d2（FFHQ-FM-GAN/Fake Tampered） | 95,754 | 29,047 | 1,608 | 16,948 | 16,988 | 5 | 2 | Fake/Tampered |
| 3c8f（AIForge-Doc-v2/Fake Tampered） | 76,212 | 21,639 | 2,356 | 6,980 | 7,020 | 5 | 2 | Real/Not tampered |
| 560c（FakeFlickr/Real） | 50,122 | 17,661 | 1,262 | 4,761 | 4,801 | 4 | 2 | Real/Not tampered |
| 5756（FFHQ-FM-GAN/Real） | 66,445 | 21,689 | 2,028 | 10,678 | 10,718 | 4 | 2 | Real/Not tampered |
| 784c（FFHQ-FM-GAN/Fake Tampered） | 97,031 | 30,035 | 1,318 | 17,259 | 17,299 | 5 | 2 | Real/Not tampered |
| 7a27（AIForge-Doc-v2/Fake Tampered） | 74,842 | 21,118 | 1,657 | 6,218 | 6,258 | 5 | 2 | Real/Not tampered |
| 9b01（FFHQ-FM-Diffusion/Real） | 84,910 | 25,236 | 1,805 | 11,169 | 11,209 | 5 | 2 | Real/Not tampered |
| a0ed（FakeFlickr/Real） | 71,861 | 20,740 | 1,800 | 5,383 | 5,423 | 5 | 2 | Real/Not tampered |
| dafe（COVERAGE/Real） | 72,393 | 20,895 | 1,989 | 5,205 | 5,245 | 5 | 2 | Real/Not tampered |
| e84a（AIForge-Doc-v2/Real） | 75,119 | 21,544 | 2,030 | 6,096 | 6,136 | 5 | 2 | Real/Not tampered |

单专家全部指标/输出逐项相同，差异仅在 A1 synthesis 输入每图 +40（总计 +440）；A2 恢复 A0 后与 main 一致。逐图完整记录见 `analysis_14176/per_image_compare_14176.csv`、`single_expert_equality_14176.csv` 和 `detail_14176.json`。

### 3.3 21781 / 1002 / bb29 修改前后实际模型可见提示与报告
产物目录：`real_compare/analysis_14176/prompts/<sample_id>/`，每组均保存 `A0/A1/A2_pim_decision_prompt.txt`（PIM 返回后实际模型可见 prompt）、`A0/A1/A2_last_prompt.txt`（最终决策轮实际模型可见 prompt）、`A0/A1/A2_pim_evidence_turns.txt`（证据消息汇总）、`A0/A1/A2_final_report.md` 与 `A0/A1/A2_final_report.json`（最终报告/Reasoning/Synthesis）。

| 样本 | 组 | PIM 决策 prompt 字符 | 最后 prompt 字符 | 最后 prompt `spatial_relation`/`merged`/`mask_iou` | 最后 prompt `spatial_evidence`/legend | 最终报告字符 |
|---|---|---:|---:|---:|---:|---:|
| 21781 | A0 | 85,925 | 89,007 | 0/0/0 | 0/0 | 1,364 |
| 21781 | A1 | 119,853 | 120,671 | 54/27/37 | 0/0 | 967 |
| 21781 | A2 | 86,490 | 89,700 | 0/0/0 | 7/1 | 1,739 |
| 1002 | A0 | 87,502 | 95,240 | 0/0/0 | 0/0 | 1,279 |
| 1002 | A1 | 142,112 | 175,297 | 393/42/73 | 0/0 | 1,241 |
| 1002 | A2 | 87,436 | 89,412 | 0/0/0 | 9/1 | 1,286 |
| bb29 | A0 | 86,242 | 88,969 | 0/0/0 | 0/0 | 955 |
| bb29 | A1 | 141,667 | 145,099 | 77/42/59 | 0/0 | 1,170 |
| bb29 | A2 | 86,386 | 89,490 | 0/0/0 | 7/1 | 880 |

实际 A2 紧凑空间证据样例（模型可见原文）：
- 21781：`spatial_evidence.relations` 逐条为 `TruFor c1 ⊂ PIM c4（containment/pim_contains_trufor）：实际掩码IoU 0.040；TruFor c1被PIM c4覆盖 100.0%，PIM c4被TruFor c1覆盖 4.0%；PIM在TruFor c1实际掩码内 mean/peak/high=0.884/0.929/100.0%（TruFor可靠性0.679）；TruFor在PIM c4实际掩码内 mean/peak/high=0.196/0.889/9.1%（可靠性均值0.908）；两候选未合并。`（c2、c3 同格式三条，legend 只在同字段一次说明五类含义；不重复完整数组）。
- bb29：`relations` 一条 `TruFor c2 ⋂ PIM c5（partial_overlap，存在部分实际掩码交集）：实际掩码IoU 0.019；TruFor c2被PIM c5覆盖 50.4%，PIM c5被TruFor c2覆盖 1.9%；PIM在TruFor c2实际掩码内 mean/peak/high=0.495/0.537/51.1%（TruFor可靠性0.517）；TruFor在PIM c5实际掩码内 mean/peak/high=0.088/0.687/1.9%（可靠性均值0.926）；两候选未合并。`，`disjoint` 归组为 `TruFor c1/c2/c3 – PIM c4；TruFor c1/c3 – PIM c5`。
- 1002：`relations` 为空，`disjoint` 归组为 `TruFor c1/c2/c3 – PIM c4；TruFor c1/c2/c3 – PIM c5`（无发现实际掩码交集；不重复逐对数组）。
报告正文已经过独立 synthesis 生成并保存；A1 旧提示中 21781/1002/bb29 的 `candidate_spatial_relations` 重复数组和长 note 可在 A1 文件直接对照，A2 的最后 prompt 中这些字段计数均为 0。

### 3.4 空间事实表达、采纳与检测结果（分开分析）
#### 3.4.1 总体检测/工具路径/定位/引用质量（A0=A1=A2）
- **工具调用路径**：三组16/16完全相同——5张双专家均 `probe|trufor|pim`、11张单专家均 `probe|trufor`；首调均 probe；专家调用均值2.3125、模型轮次均值5.25（合计84）三组相同；A2 的 21781 仍为6轮（与A0/A1一致），1002仍为7轮，未见新增重复调用或轮次变化。
- **总体与局部结论逐图完全一致**：总体 correct 9 / wrong 4 / abstain 3；局部 correct 10 / false_negative 4 / abstain 2 / false_positive 0；采纳 not_tampered 13 / abstain 2 / trufor_only 1。编辑7张中仅26d2判 Fake/Tampered（`ffhq/39674`，三组一致）；局部漏检4为21781/3c8f/784c/7a27，局部弃权2为41624/1002；1dcc因整体 Uncertain/local Not tampered计整体弃权、局部正确；其余8张真实/未编辑样本均为 Real/Not tampered。定位均值 bbox IoU .1328 / mask IoU .1185（仅26d2有预测区域 .9296/.8294），三组完全相同。
- **格式/引用/审计**：三组 `verdict_validation_failed=false` 16/16、`format_retries=0`、`truncated_calls=0`、`verdict_status=model_concluded` 16/16；无新增候选归属/过当合并/同区引用拒绝；空间审计 `strong_candidate_not_adopted:1` 仅3c8f、7a27（三组相同）。`evidence_check_status`：A0/A1 各 15 pass + 1 failed（1002，原因为重写后仍保留 `0.75` 虚构阈值句子，`evidence_reference_failed`），A2 15 pass + 1 `pass_after_correction`（1002；反馈已改为紧凑指针、最终裁决仍 Uncertain/Uncertain，未改变检测）；A2 1002 最后 prompt 的旧字段计数为 0。

#### 3.4.2 逐样本空间事实表达、模型采纳与最终检测

| 样本（真值） | 事实关系（后台完整记录） | A0 模型/最终 | A1 模型/最终 | A2 模型/最终（含 synthesis） | 空间理解/采纳/检测结论 |
|---|---|---|---|---|---|
| **21781**（Fake/Tampered） | c1/c2/c3 vs PIM c4 均 containment/pim_contains_trufor，mask IoU .040/.032/.018，TruFor覆盖100%，PIM实际掩码内mean .884/.906/.829/peak .929/.922/.875/high100%/可靠性均值 .679/.667/.620，已提供PIM bbox内mean .881/.903/.832；c4实际掩码面积16.8% vs bbox24.8% | A0 推理/报告称“PIM 与 TruFor 候选无同区 mask 交叠/无重叠”，synthesis 写“无重叠”；Real/Not tampered | A1 推理明确“c4 与 c1/c2/c3 存在空间包含关系”，不再否认；synthesis 省略关系（not_mentioned）；Real/Not tampered | A2 第5轮推理明确“PIM 响应区域与 TruFor 的 c1、c2、c3 存在实际掩码包含关系（如 c1 ⊂ c4）”，并说明不能等同同一编辑事实/未合并/可能自然背景；随后 LAST CHECK 重写轮（该样本最终 Reason / report）未再复述包含关系、转向强候选阈值与自然结构解释；synthesis 未复述（not_mentioned）；Real/Not tampered | **表达**：A2 消除了 A0/A1 虚假否认，且一度承认三对包含（mid-turn understood），但最终轮/synthesis 省略；**采纳**：仍未采纳（not_tampered）；**检测**：仍漏检（FN），三组不变 |
| **41624**（Fake/Tampered） | 主要候选合并 c1（TruFor c1 ∩ PIM c1 overlap，mask IoU .638，双向覆盖74.1%/82.0%，已按规则合并；c2/c3 disjoint） | 理解 overlap（推理与synthesis均提实际掩码重叠/IoU .638）；Uncertain/Uncertain | 理解 overlap；synthesis 理解；Uncertain/Uncertain | 理解 overlap；推理“实际掩码交叠（IoU 0.638）”，synthesis“实际掩码重叠度达0.638”；Uncertain/Uncertain | 表达正确稳定（三组 understood）；**采纳**仍弃权（abstain）；**检测**仍 Uncertain |
| **1dcc**（Fake/Not tampered） | 主要 c2 合并 overlap（mask IoU .745，双向覆盖96.4%/76.6%，已合并；其他 disjoint） | 理解 overlap；Uncertain/Not tampered | 理解 overlap；synthesis 理解；Uncertain/Not tampered | 理解 overlap；推理“实际掩码相交（IoU 0.745）”，synthesis“空间上重叠（IoU 0.745）”；Uncertain/Not tampered | 表达正确稳定；**采纳** not_tampered（与真值 local 一致但整体 Uncertain）；**检测**不变 |
| **1002**（Fake/Tampered） | 6组关系全为 disjoint（c1/c2/c3 – c4/c5），无实际掩码交集 | 识别无同区交叠；Uncertain/Uncertain；`evidence_check_status=failed`（旧反馈大） | 识别 disjoint；Uncertain/Uncertain；`failed` | 识别 disjoint（推理/ synthesis 均写无交集）；synthesis 用 compact disjoint 归组；Uncertain/Uncertain；`pass_after_correction`（紧凑反馈） | **表达**：disjoint 正确；**采纳**仍弃权；**检测**仍 Uncertain；旧反馈体积从 A1 175,297 字符降至 A2 89,412。 |
| **bb29**（Real/Not tampered） | c4–c1/c2/c3 disjoint；c5–c2 partial_overlap（mask IoU .018667，TruFor c2被PIM c5覆盖50.4%，PIM c5被TruFor c2覆盖1.9%，未合并）；c4/c5 另有其余 disjoint / weak | A0 未提关系（not_mentioned），仅按共同排除；Real/Not tampered | A1 推理明确写“pim 的候选 c4、c5 与 TruFor 候选无实际掩码交集（disjoint 或 partial_overlap）”——把 c5 partial_overlap 误述为无交集（false_denial）；synthesis 省略 c5；Real/Not tampered | A2 推理只提及“PIM 的响应区域 c4 与 TruFor c1 无实际掩码交集（disjoint）”（该对确为 disjoint，真实）；未再称 c5 无交集；synthesis 同样只描述主 c4 disjoint，未提 c5 partial（not_mentioned）；**partial_overlap 误述检查：A0 false / A1 true / A2 false**；Real/Not tampered | **表达**：A2 消除 A1 的 partial_overlap→无交集误述，但仍省略 c5 partial 这条有意义关系（AO-3 仅部分改善）；**采纳** not_tampered 不变；**检测**正确 Real/Not tampered 不变 |

#### 3.4.3 模型空间理解/采纳/检测三组汇总
- **非 disjoint 双专家样本（4张：21781、41624、1dcc、bb29；1002仅 disjoint）**：
  - 模型（最终推理及其中间决策）理解：A0 2（41624/1dcc）+ 1 未提（bb29）+ 1 虚假否认（21781）；A1 3（含21781）+ 1 虚假否认（bb29）；**A2 3（41624/1dcc/21781，其中21781为中间轮明确包含后最终重写省略）+ 1未提（bb29），无虚假否认**。
  - synthesis：A0 理解2 + 虚假否认1（21781）+ 未提1（bb29）；A1 理解2 + 未提2（21781/bb29）；**A2 理解2（41624/1dcc）+ 未提2（21781/bb29），无虚假否认**。
- **模型实际采纳**：三组 adoption 标签完全相同（not_tampered13/abstain2/trufor_only1）；21781 即使理解包含仍 not_tampered，41624/1002 仍弃权，说明本轮只改善表达与投递，不改善采纳策略。
- **最终检测**：三组逐图 verdict/local 完全一致，总体/局部/定位/误报/弃权指标均无变化（correct9/wrong4/abstain3；local correct10/FN4/abstain2/FP0；定位均值不变）。
- **Synthesis 作用域**：11/11 单专家 A2 synthesis prompt SHA 与 A0 完全一致（A1 每图+40 tokens 的问题消失）；5/5 双专家保留一个 compact spatial block（含 1002 仅 disjoint 的归组）；A2 synthesis 输入相对 A0 仅增加 2,423 tokens（5张双专家平均 +485），这些空格用于补齐 A0 原本缺失的实际掩码双向覆盖/包含方向/区域响应；无重新判定标签。

## 4. 剩余问题与是否建议合并
### 4.1 剩余问题
1. **检测性能未因精简而提升**：A2 三组检测结果完全不变；本批16图仍是总体 correct9/wrong4/abstain3、局部 FN4/abstain2（21781等4编辑漏检、41624/1002弃权）。本轮按用户要求仅做证据表达与投递范围优化，不新增控制器规则，不宣称检测改善。
2. **21781 的采纳仍失败且最终重写丢失空间事实**：A2 在第5轮已正确识别“PIM c4 包含 TruFor c1/c2/c3”，并说明不能等同同一编辑事实/未合并；但 LAST CHECK 后的最终重写只按未达强候选/自然结构解释，未保留包含关系，synthesis 亦省略（not_mentioned），最终仍 Real/Not tampered（漏检）。这属于既有证据采纳/高强证据反证门槛问题（AN-2/AN-3），不是本轮空间表达工程错误。
3. **bb29 partial_overlap 从“误述”降为“省略”**：A2 partial 误述检测 false（A1 true），不再说 c5 与 TruFor 无交集；但模型与 synthesis 均只讨论 c4–c1 真实 disjoint，未复述 c5–c2 partial_overlap（not_mentioned）。说明模型对 partial/weak 等非主流关系的使用仍不稳定，后续需证据采纳/提示使用优化或 SFT 层验证。
4. **Synthesis 复述完整性仍依赖模型**：A2 synthesis 41624/1dcc 正确复述 overlap，但 21781/bb29 均 not_mentioned（A2 无虚假否认，A0 有 21781 虚假否认）；无新增虚假否认不等于稳定复述全部重要关系。
5. **反馈体量虽降，但 1002 仍有模型引用检查细节**：A2 1002 的 `evidence_check_status=pass_after_correction`（A0/A1 failed），1002 仍 7 轮 Uncertain；反馈已不再重复候选数组，仍保留核心指标与指针，需保持 ledger 数值引用校验，不能把状态变化当作检测收益。
6. **配置/范围外未变**：预算/LAST CHECK/PIM 路由/专家阈值/模型权重未变，11/16 单专家样本仍只调用 TruFor（无 PIM 机会）；完整 80/260/2000 图、DTD、CAT-Net、SFT 均未开展。
7. **A2 总输入 vs A0 基本持平、并非更低**：A2 总输入 +260（+0.02%）、synthesis 输入 +2,423（+1.62%）、墙钟 +3.04%（并发调度/21781重写差异叠加），但相对 A1 分别 −9.25%、−2.58%、−11.69%，且可见 JSON/提示压缩与单专家 A0 逐字一致都达到目标；报告同时给出两方向对照，不以单一相对量夸大。

### 4.2 是否建议将 §14.175 与 §14.176 一起合并 main
- **建议在用户复核后一起合并**：§14.175 修复实际掩码关系计算/投递语义并同步 ledger/引用/审计/synthesis；§14.176 在不改变计算/阈值/合并/策略的前提下分离后台完整记录与 MLLM 紧凑表达、删除重复字段/候选 overlap 重复、限定 synthesis 空间提示到真实跨专家关系并恢复单专家 A0 输入。证据：80图离线回放 mismatch_count=0；全量测试 **2070 passed, 6 skipped, 2 warnings**（§14.176 新增10项+§14.175 既有12项及候选/覆盖回归，含单专家 synthesis A0 内容断言）；A2 16/16 0 failures、11/11 单专家 9项 checks 全等、5/5 双专家可见字段无重复、检测/工具路径/格式/审计与 A0/A1 完全一致；21781/bb29 虚假否认已消除，剩余问题为模型采纳/省略行为（记录于 KNOWN_ISSUES AP）。
- **不宣称**：检测性能提升、所有关系均被模型正确采纳或复述、完整80/260/2000泛化；本轮按用户要求**未合并 main**，仅在 `codex/spatial-evidence-coverage` 分支交付并推送。
