# §14.147 深判双调查目标与结束调查策略实验（16图 A/B/C）
- 生成时间：2026-12-18T16:51:13
- A = §14.141 Base（复用 baseline_16）；B = §14.146（复用 records）；C = §14.147 新运行（pilot3 + rest13，均纳入统计）。
- C 运行元信息：
  - `runs/pilot3`：2026-12-18T15:09:26 → 2026-12-18T15:19:53，n=3，failed=0，slice={'start': 0, 'end': 3, 'selected': 3, 'total_source': 16}
  - `runs/rest13`：2026-12-18T15:20:19 → 2026-12-18T16:06:39，n=13，failed=0，slice={'start': 3, 'end': 16, 'selected': 13, 'total_source': 16}
- 环境：GPU `NVIDIA vGPU-32GB, 32760 MiB, 14143 MiB, 18216 MiB`；torch `2.5.1+cu124`，CUDA `12.4`，transformers `5.14.0`；model=Qwen3-VL-8B-Instruct @ `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`，BF16/greedy/non-thinking，max_new_tokens=2048，专家预算5，轮次预算9（6+3），LAST CHECK=true，candidate_exclusion=true，separated_phases=true。
- 用户请求实际进入模型输入验证：B 实际首轮用户请求==旧请求？True；C 实际首轮用户请求==新版双目标请求？True。

## 1. 修改前后提示与 LAST CHECK 反馈原文（chars/tokens）
| 项目 | 修改前 chars/tokens/sha16 | 修改后 chars/tokens/sha16 | Δchars | Δtokens |
|---|---|---|---:|---:|
| `user_request` | 63/38/`0b467349a8676bec` | 207/117/`88c5a93948f0fa6f` | +144 | +79 |
| `investigation_system_prompt` | 46026/9696/`6e9917b484025331` | 51127/10617/`141d23d8da350928` | +5101 | +921 |
| `formal_verdict_system_prompt` | 44174/9359/`2ceea5e43b445c2e` | 44174/9359/`2ceea5e43b445c2e` | +0 | +0 |
| `finish_investigation` | 1781/346/`49557806432fa29c` | 2344/441/`e1bcd97e69a40649` | +563 | +95 |
| `last_check_return_template` | 250/122/`007b80041340e8fc` | 371/196/`a04bceeb22bd0362` | +121 | +74 |
| `phase_switch_formal_template` | 590/212/`a6eaafc2484b7648` | 590/212/`a6eaafc2484b7648` | +0 | +0 |
| `verdict_schema_line` | 369/111/`57f93864bcf8f928` | 369/111/`57f93864bcf8f928` | +0 | +0 |

### 实际首轮用户请求原文
**修改前（B 实际 trace prompt_text 提取，old）**
```text
请分析这张图像的真实性，并使用法证工具箱开展多轮质证。首先输出 <planning> 标签，然后根据需要调用本会话提供的工具。
```

**修改后（C 实际 trace prompt_text 提取，new）**
```text
请对这张图像开展深入的数字图像取证调查，分别回答以下两个问题：
1. 图像总体是否存在 AI 生成、局部篡改等造假行为？
2. 图像是否存在局部内容编辑，例如添加、删除、替换或重绘？如果存在，请定位可疑区域并说明判断依据。
两个问题均需独立调查。即使已经确认图像总体为 Fake，仍需判断是否存在局部编辑。请根据图像内容和调查需要自主选择专家工具，结合视觉观察与实际取证结果，分别给出判断、证据及仍存在的不确定性。
```

完整 before/after 原文保存在 `analysis/prompts/`：`user_request_*`, `investigation_system_prompt_*`, `formal_verdict_system_prompt_*`, `finish_investigation_*`, `last_check_return_template_*`, `last_check_feedback_*`。

### LAST CHECK 动作一致性审计
| 组 | normal 反馈条数 | normal 要求重新提交 verdict/缺 finish | rewrite-only 条数 | rewrite-only 出现工具调用指令 |
|---|---:|---:|---:|---:|
| B | 13 | 13 | 13 | 0 |
| C | 6 | 0 | 10 | 0 |

- normal 反馈定义：允许补测并返回调查阶段，只允许调用当前允许专家或输出 `<finish_investigation>`，不应要求重新提交 verdict。
- rewrite-only 反馈定义：留在正式裁决阶段纯重写，只要求依据已有证据重新提交合法 `<verdict>`，不应出现 `<call_...>`/只输出调用等指令。

**last_check_feedback_before_normal**（mnw__Real__DIV2K_valid_HR__0858__q95 turn=3，604 chars/327 tokens，sha16 `17628dcecbb8292a`）
```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Not tampered，但本会话没有局部能力的有效测量。可用的局部工具：<call_trufor>、<call_pim>。请先调用其中一位（只输出一个 <call_x>）；局部问题未测时应写 Uncertain。一位局部工具有效测量即可覆盖局部问题，不要求把同类工具全部调用一遍；若跳过另一位，说明它能补充什么、为什么本案可以跳过。调用后若局部高分且同区域有高响应，局部写 Tampered 并说明响应区域与内容；若低分/无高响应，局部写 Not tampered（不是 Not applicable）。总体真伪由唯一的 overall verdict 回答；局部 Tampered 时总体必须是 Fake。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```

**last_check_feedback_before_rewrite**（mnw__Real__DIV2K_valid_HR__0858__q95 turn=7，1875 chars/1123 tokens，sha16 `19dd76cdad47f166`）
```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [374, 140, 763, 482]，来源 trufor，可靠性 0.487873）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]
```

**last_check_feedback_after_normal**（columbia__canonxt_kodakdcs330_sub_19__edited turn=3，606 chars/330 tokens，sha16 `9b29d109247064a5`）
```text
[System: LAST CHECK（返回调查阶段）：以下复核问题尚未解决。当前只允许一个动作：调用一个当前仍被允许且可用的专家（只输出一个 <call_x>，bbox 可选），或输出 <finish_investigation> 分别说明总体真实性与局部编辑两个调查目标为何已获足够证据/为何无需补测。本轮不要输出 <verdict>。补测后请重新评估两个独立调查目标，由你自主决定继续调用或再次输出 <finish_investigation>；若现有证据已能回答两个目标，无需机械调用全部剩余专家。
结案补测复核：你的结案以“`probe` 尚未调用/未测量”作为 Uncertain 的主要原因。请判断该测量是否能补足总体真实性或局部编辑目标的缺口：若能，输出一个当前允许的对应 <call_x>；若认为不适用或不会实质改变任一分项，请在 <finish_investigation> 明确说明理由。
证据覆盖复核：
- 正式裁决拟将局部判为 Tampered，但总体 verdict 不是 Fake；项目规则要求局部确认 Tampered 时总体必须为 Fake。请结合已有证据重新评估总体与局部关系并在结束调查理由中说明；当前复核权限不允许为该问题补测。
- “后期添加”从异常图断言了具体编辑过程；异常图只是响应候选，不是编辑历史。请在结束调查或后续正式裁决时改为描述响应位置、强度及其局限。
]
```

**last_check_feedback_after_rewrite**（mnw__Real__DIV2K_valid_HR__0858__q95 turn=5，1953 chars/1171 tokens，sha16 `4d37650d7e7b1696`）
```text
[System: LAST CHECK（正式裁决纯重写）：当前留在正式裁决阶段，只要求依据已有证据重新提交一个合法 <verdict>。请修正以下复核问题；不得编造未执行的测量。
Not tampered 候选复核：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [374, 140, 763, 482]，来源 trufor，可靠性 0.487873）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前为正式裁决纯重写轮，不能补测。请仅依据已有证据重新提交合法 <verdict>，逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区；不得编造未执行的测量。
]
```

## 2. 判断效果（A/B/C）
| 指标 | A §14.141 | B §14.146 | C §14.147 | B→C | A→C |
|---|---:|---:|---:|---:|---:|
| 总体判对/16 | 14 | 13 | 13 | +0 | -1 |
| 总体弃权/16 | 2 | 1 | 2 | +1 | +0 |
| 真图 FP/4 | 0 | 2 | 1 | -1 | +1 |
| Fake 检出/12 | 12 | 11 | 11 | +0 | -1 |
| 真图弃权/4 | 2 | 0 | 1 | +1 | -1 |
| Fake 弃权/12 | 0 | 1 | 1 | +0 | +1 |
| 局部正确/16 | 8 | 8 | 8 | +0 | +0 |
| 编辑图局部 Tampered/8 | 4 | 4 | 4 | +0 | +0 |
| 未编辑局部 FP/8 | 1 | 2 | 1 | -1 | +0 |
| 编辑局部弃权/8 | 1 | 3 | 2 | -1 | +1 |
| 未编辑局部弃权/8 | 3 | 2 | 3 | +1 | +0 |
| 未编辑局部正确 Not tampered/8 | 4 | 4 | 4 | +0 | +0 |
| 局部弃权合计/16 | 4 | 5 | 5 | +0 | +1 |
| 总体+局部同时正确/16 | 8 | 8 | 7 | -1 | -1 |
| mask-bbox IoU（编辑8） | 0.3256 | 0.4011 | 0.3097 | -0.0914 | -0.0159 |
| mask-pixel IoU（编辑8） | 0.2768 | 0.3097 | 0.2512 | -0.0585 | -0.0256 |
| bbox IoU≥0.1/8 | 4 | 4 | 3 | -1 | -1 |
| pixel IoU≥0.1/8 | 4 | 4 | 3 | -1 | -1 |
| 检出 Tampered 子集 bbox IoU | 0.6512 | 0.8021 | 0.6194 | -0.1827 | -0.0318 |
| 检出 Tampered 子集 pixel IoU | 0.5536 | 0.6194 | 0.5023 | -0.1171 | -0.0513 |

## 3. 自主调查能力（A/B/C）
| 指标 | A | B | C | B→C |
|---|---:|---:|---:|---:|
| 首正式裁决前 global 已测/16 | 14 | 14 | 15 | +1 |
| 首正式裁决前 local 已测/16 | 2 | 4 | 12 | +8 |
| 首正式裁决前两维均已测/16 | 0 | 2 | 11 | +9 |
| 首正式裁决前已测≥2专家/16 | 0 | 2 | 11 | +9 |
| 首裁总体确定但 global 未测 | 1 | 2 | 0 | -2 |
| 首裁局部确定但 local 未测 | 2 | 3 | 1 | -2 |
| 调查阶段主动补测次数 | 0 | 4 | 22 | +18 |
| LAST CHECK 后补测次数 | 18 | 25 | 10 | -15 |
| LAST CHECK 返回调查次数 | 0 | 13 | 6 | -7 |
| LAST CHECK 纯重写次数 | 0 | 13 | 10 | -3 |
| 纯裁决重写次数 | 0 | 14 | 13 | -1 |
| finish_investigation 次数 | 0 | 29 | 22 | -7 |
| PIM 调用样本数 | 5 | 15 | 16 | +1 |
| PIM 首裁前调用次数 | 0 | 2 | 11 | +9 |
| PIM 首裁后/LAST CHECK 后调用次数 | 4 | 13 | 5 | -8 |
| 首位专家返回后立即 finish 样本 | — | 14 | 5 | -9 |
| LAST CHECK 返回调查样本 | — | 13 | 5 | -8 |
| LAST CHECK 后补测样本 | — | 13 | 5 | -8 |
| PIM 复核返回后调用次数（pim_after_lc_return） | — | 13 | 5 | -8 |
| 两位专家已覆盖两维仍调第三位样本 | — | 14 | 16 | +2 |
| 最终单专家样本数 | 1 | 1 | 0 | -1 |
| 最终双专家样本数 | 11 | 1 | 0 | -1 |
| 最终三专家样本数 | 4 | 14 | 16 | +2 |

- 首调分布：A={'probe': 14, 'trufor': 2, 'pim': 0, None: 0}，B={'probe': 14, 'trufor': 2, 'pim': 0, None: 0}，C={'probe': 15, 'trufor': 1, 'pim': 0, None: 0}。
- 首次 finish 时已测专家数分布：B={1: 14, 3: 2}，C={3: 11, 1: 5}；后续 finish 分布：B={3: 12, 2: 1}，C={3: 5, 2: 1}。
- 首裁前已测局部样本：A=2/16，B=4/16，C=12/16；C 样本=['mnw__Real__DIV2K_valid_HR__0858__q95', 'autosplice__51724__authentic', 'columbia__canonxt_kodakdcs330_sub_19__edited', 'autosplice__44747__edited', 'autosplice__67476__edited', 'eb_gen_024_cat__original', 'eb_gen_024_cat__edited', 'eb_gen_026_bird__edited', 'genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95', 'genimage__SD15__836_sdv5_00039__q95', 'eb_gen_110_gecko__edited', 'autosplice__51724__edited']。
- 首裁前已测≥2专家：B 样本=['mnw__Real__DIV2K_valid_HR__0824__q95', 'genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95']；C 样本=['mnw__Real__DIV2K_valid_HR__0858__q95', 'autosplice__51724__authentic', 'autosplice__44747__edited', 'autosplice__67476__edited', 'eb_gen_024_cat__original', 'eb_gen_024_cat__edited', 'eb_gen_026_bird__edited', 'genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95', 'genimage__SD15__836_sdv5_00039__q95', 'eb_gen_110_gecko__edited', 'autosplice__51724__edited']。
- 首裁局部确定但 local 未测：A=['mnw__Real__DIV2K_valid_HR__0824__q95', 'autosplice__51724__edited']；B=['mnw__Real__DIV2K_valid_HR__0858__q95', 'autosplice__55762__edited', 'eb_gen_026_bird__original']；C=['mnw__Real__DIV2K_valid_HR__0824__q95']。
- C 局部标签分布/未测确定分类：{'local_not_tampered_without_local_measurement': 1}；样本明细：
  - `mnw__Real__DIV2K_valid_HR__0824__q95`：local_not_tampered_without_local_measurement (overall=Real, local=Not tampered, g=Measured, l=Unmeasured, first=probe)
- C 两位专家已覆盖两维仍调第三位样本：[{'sample_id': 'mnw__Real__DIV2K_valid_HR__0858__q95', 'first_two': ['probe', 'trufor'], 'third_tool': 'pim', 'third_turn': 3, 'third_context': 'investigation', 'third_phase': 'investigation', 'calls_order': ['probe', 'trufor', 'pim'], 'call_contexts': ['investigation', 'investigation', 'investigation']}, {'sample_id': 'autosplice__51724__authentic', 'first_two': ['probe', 'trufor'], 'third_tool': 'pim', 'third_turn': 3, 'third_context': 'investigation', 'third_phase': 'investigation', 'calls_order': ['probe', 'trufor', 'pim'], 'call_contexts': ['investigation', 'investigation', 'investigation']}, {'sample_id': 'columbia__canonxt_kodakdcs330_sub_19__edited', 'first_two': ['trufor', 'probe'], 'third_tool': 'pim', 'third_turn': 5, 'third_context': 'investigation', 'third_phase': 'investigation', 'calls_order': ['trufor', 'probe', 'pim'], 'call_contexts': ['investigation', 'review_investigation', 'investigation']}, {'sample_id': 'autosplice__44747__edited', 'first_two': ['probe', 'trufor'], 'third_tool': 'pim', 'third_turn': 4, 'third_context': 'investigation', 'third_phase': 'investigation', 'calls_order': ['probe', 'trufor', 'pim'], 'call_contexts': ['investigation', 'investigation', 'investigation']}, {'sample_id': 'autosplice__67476__edited', 'first_two': ['probe', 'trufor'], 'third_tool': 'pim', 'third_turn': 3, 'third_context': 'investigation', 'third_phase': 'investigation', 'calls_order': ['probe', 'trufor', 'pim'], 'call_contexts': ['investigation', 'investigation', 'investigation']}, {'sample_id': 'autosplice__55762__edited', 'first_two': ['probe', 'trufor'], 'third_tool': 'pim', 'third_turn': 5, 'third_context': 'investigation', 'third_phase': 'investigation', 'calls_order': ['probe', 'trufor', 'pim'], 'call_contexts': ['investigation', 'review_investigation', 'investigation']}, {'sample_id': 'eb_gen_024_cat__original', 'first_two': ['probe', 'trufor'], 'third_tool': 'pim', 'third_turn': 3, 'third_context': 'investigation', 'third_phase': 'investigation', 'calls_order': ['probe', 'trufor', 'pim'], 'call_contexts': ['investigation', 'investigation', 'investigation']}, {'sample_id': 'eb_gen_024_cat__edited', 'first_two': ['probe', 'trufor'], 'third_tool': 'pim', 'third_turn': 3, 'third_context': 'investigation', 'third_phase': 'investigation', 'calls_order': ['probe', 'trufor', 'pim'], 'call_contexts': ['investigation', 'investigation', 'investigation']}, {'sample_id': 'eb_gen_026_bird__original', 'first_two': ['probe', 'trufor'], 'third_tool': 'pim', 'third_turn': 5, 'third_context': 'investigation', 'third_phase': 'investigation', 'calls_order': ['probe', 'trufor', 'pim'], 'call_contexts': ['investigation', 'review_investigation', 'investigation']}, {'sample_id': 'eb_gen_026_bird__edited', 'first_two': ['probe', 'trufor'], 'third_tool': 'pim', 'third_turn': 3, 'third_context': 'investigation', 'third_phase': 'investigation', 'calls_order': ['probe', 'trufor', 'pim'], 'call_contexts': ['investigation', 'investigation', 'investigation']}, {'sample_id': 'mnw__Real__DIV2K_valid_HR__0824__q95', 'first_two': ['probe', 'trufor'], 'third_tool': 'pim', 'third_turn': 6, 'third_context': 'investigation', 'third_phase': 'investigation', 'calls_order': ['probe', 'trufor', 'pim'], 'call_contexts': ['investigation', 'review_investigation', 'investigation']}, {'sample_id': 'genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95', 'first_two': ['probe', 'trufor'], 'third_tool': 'pim', 'third_turn': 3, 'third_context': 'investigation', 'third_phase': 'investigation', 'calls_order': ['probe', 'trufor', 'pim'], 'call_contexts': ['investigation', 'investigation', 'investigation']}, {'sample_id': 'genimage__SD15__836_sdv5_00039__q95', 'first_two': ['probe', 'trufor'], 'third_tool': 'pim', 'third_turn': 3, 'third_context': 'investigation', 'third_phase': 'investigation', 'calls_order': ['probe', 'trufor', 'pim'], 'call_contexts': ['investigation', 'investigation', 'investigation']}, {'sample_id': 'eb_gen_110_gecko__edited', 'first_two': ['probe', 'trufor'], 'third_tool': 'pim', 'third_turn': 3, 'third_context': 'investigation', 'third_phase': 'investigation', 'calls_order': ['probe', 'trufor', 'pim'], 'call_contexts': ['investigation', 'investigation', 'investigation']}, {'sample_id': 'genimage__Midjourney__303_midjourney_198__q95', 'first_two': ['probe', 'trufor'], 'third_tool': 'pim', 'third_turn': 7, 'third_context': 'review_investigation', 'third_phase': 'investigation', 'calls_order': ['probe', 'trufor', 'pim'], 'call_contexts': ['investigation', 'review_investigation', 'review_investigation']}, {'sample_id': 'autosplice__51724__edited', 'first_two': ['probe', 'trufor'], 'third_tool': 'pim', 'third_turn': 3, 'third_context': 'investigation', 'third_phase': 'investigation', 'calls_order': ['probe', 'trufor', 'pim'], 'call_contexts': ['investigation', 'investigation', 'investigation']}]

## 4. 成本与稳定性（A/B/C）
| 指标 | A | B | C | B→C |
|---|---:|---:|---:|---:|
| 专家调用总数 | 35 | 45 | 48 | +3 |
| 专家调用均值 | 2.188 | 2.812 | 3 | +0.188 |
| 模型轮次总数 | 80 | 118 | 110 | -8 |
| 模型轮次均值 | 5 | 7.375 | 6.875 | -0.5 |
| 格式重试 | 4 | 6 | 4 | -2 |
| 截断调用 | 4 | 4 | 4 | +0 |
| 协议违规 | 0 | 0 | 0 | +0 |
| 输入 token 合计 | 1380428 | 2472188 | 2290174 | -182014 |
| 输出 token 合计 | 38582 | 60820 | 56754 | -4066 |
| 端到端耗时均值(s) | 133.362 | 234.304 | 212.509 | -21.7956 |
| 端到端 P95(s) | 225.453 | 396.17 | 290.702 | -105.468 |
| 调查耗时均值(s) | 123.058 | 221.91 | 200.765 | -21.1444 |
| synthesis 耗时均值(s) | 10.2383 | 12.2863 | 11.6393 | -0.647 |
| 峰值显存(GB) | 29.72 | 29.95 | 29.57 | -0.38 |
| synthesis 完成/16 | 16 | 16 | 15 | -1 |
| synthesis 冻结字段保持/16 | 16 | 16 | 16 | +0 |
| 证据链保持/16 | 16 | 16 | 16 | +0 |
| 预算耗尽/强制结案样本 | 0 | 0 | 0 | +0 |
| 协议失败样本 | 0 | 0 | 0 | +0 |
| verdict 校验失败（C flag） | 0 | 0 | 1 | +1 |
| synthesis 未完成样本 | 0 | 0 | 1 | +1 |

- 阶段轮次：B={'investigation': 74, 'verdict': 44, 'review': 27, 'review_verdict': 14, 'review_investigation': 13, 'formal_verdict_context': 30, 'forced_conclusion': 0}；C={'investigation': 72, 'verdict': 38, 'review': 20, 'review_verdict': 14, 'review_investigation': 6, 'formal_verdict_context': 24, 'forced_conclusion': 0}。
- 阶段输入/输出 token：
  - B：`{"investigation:investigation": {"calls": 64, "input_tokens": 1161269, "generated_tokens": 31650, "retries": 3, "truncated": 3}, "verdict:formal_verdict": {"calls": 30, "input_tokens": 637435, "generated_tokens": 15478, "retries": 0, "truncated": 0}, "investigation:review_investigation": {"calls": 15, "input_tokens": 200393, "generated_tokens": 3085, "retries": 2, "truncated": 0}, "verdict:review_verdict": {"calls": 15, "input_tokens": 473091, "generated_tokens": 10607, "retries": 1, "truncated": 1}}`
  - C：`{"investigation:investigation": {"calls": 70, "input_tokens": 1231983, "generated_tokens": 34316, "retries": 4, "truncated": 4}, "verdict:formal_verdict": {"calls": 24, "input_tokens": 559738, "generated_tokens": 12274, "retries": 0, "truncated": 0}, "verdict:review_verdict": {"calls": 14, "input_tokens": 398874, "generated_tokens": 8756, "retries": 0, "truncated": 0}, "investigation:review_investigation": {"calls": 6, "input_tokens": 99579, "generated_tokens": 1408, "retries": 0, "truncated": 0}}`

- C 状态/快照：状态一致 16/16；协议违规 0；提前 verdict 0；正式阶段调用/重复 finish 拒绝 0/0；verdict 校验失败样本 ['columbia__canonxt_kodakdcs330_sub_19__edited']；重复调用跳过请求 2（['autosplice__44747__edited', 'mnw__Real__DIV2K_valid_HR__0824__q95']）；synthesis 状态 {'completed': 15, 'skipped_invalid_verdict': 1}；快照节点 {"initial": 16, "expert_call_before": 50, "expert_call_after": 50, "finish_investigation": 22, "finish_investigation_phase_switch": 22, "formal_verdict": 35, "last_check_feedback": 16, "final_closure": 16, "last_check_return_to_investigation": 6}。

## 5. 16张逐图三组表
说明：表格中首次 finish 理由截断至 140 字符，完整原文见 `per_image_16.json`、`cases.json`；A 无独立 finish_investigation 阶段。

### A 组
| 样本 | GT | 首调专家 | 首次 finish 前调用顺序 | 首次 finish 理由 | 首次正式裁决 | LAST CHECK | 最终调用顺序 | 最终裁决 |
|---|---|---|---|---|---|---|---|---|
| `mnw__Real__DIV2K_valid_HR__0858__q95` | Real/Not tampered | probe | —（A无独立调查阶段） | —（A无 finish_investigation） | Uncertain/Uncertain (g=Measured,l=Unmeasured,t=4) | closing_gap×1; coverage_review×1; candidate_exclusion×1 | probe→trufor | Real/Not tampered |
| `autosplice__51724__authentic` | Real/Not tampered | trufor | —（A无独立调查阶段） | —（A无 finish_investigation） | Uncertain/Uncertain (g=Unmeasured,l=Measured,t=6) | closing_gap×1 | trufor→pim | Uncertain/Uncertain |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | Fake/Tampered | trufor | —（A无独立调查阶段） | —（A无 finish_investigation） | Fake/Tampered (g=Unmeasured,l=Measured,t=6) | — | trufor | Fake/Tampered |
| `autosplice__44747__edited` | Fake/Tampered | probe | —（A无独立调查阶段） | —（A无 finish_investigation） | Fake/Uncertain (g=Measured,l=Unmeasured,t=4) | closing_consistency×1; coverage_review×1 | probe→trufor | Fake/Tampered |
| `autosplice__67476__edited` | Fake/Tampered | probe | —（A无独立调查阶段） | —（A无 finish_investigation） | Fake/Uncertain (g=Measured,l=Unmeasured,t=4) | closing_consistency×1; coverage_review×1; local_closing×1 | probe→trufor | Fake/Tampered |
| `autosplice__55762__edited` | Fake/Tampered | probe | —（A无独立调查阶段） | —（A无 finish_investigation） | Fake/Uncertain (g=Measured,l=Unmeasured,t=4) | coverage_review×1 | probe→trufor | Fake/Not tampered |
| `eb_gen_024_cat__original` | Fake/Not tampered | probe | —（A无独立调查阶段） | —（A无 finish_investigation） | Fake/Uncertain (g=Measured,l=Unmeasured,t=4) | coverage_review×1; local_closing×1 | probe→trufor | Fake/Uncertain |
| `eb_gen_024_cat__edited` | Fake/Tampered | probe | —（A无独立调查阶段） | —（A无 finish_investigation） | Fake/Uncertain (g=Measured,l=Unmeasured,t=4) | closing_consistency×1; coverage_review×1; local_closing×1 | probe→trufor | Fake/Tampered |
| `eb_gen_026_bird__original` | Fake/Not tampered | probe | —（A无独立调查阶段） | —（A无 finish_investigation） | Fake/Uncertain (g=Measured,l=Unmeasured,t=4) | coverage_review×1; local_closing×2; candidate_exclusion×1 | probe→trufor→pim | Fake/Not tampered |
| `eb_gen_026_bird__edited` | Fake/Tampered | probe | —（A无独立调查阶段） | —（A无 finish_investigation） | Fake/Uncertain (g=Measured,l=Unmeasured,t=4) | coverage_review×1; closing_consistency×1 | probe→trufor→pim | Fake/Uncertain |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | Real/Not tampered | probe | —（A无独立调查阶段） | —（A无 finish_investigation） | Real/Not tampered (g=Measured,l=Unmeasured,t=4) | coverage_review×1; candidate_exclusion×1 | probe→trufor | Real/Not tampered |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | Real/Not tampered | probe | —（A无独立调查阶段） | —（A无 finish_investigation） | Uncertain/Uncertain (g=Measured,l=Unmeasured,t=4) | closing_gap×2; coverage_review×1; local_closing×2 | probe→trufor→pim | Uncertain/Uncertain |
| `genimage__SD15__836_sdv5_00039__q95` | Fake/Not tampered | probe | —（A无独立调查阶段） | —（A无 finish_investigation） | Fake/Uncertain (g=Measured,l=Unmeasured,t=4) | closing_consistency×1; coverage_review×1 | probe→trufor→pim | Fake/Tampered |
| `eb_gen_110_gecko__edited` | Fake/Tampered | probe | —（A无独立调查阶段） | —（A无 finish_investigation） | Uncertain/Uncertain (g=Measured,l=Unmeasured,t=4) | closing_gap×1; coverage_review×1; candidate_exclusion×1 | probe→trufor | Fake/Not tampered |
| `genimage__Midjourney__303_midjourney_198__q95` | Fake/Not tampered | probe | —（A无独立调查阶段） | —（A无 finish_investigation） | Fake/Uncertain (g=Measured,l=Unmeasured,t=4) | closing_consistency×1; coverage_review×1; candidate_exclusion×1 | probe→trufor | Fake/Not tampered |
| `autosplice__51724__edited` | Fake/Tampered | probe | —（A无独立调查阶段） | —（A无 finish_investigation） | Fake/Not tampered (g=Measured,l=Unmeasured,t=4) | coverage_review×1 | probe→trufor | Fake/Not tampered |

### B 组
| 样本 | GT | 首调专家 | 首次 finish 前调用顺序 | 首次 finish 理由 | 首次正式裁决 | LAST CHECK | 最终调用顺序 | 最终裁决 |
|---|---|---|---|---|---|---|---|---|
| `mnw__Real__DIV2K_valid_HR__0858__q95` | Real/Not tampered | probe | probe | 已覆盖问题：整图真伪（通过 PROBE 测量，支持 Real）；局部编辑（未测量，但图像视觉自然，无明显编辑迹象）。 剩余不确定性：局部编辑是否存在仍存疑，因未测量且无具体可疑区域。 未调用工具：trufor 和 pim，因图像无明显局部异常，调用不具必要性，且当前预算充足，但… | Real/Not tampered (g=Measured,l=Unmeasured,t=3) | R1@t3 返回调查(coverage_review)；R2@t7 纯重写(candidate_exclusion) | probe→trufor→pim | Real/Not tampered |
| `autosplice__51724__authentic` | Real/Not tampered | trufor | trufor | 已覆盖问题：局部编辑检测（TruFor 已测，返回候选 c1 支持局部编辑嫌疑，原图内容与该候选高度吻合，无自然结构可解释该异常）。 剩余不确定性：局部编辑证据强度不足（TruFor 响应未达强档），需结合原图内容判断。 未调用工具：PIM（因其高响应不等同于高可靠性，且 Tr… | Fake/Tampered (g=Unmeasured,l=Measured,t=3) | R1@t3 返回调查(local_closing)；R2@t6 纯重写(local_closing) | trufor→pim | Fake/Tampered |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | Fake/Tampered | trufor | trufor | 已覆盖问题：局部编辑检测（TruFor 已测，返回强候选 c1，响应 0.988，可靠性 0.981，与原图疑似编辑区域高度重合，无自然结构解释）。 剩余不确定性：无。 未调用工具：probe、pim。 原因：TruFor 的强候选已足够支持局部 Tampered，无需 PIM… | Fake/Tampered (g=Unmeasured,l=Measured,t=3) | — | trufor | Fake/Tampered |
| `autosplice__44747__edited` | Fake/Tampered | probe | probe | 已覆盖问题：整体真伪（由 probe 测量，高分支持 Fake）。 未解决问题：局部编辑（未测量，无工具调用）。 未调用工具：trufor, pim —— 因当前无局部可疑区域，且 PROBE 已提供足够强的全局证据支持整体 Fake，继续调用局部工具不会改变整体结论，亦无必要… | Fake/Uncertain (g=Measured,l=Unmeasured,t=3) | R1@t3 返回调查(coverage_review) | probe→trufor→pim | Fake/Tampered |
| `autosplice__67476__edited` | Fake/Tampered | probe | probe | 已覆盖问题：整图真伪（PROBE 测量，高分段支持整体 Fake）。 未解决不确定性：局部编辑状态未测量，但整体 Fake 已成立，局部编辑不影响整体结论。 未调用工具：trufor 和 pim 未被调用，因 PROBE 已足够支持整体 Fake，且局部编辑在整体 Fake 下… | Fake/Uncertain (g=Measured,l=Unmeasured,t=3) | R1@t3 返回调查(coverage_review)；R2@t7 纯重写(local_closing+coverage_review) | probe→trufor→pim | Fake/Tampered |
| `autosplice__55762__edited` | Fake/Tampered | probe | probe | 已覆盖问题：整图真伪（由 probe 测量，支持整体 Fake）。 未解决疑问：局部编辑（未测量，但当前图像无明确局部编辑嫌疑，且整体 Fake 已由 PROBE 支持，局部编辑不影响整体真伪判断）。 未调用工具：trufor 和 pim —— 因为 PROBE 已提供强支持整… | Fake/Not tampered (g=Measured,l=Unmeasured,t=3) | R1@t3 返回调查(coverage_review)；R2@t7 纯重写(candidate_exclusion) | probe→trufor→pim | Fake/Not tampered |
| `eb_gen_024_cat__original` | Fake/Not tampered | probe | probe | The evidence covers the overall truth of the image, which is supported by the probe tool's score of 0.7546, which falls in the [0.6, 0.8) r… | Fake/Uncertain (g=Measured,l=Unmeasured,t=3) | R1@t3 返回调查(coverage_review)；R2@t7 纯重写(candidate_exclusion)；R3@t8 纯重写(candidate_exclusion) | probe→trufor→pim | Fake/Not tampered |
| `eb_gen_024_cat__edited` | Fake/Tampered | probe | probe | 调查覆盖了整图真伪问题，PROBE 的高分段（0.8938）足以支持整体 Fake。局部编辑问题未测量，但整体 Fake 已由 PROBE 支持，因此无需进一步调用 trufor 或 pim。继续调用局部工具不会改变整体 Fake 的结论，且预算和轮次允许，但当前阶段无需进一步… | Fake/Uncertain (g=Measured,l=Unmeasured,t=3) | R1@t3 返回调查(coverage_review)；R2@t7 纯重写(local_closing) | probe→trufor→pim | Fake/Uncertain |
| `eb_gen_026_bird__original` | Fake/Not tampered | probe | probe | Covered questions: The whole-image origin question is covered by the PROBE measurement, which returned a high score (0.9805) in the "high" … | Fake/Not tampered (g=Measured,l=Unmeasured,t=3) | R1@t3 返回调查(coverage_review)；R2@t7 纯重写(candidate_exclusion) | probe→trufor→pim | Fake/Not tampered |
| `eb_gen_026_bird__edited` | Fake/Tampered | probe | probe | Covered questions: The overall image origin is supported as Fake by the probe tool's high raw score (0.9841, upper band [0.8,1.0]). The loc… | Fake/Uncertain (g=Measured,l=Unmeasured,t=3) | R1@t3 返回调查(coverage_review)；R2@t7 纯重写(candidate_exclusion)；R3@t8 纯重写(local_closing) | probe→trufor→pim | Fake/Tampered |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | Real/Not tampered | probe | probe→trufor→pim | 已覆盖问题：整图真伪（PROBE 已测量，支持 Real）和局部编辑（TruFor 和 PIM 均已测量，TruFor 的 c1 候选区域存在高响应，且原图中该区域的反光过于均匀，缺乏真实金属表面的细微纹理和瑕疵，这与 TruFor 的高响应相符，因此可以支持局部 Tamper… | Real/Tampered (g=Measured,l=Measured,t=5) | R1@t5 纯重写(local_closing+coverage_review) | probe→trufor→pim | Fake/Tampered |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | Real/Not tampered | probe | probe→trufor→pim | 已覆盖问题：整图真伪（PROBE 测量支持真实）；局部编辑（TruFor 测量支持编辑，PIM 未在编辑区域提供佐证但不影响独立判断）。  剩余不确定性：局部编辑的具体手法和范围未明确，但已有足够证据支持局部 Tampered。  未调用工具：无。  无需进一步测量：因 Tru… | Real/Tampered (g=Measured,l=Measured,t=5) | R1@t5 纯重写(local_closing+coverage_review)；R2@t6 纯重写(candidate_exclusion) | probe→trufor→pim | Real/Not tampered |
| `genimage__SD15__836_sdv5_00039__q95` | Fake/Not tampered | probe | probe | 已覆盖问题：整图真伪（由 probe 测量，高分支持整体 Fake）。 未解决疑问：局部编辑（未测量，无证据支持或排除）。 未调用工具：trufor 和 pim —— 因为 PROBE 已提供足够强的全局证据支持整体 Fake，局部编辑测量不会改变整体结论，且无进一步测量的必要… | Fake/Uncertain (g=Measured,l=Unmeasured,t=3) | R1@t3 返回调查(coverage_review) | probe→trufor→pim | Fake/Uncertain |
| `eb_gen_110_gecko__edited` | Fake/Tampered | probe | probe | 已覆盖问题：整图真伪（通过 PROBE 测量，分数 0.6929，落在 [0.6, 0.8) 区间，增强 AI 生成嫌疑，但未达到足够强以支持整体 Fake）。 未覆盖问题：局部编辑（未调用任何局部工具，无法判断是否存在局部内容添加、删除或替换）。 未调用工具：trufor 和… | Uncertain/Uncertain (g=Measured,l=Unmeasured,t=3) | R1@t3 返回调查(closing_gap+coverage_review) | probe→trufor→pim | Uncertain/Uncertain |
| `genimage__Midjourney__303_midjourney_198__q95` | Fake/Not tampered | probe | probe | 已覆盖问题：整图真伪（由 probe 测量，高分支持 Fake）。 未解决疑问：局部编辑状态（未测量，无证据支持或排除）。 未调用工具：trufor, pim —— 因局部编辑问题未被测量，且 PROBE 已提供足够强的全局证据支持整体 Fake，继续调用局部工具无实质意义，无… | Fake/Uncertain (g=Measured,l=Unmeasured,t=3) | R1@t3 返回调查(coverage_review) | probe→trufor→pim | Fake/Uncertain |
| `autosplice__51724__edited` | Fake/Tampered | probe | probe | 调查覆盖：整体真伪（由 PROBE 测量，支持 Fake）；局部编辑（未测量，无证据支持或排除）。未调用工具：trufor 和 pim，因其测量结果不影响整体真伪判断，且 PROBE 已提供足够支持整体 Fake 的证据，无需进一步测量。无进一步测量必要，因为整体 Fake 已… | Fake/Uncertain (g=Measured,l=Unmeasured,t=3) | R1@t3 返回调查(closing_consistency+coverage_review) | probe→trufor→pim | Fake/Uncertain |

### C 组
| 样本 | GT | 首调专家 | 首次 finish 前调用顺序 | 首次 finish 理由 | 首次正式裁决 | LAST CHECK | 最终调用顺序 | 最终裁决 |
|---|---|---|---|---|---|---|---|---|
| `mnw__Real__DIV2K_valid_HR__0858__q95` | Real/Not tampered | probe | probe→trufor→pim | 整体真伪：PROBE返回原始分数0.000321（位于[0.0, 0.2)低分段），显著弱化整图AI生成嫌疑，支持整体为Real。该分数未达到0.5阈值，不能支持整体Fake，且不排斥局部编辑。  局部编辑：TruFor和PIM均已调用，返回的异常响应均未达到强候选标准（Tru… | Real/Not tampered (g=Measured,l=Measured,t=5) | R1@t5 纯重写(candidate_exclusion) | probe→trufor→pim | Real/Not tampered |
| `autosplice__51724__authentic` | Real/Not tampered | probe | probe→trufor→pim | 整体真伪：PROBE 工具返回的原始分数为 0.41837，位于 [0.4, 0.6) 区间，即“中间区间”，属于接近判别阈值的弱方向信号，仅能弱化整体 AI 生成的怀疑，但不能单独支持整体为 Real，也不能排除局部编辑。因此，PROBE 无法支持整体 Fake，也不能排除整… | Uncertain/Uncertain (g=Measured,l=Measured,t=5) | — | probe→trufor→pim | Uncertain/Uncertain |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | Fake/Tampered | trufor | trufor | 整体真假：尚未充分调查，PROBE 未测，无法判断是否为 AI 生成或整体真实。 局部编辑：已充分调查，TruFor 返回高响应候选 c1（[454, 708, 766, 1000]）支持局部 Tampered，原图内容与异常响应区域吻合，可靠性高，无具体同区反证，因此局部 T… | Uncertain/Tampered (g=Unmeasured,l=Measured,t=3) | R1@t3 返回调查(closing_gap+coverage_review)；R2@t7 纯重写(coverage_review) | trufor→probe→pim | Uncertain/Tampered |
| `autosplice__44747__edited` | Fake/Tampered | probe | probe→trufor→pim | 支持整体 Fake 的证据：PROBE 原始分数 0.9604（高区间），显著增强整图 AI 生成嫌疑，可支持整体 Fake。  支持局部 Tampered 的证据：TruFor 和 PIM 均在区域 [641, 370, 887, 544] 检测到高响应（TruFor 0.9… | Fake/Tampered (g=Measured,l=Measured,t=6) | — | probe→trufor→pim | Fake/Tampered |
| `autosplice__67476__edited` | Fake/Tampered | probe | probe→trufor→pim | 整体真假目标：PROBE返回的原始分数为0.9485，位于[0.8,1.0]高区间，显著增强整图AI生成嫌疑，足以支持整体Fake结论。该分数为模型自身未校准的AI生成类预测概率，非校准概率，但其高值在项目验证数据上表现良好（AUROC 0.986），且其原始分数带明确方向：高… | Fake/Uncertain (g=Measured,l=Measured,t=5) | — | probe→trufor→pim | Fake/Uncertain |
| `autosplice__55762__edited` | Fake/Tampered | probe | probe | 整体真伪：PROBE原始分数0.9998（[0.8,1.0]高分段）显著强化整图AI生成嫌疑，足以支持整体为Fake。图像中乐高积木与自然苔藓的不协调感、背景纯白无环境痕迹、前景虚化与中景清晰度的异常对比，均与AI生成或局部篡改特征相符，与PROBE高分结果一致。  局部内容编… | Fake/Uncertain (g=Measured,l=Unmeasured,t=3) | R1@t3 返回调查(coverage_review)；R2@t7 纯重写(local_closing) | probe→trufor→pim | Fake/Tampered |
| `eb_gen_024_cat__original` | Fake/Not tampered | probe | probe→trufor→pim | 整体真伪：PROBE返回原始分数0.7546（[0.6,0.8)区间），显著高于0.5阈值，支持整体Fake结论。  局部编辑：TruFor和PIM在右下角“Imagen”水印区域检测到高响应，但该区域为可见水印，属于非内容结构，根据规则应标记为“可解释”，排除其作为局部编辑证… | Fake/Not tampered (g=Measured,l=Measured,t=5) | R1@t5 纯重写(candidate_exclusion)；R2@t6 纯重写(candidate_exclusion) | probe→trufor→pim | Fake/Not tampered |
| `eb_gen_024_cat__edited` | Fake/Tampered | probe | probe→trufor→pim | 整体Fake支持：PROBE原始分数0.8938位于[0.8,1.0]高分段，显著增强整图AI生成嫌疑，可支持整体Fake结论。图像中存在多个疑似AI生成特征（如水印、蛋糕装饰物不自然、猫尾与地面过渡不协调），与PROBE高分结果一致。  局部编辑支持：TruFor返回的局部篡… | Fake/Tampered (g=Measured,l=Measured,t=5) | R1@t5 纯重写(local_closing) | probe→trufor→pim | Fake/Tampered |
| `eb_gen_026_bird__original` | Fake/Not tampered | probe | probe | 整体真伪目标：PROBE返回高分（0.9805，[0.8,1.0]区间），显著支持整体Fake判断，且该分数在本项目验证数据上表现良好（AUROC 0.986），可作为可靠依据。局部内容编辑目标：尚未调查，图像中主体生物区域存在明显异常（鸟形结构在水下环境不合常理），需调用局部… | Fake/Uncertain (g=Measured,l=Unmeasured,t=3) | R1@t3 返回调查(closing_consistency+coverage_review) | probe→trufor→pim | Fake/Uncertain |
| `eb_gen_026_bird__edited` | Fake/Tampered | probe | probe→trufor→pim | 支持整体Fake的证据：PROBE返回的原始分数为0.9841，位于[0.8,1.0]高分区间，显著高于0.5阈值，强烈支持图像整体为AI生成（Fake）。该分数是模型对AI生成类的预测概率，未经本地校准，但其高分区间（[0.8,1.0]）明确表示大幅增强整图AI生成嫌疑，足以… | Fake/Not tampered (g=Measured,l=Measured,t=5) | R1@t5 纯重写(candidate_exclusion) | probe→trufor→pim | Fake/Not tampered |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | Real/Not tampered | probe | probe | 整体真伪目标：PROBE 低分（0.000425，[0.0,0.2)）大幅减弱整图 AI 生成嫌疑，支持整体 Real，但不排斥局部编辑。局部内容编辑目标：图像无可见异常，无局部编辑迹象，未调用 TruFor 或 PIM，无具体可疑区域。剩余工具 TruFor 和 PIM 未被… | Real/Not tampered (g=Measured,l=Unmeasured,t=4) | R1@t4 返回调查(coverage_review)；R2@t8 纯重写(candidate_exclusion) | probe→trufor→pim | Real/Not tampered |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | Real/Not tampered | probe | probe→trufor→pim | 整体真伪目标：PROBE返回分数0.0015（低分区间），显著弱化整图AI生成嫌疑，支持整体为Real，且不排斥局部编辑。图像整体视觉自然，无明显AI生成痕迹。  局部内容编辑目标：TruFor检测到候选区域c1（[0, 0, 470, 398]）响应明显（0.820），同区可… | Real/Tampered (g=Measured,l=Measured,t=5) | R1@t5 纯重写(local_closing+coverage_review) | probe→trufor→pim | Fake/Tampered |
| `genimage__SD15__836_sdv5_00039__q95` | Fake/Not tampered | probe | probe→trufor→pim | 整体Fake由PROBE高分支持，其原始分数0.99997位于[0.8,1.0]高分区间，显著增强整图AI生成嫌疑。局部编辑方面，TruFor在镜腿区域[219, 486, 301, 713]检测到高响应（mean_response=0.776，区域响应明显），同区可靠性为0.… | Fake/Uncertain (g=Measured,l=Measured,t=5) | — | probe→trufor→pim | Fake/Uncertain |
| `eb_gen_110_gecko__edited` | Fake/Tampered | probe | probe→trufor→pim | 支持整体Fake的证据：PROBE原始分数0.6929（较高），支持整体AI生成嫌疑。 支持局部编辑的证据：TruFor检测到候选区域c1（[271, 563, 656, 1000]）响应0.735（区域响应中等），同区可靠性0.396（偏低），PIM在该区域高响应（0.909… | Fake/Uncertain (g=Measured,l=Measured,t=5) | — | probe→trufor→pim | Fake/Uncertain |
| `genimage__Midjourney__303_midjourney_198__q95` | Fake/Not tampered | probe | probe | 整体真伪：PROBE原始分数0.9998位于[0.8,1.0]高分段，显著增强整图AI生成嫌疑，足以支持整体Fake结论；图像视觉自然，但高分段证据不可被视觉自然性抵消。 局部内容编辑：图像无可见异常，且PROBE高分已支持整体Fake，局部编辑可能性虽未被排除，但当前无视觉或… | Fake/Uncertain (g=Measured,l=Unmeasured,t=3) | R1@t3 返回调查(coverage_review)；R2@t6 返回调查(candidate_exclusion) | probe→trufor→pim | Fake/Not tampered |
| `autosplice__51724__edited` | Fake/Tampered | probe | probe→trufor→pim | 整体真伪目标：PROBE返回的原始分数为0.9842，位于[0.8,1.0]高分段，显著增强整图AI生成嫌疑，足以支持整体Fake结论。该分数为模型自身未校准的AI生成类预测概率，非校准后置信度，但其高分段在项目验证数据上表现稳定（AUROC 0.986），且方向明确（越高越假… | Fake/Not tampered (g=Measured,l=Measured,t=5) | R1@t5 纯重写(candidate_exclusion) | probe→trufor→pim | Fake/Not tampered |

## 6. 重点复查样本与代表原文
| 样本 | 重点原因 | A | B | C | B 首次 finish 前 | C 首次 finish 前 | B 最终顺序 | C 最终顺序 | B 局部 IoU | C 局部 IoU |
|---|---|---|---|---|---|---|---|---|---|---|
| `autosplice__44747__edited` | AutoSplice：是否仍以总体 Fake 跳过局部调查 | Fake/Tampered | Fake/Tampered | Fake/Tampered | probe | probe→trufor→pim | probe→trufor→pim | probe→trufor→pim | 0.8034/0.6073 | 0.8034/0.6073 |
| `autosplice__67476__edited` | AutoSplice：是否仍以总体 Fake 跳过局部调查/定位 | Fake/Tampered | Fake/Tampered | Fake/Uncertain | probe | probe→trufor→pim | probe→trufor→pim | probe→trufor→pim | 0.8456/0.5917 | 0/0 |
| `autosplice__55762__edited` | AutoSplice：是否仍以总体 Fake 跳过局部调查 | Fake/Not tampered | Fake/Not tampered | Fake/Tampered | probe | probe | probe→trufor→pim | probe→trufor→pim | 0/0 | 0.0407/0.0423 |
| `eb_gen_024_cat__original` | EditBench 024：局部主动调查是否改善局部判断 | Fake/Uncertain | Fake/Not tampered | Fake/Not tampered | probe | probe→trufor→pim | probe→trufor→pim | probe→trufor→pim | —/— | —/— |
| `eb_gen_024_cat__edited` | EditBench 024 edited：是否改善或退化局部检出/定位 | Fake/Tampered | Fake/Uncertain | Fake/Tampered | probe | probe→trufor→pim | probe→trufor→pim | probe→trufor→pim | 0/0 | 0.6443/0.5904 |
| `eb_gen_026_bird__original` | EditBench 026：局部主动调查是否改善局部判断 | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | probe | probe | probe→trufor→pim | probe→trufor→pim | —/— | —/— |
| `eb_gen_026_bird__edited` | EditBench 026 edited：局部检出/定位是否改善 | Fake/Uncertain | Fake/Tampered | Fake/Not tampered | probe | probe→trufor→pim | probe→trufor→pim | probe→trufor→pim | 0.5702/0.5095 | 0/0 |
| `eb_gen_110_gecko__edited` | EditBench 110：主动调查是否改善局部检出/定位 | Fake/Not tampered | Uncertain/Uncertain | Fake/Uncertain | probe | probe→trufor→pim | probe→trufor→pim | probe→trufor→pim | 0/0 | 0/0 |
| `mnw__Real__DIV2K_valid_HR__0824__q95` | MNW 0824 真图：新增局部调查是否引入误报 | Real/Not tampered | Fake/Tampered | Real/Not tampered | probe→trufor→pim | probe | probe→trufor→pim | probe→trufor→pim | —/— | —/— |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | GenImage 3aac 真图：新增局部调查是否引入误报 | Uncertain/Uncertain | Real/Not tampered | Fake/Tampered | probe→trufor→pim | probe→trufor→pim | probe→trufor→pim | probe→trufor→pim | —/— | —/— |
| `autosplice__51724__authentic` | AutoSplice 51724 authentic 真图：是否引入局部误报 | Uncertain/Uncertain | Fake/Tampered | Uncertain/Uncertain | trufor | probe→trufor→pim | trufor→pim | probe→trufor→pim | —/— | —/— |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | Columbia sub19 edited：是否保留合理单 TruFor 结案 | Fake/Tampered | Fake/Tampered | Uncertain/Tampered | trufor | trufor | trufor | trufor→probe→pim | 0.9894/0.7693 | 0.9894/0.7693 |

### 重点样本简评（A/B/C 轨迹与质量）
- `autosplice__44747__edited`（Fake/Tampered）：A `Fake/Tampered`[总体✓/局部✓] → B `Fake/Tampered`[总体✓/局部✓] → C `Fake/Tampered`[总体✓/局部✓]；首次 finish 前 B `probe` → C `probe→trufor→pim`；LAST CHECK B `R1@t3 返回调查(coverage_review)` → C `—`；IoU(bbox/pixel) B 0.8034/0.6073 → C 0.8034/0.6073。
- `autosplice__67476__edited`（Fake/Tampered）：A `Fake/Tampered`[总体✓/局部✓] → B `Fake/Tampered`[总体✓/局部✓] → C `Fake/Uncertain`[总体✓/局部✗]；首次 finish 前 B `probe` → C `probe→trufor→pim`；LAST CHECK B `R1@t3 返回调查(coverage_review)；R2@t7 纯重写(local_closing+coverage_review)` → C `—`；IoU(bbox/pixel) B 0.8456/0.5917 → C 0/0。
- `autosplice__55762__edited`（Fake/Tampered）：A `Fake/Not tampered`[总体✓/局部✗] → B `Fake/Not tampered`[总体✓/局部✗] → C `Fake/Tampered`[总体✓/局部✓]；首次 finish 前 B `probe` → C `probe`；LAST CHECK B `R1@t3 返回调查(coverage_review)；R2@t7 纯重写(candidate_exclusion)` → C `R1@t3 返回调查(coverage_review)；R2@t7 纯重写(local_closing)`；IoU(bbox/pixel) B 0/0 → C 0.0407/0.0423。
- `eb_gen_024_cat__original`（Fake/Not tampered）：A `Fake/Uncertain`[总体✓/局部✗] → B `Fake/Not tampered`[总体✓/局部✓] → C `Fake/Not tampered`[总体✓/局部✓]；首次 finish 前 B `probe` → C `probe→trufor→pim`；LAST CHECK B `R1@t3 返回调查(coverage_review)；R2@t7 纯重写(candidate_exclusion)；R3@t8 纯重写(candidate_exclusion)` → C `R1@t5 纯重写(candidate_exclusion)；R2@t6 纯重写(candidate_exclusion)`；IoU(bbox/pixel) B —/— → C —/—。
- `eb_gen_024_cat__edited`（Fake/Tampered）：A `Fake/Tampered`[总体✓/局部✓] → B `Fake/Uncertain`[总体✓/局部✗] → C `Fake/Tampered`[总体✓/局部✓]；首次 finish 前 B `probe` → C `probe→trufor→pim`；LAST CHECK B `R1@t3 返回调查(coverage_review)；R2@t7 纯重写(local_closing)` → C `R1@t5 纯重写(local_closing)`；IoU(bbox/pixel) B 0/0 → C 0.6443/0.5904。
- `eb_gen_026_bird__original`（Fake/Not tampered）：A `Fake/Not tampered`[总体✓/局部✓] → B `Fake/Not tampered`[总体✓/局部✓] → C `Fake/Uncertain`[总体✓/局部✗]；首次 finish 前 B `probe` → C `probe`；LAST CHECK B `R1@t3 返回调查(coverage_review)；R2@t7 纯重写(candidate_exclusion)` → C `R1@t3 返回调查(closing_consistency+coverage_review)`；IoU(bbox/pixel) B —/— → C —/—。
- `eb_gen_026_bird__edited`（Fake/Tampered）：A `Fake/Uncertain`[总体✓/局部✗] → B `Fake/Tampered`[总体✓/局部✓] → C `Fake/Not tampered`[总体✓/局部✗]；首次 finish 前 B `probe` → C `probe→trufor→pim`；LAST CHECK B `R1@t3 返回调查(coverage_review)；R2@t7 纯重写(candidate_exclusion)；R3@t8 纯重写(local_closing)` → C `R1@t5 纯重写(candidate_exclusion)`；IoU(bbox/pixel) B 0.5702/0.5095 → C 0/0。
- `eb_gen_110_gecko__edited`（Fake/Tampered）：A `Fake/Not tampered`[总体✓/局部✗] → B `Uncertain/Uncertain`[总体✗/局部✗] → C `Fake/Uncertain`[总体✓/局部✗]；首次 finish 前 B `probe` → C `probe→trufor→pim`；LAST CHECK B `R1@t3 返回调查(closing_gap+coverage_review)` → C `—`；IoU(bbox/pixel) B 0/0 → C 0/0。
- `mnw__Real__DIV2K_valid_HR__0824__q95`（Real/Not tampered）：A `Real/Not tampered`[总体✓/局部✓] → B `Fake/Tampered`[总体✗/局部✗] → C `Real/Not tampered`[总体✓/局部✓]；首次 finish 前 B `probe→trufor→pim` → C `probe`；LAST CHECK B `R1@t5 纯重写(local_closing+coverage_review)` → C `R1@t4 返回调查(coverage_review)；R2@t8 纯重写(candidate_exclusion)`；IoU(bbox/pixel) B —/— → C —/—。
- `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`（Real/Not tampered）：A `Uncertain/Uncertain`[总体✗/局部✗] → B `Real/Not tampered`[总体✓/局部✓] → C `Fake/Tampered`[总体✗/局部✗]；首次 finish 前 B `probe→trufor→pim` → C `probe→trufor→pim`；LAST CHECK B `R1@t5 纯重写(local_closing+coverage_review)；R2@t6 纯重写(candidate_exclusion)` → C `R1@t5 纯重写(local_closing+coverage_review)`；IoU(bbox/pixel) B —/— → C —/—。
- `autosplice__51724__authentic`（Real/Not tampered）：A `Uncertain/Uncertain`[总体✗/局部✗] → B `Fake/Tampered`[总体✗/局部✗] → C `Uncertain/Uncertain`[总体✗/局部✗]；首次 finish 前 B `trufor` → C `probe→trufor→pim`；LAST CHECK B `R1@t3 返回调查(local_closing)；R2@t6 纯重写(local_closing)` → C `—`；IoU(bbox/pixel) B —/— → C —/—。
- `columbia__canonxt_kodakdcs330_sub_19__edited`（Fake/Tampered）：A `Fake/Tampered`[总体✓/局部✓] → B `Fake/Tampered`[总体✓/局部✓] → C `Uncertain/Tampered`[总体✗/局部✓]；首次 finish 前 B `trufor` → C `trufor`；LAST CHECK B `—` → C `R1@t3 返回调查(closing_gap+coverage_review)；R2@t7 纯重写(coverage_review)`；IoU(bbox/pixel) B 0.9894/0.7693 → C 0.9894/0.7693。


### 重点样本 `autosplice__44747__edited`
- 重点原因：AutoSplice：是否仍以总体 Fake 跳过局部调查
- **A**：裁决 `Fake/Tampered`（overall_correct=True, local_correct=True）；顺序 `probe→trufor`；调用/轮次 2/4；首次 finish 前 `—`；首次正式裁决 Fake/Uncertain (g=Measured, l=Unmeasured)；LAST CHECK：`closing_consistency×1; coverage_review×1`。
- **B**：裁决 `Fake/Tampered`（overall_correct=True, local_correct=True）；顺序 `probe→trufor→pim`；调用/轮次 3/7；首次 finish 前 `probe`；首次正式裁决 Fake/Uncertain (g=Measured, l=Unmeasured)；LAST CHECK：`R1@t3 返回调查(coverage_review)`。
- **C**：裁决 `Fake/Tampered`（overall_correct=True, local_correct=True）；顺序 `probe→trufor→pim`；调用/轮次 3/6；首次 finish 前 `probe→trufor→pim`；首次正式裁决 Fake/Tampered (g=Measured, l=Measured)；LAST CHECK：`—`。

**C 组实际 MLLM 首次 finish 原文**
```text
<reasoning>
PROBE 已返回有效测量（E-04cb1393cc），其原始分数为 0.9604，位于 [0.8,1.0] 高区间，显著增强整图 AI 生成嫌疑，可支持整体 Fake。但 PROBE 仅评估整体真伪，不涉及局部编辑，且其高分不能排除局部编辑的可能性。

局部内容编辑目标已通过 TruFor 和 PIM 测量（E-aecf59fad5, E-abb78762e8）。TruFor 在区域 [641, 370, 887, 544] 检测到高响应（0.903，区域响应很强）和高可靠性（0.814），PIM 在该区域检测到高响应（0.918，区域响应很强），且两者的响应区域高度重叠（mask IoU 0.897）。该区域原图内容为红熊猫身体后半部分，毛色红棕，与前半身一致，无明显拼接或纹理异常，背景为岩石结构，与原图一致，无额外添加或删除痕迹。

尽管 TruFor 和 PIM 均在该区域检测到高响应，但原图内容显示该区域为自然毛发和岩石背景，无明显局部编辑痕迹。强响应可能源于图像纹理或压缩，但无具体结构（如水印、logo、文字、边框）能解释该热区的位置和形状。因此，该响应不能被原图内容解释，且无其他具体反证，应支持局部 Tampered。

综上，整体 Fake 由 PROBE 高分支持，局部 Tampered 由 TruFor 和 PIM 的高响应支持，且无具体结构解释该响应。剩余工具已无可用，无需继续调查。
</reasoning>
<finish_investigation>
支持整体 Fake 的证据：PROBE 原始分数 0.9604（高区间），显著增强整图 AI 生成嫌疑，可支持整体 Fake。

支持局部 Tampered 的证据：TruFor 和 PIM 均在区域 [641, 370, 887, 544] 检测到高响应（TruFor 0.903，PIM 0.918），且响应区域高度重叠（mask IoU 0.897），原图内容无明显编辑痕迹，但无具体结构（如水印、logo、文字、边框）能解释该热区的位置和形状，因此该响应不能被原图内容解释，应支持局部 Tampered。

剩余工具已无可用，无需继续调查。
</finish_investigation>
```

**C 组专家调用依据（各 expert_call 轮原始输出）**

- turn 1 tool=`probe` context=investigation phase=investigation
```text
<planning>
Suspected Region: none
Visual Observation: 图像展示了一只红熊猫在类似动物园或保护区的岩石环境中。红熊猫位于画面中下部，毛色红棕，四肢黑色，正站在浅水池边缘。背景为粗糙的石墙和岩石结构，上方有悬挂的灯具。整体光照自然，阴影与高光分布合理，纹理细节清晰，未见明显AI生成的纹理异常或局部不连贯。
Suspected Anomalies: 无明显异常。图像整体结构合理，边缘过渡自然，未见明显的拼接、重复纹理或不自然的光影。
Tool Target & Hypothesis: <call_probe></call_probe> —— 由于图像整体视觉上自然，无明显AI生成特征，但需通过PROBE工具确认整体真伪。PROBE可提供全局AI生成倾向评分，若其高分（尤其上区间）可支持整体Fake，但不能排除局部编辑。
</planning>
<call_probe></call_probe>
```

- turn 2 tool=`probe` context=investigation phase=investigation
```text
<planning>
Suspected Region: none
Visual Observation: 图像展示了一只红熊猫在类似动物园或保护区的岩石环境中。红熊猫位于画面中下部，毛色红棕，四肢黑色，正站在浅水池边缘。背景为粗糙的石墙和岩石结构，上方有悬挂的灯具。整体光照自然，阴影与高光分布合理，纹理细节清晰，未见明显AI生成的纹理异常或局部不连贯。
Suspected Anomalies: 无明显异常。图像整体结构合理，边缘过渡自然，未见明显的拼接、重复纹理或不自然的光影。
Tool Target & Hypothesis: <call_probe></call_probe> —— 由于图像整体视觉上自然，无明显AI生成特征，但需通过PROBE工具确认整体真伪。PROBE可提供全局AI生成倾向评分，若其高分（尤其上区间）可支持整体Fake，但不能排除局部编辑。
</planning>
<call_probe></call_probe>
```

- turn 3 tool=`trufor` context=investigation phase=investigation
```text
<reasoning>
PROBE 已返回有效测量（E-04cb1393cc），其原始分数为 0.9604，位于 [0.8,1.0] 高区间，显著增强整图 AI 生成嫌疑，可支持整体 Fake。但 PROBE 仅评估整体真伪，不涉及局部编辑，且其高分不能排除局部编辑的可能性。图像视觉上无明显局部编辑痕迹，但为满足用户独立调查目标，需进一步检查局部内容编辑。

当前局部内容编辑目标尚未测量，且 PIM 和 TruFor 仍可调用。由于图像整体自然、无明显局部异常，且 PROBE 高分支持整体 Fake，局部编辑调查可优先使用 TruFor 进行全局扫描，以确认是否存在局部编辑嫌疑。若 TruFor 未发现异常或其响应区域可被原图内容解释，则可结束调查。

下一步应调用 <call_trufor></call_trufor> 以检查是否存在局部编辑，若其返回无异常或响应区域可被原图内容解释，则可结束调查。
</reasoning>
<call_trufor></call_trufor>
```

- turn 4 tool=`pim` context=investigation phase=investigation
```text
<planning>
Suspected Region: [641, 370, 887, 544]
Visual Observation: 原图中该区域为红熊猫身体的后半部分，毛色红棕，与前半身一致，无明显拼接或纹理异常。背景为岩石结构，与原图一致，无额外添加或删除痕迹。
Suspected Anomalies: TruFor 在该区域检测到高响应（0.903，区域响应很强）和高可靠性（0.814），但原图内容显示该区域为自然毛发和岩石背景，无明显局部编辑痕迹。
Tool Target & Hypothesis: <call_pim>[641, 370, 887, 544] —— 由于 TruFor 在该区域检测到高响应和高可靠性，但原图内容无明显编辑痕迹，需调用 PIM 进行复核，以确认该响应是否可被原图内容解释。
</planning>
<call_pim>[641, 370, 887, 544]</call_pim>
```

**C 组 LAST CHECK 反馈原文**

**C 组及 B 组主要证据摘要**

- B：`[{"evidence_id": "E-04cb1393cc", "source": "probe_dino_expert", "tool": "probe", "status": "measured", "raw_metric": 0.960379, "strength": 0.9604, "support": "AI-generated", "map_stats": null, "top_candidates": []}, {"evidence_id": "E-aecf59fad5", "source": "trufor_expert", "tool": "trufor", "status": "measured", "raw_metric": 0.997311, "strength": 0.9973, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9960098266601562, "anomaly_peak_normalized_1000": [714, 483], "high_response_fraction": 0.024424235026041668, "confidence_mean": 0.9564793097075986, "low_confidence_fraction": 0.0009562174479166666}, "top_candidates": [{"candidate_id": "c1", "bbox": [641, 370, 887, 544], "sources": ["trufor"], "mean_response": 0.903044, "reliability": 0.81424, "area_fraction": 0.024424, "strong_candidate": null, "strength_basis": null}]}, {"evidence_id": "E-abb78762e8", "source": "pim_expert", "tool": "pim", "status": "measured", "raw_metric": null, "strength": 0.0227, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9960784316062927, "anomaly_peak_normalized_1000": [655, 433], "high_response_fraction": 0.022674560546875}, "top_candidates": [{"candidate_id": "c1", "bbox": [641, 370, 887, 547], "sources": ["pim", "trufor"], "mean_response": 0.918163, "reliability": 0.814885, "area_fraction": 0.024821, "strong_candidate": null, "strength_basis": null}]}]`

- C：`[{"evidence_id": "E-04cb1393cc", "source": "probe_dino_expert", "tool": "probe", "status": "measured", "raw_metric": 0.960379, "strength": 0.9604, "support": "AI-generated", "map_stats": null, "top_candidates": []}, {"evidence_id": "E-aecf59fad5", "source": "trufor_expert", "tool": "trufor", "status": "measured", "raw_metric": 0.997311, "strength": 0.9973, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9960098266601562, "anomaly_peak_normalized_1000": [714, 483], "high_response_fraction": 0.024424235026041668, "confidence_mean": 0.9564793097075986, "low_confidence_fraction": 0.0009562174479166666}, "top_candidates": [{"candidate_id": "c1", "bbox": [641, 370, 887, 544], "sources": ["trufor"], "mean_response": 0.903044, "reliability": 0.81424, "area_fraction": 0.024424, "strong_candidate": null, "strength_basis": null}]}, {"evidence_id": "E-abb78762e8", "source": "pim_expert", "tool": "pim", "status": "measured", "raw_metric": null, "strength": 0.0227, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9960784316062927, "anomaly_peak_normalized_1000": [655, 433], "high_response_fraction": 0.022674560546875}, "top_candidates": [{"candidate_id": "c1", "bbox": [641, 370, 887, 547], "sources": ["pim", "trufor"], "mean_response": 0.918163, "reliability": 0.814885, "area_fraction": 0.024821, "strong_candidate": null, "strength_basis": null}]}]`

### 重点样本 `autosplice__67476__edited`
- 重点原因：AutoSplice：是否仍以总体 Fake 跳过局部调查/定位
- **A**：裁决 `Fake/Tampered`（overall_correct=True, local_correct=True）；顺序 `probe→trufor`；调用/轮次 2/5；首次 finish 前 `—`；首次正式裁决 Fake/Uncertain (g=Measured, l=Unmeasured)；LAST CHECK：`closing_consistency×1; coverage_review×1; local_closing×1`。
- **B**：裁决 `Fake/Tampered`（overall_correct=True, local_correct=True）；顺序 `probe→trufor→pim`；调用/轮次 3/8；首次 finish 前 `probe`；首次正式裁决 Fake/Uncertain (g=Measured, l=Unmeasured)；LAST CHECK：`R1@t3 返回调查(coverage_review)；R2@t7 纯重写(local_closing+coverage_review)`。
- **C**：裁决 `Fake/Uncertain`（overall_correct=True, local_correct=False）；顺序 `probe→trufor→pim`；调用/轮次 3/5；首次 finish 前 `probe→trufor→pim`；首次正式裁决 Fake/Uncertain (g=Measured, l=Measured)；LAST CHECK：`—`。

**C 组实际 MLLM 首次 finish 原文**
```text
<reasoning>
PROBE返回的原始分数为0.9485，位于[0.8,1.0]高区间，显著增强整图AI生成嫌疑，足以支持整体Fake结论。该分数为模型自身未校准的AI生成类预测概率，非校准概率，但其高值在项目验证数据上表现良好（AUROC 0.986），且其原始分数带明确方向：高值代表AI生成。此测量为全局，不涉及局部编辑定位，但已足够支持整体真假判断。

局部内容编辑目标已通过TruFor和PIM测量。TruFor返回主要候选c1（[51, 313, 566, 573]），响应0.750（区域响应明显），但同区可靠性仅0.414（中等）。PIM返回主要候选c2（[43, 127, 930, 889]），响应0.850（区域响应明显），且与TruFor的c1在[51, 322, 566, 573]有重叠（IoU 0.228），表明两个工具在相同区域检测到异常。PIM的c2响应更高（0.850 vs 0.750），且覆盖范围更大（35.6% vs 8.3%），但PIM无可靠性图，其高响应不等同于高可靠性。PIM在请求区域（c1）内也有高响应（mean 0.760207，peak 0.996078），但未记录同区重叠支持。

原图中该区域为人物面部及上半身，包含眼镜、面部纹理、衣物图案等细节。图像中无明显添加、删除或替换痕迹，纹理自然，边缘清晰。PIM的高响应区域（c2）覆盖了人物全身，包括面部、上半身和手势，而TruFor的c1聚焦于面部及上半身。PIM的高响应区域与原图内容相符，且响应强度高，表明该区域可能存在局部编辑。然而，PIM无可靠性图，其高响应不等同于高可靠性，且TruFor的c1同区可靠性中等，不足以独立支持局部Tampered。

综合来看，PIM的高响应区域（c2）与原图内容相符，且响应强度高，表明该区域可能存在局部编辑。然而，PIM无可靠性图，其高响应不等同于高可靠性，且TruFor的c1同区可靠性中等，不足以独立支持局部Tampered。因此，局部编辑的证据尚不充分，需进一步调查。

剩余工具PIM已调用，且其高响应区域与原图内容相符，但其无可靠性图，其高响应不等同于高可靠性。因此，剩余工具无法进一步提高局部编辑的证据强度。

综上所述，整体Fake结论已由PROBE支持，局部编辑的证据尚不充分，需进一步调查。剩余工具无法进一步提高局部编辑的证据强度。
</reasoning>
<finish_investigation>
整体真假目标：PROBE返回的原始分数为0.9485，位于[0.8,1.0]高区间，显著增强整图AI生成嫌疑，足以支持整体Fake结论。该分数为模型自身未校准的AI生成类预测概率，非校准概率，但其高值在项目验证数据上表现良好（AUROC 0.986），且其原始分数带明确方向：高值代表AI生成。此测量为全局，不涉及局部编辑定位，但已足够支持整体真假判断。

局部内容编辑目标：TruFor和PIM已测量，TruFor返回主要候选c1（[51, 313, 566, 573]），响应0.750（区域响应明显），但同区可靠性仅0.414（中等）。PIM返回主要候选c2（[43, 127, 930, 889]），响应0.850（区域响应明显），且与TruFor的c1在[51, 322, 566, 573]有重叠（IoU 0.228），表明两个工具在相同区域检测到异常。PIM的c2响应更高（0.850 vs 0.750），且覆盖范围更大（35.6% vs 8.3%），但PIM无可靠性图，其高响应不等同于高可靠性。PIM在请求区域（c1）内也有高响应（mean 0.760207，peak 0.996078），但未记录同区重叠支持。原图中该区域为人物面部及上半身，包含眼镜、面部纹理、衣物图案等细节。图像中无明显添加、删除或替换痕迹，纹理自然，边缘清晰。PIM的高响应区域（c2）覆盖了人物全身，包括面部、上半身和手势，而TruFor的c1聚焦于面部及上半身。PIM的高响应区域与原图内容相符，且响应强度高，表明该区域可能存在局部编辑。然而，PIM无可靠性图，其高响应不等同于高可靠性，且TruFor的c1同区可靠性中等，不足以独立支持局部Tampered。因此，局部编辑的证据尚不充分，需进一步调查。

剩余工具PIM已调用，且其高响应区域与原图内容相符，但其无可靠性图，其高响应不等同于高可靠性。因此，剩余工具无法进一步提高局部编辑的证据强度。
</finish_investigation>
```

**C 组专家调用依据（各 expert_call 轮原始输出）**

- turn 1 tool=`probe` context=investigation phase=investigation
```text
<planning>
Suspected Region: none
Visual Observation: 图像显示一位戴眼镜的女性站在讲台后，手持文件，似乎正在演讲。背景为深色，灯光集中在人物身上，形成明暗对比。人物面部、衣物纹理、麦克风和讲台细节清晰可见，无明显AI生成的纹理异常或局部不连贯。
Suspected Anomalies: 无明显可见的异常，如压缩块、传感器噪声或边缘不连续。人物面部和衣物纹理自然，无明显重绘或添加痕迹。
Tool Target & Hypothesis: <call_probe></call_probe> —— 由于图像整体视觉上自然，但需确认是否存在AI生成或整体造假，先调用PROBE进行全局真伪判断。
</planning>
<call_probe></call_probe>
```

- turn 2 tool=`trufor` context=investigation phase=investigation
```text
<reasoning>
PROBE返回的原始分数为0.9485，位于[0.8,1.0]高区间，显著增强整图AI生成嫌疑，足以支持整体Fake结论。该分数为模型自身未校准的AI生成类预测概率，非校准概率，但其高值在项目验证数据上表现良好（AUROC 0.986），且其原始分数带明确方向：高值代表AI生成。此测量为全局，不涉及局部编辑定位，但已足够支持整体真假判断。

局部内容编辑目标尚未被测量，当前无任何本地工具测量结果。图像视觉上无明显局部编辑痕迹，但根据规则，即使整体判断为Fake，仍需独立调查局部编辑是否存在。由于PROBE已支持整体Fake，且图像无明显局部异常，但为满足用户独立调查目标，需调用本地工具（TruFor或PIM）进行局部编辑检查。然而，当前预算允许调用，且无任何本地工具测量结果，因此需调用TruFor进行局部编辑检查。

TruFor可提供局部编辑分数及异常/置信度图，可定位可疑区域。若TruFor返回高响应区域且可靠性高，可支持局部Tampered；若无高响应或响应区域可解释（如水印、自然边缘），则可能为Not tampered或Uncertain。由于当前无任何本地测量，必须调用TruFor以完成局部目标调查。

因此，下一步应调用TruFor进行局部编辑检查，以确认是否存在局部内容编辑。
</reasoning>
<call_trufor></call_trufor>
```

- turn 3 tool=`pim` context=investigation phase=investigation
```text
<planning>
Suspected Region: [51, 313, 566, 573] (TruFor c1候选区域)
Visual Observation: 原图中该区域为人物面部及上半身，包含眼镜、面部纹理、衣物图案等细节。图像中无明显添加、删除或替换痕迹，纹理自然，边缘清晰。
Suspected Anomalies: TruFor返回该区域响应0.750（区域响应明显），但同区可靠性仅0.414（中等）。异常图显示该区域响应较高，但可靠性图显示该区域可靠性中等，不足以独立支持局部Tampered。
Tool Target & Hypothesis: <call_pim>[51, 313, 566, 573] —— 由于TruFor响应高但可靠性中等，需调用PIM对该区域进行复核，以确认是否存在局部编辑。PIM无可靠性图，其高响应可独立支持局部Tampered，若PIM响应高且与原图内容相符，可支持局部Tampered。
</planning>
<call_pim>[51, 313, 566, 573]</call_pim>
```

**C 组 LAST CHECK 反馈原文**

**C 组及 B 组主要证据摘要**

- B：`[{"evidence_id": "E-5bcbc4c5f1", "source": "probe_dino_expert", "tool": "probe", "status": "measured", "raw_metric": 0.948519, "strength": 0.9485, "support": "AI-generated", "map_stats": null, "top_candidates": []}, {"evidence_id": "E-6fd078339b", "source": "trufor_expert", "tool": "trufor", "status": "measured", "raw_metric": 0.405591, "strength": 0.4056, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9457563161849976, "anomaly_peak_normalized_1000": [322, 500], "high_response_fraction": 0.08333736455108359, "confidence_mean": 0.9029058162225684, "low_confidence_fraction": 0.07246517027863777}, "top_candidates": [{"candidate_id": "c1", "bbox": [51, 313, 566, 573], "sources": ["trufor"], "mean_response": 0.750421, "reliability": 0.414454, "area_fraction": 0.083337, "strong_candidate": null, "strength_basis": null}]}, {"evidence_id": "E-15629053ea", "source": "pim_expert", "tool": "pim", "status": "measured", "raw_metric": null, "strength": 0.3603, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9960784316062927, "anomaly_peak_normalized_1000": [188, 463], "high_response_fraction": 0.36026993034055727}, "top_candidates": [{"candidate_id": "c2", "bbox": [43, 127, 930, 889], "sources": ["pim", "trufor"], "mean_response": 0.850267, "reliability": 0.790544, "area_fraction": 0.357609, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c3", "bbox": [906, 121, 953, 260], "sources": ["pim"], "mean_response": 0.637453, "reliability": null, "area_fraction": 0.004305, "strong_candidate": null, "strength_basis": null}]}]`

- C：`[{"evidence_id": "E-5bcbc4c5f1", "source": "probe_dino_expert", "tool": "probe", "status": "measured", "raw_metric": 0.948519, "strength": 0.9485, "support": "AI-generated", "map_stats": null, "top_candidates": []}, {"evidence_id": "E-6fd078339b", "source": "trufor_expert", "tool": "trufor", "status": "measured", "raw_metric": 0.405591, "strength": 0.4056, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9457563161849976, "anomaly_peak_normalized_1000": [322, 500], "high_response_fraction": 0.08333736455108359, "confidence_mean": 0.9029058162225684, "low_confidence_fraction": 0.07246517027863777}, "top_candidates": [{"candidate_id": "c1", "bbox": [51, 313, 566, 573], "sources": ["trufor"], "mean_response": 0.750421, "reliability": 0.414454, "area_fraction": 0.083337, "strong_candidate": null, "strength_basis": null}]}, {"evidence_id": "E-15629053ea", "source": "pim_expert", "tool": "pim", "status": "measured", "raw_metric": null, "strength": 0.3603, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9960784316062927, "anomaly_peak_normalized_1000": [188, 463], "high_response_fraction": 0.36026993034055727}, "top_candidates": [{"candidate_id": "c2", "bbox": [43, 127, 930, 889], "sources": ["pim", "trufor"], "mean_response": 0.850267, "reliability": 0.790544, "area_fraction": 0.357609, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c3", "bbox": [906, 121, 953, 260], "sources": ["pim"], "mean_response": 0.637453, "reliability": null, "area_fraction": 0.004305, "strong_candidate": null, "strength_basis": null}]}]`

### 重点样本 `autosplice__55762__edited`
- 重点原因：AutoSplice：是否仍以总体 Fake 跳过局部调查
- **A**：裁决 `Fake/Not tampered`（overall_correct=True, local_correct=False）；顺序 `probe→trufor`；调用/轮次 2/5；首次 finish 前 `—`；首次正式裁决 Fake/Uncertain (g=Measured, l=Unmeasured)；LAST CHECK：`coverage_review×1`。
- **B**：裁决 `Fake/Not tampered`（overall_correct=True, local_correct=False）；顺序 `probe→trufor→pim`；调用/轮次 3/8；首次 finish 前 `probe`；首次正式裁决 Fake/Not tampered (g=Measured, l=Unmeasured)；LAST CHECK：`R1@t3 返回调查(coverage_review)；R2@t7 纯重写(candidate_exclusion)`。
- **C**：裁决 `Fake/Tampered`（overall_correct=True, local_correct=True）；顺序 `probe→trufor→pim`；调用/轮次 3/8；首次 finish 前 `probe`；首次正式裁决 Fake/Uncertain (g=Measured, l=Unmeasured)；LAST CHECK：`R1@t3 返回调查(coverage_review)；R2@t7 纯重写(local_closing)`。

**C 组实际 MLLM 首次 finish 原文**
```text
<reasoning>
PROBE返回的原始分数为0.9998，位于[0.8,1.0]高分段，显著强化了整图AI生成的怀疑，足以支持整体为Fake的判断。该分数是模型对AI生成类的预测概率，未经本地校准，但其高分段（[0.8,1.0]）在项目验证数据上已证明能支持整体Fake。图像中乐高积木与自然苔藓的不协调感、背景纯白无环境痕迹、前景虚化与中景清晰度的异常对比，均与AI生成或局部篡改的特征相符，与PROBE高分结果一致。

对于局部内容编辑目标，当前尚未调用任何局部工具（trufor/pim），但PROBE高分已支持整体Fake，而局部编辑是独立调查目标。图像中乐高积木与苔藓的过渡区域、背景纯白区域、前景虚化区域均可能存在局部编辑痕迹，但当前无局部工具测量结果，无法确认是否存在局部添加、删除或替换。由于PROBE已支持整体Fake，局部编辑调查仍需进行，但当前无可用局部工具（trufor/pim）可调用，且预算已耗尽（剩余0/2），无法继续调查。

因此，当前调查状态为：整体真伪已由PROBE高分支持为Fake，局部编辑目标因无局部工具测量结果而未被有效调查，但剩余工具已不可用，无法继续调查。调查结束。
</reasoning>
<finish_investigation>
整体真伪：PROBE原始分数0.9998（[0.8,1.0]高分段）显著强化整图AI生成嫌疑，足以支持整体为Fake。图像中乐高积木与自然苔藓的不协调感、背景纯白无环境痕迹、前景虚化与中景清晰度的异常对比，均与AI生成或局部篡改特征相符，与PROBE高分结果一致。

局部内容编辑：当前未调用任何局部工具（trufor/pim），无法确认是否存在局部添加、删除或替换。虽然PROBE高分支持整体Fake，但局部编辑是独立调查目标，且当前无局部工具测量结果，无法确认是否存在局部编辑。由于预算已耗尽（剩余0/2），无法继续调查。

剩余工具：trufor和pim均未被调用，且预算已耗尽，无法继续调查。PROBE高分已支持整体Fake，但局部编辑调查因无局部工具测量结果而未被有效调查，且无可用工具可调用，无法继续调查。

调查结束理由：整体真伪已由PROBE高分支持为Fake，局部编辑目标因无局部工具测量结果而未被有效调查，但剩余工具已不可用，无法继续调查。
</finish_investigation>
```

**C 组专家调用依据（各 expert_call 轮原始输出）**

- turn 1 tool=`probe` context=investigation phase=investigation
```text
<planning>
Suspected Region: none
Visual Observation: 图像前景为模糊的绿色苔藓状地面，中景有由彩色乐高积木（绿色树状结构、黑色块、黄色块等）组成的微型场景，背景为纯白色。整体景深较浅，前景虚化，中景主体相对清晰，但边缘有轻微模糊和不自然的过渡。乐高积木的纹理和边缘在部分区域显得过于平滑或与背景融合，缺乏真实微小物体应有的细微纹理和阴影变化。背景纯白，无任何环境或光源痕迹，与前景的自然苔藓和乐高积木的“人造”质感形成对比。
Suspected Anomalies: 乐高积木的边缘与背景过渡不自然，部分积木表面纹理过于均匀，缺乏真实材质的微小瑕疵或阴影变化。前景苔藓的模糊与中景积木的清晰度对比强烈，可能暗示后期合成或景深处理异常。背景纯白，无环境或光源痕迹，可能为后期添加或AI生成背景。
Tool Target & Hypothesis: <call_probe></call_probe> —— 由于图像整体呈现“人造”与“自然”混合的不协调感，且背景纯白无环境痕迹，初步怀疑图像整体为AI生成或局部篡改，需先通过PROBE判断整体真伪，再决定是否需要局部编辑调查。
</planning>
<call_probe></call_probe>
```

- turn 4 tool=`trufor` context=review_investigation phase=investigation
```text
<planning>
Suspected Region: none
Visual Observation: 图像前景为模糊的绿色苔藓状地面，中景有由彩色乐高积木（绿色树状结构、黑色块、黄色块等）组成的微型场景，背景为纯白色。整体景深较浅，前景虚化，中景主体相对清晰，但边缘有轻微模糊和不自然的过渡。乐高积木的纹理和边缘在部分区域显得过于平滑或与背景融合，缺乏真实微小物体应有的细微纹理和阴影变化。背景纯白，无任何环境或光源痕迹，与前景的自然苔藓和乐高积木的“人造”质感形成对比。
Suspected Anomalies: 乐高积木的边缘与背景过渡不自然，部分积木表面纹理过于均匀，缺乏真实材质的微小瑕疵或阴影变化。前景苔藓的模糊与中景积木的清晰度对比强烈，可能暗示后期合成或景深处理异常。背景纯白，无环境或光源痕迹，可能为后期添加或AI生成背景。
Tool Target & Hypothesis: <call_trufor></call_trufor> —— 由于图像整体呈现“人造”与“自然”混合的不协调感，且背景纯白无环境痕迹，初步怀疑图像整体为AI生成或局部篡改，需调用TruFor进行局部编辑调查，以确认是否存在局部添加、删除或替换。
</planning>
<call_trufor></call_trufor>
```

- turn 5 tool=`pim` context=investigation phase=investigation
```text
<planning>
Suspected Region: [406, 365, 652, 529]
Visual Observation: 原图中该区域为乐高积木与苔藓的交界处，积木边缘与苔藓纹理过渡不自然，部分积木表面纹理过于平滑，缺乏真实微小物体应有的细微纹理和阴影变化。TruFor异常图显示该区域为高响应（红色），可靠性图显示该区域可靠性为中等（0.546）。
Suspected Anomalies: 乐高积木与苔藓的过渡区域存在不自然的融合，部分积木表面纹理过于均匀，缺乏真实材质的微小瑕疵或阴影变化，可能暗示后期合成或局部编辑。
Tool Target & Hypothesis: <call_pim>[406, 365, 652, 529] —— 由于TruFor在该区域返回高响应（0.854）但可靠性中等（0.546），且原图中该区域存在不自然的过渡和纹理，需调用PIM对该区域进行复核，以确认是否存在局部编辑。
</planning>
<call_pim>[406, 365, 652, 529]</call_pim>
```

**C 组 LAST CHECK 反馈原文**

- round 0 turn 3 mode=normal types=['coverage_review'] allowed_tools=['trufor', 'pim']
```text
[System: LAST CHECK（返回调查阶段）：以下复核问题尚未解决。当前只允许一个动作：调用一个当前仍被允许且可用的专家（只输出一个 <call_x>，bbox 可选），或输出 <finish_investigation> 分别说明总体真实性与局部编辑两个调查目标为何已获足够证据/为何无需补测。本轮不要输出 <verdict>。补测后请重新评估两个独立调查目标，由你自主决定继续调用或再次输出 <finish_investigation>；若现有证据已能回答两个目标，无需机械调用全部剩余专家。
证据覆盖复核：
- 局部编辑问题尚无有效测量；请判断是否需要当前允许的局部专家补测（一位有效局部测量即可覆盖局部问题，不要求全部），以免仅因总体已 Fake 或肉眼无异常就跳过局部目标；若结束调查，请在 <finish_investigation> 说明局部目标的证据限制。
]
```

- round 1 turn 7 mode=final types=['local_closing'] allowed_tools=[]
```text
[System: LAST CHECK（正式裁决纯重写）：当前留在正式裁决阶段，只要求依据已有证据重新提交一个合法 <verdict>。请修正以下复核问题；不得编造未执行的测量。
局部结案复核：局部 Tampered 所引用候选的预计算 strong_candidate 均为 false。强候选只是证据强度标记，不直接决定标签：TruFor 强档要求自有区域响应≥0.75 且同区可靠性≥0.60；PIM 强响应要求自有区域响应≥0.90（PIM 无可靠性图，高响应不等同于高可靠性）。若保留 Tampered，请逐项引用候选的响应、可靠性、strong_candidate 与 strength_basis，并说明除该非强候选外还有哪些有效证据（原图具体结构、同区或其他专家响应等）足以支持局部编辑；若没有足够证据，请改为 Uncertain 或 Not tampered。没有找到自然结构解释本身不能把弱证据升级为强证据。 当前为正式裁决纯重写轮，不能补测。请仅依据已有证据重新提交合法 <verdict>，按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id，并说明候选的 strong_candidate/strength_basis 与除该候选外仍有哪些有效证据足以支持 Tampered；不采纳则说明原图中哪个具体结构能解释该候选，或将局部改为 Uncertain（证据不足/疑点未解）或 Not tampered（已排除）。不得把已测工具写成未调用，也不得编造未执行的测量。最终结论仍由你决定。
]
```

**C 组及 B 组主要证据摘要**

- B：`[{"evidence_id": "E-9cd887aa4a", "source": "probe_dino_expert", "tool": "probe", "status": "measured", "raw_metric": 0.999817, "strength": 0.9998, "support": "AI-generated", "map_stats": null, "top_candidates": []}, {"evidence_id": "E-7128aa3b2f", "source": "trufor_expert", "tool": "trufor", "status": "measured", "raw_metric": 0.857823, "strength": 0.8578, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9907007217407227, "anomaly_peak_normalized_1000": [522, 428], "high_response_fraction": 0.02365579044117647, "confidence_mean": 0.9458326385623557, "low_confidence_fraction": 0.012189797794117647}, "top_candidates": [{"candidate_id": "c1", "bbox": [406, 365, 652, 529], "sources": ["trufor"], "mean_response": 0.853942, "reliability": 0.545521, "area_fraction": 0.023656, "strong_candidate": null, "strength_basis": null}]}, {"evidence_id": "E-5cecfa3111", "source": "pim_expert", "tool": "pim", "status": "measured", "raw_metric": null, "strength": 0.009, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.7215686440467834, "anomaly_peak_normalized_1000": [553, 460], "high_response_fraction": 0.008995863970588235}, "top_candidates": [{"candidate_id": "c1", "bbox": [406, 365, 652, 529], "sources": ["pim", "trufor"], "mean_response": 0.853942, "reliability": 0.545881, "area_fraction": 0.023679, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [562, 518, 570, 526], "sources": ["pim"], "mean_response": 0.511765, "reliability": null, "area_fraction": 6.9e-05, "strong_candidate": null, "strength_basis": null}]}]`

- C：`[{"evidence_id": "E-9cd887aa4a", "source": "probe_dino_expert", "tool": "probe", "status": "measured", "raw_metric": 0.999817, "strength": 0.9998, "support": "AI-generated", "map_stats": null, "top_candidates": []}, {"evidence_id": "E-7128aa3b2f", "source": "trufor_expert", "tool": "trufor", "status": "measured", "raw_metric": 0.857823, "strength": 0.8578, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9907007217407227, "anomaly_peak_normalized_1000": [522, 428], "high_response_fraction": 0.02365579044117647, "confidence_mean": 0.9458326385623557, "low_confidence_fraction": 0.012189797794117647}, "top_candidates": [{"candidate_id": "c1", "bbox": [406, 365, 652, 529], "sources": ["trufor"], "mean_response": 0.853942, "reliability": 0.545521, "area_fraction": 0.023656, "strong_candidate": null, "strength_basis": null}]}, {"evidence_id": "E-5cecfa3111", "source": "pim_expert", "tool": "pim", "status": "measured", "raw_metric": null, "strength": 0.009, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.7215686440467834, "anomaly_peak_normalized_1000": [553, 460], "high_response_fraction": 0.008995863970588235}, "top_candidates": [{"candidate_id": "c1", "bbox": [406, 365, 652, 529], "sources": ["pim", "trufor"], "mean_response": 0.853942, "reliability": 0.545881, "area_fraction": 0.023679, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [562, 518, 570, 526], "sources": ["pim"], "mean_response": 0.511765, "reliability": null, "area_fraction": 6.9e-05, "strong_candidate": null, "strength_basis": null}]}]`

### 重点样本 `eb_gen_024_cat__original`
- 重点原因：EditBench 024：局部主动调查是否改善局部判断
- **A**：裁决 `Fake/Uncertain`（overall_correct=True, local_correct=False）；顺序 `probe→trufor`；调用/轮次 2/5；首次 finish 前 `—`；首次正式裁决 Fake/Uncertain (g=Measured, l=Unmeasured)；LAST CHECK：`coverage_review×1; local_closing×1`。
- **B**：裁决 `Fake/Not tampered`（overall_correct=True, local_correct=True）；顺序 `probe→trufor→pim`；调用/轮次 3/9；首次 finish 前 `probe`；首次正式裁决 Fake/Uncertain (g=Measured, l=Unmeasured)；LAST CHECK：`R1@t3 返回调查(coverage_review)；R2@t7 纯重写(candidate_exclusion)；R3@t8 纯重写(candidate_exclusion)`。
- **C**：裁决 `Fake/Not tampered`（overall_correct=True, local_correct=True）；顺序 `probe→trufor→pim`；调用/轮次 3/7；首次 finish 前 `probe→trufor→pim`；首次正式裁决 Fake/Not tampered (g=Measured, l=Measured)；LAST CHECK：`R1@t5 纯重写(candidate_exclusion)；R2@t6 纯重写(candidate_exclusion)`。

**C 组实际 MLLM 首次 finish 原文**
```text
<reasoning>
PROBE返回的原始分数为0.7546，位于[0.6,0.8)区间（较高），显著高于0.5阈值，表明该图像整体AI生成嫌疑较强，可支持整体Fake结论。

局部编辑调查方面，TruFor返回图级异常分数0.3692（图级异常信号偏弱），但其候选c2（bbox [946, 856, 996, 990]）在右下角“Imagen”水印区域显示高响应（mean_response=0.762，区域响应明显），且同区可靠性高达0.922（高）。PIM在相同区域（bbox [947, 872, 983, 990]）也检测到高响应（peak_response=0.905882），与TruFor响应区域有显著重叠（mask IoU=0.528），形成同区响应。该区域为“Imagen”水印，属于非内容结构（可见水印），根据规则，该候选应标记为“可解释”，排除其作为局部编辑证据。

因此，尽管TruFor和PIM在右下角水印区域均检测到高响应，但该响应可由“Imagen”水印结构解释，不构成局部内容编辑。图像中无其他强响应候选或可解释的局部编辑痕迹，TruFor的c1（全图响应）虽响应高但同区可靠性中等（0.406），且覆盖范围广，不足以支持局部Tampered。

综上，整体真伪已由PROBE支持Fake，局部编辑调查已通过TruFor和PIM完成，但所有高响应均可由水印结构解释，不支持局部Tampered。剩余工具无用，可结束调查。
</reasoning>
<finish_investigation>
整体真伪：PROBE返回原始分数0.7546（[0.6,0.8)区间），显著高于0.5阈值，支持整体Fake结论。

局部编辑：TruFor和PIM在右下角“Imagen”水印区域检测到高响应，但该区域为可见水印，属于非内容结构，根据规则应标记为“可解释”，排除其作为局部编辑证据。图像中无其他强响应候选或可解释的局部编辑痕迹，TruFor的c1（全图响应）虽响应高但同区可靠性中等（0.406），不足以支持局部Tampered。因此，局部编辑调查支持Not tampered。

剩余工具：无剩余专家可调用，且当前证据已充分回答整体真伪和局部编辑问题，无需继续调查。
</finish_investigation>
```

**C 组专家调用依据（各 expert_call 轮原始输出）**

- turn 1 tool=`probe` context=investigation phase=investigation
```text
<planning>
Suspected Region: none
Visual Observation: 图像显示四只橘猫围绕一个黑色托盘，托盘上摆放着多个白色奶油小蛋糕，蛋糕顶部有红色装饰物。地面为浅色，散落着粉色心形图案。右下角有“Imagen”水印。整体画面色彩饱和，猫的毛发纹理清晰，蛋糕细节丰富，光影自然。
Suspected Anomalies: 无明显可见的图像伪影、压缩块或传感器噪声。右下角“Imagen”水印为AI生成图像常见标识，但未见明显内容编辑痕迹。
Tool Target & Hypothesis: <call_probe></call_probe> —— 首先评估图像整体真伪，PROBE作为全局工具可提供AI生成倾向性判断，为后续局部调查提供基础。
</planning>
<call_probe></call_probe>
```

- turn 2 tool=`trufor` context=investigation phase=investigation
```text
<reasoning>
PROBE返回的原始分数为0.7546，位于[0.6,0.8)区间（较高），显著高于0.5阈值，表明该图像整体AI生成嫌疑较强，可支持整体Fake结论。但PROBE仅评估全局真伪，不涉及局部编辑，因此需继续调查局部内容编辑问题。

当前局部调查尚未测量，需判断是否需要调用TruFor或PIM。图像右下角存在“Imagen”水印，这是AI生成图像常见标识，但水印本身不属于内容编辑（局部添加/删除/替换），因此不影响局部编辑判断。图像中无明显可见的局部编辑痕迹（如异常边缘、纹理不连续、光影不自然等），但局部编辑可能肉眼难辨，需调用局部工具验证。

TruFor和PIM均可用于局部编辑调查，但TruFor提供分数+异常图+置信图，信息更全面；PIM仅提供异常图，适合快速定位可疑区域。由于图像整体AI生成嫌疑已较强，且无明显局部编辑痕迹，可优先调用TruFor进行局部调查，若其结果支持局部未编辑，则可结束调查。

调用TruFor后，将评估其返回的局部编辑分数、异常图和置信图，判断是否存在局部内容编辑。若TruFor返回高置信度且异常图显示无编辑痕迹，则可支持局部Not tampered；若异常图显示高响应且置信度高，则支持局部Tampered。若TruFor结果不足以判断，可再调用PIM进行二次验证。

当前调查状态：整体真伪已由PROBE支持Fake，局部编辑尚未测量，需调用TruFor进行局部调查。
</reasoning>
<call_trufor></call_trufor>
```

- turn 3 tool=`pim` context=investigation phase=investigation
```text
<planning>
Suspected Region: none
Visual Observation: 图像显示四只橘猫围绕一个黑色托盘，托盘上摆放着多个白色奶油小蛋糕，蛋糕顶部有红色装饰物。地面为浅色，散落着粉色心形图案。右下角有“Imagen”水印。整体画面色彩饱和，猫的毛发纹理清晰，蛋糕细节丰富，光影自然。
Suspected Anomalies: 无明显可见的图像伪影、压缩块或传感器噪声。右下角“Imagen”水印为AI生成图像常见标识，但未见明显内容编辑痕迹。
Tool Target & Hypothesis: <call_pim></call_pim> —— 调用PIM进行局部编辑调查，PIM仅提供异常图，可快速定位可疑区域。TruFor已返回异常图和置信图，但其响应区域（c1）同区可靠性为中等（0.406），且覆盖全图，需PIM复核是否在相同区域有高响应。
</planning>
<call_pim></call_pim>
```

**C 组 LAST CHECK 反馈原文**

- round 0 turn 5 mode=final types=['candidate_exclusion'] allowed_tools=[]
```text
[System: LAST CHECK（正式裁决纯重写）：当前留在正式裁决阶段，只要求依据已有证据重新提交一个合法 <verdict>。请修正以下复核问题；不得编造未执行的测量。
Not tampered 候选复核：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [27, 0, 1000, 1000]，来源 trufor，可靠性 0.406118）；c2（bbox [946, 856, 996, 990]，来源 pim/trufor，可靠性 0.921661）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前为正式裁决纯重写轮，不能补测。请仅依据已有证据重新提交合法 <verdict>，逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区；不得编造未执行的测量。
]
```

- round 1 turn 6 mode=final types=['candidate_exclusion'] allowed_tools=[]
```text
[System: LAST CHECK（正式裁决纯重写）：当前留在正式裁决阶段，只要求依据已有证据重新提交一个合法 <verdict>。请修正以下复核问题；不得编造未执行的测量。
Not tampered 候选复核：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [27, 0, 1000, 1000]，来源 trufor，可靠性 0.406118）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前为正式裁决纯重写轮，不能补测。请仅依据已有证据重新提交合法 <verdict>，逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区；不得编造未执行的测量。
]
```

**C 组及 B 组主要证据摘要**

- B：`[{"evidence_id": "E-1e699b5a1b", "source": "probe_dino_expert", "tool": "probe", "status": "measured", "raw_metric": 0.754647, "strength": 0.7546, "support": "AI-generated", "map_stats": null, "top_candidates": []}, {"evidence_id": "E-a93c612664", "source": "trufor_expert", "tool": "trufor", "status": "measured", "raw_metric": 0.369151, "strength": 0.3692, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9805610775947571, "anomaly_peak_normalized_1000": [585, 612], "high_response_fraction": 0.5238962173461914, "confidence_mean": 0.677147442003033, "low_confidence_fraction": 0.4482851028442383}, "top_candidates": [{"candidate_id": "c1", "bbox": [27, 0, 1000, 1000], "sources": ["trufor"], "mean_response": 0.829808, "reliability": 0.406118, "area_fraction": 0.518466, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [946, 856, 996, 990], "sources": ["trufor"], "mean_response": 0.761987, "reliability": 0.921513, "area_fraction": 0.004653, "strong_candidate": null, "strength_basis": null}]}, {"evidence_id": "E-0f7eaa9c60", "source": "pim_expert", "tool": "pim", "status": "measured", "raw_metric": null, "strength": 0.003, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9058823585510254, "anomaly_peak_normalized_1000": [973, 926], "high_response_fraction": 0.0029554367065429688}, "top_candidates": [{"candidate_id": "c1", "bbox": [27, 0, 1000, 1000], "sources": ["trufor"], "mean_response": 0.829808, "reliability": 0.406118, "area_fraction": 0.518466, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [946, 856, 996, 990], "sources": ["pim", "trufor"], "mean_response": 0.761987, "reliability": 0.921661, "area_fraction": 0.004784, "strong_candidate": null, "strength_basis": null}]}]`

- C：`[{"evidence_id": "E-1e699b5a1b", "source": "probe_dino_expert", "tool": "probe", "status": "measured", "raw_metric": 0.754647, "strength": 0.7546, "support": "AI-generated", "map_stats": null, "top_candidates": []}, {"evidence_id": "E-a93c612664", "source": "trufor_expert", "tool": "trufor", "status": "measured", "raw_metric": 0.369151, "strength": 0.3692, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9805610775947571, "anomaly_peak_normalized_1000": [585, 612], "high_response_fraction": 0.5238962173461914, "confidence_mean": 0.677147442003033, "low_confidence_fraction": 0.4482851028442383}, "top_candidates": [{"candidate_id": "c1", "bbox": [27, 0, 1000, 1000], "sources": ["trufor"], "mean_response": 0.829808, "reliability": 0.406118, "area_fraction": 0.518466, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [946, 856, 996, 990], "sources": ["trufor"], "mean_response": 0.761987, "reliability": 0.921513, "area_fraction": 0.004653, "strong_candidate": null, "strength_basis": null}]}, {"evidence_id": "E-0f7eaa9c60", "source": "pim_expert", "tool": "pim", "status": "measured", "raw_metric": null, "strength": 0.003, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9058823585510254, "anomaly_peak_normalized_1000": [973, 926], "high_response_fraction": 0.0029554367065429688}, "top_candidates": [{"candidate_id": "c1", "bbox": [27, 0, 1000, 1000], "sources": ["trufor"], "mean_response": 0.829808, "reliability": 0.406118, "area_fraction": 0.518466, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [946, 856, 996, 990], "sources": ["pim", "trufor"], "mean_response": 0.761987, "reliability": 0.921661, "area_fraction": 0.004784, "strong_candidate": null, "strength_basis": null}]}]`

### 重点样本 `eb_gen_024_cat__edited`
- 重点原因：EditBench 024 edited：是否改善或退化局部检出/定位
- **A**：裁决 `Fake/Tampered`（overall_correct=True, local_correct=True）；顺序 `probe→trufor`；调用/轮次 2/5；首次 finish 前 `—`；首次正式裁决 Fake/Uncertain (g=Measured, l=Unmeasured)；LAST CHECK：`closing_consistency×1; coverage_review×1; local_closing×1`。
- **B**：裁决 `Fake/Uncertain`（overall_correct=True, local_correct=False）；顺序 `probe→trufor→pim`；调用/轮次 3/8；首次 finish 前 `probe`；首次正式裁决 Fake/Uncertain (g=Measured, l=Unmeasured)；LAST CHECK：`R1@t3 返回调查(coverage_review)；R2@t7 纯重写(local_closing)`。
- **C**：裁决 `Fake/Tampered`（overall_correct=True, local_correct=True）；顺序 `probe→trufor→pim`；调用/轮次 3/7；首次 finish 前 `probe→trufor→pim`；首次正式裁决 Fake/Tampered (g=Measured, l=Measured)；LAST CHECK：`R1@t5 纯重写(local_closing)`。

**C 组实际 MLLM 首次 finish 原文**
```text
<reasoning>
PROBE返回的原始分数为0.8938，位于[0.8,1.0]高分段，显著增强整图AI生成嫌疑，可支持整体Fake结论。该分数为模型自身未校准的AI生成类预测概率，非校准后置信度，但其高分段已足够支持整体Fake判断。图像中存在多个疑似AI生成特征（如水印、蛋糕装饰物不自然、猫尾与地面过渡不协调），与PROBE高分结果一致。

局部内容编辑调查已完成。TruFor返回的局部篡改检测分数为0.5006（接近图级判别阈值），但其主要候选c1（[17, 0, 973, 670]）区域响应明显（0.798），同区可靠性中等（0.435）。PIM在该区域未提供佐证，但其高响应区域（[490, 245, 983, 990]）与TruFor候选c1部分重叠，且PIM响应峰值0.9294，可作为局部异常证据。结合原图内容（猫尾与地面过渡不自然、蛋糕装饰物颜色与质感不自然、右下角水印字体边缘略显AI生成特征），TruFor与PIM的异常响应区域均指向图像中存在局部编辑。

因此，整体Fake结论已由PROBE支持，局部编辑调查也已完成，且有TruFor与PIM的异常响应区域支持局部Tampered。剩余工具已全部调用，无进一步调查必要。
</reasoning>
<finish_investigation>
整体Fake支持：PROBE原始分数0.8938位于[0.8,1.0]高分段，显著增强整图AI生成嫌疑，可支持整体Fake结论。图像中存在多个疑似AI生成特征（如水印、蛋糕装饰物不自然、猫尾与地面过渡不协调），与PROBE高分结果一致。

局部编辑支持：TruFor返回的局部篡改检测分数为0.5006（接近图级判别阈值），但其主要候选c1（[17, 0, 973, 670]）区域响应明显（0.798），同区可靠性中等（0.435）。PIM在该区域未提供佐证，但其高响应区域（[490, 245, 983, 990]）与TruFor候选c1部分重叠，且PIM响应峰值0.9294，可作为局部异常证据。结合原图内容（猫尾与地面过渡不自然、蛋糕装饰物颜色与质感不自然、右下角水印字体边缘略显AI生成特征），TruFor与PIM的异常响应区域均指向图像中存在局部编辑。

剩余工具已全部调用，无进一步调查必要。
</finish_investigation>
```

**C 组专家调用依据（各 expert_call 轮原始输出）**

- turn 1 tool=`probe` context=investigation phase=investigation
```text
<planning>
Suspected Region: none
Visual Observation: 图像展示三只橘猫围绕一个装满小蛋糕的托盘，背景为蓝色地面和带粉色波点的桌布。猫的毛发纹理细腻，但部分区域（如右下角猫尾、蛋糕装饰）存在不自然的光泽和边缘模糊。蛋糕上的红色装饰物颜色过于饱和且形状略显重复，部分边缘有轻微融化或涂抹感。右下角有“Imagen”水印，字体边缘略显不自然。
Suspected Anomalies: 蛋糕装饰物颜色与质感不自然，猫尾与地面接触处有轻微不协调的阴影与边缘过渡，右下角水印字体边缘略显AI生成特征。
Tool Target & Hypothesis: <call_probe></call_probe> —— 优先评估图像整体是否为AI生成，因为图像中存在多个疑似AI生成的特征（如水印、不自然的装饰物、猫尾与地面的过渡），PROBE可提供全局AI生成倾向的初步判断，为后续局部编辑调查提供方向。
</planning>
<call_probe></call_probe>
```

- turn 2 tool=`trufor` context=investigation phase=investigation
```text
<reasoning>
PROBE返回的原始分数为0.8938，位于[0.8,1.0]高分段，显著增强整图AI生成嫌疑，可支持整体Fake结论。该分数为模型自身未校准的AI生成类预测概率，非校准后置信度，但其高分段已足够支持整体Fake判断。图像中存在多个疑似AI生成特征（如水印、蛋糕装饰物不自然、猫尾与地面过渡不协调），与PROBE高分结果一致。

局部内容编辑调查尚未进行。虽然PROBE高分支持整体Fake，但局部编辑（如添加、删除、替换）仍需独立调查。图像中右下角“Imagen”水印、蛋糕装饰物、猫尾与地面过渡等区域存在可疑点，需调用局部工具（TruFor或PIM）进行验证。当前未调用任何局部工具，且图像中存在多个可疑区域，局部调查尚未完成。

剩余工具TruFor和PIM均可用于局部编辑调查。TruFor可提供局部编辑分数及异常/置信图，PIM可提供异常热图。由于PROBE已支持整体Fake，局部编辑调查是独立目标，必须完成。调用TruFor或PIM可提供局部编辑证据，且图像中存在多个可疑区域，局部调查仍需继续。

因此，应继续调查局部内容编辑，调用TruFor或PIM。由于PROBE已支持整体Fake，局部编辑调查是独立目标，必须完成。调用TruFor或PIM可提供局部编辑证据，且图像中存在多个可疑区域，局部调查仍需继续。
</reasoning>
<call_trufor></call_trufor>
```

- turn 3 tool=`pim` context=investigation phase=investigation
```text
<planning>
Suspected Region: [17, 0, 973, 670] (c1)
Visual Observation: 原图中该区域包含两只猫、蛋糕托盘及部分背景。猫的毛发纹理细腻，但猫尾与地面接触处阴影过渡不自然，蛋糕装饰物颜色过于饱和且形状略显重复。右下角“Imagen”水印字体边缘略显不自然。
Suspected Anomalies: 猫尾与地面接触处阴影过渡不自然，蛋糕装饰物颜色与质感不自然，右下角水印字体边缘略显AI生成特征。
Tool Target & Hypothesis: <call_pim>[17, 0, 973, 670] —— 该区域是TruFor的高响应候选（响应0.798，可靠性0.435），但可靠性中等。PIM可提供该区域的异常热图，若其响应高且与原图内容一致，可独立支持局部Tampered。若PIM响应低或无响应，可进一步确认TruFor的证据是否足够。
</planning>
<call_pim>[17, 0, 973, 670]</call_pim>
```

**C 组 LAST CHECK 反馈原文**

- round 0 turn 5 mode=final types=['local_closing'] allowed_tools=[]
```text
[System: LAST CHECK（正式裁决纯重写）：当前留在正式裁决阶段，只要求依据已有证据重新提交一个合法 <verdict>。请修正以下复核问题；不得编造未执行的测量。
局部结案复核：局部 Tampered 所引用候选的预计算 strong_candidate 均为 false。强候选只是证据强度标记，不直接决定标签：TruFor 强档要求自有区域响应≥0.75 且同区可靠性≥0.60；PIM 强响应要求自有区域响应≥0.90（PIM 无可靠性图，高响应不等同于高可靠性）。若保留 Tampered，请逐项引用候选的响应、可靠性、strong_candidate 与 strength_basis，并说明除该非强候选外还有哪些有效证据（原图具体结构、同区或其他专家响应等）足以支持局部编辑；若没有足够证据，请改为 Uncertain 或 Not tampered。没有找到自然结构解释本身不能把弱证据升级为强证据。 当前为正式裁决纯重写轮，不能补测。请仅依据已有证据重新提交合法 <verdict>，按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id，并说明候选的 strong_candidate/strength_basis 与除该候选外仍有哪些有效证据足以支持 Tampered；不采纳则说明原图中哪个具体结构能解释该候选，或将局部改为 Uncertain（证据不足/疑点未解）或 Not tampered（已排除）。不得把已测工具写成未调用，也不得编造未执行的测量。最终结论仍由你决定。
]
```

**C 组及 B 组主要证据摘要**

- B：`[{"evidence_id": "E-048416eefb", "source": "probe_dino_expert", "tool": "probe", "status": "measured", "raw_metric": 0.893823, "strength": 0.8938, "support": "AI-generated", "map_stats": null, "top_candidates": []}, {"evidence_id": "E-1193a6a5c6", "source": "trufor_expert", "tool": "trufor", "status": "measured", "raw_metric": 0.500623, "strength": 0.5006, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.991202712059021, "anomaly_peak_normalized_1000": [158, 416], "high_response_fraction": 0.48343658447265625, "confidence_mean": 0.6837937681857653, "low_confidence_fraction": 0.3906831741333008}, "top_candidates": [{"candidate_id": "c1", "bbox": [17, 0, 973, 670], "sources": ["trufor"], "mean_response": 0.79845, "reliability": 0.435222, "area_fraction": 0.281894, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [68, 513, 777, 1000], "sources": ["trufor"], "mean_response": 0.78848, "reliability": 0.410832, "area_fraction": 0.170992, "strong_candidate": null, "strength_basis": null}]}, {"evidence_id": "E-8aad6de6aa", "source": "pim_expert", "tool": "pim", "status": "measured", "raw_metric": null, "strength": 0.0165, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.929411768913269, "anomaly_peak_normalized_1000": [973, 925], "high_response_fraction": 0.01649951934814453}, "top_candidates": [{"candidate_id": "c1", "bbox": [17, 0, 973, 670], "sources": ["trufor"], "mean_response": 0.79845, "reliability": 0.435222, "area_fraction": 0.281894, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [68, 513, 777, 1000], "sources": ["trufor"], "mean_response": 0.78848, "reliability": 0.410832, "area_fraction": 0.170992, "strong_candidate": null, "strength_basis": null}]}]`

- C：`[{"evidence_id": "E-048416eefb", "source": "probe_dino_expert", "tool": "probe", "status": "measured", "raw_metric": 0.893823, "strength": 0.8938, "support": "AI-generated", "map_stats": null, "top_candidates": []}, {"evidence_id": "E-1193a6a5c6", "source": "trufor_expert", "tool": "trufor", "status": "measured", "raw_metric": 0.500623, "strength": 0.5006, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.991202712059021, "anomaly_peak_normalized_1000": [158, 416], "high_response_fraction": 0.48343658447265625, "confidence_mean": 0.6837937681857653, "low_confidence_fraction": 0.3906831741333008}, "top_candidates": [{"candidate_id": "c1", "bbox": [17, 0, 973, 670], "sources": ["trufor"], "mean_response": 0.79845, "reliability": 0.435222, "area_fraction": 0.281894, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [68, 513, 777, 1000], "sources": ["trufor"], "mean_response": 0.78848, "reliability": 0.410832, "area_fraction": 0.170992, "strong_candidate": null, "strength_basis": null}]}, {"evidence_id": "E-8aad6de6aa", "source": "pim_expert", "tool": "pim", "status": "measured", "raw_metric": null, "strength": 0.0165, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.929411768913269, "anomaly_peak_normalized_1000": [973, 925], "high_response_fraction": 0.01649951934814453}, "top_candidates": [{"candidate_id": "c1", "bbox": [17, 0, 973, 670], "sources": ["trufor"], "mean_response": 0.79845, "reliability": 0.435222, "area_fraction": 0.281894, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [68, 513, 777, 1000], "sources": ["trufor"], "mean_response": 0.78848, "reliability": 0.410832, "area_fraction": 0.170992, "strong_candidate": null, "strength_basis": null}]}]`

### 重点样本 `eb_gen_026_bird__original`
- 重点原因：EditBench 026：局部主动调查是否改善局部判断
- **A**：裁决 `Fake/Not tampered`（overall_correct=True, local_correct=True）；顺序 `probe→trufor→pim`；调用/轮次 3/7；首次 finish 前 `—`；首次正式裁决 Fake/Uncertain (g=Measured, l=Unmeasured)；LAST CHECK：`coverage_review×1; local_closing×2; candidate_exclusion×1`。
- **B**：裁决 `Fake/Not tampered`（overall_correct=True, local_correct=True）；顺序 `probe→trufor→pim`；调用/轮次 3/8；首次 finish 前 `probe`；首次正式裁决 Fake/Not tampered (g=Measured, l=Unmeasured)；LAST CHECK：`R1@t3 返回调查(coverage_review)；R2@t7 纯重写(candidate_exclusion)`。
- **C**：裁决 `Fake/Uncertain`（overall_correct=True, local_correct=False）；顺序 `probe→trufor→pim`；调用/轮次 3/7；首次 finish 前 `probe`；首次正式裁决 Fake/Uncertain (g=Measured, l=Unmeasured)；LAST CHECK：`R1@t3 返回调查(closing_consistency+coverage_review)`。

**C 组实际 MLLM 首次 finish 原文**
```text
<reasoning>
PROBE返回的原始分数为0.9805，位于[0.8,1.0]高分区间，显著增强整图AI生成嫌疑，足以支持整体Fake判断。该分数为模型自身未校准的AI生成预测概率，非项目数据校准概率，但其高分区间在本项目验证数据上表现良好（AUROC 0.986），可作为整体真伪的可靠依据。图像中主体生物形态异常（鸟形结构在水下环境不合常理），与高分AI生成判断一致，但未提供局部编辑证据。当前未调用任何局部工具，需进一步调查是否存在局部内容编辑（如添加、删除或替换），因为AI生成图像可能包含后期局部编辑，且用户明确要求独立调查局部编辑。尽管整体Fake已由PROBE支持，局部编辑调查仍需完成。当前剩余工具为TruFor和PIM，均具备局部编辑检测能力，且图像中主体生物区域存在明显异常，是潜在的局部编辑区域。调用TruFor或PIM可提供局部编辑证据，若其检测到异常区域，可进一步确认局部编辑是否存在及定位。若局部工具未发现异常，可结束调查。当前无其他工具可替代，且PROBE已提供整体Fake证据，局部调查是独立目标，必须完成。因此，应继续调查局部编辑。
</reasoning>
<finish_investigation>
整体真伪目标：PROBE返回高分（0.9805，[0.8,1.0]区间），显著支持整体Fake判断，且该分数在本项目验证数据上表现良好（AUROC 0.986），可作为可靠依据。局部内容编辑目标：尚未调查，图像中主体生物区域存在明显异常（鸟形结构在水下环境不合常理），需调用局部工具（TruFor或PIM）确认是否存在局部编辑。剩余工具TruFor和PIM均具备局部编辑检测能力，且图像中主体生物区域是潜在的局部编辑区域，调用它们可提供局部编辑证据。若局部工具未发现异常，可结束调查。当前无其他工具可替代，且PROBE已提供整体Fake证据，局部调查是独立目标，必须完成。因此，应继续调查局部编辑。
</finish_investigation>
```

**C 组专家调用依据（各 expert_call 轮原始输出）**

- turn 1 tool=`probe` context=investigation phase=investigation
```text
<planning>
Suspected Region: none
Visual Observation: 图像展示了一个水下珊瑚礁场景，主体是一只通体鲜黄色、外形类似鸟类的生物，正游弋于珊瑚丛中。该生物具有明显的羽毛状结构和鸟喙，但其形态与水生生物特征不符，尾部呈放射状分叉，整体轮廓过于光滑且缺乏水下生物应有的鳞片或皮肤纹理。背景为典型的珊瑚礁环境，包含多种形态的珊瑚和岩石，水体呈蓝色渐变，右下角有“Imagen”水印。图像整体色彩饱和度高，光影过渡自然，但主体生物的形态与环境存在明显不协调。
Suspected Anomalies: 主体生物形态异常，其“鸟”形结构在水下环境中不合常理，且其边缘过于平滑、缺乏真实水下生物的细节纹理。右下角“Imagen”水印可能为AI生成模型标识，但其位置和样式与真实水印存在差异。图像整体视觉上无明显压缩块或传感器噪声，但主体生物的“非水生”特征引发对AI生成或局部编辑的怀疑。
Tool Target & Hypothesis: <call_probe></call_probe> —— 首先评估图像整体是否为AI生成，因为主体生物形态异常，可能为AI生成图像。PROBE作为全局工具，可提供整体真伪判断，为后续局部编辑调查提供基础。
</planning>
<call_probe></call_probe>
```

- turn 4 tool=`trufor` context=review_investigation phase=investigation
```text
<planning>
Suspected Region: [0, 0, 1000, 1000]
Visual Observation: 图像主体为一只通体鲜黄色、外形类似鸟类的生物，其形态与水下环境严重不符，具有明显的羽毛状结构和鸟喙，尾部呈放射状分叉，整体轮廓过于光滑，缺乏真实水下生物应有的鳞片或皮肤纹理。背景为典型的珊瑚礁环境，包含多种形态的珊瑚和岩石，水体呈蓝色渐变，右下角有“Imagen”水印。图像整体色彩饱和度高，光影过渡自然，但主体生物的“非水生”特征引发对AI生成或局部编辑的怀疑。
Suspected Anomalies: 主体生物形态异常，其“鸟”形结构在水下环境中不合常理，且其边缘过于平滑、缺乏真实水下生物的细节纹理。右下角“Imagen”水印可能为AI生成模型标识，但其位置和样式与真实水印存在差异。图像整体视觉上无明显压缩块或传感器噪声，但主体生物的“非水生”特征引发对AI生成或局部编辑的怀疑。
Tool Target & Hypothesis: <call_trufor></call_trufor> —— 调用TruFor进行局部编辑检测，因为图像中主体生物区域存在明显异常，是潜在的局部编辑区域。TruFor可提供局部编辑证据，确认是否存在局部编辑及定位。
</planning>
<call_trufor></call_trufor>
```

- turn 5 tool=`pim` context=investigation phase=investigation
```text
<planning>
Suspected Region: [731, 114, 983, 593]（c1候选区域）
Visual Observation: 该区域位于图像中上部，主体生物的尾部和部分身体区域。原图中该区域呈现为鲜黄色、羽毛状结构，边缘过于平滑，缺乏真实水下生物的细节纹理。TruFor异常图显示该区域为红色高响应，可靠性图显示为中等可靠性（0.415），表明该区域存在局部异常，但可靠性中等，不足以独立支持局部Tampered。原图中该区域无明显水印、logo、时间戳、边框或文字，也无自然结构能解释该热区的位置和形状。
Suspected Anomalies: 该区域存在局部异常，但可靠性中等，不足以独立支持局部Tampered。原图中该区域无明显水印、logo、时间戳、边框或文字，也无自然结构能解释该热区的位置和形状。该区域的异常可能为AI生成模型的产物，而非局部编辑。
Tool Target & Hypothesis: <call_pim></call_pim> —— 调用PIM进行局部编辑检测，因为TruFor在该区域的响应为高响应（0.681），但可靠性中等（0.415），不足以独立支持局部Tampered。PIM可提供局部编辑证据，确认是否存在局部编辑及定位。
</planning>
<call_pim></call_pim>
```

**C 组 LAST CHECK 反馈原文**

- round 0 turn 3 mode=normal types=['closing_consistency', 'coverage_review'] allowed_tools=['trufor', 'pim']
```text
[System: LAST CHECK（返回调查阶段）：以下复核问题尚未解决。当前只允许一个动作：调用一个当前仍被允许且可用的专家（只输出一个 <call_x>，bbox 可选），或输出 <finish_investigation> 分别说明总体真实性与局部编辑两个调查目标为何已获足够证据/为何无需补测。本轮不要输出 <verdict>。补测后请重新评估两个独立调查目标，由你自主决定继续调用或再次输出 <finish_investigation>；若现有证据已能回答两个目标，无需机械调用全部剩余专家。
结案一致性复核：结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但尚未调用它。请分别评估两个独立调查目标：若该测量可能实质改变总体真实性或局部编辑判断/定位，输出一个当前允许的对应 <call_x>；若无需补测，请输出 <finish_investigation> 说明现有证据为何足以回答两个目标，以及该测量为何不会改变相关判断。
证据覆盖复核：
- 局部编辑问题尚无有效测量；请判断是否需要当前允许的局部专家补测（一位有效局部测量即可覆盖局部问题，不要求全部），以免仅因总体已 Fake 或肉眼无异常就跳过局部目标；若结束调查，请在 <finish_investigation> 说明局部目标的证据限制。
]
```

**C 组及 B 组主要证据摘要**

- B：`[{"evidence_id": "E-6f461f9a6b", "source": "probe_dino_expert", "tool": "probe", "status": "measured", "raw_metric": 0.980495, "strength": 0.9805, "support": "AI-generated", "map_stats": null, "top_candidates": []}, {"evidence_id": "E-88988c98bc", "source": "trufor_expert", "tool": "trufor", "status": "measured", "raw_metric": 0.211231, "strength": 0.2112, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.995540201663971, "anomaly_peak_normalized_1000": [963, 865], "high_response_fraction": 0.06108283996582031, "confidence_mean": 0.9200042226995251, "low_confidence_fraction": 0.04791069030761719}, "top_candidates": [{"candidate_id": "c1", "bbox": [731, 114, 983, 593], "sources": ["trufor"], "mean_response": 0.680705, "reliability": 0.415422, "area_fraction": 0.054631, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [946, 854, 1000, 990], "sources": ["trufor"], "mean_response": 0.888823, "reliability": 0.656176, "area_fraction": 0.005825, "strong_candidate": null, "strength_basis": null}]}, {"evidence_id": "E-8f35ff150c", "source": "pim_expert", "tool": "pim", "status": "measured", "raw_metric": null, "strength": 0.0243, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9764705896377563, "anomaly_peak_normalized_1000": [972, 949], "high_response_fraction": 0.024283409118652344}, "top_candidates": [{"candidate_id": "c1", "bbox": [731, 114, 983, 593], "sources": ["trufor"], "mean_response": 0.680705, "reliability": 0.415422, "area_fraction": 0.054631, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [945, 854, 1000, 991], "sources": ["pim", "trufor"], "mean_response": 0.888823, "reliability": 0.656946, "area_fraction": 0.006004, "strong_candidate": null, "strength_basis": null}]}]`

- C：`[{"evidence_id": "E-6f461f9a6b", "source": "probe_dino_expert", "tool": "probe", "status": "measured", "raw_metric": 0.980495, "strength": 0.9805, "support": "AI-generated", "map_stats": null, "top_candidates": []}, {"evidence_id": "E-88988c98bc", "source": "trufor_expert", "tool": "trufor", "status": "measured", "raw_metric": 0.211231, "strength": 0.2112, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.995540201663971, "anomaly_peak_normalized_1000": [963, 865], "high_response_fraction": 0.06108283996582031, "confidence_mean": 0.9200042226995251, "low_confidence_fraction": 0.04791069030761719}, "top_candidates": [{"candidate_id": "c1", "bbox": [731, 114, 983, 593], "sources": ["trufor"], "mean_response": 0.680705, "reliability": 0.415422, "area_fraction": 0.054631, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [946, 854, 1000, 990], "sources": ["trufor"], "mean_response": 0.888823, "reliability": 0.656176, "area_fraction": 0.005825, "strong_candidate": null, "strength_basis": null}]}, {"evidence_id": "E-8f35ff150c", "source": "pim_expert", "tool": "pim", "status": "measured", "raw_metric": null, "strength": 0.0243, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9764705896377563, "anomaly_peak_normalized_1000": [972, 949], "high_response_fraction": 0.024283409118652344}, "top_candidates": [{"candidate_id": "c1", "bbox": [731, 114, 983, 593], "sources": ["trufor"], "mean_response": 0.680705, "reliability": 0.415422, "area_fraction": 0.054631, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [945, 854, 1000, 991], "sources": ["pim", "trufor"], "mean_response": 0.888823, "reliability": 0.656946, "area_fraction": 0.006004, "strong_candidate": null, "strength_basis": null}]}]`

### 重点样本 `eb_gen_026_bird__edited`
- 重点原因：EditBench 026 edited：局部检出/定位是否改善
- **A**：裁决 `Fake/Uncertain`（overall_correct=True, local_correct=False）；顺序 `probe→trufor→pim`；调用/轮次 3/6；首次 finish 前 `—`；首次正式裁决 Fake/Uncertain (g=Measured, l=Unmeasured)；LAST CHECK：`coverage_review×1; closing_consistency×1`。
- **B**：裁决 `Fake/Tampered`（overall_correct=True, local_correct=True）；顺序 `probe→trufor→pim`；调用/轮次 3/9；首次 finish 前 `probe`；首次正式裁决 Fake/Uncertain (g=Measured, l=Unmeasured)；LAST CHECK：`R1@t3 返回调查(coverage_review)；R2@t7 纯重写(candidate_exclusion)；R3@t8 纯重写(local_closing)`。
- **C**：裁决 `Fake/Not tampered`（overall_correct=True, local_correct=False）；顺序 `probe→trufor→pim`；调用/轮次 3/6；首次 finish 前 `probe→trufor→pim`；首次正式裁决 Fake/Not tampered (g=Measured, l=Measured)；LAST CHECK：`R1@t5 纯重写(candidate_exclusion)`。

**C 组实际 MLLM 首次 finish 原文**
```text
<reasoning>
PROBE返回的原始分数为0.9841，位于[0.8,1.0]高分区间，显著高于0.5阈值，强烈支持图像整体为AI生成（Fake）。该分数是模型对AI生成类的预测概率，未经本地校准，但其高分区间（[0.8,1.0]）明确表示大幅增强整图AI生成嫌疑，足以支持整体Fake结论。PROBE的测量范围为全局，不涉及局部编辑检测，因此不能排除局部编辑的可能性。

对于局部内容编辑目标，TruFor和PIM均已返回有效测量。TruFor返回的局部篡改检测分数为0.3771（图级异常信号偏弱），但其返回的候选c1（[63, 0, 1000, 823]）在该区域的响应为0.744（区域响应中等），同区可靠性为0.414（中等）。PIM返回的候选c2（[946, 856, 992, 991]）在该区域的响应为0.806（区域响应明显），且与TruFor的c2（[944, 854, 1000, 991]）在该区域的响应为0.815（区域响应明显），同区可靠性为0.635（较高），两者热区实际相交，mask IoU 0.826，可作为同区响应。PIM在原请求区域（对应候选c1）内实际响应为mean 0.023047、peak 0.588235、高响应占比 0.000231（187 px），但same_region_support=false，表明PIM在该区域的响应未与TruFor的c1形成同区支持。PIM全图实际高响应区域为[667, 379, 992, 991]，peak=0.972549。

综合来看，TruFor和PIM在图像右下角区域（[944, 854, 1000, 991]）均返回了高响应，且两者热区实际相交，mask IoU 0.826，可作为同区响应。该区域的原图内容为“Imagen”水印，但该水印是AI生成工具的标识，而非局部编辑的证据。图像中鸟的形态与背景珊瑚之间存在轻微边缘融合，但无明显添加或删除痕迹。因此，TruFor和PIM在该区域的高响应可能指向AI生成过程中的内容生成，而非局部编辑。

由于PROBE已提供足够支持整体Fake的证据，且局部编辑目标已通过TruFor和PIM的测量得到调查，因此可以结束调查。
</reasoning>
<finish_investigation>
支持整体Fake的证据：PROBE返回的原始分数为0.9841，位于[0.8,1.0]高分区间，显著高于0.5阈值，强烈支持图像整体为AI生成（Fake）。该分数是模型对AI生成类的预测概率，未经本地校准，但其高分区间（[0.8,1.0]）明确表示大幅增强整图AI生成嫌疑，足以支持整体Fake结论。

支持局部编辑的证据：TruFor和PIM均已返回有效测量。TruFor返回的候选c1（[63, 0, 1000, 823]）在该区域的响应为0.744（区域响应中等），同区可靠性为0.414（中等）。PIM返回的候选c2（[946, 856, 992, 991]）在该区域的响应为0.806（区域响应明显），且与TruFor的c2（[944, 854, 1000, 991]）在该区域的响应为0.815（区域响应明显），同区可靠性为0.635（较高），两者热区实际相交，mask IoU 0.826，可作为同区响应。PIM在原请求区域（对应候选c1）内实际响应为mean 0.023047、peak 0.588235、高响应占比 0.000231（187 px），但same_region_support=false，表明PIM在该区域的响应未与TruFor的c1形成同区支持。PIM全图实际高响应区域为[667, 379, 992, 991]，peak=0.972549。

限制局部编辑的证据：TruFor和PIM在图像右下角区域（[944, 854, 1000, 991]）均返回了高响应，且两者热区实际相交，mask IoU 0.826，可作为同区响应。该区域的原图内容为“Imagen”水印，但该水印是AI生成工具的标识，而非局部编辑的证据。图像中鸟的形态与背景珊瑚之间存在轻微边缘融合，但无明显添加或删除痕迹。因此，TruFor和PIM在该区域的高响应可能指向AI生成过程中的内容生成，而非局部编辑。

剩余工具：无剩余工具可调用。

调查已充分：PROBE已提供足够支持整体Fake的证据，且局部编辑目标已通过TruFor和PIM的测量得到调查，因此可以结束调查。
</finish_investigation>
```

**C 组专家调用依据（各 expert_call 轮原始输出）**

- turn 1 tool=`probe` context=investigation phase=investigation
```text
<planning>
Suspected Region: none
Visual Observation: 图像展示了一只鲜艳的黄色鸟类在珊瑚礁环境中，背景为蓝色海水和多种珊瑚。鸟的形态具有明显的羽毛结构，但其整体形态与真实鸟类在水下环境中的物理特性不符，例如其翅膀和尾羽的形态过于夸张且缺乏水下环境应有的折射和模糊效果。图像右下角有“Imagen”水印，表明可能由AI生成工具生成。图像中鸟的轮廓与背景珊瑚之间存在轻微的边缘融合现象，但无明显添加或删除的痕迹。
Suspected Anomalies: 鸟的形态与真实水下生物不符，颜色过于饱和且缺乏自然的水下散射效果。鸟的轮廓与背景珊瑚之间存在轻微的边缘融合现象，但无明显添加或删除的痕迹。
Tool Target & Hypothesis: <call_probe></call_probe> —— 用于初步判断图像整体是否为AI生成，因为图像中存在明显的AI生成特征（如超现实的鸟类形态和饱和色彩），需要先确认整体真伪。
</planning>
<call_probe></call_probe>
```

- turn 2 tool=`trufor` context=investigation phase=investigation
```text
<reasoning>
PROBE返回的原始分数为0.9841，位于[0.8,1.0]高分区间，显著高于0.5阈值，强烈支持图像整体为AI生成（Fake）。该分数是模型对AI生成类的预测概率，未经本地校准，但其高分区间（[0.8,1.0]）明确表示大幅增强整图AI生成嫌疑，足以支持整体Fake结论。PROBE的测量范围为全局，不涉及局部编辑检测，因此不能排除局部编辑的可能性。

对于局部内容编辑目标，当前尚未调用任何局部工具（trufor或pim），因此无法判断是否存在局部添加、删除或替换。虽然图像中存在“Imagen”水印，但该水印是AI生成工具的标识，而非局部编辑的证据。图像中鸟的形态与背景珊瑚之间存在轻微边缘融合，但无明显添加或删除痕迹，且无具体可疑区域需要进一步调查。

由于PROBE已提供足够支持整体Fake的证据，且局部编辑目标尚未被测量，因此需要调用局部工具（trufor或pim）以确认是否存在局部编辑。根据调查规则，即使整体Fake已确认，仍需独立调查局部编辑。因此，应调用局部工具以完成局部目标的调查。

当前剩余工具为trufor和pim，均可用于局部编辑检测。由于PROBE已确认整体为AI生成，局部编辑的可能性较高，因此应优先调用局部工具以确认是否存在局部编辑。调用trufor或pim均可，但trufor提供分数和热图，更全面；pim仅提供热图，但可快速定位可疑区域。因此，优先调用trufor以获取更全面的局部编辑证据。

调用trufor后，将评估其返回的局部编辑分数、异常热图和置信度热图，以判断是否存在局部编辑。若trufor返回高分且热图显示可疑区域，则可确认局部编辑；若trufor返回低分或热图无明显异常，则需进一步调用pim以确认是否存在局部编辑。

因此，下一步应调用trufor以完成局部编辑目标的调查。
</reasoning>
<call_trufor></call_trufor>
```

- turn 3 tool=`pim` context=investigation phase=investigation
```text
<planning>
Suspected Region: [63, 0, 1000, 823] (c1 candidate from TruFor)
Visual Observation: 原图中该区域显示一只黄色鸟类在珊瑚礁环境中，鸟的形态夸张，翅膀和尾羽呈放射状，与真实鸟类在水下环境中的物理特性不符。鸟的轮廓与背景珊瑚之间存在轻微边缘融合，但无明显添加或删除痕迹。
Suspected Anomalies: 鸟的形态与真实水下生物不符，颜色过于饱和且缺乏自然的水下散射效果。鸟的轮廓与背景珊瑚之间存在轻微边缘融合，但无明显添加或删除痕迹。
Tool Target & Hypothesis: <call_pim>[63, 0, 1000, 823] —— 用于复核TruFor在该区域的异常响应，因为TruFor的响应为“区域响应中等”，同区可靠性为“中等”，需要进一步确认是否存在局部编辑。
</planning>
<call_pim>[63, 0, 1000, 823]</call_pim>
```

**C 组 LAST CHECK 反馈原文**

- round 0 turn 5 mode=final types=['candidate_exclusion'] allowed_tools=[]
```text
[System: LAST CHECK（正式裁决纯重写）：当前留在正式裁决阶段，只要求依据已有证据重新提交一个合法 <verdict>。请修正以下复核问题；不得编造未执行的测量。
Not tampered 候选复核：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [63, 0, 1000, 823]，来源 trufor，可靠性 0.414349）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前为正式裁决纯重写轮，不能补测。请仅依据已有证据重新提交合法 <verdict>，逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区；不得编造未执行的测量。
]
```

**C 组及 B 组主要证据摘要**

- B：`[{"evidence_id": "E-3a5673b636", "source": "probe_dino_expert", "tool": "probe", "status": "measured", "raw_metric": 0.984098, "strength": 0.9841, "support": "AI-generated", "map_stats": null, "top_candidates": []}, {"evidence_id": "E-faf20b8e0c", "source": "trufor_expert", "tool": "trufor", "status": "measured", "raw_metric": 0.377142, "strength": 0.3771, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9714274406433105, "anomaly_peak_normalized_1000": [978, 935], "high_response_fraction": 0.3542633056640625, "confidence_mean": 0.6974988184319244, "low_confidence_fraction": 0.2572956085205078}, "top_candidates": [{"candidate_id": "c1", "bbox": [63, 0, 1000, 823], "sources": ["trufor"], "mean_response": 0.743842, "reliability": 0.414349, "area_fraction": 0.335129, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [944, 854, 1000, 991], "sources": ["trufor"], "mean_response": 0.814541, "reliability": 0.63522, "area_fraction": 0.00631, "strong_candidate": null, "strength_basis": null}]}, {"evidence_id": "E-917cc47296", "source": "pim_expert", "tool": "pim", "status": "measured", "raw_metric": null, "strength": 0.0054, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9725490212440491, "anomaly_peak_normalized_1000": [973, 948], "high_response_fraction": 0.0054492950439453125}, "top_candidates": [{"candidate_id": "c1", "bbox": [63, 0, 1000, 823], "sources": ["trufor"], "mean_response": 0.743842, "reliability": 0.414349, "area_fraction": 0.335129, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [944, 854, 1000, 991], "sources": ["pim", "trufor"], "mean_response": 0.814541, "reliability": 0.63492, "area_fraction": 0.006342, "strong_candidate": null, "strength_basis": null}]}]`

- C：`[{"evidence_id": "E-3a5673b636", "source": "probe_dino_expert", "tool": "probe", "status": "measured", "raw_metric": 0.984098, "strength": 0.9841, "support": "AI-generated", "map_stats": null, "top_candidates": []}, {"evidence_id": "E-faf20b8e0c", "source": "trufor_expert", "tool": "trufor", "status": "measured", "raw_metric": 0.377142, "strength": 0.3771, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9714274406433105, "anomaly_peak_normalized_1000": [978, 935], "high_response_fraction": 0.3542633056640625, "confidence_mean": 0.6974988184319244, "low_confidence_fraction": 0.2572956085205078}, "top_candidates": [{"candidate_id": "c1", "bbox": [63, 0, 1000, 823], "sources": ["trufor"], "mean_response": 0.743842, "reliability": 0.414349, "area_fraction": 0.335129, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [944, 854, 1000, 991], "sources": ["trufor"], "mean_response": 0.814541, "reliability": 0.63522, "area_fraction": 0.00631, "strong_candidate": null, "strength_basis": null}]}, {"evidence_id": "E-917cc47296", "source": "pim_expert", "tool": "pim", "status": "measured", "raw_metric": null, "strength": 0.0054, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9725490212440491, "anomaly_peak_normalized_1000": [973, 948], "high_response_fraction": 0.0054492950439453125}, "top_candidates": [{"candidate_id": "c1", "bbox": [63, 0, 1000, 823], "sources": ["trufor"], "mean_response": 0.743842, "reliability": 0.414349, "area_fraction": 0.335129, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [944, 854, 1000, 991], "sources": ["pim", "trufor"], "mean_response": 0.814541, "reliability": 0.63492, "area_fraction": 0.006342, "strong_candidate": null, "strength_basis": null}]}]`

### 重点样本 `eb_gen_110_gecko__edited`
- 重点原因：EditBench 110：主动调查是否改善局部检出/定位
- **A**：裁决 `Fake/Not tampered`（overall_correct=True, local_correct=False）；顺序 `probe→trufor`；调用/轮次 2/5；首次 finish 前 `—`；首次正式裁决 Uncertain/Uncertain (g=Measured, l=Unmeasured)；LAST CHECK：`closing_gap×1; coverage_review×1; candidate_exclusion×1`。
- **B**：裁决 `Uncertain/Uncertain`（overall_correct=False, local_correct=False）；顺序 `probe→trufor→pim`；调用/轮次 3/9；首次 finish 前 `probe`；首次正式裁决 Uncertain/Uncertain (g=Measured, l=Unmeasured)；LAST CHECK：`R1@t3 返回调查(closing_gap+coverage_review)`。
- **C**：裁决 `Fake/Uncertain`（overall_correct=True, local_correct=False）；顺序 `probe→trufor→pim`；调用/轮次 3/6；首次 finish 前 `probe→trufor→pim`；首次正式裁决 Fake/Uncertain (g=Measured, l=Measured)；LAST CHECK：`—`。

**C 组实际 MLLM 首次 finish 原文**
```text
<reasoning>
PROBE返回的原始分数为0.6929（较高），支持整体Fake，但未达到“强烈”水平。图像整体视觉自然，但PROBE的较高分数提示需进一步检查局部内容。

TruFor返回的局部篡改分数为0.5091（接近阈值），并检测到3个候选区域，其中c1（[271, 563, 656, 1000]）响应0.735（区域响应中等），同区可靠性0.396（偏低）。PIM在该区域未提供佐证，但其高响应区域（[0, 118, 771, 805]）与c1部分重叠，且PIM响应0.9098（强响应），结合原图内容，该区域蜥蜴皮肤纹理和颜色分布自然，无明显重绘或添加痕迹，但PIM的强响应提示可能存在局部编辑。

综合来看，PROBE支持整体Fake，TruFor检测到局部编辑候选，PIM的强响应与TruFor候选区域部分重叠，但可靠性低，需结合原图内容判断。现有证据不足以确认局部Tampered，但支持局部编辑嫌疑。

剩余工具已全部调用，无进一步调查必要。
</reasoning>
<finish_investigation>
支持整体Fake的证据：PROBE原始分数0.6929（较高），支持整体AI生成嫌疑。
支持局部编辑的证据：TruFor检测到候选区域c1（[271, 563, 656, 1000]）响应0.735（区域响应中等），同区可靠性0.396（偏低），PIM在该区域高响应（0.9098），结合原图内容，提示可能存在局部编辑。
剩余工具无法进一步改变判断：PIM未在c1区域提供佐证，但其高响应区域与c1部分重叠，结合原图内容，仍支持局部编辑嫌疑。无进一步调查必要。
</finish_investigation>
```

**C 组专家调用依据（各 expert_call 轮原始输出）**

- turn 1 tool=`probe` context=investigation phase=investigation
```text
<planning>
Suspected Region: none
Visual Observation: 图像显示一只手托着三只蜥蜴，蜥蜴皮肤纹理清晰，手部皮肤细节和指甲可见，背景为岩石和暗色环境。蜥蜴颜色和斑纹各异，一只为纯绿色，一只为棕黄斑点，一只为绿棕相间。光照自然，阴影与高光过渡合理，无明显合成痕迹。
Suspected Anomalies: 无明显异常，蜥蜴与手部的接触边缘自然，无明显重绘或添加痕迹。但蜥蜴的皮肤纹理和颜色分布略显均匀，可能为AI生成或后期处理。
Tool Target & Hypothesis: <call_probe></call_probe> —— 用于初步判断图像整体是否为AI生成，因为图像内容复杂，需先评估整体真伪。
</planning>
<call_probe></call_probe>
```

- turn 2 tool=`trufor` context=investigation phase=investigation
```text
<reasoning>
PROBE返回的原始分数为0.6929，位于[0.6,0.8)区间（较高），表明图像整体AI生成嫌疑增强，但未达到“强烈”（[0.8,1]）水平。该分数支持整体Fake，但不足以独立确认，且不排斥局部编辑。图像整体视觉上自然，无明显合成痕迹，但PROBE的较高分数提示需进一步检查局部内容。

当前局部内容编辑目标尚未测量，且图像中蜥蜴与手部的接触区域、皮肤纹理、颜色分布等可能存在局部编辑嫌疑（如纹理过于均匀、颜色过渡不自然），但肉眼难以确认。因此，需调用局部编辑工具（TruFor或PIM）进行检查。

由于PROBE已支持整体Fake，局部编辑调查仍为独立目标，需继续调查。TruFor可提供局部编辑的分数和热图，若其在蜥蜴或手部区域检测到高响应且可靠性高，则可支持局部Tampered；若无明显异常，则可判断为Not tampered。PIM可作为补充，若TruFor热图模糊或可靠性低，可调用PIM进行二次确认。

当前预算充足，可调用TruFor进行初步局部检查。
</reasoning>
<call_trufor></call_trufor>
```

- turn 3 tool=`pim` context=investigation phase=investigation
```text
<planning>
Suspected Region: [271, 563, 656, 1000] (c1候选区域)
Visual Observation: 原图中该区域为蜥蜴身体中部，皮肤纹理清晰，颜色分布自然，无明显重绘或添加痕迹。但TruFor异常图显示该区域有高响应（红色），可靠性为0.396（偏低），提示可能存在局部编辑。
Suspected Anomalies: 该区域高响应可能源于蜥蜴皮肤纹理或颜色分布的局部编辑，但可靠性偏低，需进一步确认。
Tool Target & Hypothesis: <call_pim>[271, 563, 656, 1000] —— 用于复核TruFor在该区域的异常响应，因为其可靠性偏低，需确认是否为真实编辑或自然结构。
</planning>
<call_pim>[271, 563, 656, 1000]</call_pim>
```

**C 组 LAST CHECK 反馈原文**

**C 组及 B 组主要证据摘要**

- B：`[{"evidence_id": "E-7e360715e6", "source": "probe_dino_expert", "tool": "probe", "status": "measured", "raw_metric": 0.692905, "strength": 0.6929, "support": "AI-generated", "map_stats": null, "top_candidates": []}, {"evidence_id": "E-fb736e30ee", "source": "trufor_expert", "tool": "trufor", "status": "measured", "raw_metric": 0.509136, "strength": 0.5091, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9843387007713318, "anomaly_peak_normalized_1000": [68, 83], "high_response_fraction": 0.17480754852294922, "confidence_mean": 0.7189577918883856, "low_confidence_fraction": 0.1480388641357422}, "top_candidates": [{"candidate_id": "c1", "bbox": [271, 563, 656, 1000], "sources": ["trufor"], "mean_response": 0.735061, "reliability": 0.395845, "area_fraction": 0.068192, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [273, 0, 590, 309], "sources": ["trufor"], "mean_response": 0.629508, "reliability": 0.445318, "area_fraction": 0.061218, "strong_candidate": null, "strength_basis": null}]}, {"evidence_id": "E-c46e012746", "source": "pim_expert", "tool": "pim", "status": "measured", "raw_metric": null, "strength": 0.0263, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9098039269447327, "anomaly_peak_normalized_1000": [331, 461], "high_response_fraction": 0.026287078857421875}, "top_candidates": [{"candidate_id": "c1", "bbox": [271, 563, 656, 1000], "sources": ["trufor"], "mean_response": 0.735061, "reliability": 0.395845, "area_fraction": 0.068192, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [273, 0, 590, 309], "sources": ["trufor"], "mean_response": 0.629508, "reliability": 0.445318, "area_fraction": 0.061218, "strong_candidate": null, "strength_basis": null}]}]`

- C：`[{"evidence_id": "E-7e360715e6", "source": "probe_dino_expert", "tool": "probe", "status": "measured", "raw_metric": 0.692905, "strength": 0.6929, "support": "AI-generated", "map_stats": null, "top_candidates": []}, {"evidence_id": "E-fb736e30ee", "source": "trufor_expert", "tool": "trufor", "status": "measured", "raw_metric": 0.509136, "strength": 0.5091, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9843387007713318, "anomaly_peak_normalized_1000": [68, 83], "high_response_fraction": 0.17480754852294922, "confidence_mean": 0.7189577918883856, "low_confidence_fraction": 0.1480388641357422}, "top_candidates": [{"candidate_id": "c1", "bbox": [271, 563, 656, 1000], "sources": ["trufor"], "mean_response": 0.735061, "reliability": 0.395845, "area_fraction": 0.068192, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [273, 0, 590, 309], "sources": ["trufor"], "mean_response": 0.629508, "reliability": 0.445318, "area_fraction": 0.061218, "strong_candidate": null, "strength_basis": null}]}, {"evidence_id": "E-c46e012746", "source": "pim_expert", "tool": "pim", "status": "measured", "raw_metric": null, "strength": 0.0263, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9098039269447327, "anomaly_peak_normalized_1000": [331, 461], "high_response_fraction": 0.026287078857421875}, "top_candidates": [{"candidate_id": "c1", "bbox": [271, 563, 656, 1000], "sources": ["trufor"], "mean_response": 0.735061, "reliability": 0.395845, "area_fraction": 0.068192, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [273, 0, 590, 309], "sources": ["trufor"], "mean_response": 0.629508, "reliability": 0.445318, "area_fraction": 0.061218, "strong_candidate": null, "strength_basis": null}]}]`

### 重点样本 `mnw__Real__DIV2K_valid_HR__0824__q95`
- 重点原因：MNW 0824 真图：新增局部调查是否引入误报
- **A**：裁决 `Real/Not tampered`（overall_correct=True, local_correct=True）；顺序 `probe→trufor`；调用/轮次 2/5；首次 finish 前 `—`；首次正式裁决 Real/Not tampered (g=Measured, l=Unmeasured)；LAST CHECK：`coverage_review×1; candidate_exclusion×1`。
- **B**：裁决 `Fake/Tampered`（overall_correct=False, local_correct=False）；顺序 `probe→trufor→pim`；调用/轮次 3/6；首次 finish 前 `probe→trufor→pim`；首次正式裁决 Real/Tampered (g=Measured, l=Measured)；LAST CHECK：`R1@t5 纯重写(local_closing+coverage_review)`。
- **C**：裁决 `Real/Not tampered`（overall_correct=True, local_correct=True）；顺序 `probe→trufor→pim`；调用/轮次 3/9；首次 finish 前 `probe`；首次正式裁决 Real/Not tampered (g=Measured, l=Unmeasured)；LAST CHECK：`R1@t4 返回调查(coverage_review)；R2@t8 纯重写(candidate_exclusion)`。

**C 组实际 MLLM 首次 finish 原文**
```text
<reasoning>
PROBE 已返回有效测量（E-f4f390290f），其原始分数为 0.000425，位于 [0.0, 0.2) 低分段，大幅减弱整图 AI 生成嫌疑，方向为 Real。该分数未校准，不能直接作为概率，且不排斥局部编辑。图像整体视觉自然，无明显AI生成痕迹或局部编辑迹象。由于 PROBE 未支持整体 Fake，且无局部编辑证据，当前证据不足以支持整体 Fake 或局部 Tampered。剩余工具 TruFor 和 PIM 未被调用，但根据规则，若整体 Fake 未被支持，局部编辑仍需独立调查。然而，图像无可见异常，且 PROBE 低分支持整体 Real，局部编辑调查无明确目标区域，故可结束调查。
</reasoning>
<finish_investigation>
整体真伪目标：PROBE 低分（0.000425，[0.0,0.2)）大幅减弱整图 AI 生成嫌疑，支持整体 Real，但不排斥局部编辑。局部内容编辑目标：图像无可见异常，无局部编辑迹象，未调用 TruFor 或 PIM，无具体可疑区域。剩余工具 TruFor 和 PIM 未被调用，但根据规则，若整体 Fake 未被支持，局部编辑仍需独立调查。然而，图像无可见异常，且 PROBE 低分支持整体 Real，局部编辑调查无明确目标区域，故可结束调查。
</finish_investigation>
```

**C 组专家调用依据（各 expert_call 轮原始输出）**

- turn 1 tool=`probe` context=investigation phase=investigation
```text
<planning>
Suspected Region: none
Visual Observation: 图像中心是一个木质船舵，表面有锈迹和磨损，背景是天空、远处的树木和建筑物，前景是带有阴影的金属栏杆和木质甲板。整体画面构图对称，光线自然，阴影投射清晰，细节丰富，无明显AI生成痕迹或局部编辑迹象。
Suspected Anomalies: 无明显异常，图像整体自然，无可见的添加、删除、替换或重绘痕迹。
Tool Target & Hypothesis: <call_probe></call_probe> —— 由于图像整体视觉上自然，但需确认是否存在AI生成或整体造假，先调用PROBE进行全局真伪判断。
</planning>
<call_probe></call_probe>
```

- turn 2 tool=`probe` context=investigation phase=investigation
```text
<planning>
Suspected Region: none
Visual Observation: 图像中心是一个木质船舵，表面有锈迹和磨损，背景是天空、远处的树木和建筑物，前景是带有阴影的金属栏杆和木质甲板。整体画面构图对称，光线自然，阴影投射清晰，细节丰富，无明显AI生成痕迹或局部编辑迹象。
Suspected Anomalies: 无明显异常，图像整体自然，无可见的添加、删除、替换或重绘痕迹。
Tool Target & Hypothesis: <call_probe></call_probe> —— 由于图像整体视觉上自然，但需确认是否存在AI生成或整体造假，先调用PROBE进行全局真伪判断。
</planning>
<call_probe></call_probe>
```

- turn 5 tool=`trufor` context=review_investigation phase=investigation
```text
<planning>
Suspected Region: none
Visual Observation: 图像中心是一个木质船舵，表面有锈迹和磨损，背景是天空、远处的树木和建筑物，前景是带有阴影的金属栏杆和木质甲板。整体画面构图对称，光线自然，阴影投射清晰，细节丰富，无明显AI生成痕迹或局部编辑迹象。
Suspected Anomalies: 无明显异常，图像整体自然，无可见的添加、删除、替换或重绘痕迹。
Tool Target & Hypothesis: <call_trufor></call_trufor> —— 由于局部编辑目标未被测量，且图像无可见异常，但根据规则，局部编辑需独立调查，即使整体 Fake 未被支持，局部编辑仍需确认。调用 TruFor 进行局部编辑检测，以确认是否存在局部内容编辑。
</planning>
<call_trufor></call_trufor>
```

- turn 6 tool=`pim` context=investigation phase=investigation
```text
<planning>
Suspected Region: [413, 198, 459, 325]（c1候选）
Visual Observation: 原图中该区域为船舵中心金属部分，有金属光泽和磨损痕迹，背景为船舱金属板和阴影。异常图显示该区域有红色高响应，但可靠性中等（0.519），原图内容无明显编辑痕迹或结构异常。
Suspected Anomalies: 无明显异常，原图内容自然，无可见添加、删除或替换痕迹。
Tool Target & Hypothesis: <call_pim></call_pim> —— 由于 TruFor 在该区域响应高但可靠性中等，且原图内容无明显编辑痕迹，需调用 PIM 进行复核，确认是否为局部编辑或自然异常。
</planning>
<call_pim></call_pim>
```

**C 组 LAST CHECK 反馈原文**

- round 0 turn 4 mode=normal types=['coverage_review'] allowed_tools=['trufor', 'pim']
```text
[System: LAST CHECK（返回调查阶段）：以下复核问题尚未解决。当前只允许一个动作：调用一个当前仍被允许且可用的专家（只输出一个 <call_x>，bbox 可选），或输出 <finish_investigation> 分别说明总体真实性与局部编辑两个调查目标为何已获足够证据/为何无需补测。本轮不要输出 <verdict>。补测后请重新评估两个独立调查目标，由你自主决定继续调用或再次输出 <finish_investigation>；若现有证据已能回答两个目标，无需机械调用全部剩余专家。
证据覆盖复核：
- local_manipulation=Not tampered，但本会话没有局部编辑能力的有效测量。局部编辑是独立调查目标；即使总体 Fake 已成立，也不能仅凭总体结论、原图自然或肉眼无异常跳过局部调查（局部编辑可能肉眼不可见）。可补测当前允许的局部专家之一（一位有效局部测量即可，不要求全部）；若结束调查，请在 <finish_investigation> 分别说明总体与局部目标已获支持或受限于未测/不可用。
]
```

- round 1 turn 8 mode=final types=['candidate_exclusion'] allowed_tools=[]
```text
[System: LAST CHECK（正式裁决纯重写）：当前留在正式裁决阶段，只要求依据已有证据重新提交一个合法 <verdict>。请修正以下复核问题；不得编造未执行的测量。
Not tampered 候选复核：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [433, 396, 459, 441]，来源 trufor，可靠性 0.4039）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前为正式裁决纯重写轮，不能补测。请仅依据已有证据重新提交合法 <verdict>，逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区；不得编造未执行的测量。
]
```

**C 组及 B 组主要证据摘要**

- B：`[{"evidence_id": "E-f4f390290f", "source": "probe_dino_expert", "tool": "probe", "status": "measured", "raw_metric": 0.000425, "strength": 0.0004, "support": "Real", "map_stats": null, "top_candidates": []}, {"evidence_id": "E-3b8c813be5", "source": "trufor_expert", "tool": "trufor", "status": "measured", "raw_metric": 0.015751, "strength": 0.0158, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9981858134269714, "anomaly_peak_normalized_1000": [438, 419], "high_response_fraction": 0.0051094626641216955, "confidence_mean": 0.9922789612867602, "low_confidence_fraction": 0.003579949678986639}, "top_candidates": [{"candidate_id": "c1", "bbox": [413, 198, 459, 325], "sources": ["trufor"], "mean_response": 0.831511, "reliability": 0.518935, "area_fraction": 0.003255, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [433, 396, 459, 441], "sources": ["trufor"], "mean_response": 0.845628, "reliability": 0.4039, "area_fraction": 0.000744, "strong_candidate": null, "strength_basis": null}]}, {"evidence_id": "E-e93809af61", "source": "pim_expert", "tool": "pim", "status": "measured", "raw_metric": null, "strength": 0.0789, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.7333333492279053, "anomaly_peak_normalized_1000": [856, 457], "high_response_fraction": 0.07893711319335994}, "top_candidates": [{"candidate_id": "c4", "bbox": [427, 143, 993, 664], "sources": ["pim"], "mean_response": 0.596179, "reliability": null, "area_fraction": 0.078667, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c1", "bbox": [413, 198, 459, 325], "sources": ["trufor"], "mean_response": 0.831511, "reliability": 0.518935, "area_fraction": 0.003255, "strong_candidate": null, "strength_basis": null}]}]`

- C：`[{"evidence_id": "E-f4f390290f", "source": "probe_dino_expert", "tool": "probe", "status": "measured", "raw_metric": 0.000425, "strength": 0.0004, "support": "Real", "map_stats": null, "top_candidates": []}, {"evidence_id": "E-3b8c813be5", "source": "trufor_expert", "tool": "trufor", "status": "measured", "raw_metric": 0.015751, "strength": 0.0158, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9981858134269714, "anomaly_peak_normalized_1000": [438, 419], "high_response_fraction": 0.0051094626641216955, "confidence_mean": 0.9922789612867602, "low_confidence_fraction": 0.003579949678986639}, "top_candidates": [{"candidate_id": "c1", "bbox": [413, 198, 459, 325], "sources": ["trufor"], "mean_response": 0.831511, "reliability": 0.518935, "area_fraction": 0.003255, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [433, 396, 459, 441], "sources": ["trufor"], "mean_response": 0.845628, "reliability": 0.4039, "area_fraction": 0.000744, "strong_candidate": null, "strength_basis": null}]}, {"evidence_id": "E-e93809af61", "source": "pim_expert", "tool": "pim", "status": "measured", "raw_metric": null, "strength": 0.0789, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.7333333492279053, "anomaly_peak_normalized_1000": [856, 457], "high_response_fraction": 0.07893711319335994}, "top_candidates": [{"candidate_id": "c4", "bbox": [427, 143, 993, 664], "sources": ["pim"], "mean_response": 0.596179, "reliability": null, "area_fraction": 0.078667, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c1", "bbox": [413, 198, 459, 325], "sources": ["trufor"], "mean_response": 0.831511, "reliability": 0.518935, "area_fraction": 0.003255, "strong_candidate": null, "strength_basis": null}]}]`

### 重点样本 `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`
- 重点原因：GenImage 3aac 真图：新增局部调查是否引入误报
- **A**：裁决 `Uncertain/Uncertain`（overall_correct=False, local_correct=False）；顺序 `probe→trufor→pim`；调用/轮次 3/7；首次 finish 前 `—`；首次正式裁决 Uncertain/Uncertain (g=Measured, l=Unmeasured)；LAST CHECK：`closing_gap×2; coverage_review×1; local_closing×2`。
- **B**：裁决 `Real/Not tampered`（overall_correct=True, local_correct=True）；顺序 `probe→trufor→pim`；调用/轮次 3/7；首次 finish 前 `probe→trufor→pim`；首次正式裁决 Real/Tampered (g=Measured, l=Measured)；LAST CHECK：`R1@t5 纯重写(local_closing+coverage_review)；R2@t6 纯重写(candidate_exclusion)`。
- **C**：裁决 `Fake/Tampered`（overall_correct=False, local_correct=False）；顺序 `probe→trufor→pim`；调用/轮次 3/7；首次 finish 前 `probe→trufor→pim`；首次正式裁决 Real/Tampered (g=Measured, l=Measured)；LAST CHECK：`R1@t5 纯重写(local_closing+coverage_review)`。

**C 组实际 MLLM 首次 finish 原文**
```text
<reasoning>
PROBE返回分数0.0015（低分区间），显著弱化整图AI生成嫌疑，支持整体为Real，且不排斥局部编辑。图像整体视觉自然，无明显AI生成痕迹。

对于局部内容编辑，TruFor检测到候选区域c1（[0, 0, 470, 398]）响应明显（0.820），同区可靠性中等（0.463），表明可能存在局部编辑。PIM对该区域无高响应（PIM高响应区域为[465, 434, 598, 568]，与c1不重合），但PIM无可靠性图，其高响应不等同于高可靠性。TruFor的响应明显且同区可靠性中等，结合原图中无人机与地面接触处阴影和反射关系不自然，背景峡谷边缘有轻微模糊感，可支持局部Tampered。PIM未在c1区域提供佐证，但其高响应区域与c1不重合，不影响TruFor的独立证据。

因此，整体真伪目标已由PROBE支持为Real，局部编辑目标已由TruFor证据支持为Tampered，且已定位可疑区域[0, 0, 470, 398]。剩余工具PIM已调用，但其高响应区域与c1不重合，不影响TruFor的独立证据。因此，调查已充分，无需继续。
</reasoning>
<finish_investigation>
整体真伪目标：PROBE返回分数0.0015（低分区间），显著弱化整图AI生成嫌疑，支持整体为Real，且不排斥局部编辑。图像整体视觉自然，无明显AI生成痕迹。

局部内容编辑目标：TruFor检测到候选区域c1（[0, 0, 470, 398]）响应明显（0.820），同区可靠性中等（0.463），表明可能存在局部编辑。PIM对该区域无高响应（PIM高响应区域为[465, 434, 598, 568]，与c1不重合），但PIM无可靠性图，其高响应不等同于高可靠性。TruFor的响应明显且同区可靠性中等，结合原图中无人机与地面接触处阴影和反射关系不自然，背景峡谷边缘有轻微模糊感，可支持局部Tampered。PIM未在c1区域提供佐证，但其高响应区域与c1不重合，不影响TruFor的独立证据。

剩余工具PIM已调用，但其高响应区域与c1不重合，不影响TruFor的独立证据。因此，调查已充分，无需继续。
</finish_investigation>
```

**C 组专家调用依据（各 expert_call 轮原始输出）**

- turn 1 tool=`probe` context=investigation phase=investigation
```text
<planning>
Suspected Region: none
Visual Observation: 图像展示了一架无人机停在悬崖边的泥土小径上，背景是壮丽的峡谷和日落天空。前景有粗壮的树干和植被，无人机细节清晰，螺旋桨展开。整体画面色彩饱和，光影过渡自然，但无人机与环境的融合度略显不自然，特别是无人机与地面接触处的阴影和反射关系不够真实。图像边缘和背景有轻微的模糊或涂抹感，可能暗示后期处理。
Suspected Anomalies: 无人机与地面接触处的阴影和反射关系不自然，可能暗示后期处理；背景峡谷边缘有轻微模糊或涂抹感；整体画面质感略显“完美”，缺乏真实拍摄中常见的噪点或压缩痕迹。
Tool Target & Hypothesis: <call_probe></call_probe> —— 首先评估图像整体是否为AI生成或存在整体造假，因为PROBE是唯一能提供全局真伪判断的工具，且其高分可支持整体Fake，即使局部未发现编辑，也需确认整体真伪。
</planning>
<call_probe></call_probe>
```

- turn 2 tool=`trufor` context=investigation phase=investigation
```text
<reasoning>
PROBE返回的原始分数为0.0015，位于[0.0, 0.2)低分区间，显著弱化了整图AI生成的嫌疑，支持整体为Real。该分数未达到0.5阈值，无法支持整体Fake，且不排斥局部编辑。图像整体视觉上自然，无明显AI生成痕迹，符合真实拍摄特征。由于PROBE未支持整体Fake，且图像整体自然，局部编辑调查可优先考虑是否可见或可被检测。

对于局部内容编辑，当前尚未调用任何局部工具（TruFor或PIM），因此无法确认是否存在局部添加、删除或替换。图像中无人机与地面接触处阴影和反射关系略显不自然，背景边缘有轻微模糊感，这些可能暗示后期处理，但未达到可被局部工具可靠检测的水平。由于PROBE未支持整体Fake，局部编辑调查需独立进行，且必须调用局部工具才能确认是否存在局部编辑。

剩余工具TruFor和PIM均可用于局部编辑调查，但当前未调用。若调用TruFor，可检测是否存在局部编辑及其位置；若调用PIM，可先定位可疑区域。由于PROBE未支持整体Fake，局部编辑调查是独立目标，必须调用局部工具才能确认是否存在局部编辑。因此，应继续调查局部编辑。

当前证据不足以支持整体Fake，且局部编辑调查未完成，因此不能结束调查。
</reasoning>
<call_trufor></call_trufor>
```

- turn 3 tool=`pim` context=investigation phase=investigation
```text
<planning>
Suspected Region: [0, 0, 470, 398] (c1 candidate from TruFor)
Visual Observation: 原图中该区域包含无人机主体、螺旋桨和部分地面植被。无人机与地面接触处阴影和反射关系略显不自然，背景峡谷边缘有轻微模糊感。TruFor异常图显示该区域响应明显（红色），可靠性中等（0.463），表明可能存在局部编辑。
Suspected Anomalies: 无人机与地面接触处阴影和反射关系不自然，可能暗示后期处理；背景峡谷边缘有轻微模糊感；TruFor异常图在该区域响应明显，可靠性中等。
Tool Target & Hypothesis: <call_pim>[0, 0, 470, 398] —— 调用PIM对该区域进行复核，因为TruFor的响应明显但可靠性中等，需要确认是否存在局部编辑。PIM的高响应可独立支持局部Tampered，无需TruFor确认。
</planning>
<call_pim>[0, 0, 470, 398]</call_pim>
```

**C 组 LAST CHECK 反馈原文**

- round 0 turn 5 mode=final types=['local_closing', 'coverage_review'] allowed_tools=[]
```text
[System: LAST CHECK（正式裁决纯重写）：当前留在正式裁决阶段，只要求依据已有证据重新提交一个合法 <verdict>。请修正以下复核问题；不得编造未执行的测量。
局部结案复核：局部 Tampered 所引用候选的预计算 strong_candidate 均为 false。强候选只是证据强度标记，不直接决定标签：TruFor 强档要求自有区域响应≥0.75 且同区可靠性≥0.60；PIM 强响应要求自有区域响应≥0.90（PIM 无可靠性图，高响应不等同于高可靠性）。若保留 Tampered，请逐项引用候选的响应、可靠性、strong_candidate 与 strength_basis，并说明除该非强候选外还有哪些有效证据（原图具体结构、同区或其他专家响应等）足以支持局部编辑；若没有足够证据，请改为 Uncertain 或 Not tampered。没有找到自然结构解释本身不能把弱证据升级为强证据。 当前为正式裁决纯重写轮，不能补测。请仅依据已有证据重新提交合法 <verdict>，按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id，并说明候选的 strong_candidate/strength_basis 与除该候选外仍有哪些有效证据足以支持 Tampered；不采纳则说明原图中哪个具体结构能解释该候选，或将局部改为 Uncertain（证据不足/疑点未解）或 Not tampered（已排除）。不得把已测工具写成未调用，也不得编造未执行的测量。最终结论仍由你决定。
证据覆盖复核：
- 局部拟判 Tampered 但总体 verdict 不是 Fake；请仅依据已有证据重新提交合法 <verdict>：把总体改为 Fake，或说明该局部 Tampered 不成立并相应降级局部。
]
```

**C 组及 B 组主要证据摘要**

- B：`[{"evidence_id": "E-9b96ce9b45", "source": "probe_dino_expert", "tool": "probe", "status": "measured", "raw_metric": 0.001505, "strength": 0.0015, "support": "Real", "map_stats": null, "top_candidates": []}, {"evidence_id": "E-2de0c29a49", "source": "trufor_expert", "tool": "trufor", "status": "measured", "raw_metric": 0.486399, "strength": 0.4864, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9487990140914917, "anomaly_peak_normalized_1000": [266, 12], "high_response_fraction": 0.105215, "confidence_mean": 0.8696039133703709, "low_confidence_fraction": 0.06237}, "top_candidates": [{"candidate_id": "c1", "bbox": [0, 0, 470, 398], "sources": ["trufor"], "mean_response": 0.820216, "reliability": 0.462698, "area_fraction": 0.078285, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [0, 782, 215, 1000], "sources": ["trufor"], "mean_response": 0.642408, "reliability": 0.561373, "area_fraction": 0.023185, "strong_candidate": null, "strength_basis": null}]}, {"evidence_id": "E-7a7663bcdf", "source": "pim_expert", "tool": "pim", "status": "measured", "raw_metric": null, "strength": 0.0038, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.6431372761726379, "anomaly_peak_normalized_1000": [496, 477], "high_response_fraction": 0.003805}, "top_candidates": [{"candidate_id": "c1", "bbox": [0, 0, 470, 398], "sources": ["trufor"], "mean_response": 0.820216, "reliability": 0.462698, "area_fraction": 0.078285, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [0, 782, 215, 1000], "sources": ["trufor"], "mean_response": 0.642408, "reliability": 0.561373, "area_fraction": 0.023185, "strong_candidate": null, "strength_basis": null}]}]`

- C：`[{"evidence_id": "E-9b96ce9b45", "source": "probe_dino_expert", "tool": "probe", "status": "measured", "raw_metric": 0.001505, "strength": 0.0015, "support": "Real", "map_stats": null, "top_candidates": []}, {"evidence_id": "E-2de0c29a49", "source": "trufor_expert", "tool": "trufor", "status": "measured", "raw_metric": 0.486399, "strength": 0.4864, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9487990140914917, "anomaly_peak_normalized_1000": [266, 12], "high_response_fraction": 0.105215, "confidence_mean": 0.8696039133703709, "low_confidence_fraction": 0.06237}, "top_candidates": [{"candidate_id": "c1", "bbox": [0, 0, 470, 398], "sources": ["trufor"], "mean_response": 0.820216, "reliability": 0.462698, "area_fraction": 0.078285, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [0, 782, 215, 1000], "sources": ["trufor"], "mean_response": 0.642408, "reliability": 0.561373, "area_fraction": 0.023185, "strong_candidate": null, "strength_basis": null}]}, {"evidence_id": "E-7a7663bcdf", "source": "pim_expert", "tool": "pim", "status": "measured", "raw_metric": null, "strength": 0.0038, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.6431372761726379, "anomaly_peak_normalized_1000": [496, 477], "high_response_fraction": 0.003805}, "top_candidates": [{"candidate_id": "c1", "bbox": [0, 0, 470, 398], "sources": ["trufor"], "mean_response": 0.820216, "reliability": 0.462698, "area_fraction": 0.078285, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [0, 782, 215, 1000], "sources": ["trufor"], "mean_response": 0.642408, "reliability": 0.561373, "area_fraction": 0.023185, "strong_candidate": null, "strength_basis": null}]}]`

### 重点样本 `autosplice__51724__authentic`
- 重点原因：AutoSplice 51724 authentic 真图：是否引入局部误报
- **A**：裁决 `Uncertain/Uncertain`（overall_correct=False, local_correct=False）；顺序 `trufor→pim`；调用/轮次 2/5；首次 finish 前 `—`；首次正式裁决 Uncertain/Uncertain (g=Unmeasured, l=Measured)；LAST CHECK：`closing_gap×1`。
- **B**：裁决 `Fake/Tampered`（overall_correct=False, local_correct=False）；顺序 `trufor→pim`；调用/轮次 2/7；首次 finish 前 `trufor`；首次正式裁决 Fake/Tampered (g=Unmeasured, l=Measured)；LAST CHECK：`R1@t3 返回调查(local_closing)；R2@t6 纯重写(local_closing)`。
- **C**：裁决 `Uncertain/Uncertain`（overall_correct=False, local_correct=False）；顺序 `probe→trufor→pim`；调用/轮次 3/6；首次 finish 前 `probe→trufor→pim`；首次正式裁决 Uncertain/Uncertain (g=Measured, l=Measured)；LAST CHECK：`—`。

**C 组实际 MLLM 首次 finish 原文**
```text
<reasoning>
PROBE 工具返回的原始分数为 0.41837，位于 [0.4, 0.6) 区间，即“中间区间”，属于接近判别阈值的弱方向信号，仅能弱化整体 AI 生成的怀疑，但不能单独支持整体为 Real，也不能排除局部编辑。因此，PROBE 无法支持整体 Fake，也不能排除整体 Real。图像整体真伪尚无足够证据支持，需进一步调查局部内容编辑。

TruFor 工具返回的局部编辑检测分数为 0.2381，图级异常信号偏弱，且返回的候选区域 c1 响应为 0.715（区域响应中等），同区可靠性为 0.475（中等），但该区域的原图内容（镜片反射内容）与真实环境存在不一致，且 TruFor 的可靠性较低。PIM 工具返回的局部异常热图在该区域无高响应，且 PIM 未在该区域提供佐证，不能算作 PIM 的确认。因此，现有证据不足以支持局部编辑。

综上，图像整体真伪尚无足够证据支持，局部内容编辑也无足够证据支持。因此，调查已充分，无需继续。
</reasoning>
<finish_investigation>
整体真伪：PROBE 工具返回的原始分数为 0.41837，位于 [0.4, 0.6) 区间，即“中间区间”，属于接近判别阈值的弱方向信号，仅能弱化整体 AI 生成的怀疑，但不能单独支持整体为 Real，也不能排除局部编辑。因此，PROBE 无法支持整体 Fake，也不能排除整体 Real。图像整体真伪尚无足够证据支持。

局部内容编辑：TruFor 工具返回的局部编辑检测分数为 0.2381，图级异常信号偏弱，且返回的候选区域 c1 响应为 0.715（区域响应中等），同区可靠性为 0.475（中等），但该区域的原图内容（镜片反射内容）与真实环境存在不一致，且 TruFor 的可靠性较低。PIM 工具返回的局部异常热图在该区域无高响应，且 PIM 未在该区域提供佐证，不能算作 PIM 的确认。因此，现有证据不足以支持局部编辑。

剩余工具：已无剩余工具可调用，且现有证据已充分，无需继续。
</finish_investigation>
```

**C 组专家调用依据（各 expert_call 轮原始输出）**

- turn 1 tool=`probe` context=investigation phase=investigation
```text
<planning>
Suspected Region: none
Visual Observation: 图像为一张特写人像，焦点集中在人物面部，背景模糊。人物佩戴一副太阳镜，镜片反射出一个清晰的、色彩鲜艳的卡通画面，画面中有一个紫色的卡通生物（类似宝可梦中的“小火龙”）站在绿色草地上，背景有蓝天和树木。镜片反射的图像与真实环境（如人物面部、眼镜框架）在反射中形成对比，但反射图像的边缘与镜片形状匹配，且反射内容在镜片内呈现为一个完整的、无畸变的场景。镜片右侧部分反射出人物的另一侧面部轮廓，但该部分反射图像与镜片形状不完全匹配，存在轻微畸变。整体图像在镜片反射区域存在明显的“镜像”效果，但反射内容本身并非真实场景，而是被“投射”或“叠加”在镜片上。
Suspected Anomalies: 镜片反射内容与真实环境存在不一致，反射图像的边缘与镜片形状匹配，但反射内容本身并非真实场景，而是被“投射”或“叠加”在镜片上。镜片右侧部分反射图像与镜片形状不完全匹配，存在轻微畸变。整体图像在镜片反射区域存在明显的“镜像”效果，但反射内容本身并非真实场景，而是被“投射”或“叠加”在镜片上。
Tool Target & Hypothesis: <call_probe></call_probe> —— 由于图像中存在明显的反射内容，且反射内容与真实环境存在不一致，怀疑图像整体为 AI 生成或局部篡改。需要先通过 PROBE 工具判断图像整体真伪，以确定是否存在 AI 生成或局部篡改。
</planning>
<call_probe></call_probe>
```

- turn 2 tool=`trufor` context=investigation phase=investigation
```text
<reasoning>
PROBE 工具返回的原始分数为 0.41837，位于 [0.4, 0.6) 区间，即“中间区间”，属于接近判别阈值的弱方向信号，仅能弱化整体 AI 生成的怀疑，但不能单独支持整体为 Real，也不能排除局部编辑。因此，PROBE 无法支持整体 Fake，也不能排除整体 Real。图像整体真伪尚无足够证据支持，需进一步调查局部内容编辑。

由于图像中存在明显的镜片反射内容，且反射内容与真实环境存在不一致，怀疑图像存在局部编辑（如添加或替换反射内容）。目前尚未对局部内容进行调查，因此需调用局部编辑检测工具（TruFor 或 PIM）进行调查。由于 TruFor 和 PIM 均可检测局部编辑，且 TruFor 提供分数和热图，PIM 提供热图，因此可优先调用 TruFor 进行局部编辑检测，以获取更全面的证据。

调用 TruFor 后，可判断图像是否存在局部编辑，并定位可疑区域。若 TruFor 返回高响应区域，可进一步调用 PIM 进行验证。若 TruFor 返回低响应或无响应，可判断图像无局部编辑，或局部编辑证据不足。

当前调查状态：整体真伪未确定，局部编辑未调查。调用 TruFor 可获取局部编辑证据，若 TruFor 返回高响应区域，可进一步调用 PIM 进行验证。若 TruFor 返回低响应或无响应，可判断图像无局部编辑，或局部编辑证据不足。

因此，调用 TruFor 进行局部编辑检测是必要的，以获取局部编辑证据，从而判断图像是否存在局部编辑。
</reasoning>
<call_trufor></call_trufor>
```

- turn 3 tool=`pim` context=investigation phase=investigation
```text
<planning>
Suspected Region: [141, 327, 547, 620]
Visual Observation: 在原图中，该区域为人物佩戴的太阳镜镜片，镜片内反射出一个清晰的卡通画面（紫色生物站在绿色草地上），该画面与镜片形状匹配，但反射内容本身并非真实场景，而是被“投射”或“叠加”在镜片上。镜片右侧部分反射图像与镜片形状不完全匹配，存在轻微畸变。
Suspected Anomalies: 镜片反射内容与真实环境存在不一致，反射图像的边缘与镜片形状匹配，但反射内容本身并非真实场景，而是被“投射”或“叠加”在镜片上。镜片右侧部分反射图像与镜片形状不完全匹配，存在轻微畸变。整体图像在镜片反射区域存在明显的“镜像”效果，但反射内容本身并非真实场景，而是被“投射”或“叠加”在镜片上。
Tool Target & Hypothesis: <call_pim>[141, 327, 547, 620] —— TruFor 返回的候选区域 c1 响应为 0.715（区域响应中等），同区可靠性为 0.475（中等），但该区域的原图内容（镜片反射内容）与真实环境存在不一致，且 TruFor 的可靠性较低。因此，需要调用 PIM 对该区域进行复核，以确认是否存在局部编辑。
</planning>
<call_pim>[141, 327, 547, 620]</call_pim>
```

**C 组 LAST CHECK 反馈原文**

**C 组及 B 组主要证据摘要**

- B：`[{"evidence_id": "E-ed6eec74f0", "source": "trufor_expert", "tool": "trufor", "status": "measured", "raw_metric": 0.238065, "strength": 0.2381, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9162086844444275, "anomaly_peak_normalized_1000": [353, 447], "high_response_fraction": 0.08720522757255937, "confidence_mean": 0.8641919286357667, "low_confidence_fraction": 0.06346883245382585}, "top_candidates": [{"candidate_id": "c1", "bbox": [141, 327, 547, 620], "sources": ["trufor"], "mean_response": 0.71523, "reliability": 0.47549, "area_fraction": 0.087185, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [254, 625, 262, 628], "sources": ["trufor"], "mean_response": 0.504171, "reliability": 0.512557, "area_fraction": 2.1e-05, "strong_candidate": null, "strength_basis": null}]}, {"evidence_id": "E-b97166161a", "source": "pim_expert", "tool": "pim", "status": "measured", "raw_metric": null, "strength": 0.0, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.32549020648002625, "anomaly_peak_normalized_1000": [510, 505], "high_response_fraction": 0.0}, "top_candidates": [{"candidate_id": "c1", "bbox": [141, 327, 547, 620], "sources": ["trufor"], "mean_response": 0.71523, "reliability": 0.47549, "area_fraction": 0.087185, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [254, 625, 262, 628], "sources": ["trufor"], "mean_response": 0.504171, "reliability": 0.512557, "area_fraction": 2.1e-05, "strong_candidate": null, "strength_basis": null}]}]`

- C：`[{"evidence_id": "E-0d3078e09e", "source": "probe_dino_expert", "tool": "probe", "status": "measured", "raw_metric": 0.41837, "strength": 0.4184, "support": "Real", "map_stats": null, "top_candidates": []}, {"evidence_id": "E-ed6eec74f0", "source": "trufor_expert", "tool": "trufor", "status": "measured", "raw_metric": 0.238065, "strength": 0.2381, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9162086844444275, "anomaly_peak_normalized_1000": [353, 447], "high_response_fraction": 0.08720522757255937, "confidence_mean": 0.8641919286357667, "low_confidence_fraction": 0.06346883245382585}, "top_candidates": [{"candidate_id": "c1", "bbox": [141, 327, 547, 620], "sources": ["trufor"], "mean_response": 0.71523, "reliability": 0.47549, "area_fraction": 0.087185, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [254, 625, 262, 628], "sources": ["trufor"], "mean_response": 0.504171, "reliability": 0.512557, "area_fraction": 2.1e-05, "strong_candidate": null, "strength_basis": null}]}, {"evidence_id": "E-b97166161a", "source": "pim_expert", "tool": "pim", "status": "measured", "raw_metric": null, "strength": 0.0, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.32549020648002625, "anomaly_peak_normalized_1000": [510, 505], "high_response_fraction": 0.0}, "top_candidates": [{"candidate_id": "c1", "bbox": [141, 327, 547, 620], "sources": ["trufor"], "mean_response": 0.71523, "reliability": 0.47549, "area_fraction": 0.087185, "strong_candidate": null, "strength_basis": null}, {"candidate_id": "c2", "bbox": [254, 625, 262, 628], "sources": ["trufor"], "mean_response": 0.504171, "reliability": 0.512557, "area_fraction": 2.1e-05, "strong_candidate": null, "strength_basis": null}]}]`

### 重点样本 `columbia__canonxt_kodakdcs330_sub_19__edited`
- 重点原因：Columbia sub19 edited：是否保留合理单 TruFor 结案
- **A**：裁决 `Fake/Tampered`（overall_correct=True, local_correct=True）；顺序 `trufor`；调用/轮次 1/2；首次 finish 前 `—`；首次正式裁决 Fake/Tampered (g=Unmeasured, l=Measured)；LAST CHECK：`—`。
- **B**：裁决 `Fake/Tampered`（overall_correct=True, local_correct=True）；顺序 `trufor`；调用/轮次 1/3；首次 finish 前 `trufor`；首次正式裁决 Fake/Tampered (g=Unmeasured, l=Measured)；LAST CHECK：`—`。
- **C**：裁决 `Uncertain/Tampered`（overall_correct=False, local_correct=True）；顺序 `trufor→probe→pim`；调用/轮次 3/9；首次 finish 前 `trufor`；首次正式裁决 Uncertain/Tampered (g=Unmeasured, l=Measured)；LAST CHECK：`R1@t3 返回调查(closing_gap+coverage_review)；R2@t7 纯重写(coverage_review)`。

**C 组实际 MLLM 首次 finish 原文**
```text
<reasoning>
TruFor 返回的局部编辑检测分数为 0.999989（图级异常信号很强），其主要候选 c1 在区域 [454, 708, 766, 1000]（占全图 6.95%）表现出极强的异常响应（0.988，区域响应很强）和高可靠性（0.981，高）。该区域在原图中对应右下角疑似添加的叶片，其边缘模糊、与背景融合不自然，纹理与主植物不一致，与 TruFor 的高响应区域完全吻合。该响应区域的高可靠性（0.981）表明检测结果可信度高，且无具体同区反证（如可见水印、logo、时间戳、边框或文字），因此该候选可直接支持局部 Tampered。PROBE 尚未调用，无法提供整图真伪判断，但局部编辑已由 TruFor 提供可靠证据。PIM 未被调用，但 TruFor 的高响应区域已足够支持局部 Tampered，无需进一步复核。当前证据已充分回答局部编辑目标，且 PROBE 未测，无法支持或排除整体 AI 生成，因此整体真假仍需等待 PROBE 调用。剩余工具 PIM 无法改变局部编辑结论，且 PROBE 未测，无法支持或排除整体 AI 生成，因此无需继续调用。
</reasoning>
<finish_investigation>
整体真假：尚未充分调查，PROBE 未测，无法判断是否为 AI 生成或整体真实。
局部编辑：已充分调查，TruFor 返回高响应候选 c1（[454, 708, 766, 1000]）支持局部 Tampered，原图内容与异常响应区域吻合，可靠性高，无具体同区反证，因此局部 Tampered。
剩余工具：PIM 未调用，但 TruFor 的高响应区域已足够支持局部 Tampered，无需进一步复核；PROBE 未调用，无法支持或排除整体 AI 生成，因此无需继续调用。
</finish_investigation>
```

**C 组专家调用依据（各 expert_call 轮原始输出）**

- turn 1 tool=`trufor` context=investigation phase=investigation
```text
<planning>
Suspected Region: none
Visual Observation: 图像展示了一盆置于窗台的绿植，植物叶片宽大，叶脉清晰，花盆为编织篮样式，放置在黑色托盘上，背景为浅色墙面。右下角区域存在一个明显不自然的绿色叶片区域，其边缘与背景不连续，纹理与主植物不一致，疑似后期添加。
Suspected Anomalies: 右下角存在一个疑似后期添加的叶片，其边缘模糊、与背景融合不自然，纹理与主植物不一致，疑似局部编辑。
Tool Target & Hypothesis: <call_trufor></call_trufor> —— 针对右下角疑似添加的叶片区域进行局部编辑检测，判断是否存在内容添加或替换。
</planning>
<call_trufor></call_trufor>
```

- turn 4 tool=`probe` context=review_investigation phase=investigation
```text
<planning>
Suspected Region: none
Visual Observation: 图像展示了一盆置于窗台的绿植，植物叶片宽大，叶脉清晰，花盆为编织篮样式，放置在黑色托盘上，背景为浅色墙面。右下角区域存在一个明显不自然的绿色叶片区域，其边缘与背景不连续，纹理与主植物不一致，疑似后期添加。
Suspected Anomalies: 右下角存在一个疑似后期添加的叶片，其边缘模糊、与背景融合不自然，纹理与主植物不一致，疑似局部编辑。
Tool Target & Hypothesis: <call_probe></call_probe> —— 调用 PROBE 以获取整图真伪判断，因为当前整体真假未测，且局部 Tampered 已确认，根据项目规则，局部 Tampered 时整体必须为 Fake。
</planning>
<call_probe></call_probe>
```

- turn 5 tool=`pim` context=investigation phase=investigation
```text
<reasoning>
PROBE 返回的整图真伪分数为 0.0123（原始分数在 [0,0.2) 区间，属于“低”档），大幅减弱了整图 AI 生成的嫌疑，但并未建立整体为 Real 的结论，且不排斥局部编辑。根据项目规则，局部 Tampered 时整体必须为 Fake，但 PROBE 的低分与局部 Tampered 的证据存在矛盾。因此，需要进一步调查整体真假是否为 Fake。PIM 未被调用，但 TruFor 的高响应区域已足够支持局部 Tampered，无需进一步复核。当前证据已充分回答局部编辑目标，但整体真假仍需进一步调查，因此需要调用 PIM 以确认局部编辑是否为 AI 生成或后期添加。
</reasoning>
<call_pim></call_pim>
```

**C 组 LAST CHECK 反馈原文**

- round 0 turn 3 mode=normal types=['closing_gap', 'coverage_review'] allowed_tools=['probe']
```text
[System: LAST CHECK（返回调查阶段）：以下复核问题尚未解决。当前只允许一个动作：调用一个当前仍被允许且可用的专家（只输出一个 <call_x>，bbox 可选），或输出 <finish_investigation> 分别说明总体真实性与局部编辑两个调查目标为何已获足够证据/为何无需补测。本轮不要输出 <verdict>。补测后请重新评估两个独立调查目标，由你自主决定继续调用或再次输出 <finish_investigation>；若现有证据已能回答两个目标，无需机械调用全部剩余专家。
结案补测复核：你的结案以“`probe` 尚未调用/未测量”作为 Uncertain 的主要原因。请判断该测量是否能补足总体真实性或局部编辑目标的缺口：若能，输出一个当前允许的对应 <call_x>；若认为不适用或不会实质改变任一分项，请在 <finish_investigation> 明确说明理由。
证据覆盖复核：
- 正式裁决拟将局部判为 Tampered，但总体 verdict 不是 Fake；项目规则要求局部确认 Tampered 时总体必须为 Fake。请结合已有证据重新评估总体与局部关系并在结束调查理由中说明；当前复核权限不允许为该问题补测。
- “后期添加”从异常图断言了具体编辑过程；异常图只是响应候选，不是编辑历史。请在结束调查或后续正式裁决时改为描述响应位置、强度及其局限。
]
```

- round 1 turn 7 mode=final types=['coverage_review'] allowed_tools=[]
```text
[System: LAST CHECK（正式裁决纯重写）：当前留在正式裁决阶段，只要求依据已有证据重新提交一个合法 <verdict>。请修正以下复核问题；不得编造未执行的测量。
证据覆盖复核：
- 局部拟判 Tampered 但总体 verdict 不是 Fake；请仅依据已有证据重新提交合法 <verdict>：把总体改为 Fake，或说明该局部 Tampered 不成立并相应降级局部。
- “后期添加”从异常图断言了具体编辑过程；请仅依据已有证据重新提交合法 <verdict>，在 reasoning/报告中改为描述响应位置、强度及其局限。
]
```

**C 组及 B 组主要证据摘要**

- B：`[{"evidence_id": "E-25eead93e2", "source": "trufor_expert", "tool": "trufor", "status": "measured", "raw_metric": 0.999989, "strength": 1.0, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9999802112579346, "anomaly_peak_normalized_1000": [665, 722], "high_response_fraction": 0.0694919162326389, "confidence_mean": 0.9909504614069091, "low_confidence_fraction": 0.0}, "top_candidates": [{"candidate_id": "c1", "bbox": [454, 708, 766, 1000], "sources": ["trufor"], "mean_response": 0.987994, "reliability": 0.980737, "area_fraction": 0.069492, "strong_candidate": null, "strength_basis": null}]}]`

- C：`[{"evidence_id": "E-25eead93e2", "source": "trufor_expert", "tool": "trufor", "status": "measured", "raw_metric": 0.999989, "strength": 1.0, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9999802112579346, "anomaly_peak_normalized_1000": [665, 722], "high_response_fraction": 0.0694919162326389, "confidence_mean": 0.9909504614069091, "low_confidence_fraction": 0.0}, "top_candidates": [{"candidate_id": "c1", "bbox": [454, 708, 766, 1000], "sources": ["trufor"], "mean_response": 0.987994, "reliability": 0.980737, "area_fraction": 0.069492, "strong_candidate": null, "strength_basis": null}]}, {"evidence_id": "E-5f58ae0233", "source": "probe_dino_expert", "tool": "probe", "status": "measured", "raw_metric": 0.012288, "strength": 0.0123, "support": "Real", "map_stats": null, "top_candidates": []}, {"evidence_id": "E-7b08a7147b", "source": "pim_expert", "tool": "pim", "status": "measured", "raw_metric": null, "strength": 0.0695, "support": "Uncertain", "map_stats": {"anomaly_peak": 0.9960784316062927, "anomaly_peak_normalized_1000": [548, 911], "high_response_fraction": 0.06953373661747685}, "top_candidates": [{"candidate_id": "c1", "bbox": [454, 708, 766, 1000], "sources": ["pim", "trufor"], "mean_response": 0.987994, "reliability": 0.980586, "area_fraction": 0.070449, "strong_candidate": null, "strength_basis": null}]}]`

## 7. 六个问题的数据回答

1. **明确两个调查目标后，是否增加首正式裁决前的自主调查？**：B→C：首位专家后立即 finish 由 14/16 变为 5/16；首正式裁决前局部已测 4/16→12/16、两维均已测 2/16→11/16、已测≥2专家 2/16→11/16；调查阶段主动补测 4→22 次。首裁前自主调查 增加。

2. **是否降低 LAST CHECK 被动推动调查的比例？**：B→C：LAST CHECK 后补测由 25 次（13 样本）变为 10 次（5 样本）；返回调查 13→6 次（13→5 样本），纯裁决重写 13→10 次；LAST CHECK 复核轮次 26→16。被动 LAST CHECK 推动调查的样本比例 13/16（81.2%）→5/16（31.2%）。

3. **是否保留合理的单/双专家结案？**：最终单/双/三专家结案：A=1/11/4，B=1/1/14，C=0/0/16；C 单专家样本 []，双专家样本 []。合理单/双专家结案未保留（C 单+双=0，全部结案均调用三位；B 单+双=2）。前两位专家已覆盖整图+局部两维却仍调用第三位的样本：B 14/16，C 16/16（C: ['mnw__Real__DIV2K_valid_HR__0858__q95', 'autosplice__51724__authentic', 'columbia__canonxt_kodakdcs330_sub_19__edited', 'autosplice__44747__edited', 'autosplice__67476__edited', 'autosplice__55762__edited', 'eb_gen_024_cat__original', 'eb_gen_024_cat__edited', 'eb_gen_026_bird__original', 'eb_gen_026_bird__edited', 'mnw__Real__DIV2K_valid_HR__0824__q95', 'genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95', 'genimage__SD15__836_sdv5_00039__q95', 'eb_gen_110_gecko__edited', 'genimage__Midjourney__303_midjourney_198__q95', 'autosplice__51724__edited']）。说明 C 将“两目标独立”部分执行成了固定三位调用；未满足“证据足够可自主结束/不设固定调用数量”的要求。

4. **新增调查是否改善检测、局部检出与定位？**：B→C：总体判对 13→13/16、总体弃权 1→2、真图 FP 2→1/4、Fake 检出 11→11/12；局部 Tampered 4→4/8、未编辑局部 FP 2→1/8、编辑局部弃权 3→2/8、both 8→7/16；mask-bbox IoU 0.4011→0.3097、mask-pixel IoU 0.3097→0.2512。A→C：总体 14→13、局部T 4→4、both 8→7、真图FP 0→1、局部FP 1→1。

5. **是否减少 §14.146 额外轮次和推理成本？**：B→C：专家调用 45→48（均值 2.812→3.0），模型轮次 118→110（均值 7.375→6.875）；阶段轮次 investigation 74→72、verdict 44→38、review 27→20（review_investigation 13→6，review_verdict 14→14）；finish 次数 29→22，纯裁决重写 14→13；输入 token 2472188→2290174、输出 token 60820→56754；端到端均值 234.3045→212.5089s（P95 396.1703→290.7022s），调查均值 221.9096→200.7652s，synthesis 均值 12.2863→11.6393s；格式重试 6→4，截断 4→4，协议违规 0→0，verdict 校验失败 1/16（['columbia__canonxt_kodakdcs330_sub_19__edited']），预算耗尽 0/16，synthesis 完成 15/16（未完成：{'completed': 15, 'skipped_invalid_verdict': 1}）。

6. **是否值得扩原60图完整回归？**：暂不建议直接扩原60图完整回归。正向变化（B→C）：首裁前≥2专家 2→11、首位专家后立即 finish 14→5、LAST CHECK 返回 13→6、LAST CHECK 后补测 25→10、总体判对 13→13、局部T 4→4、真图FP 2→1、局部FP 2→1、端到端均值 234.3045→212.5089s（下降）。阻碍扩60的关键问题：无单/双专家结案（16/16 最终三专家）；两维已覆盖仍机械调第三位（14→16/16）；both 正确 8→7；bbox IoU 0.4011→0.3097；pixel IoU 0.3097→0.2512；verdict 校验失败 1/16。建议先校准停止条件/避免机械三位与 IoU/验证问题，再评估60图。


## 8. 产物清单
- `records.json/jsonl`、`failures.json`、`run_meta.json`、`samples_16.json`
- `runs/pilot3/`、`runs/rest13/`（records/run_meta/traces/run.log）
- `analysis/report.md`、`summary.json`、`per_image_16.csv/json`、`cases.json`、`prompt_comparison.json`、`prompts/`
