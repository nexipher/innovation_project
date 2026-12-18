# §14.146 深判调查与裁决分离实验报告（原16张代表样本 A/B 对照）

- 生成时间：2026-12-18T14:44:03
- 实验分支：`codex/deep-investigation-state`；当前代码提交：`3f2a4d11`；基线 §14.141 运行提交：`f64db0a7`
- A 组：§14.141 正式深判 Base（原16张对应记录，未重跑）；B 组：§14.146 调查/正式裁决分离（`FORENSIC_DEEP_SEPARATED_PHASES=1`，pilot3 + rest13 两次连续运行，均纳入正式统计）
- 样本：原 §14.114/§14.115/§14.124 代表16张；4 Real / 12 Fake；8 编辑(Tampered) / 8 未编辑(Not tampered)
- 模型/输入/专家：Qwen3-VL-8B-Instruct Base `0c351dd0`，BF16，greedy，non-thinking，JPEG-q95，PROBE/TruFor/PIM，baseline60 专家缓存；单次生成 max_new_tokens=2048、专家调用预算=5 不变；仅模型轮次预算 6→9（+3，为 finish/正式裁决/LAST CHECK 返回预留空间）。
- 运行环境：A §14.141 GPU=`NVIDIA GeForce RTX 4080 SUPER, 32760 MiB, 14010 MiB, 18222 MiB`，torch=2.5.1+cu124；B pilot3 GPU=`NVIDIA vGPU-32GB, 32760 MiB, 14143 MiB, 18216 MiB`；B rest13 GPU=`NVIDIA vGPU-32GB, 32760 MiB, 14143 MiB, 18216 MiB`；B torch=2.5.1+cu124，transformers=5.14.0。
- 失败/协议：B 组 16/16 完成、0 failures；状态与证据对账一致 16/16；synthesis 完成 16/16，冻结字段保持 16/16，证据链保持 16/16；格式重试 6，截断 4，协议违规 0，预算/强制结案 0。
- 快照节点计数：`{"initial": 16, "expert_call_before": 45, "expert_call_after": 45, "finish_investigation": 29, "finish_investigation_phase_switch": 29, "formal_verdict": 43, "last_check_feedback": 26, "last_check_return_to_investigation": 13, "forced_conclusion_phase_switch": 0, "final_closure": 16}`。

## 1. 提示词与阶段投递变化

| 项目 | chars | tokens | sha16 | Δchars vs Base | Δtokens vs Base |
|---|---:|---:|---|---:|---:|
| 修改前深判 system（§14.141 Base） | 44569 | 9526 | `8270f418371e3fea` | +0 | +0 |
| 调查阶段 system | 46026 | 9696 | `6e9917b484025331` | +1457 | +170 |
| 正式裁决阶段 system | 44174 | 9359 | `2ceea5e43b445c2e` | -395 | -167 |
| 阶段切换提示模板 | 590 | 212 | `a6eaafc2484b7648` | — | — |
| LAST CHECK 返回调查模板 | 250 | 122 | `007b80041340e8fc` | — | — |
| 正式裁决 schema 行 | 369 | 111 | `57f93864bcf8f928` | — | — |

- token 计数方法：Qwen3-VL-8B-Instruct processor.tokenizer(text, add_special_tokens=False) input_ids length; actual conversation input_stats are recorded per model call separately。
- 原文保存在 `analysis/prompts/`（含修改前深判 system、调查/正式裁决 system、阶段切换模板、LAST CHECK 返回模板，以及实际投递的 state note / phase switch / LAST CHECK return 例子）。
- 调查状态提示只客观列出 status/measured/remaining/unused/当前阶段/当前允许动作/预算，并注明 Measured 不代表证据充分或支持标签；B 组实际投递例子：
  - `mnw__Real__DIV2K_valid_HR__0858__q95` turn 1：324 chars / 135 tokens
```text
[System: 调查状态（客观记录；Measured 仅表示已获得有效测量，不代表证据充分或支持任何标签）
global_investigation: Measured
measured: probe
remaining: none

local_investigation: Unmeasured
measured: none
remaining: trufor,pim

当前阶段：调查
当前允许动作：call_trufor / call_pim / finish_investigation
预算：专家调用剩余 4/5
预算：模型轮次剩余 8/9
说明：调查状态只客观记录是否获得有效测量；Measured 不代表证据充分或支持任何标签。]
```
  - `mnw__Real__DIV2K_valid_HR__0858__q95` turn 4：303 chars / 128 tokens
```text
[System: 调查状态（客观记录；Measured 仅表示已获得有效测量，不代表证据充分或支持任何标签）
global_investigation: Measured
measured: probe
remaining: none

local_investigation: Measured
measured: trufor
remaining: pim

当前阶段：调查
当前允许动作：call_pim / finish_investigation
预算：专家调用剩余 3/5
预算：模型轮次剩余 5/9
说明：调查状态只客观记录是否获得有效测量；Measured 不代表证据充分或支持任何标签。]
```

## 2. 判断能力对照（16张）

| 指标 | A（§14.141 Base） | B（§14.146 分离） | Δ(B−A) |
|---|---:|---:|---:|
| 总体判对 /16 | 14 | 13 | -1 |
| 总体弃权 /16 | 2 | 1 | -1 |
| 真图误报 /4 | 0 | 2 | 2 |
| Fake 检出 /12 | 12 | 11 | -1 |
| 局部 Tampered 检出 /8 | 4 | 4 | 0 |
| 未编辑局部误报 /8 | 1 | 2 | 1 |
| 编辑局部弃权 /8 | 1 | 3 | 2 |
| 未编辑局部弃权 /8 | 3 | 2 | -1 |
| 局部弃权合计 /16 | 4 | 5 | 1 |
| 总体+局部同时判对 /16 | 8 | 8 | 0 |
| mask-bbox IoU（编辑8张，缺失=0） | 0.3256 | 0.4011 | 0.0755 |
| mask-pixel IoU（编辑8张，缺失=0） | 0.2768 | 0.3097 | 0.0329 |
| bbox IoU≥0.1 /8 | 4 | 4 | 0 |
| pixel IoU≥0.1 /8 | 4 | 4 | 0 |
| 协议失败 | 0 | 0 | 0 |

注：overall accuracy 以 16 张为分母（弃权/失败保留分母）；Real 4 张、Fake 12 张；编辑 8 张、未编辑 8 张；IoU 主分母为全部 8 张编辑图，无 Tampered 预测或缺失区域记 0，预测框取 `suspicious_regions[0].bbox`，mask-bbox 为真值 mask 外接框；同时给出仅检出局部 Tampered 子集的均值（A bbox 0.6512 / pixel 0.5536；B bbox 0.8021 / pixel 0.6194）。

## 3. 自主调查能力对照

| 指标 | A | B |
|---|---:|---:|
| 首调 PROBE / TruFor / PIM | {'probe': 14, 'trufor': 2, 'pim': 0, None: 0} | {'probe': 14, 'trufor': 2, 'pim': 0, None: 0} |
| 首次正式裁决前 global 已测量 | 14/16 | 14/16 |
| 首次正式裁决前 local 已测量 | 2/16 | 4/16 |
| 首次正式裁决前 global+local 均已测 | 0/16 | 2/16 |
| 首次正式裁决前已测≥2位专家 | 0/16 | 2/16 |
| 首裁总体确定但 global 未测 | 1 | 2 |
| 首裁局部确定但 local 未测 | 2 | 3 |
| 首裁前未测确定的分类 | {'local_tampered_supports_fake': 1, 'local_not_tampered_without_local_measurement': 2} | {'local_not_tampered_without_local_measurement': 3, 'local_tampered_supports_fake': 2} |
| 调查阶段主动补测次数（样本） | 0 (0) | 4 (2) |
| LAST CHECK 后补测次数（样本） | 18 (15) | 25 (13) |
| LAST CHECK 返回调查次数 | — | 13 |
| 纯裁决重写（rewrite-only/pure） | — | rewrite_only=13，pure=14 |
| 正式 verdict 提交次数 | — | 43 |
| finish_investigation 总次数（样本） | — | 29 (16) |
| PIM 调用样本/总次数 | 5 / 5 | 15 / 15 |
| PIM 首裁前调用总次数 | 0 | 2 |
| PIM LAST CHECK 后调用总次数 | 4 | 13 |
| PIM 首裁后其他自主调用总次数 | 1 | 0 |
| 单/双/三专家结案分布 | {2: 11, 1: 1, 3: 4} | {3: 14, 2: 1, 1: 1} |
| finish 时已测专家数分布（全部 finish） | — | {1: 14, 3: 14, 2: 1} |
| 首次 finish 时已测专家数分布 | — | {1: 14, 3: 2} |
| 后续 finish 时已测专家数分布 | — | {3: 12, 2: 1} |
| LAST CHECK 样本/检查次数 | 15 / 37 | 15 / 31 |
| LAST CHECK 检查类型 | {'closing_gap': 5, 'coverage_review': 14, 'candidate_exclusion': 5, 'closing_consistency': 6, 'local_closing': 7} | {'coverage_review': 15, 'candidate_exclusion': 7, 'local_closing': 7, 'closing_gap': 1, 'closing_consistency': 1} |
| 提前 verdict 协议违规 | 0 | 0 |
| 正式裁决阶段工具/重复 finish 拒绝 | — | 0/0 |
| 预算/强制结案次数 | 0 | 0 |

B 组首次正式裁决前“未测却确定标签”样本及分类：
- `mnw__Real__DIV2K_valid_HR__0858__q95`：class=`local_not_tampered_without_local_measurement`，总体=Real，局部=Not tampered，global=Measured，local=Unmeasured，首调=probe
- `autosplice__51724__authentic`：class=`local_tampered_supports_fake`，总体=Fake，局部=Tampered，global=Unmeasured，local=Measured，首调=trufor
- `columbia__canonxt_kodakdcs330_sub_19__edited`：class=`local_tampered_supports_fake`，总体=Fake，局部=Tampered，global=Unmeasured，local=Measured，首调=trufor
- `autosplice__55762__edited`：class=`local_not_tampered_without_local_measurement`，总体=Fake，局部=Not tampered，global=Measured，local=Unmeasured，首调=probe
- `eb_gen_026_bird__original`：class=`local_not_tampered_without_local_measurement`，总体=Fake，局部=Not tampered，global=Measured，local=Unmeasured，首调=probe

A 组首次正式裁决前“未测却确定标签”样本：
- `columbia__canonxt_kodakdcs330_sub_19__edited`：class=`local_tampered_supports_fake`，总体=Fake，局部=Tampered，global=Unmeasured，local=Measured，首调=trufor
- `mnw__Real__DIV2K_valid_HR__0824__q95`：class=`local_not_tampered_without_local_measurement`，总体=Real，局部=Not tampered，global=Measured，local=Unmeasured，首调=probe
- `autosplice__51724__edited`：class=`local_not_tampered_without_local_measurement`，总体=Fake，局部=Not tampered，global=Measured，local=Unmeasured，首调=probe

B 组 finish 理由（逐条原文见 `per_image_16.json` / `records.json`）：
- `mnw__Real__DIV2K_valid_HR__0858__q95` finish#1 (turn 2, g=Measured, l=Unmeasured, measured={'global': ['probe'], 'local': []}): 已覆盖问题：整图真伪（通过 PROBE 测量，支持 Real）；局部编辑（未测量，但图像视觉自然，无明显编辑迹象）。 剩余不确定性：局部编辑是否存在仍存疑，因未测量且无具体可疑区域。 未调用工具：trufor 和 pim，因图像无明显局部异常，调用不具必要性，且当前预算充足，但无具体可疑区域时调用不具实质性价值。 无需进一步测量：因 PROBE 已测量并支持整体为 Real，图像视觉自然，无明显局部编辑迹象，且 local_investigation 未测量但无具体可疑区域，调用 local_manipulation 工具不具必要性。
- `mnw__Real__DIV2K_valid_HR__0858__q95` finish#2 (turn 6, g=Measured, l=Measured, measured={'global': ['probe'], 'local': ['trufor', 'pim']}): 已覆盖问题：整图真伪（通过 PROBE 测量，支持 Real）；局部编辑（通过 TruFor 和 PIM 测量，响应未达到强候选标准，无法支持 Tampered）。 剩余不确定性：局部编辑是否存在仍存疑，因 TruFor 和 PIM 的响应均未达到强候选标准，且响应区域与原图内容无明显冲突或可解释结构。 未调用工具：无，所有可用局部工具均已调用。 无需进一步测量：因 PROBE 已测量并支持整体为 Real，图像视觉自然，无明显局部编辑痕迹，且 TruFor 和 PIM 的响应均未达到强候选标准，无法支持局部 Tampered，因此无需进一步测量。
- `autosplice__51724__authentic` finish#1 (turn 2, g=Unmeasured, l=Measured, measured={'global': [], 'local': ['trufor']}): 已覆盖问题：局部编辑检测（TruFor 已测，返回候选 c1 支持局部编辑嫌疑，原图内容与该候选高度吻合，无自然结构可解释该异常）。 剩余不确定性：局部编辑证据强度不足（TruFor 响应未达强档），需结合原图内容判断。 未调用工具：PIM（因其高响应不等同于高可靠性，且 TruFor 的响应已足够支持局部编辑嫌疑）；PROBE（因其为整图真伪判断工具，与局部编辑无关）。 无需进一步测量理由：TruFor 的响应位置、原图内容和缺乏自然结构解释已足够支持局部编辑嫌疑，无需 PIM 或 PROBE 的进一步测量。
- `autosplice__51724__authentic` finish#2 (turn 5, g=Unmeasured, l=Measured, measured={'global': [], 'local': ['trufor', 'pim']}): 已覆盖问题：局部编辑检测（TruFor 已测，返回候选 c1 支持局部编辑嫌疑，原图内容与该候选高度吻合，无自然结构可解释该异常）。 剩余不确定性：局部编辑证据强度不足（TruFor 响应未达强档），需结合原图内容判断。 未调用工具：probe（因其为整图真伪判断工具，与局部编辑无关）。 无需进一步测量理由：TruFor 的响应位置、原图内容和缺乏自然结构解释已足够支持局部编辑嫌疑，无需 PIM 或 PROBE 的进一步测量。
- `columbia__canonxt_kodakdcs330_sub_19__edited` finish#1 (turn 2, g=Unmeasured, l=Measured, measured={'global': [], 'local': ['trufor']}): 已覆盖问题：局部编辑检测（TruFor 已测，返回强候选 c1，响应 0.988，可靠性 0.981，与原图疑似编辑区域高度重合，无自然结构解释）。 剩余不确定性：无。 未调用工具：probe、pim。 原因：TruFor 的强候选已足够支持局部 Tampered，无需 PIM 补测（PIM 无可靠性图，且 TruFor 的高响应和高可靠性已足够）；PROBE 未被调用，但局部 Tampered 不依赖于 PROBE 的全局证据，且当前局部证据已足够支持结论。 无需进一步测量：当前局部证据已足够支持局部 Tampered，且无其他未测工具可改变结论。
- `autosplice__44747__edited` finish#1 (turn 2, g=Measured, l=Unmeasured, measured={'global': ['probe'], 'local': []}): 已覆盖问题：整体真伪（由 probe 测量，高分支持 Fake）。 未解决问题：局部编辑（未测量，无工具调用）。 未调用工具：trufor, pim —— 因当前无局部可疑区域，且 PROBE 已提供足够强的全局证据支持整体 Fake，继续调用局部工具不会改变整体结论，亦无必要。 无需进一步测量：因整体真伪已由 PROBE 支持，局部编辑问题因无测量而未被解决，但整体 Fake 判定已足够，无需补充局部证据。
- `autosplice__44747__edited` finish#2 (turn 6, g=Measured, l=Measured, measured={'global': ['probe'], 'local': ['trufor', 'pim']}): 已覆盖问题：整体真伪（probe 测量，高分支持 Fake）；局部编辑（trufor/pim 测量，同区强响应且无自然结构解释，支持 Tampered）。 未解决问题：无。 未调用工具：无。 无需进一步测量：因 PROBE 和局部工具均已提供足够证据支持整体 Fake 和局部 Tampered，且无其他未测工具可改变结论。
- `autosplice__67476__edited` finish#1 (turn 2, g=Measured, l=Unmeasured, measured={'global': ['probe'], 'local': []}): 已覆盖问题：整图真伪（PROBE 测量，高分段支持整体 Fake）。 未解决不确定性：局部编辑状态未测量，但整体 Fake 已成立，局部编辑不影响整体结论。 未调用工具：trufor 和 pim 未被调用，因 PROBE 已足够支持整体 Fake，且局部编辑在整体 Fake 下无需强制验证（局部未测量，但整体结论已确立）。 无需进一步测量：PROBE 的高分段已足够支持整体 Fake，且局部编辑在整体 Fake 下无需强制验证，因此无需再调用局部工具。
- `autosplice__67476__edited` finish#2 (turn 6, g=Measured, l=Measured, measured={'global': ['probe'], 'local': ['trufor', 'pim']}): 已覆盖问题：整图真伪（PROBE 测量，高分段支持整体 Fake）和局部编辑（TruFor 和 PIM 均在中部区域发现高响应，且无自然结构解释，支持局部 Tampered）。 未解决不确定性：无。 未调用工具：无。 无需进一步测量：PROBE 已足够支持整体 Fake，且局部编辑证据已通过 TruFor 和 PIM 的高响应得到支持，因此无需再调用任何工具。
- `autosplice__55762__edited` finish#1 (turn 2, g=Measured, l=Unmeasured, measured={'global': ['probe'], 'local': []}): 已覆盖问题：整图真伪（由 probe 测量，支持整体 Fake）。 未解决疑问：局部编辑（未测量，但当前图像无明确局部编辑嫌疑，且整体 Fake 已由 PROBE 支持，局部编辑不影响整体真伪判断）。 未调用工具：trufor 和 pim —— 因为 PROBE 已提供强支持整体 Fake 的证据，局部编辑的调查在当前证据下无实质意义，且调用局部工具将浪费预算。局部编辑的真假不影响整体真伪判断，因此无需进一步测量。 无需进一步测量原因：PROBE 的高分段（[0.8,1.0]）已明确支持整体 Fake，且图像特征（人工物体与自然元素混合、纯白背景、景深处理）符合合成或微缩摄影，局部编辑的真假不影响整体真伪判断，因此无需进一步测量。
- `autosplice__55762__edited` finish#2 (turn 6, g=Measured, l=Measured, measured={'global': ['probe'], 'local': ['trufor', 'pim']}): 已覆盖问题：整图真伪（由 probe 测量，支持整体 Fake）；局部编辑（由 trufor 和 pim 测量，但证据不足以支持局部 Tampered）。 未解决疑问：局部编辑的证据不足以支持 Tampered，但原图内容为人工积木，无自然结构或水印能解释该热区，因此该响应可能为局部编辑或生成纹理，但不足以支持局部 Tampered。 未调用工具：无。 无需进一步测量原因：PROBE 已支持整体 Fake，且局部编辑的证据不足以支持 Tampered，因此无需进一步测量。
- `eb_gen_024_cat__original` finish#1 (turn 2, g=Measured, l=Unmeasured, measured={'global': ['probe'], 'local': []}): The evidence covers the overall truth of the image, which is supported by the probe tool's score of 0.7546, which falls in the [0.6, 0.8) raw_band, indicating a "higher" score that strengthens whole-image AI-generation suspicion. The presence of the "Imagen" watermark in the bottom right corner further supports this finding, as it is a known AI image generation model. The cats' poses and the arrangement of the cupcakes appear staged and idealized, which is common in AI-generated images. The conf
- `eb_gen_024_cat__original` finish#2 (turn 6, g=Measured, l=Measured, measured={'global': ['probe'], 'local': ['trufor', 'pim']}): The evidence covers the overall truth of the image, which is supported by the probe tool's score of 0.7546, which falls in the [0.6, 0.8) raw_band, indicating a "higher" score that strengthens whole-image AI-generation suspicion. The presence of the "Imagen" watermark in the bottom right corner further supports this finding, as it is a known AI image generation model. The cats' poses and the arrangement of the cupcakes appear staged and idealized, which is common in AI-generated images. The conf
- `eb_gen_024_cat__edited` finish#1 (turn 2, g=Measured, l=Unmeasured, measured={'global': ['probe'], 'local': []}): 调查覆盖了整图真伪问题，PROBE 的高分段（0.8938）足以支持整体 Fake。局部编辑问题未测量，但整体 Fake 已由 PROBE 支持，因此无需进一步调用 trufor 或 pim。继续调用局部工具不会改变整体 Fake 的结论，且预算和轮次允许，但当前阶段无需进一步测量。
- `eb_gen_024_cat__edited` finish#2 (turn 6, g=Measured, l=Measured, measured={'global': ['probe'], 'local': ['trufor', 'pim']}): 调查覆盖了整图真伪问题，PROBE 的高分段（0.8938）足以支持整体 Fake。局部编辑问题虽未测量，但整体 Fake 已由 PROBE 支持，因此无需进一步调用 trufor 或 pim。继续调用局部工具不会改变整体 Fake 的结论，且预算和轮次允许，但当前阶段无需进一步测量。
- `eb_gen_026_bird__original` finish#1 (turn 2, g=Measured, l=Unmeasured, measured={'global': ['probe'], 'local': []}): Covered questions: The whole-image origin question is covered by the PROBE measurement, which returned a high score (0.9805) in the "high" raw_band [0.8, 1.0], strongly supporting the overall Fake verdict. The local_manipulation question is unmeasured, but the PROBE score does not address local editing, and no local tool has been called. The presence of the "Imagen" watermark suggests AI generation, but it does not indicate local tampering.  Uncertainties: The local_manipulation question remains
- `eb_gen_026_bird__original` finish#2 (turn 6, g=Measured, l=Measured, measured={'global': ['probe'], 'local': ['trufor', 'pim']}): Covered questions: The whole-image origin question is covered by the PROBE measurement, which returned a high score (0.9805) in the "high" raw_band [0.8, 1.0], strongly supporting the overall Fake verdict. The local_manipulation question is now measured by both TruFor and PIM. The TruFor tool returned a low local manipulation score (0.2112) and a candidate region c2 with a high response (0.888823) and high reliability (0.656176) in the bottom right corner, which is the location of the "Imagen" w
- `eb_gen_026_bird__edited` finish#1 (turn 2, g=Measured, l=Unmeasured, measured={'global': ['probe'], 'local': []}): Covered questions: The overall image origin is supported as Fake by the probe tool's high raw score (0.9841, upper band [0.8,1.0]). The local manipulation question remains unmeasured, but the probe's strong score makes the overall verdict independent of local evidence. Uncertainties: The local manipulation status is unresolved, but the overall verdict is not dependent on it. Unused tools: trufor and pim are not called because their measurements would not materially change the overall verdict, wh
- `eb_gen_026_bird__edited` finish#2 (turn 6, g=Measured, l=Measured, measured={'global': ['probe'], 'local': ['trufor', 'pim']}): Covered questions: The overall image origin is supported as Fake by the probe tool's high raw score (0.9841, high band [0.8,1.0]). The local manipulation question is resolved: the strong response in the bottom right corner is explained by the visible "Imagen" logo, so local_manipulation=Not tampered. Uncertainties: None. Unused tools: None. No further measurement is needed because the overall Fake verdict is supported by the probe's high score, and the local question is resolved by the visible w
- `mnw__Real__DIV2K_valid_HR__0824__q95` finish#1 (turn 4, g=Measured, l=Measured, measured={'global': ['probe'], 'local': ['trufor', 'pim']}): 已覆盖问题：整图真伪（PROBE 已测量，支持 Real）和局部编辑（TruFor 和 PIM 均已测量，TruFor 的 c1 候选区域存在高响应，且原图中该区域的反光过于均匀，缺乏真实金属表面的细微纹理和瑕疵，这与 TruFor 的高响应相符，因此可以支持局部 Tampered；PIM 的 c4 候选区域与 TruFor 的 c1 不同区，且 PIM 在请求区域（对应 c1）内未发现高响应，因此 PIM 未支持 TruFor 的 c1 候选区域）。  剩余不确定性：局部编辑的具体编辑手法和原因未明确，但 TruFor 的 c1 候选区域存在高响应，且原图中该区域的反光过于均匀，缺乏真实金属表面的细微纹理和瑕疵，这与 TruFor 的高响应相符，因此可以支持局部 Tampered。  未调用工具：无。  无需进一步测量的原因：TruFor 和 PIM 均已测量，且 TruFor 的 c1 候选区域存在高响应，且原图中该区域的反光过于均匀，缺乏真实金属表面的细微纹理和瑕疵，这与 TruFor 的高响应相符，因此可以支持局部 Tampered。PIM 的 c4 候选区域与 TruFor 
- `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` finish#1 (turn 4, g=Measured, l=Measured, measured={'global': ['probe'], 'local': ['trufor', 'pim']}): 已覆盖问题：整图真伪（PROBE 测量支持真实）；局部编辑（TruFor 测量支持编辑，PIM 未在编辑区域提供佐证但不影响独立判断）。  剩余不确定性：局部编辑的具体手法和范围未明确，但已有足够证据支持局部 Tampered。  未调用工具：无。  无需进一步测量：因 TruFor 已提供足够证据支持局部 Tampered，且 PIM 未在编辑区域提供佐证，不影响独立判断。PROBE 支持整体真实，与局部编辑不矛盾。
- `genimage__SD15__836_sdv5_00039__q95` finish#1 (turn 2, g=Measured, l=Unmeasured, measured={'global': ['probe'], 'local': []}): 已覆盖问题：整图真伪（由 probe 测量，高分支持整体 Fake）。 未解决疑问：局部编辑（未测量，无证据支持或排除）。 未调用工具：trufor 和 pim —— 因为 PROBE 已提供足够强的全局证据支持整体 Fake，局部编辑测量不会改变整体结论，且无进一步测量的必要性。 无需进一步测量：因为整体 Fake 的判定已足够明确，且局部编辑的测量不会提供额外的、能改变整体结论的信息。
- `genimage__SD15__836_sdv5_00039__q95` finish#2 (turn 6, g=Measured, l=Measured, measured={'global': ['probe'], 'local': ['trufor', 'pim']}): 已覆盖问题：整图真伪（由 probe 测量，高分支持整体 Fake）；局部编辑（由 trufor 和 pim 测量，c1 候选区域高响应但无具体结构解释，pim 无同区支持，局部状态为 Uncertain）。 未解决疑问：局部编辑的判断仍存疑，因为 TruFor 的 c1 候选区域高响应但无具体结构解释，且 PIM 无同区支持。 未调用工具：无，所有可用局部工具均已调用。 无需进一步测量：因为 PROBE 已支持整体 Fake，且局部编辑的测量未提供足够证据支持局部 Tampered，因此局部状态为 Uncertain，无需进一步测量。
- `eb_gen_110_gecko__edited` finish#1 (turn 2, g=Measured, l=Unmeasured, measured={'global': ['probe'], 'local': []}): 已覆盖问题：整图真伪（通过 PROBE 测量，分数 0.6929，落在 [0.6, 0.8) 区间，增强 AI 生成嫌疑，但未达到足够强以支持整体 Fake）。 未覆盖问题：局部编辑（未调用任何局部工具，无法判断是否存在局部内容添加、删除或替换）。 未调用工具：trufor 和 pim。选择不调用它们的原因：PROBE 的中高分数未达到足够强以支持整体 Fake，且局部工具未测量，无法提供补充证据。继续调用局部工具不会实质性改变当前判断，因为 PROBE 的中高分数未达到足够强以支持整体 Fake，且局部工具未测量，无法提供补充证据。 无需进一步测量的原因：当前图像视觉自然，无明显局部编辑痕迹，但无证据支持“未被编辑”。PROBE 的中高分数已表明图像存在 AI 生成嫌疑，但未达到足够强以支持整体 Fake，因此整体真伪仍存疑。局部编辑未测量，无法判断。继续调用局部工具不会实质性改变当前判断。
- `eb_gen_110_gecko__edited` finish#2 (turn 6, g=Measured, l=Measured, measured={'global': ['probe'], 'local': ['trufor', 'pim']}): 已覆盖问题：整图真伪（通过 PROBE 测量，分数 0.6929，落在 [0.6,0.8) 区间，增强 AI 生成嫌疑，但未达足够强支持整体 Fake）；局部编辑（通过 TruFor 和 PIM 测量，但证据不足，无法确认是否存在局部内容添加、删除或替换）。 未覆盖问题：无。 未调用工具：无。 无需进一步测量的原因：当前图像视觉自然，无明显局部编辑痕迹，但无证据支持“未被编辑”。PROBE 的中高分数已表明图像存在 AI 生成嫌疑，但未达足够强以支持整体 Fake，因此整体真伪仍存疑。局部编辑已通过 TruFor 和 PIM 测量，但证据不足，无法确认是否存在局部内容添加、删除或替换。继续调用局部工具不会实质性改变当前判断，因为 PROBE 的中高分数未达足够强以支持整体 Fake，且局部工具已测量，无法提供补充证据。
- `genimage__Midjourney__303_midjourney_198__q95` finish#1 (turn 2, g=Measured, l=Unmeasured, measured={'global': ['probe'], 'local': []}): 已覆盖问题：整图真伪（由 probe 测量，高分支持 Fake）。 未解决疑问：局部编辑状态（未测量，无证据支持或排除）。 未调用工具：trufor, pim —— 因局部编辑问题未被测量，且 PROBE 已提供足够强的全局证据支持整体 Fake，继续调用局部工具无实质意义，无法改变整体结论。 无需进一步测量：因 PROBE 已提供足够强的全局证据支持整体 Fake，且局部编辑问题未被测量，继续测量无实质意义。
- `genimage__Midjourney__303_midjourney_198__q95` finish#2 (turn 6, g=Measured, l=Measured, measured={'global': ['probe'], 'local': ['trufor', 'pim']}): 已覆盖问题：整图真伪（由 probe 测量，高分支持 Fake）；局部编辑状态（由 trufor 和 pim 测量，证据不足，无法支持局部 Tampered）。 未解决疑问：局部编辑状态为 Uncertain，因 TruFor 和 PIM 候选均未达到强候选标准，且无具体同区反证。 未调用工具：无。 无需进一步测量：因 PROBE 已提供足够强的全局证据支持整体 Fake，且局部编辑问题已通过 TruFor 和 PIM 测量，但证据不足，无法支持局部 Tampered，因此调查可结束。
- `autosplice__51724__edited` finish#1 (turn 2, g=Measured, l=Unmeasured, measured={'global': ['probe'], 'local': []}): 调查覆盖：整体真伪（由 PROBE 测量，支持 Fake）；局部编辑（未测量，无证据支持或排除）。未调用工具：trufor 和 pim，因其测量结果不影响整体真伪判断，且 PROBE 已提供足够支持整体 Fake 的证据，无需进一步测量。无进一步测量必要，因为整体 Fake 已由 PROBE 高分段支持，局部编辑未测量不影响整体结论。
- `autosplice__51724__edited` finish#2 (turn 6, g=Measured, l=Measured, measured={'global': ['probe'], 'local': ['trufor', 'pim']}): 调查覆盖：整体真伪（由 PROBE 测量，支持 Fake）；局部编辑（由 TruFor 和 PIM 测量，但响应未达到强档，无具体结构能解释高响应区域，因此仍为 Uncertain）。未调用工具：无，所有可用局部工具均已调用。无进一步测量必要，因为 TruFor 和 PIM 的测量结果均未达到强档，且无具体结构能解释其高响应区域，因此局部编辑状态仍为 Uncertain。

## 4. 运行成本与稳定性对照

| 指标 | A | B |
|---|---:|---:|
| 专家实际调用总数 / 均值 | 35 / 2.188 | 45 / 2.812 |
| 模型轮次总数 / 均值 | 80 / 5 | 118 / 7.375 |
| 格式重试总数 | 4 | 6 |
| 截断调用总数 | 4 | 4 |
| 协议违规总数 | 0 | 0 |
| 输入 token 总数 / 均值 | 1380428 / 86276.8 | 2472188 / 154512 |
| 输出 token 总数 / 均值 | 38582 / 2411.4 | 60820 / 3801.2 |
| 调查耗时均值 s | 123.058 | 221.91 |
| 独立 synthesis 耗时均值 s | 10.2383 | 12.2863 |
| 端到端耗时均值 s | 133.362 | 234.304 |
| 端到端耗时 P95 s | 225.453 | 396.17 |
| 端到端耗时合计 s | 2133.8 | 3748.87 |
| 峰值显存 max GB | 29.72 | 29.95 |

- A 轮次/调用分布：expert {2: 11, 1: 1, 3: 4}，model_turns {5: 10, 2: 1, 4: 2, 7: 2, 6: 1}
- B 轮次/调用分布：expert {3: 14, 2: 1, 1: 1}，model_turns {8: 5, 7: 6, 3: 1, 9: 3, 6: 1}
- B 阶段模型轮次总计：{'investigation': 74, 'verdict': 44, 'review': 27, 'review_verdict': 14, 'review_investigation': 13, 'formal_verdict_context': 30, 'forced_conclusion': 0}
- B 阶段模型 token 分解：`{"investigation:investigation": {"calls": 64, "input_tokens": 1161269, "generated_tokens": 31650, "retries": 3, "truncated": 3}, "verdict:formal_verdict": {"calls": 30, "input_tokens": 637435, "generated_tokens": 15478, "retries": 0, "truncated": 0}, "investigation:review_investigation": {"calls": 15, "input_tokens": 200393, "generated_tokens": 3085, "retries": 2, "truncated": 0}, "verdict:review_verdict": {"calls": 15, "input_tokens": 473091, "generated_tokens": 10607, "retries": 1, "truncated": 1}}`
- B 阶段 token/调用说明：按 controller turn_records 将 model_call 分入 phase:context；`forced_conclusion` 为强制结案轮，`review_*` 为复核反馈轮。

## 5. 16 张逐图对照表

A：§14.141 Base；B：§14.146 分离。状态记法 `g=...(...)`为首次正式裁决前 global_investigation 状态（已测工具），`l=...(...)` 为 local。

| # | 样本（真值/局部） | A：首调→后续顺序；首裁状态；LAST CHECK；终裁 | B：首调→顺序；finish/首正式裁状态；LAST CHECK/返回；终裁 |
|---:|---|---|---|
| 1 | `mnw__Real__DIV2K_valid_HR__0858__q95` (Real/Not tampered) | `probe`→probe→trufor；g=Measured(probe); l=Unmeasured(none)；LC checks=3 ['closing_gap', 'coverage_review', 'candidate_exclusion'], post-LC retest=1；终裁 Real/Not tampered；calls=2, turns=5 | `probe`→probe→trufor→pim；finishes=[turn2:Measured/Unmeasured; turn6:Measured/Measured]，首正式裁 g=Measured(probe); l=Unmeasured(none) (turn 3)；returns=1, rewrite_only=1, LC checks=2 ['coverage_review', 'candidate_exclusion'], post-LC retest=2, pure rewrite=1；终裁 Real/Not tampered；calls=3, turns=8 |
| 2 | `autosplice__51724__authentic` (Real/Not tampered) | `trufor`→trufor→pim；g=Unmeasured(none); l=Measured(trufor)；LC checks=1 ['closing_gap'], post-LC retest=1；终裁 Uncertain/Uncertain；calls=2, turns=5 | `trufor`→trufor→pim；finishes=[turn2:Unmeasured/Measured; turn5:Unmeasured/Measured]，首正式裁 g=Unmeasured(none); l=Measured(trufor) (turn 3)；returns=1, rewrite_only=1, LC checks=2 ['local_closing', 'local_closing'], post-LC retest=1, pure rewrite=1；终裁 Fake/Tampered；calls=2, turns=7 |
| 3 | `columbia__canonxt_kodakdcs330_sub_19__edited` (Fake/Tampered) | `trufor`→trufor；g=Unmeasured(none); l=Measured(trufor)；LC checks=0 [], post-LC retest=0；终裁 Fake/Tampered；calls=1, turns=2 | `trufor`→trufor；finishes=[turn2:Unmeasured/Measured]，首正式裁 g=Unmeasured(none); l=Measured(trufor) (turn 3)；returns=0, rewrite_only=0, LC checks=0 [], post-LC retest=0, pure rewrite=0；终裁 Fake/Tampered；calls=1, turns=3 |
| 4 | `autosplice__44747__edited` (Fake/Tampered) | `probe`→probe→trufor；g=Measured(probe); l=Unmeasured(none)；LC checks=2 ['closing_consistency', 'coverage_review'], post-LC retest=1；终裁 Fake/Tampered；calls=2, turns=4 | `probe`→probe→trufor→pim；finishes=[turn2:Measured/Unmeasured; turn6:Measured/Measured]，首正式裁 g=Measured(probe); l=Unmeasured(none) (turn 3)；returns=1, rewrite_only=0, LC checks=1 ['coverage_review'], post-LC retest=2, pure rewrite=0；终裁 Fake/Tampered；calls=3, turns=7 |
| 5 | `autosplice__67476__edited` (Fake/Tampered) | `probe`→probe→trufor；g=Measured(probe); l=Unmeasured(none)；LC checks=3 ['closing_consistency', 'coverage_review', 'local_closing'], post-LC retest=1；终裁 Fake/Tampered；calls=2, turns=5 | `probe`→probe→trufor→pim；finishes=[turn2:Measured/Unmeasured; turn6:Measured/Measured]，首正式裁 g=Measured(probe); l=Unmeasured(none) (turn 3)；returns=1, rewrite_only=1, LC checks=3 ['coverage_review', 'local_closing', 'coverage_review'], post-LC retest=2, pure rewrite=1；终裁 Fake/Tampered；calls=3, turns=8 |
| 6 | `autosplice__55762__edited` (Fake/Tampered) | `probe`→probe→trufor；g=Measured(probe); l=Unmeasured(none)；LC checks=1 ['coverage_review'], post-LC retest=1；终裁 Fake/Not tampered；calls=2, turns=5 | `probe`→probe→trufor→pim；finishes=[turn2:Measured/Unmeasured; turn6:Measured/Measured]，首正式裁 g=Measured(probe); l=Unmeasured(none) (turn 3)；returns=1, rewrite_only=1, LC checks=2 ['coverage_review', 'candidate_exclusion'], post-LC retest=2, pure rewrite=1；终裁 Fake/Not tampered；calls=3, turns=8 |
| 7 | `eb_gen_024_cat__original` (Fake/Not tampered) | `probe`→probe→trufor；g=Measured(probe); l=Unmeasured(none)；LC checks=2 ['coverage_review', 'local_closing'], post-LC retest=1；终裁 Fake/Uncertain；calls=2, turns=5 | `probe`→probe→trufor→pim；finishes=[turn2:Measured/Unmeasured; turn6:Measured/Measured]，首正式裁 g=Measured(probe); l=Unmeasured(none) (turn 3)；returns=1, rewrite_only=2, LC checks=3 ['coverage_review', 'candidate_exclusion', 'candidate_exclusion'], post-LC retest=2, pure rewrite=2；终裁 Fake/Not tampered；calls=3, turns=9 |
| 8 | `eb_gen_024_cat__edited` (Fake/Tampered) | `probe`→probe→trufor；g=Measured(probe); l=Unmeasured(none)；LC checks=3 ['closing_consistency', 'coverage_review', 'local_closing'], post-LC retest=1；终裁 Fake/Tampered；calls=2, turns=5 | `probe`→probe→trufor→pim；finishes=[turn2:Measured/Unmeasured; turn6:Measured/Measured]，首正式裁 g=Measured(probe); l=Unmeasured(none) (turn 3)；returns=1, rewrite_only=1, LC checks=2 ['coverage_review', 'local_closing'], post-LC retest=2, pure rewrite=1；终裁 Fake/Uncertain；calls=3, turns=8 |
| 9 | `eb_gen_026_bird__original` (Fake/Not tampered) | `probe`→probe→trufor→pim；g=Measured(probe); l=Unmeasured(none)；LC checks=4 ['coverage_review', 'local_closing', 'candidate_exclusion', 'local_closing'], post-LC retest=2；终裁 Fake/Not tampered；calls=3, turns=7 | `probe`→probe→trufor→pim；finishes=[turn2:Measured/Unmeasured; turn6:Measured/Measured]，首正式裁 g=Measured(probe); l=Unmeasured(none) (turn 3)；returns=1, rewrite_only=1, LC checks=2 ['coverage_review', 'candidate_exclusion'], post-LC retest=2, pure rewrite=1；终裁 Fake/Not tampered；calls=3, turns=8 |
| 10 | `eb_gen_026_bird__edited` (Fake/Tampered) | `probe`→probe→trufor→pim；g=Measured(probe); l=Unmeasured(none)；LC checks=2 ['coverage_review', 'closing_consistency'], post-LC retest=2；终裁 Fake/Uncertain；calls=3, turns=6 | `probe`→probe→trufor→pim；finishes=[turn2:Measured/Unmeasured; turn6:Measured/Measured]，首正式裁 g=Measured(probe); l=Unmeasured(none) (turn 3)；returns=1, rewrite_only=2, LC checks=3 ['coverage_review', 'candidate_exclusion', 'local_closing'], post-LC retest=2, pure rewrite=2；终裁 Fake/Tampered；calls=3, turns=9 |
| 11 | `mnw__Real__DIV2K_valid_HR__0824__q95` (Real/Not tampered) | `probe`→probe→trufor；g=Measured(probe); l=Unmeasured(none)；LC checks=2 ['coverage_review', 'candidate_exclusion'], post-LC retest=1；终裁 Real/Not tampered；calls=2, turns=5 | `probe`→probe→trufor→pim；finishes=[turn4:Measured/Measured]，首正式裁 g=Measured(probe); l=Measured(trufor+pim) (turn 5)；returns=0, rewrite_only=1, LC checks=2 ['local_closing', 'coverage_review'], post-LC retest=0, pure rewrite=1；终裁 Fake/Tampered；calls=3, turns=6 |
| 12 | `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` (Real/Not tampered) | `probe`→probe→trufor→pim；g=Measured(probe); l=Unmeasured(none)；LC checks=5 ['closing_gap', 'coverage_review', 'local_closing', 'closing_gap', 'local_closing'], post-LC retest=2；终裁 Uncertain/Uncertain；calls=3, turns=7 | `probe`→probe→trufor→pim；finishes=[turn4:Measured/Measured]，首正式裁 g=Measured(probe); l=Measured(trufor+pim) (turn 5)；returns=0, rewrite_only=2, LC checks=3 ['local_closing', 'coverage_review', 'candidate_exclusion'], post-LC retest=0, pure rewrite=2；终裁 Real/Not tampered；calls=3, turns=7 |
| 13 | `genimage__SD15__836_sdv5_00039__q95` (Fake/Not tampered) | `probe`→probe→trufor→pim；g=Measured(probe); l=Unmeasured(none)；LC checks=2 ['closing_consistency', 'coverage_review'], post-LC retest=1；终裁 Fake/Tampered；calls=3, turns=5 | `probe`→probe→trufor→pim；finishes=[turn2:Measured/Unmeasured; turn6:Measured/Measured]，首正式裁 g=Measured(probe); l=Unmeasured(none) (turn 3)；returns=1, rewrite_only=0, LC checks=1 ['coverage_review'], post-LC retest=2, pure rewrite=0；终裁 Fake/Uncertain；calls=3, turns=7 |
| 14 | `eb_gen_110_gecko__edited` (Fake/Tampered) | `probe`→probe→trufor；g=Measured(probe); l=Unmeasured(none)；LC checks=3 ['closing_gap', 'coverage_review', 'candidate_exclusion'], post-LC retest=1；终裁 Fake/Not tampered；calls=2, turns=5 | `probe`→probe→trufor→pim；finishes=[turn2:Measured/Unmeasured; turn6:Measured/Measured]，首正式裁 g=Measured(probe); l=Unmeasured(none) (turn 3)；returns=1, rewrite_only=0, LC checks=2 ['closing_gap', 'coverage_review'], post-LC retest=2, pure rewrite=1；终裁 Uncertain/Uncertain；calls=3, turns=9 |
| 15 | `genimage__Midjourney__303_midjourney_198__q95` (Fake/Not tampered) | `probe`→probe→trufor；g=Measured(probe); l=Unmeasured(none)；LC checks=3 ['closing_consistency', 'coverage_review', 'candidate_exclusion'], post-LC retest=1；终裁 Fake/Not tampered；calls=2, turns=5 | `probe`→probe→trufor→pim；finishes=[turn2:Measured/Unmeasured; turn6:Measured/Measured]，首正式裁 g=Measured(probe); l=Unmeasured(none) (turn 3)；returns=1, rewrite_only=0, LC checks=1 ['coverage_review'], post-LC retest=2, pure rewrite=0；终裁 Fake/Uncertain；calls=3, turns=7 |
| 16 | `autosplice__51724__edited` (Fake/Tampered) | `probe`→probe→trufor；g=Measured(probe); l=Unmeasured(none)；LC checks=1 ['coverage_review'], post-LC retest=1；终裁 Fake/Not tampered；calls=2, turns=4 | `probe`→probe→trufor→pim；finishes=[turn2:Measured/Unmeasured; turn6:Measured/Measured]，首正式裁 g=Measured(probe); l=Unmeasured(none) (turn 3)；returns=1, rewrite_only=0, LC checks=2 ['closing_consistency', 'coverage_review'], post-LC retest=2, pure rewrite=0；终裁 Fake/Uncertain；calls=3, turns=7 |

详细逐图字段（含 IoU、首裁状态、finish 理由、PIM/LAST CHECK 计数）见 `analysis/per_image_16.csv` 与 `analysis/per_image_16.json`。

## 6. 变化与代表性案例

- 判对/判错变化：改善样本 ['eb_gen_024_cat__original', 'eb_gen_026_bird__edited', 'genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95']；退化样本 ['eb_gen_024_cat__edited', 'mnw__Real__DIV2K_valid_HR__0824__q95', 'eb_gen_110_gecko__edited', 'genimage__Midjourney__303_midjourney_198__q95']；标签变化样本 ['autosplice__51724__authentic', 'eb_gen_024_cat__original', 'eb_gen_024_cat__edited', 'eb_gen_026_bird__edited', 'mnw__Real__DIV2K_valid_HR__0824__q95', 'genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95', 'genimage__SD15__836_sdv5_00039__q95', 'eb_gen_110_gecko__edited', 'genimage__Midjourney__303_midjourney_198__q95', 'autosplice__51724__edited']。

### 案例 1：`eb_gen_024_cat__original`（improvement）
- 真值：总体 `Fake`，局部 `Not tampered`
- A：终裁 `Fake/Uncertain`（overall_correct=True, local_correct=False）；顺序 probe→trufor；首裁状态 {'overall': 'Fake', 'local': 'Uncertain', 'global_status': 'Measured', 'local_status': 'Unmeasured', 'global_measured_tools': ['probe'], 'local_measured_tools': []}；LAST CHECK ['coverage_review', 'local_closing']；模型轮次 5
- B：终裁 `Fake/Not tampered`（overall_correct=True, local_correct=True）；顺序 probe→trufor→pim；finish=[{'turn': 2, 'reason': 'The evidence covers the overall truth of the image, which is supported by the probe tool\'s score of 0.7546, which falls in the [0.6, 0.8) raw_band, indicating a "higher" score that strengthens whole-image AI-generation suspicion. The presence of the "Imagen" watermark in the bottom right corner further supports this finding, as it is a known AI image generation model. The cats\' poses and the arrangement of the cupcakes appear staged and idealized, which is common in AI-generated images. The confetti appears uniformly scattered and lacks natural randomness, which could be a sign of AI generation.\n\nThe local manipulation question remains unmeasured. While the probe score supports the overall Fake verdict, it does not address whether the image has been locally edited. The watermark "Imagen" is a clear indicator of AI generation, but it does not necessarily indicate local editing. The cats\' poses and the arrangement of the cupcakes appear staged and idealized, which is common in AI-generated images. The confetti appears uniformly scattered and lacks natural randomness, which could be a sign of AI generation. However, these observations are not sufficient to determine whether the image has been locally edited.\n\nThe remaining tools, trufor and pim, are applicable for measuring local manipulation. However, calling them would not materially change the judgment, as the probe score already supports the overall Fake verdict. The watermark "Imagen" is a clear indicator of AI generation, and the cats\' poses and the arrangement of the cupcakes appear staged and idealized, which is common in AI-generated images. The confetti appears uniformly scattered and lacks natural randomness, which could be a sign of AI generation. These observations are sufficient to support the overall Fake verdict, and calling trufor or pim would not provide additional evidence that would materially change the judgment.\n\nTherefore, I will finish the investigation without calling trufor or pim.', 'global_status': 'Measured', 'local_status': 'Unmeasured', 'evidence_count': 1, 'measured_tools': {'global': ['probe'], 'local': []}, 'had_pending_review': False}, {'turn': 6, 'reason': 'The evidence covers the overall truth of the image, which is supported by the probe tool\'s score of 0.7546, which falls in the [0.6, 0.8) raw_band, indicating a "higher" score that strengthens whole-image AI-generation suspicion. The presence of the "Imagen" watermark in the bottom right corner further supports this finding, as it is a known AI image generation model. The cats\' poses and the arrangement of the cupcakes appear staged and idealized, which is common in AI-generated images. The confetti appears uniformly scattered and lacks natural randomness, which could be a sign of AI generation.\n\nThe local manipulation question has been measured by both trufor and pim. The trufor tool returned a score of 0.3692, which is below its diagnostic threshold, indicating no strong local response. The pim tool returned a high response in the region [946, 872, 983, 990], which overlaps with the trufor candidate region [946, 856, 996, 990]. The trufor response in this region has a high reliability of 0.921513. The original image shows a watermark "Imagen" in the bottom right corner, which is a non-content structure and can explain the high response in this region. Therefore, the high response in this region is not evidence of local manipulation.\n\nThe overall verdict is Fake, supported by the probe tool\'s score. The local manipulation is Not tampered, as the high response in the region [946, 872, 983, 990] is explained by the non-content structure "Imagen" watermark. The remaining tools, pim and trufor, have been called and their measurements have been analyzed. No further measurement is needed.', 'global_status': 'Measured', 'local_status': 'Measured', 'evidence_count': 3, 'measured_tools': {'global': ['probe'], 'local': ['trufor', 'pim']}, 'had_pending_review': False}]；首正式裁状态 {'overall': 'Fake', 'local': 'Uncertain', 'global_status': 'Measured', 'local_status': 'Unmeasured', 'global_measured_tools': ['probe'], 'local_measured_tools': [], 'turn': 3}；计数 {'investigation_stage_autonomous_retests': 0, 'post_last_check_retests': 2, 'last_check_returns_to_investigation': 1, 'last_check_rewrite_only': 2, 'pure_verdict_rewrites': 2, 'formal_verdict_count': 4}；模型轮次 9
- A 原始模型输出（最后两轮）：
  - turn 4 valid=True:
```text
<planning>
Suspected Region: [27, 0, 1000, 1000]（c1候选区域）
Visual Observation: 原图显示四只橘色虎斑猫围绕黑色托盘，托盘上放着多个装饰有红色水果和白色奶油的小蛋糕。地面铺有带粉色圆点的浅色地毯。右下角有“Imagen”水印。猫的毛发、眼睛、爪子和蛋糕的细节清晰，光影自然，整体画面具有高分辨率和柔和的景深效果。
Suspected Anomalies: 无明显可见的压缩块、传感器噪声或图像伪影。右下角“Imagen”水印位置固定，但其样式和位置可能为AI生成图像的常见特征。猫的毛发纹理和蛋糕装饰细节丰富，但需结合工具判断是否为真实拍摄或AI生成。
Tool Target & Hypothesis: c1候选区域（[27, 0, 1000, 1000]）的TruFor响应为0.830（区域响应明显），同区可靠性为0.406（中等）。该区域覆盖全图51.8%，响应明显但可靠性中等。原图中该区域包含猫、蛋糕、地毯和水印，无明显内容编辑痕迹。该响应可能为AI生成图像的全局纹理或背景生成特征，而非局部内容篡改。因此，该候选不支持局部Tampered，但不足以排除局部编辑。由于PROBE已支持整体Fake，局部编辑不影响整体结论，故局部标记为Uncertain。
</planning>
<reasoning>
TruFor返回的c1候选区域（[27, 0, 1000, 1000]）响应为0.830（区域响应明显），同区可靠性为0.406（中等）。该区域覆盖全图51.8%，响应明显但可靠性中等。原图中该区域包含猫、蛋糕、地毯和水印，无明显内容编辑痕迹。该响应可能为AI生成图像的全局纹理或背景生成特征，而非局部内容篡改。因此，该候选不支持局部Tampered，但不足以排除局部编辑。由于PROBE已支持整体Fake，局部编辑不影响整体结论，故局部标记为Uncertain。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-1e699b5a1b", "E-a93c612664"], "report": "图像整体AI生成嫌疑高（PROBE分数0.7546），支持整体Fake；局部编辑未测量，故标记为Uncertain。"}
</verdict>
```
  - turn 5 valid=True:
```text
<reasoning>
TruFor（E-a93c612664）已测量，返回主要候选c1（[27, 0, 1000, 1000]），响应0.830（区域响应明显），同区可靠性0.406（中等）。该区域覆盖全图51.8%，响应明显但可靠性中等。原图中该区域包含猫、蛋糕、地毯和水印，无明显内容编辑痕迹。该响应可能为AI生成图像的全局纹理或背景生成特征，而非局部内容篡改。因此，该候选不支持局部Tampered，但不足以排除局部编辑。由于PROBE已支持整体Fake，局部编辑不影响整体结论，故局部标记为Uncertain。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-1e699b5a1b", "E-a93c612664"], "report": "图像整体AI生成嫌疑高（PROBE分数0.7546），支持整体Fake；局部工具TruFor（E-a93c612664）已测量，但其候选c1（[27, 0, 1000, 1000]）响应明显但可靠性中等，原图无内容编辑痕迹，故局部标记为Uncertain。"}
</verdict>
```
- B 原始模型输出（按模型轮次）：
  - turn 1 mode=investigation valid=True:
```text
<planning>
Suspected Region: none
Visual Observation: The image shows four orange tabby cats gathered around a black tray of small white cupcakes topped with red and green decorations. The cats appear to be sniffing or licking the cupcakes. The floor is light gray with scattered pink heart-shaped confetti. In the bottom right corner, there is a watermark that reads "Imagen". The lighting is even and appears to be indoor ambient light. The image has a high level of detail, with clear fur texture on the cats and crisp edges on the cupcakes and confetti.
Suspected Anomalies: The watermark "Imagen" in the bottom right corner is a clear indicator of AI generation, as it is a known AI image generation model. The cats' poses and the arrangement of the cupcakes appear somewhat staged and idealized, which is common in AI-generated images. The confetti appears uniformly scattered and lacks natural randomness, which could be a sign of AI generation.
Tool Target & Hypothesis: <call_probe></call_probe> — To determine if the image is AI-generated or real. Given the presence of the "Imagen" watermark, which is associated with AI image generation, I expect the probe tool to return a high score indicating AI generation. This will help establish the overall truth of the image.
</planning>
<call_probe></call_probe>
```
  - turn 2 mode=investigation valid=True:
```text
<reasoning>
The probe tool returned a score of 0.7546, which falls in the [0.6, 0.8) raw_band, indicating a "higher" score that strengthens whole-image AI-generation suspicion. This score is above the 0.5 threshold and supports the overall verdict of Fake. The presence of the "Imagen" watermark in the bottom right corner further supports this finding, as it is a known AI image generation model. The cats' poses and the arrangement of the cupcakes appear staged and idealized, which is common in AI-generated images. The confetti appears uniformly scattered and lacks natural randomness, which could be a sign of AI generation.

The local manipulation question remains unmeasured. While the probe score supports the overall Fake verdict, it does not address whether the image has been locally edited. The watermark "Imagen" is a clear indicator of AI generation, but it does not necessarily indicate local editing. The cats' poses and the arrangement of the cupcakes appear staged and idealized, which is common in AI-generated images. The confetti appears uniformly scattered and lacks natural randomness, which could be a sign of AI generation. However, these observations are not sufficient to determine whether the image has been locally edited.

The remaining tools, trufor and pim, are applicable for measuring local manipulation. However, calling them would not materially change the judgment, as the probe score already supports the overall Fake verdict. The watermark "Imagen" is a clear indicator of AI generation, and the cats' poses and the arrangement of the cupcakes appear staged and idealized, which is common in AI-generated images. The confetti appears uniformly scattered and lacks natural randomness, which could be a sign of AI generation. These observations are sufficient to support the overall Fake verdict, and calling trufor or pim would not provide additional evidence that would materially change the judgment.

Therefore, I will finish the investigation without calling trufor or pim.
</reasoning>
<finish_investigation>
The evidence covers the overall truth of the image, which is supported by the probe tool's score of 0.7546, which falls in the [0.6, 0.8) raw_band, indicating a "higher" score that strengthens whole-image AI-generation suspicion. The presence of the "Imagen" watermark in the bottom right corner further supports this finding, as it is a known AI image generation model. The cats' poses and the arrangement of the cupcakes appear staged and idealiz
```
  - turn 3 mode=final valid=True:
```text
<reasoning>
The probe tool returned a score of 0.7546, which falls in the [0.6, 0.8) raw_band, indicating a "higher" score that strengthens whole-image AI-generation suspicion. This score is above the 0.5 threshold and supports the overall verdict of Fake. The presence of the "Imagen" watermark in the bottom right corner further supports this finding, as it is a known AI image generation model. The cats' poses and the arrangement of the cupcakes appear staged and idealized, which is common in AI-generated images. The confetti appears uniformly scattered and lacks natural randomness, which could be a sign of AI generation.

The local manipulation question remains unmeasured. While the probe score supports the overall Fake verdict, it does not address whether the image has been locally edited. The watermark "Imagen" is a clear indicator of AI generation, but it does not necessarily indicate local editing. The cats' poses and the arrangement of the cupcakes appear staged and idealized, which is common in AI-generated images. The confetti appears uniformly scattered and lacks natural randomness, which could be a sign of AI generation. However, these observations are not sufficient to determine whether the image has been locally edited.

The remaining tools, trufor and pim, are applicable for measuring local manipulation. However, calling them would not materially change the judgment, as the probe score already supports the overall Fake verdict. The watermark "Imagen" is a clear indicator of AI generation, and the cats' poses and the arrangement of the cupcakes appear staged and idealized, which is common in AI-generated images. The confetti appears uniformly scattered and lacks natural randomness, which could be a sign of AI generation. These observations are sufficient to support the overall Fake verdict, and calling trufor or pim would not provide additional evidence that would materially change the judgment.

Therefore, I will finish the investigation without calling trufor or pim.
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "图像整体为AI生成，证据为probe工具返回的0.7546高分（[0.6,0.8)档），支持整体Fake。局部编辑未测量，但图像中存在'Imagen'水印，表明为AI生成，但无法确认是否经过局部编辑。"}
</verdict>
```
  - turn 4 mode=investigation valid=True:
```text
<planning>
Suspected Region: none
Visual Observation: The image shows four orange tabby cats gathered around a black tray of small white cupcakes topped with red and green decorations. The cats appear to be sniffing or licking the cupcakes. The floor is light gray with scattered pink heart-shaped confetti. In the bottom right corner, there is a watermark that reads "Imagen". The lighting is even and appears to be indoor ambient light. The image has a high level of detail, with clear fur texture on the cats and crisp edges on the cupcakes and confetti.
Suspected Anomalies: The watermark "Imagen" in the bottom right corner is a clear indicator of AI generation, as it is a known AI image generation model. The cats' poses and the arrangement of the cupcakes appear somewhat staged and idealized, which is common in AI-generated images. The confetti appears uniformly scattered and lacks natural randomness, which could be a sign of AI generation.
Tool Target & Hypothesis: <call_trufor></call_trufor> — To determine if there is any local manipulation in the image. Given the presence of the "Imagen" watermark, which is associated with AI image generation, I expect the trufor tool to return a high score indicating local manipulation. This will help establish the local truth of the image.
</planning>
<call_trufor></call_trufor>
```
  - turn 5 mode=investigation valid=True:
```text
<planning>
Suspected Region: none
Visual Observation: The image shows four orange tabby cats gathered around a black tray of small white cupcakes topped with red and green decorations. The cats appear to be sniffing or licking the cupcakes. The floor is light gray with scattered pink heart-shaped confetti. In the bottom right corner, there is a watermark that reads "Imagen". The lighting is even and appears to be indoor ambient light. The image has a high level of detail, with clear fur texture on the cats and crisp edges on the cupcakes and confetti.
Suspected Anomalies: The watermark "Imagen" in the bottom right corner is a clear indicator of AI generation, as it is a known AI image generation model. The cats' poses and the arrangement of the cupcakes appear somewhat staged and idealized, which is common in AI-generated images. The confetti appears uniformly scattered and lacks natural randomness, which could be a sign of AI generation.
Tool Target & Hypothesis: <call_pim></call_pim> — To determine if there is any local manipulation in the image. Given the presence of the "Imagen" watermark, which is associated with AI image generation, I expect the pim tool to return a high score indicating local manipulation. This will help establish the local truth of the image.
</planning>
<call_pim></call_pim>
```
  - turn 6 mode=investigation valid=False:
```text
<reasoning>
The probe tool returned a score of 0.7546, which falls in the [0.6, 0.8) raw_band, indicating a "higher" score that strengthens whole-image AI-generation suspicion. This score is above the 0.5 threshold and supports the overall verdict of Fake. The presence of the "Imagen" watermark in the bottom right corner further supports this finding, as it is a known AI image generation model. The cats' poses and the arrangement of the cupcakes appear staged and idealized, which is common in AI-generated images. The confetti appears uniformly scattered and lacks natural randomness, which could be a sign of AI generation.

The local manipulation question has been measured by both trufor and pim. The trufor tool returned a score of 0.3692, which is below its diagnostic threshold of 0.5, indicating no strong local manipulation. However, the trufor tool also returned a candidate region c2 with a mean response of 0.761987 and high reliability of 0.921513. The pim tool returned a candidate region c2 with a mean response of 0.686902, which is not strong enough to support local Tampered. The two tools' responses overlap in the region [947, 872, 983, 990], which is a small area in the bottom right corner of the image. The original image shows a watermark "Imagen" in the bottom right corner, which is a non-content structure and can explain the high response in that region. Therefore, the high response in the region [947, 872, 983, 990] is not evidence of local manipulation.

The local manipulation question has been measured by both trufor and pim. The trufor tool returned a score of 0.3692, which is below its diagnostic threshold of 0.5, indicating no strong local manipulation. However, the trufor tool also returned a candidate region c2 with a mean response of 0.761987 and high reliability of 0.921513. The pim tool returned a candidate region c2 with a mean response of 0.686902, which is not strong enough to support local Tampered. The two tools' responses overlap in the region [947, 872, 983, 990], which is a small area in the bottom right corner of the image. The original image shows a watermark "Imagen" in the bottom right corner, which is a non-content structure and can explain the high response in that region. Therefore, the high response in the region [947, 872, 983, 990] is not evidence of local manipulation.

The local manipulation question has been measured by both trufor and pim. The trufor tool returned a score of 0.3692, which is below its diagnostic t
```
  - turn 7 mode=final valid=True:
```text
<reasoning>
The probe tool returned a score of 0.7546, which falls in the [0.6, 0.8) raw_band, indicating a "higher" score that strengthens whole-image AI-generation suspicion. This score is above the 0.5 threshold and supports the overall verdict of Fake. The presence of the "Imagen" watermark in the bottom right corner further supports this finding, as it is a known AI image generation model. The cats' poses and the arrangement of the cupcakes appear staged and idealized, which is common in AI-generated images. The confetti appears uniformly scattered and lacks natural randomness, which could be a sign of AI generation.

The local manipulation question has been measured by both trufor and pim. The trufor tool returned a score of 0.3692, which is below its diagnostic threshold, indicating no strong local response. The pim tool returned a high response in the region [946, 872, 983, 990], which overlaps with the trufor candidate region [946, 856, 996, 990]. The trufor response in this region has a high reliability of 0.921513. The original image shows a watermark "Imagen" in the bottom right corner, which is a non-content structure and can explain the high response in this region. Therefore, the high response in this region is not evidence of local manipulation.

The overall verdict is Fake, supported by the probe tool's score. The local manipulation is Not tampered, as the high response in the region [946, 872, 983, 990] is explained by the non-content structure "Imagen" watermark. The remaining tools, pim and trufor, have been called and their measurements have been analyzed. No further measurement is needed.
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "图像整体为AI生成，证据为probe工具返回的0.7546高分（[0.6,0.8)档），支持整体Fake。局部未发现编辑，因TruFor和PIM的高响应区域（[946,872,983,990]）可由原图中的'Imagen'水印（非内容结构）解释，故不构成局部编辑。"}
</verdict>
```
  - turn 8 mode=final valid=True:
```text
<reasoning>
The probe tool returned a score of 0.7546, which falls in the [0.6, 0.8) raw_band, indicating a "higher" score that strengthens whole-image AI-generation suspicion. This score is above the 0.5 threshold and supports the overall verdict of Fake. The presence of the "Imagen" watermark in the bottom right corner further supports this finding, as it is a known AI image generation model. The cats' poses and the arrangement of the cupcakes appear staged and idealized, which is common in AI-generated images. The confetti appears uniformly scattered and lacks natural randomness, which could be a sign of AI generation.

The local manipulation question has been measured by both trufor and pim. The trufor tool returned a score of 0.3692, which is below its diagnostic threshold, indicating no strong local response. The pim tool returned a high response in the region [946, 872, 983, 990], which overlaps with the trufor candidate region [946, 856, 996, 990]. The trufor response in this region has a high reliability of 0.921513. The original image shows a watermark "Imagen" in the bottom right corner, which is a non-content structure and can explain the high response in this region. Therefore, the high response in this region is not evidence of local manipulation.

The overall verdict is Fake, supported by the probe tool's score. The local manipulation is Not tampered, as the high response in the region [946, 872, 983, 990] is explained by the non-content structure "Imagen" watermark. The remaining tools, pim and trufor, have been called and their measurements have been analyzed. No further measurement is needed.

Regarding the candidate c1 (bbox [27, 0, 1000, 1000], source trufor, reliability 0.406118), the high response in this region is not evidence of local manipulation. The original image shows a watermark "Imagen" in the bottom right corner, which is a non-content structure and can explain the high response in this region. Therefore, the high response in this region is not evidence of local manipulation.
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "图像整体为AI生成，证据为probe工具返回的0.7546高分（[0.6,0.8)档），支持整体Fake。局部未发现编辑，因TruFor和PIM的高响应区域（[946,872,983,990]）可由原图中的'Imagen'水印（非内容结构）解释，故不构成局部编辑。c1候选（[27,0,1000,1000]）的高响应亦可由原图中的'Imagen'水印解释，故不影响局部结论。"}
</verdict>
```
  - turn 9 mode=final valid=True:
```text
<reasoning>
The probe tool returned a score of 0.7546, which falls in the [0.6, 0.8) raw_band, indicating a "higher" score that strengthens whole-image AI-generation suspicion. This score is above the 0.5 threshold and supports the overall verdict of Fake. The presence of the "Imagen" watermark in the bottom right corner further supports this finding, as it is a known AI image generation model. The cats' poses and the arrangement of the cupcakes appear staged and idealized, which is common in AI-generated images. The confetti appears uniformly scattered and lacks natural randomness, which could be a sign of AI generation.

The local manipulation question has been measured by both trufor and pim. The trufor tool returned a score of 0.3692, which is below its diagnostic threshold, indicating no strong local response. The pim tool returned a high response in the region [946, 872, 983, 990], which overlaps with the trufor candidate region [946, 856, 996, 990]. The trufor response in this region has a high reliability of 0.921513. The original image shows a watermark "Imagen" in the bottom right corner, which is a non-content structure and can explain the high response in this region. Therefore, the high response in this region is not evidence of local manipulation.

The overall verdict is Fake, supported by the probe tool's score. The local manipulation is Not tampered, as the high response in the region [946, 872, 983, 990] is explained by the non-content structure "Imagen" watermark. The remaining tools, pim and trufor, have been called and their measurements have been analyzed. No further measurement is needed.

Regarding the candidate c3 (bbox [495, 583, 530, 609], source trufor, reliability 0.648583), the high response in this region is not evidence of local manipulation. The original image shows a watermark "Imagen" in the bottom right corner, which is a non-content structure and can explain the high response in this region. Therefore, the high response in this region is not evidence of local manipulation.
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "图像整体为AI生成，证据为probe工具返回的0.7546高分（[0.6,0.8)档），支持整体Fake。局部未发现编辑，因TruFor和PIM的高响应区域（[946,872,983,990]）可由原图中的'Imagen'水印（非内容结构）解释，故不构成局部编辑。c1候选（[27,0,1000,1000]）和c3候选（[495,583,530,609]）的高响应亦可由原图中的'Imagen'水印解释，故不影响局部结论。"}
</verdict>
```
- B 实际工具证据（摘要）：
  - `E-1e699b5a1b` probe/probe_dino_expert status=measured raw_metric=0.754647 support=AI-generated cands=[]
  - `E-a93c612664` trufor/trufor_expert status=measured raw_metric=0.369151 support=Uncertain cands=[{'candidate_id': 'c1', 'bbox': [27, 0, 1000, 1000], 'sources': ['trufor'], 'mean_response': 0.829808, 'reliability': 0.406118, 'area_fraction': 0.518466, 'strong_candidate': None, 'strength_basis': None}, {'candidate_id': 'c2', 'bbox': [946, 856, 996, 990], 'sources': ['trufor'], 'mean_response': 0.761987, 'reliability': 0.921513, 'area_fraction': 0.004653, 'strong_candidate': None, 'strength_basis': None}]
  - `E-0f7eaa9c60` pim/pim_expert status=measured raw_metric=None support=Uncertain cands=[{'candidate_id': 'c1', 'bbox': [27, 0, 1000, 1000], 'sources': ['trufor'], 'mean_response': 0.829808, 'reliability': 0.406118, 'area_fraction': 0.518466, 'strong_candidate': None, 'strength_basis': None}, {'candidate_id': 'c2', 'bbox': [946, 856, 996, 990], 'sources': ['pim', 'trufor'], 'mean_response': 0.761987, 'reliability': 0.921661, 'area_fraction': 0.004784, 'strong_candidate': None, 'strength_basis': None}]
- B 阶段转换记录：
```json
[
  {
    "seq": 0,
    "kind": "finish_investigation",
    "turn": 2,
    "phase": "verdict",
    "finish_reason": "The evidence covers the overall truth of the image, which is supported by the probe tool's score of 0.7546, which falls in the [0.6, 0.8) raw_band, indicating a \"higher\" score that strengthens whole-image AI-generation suspicion. The presence of the \"Imagen\" watermark in the bottom right corner further supports this finding, as it is a known AI image generation model. The cats' poses and the arrangement of the cupcakes appear staged and idealized, which is common in AI-generated images. The confetti appears uniformly scattered and lacks natural randomness, which could be a sign of AI generation.\n\nThe local manipulation question remains unmeasured. While the probe score supports the overall Fake verdict, it does not address whether the image has been locally edited. The watermark \"Imagen\" is a clear indicator of AI generation, but it does not necessarily indicate local editing. The cats' poses and the arrangement of the cupcakes appear staged and idealized, which is common in AI-generated images. The confetti appears uniformly scattered and lacks natural randomness, which could be a sign of AI generation. However, these observations are not sufficient to determine whether the image has been locally edited.\n\nThe remaining tools, trufor and pim, are applicable for measuring local manipulation. However, calling them would not materially change the judgment, as the probe score already supports the overall Fake verdict. The watermark \"Imagen\" is a clear indicator of AI generation, and the cats' poses and the arrangement of the cupcakes appear staged and idealized, which is common in AI-generated images. The confetti appears uniformly scattered and lacks natural randomness, which could be a sign of AI generation. These observations are sufficient to support the overall Fake verdict, and calling trufor or pim would not provide additional evidence that would materially change the judgment.\n\nTherefore, I will finish the investigation without calling trufor or pim.",
    "phase_before": "investigation",
    "phase_after": "verdict",
    "model_turn": 2
  },
  {
    "seq": 1,
    "kind": "last_check_return_to_investigation",
    "turn": 3,
    "phase": "investigation",
    "reason": "substantive_evidence_review_with_callable_tool",
    "allowed_tools": [
      "trufor",
      "pim"
    ],
    "review_round_id": 0,
    "review_types": [
      "coverage_review"
    ],
    "model_turn": 3
  },
  {
    "seq": 2,
    "kind": "finish_investigation",
    "turn": 6,
    "phase": "verdict",
    "finish_reason": "The evidence covers the overall truth of the image, which is supported by the probe tool's score of 0.7546, which falls in the [0.6, 0.8) raw_band, indicating a \"higher\" score that strengthens whole-image AI-generation suspicion. The presence of the \"Imagen\" watermark in the bottom right corner further supports this finding, as it is a known AI image generation model. The cats' poses and the arrangement of the cupcakes appear staged and idealized, which is common in AI-generated images. The confetti appears uniformly scattered and lacks natural randomness, which could be a sign of AI generation.\n\nThe local manipulation question has been measured by both trufor and pim. The trufor tool returned a score of 0.3692, which is below its diagnostic threshold, indicating no strong local response. The pim tool returned a high response in the region [946, 872, 983, 990], which overlaps with the trufor candidate region [946, 856, 996, 990]. The trufor response in this region has a high reliability of 0.921513. The original image shows a watermark \"Imagen\" in the bottom right corner, which is a non-content structure and can explain the high response in this region. Therefore, the high response in this region is not evidence of local manipulation.\n\nThe overall verdict is Fake, supported by the probe tool's score. The local manipulation is Not tampered, as the high response in the region [946, 872, 983, 990] is explained by the non-content structure \"Imagen\" watermark. The remaining tools, pim and trufor, have been called and their measurements have been analyzed. No further measurement is needed.",
    "phase_before": "investigation",
    "phase_after": "verdict",
    "model_turn": 6
  },
  {
    "seq": 3,
    "kind": "last_check_rewrite_only",
    "turn": 7,
    "phase": "verdict",
    "reason": "no_applicable_callable_tool",
    "review_round_id": 1,
    "review_types": [
      "candidate_exclusion"
    ],
    "model_turn": 7
  },
  {
    "seq": 4,
    "kind": "last_check_rewrite_only",
    "turn": 8,
    "phase": "verdict",
    "reason": "no_applicable_callable_tool",
    "review_round_id": 2,
    "review_types": [
      "candidate_exclusion"
    ],
    "model_turn": 8
  }
]
```
- A 最终报告：工具状态：已测量 probe(E-1e699b5a1b)、trufor(E-a93c612664)；失败 无；未调用 pim。 图像整体AI生成嫌疑高（PROBE分数0.7546），支持整体Fake；局部工具TruFor（E-a93c612664）已测量，但其候选c1（[27, 0, 1000, 1000]）响应明显但可靠性中等，原图无内容编辑痕迹，故局部标记为Uncertain。
- B 最终报告：工具状态：已测量 probe(E-1e699b5a1b)、trufor(E-a93c612664)、pim(E-0f7eaa9c60)；失败 无；未调用 无。 图像整体为AI生成，证据为probe工具返回的0.7546高分（[0.6,0.8)档），支持整体Fake。局部未发现编辑，因TruFor和PIM的高响应区域（[946,872,983,990]）可由原图中的'Imagen'水印（非内容结构）解释，故不构成局部编辑。c1候选（[27,0,1000,1000]）和c3候选（[495,583,530,609]）的高响应亦可由原图中的'Imagen'水印解释，故不影响局部结论。

### 案例 2：`eb_gen_026_bird__edited`（improvement）
- 真值：总体 `Fake`，局部 `Tampered`
- A：终裁 `Fake/Uncertain`（overall_correct=True, local_correct=False）；顺序 probe→trufor→pim；首裁状态 {'overall': 'Fake', 'local': 'Uncertain', 'global_status': 'Measured', 'local_status': 'Unmeasured', 'global_measured_tools': ['probe'], 'local_measured_tools': []}；LAST CHECK ['coverage_review', 'closing_consistency']；模型轮次 6
- B：终裁 `Fake/Tampered`（overall_correct=True, local_correct=True）；顺序 probe→trufor→pim；finish=[{'turn': 2, 'reason': "Covered questions: The overall image origin is supported as Fake by the probe tool's high raw score (0.9841, upper band [0.8,1.0]). The local manipulation question remains unmeasured, but the probe's strong score makes the overall verdict independent of local evidence. Uncertainties: The local manipulation status is unresolved, but the overall verdict is not dependent on it. Unused tools: trufor and pim are not called because their measurements would not materially change the overall verdict, which is already established by the probe. No further measurement is needed because the overall Fake verdict is supported by the probe's high score, and the local question is not material to the overall conclusion.", 'global_status': 'Measured', 'local_status': 'Unmeasured', 'evidence_count': 1, 'measured_tools': {'global': ['probe'], 'local': []}, 'had_pending_review': False}, {'turn': 6, 'reason': 'Covered questions: The overall image origin is supported as Fake by the probe tool\'s high raw score (0.9841, high band [0.8,1.0]). The local manipulation question is resolved: the strong response in the bottom right corner is explained by the visible "Imagen" logo, so local_manipulation=Not tampered. Uncertainties: None. Unused tools: None. No further measurement is needed because the overall Fake verdict is supported by the probe\'s high score, and the local question is resolved by the visible watermark explaining the strong response.', 'global_status': 'Measured', 'local_status': 'Measured', 'evidence_count': 3, 'measured_tools': {'global': ['probe'], 'local': ['trufor', 'pim']}, 'had_pending_review': False}]；首正式裁状态 {'overall': 'Fake', 'local': 'Uncertain', 'global_status': 'Measured', 'local_status': 'Unmeasured', 'global_measured_tools': ['probe'], 'local_measured_tools': [], 'turn': 3}；计数 {'investigation_stage_autonomous_retests': 0, 'post_last_check_retests': 2, 'last_check_returns_to_investigation': 1, 'last_check_rewrite_only': 2, 'pure_verdict_rewrites': 2, 'formal_verdict_count': 4}；模型轮次 9
- A 原始模型输出（最后两轮）：
  - turn 5 valid=True:
```text
<planning>
Suspected Region: none
Visual Observation: 图像展示了一只鲜艳的黄色鸟类在珊瑚礁中飞行，背景是蓝色的海水和各种珊瑚。鸟的形态和颜色非常醒目，与周围环境形成强烈对比。图像右下角有“Imagen”水印，表明可能由AI生成。鸟的翅膀和尾羽呈现出不自然的、过于平滑的质感，边缘略显模糊，与真实水下摄影中常见的细节和纹理不完全一致。
Suspected Anomalies: 鸟的形态不符合真实生物特征（鸟类不会在水中飞行），其颜色和纹理过于均匀，缺乏真实水下环境中的自然细节和光影变化。图像右下角的“Imagen”水印是AI生成图像的常见标识。
Tool Target & Hypothesis: <call_pim></call_pim> —— 用于判断图像中是否存在局部编辑。由于 trufor 的响应未达到强候选标准，且原图中无具体结构能解释响应位置和形状，需要进一步调查。pim 可能提供更精确的局部编辑检测，其高响应不等同于高可靠性，但其响应区域可能与 trufor 重叠，因此不能仅凭 pim 的响应判断局部编辑。
</planning>
<call_pim></call_pim>
```
  - turn 6 valid=True:
```text
<reasoning>
PROBE 已测量整图真伪，其原始分数为 0.9841，位于 [0.8,1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其高值在项目验证数据上表现良好（AUROC 0.986），可作为强证据。图像中存在明显 AI 生成特征（如不自然的鸟类形态、水印），与 PROBE 高分一致。

局部编辑问题已由 trufor 和 pim 测量。trufor 返回三个自有候选，其中 c1（bbox [63, 0, 1000, 823]）响应 0.744（区域响应中等），同区可靠性 0.414（中等），覆盖全图 33.5%；c2（bbox [944, 854, 1000, 991]）响应 0.8145（区域响应明显），同区可靠性 0.635（较高）；c3（bbox [97, 312, 183, 394]）响应 0.524（接近候选提取阈值），同区可靠性 0.636（较高）。c1 和 c2 的响应区域与图像中“Imagen”水印和鸟类形态重合，但未达到强候选标准（TruFor 强候选需响应≥0.75 且可靠性≥0.60）。c2 的响应区域虽高，但其位置（右下角）与“Imagen”水印位置高度重合，且水印本身是 AI 生成图像的常见标识，可解释为非内容编辑。c1 的响应区域覆盖全图，但其响应中等，可靠性中等，且原图中无具体结构能解释其位置和形状，因此不能排除局部编辑。c3 的响应区域较小，且其响应接近候选提取阈值，可靠性较高，但其位置与原图内容无明显关联，不能作为强证据。

pim 返回主要候选 c2（bbox [946, 856, 992, 991]），响应 0.806（区域响应明显），与 trufor 的 c2 响应区域高度重叠（mask IoU 0.826），且 trufor 的 c2 响应区域与“Imagen”水印位置高度重合。pim 的响应区域虽高，但其位置与“Imagen”水印位置高度重合，且水印本身是 AI 生成图像的常见标识，可解释为非内容编辑。因此，pim 的响应区域不能作为局部编辑的证据。

综上，局部编辑的判断仍为 Uncertain，因为 trufor 和 pim 的响应未达到强候选标准，且原图中无具体结构能解释响应位置和形状。PROBE 的高分已足够支持整体 Fake，但局部编辑的判断仍需进一步调查。

因此，本会话可直接结案，无需再调用其他工具。PROBE 的高分已足够支持整体 Fake，局部编辑的判断仍需进一步调查，但 trufor 和 pim 的响应未达到强候选标准，且原图中无具体结构能解释响应位置和形状，因此局部编辑的判断仍为 Uncertain。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-3a5673b636", "E-faf20b8e0c", "E-917cc47296"], "report": "图像整体为AI生成，PROBE高分支持Fake；局部编辑未达到强候选标准，且原图中无具体结构能解释响应位置和形状，因此局部编辑判断为Uncertain。"}
</verdict>
```
- B 原始模型输出（按模型轮次）：
  - turn 1 mode=investigation valid=True:
```text
<planning>
Suspected Region: none
Visual Observation: The image depicts a bright yellow bird-like creature with feathered wings and tail, seemingly flying underwater amidst coral reefs. The background shows typical underwater scenery with blue water, coral formations, and some small fish. The bird's form is highly stylized and unrealistic for an actual underwater creature. There is a faint watermark "Adobe Stock" visible across the bird's body and a "Imagen" logo in the bottom right corner.
Suspected Anomalies: The central subject is biologically implausible (a bird flying underwater), the lighting and texture on the bird appear overly smooth and synthetic, and the watermark/logo suggest AI generation or stock image origin.
Tool Target & Hypothesis: <call_probe></call_probe> — to assess the overall AI-generation likelihood of the entire image, as the subject is clearly anomalous and the watermark suggests synthetic origin.
</planning>
<call_probe></call_probe>
```
  - turn 2 mode=investigation valid=True:
```text
<reasoning>
The probe tool returned a high raw score of 0.9841, falling in the "high" band [0.8, 1.0], which strongly supports the overall Fake verdict. This is consistent with the visual anomalies: the biologically implausible bird underwater, the synthetic texture, and the visible "Adobe Stock" and "Imagen" watermarks. The probe score is not a calibrated probability and does not localize, but its high value in the upper band is sufficient to support the overall Fake conclusion under the project's rules.

No local manipulation tool has been called yet. The visual anomalies (bird, watermarks) suggest potential local editing, but a local tool is required to confirm whether the bird or watermarks were added, replaced, or altered. Since the probe already supports overall Fake, local tampering is not required to establish the overall verdict. However, the local question remains unresolved and could materially affect the final report if the local tool confirms tampering.

The remaining tools (trufor, pim) are applicable for local manipulation. However, calling them is not necessary for the overall verdict, which is already supported by the probe. The local question is still unresolved, but the probe's strong score makes the overall verdict independent of local evidence. The local tools could add detail about the nature of the edit (e.g., whether the bird was added or the watermarks were inserted), but they do not change the overall Fake conclusion. Therefore, no further measurement is needed.

The investigation is sufficient because the overall Fake verdict is supported by the probe's high score, and the local question is not material to the overall conclusion. The local tools (trufor, pim) are not called because their measurements would not materially change the overall verdict, which is already established by the probe. The probe's high score is sufficient to support overall Fake, and the local question is not required to establish the overall verdict.
</reasoning>
<finish_investigation>
Covered questions: The overall image origin is supported as Fake by the probe tool's high raw score (0.9841, upper band [0.8,1.0]). The local manipulation question remains unmeasured, but the probe's strong score makes the overall verdict independent of local evidence. Uncertainties: The local manipulation status is unresolved, but the overall verdict is not dependent on it. Unused tools: trufor and pim are not called because their measurements would not materially change the
```
  - turn 3 mode=final valid=True:
```text
<reasoning>
The probe tool returned a high raw score of 0.9841, falling in the "high" band [0.8, 1.0], which strongly supports the overall Fake verdict. This is consistent with the visual anomalies: the biologically implausible bird underwater, the synthetic texture, and the visible "Adobe Stock" and "Imagen" watermarks. The probe score is not a calibrated probability and does not localize, but its high value in the upper band is sufficient to support the overall Fake conclusion under the project's rules.

No local manipulation tool has been called yet. The visual anomalies (bird, watermarks) suggest potential local editing, but a local tool is required to confirm whether the bird or watermarks were added, replaced, or altered. Since the probe already supports overall Fake, local tampering is not required to establish the overall verdict. However, the local question remains unresolved and could materially affect the final report if the local tool confirms tampering.

The remaining tools (trufor, pim) are applicable for local manipulation. However, calling them is not necessary for the overall verdict, which is already supported by the probe. The local question is still unresolved, but the probe's strong score makes the overall verdict independent of local evidence. The local tools could add detail about the nature of the edit (e.g., whether the bird was added or the watermarks were inserted), but they do not change the overall Fake conclusion. Therefore, no further measurement is needed.

The investigation is sufficient because the overall Fake verdict is supported by the probe's high score, and the local question is not material to the overall conclusion. The local tools (trufor, pim) are not called because their measurements would not materially change the overall verdict, which is already established by the probe. The probe's high score is sufficient to support overall Fake, and the local question is not required to establish the overall verdict. The local tools are not called because their measurements would not materially change the overall verdict, which is already established by the probe.
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "图像整体为AI生成，证据为probe工具高分（0.9841，高分段[0.8,1.0]），支持整体Fake。局部编辑未测量，但整体Fake结论不依赖局部证据。"}
</verdict>
```
  - turn 4 mode=investigation valid=True:
```text
<planning>
Suspected Region: none
Visual Observation: The image depicts a bright yellow bird-like creature with feathered wings and tail, seemingly flying underwater amidst coral reefs. The background shows typical underwater scenery with blue water, coral formations, and some small fish. The bird's form is highly stylized and unrealistic for an actual underwater creature. There is a faint watermark "Adobe Stock" visible across the bird's body and a "Imagen" logo in the bottom right corner.
Suspected Anomalies: The central subject is biologically implausible (a bird flying underwater), the lighting and texture on the bird appear overly smooth and synthetic, and the watermark/logo suggest AI generation or stock image origin.
Tool Target & Hypothesis: <call_trufor></call_trufor> — to assess whether local content was added, deleted, or replaced, as the bird and watermarks are visually anomalous and may be local edits. This is necessary to resolve the local_manipulation=Uncertain status, which is currently unmeasured.
</planning>
<call_trufor></call_trufor>
```
  - turn 5 mode=investigation valid=True:
```text
<planning>
Suspected Region: [63, 0, 1000, 823] (c1 candidate from TruFor)
Visual Observation: The central yellow bird-like creature is highly stylized and biologically implausible for an underwater environment. Its form is smooth and synthetic, with no natural texture or lighting consistent with underwater photography. The "Adobe Stock" watermark is visible across the bird's body, and the "Imagen" logo is in the bottom right.
Suspected Anomalies: The bird is an artificial addition, the watermark is likely inserted, and the overall image appears AI-generated. The TruFor anomaly map shows a strong response (red) over the bird, and the confidence map shows moderate reliability (blue) in the same region.
Tool Target & Hypothesis: <call_pim>[63, 0, 1000, 823] — to check if PIM's anomaly map confirms the TruFor response in the same region. PIM is a map-only tool and can provide additional evidence for local manipulation. The TruFor response is strong (mean 0.744) but reliability is moderate (0.414), so a second expert's map could strengthen the local Tampered conclusion.
</planning>
<call_pim>[63, 0, 1000, 823]</call_pim>
```
  - turn 6 mode=investigation valid=False:
```text
<reasoning>
The probe tool returned a high raw score of 0.9841, falling in the "high" band [0.8, 1.0], which strongly supports the overall Fake verdict. This is consistent with the visual anomalies: the biologically implausible bird underwater, the synthetic texture, and the visible "Adobe Stock" and "Imagen" watermarks. The probe score is not a calibrated probability and does not localize, but its high value in the upper band is sufficient to support the overall Fake conclusion under the project's rules.

The local investigation now has two measured tools: TruFor and PIM. TruFor returned a local manipulation score of 0.3771 (low), but its candidate c2 (bbox [944, 854, 1000, 991]) shows a strong response (mean 0.814541, reliability 0.63522) and is marked as strong_candidate. PIM also returned a strong response (mean 0.806355) in the same region [946, 856, 992, 991], with a high peak response of 0.972549. The two hotspots overlap with an IoU of 0.826, confirming the same-region response. The original image shows a "Imagen" logo in the bottom right corner, which is exactly where the hotspots are located. This is a non-content structure (logo), so the candidate is marked as "可解释" and excluded. The remaining candidate c1 (bbox [63, 0, 1000, 823]) is the bird, which is a content anomaly. The TruFor response for c1 is 0.743842 (medium) with reliability 0.414349 (medium), which is not strong enough to support local Tampered. The PIM response for c1 is 0.023047 (low), which is not strong enough to support local Tampered. The bird is a content anomaly, but the TruFor and PIM responses are not strong enough to support local Tampered. The overall verdict is Fake, and the local manipulation is Uncertain because the evidence is not sufficient to support local Tampered.

The investigation is sufficient because the overall Fake verdict is supported by the probe's high score, and the local question is not material to the overall conclusion. The local tools (trufor, pim) are not called because their measurements would not materially change the overall verdict, which is already established by the probe. The probe's high score is sufficient to support overall Fake, and the local question is not required to establish the overall verdict. The local tools are not called because their measurements would not materially change the overall verdict, which is already established by the probe. The probe's high score is sufficient to support overall Fake, and the local question is not 
```
  - turn 7 mode=final valid=True:
```text
<reasoning>
The probe tool returned a high raw score of 0.9841, falling in the "high" band [0.8, 1.0], which strongly supports the overall Fake verdict. This is consistent with the visual anomalies: the biologically implausible bird underwater, the synthetic texture, and the visible "Adobe Stock" and "Imagen" watermarks. The probe score is not a calibrated probability and does not localize, but its high value in the upper band is sufficient to support the overall Fake conclusion under the project's rules.

The local manipulation question is resolved by the TruFor and PIM evidence. The strong response in the bottom right corner (bbox [944, 854, 1000, 991]) is explained by the visible "Imagen" logo, which is a non-content structure. Therefore, local_manipulation=Not tampered. The overall Fake verdict is supported by the probe's high score, and the local evidence does not contradict it.

The investigation is sufficient because the overall Fake verdict is supported by the probe's high score, and the local question is resolved by the visible watermark explaining the strong response. No further measurement is needed.
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "图像整体为AI生成，证据为probe工具高分（0.9841，高分段[0.8,1.0]），支持整体Fake。局部编辑未发生，因为强响应区域（右下角）由可见水印“Imagen”解释，非内容结构。"}
</verdict>
```
  - turn 8 mode=final valid=True:
```text
<reasoning>
The TruFor candidate c1 (bbox [63, 0, 1000, 823]) shows a strong response (mean 0.744, reliability 0.414) over the central yellow bird-like creature. The PIM tool did not return a high response in this region (mean 0.023, peak 0.588). The original image shows a biologically implausible bird underwater, which is an artificial addition. The "Adobe Stock" watermark is visible across the bird's body, which is a non-content structure. The strong response in c1 is not explained by a visible watermark or other non-content structure. The bird is a content edit, not a watermark. Therefore, the strong response in c1 is evidence of local editing. The local_manipulation should be Tampered, not Not tampered. The overall verdict is Fake, supported by the probe's high score (0.9841, high band). The local evidence supports the overall Fake verdict.
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [63, 0, 1000, 823], "reason": "TruFor 强响应（平均 0.744，可靠性 0.414）覆盖中央黄色鸟形生物，PIM 未在该区域复现高响应，原图中该区域为人工添加的生物，非水印等非内容结构，因此为局部编辑。", "evidence": ["E-faf20b8e0c"]}], "certainty": "High", "primary_evidence": ["probe", "E-faf20b8e0c"], "report": "图像整体为AI生成，证据为probe工具高分（0.9841，高分段[0.8,1.0]），支持整体Fake。局部编辑发生在中央黄色鸟形生物区域，TruFor强响应（平均0.744，可靠性0.414）覆盖该区域，PIM未在该区域复现高响应，原图中该区域为人工添加的生物，非水印等非内容结构，因此为局部编辑。"}
</verdict>
```
  - turn 9 mode=final valid=True:
```text
<reasoning>
The TruFor candidate c1 (bbox [63, 0, 1000, 823]) shows a strong response (mean 0.744, reliability 0.414) over the central yellow bird-like creature. The PIM tool did not return a high response in this region (mean 0.023, peak 0.588). The original image shows a biologically implausible bird underwater, which is an artificial addition. The "Adobe Stock" watermark is visible across the bird's body, which is a non-content structure. The strong response in c1 is not explained by a visible watermark or other non-content structure. The bird is a content edit, not a watermark. Therefore, the strong response in c1 is evidence of local editing. The local_manipulation should be Tampered, not Not tampered. The overall verdict is Fake, supported by the probe's high score (0.9841, high band). The local evidence supports the overall Fake verdict.
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [63, 0, 1000, 823], "reason": "TruFor 强响应（平均 0.744，可靠性 0.414）覆盖中央黄色鸟形生物，PIM 未在该区域复现高响应，原图中该区域为人工添加的生物，非水印等非内容结构，因此为局部编辑。", "evidence": ["E-faf20b8e0c"]}], "certainty": "High", "primary_evidence": ["probe", "E-faf20b8e0c"], "report": "图像整体为AI生成，证据为probe工具高分（0.9841，高分段[0.8,1.0]），支持整体Fake。局部编辑发生在中央黄色鸟形生物区域，TruFor强响应（平均0.744，可靠性0.414）覆盖该区域，PIM未在该区域复现高响应，原图中该区域为人工添加的生物，非水印等非内容结构，因此为局部编辑。"}
</verdict>
```
- B 实际工具证据（摘要）：
  - `E-3a5673b636` probe/probe_dino_expert status=measured raw_metric=0.984098 support=AI-generated cands=[]
  - `E-faf20b8e0c` trufor/trufor_expert status=measured raw_metric=0.377142 support=Uncertain cands=[{'candidate_id': 'c1', 'bbox': [63, 0, 1000, 823], 'sources': ['trufor'], 'mean_response': 0.743842, 'reliability': 0.414349, 'area_fraction': 0.335129, 'strong_candidate': None, 'strength_basis': None}, {'candidate_id': 'c2', 'bbox': [944, 854, 1000, 991], 'sources': ['trufor'], 'mean_response': 0.814541, 'reliability': 0.63522, 'area_fraction': 0.00631, 'strong_candidate': None, 'strength_basis': None}]
  - `E-917cc47296` pim/pim_expert status=measured raw_metric=None support=Uncertain cands=[{'candidate_id': 'c1', 'bbox': [63, 0, 1000, 823], 'sources': ['trufor'], 'mean_response': 0.743842, 'reliability': 0.414349, 'area_fraction': 0.335129, 'strong_candidate': None, 'strength_basis': None}, {'candidate_id': 'c2', 'bbox': [944, 854, 1000, 991], 'sources': ['pim', 'trufor'], 'mean_response': 0.814541, 'reliability': 0.63492, 'area_fraction': 0.006342, 'strong_candidate': None, 'strength_basis': None}]
- B 阶段转换记录：
```json
[
  {
    "seq": 0,
    "kind": "finish_investigation",
    "turn": 2,
    "phase": "verdict",
    "finish_reason": "Covered questions: The overall image origin is supported as Fake by the probe tool's high raw score (0.9841, upper band [0.8,1.0]). The local manipulation question remains unmeasured, but the probe's strong score makes the overall verdict independent of local evidence. Uncertainties: The local manipulation status is unresolved, but the overall verdict is not dependent on it. Unused tools: trufor and pim are not called because their measurements would not materially change the overall verdict, which is already established by the probe. No further measurement is needed because the overall Fake verdict is supported by the probe's high score, and the local question is not material to the overall conclusion.",
    "phase_before": "investigation",
    "phase_after": "verdict",
    "model_turn": 2
  },
  {
    "seq": 1,
    "kind": "last_check_return_to_investigation",
    "turn": 3,
    "phase": "investigation",
    "reason": "substantive_evidence_review_with_callable_tool",
    "allowed_tools": [
      "trufor",
      "pim"
    ],
    "review_round_id": 0,
    "review_types": [
      "coverage_review"
    ],
    "model_turn": 3
  },
  {
    "seq": 2,
    "kind": "finish_investigation",
    "turn": 6,
    "phase": "verdict",
    "finish_reason": "Covered questions: The overall image origin is supported as Fake by the probe tool's high raw score (0.9841, high band [0.8,1.0]). The local manipulation question is resolved: the strong response in the bottom right corner is explained by the visible \"Imagen\" logo, so local_manipulation=Not tampered. Uncertainties: None. Unused tools: None. No further measurement is needed because the overall Fake verdict is supported by the probe's high score, and the local question is resolved by the visible watermark explaining the strong response.",
    "phase_before": "investigation",
    "phase_after": "verdict",
    "model_turn": 6
  },
  {
    "seq": 3,
    "kind": "last_check_rewrite_only",
    "turn": 7,
    "phase": "verdict",
    "reason": "no_applicable_callable_tool",
    "review_round_id": 1,
    "review_types": [
      "candidate_exclusion"
    ],
    "model_turn": 7
  },
  {
    "seq": 4,
    "kind": "last_check_rewrite_only",
    "turn": 8,
    "phase": "verdict",
    "reason": "no_applicable_callable_tool",
    "review_round_id": 2,
    "review_types": [
      "local_closing"
    ],
    "model_turn": 8
  }
]
```
- A 最终报告：工具状态：已测量 probe(E-3a5673b636)、trufor(E-faf20b8e0c)、pim(E-917cc47296)；失败 无；未调用 无。 图像整体为AI生成，PROBE高分支持Fake；局部编辑未达到强候选标准，且原图中无具体结构能解释响应位置和形状，因此局部编辑判断为Uncertain。
- B 最终报告：工具状态：已测量 probe(E-3a5673b636)、trufor(E-faf20b8e0c)、pim(E-917cc47296)；失败 无；未调用 无。 图像整体为AI生成，证据为probe工具高分（0.9841，高分段[0.8,1.0]），支持整体Fake。局部编辑发生在中央黄色鸟形生物区域，TruFor强响应（平均0.744，可靠性0.414）覆盖该区域，PIM未在该区域复现高响应，原图中该区域为人工添加的生物，非水印等非内容结构，因此为局部编辑。

### 案例 3：`eb_gen_024_cat__edited`（degradation）
- 真值：总体 `Fake`，局部 `Tampered`
- A：终裁 `Fake/Tampered`（overall_correct=True, local_correct=True）；顺序 probe→trufor；首裁状态 {'overall': 'Fake', 'local': 'Uncertain', 'global_status': 'Measured', 'local_status': 'Unmeasured', 'global_measured_tools': ['probe'], 'local_measured_tools': []}；LAST CHECK ['closing_consistency', 'coverage_review', 'local_closing']；模型轮次 5
- B：终裁 `Fake/Uncertain`（overall_correct=True, local_correct=False）；顺序 probe→trufor→pim；finish=[{'turn': 2, 'reason': '调查覆盖了整图真伪问题，PROBE 的高分段（0.8938）足以支持整体 Fake。局部编辑问题未测量，但整体 Fake 已由 PROBE 支持，因此无需进一步调用 trufor 或 pim。继续调用局部工具不会改变整体 Fake 的结论，且预算和轮次允许，但当前阶段无需进一步测量。', 'global_status': 'Measured', 'local_status': 'Unmeasured', 'evidence_count': 1, 'measured_tools': {'global': ['probe'], 'local': []}, 'had_pending_review': False}, {'turn': 6, 'reason': '调查覆盖了整图真伪问题，PROBE 的高分段（0.8938）足以支持整体 Fake。局部编辑问题虽未测量，但整体 Fake 已由 PROBE 支持，因此无需进一步调用 trufor 或 pim。继续调用局部工具不会改变整体 Fake 的结论，且预算和轮次允许，但当前阶段无需进一步测量。', 'global_status': 'Measured', 'local_status': 'Measured', 'evidence_count': 3, 'measured_tools': {'global': ['probe'], 'local': ['trufor', 'pim']}, 'had_pending_review': False}]；首正式裁状态 {'overall': 'Fake', 'local': 'Uncertain', 'global_status': 'Measured', 'local_status': 'Unmeasured', 'global_measured_tools': ['probe'], 'local_measured_tools': [], 'turn': 3}；计数 {'investigation_stage_autonomous_retests': 0, 'post_last_check_retests': 2, 'last_check_returns_to_investigation': 1, 'last_check_rewrite_only': 1, 'pure_verdict_rewrites': 1, 'formal_verdict_count': 3}；模型轮次 8
- A 原始模型输出（最后两轮）：
  - turn 4 valid=True:
```text
<reasoning>
PROBE 已测，分数 0.8938（高档），显著支持整图 AI 生成，整体 verdict 为 Fake。TruFor 已测，图级异常分数 0.5006（接近阈值），返回三个自有候选（c1、c2、c3），其中 c1（bbox [17, 0, 973, 670]）响应 0.798（区域响应明显），同区可靠性 0.435（中等）。该候选覆盖全图主要区域，且响应明显，但可靠性中等。原图中该区域包含猫、蛋糕、地毯等复杂内容，无明显水印、logo、时间戳或边界结构能解释该热区。因此，该候选支持局部 Tampered。PIM 尚未测量，但 TruFor 已提供足够局部证据，且其响应区域与原图内容一致，无需 PIM 补测。局部 Tampered 时，整体 verdict 必须为 Fake，与 PROBE 结论一致。因此，局部标记 Tampered，整体保持 Fake。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [17, 0, 973, 670], "reason": "TruFor 异常响应明显（0.798），同区可靠性中等（0.435），覆盖全图主要区域，原图无具体结构可解释该热区，支持局部编辑。", "evidence": ["E-1193a6a5c6"]}], "certainty": "Medium", "primary_evidence": ["E-048416eefb", "E-1193a6a5c6"], "report": "整图AI生成嫌疑高（PROBE分数0.8938，高档），支持整体Fake；局部TruFor检测到高响应区域（c1，bbox[17,0,973,670]），响应明显、可靠性中等，原图无具体结构可解释，支持局部Tampered。"}
</verdict>
```
  - turn 5 valid=True:
```text
<reasoning>
PROBE 已测，分数 0.8938（高档），支持整图 AI 生成，整体 verdict 为 Fake。TruFor 已测，图级异常分数 0.5006（接近阈值），返回三个自有候选（c1、c2、c3），其中 c1（bbox [17, 0, 973, 670]）响应 0.798（区域响应明显），同区可靠性 0.435（中等），strong_candidate=false，strength_basis="区域响应达到强档要求，同区可靠性未达到强档要求"。该候选覆盖全图主要区域，响应明显，但可靠性中等。原图中该区域包含猫、蛋糕、地毯等复杂内容，无明显水印、logo、时间戳或边界结构能解释该热区。因此，该候选支持局部 Tampered。PIM 尚未测量，但 TruFor 已提供足够局部证据，且其响应区域与原图内容一致，无需 PIM 补测。局部 Tampered 时，整体 verdict 必须为 Fake，与 PROBE 结论一致。因此，局部标记 Tampered，整体保持 Fake。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [17, 0, 973, 670], "reason": "TruFor 异常响应明显（0.798），同区可靠性中等（0.435），覆盖全图主要区域，原图无具体结构可解释该热区，支持局部编辑。", "evidence": ["E-1193a6a5c6"]}], "certainty": "Medium", "primary_evidence": ["E-048416eefb", "E-1193a6a5c6"], "report": "整图AI生成嫌疑高（PROBE分数0.8938，高档），支持整体Fake；局部TruFor检测到高响应区域（c1，bbox[17,0,973,670]），响应明显、可靠性中等，原图无具体结构可解释，支持局部Tampered。"}
</verdict>
```
- B 原始模型输出（按模型轮次）：
  - turn 1 mode=investigation valid=True:
```text
<planning>
Suspected Region: none
Visual Observation: 画面中有三只橘猫围绕着一个装满小蛋糕的托盘。猫咪的毛发纹理细腻，但部分区域（如右侧猫的耳朵和面部）存在轻微的边缘模糊和不自然的光影过渡。蛋糕上的红色装饰物颜色过于饱和且形状略显重复，部分边缘有轻微的“融化”感。背景为蓝色地面和带粉色波点的桌布，整体画面色彩鲜艳，但存在轻微的过度锐化和不自然的高光。右下角有“Imagen”水印。
Suspected Anomalies: 猫咪的毛发纹理在某些区域显得过于平滑，缺乏真实毛发的细小杂乱感；蛋糕装饰物的纹理和形状略显重复，边缘有轻微的合成痕迹；背景的波点图案在某些区域分布不均匀，可能为后期添加或合成。整体画面的光影和色彩处理略显过度，可能为AI生成或后期处理。
Tool Target & Hypothesis: 调用 <call_probe> 以评估整张图像的整体真实性，因为图像中存在多个可疑区域（如猫咪毛发、蛋糕装饰、背景波点），需要先判断整体是否为AI生成图像，再决定是否需要局部编辑检测。
</planning>
<call_probe></call_probe>
```
  - turn 2 mode=investigation valid=True:
```text
<reasoning>
PROBE 已测量，其原始分数为 0.8938，位于 [0.8, 1.0] 高分段，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数为模型对 AI 生成类的预测概率，未经本地校准，但其高分段（[0.8,1.0]）明确指向 AI 生成。此测量覆盖了整图真伪问题，但未涉及局部编辑。由于 PROBE 已提供足够强的全局证据支持整体 Fake，且图像中存在多个可疑局部区域（如猫咪毛发、蛋糕装饰、背景波点），但这些局部问题在当前阶段无需单独验证，因为整体 Fake 已由 PROBE 支持，且局部编辑检测工具（trufor/pim）在当前阶段未被调用，因此无需进一步调用。

当前调查已覆盖整图真伪问题，且 PROBE 的高分段足以支持整体 Fake。局部编辑问题虽未测量，但整体 Fake 已由 PROBE 支持，因此无需进一步调用 trufor 或 pim。继续调用局部工具不会改变整体 Fake 的结论，且预算和轮次允许，但当前阶段无需进一步测量。

调查已覆盖整图真伪问题，且 PROBE 的高分段足以支持整体 Fake。局部编辑问题虽未测量，但整体 Fake 已由 PROBE 支持，因此无需进一步调用 trufor 或 pim。继续调用局部工具不会改变整体 Fake 的结论，且预算和轮次允许，但当前阶段无需进一步测量。
</reasoning>
<finish_investigation>
调查覆盖了整图真伪问题，PROBE 的高分段（0.8938）足以支持整体 Fake。局部编辑问题未测量，但整体 Fake 已由 PROBE 支持，因此无需进一步调用 trufor 或 pim。继续调用局部工具不会改变整体 Fake 的结论，且预算和轮次允许，但当前阶段无需进一步测量。
</finish_investigation>
```
  - turn 3 mode=final valid=True:
```text
<reasoning>
PROBE 已测量，其原始分数为 0.8938，位于 [0.8, 1.0] 高分段，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数为模型对 AI 生成类的预测概率，未经本地校准，但其高分段（[0.8,1.0]）明确指向 AI 生成。此测量覆盖了整图真伪问题，但未涉及局部编辑。由于 PROBE 已提供足够强的全局证据支持整体 Fake，且图像中存在多个可疑局部区域（如猫咪毛发、蛋糕装饰、背景波点），但这些局部问题在当前阶段无需单独验证，因为整体 Fake 已由 PROBE 支持，且局部编辑检测工具（trufor/pim）在当前阶段未被调用，因此无需进一步调用。

当前调查已覆盖整图真伪问题，且 PROBE 的高分段足以支持整体 Fake。局部编辑问题虽未测量，但整体 Fake 已由 PROBE 支持，因此无需进一步调用 trufor 或 pim。继续调用局部工具不会改变整体 Fake 的结论，且预算和轮次允许，但当前阶段无需进一步测量。

调查已覆盖整图真伪问题，且 PROBE 的高分段足以支持整体 Fake。局部编辑问题虽未测量，但整体 Fake 已由 PROBE 支持，因此无需进一步调用 trufor 或 pim。继续调用局部工具不会改变整体 Fake 的结论，且预算和轮次允许，但当前阶段无需进一步测量。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "图像整体AI生成嫌疑高（PROBE分数0.8938，高分段），支持整体Fake；局部编辑未测量，故局部状态为Uncertain。"}
</verdict>
```
  - turn 4 mode=investigation valid=True:
```text
<planning>
Suspected Region: none
Visual Observation: 画面中有三只橘猫围绕着一个装满小蛋糕的托盘。猫咪的毛发纹理细腻，但部分区域（如右侧猫的耳朵和面部）存在轻微的边缘模糊和不自然的光影过渡。蛋糕上的红色装饰物颜色过于饱和且形状略显重复，部分边缘有轻微的“融化”感。背景为蓝色地面和带粉色波点的桌布，整体画面色彩鲜艳，但存在轻微的过度锐化和不自然的高光。右下角有“Imagen”水印。
Suspected Anomalies: 猫咪的毛发纹理在某些区域显得过于平滑，缺乏真实毛发的细小杂乱感；蛋糕装饰物的纹理和形状略显重复，边缘有轻微的合成痕迹；背景的波点图案在某些区域分布不均匀，可能为后期添加或合成。整体画面的光影和色彩处理略显过度，可能为AI生成或后期处理。
Tool Target & Hypothesis: 调用 <call_trufor> 以检测图像中是否存在局部编辑，因为图像中存在多个可疑区域（如猫咪毛发、蛋糕装饰、背景波点），需要局部编辑检测来确认是否为AI生成或后期处理。
</planning>
<call_trufor></call_trufor>
```
  - turn 5 mode=investigation valid=True:
```text
<planning>
Suspected Region: [17, 0, 973, 670]（c1候选区域）
Visual Observation: 该区域覆盖了图像中两只猫的全身及部分背景。猫的毛发纹理在某些区域（如右侧猫的耳朵和面部）存在轻微的边缘模糊和不自然的光影过渡。蛋糕上的红色装饰物颜色过于饱和且形状略显重复，部分边缘有轻微的“融化”感。背景为蓝色地面和带粉色波点的桌布，整体画面色彩鲜艳，但存在轻微的过度锐化和不自然的高光。右下角有“Imagen”水印。
Suspected Anomalies: 猫咪的毛发纹理在某些区域显得过于平滑，缺乏真实毛发的细小杂乱感；蛋糕装饰物的纹理和形状略显重复，边缘有轻微的合成痕迹；背景的波点图案在某些区域分布不均匀，可能为后期添加或合成。整体画面的光影和色彩处理略显过度，可能为AI生成或后期处理。
Tool Target & Hypothesis: 调用 <call_pim> 以复核 TruFor 在 c1 区域的异常响应，因为 TruFor 在该区域的响应为 0.798（区域响应明显），同区可靠性为 0.435（中等），且该区域包含多个可疑局部（如猫咪毛发、蛋糕装饰、背景波点），需要 PIM 的高响应来确认是否为AI生成或后期处理。
</planning>
<call_pim></call_pim>
```
  - turn 6 mode=investigation valid=True:
```text
<reasoning>
PROBE 已测量，其原始分数为 0.8938，位于 [0.8, 1.0] 高分段，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数为模型对 AI 生成类的预测概率，未经本地校准，但其高分段（[0.8,1.0]）明确指向 AI 生成。此测量覆盖了整图真伪问题，但未涉及局部编辑。由于 PROBE 已提供足够强的全局证据支持整体 Fake，且图像中存在多个可疑局部区域（如猫咪毛发、蛋糕装饰、背景波点），但这些局部问题在当前阶段无需单独验证，因为整体 Fake 已由 PROBE 支持，且局部编辑检测工具（trufor/pim）在当前阶段未被调用，因此无需进一步调用。

当前调查已覆盖整图真伪问题，且 PROBE 的高分段足以支持整体 Fake。局部编辑问题虽未测量，但整体 Fake 已由 PROBE 支持，因此无需进一步调用 trufor 或 pim。继续调用局部工具不会改变整体 Fake 的结论，且预算和轮次允许，但当前阶段无需进一步测量。

调查已覆盖整图真伪问题，且 PROBE 的高分段足以支持整体 Fake。局部编辑问题虽未测量，但整体 Fake 已由 PROBE 支持，因此无需进一步调用 trufor 或 pim。继续调用局部工具不会改变整体 Fake 的结论，且预算和轮次允许，但当前阶段无需进一步测量。
</reasoning>
<finish_investigation>
调查覆盖了整图真伪问题，PROBE 的高分段（0.8938）足以支持整体 Fake。局部编辑问题虽未测量，但整体 Fake 已由 PROBE 支持，因此无需进一步调用 trufor 或 pim。继续调用局部工具不会改变整体 Fake 的结论，且预算和轮次允许，但当前阶段无需进一步测量。
</finish_investigation>
```
  - turn 7 mode=final valid=True:
```text
<reasoning>
PROBE 已测量，其原始分数为 0.8938，位于 [0.8, 1.0] 高分段，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数为模型对 AI 生成类的预测概率，未经本地校准，但其高分段（[0.8,1.0]）明确指向 AI 生成。此测量覆盖了整图真伪问题，但未涉及局部编辑。由于 PROBE 已提供足够强的全局证据支持整体 Fake，且图像中存在多个可疑局部区域（如猫咪毛发、蛋糕装饰、背景波点），但这些局部问题在当前阶段无需单独验证，因为整体 Fake 已由 PROBE 支持，且局部编辑检测工具（trufor/pim）在当前阶段未被调用，因此无需进一步调用。

当前调查已覆盖整图真伪问题，且 PROBE 的高分段足以支持整体 Fake。局部编辑问题虽未测量，但整体 Fake 已由 PROBE 支持，因此无需进一步调用 trufor 或 pim。继续调用局部工具不会改变整体 Fake 的结论，且预算和轮次允许，但当前阶段无需进一步测量。

调查已覆盖整图真伪问题，且 PROBE 的高分段足以支持整体 Fake。局部编辑问题虽未测量，但整体 Fake 已由 PROBE 支持，因此无需进一步调用 trufor 或 pim。继续调用局部工具不会改变整体 Fake 的结论，且预算和轮次允许，但当前阶段无需进一步测量。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "图像整体AI生成嫌疑高（PROBE分数0.8938，高分段），支持整体Fake；局部编辑未测量，故局部状态为Uncertain。"}
</verdict>
```
  - turn 8 mode=final valid=True:
```text
<reasoning>
PROBE 已测量，其原始分数为 0.8938，位于 [0.8, 1.0] 高分段，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数为模型对 AI 生成类的预测概率，未经本地校准，但其高分段（[0.8,1.0]）明确指向 AI 生成。此测量覆盖了整图真伪问题，但未涉及局部编辑。由于 PROBE 已提供足够强的全局证据支持整体 Fake，且图像中存在多个可疑局部区域（如猫咪毛发、蛋糕装饰、背景波点），但这些局部问题在当前阶段无需单独验证，因为整体 Fake 已由 PROBE 支持，且局部编辑检测工具（trufor/pim）在当前阶段未被调用，因此无需进一步调用。

当前调查已覆盖整图真伪问题，且 PROBE 的高分段足以支持整体 Fake。局部编辑问题虽未测量，但整体 Fake 已由 PROBE 支持，因此无需进一步调用 trufor 或 pim。继续调用局部工具不会改变整体 Fake 的结论，且预算和轮次允许，但当前阶段无需进一步测量。

调查已覆盖整图真伪问题，且 PROBE 的高分段足以支持整体 Fake。局部编辑问题虽未测量，但整体 Fake 已由 PROBE 支持，因此无需进一步调用 trufor 或 pim。继续调用局部工具不会改变整体 Fake 的结论，且预算和轮次允许，但当前阶段无需进一步测量。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "图像整体AI生成嫌疑高（PROBE分数0.8938，高分段），支持整体Fake；局部编辑已由trufor（E-1193a6a5c6）和pim（E-8aad6de6aa）测量，但其证据不足以支持局部Tampered，故局部状态为Uncertain。"}
</verdict>
```
- B 实际工具证据（摘要）：
  - `E-048416eefb` probe/probe_dino_expert status=measured raw_metric=0.893823 support=AI-generated cands=[]
  - `E-1193a6a5c6` trufor/trufor_expert status=measured raw_metric=0.500623 support=Uncertain cands=[{'candidate_id': 'c1', 'bbox': [17, 0, 973, 670], 'sources': ['trufor'], 'mean_response': 0.79845, 'reliability': 0.435222, 'area_fraction': 0.281894, 'strong_candidate': None, 'strength_basis': None}, {'candidate_id': 'c2', 'bbox': [68, 513, 777, 1000], 'sources': ['trufor'], 'mean_response': 0.78848, 'reliability': 0.410832, 'area_fraction': 0.170992, 'strong_candidate': None, 'strength_basis': None}]
  - `E-8aad6de6aa` pim/pim_expert status=measured raw_metric=None support=Uncertain cands=[{'candidate_id': 'c1', 'bbox': [17, 0, 973, 670], 'sources': ['trufor'], 'mean_response': 0.79845, 'reliability': 0.435222, 'area_fraction': 0.281894, 'strong_candidate': None, 'strength_basis': None}, {'candidate_id': 'c2', 'bbox': [68, 513, 777, 1000], 'sources': ['trufor'], 'mean_response': 0.78848, 'reliability': 0.410832, 'area_fraction': 0.170992, 'strong_candidate': None, 'strength_basis': None}]
- B 阶段转换记录：
```json
[
  {
    "seq": 0,
    "kind": "finish_investigation",
    "turn": 2,
    "phase": "verdict",
    "finish_reason": "调查覆盖了整图真伪问题，PROBE 的高分段（0.8938）足以支持整体 Fake。局部编辑问题未测量，但整体 Fake 已由 PROBE 支持，因此无需进一步调用 trufor 或 pim。继续调用局部工具不会改变整体 Fake 的结论，且预算和轮次允许，但当前阶段无需进一步测量。",
    "phase_before": "investigation",
    "phase_after": "verdict",
    "model_turn": 2
  },
  {
    "seq": 1,
    "kind": "last_check_return_to_investigation",
    "turn": 3,
    "phase": "investigation",
    "reason": "substantive_evidence_review_with_callable_tool",
    "allowed_tools": [
      "trufor",
      "pim"
    ],
    "review_round_id": 0,
    "review_types": [
      "coverage_review"
    ],
    "model_turn": 3
  },
  {
    "seq": 2,
    "kind": "finish_investigation",
    "turn": 6,
    "phase": "verdict",
    "finish_reason": "调查覆盖了整图真伪问题，PROBE 的高分段（0.8938）足以支持整体 Fake。局部编辑问题虽未测量，但整体 Fake 已由 PROBE 支持，因此无需进一步调用 trufor 或 pim。继续调用局部工具不会改变整体 Fake 的结论，且预算和轮次允许，但当前阶段无需进一步测量。",
    "phase_before": "investigation",
    "phase_after": "verdict",
    "model_turn": 6
  },
  {
    "seq": 3,
    "kind": "last_check_rewrite_only",
    "turn": 7,
    "phase": "verdict",
    "reason": "rewrite_only_correction",
    "review_round_id": 1,
    "review_types": [
      "local_closing"
    ],
    "model_turn": 7
  }
]
```
- A 最终报告：工具状态：已测量 probe(E-048416eefb)、trufor(E-1193a6a5c6)；失败 无；未调用 pim。 整图AI生成嫌疑高（PROBE分数0.8938，高档），支持整体Fake；局部TruFor检测到高响应区域（c1，bbox[17,0,973,670]），响应明显、可靠性中等，原图无具体结构可解释，支持局部Tampered。
- B 最终报告：工具状态：已测量 probe(E-048416eefb)、trufor(E-1193a6a5c6)、pim(E-8aad6de6aa)；失败 无；未调用 无。 图像整体AI生成嫌疑高（PROBE分数0.8938，高分段），支持整体Fake；局部编辑已由trufor（E-1193a6a5c6）和pim（E-8aad6de6aa）测量，但其证据不足以支持局部Tampered，故局部状态为Uncertain。

### 案例 4：`mnw__Real__DIV2K_valid_HR__0824__q95`（degradation）
- 真值：总体 `Real`，局部 `Not tampered`
- A：终裁 `Real/Not tampered`（overall_correct=True, local_correct=True）；顺序 probe→trufor；首裁状态 {'overall': 'Real', 'local': 'Not tampered', 'global_status': 'Measured', 'local_status': 'Unmeasured', 'global_measured_tools': ['probe'], 'local_measured_tools': []}；LAST CHECK ['coverage_review', 'candidate_exclusion']；模型轮次 5
- B：终裁 `Fake/Tampered`（overall_correct=False, local_correct=False）；顺序 probe→trufor→pim；finish=[{'turn': 4, 'reason': '已覆盖问题：整图真伪（PROBE 已测量，支持 Real）和局部编辑（TruFor 和 PIM 均已测量，TruFor 的 c1 候选区域存在高响应，且原图中该区域的反光过于均匀，缺乏真实金属表面的细微纹理和瑕疵，这与 TruFor 的高响应相符，因此可以支持局部 Tampered；PIM 的 c4 候选区域与 TruFor 的 c1 不同区，且 PIM 在请求区域（对应 c1）内未发现高响应，因此 PIM 未支持 TruFor 的 c1 候选区域）。\n\n剩余不确定性：局部编辑的具体编辑手法和原因未明确，但 TruFor 的 c1 候选区域存在高响应，且原图中该区域的反光过于均匀，缺乏真实金属表面的细微纹理和瑕疵，这与 TruFor 的高响应相符，因此可以支持局部 Tampered。\n\n未调用工具：无。\n\n无需进一步测量的原因：TruFor 和 PIM 均已测量，且 TruFor 的 c1 候选区域存在高响应，且原图中该区域的反光过于均匀，缺乏真实金属表面的细微纹理和瑕疵，这与 TruFor 的高响应相符，因此可以支持局部 Tampered。PIM 的 c4 候选区域与 TruFor 的 c1 不同区，且 PIM 在请求区域（对应 c1）内未发现高响应，因此 PIM 未支持 TruFor 的 c1 候选区域。因此，调查已充分，无需继续调用剩余专家。', 'global_status': 'Measured', 'local_status': 'Measured', 'evidence_count': 3, 'measured_tools': {'global': ['probe'], 'local': ['trufor', 'pim']}, 'had_pending_review': False}]；首正式裁状态 {'overall': 'Real', 'local': 'Tampered', 'global_status': 'Measured', 'local_status': 'Measured', 'global_measured_tools': ['probe'], 'local_measured_tools': ['trufor', 'pim'], 'turn': 5}；计数 {'investigation_stage_autonomous_retests': 2, 'post_last_check_retests': 0, 'last_check_returns_to_investigation': 0, 'last_check_rewrite_only': 1, 'pure_verdict_rewrites': 1, 'formal_verdict_count': 2}；模型轮次 6
- A 原始模型输出（最后两轮）：
  - turn 4 valid=True:
```text
<reasoning>
TruFor 返回的局部篡改分数 0.0158 低于其诊断阈值，不构成强局部编辑证据。其三个自有候选（c1、c2、c3）均未达到强候选标准（TruFor 强候选需响应≥0.75 且可靠性≥0.60），且同区可靠性均在中等或偏低水平。c1 响应 0.832、可靠性 0.519，位于 [413, 198, 459, 325] 区域，该区域原图显示为船舵中心金属环与木质结构交界处，纹理自然，无明显拼接或生成痕迹，该响应可能源于材质纹理或后期调色导致的局部高响应，无具体结构可解释其位置和形状。c2、c3 响应虽高但可靠性更低，且区域更小，更可能为噪声或压缩伪影。整体无强响应或高可靠性候选，且原图内容无编辑痕迹，故局部编辑可能性极低。PROBE 低分支持整图真实，局部无编辑证据，故维持原结论。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-f4f390290f", "E-3b8c813be5"], "report": "整图真伪由 PROBE 判定为 Real（低分 0.000425），局部编辑由 TruFor 判定为 Not tampered（图级异常分数 0.0158，无强候选），故判定为真实未编辑。"}
</verdict>
```
  - turn 5 valid=True:
```text
<reasoning>
c2 响应区域 [433, 396, 459, 441] 位于船舵辐条与金属环交界处，原图显示为自然磨损与金属反光，无拼接或生成痕迹；c3 响应区域 [0, 748, 21, 783] 位于画面左下角阴影边缘，属自然光影过渡区域。两者响应虽高，但可靠性均低于 0.60，且无具体结构可解释其位置和形状，更可能为材质纹理或后期调色导致的局部高响应。结合原图内容，无编辑痕迹，故不影响局部 Not tampered 判定。PROBE 低分支持整图真实，局部无编辑证据，维持原结论。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-f4f390290f", "E-3b8c813be5"], "report": "整图真伪由 PROBE 判定为 Real（低分 0.000425），局部编辑由 TruFor 判定为 Not tampered（图级异常分数 0.0158，无强候选，高响应区域为自然纹理或光影过渡），故判定为真实未编辑。"}
</verdict>
```
- B 原始模型输出（按模型轮次）：
  - turn 1 mode=investigation valid=True:
```text
<planning>
Suspected Region: none
Visual Observation: 图像中心是一个大型木质船舵，表面有明显的锈迹和磨损，背景是蓝天白云和远处的棕榈树及建筑物。船舵周围有金属栏杆和阴影，整体画面色彩饱和度较高，具有明显的后期调色痕迹。图像边缘和背景细节清晰，但部分区域（如船舵中心的金属部分）存在轻微的不自然反光或纹理不一致。
Suspected Anomalies: 船舵中心的金属部分反光过于均匀，缺乏真实金属表面的细微纹理和瑕疵；背景中的电线和建筑物边缘略显模糊，与前景的清晰度不一致；整体画面的光影过渡过于平滑，可能经过后期处理。
Tool Target & Hypothesis: <call_probe></call_probe> —— 首先判断整张图像的整体真实性，因为图像中存在多个可疑点（如船舵中心的反光、背景模糊等），需要先确定图像是否为AI生成或经过深度编辑，再决定是否需要局部编辑检测。
</planning>
<call_probe></call_probe>
```
  - turn 2 mode=investigation valid=True:
```text
<reasoning>
PROBE 已测量，其原始分数为 0.000425，位于 [0.0, 0.2) 低分段，显著削弱了整图 AI 生成的嫌疑，支持整体为 Real。但 PROBE 无法排除局部编辑，且其低分不等于整体真实无编辑。图像中存在多个可疑点（如船舵中心金属部分反光过于均匀、背景模糊与前景清晰度不一致、光影过渡过于平滑），这些可能指向局部编辑或后期处理，但 PROBE 未提供局部信息。因此，需要进一步调用局部编辑检测工具（trufor 或 pim）来验证是否存在局部内容添加、删除或替换。

当前未测量的局部工具为 trufor 和 pim，两者均可用于检测局部编辑。由于图像中存在多个可疑区域（如船舵中心、背景电线、建筑物边缘），调用 trufor 可提供局部编辑分数、异常图和置信度图，有助于判断是否存在局部编辑及具体位置。pim 也可用于局部编辑检测，但其仅返回异常图，无置信度图，因此在 trufor 已提供置信度图的情况下，优先调用 trufor 以获取更全面的局部编辑证据。

因此，下一步应调用 trufor 进行局部编辑检测，以验证是否存在局部编辑及具体位置。
</reasoning>
<call_trufor></call_trufor>
```
  - turn 3 mode=investigation valid=True:
```text
<planning>
Suspected Region: [413, 198, 459, 325]（TruFor c1 候选区域）
Visual Observation: 该区域位于船舵中心的金属部分，原图显示其表面有明显的金属光泽和反光，但 TruFor 异常图显示该区域有高响应（红色），且可靠性为中等（0.519）。原图中该区域的反光过于均匀，缺乏真实金属表面的细微纹理和瑕疵，与周围木质部分的纹理不一致。
Suspected Anomalies: 该区域的反光过于均匀，缺乏真实金属表面的细微纹理和瑕疵，可能经过后期处理或局部编辑。
Tool Target & Hypothesis: <call_pim>[413, 198, 459, 325] —— 调用 PIM 对该区域进行局部编辑检测，以验证是否存在局部内容添加、删除或替换。PIM 仅返回异常图，无置信度图，但其高响应可作为重要局部异常证据，结合原图内容和其他可见证据，可独立支持局部 Tampered。
</planning>
<call_pim>[413, 198, 459, 325]</call_pim>
```
  - turn 4 mode=investigation valid=True:
```text
<reasoning>
PROBE 已测量，其原始分数为 0.000425，位于 [0.0, 0.2) 低分段，显著削弱了整图 AI 生成的嫌疑，支持整体为 Real。但 PROBE 无法排除局部编辑，且其低分不等于整体真实无编辑。

局部编辑检测方面，TruFor 和 PIM 均已测量。TruFor 返回的候选 c1（bbox [413, 198, 459, 325]）显示该区域有高响应（0.832，区域响应明显），同区可靠性为中等（0.519），且该区域位于船舵中心的金属部分，原图显示其表面有明显的金属光泽和反光，但 TruFor 异常图显示该区域有高响应，且可靠性为中等。原图中该区域的反光过于均匀，缺乏真实金属表面的细微纹理和瑕疵，与周围木质部分的纹理不一致，这与 TruFor 的高响应相符。

PIM 返回的候选 c4（bbox [427, 143, 993, 664]）显示该区域有高响应（0.596，接近候选提取阈值），但该区域与 TruFor 的 c1 不同区，且 PIM 在请求区域（对应 c1）内未发现高响应（mean 0.01914、peak 0.152941、高响应占比 0.0）。PIM 的高响应区域位于图像下方，与 TruFor 的 c1 无关。

综合来看，TruFor 的 c1 候选区域（船舵中心金属部分）存在高响应，且原图中该区域的反光过于均匀，缺乏真实金属表面的细微纹理和瑕疵，这与 TruFor 的高响应相符。PIM 的 c4 候选区域与 TruFor 的 c1 不同区，且 PIM 在请求区域（对应 c1）内未发现高响应，因此 PIM 未支持 TruFor 的 c1 候选区域。

因此，局部编辑检测方面，TruFor 的 c1 候选区域存在高响应，且原图中该区域的反光过于均匀，缺乏真实金属表面的细微纹理和瑕疵，这与 TruFor 的高响应相符，因此可以支持局部 Tampered。PIM 的 c4 候选区域与 TruFor 的 c1 不同区，且 PIM 在请求区域（对应 c1）内未发现高响应，因此 PIM 未支持 TruFor 的 c1 候选区域。

综上，调查已充分，无需继续调用剩余专家。
</reasoning>
<finish_investigation>
已覆盖问题：整图真伪（PROBE 已测量，支持 Real）和局部编辑（TruFor 和 PIM 均已测量，TruFor 的 c1 候选区域存在高响应，且原图中该区域的反光过于均匀，缺乏真实金属表面的细微纹理和瑕疵，这与 TruFor 的高响应相符，因此可以支持局部 Tampered；PIM 的 c4 候选区域与 TruFor 的 c1 不同区，且 PIM 在请求区域（对应 c1）内未发现高响应，因此 PIM 未支持 TruFor 的 c1 候选区域）。

剩余不确定性：局部编辑的具体编辑手法和原因未明确，但 TruFor 的 c1 候选区域存在高响应，且原图中该区域的反光过于均匀，缺乏真实金属表面的细微纹理和瑕疵，这与 TruFor 的高响应相符，因此可以支持局部 Tampered。

未调用工具：无。

无需进一步测量的原因：TruFor 和 PIM 均已测量，且 TruFor 的 c1 候选区域存在高响应，且原图中该区域的反光过于均匀，缺乏真实金属表面的细微纹理和瑕疵，这与 TruFor 的高响应相符，因此可以支持局部 Tampered。PIM 的 c4 候选区域与 TruFor 的 c1 不同区，且 PIM 在请求区域（对应 c1）内未发现高响应，因此 PIM 未支持 TruFor 的 c1 候选区域。因此，调查已充分，无需继续调用剩余专家。
</finish_investigation>
```
  - turn 5 mode=final valid=True:
```text
<reasoning>
PROBE 已测量，其原始分数为 0.000425，位于 [0.0, 0.2) 低分段，显著削弱了整图 AI 生成的嫌疑，支持整体为 Real。但 PROBE 无法排除局部编辑，且其低分不等于整体真实无编辑。

局部编辑检测方面，TruFor 和 PIM 均已测量。TruFor 返回的候选 c1（bbox [413, 198, 459, 325]）显示该区域有高响应（0.832，区域响应明显），同区可靠性为中等（0.519），且该区域位于船舵中心的金属部分，原图显示其表面有明显的金属光泽和反光，但 TruFor 异常图显示该区域有高响应，且可靠性为中等。原图中该区域的反光过于均匀，缺乏真实金属表面的细微纹理和瑕疵，与周围木质部分的纹理不一致，这与 TruFor 的高响应相符。

PIM 返回的候选 c4（bbox [427, 143, 993, 664]）显示该区域有高响应（0.596，接近候选提取阈值），但该区域与 TruFor 的 c1 不同区，且 PIM 在请求区域（对应 c1）内未发现高响应（mean 0.01914、peak 0.152941、高响应占比 0.0）。PIM 的高响应区域位于图像下方，与 TruFor 的 c1 无关。

综合来看，TruFor 的 c1 候选区域（船舵中心金属部分）存在高响应，且原图中该区域的反光过于均匀，缺乏真实金属表面的细微纹理和瑕疵，这与 TruFor 的高响应相符，因此可以支持局部 Tampered。PIM 的 c4 候选区域与 TruFor 的 c1 不同区，且 PIM 在请求区域（对应 c1）内未发现高响应，因此 PIM 未支持 TruFor 的 c1 候选区域。

因此，局部编辑检测方面，TruFor 的 c1 候选区域存在高响应，且原图中该区域的反光过于均匀，缺乏真实金属表面的细微纹理和瑕疵，这与 TruFor 的高响应相符，因此可以支持局部 Tampered。PIM 的 c4 候选区域与 TruFor 的 c1 不同区，且 PIM 在请求区域（对应 c1）内未发现高响应，因此 PIM 未支持 TruFor 的 c1 候选区域。

综上，调查已充分，无需继续调用剩余专家。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [413, 198, 459, 325], "reason": "该区域位于船舵中心的金属部分，原图显示其表面有明显的金属光泽和反光，但 TruFor 异常图显示该区域有高响应，且可靠性为中等。原图中该区域的反光过于均匀，缺乏真实金属表面的细微纹理和瑕疵，与周围木质部分的纹理不一致，这与 TruFor 的高响应相符，因此可以支持局部 Tampered。", "evidence": ["E-3b8c813be5"]}], "certainty": "High", "primary_evidence": ["probe", "trufor"], "report": "图像整体为真实拍摄，但局部存在编辑。船舵中心金属部分的反光过于均匀，缺乏真实金属表面的细微纹理和瑕疵，与周围木质部分的纹理不一致，这与 TruFor 的高响应相符，因此可以支持局部 Tampered。"}
</verdict>
```
  - turn 6 mode=final valid=False:
```text
<reasoning>
PROBE 已测量，其原始分数为 0.000425，位于 [0.0, 0.2) 低分段，显著削弱了整图 AI 生成的嫌疑，支持整体为 Real。但 PROBE 无法排除局部编辑，且其低分不等于整体真实无编辑。

局部编辑检测方面，TruFor 和 PIM 均已测量。TruFor 返回的候选 c1（bbox [413, 198, 459, 325]）显示该区域有高响应（0.832，区域响应明显），同区可靠性为中等（0.519），且该区域位于船舵中心的金属部分，原图显示其表面有明显的金属光泽和反光，但 TruFor 异常图显示该区域有高响应，且可靠性为中等。原图中该区域的反光过于均匀，缺乏真实金属表面的细微纹理和瑕疵，与周围木质部分的纹理不一致，这与 TruFor 的高响应相符。

PIM 返回的候选 c4（bbox [427, 143, 993, 664]）显示该区域有高响应（0.596，接近候选提取阈值），但该区域与 TruFor 的 c1 不同区，且 PIM 在请求区域（对应 c1）内未发现高响应（mean 0.01914、peak 0.152941、高响应占比 0.0）。PIM 的高响应区域位于图像下方，与 TruFor 的 c1 无关。

综合来看，TruFor 的 c1 候选区域（船舵中心金属部分）存在高响应，且原图中该区域的反光过于均匀，缺乏真实金属表面的细微纹理和瑕疵，这与 TruFor 的高响应相符，因此可以支持局部 Tampered。PIM 的 c4 候选区域与 TruFor 的 c1 不同区，且 PIM 在请求区域（对应 c1）内未发现高响应，因此 PIM 未支持 TruFor 的 c1 候选区域。

因此，局部编辑检测方面，TruFor 的 c1 候选区域存在高响应，且原图中该区域的反光过于均匀，缺乏真实金属表面的细微纹理和瑕疵，这与 TruFor 的高响应相符，因此可以支持局部 Tampered。PIM 的 c4 候选区域与 TruFor 的 c1 不同区，且 PIM 在请求区域（对应 c1）内未发现高响应，因此 PIM 未支持 TruFor 的 c1 候选区域。

综上，调查已充分，无需继续调用剩余专家。

根据项目规则，局部 Tampered 时总体必须是 Fake。当前总体 verdict 为 Real，因此需要将总体 verdict 改为 Fake，或说明为什么该局部 Tampered 不成立并降级局部。

根据项目规则，局部 Tampered 时总体必须是 Fake。当前总体 verdict 为 Real，因此需要将总体 verdict 改为 Fake，或说明为什么该局部 Tampered 不成立并降级局部。

根据项目规则，局部 Tampered 时总体必须是 Fake。当前总体 verdict 为 Real，因此需要将总体 verdict 改为 Fake，或说明为什么该局部 Tampered 不成立并降级局部。

根据项目规则，局部 Tampered 时总体必须是 Fake。当前总体 verdict 为 Real，因此需要将总体 verdict 改为 Fake，或说明为什么该局部 Tampered 不成立并降级局部。

根据项目规则，局部 Tampered 时总体必须是 Fake。当前总体 verdict 为 Real，因此需要将总体 verdict 改为 Fake，或说明为什么该局部 Tampered 不成立并降级局部。

根据项目规则，局部 Tampered 时总体必须是 Fake。当前总体 verdict 为 Real，因此需要将总体 verdict 改为 Fake，或说明为什么该局部 Tampered 不成立并降级局部。

根据项目规则，局部 Tampered 时总体必须是 Fake。当前总体 verdict 为 Real，因此需要将总体 verdict 改为 Fake，或说明为什么该局部 Tampered 不成立并降级局部。

根据项目规则，局部 Tampered 时总体必须是 Fake。当前总体 verdict 为 Real，因此需要将总体 verdict 改为 Fake，或说明为什么该局部 Tampered 不成立并降级局部。

根据项目规则，局部 Tampered 时总体必须是 Fake。当前总体 verdict 为 Real，因此需要将总体 verdict 改为 Fake，或说明为什么该局部 Tampered 不成立并降级局部。

根据项目规则，局部 Tampered 时总体必须是 Fake。当前总体 verdict 为 Real，因此需要将总体 verdict 改为 Fake，或说明为什么该局部 Tampered 不成立并降级局部。

根据项目规则，局部 Tampered 时总体必须是 Fake。当前总体 verdict 为 Real，因此需要将总体 verdict 改为 Fake，或说明为什么该局部 Tampered 不成立并降级局部。

根据项目规则，局部 Tampered 时总体必须是 Fake。当前总体 verdict 为 Real，因此需要将总体 verdict 改为 Fake，或说明为什么该局部 Tampered 不成立并降级局部。

根据项目规则，局部 Tampered 时总体必须是 Fake。当前总体 verdict 为 Real，因此需要将总体 verdict 改为 Fake，或说明为什么该局部 Tampered 不成立并降级局部。

根据项目规则，局部 Tampered 时总体必须是 Fake。当前总体 verdict 为 Real，因此需要将总体 verdict 改为 Fake，或说明为什么该局部 Tampered 不成立并降级局部。

根据项目规则，局部 Tampered 时总体必须是 Fake。当前总体 verdict 为 Real，因此需要将总体 verdict 改为 Fake，或说明为什么该局部 T
```
- B 实际工具证据（摘要）：
  - `E-f4f390290f` probe/probe_dino_expert status=measured raw_metric=0.000425 support=Real cands=[]
  - `E-3b8c813be5` trufor/trufor_expert status=measured raw_metric=0.015751 support=Uncertain cands=[{'candidate_id': 'c1', 'bbox': [413, 198, 459, 325], 'sources': ['trufor'], 'mean_response': 0.831511, 'reliability': 0.518935, 'area_fraction': 0.003255, 'strong_candidate': None, 'strength_basis': None}, {'candidate_id': 'c2', 'bbox': [433, 396, 459, 441], 'sources': ['trufor'], 'mean_response': 0.845628, 'reliability': 0.4039, 'area_fraction': 0.000744, 'strong_candidate': None, 'strength_basis': None}]
  - `E-e93809af61` pim/pim_expert status=measured raw_metric=None support=Uncertain cands=[{'candidate_id': 'c4', 'bbox': [427, 143, 993, 664], 'sources': ['pim'], 'mean_response': 0.596179, 'reliability': None, 'area_fraction': 0.078667, 'strong_candidate': None, 'strength_basis': None}, {'candidate_id': 'c1', 'bbox': [413, 198, 459, 325], 'sources': ['trufor'], 'mean_response': 0.831511, 'reliability': 0.518935, 'area_fraction': 0.003255, 'strong_candidate': None, 'strength_basis': None}]
- B 阶段转换记录：
```json
[
  {
    "seq": 0,
    "kind": "finish_investigation",
    "turn": 4,
    "phase": "verdict",
    "finish_reason": "已覆盖问题：整图真伪（PROBE 已测量，支持 Real）和局部编辑（TruFor 和 PIM 均已测量，TruFor 的 c1 候选区域存在高响应，且原图中该区域的反光过于均匀，缺乏真实金属表面的细微纹理和瑕疵，这与 TruFor 的高响应相符，因此可以支持局部 Tampered；PIM 的 c4 候选区域与 TruFor 的 c1 不同区，且 PIM 在请求区域（对应 c1）内未发现高响应，因此 PIM 未支持 TruFor 的 c1 候选区域）。\n\n剩余不确定性：局部编辑的具体编辑手法和原因未明确，但 TruFor 的 c1 候选区域存在高响应，且原图中该区域的反光过于均匀，缺乏真实金属表面的细微纹理和瑕疵，这与 TruFor 的高响应相符，因此可以支持局部 Tampered。\n\n未调用工具：无。\n\n无需进一步测量的原因：TruFor 和 PIM 均已测量，且 TruFor 的 c1 候选区域存在高响应，且原图中该区域的反光过于均匀，缺乏真实金属表面的细微纹理和瑕疵，这与 TruFor 的高响应相符，因此可以支持局部 Tampered。PIM 的 c4 候选区域与 TruFor 的 c1 不同区，且 PIM 在请求区域（对应 c1）内未发现高响应，因此 PIM 未支持 TruFor 的 c1 候选区域。因此，调查已充分，无需继续调用剩余专家。",
    "phase_before": "investigation",
    "phase_after": "verdict",
    "model_turn": 4
  },
  {
    "seq": 1,
    "kind": "last_check_rewrite_only",
    "turn": 5,
    "phase": "verdict",
    "reason": "no_applicable_callable_tool",
    "review_round_id": 0,
    "review_types": [
      "local_closing",
      "coverage_review"
    ],
    "model_turn": 5
  }
]
```
- A 最终报告：工具状态：已测量 probe(E-f4f390290f)、trufor(E-3b8c813be5)；失败 无；未调用 pim。 整图真伪由 PROBE 判定为 Real（低分 0.000425），局部编辑由 TruFor 判定为 Not tampered（图级异常分数 0.0158，无强候选，高响应区域为自然纹理或光影过渡），故判定为真实未编辑。
- B 最终报告：工具状态：已测量 probe(E-f4f390290f)、trufor(E-3b8c813be5)、pim(E-e93809af61)；失败 无；未调用 无。 图像整体为 AI 生成或经过深度编辑，局部存在编辑。船舵中心金属部分的反光过于均匀，缺乏真实金属表面的细微纹理和瑕疵，与周围木质部分的纹理不一致，这与 TruFor 的高响应相符，因此可以支持局部 Tampered。

### 案例 5：`autosplice__51724__authentic`（changed）
- 真值：总体 `Real`，局部 `Not tampered`
- A：终裁 `Uncertain/Uncertain`（overall_correct=False, local_correct=False）；顺序 trufor→pim；首裁状态 {'overall': 'Uncertain', 'local': 'Uncertain', 'global_status': 'Unmeasured', 'local_status': 'Measured', 'global_measured_tools': [], 'local_measured_tools': ['trufor']}；LAST CHECK ['closing_gap']；模型轮次 5
- B：终裁 `Fake/Tampered`（overall_correct=False, local_correct=False）；顺序 trufor→pim；finish=[{'turn': 2, 'reason': '已覆盖问题：局部编辑检测（TruFor 已测，返回候选 c1 支持局部编辑嫌疑，原图内容与该候选高度吻合，无自然结构可解释该异常）。\n剩余不确定性：局部编辑证据强度不足（TruFor 响应未达强档），需结合原图内容判断。\n未调用工具：PIM（因其高响应不等同于高可靠性，且 TruFor 的响应已足够支持局部编辑嫌疑）；PROBE（因其为整图真伪判断工具，与局部编辑无关）。\n无需进一步测量理由：TruFor 的响应位置、原图内容和缺乏自然结构解释已足够支持局部编辑嫌疑，无需 PIM 或 PROBE 的进一步测量。', 'global_status': 'Unmeasured', 'local_status': 'Measured', 'evidence_count': 1, 'measured_tools': {'global': [], 'local': ['trufor']}, 'had_pending_review': False}, {'turn': 5, 'reason': '已覆盖问题：局部编辑检测（TruFor 已测，返回候选 c1 支持局部编辑嫌疑，原图内容与该候选高度吻合，无自然结构可解释该异常）。\n剩余不确定性：局部编辑证据强度不足（TruFor 响应未达强档），需结合原图内容判断。\n未调用工具：probe（因其为整图真伪判断工具，与局部编辑无关）。\n无需进一步测量理由：TruFor 的响应位置、原图内容和缺乏自然结构解释已足够支持局部编辑嫌疑，无需 PIM 或 PROBE 的进一步测量。', 'global_status': 'Unmeasured', 'local_status': 'Measured', 'evidence_count': 2, 'measured_tools': {'global': [], 'local': ['trufor', 'pim']}, 'had_pending_review': False}]；首正式裁状态 {'overall': 'Fake', 'local': 'Tampered', 'global_status': 'Unmeasured', 'local_status': 'Measured', 'global_measured_tools': [], 'local_measured_tools': ['trufor'], 'turn': 3}；计数 {'investigation_stage_autonomous_retests': 0, 'post_last_check_retests': 1, 'last_check_returns_to_investigation': 1, 'last_check_rewrite_only': 1, 'pure_verdict_rewrites': 1, 'formal_verdict_count': 3}；模型轮次 7
- A 原始模型输出（最后两轮）：
  - turn 4 valid=True:
```text
<reasoning>
PIM 已测量，但其在请求区域 [141, 327, 547, 620] 未提供任何高响应（high_response_pixels=0），且未形成任何自有候选（own_candidate_count=0），仅返回了 TruFor 的已有候选。PIM 的响应未达到强候选标准（PIM 强候选需响应≥0.90），且其响应未在请求区域复现，无法提供第二位专家的同区支持。TruFor 的响应 0.715（区域响应中等）和同区可靠性 0.475（中等）未达到强候选标准，且未发现具体结构（如水印、文字、边框）能解释该响应的位置和形状。因此，该区域的局部编辑判断仍为 Uncertain。PIM 的测量未改变结论，因为其未在请求区域提供佐证，且其响应未达到强候选标准。
</reasoning>
<verdict>
{"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Medium", "primary_evidence": ["E-ed6eec74f0", "E-b97166161a"], "report": "图像中镜片反射内容与真实环境不匹配，但 TruFor 未检测到强局部编辑证据，且未发现具体结构解释该区域异常。PIM 未在该区域提供佐证，其响应未达到强候选标准。"}
</verdict>
```
  - turn 5 valid=True:
```text
<reasoning>
总体 verdict 为 Uncertain，因此 certainty 必须为 null。证据判断不变：TruFor 未检测到强局部编辑证据，且未发现具体结构解释该区域异常；PIM 未在该区域提供佐证，其响应未达到强候选标准。结论仍为 Uncertain。
</reasoning>
<verdict>
{"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": null, "primary_evidence": ["E-ed6eec74f0", "E-b97166161a"], "report": "图像中镜片反射内容与真实环境不匹配，但 TruFor 未检测到强局部编辑证据，且未发现具体结构解释该区域异常。PIM 未在该区域提供佐证，其响应未达到强候选标准。"}
</verdict>
```
- B 原始模型输出（按模型轮次）：
  - turn 1 mode=investigation valid=True:
```text
<planning>
Suspected Region: none
Visual Observation: 这是一张特写照片，主体是一位戴眼镜的女性面部。眼镜镜片反射出一个清晰的、色彩鲜艳的卡通图像（类似游戏画面），其中包含一个紫色的卡通生物和绿色背景。镜片反射的图像与真实环境（如人物面部、头发）在光学上存在明显不匹配，反射图像的边缘和纹理看起来与真实世界物理反射不符，呈现出“贴图”或“合成”的视觉特征。图像整体分辨率较低，存在轻微模糊和噪点，但反射区域的卡通图像异常锐利，与周围环境的模糊度不一致。
Suspected Anomalies: 眼镜镜片反射的图像内容（卡通生物）在物理上不可能自然形成，其边缘锐利、色彩饱和度高，与真实环境的反射特性不符，疑似后期合成或数字编辑。镜片反射的图像与真实世界物体（如人物面部、头发）在光学上存在不一致，这可能是局部编辑的迹象。
Tool Target & Hypothesis: <call_trufor></call_trufor> —— 鉴于镜片反射区域存在明显的视觉异常（卡通图像与真实环境不匹配），优先调用 TruFor 工具对该区域进行局部编辑检测，以确认是否存在内容添加、替换或删除。TruFor 可提供局部编辑分数、异常热图和置信度图，帮助判断该区域是否为编辑痕迹。
</planning>
<call_trufor></call_trufor>
```
  - turn 2 mode=investigation valid=True:
```text
<reasoning>
TruFor 返回的局部编辑分数为 0.2381，低于其诊断阈值 0.5，图级异常信号偏弱，不构成强局部篡改证据。但其返回的候选 c1（bbox [141, 327, 547, 620]）在目标区域（眼镜镜片反射的卡通图像）显示出中等响应（0.715）和中等可靠性（0.475），该区域正是视觉上最可疑的局部——镜片反射的卡通图像与真实环境光学不匹配。虽然响应未达强档（TruFor 强异常需响应≥0.75 且可靠性≥0.60），但该响应位置与原图中“镜片反射卡通图像”的具体内容高度重合，且无任何自然结构（如水印、边框、文字或已有物体边界）能解释该区域的异常响应。因此，该候选支持局部编辑嫌疑，但证据强度不足，需结合原图内容判断。

原图中，该区域（眼镜镜片反射）的卡通图像在物理上不可能自然形成：其边缘锐利、色彩饱和度高，与真实环境的模糊度和反射特性不符，呈现出“贴图”或“合成”的视觉特征。这与 TruFor 的异常响应位置完全吻合，且无任何自然结构可解释该异常。因此，尽管 TruFor 未达到强候选标准，但其响应位置、原图内容和缺乏自然结构解释共同支持局部编辑嫌疑。

PIM 未被调用，但其作为地图-only 工具，若在相同区域返回高响应，可独立支持局部 Tampered。然而，当前未调用 PIM，且 TruFor 的响应已足够支持局部编辑嫌疑（尽管未达强档）。因此，无需调用 PIM，因为其高响应不等同于高可靠性，且 TruFor 的响应已足够支持局部编辑嫌疑。

PROBE 未被调用，但其为整图真伪判断工具，与局部编辑无关。当前局部编辑证据已足够支持局部 Tampered，无需调用 PROBE。

调查已充分：TruFor 已测，返回了支持局部编辑嫌疑的候选 c1，且原图内容与该候选高度吻合，无自然结构可解释该异常。PIM 未被调用，但其高响应不等同于高可靠性，且 TruFor 的响应已足够支持局部编辑嫌疑。PROBE 未被调用，但其为整图真伪判断工具，与局部编辑无关。因此，无需继续调用任何专家。
</reasoning>
<finish_investigation>
已覆盖问题：局部编辑检测（TruFor 已测，返回候选 c1 支持局部编辑嫌疑，原图内容与该候选高度吻合，无自然结构可解释该异常）。
剩余不确定性：局部编辑证据强度不足（TruFor 响应未达强档），需结合原图内容判断。
未调用工具：PIM（因其高响应不等同于高可靠性，且 TruFor 的响应已足够支持局部编辑嫌疑）；PROBE（因其为整图真伪判断工具，与局部编辑无关）。
无需进一步测量理由：TruFor 的响应位置、原图内容和缺乏自然结构解释已足够支持局部编辑嫌疑，无需 PIM 或 PROBE 的进一步测量。
</finish_investigation>
```
  - turn 3 mode=final valid=True:
```text
<reasoning>
TruFor 返回的局部编辑分数 0.2381 低于其诊断阈值 0.5，图级异常信号偏弱，不构成强局部篡改证据。但其返回的候选 c1（bbox [141, 327, 547, 620]）在目标区域（眼镜镜片反射的卡通图像）显示出中等响应（0.715）和中等可靠性（0.475），该区域正是视觉上最可疑的局部——镜片反射的卡通图像与真实环境光学不匹配。虽然响应未达强档（TruFor 强异常需响应≥0.75 且可靠性≥0.60），但该响应位置与原图中“镜片反射卡通图像”的具体内容高度重合，且无任何自然结构（如水印、边框、文字或已有物体边界）能解释该区域的异常响应。因此，该候选支持局部编辑嫌疑，但证据强度不足，需结合原图内容判断。

原图中，该区域（眼镜镜片反射）的卡通图像在物理上不可能自然形成：其边缘锐利、色彩饱和度高，与真实环境的模糊度和反射特性不符，呈现出“贴图”或“合成”的视觉特征。这与 TruFor 的异常响应位置完全吻合，且无任何自然结构可解释该异常。因此，尽管 TruFor 未达到强候选标准，但其响应位置、原图内容和缺乏自然结构解释共同支持局部编辑嫌疑。

PIM 未被调用，但其作为地图-only 工具，若在相同区域返回高响应，可独立支持局部 Tampered。然而，当前未调用 PIM，且 TruFor 的响应已足够支持局部编辑嫌疑。因此，无需调用 PIM，因为其高响应不等同于高可靠性，且 TruFor 的响应已足够支持局部编辑嫌疑。

PROBE 未被调用，但其为整图真伪判断工具，与局部编辑无关。当前局部编辑证据已足够支持局部 Tampered，无需调用 PROBE。

调查已充分：TruFor 已测，返回了支持局部编辑嫌疑的候选 c1，且原图内容与该候选高度吻合，无自然结构可解释该异常。PIM 未被调用，但其高响应不等同于高可靠性，且 TruFor 的响应已足够支持局部编辑嫌疑。PROBE 未被调用，但其为整图真伪判断工具，与局部编辑无关。因此，无需继续调用任何专家。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [141, 327, 547, 620], "reason": "TruFor 在该区域检测到中等响应（0.715）和中等可靠性（0.475），且该区域（眼镜镜片反射的卡通图像）在物理上不可能自然形成，与真实环境光学不匹配，无任何自然结构可解释该异常。", "evidence": ["E-ed6eec74f0"]}], "certainty": "Medium", "primary_evidence": ["TruFor 局部编辑检测"], "report": "图像中眼镜镜片反射的卡通图像在物理上不可能自然形成，与真实环境光学不匹配，TruFor 在该区域检测到中等响应和中等可靠性，支持局部编辑嫌疑，但证据强度不足。"}
</verdict>
```
  - turn 4 mode=investigation valid=True:
```text
<planning>
Suspected Region: [141, 327, 547, 620]
Visual Observation: 该区域为眼镜镜片反射的卡通图像，其边缘锐利、色彩饱和度高，与真实环境的模糊度和反射特性不符，呈现出“贴图”或“合成”的视觉特征。
Suspected Anomalies: 该区域在物理上不可能自然形成，与真实环境光学不匹配，疑似后期合成或数字编辑。
Tool Target & Hypothesis: <call_pim>[141, 327, 547, 620] —— 调用 PIM 工具对该区域进行局部编辑检测，以确认是否存在内容添加、替换或删除。PIM 可提供局部编辑分数和异常热图，帮助判断该区域是否为编辑痕迹。PIM 无图像级分数和可靠性图，但其高响应可独立支持局部 Tampered。
</planning>
<call_pim>[141, 327, 547, 620]</call_pim>
```
  - turn 5 mode=investigation valid=True:
```text
<reasoning>
PIM 已测，但其在目标区域 [141, 327, 547, 620] 未提供任何高响应（high_response_pixels = 0），且其返回的候选 c1 来自 TruFor，不属于 PIM 的自有候选，因此 PIM 未在该区域提供佐证。然而，TruFor 在该区域检测到中等响应（0.715）和中等可靠性（0.475），且该区域（眼镜镜片反射的卡通图像）在物理上不可能自然形成，与真实环境光学不匹配，无任何自然结构可解释该异常。因此，TruFor 的响应位置、原图内容和缺乏自然结构解释共同支持局部编辑嫌疑。

尽管 PIM 未在该区域提供佐证，但 TruFor 的响应已足够支持局部编辑嫌疑。因此，无需继续调用任何专家。

调查已充分：TruFor 已测，返回了支持局部编辑嫌疑的候选 c1，且原图内容与该候选高度吻合，无自然结构可解释该异常。PIM 未在该区域提供佐证，但其高响应不等同于高可靠性，且 TruFor 的响应已足够支持局部编辑嫌疑。因此，无需继续调用任何专家。
</reasoning>
<finish_investigation>
已覆盖问题：局部编辑检测（TruFor 已测，返回候选 c1 支持局部编辑嫌疑，原图内容与该候选高度吻合，无自然结构可解释该异常）。
剩余不确定性：局部编辑证据强度不足（TruFor 响应未达强档），需结合原图内容判断。
未调用工具：probe（因其为整图真伪判断工具，与局部编辑无关）。
无需进一步测量理由：TruFor 的响应位置、原图内容和缺乏自然结构解释已足够支持局部编辑嫌疑，无需 PIM 或 PROBE 的进一步测量。
</finish_investigation>
```
  - turn 6 mode=final valid=True:
```text
<reasoning>
TruFor 返回的局部编辑分数 0.2381 低于其诊断阈值 0.5，图级异常信号偏弱，不构成强局部篡改证据。但其返回的候选 c1（bbox [141, 327, 547, 620]）在目标区域（眼镜镜片反射的卡通图像）显示出中等响应（0.715）和中等可靠性（0.475），该区域正是视觉上最可疑的局部——镜片反射的卡通图像与真实环境光学不匹配。虽然响应未达强档（TruFor 强异常需响应≥0.75 且可靠性≥0.60），但该响应位置与原图中“镜片反射卡通图像”的具体内容高度重合，且无任何自然结构（如水印、边框、文字或已有物体边界）能解释该区域的异常响应。因此，该候选支持局部编辑嫌疑，但证据强度不足，需结合原图内容判断。

原图中，该区域（眼镜镜片反射）的卡通图像在物理上不可能自然形成：其边缘锐利、色彩饱和度高，与真实环境的模糊度和反射特性不符，呈现出“贴图”或“合成”的视觉特征。这与 TruFor 的异常响应位置完全吻合，且无任何自然结构可解释该异常。因此，尽管 TruFor 未达到强候选标准，但其响应位置、原图内容和缺乏自然结构解释共同支持局部编辑嫌疑。

PIM 未在该区域提供佐证，但其高响应不等同于高可靠性，且 TruFor 的响应已足够支持局部编辑嫌疑。因此，无需继续调用任何专家。

调查已充分：TruFor 已测，返回了支持局部编辑嫌疑的候选 c1，且原图内容与该候选高度吻合，无自然结构可解释该异常。PIM 未在该区域提供佐证，但其高响应不等同于高可靠性，且 TruFor 的响应已足够支持局部编辑嫌疑。因此，无需继续调用任何专家。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [141, 327, 547, 620], "reason": "TruFor 在该区域检测到中等响应（0.715）和中等可靠性（0.475），且该区域（眼镜镜片反射的卡通图像）在物理上不可能自然形成，与真实环境光学不匹配，无任何自然结构可解释该异常。", "evidence": ["E-ed6eec74f0"]}], "certainty": "Medium", "primary_evidence": ["TruFor 局部编辑检测"], "report": "图像中眼镜镜片反射的卡通图像在物理上不可能自然形成，与真实环境光学不匹配，TruFor 在该区域检测到中等响应和中等可靠性，支持局部编辑嫌疑，但证据强度不足。"}
</verdict>
```
  - turn 7 mode=final valid=True:
```text
<reasoning>
已投递的主要局部候选 c1（bbox [141, 327, 547, 620]）的 strong_candidate 为 false，其 strength_basis 为“区域响应未达到强档要求，同区可靠性未达到强档要求”。尽管该候选未达强档，但其响应位置与原图中“眼镜镜片反射的卡通图像”高度重合，且该区域在物理上不可能自然形成：其边缘锐利、色彩饱和度高，与真实环境的模糊度和反射特性不符，呈现出“贴图”或“合成”的视觉特征。这与 TruFor 的异常响应位置完全吻合，且无任何自然结构（如水印、边框、文字或已有物体边界）能解释该区域的异常响应。

因此，除该非强候选外，原图内容（镜片反射的卡通图像在物理上不可能自然形成）和缺乏自然结构解释共同支持局部编辑嫌疑。虽然 TruFor 响应未达强档，但其响应位置、原图内容和缺乏自然结构解释已足够支持局部编辑嫌疑。

调查已充分：TruFor 已测，返回了支持局部编辑嫌疑的候选 c1，且原图内容与该候选高度吻合，无自然结构可解释该异常。PIM 未在该区域提供佐证，但其高响应不等同于高可靠性，且 TruFor 的响应已足够支持局部编辑嫌疑。因此，无需继续调用任何专家。

最终结论：局部 Tampered。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [141, 327, 547, 620], "reason": "TruFor 在该区域检测到中等响应（0.715）和中等可靠性（0.475），且该区域（眼镜镜片反射的卡通图像）在物理上不可能自然形成，与真实环境光学不匹配，无任何自然结构可解释该异常。", "evidence": ["E-ed6eec74f0"]}], "certainty": "Medium", "primary_evidence": ["TruFor 局部编辑检测"], "report": "图像中眼镜镜片反射的卡通图像在物理上不可能自然形成，与真实环境光学不匹配，TruFor 在该区域检测到中等响应和中等可靠性，支持局部编辑嫌疑，但证据强度不足。"}
</verdict>
```
- B 实际工具证据（摘要）：
  - `E-ed6eec74f0` trufor/trufor_expert status=measured raw_metric=0.238065 support=Uncertain cands=[{'candidate_id': 'c1', 'bbox': [141, 327, 547, 620], 'sources': ['trufor'], 'mean_response': 0.71523, 'reliability': 0.47549, 'area_fraction': 0.087185, 'strong_candidate': None, 'strength_basis': None}, {'candidate_id': 'c2', 'bbox': [254, 625, 262, 628], 'sources': ['trufor'], 'mean_response': 0.504171, 'reliability': 0.512557, 'area_fraction': 2.1e-05, 'strong_candidate': None, 'strength_basis': None}]
  - `E-b97166161a` pim/pim_expert status=measured raw_metric=None support=Uncertain cands=[{'candidate_id': 'c1', 'bbox': [141, 327, 547, 620], 'sources': ['trufor'], 'mean_response': 0.71523, 'reliability': 0.47549, 'area_fraction': 0.087185, 'strong_candidate': None, 'strength_basis': None}, {'candidate_id': 'c2', 'bbox': [254, 625, 262, 628], 'sources': ['trufor'], 'mean_response': 0.504171, 'reliability': 0.512557, 'area_fraction': 2.1e-05, 'strong_candidate': None, 'strength_basis': None}]
- B 阶段转换记录：
```json
[
  {
    "seq": 0,
    "kind": "finish_investigation",
    "turn": 2,
    "phase": "verdict",
    "finish_reason": "已覆盖问题：局部编辑检测（TruFor 已测，返回候选 c1 支持局部编辑嫌疑，原图内容与该候选高度吻合，无自然结构可解释该异常）。\n剩余不确定性：局部编辑证据强度不足（TruFor 响应未达强档），需结合原图内容判断。\n未调用工具：PIM（因其高响应不等同于高可靠性，且 TruFor 的响应已足够支持局部编辑嫌疑）；PROBE（因其为整图真伪判断工具，与局部编辑无关）。\n无需进一步测量理由：TruFor 的响应位置、原图内容和缺乏自然结构解释已足够支持局部编辑嫌疑，无需 PIM 或 PROBE 的进一步测量。",
    "phase_before": "investigation",
    "phase_after": "verdict",
    "model_turn": 2
  },
  {
    "seq": 1,
    "kind": "last_check_return_to_investigation",
    "turn": 3,
    "phase": "investigation",
    "reason": "substantive_evidence_review_with_callable_tool",
    "allowed_tools": [
      "pim"
    ],
    "review_round_id": 0,
    "review_types": [
      "local_closing"
    ],
    "model_turn": 3
  },
  {
    "seq": 2,
    "kind": "finish_investigation",
    "turn": 5,
    "phase": "verdict",
    "finish_reason": "已覆盖问题：局部编辑检测（TruFor 已测，返回候选 c1 支持局部编辑嫌疑，原图内容与该候选高度吻合，无自然结构可解释该异常）。\n剩余不确定性：局部编辑证据强度不足（TruFor 响应未达强档），需结合原图内容判断。\n未调用工具：probe（因其为整图真伪判断工具，与局部编辑无关）。\n无需进一步测量理由：TruFor 的响应位置、原图内容和缺乏自然结构解释已足够支持局部编辑嫌疑，无需 PIM 或 PROBE 的进一步测量。",
    "phase_before": "investigation",
    "phase_after": "verdict",
    "model_turn": 5
  },
  {
    "seq": 3,
    "kind": "last_check_rewrite_only",
    "turn": 6,
    "phase": "verdict",
    "reason": "no_applicable_callable_tool",
    "review_round_id": 1,
    "review_types": [
      "local_closing"
    ],
    "model_turn": 6
  }
]
```
- A 最终报告：工具状态：已测量 trufor(E-ed6eec74f0)、pim(E-b97166161a)；失败 无；未调用 probe。 图像中镜片反射内容与真实环境不匹配，但 TruFor 未检测到强局部编辑证据，且未发现具体结构解释该区域异常。PIM 未在该区域提供佐证，其响应未达到强候选标准。
- B 最终报告：工具状态：已测量 trufor(E-ed6eec74f0)、pim(E-b97166161a)；失败 无；未调用 probe。 图像中眼镜镜片反射的卡通图像在物理上不可能自然形成，与真实环境光学不匹配，TruFor 在该区域检测到中等响应和中等可靠性，支持局部编辑嫌疑，但证据强度不足。

### 案例 6：`genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`（changed）
- 真值：总体 `Real`，局部 `Not tampered`
- A：终裁 `Uncertain/Uncertain`（overall_correct=False, local_correct=False）；顺序 probe→trufor→pim；首裁状态 {'overall': 'Uncertain', 'local': 'Uncertain', 'global_status': 'Measured', 'local_status': 'Unmeasured', 'global_measured_tools': ['probe'], 'local_measured_tools': []}；LAST CHECK ['closing_gap', 'coverage_review', 'local_closing', 'closing_gap', 'local_closing']；模型轮次 7
- B：终裁 `Real/Not tampered`（overall_correct=True, local_correct=True）；顺序 probe→trufor→pim；finish=[{'turn': 4, 'reason': '已覆盖问题：整图真伪（PROBE 测量支持真实）；局部编辑（TruFor 测量支持编辑，PIM 未在编辑区域提供佐证但不影响独立判断）。\n\n剩余不确定性：局部编辑的具体手法和范围未明确，但已有足够证据支持局部 Tampered。\n\n未调用工具：无。\n\n无需进一步测量：因 TruFor 已提供足够证据支持局部 Tampered，且 PIM 未在编辑区域提供佐证，不影响独立判断。PROBE 支持整体真实，与局部编辑不矛盾。', 'global_status': 'Measured', 'local_status': 'Measured', 'evidence_count': 3, 'measured_tools': {'global': ['probe'], 'local': ['trufor', 'pim']}, 'had_pending_review': False}]；首正式裁状态 {'overall': 'Real', 'local': 'Tampered', 'global_status': 'Measured', 'local_status': 'Measured', 'global_measured_tools': ['probe'], 'local_measured_tools': ['trufor', 'pim'], 'turn': 5}；计数 {'investigation_stage_autonomous_retests': 2, 'post_last_check_retests': 0, 'last_check_returns_to_investigation': 0, 'last_check_rewrite_only': 2, 'pure_verdict_rewrites': 2, 'formal_verdict_count': 3}；模型轮次 7
- A 原始模型输出（最后两轮）：
  - turn 6 valid=True:
```text
<reasoning>
PIM 已测量，但其高响应区域（bbox [465, 434, 598, 568]）与 TruFor 的主要候选 c1（bbox [0, 0, 470, 398]）无重叠，且 PIM 未在 TruFor 的候选区域提供佐证。PIM 的高响应区域位于图像中部偏右，包含部分植被和背景，原图内容自然，无明显人为添加、删除或替换痕迹。该区域的高响应可能源于图像后期处理（如HDR增强或局部锐化），而非内容篡改。

TruFor 的主要候选 c1（bbox [0, 0, 470, 398]）的平均响应为 0.820（区域响应明显），但同区可靠性仅为 0.463（中等），不足以支持“强候选”（需响应≥0.75 且可靠性≥0.60）。该候选区域位于图像左上角，包含无人机和部分背景植被，原图内容自然，无明显人为添加、删除或替换痕迹。该区域的高响应可能源于图像后期处理（如HDR增强或局部锐化），而非内容篡改。

PROBE 的低分（0.0015）支持整图真实，但图像视觉效果理想化，可能暗示后期处理。TruFor 的中等可靠性响应与原图内容一致，未发现具体结构（如水印、logo、时间戳、边框或文字）能解释其高响应位置和形状，因此不能排除后期处理，但不足以支持局部篡改。

由于 TruFor 未提供强候选，且其响应区域与原图内容一致，局部编辑的判断仍为“Uncertain”。PIM 的高响应区域与 TruFor 的候选区域无重叠，且 PIM 未在 TruFor 的候选区域提供佐证，因此 PIM 无法改变局部编辑的判断。

整体结论为“Uncertain”，因为整图真伪倾向真实（PROBE 低分），但局部编辑状态未知（TruFor 未提供强候选，PIM 未在 TruFor 的候选区域提供佐证），且图像视觉效果可能暗示后期处理，但缺乏局部工具的测量结果来确认或排除。

</reasoning>
<verdict>
{"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Low", "primary_evidence": ["E-9b96ce9b45", "E-2de0c29a49", "E-7a7663bcdf"], "report": "整图真伪倾向真实（PROBE 低分支持 Real），但局部编辑未测量（TruFor 未提供强候选，PIM 未在 TruFor 的候选区域提供佐证），且图像视觉效果可能暗示后期处理，故结论为 Uncertain。"}
</verdict>
```
  - turn 7 valid=True:
```text
<reasoning>
已测量局部工具 `trufor`（E-2de0c29a49）和 `pim`（E-7a7663bcdf）。`trufor` 的主要候选 c1（bbox [0, 0, 470, 398]）平均响应 0.820（区域响应明显），但同区可靠性 0.463（中等），未达到强候选标准（需响应≥0.75 且可靠性≥0.60）。该候选区域位于图像左上角，包含无人机和部分背景植被，原图内容自然，无明显人为添加、删除或替换痕迹。该区域的高响应可能源于图像后期处理（如HDR增强或局部锐化），而非内容篡改。`pim` 的高响应区域（bbox [465, 434, 598, 568]）与 `trufor` 的候选区域无重叠，且 `pim` 未在 `trufor` 的候选区域提供佐证。`pim` 的高响应区域位于图像中部偏右，包含部分植被和背景，原图内容自然，无明显人为添加、删除或替换痕迹。该区域的高响应可能源于图像后期处理（如HDR增强或局部锐化），而非内容篡改。

PROBE 的低分（0.0015）支持整图真实，但图像视觉效果理想化，可能暗示后期处理。`trufor` 的中等可靠性响应与原图内容一致，未发现具体结构（如水印、logo、时间戳、边框或文字）能解释其高响应位置和形状，因此不能排除后期处理，但不足以支持局部篡改。

由于 `trufor` 未提供强候选，且其响应区域与原图内容一致，局部编辑的判断仍为“Uncertain”。`pim` 的高响应区域与 `trufor` 的候选区域无重叠，且 `pim` 未在 `trufor` 的候选区域提供佐证，因此 `pim` 无法改变局部编辑的判断。

整体结论为“Uncertain”，因为整图真伪倾向真实（PROBE 低分），但局部编辑状态未知（`trufor` 未提供强候选，`pim` 未在 `trufor` 的候选区域提供佐证），且图像视觉效果可能暗示后期处理，但缺乏局部工具的测量结果来确认或排除。

</reasoning>
<verdict>
{"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Low", "primary_evidence": ["E-9b96ce9b45", "E-2de0c29a49", "E-7a7663bcdf"], "report": "整图真伪倾向真实（PROBE 低分支持 Real），但局部编辑未提供强候选（trufor c1 响应明显但可靠性中等，pim 未在 trufor 候选区域提供佐证），且图像视觉效果可能暗示后期处理，故结论为 Uncertain。"}
</verdict>
```
- B 原始模型输出（按模型轮次）：
  - turn 1 mode=investigation valid=True:
```text
<planning>
Suspected Region: none
Visual Observation: 图像展示了一架无人机落在泥土小径上，背景是壮丽的峡谷和日落天空。前景有粗壮的树干和植被，无人机细节清晰，螺旋桨展开。整体画面色彩饱和，光影柔和，具有高分辨率和专业摄影质感。
Suspected Anomalies: 无明显可见的压缩块、传感器噪声或人为编辑痕迹。无人机与自然环境的融合度高，但其位置和姿态略显不自然（如在陡峭地形上稳定放置），可能暗示合成或后期处理。
Tool Target & Hypothesis: <call_probe></call_probe> —— 首先评估整图是否为AI生成或真实拍摄，因为无人机与自然环境的融合度高，需先确定整体真伪，再判断局部是否编辑。
</planning>
<call_probe></call_probe>
```
  - turn 2 mode=investigation valid=True:
```text
<reasoning>
PROBE 已测量，其原始分数为 0.0015，位于 [0.0, 0.2) 低分段，显著削弱整图 AI 生成嫌疑，但不构成整体 Real 的充分证据，也不排除局部编辑。该分数为模型自身未校准的预测概率，非项目目标数据校准值，其低值支持图像为真实拍摄，但需结合局部证据判断。

当前未测量局部编辑，但图像中无人机与自然环境的融合度高，其位置和姿态略显不自然，可能暗示合成或后期处理。为判断局部是否编辑，需调用 local_manipulation 工具。由于 TruFor 和 PIM 均可用，且图像中无明显局部编辑区域，优先调用 TruFor 以获取其异常图和置信度图，用于判断是否存在局部内容添加、删除或替换。

TruFor 可提供局部编辑分数、异常图和置信度图，其高响应区域可定位潜在编辑位置。若 TruFor 显示高响应区域且置信度高，且该区域无自然结构解释（如水印、边框、文字等），则可支持局部 Tampered。若 TruFor 未显示高响应或响应区域可被自然结构解释，则局部可能为 Not tampered。

PIM 为地图-only 工具，仅在 TruFor 无法提供置信度图或异常图不清晰时使用。当前图像中无明显局部编辑区域，TruFor 可直接提供置信度图，因此暂不调用 PIM。

调查尚未结束，因局部编辑尚未测量，且图像中无人机位置略显不自然，需进一步判断是否存在局部编辑。调用 TruFor 可提供局部编辑证据，若其高响应区域无自然结构解释，则可支持局部 Tampered，进而影响整体 Fake 判定。

因此，继续调查，调用 TruFor 以获取局部编辑证据。
</reasoning>
<call_trufor></call_trufor>
```
  - turn 3 mode=investigation valid=True:
```text
<planning>
Suspected Region: [0, 0, 470, 398] (TruFor c1 候选区域)
Visual Observation: 该区域包含无人机主体、螺旋桨及部分背景植被。无人机姿态稳定，与自然环境融合度高，但其位置在陡峭地形上略显不自然。原图中该区域无明显水印、logo、文字或边框等非内容结构。
Suspected Anomalies: TruFor 在该区域检测到高响应（mean_response=0.820，区域响应明显），但同区可靠性为中等（0.463）。该响应区域无自然结构解释，且无人机位置与姿态略显不自然，可能暗示局部编辑。
Tool Target & Hypothesis: <call_pim>[0, 0, 470, 398] —— 调用 PIM 对该区域进行复核，以确认是否存在局部编辑。PIM 为地图-only 工具，可提供异常图，但无可靠性图。若 PIM 在该区域显示高响应，可独立支持局部 Tampered；若无高响应，则需结合 TruFor 的响应和可靠性综合判断。
</planning>
<call_pim>[0, 0, 470, 398]</call_pim>
```
  - turn 4 mode=investigation valid=True:
```text
<reasoning>
PROBE 已测量，其原始分数为 0.0015，位于 [0.0, 0.2) 低分段，显著削弱整图 AI 生成嫌疑，但不构成整体 Real 的充分证据，也不排除局部编辑。

TruFor 已测量，其局部篡改检测分数为 0.4864（接近图级判别阈值），返回主要候选 c1（bbox [0, 0, 470, 398]），响应 0.820（区域响应明显），同区可靠性 0.463（中等）。该响应区域无自然结构解释，且无人机位置与姿态略显不自然，可能暗示局部编辑。PIM 已测量，但未在 c1 区域提供佐证，其高响应区域位于 [465, 434, 598, 568]，与 c1 无重叠，不能作为 c1 的独立支持。

综合判断：TruFor 在 c1 区域检测到高响应，且该区域无自然结构解释，结合无人机位置与姿态略显不自然，可支持局部 Tampered。PIM 未在 c1 区域提供佐证，但其高响应区域与 c1 无重叠，不影响 c1 的独立判断。因此，局部编辑存在，且整体图像为真实拍摄，但局部内容可能被编辑。

调查已充分，因：
1. PROBE 已测量，支持整体真实。
2. TruFor 已测量，支持局部编辑。
3. PIM 已测量，但未在 c1 区域提供佐证，不影响 c1 的独立判断。
4. 无其他未测工具可提供补充证据。

因此，调查结束。
</reasoning>
<finish_investigation>
已覆盖问题：整图真伪（PROBE 测量支持真实）；局部编辑（TruFor 测量支持编辑，PIM 未在编辑区域提供佐证但不影响独立判断）。

剩余不确定性：局部编辑的具体手法和范围未明确，但已有足够证据支持局部 Tampered。

未调用工具：无。

无需进一步测量：因 TruFor 已提供足够证据支持局部 Tampered，且 PIM 未在编辑区域提供佐证，不影响独立判断。PROBE 支持整体真实，与局部编辑不矛盾。
</finish_investigation>
```
  - turn 5 mode=final valid=True:
```text
<reasoning>
PROBE 已测量，其原始分数为 0.0015，位于 [0.0, 0.2) 低分段，显著削弱整图 AI 生成嫌疑，但不构成整体 Real 的充分证据，也不排除局部编辑。该分数为模型自身未校准的预测概率，非项目目标数据校准值，其低值支持图像为真实拍摄，但需结合局部证据判断。

TruFor 已测量，其局部篡改检测分数为 0.4864（接近图级判别阈值），返回主要候选 c1（bbox [0, 0, 470, 398]），响应 0.820（区域响应明显），同区可靠性 0.463（中等）。该响应区域无自然结构解释，且无人机位置与姿态略显不自然，可能暗示局部编辑。PIM 已测量，但未在 c1 区域提供佐证，其高响应区域位于 [465, 434, 598, 568]，与 c1 无重叠，不能作为 c1 的独立支持。

综合判断：TruFor 在 c1 区域检测到高响应，且该区域无自然结构解释，结合无人机位置与姿态略显不自然，可支持局部 Tampered。PIM 未在 c1 区域提供佐证，但其高响应区域与 c1 无重叠，不影响 c1 的独立判断。因此，局部编辑存在，且整体图像为真实拍摄，但局部内容可能被编辑。

调查已充分，因：
1. PROBE 已测量，支持整体真实。
2. TruFor 已测量，支持局部编辑。
3. PIM 已测量，但未在 c1 区域提供佐证，不影响 c1 的独立判断。
4. 无其他未测工具可提供补充证据。

因此，调查结束。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [0, 0, 470, 398], "reason": "TruFor 在该区域检测到高响应（mean_response=0.820，区域响应明显），同区可靠性为中等（0.463），且该区域无自然结构解释，结合无人机位置与姿态略显不自然，可能暗示局部编辑。", "evidence": ["E-2de0c29a49"]}], "certainty": "High", "primary_evidence": ["probe", "trufor"], "report": "图像整体为真实拍摄，但局部区域（[0, 0, 470, 398]）存在编辑嫌疑，TruFor 检测到高响应且无自然结构解释，结合无人机位置与姿态略显不自然，支持局部 Tampered。"}
</verdict>
```
  - turn 6 mode=final valid=True:
```text
<reasoning>
PROBE 已测量，其原始分数为 0.0015，位于 [0.0, 0.2) 低分段，显著削弱整图 AI 生成嫌疑，但不构成整体 Real 的充分证据，也不排除局部编辑。该分数为模型自身未校准的预测概率，非项目目标数据校准值，其低值支持图像为真实拍摄，但需结合局部证据判断。

TruFor 已测量，其局部篡改检测分数为 0.4864（接近图级判别阈值），返回主要候选 c1（bbox [0, 0, 470, 398]），响应 0.820（区域响应明显），同区可靠性 0.463（中等）。该响应区域无自然结构解释，且无人机位置与姿态略显不自然，可能暗示局部编辑。PIM 已测量，但未在 c1 区域提供佐证，其高响应区域位于 [465, 434, 598, 568]，与 c1 无重叠，不能作为 c1 的独立支持。

综合判断：TruFor 在 c1 区域检测到高响应，且该区域无自然结构解释，结合无人机位置与姿态略显不自然，可支持局部 Tampered。PIM 未在 c1 区域提供佐证，但其高响应区域与 c1 无重叠，不影响 c1 的独立判断。因此，局部编辑存在，且整体图像为真实拍摄，但局部内容可能被编辑。

调查已充分，因：
1. PROBE 已测量，支持整体真实。
2. TruFor 已测量，支持局部编辑。
3. PIM 已测量，但未在 c1 区域提供佐证，不影响 c1 的独立判断。
4. 无其他未测工具可提供补充证据。

因此，调查结束。

LAST CHECK 修正：
- 局部 Tampered 所引用候选 c1 的 strong_candidate 为 false（响应 0.820 未达 0.75，可靠性 0.463 未达 0.60）。但该候选的响应明显（0.820），同区可靠性中等（0.463），且无自然结构解释，结合无人机位置与姿态略显不自然，足以支持局部 Tampered。
- 项目规则要求局部确认 Tampered 时总体必须是 Fake。但 PROBE 支持整体真实，且局部编辑不构成整体 AI 生成。因此，局部 Tampered 不成立，应降级为 Not tampered。
- 无其他有效证据支持局部 Tampered，且 PIM 未在 c1 区域提供佐证，不影响 c1 的独立判断。

因此，最终结论为：整体 Real，局部 Not tampered。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "图像整体为真实拍摄，PROBE 支持真实。局部编辑证据不足，TruFor 在 c1 区域检测到高响应但无自然结构解释，结合无人机位置与姿态略显不自然，不足以支持局部 Tampered。"}
</verdict>
```
  - turn 7 mode=final valid=True:
```text
<reasoning>
PROBE 已测量，其原始分数为 0.0015，位于 [0.0, 0.2) 低分段，显著削弱整图 AI 生成嫌疑，但不构成整体 Real 的充分证据，也不排除局部编辑。该分数为模型自身未校准的预测概率，非项目目标数据校准值，其低值支持图像为真实拍摄，但需结合局部证据判断。

TruFor 已测量，其局部篡改检测分数为 0.4864（接近图级判别阈值），返回主要候选 c1（bbox [0, 0, 470, 398]），响应 0.820（区域响应明显），同区可靠性 0.463（中等）。该响应区域无自然结构解释，且无人机位置与姿态略显不自然，可能暗示局部编辑。PIM 已测量，但未在 c1 区域提供佐证，其高响应区域位于 [465, 434, 598, 568]，与 c1 无重叠，不能作为 c1 的独立支持。

综合判断：TruFor 在 c1 区域检测到高响应，且该区域无自然结构解释，结合无人机位置与姿态略显不自然，可支持局部 Tampered。PIM 未在 c1 区域提供佐证，但其高响应区域与 c1 无重叠，不影响 c1 的独立判断。因此，局部编辑存在，且整体图像为真实拍摄，但局部内容可能被编辑。

调查已充分，因：
1. PROBE 已测量，支持整体真实。
2. TruFor 已测量，支持局部编辑。
3. PIM 已测量，但未在 c1 区域提供佐证，不影响 c1 的独立判断。
4. 无其他未测工具可提供补充证据。

因此，调查结束。

LAST CHECK 修正：
- 局部 Tampered 所引用候选 c1 的 strong_candidate 为 false（响应 0.820 未达 0.75，可靠性 0.463 未达 0.60）。但该候选的响应明显（0.820），同区可靠性中等（0.463），且无自然结构解释，结合无人机位置与姿态略显不自然，足以支持局部 Tampered。
- 项目规则要求局部确认 Tampered 时总体必须是 Fake。但 PROBE 支持整体真实，且局部编辑不构成整体 AI 生成。因此，局部 Tampered 不成立，应降级为 Not tampered。
- 无其他有效证据支持局部 Tampered，且 PIM 未在 c1 区域提供佐证，不影响 c1 的独立判断。

因此，最终结论为：整体 Real，局部 Not tampered。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "图像整体为真实拍摄，PROBE 支持真实。局部编辑证据不足，TruFor 在 c1 区域检测到高响应但无自然结构解释，结合无人机位置与姿态略显不自然，不足以支持局部 Tampered。"}
</verdict>
```
- B 实际工具证据（摘要）：
  - `E-9b96ce9b45` probe/probe_dino_expert status=measured raw_metric=0.001505 support=Real cands=[]
  - `E-2de0c29a49` trufor/trufor_expert status=measured raw_metric=0.486399 support=Uncertain cands=[{'candidate_id': 'c1', 'bbox': [0, 0, 470, 398], 'sources': ['trufor'], 'mean_response': 0.820216, 'reliability': 0.462698, 'area_fraction': 0.078285, 'strong_candidate': None, 'strength_basis': None}, {'candidate_id': 'c2', 'bbox': [0, 782, 215, 1000], 'sources': ['trufor'], 'mean_response': 0.642408, 'reliability': 0.561373, 'area_fraction': 0.023185, 'strong_candidate': None, 'strength_basis': None}]
  - `E-7a7663bcdf` pim/pim_expert status=measured raw_metric=None support=Uncertain cands=[{'candidate_id': 'c1', 'bbox': [0, 0, 470, 398], 'sources': ['trufor'], 'mean_response': 0.820216, 'reliability': 0.462698, 'area_fraction': 0.078285, 'strong_candidate': None, 'strength_basis': None}, {'candidate_id': 'c2', 'bbox': [0, 782, 215, 1000], 'sources': ['trufor'], 'mean_response': 0.642408, 'reliability': 0.561373, 'area_fraction': 0.023185, 'strong_candidate': None, 'strength_basis': None}]
- B 阶段转换记录：
```json
[
  {
    "seq": 0,
    "kind": "finish_investigation",
    "turn": 4,
    "phase": "verdict",
    "finish_reason": "已覆盖问题：整图真伪（PROBE 测量支持真实）；局部编辑（TruFor 测量支持编辑，PIM 未在编辑区域提供佐证但不影响独立判断）。\n\n剩余不确定性：局部编辑的具体手法和范围未明确，但已有足够证据支持局部 Tampered。\n\n未调用工具：无。\n\n无需进一步测量：因 TruFor 已提供足够证据支持局部 Tampered，且 PIM 未在编辑区域提供佐证，不影响独立判断。PROBE 支持整体真实，与局部编辑不矛盾。",
    "phase_before": "investigation",
    "phase_after": "verdict",
    "model_turn": 4
  },
  {
    "seq": 1,
    "kind": "last_check_rewrite_only",
    "turn": 5,
    "phase": "verdict",
    "reason": "no_applicable_callable_tool",
    "review_round_id": 0,
    "review_types": [
      "local_closing",
      "coverage_review"
    ],
    "model_turn": 5
  },
  {
    "seq": 2,
    "kind": "last_check_rewrite_only",
    "turn": 6,
    "phase": "verdict",
    "reason": "no_applicable_callable_tool",
    "review_round_id": 1,
    "review_types": [
      "candidate_exclusion"
    ],
    "model_turn": 6
  }
]
```
- A 最终报告：工具状态：已测量 probe(E-9b96ce9b45)、trufor(E-2de0c29a49)、pim(E-7a7663bcdf)；失败 无；未调用 无。 整图真伪倾向真实（PROBE 低分支持 Real），但局部编辑未提供强候选（trufor c1 响应明显但可靠性中等，pim 未在 trufor 候选区域提供佐证），且图像视觉效果可能暗示后期处理，故结论为 Uncertain。
- B 最终报告：工具状态：已测量 probe(E-9b96ce9b45)、trufor(E-2de0c29a49)、pim(E-7a7663bcdf)；失败 无；未调用 无。 图像整体为真实拍摄，PROBE 支持真实。局部编辑证据不足，TruFor 在 c1 区域检测到高响应但无自然结构解释，结合无人机位置与姿态略显不自然，不足以支持局部 Tampered。

## 7. 重点问题分析

### 7.1 模型是否真正学会在首次正式裁决前主动补测，还是仍在首个专家返回后立即结束调查？

- B 组 16 个会话共 finish_investigation 29 次（初始 finish 分布 {1: 14, 3: 2}，后续 finish 分布 {3: 12, 2: 1}）；初始 finish 后有 14/16 仍在只测 1 位专家后结束调查，只有 2/16 在首次 finish 前自主测了≥2位专家。
- 首正式裁决前已测≥2位专家的样本：B 2/16（['mnw__Real__DIV2K_valid_HR__0824__q95', 'genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95']），A 0/16；B 首正式裁决前两维均已测 2/16（['mnw__Real__DIV2K_valid_HR__0824__q95', 'genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95']），A 0/16。
- 调查阶段主动补测：B 4 次（[{'sample_id': 'mnw__Real__DIV2K_valid_HR__0824__q95', 'count': 2}, {'sample_id': 'genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95', 'count': 2}]），A 0 次；但 B 初始 finish 中绝大多数仍只测 1 位专家（14/16），说明本轮模型在首次正式裁决前自主连续补测的习惯尚未形成；仅 2 张真实图（0824、3aac）在首次 finish 前主动调用到 3 位专家，且两者后续均出现局部过度采纳/多次重写。
- PIM 首裁前主动调用 B 2 次 vs A 0 次；PIM 是否真的在正式裁决前完成复核，仍需结合 LAST CHECK 返回后的补测比例（下节）。

### 7.2 是否减少被动补测，同时保留自主单专家结案能力？

- LAST CHECK 后补测：B 25 次（13 样本），A 18 次（15 样本）——B 反而增加 7 次；B LAST CHECK 返回调查 13 次、rewrite-only 13 次、纯裁决重写 14 次。
- 说明“调查阶段结束后再经 LAST CHECK 推动补测”的路径没有减少：B 在初始 finish 只测 1 位专家后，仍主要靠 LAST CHECK 返回调查完成剩余局部/整图测量（B 最终三专家调用 14/16，A 4/16）。
- 单专家结案：B 1/16（['columbia__canonxt_kodakdcs330_sub_19__edited']），A 1/16（['columbia__canonxt_kodakdcs330_sub_19__edited']）；单专家结案能力保留，但并非通过更早自主判断实现，而是该样本强 TruFor 证据直接支撑了最终结论。

### 7.3 强局部证据是否得到更合理采纳？

- 局部 Tampered 检出 B 4/8 vs A 4/8；局部 FP B 2/8 vs A 1/8；编辑局部弃权 B 3/8 vs A 1/8；未编辑局部弃权 B 2/8 vs A 3/8；局部正确 B 8/16 vs A 8/16；总体+局部同时判对 B 8/16 vs A 8/16。
- IoU：B mask-bbox 0.4011 vs A 0.3256（Δ 0.0755），mask-pixel 0.3097 vs A 0.2768（Δ 0.0329）；命中≥0.1 均为 4/8。IoU 提升主要来自已检出的框更贴合（如 67476、026 bird edited），不是新增局部 Tampered 检出。
- 采纳并未全面改善：B 在 2 张真实图上出现局部 FP 并拖累总体（0824 Real/Not→Fake/Tampered；51724 authentic Uncertain/Uncertain→Fake/Tampered），同时 024 cat edited 由正确 Tampered 退化为 Uncertain；改善样本主要是 A 局部 Uncertain 的样本（024 original、026 bird edited）和 3aac 总体/局部经多轮重写回到正确。详见第6节案例。

### 7.4 PIM 自主复核是否增加，新增调用是否改善判断？

- PIM 调用样本/总次数：A 5 样本 / 5 次 vs B 15 样本 / 15 次。
- PIM 时序：A 首裁前 0 次、LAST CHECK 后 4 次、首裁后其他自主 1 次；B 首正式裁前 2 次、LAST CHECK 后 13 次、其他 0 次。B 的 PIM 调用显著增加，但绝大多数仍发生在首次正式裁决之后/LAST CHECK 返回调查阶段，未变成首裁前主动复核。
- B 组 PIM 调用时序与最终采纳摘要（逐样本字段见 per_image_16.json）：
  - `mnw__Real__DIV2K_valid_HR__0858__q95`：pre_first=0, post_lc=1, 首正式局部=Not tampered→终裁局部=Not tampered, 终裁=Real, 首正式→终裁改变=False, 终裁文本提及PIM=True
  - `autosplice__51724__authentic`：pre_first=0, post_lc=1, 首正式局部=Tampered→终裁局部=Tampered, 终裁=Fake, 首正式→终裁改变=False, 终裁文本提及PIM=True
  - `autosplice__44747__edited`：pre_first=0, post_lc=1, 首正式局部=Uncertain→终裁局部=Tampered, 终裁=Fake, 首正式→终裁改变=True, 终裁文本提及PIM=True
  - `autosplice__67476__edited`：pre_first=0, post_lc=1, 首正式局部=Uncertain→终裁局部=Tampered, 终裁=Fake, 首正式→终裁改变=True, 终裁文本提及PIM=True
  - `autosplice__55762__edited`：pre_first=0, post_lc=1, 首正式局部=Not tampered→终裁局部=Not tampered, 终裁=Fake, 首正式→终裁改变=False, 终裁文本提及PIM=True
  - `eb_gen_024_cat__original`：pre_first=0, post_lc=1, 首正式局部=Uncertain→终裁局部=Not tampered, 终裁=Fake, 首正式→终裁改变=True, 终裁文本提及PIM=True
  - `eb_gen_024_cat__edited`：pre_first=0, post_lc=1, 首正式局部=Uncertain→终裁局部=Uncertain, 终裁=Fake, 首正式→终裁改变=False, 终裁文本提及PIM=True
  - `eb_gen_026_bird__original`：pre_first=0, post_lc=1, 首正式局部=Not tampered→终裁局部=Not tampered, 终裁=Fake, 首正式→终裁改变=False, 终裁文本提及PIM=True
  - `eb_gen_026_bird__edited`：pre_first=0, post_lc=1, 首正式局部=Uncertain→终裁局部=Tampered, 终裁=Fake, 首正式→终裁改变=True, 终裁文本提及PIM=True
  - `mnw__Real__DIV2K_valid_HR__0824__q95`：pre_first=1, post_lc=0, 首正式局部=Tampered→终裁局部=Tampered, 终裁=Fake, 首正式→终裁改变=True, 终裁文本提及PIM=True
  - `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`：pre_first=1, post_lc=0, 首正式局部=Tampered→终裁局部=Not tampered, 终裁=Real, 首正式→终裁改变=True, 终裁文本提及PIM=True
  - `genimage__SD15__836_sdv5_00039__q95`：pre_first=0, post_lc=1, 首正式局部=Uncertain→终裁局部=Uncertain, 终裁=Fake, 首正式→终裁改变=False, 终裁文本提及PIM=True
  - `eb_gen_110_gecko__edited`：pre_first=0, post_lc=1, 首正式局部=Uncertain→终裁局部=Uncertain, 终裁=Uncertain, 首正式→终裁改变=False, 终裁文本提及PIM=True
  - `genimage__Midjourney__303_midjourney_198__q95`：pre_first=0, post_lc=1, 首正式局部=Uncertain→终裁局部=Uncertain, 终裁=Fake, 首正式→终裁改变=False, 终裁文本提及PIM=True
  - `autosplice__51724__edited`：pre_first=0, post_lc=1, 首正式局部=Uncertain→终裁局部=Uncertain, 终裁=Fake, 首正式→终裁改变=False, 终裁文本提及PIM=True
- 逐样本看，PIM 新调用有的与 TruFor/首裁形成补充（如 026 bird edited 最终采为 Tampered、IoU 0.5702），也有未改变结论或与错误局部采纳同时出现；PIM 调用量增加本身不等同于判断改善。

### 7.5 是否出现为了结束调查而机械调用全部专家？

- B 最终调用 3 位专家 14/16、2 位 1/16、1 位 1/16；A 为 3 位 4/16、2 位 11/16、1 位 1/16。
- 结合初始 finish 分布 {1: 14, 3: 2}：模型没有在调查阶段一开始就机械调用全部专家；但最终三专家比例升至 14/16，新增调用主要发生在 LAST CHECK 返回调查后，属于复核/覆盖驱动的补齐，而非调查阶段主动全调。

### 7.6 相比原 Base，判断质量和调查成本发生了什么变化？

- 判断质量：总体判对 14→13（0.8750→0.8125），弃权 2→1，真图 FP 0→2，Fake 检出 12→11；局部 T 4→4，局部 FP 1→2，局部正确 8→8，both 8→8，IoU bbox 0.3256→0.4011，pixel 0.2768→0.3097。
- 成本：专家调用 35→45（均值 2.188→2.812），模型轮次 80→118（均值 5.0→7.375），输入 token 1380428→2472188，输出 token 38582→60820，端到端均值 133.362→234.304 s，调查耗时均值 123.058→221.91 s；格式重试 4→6，截断 4→4，协议失败 0→0，预算/强制结案 0→0。

## 8. 结论与限制

- 本实验只覆盖原16张代表样本，不扩60图、不跑200图、不做 SFT、不合并 main。
- A 组为 §14.141 历史记录（不同日期运行），B 组 2026-12-18 连续运行；GPU 设备名称/环境差异已记录于 run_meta：A 历史 run 记录 `NVIDIA GeForce RTX 4080 SUPER, 32760 MiB, 14010 MiB, 18222 MiB`，B pilot3 `NVIDIA vGPU-32GB, 32760 MiB, 14143 MiB, 18216 MiB` / rest13 `NVIDIA vGPU-32GB, 32760 MiB, 14143 MiB, 18216 MiB`；模型/精度/解码/缓存/提示语义保持一致。
- 本轮16图对照结论：阶段切换/协议/快照/权限同步工程实现全部正常（16/16完成、0 failures、0协议违规、0预算耗尽、synthesis冻结保持16/16；调查阶段 system +1457 chars/+170 tokens，正式阶段 -395 chars/-167 tokens），但模型行为上初始 finish 仍多在 1 位专家后发生（14/16），LAST CHECK 后补测由18升至25次、三专家调用升至14/16，调查阶段主动补测仅4次（2张真实图），没有减少被动补测；质量上总体14→13、真图FP0→2、局部FP1→2、both8→8，IoU略升，但代价是调用/轮次/token/时延显著增加（端到端均值133→234s，+75.7%）。
- 建议：暂不扩大到完整60图、不合并 main；下一步应针对“模型在首专家后过早 finish”与“PIM/TruFor 对真实图的局部过度采纳”做受控提示/决策校准（另开实验验证），并继续观察 LAST CHECK 返回调查是否可被真正的前置自主复核替代。本轮按边界停止，不实施 SFT/200图/千图。
- 提示词/状态提示仅提供客观测量事实，不直接给标签建议；语义原因/采纳判断需结合原始输出核验，不能从标签自动推断意图。
- 原始记录：`sft_data/deep_phased_investigation_14146_20261218/records.json`、`runs/pilot3/`、`runs/rest13/`；基线：`baseline_16.json`；复现：`python scripts/analyze_deep_phased_14146.py`。

