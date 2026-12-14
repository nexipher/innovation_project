# §14.133 快判匿名证据路径修复及原 60 图回归分析报告

- 日期：2026-12-14
- 分支：`codex/fast-anonymous-evidence`（从 `origin/main` / `4c6fb46b` 创建；运行时代码提交 `27a5afff`）
- 目标：将 §14.129 的匿名证据路径机制扩展到 fast 模式，保持 fast 策略/提示/证据内容/裁剪/结案策略与 §14.84 legacy 完全不变；运行原 60 图五数据集 JPEG-q95 两批各 30 图回归，与 §14.111 历史 legacy 快判对照。
- 历史基线：`origin/exp/base-eval-20261208` 提交 `cbb2524b`，目录 `sft_data/base_compare60_20261208/autonomous_fast_legacy/batch{1,2}/`（`candidate_exclusion=false`，**不是** `autonomous_fast_legacy_ceon`）。
- 本轮范围限制：未改 fast 策略/提示；未改 deep controller 或复核权限；未跑 200 图；未做合成/SFT/其他策略实验；未合并 main。

## 1. 代码修改与配置核对

### 1.1 路径匿名化实现（仅路径处理）

- `state_machine/evidence_tokenizer.py`：新增 `_visible_artifacts_with_map(token, artifacts)`，复用 `visible_artifact_paths()` / `visible_artifact_names()` 的 `evidence/E-<hex>/{role}.png` 允许角色名；合并已有 `artifact_display_map` 并追加 `{actual, visible}` 映射后写回内部 token；本地能力分支与通用分支均无条件调用（原仅 deep 匿名，fast 直接返回原始路径）。
- `state_machine/controller.py`：移除 `artifact_display_map` 创建时的 `request_mode == "deep"` 限定，fast/deep 的内部 evidence token 均记录所有 `artifact_rels` 的 actual→visible 映射。
- 保持不变：`evidence_id`、图像顺序、`artifact_layout` 语义、证据类型、实际图片加载仍使用内部真实 `artifact_rels`；fast/deep 提示词、证据内容、裁剪区域、结案与偏好策略均未改。
- 可见路径格式：`evidence/E-<hex>/<role>.png`，`role` 限定为 `original_crop`、`anomaly_map`、`reliability_map`、`region`、`artifact` 及重名后缀 `_2` 等，不含 sample ID、原始文件名、生成器/数据集名、类别词或会话时间戳。

### 1.2 测试

- 新增 `tests/test_fast_anonymous_evidence.py` 3 项：
  1. fast/deep 对同一组含 session、edited/midjourney/authentic 的实际路径生成完全一致的匿名路径，内部 `visual_artifacts` 不变，`artifact_display_map` 精确记录。
  2. fast 脚本化流程中裁剪参数、实际保存图像、`raw_metric`/分数/测量/candidate_regions 与证据 JSON 内容不变；模型可见路径仅匿名路径；trace 中实际图片路径保留。
  3. fast/deep 共享 token 时 fast 不出现 `own_evidence`、deep 出现，候选合同保持双模式隔离；两者路径均匿名且分数/artifact_meaning 不变。
- 既有测试更新：`tests/test_deepbase_integration.py` 对 fast 可见 artifact 的断言由完整路径改为匿名路径，映射仍保留。
- 定向回归：`tests/test_fast_anonymous_evidence.py`、`tests/test_deepbase_integration.py`、`tests/test_legacy_fast_policy.py` 共 9 passed；`test_evidence_pack.py`、`test_evidence_tokenizer.py`、`test_request_mode_prompt.py`、`test_shared_first_look_last_check.py`、`test_fast_real_guard.py`、`test_local_evidence_review.py`、`test_dual_expert_loop.py` 共 126 passed。全量测试结果见文末（以及 `claude_operation_log.md`）。

### 1.3 快判配置核对（实际运行）

两批 `run_meta.json` 与 `sft_data/fast_anonymous_14133_20261214/run_config.json` 一致：

| 项目 | 值 |
|---|---|
| 模型 | `Qwen/Qwen3-VL-8B-Instruct` @ `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b` |
| 精度/解码/模式 | BF16 / greedy (`temperature=0.0`, `do_sample=false`) / non-thinking |
| `max_new_tokens` | 1024 |
| 工具池 | `probe`, `trufor`, `pim`（PROBE/TruFor/PIM pooled，自主调用） |
| 请求模式 | `fast` |
| `first_look` / `fast_first_look` | false / false |
| `fast_real_guard` | false |
| `last_check` | false |
| `candidate_exclusion` | false |
| fast prompt | **27,754 chars / sha16 `7d4bfa117fab7a84`**（与 §14.111/§14.84 一致） |
| 模型快照 | `local_files_only=true`，4 shards，index sha256 `520b2e05079402e9` |
| 专家缓存 | `/root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache`（`trufor_raw` / `pim_raw` 复用） |

## 2. 运行与产物

- 样本清单：原 §14.111 历史 manifests 精确提取并复制到运行目录：`samples_batch1.json`（sha256 `6fb7bf68...`）、`samples_batch2.json`（sha256 `7cc34b30...`）、合并 `samples_60.json`（sha256 `654ceec0...`）；顺序与历史完全一致，共 60 图（24 Real / 36 Fake；按四类别 24 real_photo、18 pure_ai、12 real_base_edit、6 ai_base_edit）。
- batch1：2026-12-14 20:57:03–21:10:03，30/30 完成，0 failures，86 model attempts / 7 format retries / 0 truncation，15,548 generated tokens，记录总耗时 773.9 s，峰值显存 26.48 GB。
- batch2：2026-12-14 21:10:26–21:26:40，30/30 完成，0 failures，102 model attempts / 6 format retries / 1 truncation，19,939 generated tokens，记录总耗时 967.6 s，峰值显存 25.26 GB。
- 合计：**60/60 完成，0 runtime failures**。
- 产物目录 `sft_data/fast_anonymous_14133_20261214/`：
  - `run_config.json`、`samples*.json`、`batch{1,2}/{records.json,records.jsonl,failures.json,traces/,run_meta.json}`、`batch{1,2}.log`
  - `analysis/summary.json`：总指标/分类/数据集/调用行为/横向对照/路径审计/changes 汇总
  - `analysis/per_image.{json,csv,md}`：60 图逐图对照表
  - `analysis/changes.{json,csv,md}`：10 张变化样本及第一分歧检查
  - `analysis/path_audit_{old,new,fixed_14_110,14129}.json`：实际模型输入路径审计
  - `analysis/model_inputs/batch{1,2}_model_inputs.jsonl`：逐次 `model_calls` 的 `prompt_text`、sha256、raw output、images/input/generation stats（batch1 86 次、batch2 102 次）
  - 脚本：`scripts/run_fast_eval_14133.py`、`scripts/export_model_inputs_14133.py`、`scripts/analyze_14_133.py`

## 3. 新版快判完整成绩

### 3.1 总体（新旧对照）

| 指标 | 旧版 §14.111 legacy (`cbb2524b`) | 新版 §14.133 匿名路径 | 变化 |
|---|---:|---:|---:|
| 总体判对 | 52/60 (86.67%) | **53/60 (88.33%)** | +1 |
| 判错 | 6 | **5** | -1 |
| 弃权 Uncertain | 2 | **2** | 0（成员互换） |
| Real 判对 | 19/24 (79.17%) | **20/24 (83.33%)** | +1 |
| Real 误报为 Fake（真图 FP） | 4/24 (16.67%) | **3/24 (12.50%)** | -1 |
| Real 弃权 | 1/24 | **1/24** | 0 |
| Fake 检出为 Fake | 33/36 (91.67%) | **33/36 (91.67%)** | 0 |
| Fake 漏检（未检出 Fake） | 3/36 | **3/36** | 0 |
| — 其中 Fake→Real | 2 | **2** | 0 |
| — 其中 Fake→Uncertain | 1 | **1** | 0 |
| 整图含 AI 生成样本检出 Fake | 23/24 | **23/24** | 0 |

新版错误/弃权成员：
- Real FP（3）：`mnw__Real__DIV2K_valid_HR__0857__q95`、`autosplice__44747__authentic`、`autosplice__67476__authentic`；旧版还有 `genimage__Real__eb70b946-...`，新版已改判 Real 判对。
- Fake 漏检（3）：`autosplice__41587__edited`（Uncertain 弃权）、`columbia__canong3_canonxt_sub_15__edited`（Real）、`eb_gen_016_letter_style_real__original`（Real）；与旧版漏检集合相同，但 `41587 edited` 从旧版 Real 变为 Uncertain，`eb_gen_016 original` 从旧版 Uncertain 变为 Real。
- 弃权（2）：`autosplice__51724__authentic`（Real 真图，旧版判对→新版 Uncertain）、`autosplice__41587__edited`（Fake；旧版 Real、新版 Uncertain）。旧版弃权为 `MNW 0879`（Real，新版已判对）与 `eb_gen_016 original`（Fake，新版误判 Real）。

### 3.2 四类别

| 类别 | 样本数 | 旧版判对 | 新版判对 | 新版判 Fake | 新版判 Real | 新版弃权 |
|---|---:|---:|---:|---:|---:|---:|
| 真实照片 real_photo | 24 | 19 (79.17%) | **20 (83.33%)** | 3（FP） | 20 | 1 |
| 纯 AI 生成 pure_ai | 18 | 17 (94.44%) | **17 (94.44%)** | 17 | 1 | 0 |
| 真实底图局部编辑 real_base_edit | 12 | 10 (83.33%) | **10 (83.33%)** | 10 | 1 | 1 |
| AI 生成底图局部编辑 ai_base_edit | 6 | 6 (100%) | **6 (100%)** | 6 | 0 | 0 |

说明：pure_ai 新版唯一错误是 `eb_gen_016 original` 判 Real（旧版为 Uncertain 弃权，均未判对）；real_base_edit 新版唯一未对是 `41587 edited` 弃权（旧版误判 Real）；ai_base_edit 全部正确；real_photo 净增 1 张正确（`eb70b946` 由 FP 修正，`0879` 由弃权修正，`51724 authentic` 由正确变弃权）。

### 3.3 五数据集 × 四类别（新版，括号内为旧版对照）

| 数据集 | 样本 | 新版判对 | 新版弃权 | 新版调用数 | 新版耗时 s | real_photo | pure_ai | real_base_edit | ai_base_edit |
|---|---:|---:|---:|---:|---:|---|---|---|---|
| GenImage | 12 | **12** (11) | 0 (0) | 21 (21) | 421.3 (350.6) | 6/6 (5/6) | 6/6 (6/6) | — | — |
| MNW | 12 | **11** (10) | 0 (1) | 17 (16) | 399.4 (240.2) | 5/6 (4/6，1 FP) | 6/6 (6/6) | — | — |
| AutoSplice | 12 | **8** (9) | 2 (0) | 17 (19) | 266.1 (204.4) | 3/6 (4/6；1 弃权/2 FP) | — | 5/6 (5/6；1 弃权) | — |
| Columbia | 12 | **11** (11) | 0 (0) | 22 (22) | 389.3 (266.1) | 6/6 (6/6) | — | 5/6 (5/6；1 FP) | — |
| EditBench | 12 | **11** (11) | 0 (1) | 15 (15) | 265.3 (181.0) | — | 5/6 (5/6；1 Real FP) | — | 6/6 (6/6) |

- 新版四类别细项（数据集）：
  - GenImage real_photo 6/6（旧 5/6，eb70b946 修正）；pure_ai 6/6（旧 6/6）。
  - MNW real_photo 5/6（旧 4/6；0879 修正为 Real，0857 仍 Fake FP）；pure_ai 6/6。
  - AutoSplice real_photo 3/6（旧 4/6；51724 authentic 判对→Uncertain 弃权，44747/67476 仍为真图 FP）；real_base_edit 5/6（旧 5/6；41587 edited 由 Real 误报→Uncertain 弃权，其余 5 个编辑判 Fake）。
  - Columbia real_photo 6/6（旧 6/6）；real_base_edit 5/6（旧 5/6；canonxt 15 edited 漏检 Real）。
  - EditBench pure_ai 5/6（旧 5/6；eb_gen_016 original 由 Uncertain 弃权→Real FP 误判）；ai_base_edit 6/6。

## 4. 自主调用行为（新版 vs 旧版）

| 指标 | 旧版 §14.111 | 新版 §14.133 | 说明 |
|---|---:|---:|---|
| 首调用工具分布 | probe 55 / trufor 2 / pim 3 | **probe 54 / trufor 3 / pim 3** | 旧版原始记录为 55/2/3；§14.111 文字记录 55/3/2 与原始 records 不一致，本表以原始 records 为准 |
| 实际每专家调用次数 | probe 55 / trufor 26 / pim 12（总 93） | **probe 54 / trufor 26 / pim 12（总 92）** | 总调用 -1 |
| 单/双/三专家调用分布 | 36 / 15 / 9 | **37 / 14 / 9** | 单专家 +1 |
| 单专家结案准确率 | 32/36 (88.89%) | **32/37 (86.49%)** | 新增单专家 `51724 authentic` 弃权错 |
| 单专家按工具 | probe 31/27；trufor 2/2；pim 3/3 | **probe 31/27；trufor 3/2；pim 3/3** | probe 单专家 Fake30/Uncertain1；trufor 单专家 Fake2/Uncertain1；pim 全 Fake |
| 一次调用即判对（单专家判对） | 32 | **32** | 无变化 |
| 仅 PROBE、无局部证据图（高 PROBE 直接关闭） | 31 张：判对 27、真图 FP 3；高≥0.5 n30（Fake 判对27）、高≥0.8 n22、低<0.5 n1 | **31 张：判对 27、真图 FP 3；高≥0.5 n30（Fake 判对27）、高≥0.8 n22、低<0.5 n1** | 统计完全一致，但成员变化：旧含 0879，新含 41587 edited |
| 低 PROBE（<0.5）后转局部复核 | 24 张：正确 20、真图 FP 1；probe>trufor 15、probe>trufor>pim 9；<0.2 n20 | **23 张：正确 21、真图 FP 0；probe>trufor 14、probe>trufor>pim 9；<0.2 n20** | 真实局部复核少 1 张，正确率提高；与路径并非因果（见 §7） |
| 局部专家优先（首调 TruFor/PIM） | 5 张：pim 3、trufor 2；Fake 正确 5、总体正确 5；局部证据直接判 Fake 5 | **6 张：trufor 3、pim 3；Fake 正确 5、总体正确 5；局部证据直接判 Fake 5** | 新增 `51724 authentic` 为 TruFor-only Uncertain 错（真图本应 Real） |
| 局部证据直接判 Fake（local-first 单调用 Fake） | 5 | **5** | 两版均 5 |

补充：旧版真图 FP 4 为 `eb70b946`、`0857`、`44747 authentic`、`67476 authentic`；新版 3 为后三张，`eb70b946` 已修正。低 PROBE 局部复核新旧集合变动：旧 `0879` 为仅 PROBE 低分弃权，新版变为 `probe>trufor` 并判对；新版 `41587 edited` 从旧 `probe>trufor` 提前结束为仅 PROBE 低分 Uncertain。

## 5. 成本、环境与历史差异

| 指标 | 旧版 §14.111 (`cbb2524b`) | 新版 §14.133 | 备注 |
|---|---:|---:|---|
| 专家调用总数 | 93（均 1.55） | **92（均 1.53）** | 新少 1 次 |
| 模型轮次（rules turns 记录） | 176（均 2.93） | **175（均 2.92）** | `model_turns_total` |
| 模型调用尝试（含格式重试 attempt） | 189（trace `metadata.model_calls`） | **188**（record `model_call_attempts`/trace 一致） | 旧 record 无此字段，从 trace 重建 |
| 格式重试 | 13（trace `attempt>0` 样本/trace 各 13；每样本 1 次） | **13**（7+6；13 样本） | 两版相同；旧 record 无字段，从 trace 重建 |
| 截断调用 | 未记录（历史 trace 无 generation_stats） | **1**（`mnw__Real__DIV2K_valid_HR__0824__q95` 第 2 轮 attempt 0 达到 1024 tokens、invalid，重试后合法，最终 Real 判对） | 旧截断总数不可得，不伪造 |
| 生成 tokens | 未记录（历史 trace 无 generation_stats） | **35,487**（batch1 15,548 + batch2 19,939） | 仅新版可审计 |
| 总耗时（逐样本 elapsed_s 求和） | 1242.3 s（均 20.71 s） | **1741.4 s（均 29.02 s）** | +499.1 s (+40.2%)；均时 +8.31 s |
| 批 wall time | batch1 559 s + batch2 696 s（含加载/间隔约 1255 s） | batch1 780 s + batch2 974 s（间隔 23 s，约 1777 s） | 记录总耗时不含进程/模型加载开销 |
| 峰值显存 | 未记录；plan §14.111 记录硬件 RTX 4090 49,140 MiB | **26.48 GB**（batch1）/ 25.26 GB（batch2） | 新版为 `torch.cuda.max_memory_allocated` |

### 5.1 实际推理环境与缓存

- 当前新版（两批 `run_meta.json` 记录）：NVIDIA GeForce RTX 4080 SUPER，32760 MiB；Python 3.12.3；Linux-5.15.0-25-generic x86_64 glibc2.35；torch 2.5.1+cu124；CUDA available 1 device；cuDNN 90100；transformers 5.14.0；Pillow 11.0.0；OpenCV 4.10.0；模型与专家缓存路径同 run_config；batch1 `peak_vram_gb=26.48`，batch2 `25.26`；运行代码 git `27a5afff`（hgf snapshot local files only）。
- 历史旧版：`cbb2524b` 的 `run_meta.json` 只记录模型/revision/request_mode/tools/开关/n/cache_dir，**未记录**软件版本、GPU 型号/显存、driver、torch/transformers；plan §14.111 记录当时硬件为 **RTX 4090 49,140 MiB**。两版使用同一模型 revision、同一 BF16/greedy/non-thinking/max_new_tokens=1024 配置、同一 baseline60 专家缓存目录和同一原始 60 图 manifests；历史旧版为 full-path 代码，新版为匿名路径代码。
- 因此新版与旧版的耗时差异（+40.2%）**不能归因于路径匿名化**：两版硬件型号/显存不同（RTX 4090 vs RTX 4080 SUPER），历史软件环境未知，且新版运行时间包含当前环境加载与推理数值差异；本轮未在同一硬件/环境重跑旧路径基线，无法精确拆分硬件/软件 vs 路径的耗时贡献。调用数/生成 token 主要由模型行为决定；新版 92 次调用略少于旧版 93 次。

## 6. 证据路径审计（实际 `prompt_text` 新旧对照）

审计脚本读取每条 trace 的 `metadata.model_calls[].prompt_text`，抽取所有 `.png/.jpg/.jpeg` 路径 token，检查匿名模式 `^evidence/E-[0-9a-f]{6,}/[a-z0-9_]+\.png$`、完整路径/session 时间戳、类别词（`authentic`/`spliced`/`original`/`edited`）、生成器/数据集词及 sample/dataset 提及。

| 检查项 | 旧版 §14.111 (`cbb2524b`) | 新版 §14.133 | 变化 |
|---|---:|---:|---:|
| 样本数 | 60 | 60 | — |
| 出现可见路径的样本 | 29/60 | **29/60** | 相同（31 张仅 PROBE，无局部证据图） |
| 路径出现次数（prompt_text 历史累计） | 85 | **85** | 相同（去重后每样本唯一路径合计 64，与 evidence tokens 投递 64 个 artifact 字段一致；重复来自历史回放） |
| 完整路径 / `traces/evidence/` 路径 | 29 样本 / **85 次** | **0 / 0** | 修复 |
| 含 session 时间戳 | 29 样本 / 85 次 | **0 / 0** | 修复 |
| 显式类别词路径（样本 / 次数） | **14 样本** / 85 次中的对应出现（`authentic` 6 Columbia、`spliced` 6 Columbia、`original`/`edited` 2 EditBench） | **14 样本** / 85 次中的对应出现（`authentic` 6 Columbia、`spliced` 6 Columbia、`original`/`edited` 2 EditBench） | — |
| 含生成器/数据集词路径（样本） | **14**（如 `canon/canong3`、`eb_gen`、Midjourney 等） | **14**（如 `canon/canong3`、`eb_gen`、Midjourney 等） | — |
| 全匿名路径样本 | 0/29 | **29/29** | 修复 |
| 匿名路径次数 | 0 | **85/85** | 修复 |
| 非匿名路径次数 | 85 | **0** | 修复 |
| prompt 提及 sample_id 或 dataset | 2 | **0** | 修复 |

- 直接审计结论：旧版 29 张有局部证据图的样本全部暴露完整 `traces/evidence/session_.../...png` 路径（85 次 prompt 出现），其中 14 张路径含明确类别词、14 张含生成器/数据集词，存在潜在标签/元数据泄露面；新版相同的 29 张、相同的 85 次路径位置全部为 `evidence/E-<hex>/<role>.png` 匿名路径，**0 处完整路径、0 处 session 时间戳、0 处类别词、0 处生成器/数据集词、0 次 sample/dataset 提及**。31 张仅 PROBE 的样本无局部图片路径，两版均未出现路径 token。
- 另以 `scripts/audit_14_129_paths.py` 审计 trace evidence token：batch1 30 样本 / 41 evidence tokens / 41 映射 / 25 条匿名路径 / 0 命中 / `ok=true`；batch2 30 / 51 / 51 / 39 / 0 / `ok=true`；总计 64 条去重 artifact 路径全部匿名、映射完整。
- 历史 200 图快判背景（此处不重审计）：历史记录 106 张出现完整路径、46 张含类别信息；本次 60 图实测确认 29/60、14/60 的同类暴露面，并在新版中消除。旧版审计保留于 `analysis/path_audit_old.json`，新版于 `analysis/path_audit_new.json`，累计结果于 `summary.json`。

## 7. 新旧逐图差异、第一分歧与归因审计

完整 60 图对照表见 `analysis/per_image.md`、`per_image.json`、`per_image.csv`；10 张变化样本明细（含旧/新报告与证据）见 `analysis/changes.md`、`changes.json`、`changes.csv`。

### 7.1 变化总览

- 变化样本：**10/60**；判决改变 **5**；工具路径改变 **8**；弃权状态改变 **4**；提前关闭 4；追加调用 4；相同专家证据但结论不同 **2**。
- 净成绩变化：+1 判对（`eb70b946` Fake→Real 修正 FP，`0879` Uncertain→Real 修正弃权；`51724 authentic` Real→Uncertain 损失 1 张正确）；Real FP 4→3；Fake 检出仍 33/36；弃权总数仍 2（成员互换）；调用 93→92。
- 分类：
  - **仅调用 PROBE、未接收局部证据图**：旧版 31 张、新版 31 张（统计均为判对27、真图FP3、高≥0.5 n30、高≥0.8 n22、低<0.5 n1）。变化样本中旧版仅 PROBE 的只有 `MNW 0879`（旧 Uncertain→新 probe>trufor Real 判对）；新版仅 PROBE 的只有 `AutoSplice 41587 edited`（旧 probe>trufor Real→新 probe Uncertain）；没有任何样本在新旧两版都仅 PROBE 却改变判决/路径。
  - **历史显式类别路径样本**（14 张）中变化 3 张：`columbia__canong3_canonxt_sub_15__authentic`（Real→Real，3→2 calls）、`columbia__canong3_kodakdcs330_sub_04__authentic`（Real→Real，2→3 calls）、`eb_gen_016_letter_style_real__original`（Uncertain→Real，均判错）。其余 11 张类别路径样本未变。
  - **历史无类别/生成器词路径样本**中变化 7 张：`41587 edited`、`51724 authentic`、`63067 authentic`、`9e373e39`、`e283dbf2`、`eb70b946`、`0879`。合计旧版无显式类别/生成器词路径变化 7 张（与旧版含词 3 张合计 10）。
  - **相同专家证据（忽略路径字段）但结论改变** 2 张：`eb_gen_016_original`（旧 Uncertain→新 Real，均错；均 probe>trufor>pim，证据值/候选/布局相同）、`eb70b946`（旧 Fake FP→新 Real 对；均 probe>trufor，证据相同）。
  - **重测/提前关闭/弃权变化**：提前关闭 4 张（`41587 edited`、`51724 authentic`、`columbia 15 authentic`、`genimage e283dbf2`）；追加调用 4 张（`63067 authentic`、`columbia 04 authentic`、`genimage 9e373e39`、`mnw 0879`）；弃权状态变化 4 张（`41587 edited` Real→Uncertain；`51724 authentic` Real→Uncertain；`eb_gen_016 original` Uncertain→Real；`mnw 0879` Uncertain→Real）。

### 7.2 10 张变化样本与首次分歧

| sample_id | 真值/类别 | 旧判→新判 | 旧路径→新路径 | 第一输出分歧(call/turn) | 该次 prompt 相同 | 该次 prompt 路径 token(旧/新) | 分类/结果 |
|---|---|---|---|---|---|---|---|
| autosplice__41587__edited | Fake / real_base_edit | Real → Uncertain | probe>trufor → probe | 0/1 | 是 | 0/0 | 提前关闭、弃权增加、新版仅 PROBE；仍错；旧无类别/生成器路径 |
| autosplice__51724__authentic | Real / real_photo | Real → Uncertain | probe>trufor>pim → trufor | 0/1 | 是 | 0/0 | 提前关闭（少 2 次）、弃权增加、由对变错；旧无类别/生成器路径 |
| autosplice__63067__authentic | Real / real_photo | Real → Real | probe>trufor → probe>trufor>pim | 0/1 | 是 | 0/0 | 追加调用；仍对；旧无类别/生成器路径 |
| columbia__canong3_canonxt_sub_15__authentic | Real / real_photo | Real → Real | probe>trufor>pim → probe>trufor | 0/1 | 是 | 0/0 | 提前关闭；仍对；旧类别词 `authentic`、生成器 `canon/canong3` |
| columbia__canong3_kodakdcs330_sub_04__authentic | Real / real_photo | Real → Real | probe>trufor → probe>trufor>pim | 0/1 | 是 | 0/0 | 追加调用；仍对；旧类别词 `authentic`、生成器 `canon/canong3` |
| eb_gen_016_letter_style_real__original | Fake / pure_ai | Uncertain → Real | probe>trufor>pim → probe>trufor>pim | 0/1 | 是 | 0/0 | 相同证据不同结论；均错（弃权→漏检 Real）；旧类别词 `original`、生成器 `eb_gen` |
| genimage__Real__9e373e39-... | Real / real_photo | Real → Real | probe>trufor → probe>trufor>pim | 0/1 | 是 | 0/0 | 追加调用；仍对；旧无类别/生成器路径 |
| genimage__Real__e283dbf2-... | Real / real_photo | Real → Real | probe>trufor>pim → probe>trufor | 0/1 | 是 | 0/0 | 提前关闭；仍对；旧无类别/生成器路径 |
| genimage__Real__eb70b946-... | Real / real_photo | Fake → Real | probe>trufor → probe>trufor | 1/2 | 是 | 0/0 | 相同证据不同结论；修正真图 FP；旧无类别/生成器路径 |
| mnw__Real__DIV2K_valid_HR__0879__q95 | Real / real_photo | Uncertain → Real | probe → probe>trufor | 0/1 | 是 | 0/0 | 旧仅 PROBE，新版追加局部后判对；旧无局部路径 |

**首次分歧/归因结论（关键）**：
- 10/10 变化样本的第一次模型输出差异都出现在 **call 0（9 张）或 call 1（1 张，`genimage eb70b946`）**；此时旧/新的 `prompt_text` 逐字相同、`prompt_sha256` 相同，且路径 token 数均为 0/0。`eb70b946` 的 call 1 prompt 只包含第 1 轮 PROBE 证据返回（还没有任何局部证据图路径），分歧已经发生。
- 没有任何一张样本的首次分歧发生在第一次出现匿名路径/局部证据图的 prompt 处；因此**不能把这 10 张的判决、重测或弃权变化归因于路径匿名化本身**。它们说明当前运行（RTX 4080 SUPER、当前代码/环境）与历史运行（RTX 4090、历史代码/环境）在相同 greedy 配置下存在数值/实现漂移（或两版共享运行时代码/宿主环境差异；本轮未做同环境旧路径重跑，无法进一步拆分）。
- 同样，**不能把历史 52/60 的正确率直接归因于历史 full path 的标签泄露**：旧版确有 29/60 完整路径、14/60 显式类别词暴露，但本轮变化并非围绕这些路径样本发生（14 张类别路径仅 3 张变化，7 张变化样本旧版并无类别/生成器词路径；所有变化均早于路径出现）。历史成绩保留为历史记录；本次直接收益是消除了可审计的路径泄露面，而不是证明了某个旧分数由泄露产生。

## 8. 60 图横向对照（复用现有结果，未重跑其他组）

| 组别 | 总体 | 准确率 | 弃权 | 真图 FP | Fake 检出 | 调用数（均/图） | 耗时 s（均/图） | 路径匿名状态与可比性 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 旧 fast §14.111 (`cbb2524b`) | 52/60 | 86.67% | 2 | 4/24 | 33/36 | 93 (1.55) | 1242.3 (20.71) | 历史完整路径：29/60 样本 85 次完整路径，14 显式类别词；RTX4090；非匿名，与新版仅同清单/配置，环境/路径不同 |
| **新 fast §14.133（本分支）** | **53/60** | **88.33%** | **2** | **3/24** | **33/36** | **92 (1.53)** | **1741.4 (29.02)** | **匿名逻辑路径：29/60、85/85 匿名、0 泄漏**；RTX4080 SUP；fast 策略/prompt `7d4bfa117fab7a84` 不变；与本轮旧 fast 同清单/真值/缓存 |
| 深判 §14.130 F60（当前正式 Base） | 53/60 | 88.33% | 3 | 2/24 | 33/36 | 126 (2.10) | 7509.5 (125.16) | 匿名逻辑路径（129/129 匿名、0 泄漏）；deep 模式/prompt/策略不同；仅作横向参考，非同等协议 |
| 固定三专家深判 §14.110 | 52/60 | 86.67% | 3 | 3/24 | 32/36 | 180 (3.00) | 3720.2 (62.00) | 历史完整路径：trace conversations 60/60 样本、180 条完整 session 路径；`metadata.model_calls` 无 prompt_text，不能做同样 prompt_text 审计；历史 fixed 策略与 prompt，非匿名，可比性有限 |
| 单 PROBE §14.110 | 48/60 | 80.00% | 0 | 3/24 | 27/36 | 60 (1.00) | 36.2 (0.60) | 无 MLLM 证据路径（固定阈值 0.5 单 PROBE 专家规则），无局部图；仅作为单专家下界参考；耗时仅 PROBE 推理累计 |

- §14.133 新 fast 相对旧 fast：总体 +1（52→53）、真图 FP 4→3、Fake 检出持平 33/36、弃权持平 2；调用 -1（93→92）；耗时增加主要受当前 RTX4080 SUPER vs 历史 RTX4090 与软件环境差异影响，不能归因匿名路径。
- 相对当前深判 §14.130：总体持平 53，fast 真图 FP 3/24 vs deep 2/24、fast 弃权 2 vs deep 3、调用 92 vs 126、耗时 1741.4 vs 7509.5 s；fast 仍体现低调用成本与非深度协议；两者均匿名路径，但协议/prompt/决策空间不同，不能互相替代。
- 与历史 fixed deep/单 PROBE 仅作旧结果参照：路径/协议/环境多项混杂，明确标注不可直接因果比较。

## 9. 结论、剩余问题与建议

### 9.1 匿名化影响判断

1. **工程目标达成**：fast 已复用 §14.129 的同款匿名路径机制与 `artifact_display_map`，实际路径加载、证据图像/分数/工具返回/裁剪区域、evidence_id、图像顺序与 `artifact_layout` 保持不变；fast prompt 仍为 27,754 chars / `7d4bfa117fab7a84`，所有 fast 开关与 §14.111/§14.84 一致；deep 匿名化未被破坏（定向 126 + 3 项测试覆盖，双模式隔离）。
2. **路径审计直接效果**：实际 `prompt_text` 中 29 张有局部图样本的 85 次路径出现从 85/85 完整路径（含 session 时间戳、14 张显式类别词、14 张生成器/数据集词）变为 85/85 匿名路径、0 泄漏；31 张仅 PROBE 样本仍无路径；历史 200 图风险方向得到实际 60 图修复样本。
3. **成绩变化归因**：新旧 52→53、FP4→3、调用93→92 等差异不可归因匿名路径：10 张变化全部在 prompt 完全一致且无任何路径 token 的 call0/call1 首次输出分歧；两版硬件/软件环境不同，历史环境未完整记录，本轮未做同环境旧路径 baseline 复跑。历史正确率不直接归因标签泄漏，历史成绩保留参考。
4. **不影响与风险**：没有发现匿名化造成系统性退化；fast 配置与 deep 隔离回归通过；快判核心指标与旧版同量级且略好（53/60、FP3/24、Fake33/36）。

### 9.2 剩余问题

- 新版 fast 仍有 5 张判错 + 2 张弃权：真图 FP 3/24（MNW 0857、AutoSplice 44747/67476 authentic）、Fake 漏检 3/36（41587 edited 弃权、Columbia canonxt 15 edited Real、EditBench eb_gen016 original Real）；AutoSplice 仅 8/12（2 弃权+2 判错），为最弱数据集。
- 新版 1 次普通轮截断（MNW 0824 第 2 轮 attempt 0，1024 tokens，重试后合法且最终判对）与 13 次格式重试；历史无 token/截断统计不可直接比较。
- 耗时更高（1741.4 vs 1242.3 s）源于硬件/环境差异，历史环境字段缺失，且未做同环境旧路径对照；不能把时间直接作为匿名化代价。
- 历史 200 图/其他 fast 历史结果仍为旧完整路径记录（旧 106/46 风险面）；本分支未重跑 200 图，其他 deep/fixed 历史路径记录也仍需逐版本区分（EXPERIMENT_REVIEW/KNOWN_ISSUES 已注明）。
- 旧文档 §14.111 的首调工具文字（probe55/pim2/trufor3）与历史 records（probe55/trufor2/pim3）不一致，本报告使用原始 records；已在 KNOWN_ISSUES 记录供文档口径修正。
- 路径修复尚未合入 main（当前仅在实验分支 `codex/fast-anonymous-evidence`）；fast 历史 full-path 问题需合入后才能从 main 消除。未做 200 图/SFT/新策略，按约束留待后续计划。

### 9.3 合入 main 建议

**建议合入 main（待用户复核确认；本轮未合并 main）。** 理由：
- 修复了可审计的 fast 证据路径元数据泄露（旧 29/60 图、85 次完整路径、14/60 显式类别词 → 新版 0 泄漏），同时完整保留 §14.84 legacy fast 配置/prompt（`7d4bfa117fab7a84`）、证据内容、裁剪与自主调用策略；deep 匿名路径与既有测试隔离未被破坏。
- 60 图回归 53/60（旧 52/60），真图 FP 3/24（旧 4/24），Fake 33/36 持平，弃权 2 持平，调用 92（旧 93），未发现策略退化；所有变化经第一分歧检查均早于任何匿名路径出现，不能归因于匿名化。
- 合入范围应仅包含本分支路径修改、对应测试与必要文档/分析记录；不带入 200 图/SFT/其他策略改动（本轮未做）。合入前建议用户在 main 上再跑一次快速测试和可选同环境旧路径对照以进一步确认漂移来源。

## 10. 回归测试与验证

- 新增 `tests/test_fast_anonymous_evidence.py` 3 项，更新 `tests/test_deepbase_integration.py` fast 匿名断言。
- 定向回归：`tests/test_fast_anonymous_evidence.py` + `test_deepbase_integration.py` + `test_legacy_fast_policy.py` 共 **9 passed**；`tests/test_evidence_pack.py`、`tests/test_evidence_tokenizer.py`、`tests/test_request_mode_prompt.py`、`tests/test_shared_first_look_last_check.py`、`tests/test_fast_real_guard.py`、`tests/test_local_evidence_review.py`、`tests/test_dual_expert_loop.py` 共 **126 passed**。
- 全量 `pytest -q`：**1879 passed, 6 skipped, 0 failed**（2 条既有 warning；session teardown 未跟踪文件检查通过）。
- 配置核对：两批 `run_meta.json` 均 fast / 1024 / greedy / non-thinking / 三工具 / 五个 fast 开关 false / prompt `7d4bfa117fab7a84` 27,754 chars；artifact 路径审计 `ok=true`，旧/新实际 prompt 审计 0 泄漏。
