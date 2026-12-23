# §14.185 多轮原始图像与初始任务上下文修复及 A0/A1 16→60 对照

日期：2026-12-23（CST）  
分支：`codex/fix-original-image-context`（从最新 `origin/main` `7a353523` 新建，不继承 §14.180–§14.183 实验性提示/运行时；不合并 main）  
审计依据：`CONTROLLER_AUDIT.md`（§14.184，提交 `ea0d4c95` 取回）P-01/P-14；修复注记见 `CONTROLLER_AUDIT.md §14`  
代码/测试提交：`546b18d2`（含 `mllm/initial_context.py`、消息构造/controller/logger/clients/测试）；文档计划提交 `12dd56f1`

## 0. 摘要

- **确认并修复 P-01/P-14**：修复前 controller `conversation=[]`，首轮由 `build_messages()` 空 history 临时补原图+深判默认任务，之后历史从 assistant 开始，第二轮起丢失初始任务与原图；logger 另存不同任务（深判短句/快判句），实际输入、controller 会话与日志不一致。修复后统一由 `mllm/initial_context.py` 构造初始 user 消息（`<image>\n<task>`），controller 从第 1 轮起持续保存，每轮真实模型输入均保留首条初始 user：**原图只在第一条 user 附一次**，原图/专家附件按实际内容持续加载；快/深任务分别正确，深判首轮任务与系统提示与 A0 逐字不变（44,569 字符/sha16 `8270f418371e3fea`；快判 27,754/`7d4bfa117fab7a84`）。
- **日志/审计统一**：controller conversation 作为 trace `conversations` 唯一来源；`model_calls[].context_audit` 记录每次 attempt 的 model_turn/attempt/protocol_mode/request_mode、initial task、原图加载/次数/位置、专家附件角色/来源/证据轮次、实际图片总数、prompt hash、输入/视觉 token、临时格式纠正反馈等；`context_audit_summary` 汇总；原始 trace/records 未回写。
- **工程验证**：新增 `tests/test_original_image_context_14185.py` 16 项全部通过；全量 `pytest -q` = **2108 passed, 6 skipped, 2 warnings**（80.57s）；历史 A2_16/A2_60 消息构造离线复核：修复前 71/284 次 attempt 中仅首轮 16/60 次含任务（22.54%/21.13%）、follow-up 55/224 全丢任务；修复后重放 16/16、60/60 首轮含任务+唯一原图，附件总数保持 71/282，原图重复 0。
- **A0/A1 16 图对照（停止于门禁）**：A1 72/72 attempt 初始任务+原图、0 附件/路径/加载失败/跨会话/渲染违规，16/16 首轮 prompt 与输出同 A0 逐字一致；总体正确率两臂均 **13/16（81.25%）**；但局部正确 7/16→**6/16**、TP4→2、Recall .50→.25、F1 .571→.333、IoU 下降，0824 新增 Real→Fake/Tampered FP，55762/026 edited 局部 TP→Uncertain，024/026 original 改善为正确 Not tampered。因局部检测明显退化，按用户门禁**停止在 16 图、不自动运行 remaining44/完整60、不合并 main**；成本 visual tokens +33.75%、总 input −0.91%、wall −1.22%、GPU peak memory 不变、Prefix Cache 81.21→81.77%。详见 §5–§7。
- **策略保持**：PROBE/TruFor/PIM、权重/阈值、候选/空间/视觉包、FIRST LOOK/LAST CHECK 默认、标签一致性、证据引用/阈值校验、预算、独立 synthesis、串行/vLLM 配置、鉴伪策略均未改；未改提示词常量/阈值/其他控制器重构。

## 1. 修复前的实际调用链确认

- **代码路径**：`state_machine/controller.py:run()` 原 `conversation=[]`，首轮 `_generate_model(image_path, conversation)` 传入空 history；`mllm/message_builder.py:build_messages()` 只在 `not history` 时补 `[原图 + 深判长任务]`；模型输出后 controller 仅把 gpt 输出追加 conversation，logger 另由 `add_conversation_turn` 镜像；第二轮起 `history` 非空，首条为 assistant，不再含初始 user，原图不再加载（仅 evidence `image_paths` 作为图块）；`utils/logger.py:init_sft_session` 独立写短任务（fast 58 字符；deep 27 字符短句，`<image>\n`+短句共 35 字符），与真实首轮 deep 长任务不一致；`with_image_marker` 仅处理 `ask()` 且盲加 history[0]。
- **历史证据**：§14.180 A0_16 / §14.181 A2_16 实际 trace 的首轮 `model_calls[0].prompt_text` 含长 deep 任务+1 张原图，后续调用不含任务（仅 artifact 图），logger `conversations[0]` 仍为短句；A2 60 历史统计 60/60 首轮含任务、后续 221 次非重试调用未保留初始任务；重建 A2_16：71 次 model_calls attempt 中 16 次首轮含任务、55 次 follow-up 全无任务。旧 `build_messages` 任何含 `<image>` 的 user 轮都会重复加载原图，且加载失败仅静默跳过，无上下文审计字段；`QwenVLClient/Qwen3VLClient` 无 fast/deep 初始任务区分。

## 2. 修复实现

### 2.1 统一初始用户消息与会话历史

- 新增 `mllm/initial_context.py`（stdlib-only，避免 `state_machine/__init__` 循环导入）：
  - `DEEP_INITIAL_TASK`：A0 实际首轮任务原文 63 字符（`请分析这张图像的真实性，并使用法证工具箱开展多轮质证。首先输出 <planning> 标签，然后根据需要调用本会话提供的工具。`）；
  - `FAST_INITIAL_TASK`：现有 main 快判任务 58 字符（`请快速判断这张图像总体上更可能为 Real 还是 Fake。只回答总体结论和一句依据；证据充分就结案，有疑点再补测。`）；
  - `build_initial_user_message(request_mode)` 唯一返回 `{"from":"user","value":"<image>\n"+task}`；`artifact_audit_role` 把真实附件名映射为匿名角色（`original`/`original_crop`/`anomaly_map`/`reliability_map`/`candidate_crop` 等）。
- `state_machine/controller.py:run()`：加载图像/初始化 logger 后以同一初始消息初始化 `conversation`，贯穿所有后续轮次（证据、状态、LAST CHECK 反馈、格式纠正、强制结案、extra final-only）；证据 injection 轮往 conversation 写入 `image_meta`（仅安全元数据：role/source/call_id/evidence_id/visible_path/evidence_turn/model_turn，不含真实路径）；`finalize_sft(..., conversation=conversation)` 把 controller 会话作为 trace 唯一来源。
- `utils/logger.py`：`init_sft_session` 使用同一构造器/`initial_user_message`；`add_conversation_turn` 支持 `image_meta`；`finalize_sft(conversation=...)` 同步保存 trace `conversations` 并保持旧调用兼容。

### 2.2 原图/专家附件投递

- `mllm/message_builder.py` 新增 `build_messages_with_audit`（保留 `build_messages` 兼容返回）：只在**第一条 user 消息**加载原图一次（`<image>` 标记仅在该轮剥离）；assistant 永远只有文本，不带图；后续 user 轮只加载该轮 `image_paths`（最多 4 张，保留原顺序）并区分角色；第一轮本地视图兼容 ≤4 张；原图/附件加载失败写入 `load_failures`，不伪记为已加载；匿名可见路径继续使用 `evidence/<id>/<role>.png`，上下文审计不存真实路径。
- `with_image_marker()` 只给首个 user 补 `<image>`，不标记 assistant；`build_messages` 空 history 时也采用同一模式任务（deep 长任务/fast 短任务）。
- 独立 synthesis 构造 `prepare_independent_synthesis`/`build_independent_synthesis_messages` 未改；已验证其原图作为首张 attached image 正常加载、面板匿名角色保持。

### 2.3 客户端/后端与上下文审计

- `QwenVLClient`、`Qwen3VLClient`、`VLLMHttpQwen3VLClient`、`SessionQwen3VLClient` 接收并传递 `request_mode`；`main.build_pipeline`/`scripts/run_vllm_14160.py` 传入当前模式；`mllm/inference_runtime.build_optimized_session` 传 `mode`。
- 每次真实模型调用/attempt（包括 client 内部格式纠正重试）在 `model_calls[]` 写 `context_audit`：model_turn/attempt/protocol_mode/request_mode、initial_task_present/initial_task_matches_mode、original_image{expected,loaded,count,message_index,history_turn,error}、original_loaded、original_count/original_occurrences、expert_attachments[{role,source,call_id,evidence_id,evidence_turn,model_turn,message_index,history_turn,visible_path}]、expert_attachment_count、images_total/images_in_messages、image_roles/image_order、load_failures、message_roles/messages_len、temporary_feedback/temporary_feedback_count、prompt_sha256/chars、input_tokens/image_tokens/pil_images_attached；`prompt_text` 仍保存实际渲染模板（含临时纠正）。controller `_model_log()` 追加紧凑 `context_audit_summary`。
- controller 临时格式纠正/强制结案提示仍写入持久 conversation（下一轮 prompt 与 trace conversations/model_calls.prompt_text 可见）；client 内部重试不写回 controller conversation，但 `temporary_feedback`+`prompt_text`+`message_roles` 可从 model_calls 还原，保持原重试语义。

### 2.4 不变项（策略/边界）

PROBE/TruFor/PIM、三专家权重、专家阈值与分数描述、候选提取/排序/稳定 ID、跨专家空间关系/IoU 合并、候选裁剪/视觉证据包、FIRST LOOK/LAST CHECK 默认、标签一致性校验、证据引用/阈值校验、MAX_MODEL_TURNS/MAX_EXPERT_CALLS、深度独立 synthesis、原串行默认配置及 vLLM 推理配置均未改；未处理 P-02–P-25 其他审计问题（stale 状态声明校验、客观校验常开、状态机统一、提示词精简/冲突、证据采纳/XY-YX 等）与 SFT/新数据集评测。

## 3. 工程验证

- 新增 `tests/test_original_image_context_14185.py`（16 项，CPU）：首轮唯一原图/快深任务；PROBE 后续轮保留原图+任务；TruFor 原图+original_crop/anomaly_map/reliability_map 归属与 evidence_id/evidence_turn；TruFor+PIM 原图仅一次且附件顺序；LAST CHECK、client 内部格式纠正、controller 格式纠正、强制结案、extra final-only 全路径保留初始 user；串行 Qwen/Qwen3/VLLM/SharedBackend 消息结构与图片角色一致；并发会话隔离；无真实路径/数据集/标签泄露；原图加载失败显式记录；历史 assistant-first 会话修复前后结构对比；独立 synthesis 原图第一。
- 全量测试：`python -m pytest -q` = **2108 passed, 6 skipped, 2 warnings in 80.57s**（exit0）；日志保存 `test_results_14185_full_pytest.txt`/`test_results_14185_summary.txt`。仅更新 `tests/test_doc_layout.py` 根目录文档白名单以保留任务要求的 `CONTROLLER_AUDIT.md`。
- 历史消息构造验证：`git archive` 提取旧 §14.181 A2_16（16 trace）/完整 A2_60（60 trace）；A2_16 修复前 71 attempts 中仅首轮 16 次含任务（22.54%）、55 follow-up 全无任务；A2_60 修复前 284 attempts 中仅首轮 60 次含任务（21.13%）、224 follow-up 全无任务。以修复后 `build_messages_with_audit` 重放 `[初始 user]+旧 conversation[1:]`：A2_16 16/16 初始任务+1 原图、0 原图重复、附件总数保持 71、总图块 87；A2_60 60/60 初始任务+1 原图、0 原图重复、附件总数保持 282、总图块 342。单测另含 assistant-first 历史修复前后角色/附件结构对比。

## 4. A0/A1 同环境评测配置与样本

### 4.1 对照定义与独立性

- **A0**：最新 main `7a353523` 原始代码，独立 detached worktree `/root/autodl-tmp/innovation_project_a0_14185`；`run_meta.json` `env_before.git_commit=7a353523173334f8d6a9fc28de59469dc3add750`，`git_branch=HEAD`。未使用 §14.180–§14.183 任何实验分支改动。
- **A1**：修复分支 `codex/fix-original-image-context`，代码提交 `546b18d2`（`git_commit=546b18d277c2bb7391e017c87f36a525c30d55ba`）。
- **独立运行**：A0/A1 各自启动独立 vLLM HTTP 服务、独立 session/run 目录（`A0_16/`、`A1_16/`；后续 `A0_remaining44/`、`A1_remaining44/`），不复用历史 MLLM 输出；A0 在 A1 启动前已结束并释放 GPU。证据/记录目录互不覆盖；A0 的 trace `conversations` 保留原 main 行为（初始 user 为旧 logger 27 字符短句，`<image>\n`+短句共 35 字符；实际首轮 prompt 为 63 字符长任务），A1 trace `conversations` 为 controller 持久会话。
- **样本清单**（均来自 §14.181 实验目录的冻结 JPEG-q95 16/60 manifest，原样复制到本实验 `manifests/` 并校验）：
  - `samples_16_original.json`：16 条，sha256 `f7ffbe95f3b05e69a15713dcf272e7f3e4e4f0e3e1016d81e6dcb4ebcab64409`；
  - `samples_60_original.json`：60 条，sha256 `654ceec0924cfcc56c216aaa8baaf9d72f573bf11b79d0e691ce8ac73bbe0d81`；
  - `samples_remaining44.json`：44 条，sha256 `0cbe0a9777b84efee75623518f350cf16f4644612658818a4b4e0e8bc28a43a7`；
  - `samples_remaining44_abs.json`：同一 44 条/顺序，仅将图像/mask 相对路径解析为 `/root/autodl-tmp/innovation_project` 绝对路径（供 detached A0 worktree 读取），sha256 `edb4e81ba8f5cce9bc1a8e68b74446799cd7da221bb312b81ee887e6aa06f830`。
  - 60 图 = 16 代表样本 + 剩余 44 图；16 图为 §14.146–§14.151 历史代表集，包含 Columbia/EditBench/AutoSplice/MNW/GenImage 等的编辑与原图配对。

### 4.2 固定运行配置（A0/A1 `run_meta.json` 逐项一致）

| 项 | 值（A0/A1 相同） |
|---|---|
| 推理入口 | `scripts/run_vllm_14160.py --mode deep --runtime vllm_http --concurrency 4` |
| 模型 | `Qwen/Qwen3-VL-8B-Instruct` revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`，服务名 `qwen3-vl-8b` |
| vLLM | `/root/autodl-tmp/vllm_env_14164/bin/vllm` **0.35.0**；`dtype=bfloat16`，`--attention-backend FLASH_ATTN`，`--seed 0`，`--generation-config vllm` |
| GPU / 上下文 | RTX 4090 48GB（cgroup memory 98,784,247,808）; `max_model_len=65536`，`gpu_memory_utilization=0.78`，`max_num_seqs=4`，`max_num_batched_tokens=8192`，`limit_images=16`，`mm_processor_cache_gb=4.0`，`kv_cache_dtype=auto` |
| 缓存/确定性 | `--enable-prefix-caching`（Prefix Cache on）；`--batch-invariant` → 服务进程 `VLLM_BATCH_INVARIANT=1`；`kv_cache_memory_gib=18.08` / `131072` tokens；`server_log_info.model_loading_gib=16.58` |
| 专家缓存/权重 | 共同 JPEG-q95 专家 cache `.../five_dataset_baseline60_20261206/cache`；共同 PROBE cache `.../inference_acceleration_14165_20261221/expert_cache/probe_cache.json`；`real_experts=false`（复用已有专家测量缓存/协议，PROBE/TruFor/PIM 判定逻辑与 main 相同） |
| 控制器/提示/预算 | `--mode deep`，系统提示 44,569 字符 sha16 `8270f418371e3fea`；`DEEP_INITIAL_TASK` 63 字符（与 A0 首轮真实任务逐字相同）；A0/A1 均用 main 原鉴伪策略/阈值/预算/LAST CHECK/独立 synthesis，未改提示词/阈值/策略 |
| 记录参数 | `--log-submit-events`；A0 `arm=A0_deep_vllm_d_14185_16`，A1 `arm=A1_deep_vllm_d_14185_16` |

- 两个 `run_meta.json` 的 `runtime/backend/mode/concurrency/vllm_version/model_id/model_revision/served_model_name/enable_prefix_caching/batch_invariant/attention_backend/max_model_len/gpu_memory_utilization/max_num_seqs/max_num_batched_tokens/limit_images/mm_processor_cache_gb/seed/cache_dir/probe_cache/log_submit_events` 均一致；`server_cmd` 除随机端口外结构相同。A0 启动时间 `2026-12-23T20:33:26`，`wall_elapsed_s=716.659`，16 records/0 failures；A1 启动 `2026-12-23T20:46:27`（20:46:27 CST wrapper start；服务就绪后开始采样）。

## 5. 第一阶段：16 代表样本同环境 A0/A1 对照

> 结果文件：`A0_16/`、`A1_16/`（records.jsonl/records.json、failures.jsonl、perf_calls.jsonl、traces/、run.log、vllm_server.log、run_meta.json）；离线汇总/逐图/逐轮/完整性校验/案例见 `analysis/`（`summary_16.json`、`per_image_16.csv/json`、`turn_input_stats_16.csv/json`、`paired_A0_to_A1_16.json`、`validation_integrity_A1_16.json`、`cases_16.json`）。

### 5.1 A0（main `7a353523`）复现旧上下文链路

- A0 16/16 成功，`failures=0`，墙钟 **716.659s**（started 20:33:26–finished 20:46:13 CST），GPU util mean 96.51%，GPU memory used max 49,092.1 MB / total 49,140 MB（mean 37,423.7 MB；0.25s 采样）。
- **模型调用输入**：77 次 investigation attempt（73 个 model turns；含 4 次同 turn client/format retry 对应的 attempt）；**仅 16 次首轮含初始任务（20.78%），61 次后续调用 0 次含任务**；原图仅首轮加载 16 次（20.78%），后续 61 次 0 次原图；首轮 prompt 全 16 条相同，44,755 字符，sha16 `87887c2d8c19b218`（系统提示 44,569 + 63 字符长任务 + 图片标记/模板）。**所有 16 会话均在 call 2 首次丢失任务与原图**；专家附件总 154（均 2.0/次），无 load failure，无重复原图（旧 A0 本来只首轮加载原图）。
- **旧日志/会话不一致**：A0 trace `conversations[0]` 仍是旧 logger 27 字符短句（`<image>\n`+短句 35 字符）；同一 trace 的 `model_calls[0].prompt_text` 首轮实际是 63 字符长任务；后续 `conversations` 中的证据轮与 model_calls 对应但首条初始 user 与实际 prompt 不匹配（P-01/P-14 在 fresh main 上的直接复现）。
- **A0 质量/行为基线**：overall 正确 13/16（81.25%）；其余为总体 abstain 2（0824、gecko）与 Real→Fake 1（51724 authentic）；local 正确 7/16（43.75%；TP4/FP2/FN4/Uncertain7=edited4+unedited3；precision 0.6667、recall 0.5、F1 0.5714）；strong candidates 7 个，adopted-as-tampered 5、not adopted 2（均为 unedited 原图中的可解释结构，非漏检）；PIM 3/16、TruFor 16/16、double-local 3/16；format_retries 4、truncated_calls 4、protocol_violations 0、verdict_validation_failed 0、evidence_check_failed 0、synthesis completed 16/16。按行为：14/16 first tool=probe，2/16 trufor；14/16 在局部测量前先给 first verdict；LAST CHECK retest 15 calls/14 samples；duplicate skips 0。
- **A0 成本基线**：investigation input tokens 1,202,415；visual(image) tokens 141,316（77 calls，均值 1,835.27/call）；generated tokens 35,557；synthesis input 138,400、generated 3,603；单图 elapsed 合计 2,643.009s（均值 165.19s、中位 138.01s），perf call elapsed 合计 2,618.718s（TTFT 均值 0.897s、generate 均值 27.776s）；expert calls 33（2.0625/图），model turns 均值 4.5625/图；Prefix Cache investigation cached tokens 976,448 / prompt 1,202,415 = **81.21%**（synthesis 13.18%；all 74.19%）。
- **A0 16 逐图摘要**（truth / pred；顺序同 manifest）：

| sample_id | truth | A0 pred | strong adopted/total | order/turns | elapsed s | notes |
|---|---|---|---|---|---|---|
| mnw 0858 | Real/Not | Real/Not | 0/0 | probe,trufor /5 | 137.488 | correct |
| autosplice 51724 authentic | Real/Not | Fake/Tampered | 0/0 | trufor /3 | 101.738 | Real FP（弱候选误采纳） |
| columbia sub19 edited | Fake/Tampered | Fake/Tampered | 1/1 | trufor /2 | 60.488 | correct |
| autosplice 44747 edited | Fake/Tampered | Fake/Tampered | 1/1 | probe,trufor,pim /5 | 273.549 | correct；1 fmt/trunc |
| autosplice 67476 edited | Fake/Tampered | Fake/Uncertain | 0/0 | probe,trufor /5 | 120.688 | local FN (Uncertain) |
| autosplice 55762 edited | Fake/Tampered | Fake/Tampered | 0/0 | probe,trufor /5 | 128.638 | correct（非强候选采纳） |
| eb 024 cat original | Fake/Not | Fake/Uncertain | 0/1 | probe,trufor /4 | 237.538 | correct reject strong；1 fmt/trunc |
| eb 024 cat edited | Fake/Tampered | Fake/Uncertain | 0/0 | probe,trufor /4 | 106.760 | local FN (Uncertain) |
| eb 026 bird original | Fake/Not | Fake/Uncertain | 0/1 | probe,trufor /5 | 188.299 | correct reject strong (watermark) |
| eb 026 bird edited | Fake/Tampered | Fake/Tampered | 1/1 | probe,trufor /5 | 200.327 | correct |
| mnw 0824 | Real/Not | Uncertain/Uncertain | 0/0 | probe,trufor,pim /6 | 286.179 | abstain；1 fmt/trunc |
| genimage 3aac Real | Real/Not | Real/Not | 0/0 | probe,trufor /5 | 274.290 | correct；1 fmt/trunc |
| genimage SD15 836 | Fake/Not | Fake/Tampered | 2/2 | probe,trufor /4 | 97.806 | local FP |
| eb 110 gecko edited | Fake/Tampered | Uncertain/Uncertain | 0/0 | probe,trufor /5 | 123.582 | both abstain |
| genimage Midjourney 303 | Fake/Not | Fake/Not | 0/0 | probe,trufor /5 | 167.104 | correct |
| autosplice 51724 edited | Fake/Tampered | Fake/Uncertain | 0/0 | probe,trufor,pim /5 | 138.535 | local FN (Uncertain) |

- A0 日志检查：`run.log` 无 Traceback/FAILED/ERROR；`vllm_server.log` 仅启动阶段 CUDA expandable_segments 警告（`expandable_segments: memory mapping failed with OOM ... trying to map 20971520 bytes`，发生 20:33:53，加载期 allocator 提示，未影响启动/推理，后续 0 runtime OOM）；无运行失败。

### 5.2 A1（修复分支 `546b18d2`）输入/上下文完整性验证

- A1 16/16 成功，`failures=0`，墙钟 **707.899s**（started 20:46:31–finished 20:59:07 CST，wrapper 启动 20:46:27；`server_startup_s` 同级别）；0 runtime error，0 OOM（`vllm_server.log` 与 A0 同样只有启动期 expandable_segments 警告，无运行失败）；0 protocol_violations / verdict_validation_failed / evidence_check_failed；`format_retries=1`、`truncated_calls=1`（A0 为 4/4；见 Midjourney 303 重复退化一次客户端重试，重试记录仍保留初始任务+唯一原图）。
- **逐轮实际输入（A1 `context_audit`）**：72 次 model_call attempt（71 个 model turns，Midjourney 303 含 1 次 client 内部重试 attempt）；全部 **72/72** `initial_task_present=true`、`initial_task_matches_mode=true`、`original_loaded=true`、`original_count=1`、`original_occurrences=1`；56/56 后续 attempt 也全部保留初始任务与原图；`load_failures=0`、重复原图调用 0、无任务丢失/原图丢失样本；首条初始 task 与 A0 首轮 63 字符任务逐字一致。首轮 16 条 prompt 仍全部相同（44,755 字符，sha16 `87887c2d8c19b218`），首轮视觉 tokens 13,288 与 input tokens 166,552 与 A0 **完全相等**。
- **专家附件**：153 个专家附件（A0 154，因 A1 调用数少 5）；角色分布 `candidate_crop=50, original_crop=36, anomaly_map=36, reliability_map=31, original=72`（每 attempt 原图恰好 1）；平均 2.125 附件/attempt；每轮专家附件保持原顺序、每轮 ≤4，视觉 include 原图后总 images 225 vs A0 170（每轮多 1 张原图，而非每轮重复；无任何 assistant 图）。所有 153 个附件 `evidence_id` 均属于该会话 `evidence_chain`，`visible_path` 与 evidence_id 对应（0 bad attachments）；所有 `visible_path` 匿名（`evidence/E-.../...` 或 `original_image`），无 `/root`、`/autodl-tmp`、真实路径或标签泄露。
- **独立校验（0 违规）**：`analysis/validation_integrity_A1_16.json` 检查 16 records/72 calls/16 traces：context_audit 字段完整、`original_count==1`、`images_total==images_in_messages==sum(image_order)`、`images_total=original+attachments`、首图 role=original 且 message_index=1、图片只在 user 消息、无重复 `(message_index,visible_path,role)`、无加载失败、trace `conversations[0]` 为 `<image>\n`+63 字符深判任务、trace 中 assistant/gpt 轮无图片、trace metadata `model_calls` 与 record `model_calls` 全量相等、`context_audit_summary` 5 个 all_* 全 true 且 counts 与 calls 一致、prompt hash 与 call hash 一致、`input_stats` 与 context_audit tokens 一致；0 violations。`analysis/validation_prompt_render_A1_16.json` 解析每 call 实际渲染 `prompt_text`：角色序列与 `message_roles` 完全一致（含 client 临时纠正多出的 user 消息）、vision 占位符总数=images_total、首条 user 恰好 1 张图、所有 assistant 消息 0 图、初始任务文本恰好 1 次、所有 153 附件 evidence_id 归属正确；72 calls 全通过，0 violations。
- **trace / model_calls / logger 一致性**：A1 trace `conversations` 首轮为 controller 初始消息（长任务）；`trace.metadata.model_calls == record.model_calls` 16/16；`trace.metadata.context_audit_summary.calls` 与 records 一致；A1 trace 不再出现 A0 的“短句初始 user vs 长任务实际 prompt”分歧。独立 synthesis 未改，16/16 completed。
- **A0/A1 首轮对照**：16/16 `first_prompt_identical=true`（与 A0 首轮 44,755 字符 prompt 逐字相同）、16/16 `first_output_identical=true`（首轮模型输出相同）；**16/16 首次输入差异均出现在 call 2**，首次输出差异也均出现在 call 2（因后续历史中首次包含持续保留的原图+初始任务）。

### 5.3 16 图 A0/A1 结果对照

| sample | truth | A0 pred | A1 pred | A0 ok O/L | A1 ok O/L | A0 order/turn | A1 order/turn | A0 elapsed | A1 elapsed | A0 input/visual | A1 input/visual |
|---|---|---|---|---|---|---|---|---|---|---|---|
| mnw 0858 | Real/Not | Real/Not | Real/Not | 1/1 | 1/1 | probe>trufor/5 | probe>trufor/4 | 137.5 | 156.1 | 100760/30552 | 90595/35928 |
| autosplice 51724 authentic | Real/Not | Fake/Tampered | Uncertain/Uncertain | 0/0 | 0/0 | trufor/3 | trufor>pim/5 | 101.7 | 133.2 | 39907/516 | 79438/1600 |
| columbia sub19 edited | Fake/Tampered | Fake/Tampered | Fake/Tampered | 1/1 | 1/1 | trufor/2 | trufor/3 | 60.5 | 93.7 | 24907/1494 | 41818/3852 |
| autosplice 44747 edited | Fake/Tampered | Fake/Tampered | Fake/Tampered | 1/1 | 1/1 | probe>trufor>pim/5 | probe>trufor/3 | 273.5 | 91.0 | 91845/1423 | 36316/711 |
| autosplice 67476 edited | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | 1/0 | 1/0 | probe>trufor/5 | probe>trufor/4 | 120.7 | 83.8 | 67545/832 | 49479/776 |
| autosplice 55762 edited | Fake/Tampered | Fake/Tampered | Fake/Uncertain | 1/1 | 1/0 | probe>trufor/5 | probe>trufor/4 | 128.6 | 110.6 | 67811/902 | 50132/847 |
| eb 024 cat original | Fake/Not | Fake/Uncertain | Fake/Not | 1/0 | 1/1 | probe>trufor/4 | probe>trufor/5 | 237.5 | 186.4 | 70069/9110 | 87439/17196 |
| eb 024 cat edited | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | 1/0 | 1/0 | probe>trufor/4 | probe>trufor>pim/6 | 106.8 | 195.4 | 58407/8086 | 118188/24474 |
| eb 026 bird original | Fake/Not | Fake/Uncertain | Fake/Not | 1/0 | 1/1 | probe>trufor/5 | probe>trufor/5 | 188.3 | 169.6 | 81712/10952 | 85701/15048 |
| eb 026 bird edited | Fake/Tampered | Fake/Tampered | Fake/Uncertain | 1/1 | 1/0 | probe>trufor/5 | probe>trufor>pim/6 | 200.3 | 314.9 | 82933/13100 | 122363/23990 |
| mnw 0824 | Real/Not | Uncertain/Uncertain | Fake/Tampered | 0/0 | 0/0 | probe>trufor>pim/6 | probe>trufor/4 | 286.2 | 141.9 | 145613/40416 | 85838/31536 |
| genimage 3aac Real | Real/Not | Real/Not | Real/Uncertain | 1/1 | 1/0 | probe>trufor/5 | probe>trufor/4 | 274.3 | 121.2 | 83303/2472 | 52574/2004 |
| genimage SD15 836 | Fake/Not | Fake/Tampered | Fake/Tampered | 1/0 | 1/0 | probe>trufor/4 | probe>trufor>pim/5 | 97.8 | 148.3 | 51152/1219 | 78668/2838 |
| eb 110 gecko edited | Fake/Tampered | Unc/Unc | Unc/Unc | 0/0 | 0/0 | probe>trufor/5 | probe>trufor/4 | 123.6 | 102.3 | 80020/11504 | 66987/13552 |
| genimage Midjourney 303 | Fake/Not | Fake/Not | Fake/Not | 1/1 | 1/1 | probe>trufor/5 | probe>trufor/5 | 167.1 | 238.4 | 78379/7628 | 94503/13772 |
| autosplice 51724 edited | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | 1/0 | 1/0 | probe>trufor>pim/5 | probe>trufor/4 | 138.5 | 106.6 | 78052/1110 | 51470/882 |

**总体/局部指标（16 图）**：

- **总体**：A0 13/16（81.25%），A1 **13/16（81.25%）完全持平**；总体 abstain A0 2（0824、gecko）/A1 2（51724 authentic、gecko）；Real→Fake A0 1（51724 authentic）/A1 1（0824）；fake/real 错误总数相同，但错误分布发生一对一交换。
- **局部（出现退化信号）**：A0 local 正确 7/16（43.75%），TP4 FP2 FN4 Uncertain7（edited4+unedited3），precision 0.6667/recall 0.5/F1 0.5714，IoU bbox 0.3010/mask 0.2411，loc_hit 3；A1 local 正确 **6/16（37.50%）**，TP **2** FP2 FN**6** Uncertain**8**（edited6+unedited2），precision **0.50**/recall **0.25**/F1 **0.3333**，IoU bbox **0.2246**/mask **0.1721**，loc_hit **2**。**A1 在 8 张 edited 图上的 TP recall 从 4/8 降到 2/8，edited 集合的正确 Tampered 判为 Uncertain 增加 2 例（55762、026 edited）；局部正确数净 −1（丢失 3 例：55762、026 edited、3aac；获得 2 例：024 cat original、026 bird original 由 Uncertain 变正确的 Not tampered）；局部 FP 数量同为 2（A0: 51724 authentic、836；A1: 0824、836）**。A1 local FP 仍 2 例，且新增 0824（Real→Fake/Tampered）严重误报。
- **strong candidate/adoption**：A0 strong 7 个，adopted Tampered 5、not adopted 2（024 cat original c2 与 026 bird original c2，均为右下角水印区域，correct rejection）；A1 strong 7，adopted 4、not adopted 3（新增 026 bird edited c2 水印区域未采纳，其他为 024/026 original c2 正确拒绝）。`samples_final_local_tampered` 6→4。
- **行为/运行**：first_tool 分布不变（probe 14 / trufor 2）；提前 verdict（`first_verdict_only_probe`）14→10，局部已测后 verdict 2→6；autonomous calls 2→5（proactive 4、post-verdict1），PIM samples 3→4，double-local 3→4；LAST CHECK retest calls 15→13/samples14→11；客户端/格式临时反馈 4→1；model attempts 77→72、model turns 73→71；`format_retries` 4→1、`truncated_calls` 4→1；`protocol_violations=0` 两者，verdict validation/evidence check failed 0 两者，synthesis completed 16/16 两者。
- **结论（按用户通过门槛保守判断）**：条件 1–3（每轮原图/初始任务保留；无跨会话混淆/错位/重复原图；无新增运行错误/OOM/明显格式退化）均通过且验证充分；**条件 4 “总体和局部检测没有出现明显系统性退化” 未通过保守门槛**：总体持平但局部 TP recall/F1/IoU 明显下降、edited 图 TP 4→2、new Real FP 0824，且 A1 局部变化方向集中在“把原本正确 Tampered 变 Uncertain / 对 Real 图像更激进判 Fake”。因此按用户指示**停止在第一阶段 16 图，不自动启动剩余44/完整60**，保留全部结果先报告；未合并 main。

### 5.4 成本、视觉 token、显存、Prefix Cache 对照（16 图）

- **输入/视觉 token**：investigation input A0 1,202,415 → A1 1,191,509（**−10,906 / −0.91%**）；其中首轮 16 次 input 均为 **166,552**、首轮 visual 均为 **13,288**（完全相等）；后续 61→56 次调用 input 1,035,863→1,024,957（−1.05%），但 visual tokens 128,028→**175,718（+47,690 / +37.25%）**。总 investigation visual tokens 141,316→**189,006（+33.75%）**；平均每 call 1,835→2,625（+43.0%；因 call 数减少）；A1 每次 call 都带 1 张原图（原图自身视觉 tokens 随分辨率 96–2,688 不等），原图累计 72 次 vs A0 16 次；A0/A1 首轮 prompt 相同、input/visual tokens 全等。synthesis input 138,400→137,882（−0.37%）、synthesis generated 3,603→3,600；generated investigation 35,557→29,591（**−16.78%**）。
- **耗时/次数**：单图 elapsed 合计 2,643.009→2,393.431s（**−9.44%**，均值165.19→149.59s、中位138.01→137.56s）；perf call elapsed合计2,618.718→2,368.558s；wall **716.659→707.899s（−1.22%）**；TTFT 均值0.897→0.983s（**+9.6%**，视觉 prefix 增加），generate 均值27.776→26.493s（−4.6%）；expert calls总计33→34（均值2.0625→2.125），model turns均值4.5625→4.4375。
- **Prefix Cache**：investigation cached prompt tokens 976,448/1,202,415=**81.21%** → 974,336/1,191,509=**81.77%**（+0.56pp）；all calls including synthesis 994,688/1,340,815=74.19% → 992,576/1,329,391=**74.66%**（+0.47pp）；synthesis hit 13.18%→13.23%。虽然每次多带原图视觉 tokens，前缀共享/减少轮次使总缓存命中率略升、总输入 token 反降。
- **GPU/内存**：0.25s 采样 `gpu_summary`：A0 GPU util mean 96.51%、memory used max **49,092.1MB**（total 49,140MB）/mean 37,423.7MB；A1 util mean 96.12%、memory max **49,092.1MB 完全相同**/mean 37,537.7MB（+114MB / +0.3%）；`kv_cache_memory_gib=18.08`、`kv_cache_tokens=131072` 两者相同；无 OOM，未见额外内存占用峰值增长（仅均值采样略高）。
- **磁盘/副本**：未复制原图进 trace/context_audit；A0/A1 session evidence 目录共 A0 122 文件/81,384,925 bytes，A1 126 文件/83,123,772 bytes（+4 文件/+1.79MB，来源为 A1 多出的 1 次 PIM 专家证据包，不是原图副本）；A0/A1 trace JSON 各 16 个，records/logs 均在本实验目录；A1 trace metadata `context_audit` 只存匿名可见路径/元数据，无额外 image 数据。

## 6. 典型案例实际输入/回答与证据采纳对照

> 完整每 call prompt/输出/上下文审计见 `analysis/cases_16.json`（16 个代表案例 A0/A1 全量）、`A1_16/records.jsonl` 与 `traces/`；以下为人工核对摘要。

- **首轮完全受控**：所有 16 条 A0/A1 首轮 prompt 44,755 字符及首轮输出逐字相同；A1 的所有变化均在 call 2 首次加入“持续保留的原图+任务”后发生，不是采样随机差异。
- **autosplice 44747 edited（A0 Fake/Tampered，A1 Fake/Tampered；A1 更短更干净）**：A0 6 attempts/5 turns/probe+trufor+pim、1 次格式/truncated 修复、273.5s；A1 3 attempts/probe+trufor、90.98s、无 PIM/无格式失败。A1 call2 在带原图+probe 证据下直接决定调用 trufor（原图视觉锚点持续存在）；call3 最终报告定位红熊猫后半身 [641,370,887,544]，明确“原图无自然结构可解释该热区”，未采纳 PIM 仍给出正确 Tampered。强 TruFor 0.903/可靠性0.814 采纳，与 A0 一致；说明强证据采纳未受损且成本下降。
- **autosplice 55762 edited（A0 Fake/Tampered → A1 Fake/Uncertain，局部 TP 丢失）**：A0 接受 TruFor c1 响应 0.854/可靠性 0.546（非强候选），结合积木-苔藓过渡判 Tampered；A1 每次调用有原图+任务，call4 最终理由明确看到候选位于积木边缘/苔藓过渡，“原图内容显示自然过渡，无明显水印/文字等非内容结构”，但以“可靠性中等、PIM 未调用、无第二位专家同区支持”判 Uncertain。这是 A1 更强保守阈值/证据采纳变化（不是上下文构造错误），直接造成一个 edited TP 损失。
- **eb 026 bird edited（A0 Fake/Tampered → A1 Fake/Uncertain，局部 TP 丢失；引入 PIM）**：A0 probe+trufor 5 turns 200.3s 采纳 c1/c3 支持 Tampered；A1 6 turns/314.9s 增加 PIM；PIM 与 TruFor 在 c2（右下角 [944,854,1000,991]）同区交叠，A1 将注意力放在 c2 水印/交叠区域，最终对局部编辑写 Uncertain，强 c2 未采纳（审计 `strong_not_adopted_other_reference=1`）。A1 看到原图但被水印区重叠和“局部编辑内容无法从原图直接看出”误导，说明证据采纳/空间/水印语义仍未解决。
- **eb 024/026 original（A0 Fake/Uncertain → A1 Fake/Not tampered，局部正确性改善 2 例）**：两张未编辑原图的候选均包含右下角水印（024 c2 [946,856,996,990]、026 c2 [946,854,1000,990]，strong 但属非内容水印）；A0 都正确拒绝 c2 却因其他候选仍 Uncertain；A1 在每轮保留原图下逐项解释水印/珊瑚纹理等非内容结构，最终正确判 Not tampered。说明原图保留有助于把“可解释候选”落实到 Not tampered 结论；这两例也说明 `strong_not_adopted` 不全是错误，需区分水印正确拒绝与真实编辑误弃权。
- **genimage 0824 Real/Not tampered（A0 Uncertain/Uncertain → A1 Fake/Tampered，新增严重 FP）**：A0 probe、trufor、pim（7 calls/6 turns，1 次 fmt/trunc）谨慎弃权；A1 只 probe+trufor（4 calls/4 turns，无 PIM），将非强 TruFor c1（响应0.831/可靠性0.519）、c2（0.846/0.404）、c3（0.713/0.381）均判为 Tampered，理由为“船舵中心金属与木纹过渡不自然”；因 label consistency（local Tampered→overall Fake）将总体从 call3 的 Uncertain 改写为最终 call4 Fake。原图保留让模型对真实拍摄的船舵纹理产生视觉误判并过度采纳中低可靠候选，是本轮最值得关注的局部/总体新 FP。
- **genimage 3aac Real/Not tampered（A0 Real/Not → A1 Real/Uncertain，局部正确性丢失 1 例）**：两轮均只调用 probe+trufor（A0 5 turns/274.3s 含 1 次 fmt/trunc；A1 4 turns/121.2s 无格式失败）；A1 原图说明“无人机/植被/峡谷自然”，但仍以 TruFor c1 可靠性0.463不足强档为由判 Uncertain（A0 判 Not tampered）。这是模型保守阈值/弃权校准差异，整体仍正确 Real。
- **autosplice 51724 authentic Real/Not tampered（A0 Fake/Tampered FP → A1 Uncertain/Uncertain，FP 降为弃权）**：A0 将 TruFor c1（0.715/可靠性0.475，非强）判 Tampered；A1 在带原图+trufor 结果时判“可靠性中等不足独立支持”，随后调 PIM（pim 未形成同区独立高响应），最终 Uncertain（5 calls/turns，133.2s vs A03 turns 101.7s）。虽仍非正确 Real，但消除了 A0 的 Real→Fake/Tampered 误报；与 0824 新 FP 一对一交换。
- **columbia sub19 edited（两者均 Fake/Tampered）**：A0 2 turns 60.5s；A1 3 turns 93.7s：call2 已正确 Tampered，但报告中“后期合成”触发现有 LAST CHECK 覆盖检查（“异常图不是编辑历史，请描述响应位置强度及其局限”），追加 protocol final-only call3，输出相同 verdict/report。属控制器既有 LAST CHECK/措辞检查引起的额外轮次，不是上下文丢失或检测变化。
- **Midjourney 303（两者 Fake/Not tampered，A1 客户端临时纠正路径实测）**：A1 call2 输出重复退化截断（`format_error_code=repetition_degenerate`），client 内部 attempt1 追加临时格式纠正 user 消息；审计显示该 attempt 仍 `initial_task_present=true, original_count=1, temporary_feedback_count=1`，message_roles 增加一条 user 且 prompt 渲染校验通过，最终 5 turns 238.4s（A0 167.1s）；说明格式重试/重复退化路径原图与任务保留已实测，且记录可从 model_calls 还原。
- **其余案例**：0858（两者 Real/Not，A1 4 vs5 turns，156 vs137s）、67476（两者 Fake/Uncertain，A1 4 vs5 turns，84 vs121s）、024 edited（两者 Fake/Uncertain，A1 增 PIM 6 vs4 turns，195 vs107s）、026 orig/edited 等见表；51724 edited（两者 Fake/Uncertain，A1 4 vs5 turns 106.6 vs138.5s）、836（两者 Fake/Tampered，A1 增 PIM5 vs4 turns 148 vs98s）、gecko（两者 Uncertain/Uncertain，A1 4 vs5 turns 102 vs124s）。

## 7. 归因与 8 个问题回答

1. **旧版为什么会丢失原图和初始任务？涉及哪些代码路径和日志不一致？**
   - `state_machine/controller.py:run()` 原 `conversation=[]`（审计行 3594），从不把初始 user 放入 controller conversation；首轮 `_generate_model` 以空 history 调 `mllm/message_builder.py:build_messages()`（1049-1112），仅在 `not history` 时临时拼 `[原图 + 硬编码 63 字符深判长任务]`；之后只把 gpt 输出追加 conversation（原 3817），第二轮起 history 首条是 assistant，不再含初始 user/原图，原图不再加载；后续证据轮只按 `image_paths` 附 artifact 图。
   - `utils/logger.py:init_sft_session` 另存 shorter 初始 user（deep 27 字符短句 `<image>\n`+短句共35字符；fast 58 字符），与真实首轮 deep 长任务不一致；`with_image_marker` 旧实现只处理 `ask`/盲加首条 history；client 未记录上下文审计。
   - Fresh A0 复现：77 次 attempt 中仅 16 次首轮含任务/原图（20.78%），61 次 follow-up 全部丢失（0/61）；trace `conversations[0]` 是 27 字符短句而 `model_calls[0].prompt_text` 是 63 字符长任务；历史 §14.181 A2_16/A2_60 也从 22.54%/21.13% 首轮任务率、follow-up 0 复现（见 `historical_message_comparison_14185.json`）。

2. **修复后实际模型输入、controller 会话、logger 会话和 model_calls 是否一致？逐轮如何保证？**
   - 是。新增 `mllm/initial_context.py` 唯一构造 `build_initial_user_message(mode)` → `<image>\n`+对应任务；controller 以该消息初始化持久 `conversation`，logger 使用同一消息，`finalize_sft(conversation=...)` 令 trace `conversations` 与 controller 会话同源；`build_messages_with_audit` 每轮从同一持久 history 构造实际 messages，原图只在首条 user 加载一次，其余 user 证据轮按 `image_paths`（≤4、原顺序、`image_meta` 角色/归属/来源）加载；assistant 永远文本。
   - 每次 attempt（含 client 表格纠正）记 `model_calls[].context_audit`，`model_log.context_audit_summary` 汇总；A1 16 图验证：72/72 attempt initial task+唯一原图、0 load failure、0 duplicate；trace metadata model_calls==record model_calls 16/16；render 校验 72/72 角色/vision 占位/任务次数/153 附件 evidence_id 全通过；16/16 trace 首条 user 为完整初始消息。边界：client 内部临时格式纠正只在当次 messages/prompt_text 与 `temporary_feedback` 中（保持原重试语义，可由 model_calls 还原，不反写 controller conversation）；独立 synthesis 仍用自身 frozen 构造（已验证原图第一张，本轮未改）。

3. **修复后模型是否更好地理解原图局部位置、对象与周边环境？**
   - 不能宣称普遍提升；首轮完全相同，后续 A1 确实每轮可重新看到原图+任务，输出中也更多直接引用原图结构（如 44747 红熊猫后身尾部、026 original 珊瑚礁/水印、0824 船舵金属木纹、3aac 无人机/峡谷自然纹理）。实际效果是混合的：在 024/026 original 上帮助模型把可解释候选统一落到正确 Not tampered（2 例收益）；在 44747 上减少轮次/PIM/截断且保持正确；但在 55762、026 edited、3aac 上模型更保守或更迟疑（局部正确丢失），在 0824 上甚至把真实船舵纹理误读为不自然编辑并过度采纳中低可靠候选（新增 Fake/Tampered FP），51724 authentic 也只是从错误 Fake/Tampered 降为 Uncertain（未正确 Real）。因此原图可见性本身不是视觉理解保证，模型仍会视觉误判/校准漂移。

4. **强证据被自然视觉解释否决的现象是否减少？**
   - 16 图未显示减少，反而在强候选采纳审计上略偏保守/分化：strong candidates 7 个，A0 adopted-as-tampered 5、not adopted 2（均为 024/026 original 的右下角水印 c2，正确排除）；A1 adopted 4、not adopted 3（多出 026 edited 的 strong c2 水印区未采纳，final Uncertain，局部 TP 损失；另有 024/026 original c2 仍正确排除）。A0 在 024/026 original 上已正确识别水印但停在 Uncertain，A1 给出更明确的 Not tampered（收益不是“减少否决”，而是“合理否决后完成一致性裁决”）。另一方面，A1 在 0824 上将 3 个非强 TruFor 中低可靠候选采纳为 Tampered（并非强证据被否决，而是中低证据被过度采纳）。P-22 类证据采纳/反证/弃权仍是主瓶颈；本轮未改变阈值/采纳规则，不能靠上下文修复解决。

5. **最终检测、真实图 FP、弃权、PIM 使用、总体质量有何变化？**
   - 总体：accuracy 13/16=81.25% 完全相同；总体错误数相同，但 51724 authentic 从 Real→Fake(Fake/Tampered) 改为 Uncertain/Uncertain，0824 从 Uncertain/Uncertain 改为 Fake/Tampered（总体 Real FP 从 51724 authentic 移到 0824，仍 1 例；总体 abstain 仍 2 例但由 0824→51724 authentic；gecko 仍 Uncertain）。
   - 局部：**退化信号明显**：local correct 7/16(43.75%)→6/16(37.5%)；TP4→2，FP2→2，FN4→6，Uncertain7→8（edited uncertain 4→6），precision0.667→0.50，recall0.50→0.25，F1 0.571→0.333，IoU bbox0.301→0.225/mask0.241→0.172，loc_hit3→2；edited TP recall 4/8→2/8。真实图局部 FP 仍 2（51724 authentic→0824 交换，836 仍 FP）；024/026 original 从 Uncertain 变正确 Not tampered（+2），但 55762/026 edited TP→Uncertain、3aac Not→Uncertain（−3），净 −1。
   - 行为/PIM/运行：PIM samples3→4、double-local3→4、expert calls33→34；first_tool 不变；early verdict 14→10；last_check retests 15/14→13/11；attempts77→72、turns73→71；format_retries4→1、truncated4→1；protocol/verdict validation/evidence check failed 0；synthesis 16/16 completed。总体不变但局部 detection recall/F1 下降，故未达到“局部无明显系统性退化”门槛。

6. **视觉 token、Memory 占用、运行时增加多少？**
   - investigation visual tokens 141,316→189,006（**+47,690 / +33.75%**；其中首轮完全相等 13,288，后续 128,028→175,718/+37.25%）；每次调用均值1,835→2,625（+43%）；原图加载次数16→72（每 call 一张）；但总 investigation input tokens 1,202,415→1,191,509（**−0.91%**，因 attempts −5、生成 −16.8%），synthesis input −0.37%、generated −0.08%。实际耗时未增反降：单图 elapsed合计 −9.44% (2643.009→2393.431s)，wall −1.22% (716.659→707.899s)；TTFT 均值 +9.6%（0.897→0.983s）反映额外视觉 prefix，但 generate −4.6%；Prefix Cache 命中率 investigation 81.21%→81.77%、all 74.19%→74.66%。GPU 0.25s 采样：peak memory 均 **49,092.1MB/49,140MB** 不变；mean memory 37,423.7→37,537.7MB（+114MB/+0.3%）；GPU util mean 96.51→96.12%；KV cache 预分配 18.08GiB/131072 tokens 不变；无 OOM/额外副本（evidence 文件 +4 仅来自多1次 PIM 包，非原图拷贝）。

7. **如果出现检测差异，如何区分上下文丢失修复、controller 状态冲突、模型证据采纳三者的贡献？**
   - 本轮设计提供了清晰分层：①A0/A1 首轮 16/16 prompt 与输出逐字相同，16/16 首次 input/output 差异都在 call2，故所有后续差异均由“历史持续保留原图+任务”直接触发，排除采样随机/首轮基线漂移；②上下文构造经 72/72 audit + render 校验+模型输入/trace/model_calls 全一致，未发现附件错位/重复原图/跨会话，因此 55762、3aac、026 edited 的局部 TP 丢失与 0824 新增 FP 不是上下文丢失或构造错误，而是改变后的模型证据采纳/视觉解释/保守阈值行为；③controller 既有状态/校验约束仍有贡献：0824 call3 先给局部 Tampered/总体 Uncertain，被 label consistency 强制改为总体 Fake（call4 protocol final）；columbia call2 因“后期合成”措辞触发 LAST CHECK 覆盖重写（call3 同 verdict 额外一轮）；026 edited PIM 与 TruFor c2 水印区 overlap 提示影响最终 Uncertain；024/026 original c2 水印在 adoption audit 中被正确识别为可解释非内容结构。故归因是：上下文修复本身已验证成功且因果触发行为变化；局部退化主因在模型采纳/弃权/视觉解释与既有 controller 校验/措辞反馈叠加，不是上下文构造 bug，也不应当用规则硬修替代模型判断。样本仅 16，归因强度有限，完整 60 需先解决门禁或用户批准继续。

8. **是否建议合并 main？下一步是否应进行统一 investigation state 与客观验证？**
   - **暂不建议合并 main**。原因：工程修复（P-01/P-14）本身正确、关键测试/全量 2108 通过、16 图上下文/运行完整性通过，但第一阶段满足停止条件：local TP recall/F1/IoU 明显下降、edited TP 4→2、0824 新增 Real→Fake/Tampered 严重 FP——按用户门槛不能把“总体持平但局部退化”当作无退化合并/扩样；当前分支 `codex/fix-original-image-context` 保留提交与全部结果，等待用户复核后再决定是否接受该局部折中、继续剩余44/60，或先修采纳/校准。
   - **下一步建议**：先在统一 investigation state 与客观验证框架下做受控排查（P-05/P-16/P-17/P-18/P-19/P-20）：把证据数据结构/当前状态/客观阈值校验/最终反馈统一为单一真值，定位 55762/026 edited 的保守/水印误导、3aac 弃权、0824 视觉误判与 LAST CHECK 额外轮次；不要用控制器硬规则直接改标签，也不要将本轮上下文修复当成检测提升；保持当前鉴伪策略/阈值/预算不改，待局部退化原因厘清并重新通过 16 图门禁后，再按用户批准扩展到剩余44/60、SFT 或其他优化。

## 8. 第一阶段状态、交付物与下一步

- **状态**：代码/测试修复完成并提交（`546b18d2`）；工程验证、历史消息对比、A0/A1 16 图独立同环境评测完成（A0_16、A1_16）；按用户门禁在 16 图后停止，**未运行 remaining44/完整60**（原因见 §5.3/§7）；未合并 main。
- **交付物目录** `sft_data/original_image_context_14185_20261223/`：
  - `manifests/`（16/60/remaining44/abs manifest + meta，sha256 校验）；
  - 工程验证：`test_results_14185_full_pytest.txt`、`test_results_14185_summary.txt`、`analysis/historical_message_comparison_14185.json`、`analysis/validation_integrity_A1_16.json`、`analysis/validation_prompt_render_A1_16.json`；
  - 运行配置/版本/日志：`A0_16/run_meta.json`、`A1_16/run_meta.json`、`analysis/config_14185.json`、两臂 `run.log`、`vllm_server.log`、`server_metrics_before.txt`、`failures.jsonl`、`perf_calls.jsonl`；
  - 记录/trace：`A0_16/{records.jsonl,records.json,traces/}`、`A1_16/{records.jsonl,records.json,traces/}`（原始证据图片文件仍在各自工作树 `traces/evidence/`，未复制进记录/报告，未改历史 trace）；
  - 逐图/逐轮/案例/成本：`analysis/{summary_16.json,per_image_16.csv,per_image_16.json,turn_input_stats_16.csv,turn_input_stats_16.json,paired_A0_to_A1_16.json,paired_changed_16.json,paired_quality_changed_16.json,cases_16.json}`；
  - 本报告 `REPORT_14185.md`。
- **可复现性**：分析器 `scripts/analyze_original_image_context_14185.py`（CPU-only，读取 records/traces/manifests，默认输出 `analysis/`；未标 60 不完整时自动跳过 phase 60）；A0 独立 worktree `/root/autodl-tmp/innovation_project_a0_14185`（main `7a353523`，保留运行结束状态）；A1 当前分支 `546b18d2`；A0/A1 运行配置除端口/提交外逐项相同。
- **未开展/待用户确认**：remaining44（44 图）与完整60、完整 80/260/2000、SFT/新数据集、P-02–P-25 其他审计/提示/状态重构、策略阈值调整均未做；下一步等待用户复核 16 图局部退化信号并决定继续剩余44/调查采纳校准/合并策略；不自动合并 main。
