# §14.165 新版 vLLM 深判60图三组对照实验（A / C BI-off / D BI-on）

- 分支：`codex/deep-inference-acceleration`，基线提交 `d52e725cf024985da683865b71436c08601ba33b`（未合并 main、未切换正式默认配置）
- 完成时间：2026-12-21 18:09–20:55（会话完成于 20:55:34；分析生成于 21:0x）
- 固定环境：A=正式 Transformers 环境（Python3.12.3/torch2.5.1+cu124/transformers5.14.0）；C/D=独立 `/root/autodl-tmp/vllm_env_14164`（vLLM 0.35.0/torch2.14.0+cu130/transformers5.25.1，沿用 §14.164 环境）。GPU RTX4090 48GB SM89，驱动595.71.05/CUDA13.2。
- 固定策略/模型：Qwen3-VL-8B-Instruct `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b` 原权重，BF16，greedy temperature=0，non-thinking；调查2048/synthesis1024；提示词/专家池/阈值/证据检查与格式修复/JPEG-q95/匿名路径保持 §14.163/§14.164 不变；未处理 AD-1、未迁入 §14.145–§14.155、未做 200图/SFT、未合并 main。
- 固定样本：`samples_60.json`（§14.161 60图清单字节一致副本，sha256 `654ceec0924cfcc56c216aaa8baaf9d72f573bf11b79d0e691ce8ac73bbe0d81`），5数据集各12；总体Real24/Fake36；局部Tampered18/Not tampered42；4类真值：真实未编辑24、整图生成18、真实底图编辑12、AI生成底图编辑6。
- D2清单：`d2_manifest.json` 固定12张代表样本逆序（sha256 `a4f90ef96e7100bb5c31c8dcd72b6609987eb13a15429a9e57230da7602721bd`），覆盖41587/67476/51724/62b0/Glide、5数据集/4类真值/长上下文/多专家复核/正常结案。
- 专家缓存复用 baseline60 cache + `expert_cache/probe_cache.json`（sha256 `b539b2a223e695a6544ef27013e72c78dc061a9b22b81f10aed3315133b65da9`）。

## 运行完成情况

| 轮次 | 组别 | 配置 | 批次 | 会话 | 失败 | 总墙钟s | 批处理墙钟s | 冷启动s |
|---|---|---|---:|---:|---:|---:|---:|---:|
| A | A_serial | Transformers串行, c1, release per_sample | 30+30 | 60 | 0 | 4473.090 | 4472.964 | None（两批各模型加载9.165s） |
| C1 | C1 | vLLM0.35 c4, Prefix Cache开, FLASH_ATTN, BI off, fresh server | 30+30 | 60 | 0 | 1149.319 | 1111.067 | 38.071 |
| C2 | C2 | 同C1，第二次独立 fresh server | 30+30 | 60 | 0 | 1201.165 | 1163.920 | 37.062 |
| D1 | D1 | vLLM0.35 c4, Prefix Cache开, BI on, fresh server | 30+30 | 60 | 0 | 2540.906 | 2492.729 | 48.063 |
| D2 | D2 | 同D1，固定12张代表样本逆序 | 12 | 12 | 0 | 614.153 | 563.948 | 50.061 |

共 252 次完整 Agent 会话，0 推理失败/0 OOM/0 服务或缓存异常，按 A→C1→C2→D1→D2 顺序完成；每轮独立服务，A/C1/C2/D1 同轮两批连续运行。D2 逆序首样本 `eb_gen_016_letter_style_real__edited`，末样本 `genimage__Midjourney__303_midjourney_198__q95`。

> 元数据说明：运行脚本 finalize 阶段曾用 `EXP / 相对out` 重复路径导致 group_meta/progress 的 `records_n` 记录为0（控制台 `[ROUND DONE]` 仍显示 records=0），但实际 records/traces/perf 数据完整。脚本已改为 `ROOT / out`；已从实际批次文件修复 group_meta 与 `logs/run_progress_14165.json` 计数，未改动任何 records/traces/性能日志，修复来源见 `logs/metadata_repair_14165.json`。

## 表1 鉴伪效果（核心汇总）

以下为 A、C1、C2、C均值、D1 在固定60图上的效果；完整34列 CSV/JSON 见 `analysis/core_table1_attack.{csv,json}`，含空间定位分项、Uncertain保留候选框、synthesis/格式行为等。

| group | 总体正确 | Acc | BalAcc | P | R | F1 | 真图误报 | 假→真 | 真图弃权 | 假图弃权 | 总体弃权率 | local正确 | localAcc | localP | localR | localF1 | TP(Tampered)/18 | 未编辑FP/42 | 编辑弃权率 | 未编辑弃权率 | 局部测量覆盖 | 已测正确率 | joint正确 | bbox IoU | mask IoU | hit率 | Tampered定位bbox/mask/hit | Uncertain保留框(n/有框/bbox) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| A | 53 | .8833 | .8750 | .9706 | .9167 | .9429 | 1 | 1 | 3 | 2 | .0833 | 37 | .6167 | .8462 | .6111 | .7097 | 11 | 2 | .2222 | .3333 | 1.0000 | .6167 | 36 | .4608 | .4023 | .6111 | .7540/.6584/1.0000 | 4/0/0 |
| C1 | 50 | .8333 | .8264 | .9688 | .8611 | .9118 | 1 | 3 | 4 | 2 | .1000 | 41 | .6833 | .7692 | .5556 | .6452 | 10 | 3 | .2222 | .1905 | 1.0000 | .6833 | 37 | .3627 | .3077 | .4444 | .6529/.5538/.8000 | 4/0/0 |
| C2 | 48 | .8000 | .7917 | .9091 | .8333 | .8696 | 3 | 2 | 3 | 4 | .1167 | 43 | .7167 | .7500 | .5000 | .6000 | 9 | 3 | .3333 | .1190 | .9833 | .7119 | 38 | .3370 | .2848 | .3889 | .6740/.5696/.7778 | 6/0/0 |
| C均值 | 49.0 | .8167 | .8091 | .9389 | .8472 | .8907 | 2.0 | 2.5 | 3.5 | 3.0 | .1084 | 42.0 | .7000 | .7596 | .5278 | .6226 | 9.5 | 3.0 | .2777 | .1547 | .9916 | .6976 | 37.5 | .3498 | .2963 | .4167 | .6635/.5617/.7889 | 5.0/0/0 |
| D1 | 48 | .8000 | .7917 | .9375 | .8333 | .8824 | 2 | 3 | 4 | 3 | .1167 | 37 | .6167 | .7692 | .5556 | .6452 | 10 | 3 | .2778 | .2857 | 1.0000 | .6167 | 33 | .3906 | .3376 | .5000 | .7030/.6077/.9000 | 5/0/0 |

口径/备注：
- Acc/BalAcc/P/R/F1 的弃权与无效保留在分母/PRF定义沿用 §14.161（Precision 分母 TP+FP，Recall 分母全部 Fake；Balanced Accuracy=(TPR+TNR)/2）；local 指标同样把弃权计入分母。
- **局部测量覆盖**：A/C1/D1=60/60；C2=59/60（`autosplice__44747__authentic` 仅调用 probe 未调用任何局部专家，模型仍输出 Real/Not tampered；该样本被计入 local 正确率，故同时报告已测正确率 42/59=.7119）。其余样本均至少调用 TruFor 或 PIM。
- **Uncertain保留候选框**：模型在所有组 local=Uncertain 的原始 verdict 中均输出 `suspicious_regions: []`（抽查C2 Glide trace与逐记录校验），不是解析器丢失；因此 Uncertain 保留框各轮 n 与有框 n 均为0。
- **数据集/四类真值**：完整分项表见 `analysis/report.md` §1.2（每个 group 及 C_mean 的 GenImage/MNW/AutoSplice/Columbia/EditBench、真实未编辑/整图生成/真实底图编辑/AI生成底图编辑 overall/local/joint 与 TP/FN/FP/TN）。要点：A 在 AutoSplice 最弱（overall 9/12，local 5/12）；C1/C2 在 EditBench/AutoSplice 波动；D1 GenImage overall 11/12 但 local 6/12、AutoSplice overall 8/12；局部编辑检出 D1 10/18、C1 10/18、C2 9/18、A 11/18。
- **空间定位**：统一按18张真编辑图最匹配 suspicious_regions bbox，无框记0，命中=best bbox IoU≥0.1（§14.157/§14.161口径）。A 定位最好（全部编辑 .4608/.4023/.6111，判Tampered .754/.6584/1.0）；C/D 的退化在 Tampered-only 子集仍存在（hit 0.9/0.8/0.778 vs 1.0）。
- **C2 未测局部样本**与 **Glide verdict_validation**：Glide 在 A/D1/D2 为 Uncertain/Tampered，触发 `verdict_validation_failed=true`、synthesis `skipped_invalid_verdict`（A/D1 各 59/60 synthesis 完成，C1/C2 60/60）；C2的44747 authentic为模型跳过局部测量，二者均为模型/策略结案行为，不是后端解析异常。

## 表2 推理稳定性（核心汇总）

| pair | n | 总体标签一致 | 局部标签一致 | 联合标签一致 | 首调专家 | 完整调用路径 | 模型轮次 | bbox | 原始生成文本 | 生成token | synthesis内容 | synthesis状态 | 证据检查状态 | halting |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| C1_vs_C2（BI off，两次独立fresh server同序） | 60 | 49 (81.7%) | 43 (71.7%) | 38 (63.3%) | 60 (100%) | 47 (78.3%) | 36 (60.0%) | 50 (83.3%) | 0 (0%) | 0 (0%) | 0 (0%) | 60 (100%) | 56 (93.3%) | 60 (100%) |
| D1_vs_D2_reversed（BI on，12图逆序独立fresh server） | 12 | 12 (100%) | 12 (100%) | 12 (100%) | 12 (100%) | 12 (100%) | 12 (100%) | 12 (100%) | 12 (100%) | 12 (100%) | 12 (100%) | 12 (100%) | 12 (100%) | 12 (100%) |
| C1_vs_C2 重叠12张（同D2清单） | 12 | 8 (66.7%) | 6 (50.0%) | 4 (33.3%) | 12 (100%) | 7 (58.3%) | 7 (58.3%) | 8 (66.7%) | 0 (0%) | 0 (0%) | 0 (0%) | 12 (100%) | 11 (91.7%) | 12 (100%) |

- **C1/C2分歧**：差异样本60/60（至少一个调用原始文本不同）；首分歧轮次 turn1=45、turn2=13、turn3=2；首分歧调用序号 call0=45、call1=12、call2=2、call3=1。最高敏感样本（9维差异）：`autosplice__51724__authentic`、`columbia__canong3_kodakdcs330_sub_04__edited`、`eb_gen_026_bird__edited`、`mnw__Real__DIV2K_valid_HR__0857__q95`；8维：`autosplice__44747__authentic`、`eb_gen_024_cat__original`。完整敏感样本列表/首个分歧字符与token位置在 `analysis/stability_details.json`。
- **D1/D2逆序**：0差异样本，所有维度（含原始文本、token、bbox、synthesis内容/状态、证据检查状态、halting）12/12一致；D2首末逆序与D1前序一致。
- **跨实验复现**：本轮 D1 与 §14.164 D1 在相同12张上的 verdict/local/order/turns/bbox/raw_text_hash/token_lists/synthesis_content/synthesis_status/evidence_check_status/halting/expert_calls/generated_tokens 全部 12/12 一致（`analysis/cross_14164_d1.json`）。这证明 §14.164 开启 BI 的完全可复现性在60图不同批次分组与独立新鲜服务中保留（注：D2只对12张做逆序复验，未对D1全60图做第二次重复）。
- **是否出现稳定错误偏移**：有。D1/D2在12张上完全固定，但相对A存在固定输出偏移。12张中改变标签/路径的主要有：`autosplice__41587__edited`（A Fake/Tampered正确 → D1/D2 Real/Uncertain错误）、`genimage__Real__62b0de4a...`（A Real/Not tampered正确 → D1/D2 Real/Uncertain局部弃权）、`autosplice__51724__edited`（A Fake/Uncertain → D1/D2 Fake/Not tampered，局部错判，真值Tampered）、`autosplice__67476__edited`（A Fake/Not tampered错误 → D1/D2 Fake/Uncertain局部仍错）、`genimage__Wukong__425...`（标签同Fake/Uncertain，但D1/D2增加PIM）；D1 12张子集指标（10/12, local6/12, both6/12, bbox/mask/hit .1423/.1318/.4）与 §14.164 D1-D4完全相同。
- **BI off vs 旧§14.161/§14.162（辅助参照，版本/范围/重复次数不同）**：
  - §14.161 旧工程/vLLM0.13.0/60图/单轮：A 52/60 overall, local38, both36, bbox/mask .4608/.4023, wall4497.971s；B(vllm013 c4+PC) 51/60, local34, both32, bbox/mask .3627/.3076, wall1241.291s, cold40.089s；C(vllm013 c6) 48/60, local36, both33, wall1114.297s。
  - §14.162 旧工程/vLLM0.13.0/c4+PC/40图诊断子集/3轮(B1–B3)：三轮全一致率标签15/40(37.5%)、顺序31/40(77.5%)、bbox29/40(72.5%)；按当前两两口径重算B1-B2/B1-B3/B2-B3，40图总体一致 85.0%/82.5%/92.5%，局部 57.5%/57.5%/60.0%，联合 55.0%/52.5%/57.5%，路径 82.5%/82.5%/90.0%，bbox 82.5%/80.0%/82.5%；重叠12张总体 75.0%/75.0%/100.0%，局部58.3%/50.0%/75.0%，联合50.0%/41.7%/75.0%。
  - 本轮 C1/C2（新版vLLM0.35 BI off，60图两轮）：总体81.7%、局部71.7%、联合63.3%、路径78.3%、bbox83.3%；重叠12张总体66.7%、局部50%、联合33.3%、路径58.3%、bbox66.7%。**结论：没有证据表明新版 vLLM 0.35 关闭 BI 比旧0.13更稳定；无BI时原始文本/token仍几乎必然漂移，标签/路径/bbox仍显著不稳定，不能当作严格可复现配置。**
- **输入/证据一致性**：A/C1/C2/D1 首调用 prompt_sha256 60/60一致、first input_stats 60/60一致；证据链canonical内容37/60一致（其余因模型选择不同专家/路径而不同）；D1/D2在12张上prompt/input/evidence均12/12一致。
- **敏感样本/特别复查（41587/67476/51724/62b0/Glide）**：见 `analysis/report.md` §6及下文典型案例；41587在C1/D1出现“强候选未采纳”（4组其3？具体：A Fake/Tampered正确，C1 Real/Uncertain错误，C2 Fake/Tampered正确，D1/D2 Real/Uncertain错误且固定）。

## 表3 速度、资源与200/1000图估算（核心汇总）

| group | 总墙钟s | 冷启动s | 批墙钟s | 图/h总/批 | 单图摊销总/批s | 会话延迟均值/P50/P95/max(调整)s | 输入/输出tokens | TTFT mean/P50/P95 s | prefill近似 tok/s | decode agg/mean call tok/s | Prefix命中(server/client) | GPU util mean/max | GPU峰值MB | KV max% | 并发请求/会话/均值 | 队列等待均值s | 抢占 | synthesis总s | 相对A总墙钟/批墙钟加速 | 200图min(总墙钟外推/稳态) | 1000图min(总墙钟外推/稳态) |
|---|---:|---:|---:|---|---:|---|---:|---|---:|---|---|---:|---:|---|---:|---:|---:|---:|---|---:|
| A | 4473.090 | — | 4472.964 | 48.29/48.29 | 74.552/74.549 | 73.7241/72.195/115.133/131.300 | 5063753/121954 | 1.2679/0.9207/3.1936 | 11509.97 | 31.586/32.7086 | —/0.0 | 92.90/100 | 28455.1 | — | — | — | — | 429.573 | 1.0000/1.0000 | 248.51/247.66 | 1242.53/1237.70 |
| C1 | 1149.319 | 38.071 | 1111.067 | 187.94/194.41 | 19.155/18.518 | 70.5221/61.415/125.554/188.732 | 5299954/126892 | 0.9834/0.4686/3.5973 | 15181.83 | 34.693/36.4749 | .7596/.7596 | 95.56/100 | 39855.1 | .7008 | 4/4/3.6733 | 0.0151 | 0 | 475.040 | 3.8919/4.0258 | 63.85/62.36 | 319.26/309.27 |
| C2 | 1201.165 | 37.062 | 1163.920 | 179.83/185.58 | 20.019/19.399 | 72.8780/72.836/107.971/136.585 | 5237974/134741 | 0.8696/0.4867/2.6924 | 17015.14 | 34.931/36.4182 | .7555/.7555 | 95.73/100 | 39137.1 | .7533 | 4/4/3.6468 | 0.0000 | 0 | 464.095 | 3.7240/3.8430 | 66.73/65.28 | 333.66/323.93 |
| C均值 | 1175.242 | 37.5665 | 1137.4935 | 183.88/189.99 | 19.587/18.9585 | 71.7001/67.126/116.763/162.659 | 5268964/130816.5 | 0.9265/0.4777/3.1448 | 16098.49 | 34.812/36.4466 | .7575/.7575 | 95.645/100 | 39496.1 | .7270 | 4/4/3.6601 | 0.0076 | 0 | 469.568 | 3.8061/3.9323 | 65.29/63.82 | 326.46/316.60 |
| D1 | 2540.906 | 48.063 | 2492.729 | 85.01/86.65 | 42.348/41.545 | 154.377/146.932/278.349/291.476 | 5204608/134952 | 0.8877/0.5086/2.5412 | 16562.99 | 15.431/15.7861 | .7543/.7543 | 97.55/100 | 39315.1 | .5939 | 4/4/3.6669 | 0.0000 | 0 | 941.636 | 1.7604/1.7944 | 141.16/139.28 | 705.81/693.22 |

- 口径：总墙钟含冷启动（A含两子进程模型加载各9.165s）；批墙钟不含冷启动；adjusted会话延迟对A扣除每批一次性model_load_s（raw值在 `analysis/core_table3_performance.csv/json`）；C/D raw elapsed包含vLLM排队/批处理。TTFT/prefill为perf_calls客户端聚合近似（输入tokens/ΣTTFT）；decode agg=输出tokens/Σdecode_s（对并发请求decode时间求和后的每请求速率），mean call=单调用decode速率均值；server端指标见 `analysis/performance_details.json`。D2未列入核心表：总墙钟614.153s，批墙钟563.948s，冷启动50.061s，12/12成功。
- 加速倍数按**真实墙钟**计算（不是并发会话耗时求和）：C均值相对A总墙钟3.8061×、批墙钟3.9323×；C1 3.8919×/4.0258×，C2 3.7240×/3.8430×；D1 1.7604×/1.7944×。C均值图/h 183.88（批189.99）vs A 48.29；D1 85.01（批86.65）。
- 会话延迟（单图会话，adjusted）：A 73.72s mean/P95 115.13/max131.30；C1 70.52/125.55/188.73；C2 72.88/107.97/136.59；D1 154.38/278.35/291.48。P95长尾主要来自多专家复核/PIM/多次turn样本。
- 资源：C/D GPU利用率95.6–97.6%、峰值显存约39.1–39.9GB、KV cache峰值59.4–75.3%、最大并发请求/会话4、时间加权并发3.65–3.67、队列等待≈0（C1 15ms）、抢占0；Prefix Cache命中率75.4–76.0%（D1 75.43%、C均值75.75%），首调用缓存命中约88.5%（prompt共享）；server端prefill≈20.2k–21.9k tok/s，decode≈34.7–34.9（C）vs15.43（D），system generation/wall≈110–112（C）vs53.1（D）tok/s。
- **200/1000图估算**（两种口径并列，见 `analysis/report.md` §3.1及 `analysis/core_tables.md`）：
  - 按本轮60图总墙钟平均单图线性外推（含当前冷启动摊销）：A 200图248.51min(4.14h)/1000图1242.53min(20.71h)；C均值65.29min(1.09h)/326.46min(5.44h)；D1 141.16min(2.35h)/705.81min(11.76h)。
  - 单次服务启动+稳态批处理吞吐（A扣除两批加载按单次加载9.165s；C/D加单次cold start + N×batch_wall/60）：A 247.66min/1237.70min；C1 62.36/309.27min，C2 65.28/323.93min，C均值63.82/316.60min（1.06h/5.28h）；D1 139.28/693.22min（2.32h/11.55h）。
  - 估算未计外部排队、失败重试、输出长度波动及未来版本变动；正式评测如需排队/多用户并发需另测。
- **BI性能损失分解（D1相对C1/C2均值）**：总墙钟×2.162、批墙钟×2.1914；单请求decode速率C/D=2.3088、decode时间总和×2.3275、system generation/wall×2.0956、synthesis耗时×2.0053（synthesis token数×0.998）；而输出tokens仅×1.0316、输入tokens×0.9878、调用数×0.9986、模型轮次×0.9965、PIM调用5/7/7，格式重试6/7/8、截断5/7/8、重复退化5/7/8、结构修复0；prefill吞吐×0.9726（基本持平）、TTFT×0.958（略好）、Prefix命中75.96%/75.55% vs 75.43%、队列≈0、抢占0、最大并发相同4。**结论：BI on的额外开销几乎全部来自decode计算内核（batch-invariant persistent matmul等导致的逐token decode变慢，约2.1–2.33×），而不是生成长度、专家路径/复核、重复生成或格式重试、调度/抢占或prefill。**

## 专家调用、LAST CHECK、采纳与结案行为

| group | probe/trufor/pim calls | 首调(probe/trufor/pim) | 单/双/三专家(不同专家数) | exact调用1/2/3 | PIM首调/后TruFor/总 | LAST CHECK 样本/次数/补测样本 | 平均轮次 | 格式重试/截断/重复/结构修复 | 证据非pass会话/发现行 | vvf/标签不一致/budget耗尽 | synthesis完成/跳过 |
|---|---|---|---:|---:|---|---:|---:|---|---|---|---|
| A | 57/60/4 | 56/4/0 | 3/53/4 | 3/53/4 | 0/4/4 | 56/122/55 | 4.7167 | 5/4/4/0 | 2/4 | 1/1/0 | 59/completed,1/skipped_invalid_verdict |
| C1 | 55/60/5 | 55/5/0 | 4/52/4 | 4/52/4 | 0/5/5 | 57/129/56 | 4.8167 | 6/5/5/0 | 3/7 | 0/0/0 | 60/completed |
| C2 | 55/59/7 | 55/5/0 | 6/47/7 | 6/47/7 | 0/7/7 | 57/130/53 | 4.7833 | 7/7/7/0 | 1/1 | 0/0/0 | 60/completed |
| D1 | 56/60/7 | 56/4/0 | 4/49/7 | 4/49/7 | 0/7/7 | 57/122/55 | 4.7833 | 8/8/8/0 | 2/6 | 1/1/0 | 59/completed,1/skipped_invalid_verdict |
| D2 | 12/12/3 | 12/0/0 | 0/9/3 | 0/9/3 | 0/3/3 | 12/30/11 | 5.1667 | 2/2/2/0 | 0/0 | 1/1/0 | 11/completed,1/skipped_invalid_verdict |

- PIM从不首调，均在TruFor之后；PIM总调用A/C1/C2/D1=4/5/7/7（C2/D1略多，C1/C2同为BI off但有差异，说明既有运行波动也有路径差异）；单专家样本3/4/6/4，双专家53/52/47/49，三专家4/4/7/7。
- LAST CHECK触发样本56/57/57/57（D2 12/12），检查次数122/129/130/122，触发后补测样本55/56/53/55，LAST CHECK unresolved 3/0/3/1。格式重试/截断/重复5/4/4（A）、6/5/5（C1）、7/7/7（C2）、8/8/8（D1）、2/2/2（D2）；结构修复全0，budget耗尽全0，协议违规全0；无推理失败。
- **局部证据采纳审计（18张局部真值Tampered）**：A/C1/C2/D1 已测局部专家=18/18/18/18，采纳Tampered=11/10/9/10，已测未采纳=7/8/9/8，**证据充分未采纳=0/3/2/1**（强候选存在9/9/9/9；双专家同区支持0/0/2/1）。充分未采纳样本：C1=`eb_gen_026_bird__edited`、`autosplice__41587__edited`、`eb_gen_081_ostrich__edited`；C2=`columbia__canong3_kodakdcs330_sub_04__edited`（双专家同区）、`eb_gen_081_ostrich__edited`；D1=`autosplice__41587__edited`。说明后端诱发的输出轨迹变化确实会改变局部强证据的采纳/弃权/漏检，且A也非完美（7例已测未采纳均无强候选）。
- **Synthesis**：A/D1各1例Glide因`verdict_validation_failed`跳过（A与D1/D2 Glide均Uncertain/Tampered）；C1/C2 Glide标签不同均完成synthesis（60/60），所以C的synthesis完成率高100%部分由标签路径差异造成，非C工程更稳定。synthesis无截断/重试/结构修复；synthesis内容在C1/C2之间0/60一致，D1/D2 12/12一致。
- **证据检查异常（工程/检查器侧，非模型判断）**：
  - AD-1复查（§14.164 eb016逗号分句 misattributed_value 残留误报）：`misattributed_value`发现共3条（2个唯一C1样本）。**eb016原签名（“且图级异常分数…0.7992”/“另有两个响应高于0.75…”）未复现（0/3），eb016 edited 在A/C1/C2/D1/D2均evidence pass**；但同类检查器误报仍在C1出现：`genimage__SD15__836_sdv5_00039__q95`（initial误报→修正后pass_after_correction）与`mnw__Real__DIV2K_valid_HR__0814__q95`（initial+after_correction均failed，但最终标签Real/Not tampered不受影响且synthesis完成）。详见 `analysis/ad1_check.json`。
  - 其他非AD-1同类证据检查发现：A/D1 `misattributed_field`（probe raw_metric角色误归(threshold/reliability)）、`fabricated_value`（“同区可靠性未达0.60/响应未达0.75”等提示词阈值未在当前会话token中识别）；C2 `structured_region_citation` 1条（`eb_gen_026_bird__edited`）（经修正pass_after_correction）。这些导致A/C1/C2/D1证据非pass会话分别为2/3/1/2、发现行4/7/1/6，但均未改变最终标签，synthesis全部完成（除Glide的vvf）；应作为检查器残留误报与模型文本措辞问题记录，不混同为后端错误。
  - **模型/策略侧已知行为**：C2 44747 authentic仅probe结案；A/D1 Glide `Uncertain/Tampered`触发vvf跳过synthesis（引擎规则/模型输出不一致）；A/C1/C2/D1均存在局部FP/Tampered漏检等模型判断错误（见逐图）。

## 逐图差异与典型改判案例（完整清单见 `analysis/changed_cases.md/json`、`analysis/per_image.csv/json`）

对照对总体/局部标签变化摘要（A为基准）：
- A→C1：overall label changed 3（correct→abstain1、correct→error2），local changed24（correct→error4、correct→abstain4、abstain→correct10、error→abstain2、abstain→error2、error→correct2），未编辑新增FP3，bbox changed11，已测未采纳8，证据充分未采纳3，证据/格式/裁决关联样本9。
- A→C2：overall changed9（abstain→error2、abstain→correct1、correct→abstain5、correct→error1），local changed23，未编辑新增FP3，bbox changed10，已测未采纳9，证据充分未采纳2。
- A→D1：overall changed6（abstain→error1、correct→abstain3、correct→error2），local changed21，未编辑新增FP2，bbox changed7，已测未采纳8，证据充分未采纳1。
- C1→C2：overall changed11、local changed17、bbox changed10、路径/调用数变化13；体现同配置BI off运行间波动。
- C1→D1 / C2→D1：overall changed5/10、local20/21、路径变化15/15；包含后端固定偏移与BI off自身波动的叠加。

典型样本（逐组 总体/局部）：
| sample | 真值 | A | C1 | C2 | D1 | D2 | 说明 |
|---|---|---|---|---|---|---|---|
| `autosplice__41587__edited` | Fake/Tampered | Fake/Tampered（对） | Real/Uncertain（错） | Fake/Tampered（对） | Real/Uncertain（错） | Real/Uncertain（错，同D1） | C1/C2同为BI off却不一致；C1/D1强候选未采纳（充分未采纳）；D固定偏移复现 |
| `autosplice__67476__edited` | Fake/Tampered | Fake/Not tampered（局部错） | Fake/Uncertain | Fake/Not tampered（局部错） | Fake/Uncertain | Fake/Uncertain（同D1） | 所有组均未检出Tampered（局部漏检，已测未采纳但无强候选）；C1/D1弃权、A/C2错判Not tampered |
| `autosplice__51724__edited` | Fake/Tampered | Fake/Uncertain（局部弃权） | Fake/Tampered（对） | Fake/Uncertain（局部弃权） | Fake/Not tampered（局部错） | Fake/Not tampered（同D1） | 总体均Fake；局部在Tampered/Uncertain/Not tampered间漂移，D固定为Not tampered错误 |
| `genimage__Real__62b0de4a...` | Real/Not tampered | Real/Not tampered（对） | Real/Not tampered（对） | Uncertain/Not tampered（总体弃权） | Real/Uncertain（局部弃权） | Real/Uncertain（同D1） | C2运行波动导致overall弃权；D1/D2固定局部退化 |
| `genimage__Glide__GLIDE_...` | Fake/Not tampered | Uncertain/Tampered（局部FP，vvf跳过synthesis） | Uncertain/Not tampered（局部对，synthesis完成） | Uncertain/Uncertain（局部弃权，synthesis完成） | Uncertain/Tampered（同A，vvf跳过） | Uncertain/Tampered（同D1） | 总体弃权；局部在Tampered/Not tampered/Uncertain间摆动；D1/D2固定复现A的vvf路径，C因标签不同避开vvf |
| `genimage__SD15__836_sdv5_00039__q95` | Fake/Not tampered | Fake/Not tampered（对） | Fake/Tampered（局部FP） | Fake/Tampered（局部FP） | Fake/Tampered（局部FP） | —（不在D2） | 未编辑新增局部FP在C1/C2/D1均出现；说明后端/运行路径可直接制造局部误报 |
| `autosplice__44747__authentic` | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | Real/Not tampered（仅probe，未测局部） | Uncertain/Not tampered | — | C2模型跳过局部工具直接结案（覆盖率59/60）；其余组调用TruFor |

**错误归因框架**（按证据链/输入/输出核查区分）：
1. **模型判断问题**：同后端/同证据下模型未采纳强局部证据或误判（如A的局部错误/弃权；C1/C2/D1的充分未采纳样本；A/C1/C2/D1均有已测但未采纳）。
2. **后端固定偏移（BI on）**：D1/D2在12张上完全一致且与§14.164 D1 12/12逐位/逐文本复现；D1相对A的标签/bbox/路径变化在D2逆序下不变（41587、62b0、51724 edited、67476 edited等），属于vLLM后端数值/内核导致的确定性输出轨迹偏移，不是随机波动。
3. **运行间波动（BI off）**：C1/C2同服务器版本/配置/同序，60/60原始文本与token不同，标签总体11例/局部17例变化，首分歧集中在turn1/call0（45例，其余12例call1、3例call2+）——属于未开启BI时的批次/并发数值非确定性。
4. **工程/检查器异常**：格式重试/截断/重复生成（少量，均处理）、AD-1同类`misattributed_value`残留检查器误报（C1两样本）、其他`misattributed_field`/`fabricated_value`/`structured_region_citation`检查器发现、C2未测局部专家结案、Glide vvf跳过synthesis；无推理失败/OOM/服务异常/预算耗尽/结构修复失败。
5. **无效/无框**：模型对Uncertain原始输出` suspicious_regions: []`，因此Uncertain保留框统计为0；不是后处理丢失。

## 7问回答（结论）

1. **新版 vLLM 关闭 BI（C）是否兼顾加速与鉴伪效果？**
   - 加速：是，C均值相对A总墙钟3.806×（C1 3.892×/C2 3.724×），批墙钟3.932×；图/h 184 vs 48。
   - 鉴伪：未兼顾/无优势。C均值总体正确49/60（A53/60），Acc .8167 vs .8833，BalAcc .8091 vs .8750，F1 .8907 vs .9429，召回 .8472 vs .9167，真图误报C1/C2均值2 vs A1，假→真2.5 vs1；局部Acc看似更高(.700 vs .617）但局部P/R/F1(.7596/.5278/.6226 vs .8462/.6111/.7097)都更差；定位显著退化（bbox/mask/hit .3498/.2963/.4167 vs .4608/.4023/.6111；Tampered-only bbox/hit .6635/.7889 vs .754/1.0）。
   - 可复现性：C1/C2同配置两次总体标签仅49/60一致、局部43/60、联合38/60，raw/token 0/60；不满足严格复现。
   - 结论：**速度优先的开发探索可用，不能兼顾正式鉴伪评测和可复现性。**
2. **开启 BI 后 §14.164 的完全可复现性是否保留？**
   - 是。D1 vs D2（12图逆序、不同fresh server/批次环境）全部12/12一致，包括总体/局部/联合标签、首调、完整调用路径、模型轮次、bbox、原始生成文本、生成token、synthesis内容/完成状态、证据检查状态、halting；本轮D1 12张与§14.164 D1在raw_text_hash/token_lists等全部12/12一致。完全复现性在60图不同批次分组与逆序独立运行中保留（限已复验的12张，未对60图做第二次D复跑）。
3. **BI 后12图准确率下降/定位退化是否在60图持续？**
   - 总体准确率下降持续：D1 60图总体48/60(.800) vs A 53/60(.8833)，与12张子集D1 10/12 vs A 11/12方向一致（-8.3pp）；联合正确33 vs A36（下降）。
   - 局部准确率下降不持续：60图local正确率D1 37/60=.6167 与A 37/60相同（12张子集6/12 vs8/12的下降在其余48张被抵消/反转：D1其余48张31/48=.646 vs A 29/48=.604）；但局部强证据采纳弱于A（充分未采纳1 vs0），定位框质量仍下降。
   - 定位退化持续但幅度减弱：60图全部编辑bbox/mask/hit D1 .3906/.3376/.5 vs A .4608/.4023/.6111；Tampered-only bbox/hit .703/.9 vs .754/1.0；12张子集D1 .1423/.1318/.4 vs A .2743/.255/.6，12张指标与§14.164 D层逐项复现。
   - 额外发现：BI on相对A存在固定输出偏移（D1/D2一致），包括41587 etc；不是随机噪声，但也不是“任意错误”，是模型在vLLM后端数值路径下的确定性选择。
4. **不同后端是否影响局部证据采纳、专家复核和报告质量？**
   - 会改变模型轨迹和部分行为：首prompt/输入60/60相同；PIM总调用4/5/7/7、单专家3/4/6/4、LAST CHECK样本56/57/57/57、检查次数122/129/130/122、证据非pass会话2/3/1/2、报告平均字数337.6/326.2/337.8/336.7（A/C1/C2/D1）；强候选/双专家同区未采纳0/3/2/1（A/C1/C2/D1），且后端使局部强证据采纳/弃权变化（C1/D1 41587等）。
   - 报告/证据链未被后端破坏：首输入一致，证据缓存命中正常，报告长度/结案率相近；synthesis完成率A/D1 59/60 vs C1/C2 60/60的差异来自Glide vvf标签路径，不是后端质量高低；格式重试/截断/重复少量（5–8次/60）且无结构修复失败/预算耗尽/协议违规。C2 44747未测局部专家属模型行为，覆盖率单列。
5. **哪种配置适合正式科研评测/日常开发批量实验？**
   - **正式科研评测**：继续以A（Transformers原始串行）为正式默认/基准；D（vLLM0.35 c4 BI on）是唯一可复现的加速候选（1.76×总墙钟/1.79×批墙钟；200图稳态约2.32h、1000图约11.55h），但存在相对A固定偏移和总体/定位差异，必须经确认接受并锁定环境/配置后才能作为正式备选；C（BI off）虽然3.81×更快（200图约1.06h、1000图约5.28h），因运行间不稳定，**不适合正式科研评测/需要逐结果复现的正式对照**。
   - **日常开发批量实验**：C（BI off c4+Prefix Cache）适合作为速度优先的探索/开发筛选（要求可接受一次跑一组、不要求逐token可复现）；调试/回归且需要完全确定时用D（BI on，仍快A 1.76×）或A作对照。不建议日常用A做大批量探索（最慢），也不要将C结果当正式科研结论。
6. **是否值得开展原200图扩大对照？**
   - 有条件值得。60图已明确：(a) C的BI off不稳定，做200图多轮全量C性价比低；(b) D的BI on可完全复现，D vs A固定偏移可通过200图配对比较量化置信区间与数据集间差异，适合作为下一步验证。建议先小范围决策：若目标是决定是否用D替代A，优先运行200图A与D（A约4.1h，D约2.3h，可paired分析；可对C仅保留小样本重复监测稳定性）；同时先处理/确认AD-1同类证据检查残留和是否接受D固定偏移。若未决定默认策略，本轮不应直接启动200图。
7. **当前加速实现及 §14.163 修复是否具备合并 main 条件（分别建议）？**
   - **§14.163 工程修复**：具备**带已知问题**合并条件。252次会话0推理失败/0服务或缓存异常，格式诊断/修复、重复退化、证据检查、解析去重等路径均运行并回归测试通过；但AD-1同类的`misattributed_value`检查器误报仍在C1复现（0814证据检查failed但标签/synthesis未受影响），合并说明应保留该已知问题并建议后续单独修复；若main要求证据检查零已知误报，则先修复AD-1再合并。
   - **当前加速实现（vLLM0.35独立环境、BI开关、运行脚本与配置）**：**尚不具备替换正式默认并入 main 的条件**。BI off速度和并发优势明确但不可复现；BI on可复现但相对A有固定后端偏移、相对BI off有2.16×decode内核开销，且本轮只对12张做逆序复验（虽跨§14.164复现12/12），尚需更大样本/策略决策。可按opt-in实验路径保留在分支，暂不合并main、不切换正式默认；本轮已按要求未合main、未做200图/策略迁移/SFT。

## 产物清单

- 清单/配置：`samples_60.json`、`samples_batch1.json`、`samples_batch2.json`、`d2_manifest.json`、`d2_forward_reference.json`、`expert_cache/probe_cache.json`、`run_config.json`、`environment_report_14165.json`
- 原始运行数据：`A_serial/batch{1,2}`、`C1/batch{1,2}`、`C2/batch{1,2}`、`D1/batch{1,2}`、`D2/batch1` 下各含 `records.json/jsonl`、`failures.json/jsonl`、`traces/`、`perf_calls.jsonl`、`run_meta.json`、`gpu_summary.json`、`server_metrics_samples.jsonl`（vLLM），以及轮次级 `group_meta.json`、`vllm_server.log`、`vllm_server_meta.json`
- 运行日志：`logs/console.log`、`logs/master.log`、`logs/*.cmd.json`、`logs/*.log`、`logs/run_progress_14165.json`、`logs/metadata_repair_14165.json`
- 分析结果（`analysis/`）：
  - `report.md` 完整实验报告；`core_tables.md` 三张核心汇总表；`core_table1_attack.{csv,json}`、`core_table2_stability.{csv,json}`、`core_table3_performance.{csv,json}`
  - `summary.json`（全量指标/稳定性/差异/历史参照/BI分解）；`performance_details.json`、`accuracy_details.json`、`stability_details.json`、`stability_overlap12.json`、`subset_12_metrics.json`、`cross_14164_d1.json`、`pair_differences.json`、`changed_cases.{md,json}`、`per_image.{csv,json}`、`ad1_check.json`、`historical_reference.json`
- 脚本：`scripts/run_14165_60.py`（运行器，含修复后的 finalize 路径）、`scripts/analyze_14165_60.py`（分析生成器）

## 复现/校验命令

```bash
cd /root/autodl-tmp/innovation_project
# 训练/推理运行（已完成，勿重复覆盖；记录命令见 logs/*.cmd.json 与各轮 server_meta）
/root/miniconda3/bin/python scripts/run_14165_60.py
# 重新生成分析产物
python scripts/analyze_14165_60.py
# 校验
python -m py_compile scripts/analyze_14165_60.py scripts/run_14165_60.py
```

## 已知限制与后续建议（不改变本轮结论）

- AD-1同类的证据检查器误报未修复（C1 0814 evidence_check failed，标签未受影响）；后续单独修检查器并回归。
- 本轮BI on仅对固定12张做第二次逆序复验（D2），未对60图第二次D全量重复；跨§14.164 D1一致性补强了12张结论，但60图BI完全复现仍只能由单次D1+12张逆序+跨实验12/12推断。
- C2 44747未测局部工具却给出local Not tampered、A/D1 Glide vvf跳过synthesis均属策略/模型行为，未改策略；正式评测若要避免此类行为需策略侧单独讨论。
- 200/1000图估算为线性/稳态外推，不代表含排队/故障/更长输出尾部的实际生产耗时；下一步若经批准优先做200图A vs D配对验证，而非全量多轮C。
- 本轮未做：AD-1修复、§14.145–§14.155策略迁移、200图、SFT、合并main、切换正式默认。
