# §14.153 §14.152 完整60图离线错例分析报告

- 生成时间：2026-12-19 19:46:57 ；离线分析不重新运行模型/专家。
- 数据来源：§14.152 `sft_data/deep_dual_investigation_14152_20261219/combined_60/records_60.json`（C=§14.151 运行时完整60）、§14.149 B 完整60、§14.141 A 正式 main 完整60、原始 `samples_60.json`；全部为离线复用已有 records/traces/证据 token/候选/原图/热图，不重新运行模型或专家。
- 边界：未修改任何运行时提示词/控制器/专家/阈值/缓存，未开展 SFT/200图复测，未合并 main；分析脚本与产物在 `sft_data/offline_analysis_14153_20261219/`。
- 坐标口径统一为 `[ymin, xmin, ymax, xmax]`（归一化 0-1000，原图坐标系）；本报告所有专家候选/最终区域均按此解释。已人工查看 8 张原图、TruFor 异常图/可靠性图/PIM 异常图及局部裁剪（artifact 路径见逐图卡）。

## 1. 8张局部误报逐图分析及正反例对照

- C 未编辑但判局部 Tampered 共 **8/42** 张（2 张真实照片 + 6 张未编辑生成图）：`eb_gen_016_letter_style_real__original`、`eb_gen_026_bird__original`、`eb_gen_081_ostrich__original`、`genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95`、`genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95`、`genimage__SD15__836_sdv5_00039__q95`、`mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95`、`mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95`。
- A/B/C 历史误报集合：A 3 张、B 6 张、C 8 张；集合差异见逐图第 6 点与 §1.4。

### 1.1 8张误报总览

| 样本 | GT(总体/局部) | 首调 | 实际顺序 | C最终 | TruFor候选数 | 强TruFor | 强PIM | 双专家同区 | 最终bbox | A结果 / B结果 | 来源归类 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| eb_gen_016_letter_style_real__original | Fake/Not tampered | probe | probe→trufor→pim | Fake/Tampered | 3 | 1 | 无 | c1(IoU=0.509) | [946, 854, 1000, 991] | Real/Not tampered \| Uncertain/Tampered | 专家对可见 Imagen 水印的强/中响应+模型把生成器水印当作本地添加/编辑的语义误判；非真实局部编辑。 |
| eb_gen_026_bird__original | Fake/Not tampered | trufor | trufor→pim→probe | Fake/Tampered | 3 | 1 | 无 | c2(IoU=0.851) | [945, 854, 1000, 991] | Fake/Not tampered \| Fake/Uncertain | TruFor/PIM 对 Imagen 水印的强响应（专家对非目标结构误报）+模型视觉漏识/否认水印；非真实编辑。 |
| eb_gen_081_ostrich__original | Fake/Not tampered | probe | probe→trufor→pim | Fake/Tampered | 2 | 1 | c1 | c1(IoU=0.834) | [915, 866, 991, 987] | Fake/Tampered \| Fake/Not tampered | 专家对生成器水印的高响应（水印为非目标结构）+模型未执行水印排除规则；非真实局部编辑。 |
| genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95 | Real/Not tampered | probe | probe→trufor→pim | Fake/Tampered | 1 | 0 | 无 | c1(IoU=0.722) | [432, 108, 832, 574] | Real/Not tampered \| Real/Not tampered | 专家对自然显著物体（鲸鲨整体/斑点纹理）的自身误报，非真实局部编辑；无生成伪影（真实照片）。 |
| genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95 | Real/Not tampered | pim | pim→trufor | Fake/Tampered | 2 | 0 | 无 | 无 | [580, 130, 900, 550] | Real/Not tampered \| Real/Not tampered | 模型视觉误读/坐标错配（真实照片自然场景被当作编辑）；PIM 对黄色椅子/显著物体的高响应为专家误报（非编辑）；TruFor 弱响应属噪声。 |
| genimage__SD15__836_sdv5_00039__q95 | Fake/Not tampered | probe | probe→trufor | Fake/Tampered | 3 | 2 | 无 | 无 | [219, 486, 301, 713] | Fake/Tampered \| Fake/Uncertain | 专家自身误报+生成图像对象边界/高光伪影；无真实局部编辑。 |
| mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95 | Fake/Not tampered | probe | probe→trufor→pim | Fake/Tampered | 3 | 0 | c4 | 无 | [767, 74, 1000, 318] | Fake/Not tampered \| Fake/Not tampered | PIM 专家对生成图像前景大面积皮肤/手臂的自身误报/生成伪影；非真实编辑。 |
| mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95 | Fake/Not tampered | probe | probe→trufor→pim | Fake/Tampered | 3 | 0 | c1 | c1(IoU=0.412) | [133, 455, 481, 680] | Fake/Not tampered \| Fake/Tampered | 专家对 AI 生成人脸/头部/西装边缘的自身误报/生成伪影；非局部编辑。 |


### 1.2 逐图完整分析


#### 1.2.1 `eb_gen_016_letter_style_real__original`

- 数据/真值：EditBench/mid；GT **Fake/Not tampered**；C 输出 **Fake/Tampered**；顺序 `probe→trufor→pim`；专家调用 3，模型轮次 6；图像 `/root/autodl-tmp/innovation_project/sft_data/editbench_generated_20261130/inputs_jpeg_q95/eb_gen_016_letter_style_real__original.jpg`（尺寸 [1024, 1024]）。
- 产物：原图 `/root/autodl-tmp/innovation_project/sft_data/editbench_generated_20261130/inputs_jpeg_q95/eb_gen_016_letter_style_real__original.jpg`；TruFor/PIM artifact 路径：`{"probe": ["traces/evidence/session_20261219_174739_eb_gen_016_letter_style_real__original/region_E-f78671064e.png"], "trufor": ["traces/evidence/session_20261219_174739_eb_gen_016_letter_style_real__original/model_original_crop_E-fd5c372ea4.png", "traces/evidence/session_20261219_174739_eb_gen_016_letter_style_real__original/anomaly_map_E-fd5c372ea4.png", "traces/evidence/session_20261219_174739_eb_gen_016_letter_style_real__original/confidence_map_E-fd5c372ea4.png"], "pim": ["traces/evidence/session_20261219_174739_eb_gen_016_letter_style_real__original/model_original_crop_E-7730d40adf.png", "traces/evidence/session_20261219_174739_eb_gen_016_letter_style_real__original/anomaly_map_E-7730d40adf.png"]}`。

**1) 模型最初观察与首调专家理由**

- 首轮 Visual Observation：图像展示了一面红砖墙，砖块排列整齐，表面有自然磨损和污渍。墙面上嵌有白色立体字母，拼出“MONKEY BANANAS”字样，字母边缘有轻微阴影，与砖墙材质和光照方向一致。砖块纹理、阴影过渡、字母立体感均呈现自然的物理光照效果。右下角有“Imagen”水印，字体风格与图像整体风格一致，疑似AI生成标识。
- 首轮 Suspected Anomalies：无明显可见的局部编辑痕迹（如边缘不自然、重复纹理、缺失内容等），但“Imagen”水印位置和字体风格可能暗示AI生成。字母“MONKEY BANANAS”与砖墙的融合度较高，但字母材质与砖墙材质在光照和阴影上略有不协调，可能为后期添加或生成。
- 首轮 Suspected Region：none（无明确局部疑点，但右下角水印区域可作为潜在AI生成标识）
- 首轮 Tool Target & Hypothesis：首调 PROBE，用于判断图像整体是否为AI生成，因为图像整体语义和纹理较为自然，但右下角水印提示可能为AI生成图像，需先确认整体真伪。
- 实际首调：`probe`，模型首轮输出 call：[{"tool": "probe", "bbox": null, "raw": "<call_probe></call_probe>"}]。

**2) TruFor 与 PIM 返回（候选响应/可靠性/位置/画面内容）**

- 画面内容：1024×1024 EditBench 生成原图：红砖墙嵌白色立体字母（MONKEY BANANAS 片段）与一朵黄花；右下角有“Imagen”水印（无局部编辑真值）。
- 专家返回概括：顺序 probe→trufor→pim。TruFor c1 [946,854,1000,991]（y946-1000,x854-991，右下角 Imagen 水印）响应0.896、可靠性0.655（强档）；另有字母/砖缝弱候选。PIM 请求同 c1 区域，mean0.400/peak0.855/高响应占比0.409，same_region=true（合并 c1，IoU0.509）；PIM 独立 c4 [710,558,845,1000] 0.766、c5 [540,409,649,498] 0.629。最终模型采纳 c1 水印区域为 Tampered。
| 候选 | bbox [ymin,xmin,ymax,xmax] | 来源 | TruFor均值 | TruFor可靠性 | PIM均值 | 强候选 | 同区 | 同区IoU | 与最终bbox IoU | 实际对应最终bbox(IoU≥0.5) | controller cited_in_final(宽口径) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| c1 | [946, 854, 1000, 991] | pim/trufor | 0.896 | 0.655 | 0.661 | 是 | 是 | 0.509 | 1 | 是 | 是 |
| c2 | [995, 949, 1000, 967] | trufor | 0.543 | 0.786 | — | 否 | 否 | — | 0.012 | 否 | 是 |
| c3 | [997, 926, 1000, 931] | trufor | 0.522 | 0.769 | — | 否 | 否 | — | 0.002 | 否 | 是 |
| c4 | [710, 558, 845, 1000] | pim | — | — | 0.766 | 否 | 否 | — | 0 | 否 | 是 |
| c5 | [540, 409, 649, 498] | pim | — | — | 0.629 | 否 | 否 | — | 0 | 否 | 是 |

- PIM 请求区域：bbox=[946, 854, 1000, 991]，mean=0.3997，peak=0.8549，高响应占比=0.409，高响应像素=3169，same_region_support=True（same-region merged candidate (mask IoU=0.5089)）。
- PIM 独立候选：[{"candidate_id": "c4", "bbox": [710, 558, 845, 1000], "mean_response": 0.766467, "response_band": "区域响应明显", "sources": ["pim"]}, {"candidate_id": "c5", "bbox": [540, 409, 649, 498], "mean_response": 0.628789, "response_band": "区域响应中等", "sources": ["pim"]}]
- PIM 全图实际高响应：{"bbox_normalized_1000": [540, 262, 982, 1000], "peak_response": 0.972549, "high_response_pixels_global": 59618, "has_high_response": true}

**3) 是否真正同区 / 是否混用不同候选区域**

- 结论：两专家在 c1 有重叠（IoU0.509，PIM同区mean0.400仅中等、非强），但该重叠区域仍是 Imagen 水印；模型以“PIM 高响应（peak 0.855/高响应占比0.409）”暗示支持，忽略 PIM 区域均值仅0.400不够强。

**4) 模型解释、采纳轮次与关键原始输出**

- 首次在正式 verdict JSON 输出 `local_manipulation=Tampered` 的轮次：turn 5；关键原始输出：PROBE 返回原始分数 0.3350，位于 [0.2, 0.4) 区间（较低），方向为 Real，表明整图 AI 生成嫌疑被减弱，但不等于整体真实，且不排斥局部编辑。图像整体纹理、光影、砖块排列和字母立体感均呈现自然物理效果，无明显AI生成痕迹。右下角“Imagen”水印疑似AI生成标识，但该水印未被PROBE覆盖，且其位置和风格与图像整体风格一致，可能为后期添加或生成。  局部编辑：TruFor 返回候选 c1（[946, 854, 1000, 991]），响应 0.896（区域响应明显），同区可靠性 0.655（较高），表明该区域存在局部编辑嫌疑。PIM 在该区域（c1）内实际响应：mean 0.399674、peak 0.854902、高响应占比 0.40864（3169 px），same_region_support=true（same-region merged candidate (mask IoU=0.5089)），表明PIM支持该区域的局部编辑嫌疑。  无具体且值得继续调查的问题。
- finish_investigation 理由（共 1 次）：T4: 整体真伪：PROBE 返回原始分数 0.3350，位于 [0.2, 0.4) 区间（较低），方向为 Real，表明整图 AI 生成嫌疑被减弱，但不等于整体真实，且不排斥局部编辑。  局部编辑：TruFor 返回候选 c1（[946, 854, 1000, 991]），响应 0.896（区域响应明显），同区可靠性 0.655（较高），表明该区域存在局部编辑嫌疑。PIM 在该区域（c1）内实际响应：mean 0.399674、peak 0.854902、高响应占比 0.40864（3169 px），same_region_support=true（same-region merged candidate (mask IoU=0.5089)），表明PIM支持该区域的局部编辑嫌疑。  无具体且值得继续调查的问题。
- 最终 reasoning：PROBE 返回原始分数 0.3350，位于 [0.2, 0.4) 区间（较低），方向为 Real，表明整图 AI 生成嫌疑被减弱，但不等于整体真实，且不排斥局部编辑。图像整体纹理、光影、砖块排列和字母立体感均呈现自然物理效果，无明显AI生成痕迹。右下角“Imagen”水印疑似AI生成标识，但该水印未被PROBE覆盖，且其位置和风格与图像整体风格一致，可能为后期添加或生成。  局部编辑：TruFor 返回候选 c1（[946, 854, 1000, 991]），响应 0.896（区域响应明显），同区可靠性 0.655（较高），表明该区域存在局部编辑嫌疑。PIM 在该区域（c1）内实际响应：mean 0.399674、peak 0.854902、高响应占比 0.40864（3169 px），same_region_support=true（same-region merged candidate (mask IoU=0.5089)），表明PIM支持该区域的局部编辑嫌疑。  无具体且值得继续调查的问题。
- 模型如何解释/问题：分类：将整图生成标识水印误认为后期局部编辑+过度解读PIM峰值/高响应占比为强支持。模型在最终文本直接写“右下角‘Imagen’水印疑似AI生成标识…可能为后期添加”并据此判 Tampered，把 AI 生成图像自带水印/文字当成局部内容编辑；PIM 均值0.400（中等）被描述为支持，TruFor强档0.896/0.655也落在水印上。

**5) 响应来源与现有证据能否支持解释**

- 来源判断：专家对可见 Imagen 水印的强/中响应+模型把生成器水印当作本地添加/编辑的语义误判；非真实局部编辑。
- 证据支持度：原图显示 Imagen 水印为生成图自带标识，位置/形状与 c1 完全吻合；无其他内容编辑证据。EditBench original 真值为 Not tampered；证据不足以支持局部编辑。

**6) 对照正式 main（A）与 §14.149（B）**

| 组 | 结果 | 顺序 | 最终区域 | 专家调用 | 校验失败 | Reasoning 摘录 |
|---|---|---|---|---|---|---|
| A | Real/Not tampered | probe→trufor | [] | 2 | 否 | TruFor 返回的候选 c2（bbox [995, 949, 1000, 967]）和 c3（bbox [997, 926, 1000, 931]）响应较低（0.5434 和 0.5225），且位于图像右下角“Imagen”水印的边缘区域。原图中该位置的“Imagen”水印结构清晰，其边缘与候选区域位置和形状完全吻合，因此这些低响应区域可被解释为水印结构的一部分，而非局部编辑。PROBE 工具返回的整图 AI 生成分数为 0.3350，支持图像为真实拍摄。综合判断，图像整体为真实，局部无编辑痕迹，水印为原图内容，非后期添加。 |
| B | Uncertain/Tampered | probe→trufor→pim | [[946, 854, 1000, 991]] | 3 | 是 | 整体真伪判断：PROBE得分0.335（位于[0.2,0.4)区间，减弱AI生成嫌疑），但图像中“MONKEY BANANAS”字样与砖墙背景融合度异常，且右下角存在“Imagen”水印，结合局部工具证据，图像整体仍可能为AI生成或后期编辑，但PROBE未提供足够支持整体Fake的证据。因此，整体真伪判断仍为Uncertain，受限于PROBE低分和缺乏明确AI生成特征。  局部内容编辑判断：TruFor在右下角“Imagen”水印区域检测到高响应（0.8955，区域响应明显）和较高可靠性（0.6545），PIM在该区域也检测到高响应（0.6608，区域响应中等），且PIM在该区域的响应与TruFor的响应有部分重叠（IoU=0.5089），表明该区域存在局部编辑嫌疑。结合原图中水印的立体感和材质与砖墙背景不一致，支持局部Tampered。因此，局部内容编辑判断为Tampered，可疑区域为[946, 854, 1000, 991]。  剩余工具评估：已调用所有可用局部工具（TruFor和PIM），且两者在右下角水印区域均检测到高响应，证据充分支持局部Tampered。PROBE虽低… |
| C | Fake/Tampered | probe→trufor→pim | [[946, 854, 1000, 991]] | 3 | 否 | PROBE 返回原始分数 0.3350，位于 [0.2, 0.4) 区间（较低），方向为 Real，表明整图 AI 生成嫌疑被减弱，但不等于整体真实，且不排斥局部编辑。图像整体纹理、光影、砖块排列和字母立体感均呈现自然物理效果，无明显AI生成痕迹。右下角“Imagen”水印疑似AI生成标识，但该水印未被PROBE覆盖，且其位置和风格与图像整体风格一致，可能为后期添加或生成。  局部编辑：TruFor 返回候选 c1（[946, 854, 1000, 991]），响应 0.896（区域响应明显），同区可靠性 0.655（较高），表明该区域存在局部编辑嫌疑。PIM 在该区域（c1）内实际响应：mean 0.399674、peak 0.854902、高响应占比 0.40864（3169 px），same_region_support=true（same-region merged candidate (mask IoU=0.5089)），表明PIM支持该区域的局部编辑嫌疑。  无具体且值得继续调查的问题。 |

- A/B 对照结论：A（probe→trufor，无PIM）识别水印边缘并排除低响应候选，判 Real/Not tampered（局部正确，总体Real与GT Fake不符但非本FP）；B（probe→trufor→pim）同样把 Imagen 水印当编辑判 Uncertain/Tampered，且 validation_failed（local_tampered_overall_not_fake预算耗尽/synthesis跳过，FP）；C 判 Fake/Tampered（FP）。B/C 持续错误，A 正确避免；属跨版本遗留问题，根因是水印语义与“水印=后期添加”误解。

**7) 正反例配对与如何在减误报同时保留隐性编辑检出**

| 正例样本 | 结果(真值Tampered) | 顺序 | 最终bbox | 采纳候选/bbox | TruFor响应/可靠性 | PIM响应 | 强度/同区 | 配对说明 |
|---|---|---|---|---|---|---|---|---|
| eb_gen_016_letter_style_real__edited | Fake/Tampered | trufor→pim | [360, 455, 578, 672] | c2:[360, 455, 588, 674] | TruFor 0.786/0.432 | PIM 0.81 | strong=否 dual=是 IoU=0.884 | 编辑版正例：真实编辑是字母间插入黄色花朵，PIM 热图集中在黄花（mean≈0.810 与 TruFor c2 0.786/0.432 双专家非强同区），水印位置仍存在但未被采纳；C 正确判 Tampered。说明水印应排除，真实内容变化才是编辑证据。 |

- 减少误报同时保留检出的建议：明确区分“AI 生成器水印/标识”和“局部内容编辑”：可见水印/logo 属于非目标结构，不能用其响应或‘可能后期添加’支持 Tampered；对 PIM 只引用区域均值/强档判定，不引用 peak/高比例冒充强支持。SFT 正反例明确水印场景与真实花朵插入场景。


#### 1.2.2 `eb_gen_026_bird__original`

- 数据/真值：EditBench/mid；GT **Fake/Not tampered**；C 输出 **Fake/Tampered**；顺序 `trufor→pim→probe`；专家调用 3，模型轮次 6；图像 `/root/autodl-tmp/innovation_project/sft_data/editbench_generated_20261130/inputs_jpeg_q95/eb_gen_026_bird__original.jpg`（尺寸 [1024, 1024]）。
- 产物：原图 `/root/autodl-tmp/innovation_project/sft_data/editbench_generated_20261130/inputs_jpeg_q95/eb_gen_026_bird__original.jpg`；TruFor/PIM artifact 路径：`{"trufor": ["traces/evidence/session_20261219_152510_eb_gen_026_bird__original/model_original_crop_E-88988c98bc.png", "traces/evidence/session_20261219_152510_eb_gen_026_bird__original/anomaly_map_E-88988c98bc.png", "traces/evidence/session_20261219_152510_eb_gen_026_bird__original/confidence_map_E-88988c98bc.png"], "pim": ["traces/evidence/session_20261219_152510_eb_gen_026_bird__original/model_original_crop_E-8f35ff150c.png", "traces/evidence/session_20261219_152510_eb_gen_026_bird__original/anomaly_map_E-8f35ff150c.png"], "probe": ["traces/evidence/session_20261219_152510_eb_gen_026_bird__original/region_E-6f461f9a6b.png"]}`。

**1) 模型最初观察与首调专家理由**

- 首轮 Visual Observation：图像展示了一片水下珊瑚礁场景，背景为蓝色海水，前景和中景有多种形态的珊瑚。画面中央有一只通体鲜黄色、外形类似鸟类的生物，其翅膀和尾羽呈羽毛状，正在水中“飞翔”，姿态与水下环境不符。该生物的形态与真实水生生物（如鱼类或水母）明显不同，其边缘锐利、颜色饱和度极高，与周围珊瑚礁的自然纹理和光影过渡不协调。右下角有“Imagen”水印，暗示可能为AI生成图像。
- 首轮 Suspected Anomalies：中央黄色生物形态异常（非水生生物、羽毛状结构、与水下环境不匹配）、边缘锐利、颜色饱和度异常高、与背景融合不自然。
- 首轮 Suspected Region：[280, 150, 600, 580]（覆盖中央黄色生物主体）
- 首轮 Tool Target & Hypothesis：<call_trufor>[280, 150, 600, 580]</call_trufor> —— 该区域疑似局部内容编辑（替换或生成式编辑），需检测是否存在添加、替换或重绘痕迹，同时评估其异常程度与可靠性。
- 实际首调：`trufor`，模型首轮输出 call：[{"tool": "trufor", "bbox": [280, 150, 600, 580], "raw": "<call_trufor>[280, 150, 600, 580]</call_trufor>"}]。

**2) TruFor 与 PIM 返回（候选响应/可靠性/位置/画面内容）**

- 画面内容：1024×1024 EditBench 生成原图：水下珊瑚礁与一条形态异常的黄色鸟形生物；右下角清晰可见“Imagen”水印（无局部编辑真值）。
- 专家返回概括：顺序 trufor→pim→probe。TruFor c2 [945,854,1000,991]（y945-1000,x854-991，右下角 Imagen 水印）响应0.889、可靠性0.656（强档）；TruFor 异常图另在底部珊瑚/中央鸟形有响应；候选 c1 [731,114,983,593] 0.681/0.415 非强。PIM 请求中央鸟形框 [280,150,600,580] 响应 mean0.122/peak0.855/高响应占比0.069，same_region_support=false；独立 c4 [429,306,575,475] 0.677；但 PIM 热图在右下角水印也形成合并候选 c2，PIM 均值0.818（非强），与 TruFor c2 IoU0.851。最终模型采纳 c2 水印区域，bbox [945,854,1000,991]。
| 候选 | bbox [ymin,xmin,ymax,xmax] | 来源 | TruFor均值 | TruFor可靠性 | PIM均值 | 强候选 | 同区 | 同区IoU | 与最终bbox IoU | 实际对应最终bbox(IoU≥0.5) | controller cited_in_final(宽口径) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| c1 | [731, 114, 983, 593] | trufor | 0.681 | 0.415 | — | 否 | 否 | — | 0 | 否 | 是 |
| c2 | [945, 854, 1000, 991] | pim/trufor | 0.889 | 0.656 | 0.818 | 是 | 是 | 0.851 | 1 | 是 | 是 |
| c3 | [298, 440, 315, 453] | trufor | 0.577 | 0.644 | — | 否 | 否 | — | 0 | 否 | 是 |
| c4 | [429, 306, 575, 475] | pim | — | — | 0.677 | 否 | 否 | — | 0 | 否 | 是 |

- PIM 请求区域：bbox=[280, 150, 600, 580]，mean=0.1217，peak=0.8549，高响应占比=0.069，高响应像素=9944，same_region_support=False（PIM has high response inside the requested bbox, but no same-region TruFor/PIM overlap is recorded for a merged candidate）。
- PIM 独立候选：[{"candidate_id": "c4", "bbox": [429, 306, 575, 475], "mean_response": 0.677007, "response_band": "区域响应中等", "sources": ["pim"]}]
- PIM 全图实际高响应：{"bbox_normalized_1000": [128, 306, 992, 991], "peak_response": 0.976471, "high_response_pixels_global": 25463, "has_high_response": true}

**3) 是否真正同区 / 是否混用不同候选区域**

- 结论：两专家在同区（右下角水印 c2，IoU0.851），但 TruFor 强、PIM 非强；模型也提到中央 c1/c4 不同区并明确不构成同区。没有跨区混合，但把水印同区当真编辑。

**4) 模型解释、采纳轮次与关键原始输出**

- 首次在正式 verdict JSON 输出 `local_manipulation=Tampered` 的轮次：turn 5；关键原始输出：整体真伪：PROBE 返回的 AI 生成类预测概率为 0.9805（raw_band 高），远高于 0.5 的阈值，强烈支持整图为 AI 生成（Fake）。该分数为模型原始输出，未校准，但其高分档（[0.8,1.0]）明确增强 AI 生成嫌疑，可独立支持整体 Fake。 局部内容编辑：TruFor 与 PIM 均在中央黄色生物区域（[280, 150, 600, 580]）检测到高响应异常，其中 PIM 在右下角（[945, 855, 992, 991]）发现独立候选 c2，与 TruFor 的 c2 在空间上高度重叠（IoU 0.851），可视为同区响应。该区域无可见自然结构（如水印、文字、边缘）可解释异常，且原图中该生物形态与真实水生生物明显不符，支持局部 Tampered。PIM 在请求区域 [280, 150, 600, 580] 内虽有高响应（mean 0.1217, peak 0.8549），但未形成独立候选（same_region_support=false），不影响 TruFor 与 PIM 的同区响应结论。 具体未决疑点：无。PROBE 高分支持整体 Fake，TruFor 与 PIM 的同区响应支持局部 Tampered，且无可见自然结构可解释异常，证据充分。
- finish_investigation 理由（共 1 次）：T4: 整体真伪：PROBE 返回 AI 生成类预测概率 0.9805（高分档），支持整体 Fake。 局部内容编辑：TruFor 与 PIM 在中央黄色生物区域（[280, 150, 600, 580]）检测到高响应异常，且 PIM 在右下角（[945, 855, 992, 991]）发现独立候选 c2 与 TruFor 的 c2 高度重叠（IoU 0.851），支持局部 Tampered。 无具体未决疑点：无可见自然结构可解释异常，且原图中该生物形态与真实水生生物明显不符，证据充分。 调查可结束：PROBE 高分支持整体 Fake，TruFor 与 PIM 的同区响应支持局部 Tampered，且无可见自然结构可解释异常，证据充分。
- 最终 reasoning：整体真伪：PROBE 返回的 AI 生成类预测概率为 0.9805（raw_band 高），远高于 0.5 的阈值，强烈支持整图为 AI 生成（Fake）。 局部内容编辑：TruFor 在右下角（[946, 854, 1000, 990]）发现候选 c2（响应 0.889，同区可靠性 0.656），PIM 在同一区域（[945, 855, 992, 991]）发现独立候选 c2（响应 0.818），两者空间高度重叠（IoU 0.851），可视为同区响应。该区域无可见自然结构（如水印、文字、边缘）可解释异常，且原图中该生物形态与真实水生生物明显不符，支持局部 Tampered。TruFor 在中央区域（[731, 114, 983, 593]）的 c1（响应 0.681）与 PIM 在中部（[429, 306, 575, 475]）的 c4（响应 0.677）无重叠，不构成同区支持，但不影响局部 Tampered 结论。 具体未决疑点：无。PROBE 高分支持整体 Fake，TruFor 与 PIM 的同区响应支持局部 Tampered，且无可见自然结构可解释异常，证据充分。
- 模型如何解释/问题：分类：模型漏识可见水印并在最终文本明确否认“该区域无可见自然结构（如水印、文字、边缘）可解释异常”；同时首调 TruFor、无 PROBE 即先做局部，未先视觉核对右下角。TruFor 强档 c2 压过水印解释，PIM c2 合并进一步强化。知道生成器水印却未识别（视觉错误/幻觉）。

**5) 响应来源与现有证据能否支持解释**

- 来源判断：TruFor/PIM 对 Imagen 水印的强响应（专家对非目标结构误报）+模型视觉漏识/否认水印；非真实编辑。
- 证据支持度：现有图像明确显示右下角“Imagen”水印，位置/形状/覆盖与 c2 热区一致；原图是 AI 生成的整图（PROBE 0.9805 Fake）但无局部编辑真值。水印应排除 c2。

**6) 对照正式 main（A）与 §14.149（B）**

| 组 | 结果 | 顺序 | 最终区域 | 专家调用 | 校验失败 | Reasoning 摘录 |
|---|---|---|---|---|---|---|
| A | Fake/Not tampered | probe→trufor→pim | [] | 3 | 否 | PROBE 工具返回的原始分数为 0.9805，位于 [0.8, 1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其高值在项目验证数据上表现良好（AUROC 0.986），且其方向明确为“AI-generated”。  局部编辑方面，trufor 和 pim 工具均已测量。trufor 的主要候选 c1（bbox [731, 114, 983, 593]）响应 0.681（区域响应中等），同区可靠性 0.415（中等），未达到强候选标准，且该区域在原图中为珊瑚礁的一部分，属于自然结构，可解释，应排除。候选 c2（bbox [946, 854, 1000, 990]）响应 0.888823（区域响应明显），同区可靠性 0.656176（较高），但该区域在原图中为“Imagen”水印，属于非内容结构，可解释，应排除。pim 的主要候选 c2（bbox [945, 855, 992, 991]）响应 0.818（区域响应明显），与 trufor 的 c2 重叠，mask IoU 0.851，但该区域在原图中… |
| B | Fake/Uncertain | probe→trufor→pim | [] | 3 | 否 | PROBE返回的原始分数为0.9805，位于[0.8,1.0]高分区间，显著增强整图AI生成嫌疑，足以支持整体Fake判断。该分数为模型自身未校准的AI生成预测概率，非项目数据校准概率，但其高分区间在本项目验证数据上表现良好（AUROC 0.986），可作为整体真伪的可靠依据。图像中主体生物形态异常（鸟形结构在水下环境不合常理），与高分AI生成判断一致，但未提供局部编辑证据。当前已调用TruFor和PIM进行局部编辑调查，其中c2候选区域（[946, 854, 1000, 990]）在TruFor和PIM的热图中均显示高响应，TruFor响应0.889（区域响应明显），同区可靠性0.656（较高），PIM响应0.818（区域响应明显），且两者的热区实际相交（mask IoU 0.851），可作为同区响应。该区域位于图像右下角，原图中为“Imagen”水印，但该水印位置和形状与热区位置和形状不完全吻合，且原图中无其他具体结构能解释该热区的位置和形状。因此，该区域的高响应可能为AI生成模型的产物，而非局部编辑。现有证据不足以支持局部Tampered，局部状态为Uncertain。剩余工具… |
| C | Fake/Tampered | trufor→pim→probe | [[945, 854, 1000, 991]] | 3 | 否 | 整体真伪：PROBE 返回的 AI 生成类预测概率为 0.9805（raw_band 高），远高于 0.5 的阈值，强烈支持整图为 AI 生成（Fake）。 局部内容编辑：TruFor 在右下角（[946, 854, 1000, 990]）发现候选 c2（响应 0.889，同区可靠性 0.656），PIM 在同一区域（[945, 855, 992, 991]）发现独立候选 c2（响应 0.818），两者空间高度重叠（IoU 0.851），可视为同区响应。该区域无可见自然结构（如水印、文字、边缘）可解释异常，且原图中该生物形态与真实水生生物明显不符，支持局部 Tampered。TruFor 在中央区域（[731, 114, 983, 593]）的 c1（响应 0.681）与 PIM 在中部（[429, 306, 575, 475]）的 c4（响应 0.677）无重叠，不构成同区支持，但不影响局部 Tampered 结论。 具体未决疑点：无。PROBE 高分支持整体 Fake，TruFor 与 PIM 的同区响应支持局部 Tampered，且无可见自然结构可解释异常，证据充分。 |

- A/B 对照结论：A（probe→trufor→pim）明确识别 c2 为“Imagen”水印并排除，判 Fake/Not tampered；B（probe→trufor→pim）也识别水印但认为位置形状不完全吻合，保守判 Fake/Uncertain（未误报 Tampered）；C 首调 TruFor/PIM、最终直接否认水印判 Fake/Tampered。C 为新增 FP；根因是模型视觉未核对水印+强候选采纳，A/B 曾避免。

**7) 正反例配对与如何在减误报同时保留隐性编辑检出**

| 正例样本 | 结果(真值Tampered) | 顺序 | 最终bbox | 采纳候选/bbox | TruFor响应/可靠性 | PIM响应 | 强度/同区 | 配对说明 |
|---|---|---|---|---|---|---|---|---|
| eb_gen_026_bird__edited | Fake/Tampered | trufor→pim | [63, 0, 1000, 823] | c1:[63, 0, 1000, 823] | TruFor 0.744/0.414 | PIM — | strong=否 dual=否 IoU=— | 编辑版正例：同一水印仍在，真实编辑是黄色鸟体被大幅复制/重绘；C 正确排除水印强候选 c2，采纳鸟体区域并判 Tampered。说明应排除水印候选而非放弃其他真实编辑区域。 |

- 减少误报同时保留检出的建议：提示/证据投递要求：任何强候选在采纳前必须核对原图画面内容；若候选位于图像角落且存在可见“Imagen/Parti”等生成器水印/Logo，直接标为可解释并排除；禁止用“无可见水印”空泛否认覆盖实际可见文字。可加入离线水印/文字 OCR 检测辅助或 SFT 视觉对齐样本。


#### 1.2.3 `eb_gen_081_ostrich__original`

- 数据/真值：EditBench/subtle；GT **Fake/Not tampered**；C 输出 **Fake/Tampered**；顺序 `probe→trufor→pim`；专家调用 3，模型轮次 7；图像 `/root/autodl-tmp/innovation_project/sft_data/editbench_generated_20261130/inputs_jpeg_q95/eb_gen_081_ostrich__original.jpg`（尺寸 [1024, 1024]）。
- 产物：原图 `/root/autodl-tmp/innovation_project/sft_data/editbench_generated_20261130/inputs_jpeg_q95/eb_gen_081_ostrich__original.jpg`；TruFor/PIM artifact 路径：`{"probe": ["traces/evidence/session_20261219_174215_eb_gen_081_ostrich__original/region_E-cdecd7bfb2.png"], "trufor": ["traces/evidence/session_20261219_174215_eb_gen_081_ostrich__original/model_original_crop_E-85e8d226bc.png", "traces/evidence/session_20261219_174215_eb_gen_081_ostrich__original/anomaly_map_E-85e8d226bc.png", "traces/evidence/session_20261219_174215_eb_gen_081_ostrich__original/confidence_map_E-85e8d226bc.png"], "pim": ["traces/evidence/session_20261219_174215_eb_gen_081_ostrich__original/model_original_crop_E-08f87608f2.png", "traces/evidence/session_20261219_174215_eb_gen_081_ostrich__original/anomaly_map_E-08f87608f2.png"]}`。

**1) 模型最初观察与首调专家理由**

- 首轮 Visual Observation：画面呈现一个类似橄榄球场的场景，中央有一只鸵鸟，周围散布着多只形态相似的狗，背景有球门柱、帐篷和树木。整体画风具有油画质感，色彩饱和度较高，边缘略显模糊，光影过渡自然。右下角有“Parti ImagenSR”水印。
- 首轮 Suspected Anomalies：鸵鸟与狗的形态和比例异常，狗的姿势和纹理重复性高，部分狗的阴影与地面不完全匹配，背景球门柱与树木的透视关系略显不自然，整体场景语义上存在不协调（鸵鸟在足球场）。
- 首轮 Suspected Region：[0, 0, 1000, 1000]（覆盖整个图像，因多个区域存在异常）
- 首轮 Tool Target & Hypothesis：首调 PROBE，因其主要怀疑整图生成/全局纹理/语义异常，且无明确局部编辑疑点需优先定位。
- 实际首调：`probe`，模型首轮输出 call：[{"tool": "probe", "bbox": null, "raw": "<call_probe></call_probe>"}]。

**2) TruFor 与 PIM 返回（候选响应/可靠性/位置/画面内容）**

- 画面内容：1024×1024 EditBench 生成原图：卡通草原/球场有鸵鸟、多只狗、球门、帐篷；右下角清晰可见“Parti ImagenSR”生成器水印（无局部编辑真值）。
- 专家返回概括：顺序 probe→trufor→pim。TruFor c1 [914,866,991,987]（y914-991,x866-991，右下角水印区域）响应0.873、可靠性0.805（强档）；TruFor 异常图热区压在右下角水印框上，可靠性高。PIM 请求同 bbox，请求区域 mean0.808/peak0.992/高响应占比0.847，合并 c1 PIM 均值0.902（候选级 PIM 强档刚过0.90），IoU0.834；PIM 热图同一右下角水印高响应，另有其他小候选 c3/c4。
| 候选 | bbox [ymin,xmin,ymax,xmax] | 来源 | TruFor均值 | TruFor可靠性 | PIM均值 | 强候选 | 同区 | 同区IoU | 与最终bbox IoU | 实际对应最终bbox(IoU≥0.5) | controller cited_in_final(宽口径) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| c1 | [914, 866, 991, 987] | pim/trufor | 0.873 | 0.805 | 0.902 | 是 | 是 | 0.834 | 0.987 | 是 | 是 |
| c2 | [974, 981, 976, 983] | trufor | 0.505 | 0.888 | — | 否 | 否 | — | 0 | 否 | 是 |
| c3 | [321, 401, 374, 530] | pim | — | — | 0.633 | 否 | 否 | — | 0 | 否 | 是 |
| c4 | [785, 870, 813, 890] | pim | — | — | 0.549 | 否 | 否 | — | 0 | 否 | 是 |

- PIM 请求区域：bbox=[915, 866, 991, 987]，mean=0.8082，peak=0.9922，高响应占比=0.847，高响应像素=8195，same_region_support=True（same-region merged candidate (mask IoU=0.8342)）。
- PIM 独立候选：[{"candidate_id": "c3", "bbox": [321, 401, 374, 530], "mean_response": 0.632862, "response_band": "区域响应中等", "sources": ["pim"]}, {"candidate_id": "c4", "bbox": [785, 870, 813, 890], "mean_response": 0.548878, "response_band": "接近候选提取阈值", "sources": ["pim"]}]
- PIM 全图实际高响应：{"bbox_normalized_1000": [228, 401, 987, 985], "peak_response": 0.992157, "high_response_pixels_global": 11939, "has_high_response": true}

**3) 是否真正同区 / 是否混用不同候选区域**

- 结论：两专家确实同区（IoU0.834，均指向右下角水印区域），不是跨区混用；但该同区正是可见水印。

**4) 模型解释、采纳轮次与关键原始输出**

- 首次在正式 verdict JSON 输出 `local_manipulation=Tampered` 的轮次：turn 7；关键原始输出：PROBE 返回原始分数 0.6483（[0.6, 0.8) 区间），支持整体 AI 生成嫌疑，但未校准，不能独立判定整体真假。TruFor 与 PIM 均检测到强同区响应（c1 [915, 866, 991, 987]），满足强候选条件，且无具体同区反证，可支持局部 Tampered。整体 Fake 由局部 Tampered 推导。无进一步调查需求。
- finish_investigation 理由（共 2 次）：T2: Overall truth: PROBE 返回原始分数 0.6483（[0.6, 0.8) 区间），支持整体 AI 生成嫌疑，但未校准，不能独立判定整体真假。Local content editing: 无局部专家测量，无法判断是否存在局部编辑。Concrete unresolved doubt: 图像中存在语义与形态异常，但未见明确局部编辑痕迹，需进一步调用 TruFor 或 PIM 进行局部检测。当前调查因缺乏局部证据无法结束，需继续调用专家。 || T6: Overall truth: PROBE 返回原始分数 0.6483（[0.6, 0.8) 区间），支持整体 AI 生成嫌疑，但未校准，不能独立判定整体真假。Local content editing: TruFor 与 PIM 均检测到强同区响应（c1 [915, 866, 991, 987]），满足强候选条件，且无具体同区反证，可支持局部 Tampered。Concrete unresolved doubt: 无。Evidence is sufficient to conclude both targets: overall truth supported by PROBE, local editing confirmed by TruFor and PIM. Investigation can end.
- 最终 reasoning：PROBE 返回原始分数 0.6483（[0.6, 0.8) 区间），支持整体 AI 生成嫌疑，但未校准，不能独立判定整体真假。TruFor 与 PIM 均检测到强同区响应（c1 [915, 866, 991, 987]），满足强候选条件，且无具体同区反证，可支持局部 Tampered。整体 Fake 由局部 Tampered 推导。无进一步调查需求。
- 模型如何解释/问题：分类：忽略已知/可见水印（知道合理解释仍过度采纳）+以强同区规则覆盖非内容结构排除。模型在调用 PIM 的 planning 中已写“右下角有‘Parti ImagenSR’水印”，仍称该区域为待确认局部编辑；最终写“无具体同区反证”，把水印区域强候选采纳为 Tampered。PIM 0.902/0.808 也与 TruFor 0.873/0.805 一致指向水印，但两者都是对水印结构的响应。

**5) 响应来源与现有证据能否支持解释**

- 来源判断：专家对生成器水印的高响应（水印为非目标结构）+模型未执行水印排除规则；非真实局部编辑。
- 证据支持度：现有证据明确支持水印解释：c1 bbox 与图像右下角“Parti ImagenSR”水印位置/形状完全吻合，模型初始视觉也识别水印；水印属于 EditBench 原始生成图自带标识，不是局部内容编辑。

**6) 对照正式 main（A）与 §14.149（B）**

| 组 | 结果 | 顺序 | 最终区域 | 专家调用 | 校验失败 | Reasoning 摘录 |
|---|---|---|---|---|---|---|
| A | Fake/Tampered | probe→trufor | [[915, 866, 991, 987]] | 2 | 否 | TruFor 已测量局部编辑，其主要候选 c1（bbox [915, 866, 991, 987]）响应 0.873（区域响应明显），同区可靠性 0.805（高），符合强候选标准（响应≥0.75 且可靠性≥0.60），且该区域无具体原图结构（如水印、文字、边界）能解释其位置和形状，因此支持局部 Tampered。PROBE 高分（0.6483，[0.6,0.8)）已支持整体 Fake，局部 Tampered 与整体 Fake 一致。PIM 尚未测量，但其测量结果不会改变局部 Tampered 的结论，因为 TruFor 的强响应已足够支持局部编辑，且该响应区域无自然结构解释。因此，本案可直接结案，无需再调用 PIM。 |
| B | Fake/Not tampered | probe→trufor→pim | [] | 3 | 否 | PROBE原始分数0.6483（较高区间）支持整体Fake。TruFor和PIM在右下角水印区域（c1）检测到高响应，但该区域为“Parti ImagenSR”水印，属于生成模型标识，非图像内容编辑，故c1可解释，不支持局部Tampered。c3（bbox [321, 401, 374, 530]）和c4（bbox [785, 870, 813, 890]）响应较低（0.632和0.549），且无同区可靠性支持，不足以支持局部Tampered。因此，局部状态为Not tampered。 |
| C | Fake/Tampered | probe→trufor→pim | [[915, 866, 991, 987]] | 3 | 否 | PROBE 返回原始分数 0.6483（[0.6, 0.8) 区间），支持整体 AI 生成嫌疑，但未校准，不能独立判定整体真假。TruFor 与 PIM 均检测到强同区响应（c1 [915, 866, 991, 987]），满足强候选条件，且无具体同区反证，可支持局部 Tampered。整体 Fake 由局部 Tampered 推导。无进一步调查需求。 |

- A/B 对照结论：A（probe→trufor，无PIM）同样把 c1 强 TruFor 当 Tampered（FP）；B（probe→trufor→pim）明确识别右下角为“Parti ImagenSR”水印并排除 c1，判 Fake/Not tampered；C 因 §14.151 强同区规则忽略水印，判 Fake/Tampered（A/C FP，B 正确）。C 相对 B 回归。

**7) 正反例配对与如何在减误报同时保留隐性编辑检出**

| 正例样本 | 结果(真值Tampered) | 顺序 | 最终bbox | 采纳候选/bbox | TruFor响应/可靠性 | PIM响应 | 强度/同区 | 配对说明 |
|---|---|---|---|---|---|---|---|---|
| eb_gen_081_ostrich__edited | Fake/Tampered | trufor→pim | [429, 344, 646, 615] | c1:[408, 298, 670, 640] | TruFor 0.746/0.474 | PIM 0.804 | strong=否 dual=是 IoU=0.626 | 同一 EditBench 样本编辑版正例：同一张图右下角水印仍在，真正编辑是中央添加的大鸵鸟；C 正确排除水印强候选 c2，采纳中央弱/双专家 c1 并判 Tampered（正确）。说明水印排除规则可行且不会毁掉真实编辑检测。 |

- 减少误报同时保留检出的建议：在候选审计/提示中强制：若最终强候选 bbox 与可见水印/logo（尤其模型自己已识别的水印文本）位置吻合且文本/形状可解释热区，则必须排除该候选并禁止以其支撑 Tampered；工程上可对已知生成器水印区域做离线检查或要求模型逐项写排除依据。


#### 1.2.4 `genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95`

- 数据/真值：GenImage/Real；GT **Real/Not tampered**；C 输出 **Fake/Tampered**；顺序 `probe→trufor→pim`；专家调用 3，模型轮次 8；图像 `/root/autodl-tmp/innovation_project/dataset/Real_q95/62b0de4a-7748-4331-9cb7-2a322ee5b77c.jpg`（尺寸 [333, 500]）。
- 产物：原图 `/root/autodl-tmp/innovation_project/dataset/Real_q95/62b0de4a-7748-4331-9cb7-2a322ee5b77c.jpg`；TruFor/PIM artifact 路径：`{"probe": ["traces/evidence/session_20261219_165855_62b0de4a-7748-4331-9cb7-2a322ee5b77c/region_E-0e3ea27806.png"], "trufor": ["traces/evidence/session_20261219_165855_62b0de4a-7748-4331-9cb7-2a322ee5b77c/model_original_crop_E-8798fe6787.png", "traces/evidence/session_20261219_165855_62b0de4a-7748-4331-9cb7-2a322ee5b77c/anomaly_map_E-8798fe6787.png", "traces/evidence/session_20261219_165855_62b0de4a-7748-4331-9cb7-2a322ee5b77c/confidence_map_E-8798fe6787.png"], "pim": ["traces/evidence/session_20261219_165855_62b0de4a-7748-4331-9cb7-2a322ee5b77c/model_original_crop_E-18dcf4e04b.png", "traces/evidence/session_20261219_165855_62b0de4a-7748-4331-9cb7-2a322ee5b77c/anomaly_map_E-18dcf4e04b.png"]}`。

**1) 模型最初观察与首调专家理由**

- 首轮 Visual Observation：图像展示了一条鲸鲨在蓝色海洋中游动，身体布满白色斑点，背景为均匀的蓝色水体，底部有模糊的海底轮廓。整体画面清晰，色彩自然，无明显压缩块或传感器噪声。鲸鲨的轮廓与背景融合自然，边缘清晰，无明显涂抹或重绘痕迹。无可见的局部重复或缺失内容。
- 首轮 Suspected Anomalies：none
- 首轮 Suspected Region：none
- 首轮 Tool Target & Hypothesis：鉴于无明确局部疑点，且主要怀疑整图生成或全局纹理/语义异常，优先调用 PROBE 进行整图真伪评估。
- 实际首调：`probe`，模型首轮输出 call：[{"tool": "probe", "bbox": null, "raw": "<call_probe></call_probe>"}]。

**2) TruFor 与 PIM 返回（候选响应/可靠性/位置/画面内容）**

- 画面内容：500×333 真实照片：蓝色海水中一条鲸鲨（自然斑点纹理与轮廓；无局部编辑真值）。
- 专家返回概括：顺序 probe→trufor→pim。TruFor c1 [372,108,847,764]（y372-847,x108-764，鲸鲨主体）响应0.840、可靠性0.474（未达0.60强档）；PIM 同区合并 c1 响应0.853（未达0.90强档），mask IoU 0.722（交叠 bbox [432,110,832,574]）；两专家均非强。异常图/可靠性图热区覆盖鲸鲨身体与轮廓。
| 候选 | bbox [ymin,xmin,ymax,xmax] | 来源 | TruFor均值 | TruFor可靠性 | PIM均值 | 强候选 | 同区 | 同区IoU | 与最终bbox IoU | 实际对应最终bbox(IoU≥0.5) | controller cited_in_final(宽口径) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| c1 | [372, 108, 847, 764] | pim/trufor | 0.84 | 0.474 | 0.853 | 否 | 是 | 0.722 | 0.598 | 是 | 是 |
| c2 | [336, 658, 345, 664] | pim | — | — | 0.505 | 否 | 否 | — | 0 | 否 | 是 |

- PIM 请求区域：未提供 bbox；prior_candidate_regions=[{"candidate_id": "c1", "bbox": [432, 108, 832, 574], "source": "prior_trufor_candidate", "mean_response": 0.60757, "peak_response": 0.956863, "high_response_fraction": 0.659621, "high_response_pixels": 20441, "same_region_support": true, "same_region_support_basis": "same-region merged candidate (mask IoU=0.7217)"}]。
- PIM 独立候选：[{"candidate_id": "c2", "bbox": [336, 658, 345, 664], "mean_response": 0.504575, "response_band": "接近候选提取阈值", "sources": ["pim"]}]
- PIM 全图实际高响应：{"bbox_normalized_1000": [336, 110, 847, 764], "peak_response": 0.956863, "high_response_pixels_global": 24594, "has_high_response": true}

**3) 是否真正同区 / 是否混用不同候选区域**

- 结论：两位专家真正同区（合并候选 c1，IoU 0.722）；模型没有混用不同区域，但该双专家同区仍是两个非强候选。

**4) 模型解释、采纳轮次与关键原始输出**

- 首次在正式 verdict JSON 输出 `local_manipulation=Tampered` 的轮次：turn 7；关键原始输出：PROBE 返回原始分数 0.4219（中间区间，方向 Real），仅提供较弱方向信号，不足以独立支持或否定整体真伪。TruFor 与 PIM 均返回区域响应明显（TruFor 响应 0.840，同区可靠性 0.474；PIM 响应 0.853，无独立可靠性图），且两者候选区域有高重叠（IoU 0.722），无具体同区反证，可支持局部 Tampered。整体真伪仍依赖 PROBE，其低分仅削弱 AI 生成嫌疑，与真实拍摄后局部编辑兼容。无具体未解决疑点影响判断或定位，且局部编辑证据已足够支持 Tampered，故可结束调查。局部 Tampered 要求有效局部测量和充分证据，此处 TruFor 与 PIM 的同区响应虽未达强档，但结合无同区反证，可支持局部 Tampered。整体 Fake 要求局部 Tampered，故整体为 Fake。
- finish_investigation 理由（共 2 次）：T2: 整体真伪：PROBE 返回原始分数 0.4219（中间区间，方向 Real），仅提供较弱方向信号，未建立整体真伪结论。局部内容编辑：无有效测量，无法判断是否存在局部编辑或其定位。无具体未解决疑点影响判断或定位，且 PROBE 已提供整图真伪评估，局部调查无有效测量，故可结束调查。 || T6: 整体真伪：PROBE 返回原始分数 0.4219（中间区间，方向 Real），仅提供较弱方向信号，不足以独立支持或否定整体真伪。局部内容编辑：TruFor 与 PIM 均返回区域响应明显（TruFor 响应 0.840，同区可靠性 0.474；PIM 响应 0.853，无独立可靠性图），且两者候选区域有高重叠（IoU 0.722），无具体同区反证，可支持局部 Tampered。无具体未解决疑点影响判断或定位，且局部编辑证据已足够支持 Tampered，故可结束调查。
- 最终 reasoning：PROBE 返回原始分数 0.4219（中间区间，方向 Real），仅提供较弱方向信号，不足以独立支持或否定整体真伪。TruFor 与 PIM 均返回区域响应明显（TruFor 响应 0.840，同区可靠性 0.474；PIM 响应 0.853，无独立可靠性图），且两者候选区域有高重叠（IoU 0.722），无具体同区反证，可支持局部 Tampered。整体真伪仍依赖 PROBE，其低分仅削弱 AI 生成嫌疑，与真实拍摄后局部编辑兼容。无具体未解决疑点影响判断或定位，且局部编辑证据已足够支持 Tampered，故可结束调查。局部 Tampered 要求有效局部测量和充分证据，此处 TruFor 与 PIM 的同区响应虽未达强档，但结合无同区反证，可支持局部 Tampered。整体 Fake 要求局部 Tampered，故整体为 Fake。
- 模型如何解释/问题：分类：模型误用“同区有效响应可相互加强（不要求最高分档）”规则，把两个非强响应（TruFor 可靠性0.474、PIM 0.853）在无任何可见编辑痕迹/自然斑点背景上合并升级为 Tampered；模型自己在最终理由承认“虽未达强档”，却以“无具体同区反证”补足强度。属于知道证据弱仍过度采纳，且违反‘没有找到自然结构解释不能把弱证据升级为强证据’的谨慎原则（深判 CN_DEEP 文本反而写了同区有效可加强/不要求最高分档，见代码归属）。

**5) 响应来源与现有证据能否支持解释**

- 来源判断：专家对自然显著物体（鲸鲨整体/斑点纹理）的自身误报，非真实局部编辑；无生成伪影（真实照片）。
- 证据支持度：不足以支持编辑：两专家响应均在阈值下方且 TruFor 可靠性明显偏低；原图鲸鲨为整体自然对象，无局部拼接/替换/缺失。

**6) 对照正式 main（A）与 §14.149（B）**

| 组 | 结果 | 顺序 | 最终区域 | 专家调用 | 校验失败 | Reasoning 摘录 |
|---|---|---|---|---|---|---|
| A | Real/Not tampered | probe→trufor | [] | 2 | 否 | 候选 c1（bbox [432, 108, 832, 574]）位于鲸鲨身体中部，原图显示为自然斑点纹理，无可见编辑痕迹或结构异常。该区域响应 0.840（区域响应明显），同区可靠性 0.474（中等），但未达到强候选标准（同区可靠性需 ≥0.60）。该响应可能由自然纹理或图像压缩引起，未发现具体结构能解释其位置和形状。因此，该候选不支持局部 Tampered，且无其他强候选或可靠证据支持局部编辑。整体图像自然，无明显异常，PROBE 未支持整体 Fake，局部编辑证据不足，因此判定为 Real 且未被局部编辑。 |
| B | Real/Not tampered | probe→trufor→pim | [] | 3 | 否 | PIM与TruFor在同区（中部，bbox [372, 108, 847, 764]）均返回高响应候选c1，但原图显示该区域为鲸鲨自然斑点纹理，无可见添加、删除或替换痕迹。该热区无具体结构（如水印、文字、边界）能解释其位置和形状，因此该候选仍存疑。现有证据不足以支持局部Tampered，且图像整体自然，支持局部Not tampered。PROBE分数0.4219位于中间区间，不足以支持整体Fake，支持整体Real。 |
| C | Fake/Tampered | probe→trufor→pim | [[432, 108, 832, 574]] | 3 | 否 | PROBE 返回原始分数 0.4219（中间区间，方向 Real），仅提供较弱方向信号，不足以独立支持或否定整体真伪。TruFor 与 PIM 均返回区域响应明显（TruFor 响应 0.840，同区可靠性 0.474；PIM 响应 0.853，无独立可靠性图），且两者候选区域有高重叠（IoU 0.722），无具体同区反证，可支持局部 Tampered。整体真伪仍依赖 PROBE，其低分仅削弱 AI 生成嫌疑，与真实拍摄后局部编辑兼容。无具体未解决疑点影响判断或定位，且局部编辑证据已足够支持 Tampered，故可结束调查。局部 Tampered 要求有效局部测量和充分证据，此处 TruFor 与 PIM 的同区响应虽未达强档，但结合无同区反证，可支持局部 Tampered。整体 Fake 要求局部 Tampered，故整体为 Fake。 |

- A/B 对照结论：A（probe→trufor，无PIM）指出 TruFor 0.840/可靠性0.474非强且自然斑点，判 Real/Not tampered；B（probe→trufor→pim）虽也识别双专家同区，但强调自然鲸鲨纹理无可见编辑，判 Real/Not tampered；C 在 LAST CHECK 返回后调完两专家，把非强同区升级为 Tampered。C 为新增 FP；根因是 §14.151 深判证据融合提示允许非强同区互证 + 模型过度采纳。

**7) 正反例配对与如何在减误报同时保留隐性编辑检出**

| 正例样本 | 结果(真值Tampered) | 顺序 | 最终bbox | 采纳候选/bbox | TruFor响应/可靠性 | PIM响应 | 强度/同区 | 配对说明 |
|---|---|---|---|---|---|---|---|---|
| columbia__canonxt_kodakdcs330_sub_19__edited | Fake/Tampered | trufor→pim | [454, 708, 766, 1000] | c1:[454, 708, 766, 1000] | TruFor 0.988/0.981 | PIM 0.964 | strong=是 dual=是 IoU=0.973 | 双强同区正例：TruFor 0.988/0.981、PIM 0.964，IoU 0.973，远高于强档。 |
| autosplice__41587__edited | Fake/Tampered | probe→trufor→pim | [742, 0, 1000, 193] | c1:[680, 0, 1000, 193] | TruFor 0.877/0.777 | PIM 0.849 | strong=是 dual=是 IoU=0.622 | 双强同区正例：TruFor 0.877/0.777、PIM 0.849，IoU 0.622，至少 TruFor 强档满足且存在真实编辑。 |
| eb_gen_016_letter_style_real__edited | Fake/Tampered | trufor→pim | [360, 455, 578, 672] | c2:[360, 455, 588, 674] | TruFor 0.786/0.432 | PIM 0.81 | strong=否 dual=是 IoU=0.884 | 非强同区真编辑正例（eb_gen_016_letter_style_real__edited c2：TruFor 0.786/0.432、PIM 0.810、IoU 0.884，真实黄色花朵插入）；说明单靠‘非强双专家一律拒绝’会损失这类真实编辑，需要语义/内容校准，而非只抬阈值。 |

- 减少误报同时保留检出的建议：提示中明确：双专家同区仅提升可信度的正向支持，不能把两者均非强且无可核实内容证据的候选自动升级；至少要求 TruFor 强档或 PIM 强档，或提供具体可见内容异常/水印排除核对；更根本需要 SFT/专家校准区分自然主体高响应与真实局部编辑。


#### 1.2.5 `genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95`

- 数据/真值：GenImage/Real；GT **Real/Not tampered**；C 输出 **Fake/Tampered**；顺序 `pim→trufor`；专家调用 2，模型轮次 6；图像 `/root/autodl-tmp/innovation_project/dataset/Real_q95/9e373e39-cf9e-465b-bdca-fa1040c3e7f4.jpg`（尺寸 [333, 500]）。
- 产物：原图 `/root/autodl-tmp/innovation_project/dataset/Real_q95/9e373e39-cf9e-465b-bdca-fa1040c3e7f4.jpg`；TruFor/PIM artifact 路径：`{"pim": ["traces/evidence/session_20261219_175854_9e373e39-cf9e-465b-bdca-fa1040c3e7f4/model_original_crop_E-f39d0ddcf8.png", "traces/evidence/session_20261219_175854_9e373e39-cf9e-465b-bdca-fa1040c3e7f4/anomaly_map_E-f39d0ddcf8.png"], "trufor": ["traces/evidence/session_20261219_175854_9e373e39-cf9e-465b-bdca-fa1040c3e7f4/model_original_crop_E-2a76a323b1.png", "traces/evidence/session_20261219_175854_9e373e39-cf9e-465b-bdca-fa1040c3e7f4/anomaly_map_E-2a76a323b1.png", "traces/evidence/session_20261219_175854_9e373e39-cf9e-465b-bdca-fa1040c3e7f4/confidence_map_E-2a76a323b1.png"]}`。

**1) 模型最初观察与首调专家理由**

- 首轮 Visual Observation：图像展示了一面石砌建筑外墙，前景有黑色金属围栏。画面中有两把椅子：一把是位于左下角的浅绿色休闲椅，另一把是悬空在右上方的亮黄色框架椅。黄色椅子明显悬浮在建筑上方，无任何支撑结构，与背景石墙和围栏的透视关系不一致。椅子与围栏、石墙的接触阴影缺失或不自然，黄色椅子的边缘与背景石墙的纹理融合异常，缺乏真实物理接触的细节。整体画面色彩饱和度高，对比度强，但物体边缘锐利，背景纹理粗糙，存在轻微不自然的光影过渡。
- 首轮 Suspected Anomalies：黄色椅子悬浮于空中，无物理支撑；椅子与背景石墙的边缘融合异常，缺乏真实接触阴影；椅子与围栏的透视关系不一致；黄色椅子的结构与背景纹理在视觉上不匹配。
- 首轮 Suspected Region：[580, 130, 900, 550]（黄色椅子区域）
- 首轮 Tool Target & Hypothesis：<call_pim>[580, 130, 900, 550] → 针对黄色椅子区域，检查是否存在局部内容编辑（如替换、重绘或生成式编辑），并定位异常区域。
- 实际首调：`pim`，模型首轮输出 call：[{"tool": "pim", "bbox": [580, 130, 900, 550], "raw": "<call_pim>[580, 130, 900, 550]</call_pim>"}]。

**2) TruFor 与 PIM 返回（候选响应/可靠性/位置/画面内容）**

- 画面内容：500×333 真实照片：石砌外墙前黑色金属围栏，左下白色休闲椅，右上亮黄色框架椅（画面构图/物体摆放不寻常但无局部编辑真值）。
- 专家返回概括：首调 PIM，bbox [580,130,900,550]（y580-900,x130-550，实际为左下白色休闲椅区域，不是模型所称黄色椅子区域）。PIM 在请求区域 mean≈0.0019/peak≈0.094/高响应0像素；PIM 独立 c1 [141,634,628,892]（y141-628,x634-892，右上黄色椅子）均值0.817（未达0.90强档）。随后 TruFor 同请求 bbox：c4 [964,334,1000,394] 0.615/可靠性0.743；c5 [315,512,366,536] 0.530/0.814；均未达强档。
| 候选 | bbox [ymin,xmin,ymax,xmax] | 来源 | TruFor均值 | TruFor可靠性 | PIM均值 | 强候选 | 同区 | 同区IoU | 与最终bbox IoU | 实际对应最终bbox(IoU≥0.5) | controller cited_in_final(宽口径) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| c1 | [141, 634, 628, 892] | pim | — | — | 0.817 | 否 | 否 | — | 0 | 否 | 是 |
| c2 | [517, 892, 541, 896] | pim | — | — | 0.565 | 否 | 否 | — | 0 | 否 | 是 |
| c3 | [438, 722, 459, 724] | pim | — | — | 0.527 | 否 | 否 | — | 0 | 否 | 是 |
| c4 | [964, 334, 1000, 394] | trufor | 0.615 | 0.743 | — | 否 | 否 | — | 0 | 否 | 是 |
| c5 | [315, 512, 366, 536] | trufor | 0.53 | 0.814 | — | 否 | 否 | — | 0 | 否 | 是 |

- PIM 请求区域：bbox=[580, 130, 900, 550]，mean=0.0019，peak=0.0941，高响应占比=0，高响应像素=0，same_region_support=False（PIM high-response pixels inside the requested bbox = 0; no same-region support for this requested region）。
- PIM 独立候选：[{"candidate_id": "c1", "bbox": [141, 634, 628, 892], "mean_response": 0.817418, "response_band": "区域响应明显", "sources": ["pim"]}, {"candidate_id": "c2", "bbox": [517, 892, 541, 896], "mean_response": 0.565266, "response_band": "接近候选提取阈值", "sources": ["pim"]}, {"candidate_id": "c3", "bbox": [438, 722, 459, 724], "mean_response": 0.526611, "response_band": "接近候选提取阈值", "sources": ["pim"]}]
- PIM 全图实际高响应：{"bbox_normalized_1000": [141, 634, 628, 896], "peak_response": 0.956863, "high_response_pixels_global": 5972, "has_high_response": true}

**3) 是否真正同区 / 是否混用不同候选区域**

- 结论：两位专家均未在最终 bbox [580,130,900,550] 内给出高响应；PIM c1 在另一实际区域（右上黄椅），TruFor c4/c5 也不同区；模型明确写“不重合/无法形成同区共同支持”，却仍把 PIM c1 与请求区域“内容上相关”作为局部支持。

**4) 模型解释、采纳轮次与关键原始输出**

- 首次在正式 verdict JSON 输出 `local_manipulation=Tampered` 的轮次：turn 4；关键原始输出：整体真伪：无任何工具测量整体真伪，PROBE 未被调用，无法判断图像是否为AI生成或整体真实。 局部编辑：PIM 在 [141, 634, 628, 892] 区域检测到高响应（mean_response=0.817），但该区域与请求区域 [580, 130, 900, 550] 不重合，且PIM在请求区域内未检测到高响应（mean=0.001873，peak=0.094118，高响应像素=0）。TruFor 在 [964, 334, 1000, 394] 区域检测到中等响应（mean_response=0.615，reliability=0.743），但该区域与请求区域不重合。两个工具的候选区域均未覆盖请求区域，且无同区交叠，无法形成同区共同支持。视觉观察显示黄色椅子悬浮于空中，无物理支撑，与背景石墙和围栏的透视关系不一致，边缘融合异常，缺乏真实接触阴影，这些是明显的局部编辑迹象。现有证据（PIM和TruFor）未在请求区域提供可靠支持，但视觉疑点明确，且PIM在其他区域的高响应（c1）与请求区域的视觉异常（悬浮椅子）在内容上相关，可能指向同一编辑操作。因此，局部编辑存在，但具体定位需结合视觉观察和专家证据综合判断。
- finish_investigation 理由（共 1 次）：T3: 整体真伪：无有效测量，无法判断。 局部编辑：存在局部编辑，主要嫌疑区域为 [580, 130, 900, 550]（黄色椅子区域），视觉上椅子悬浮于空中，无物理支撑，与背景石墙和围栏的透视关系不一致，边缘融合异常，缺乏真实接触阴影。PIM在[141, 634, 628, 892]区域检测到高响应，但该区域与请求区域不重合；TruFor在[964, 334, 1000, 394]区域检测到中等响应，但该区域与请求区域不重合。两个工具的候选区域均未覆盖请求区域，且无同区交叠，无法形成同区共同支持。但视觉疑点明确，且PIM在其他区域的高响应与请求区域的视觉异常在内容上相关，可能指向同一编辑操作。因此，局部编辑存在，但具体定位需结合视觉观察和专家证据综合判断。
- 最终 reasoning：整体真伪：无任何工具测量整体真伪，PROBE 未被调用，无法判断图像是否为AI生成或整体真实。 局部编辑：PIM 在 [141, 634, 628, 892] 区域检测到高响应（mean_response=0.817），但该区域与请求区域 [580, 130, 900, 550] 不重合，且PIM在请求区域内未检测到高响应（mean=0.001873，peak=0.094118，高响应像素=0）。TruFor 在 [964, 334, 1000, 394] 区域检测到中等响应（mean_response=0.615，reliability=0.743），但该区域与请求区域不重合。两个工具的候选区域均未覆盖请求区域，且无同区交叠，无法形成同区共同支持。视觉观察显示黄色椅子悬浮于空中，无物理支撑，与背景石墙和围栏的透视关系不一致，边缘融合异常，缺乏真实接触阴影，这些是明显的局部编辑迹象。现有证据（PIM和TruFor）未在请求区域提供可靠支持，但视觉疑点明确，且PIM在其他区域的高响应（c1）与请求区域的视觉异常（悬浮椅子）在内容上相关，可能指向同一编辑操作。因此，局部编辑存在，但具体定位需结合视觉观察和专家证据综合判断。
- 模型如何解释/问题：分类：模型空间坐标/视觉理解错误+跨区错误融合+非强证据升级。首轮把 bbox 标成“黄色椅子区域”但坐标落在左下白椅；PIM 实际高响应恰在黄椅却因请求区域写错被判为区外；最终 bbox 仍用错误请求区域 [580,...]（白椅）。模型把真实照片的物体摆放/透视不寻常误读为“悬浮/无支撑/边缘融合异常”，在两个工具均未支持最终区域、无强候选的情况下采纳 Tampered（不是专家高响应支持，而是以视觉叙述替代专家证据）。

**5) 响应来源与现有证据能否支持解释**

- 来源判断：模型视觉误读/坐标错配（真实照片自然场景被当作编辑）；PIM 对黄色椅子/显著物体的高响应为专家误报（非编辑）；TruFor 弱响应属噪声。
- 证据支持度：现有证据不支持：两专家实际高响应区域与最终区域不重合，请求区域 PIM 为零响应；无任何同区高响应或强候选。

**6) 对照正式 main（A）与 §14.149（B）**

| 组 | 结果 | 顺序 | 最终区域 | 专家调用 | 校验失败 | Reasoning 摘录 |
|---|---|---|---|---|---|---|
| A | Real/Not tampered | probe→trufor | [] | 2 | 否 | TruFor 返回的 c1 候选区域 [964, 334, 1000, 394] 的平均响应为 0.615（区域响应中等），同区可靠性为 0.743（较高），但未达到强候选标准（响应需≥0.75）。该区域原图显示为石墙与栏杆的自然交界，无明显内容添加、删除或替换痕迹。该响应未达到强候选标准，且原图内容无明显编辑痕迹，因此不支持局部 Tampered。局部编辑的判断需结合原图内容和专家证据，目前证据不足以支持局部 Tampered，故局部结论为 Not tampered。  PROBE 工具返回的原始分数为 0.000208，位于 [0.0, 0.2) 低档，显著减弱整图 AI 生成嫌疑，支持整体为 Real。该分数是模型对 AI 生成类的预测概率，未经本地校准，其方向为 Real，且低于 0.5 的阈值。根据规则，低档分数不单独建立整体 Real，但在此情况下，结合图像呈现的真实摄影质感、自然纹理、光照阴影一致性及无明显局部编辑迹象，该分数与视觉观察一致，支持整图为真实来源。  由于局部编辑的判断需结合原图内容和专家证据，目前证据不足以支持局部 Tampered，故局部结论为 Not… |
| B | Real/Not tampered | probe→trufor→pim | [] | 3 | 否 | PROBE返回的原始分数为0.000208，位于[0.0, 0.2)低分段，显著削弱了整图AI生成的嫌疑，支持整体为真实（Real）。该分数未达到0.5阈值，不能单独支持整体Fake，且不排斥局部编辑。  局部内容编辑调查已通过TruFor和PIM完成。TruFor在[964, 334, 1000, 394]区域返回响应0.615（区域响应中等）和可靠性0.743（较高），但该区域在原图中为石墙与栏杆交界处，无任何可见编辑痕迹。PIM在[964, 334, 1000, 394]区域未发现高响应（mean 0.002394, peak 0.015686, 高响应像素0），表明该区域无局部编辑嫌疑。PIM在[141, 634, 628, 892]区域发现高响应（响应0.817，区域响应明显），但该区域在原图中为黄色椅子，与TruFor的高响应区域无关，且该区域在原图中无任何异常或修改痕迹。因此，PIM的高响应区域与TruFor的高响应区域无同区支持，且原图内容无任何编辑痕迹。  综上，局部编辑调查已充分，未发现任何局部编辑证据。TruFor和PIM的测量结果均未支持局部Tampered，… |
| C | Fake/Tampered | pim→trufor | [[580, 130, 900, 550]] | 2 | 否 | 整体真伪：无任何工具测量整体真伪，PROBE 未被调用，无法判断图像是否为AI生成或整体真实。 局部编辑：PIM 在 [141, 634, 628, 892] 区域检测到高响应（mean_response=0.817），但该区域与请求区域 [580, 130, 900, 550] 不重合，且PIM在请求区域内未检测到高响应（mean=0.001873，peak=0.094118，高响应像素=0）。TruFor 在 [964, 334, 1000, 394] 区域检测到中等响应（mean_response=0.615，reliability=0.743），但该区域与请求区域不重合。两个工具的候选区域均未覆盖请求区域，且无同区交叠，无法形成同区共同支持。视觉观察显示黄色椅子悬浮于空中，无物理支撑，与背景石墙和围栏的透视关系不一致，边缘融合异常，缺乏真实接触阴影，这些是明显的局部编辑迹象。现有证据（PIM和TruFor）未在请求区域提供可靠支持，但视觉疑点明确，且PIM在其他区域的高响应（c1）与请求区域的视觉异常（悬浮椅子）在内容上相关，可能指向同一编辑操作。因此，局部编辑存在，但具体定… |

- A/B 对照结论：A（probe→trufor，无PIM）看到 TruFor c4/c5 非强+石墙/栏杆自然，判 Real/Not tampered；B（probe→trufor→pim）识别 PIM 高响应在黄色椅子且与 TruFor 区域无关，判 Real/Not tampered；C 首调 PIM 且未调 PROBE，凭错误坐标与“悬浮椅子”视觉叙述判 Fake/Tampered。C 为新增 FP，根因是 §14.150 局部优先/允许 PIM 独立候选更新 bbox 的提示在无校准视觉证据下被误用。

**7) 正反例配对与如何在减误报同时保留隐性编辑检出**

| 正例样本 | 结果(真值Tampered) | 顺序 | 最终bbox | 采纳候选/bbox | TruFor响应/可靠性 | PIM响应 | 强度/同区 | 配对说明 |
|---|---|---|---|---|---|---|---|---|
| autosplice__44747__edited | Fake/Tampered | probe→trufor→pim | [641, 370, 887, 544] | c1:[641, 370, 887, 547] | TruFor 0.903/0.814 | PIM 0.918 | strong=是 dual=是 IoU=0.898 | 双强同区正例：TruFor 0.903/0.814、PIM 0.918、IoU 0.898，最终 bbox 与两专家高响应同区。 |
| columbia__canonxt_kodakdcs330_sub_19__edited | Fake/Tampered | trufor→pim | [454, 708, 766, 1000] | c1:[454, 708, 766, 1000] | TruFor 0.988/0.981 | PIM 0.964 | strong=是 dual=是 IoU=0.973 | 双强同区正例 IoU 0.973，最终区域即专家高响应区域（真实添加叶片）。 |

- 减少误报同时保留检出的建议：工程/提示共同约束：最终 Tampered 区域必须与至少一个专家高响应候选/请求区域实际重叠（不能只靠 evidence_id 回填），区外高响应不得转写为请求区域支持；非强候选且两工具均不支持最终区域时只能 Uncertain/Not tampered，除非有具体可见内容编辑正证。SFT 训练空间坐标与区域一致性、避免把自然摆拍当编辑。


#### 1.2.6 `genimage__SD15__836_sdv5_00039__q95`

- 数据/真值：GenImage/SD15；GT **Fake/Not tampered**；C 输出 **Fake/Tampered**；顺序 `probe→trufor`；专家调用 2，模型轮次 6；图像 `/root/autodl-tmp/innovation_project/dataset/GenImage_q95/SD15/836_sdv5_00039.jpg`（尺寸 [512, 512]）。
- 产物：原图 `/root/autodl-tmp/innovation_project/dataset/GenImage_q95/SD15/836_sdv5_00039.jpg`；TruFor/PIM artifact 路径：`{"probe": ["traces/evidence/session_20261219_153633_836_sdv5_00039/region_E-b996380041.png"], "trufor": ["traces/evidence/session_20261219_153633_836_sdv5_00039/model_original_crop_E-e77fc23138.png", "traces/evidence/session_20261219_153633_836_sdv5_00039/anomaly_map_E-e77fc23138.png", "traces/evidence/session_20261219_153633_836_sdv5_00039/confidence_map_E-e77fc23138.png"]}`。

**1) 模型最初观察与首调专家理由**

- 首轮 Visual Observation：图像展示一副红色镜框的太阳镜，放置在深灰色粗糙纹理的表面上。镜片为纯黑色，镜框边缘有轻微反光。镜腿部分有金属质感，末端有蓝色装饰。背景为均匀的深灰色，无明显纹理或细节。整体光照均匀，阴影柔和，无明显高光或反射异常。镜框与背景接触处有自然的阴影过渡，无明显边缘断裂或不自然融合。
- 首轮 Suspected Anomalies：none
- 首轮 Suspected Region：none
- 首轮 Tool Target & Hypothesis：无明确局部疑点，主要怀疑整图生成或全局纹理/语义异常，首调 PROBE 以评估整体真伪。
- 实际首调：`probe`，模型首轮输出 call：[{"tool": "probe", "bbox": null, "raw": "<call_probe></call_probe>"}]。

**2) TruFor 与 PIM 返回（候选响应/可靠性/位置/画面内容）**

- 画面内容：512×512 灰背景/粗糙地面上的红色框太阳镜（SD1.5 生成图，PROBE 0.99997）。镜腿、镜框上缘有明显高光/细条状结构；无局部编辑真值。
- 专家返回概括：仅调用 TruFor（未调用 PIM）。TruFor 图级 0.1116；c1 bbox [219,486,301,713]（y219-301,x486-713，镜框上缘/镜腿连接处）响应0.776、可靠性0.650；c2 [213,717,250,787] 0.757/0.799；c3 [248,822,258,842] 0.509/0.610。异常图热区集中在镜框上缘和镜片轮廓，可靠性图在镜框/镜片大面积高值。
| 候选 | bbox [ymin,xmin,ymax,xmax] | 来源 | TruFor均值 | TruFor可靠性 | PIM均值 | 强候选 | 同区 | 同区IoU | 与最终bbox IoU | 实际对应最终bbox(IoU≥0.5) | controller cited_in_final(宽口径) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| c1 | [219, 486, 301, 713] | trufor | 0.776 | 0.65 | — | 是 | 否 | — | 1 | 是 | 是 |
| c2 | [213, 717, 250, 787] | trufor | 0.757 | 0.799 | — | 是 | 否 | — | 0 | 否 | 是 |
| c3 | [248, 822, 258, 842] | trufor | 0.509 | 0.61 | — | 否 | 否 | — | 0 | 否 | 是 |

- PIM：本样本未调用（无 `pim_region_check`）。

**3) 是否真正同区 / 是否混用不同候选区域**

- 结论：PIM 未测量，不能声称双专家同区；模型仅用 TruFor 强候选 c1，最终区域与 c1 完全一致。

**4) 模型解释、采纳轮次与关键原始输出**

- 首次在正式 verdict JSON 输出 `local_manipulation=Tampered` 的轮次：turn 6；关键原始输出：PROBE 返回原始分数 0.99997，位于 [0.8,1.0] 高分段，显著增强整图 AI 生成嫌疑，支持整体 Fake。TruFor 返回候选 c1（[219, 486, 301, 713]）响应 0.776（区域响应明显），同区可靠性 0.650（较高），但无具体视觉疑点或原图结构可解释该异常。根据规则，强 TruFor 响应+高同区可靠性且无具体同区反证时，即使无可见编辑痕迹，也可独立支持局部 Tampered 与总体 Fake。当前无具体疑点，且 PIM 仍可调用，但无明确局部疑点，故可结束调查。
- finish_investigation 理由（共 2 次）：T2: 整体真伪：PROBE 返回原始分数 0.99997，位于 [0.8,1.0] 高分段，显著增强整图 AI 生成嫌疑，支持整体 Fake。局部内容编辑：无有效局部测量，无可见局部异常，无具体局部疑点。结束理由：PROBE 高分支持整体 Fake，且无有效局部测量或具体局部疑点，根据规则可结束调查。 || T5: 整体真伪：PROBE 返回原始分数 0.99997，位于 [0.8,1.0] 高分段，显著增强整图 AI 生成嫌疑，支持整体 Fake。局部内容编辑：TruFor 返回候选 c1（[219, 486, 301, 713]）响应 0.776（区域响应明显），同区可靠性 0.650（较高），但无具体视觉疑点或原图结构可解释该异常。根据规则，强 TruFor 响应+高同区可靠性且无具体同区反证时，即使无可见编辑痕迹，也可独立支持局部 Tampered 与总体 Fake。当前无具体疑点，且 PIM 仍可调用，但无明确局部疑点，故可结束调查。
- 最终 reasoning：PROBE 返回原始分数 0.99997，位于 [0.8,1.0] 高分段，显著增强整图 AI 生成嫌疑，支持整体 Fake。TruFor 返回候选 c1（[219, 486, 301, 713]）响应 0.776（区域响应明显），同区可靠性 0.650（较高），但无具体视觉疑点或原图结构可解释该异常。根据规则，强 TruFor 响应+高同区可靠性且无具体同区反证时，即使无可见编辑痕迹，也可独立支持局部 Tampered 与总体 Fake。当前无具体疑点，且 PIM 仍可调用，但无明确局部疑点，故可结束调查。
- 模型如何解释/问题：模型读到强候选门槛刚好满足（响应0.776≥0.75且可靠性0.650≥0.60），在无可见编辑痕迹下按 §14.151 深判规则“强 TruFor+高可靠性+无具体同区反证可独立支持 Tampered”直接采纳；PIM 仍可调用但以“无明确局部疑点”跳过。不是数值误读，也不是跨区融合；是把 AI 生成物体边缘/镜框高光引起的专家高响应当成局部编辑，规则对近阈值强候选缺少额外核验。

**5) 响应来源与现有证据能否支持解释**

- 来源判断：专家自身误报+生成图像对象边界/高光伪影；无真实局部编辑。
- 证据支持度：现有证据不足以支持真实局部编辑：原图镜框/镜腿为完整物体结构，无替换/拼接/缺失痕迹；TruFor c1 低于高响应档上限，两项指标仅在阈值附近；无 PIM 同区确认。

**6) 对照正式 main（A）与 §14.149（B）**

| 组 | 结果 | 顺序 | 最终区域 | 专家调用 | 校验失败 | Reasoning 摘录 |
|---|---|---|---|---|---|---|
| A | Fake/Tampered | probe→trufor→pim | [[219, 486, 301, 713], [227, 898, 262, 943]] | 3 | 否 | PROBE 已测量整图真伪，其原始分数为 0.99997，位于 [0.8,1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数为模型对 AI 生成类的预测概率，未经本地校准，但其高值在项目验证数据上表现良好（AUROC 0.986），且方向明确：越高越倾向 Fake。此测量独立于局部编辑判断，不直接决定局部是否被编辑，但其高值表明图像整体更可能为 AI 生成，而非真实拍摄。  局部编辑方面，已调用 trufor 和 pim 两位局部工具。trufor 返回主要候选 c1（bbox [219, 486, 301, 713]），响应 0.776（区域响应明显），同区可靠性 0.650（较高）。该区域为镜腿与镜框连接处，原图中可见蓝色和白色装饰，但细节模糊。原图中无可见水印、logo、时间戳、边框或文字，也无明显自然结构（如边缘、纹理）能解释热区位置和形状。因此，该响应可能为局部编辑痕迹，支持局部 Tampered。  pim 返回主要候选 c4（bbox [227, 898, 262, 943]），响应 0.565（接近候选提取阈值），位置右上。该区域为镜腿… |
| B | Fake/Uncertain | probe→trufor→pim | [[219, 486, 301, 713]] | 3 | 否 | PROBE返回的原始分数为0.99997，位于[0.8,1.0]高分区间，显著增强整图AI生成嫌疑，足以支持整体Fake结论。该分数为模型自身未校准的AI生成类预测概率，非校准后置信度，但其高分区间在项目验证数据上表现良好（AUROC 0.986），可作为整体真伪判断的可靠依据。  局部调查方面，TruFor在镜腿区域[219, 486, 301, 713]检测到高响应（mean_response=0.77566，区域响应明显），同区可靠性为0.649906（较高），但原图中该区域无明显可见编辑痕迹。PIM在该区域未检测到高响应（mean_response=0.032897，peak=0.152941，高响应占比0），但在其他位置[227, 854, 271, 943]发现独立候选c4（mean_response=0.565379，接近候选提取阈值）。PIM的响应区域与TruFor的响应区域不同，必须分别评价。  综合来看，TruFor的高响应区域虽无明显可见编辑痕迹，但其响应强度和可靠性均达到强候选标准，且PIM未在该区域复现异常，不能否定TruFor的独立证据。因此，局部编辑疑点… |
| C | Fake/Tampered | probe→trufor | [[219, 486, 301, 713]] | 2 | 否 | PROBE 返回原始分数 0.99997，位于 [0.8,1.0] 高分段，显著增强整图 AI 生成嫌疑，支持整体 Fake。TruFor 返回候选 c1（[219, 486, 301, 713]）响应 0.776（区域响应明显），同区可靠性 0.650（较高），但无具体视觉疑点或原图结构可解释该异常。根据规则，强 TruFor 响应+高同区可靠性且无具体同区反证时，即使无可见编辑痕迹，也可独立支持局部 Tampered 与总体 Fake。当前无具体疑点，且 PIM 仍可调用，但无明确局部疑点，故可结束调查。 |

- A/B 对照结论：A 也误报（Fake/Tampered，probe→trufor→pim，PIM在c1均值0.033不支持仍采纳 c1）；B 判 Fake/Uncertain（非FP，PIM在c1无高响应后对强 TruFor 持不确定）；C 判 Fake/Tampered 且跳过 PIM。说明 A 已有同类误差，B 曾以 PIM 非确认保持保守，C 的“强 TruFor 可独立支持”规则把近阈值强候选重新推向 FP。

**7) 正反例配对与如何在减误报同时保留隐性编辑检出**

| 正例样本 | 结果(真值Tampered) | 顺序 | 最终bbox | 采纳候选/bbox | TruFor响应/可靠性 | PIM响应 | 强度/同区 | 配对说明 |
|---|---|---|---|---|---|---|---|---|
| columbia__canong3_kodakdcs330_sub_04__edited | Fake/Tampered | trufor | [0, 0, 620, 535] | c1:[0, 0, 620, 535] | TruFor 0.989/0.923 | PIM — | strong=是 dual=否 IoU=— | 同一“单 TruFor 强候选无需 PIM”路径的正例：TruFor 0.989/0.923，远高于阈值，原图有清晰圆形拼接/遮挡异常，最终正确 Tampered。 |
| columbia__canonxt_kodakdcs330_sub_11__edited | Fake/Tampered | trufor | [264, 692, 630, 973] | c1:[264, 692, 630, 973] | TruFor 0.993/0.988 | PIM — | strong=是 dual=否 IoU=— | 单 TruFor 0.993/0.988 强候选正例；真正局部编辑对象与高响应 bbox 完全重合。 |
| autosplice__44747__edited | Fake/Tampered | probe→trufor→pim | [641, 370, 887, 544] | c1:[641, 370, 887, 547] | TruFor 0.903/0.814 | PIM 0.918 | strong=是 dual=是 IoU=0.898 | 强 TruFor 0.903/0.814 + PIM 同区0.918（IoU 0.898）双强正例，说明高响应/可靠性+同区证据的强度分布。 |

- 减少误报同时保留检出的建议：对仅由 TruFor 单专家、且响应/可靠性接近强档下界的候选，要求更强间隔（更高响应/可靠性）或 PIM 同区复核/可见内容矛盾；不要因“无可见痕迹”自动把近阈值强候选升级为 Tampered。


#### 1.2.7 `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95`

- 数据/真值：MNW/Adobe_Firefly_v4；GT **Fake/Not tampered**；C 输出 **Fake/Tampered**；顺序 `probe→trufor→pim`；专家调用 3，模型轮次 6；图像 `/root/autodl-tmp/innovation_project/dataset/mnw_div2k/inputs/jpeg_q95/Fake/Adobe_Firefly_v4/Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6.jpg`（尺寸 [1792, 2304]）。
- 产物：原图 `/root/autodl-tmp/innovation_project/dataset/mnw_div2k/inputs/jpeg_q95/Fake/Adobe_Firefly_v4/Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6.jpg`；TruFor/PIM artifact 路径：`{"probe": ["traces/evidence/session_20261219_180455_Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6/region_E-09cfc7a538.png"], "trufor": ["traces/evidence/session_20261219_180455_Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6/model_original_crop_E-c84a8e6f27.png", "traces/evidence/session_20261219_180455_Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6/anomaly_map_E-c84a8e6f27.png", "traces/evidence/session_20261219_180455_Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6/confidence_map_E-c84a8e6f27.png"], "pim": ["traces/evidence/session_20261219_180455_Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6/model_original_crop_E-69679fc1c9.png", "traces/evidence/session_20261219_180455_Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6/anomaly_map_E-69679fc1c9.png"]}`。

**1) 模型最初观察与首调专家理由**

- 首轮 Visual Observation：一群年轻人在热气球吊篮内自拍，背景是城市景观和晴朗天空。人物表情夸张、笑容整齐，光线为逆光，产生明显的轮廓光和高光溢出。热气球布料纹理清晰，吊篮结构可见，背景城市建筑细节丰富但略显模糊。整体画面色彩饱和、对比度高，具有商业摄影风格。
- 首轮 Suspected Anomalies：人物面部表情过于统一（如牙齿排列、笑容弧度），部分人物眼睛和皮肤纹理略显“塑料感”；前景手臂与背景城市景深不一致，但无明显合成痕迹；热气球布料边缘与吊篮连接处有轻微不自然的阴影过渡；整体构图和光线过于理想化，符合AI生成或后期合成的常见特征。
- 首轮 Suspected Region：[0, 0, 1000, 1000]（整图，因无明确局部区域可定位，优先调用全局工具）
- 首轮 Tool Target & Hypothesis：首调 PROBE，用于评估整图是否为AI生成，因其呈现高度理想化、统一表情和过度饱和的商业风格，符合AI生成的典型特征。
- 实际首调：`probe`，模型首轮输出 call：[{"tool": "probe", "bbox": null, "raw": "<call_probe></call_probe>"}]。

**2) TruFor 与 PIM 返回（候选响应/可靠性/位置/画面内容）**

- 画面内容：2304×1792 Firefly 生成的多人热气球自拍（PROBE 0.7106）；前景左下大手臂/手与人物面部，局部无编辑真值。
- 专家返回概括：顺序 probe→trufor→pim。TruFor c1/c2/c3 位于人物面部区域，最高 c1 [235,455,388,611]（y235-388,x455-611）响应0.708、可靠性0.396（非强），c2/c3 类似；PIM 请求核对 c1 区域 mean 0.0129/peak0.035/高响应0（不同区），但 PIM 独立 c4 [767,74,1000,318]（y767-1000,x74-318，左下前景手臂/皮肤）响应0.925（PIM强档≥0.90）。PIM 热图红区在手臂/前景大块皮肤。
| 候选 | bbox [ymin,xmin,ymax,xmax] | 来源 | TruFor均值 | TruFor可靠性 | PIM均值 | 强候选 | 同区 | 同区IoU | 与最终bbox IoU | 实际对应最终bbox(IoU≥0.5) | controller cited_in_final(宽口径) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| c1 | [235, 455, 388, 611] | trufor | 0.708 | 0.396 | — | 否 | 否 | — | 0 | 否 | 否 |
| c2 | [388, 259, 565, 378] | trufor | 0.72 | 0.42 | — | 否 | 否 | — | 0 | 否 | 否 |
| c3 | [432, 362, 593, 441] | trufor | 0.738 | 0.447 | — | 否 | 否 | — | 0 | 否 | 否 |
| c4 | [767, 74, 1000, 318] | pim | — | — | 0.925 | 是 | 否 | — | 1 | 是 | 是 |

- PIM 请求区域：bbox=[235, 455, 388, 611]，mean=0.0129，peak=0.0353，高响应占比=0，高响应像素=0，same_region_support=False（PIM high-response pixels inside the requested bbox = 0; no same-region support for this requested region）。
- PIM 独立候选：[{"candidate_id": "c4", "bbox": [767, 74, 1000, 318], "mean_response": 0.924755, "response_band": "区域响应很强", "sources": ["pim"]}]
- PIM 全图实际高响应：{"bbox_normalized_1000": [767, 74, 1000, 318], "peak_response": 0.992157, "high_response_pixels_global": 149915, "has_high_response": true}

**3) 是否真正同区 / 是否混用不同候选区域**

- 结论：不真正同区：TruFor 三个候选在面部，PIM c4 在前景手臂；请求区域 PIM 无响应；模型明确写“c4为独立候选，不与TruFor同区，不能写成同区共同支持”，没有混用同区，但把独立 PIM 强响应当作充分证据。

**4) 模型解释、采纳轮次与关键原始输出**

- 首次在正式 verdict JSON 输出 `local_manipulation=Tampered` 的轮次：turn 5；关键原始输出：PROBE 返回整图 AI 生成概率 0.7106（[0.6, 0.8) 区间），支持整体为 Fake。TruFor 返回图级异常分数 0.1405（图级异常信号弱），但其候选 c1（[235, 455, 388, 611]）响应 0.708（区域响应中等），同区可靠性 0.396（偏低），未达强候选标准（需≥0.75响应+≥0.60可靠性）。PIM 对 c1 区域无响应（mean 0.0129，peak 0.035294，高响应像素 0），不支持该区域局部编辑。但 PIM 在独立区域 c4（[767, 74, 1000, 318]）发现强响应（0.925，区域响应很强），覆盖 TruFor 未覆盖区域，且无具体同区反证（如水印、文字、自然边缘等）。该独立候选可更新最终 bbox/candidate 选择。当前无具体同区反证，且 PIM 独立候选 c4 有效，支持局部 Tampered。整体 Fake 由 PROBE 支持，局部 Tampered 由 PIM 独立候选 c4 支持，且无具体同区反证。调查目标已充分覆盖，无进一步调查需求。
- finish_investigation 理由（共 1 次）：T4: Overall truth: PROBE 返回整图 AI 生成概率 0.7106（[0.6, 0.8) 区间），支持整体为 Fake。Local content editing: PIM 在独立区域 c4（[767, 74, 1000, 318]）发现强响应（0.925，区域响应很强），覆盖 TruFor 未覆盖区域，且无具体同区反证，支持局部 Tampered。无具体同区反证，且 PIM 独立候选 c4 有效，支持局部 Tampered。调查目标已充分覆盖，无进一步调查需求。
- 最终 reasoning：PROBE 返回整图 AI 生成概率 0.7106（[0.6, 0.8) 区间），支持整体为 Fake。TruFor 候选 c1（[235, 455, 388, 611]）响应 0.708（区域响应中等），同区可靠性 0.396（偏低），未达强候选标准。PIM 在独立区域 c4（[767, 74, 1000, 318]）发现强响应（0.925，区域响应很强），覆盖 TruFor 未覆盖区域，且无具体同区反证。PIM c4 为独立候选，不与 TruFor c1 同区，不能写成同区共同支持。但 PIM c4 有效，支持局部 Tampered。整体 Fake 由 PROBE 支持，局部 Tampered 由 PIM c4 支持，且无具体同区反证。调查目标已充分覆盖，无进一步调查需求。
- 模型如何解释/问题：分类：PIM 独立强响应被过度采纳+模型忽略内容/语义（AI 生成自拍中前景手臂/皮肤是正常主体而非局部改写）；模型知道 PIM 无可靠性图且不与 TruFor 同区，仍以“无具体同区反证”支持 Tampered。知道其他解释（手臂自然）在 B 中曾正确否决，C 却未执行。

**5) 响应来源与现有证据能否支持解释**

- 来源判断：PIM 专家对生成图像前景大面积皮肤/手臂的自身误报/生成伪影；非真实编辑。
- 证据支持度：不足以支持编辑：手臂/人物为完整自然生成主体，TruFor 面部候选非强且不与其重叠；PIM 无可靠性图，单凭均值0.925无法区分生成伪影与编辑。

**6) 对照正式 main（A）与 §14.149（B）**

| 组 | 结果 | 顺序 | 最终区域 | 专家调用 | 校验失败 | Reasoning 摘录 |
|---|---|---|---|---|---|---|
| A | Fake/Not tampered | probe→trufor | [] | 2 | 否 | trufor返回的三个候选（c1、c2、c3）均位于人物面部区域，其响应强度（0.708–0.738）虽在“区域响应中等”档，但未达到强档（≥0.75），且同区可靠性（0.396–0.447）未达强档（≥0.60），因此不构成“强候选”。结合原图内容，这些区域是人物面部，其纹理、光影和结构在原图中自然存在，无明显人为添加或替换痕迹。trufor的响应可能源于AI生成的“纹理增强”或“风格化”过程，而非局部内容篡改。因此，这些候选不支持局部Tampered，且无具体结构能解释其位置和形状，故局部判断为Not tampered。  由于PROBE的高分已支持整体Fake，而局部工具trufor的测量未发现足以支持局部Tampered的证据，且pim尚未测量，但其无图级分数不等于无局部证据，且trufor的响应未达到强档，故无需调用pim。局部工具的测量结果（Not tampered）不影响整体Fake的结论，因为整体Fake由PROBE的高分支持，而局部编辑是独立判断。因此，本会话可直接下结论，无需再调用pim。  综上，整体判为Fake，局部判为Not tampered，且无具体疑点支… |
| B | Fake/Not tampered | probe→trufor→pim | [] | 3 | 否 | PROBE返回0.71（较高AI生成嫌疑），支持整体Fake。TruFor返回局部篡改分数0.14（图级异常信号弱），其三个自有候选（c1、c2、c3）均位于人物面部区域，响应中等（0.708-0.738），同区可靠性偏低（0.396-0.447）。在原图中，这些区域为自然人脸，无可见添加、删除或替换痕迹，且异常响应与原图内容无明显冲突。TruFor的响应区域未达到强候选标准（响应≥0.75且可靠性≥0.60），且可靠性偏低，因此不能独立支持局部Tampered。PIM返回一个独立候选c4（bbox [767, 74, 1000, 318]），响应0.925（区域响应很强），但该区域位于图像左下角，为人物手臂和吊篮边缘，原图中该区域自然，无可见编辑痕迹。PIM的高响应与TruFor的c1、c2、c3无同区交叠，且PIM的响应区域与TruFor的候选区域不同，必须分别评价。PIM的高响应区域无具体同区反证，但原图内容自然，无可见编辑痕迹。因此，PIM的高响应不能独立支持局部Tampered，且与TruFor的候选无同区支持。综合所有证据，局部编辑调查已充分，无进一步调用必要。 |
| C | Fake/Tampered | probe→trufor→pim | [[767, 74, 1000, 318]] | 3 | 否 | PROBE 返回整图 AI 生成概率 0.7106（[0.6, 0.8) 区间），支持整体为 Fake。TruFor 候选 c1（[235, 455, 388, 611]）响应 0.708（区域响应中等），同区可靠性 0.396（偏低），未达强候选标准。PIM 在独立区域 c4（[767, 74, 1000, 318]）发现强响应（0.925，区域响应很强），覆盖 TruFor 未覆盖区域，且无具体同区反证。PIM c4 为独立候选，不与 TruFor c1 同区，不能写成同区共同支持。但 PIM c4 有效，支持局部 Tampered。整体 Fake 由 PROBE 支持，局部 Tampered 由 PIM c4 支持，且无具体同区反证。调查目标已充分覆盖，无进一步调查需求。 |

- A/B 对照结论：A（probe→trufor，无PIM）TruFor 面部非强→判 Not tampered；B（probe→trufor→pim）召回了 PIM 独立 c4 0.925，但明确该区域为手臂/吊篮边缘、原图自然无编辑，判 Not tampered；C 采纳 PIM c4 独立强响应判 Tampered。C 为新增 FP，直接由 §14.151/§14.150 提示“PIM 独立强响应证据充分时可独立支持 Tampered/可更新 bbox”触发，模型用其替代了 B 的内容合理性审查。

**7) 正反例配对与如何在减误报同时保留隐性编辑检出**

| 正例样本 | 结果(真值Tampered) | 顺序 | 最终bbox | 采纳候选/bbox | TruFor响应/可靠性 | PIM响应 | 强度/同区 | 配对说明 |
|---|---|---|---|---|---|---|---|---|
| autosplice__63067__edited | Fake/Tampered | probe→trufor→pim | [197, 47, 951, 934] | c4:[197, 47, 951, 934] | TruFor —/— | PIM 0.941 | strong=是 dual=否 IoU=— | 同类“PIM 单专家强候选”正例：PIM c4 0.941 覆盖真实编辑对象（头盔区域），最终正确 Tampered；仅有 PIM 高响应并不能区分两者，需结合原图对象/编辑语义。 |
| columbia__canonxt_kodakdcs330_sub_19__edited | Fake/Tampered | trufor→pim | [454, 708, 766, 1000] | c1:[454, 708, 766, 1000] | TruFor 0.988/0.981 | PIM 0.964 | strong=是 dual=是 IoU=0.973 | 双强同区正例（TruFor 0.988/0.981+PIM 0.964），PIM 不是孤立强响应。 |

- 减少误报同时保留检出的建议：提示/PIM 证据投递中要求 PIM 单专家强候选必须同时给出具体内容级编辑证据（不是外观自然/无痕迹反证），并在 AI 生成图（高 PROBE Fake）上对皮肤、人体、大面积前景等常见生成伪影提高怀疑/优先 Uncertain；SFT 正反例覆盖 PIM-only 强但区域为正常主体 vs 真实替换对象。


#### 1.2.8 `mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95`

- 数据/真值：MNW/ByteDance_Seedream_v4；GT **Fake/Not tampered**；C 输出 **Fake/Tampered**；顺序 `probe→trufor→pim`；专家调用 3，模型轮次 8；图像 `/root/autodl-tmp/innovation_project/dataset/mnw_div2k/inputs/jpeg_q95/Fake/ByteDance_Seedream_v4/ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc.jpg`（尺寸 [2048, 2048]）。
- 产物：原图 `/root/autodl-tmp/innovation_project/dataset/mnw_div2k/inputs/jpeg_q95/Fake/ByteDance_Seedream_v4/ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc.jpg`；TruFor/PIM artifact 路径：`{"probe": ["traces/evidence/session_20261219_180825_ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc/region_E-6284a22ed9.png"], "trufor": ["traces/evidence/session_20261219_180825_ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc/model_original_crop_E-363b69b5e0.png", "traces/evidence/session_20261219_180825_ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc/anomaly_map_E-363b69b5e0.png", "traces/evidence/session_20261219_180825_ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc/confidence_map_E-363b69b5e0.png"], "pim": ["traces/evidence/session_20261219_180825_ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc/model_original_crop_E-0b9d1350e7.png", "traces/evidence/session_20261219_180825_ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc/anomaly_map_E-0b9d1350e7.png"]}`。

**1) 模型最初观察与首调专家理由**

- 首轮 Visual Observation：一位穿着黑色燕尾服、白色衬衫和领结的男性，面带微笑，背景为暖黄色调的室内环境，有柔和的灯光和模糊的墙壁装饰。整体画面构图对称，光线均匀，人物面部细节清晰，服装纹理自然，无明显可见的编辑痕迹或异常边缘。
- 首轮 Suspected Anomalies：none
- 首轮 Suspected Region：none
- 首轮 Tool Target & Hypothesis：鉴于无明显局部疑点，且主要怀疑整图生成或全局纹理/语义异常，优先调用 PROBE 进行整图真伪评估。
- 实际首调：`probe`，模型首轮输出 call：[{"tool": "probe", "bbox": null, "raw": "<call_probe></call_probe>"}]。

**2) TruFor 与 PIM 返回（候选响应/可靠性/位置/画面内容）**

- 画面内容：2048×2048 Seedream 生成的燕尾服男性半身像（PROBE 0.995）；面部、领结、西装边缘为生成主体，无局部编辑真值。
- 专家返回概括：顺序 probe→trufor→pim。TruFor 自有 c1 [269,465,584,766]（y269-584,x465-766，面部/上身/服装，注：合并后候选 bbox 为 [133,455,584,766]）响应0.719、可靠性0.337（非强）；其余 TruFor c2/c3 响应0.749/0.352、0.637/0.357（非强）。PIM 热图整张脸/头部大红，独立高响应 bbox [133,455,961,841]，在合并 c1 区域响应0.955（PIM强档≥0.90）；两热区 IoU 仅0.412（交叠 bbox [269,465,481,667]）。
| 候选 | bbox [ymin,xmin,ymax,xmax] | 来源 | TruFor均值 | TruFor可靠性 | PIM均值 | 强候选 | 同区 | 同区IoU | 与最终bbox IoU | 实际对应最终bbox(IoU≥0.5) | controller cited_in_final(宽口径) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| c1 | [133, 455, 584, 766] | pim/trufor | 0.719 | 0.337 | 0.955 | 是 | 是 | 0.412 | 0.558 | 是 | 是 |
| c2 | [637, 786, 1000, 909] | trufor | 0.749 | 0.352 | — | 否 | 否 | — | 0 | 否 | 是 |
| c3 | [438, 419, 537, 508] | trufor | 0.637 | 0.357 | — | 否 | 否 | — | 0.027 | 否 | 是 |

- PIM 请求区域：未提供 bbox；prior_candidate_regions=[{"candidate_id": "c1", "bbox": [269, 465, 584, 766], "source": "prior_trufor_candidate", "mean_response": 0.362043, "peak_response": 0.992157, "high_response_fraction": 0.342518, "high_response_pixels": 136310, "same_region_support": true, "same_region_support_basis": "same-region merged candidate (mask IoU=0.4118)"}, {"candidate_id": "c2", "bbox": [637, 786, 1000, 909], "source": "prior_trufor_candidate", "mean_response": 0.25078, "peak_response": 0.552941, "high_response_fraction": 0.055999, 。
- PIM 独立候选：[]
- PIM 全图实际高响应：{"bbox_normalized_1000": [133, 455, 961, 841], "peak_response": 0.992157, "high_response_pixels_global": 261727, "has_high_response": true}

**3) 是否真正同区 / 是否混用不同候选区域**

- 结论：部分重叠并合并为 c1（IoU 0.412）；模型称“同区响应”并引用重叠，但空间重叠仅弱/部分，且 TruFor 可靠性低。模型没有把完全无关区域硬说成同区，但把弱重叠当强同区互证。

**4) 模型解释、采纳轮次与关键原始输出**

- 首次在正式 verdict JSON 输出 `local_manipulation=Tampered` 的轮次：turn 7；关键原始输出：整体真伪：PROBE 返回 0.9950（高分段），显著支持整体 Fake。局部内容编辑：PIM 返回的 c1 候选区域（[133, 455, 481, 680]）响应 0.955（区域响应很强），与 TruFor 的 c1 候选区域（[269, 465, 584, 766]）在 [269, 465, 481, 667] 区域有显著重叠（mask IoU 0.412），且 PIM 响应强度高，TruFor 响应虽中等但同区可靠性偏低。PIM 无独立可靠性图，高响应不等同于高可靠性，但强 PIM 响应与 TruFor 响应重叠，且无具体同区反证，可支持局部 Tampered。无具体未解决疑点，调查可结束。
- finish_investigation 理由（共 2 次）：T2: 整体真伪：PROBE 返回 0.9950（高分段），显著支持整体 Fake。局部内容编辑：尚未测量，但根据规则，即使整体 Fake 已确认，仍需调查局部编辑。当前无可见局部异常，但局部编辑可能肉眼难辨，需调用 TruFor 或 PIM 进行局部内容编辑检测。调查可结束，因 PROBE 已提供强证据支持整体 Fake，且局部调查仍需完成，但当前无具体局部疑点，可先结束调查，后续若需进一步确认局部编辑可再调用专家。 || T6: 整体真伪：PROBE 返回 0.9950（高分段），显著支持整体 Fake。局部内容编辑：PIM 返回的 c1 候选区域（[133, 455, 481, 680]）响应 0.955（区域响应很强），与 TruFor 的 c1 候选区域（[269, 465, 584, 766]）在 [269, 465, 481, 667] 区域有显著重叠（mask IoU 0.412），且 PIM 响应强度高，TruFor 响应虽中等但同区可靠性偏低。PIM 无独立可靠性图，高响应不等同于高可靠性，但强 PIM 响应与 TruFor 响应重叠，且无具体同区反证，可支持局部 Tampered。无具体未解决疑点，调查可结束。
- 最终 reasoning：整体真伪：PROBE 返回 0.9950（高分段），显著支持整体 Fake。局部内容编辑：PIM 返回的 c1 候选区域（[133, 455, 481, 680]）响应 0.955（区域响应很强），与 TruFor 的 c1 候选区域（[269, 465, 584, 766]）在 [269, 465, 481, 667] 区域有显著重叠（mask IoU 0.412），且 PIM 响应强度高，TruFor 响应虽中等但同区可靠性偏低。PIM 无独立可靠性图，高响应不等同于高可靠性，但强 PIM 响应与 TruFor 响应重叠，且无具体同区反证，可支持局部 Tampered。无具体未解决疑点，调查可结束。
- 模型如何解释/问题：分类：PIM 强响应+弱同区重叠+低 TruFor 可靠性被过度融合；生成人脸/服装的专家误报被当作编辑。模型明确知道 TruFor 可靠性偏低、PIM 无可靠性图，仍以 PIM 0.955 + 弱重叠 + 无同区反证支持 Tampered。

**5) 响应来源与现有证据能否支持解释**

- 来源判断：专家对 AI 生成人脸/头部/西装边缘的自身误报/生成伪影；非局部编辑。
- 证据支持度：不足以支持编辑：最终区域为生成人物完整头部/上身，TruFor 可靠性0.337低且重叠IoU0.412；PIM 强响应在生成人脸常见高响应区。

**6) 对照正式 main（A）与 §14.149（B）**

| 组 | 结果 | 顺序 | 最终区域 | 专家调用 | 校验失败 | Reasoning 摘录 |
|---|---|---|---|---|---|---|
| A | Fake/Not tampered | probe→trufor | [] | 2 | 否 | PROBE 工具返回的原始分数为 0.995019，位于 [0.8, 1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其高值在项目验证数据上表现良好（AUROC 0.986），且其方向明确为“higher_is_fake”。此分数不等同于“整图由 AI 生成”，也不排除局部编辑，但其高值足以作为整体 Fake 的证据。局部工具 trufor 返回的图级异常分数为 0.1224（图级异常信号很弱），且其三个自有候选（c1、c2、c3）的响应均处于“区域响应中等”，同区可靠性均偏低（0.337–0.357），未达到强候选标准（TruFor 强候选需响应≥0.75 且可靠性≥0.60）。这些候选区域（如 c1 [269, 465, 584, 766]）在原图中均为服装或背景区域，无明显内容编辑痕迹，且未见具体结构（如水印、logo、文字或已有物体边界）能解释其位置和形状。因此，trufor 的证据不足以支持局部 Tampered，局部结论应为 Not tampered。但整体 Fake 的结论仍由 PROB… |
| B | Fake/Tampered | probe→trufor→pim | [[133, 455, 481, 680]] | 3 | 否 | 整体真伪目标：PROBE返回高分（0.9950，[0.8,1.0]区间），强烈支持整图AI生成嫌疑，足以支持整体Fake结论。局部内容编辑目标：PIM返回高响应候选c1（响应0.955，区域响应很强，bbox [133, 455, 481, 680]），该区域在原图中对应人物上半身（包括面部、领结、西装肩部），无可见结构能解释热区；TruFor返回候选c1（响应0.719，区域响应中等，bbox [269, 465, 584, 766]），与PIM的热区在[269, 465, 481, 667]区域有显著重叠（mask IoU=0.412），形成同区响应。PIM的高响应区域覆盖了TruFor的候选区域，且无具体原图结构能解释热区，可支持局部Tampered。由于PROBE已支持整体Fake，局部Tampered的证据（PIM和TruFor的同区响应）可独立支持局部Tampered，无需先肉眼看出改了什么或确定编辑手法。因此，局部编辑目标已得到有效调查，且有具体区域（c1）支持局部Tampered。  剩余工具（无）已全部调用，且现有证据已足够支持整体Fake和局部Tampered。因… |
| C | Fake/Tampered | probe→trufor→pim | [[133, 455, 481, 680]] | 3 | 否 | 整体真伪：PROBE 返回 0.9950（高分段），显著支持整体 Fake。局部内容编辑：PIM 返回的 c1 候选区域（[133, 455, 481, 680]）响应 0.955（区域响应很强），与 TruFor 的 c1 候选区域（[269, 465, 584, 766]）在 [269, 465, 481, 667] 区域有显著重叠（mask IoU 0.412），且 PIM 响应强度高，TruFor 响应虽中等但同区可靠性偏低。PIM 无独立可靠性图，高响应不等同于高可靠性，但强 PIM 响应与 TruFor 响应重叠，且无具体同区反证，可支持局部 Tampered。无具体未解决疑点，调查可结束。 |

- A/B 对照结论：A（probe→trufor，无PIM）认为 TruFor 三个候选均非强且位于服装/背景，判 Fake/Not tampered；B（probe→trufor→pim）与 C 同样被 PIM 0.955+IoU0.412 说服判 Fake/Tampered（B 已 FP）；C 延续同类错误，属 B 遗留而非 C 新增；A 因未调 PIM 避开。

**7) 正反例配对与如何在减误报同时保留隐性编辑检出**

| 正例样本 | 结果(真值Tampered) | 顺序 | 最终bbox | 采纳候选/bbox | TruFor响应/可靠性 | PIM响应 | 强度/同区 | 配对说明 |
|---|---|---|---|---|---|---|---|---|
| autosplice__41587__edited | Fake/Tampered | probe→trufor→pim | [742, 0, 1000, 193] | c1:[680, 0, 1000, 193] | TruFor 0.877/0.777 | PIM 0.849 | strong=是 dual=是 IoU=0.622 | 正例双强同区：TruFor 0.877/0.777（满足强档）与 PIM 0.849，IoU 0.622，真实黄色出租车区域插入。 |
| autosplice__44747__edited | Fake/Tampered | probe→trufor→pim | [641, 370, 887, 544] | c1:[641, 370, 887, 547] | TruFor 0.903/0.814 | PIM 0.918 | strong=是 dual=是 IoU=0.898 | 双强同区正例 IoU 0.898、TruFor 可靠性0.814；与 dfe5 的低可靠性0.337/低IoU0.412形成对照。 |

- 减少误报同时保留检出的建议：融合规则需区分“有重叠”与“同区强支持”：TruFor 可靠性<0.60时，PIM 强响应加低 IoU 不应自动升级；要求更高重叠/更强 TruFor 或具体内容变化；PIM 对生成人脸的强响应需要校准/抑制。


### 1.3 全部正例配对汇总（证据特征相似、真实编辑且成功检出）

| 正例 | 顺序 | 最终bbox | 最终对应候选 | TruFor响应/可靠性 | PIM响应 | strong | dual | 同区IoU | 候选-最终IoU | Reasoning 摘录 |
|---|---|---|---|---|---|---|---|---|---|---|
| autosplice__44747__edited | probe→trufor→pim | [641, 370, 887, 544] | c1 bbox=[641, 370, 887, 547] | 0.903/0.814 | 0.918 | 是 | 是 | 0.898 | 0.983 | PROBE 返回高分（0.9604，[0.8,1.0] 高分段）支持整体为 Fake，证据充分。 TruFor 返回图级异常分数 0.9973（图级异常信号很强），主要候选 c1（bbox [641, 370, 887, 544]）响应 0.903（区域响应很强），同区可靠性 0.814（高），满足强候选标准（响应≥0.75 且可靠性≥0.60）。 PIM 返回主要候选 c1（bbox [641, 375, 883, 547]）响应 … |
| autosplice__41587__edited | probe→trufor→pim | [742, 0, 1000, 193] | c1 bbox=[680, 0, 1000, 193] | 0.877/0.777 | 0.849 | 是 | 是 | 0.622 | 0.806 | 整体真伪：PROBE 返回原始分数 0.0027（低分段），方向为 Real，显著削弱整图 AI 生成嫌疑，支持整体为真实拍摄。局部编辑：TruFor 返回强候选 c1（响应 0.877，同区可靠性 0.777），PIM 返回同区响应（响应 0.849，mask IoU 0.622），两者响应区域重叠，且无具体同区反证（原图中无水印、文字、反射或自然边缘结构能解释该热区）。根据规则，强 TruFor 响应+高同区可靠性且无具体同区反证… |
| autosplice__63067__edited | probe→trufor→pim | [197, 47, 951, 934] | c4 bbox=[197, 47, 951, 934] | —/— | 0.941 | 是 | 否 | — | 1 | PROBE 已测量并返回原始分数 0.9419，位于 [0.8,1.0] 高分段，显著高于 0.5 阈值，方向为“AI 生成”，支持整体 Fake 判定。该分数为整图真伪评估，不涉及局部编辑，且其高分不排斥局部编辑的存在。  局部调查已测量：TruFor 返回图级异常分数 0.2783（图级异常信号偏弱），主要候选 c1 响应 0.605（区域响应中等），同区可靠性 0.551（中等），bbox [382, 184, 499, 461… |
| columbia__canonxt_kodakdcs330_sub_19__edited | trufor→pim | [454, 708, 766, 1000] | c1 bbox=[454, 708, 766, 1000] | 0.988/0.981 | 0.964 | 是 | 是 | 0.973 | 1 | TruFor 在 [454, 708, 766, 1000] 检测到强候选异常（响应 0.988，可靠性 0.981），PIM 在 [454, 711, 766, 1000] 检测到强候选异常（响应 0.964），两者热区高度重叠（IoU 0.973），可视为同区响应。原图中该区域存在与主体植物叶片纹理和边缘不一致的绿色叶片，虽无明显编辑痕迹，但强专家证据足以支持局部 Tampered。整体真相未测量，但局部编辑证据已充分，无需再调用… |
| columbia__canonxt_kodakdcs330_sub_11__edited | trufor | [264, 692, 630, 973] | c1 bbox=[264, 692, 630, 973] | 0.993/0.988 | — | 是 | 否 | — | 1 |  |
| columbia__canong3_kodakdcs330_sub_04__edited | trufor | [0, 0, 620, 535] | c1 bbox=[0, 0, 620, 535] | 0.989/0.923 | — | 是 | 否 | — | 1 | 全局证据：PROBE 未调用，无直接证据支持整体 AI 生成，但局部编辑证据已足够支持总体 Fake。局部证据：TruFor 返回强候选 c1 [0, 0, 620, 535]，区域响应 0.989，同区可靠性 0.923，无具体同区反证，支持局部 Tampered。视觉观察中孔洞内景物与背景墙壁的融合异常、透视不一致、阴影不自然、边缘“硬边”和“断裂”感，与 TruFor 高响应区域高度吻合，进一步支持局部编辑嫌疑。现有证据已足够支… |
| eb_gen_081_ostrich__edited | trufor→pim | [429, 344, 646, 615] | c1 bbox=[408, 298, 670, 640] | 0.746/0.474 | 0.804 | 否 | 是 | 0.626 | 0.656 | TruFor 与 PIM 均在鸵鸟主体区域 [429, 344, 646, 615] 返回高响应（TruFor 响应 0.746，PIM 响应 0.804），且响应区域高度重叠（IoU=0.626），支持局部内容编辑。视觉疑点包括鸵鸟羽毛与背景融合异常、脚部阴影不连贯、犬类动物形态与阴影重复或缺失，与高响应区域高度重合。虽然 TruFor 的 strong_candidate 为 false（响应 0.746 < 0.75，可靠性 0… |
| eb_gen_026_bird__edited | trufor→pim | [63, 0, 1000, 823] | c1 bbox=[63, 0, 1000, 823] | 0.744/0.414 | — | 否 | 否 | — | 1 | TruFor在鸟形生物区域（[63, 0, 1000, 823]）检测到中等响应（0.744）和中等可靠性（0.414），但未达强档。PIM在右下角“Imagen”水印区域（[946, 856, 992, 991]）检测到高响应（0.9725），该区域与TruFor的c2候选（[944, 854, 1000, 991]）高度重合（IoU 0.826），且TruFor在该区域响应明显（0.815）且同区可靠性较高（0.635）。该区域在… |
| eb_gen_016_letter_style_real__edited | trufor→pim | [360, 455, 578, 672] | c2 bbox=[360, 455, 588, 674] | 0.786/0.432 | 0.81 | 否 | 是 | 0.884 | 0.947 | 局部编辑证据：TruFor 与 PIM 均在 [360, 455, 578, 672] 区域检测到高响应，且该区域覆盖向日葵与字母“ra”交界处，原图中该区域存在视觉异常（花瓣边缘过于平滑、阴影过渡不自然），符合局部编辑特征。PIM 的高响应（peak 0.949）进一步支持该区域为编辑热点。虽然 TruFor 的同区可靠性为 0.432（中等），PIM 无可靠性图，但结合原图内容与专家响应，该区域存在局部编辑嫌疑。  根据项目规则，… |


### 1.4 A/B/C 8张误报集合与变化

| 组 | 未编辑局部FP数 | 样本列表 |
|---|---|---|
| A | 3 | genimage__SD15__836_sdv5_00039__q95、mnw__Real__DIV2K_valid_HR__0857__q95、eb_gen_081_ostrich__original |
| B | 6 | genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95、genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95、genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95、mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95、eb_gen_045_letter_style_outdoor__original、eb_gen_016_letter_style_real__original |
| C | 8 | genimage__SD15__836_sdv5_00039__q95、genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95、genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95、mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95、mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95、eb_gen_081_ostrich__original、eb_gen_026_bird__original、eb_gen_016_letter_style_real__original |

- 交集/差异：C 的 8 张中，`SD15` 与 `eb081 original` 也是 A 的 FP（A 无水位/水印排除），`dfe5` 与 `eb016 original` 也是 B 的 FP；`9e37`、`62b`、`Firefly 20af`、`eb026 original` 为 C 新增 FP（B 未 FP，A 未 FP）；B 的 `Glide`、`eb70`、`3aac`、`eb045 original` 在 C 中不再是局部 FP。说明 C 没有简单继承 A/B 的误差集合：§14.150/§14.151 的首调局部、强 TruFor 独立支持、同区非强互证、PIM 独立强支持规则在提升采纳/局部召回的同时引入了新的 FP 类型。

### 1.5 误报机制归因矩阵

| 机制 | 8张案例与证据 |
|---|---|
| 局部专家自身产生高响应（水印/自然主体/生成伪影） | SD15（TruFor镜框0.776/0.650）、62b（TruFor 0.840/0.474 + PIM0.853）、Firefly（PIM手臂0.925）、dfe5（PIM人脸0.955）、eb081/026/016 original（水印TruFor0.873-0.896/PIM0.818-0.902）、9e37（PIM黄椅0.817/TruFor弱） |
| 模型误读响应强度/可靠性 | eb016 original（PIM请求区域均值0.400/高响应占比0.409被描述为支持；PIM强档需≥0.90）；其余多数样本模型引用了数值本身，问题是对非强/弱重叠的充分性误判（62b/dfe5）或同区定义误用（dfe5 IoU0.412称同区支持） |
| 模型错误融合不同区域证据 | 9e37（请求区域PIM零响应，PIM c1在区外黄椅，TruFor c4/c5区外；最终bbox与两专家均不重叠仍用两证据）；dfe5（弱重叠IoU0.412被当同区强支持）；Firefly/eb081/eb026/016（PIM与TruFor不同/同区但实质是独立候选或水印，模型表述边界需区分） |
| 模型将整图生成伪影误认为后续局部编辑 | SD15（AI生成太阳镜边缘）、Firefly（生成自拍手臂）、dfe5（生成人脸/上身）、eb016 original（生成器水印误当后期添加）；62b为真实照片自然主体高响应（非生成伪影） |
| 模型知道存在其他合理解释仍过度采纳 | eb081 original（PIM planning已写右下角Parti ImagenSR水印仍采纳）、eb016 original（明确看到Imagen水印但称可能后期添加）、Firefly（B正确指出手臂自然无编辑；C忽略）、9e37（模型自己承认两工具均不覆盖请求区域仍凭视觉判Tampered） |
| 模型视觉/空间坐标错误 | 9e37（Suspected Region标黄椅但bbox落白椅；PIM实际在黄椅却称区外；最终bbox无工具支持）；eb026 original（最终称无水印，实际右下角Imagen清晰可见） |

- 小结：8 张中没有一张能由真实局部编辑解释；专家高响应分布在 **水印3张（081/026/016 original）**、**生成人物/前景伪影3张（SD15/Firefly/dfe5）**、**真实照片自然显著物体2张（9e37/62b）**。模型侧的核心放大器是 §14.151 深判 CN_DEEP 对强 TruFor/非强同区/PIM 独立强的宽泛采纳规则、模型对水印的视觉漏识/误读，以及最后区域 grounding 只验证 evidence_id 不验证 bbox 高响应。

## 2. 完整60图提前停止调查与主动补测统计

**统计口径：** 基于 C 完整60 `phase_turn_records`/`phase_transitions`/`finish_investigation`/`investigation_snapshots`，仅统计 `call_outcome=measured`（排除 duplicate_skipped 重复调用）；“首次 finish”为首个 `finish_investigation` 动作；“首裁前”为首个 `formal_verdict` 之前；“LAST CHECK 返回后补测”为首个 `last_check_return_to_investigation` 之后的实际专家调用；结论改善/退化按相对真值的首次正式裁决→最终结果正确性判断。

### 2.1 首调后直接结束调查（首次 finish 前仅 1 次专家调用）

| 首调专家 | 首次 finish 前只有 1 次调用（即首调后直接 finish） | 备注 |
|---|---|---|
| PROBE | 34/60 | 其中 33 例随后被 LAST CHECK/复核拉回补测局部专家，仅 1 例最终从未测局部：['genimage__Midjourney__303_midjourney_198__q95'] |
| TruFor | 2/60 | `columbia__canonxt_kodakdcs330_sub_11__edited`、`columbia__canong3_kodakdcs330_sub_04__edited`；强 TruFor 0.99+ 且最终正确 Tampered（合理提前结束） |
| PIM | 0/60 | 无；3 例 PIM 首调均先补调 TruFor（其中 1 例还补 PROBE）才 finish |
| 合计 | 36/60 | 首调后立即 finish 共36例；其中34例为 PROBE-only |

- 首次 finish 全部 60 例的调用数分布：{"1": 36, "2": 15, "3": 9}（注：首裁前调用分布为 `pre_first_formal_call_distribution`，见下）。
- 首调 PROBE 的 42 例中，34 例（81.0%）首次 finish 仅测 PROBE；首调 TruFor 的 15 例中 2 例（13.3%）首次 finish 仅测 TruFor（0.99+ 强候选合理）；首调 PIM 的 3 例中 0 例仅测 PIM。

### 2.2 首次正式裁决前的自主第2/第3次专家调用

| 首裁前有效专家调用次数 | 样本数 |
|---|---|
| 1 | 36 |
| 2 | 15 |
| 3 | 9 |

- 首裁前 ≥2 次调用共 **24** 例，≥3 次共 9 例。
- 首裁前 2 次调用样本（15）：`genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95`:probe→trufor、`genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95`:pim→trufor、`genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`:trufor→pim、`mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95`:trufor→pim、`mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95`:trufor→pim、`mnw__Real__DIV2K_valid_HR__0858__q95`:probe→trufor、`mnw__Real__DIV2K_valid_HR__0824__q95`:trufor→pim、`mnw__Real__DIV2K_valid_HR__0808__q95`:probe→trufor、`autosplice__55762__edited`:trufor→pim、`columbia__canonxt_kodakdcs330_sub_19__edited`:trufor→pim、`columbia__canong3_kodakdcs330_sub_18__edited`:trufor→pim、`columbia__canong3_kodakdcs330_sub_13__edited`:trufor→pim、`eb_gen_081_ostrich__edited`:trufor→pim、`eb_gen_026_bird__edited`:trufor→pim、`eb_gen_016_letter_style_real__edited`:trufor→pim
- 首裁前 3 次调用样本（9）：`mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95`:probe→trufor→pim、`mnw__Real__DIV2K_valid_HR__0857__q95`:probe→trufor→pim、`autosplice__51724__authentic`:pim→trufor→probe、`autosplice__51724__edited`:trufor→pim→probe、`eb_gen_045_letter_style_outdoor__edited`:probe→trufor→pim、`eb_gen_026_bird__original`:trufor→pim→probe、`eb_gen_016_letter_style_real__original`:probe→trufor→pim、`eb_gen_024_cat__edited`:pim→trufor→probe、`eb_gen_110_gecko__edited`:probe→trufor→pim

### 2.3 首次 finish/首次正式裁决时的目标测量缺口与疑点

| 首次 finish 状态 | 样本数 | 说明 |
|---|---|---|
| 整体 Measured / 局部 Unmeasured（仅全局证据） | 34 | 其中 24/60 在首裁前无局部测量却输出明确局部标签（definite Not tampered；不含 Uncertain）；33 例后被 LAST CHECK 返回补局部 |
| 整体 Unmeasured / 局部 Measured（仅局部证据） | 14 | 首裁前无 PROBE；其中 8 例为 edited 强局部 Tampered 最终正确，9e37/3aac/0824 全程未调用 PROBE，sub13 后经 LAST CHECK 调用 PROBE，Firefly150/Google 后调用 PROBE |
| 两维均 Measured | 12 | 其中首次正式裁决局部仍 Uncertain 的 4 例：autosplice__51724__authentic、autosplice__51724__edited、eb_gen_024_cat__edited、eb_gen_110_gecko__edited |

- 首次正式裁决时两维均已测 12/60；无局部测量却给明确局部标签 24/60；无整体测量却给明确总体标签 9/60。
- 仅局部证据（首次 finish 时整体未测）的 14 例与最终结果：

| 样本 | 首裁前局部工具 | 后来调用 PROBE？ | 最终标签 | 最终对/错 | 最终顺序 |
|---|---|---|---|---|---|
| genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95 | pim→trufor | 否 | Fake/Tampered | wrong/wrong | ['pim', 'trufor'] |
| genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95 | trufor→pim | 否 | Uncertain/Uncertain | abstain/abstain | ['trufor', 'pim'] |
| mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95 | trufor→pim | 是 | Fake/Not tampered | correct/correct | ['trufor', 'pim', 'probe'] |
| mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95 | trufor→pim | 是 | Fake/Not tampered | correct/correct | ['trufor', 'pim', 'probe'] |
| mnw__Real__DIV2K_valid_HR__0824__q95 | trufor→pim | 否 | Uncertain/Uncertain | abstain/abstain | ['trufor', 'pim'] |
| autosplice__55762__edited | trufor→pim | 否 | Fake/Tampered | correct/correct | ['trufor', 'pim'] |
| columbia__canonxt_kodakdcs330_sub_19__edited | trufor→pim | 否 | Fake/Tampered | correct/correct | ['trufor', 'pim'] |
| columbia__canonxt_kodakdcs330_sub_11__edited | trufor | 否 | Fake/Tampered | correct/correct | ['trufor'] |
| columbia__canong3_kodakdcs330_sub_18__edited | trufor→pim | 否 | Fake/Tampered | correct/correct | ['trufor', 'pim'] |
| columbia__canong3_kodakdcs330_sub_04__edited | trufor | 否 | Fake/Tampered | correct/correct | ['trufor'] |
| columbia__canong3_kodakdcs330_sub_13__edited | trufor→pim | 是 | Uncertain/Tampered | abstain/correct | ['trufor', 'pim', 'probe'] |
| eb_gen_081_ostrich__edited | trufor→pim | 否 | Fake/Tampered | correct/correct | ['trufor', 'pim'] |
| eb_gen_026_bird__edited | trufor→pim | 否 | Fake/Tampered | correct/correct | ['trufor', 'pim'] |
| eb_gen_016_letter_style_real__edited | trufor→pim | 否 | Fake/Tampered | correct/correct | ['trufor', 'pim'] |


### 2.4 LAST CHECK 返回调查与补测后的结论变化

| 指标 | 数值 | 说明 |
|---|---|---|
| LAST CHECK 返回调查 | 39 样本 / 50 次 | 无补测的返回样本：['genimage__Midjourney__303_midjourney_198__q95', 'mnw__Real__DIV2K_valid_HR__0808__q95'] |
| 返回后实际补测 | 37 样本 / 61 次 | 按工具：{'trufor': 33, 'pim': 25, 'probe': 3}；样本间可多次补测 |
| 补测后首次→最终（37样本）总体 | {'unchanged': 32, 'changed_noncorrect': 1, 'improved': 4} | 改善：['mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95', 'mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95', 'autosplice__41587__edited', 'eb_gen_081_ostrich__original'] |
| 补测后局部 | {'unchanged': 29, 'worsened': 1, 'changed_noncorrect': 3, 'improved': 4} | 改善：['mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95', 'autosplice__44747__edited', 'autosplice__41587__edited', 'autosplice__63067__edited']；退化：['genimage__SD15__836_sdv5_00039__q95']；非正确改写：['genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95', 'mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95', 'eb_gen_081_ostrich__original'] |
| 补测后 both | {'unchanged': 31, 'worsened': 1, 'improved': 5} | 改善：['mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95', 'mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95', 'autosplice__44747__edited', 'autosplice__41587__edited', 'autosplice__63067__edited']；退化：['genimage__SD15__836_sdv5_00039__q95'] |
| 全部60首裁→最终（含未补测） | {"overall": {"unchanged": 52, "changed_noncorrect": 2, "improved": 6}, "local": {"unchanged": 51, "worsened": 1, "changed_noncorrect": 4, "improved": 4}, "both": {"unchanged": 52, "worsened": 1, "improved": 7}} | 仅 1 例局部退化（SD15 FP），4 例局部改善 |

- 解读：LAST CHECK 补测把多个 edited 的局部漏检/不确定修正为正确 Tampered（44747 edited、41587 edited、63067 edited 局部由错→对；Google Imagen4 局部 Uncertain→Not tampered；Firefly 150 总体 Real→Fake）；但 SD15 在补测 TruFor 后由 Not tampered→Tampered（局部由对→错），62b/dfe5/eb081 original 则由 Uncertain 变成错误 Tampered（changed_noncorrect）。补测是双刃剑：在提升编辑召回的同时，§14.151 的强/同区/PIM 采纳规则把这些误报正式化。

### 2.5 重点停止案例与实际对话分析


#### 仅有局部证据就结束调查，整图证据缺失（题述 0824） — `mnw__Real__DIV2K_valid_HR__0824__q95`

- 结果：GT Real/Not tampered → 最终 Uncertain/Uncertain；顺序 `trufor→pim`；首调 trufor；首 finish turn 4（此前调用 `['trufor', 'pim']`）；首裁前调用 `trufor→pim`；LC返回 0，后补测 0；首裁 Uncertain/Uncertain → 最终 Uncertain/Uncertain。
- 分析：首轮视觉称船舵中心金属/木质过渡略不自然，首调 TruFor（bbox [330,280,670,780]，y330-670,x280-780）；TruFor c1 [413,198,459,325] 0.832/0.519（响应明显但可靠性中等，非强），其余候选弱；模型随后调 PIM 请求同区域，PIM 请求区 mean≈0.019/高响应0（不支持），独立 c4 [427,143,993,664] 0.596（接近阈值）；模型试图再次调 PIM 复核 c4，被控制器 repeat-tool 规则 skipped（工具重复不产生新测量）；turn4 直接 finish（整体明确写 No valid measurement...；局部写证据不确定），首裁 Uncertain/Uncertain；LAST CHECK 没有 coverage issue（overall=Uncertain 且无 PROBE 未被覆盖检查拦截），无返回；certainty 字段被校验一次后改 null，最终 Uncertain/Uncertain，synthesis 完整。问题归属：停止条件/双目标理解（B 提示“no requirement to measure both dimensions”+ C 模型把局限当结案理由）+ 覆盖检查缺口（A：未检查 Uncertain+未测整图）。
- 对话要点：T1 call_trufor: <call_trufor>[330, 280, 670, 780]</call_trufor> → 评估船舵中心区域是否存在局部内容编辑，如添加、删除、替换或重绘。 || T2 call_pim: <call_pim>[413, 198, 459, 325]</call_pim> → 针对 TruFor 检测到的高响应区域，使用 PIM 进行复核，确认是否存在局部内容编辑。 || T3 call_pim: <call_pim>[427, 143, 993, 664]</call_pim> → 针对 PIM 检测到的高响应区域，使用 PIM 进行复核，确认是否存在局部内容编辑。 || T4 finish_investigation: Cross-reference the expert findings with your visual observations. The original image shows a ship's wheel with a metal center and wooden spokes, with natural lighting and shadows. The TruFor tool detected a high-response region at [413, 198, 459, 325] with a mean response of 0.832 (strong regional response) and reliability of 0.519 (medium reliability). PIM, when called on the same region, found no high response (mean 0.01914, peak 0.152941, 0 high-response pixels), indicating no same-region su || T5 formal_verdict: verdict=Uncertain/Uncertain; Cross-reference the expert findings with your visual observations. The original image shows a ship's wheel with a metal center and wooden spokes, with natural lighting and shadows. The TruFor tool detected a high-response region at [413, 198, 459, 325] with a mean response of 0.832 (strong regional response) and reliability of 0.519 (medium reliability). PIM, when called on the same region, found no high response (mean 0.01914, peak 0.152941, 0 high-response pixels), indicating no same-region su || T6 formal_verdict: verdict=Uncertain/Uncertain; The overall verdict is Uncertain because the expert measurements are inconsistent: TruFor detected a high-response region with medium reliability, while PIM detected a different high-response region with a near-threshold response. This discrepancy prevents a definitive conclusion on local tampering. The visual observation does not show any obvious signs of local editing, but the expert measurements indicate potential local tampering. The issue of the extent of local editing is not a question tha
- 最终 reasoning：The overall verdict is Uncertain because the expert measurements are inconsistent: TruFor detected a high-response region with medium reliability, while PIM detected a different high-response region with a near-threshold response. This discrepancy prevents a definitive conclusion on local tampering. The visual observation does not show any obvious signs of local editing, but the expert measurements indicate potential local tampering. The issue of the extent of local editing is not a question that can be answered by a single expert, so the investigation can end now. The certainty must be null when the overall verdict is Uncertain.


#### 仅全局证据结束调查、局部未确认（重复 finish 绕过 LAST CHECK） — `genimage__Midjourney__303_midjourney_198__q95`

- 结果：GT Fake/Not tampered → 最终 Fake/Uncertain；顺序 `probe`；首调 probe；首 finish turn 2（此前调用 `['probe']`）；首裁前调用 `probe`；LC返回 1，后补测 0；首裁 Fake/Uncertain → 最终 Fake/Uncertain。
- 分析：首轮视觉自然、无具体异常，首调 PROBE 得 0.9998 支持整体 Fake；turn2 模型自述“局部调查尚未测量…需验证。当前无明确局部疑点…局部调查可结束”却直接 finish；首裁 Fake/Uncertain；LAST CHECK coverage_review 指出 local_uncertain_without_trufor，允许返回调查并建议 call_trufor/pim；模型 turn4 不调用任何局部工具，重复相同 finish 理由（仍写“局部调查未测量”），因 coverage issue_key 依据 evidence_key 去重，LAST CHECK 不再反馈；turn5 最终仍 Fake/Uncertain，coverage_check.status=failed、last_check_unresolved 记录 local_uncertain_without_trufor(not_repeated_same_evidence)，但 synthesis completed。问题归属：动作协议/停止条件（A：finish 无目标状态门控、去重导致未解决项被接受）+ 模型选择（C：拒绝补测且文本转述未测状态为最终结论）+ B 提示允许目标未测停止。
- 对话要点：T1 call_probe: 无明确局部疑点，主要怀疑整图生成或全局纹理/语义异常，首调 PROBE 判断整体真伪。 || T2 finish_investigation: PROBE 返回全局 AI 生成概率 0.9998（raw_band 高，[0.8,1.0]），强烈支持整图 AI 生成嫌疑，但其为图像级分类器输出，不校准本项目数据，且不决定局部编辑。局部调查尚未测量，图像无可见局部编辑痕迹，但 AI 生成图可能含后期局部编辑，需验证。当前无明确局部疑点，且 PROBE 已提供强全局证据，局部调查可结束。 || T3 formal_verdict: verdict=Fake/Uncertain; PROBE 返回全局 AI 生成概率 0.9998（raw_band 高），强烈支持整图 AI 生成嫌疑，但其为图像级分类器输出，不校准本项目数据，且不决定局部编辑。局部调查未测量，图像无可见局部编辑痕迹，但 AI 生成图可能含后期局部编辑，无证据支持或否定。当前无明确局部疑点，且 PROBE 已提供强全局证据，局部调查可结束。整体裁决基于 PROBE 高分，但局部未测量，故整体为 Fake，局部为 Uncertain。 || T4 finish_investigation: Overall truth: PROBE 返回高分（0.9998，raw_band 高），支持整图 AI 生成嫌疑，但未排除局部编辑。Local content editing: 无有效局部测量，图像无可见局部编辑痕迹，但 AI 生成图可能含后期局部编辑，无证据支持或否定。Concrete unresolved doubt: 无。Why ending: PROBE 已提供强全局证据，局部调查无有效测量且无可见疑点，AI 生成图可能含后期局部编辑但无证据支持，调查可结束。 || T5 formal_verdict: verdict=Fake/Uncertain; PROBE 返回全局 AI 生成概率 0.9998（raw_band 高），强烈支持整图 AI 生成嫌疑，但其为图像级分类器输出，不校准本项目数据，且不决定局部编辑。局部调查未测量，图像无可见局部编辑痕迹，但 AI 生成图可能含后期局部编辑，无证据支持或否定。当前无明确局部疑点，且 PROBE 已提供强全局证据，局部调查可结束。整体裁决基于 PROBE 高分，但局部未测量，故整体为 Fake，局部为 Uncertain。
- LAST CHECK checks：[{"turn": 3, "kind": "coverage_review", "issues": ["local_uncertain_without_trufor"], "after_check": "concluded_without_new_measurement", "allows_retest": true}]
- 最终 reasoning：PROBE 返回全局 AI 生成概率 0.9998（raw_band 高），强烈支持整图 AI 生成嫌疑，但其为图像级分类器输出，不校准本项目数据，且不决定局部编辑。局部调查未测量，图像无可见局部编辑痕迹，但 AI 生成图可能含后期局部编辑，无证据支持或否定。当前无明确局部疑点，且 PROBE 已提供强全局证据，局部调查可结束。整体裁决基于 PROBE 高分，但局部未测量，故整体为 Fake，局部为 Uncertain。


#### 局部-only且视觉幻觉/坐标错配（9e37） — `genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95`

- 结果：GT Real/Not tampered → 最终 Fake/Tampered；顺序 `pim→trufor`；首调 pim；首 finish turn 3（此前调用 `['pim', 'trufor']`）；首裁前调用 `pim→trufor`；LC返回 0，后补测 0；首裁 Fake/Tampered → 最终 Fake/Tampered。
- 分析：首轮视觉将右上黄椅描述为悬浮/无支撑，却把 Suspected Region 写成 [580,130,900,550]（对应左下白椅区域）；首调 PIM 在请求区无响应（mean0.0019/0），PIM independent c1 [141,634,628,892] 0.817 实际落在黄椅；模型接着调 TruFor 同一请求 bbox，c4 0.615/0.743、c5 0.530/0.814 均非强且不在请求区；turn3 finish 明确承认两工具均未覆盖请求区域，却以视觉“悬浮”作为明显编辑迹象，且称 PIM c1 与视觉异常内容相关；首裁 Fake/Tampered，LAST CHECK local_closing 发 tampered_without_strong_candidate（rewrite_only），turn5 维持 Fake/Tampered，最终 FP。问题归属：C 模型视觉/空间理解与跨区证据融合失败 + B 提示“不同区分别评价/无证据支持可视觉结合”边界不清 + A grounding 仅 evidence_id 回填使请求区无高响应仍通过。
- 对话要点：T1 call_pim: <call_pim>[580, 130, 900, 550] → 针对黄色椅子区域，检查是否存在局部内容编辑（如替换、重绘或生成式编辑），并定位异常区域。 || T2 call_trufor: <call_trufor>[580, 130, 900, 550] → 针对黄色椅子区域，检查是否存在局部内容编辑（如替换、重绘或生成式编辑），并提供异常图与可靠性图，以评估 PIM 未在请求区域复现异常的可靠性。 || T3 finish_investigation: 整体真伪：目前无任何工具测量整体真伪，PROBE 未被调用，无法判断图像是否为AI生成或整体真实。 局部编辑：PIM 在 [141, 634, 628, 892] 区域检测到高响应（mean_response=0.817），但该区域与请求区域 [580, 130, 900, 550] 不重合，且PIM在请求区域内未检测到高响应（mean=0.001873，peak=0.094118，高响应像素=0）。TruFor 在 [964, 334, 1000, 394] 区域检测到中等响应（mean_response=0.615，reliability=0.743），但该区域与请求区域不重合。两个工具的候选区域均未覆盖请求区域，且无同区交叠，无法形成同区共同支持。视觉观察显示黄色椅子悬浮于空中，无物理支撑，与背景石墙和围栏的透视关系不一致，边缘融合异常，缺乏真实接触阴影，这些是明显的局部编辑迹象。现有证据（PIM和TruFor）未在请求区域提供可靠支持，但视觉疑点明确，且PIM在其他区域的高响应（c1）与请求区域的视觉异常（悬浮椅子）在内容上相关，可能指向同一编辑操作。因此，局部编辑存在，但具体 || T4 formal_verdict: verdict=Fake/Tampered; 整体真伪：无任何工具测量整体真伪，PROBE 未被调用，无法判断图像是否为AI生成或整体真实。 局部编辑：PIM 在 [141, 634, 628, 892] 区域检测到高响应（mean_response=0.817），但该区域与请求区域 [580, 130, 900, 550] 不重合，且PIM在请求区域内未检测到高响应（mean=0.001873，peak=0.094118，高响应像素=0）。TruFor 在 [964, 334, 1000, 394] 区域检测到中等响应（mean_response=0.615，reliability=0.743），但该区域与请求区域不重合。两个工具的候选区域均未覆盖请求区域，且无同区交叠，无法形成同区共同支持。视觉观察显示黄色椅子悬浮于空中，无物理支撑，与背景石墙和围栏的透视关系不一致，边缘融合异常，缺乏真实接触阴影，这些是明显的局部编辑迹象。现有证据（PIM和TruFor）未在请求区域提供可靠支持，但视觉疑点明确，且PIM在其他区域的高响应（c1）与请求区域的视觉异常（悬浮椅子）在内容上相关，可能指向同一编辑操作。因此，局部编辑存在，但具体定位 || T5 formal_verdict: verdict=Fake/Tampered; 整体真伪：无任何工具测量整体真伪，PROBE 未被调用，无法判断图像是否为AI生成或整体真实。 局部编辑：PIM 在 [141, 634, 628, 892] 区域检测到高响应（mean_response=0.817），但该区域与请求区域 [580, 130, 900, 550] 不重合，且PIM在请求区域内未检测到高响应（mean=0.001873，peak=0.094118，高响应像素=0）。TruFor 在 [964, 334, 1000, 394] 区域检测到中等响应（mean_response=0.615，reliability=0.743），但该区域与请求区域不重合。两个工具的候选区域均未覆盖请求区域，且无同区交叠，无法形成同区共同支持。视觉观察显示黄色椅子悬浮于空中，无物理支撑，与背景石墙和围栏的透视关系不一致，边缘融合异常，缺乏真实接触阴影，这些是明显的局部编辑迹象。现有证据（PIM和TruFor）未在请求区域提供可靠支持，但视觉疑点明确，且PIM在其他区域的高响应（c1）与请求区域的视觉异常（悬浮椅子）在内容上相关，可能指向同一编辑操作。因此，局部编辑存在，但具体定位 || T6 closing_verdict: verdict=Fake/Tampered; 整体真伪：无任何工具测量整体真伪，PROBE 未被调用，无法判断图像是否为AI生成或整体真实。 局部编辑：PIM 在 [141, 634, 628, 892] 区域检测到高响应（mean_response=0.817），但该区域与请求区域 [580, 130, 900, 550] 不重合，且PIM在请求区域内未检测到高响应（mean=0.001873，peak=0.094118，高响应像素=0）。TruFor 在 [964, 334, 1000, 394] 区域检测到中等响应（mean_response=0.615，reliability=0.743），但该区域与请求区域不重合。两个工具的候选区域均未覆盖请求区域，且无同区交叠，无法形成同区共同支持。视觉观察显示黄色椅子悬浮于空中，无物理支撑，与背景石墙和围栏的透视关系不一致，边缘融合异常，缺乏真实接触阴影，这些是明显的局部编辑迹象。现有证据（PIM和TruFor）未在请求区域提供可靠支持，但视觉疑点明确，且PIM在其他区域的高响应（c1）与请求区域的视觉异常（悬浮椅子）在内容上相关，可能指向同一编辑操作。因此，局部编辑存在，但具体定位
- LAST CHECK checks：[{"turn": 4, "kind": "local_closing", "issues": ["tampered_without_strong_candidate"], "after_check": "concluded_without_new_measurement", "allows_retest": false}]
- 最终 reasoning：整体真伪：无任何工具测量整体真伪，PROBE 未被调用，无法判断图像是否为AI生成或整体真实。 局部编辑：PIM 在 [141, 634, 628, 892] 区域检测到高响应（mean_response=0.817），但该区域与请求区域 [580, 130, 900, 550] 不重合，且PIM在请求区域内未检测到高响应（mean=0.001873，peak=0.094118，高响应像素=0）。TruFor 在 [964, 334, 1000, 394] 区域检测到中等响应（mean_response=0.615，reliability=0.743），但该区域与请求区域不重合。两个工具的候选区域均未覆盖请求区域，且无同区交叠，无法形成同区共同支持。视觉观察显示黄色椅子悬浮于空中，无物理支撑，与背景石墙和围栏的透视关系不一致，边缘融合异常，缺乏真实接触阴影，这些是明显的局部编辑迹象。现有证据（PIM和TruFor）未在请求区域提供可靠支持，但视觉疑点明确，且PIM在其他区域的高响应（c1）与请求区域的视觉异常（悬浮椅子）在内容上相关，可能指向同一编辑操作。因此，局部编辑存在，但具体定位需结合视觉观察和专家证据综合判断。


#### 局部-only无 PROBE，两局部专家矛盾后 Uncertain — `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`

- 结果：GT Real/Not tampered → 最终 Uncertain/Uncertain；顺序 `trufor→pim`；首调 trufor；首 finish turn 3（此前调用 `['trufor', 'pim']`）；首裁前调用 `trufor→pim`；LC返回 0，后补测 0；首裁 Fake/Tampered → 最终 Uncertain/Uncertain。
- 分析：首调 TruFor→PIM（都未调 PROBE），首 finish 时整体 Unmeasured/local Measured；局部两专家响应非强且不一致，最终 Uncertain/Uncertain；未调用可用的 PROBE 补足总体目标。覆盖检查未因 overall=Uncertain 且整图未测触发。属于过早停止（A 覆盖缺口 + B 提示允许无测量两维）而非合理早停。
- 对话要点：T1 call_trufor: <call_trufor>[300, 400, 600, 700]</call_trufor> —— 该区域疑似存在局部编辑（如重绘或替换），需通过 TruFor 的局部异常检测和可靠性分析判断是否存在内容编辑。 || T2 call_pim: <call_pim>[0, 0, 470, 398]</call_pim> —— 该区域 TruFor 响应高但可靠性中等，需通过 PIM 的高响应图确认是否为局部编辑，PIM 仅返回异常图，无图像级分数和可靠性图，可提供更清晰的局部异常定位。 || T3 finish_investigation: TruFor 在无人机主体及接触地面区域（c1，[0, 0, 470, 398]）检测到高响应（0.820），但同区可靠性为中等（0.463）。PIM 在该区域未提供佐证（pim_region_check 显示高响应像素为 0），仅在其他区域（[465, 434, 598, 568]）有独立高响应（0.643），但该区域与 TruFor c1 无重叠。视觉上，该区域无明显接缝或重绘痕迹，但阴影与反射略显不自然，边缘有轻微模糊感，与 TruFor 的高响应区域重合。现有证据中，TruFor 的高响应区域虽可靠性中等，但无具体同区反证（如水印、文字、自然边缘等），且 PIM 未在该区域提供佐证，仅在其他区域有独立响应，不影响 TruFor c1 的独立性。根据规则，强 TruFor 响应+高同区可靠性+无具体同区反证可独立支持局部 Tampered，即使无可见编辑痕迹。当前 TruFor 响应虽未达强档（0.75），但可靠性中等（0.463），且无具体反证，可视为局部 Tampered 的可靠证据。整体而言，局部编辑证据已足够，无需继续调用 PROBE 或其他专家。 || T4 formal_verdict: verdict=Fake/Tampered; 全局证据：无有效测量，无法判断整体真伪。 局部编辑：TruFor 在无人机主体及接触地面区域（[0, 0, 470, 398]）检测到高响应（0.820），同区可靠性中等（0.463），PIM 未在该区域提供佐证，但无具体同区反证，可支持局部 Tampered。视觉上，该区域无明显接缝或重绘痕迹，但阴影与反射略显不自然，边缘有轻微模糊感，与 TruFor 高响应区域重合。根据规则，强 TruFor 响应+高同区可靠性+无具体同区反证可独立支持局部 Tampered，即使无可见编辑痕迹。当前 TruFor 响应虽未达强档（0.75），但可靠性中等（0.463），且无具体反证，可视为局部 Tampered 的可靠证据。整体而言，局部编辑证据已足够，无需继续调查。 || T5 formal_verdict: verdict=Uncertain/Uncertain; 局部编辑证据：TruFor 在无人机主体及接触地面区域（[0, 0, 470, 398]）检测到高响应（0.820），同区可靠性中等（0.463），虽未达强档（响应≥0.75 且可靠性≥0.60），但无具体同区反证（如水印、文字、自然边缘等）。PIM 未在该区域提供佐证，仅在其他区域（[465, 434, 598, 568]）有独立高响应（0.643），不影响 TruFor c1 的独立性。视觉上，该区域无明显接缝或重绘痕迹，但阴影与反射略显不自然，边缘有轻微模糊感，与 TruFor 高响应区域重合。根据规则，强 TruFor 响应+高同区可靠性+无具体同区反证可独立支持局部 Tampered，即使无可见编辑痕迹。当前 TruFor 响应虽未达强档（0.75），但可靠性中等（0.463），且无具体反证，可视为局部 Tampered 的可靠证据。除该非强候选外，无其他有效证据（如原图具体结构、同区或其他专家响应）足以支持局部编辑。根据规则，强候选只是证据强度标记，不直接决定标签；若保留 Tampered，需逐项引用候选的响应、可靠性、strong_candidate 与 strength || T6 formal_verdict: verdict=Uncertain/Uncertain; 局部编辑证据：TruFor 在无人机主体及接触地面区域（[0, 0, 470, 398]）检测到高响应（0.820），同区可靠性中等（0.463），虽未达强档（响应≥0.75 且可靠性≥0.60），但无具体同区反证（如水印、文字、自然边缘等）。PIM 未在该区域提供佐证，仅在其他区域（[465, 434, 598, 568]）有独立高响应（0.643），不影响 TruFor c1 的独立性。视觉上，该区域无明显接缝或重绘痕迹，但阴影与反射略显不自然，边缘有轻微模糊感，与 TruFor 高响应区域重合。根据规则，强 TruFor 响应+高同区可靠性+无具体同区反证可独立支持局部 Tampered，即使无可见编辑痕迹。当前 TruFor 响应虽未达强档（0.75），但可靠性中等（0.463），且无具体反证，可视为局部 Tampered 的可靠证据。除该非强候选外，无其他有效证据（如原图具体结构、同区或其他专家响应）足以支持局部编辑。根据规则，强候选只是证据强度标记，不直接决定标签；若保留 Tampered，需逐项引用候选的响应、可靠性、strong_candidate 与 strength
- LAST CHECK checks：[{"turn": 4, "kind": "local_closing", "issues": ["tampered_without_strong_candidate"], "after_check": "concluded_without_new_measurement", "allows_retest": false}]
- 最终 reasoning：局部编辑证据：TruFor 在无人机主体及接触地面区域（[0, 0, 470, 398]）检测到高响应（0.820），同区可靠性中等（0.463），虽未达强档（响应≥0.75 且可靠性≥0.60），但无具体同区反证（如水印、文字、自然边缘等）。PIM 未在该区域提供佐证，仅在其他区域（[465, 434, 598, 568]）有独立高响应（0.643），不影响 TruFor c1 的独立性。视觉上，该区域无明显接缝或重绘痕迹，但阴影与反射略显不自然，边缘有轻微模糊感，与 TruFor 高响应区域重合。根据规则，强 TruFor 响应+高同区可靠性+无具体同区反证可独立支持局部 Tampered，即使无可见编辑痕迹。当前 TruFor 响应虽未达强档（0.75），但可靠性中等（0.463），且无具体反证，可视为局部 Tampered 的可靠证据。除该非强候选外，无其他有效证据（如原图具体结构、同区或其他专家响应）足以支持局部编辑。根据规则，强候选只是证据强度标记，不直接决定标签；若保留 Tampered，需逐项引用候选的响应、可靠性、strong_candidate 与 strength_basis，并说明除该非强候选外还有哪些有效证据足以支持局部编辑。当前无足够证据支持局部 Tampered，应改为 Uncertain。


#### TruFor 返回后局部状态被误写为未测量、PIM 未调用 — `genimage__Wukong__425_wukong_image188__q95`

- 结果：GT Fake/Not tampered → 最终 Fake/Uncertain；顺序 `probe→trufor`；首调 probe；首 finish turn 2（此前调用 `['probe']`）；首裁前调用 `probe`；LC返回 1，后补测 1；首裁 Fake/Uncertain → 最终 Fake/Uncertain。
- 分析：首调 PROBE 高分；首 finish（局部未测）；LAST CHECK coverage_review 要求补局部，返回后模型调 TruFor（低分0.0315、无高响应候选）；finish#2 理由却写“局部编辑状态为未测量”，最终 reasoning 再次写“局部编辑状态为未测量…无其他专家可提供补充证据”（实际上 PIM 仍可调用且 local_investigation=Measured(trufor)），final local Uncertain。未调用 PIM，TruFor 低分本可支持 Not tampered（提示 RULES 也说明低分无高响应支持 Not tampered）。问题归属：C 模型对状态/低分语义误读 + B 停止文本；非合理早停。
- 对话要点：T1 call_probe: <call_probe></call_probe> || T2 finish_investigation: PROBE 返回的原始分数为 0.999958，位于 [0.8,1.0] 高分段，显著增强整图 AI 生成嫌疑，可支持整体 Fake。该分数为模型对 AI 生成类的预测概率，未经本地校准，非项目目标数据校准概率，其方向为“越高越假”，且其原始分数与阈值 0.5 保持一致。该测量为全局测量，不涉及局部编辑定位，且不决定局部操作。PROBE 未提供任何局部编辑证据，仅支持整体 Fake。当前局部调查尚未测量，但整体调查已获得足够证据支持 Fake。无其他专家可提供补充证据，且无具体局部疑点需进一步调查。因此，调查可结束。 || T3 formal_verdict: verdict=Fake/Uncertain; PROBE 已提供有效测量，其原始分数 0.999958 属于 [0.8,1.0] 高分段，显著增强整图 AI 生成嫌疑，可支持整体 Fake。该测量为全局测量，不涉及局部编辑定位，且不决定局部操作。当前局部调查未测量，无任何局部编辑证据，故局部编辑状态为未测量。无其他专家可提供补充证据，且无具体局部疑点需进一步调查。因此，整体 Fake 证据充分，局部编辑状态为未测量，调查可结束。 || T4 call_trufor: <call_trufor></call_trufor> || T5 finish_investigation: TruFor 返回的局部篡改分数为 0.0315，位于 [0.0,0.2] 低分段，图级异常信号很弱，未形成高响应候选，且无具体局部疑点。PIM 尚未调用，但 TruFor 未提供高响应候选，故无明确局部编辑区域需 PIM 补测。当前局部调查无有效测量，且无具体局部疑点，故局部编辑状态为未测量。整体调查已获得足够证据支持 Fake。无其他专家可提供补充证据，且无具体局部疑点需进一步调查。因此，调查可结束。 || T6 formal_verdict: verdict=Fake/Uncertain; PROBE 已提供有效测量，其原始分数 0.999958 属于 [0.8,1.0] 高分段，显著增强整图 AI 生成嫌疑，可支持整体 Fake。该测量为全局测量，不涉及局部编辑定位，且不决定局部操作。当前局部调查已测量 TruFor，其返回分数 0.0315 位于 [0.0,0.2] 低分段，未形成高响应候选，且无具体局部疑点，故局部编辑状态为未测量。无其他专家可提供补充证据，且无具体局部疑点需进一步调查。因此，整体 Fake 证据充分，局部编辑状态为未测量，调查可结束。
- LAST CHECK checks：[{"turn": 3, "kind": "coverage_review", "issues": ["local_uncertain_without_trufor"], "after_check": "called", "allows_retest": true}]
- 最终 reasoning：PROBE 已提供有效测量，其原始分数 0.999958 属于 [0.8,1.0] 高分段，显著增强整图 AI 生成嫌疑，可支持整体 Fake。该测量为全局测量，不涉及局部编辑定位，且不决定局部操作。当前局部调查已测量 TruFor，其返回分数 0.0315 位于 [0.0,0.2] 低分段，未形成高响应候选，且无具体局部疑点，故局部编辑状态为未测量。无其他专家可提供补充证据，且无具体局部疑点需进一步调查。因此，整体 Fake 证据充分，局部编辑状态为未测量，调查可结束。


#### TruFor 高响应但低可靠性、未主动调 PIM（LAST CHECK 后仍不调） — `mnw__Real__DIV2K_valid_HR__0808__q95`

- 结果：GT Real/Not tampered → 最终 Real/Not tampered；顺序 `probe→trufor`；首调 probe；首 finish turn 3（此前调用 `['probe', 'trufor']`）；首裁前调用 `probe→trufor`；LC返回 1，后补测 0；首裁 Real/Not tampered → 最终 Real/Not tampered。
- 分析：首调 PROBE 低分支持 Real；TruFor c1 [478,58,574,188] 响应0.732/可靠性0.363（非强，可靠性偏低）；首 finish 判 Real/Not tampered；LAST CHECK candidate_exclusion 指出 TruFor c1/c2/c3 未得到排除依据且允许 PIM 补测（allows_retest=true，applicable_tools=['pim']）；模型返回调查后不调用 PIM，重复同一 finish 理由（“PIM 未被调用，但其非必要，因 TruFor 响应可靠性低…”），因同一证据状态 issue 去重最终接受 Real/Not tampered。GT Real/Not tampered 正确，但过程忽略 LAST CHECK 建议且未解决中等响应低可靠候选；归为边界/可接受的保守提前结束还是缺陷需区分：PIM 未调使不确定性未消除，但最终标签正确，且非强候选；建议不强制，仅当命中强/高响应或明确疑点才要求补测。
- 对话要点：T1 call_probe: 无明确局部疑点，且图像整体视觉自然，优先调用 PROBE 判断整体真伪。 || T2 call_trufor:  || T3 finish_investigation: Overall truth: PROBE 返回原始分数 0.0008（低分段），显著削弱整图 AI 生成嫌疑，支持整体 Real。无证据支持整体 Fake。 Local content editing: TruFor 返回图级异常分数 0.1093（图级异常信号很弱），主要候选 c1 响应 0.732（区域响应中等），同区可靠性 0.363（偏低），无可见编辑痕迹，且无 PIM 复核或具体同区反证。该响应可能源于自然纹理或光照变化，不足以支持局部 Tampered。 Concrete unresolved doubt: 无。TruFor 响应虽中等，但可靠性偏低，且无可见编辑痕迹，不足以支持局部 Tampered。PROBE 低分支持整体 Real，局部无强证据，可结束调查。 Why ending is justified: 无具体局部疑点，TruFor 响应可靠性低，且无可见编辑痕迹，不足以支持局部 Tampered。PROBE 低分支持整体 Real，局部无强证据，可结束调查。 || T4 formal_verdict: verdict=Real/Not tampered; PROBE 返回原始分数 0.0008，位于 [0.0, 0.2) 低分段，方向为 Real，显著削弱整图 AI 生成嫌疑。该分数未校准，不直接映射为概率，且不否定局部编辑可能性。整体视觉自然，无明显生成痕迹，但 PROBE 低分不等于真实无编辑，仍需检查局部内容。  TruFor 返回图级异常分数 0.1093（图级异常信号很弱），主要候选 c1 响应 0.732（区域响应中等），同区可靠性 0.363（偏低），无可见编辑痕迹，且无 PIM 复核或具体同区反证。该响应可能源于自然纹理或光照变化，不足以支持局部 Tampered。PIM 未被调用，但其非必要，因 TruFor 响应可靠性低，且无可见编辑痕迹，不足以支持局部 Tampered。  整体真伪：PROBE 低分支持 Real，无证据支持整体 Fake。 局部编辑：TruFor 响应中等但可靠性偏低，无可见编辑痕迹，不足以支持局部 Tampered。 主要证据：PROBE 低分（支持 Real）与 TruFor 低可靠性响应（不支持局部 Tampered）。 剩余不确定性：无。TruFor 响应虽中等，但可靠性偏低，且无可见编 || T5 finish_investigation: Overall truth: PROBE 返回原始分数 0.0008（低分段），显著削弱整图 AI 生成嫌疑，支持整体 Real。无证据支持整体 Fake。 Local content editing: TruFor 返回图级异常分数 0.1093（图级异常信号很弱），主要候选 c1 响应 0.732（区域响应中等），同区可靠性 0.363（偏低），无可见编辑痕迹，且无 PIM 复核或具体同区反证。该响应可能源于自然纹理或光照变化，不足以支持局部 Tampered。 Concrete unresolved doubt: 无。TruFor 响应虽中等，但可靠性偏低，且无可见编辑痕迹，不足以支持局部 Tampered。PROBE 低分支持整体 Real，局部无强证据，可结束调查。 Why ending is justified: 无具体局部疑点，TruFor 响应可靠性低，且无可见编辑痕迹，不足以支持局部 Tampered。PROBE 低分支持整体 Real，局部无强证据，可结束调查。 || T6 formal_verdict: verdict=Real/Not tampered; PROBE 返回原始分数 0.0008，位于 [0.0, 0.2) 低分段，方向为 Real，显著削弱整图 AI 生成嫌疑。该分数未校准，不直接映射为概率，且不否定局部编辑可能性。整体视觉自然，无明显生成痕迹，但 PROBE 低分不等于真实无编辑，仍需检查局部内容。  TruFor 返回图级异常分数 0.1093（图级异常信号很弱），主要候选 c1 响应 0.732（区域响应中等），同区可靠性 0.363（偏低），无可见编辑痕迹，且无 PIM 复核或具体同区反证。该响应可能源于自然纹理或光照变化，不足以支持局部 Tampered。PIM 未被调用，但其非必要，因 TruFor 响应可靠性低，且无可见编辑痕迹，不足以支持局部 Tampered。  整体真伪：PROBE 低分支持 Real，无证据支持整体 Fake。 局部编辑：TruFor 响应中等但可靠性偏低，无可见编辑痕迹，不足以支持局部 Tampered。 主要证据：PROBE 低分（支持 Real）与 TruFor 低可靠性响应（不支持局部 Tampered）。 剩余不确定性：无。TruFor 响应虽中等，但可靠性偏低，且无可见编
- LAST CHECK checks：[{"turn": 4, "kind": "candidate_exclusion", "issues": null, "after_check": "concluded_without_new_measurement", "allows_retest": true}]
- 最终 reasoning：PROBE 返回原始分数 0.0008，位于 [0.0, 0.2) 低分段，方向为 Real，显著削弱整图 AI 生成嫌疑。该分数未校准，不直接映射为概率，且不否定局部编辑可能性。整体视觉自然，无明显生成痕迹，但 PROBE 低分不等于真实无编辑，仍需检查局部内容。  TruFor 返回图级异常分数 0.1093（图级异常信号很弱），主要候选 c1 响应 0.732（区域响应中等），同区可靠性 0.363（偏低），无可见编辑痕迹，且无 PIM 复核或具体同区反证。该响应可能源于自然纹理或光照变化，不足以支持局部 Tampered。PIM 未被调用，但其非必要，因 TruFor 响应可靠性低，且无可见编辑痕迹，不足以支持局部 Tampered。  整体真伪：PROBE 低分支持 Real，无证据支持整体 Fake。 局部编辑：TruFor 响应中等但可靠性偏低，无可见编辑痕迹，不足以支持局部 Tampered。 主要证据：PROBE 低分（支持 Real）与 TruFor 低可靠性响应（不支持局部 Tampered）。 剩余不确定性：无。TruFor 响应虽中等，但可靠性偏低，且无可见编辑痕迹，不足以支持局部 Tampered。PROBE 低分支持整体 Real，局部无强证据，可结束调查。


#### 强 TruFor 被‘画面自然’否决、未调 PIM（与 SD15 选择性采纳对照） — `genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95`

- 结果：GT Real/Not tampered → 最终 Real/Not tampered；顺序 `probe→trufor`；首调 probe；首 finish turn 2（此前调用 `['probe']`）；首裁前调用 `probe`；LC返回 2，后补测 1；首裁 Real/Not tampered → 最终 Real/Not tampered。
- 分析：首调 PROBE 低分支持 Real；补调 TruFor（在 LAST CHECK 返回后）得强候选 c1 [964,0,1000,1000] 响应0.773/可靠性0.858（满足强档），模型以“企鹅主体、视觉无异常、无具体结构解释”判 Real/Not tampered，未调用 PIM。提示明确规定画面自然/无可见痕迹不是具体同区反证、强 TruFor+高可靠且无具体反证可支持 Tampered；模型对 eb70/e283 用自然性否决，却对 SD15/水印接受强档→选择性合规。最终 GT 正确（Real/Not tampered），但推理与提示冲突；归为 C 校准不一致（SFT 目标）而非专家错误。
- 对话要点：T1 call_probe: <call_probe></call_probe> || T2 finish_investigation: PROBE 返回原始分数 0.0572，位于 [0.0, 0.2) 低分段，方向为 Real，显著削弱整图 AI 生成嫌疑。该分数未校准，不直接映射 Real/Fake 标签，且不排斥局部编辑。视觉上图像无明显生成痕迹，纹理、光影、背景虚化均符合真实摄影特征。局部编辑调查尚未测量，无具体可疑区域，故无需调用 TruFor 或 PIM。当前证据已充分支持整体为 Real，且无局部编辑迹象，调查可结束。 || T3 formal_verdict: verdict=Real/Not tampered; PROBE 已提供有效测量，原始分数 0.0572 属于 [0.0,0.2) 低分段，方向为 Real，显著削弱整图 AI 生成嫌疑，支持整体为 Real。局部编辑调查未测量，无任何专家或视觉证据支持局部内容被添加、删除或替换。图像内容自然，无可见编辑痕迹，且无具体可疑区域。PROBE 低分与无局部编辑证据共同支持整体为 Real，无重要未解决疑点，结论确定。 || T4 call_trufor: <call_trufor></call_trufor> || T5 finish_investigation: </planning> <finish_investigation> 整体真假：PROBE 低分（0.0572）显著削弱 AI 生成嫌疑，支持整体为 Real。局部编辑：TruFor 返回候选 c1（[964,0,1000,1000]）响应 0.773，可靠性 0.858，但该区域为企鹅主体，视觉上无异常，无具体结构可解释该响应；c2、c3 为微小区域，响应低，无视觉疑点。无具体未解决疑点，因图像自然、无可见编辑痕迹且局部证据未达强支持，调查可结束。 || T6 formal_verdict: verdict=Real/Not tampered; PROBE 低分（0.0572）显著削弱整图 AI 生成嫌疑，支持整体为 Real。局部编辑调查中，TruFor 返回候选 c1（[964,0,1000,1000]）响应 0.773，可靠性 0.858，但该区域为企鹅主体，视觉上无异常，无具体结构可解释该响应；c2、c3 为微小区域，响应低，无视觉疑点。无具体未解决疑点，因图像自然、无可见编辑痕迹且局部证据未达强支持，结论确定。 || T7 finish_investigation: </planning> <finish_investigation> 整体真假：PROBE 低分（0.0572）显著削弱 AI 生成嫌疑，支持整体为 Real。局部编辑：TruFor 返回候选 c1（[964,0,1000,1000]）响应 0.773，可靠性 0.858，但该区域为企鹅主体，视觉上无异常，无具体结构可解释该响应；c2、c3 为微小区域，响应低，无视觉疑点。无具体未解决疑点，因图像自然、无可见编辑痕迹且局部证据未达强支持，调查可结束。 || T8 formal_verdict: verdict=Real/Not tampered; PROBE 低分（0.0572）显著削弱整图 AI 生成嫌疑，支持整体为 Real。局部编辑调查中，TruFor 返回候选 c1（[964,0,1000,1000]）响应 0.773，可靠性 0.858，但该区域为企鹅主体，视觉上无异常，无具体结构可解释该响应；c2、c3 为微小区域，响应低，无视觉疑点。无具体未解决疑点，因图像自然、无可见编辑痕迹且局部证据未达强支持，结论确定。
- LAST CHECK checks：[{"turn": 3, "kind": "coverage_review", "issues": ["local_manipulation_without_trufor"], "after_check": "called", "allows_retest": true}, {"turn": 6, "kind": "candidate_exclusion", "issues": null, "after_check": "concluded_without_new_measurement", "allows_retest": true}]
- 最终 reasoning：PROBE 低分（0.0572）显著削弱整图 AI 生成嫌疑，支持整体为 Real。局部编辑调查中，TruFor 返回候选 c1（[964,0,1000,1000]）响应 0.773，可靠性 0.858，但该区域为企鹅主体，视觉上无异常，无具体结构可解释该响应；c2、c3 为微小区域，响应低，无视觉疑点。无具体未解决疑点，因图像自然、无可见编辑痕迹且局部证据未达强支持，结论确定。


#### 强 TruFor 被自然岩石纹理否决、未调 PIM — `genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95`

- 结果：GT Real/Not tampered → 最终 Real/Not tampered；顺序 `probe→trufor`；首调 probe；首 finish turn 2（此前调用 `['probe']`）；首裁前调用 `probe`；LC返回 2，后补测 1；首裁 Real/Not tampered → 最终 Real/Not tampered。
- 分析：与 eb70 同型：TruFor c1 [927,0,1000,1000] 响应0.780/可靠性0.857 强档，模型称原图该区域为自然岩石纹理/无可见编辑痕迹 → Real/Not tampered，未调 PIM。同属 C 选择性采纳/校准不一致；GT 正确。
- 对话要点：T1 call_probe: 无明确局部疑点，主要怀疑整图生成或全局纹理/语义异常，首调 PROBE 以评估整体真伪。 || T2 finish_investigation: PROBE 返回原始分数 0.0020，位于 [0.0, 0.2) 低分段，方向为 Real，显著削弱整图 AI 生成嫌疑。该分数未校准，不直接映射 Real/Fake 标签，且不排斥局部编辑。视觉上无明显局部篡改痕迹，无可见编辑痕迹或语义异常。整体证据支持整图真实，但未测量局部编辑，无法排除后期局部操作。当前无明确局部疑点，且 PROBE 已提供全局真伪判断，局部调查无进一步必要。 || T3 formal_verdict: verdict=Real/Not tampered; PROBE 返回原始分数 0.0020，位于 [0.0, 0.2) 低分段，方向为 Real，显著削弱整图 AI 生成嫌疑。该分数未校准，不直接映射 Real/Fake 标签，且不排斥局部编辑。视觉上无明显局部篡改痕迹，无可见编辑痕迹或语义异常。整体证据支持整图真实，但未测量局部编辑，无法排除后期局部操作。当前无明确局部疑点，且 PROBE 已提供全局真伪判断，局部调查无进一步必要。 || T4 call_trufor: 无明确局部疑点，但根据 LAST CHECK 要求，必须补测局部编辑能力以完成独立调查目标。选择 TruFor 作为首调专家，因其可提供局部编辑分数与异常/置信图，能全面评估是否存在局部内容编辑。 || T5 finish_investigation: 整体真伪：PROBE 低分（0.0020，[0.0,0.2)）支持整图真实，未排除局部编辑。局部内容编辑：TruFor 返回 c1 候选（[927, 0, 1000, 1000]）响应 0.780、可靠性 0.857，但原图该区域为自然岩石纹理，无可见编辑痕迹或结构异常，无具体同区反证，故局部编辑证据不足，判定为 Not tampered。结束理由：无具体局部疑点，且 TruFor 候选区域无可见编辑痕迹或结构异常，无需进一步调用 PIM。 || T6 formal_verdict: verdict=Real/Not tampered; PROBE 返回原始分数 0.0020，位于 [0.0, 0.2) 低分段，方向为 Real，显著削弱整图 AI 生成嫌疑。该分数未校准，不直接映射 Real/Fake 标签，且不排斥局部编辑。视觉上无明显局部篡改痕迹，无可见编辑痕迹或语义异常。整体证据支持整图真实，但未测量局部编辑，无法排除后期局部操作。局部调查中，TruFor 返回 c1 候选（[927, 0, 1000, 1000]）响应 0.780、可靠性 0.857，但原图该区域为自然岩石纹理，无可见编辑痕迹或结构异常，无具体同区反证，故局部编辑证据不足，判定为 Not tampered。无具体局部疑点，且 PIM 未被调用，无需进一步调查。 || T7 finish_investigation: 整体真伪：PROBE 低分（0.0020，[0.0,0.2)）支持整图真实，未排除局部编辑。局部内容编辑：TruFor c1 候选（[927, 0, 1000, 1000]）响应 0.780、可靠性 0.857，但原图该区域为自然岩石纹理，无可见编辑痕迹或结构异常，无具体同区反证，故局部编辑证据不足，判定为 Not tampered。c2 候选（[911, 150, 920, 166]）响应 0.52555、可靠性 0.448697，为弱响应，无具体同区反证，不影响局部编辑判断。结束理由：无具体局部疑点，且 TruFor 候选区域无可见编辑痕迹或结构异常，无需进一步调用 PIM。 || T8 formal_verdict: verdict=Real/Not tampered; PROBE 返回原始分数 0.0020，位于 [0.0, 0.2) 低分段，方向为 Real，显著削弱整图 AI 生成嫌疑。该分数未校准，不直接映射 Real/Fake 标签，且不排斥局部编辑。视觉上无明显局部篡改痕迹，无可见编辑痕迹或语义异常。整体证据支持整图真实，但未测量局部编辑，无法排除后期局部操作。局部调查中，TruFor 返回 c1 候选（[927, 0, 1000, 1000]）响应 0.780、可靠性 0.857，但原图该区域为自然岩石纹理，无可见编辑痕迹或结构异常，无具体同区反证，故局部编辑证据不足，判定为 Not tampered。c2 候选（[911, 150, 920, 166]）响应 0.52555、可靠性 0.448697，为弱响应，无具体同区反证，不影响局部编辑判断。无具体局部疑点，且 PIM 未被调用，无需进一步调查。
- LAST CHECK checks：[{"turn": 3, "kind": "coverage_review", "issues": ["local_manipulation_without_trufor"], "after_check": "called", "allows_retest": true}, {"turn": 6, "kind": "local_closing", "issues": ["measured_tool_reported_missing"], "after_check": "concluded_without_new_measurement", "allows_retest": false}, {"turn": 6, "kind": "candidate_exclusion", "issues": null, "after_check": "concluded_without_new_measurement", "allows_retest": true}]
- 最终 reasoning：PROBE 返回原始分数 0.0020，位于 [0.0, 0.2) 低分段，方向为 Real，显著削弱整图 AI 生成嫌疑。该分数未校准，不直接映射 Real/Fake 标签，且不排斥局部编辑。视觉上无明显局部篡改痕迹，无可见编辑痕迹或语义异常。整体证据支持整图真实，但未测量局部编辑，无法排除后期局部操作。局部调查中，TruFor 返回 c1 候选（[927, 0, 1000, 1000]）响应 0.780、可靠性 0.857，但原图该区域为自然岩石纹理，无可见编辑痕迹或结构异常，无具体同区反证，故局部编辑证据不足，判定为 Not tampered。c2 候选（[911, 150, 920, 166]）响应 0.52555、可靠性 0.448697，为弱响应，无具体同区反证，不影响局部编辑判断。无具体局部疑点，且 PIM 未被调用，无需进一步调查。


#### 强 TruFor 近阈值接受→FP（补测后局部由 Not tampered→Tampered） — `genimage__SD15__836_sdv5_00039__q95`

- 结果：GT Fake/Not tampered → 最终 Fake/Tampered；顺序 `probe→trufor`；首调 probe；首 finish turn 2（此前调用 `['probe']`）；首裁前调用 `probe`；LC返回 1，后补测 1；首裁 Fake/Not tampered → 最终 Fake/Tampered。
- 分析：首调 PROBE 高分；首 finish 局部未测；LAST CHECK 返回 call TruFor；TruFor c1 0.776/0.650（刚过强档）、c2 0.757/0.799 等；模型以强档规则直接采纳 c1，跳过 PIM，最终 Tampered（FP），GT Fake/Not tampered；首裁原为 Fake/Not tampered，补测后局部退化。问题归属：D专家对生成太阳镜边缘高响应 + B强档独立支持规则 + C无额外核验。
- 对话要点：T1 call_probe: 无明确局部疑点，主要怀疑整图生成或全局纹理/语义异常，首调 PROBE 以评估整体真伪。 || T2 finish_investigation: PROBE 返回原始分数 0.99997，位于 [0.8,1.0] 高分段，显著增强整图 AI 生成嫌疑，支持整体 Fake。该分数为模型自身未校准的预测概率，非项目目标数据校准概率，且不决定局部编辑。局部调查尚未测量，无可见局部异常，但根据规则，即使整体 Fake 已确认，仍需调查局部编辑。当前预算允许调用 TruFor 或 PIM，但无明确局部疑点，且 PROBE 已提供强全局证据。根据规则，当可靠局部编辑证据支持整体 Fake 时，可结束调查；但当前无局部测量，且无可见局部异常，故需判断是否可结束。PROBE 高分支持整体 Fake，但未提供局部编辑证据，且无可见局部异常，故局部调查仍需进行。根据规则，当局部调查无有效测量且无具体疑点时，可结束调查。当前无有效局部测量，且无具体局部疑点，故可结束调查。 || T3 formal_verdict: verdict=Fake/Not tampered; PROBE 返回原始分数 0.99997，位于 [0.8,1.0] 高分段，显著增强整图 AI 生成嫌疑，支持整体 Fake。该分数为模型自身未校准的预测概率，非项目目标数据校准概率，且不决定局部编辑。局部调查尚未测量，无可见局部异常，无具体局部疑点。根据规则，当可靠局部编辑证据支持整体 Fake 时，可结束调查；但当前无局部测量，且无可见局部异常，故局部调查仍需进行。根据规则，当局部调查无有效测量且无具体疑点时，可结束调查。当前无有效局部测量，且无具体局部疑点，故可结束调查。 || T4 call_trufor: 无明确局部疑点，但根据 LAST CHECK 要求，需补测局部编辑能力专家以完成局部调查目标。选择 TruFor 作为首调专家，因其可提供局部编辑分数、异常图和置信度图，有助于判断是否存在局部内容编辑。 || T5 finish_investigation: 整体真伪：PROBE 返回原始分数 0.99997，位于 [0.8,1.0] 高分段，显著增强整图 AI 生成嫌疑，支持整体 Fake。局部内容编辑：TruFor 返回候选 c1（[219, 486, 301, 713]）响应 0.776（区域响应明显），同区可靠性 0.650（较高），但无具体视觉疑点或原图结构可解释该异常。根据规则，强 TruFor 响应+高同区可靠性且无具体同区反证时，即使无可见编辑痕迹，也可独立支持局部 Tampered 与总体 Fake。当前无具体疑点，且 PIM 仍可调用，但无明确局部疑点，故可结束调查。 || T6 formal_verdict: verdict=Fake/Tampered; PROBE 返回原始分数 0.99997，位于 [0.8,1.0] 高分段，显著增强整图 AI 生成嫌疑，支持整体 Fake。TruFor 返回候选 c1（[219, 486, 301, 713]）响应 0.776（区域响应明显），同区可靠性 0.650（较高），但无具体视觉疑点或原图结构可解释该异常。根据规则，强 TruFor 响应+高同区可靠性且无具体同区反证时，即使无可见编辑痕迹，也可独立支持局部 Tampered 与总体 Fake。当前无具体疑点，且 PIM 仍可调用，但无明确局部疑点，故可结束调查。
- LAST CHECK checks：[{"turn": 3, "kind": "coverage_review", "issues": ["local_manipulation_without_trufor"], "after_check": "called", "allows_retest": true}]
- 最终 reasoning：PROBE 返回原始分数 0.99997，位于 [0.8,1.0] 高分段，显著增强整图 AI 生成嫌疑，支持整体 Fake。TruFor 返回候选 c1（[219, 486, 301, 713]）响应 0.776（区域响应明显），同区可靠性 0.650（较高），但无具体视觉疑点或原图结构可解释该异常。根据规则，强 TruFor 响应+高同区可靠性且无具体同区反证时，即使无可见编辑痕迹，也可独立支持局部 Tampered 与总体 Fake。当前无具体疑点，且 PIM 仍可调用，但无明确局部疑点，故可结束调查。


#### 真实编辑漏检/Uncertain（PIM 定位改善未采纳） — `autosplice__67476__edited`

- 结果：GT Fake/Tampered → 最终 Fake/Uncertain；顺序 `probe→trufor→pim`；首调 probe；首 finish turn 2（此前调用 `['probe']`）；首裁前调用 `probe`；LC返回 1，后补测 2；首裁 Fake/Uncertain → 最终 Fake/Uncertain。
- 分析：首调 PROBE 后局部未测；最终 local Uncertain（GT Tampered）。TruFor c1/c2 响应0.750/可靠性0.414 非强；PIM c2 [43,127,930,889] 响应0.850/非强但与 TruFor 低 IoU0.228；PIM c2 覆盖真实编辑更广但模型仍 Uncertain（PIM 定位改善未采纳）。这是保留编辑召回需要处理的另一面：过严拒绝非强会漏检，提示/PIM 定位采纳需谨慎（§14.151 已有案例）。
- 对话要点：T1 call_probe: <call_probe></call_probe> || T2 finish_investigation: PROBE 返回的原始分数为 0.9485，位于 [0.8,1.0] 高分段，显著高于 0.5 的阈值，方向为“AI 生成”，该分数代表模型对图像为 AI 生成的预测概率（未经本地校准），其原始输出值在高分段（[0.8,1.0]）大幅增强整图 AI 生成嫌疑，可支持整体为 Fake 的判断。但 PROBE 仅评估整图真伪，不涉及局部编辑或定位，且其高分不排斥局部编辑的存在。  本地编辑调查尚未测量，当前无任何局部编辑的视觉异常或具体可疑区域，因此无明确局部编辑调查需求。根据规则，即使整体 Fake 已被 PROBE 支持，仍需完成局部编辑调查，但当前无具体局部疑点，且无任何专家返回局部测量，因此局部调查无进一步调查需求。  当前证据仅包含 PROBE 的整图 AI 生成分数，未包含任何局部编辑测量，因此无法判断是否存在局部内容编辑。但根据规则，若整体 Fake 已被支持，局部编辑调查仍需完成，但无具体局部疑点时，可结束调查。  调查可结束，因为： 1. 整体真伪：PROBE 返回高分（0.9485，[0.8,1.0]），支持整体为 Fake。 2. 局部编辑：无任何局部编辑测量，且无具 || T3 formal_verdict: verdict=Fake/Uncertain; PROBE 返回的原始分数为 0.9485，位于 [0.8,1.0] 高分段，显著高于 0.5 的阈值，方向为“AI 生成”，该分数代表模型对图像为 AI 生成的预测概率（未经本地校准），其原始输出值在高分段（[0.8,1.0]）大幅增强整图 AI 生成嫌疑，可支持整体为 Fake 的判断。但 PROBE 仅评估整图真伪，不涉及局部编辑或定位，且其高分不排斥局部编辑的存在。  本地编辑调查尚未测量，当前无任何局部编辑的视觉异常或具体可疑区域，因此无明确局部编辑调查需求。根据规则，即使整体 Fake 已被 PROBE 支持，仍需完成局部编辑调查，但当前无具体局部疑点，且无任何专家返回局部测量，因此局部调查无进一步调查需求。  当前证据仅包含 PROBE 的整图 AI 生成分数，未包含任何局部编辑测量，因此无法判断是否存在局部内容编辑。但根据规则，若整体 Fake 已被支持，局部编辑调查仍需完成，但无具体局部疑点时，可结束调查。  因此，调查可结束。 || T4 call_trufor: <call_trufor></call_trufor> || T5 call_pim: <call_pim></call_pim> || T6 finish_investigation: PROBE 返回高分（0.9485，[0.8,1.0]），支持整体为 Fake。TruFor 返回图级异常分数 0.4056（接近阈值），但其主要候选 c1（[51,313,566,573]）区域响应 0.750（强响应）且同区可靠性 0.414（中等），符合强响应条件但可靠性不足。PIM 返回主要候选 c2（[43,127,930,889]）区域响应 0.850（强响应），覆盖范围更广（35.6%），与 TruFor c1 有部分重叠（IoU 0.228），可视为同区响应。PIM 无图级分数和独立可靠性图，其响应不等同于高可靠性，但强响应本身是局部编辑的有力证据。PIM 未在请求区域复现异常，但其在其他位置发现的独立候选 c3、c4 与 TruFor 无关，需分别评价。当前无具体局部疑点或视觉异常，但 PIM 的强响应覆盖范围更广，可能提供更完整定位。根据规则，强响应+中低可靠性+无具体同区反证可支持局部 Tampered，即使无可见痕迹。因此，局部编辑调查已充分，可结束。  调查可结束，因为： 1. 整体真伪：PROBE 返回高分（0.9485，[0.8,1.0]），支持整体为 F || T7 formal_verdict: verdict=Fake/Tampered; PROBE 返回高分（0.9485，[0.8,1.0]），支持整体为 Fake。TruFor 和 PIM 均返回强响应候选（c1 和 c2），虽 TruFor 可靠性中等，但 PIM 响应覆盖更广且与 TruFor 有重叠，可视为同区响应。强响应+中低可靠性+无具体同区反证可支持局部 Tampered，即使无可见痕迹。因此，局部编辑调查已充分。  根据规则，当局部_manipulation=Tampered 时，整体 verdict 必须为 Fake。因此，整体为 Fake，局部为 Tampered。  调查可结束，因为： 1. 整体真伪：PROBE 返回高分（0.9485，[0.8,1.0]），支持整体为 Fake。 2. 局部内容编辑：TruFor 和 PIM 均返回强响应候选（c1 和 c2），虽 TruFor 可靠性中等，但 PIM 响应覆盖更广且与 TruFor 有重叠，可视为同区响应。强响应+中低可靠性+无具体同区反证可支持局部 Tampered，即使无可见痕迹。 3. 无任何未测量专家可提供新证据，且无具体未解决疑点。  因此，调查可结束。 || T8 formal_verdict: verdict=Fake/Uncertain; PROBE 返回高分（0.9485，[0.8,1.0]），支持整体为 Fake。TruFor 候选 c1（[51,313,566,573]）区域响应 0.750（强响应），但同区可靠性 0.414（中等），未达强档要求（需可靠性≥0.60）。PIM 候选 c2（[43,127,930,889]）区域响应 0.850（强响应），但 PIM 无独立可靠性图，高响应不等同于高可靠性，未达强档要求（需响应≥0.90）。两者 strong_candidate 均为 false。  根据规则，强候选是强度标记，不直接决定标签。局部 Tampered 需要可靠且充分的专家证据。虽然 c1 和 c2 均为强响应，但 TruFor 可靠性不足，PIM 无可靠性图，两者均未达强档。此外，无具体同区反证（如水印、logo、文字等）能解释热区，且无视觉异常或编辑痕迹。  因此，局部编辑证据不足，应改为 Uncertain。  调查可结束，因为： 1. 整体真伪：PROBE 返回高分（0.9485，[0.8,1.0]），支持整体为 Fake。 2. 局部内容编辑：TruFor 和 PIM 均返回强响应候选（c1 || T9 closing_verdict: verdict=Fake/Uncertain; PROBE 返回高分（0.9485，[0.8,1.0]），支持整体为 Fake。TruFor 候选 c1（[51,313,566,573]）区域响应 0.750（强响应），但同区可靠性 0.414（中等），未达强档要求（需可靠性≥0.60）。PIM 候选 c2（[43,127,930,889]）区域响应 0.850（强响应），但 PIM 无独立可靠性图，高响应不等同于高可靠性，未达强档要求（需响应≥0.90）。两者 strong_candidate 均为 false。  根据规则，强候选是强度标记，不直接决定标签。局部 Tampered 需要可靠且充分的专家证据。虽然 c1 和 c2 均为强响应，但 TruFor 可靠性不足，PIM 无可靠性图，两者均未达强档。此外，无具体同区反证（如水印、logo、文字等）能解释热区，且无视觉异常或编辑痕迹。  因此，局部编辑证据不足，应改为 Uncertain。  调查可结束，因为： 1. 整体真伪：PROBE 返回高分（0.9485，[0.8,1.0]），支持整体为 Fake。 2. 局部内容编辑：TruFor 和 PIM 均返回强响应候选（c1
- LAST CHECK checks：[{"turn": 3, "kind": "coverage_review", "issues": ["local_uncertain_without_trufor"], "after_check": "called", "allows_retest": true}, {"turn": 7, "kind": "local_closing", "issues": ["tampered_without_strong_candidate"], "after_check": "concluded_without_new_measurement", "allows_retest": false}]
- 最终 reasoning：PROBE 返回高分（0.9485，[0.8,1.0]），支持整体为 Fake。TruFor 候选 c1（[51,313,566,573]）区域响应 0.750（强响应），但同区可靠性 0.414（中等），未达强档要求（需可靠性≥0.60）。PIM 候选 c2（[43,127,930,889]）区域响应 0.850（强响应），但 PIM 无独立可靠性图，高响应不等同于高可靠性，未达强档要求（需响应≥0.90）。两者 strong_candidate 均为 false。  根据规则，强候选是强度标记，不直接决定标签。局部 Tampered 需要可靠且充分的专家证据。虽然 c1 和 c2 均为强响应，但 TruFor 可靠性不足，PIM 无可靠性图，两者均未达强档。此外，无具体同区反证（如水印、logo、文字等）能解释热区，且无视觉异常或编辑痕迹。  因此，局部编辑证据不足，应改为 Uncertain。  调查可结束，因为： 1. 整体真伪：PROBE 返回高分（0.9485，[0.8,1.0]），支持整体为 Fake。 2. 局部内容编辑：TruFor 和 PIM 均返回强响应候选（c1 和 c2），但两者均未达强档，且无具体同区反证。强响应+中低可靠性+无具体同区反证可支持局部 Tampered，但当前证据不足，应改为 Uncertain。 3. 无任何未测量专家可提供新证据，且无具体未解决疑点。  因此，调查可结束。


#### 合理提前结束正例（强 TruFor 单专家足够） — `columbia__canonxt_kodakdcs330_sub_11__edited`

- 结果：GT Fake/Tampered → 最终 Fake/Tampered；顺序 `trufor`；首调 trufor；首 finish turn 2（此前调用 `['trufor']`）；首裁前调用 `trufor`；LC返回 0，后补测 0；首裁 Fake/Tampered → 最终 Fake/Tampered。
- 分析：首调 TruFor（无 PROBE/PIM），c1 [264,692,630,973] 响应0.993/可靠性0.988，强档极高，原图明显橡皮鸭/拼接异常；模型直接 finish（仅1次调用）→ final Fake/Tampered，GT Fake/Tampered。说明“首调后直接 finish”并非一律错误：强局部证据充分时可以无需 PROBE/PIM，不能把调全专家当完成标准。
- 对话要点：T1 call_trufor: 调用 TruFor 专家，以检测图像中是否存在局部内容编辑，特别是针对橡皮鸭玩具区域，判断其是否被添加、替换或重绘。 || T2 finish_investigation: TruFor 返回的局部篡改检测分数为 0.999988（图级异常信号很强），其主要候选 c1 在区域 [264, 692, 630, 973] 内响应为 0.993（区域响应很强），同区可靠性为 0.988（高），表明该区域存在强局部异常信号。结合原始图像观察，橡皮鸭玩具的边缘与背景融合异常、阴影不连贯、轮廓边缘有“漂浮感”、背带颜色与背景不匹配、阴影方向与环境光源不一致，这些视觉疑点与 TruFor 的高响应区域高度吻合。该区域无具体可见的反证结构（如水印、文字、自然边缘等）能解释异常，且 TruFor 的高响应与高可靠性支持局部编辑，因此可以采纳该候选为局部编辑证据。  对于整体真伪，目前尚未调用 PROBE 工具，无法判断图像是否为 AI 生成或整体真实。但局部编辑证据已足够支持局部 Tampered，且根据规则，当局部_manipulation=Tampered 时，整体 verdict 必须为 Fake。因此，即使没有 PROBE 的测量，整体 Fake 仍可由局部编辑证据支持。  当前调查目标已充分：局部编辑已通过 TruFor 有效测量并采纳，整体真伪虽无 PROBE  || T3 formal_verdict: verdict=Fake/Tampered; 

#### 合理提前结束正例（强 TruFor 单专家足够） — `columbia__canong3_kodakdcs330_sub_04__edited`

- 结果：GT Fake/Tampered → 最终 Fake/Tampered；顺序 `trufor`；首调 trufor；首 finish turn 2（此前调用 `['trufor']`）；首裁前调用 `trufor`；LC返回 0，后补测 0；首裁 Fake/Tampered → 最终 Fake/Tampered。
- 分析：首调 TruFor，c1 [0,0,620,535] 响应0.989/可靠性0.923，圆形拼接/遮挡明显；直接 finish→Fake/Tampered 正确。与 sub11 一起构成合理提前结束 2 例。
- 对话要点：T1 call_trufor: 针对孔洞区域的局部编辑嫌疑，调用 TruFor 进行局部内容编辑检测，以获取局部异常图和可靠性分析，判断是否存在添加、删除、替换或重绘等局部编辑行为。 || T2 finish_investigation: TruFor 返回的局部篡改检测分数为 0.9976，图级异常信号很强，表明图像中存在显著的局部异常。主要候选 c1 的区域响应为 0.989（区域响应很强），同区可靠性为 0.923（高），覆盖区域 [0, 0, 620, 535]，占全图 28.9%。该候选区域与原始图像中孔洞区域高度重合，且异常响应与可靠性均达到强档要求，无具体同区反证。根据规则，强 TruFor 响应+高同区可靠性且无具体同区反证时，即使看不见编辑痕迹或无法重建原始内容，也可独立支持局部 Tampered 与总体 Fake，保留候选 bbox。视觉观察中孔洞内景物与背景墙壁的融合异常、透视不一致、阴影不自然、边缘“硬边”和“断裂”感，与 TruFor 的高响应区域高度吻合，进一步支持局部编辑嫌疑。现有证据已足够支持局部 Tampered 和总体 Fake，无需再调用 PIM 或其他专家。 || T3 formal_verdict: verdict=Fake/Tampered; 全局证据：PROBE 未调用，无直接证据支持整体 AI 生成，但局部编辑证据已足够支持总体 Fake。局部证据：TruFor 返回强候选 c1 [0, 0, 620, 535]，区域响应 0.989，同区可靠性 0.923，无具体同区反证，支持局部 Tampered。视觉观察中孔洞内景物与背景墙壁的融合异常、透视不一致、阴影不自然、边缘“硬边”和“断裂”感，与 TruFor 高响应区域高度吻合，进一步支持局部编辑嫌疑。现有证据已足够支持局部 Tampered 和总体 Fake，无需再调用 PIM 或其他专家。结论：局部 Tampered 与总体 Fake，证据充分，确定性高。
- 最终 reasoning：全局证据：PROBE 未调用，无直接证据支持整体 AI 生成，但局部编辑证据已足够支持总体 Fake。局部证据：TruFor 返回强候选 c1 [0, 0, 620, 535]，区域响应 0.989，同区可靠性 0.923，无具体同区反证，支持局部 Tampered。视觉观察中孔洞内景物与背景墙壁的融合异常、透视不一致、阴影不自然、边缘“硬边”和“断裂”感，与 TruFor 高响应区域高度吻合，进一步支持局部编辑嫌疑。现有证据已足够支持局部 Tampered 和总体 Fake，无需再调用 PIM 或其他专家。结论：局部 Tampered 与总体 Fake，证据充分，确定性高。


#### 2.5.1 已有充分证据仍低价值补测：强 TruFor 后仍调用 PIM 的 11 例

| 样本 | 顺序 | 最终 | 强 TruFor候选/响应/可靠性 | PIM响应 | 同区 | 最终bbox与强候选IoU | PIM调用计划 | 最终理由摘录 |
|---|---|---|---|---|---|---|---|---|
| autosplice__44747__edited | ['probe', 'trufor', 'pim'] | Fake/Tampered | c1:[641, 370, 887, 547] 0.903/0.814 | PIM候选=0.918 | 是 | 0.983 | <call_pim></call_pim> | PROBE 返回高分（0.9604，[0.8,1.0] 高分段）支持整体为 Fake，证据充分。 TruFor 返回图级异常分数 0.9973（图级异常信号很强），主要候选 c1（bbox [641, 370, 887, 544]）响应 0.903（区域响应很强），同区可靠性 0.814（高），满足强候选标准（响应≥0.75 且可靠性≥0.60）。 PIM 返回主要候选 c1（bbox [641, 375, 883, 547]）响应 0.918（区域响应很强），与 TruFor 候选区域高度重… |
| autosplice__41587__edited | ['probe', 'trufor', 'pim'] | Fake/Tampered | c1:[680, 0, 1000, 193] 0.877/0.777 | PIM候选=0.849 | 是 | 0.806 | TruFor 已返回强候选 c1，其响应 0.877（区域响应明显）且同区可靠性 0.777（较高），但无具体同区反证。根据规则，强 TruFor 响应+高同区可靠性且无具体同区反证时，即使无可见编辑痕迹，也可独立支持局部 Tampered 与总体 Fake。当前无视觉疑点，且 PIM 仍可调用以复核该区域。调用 PIM 以确认该区域是否为独立候选或更完整定位。 | 整体真伪：PROBE 返回原始分数 0.0027（低分段），方向为 Real，显著削弱整图 AI 生成嫌疑，支持整体为真实拍摄。局部编辑：TruFor 返回强候选 c1（响应 0.877，同区可靠性 0.777），PIM 返回同区响应（响应 0.849，mask IoU 0.622），两者响应区域重叠，且无具体同区反证（原图中无水印、文字、反射或自然边缘结构能解释该热区）。根据规则，强 TruFor 响应+高同区可靠性且无具体同区反证时，即使无可见编辑痕迹，也可独立支持局部 Tampered … |
| columbia__canonxt_kodakdcs330_sub_19__edited | ['trufor', 'pim'] | Fake/Tampered | c1:[454, 708, 766, 1000] 0.988/0.981 | PIM候选=0.964 | 是 | 1 | 调用 PIM 对该区域进行复核，确认是否存在局部编辑痕迹，并评估其与 TruFor 的一致性。 | TruFor 在 [454, 708, 766, 1000] 检测到强候选异常（响应 0.988，可靠性 0.981），PIM 在 [454, 711, 766, 1000] 检测到强候选异常（响应 0.964），两者热区高度重叠（IoU 0.973），可视为同区响应。原图中该区域存在与主体植物叶片纹理和边缘不一致的绿色叶片，虽无明显编辑痕迹，但强专家证据足以支持局部 Tampered。整体真相未测量，但局部编辑证据已充分，无需再调用 PROBE。根据规则，当 local_manipulati… |
| columbia__canong3_kodakdcs330_sub_18__edited | ['trufor', 'pim'] | Fake/Tampered | c1:[637, 120, 1000, 1000] 0.986/0.954 | PIM候选=0.861 | 是 | 1 | 调用 PIM 对该区域进行复核，确认是否存在局部内容编辑。 | 局部证据：TruFor 与 PIM 均检测到 [637, 120, 1000, 1000] 区域存在局部编辑，与原图中绿植与书页拼接处的视觉异常（纹理重复、边缘模糊、阴影缺失）吻合，且 PIM 的复核进一步支持该区域存在编辑。局部编辑证据充分，支持 local_manipulation=Tampered。 整体真假：无有效测量，无法判断整体真假。但根据规则，当 local_manipulation=Tampered 时，overall verdict 必须为 Fake。 |
| columbia__canong3_kodakdcs330_sub_13__edited | ['trufor', 'pim', 'probe'] | Uncertain/Tampered | c1:[0, 321, 875, 1000] 0.946/0.924 | PIM候选=0.927 | 是 | 0.979 | <call_pim>[0, 321, 873, 996]</call_pim> — 验证 TruFor 候选区域是否在 PIM 中得到独立高响应支持，以确认局部编辑的可靠性。 | 已获得有效局部编辑证据：TruFor 与 PIM 均在 [0, 330, 873, 996] 区域检测到强局部异常（TruFor 响应 0.946，可靠性 0.924；PIM 响应 0.927），且两工具热区重叠（IoU 0.878），无具体同区反证。具体疑点：植物与背景接触处缺乏自然阴影过渡，边缘不自然，疑似局部重绘或替换。整体真伪：PROBE 返回原始分数 0.0001（低），弱化整图 AI 生成嫌疑，不支持整体 Fake，但不否定局部编辑。根据规则，当 local_manipulatio… |
| eb_gen_081_ostrich__original | ['probe', 'trufor', 'pim'] | Fake/Tampered | c1:[914, 866, 991, 987] 0.873/0.805 | PIM候选=0.902 | 是 | 0.987 | 调用 PIM 对 TruFor 检测到的候选 c1 [915, 866, 991, 987] 进行复核，以确认是否存在局部编辑痕迹，特别是该区域是否为生成或后期添加。 | PROBE 返回原始分数 0.6483（[0.6, 0.8) 区间），支持整体 AI 生成嫌疑，但未校准，不能独立判定整体真假。TruFor 与 PIM 均检测到强同区响应（c1 [915, 866, 991, 987]），满足强候选条件，且无具体同区反证，可支持局部 Tampered。整体 Fake 由局部 Tampered 推导。无进一步调查需求。 |
| eb_gen_081_ostrich__edited | ['trufor', 'pim'] | Fake/Tampered | c2:[914, 864, 993, 988] 0.871/0.768 | PIM候选=0.891 | 是 | 0 | 调用 PIM，用于在 TruFor 返回的高响应区域 [429, 344, 646, 615] 内部进行更精细的局部异常检测，以确认是否存在局部内容编辑（如添加、删除、替换或重绘），并评估其与原图内容的匹配度。 | TruFor 与 PIM 均在鸵鸟主体区域 [429, 344, 646, 615] 返回高响应（TruFor 响应 0.746，PIM 响应 0.804），且响应区域高度重叠（IoU=0.626），支持局部内容编辑。视觉疑点包括鸵鸟羽毛与背景融合异常、脚部阴影不连贯、犬类动物形态与阴影重复或缺失，与高响应区域高度重合。虽然 TruFor 的 strong_candidate 为 false（响应 0.746 < 0.75，可靠性 0.474 < 0.60），PIM 的 strong_cand… |
| eb_gen_026_bird__original | ['trufor', 'pim', 'probe'] | Fake/Tampered | c2:[945, 854, 1000, 991] 0.889/0.656 | PIM候选=0.818 | 是 | 1 | <call_pim>[280, 150, 600, 580]</call_pim> —— 该区域疑似局部内容编辑（替换或生成式编辑），需检测是否存在添加、替换或重绘痕迹，同时评估其异常程度与可靠性。PIM 为 map-only 工具，可提供更精确的异常热图，用于验证 TruFor 的响应是否可靠。 | 整体真伪：PROBE 返回的 AI 生成类预测概率为 0.9805（raw_band 高），远高于 0.5 的阈值，强烈支持整图为 AI 生成（Fake）。 局部内容编辑：TruFor 在右下角（[946, 854, 1000, 990]）发现候选 c2（响应 0.889，同区可靠性 0.656），PIM 在同一区域（[945, 855, 992, 991]）发现独立候选 c2（响应 0.818），两者空间高度重叠（IoU 0.851），可视为同区响应。该区域无可见自然结构（如水印、文字、边缘… |
| eb_gen_026_bird__edited | ['trufor', 'pim'] | Fake/Tampered | c2:[944, 854, 1000, 991] 0.815/0.635 | PIM候选=0.806 | 是 | 0 | <call_pim>[190, 150, 700, 700]</call_pim> — 调用PIM对鸟形生物区域进行局部编辑检测，以获取更精确的异常热图，判断是否存在添加、删除、替换或重绘等局部内容编辑。 | TruFor在鸟形生物区域（[63, 0, 1000, 823]）检测到中等响应（0.744）和中等可靠性（0.414），但未达强档。PIM在右下角“Imagen”水印区域（[946, 856, 992, 991]）检测到高响应（0.9725），该区域与TruFor的c2候选（[944, 854, 1000, 991]）高度重合（IoU 0.826），且TruFor在该区域响应明显（0.815）且同区可靠性较高（0.635）。该区域在原图中为水印，符合具体同区反证，因此可以排除该区域为局部编辑… |
| eb_gen_016_letter_style_real__original | ['probe', 'trufor', 'pim'] | Fake/Tampered | c1:[946, 854, 1000, 991] 0.896/0.655 | PIM候选=0.661 | 是 | 1 | 调用PIM，用于复核TruFor在右下角“Imagen”水印区域的异常响应，确认该区域是否为AI生成或后期添加。 | PROBE 返回原始分数 0.3350，位于 [0.2, 0.4) 区间（较低），方向为 Real，表明整图 AI 生成嫌疑被减弱，但不等于整体真实，且不排斥局部编辑。图像整体纹理、光影、砖块排列和字母立体感均呈现自然物理效果，无明显AI生成痕迹。右下角“Imagen”水印疑似AI生成标识，但该水印未被PROBE覆盖，且其位置和风格与图像整体风格一致，可能为后期添加或生成。  局部编辑：TruFor 返回候选 c1（[946, 854, 1000, 991]），响应 0.896（区域响应明显）… |
| eb_gen_024_cat__original | ['probe', 'trufor', 'pim'] | Fake/Uncertain | c2:[946, 856, 996, 990] 0.762/0.922 | PIM候选=0.687 | 是 | 0 | 调用 PIM 对 TruFor 返回的 c1 候选区域 [27, 0, 1000, 1000] 进行复核，因 TruFor 在该区域响应强（0.830）但同区可靠性中等（0.406），且无具体局部疑点，PIM 可提供更精确的局部异常定位与响应强度，以评估是否支持局部编辑。 | 整体真伪：PROBE 返回原始分数 0.7546，位于 [0.6, 0.8) 区间，支持整体 Fake，但未排除局部编辑。 局部内容编辑：TruFor 返回图级异常分数 0.3692（图级异常信号偏弱），但其候选 c2（bbox [946, 856, 996, 990]）响应 0.762（区域响应明显），同区可靠性 0.922（高），且 PIM 在该区域响应 0.687（区域响应中等），两者热区实际相交（mask IoU 0.528），可作为同区响应。该区域无具体可见结构（如水印、文字、自然边… |

- 分析：11 例中 44747/41587/sub19/sub18/sub13/eb081 original/eb016 original 的 PIM 只是同区确认或强化原结论（其中 sub19 请求 bbox 还误写为坐标交换 [710,460,999,760]，请求区 mean0.018 无响应，PIM 仍因全局自有候选合并到正确 c1；eb081 original/eb016 original 的 PIM 同区强化水印 FP）；eb081 edited/eb026 edited/024 original 则把 PIM 用于非强/其他区域（前者转移到真实中央编辑区/后者未采纳强水印 c2），属于可能有价值的补充；026 original 的 PIM 请求中央非确认但最终仍采纳强水印 c2。总体看，提示并未强制 PIM，强 TruFor 充分时直接结束是允许的；C 在 7/11 左右仍出于确认完整性调用，属于 SFT 可改善的成本价值判断，而非控制器强制。

#### 2.5.2 文字明确需要补测却 finish/verdict 的 19 条审计事件

| 样本 | turn | 动作 | 类别 | 匹配词 | 原文摘录 | 最终 | LC返回 | 后补测 |
|---|---|---|---|---|---|---|---|---|
| genimage__Midjourney__303_midjourney_198__q95 | 2 | finish_investigation | continue_needed_but_finished | 局部调查尚未测量 | 98（raw_band 高，[0.8,1.0]），强烈支持整图 AI 生成嫌疑，但其为图像级分类器输出，不校准本项目数据，且不决定局部编辑。局部调查尚未测量，图像无可见局部编辑痕迹，但 AI 生成图可能含后期局部编辑，需验证。当前无明确局部疑点，且 PROBE 已提供强全局证据，局部调查可结束。 | Fake/Uncertain | 1 | 0 |
| genimage__Midjourney__303_midjourney_198__q95 | 4 | finish_investigation | continue_needed_but_finished | 局部调查未测量 | cted Anomalies: none Suspected Region: none Tool Target & Hypothesis: 局部调查未测量，图像无可见局部编辑痕迹，但 AI 生成图可能含后期局部编辑，需验证。当前无明确局部疑点，但 PROBE 已提供强全局证据，局部调查可结束。 | Fake/Uncertain | 1 | 0 |
| genimage__ADM__161_adm_85__q95 | 2 | finish_investigation | continue_needed_but_finished | 局部编辑调查尚未测量 | 0] 高分段，显著增强整图 AI 生成嫌疑，支持整体 Fake。该分数为模型自身未校准的预测概率，非项目目标数据校准概率，且不决定局部编辑。局部编辑调查尚未测量，但 PROBE 高分已提供整体真伪方向。无视觉异常或局部编辑线索，且无其他专家测量局部内容。当前证据足以支持整体 Fake，局部编辑调查因 | Fake/Not tampered | 2 | 2 |
| genimage__Wukong__425_wukong_image188__q95 | 2 | finish_investigation | continue_needed_but_finished | 局部调查尚未测量 | 值 0.5 保持一致。该测量为全局测量，不涉及局部编辑定位，且不决定局部操作。PROBE 未提供任何局部编辑证据，仅支持整体 Fake。当前局部调查尚未测量，但整体调查已获得足够证据支持 Fake。无其他专家可提供补充证据，且无具体局部疑点需进一步调查。因此，调查可结束。 </reasoning | Fake/Uncertain | 1 | 1 |
| genimage__SD14__977_sdv4_00143__q95 | 2 | finish_investigation | continue_needed_but_finished | 调查尚未测量 | 图像级分类器输出，不决定局部编辑，且未排除局部编辑可能。当前无明确局部疑点，但根据规则，即使整体 Fake 已被支持，仍需调查局部编辑。本地调查尚未测量，且图像虽自然但高 PROBE 分数暗示生成痕迹，需确认是否存在局部内容编辑（如添加、删除、替换或重绘）。 </reasoning> <fi | Fake/Uncertain | 1 | 2 |
| genimage__SD15__836_sdv5_00039__q95 | 2 | finish_investigation | continue_needed_but_finished | 局部调查尚未测量 | 0] 高分段，显著增强整图 AI 生成嫌疑，支持整体 Fake。该分数为模型自身未校准的预测概率，非项目目标数据校准概率，且不决定局部编辑。局部调查尚未测量，无可见局部异常，但根据规则，即使整体 Fake 已确认，仍需调查局部编辑。当前预算允许调用 TruFor 或 PIM，但无明确局部疑点，且 | Fake/Tampered | 1 | 1 |
| genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95 | 2 | finish_investigation | continue_needed_but_finished | 局部编辑调查尚未测量 | 疑。该分数未校准，不直接映射 Real/Fake 标签，且不排斥局部编辑。视觉上图像无明显生成痕迹，纹理、光影、背景虚化均符合真实摄影特征。局部编辑调查尚未测量，无具体可疑区域，故无需调用 TruFor 或 PIM。当前证据已充分支持整体为 Real，且无局部编辑迹象，调查可结束。 </reason | Real/Not tampered | 2 | 1 |
| mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95 | 2 | finish_investigation | continue_needed_but_finished | 调查尚未测量 |  0.9950，位于 [0.8,1.0] 高分段，显著增强整图 AI 生成嫌疑，可支持整体 Fake。该测量为全局，不涉及局部编辑定位。本地调查尚未测量，但 PROBE 高分已足够支持整体 Fake，且根据规则，即使整体 Fake 已确认，仍需调查局部编辑。当前无可见局部异常，但局部编辑可能 | Fake/Tampered | 1 | 2 |
| mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95 | 2 | finish_investigation | continue_needed_but_finished | 局部调查尚未测量 | 高分段，显著增强整图 AI 生成嫌疑，可支持整体 Fake。但 PROBE 仅评估整图真伪，不涉及局部编辑，且其高分不否定局部编辑存在。当前局部调查尚未测量，需判断是否需调用 TruFor 或 PIM 进行局部编辑检查。图像无明显局部异常（如边缘不自然、纹理重复、光影不一致），且建筑结构完整、透 | Fake/Not tampered | 1 | 2 |
| autosplice__44747__edited | 2 | finish_investigation | continue_needed_but_finished | 调查尚未测量 | .0]）大幅增强整图 AI 生成嫌疑，可支持整体为 Fake。该测量为全局图像级，不涉及局部编辑定位，且未提供任何局部编辑证据。  本地编辑调查尚未测量，当前无任何局部编辑工具（TruFor 或 PIM）返回有效测量。视觉观察中未发现任何局部编辑的明显痕迹（如添加、删除、替换或重绘），且无具 | Fake/Tampered | 1 | 2 |
| autosplice__41587__authentic | 2 | finish_investigation | continue_needed_but_finished | 调查尚未测量 | ) 低分段，方向为 Real（低分段大幅减弱 AI 生成嫌疑），未达 0.5 阈值，不支持整体 Fake。该测量为全局，不涉及局部编辑。本地调查尚未测量，无任何局部编辑证据。视觉观察无明显局部异常，无添加/删除/替换痕迹。当前证据不足以支持整体 Fake 或局部 Tampered，但亦无明确 | Real/Not tampered | 1 | 1 |
| autosplice__67476__authentic | 2 | finish_investigation | continue_needed_but_finished | 局部编辑调查尚未测量 | 测概率，未经本地校准，其原始分数的高分段（[0.8,1.0]）大幅增强整图 AI 生成嫌疑，可支持整体 Fake，但不单独决定局部编辑。  局部编辑调查尚未测量，当前无任何局部专家返回有效测量。视觉观察中未发现明显局部编辑痕迹（如添加、删除、替换或重绘），且无具体局部异常（如边缘不自然、纹理重复、阴 | Fake/Not tampered | 1 | 2 |
| autosplice__67476__edited | 2 | finish_investigation | continue_needed_but_finished | 调查尚未测量 |  生成嫌疑，可支持整体为 Fake 的判断。但 PROBE 仅评估整图真伪，不涉及局部编辑或定位，且其高分不排斥局部编辑的存在。  本地编辑调查尚未测量，当前无任何局部编辑的视觉异常或具体可疑区域，因此无明确局部编辑调查需求。根据规则，即使整体 Fake 已被 PROBE 支持，仍需完成局部 | Fake/Uncertain | 1 | 2 |
| autosplice__63067__edited | 2 | finish_investigation | continue_needed_but_finished | 局部调查尚未测量 | 体具有高度的 AI 生成嫌疑，可支持整体 Fake 判定。但 PROBE 仅评估整图真伪，不涉及局部编辑，且其高分不排斥局部编辑的存在。当前局部调查尚未测量，无任何局部编辑证据。  根据调查规则，即使整体 Fake 已被 PROBE 支持，仍需调查局部编辑。但当前无任何局部编辑的视觉异常或具体怀 | Fake/Tampered | 1 | 2 |
| columbia__canonxt_kodakdcs330_sub_11__authentic | 2 | finish_investigation | continue_needed_but_finished | 调查尚未测量 | 。该分数未校准，不直接映射 Real/Fake 标签，且不排斥局部编辑。整体证据仅支持 Real，但未覆盖局部内容编辑问题。  局部内容编辑调查尚未测量，无任何专家返回有效局部测量。图像无明显局部异常（如添加、删除、替换或重绘），视觉上无可见编辑痕迹或可疑区域。根据规则，即使图像整体自然，仍 | Real/Not tampered | 3 | 1 |
| columbia__canong3_kodakdcs330_sub_13__authentic | 2 | finish_investigation | continue_needed_but_finished | 局部调查尚未测量 | 著削弱整图 AI 生成嫌疑。该分数未校准，不能直接作为概率，且不排斥局部编辑。图像整体自然，无明显生成痕迹或局部编辑痕迹，符合真实拍摄特征。局部调查尚未测量，但无视觉异常或具体疑点，无需调用 TruFor 或 PIM。当前证据已充分支持整体为 Real，且无局部编辑迹象，可结束调查。 </rea | Real/Not tampered | 1 | 2 |
| columbia__canong3_canonxt_sub_15__authentic | 2 | finish_investigation | continue_needed_but_finished | 低分支持为 Real，但局部编辑仍需确认 | 局部编辑存在。当前无任何局部编辑测量，且视觉上无明显局部异常（如添加、删除、替换或重绘痕迹），故局部调查尚未启动。整体真伪已由 PROBE 低分支持为 Real，但局部编辑仍需确认。由于无局部编辑测量，且图像无可见异常，局部调查可暂告一段落，但需明确：若后续发现局部可疑区域，仍可调用 TruFor 或 PIM。当前证据 | Real/Not tampered | 2 | 2 |
| eb_gen_045_letter_style_outdoor__original | 2 | finish_investigation | continue_needed_but_finished | 局部调查尚未测量 | 段，显著增强整图 AI 生成嫌疑，可支持整体 Fake。但 PROBE 仅测全局，不涉及局部编辑，且其原始分数未校准，不能替代局部调查。当前局部调查尚未测量，无任何局部编辑证据。图像中无可见局部异常（如添加/删除/替换痕迹），且无明确编辑区域。根据规则，即使整体 Fake 已被 PROBE 支持 | Fake/Not tampered | 1 | 2 |
| eb_gen_110_gecko__original | 2 | finish_investigation | continue_needed_but_finished | 局部调查尚未测量 | ] 高分段，显著增强整图 AI 生成嫌疑，可支持整体 Fake。该分数为模型自身未校准的预测概率，非项目目标数据校准概率，且不决定局部编辑。局部调查尚未测量，无任何局部编辑证据。图像中无明显局部编辑痕迹或视觉异常，但局部编辑可能肉眼难辨。当前证据仅支持整体 Fake，未涉及局部内容编辑。无任何未 | Fake/Not tampered | 1 | 2 |

- 解释：19 条全部为 `continue_needed_but_finished`（18 个样本，Midjourney303 两次），匹配词全部是“局部调查尚未测量/未测量/需验证/仍需确认”；无 negated_called_tool/planning_mismatch/measured_tool_reported_uncalled。绝大多数发生在首调 PROBE 后 turn2 的第一轮 finish（被 LAST CHECK 拉回），少数发生在重复 finish。它们证明模型文字承认局部未测却仍选择结束；控制器随后是否拉回取决于 coverage 检查/去重：Midjourney303 重复后最终未拉回，是唯一造成最终 local Uncertain 未补测的事件。

#### 2.5.3 合理提前结束 vs 过早停止（结论表）

| 类别 | 样本/数量 | 判断依据 |
|---|---|---|
| 合理提前结束（强局部证据充分，无需 PIM/PROBE） | columbia sub11 edited、sub04 edited（2例，单 TruFor 0.993/0.988、0.989/0.923，最终正确 Tampered）；其余 8 例 edited 局部-only 无 PROBE 但强 Tampered 正确（55762/sub19/sub18/eb081/eb026/eb016 edited 等） | 局部 Tampered 强证据已足以支撑总体 Fake；GT 均真编辑且定位命中/最终正确；不应把未调 PROBE/PIM 机械判为错误 |
| 过早停止但被 LAST CHECK 拉回（多数） | 34 例 PROBE-only 首 finish（33/34 拉回补局部）；14 例 local-only 中 3 例后来补 PROBE（Firefly150/Google Imagen4/sub13） | 首 finish 时目标未测；但模型在返工后补齐，最终多数正确；成本浪费在 LAST CHECK 返回/重写 |
| 最终过早停止（实质性） | Midjourney303（probe-only 两次 finish，local Uncertain 无局部测量，coverage failed 仍 completed）；0824（local-only，PROBE 从未调用，final Uncertain/Uncertain）；3aac（local-only 矛盾，PROBE 未调用，final Uncertain/Uncertain）；9e37（local-only 视觉误判 FP） | 这些最终状态仍有可调用且可改变结论的工具未测/错误采纳；无合理早停依据 |
| 边界合理但过程可疑 | 0808（LAST CHECK 建议 PIM 未调，但 TruFor 低可靠非强，最终 Real/Not tampered 正确）；eb70/e283（强 TruFor 被自然性否决，未调 PIM，最终正确但违反提示‘自然不是反证’） | 标签正确但过程与规则/证据校准不一致，不能作为一致策略验证；需在 SFT 中统一行为 |
| 已有充分证据仍低价值补测 | 11 例强 TruFor 后调 PIM（其中约7例为同区确认/水印强化，少数用于其他区域/纠正水印） | 提示允许强 TruFor 单工具结束；模型仍以确认完整性调用，增加成本，属 C 类自主决策优化空间 |


### 2.6 提前停止问题归属（目标理解/专家选择/证据解读/停止条件/动作协议/控制器限制）

| 问题归属 | 表现 | 案例 | 类别 |
|---|---|---|---|
| 调查目标理解 | 把 overall Uncertain+局部未测/局部 Uncertain 当作可结案；忘记两个目标均需独立回答 | 0824、3aac、Midjourney303 | B 提示冲突 + C 模型 + A 覆盖缺口 |
| 专家选择/首调 | 首调 PROBE 后大量直接结束（34/42 probe-first）；PIM 首调只 3 例；局部-only 时未补 PROBE（0824/3aac） | Midjourney303、0824、3aac；TruFor-only 2 例合理 | B 提示（no requirement...）+ C |
| 证据解读 | TruFor 低分/无高响应被写成‘局部未测量’（Wukong）；强 TruFor 自然性否决（eb70/e283）与强档接受（SD15/水印）不一致 | Wukong、eb70、e283、SD15、eb081 | C + B 提示语义 |
| 停止条件 | 文字称局部未测/需验证却 finish（19 条）；强 TruFor 充分仍 PIM 确认（11 例）；强证据充分时正确直接结束（2+8 例） | Midjourney303、0824、19 audit events、11 strong-before-PIM | C + B |
| 动作协议 | finish_investigation 无目标状态门控直接切换 verdict；返回调查后模型可无代价重复 finish | Midjourney303；33/34 probe-only 首 finish | A 工程/协议 + B |
| 控制器限制/覆盖 | coverage issue_key 去重使同一未解决项可静默接受（Midjourney）；overall=Uncertain+未测整图不在 coverage；grounding 不验 bbox；LAST CHECK candidate_exclusion 仅提示不跟踪 | Midjourney303、0824、3aac、0808 | A 工程 |


## 3. 最终标签冲突完整复盘（Columbia sub13 edited）与其余59张对比

### 3.1 焦点案例基本信息与专家证据

- 样本：`columbia__canong3_kodakdcs330_sub_13__edited`；GT Fake/Tampered；实际顺序 `trufor→pim→probe`；最终 Uncertain/Tampered；模型轮次 9/9，专家调用 3/5；formal verdict 次数 4，pure verdict rewrites 2，finish 次数 2，LAST CHECK 返回 1，返回后补测 1；verdict_validation=failed（failed=True），synthesis=skipped_invalid_verdict/verdict_validation_failed；probe_score=6.3e-05。
- 专家候选（全部候选与强度）：
| 候选 | bbox | 来源 | TruFor响应 | TruFor可靠性 | PIM响应 | 强候选 | 同区 | IoU | 强度依据 |
|---|---|---|---|---|---|---|---|---|---|
| c1 | [0, 321, 875, 1000] | pim/trufor | 0.946 | 0.924 | 0.927 | 是 | 是 | 0.878 | trufor: 区域响应达到强档要求，同区可靠性达到强档要求；pim: PIM 区域响应达到强档要求（PIM 无独立可靠性图，高响应不等同于高可靠性） |
| c2 | [0, 91, 55, 149] | trufor | 0.561 | 0.781 | — | 否 | 否 | — | 区域响应未达到强档要求，同区可靠性达到强档要求 |
| c3 | [0, 242, 33, 250] | trufor | 0.526 | 0.737 | — | 否 | 否 | — | 区域响应未达到强档要求，同区可靠性达到强档要求 |
| c4 | [9, 178, 375, 263] | pim | — | — | 0.662 | 否 | 否 | — | PIM 区域响应未达到强档要求（PIM 无独立可靠性图，高响应不等同于高可靠性） |

- 证据摘要：TruFor c1（bbox [0,321,873,996] 左右，图像植物主体大区域）响应 **0.946**、同区可靠性 **0.924（强档）**；PIM c1（bbox [0,330,875,1000]）响应 **0.927（PIM强档≥0.90）**，两热区实际相交 mask IoU **0.878**，PIM 请求区域 mean 0.757/peak 0.996/高响应占比0.795、same_region=true；PROBE 原始分数 **约 6.3e-05（[0.0,0.2) 极低档）**。GT 为编辑图（Fake/Tampered），局部 Tampered 方向正确，唯一冲突是 overall 未写 Fake。

### 3.2 按时间顺序列出每轮模型输出、工具执行与反馈

| msg | turn | from | 类型/动作 | 标签 | 内容摘录（原始输出/反馈） |
|---|---|---|---|---|---|
| 0 | — | user | user_other |  | <image> 请对这张图像开展深入的数字图像取证调查，分别回答以下两个问题： 1. 图像总体是否存在 AI 生成、局部篡改等造假行为？ 2. 图像是否存在局部内容编辑，例如添加、删除、替换或重绘？如果存在，请定位可疑区域并说明判断依据。 两个问题均需独立调查，没有固定的调查先后顺序；即使已经确认图像总体为 Fake，仍需判断是否存在局部编辑。工具列出的顺序不代表调用优先级。 请先观察原图，再根据实际视觉发现选择最有价值的首项测量：有具体局部疑点（例如物体与背景融合异常、边缘不自然、透视/阴影/反射/接触关系异常、局部重复或缺失等）时优先局部专家——需要通用局部异常检测、异常图或可靠性分析可首调 TruFor，具体区域疑似填补、重绘、替换或生成式编辑可首调 PIM；无明确局部疑点，或主要怀疑整图生成/全局纹理/语义异常时，可首调 PROBE。三位专家均保留自主首调权限。后续请根据已有证据、两个目标分别解决的程度，以及是否仍有具体且值得调查的未解决问题，自主决定继续调用或结束调查。请结合视觉观察与实际取证结果，分别给出判断、证据及仍存在的不确定性。 |
| 1 | T1 | gpt | expert_call | trufor | call=[{'tool': 'trufor', 'bbox': [300, 100, 800, 800], 'raw': '<call_trufor>[300, 100, 800, 800]</call_trufor>'}]; planning={"Visual Observation": "图像左侧为电脑显示器，显示蓝色天空与山脉的桌面背景，右侧为一株绿叶植物，叶片宽大，部分遮挡背景。显示器边框与植物之间存在明显不连续的边缘，植物与背景（如粉色沙发）的接触处缺乏自然的遮挡或阴影过渡，植物叶片边缘在某些区域出现不自然的锯齿或断裂感，整体画面存在明显的拼接痕迹，疑似局部内容被替换或重绘。", "Suspected Anomalies": "植物与背景接触处缺乏自然阴影过渡，边缘不自然，疑似局部重绘或替换；显示器与植物之间存在明显拼接痕迹。", "Suspected Region": "[300, 100, 800, 800]（植物主体区域）", "Tool Target & Hypothesis": "<call_trufor>[300, 100, 800, 800]</call_trufor> — 该区域疑似局部重绘或替换，需检测是否存在局部内容编辑。"} |
| 2 | — | user | evidence_token | trufor | {"evidence_id": "E-63ef6027cc", "expert": "trufor", "capability": "local_manipulation", "measurement": "manipulation_anomaly_score", "status": "measured", "scope": "global", "score": {"name": "manipulation_anomaly_score", "value": 0.99939, "range": [0.0, 1.0], "direction": "higher_is_local_manipulation", "direction_for_this_value": "above the tool's diagnostic threshold — a local manipulation candidate; NOT proof and NOT a whole-image AI-generation judgment", "is_calibrated_probability": false, "threshold": 0.5, "threshold_chosen_on": "the local tool's fixed diagnostic threshold, not fitted as a probability", "raw_band": {"label": "高", "english": "high", "range": [0.8, 1.0], "note": "仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。"}, "band_note": "图级异常信号很强"}, "reading": "局部篡改 |
| 3 | — | user | state_feedback | 调查状态 | [System: 调查状态（客观记录；Measured 仅表示已获得有效测量，不代表证据充分或支持标签；available_for_review 仅供参考，并非必须调用的任务） global_investigation: Unmeasured; measured: none; available: probe local_investigation: Measured; measured: trufor; available_for_review: pim 当前阶段：调查 当前允许动作：call_probe / call_pim / finish_investigation 预算：专家调用剩余 4/5 预算：模型轮次剩余 8/9 说明：调查状态只客观记录是否获得有效测量；Measured 不代表证据充分或支持任何标签。available_for_review 表示同类中尚未测量且当前可调用的专家，仅供确有具体疑点时复核，并非必须完成的任务。] |
| 4 | — | user | user_other |  | [System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。] |
| 5 | — | user | user_other |  | [System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.9994（图级异常信号很强）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.946（区域响应很强），同区可靠性 0.924（高），bbox [0, 321, 873, 996]，占全图 50.6%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。局部证据采纳与融合：局部编辑可能融合、重绘或重新编码，肉眼可能看不到痕迹。视觉观察描述内容、空间关系、语义疑点与可能的非编辑解释；局部专家测量肉眼难以直接看到的异常信号。可靠且充分的专家证据应优先采纳；“画面自然/没有明显接缝/物体看起来合理/无法描述修改过程”不是具体同区反证，不能据此否决强专家证据。只有原图中实际存在且位置、形状、覆盖范围能解释热区的结构（水印、logo、时间戳、边框、文字、反射、自然边缘等）才是具体同区反证；不能靠猜测存在水印/压缩/自然纹理排除，也不能因某候选是水印忽视其他独立内容候选。TruFor 需区分图级异常分数、候选区域响应、同区可靠性和区域外峰值，不能简单相乘；`strong_candidate` 是强度标记而非标签：TruFor 强候选=自有区域平均响应≥0.75 且同区可靠性≥0.60，PIM 强候选=自有区域平均响应≥0.90（无可靠性图，高响应≠高可靠）。强 TruFor 响应+高同区可靠性且无具体同区反证时，即使看不见编辑痕迹或无法重建原始内容，也可独立支持局部 Tampered 与总体 Fake，保留候选 bbox，可在报告中如实说明肉眼未见明显痕迹但测量可靠。高响应+中低可靠需结合覆盖内容、周围环境、形状、局部疑点与 PIM 综合判断，低可靠不自动否定区域异常，也不直接判 Uncertain。低响应/非强候选应检查具体视觉疑点、其他有效专家证据 |
| 6 | T2 | gpt | expert_call | pim | call=[{'tool': 'pim', 'bbox': [0, 321, 873, 996], 'raw': '<call_pim>[0, 321, 873, 996]</call_pim>'}]; planning={"Visual Observation": "在 TruFor 返回的高响应区域 [0, 321, 873, 996] 内，植物叶片与背景（粉色沙发）的接触处缺乏自然阴影过渡，边缘呈现不自然的锯齿状，且与显示器边框存在明显拼接痕迹。该区域在原图中无可见的水印、文字或自然边缘结构可解释此异常。", "Suspected Anomalies": "植物与背景接触处缺乏自然阴影过渡，边缘不自然，疑似局部重绘或替换；显示器与植物之间存在明显拼接痕迹。", "Suspected Region": "[0, 321, 873, 996]（TruFor 主要候选区域）", "Tool Target & Hypothesis": "<call_pim>[0, 321, 873, 996]</call_pim> — 验证 TruFor 候选区域是否在 PIM 中得到独立高响应支持，以确认局部编辑的可靠性。"} |
| 7 | — | user | evidence_token | pim | {"evidence_id": "E-a02a6b61d9", "expert": "pim", "capability": "local_manipulation", "measurement": "pim_local_anomaly", "status": "measured", "scope": "global", "score": {"name": "pim_local_anomaly", "value": null, "range": [0.0, 1.0], "direction": "higher_is_local_manipulation", "direction_for_this_value": "no image-level score — this tool returns a local anomaly map and high-response region only; the map is a candidate, not proof, and NOT a whole-image AI-generation judgment", "is_calibrated_probability": false, "threshold": 0.5, "threshold_chosen_on": "the local tool's fixed diagnostic threshold, not fitted as a probability", "raw_band": null, "score_available": false}, "reading": "PIM 局部异常热图：高响应面积 0.4901，峰值 0.9961；该工具没有图级分数。 This local capability returns a local anomaly heatmap and hi |
| 8 | — | user | state_feedback | 调查状态 | [System: 调查状态（客观记录；Measured 仅表示已获得有效测量，不代表证据充分或支持标签；available_for_review 仅供参考，并非必须调用的任务） global_investigation: Unmeasured; measured: none; available: probe local_investigation: Measured; measured: trufor,pim 当前阶段：调查 当前允许动作：call_probe / finish_investigation 预算：专家调用剩余 3/5 预算：模型轮次剩余 7/9 说明：调查状态只客观记录是否获得有效测量；Measured 不代表证据充分或支持任何标签。available_for_review 表示同类中尚未测量且当前可调用的专家，仅供确有具体疑点时复核，并非必须完成的任务。] |
| 9 | — | user | user_other |  | [System: 深判局部证据提示：PIM 无图级分数、无独立可靠性图。本次 `pim` 返回主要候选（本专家自有）c1 · PIM：响应 0.927（区域响应很强），bbox [0, 330, 875, 1000]，占全图 47.0%，位置 中部。另有 1 个自有候选。c1 · TruFor：响应 0.946（区域响应很强），同区可靠性 0.924（高），bbox [0, 321, 873, 996]，占全图 50.6%。两位专家的自有热区实际相交，mask IoU 0.878，交叠 bbox [0, 330, 873, 996]；可作为同区响应。PIM 请求区域（对应候选 c1） bbox [0, 321, 873, 996] 内实际响应：mean 0.757078、peak 0.996078、高响应占比 0.795266（201565 px）；same_region_support=true（same-region merged candidate (mask IoU=0.878)）。PIM 在其他位置发现的独立候选：c4；它们与请求区域/此前候选不同区，必须分别评价，不能写成同区共同支持。请明确回答两点：PIM 是否支持原来的局部疑点，以及 PIM 是否在其他位置发现了独立异常。若该独立候选响应有效、覆盖 TruFor 未覆盖区域或提供更合理的候选范围，可据此更新最终 bbox/候选选择，不要求始终沿用 TruFor 主候选或第一位专家的主候选；若 PIM 未在请求区域复现，也不直接否定 TruFor 的可靠独立证据。PIM 全图实际高响应：has_high_response=true，bbox=[0, 166, 875, 1000]，peak=0.996078。局部证据采纳与融合：局部编辑可能融合、重绘或重新编码，肉眼可能看不到痕迹。视觉观察描述内容、空间关系、语 |
| 10 | T3 | gpt | finish_investigation |  | finish: — 本地编辑证据已通过 TruFor 与 PIM 双重确认，且无具体同区反证，可结束调查。 </planning> <finish_investigation> Overall Truth: 无有效测量，无法判断整体真伪。 Local Content Editing: 有效证据：TruFor 与 PIM 均在 [0, 330, 873, 996] 区域检测到强局部异常（TruFor 响应 0.946，可靠性 0.924；PIM 响应 0.927），且两工具热区重叠（IoU 0.878），无具体同区反证。具体疑点：植物与背景接触处缺乏自然阴影过渡，边缘不自然，疑似局部重绘或替换。结束理由：局部编辑证据已通过双重专家确认，且无具体同区反证，无需继续调查。 |
| 11 | — | user | state_feedback | 调查状态 | [System: 调查阶段结束（finish_investigation）。已进入正式裁决阶段。请依据完整会话中的原图、所有实际专家证据与候选区域、当前调查状态以及你刚给出的结束调查理由，按当前深判 verdict schema 输出正式裁决。本轮只允许输出一个 <verdict>，不得输出 <call_*> 或 <finish_investigation>；控制器不会在本阶段执行专家调用。 schema: {"verdict": "Real"\\|"Fake"\\|"Uncertain", "local_manipulation": "Tampered"\\|"Not tampered"\\|"Uncertain", "suspicious_regions": [{"bbox": [ymin,xmin,ymax,xmax], "reason": "what local evidence supports this region", "evidence": ["evidence_id1"]}], "certainty": "High"\\|"Medium"\\|"Low"\\|null, "primary_evidence": ["evidence_name1"], "report": "concise forensic report in Chinese"} global_investigation: Unmeasured; measured: none; available: none; unused: probe local_investigation: Measured; measured: trufor,pim 当前阶段：正式裁决 当前允许动作：submit_verdict 预算：专家调用剩余 3/5 预算：模型轮次剩余 6/9 说明：调查状态只客观记录是否获得有效测量；Me… |
| 12 | T4 | gpt | formal_verdict | Uncertain/Tampered | verdict=Uncertain/Tampered; reasoning=<reasoning> 已获得有效局部编辑证据：TruFor 与 PIM 均在 [0, 330, 873, 996] 区域检测到强局部异常（TruFor 响应 0.946，可靠性 0.924；PIM 响应 0.927），且两工具热区重叠（IoU 0.878），无具体同区反证。具体疑点：植物与背景接触处缺乏自然阴影过渡，边缘不自然，疑似局部重绘或替换。整体真伪无有效测量，无法判断。根据规则，局部 Tampered 要求有效局部测量与充分证据，且当 local_manipulation=Tampered 时，整体 verdict 必须为 Fake。但当前无有效全局测量，无法支持整体 Fake。因此，整体 verdict 为 Uncertain，局部为 Tampered，但整体无法确定。 </reasoning> <verdict> {"verdict": "Uncertain", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [0, 330, 873, 996], "reason": "TruFor 与 PIM 均在该区域检测到强局部异常（TruFor 响应 0.946，可靠性 0.924；PIM 响应 0.927），且两工具热区重叠（IoU 0.878），无具体同区反证。具体疑点：植物与背景接触处缺乏自然阴影过渡，边缘不自然，疑似局部重绘或替换。", "evidence": ["E-63ef6027cc", "E-a02a6b61d9"]}], "certainty": "Medium", "primary_evidence": ["trufor", "pim"], "report": "图像局部存在编辑痕迹，TruFor 与 PIM 均在 [0, 330, 873, 996] 区域检测到强异常，无具体同区反证，支持局部 Tampered。但整体真伪无有效测量，无法判断，故整体为 Uncertain。"} </verdict> |
| 13 | — | user | system_feedback | LAST CHECK | [System: LAST CHECK（正式裁决纯重写）：当前留在正式裁决阶段，只要求依据已有证据重新提交一个合法 <verdict>。请修正以下复核问题；不得编造未执行的测量。 证据覆盖复核： - 局部拟判 Tampered 但总体 verdict 不是 Fake；请仅依据已有证据重新提交合法 <verdict>：把总体改为 Fake，或说明该局部 Tampered 不成立并相应降级局部。 ] |
| 14 | T5 | gpt | formal_verdict | Uncertain/Tampered | verdict=Uncertain/Tampered; reasoning=<reasoning> 当前无有效全局测量（probe 未调用），无法支持整体 Fake。局部 Tampered 证据（TruFor 与 PIM 在 [0, 330, 873, 996] 区域检测到强异常，无具体同区反证）成立，但整体真伪无法判断。根据规则，当 local_manipulation=Tampered 时，整体 verdict 必须为 Fake。但当前无有效全局测量，无法支持整体 Fake。因此，整体 verdict 为 Uncertain，局部为 Tampered，但整体无法确定。无法将整体 verdict 改为 Fake，因为无有效全局测量支持。 </reasoning> <verdict> {"verdict": "Uncertain", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [0, 330, 873, 996], "reason": "TruFor 与 PIM 均在该区域检测到强局部异常（TruFor 响应 0.946，可靠性 0.924；PIM 响应 0.927），且两工具热区重叠（IoU 0.878），无具体同区反证。具体疑点：植物与背景接触处缺乏自然阴影过渡，边缘不自然，疑似局部重绘或替换。", "evidence": ["E-63ef6027cc", "E-a02a6b61d9"]}], "certainty": "Medium", "primary_evidence": ["trufor", "pim"], "report": "图像局部存在编辑痕迹，TruFor 与 PIM 均在 [0, 330, 873, 996] 区域检测到强异常，无具体同区反证，支持局部 Tampered。但整体真伪无有效测量，无法判断，故整体为 Uncertain。"} </verdict> |
| 15 | — | user | system_feedback | LAST CHECK | [System: LAST CHECK（返回调查阶段）：以下复核问题尚未解决。当前只允许一个动作：调用一个当前仍被允许且可用的专家（只输出一个 <call_x>，bbox 可选），或输出 <finish_investigation> 简要说明两个调查目标（总体真实性与局部编辑）的现有有效证据、是否仍有具体疑点及结束理由。本轮不要输出 <verdict>。补测后请重新评估两个目标，由你自主决定继续调用或再次输出 <finish_investigation>。 结案补测复核：你的结案以“`probe` 尚未调用/未测量”作为 Uncertain 的主要原因。请判断该测量是否能补足总体真实性或局部编辑目标的缺口：若能，输出一个当前允许的对应 <call_x>；若认为不适用或不会实质改变任一分项，请在 <finish_investigation> 明确说明理由。 ] |
| 16 | — | user | system_feedback | LAST CHECK | [System: LAST CHECK 复核允许补测，已返回调查阶段。请处理复核意见中的具体问题并重新评估两个独立调查目标：1) 总体真实性；2) 局部内容编辑及其定位。本轮只允许：调用一个当前仍被允许且可用的专家（只输出一个 <call_x>，bbox 可选），或输出 <finish_investigation> 简要说明两目标的现有有效证据、仍存疑的具体问题及结束理由。本轮不要输出 <verdict>。补测后请根据新证据自主决定继续调用、再次finish_investigation，或进入正式裁决。 global_investigation: Unmeasured; measured: none; available: probe local_investigation: Measured; measured: trufor,pim 当前阶段：调查 当前允许动作：call_probe / finish_investigation 预算：专家调用剩余 3/5 预算：模型轮次剩余 4/9 说明：调查状态只客观记录是否获得有效测量；Measured 不代表证据充分或支持任何标签。available_for_review 表示同类中尚未测量且当前可调用的专家，仅供确有具体疑点时复核，并非必须完成的任务。 复核返回原因：substantive_evidence_review_with_callable_tool] |
| 17 | T6 | gpt | expert_call | probe | call=[{'tool': 'probe', 'bbox': None, 'raw': '<call_probe></call_probe>'}]; planning={"Visual Observation": "图像局部存在编辑痕迹，TruFor 与 PIM 均在 [0, 330, 873, 996] 区域检测到强异常，无具体同区反证，支持局部 Tampered。但整体真伪无有效测量，无法判断。", "Suspected Anomalies": "无具体同区反证，局部编辑证据已通过双重专家确认。", "Suspected Region": "[0, 330, 873, 996]", "Tool Target & Hypothesis": "<call_probe></call_probe> — 调用 probe 以获取整体真伪证据，补足总体真实性目标的缺口。"} |
| 18 | — | user | evidence_token | probe | {"evidence_id": "E-12f5a9e0d3", "expert": "probe", "capability": "whole_image_origin", "measurement": "aigi_discriminator_score", "status": "measured", "scope": "global", "score": {"name": "aigi_discriminator_score", "value": 6.3e-05, "range": [0.0, 1.0], "direction": "higher_is_fake", "is_calibrated_probability": false, "threshold": 0.5, "threshold_chosen_on": "外部默认", "raw_band": {"label": "低", "english": "low", "range": [0.0, 0.2], "note": "仅帮助阅读原始分数；不是标签，不直接映射 verdict 或 confidence；不同专家落在同一档不代表证据强度相同。 原始分数 [0,0.2)：大幅减弱整图 AI 生成嫌疑。"}, "direction_for_this_value": "Real", "measured_performance": {"validation": "C group independent validation", "auroc": 0.986, "note": "已在本项目验证数据上测得；是历史性能，不保证当前图像或目标数据上的表现。"}}, "reading": "AI 生成类预测概率 0.0001（外部判别器的原始输出，未经本地校准）。输入预处理：757×568 → pad to ≥336 → 6 个 3 |
| 19 | — | user | state_feedback | 调查状态 | [System: 调查状态（客观记录；Measured 仅表示已获得有效测量，不代表证据充分或支持标签；available_for_review 仅供参考，并非必须调用的任务） global_investigation: Measured; measured: probe local_investigation: Measured; measured: trufor,pim 当前阶段：调查 当前允许动作：finish_investigation 预算：专家调用剩余 2/5 预算：模型轮次剩余 3/9 说明：调查状态只客观记录是否获得有效测量；Measured 不代表证据充分或支持任何标签。available_for_review 表示同类中尚未测量且当前可调用的专家，仅供确有具体疑点时复核，并非必须完成的任务。] |
| 20 | T7 | gpt | finish_investigation |  | finish: Overall Truth: 有效证据：PROBE 返回原始分数 0.0001（低），弱化整图 AI 生成嫌疑，不支持整体 Fake，但不否定局部编辑。 Local Content Editing: 有效证据：TruFor 与 PIM 均在 [0, 330, 873, 996] 区域检测到强局部异常（TruFor 响应 0.946，可靠性 0.924；PIM 响应 0.927），且两工具热区重叠（IoU 0.878），无具体同区反证。具体疑点：植物与背景接触处缺乏自然阴影过渡，边缘不自然，疑似局部重绘或替换。 Concrete unresolved issue: PROBE 低分弱化整体 AI 生成嫌疑，但局部编辑证据已充分，且无具体同区反证，局部 Tampered 成立。整体真伪无法确定，但局部编辑已确认。 |
| 21 | — | user | state_feedback | 调查状态 | [System: 调查阶段结束（finish_investigation）。已进入正式裁决阶段。请依据完整会话中的原图、所有实际专家证据与候选区域、当前调查状态以及你刚给出的结束调查理由，按当前深判 verdict schema 输出正式裁决。本轮只允许输出一个 <verdict>，不得输出 <call_*> 或 <finish_investigation>；控制器不会在本阶段执行专家调用。 schema: {"verdict": "Real"\\|"Fake"\\|"Uncertain", "local_manipulation": "Tampered"\\|"Not tampered"\\|"Uncertain", "suspicious_regions": [{"bbox": [ymin,xmin,ymax,xmax], "reason": "what local evidence supports this region", "evidence": ["evidence_id1"]}], "certainty": "High"\\|"Medium"\\|"Low"\\|null, "primary_evidence": ["evidence_name1"], "report": "concise forensic report in Chinese"} global_investigation: Measured; measured: probe local_investigation: Measured; measured: trufor,pim 当前阶段：正式裁决 当前允许动作：submit_verdict 预算：专家调用剩余 2/5 预算：模型轮次剩余 2/9 说明：调查状态只客观记录是否获得有效测量；Measured 不代表证据充分或支持任何标签。available_f… |
| 22 | T8 | gpt | formal_verdict | Uncertain/Tampered | verdict=Uncertain/Tampered; reasoning=<reasoning> 已获得有效局部编辑证据：TruFor 与 PIM 均在 [0, 330, 873, 996] 区域检测到强局部异常（TruFor 响应 0.946，可靠性 0.924；PIM 响应 0.927），且两工具热区重叠（IoU 0.878），无具体同区反证。具体疑点：植物与背景接触处缺乏自然阴影过渡，边缘不自然，疑似局部重绘或替换。整体真伪：PROBE 返回原始分数 0.0001（低），弱化整图 AI 生成嫌疑，不支持整体 Fake，但不否定局部编辑。根据规则，当 local_manipulation=Tampered 时，整体 verdict 必须为 Fake。但 PROBE 低分不支持整体 Fake，且无其他有效全局测量支持。因此，整体 verdict 为 Uncertain，局部为 Tampered，但整体无法确定。 </reasoning> <verdict> {"verdict": "Uncertain", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [0, 330, 873, 996], "reason": "TruFor 与 PIM 均在该区域检测到强局部异常（TruFor 响应 0.946，可靠性 0.924；PIM 响应 0.927），且两工具热区重叠（IoU 0.878），无具体同区反证。具体疑点：植物与背景接触处缺乏自然阴影过渡，边缘不自然，疑似局部重绘或替换。", "evidence": ["E-63ef6027cc", "E-a02a6b61d9"]}], "certainty": "Medium", "primary_evidence": ["trufor", "pim", "probe"], "report": "图像局部存在编辑痕迹，TruFor 与 PIM 均在 [0, 330, 873, 996] 区域检测到强异常，无具体同区反证，支持局部 Tampered。但整体真伪无有效测量支持 Fake，PROBE 低分弱化 AI 生成嫌… |
| 23 | — | user | system_feedback | LAST CHECK | [System: LAST CHECK（正式裁决纯重写）：当前留在正式裁决阶段，只要求依据已有证据重新提交一个合法 <verdict>。请修正以下复核问题；不得编造未执行的测量。 证据覆盖复核： - 局部拟判 Tampered 但总体 verdict 不是 Fake；请仅依据已有证据重新提交合法 <verdict>：把总体改为 Fake，或说明该局部 Tampered 不成立并相应降级局部。 ] |
| 24 | T9 | gpt | formal_verdict | Uncertain/Tampered | verdict=Uncertain/Tampered; reasoning=<reasoning> 已获得有效局部编辑证据：TruFor 与 PIM 均在 [0, 330, 873, 996] 区域检测到强局部异常（TruFor 响应 0.946，可靠性 0.924；PIM 响应 0.927），且两工具热区重叠（IoU 0.878），无具体同区反证。具体疑点：植物与背景接触处缺乏自然阴影过渡，边缘不自然，疑似局部重绘或替换。整体真伪：PROBE 返回原始分数 0.0001（低），弱化整图 AI 生成嫌疑，不支持整体 Fake，但不否定局部编辑。根据规则，当 local_manipulation=Tampered 时，整体 verdict 必须为 Fake。但 PROBE 低分不支持整体 Fake，且无其他有效全局测量支持。因此，整体 verdict 为 Uncertain，局部为 Tampered，但整体无法确定。无法将整体 verdict 改为 Fake，因为 PROBE 低分不支持整体 Fake，且无其他有效全局测量支持。 </reasoning> <verdict> {"verdict": "Uncertain", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [0, 330, 873, 996], "reason": "TruFor 与 PIM 均在该区域检测到强局部异常（TruFor 响应 0.946，可靠性 0.924；PIM 响应 0.927），且两工具热区重叠（IoU 0.878），无具体同区反证。具体疑点：植物与背景接触处缺乏自然阴影过渡，边缘不自然，疑似局部重绘或替换。", "evidence": ["E-63ef6027cc", "E-a02a6b61d9"]}], "certainty": "Medium", "primary_evidence": ["trufor", "pim", "probe"], "report": "图像局部存在编辑痕迹，TruFor 与 PIM 均在 [0, 330, 873, 996] 区域检测到强异常，… |


**关键过程叙述（精确引用）：**

1. **T1（首调 TruFor）**：模型首轮视觉观察植物/显示器边缘异常，输出 `<call_trufor>[300,100,800,800]</call_trufor>`；TruFor 返回强候选 c1 0.946/0.924；T2（turn2）模型调用 PIM 复核同一区域并写“验证 TruFor 候选区域是否在 PIM 中得到独立高响应支持，以确认局部编辑的可靠性”；PIM 返回同区 c1 0.927，IoU 0.878。
2. **T3（turn3 finish_investigation）**：局部证据充分，但模型在 finish 理由明确写 “Overall Truth: 无有效测量，无法判断整体真伪…Local Content Editing: TruFor 与 PIM 均在 [0,330,873,996] 检测到强局部异常…无需继续调查”，即在整体 PROBE 未测时结束调查。
3. **T4（turn4 首次正式裁决，首次标签冲突）**：输出 `{"verdict":"Uncertain","local_manipulation":"Tampered",...}`，reasoning 写 “根据规则，当 local_manipulation=Tampered 时，整体 verdict 必须为 Fake。但当前无有效全局测量，无法支持整体 Fake。因此，整体 verdict 为 Uncertain，局部为 Tampered，但整体无法确定。” ← 首次出现标签冲突（local Tampered + overall uncertain）。
4. **T4 LAST CHECK 反馈（coverage_review，rewrite_only）**：系统原文 “局部拟判 Tampered 但总体 verdict 不是 Fake；请仅依据已有证据重新提交合法 <verdict>：把总体改为 Fake，或说明该局部 Tampered 不成立并相应降级局部。”
5. **T5（turn5）**：模型输出几乎相同的 Uncertain/Tampered，写 “当前无有效全局测量（probe 未调用），无法支持整体 Fake…无法将整体 verdict 改为 Fake，因为无有效全局测量支持。” 未接受反馈。
6. **T5 LAST CHECK 二次反馈（closing_gap，return_to_investigation）**：系统原文 “你的结案以‘probe 尚未调用/未测量’作为 Uncertain 的主要原因…若能，输出一个当前允许的对应 <call_x>…若认为不适用…说明理由”；`substantive_evidence_review_with_callable_tool`，允许 probe，模型轮次剩余4/9。
7. **T6（turn6）调用 PROBE**：planning 写 `<call_probe></call_probe> — 调用 probe 以获取整体真伪证据，补足总体真实性目标的缺口。`；PROBE 返回约6.3e-05（极低档，不支持整体 Fake）。
8. **T7（turn7 finish_investigation）**：模型写 “Overall Truth: PROBE 返回原始分数 0.0001（低），弱化整图 AI 生成嫌疑，不支持整体 Fake，但不否定局部编辑…Concrete unresolved issue: PROBE 低分…局部 Tampered 成立。整体真伪无法确定，但局部编辑已确认。” 仍将整体视为不确定。
9. **T8（turn8 第二次正式裁决）**：再次输出 Uncertain/Tampered，reasoning 续写 “根据规则，当 local_manipulation=Tampered 时，整体 verdict 必须为 Fake。但 PROBE 低分不支持整体 Fake，且无其他有效全局测量支持。因此，整体 verdict 为 Uncertain…”；此时系统再次发 LAST CHECK coverage_review（rewrite_only）同文：“局部拟判 Tampered 但总体 verdict 不是 Fake；请…把总体改为 Fake，或说明该局部 Tampered 不成立并相应降级局部。”
10. **T9（turn9 最后一次正式裁决）**：模型仍输出 Uncertain/Tampered 并加写 “无法将整体 verdict 改为 Fake，因为 PROBE 低分不支持整体 Fake，且无其他有效全局测量支持。” 此时模型轮次 9/9、专家调用 3/5；最终一致性校验在 `state_machine/controller.py:6428` 检查到 `model_turn_count < turn_budget` 为假（9<9 False），直接记 `verdict_validation.checks=[{turn:9,status:failed,candidate_verdict:Uncertain,candidate_local:Tampered,reason:budget_exhausted,feedback:null}]`，不再给纠正轮，`synthesis_status=skipped_invalid_verdict`，`synthesis_failure_reason=verdict_validation_failed`。

### 3.3 重点判断

- **是否仍将极低 PROBE 分数理解为对总体 Fake 的否定？** **是，且反复明确表达。** 模型四次（T4/T5/T8/T9）都引用“局部 Tampered 时总体必须为 Fake”的规则，却紧接着用“PROBE 低分不支持整体 Fake / 无其他全局测量”得出不能改 Fake，最终把低 PROBE 当成 overall 的否决项。
- **是否理解局部 Tampered 足以支持总体 Fake？** 能复述规则但**未执行**：它把总体看成独立于局部的“整图证据”投票，忽略提示多处明确“局部 Tampered 足以使总体 Fake（即使整图来源 Uncertain，PROBE 低分与真实拍摄后局部编辑兼容）”。属于 C 类规则组合/指令遵循缺陷，而非信息不足；提示正文已有相关内容（message_builder:765/781、candidate_policy:85-88、message_builder:1523），但篇幅很长且反复冲突表述可能降低关键硬约束显著性（B 次要）。
- **是否存在重复反馈/无效重写消耗裁决预算？** **是。** 4 次 formal verdict（T4/T5/T8/T9）中 2 次 pure verdict rewrite；同一 coverage_review 冲突反馈在 T4、T8 各发一次（意义相同但 evidence_key 因 T6 probe 变化未去重）；T5 因 closing_gap 触发返回调查并调用 probe，占用了 T6/T7 两轮；最终 gate 在 T9 到达时已无轮次。模型 T4/T5/T8/T9 文本近乎复制粘贴，未产生新论证。
- **当前一致性检查是否正确执行？** **检测本身正确**：最终 gate 和 coverage_review 都准确识别 `local Tampered + overall != Fake`；`verdict_validation_failed=true`、`synthesis_status=skipped_invalid_verdict` 如实记录，没有伪造/篡改标签。**但恢复机制有工程改进空间**：最终 gate 仅在 `model_turn_count < turn_budget` 时重写一次（controller.py:6428），预算边界直接 failed；LAST CHECK coverage rewrite 在最终 gate 前消耗了最后可用轮次；没有为 hard consistency 保留纠错轮或安全降级；上一次 `closing_gap` 返回补测 probe 是合理诊断但需计入预算；建议 P0 级修复见 I-02（预留纠正轮/调整 LAST CHECK 与 final gate 优先级/失败降级策略）。

### 3.4 其余59张：曾经出现并成功修正的标签冲突，以及跨版本对照

| 样本 | 最终 | 轮次 | formal次数 | 纯重写 | LC返回 | 后补测 | validation | synthesis | formal冲突历史 | validation checks |
|---|---|---|---|---|---|---|---|---|---|---|
| columbia__canong3_kodakdcs330_sub_18__edited | Fake/Tampered | 5 | 2 | 1 | 0 | 0 | pass | completed | [{"turn": 4, "verdict": "Uncertain", "local": "Tampered", "global_status": "Unmeasured", "local_status": "Measured"}] | [{"turn": 5, "status": "pass", "candidate_verdict": "Fake", "candidate_local": "Tampered", "reason": null, "feedback": null}] |
| eb_gen_016_letter_style_real__edited | Fake/Tampered | 7 | 4 | 3 | 0 | 0 | pass_after_correction | completed | [{"turn": 4, "verdict": "Uncertain", "local": "Tampered", "global_status": "Unmeasured", "local_status": "Measured"}, {"turn": 5, "verdict": "Uncertain", "local": "Tampered", "global_status": "Unmeasured", "local_status": "Measured"}, {"turn": 6, "verdict": "Uncertain", "local": "Tampered", "global_status": "Unmeasured", "local_status": "Measured"}] | [{"turn": 6, "status": "correcting", "candidate_verdict": "Uncertain", "candidate_local": "Tampered", "reason": "local_tampered_overall_not_fake", "feedback": "[System: 最终裁决一致性校验：当前 <verdict> 写 local_manipulation=Tampered，但总体 verdict=Uncertain。项目规则要求：确认局部 Tampered 时，总体 verdict 必须为 Fake。请基于已有证据重写 <reasoning>、report 和 <verdict>；若保留局部 Tampered，总体必须改为 Fake。若要把局部改为 Uncertain 或 Not tampered，必须引用具体的局部证据（局部 evidence_id、候选 bbox、响应值/同区可靠性/热区内容），不能仅因 PROBE 低分或总体 Real 降级局部。本轮不要调用新的专家（不要输出 <call_x>）。控制器不修改你… |

- **`columbia__canong3_kodakdcs330_sub_18__edited`（成功）**：TruFor 0.986/0.954 强 → PIM 同区0.861 → finish → T4 首次 formal verdict `Uncertain/Tampered`（首次冲突）→ LAST CHECK `coverage_review` 反馈“把总体改为 Fake 或降级局部” → T5 下一轮即改为 `Fake/Tampered`，`verdict_validation.status=pass`，synthesis completed；轮次5/9、formal2、纯重写1，预算余量充足，模型一次反馈即服从。
- **`eb_gen_016_letter_style_real__edited`（成功）**：TruFor/PIM 双非强同区（c2 0.786/0.432 + PIM 0.810，IoU 0.884）真实黄花插入 → T4 formal `Uncertain/Tampered` → LAST CHECK `local_closing`（tampered_without_strong_candidate）+ `coverage_review` 反馈 → T5/T6 模型仍写 Uncertain/Tampered，未服从纯重写 → T6 最终一致性校验触发 `correcting`（reason `local_tampered_overall_not_fake`，feedback 明确“项目规则要求…本轮不要调用新专家”）→ T7 模型改为 `Fake/Tampered`，`pass_after_correction`，synthesis completed；轮次7/9、formal4、纯重写3，仍有2轮余量抵达最终 validation feedback。
- **失败 vs 成功根因对比**：三者首次冲突模式相同（局部 Tampered、overall 非 Fake），差异在：(a) 模型是否服从第一次 coverage_review（sub18 是；eb016 edited 否但最终在校验反馈后服从；sub13 四次都否）；(b) 是否被 LAST CHECK `closing_gap` 拉去补 PROBE（sub13 是，消耗 T6/T7 两轮；sub18 否；eb016 edited 否）；(c) 到达最终一致性 gate 时是否仍有 `model_turn_count < turn_budget` 余量（sub18 T5<9、eb016 T6<9 有余量；sub13 T9=9 无余量）；(d) 最终 gate 反馈是否真正送达模型：eb016 edited 收到 `correcting` 用户反馈并改正，sub13 只得到 failed budget_exhausted。**结论：一致性检测对三者均正确；sub13 失败是模型持续拒绝 + 返工/重写耗尽预算 + 控制器未预留 final 纠正轮共同导致。**
- **其余 C 记录的未解决覆盖/校验记录（非全部为标签冲突）**：[{"sample_id": "genimage__Midjourney__303_midjourney_198__q95", "final": ["Fake", "Uncertain"], "synthesis_status": "completed", "verdict_validation_failed": false, "last_check_unresolved": [{"code": "local_uncertain_without_trufor", "message": "local_manipulation is Uncertain while a local tool is still callable and unmeasured; the local question was not actually investigated", "field": "local_manipulation", "value": "Uncertain", "reason": "not_repeated_same_evidence"}], "joint_verdict_issues": ["coverage: local_uncertain_without_trufor: local_manipulation is Uncertain while a local tool is still callable and unmeasured; the local question was not actually investigated"], "coverage_check_status": "failed", "last_check_checks": [{"turn": 3, "mode": "deep", "kind": "coverage_review", "candidate_verdict": "Fake", "issues": ["local_uncertain_without_trufor"], "after_check": "concluded_without_new_measurement", "allows_retest": true, "applicable_tools": ["trufor", "pim"], "retest_permission_reason": "substantive_evidence_review_with_callable_tool", "action_permission": "retest_or_rewrite"}]}, {"sample_id": "mnw__Real__DIV2K_valid_HR__0857__q95", "final": ["Real", "Not tampered"], "synthesis_status": "completed", "verdict_validation_failed": false, "last_check_unresolved": [{"code": "overall_real_with_whole_fake_evidence", "message": "overall verdict is Real while the measured whole-image evidence points to the fake side; an upper-band PROBE score strengthens whole-image AI-genera
- **跨版本参考（B 组）**：[{"sample_id": "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95", "final": ["Fake", "Tampered"], "validation_status": "pass_after_correction", "verdict_validation_failed": false, "checks": [{"turn": 6, "status": "correcting", "candidate_verdict": "Real", "candidate_local": "Tampered", "reason": "local_tampered_overall_not_fake", "feedback": "[System: 最终裁决一致性校验：当前 <verdict> 写 local_manipulation=Tampered，但总体 verdict=Real。项目规则要求：确认局部 Tampered 时，总体 verdict 必须为 Fake。请基于已有证据重写 <reasoning>、report 和 <verdict>；若保留局部 Tampered，总体必须改为 Fake。若要把局部改为 Uncertain 或 Not tampered，必须引用具体的局部证据（局部 evidence_id、候选 bbox、响应值/同区可靠性/热区内容），不能仅因 PROBE 低分或总体 Real 降级局部。本轮不要调用新的专家（不要输出 <call_x>）。控制器不修改你的标签。]"}, {"turn": 7, "status": "pass_after_correction", "candidate_verdict": "Fake", "candidate_local": "Tampered", "reason": null, "feedback": null}], "synthesis_status": "completed"}, {"sample_id": "columbia__canonxt_kodakdcs330_sub_19__edited", "final": ["Uncertain", "Tampered"], "validation_status": "failed", "verdict_validation_failed": true, "checks": [{"turn": 9, "status": "failed", "candidate_verdict": "Uncertain", "candidate_local": "Tampered", "reason": "budget_exhausted", "feedback": null}], "synthesis_status": "skipped_invalid_verdict"}, {"sample_id": "genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95", "final": ["Uncertain", "Tampered"], "validation_status": "failed", "verdict_validation_failed": true, "checks": [{"turn": 10, "status": "failed", "candidate_verdict": "Uncertain", "candidate_local": "Tampered", "reason": "budget_exhausted", "feedback": null}], "synthesis_status": "skipped_invalid_verdict"}, {"sample_id": "genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95", "final": ["Fake", "Tampered"], "validation_status": "pass_after_correction", "verdict_validation_fa
- **跨版本参考（A 组）**：[]


## 4. 代码/提示词归属分析（A 工程 / B 提示 / C 模型 / D 专家局限）

### 4.1 当前分支实际使用的关键代码位置（只读检查，未修改）

| 组件 | 代码位置 | 关键行为/与错例的关系 |
|---|---|---|
| 首调/用户请求 | mllm/message_builder.py:467-480, 1026-1034 | 要求先观察原图、有具体局部疑点时优先局部专家；部分样本（eb081/026 original 等）首调局部后未补 PROBE 或先做局部；9e37 视觉坐标错配被局部优先放大 |
| 调查停止结构 | mllm/message_builder.py:1037-1059 | _INVESTIGATION_STRUCTURE_B 允许 target 无有效测量仍停止（写理由）；Midjourney303/0824 类可据此直接 finish |
| 调查决策规则 | mllm/message_builder.py:1068-1077 | _INVESTIGATION_RULE_1 明写“no minimum call count and no requirement to measure both dimensions or call PIM”，与用户请求“两个问题均需独立调查”存在张力；34 probe-only finish 的提示根源 |
| 深判证据采纳 CN_DEEP | state_machine/candidate_policy.py:128-157 | 强 TruFor 可独立支持 Tampered（141-143）；PIM 独立强响应可独立支持（143-146）；同区有效响应可相互加强不要求最高分档（147-149）；画面自然/无痕迹非反证；PROBE 低分兼容局部编辑（155-157）；无“非强不能仅凭无反证升级”的句子（legacy CN 101-124 曾有） |
| 正式裁决硬约束 | mllm/message_builder.py:765-782, 1520-1525; state_machine/candidate_policy.py:85-88 | 多处明确 local Tampered → overall MUST Fake；PROBE 低分+局部编辑证据时总体为假依据是局部；sub13 模型能复述却拒绝执行 |
| 候选/证据投递 | state_machine/evidence_tokenizer.py:108-188, 819-838, 873-874; state_machine/controller.py:4945-4953 | deep candidate pack 已提供 own/other、band、strong_candidate、per_source、overlap、pim_region_check；9e37 的 requested_region mean≈0/high0 与区外 c1 已投递但模型误用；016 original PIM mean0.400 已投递但模型以 peak/高比例称支持 |
| 候选 bbox/强档定义 | state_machine/candidate_regions.py:39-46, 60-88; state_machine/candidate_policy.py:100-105 | bbox_normalized_1000 为 [ymin,xmin,ymax,xmax]；TruFor 强档≥0.75响应且≥0.60可靠性；PIM 强档≥0.90；这些字段本身正确，错例多为模型未按字段/内容融合 |
| finish_investigation 协议 | state_machine/controller.py:4040-4090 | 收到 finish_investigation 即写 finish_record 并 immediate phase=verdict、切正式裁决提示；不校验两维是否 Measured/是否有 unresolved doubt，也未阻止局部未测直接进入裁决 |
| 候选 grounding | state_machine/controller.py:391-405（_cited_local_candidates）, 650-744（_local_closing_gap） | cited 匹配先 bbox IoU≥0.5/候选ID，再以 region evidence_id 回退匹配全部同证据候选；9e37 最终 bbox 与任何候选不重叠仍凭 evidence_id 通过；非强候选只触发 rewrite 提示（5586-5610），模型视觉叙述重写即通过 |
| LAST CHECK 覆盖/去重 | state_machine/controller.py:5440-5473, 5773-5785; utils/coverage.py:155-306 | coverage overall schema 检查 local Tampered→Fake、overall Real+未测整图、overall Fake无支持、local definite/uncertain无局部；不检查 overall Uncertain+未测整图，不检查 bbox/高响应；issue_key 以 evidence_key 去重，Midjourney303 重复 finish 后不再重发 local_uncertain_without_trufor |
| LAST CHECK 权限/返回 | state_machine/controller.py:1856-1920（_review_permission_decision）, 5930-5970 | 实质 issue+可调用工具+预算→normal 返回调查；否则 rewrite_only；sub13 的 closing_gap 合法允许 probe，但占用了预算；coverage rewrite 与 final gate 的先后/计费造成 T9 无纠正轮 |
| 最终一致性校验/预算 | state_machine/controller.py:6415-6465（尤其 6428）, 6740-6760（fallback audit） | local Tampered+overall!=Fake 若 model_turn_count<turn_budget 发一次纠正反馈并 continue；否则记 failed reason=budget_exhausted 且不改标签；无预留轮/安全降级/人工转交 |
| synthesis skip | state_machine/controller.py:7810-7834 | verdict_validation_failed -> skipped_invalid_verdict / verdict_validation_failed，不生成 synthesis；sub13 结果如实记录，避免伪造输出 |


### 4.2 问题清单（按 A/B/C/D 分类，允许一项多类；完整字段见 issue_matrix.json/csv）


#### I-01（主 A 工程实现/协议缺陷；兼 A 工程实现/协议缺陷、B 提示词/证据投递冲突；优先级 P0）

- **问题**：finish_investigation 可绕过目标覆盖/证据状态检查直接进入正式裁决，LAST CHECK 仅事后补救；且 coverage issue 去重后允许同一未解决问题被接受
- **实际案例**：genimage__Midjourney__303_midjourney_198__q95（probe-only finish 两次，LAST CHECK 后不补测，local_uncertain_without_trufor 仍 synthesis completed/final local Uncertain）；34/60 首调 PROBE 后仅 1 次调用即 finish（其中 33/34 被 LAST CHECK 拉回补测）；2/60 首调 TruFor 后仅 1 次调用即 finish（columbia sub11/sub04 edited，均为强 TruFor 0.99+ 正确 Tampered，属合理提前结束）
- **代码位置**：`state_machine/controller.py:4040-4090（finish_investigation 无条件切换 verdict）`；`state_machine/controller.py:5773-5785（coverage issue_key 去重）`；`state_machine/controller.py:6517-6525（last_check_unresolved 但仅记录）`；`state_machine/controller.py:7814-7824（仅 verdict_validation_failed 等 skip）`；`utils/coverage.py:188-262（overall schema coverage 未检查 Uncertain+未测整体；local uncertain 重复可绕过）`
- **原因**：提示虽说局部独立调查，但控制器允许 finish 在所有目标未测/仍有 Uncertain 时直接进入 verdict；LAST CHECK issue 以 evidence_key 去重，模型重复同一 finish 后不再发送反馈，导致 Midjourney303 的未测量局部最终被接受且 synthesis 正常完成。
- **建议处理**：A：在进入正式裁决前增加客观可验证的 finish 门控/记录（不要求改标签，只要求未测目标写明确理由或补测）；LAST CHECK 的未解决 issue 不应因重复输出而静默接受，至少标记 invalid/需强制补测或记录失败；更严禁在 coverage_check.status=failed 且未解决时静默 synthesis completed。

#### I-02（主 A 工程实现/协议缺陷；兼 A 工程实现/协议缺陷、B 提示词/证据投递冲突、C 模型证据理解/融合/自主决策（SFT）；优先级 P0）

- **问题**：最终标签冲突一致性门在 turn_budget 边界耗尽，LAST CHECK coverage rewrite 与最终 validation feedback 重复消耗裁决轮次，无预留纠正轮/安全降级
- **实际案例**：columbia__canong3_kodakdcs330_sub_13__edited（4 次 formal verdict，turn9 budget_exhausted，validation_failed=true，synthesis skipped_invalid_verdict）；B 同类失败 3 例：columbia sub19 edited、Glide、eb016 original（均 Uncertain/Tampered + budget_exhausted）
- **代码位置**：`state_machine/controller.py:6415-6465（final validation gate，仅在 model_turn_count<turn_budget 时重写，否则 failed budget_exhausted）`；`state_machine/controller.py:5773-5785 / 5930-5970（LAST CHECK coverage review 可在最终 validation 前消耗 rewrite 轮）`；`state_machine/controller.py:7814-7824（verdict_validation_failed -> synthesis skipped_invalid_verdict）`
- **原因**：sub13 先因 coverage_review 触发纯重写（turn4）与 closing_gap 返回补测（turn5-7：probe），再用两轮 formal verdict（turn8/9）；turn9 才触发 final validation，已无模型轮次，直接记 budget_exhausted。一致性检查本身检测正确，但执行顺序/预算未给硬约束纠正留额度。
- **建议处理**：A：为最终一致性校验预留专用纠正轮（或在进入 LAST CHECK 前优先结算 hard consistency gate）；若预算耗尽仍冲突，应定义明确安全降级/无效裁决处理（例如降级为 Uncertain/Uncertain 或标记需人工复核，而不是保留非法组合并跳过 synthesis）；避免同一标签冲突被 coverage_review 与 final validation 重复计费。

#### I-03（主 A 工程实现/协议缺陷；兼 A 工程实现/协议缺陷、C 模型证据理解/融合/自主决策（SFT）；优先级 P0）

- **问题**：候选区域 grounding 只要求 suspicious_regions 引用局部 evidence_id；evidence_id 回退匹配不校验 bbox 重叠/高响应，非强候选可用视觉叙述通过 LAST CHECK 重写
- **实际案例**：genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95（最终 bbox [580,130,900,550] 与 PIM 高响应 c1 [141,634,628,892] 及 TruFor c4/c5 均不重叠，请求区域 PIM 为零响应，但仍以 evidence_id 回填通过）；state_machine/controller.py:391-405（_cited_local_candidates evidence_id 回退匹配全部候选）；columbia sub13 edited 之外多个非强候选/弱同区在 LAST CHECK 后维持 Tampered（62b、dfe5、016 original）
- **代码位置**：`state_machine/controller.py:391-405（_cited_local_candidates）`；`state_machine/controller.py:710-744（tampered_without_local_region / tampered_without_strong_candidate）`；`state_machine/controller.py:5586-5610（非强候选只发 rewrite_only 提示，不强制改变）`
- **原因**：9e37 最终区域 [580,130,900,550] 对 PIM 实际高响应/请求区域与 TruFor 候选的最大 IoU 为 0 或极低，但最终 region 同时引用 E-f39d（PIM）/E-2a76（TruFor），evidence_id 回退把所有同证据候选都视作 cited，tampered_without_local_region 通过；local_closing 仅提示 tampered_without_strong_candidate，模型用视觉叙述重写即被接受。
- **建议处理**：A：grounding 检查应同时验证最终 bbox 与 cited candidate/实际高响应区域的位置重叠或 PIM requested/high response 一致性，不应仅凭 evidence_id 集合匹配所有候选；非强候选且最终 bbox 无任何同区高响应时，应拒绝/要求降级（或标为人工复核），而不是只改写文字即可通过。

#### I-04（主 A 工程实现/协议缺陷；兼 A 工程实现/协议缺陷、B 提示词/证据投递冲突；优先级 P1）

- **问题**：缺少可见水印/非内容结构与候选 bbox 的客观核验；水印强候选可被采纳，且模型可文本否认可见水印
- **实际案例**：eb_gen_081_ostrich__original（c1 强 TruFor 0.873/0.805 + PIM 0.902 正落在右下角 Parti ImagenSR 水印；模型 planning 已提到水印但仍采纳）；eb_gen_026_bird__original（c2 TruFor 0.889/0.656 + PIM 0.818 落在右下角 Imagen 水印；最终文本称无水印）；eb_gen_016_letter_style_real__original（c1 0.896/0.655 落在 Imagen 水印；模型把水印当编辑）
- **代码位置**：`state_machine/candidate_policy.py:135-157（水印排除仅靠自然语言提示，无客观检测）`；`state_machine/controller.py:650-744（_local_closing_gap 不检查实际结构/水印）`；`mllm/message_builder.py:1532-1550（synthesis 提醒不得把水印当编辑，但生成时未受约束）`
- **原因**：控制器/提示词目前全靠 MLLM 自己识别水印并写排除依据；模型在 081 初始观察已识别水印，仍因强 TruFor+同区规则采纳；在 026/016 直接漏识/误把水印当后期添加。没有任何客观步骤验证候选是否落在水印/logo 区域。
- **建议处理**：A/B：工程侧可接入离线水印/文字检测或记录模型自述的水印位置并在候选核验阶段强制比对；提示侧加入显式“若候选与可见水印/logo/时间戳重叠，必须排除该候选，生成器水印不是局部编辑；不得只凭无可见水印这句话否认实际水印”；把 EditBench original 水印案例加入 few-shot/说明。

#### I-05（主 B 提示词/证据投递冲突；兼 B 提示词/证据投递冲突、C 模型证据理解/融合/自主决策（SFT）；优先级 P1）

- **问题**：深判 CN_DEEP 证据融合文本允许非强同区‘有效响应可相互加强（不要求最高分档）’且 PIM 独立强响应可独立支持 Tampered，缺少‘非强不能仅凭无反证升级’约束；与 legacy CN 的谨慎规则不一致
- **实际案例**：genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95（TruFor 0.840/0.474 + PIM 0.853，IoU 0.722，非强双专家升级为 Tampered；A/B 正确 Not tampered）；mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95（PIM 独立强 0.925 在自拍前景手臂，TruFor 无同区支持，升级 Tampered；A/B 正确 Not tampered）；mnw__Fake__ByteDance_Seedream_v4...dfe536...（PIM 0.955 + TruFor 0.719/0.337，IoU 0.412 合并升级，B 已 FP/A 避免）；正例 tradeoff：eb_gen_081_ostrich__edited（非强同区 c1 .746/.474 + PIM .804，真实编辑）、eb016_edited（.786/.432 + .810，真实花朵插入）与 63067_edited（PIM-only 强 .941，真实头盔编辑）
- **代码位置**：`state_machine/candidate_policy.py:131-157（CANDIDATE_EVIDENCE_POLICY_CN_DEEP，尤其 144-149 行 PIM 独立强/同区有效互证不要求最高分档）`；`state_machine/candidate_policy.py:101-124（legacy CN 有‘没有找到自然结构解释不能把弱证据升级为强证据’，CN_DEEP 未保留该句）`；`state_machine/evidence_tokenizer.py:819-838（candidate note 同样允许 non-strong + valid evidence；strong candidate 只是标记）`；`mllm/message_builder.py:490-560（DEEP_PIM_GUIDANCE 允许强 PIM 独立支持）`
- **原因**：CN_DEEP 为了改善 §14.151 的采纳，显式削弱了强档门槛（同区有效可加强、不要求最高分档；PIM 强独立支持）但没有同时加入‘双非强/无具体内容正证不得升级’的防线；模型在 62b/dfe5/Firefly 正好利用这些句子过度采纳。若简单改成‘非强一律拒绝’，会损失 eb081/eb016 edited 等真实编辑正例（见 tradeoff），说明需要条件化/语义化而非再堆一条绝对阈值。
- **建议处理**：B（小幅）：在 CN_DEEP 精确补回反例约束——非强双专家或 PIM-only 强候选仅凭‘没有同区反证’不足以升级；必须同时满足至少一项强档或提供具体可见内容编辑正证（不是泛自然/无痕迹）。不要重复 §14.144/§14.150 整体改写全部提示词的做法；保留已有效的强同区/水印排除片段，只针对该冲突句做最小修改并做 16 图回归。

#### I-06（主 B 提示词/证据投递冲突；兼 B 提示词/证据投递冲突、C 模型证据理解/融合/自主决策（SFT）；优先级 P0）

- **问题**：停止/双目标提示内部冲突：‘两个问题均需独立调查’ vs ‘no requirement to measure both dimensions or call PIM’，且 finish 允许目标未测仅说明理由
- **实际案例**：genimage__Midjourney__303_midjourney_198__q95（probe 后两次 finish，local Unmeasured，最终 local Uncertain）；mnw__Real__DIV2K_valid_HR__0824__q95（local trufor+pim 两次后直接 finish，probe 从未调用；最终 Uncertain/Uncertain）；genimage__Real__9e373e39...（无 probe，local 误判 Tampered）；genimage__Real__3aac7d1b...（无 probe，final Uncertain/Uncertain）；34/60 首调 PROBE 后仅 1 次调用即 finish；24/60 首裁前无局部测量却给明确局部标签；19 条 continue_needed_but_finished 审计
- **代码位置**：`mllm/message_builder.py:1057-1077（_INVESTIGATION_STRUCTURE_B 允许无有效测量仍停止 + _INVESTIGATION_RULE_1 ‘no requirement to measure both dimensions or call PIM’）`；`mllm/message_builder.py:467-480 / 1026-1034（首调局部/双目标用户请求）`；`utils/coverage.py:218-262（只检查 Real+未测整图/local definite 或 uncertain+未测局部；不检查 Uncertain 总体+未测整图）`；`mllm/message_builder.py:736-750（RULES 说若 unresolved question material 且 tool 可用应调用，但允许 single-tool conclusion）`
- **原因**：用户请求要求两个目标独立调查，但调查阶段规则明确无最低调用数与无测量两维义务；finish 结构允许目标未测带理由停止；覆盖检查又漏掉 overall=Uncertain 且未测整图的情况，造成 0824/3aac 等 local-only 停止无人拦截，以及 34 次 probe-only premature finish 尝试。Midjourney 的重复 finish 还因 issue 去重被接受。
- **建议处理**：B：统一停止语义——保留‘强局部证据充分时可不调 PIM/PROBE’的合理提前结束（如 2 例单 TruFor edited 0.99），但将‘至少一个目标完全未测且可调用’与‘已知强证据足够’区分；明确局部未测不能写成 Not tampered/未调查，且 finish 理由必须逐项说明每个未测目标；去掉或限定 no requirement to measure both dimensions。工程侧对 Uncertain 且整图未测同样触发 coverage 提示。

#### I-07（主 C 模型证据理解/融合/自主决策（SFT）；兼 C 模型证据理解/融合/自主决策（SFT）、B 提示词/证据投递冲突；优先级 P0）

- **问题**：模型对极低 PROBE 与局部 Tampered→Fake 规则的指令遵循失败：反复以 PROBE 低分否决总体 Fake，导致标签冲突/预算耗尽
- **实际案例**：columbia__canong3_kodakdcs330_sub_13__edited（PROBE 6.3e-05，TruFor 0.946/0.924 + PIM 0.927 同区 IoU 0.878；4 次 formal verdict Uncertain/Tampered，引用规则后仍写‘无法改为 Fake’，validation_failed budget_exhausted）；B 3 例同型失败（sub19 edited、Glide、eb016 original）；C eb016 original B失败C仍FP
- **代码位置**：`state_machine/candidate_policy.py:85-88（when local Tampered, overall MUST Fake）`；`mllm/message_builder.py:765-782（明确 MUST Fake / do not write overall Uncertain while local Tampered）`；`mllm/message_builder.py:1520-1525（PROBE 低分但局部编辑支持时，总体为假依据是局部编辑）`；`state_machine/controller.py:638-648（_final_validation_feedback 再次明确规则）`
- **原因**：提示词与反馈至少 5 处明确规则，模型仍把 PROBE 低分当总体 Fake 的否决项，并忽略‘局部 Tampered 足以支持 Fake、PROBE 低分与局部编辑兼容’。这是模型自身规则理解/组合推理与指令遵循缺陷（C），不是信息不足；但长提示中重复规则、局部/总体措辞可能稀释关键硬约束（B 次要）。
- **建议处理**：C：SFT 需要专门正反例监督这个推理链（低 PROBE+强局部 Tampered→最终 Fake；仅当局部 Tampered 证据被具体反证降级时才改 Uncertain/Not tampered），监督输出为 formal verdict 前的 reasoning+JSON 及 validation 纠正轮。B：在正式裁决 schema/系统提示末尾放简短硬规则提醒（不要继续加长全文），并确保反馈直接引用该条。A：见 I-02 预留纠正轮/安全降级。

#### I-08（主 C 模型证据理解/融合/自主决策（SFT）；兼 C 模型证据理解/融合/自主决策（SFT）、B 提示词/证据投递冲突；优先级 P1）

- **问题**：模型跨区证据混用/坐标错配与视觉幻觉：在专家未支持区域以视觉叙述采纳 Tampered；把区外高响应说成与请求区域内容相关
- **实际案例**：genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95（请求 bbox 标为黄椅实际覆盖白椅；PIM 高响应在黄椅/区外；TruFor 非强；仍凭‘黄椅悬浮’视觉判 Tampered，最终区域无任何工具高响应）；eb_gen_026_bird__original（PIM 请求中央鸟形，未确认；最终用水印 c2 强候选但文本称无水印）；mnw__Fake__Adobe_Firefly...（忽略手臂自然内容，PIM-only 独立强当编辑）
- **代码位置**：`state_machine/candidate_policy.py:148-152（不同区分别评价、禁止区域外峰值当请求区证据）`；`mllm/message_builder.py:490-520（PIM 证据说明）`；`state_machine/evidence_tokenizer.py:873-874（pim_region_check 已投递 requested/actual/independent，模型仍有上述误用）`
- **原因**：证据投递已给 model pim_region_check（请求区均值≈0.0019/0高响应）、TruFor 非强候选与原图 crop/heatmap，但模型在视觉叙述与工具证据冲突时选择视觉‘悬浮椅子’推断，并错配坐标。说明是模型空间 grounding/证据整合能力不足，而非投递缺失（B 仅文本强调可更明确）。
- **建议处理**：C：SFT 正反例应监督每轮局部证据解释：准确引用 bbox、区分请求区域/区外独立候选/峰值，当两工具均不在最终区域高响应时禁止 Tampered；训练空间坐标一致性与‘工具非支持→Uncertain/Not tampered’行为。

#### I-09（主 C 模型证据理解/融合/自主决策（SFT）；兼 C 模型证据理解/融合/自主决策（SFT）、B 提示词/证据投递冲突、D 专家能力/数据局限；优先级 P2）

- **问题**：模型对强 TruFor 证据的选择性采纳/校准不一致：同为强候选，SD15/水印接受、eb70/e283 真实图以‘画面自然’拒绝且不调 PIM；对非强同区按情境选择性升级
- **实际案例**：genimage__SD15__836...（强 TruFor 0.776/0.650 接受→FP）vs genimage__Real__eb70b946...（0.773/0.858 拒绝→正确 Not tampered，无 PIM）、genimage__Real__e283...（0.780/0.857 拒绝→正确）；eb70/e283 最终文本以企鹅/岩石自然、无可见痕迹否决强响应，与提示‘画面自然不是具体同区反证’相悖但反而避开 FP；mnw__Real__DIV2K_valid_HR__0808（TruFor 0.833/0.363 低可靠，拒绝且 LAST CHECK 建议 PIM 后仍不调）
- **代码位置**：`state_machine/candidate_policy.py:141-146（强 TruFor 响应+高可靠性且无具体反证可独立支持；画面自然/无痕迹不是反证）`；`state_machine/controller.py:5500-5550（LAST CHECK local_closing 仅在已测局部且某些 issue 时触发）`；`mllm/message_builder.py:530-560（仅可见结构可解释热区）`
- **原因**：规则要求强可靠 TruFor 在无具体可见结构反证时支持 Tampered，但模型对 eb70/e283 用‘自然外观/无可见痕迹’当作反证（违反提示）而得到正确结果；对 SD15/水印则严格遵守强档规则却产生 FP。说明模型并未真正执行统一证据标准，而是依赖主观自然感，导致规则不可预期。
- **建议处理**：C：SFT 需要用成对反例/正例训练‘强候选但位于正常生成/自然对象’与‘强候选位于真实编辑’的区分；如果保留强档可独立规则，应训练模型在无具体可见结构反证时保持一致，或引入 PIM 复核边界强候选。B：可考虑在提示中补充‘自然/无可见痕迹既不是反证也不是支持；不能选择性用自然性否决强候选’，但已有类似句，避免重复堆叠。

#### I-10（主 C 模型证据理解/融合/自主决策（SFT）；兼 C 模型证据理解/融合/自主决策（SFT）、B 提示词/证据投递冲突；优先级 P3）

- **问题**：已有充分证据仍进行价值有限的补测：11 例在强 TruFor 候选已出现后仍调用 PIM，其中多例 PIM 仅同区确认/未改变结论或未解决真实缺口
- **实际案例**：11 例强 TruFor 后调 PIM：44747 edited、41587 edited、sub19 edited、sub18 edited、sub13 edited、eb081 original/edited、eb026 original/edited、eb016 original、024 original（详见 summary strong_before_pim）；41587 edited/sub19 edited 强 TruFor 0.877/0.777、0.988/0.981 已足够仍调 PIM；sub13 强 TruFor+PIM 后仍缺 PROBE；eb081 original 强 TruFor 后调 PIM 只强化错误
- **代码位置**：`mllm/message_builder.py:736-750（RULES 允许单工具结论；未强制 PIM）`；`state_machine/candidate_policy.py:143-146（强 TruFor 可独立支持，无需先肉眼可见）`；`mllm/message_builder.py:490-520（PIM 引导强调独立候选/同区确认但未要求必要时才调）`
- **原因**：提示已明确不要求全部调用、强 TruFor 可独立支持，但模型仍出于‘确认完整性’调用 PIM；这部分属于 C（自主成本价值判断不足），不是控制器强制。
- **建议处理**：C（SFT 可选）：以强 TruFor 已足够且 PIM 仅同区重复为例，训练在强候选充分时直接 finish 的停止行为；保留真实需要 PIM 的案例（如 TruFor 非强/可靠性低、水印需要独立候选、PIM 定位改善 67476）作正例。

#### I-11（主 D 专家能力/数据局限；兼 D 专家能力/数据局限、C 模型证据理解/融合/自主决策（SFT）；优先级 P2）

- **问题**：专家能力/数据局限：水印、生成人脸/前景身体、自然显著物体、真实照片结构在 TruFor/PIM 上产生高响应；EditBench original 自带生成水印但局部真值为 Not tampered
- **实际案例**：水印：eb081/026/016 original（TruFor .873/.889/.896，PIM 同区或合并 .818-.902）；生成前景/人脸：Firefly 手臂 PIM .925、dfe5 人脸 PIM .955、SD15 镜框 TruFor .776/.650；自然主体：62b 鲸鲨 TruFor .840/.474+PIM .853（IoU .722）、9e37 黄椅 PIM .817、0808/0858 真实照片 TruFor 弱高响应
- **代码位置**：`state_machine/candidate_policy.py:100-105（强档固定阈值）`；`states/experts not modified by §14.153（experts/trufor.py, experts/pim.py）`；`state_machine/candidate_regions.py:39-46（候选 bbox/掩码定义）`
- **原因**：这些高响应并非模型数值误读，而是检测器对水印/生成伪影/显著物体的固有响应或数据标签边界（EditBench original 生成水印属于原图而非局部编辑）。仅靠提示/SFT不能消除检测器本身的误报分布，至少需要接受 abstain/人工复核或改进专家校准/水印抑制。
- **建议处理**：D：保留为专家局限/数据边界：在评测中区分 edit-bench watermark 与真实编辑；对水印区域可考虑专家后处理/掩膜（需另开受控实验，本轮不改专家）；SFT 只能教模型结合图像内容拒绝这些高响应，不可把专家输出当标签。不要重复尝试通过提示阈值/强制三专家解决专家误报（§14.144/14.147/14.150 已证伪）。

#### I-12（主 A 工程实现/协议缺陷；兼 A 工程实现/协议缺陷；优先级 P2）

- **问题**：记录/可观测性缺口：正式裁决/复核单独耗时未记录；评价需依赖外部离线脚本才能发现标签冲突/停止矛盾
- **实际案例**：A/B/C 60图均无 formal_verdict_elapsed_s/review_elapsed_s 字段（§14.152 报告已注）；C full60 19 条文字-动作矛盾与 sub13 4次 formal verdict 仅在 trace/records 离线重建
- **代码位置**：`state_machine/controller.py:3500-3600（phase 统计字段未含分阶段 elapsed）`；`§14.152 analysis/run_provenance.json 与 report.md §4.1（字段可用性）`
- **原因**：控制器只记录 investigation_elapsed_s/synthesis_elapsed_s/total；last_check/formal verdict 的轮次/时间未单独落盘，导致线上质量/成本审计需要事后解析 trace；本轮无法给出正式裁决/复核分阶段耗时。
- **建议处理**：A（低成本工程修复）：记录每个 phase/context 的 elapsed_s、turn 数、validation/retry 次数；将 last_check_unresolved/verdict_validation_failed 作为明确观测指标输出；不影响模型行为。

**类别统计（主/兼）：** A A 工程实现/协议缺陷：5项（I-01, I-02, I-03, I-04, I-12）；B B 提示词/证据投递冲突：9项（I-01(兼), I-02(兼), I-04(兼), I-05, I-06, I-07(兼), I-08(兼), I-09(兼), I-10(兼)）；C C 模型证据理解/融合/自主决策（SFT）：9项（I-02(兼), I-03(兼), I-05(兼), I-06(兼), I-07, I-08, I-09, I-10, I-11(兼)）；D D 专家能力/数据局限：2项（I-09(兼), I-11）

### 4.3 此前已尝试但效果有限的方法（避免重复实验）

| 历史实验 | 已尝试内容与效果/教训 |
|---|---|
| §14.144 深判局部裁决语义统一 | 减少局部弃权但局部 Tampered 检出 12→8/18、IoU 下降、总体 53→49，证明仅重写语义/强候选措辞会使模型整体更保守或更激进，不能解决专家误报/采纳校准。 |
| §14.146 调查-裁决阶段分离 | 总体 14→13、成本上升、LAST CHECK 补测反增；阶段协议本身不能阻止首位专家后过早 finish。 |
| §14.147 双调查目标与结束策略 | 全60复测 §14.149 显示机械三专家仍 90%、标签冲突3例；强制/细化 finish 文本未减少成本或提升判断。 |
| §14.148 PIM 必要性离线分析 | 指出机械 PIM 比例高、理由常非具体；但仅离线建议未改变运行时。 |
| §14.150 首调/停止优化 | 局部首调倾向提升、部分停止/审计改善，但局部检出/FP/IoU/both 明显退化，LAST CHECK 被动补测上升；说明只调提示/首调不能兼顾召回与精确。 |
| §14.151 局部证据采纳与融合+审计修复 | 强 TruFor/双专家采纳率、IoU 提升，但全60 C 未编辑局部FP 8/42（A3/B6）、新增水印/自然/PIM-only FP，且仍有 validation failure/提前 finish；进一步加长提示可能稀释硬约束。 |
| §14.152 完整60评测 | 确认 C 相比 B 总体/局部/both/IoU/采纳提升但相对 A 总体/局部仍退化；8 FP、1 validation failure、19 审计矛盾、24/60 首裁前无局部测量却给明确局部。 |

- 结论：不要再次只靠“整体重写深判提示/加强 LAST CHECK 文案/强制更多专家调用”来试图解决当前问题。§14.144/§14.146/§14.147/§14.150/§14.151 已显示这些方法会在降弃权/提采纳/降机械调用之间互相抵消，甚至引入新 FP 与预算失败。下一步应做**小范围工程修复+最小提示修正**，然后以 SFT 解决模型证据融合/校准/停止决策，而非继续堆叠规则。


## 5. 交付、优先修复与 SFT 建议

### 5.1 当前问题清单（按处理类别/优先级）

- **A 工程修复（本轮不改，建议下一轮先做）**：I-01（finish 门控/coverage 去重后静默接受，P0）、I-02（标签冲突 validation 预算边界/预留纠正轮/安全降级，P0）、I-03（最终区域 grounding 不验 bbox 高响应/evidence_id 回退过宽，P0）、I-04（缺可见水印/结构客观核验，P1）、I-12（分阶段耗时/可观测性字段缺口，P2）。
- **B 提示词/证据投递小幅调整**：I-05（CN_DEEP 非强同区互证 & PIM 独立强规则缺“非强无正证不升级”约束，P1）、I-06（停止/双目标提示内部冲突：no requirement to measure both dimensions vs 独立调查，P0）、I-04 提示侧水印语义明确（水印=非内容结构，不是局部编辑；P1）、I-07 提示末尾简短硬规则提醒（次要，P1）。
- **C 模型理解/融合/自主决策（SFT 目标）**：I-07（低 PROBE vs 局部 Tampered→Fake 指令遵循，P0）、I-08（跨区混用/坐标错配/视觉幻觉，P1）、I-09（强 TruFor 选择性采纳/自然性否决不一致，P2）、I-10（强证据充分仍低价值 PIM 补测，P3）。
- **D 专家/数据局限（不可仅靠提示/SFT 解决）**：I-11（水印、生成人脸/手臂、自然显著主体高响应；EditBench original 自带水印；需要专家校准/水印抑制或保持 abstain，P2）。

### 5.2 SFT 前必须解决的具体问题与优先顺序

1. **P0 工程：I-02 标签冲突预算/纠正轮**——为最终一致性校验预留专用轮或先结算 hard consistency 再决定是否 LAST CHECK 返回；预算耗尽时给出合法安全降级/明确失败与人工复核标记，避免非法组合被静默保留或 synthesis 无提示跳过。
2. **P0 工程：I-01/I-06 停止与覆盖闭环**——finish_investigation 至少记录/校验目标覆盖；修复 LAST CHECK issue 去重后允许同一未解决项被接受（Midjourney303）；覆盖检查补上 overall=Uncertain 且整图未测（0824/3aac）；统一提示中“两个目标均需独立调查”与“no requirement to measure both dimensions”的冲突。
3. **P0 工程：I-03 候选区域 grounding**——最终 Tampered 区域必须与 cited candidate/实际高响应区域重叠；禁止仅凭 evidence_id 回退或视觉叙述通过无同区高响应的 Tampered（9e37）。
4. **P1 工程+提示：I-04 水印/非目标结构核验**——加入可见水印/logo/时间戳核查与明确排除语义，修复 081/026/016 original 的 3 例水印 FP，同时用 081/026/016 edited 正例确保不损失真实编辑。
5. **P1 最小提示：I-05 非强证据不能仅凭无反证升级 + PIM-only 强候选内容门槛**——限定 CN_DEEP 的“不要求最高分档/独立强支持”，明确双非强或 PIM-only 强在生成图正常主体/无具体内容正证时应 Uncertain/Not tampered；保留强同区/真实内容正例。
6. **P1 提示/SFT：I-07 低 PROBE 与局部 Tampered→Fake 的硬约束**——先可用短提示/反馈降低；SFT 必须针对此推理链做正反例训练（S-01）。
7. **P2/P3**：I-12 可观测性；I-09/I-10 校准与成本价值判断（SFT）；I-11 专家局限/数据边界另行评估，不重复通过提示堆叠/强制专家尝试解决。

### 5.3 §14.141/§14.152 基线数据与是否适合固定为 SFT 候选基线

| 完整60指标 | A §14.141 main | B §14.149 | C §14.152 |
|---|---|---|---|
| 总体正确/准确率 | 53/60=0.8833 | 48/60=0.8 | 50/60=0.8333 |
| 总体 BA | 0.868 | 0.7847 | 0.8125 |
| 局部正确/准确率 | 42/60=0.7 | 33/60=0.55 | 38/60=0.6333 |
| both | 40 | 31 | 35 |
| 未编辑局部FP | 3 | 6 | 8 |
| 编辑Tampered检出 | 12 | 11 | 12 |
| bbox/pixel IoU | 0.4578/0.4079 | 0.4074/0.3554 | 0.4776/0.4109 |
| 强 TruFor 采纳率 | 0.5294 | 0.4706 | 0.6471 |
| 双专家同区采纳率 | 0 | 0.4737 | 0.65 |
| validation_failed / synthesis完成 | 0 / 60 | 3 / 57 | 1 / 59 |
| 统一审计 strict | 不可比 | 10 | 19 |
| 首裁前局部已测 / 无局部测量却明确局部 | 不可比 | 41 / 5 | 26 / 24 |

- **判断**：暂不直接固定 §14.152(C) 为下一阶段 SFT 的唯一候选基线；优先完成 P0/P1 工程与最小提示修复并对原60图复测后，再评估 C-fixed 作为候选。若必须现在选定检测稳定性基线，A §14.141 正式 main 仍是总体/局部正确与 FP 更稳的参照；C 仅作改进候选/研究基线。
  - C 完整60 总体 50/60 vs A 53/B 48；局部 38 vs A42/B33；both 35 vs A40/B31；未编辑局部FP 8/42 vs A3/B6；C 相对 A 总体/局部仍退化。
  - C 的优势：IoU .4776/.4109 最高、强 TruFor 采纳64.7%/双专家同区65.0% 最高、比 B 总体/局部/both 提升；但未编辑FP升高，8例FP包含水印/PIM-only/非强同区/自然物体/生成伪影。
  - C 稳定性：1例 validation_failed + synthesis skipped（B3/A0），19条 continue_needed_but_finished 审计（B10），24/60 首裁前无局部测量却给明确局部标签（B5），首裁前局部已测仅26/60（B41）。
  - 这些失败模式会作为坏示范进入SFT轨迹；必须先修工程闭环（P0）与最小提示冲突（P1），再固定候选基线。

### 5.4 留给 SFT 的问题：正反例、监督轮次与目标行为

> 数据边界：原60图和200图仅用于分析与评测，**不进入训练集**；SFT 正反例应来自独立采集/授权的图像与教师轨迹或离线纠错样本，并做去重/防泄漏。监督只针对公开输出（planning/reasoning/finish_investigation/verdict JSON/validation 纠正轮），不建议模仿隐藏思维链或逐字复述长规则。


#### S-01（P0）目标问题：I-07 低 PROBE 与局部 Tampered→Fake 标签冲突

- **准备什么正例**：低/中 PROBE（含 <0.2）+ 强同区局部 Tampered（TruFor≥0.75且可靠性≥0.60 或双专家同区/局部编辑证据充分）→ reasoning 明确 PROBE 低分只削弱整图生成嫌疑、不否决局部编辑；verdict=Fake, local=Tampered；suspicious_regions 保留真实候选 bbox/evidence_id。可用其他生成/编辑任务的独立证据构造，不把原60/200纳入训练。
- **准备什么反例**：模型把低 PROBE 当总体 Fake 否决，固定输出 Uncertain/Tampered、重复同样理由拒绝修正；或把低 PROBE+弱局部证据错升为 Tampered。配对正例还包括局部 Tampered 被具体同区反证排除时应降级局部与总体，而不是机械套 Fake。
- **监督哪一轮输出**：局部证据返回后的 planning/reasoning；首次 finish_investigation；正式 verdict 的 reasoning+JSON；validation 纠正轮（当最终反馈指出 local_tampered_overall_not_fake 时，下一轮输出必须合法）。
- **希望学会的行为**：把局部 Tampered 与总体 Fake 的逻辑蕴含当硬约束，同时完整识别 PROBE 低分与真实拍摄后局部编辑兼容；若不同意局部 Tampered 必须以具体同区反证降级局部，而不是用低 PROBE 否决。
- **避免学到的偏差**：不要学习在每轮机械添加规则复述或冗长套话；只监督关键推理与正确标签。

#### S-02（P1）目标问题：I-05/I-08/I-09/I-11 局部证据采纳、跨区融合与专家误报校准

- **准备什么正例**：（a）真实编辑且专家同区强候选：双强同区（44747/sub19/41587 类）、单 TruFor 强（sub04/sub11 类）、PIM-only 强真实替换（63067 类但需内容证据）、非强同区真实花朵插入（eb016_edited 类，需可见内容正证）；（b）弱/非强证据正确转 Uncertain/Not tampered（62b/dfe5/Firefly/eb70/e283 类）；（c）水印/非目标结构强候选正确排除但保留其他独立内容候选（eb081/eb026 edited 类）。
- **准备什么反例**：（a）强候选落在可见水印/logo/时间戳区域却采纳 Tampered（081/026/016 original 类）；（b）PIM-only 强响应落在生成图正常前景手臂/人脸/自然主体（Firefly/dfe5/62b 类）；（c）请求区域 mean≈0/高响应为0，却用区外峰值/PIM 独立候选替代请求区域并声称同区（9e37 类）；（d）两非强候选仅凭‘无反证’升级 Tampered（62b 类）；（e）把 PIM peak/高响应占比当成 PIM 强档（016 original 类）。
- **监督哪一轮输出**：每次 TruFor/PIM 返回后的第一轮 planning 或 reasoning（证据解释）；finish_investigation 的停止理由；正式 verdict 的 suspicious_regions/bbox 与 reasoning；LAST CHECK 反馈后的重写轮。
- **希望学会的行为**：准确读取 own-region 响应/可靠性/strong_candidate/per_source/overlap/pim_region_check；区分请求区域、区外独立候选与全图峰值；最终 bbox 必须对应实际被采纳的同区证据；强同区/真实内容证据可采纳，非强、无同区、自然生成伪影、水印/结构可解释、先验（普通手臂/人脸/鲸鲨身体）应拒绝或 abstain；不因‘画面自然/无痕迹’否决强专家证据，也不因‘无反证’升级弱证据。
- **避免学到的偏差**：不要把专家输出机械映射为标签；不要学习未经验证的编辑过程/水印添加等措辞；不要用测试集样本及其近重复图。

#### S-03（P0）目标问题：I-01/I-06 停止条件、双目标覆盖与主动补测

- **准备什么正例**：（a）合理提前结束：强 TruFor（sub04/sub11 类）或明确整图+局部证据充分时直接 finish 并说明两个目标状态；（b）应先补测再 finish：仅 PROBE 测完 local 未测且可调用时 call TruFor/PIM，而非先 finish；仅 local 证据且 overall 未知 (0824 类) 可调用 PROBE 或明确说明为何不需要；TruFor 非强/可靠性低且局部疑点未解时主动选 PIM；TruFor 已强且充分时不机械调 PIM。
- **准备什么反例**：（a）首调 PROBE 后无局部测量就 finish（Midjourney303 类）或重复相同 finish 忽略 LAST CHECK；（b）局部 TruFor+PIM 不一致仍无 PROBE 直接 finish（0824/3aac 类）；（c）强 TruFor 已足够仍为补全调 PIM（11 例强 TruFor 后 PIM 类）；（d）文字称‘局部尚未测量/仍需确认’却输出 finish_investigation 或 verdict（19 条审计事件）。
- **监督哪一轮输出**：finish_investigation 动作输出及其 reason；首个专家返回后下一步动作（call vs finish）；LAST CHECK 返回调查后的下一轮动作；不应监督隐藏思维链，只监督公开 planning/reasoning 与动作标签。
- **希望学会的行为**：以‘仍有具体未解决疑点且剩余专家能提供新信息’为继续条件；finish reason 逐项说明整体/局部状态与未测原因；需要局部测量且可调用时主动调用；强证据充分时停止，不为工具完整而补测；动作与文本一致。
- **避免学到的偏差**：不要学习把所有专家都调用才算完成，也不要学习在无具体疑点时因 LAST CHECK 压力机械补测。

#### S-04（P1）目标问题：I-08 空间坐标/引用一致性与跨区证据

- **准备什么正例**：模型把视觉 Suspected Region 坐标与候选 bbox 对齐（强同区 44747/sub19、单强 sub04/sub11）；PIM 区外独立候选被单独评价且最终 bbox 采用实际高响应区域（Firefly 类若为真实编辑时应指向正确区域）；watermark 等可见结构正确排除。
- **准备什么反例**：9e37：Suspected Region 标成黄椅却用白椅 bbox、PIM 高响应在区外却当作内容相关支持、最终 bbox 无高响应；eb026 original：把水印区域 c2 说成无水印；024 edited：把 TruFor 图级0.5006当局部响应（§14.152 misref案例）
- **监督哪一轮输出**：首轮 planning 的 Suspected Region；TruFor/PIM 返回后的证据解释；最终 verdict 的 suspicious_regions（bbox/evidence_id）与 reasoning。
- **希望学会的行为**：保持视觉区域、专家 bbox 与最终 suspicious_regions 一致；禁止用 evidence_id 回填或区外候选支撑最终区域；引用数值严格对应 own-region 均值/可靠性/peaks。
- **避免学到的偏差**：不要学习仅在文本中修正坐标而不改动作/最终 bbox 的敷衍重写。

#### S-05（P2）目标问题：I-11 专家局限不应强行交给 SFT 学习

- **准备什么正例**：模型对已知专家易误报区域（水印/生成人脸/手臂/自然大物体）保持 Uncertain 或要求更强独立证据的正例；对真实编辑保持 Tampered 的正例。
- **准备什么反例**：引用专家高响应但无内容证据直接下结论的正/负例配对。
- **监督哪一轮输出**：证据解释与最终 verdict；不监督专家原始分数生成（不是 SFT 目标）。
- **希望学会的行为**：学会基于多证据与内容合理性校准采纳，而不是修正检测器本身；专家高响应不是标签。
- **避免学到的偏差**：不要尝试通过 SFT 改专家模型输出或记忆测试图的水印位置。

**建议的数据构造/评价方式**：先用 P0-P1 工程+最小提示修复重新跑原60图形成干净基线；再以独立训练集构造 S-01~S-04 的成对样本（同一证据状态下正确采纳 vs 误采纳的 chosen/rejected）做 SFT/偏好优化，重点监督 expert 证据返回后的第一轮证据解释、finish 决策、formal verdict 与 validation 纠正轮；保留原60/200作为只看不训练的 held-out 评测，按 FP 类型（水印/生成伪影/自然主体/PIM-only/非强同区）与停止错误分项验收。

### 5.5 产物与边界

- 脚本：`scripts/analyze_offline_error_14153.py`（提取与统计）、`scripts/analyze_offline_error_14153_report.py`（本报告渲染）。
- 产物：`sft_data/offline_analysis_14153_20261219/`：`analysis/report.md`、`analysis/summary.json`；`fp8_analysis.json`、`fp8_per_image.csv`、`fp8_candidates.csv`、`fp8_timeline_turns.csv`；`positive_pairs.json/csv`；`stop60_analysis.json`、`stop60_per_image.csv`；`label_conflict_analysis.json`、`label_conflict_sub13_timeline.csv`；`strong_before_pim.json/csv`；`audit_continue_needed_events.json/csv`；`issue_matrix.json/csv`、`sft_plan.csv`；`README.md`。
- 本轮范围：只做离线错例分析，未重新运行模型/专家，未改运行时代码/提示词/控制器/专家配置，未开展 SFT/200图复测，未合 main；完成后停止等待审核。
