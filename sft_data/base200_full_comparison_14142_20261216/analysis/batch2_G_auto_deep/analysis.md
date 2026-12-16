# §14.142 七组横向评测分析

生成时间：2026-12-16T19:12:36；范围 batch 1..2，scope=100。

## 1. 评测口径与可比性说明

- 数据：§14.112 锁定 200 张 JPEG-q95 清单、顺序、真值、掩码和四批划分；每批 50 张（每数据集 10；5+5 类别平衡）；真值与掩码仅离线评测。
- A PROBE 单专家：raw image-level score，阈值 0.5，>=(0.5) 判 Fake；报告 overall 指标、分数分布、AUROC/AP、纯生成/真实底图编辑/生成底图再编辑检测、真图 FP 与推理成本。
- B TruFor 单专家：§14.112 图级分数与定位口径；score>=0.5 作局部 Tampered 决策及未编辑局部 FP；定位命中 = map>=0.5 候选框 bbox IoU>=0.1；iou/mask 计算沿用 §14.112。
- C PIM 单专家：无原生图级分数，按异常图准则 map>=0.5（has_high 作局部阳性决策；高响应面积/峰值/掩码内高响应分布仅作响应统计）；不把峰值当总体真实性分数；定位命中同 map 候选框 IoU>=0.1。
- D 固定双专家深判：PROBE→TruFor 各一次（固定工具池仅 probe/trufor，由当前 `FixedDualMLLM` 强制前两回合），之后正式深判 MLLM 综合证据结案+独立 synthesis；E 固定三专家：PROBE→TruFor→PIM 各一次由 `FixedDualMLLM` 强制，工具池三专家。D/E 复用当前正式深判证据包、候选区域、分数描述、工具状态、结案协议、标签一致性与独立 synthesis；固定序列程序控制，重复/不可用调用由控制器跳过，不产生额外专家推理。
- F 自主快判：Qwen3-VL-8B-Instruct Base `0c351dd0`，BF16、greedy、non-thinking、无 LoRA、max_new_tokens=1024、FIRST LOOK=false、fast_first_look=false、LAST CHECK=false、fast_real_guard=false、candidate_exclusion=false、三专家池、匿名路径、无独立 synthesis；模型自主首调/追调/结案。
- G 自主深判：同一 Base，BF16、greedy、non-thinking、无 LoRA、FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=true、三专家池、匿名路径、调查 max_new_tokens=2048、独立 synthesis `natural_report_v3` max_new_tokens=1024；模型自主首调/追调/复核/结案。
- 缓存：A/B/C 及 D/E/F/G 共用本轮新建 fresh cache 的每图一次专家原始推理；A/B/C 用实际冷推理耗时，D/E/F/G 只读缓存；所有 MLLM 调查/裁决/报告/synthesis 本轮新生成，未复用历史模型答案。
- 弃权口径：总体 Uncertain/无有效结论计弃权并留在分母；局部 Uncertain 计局部弃权并留在分母；确定样本准确率与覆盖率单列。F 无局部判定，A 无局部判定，B/C 无总体真伪裁决，对应指标明确 N/A。

## 2. 七组总体与局部结果要点

- A PROBE 单专家：总体 78/100 (0.780)，弃权 0，真图FP 3/40，Fake检出 41/60，纯生成 25/30，真实底图编辑 9/20，生成底图再编辑 7/10，AUROC 0.8371，AP 0.8986
- B TruFor 单专家：N/A
- B TruFor 单专家 局部：编辑Tampered 20/30，未编辑FP 8/70，编辑弃权 0，P/R/F1=0.714/0.667/0.690，定位命中 29/30，全部编辑IoU 0.584/0.514，最终Tampered子集IoU 0.610/0.501，最终Tampered+定位正确 20
- C PIM 单专家：N/A
- C PIM 单专家 局部：编辑Tampered 29/30，未编辑FP 62/70，编辑弃权 0，P/R/F1=0.319/0.967/0.479，定位命中 28/30，全部编辑IoU 0.673/0.582，最终Tampered子集IoU 0.673/0.582，最终Tampered+定位正确 28
- D 固定双专家深判：总体 43/50 (0.860)，弃权 2，真图FP 2/20，Fake检出 26/30，纯生成 13/15，真实底图编辑 8/10，生成底图再编辑 5/5
- D 固定双专家深判 局部：编辑Tampered 8/15，未编辑FP 1/35，编辑弃权 1，P/R/F1=0.889/0.533/0.667，定位命中 8/15，全部编辑IoU 0.430/0.388，最终Tampered子集IoU 0.806/0.727，最终Tampered+定位正确 8
- E 固定三专家深判：总体 44/50 (0.880)，弃权 0，真图FP 5/20，Fake检出 29/30，纯生成 14/15，真实底图编辑 10/10，生成底图再编辑 5/5
- E 固定三专家深判 局部：编辑Tampered 11/15，未编辑FP 9/35，编辑弃权 2，P/R/F1=0.550/0.733/0.629，定位命中 11/15，全部编辑IoU 0.597/0.552，最终Tampered子集IoU 0.814/0.753，最终Tampered+定位正确 11
- F 自主快判：总体 84/100 (0.840)，弃权 6，真图FP 4/40，Fake检出 49/60，纯生成 24/30，真实底图编辑 17/20，生成底图再编辑 8/10
- G 自主深判：总体 79/100 (0.790)，弃权 11，真图FP 3/40，Fake检出 50/60，纯生成 25/30，真实底图编辑 18/20，生成底图再编辑 7/10
- G 自主深判 局部：编辑Tampered 20/30，未编辑FP 6/70，编辑弃权 6，P/R/F1=0.769/0.667/0.714，定位命中 19/30，全部编辑IoU 0.465/0.426，最终Tampered子集IoU 0.698/0.639，最终Tampered+定位正确 19

### 2.1 五数据集

- **GenImage**（n=20）：
  - A PROBE 单专家 总体 20/20，弃权 0，真图FP 0/10，Fake 10/10，真实底图编辑 0/0，生成底图再编辑 0/0
  - D 固定双专家深判 总体 10/10，弃权 0，真图FP 0/5，Fake 5/5，真实底图编辑 0/0，生成底图再编辑 0/0
  - E 固定三专家深判 总体 9/10，弃权 0，真图FP 1/5，Fake 5/5，真实底图编辑 0/0，生成底图再编辑 0/0
  - F 自主快判 总体 19/20，弃权 1，真图FP 0/10，Fake 10/10，真实底图编辑 0/0，生成底图再编辑 0/0
  - G 自主深判 总体 19/20，弃权 0，真图FP 1/10，Fake 10/10，真实底图编辑 0/0，生成底图再编辑 0/0
  - B TruFor 单专家 局部 0/0，FP 3/20，定位命中 0/0，IoU —
  - C PIM 单专家 局部 0/0，FP 16/20，定位命中 0/0，IoU —
  - D 固定双专家深判 局部 0/0，FP 0/10，定位命中 0/0，IoU —
  - E 固定三专家深判 局部 0/0，FP 3/10，定位命中 0/0，IoU —
  - G 自主深判 局部 0/0，FP 3/20，定位命中 0/0，IoU —
- **MNW**（n=20）：
  - A PROBE 单专家 总体 19/20，弃权 0，真图FP 0/10，Fake 9/10，真实底图编辑 0/0，生成底图再编辑 0/0
  - D 固定双专家深判 总体 8/10，弃权 1，真图FP 0/5，Fake 4/5，真实底图编辑 0/0，生成底图再编辑 0/0
  - E 固定三专家深判 总体 10/10，弃权 0，真图FP 0/5，Fake 5/5，真实底图编辑 0/0，生成底图再编辑 0/0
  - F 自主快判 总体 19/20，弃权 0，真图FP 0/10，Fake 9/10，真实底图编辑 0/0，生成底图再编辑 0/0
  - G 自主深判 总体 17/20，弃权 2，真图FP 0/10，Fake 9/10，真实底图编辑 0/0，生成底图再编辑 0/0
  - B TruFor 单专家 局部 0/0，FP 3/20，定位命中 0/0，IoU —
  - C PIM 单专家 局部 0/0，FP 19/20，定位命中 0/0，IoU —
  - D 固定双专家深判 局部 0/0，FP 0/10，定位命中 0/0，IoU —
  - E 固定三专家深判 局部 0/0，FP 2/10，定位命中 0/0，IoU —
  - G 自主深判 局部 0/0，FP 2/20，定位命中 0/0，IoU —
- **AutoSplice**（n=20）：
  - A PROBE 单专家 总体 17/20，弃权 0，真图FP 2/10，Fake 9/10，真实底图编辑 9/10，生成底图再编辑 0/0
  - D 固定双专家深判 总体 7/10，弃权 1，真图FP 2/5，Fake 4/5，真实底图编辑 4/5，生成底图再编辑 0/0
  - E 固定三专家深判 总体 7/10，弃权 0，真图FP 3/5，Fake 5/5，真实底图编辑 5/5，生成底图再编辑 0/0
  - F 自主快判 总体 17/20，弃权 0，真图FP 3/10，Fake 10/10，真实底图编辑 10/10，生成底图再编辑 0/0
  - G 自主深判 总体 13/20，弃权 4，真图FP 2/10，Fake 9/10，真实底图编辑 9/10，生成底图再编辑 0/0
  - B TruFor 单专家 局部 8/10，FP 2/10，定位命中 9/10，IoU 0.511
  - C PIM 单专家 局部 9/10，FP 8/10，定位命中 9/10，IoU 0.756
  - D 固定双专家深判 局部 3/5，FP 1/5，定位命中 3/5，IoU 0.408
  - E 固定三专家深判 局部 4/5，FP 2/5，定位命中 4/5，IoU 0.561
  - G 自主深判 局部 6/10，FP 0/10，定位命中 6/10，IoU 0.301
- **Columbia**（n=20）：
  - A PROBE 单专家 总体 9/20，弃权 0，真图FP 1/10，Fake 0/10，真实底图编辑 0/10，生成底图再编辑 0/0
  - D 固定双专家深判 总体 9/10，弃权 0，真图FP 0/5，Fake 4/5，真实底图编辑 4/5，生成底图再编辑 0/0
  - E 固定三专家深判 总体 9/10，弃权 0，真图FP 1/5，Fake 5/5，真实底图编辑 5/5，生成底图再编辑 0/0
  - F 自主快判 总体 16/20，弃权 0，真图FP 1/10，Fake 7/10，真实底图编辑 7/10，生成底图再编辑 0/0
  - G 自主深判 总体 17/20，弃权 2，真图FP 0/10，Fake 9/10，真实底图编辑 9/10，生成底图再编辑 0/0
  - B TruFor 单专家 局部 10/10，FP 0/10，定位命中 10/10，IoU 0.670
  - C PIM 单专家 局部 10/10，FP 9/10，定位命中 10/10，IoU 0.734
  - D 固定双专家深判 局部 4/5，FP 0/5，定位命中 4/5，IoU 0.685
  - E 固定三专家深判 局部 5/5，FP 1/5，定位命中 5/5，IoU 0.885
  - G 自主深判 局部 9/10，FP 0/10，定位命中 9/10，IoU 0.821
- **EditBench**（n=20）：
  - A PROBE 单专家 总体 13/20，弃权 0，真图FP 0/0，Fake 13/20，真实底图编辑 0/0，生成底图再编辑 7/10
  - D 固定双专家深判 总体 9/10，弃权 0，真图FP 0/0，Fake 9/10，真实底图编辑 0/0，生成底图再编辑 5/5
  - E 固定三专家深判 总体 9/10，弃权 0，真图FP 0/0，Fake 9/10，真实底图编辑 0/0，生成底图再编辑 5/5
  - F 自主快判 总体 13/20，弃权 5，真图FP 0/0，Fake 13/20，真实底图编辑 0/0，生成底图再编辑 8/10
  - G 自主深判 总体 13/20，弃权 3，真图FP 0/0，Fake 13/20，真实底图编辑 0/0，生成底图再编辑 7/10
  - B TruFor 单专家 局部 2/10，FP 0/10，定位命中 10/10，IoU 0.570
  - C PIM 单专家 局部 10/10，FP 10/10，定位命中 9/10，IoU 0.538
  - D 固定双专家深判 局部 1/5，FP 0/5，定位命中 1/5，IoU 0.196
  - E 固定三专家深判 局部 2/5，FP 1/5，定位命中 2/5，IoU 0.344
  - G 自主深判 局部 5/10，FP 1/10，定位命中 4/10，IoU 0.274

## 3. 研究问题回答（基于当前已完成的样本；最终 200 以最终 summary 为准）

### Q1. Agent 能否提升单专家总体或局部能力？
- F 自主快判 对比 A：总体正确 84 vs 78 （Δ+6），真图FP 4 vs 3，Fake检出 49 vs 41。
- G 自主深判 对比 A：总体正确 79 vs 78 （Δ+1），真图FP 3 vs 3，Fake检出 50 vs 41。
- D 固定双专家深判 对比 A：总体正确 43 vs 78 （Δ-35），真图FP 2 vs 3，Fake检出 26 vs 41。
- E 固定三专家深判 对比 A：总体正确 44 vs 78 （Δ-34），真图FP 5 vs 3，Fake检出 29 vs 41。
- D 固定双专家深判 对比单专家局部：Tampered 8/15 vs TruFor(score>=0.5) 20/30、PIM(map high) 29/30；定位命中 8 vs 29/28。
- E 固定三专家深判 对比单专家局部：Tampered 11/15 vs TruFor(score>=0.5) 20/30、PIM(map high) 29/30；定位命中 11 vs 29/28。
- G 自主深判 对比单专家局部：Tampered 20/30 vs TruFor(score>=0.5) 20/30、PIM(map high) 29/30；定位命中 19 vs 29/28。

### Q2. 自主调用能否在保持/提升准确率的同时减少调用与耗时？
- D 固定双专家深判：调用 100（均 2），路径 ['probe>trufor']，缓存全流程均值 56.6s，估算无缓存均值 64.8s。
- E 固定三专家深判：调用 150（均 3），路径 ['probe>trufor>pim']，缓存全流程均值 82.5s，估算无缓存均值 91.2s。
- F 自主快判：调用 160（均 1.6），路径 ['pim', 'probe', 'probe>trufor', 'probe>trufor>pim', 'trufor']，缓存全流程均值 29.8s，估算无缓存均值 34.4s。
- G 自主深判：调用 205（均 2.05），路径 ['probe>trufor', 'probe>trufor>pim', 'trufor']，缓存全流程均值 108.1s，估算无缓存均值 116.5s。

### Q3. 第三专家 PIM 是否有互补价值？
- 单专家定位互补（编辑 30）：TruFor∩PIM=27，仅TruFor=2，仅PIM=1，并集=30，共同漏检=0。
- D 固定双专家深判 vs E 固定三专家深判：总体 43 vs 44，局部 8 vs 11，局部FP 1 vs 9；调用 100 vs 150，耗时 56.6s vs 82.5s。
- G 自主深判 vs E 固定三专家深判：总体 79 vs 44，局部 20 vs 11，局部FP 6 vs 9；调用 205 vs 150，耗时 108.1s vs 82.5s。

### Q4. 自主深判相对快判多花的成本买到了什么？
- F 快判总体 84/100，弃权 6，真图FP 4，调用 160，耗时均值 29.8s；G 自主深判总体 79/100，弃权 11，真图FP 3，调用 205，缓存耗时均值 108.1s（调查 97.8s + synthesis 10.3s）；此外 G 提供局部 Tampered 决策与 suspicious_regions 定位，F 无此能力。

### Q5. 主要瓶颈：专家能力、工具选择、证据采纳还是最终裁决？
- D 固定双专家深判：编辑漏判 7 = 专家自身漏检 0 + 本地专家未调用但专家可命中 0 + 已调用命中但未采纳 7；专家命中但未判 Tampered 共 7/15。
- E 固定三专家深判：编辑漏判 4 = 专家自身漏检 0 + 本地专家未调用但专家可命中 0 + 已调用命中但未采纳 4；专家命中但未判 Tampered 共 4/15。
- G 自主深判：编辑漏判 10 = 专家自身漏检 0 + 本地专家未调用但专家可命中 0 + 已调用命中但未采纳 10；专家命中但未判 Tampered 共 10/30。

### Q6. SFT 重点建议

- 优先针对“已返回同区强局部证据但最终未判 Tampered/局部 Uncertain”的样本做证据采纳与结案校准；同时在真实底图编辑与生成底图再编辑上区分“真图底图+局部拼接”与“整图生成”的表述。
- 训练/评测中保留 LAST CHECK、候选排除、同区可靠性与报告层约束；针对未编辑图（尤其 GenImage/MNW 纯生成与真实图）的高响应假阳性做降噪与拒答校准，避免以增加局部 FP 换取召回。
- 对快慢路径分别优化：快判保持低调用与低耗时；深判聚焦证据采纳、工具选择（PIM 互补调用）与独立 synthesis 的引用忠实度。
- 本轮仅评测与分析，不修改运行时决策策略、专家阈值、提示词或控制器，不启动 SFT。

## 4. 与 §14.112 历史结果对照及口径差异

- `source_branch`：exp/base200-baseline-20261208
- `source_commit`：3d684271
- `historical_base_commit`：176b03689b7269a1c3c2bc51d95110fa92577dd6
- `new_base_commit`：5d8e603a23bda7f2b9aa0c39aad294e8a32513cd
- `historical_gpu`：NVIDIA GeForce RTX 4090 49,140 MiB (run_config)
- `new_gpu`：NVIDIA GeForce RTX 4080 SUPER 32,760 MiB (actual environment)
- `historical_fast_prompt`：{'chars': 27754, 'sha256_prefix16': '7d4bfa117fab7a84'}
- `historical_deep_prompt`：{'chars': 40758, 'sha256_prefix16': '58355f92451b7248'}
- `new_formal_deep_prompt_3tool`：{'chars': 44569, 'sha256_prefix16': '8270f418371e3fea'}
- `historical_synthesis`：无 §14.141 独立 natural_report_v3 synthesis；报告来自结案字段
- `new_deep_synthesis`：冻结裁决后独立 synthesis natural_report_v3，max_new_tokens=1024
- `historical_deep_max_new_tokens`：1024
- `new_deep_investigation_max_new_tokens`：2048
- `historical_fixed_deep_wrapper`：run_deep_eval7.FixedThenQwen(allow_followup=False, 末尾附加固定工具序列完成提示)
- `new_fixed_wrapper`：mllm.fixed_dual.FixedDualMLLM（无末尾附加提示；D 仅两工具池，E 三工具池）
- `controller_policy_base`：当前 main 正式 Base 5d8e603a vs 历史 176b0368；提示词/证据包/LAST CHECK/标签一致性/报告层均有后续演化，比较需按同口径注明差异

### 4.1 历史 §14.112 指标（对照参考，来自历史 comparison/summary.json）

- 历史 fast：总体 160/200，弃权 19，真图FP 10/80，Fake 94/120，纯生成 50/60，真实底图编辑 33/40，生成底图再编辑 11/20，局部Tampered None，局部FP None，调用 329，耗时 4271.2s。
- 历史 auto_deep：总体 156/200，弃权 17，真图FP 9/80，Fake 93/120，纯生成 50/60，真实底图编辑 32/40，生成底图再编辑 11/20，局部Tampered 28，局部FP 12，调用 532，耗时 16045.8s。
- 历史 fixed_deep：总体 166/200，弃权 2，真图FP 15/80，Fake 101/120，纯生成 50/60，真实底图编辑 39/40，生成底图再编辑 12/20，局部Tampered 50，局部FP 42，调用 600，耗时 11553.3s。

### 4.2 逐图得失（本轮 vs 历史同映射臂）

- F 自主快判 ↔ 历史 fast：总体新挽回 4、新丢失 3；新真图FP 0、移除 0；局部新挽回 0、丢失 0；新局部FP 0、移除 0。逐图明细见 `per_image.csv`/`cases.md`。
- G 自主深判 ↔ 历史 auto_deep：总体新挽回 7、新丢失 8；新真图FP 1、移除 2；局部新挽回 7、丢失 2；新局部FP 0、移除 5。逐图明细见 `per_image.csv`/`cases.md`。
- E 固定三专家深判 ↔ 历史 fixed_deep：总体新挽回 1、新丢失 2；新真图FP 2、移除 0；局部新挽回 0、丢失 3；新局部FP 0、移除 6。逐图明细见 `per_image.csv`/`cases.md`。

## 5. 产物索引

- `samples_200.json/csv`：锁定清单副本；`run_config.json`：运行配置；`PROGRESS.md`：阶段进度；`run.log`/`progress_state.json`：逐图进度日志；`batch{1..4}/experts/`：A/B/C 与缓存；`batch{1..4}/{D_fixed_dual,E_fixed_triple,F_fast,G_auto_deep}/`：记录与轨迹；`summary.json`、`per_image.csv`、`per_image.json`、`report.md`、`analysis.md`、`cases.md`：本轮汇总；`analysis/`：分阶段/分批快照；`reference_14112/`：历史对照源文件。

