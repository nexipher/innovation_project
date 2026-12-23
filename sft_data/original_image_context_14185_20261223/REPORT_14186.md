# §14.186 完整60图深判对照、局部证据采纳/主动调查分析及审核工作台

日期：2026-12-23（CST）  
分支：`codex/fix-original-image-context`（不合并 main；运行时代码/提示词/推理配置保持 §14.185 不变）  
版本：A0 = 正式 main `7a353523`（detached worktree `/root/autodl-tmp/innovation_project_a0_14185`）；A1 = 原图上下文修复版运行时提交 `546b18d2`（exact detached worktree `/root/autodl-tmp/innovation_project_a1_14186`；分支 HEAD 仅文档/分析提交）  
实验目录：`sft_data/original_image_context_14185_20261223/`  
§14.185 已有报告：`REPORT_14185.md`；本轮报告：`REPORT_14186.md`

## 0. 摘要

1. **上下文修复在完整60图确认成功**：A1 281/281 次模型调用全部保留初始任务（63字符）与原图（恰好1次），221/221 follow-up 全部保留；0 重复原图、0 加载失败、0 附件/evidence_id 错位、0 跨会话/渲染/记录一致性违规；A1 trace `conversations` 首条为完整初始消息，trace `metadata.model_calls == record.model_calls` 60/60；60/60 首轮 prompt（44,755字符）与首轮输出逐字相同、首轮 input/visual tokens 全等，所有行为差异均首次出现在 call 2。A0 仍复现旧行为：60/293 次首轮任务+原图（20.48%），233/233 follow-up 丢失任务与原图。
2. **16图局部检出下降未在剩余44张持续，完整60图总体/局部判对数均略升**：full60 A0 → A1：overall correct 49/60→**50/60（81.67%→83.33%，+1）**，local correct 37/60→**38/60（61.67%→63.33%，+1）**，both correct 33→**36（+3）**；local FP 3→2、local uncertain 18→18、local TP 10→9、FN 8→9、recall .5556→.5000、F1 .6452→.6207、IoU bbox .3906→.3765/mask .3376→.3271。16 图观察到的 local 正确 7→6、TP 4→2 的下降方向在 remaining44 反向：remaining44 A0→A1 overall 36/44→37/44、local 30/44→32/44（TP 6→7、FP 1→0、F1 .7059→.8235）。因此16图的局部退化是样本波动/采纳策略变化，不是系统性退化；A1 在 AutoSplice 上 local 仍较低（.5833→.3333），但 Columbia 显著改善（.75→.9167，overall 10/12→12/12）、EditBench overall .75→.8333/local .5→.5833、GenImage/MNW overall 基本持平。
3. **局部标签与定位更同步**：A0 有 1 例“局部标签正确但定位错误”（`autosplice__55762__edited`，bbox IoU .0409/mask IoU .0423）及 1 例采纳 off-GT 候选；A1 两项均降为 **0**；label_correct_loc_correct 9→9，loc_hit 9→9，专家已定位但模型未采纳 6→6，专家未定位 GT 3→3。A1 在 remaining44 将 Columbia sub15 edited 从未采纳 onGT 候选修正为 Fake/Tampered 且 IoU .358/.362；但 55762（GT mask 占全图95.8%）改为 Uncertain，026 edited 失去 onGT 定位（IoU .570/.5095→0）。
4. **强候选/中低可靠候选采纳总体稳定，局部退化来自具体采纳与视觉判断**：按严格候选级口径（最终 local=Tampered 且直接在 suspicious_regions 引用候选 ID 或 bbox IoU≥0.5；修正旧审计同 evidence_id 回退导致的过计：全部候选 adopted A0 27→14、A1 26→11；strong A0 10→7、A1 9→7），strong candidates 候选级 A0 17/A1 18、样本级16/16；adopted-as-Tampered 均 **7/17 vs 7/18（样本7/16 both）**；on-GT strong 7/7，采纳 6/7=**85.71% both**（唯一失败 41587 edited c1 强 onGT 被“自然车头/压缩纹理”解释否决，A1 仍错且从 Uncertain 变 Not tampered）；非编辑区 strong misadoption A0 1/10(10%)、A1 1/11(9.09%)（均为 836 c1 真图误报）。Mid-low（TruFor response≥0.75 且 reliability<0.60）候选25个/17样本 both；adopted 2/25 both；onGT 5个仅采纳1个（016 edited c1），67476/024 edited 等仍过度弃权；A0 在 55762 offGT 采纳中低候选，A1 在 0824 非编辑真图采纳中低候选（新增FP）。A1 在 024/026 original 等正确利用原图排除水印/自然结构（whole_image_generated 类别 local correct 10/18→14/18），但 real_unedited local correct 17/24→15/24，属收益与保守弃权/新误报并存。
5. **主动调查显著且稳定增加，LAST CHECK 依赖下降**：full60 A0→A1：首次裁决前已局部测量样本 **5→19**，仅 PROBE 后首裁 **55→41**，首次裁决前主动补测 **1→15 次/样本**（全部为 TruFor；无主动 PIM），自主调用总计 **3→17**（pre 15+post2 vs pre1+post2），LAST CHECK 反馈事件 **96→85**、涉及样本 **57→52**、checks **121→111**、退回后补测 calls **60→47**、样本 **55→44**、trufor retest 55→41（PIM retest 5→6）；first_tool 分布不变（probe56/trufor4）；format retries 8→2、truncated 8→2；重复/无效/预算耗尽/强制结案/协议违规/verdict validation failed 均0，synthesis60/60。16图的观察在 remaining44 同向继续：local before first verdict 3→13、only-probe 41→31、autonomous 1→12、LAST CHECK retest samples 41→33、format retries 4→1。主动调查15个样本对 A0→A1 的检测净变化 overall 0/local +1（columbia sub15 +1/+1、gecko original local+1；44747 authentic local−1、62b0de4a overall−1），收益有限但方向总体中立偏好。
6. **PIM 复核未带来净检测收益**：PIM调用样本全面重排（A0 7个与A1 8个完全不重叠，共15个 changed sample）。A1 PIM 均为 LAST CHECK retest 6 或 post-verdict autonomous 2，无主动先验 PIM；同区内 PIM 确认仅 026 edited c2 水印与 44747 edited A0；PIM high-response候选 A0 3、采纳2（44747 onGT正确；Glide offGT/非编辑导致 local FP），A1 3、采纳0（eb70b946/columbia18 真图新强候选未充分排除致 Uncertain；026 edited c2水印overlap未采纳）。按同会话 first→final：A0 PIM 仅 44747 edited 改善 local +1、columbia13 authentic 损害 local −1、Glide overall+1/local−1（净正确数0）；A1 PIM 未改变任何样本的整体/局部正确数（836 首次 Uncertain→最终 Tampered 仍为 local FP，PIM 同区响应近零却未阻止 TruFor 强候选采纳）。因此 PIM 复核总体无净正确收益，主要增加回合/成本；未见 PIM 非确认错误否定有效 onGT 证据的明确案例（51724 authentic PIM 非确认方向正确帮助避免 FP），但存在水印/offGT 区域 overlap 干扰 onGT 候选（026 edited）及 PIM 新强候选扰动真图判断（eb70b946/columbia18）。
7. **成本：持续携带原图有直接视觉开销，但系统总吞吐反而提升**：full60 visual tokens 569,632→850,800（**+281,168/+49.36%**）；调查 input tokens 4,629,284→4,790,606（**+161,322/+3.48%**）；generated 119,921→108,116（**−11,805/−9.84%**）；synthesis input 530,579→531,515（+0.18%）、generated 13,281→13,219（−0.47%）。逐样本直接原图预计新增视觉 token = 首轮原图 tokens×(A1 attempts−1)=**224,510**（实际 visual delta 281,168，残差 +56,658 来自调用路径/证据图/重试差异；原图首轮 image tokens 64–4,096，均值948.78/中位432）。总 elapsed −3.63%（9,209.241→8,875.173s；均值153.49→147.92、中位147.26→130.46、P90 221.10→206.98），wall −6.99%（2,582.708→2,402.214s），吞吐 **83.63→89.92 records/h（+7.52%）**；TTFT 均值 .9566→1.0368s（+8.38%，额外原图视觉前缀）、call elapsed 均值 −0.31%、generate 均值 −0.54%；Prefix Cache investigation 81.81%→82.97%（all 74.74%→75.99%）；GPU mem max 49,092.1MB 不变，mean 37,661.5→37,648.7MB（−12.8MB），util mean 97.17→96.95%。在 order+turns 完全相同的17个样本：input +4.12%、visual +43.11%、generated −9.59%、elapsed 均值146.20→139.26s（−4.74%）；更严格 order+turns+attempts 都相同的13个样本：input +7.32%、visual +42.55%、generated +7.58%、elapsed 均值122.97→134.47s（+9.35%，约+11.5s/图），说明原图直接前缀开销真实存在，但被更少轮次/重试/生成token的系统路径变化抵消，综合成本下降。
8. **结论/合并建议**：完整60图确认 §14.185 上下文工程修复正确、稳定、无系统性质量退化且吞吐提升；**建议用户复核后合并 §14.185 工程修复到 main**（本轮按要求未合并）。局部 TP/F1/IoU 小幅下降（TP−1，F1 .645→.621，IoU −.01左右）与 AutoSplice 局部检测退步、0824 新 FP、41587 强证据被自然解释否决、63067 stale “未测”陈述等属于模型证据采纳/视觉误判与控制器/提示/状态问题，应留给后续统一 investigation state/客观验证、PIM路由/候选融合、提示词整理（P-08/P-10）与 SFT；不放 controller 硬规则标签，不将上下文修复当检测提升。

## 1. 运行执行与配置

- **执行顺序**：沿用 `A0_16`、`A1_16`；剩余44用 `manifests/samples_remaining44_abs.json` 原顺序切分为 `manifests/samples_remaining44_batch1.json`（22条，sha256 `e0f49b237f30c99826ddcfcc54a492f8e8cac11baa22c37f6bda707aaf56d85e`）和 `batch2`（22条，sha256 `0aaf870ade8cb81eddd250fc3981911f9ec6525880a77cd0bfdff1cbe5eac714`），两批并集/顺序与原44一致（`manifests/remaining44_batch_meta.json`）。按 **A0 batch1→A0 batch2→A1 batch1→A1 batch2** 顺序执行，每批独立启动 vLLM server/独立输出目录；每批完成后编排脚本 `scripts/run_remaining44_14186.py` 合并 records/perf/failures、更新 `progress_14186.json/.md` 阶段统计并自动启动下一批；批次脚本/日志见 `remaining44_run_14186.log`、`progress_14186.*`、`A0_remaining44/batch*/`、`A1_remaining44/batch*/`。
- **运行配置逐项一致**（6份 run_meta：A0_16、A0 b1/b2、A1_16、A1 b1/b2；`server_cmd` 除随机端口外完全一致）：Qwen3-VL-8B-Instruct revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`；vLLM **0.35.0**；bfloat16；`--runtime vllm_http --mode deep --concurrency 4`；`--enable-prefix-caching`（on）、`--batch-invariant`（`VLLM_BATCH_INVARIANT=1`）、`--attention-backend FLASH_ATTN`、`--seed 0`、`--generation-config vllm`；`max_model_len=65536`、`gpu_memory_utilization=0.78`、`max_num_seqs=4`、`max_num_batched_tokens=8192`、`limit_images=16`、`mm_processor_cache_gb=4.0`；相同 baseline expert cache、相同 PROBE cache、相同 JPEG-q95 清单与 sample paths、同生成预算/控制器配置/独立 synthesis；`log_submit_events=true`。A0 运行 worktree commit `7a353523173334f8d6a9fc28de59469dc3add750`；A1 运行 worktree exact commit `546b18d277c2bb7391e017c87f36a525c30d55ba`（`env_before.git_commit` 逐批为 7a353523 / 546b18d2）。两臂独立模型会话/独立目录，未复用历史 MLLM 输出。
- **完成度/运行健康**：4个新批次均 **22/22、failures=0**；full60 A0/A1 均 60/60，0 runtime error、0 OOM（各批 vLLM 日志仅启动期 CUDA/expandable_segments 警告，与 §14.185 相同）；0 protocol_violations、0 verdict_validation_failed、0 budget/forced/duplicate/invalid action；evidence_check pass/pass_after_correction 59/1（A0）vs58/2（A1）、无 failed；synthesis completed 60/60。
- **批次墙钟/吞吐**：A0_16 716.659s (80.37/h)；A0 rem44 batch1 976.610s (81.10/h)、batch2 889.439s (89.04/h)，rem44 合计1866.049s (84.89/h)，full60 2582.708s (83.63/h)。A1_16 707.899s (81.37/h)；A1 rem44 batch1 943.744s (83.92/h)、batch2 750.571s (105.52/h)，rem44 合计1694.315s (93.49/h)，full60 2402.214s (89.92/h)。各批起止：A0 b1 21:16:33–21:33:38、b2 21:33:44–21:49:22；A1 b1 21:49:28–22:05:59、b2 22:06:05–22:19:23（CST）。
- **范围确认**：本轮未修改 §14.185 运行时代码/提示词/配置/专家/策略/阈值；仅新增离线运行编排、分析、工作台脚本与报告/文档；未合 main、未做 SFT/新数据集。

## 2. 完整60图原图/上下文完整性

- **A1 完整60图 input 审计**：281/281 次 model_call attempt（279 model turns + 2 次 client 内部格式重试）均 `request_mode=deep`、`initial_task_present=true`、`initial_task_matches_mode=true`、`original_loaded=true`、`original_count=1`、`original_occurrences=1`；221/221 follow-up 保留任务与原图；`load_failures=0`、重复原图0、任务/原图丢失样本0；原图加载281次（首轮60+后续221）vs A0 60次（仅首轮）。A1专家附件601（A0 594），均值2.14/attempt（A0 2.03）；专家附件角色/evidence_id/visible_path 全部归属本会话 evidence_chain（`validation_integrity_A1_60.json` 60 records/281 calls/60 traces/0 violations；`validation_prompt_render_A1_60.json` 281 calls/601 attachments/0 bad/0 violations）。
- **A0 对照**：293 attempts（285 model turns），只有60首轮含任务与原图（20.48%）；233 follow-up 全部0任务/0原图；60/60 在 call2 首次丢失任务与原图；旧 trace conversations[0] 仍为27字符短句与实际首轮63字符长任务不一致。
- **首轮控制与一致性**：60/60 `first_prompt_identical=true`（44,755字符相同，首轮 input_tokens 全等、image_tokens 全等）、60/60 `first_output_identical=true`；60/60 首次输入差异/首次输出差异均在 call2；A1 trace 首条 user 为完整长任务、trace `metadata.model_calls == record.model_calls` 60/60、`context_audit_summary` 5项 all_* true；A1 2次格式重试 attempt 也保留任务+唯一原图并有 temporary_feedback/prompt_text 可还原；无 assistant 图片/无真实路径/无跨会话附件。
- **分阶段完整性**（16 / remaining44 / full60）：A1 calls 72/209/281、attachments 153/448/601、records 16/44/60，均 0 violations；A0 attempts77/216/293、任务+原图首轮16/44/60、follow-up异常55/178/233均0。

## 3. 完整60图性能对照

### 3.1 分阶段总体/局部指标（16 / remaining44 / 60；abstain计入分母）

### T1 Phase overall/local
| phase | arm | n | O correct/wrong/abstain | O acc | Real correct/FP/abstain | Fake det/miss/abstain | L correct/acc | TP/FP/FN/Unc | edAb/unAb | P/R/F1 | IoU b/m | loc_hit | both_correct | locOK/locWR |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 16 | A0 | 16 | 13/1/2 | 0.8125 | 2/1/1 | 11/0/1 | 7/0.4375 | 4/2/4/7 | 4/3 | 0.6667/0.5/0.5714 | 0.301/0.2411 | 3 | 7 | 3/1 |
| 16 | A1 | 16 | 13/1/2 | 0.8125 | 2/1/1 | 11/0/1 | 6/0.375 | 2/2/6/8 | 6/2 | 0.5/0.25/0.3333 | 0.2246/0.1721 | 2 | 6 | 2/0 |
| remaining44 | A0 | 44 | 36/4/4 | 0.8182 | 16/1/3 | 20/3/1 | 30/0.6818 | 6/1/4/11 | 2/9 | 0.8571/0.6/0.7059 | 0.4622/0.4149 | 6 | 26 | 6/0 |
| remaining44 | A1 | 44 | 37/4/3 | 0.8409 | 16/2/2 | 21/2/1 | 32/0.7273 | 7/0/3/10 | 1/9 | 1/0.7/0.8235 | 0.498/0.4511 | 7 | 30 | 7/0 |
| 60 | A0 | 60 | 49/5/6 | 0.8167 | 18/2/4 | 31/3/2 | 37/0.6167 | 10/3/8/18 | 6/12 | 0.7692/0.5556/0.6452 | 0.3906/0.3376 | 9 | 33 | 9/1 |
| 60 | A1 | 60 | 50/5/5 | 0.8333 | 18/3/3 | 32/2/2 | 38/0.6333 | 9/2/9/18 | 7/11 | 0.8182/0.5/0.6207 | 0.3765/0.3271 | 9 | 36 | 9/0 |

- **稳定性结论**：16图的 local 正确下降（7→6）未在 remaining44 延续，remaining44 A1 overall+1/local+2/TP+1/FP−1/F1 .7059→.8235；full60 A1 overall 50/60(+1)、local 38/60(+1)、both correct 36(+3)、local FP 3→2、overall abstain 6→5；但 local TP 10→9、FN 8→9、recall .5556→.5000、F1 .6452→.6207、IoU bbox/mask 略降（TP−1主要来自16图的 026 edited），属小样本采纳差异而非上下文/运行系统退化；完整60不再触发 §14.185 的停止门禁。

### 3.2 数据集分项（full60，每数据集12图；abstain计入分母）

### T2 Dataset breakdown full60
| dataset | arm | n | O acc (ok/wrong/abstain) | Real ok/FP/abstain | Fake det/miss/abstain | L acc (correct) | TP/FP/FN/Unc | edAb/unAb | P/R/F1 | IoU b/m | loc_hit | both |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| GenImage | A0 | 12 | 1 (12/0/0) | 6/0/0 | 6/0/0 | 0.5 (6) | 0/2/0/4 | 0/4 | 0/None/None | None/None | 0 | 6 |
| MNW | A0 | 12 | 0.8333 (10/0/2) | 4/0/2 | 6/0/0 | 0.75 (9) | 0/0/0/3 | 0/3 | None/None/None | None/None | 0 | 9 |
| AutoSplice | A0 | 12 | 0.6667 (8/3/1) | 3/2/1 | 5/1/0 | 0.5833 (7) | 2/1/4/3 | 3/0 | 0.6667/0.3333/0.4444 | 0.141/0.1083 | 1 | 5 |
| Columbia | A0 | 12 | 0.8333 (10/1/1) | 5/0/1 | 5/1/0 | 0.75 (9) | 5/0/1/3 | 1/2 | 1/0.8333/0.9091 | 0.816/0.6912 | 5 | 9 |
| EditBench | A0 | 12 | 0.75 (9/1/2) | 0/0/0 | 9/1/2 | 0.5 (6) | 3/0/3/5 | 2/3 | 1/0.5/0.6667 | 0.2147/0.2134 | 3 | 4 |
| GenImage | A1 | 12 | 0.8333 (10/0/2) | 5/0/1 | 5/0/1 | 0.5833 (7) | 0/1/0/4 | 0/4 | 0/None/None | None/None | 0 | 6 |
| MNW | A1 | 12 | 0.8333 (10/2/0) | 4/2/0 | 6/0/0 | 0.75 (9) | 0/1/0/2 | 0/2 | 0/None/None | None/None | 0 | 9 |
| AutoSplice | A1 | 12 | 0.6667 (8/2/2) | 3/1/2 | 5/1/0 | 0.3333 (4) | 1/0/5/7 | 4/3 | 1/0.1667/0.2857 | 0.1342/0.1012 | 1 | 4 |
| Columbia | A1 | 12 | 1 (12/0/0) | 6/0/0 | 6/0/0 | 0.9167 (11) | 6/0/0/1 | 0/1 | 1/1/1 | 0.8757/0.7516 | 6 | 11 |
| EditBench | A1 | 12 | 0.8333 (10/1/1) | 0/0/0 | 10/1/1 | 0.5833 (7) | 2/0/4/4 | 3/1 | 1/0.3333/0.5 | 0.1197/0.1285 | 2 | 6 |

- **数据集解读**：Columbia A1 全面改善（overall 10→12/12，local 9→11/12，TP 5→6，FP0，IoU .816/.691→.876/.752，含 sub15 edited 修正）；GenImage overall 12→10/12（两个 Abstain：Real 62b0de4a 与 Fake Glide，从正确变弃权；local 6→7/12）；MNW overall 10→10（错误分布由2 abstain变2 wrong、Real FP 0→2；local9/12不变但 FP 0→1/uncertain3→2）；AutoSplice overall 8→8（wrong3→2/abstain1→2），**局部显著下降** 7→4/12（TP2→1、FN4→5、Uncertain3→7、F1 .444→.286、IoU .141/.108→.134/.101）：55762、41587、63067等 edited 未检出/弃权，需后续重点；EditBench overall 9→10/12（Fake检出9→10），local 6→7/12，但 generated_base_local_edit 6图 local TP 3→2（026 edited 丢失，局部 IoU .215/.213→.120/.129），而 whole_image_generated（含EditBench original）local 改善。

### 3.3 四类样本分项（full60；真实未编辑 / 整图生成 / 真实底图局部编辑 / 生成底图局部编辑）

### T3 Category breakdown full60
| category | arm | n | O acc (ok/wrong/abstain) | real ok/FP/abstain | fake det/miss/abstain | L acc | TP/FP/FN/Unc | edAb/unAb | P/R/F1 | IoU b/m | both |
|---|---|---|---|---|---|---|---|---|---|---|---|
| real_unedited | A0 | 24 | 0.75 (18/2/4) | 18/2/4 | 0/0/0 | 0.7083 | 0/1/0/6 | 0/6 | 0/None/None | None/None | 15 |
| whole_image_generated | A0 | 18 | 0.8889 (16/1/1) | 0/0/0 | 16/1/1 | 0.5556 | 0/2/0/6 | 0/6 | 0/None/None | None/None | 8 |
| real_base_local_edit | A0 | 12 | 0.8333 (10/2/0) | 0/0/0 | 10/2/0 | 0.5833 | 7/0/5/4 | 4/0 | 1/0.5833/0.7368 | 0.4785/0.3997 | 7 |
| generated_base_local_edit | A0 | 6 | 0.8333 (5/0/1) | 0/0/0 | 5/0/1 | 0.5 | 3/0/3/2 | 2/0 | 1/0.5/0.6667 | 0.2147/0.2134 | 3 |
| real_unedited | A1 | 24 | 0.75 (18/3/3) | 18/3/3 | 0/0/0 | 0.625 | 0/1/0/8 | 0/8 | 0/None/None | None/None | 15 |
| whole_image_generated | A1 | 18 | 0.8889 (16/1/1) | 0/0/0 | 16/1/1 | 0.7778 | 0/1/0/3 | 0/3 | 0/None/None | None/None | 12 |
| real_base_local_edit | A1 | 12 | 0.9167 (11/1/0) | 0/0/0 | 11/1/0 | 0.5833 | 7/0/5/4 | 4/0 | 1/0.5833/0.7368 | 0.5049/0.4264 | 7 |
| generated_base_local_edit | A1 | 6 | 0.8333 (5/0/1) | 0/0/0 | 5/0/1 | 0.3333 | 2/0/4/3 | 3/0 | 1/0.3333/0.5 | 0.1197/0.1285 | 2 |

- **类别解读**：`real_unedited`（24）：overall 正确18/24 both，A1 Real FP 2→3、abstain 4→3，local 正确 .708→.625（FP1 both，Uncertain 6→8）——A1 在真图上更少局部不确定但新增 MNW/PIM 等 FP/误报（081? 0824/0857等）；`whole_image_generated`（18，含 GenImage/MNW 整图生成12 + EditBench generated_base original6）：overall16/18 both，local 正确 **10→14/18（.556→.778）**、local FP2→1、Uncertain6→3——A1 正确排除水印/自然候选的收益主要在此；`real_base_local_edit`（12，AutoSplice6+Columbia6）：overall10→11/12、local TP7/TP7/FN5/Unc4 both、IoU bbox/mask .478/.400→.505/.426——Columbia sub15 补偿 AutoSplice 的局部损失；`generated_base_local_edit`（6，EditBench edited）：overall 5/6 both（gecko 两者 overall Uncertain），local TP3→2/FN3→4/Uncertain2→3，IoU .215/.213→.120/.129（026 edited 水印/PIM干扰）。
- 逐图完整对照见 `analysis/per_image_60.csv/json`、`analysis/full60_per_image.csv/json`、`analysis/full60_breakdown.json/csv`。

## 4. 局部专家证据采纳与定位归因（核心分析）

### 4.1 候选级采纳审计口径与旧审计过计修正

- **严格候选级口径**：候选视为“最终采纳为 Tampered”必须同时满足：①最终 `local_manipulation=Tampered`；②该候选**直接被最终 `suspicious_regions` 引用**（region 的 `candidate_id` 与候选匹配，或 region bbox 与候选 bbox 的 IoU≥0.5）。不使用旧 `candidate_adoption_audit` 的“evidence_id 回退匹配”（旧逻辑在同专家多个候选共享同一 evidence_id 时，把未被引用的同专家其他候选也标成 adopted；旧汇总 `adopted_as_tampered` 因此明显过计）。模型仅在文字中提及但未在最终 suspicious_regions 引用的候选由 `referenced_in_final_text`/`positive_text_support` 单列，不计入采纳计数。本轮所有候选级/样本级采纳统计均使用严格口径，并保留旧审计字段供对照。
- **过计修正量化（full60）**：全部候选 adopted：A0 旧27 →严格**14**（过计13）；A1 旧26 →严格**11**（过计15）。Strong candidates 中：A0 旧adopted10 →严格**7**（过计3）；A1 旧9 →严格**7**（过计2）。典型过计：026 edited A0 的 strong c2（右下角水印，offGT）因与 c1/c3 共享 TruFor evidence_id 被旧审计计为已采纳，实际最终 suspicious_regions 只引用 c1/c3；836 A1 c2、081 edited A0 c2、0824 A1 c2/c3 同样被旧审计误计。严格口径与最终模型实际引用/Direct regions一致；完整候选表 `analysis/candidate_adoption_full60.csv/json`。
- **GT 对齐口径（仅离线归因）**：对 edited 样本加载 GT mask（`eval200_14142_common.mask_data`），将候选 bbox(normalized 0..1000 y0,x0,y1,x1) 转像素矩形，计算 `bbox_iou_gt_bbox`、`bbox_mask_iou`、候选框落入 GT mask 比例、GT mask 被候选覆盖比例；`localizes_gt = (bbox_iou_gt_bbox≥0.1) OR (bbox_mask_iou≥0.1)`，沿用既有评测 hit 阈值语义。未编辑样本无 GT 局部编辑区（GT class=`unedited_no_edit_region`）；edited 但未达阈值 class=`edited_off_target`。注意部分 AutoSplice/EditBench obvious mask 面积很大（51724 95.2%、55762 95.8%、gecko 86.6%、024 edited 80.0%）：此时小候选框 `bbox_mask_iou` 天然低（55762 c1 .0423）但候选100%落在 mask 内；定位指标需结合 mask_fraction 解读，不能把大面积 mask 上的低 IoU 简单等同“完全无关区域”。

### 4.2 Strong candidates（候选级与样本级）

### T6 Cand adoption full60
| arm | strong cand/samples | strong adopted cand/sample | onGT strong | onGT adopted | rate | non-edit strong | non-edit adopted | misadopt rate | midlow cand/samples | midlow adopted | onGT/adopt | off/unedit/adopt |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A0 | 17/16 | 7/7 | 7 | 6 | 0.8571 | 10 | 1 | 0.1 | 25/17 | 2 | 5/1 | 20/1 |
| A1 | 18/16 | 7/7 | 7 | 6 | 0.8571 | 11 | 1 | 0.0909 | 25/17 | 2 | 5/1 | 20/1 |

- **分阶段**：16图 strong候选/样本 A0 7/6→A1 7/6，严格adopt 3/3 both，onGT 2/2(100%)，非编辑区5/1(20%)；remaining44 A0 10/10→A1 11/10，adopt 4/4 both，onGT 5/4(80%)双方，非编辑区 A0 5/0(0%)、A1 6/0(0%)；full60 合并后 onGT A0 7/6(85.71%)、A1 7/6(85.71%)。
- **候选/样本级区分**：A0 strong 17候选/16样本、adopted 7候选/7样本；A1 strong 18候选/16样本、adopted 7候选/7样本（A1 多1个 offGT/非编辑区 PIM strong c4 eb70b946 .947，未被采纳）。样本级“所有strong均被拒绝”9/16 both，说明“出现strong”不等于采纳、更不等于最终Tampered；候选级严格adopted仅反映模型直接引用。
- **与真实编辑区域重合时的采纳率**：onGT strong7个在 edited 样本：44747 edited c1（PIM+TruFor .903/.814）、columbia sub19/sub18/sub13/sub11/sub04 edited c1（.945–.994 高响应高可靠）、41587 edited c1（.877/.777）。A0/A1均采纳前6个（6/7=85.71%），Columbia定位 IoU bbox .982–.992、44747 .805–.817；**唯一未采纳 41587 edited c1（onGT strong）**：A0 final Real/Uncertain（未采纳、未明说自然解释），A1 final Real/Not tampered，明确以“原图内容为自然车头、无可见编辑痕迹，异常响应可能由压缩/自然纹理引起”否决该强候选；truth Fake/Tampered。**高响应高可靠性证据被自然视觉解释否决的现象在 full60 仍存在（1/7 onGT strong，14.3%），未因恢复原图减少，A1甚至将该错误从 Uncertain 固化为 Not tampered**。
- **强候选落到非编辑区域的误采纳率**：非编辑区 strong A0 10（非编辑样本8 + edited offGT2）、A1 11（9+2）；adopted均1（A0 10%、A1 9.09%）：均来自 **SD15 836 unedited 的 TruFor c1 .776/.650**（真图 Fake/Not，双专家模型/强候选判为Tampered，local FP）；836 c2 strong .757/.799 及 081/026/024/016 original 的水印强候选、026 edited c2水印 strong等均未直接采纳。edited offGT strong2（026 edited c2水印、081 edited c2水印）adopted率0% both；但 A1 对 026 edited c2 增加 PIM 同区 overlap .806 后未采纳，最终 local Uncertain 造成 onGT c1 .744/.414 未采纳（见4.5）。strong_not_adopted 中 A0 specific exclusion 5 / exclusion basis6，A1 specific2/basis3（其余为未讨论/仅引用/其他引用）；差异主要来自 A1 在 081 original 等将水印解释为生成工具标识并更明确结案，以及 41587 的明确自然纹理解释。
- **完整 strong 候选清单**（含严格/旧审计采用与 GT overlap；CSV 见 `candidate_adoption_full60.csv`）：

| arm | sample_id | cand | src | TF resp/rel | PIM resp | strong | GT class | bbox/mask IoU | adopted strict (old audit) |
|---|---|---|---|---|---|---|---|---|---|
| A0 | genimage__SD15__836_sdv5_00039__q95 | c1 | trufor | 0.776/0.650 | — | True | unedited_no_edit_region | — | True (True) |
| A0 | genimage__SD15__836_sdv5_00039__q95 | c2 | trufor | 0.757/0.799 | — | True | unedited_no_edit_region | — | False (True) |
| A0 | genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95 | c1 | trufor | 0.773/0.858 | — | True | unedited_no_edit_region | — | False (False) |
| A0 | genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95 | c1 | trufor | 0.780/0.857 | — | True | unedited_no_edit_region | — | False (False) |
| A0 | autosplice__44747__edited | c1 | pim,trufor | 0.903/0.814 | 0.918 | True | on_gt_edit_region | 0.817/0.606 | True (True) |
| A0 | columbia__canonxt_kodakdcs330_sub_19__edited | c1 | trufor | 0.988/0.981 | — | True | on_gt_edit_region | 0.992/0.769 | True (True) |
| A0 | columbia__canong3_kodakdcs330_sub_18__edited | c1 | trufor | 0.986/0.954 | — | True | on_gt_edit_region | 0.983/0.915 | True (True) |
| A0 | columbia__canong3_kodakdcs330_sub_13__edited | c1 | trufor | 0.946/0.924 | — | True | on_gt_edit_region | 0.984/0.878 | True (True) |
| A0 | eb_gen_026_bird__original | c2 | trufor | 0.889/0.656 | — | True | unedited_no_edit_region | — | False (False) |
| A0 | eb_gen_026_bird__edited | c2 | trufor | 0.815/0.635 | — | True | edited_off_target | 0.000/0.000 | False (True) |
| A0 | eb_gen_024_cat__original | c2 | trufor | 0.762/0.922 | — | True | unedited_no_edit_region | — | False (False) |
| A0 | autosplice__41587__edited | c1 | trufor | 0.877/0.777 | — | True | on_gt_edit_region | 0.660/0.616 | False (False) |
| A0 | columbia__canonxt_kodakdcs330_sub_11__edited | c1 | trufor | 0.993/0.988 | — | True | on_gt_edit_region | 0.957/0.708 | True (True) |
| A0 | columbia__canong3_kodakdcs330_sub_04__edited | c1 | trufor | 0.989/0.923 | — | True | on_gt_edit_region | 0.981/0.877 | True (True) |
| A0 | eb_gen_081_ostrich__original | c1 | trufor | 0.873/0.805 | — | True | unedited_no_edit_region | — | False (False) |
| A0 | eb_gen_081_ostrich__edited | c2 | trufor | 0.871/0.768 | — | True | edited_off_target | 0.000/0.000 | False (True) |
| A0 | eb_gen_016_letter_style_real__original | c1 | trufor | 0.896/0.655 | — | True | unedited_no_edit_region | — | False (False) |
| A1 | genimage__SD15__836_sdv5_00039__q95 | c1 | trufor | 0.776/0.650 | — | True | unedited_no_edit_region | — | True (True) |
| A1 | genimage__SD15__836_sdv5_00039__q95 | c2 | trufor | 0.757/0.799 | — | True | unedited_no_edit_region | — | False (True) |
| A1 | genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95 | c1 | trufor | 0.773/0.858 | — | True | unedited_no_edit_region | — | False (False) |
| A1 | genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95 | c4 | pim | —/— | 0.948 | True | unedited_no_edit_region | — | False (False) |
| A1 | genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95 | c1 | trufor | 0.780/0.857 | — | True | unedited_no_edit_region | — | False (False) |
| A1 | autosplice__44747__edited | c1 | trufor | 0.903/0.814 | — | True | on_gt_edit_region | 0.805/0.607 | True (True) |
| A1 | columbia__canonxt_kodakdcs330_sub_19__edited | c1 | trufor | 0.988/0.981 | — | True | on_gt_edit_region | 0.992/0.769 | True (True) |
| A1 | columbia__canong3_kodakdcs330_sub_18__edited | c1 | trufor | 0.986/0.954 | — | True | on_gt_edit_region | 0.983/0.915 | True (True) |
| A1 | columbia__canong3_kodakdcs330_sub_13__edited | c1 | trufor | 0.946/0.924 | — | True | on_gt_edit_region | 0.984/0.878 | True (True) |
| A1 | eb_gen_026_bird__original | c2 | trufor | 0.889/0.656 | — | True | unedited_no_edit_region | — | False (False) |
| A1 | eb_gen_026_bird__edited | c2 | pim,trufor | 0.815/0.635 | 0.806 | True | edited_off_target | 0.000/0.000 | False (False) |
| A1 | eb_gen_024_cat__original | c2 | trufor | 0.762/0.922 | — | True | unedited_no_edit_region | — | False (False) |
| A1 | autosplice__41587__edited | c1 | trufor | 0.877/0.777 | — | True | on_gt_edit_region | 0.660/0.616 | False (False) |
| A1 | columbia__canonxt_kodakdcs330_sub_11__edited | c1 | trufor | 0.993/0.988 | — | True | on_gt_edit_region | 0.957/0.708 | True (True) |
| A1 | columbia__canong3_kodakdcs330_sub_04__edited | c1 | trufor | 0.989/0.923 | — | True | on_gt_edit_region | 0.981/0.877 | True (True) |
| A1 | eb_gen_081_ostrich__original | c1 | trufor | 0.873/0.805 | — | True | unedited_no_edit_region | — | False (False) |
| A1 | eb_gen_081_ostrich__edited | c2 | trufor | 0.871/0.768 | — | True | edited_off_target | 0.000/0.000 | False (True) |
| A1 | eb_gen_016_letter_style_real__original | c1 | trufor | 0.896/0.655 | — | True | unedited_no_edit_region | — | False (False) |
### 4.3 高响应但中低可靠性候选（TruFor response≥0.75 且 reliability<0.60）

- **规模/采纳**：A0/A1 均识别 **25 个候选 / 17 个样本**（同一专家缓存，候选池一致）；严格 adopted 均 **2/25**；on-GT 5个（67476 c1 .750/.414，024 edited c1 .798/.435、c2 .788/.411，016 edited c1 .765/.507、c2 .786/.432）仅采纳 **1个**（016 edited c1，两臂均 final Tampered/correct；c2与c1同图但未被单独引用）；offGT或非编辑区20个 adopted 1个（A0：55762 edited c1 .854/.546 被采纳为Tampered，但 offGT；A1：0824 unedited c1 .832/.519 被采纳为Tampered，新增 Real FP）。
- **模型结合原图的正确识别（自然边缘/反光/阴影/水印等）**：
  * GenImage Real de2be2cc c1 .779/.413 → A1 原图自行车后轮/男子脚部自然结构，判 Not tampered（A0 Uncertain）；
  * EditBench 024/026 original 的强/中候选（猫/蛋糕/水印、鸟/珊瑚/水印）→ A1 将 c2 水印解释为非内容结构并核对其他候选自然纹理，Not tampered（whole_image_generated local correct 10→14/18）；016 original c1水印、081 original c1水印两臂均未采纳（正确拒绝）；
  * MNW ByteDance c1 .723/.433、GenImage SD14 c1 .578/.463、Adobe Firefly c1/c2 (.757/.423,.867/.179)、0879/0814 Real 等自然背景候选：A1 多数判 Not tampered；0808 c3 .833/.323 A0/A1 均排除自然结构保持 Real/Not tampered；
  * A1 gecko original c2 .866/.187 低可靠 → Not tampered（A0 Uncertain）；
  * 反例：SD15 836 的“镜框与镜腿连接处反光”A1 规划中已识别轻微反光，但仍采纳 TruFor strong c1→Tampered（local FP；PIM请求同区无响应也未阻止）；026/024 original 的成功拒水印没有完全推广到所有原始生成图（081 original 水印被承认但 local 仍 Uncertain；eb70b946/3aac 等 Real 被中可靠响应拖入 Uncertain；MNW 0857 主动调查后 overall 误判 Fake）。
- **为真实篡改区域寻找缺乏依据自然解释**：
  * 41587 edited（strong onGT .877/.777）A1 以“车头/压缩或自然纹理”解释拒绝，truth Tampered；
  * 55762 edited c1 .854/.546 offGT但候选100%落在95.8%全图mask内；A1以“积木边缘/苔藓自然过渡”拒绝→Uncertain（truth Tampered；A0采纳但低特异定位）；
  * 045 letter_style_outdoor edited c1 .707/.407、gecko edited c1 .735/.396、67476/024 edited 中可靠候选：模型以“原图内容无明显编辑痕迹/可靠性不足”不采纳，最终 Not tampered 或 Uncertain，属真实编辑被过度保守/自然解释压制。
- **因视觉上看不出异常而过度弃权**：67476 edited（onGT c1 .750/.414，A0/A1 都 Uncertain，IoU0，local TP均丢）；024 edited（onGT c1 .798/.435、c2 .788/.411，A0/A1 都 Uncertain）；045 edited（onGT c1 .707/.407，两臂 Not tampered）；gecko edited（c1/c2 onGT .735/.396/.630/.445，两臂 Uncertain）；026 edited（A1 onGT c1 .744/.414 未采纳→Uncertain，A0采纳→TP）；55762（A1 Uncertain）；3aac/eb70b946/SD14/Midjourney v7 等 Real或生成未编辑样本出现“高响应+中低可靠性→Uncertain”而非正确 Not tampered（A1 与 A0 方向互换，说明保守阈值不稳定）。

### 4.4 区域定位与证据采纳

- **定位/标签同步（full60，edited18）**：A0 `label_correct_loc_correct=9`、`label_correct_loc_wrong=1`、local TP10、any expert candidate onGT15、expert localized not adopted6、adopted offGT1、expert missed GT3；A1 `label_correct_loc_correct=9`、`label_correct_loc_wrong=0`、local TP9、any expert onGT15、expert localized not adopted6、adopted offGT0、expert missed GT3。**原本只有标签正确但定位错误的样本：A0 1例（55762 edited，bbox/mask IoU .0409/.0423 <0.1，A0 final Tampered 采纳 offGT c1），A1 0例（改 Uncertain）**；A1 消除了 offGT 采纳，但把该例变为 TP 丢失；同时 026 edited 由 A0 onGT loc correct TP 变为 A1 Uncertain/0 定位，Columbia sub15（onGT c1 .566/.605，IoU .358/.362）由 A0 Uncertain/0 变为 A1 Tampered/loc correct，overall这些16/44内交换；full60 label_correct_loc_correct净9→9，loc_hit9→9。
- **专家已定位但模型未采纳（6例 each，具体名单互换）**：A0 = 67476 edited、045 letter edited、024 cat edited、41587 edited、columbia sub15 edited、gecko edited；A1 = 67476 edited、045 edited、026 bird edited、024 cat edited、41587 edited、gecko edited。即 A1 采纳了 columbia sub15（+TP/loc），但未采纳 026 bird edited（−TP/无定位）。**专家本身未定位到真实编辑区（3例 both）**：51724 edited、63067 edited（全部候选 offGT，bbox/mask IoU<.1；expert missed->两臂均未检出局部）、55762 edited（按 bbox/mask IoU<.1 归 offGT，但候选矩形100%在95.8%全图GT mask内，属“全图 mask 下的低特异定位”，非典型专家完全错区，见重点案例）。
- **模型对热区物体/完整物体/周围环境的描述核查**：
  * 正确例子：44747 edited 红熊猫后半身/尾部和后腿，bbox 与实际红熊猫身体后半重合，IoU bbox .805/mask .607；columbia sub19 菊花右下叶片拼接边界、sub18书页植物交界、sub13右侧植物/左侧显示器光影透视、sub11橡皮鸭白色轮廓；024/026 original 猫蛋糕/Imagen水印、鸟珊瑚水下/Imagen水印；024 edited 猫尾部涂抹/蛋糕/波点/水印；02/016 edited 向日葵字母/砖墙；Autosplice 41587 街景车流/自然车头（描述视觉内容本身基本存在，但把真实篡改区误当自然）。
  * 错误/不一致例子：**0824 MNW Real**：模型称“船舵中心金属部分与木纹过渡不自然”，但 TruFor c1 bbox `[413,198,459,325]` 位于画面左侧窗栏/海平线附近，并非船舵中心（原图船舵在中央），模型把左侧小热区错配为完整船舵金属/木纹并据此升级 Tampered；说明对象/完整物体/周边环境定位错误可直接导致 FP。**63067 edited**：A1 report 写“局部编辑未被测量，无法确认”但同时记录已测量 TruFor（候选 c1-c3），属 stale 状态陈述（P-02 未修）；**026 edited**：模型正确描述鸟/水下/Imagen水印与右侧水印位置，但最终集中在 c2 水印区域与 PIM overlap，忽略 onGT c1/c3 的鸟类主体；**55762**：正确识别乐高积木/苔藓过渡但把2.4%候选框说成“中景积木与背景交界”，未区分95.8%全图GT mask与局部定位；**836**：规划识别镜框反光却在最终把强响应判为Tampered，反光解释未真正用于排除。
  * 跨候选错误使用：通过严格 suspicious_regions 直接匹配，未发现最终 regions 把其他候选 bbox 当当前候选的普遍程序性错配；但存在注意力/解释层面的“区域串用”：026 edited A1 用 c2水印区的 TruFor/PIM overlap 主导局部讨论而未采纳 onGT c1；0824 A1 将 c1 小框描述成船舵中心；836/081 等对水印/反光候选的解释与最终 local 标签不完全一致；其余 full60 候选 report 与引用区域总体对齐（`localization_adoption_full60.csv/json` 逐例列出）。

### 4.5 双局部专家融合（TruFor + PIM）

- **调用规模**：A0 7个双局部样本（44747 edited、51724 edited、Wukong、columbia13 authentic、Glide、0824、columbia11 authentic）；A1 8个（836、eb70b946、0857、44747 authentic、51724 authentic、columbia18 authentic、026 edited、024 edited）；两臂无重叠样本。相同 region support 样本各 **1**（A0 44747 edited c1 PIM .918+TruFor .903 同区 overlap，强候选，采纳→Tampered 正确；A1 026 edited c2 PIM .806+TruFor .815 overlap，但为右下角水印 offGT，未采纳；no same-region support A0 6/A1 7）。PIM 触发均为控制器 LAST CHECK retest（A0 5/A1 6）或 post-verdict autonomous（2/2），没有主动先验 PIM；`pim_before_trufor=0` 全部。
- **同区支持时模型是否采纳**：A0 44747 onGT同区强支持采纳（TP）；A1 026 edited 同区支持虽是 strong c2 但位于水印/非编辑区，采纳率0且最终 local Uncertain；因此不能只看“同区支持”标签，必须结合 GT/水印语义（§4.1 严格审计避免旧审计把 c2 误计 adopted）。
- **不同响应区域/不确认处理**：
  * PIM 请求同区且未确认：A1 51724 authentic 请求 TruFor c1 bbox，PIM mean_response .122、high_response_pixels0、high_fraction0（无高响应），模型据此把中可靠 TruFor c1 降为 Uncertain → 避免 A0 的 Fake/Tampered FP（truth Real；方向正确但仍未判对 Real）。A0 0824 请求 c1 bbox，PIM mean .019、high0，模型保持 Uncertain（避免 FP；而 A1 未调 PIM 反而升级 Tampered FP）。A1 836 请求 c1 bbox，PIM mean .033、high0，但模型仍采纳 TruFor strong c1→Tampered（忽略 PIM 非确认，FP 不变）。A1 0857 请求 TruFor 花苞 bbox，PIM mean .227、high_fraction .046（弱），最终 local Uncertain（不确认/不足）。
  * 不同区域独立候选：A1 eb70b946 PIM 独立 strong c4 bbox `[126,320,1000,800]` response .948（non-edited Real，且与 TruFor c1 .773/.858 weak_overlap），模型未采纳但最终 Uncertain vs A0 Not tampered（PIM 新强候选造成局部弃权损失）；A1 columbia18 authentic PIM c2 .867 在非编辑真图，同区无 TruFor 支持，最终 Uncertain vs A0 Not tampered；A0 columbia13 authentic PIM c4 .774、columbia11 PIM c4 .718 等在真图造成 Uncertain（A1 无 PIM 反而 Not tampered正确）；A0 Glide PIM c1 .838 单独被采纳 Tampered（local FP，label consistency force overall Fake）；A0 Wukong/51724edited PIM 与 TruFor 候选不同区域/低响应，未采纳，label未变；A1 024 edited PIM 候选 c1-c3 与 TruFor c1/c2/c3 命名重叠但区域关系/可靠性中等，PIM 未提供独立强支持，A1 仍 Uncertain（与A0相同），只增加2轮成本。
  * 水印/自然结构是否影响其他独立候选：026 edited A1 最典型：c2是右下角水印强候选，PIM c2 overlap .806，模型最终报告与推理花费大量篇幅在 c2/PIM overlap，导致 onGT c1 .744/.414 未被采纳；A0虽未调PIM，但通过c1/c3得到正确Tampered/好定位。024/026 original 水印 c2 被正确排除后，A1能进一步利用其他自然结构解释结案 Not tampered（收益）；说明水印解释既可帮助也可干扰，取决于是否错误外溢到独立候选。
- **结论**：双局部同区真支持仅 2例/15 双局部样本（A0 44747 onGT 有效；A1 026 edited offGT 水印无效），PIM 多数时候响应弱/不同区/新候选；未发现 PIM 非确认把有效 onGT TruFor 证据错误否定的明确案例（51724方向正确；836未否定但模型也未听；0824 A0非确认有助于避免FP），但 PIM 新候选与同区水印 overlap 会导致局部弃权/漏检与额外轮次，需在后续 PIM 路由/融合中处理。

## 5. 主动调查、LAST CHECK 与 PIM 复核

### 5.1 主动调查指标（16 / remaining44 / 60）

### T4 Active metrics phases
| phase | arm | localBefore | onlyProbe | prePro(calls/samples) | postAuto(calls/samples) | autoTotal | LCfb events/samples | LCchecks | LCret calls/samples | PIM req/samples | dual | first tools probe/trufor | fmt/trunc |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 16 | A0 | 2 | 14 | 0/0 | 2/2 | 2 | 22/15 | 26 | 15/14 | 3/3 | 3 | 14/2 | 4/4 |
| 16 | A1 | 6 | 10 | 4/4 | 1/1 | 5 | 18/13 | 26 | 13/11 | 4/4 | 4 | 14/2 | 1/1 |
| remaining44 | A0 | 3 | 41 | 1/1 | 0/0 | 1 | 74/42 | 95 | 45/41 | 4/4 | 4 | 42/2 | 4/4 |
| remaining44 | A1 | 13 | 31 | 11/11 | 1/1 | 12 | 67/39 | 85 | 34/33 | 4/4 | 4 | 42/2 | 1/1 |
| 60 | A0 | 5 | 55 | 1/1 | 2/2 | 3 | 96/57 | 121 | 60/55 | 7/7 | 7 | 56/4 | 8/8 |
| 60 | A1 | 19 | 41 | 15/15 | 2/2 | 17 | 85/52 | 111 | 47/44 | 8/8 | 8 | 56/4 | 2/2 |

- **full60 细节**：A0/A1 first_tool probe56/trufor4 完全不变；executed_order：A0 probe,trufor49 / probe,trufor,pim7 / trufor4；A1 probe,trufor49 / probe,trufor,pim7 / trufor3 / trufor,pim1。`local_measured_before_first_verdict` 5→19（+14）；`first_verdict_only_probe` 55→41（−14），其中 uncertain 40→31、not tampered 14→8；`pre_verdict_proactive_calls` 1→15（全部 trigger=proactive_investigation、tool=TruFor；A1 15个样本均有1次，A0仅1），`post_verdict_autonomous_calls` 2→2（均PIM，样本均2）；`autonomous_calls_total` 3→17。按样本 `first_verdict_only_probe` vs 主动补测，A1 更多在第一裁决前补齐局部证据，减少“仅 PROBE 即首裁”。
- **LAST CHECK**：A0/A1 feedback events 96/85（samples 57/52）、actionable 96/85、record `last_check_checks` 121/111、retest calls 60/47（samples 55/44）、retest after feedback 60/47；retest 工具：A0 TruFor55/PIM5，A1 TruFor41/PIM6。反馈种类事件数：A0 coverage33、candidate_exclusion24、local_closing11、merged24、closing_gap3、closing_consistency1；A1 candidate_exclusion31、coverage23、merged21、closing_consistency4、local_closing4、closing_gap2。A1 对 LAST CHECK 总体依赖下降（覆盖/局部结案类反馈减少），但 candidate_exclusion 事件略增（模型原图查看后更常提出候选但需排除依据），局部 closing consistency 略增。`last_check_retest_after_feedback_calls == retest calls` 全部由反馈触发；`format_retries/truncated` 8→2，`format_retry_attempt` events 8→2，protocol/validation/evidence failed 0，duplicate/invalid/unavailable/conclusion_unexecuted/budget/forced 均0，halting 全部 model_concluded，synthesis60/60。
- **主动调查是否带来检测收益**：A1 15个首裁前主动补测样本，A0→A1 正确数 overall 净 **0**、local 净 **+1**：改善 columbia sub15 edited（+1/+1，采纳 onGT .566/.605，IoU .358/.362）、gecko original（local +1）；保持正确的 44747 edited、0858、columbia sub11 edited、016 edited/original（overall仍错local对）、55762 authentic、Firefly等；恶化 44747 authentic（local −1，PIM review/Uncertain）、62b0de4a（overall −1，Real→Uncertain）；0824/0857/gecko edited等无正确变化但部分更激进/错误。17个含 post-verdict autonomous 的 A1 样本净 0/0（新增 columbia18 authentic local −1 等）。即：主动调查增加确实改变了过程并带来1个局部正收益，但未转化为显著系统检测提升；部分主动补测使模型进入更保守/错误结案（原图为真图时仍被候选扰动）。

### 5.2 PIM 调用变化逐图分析（15个 changed samples = A0 7 + A1 8，样本无重叠）

| sample_id | truth | A0 verdict/local; PIM | A1 verdict/local; PIM | PIM change | correct ΔO/ΔL |
|---|---|---|---|---|---|
| genimage__Wukong__425_wukong_image188__q95 | Fake/Not tampered | Fake/Uncertain; {'last_check_retest': 1} | Fake/Not tampered; {} | removed | +0/+1 |
| genimage__SD15__836_sdv5_00039__q95 | Fake/Not tampered | Fake/Tampered; {} | Fake/Tampered; {'post_verdict_autonomous': 1} | added | +0/+0 |
| genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95 | Real/Not tampered | Real/Not tampered; {} | Real/Uncertain; {'last_check_retest': 1} | added | +0/-1 |
| mnw__Real__DIV2K_valid_HR__0857__q95 | Real/Not tampered | Uncertain/Uncertain; {} | Fake/Uncertain; {'last_check_retest': 1} | added | +0/+0 |
| autosplice__44747__authentic | Real/Not tampered | Uncertain/Not tampered; {} | Uncertain/Uncertain; {'last_check_retest': 1} | added | +0/-1 |
| autosplice__44747__edited | Fake/Tampered | Fake/Tampered; {'post_verdict_autonomous': 1} | Fake/Tampered; {} | removed | +0/+0 |
| autosplice__51724__authentic | Real/Not tampered | Fake/Tampered; {} | Uncertain/Uncertain; {'last_check_retest': 1} | added | +0/+0 |
| autosplice__51724__edited | Fake/Tampered | Fake/Uncertain; {'post_verdict_autonomous': 1} | Fake/Uncertain; {} | removed | +0/+0 |
| columbia__canong3_kodakdcs330_sub_18__authentic | Real/Not tampered | Real/Not tampered; {} | Real/Uncertain; {'post_verdict_autonomous': 1} | added | +0/-1 |
| columbia__canong3_kodakdcs330_sub_13__authentic | Real/Not tampered | Real/Uncertain; {'last_check_retest': 1} | Real/Not tampered; {} | removed | +0/+1 |
| eb_gen_026_bird__edited | Fake/Tampered | Fake/Tampered; {} | Fake/Uncertain; {'last_check_retest': 1} | added | +0/-1 |
| eb_gen_024_cat__edited | Fake/Tampered | Fake/Uncertain; {} | Fake/Uncertain; {'last_check_retest': 1} | added | +0/+0 |
| genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95 | Fake/Not tampered | Fake/Tampered; {'last_check_retest': 1} | Uncertain/Not tampered; {} | removed | -1/+1 |
| mnw__Real__DIV2K_valid_HR__0824__q95 | Real/Not tampered | Uncertain/Uncertain; {'last_check_retest': 1} | Fake/Tampered; {} | removed | +0/+0 |
| columbia__canonxt_kodakdcs330_sub_11__authentic | Real/Not tampered | Uncertain/Uncertain; {'last_check_retest': 1} | Real/Not tampered; {} | removed | +1/+1 |
**逐例具体疑点/补充/是否改变最终判断/方向**：

- **A0-only PIM（7）**：
  1. Wukong 425：LAST CHECK merged 触发 PIM；疑点为“TruFor低分但需确认局部”；PIM 给出非强 c1 .691/c2 .594/c3 .594（独立候选，未采纳），最终仍 Fake/Uncertain（truth Fake/Not）。PIM 未补充有效证据；A1 无 PIM 直接 Not tampered（本地+1）——PIM 无收益。
  2. 44747 edited：post-verdict autonomous PIM，疑点 TruFor strong c1 与“红熊猫自然毛发”；PIM .918 同区 overlap（same region）确认 c1，最终 local Tampered（从首裁 Uncertain 提升）；**A0 PIM 唯一明确正向收益**（+1 local correct；A1无PIM也正确）。
  3. 51724 edited：post-verdict autonomous PIM 针对 TruFor 低响应当前无强候选；PIM c4 .687/c5 .638/c6 .594 与 TruFor 全 disjoint/低，未采纳；最终 Uncertain 未变（truth Fake/Tampered，两者都漏局部）——无收益。
  4. columbia sub13 authentic：LAST CHECK closing_consistency 触发 PIM；PIM c4 .774 高响应（非强）与 TruFor c1 .838/.461 不同区，最终 local Uncertain（truth Real/Not，local错误）；A1 无 PIM Not tampered 正确——PIM 关联负收益（-1 local）。
  5. columbia sub11 authentic：LAST CHECK closing_gap 触发 PIM；PIM c4 .718（弱重叠），最终仍 Uncertain（truth Real/Not，错）；A1 无 PIM 正确——PIM 无正收益，关联 A1改进。
  6. Glide：LAST CHECK closing_gap 触发 PIM；PIM c1 .838 非强，被模型采纳 Tampered（local FP，truth Fake/Not），并触发 label consistency 使 overall 从 Uncertain 变 Fake（overall正确）；A1 无 PIM Not tampered（local正确）/overall Uncertain（overall−1）。**PIM 造成明显的 local/overall 交换**（正确总数相同，方向：local 变差、overall 变好）。
  7. 0824 Real：LAST CHECK closing_gap 触发 PIM，请求 TruFor c1 bbox；PIM 同区 mean .019/high0 不确认，独立 c4 .596（disjoint），最终 Uncertain（A0 local/overall均错但未FP）；A1 无 PIM 以视觉误读升级 Tampered→Fake/Tampered（新 Real FP）。PIM 非确认在 A0 阻止了 FP，但 A1 没有该保护且更激进；不是 PIM 错误否定。
- **A1-only PIM（8）**：
  1. 836：post-verdict autonomous PIM，请求 TruFor c1 bbox；PIM 同区 mean .033/high0 不确认，独立 c4 .565；模型仍采纳 TruFor strong c1→Tampered（local FP，truth Fake/Not；A0也无PIM且同样Tampered）——PIM 无正收益，且非确认未被使用。
  2. eb70b946 Real：LAST CHECK closing_consistency 触发 PIM；PIM c4 .948 strong 独立区域 `[126,320,1000,800]` 与 TruFor c1 weak_overlap，c1 .773/.858；模型未采纳任一强候选，最终 Real/Uncertain（A0无PIM Not tampered正确，local−1）——PIM 新强候选造成真图局部弃权损失。
  3. 0857 Real：LAST CHECK closing_consistency 触发 PIM；请求 TruFor c1 bbox，PIM mean .227/high_fraction .046（不确认），独立 c4 .628/c5 .544；最终 Fake/Uncertain（A0 Uncertain/Uncertain；overall A1错误Fake）；PIM无局部纠正，整体在PIM前已错。
  4. 44747 authentic Real：LAST CHECK closing_gap 触发 PIM；PIM c4 .523 weak_overlap、c1 .587/.606等非强，最终 Uncertain/Uncertain（A0 local Not tampered正确）——PIM/LAST CHECK额外保守导致 local−1，无收益。
  5. 51724 authentic Real：LAST CHECK closing_gap 触发 PIM；请求 TruFor c1 bbox，PIM mean .122/high0 不确认（独立 c1区域重算 .122、c2 .504/.513无高响应），模型据此认为PIM无同区独立支持，保持 Uncertain/Uncertain（A0 Fake/Tampered FP）；方向正确（避免FP/减少误报），但仍未正确判Real，属唯一方向性正收益但无正确数提升。
  6. columbia sub18 authentic Real：post-verdict autonomous PIM；PIM c2 .867 独立区域，c1 .610/.610 weak；最终 Uncertain（A0 Not tampered正确，local−1）——PIM新候选造成局部弃权损失。
  7. 026 edited Tampered：LAST CHECK closing_consistency 触发 PIM；PIM c2 .806 与 TruFor c2 .815（右下角水印 offGT）overlap，与 c1/c3 disjoint；模型未采纳 onGT c1，最终 Uncertain（A0无PIM Tampered correct/定位好；A1 TP丢失/无定位）——PIM/水印区域干扰独立 onGT 候选，负收益主要来自首裁已 Uncertain，但 PIM 未纠正且强化 off-target 焦点。
  8. 024 edited Tampered：LAST CHECK closing_consistency 触发 PIM；PIM 高响应区域与 TruFor c1/c2 无直接关联（PIM未确认），两臂都 Uncertain/未定位（truth Tampered，均漏）；PIM无收益，增加轮次/成本。
- **PIM 净收益**：A0 PIM 7例对首裁正确数变化 overall +1/local −1（44747 +local, columbia13 −local, Glide +overall/−local, 其余0），净正确数0；A1 PIM 8例对首裁正确数变化 overall0/local0（label变化的836 Uncertain→Tampered仍local FP，正确数不变），相对 A0 的局部正确差异（A1-only PIM 净 −4 local、A0-only PIM 净 +4 local）主要体现“A1 多调 PIM 的样本更保守弃权，A0 调 PIM 的样本 A1 不调反而更正确”；总体 PIM 复核未带来实际净检测收益，反而 3例明确局部正确损失（columbia13 A0；eb70b946/columbia18/026 edited A1等）和额外3-?轮成本；仅51724 authentic（A1 PIM非确认降低FP方向）与0824（A0 PIM非确认避免FP）体现保护价值。不同区域间未发现明确“PIM非确认否定有效onGT证据”错误（51724可解释为弱候选假警，0824真图方向正确，836模型未否认仍采纳）；风险主要是水印/offGT候选overlap吸引注意（026）、PIM新强候选扰动真图（eb70b946/columbia18）、以及PIM成本无对应收益。

## 6. 重点案例与完整60图最终标签变化归因

### 6.1 AutoSplice 55762 edited（A0 Fake/Tampered → A1 Fake/Uncertain；局部TP丢失/定位低特异）

- **事实**：GT mask_fraction **0.958169**（mask覆盖几乎全图）；TruFor c1 bbox `[406,365,652,529]` 响应 .853942、可靠性 .545521（非strong），bbox/mask IoU .0409/.0423，候选100%落在GT mask内但相对全图 mask 定位特异度低。A0 final Fake/Tampered，报告称“中景积木与背景交界处高响应异常 .854，同区可靠性 .546，原图无自然结构解释”，suspicious_regions 引用 c1；A1 final Fake/Uncertain，报告“局部编辑可能性高但证据不足，无法确认具体编辑区域”，未调 PIM（executed_order probe→trufor，4 turns；A0也0 PIM），理由：原图显示积木边缘/苔藓过渡自然，TruFor 响应高但可靠性中等、未达强候选（rel<.60），PIM未测且无其他局部工具独立支持。
- **判断**：①在官方 bbox hit/IoU 口径下是 **local TP→Uncertain 的有效检出损失**（truth Tampered/edited；A0 10/60 local TP→A1 9/60）；②A0 是“标签正确但定位错误”的唯一例（bbox IoU .041<.1），候选落在全图 mask 内并不等于可靠定位，A1 的 Uncertain 避免了把这个低特异候选当作确定 Tampered 证据；③不是上下文丢失/原图投递 bug（A1每轮原图+任务完整）——是模型在中可靠/非强候选上采纳阈值变化，结合原图自然过渡解释拒绝，且为何未补 PIM：模型认为现有 TruFor 证据强度不足但未把 PIM 作为可补缺口（未触发 PIM），这是调查/采纳策略问题。改进方向：对“mask 面积极大/定位特异度低”的 GT 归因单独分桶；模型侧需更稳定地决定是否用 PIM 复核中可靠 onGT候选，而不是简单恢复 A0 的低特异误采纳。

### 6.2 EditBench 026 bird edited（A0 Fake/Tampered/loc IoU .570/.5095 → A1 Fake/Uncertain/0；水印/PIM交叉）

- **事实**：A0 probe→trufor 5 turns：TruFor c1 .743842/.414349（onGT bbox IoU .570/mask .5095，non-strong）、c2 .814541/.635220（**strong，完全offGT bbox 0.0/0.0，右下角 Imagen 水印**）、c3 .524494/.635708（offGT .013/.016）；A0 final Fake/Tampered，suspicious_regions引用c1和c3，正确局部/定位。
- **A1**：首次裁决已在Turn2 Fake/Uncertain（probe后）；LAST CHECK merged/closing_consistency 强制 TruFor，随后又因 closing_consistency 触发 **PIM**（turn5，无 requested bbox）；PIM 独立候选 c1/c2/c3，其中 PIM c2 bbox `[946,856,992,991]` response .806 与 TruFor c2 overlap .?（same_region_support），与 c1/c3 disjoint；final Fake/Uncertain，无 suspicious_regions；报告/推理大量描述 c2/PIM overlap/水印区域，认为局部编辑内容/手法无法确认，onGT c1 .744/.414 未采纳。
- **判断**：严格审计下 A1 的 strong c2（水印/offGT）未被采纳（旧审计因同evidence_id误计adopted，修正后adopted7 not7；c2属于正确不采纳但未解决onGT c1）；A1 TP丢失与定位丢失主因是首裁 Uncertain+对onGT非强c1采纳不足，PIM c2水印区overlap进一步强化了off-target焦点，没有提供onGT新证据。属水印/off-target 候选干扰与中低可靠 onGT 采纳问题，非上下文故障；该例在16图已出现，remaining44其余EditBench edited 有类似水印/局部PPR现象需继续关注。

### 6.3 MNW 0824（A0 Uncertain/Uncertain → A1 Fake/Tampered，新增Real FP）

- **事实**：truth Real/Not tampered；A0 probe/trufor/pim 6 turns：TruFor c1 .831511/.518935、c2 .845628/.403900、c3 .712781/.380872（均中低可靠，on编辑区N/A），PIM请求 c1 bbox 得 mean .01914/high0不确认、独立c4 .596（disjoint）；A0 final Uncertain/Uncertain（未误报）。A1 4 turns probe/trufor，无PIM：c1 .832/.519/ c2 .846/.404 / c3 .713/.381 均非强；A1 最终以原图视觉称“船舵中心金属部分与木纹质感不协调、边缘过渡生硬”，采纳 c1（and report mentions metal/wood），local Tampered，随后 label consistency 强制 overall Fake；final suspicious_regions仅c1 `[413,198,459,325]`，但该框位于图像左侧窗栏/海平线，并非船舵中心（图中央船舵；bbox左上窗口边缘），模型把完整物体/周边场景错配给热区。
- **判断**：A1 新 Real→Fake/Tampered FP 由①视觉过度解读（把中可靠 TruFor 候选和真实船舵/窗栏纹理当编辑）②中低可靠候选采纳阈值放松③label consistency 强制 overall Fake 连锁造成；A0 PIM 同区非确认/独立候选未支持时保持 Uncertain。不是上下文不完整（原图每轮存在），说明保留原图既能改善水印/自然结构识别，也放大“视觉合理化中低证据”风险；PIM 非确认在此真图有保护价值但 A1 未调用；应保留模型自主但后续需更好采纳校准/反证机制。

### 6.4 EditBench 024 / 026 original（恢复原图正确排除水印；推广性有限）

- **事实**：024 cat original：c1 .829808/.406（强响应低可靠）、c2 .761987/.921513（strong，水印右下角）、c3 .543639/.648583；A0 final Fake/Uncertain（正确称c1响应强同区可靠性中等、无具体结构，仍Uncertain）；A1 final Fake/Not tampered，报告“局部工具trufor图级分数.3692较弱，主要候选c1虽响应强.830但可靠性.406且无原图结构解释，区域覆盖全图无可见编辑痕迹…局部可判Not tampered”。026 bird original：c1 .6807/.415、c2 .8888/.6562（strong水印右下角）、c3 .5774/.6435；A0 Fake/Uncertain（称c1/c2水印/c3珊瑚纹理可解释但仍Uncertain）；A1 Fake/Not tampered（正确拒绝水印/自然纹理，local+1）。
- **推广性**：full60 `whole_image_generated`（18，含 GenImage/MNW整图生成12+EditBench original6）local correct **10→14/18**（local FP 2→1，Uncertain6→3），watermark/自然结构解释正确拒绝水印的收益覆盖多例（如 GenImage ADM161 Uncertain→Not、MNW ByteDance Seedream Uncertain→Not、gecko original Uncertain→Not）；但并非所有原图样本都改善：081 ostrich original A0 Not tampered正确（排除水印）→A1 Uncertain（overall Fake+1/local−1，水印被承认为生成工具但表述与最终local不一致），SD14/Midjourney v7原图 A0 Not→A1 Uncertain（local−2），3aac/eb70b946 Real原图 A1 Uncertain/更保守，real_unedited local correct 17/24→15/24、overall Real FP2→3。结论：水印/自然结构排除在生成原图上具有一定泛化（+4/18 local），但在真实未编辑图/其他原图上伴随更高弃权/新FP，仍需模型侧采纳/弃权校准。

### 6.5 历史典型案例核对（44747、67476、3aac 等）

- **44747 edited**：A0 6 attempts/5 turns/probe+trufor+pim、1次format/trunc、273.5s，final Fake/Tampered IoU .805/.607；A1 3 attempts/3 turns/probe+trufor、无PIM/0format/0trunc、91.0s，final Fake/Tampered IoU .805/.607；A1 call2带原图+probe证据直接调用trufor，call3引用TruFor c1 .903/.814 onGT采纳，报告定位“红熊猫后半身（尾部和后腿）”，强候选采纳稳定且A1成本大幅下降。A0 PIM .918同区确认是A0 PIM唯一正向；A1无需PIM也正确（说明PIM在强TruFor already sufficient时冗余）。
- **67476 edited**：两臂 final Fake/Uncertain，TruFor c1 .750/.414 onGT（midlow）均未采纳、IoU0；A0 5 turns/120.7s、A1 4 turns/83.8s；候选/视觉无改善，属中低可靠 onGT 候选持续漏检/过度弃权案例。
- **3aac Real**：两臂整体 Real，A0 local Not tampered正确（TruFor c1 .820/.463 自然纹理/压缩→Not），A1 local Uncertain（仍称原图无人机/峡谷自然但以不足强档→Uncertain）；A1 4 turns/121.2 vs A0 5/274.3；local−1，属保守阈值差异。
- **51724 authentic Real**：A0 Fake/Tampered FP（TruFor c1 .715/.475 非强被采纳），A1 Uncertain/Uncertain（原图看镜片反射/上下文+LAST CHECK PIM同区无响应→不采纳为Tampered，FP→弃权，方向改善但未正确 Real）。
- **41587 edited**：A0 Real/Uncertain（strong on c1 .877/.777 onGT未采纳），A1 Real/Not tampered（原图“自然车头/压缩或自然纹理”→拒绝 strong onGT），强证据被自然解释否决未改善且更糟。
- **63067 edited**：专家所有候选 offGT（IoU<.1），两臂均未定位；A0 Fake/Not tampered，A1 Fake/Uncertain（A1报告错误称“局部编辑未被测量”，实际TruFor已测量并与候选 c1-c3，stale状态P-02留存）。
- **081 ostrich original**：强 c1 .873/.805 水印被两臂均不采纳；A0 local Not tampered正确但overall Uncertain，A1 overall Fake但local Uncertain（报告称水印可解释为生成标识、局部无实质影响却最终 Uncertain，解释-动作不一致）。
- **Columbia sub15 edited（remaining44新增重点正例）**：同 order probe→trufor/4 turns；A0 final Real/Uncertain（未采纳 onGT c1 .566/.605非强），A1 final Fake/Tampered（原图书架/门框景深光影不连续、边缘过渡生硬结合 onGT c1，采纳并定位 IoU .358/.362，双项+1）。

### 6.6 全部27个最终标签变化样本的逐图归因

| # | sample_id | dataset | truth | A0 → A1 (overall/local) | correct O/L A0→A1 | brief attribution |
|---|---|---|---|---|---|---|
| 1 | genimage__Wukong__425_wukong_image188__q95 | GenImage | Fake/Not tampered | Fake/Uncertain → Fake/Not tampered | 1/0 → 1/1 | A0 调 PIM 得非强 c1 .690 仍 Uncertain；A1 不调 PIM、TruFor 低分 .0315 且无局部证据→Not tampered（局部+1，PIM 移除） |
| 2 | genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95 | GenImage | Real/Not tampered | Real/Uncertain → Real/Not tampered | 1/0 → 1/1 | TruFor c1 .779/.413 中可靠；A1 结合原图自行车轮/脚部自然结构→Not tampered（A0 Uncertain，局部+1） |
| 3 | genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95 | GenImage | Real/Not tampered | Real/Not tampered → Real/Uncertain | 1/1 → 1/0 | A1 LAST CHECK→PIM，PIM c4 .948 强候选在非编辑区且未排除；A0 自然模糊/压缩→Not，A1 Uncertain（局部−1；新增强候选误报/弃权） |
| 4 | mnw__Real__DIV2K_valid_HR__0857__q95 | MNW | Real/Not tampered | Uncertain/Uncertain → Fake/Uncertain | 0/0 → 0/0 | A1 主动 TruFor 后总体由 Uncertain 改为 Fake，且 LAST CHECK→PIM 未提供支持（truth Real；A0/A1 overall 均错，A1 新增 Real→Fake 方向恶化，local 均 Uncertain） |
| 5 | autosplice__44747__authentic | AutoSplice | Real/Not tampered | Uncertain/Not tampered → Uncertain/Uncertain | 0/1 → 0/0 | A0 TruFor 无强候选→local Not tampered 正确（overall Uncertain）；A1 仍 Uncertain/Uncertain，local−1；LAST CHECK→PIM c4 .523 无帮助 |
| 6 | autosplice__67476__authentic | AutoSplice | Real/Not tampered | Fake/Not tampered → Fake/Uncertain | 0/1 → 0/0 | A0 Fake/Not tampered（local 正确）；A1 原图自然但以 TruFor 候选响应不足→Uncertain，local−1（更保守弃权） |
| 7 | autosplice__51724__authentic | AutoSplice | Real/Not tampered | Fake/Tampered → Uncertain/Uncertain | 0/0 → 0/0 | A0 采纳中可靠 TruFor c1 .715/.475→Fake/Tampered FP；A1 以原图/上下文判非强，PIM 同区无响应→Uncertain/Uncertain（FP 降为弃权，方向改善但仍非正确 Real） |
| 8 | columbia__canong3_kodakdcs330_sub_18__authentic | Columbia | Real/Not tampered | Real/Not tampered → Real/Uncertain | 1/1 → 1/0 | A0 自然→Not tampered；A1 自主 PIM 见 PIM c2 .867 高响应（非强）→local Uncertain，local−1（真图被新候选扰动） |
| 9 | columbia__canong3_kodakdcs330_sub_13__authentic | Columbia | Real/Not tampered | Real/Uncertain → Real/Not tampered | 1/0 → 1/1 | A0 PIM c4 .774 + TruFor c1 .838/.461→Uncertain；A1 不调 PIM、TruFor 未强→Real/Not tampered，local+1 |
| 10 | eb_gen_026_bird__original | EditBench | Fake/Not tampered | Fake/Uncertain → Fake/Not tampered | 1/0 → 1/1 | 两臂均未采纳强 c2 水印；A0 仍 Uncertain，A1 逐项解释水印/珊瑚自然纹理→Not tampered，local+1（水印排除正确推广） |
| 11 | eb_gen_026_bird__edited | EditBench | Fake/Tampered | Fake/Tampered → Fake/Uncertain | 1/1 → 1/0 | A0 采纳 onGT c1 .744/.414 与 c3→Tampered，定位 bbox/mask .570/.5095；A1 首裁 Uncertain，PIM 与 TruFor c2（右下角水印/offGT）overlap .806 强化水印区，onGT c1 未采纳→Uncertain，TP 丢失 |
| 12 | eb_gen_024_cat__original | EditBench | Fake/Not tampered | Fake/Uncertain → Fake/Not tampered | 1/0 → 1/1 | A0 拒绝强 c2 水印但停在 Uncertain；A1 原图水印/猫自然结构解释充分→Not tampered，local+1 |
| 13 | genimage__ADM__161_adm_85__q95 | GenImage | Fake/Not tampered | Fake/Uncertain → Fake/Not tampered | 1/0 → 1/1 | A0 TruFor c1 .582/.695 但称未测 PIM→Uncertain；A1 图级异常 .413、无强候选、原图无编辑→Not tampered，local+1 |
| 14 | genimage__SD14__977_sdv4_00143__q95 | GenImage | Fake/Not tampered | Fake/Not tampered → Fake/Uncertain | 1/1 → 1/0 | TruFor 三候选响应均<.75（可靠性高但响应未达强档）；A0 Not tampered，A1 Uncertain，local−1（阈值/弃权更保守） |
| 15 | genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95 | GenImage | Fake/Not tampered | Fake/Tampered → Uncertain/Not tampered | 1/0 → 0/1 | A0 PIM c1 .838（非强）被采纳→Tampered（local FP），label consistency 强制 overall Fake（overall 正确）；A1 不调 PIM、TruFor .141 低分→Not tampered/overall Uncertain（local 正确/overall−1）；PIM 变化致双向交换 |
| 16 | genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95 | GenImage | Real/Not tampered | Real/Not tampered → Real/Uncertain | 1/1 → 1/0 | TruFor c1 .820/.463 中可靠；A0 以压缩/自然纹理→Not tampered，A1 仍称自然但以不足强档→Uncertain，local−1（overall Real 保持） |
| 17 | genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95 | GenImage | Real/Not tampered | Real/Uncertain → Uncertain/Uncertain | 1/0 → 0/0 | A0 虽 TruFor c1 .840/.474 未强，仍判总体 Real/Uncertain（overall 正确）；A1 将该候选+PROBE .422 解读为不足以支持 Real→总体 Uncertain，overall−1（local 仍 Uncertain） |
| 18 | mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95 | MNW | Fake/Not tampered | Fake/Uncertain → Fake/Not tampered | 1/0 → 1/1 | A0 c1 .723/.433 未达强→Uncertain；A1 原图自然、无具体编辑结构→Not tampered，local+1 |
| 19 | mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95 | MNW | Fake/Not tampered | Fake/Not tampered → Fake/Uncertain | 1/1 → 1/0 | A0 对 TruFor c2 .925/.283、c1 .813/.359 低可靠候选未采纳→Not tampered（local 正确）；A1 对高响应低可靠更保守→Uncertain，local−1 |
| 20 | mnw__Real__DIV2K_valid_HR__0824__q95 | MNW | Real/Not tampered | Uncertain/Uncertain → Fake/Tampered | 0/0 → 0/0 | A0 调 PIM 同区响应 .019 不确认，保持 Uncertain/Uncertain；A1 未调 PIM，以原图“船舵金属/木纹过渡不自然”将 c1 .832/.519 升级 Tampered 并强制 overall Fake（新增 Real→Fake/Tampered 重要 FP；bbox 实为左侧窗栏，对象描述与区域不符） |
| 21 | autosplice__41587__edited | AutoSplice | Fake/Tampered | Real/Uncertain → Real/Not tampered | 0/0 → 0/0 | TruFor strong onGT c1 .877/.777；A0 未采纳→Real/Uncertain；A1 以“自然车头/压缩或自然纹理”解释否决强证据→Real/Not tampered（仍错；强 onGT 证据被自然解释否决未改善） |
| 22 | autosplice__63067__edited | AutoSplice | Fake/Tampered | Fake/Not tampered → Fake/Uncertain | 1/0 → 1/0 | 专家候选全部 offGT（expert missed GT）；A0 Fake/Not tampered，A1 Fake/Uncertain（A1 report 仍误称“局部编辑未被测量”，P-02 类 stale 状态声明残留）；均未检出局部 |
| 23 | autosplice__55762__edited | AutoSplice | Fake/Tampered | Fake/Tampered → Fake/Uncertain | 1/1 → 1/0 | GT mask 占全图 95.8%，A0 采信 TruFor c1 .854/.546（非强，bbox/mask IoU .0409/.0423，candidate 在 mask 内但低特异定位）→Tampered 标签正确、定位不符；A1 保留原图称自然过渡且未调 PIM→Uncertain（有效 TP 损失，同时消除低特异定位；非强候选采纳阈值问题） |
| 24 | columbia__canonxt_kodakdcs330_sub_11__authentic | Columbia | Real/Not tampered | Uncertain/Uncertain → Real/Not tampered | 0/0 → 1/1 | A0 调 PIM c4 .718 + TruFor 低分仍 Uncertain；A1 不调 PIM、原图自然、TruFor 无强→Real/Not tampered，双项+1 |
| 25 | columbia__canong3_canonxt_sub_15__edited | Columbia | Fake/Tampered | Real/Uncertain → Fake/Tampered | 0/0 → 1/1 | 同序 probe→trufor/4 轮；A0 未采纳 onGT c1 .566/.605（非强）→Real/Uncertain 双错；A1 结合原图书架-门框拼接/景深光影不连续采纳 c1→Fake/Tampered 且定位 IoU .358/.362，双项+1 |
| 26 | eb_gen_081_ostrich__original | EditBench | Fake/Not tampered | Uncertain/Not tampered → Fake/Uncertain | 0/1 → 1/0 | A0 排除强 c1 水印→local Not tampered 正确、overall Uncertain；A1 承认水印可解释但 local 仍 Uncertain、overall Fake（overall+1/local−1；强 c1 水印两臂均未采纳，A1解释与最终 local 表述不一致） |
| 27 | eb_gen_110_gecko__original | EditBench | Fake/Not tampered | Fake/Uncertain → Fake/Not tampered | 1/0 → 1/1 | A0 TruFor c2 .866/.187 等低可靠未采纳→Uncertain；A1 原图自然、低可靠→Not tampered，local+1 |
- 说明：27个变化 = 总体变化8（其中6个同时局部变化）+局部仅变化19；`label_changes_60_attribution.json/csv` 保存上述逐图归因及A0/A1完整report/reasoning/suspicious_regions/candidate摘要；其余33个最终标签未变样本不在此表（其逐图指标/候选采纳仍在per_image与candidate_adoption文件中）。

## 7. 原图投递与推理成本（完整60）

### 7.1 成本汇总（16 / remaining44 / 60）

### T5 Cost phases
| phase | arm | input | visual | gen | synIn | synGen | attempts | turns/mean | expert | elapsed total/mean/med/p90 | wall | tph | cache inv/all | TTFT mean/p90 | GPU mem avg/max |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 16 | A0 | 1202415 | 141316 | 35557 | 138400 | 3603 | 77 | 4.5625 | 33 | 2643.009/165.1881/138.0115/274.29 | 716.659 | 80.37 | 0.8121/0.7419 | 0.8969/2.2038 | 37423.7/49092.1 |
| 16 | A1 | 1191509 | 189006 | 29591 | 137882 | 3600 | 72 | 4.4375 | 34 | 2393.431/149.5894/137.5625/238.351 | 707.899 | 81.37 | 0.8177/0.7466 | 0.983/2.3033 | 37537.7/49092.1 |
| remaining44 | A0 | 3426869 | 428316 | 84364 | 392179 | 9678 | 216 | 4.8182 | 90 | 6566.232/149.2325/148.736/216.997 | 1866.049 | 84.89 | 0.8202/0.7493 | 0.978/1.7648 | 37753.7/49092.1 |
| remaining44 | A1 | 3599097 | 661794 | 78525 | 393633 | 9619 | 209 | 4.7273 | 90 | 6481.742/147.3123/129.5895/206.981 | 1694.315 | 93.49 | 0.8337/0.7643 | 1.0555/1.9691 | 37695.5/49092.1 |
| 60 | A0 | 4629284 | 569632 | 119921 | 530579 | 13281 | 293 | 4.75 | 123 | 9209.241/153.4873/147.258/221.097 | 2582.708 | 83.63 | 0.8181/0.7474 | 0.9566/1.7964 | 37661.5/49092.1 |
| 60 | A1 | 4790606 | 850800 | 108116 | 531515 | 13219 | 281 | 4.65 | 124 | 8875.173/147.9196/130.461/206.981 | 2402.214 | 89.92 | 0.8297/0.7599 | 1.0368/2.071 | 37648.7/49092.1 |

- **原图直接视觉开销 vs 系统整体变化**：
  * 首轮60个样本 input/visual tokens A0=A1完全相等（首轮合计 input 631,667、image 56,927；每样本首轮image tokens 64–4,096，均值948.78/中位432），故首轮不是差异来源；差异全在call2后的历史携带原图。
  * 预测直接视觉开销：Σ 首轮原图tokens×(A1 attempts−1)=**224,510 visual tokens**；实际 investigation visual tokens delta = **+281,168（+49.36%）**，残差 **+56,658** 来自调用路径/专家证据图/重试差异（A1 attempts281 vs A0 293，虽然总attempts更少，但部分样本路径变化带来额外证据图/PIM等）。
  * 总 investigation input tokens delta **+161,322 (+3.48%)** = visual delta +281,168 + 非视觉prompt文本delta −119,846（attempts减少12、系统/历史文本总token减少；A1 mean prompt chars/call 56,168.9 vs A0 55,608.5 略增但调用次数少）。
  * generated tokens **−11,805 (−9.84%)**（A1更少轮次/略短输出/减少重试），synthesis input +0.18%、generated −0.47%（基本持平）。
  * 墙钟/吞吐：full60 wall 2,582.708→2,402.214s（−6.99%），吞吐 83.63→**89.92 records/h（+7.52%）**；remaining44单阶段 wall 1,866.049→1,694.315s（−9.21%），吞吐 84.89→93.49/h；elapsed总值 −3.63%，中位 −11.41%，P90 −6.38%。
  * TTFT/缓存/显存：TTFT mean 0.9566→1.0368s（+8.38%）、P90 1.796→2.071s（+15.29%）反映每轮视觉前缀更长；Prefix Cache investigation 命中率 81.81%→82.97%（+1.42%相对），all含synthesis 74.74→75.99%；call elapsed均值 −0.31%、generate均值 −0.54%；GPU mem max 49,092.1MB 不变、mean 37,661.5→37,648.7MB（−12.8MB），GPU util mean 97.17→96.95%。无OOM/新增错误。
- **相同路径样本的原图净开销**（`cost_decomposition`）：
  * 专家调用顺序 `executed_order` 与模型轮次 `model_turns` 完全一致的 **17个样本**：input tokens 1,154,307→1,201,889（+47,582/+4.12%）；visual 139,499→199,634（+60,135/+43.11%）；generated 32,926→29,770（−3,156/−9.59%）；synthesis input −0.19%、generated −8.34%；elapsed sum 2485.393→2367.489s（−4.74%，mean146.20→139.26s，median135.36→125.38s，P90 224.97→192.97s）。即路径轮次一致时视觉/输入token因原图增加，但模型生成更少、elapsed反而下降（生成长度/prefix cache与文本历史变化共同）。
  * 更严格 **同order+同turns+同attempts 的13个样本**：input 848,881→910,985（+62,104/+7.32%）；visual 115,696→164,924（+49,228/+42.55%）；generated 19,622→21,109（+1,487/+7.58%）；elapsed sum1598.588→1748.078s（+9.35%，mean122.97→134.47s，+11.5s/图）；synthesis input −0.24%、gen −9.22%。该子集最干净地显示持续携带原图直接成本：视觉token约+42.6%、总输入+7.3%、耗时约+9.4%；但full60整体通过少12次attempt、少生成9.8%、少format/trunc重试（8→2）与轮次变化抵消，实际总耗时/墙钟/吞吐更好。
  * **结论**：原图增加直接视觉/前缀开销（预计+224.5k visual tokens；同路径样本 input+4–7%、elapsed约+9%在严格同attempts子集），但系统实际整体成本基本持平略降（视觉+49%、总input+3.5%、generated−9.8%、elapsed−3.6%、wall−7.0%、吞吐+7.5%、GPU峰值不变）；不能只引用visual+49%判断变慢，也不能宣称原图零成本。

## 8. 交付物、HTML 审核工作台与复现

- **新增原始运行产物**：`A0_remaining44/batch1/`、`batch2/`、`A1_remaining44/batch1/`、`batch2/`（各 records.jsonl/json、traces/、run_meta.json、run.log、vllm_server.log、perf_calls.jsonl、failures.jsonl/json、gpu_samples/summary、server metrics）；`A0_remaining44/`、`A1_remaining44/` 顶层合并 records.jsonl/json（44条/顺序按remaining44 manifest）、perf_calls.jsonl、failures、run_meta.json（含batches与GPU汇总）；进度/阶段日志 `remaining44_run_14186.log`、`progress_14186.json/.md`；A0/A1 16原产物保留。
- **完整分析产物（均在 `analysis/`）**：
  * 原有分析脚本更新输出：`summary_{16,remaining44,60}.json`、`per_image_{16,remaining44,60}.{csv,json}`、`per_image_all_phases.csv`、`turn_input_stats_{16,remaining44,60}.{csv,json}`、`paired_A0_to_A1_{16,remaining44,60}.json`、`paired_quality_changed_*.json`、`validation_integrity_A1_{16,remaining44,60}.json`、`validation_prompt_render_A1_*.json`、`cases_60.json`、`config_14185.json`、`summary_all_phases.json`。
  * §14.186 增强分析：`full60_summary.json`（含全指标/breakdown/localization/dual_local/context/cost_decomposition/paired_changes）、`full16_summary.json`、`fullremaining44_summary.json`、`full60_breakdown.csv/json`、`full60_per_image.csv/json`、`full60_context_integrity.json`、`all_phases_summary_14186_16_remaining44_60.json`、`candidate_adoption_full60.csv/json`（全部候选含严格/旧adopted、GT overlap、discussion segments）、`candidate_explanation_review_60.csv/json`（strong-not-adopted与midlow候选+完整report/reasoning）、`localization_adoption_full60.csv/json`、`dual_local_fusion_full60.csv/json`、`pim_changes_60.csv/json`、`active_investigation_full60.csv/json`、`cost_full60.csv/json`、`label_changes_60.json/csv`、`label_changes_60_attribution.json/csv`（27条逐图归因+完整A0/A1答案/证据/候选）。
  * 脚本：`scripts/run_remaining44_14186.py`（批处理编排+阶段进度，运行中已验证）、`scripts/analyze_14186.py`（CPU离线全分析）、`scripts/workbench_14186.py`（HTML工作台）；`manifests/samples_remaining44_batch{1,2}.json`、`remaining44_batch_meta.json`。
- **HTML 审核工作台**：`sft_data/original_image_context_14185_20261223/workbench_14186.html` + `workbench_assets_14186/`（35个案例、169个缩略图资产，约3.5MB；自包含相对路径，浏览器直接打开）。选取标准：全部27个最终标签/正确性变化样本 + 显著定位变化（edited图bbox IoU差≥0.1或mask IoU差≥0.05或loc_hit/定位正确性变化，如columbia sub15、41587等）+ 全部15个PIM调用变化样本 + 重点案例（55762、026、024、0824、44747等）；每案例并排：A0/A1 原图+GT mask+Suspicious regions（蓝/红框）、GT 局部编辑掩码、TruFor 异常图（含artifact_layout标题/色条）、TruFor 可靠性图、PIM 响应图（未调用为占位），下方 A0/A1 最终裁决/正确性/order/turns/PIM触发/elapsed/token/bbox-mask IoU/hit/首裁、完整 report、完整 reasoning（可展开）、suspicious regions、候选表（来源/响应/可靠性/strong/GT class/IoU/严格采纳/排除标记）；支持按数据集、局部标签变化、PIM变化、重点案例筛选。工作台资源引用检查 210 src 全存在（0 missing）。
- **复现**：`python scripts/analyze_original_image_context_14185.py --exp sft_data/original_image_context_14185_20261223`；`python scripts/analyze_14186.py --exp ...`；`python scripts/workbench_14186.py --phase 60`。所有统计为CPU离线读取原始records/traces/manifests/GT masks；GT masks仅离线归因，历史trace/records未修改。

## 9. 最终8问回答

1. **完整60图是否确认原图和初始任务丢失问题已经解决？**
   是。A1 full60 281/281 attempt（含2次client内部重试）均保留63字符初始任务+原图count1，221/221 follow-up保留；0重复、0加载失败、0附件/evidence_id/visible_path错位、0跨会话/渲染/记录不一致（integrity/render校验0违规，trace/model_calls60/60一致）；60/60首轮prompt（44,755字符）和首轮输出与A0逐字一致，所有差异首次在call2；A0对照233/233 follow-up仍丢失任务与原图。§14.185工程修复在完整60稳定成立。
2. **16图观察到的局部检出下降是否在剩余44张中继续出现？**
   否。16图A0→A1 local正确7→6、TP4→2、F1 .571→.333；remaining44相反：overall36→37/44、local30→32/44、TP6→7、FP1→0、F1 .706→.824、IoU .462/.415→.498/.451；full60 local正确37→38/60（.6167→.6333）、overall49→50/60（.8167→.8333）、both33→36、FP3→2、overall abstain6→5。TP10→9、recall .556→.500、F1 .645→.621、IoU小幅下降（−.014/−.011）及AutoSplice数据集local .583→.333（编辑案例采信下降）仍存在，但总体/局部判对数和both均升，16图下降不具系统性、属样本/采纳波动。
3. **恢复原图后，模型对强候选、中低可靠性候选、自然结构和完整物体的判断分别发生了什么变化？**
   强候选：严格候选级onGT strong 7个，A0/A1均采纳6/7（85.71%）；唯一onGT strong未采纳41587 edited .877/.777两臂均未采纳，A1更明确用“自然车头/压缩纹理”否决并final Not tampered（强证据被自然解释否决未减少）。非编辑区strong误采纳A0 1/10(10%)→A1 1/11(9.09%)，836真图强候选FP两臂仍有；A1多1个PIM strong offGT未采纳；旧审计strong adopted10/9过计，严格7/7。中低可靠（TruFor response≥.75&rel<.60）候选25/17样本两臂一致，严格adopted2/25 both：onGT5个仅采纳016 edited c1 1个（67476/024 edited等仍过度弃权），offGT/非编辑区各采纳1个（A0 55762 offGT；A1 0824真图on编辑区外→FP）；A1对中低可靠候选的保守化在部分真图（de2be2cc、gecko等）改善Not tampered，但在eb70b946/3aac/SD14/Midjourney v7等变Uncertain，且在0824误升级Tampered。自然结构/水印：A1在whole_image_generated类local正确10→14/18，024/026 original水印正确排除→Not tampered，016/081 original水印强候选均正确不采纳；real_unedited local正确17/24→15/24（新保守/FP并存）。完整物体/周边环境：模型多数正确识别主体物体与场景（红熊猫/乐高积木/船舵/鸟类/植物/书架等），但0824把左侧窗栏热区错说成船舵中心金属/木纹并误判，026 edited被右下角水印区PIM overlap分散注意，63067错误称未测量，081水印解释与最终local不一致；说明原图可见性提升并不等于视觉/对象/采纳准确性。
4. **局部标签与实际定位是否同步改善？有多少样本原本只是标签正确、定位错误？**
   基本同步改善但伴随TP交换：A0 label_correct_loc_correct9、label_correct_loc_wrong **1**（55762 edited，bbox/mask IoU .0409/.0423，final Tampered但低特异/采纳offGT），adopted offGT1；A1 label_correct_loc_correct9、label_correct_loc_wrong **0**、adopted offGT0；loc_hit9 both；TP10→9。专家已定位未采纳6 both（名单交换：A1修正columbia sub15，但丢失026 edited）；专家未定位GT3 both（51724 edited、63067 edited、55762 edited，55762为95.8%全图mask caveat）。A1在remaining44将loc OK6→7、TP6→7；full60 TP略降但定位错误/offGT采纳清零，定位更克制同步。
5. **主动调查是否稳定增加？对 LAST CHECK 的依赖是否降低？**
   是，16/44/60三阶段同向：首次裁决前局部测量2→6/3→13/5→19；仅PROBE首裁14→10/41→31/55→41；首裁前主动补测calls0→4/1→11/1→15（全部TruFor，无主动PIM）；自主调用总计2→5/1→12/3→17；LAST CHECK反馈事件22→18/74→67/96→85、samples15→13/42→39/57→52、checks26→26/95→85/121→111、retest calls15→13/45→34/60→47、samples14→11/41→33/55→44（A1对LAST CHECK覆盖/局部结案依赖下降，candidate_exclusion事件略增24→31）；format retries/truncated4→1/4→1/8→2。PIM实际调用3→4/4→4/7→8（未在remaining44增加，A1均为LAST CHECK/自主复核，无主动PIM）。
6. **PIM 复核是否带来实际净收益，是否存在不同区域之间的错误否定？**
   未带来实际净正确收益；同会话first→final标签变化显示A0 PIM仅44747 edited +local（同区onGT确认）、columbia13 authentic −local（新PIM候选扰动）、Glide +overall/−local（PIM .838 offGT被采纳Tampered），净正确数0；A1 PIM 8例对正确数净0（836首裁Uncertain→最终Tampered仍local FP，PIM同区无响应未阻止TruFor强c1；eb70b946/columbia18新PIM候选导致真图local Uncertain；026 edited PIM/c2水印overlap干扰onGT c1；024 edited无改善；44747 authentic/0857无正收益；51724 authentic PIM非确认方向正确避免A0 FP但仍是Uncertain非正确）。A1-only PIM 8样本相对A0净local −4/overall0；A0-only PIM 7样本相对A1净local +4/overall0（因为A1未调PIM后更正确）。未见PIM非确认错误否定有效onGT TruFor证据的明确案例（51724方向正确、0824 A0非确认避免FP、836模型未否定仍采纳），但存在水印/offGT区域overlap干扰独立候选、PIM新强候选扰动真图、PIM额外回合成本无收益等问题，后续统一调查/融合应限制PIM在LAST CHECK/高疑点上的无差别触发并显式区分“同区不确认”与“不同区独立候选”。
7. **持续保留原图本身增加多少计算成本？完整系统实际吞吐量如何变化？**
   直接视觉：full60 investigation visual tokens 569,632→850,800（+281,168/+49.36%）；按首轮原图tokens×(A1 attempts−1)预测直接新增224,510 visual tokens（残差+56,658来自路径/证据图/重试）；原图首轮image tokens均值948.78/中位432（64–4,096）。总input tokens +161,322/+3.48%（因attempts293→281且非视觉文本token−119,846）；generated −11,805/−9.84%；synthesis input +936/+0.18%、gen −62/−0.47%。同order+turns17样本：input+4.12%、visual+43.11%、generated−9.59%、elapsed均值−4.74%；更严格同order+turns+attempts13样本：input+7.32%、visual+42.55%、generated+7.58%、elapsed均值122.97→134.47s（+9.35%）；即同路径下原图本身约+4–7% input、+9%耗时（视觉+43%），但系统整体因调用/生成减少实际elapsed −3.63%、wall −6.99%、吞吐 **83.63→89.92 records/h（+7.52%）**（remaining44吞吐84.89→93.49/h）；TTFT mean+8.38%反映视觉前缀，Prefix Cache investigation 81.81→82.97%；GPU peak memory max49,092.1MB不变、mean基本持平（−12.8MB）；无OOM。
8. **是否建议将 §14.185 工程修复合并到 main？哪些问题应留给后续统一调查状态、事实校验、提示词整理或 SFT？**
   **建议合并 §14.185 工程修复**（用户复核后；本轮未合并）：full60 281/281上下文100%正确、60/60首轮一致性、0违规/错误/OOM、overall+1/local+1/both+3/FP−1、吞吐+7.5%、主动调查与LAST CHECK依赖改善、严格候选采纳onGT strong率保持85.7%、定位错误/offGT采纳清零；16图局部退化未在44/60延续，无系统性质量退化。需诚实保留的caveat：local TP10→9、F1 .645→.621、IoU−.01、AutoSplice局部下降、0824新Real FP、41587强onGT被自然解释否决、63067 stale“未测量”陈述、081解释-动作不一致、PIM无净收益—这些不是上下文工程回归，而是模型采纳/视觉判断/PIM融合与控制器/提示/状态问题。应留给后续：①统一 investigation state/客观验证（P-05/P-16/P-17/P-18/P-19/P-20/P-21、FinalizationSnapshot、事实/状态校验常开；解决63067 stale、label consistency/LAST CHECK措辞额外轮次、Unmeasured语义）；②PIM路由/候选融合与证据采纳/反证/弃权校准（P-22/P-23/P-25，统一同区/不同区、水印/自然结构抑制对独立候选的外溢、避免真图强候选误报与onGT中低候选过度弃权）；③提示词整理/去冲突重复（P-08/P-09/P-10/P-11/PC-07，含未测量/未调用/失败语义、watermark/natural explanation规范）；④SFT/校准数据（采纳/反证/弃权/坐标/水印/真实底图与生成底图差异轨迹，严格独立hold-out）；⑤XY/YX坐标/服务/评测扩展（P-24、完整80/260/2000、DTD/CAT-Net），不在本轮范围。不得用控制器硬规则标签替代模型判断，不把上下文修复等同检测提升。

## 10. 范围声明与状态

- 未修改 §14.185 运行时/提示词/推理配置/专家/阈值/策略/控制器逻辑；只新增评测编排、离线分析脚本、工作台和文档。未合并 main；未开展 SFT/新数据集/88图或DTD等；历史 trace/records 未回写；`dataset/benchmark200_v2_preview.zip` 保持未跟踪未修改。
- 本轮产物将分阶段提交并 push 当前分支 `codex/fix-original-image-context`（不合并 main），等待用户复核。后续如需进一步扩样或调策略，建议先按 §9.8 的后续方向处理模型采纳/PIM/统一状态/客观验证。
