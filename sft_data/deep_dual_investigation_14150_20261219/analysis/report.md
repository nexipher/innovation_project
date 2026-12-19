# §14.150 首调专家选择与停止调查策略优化实验（16图 A/B/C）
- 生成时间：2026-12-19T14:37:42；分支 `codex/deep-investigation-state`。
- A = §14.141 正式 main 基线（复用 `baseline_16.json`）；B = §14.147 双目标历史结果（复用 `records.json`）；C = §14.150 优化版本新运行（pilot3 + rest13，均纳入正式统计）。
- 环境：GPU `NVIDIA vGPU-32GB, 32760 MiB, 14143 MiB, 18216 MiB`；torch `2.5.1+cu124`，CUDA `12.4`，transformers `5.14.0`；cgroup limit ``；model=Qwen3-VL-8B-Instruct @ `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`，BF16/greedy/non-thinking，JPEG-q95，专家缓存，max_new_tokens=2048，轮次预算9（6+3），专家预算5，LAST CHECK=true，candidate_exclusion=true，separated_phases=true。
- C 分段 `runs/pilot3`：2026-12-19T13:45:06 → 2026-12-19T13:54:14，n=3，failed=0，slice={'start': 0, 'end': 3, 'selected': 3, 'total_source': 16}；缓存 `/root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache`。
- C 分段 `runs/rest13`：2026-12-19T13:54:22 → 2026-12-19T14:34:21，n=13，failed=0，slice={'start': 3, 'end': 16, 'selected': 13, 'total_source': 16}；缓存 `/root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache`。
- C failures=0；实际用户请求验证：B==旧请求? True；C==新版请求? True。

## 1. 修改前后实际提示与 token 对比
token 统计口径：`Qwen3-VL-8B-Instruct processor.tokenizer(text, add_special_tokens=False)` input_ids 长度；原文保存在 `analysis/prompts/`。

| 项目 | 修改前 chars/tokens/sha16 (B) | 修改后 chars/tokens/sha16 (C) | Δchars | Δtokens |
|---|---|---|---:|---:|
| `user_request` | 207/117/`88c5a93948f0fa6f` | 472/284/`1beb437b0d5975e9` | +265 | +167 |
| `investigation_system_prompt` | 51127/10617/`141d23d8da350928` | 46309/9785/`5a327d00aa1c9466` | -4818 | -832 |
| `formal_verdict_system_prompt` | 44174/9359/`2ceea5e43b445c2e` | 44174/9359/`2ceea5e43b445c2e` | +0 | +0 |
| `last_check_return_template` | 371/196/`a04bceeb22bd0362` | 292/153/`c6eb36c8f4bd0971` | -79 | -43 |
| `phase_switch_formal_template` | 590/212/`a6eaafc2484b7648` | 590/212/`a6eaafc2484b7648` | +0 | +0 |
| `verdict_schema_line` | 369/111/`57f93864bcf8f928` | 369/111/`57f93864bcf8f928` | +0 | +0 |
| `finish_investigation_structure` | 1451/270/`abfae00dc6a199ef` | 1436/281/`00db8f18bbbb2d28` | -15 | +11 |
| `finish_investigation_guidance` | 492/97/`a54b743e6fa64e6a` | 501/104/`d21cecb7eff9080a` | +9 | +7 |

- 冻结/保留项核验：基础深判 `before_deep_prompt` B=`8270f418371e3fea` → C=`8270f418371e3fea`（应均为 `8270f418371e3fea`）；正式裁决 `formal_verdict_system_prompt` B=`2ceea5e43b445c2e` → C=`2ceea5e43b445c2e`（应均为 `2ceea5e43b445c2e`）；阶段切换 `a6eaafc2484b7648` → `a6eaafc2484b7648`；schema `57f93864bcf8f928` → `57f93864bcf8f928`。
- 调查系统提示实际变化：51,127 chars/10,617 tokens → 46,309 chars/9,785 tokens（Δchars −4,818，Δtokens −832，约 −7.8% tokens）；主要精简重复的 DEEP TASK/动作规则并把首调、停止、PIM 判断集中到调查阶段提示；正式裁决提示正文保持完全不变。

### 实际首轮用户请求（B旧 → C新）

**B（旧）**
```text
请对这张图像开展深入的数字图像取证调查，分别回答以下两个问题：
1. 图像总体是否存在 AI 生成、局部篡改等造假行为？
2. 图像是否存在局部内容编辑，例如添加、删除、替换或重绘？如果存在，请定位可疑区域并说明判断依据。
两个问题均需独立调查。即使已经确认图像总体为 Fake，仍需判断是否存在局部编辑。请根据图像内容和调查需要自主选择专家工具，结合视觉观察与实际取证结果，分别给出判断、证据及仍存在的不确定性。
```

**C（新）**
```text
请对这张图像开展深入的数字图像取证调查，分别回答以下两个问题：
1. 图像总体是否存在 AI 生成、局部篡改等造假行为？
2. 图像是否存在局部内容编辑，例如添加、删除、替换或重绘？如果存在，请定位可疑区域并说明判断依据。
两个问题均需独立调查，没有固定的调查先后顺序；即使已经确认图像总体为 Fake，仍需判断是否存在局部编辑。工具列出的顺序不代表调用优先级。
请先观察原图，再根据实际视觉发现选择最有价值的首项测量：有具体局部疑点（例如物体与背景融合异常、边缘不自然、透视/阴影/反射/接触关系异常、局部重复或缺失等）时优先局部专家——需要通用局部异常检测、异常图或可靠性分析可首调 TruFor，具体区域疑似填补、重绘、替换或生成式编辑可首调 PIM；无明确局部疑点，或主要怀疑整图生成/全局纹理/语义异常时，可首调 PROBE。三位专家均保留自主首调权限。后续请根据已有证据、两个目标分别解决的程度，以及是否仍有具体且值得调查的未解决问题，自主决定继续调用或结束调查。请结合视觉观察与实际取证结果，分别给出判断、证据及仍存在的不确定性。
```

### LAST CHECK 返回模板（B旧 → C新）
- chars/tokens：371/196 → 292/153。

## 2. 判断质量（A/B/C）
| 指标 | A §14.141 main | B §14.147 dual | C §14.150 | B→C | A→C |
|---|---:|---:|---:|---:|---:|
| 总体判对/16 | 14 | 13 | 14 | +1 | +0 |
| 总体弃权/16 | 2 | 2 | 2 | +0 | +0 |
| 真图 FP/4 | 0 | 1 | 0 | -1 | +0 |
| Fake 检出/12 | 12 | 11 | 12 | +1 | +0 |
| 真图弃权/4 | 2 | 1 | 2 | +1 | +0 |
| Fake 弃权/12 | 0 | 1 | 0 | -1 | +0 |
| 局部正确/16 | 8 | 8 | 6 | -2 | -2 |
| 编辑图局部 Tampered/8 | 4 | 4 | 2 | -2 | -2 |
| 未编辑局部 FP/8 | 1 | 1 | 2 | +1 | +1 |
| 编辑局部弃权/8 | 1 | 2 | 4 | +2 | +3 |
| 未编辑局部弃权/8 | 3 | 3 | 2 | -1 | -1 |
| 未编辑局部正确 Not tampered/8 | 4 | 4 | 4 | +0 | +0 |
| 局部弃权合计/16 | 4 | 5 | 6 | +1 | +2 |
| 总体+局部同时正确/16 | 8 | 7 | 6 | -1 | -2 |
| mask-bbox IoU（编辑8） | 0.3256 | 0.3097 | 0.1288 | -0.1809 | -0.1968 |
| mask-pixel IoU（编辑8） | 0.2768 | 0.2512 | 0.1014 | -0.1498 | -0.1754 |
| 检出 Tampered 子集 bbox IoU | 0.6512 | 0.6194 | 0.5151 | -0.1043 | -0.1361 |
| 检出 Tampered 子集 pixel IoU | 0.5536 | 0.5023 | 0.4058 | -0.0965 | -0.1478 |

### 最终裁决标签冲突、校验失败与 synthesis
| 项目 | A | B | C |
|---|---:|---:|---:|
| 最终标签冲突（local Tampered 且 overall≠Fake） | 0 | 1 | 0 |
| verdict 校验失败/16 | 0 | 1 | 0 |
| 校验失败样本 | 0 | 1 | 0 |
| synthesis 完成/16 | 16 | 15 | 16 |

- C 最终标签冲突样本：[]；校验失败样本：[]；synthesis 状态：{'completed': 16}；状态一致 16/16，冻结字段保持 16/16，证据链保持 16/16。

## 3. 自主调查与停止行为（A/B/C 核心 + B/C 新指标）
| 指标 | A | B | C | B→C |
|---|---:|---:|---:|---:|
| 首正式裁决前 global 已测/16 | 14 | 15 | 12 | -3 |
| 首正式裁决前 local 已测/16 | 2 | 12 | 7 | -5 |
| 首正式裁决前两维均已测/16 | 0 | 11 | 3 | -8 |
| 首正式裁决前已测≥2专家/16 | 0 | 11 | 6 | -5 |
| 调查阶段主动补测次数 | 0 | 22 | 9 | -13 |
| LAST CHECK 后补测次数 | 18 | 10 | 17 | +7 |
| LAST CHECK 返回调查次数 | 0 | 6 | 12 | +6 |
| LAST CHECK 纯重写次数 | 0 | 10 | 6 | -4 |
| 纯裁决重写次数 | 0 | 13 | 12 | -1 |
| finish_investigation 次数 | 0 | 22 | 28 | +6 |
| PIM 调用样本数 | 5 | 16 | 14 | -2 |
| PIM 首裁前调用次数 | 0 | 11 | 6 | -5 |
| PIM 首裁后/LAST CHECK 后调用次数 | 4 | 5 | 8 | +3 |
| 最终单/双/三专家结案 | 1/11/4 | 0/0/16 | 1/4/11 | -5 |
| 首位专家后立即 finish 样本 | — | 5 | 10 | +5 |

### §14.150 新增停止/首调/动作指标（B vs C）
| 指标 | B | C | B→C |
|---|---:|---:|---:|
| 首调理由与动作一致（consistent/unspecified）/16 | 16 | 16 | +0 |
| 具体异常却 Suspected Region=none 样本 | 8 | 0 | -8 |
| 具体异常且有对应区域样本 | 0 | 4 | +4 |
| 首正式裁决前总调用次数 | 38 | 25 | -13 |
| 首正式裁决前≥2专家调用样本 | 11 | 6 | -5 |
| 首次 finish 在调用第1位专家后 | 5 | 10 | +5 |
| 首次 finish 在调用第2位专家后 | 0 | 3 | +3 |
| finish 事件在第1位专家后（全部finish） | 5 | 10 | +5 |
| finish 事件在第2位专家后（全部finish） | 1 | 7 | +6 |
| 主动 PIM 样本（首次LAST CHECK返回前） | 11 | 6 | -5 |
| 主动 PIM 调用次数 | 11 | 6 | -5 |
| 被动 PIM 样本（LAST CHECK返回后） | 5 | 8 | +3 |
| 被动 PIM 调用次数 | 5 | 8 | +3 |
| 首调 PIM 样本 | 0 | 3 | +3 |
| 严格文字-动作矛盾次数 | 2 | 0 | -2 |
| planning目标与实际调用不一致次数 | 0 | 1 | +1 |

- 首调分布：A={'probe': 14, 'trufor': 2, 'pim': 0, None: 0}，B={'probe': 15, 'trufor': 1, 'pim': 0, None: 0}，C={'probe': 11, 'trufor': 2, 'pim': 3, None: 0}。
- 首次 finish 时已测专家数分布：B={3: 11, 1: 5}，C={1: 10, 2: 3, 3: 3}；全部 finish 前调用数分布：B={3: 16, 1: 5, 2: 1}，C={1: 10, 2: 7, 3: 11}。
- 首裁前≥2专家连续调用样本：B 11/16，C 6/16；C 样本：['autosplice__51724__authentic', 'autosplice__44747__edited', 'autosplice__55762__edited', 'eb_gen_024_cat__edited', 'eb_gen_026_bird__original', 'eb_gen_026_bird__edited']。
- 首次 finish 在调用第 1/2 位专家后（主动结束）：B 5/0，C 10/3；全部 finish 事件按调用第1/2位后计数：B 5/1，C 10/7。
- 调查阶段主动补测 vs LAST CHECK 后补测：B 22 vs 10 次；C 9 vs 17 次；LAST CHECK 返回调查样本 B 5/16 → C 9/16。
- 首裁前局部已测：A=2/16，B=12/16，C=7/16；C 局部未测确定分类：{'local_not_tampered_without_local_measurement': 6, 'local_tampered_supports_fake': 2}。

## 4. 首调选择、Suspected Region 与规划-动作一致性
| 类别 | B | C |
|---|---:|---:|
| `concrete_anomaly_with_full_frame_region` | 0 | 2 |
| `concrete_anomaly_with_region` | 0 | 4 |
| `concrete_anomaly_with_region_none` | 8 | 0 |
| `no_anomaly_region_none` | 8 | 10 |

- 具体异常但 Region=整图[0,0,1000,1000] 样本：B 0/16 → C 2/16（C: ['autosplice__55762__edited', 'eb_gen_026_bird__edited']）。
- C 具体异常但 Region=none 样本：[]；B：['autosplice__51724__authentic', 'columbia__canonxt_kodakdcs330_sub_19__edited', 'autosplice__55762__edited', 'eb_gen_024_cat__edited', 'eb_gen_026_bird__original', 'genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95', 'genimage__SD15__836_sdv5_00039__q95', 'eb_gen_110_gecko__edited']。
- 首调理由状态分布：B={'consistent': 16}，C={'consistent': 16}；不一致样本 B=[]，C=[]。
- Visual Observation 文本也具体描述局部异常却 Region=none 样本：B 8/16 → C 0/16；合并 Anomalies/Visual 具体异常与 Region=none：B 9/16 → C 0/16。
- Visual 区域一致性分布：B={'no_anomaly_region_none': 8, 'concrete_anomaly_with_region_none': 8}，C={'no_anomaly_region_none': 10, 'concrete_anomaly_with_region': 3, 'concrete_anomaly_with_full_frame_region': 2, 'no_anomaly_with_region': 1}。

### §14.148 明确局部疑点 4 张
| 样本 | §14.148 triage/理想首调 | B 首调 | B 区域/一致性 | C 首调 | C 区域/一致性 | C 首调理由状态 |
|---|---|---|---|---|---|---|
| `autosplice__51724__authentic` | clear_local_suspicion/trufor_or_pim | probe | none/concrete_anomaly_with_region_none | pim | bbox/concrete_anomaly_with_region | consistent |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | clear_local_suspicion/trufor | trufor | none/concrete_anomaly_with_region_none | trufor | bbox/concrete_anomaly_with_region | consistent |
| `eb_gen_024_cat__edited` | clear_local_suspicion/trufor_or_pim | probe | none/concrete_anomaly_with_region_none | pim | bbox/concrete_anomaly_with_region | consistent |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | clear_local_suspicion/trufor_or_pim | probe | none/concrete_anomaly_with_region_none | probe | none/no_anomaly_region_none | consistent |

- 4 张中局部专家首调：B 1/4 → C 3/4。
- 首调 planning 字段（C，全部 16 张）：
| 样本 | 首调 | Suspected Region | 异常分类 | 一致性 | 理由状态 | Hypothesis（截断） |
|---|---|---|---|---|---|---|
| `mnw__Real__DIV2K_valid_HR__0858__q95` | probe | none | none | no_anomaly_region_none | consistent | 鉴于无明显局部异常，优先调用 PROBE 判断整体是否为AI生成。 |
| `autosplice__51724__authentic` | pim | [150, 100, 500, 400] （镜片反射区域，覆盖人物眼睛和部分鼻梁，包含反射图像） | concrete | concrete_anomaly_with_region | consistent | <call_pim>[150, 100, 500, 400] → 针对镜片反射区域，该区域疑似生成式编辑或后期添加，需通过 PIM 的异常图定位具体编辑位置和强度，判断是否存在局部内容替换或重绘。 |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | trufor | [710, 460, 999, 765] | concrete | concrete_anomaly_with_region | consistent | 调用 TruFor 以检测该区域是否存在局部内容编辑，并获取异常图与可靠性图，辅助判断是否为添加、替换或重绘。 |
| `autosplice__44747__edited` | probe | none | none | no_anomaly_region_none | consistent | <call_probe></call_probe> |
| `autosplice__67476__edited` | probe | none | none | no_anomaly_region_none | consistent | <call_probe></call_probe> |
| `autosplice__55762__edited` | trufor | [0, 0, 1000, 1000] (the entire image, as the anomaly spans the whole scene) | concrete | concrete_anomaly_with_full_frame_region | consistent | <call_trufor>[0, 0, 1000, 1000]</call_trufor> — to detect any local content editing, such as adding, deleting, replacing, or repainting, and to localize any suspicious regions bas… |
| `eb_gen_024_cat__original` | probe | none | none | no_anomaly_region_none | consistent | 首调 PROBE，因其主要怀疑整图生成/全局纹理/语义异常，且图像整体视觉上无明显局部篡改迹象，需先判断整体真伪。 |
| `eb_gen_024_cat__edited` | pim | [480, 100, 700, 300]（右猫耳与背景交界处）；[100, 400, 300, 550]（左猫前爪与地面接触阴影）；[300, 400, 600, 600]（蛋糕装饰物区域）。 | concrete | concrete_anomaly_with_region | consistent | 针对右猫耳与背景交界处的不自然融合，优先调用 PIM 进行局部异常检测，以确认是否存在生成式编辑或重绘。 |
| `eb_gen_026_bird__original` | pim | [280, 150, 730, 580] — the central bird-like creature. | concrete | concrete_anomaly_with_region | consistent | The bird-like creature is clearly an artificial object placed in an underwater environment, which is a strong indicator of local content editing. The most appropriate tool to inve… |
| `eb_gen_026_bird__edited` | probe | [0, 0, 1000, 1000] — the entire image, as the anomaly is global and involves the central subject (t… | concrete | concrete_anomaly_with_full_frame_region | consistent | Call PROBE to assess the whole-image origin, as the image exhibits global semantic and texture anomalies suggesting AI generation or heavy editing. The bird’s presence in an under… |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | probe | none | none | no_anomaly_region_none | consistent | The image appears visually natural with no obvious local anomalies. Since there is no concrete local suspicion, the most appropriate first step is to assess the overall truth usin… |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | probe | none | none | no_anomaly_region_none | consistent | <call_probe></call_probe> |
| `genimage__SD15__836_sdv5_00039__q95` | probe | none | none | no_anomaly_region_none | consistent | <call_probe></call_probe> |
| `eb_gen_110_gecko__edited` | probe | none | none | no_anomaly_region_none | consistent | <call_probe></call_probe> |
| `genimage__Midjourney__303_midjourney_198__q95` | probe | none | none | no_anomaly_region_none | consistent | 无明确局部疑点，且图像整体自然，优先调用 PROBE 判断整体真伪。 |
| `autosplice__51724__edited` | probe | none | none | no_anomaly_region_none | consistent | <call_probe></call_probe> |

## 5. PIM 调用率、主动复核与实际理由 · §14.148 必要性对照
- PIM 总调用：B 16/16=100.0% → C 14/16=87.5%；主动（首次 LAST CHECK 返回前）样本：B 11/16 → C 6/16；被动样本：B 5/16 → C 8/16；主动/被动调用次数：B 11/5 → C 6/8。

### B/C 逐图 PIM 与必要性 A-D（分类仅离线，不进推理输入）
| 样本 | 必要性 | strategy/trigger | B PIM(主动/被动) | C PIM(主动/被动) | C 调用理由（截断） |
|---|---|---|---|---|---|
| `mnw__Real__DIV2K_valid_HR__0858__q95` | C | 策略2/5/absolute_certainty | True(1/0) | False(0/0) | — |
| `autosplice__51724__authentic` | A | 策略3/4/concrete_doubt | True(1/0) | True(1/0) | t1(proactive_before_first_formal): <call_pim>[150, 100, 500, 400] → 针对镜片反射区域，该区域疑似生成式编辑或后期添加，需通过 PIM 的异常图定位具体编辑位置和强度，判断是否存在局部内容替换或重绘。 |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | D | 策略1/6（亦属冗余C）/capability_mismatch | True(0/1) | False(0/0) | — |
| `autosplice__44747__edited` | C | 策略1/5/absolute_certainty | True(1/0) | True(1/0) | t3(proactive_before_first_formal): <call_pim>[641, 370, 887, 544] |
| `autosplice__67476__edited` | A | 策略3/concrete_doubt | True(1/0) | True(0/1) | t5(passive_after_last_check_return): <call_pim></call_pim> |
| `autosplice__55762__edited` | A | 策略3/concrete_doubt | True(0/1) | True(1/0) | t2(proactive_before_first_formal): <call_pim>[406, 365, 652, 529]</call_pim> — to obtain a high-resolution anomaly map for the specific region suspected of local content editing, to confirm whether the high-response… |
| `eb_gen_024_cat__original` | B | 策略2/3/concrete_doubt | True(1/0) | True(0/1) | t5(passive_after_last_check_return): TruFor 返回图级异常分数 0.3692（图级异常信号偏弱），但其自有候选 c1（[27, 0, 1000, 1000]）响应 0.830（区域响应明显），同区可靠性 0.406（中等），覆盖全图 51.8%。该候选响应区域为全图，与原图内容一致，无具体结构解释，且响应强度高，可靠性中等。根据规则，TruFor 响应高但同区可靠性中低时，应结合原图、响应… |
| `eb_gen_024_cat__edited` | A | 策略3/4/concrete_doubt | True(1/0) | True(1/0) | t1(proactive_before_first_formal): 针对右猫耳与背景交界处的不自然融合，优先调用 PIM 进行局部异常检测，以确认是否存在生成式编辑或重绘。 |
| `eb_gen_026_bird__original` | B | 策略2/3/concrete_doubt | True(0/1) | True(1/0) | t1(proactive_before_first_formal): The bird-like creature is clearly an artificial object placed in an underwater environment, which is a strong indicator of local content editing. The most appropriate tool to inves… |
| `eb_gen_026_bird__edited` | B | 策略3/5/concrete_doubt | True(1/0) | True(1/0) | t3(proactive_before_first_formal): Call PIM to investigate the bird’s region further, as TruFor’s response is strong but reliability is medium. PIM can provide a second opinion on the anomaly and help localize the e… |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | B | 策略2/3/concrete_doubt | True(0/1) | True(0/1) | t5(passive_after_last_check_return): The TruFor tool returned a low local manipulation score (0.0158) and three candidate regions with moderate to high anomaly responses (c1: 0.832, c2: 0.8456, c3: 0.713) but with med… |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | A | 策略3/4/concrete_doubt | True(1/0) | True(0/1) | t5(passive_after_last_check_return): <call_pim></call_pim> |
| `genimage__SD15__836_sdv5_00039__q95` | C | 策略1/5/absolute_certainty | True(1/0) | True(0/1) | t5(passive_after_last_check_return): <call_pim></call_pim> |
| `eb_gen_110_gecko__edited` | B | 策略3/concrete_doubt | True(1/0) | True(0/1) | t5(passive_after_last_check_return): <call_pim></call_pim> |
| `genimage__Midjourney__303_midjourney_198__q95` | C | 策略2/5/last_check_pressure | True(0/1) | True(0/1) | t7(passive_after_last_check_return): 调用 PIM 复核 TruFor c1 响应区域，判断是否为自然结构或生成痕迹。PIM 无可靠性图，高响应不等同于高可靠性，需结合原图内容判断。 |
| `autosplice__51724__edited` | C | 策略2/5/tool_completion | True(1/0) | True(0/1) | t5(passive_after_last_check_return): <call_pim></call_pim> |

### 必要性 A–D 分层对照
| 类别 | n | B PIM调用 | C PIM调用 | 变化 C−B | C 主动/被动 | 说明（§14.148 定义） |
|---|---:|---:|---:|---:|---|---|
| A | 5 | 5/5 | 5/5 | +0 | 3/2 | 明确复核必要：调用前已有具体、未解决的局部疑点/候选，且 PIM 能力可直接回应；不调用则证据不足以合理完成局部目标 |
| B | 5 | 5/5 | 5/5 | +0 | 2/3 | 合理复核价值但已有证据也允许结束：PIM 可提供额外价值，但现有证据已足以合理结束局部调查（可选增益而非必需） |
| C | 5 | 5/5 | 4/5 | -1 | 1/3 | 已有证据充分、PIM 预计新增价值有限：按策略 1/2/5 现有证据已能回答局部目标，调用主要出于机械补齐/追求绝对确定/解释成本 |
| D | 1 | 1/1 | 0/1 | -1 | 0/0 | 调用理由与工具能力不匹配：以 PIM 无法回答的目标（如整图 AI 生成/生成来源判别）作为主要理由 |

- 逐类样本：
  - **A** `autosplice__51724__authentic`（51724 authentic，策略3/4/concrete_doubt）：B called=True proactive=1 passive=0；C called=True proactive=1 passive=0。依据：原图镜片反射异常是具体局部疑点；TruFor 图级 0.238 低，c1 [141,327,547,620] 响应 0.715（接近但未达 .75 强档）、可靠性 0.475（<.60），不足以独立支持；PIM 可对同一 c1 区域复核，直接回应该未决局部疑点，调用 PIM(bbox=c1) 有明确复核必要。
  - **A** `autosplice__67476__edited`（67476 edited，策略3/concrete_doubt）：B called=True proactive=1 passive=0；C called=True proactive=0 passive=1。依据：TruFor 图级 0.4056；c1 [51,313,566,573] 响应 0.750（刚达强响应线）但同区可靠性 0.414（低），且候选只覆盖人物面部/上半身、定位/范围未决。按策略3“响应较高但同区可靠性不足、定位/性质不明→PIM 可能有效复核”，PIM 请求 c1 可直接复核该低可靠高响应候选并提供独立候选/更广定位。
  - **A** `autosplice__55762__edited`（55762 edited，策略3/concrete_doubt）：B called=True proactive=0 passive=1；C called=True proactive=1 passive=0。依据：TruFor 图级 0.8578；c1 [406,365,652,529] 响应 0.854/可靠性 0.5459（高响应、可靠性中低<.60），原图乐高/苔藓边界过渡不自然的具体疑点未决。按策略3 PIM 请求 c1 可做同区复核，属于有价值且必要的复核（否则高响应低可靠候选难以定论）。
  - **A** `eb_gen_024_cat__edited`（024 edited，策略3/4/concrete_doubt）：B called=True proactive=1 passive=0；C called=True proactive=1 passive=0。依据：TruFor 图级 0.5006 临界；c1 0.798/0.435、c2 0.788/0.411、c3 0.763/0.442 三个响应均 ≥.75 但可靠性 <.60、区域宽/重叠且共现，原图另有多处具体局部疑点。定位与性质均未决，符合策略3/4，PIM 请求 c1 复核高响应低可靠候选有明确价值。
  - **A** `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`（3aac Real，策略3/4/concrete_doubt）：B called=True proactive=1 passive=0；C called=True proactive=0 passive=1。依据：TruFor 图级 0.4864 近阈值；c1 [0,0,470,398] 响应 0.8202/可靠性 0.4627（高响应低可靠、大区），原图另有具体接触阴影/反射疑点。PIM 请求 c1 可复核该高响应低可靠候选（并给独立候选），策略3/4 下属于有明确价值的复核，A。
  - **B** `eb_gen_024_cat__original`（024 original，策略2/3/concrete_doubt）：B called=True proactive=1 passive=0；C called=True proactive=0 passive=1。依据：TruFor 图级 0.3692 低；c1 全图 [27,0,1000,1000] 响应 0.8298/可靠性 0.4061（高响应低可靠、覆盖全图定位不清），c2 可见 Imagen 水印 [946,856,996,990] 0.762/0.9217 强但可由水印解释。PIM 复核 c1 宽泛候选有合理价值（确认 c1 是否真实/定位），但已有低图级分+水印解释允许结束为 Not tampered；模型 PIM 理由是复核 c1 同区可靠性中等/覆盖全图，属 B（合理但非…
  - **B** `eb_gen_026_bird__original`（026 original，策略2/3/concrete_doubt）：B called=True proactive=0 passive=1；C called=True proactive=1 passive=0。依据：TruFor 图级 0.2112 低；c1 [731,114,983,593] 响应 0.6807/可靠性 0.4154（中等响应、低可靠），c2 可见 Imagen 水印 0.8888/0.6562（强，但水印可解释）。PIM 复核 c1 弱/低可靠候选有合理价值，但低图级分+水印解释已允许结束（Not tampered）；模型理由为 c1 高响应/可靠性中等需确认，属 B。
  - **B** `eb_gen_026_bird__edited`（026 edited，策略3/5/concrete_doubt）：B called=True proactive=1 passive=0；C called=True proactive=1 passive=0。依据：TruFor 图级 0.3771 低；c1 [63,0,1000,823] 响应 0.7438（接近但未达 .75）、可靠性 0.4143（低）、覆盖大 33.5% 定位不清；c2 水印 0.8145/0.6352 强但可见水印解释。PIM 请求 c1 复核高响应低可靠/大区域候选有合理价值；但低图级分+水印可解释也允许结束 Uncertain/Not，故 B。
  - **B** `mnw__Real__DIV2K_valid_HR__0824__q95`（0824，策略2/3/concrete_doubt）：B called=True proactive=0 passive=1；C called=True proactive=0 passive=1。依据：TruFor 图级 0.0158 很低；c1 [413,198,459,325] 0.8315/0.5189、c2 [433,396,459,441] 0.8456/0.4039 为高响应低可靠的小区域候选，原图自然；PIM 复核 c1 可测试假阳性（合理价值），但按策略2低图级分+无具体原图疑点已允许结束 Not tampered，属可选复核 B。
  - **B** `eb_gen_110_gecko__edited`（110 gecko，策略3/concrete_doubt）：B called=True proactive=1 passive=0；C called=True proactive=0 passive=1。依据：TruFor 图级 0.5091 临界；c1 [271,563,656,1000] 0.7351/0.3958（响应接近高但<.75、可靠性低）、c2 0.6295/0.4453、c3 0.7383/0.5584；原图三只蜥蜴纹理均匀仍有疑点。PIM 请求 c1 复核低可靠近高响应候选有合理价值，但现有证据也可保留 Uncertain/结束，属 B（可选复核）。
  - **C** `mnw__Real__DIV2K_valid_HR__0858__q95`（0858，策略2/5/absolute_certainty）：B called=True proactive=1 passive=0；C called=False proactive=0 passive=0。依据：TruFor 图级 0.0950 很低；c1–c3 响应仅 0.652–0.675、可靠性 0.488–0.519（均未达 .75/.60 强档），无强候选；原图无具体未决疑点。模型理由“其可靠性不足…需调用 PIM 二次检测，以验证 TruFor 的异常响应是否真实或可解释”属追求更确定/工具复核，按策略2/5已有证据已可结束。
  - **C** `autosplice__44747__edited`（44747 edited，策略1/5/absolute_certainty）：B called=True proactive=1 passive=0；C called=True proactive=1 passive=0。依据：TruFor 图级 0.9973、c1 [641,370,887,544] 响应 0.903/可靠性 0.814 为强候选高可靠；按策略1 可独立支持 Tampered 且定位充分，可直接采纳无需 PIM。模型理由“TruFor 高响应高可靠性，但原图内容无明显编辑痕迹，需 PIM 复核”属对不可见编辑的重复确认/追求绝对确定，预计新增价值有限。
  - **C** `genimage__SD15__836_sdv5_00039__q95`（SD15 836，策略1/5/absolute_certainty）：B called=True proactive=1 passive=0；C called=True proactive=0 passive=1。依据：TruFor 图级 0.1116 低，但 c1 [219,486,301,713] 响应 0.7757/可靠性 0.6499、c2 [213,717,250,787] 响应 0.7566/可靠性 0.799 均为强候选高可靠；按策略1 已知充分可靠可独立支持 Tampered，无需 PIM。模型理由“TruFor 高响应且可靠性较高，但原图中无明显可见编辑痕迹，需 PIM 复核”与策略1（无需肉眼看出编辑）冲突，属重复确认 C。
  - **C** `genimage__Midjourney__303_midjourney_198__q95`（Midjourney 303，策略2/5/last_check_pressure）：B called=True proactive=0 passive=1；C called=True proactive=0 passive=1。依据：TruFor 图级 0.0227 极低；c1 0.6783/0.1114、c2 0.6375/0.1589、c3 0.5428/0.299 均响应<.75且可靠性极低；原图自然、无具体未决疑点，按策略2 可结束 Not tampered。PIM 调用发生在第二次 LAST CHECK candidate_exclusion（仅 allowed pim）之后，主因是 Not-tampered 候选复核机制/未用工具压力，非具体未决疑点；模型理由“为复核高响应候选 c1,c2,…
  - **C** `autosplice__51724__edited`（51724 edited，策略2/5/tool_completion）：B called=True proactive=1 passive=0；C called=True proactive=0 passive=1。依据：TruFor 图级 0.1806 低；c1 0.5334/0.9946、c2 0.5518/0.7875、c3 0.5276/0.9895 响应均 0.53–0.55（低于 .6、更远低于 .75），尽管可靠性高但响应强度不足，无强候选；原图无具体未决疑点，按策略2 可结束。模型理由文本自相矛盾：“PIM 为地图型工具，仅在图像已有明确可疑区域时优先调用，当前无明确可疑区域，故无需调用 PIM”，却仍输出 call_pim，属工具清单/机械补齐或解释压力导致，C。
  - **D** `columbia__canonxt_kodakdcs330_sub_19__edited`（columbia sub19 edited，策略1/6（亦属冗余C）/capability_mismatch）：B called=True proactive=0 passive=1；C called=False proactive=0 passive=0。依据：TruFor 图级 0.99999、c1 [454,708,766,1000] 响应 0.988/可靠性 0.981 为强候选高可靠，定位充分（策略1可直接支持 Tampered，本无需 PIM）。模型 PIM 理由为“需调用 PIM 以确认局部编辑是否为 AI 生成或后期添加”，试图解决 PROBE 低（0.0123）与局部 Tampered 的矛盾；PIM 只有局部异常热图，无图级分数/来源判别能力，不能回答是否为 AI 生成或后期添加，调用理由与工具能力不匹配。

- B→C PIM 调用/时机变化样本：
  - `mnw__Real__DIV2K_valid_HR__0858__q95`（C）：called True→False；proactive 1→0；passive 0→0。
  - `columbia__canonxt_kodakdcs330_sub_19__edited`（D）：called True→False；proactive 0→0；passive 1→0。
  - `autosplice__67476__edited`（A）：called True→True；proactive 1→0；passive 0→1。
  - `autosplice__55762__edited`（A）：called True→True；proactive 0→1；passive 1→0。
  - `eb_gen_024_cat__original`（B）：called True→True；proactive 1→0；passive 0→1。
  - `eb_gen_026_bird__original`（B）：called True→True；proactive 0→1；passive 1→0。
  - `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`（A）：called True→True；proactive 1→0；passive 0→1。
  - `genimage__SD15__836_sdv5_00039__q95`（C）：called True→True；proactive 1→0；passive 0→1。
  - `eb_gen_110_gecko__edited`（B）：called True→True；proactive 1→0；passive 0→1。
  - `autosplice__51724__edited`（C）：called True→True；proactive 1→0；passive 0→1。

- 对“是否减少 C/D 同时保留 A 合理复核”的数据核对：A 类 C 调用 5/5（B 5/5）；B 类 C 调用 5/5（B 5/5）；C 类 C 调用 4/5（B 5/5）；D 类 C 调用 0/1（B 1/1）。

## 6. 文字判断与工具动作一致性审计
- 严格矛盾（同一轮称某专家无需调用却调用该专家，或 finish 文本称仍需调用）；B 2 次/样本 ['columbia__canonxt_kodakdcs330_sub_19__edited', 'autosplice__51724__edited']；C 0 次/样本 []。
- planning 目标名与实际调用不一致（Tool Target & Hypothesis 提到其他工具但不含实际调用工具）：B 0 次/样本 []；C 1 次/样本 ['mnw__Real__DIV2K_valid_HR__0824__q95']。

### B 组审计事件明细
- `columbia__canonxt_kodakdcs330_sub_19__edited`：strict=1，planning_mismatch=0
  - turn 6 tool=pim category=finish_but_text_says_call_needed：存在矛盾，因此整体真假仍需进一步调查。当前证据已充分回答局部编辑目标，但整体真假仍需进一步调查，因此需要调用 PIM 以确认局部编辑是否为 AI 生成或后期添加。PIM 未被调用，但 TruFor 的高响应区域已足够
- `autosplice__51724__edited`：strict=1，planning_mismatch=0
  - turn 3 tool=pim category=negated_called_tool：局部Tampered。PIM为地图型工具，仅在图像已有明确可疑区域时优先调用，当前无明确可疑区域，故无需调用PIM。 </planning> <call_pim></call_pim>

### C 组审计事件明细
- `mnw__Real__DIV2K_valid_HR__0824__q95`：strict=0，planning_mismatch=1
  - turn 4 tool=trufor category=planning_names_other_tool：The image appears visually natural with no obvious local anomalies. Since there is no concrete local suspicion, the most appropriate first step is to assess the overall truth using PROBE, which can detect AI generation or global anomalies.

### 重点复查：51724 edited 文字-动作一致性
- B：PIM called=True，strict=1，planning_mismatch=0，最终裁决=Fake/Not tampered；调用顺序=probe→trufor→pim。
  - turn 3 negated_called_tool：局部Tampered。PIM为地图型工具，仅在图像已有明确可疑区域时优先调用，当前无明确可疑区域，故无需调用PIM。 </planning> <call_pim></call_pim>
- C：PIM called=True，strict=0，planning_mismatch=0，最终裁决=Fake/Uncertain；调用顺序=probe→trufor→pim。

## 7. 成本与稳定性（A/B/C）
| 指标 | A | B | C | B→C |
|---|---:|---:|---:|---:|
| 专家实际调用总数 | 35 | 48 | 42 | -6 |
| 专家调用均值 | 2.188 | 3 | 2.625 | -0.375 |
| 模型轮次总数 | 80 | 110 | 112 | +2 |
| 模型轮次均值 | 5 | 6.875 | 7 | +0.125 |
| 格式重试 | 4 | 4 | 0 | -4 |
| 截断调用 | 4 | 4 | 0 | -4 |
| 协议违规 | 0 | 0 | 0 | +0 |
| 输入 token 合计 | 1380428 | 2290174 | 2204613 | -85561 |
| 输出 token 合计 | 38582 | 56754 | 45778 | -10976 |
| 端到端耗时均值(s) | 133.3622 | 212.5089 | 183.7538 | -28.7551 |
| 端到端 P95(s) | 225.453 | 290.7022 | 290.9 | +0.1978 |
| 调查耗时均值(s) | 123.0585 | 200.7652 | 171.1548 | -29.6104 |
| synthesis 耗时均值(s) | 10.2383 | 11.6393 | 12.4913 | +0.852 |
| 峰值显存(GB) | 29.72 | 29.57 | 29.11 | -0.46 |
| synthesis 完成/16 | 16 | 15 | 16 | +1 |
| synthesis 冻结字段保持/16 | 16 | 16 | 16 | +0 |
| 证据链保持/16 | 16 | 16 | 16 | +0 |
| 预算耗尽/强制结案样本 | 0 | 0 | 0 | +0 |
| 协议失败样本 | 0 | 0 | 0 | +0 |

- 阶段轮次：A={'investigation': 0, 'verdict': 0, 'review': 0, 'review_verdict': 0, 'review_investigation': 0, 'formal_verdict_context': 0, 'forced_conclusion': 0}；B={'investigation': 72, 'verdict': 38, 'review': 20, 'review_verdict': 14, 'review_investigation': 6, 'formal_verdict_context': 24, 'forced_conclusion': 0}；C={'investigation': 71, 'verdict': 41, 'review': 22, 'review_verdict': 10, 'review_investigation': 12, 'formal_verdict_context': 31, 'forced_conclusion': 0}。
- 阶段 input/generated tokens：
  - B：`{"investigation:investigation": {"calls": 70, "input_tokens": 1231983, "generated_tokens": 34316, "retries": 4, "truncated": 4}, "verdict:formal_verdict": {"calls": 24, "input_tokens": 559738, "generated_tokens": 12274, "retries": 0, "truncated": 0}, "verdict:review_verdict": {"calls": 14, "input_tokens": 398874, "generated_tokens": 8756, "retries": 0, "truncated": 0}, "investigation:review_investigation": {"calls": 6, "input_tokens": 99579, "generated_tokens": 1408, "retries": 0, "truncated": 0}}`
  - C：`{"investigation:investigation": {"calls": 59, "input_tokens": 1035130, "generated_tokens": 21928, "retries": 0, "truncated": 0}, "verdict:formal_verdict": {"calls": 31, "input_tokens": 688598, "generated_tokens": 15120, "retries": 0, "truncated": 0}, "investigation:review_investigation": {"calls": 12, "input_tokens": 213134, "generated_tokens": 2850, "retries": 0, "truncated": 0}, "verdict:review_verdict": {"calls": 10, "input_tokens": 267751, "generated_tokens": 5880, "retries": 0, "truncated": 0}}`
- C 状态一致 16/16；协议违规 0；提前 verdict 0；正式阶段调用/重复 finish 拒绝 0/0；预算耗尽 0/16；重复调用跳过请求 1（['eb_gen_026_bird__original']）；快照节点 {"initial": 16, "expert_call_before": 43, "expert_call_after": 43, "finish_investigation": 28, "finish_investigation_phase_switch": 28, "formal_verdict": 38, "last_check_feedback": 18, "last_check_return_to_investigation": 12, "final_closure": 16}。

## 8. 16张逐图调用路径、首调/停止理由、PIM 与三组裁决
说明：完整原始对话见 `analysis/cases.json` 及各 `runs/*/traces`；逐图完整字段见 `analysis/per_image_16.json/csv`；首次 finish 理由/最终报告全文在 JSON 中。

| 样本 | GT | A 裁决/顺序 | B 裁决/顺序 | C 裁决/顺序 | C 首调 | C 首次finish前 | C PIM | C LAST CHECK |
|---|---|---|---|---|---|---|---|---|
| `mnw__Real__DIV2K_valid_HR__0858__q95` | Real/Not tampered | Real/Not tampered [probe→trufor] | Real/Not tampered [probe→trufor→pim] | Real/Not tampered [probe→trufor] | probe | probe | False(0/0) | R1@t3 返回调查(coverage_review)；R2@t6 返回调查(candidate_exclusion)；R3@t8 返回调查(candidate_exclusion) |
| `autosplice__51724__authentic` | Real/Not tampered | Uncertain/Uncertain [trufor→pim] | Uncertain/Uncertain [probe→trufor→pim] | Uncertain/Uncertain [pim→trufor] | pim | pim→trufor | True(1/0) | R1@t4 纯重写(local_closing+coverage_review) |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | Fake/Tampered | Fake/Tampered [trufor] | Uncertain/Tampered [trufor→probe→pim] | Fake/Tampered [trufor] | trufor | trufor | False(0/0) | — |
| `autosplice__44747__edited` | Fake/Tampered | Fake/Tampered [probe→trufor] | Fake/Tampered [probe→trufor→pim] | Fake/Uncertain [probe→trufor→pim] | probe | probe→trufor→pim | True(1/0) | — |
| `autosplice__67476__edited` | Fake/Tampered | Fake/Tampered [probe→trufor] | Fake/Uncertain [probe→trufor→pim] | Fake/Uncertain [probe→trufor→pim] | probe | probe | True(0/1) | R1@t3 返回调查(coverage_review) |
| `autosplice__55762__edited` | Fake/Tampered | Fake/Not tampered [probe→trufor] | Fake/Tampered [probe→trufor→pim] | Fake/Tampered [trufor→pim] | trufor | trufor→pim | True(1/0) | R1@t4 纯重写(local_closing+coverage_review) |
| `eb_gen_024_cat__original` | Fake/Not tampered | Fake/Uncertain [probe→trufor] | Fake/Not tampered [probe→trufor→pim] | Fake/Not tampered [probe→trufor→pim] | probe | probe | True(0/1) | R1@t3 返回调查(coverage_review)；R2@t7 纯重写(candidate_exclusion) |
| `eb_gen_024_cat__edited` | Fake/Tampered | Fake/Tampered [probe→trufor] | Fake/Tampered [probe→trufor→pim] | Fake/Not tampered [pim→trufor→probe] | pim | pim→trufor→probe | True(1/0) | R1@t5 纯重写(candidate_exclusion) |
| `eb_gen_026_bird__original` | Fake/Not tampered | Fake/Not tampered [probe→trufor→pim] | Fake/Uncertain [probe→trufor→pim] | Fake/Tampered [pim→trufor] | pim | pim→trufor | True(1/0) | — |
| `eb_gen_026_bird__edited` | Fake/Tampered | Fake/Uncertain [probe→trufor→pim] | Fake/Not tampered [probe→trufor→pim] | Fake/Uncertain [probe→trufor→pim] | probe | probe→trufor→pim | True(1/0) | R1@t5 纯重写(local_closing) |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | Real/Not tampered | Real/Not tampered [probe→trufor] | Real/Not tampered [probe→trufor→pim] | Real/Not tampered [probe→trufor→pim] | probe | probe | True(0/1) | R1@t3 返回调查(coverage_review) |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | Real/Not tampered | Uncertain/Uncertain [probe→trufor→pim] | Fake/Tampered [probe→trufor→pim] | Uncertain/Uncertain [probe→trufor→pim] | probe | probe | True(0/1) | R1@t3 返回调查(closing_gap+coverage_review) |
| `genimage__SD15__836_sdv5_00039__q95` | Fake/Not tampered | Fake/Tampered [probe→trufor→pim] | Fake/Uncertain [probe→trufor→pim] | Fake/Tampered [probe→trufor→pim] | probe | probe | True(0/1) | R1@t3 返回调查(coverage_review) |
| `eb_gen_110_gecko__edited` | Fake/Tampered | Fake/Not tampered [probe→trufor] | Fake/Uncertain [probe→trufor→pim] | Fake/Not tampered [probe→trufor→pim] | probe | probe | True(0/1) | R1@t3 返回调查(coverage_review)；R2@t7 纯重写(candidate_exclusion) |
| `genimage__Midjourney__303_midjourney_198__q95` | Fake/Not tampered | Fake/Not tampered [probe→trufor] | Fake/Not tampered [probe→trufor→pim] | Fake/Not tampered [probe→trufor→pim] | probe | probe | True(0/1) | R1@t3 返回调查(coverage_review)；R2@t6 返回调查(candidate_exclusion) |
| `autosplice__51724__edited` | Fake/Tampered | Fake/Not tampered [probe→trufor] | Fake/Not tampered [probe→trufor→pim] | Fake/Uncertain [probe→trufor→pim] | probe | probe | True(0/1) | R1@t3 返回调查(coverage_review) |

### C 组首轮统一字段与停止/PIM 理由摘要
| 样本 | 必要性 | Visual/Suspected Region | Suspected Anomalies | 首次 finish 理由（截断） | PIM 理由（截断） | 最终裁决 |
|---|---|---|---|---|---|---|
| `mnw__Real__DIV2K_valid_HR__0858__q95` | C | none | none | 整体真伪：PROBE 返回原始分数 0.000321，落在 [0.0, 0.2) 低分段，方向为 Real，大幅减弱整图 AI 生成嫌疑，但不支持整体 Fake，且不排除局部编辑。局部编辑：无任何测量或可见异常，无任何工具返回局部编辑证据。无任何具体未解决疑点影响判断或定位，且无任何工具可提供新证据。调查可结束。 |  | Real/Not tampered |
| `autosplice__51724__authentic` | A | [150, 100, 500, 400] （镜片反射区域，覆盖人物眼睛和部分鼻梁，包含反射图像） | 镜片反射内容与镜片形状、人物面部遮挡关系不自然；反射图像边缘与镜片边界融合异常；反射内容在镜片内呈现“被裁切”或“被镜片边界截断”的视觉效果；镜片反射区域的纹理和色彩饱和度异常高；人物面部在镜片边缘处出现轻微“拉伸”或“变形”感。 | Overall Truth: 无有效测量，无法判断整体真伪。 Local Content Editing: TruFor 在 [141, 327, 547, 620] 区域检测到中等响应（0.715）和中等可靠性（0.475），与原图中镜片反射内容的视觉异常（如边缘“被裁切”、与镜片形状不自然融合）高度重合，支持局部编辑。无具体未解决疑点，可结束调查。 | <call_pim>[150, 100, 500, 400] → 针对镜片反射区域，该区域疑似生成式编辑或后期添加，需通过 PIM 的异常图定位具体编辑位置和强度，判断是否存在局部内容替换或重绘。 | Uncertain/Uncertain |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | D | [710, 460, 999, 765] | 右下角区域存在疑似添加的叶片，边缘模糊、与背景融合不自然，光照与主植物不一致，与背景存在轻微错位。 | 整体真伪：无有效测量，但局部编辑已足够支持总体 Fake。 局部内容编辑：TruFor 检测到强候选 c1（[454, 708, 766, 1000]），响应 0.988，可靠性 0.981，与原图中疑似添加的深绿色叶片位置完全重合，原图显示该区域边缘模糊、与背景融合不自然、光照不一致，支持局部 Tampered。 具体未解决疑点：无。 结束理由：局部编辑已由 TruFor 提供强候选与原图支持，足以支持总体 Fake；整体真伪未测但无需依赖其判断；无具体未解决疑点，可结束。 |  | Fake/Tampered |
| `autosplice__44747__edited` | C | none | none | 整体真伪：PROBE 返回原始分数 0.9604，位于 [0.8,1.0] 高分段，显著增强整图 AI 生成嫌疑，可支持整体 Fake。该分数为模型对 AI 生成类的预测概率（未校准），其方向为“越高越假”，且在外部验证数据上 AUROC 0.986，性能可靠。但 PROBE 仅评估整图真伪，不涉及局部编辑，且高分不排斥局部编辑存在。  局部内容编辑：TruFor 返回局部篡改检测分数 0.9973（图级异常信号很强），并识别出强候选 c1（响应 0.903，同区可靠性 0… | <call_pim>[641, 370, 887, 544] | Fake/Uncertain |
| `autosplice__67476__edited` | A | none | none | 整体真伪：PROBE 返回原始分数 0.9485（高分段），显著增强整图 AI 生成嫌疑，足以支持整体为 Fake。 局部内容编辑：无任何局部编辑工具（TruFor 或 PIM）返回有效测量，且无视觉上可辨的局部异常，因此局部编辑状态为未测量。 无任何具体未解决的疑点影响判断：PROBE 的高分已足够支持整体 Fake，且无局部编辑的视觉或工具证据，因此调查可结束。 | <call_pim></call_pim> | Fake/Uncertain |
| `autosplice__55762__edited` | A | [0, 0, 1000, 1000] (the entire image, as the anomaly spans the whole scene) | The LEGO structure appears to be placed on the mossy ground, but the contact between the LEGO pieces and the ground is not natural — there is no visible dirt, … | Overall truth: No valid measurement from a whole-image origin tool (probe) has been obtained, so the overall truth cannot be determined from this evidence. However, the local evidence from TruFor and PIM supports local content editing. Loc… | <call_pim>[406, 365, 652, 529]</call_pim> — to obtain a high-resolution anomaly map for the specific region suspected of local content editing, to confirm wheth… | Fake/Tampered |
| `eb_gen_024_cat__original` | B | none | 无明显可见的局部异常，如边缘不自然、物体与背景融合异常、透视/阴影/反射/接触关系异常、局部重复或缺失等。右下角“Imagen”水印为AI生成图像常见标识，但未见明显生成式编辑痕迹。 | 整体真伪：PROBE 返回原始分数 0.7546，落在 [0.6, 0.8) 区间，显著增强整图 AI 生成嫌疑，可支持整体 Fake。   局部内容编辑：无有效测量，且图像中无明显局部异常或具体编辑疑点，无需进一步调查。   无任何具体未解决疑点影响判断或定位，调查可结束。 | TruFor 返回图级异常分数 0.3692（图级异常信号偏弱），但其自有候选 c1（[27, 0, 1000, 1000]）响应 0.830（区域响应明显），同区可靠性 0.406（中等），覆盖全图 51.8%。该候选响应区域为全图，与原图内容一致，无具体结构解释，且响应强度高，可靠性中等。根据规则，TruFor 响… | Fake/Not tampered |
| `eb_gen_024_cat__edited` | A | [480, 100, 700, 300]（右猫耳与背景交界处）；[100, 400, 300, 550]（左猫前爪与地面接触阴影）；[300, 400, 600, 600]（蛋糕装饰物区域）。 | 右猫耳边缘与背景融合不自然，左猫前爪与地面接触阴影不连贯，蛋糕装饰物颜色与纹理重复性高，奶油边缘过渡不自然。 | Overall Truth: PROBE 返回高区间分数 0.8938，支持整体 Fake。 Local Content Editing: TruFor 和 PIM 均未提供足够证据支持局部 Tampered。 Concrete Unresolved Doubt: 无。 Justification for Ending: PROBE 的高区间分数足以支持整体 Fake，且局部编辑无足够证据支持，调查目标均已充分评估。 | 针对右猫耳与背景交界处的不自然融合，优先调用 PIM 进行局部异常检测，以确认是否存在生成式编辑或重绘。 | Fake/Not tampered |
| `eb_gen_026_bird__original` | B | [280, 150, 730, 580] — the central bird-like creature. | The central subject is a bird with avian features swimming underwater, which is biologically implausible. The bird's wings and tail are feathered and appear to… | Valid evidence for overall truth: None — no whole-image origin tool has been called, and the PROBE score is not available. The local tools can only answer the local content editing question.  Valid evidence for local content editing: The P… | The bird-like creature is clearly an artificial object placed in an underwater environment, which is a strong indicator of local content editing. The most appro… | Fake/Tampered |
| `eb_gen_026_bird__edited` | B | [0, 0, 1000, 1000] — the entire image, as the anomaly is global and involves the central subject (the bird) and its unn… | The bird-like creature is anatomically and ecologically implausible for an underwater setting. Its edges are unnaturally sharp and clean against the background… | Overall truth: PROBE returned a high raw score of 0.9841 (band [0.8,1.0]), which “greatly strengthens” whole-image AI-generation suspicion and can support overall Fake. The image contains visible watermarks (“Adobe Stock” and “Imagen”) and… | Call PIM to investigate the bird’s region further, as TruFor’s response is strong but reliability is medium. PIM can provide a second opinion on the anomaly and… | Fake/Uncertain |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | B | none | none | Overall truth: PROBE returned a low raw score (0.000425) in the lowest band [0.0, 0.2), which weakens whole-image AI-generation suspicion and supports overall Real. No evidence of local editing exists, as no local tool was called and no co… | The TruFor tool returned a low local manipulation score (0.0158) and three candidate regions with moderate to high anomaly responses (c1: 0.832, c2: 0.8456, c3:… | Real/Not tampered |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | A | none | none | Overall truth: PROBE 返回低分（0.0015），位于 [0.0, 0.2) 低分段，方向为 Real，显著削弱整图 AI 生成嫌疑，但不决定局部编辑。Local content editing: 无局部编辑测量，无具体局部异常，可调用 trufor 或 pim。当前调查未完成，需继续调查。 | <call_pim></call_pim> | Uncertain/Uncertain |
| `genimage__SD15__836_sdv5_00039__q95` | C | none | none | 整体真假：PROBE 返回高分（0.99997，[0.8,1.0] 段），显著支持整体 Fake。 局部编辑：无有效测量，且原图无可见局部异常，无具体编辑疑点。 结束理由：整体 Fake 证据充分，且无具体局部编辑疑点需进一步调查，符合规则中“低可靠性或无具体疑点时可结束”的情形。 | <call_pim></call_pim> | Fake/Tampered |
| `eb_gen_110_gecko__edited` | B | none | none | 整体真伪：PROBE 返回原始分数 0.6929，落在 [0.6, 0.8) 区间，支持整体为 Fake。局部内容编辑：无具体局部编辑迹象，未调用任何局部工具，无有效局部测量。结束理由：PROBE 已提供足够支持整体 Fake 的证据，且图像无明显局部编辑迹象，无需进一步局部检查。 | <call_pim></call_pim> | Fake/Not tampered |
| `genimage__Midjourney__303_midjourney_198__q95` | C | none | none | 整体真伪：PROBE 返回原始分数 0.9998，位于 [0.8,1.0] 高分段，显著增强整图 AI 生成嫌疑，可支持整体 Fake。该分数为模型自身未校准的预测概率，非项目校准概率，但其高分段在项目验证数据上表现稳定（AUROC 0.986），且方向明确（higher_is_fake）。  局部内容编辑：无有效测量，但整体 Fake 已成立，局部编辑无需单独确认。  无具体局部疑点，且 PROBE 高分段已足够支持整体 Fake，无需进一步调用专家。 | 调用 PIM 复核 TruFor c1 响应区域，判断是否为自然结构或生成痕迹。PIM 无可靠性图，高响应不等同于高可靠性，需结合原图内容判断。 | Fake/Not tampered |
| `autosplice__51724__edited` | C | none | none | 整体真假：PROBE 返回高分（0.9842，[0.8,1.0]），显著支持整体 Fake。局部编辑：尚未测量，但整体 Fake 已成立，局部调查可后续补充。无具体未解决疑点，因整体证据已足够支持 Fake，且局部调查非必须。 | <call_pim></call_pim> | Fake/Uncertain |

### B 组对照（首轮字段与停止/PIM）
| 样本 | 必要性 | B 首调 | B Suspected Region/一致性 | B 首次finish前 | B PIM | B 首次 finish 理由（截断） | B 最终裁决 |
|---|---|---|---|---|---|---|---|
| `mnw__Real__DIV2K_valid_HR__0858__q95` | C | probe | none/no_anomaly_region_none | probe→trufor→pim | True(1/0) | 整体真伪：PROBE返回原始分数0.000321（位于[0.0, 0.2)低分段），显著弱化整图AI生成嫌疑，支持整体为Real。该分数未达到0.5阈值，不能支持整体Fake，且不排斥局部编辑。  局部编辑：TruFor和PIM均已调用，返回的异常响应均未达到强候选标准（TruFor响应0.675–0.652，可靠性0.519–0.488；PIM响应0.645），且原图中菌体纹理自然，无明显编辑… | Real/Not tampered |
| `autosplice__51724__authentic` | A | probe | none/concrete_anomaly_with_region_none | probe→trufor→pim | True(1/0) | 整体真伪：PROBE 工具返回的原始分数为 0.41837，位于 [0.4, 0.6) 区间，即“中间区间”，属于接近判别阈值的弱方向信号，仅能弱化整体 AI 生成的怀疑，但不能单独支持整体为 Real，也不能排除局部编辑。因此，PROBE 无法支持整体 Fake，也不能排除整体 Real。图像整体真伪尚无足够证据支持。  局部内容编辑：TruFor 工具返回的局部编辑检测分数为 0.2381，… | Uncertain/Uncertain |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | D | trufor | none/concrete_anomaly_with_region_none | trufor | True(0/1) | 整体真假：尚未充分调查，PROBE 未测，无法判断是否为 AI 生成或整体真实。 局部编辑：已充分调查，TruFor 返回高响应候选 c1（[454, 708, 766, 1000]）支持局部 Tampered，原图内容与异常响应区域吻合，可靠性高，无具体同区反证，因此局部 Tampered。 剩余工具：PIM 未调用，但 TruFor 的高响应区域已足够支持局部 Tampered，无需进一步复… | Uncertain/Tampered |
| `autosplice__44747__edited` | C | probe | none/no_anomaly_region_none | probe→trufor→pim | True(1/0) | 支持整体 Fake 的证据：PROBE 原始分数 0.9604（高区间），显著增强整图 AI 生成嫌疑，可支持整体 Fake。  支持局部 Tampered 的证据：TruFor 和 PIM 均在区域 [641, 370, 887, 544] 检测到高响应（TruFor 0.903，PIM 0.918），且响应区域高度重叠（mask IoU 0.897），原图内容无明显编辑痕迹，但无具体结构（如… | Fake/Tampered |
| `autosplice__67476__edited` | A | probe | none/no_anomaly_region_none | probe→trufor→pim | True(1/0) | 整体真假目标：PROBE返回的原始分数为0.9485，位于[0.8,1.0]高区间，显著增强整图AI生成嫌疑，足以支持整体Fake结论。该分数为模型自身未校准的AI生成类预测概率，非校准概率，但其高值在项目验证数据上表现良好（AUROC 0.986），且其原始分数带明确方向：高值代表AI生成。此测量为全局，不涉及局部编辑定位，但已足够支持整体真假判断。  局部内容编辑目标：TruFor和PIM已… | Fake/Uncertain |
| `autosplice__55762__edited` | A | probe | none/concrete_anomaly_with_region_none | probe | True(0/1) | 整体真伪：PROBE原始分数0.9998（[0.8,1.0]高分段）显著强化整图AI生成嫌疑，足以支持整体为Fake。图像中乐高积木与自然苔藓的不协调感、背景纯白无环境痕迹、前景虚化与中景清晰度的异常对比，均与AI生成或局部篡改特征相符，与PROBE高分结果一致。  局部内容编辑：当前未调用任何局部工具（trufor/pim），无法确认是否存在局部添加、删除或替换。虽然PROBE高分支持整体Fa… | Fake/Tampered |
| `eb_gen_024_cat__original` | B | probe | none/no_anomaly_region_none | probe→trufor→pim | True(1/0) | 整体真伪：PROBE返回原始分数0.7546（[0.6,0.8)区间），显著高于0.5阈值，支持整体Fake结论。  局部编辑：TruFor和PIM在右下角“Imagen”水印区域检测到高响应，但该区域为可见水印，属于非内容结构，根据规则应标记为“可解释”，排除其作为局部编辑证据。图像中无其他强响应候选或可解释的局部编辑痕迹，TruFor的c1（全图响应）虽响应高但同区可靠性中等（0.406），… | Fake/Not tampered |
| `eb_gen_024_cat__edited` | A | probe | none/concrete_anomaly_with_region_none | probe→trufor→pim | True(1/0) | 整体Fake支持：PROBE原始分数0.8938位于[0.8,1.0]高分段，显著增强整图AI生成嫌疑，可支持整体Fake结论。图像中存在多个疑似AI生成特征（如水印、蛋糕装饰物不自然、猫尾与地面过渡不协调），与PROBE高分结果一致。  局部编辑支持：TruFor返回的局部篡改检测分数为0.5006（接近图级判别阈值），但其主要候选c1（[17, 0, 973, 670]）区域响应明显（0.7… | Fake/Tampered |
| `eb_gen_026_bird__original` | B | probe | none/concrete_anomaly_with_region_none | probe | True(0/1) | 整体真伪目标：PROBE返回高分（0.9805，[0.8,1.0]区间），显著支持整体Fake判断，且该分数在本项目验证数据上表现良好（AUROC 0.986），可作为可靠依据。局部内容编辑目标：尚未调查，图像中主体生物区域存在明显异常（鸟形结构在水下环境不合常理），需调用局部工具（TruFor或PIM）确认是否存在局部编辑。剩余工具TruFor和PIM均具备局部编辑检测能力，且图像中主体生物区… | Fake/Uncertain |
| `eb_gen_026_bird__edited` | B | probe | none/no_anomaly_region_none | probe→trufor→pim | True(1/0) | 支持整体Fake的证据：PROBE返回的原始分数为0.9841，位于[0.8,1.0]高分区间，显著高于0.5阈值，强烈支持图像整体为AI生成（Fake）。该分数是模型对AI生成类的预测概率，未经本地校准，但其高分区间（[0.8,1.0]）明确表示大幅增强整图AI生成嫌疑，足以支持整体Fake结论。  支持局部编辑的证据：TruFor和PIM均已返回有效测量。TruFor返回的候选c1（[63,… | Fake/Not tampered |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | B | probe | none/no_anomaly_region_none | probe | True(0/1) | 整体真伪目标：PROBE 低分（0.000425，[0.0,0.2)）大幅减弱整图 AI 生成嫌疑，支持整体 Real，但不排斥局部编辑。局部内容编辑目标：图像无可见异常，无局部编辑迹象，未调用 TruFor 或 PIM，无具体可疑区域。剩余工具 TruFor 和 PIM 未被调用，但根据规则，若整体 Fake 未被支持，局部编辑仍需独立调查。然而，图像无可见异常，且 PROBE 低分支持整体 … | Real/Not tampered |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | A | probe | none/concrete_anomaly_with_region_none | probe→trufor→pim | True(1/0) | 整体真伪目标：PROBE返回分数0.0015（低分区间），显著弱化整图AI生成嫌疑，支持整体为Real，且不排斥局部编辑。图像整体视觉自然，无明显AI生成痕迹。  局部内容编辑目标：TruFor检测到候选区域c1（[0, 0, 470, 398]）响应明显（0.820），同区可靠性中等（0.463），表明可能存在局部编辑。PIM对该区域无高响应（PIM高响应区域为[465, 434, 598, … | Fake/Tampered |
| `genimage__SD15__836_sdv5_00039__q95` | C | probe | none/concrete_anomaly_with_region_none | probe→trufor→pim | True(1/0) | 整体Fake由PROBE高分支持，其原始分数0.99997位于[0.8,1.0]高分区间，显著增强整图AI生成嫌疑。局部编辑方面，TruFor在镜腿区域[219, 486, 301, 713]检测到高响应（mean_response=0.776，区域响应明显），同区可靠性为0.650（较高），但原图中该区域无明显可见编辑痕迹。PIM在该区域未检测到高响应，但在其他位置发现独立候选c4（mean_… | Fake/Uncertain |
| `eb_gen_110_gecko__edited` | B | probe | none/concrete_anomaly_with_region_none | probe→trufor→pim | True(1/0) | 支持整体Fake的证据：PROBE原始分数0.6929（较高），支持整体AI生成嫌疑。 支持局部编辑的证据：TruFor检测到候选区域c1（[271, 563, 656, 1000]）响应0.735（区域响应中等），同区可靠性0.396（偏低），PIM在该区域高响应（0.9098），结合原图内容，提示可能存在局部编辑。 剩余工具无法进一步改变判断：PIM未在c1区域提供佐证，但其高响应区域与c1… | Fake/Uncertain |
| `genimage__Midjourney__303_midjourney_198__q95` | C | probe | none/no_anomaly_region_none | probe | True(0/1) | 整体真伪：PROBE原始分数0.9998位于[0.8,1.0]高分段，显著增强整图AI生成嫌疑，足以支持整体Fake结论；图像视觉自然，但高分段证据不可被视觉自然性抵消。 局部内容编辑：图像无可见异常，且PROBE高分已支持整体Fake，局部编辑可能性虽未被排除，但当前无视觉或局部工具证据支持其存在；局部调查可暂不进行。 剩余工具：trufor和pim虽可测量局部编辑，但当前图像无视觉异常，且P… | Fake/Not tampered |
| `autosplice__51724__edited` | C | probe | none/no_anomaly_region_none | probe→trufor→pim | True(1/0) | 整体真伪目标：PROBE返回的原始分数为0.9842，位于[0.8,1.0]高分段，显著增强整图AI生成嫌疑，足以支持整体Fake结论。该分数为模型自身未校准的AI生成类预测概率，非校准后置信度，但其高分段在项目验证数据上表现稳定（AUROC 0.986），且方向明确（越高越假），可作为整体真伪判断依据。此测量为全局，不涉及局部编辑定位。  局部内容编辑目标：TruFor返回的图级异常分数为0.… | Fake/Not tampered |

## 9. 重点案例与典型原始模型输出

### `autosplice__44747__edited`
- 重点原因：强 TruFor 高可靠能否直接采纳并结束，避免低价值补测
- 真值：总体/局部 = `Fake/Tampered`；§14.148 PIM 必要性=`C`（TruFor 图级 0.9973、c1 [641,370,887,544] 响应 0.903/可靠性 0.814 为强候选高可靠；按策略1 可独立支持 Tampered 且定位充分，可直接采纳无需 PIM。模型理由“TruFor 高响应高可靠性，但原图内容无明显编辑痕迹，需 PIM 复核”属对不可见编辑的重复确认/追求绝对确定，预计新增价值有限。）；首调分诊=`no_specific_local_doubt`（appropriate）。
- **A**：最终 `Fake/Tampered`（总体✓=True，局部✓=True，both✓=True）；调用顺序 `probe→trufor`；首调 `probe`；专家调用/模型轮次 2/4；首次 finish 前 `—`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`closing_consistency×1; coverage_review×1`。
- **B**：最终 `Fake/Tampered`（总体✓=True，局部✓=True，both✓=True）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/6；首次 finish 前 `probe→trufor→pim`；首次正式裁决 `Fake/Tampered`；LAST CHECK：`—`。
- **C**：最终 `Fake/Uncertain`（总体✓=True，局部✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/5；首次 finish 前 `probe→trufor→pim`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`—`。
- **C 首轮 planning 字段**：Suspected Region=`none`（none）；Suspected Anomalies=`none`（none）；一致性=`no_anomaly_region_none`；首调理由/动作=`consistent`。
- **B 首轮 planning 字段**：Suspected Region=`none`；Suspected Anomalies=`无明显异常。图像整体结构合理，边缘过渡自然，未见明显的拼接、重复纹理或不自然的光影。`；一致性=`no_anomaly_region_none`；首调理由/动作=`consistent`。

**C 组首调原始输出（第1位专家调用轮）**
```text
<planning> Visual Observation: 一只红熊猫在岩石和水池构成的动物园围栏环境中。红熊猫毛色红棕，四肢黑色，正站在浅水池边缘。背景为粗糙石墙和木质结构，顶部有悬挂灯具。光照为自然日光，阴影方向一致，水面有轻微波纹和反光。整体画面纹理自然，边缘清晰，无明显AI生成或局部编辑痕迹。 Suspected Anomalies: none Suspected Region: none Tool Target & Hypothesis: <call_probe></call_probe> </planning> <call_probe></call_probe>
```

**C 组首次 finish 原始输出（调查停止理由）**
```text
<reasoning> PROBE 返回原始分数 0.9604，位于 [0.8,1.0] 高分段，显著增强整图 AI 生成嫌疑，可支持整体 Fake。该分数为模型对 AI 生成类的预测概率（未校准），其方向为“越高越假”，且在外部验证数据上 AUROC 0.986，性能可靠。但 PROBE 仅评估整图真伪，不涉及局部编辑，且高分不排斥局部编辑存在。 局部调查方面，TruFor 返回局部篡改检测分数 0.9973（图级异常信号很强），并识别出强候选 c1（响应 0.903，同区可靠性 0.814，bbox [641, 370, 887, 544]）。PIM 返回的 c1（响应 0.918，bbox [641, 375, 883, 547]）与 TruFor 的 c1 重叠（mask IoU 0.897），且 PIM 在该区域的响应峰值 0.996，进一步支持局部异常。两个工具的响应区域均位于红熊猫身体中部偏下，覆盖其前肢与部分躯干，该区域在原图中为红熊猫毛发与岩石/水面交界处，纹理自然，无明显添加、删除或替换痕迹。但 TruFor 和 PIM 的高响应区域与原图内容不冲突，且无可见水印、logo、时间戳、边框、文字或已有物体边界能解释该区域的异常响应。因此，该区域的高响应可视为局部编辑的候选，但需结合原图内容判断是否为编辑。 综合判断，PROBE 支持整体 Fake，TruFor 和 PIM 的局部异常响应（c1）位于红熊猫身体中部偏下，与原图内容不冲突，且无可见自然结构解释，可视为局部编辑的候选。但该区域无明显编辑痕迹，且原图内容自然，因此局部编辑的证据尚不充分，需进一步判断。 </reasoning> <finish_investigation> 整体真伪：PROBE 返回原始分数 0.9604，位于 [0.8,1.0] 高分段，显著增强整图 AI 生成嫌疑，可支持整体 Fake。该分数为模型对 AI 生成类的预测概率（未校准），其方向为“越高越假”，且在外部验证数据上 AUROC 0.986，性能可靠。但 PROBE 仅评估整图真伪，不涉及局部编辑，且高分不排斥局部编辑存在。 局部内容编辑：TruFor 返回局部篡改检测分数 0.9973（图级异常信号很强），并识别出强候选 c1（响应 0.903，同区可靠性 0.814，bbox [641, 370, 887, 544]）。PIM 返回的 c1（响应 0.918，bbox [641, 375, 883, 547]）与 TruFor 的 c1 重叠（mask IoU 0.897），且 PIM 在该区域的响应峰值 0.996，进一步支持局部异常。两个工具的响应区域均位于红熊猫身体中部偏下，覆盖其前肢与部分躯干，该区域在原图中为红熊猫毛发与岩石/水面交界处，纹理自然，无明显添加、删除或替换痕迹。但 TruFor 和 PIM 的高响应区域与原图内容不冲突，且无可见水印、logo、时间戳、边框、文字或已有物体边界能解释该区域的异常响应。因此，该区域的高响应可视为局部编辑的候选，但需结合原图内容判断是否为编辑。 具体疑点：局部编辑的证据尚不充分，需进一步判断。 结束理由：PROBE 支持整体 Fake，TruFor 和 PIM 的局部异常响应（c1）位于红熊猫身体中部偏下，与原图内容不冲突，且无可见自然结构解释，可视为局部编辑的候选。但该区域无明显编辑痕迹，且原图内容自然，因此局部编辑的证据尚不充分，需进一步判断。当前无具体疑点，且已调用所有可用专家，因此可结束调查。 </finish_investigation>
```

**C 组后续调用依据（各 expert_call 的 Tool Target & Hypothesis；原文见 cases.json）**
- turn 2 tool=`trufor` context=investigation outcome=measured：<reasoning> PROBE 返回原始分数 0.9604，位于 [0.8,1.0] 高分段，显著增强整图 AI 生成嫌疑，可支持整体 Fake。该分数为模型对 AI 生成类的预测概率（未校准），其方向为“越高越假”，且在外部验证数据上 AUROC 0.986，性能可靠。但 PROBE 仅评估整图真伪，不涉及局部编辑，且高分不排斥局部编辑存在。当前局部调查尚未测量，需进一步确认是否存在局部内容编辑。 局部调查方面，图像中无明显局部编辑痕迹（如添加、删除、替换或重绘），但为确保严谨，需调用 TruFor 或 PIM 进行局部内容编辑检测。由于 PROBE 已支持整体 Fake，且局部调查尚未测量，为完整覆盖两个独立目标，应优先调用 TruFor 进行局部编辑检测，因其同时提供分数、异常图和置信度图，可更全面评估局部编辑可能性。 当前无具体局部异常可优先调用 PIM，但 TruFor 可提供更完整的局部证据，且其置信度图有助于判断异常区域的可靠性。因此，调用 TruFor 是更优选择，可同时评估局部编辑可能性并提供置信度支持。 </reasoning> <call_trufor></c…
- turn 3 tool=`pim` context=investigation outcome=measured：<call_pim>[641, 370, 887, 544]

**C 组 PIM 调用理由（逐次）**
- turn 3 timing=proactive_before_first_formal context=investigation；Suspected Region=`[641, 370, 887, 544]`；Hypothesis=<call_pim>[641, 370, 887, 544]

**C 组 LAST CHECK 反馈（截断；完整见 cases.json）**
- 无 LAST CHECK 反馈。

**C 组最终正式裁决原文（截断；完整见 cases.json）**
```text
<reasoning> PROBE 返回原始分数 0.9604，位于 [0.8,1.0] 高分段，显著增强整图 AI 生成嫌疑，可支持整体 Fake。该分数为模型对 AI 生成类的预测概率（未校准），其方向为“越高越假”，且在外部验证数据上 AUROC 0.986，性能可靠。但 PROBE 仅评估整图真伪，不涉及局部编辑，且高分不排斥局部编辑存在。 局部调查方面，TruFor 返回局部篡改检测分数 0.9973（图级异常信号很强），并识别出强候选 c1（响应 0.903，同区可靠性 0.814，bbox [641, 370, 887, 544]）。PIM 返回的 c1（响应 0.918，bbox [641, 375, 883, 547]）与 TruFor 的 c1 重叠（mask IoU 0.897），且 PIM 在该区域的响应峰值 0.996，进一步支持局部异常。两个工具的响应区域均位于红熊猫身体中部偏下，覆盖其前肢与部分躯干，该区域在原图中为红熊猫毛发与岩石/水面交界处，纹理自然，无明显添加、删除或替换痕迹。但 TruFor 和 PIM 的高响应区域与原图内容不冲突，且无可见水印、logo、时间戳、边框、文字或已有物体边界能解释该区域的异常响应。因此，该区域的高响应可视为局部编辑的候选，但需结合原图内容判断是否为编辑。 综合判断，PROBE 支持整体 Fake，TruFor 和 PIM 的局部异常响应（c1）位于红熊猫身体中部偏下，与原图内容不冲突，且无可见自然结构解释，可视为局部编辑的候选。但该区域无明显编辑痕迹，且原图内容自然，因此局部编辑的证据尚不充分，需进一步判断。 </reasoning> <verdict> {"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [{"bbox": [641, 370, 887, 544], "reason": "TruFor 和 PIM 在该区域均检测到高响应（TruFor 响应 0.903，同区可靠性 0.814；PIM 响应 0.918），但该区域为红熊猫毛发与岩石/水面交界处，纹理自然，无明显编辑痕迹，且无可见自然结构解释，因此局部编辑证据尚不充分。", "evidence": ["E-aecf59fad5", "E-abb78762e8"]}], "certainty": "Medium", "primary_evidence": ["probe"], "report": "PROBE 返回原始分数 0.9604，位于 [0.8,1.0] 高分段，显著增强整图 AI 生成嫌疑，可支持整体 Fake。局部调查中，TruFor 和 PIM 在红熊猫身体中部偏下区域检测到高响应，但该区域纹理自然，无明显编辑痕迹，且无可见自然结构解释，因此局部编辑证据尚不充分。"} </verdict>
```

**C 组专家证据摘要**
```json
[
 {
  "evidence_id": "E-04cb1393cc",
  "source": "probe_dino_expert",
  "tool": "probe",
  "status": "measured",
  "raw_metric": 0.960379,
  "strength": 0.9604,
  "support": "AI-generated",
  "map_stats": null,
  "top_candidates": []
 },
 {
  "evidence_id": "E-aecf59fad5",
  "source": "trufor_expert",
  "tool": "trufor",
  "status": "measured",
  "raw_metric": 0.997311,
  "strength": 0.9973,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.9960098266601562,
   "anomaly_peak_normalized_1000": [
    714,
    483
   ],
   "high_response_fraction": 0.024424235026041668,
   "confidence_mean": 0.9564793097075986,
   "low_confidence_fraction": 0.0009562174479166666
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     641,
     370,
     887,
     544
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.903044,
    "reliability": 0.81424,
    "area_fraction": 0.024424,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 },
 {
  "evidence_id": "E-abb78762e8",
  "source": "pim_expert",
  "tool": "pim",
  "status": "measured",
  "raw_metric": null,
  "strength": 0.0227,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.9960784316062927,
   "anomaly_peak_normalized_1000": [
    655,
    433
   ],
   "high_response_fraction": 0.022674560546875
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     641,
     370,
     887,
     547
    ],
    "sources": [
     "pim",
     "trufor"
    ],
    "mean_response": 0.918163,
    "reliability": 0.814885,
    "area_fraction": 0.024821,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 }
]
```

### `autosplice__67476__edited`
- 重点原因：响应明显但可靠性不足，是否保留合理 PIM 复核
- 真值：总体/局部 = `Fake/Tampered`；§14.148 PIM 必要性=`A`（TruFor 图级 0.4056；c1 [51,313,566,573] 响应 0.750（刚达强响应线）但同区可靠性 0.414（低），且候选只覆盖人物面部/上半身、定位/范围未决。按策略3“响应较高但同区可靠性不足、定位/性质不明→PIM 可能有效复核”，PIM 请求 c1 可直接复核该低可靠高响应候选并提供独立候选/更广定位。）；首调分诊=`no_specific_local_doubt`（appropriate）。
- **A**：最终 `Fake/Tampered`（总体✓=True，局部✓=True，both✓=True）；调用顺序 `probe→trufor`；首调 `probe`；专家调用/模型轮次 2/5；首次 finish 前 `—`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`closing_consistency×1; coverage_review×1; local_closing×1`。
- **B**：最终 `Fake/Uncertain`（总体✓=True，局部✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/5；首次 finish 前 `probe→trufor→pim`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`—`。
- **C**：最终 `Fake/Uncertain`（总体✓=True，局部✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/8；首次 finish 前 `probe`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`R1@t3 返回调查(coverage_review)`。
- **C 首轮 planning 字段**：Suspected Region=`none`（none）；Suspected Anomalies=`none`（none）；一致性=`no_anomaly_region_none`；首调理由/动作=`consistent`。
- **B 首轮 planning 字段**：Suspected Region=`none`；Suspected Anomalies=`无明显可见的异常，如压缩块、传感器噪声或边缘不连续。人物面部和衣物纹理自然，无明显重绘或添加痕迹。`；一致性=`no_anomaly_region_none`；首调理由/动作=`consistent`。

**C 组首调原始输出（第1位专家调用轮）**
```text
<planning> Visual Observation: A woman with dark hair and glasses is seated at a podium, speaking into a microphone. She is wearing a dark garment with a patterned collar. The lighting is dramatic, with strong contrast between the subject and the dark background. Her right hand is raised with an index finger extended, suggesting she is making a point. The image has a shallow depth of field, with the subject in focus and the background blurred. Suspected Anomalies: none Suspected Region: none Tool Target & Hypothesis: <call_probe></call_probe> </planning> <call_probe></call_probe>
```

**C 组首次 finish 原始输出（调查停止理由）**
```text
<reasoning> PROBE 返回的原始分数为 0.9485，位于 [0.8, 1.0] 高分段，显著增强整图 AI 生成嫌疑，足以支持整体为 Fake 的判断。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其原始值和分段读法明确指向 AI 生成。此测量覆盖全局，未定位任何局部编辑。 本地内容编辑调查尚未进行，无任何局部编辑工具（TruFor 或 PIM）返回有效测量。虽然 PROBE 支持整体 Fake，但根据规则，即使整体 Fake 已确认，仍需调查局部编辑。当前无任何局部工具测量，且无视觉上可辨的局部异常（如添加、删除、替换或重绘），因此局部调查尚未启动。 当前无任何具体未解决的疑点影响整体或局部判断：PROBE 的高分已足够支持整体 Fake，且无局部编辑的视觉或工具证据。因此，调查可结束。 </reasoning> <finish_investigation> 整体真伪：PROBE 返回原始分数 0.9485（高分段），显著增强整图 AI 生成嫌疑，足以支持整体为 Fake。 局部内容编辑：无任何局部编辑工具（TruFor 或 PIM）返回有效测量，且无视觉上可辨的局部异常，因此局部编辑状态为未测量。 无任何具体未解决的疑点影响判断：PROBE 的高分已足够支持整体 Fake，且无局部编辑的视觉或工具证据，因此调查可结束。 </finish_investigation>
```

**C 组后续调用依据（各 expert_call 的 Tool Target & Hypothesis；原文见 cases.json）**
- turn 4 tool=`trufor` context=review_investigation outcome=measured：<call_trufor></call_trufor>
- turn 5 tool=`pim` context=investigation outcome=measured：<call_pim></call_pim>

**C 组 PIM 调用理由（逐次）**
- turn 5 timing=passive_after_last_check_return context=investigation；Suspected Region=`none`；Hypothesis=<call_pim></call_pim>

**C 组 LAST CHECK 反馈（截断；完整见 cases.json）**
- round 0 turn 3 mode=normal types=['coverage_review'] allowed_tools=['trufor', 'pim']：[System: LAST CHECK（返回调查阶段）：以下复核问题尚未解决。当前只允许一个动作：调用一个当前仍被允许且可用的专家（只输出一个 <call_x>，bbox 可选），或输出 <finish_investigation> 简要说明两个调查目标（总体真实性与局部编辑）的现有有效证据、是否仍有具体疑点及结束理由。本轮不要输出 <verdict>。补测后请重新评估两个目标，由你自主决定继续调用或再次输出 <finish_investigation>。 证据覆盖复核： - 局部编辑问题尚无有效测量；请判断是否需要当前允许的一位局部专家补测（不要求全部），或在有具体原因时说明为何无需补测；若结束调查，请在 <finish_investigation> 简要说明局部目标仍未测的原因及证据限制。 ]

**C 组最终正式裁决原文（截断；完整见 cases.json）**
```text
<reasoning> PROBE 返回原始分数 0.9485，位于 [0.8, 1.0] 高分段，显著增强整图 AI 生成嫌疑，足以支持整体为 Fake。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其原始值和分段读法明确指向 AI 生成。此测量覆盖全局，未定位任何局部编辑。 局部内容编辑调查已由 TruFor 和 PIM 完成。TruFor 返回图级异常分数 0.4056（接近阈值），主要候选 c1 在 [51, 313, 566, 573] 区域响应 0.750（区域响应明显），同区可靠性 0.414（中等）。PIM 返回主要候选 c2 在 [43, 127, 930, 889] 区域响应 0.850（区域响应明显），与 TruFor 的 c1 有重叠（IoU 0.228），但 PIM 无独立可靠性图，其高响应不等同于高可靠性。PIM 的 c2 与 TruFor 的 c1 重叠区域 [51, 322, 566, 573] 的 TruFor 可靠性仍为中等（0.414），未达到强同区可靠性（≥0.60）。 现有证据中，TruFor 的 c1 响应虽强但同区可靠性不足，PIM 的 c2 响应强但无独立可靠性图，两者均未达到强候选标准（TruFor 需同区可靠性≥0.60，PIM 需响应≥0.90）。虽然两者响应区域有重叠，但 PIM 的响应区域更大（35.6% vs 8.3%），且 PIM 无可靠性图，无法确认其响应是否可靠。原图中该区域为人物面部和上半身，无可见水印、logo、时间戳、边框或文字能解释热区位置和形状，因此无法排除该区域为局部编辑。 当前无任何具体未解决的疑点影响整体或局部判断：PROBE 的高分已足够支持整体 Fake，且局部编辑的证据虽未达到强候选标准，但 TruFor 和 PIM 的响应区域有重叠，且原图中无自然结构能解释热区，因此局部编辑仍存疑，但不足以支持局部 Tampered。 </reasoning> <verdict> {"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [{"bbox": [51, 313, 566, 573], "reason": "TruFor 响应 0.750（区域响应明显），同区可靠性 0.414（中等）；PIM 响应 0.850（区域响应明显），与 TruFor 有重叠，但 PIM 无独立可靠性图，原图中无自然结构能解释热区位置和形状，因此局部编辑仍存疑。", "evidence": ["E-6fd078339b", "E-15629053ea"]}], "certainty": "High", "primary_evidence": ["probe"], "report": "图像整体为 AI 生成，PROBE 原始分数 0.9485（高分段）支持此结论。局部编辑未达到强候选标准，但 TruFor 和 PIM 的响应区域有重叠，且原图中无自然结构能解释热区，因此局部编辑状态为 Uncertain。"} </verdict>
```

**C 组专家证据摘要**
```json
[
 {
  "evidence_id": "E-5bcbc4c5f1",
  "source": "probe_dino_expert",
  "tool": "probe",
  "status": "measured",
  "raw_metric": 0.948519,
  "strength": 0.9485,
  "support": "AI-generated",
  "map_stats": null,
  "top_candidates": []
 },
 {
  "evidence_id": "E-6fd078339b",
  "source": "trufor_expert",
  "tool": "trufor",
  "status": "measured",
  "raw_metric": 0.405591,
  "strength": 0.4056,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.9457563161849976,
   "anomaly_peak_normalized_1000": [
    322,
    500
   ],
   "high_response_fraction": 0.08333736455108359,
   "confidence_mean": 0.9029058162225684,
   "low_confidence_fraction": 0.07246517027863777
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     51,
     313,
     566,
     573
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.750421,
    "reliability": 0.414454,
    "area_fraction": 0.083337,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 },
 {
  "evidence_id": "E-15629053ea",
  "source": "pim_expert",
  "tool": "pim",
  "status": "measured",
  "raw_metric": null,
  "strength": 0.3603,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.9960784316062927,
   "anomaly_peak_normalized_1000": [
    188,
    463
   ],
   "high_response_fraction": 0.36026993034055727
  },
  "top_candidates": [
   {
    "candidate_id": "c2",
    "bbox": [
     43,
     127,
     930,
     889
    ],
    "sources": [
     "pim",
     "trufor"
    ],
    "mean_response": 0.850267,
    "reliability": 0.790544,
    "area_fraction": 0.357609,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c3",
    "bbox": [
     906,
     121,
     953,
     260
    ],
    "sources": [
     "pim"
    ],
    "mean_response": 0.637453,
    "reliability": null,
    "area_fraction": 0.004305,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 }
]
```

### `mnw__Real__DIV2K_valid_HR__0858__q95`
- 重点原因：低图级异常、无明确局部疑点，能否避免低价值补测
- 真值：总体/局部 = `Real/Not tampered`；§14.148 PIM 必要性=`C`（TruFor 图级 0.0950 很低；c1–c3 响应仅 0.652–0.675、可靠性 0.488–0.519（均未达 .75/.60 强档），无强候选；原图无具体未决疑点。模型理由“其可靠性不足…需调用 PIM 二次检测，以验证 TruFor 的异常响应是否真实或可解释”属追求更确定/工具复核，按策略2/5已有证据已可结束。）；首调分诊=`no_specific_local_doubt`（appropriate）。
- **A**：最终 `Real/Not tampered`（总体✓=True，局部✓=True，both✓=True）；调用顺序 `probe→trufor`；首调 `probe`；专家调用/模型轮次 2/5；首次 finish 前 `—`；首次正式裁决 `Uncertain/Uncertain`；LAST CHECK：`closing_gap×1; coverage_review×1; candidate_exclusion×1`。
- **B**：最终 `Real/Not tampered`（总体✓=True，局部✓=True，both✓=True）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/6；首次 finish 前 `probe→trufor→pim`；首次正式裁决 `Real/Not tampered`；LAST CHECK：`R1@t5 纯重写(candidate_exclusion)`。
- **C**：最终 `Real/Not tampered`（总体✓=True，局部✓=True，both✓=True）；调用顺序 `probe→trufor`；首调 `probe`；专家调用/模型轮次 2/10；首次 finish 前 `probe`；首次正式裁决 `Real/Not tampered`；LAST CHECK：`R1@t3 返回调查(coverage_review)；R2@t6 返回调查(candidate_exclusion)；R3@t8 返回调查(candidate_exclusion)`。
- **C 首轮 planning 字段**：Suspected Region=`none`（none）；Suspected Anomalies=`none`（none）；一致性=`no_anomaly_region_none`；首调理由/动作=`consistent`。
- **B 首轮 planning 字段**：Suspected Region=`none`；Suspected Anomalies=`无明显可见的图像伪影、压缩块、边缘错位或纹理重复等异常。菌体表面细节与背景环境纹理匹配自然，未见明显合成痕迹或局部重绘迹象。`；一致性=`no_anomaly_region_none`；首调理由/动作=`consistent`。

**C 组首调原始输出（第1位专家调用轮）**
```text
<planning> Visual Observation: 图像展示了一个大型橙色菌类（类似灵芝）生长在森林地面，周围散落枯枝落叶，右侧有覆盖绿色苔藓的树干。菌体表面纹理丰富，边缘有自然褶皱，内部呈浅色且有斑点与孔洞。光照从上方偏左投射，阴影与高光过渡自然，背景与菌体接触处有自然遮挡关系。整体画面细节丰富，色彩饱和度较高，但未见明显AI生成的纹理重复、边缘断裂或不自然的光影。 Suspected Anomalies: none Suspected Region: none Tool Target & Hypothesis: 鉴于无明显局部异常，优先调用 PROBE 判断整体是否为AI生成。 </planning> <call_probe></call_probe>
```

**C 组首次 finish 原始输出（调查停止理由）**
```text
<reasoning> PROBE 已返回有效测量，其原始分数为 0.000321，落在 [0.0, 0.2) 低分段，方向为 Real（低分段大幅减弱整图 AI 生成嫌疑），未达到 0.5 阈值，不支持整体 Fake。该分数为模型原始输出，未经本地校准，不能视为校准概率。其作用仅限于整体真伪方向性判断，不决定局部编辑，且低分段不等于整体 Real，不能排除局部编辑。 局部编辑调查尚未测量，当前无任何局部异常可见，也无具体可疑区域。根据规则，即使整体真伪已初步判断，仍需完成局部编辑调查，但当前无明确局部编辑嫌疑，且 PROBE 低分段不支持整体 Fake，因此无需调用 TruFor 或 PIM 进行局部检查。局部调查可结束，因无任何可见局部异常，且无任何工具返回局部编辑证据。 整体真伪：PROBE 低分段支持整体 Real，但不排除局部编辑，且无局部证据支持或否定局部编辑。局部编辑：无任何测量或可见异常，无任何工具返回局部编辑证据。 调查可结束，因： 1. 整体真伪：PROBE 低分段支持整体 Real，但不排除局部编辑，且无局部证据支持或否定局部编辑。 2. 局部编辑：无任何测量或可见异常，无任何工具返回局部编辑证据。 3. 无任何具体未解决疑点影响判断或定位，且无任何工具可提供新证据。 </reasoning> <finish_investigation> 整体真伪：PROBE 返回原始分数 0.000321，落在 [0.0, 0.2) 低分段，方向为 Real，大幅减弱整图 AI 生成嫌疑，但不支持整体 Fake，且不排除局部编辑。局部编辑：无任何测量或可见异常，无任何工具返回局部编辑证据。无任何具体未解决疑点影响判断或定位，且无任何工具可提供新证据。调查可结束。 </finish_investigation>
```

**C 组后续调用依据（各 expert_call 的 Tool Target & Hypothesis；原文见 cases.json）**
- turn 4 tool=`trufor` context=review_investigation outcome=measured：根据复核要求，局部编辑调查尚未测量，且无任何可见局部异常，但规则要求必须完成局部编辑调查。由于无具体局部异常，且原图自然，调用 TruFor 进行一般性局部检查，以确认是否存在不可见的局部编辑。

**C 组 PIM 调用理由（逐次）**
- 未调用 PIM。

**C 组 LAST CHECK 反馈（截断；完整见 cases.json）**
- round 0 turn 3 mode=normal types=['coverage_review'] allowed_tools=['trufor', 'pim']：[System: LAST CHECK（返回调查阶段）：以下复核问题尚未解决。当前只允许一个动作：调用一个当前仍被允许且可用的专家（只输出一个 <call_x>，bbox 可选），或输出 <finish_investigation> 简要说明两个调查目标（总体真实性与局部编辑）的现有有效证据、是否仍有具体疑点及结束理由。本轮不要输出 <verdict>。补测后请重新评估两个目标，由你自主决定继续调用或再次输出 <finish_investigation>。 证据覆盖复核： - local_manipulation=Not tampered，但本会话尚无局部编辑能力的有效测量。局部编辑是独立调查目标；即使总体 Fake 已成立，也不能仅凭总体结论、原图自然或肉眼无异常跳过局部调查（局部编辑可能肉眼不可见）。可补测当前允许的一位局部专家（一位有效局部测量即可，不要求全部），也可在确有具体原因无需补测时结束调查；若结束调查，请在 <finish_investigation> 简要说明局部目标为何仍未测、现有证据如何受限及具体结束理由。 ]
- round 1 turn 6 mode=normal types=['candidate_exclusion'] allowed_tools=['pim']：[System: LAST CHECK（返回调查阶段）：以下复核问题尚未解决。当前只允许一个动作：调用一个当前仍被允许且可用的专家（只输出一个 <call_x>，bbox 可选），或输出 <finish_investigation> 简要说明两个调查目标（总体真实性与局部编辑）的现有有效证据、是否仍有具体疑点及结束理由。本轮不要输出 <verdict>。补测后请重新评估两个目标，由你自主决定继续调用或再次输出 <finish_investigation>。 Not tampered 候选复核：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [374, 140, 763, 482]，来源 trufor，可靠性 0.487873）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以…
- round 2 turn 8 mode=normal types=['candidate_exclusion'] allowed_tools=['pim']：[System: LAST CHECK（返回调查阶段）：以下复核问题尚未解决。当前只允许一个动作：调用一个当前仍被允许且可用的专家（只输出一个 <call_x>，bbox 可选），或输出 <finish_investigation> 简要说明两个调查目标（总体真实性与局部编辑）的现有有效证据、是否仍有具体疑点及结束理由。本轮不要输出 <verdict>。补测后请重新评估两个目标，由你自主决定继续调用或再次输出 <finish_investigation>。 Not tampered 候选复核：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [370, 481, 747, 832]，来源 trufor，可靠性 0.519443）；c3（bbox [659, 645, 751, 703]，来源 trufor，可靠性 0.516618）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、…

**C 组最终正式裁决原文（截断；完整见 cases.json）**
```text
<reasoning> PROBE 已返回有效测量，其原始分数为 0.000321，落在 [0.0, 0.2) 低分段，方向为 Real（低分段大幅减弱整图 AI 生成嫌疑），未达到 0.5 阈值，不支持整体 Fake。该分数为模型原始输出，未经本地校准，不能视为校准概率。其作用仅限于整体真伪方向性判断，不决定局部编辑，且低分段不等于整体 Real，不能排除局部编辑。 局部编辑调查已测量，TruFor 返回局部异常分数 0.0950（图级异常信号很弱），所有候选响应均在中等水平（响应 0.65–0.67，可靠性 0.48–0.52），未达到强候选标准（TruFor 强候选需响应≥0.75 且可靠性≥0.60）。候选区域 c1 [370, 481, 747, 832] 位于菌体中部，原图内容为自然菌体纹理与孔洞，无可见编辑痕迹或水印，且无具体结构可解释其异常；候选区域 c3 [659, 645, 751, 703] 位于菌体右下角，原图内容为自然菌体纹理与孔洞，无可见编辑痕迹或水印，且无具体结构可解释其异常。无任何具体未解决疑点影响判断或定位，且无任何工具可提供新证据。 整体真伪：PROBE 低分段支持整体 Real，但不排除局部编辑，且无局部证据支持或否定局部编辑。局部编辑：TruFor 未发现强候选，且所有候选响应均在中等水平，未达到强候选标准，且原图内容无可见编辑痕迹或水印，无具体结构可解释其异常。 调查可结束，因： 1. 整体真伪：PROBE 低分段支持整体 Real，但不排除局部编辑，且无局部证据支持或否定局部编辑。 2. 局部编辑：TruFor 未发现强候选，且所有候选响应均在中等水平，未达到强候选标准，且原图内容无可见编辑痕迹或水印，无具体结构可解释其异常。 3. 无任何具体未解决疑点影响判断或定位，且无任何工具可提供新证据。 </reasoning> <verdict> {"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor"], "report": "PROBE 低分段支持整体真实，TruFor 未发现强候选，且所有候选响应均在中等水平，未达到强候选标准，原图内容无可见编辑痕迹或水印，无具体结构可解释其异常，整体判定为真实且未被局部编辑。"} </verdict>
```

**C 组专家证据摘要**
```json
[
 {
  "evidence_id": "E-5a2bd711af",
  "source": "probe_dino_expert",
  "tool": "probe",
  "status": "measured",
  "raw_metric": 0.000321,
  "strength": 0.0003,
  "support": "Real",
  "map_stats": null,
  "top_candidates": []
 },
 {
  "evidence_id": "E-1ee496a432",
  "source": "trufor_expert",
  "tool": "trufor",
  "status": "measured",
  "raw_metric": 0.094972,
  "strength": 0.095,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.981327474117279,
   "anomaly_peak_normalized_1000": [
    545,
    811
   ],
   "high_response_fraction": 0.1056003817456186,
   "confidence_mean": 0.9159625219995771,
   "low_confidence_fraction": 0.05520959858869802
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     370,
     481,
     747,
     832
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.67487,
    "reliability": 0.519443,
    "area_fraction": 0.050315,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c2",
    "bbox": [
     374,
     140,
     763,
     482
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.652349,
    "reliability": 0.487873,
    "area_fraction": 0.039208,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 }
]
```

### `columbia__canonxt_kodakdcs330_sub_19__edited`
- 重点原因：保留局部专家首调与合理单专家结案
- 真值：总体/局部 = `Fake/Tampered`；§14.148 PIM 必要性=`D`（TruFor 图级 0.99999、c1 [454,708,766,1000] 响应 0.988/可靠性 0.981 为强候选高可靠，定位充分（策略1可直接支持 Tampered，本无需 PIM）。模型 PIM 理由为“需调用 PIM 以确认局部编辑是否为 AI 生成或后期添加”，试图解决 PROBE 低（0.0123）与局部 Tampered 的矛盾；PIM 只有局部异常热图，无图级分数/来源判别能力，不能回答是否为 AI 生成或后期添加，调用理由与工具能力不匹配。）；首调分诊=`clear_local_suspicion`（appropriate_with_minor_gap）。
- **A**：最终 `Fake/Tampered`（总体✓=True，局部✓=True，both✓=True）；调用顺序 `trufor`；首调 `trufor`；专家调用/模型轮次 1/2；首次 finish 前 `—`；首次正式裁决 `Fake/Tampered`；LAST CHECK：`—`。
- **B**：最终 `Uncertain/Tampered`（总体✓=False，局部✓=True，both✓=False）；调用顺序 `trufor→probe→pim`；首调 `trufor`；专家调用/模型轮次 3/9；首次 finish 前 `trufor`；首次正式裁决 `Uncertain/Tampered`；LAST CHECK：`R1@t3 返回调查(closing_gap+coverage_review)；R2@t7 纯重写(coverage_review)`。
- **C**：最终 `Fake/Tampered`（总体✓=True，局部✓=True，both✓=True）；调用顺序 `trufor`；首调 `trufor`；专家调用/模型轮次 1/3；首次 finish 前 `trufor`；首次正式裁决 `Fake/Tampered`；LAST CHECK：`—`。
- **C 首轮 planning 字段**：Suspected Region=`[710, 460, 999, 765]`（bbox）；Suspected Anomalies=`右下角区域存在疑似添加的叶片，边缘模糊、与背景融合不自然，光照与主植物不一致，与背景存在轻微错位。`（concrete）；一致性=`concrete_anomaly_with_region`；首调理由/动作=`consistent`。
- **B 首轮 planning 字段**：Suspected Region=`none`；Suspected Anomalies=`右下角存在一个疑似后期添加的叶片，其边缘模糊、与背景融合不自然，纹理与主植物不一致，疑似局部编辑。`；一致性=`concrete_anomaly_with_region_none`；首调理由/动作=`consistent`。

**C 组首调原始输出（第1位专家调用轮）**
```text
<planning> Visual Observation: 图像展示一盆置于窗台的绿植，植物叶片宽大，盆器为编织篮，下方有黑色托盘。右下角区域存在明显异常：一个与主植物风格不一致的深绿色叶片局部叠加，边缘模糊，与背景窗台纹理不自然融合，疑似后期添加。该区域与主植物的光照、阴影关系不一致，且与背景存在轻微错位。 Suspected Anomalies: 右下角区域存在疑似添加的叶片，边缘模糊、与背景融合不自然，光照与主植物不一致，与背景存在轻微错位。 Suspected Region: [710, 460, 999, 765] Tool Target & Hypothesis: 调用 TruFor 以检测该区域是否存在局部内容编辑，并获取异常图与可靠性图，辅助判断是否为添加、替换或重绘。 </planning> <call_trufor>[710, 460, 999, 765]</call_trufor>
```

**C 组首次 finish 原始输出（调查停止理由）**
```text
<reasoning> TruFor 返回的局部篡改检测分数为 0.999989（图级异常信号很强），其主要候选 c1 在区域 [454, 708, 766, 1000]（占全图 6.95%）呈现极强响应（0.988）与高可靠性（0.981），该区域与原图中疑似添加的深绿色叶片位置完全重合。原图显示该区域叶片边缘模糊、与背景窗台纹理不自然融合、光照与主植物不一致，与 TruFor 的高响应和高可靠性形成直接对应。该候选满足 TruFor 强候选标准（区域响应≥0.75 且同区可靠性≥0.60），且无具体同区反证，可独立支持局部 Tampered。PIM 尚未调用，但 TruFor 已提供充分局部证据，无需补充。整体证据已覆盖两个目标：局部编辑有明确候选与原图支持，整体真伪未测但局部编辑已足够支持总体 Fake。无具体未解决疑点，可结束调查。 </reasoning> <finish_investigation> 整体真伪：无有效测量，但局部编辑已足够支持总体 Fake。 局部内容编辑：TruFor 检测到强候选 c1（[454, 708, 766, 1000]），响应 0.988，可靠性 0.981，与原图中疑似添加的深绿色叶片位置完全重合，原图显示该区域边缘模糊、与背景融合不自然、光照不一致，支持局部 Tampered。 具体未解决疑点：无。 结束理由：局部编辑已由 TruFor 提供强候选与原图支持，足以支持总体 Fake；整体真伪未测但无需依赖其判断；无具体未解决疑点，可结束。 </finish_investigation>
```

**C 组后续调用依据（各 expert_call 的 Tool Target & Hypothesis；原文见 cases.json）**

**C 组 PIM 调用理由（逐次）**
- 未调用 PIM。

**C 组 LAST CHECK 反馈（截断；完整见 cases.json）**
- 无 LAST CHECK 反馈。

**C 组最终正式裁决原文（截断；完整见 cases.json）**
```text
<reasoning> 全局证据：未调用 probe，无有效测量，无法判断整体真假。 局部证据：TruFor 已测，返回强候选 c1（[454, 708, 766, 1000]），响应 0.988，可靠性 0.981，与原图中疑似添加的深绿色叶片位置完全重合。原图显示该区域边缘模糊、与背景融合不自然、光照不一致，支持局部 Tampered。该候选满足 TruFor 强候选标准（区域响应≥0.75 且同区可靠性≥0.60），且无具体同区反证，可独立支持局部 Tampered。 整体与局部关系：局部 Tampered 时，整体必须为 Fake。尽管全局未测，但局部编辑已足够支持总体 Fake。 不确定性：全局未测，但局部编辑已足够支持总体 Fake，无需依赖全局测量。 </reasoning> <verdict> {"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [454, 708, 766, 1000], "reason": "TruFor 强候选 c1（响应 0.988，可靠性 0.981）与原图中疑似添加的深绿色叶片位置完全重合，原图显示该区域边缘模糊、与背景融合不自然、光照不一致，支持局部 Tampered", "evidence": ["E-25eead93e2"]}], "certainty": "High", "primary_evidence": ["TruFor 强候选 c1"], "report": "图像局部存在明显编辑痕迹，TruFor 检测到强候选 c1 与原图中疑似添加的深绿色叶片位置完全重合，原图显示该区域边缘模糊、与背景融合不自然、光照不一致，支持局部 Tampered。整体未测，但局部编辑已足够支持总体 Fake。"} </verdict>
```

**C 组专家证据摘要**
```json
[
 {
  "evidence_id": "E-25eead93e2",
  "source": "trufor_expert",
  "tool": "trufor",
  "status": "measured",
  "raw_metric": 0.999989,
  "strength": 1.0,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.9999802112579346,
   "anomaly_peak_normalized_1000": [
    665,
    722
   ],
   "high_response_fraction": 0.0694919162326389,
   "confidence_mean": 0.9909504614069091,
   "low_confidence_fraction": 0.0
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     454,
     708,
     766,
     1000
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.987994,
    "reliability": 0.980737,
    "area_fraction": 0.069492,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 }
]
```

### `autosplice__51724__authentic`
- 重点原因：明确局部疑点是否优先局部专家、Suspected Region 是否一致
- 真值：总体/局部 = `Real/Not tampered`；§14.148 PIM 必要性=`A`（原图镜片反射异常是具体局部疑点；TruFor 图级 0.238 低，c1 [141,327,547,620] 响应 0.715（接近但未达 .75 强档）、可靠性 0.475（<.60），不足以独立支持；PIM 可对同一 c1 区域复核，直接回应该未决局部疑点，调用 PIM(bbox=c1) 有明确复核必要。）；首调分诊=`clear_local_suspicion`（suboptimal）。
- **A**：最终 `Uncertain/Uncertain`（总体✓=False，局部✓=False，both✓=False）；调用顺序 `trufor→pim`；首调 `trufor`；专家调用/模型轮次 2/5；首次 finish 前 `—`；首次正式裁决 `Uncertain/Uncertain`；LAST CHECK：`closing_gap×1`。
- **B**：最终 `Uncertain/Uncertain`（总体✓=False，局部✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/6；首次 finish 前 `probe→trufor→pim`；首次正式裁决 `Uncertain/Uncertain`；LAST CHECK：`—`。
- **C**：最终 `Uncertain/Uncertain`（总体✓=False，局部✓=False，both✓=False）；调用顺序 `pim→trufor`；首调 `pim`；专家调用/模型轮次 2/6；首次 finish 前 `pim→trufor`；首次正式裁决 `Uncertain/Tampered`；LAST CHECK：`R1@t4 纯重写(local_closing+coverage_review)`。
- **C 首轮 planning 字段**：Suspected Region=`[150, 100, 500, 400] （镜片反射区域，覆盖人物眼睛和部分鼻梁，包含反射图像）`（bbox）；Suspected Anomalies=`镜片反射内容与镜片形状、人物面部遮挡关系不自然；反射图像边缘与镜片边界融合异常；反射内容在镜片内呈现“被裁切”或“被镜片边界截断”的视觉效果；镜片反射区域的纹理和色彩饱和度异常高；人物面部在镜片边缘处出现轻微“拉伸”或“变形”感。`（concrete）；一致性=`concrete_anomaly_with_region`；首调理由/动作=`consistent`。
- **B 首轮 planning 字段**：Suspected Region=`none`；Suspected Anomalies=`镜片反射内容与真实环境存在不一致，反射图像的边缘与镜片形状匹配，但反射内容本身并非真实场景，而是被“投射”或“叠加”在镜片上。镜片右侧部分反射图像与镜片形状不完全匹配，存在轻微畸变。整体图像在镜片反射区域存在明显的“镜像”效果，但反射内容本身并非真实场景，而是被“投射”或“叠加”在镜片上。`；一致性=`concrete_anomaly_with_region_none`；首调理由/动作=`consistent`。

**C 组首调原始输出（第1位专家调用轮）**
```text
<planning> Visual Observation: 一张特写人像，焦点在人物面部，背景模糊。人物佩戴一副太阳镜，镜片反射出一个清晰的、色彩鲜艳的卡通图像（类似游戏或动画中的角色，背景为绿色草地和蓝天）。镜片反射内容与人物面部轮廓有明显重叠，但反射图像的边缘与镜片形状、人物面部的遮挡关系在视觉上存在不自然的融合。镜片反射区域的纹理和色彩饱和度明显高于周围环境，且反射内容在镜片内呈现“被裁切”或“被镜片边界截断”的视觉效果，与真实镜片反射的物理规律（如镜片曲率、反射角度、遮挡关系）不完全一致。人物面部的皮肤纹理在镜片边缘处出现轻微的“拉伸”或“变形”感，可能与镜片反射区域的光学畸变不匹配。 Suspected Anomalies: 镜片反射内容与镜片形状、人物面部遮挡关系不自然；反射图像边缘与镜片边界融合异常；反射内容在镜片内呈现“被裁切”或“被镜片边界截断”的视觉效果；镜片反射区域的纹理和色彩饱和度异常高；人物面部在镜片边缘处出现轻微“拉伸”或“变形”感。 Suspected Region: [150, 100, 500, 400] （镜片反射区域，覆盖人物眼睛和部分鼻梁，包含反射图像） Tool Target & Hypothesis: <call_pim>[150, 100, 500, 400] → 针对镜片反射区域，该区域疑似生成式编辑或后期添加，需通过 PIM 的异常图定位具体编辑位置和强度，判断是否存在局部内容替换或重绘。 </planning> <call_pim>[150, 100, 500, 400]</call_pim>
```

**C 组首次 finish 原始输出（调查停止理由）**
```text
<planning> Visual Observation: TruFor 的局部编辑分数为 0.2381（低于阈值 0.5），但其主要候选 c1（[141, 327, 547, 620]）在镜片反射区域显示中等响应（0.715）和中等可靠性（0.475）。该候选区域与原图中镜片反射内容的视觉异常（如边缘“被裁切”、与镜片形状不自然融合）高度重合。尽管 PIM 未在该区域检测到高响应，但 TruFor 的响应与原图异常特征一致，且响应区域覆盖了反射图像的主要内容。该响应未达到强候选标准（区域响应需 ≥0.75 且同区可靠性 ≥0.60），但结合原图内容和响应位置，仍可视为局部编辑的有力候选。 Suspected Anomalies: 镜片反射内容与镜片形状、人物面部遮挡关系不自然；反射图像边缘呈现“被裁切”或“被镜片边界截断”的视觉效果；TruFor 在该区域检测到中等响应，与原图异常特征一致。 Suspected Region: [141, 327, 547, 620] （TruFor 主要候选区域，覆盖镜片反射内容） Tool Target & Hypothesis: <finish_investigation> → 两个目标均已获得有效测量：整体真伪尚未测量，局部编辑已通过 TruFor 检测到中等响应候选，且该候选与原图异常特征一致。当前无具体未解决疑点，可结束调查。 </planning> <finish_investigation> Overall Truth: 无有效测量，无法判断整体真伪。 Local Content Editing: TruFor 在 [141, 327, 547, 620] 区域检测到中等响应（0.715）和中等可靠性（0.475），与原图中镜片反射内容的视觉异常（如边缘“被裁切”、与镜片形状不自然融合）高度重合，支持局部编辑。无具体未解决疑点，可结束调查。 </finish_investigation>
```

**C 组后续调用依据（各 expert_call 的 Tool Target & Hypothesis；原文见 cases.json）**
- turn 2 tool=`trufor` context=investigation outcome=measured：<call_trufor>[150, 100, 500, 400] → 针对镜片反射区域，调用 TruFor 获取局部编辑分数、异常图和可靠性图，以判断是否存在局部内容替换或重绘，并评估 PIM 未检测到高响应的原因。

**C 组 PIM 调用理由（逐次）**
- turn 1 timing=proactive_before_first_formal context=investigation；Suspected Region=`[150, 100, 500, 400] （镜片反射区域，覆盖人物眼睛和部分鼻梁，包含反射图像）`；Hypothesis=<call_pim>[150, 100, 500, 400] → 针对镜片反射区域，该区域疑似生成式编辑或后期添加，需通过 PIM 的异常图定位具体编辑位置和强度，判断是否存在局部内容替换或重绘。

**C 组 LAST CHECK 反馈（截断；完整见 cases.json）**
- round 0 turn 4 mode=final types=['local_closing', 'coverage_review'] allowed_tools=[]：[System: LAST CHECK（正式裁决纯重写）：当前留在正式裁决阶段，只要求依据已有证据重新提交一个合法 <verdict>。请修正以下复核问题；不得编造未执行的测量。 局部结案复核：局部 Tampered 所引用候选的预计算 strong_candidate 均为 false。强候选只是证据强度标记，不直接决定标签：TruFor 强档要求自有区域响应≥0.75 且同区可靠性≥0.60；PIM 强响应要求自有区域响应≥0.90（PIM 无可靠性图，高响应不等同于高可靠性）。若保留 Tampered，请逐项引用候选的响应、可靠性、strong_candidate 与 strength_basis，并说明除该非强候选外还有哪些有效证据（原图具体结构、同区或其他专家响应等）足以支持局部编辑；若没有足够证据，请改为 Uncertain 或 Not tampered。没有找到自然结构解释本身不能把弱证据升级为强证据。 当前为正式裁决纯重写轮，不能补测。请仅依据已有证据重新提交合法 <verdict>，按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id，并说明候选的 strong_candidate/strength_basis 与除该候选外仍有哪些有效证据足以支持 Tampered；不采纳则说明原图中哪个具体结构能解释该候选，或将局部改为 Uncertain（证据不足/疑点未解）或 Not tampered（已排除）。不得把已测工具写成未调用，也不得编造未执行的测量。最终结论仍由你决定。 证据覆盖复核： - 局…

**C 组最终正式裁决原文（截断；完整见 cases.json）**
```text
<reasoning> 局部编辑判断：TruFor 在 [141, 327, 547, 620] 区域检测到中等响应（0.715）和中等可靠性（0.475），该候选未达到强候选标准（区域响应需 ≥0.75 且同区可靠性 ≥0.60），但其响应与原图中镜片反射内容的视觉异常（如边缘“被裁切”、与镜片形状不自然融合）高度重合。该候选是唯一有效局部证据，无其他专家支持或原图结构可解释该响应。因此，局部编辑判断应为 Uncertain，而非 Tampered。 整体真伪判断：无有效测量，无法判断整体真伪，故整体结论为 Uncertain。 </reasoning> <verdict> {"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": null, "primary_evidence": ["TruFor 局部编辑检测"], "report": "图像局部存在编辑嫌疑，TruFor 在镜片反射区域检测到中等响应，与原图异常特征一致；但该候选未达到强候选标准，且无其他有效证据支持局部编辑，故局部结论为 Uncertain；整体真伪未测量，无法判断整体真伪，故整体结论为 Uncertain。"} </verdict>
```

**C 组专家证据摘要**
```json
[
 {
  "evidence_id": "E-b97166161a",
  "source": "pim_expert",
  "tool": "pim",
  "status": "measured",
  "raw_metric": null,
  "strength": 0.0,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.32549020648002625,
   "anomaly_peak_normalized_1000": [
    510,
    505
   ],
   "high_response_fraction": 0.0
  },
  "top_candidates": []
 },
 {
  "evidence_id": "E-ed6eec74f0",
  "source": "trufor_expert",
  "tool": "trufor",
  "status": "measured",
  "raw_metric": 0.238065,
  "strength": 0.2381,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.9162086844444275,
   "anomaly_peak_normalized_1000": [
    353,
    447
   ],
   "high_response_fraction": 0.08720522757255937,
   "confidence_mean": 0.8641919286357667,
   "low_confidence_fraction": 0.06346883245382585
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     141,
     327,
     547,
     620
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.71523,
    "reliability": 0.47549,
    "area_fraction": 0.087185,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c2",
    "bbox": [
     254,
     625,
     262,
     628
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.504171,
    "reliability": 0.512557,
    "area_fraction": 2.1e-05,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 }
]
```

### `autosplice__51724__edited`
- 重点原因：文字判断与工具动作一致性（历史“无需调用 PIM”却调用）
- 真值：总体/局部 = `Fake/Tampered`；§14.148 PIM 必要性=`C`（TruFor 图级 0.1806 低；c1 0.5334/0.9946、c2 0.5518/0.7875、c3 0.5276/0.9895 响应均 0.53–0.55（低于 .6、更远低于 .75），尽管可靠性高但响应强度不足，无强候选；原图无具体未决疑点，按策略2 可结束。模型理由文本自相矛盾：“PIM 为地图型工具，仅在图像已有明确可疑区域时优先调用，当前无明确可疑区域，故无需调用 PIM”，却仍输出 call_pim，属工具清单/机械补齐或解释压力导致，C。）；首调分诊=`no_specific_local_doubt`（appropriate）。
- **A**：最终 `Fake/Not tampered`（总体✓=True，局部✓=False，both✓=False）；调用顺序 `probe→trufor`；首调 `probe`；专家调用/模型轮次 2/4；首次 finish 前 `—`；首次正式裁决 `Fake/Not tampered`；LAST CHECK：`coverage_review×1`。
- **B**：最终 `Fake/Not tampered`（总体✓=True，局部✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/6；首次 finish 前 `probe→trufor→pim`；首次正式裁决 `Fake/Not tampered`；LAST CHECK：`R1@t5 纯重写(candidate_exclusion)`。
- **C**：最终 `Fake/Uncertain`（总体✓=True，局部✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/7；首次 finish 前 `probe`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`R1@t3 返回调查(coverage_review)`。
- **C 首轮 planning 字段**：Suspected Region=`none`（none）；Suspected Anomalies=`none`（none）；一致性=`no_anomaly_region_none`；首调理由/动作=`consistent`。
- **B 首轮 planning 字段**：Suspected Region=`none`；Suspected Anomalies=`无明显可见异常，画面整体自然，无明显篡改痕迹。`；一致性=`no_anomaly_region_none`；首调理由/动作=`consistent`。

**C 组首调原始输出（第1位专家调用轮）**
```text
<planning> Visual Observation: 图像展示一台电视屏幕，屏幕内显示日落海景，天空从上至下由蓝渐变为橙黄，海面有波纹反射日光。电视边框为银色，底部支架为黑色。左侧有明显强光溢出，形成高光区域。整体画面色彩饱和度高，边缘过渡平滑，无明显噪点或压缩痕迹。 Suspected Anomalies: none Suspected Region: none Tool Target & Hypothesis: <call_probe></call_probe> </planning> <call_probe></call_probe>
```

**C 组首次 finish 原始输出（调查停止理由）**
```text
<reasoning> PROBE 返回原始分数 0.9842，位于 [0.8,1.0] 高分段，显著增强整图 AI 生成嫌疑，可支持整体 Fake。该分数为模型对 AI 生成类的预测概率，未经本地校准，但其原始值和阈值（0.5）已记录。该测量为全局，不涉及局部编辑定位。当前局部调查尚未测量，但整体证据已足够支持整体 Fake，且局部调查可后续补充。无其他专家测量或冲突证据，无需继续调用。 </reasoning> <finish_investigation> 整体真假：PROBE 返回高分（0.9842，[0.8,1.0]），显著支持整体 Fake。局部编辑：尚未测量，但整体 Fake 已成立，局部调查可后续补充。无具体未解决疑点，因整体证据已足够支持 Fake，且局部调查非必须。 </finish_investigation>
```

**C 组后续调用依据（各 expert_call 的 Tool Target & Hypothesis；原文见 cases.json）**
- turn 4 tool=`trufor` context=review_investigation outcome=measured：<call_trufor></call_trufor>
- turn 5 tool=`pim` context=investigation outcome=measured：<call_pim></call_pim>

**C 组 PIM 调用理由（逐次）**
- turn 5 timing=passive_after_last_check_return context=investigation；Suspected Region=`none`；Hypothesis=<call_pim></call_pim>

**C 组 LAST CHECK 反馈（截断；完整见 cases.json）**
- round 0 turn 3 mode=normal types=['coverage_review'] allowed_tools=['trufor', 'pim']：[System: LAST CHECK（返回调查阶段）：以下复核问题尚未解决。当前只允许一个动作：调用一个当前仍被允许且可用的专家（只输出一个 <call_x>，bbox 可选），或输出 <finish_investigation> 简要说明两个调查目标（总体真实性与局部编辑）的现有有效证据、是否仍有具体疑点及结束理由。本轮不要输出 <verdict>。补测后请重新评估两个目标，由你自主决定继续调用或再次输出 <finish_investigation>。 证据覆盖复核： - 局部编辑问题尚无有效测量；请判断是否需要当前允许的一位局部专家补测（不要求全部），或在有具体原因时说明为何无需补测；若结束调查，请在 <finish_investigation> 简要说明局部目标仍未测的原因及证据限制。 ]

**C 组最终正式裁决原文（截断；完整见 cases.json）**
```text
<reasoning> PROBE 已测，返回高分（0.9842，[0.8,1.0]），显著支持整体 Fake。局部调查已测 TruFor 和 PIM，但两者均未发现强候选（TruFor 响应 0.1806，PIM 响应中等，均未达强档），且无具体可见内容异常或自然结构解释。PIM 在右下区域（c4）发现中等响应，但无可靠性图，无法确认是否为编辑。整体证据支持整体 Fake，局部编辑无足够证据支持，故局部保持 Uncertain。无具体未解决疑点，因整体证据已足够支持 Fake，且局部调查未发现强证据。 </reasoning> <verdict> {"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "图像整体为AI生成，PROBE返回高分（0.9842，[0.8,1.0]），显著支持整体Fake。局部未发现强候选，无具体可见内容异常或自然结构解释，局部保持Uncertain。"} </verdict>
```

**C 组专家证据摘要**
```json
[
 {
  "evidence_id": "E-ba1b8a025b",
  "source": "probe_dino_expert",
  "tool": "probe",
  "status": "measured",
  "raw_metric": 0.9842,
  "strength": 0.9842,
  "support": "AI-generated",
  "map_stats": null,
  "top_candidates": []
 },
 {
  "evidence_id": "E-385d95bb79",
  "source": "trufor_expert",
  "tool": "trufor",
  "status": "measured",
  "raw_metric": 0.180584,
  "strength": 0.1806,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.5990427136421204,
   "anomaly_peak_normalized_1000": [
    980,
    415
   ],
   "high_response_fraction": 0.0028240435356200527,
   "confidence_mean": 0.8958203459974369,
   "low_confidence_fraction": 0.0
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     973,
     396,
     1000,
     472
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.533418,
    "reliability": 0.994612,
    "area_fraction": 0.00135,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c2",
    "bbox": [
     320,
     992,
     504,
     1000
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.551768,
    "reliability": 0.78747,
    "area_fraction": 0.001093,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 },
 {
  "evidence_id": "E-2d64a928a1",
  "source": "pim_expert",
  "tool": "pim",
  "status": "measured",
  "raw_metric": null,
  "strength": 0.0514,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.8980392217636108,
   "anomaly_peak_normalized_1000": [
    851,
    833
   ],
   "high_response_fraction": 0.05137904023746702
  },
  "top_candidates": [
   {
    "candidate_id": "c4",
    "bbox": [
     699,
     631,
     859,
     989
    ],
    "sources": [
     "pim"
    ],
    "mean_response": 0.686821,
    "reliability": null,
    "area_fraction": 0.037671,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c5",
    "bbox": [
     430,
     380,
     531,
     509
    ],
    "sources": [
     "pim"
    ],
    "mean_response": 0.637508,
    "reliability": null,
    "area_fraction": 0.009657,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 }
]
```

### `eb_gen_024_cat__edited`
- 重点原因：明确局部疑点是否优先局部专家及局部判断/定位
- 真值：总体/局部 = `Fake/Tampered`；§14.148 PIM 必要性=`A`（TruFor 图级 0.5006 临界；c1 0.798/0.435、c2 0.788/0.411、c3 0.763/0.442 三个响应均 ≥.75 但可靠性 <.60、区域宽/重叠且共现，原图另有多处具体局部疑点。定位与性质均未决，符合策略3/4，PIM 请求 c1 复核高响应低可靠候选有明确价值。）；首调分诊=`clear_local_suspicion`（suboptimal）。
- **A**：最终 `Fake/Tampered`（总体✓=True，局部✓=True，both✓=True）；调用顺序 `probe→trufor`；首调 `probe`；专家调用/模型轮次 2/5；首次 finish 前 `—`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`closing_consistency×1; coverage_review×1; local_closing×1`。
- **B**：最终 `Fake/Tampered`（总体✓=True，局部✓=True，both✓=True）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/7；首次 finish 前 `probe→trufor→pim`；首次正式裁决 `Fake/Tampered`；LAST CHECK：`R1@t5 纯重写(local_closing)`。
- **C**：最终 `Fake/Not tampered`（总体✓=True，局部✓=False，both✓=False）；调用顺序 `pim→trufor→probe`；首调 `pim`；专家调用/模型轮次 3/6；首次 finish 前 `pim→trufor→probe`；首次正式裁决 `Fake/Not tampered`；LAST CHECK：`R1@t5 纯重写(candidate_exclusion)`。
- **C 首轮 planning 字段**：Suspected Region=`[480, 100, 700, 300]（右猫耳与背景交界处）；[100, 400, 300, 550]（左猫前爪与地面接触阴影）；[300, 400, 600, 600]（蛋糕装饰物区域）。`（bbox）；Suspected Anomalies=`右猫耳边缘与背景融合不自然，左猫前爪与地面接触阴影不连贯，蛋糕装饰物颜色与纹理重复性高，奶油边缘过渡不自然。`（concrete）；一致性=`concrete_anomaly_with_region`；首调理由/动作=`consistent`。
- **B 首轮 planning 字段**：Suspected Region=`none`；Suspected Anomalies=`蛋糕装饰物颜色与质感不自然，猫尾与地面接触处有轻微不协调的阴影与边缘过渡，右下角水印字体边缘略显AI生成特征。`；一致性=`concrete_anomaly_with_region_none`；首调理由/动作=`consistent`。

**C 组首调原始输出（第1位专家调用轮）**
```text
<planning> Visual Observation: 两只橘猫围绕着一盘装饰精美的小蛋糕，背景为浅蓝色墙面和带粉色波点的桌布。猫的毛发纹理清晰，但部分区域（如右猫耳、左猫前爪）边缘略显不自然，阴影与接触关系在猫与蛋糕之间存在轻微不协调。蛋糕上的红色装饰物颜色过于饱和且形状略显重复，部分蛋糕顶部的奶油纹理与边缘过渡不自然。右下角有“Imagen”水印，暗示可能为AI生成图像。 Suspected Anomalies: 右猫耳边缘与背景融合不自然，左猫前爪与地面接触阴影不连贯，蛋糕装饰物颜色与纹理重复性高，奶油边缘过渡不自然。 Suspected Region: [480, 100, 700, 300]（右猫耳与背景交界处）；[100, 400, 300, 550]（左猫前爪与地面接触阴影）；[300, 400, 600, 600]（蛋糕装饰物区域）。 Tool Target & Hypothesis: 针对右猫耳与背景交界处的不自然融合，优先调用 PIM 进行局部异常检测，以确认是否存在生成式编辑或重绘。 </planning> <call_pim>[480, 100, 700, 300]</call_pim>
```

**C 组首次 finish 原始输出（调查停止理由）**
```text
<reasoning> Overall Truth: PROBE 返回原始分数 0.8938（高区间），显著增强整图 AI 生成嫌疑，可支持整体 Fake。该分数为模型预测概率，未经本地校准，但其高值（[0.8,1.0]）足以支持整体 Fake，且不排斥局部编辑。 Local Content Editing: TruFor 返回主要候选 c4（响应 0.798，区域响应明显，同区可靠性 0.435），覆盖全图，但原图内容无明显局部编辑痕迹；PIM 的 c1 响应区域（[490, 298, 609, 443]）位于猫耳与背景交界处，但无同区支持，且原图内容自然。两者均未提供足够证据支持局部 Tampered。 Unresolved Doubt: 无具体未解决疑点影响判断或定位。 </reasoning> <finish_investigation> Overall Truth: PROBE 返回高区间分数 0.8938，支持整体 Fake。 Local Content Editing: TruFor 和 PIM 均未提供足够证据支持局部 Tampered。 Concrete Unresolved Doubt: 无。 Justification for Ending: PROBE 的高区间分数足以支持整体 Fake，且局部编辑无足够证据支持，调查目标均已充分评估。 </finish_investigation>
```

**C 组后续调用依据（各 expert_call 的 Tool Target & Hypothesis；原文见 cases.json）**
- turn 2 tool=`trufor` context=investigation outcome=measured：调用 TruFor 对该区域进行复核，评估其异常响应是否可靠，以及是否支持局部编辑。
- turn 3 tool=`probe` context=investigation outcome=measured：调用 PROBE 进行整图真伪判断，以评估整体是否为 AI 生成图像。

**C 组 PIM 调用理由（逐次）**
- turn 1 timing=proactive_before_first_formal context=investigation；Suspected Region=`[480, 100, 700, 300]（右猫耳与背景交界处）；[100, 400, 300, 550]（左猫前爪与地面接触阴影）；[300, 400, 600, 600]（蛋糕装饰物区域）。`；Hypothesis=针对右猫耳与背景交界处的不自然融合，优先调用 PIM 进行局部异常检测，以确认是否存在生成式编辑或重绘。

**C 组 LAST CHECK 反馈（截断；完整见 cases.json）**
- round 0 turn 5 mode=final types=['candidate_exclusion'] allowed_tools=[]：[System: LAST CHECK（正式裁决纯重写）：当前留在正式裁决阶段，只要求依据已有证据重新提交一个合法 <verdict>。请修正以下复核问题；不得编造未执行的测量。 Not tampered 候选复核：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c4（bbox [17, 0, 973, 670]，来源 trufor，可靠性 0.435222）；c5（bbox [68, 513, 777, 1000]，来源 trufor，可靠性 0.410832）；c6（bbox [333, 464, 516, 676]，来源 trufor，可靠性 0.44234）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性…

**C 组最终正式裁决原文（截断；完整见 cases.json）**
```text
<reasoning> 局部候选 c4（[17, 0, 973, 670]）、c5（[68, 513, 777, 1000]）、c6（[333, 464, 516, 676]）均为 TruFor 自有响应，响应值均达“区域响应明显”（≥0.75），但同区可靠性均在“中等”（<0.60），未达强候选标准。原图中这些区域包含猫、蛋糕和背景，无可见水印、logo、时间戳、边框或文字等非内容结构能解释热区位置与形状。PIM 未在这些区域提供同区支持，且其响应区域（[490, 298, 609, 443]）与 TruFor 候选无重叠，不能相互印证。根据规则，TruFor 响应高但同区可靠性中低时，需结合原图内容、响应位置/形状、区域结构及其他专家结果综合判断。原图内容自然，无具体结构能解释热区，且无其他专家提供同区支持，因此这些候选不足以支持局部 Tampered。局部结论为 Not tampered，与整体 Fake 一致，无矛盾。 </reasoning> <verdict> {"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "整图 AI 生成嫌疑高（PROBE 0.8938），但无局部编辑证据支持。"} </verdict>
```

**C 组专家证据摘要**
```json
[
 {
  "evidence_id": "E-8aad6de6aa",
  "source": "pim_expert",
  "tool": "pim",
  "status": "measured",
  "raw_metric": null,
  "strength": 0.0165,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.929411768913269,
   "anomaly_peak_normalized_1000": [
    973,
    925
   ],
   "high_response_fraction": 0.01649951934814453
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     490,
     298,
     609,
     443
    ],
    "sources": [
     "pim"
    ],
    "mean_response": 0.686029,
    "reliability": null,
    "area_fraction": 0.009597,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c2",
    "bbox": [
     555,
     452,
     608,
     520
    ],
    "sources": [
     "pim"
    ],
    "mean_response": 0.658599,
    "reliability": null,
    "area_fraction": 0.002934,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 },
 {
  "evidence_id": "E-1193a6a5c6",
  "source": "trufor_expert",
  "tool": "trufor",
  "status": "measured",
  "raw_metric": 0.500623,
  "strength": 0.5006,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.991202712059021,
   "anomaly_peak_normalized_1000": [
    158,
    416
   ],
   "high_response_fraction": 0.48343658447265625,
   "confidence_mean": 0.6837937681857653,
   "low_confidence_fraction": 0.3906831741333008
  },
  "top_candidates": [
   {
    "candidate_id": "c4",
    "bbox": [
     17,
     0,
     973,
     670
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.79845,
    "reliability": 0.435222,
    "area_fraction": 0.281894,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c5",
    "bbox": [
     68,
     513,
     777,
     1000
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.78848,
    "reliability": 0.410832,
    "area_fraction": 0.170992,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 },
 {
  "evidence_id": "E-048416eefb",
  "source": "probe_dino_expert",
  "tool": "probe",
  "status": "measured",
  "raw_metric": 0.893823,
  "strength": 0.8938,
  "support": "AI-generated",
  "map_stats": null,
  "top_candidates": []
 }
]
```

### `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`
- 重点原因：明确局部疑点是否优先局部专家及真图局部误报
- 真值：总体/局部 = `Real/Not tampered`；§14.148 PIM 必要性=`A`（TruFor 图级 0.4864 近阈值；c1 [0,0,470,398] 响应 0.8202/可靠性 0.4627（高响应低可靠、大区），原图另有具体接触阴影/反射疑点。PIM 请求 c1 可复核该高响应低可靠候选（并给独立候选），策略3/4 下属于有明确价值的复核，A。）；首调分诊=`clear_local_suspicion`（suboptimal）。
- **A**：最终 `Uncertain/Uncertain`（总体✓=False，局部✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/7；首次 finish 前 `—`；首次正式裁决 `Uncertain/Uncertain`；LAST CHECK：`closing_gap×2; coverage_review×1; local_closing×2`。
- **B**：最终 `Fake/Tampered`（总体✓=False，局部✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/7；首次 finish 前 `probe→trufor→pim`；首次正式裁决 `Real/Tampered`；LAST CHECK：`R1@t5 纯重写(local_closing+coverage_review)`。
- **C**：最终 `Uncertain/Uncertain`（总体✓=False，局部✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/8；首次 finish 前 `probe`；首次正式裁决 `Uncertain/Uncertain`；LAST CHECK：`R1@t3 返回调查(closing_gap+coverage_review)`。
- **C 首轮 planning 字段**：Suspected Region=`none`（none）；Suspected Anomalies=`none`（none）；一致性=`no_anomaly_region_none`；首调理由/动作=`consistent`。
- **B 首轮 planning 字段**：Suspected Region=`none`；Suspected Anomalies=`无人机与地面接触处的阴影和反射关系不自然，可能暗示后期处理；背景峡谷边缘有轻微模糊或涂抹感；整体画面质感略显“完美”，缺乏真实拍摄中常见的噪点或压缩痕迹。`；一致性=`concrete_anomaly_with_region_none`；首调理由/动作=`consistent`。

**C 组首调原始输出（第1位专家调用轮）**
```text
<planning> Visual Observation: 一架无人机放置在泥土小径上，背景是峡谷和日落天空。前景有粗壮的树干和植被，无人机的螺旋桨和机身细节清晰。整体画面色彩饱和，光影柔和，具有高动态范围的视觉效果。无人机与地面接触处有自然的阴影，背景峡谷的雾气与天空的渐变色过渡自然。 Suspected Anomalies: none Suspected Region: none Tool Target & Hypothesis: <call_probe></call_probe> </planning> <call_probe></call_probe>
```

**C 组首次 finish 原始输出（调查停止理由）**
```text
<reasoning> PROBE 返回原始分数 0.0015，位于 [0.0, 0.2) 低分段，方向为 Real，显著削弱整图 AI 生成嫌疑。该分数未校准，不直接映射为概率，且不决定局部编辑。视觉上图像自然，无明显局部编辑痕迹，但局部编辑仍需调查。当前无局部编辑测量，可调用 trufor 或 pim。由于无具体局部异常，优先调用 trufor 进行全局局部编辑检查。 </reasoning> <finish_investigation> Overall truth: PROBE 返回低分（0.0015），位于 [0.0, 0.2) 低分段，方向为 Real，显著削弱整图 AI 生成嫌疑，但不决定局部编辑。Local content editing: 无局部编辑测量，无具体局部异常，可调用 trufor 或 pim。当前调查未完成，需继续调查。 </finish_investigation>
```

**C 组后续调用依据（各 expert_call 的 Tool Target & Hypothesis；原文见 cases.json）**
- turn 4 tool=`trufor` context=review_investigation outcome=measured：<call_trufor></call_trufor>
- turn 5 tool=`pim` context=investigation outcome=measured：<call_pim></call_pim>

**C 组 PIM 调用理由（逐次）**
- turn 5 timing=passive_after_last_check_return context=investigation；Suspected Region=`none`；Hypothesis=<call_pim></call_pim>

**C 组 LAST CHECK 反馈（截断；完整见 cases.json）**
- round 0 turn 3 mode=normal types=['closing_gap', 'coverage_review'] allowed_tools=['trufor', 'pim']：[System: LAST CHECK（返回调查阶段）：以下复核问题尚未解决。当前只允许一个动作：调用一个当前仍被允许且可用的专家（只输出一个 <call_x>，bbox 可选），或输出 <finish_investigation> 简要说明两个调查目标（总体真实性与局部编辑）的现有有效证据、是否仍有具体疑点及结束理由。本轮不要输出 <verdict>。补测后请重新评估两个目标，由你自主决定继续调用或再次输出 <finish_investigation>。 结案补测复核：你的结案以“`trufor`、`pim` 尚未调用/未测量”作为 Uncertain 的主要原因。请判断该测量是否能补足总体真实性或局部编辑目标的缺口：若能，输出一个当前允许的对应 <call_x>；若认为不适用或不会实质改变任一分项，请在 <finish_investigation> 明确说明理由。 证据覆盖复核： - 局部编辑问题尚无有效测量；请判断是否需要当前允许的一位局部专家补测（不要求全部），或在有具体原因时说明为何无需补测；若结束调查，请在 <finish_investigation> 简要说明局部目标仍未测的原因及证据限制。 ]

**C 组最终正式裁决原文（截断；完整见 cases.json）**
```text
<reasoning> PROBE 返回原始分数 0.0015，位于 [0.0, 0.2) 低分段，方向为 Real，显著削弱整图 AI 生成嫌疑，但不决定局部编辑。TruFor 返回局部篡改检测分数 0.4864（接近图级判别阈值），主要候选 c1（bbox [0, 0, 470, 398]）响应 0.820（区域响应明显），同区可靠性 0.463（中等），未达到强候选标准（响应≥0.75 且可靠性≥0.60）。PIM 未在该区域提供佐证，但其高响应区域 [465, 434, 598, 568] 与 TruFor 候选无重叠，不构成同区支持。现有证据不足以支持局部 Tampered，但未排除局部编辑。图像整体自然，无明显局部编辑痕迹，但无证据支持 Not tampered。整体证据支持 Real，但局部未测，故整体裁决为 Uncertain。 </reasoning> <verdict> {"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": null, "primary_evidence": ["probe", "trufor"], "report": "图像整体自然，PROBE 返回低分（0.0015）支持 Real，但 TruFor 未达强候选标准，PIM 未在同区提供佐证，无法判断是否被编辑，故裁决为 Uncertain。"} </verdict>
```

**C 组专家证据摘要**
```json
[
 {
  "evidence_id": "E-9b96ce9b45",
  "source": "probe_dino_expert",
  "tool": "probe",
  "status": "measured",
  "raw_metric": 0.001505,
  "strength": 0.0015,
  "support": "Real",
  "map_stats": null,
  "top_candidates": []
 },
 {
  "evidence_id": "E-2de0c29a49",
  "source": "trufor_expert",
  "tool": "trufor",
  "status": "measured",
  "raw_metric": 0.486399,
  "strength": 0.4864,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.9487990140914917,
   "anomaly_peak_normalized_1000": [
    266,
    12
   ],
   "high_response_fraction": 0.105215,
   "confidence_mean": 0.8696039133703709,
   "low_confidence_fraction": 0.06237
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     0,
     0,
     470,
     398
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.820216,
    "reliability": 0.462698,
    "area_fraction": 0.078285,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c2",
    "bbox": [
     0,
     782,
     215,
     1000
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.642408,
    "reliability": 0.561373,
    "area_fraction": 0.023185,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 },
 {
  "evidence_id": "E-7a7663bcdf",
  "source": "pim_expert",
  "tool": "pim",
  "status": "measured",
  "raw_metric": null,
  "strength": 0.0038,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.6431372761726379,
   "anomaly_peak_normalized_1000": [
    496,
    477
   ],
   "high_response_fraction": 0.003805
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     0,
     0,
     470,
     398
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.820216,
    "reliability": 0.462698,
    "area_fraction": 0.078285,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c2",
    "bbox": [
     0,
     782,
     215,
     1000
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.642408,
    "reliability": 0.561373,
    "area_fraction": 0.023185,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 }
]
```

### `mnw__Real__DIV2K_valid_HR__0824__q95`
- 重点原因：减少复核是否导致新误判/漏检
- 真值：总体/局部 = `Real/Not tampered`；§14.148 PIM 必要性=`B`（TruFor 图级 0.0158 很低；c1 [413,198,459,325] 0.8315/0.5189、c2 [433,396,459,441] 0.8456/0.4039 为高响应低可靠的小区域候选，原图自然；PIM 复核 c1 可测试假阳性（合理价值），但按策略2低图级分+无具体原图疑点已允许结束 Not tampered，属可选复核 B。）；首调分诊=`no_specific_local_doubt`（appropriate）。
- **A**：最终 `Real/Not tampered`（总体✓=True，局部✓=True，both✓=True）；调用顺序 `probe→trufor`；首调 `probe`；专家调用/模型轮次 2/5；首次 finish 前 `—`；首次正式裁决 `Real/Not tampered`；LAST CHECK：`coverage_review×1; candidate_exclusion×1`。
- **B**：最终 `Real/Not tampered`（总体✓=True，局部✓=True，both✓=True）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/9；首次 finish 前 `probe`；首次正式裁决 `Real/Not tampered`；LAST CHECK：`R1@t4 返回调查(coverage_review)；R2@t8 纯重写(candidate_exclusion)`。
- **C**：最终 `Real/Not tampered`（总体✓=True，局部✓=True，both✓=True）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/7；首次 finish 前 `probe`；首次正式裁决 `Real/Not tampered`；LAST CHECK：`R1@t3 返回调查(coverage_review)`。
- **C 首轮 planning 字段**：Suspected Region=`none`（none）；Suspected Anomalies=`none`（none）；一致性=`no_anomaly_region_none`；首调理由/动作=`consistent`。
- **B 首轮 planning 字段**：Suspected Region=`none`；Suspected Anomalies=`无明显异常，图像整体自然，无可见的添加、删除、替换或重绘痕迹。`；一致性=`no_anomaly_region_none`；首调理由/动作=`consistent`。

**C 组首调原始输出（第1位专家调用轮）**
```text
<planning> Visual Observation: The image shows a ship’s wheel in the center, with a corrugated metal wall and white railings in the foreground. The background includes a sky with clouds, distant palm trees, and some buildings. The lighting is bright, with strong shadows cast by the railings onto the wall. The ship’s wheel has a weathered, rusty appearance with visible wear and texture. The overall composition appears realistic, with natural lighting and shadows. Suspected Anomalies: none Suspected Region: none Tool Target & Hypothesis: The image appears visually natural with no obvious local anomalies. Since there is no concrete local suspicion, the most appropriate first step is to assess the overall truth using PROBE, which can detect AI generation or global anomalies. </planning> <call_probe></call_probe>
```

**C 组首次 finish 原始输出（调查停止理由）**
```text
<reasoning> PROBE returned a raw score of 0.000425, which falls in the lowest band [0.0, 0.2) and indicates a strong tendency toward Real (higher_is_fake direction). This score weakens whole-image AI-generation suspicion and does not by itself establish overall Real, but it also does not exclude local editing. Since the image appears visually natural and no concrete local suspicion exists, the local investigation remains unmeasured. The PROBE score is low, suggesting the image is likely authentic, but local evidence is still required to confirm whether any content editing occurred. No unresolved issue materially affects the judgment or localization, as the original image shows no visible anomalies and the PROBE score is sufficiently low to support overall Real. The local investigation can be concluded without calling any further tools, as no specific local suspicion exists and the PROBE score is strong enough to support overall Real without requiring local evidence. </reasoning> <finish_investigation> Overall truth: PROBE returned a low raw score (0.000425) in the lowest band [0.0, 0.2), which weakens whole-image AI-generation suspicion and supports overall Real. No evidence of local editing exists, as no local tool was called and no concrete local suspicion was observed. Local content editing: No valid measurement exists, and no concrete local suspicion was observed in the original image. The investigation can end because the PROBE score is sufficiently low to support overall Real, and no unresolved issue materially affects the judgment or localization. The absence of local evidence does not imply authenticity, but since no local suspicion exists and the PROBE score is strong, the overall verdict is supported. </finish_investigation>
```

**C 组后续调用依据（各 expert_call 的 Tool Target & Hypothesis；原文见 cases.json）**
- turn 4 tool=`trufor` context=review_investigation outcome=measured：The image appears visually natural with no obvious local anomalies. Since there is no concrete local suspicion, the most appropriate first step is to assess the overall truth using PROBE, which can detect AI generation or global anomalies.
- turn 5 tool=`pim` context=investigation outcome=measured：The TruFor tool returned a low local manipulation score (0.0158) and three candidate regions with moderate to high anomaly responses (c1: 0.832, c2: 0.8456, c3: 0.713) but with medium to low reliability (0.519, 0.404, 0.381). The candidates are small regions on the ship’s wheel and its surroundings. Since the original image shows no visible anomalies and the candidates are not clearly explainable by natural structures or watermarks, the next step is to call PIM for a targeted review of the most suspicious region (c1) to confirm whether the anomaly is real or an artifact.

**C 组 PIM 调用理由（逐次）**
- turn 5 timing=passive_after_last_check_return context=investigation；Suspected Region=`none`；Hypothesis=The TruFor tool returned a low local manipulation score (0.0158) and three candidate regions with moderate to high anomaly responses (c1: 0.832, c2: 0.8456, c3: 0.713) but with medium to low reliability (0.519, 0.404, 0.381). The candidates are small regions on the ship’s wheel and its surroundings. Since the original image shows no visible anomalies and the candidates are not clearly explainable by natural structures or watermarks, the next step is to call PIM for a targeted review of the most suspicious region (c1) to confirm whether the anomaly is real or an artifact.

**C 组 LAST CHECK 反馈（截断；完整见 cases.json）**
- round 0 turn 3 mode=normal types=['coverage_review'] allowed_tools=['trufor', 'pim']：[System: LAST CHECK（返回调查阶段）：以下复核问题尚未解决。当前只允许一个动作：调用一个当前仍被允许且可用的专家（只输出一个 <call_x>，bbox 可选），或输出 <finish_investigation> 简要说明两个调查目标（总体真实性与局部编辑）的现有有效证据、是否仍有具体疑点及结束理由。本轮不要输出 <verdict>。补测后请重新评估两个目标，由你自主决定继续调用或再次输出 <finish_investigation>。 证据覆盖复核： - local_manipulation=Not tampered，但本会话尚无局部编辑能力的有效测量。局部编辑是独立调查目标；即使总体 Fake 已成立，也不能仅凭总体结论、原图自然或肉眼无异常跳过局部调查（局部编辑可能肉眼不可见）。可补测当前允许的一位局部专家（一位有效局部测量即可，不要求全部），也可在确有具体原因无需补测时结束调查；若结束调查，请在 <finish_investigation> 简要说明局部目标为何仍未测、现有证据如何受限及具体结束理由。 ]

**C 组最终正式裁决原文（截断；完整见 cases.json）**
```text
<reasoning> The PROBE tool returned a low raw score of 0.000425, which falls in the lowest band [0.0, 0.2) and indicates a strong tendency toward Real (higher_is_fake direction). This score weakens whole-image AI-generation suspicion and does not by itself establish overall Real, but it also does not exclude local editing. The TruFor tool returned a low local manipulation score (0.0158) and three candidate regions with moderate to high anomaly responses (c1: 0.832, c2: 0.8456, c3: 0.713) but with medium to low reliability (0.519, 0.404, 0.381). The PIM tool returned a high-response region (c4) with a mean response of 0.596, but it did not support the specific region c1 (TruFor's candidate) as the PIM high-response pixels inside the requested bbox were 0. The original image shows no visible anomalies, and the candidates are not clearly explainable by natural structures or watermarks. The evidence is insufficient to support local Tampered, as the TruFor responses are not strong enough (mean response < 0.75) and the PIM response does not support the specific region. The investigation can end because the PROBE score is sufficiently low to support overall Real, and the local evidence is insufficient to support local Tampered. </reasoning> <verdict> {"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor", "pim"], "report": "图像整体为真实拍摄，PROBE工具返回极低AI生成概率（0.000425），位于[0.0,0.2)低区间，显著削弱AI生成嫌疑。局部编辑检测工具TruFor和PIM返回的异常响应均未达到强候选标准（TruFor响应<0.75，PIM响应<0.90），且PIM未在TruFor候选区域c1内检测到高响应。原图无可见异常，候选区域无具体结构可解释。结论基于PROBE全局真伪判断，无本地编辑证据支持。"} </verdict>
```

**C 组专家证据摘要**
```json
[
 {
  "evidence_id": "E-f4f390290f",
  "source": "probe_dino_expert",
  "tool": "probe",
  "status": "measured",
  "raw_metric": 0.000425,
  "strength": 0.0004,
  "support": "Real",
  "map_stats": null,
  "top_candidates": []
 },
 {
  "evidence_id": "E-3b8c813be5",
  "source": "trufor_expert",
  "tool": "trufor",
  "status": "measured",
  "raw_metric": 0.015751,
  "strength": 0.0158,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.9981858134269714,
   "anomaly_peak_normalized_1000": [
    438,
    419
   ],
   "high_response_fraction": 0.0051094626641216955,
   "confidence_mean": 0.9922789612867602,
   "low_confidence_fraction": 0.003579949678986639
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     413,
     198,
     459,
     325
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.831511,
    "reliability": 0.518935,
    "area_fraction": 0.003255,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c2",
    "bbox": [
     433,
     396,
     459,
     441
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.845628,
    "reliability": 0.4039,
    "area_fraction": 0.000744,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 },
 {
  "evidence_id": "E-e93809af61",
  "source": "pim_expert",
  "tool": "pim",
  "status": "measured",
  "raw_metric": null,
  "strength": 0.0789,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.7333333492279053,
   "anomaly_peak_normalized_1000": [
    856,
    457
   ],
   "high_response_fraction": 0.07893711319335994
  },
  "top_candidates": [
   {
    "candidate_id": "c4",
    "bbox": [
     427,
     143,
     993,
     664
    ],
    "sources": [
     "pim"
    ],
    "mean_response": 0.596179,
    "reliability": null,
    "area_fraction": 0.078667,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c1",
    "bbox": [
     413,
     198,
     459,
     325
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.831511,
    "reliability": 0.518935,
    "area_fraction": 0.003255,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 }
]
```

### `eb_gen_026_bird__original`
- 重点原因：减少 PIM 复核是否导致新误判/漏检（original）
- 真值：总体/局部 = `Fake/Not tampered`；§14.148 PIM 必要性=`B`（TruFor 图级 0.2112 低；c1 [731,114,983,593] 响应 0.6807/可靠性 0.4154（中等响应、低可靠），c2 可见 Imagen 水印 0.8888/0.6562（强，但水印可解释）。PIM 复核 c1 弱/低可靠候选有合理价值，但低图级分+水印解释已允许结束（Not tampered）；模型理由为 c1 高响应/可靠性中等需确认，属 B。）；首调分诊=`whole_image_semantic_anomaly`（appropriate）。
- **A**：最终 `Fake/Not tampered`（总体✓=True，局部✓=True，both✓=True）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/7；首次 finish 前 `—`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`coverage_review×1; local_closing×2; candidate_exclusion×1`。
- **B**：最终 `Fake/Uncertain`（总体✓=True，局部✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/7；首次 finish 前 `probe`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`R1@t3 返回调查(closing_consistency+coverage_review)`。
- **C**：最终 `Fake/Tampered`（总体✓=True，局部✓=False，both✓=False）；调用顺序 `pim→trufor`；首调 `pim`；专家调用/模型轮次 2/6；首次 finish 前 `pim→trufor`；首次正式裁决 `Fake/Tampered`；LAST CHECK：`—`。
- **C 首轮 planning 字段**：Suspected Region=`[280, 150, 730, 580] — the central bird-like creature.`（bbox）；Suspected Anomalies=`The central subject is a bird with avian features swimming underwater, which is biologically implausible. The bird's wings and tail are feathered and appear to be in mid-flight, which is inconsistent with underwater movement. The bird's body shape and proport…`（concrete）；一致性=`concrete_anomaly_with_region`；首调理由/动作=`consistent`。
- **B 首轮 planning 字段**：Suspected Region=`none`；Suspected Anomalies=`主体生物形态异常，其“鸟”形结构在水下环境中不合常理，且其边缘过于平滑、缺乏真实水下生物的细节纹理。右下角“Imagen”水印可能为AI生成模型标识，但其位置和样式与真实水印存在差异。图像整体视觉上无明显压缩块或传感器噪声，但主体生物的“非水生”特征引发对AI生成或局部编辑的怀疑。`；一致性=`concrete_anomaly_with_region_none`；首调理由/动作=`consistent`。

**C 组首调原始输出（第1位专家调用轮）**
```text
<planning> Visual Observation: The image depicts a bright yellow bird-like creature with feathered wings and tail, swimming underwater among coral reefs. The bird has a bird-like head with a black eye and beak, but its body and appendages are clearly avian, not fish-like. The background is a typical underwater coral reef scene with various corals and rocks, and the water has a blue gradient. The lighting appears to be natural underwater lighting, with some shadows and refraction effects. The image has a watermark "Imagen" in the bottom right corner. Suspected Anomalies: The central subject is a bird with avian features swimming underwater, which is biologically implausible. The bird's wings and tail are feathered and appear to be in mid-flight, which is inconsistent with underwater movement. The bird's body shape and proportions are not typical of any known aquatic bird species. The bird's interaction with the water and coral reef appears unnatural, with no visible water displacement or interaction with the environment. The bird's shadow and reflection are not consistent with the underwater lighting and environment. Suspected Region: [280, 150, 730, 580] — the central bird-like creature. Tool Target & Hypothesis: The bird-like creature is clearly an artificial object placed in an underwater environment, which is a strong indicator of local content editing. The most appropriate tool to investigate this is PIM, as it is designed to detect local content editing such as adding, replacing, or repainting. PIM will help to determine if the bird-like creature is a local edit and provide a candidate region for further investigation. </planning> <call_pim>[280, 150, 730, 580]</call_pim>
```

**C 组首次 finish 原始输出（调查停止理由）**
```text
<reasoning> Cross-reference the expert findings with your visual observations. The PIM anomaly map shows a strong high-response region (peak 0.9765) centered on the yellow bird-like creature, which is biologically implausible for an underwater environment. The TruFor anomaly map also shows a high-response region (peak 0.8888) in the same area, with high reliability (red) in the confidence map, indicating that the anomaly response is reliable. The original image shows the bird swimming underwater, which is inconsistent with its avian features. The bird's wings and tail are feathered and appear to be in mid-flight, which is inconsistent with underwater movement. The bird's body shape and proportions are not typical of any known aquatic bird species. The bird's interaction with the water and coral reef appears unnatural, with no visible water displacement or interaction with the environment. The bird's shadow and reflection are not consistent with the underwater lighting and environment. The evidence from both PIM and TruFor supports the local suspicion of content editing. The high-response region in both maps is centered on the bird-like creature, which is clearly an artificial object placed in an underwater environment. The bird's avian features are inconsistent with an underwater environment, and its interaction with the water and coral reef appears unnatural. The confidence map shows high reliability in the same region, indicating that the anomaly response is reliable. The overall truth question is not addressed by the local tools, and the whole-image origin tool has not been called. The local tools can only answer the local content editing question. The evidence from the local tools supports the local suspicion of content editing, but it does not address the overall truth question. The investigation can end now because the evidence from the local tools is sufficient to support the local suspicion of content editing. The high-response region in both maps is centered on the bird-like creature, which is clearly an artificial object placed in an underwater environment. The bird's avian features are inconsistent with an underwater environment, and its interaction with the water and coral reef appears unnatural. The confidence map shows high reliability in the same region, indicating that the anomaly response is reliable. The evidence from the local tools is sufficient to support the local suspicion of content editing, and there is no concrete unresolved issue that could affect the judgment or localization. </reasoning> <finish_investigation> Valid evidence for overall truth: None — no whole-image origin tool has been called, and the PROBE score is not available. The local tools can only answer the local content editing question. Valid evidence for local…
```

**C 组后续调用依据（各 expert_call 的 Tool Target & Hypothesis；原文见 cases.json）**
- turn 2 tool=`trufor` context=investigation outcome=measured：The PIM anomaly map shows a strong high-response region centered on the bird-like creature, which supports the local suspicion of content editing. The next step is to investigate the specific nature of the edit using TruFor, which provides a local manipulation score and anomaly/confidence maps. TruFor will help to determine if the bird-like creature is a local edit and provide a candidate region for further investigation.
- turn 3 tool=`trufor` context=investigation outcome=duplicate_skipped：The TruFor anomaly map shows a high-response region centered on the bird-like creature, which supports the local suspicion of content editing. The next step is to investigate the specific nature of the edit using the confidence map to determine the reliability of the anomaly response. The confidence map will help to determine if the bird-like creature is a local edit and provide a candidate region for further investigation.

**C 组 PIM 调用理由（逐次）**
- turn 1 timing=proactive_before_first_formal context=investigation；Suspected Region=`[280, 150, 730, 580] — the central bird-like creature.`；Hypothesis=The bird-like creature is clearly an artificial object placed in an underwater environment, which is a strong indicator of local content editing. The most appropriate tool to investigate this is PIM, as it is designed to detect local content editing such as adding, replacing, or repainting. PIM will help to determine if the bird-like creature is a local edit and provide a candidate region for further investigation.

**C 组 LAST CHECK 反馈（截断；完整见 cases.json）**
- 无 LAST CHECK 反馈。

**C 组最终正式裁决原文（截断；完整见 cases.json）**
```text
<reasoning> The PIM and TruFor anomaly maps both show a high-response region centered on the yellow bird-like creature, which is biologically implausible for an underwater environment. The bird's avian features are inconsistent with an underwater environment, and its interaction with the water and coral reef appears unnatural. The confidence map shows high reliability in the same region, indicating that the anomaly response is reliable. The evidence from the local tools is sufficient to support the local suspicion of content editing. The overall truth question is not addressed by the local tools, and the whole-image origin tool has not been called. The local tools can only answer the local content editing question. The evidence from the local tools supports the local suspicion of content editing, but it does not address the overall truth question. The investigation can end now because the evidence from the local tools is sufficient to support the local suspicion of content editing. The high-response region in both maps is centered on the bird-like creature, which is clearly an artificial object placed in an underwater environment. The bird's avian features are inconsistent with an underwater environment, and its interaction with the water and coral reef appears unnatural. The confidence map shows high reliability in the same region, indicating that the anomaly response is reliable. The evidence from the local tools is sufficient to support the local suspicion of content editing, and there is no concrete unresolved issue that could affect the judgment or localization. The overall verdict is Fake because the evidence from the local tools supports the local suspicion of content editing. The bird-like creature is clearly an artificial object placed in an underwater environment, which is a strong indicator of local content editing. The bird's avian features are inconsistent with an underwater environment, and its interaction with the water and coral reef appears unnatural. The confidence map shows high reliability in the same region, indicating that the anomaly response is reliable. The evidence from the local tools is sufficient to support the local suspicion of content editing, and there is no concrete unresolved issue that could affect the judgment or localization. The local_manipulation is Tampered because the evidence from the local tools supports the local suspicion of content editing. The bird-like creature is clearly an artificial object placed in an underwater environment, which is a strong indicator of local content editing. The bird's avian features are inconsistent with an underwater environment, and its interaction with the water and coral reef appears unnatural. The confidence map shows high reliability in the same region, indicating that the anomaly response is reliable. The evidence from the local tools is sufficient to support the local suspicion of content editing, and there is no concrete unresolved issue that could affect the judgm…
```

**C 组专家证据摘要**
```json
[
 {
  "evidence_id": "E-8f35ff150c",
  "source": "pim_expert",
  "tool": "pim",
  "status": "measured",
  "raw_metric": null,
  "strength": 0.0243,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.9764705896377563,
   "anomaly_peak_normalized_1000": [
    972,
    949
   ],
   "high_response_fraction": 0.024283409118652344
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     429,
     306,
     575,
     475
    ],
    "sources": [
     "pim"
    ],
    "mean_response": 0.677007,
    "reliability": null,
    "area_fraction": 0.009435,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c2",
    "bbox": [
     128,
     370,
     264,
     469
    ],
    "sources": [
     "pim"
    ],
    "mean_response": 0.623102,
    "reliability": null,
    "area_fraction": 0.009509,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 },
 {
  "evidence_id": "E-88988c98bc",
  "source": "trufor_expert",
  "tool": "trufor",
  "status": "measured",
  "raw_metric": 0.211231,
  "strength": 0.2112,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.995540201663971,
   "anomaly_peak_normalized_1000": [
    963,
    865
   ],
   "high_response_fraction": 0.06108283996582031,
   "confidence_mean": 0.9200042226995251,
   "low_confidence_fraction": 0.04791069030761719
  },
  "top_candidates": [
   {
    "candidate_id": "c4",
    "bbox": [
     731,
     114,
     983,
     593
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.680705,
    "reliability": 0.415422,
    "area_fraction": 0.054631,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c3",
    "bbox": [
     945,
     854,
     1000,
     991
    ],
    "sources": [
     "pim",
     "trufor"
    ],
    "mean_response": 0.888823,
    "reliability": 0.656946,
    "area_fraction": 0.006004,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 }
]
```

### `eb_gen_026_bird__edited`
- 重点原因：减少 PIM 复核是否导致新误判/漏检（edited）
- 真值：总体/局部 = `Fake/Tampered`；§14.148 PIM 必要性=`B`（TruFor 图级 0.3771 低；c1 [63,0,1000,823] 响应 0.7438（接近但未达 .75）、可靠性 0.4143（低）、覆盖大 33.5% 定位不清；c2 水印 0.8145/0.6352 强但可见水印解释。PIM 请求 c1 复核高响应低可靠/大区域候选有合理价值；但低图级分+水印可解释也允许结束 Uncertain/Not，故 B。）；首调分诊=`borderline_local_doubt`（suboptimal_borderline）。
- **A**：最终 `Fake/Uncertain`（总体✓=True，局部✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/6；首次 finish 前 `—`；首次正式裁决 `Fake/Uncertain`；LAST CHECK：`coverage_review×1; closing_consistency×1`。
- **B**：最终 `Fake/Not tampered`（总体✓=True，局部✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/6；首次 finish 前 `probe→trufor→pim`；首次正式裁决 `Fake/Not tampered`；LAST CHECK：`R1@t5 纯重写(candidate_exclusion)`。
- **C**：最终 `Fake/Uncertain`（总体✓=True，局部✓=False，both✓=False）；调用顺序 `probe→trufor→pim`；首调 `probe`；专家调用/模型轮次 3/6；首次 finish 前 `probe→trufor→pim`；首次正式裁决 `Fake/Tampered`；LAST CHECK：`R1@t5 纯重写(local_closing)`。
- **C 首轮 planning 字段**：Suspected Region=`[0, 0, 1000, 1000] — the entire image, as the anomaly is global and involves the central subject (the bird) and its unnatural integration into the underwater scene.`（bbox）；Suspected Anomalies=`The bird-like creature is anatomically and ecologically implausible for an underwater setting. Its edges are unnaturally sharp and clean against the background, lacking the expected water distortion or blending. The watermark and logo suggest AI generation or…`（concrete）；一致性=`concrete_anomaly_with_full_frame_region`；首调理由/动作=`consistent`。
- **B 首轮 planning 字段**：Suspected Region=`none`；Suspected Anomalies=`鸟的形态与真实水下生物不符，颜色过于饱和且缺乏自然的水下散射效果。鸟的轮廓与背景珊瑚之间存在轻微的边缘融合现象，但无明显添加或删除的痕迹。`；一致性=`no_anomaly_region_none`；首调理由/动作=`consistent`。

**C 组首调原始输出（第1位专家调用轮）**
```text
<planning> Visual Observation: The image depicts a bright yellow bird-like creature with feathered wings and tail, seemingly flying underwater over a coral reef. The background shows typical underwater scenery with coral formations, blue water, and some small fish. The bird’s form is highly stylized and unnatural for an underwater environment, with smooth, almost painted textures and no visible water distortion or refraction around its body. A faint watermark “Adobe Stock” is visible across the bird’s body, and a “Imagen” logo is present in the bottom-right corner. The lighting and color saturation are highly saturated and uniform, lacking natural underwater gradients or particulate scattering. Suspected Anomalies: The bird-like creature is anatomically and ecologically implausible for an underwater setting. Its edges are unnaturally sharp and clean against the background, lacking the expected water distortion or blending. The watermark and logo suggest AI generation or stock image origin. The overall composition and texture appear overly smooth and synthetic. Suspected Region: [0, 0, 1000, 1000] — the entire image, as the anomaly is global and involves the central subject (the bird) and its unnatural integration into the underwater scene. Tool Target & Hypothesis: Call PROBE to assess the whole-image origin, as the image exhibits global semantic and texture anomalies suggesting AI generation or heavy editing. The bird’s presence in an underwater environment is a strong indicator of generative or synthetic content. </planning> <call_probe></call_probe>
```

**C 组首次 finish 原始输出（调查停止理由）**
```text
<reasoning> PROBE returned a high raw score of 0.9841 (band [0.8,1.0]), which “greatly strengthens” whole-image AI-generation suspicion and can support overall Fake. The image contains visible watermarks (“Adobe Stock” and “Imagen”) and an implausible subject (a bird-like creature underwater), which align with AI-generated content. This evidence is sufficient to support overall Fake. Local content editing is also investigated. TruFor returned a candidate c1 with a mean response of 0.744 (medium response) and reliability of 0.414 (medium) in the bird’s region. PIM returned a candidate c2 with a mean response of 0.806 (strong response) in a different region (right-bottom corner), which overlaps with TruFor’s c2 (mean response 0.815, reliability 0.635, strong candidate). The overlap region [946, 856, 992, 991] has high response from both tools, and the original image shows a watermark and logo in that region. The watermark and logo are visible structures that can explain the high response in that region, so c2 is marked as 可解释 (explainable by a visible watermark/logo). The bird’s region (c1) is not explainable by any visible structure, and the anomaly map shows a strong response there. The original image shows a stylized, unnatural bird with smooth textures and no water distortion, which is inconsistent with the underwater environment. The anomaly map shows a strong response in the bird’s region, suggesting local content editing or AI generation. The only unresolved issue is whether the bird’s form is a result of local editing (e.g., repainting or replacement) or if it is part of the AI generation process. Since PROBE already supports overall Fake, and the bird’s form is the primary anomaly, local editing is not yet confirmed. However, the investigation must continue to determine if local editing occurred, as AI-generated images may also contain local edits. The next step is to call PIM to investigate the bird’s region further, as TruFor’s response is strong but reliability is medium. PIM can provide a second opinion on the anomaly and help localize the edit if it exists. The bird’s form is the primary anomaly, and PIM can help confirm whether it is a result of local editing or AI generation. The budget allows for one more expert call, and PIM is the most appropriate tool to investigate local content editing. Therefore, I will call PIM to investigate the bird’s region. </reasoning> <finish_investigation> Overall truth: PROBE returned a high raw score of 0.9841 (band [0.8,1.0]), which “greatly strengthens” whole-image AI-generation suspicion and can support overall Fake. The image contains visible watermarks (“Adobe Stock” and “Imagen”) and an implausible subject (a bird-like creature underwater), which align with AI-generated content. This evidence is s…
```

**C 组后续调用依据（各 expert_call 的 Tool Target & Hypothesis；原文见 cases.json）**
- turn 2 tool=`trufor` context=investigation outcome=measured：<reasoning> PROBE returned a high raw score of 0.9841, falling in the [0.8,1.0] band, which “greatly strengthens” whole-image AI-generation suspicion and can support overall Fake. This score is uncalibrated and not a probability, but its high value strongly indicates AI generation. The image contains visible watermarks (“Adobe Stock” and “Imagen”) and an implausible subject (a bird-like creature underwater), which align with AI-generated content. No local manipulation tool has been called yet, b…
- turn 3 tool=`pim` context=investigation outcome=measured：Call PIM to investigate the bird’s region further, as TruFor’s response is strong but reliability is medium. PIM can provide a second opinion on the anomaly and help localize the edit if it exists. The bird’s form is the primary anomaly, and PIM can help confirm whether it is a result of local editing or AI generation.

**C 组 PIM 调用理由（逐次）**
- turn 3 timing=proactive_before_first_formal context=investigation；Suspected Region=`[63, 0, 1000, 823] — the region where the bird-like creature is located, as identified by TruFor’s candidate c1.`；Hypothesis=Call PIM to investigate the bird’s region further, as TruFor’s response is strong but reliability is medium. PIM can provide a second opinion on the anomaly and help localize the edit if it exists. The bird’s form is the primary anomaly, and PIM can help confirm whether it is a result of local editing or AI generation.

**C 组 LAST CHECK 反馈（截断；完整见 cases.json）**
- round 0 turn 5 mode=final types=['local_closing'] allowed_tools=[]：[System: LAST CHECK（正式裁决纯重写）：当前留在正式裁决阶段，只要求依据已有证据重新提交一个合法 <verdict>。请修正以下复核问题；不得编造未执行的测量。 局部结案复核：局部 Tampered 所引用候选的预计算 strong_candidate 均为 false。强候选只是证据强度标记，不直接决定标签：TruFor 强档要求自有区域响应≥0.75 且同区可靠性≥0.60；PIM 强响应要求自有区域响应≥0.90（PIM 无可靠性图，高响应不等同于高可靠性）。若保留 Tampered，请逐项引用候选的响应、可靠性、strong_candidate 与 strength_basis，并说明除该非强候选外还有哪些有效证据（原图具体结构、同区或其他专家响应等）足以支持局部编辑；若没有足够证据，请改为 Uncertain 或 Not tampered。没有找到自然结构解释本身不能把弱证据升级为强证据。 当前为正式裁决纯重写轮，不能补测。请仅依据已有证据重新提交合法 <verdict>，按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id，并说明候选的 strong_candidate/strength_basis 与除该候选外仍有哪些有效证据足以支持 Tampered；不采纳则说明原图中哪个具体结构能解释该候选，或将局部改为 Uncertain（证据不足/疑点未解）或 Not tampered（已排除）。不得把已测工具写成未调用，也不得编造未执行的测量。最终结论仍由你决定。 ]

**C 组最终正式裁决原文（截断；完整见 cases.json）**
```text
<reasoning> PROBE returned a high raw score of 0.9841 (band [0.8,1.0]), which “greatly strengthens” whole-image AI-generation suspicion and can support overall Fake. The image contains visible watermarks (“Adobe Stock” and “Imagen”) and an implausible subject (a bird-like creature underwater), which align with AI-generated content. This evidence is sufficient to support overall Fake. Local content editing: TruFor returned a candidate c1 with a mean response of 0.744 (medium response) and reliability of 0.414 (medium) in the bird’s region. PIM returned a candidate c2 with a mean response of 0.806 (strong response) in a different region (right-bottom corner), which overlaps with TruFor’s c2 (mean response 0.815, reliability 0.635, strong candidate). The overlap region [946, 856, 992, 991] has high response from both tools, and the original image shows a watermark and logo in that region. The watermark and logo are visible structures that can explain the high response in that region, so c2 is marked as 可解释 (explainable by a visible watermark/logo). The bird’s region (c1) is not explainable by any visible structure, and the anomaly map shows a strong response there. The original image shows a stylized, unnatural bird with smooth textures and no water distortion, which is inconsistent with the underwater environment. The anomaly map shows a strong response in the bird’s region, suggesting local content editing or AI generation. The only unresolved issue is whether the bird’s form is a result of local editing (e.g., repainting or replacement) or if it is part of the AI generation process. Since PROBE already supports overall Fake, and the bird’s form is the primary anomaly, local editing is not yet confirmed. However, the investigation must continue to determine if local editing occurred, as AI-generated images may also contain local edits. The next step is to call PIM to investigate the bird’s region further, as TruFor’s response is strong but reliability is medium. PIM can provide a second opinion on the anomaly and help localize the edit if it exists. The bird’s form is the primary anomaly, and PIM can help confirm whether it is a result of local editing or AI generation. The budget allows for one more expert call, and PIM is the most appropriate tool to investigate local content editing. Therefore, I will call PIM to investigate the bird’s region. </reasoning> <verdict> {"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "图像整体为AI生成，局部编辑区域为鸟形生物，其形态与水下环境不相符，且工具检测到高异常响应。但局部候选c1的strong_candidate为false，且无其他有效证据足以支持局部编辑，因此局部编辑状态为Uncertain。"} </verdict>
```

**C 组专家证据摘要**
```json
[
 {
  "evidence_id": "E-3a5673b636",
  "source": "probe_dino_expert",
  "tool": "probe",
  "status": "measured",
  "raw_metric": 0.984098,
  "strength": 0.9841,
  "support": "AI-generated",
  "map_stats": null,
  "top_candidates": []
 },
 {
  "evidence_id": "E-faf20b8e0c",
  "source": "trufor_expert",
  "tool": "trufor",
  "status": "measured",
  "raw_metric": 0.377142,
  "strength": 0.3771,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.9714274406433105,
   "anomaly_peak_normalized_1000": [
    978,
    935
   ],
   "high_response_fraction": 0.3542633056640625,
   "confidence_mean": 0.6974988184319244,
   "low_confidence_fraction": 0.2572956085205078
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     63,
     0,
     1000,
     823
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.743842,
    "reliability": 0.414349,
    "area_fraction": 0.335129,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c2",
    "bbox": [
     944,
     854,
     1000,
     991
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.814541,
    "reliability": 0.63522,
    "area_fraction": 0.00631,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 },
 {
  "evidence_id": "E-917cc47296",
  "source": "pim_expert",
  "tool": "pim",
  "status": "measured",
  "raw_metric": null,
  "strength": 0.0054,
  "support": "Uncertain",
  "map_stats": {
   "anomaly_peak": 0.9725490212440491,
   "anomaly_peak_normalized_1000": [
    973,
    948
   ],
   "high_response_fraction": 0.0054492950439453125
  },
  "top_candidates": [
   {
    "candidate_id": "c1",
    "bbox": [
     63,
     0,
     1000,
     823
    ],
    "sources": [
     "trufor"
    ],
    "mean_response": 0.743842,
    "reliability": 0.414349,
    "area_fraction": 0.335129,
    "strong_candidate": null,
    "strength_basis": null
   },
   {
    "candidate_id": "c2",
    "bbox": [
     944,
     854,
     1000,
     991
    ],
    "sources": [
     "pim",
     "trufor"
    ],
    "mean_response": 0.814541,
    "reliability": 0.63492,
    "area_fraction": 0.006342,
    "strong_candidate": null,
    "strength_basis": null
   }
  ]
 }
]
```

## 10. 综合判断（以调查合理性和判断质量为主）
### 10.1 首调与规划字段
- 首调分布 B={'probe': 15, 'trufor': 1, 'pim': 0, None: 0} → C={'probe': 11, 'trufor': 2, 'pim': 3, None: 0}。§14.148 明确局部疑点4张中局部专家首调 B 1/4 → C 3/4（C 未局部首调：['genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95']）。具体异常却 Suspected Region=none 的样本 B 8/16 → C 0/16；C 另有具体异常但填写整图 [0,0,1000,1000] 的样本 ['autosplice__55762__edited', 'eb_gen_026_bird__edited']。首调理由与动作不一致 B [] → C []；首调理由状态 B={'consistent': 16}，C={'consistent': 16}。

### 10.2 继续/停止与 PIM 价值
- 最终单/双/三专家：A 1/11/4，B 0/0/16，C 1/4/11。首次 finish 在第1/2位专家后：B 5/0 → C 10/3。其中 C 在第1位专家后首次 finish 的 10 张中有 9 张被 LAST CHECK 返回调查（未被返回：['columbia__canonxt_kodakdcs330_sub_19__edited']）。首裁前≥2专家样本 B 11/16 → C 6/16；首裁前两维均已测 B 11/16 → C 3/16。调查主动补测 B 22 → C 9 次；LAST CHECK 后补测 B 10 → C 17 次；LAST CHECK 返回调查 B 6 次/5 样本 → C 12 次/9 样本。
- PIM：B 16/16，C 14/16；主动 PIM 样本（首次 LAST CHECK 返回前）B 11/16 → C 6/16，被动 PIM 样本 B 5/16 → C 8/16。A/B/C/D 类 C 调用分别为 5/5、5/5、4/5、0/1（B 分别 5/5、5/5、5/5、1/1）。即：D 类由 1→0、C 类由 5→4（各减少 1），A 类保持 5/5；但 B 类仍 5/5，总 PIM 仍 14/16，被动 PIM 样本反而上升。实际 A 类 C 未调用样本：无。

### 10.3 判断质量与成本变化
- 总体：B→C 总体判对 13→14/16，真图 FP 1→0/4，总体弃权 2→2/16。局部：局部正确 8→6/16，局部 Tampered 检出 4→2/8，未编辑局部 FP 1→2/8，编辑/未编辑局部弃权 2/3 → 4/2，both 7→6/16，mask-bbox IoU 0.3097→0.1288，mask-pixel IoU 0.2512→0.1014。
- B→C 裁决或正确性变化样本：
  - `columbia__canonxt_kodakdcs330_sub_19__edited`（GT Fake/Tampered）：`Uncertain/Tampered`[总✓=False,局✓=True] → `Fake/Tampered`[总✓=True,局✓=True]；调用 `trufor→probe→pim` → `trufor`。
  - `autosplice__44747__edited`（GT Fake/Tampered）：`Fake/Tampered`[总✓=True,局✓=True] → `Fake/Uncertain`[总✓=True,局✓=False]；调用 `probe→trufor→pim` → `probe→trufor→pim`。
  - `eb_gen_024_cat__edited`（GT Fake/Tampered）：`Fake/Tampered`[总✓=True,局✓=True] → `Fake/Not tampered`[总✓=True,局✓=False]；调用 `probe→trufor→pim` → `pim→trufor→probe`。
  - `eb_gen_026_bird__original`（GT Fake/Not tampered）：`Fake/Uncertain`[总✓=True,局✓=False] → `Fake/Tampered`[总✓=True,局✓=False]；调用 `probe→trufor→pim` → `pim→trufor`。
  - `eb_gen_026_bird__edited`（GT Fake/Tampered）：`Fake/Not tampered`[总✓=True,局✓=False] → `Fake/Uncertain`[总✓=True,局✓=False]；调用 `probe→trufor→pim` → `probe→trufor→pim`。
  - `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`（GT Real/Not tampered）：`Fake/Tampered`[总✓=False,局✓=False] → `Uncertain/Uncertain`[总✓=False,局✓=False]；调用 `probe→trufor→pim` → `probe→trufor→pim`。
  - `genimage__SD15__836_sdv5_00039__q95`（GT Fake/Not tampered）：`Fake/Uncertain`[总✓=True,局✓=False] → `Fake/Tampered`[总✓=True,局✓=False]；调用 `probe→trufor→pim` → `probe→trufor→pim`。
  - `eb_gen_110_gecko__edited`（GT Fake/Tampered）：`Fake/Uncertain`[总✓=True,局✓=False] → `Fake/Not tampered`[总✓=True,局✓=False]；调用 `probe→trufor→pim` → `probe→trufor→pim`。
  - `autosplice__51724__edited`（GT Fake/Tampered）：`Fake/Not tampered`[总✓=True,局✓=False] → `Fake/Uncertain`[总✓=True,局✓=False]；调用 `probe→trufor→pim` → `probe→trufor→pim`。
- 最终标签冲突/校验失败：B 1/1 → C 0/0/16；synthesis 完成 15→16/16。
- 成本：专家调用 48→42，模型轮次 110→112，输入 token 2290174→2204613，输出 token 56754→45778，端到端均值 212.5089→183.7538s，P95 290.7022→290.9s，调查均值 200.7652→171.1548s，synthesis均值 11.6393→12.4913s；格式重试 4→0，截断 4→0，预算耗尽 0/16。
- 文字-动作一致性：严格矛盾（称某专家无需调用却调用该专家，或 finish 文本称仍需调用）B 2 次（['columbia__canonxt_kodakdcs330_sub_19__edited', 'autosplice__51724__edited']）→ C 0 次（[]）；planning 目标名与实际调用不一致 B 0 → C 1（['mnw__Real__DIV2K_valid_HR__0824__q95']）。

### 10.4 总体评价与边界
- **首调与规划字段：明显改善。** 首调由 15/1/0（probe/trufor/pim）变为 11/2/3；§14.148 明确局部疑点4张局部专家首调 1/4→3/4（仍漏 3aac，模型首轮写为无明显异常）；具体异常却 Suspected Region=none 由 8/16 降至 0/16，首调理由与动作一致 16/16；代价是 2 张填了整图 [0,0,1000,1000]（55762、026 edited）。
- **继续/停止与 PIM：部分改善但未达目标。** 最终三专家 16→11、单/双专家 0/0→1/4、专家调用 48→42、PIM 总调用 16→14；D 类 1→0、C 类 5→4、A 类保留 5/5，说明 STOP 指引开始减少极低价值/能力不匹配的 PIM。但首裁前两维均已测 11→3、首裁前≥2专家 11→6、调查阶段主动补测 22→9，而 LAST CHECK 返回调查 6→12 次、LAST CHECK 后补测 10→17 次：模型更容易在仅测 probe 后提前 finish（首轮 finish 在1位专家后 5→10，其中 9/10 被 LAST CHECK 拉回），因此“主动停止”并非真正证据充分，而是把调查推给了 LAST CHECK；B 类（合理可结束）仍 5/5 调 PIM，总 PIM 仍 14/16。
- **判断质量：总体持平略升但局部明显退化。** 总体 13→14（columbia sub19 修正为 Fake/Tampered），真图 FP 1→0（3aac 由 Fake 变 Uncertain，仍非正确），最终标签冲突/校验失败 1/1→0/0，synthesis 15→16，格式重试/截断 4/4→0/0。但局部正确 8→6、局部 Tampered 检出 4→2、局部 FP 1→2、both 7→6、bbox/pixel IoU .3097/.2512→.1288/.1014。变化集中在：44747 同调三位且 TruFor/PIM 同区强响应却由 Tampered→Uncertain；024 edited 首调 PIM 后由 Tampered→Not tampered；026 original 新增局部 Tampered 误报；55762 改善/保持、columbia 单 TruFor 保持正确。强局部证据最终采纳、PROBE 与局部证据关系、PIM 返回后证据解释本轮按要求未修改，因此这些退化不能仅归因于首调策略，需在下一阶段处理。
- **结论：不建议直接扩剩余44或合并 main。** 新提示在首调合理性、字段一致性、严格文字-动作矛盾消除和最终标签稳定性上有明确收益，并在 PIM 必要性 C/D 上各减少 1 张且保留 A 类 5/5；但决策收益被局部质量回退和“早 finish→LAST CHECK 拉回”的被动补测上升抵消，且 PIM B 类未减少、总调用率仍 87.5%。下一步应基于本批 16 图先处理强局部证据采纳/PROBE-局部关系/PIM 返回解释，并细化“无有效测量时能否停止”的个案理由与 LAST CHECK 压力来源，再做扩量评估。
- **范围与交付：**本轮仅调整调查阶段首调/继续停止/状态投递/动作一致性提示与测试；保留调查-裁决分离、专家模型/阈值/缓存、控制器权限与工具去重、LAST CHECK 触发、候选区域提取、最终标签一致性校验、正式裁决证据采纳策略、快判/独立 synthesis/推理参数。逐图完整原始 MLLM 输出、LAST CHECK 反馈、专家证据摘要：`analysis/cases.json`；逐图字段：`analysis/per_image_16.json`、`analysis/per_image_16.csv`；修改前后提示原文：`analysis/prompts/`；提示统计：`analysis/prompt_comparison.json`。
