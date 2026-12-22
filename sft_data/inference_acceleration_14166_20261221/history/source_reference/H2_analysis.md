# §14.142 七组横向评测分析（统计修正版 v2.1 · BA统一口径）

- 生成时间：2026-12-17T12:49:46；范围 batch 1..4，scope 200 张；统计版本 `v2.1_corrected_ba`；原始records/traces/专家测量未改、无重新推理。
- 旧版统计保留：`legacy_v1_14142/`（含v1 summary/report/analysis/cases/per_image/PROGRESS与旧脚本副本）。

## 1. 本轮统计修正口径
- 决策结果按总分母200拆分：correct（正确）/error（有效错误）/active_abstain（仅有效Uncertain主动弃权）/protocol_failure（verdict_validation_failed、no_parseable_conclusion、无效标签）/runtime_failure（记录缺失或运行失败）；无效裁决保留原始输出、不扣出分母、不计正确、不计主动弃权。
- 总体P/R/F1与局部P/R/F1的TP/FP/FN/TN、实际分子分母均记录于summary各metric的prf_inputs；**Balanced Accuracy统一口径**：TPR（正类召回）与TNR（负类召回）均以对应真值的全部样本为分母，弃权/协议失败/运行失败保留在分母中——总体TPR=TP/全部Fake(120)、TNR=真图正确/全部Real(80)；局部TPR=TP/全部编辑(60)、TNR=有效Not tampered/全部未编辑(140)；precision分母仍为有效预测正例(TP+FP)，F1由precision/recall按标准式获得。
- PROBE保留图级score>=0.5总体真假评测；另以 whole_image_generation=AI-generated(80) vs Real(120) 计算整图AI生成来源检测，不把两类编辑/生成子类混同。
- TruFor分开图级异常分数>=0.5判定（对local_manipulation真值）与异常图map>=0.5定位/响应；PIM无原生图级分数，map>=0.5统一称“存在高响应区域”，仅作高响应覆盖/未编辑比例/面积/峰值/定位，不称Tampered裁决；C的正式局部F1与最终Tampered子集N/A。
- 定位主分母=全部60张编辑图，缺失/无效预测区域IoU=0；bbox IoU>=0.1命中；专家原始热图命中、Agent实际调用专家热图命中、Agent最终输出区域命中、最终Tampered+定位正确、全部编辑IoU、非空区域IoU、最终Tampered子集IoU分列。Uncertain保留候选框计入Agent输出区域命中/全部及非空IoU，不计入最终Tampered子集或最终Tampered+定位正确。
- 自主调用按控制器事件+trace全量重分类（非仅上一条System消息）：模型自主首调、模型自主补测、控制器复核建议后模型自选、控制器协议/格式纠错后要求的动作（未指定专家）、固定程序安排、重复请求/跳过/不可用/失败/协议拒绝与实际执行；无法可靠区分单列（本轮0）。

## 2. 修正后的七组结果要点
- **A PROBE 单专家 总体**：正确 147/200（错误53、主动弃权0、协议失败0、运行失败0）；真图FP 8/80；Fake检出 75/120；P/R/F1 0.904/0.625/0.739；BA 0.762；确定准确率/覆盖率 0.735/1.000。
- **B TruFor 单专家 局部**（TruFor 图级异常分数>=0.5 判定）：TP 39/60、未编辑FP 16/140、未编辑Not tampered 124/140、编辑主动弃权 0、协议失败/全部 0/200；P/R/F1 0.709/0.650/0.678；正确/错误/主动弃权/协议失败 = 163/37/0/0。
- **D 固定双专家深判 总体**：正确 161/200（错误30、主动弃权9、协议失败0、运行失败0）；真图FP 13/80；Fake检出 97/120；P/R/F1 0.882/0.808/0.844；BA 0.804；确定准确率/覆盖率 0.843/0.955。
- **D 固定双专家深判 局部**（Agent 最终 local_manipulation）：TP 34/60、未编辑FP 12/140、未编辑Not tampered 116/140、编辑主动弃权 4、协议失败/全部 0/200；P/R/F1 0.739/0.567/0.641；正确/错误/主动弃权/协议失败 = 150/34/16/0。
- **E 固定三专家深判 总体**：正确 153/200（错误42、主动弃权2、协议失败3、运行失败0）；真图FP 28/80；Fake检出 102/120；P/R/F1 0.785/0.850/0.816；BA 0.744；确定准确率/覆盖率 0.785/0.975。
- **E 固定三专家深判 局部**（Agent 最终 local_manipulation）：TP 43/60、未编辑FP 38/140、未编辑Not tampered 89/140、编辑主动弃权 5、协议失败/全部 3/200；P/R/F1 0.531/0.717/0.610；正确/错误/主动弃权/协议失败 = 132/49/16/3。
- **F 自主快判 总体**：正确 160/200（错误24、主动弃权16、协议失败0、运行失败0）；真图FP 10/80；Fake检出 95/120；P/R/F1 0.905/0.792/0.844；BA 0.802；确定准确率/覆盖率 0.870/0.920。
- **G 自主深判 总体**：正确 150/200（错误25、主动弃权25、协议失败0、运行失败0）；真图FP 9/80；Fake检出 94/120；P/R/F1 0.913/0.783/0.843；BA 0.742；确定准确率/覆盖率 0.857/0.875。
- **G 自主深判 局部**（Agent 最终 local_manipulation）：TP 33/60、未编辑FP 11/140、未编辑Not tampered 92/140、编辑主动弃权 14、协议失败/全部 0/200；P/R/F1 0.750/0.550/0.635；正确/错误/主动弃权/协议失败 = 125/24/51/0。
- **A PROBE整图AI生成来源检测**：TP 61/80 AI-generated，FP 22/120 Real，准确率 0.795，P/R/F1 0.735/0.762/0.749，AUROC/AP 0.8900/0.8155。
- **C PIM存在高响应区域**：编辑图高响应覆盖 59/60，未编辑高响应比例 121/140，编辑/未编辑高响应面积均值 0.1703/0.0642，峰值均值 0.951/0.813，定位命中 49/60；不作正式篡改裁决。
- **定位（主分母60）**：B专家热图命中54/60；C PIM热图49/60；D专家原始57/已调54/Agent区域33/最终Tampered+定位33；E专家57/已调57/Agent区域39/最终Tampered+定位39；G专家57/已调54/Agent区域31/最终Tampered+定位30。全部编辑IoU B .5037/.4445、C .5054/.4405、D .3861/.3447、E .4880/.4336、G .3833/.3446；最终Tampered子集IoU B/C N/A、D .6814/.6082、E .6809/.6050、G .6717/.6039。
- **单专家对照**：PROBE总体147/200（Fake75/120、真图FP8/80、AUROC .8142），整图AI生成来源检测单列；TruFor图级异常分数判定TP39/FP16/FN21/TN124（正确163/200），异常图定位命中54/60；PIM高响应覆盖59/60、未编辑121/140、定位49/60，无总体裁决。

## 3. 五数据集对照
- 独立总体表见 `report.md` §3.1（每项分子/分母、N/A）、局部表§3.2、同时判对表§3.3、定位表§3.4。
- GenImage（n=40；{'Fake': 20, 'Real': 20}；{'Not tampered': 40}）：总体正确 D 37/40、E 32/40、F 38/40、G 35/40；编辑局部D/E/G检出 0/0、0/0、0/0；未编辑局部FP 5/40、15/40、5/40。
- MNW（n=40；{'Fake': 20, 'Real': 20}；{'Not tampered': 40}）：总体正确 D 37/40、E 36/40、F 36/40、G 34/40；编辑局部D/E/G检出 0/0、0/0、0/0；未编辑局部FP 2/40、9/40、3/40。
- AutoSplice（n=40；{'Real': 20, 'Fake': 20}；{'Not tampered': 20, 'Tampered': 20}）：总体正确 D 32/40、E 29/40、F 32/40、G 28/40；编辑局部D/E/G检出 14/20、14/20、10/20；未编辑局部FP 2/20、5/20、0/20。
- Columbia（n=40；{'Real': 20, 'Fake': 20}；{'Not tampered': 20, 'Tampered': 20}）：总体正确 D 32/40、E 30/40、F 30/40、G 31/40；编辑局部D/E/G检出 18/20、19/20、17/20；未编辑局部FP 1/20、5/20、0/20。
- EditBench（n=40；{'Fake': 40}；{'Not tampered': 20, 'Tampered': 20}）：总体正确 D 23/40、E 26/40、F 24/40、G 22/40；编辑局部D/E/G检出 2/20、10/20、6/20；未编辑局部FP 2/20、4/20、3/20。

## 4. 研究问题回答与结论

### Q1. Agent 能否提升单专家总体或局部能力？
- 总体：D 161/200（弃权9、协议失败0、真图FP13） vs A 147/200；F 160/200（弃权16、真图FP10）；E 153/200（弃权2、协议失败3、真图FP28）；G 150/200（弃权25、真图FP9）。A overall误报8、Fake检出75/120。
- 局部：D TP 34/60、FP 12/140；E TP 43/60、FP 38/140；G TP 33/60、FP 11/140；B图级异常分数>=0.5 TP39/FP16、C高响应覆盖59/60/未编辑高响应121/140。
- 结论：相对PROBE，D（+14，p=0.0288）与F（+13，p=0.0241）显著提升总体；E修正后+6不显著（p见第8节），G+3且弃权25。局部上Agent精确率/FP优于PIM高响应，但召回低于PIM/TruFor热图；Agent最终Tampered子集IoU高于单专家全编辑IoU，说明Agent判Tampered时定位更准但更保守。

### Q2. 自主调用能否在保持/提升准确率的同时减少调用与耗时？
- F：自主首调200次、自主补测3次、复核建议后自选120次；实际执行323（均1.615），缓存全流程均值30.7s，总体160/200。
- G：自主首调200次、自主补测2次、复核建议后自选214次、协议纠错后动作1次；实际执行417（均2.085），均值110.4s，总体150/200、弃权25。
- 结论：F快判用更少调用/时间达到与D基本持平的总体（160 vs 161，配对p=1.0）；G自主深判调用比E少但LAST CHECK复核/后追调带来214次复核建议后自选调用，耗时高于E（110.4s vs 91.8s），未同时实现省调用与保准确。自主“省调用/省时”只在快判路径成立。

### Q3. 第三专家PIM是否有互补价值？
- 定位互补：TruFor/PIM专家原始热图在60编辑图上 both46、仅TruFor8、仅PIM3、并集57、共同漏检3；PIM高响应覆盖59/60、未编辑高响应121/140，峰值在未编辑接近饱和（均值0.813），不能当总体真伪分数。
- D vs E：总体161 vs 153（协议失败3），局部TP34 vs 43，局部FP12 vs 38，真图FP13 vs 28；调用400 vs600，耗时57.8s vs91.8s。E的PIM同区采纳63/109、PIM独立发现132，未编辑高响应过滤Not tampered 88/139，仍局部FP38/140。
- 结论：PIM提供真实互补定位信息并把E局部召回从34提高到43（修正后），但局部FP12→38、真图FP13→28、总体161→153（非显著），净收益被假阳性和证据采纳校准抵消；PIM的价值需依赖更严格的采纳/排除规则，而非简单固定三专家调用。

### Q4. 自主深判相对快判多花成本买到了什么？
- F 160/200、弃权16、耗时均值30.7s；G 150/200、弃权25、耗时110.4s（3.60x），多了局部Tampered/定位与独立synthesis；G局部TP33/60、FP11/140、编辑局部弃权14；F vs G配对本轮F净胜+10（p=0.121）。
- 结论：当前深判额外成本未换回总体提升，且弃权从16升至25；换回的是局部能力、suspicious_regions与结构化报告/独立synthesis。若未来仅需总体真伪且重视成本，快判性价比更高；深判应先修证据采纳/结案校准而非继续加长调查。

### Q5. 主要瓶颈：专家能力、工具选择、证据采纳还是最终裁决？
- D/E/G编辑漏判（有效漏判，不含协议失败）：D 26 = 专家自身漏检3+未调用可命中0+已调用命中未采纳23；E 16 = 3+0+13（另协议失败编辑1）；G 27 = 3+0+24。专家自身仅漏检3/60、未调用可命中0；漏判主体是已调用专家命中但最终未采纳。
- E证实行采样/假阳性仍是问题：E未编辑高响应仍局部FP38/140、真图FP28/80；G高弃权25/200、局部弃权14/60且同区PIM样本0/11最终Tampered；说明最终裁决的证据权衡/拒答校准是主要瓶颈。

### Q6. SFT重点建议
- 优先训练“已调用专家命中但最终未判Tampered/局部Uncertain”的证据采纳与结案校准；区分同区强可靠性TruFor、PIM高响应与自然结构/水印反例，降低未编辑图假阳性。
- 校准主动性/弃权阈值：G过保守（25/200弃权/25.5%局部弃权）而E过激进（真图FP28/80、局部FP38/140）；SFT目标应是保持高召回的同时减少FP并缩小过度弃权。
- 对LAST CHECK/协议纠错触发的追调与报告层：保留既有独立synthesis与一致性约束，同时优化工具选择效率；快判保持低成本高确定准确率；200张不入训练集，SFT前先评审本轮基线。

## 5. 与§14.112历史对照

- F_fast ↔ fast（n=200）：总体新挽回 8/新丢失 8、新真图FP 0/移除 0、新主动弃权 8/移除 11、新协议失败 0；局部新挽回 0/丢失 0、新局部FP 0/移除 0、新局部协议失败 0。
- G_auto_deep ↔ auto_deep（n=200）：总体新挽回 11/新丢失 17、新真图FP 3/移除 3、新主动弃权 17/移除 9、新协议失败 0；局部新挽回 10/丢失 5、新局部FP 8/移除 9、新局部协议失败 0。
- E_fixed_triple ↔ fixed_deep（n=200）：总体新挽回 6/新丢失 19、新真图FP 13/移除 0、新主动弃权 2/移除 2、新协议失败 3；局部新挽回 4/丢失 11、新局部FP 16/移除 20、新局部协议失败 3。
- 历史配置/提示/证据路径/口径差异：base 176b0368 vs 5d8e603a；GPU NVIDIA GeForce RTX 4090 49,140 MiB (run_config) vs NVIDIA GeForce RTX 4080 SUPER, 32,760 MiB (actual environment)；fast prompt 27754 vs 当前; deep prompt 40758/1024 vs 44569/2048 + 独立synthesis；历史 §14.112：fast/auto_deep/fixed_deep；无 D 固定双专家臂、无冻结裁决后的独立 natural_report_v3 synthesis；历史 fixed_deep 为三专家固定；历史记录缺少本轮扩展的自主性细分/采纳审计/stage_timing/token/格式重试等字段，指标口径按本轮七组扩展（D/E/F/G 自主性、采纳归因、McNemar、synthesis 审计），数值不可直接等同于同口径增益。

## 6. 修正前后差异与结论影响

- v1→v2共 45 项数值差异，完整表见 `report.md` §10 与 `v1_v2_diff.md`/`v1_v2_diff.json`。
  - D_fixed_dual overall.balanced_accuracy: 0.8198 → 0.8042（同口径复核）
  - E_fixed_triple overall.correct: 154 → 153（无效裁决/协议失败/主动弃权拆分）
  - E_fixed_triple overall.abstain: 3 → 2（无效裁决/协议失败/主动弃权拆分）
  - E_fixed_triple overall.accuracy_with_abstain_denominator: 0.77 → 0.765（无效裁决/协议失败/主动弃权拆分）
  - E_fixed_triple overall.determined_accuracy: 0.7817 → 0.7846（无效裁决/协议失败/主动弃权拆分）
  - E_fixed_triple overall.coverage: 0.985 → 0.975（无效裁决/协议失败/主动弃权拆分）
  - E_fixed_triple overall.balanced_accuracy: 0.75 → 0.7437（无效裁决/协议失败/主动弃权拆分）
  - E_fixed_triple overall.error: 43 → 42（v1隐含error=n-correct-abstain（未单列协议失败））
  - E_fixed_triple overall.protocol_failure: 未单列(0) → 3（新增协议校验/无可解析/运行失败独立分类）
  - F_fast overall.balanced_accuracy: 0.8292 → 0.8021（同口径复核）
  - G_auto_deep overall.balanced_accuracy: 0.8224 → 0.7417（同口径复核）
  - D_fixed_dual local.balanced_accuracy: 0.7405 → 0.6976（同口径复核）
  - E_fixed_triple local.edited_detected: 44 → 43（无效裁决/协议失败/主动弃权拆分）
  - E_fixed_triple local.local_false_positive: 39 → 38（无效裁决/协议失败/主动弃权拆分）
  - E_fixed_triple local.local_abstain_all: 17 → 16（无效裁决/协议失败/主动弃权拆分）
  - E_fixed_triple local.precision: 0.5301 → 0.5309（无效裁决/协议失败/主动弃权拆分）
  - E_fixed_triple local.recall: 0.7333 → 0.7167（无效裁决/协议失败/主动弃权拆分）
  - E_fixed_triple local.f1: 0.6154 → 0.6099（无效裁决/协议失败/主动弃权拆分）
  - E_fixed_triple local.balanced_accuracy: 0.7274 → 0.6762（无效裁决/协议失败/主动弃权拆分）
  - E_fixed_triple local.correct: 133 → 132（v1正确=局部TP+未编辑Not tampered；不扣协议失败）
  - E_fixed_triple local.error: 50 → 49（v1隐含error=n-正确-局部弃权（未单列协议失败））
  - E_fixed_triple local.protocol_failure: 未单列(0) → 3（新增协议校验/无可解析/运行失败独立分类）
  - G_auto_deep local.balanced_accuracy: 0.7357 → 0.6036（同口径复核）
  - C_pim localization.all_edited_iou_bbox_primary: 0.514 → 0.5054（C主口径改为全60编辑图zero-imputed；非空预测区域另列）
  - C_pim localization.all_edited_iou_mask_primary: 0.4479 → 0.4405（C主口径改为全60编辑图zero-imputed；非空预测区域另列）
  - E_fixed_triple localization.edited_localization_hit: 40 → 39（有效裁决输出区域命中；E invalid排除）
  - E_fixed_triple localization.final_tampered_and_localization_correct: 40 → 39（无效裁决不计入）
  - E_fixed_triple localization.all_edited_iou_bbox_mean: 0.4987 → 0.488（无效预测区域IoU计0）
  - E_fixed_triple localization.all_edited_iou_mask_mean: 0.4434 → 0.4336（无效预测区域IoU计0）
  - E_fixed_triple localization.final_tampered_subset_iou_bbox_mean: 0.6801 → 0.6809（无效裁决排除）
  - E_fixed_triple localization.final_tampered_subset_iou_mask_mean: 0.6046 → 0.605（无效裁决排除）
  - E_fixed_triple localization.final_tampered_subset_n: 44 → 43（无效裁决排除）
  - A_probe vs E_fixed_triple paired_overall.b/c and p: 23/30 p=0.4101027164 → 24/30 p=0.4966174353（无效裁决不再计正确）
  - B_trufor vs E_fixed_triple paired_local.b/c and p: 43/13 p=7.333218397e-05 → 43/12 p=3.305376473e-05（无效裁决不再计正确）
  - D_fixed_dual vs E_fixed_triple paired_local.b/c and p: 39/22 p=0.0396170149 → 39/21 p=0.02734013387（无效裁决不再计正确）
  - D_fixed_dual vs E_fixed_triple paired_overall.b/c and p: 18/11 p=0.2649308965 → 19/11 p=0.2004884221（无效裁决不再计正确）
  - E_fixed_triple vs F_fast paired_overall.b/c and p: 15/21 p=0.4050322461 → 15/22 p=0.3240086001（无效裁决不再计正确）
  - E_fixed_triple vs G_auto_deep paired_local.b/c and p: 41/33 p=0.4159851975 → 40/33 p=0.4827885568（无效裁决不再计正确）
  - E_fixed_triple vs G_auto_deep paired_overall.b/c and p: 20/16 p=0.617719317 → 20/17 p=0.7428293587（无效裁决不再计正确）
  - E_fixed_triple historical_paired.local_new_correct: 5 → 4（无效裁决/新口径重算逐图得失）
  - E_fixed_triple historical_paired.local_new_fp: 17 → 16（无效裁决/新口径重算逐图得失）
  - E_fixed_triple historical_paired.new_abstain: 3 → 2（无效裁决/新口径重算逐图得失）
  - E_fixed_triple historical_paired.new_local_protocol_failure: 0 → 3（无效裁决/新口径重算逐图得失）
  - E_fixed_triple historical_paired.new_overall_protocol_failure: 0 → 3（无效裁决/新口径重算逐图得失）
  - E_fixed_triple historical_paired.overall_lost_correct: 18 → 19（无效裁决/新口径重算逐图得失）
- **结论是否改变**：核心结论不变——D/F总体最高；E高召回但高假阳性且新增协议校验失败计数；G弃权/耗时最高；PIM互补存在但净收益被假阳性/采纳抵消；主要瓶颈为证据采纳与裁决校准；快判成本最低、深判相对快判成本收益不划算。E总体正确154→153、主动弃权3→2、协议失败0→3、错误43→42；E局部TP44→43、FP39→38、局部正确133→132、协议失败0→3；BA统一为全部真值分母后，总体BA A .7625、D .8042、E .7437、F .8021、G .7417，局部BA B .7679、D .6976、E .6762、G .6036（较v1变化见v1_v2_diff）；其余六组正式裁决/局部计数原始数值不变（C PIM定位主口径按全60 zero-imputed重述为.5054/.4405），PIM/TruFor/定位/自主统计的语义与表格结构修正不改变核心实验结论。

## 7. 交付与文件索引

- `summary.json`（v2 corrected）、`per_image.csv/json`（修正后逐图结果+raw字段+outcome）、`report.md`、`analysis.md`、`cases.md`、`v1_v2_diff.md/json`；旧版：`legacy_v1_14142/`。
- 脚本：`scripts/analyze_base200_14142.py`（修正版v2）；旧版脚本保留 `scripts/analyze_base200_14142_v1.py` 与 `legacy_v1_14142/analyze_base200_14142_v1.py`。

