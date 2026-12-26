# 正式 Base 冻结说明（§14.199.11，2026-12-26）

本文件是现阶段的**统一正式 Base 口径**：快判 A3（§14.199.4 证据采纳/自主复核策略 + §14.199.9 通用工程修复）与深判 B2（统一工程环境 B0B2 + 独立 synthesis + §14.199.9 修复），专家池 PROBE / TruFor / PIM，模型 `Qwen/Qwen3-VL-8B-Instruct` Base `0c351dd0`，无 LoRA、不启用 Thinking。**本轮保持 §14.199.9 运行时代码与配置不变**；不新增校验规则、不改提示词、不调整鉴伪策略、不启动 2000 图准备/评测与 SFT。

## 1. 提交、分支与冻结关系

| 项目 | 值 |
|---|---|
| 正式 Base 运行时提交 | `ff2f5370ac2ad5d6578c57b26a3ab24f2b9eb15e`（`codex/controller-objective-validation-fix`，§14.199.9 完成提交；运行时/提示词/阈值/策略自该提交起冻结） |
| 实验分支最终提交（§14.199.10） | `1cf27d9b00f73009ebaecfb67d5f68bf18a91886`（分支 `codex/controller-objective-validation-fix`，已推送远端） |
| `main` 合并提交（§14.199.11） | `4c3b64faacdb228963dfb6b802eea6a866311fd0`（`git merge --no-ff`，父提交：`d991553b86df798d57796b50f7a2f5aa2f765f0c` 本地 main、`1cf27d9b00f73009ebaecfb67d5f68bf18a91886` 实验分支） |
| 合并前最新 `origin/main` | `e2ee3d4f8107c8e69ef24d762b543c0e2eb428bd`（tag `baseline-14.196`）；本地 `main` 为 `d991553b`，仅比 origin/main 多一个历史 operation log 文档补记提交（未含代码改动） |
| 实验分支/历史 | `codex/controller-objective-validation-fix` 与全部历史分支、实验产物、缓存、数据集保留，不删除；未创建 PR |

- 默认运行方式仍为**原始串行**（`default_serial`，runtime=`baseline`，concurrency=1，release_mode=per_sample，batch_window_ms=15，无 image/preprocess cache）；正式批量评测沿用 §14.199.7 冻结加速配置：fast `fast_batch_c6`、deep `vllm_http c4 + Prefix Cache + batch-invariant`。
- §14.199.10 真实回归只读复用 §14.199.7 标准化输入与专家缓存；结果目录 `sft_data/final_base_freeze_14199_10_20261226/`，报告 `REPORT_14199_10.md`。

## 2. 模型与推理环境

| 项目 | 冻结值 |
|---|---|
| MLLM | `Qwen/Qwen3-VL-8B-Instruct`，revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`；snapshot `/root/autodl-tmp/models/Qwen3-VL-8B-Instruct/snapshots/0c351dd01ed87e9c1b53cbc748cba10e6187ff3b` |
| 权重形态/解码 | Base 权重，**无 LoRA**；**不启用 Thinking**；BF16 greedy（`temperature=0.0, do_sample=False`，vLLM seed=0） |
| 推理后端（默认串行） | 项目默认 `baseline` / `default_serial`（c1，逐样本释放，不启用批量加速） |
| Fast 批量评测 | `scripts/run_fast_batch_c6.py` → `scripts/run_perf_14156.py`，profile `fast_batch_c6`：`shared_batch`，concurrency=6，max_batch=6，batch_window_ms=500，memory_profile=auto，length_similarity_ratio=2.0，image/preprocess cache on，release_mode=none；`mllm.qwen3_client.Qwen3VLClient`；单轮调查 `max_new_tokens=1024` |
| Deep 批量评测 | `scripts/run_vllm_14160.py --mode deep --runtime vllm_http --concurrency 4`；vLLM `0.35.0`（`/root/autodl-tmp/vllm_env_14164/bin/vllm`），served-model-name=`qwen3-vl-8b`，`max_model_len=65536`，`gpu_memory_utilization=0.78`，`max_num_seqs=4`，`max_num_batched_tokens=8192`，`limit_images=16`，`mm_processor_cache_gb=4.0`，`seed=0`，`enable_prefix_caching=True`，`batch_invariant=True`，`attention_backend=FLASH_ATTN`；启动附 `--generation-config vllm --enable-prompt-tokens-details --disable-log-requests`；调查单轮 `max_new_tokens=2048`，独立 synthesis `max_new_tokens=1024` |
| 运行验证 | CPU-only 全量测试 2411 passed / 6 skipped / 2 warnings（无新增真实失败）；§14.199.10 三组 40/40 记录完整、0 failures、协议/预算/BG-01 核对通过；快/深隔离通过（详见 `env audit`/`consistency_verification_14199_10.json`） |

## 3. 专家池、版本与阈值

| 专家 | 版本/来源与权重校验 | 运行阈值/上限（冻结） |
|---|---|---|
| PROBE-DINOv2 | ModelScope `shuinishaojiu/PROBE-AIGI-Detection`，`DINOv2_best_model_step_34999.pth`（ICML 2026/arXiv 2605.24906）；backbone `facebook/dinov2-with-registers-large`；权重 SHA-256 `c8caa9bad54c029e4d22e1909c4673e46a239d8419a986e0ab461d423a450156`；pad 至 336、336² 非重叠滑窗、逐窗 logit 均值→sigmoid；无局部定位 | 整图 AI 生成倾向原始分数；诊断阈值 `0.5`；模型可见五档：`[0,.2)` 大幅减弱 / `[.2,.4)` 减弱 / `[.4,.6)` 接近阈值 / `[.6,.8)` 增强 / `[.8,1]` 大幅增强；未校准概率不能直接当 Real/Fake 标签 |
| TruFor | CVPR 2023 GRIP-UNINA，权重 `trufor.pth.tar`（Epoch 81；`trufor_ph3`，recipe `trufor-v1`），SHA-256 `ac1d90e329a72e0d66e8665e123a19e94bfae3209c3ef8a4f9ca3b91578c7844`；输出图级 manipulation anomaly score + 像素异常 map + 同区可靠性 conf | 图级诊断阈值 `0.5`；高响应像素阈值 `0.5`；强候选 = 自有区域平均响应 `>=0.75` 且同区可靠性 `>=0.60`；候选 strong_candidate/strength_basis 由控制器预计算，模型不得自造阈值 |
| PIM | ChenqiKONG/PIM，权重 `/root/autodl-tmp/third_party/pim/weights/ckpt.pth`，recipe `pim-v1`，SHA-256 `ee57e86d542f85552f628207c5a3ebc6c723aba30d693d68551ac7bf0a5b6882`；仅输出局部响应概率 map，无图级分数、无可靠性图 | 热图高响应阈值 `0.5`；强候选 = 自有区域平均响应 `>=0.90`（无可靠性条件）；PIM 无图级分数不等于无局部证据 |
| 专家调用缓存 | `EXP7/expert_cache/{trufor_raw,pim_raw}` + `EXP7/expert_measurements/probe_cache.json`；按图像 SHA-256 + recipe version + 阈值哈希键；260/260 有效缓存；本轮 100% 命中且未跑新专家推理 | PIM 缓存命中遥测 `cached=False` 误标为已知遗留（KNOWN_ISSUES #7/KI-14199-7-01），分析侧以实际缓存文件/时序核验为命中 |

专家池固定为 `probe, trufor, pim`；不接入 CAT-Net 等额外专家。

## 4. 快判 A3 与深判 B2：调用、结案与开关

| 维度 | 快判 A3（正式 Base fast） | 深判 B2（正式 Base deep） |
|---|---|---|
| 策略来源 | §14.199.4 A3 快判（证据采纳/自主复核）；当前 fast 运行时 + §14.199.9 通用工程修复 | 统一工程环境 B0B2（§14.199.7 证明 B0≡B2）+ 独立 synthesis + §14.199.9 工程修复 |
| 任务输出 | 单一总体 `verdict`（Real/Fake/Uncertain）+ `report`；不要求局部结论（`local_state=not_applicable`）；不运行 synthesis（report 由模型直接给出） | 联合结构：`verdict` + `local_manipulation` + `suspicious_regions` + `certainty` + `primary_evidence` + `report`；结案后独立 synthesis 模型仅解释、不改结论；`report` 原文保护 |
| 调用逻辑 | 工具箱 PROBE/TruFor/PIM；首调历史上主要 PROBE；模型自主决定补测或结案；无 LAST CHECK 强制复核；无 candidate_exclusion | 工具箱 PROBE/TruFor/PIM；首调由模型决定（代表样本实测全为 PROBE）；LAST CHECK 对闭合/局部覆盖/候选排除/一致性进行复核，允许时模型可补测或重写；启用候选排除（原图中具体水印/logo/文字/结构可解释热区时可见） |
| FIRST LOOK | `first_look=False`，`fast_first_look=False`，`fast_real_guard=False` | `first_look=False`；`fast_real_guard=False`（fast-only 字段不适用） |
| LAST CHECK | `last_check=False`（关闭） | `last_check=True`（开启，受预算与动作权限约束） |
| candidate_exclusion | `False`（关闭） | `True`（开启） |
| 客观校验/标签一致性/报告保护 | 同样启用 `validation_pipeline` objective_facts、certainty/schema 校验（如适用）、标签一致性、报告逐字保护、纠正候选重验证 | 同左；`certainty` 仅 Real/Fake 可用，Uncertain 必须 null；局部 Tampered→总体必须 Fake |
| 模型轮次预算 | `MAX_MODEL_TURNS=6` 正常轮 | `MAX_MODEL_TURNS=6` 正常轮 |
| 专家调用预算 | `MAX_EXPERT_CALLS=5` 硬上限（同会话全部专家合计；重复/缓存/未执行按实际规则计） | 同左 `MAX_EXPERT_CALLS=5` |
| 格式重试/截断 | 每模型调用 client `max_retries=2`（最多 2 次纠正重生成，即最多 3 次尝试）；结构化缺闭合标签可 repair；截断/重试/重复退化均记录，可导致系统失败 | 同左；另有 `format_retries`/`truncated_calls`/`repeated_action_turns` 遥测 |
| 额外结案权限 | 正常轮耗尽后按既有 `extra_final_only` 规则（仅客观/标签校验未过且可修正时，1 次仅重写裁决/报告、不得调用工具、再次校验）；预算/无进展/冲突可触发强制结案轮，计入 `forced_conclusion_turns`；工具调用在强制/仅重写轮禁止 | 同左；LAST CHECK/反馈权限由 `_effective_retest_permission`/`_review_protocol_footer` 单一来源派生，normal 可补测或合法重写，rewrite-only/budget/forced/extra-final 禁止工具；本轮 40 条 extra-final 1、forced 0、预算耗尽 0 |

## 5. 提示词、初始任务与 synthesis 实际哈希

运行时实际哈希（与 §14.199.7 `prompt_hashes.json` 一致；`environment_audit_14199_10.json` 逐项核验 `all_match_14199_7=true`）：

| 模式 | system prompt（sha16 / sha256） | initial task / initial message（sha16 / sha256） | synthesis（sha16 / sha256） |
|---|---|---|---|
| A3 fast | `de043e128315ba4f` / `de043e128315ba4fc7a6473993292eeec3429d2e750032a50ba56d828b35d708`（25,223 chars） | task `f7b9b5c6a3fba61b` / `f7b9b5c6a3fba61b01438697685f47873e0472a76ac35569d2ae0b7aa76dfb9d`；message `abeb321d96b5d2b9` / `abeb321d96b5d2b99011eeb28243e8c8bbe7168dbf0d9400ebb6b6b0e4311a17` | `aad42ae1eeb5f3dd` / `aad42ae1eeb5f3ddc56884dbfaa8891c7b56f6b53107fe99503a18c73b931a72`（fast 不调用 synthesis） |
| B2 deep（B0B2 shared） | `21814714f746a70f` / `21814714f746a70f34dca934b07c1e2a1b2c5ff0091d43a4c39cf425bc0e96e9`（45,721 chars） | task `0b467349a8676bec` / `0b467349a8676bec1a10fb3d71184ed4d3ef0146710d6f1a292dfd243fb68b38`；message `a5ea475da695c1f0` / `a5ea475da695c1f0aba96bd318798edd0837958e4b6dc902e0ea68cb1ff42fd1` | `aad42ae1eeb5f3dd` / `aad42ae1eeb5f3ddc56884dbfaa8891c7b56f6b53107fe99503a18c73b931a72`（1,865 chars） |

## 6. 标准输入、JPEG-q95、尺寸、缓存与匿名规范

- **标准输入**：所有模型与专家复用 `dataset/eval260_standardized/images/<sample_id>.jpg`（260 图/13 批×20；`samples_260_anonymous.json` sha256 `5fe3906a…` 对应 inputs）。**sample_id = JPEG 字节 SHA-256 前 20 位**。
- **尺寸/编码**：长边 ≤ 2048，总像素 ≤ 2,359,296（2048×1152）；仅等比缩小、不放大、不裁剪、不拉伸；原图 LANCZOS，掩码 NEAREST 同步缩放并保持二值；超限原图仅从原始来源读取后**一次性 JPEG quality=95、subsampling=2** 编码（不二次压缩 eval260 JPEG）；未超限图（260 中 219 张）复用原 JPEG 字节；共 41 张从原始来源重编码。
- **匿名输入**：模型输入清单仅 `sample_id/path/batch/order`，`label=null`；真值/数据集标签离线保存于 `EXP7/manifests/offline_truth_14199_7.json` 按 sample_id 管理；不向模型暴露真值或数据集名。
- **缓存**：专家结果缓存（trufor_raw/pim_raw/probe_cache）按图像哈希+recipe 版本键固化；fast 开启 image/preprocess cache（batch_window500ms/max_batch6）；deep 开启 vLLM Prefix Cache、batch-invariant、`mm_processor_cache_gb=4.0`。历史缓存与数据集目录保留不清理。

## 7. 指标计算口径（§14.199.8 修正后）

使用 `scripts/eval_metrics_confusion_14199_8.py`（§14.199.8 修复并 15 项单测交叉校验），禁止再用历史互换分母公式：
- 总体按 truth Real/Fake × pred Real/Fake/Uncertain/SYSTEM_FAILURE 混淆矩阵计算；**formal** 仅验收通过裁决计正确，**raw** 保留模型提交合法 verdict（含之后被拒者）。
- `Real Precision = real_tp / (real_tp + fake_fn_as_real)`；`Fake Precision = fake_tp / (fake_tp + real_fn_as_fake)`；`Recall = TP / 全部真值数`（Uncertain、SYSTEM_FAILURE 均留在分母）；F1 由未四舍五入 P/R 计算；`valid_answer_accuracy = correct / (accepted non-abstain answers)`；主动弃权 = 验收通过的 Uncertain；系统失败（SF）= 校验失败/无合法最终裁决（formal 计 SYSTEM_FAILURE）。
- 深判局部：truth Tampered/Not tampered vs pred Tampered/Not tampered/Uncertain/SYSTEM_FAILURE；局部 TP/FP/FN/TN、P/R/F1（P=TP/(TP+FP)、R=TP/(TP+FN)、F1 未舍入）；局部 FN 拆分为显式 Not tampered / Uncertain / SYSTEM_FAILURE；局部弃权=局部 Uncertain 计数。fast 无局部判断，不计算局部指标。
- 定位：分母为 edited 且有真值 mask 的样本；无预测/拒答/SF 计 IoU=0；报告 hit 率与 bbox/mask IoU 均值（目标框与真值区域）。
- 成本/工程：专家调用总数/均值/PIM 调用、LAST CHECK 触发/检查/重测、纠错事件与尝试/采纳会话、格式重试/截断/协议违规/强制结案/预算耗尽/extra-final、token 输入/生成、单条与批次 VRAM 峰值、墙钟/服务启动、synthesis 完成、BG-01 stale notes。
- 历史数字保留原产物：§14.199.8 只修正 §14.199.7 双类 Precision/F1 展示与派生（1274 单元），不覆盖旧文件；本节所列 260 成绩均为 §14.199.8 修正口径重算的**历史 §14.199.7 运行**成绩。

## 8. 历史 260 图成绩（§14.199.8 修正口径；非本次修复后重跑）

> 来源：`sft_data/eval260_version_selection_14199_8_20261226/REPORT_14199_8.md`；正式 `primary250`（排除12 SFT同源+1近重复共13条后为隔离237，CORD10仅观察集无真值）。**这是 §14.199.9 工程修复之前的历史运行成绩，不使用离线回放或小样本推算改写为新的 260 正式成绩。**

| 组（full250） | formal 正确/Acc | raw 正确/Acc | formal wrong/弃权/SF | Real P/R/F1 | Fake P/R/F1 |
|---|---:|---:|---:|---|---|
| A1 fast（历史） | 168/250 (67.20%) | 169/250 (67.60%) | 75/6/1 | .4789/.9714/.6415 | .9901/.5556/.7117 |
| **A3 fast（正式 fast）** | **174/250 (69.60%)** | 174/250 (69.60%) | 67/9/0 | .5076/.9571/.6634 | .9817/.5944/.7405 |
| **B0B2 deep（正式 deep）** | **165/250 (66.00%)** | 171/250 (68.40%) | 64/13/8 | .5042/.8571/.6349 | .9545/.5833/.7241 |

- 隔离237：A1 156/237 (65.82%)、A3 164/237 (69.20%)、B0B2 156/237 (65.82%)。CORD10 为观察集（A1 raw Fake4/Real6；A3 Fake8/Real2；B0/B2 Fake5/Real5），无真值不计 accuracy。
- **B0B2/B2 历史局部（full250 formal）**：TP37 / FP11 / FN93（显式 Not tampered 53、Uncertain 35、SYSTEM_FAILURE 5）/ TN77；局部 P .7708 / R .2846 / F1 .4157 / Acc 45.60%；局部弃权64、局部SF8；定位 hit 32/130 (24.62%)、bbox IoU .180、mask IoU .169（raw hit 33/130=25.38%，.184/.173）。
- 历史单专家参考：PROBE 154/250（threshold .5，P/R/F1 .4207/.9857/.5897；Fake P/F1 .9884/.6391）；TruFor 局部 P .8500/R .3923/F1 .5368；PIM map≥.5 仅诊断（未编辑 FP 90.83%）。
- 历史风险（修复前）：B0B2 8 条系统失败、局部过度弃权/采纳不稳、LAST CHECK/校验误拒等见 §14.199.8/§14.199.9；§14.199.9 已修复 01–05，06及模型/专家局限仍在 KNOWN_ISSUES。

## 9. §14.199.10 小样本真实回归成绩（修复后真实运行；独立口径，不是 260 成绩）

> 来源：`sft_data/final_base_freeze_14199_10_20261226/REPORT_14199_10.md`；40 个全新真实 MLLM 会话（§14.199.7 同输入/缓存/模型/推理配置），三组**分开报告**；不合并、不将专项或离线回放冒充 260/2000 正式指标。

| 集合 | N | formal 正确/Acc | wrong/弃权/SF | Real P/R/F1 | Fake P/R/F1 | 局部结果（深判） |
|---|---:|---:|---:|---|---|---|
| §14.199.10 Stage1 原8条深判SF专项（B2） | 8 | 6/8 (75.00%)；valid 6/7=85.71% | 1/0/1 | .6667/.6667/.6667 | 1.0000/.8000/.8889 | TP2/FP0/FN3/TN0；P1.0/R.4/F1 .5714；局部弃权3/SF1；定位 hit2/5=.40，bbox .284/mask .262 |
| §14.199.10 Stage2 16快代表（A3） | 16 | 10/16 (62.50%)；valid 10/15=66.67% | 5/1/0 | .4286/.7500/.5455 | .8750/.5833/.7000 | —（fast 无局部） |
| §14.199.10 Stage2 16深代表（B2） | 16 | 9/16 (56.25%)；valid 9/14=64.29% | 5/2/0 | .4286/.7500/.5455 | .8571/.5000/.6316 | TP4/FP0/FN4/TN5；P1.0/R.5/F1 .6667；局部弃权5/SF0；定位 hit4/8=.50，bbox .356/mask .332 |
| 历史子集对照（同16快，§14.199.7 A3） | 16 | 8/16 (50.00%) | 6/2/0 | .3750/.7500/.5000 | .8333/.4167/.5556 | — |
| 历史子集对照（同16深，§14.199.7 B0B2） | 16 | 8/16 (50.00%) | 5/3/0 | .3333/.5000/.4000 | .8571/.5000/.6316 | TP4/FP0/FN4/TN4；P1.0/R.5/F1 .6667；局部弃权6/SF0 |
| 历史子集对照（原8专项，§14.199.7 B0B2） | 8 | 0/8（8 SF） | 0/0/8 | — | — | TP0/FP0/FN5/TN0；局部弃权0/SF8 |

- 工程摘要：三组 0 新增真实测试失败、0 协议违规、0 重复/无效/不可用/失败工具调用、0 强制结案、0 预算耗尽、40/40 报告逐字保护、BG-01 stale 0；仅 3f2d 1 次格式重试+1 截断（与历史一致，重试后接受）；extra-final 仅 1（379ce，普通轮耗尽后合法重写报告，pass_after_correction）；PIM 调用 2/0/8 全部真实缓存命中（遥测误标 false 共10次，KNOWN #7）。
- 关键结论：Stage1 6/8 正确（cd2c 保留、e292 权限一致后补测成功、6536/aa470 reasoning 定位后接受）；310b 模型 raw 标签正确但语言边界改动仍含错误不等式→SF（`correction_evidence_reference_failed`），非工程回归；67b9/3f2d/b82d 为模型错误/弃权（无 SF/误拒，KI-06 暂缓）。16快 +2 correct、16深 +1 correct，均无正确性回退、无新增 SF；16深 a0f2 改善、局部 TN+1，PIM 10→8、input tokens -8%；不要求 8 条全恢复，不证明 260 精度提升。
- 01–05 真实验证：`fabricated_expert_result` 0 次、`fabricated_value` 0 次；`misattributed_field` 仅 1 次真阳性并修正；定位反馈在 6536/aa470/b82d/379ce 生效；权限一致 `permission_refusals=0`、互斥动作句 0；06 未改保留。

## 10. 已知局限与后续方向（本轮只登记，不修补、不扩大控制器职责）

统一见 `KNOWN_ISSUES.md` §14.199.10/11（保留历史编号 KI-14199-7-01～04、KI-14199.8-01～06、CG-01、BG-01）。当前暂缓总清单（不再修补）：
1. 未调用专家结果自然语言边界漏检（如未调用 PIM 却称“PIM 本次已检测到局部异常。”/“PIM 仅返回热图，本次已检测到局部异常。”）及 310b 式引用/自我更正数值边界。
2. KI-14199.8-06 单专家强候选与局部 Uncertain 复核范围（函数 SHA 未变 `99d0ee54…6c6d`）；本轮 67b9 无 LAST CHECK、3f2d/b82d 等受此影响。
3. CG-01 快判弃权未明确点名工具复核条件（fast LAST CHECK 关闭、PIM 0 调用）。
4. 深判过度弃权/局部强证据未采纳/弱证据过度采纳（模型/策略层面，如 9cf/379ce/f87b 局部弃权、57961/f64a 未采纳、f68a/8e9b 弃权）。
5. 首调依赖 PROBE / PIM 主动复核不足 / LAST CHECK 依赖（本轮 40/40 首调 PROBE；deep PIM 8/16）。
6. 人脸/文档/复杂生成式局部编辑专家能力限制（67b9/3f2d/3ba/f64a/4749/57961/40d2 等保留）。
7. PIM 缓存命中遥测不完整（KI-14199-7-01；本轮 10 次真实命中遥测误标 false，分析已用实测核验）。
8. 自然语言校验规则复杂度与自动审核/独立人工审核区别（自动 pass 不等同人工审核；后续评测报告保留双轨标记）。
9. 其他有效历史遗留：KI-14199-7-02 深判局部/闭合能力（历史 260 局部 F1 .4157、定位 .2462 等）、KI-14199-7-03 快判首调PROBE/PIM0、KI-14199-7-04 A3/A1 权衡及历史 BG-01/CG-01/语言边界记录，不删不重编号。

**后续方向（不在本轮执行）**：以本冻结 Base（运行时 `ff2f5370` / main 合并 `4c3b64fa`）为基础，按用户指示后续开展 2000 图数据准备与正式评测；保持自动校验与独立人工审核分离、如实分口径报告（260历史成绩与小样本真实回归成绩不混用），不自动启动新策略修复、2000图评测或 SFT；先完成本轮 Base 冻结交付并停止。
