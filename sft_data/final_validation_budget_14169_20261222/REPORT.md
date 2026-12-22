# §14.169 最终标签一致性与预算分配修复：独立迁移与三阶段实验报告

- 日期：2026-12-22
- 分支：`codex/deep-final-validation-budget`，基于最新 `origin/main @ 0fcaa3d6`（轻量 A0/D0 worktree 同 `0fcaa3d6`）
- 历史参考：`codex/deep-investigation-state @ 8c09384f` §14.154（核心 `622ed0e5`）、`DEEP_STRATEGY_REVIEW.md`
- 范围：仅迁移 §14.154 最终标签一致性/预算分配修复；未迁独立调查状态、阶段分离、空间证据扩展、首调策略、局部证据融合；未调专家阈值/提示词/权重/解码；未做 SFT/新200图；未合并 main。当前分支等待复核。

## 0. 结论摘要

1. **§14.154 修复已成功独立迁移**到当前 main 的 `state_machine/controller.py` 现有 `verdict_validation` 管线：不再依赖历史分支的三阶段运行时，保留 main 的 AD-1、§14.163/14.164 格式解析修复、证据引用校验、独立 synthesis 和 A/C/D 配置。
2. **真实冲突与预算边界问题得到解决**：第三阶段 D0（main）唯一真实标签冲突样本 `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95`（真值 Fake/Not tampered）在 turn6 输出 `Uncertain/Tampered` 后，D0 在 turn7 以 `budget_exhausted` 失败（`verdict_validation.failed`、`verdict_validation_failed=true`、synthesis `skipped_invalid_verdict`）；D1 在普通轮次耗尽后使用**唯一一次额外 final-only 修正**，将同一冲突修正为 `Fake/Tampered`，`pass_after_correction`、校验失败 false、synthesis completed。总体正确 48→49，总体弃权 7→6，校验失败 1→0，synthesis 59→60。
3. **未出现无依据局部降级**：全部真实推理运行（A0/A1 3 + A0/A1 16 + D0/D1 60，共 158 次会话）中 `local_downgrade` 均为 0、`local_downgrade_audit` 均未出现；D1 Glide 保留局部 Tampered、仅按逻辑规则修正总体为 Fake。单元测试覆盖了“仅降级绕检查”会被记录为 `downgrade_merely_to_clear_conflict`，以及有证据重判为 `reasonable_rejudgment`。
4. **正常合法样本不受影响**：A 串行 16/16 原始模型输出、synthesis、标签、调用、轮次、校验状态完全一致（0 变化）；D 并发 59/60 原始模型输出与 synthesis 完全一致，唯一变化是 D0 中真实冲突的 Glide；660 条已有 main 记录离线回放 0 冲突/0 额外修正。额外修正服务仅在真实冲突出现时触发。
5. **串行与并发均正常**：A 串行 38/38 次会话完成；D vLLM 0.35 c4 Prefix Cache 开 BI 开 120/120 次会话完成，0 failures，无非法工具执行、无格式/协议异常；D1 全部 60 条 synthesis completed，峰值显存 38.394GB。
6. **建议合并进正式 main**（待用户复核后）：这是隔离良好的工程修复，实际冲突样本有明确收益（1 次额外 final-only 挽回 1 次失败），正常样本零回归；额外修正时间成本 27.979s（仅 1 个冲突会话，约占 D1 组墙钟 1.1%）。合并前保留本分支提交与完整实验报告，不夹带策略改动。

## 1. 代码修改与工程验证

### 1.1 修改文件
- `state_machine/controller.py`：基于 main 现有 `_local_tampered_overall_conflict` / `_final_validation_feedback` / `verdict_validation` 差量迁移：
  - `_final_validation_feedback`：冲突优先四点反馈（局部 Tampered ⇒ 总体 Fake；总体 Fake 可由整图生成或局部篡改任一成立；PROBE 低分不否定局部；真实底图+局部 Tampered 仍总体 Fake；保留有证据局部判断，禁止仅为一致无依据降级），支持 `extra_final_only` 与合并其他同轮结案反馈；`_validation_other_review_entries` 移除重复标签冲突覆盖项避免重复指令。
  - 在 LAST CHECK/覆盖复核投递前优先检测标签冲突（`accepted` 正式 verdict；独立于 `self._last_check` 与 `last_check_seen_issues` 去重）；普通预算有余量时投递合并反馈并复用现有轮次；修正轮只接受 verdict，工具调用在执行前拒绝并记录。
  - 预算边界/强制结案（`closing_turn`）冲突延后到循环后唯一一次 final-only 修正（`_request_conclusion(..., protocol_mode="final")`，不重开调查/禁工具/不增加普通上限）；失败时保留原始与修正输出，设 `verdict_validation_failed`/`verdict_validation_failure_reason`，控制器不静默修改标签。
  - 审计：`local_downgrade_audit`（before/after 标签、reasoning/report、局部证据快照、`classification` 与依据）、`turn_accounting`（`normal_model_turns`/`forced_conclusion_turns`/`extra_final_validation_turns`/`total_model_turns`/预算/触发原因/校验状态）、`verdict_validation.corrected_calls_requested/executed`、`extra_final_only`（before/after/output/feedback/calls_requested/executed/status/failure_reason）。审计只记录不改裁决。
  - 未改提示词、专家阈值/权重、AD-1 证据账本、格式修复、引用检查、独立 synthesis、A/C/D 配置和快路径。
- `tests/test_final_validation_budget_14169.py`（新增 11 项）：正常合法裁决直通、剩余预算冲突合并反馈、末轮冲突额外 final-only、强制结案冲突、额外轮仍冲突/格式错误/请求工具、LAST CHECK 关闭/去重耗尽仍校验、无依据局部降级审计、合理重判审计、额外轮降级审计。
- `tests/test_last_check_dedup.py`：按新优先级语义更新冲突样本断言（原测试期待普通 coverage review 单独投递；现合并到优先标签校验反馈）。
- `tests/test_doc_layout.py`：将 §14.168 已交付根文档 `DEEP_STRATEGY_REVIEW.md` 加入根文档允许列表（修复 base main 既有 full pytest 失败）。
- `scripts/audit_final_validation_14169.py` + `engineering/offline_replay.json`：扫描已有 main 记录，确认合法裁决不触发额外修正。

### 1.2 测试与离线回放
- 专项回归：`pytest -q tests/test_final_validation_budget_14169.py tests/test_final_verdict_validation_deepbase.py tests/test_last_check_dedup.py tests/test_shared_first_look_last_check.py tests/test_candidate_followups.py tests/test_deep_local_hint.py tests/test_dual_expert_loop.py` → **73 passed**。
- 全量：`pytest -q` → **2017 passed, 6 skipped, 2 warnings in 76.18s**（退出码 0）。
- 已有记录离线回放：§14.141 full60 60 + §14.166 A/C/D 各 200，共 **660 条**；`final_label_conflicts=0`、`would_trigger_validation_correction=0`、`missing_verdict_validation=0`、`verdict_validation.status=pass 660/660`、`extra_final_only_used=0`。详情见 `engineering/offline_replay.json`。

## 2. 第一阶段：3 张历史冲突样本（真实推理 + 历史输出离线回放）

### 2.1 真实推理 A0（main） vs A1（修复）
- 配置：正式 A 串行 `deep_serial_a`，Transformers 原始串行；同模型 Qwen3-VL-8B-Instruct `0c351dd0` BF16 greedy non-thinking、调查 2048/synthesis 1024、三专家、JPEG-q95、同一 `probe_cache`（sha `b539b2a2…`）与 baseline60 `trufor_raw/pim_raw` 缓存、`LAST CHECK`/candidate exclusion 开；清单 `samples_3.json`（sub13/sub18/eb016 edited，sha `72a4d464…`）。
- 结果：A0/A1 **真实推理均未复现历史标签冲突**；均 3/3 `Fake/Tampered`、总体/局部判对 3/3、both 3/3、编辑检出 3/3、Real FP 0、弃权 0、校验失败 0、局部降级 0、额外轮 0、synthesis 3/3 completed；调用总数均 5（均 1.667）、平均轮次 3.333、格式重试/截断均 1/1（sub13 turn2 一次 `repetition_degenerate` 截断重试，两臂相同）；墙钟 A0 215.449s / A1 211.951s；峰值显存均 24.135GB。A1 仅新增 `extra_final_only.used=false`/审计字段，正常路径零额外轮次、零额外专家调用。
- 逐轮原文、校验/LAST CHECK 事件见 `stage1_three_samples/analysis/turn_timeline.json` 与 `trace`；报告 `stage1_three_samples/analysis/report.md`。

### 2.2 历史原始输出离线回放（明确非真实推理）
- 脚本 `scripts/replay_historical_validation_14169.py`：加载历史 §14.152 旧冲突原始输出（sub13、eb016）作为 turn2–6 连续 5 次正式裁决，再喂 §14.154 修正输出作为 turn7；sub18 用正常合法裁决。使用 mock 本地专家 + scripted client；不加载/调用模型权重；synthesis 因 scripted client 接口不完整而失败，不用于评价真实 synthesis。
- 回放结果：A0 main：sub13 在 7 轮中经旧 LAST CHECK/证据检查/旧门禁偶然转 Fake/Tampered（1 条旧校验反馈、无优先四点/审计/extra）；eb016 在第 6 轮以 `budget_exhausted` 失败（`verdict_validation_failed=true`、synthesis skipped），复现历史风险。A1 fixed：sub13/eb016 自 turn2 起优先投递四点合并校验反馈（各 4 条），最终均 `Fake/Tampered`、`pass_after_correction`、校验失败 false、局部无降级（`local_downgrade_audit=null`）、无非法工具执行；回放中历史输出含 fabricated evidence，在 turn6 后触发证据检查重写，因此 `extra_final_only.used=false`（额外 final-only 的真实触发由第三阶段 D1 与单元测试覆盖）。

**第一阶段判定：通过**（合法结案、无无依据局部降级、无重复反馈/非法调用、真实推理 synthesis 3/3 正常）。

## 3. 第二阶段：原 16 代表样本 A0/A1 串行对照

- 清单：`samples_16.json`（§14.146–§14.151 原 16 图，sha `f7ffbe95…`）；A0=main `0fcaa3d6` 轻量 worktree，A1=修复分支；正式 A 串行，同模型/解码/缓存/probe_cache。
- 覆盖：A0/A1 均 16/16 完成，failures 0；A0 墙钟 1183.758s，A1 1184.753s；峰值显存均 26637.1MB（26.04GB）。
- 质量（两臂完全一致）：总体 14/16（.875，弃权 2、Real FP 0、Fake 检出 11）；局部 8/16（.500，编辑检出 4/8、编辑弃权 3、未编辑 FP 0/8、未编辑弃权 4、局部弃权 7、局部 F1 .6667）；both-correct 8/16；bbox IoU .3764、mask IoU .3096、hit 4。配对：总体 both_correct 14/both_incorrect 2；局部 both_correct 8/both_incorrect 8；both 8/8；McNemar exact p=1.0。
- 行为/工程（两臂完全一致）：首调 PROBE14/TruFor2；调用路径 probe/trufor 14、trufor/pim/probe 1、trufor 1；单/双/三工具 1/14/1；专家调用总数 32（均 2.0）；平均轮次 4.812（P50 5、P95 7）；格式重试 2、截断 1；`verdict_validation` 全部 pass；校验失败 0、标签冲突纠正 0、额外 final-only 0、局部降级 0；独立 synthesis 16/16 completed（100%）。
- 原始输出核对：16/16 样本的 `model_calls.raw_output` 与 `synthesis_output_text` 两臂完全一致；**变化样本 0**。正常合法裁决不受修复影响。

**第二阶段判定：通过**（无任何质量/行为退化，零新增校验/轮次/调用），自动进入第三阶段。

## 4. 第三阶段：原 60 图正式 D 配置 D0/D1 并发对照

### 4.1 配置与运行
- 清单：正式 `samples_60.json`（sha `654cee…`，60 图；拆为 batch1 1–30 sha `8132ae53…`、batch2 31–60 sha `8923e017…`，顺序不变）。
- 正式 D：vLLM 0.35（`/root/autodl-tmp/vllm_env_14164`），concurrency=4，`FLASH_ATTN`，Prefix Cache 开，`VLLM_BATCH_INVARIANT=1`（BI on），`max_model_len=65536`、`gpu_memory_utilization=.78`、`max_num_seqs=4`、`max_num_batched_tokens=8192`、`limit_images=16`、`mm_processor_cache_gb=4.0`、`seed=0`；D0=main `0fcaa3d6`（轻量 worktree `innovation_project_main_14169`），D1=修复分支；每组独立 fresh server、同一 server 连续跑 30+30 两批，同 probe_cache/baseline60 TruFor+PIM 缓存/模型/解码。
- 运行：D0 冷启动 50.073s、总墙钟 2539.667s（batch1 1237.594s、batch2 1250.447s），60/60 记录、0 failures、60 traces；D1 冷启动 58.074s、总墙钟 2550.064s（batch1 1235.824s、batch2 1254.847s），60/60 记录、0 failures、60 traces。两臂每批均保存 `records.json`/traces/`run.log`/`progress.md`/`stage_stats.json/md`/perf/GPU samples/server metrics；进度见 `stage3_60/{D0,D1}/progress.md` 与 `progress_scheduler.log`。

### 4.2 质量与行为对照

| 指标 | D0 main | D1 fix | 变化 |
|---|---:|---:|---:|
| 总体判对 | 48/60 (.8000) | 49/60 (.8167) | +1 |
| 总体弃权 | 7 | 6 | -1 |
| Real FP | 2/24 | 2/24 | 0 |
| Fake 检出 | 30/36 | 31/36 | +1 |
| 局部判对 | 37/60 (.6167) | 37/60 (.6167) | 0 |
| 编辑检出 | 10/18 | 10/18 | 0 |
| 编辑弃权 | 5 | 5 | 0 |
| 未编辑 FP | 3/42 | 3/42 | 0 |
| 未编辑弃权 | 12/42 | 12/42 | 0 |
| 局部弃权合计 | 17 | 17 | 0 |
| 局部 F1 | .6452 | .6452 | 0 |
| both-correct | 33/60 | 33/60 | 0 |
| bbox / mask IoU（edited） | .3906/.3376 | .3906/.3376 | 0 |
| hit（bbox IoU≥.1） | 9 | 9 | 0 |
| 首调 PROBE/TruFor/PIM | 56/4/0 | 56/4/0 | 0 |
| 单/双/三工具 | 4/49/7 | 4/49/7 | 0 |
| 专家调用总数（均值） | 123 (2.05) | 123 (2.05) | 0 |
| 模型轮次均值（P50/P95） | 4.783 (5/6) | 4.783 (5/6) | 0 |
| 格式重试/截断 | 8/8 | 8/8 | 0 |
| verdict_validation 状态 | pass 59, failed 1 | pass 59, pass_after_correction 1 | 修复1 |
| 校验失败样本 | 1 | 0 | -1 |
| 标签冲突纠正检查 | 0 | 0（pending extra 1） | +1 pending |
| 额外 final-only 使用/成功 | 0/0 | 1/1（resolved） | +1 |
| 局部降级 / audit | 0 / 无 | 0 / 无 | 0 |
| synthesis 完成 | 59/60 (98.33%) | 60/60 (100%) | +1 |

组内配对：总体 both_correct 48、only_D0 0、only_D1 1、both_incorrect 11（McNemar exact p=1.0）；局部 both_correct 37、only_D0 0、only_D1 0、both_incorrect 23（p=1.0）；both both_correct 33、both_incorrect 27（p=1.0）。除下表 Glide 样本外，59/60 样本的 `model_calls.raw_output` 与 `synthesis_output_text` 完全一致。

### 4.3 唯一变化案例：`genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95`（真值 Fake/Not tampered）

| 项 | D0 main | D1 fix |
|---|---|---|
| 调用顺序 | probe→trufor→pim（3 专家） | 同左 |
| turn1–5 | 正常；turn2 Uncertain/Uncertain 触发 closing_gap/coverage_review 后调用 trufor；turn4 Uncertain/Not tampered 触发 closing_gap 后调用 pim | 同左（原始输出一致） |
| turn6 正式 verdict | `Uncertain/Tampered`（引用 PIM c1 bbox [203,59,820,1000] mean 0.8376；mixed 局部 Tampered 与总体 Uncertain） | 同左 `Uncertain/Tampered`；合并同轮 local_closing/certainty 反馈（`merged_review_types=['local_closing']`） |
| 冲突处理 | 普通轮次已到 6：旧 main 记录 `failed reason=budget_exhausted`，7 轮后最终 `Uncertain/Tampered` | 记录 `pending_extra_final_only`；调用唯一一次 extra final-only turn7（`protocol_mode=final`，无工具，耗时 27.979s），收到四点优先反馈 |
| turn7/修正结果 | 无额外轮 | 模型输出 `Fake/Tampered`：依据 PIM 高响应区域与局部 Tampered 成立，总体按规则改 Fake；`extra_final_only={used:true,turn_count:1,trigger_reason:'normal_turn_budget_exhausted_label_conflict',status:'resolved'}`；`turn_accounting={normal_model_turns:6,forced_conclusion_turns:0,extra_final_validation_turns:1,total_model_turns:7,normal_turn_budget:6,expert_call_count:3}` |
| 校验/合成 | `verdict_validation.status=failed`、`verdict_validation_failed=true`、synthesis `skipped_invalid_verdict`（reason `verdict_validation_failed`） | `status=pass_after_correction`、failed=false、synthesis `completed`；`corrected_calls_requested=[]`、`corrected_calls_executed=false`、`local_downgrade=false`、无 `local_downgrade_audit` |
| 结果 | 总体 Uncertain（弃权/错误），局部 Tampered（真值 Not tampered，错） | 总体 Fake（正确），局部 Tampered（仍错） |

说明：本例修复的是“局部 Tampered 与总体 Uncertain 的逻辑不一致/结案预算失败”；模型在四点反馈后保留局部 Tampered 并修正总体为 Fake。该样本真值总体为 Fake/局部 Not tampered，因此修复使总体判对、局部仍误报；它不是局部事实重判（未发生局部降级）。这也提示：一致性门禁保证逻辑合法，不保证局部证据判断本身正确；局部证据校准仍属于后续 SFT/策略工作。

### 4.4 性能/资源与额外修正时间成本

| 指标 | D0 | D1 | 说明 |
|---|---:|---:|---|
| 总墙钟 (s) | 2539.667 | 2550.064 | 含冷启动与两批；差值 +10.397s |
| 冷启动 (s) | 50.073 | 58.074 | fresh server 各一次 |
| batch1 / batch2 wall (s) | 1237.594 / 1250.447 | 1235.824 / 1254.847 | 30 张/批，顺序相同 |
| 吞吐 (sessions/s; /min) | .02363; 1.418 | .02353; 1.412 | 60 / 总墙钟 |
| 会话延迟 mean/P50/P95 (s) | 154.274/146.966/276.809 | 154.139/146.334/276.959 | `total_elapsed_s` |
| 模型调用延迟 P50/P95 (s) | 21.6283/56.3520 | 21.6428/56.2564 | 见 summary.json；几乎一致 |
| 模型调用 TTFT P50/P95 (s) | .4526/2.2139 | .4451/2.2256 | 见 summary.json |
| 峰值显存 (GB) | 38.394 | 38.394 | gpu_summary mem_used_mb_max |
| final-protocol 调用数 / 总耗时(s) | 10 / 386.578 | 10 / 373.279 | 含所有正式/重写/最终裁决轮 |
| **额外 final-only 轮次 / 时间成本** | 0 / 0s | 1 / **27.979s** | Glide turn7；约 D1 墙钟 1.10% |
| GPU 利用率 mean/P95 | 97.48/100% | 97.08/100% | GpuSampler 0.25s |

> 注：性能精确值以 `stage3_60/analysis/summary.json` 为准。GPU 峰值显存来自 `gpu_summary.json` 的整组采样最大值（39,315.1 MiB）。

## 5. 逐图对照与产物

- 原 3 图：`stage1_three_samples/{A0,A1}/`（records/traces/logs/perf/gpu），`stage1_three_samples/analysis/{comparison.json,turn_timeline.json,report.md}`，`replay_main_A0.json`、`replay_fixed_A1.json`（离线回放）。
- 原 16 图：`stage2_16/{A0,A1}/`（records/traces/logs/perf/gpu），`stage2_16/analysis/{summary.json,per_image.csv,per_image.json,changed_cases.json,report.md,cases.md}`。
- 原 60 图：`stage3_60/{D0,D1}/{batch1,batch2}/{records.json,records.jsonl,failures.json,run.log,traces,perf_calls.jsonl,...}`，`stage3_60/{D0,D1}/{group_meta.json,gpu_summary.json,gpu_samples.jsonl,stage_stats.json,stage_stats.md,progress.json,progress.md,server_metrics_*.txt,vllm_server*.json/log}`，`stage3_60/analysis/{summary.json,per_image.csv,per_image.json,changed_cases.json,report.md,cases.md}`。
- 工程：`engineering/offline_replay.json`；脚本 `scripts/audit_final_validation_14169.py`、`scripts/analyze_final_validation_14169.py`、`scripts/run_stage3_14169.py`、`scripts/replay_historical_validation_14169.py`。

## 6. 验收问题回答

1. **§14.154 的修复是否成功独立迁移？** 是。基于 main 现有 `verdict_validation` 实现增量迁移 `state_machine/controller.py`，未引入历史分支的三阶段（`investigation`/`finish_investigation`）或 `InvestigationTracker` 依赖；专用回归 11 项与相关 73 项、全量 `pytest` 2017 passed（6 skipped）通过；已有 660 条记录离线回放 0 误触发修正。
2. **是否解决了原有标签冲突和预算耗尽问题？** 是（在观察到/回放的冲突路径上）。第三阶段真实 Glide 样本：D0 冲突在普通轮次边界以 `budget_exhausted` 校验失败、synthesis 跳过；D1 用一次 final-only 修正成功转为合法 `Fake/Tampered`，总体验证失败 1→0、synthesis 59→60、总体正确 48→49。第一阶段历史旧输出回放：main eb016 在 6 轮预算边界失败，修复版自 turn2 优先处理冲突并合法结案。注意本轮仅 1 个真实冲突（D60），不能外推所有潜在冲突；但机制、单测与历史回放一致。
3. **是否出现局部标签降级绕过检查？** 否。全部真实运行（A0/A1 阶段1 6 会话、阶段2 32 会话、D0/D1 120 会话）`local_downgrade=0`、无 `local_downgrade_audit`；D1 Glide 保留 `local_manipulation=Tampered`，只将总体修正为 Fake。专项单测覆盖：仅为满足一致而把局部 Tampered 改 Uncertain 会被记录为 `downgrade_merely_to_clear_conflict`；有局部候选/可靠性/证据说明的重判记录为 `reasonable_rejudgment`。
4. **正常合法样本是否受到影响？** 否。阶段1真实 3/3 输出/调用/轮次一致；阶段2 16/16 全部 raw model output 与 synthesis 文本一致、质量/行为指标完全一致、0 变化；阶段3 59/60 raw/synthesis 一致，唯一变化是有真实标签冲突的 Glide；660 条已有 main 记录离线回放 0 触发校验/额外轮；阶段2/3 的格式重试、截断、专家调用和平均轮次均无增加。
5. **额外 final-only 轮次实际触发多少次，挽回多少次失败？** 真实运行中共触发 **1 次**（D1 阶段3 Glide），成功解决 **1 次**（`resolved=1`，`failed=0`，挽回 D0 的 1 次校验失败/预算耗尽，总体正确 +1、synthesis +1）；阶段1/阶段2 真实运行触发 0；A0/D0 触发 0；历史输出离线回放因触发证据检查重写，额外轮未实际触发（其路径由单元测试覆盖）。该额外轮耗时 27.979s。
6. **串行和并发下是否都能正常工作？** 是。串行 A：阶段1 3+3、阶段2 16+16 共 38 次真实会话全部完成，0 failures，配置一致、正常样本输出逐字节一致（16/16）；并发 D：vLLM 0.35 c4 Prefix Cache 开 BI 开，D0/D1 各 60 次（两批 30+30 共 120 次）全部完成、0 failures；D1 触发额外最终修正时只接受正式 verdict、无专家调用/非法工具，校验通过；性能/显存/时延与 D0 基本一致（额外轮仅 27.979s）。
7. **是否建议合并进正式 main？** **建议合并**（等待你复核后执行，不自行合并）。理由：修复针对真实存在的标签冲突与预算边界失败（D60 验证 1 例成功挽回），正常合法路径零改变/零回归（16/16 逐字节一致、D 59/60 逐字节一致），无局部无依据降级；测试完整通过与离线回放无副作用；改动隔离在 main 现有 controller 最终校验/轮次路径，保留 AD-1/格式修复/引用检查/synthesis/A-C-D 配置；额外成本仅在真实冲突时发生（本实验 27.979s/1 会话，组墙钟约 +1.1%）。合并前建议复核：`git diff origin/main..HEAD` 仅包含本 §14.169 代码/测试/实验文档，确认用户批准后合入；不携带历史分支实验代码。

## 7. 遗留与边界
- 本轮真实机会中冲突仅出现 1 次（D1/D0 Glide）且阶段1/阶段2 真实 0 冲突；更多冲突路径由新增单测与历史旧输出离线回放验证。历史回放为 scripted/mock 非真实模型推理，且其 synthesis 不用于评价。
- D1 Glide 修复后总体正确但局部仍 Tampered（真值 Not tampered），说明逻辑一致性修复不等价于局部证据校准；局部证据融合/水印/自然结构判断仍按 `DEEP_STRATEGY_REVIEW.md` 留给后续策略/SFT。
- 未迁移独立调查状态、阶段分离、空间证据扩展、首调策略、局部证据融合；未调专家阈值/提示词/权重/解码；未开展 SFT、新200图；未合并 main。所有实验产物见本报告 §5，分支提交记录见 `claude_operation_log.md`。
