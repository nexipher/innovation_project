# §14.197 TruFor 证据语义、局部证据采纳与 PIM 自主复核调整报告

- **日期**：2026-12-24
- **分支**：`codex/trufor-evidence-adoption`（基于 `baseline-14.196` / `e2ee3d4f`，未合并 main）
- **运行时改动提交**：`d8599964`（后续仅增加分析/工作台/文档；本轮不改 main）
- **范围**：先完成代码分析与语义/提示/工具返回文本修改，再用原 16 张代表样本做快判 A0/A1、深判 B0/B1 对照，并补充 12 张 §14.195 跨域代表案例（8 编辑 + 4 未编辑对照）。未运行完整 60/80/260/2000 图、未 SFT、未接入新专家、未合并 main、未做第二轮提示调整。

## 一、任务边界与基线核对

- 基线 tag `baseline-14.196` 指向 `e2ee3d4f`（运行时等价 `7fc5e05b`）；`main` 与 `origin/main` 均为 `e2ee3d4f`，基准期间无独立修改。
- 从最新 main 新开 `codex/trufor-evidence-adoption`；未修改 main；保留所有历史分支、数据集、专家权重/缓存、历史评测 records/traces/GT/测量值。未纳入 Git 的受保护数据集：`dataset/{IMD2020,WildRF,Korus,Synthbuster,AIGI-Bench,CoCoGlide,...}` 及 `dataset/benchmark200_v2_preview.zip`。
- 专家缓存只提供模型实际请求的工具返回；未把未调用专家结果提前暴露给 MLLM；未复用模型历史回答/synthesis。

## 二、修改前代码核对（任务 §二 10 问）

> 完整答案见 `change_summary.md §一`，要点如下：

1. TruFor 图级分数由 `experts/trufor.py` 单次 forward 的 `score` 产出，经 `EvidenceTokenizer.tokenize` 记为 `raw_metric`/`threshold`；`model_visible` 放入 `score.value`，但图级五档方向原先只在 deep 的 `band_note`/`reading` 出现，fast 不显示；deep 返回提示与状态行又重复该数值。
2. 分数已进入模型输入（`score.value`、`threshold`、`raw_band`；deep `band_note`），但旧措辞与区域响应共用“局部篡改检测分数/candidate”描述，未明确图级“存在局部篡改嫌疑”的独立职责。
3. 区域响应五档：`<0.5 / <0.6 / <0.75 / <0.9 / >=0.9`；可靠性五档：`<0.2 / <0.4 / <0.6 / <0.8 / >=0.8`；仅 deep 候选 pack 附 `strong_candidate`、`response_band`、`reliability_band`、`per_source`。
4. `strong_candidate` 在候选 pack、`CANDIDATE_EVIDENCE_POLICY`、`JOINT_GUIDANCE`、`DEEP_CANDIDATE_DECISION_*`、`DEEP_LOCAL_EXPLANATION_*`、`controller` 的 deep 局部提示/状态提示/LAST CHECK 局部结案反馈及审计中出现；定义（TruFor 0.75/0.60、PIM 0.90）由 `candidate_policy.py` 单源提供。
5. 存在让模型把 strong 当必要条件的风险：多处 strong 优先 + §14.195 中 65/73（89.0%）含“未达强”措辞样本最终 Uncertain/Not tampered；LAST CHECK `tampered_without_strong_candidate` 也强化门槛感。
6. 存在需肉眼/命名内容变化的矛盾：旧 fast `PROMPT_TAIL_RULES` 尾部要求 mid/high-band 需 concrete content change 否则 local Uncertain；多处“需要内容支持”未同时给出允许无可见痕迹判 Tampered 的明确许可。
7. 图级证据被淹没：deep 中图级分只有短 label + 重复提示行，fast 完全无分档方向；token 候选/空间说明占比大；未明确图级分不定位/不是整图生成概率/不重复计第二专家。
8. PIM 首调/复核只有通用 `model_note` 与零散提示；缺少七类具体复核触发与“无需机械调用”清单；`DEEP_PIM_GUIDANCE` 有部分复核触发但未系统整理。
9. 存在动作冲突：旧 `_deep_local_evidence_note` 末尾“本轮必须在 verdict 中明确回答主要自有候选…”与同轮“可继续调用另一位局部专家”/每轮一动作协议并存；`_local_closing_retest_note` 相对条件化。
10. 快判/深判各维护一套重叠/冲突措辞（strong、可靠性、视觉反证、同区、PIM、弃权）；fast 还经 `restore_fast_prompt` 回退部分旧措辞且旧 tail 有 mid/high-band 内容变化限制；需抽共享语义层。

## 三、代码与提示修改摘要

> 逐文件/函数、旧提示替换/删除清单、完整 prompt before/after/diff 见 `change_summary.md §三`、`prompt_before/`、`prompt_after/`、`prompt_diff/`。

### 3.1 共享证据语义（fast/deep 单源）
- 新增 `mllm/evidence_semantics.py`：明确 TruFor 三指标职责与图级五档方向；局部证据采纳 6.1–6.6；PIM 自主复核 7.1–7.3；条件化结案/调用。
- 沿用既有五档边界、标签、`strong_candidate` 定义与所有原始数值；不写统计数字进运行时提示、不按样本/数据集/GT 分支。

### 3.2 提示与工具返回变化
- **系统提示大小/hash（tools=probe,trufor,pim）**：

| 提示 | 修改前 | 修改后 | 变化 |
|---|---|---|---|
| fast system | 27,754 chars / `7d4bfa117fab7a84` | 33,167 chars / `bbe0e3e86fce3431` | +5,413 (+19.5%) |
| deep system | 44,569 chars / `8270f418371e3fea` | 45,833 chars / `9f36f652cdb7e524` | +1,264 (+2.8%) |
| synthesis | 1,865 chars / `aad42ae1eeb5f3dd` | 1,992 chars / `476b1bfb677b9414` | +127 (+6.8%) |

- **替换/删除的旧提示**：
  - 删除 fast tail “A mid-band anomaly score…without same-region reliability and a concrete content change, use local Uncertain / A high-band score in a non-content area is also a candidate, not Tampered”。
  - 删除/替换 deep 多处重复 strong/可靠性/同区/视觉反证长篇定义，改为共享语义引用；保留 heading 与必要审计字段说明。
  - deep 局部返回提示“本轮必须在 verdict 中明确回答主要自有候选”替换为条件化“如果决定结案…；如果仍有能改变结论的具体疑点，可以继续调用…”。
  - `_state_line` 不再重复分数值/方向；`_state_note` 局部定义压缩并指向系统提示共享语义；LAST CHECK 反馈 strong 非必要/高响应中低可靠可用。
- **tokenizer（不新增 token 键）**：`trufor_score_band_meaning` 提供五档方向；fast/deep 均投递 `band_note` 与方向 `reading`；PIM 明确无图级分/无可靠性/无置信图且 threshold 非图级阈值；候选 note/artifact_meaning 说明响应/可靠性/strong 关系；局部 token JSON 键按“图级概况→候选/空间→视觉附件→后续提示”排序（视觉附件内容/顺序/预处理不变）。
- **synthesis 提示**：仅补充三指标职责与“不乘/不当独立专家/非强与中低可靠高响应仍可支持”说明，不改输入结构/裁决。
- **控制器行为变化**：无阈值/验证/采纳/预算/轮次/调用策略变化；仅模型可见文本、证据提示字段归属与重复信息精简；fast 返回提示增加自有/他专家归属区分；所有结构化审计字段保留。

## 四、代码级验证

- 新增 `tests/test_evidence_semantics_14197.py`（13 tests）：三指标区分、五档方向、高响应中低可靠不无效、低图级不排除局部、无可见痕迹可判 Tampered、PIM 自主首调/复核清单、无旧冲突/强制动作、真实缓存 d079 token 经 `model_visible` + `build_messages` 渲染、实际 mock 控制器 fast/deep 工具返回/状态提示/条件化动作、无样本/数据集/GT 分支扫描等。
- 更新受影响旧测试（仅针对被替换的提示/状态文本/旧 hash）：`test_evidence_tokenizer.py`、`test_legacy_fast_policy.py`、`test_original_image_context_14185.py`、`test_deep_local_hint.py`、`test_fast_real_guard.py`、`test_controller_v3.py`、`test_deep_review_delivery_14138.py`、`test_spatial_evidence_coverage_14175.py` 等；未删除断言，改为验证新语义。
- **专项**：`tests/test_evidence_semantics_14197.py` 13 passed；相关提示/控制专项 163 passed。
- **全量 pytest**：代码定稿首次 `python -m pytest -q` → **2206 passed, 6 skipped, 2 warnings in 87.19s**；删除误复制到交付目录的测试副本、避免重复收集后最终重跑 → **2206 passed, 6 skipped, 2 warnings in 87.31s**（日志 `tests/pytest_14197_full.txt`）。

## 五、代表样本实验设计与配置

### 5.1 冻结清单
- **原 16 图**：复用 `sft_data/original_image_context_14185_20261223/manifests/samples_16_original.json`（§14.185/§14.189/§14.192 同一批 16 张；8 编辑 + 8 未编辑，含真实图与整图生成/局部编辑）；路径/顺序/GT/mask 核对后冻结为 `manifests/samples_16.json`（sha256 `08b3595a...`），未改图/缓存。
- **跨域 12 例**：在执行新版推理前从跨域 80 图历史数据冻结 `manifests/samples_cross12.json`（`frozen_manifest.json` 记录理由/GT/路径/mask/sha）：8 编辑（COVERAGE 2、OpenForensics 3、AIForge-Doc-v2 1、FakeFlickr 1、COVERAGE 1）+ 4 未编辑对照（AIForge-Doc-v2 2、COVERAGE 1、FFHQ-FM-Diffusion 1）；覆盖强证据被否决、强证据附近 Uncertain/Not tampered、低图级/可靠性有限但定位正确、中图级真实图误报风险、文档/人脸/自然/复制移动/生成式编辑类型与正确排除对照。清单执行后不按结果替换。
- 历史基线 A0/B0 不使用旧 main `fbe1c65b` 成绩，而是从 `baseline-14.196`（`e2ee3d4f`，运行时等于 `7fc5e05b`）的独立 worktree `/root/autodl-tmp/innovation_project_baseline_14196` 重新运行；同一样本、同一模型/后端/参数/输入/专家缓存/批次、相同 GPU。

### 5.2 模型、专家缓存与推理配置
- 模型：`Qwen/Qwen3-VL-8B-Instruct` revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`，BF16，非 Thinking，无 LoRA，greedy（temperature 0/do_sample false）；deep investigation max_new_tokens=2048、synthesis=1024；fast max_new_tokens=1024。
- 专家：仅注册工具池 probe/trufor/pim；TruFor/PIM 缓存只返回模型实际调用工具对应的结果；未调用专家不提前投递给 MLLM；probe 使用对应冻结 probe cache；三个数据集缓存路径与 sha 见 `baseline_config.json`；28 个案例的 TruFor/PIM 缓存文件均核对存在。
- **深判**：vLLM 0.35.0 HTTP 服务（`/root/autodl-tmp/vllm_env_14164/bin/vllm`），并发 4；Prefix Cache on；Batch Invariance on；FLASH_ATTN；max_model_len 65536；gpu_memory_utilization 0.78；max_num_seqs 4；max_num_batched_tokens 8192；limit_images 16；mm_processor_cache_gb 4.0；seed 0；kv_cache_dtype auto；enforce_eager false；LAST CHECK 与 candidate_exclusion 默认正式配置开启；`--log-submit-events`。A0/B0 基线代码与 A1/B1 新代码使用相同命令，仅代码根目录/输出目录不同。
- **快判**：`fast_batch_c6` 已验证批量配置（shared_batch、concurrency/max_batch=6、batch_window 500ms、memory_profile auto、length_similarity_ratio 2.0、memory_safe/image_cache/preprocess_cache 开、release_mode none），Transformers 串行等价基线不启用额外功能；FIRST LOOK/LAST CHECK/fast_real_guard/candidate_exclusion 保持默认关闭。
- 输出与运行元数据：`fast/{A0,A1}/`、`deep/{B0,B1}/`、`cross_domain_cases/{B0,B1}/`（含 records/traces/run_meta/runner.log）；`baseline_config.json`、`experiment_config.json` 记录命令、hash 与冻结清单。

## 六、指标与归因口径（运行前固定）

- **快判**：总体正确数/准确率（verdict 与 GT overall 相同）；Real正确/误报/弃权；Fake检出/漏检/弃权；总体弃权率；平均专家调用、PROBE/TruFor/PIM 调用次数；首调次数；单专家正确结案数；强 PROBE 后继续调用数；强 TruFor 后直接正确结案数（记录口径：TruFor 为最后调用且图级分≥0.8 且总体判对；fast 不输出局部正式字段，不按局部指标扣分）；格式重试/截断/系统失败；输入/输出 tokens；单图与墙钟耗时、吞吐；快判不输出深判 `local_manipulation`，工作台按总体 verdict 与报告解读。
- **深判**：使用 `utils/eval_metrics.dual_metrics`（raw / system_formally_valid 同分母）：总体准确率/错误/弃权；局部准确率；edited/unedited 弃权率；局部 TP/FP/FN（TP=edited 且 formal local=Tampered；FP=unedited 且 Tampered；FN=edited 且非 Tampered，含 Uncertain/系统失败）；Precision=TP/(TP+FP)、Recall=TP/edited_n、F1；both_correct；bbox IoU/mask IoU（分母全部 edited，缺失/失败=0）；loc_hit=bbox IoU≥0.1；分数据集；候选采纳/强证据/中低可靠采纳；PIM 调用与贡献；首裁前主动调查/LAST CHECK 依赖；独立 synthesis 状态与长度；工程失败/成本。
- **作用域定义（仅离线分析，不写入运行时规则）**：
  - `图级高` = TruFor image_score ≥0.8（现有五档“很强”）；`图级中等` = [0.4,0.8)；`图级低` = <0.4。
  - `区域高` = 候选 mean_response ≥0.75；`可靠性高` = 同区 reliability ≥0.60（沿用现有 strong 阈值，不新增 runtime 阈值）；`可靠性较低` = <0.60。
  - 图级分层：`图级高+区域高+可靠性高`、`图级高+区域高+可靠性较低`、`图级高+无明确强候选`、`图级中等+孤立强候选`（中图级且高响应候选≤1且存在强候选）、`图级中等其他`、`图级低+区域强响应`、`图级低+区域弱响应`、`无TruFor测量`；另叠加 `TruFor与PIM同区支持`（实际空间关系非 disjoint）与 `TruFor与PIM空间冲突/无重叠`。
  - 分层统计均基于模型实际收到/实际调用的证据链（非把未调用专家缓存当作模型已知），仅用于离线归因。
- **候选采纳**：读取 trace metadata `candidate_adoption_audit.candidates` 的 `adopted_as_tampered`/`cited_in_final_suspicious_regions`/`referenced_in_final_text`/`outcome_class`；用 GT mask 离线判定候选 bbox 是否命中（bbox IoU≥0.1）与 IoU；区分 correct_adoption（采纳且命中）、wrong_adoption（采纳但未命中）、strong hit rejected、non-strong hit rejected、high-response/lower-reliability 被采纳情况。
- **PIM 贡献**：读取 `investigation_events` 中 PIM 请求触发（proactive_investigation / post_verdict_autonomous / last_check_retest），结合 token 中 PIM 自有响应/同区空间关系/GT 命中、调用前后 verdict/local 变化与正确性；**不把前后相关性当独立因果收益**；未调用专家缓存与历史 PIM 命中明确标注“离线参考，模型本轮不可见”。
- **变化归因**：仅跨相邻基线/新版配对比较；所有结论变化样本在 `analysis/changed_cases.md` 保留关键原文；区分专家未给证据/证据未入上下文/模型误解/理解但未采纳/过度采纳/调查不足/工程校验失败。

## 七、交付物索引

- 冻结清单/配置：`frozen_manifest.json`、`baseline_config.json`、`experiment_config.json`、`manifests/samples_16.json`、`manifests/samples_cross12.json`。
- 提示词：`prompt_before/`、`prompt_after/`、`prompt_diff/`、`change_summary.md`。
- 运行：`fast/{A0,A1}/`、`deep/{B0,B1}/`、`cross_domain_cases/{B0,B1}/`（records/traces/run_meta/runner.log）；工作台数据来自这些真实运行，不用历史模型回答代替。
- 分析：`analysis/summary.json`、`per_image.csv`、`changed_cases.md`、`evidence_adoption.csv`、`pim_contribution.csv`、`cost_comparison.csv`、`stratified_summary.csv`、`message_lengths.json`。
- 审核工作台：`review/index.html` + `review/wb_data.js` + `review/assets/`；`review_14197.zip` + `.sha256`。
- 测试：`tests/test_evidence_semantics_14197.py`（同时复制到交付 `tests/` 目录）、全量 pytest 日志。

## 八、阶段一：原 16 张代表样本结果

### 8.1 快判 A0 vs A1（fast，16 图，8 编辑/8 未编辑；其中 4 真实图、4 整图生成未编辑）

| 指标 | A0 baseline-14.196 | A1 §14.197 | 变化 |
|---|---:|---:|---:|
| 总体正确 | 16/16 (1.0000) | 16/16 (1.0000) | 0 |
| 总体错误 / 弃权 | 0 / 0 | 0 / 0 | 0 |
| Real 正确 / 误报 / 弃权 | 4 / 0 / 0 | 4 / 0 / 0 | 0 |
| Fake 检出 / 漏检 / 弃权 | 12 / 0 / 0 | 12 / 0 / 0 | 0 |
| 首调工具 | probe 16 | probe 16 | 0 |
| 专家调用总数（均值） | 22 (1.375) | 21 (1.3125) | −1 |
| PROBE / TruFor / PIM 调用 | 16 / 5 / 1 | 16 / 5 / 0 | PIM −1 |
| 单专家正确结案 | 11 | 11 | 0 |
| 强 PROBE 后继续调用 | 0 | 0 | 0 |
| TruFor 高分(≥0.8)直接正确结案 | 1 | 1 | 0 |
| 格式重试 / 截断 / 协议违规 / 系统失败 | 32 / 0 / 0 / 0 | 30 / 0 / 0 / 0 | retries −2 |
| 输入 / 生成 tokens | 674,509 / 8,877 | 704,449 / 8,525 | +4.4% / −4.0% |
| 单图 elapsed 总计 / 均值 / 中位 | 1468.0s / 91.75s / 84.42s | 1593.9s / 99.62s / 90.16s | +8.6% 均值 |
| 批量 wall / 吞吐（runner） | 297.99s / 193.3 图/h | 292.58s / 196.9 图/h | −1.8% / +1.8% |

- 快判 16 图标签 16/16 不变；唯一工具变化为 A0 在 `mnw__Real__DIV2K_valid_HR__0824__q95` 多调用一次 PIM（A1 未调用），两臂最终均 Real 正确；无新增/减少总体错误或弃权。
- 快判 `format_retries` 较多（A0 32、A1 30）在首个合法输出前模型常直接输出 `<verdict>` 而缺 `<planning>`/`<reasoning>` 包裹，重试后恢复；两臂均无截断/协议违规/系统失败，非本轮引入（A0 基线同现）。A1 的 PIM 减少 1 次、生成 token 略降，但每 token 证据块包含更明确三指标/分档信息导致输入 token 增加；墙钟基本持平。
- 快判本轮**没有观察到 16 图整体结论变化**；由于 16 图 Fake 主要由高 PROBE 直接支持，快判局部证据语义改动的收益需在跨域案例（较低 PROBE/局部证据主导）及 §14.198 配对回归中继续观察。

### 8.2 深判 B0 vs B1（deep，16 图，8 编辑/8 未编辑；其中真实 4、整图生成未编辑 4）

| 指标（formal valid；raw 另注） | B0 baseline-14.196 | B1 §14.197 | 变化 |
|---|---:|---:|---:|
| 总体正确 / 准确率 | 13/16 (0.8125) | 13/16 (0.8125)（raw 13/16；1 个系统失败见下） | 0 |
| 总体错误 / 弃权 / 系统失败 | 2 / 1 / 0 | 1 / 1 / 1 | 错误−1，系统失败+1 |
| Real 正确 / 误报 / 系统失败 | 2 / 2 / 0 | 2 / 1 / 1 | 误报−1 变为系统失败 |
| 局部正确 / 准确率 | 9/16 (0.5625) | 8/16 (0.5000) | −1 |
| 局部 TP / FP / FN / TN | 6 / 3 / 2 / 3 | 5 / 3 / 3 / 3 | TP−1，FN+1 |
| 局部 Precision / Recall / F1 | 0.6667 / 0.7500 / 0.7059 | 0.6250 / 0.6250 / 0.6250 | 下降 |
| edited 检出率 / unedited FP率 | 0.7500 / 0.3750 | 0.6250 / 0.3750 | 检出下降 |
| edited / unedited 弃权 | 0 / 2 | 1 / 1 | — |
| both_correct | 9 | 8 | −1 |
| loc_hit / 8 edited | 4 (0.5000) | 4 (0.5000) | 0 |
| bbox IoU / mask IoU（分母8 edited） | 0.4159 / 0.3251 | 0.3220 / 0.2720 | 下降 |
| 专家调用均值 | 32 / 16 = 2.0000 | 32 / 16 = 2.0000 | 0 |
| PIM 实际调用样本 | 2（67476 post_auto、026_bird proactive_after_tool） | 2（51724_authentic proactive_after_tool、303_Midjourney post_auto） | 0（样本不同） |
| 模型轮次均值 | 4.125 | 4.125 | 0 |
| 格式重试 / 截断 / 协议违规 | 0 / 0 / 0 | 2 / 2 / 0 | retries +2、truncated +2 |
| synthesis completed | 16/16 | 15/16（1 系统失败跳过） | −1 |
| 输入 / 生成 tokens | 1,092,677 / 25,502 | 1,096,622 / 25,818 | +0.4% / +1.2% |
| 单图 elapsed 均值 / 中位 | 130.33s / 127.39s | 123.96s / 109.41s | −4.9% / −14.1% |
| 批量 wall | 588.48s | 532.10s | −9.6% |

- 逐图变化（详见 `analysis/per_image.csv` / `changed_cases.md`）：
  - **改善**：`mnw__Real__DIV2K_valid_HR__0824__q95`（真图误报）B0 Fake/Tampered → B1 Real/Not tampered（正确修正）；`eb_gen_026_bird__edited` B0 Tampered但引用未命中GT → B1 Tampered且引用命中GT（bbox IoU 0.57/mask 0.509，定位改善）；`eb_gen_026_bird__original` B0 Fake/Uncertain → B1 Fake/Not tampered（局部正确）。
  - **退化/新误报**：`eb_gen_024_cat__edited` B0 Tampered正确 → B1 Fake/Not tampered（漏检，模型以“原图内容自然/无可见拼接缝”否决 medium rel 高响应）；`genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` 真图 B0 Real/Not tampered正确 → B1 Fake/Tampered 新误报（模型称无人机主体高响应+视觉疑点，medium rel 0.463 未达强仍采纳）；`genimage__Midjourney__303_midjourney_198__q95` 整图生成未编辑 B0 Fake/Not tampered正确 → B1 Fake/Tampered（模型将“local Tampered→overall Fake”误写为反向“overall Fake→局部必须 Tampered”，并调用PIM形成同区弱重合仍不足）；`autosplice__51724__authentic` 真图 B0 Fake/Tampered & B1 Fake/Tampered 仍误报，但 B1 调用了PIM且最终 validation `same_region_citation` 纠正两次失败，formal 记录为系统失败（`correction_evidence_reference_failed`；raw仍Fake/Tampered错误）；`autosplice__51724__edited` B0 Fake/Tampered正确 → B1 Fake/Uncertain（漏检）；`eb_gen_110_gecko__edited` B0 Uncertain/Not tampered → B1 同（仍漏检）。
  - **未变**：`0858` 真图正确；`columbia19`、`44747`、`67476`、`55762` 编辑保持 Tampered（其中 67476 bbox IoU 0.845→0.168 但仍≥0.1）；`836` 生成未编辑仍误报 Tampered（强镜框/镜腿候选）；`303?` 已列；`024/026 original` 局部同/改善。
- 强证据采纳/中低可靠采纳（`evidence_adoption.csv` 摘要）：
  - B0 交付候选 42，命中GT候选9；correct_adoption 7、wrong_adoption 14；strong候选7（onGT 2，均采纳；offGT adopted 3）；高响应+较低可靠性候选10，采纳8（正确采纳4）；非强命中GT 7，采纳5/拒绝2。
  - B1 交付候选41，命中GT 8；correct_adoption 4、wrong_adoption 11；strong候选7（onGT 2，均采纳；offGT adopted 3）；高响应+较低可靠性候选9，采纳3（正确采纳1）；非强命中GT 6，采纳2/拒绝4。B1 未提升强证据采纳（强命中原本已全采），反而减少中低可靠/非强真命中采纳并产生新错误采纳；与 3aac/303 过度采纳一致。
- **重要工程边界发现（未改运行时校验）**：B1 `51724 authentic` 的模型理由句同时出现 “同区可靠性” 字段措辞与 “PIM 未在该区域提供佐证…不能否定 TruFor…”；既有 `_same_region_citation_findings` 把 “同区可靠性” 中的“同区”与双专家名/支持 Tampered 同窗口匹配，判 `same_region_citation`，纠正重试仍复述，最终 `correction_evidence_reference_failed`。这是既有验证器的自然语言边界（不是本轮修改的校验逻辑；本轮明确不改校验/采纳保护），已登记 KNOWN_ISSUES §BD；评测同时报告 raw 与 formal，不把系统失败混入主动弃权。
- raw 口径 B1：overall 13/16（错误2、弃权1）、local TP5/FP4/FN3、P0.5556/R0.625/F1 0.5883、loc_hit 4、bbox .322/mask .272；formal valid 仅因 `51724 authentic` 的 `correction_evidence_reference_failed` 少计 1 个 raw FP 并多计 1 个系统失败，raw/valid 其余一致。B1 没有新增系统失败以外的协议/格式失败；2 次截断为最终纠正/重试输出截断，已计入 retries/truncated。
- 16 图小样本结论：B1 在 0824 真图误报与 026 bird 定位上有改善，但新增 3aac 真图误报、303 生成未编辑误报，并丢失 024 cat 编辑检出；局部 TP/F1 下降。**不支持仅凭 16 图宣称整体提升**；需结合跨域 12 例与后续 §14.198 完整回归。

## 九、阶段二：跨域 12 代表案例结果（定向案例，不作独立泛化成绩）

| 指标（formal valid） | B0 baseline-14.196 | B1 §14.197 | 变化 |
|---|---:|---:|---:|
| 总体正确 / 准确率 | 6/12 (0.5000) | 8/12 (0.6667) | +2 |
| 总体错误 / 弃权 / 系统失败 | 6 / 0 / 0 | 4 / 0 / 0 | −2 错误 |
| Real 正确 / 误报 | 4 / 0 | 3 / 1 | 误报 +1 |
| 局部正确 / 准确率 | 4/12 (0.3333) | 5/12 (0.4167) | +1 |
| 局部 TP / FP / FN / TN | 0 / 0 / 8 / 4 | 4 / 1 / 4 / 1 | TP+4，FP+1，FN−4，TN−3 |
| 局部 Precision / Recall / F1 | — / 0.0000 / — | 0.8000 / 0.5000 / 0.6154 | 提升 |
| edited / unedited 弃权 | 1 / 0 | 1 / 2 | 未编辑弃权 +2（1feeab、ba155） |
| both_correct | 4 | 5 | +1 |
| loc_hit / 8 edited | 0 (0.0) | 5 (0.6250) | +5 |
| bbox IoU / mask IoU（分母8 edited） | 0.0000 / 0.0000 | 0.4860 / 0.4140 | +0.486/+0.414 |
| 专家调用均值 | 24 / 12 = 2.0000 | 25 / 12 = 2.0833 | +1 调用（last_check PIM） |
| 模型轮次均值 | 4.9167 | 4.4167 | −0.5 |
| 格式重试 / 截断 | 3 / 3 | 0 / 0 | −3/−3 |
| 输入 / 生成 tokens | 966,779 / 24,986 | 797,676 / 15,737 | −17.5% / −37.0% |
| 单图 elapsed 总计 / 均值 / 中位 | 1753.6s / 146.14s / 123.11s | 1155.0s / 96.25s / 90.77s | −34.1% 均值 |
| 批量 wall（pilot8+eval30x4） | 319.93 + 258.33 = 578.26s | 222.24 + 117.86 = 340.10s | −41.2% |
| synthesis completed | 12/12 | 12/12 | 0 |

- **定向案例改善（核心验收目标）**：
  - `11875088637fdf1f488b`（COVERAGE 平移，TruFor strong .972/.816 onGT）：B0 Fake/Not tampered（错误否决）→ B1 **Fake/Tampered，定位命中 bbox IoU .935 / mask .823**；报告明确采用“高响应+高可靠性可独立支持局部编辑，即使未见可见痕迹”。
  - `81a965c731e831c4655e`（OpenForensics 人脸，strong .960/.950）：B0 Real/Not tampered → B1 **Fake/Tampered 命中**（bbox .924 / mask .701）；PROBE 低分不再否定局部证据。
  - `3ec3e624d6466fdbb052`（OpenForensics，strong .907/.801 与 .899/.775）：B0 Real/Uncertain → B1 **Fake/Tampered 命中**（bbox .322 / mask .415）。
  - `3c8f31eb3b9336ae10e0`（AIForge 文档，图级 .991、strong .890/.673）：B0 Real/Not tampered → B1 **Fake/Tampered 命中**（bbox .734 / mask .734）。
  - `d079f9cff5713a4fd680`（COVERAGE 缩放，strong .943/.936 onGT）：B0 Real/Not tampered → B1 Real/**Uncertain**（仍非 Tampered，局部标签未接受，但引用区域命中GT bbox .974/mask .64，属**部分改善**；reasoning 仍以“毛绒质感自然”与“无具体结构解释”为由保留 Uncertain）。
- **未改善/退化**：
  - 真图新误报 `9b01b82a9ae23a2dae71`（FFHQ-FM-Diffusion 真实未编辑）：B0 Real/Not tampered → B1 **Fake/Tampered**；TruFor c1 响应 .827 / 可靠性 .535（高响应、中低可靠、非强），模型以“原图内容与异常响应吻合、无自然结构可解释”采纳并强制总体 Fake（尽管 PROBE 低分）——属于高响应中低可靠过度采纳，是明确新增真实图误报。
  - 真实未编辑弃权增加：`1feeab705e89f06968c9`（COVERAGE 真图）B0 Real/Not tampered → B1 Real/Uncertain（LAST CHECK 调用 PIM：TruFor c1 .906/.395 vs PIM c4 .816 且 disjoint，模型保留 Uncertain）；`ba1554363982663d0959`（AIForge 真文档）B0 Real/Not tampered → B1 Real/Uncertain（TruFor .761图级、c2/c3 .787/.366/.368 未达强；模型认为证据不足）。这两张真实图没有变成 Fake，但局部正确率下降且增加一次 PIM 调用。
  - `9160511fbf1d8b879e2e`（OpenForensics，非强 c3 .860/.468）：B0/B1 均 Real/Not tampered；仍以自然面部/噪声解释拒绝。
  - `b2ca746917ec74921c37`（FakeFlickr，onGT c1 .848/.355 非强低可靠）与 `7f1614ff5ac79928a721`（COVERAGE，onGT .630/.468）：B0/B1 均未采纳（B1 b2ca 明确说“高响应+中低可靠仍可支持，但需结合具体内容；无具体编辑痕迹故不支持”）；`b2ca` 仍未调用 PIM（历史缓存有 PIM 命中，但模型本轮不可见）。
  - `bb29d2110f918ca9a06d` 真文档：B0/B1 均 Real/Not tampered 正确排除。
- **候选采纳/强证据**：跨域 B0 delivered 34、onGT候选8；correct_adoption 0、wrong_adoption 0；strong候选8（onGT 6），**strong_on_gt_adopted 0/6**；高响应中低可靠6采纳0；非强 onGT 2采纳0。B1 delivered 35、onGT 8；correct_adoption 5（对应4个正确Tampered样本，其中3ec3两个强候选均采纳）、wrong_adoption 8；strong onGT 6采纳 **5/6=83.3%**，强offGT采纳0；高响应中低可靠6采纳1（正确采纳0，即9b01错误采纳）；非强 onGT 2拒绝2（b2ca/7f161）、采纳0。强证据采纳显著提升，但高响应中低可靠正确采纳未提升（b2ca/7f161仍拒绝），且出现1次错误采纳（9b01）。
- **PIM 贡献（跨域）**：B0 0 次 PIM；B1 1 次 PIM（1feeab，LAST CHECK 触发，PIM 自有响应 .816、与 TruFor disjoint；结果从正确 Not tampered 变为 Uncertain，无新增误报但增加成本/降局部正确）；其余 11 例未调用 PIM。不能将 1feeab 的变化归为 PIM 独立收益；明确记录“未调用专家缓存不等同模型可见”，b2ca 历史 PIM 命中不作为本轮收益。
- **分层观察（跨域，仅离线）**：图级高+区域高+可靠性高 6 例（3c8f,d079,118750,81a9,3ec3,9160）B0 0 correct_adoption、5 wrong_rejection、1 abstain；B1 4 correct_adoption、1 wrong_rejection（9160）、1 abstain（d079），整体正确1→4。图级中等/低等层样本少，不能外推；9b01 属于图级中等（.602）+ 高响应中低可靠错误采纳。
- **与16图合并（28例，仅作方向性参考，不是独立泛化）**：
  - overall B0 19/28 (0.6786) → B1 21/28 (0.7500)；raw 错误 8→6、弃权 1→1；valid 错误 8→5、弃权 1→1、系统失败 0→1。真实图 raw 正确 6/8→5/8、raw FP 2→3（valid FP 仍2，51724_authentic 由 raw FP 转为系统失败；B1 新 FP 为 3aac、9b01，B0 的 0824 FP 已修正）。
  - local_correct 同为 13/28=.4643；raw TP 6→9、FP 3→5、FN 10→7、TN 7→4；valid TP 6→9、FP 3→4、FN 10→7、TN 7→4（差异来自 51724_authentic 系统失败）。raw P .6667→.6429、R .375→.5625、F1 .48→.60；valid P .6667→.6923、R .375→.5625、F1 .48→.6207；loc_hit 4→9；bbox IoU .2079→.404；mask IoU .1626→.343。
  - 强 onGT 采纳 2/8（25%）→7/8（87.5%）；高响应+较低可靠性采纳 8→4（正确采纳4→1）；非强 onGT 采纳5→2。**结论是定向强证据采纳与定位明显改善，但以真实图/未编辑误报与弃权、非强真命中采纳下降为代价；local 正确数未变，净收益在小样本上不一致，不能宣称整体性能已提升。**

## 十、补充：跨域 12 例快判 A0 vs A1（可选对照，12 图：8 编辑/4 未编辑）

| 指标（fast） | A0 baseline-14.196 | A1 §14.197 | 变化 |
|---|---:|---:|---:|
| 总体正确 / 准确率 | 9/12 (0.7500) | 11/12 (0.9167) | +2 |
| 总体错误 / 弃权 / 系统失败 | 3 / 0 / 0 | 1 / 0 / 0 | −2 |
| Real 正确 / 误报 | 4 / 0 | 4 / 0 | 0（无误报） |
| Fake 检出 / 漏检 | 5 / 3 | 7 / 1 | +2 / −2 |
| 首调工具 | probe 12 | probe 12 | 0 |
| 专家调用总数（均值） | 24 (2.0000) | 22 (1.8333) | −2 |
| PROBE / TruFor / PIM 调用 | 12 / 10 / 2 | 12 / 10 / 0 | PIM −2 |
| 单专家正确结案 | 2 | 2 | 0 |
| 强 TruFor 后直接正确结案（记录口径） | 3 | 5 | +2 |
| 格式重试 / 截断 / 协议违规 / 系统失败 | 23 / 0 / 0 / 0 | 20 / 0 / 0 / 0 | retries −3 |
| 输入 / 生成 tokens | 629,135 / 8,945 | 648,900 / 8,421 | +3.1% / −5.9% |
| 单图 elapsed 总/均/中位 | 1181.0s / 98.42s / 106.25s | 1158.0s / 96.50s / 94.08s | −1.9% 均值 |
| 批量 wall（pilot8+eval30x4） | 160.54 + 124.33 = 284.87s | 172.92 + 105.19 = 278.11s | −2.4% |
| synthesis（fast 不调用） | — | — | — |

- 逐例变化：A0 3 个错误为 `3c8f31eb`（文档，Real→A1 Fake 正确）、`9160511f`（OpenForensics，Real→A1 Fake 正确）、`7f1614ff`（COVERAGE 低图级，A0/A1 均 Real 错误）；其余 9 例 verdict 一致。A1 无新增错误、真实图 4/4 无新增误报；PIM 调用由2降为0（A0 在 bb29、ba155 两次 PIM 未见 verdict 收益）；说明快判共享语义在低 PROBE/文档/人脸跨域上也有正向信号，同时保持真实图保守性。注意 fast 只评总体，不输出局部正式字段；跨域 12 例为定向案例，不作泛化结论。

## 十一、运行时实际消息长度与提示膨胀核对

实际 trace 渲染长度统计（`analysis/message_lengths.json`；同一组样本内按消息类型均值）：

| 消息类型 | 16 图 A0→A1（fast） | 跨域12 A0→A1（fast） | 16 图 B0→B1（deep） | 跨域12 B0→B1（deep） |
|---|---:|---:|---:|---:|
| TruFor 返回提示 chars | 414.2 → 213.8 (−48.4%) | 416.8 → 213.7 (−48.7%) | 1673.9 → 459.0 (−72.6%) | 1774.8 → 476.5 (−73.2%) |
| PIM 返回提示 chars | 514 (n=1) → 无调用 | 538 (n=2) → 无调用 | 2159.0 (n=2) → 619.5 (n=2) (−71.3%) | n=0 → 736 (n=1) |
| 状态提示 chars | 898.4 → 815.0 (−9.3%) | 949.5 → 828.6 (−12.7%) | 1083.2 → 945.9 (−12.7%) | 1047.5 → 947.6 (−9.5%) |
| TruFor token JSON chars | 8395.0 → 9767.6 (+16.4%) | 8903.0 → 10279.6 (+15.5%) | 11990.7 → 13197.4 (+10.1%) | 13819.2 → 14230.0 (+3.0%) |
| 单会话 input tokens 合计 | 674,509 → 704,449 (+4.4%) | 629,135 → 648,900 (+3.1%) | 1,092,677 → 1,096,622 (+0.4%) | 966,779 → 797,676 (−17.5%) |

- 系统提示：fast 27,754→33,167（+19.5%）、deep 44,569→45,833（+2.8%）、synthesis 1,865→1,992（+6.8%）；通过删除旧冲突/重复段落，deep 几乎持平，fast 增量来自必须共享的三指标/采纳/PIM 规则。
- 返回提示/状态提示显著缩短；token JSON 因补充三指标方向、分档语义略增；跨域 deep 输入 token 大幅下降主要来自轮次/截断减少（4.92→4.42 turns、3 次截断→0），不是单条 token 变短。

## 十二、PIM 自主复核与实际贡献

- **16 图 deep**：B0 PIM 调用 2 例（67476 post_auto、026_bird proactive_after_tool）；B1 调用 2 例（51724_authentic proactive_after_tool、303_Midjourney post_auto）；新增2/减少2/不变12。移除 67476 与 026_bird 的 PIM 后两例仍正确 Tampered（026_bird 定位反而命中GT，67476 bbox IoU下降但≥0.1）；新增 51724_authentic 的 PIM 未形成自有响应且最终触发系统失败（raw仍Fake/Tampered错误），新增 303_Midjourney 的 PIM 自有响应 .749 与 TruFor 同区 inclusion/containment，但模型最终以“overall Fake→local Tampered”错误逻辑结束，PIM未纠正误报且增加成本。
- **跨域 12 图**：B0 0 次；B1 1 次（1feeab last_check，PIM 自有 c4 .816，与 TruFor c1 .906/.395 disjoint；模型保留 Uncertain；无新增FP但局部由正确 Not tampered 变 Uncertain）。
- **结论**：本轮新增 PIM 调用未观察到明确正确收益（新增3例：2例错误/无收益 + 1例只带来谨慎弃权/降正确；移除2例未损失正确性）；PIM 自主复核仍缺“指向具体疑点并改变判断”的可靠证据，不能仅以调用次数评价；需在 §14.197 后续/§14.198 继续分析 PIM 路由与价值。未调用专家的离线缓存（如 b2ca 历史 PIM 命中）始终视为模型本轮不可见，不计为收益。

## 十三、分层与候选采纳结果（离线）

- `analysis/stratified_summary.csv` 与 `analysis/summary.json` 的 `layers` 汇总：
  - **跨域 12**：`trufor_high_region_high_rel` 6 例（编辑，强响应高可靠）：B0 correct_adoption 0、wrong_rejection 5、abstain 1；B1 correct_adoption 4、wrong_rejection 1（9160511f）、abstain 1（d079）；强候选命中采纳 0/6→5/6，是本轮核心改善。`图级中等/低` 层样本少，B1 在 `9b01`（真图，图级中 .602 + 高响应中低可靠）出现新错误采纳；`b2ca/7f161` 中低可靠真命中仍未采纳。
  - **16 图**：高层仅 3 例，样本量不足；B1 在低图级强响应层出现 3aac/303 新误采纳与 0824 修正；不支持按层外推总体。
- `analysis/evidence_adoption.csv` 记录每个交付候选的响应/可靠性/strong/GT命中/引用/采纳/分类；summary 汇总见 8.2 与九节。
- 新增/减少误报漏检清单：见 8.2、九节及 `analysis/changed_cases.md`；所有变化样本保留原始报告/推理/synthesis 摘录（含 d079/118750/81a9/3ec3/3c8f/9160/b2ca/7f161/9b01/1feeab/ba155/bb29 等）。

## 十四、审核工作台

- 路径：`sft_data/trufor_evidence_adoption_14197_20261224/review/index.html`（相对路径，本地可直接打开），数据 `review/wb_data.js`，图片 `review/assets/cases/<set>__<sample_id>/`；独立包 `review_14197.zip`（7,955,490 bytes，SHA-256 `52a2581dcc58f34ed19a71b3878ccbafbf1b39a28611fbb41b3ac557bae4ec16`，见 `.sha256`）。
- 覆盖 28 案例（16 original + 12 cross），每案例：原始图、离线GT/mask、TruFor异常图/可靠性图、实际候选框（B0/B1）、图级分数、候选响应/可靠性/面积/强标记/GT命中、PIM图与空间关系（未调用时标“离线参考（模型本轮未调用，模型不可见）”）、新旧工具顺序、新旧关键报告/synthesis、变化标签与归因。
- 筛选：全部/新增正确/新增错误/局部漏检/局部误报/局部弃权/强证据被否决/中低可靠正确采纳/新增PIM/减少PIM/快判与深判差异/有变化；支持搜索、图片懒加载、详情展开。构建检查：28 案例、184 资源引用 0 missing、`node --check` 通过（`wb_data.js` 与内联 JS）、ZIP 校验通过。

## 十五、验收结论、限制与下一步

1. **是否真正使用 TruFor 图级分数判断局部存在性？** 是部分改善：跨域强证据样本中 `118750`、`81a9`、`3ec3`、`3c8f` 由错误/漏检转为正确 Tampered；`d079` 改进为 Uncertain 且引用命中GT但仍未采纳；16图 3aac/303/9b01 暴露模型在“高响应+中低可靠”下过度采纳。图级分职责在提示/token 已明确，模型行为呈混合结果。
2. **能否区分图级检测/区域定位/可靠性？** 代码与提示已单源区分；模型输出在成功案例中能正确引用三指标并说明“图级高/强候选/可靠性”；失败案例（d079 仍称自然纹理否决、9b01 过度采纳、9160 自然面部解释、303 反向逻辑）说明模型遵循仍不稳定。
3. **d079/11875088 极强证据被视觉否决是否改善？** `118750` 已完全改善为正确 Tampered；`d079` 从 Not tampered 改善为 Uncertain + 命中GT引用，但仍被“毛绒质感自然/无具体结构解释”否决，未完全解决。
4. **中低可靠正确命中是否更多合理采纳？** 未改善：跨域 `b2ca`/`7f161` 仍拒绝，16图 024 cat edited 被新提示下误判 Not tampered；反而高响应中低可靠错误采纳（9b01、3aac、51724_authentic、836/303）仍需抑制。说明“高响应+较低可靠仍可用”表述被部分样本过度应用。
5. **真实图/未编辑图新增误报？** 有：16图 3aac 真图新误报（0824 修正抵消部分），跨域 9b01 真图新误报；1feeab/ba155 真图转 Uncertain；28例合并未编辑图局部 FP raw 3→5、valid 3→4（51724_authentic 在 valid 成系统失败），真实图 raw FP 2→3、valid 2→2；这是进入完整回归前的主要风险。
6. **PIM用途**：B1 新增 PIM 3 例无明确正确收益，移除2例无损；未证明自主复核净收益提升，仍需在完整回归中评估。
7. **TruFor证据充分时是否避免不必要PIM？** 成功强证据案例（118750/81a9/3ec3/3c8f）均未调用PIM，单专家直接结案；PIM总调用跨域1、16图2，未见为填表而机械调用；移除2例PIM未损害正确性，方向上符合“证据充分不强制双专家”。
8. **快判保持单专家快速结案？** 是：16图 A0/A1 均 16/16、11例单专家正确，PIM 1→0；跨域 A0/A1 总体9→11/12、真实图4/4无新增误报、PIM2→0、调用24→22、强TruFor直接正确3→5；快判改进正向。
9. **深判局部Recall/F1/定位？** 合并28例：local TP 6→9、Recall .375→.5625、F1 .48→.6207(valid)/.60(raw)、loc_hit 4→9、bbox IoU .2079→.404、mask .1626→.343；但 local_correct 13/28 不变（新增FP与真实图弃权抵消），16图单独局部F1下降；**定位/强证据采纳改善，但overall/local正确率净收益不一致**。
10. **提示膨胀/轮次/格式重试/工具误调用/系统失败？** deep system +2.8%、fast +19.5%（共享新语义）；返回提示/状态提示大幅缩短；tokens 16图基本持平、跨域deep降17.5%；轮次16图不变/跨域4.92→4.42；格式重试16图B1 +2、跨域3→0；截断16图B1 2、跨域3→0；1例系统失败（51724_authentic，既有校验器 natural-language 边界）；无OOM、无持续推理失败、无输入污染、无系统性协议错误。
11. **§14.196 保护是否保留？** 是：统一调查态、客观校验、纠正采纳/报告原文保护、最终状态/双口径、数值归属/引用、LAST CHECK 默认与工具预算全部保留；仅修改文本/提示/归属提示；全量 pytest 2206 passed, 6 skipped（合并前代码）；模型运行0协议违规；B1 51724校验边界记录为待处理工程项而非修改校验。
12. **是否建议保持当前修改并进入 §14.198 完整60图/跨域80图对照？** **建议保留当前实验分支修改并进入 §14.198 完整 60/跨域80 配对回归，但不合并 main、不直接定版**。理由：定向强证据采纳显著改善（跨域 TP0→4、强onGT采纳0/6→5/6，d079部分改善；快判跨域9→11无新增FP），28例合并 overall 19→21、local TP+3、F1+0.14、定位IoU明显提升；但真实图新误报（3aac、9b01）、真实图弃权（1feeab、ba155）、中低可靠真命中未利用、d079未完全采纳及1例校验边界显示模型校准仍不稳定，必须用完整60/80配对回归验证是否净收益及安全门禁，若完整回归出现真实图误报/局部F1明确恶化则回退/再校准。本轮不做第二轮提示词调整、不扩到完整60/80/260/2000、不SFT、不接入新专家、不合并main。

## 十六、限制

- 16图为历史开发代表集，跨域12例是按目标行为定向选取（含4未编辑对照），样本量小，不构成独立泛化成绩；模型 greedy/seed0 单次运行，部分变化可能受批处理调度影响但使用同一模型/输入/缓存/参数/GPU。
- 跨域12例覆盖 7 数据集/8编辑，但编辑类型与失败模式不均衡；快判无局部正式字段，深判16图/跨域12例分层样本量小，统计不确定性大。
- 1例系统失败源于既有同区引用校验自然语言窗口（51724_authentic）；未修改校验逻辑以保持要求，但会影响 formal valid 指标，报告中同时给出 raw/valid。
- 专家缓存只读未重跑专家；未调用专家缓存仅离线参考，不能证明模型若调用后会改判；PIM收益为观察性。
- 未运行完整60/80/260/2000图评测，未SFT；提示词实验仅在当前代表性样本验证，需 §14.198 完整回归后再决定采用。
