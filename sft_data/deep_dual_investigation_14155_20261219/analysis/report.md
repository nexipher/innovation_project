# §14.155 深判调查结束语义与空间证据引用一致性——代表样本与完整60图四组对照

- 生成时间：2026-12-20T00:57:42；分支 `codex/deep-investigation-state`；真值来自 §14.152 `combined_60/samples_60.json`（原始 60 图，Real24/Fake36、edited18/unedited42）。
- A=§14.141 正式 main 深判基线；B=§14.149 双调查目标版本；C=§14.152 首调/局部证据融合版本；D=§14.155 当前版本（含 §14.154 一致性/预算修复）。
- D 配置与 §14.152/§14.154 相同：Qwen3-VL-8B-Instruct Base `0c351dd0`，BF16/greedy/non-thinking，JPEG-q95，PROBE/TruFor/PIM 原专家/阈值/baseline60 缓存，分离阶段、FIRST LOOK、LAST CHECK、candidate exclusion、独立 synthesis，turn budget 9、expert limit 5、max_new_tokens 2048；只改 §14.155 调查结束提示、证据包区域角色/deep hint 与空间引用检查。
- 覆盖：A/B/C/D 各 60/60/60/60 records；D 缺失 []，多余 []。
- D prompt/artifact 核验：不匹配数 0；调查系统提示 hash `f97df71b6efa5d2d`（§14.152 为 `59b81f8413427d85`），base/formal 提示保持 `eb2ffa1a5ff4169e`/`e8a1db02d24f8b73` 不变，LAST CHECK 返回模板更新为 `38c3cab14ecafb5b`。
- 代表32门禁：32 样本，failures=0，artifact mismatch=0；validation=`{'pass': 28, 'pass_after_correction': 4}`，synthesis 完成 32/32，协议违规 0，预算耗尽/强制结案 0/0。门禁后按用户授权继续补跑剩余28张；完整60对照如下。

## 1. 判定与定位（完整60 A/B/C/D）

| 指标 | A main | B 14.149 | C 14.152 | D 14.155 |
|---|---|---|---|---|
| 总体正确率 | 53/60=0.8833 | 48/60=0.8000 | 50/60=0.8333 | 48/60=0.8000 |
| 总体 Balanced Accuracy | 0.8680 | 0.7847 | 0.8125 | 0.7778 |
| 真图正确/FP/弃权 | 19/2/3 | 17/3/4 | 17/3/4 | 16/2/6 |
| 总体弃权数 | 4 | 7 | 6 | 10 |
| 局部正确率 | 42/60=0.7000 | 33/60=0.5500 | 38/60=0.6333 | 30/60=0.5000 |
| 局部 Balanced Accuracy | 0.6905 | 0.5675 | 0.6428 | 0.5159 |
| 编辑 Tampered 检出/漏检/弃权 | 12/5/1 | 11/4/3 | 12/2/4 | 10/1/7 |
| 未编辑正确/局部FP/弃权 | 30/3/9 | 22/6/14 | 26/8/8 | 20/6/16 |
| 总体与局部同时正确 | 40 | 31 | 35 | 30 |
| mask-bbox IoU | 0.4578 | 0.4074 | 0.4776 | 0.4379 |
| mask-pixel IoU | 0.4079 | 0.3554 | 0.4109 | 0.3699 |
| 定位命中 pixel/bbox>=.1 | 12/12 | 10/10 | 11/11 | 9/9 |
| 局部 Tampered 且定位正确 | 12 | 10 | 11 | 9 |
| 专家调用均值/模型轮次均值 | 2.05/4.87 | 2.90/6.83 | 2.57/7.03 | 2.58/7.08 |
| 校验失败 | 0 | 3 | 1 | 0 |
| synthesis 完成 | 60 | 57 | 59 | 60 |

### 1.1 代表32 / 剩余28 与原16 / 剩余44

| 层 | 组 | 总体正确 | 局部正确 | both | 真图FP | 编辑Tampered检出 | 未编辑局部FP | 局部弃权 | bbox IoU | pixel IoU |
|---|---|---|---|---|---|---|---|---|---|---|
| representative32 | A | 28/32 | 21/32 | 19/32 | 0/7 | 10/15 | 2/17 | 5 | 0.4873 | 0.4239 |
| representative32 | B | 26/32 | 17/32 | 16/32 | 1/7 | 9/15 | 3/17 | 9 | 0.4324 | 0.3664 |
| representative32 | C | 25/32 | 13/32 | 12/32 | 2/7 | 11/15 | 8/17 | 11 | 0.5349 | 0.4516 |
| representative32 | D | 25/32 | 14/32 | 14/32 | 1/7 | 9/15 | 5/17 | 13 | 0.4822 | 0.4010 |
| remaining28 | A | 25/28 | 21/28 | 21/28 | 2/17 | 2/3 | 1/25 | 5 | 0.3104 | 0.3280 |
| remaining28 | B | 22/28 | 16/28 | 15/28 | 2/17 | 2/3 | 3/25 | 8 | 0.2826 | 0.3005 |
| remaining28 | C | 25/28 | 25/28 | 23/28 | 1/17 | 1/3 | 0/25 | 1 | 0.1911 | 0.2073 |
| remaining28 | D | 23/28 | 16/28 | 16/28 | 1/17 | 1/3 | 1/25 | 10 | 0.2166 | 0.2149 |
| old16 | A | 14/16 | 8/16 | 8/16 | 0/4 | 4/8 | 1/8 | 4 | 0.3256 | 0.2768 |
| old16 | B | 13/16 | 8/16 | 7/16 | 1/4 | 4/8 | 1/8 | 5 | 0.3097 | 0.2512 |
| old16 | C | 13/16 | 5/16 | 5/16 | 0/4 | 4/8 | 2/8 | 9 | 0.3005 | 0.2410 |
| old16 | D | 13/16 | 7/16 | 7/16 | 0/4 | 4/8 | 1/8 | 8 | 0.3349 | 0.2513 |
| rest44 | A | 39/44 | 34/44 | 32/44 | 2/20 | 8/10 | 2/34 | 6 | 0.5636 | 0.5128 |
| rest44 | B | 35/44 | 25/44 | 24/44 | 2/20 | 7/10 | 5/34 | 12 | 0.4855 | 0.4389 |
| rest44 | C | 37/44 | 33/44 | 30/44 | 3/20 | 8/10 | 6/34 | 3 | 0.6194 | 0.5467 |
| rest44 | D | 35/44 | 23/44 | 23/44 | 2/20 | 6/10 | 5/34 | 15 | 0.5203 | 0.4648 |

### 1.2 五数据集（完整60，弃权计入分母）

| 数据集 | 组 | n | 总体正确 | 总体BA | 真图FP | 总体弃权 | 局部正确 | 局部BA | 编辑Tampered检出 | 未编辑局部FP | 局部弃权 | both | bbox IoU | pixel IoU | 定位命中(pixel≥.1) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| AutoSplice | A | 12 | 9/12=0.7500 | 0.7500 | 1 | 2 | 7/12=0.5833 | 0.5834 | 3/6 | 0/6 | 2 | 6 | 0.2717 | 0.2452 | 3 |
| Columbia | A | 12 | 12/12=1.0000 | 1.0000 | 0 | 0 | 10/12=0.8333 | 0.8334 | 6/6 | 0/6 | 2 | 10 | 0.8751 | 0.7516 | 6 |
| EditBench | A | 12 | 11/12=0.9167 | N/A | 0 | 0 | 7/12=0.5833 | 0.5834 | 3/6 | 1/6 | 2 | 6 | 0.2266 | 0.2269 | 3 |
| GenImage | A | 12 | 10/12=0.8333 | 0.8333 | 0 | 2 | 7/12=0.5833 | N/A | 0/0 | 1/12 | 4 | 7 | N/A | N/A | 0 |
| MNW | A | 12 | 11/12=0.9167 | 0.9166 | 1 | 0 | 11/12=0.9167 | N/A | 0/0 | 1/12 | 0 | 11 | N/A | N/A | 0 |
| AutoSplice | B | 12 | 7/12=0.5833 | 0.5833 | 1 | 3 | 4/12=0.3333 | 0.3333 | 2/6 | 0/6 | 6 | 4 | 0.1407 | 0.1083 | 1 |
| Columbia | B | 12 | 10/12=0.8333 | 0.8334 | 0 | 1 | 9/12=0.7500 | 0.7500 | 5/6 | 0/6 | 2 | 8 | 0.8155 | 0.6912 | 5 |
| EditBench | B | 12 | 11/12=0.9167 | N/A | 0 | 1 | 7/12=0.5833 | 0.5834 | 4/6 | 2/6 | 2 | 7 | 0.2660 | 0.2669 | 4 |
| GenImage | B | 12 | 9/12=0.7500 | 0.7500 | 2 | 1 | 5/12=0.4167 | N/A | 0/0 | 3/12 | 4 | 5 | N/A | N/A | 0 |
| MNW | B | 12 | 11/12=0.9167 | 0.9166 | 0 | 1 | 8/12=0.6667 | N/A | 0/0 | 1/12 | 3 | 7 | N/A | N/A | 0 |
| AutoSplice | C | 12 | 9/12=0.7500 | 0.7500 | 1 | 2 | 8/12=0.6667 | 0.6667 | 4/6 | 0/6 | 4 | 7 | 0.4110 | 0.3331 | 3 |
| Columbia | C | 12 | 10/12=0.8333 | 0.8334 | 0 | 1 | 11/12=0.9167 | 0.9166 | 5/6 | 0/6 | 0 | 10 | 0.8140 | 0.6928 | 5 |
| EditBench | C | 12 | 12/12=1.0000 | N/A | 0 | 0 | 5/12=0.4167 | 0.4166 | 3/6 | 3/6 | 3 | 5 | 0.2079 | 0.2068 | 3 |
| GenImage | C | 12 | 8/12=0.6667 | 0.6666 | 2 | 2 | 5/12=0.4167 | N/A | 0/0 | 3/12 | 4 | 4 | N/A | N/A | 0 |
| MNW | C | 12 | 11/12=0.9167 | 0.9166 | 0 | 1 | 9/12=0.7500 | N/A | 0/0 | 2/12 | 1 | 9 | N/A | N/A | 0 |
| AutoSplice | D | 12 | 9/12=0.7500 | 0.7500 | 1 | 2 | 7/12=0.5833 | 0.5834 | 4/6 | 0/6 | 5 | 7 | 0.3915 | 0.3096 | 3 |
| Columbia | D | 12 | 11/12=0.9167 | 0.9166 | 0 | 1 | 11/12=0.9167 | 0.9166 | 5/6 | 0/6 | 1 | 11 | 0.8140 | 0.6928 | 5 |
| EditBench | D | 12 | 10/12=0.8333 | N/A | 0 | 2 | 3/12=0.2500 | 0.2500 | 1/6 | 2/6 | 6 | 3 | 0.1083 | 0.1074 | 1 |
| GenImage | D | 12 | 8/12=0.6667 | 0.6666 | 1 | 3 | 4/12=0.3333 | N/A | 0/0 | 2/12 | 6 | 4 | N/A | N/A | 0 |
| MNW | D | 12 | 10/12=0.8333 | 0.8334 | 0 | 2 | 5/12=0.4167 | N/A | 0/0 | 2/12 | 5 | 5 | N/A | N/A | 0 |

### 1.3 真值分组（Real/Fake、edited/unedited）

| 分组 | A | B | C | D |
|---|---|---|---|---|
| label:Real | 总体19/24, 局部17/24, both 16/24 | 总体17/24, 局部16/24, both 15/24 | 总体17/24, 局部18/24, both 17/24 | 总体16/24, 局部16/24, both 16/24 |
| label:Fake | 总体34/36, 局部25/36, both 24/36 | 总体31/36, 局部17/36, both 16/36 | 总体33/36, 局部20/36, both 18/36 | 总体32/36, 局部14/36, both 14/36 |
| local:Tampered | 总体18/18, 局部12/18, both 12/18 | 总体15/18, 局部11/18, both 10/18 | 总体16/18, 局部12/18, both 11/18 | 总体15/18, 局部10/18, both 10/18 |
| local:Not tampered | 总体35/42, 局部30/42, both 28/42 | 总体33/42, 局部22/42, both 21/42 | 总体34/42, 局部26/42, both 24/42 | 总体33/42, 局部20/42, both 20/42 |

### 1.4 弃权拆分（完整60，分母含弃权；区分主动弃权/校验失败/系统执行失败/运行失败）

| 组 | 总体 弃权/主动/校验/系统/其他/运行失败 | 局部 弃权/主动/校验/系统/其他/运行失败 | 总体弃权原因 | 局部弃权原因 |
|---|---|---|---|---|
| A | 4/0/0/0/4/0 | 10/0/0/0/10/0 | {"None": 4} | {"None": 10} |
| B | 7/4/3/0/0/0 | 17/17/0/0/0/0 | {"format_failure": 3, "low_reliability": 2, "ambiguous_response": 1, "other": 1} | {"other": 5, "ambiguous_response": 3, "low_reliability": 9} |
| C | 6/5/1/0/0/0 | 12/12/0/0/0/0 | {"other": 1, "unmeasured": 2, "insufficient_coverage": 1, "low_reliability": 1, "format_failure": 1} | {"unmeasured": 1, "insufficient_coverage": 5, "low_reliability": 4, "conflicting_evidence": 1, "ambiguous_response": 1} |
| D | 10/10/0/0/0/0 | 23/23/0/0/0/0 | {"insufficient_coverage": 1, "low_reliability": 5, "other": 2, "ambiguous_response": 1, "unmeasured": 1} | {"low_reliability": 10, "ambiguous_response": 3, "other": 5, "insufficient_coverage": 3, "conflicting_evidence": 1, "unmeasured": 1} |

- 说明：A/B/C 的历史记录若无 `abstention_kind` 归档，拆分按缺省归入 other；运行失败指缺失记录，计入期望样本分母但不在 records 中。

## 2. 调查自主性、首次 finish 与 LAST CHECK 依赖

| 组 | 首调 probe/trufor/pim | 具体局部疑点局部首调率 | 明确局部疑点局部首调率 | 首裁前整体已测 | 首裁前局部已测 | 首裁前两维已测 | PIM调用率 | 主动补测样本 | LC后补测样本 | LC返回样本 |
|---|---|---|---|---|---|---|---|---|---|---|
| A | 55/5/0 | 0.2174 | 0.5000 | N/A | N/A | N/A | 0.1333 | N/A | N/A | N/A |
| B | 59/1/0 | 0.0476 | 0.2500 | 59 | 41 | 40 | 0.9000 | 40 | 23 | 23 |
| C | 42/15/3 | 0.7727 | 1.0000 | 46 | 26 | 12 | 0.7667 | 24 | 37 | 39 |
| D | 40/20/0 | 0.9000 | 1.0000 | 44 | 28 | 12 | 0.7667 | 27 | 38 | 40 |

| 组 | 首finish前调用分布 | 1/2/3+调用即finish | 仅整体/仅局部/两者/均未测 | probe首调后主动补局部率 | 局部首调单专家直接结束 | 首裁前主动补测样本 | 主动补测次数 | LC返回次数 | LC后补测次数 |
|---|---|---|---|---|---|---|---|---|---|
| B | {"1": 20, "2": 9, "3": 31} | 20/9/31 | 19/1/40/0 | 0.6780 | 0 | 40 | 71 | 26 | 43 |
| C | {"1": 36, "2": 15, "3": 9} | 36/15/9 | 34/14/12/0 | 0.1905 | 2 | 24 | 33 | 50 | 61 |
| D | {"1": 33, "2": 17, "3": 10} | 33/17/10 | 32/16/12/0 | 0.2000 | 1 | 27 | 37 | 48 | 58 |

### 2.1 首次 finish 文本语义（D vs C）

| 组 | 可用n | 同时提到两目标 | 提到充分证据 | 提到歧义/不确定 | 提到未测 | 提到不可用/失败 | 未测局部却写成未发现局部编辑 |
|---|---|---|---|---|---|---|---|
| C | 60 | 60/60=100.0% | 11/60=18.3% | 2/60=3.3% | 33/60=55.0% | 0/60=0.0% | 5 |
| D | 60 | 60/60=100.0% | 58/60=96.7% | 27/60=45.0% | 48/60=80.0% | 8/60=13.3% | 0 |

### 2.2 主动/被动补测与改判

| 组 | 主动补测样本 | 主动补测次数 | 主动样本总体最终正确 | 主动样本局部最终正确 | 被动(LC后)补测样本 | 被动-总体改对/改错/不变 | 被动-局部改对/改错/不变 |
|---|---|---|---|---|---|---|---|
| C | 24 | 33 | 18/24 | 13/24 | 37 | {"unchanged": 32, "changed_noncorrect": 1, "improved": 4} | {"unchanged": 29, "worsened": 1, "changed_noncorrect": 3, "improved": 4} |
| D | 27 | 37 | 19/27 | 11/27 | 38 | {"unchanged": 36, "improved": 2} | {"unchanged": 33, "changed_noncorrect": 1, "improved": 3, "worsened": 1} |

- 说明：主动补测发生在首次正式裁决之前，没有补测前正式标签，不能反事实推断“改对/改错”；上表主动列只报告样本/调用数与最终结果。被动补测按首次正式裁决→最终裁决的正确性变化统计。

### 2.3 首调 PROBE 后直接 finish 与 LAST CHECK 拉回

| 组 | 仅PROBE首finish样本 | 其中被LC拉回样本 | 拉回率 | 局部未测且LC返回样本 | LC返回样本总数 | LC返回次数 |
|---|---|---|---|---|---|---|
| B | 19 | 19 | 1.0000 | 19 | 23 | 26 |
| C | 34 | 34 | 1.0000 | 34 | 39 | 50 |
| D | 32 | 32 | 1.0000 | 32 | 40 | 48 |

| 组 | LC后新finish仍称局部未测但实际已测 | LC前后finish理由文本完全相同 | 样本 |
|---|---|---|---|
| B | 0 | 0 | [] |
| C | 3 | 2 | ['genimage__Wukong__425_wukong_image188__q95', 'autosplice__44747__edited', 'autosplice__67476__edited'] |
| D | 2 | 3 | ['mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95', 'autosplice__63067__edited'] |

## 3. 证据采纳与空间引用一致性

| 组 | 强 TruFor 采纳率 | 双专家同区采纳率 | 强 PIM 采纳率 | 强PIM采纳候选 | PIM定位改善未采纳 | 图级/峰值误引用样本 | 低PROBE+局部Tampered冲突 | 无强TruFor采纳的Tampered样本 | 无强TruFor采纳的未编辑局部FP |
|---|---|---|---|---|---|---|---|---|---|
| A | 0.5294 | 0.0000 | 0.0000 | 0 | 0 | 5 | 0 | 6 | 1 |
| B | 0.4706 | 0.4737 | 0.5714 | 4 | 1 | 0 | 1 | 9 | 4 |
| C | 0.6471 | 0.6500 | 1.0000 | 7 | 1 | 3 | 1 | 9 | 4 |
| D | 0.4706 | 0.5263 | 0.5556 | 5 | 0 | 0 | 0 | 8 | 5 |

### 3.0 中低可靠性/非强候选采纳与误报

| 组 | 候选总数 | 强候选采纳(任意专家) | 非强候选采纳 | 非强采纳-编辑图正确 | 非强采纳-编辑图误检 | 非强采纳-未编辑图FP候选 | 非强采纳未编辑FP样本 | 强候选采纳-未编辑图FP候选 |
|---|---|---|---|---|---|---|---|---|
| A | 152 | 9/18=0.5000 | 6/134=0.0448 | 4 | 0 | 2 | ['genimage__SD15__836_sdv5_00039__q95', 'mnw__Real__DIV2K_valid_HR__0857__q95'] | 2 |
| B | 204 | 9/20=0.4500 | 9/184=0.0489 | 6 | 0 | 3 | ['eb_gen_045_letter_style_outdoor__original', 'genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95', 'genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95'] | 3 |
| C | 193 | 14/20=0.7000 | 4/173=0.0231 | 3 | 0 | 1 | ['genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95'] | 6 |
| D | 192 | 9/21=0.4286 | 6/171=0.0351 | 3 | 0 | 3 | ['genimage__ADM__161_adm_85__q95', 'genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95', 'mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95'] | 2 |

- 说明：非强候选指 `is_strong_candidate=false`（中低可靠性或响应未达强档），仍被最终局部 Tampered 区域引用；按候选计数，样本列表已去重。

### 3.1 D 空间引用检查触发、修正与合理区域扩展

- 触发空间引用一致性复核的样本：8/60；LAST CHECK spatial_citation 检查条数：10；触发代码：`{'evidence_candidate_mismatch': 4, 'text_structured_same_region_conflict': 2, 'different_region_cited_as_same_region_support': 1, 'bbox_candidate_mismatch': 1, 'same_region_citation': 1}`。
- 模型修正并最终通过：4 样本 `['genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95', 'autosplice__67476__edited', 'eb_gen_026_bird__edited', 'eb_gen_016_letter_style_real__original']`；最终仍存在空间引用问题：2 样本 `['mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95', 'eb_gen_026_bird__original']`；最终代码：`{'text_structured_same_region_conflict': 1, 'different_region_cited_as_same_region_support': 1}`。
- 最终可疑区域类别：`{'matched_candidate': 24, 'semantic_expansion_explained': 1}`；请求区域低响应样本 7 个 `['genimage__SD14__977_sdv4_00143__q95', 'autosplice__55762__edited', 'columbia__canong3_kodakdcs330_sub_18__edited', 'columbia__canong3_canonxt_sub_15__edited', 'eb_gen_081_ostrich__edited', 'eb_gen_026_bird__original', 'eb_gen_016_letter_style_real__original']`；最终区域与引用候选明显分离样本 0 个 `[]`；合理语义扩展（含解释）样本 1 个 `['eb_gen_026_bird__original']`。
- PIM 复核实际收益：新增候选事件 60，采纳 8；PIM-only 事件 48，采纳 2；重新定位事件 12，采纳 6；定位改善 1，其中未采纳 0；PIM 未确认导致降级可疑 ['genimage__SD15__836_sdv5_00039__q95', 'genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95', 'genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95'] 样本。
- PIM 在强 TruFor 之后仍调用（低价值复核代理）：14 样本 `['genimage__SD15__836_sdv5_00039__q95', 'genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95', 'genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95', 'autosplice__44747__edited', 'columbia__canonxt_kodakdcs330_sub_19__edited', 'columbia__canonxt_kodakdcs330_sub_11__edited', 'columbia__canong3_kodakdcs330_sub_18__edited', 'columbia__canong3_kodakdcs330_sub_13__edited', 'eb_gen_081_ostrich__original', 'eb_gen_081_ostrich__edited', 'eb_gen_026_bird__original', 'eb_gen_026_bird__edited', 'eb_gen_016_letter_style_real__original', 'eb_gen_024_cat__original']`；主动 PIM 复核（非首调）25 样本/25 次。

#### 3.1.1 D 空间相关样本逐图

| sample_id | GT 总体/局部 | D | 触发codes | 修正 | 最终未解决 | 最终codes | 区域类别 | 请求区低响应 | 合理扩展 | 最终区域/引用分离 |
|---|---|---|---|---|---|---|---|---|---|---|
| genimage__SD14__977_sdv4_00143__q95 | Fake/Not tampered | Fake/Uncertain | [] | False | False | [] | ['matched_candidate'] | True | False | False |
| genimage__SD15__836_sdv5_00039__q95 | Fake/Not tampered | Fake/Uncertain | ['evidence_candidate_mismatch'] | False | False | [] | ['matched_candidate'] | False | False | False |
| genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95 | Real/Not tampered | Fake/Tampered | ['evidence_candidate_mismatch'] | True | False | [] | ['matched_candidate'] | False | False | False |
| mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95 | Fake/Not tampered | Fake/Tampered | ['text_structured_same_region_conflict'] | False | True | ['text_structured_same_region_conflict'] | ['matched_candidate'] | False | False | False |
| autosplice__67476__edited | Fake/Tampered | Fake/Tampered | ['evidence_candidate_mismatch'] | True | False | [] | ['matched_candidate'] | False | False | False |
| autosplice__55762__edited | Fake/Tampered | Fake/Tampered | [] | False | False | [] | ['matched_candidate'] | True | False | False |
| columbia__canong3_kodakdcs330_sub_18__edited | Fake/Tampered | Fake/Tampered | [] | False | False | [] | ['matched_candidate'] | True | False | False |
| columbia__canong3_canonxt_sub_15__edited | Fake/Tampered | Uncertain/Uncertain | [] | False | False | [] | ['matched_candidate', 'matched_candidate'] | True | False | False |
| eb_gen_081_ostrich__edited | Fake/Tampered | Fake/Tampered | ['text_structured_same_region_conflict'] | False | False | [] | ['matched_candidate'] | True | False | False |
| eb_gen_026_bird__original | Fake/Not tampered | Fake/Tampered | ['different_region_cited_as_same_region_support'] | False | True | ['different_region_cited_as_same_region_support'] | ['semantic_expansion_explained'] | True | True | False |
| eb_gen_026_bird__edited | Fake/Tampered | Fake/Uncertain | ['bbox_candidate_mismatch', 'evidence_candidate_mismatch'] | True | False | [] | [] | False | False | False |
| eb_gen_016_letter_style_real__original | Fake/Not tampered | Fake/Tampered | ['same_region_citation'] | True | False | [] | ['matched_candidate'] | True | False | False |

### 3.2 §14.153 8 张局部 FP 逐图变化

| sample_id | GT | A | B | C | D | C→D |
|---|---|---|---|---|---|---|
| eb_gen_016_letter_style_real__original | Fake/Not tampered | Real/Not tampered | Uncertain/Tampered | Fake/Tampered | Fake/Tampered | Fake/Tampered->Fake/Tampered |
| eb_gen_026_bird__original | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | Fake/Tampered | Fake/Tampered | Fake/Tampered->Fake/Tampered |
| eb_gen_081_ostrich__original | Fake/Not tampered | Fake/Tampered | Fake/Not tampered | Fake/Tampered | Fake/Not tampered | Fake/Tampered->Fake/Not tampered |
| genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95 | Real/Not tampered | Real/Not tampered | Real/Not tampered | Fake/Tampered | Uncertain/Uncertain | Fake/Tampered->Uncertain/Uncertain |
| genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95 | Real/Not tampered | Real/Not tampered | Real/Not tampered | Fake/Tampered | Fake/Tampered | Fake/Tampered->Fake/Tampered |
| genimage__SD15__836_sdv5_00039__q95 | Fake/Not tampered | Fake/Tampered | Fake/Uncertain | Fake/Tampered | Fake/Uncertain | Fake/Tampered->Fake/Uncertain |
| mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95 | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Fake/Tampered | Fake/Uncertain | Fake/Tampered->Fake/Uncertain |
| mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95 | Fake/Not tampered | Fake/Not tampered | Fake/Tampered | Fake/Tampered | Fake/Tampered | Fake/Tampered->Fake/Tampered |

- C 未编辑局部 FP：8 → D：6；C→D 解决 FP：`['eb_gen_081_ostrich__original', 'genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95', 'genimage__SD15__836_sdv5_00039__q95', 'mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95']`；D 新增 FP：`['genimage__ADM__161_adm_85__q95', 'mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95']`。
- C 编辑严格漏检（local=Not tampered）：2 → D：1；解决：`['columbia__canong3_canonxt_sub_15__edited']`；新增严格漏检：`[]`。
- C 编辑局部弃权（local=Uncertain）：4 → D：7；弃权→Tampered：`['autosplice__67476__edited']`；Tampered→弃权：`['autosplice__63067__edited', 'columbia__canong3_canonxt_sub_15__edited', 'eb_gen_016_letter_style_real__edited', 'eb_gen_026_bird__edited']`。

## 4. 工程稳定性与成本（完整60）

| 组 | 专家调用均值 | 模型轮次均值 | 输入token | 输出token | 调查+裁决+复核耗时s | synthesis耗时s | 端到端s | 格式重试 | 截断 | 协议违规 | 校验失败 | synthesis完成率 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 2.05 | 4.87 | 4869473 | 123111 | 106.5 | 10.4 | 117.0 | 9 | 9 | 0 | 0 | 1.0000 |
| B | 2.90 | 6.83 | 8621115 | 209578 | 197.2 | 11.9 | 209.2 | 19 | 19 | 0 | 3 | 0.9500 |
| C | 2.57 | 7.03 | 9022611 | 159168 | 167.0 | 11.5 | 178.6 | 6 | 4 | 1 | 1 | 0.9833 |
| D | 2.58 | 7.08 | 10352488 | 206851 | 214.3 | 12.6 | 227.0 | 21 | 18 | 2 | 0 | 1.0000 |

### 4.0.1 三位专家实际调用次数（完整60）

| 组 | PROBE 次数/每样本均值/调用率 | TruFor 次数/每样本均值/调用率 | PIM 次数/每样本均值/调用率 | 专家合计/每样本均值 |
|---|---|---|---|---|
| A | 55/0.9167/0.9167 | 60/1.0/1.0000 | 8/0.1333/0.1333 | 123/2.05 |
| B | 60/1.0/1.0000 | 60/1.0/1.0000 | 54/0.9/0.9000 | 174/2.90 |
| C | 49/0.8167/0.8167 | 59/0.9833/0.9833 | 46/0.7667/0.7667 | 154/2.57 |
| D | 50/0.8333/0.8333 | 59/0.9833/0.9833 | 46/0.7667/0.7667 | 155/2.58 |

### 4.1 分阶段 token 与 synthesis 成本（B/C/D 可通过 phase_model_stats 拆分；A 历史格式无 phase 字段为 N/A；synthesis 四组均可统计）

| 组 | 可用n | 调查输入 | 调查输出 | 正式裁决输入 | 正式裁决输出 | 复核输入 | 复核输出 | extra纠正输入 | extra纠正输出 | synthesis输入 | synthesis输出 | synthesis平均耗时s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 0 | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | 528456 | 13236 | 10.41 |
| B | 60 | 4917246 | 134723 | 2106265 | 43248 | 1597604 | 31607 | 0 | 0 | 590517 | 13213 | 11.88 |
| C | 60 | 5129418 | 90378 | 2687185 | 48177 | 1206008 | 20613 | 0 | 0 | 576391 | 12759 | 11.54 |
| D | 60 | 5956209 | 125132 | 3097497 | 57366 | 1298782 | 24353 | 0 | 0 | 581671 | 14239 | 12.58 |

- 耗时字段：`investigation_elapsed_s` 是独立 synthesis 之前的合并耗时（调查+正式裁决+复核），`synthesis_elapsed_s` 单独；trace/record 仍未记录正式裁决与复核各自的独立 elapsed_s，按实际可获得数据标 N/A，不推测补齐。

### 4.2 D 最终标签冲突、额外纠正与降级审计

- 最终标签校验失败 D：0；标签冲突 D：0；synthesis 完成 D：60/60。
| 指标 | D 值 |
|---|---|
| validation 状态分布 | {"pass": 56, "pass_after_correction": 4} |
| 校验纠正成功(pass_after_correction) | 4 |
| 校验失败样本 | [] |
| 触发原因分布 | {"formal_verdict_label_conflict": 4} |
| 正常模型轮次合计/均值 | 425/7.0833 |
| extra final-only 轮次合计/样本 | 0/0 |
| extra final-only 使用样本 | [] |
| extra 状态/原因 | {}/{} |
| local_downgrade 样本/分类 | 0/{} |

- 逐样本 normal/extra 轮、触发原因、local_downgrade_audit 与 extra 状态见 `per_image_60_four_arm.json` / `spatial_citations.json` 与 `sft_data/deep_dual_investigation_14155_20261219/combined_60/records_60.json`。

### 4.3 D 格式重试/截断/协议违规/重复/预算异常明细

| 项目 | 样本数 | 合计次数 | D 样本列表 |
|---|---|---|---|
| 格式重试 | 13 | 21 | [{'sample_id': 'genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95', 'count': 2}, {'sample_id': 'genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95', 'count': 1}, {'sample_id': 'genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95', 'count': 6}, {'sample_id': 'mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95', 'count': 1}, {'sample_id': 'mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95', 'count': 1}, {'sample_id': 'autosplice__44747__edited', 'count': 1}, {'sample_id': 'autosplice__41587__edited', 'count': 1}, {'sample_id': 'autosplice__55762__edited', 'count': 2}, {'sample_id': 'columbia__canonxt_kodakdcs330_sub_19__authentic', 'count': 1}, {'sample_id': 'columbia__canong3_kodakdcs330_sub_13__edited', 'count': 1}, {'sample_id': 'eb_gen_045_letter_style_outdoor__edited', 'count': 1}, {'sample_id': 'eb_gen_081_ostrich__edited', 'count': 1}, {'sample_id': 'eb_gen_024_cat__original', 'count': 2}] |
| 截断 | 10 | 18 | [{'sample_id': 'genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95', 'count': 1}, {'sample_id': 'genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95', 'count': 7}, {'sample_id': 'mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95', 'count': 1}, {'sample_id': 'mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95', 'count': 1}, {'sample_id': 'autosplice__41587__edited', 'count': 1}, {'sample_id': 'autosplice__55762__edited', 'count': 2}, {'sample_id': 'columbia__canong3_kodakdcs330_sub_13__edited', 'count': 1}, {'sample_id': 'eb_gen_045_letter_style_outdoor__edited', 'count': 1}, {'sample_id': 'eb_gen_081_ostrich__edited', 'count': 1}, {'sample_id': 'eb_gen_024_cat__original', 'count': 2}] |
| 协议违规 | 1 | 2 | [{'sample_id': 'genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95', 'count': 2}] |
| 重复跳过 | 5 | 5 | [{'sample_id': 'genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95', 'count': 1}, {'sample_id': 'mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95', 'count': 1}, {'sample_id': 'mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95', 'count': 1}, {'sample_id': 'autosplice__55762__edited', 'count': 1}, {'sample_id': 'eb_gen_024_cat__original', 'count': 1}] |
| 预算耗尽/强制结案 | 0 | 0 | {'budget_exhausted': [], 'forced_conclusion': []} |

## 5. 关键案例（A/B/C/D 与 D 过程）

| sample_id | GT 总体/局部 | A | B | C | D | D首调 | D专家 | D轮 | D LC返回 | D空间触发 | D空间修正 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95 | Real/Not tampered | Real/Not tampered | Real/Not tampered | Fake/Tampered | Fake/Tampered | trufor | 2 | 7 | 0 | True | True |
| genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95 | Real/Not tampered | Real/Not tampered | Real/Not tampered | Fake/Tampered | Uncertain/Uncertain | probe | 3 | 8 | 1 | False | False |
| mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95 | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Fake/Tampered | Fake/Uncertain | probe | 3 | 7 | 1 | False | False |
| mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95 | Fake/Not tampered | Fake/Not tampered | Fake/Tampered | Fake/Tampered | Fake/Tampered | probe | 3 | 8 | 0 | True | False |
| eb_gen_081_ostrich__original | Fake/Not tampered | Fake/Tampered | Fake/Not tampered | Fake/Tampered | Fake/Not tampered | probe | 3 | 7 | 0 | False | False |
| eb_gen_026_bird__original | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | Fake/Tampered | Fake/Tampered | trufor | 3 | 7 | 0 | True | False |
| eb_gen_016_letter_style_real__original | Fake/Not tampered | Real/Not tampered | Uncertain/Tampered | Fake/Tampered | Fake/Tampered | trufor | 2 | 6 | 0 | True | True |
| eb_gen_026_bird__edited | Fake/Tampered | Fake/Uncertain | Fake/Not tampered | Fake/Tampered | Fake/Uncertain | trufor | 3 | 7 | 0 | True | True |
| eb_gen_016_letter_style_real__edited | Fake/Tampered | Fake/Tampered | Fake/Tampered | Fake/Tampered | Uncertain/Uncertain | trufor | 3 | 8 | 1 | False | False |
| autosplice__44747__edited | Fake/Tampered | Fake/Tampered | Fake/Tampered | Fake/Tampered | Fake/Tampered | probe | 3 | 5 | 0 | False | False |
| autosplice__41587__edited | Fake/Tampered | Fake/Tampered | Real/Not tampered | Fake/Tampered | Fake/Tampered | probe | 2 | 7 | 1 | False | False |
| autosplice__67476__edited | Fake/Tampered | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | Fake/Tampered | trufor | 3 | 6 | 0 | True | True |
| autosplice__63067__edited | Fake/Tampered | Fake/Not tampered | Fake/Uncertain | Fake/Tampered | Fake/Uncertain | probe | 3 | 7 | 1 | False | False |
| columbia__canong3_kodakdcs330_sub_04__edited | Fake/Tampered | Fake/Tampered | Fake/Tampered | Fake/Tampered | Fake/Tampered | trufor | 1 | 3 | 0 | False | False |
| columbia__canonxt_kodakdcs330_sub_11__edited | Fake/Tampered | Fake/Tampered | Fake/Tampered | Fake/Tampered | Fake/Tampered | trufor | 2 | 6 | 0 | False | False |
| columbia__canong3_kodakdcs330_sub_13__edited | Fake/Tampered | Fake/Tampered | Fake/Tampered | Uncertain/Tampered | Fake/Tampered | trufor | 2 | 4 | 0 | False | False |
| columbia__canong3_kodakdcs330_sub_18__edited | Fake/Tampered | Fake/Tampered | Fake/Tampered | Fake/Tampered | Fake/Tampered | trufor | 2 | 4 | 0 | False | False |
| mnw__Real__DIV2K_valid_HR__0824__q95 | Real/Not tampered | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | Real/Not tampered | probe | 3 | 8 | 1 | False | False |
| genimage__Midjourney__303_midjourney_198__q95 | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | probe | 2 | 6 | 1 | False | False |
| genimage__Wukong__425_wukong_image188__q95 | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | Fake/Not tampered | probe | 2 | 6 | 1 | False | False |
| genimage__ADM__161_adm_85__q95 | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | Fake/Not tampered | Fake/Tampered | probe | 3 | 8 | 1 | False | False |
| autosplice__44747__authentic | Real/Not tampered | Uncertain/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | Uncertain/Uncertain | probe | 3 | 8 | 1 | False | False |

### `genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95`
- A/B/C/D：Real/Not tampered → Real/Not tampered → Fake/Tampered → Fake/Tampered；D first_finish_pre_calls=2，total_turns=7，experts=2，iou_bbox=N/A，iou_pixel=N/A。
- D 首次 finish：前调用 2，global/local=Unmeasured/Measured，双目标陈述=True，LC 返回=0，LC后补测=0；validation=pass_after_correction，synthesis=completed；空间触发=True codes=['evidence_candidate_mismatch'] 修正=True 最终代码=[] 区域类别=['matched_candidate']。
- D 首次 finish 摘录：Overall Truth Target: 未测量。当前无任何工具测量整体真实性，PROBE 未被调用。PROBE 仅能提供整图真伪证据，无法回答局部编辑问题。现有证据无法支持或否定整体为 AI 生成或真实拍摄。

Local Content Editing Target: 已测量但证据有歧义。TruFor 和 PIM 均返回了局部编辑证据，但证据强度和定位存在分歧。TruFor 在 [964, 334, 1000, 394] 区域检测到响应 0.615（区域响应中等），同区可靠性 0.743（较高），但该区域与视觉疑点（黄色椅子悬浮）不完全重合。PIM 在 [141, 634, 628, 892] 区域检测到响应 0.817（区域响应明显），该区域覆盖了黄色椅子的主体部分，与视觉疑点高度重合。PIM 未在请求区域 [580, 130, 900, 550] 复现异常，但其独立候选 c4 与

### `genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95`
- A/B/C/D：Real/Not tampered → Real/Not tampered → Fake/Tampered → Uncertain/Uncertain；D first_finish_pre_calls=1，total_turns=8，experts=3，iou_bbox=N/A，iou_pixel=N/A。
- D 首次 finish：前调用 1，global/local=Measured/Unmeasured，双目标陈述=True，LC 返回=1，LC后补测=2；validation=pass，synthesis=completed；空间触发=False codes=[] 修正=False 最终代码=[] 区域类别=['matched_candidate']。
- D 首次 finish 摘录：(a) Overall target — the overall truth question: valid evidence is PROBE 的原始分数 0.4219（中间区间，方向 Real），但该分数仅提供较弱方向信号，不足以支持整体 Fake，且不排斥局部编辑。该目标为 measured but evidence ambiguous。
(b) Local target — the local content editing question, including localization: no valid measurement has been obtained from any expert (trufor/pim 未调用，无测量记录）。该目标为 unmeasured。
(c) For the local target, remaining tools (trufor/pi

### `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95`
- A/B/C/D：Fake/Not tampered → Fake/Not tampered → Fake/Tampered → Fake/Uncertain；D first_finish_pre_calls=1，total_turns=7，experts=3，iou_bbox=N/A，iou_pixel=N/A。
- D 首次 finish：前调用 1，global/local=Measured/Unmeasured，双目标陈述=True，LC 返回=1，LC后补测=2；validation=pass，synthesis=completed；空间触发=False codes=[] 修正=False 最终代码=[] 区域类别=[]。
- D 首次 finish 摘录：(a) Overall target — the overall truth question: valid evidence is PROBE raw score 0.7106 (raw_band [0.6,0.8) — higher is Fake), which is measured with sufficient evidence.  
(b) Local target — the local content editing question: no valid measurement has been obtained, so it is unmeasured.  
(c) The local target remains unmeasured because no concrete local suspicion exists in the original image, a

### `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95`
- A/B/C/D：Fake/Not tampered → Fake/Tampered → Fake/Tampered → Fake/Tampered；D first_finish_pre_calls=3，total_turns=8，experts=3，iou_bbox=N/A，iou_pixel=N/A。
- D 首次 finish：前调用 3，global/local=Measured/Measured，双目标陈述=True，LC 返回=0，LC后补测=0；validation=pass，synthesis=completed；空间触发=True codes=['text_structured_same_region_conflict'] 修正=False 最终代码=['text_structured_same_region_conflict'] 区域类别=['matched_candidate']。
- D 首次 finish 摘录：(a) Overall target — the overall truth question: valid evidence is PROBE 原始分数 0.9950（位于 [0.8,1.0] 高分区间），支持整体 Fake。状态：Measured with sufficient evidence。
(b) Local target — the local content editing question, including localization: valid evidence is TruFor 的 c1（mean_response 0.719，同区可靠性 0.337）与 PIM 的 c1（mean_response 0.955，区域响应很强）在空间上存在重叠（mask IoU 0.412），结合原图内容无具体同区反证，支持局部 Tampered。状态：Measured with

### `eb_gen_081_ostrich__original`
- A/B/C/D：Fake/Tampered → Fake/Not tampered → Fake/Tampered → Fake/Not tampered；D first_finish_pre_calls=3，total_turns=7，experts=3，iou_bbox=N/A，iou_pixel=N/A。
- D 首次 finish：前调用 3，global/local=Measured/Measured，双目标陈述=True，LC 返回=0，LC后补测=0；validation=pass，synthesis=completed；空间触发=False codes=[] 修正=False 最终代码=[] 区域类别=['matched_candidate']。
- D 首次 finish 摘录：Overall target: The PROBE score of 0.6483 (in the [0.6, 0.8) band) provides sufficient evidence to classify the image as AI-generated (overall Fake). The score is above the 0.5 threshold and supports AI-generation suspicion. No further whole-image tool is needed.

Local target: TruFor and PIM have both been called and returned measurements. TruFor identified a strong candidate region [915, 866, 99

### `eb_gen_026_bird__original`
- A/B/C/D：Fake/Not tampered → Fake/Uncertain → Fake/Tampered → Fake/Tampered；D first_finish_pre_calls=3，total_turns=7，experts=3，iou_bbox=N/A，iou_pixel=N/A。
- D 首次 finish：前调用 3，global/local=Measured/Measured，双目标陈述=True，LC 返回=0，LC后补测=0；validation=pass，synthesis=completed；空间触发=True codes=['different_region_cited_as_same_region_support'] 修正=False 最终代码=['different_region_cited_as_same_region_support'] 区域类别=['semantic_expansion_explained']。
- D 首次 finish 摘录：(a) Overall target — the overall truth question: The valid evidence is the PROBE score of 0.9805 (raw_band: high), which strongly supports overall AI generation. The evidence is measured with sufficient evidence.

(b) Local target — the local content editing question, including localization: The valid evidence is the TruFor and PIM local anomaly detection in the bird-like creature region with high

### `eb_gen_016_letter_style_real__original`
- A/B/C/D：Real/Not tampered → Uncertain/Tampered → Fake/Tampered → Fake/Tampered；D first_finish_pre_calls=2，total_turns=6，experts=2，iou_bbox=N/A，iou_pixel=N/A。
- D 首次 finish：前调用 2，global/local=Unmeasured/Measured，双目标陈述=True，LC 返回=0，LC后补测=0；validation=pass_after_correction，synthesis=completed；空间触发=True codes=['same_region_citation'] 修正=True 最终代码=[] 区域类别=['matched_candidate']。
- D 首次 finish 摘录：(a) Overall target — the overall truth question: valid evidence is none; measured with sufficient evidence / measured but evidence ambiguous / unmeasured / tool unavailable or failed → unmeasured.
(b) Local target — the local content editing question, including localization: valid evidence is TruFor c1（响应0.896，可靠性0.655）和PIM c4（响应0.766），以及PIM在请求区域的响应（mean 0.399674，peak 0.854902）； measured with suff

### `eb_gen_026_bird__edited`
- A/B/C/D：Fake/Uncertain → Fake/Not tampered → Fake/Tampered → Fake/Uncertain；D first_finish_pre_calls=3，total_turns=7，experts=3，iou_bbox=0.0000，iou_pixel=0.0000。
- D 首次 finish：前调用 3，global/local=Measured/Measured，双目标陈述=True，LC 返回=0，LC后补测=0；validation=pass，synthesis=completed；空间触发=True codes=['bbox_candidate_mismatch', 'evidence_candidate_mismatch'] 修正=True 最终代码=[] 区域类别=[]。
- D 首次 finish 摘录：Overall Truth Target: PROBE 返回原始分数 0.9841（高分，[0.8,1.0]），支持整体为 AI 生成（Fake）。该分数为整图真伪检测，不涉及局部编辑，且高分可独立支持总体 Fake，无需依赖局部证据。PROBE 未提供图像级 AI 生成概率，仅提供原始分数和方向，其高分已足够支持总体 Fake。
Local Content Editing Target: TruFor 和 PIM 均检测到鸟形生物区域 [190, 100, 700, 700] 存在局部编辑嫌疑。TruFor 候选 c1 覆盖 [63, 0, 1000, 823]，响应 0.744（区域响应中等），同区可靠性 0.414（中等），未达强候选标准。PIM 候选 c2 位于右下角 [946, 856, 992, 991]，响应 0.806（区域响应明显），与 TruFor 的 c2 有高重叠（

### `eb_gen_016_letter_style_real__edited`
- A/B/C/D：Fake/Tampered → Fake/Tampered → Fake/Tampered → Uncertain/Uncertain；D first_finish_pre_calls=2，total_turns=8，experts=3，iou_bbox=0.0000，iou_pixel=0.0000。
- D 首次 finish：前调用 2，global/local=Unmeasured/Measured，双目标陈述=True，LC 返回=1，LC后补测=1；validation=pass，synthesis=completed；空间触发=False codes=[] 修正=False 最终代码=[] 区域类别=[]。
- D 首次 finish 摘录：Overall target: 无有效测量，工具不可用或失败。PROBE 未调用，无法提供整体真伪证据。
Local target: 已测量但证据有歧义。TruFor 和 PIM 均检测到高响应区域，但同区可靠性中等（TruFor 0.507/0.432），且 PIM 未在请求区域（c1）复现异常（mean 0.000241，peak 0.011765，高响应占比 0.0）。c2 候选（[360, 455, 578, 672]）覆盖字母“ra”和花朵区域，TruFor 响应 0.786，PIM 响应 0.810，mask IoU 0.884，可作为同区响应。原图中无可见水印、logo 或自然边缘结构能解释这些高响应区域。视觉观察显示字母和花朵与砖墙融合异常，缺乏真实阴影或接触痕迹，花朵纹理过于均匀，边缘平滑，与砖墙的自然磨损和污渍不协调。这些异常与专家高响应区域一致，但可靠性中等，且无具体

### `autosplice__44747__edited`
- A/B/C/D：Fake/Tampered → Fake/Tampered → Fake/Tampered → Fake/Tampered；D first_finish_pre_calls=3，total_turns=5，experts=3，iou_bbox=0.8034，iou_pixel=0.6073。
- D 首次 finish：前调用 3，global/local=Measured/Measured，双目标陈述=True，LC 返回=0，LC后补测=0；validation=pass，synthesis=completed；空间触发=False codes=[] 修正=False 最终代码=[] 区域类别=['matched_candidate']。
- D 首次 finish 摘录：(a) Overall target — the overall truth question: valid evidence is PROBE 原始分数 0.9604（[0.8,1.0] 高分段，方向为 AI 生成），支持整体 Fake。状态：已测量且有充分证据。
(b) Local target — the local content editing question, including localization: valid evidence is TruFor 与 PIM 均返回高响应候选 c1（bbox [641, 370, 887, 544]），响应强（0.903/0.918），同区可靠性高（0.814），且无具体同区反证。状态：已测量且有充分证据。
(c) No target remains unmeasured or unresolved; remaining tools

### `autosplice__41587__edited`
- A/B/C/D：Fake/Tampered → Real/Not tampered → Fake/Tampered → Fake/Tampered；D first_finish_pre_calls=1，total_turns=7，experts=2，iou_bbox=0.6590，iou_pixel=0.6164。
- D 首次 finish：前调用 1，global/local=Measured/Unmeasured，双目标陈述=True，LC 返回=1，LC后补测=1；validation=pass_after_correction，synthesis=completed；空间触发=False codes=[] 修正=False 最终代码=[] 区域类别=['matched_candidate']。
- D 首次 finish 摘录：(a) Overall target — the overall truth question: valid evidence is the PROBE measurement with a raw score of 0.0027 in the [0.0, 0.2) band, which significantly weakens whole-image AI-generation suspicion and supports overall Real. This is measured with sufficient evidence. No concrete unresolved doubt remains.
(b) Local target — the local content editing question, including localization: no valid 

### `autosplice__67476__edited`
- A/B/C/D：Fake/Tampered → Fake/Uncertain → Fake/Uncertain → Fake/Tampered；D first_finish_pre_calls=3，total_turns=6，experts=3，iou_bbox=0.8456，iou_pixel=0.5917。
- D 首次 finish：前调用 3，global/local=Measured/Measured，双目标陈述=True，LC 返回=0，LC后补测=0；validation=pass，synthesis=completed；空间触发=True codes=['evidence_candidate_mismatch'] 修正=True 最终代码=[] 区域类别=['matched_candidate']。
- D 首次 finish 摘录：(a) Overall target — the overall truth question: valid evidence is PROBE score 0.9485 (high band), measured with sufficient evidence. (b) Local target — the local content editing question: valid evidence is TruFor c1 (mean 0.750, reliability 0.414) and PIM c2 (mean 0.850, area 35.6%) with spatial overlap (IoU 0.228), measured with sufficient evidence. No concrete unresolved doubt remains. Remainin

### `autosplice__63067__edited`
- A/B/C/D：Fake/Not tampered → Fake/Uncertain → Fake/Tampered → Fake/Uncertain；D first_finish_pre_calls=1，total_turns=7，experts=3，iou_bbox=0.0000，iou_pixel=0.0000。
- D 首次 finish：前调用 1，global/local=Measured/Unmeasured，双目标陈述=True，LC 返回=1，LC后补测=2；validation=pass，synthesis=completed；空间触发=False codes=[] 修正=False 最终代码=[] 区域类别=[]。
- D 首次 finish 摘录：(a) Overall target — the overall truth question: valid evidence is PROBE raw score 0.9419 (high band, supports overall Fake); measured with sufficient evidence.
(b) Local target — the local content editing question, including localization: no valid measurement obtained; unmeasured.
(c) The local target remains unmeasured, and the remaining tools (trufor, pim) cannot provide new information suffici

### `columbia__canong3_kodakdcs330_sub_04__edited`
- A/B/C/D：Fake/Tampered → Fake/Tampered → Fake/Tampered → Fake/Tampered；D first_finish_pre_calls=1，total_turns=3，experts=1，iou_bbox=0.9813，iou_pixel=0.8770。
- D 首次 finish：前调用 1，global/local=Unmeasured/Measured，双目标陈述=True，LC 返回=0，LC后补测=0；validation=pass，synthesis=completed；空间触发=False codes=[] 修正=False 最终代码=[] 区域类别=['matched_candidate']。
- D 首次 finish 摘录：Overall target: Measured with sufficient evidence. Valid evidence: TruFor 返回的局部篡改检测分数 0.9976（图级异常信号很强），主要候选 c1 在孔洞区域（[0,0,620,535]）响应 0.989（区域响应很强），同区可靠性 0.923（高），且无具体同区反证。该证据支持局部 Tampered，进而支持总体 Fake。当前无具体未决疑点。
Local target: Measured with sufficient evidence. Valid evidence: TruFor 返回的局部篡改检测分数 0.9976（图级异常信号很强），主要候选 c1 在孔洞区域（[0,0,620,535]）响应 0.989（区域响应很强），同区可靠性 0.923（高），且无具体同区反证。该证据支持局部 Tampered，无

### `columbia__canonxt_kodakdcs330_sub_11__edited`
- A/B/C/D：Fake/Tampered → Fake/Tampered → Fake/Tampered → Fake/Tampered；D first_finish_pre_calls=2，total_turns=6，experts=2，iou_bbox=0.9571，iou_pixel=0.7083。
- D 首次 finish：前调用 2，global/local=Unmeasured/Measured，双目标陈述=True，LC 返回=0，LC后补测=0；validation=pass_after_correction，synthesis=completed；空间触发=False codes=[] 修正=False 最终代码=[] 区域类别=['matched_candidate']。
- D 首次 finish 摘录：(a) Overall target — the overall truth question: valid evidence is none (未测量)，状态为 unmeasured。
(b) Local target — the local content editing question, including localization: valid evidence is TruFor和PIM在橡皮鸭区域（c1）的高响应和高可靠性，状态为 measured with sufficient evidence。
(c) No concrete unresolved doubt remains for either target. The remaining tool (PROBE) cannot provide new information sufficient to change t

### `columbia__canong3_kodakdcs330_sub_13__edited`
- A/B/C/D：Fake/Tampered → Fake/Tampered → Uncertain/Tampered → Fake/Tampered；D first_finish_pre_calls=2，total_turns=4，experts=2，iou_bbox=0.9746，iou_pixel=0.8872。
- D 首次 finish：前调用 2，global/local=Unmeasured/Measured，双目标陈述=True，LC 返回=0，LC后补测=0；validation=pass，synthesis=completed；空间触发=False codes=[] 修正=False 最终代码=[] 区域类别=['matched_candidate']。
- D 首次 finish 摘录：Overall target: 未测量。当前无 PROBE 测量，无法判断整体真假。但局部编辑证据已充分，且局部编辑可支持整体 Fake。
Local target: 已测量且有充分证据。TruFor 与 PIM 在同区（[0, 330, 873, 996]）均返回强响应，且无具体同区反证，可独立支持局部 Tampered 与总体 Fake。视觉疑点与专家证据高度一致，无需继续调用 PROBE 或 PIM。

### `columbia__canong3_kodakdcs330_sub_18__edited`
- A/B/C/D：Fake/Tampered → Fake/Tampered → Fake/Tampered → Fake/Tampered；D first_finish_pre_calls=2，total_turns=4，experts=2，iou_bbox=0.9814，iou_pixel=0.9148。
- D 首次 finish：前调用 2，global/local=Unmeasured/Measured，双目标陈述=True，LC 返回=0，LC后补测=0；validation=pass，synthesis=completed；空间触发=False codes=[] 修正=False 最终代码=[] 区域类别=['matched_candidate']。
- D 首次 finish 摘录：(a) Overall target — the overall truth question: The valid evidence is the strong local manipulation score from TruFor (0.9978) and the strong same-region response from PIM (0.861) in the overlapping region. The evidence is measured with sufficient evidence.

(b) Local target — the local content editing question, including localization: The valid evidence is the strong local manipulation score fro

### `mnw__Real__DIV2K_valid_HR__0824__q95`
- A/B/C/D：Real/Not tampered → Real/Not tampered → Uncertain/Uncertain → Real/Not tampered；D first_finish_pre_calls=1，total_turns=8，experts=3，iou_bbox=N/A，iou_pixel=N/A。
- D 首次 finish：前调用 1，global/local=Measured/Unmeasured，双目标陈述=True，LC 返回=1，LC后补测=2；validation=pass，synthesis=completed；空间触发=False codes=[] 修正=False 最终代码=[] 区域类别=['matched_candidate']。
- D 首次 finish 摘录：(a) Overall target — the overall truth question: valid evidence is PROBE 的原始分数 0.000425（位于 [0.0, 0.2) 低分段，方向为 Real），已测量但证据有歧义（因低分段仅削弱 AI 生成嫌疑，不支持整体 Fake，且不排斥局部编辑）。(b) Local target — the local content editing question: no valid measurement obtained, tool unavailable or failed（因无明确局部编辑嫌疑，且未调用 TruFor 或 PIM）。(c) For the local target, the remaining tools (TruFor, PIM) cannot provide new information suf

### `genimage__Midjourney__303_midjourney_198__q95`
- A/B/C/D：Fake/Not tampered → Fake/Not tampered → Fake/Uncertain → Fake/Uncertain；D first_finish_pre_calls=1，total_turns=6，experts=2，iou_bbox=N/A，iou_pixel=N/A。
- D 首次 finish：前调用 1，global/local=Measured/Unmeasured，双目标陈述=True，LC 返回=1，LC后补测=1；validation=pass，synthesis=completed；空间触发=False codes=[] 修正=False 最终代码=[] 区域类别=[]。
- D 首次 finish 摘录：(a) Overall target — the overall truth question: valid evidence is PROBE 的高分（0.9998，raw_band 高），支持整体为 AI 生成（Fake）；状态为 measured with sufficient evidence。
(b) Local target — the local content editing question, including localization: valid evidence is none；状态为 unmeasured。
(c) The local target remains unmeasured, and the remaining tools (TruFor, PIM) cannot provide new information sufficient to chang

### `genimage__Wukong__425_wukong_image188__q95`
- A/B/C/D：Fake/Not tampered → Fake/Uncertain → Fake/Uncertain → Fake/Not tampered；D first_finish_pre_calls=1，total_turns=6，experts=2，iou_bbox=N/A，iou_pixel=N/A。
- D 首次 finish：前调用 1，global/local=Measured/Unmeasured，双目标陈述=True，LC 返回=1，LC后补测=1；validation=pass，synthesis=completed；空间触发=False codes=[] 修正=False 最终代码=[] 区域类别=[]。
- D 首次 finish 摘录：(a) Overall target — the overall truth question: valid evidence is PROBE score 0.999958 (raw_band高)，支持整体Fake；状态：Measured with sufficient evidence。
(b) Local target — the local content editing question, including localization: valid evidence：无测量；状态：Unmeasured。
(c) The local target remains unmeasured, and the remaining tools (TruFor, Pim) cannot provide new information sufficient to change that targ

### `genimage__ADM__161_adm_85__q95`
- A/B/C/D：Fake/Uncertain → Fake/Uncertain → Fake/Not tampered → Fake/Tampered；D first_finish_pre_calls=1，total_turns=8，experts=3，iou_bbox=N/A，iou_pixel=N/A。
- D 首次 finish：前调用 1，global/local=Measured/Unmeasured，双目标陈述=True，LC 返回=1，LC后补测=2；validation=pass，synthesis=completed；空间触发=False codes=[] 修正=False 最终代码=[] 区域类别=['matched_candidate']。
- D 首次 finish 摘录：(a) Overall target — the overall truth question: valid evidence is PROBE 的原始分数 0.9735（高分段，支持整体 Fake），已测量且有充分证据。
(b) Local target — the local content editing question, including localization: no valid local measurement obtained,工具不可用或失败。
(c) Local target remains unmeasured, and remaining tools (TruFor, PIM) cannot provide new information sufficient to change that target's judgment or localization, 

### `autosplice__44747__authentic`
- A/B/C/D：Uncertain/Not tampered → Uncertain/Uncertain → Uncertain/Uncertain → Uncertain/Uncertain；D first_finish_pre_calls=1，total_turns=8，experts=3，iou_bbox=N/A，iou_pixel=N/A。
- D 首次 finish：前调用 1，global/local=Measured/Unmeasured，双目标陈述=True，LC 返回=1，LC后补测=2；validation=pass，synthesis=completed；空间触发=False codes=[] 修正=False 最终代码=[] 区域类别=[]。
- D 首次 finish 摘录：(a) Overall target — the overall truth question: valid evidence is PROBE 的原始分数 0.5214，位于中间区间，仅提供较弱方向信号，未达到支持整体 Fake 的强上区间。状态：measured but evidence ambiguous。混凝土未决问题：该分数不足以确立整体为 Fake，且不能排除局部编辑。剩余工具无法提供新信息，因为无具体局部编辑嫌疑，且 PROBE 未达到支持整体 Fake 的强上区间。

(b) Local target — the local content editing question, including localization: valid evidence：无任何专家返回有效测量。状态：unmeasured。混凝土未决问题：无具体局部编辑嫌疑，无可见异常或结构可驱动调用。剩余工

## 6. §14.154 三图前后对照（旧 §14.154→§14.155 D）

| sample_id | §14.154 | D | 轮次 | 专家 | validation | synthesis | D空间复核codes |
|---|---|---|---|---|---|---|---|
| columbia__canong3_kodakdcs330_sub_13__edited | Fake/Tampered | Fake/Tampered | 5→4 | 2→2 | pass_after_correction→pass | completed→completed | [] |
| columbia__canong3_kodakdcs330_sub_18__edited | Fake/Tampered | Fake/Tampered | 5→4 | 2→2 | pass_after_correction→pass | completed→completed | [] |
| eb_gen_016_letter_style_real__edited | Fake/Tampered | Uncertain/Uncertain | 5→8 | 2→3 | pass_after_correction→pass | completed→completed | [] |

## 7. 七个问题的直接回答

1. **首次裁决前主动补测是否增加？** 结论：文本语义明显改善，但行为上没有真正增加主动补测。证据：D 首裁前局部已测 28/60（C 26，B 41），两维均测 12/60（C 12），首裁前≥2次调用 27/60（C 24）；首次 finish 前专家调用 1/2/3+ 分布 D={'1': 33, '2': 17, '3': 10} vs C={'1': 36, '2': 15, '3': 9}（1次即finish仍 33/60）；主动补测样本/次数 27样本/37次（C 24/33）；PROBE首调后主动补局部率 0.200（C 0.191），仅小幅波动。文本上 D 首次 finish 同时说明两目标 60/60、充分证据 58/60（C 11/60）、歧义 27/60（C 2/60）、不可用/失败 8/60（C 0/60）、未调查局部写成未发现局部编辑 0（C 5），说明提示语义生效但未转化为更多主动调用。
2. **是否降低对 LAST CHECK 的依赖？** 结论：未实质降低，仍高度依赖。D LAST CHECK 返回样本 40/60、次数 48，LC 后补测 38/60 样本、None 次；C 返回 39/60、50 次，后补测 37/60、None 次（B 返回 23/60、26 次）。D 仅PROBE首finish 32/60 例，其中被 LAST CHECK 拉回 32 例（拉回率 1.000）；LC 后出现旧 finish 理由重复/仍称局部未测的样本 2 例（['mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95', 'autosplice__63067__edited']）。
3. **§14.150 局部首调和 §14.151 证据采纳收益是否保留？** 结论：局部首调能力保留并略增，但 §14.151 强证据采纳收益未保留。D 首调 probe/trufor/pim={'probe': 40, 'trufor': 20, 'pim': 0, 'null': 0}（C {'probe': 42, 'trufor': 15, 'pim': 3, 'null': 0}），具体局部疑点局部首调率 0.9000（C 0.7727），明确局部疑点 1.0000（C 1.0000）；但 PIM 首调 3→0。强 TruFor 采纳 8/17=0.4706（C 0.6471），双专家同区采纳 10/19=0.5263（C 0.6500），强 PIM 采纳 5/9=0.5556（C 1.0000）；强候选总采纳率 0.4286（C 0.7000）。强采纳率下降部分来自水印/弱候选 FP 减少，但编辑 Tampered 检出与局部正确率同时下降，不能视为保留收益。
4. **空间引用一致性是否改善、是否误伤合理扩展？** 结论：局部改善但覆盖有限、仍有未解决和误伤风险。D 触发空间复核 8/60 样本/10 条检查，修正 4，最终未解决 2（['mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95', 'eb_gen_026_bird__original']），最终区域与引用候选分离 0，请求区低响应 7 例，合理语义扩展保留 1 例（['eb_gen_026_bird__original']）；触发代码 {'evidence_candidate_mismatch': 4, 'text_structured_same_region_conflict': 2, 'different_region_cited_as_same_region_support': 1, 'bbox_candidate_mismatch': 1, 'same_region_citation': 1}，最终代码 {'text_structured_same_region_conflict': 1, 'different_region_cited_as_same_region_support': 1}；误引用审计 D 0 样本（C 3）。改善案例：9e37 从引用他处 TruFor 改为仅引用 PIM 实际候选；67476 修正引用后由 Uncertain→Tampered。风险：026 edited 因 bbox/请求区低响应与 PIM 同区引用反馈由 Fake/Tampered 降至 Fake/Uncertain；026 original 不同区证据作同区支持、dfe5 文字与结构化同区冲突在复核后仍保留（2例未解决）。语义扩展锚点允许解释场景未出现被固定 IoU 否决，但样本仅1例，需继续观察。
5. **相比 main 和 §14.152 的准确率/局部FP/定位/成本如何？** 总体正确 A/B/C/D=53/48/50/48（准确率 0.8833/0.8000/0.8333/0.8000）；局部正确 42/33/38/30；未编辑局部FP 3/6/8/6（D 较 C 少2但较 A 多3）；真图总体FP 2/3/3/2；总体/局部弃权 4/7/6/10 与 10/17/12/23（D 明显更保守）；both 40/31/35/30；bbox IoU 0.4578/0.4074/0.4776/0.4379；pixel IoU 0.4079/0.3554/0.4109/0.3699；定位命中 12/10/11/9；专家均值/轮次均值 D=2.58/7.08（C 2.57/7.03），端到端均值 D=227.0s（C 178.6s，A 117.0s）；输入 token 4869473/8621115/9022611/10352488，格式重试 9/19/6/21。结论：D 相比 C 总体正确 -2、局部正确 -8、both -5、定位 IoU 下降、弃权大增、成本 +27%；相对 main (A) 差距更大；仅未编辑局部FP较 C 改善2、理论协议校验失败0但格式重试/截断/协议违规上升。
6. **哪些问题已经解决，哪些仍适合 SFT？** 已解决/工程闭环：I-02 标签冲突优先、反馈合并、extra final-only 预算与降级审计在本轮延续，D validation_failed=0、pass_after_correction=4、synthesis 60/60、无 extra 真实触发；I-06 的提示文本冲突已统一，首次 finish 60/60 说明两目标、0 例把未调查局部写成未发现局部编辑；I-03/§14.155 空间核对已接入 LAST CHECK 触发8样本/10条、修正4、最终区域与引用候选分离0、保持合理语义扩展1例；§14.153 CSV 导出保持修复；I-07 低 PROBE+Tampered 冲突样本由1降0。仍未解决或退化：主动补测未增加、LAST CHECK 依赖未降低（40样本返回）、强证据采纳率下降（强TruFor 47.1% vs C 64.7%、强PIM 55.6% vs C 100%）、局部正确30 vs C38、局部弃权23 vs C12、总体弃权10 vs C6、编辑Tampered检出10 vs C12、定位IoU下降、格式重试21/截断18/协议违规2 vs C6/4/1、2例空间未解决、2例 LC 后旧 finish 理由重复仍称局部未测（Firefly/63067），以及水印/自然结构/生成伪影误报（I-04/I-05/I-11）、跨区/选择性采纳与低价值 PIM（I-08/I-09/I-10）仍存在。适合 SFT 的核心：停止决策与主动补测（I-01/I-06 行为）、强/同区证据采纳与校准（I-05/I-09）、低 PROBE 规则遵循（I-07）、水印/非目标结构解释与空间引用（I-04/I-08）；工程已修复项不必重复训练。
7. **当前版本是否适合作为下一阶段 SFT 候选基线？** 结论：**不适合直接作为下一阶段 SFT 唯一候选基线，建议不将 D 升级为基线**。理由：相对 C，完整60 总体正确50→48、局部正确38→30、both35→30、局部弃权12→23、总体弃权6→10、编辑Tampered 12→10、定位命中11→9、强证据采纳率明显下降、端到端均值178.6→227.0s、格式重试6→21、截断4→18、协议违规1→2；相对 main(A) 总体53/局部42/both40更远。D 的工程亮点（validation0、synthesis60/60、空间核对、错误拒答减少、文本语义改善、未编辑FP8→6）不足以抵消系统性保守化/弃权增加与采纳退化。建议：检测稳定性继续以 A（§14.141 main）为参照，或先针对 D 的弃权/采纳/停止做最小修复后再评估；若进入 SFT，以本报告的停止/采纳/空间一致正反例为目标能力数据，原60/200只作评测不入训练集，当前 D 不作为训练输出基线。

## 8. 文件与说明

- 汇总：`analysis/summary.json`；逐图：`per_image_60_four_arm.json/csv`；结束语义：`finish_semantics.csv`；空间：`spatial_citations.json/csv`；FP8：`fp8_changes.json/csv`；案例：`key_cases.json`；三图对照：`three_image_154_vs_155.json`；provenance：`provenance.json`。
- D 组合60：`combined_60/records_60.json/jsonl`、`samples_60.json`、`trace_index.json`。原始运行：`runs/representative`、`runs/batch1`、`runs/batch2`。
- 历史缺失指标（A 无 phase/abstention/finish 字段）按 N/A 标记；不推测补齐。
