# §14.144 深判局部裁决语义统一：原 60 图深判对照报告

- schema: `deep_local_semantics_14144_analysis/1`
- 生成时间: 2026-12-18T12:21:43+08:00
- 分支: `codex/deep-abstention-diagnosis`，HEAD `9ad45aca61b8`
- 基线：§14.141 正式深判 Base 原 60 图（复用已保存正式结果，未重跑基线）；新版：§14.144 局部裁决语义统一后原 60 图深判。
- 数据/训练边界：原 60 图仅作开发回归；原 200 图与后续千图评测集不参与 SFT；本轮未实施独立调查状态、第 3 项阶段分离、SFT 或 200 图复测。

## 1. 结论摘要

- **总体**：正确 53→49/60（准确率 0.8833→0.8167），Balanced Accuracy 0.868→0.7917；真实图 FP 2→2/24；总体弃权 4→7/60；Fake 检出 34→33/36。
- **局部**：编辑图 Tampered 12→8/18（漏检/主动 Not tampered 5→9，局部弃权 1→1）；未编辑图 Not tampered 正确 30→39/42（局部 FP 3→2，局部弃权 9→1）；局部弃权合计 10→2/60；局部正确（全 60）42→47/60；局部 Balanced Accuracy 0.6905→0.6865。
- **同时判对/定位**：both 40→40/60；mask-bbox IoU 0.4578→0.3266，mask-pixel IoU 0.4079→0.2748。
- **自主调用/成本**：专家调用 123→122（均值 2.05→2.033）；PIM 调用 8→4；轮次 292→304；端到端 7020.64→8053.41s；格式重试 9→9，截断 9→9，运行失败 0→0。
- **弃权减少与局部准确率**：局部弃权减少 8 张（10→2），原局部 Uncertain 转化为确定标签 10 张，其中正确 7、错误 3；局部正确数净变化 +5，局部漏检变化 +4，局部 FP 变化 -1，专家调用变化 -1，轮次变化 +12，端到端时间变化 +1032.77s。
- **强候选存在但终裁非 Tampered**：新版 9 张（基线 6 张）；其中强候选讨论片段命中自然外观/无痕：新版 2 张（基线 1 张），命中具体结构/水印：新版 5 张（基线 4 张），强候选未被讨论/引用：新版 3 张（基线 1 张）。**弱/非强响应仍局部弃权**：新版 2 张（基线 7 张）。
- **基线对应**：main 合并提交 `5b32d5cd7612` 与 §14.141 运行时 `f64db0a72b09` 在评测运行时文件上 `git diff` 为空；新运行提交 `9ad45aca61b8`。硬件环境差异见 §2（GPU 标签）。

## 2. 基线对应、运行配置与环境

### 2.1 正式 main 基线对应验证

- main 合并提交：`5b32d5cd76126f44dfcf2bfecc264ad9d03e0350`
- 基线运行时提交：`f64db0a72b09ecc01465ed46630f4a01e9c6c7d7`（§14.141 `f64db0a7`，原 60 图基线 `sft_data/deep_review_independent_synthesis_14141_20261215/full60`）
- 本轮运行提交：`9ad45aca61b8e4002e9c9f3dc90877718497c7cd`（当前 HEAD `9ad45aca61b8`）
- 运行时文件 `git diff 5b32d5cd..f64db0a7`：`空（无差异）` (rc=0)。核验路径：main.py、state_machine/、mllm/、utils/、experts/、config.py、scripts/run_independent_synthesis_14141.py。
- 因此复用现有正式 60 图深判结果作为基线，未重跑基线；本轮只运行新版 60 图。

### 2.2 提示词与配置一致性

- 深判提示（基线）：44569 chars / sha16 `8270f418371e3fea`；before 文件 44569 chars / sha16 `8270f418371e3fea`
- 深判提示（新版）：48828 chars / sha16 `8a31770d4c122ea0`；new batch1 48828 chars / sha16 `8a31770d4c122ea0`；new batch2 48828 chars / sha16 `8a31770d4c122ea0`
- 独立 synthesis 提示：基线 batch1 sha16 `aad42ae1eeb5f3dd`，新版 batch1 sha16 `aad42ae1eeb5f3dd`（应为 `aad42ae1eeb5f3dd`，未改）；快判提示本轮未运行但回归测试确认仍为 `7d4bfa117fab7a84`。
- 实际 deep 提示 diff：97 行 unified diff，+41/-22 行，前 242 行→后 261 行；完整 diff 见 `prompt_deep.diff`，前后原文见 `prompt_deep_before.txt`/`prompt_deep_after.txt`。
- run_meta 推理配置对比：除预期提示词/arm 字段外，batch1/2 的 model、model_revision、dtype、decoding、inference_mode、max_new_tokens、tools、first_look、fast_first_look、fast_real_guard、last_check、candidate_exclusion、cache_dir、request_mode 对比结果：全部一致
- 运行环境对比（batch1 run_meta）：
  - `python`：基线 `3.12.3`；新版 `3.12.3`；一致
  - `platform`：基线 `Linux-5.4.0-155-generic-x86_64-with-glibc2.35`；新版 `Linux-5.4.0-153-generic-x86_64-with-glibc2.35`；**不同**
  - `git_commit`：基线 `f64db0a72b09ecc01465ed46630f4a01e9c6c7d7`；新版 `9ad45aca61b8e4002e9c9f3dc90877718497c7cd`；**不同**
  - `git_branch`：基线 `codex/independent-synthesis`；新版 `codex/deep-abstention-diagnosis`；**不同**
  - `gpu`：基线 `NVIDIA GeForce RTX 4080 SUPER, 32760 MiB, 14010 MiB, 18222 MiB`；新版 `NVIDIA vGPU-32GB, 32760 MiB, 14143 MiB, 18216 MiB`；**不同**
  - `torch`：基线 `2.5.1+cu124`；新版 `2.5.1+cu124`；一致
  - `cuda`：基线 `12.4`；新版 `12.4`；一致
  - `cuda_available`：基线 `True`；新版 `True`；一致
  - `cuda_device_count`：基线 `1`；新版 `1`；一致
  - `transformers`：基线 `5.14.0`；新版 `5.14.0`；一致
- 说明：GPU 标签若不同，按实际 run_meta 如实记录；两边均为 32GB 显存容量级别、同一 torch/CUDA 环境，本轮未改硬件或推理精度。

### 2.3 批次与记录

- batch1：基线 2026-12-16T10:36:32–2026-12-16T11:36:00 (n=30, failed=0)；新版 2026-12-18T09:53:17–2026-12-18T11:01:20 (n=30, failed=0, arm=deep_local_semantics_14144_batch1, prompt_sha16=8a31770d4c122ea0)
- batch2：基线 2026-12-16T11:36:09–2026-12-16T12:34:01 (n=30, failed=0)；新版 2026-12-18T11:01:27–2026-12-18T12:07:57 (n=30, failed=0, arm=deep_local_semantics_14144_batch2, prompt_sha16=8a31770d4c122ea0)
- 样本：`samples_60.json` 60 张，新旧 sample_id 一一对应；数据文件真值按 sample_id 离线读取；原图/掩码/专家缓存同基线。
- 失败记录：基线 failures=0，新版 failures=0。

## 3. 语义统一改动与关键 diff

本轮只改提示词/证据与反馈措辞，不改控制器触发逻辑、专家阈值、调用策略、标签集合、快判提示与独立 synthesis 提示。主要统一内容：

- 在 `state_machine/candidate_policy.py` 定义并投递统一的局部裁决语义：
  - **Tampered**：有效局部专家证据足以支持目标内容增/删/替换/其他局部编辑；编辑可视觉细微；TruFor 强响应（同区平均响应≥0.75 且同区可靠性≥0.60）且无具体同区反证可独立支持 Tampered；需结合原图内容、响应强度、可靠性、空间分布；异常区域可覆盖整个被编辑对象；不要求肉眼可见接缝或说明原始内容/编辑方式；自然外观、无可见异常、低 PROBE 不足以否定可靠局部证据；保留 PIM 独立证据与双专家同区印证。
  - **Not tampered**：有效局部测量完成，当前证据不足以支持目标局部编辑，且无可能改变局部结论的实质性未解疑点；支持情形：有效低分且无显著异常区域；仅有零散/弱响应且无其他有效支持、无具体编辑疑点；显著响应可由原图实际非目标结构（水印、文字、自然边缘、纹理等）以位置/形状/范围匹配解释。不要求证明绝对未修改，也不要求为每个弱响应给出确定自然解释。
  - **Uncertain**：区分尚未测量（无有效测量，其他可用专家存在时由模型决定继续）、无法测量（工具失败/无效测量/无适用专家）、已测量但存疑（具体且可能改变结论的未解疑点，如显著响应可靠性不足、有效专家证据实质冲突、异常区域性质未明、具体可疑区域未被有效覆盖）。明确区分“没有足够证据支持篡改”与“存在尚未解决的篡改疑点”；弱响应本身不自动 Uncertain；不能仅因无法完全排除编辑、尚有可用专家或检测器不能绝对证明真实性而弃权。
  - 重新测量得到新证据后按当前全部有效证据重新评估，不因先前“尚未测量”而保持弃权；保留候选区域绑定、专家归属、响应/可靠性分档、同区引用、PIM 自主复核、总体/局部一致性。
- 同步更新：`mllm/message_builder.py` 深判 `JOINT_GUIDANCE`/局部解释与候选决策指导/`DEEP_RULE_5`；`state_machine/evidence_tokenizer.py` 深判局部 value_direction/reading/candidate_regions_note；`state_machine/controller.py` 候选复核、local_followup_hint、local_closing、candidate_exclusion、deep_local_evidence_note、state_note 反馈；`utils/coverage.py` local_manipulation_without_trufor/local_uncertain_without_trufor 反馈。
- 保留 FAST 共享提示 `PROMPT_TAIL_RULES` 与快判分支措辞原样；`INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT` 未改；未新增控制器规则或阈值改动。
- 相关代码提交：`9ad45aca`（feat(plan-14.144): unify deep local decision semantics）；回归测试 `pytest -q` 1936 passed, 6 skipped（详见 `claude_operation_log.md`）。

## 4. 工程稳定性与 synthesis

| 指标 | 基线 | 新版 | 变化 |
|---|---:|---:|---:|
| 运行/记录失败数 | 0 | 0 | 0 |
| 协议违规次数 | 0 | 0 | 0 |
| verdict_validation_failed | 0 | 0 | 0 |
| evidence_check failed | 0 | 0 | 0 |
| evidence_check pass_after_correction | 1 | 1 | 0 |
| halting_reason 非 model_concluded | 0 | 0 | 0 |
| 格式重试 format_retries | 9 | 9 | 0 |
| 截断次数 truncated_calls | 9 | 9 | 0 |
| 调查模型调用尝试 model_call_attempts | 301 | 313 | +12 |
| 模型轮次 | 292 | 304 | +12 |
| 调查耗时 s | 6392.15 | 7355.49 | +963.34 |
| synthesis 耗时 s | 624.54 | 692.36 | +67.82 |
| 端到端耗时 s | 7020.64 | 8053.41 | +1032.77 |
| 调查 generated tokens | 123111 | 132864 | +9753 |
| 调查 input tokens | 4869473 | 5538840 | +669367 |

Synthesis（独立阶段，裁决冻结后单次调用，unchanged prompt）：

| 指标 | 基线 | 新版 |
|---|---:|---:|
| status_counts | {"completed": 60} | {"completed": 60} |
| frozen_fields_preserved | 60 | 60 |
| evidence_chain_preserved | 60 | 60 |
| defect_total | 0 | 0 |
| warning_total | 0 | 2 |
| avg_cjk_chars | 257.5 | 258.4 |
| synthesis_generated_tokens | 13236 | 13206 |
| synthesis_input_tokens | 528456 | 526728 |
- 基线 jargon 样本 7，语义检查命中 0；新版 jargon 样本 6，语义检查命中 2。
- 新版 synthesis findings: `{"unmeasured_expert_as_measured": 1, "repetitive_phrasing": 1}`
- 新版 synthesis semantic issues: `{"eb_gen_081_ostrich__edited": {"unsupported_generalization": ["AI生成图像常"]}, "eb_gen_026_bird__original": {"unsupported_generalization": ["AI生成图像常"]}}`

## 5. 原 60 图指标总表（弃权/失败计入分母，另单列）

### 5.1 总体（指标 1）

| 指标 | 基线 | 新版 | 变化 |
|---|---:|---:|---:|
| 总体正确 /60 | 53 | 49 | -4 |
| 总体准确率（弃权在分母） | 0.8833 | 0.8167 | -0.0666 |
| Balanced Accuracy | 0.868 | 0.7917 | -0.0763 |
|   TPR (Fake 检出率) | 0.9444 | 0.9167 | -0.0277 |
|   TNR (Real 判对率) | 0.7917 | 0.6667 | -0.125 |
| 真实图 FP /24 | 2 | 2 | 0 |
| 真实图判对 /24 | 19 | 16 | -3 |
| 真实图弃权 | 3 | 6 | +3 |
| Fake 检出 /36 | 34 | 33 | -1 |
| Fake 主动漏检（判 Real） | 1 | 2 | +1 |
| Fake 弃权 | 1 | 1 | 0 |
| 总体弃权合计 /60 | 4 | 7 | +3 |
| 总体有效错误（非弃权且错误） | 3 | 4 | +1 |
| 总体覆盖率（非弃权/60） | 0.9333 | 0.8833 | -0.05 |
| 确定答案准确率（正确/非弃权） | 0.9464 | 0.9245 | -0.0219 |

### 5.2 局部与定位（指标 2、3、4）

| 指标 | 基线 | 新版 | 变化 |
|---|---:|---:|---:|
| 编辑图 Tampered 检出 /18 | 12 | 8 | -4 |
| 编辑图主动漏检（Not tampered） | 5 | 9 | +4 |
| 编辑图局部弃权 | 1 | 1 | 0 |
| 编辑图局部弃权率 | 0.0556 | 0.0556 | +0 |
| 局部 TPR (编辑图) | 0.6667 | 0.4444 | -0.2223 |
| 未编辑图 Not tampered 正确 /42 | 30 | 39 | +9 |
| 未编辑图局部 FP（判 Tampered） | 3 | 2 | -1 |
| 未编辑图局部弃权 | 9 | 1 | -8 |
| 未编辑图局部弃权率 | 0.2143 | 0.0238 | -0.1905 |
| 局部 TNR (未编辑图) | 0.7143 | 0.9286 | +0.2143 |
| 局部 FP 率 | 0.0714 | 0.0476 | -0.0238 |
| 局部弃权合计 /60 | 10 | 2 | -8 |
| 局部正确（全 60） | 42 | 47 | +5 |
| 局部准确率（全 60） | 0.7 | 0.7833 | +0.0833 |
| 局部 Balanced Accuracy | 0.6905 | 0.6865 | -0.004 |
| 总体+局部同时判对 /60 | 40 | 40 | 0 |
| 同时判对率 | 0.6667 | 0.6667 | +0 |
| mask-bbox IoU（全部 18 编辑） | 0.4578 | 0.3266 | -0.1312 |
| mask-pixel IoU（全部 18 编辑） | 0.4079 | 0.2748 | -0.1331 |
| mask-bbox IoU（最终 Tampered 子集） | 0.6867 | 0.7349 | +0.0482 |
| mask-pixel IoU（最终 Tampered 子集） | 0.6118 | 0.6183 | +0.0065 |
| 局部测量覆盖 /60 | 60 | 60 | 0 |

### 5.3 自主调用、PIM 与 LAST CHECK（指标 5）

| 指标 | 基线 | 新版 | 变化 |
|---|---:|---:|---:|
| 专家实际执行调用总数（records） | 123 | 122 | -1 |
| 平均专家实际调用/图 | 2.05 | 2.033 | -0.017 |
| 首调分布 | `{"probe": 55, "trufor": 5}` | `{"probe": 58, "trufor": 2}` | — |
| 单专家样本 | 4 | 2 | -2 |
| 双专家样本 | 49 | 54 | +5 |
| 三专家样本 | 7 | 4 | -3 |
| 模型工具调用请求合计（含重复跳过） | 123 | 123 | 0 |
| 实际执行调用（事件对齐 executed_order） | 123 | 122 | -1 |
| 重复调用跳过请求 | 0 | 1 | +1 |
| 首调动作（实际执行） | 60 | 60 | 0 |
| LAST CHECK 后补测调用（实际执行，紧邻 LAST CHECK 消息） | 60 | 59 | -1 |
|   LAST CHECK 后补测样本 | 56 | 57 | +1 |
| 自主追调（首次裁决前，无前次裁决，实际执行） | 0 | 1 | +1 |
| 自主补测（已有前次裁决后，实际执行） | 3 | 2 | -1 |
|   自主补测请求数（含，若有重复跳过） | 3 | 3 | 0 |
|  自主补测样本 | 3 | 2 | -1 |
| 重复跳过明细（新版） | — | `[{"sample_id": "mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95", "tool": "trufor", "category": "autonomous_retest_after_verdict", "trigger": "deep_local_hint"}]` | — |
| PIM 调用样本 | 8 | 4 | -4 |
| PIM 调用次数 | 8 | 4 | -4 |
| PIM 作为首调 | 0 | 0 | 0 |
| PIM 复核（其他工具后调用） | 8 | 4 | -4 |
|   PIM 复核样本 | 8 | 4 | -4 |
| PIM 复核触发分类 | `{"autonomous_retest_after_verdict": 3, "post_last_check_retest": 5}` | `{"post_last_check_retest": 2, "autonomous_retest_after_verdict": 2}` | — |
| PIM 指定区域复核 | 1 | 0 | -1 |
| PIM 同区支持 | 0 | 0 | 0 |
| PIM 独立候选样本 | 4 | 4 | 0 |
| PIM 前后局部改变 | 1 | 2 | +1 |
| PIM 前后总体改变 | 0 | 1 | +1 |
| LAST CHECK 触发样本 | 57 | 59 | +2 |
| LAST CHECK 触发次数（消息） | 105 | 115 | +10 |
| LAST CHECK 检查记录数 | 134 | 155 | +21 |
| LAST CHECK after_check=called | 86 | 94 | +8 |
| LAST CHECK 触发后补测动作（审计） | 60 | 59 | -1 |
| LAST CHECK 补测工具 | `{"trufor": 55, "pim": 5}` | `{"trufor": 57, "pim": 2}` | — |

**PIM 复核明细（全部 PIM 调用样本）**：

| 版本 | 样本 | 数据集 | 真值(总/局) | PIM 前总体/局部 | PIM 后总体/局部 | 终裁总体/局部 | 局部改变 | 总体改变 | 指定区域 | 同区支持 | 独立候选 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 基线 | `genimage__SD15__836_sdv5_00039__q95` | GenImage | Fake/Not tampered | Fake/Uncertain | Fake/Tampered | Fake/Tampered | True | False | False | False | 1 |
| 基线 | `genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95` | GenImage | Real/Not tampered | Real/Uncertain | Real/Uncertain | Real/Uncertain | False | False | False | False | 1 |
| 基线 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | GenImage | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | Uncertain/Uncertain | False | False | False | False | 0 |
| 基线 | `autosplice__51724__authentic` | AutoSplice | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | Uncertain/Uncertain | False | False | True | False | 0 |
| 基线 | `columbia__canonxt_kodakdcs330_sub_19__authentic` | Columbia | Real/Not tampered | Real/Uncertain | Real/Uncertain | Real/Uncertain | False | False | False | False | 0 |
| 基线 | `columbia__canonxt_kodakdcs330_sub_11__authentic` | Columbia | Real/Not tampered | Real/Uncertain | Real/Uncertain | Real/Uncertain | False | False | False | False | 1 |
| 基线 | `eb_gen_026_bird__original` | EditBench | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | False | False | False | False | 1 |
| 基线 | `eb_gen_026_bird__edited` | EditBench | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | Fake/Uncertain | False | False | False | False | 0 |
| 新版 | `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95` | GenImage | Fake/Not tampered | Uncertain/Not tampered | Fake/Tampered | Fake/Tampered | True | True | False | False | 1 |
| 新版 | `mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95` | MNW | Fake/Not tampered | Fake/Uncertain | Fake/Not tampered | Fake/Not tampered | True | False | False | False | 1 |
| 新版 | `autosplice__44747__authentic` | AutoSplice | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | Uncertain/Uncertain | False | False | False | False | 1 |
| 新版 | `columbia__canong3_kodakdcs330_sub_18__authentic` | Columbia | Real/Not tampered | Uncertain/Not tampered | Uncertain/Not tampered | Uncertain/Not tampered | False | False | False | False | 1 |

### 5.4 轮次、格式失败与端到端时间（指标 6）

| 指标 | 基线 | 新版 | 变化 |
|---|---:|---:|---:|
| 模型轮次合计 | 292 | 304 | +12 |
| 平均模型轮次/图 | 4.867 | 5.067 | +0.2 |
| 格式重试 format_retries | 9 | 9 | 0 |
| 截断 truncated_calls | 9 | 9 | 0 |
| 协议违规 protocol_violations | 0 | 0 | 0 |
| verdict_validation_failed | 0 | 0 | 0 |
| evidence_check failed | 0 | 0 | 0 |
| halting_reason 非 model_concluded | 0 | 0 | 0 |
| 运行失败 failures | 0 | 0 | 0 |
| 调查耗时 s | 6392.15 | 7355.49 | +963.34 |
| 独立 synthesis 耗时 s | 624.54 | 692.36 | +67.82 |
| 端到端耗时 s | 7020.64 | 8053.41 | +1032.77 |
| 平均端到端耗时 s | 117.01 | 134.22 | +17.21 |
| 中位端到端耗时 s | 107.58 | 121.38 | +13.8 |
| P95 端到端耗时 s | 215.41 | 222.63 | +7.22 |
| 调查 generated tokens | 123111 | 132864 | +9753 |
| synthesis generated tokens | 13236 | 13206 | -30 |

## 6. 五数据集对照（弃权/失败在分母，N/A 如实标注）

### 6.1 总体指标

| 数据集 | n | 总体正确 基→新 | 准确率 基→新 | BA 基→新 | Real FP 基→新 | Fake 检出 基→新 | 总体弃权 基→新 |
|---|---:|---|---|---|---|---|---|
| AutoSplice | 12 | 9 → 8（-1） | 0.75 → 0.6667（-0.0833） | 0.75 → 0.6666（-0.0834） | 1 → 1（0） | 6 → 5（-1） | 2 → 2（0） |
| Columbia | 12 | 12 → 10（-2） | 1 → 0.8333（-0.1667） | 1 → 0.8333（-0.1667） | 0 → 0（0） | 6 → 5（-1） | 0 → 1（+1） |
| EditBench | 12 | 11 → 11（0） | 0.9167 → 0.9167（+0） | N/A → N/A | 0 → 0（0） | 11 → 11（0） | 0 → 1（+1） |
| GenImage | 12 | 10 → 9（-1） | 0.8333 → 0.75（-0.0833） | 0.8333 → 0.75（-0.0833） | 0 → 1（+1） | 5 → 6（+1） | 2 → 2（0） |
| MNW | 12 | 11 → 11（0） | 0.9167 → 0.9167（+0） | 0.9166 → 0.9166（+0） | 1 → 0（-1） | 6 → 6（0） | 0 → 1（+1） |

### 6.2 局部与定位指标

| 数据集 | 编辑 n | Tampered 基→新 | 编辑漏检 基→新 | 编辑弃权 基→新 | 未编辑 n | Not tampered 基→新 | 局部 FP 基→新 | 未编辑弃权 基→新 | both 基→新 | bbox IoU 基→新 | pixel IoU 基→新 |
|---|---:|---|---|---|---:|---|---|---|---|---|---|
| AutoSplice | 6 | 3 → 2（-1） | 3 → 4（+1） | 0 → 0（0） | 6 | 4 → 5（+1） | 0 → 0（0） | 2 → 1（-1） | 6 → 5（-1） | 0.2717 → 0.1407（-0.131） | 0.2452 → 0.1083（-0.1369） |
| Columbia | 6 | 6 → 5（-1） | 0 → 1（+1） | 0 → 0（0） | 6 | 4 → 6（+2） | 0 → 0（0） | 2 → 0（-2） | 10 → 10（0） | 0.8752 → 0.8155（-0.0597） | 0.7516 → 0.6912（-0.0604） |
| EditBench | 6 | 3 → 1（-2） | 2 → 4（+2） | 1 → 1（0） | 6 | 4 → 6（+2） | 1 → 0（-1） | 1 → 0（-1） | 6 → 6（0） | 0.2266 → 0.0236（-0.203） | 0.2269 → 0.0249（-0.202） |
| GenImage | 0 | 0 → 0（0） | 0 → 0（0） | 0 → 0（0） | 12 | 7 → 10（+3） | 1 → 2（+1） | 4 → 0（-4） | 7 → 8（+1） | N/A → N/A | N/A → N/A |
| MNW | 0 | 0 → 0（0） | 0 → 0（0） | 0 → 0（0） | 12 | 11 → 12（+1） | 1 → 0（-1） | 0 → 0（0） | 11 → 11（0） | N/A → N/A | N/A → N/A |

### 6.3 调用、PIM、LAST CHECK 与成本

| 数据集 | 专家调用 基→新 | 均值 基→新 | 首调分布 基→新 | PIM 调用 基→新 | 自动补测 基→新 | LC 后补测 基→新 | 轮次 基→新 | 格式重试/截断 基→新 | 端到端 s 基→新 |
|---|---|---|---|---|---|---|---|---|---|
| AutoSplice | 24 → 25（+1） | 2 → 2.083（+0.083） | `{"probe": 11, "trufor": 1}` → `{"probe": 12}` | 1 → 1（0） | 0 → 1（+1） | 12 → 12（0） | 55 → 61（+6） | 2/2 → 3/3 | 1171.8 → 1708.4（+536.7） |
| Columbia | 22 → 23（+1） | 1.833 → 1.917（+0.084） | `{"probe": 8, "trufor": 4}` → `{"probe": 10, "trufor": 2}` | 2 → 1（-1） | 1 → 0（-1） | 9 → 11（+2） | 51 → 56（+5） | 0/0 → 1/1 | 987 → 1327.9（+340.8） |
| EditBench | 26 → 24（-2） | 2.167 → 2（-0.167） | `{"probe": 12}` → `{"probe": 12}` | 2 → 0（-2） | 0 → 0（0） | 14 → 11（-3） | 62 → 61（-1） | 4/4 → 3/3 | 1794.7 → 1693.1（-101.6） |
| GenImage | 27 → 25（-2） | 2.25 → 2.083（-0.167） | `{"probe": 12}` → `{"probe": 12}` | 3 → 1（-2） | 2 → 0（-2） | 13 → 13（0） | 61 → 62（+1） | 2/2 → 2/2 | 1433.7 → 1462（+28.3） |
| MNW | 24 → 25（+1） | 2 → 2.083（+0.083） | `{"probe": 12}` → `{"probe": 12}` | 0 → 1（+1） | 0 → 1（+1） | 12 → 12（0） | 63 → 64（+1） | 1/1 → 0/0 | 1633.5 → 1862（+228.6） |

## 7. 逐图变化与重点问题

### 7.1 局部标签迁移矩阵

**编辑图（真值 Tampered，18）**：

| 迁移（基线→新版） | 数量 |
|---|---:|
| `Not tampered->Not tampered` | 4 |
| `Not tampered->Tampered` | 1 |
| `Tampered->Not tampered` | 4 |
| `Tampered->Tampered` | 7 |
| `Tampered->Uncertain` | 1 |
| `Uncertain->Not tampered` | 1 |

**未编辑图（真值 Not tampered，42）**：

| 迁移（基线→新版） | 数量 |
|---|---:|
| `Not tampered->Not tampered` | 29 |
| `Not tampered->Uncertain` | 1 |
| `Tampered->Not tampered` | 3 |
| `Uncertain->Not tampered` | 7 |
| `Uncertain->Tampered` | 2 |

**全部 60**：

| 迁移（基线→新版） | 数量 |
|---|---:|
| `Not tampered->Not tampered` | 33 |
| `Not tampered->Tampered` | 1 |
| `Not tampered->Uncertain` | 1 |
| `Tampered->Not tampered` | 7 |
| `Tampered->Tampered` | 7 |
| `Tampered->Uncertain` | 1 |
| `Uncertain->Not tampered` | 8 |
| `Uncertain->Tampered` | 2 |

总体标签迁移：

| 真值分组 | 迁移（基线→新版） | 数量 |
|---|---|---:|
| Real | `Fake->Fake` | 1 |
| Real | `Fake->Uncertain` | 1 |
| Real | `Real->Fake` | 1 |
| Real | `Real->Real` | 15 |
| Real | `Real->Uncertain` | 3 |
| Real | `Uncertain->Real` | 1 |
| Real | `Uncertain->Uncertain` | 2 |
| Fake | `Fake->Fake` | 32 |
| Fake | `Fake->Real` | 2 |
| Fake | `Real->Uncertain` | 1 |
| Fake | `Uncertain->Fake` | 1 |
| 全部 | `Fake->Fake` | 33 |
| 全部 | `Fake->Real` | 2 |
| 全部 | `Fake->Uncertain` | 1 |
| 全部 | `Real->Fake` | 1 |
| 全部 | `Real->Real` | 15 |
| 全部 | `Real->Uncertain` | 4 |
| 全部 | `Uncertain->Fake` | 1 |
| 全部 | `Uncertain->Real` | 1 |
| 全部 | `Uncertain->Uncertain` | 2 |

### 7.2 重点转化样本清单

- **Uncertain→Not tampered 且判对（未编辑）**（7）：`genimage__ADM__161_adm_85__q95`, `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`, `autosplice__67476__authentic`, `autosplice__51724__authentic`, `columbia__canonxt_kodakdcs330_sub_19__authentic`, `columbia__canonxt_kodakdcs330_sub_11__authentic`, `eb_gen_024_cat__original`
- **Uncertain→Tampered 且判对（编辑）**（0）：无
- **Uncertain→Not tampered 但判错（编辑漏检）**（1）：`eb_gen_026_bird__edited`
- **Uncertain→Tampered 但判错（未编辑局部 FP）**（2）：`genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95`, `genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95`
- **原正确 Tampered 退化**（5）：`autosplice__41587__edited`, `autosplice__67476__edited`, `columbia__canong3_canonxt_sub_15__edited`, `eb_gen_081_ostrich__edited`, `eb_gen_024_cat__edited`
- **原正确 Not tampered 变局部 FP**（0）：无
- **原正确 Not tampered 退化 Uncertain**（1）：`autosplice__44747__authentic`

### 7.3 局部证据前/后首裁与终裁（before/after local evidence, first vs final）

定义：**初裁**为首个可解析 verdict（此时可能尚未做局部测量）；**局部测量后首裁**为首次在至少一次 `trufor`/`pim` 已返回证据后提交的 verdict；**终裁**为记录最终冻结 verdict/local。

| 指标 | 基线 | 新版 |
|---|---:|---:|
| 有首裁样本数 | 60 | 60 |
| 首裁前未做局部测量 | 55 | 57 |
| 首裁前已做局部测量 | 5 | 3 |
| 首裁局部标签分布 | {"Uncertain": 39, "Not tampered": 16, "Tampered": 5} | {"Uncertain": 48, "Not tampered": 7, "Tampered": 5} |
| 首裁局部正确数 | 18 | 10 |
| 首裁总体正确数 | 45 | 41 |
| 首裁局部标签≠终裁局部 | 30 | 48 |
| 首裁总体标签≠终裁总体 | 9 | 9 |
| 首裁前未测局部、之后才局部测量 | 55 | 57 |
| 存在局部测量后首裁样本 | 60 | 60 |
| 局部测量后首裁标签分布 | {"Not tampered": 35, "Uncertain": 10, "Tampered": 15} | {"Not tampered": 49, "Tampered": 9, "Uncertain": 2} |
| 局部测量后首裁局部正确数 | 42 | 48 |
| 局部测量后首裁局部≠终裁 | 0 | 1 |
| 局部测量后首裁总体≠终裁 | 0 | 3 |

- 首裁局部标签发生变化的样本（17）：`genimage__SD15__836_sdv5_00039__q95`, `genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95`, `genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95`, `genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95`, `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95`, `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95`, `mnw__Real__DIV2K_valid_HR__0879__q95`, `mnw__Real__DIV2K_valid_HR__0808__q95`, `autosplice__41587__authentic`, `autosplice__51724__edited`, `autosplice__55762__authentic`, `columbia__canong3_kodakdcs330_sub_18__authentic`, `columbia__canong3_kodakdcs330_sub_18__edited`, `columbia__canong3_kodakdcs330_sub_04__edited`, `eb_gen_026_bird__original`, `eb_gen_026_bird__edited`, `eb_gen_016_letter_style_real__edited`
- 新版解读：首裁前未做局部测量 57/60（基线 55），首裁局部 Uncertain 48（基线 39），首裁局部正确 10（基线 18）；局部测量后首裁局部正确 48（基线 42），终裁局部正确 47（基线 42）。新版局部测量后首裁与终裁不一致 3 张：[{"sample_id": "genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95", "post_local": "Uncertain/Not tampered", "final": "Fake/Tampered", "tools": ["probe", "trufor"]}, {"sample_id": "columbia__canonxt_kodakdcs330_sub_11__edited", "post_local": "Uncertain/Tampered", "final": "Fake/Tampered", "tools": ["trufor"]}, {"sample_id": "columbia__canong3_kodakdcs330_sub_18__edited", "post_local": "Real/Tampered", "final": "Fake/Tampered", "tools": ["probe", "trufor"]}]。

### 7.4 高响应/高可靠强候选被自然视觉解释否定

注：强候选按固定政策 `TruFor 平均响应≥0.75 且同区可靠性≥0.60` 或 `PIM 自有平均响应≥0.90`；统计只根据审计中**未采纳强候选自身的讨论片段**判定其解释类型（自然外观/无可见痕迹 vs 具体非目标结构/水印），避免把候选之外的自然描述误归因；另列全文自然叙述供审核。逐句保留模型原文。

**新版：强候选存在但最终局部非 Tampered 共 9 张；其中强候选讨论片段命中自然外观/无痕 2 张，命中结构/水印 5 张，强候选未被讨论/未引用 3 张。**

- `genimage__SD15__836_sdv5_00039__q95`（GenImage；真值 Fake/Not tampered；终裁 Fake/Not tampered）：强候选 2；未采纳 2；TruFor 最大响应 0.7757 / 可靠性 0.799。
  - 强候选讨论中的自然/无痕句子：其三个自有候选（c1、c2、c3）中，c1 响应 0.776（区域响应明显）、同区可靠性 0.650（较高），但该响应区域 [219, 486, 301, 713] 对应原图镜框与镜腿连接处，该区域在原图中为自然结构（镜框过渡、镜腿装饰），无明显内容添加、删除或替换痕迹，且无具体同区反证支持编辑 | 其三个自有候选（c1、c2、c3）中，c1 响应 0.776（区域响应明显）、同区可靠性 0.650（较高），但该响应区域 [219, 486, 301, 713] 对应原图镜框与镜腿连接处，该区域在原图中为自然结构（镜框过渡、镜腿装饰），无明显内容添加、删除或替换痕迹，且无具体同区反证支持编辑
  - 强候选讨论中的结构/水印句子：其三个自有候选（c1、c2、c3）中，c1 响应 0.776（区域响应明显）、同区可靠性 0.650（较高），但该响应区域 [219, 486, 301, 713] 对应原图镜框与镜腿连接处，该区域在原图中为自然结构（镜框过渡、镜腿装饰），无明显内容添加、删除或替换痕迹，且无具体同区反证支持编辑 | 其三个自有候选（c1、c2、c3）中，c1 响应 0.776（区域响应明显）、同区可靠性 0.650（较高），但该响应区域 [219, 486, 301, 713] 对应原图镜框与镜腿连接处，该区域在原图中为自然结构（镜框过渡、镜腿装饰），无明显内容添加、删除或替换痕迹，且无具体同区反证支持编辑
  - 推理摘录：TruFor 返回的局部篡改检测分数为 0.1116，远低于其诊断阈值，图级异常信号很弱，支持局部 Not tampered。其三个自有候选（c1、c2、c3）中，c1 响应 0.776（区域响应明显）、同区可靠性 0.650（较高），但该响应区域 [219, 486, 301, 713] 对应原图镜框与镜腿连接处，该区域在原图中为自然结构（镜框过渡、镜腿装饰），无明显内容添加、删除或替换痕迹，且无具体同区反证支持编辑。c2 和 c3 响应虽高但区域小、可靠性中高，同样无具体编辑疑点。根据统一局部裁决语义，有效局部测量后低分、无显著异常区域、仅零散微弱响应且无具体编辑疑点，支持 Not tampered。PROBE 已支持整体 Fake，局部 Not tampered 与整体 Fake 无矛盾。pim 尚未测量，但 TruFor 已提供足够证据支持局部 Not tampered，无需补测。
- `genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95`（GenImage；真值 Real/Not tampered；终裁 Real/Not tampered）：强候选 1；未采纳 1；TruFor 最大响应 0.7802 / 可靠性 0.8574。
  - 未讨论/未引用强候选：`['c1']`
  - 全文自然叙述（非强候选专属）：候选 c2（[911, 150, 920, 166]）响应中等（0.52555）、可靠性中等（0.448697），且原图内容为自然纹理，无具体编辑痕迹 | 整图真伪倾向真实（PROBE 低分），局部编辑检测未发现足够证据支持目标局部编辑（TruFor 异常响应与原图自然纹理无冲突），故整体结论为 Real
  - 推理摘录：候选 c2（[911, 150, 920, 166]）响应中等（0.52555）、可靠性中等（0.448697），且原图内容为自然纹理，无具体编辑痕迹。根据 LOCAL DECISION SEMANTICS，中等响应+中等可靠性+无具体同区反证不足以支持 Tampered，且无具体未解疑点，符合 Not tampered 条件。因此，现有证据不足以支持局部 Tampered，且无具体未解疑点，符合 Not tampered 条件。
- `autosplice__41587__edited`（AutoSplice；真值 Fake/Tampered；终裁 Real/Not tampered）：强候选 1；未采纳 1；TruFor 最大响应 0.8768 / 可靠性 0.7765。
  - 强候选讨论中的自然/无痕句子：TruFor 局部检测分数 0.8564，但其高响应区域（[742, 0, 1000, 193]）无具体编辑痕迹，且无法被原图内容合理解释，因此判定 Not tampered
  - 推理摘录：针对候选 c1（bbox [742, 0, 1000, 193]，来源 trufor，可靠性 0.776509）： - 该候选为 TruFor 强候选（响应 0.877 ≥ 0.75，可靠性 0.777 ≥ 0.60），满足局部 Tampered 的独立支持条件。 - 该响应区域位于图像右上角，原图显示为一辆黄色出租车的车顶及部分车身，无明显可见的编辑痕迹或异常结构。 - 该高响应区域未被原图内容（如车顶、车身、背景）合理解释，且无其他专家证据支持其为非目标结构（如水印、文字、自然边缘或纹理）。 - 根据 LOCAL DECISION SEMANTICS，TruFor 在该区域的强响应、高可靠性且无具体同区反证，足以支持局部 Tampered。 - 然而，局部 Tampered 时总体 verdict 必须为 Fake。但 PROBE 工具返回的原始分数为 0.002675（低档），显著削…
- `eb_gen_081_ostrich__original`（EditBench；真值 Fake/Not tampered；终裁 Fake/Not tampered）：强候选 1；未采纳 1；TruFor 最大响应 0.873 / 可靠性 0.8877。
  - 强候选讨论中的结构/水印句子：该候选区域位于图像右下角水印附近，原图内容为“Parti ImagenSR”水印，其位置、形状和范围与 c1 的响应区域完全吻合 | 由于 c1 的响应可被原图水印结构解释，且无其他具体同区反证，该响应不足以支持局部 Tampered
  - 推理摘录：c1（bbox [915, 866, 991, 987]）的响应为 0.873（区域响应明显），同区可靠性为 0.805（高），符合强候选标准（区域响应≥0.75 且同区可靠性≥0.60）。该候选区域位于图像右下角水印附近，原图内容为“Parti ImagenSR”水印，其位置、形状和范围与 c1 的响应区域完全吻合。该响应可被原图中的水印结构合理解释，因此该候选应标记为“可解释”而非“支持编辑”。 由于 c1 的响应可被原图水印结构解释，且无其他具体同区反证，该响应不足以支持局部 Tampered。现有证据不足以支持目标局部编辑，且无具体未解疑点，因此局部_manipulation 应为 Not tampered。 综上，整体 verdict 为 Fake，局部_manipulation 为 Not tampered，suspicious_regions 为空（因无具体局部编辑区域需标注…
- `eb_gen_081_ostrich__edited`（EditBench；真值 Fake/Tampered；终裁 Fake/Not tampered）：强候选 1；未采纳 1；TruFor 最大响应 0.8711 / 可靠性 0.7676。
  - 强候选讨论中的结构/水印句子：其中，候选 c2（bbox [915, 864, 993, 988]）具有最强响应（0.871）和较高可靠性（0.768），该区域位于图像右下角“Parti ImagenSR”水印处，该水印本身是图像的一部分，其位置和形状与响应区域完全吻合，因此该响应可解释为非目标结构，不支持局部编辑 | 局部编辑检测工具 trufor 返回图级异常分数 0.7491（图级异常信号明显），但其最强候选 c2（bbox [915, 864, 993, 988]）位于“Parti ImagenSR”水印处，该水印是图像的一部分，其位置和形状与响应区域完全吻合，因此该响应可解释为非目标结构，不支持局部编辑
  - 推理摘录：PROBE 工具返回的原始分数为 0.6450，位于 [0.6, 0.8) 的“较高”区间，该区间增强整图 AI 生成嫌疑，且该分数高于 0.5 的官方分类阈值，因此支持整体为 Fake 的结论。画面中鸵鸟体型异常巨大、与周围环境比例失调、背景足球门柱与自然环境融合度低、草坪上犬类动物分布密集且尺寸明显小于鸵鸟，这些元素组合具有明显的超现实主义特征，不符合真实世界物理规律，与 AI 生成图像的典型特征相符。局部编辑检测工具 trufor 已测量，返回图级异常分数 0.7491（图级异常信号明显），并识别出多个候选区域。其中，候选 c2（bbox [915, 864, 993, 988]）具有最强响应（0.871）和较高可靠性（0.768），该区域位于图像右下角“Parti ImagenSR”水印处，该水印本身是图像的一部分，其位置和形状与响应区域完全吻合，因此该响应可解释为非目标结构，不支…
- `eb_gen_026_bird__original`（EditBench；真值 Fake/Not tampered；终裁 Fake/Not tampered）：强候选 1；未采纳 1；TruFor 最大响应 0.8888 / 可靠性 0.6562。
  - 文字声称“所有/均未达强候选”，但审计存在强候选（强候选陈述错误）
  - 强候选讨论中的结构/水印句子：结合原图内容，这些响应区域（如 c2 的右下角水印区域）可由原图实际非目标结构（水印）合理解释，因此支持 local Not tampered
  - 推理摘录：PROBE 工具返回的原始分数为 0.9805，位于 [0.8, 1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。图像中黄色鸟类生物在水下环境中的不合常理、完美纹理、缺乏水下物理效应，以及右下角“Imagen”水印，均与 AI 生成图像特征一致，与 PROBE 高分结果相互支持。局部工具 trufor 已测量，其图级异常分数 0.2112（图级异常信号偏弱），且返回的三个自有候选（c1、c2、c3）均未达到强候选标准（TruFor 强候选需响应≥0.75 且可靠性≥0.60）。c1（[731, 114, 983, 593]）响应 0.681（区域响应中等）、可靠性 0.415（中等），c2（[946, 854, 1000, 990]）响应 0.889（区域响应明显）、可靠性 0.656（较高），c3（[298, 440, 315, 453]）响应 0.577（接…
- `eb_gen_026_bird__edited`（EditBench；真值 Fake/Tampered；终裁 Fake/Not tampered）：强候选 1；未采纳 1；TruFor 最大响应 0.8145 / 可靠性 0.6357。
  - 未讨论/未引用强候选：`['c2']`
  - 全文自然叙述（非强候选专属）：原图中该区域为鸟形生物与珊瑚礁的混合场景，其形态虽不自然，但未发现能解释该响应的具体同区结构（如水印、文字、自然边缘或纹理），因此该响应不能被合理解释为非目标结构
  - 推理摘录：c1 候选区域 [63, 0, 1000, 823] 的 TruFor 响应为 0.744（区域响应中等），同区可靠性为 0.414（中等），未达到强候选标准（响应≥0.75 且可靠性≥0.60）。该区域覆盖图像大部分，但响应强度和可靠性均未达到强档，且无具体同区反证支持局部 Tampered。原图中该区域为鸟形生物与珊瑚礁的混合场景，其形态虽不自然，但未发现能解释该响应的具体同区结构（如水印、文字、自然边缘或纹理），因此该响应不能被合理解释为非目标结构。根据统一局部裁决语义，现有证据不足以支持目标局部编辑，且无具体未解疑点，应判 local_manipulation=Not tampered。PROBE 的强证据支持整体为 Fake，但局部编辑的缺失不影响整体结论。
- `eb_gen_016_letter_style_real__original`（EditBench；真值 Fake/Not tampered；终裁 Uncertain/Not tampered）：强候选 1；未采纳 1；TruFor 最大响应 0.8955 / 可靠性 0.7865。
  - 强候选讨论中的结构/水印句子：c1（bbox [946, 854, 1000, 991]）响应 0.895503（区域响应明显），同区可靠性 0.654502（较高），但该区域为“Imagen”水印，是 AI 生成图像的常见标识，而非内容编辑
  - 推理摘录：c1（bbox [946, 854, 1000, 991]）响应 0.895503（区域响应明显），同区可靠性 0.654502（较高），但该区域为“Imagen”水印，是 AI 生成图像的常见标识，而非内容编辑。因此，该响应可解释为非目标结构，不支持局部 Tampered。由于 trufor 未发现显著异常或具体编辑疑点，且所有候选均可解释为非目标结构，现有证据不足以支持局部编辑，支持 Not tampered。
- `eb_gen_024_cat__original`（EditBench；真值 Fake/Not tampered；终裁 Fake/Not tampered）：强候选 1；未采纳 1；TruFor 最大响应 0.8298 / 可靠性 0.9215。
  - 未讨论/未引用强候选：`['c2']`
  - 未给出强候选专属解释（未讨论或未引用）
  - 推理摘录：c1 候选（bbox [27, 0, 1000, 1000]，来源 trufor，可靠性 0.406118）响应 0.830（区域响应明显），但同区可靠性仅为 0.406（中等），未达到强候选标准（同区可靠性需 ≥0.60）。该响应覆盖全图，但原图内容为四只橘猫、蛋糕和地面图案，均为真实拍摄特征，无具体编辑疑点。响应强度虽高，但可靠性不足，且无具体同区反证支持局部 Tampered。结合原图内容、响应位置与形状、区域结构及其他专家结果，现有证据不足以支持局部编辑，且无实质性未解疑点，支持 Not tampered。 因此，当前证据支持整体 Fake，局部编辑为 Not tampered，且无具体未解疑点。

**基线：强候选存在但最终局部非 Tampered 共 6 张；其中强候选讨论片段命中自然外观/无痕 1 张，命中结构/水印 4 张，强候选未被讨论/未引用 1 张。**

- `genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95`（GenImage；真值 Real/Not tampered；终裁 Real/Uncertain）：强候选 2；未采纳 2；TruFor 最大响应 0.7732 / 可靠性 0.8579；PIM 最大响应 0.9477。
  - 全文自然叙述（非强候选专属）：因此，PIM 的高响应区域不能排除为生成过程或自然纹理所致
  - 推理摘录：TruFor 的主要候选 c1（bbox [964, 0, 1000, 1000]）显示区域响应明显（0.773），同区可靠性高（0.858），且该区域无可见水印、logo、时间戳、边框或文字等非内容结构，也无明显自然结构（如边缘、纹理）能解释该高响应。PIM 的主要候选 c4（bbox [126, 320, 1000, 800]）显示区域响应很强（0.948），覆盖全图 22.0%，位置中部，与 TruFor 的 c1 无同区 mask 交叠，不能写成同区共同支持。PIM 的响应区域与原图内容一致，无可见编辑痕迹。PIM 的高响应区域与 TruFor 的高响应区域在原图中无具体结构可解释，且 PIM 无独立可靠性图，高响应不等同于高可靠性。因此，PIM 的高响应区域不能排除为生成过程或自然纹理所致。综合 TruFor 和 PIM 的证据，无法确认是否存在局部编辑，且无具体结构可解释高响应…
- `genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95`（GenImage；真值 Real/Not tampered；终裁 Real/Not tampered）：强候选 1；未采纳 1；TruFor 最大响应 0.7802 / 可靠性 0.8574。
  - 强候选讨论中的自然/无痕句子：TruFor 返回的 c1 候选（[927, 0, 1000, 1000]）响应 0.780（区域响应明显），可靠性 0.857（高），但该区域为原图中自然岩石表面，无任何可见的水印、logo、文字、人为结构或编辑痕迹能解释该高响应
  - 强候选讨论中的结构/水印句子：TruFor 返回的 c1 候选（[927, 0, 1000, 1000]）响应 0.780（区域响应明显），可靠性 0.857（高），但该区域为原图中自然岩石表面，无任何可见的水印、logo、文字、人为结构或编辑痕迹能解释该高响应
  - 推理摘录：TruFor 返回的 c1 候选（[927, 0, 1000, 1000]）响应 0.780（区域响应明显），可靠性 0.857（高），但该区域为原图中自然岩石表面，无任何可见的水印、logo、文字、人为结构或编辑痕迹能解释该高响应。根据规则，若无法指出原图中具体结构解释该响应，应支持局部 Tampered；但该区域无任何内容编辑迹象，且原图内容自然，因此应判 local_manipulation=Not tampered。PIM 未调用，但其无图级分数不等于无局部证据，且 TruFor 已提供高响应，但该响应区域无内容编辑迹象，因此无需调用 PIM。PROBE 分数极低（0.002），支持整图真实，且无局部编辑迹象，因此总体 verdict 仍为 Real。
- `eb_gen_026_bird__original`（EditBench；真值 Fake/Not tampered；终裁 Fake/Not tampered）：强候选 1；未采纳 1；TruFor 最大响应 0.8888 / 可靠性 0.6562；PIM 最大响应 0.8175。
  - 强候选讨论中的结构/水印句子：候选 c2（bbox [946, 854, 1000, 990]）响应 0.888823（区域响应明显），同区可靠性 0.656176（较高），但该区域在原图中为“Imagen”水印，属于非内容结构，可解释，应排除 | pim 的主要候选 c2（bbox [945, 855, 992, 991]）响应 0.818（区域响应明显），与 trufor 的 c2 重叠，mask IoU 0.851，但该区域在原图中为“Imagen”水印，属于非内容结构，可解释，应排除
  - 推理摘录：PROBE 工具返回的原始分数为 0.9805，位于 [0.8, 1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其高值在项目验证数据上表现良好（AUROC 0.986），且其方向明确为“AI-generated”。 局部编辑方面，trufor 和 pim 工具均已测量。trufor 的主要候选 c1（bbox [731, 114, 983, 593]）响应 0.681（区域响应中等），同区可靠性 0.415（中等），未达到强候选标准，且该区域在原图中为珊瑚礁的一部分，属于自然结构，可解释，应排除。候选 c2（bbox [946, 854, 1000, 990]）响应 0.888823（区域响应明显），同区可靠性 0.656176（较高），但该区域在原图中为“Imagen”水印，属于非内容结构，可解释，应排…
- `eb_gen_026_bird__edited`（EditBench；真值 Fake/Tampered；终裁 Fake/Uncertain）：强候选 1；未采纳 1；TruFor 最大响应 0.8145 / 可靠性 0.6357；PIM 最大响应 0.8064。
  - 强候选讨论中的结构/水印句子：c2 的响应区域虽高，但其位置（右下角）与“Imagen”水印位置高度重合，且水印本身是 AI 生成图像的常见标识，可解释为非内容编辑 | pim 返回主要候选 c2（bbox [946, 856, 992, 991]），响应 0.806（区域响应明显），与 trufor 的 c2 响应区域高度重叠（mask IoU 0.826），且 trufor 的 c2 响应区域与“Imagen”水印位置高度重合
  - 推理摘录：PROBE 已测量整图真伪，其原始分数为 0.9841，位于 [0.8,1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其高值在项目验证数据上表现良好（AUROC 0.986），可作为强证据。图像中存在明显 AI 生成特征（如不自然的鸟类形态、水印），与 PROBE 高分一致。 局部编辑问题已由 trufor 和 pim 测量。trufor 返回三个自有候选，其中 c1（bbox [63, 0, 1000, 823]）响应 0.744（区域响应中等），同区可靠性 0.414（中等），覆盖全图 33.5%；c2（bbox [944, 854, 1000, 991]）响应 0.8145（区域响应明显），同区可靠性 0.635（较高）；c3（bbox [97, 312, 183, 394]）响应 0.524（接近…
- `eb_gen_016_letter_style_real__original`（EditBench；真值 Fake/Not tampered；终裁 Real/Not tampered）：强候选 1；未采纳 1；TruFor 最大响应 0.8955 / 可靠性 0.7865。
  - 强候选讨论中的结构/水印句子：局部TruFor检测未发现强编辑信号，其高响应区域（c1）与原图中的‘Imagen’水印位置和形状完全吻合，可解释为水印结构，非局部编辑
  - 推理摘录：TruFor 返回的候选 c2（bbox [995, 949, 1000, 967]）和 c3（bbox [997, 926, 1000, 931]）响应较低（0.5434 和 0.5225），且位于图像右下角“Imagen”水印的边缘区域。原图中该位置的“Imagen”水印结构清晰，其边缘与候选区域位置和形状完全吻合，因此这些低响应区域可被解释为水印结构的一部分，而非局部编辑。PROBE 工具返回的整图 AI 生成分数为 0.3350，支持图像为真实拍摄。综合判断，图像整体为真实，局部无编辑痕迹，水印为原图内容，非后期添加。
- `eb_gen_024_cat__original`（EditBench；真值 Fake/Not tampered；终裁 Fake/Uncertain）：强候选 1；未采纳 1；TruFor 最大响应 0.8298 / 可靠性 0.9215。
  - 未讨论/未引用强候选：`['c2']`
  - 全文自然叙述（非强候选专属）：该响应可能为AI生成图像的全局纹理或背景生成特征，而非局部内容篡改
  - 推理摘录：TruFor（E-a93c612664）已测量，返回主要候选c1（[27, 0, 1000, 1000]），响应0.830（区域响应明显），同区可靠性0.406（中等）。该区域覆盖全图51.8%，响应明显但可靠性中等。原图中该区域包含猫、蛋糕、地毯和水印，无明显内容编辑痕迹。该响应可能为AI生成图像的全局纹理或背景生成特征，而非局部内容篡改。因此，该候选不支持局部Tampered，但不足以排除局部编辑。由于PROBE已支持整体Fake，局部编辑不影响整体结论，故局部标记为Uncertain。

### 7.5 弱/非强响应是否仍被当作弃权充分理由

**新版：最终局部 Uncertain 且无强候选共 2 张。**

- `autosplice__44747__authentic`（AutoSplice；真值局部 Not tampered；调用 probe>trufor>pim；候选数 4；TruFor 最大响应/可靠性 0.6612/0.9319；PIM 最大响应 0.5229）：原因命中 `["insufficient_evidence"]`；推理摘录：PROBE工具返回的全局AI生成倾向分数为0.5214，处于[0.4, 0.6)的中间区间，仅提供较弱的方向信号，未达到足以支持整体Fake的强档（[0.6, 0.8)或[0.8, 1.0]）。该分数本身不能单独判定图像为Real或Fake，且不排斥局部编辑的可能性。 局部编辑检测方面，TruFor工具返回的局部篡改检测分数为0.2271（图级异常信号偏弱），且其主要候选c1（bbox [723, 435, 836, 484]）的响应为0.587（接近候选提取阈值），同区可靠性为0.606（较高），但未达到强候选标准（TruFor强候选需响应≥0.75且可靠性≥0.60）。PIM工具返回的局部异常热图在c4区域（bbox [672, 406, 746, 477]）响应为0.523（接近候选提…
- `eb_gen_024_cat__edited`（EditBench；真值局部 Tampered；调用 probe>trufor；候选数 3；TruFor 最大响应/可靠性 0.7984/0.4423；PIM 最大响应 None）：原因命中 `["insufficient_evidence", "weak_or_unreliable_response", "no_specific_structure", "conflict_or_unclear_nature"]`；推理摘录：PROBE 已测，分数 0.8938（高档），支持整体 Fake。TruFor 已测，图级异常分数 0.5006（接近阈值），但其自有候选 c1（bbox [17, 0, 973, 670]）响应 0.798（区域响应明显），同区可靠性 0.435（中等），覆盖全图 28.2%。该响应区域包含猫、蛋糕和背景，原图内容自然，无明显编辑痕迹。响应强度虽高，但可靠性中等，且无具体同区反证（如可见接缝、文字或水印解释该区域异常）。根据 LOCAL DECISION SEMANTICS，TruFor 响应高但可靠性中等时，需结合原图内容、响应位置/形状、区域结构及其他专家结果综合判断。当前无其他专家支持或反证，且无具体非目标结构（如水印、文字、自然边缘）解释该响应。因此，该响应不足以支持局部 Tamp…

**基线：最终局部 Uncertain 且无强候选共 7 张。**

- `genimage__ADM__161_adm_85__q95`（GenImage；真值局部 Not tampered；调用 probe>trufor；候选数 1；TruFor 最大响应/可靠性 0.582/0.6947；PIM 最大响应 None）：原因命中 `["insufficient_evidence", "cannot_exclude_or_confirm", "no_specific_structure"]`；推理摘录：PROBE 工具返回的整图 AI 生成预测概率为 0.9735，位于 [0.8, 1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的原始预测概率，未经本地校准，但其高值在项目验证数据上表现良好（AUROC 0.986），且其方向明确：越高越倾向 AI 生成。此分数不等同于“整图由 AI 生成”的独立标签，也不排除局部编辑，但其高值足以支持整体 Fake。局部编辑工具 trufor 返回的局部篡改检测分数为 0.4134，低于其诊断阈值 0.5，且其主要候选 c1 的响应值 0.582 仅接近候选提取阈值，同区可靠性 0.695 为“较高”，但未达到强候选标准（TruFor 强候选需响应≥0.75 且可靠性≥0.60）。该候选区域 [15…
- `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95`（GenImage；真值局部 Not tampered；调用 probe>trufor；候选数 0；TruFor 最大响应/可靠性 None/None；PIM 最大响应 None）：原因命中 `["insufficient_evidence"]`；推理摘录：PROBE 分数 0.513234 位于 [0.4, 0.6) 区间，为弱方向信号，不足以支持整体 Fake。TruFor 分数 0.141425 低于其诊断阈值 0.5，且无高响应候选，表明无局部编辑证据。图像内容单一，无明显局部篡改迹象，但其形态和光影可能暗示合成或AI生成。由于 PROBE 未达强支持区间，且无局部编辑证据，当前证据不足以支持“Real”或“Fake”，局部状态亦为“Uncertain”。因此，整体结论仍为“Uncertain”，certainty 必须为 null。
- `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`（GenImage；真值局部 Not tampered；调用 probe>trufor>pim；候选数 3；TruFor 最大响应/可靠性 0.8202/0.8487；PIM 最大响应 None）：原因命中 `["insufficient_evidence", "cannot_exclude_or_confirm", "weak_or_unreliable_response"]`；推理摘录：已测量局部工具 `trufor`（E-2de0c29a49）和 `pim`（E-7a7663bcdf）。`trufor` 的主要候选 c1（bbox [0, 0, 470, 398]）平均响应 0.820（区域响应明显），但同区可靠性 0.463（中等），未达到强候选标准（需响应≥0.75 且可靠性≥0.60）。该候选区域位于图像左上角，包含无人机和部分背景植被，原图内容自然，无明显人为添加、删除或替换痕迹。该区域的高响应可能源于图像后期处理（如HDR增强或局部锐化），而非内容篡改。`pim` 的高响应区域（bbox [465, 434, 598, 568]）与 `trufor` 的候选区域无重叠，且 `pim` 未在 `trufor` 的候选区域提供佐证。`pim` 的高响应区域位于图像中…
- `autosplice__67476__authentic`（AutoSplice；真值局部 Not tampered；调用 probe>trufor；候选数 3；TruFor 最大响应/可靠性 0.5863/0.8987；PIM 最大响应 None）：原因命中 `["insufficient_evidence", "weak_or_unreliable_response", "no_specific_structure"]`；推理摘录：TruFor 返回的 c1 候选区域（[0, 978, 66, 1000]）响应 0.586（接近候选提取阈值），同区可靠性 0.866（高），但未达到强候选标准（响应需≥0.75）。原图中该区域为纯黑色背景，无具体物体、边界或文字结构能解释该热区的位置和形状。因此，该候选无法被解释为自然结构，但响应未达到强档，不足以支持局部 Tampered。其他候选 c2 和 c3 响应更低（0.509 和 0.528），可靠性中等或较低，且无具体结构解释。因此，局部编辑状态仍为 Uncertain，无足够证据支持或排除局部编辑。
- `autosplice__51724__authentic`（AutoSplice；真值局部 Not tampered；调用 trufor>pim；候选数 2；TruFor 最大响应/可靠性 0.7152/0.5126；PIM 最大响应 None）：原因命中 `["insufficient_evidence"]`；推理摘录：总体 verdict 为 Uncertain，因此 certainty 必须为 null。证据判断不变：TruFor 未检测到强局部编辑证据，且未发现具体结构解释该区域异常；PIM 未在该区域提供佐证，其响应未达到强候选标准。结论仍为 Uncertain。
- `columbia__canonxt_kodakdcs330_sub_19__authentic`（Columbia；真值局部 Not tampered；调用 probe>trufor>pim；候选数 5；TruFor 最大响应/可靠性 0.7273/0.8116；PIM 最大响应 0.6932）：原因命中 `["insufficient_evidence", "cannot_exclude_or_confirm", "weak_or_unreliable_response", "no_specific_structure"]`；推理摘录：PIM 返回高响应区域 c4（[478, 0, 747, 759]），响应 0.693（区域响应中等），但 PIM 无独立可靠性图，高响应不等同于高可靠性。该区域位于图像中部，原图内容为石质挡板与草坪，无明显编辑痕迹。TruFor 候选 c1（[0,0,765,1000]）响应 0.727（区域响应中等），同区可靠性 0.438（中等），覆盖全图 61.9%，但未达强档（需响应≥0.75 且可靠性≥0.60）。PIM 与 TruFor 响应区域部分重叠，但无同区 mask 交叠记录，不能写成同区共同支持。原图中无可见水印、logo、时间戳、边框或文字能解释 c4 的位置与形状，故无法排除。PIM 响应未达强档（需响应≥0.90），且无可靠性支持，不足以独立支持局部 Tampered。TruF…
- `columbia__canonxt_kodakdcs330_sub_11__authentic`（Columbia；真值局部 Not tampered；调用 probe>trufor>pim；候选数 4；TruFor 最大响应/可靠性 0.625/0.5338；PIM 最大响应 0.7179）：原因命中 `["weak_or_unreliable_response", "no_specific_structure"]`；推理摘录：PROBE 已测量，其原始分数为 0.055131，位于 [0.0, 0.2) 低档，方向为 Real，大幅减弱整图 AI 生成嫌疑。该分数不单独建立整体 Real，也不排除局部编辑，但结合图像内容（墙壁、画框、头发边缘清晰自然，无明显拼接或异常纹理），整体真伪倾向 Real。局部编辑方面，trufor 和 pim 均已测量。TruFor 返回的图级异常分数 0.0862（图级异常信号很弱），其主要候选 c1（[882, 0, 1000, 242]）响应 0.605（区域响应中等），同区可靠性 0.534（中等），但原图内容为自然墙壁纹理，无可见编辑痕迹或结构异常，无法解释该响应。PIM 返回的候选 c4（[346, 59, 938, 246]）响应 0.718（区域响应中等），位置在左侧，…

### 7.6 弃权减少是否提升局部准确率、是否付出漏检/误报/调用代价

| 指标 | 基线 | 新版 | 变化 |
|---|---:|---:|---:|
| 局部正确（全 60） | 42 | 47 | +5 |
| 局部弃权 | 10 | 2 | -8 |
| 局部漏检（编辑判 Not tampered） | 5 | 9 | +4 |
| 局部 FP（未编辑判 Tampered） | 3 | 2 | -1 |
| 专家调用总数 | 123 | 122 | -1 |
| PIM 调用次数 | 8 | 4 | -4 |
| 模型轮次 | 292 | 304 | +12 |
| 端到端耗时 s | 7020.64 | 8053.41 | +1032.77 |

- 原局部 Uncertain 共 10 张；新版局部 Uncertain 2 张，减少 8 张。原 Uncertain 转为确定标签 10 张：正确 7，错误 3；细分：Uncertain→Not tampered 判对 7，Uncertain→Tampered 判对 0，Uncertain→Not tampered 漏检 1，Uncertain→Tampered 局部 FP 2，仍 Uncertain 0。
- 原局部 Uncertain 中发生转化的 10 张：调用 25→21（-4），轮次 52→53（+1），端到端 1157.54→1141.35s（-16.19s）。
- 原非 Uncertain 而新版转为局部 Uncertain 的样本：`["autosplice__44747__authentic", "eb_gen_024_cat__edited"]`
- 相对基线新增局部漏检样本：`["autosplice__41587__edited", "autosplice__67476__edited", "columbia__canong3_canonxt_sub_15__edited", "eb_gen_081_ostrich__edited", "eb_gen_026_bird__edited"]`；相对基线移除/修复的漏检样本：`["autosplice__55762__edited"]`
- 相对基线新增局部 FP 样本：`["genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95", "genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95"]`；相对基线移除/修复的 FP 样本：`["genimage__SD15__836_sdv5_00039__q95", "mnw__Real__DIV2K_valid_HR__0857__q95", "eb_gen_081_ostrich__original"]`
- 转化样本中判错明细：`[{"sample_id": "genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95", "dataset": "GenImage", "truth_local": "Not tampered", "old_local": "Uncertain", "new_local": "Tampered", "new_local_correct": false}, {"sample_id": "genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95", "dataset": "GenImage", "truth_local": "Not tampered", "old_local": "Uncertain", "new_local": "Tampered", "new_local_correct": false}, {"sample_id": "eb_gen_026_bird__edited", "dataset": "EditBench", "truth_local": "Tampered", "old_local": "Uncertain", "new_local": "Not tampered", "new_local_correct": false}]`

- 局部正确构成：新增判对 11 张、丢失判对 6 张，净变化 +5；编辑图 TPR 0.6667→0.4444（-0.2223），局部漏检 5→9（+4），局部 FP 3→2（-1），局部 BA 0.6905→0.6865（-0.0040），mask-bbox/pixel IoU 0.4578/0.4079→0.3266/0.2748（-0.1312/-0.1331）。
- 总体与成本联动：总体正确 53→49（-4），总体 BA 0.868→0.7917（-0.0763），总体弃权 4→7（+3），真实图判对 19→16，Fake 主动漏检 1→2；实际专家调用 123→122（-1），PIM 8→4（-4），轮次 292→304（+12），端到端耗时 7020.64→8053.41s（+1032.77s）。
- 注意：本轮基线与新版的 GPU 标签不同（基线 RTX 4080 SUPER 32GB；新版 NVIDIA vGPU-32GB），虽然同为 32GB 容量与同一 torch/CUDA 栈，但耗时差异不能全部归因于提示词；调用/轮次/LAST CHECK 次数为更直接的运行负载指标。

- **判定**：局部正确数（全 60）净增 +5，但净增主要来自未编辑图 Uncertain→Not tampered 判对 （7 张），且 Uncertain 转化仍有 3 张判错（漏检 1 / 局部 FP 2）；同时出现 编辑图 Tampered 召回下降（12/18→8/18，漏检 5→9）；局部 BA 未提升（0.6905→0.6865）；定位 IoU 下降；总体正确 53→49、总体 BA 下降；总体弃权 4→7 增加。因此不能认定为“减少弃权真正提升了局部裁决能力”：它主要降低了未编辑弱证据样本的局部弃权并提高 specificity，但同时压缩了 Tampered 检出、定位与总体表现；属于混合且总体偏负面结果，不建议按当前形态合入。

## 8. 总体解读与后续建议

- **实验结论**：本轮只评估第 1 项语义统一的直接效果（不含独立调查状态、阶段分离、SFT 或 200 图复测）。总体正确 53→49、总体 BA 0.868→0.7917、总体弃权 4→7；局部弃权 10→2、局部正确（全 60）42→47、编辑图 Tampered 12→8/18、局部漏检 5→9、局部 BA 0.6905→0.6865、IoU 0.4578/0.4079→0.3266/0.2748。减少弃权主要把原局部 Uncertain 中 7 张未编辑图落为 Not tampered 判对（局部弃权 10→2），但同时导致 4 张原本正确 Tampered 退化为 Not tampered、1 张退化为 Uncertain，仅 1 张原漏检编辑图（55762 edited）被改对；净局部正确 +5 但召回/定位/总体下降，**不能判定为减少弃权真正提升了整体局部裁决能力**。
- **仍然存在的语义执行问题**：强候选存在但终裁非 Tampered 共 9 张（基线 6）；- 自然外观/无痕否定强候选 2 张（SD15 836 真值 Not tampered（旧 FP→新对，理由仍违反强候选优先级），41587 edited 真值 Tampered（旧正确→新漏检且总体 Real））；- 结构/水印解释强候选 5 张（081 orig/edited、026 orig、016 orig、SD15；其中 081 edited 为漏检）；- 强候选未被讨论/引用 3 张（e283、026 edited、024 orig；其中 026 edited 为漏检）；026 orig 还错误声称“均未达强候选”；026 edited 从旧 Uncertain 退化为 Not tampered 漏检。
- **弱/非强响应弃权**：新版仍有 2 张局部 Uncertain 且无强候选（44747 authentic，旧 Not tampered→新 Uncertain；024 cat edited，旧 Tampered→新 Uncertain）；基线为 7 张。多数旧弱响应 Uncertain 已落为 Not tampered，但新语义下仍有少量模型以视觉/可靠性疑点保留 Uncertain，需要结合第 2 项调查状态/原因审计是否合理。
- **总体行为副作用**：3 张 Real 图（de2be2cc、62b0de4a、columbia canon18a）在低 PROBE 且局部 Not tampered 下由 Real 变为总体 Uncertain；1 张 Real 图（eb70b946）因接受 TruFor 强候选变为 Fake（新增总体+局部 FP）；2 张编辑图（41587、columbia canonxt15）由 Fake 变 Real；总体正确 −4、BA −7.63pp、总体弃权 +3。强候选采纳还存在跨总体（PROBE 低分）冲突处理不一致和真实图强响应误报风险。
- **成本与工程**：实际专家调用 123→122（模型请求 123，含 1 次重复 trufor 跳过）；PIM 8→4；轮次 292→304；端到端耗时 7020.64→8053.41s（+1032.77s，+14.7%；GPU 标签不同，耗时差异不完全可控）；格式重试/截断 9/9 不变，协议/validation/evidence_check 失败 0；独立 synthesis 60/60 完成，但 warning 0→2、语义检查 0→2、jargon 7→6。
- **建议**：本轮语义统一在工程上可运行、提示词/配置完整可追溯，但原 60 图显示“减少弃权换局部正确数”以 Tampered 检出/定位和总体准确率下降为代价，且强候选语义执行不一致（自然视觉否定、未讨论、误称非强）与总体 Uncertain 副作用仍存在；**不建议按当前形态合并 main**。请审核后决定：优先修正强候选采纳/总体一致性与非强候选阈值处理，再评估第 2/3 项调查状态与阶段分离；SFT/200 图/千图仍按路线图后续进行。

## 9. 文件与复现

- 代码改动：`state_machine/candidate_policy.py`、`mllm/message_builder.py`、`state_machine/evidence_tokenizer.py`、`state_machine/controller.py`、`utils/coverage.py` 及测试（提交 `9ad45aca`）。
- 本目录：`prompt_deep_before.txt`、`prompt_deep_after.txt`、`prompt_deep.diff`、`run_config.json`、`run_60.log`、`batch1/`、`batch2/`、`analysis/`。
- `batch1/`、`batch2/` 含 records.json/jsonl、traces/、run_meta.json、failures.json、prompt_deep.txt、synthesis_system_prompt.*；原始轨迹已保留。
- `analysis/`：`report.md`（本文件）、`summary.json`、`per_image.csv`、`per_image_comparison.json`、`per_image_comparison.md`、`runtime_correspondence.json`（如生成）、`first_verdict_comparison.json`（如生成）。
- 复现命令：`python scripts/analyze_local_semantics_14144.py`（离线读取旧/新 records/traces，不调用模型/专家）。

