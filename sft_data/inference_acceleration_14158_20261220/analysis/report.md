# §14.158 48GB RTX 4090 快判原始串行与并发6完整60图对照报告

- 分支 `codex/inference-acceleration`（基于 §14.157 提交 `7244d93a`，未合 main）；保持现有鉴伪策略/快判提示词/专家池与阈值/控制器/功能开关/加速实现不变；仅做48GB快判60图对照；未改深判并发、未启动新200图、未做vLLM适配/SFT/合main。
- 模型：Qwen3-VL-8B-Instruct `0c351dd0`，BF16、greedy（temperature=0, do_sample=false）、non-thinking、max_new_tokens=1024；工具 PROBE/TruFor/PIM；fast 功能开关 FIRST LOOK=false、fast_first_look=false、fast_real_guard=false、LAST CHECK=false、candidate_exclusion=false。实测系统提示（trace元数据）：27754 chars / sha16 `7d4bfa117fab7a84`，与正式main快判期望(27754 chars / `7d4bfa117fab7a84`)一致=True。
- 固定60图清单：`sft_data/inference_acceleration_14158_20261220/samples_60.json`（复制自 §14.133 快判固定清单 `sft_data/fast_anonymous_14133_20261214/samples_batch{1,2}.json`，保留 batch1/batch2 顺序；与 `deep_base_14127_20261212/samples_60.json` 为同一60样本集合）。sha256：60图 `654ceec0924cfcc5…`，batch1 `6fb7bf683057b8a3…`，batch2 `7cc34b30d917a027…`；五数据集各12图（GenImage/MNW/AutoSplice/Columbia/EditBench），真值 Fake 36/Real 24、未编辑24/整图生成18/真实底图篡改12/生成底图篡改6。
- 共享专家缓存：TruFor/PIM 复用 baseline60 cache 并核验 60/60 命中（缺失 0/0）；PROBE 在运行前于当前48GB GPU 对60图真实测量补齐（60条，sha256 `b539b2a223e695a6…`，首调含加载 34.20s，去首调均值 0.157s，峰值显存 2.92GB）；与 §14.157 的12图重叠分数最大差 0.0。A/B 使用完全相同的 `--cache-dir` 与 `--probe-cache`，不共享会话/生成/裁决状态。
- 运行安排：严格按 A1 → A2 → B1 → B2（各30张）顺序执行；A=`--runtime baseline --release-mode per_sample`，B=`--runtime shared_batch --concurrency 6 --max-batch 6 --memory-profile auto --length-similarity-ratio 2.0 --batch-window-ms 500 --memory-safe --image-cache --preprocess-cache --release-mode none`。

## 1. 总体效果指标（弃权计入总分母并单列）

| 组 | 正确 | Accuracy | Balanced Acc | Precision | Recall | F1 | 真图误报FP | 假图漏检(Fake→Real) | 假图弃权 | 总体弃权 | 错误 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A 原始串行 | 51/60 | 0.8500 | 0.8264 | 0.8947 | 0.9444 | 0.9189 | 4/24 | 2/36 | 0 | 3/60 | 6 |
| B 并发6 | 53/60 | 0.8833 | 0.8750 | 0.9167 | 0.9167 | 0.9167 | 3/24 | 2/36 | 1 | 2/60 | 5 |

- 指标口径：Accuracy=正确/60（Uncertain/None/失败均在分母）；Balanced Accuracy=(TPR+TNR)/2，TPR=TP/全部Fake真值36，TNR=Real预测Real/全部Real真值24，弃权/失败留分母；Precision=TP/(TP+FP)，Recall=TP/36，F1 标准式；假图漏检列指 Fake 被判 Real（另单列 Fake→Uncertain 弃权）。
- A/B 差：总体正确 51→53（0.8500→0.8833），BA 0.8264→0.8750，Precision 0.8947→0.9167，Recall 0.9444→0.9167，F1 0.9189→0.9167；总体弃权 3→2，错误 6→5。

- 弃权样本：A=['mnw__Real__DIV2K_valid_HR__0879__q95', 'autosplice__51724__authentic', 'genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95']；B=['columbia__canonxt_kodakdcs330_sub_11__authentic', 'eb_gen_016_letter_style_real__original']。

## 2. 五个数据集分别表现

| 数据集 | n | A 正确/准确率 | B 正确/准确率 | 真图FP A→B | 假图漏检(Fake→Real) A→B | 总体弃权 A→B |
|---|---|---|---|---|---|---|
| GenImage | 12 | 10/12 (0.833) | 12/12 (1.000) | 1/6 → 0/6 | 0 → 0 | 1 → 0 |
| MNW | 12 | 10/12 (0.833) | 11/12 (0.917) | 1/6 → 1/6 | 0 → 0 | 1 → 0 |
| AutoSplice | 12 | 8/12 (0.667) | 9/12 (0.750) | 2/6 → 2/6 | 1 → 1 | 1 → 0 |
| Columbia | 12 | 11/12 (0.917) | 10/12 (0.833) | 0/6 → 0/6 | 1 → 1 | 0 → 1 |
| EditBench | 12 | 12/12 (1.000) | 11/12 (0.917) | 0/0 → 0/0 | 0 → 0 | 0 → 1 |

## 3. 四类图像表现

| 类别 | n | A 正确/准确率 | B 正确/准确率 | A 错误 | B 错误 | 弃权 A→B |
|---|---|---|---|---|---|---|
| 真实未编辑 (real_unedited, n=24) | 24 | 17/24 (0.708) | 20/24 (0.833) | FP 4/24 | FP 3/24 | 3 → 1 |
| 整图生成 (whole_image_generated, n=18; 含EditBench generated_base原始未编辑) | 18 | 18/18 (1.000) | 17/18 (0.944) | 漏检Real 0/18 | 漏检Real 0/18 | 0 → 1 |
| 真实底图篡改 (real_base_edited, n=12) | 12 | 10/12 (0.833) | 10/12 (0.833) | 漏检Real 2/12 | 漏检Real 2/12 | 0 → 0 |
| 生成底图篡改 (generated_base_edited, n=6) | 6 | 6/6 (1.000) | 6/6 (1.000) | 漏检Real 0/6 | 漏检Real 0/6 | 0 → 0 |

## 4. 专家调用、首调分布、单专家结案与模型轮次

| 组 | PROBE | TruFor | PIM | 专家调用总数 | 平均调用/图 | 首调分布(P/T/M) | 单专家结案 | 模型轮次合计 | 轮次均值 | 轮次P50 | 轮次P95 | 格式重试 | 截断 | 预算耗尽 | 推理失败 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A 原始串行 | 55 | 26 | 12 | 93 | 1.550 | P55/T2/M3 | 36/60 (0.600) | 180 | 3.000 | 2.0 | 5.0 | 14 | 1 | 0 | 0 |
| B 并发6 | 55 | 25 | 9 | 89 | 1.483 | P55/T1/M4 | 36/60 (0.600) | 179 | 2.983 | 3.0 | 5.0 | 14 | 1 | 0 | 0 |

- A 调用序列：{"probe": 31, "probe -> trufor": 15, "probe -> trufor -> pim": 9, "pim": 3, "trufor": 2}
- B 调用序列：{"probe": 31, "probe -> trufor": 19, "probe -> trufor -> pim": 5, "pim": 4, "trufor": 1}
- A 轮次分布：{"2": 32, "3": 5, "4": 15, "5": 7, "6": 1}；B 轮次分布：{"2": 29, "3": 8, "4": 18, "5": 5}
- 格式重试涉及样本数：A 13、B 14；截断涉及样本数：A 1、B 1；模型调用尝试总数（含重试）：A 194、B 193；协议违规 A 0、B 0；halting_reason A={"model_concluded": 60}，B={"model_concluded": 60}。
- 专家计时缓存命中：A 原始 cached标志=81/93、B=80/89；未标cached的均为 PIM 调用（A 12/12、B 9/9 次耗时<0.5s，A PIM max=0.0110s、B max=0.0525s；PIM实现仅在缓存未命中时写timing，缓存命中不标cached导致该标志不代表真实重算）。PROBE/TruFor cached标志均100%为true，PIM全部为毫秒级缓存读取，且A/B同工具证据分数/support一致，确认无真实重新推理。

## 5. 逐图总体改判及第一次分歧归因

- 总体改判样本数：6；细分类别：{"error_to_correct": 1, "abstain_to_correct": 3, "correct_to_abstain": 2}；按用户四组口径（改对=wrong→correct、改错=correct→wrong、转为弃权=correct/error→Uncertain、解除弃权=Uncertain→correct/error）：{"corrected": 1, "from_abstain": 3, "to_abstain": 2}。

| sample | 数据集 | 真值 | A→B verdict | 细分类 | 四组 | A顺序 | B顺序 | 轮次A→B | 首次raw分歧 | prompt关系 |
|---|---|---|---|---|---|---|---|---|---|---|
| genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95 | GenImage | Real | Fake → Real | error_to_correct | corrected | probe→trufor | probe→trufor | 4→4 | call#1 turn 2 att 0 char 171 | prompt_eq=True pre_eq=True |
| mnw__Real__DIV2K_valid_HR__0879__q95 | MNW | Real | Uncertain → Real | abstain_to_correct | from_abstain | probe | probe→trufor | 2→4 | call#0 turn 1 att 0 char 66 | prompt_eq=True pre_eq=True |
| autosplice__51724__authentic | AutoSplice | Real | Uncertain → Real | abstain_to_correct | from_abstain | probe→trufor→pim | probe→trufor | 4→4 | call#1 turn 2 att 0 char 56 | prompt_eq=True pre_eq=True |
| genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95 | GenImage | Real | Uncertain → Real | abstain_to_correct | from_abstain | probe→trufor→pim | probe→trufor | 5→4 | call#0 turn 1 att 0 char 66 | prompt_eq=True pre_eq=True |
| columbia__canonxt_kodakdcs330_sub_11__authentic | Columbia | Real | Real → Uncertain | correct_to_abstain | to_abstain | probe→trufor→pim | probe | 5→2 | call#0 turn 1 att 0 char 263 | prompt_eq=True pre_eq=True |
| eb_gen_016_letter_style_real__original | EditBench | Fake | Fake → Uncertain | correct_to_abstain | to_abstain | probe→trufor→pim | probe→trufor→pim | 5→4 | call#0 turn 1 att 0 char 58 | prompt_eq=True pre_eq=True |

### genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95（真值 Real；Fake→Real，error_to_correct/corrected）

- 调用/证据：A 顺序 `probe→trufor`，B 顺序 `probe→trufor`；A/B 轮次 4/4；证据一致性=True，共同工具=['probe', 'trufor']，仅A=[]，仅B=[]。
- 第一次 raw 分歧：call#1（A turn=2 attempt=0；B turn=2 attempt=0），字符偏移 171，A/B raw 长度 350/370，生成token 189/205，prompt_sha_equal=True，前序prompt shas均相等至该分歧=True。
  - A 片段：`' Real，表明该图像更倾向于真实拍摄。该分数是模型对 AI 生成类的预测概率，未经本项目校准，但其在本项目验证集上的表现良好（AUROC 0.986），可作为参考。图像中无明显局部编辑迹象，且无任何工具测量局部编辑，因此无法排除局部编辑的可能性，但当前证据不足以支持局部编辑的存在。整图 AI 生成证据不足，且无局部编辑证据，因此无法支持 Fake 结论。\n</reasoning>\n<verdict>\n{"verdict": "Real", "report": "整图AI生成概率低（0.057），无局部编辑证据，倾向真实拍摄。"}\n</verdict>'`
  - B 片段：`' Real，表明该图像更倾向于真实拍摄。该分数是模型对 AI 生成类的预测概率，未经本项目校准，但其在本项目验证集上的表现良好（AUROC 0.986），可作为参考。图像中无明显局部编辑迹象，且无任何视觉异常（如纹理不自然、边缘模糊、压缩块等），符合真实相机拍摄的特征。当前无任何局部工具测量，但 probe 的低分已足够支持整体为 Real 的结论，无需再调用 trufor 或 pim。\n</reasoning>\n<verdict>\n{"verdict": "Real", "report": "整图AI生成判别分数极低（0.057），且无局部编辑迹象，支持真实拍摄。"}\n</verdict>'`
- 实际对话首次分歧：{"message_index": 4, "a_from": "gpt", "b_from": "gpt", "a_chars": 350, "b_chars": 370, "first_char_offset": 171, "a_snippet": " Real，表明该图像更倾向于真实拍摄。该分数是模型对 AI 生成类的预测概率，未经本项目校准，但其在本项目验证集上的表现良好（AUROC 0.986），可作为参考。图像中无明显局部编辑迹象，且无任何工具测量局部编辑，因此无法排除局部编辑的可能性，但当前证据不足以支持局部编辑的存在。整图 AI 生成证据不足，且无局部编辑证据，因此无法支持 Fake 结论。\n</reasoning>\n<verdict>\n{\"verdict\": \"Real\", \"report\": \"整图AI生成概率低（0.057），无局部编辑证据，倾向真实拍摄。\"}\n</verdict>", "b_snippet": " Real，表明该图像更倾向于真实拍摄。该分数是模型对 AI 生成类的预测概率，未经本项目校准，但其在本项目验证集上的表现良好（AUROC 0.986），可作为参考。图像中无明显局部编辑迹象，且无任何视觉异常（如纹理不自然、边缘模糊、压缩块等），符合真实相机拍摄的特征。当前无任何局部工具测量，但 probe 的低分已足够支持整体为 Real 的结论，无需再调用 trufor 或 pim。\n</reasoning>\n<verdict>\n{\"verdict\": \"Real\", \"report\": \"整图AI生成判别分数极低（0.057），且无局部编辑迹象，支持真实拍摄。\"}\n</verdict>"}
- A 最终报告：工具状态：已测量 probe(E-5368ab4691)、trufor(E-539a0fbe4c)；失败 无；未调用 pim。 局部编辑检测高响应（0.634）且可靠性高，支持局部篡改；整图AI生成概率低但不足以否定局部编辑。
- B 最终报告：工具状态：已测量 probe(E-5368ab4691)、trufor(E-539a0fbe4c)；失败 无；未调用 pim。 整图AI生成判别分数极低（0.057），局部TruFor热区为自然背景，无具体编辑证据，支持真实拍摄。
- 完整逐调用/证据对话见 `analysis/changed_cases/genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95.md` 与 `analysis/changed_cases.json`。

### mnw__Real__DIV2K_valid_HR__0879__q95（真值 Real；Uncertain→Real，abstain_to_correct/from_abstain）

- 调用/证据：A 顺序 `probe`，B 顺序 `probe→trufor`；A/B 轮次 2/4；证据一致性=True，共同工具=['probe']，仅A=[]，仅B=['trufor']。
- 第一次 raw 分歧：call#0（A turn=1 attempt=0；B turn=1 attempt=0），字符偏移 66，A/B raw 长度 338/336，生成token 155/154，prompt_sha_equal=True，前序prompt shas均相等至该分歧=True。
  - A 片段：`'<planning>\nSuspected Region: none\nVisual Observation: 图像展示了一座宏伟的白色建筑，顶部有金色圆顶，背景是晴朗的蓝天。建筑细节丰富，包括拱形窗户、雕塑和装饰性元素。前景有行人和路灯，远处可见城市建筑。整体画面色彩鲜艳，光线均匀，没有明显的压缩痕迹或传感器噪声。\nSuspected Anomalies: 无明显异常，图像细节清晰，边缘锐利，色彩自然。\nTool Target & Hypothesis: <call_probe></call_probe> —— 首先使用 pro'`
  - B 片段：`'<planning>\nSuspected Region: none\nVisual Observation: 图像展示了一座宏伟的白色教堂，顶部有金色圆顶，在晴朗的蓝天背景下。教堂前方有行人和古典风格的路灯，远处可见城市建筑。整体画面色彩饱和，细节清晰，光影自然。\nSuspected Anomalies: 无明显异常，画面结构完整，边缘清晰，无可见的拼接痕迹或生成痕迹。\nTool Target & Hypothesis: <call_probe></call_probe> —— 首先使用全局AI生成检测工具判断整图是否为AI生成'`
- 实际对话首次分歧：{"message_index": 1, "a_from": "gpt", "b_from": "gpt", "a_chars": 338, "b_chars": 336, "first_char_offset": 66, "a_snippet": "<planning>\nSuspected Region: none\nVisual Observation: 图像展示了一座宏伟的白色建筑，顶部有金色圆顶，背景是晴朗的蓝天。建筑细节丰富，包括拱形窗户、雕塑和装饰性元素。前景有行人和路灯，远处可见城市建筑。整体画面色彩鲜艳，光线均匀，没有明显的压缩痕迹或传感器噪声。\nSuspected Anomalies: 无明显异常，图像细节清晰，边缘锐利，色彩自然。\nTool Target & Hypothesis: <call_probe></call_probe> —— 首先使用 probe 工具判断整张图像是否为 AI 生成，因为这是最直接的全局判断。\n</planning>\n<ca", "b_snippet": "<planning>\nSuspected Region: none\nVisual Observation: 图像展示了一座宏伟的白色教堂，顶部有金色圆顶，在晴朗的蓝天背景下。教堂前方有行人和古典风格的路灯，远处可见城市建筑。整体画面色彩饱和，细节清晰，光影自然。\nSuspected Anomalies: 无明显异常，画面结构完整，边缘清晰，无可见的拼接痕迹或生成痕迹。\nTool Target & Hypothesis: <call_probe></call_probe> —— 首先使用全局AI生成检测工具判断整图是否为AI生成，因为图像整体结构完整，无明显局部编辑痕迹，但需确认其整体来源。\n</planning>\n<call"}
- A 最终报告：工具状态：已测量 probe(E-cf1fc161c4)；失败 无；未调用 trufor、pim。 整图来源工具显示为真实拍摄，但局部编辑未测，无法排除局部篡改可能。
- B 最终报告：工具状态：已测量 probe(E-cf1fc161c4)、trufor(E-e0422ff03b)；失败 无；未调用 pim。 整图AI生成检测分数极低（0.006），局部编辑检测无强响应且无反证，支持真实拍摄。
- 完整逐调用/证据对话见 `analysis/changed_cases/mnw__Real__DIV2K_valid_HR__0879__q95.md` 与 `analysis/changed_cases.json`。

### autosplice__51724__authentic（真值 Real；Uncertain→Real，abstain_to_correct/from_abstain）

- 调用/证据：A 顺序 `probe→trufor→pim`，B 顺序 `probe→trufor`；A/B 轮次 4/4；证据一致性=True，共同工具=['probe', 'trufor']，仅A=['pim']，仅B=[]。
- 第一次 raw 分歧：call#1（A turn=2 attempt=0；B turn=2 attempt=0），字符偏移 56，A/B raw 长度 342/460，生成token 185/249，prompt_sha_equal=True，前序prompt shas均相等至该分歧=True。
  - A 片段：`'<reasoning>\nprobe 工具返回的 aigi_discriminator_score 为 0.418369，低于其阈值 0.5，方向为 Real，表明该工具倾向于认为图像为真实拍摄。然而，该工具的输出是未经校准的模型预测概率，且其性能基于历史验证数据，不能保证对当前图像的绝对准确性。图像中镜片反射的卡通图像与真实环境在光学上存在明显不匹配，这可能暗示局部编辑或合成，但 probe 无法检测局部内容。当前证据仅支持整图为真实，但无法排除局部编辑的可能性。由于 probe 已测量且其结果为 Real'`
  - B 片段：`'<reasoning>\nprobe 工具返回的 aigi_discriminator_score 为 0.4184，低于其阈值 0.5，方向为 Real，表明该工具倾向于认为图像为真实拍摄。然而，图像中镜片反射的卡通图像与真实环境在光学上存在明显不匹配（反射图像边缘锐利、色彩饱和，与真实环境的自然过渡不符），这在视觉上构成可疑点，但 probe 作为整图来源判断工具，未检测到局部编辑或生成痕迹。由于 probe 的测量结果为 Real，且未发现局部编辑的直接证据，当前证据不足以支持 Fake 结论。同时，局'`
- 实际对话首次分歧：{"message_index": 4, "a_from": "gpt", "b_from": "gpt", "a_chars": 342, "b_chars": 460, "first_char_offset": 56, "a_snippet": "<reasoning>\nprobe 工具返回的 aigi_discriminator_score 为 0.418369，低于其阈值 0.5，方向为 Real，表明该工具倾向于认为图像为真实拍摄。然而，该工具的输出是未经校准的模型预测概率，且其性能基于历史验证数据，不能保证对当前图像的绝对准确性。图像中镜片反射的卡通图像与真实环境在光学上存在明显不匹配，这可能暗示局部编辑或合成，但 probe 无法检测局部内容。当前证据仅支持整图为真实，但无法排除局部编辑的可能性。由于 probe 已测量且其结果为 Real，但局部编辑问题尚未测量，且局部编辑可能改变总体结论，因此需要进一步调用局部工具进行验证。\n</re", "b_snippet": "<reasoning>\nprobe 工具返回的 aigi_discriminator_score 为 0.4184，低于其阈值 0.5，方向为 Real，表明该工具倾向于认为图像为真实拍摄。然而，图像中镜片反射的卡通图像与真实环境在光学上存在明显不匹配（反射图像边缘锐利、色彩饱和，与真实环境的自然过渡不符），这在视觉上构成可疑点，但 probe 作为整图来源判断工具，未检测到局部编辑或生成痕迹。由于 probe 的测量结果为 Real，且未发现局部编辑的直接证据，当前证据不足以支持 Fake 结论。同时，局部编辑工具（trufor、pim）尚未测量，若调用它们可能发现镜片反射区域的异常，但当前证据不足以支"}
- A 最终报告：工具状态：已测量 probe(E-0d3078e09e)、trufor(E-ed6eec74f0)、pim(E-b97166161a)；失败 无；未调用 无。 整图来源工具倾向真实，但局部编辑证据不足且无法排除，现有证据不足以支持总体结论。
- B 最终报告：工具状态：已测量 probe(E-0d3078e09e)、trufor(E-ed6eec74f0)；失败 无；未调用 pim。 整图来源工具判定为真实拍摄，局部编辑工具在镜片反射区域检测到异常响应，但未达诊断阈值，且无具体反证解释该响应，支持局部编辑，但整图来源工具未检测到生成痕迹，总体结论为真实拍摄。
- 完整逐调用/证据对话见 `analysis/changed_cases/autosplice__51724__authentic.md` 与 `analysis/changed_cases.json`。

### genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95（真值 Real；Uncertain→Real，abstain_to_correct/from_abstain）

- 调用/证据：A 顺序 `probe→trufor→pim`，B 顺序 `probe→trufor`；A/B 轮次 5/4；证据一致性=True，共同工具=['probe', 'trufor']，仅A=['pim']，仅B=[]。
- 第一次 raw 分歧：call#0（A turn=1 attempt=0；B turn=1 attempt=0），字符偏移 66，A/B raw 长度 382/358，生成token 182/171，prompt_sha_equal=True，前序prompt shas均相等至该分歧=True。
  - A 片段：`'<planning>\nSuspected Region: none\nVisual Observation: 图像展示了一架无人机落在悬崖边的泥土小径上，背景是壮丽的峡谷和日落天空。无人机细节清晰，螺旋桨和机身结构完整，周围植被和岩石纹理自然，光影过渡柔和，整体画面具有高分辨率和专业摄影质感。\nSuspected Anomalies: 无明显可见的压缩块、传感器噪声或人为编辑痕迹。无人机与自然环境的融合度高，但其位置和姿态略显“完美”，可能暗示合成或后期处理。\nTool Target & Hypothesis: <call_pr'`
  - B 片段：`'<planning>\nSuspected Region: none\nVisual Observation: 图像展示了一架无人机落在泥土小径上，背景是峡谷和日落天空。无人机细节清晰，周围植被和树根自然，远处山体有雾气笼罩，整体光线柔和，色彩饱和度较高，边缘过渡自然。\nSuspected Anomalies: 无明显可见的压缩块、传感器噪声或人为编辑痕迹。无人机与自然环境的融合度高，但整体画面的光影和色彩表现略显理想化，可能为后期处理或AI生成。\nTool Target & Hypothesis: <call_probe></c'`
- 实际对话首次分歧：{"message_index": 1, "a_from": "gpt", "b_from": "gpt", "a_chars": 382, "b_chars": 358, "first_char_offset": 66, "a_snippet": "<planning>\nSuspected Region: none\nVisual Observation: 图像展示了一架无人机落在悬崖边的泥土小径上，背景是壮丽的峡谷和日落天空。无人机细节清晰，螺旋桨和机身结构完整，周围植被和岩石纹理自然，光影过渡柔和，整体画面具有高分辨率和专业摄影质感。\nSuspected Anomalies: 无明显可见的压缩块、传感器噪声或人为编辑痕迹。无人机与自然环境的融合度高，但其位置和姿态略显“完美”，可能暗示合成或后期处理。\nTool Target & Hypothesis: <call_probe></call_probe> —— 首先使用全局AI生成检测工具判断整图是否为AI生成，因为图", "b_snippet": "<planning>\nSuspected Region: none\nVisual Observation: 图像展示了一架无人机落在泥土小径上，背景是峡谷和日落天空。无人机细节清晰，周围植被和树根自然，远处山体有雾气笼罩，整体光线柔和，色彩饱和度较高，边缘过渡自然。\nSuspected Anomalies: 无明显可见的压缩块、传感器噪声或人为编辑痕迹。无人机与自然环境的融合度高，但整体画面的光影和色彩表现略显理想化，可能为后期处理或AI生成。\nTool Target & Hypothesis: <call_probe></call_probe> —— 首先判断整张图像是否为AI生成，因为其整体视觉风格高度理想化，可能暗示生"}
- A 最终报告：工具状态：已测量 probe(E-9b96ce9b45)、trufor(E-2de0c29a49)、pim(E-7a7663bcdf)；失败 无；未调用 无。 整图AI生成检测得分极低（0.0015），倾向真实，但局部工具在特定区域显示异常响应，无足够证据支持局部编辑，无法排除后期处理可能。
- B 最终报告：工具状态：已测量 probe(E-9b96ce9b45)、trufor(E-2de0c29a49)；失败 无；未调用 pim。 整图AI生成判别器得分极低（0.0015），局部TruFor热区响应高但可靠性不足，无具体反证支持编辑，支持真实拍摄。
- 完整逐调用/证据对话见 `analysis/changed_cases/genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95.md` 与 `analysis/changed_cases.json`。

### columbia__canonxt_kodakdcs330_sub_11__authentic（真值 Real；Real→Uncertain，correct_to_abstain/to_abstain）

- 调用/证据：A 顺序 `probe→trufor→pim`，B 顺序 `probe`；A/B 轮次 5/2；证据一致性=True，共同工具=['probe']，仅A=['pim', 'trufor']，仅B=[]。
- 第一次 raw 分歧：call#0（A turn=1 attempt=0；B turn=1 attempt=0），字符偏移 263，A/B raw 长度 337/337，生成token 153/153，prompt_sha_equal=True，前序prompt shas均相等至该分歧=True。
  - A 片段：`'常，图像局部内容自然，无可见的添加、删除或替换痕迹。\nTool Target & Hypothesis: <call_probe></call_probe> —— 由于图像整体内容简单且无明显局部编辑痕迹，优先使用全局AI生成判断工具probe，以评估整图是否为AI生成。\n</planning>\n<call_probe></call_probe>'`
  - B 片段：`'常，图像局部内容自然，无可见的添加、删除或替换痕迹。\nTool Target & Hypothesis: <call_probe></call_probe> —— 由于图像整体内容简单且无明显局部编辑迹象，优先使用全局AI生成判断工具probe，以评估整图是否为AI生成。\n</planning>\n<call_probe></call_probe>'`
- 实际对话首次分歧：{"message_index": 1, "a_from": "gpt", "b_from": "gpt", "a_chars": 337, "b_chars": 337, "first_char_offset": 263, "a_snippet": "常，图像局部内容自然，无可见的添加、删除或替换痕迹。\nTool Target & Hypothesis: <call_probe></call_probe> —— 由于图像整体内容简单且无明显局部编辑痕迹，优先使用全局AI生成判断工具probe，以评估整图是否为AI生成。\n</planning>\n<call_probe></call_probe>", "b_snippet": "常，图像局部内容自然，无可见的添加、删除或替换痕迹。\nTool Target & Hypothesis: <call_probe></call_probe> —— 由于图像整体内容简单且无明显局部编辑迹象，优先使用全局AI生成判断工具probe，以评估整图是否为AI生成。\n</planning>\n<call_probe></call_probe>"}
- A 最终报告：工具状态：已测量 probe(E-3bf412f632)、trufor(E-3edf7bc8cf)、pim(E-48a18f286f)；失败 无；未调用 无。 整图AI生成概率低（0.055），局部工具未发现编辑证据，支持真实拍摄。
- B 最终报告：工具状态：已测量 probe(E-3bf412f632)；失败 无；未调用 trufor、pim。 整图AI生成倾向低（probe=0.055），但无局部编辑测量，无法排除局部篡改可能。
- 完整逐调用/证据对话见 `analysis/changed_cases/columbia__canonxt_kodakdcs330_sub_11__authentic.md` 与 `analysis/changed_cases.json`。

### eb_gen_016_letter_style_real__original（真值 Fake；Fake→Uncertain，correct_to_abstain/to_abstain）

- 调用/证据：A 顺序 `probe→trufor→pim`，B 顺序 `probe→trufor→pim`；A/B 轮次 5/4；证据一致性=True，共同工具=['pim', 'probe', 'trufor']，仅A=[]，仅B=[]。
- 第一次 raw 分歧：call#0（A turn=1 attempt=0；B turn=1 attempt=0），字符偏移 58，A/B raw 长度 386/383，生成token 186/185，prompt_sha_equal=True，前序prompt shas均相等至该分歧=True。
  - A 片段：`'<planning>\nSuspected Region: none\nVisual Observation: 图像显示红砖墙，砖块排列整齐，表面有自然磨损和污渍。墙面上嵌有白色立体字母，拼出“MONKEY BANANAS”字样，字母边缘有轻微阴影，与砖墙材质和光照一致。右下角有“Imagen”水印。\nSuspected Anomalies: 无明显压缩块、传感器噪声或边缘伪影。字母“MONKEY BANANAS”与砖墙纹理融合自然，但“Imagen”水印位置和样式略显人工，可能为AI生成痕迹。\nTool Targ'`
  - B 片段：`'<planning>\nSuspected Region: none\nVisual Observation: 图像显示一面红砖墙，砖块排列整齐，表面有自然磨损和污渍。墙面上嵌有白色立体字母，拼出“MONKEY BANANAS”字样，字母边缘有轻微阴影，与砖墙材质和光照一致。右下角有“Imagen”水印。\nSuspected Anomalies: 无明显压缩块、传感器噪声或边缘伪影。字母“MONKEY BANANAS”在砖墙中嵌入，其材质和光照与背景一致，但“Imagen”水印可能暗示AI生成。\nTool Targ'`
- 实际对话首次分歧：{"message_index": 1, "a_from": "gpt", "b_from": "gpt", "a_chars": 386, "b_chars": 383, "first_char_offset": 58, "a_snippet": "<planning>\nSuspected Region: none\nVisual Observation: 图像显示红砖墙，砖块排列整齐，表面有自然磨损和污渍。墙面上嵌有白色立体字母，拼出“MONKEY BANANAS”字样，字母边缘有轻微阴影，与砖墙材质和光照一致。右下角有“Imagen”水印。\nSuspected Anomalies: 无明显压缩块、传感器噪声或边缘伪影。字母“MONKEY BANANAS”与砖墙纹理融合自然，但“Imagen”水印位置和样式略显人工，可能为AI生成痕迹。\nTool Target & Hypothesis: <call_probe></call_probe> —— 用于判断", "b_snippet": "<planning>\nSuspected Region: none\nVisual Observation: 图像显示一面红砖墙，砖块排列整齐，表面有自然磨损和污渍。墙面上嵌有白色立体字母，拼出“MONKEY BANANAS”字样，字母边缘有轻微阴影，与砖墙材质和光照一致。右下角有“Imagen”水印。\nSuspected Anomalies: 无明显压缩块、传感器噪声或边缘伪影。字母“MONKEY BANANAS”在砖墙中嵌入，其材质和光照与背景一致，但“Imagen”水印可能暗示AI生成。\nTool Target & Hypothesis: <call_probe></call_probe> —— 用于判断"}
- A 最终报告：工具状态：已测量 probe(E-f78671064e)、trufor(E-fd5c372ea4)、pim(E-7730d40adf)；失败 无；未调用 无。 局部编辑证据（水印区域）支持图像为AI生成，整图PROBE低分不削弱此结论。
- B 最终报告：工具状态：已测量 probe(E-f78671064e)、trufor(E-fd5c372ea4)、pim(E-7730d40adf)；失败 无；未调用 无。 图像右下角水印区域存在局部异常响应，但未达强编辑阈值且无具体反证，结合整图低AI生成分，证据不足支持总体Fake。
- 完整逐调用/证据对话见 `analysis/changed_cases/eb_gen_016_letter_style_real__original.md` 与 `analysis/changed_cases.json`。

### 5.1 总体改判样本人工归因复核（结合实际对话、证据与调用序列）

> 说明：以下复核基于 A/B 同一共享专家缓存返回的实际证据、trace 中实际对话（conversation/model_calls）和最终结案文本。证据分数在 A/B 同工具间完全一致（证据一致性 60/60）；分歧来自批量数值路径导致的早期生成文本/动作差异及后续对同一证据的结案解释差异。四组口径：改对=错误→正确，改错=正确→错误，转为弃权=正确/错误→Uncertain，解除弃权=Uncertain→正确/错误。

| 样本 | 真值 | A→B | 细分类 | 首次raw分歧 (同prompt?) | 首次动作/决策分歧 | 证据差异 | 归因摘要 |
|---|---|---|---|---|---|---|---|
| `genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95` | Real | Fake→Real | error_to_correct（改对） | call#1 turn2 char171（prompt_sha相同） | call#1 文字不同但都先给 Real 并触发复核，随后都调用 TruFor；首次裁决分歧在最终结案轮 | 共同 probe+TruFor，分数/support一致（无工具差异） | 同一 TruFor 高响应(0.634/热区可靠性0.858)被 A 解释为支持局部篡改→Fake，B 解释为自然背景无具体编辑证据→Real；B改对 |
| `mnw__Real__DIV2K_valid_HR__0879__q95` | Real | Uncertain→Real | abstain_to_correct（解除弃权） | call#0 turn1 char66（同prompt） | call#1：A直接 Uncertain 结案（未调局部工具）；B直接 Real 触发复核后调用 TruFor | 共同 probe；B另有 TruFor（低分0.0183） | 同一 probe 低分(0.0063)下，A以“局部未测”弃权；B先结案Real并经复核调用TruFor低分后维持Real；B解除弃权 |
| `autosplice__51724__authentic` | Real | Uncertain→Real | abstain_to_correct（解除弃权） | call#1 turn2 char56（prompt_sha相同） | call#1：A调用 TruFor；B直接输出 Real | 共同 probe+TruFor（一致）；仅A多调用PIM | A沿probe→TruFor(0.238未达阈值)→PIM→Uncertain；B在probe后先结案Real，复核触发TruFor（含1次27字符格式重试）后仍判Real；B解除弃权 |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | Real | Uncertain→Real | abstain_to_correct（解除弃权） | call#0 turn1 char66（同prompt） | call#1：A输出截断（1024 token，invalid）后重试输出 Uncertain；B正常输出 Real | 共同 probe+TruFor（一致）；仅A多调用PIM | A首轮probe推理截断后重试弃权，触发结案前检查再调TruFor/PIM仍Uncertain；B首轮后Real，复核强制TruFor(0.486未达阈值)后维持Real；B解除弃权 |
| `columbia__canonxt_kodakdcs330_sub_11__authentic` | Real | Real→Uncertain | correct_to_abstain（转为弃权） | call#0 turn1 char263（“痕迹/迹象”措辞，同prompt） | call#1：A输出 Real（复核后调用TruFor/PIM，仍Real）；B输出 Uncertain 并直接结案 | 共同 probe(0.0551)；仅A调用TruFor+PIM(均低分0.0862/热图无强响应) | B在相同probe低分后以“无局部测量，无法排除”弃权且未调用局部工具；A经复核补测局部证据无强响应仍判Real；B转为弃权 |
| `eb_gen_016_letter_style_real__original` | Fake | Fake→Uncertain | correct_to_abstain（转为弃权） | call#0 turn1 char58（视觉措辞，同prompt） | call#1：A先输出 Real（复核后补测TruFor+PIM→Fake）；B直接调用 TruFor 再 PIM→Uncertain | 共同 probe(0.335 Real)+TruFor(0.382未达阈值)+PIM，三证据分数/support一致 | 相同三项证据下，A把右下角“Imagen”水印区域/局部异常视为支持AI生成→Fake；B以局部响应未达强阈值且无具体反证、结合probe低分→Uncertain；B转为弃权 |

#### 逐样本细节

1. **`genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95`（Real；A Fake→B Real；改对）**
   - 首轮 call#0 两端输出完全相同（均为 `<call_probe>`，prompt `cc58b2d1…`）；probe 返回同一个 `aigi_discriminator_score=0.057179`（方向 Real，E-5368ab4691）。call#1 prompt_sha `d634620f…` 相同，首次 raw 差异在 turn2 char171（A 侧重“无局部编辑证据”，B 侧重“无任何视觉异常、probe低分足够”），但两者都输出 `<verdict> Real`，因此都进入快判 Real 复核并调用 TruFor；A 在 call#2（turn3）多发生一次 27 字符的格式错误并重试（call#3），B 直接成功（call#2）。两端取得完全相同的 TruFor 证据 `manipulation_anomaly_score=0.634047`（E-539a0fbe4c；主要候选 c1 bbox `[964,0,1000,1000]`，平均响应0.773，同区可靠性0.858，高响应面积2.1%）。
   - 首次影响最终标签的分歧发生在 TruFor 证据后的结案轮：A（turn4）认为高响应+高可靠性且无可解释反证，支持局部篡改→`Fake`；B（turn4）结合原图判断该区域为企鹅脚部/自然地面背景，不构成具体编辑证据→`Real`。证据一致，无工具差异；属于对同一证据的结案阈值/内容解释分歧，B由错改对。

2. **`mnw__Real__DIV2K_valid_HR__0879__q95`（Real；A Uncertain→B Real；解除弃权）**
   - call#0 两端 prompt `cc58b2d1…` 相同，首次 raw 差异在 turn1 char66（建筑 vs 教堂视觉措辞），但动作都是 `<call_probe>`。probe 证据一致（0.006336，方向 Real，E-cf1fc161c4）。
   - 首个动作/决策分歧在 call#1（turn2）：A 以“局部编辑未测、无法排除”输出 `Uncertain` 并直接结束（只调用 probe，2轮）；B 以“probe低分+无视觉异常”输出 `Real`，随后触发快判 Real 复核（turn3）并调用 TruFor，得到低分0.018266（热区可靠性仅0.410，E-e0422ff03b），最终维持 `Real`（4轮）。B的局部复核没有改变其结论，A的弃权因缺少局部复核而未能解除；B解除弃权并判对。

3. **`autosplice__51724__authentic`（Real；A Uncertain→B Real；解除弃权）**
   - call#0 两端完全相同（512字符，`<call_probe>`），probe `0.418369`（方向 Real，E-0d3078e09e）相同。call#1 prompt_sha `b1a687bc…` 相同，首次 raw 差异 turn2 char56；动作首次分歧同在 call#1：A输出 `<call_trufor>`，B直接输出 `<verdict> Real`。之后 A 调用 TruFor（`0.238065`，低于阈值，E-ed6eec74f0）并继续调用 PIM（E-b97166161a），最终 `Uncertain`；B因 Real 复核被要求补测局部专家，先发生一次27字符格式错误重试，再成功调用同一 TruFor，最终依据“probe Real + 局部未达阈值/无具体反证”输出 `Real`。共同工具 probe/TruFor 证据完全一致，只有 A 多调用 PIM；B由弃权改为正确 Real（解除弃权类）。
   - 注：A/B 的 reasoning 都注意到镜片反射与真实环境的光学不匹配，但对“局部证据不足时能否给出总体 Real”采用不同结案；B的报告仍称局部异常响应“支持局部编辑”，但总体选了 Real，报告内部表述略不一致，需要作为行为差异记录。

4. **`genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`（Real；A Uncertain→B Real；解除弃权）**
   - call#0 prompt `cc58b2d1…` 相同，首次 raw 差异 turn1 char66（无人机/峡谷视觉描述），但两端都调用 probe，probe `0.001505`（方向 Real，E-9b96ce9b45）一致。
   - 关键分歧在 call#1（turn2）：A的首次结案推理超过/截断于 max_new_tokens=1024（`truncated=True`、invalid，call#2重试才输出 `Uncertain`），B正常输出 `Real`。A弃权后触发结案前检查，经一次27字符格式错误重试后调用 TruFor（`0.486399`，低于阈值，E-2de0c29a49），再调用 PIM（E-7a7663bcdf），最终仍 `Uncertain`；B的 Real 复核触发一次 TruFor，最终 `Real`。共同工具 probe/TruFor 证据一致，仅A多调用PIM；A额外有1次截断与2次格式重试，B无重试/截断。B解除弃权。

5. **`columbia__canonxt_kodakdcs330_sub_11__authentic`（Real；A Real→B Uncertain；转为弃权）**
   - call#0 prompt `cc58b2d1…` 相同，首次 raw 差异 turn1 char263，仅为“局部编辑痕迹”vs“局部编辑迹象”的措辞差异，两端动作均为 `<call_probe>`。probe `0.055131`（方向 Real，E-3bf412f632）一致。
   - call#1（turn2）是首个决策分歧：A输出 `Real`，随后 Fast Real 复核强制调用 TruFor（`0.086211`，低分，热区可靠性0.534，E-3edf7bc8cf）和 PIM（E-48a18f286f），最终仍 `Real`（5轮）；B在相同 probe 证据后直接输出 `Uncertain`（理由“无局部编辑测量，无法排除局部篡改”），且未触发局部补测（仅2轮、只调用probe）。A正确、B弃权，属于正确→弃权（to_abstain）。

6. **`eb_gen_016_letter_style_real__original`（Fake；A Fake→B Uncertain；转为弃权）**
   - call#0 prompt `cc58b2d1…` 相同，首次 raw 差异 turn1 char58（红砖墙/字母视觉措辞），两端动作均为 `<call_probe>`。probe `0.335024`（方向 Real，E-f78671064e）一致（该图真实标签 Fake，但probe低分）。
   - call#1（turn2）决策分歧：A先输出 `Real`，复核触发后调用 TruFor 与 PIM；B直接调用 `<call_trufor>`，之后调用 PIM。两端最终获得完全相同的三项证据：TruFor `0.382195`（低于阈值；主候选 c1 bbox `[946,854,1000,991]`，平均响应0.896，同区可靠性0.655，高响应面积0.6%，E-fd5c372ea4）、PIM（主候选 c4 bbox `[710,558,845,1000]`，平均响应0.766，高响应面积4.8%，E-7730d40adf，与TruFor区域重叠）及同一 probe。
   - 结案轮分歧：A（turn5）把右下角“Imagen”水印/两局部工具重叠响应解释为支持AI生成→`Fake`（对）；B（turn4）认为局部响应未达到强编辑阈值且无具体反证，结合probe低分→`Uncertain`（弃权）。同证据下A对B弃权，属于正确→弃权（to_abstain）。

#### 改判分类汇总

- 改对（错误→正确）：1（`genimage__Real__eb70b946…`，Fake→Real）。
- 改错（正确→错误）：0。
- 转为弃权（正确→Uncertain）：2（`columbia__canonxt_kodakdcs330_sub_11__authentic` Real→Uncertain；`eb_gen_016_letter_style_real__original` Fake→Uncertain）；错误→Uncertain：0。
- 解除弃权（Uncertain→正确）：3（`mnw__Real__DIV2K_valid_HR__0879__q95`、`autosplice__51724__authentic`、`genimage__Real__3aac7d1b…`，均 Uncertain→Real）；Uncertain→错误：0。
- 合计6个总体改判；净正确数 51→53（+2），净弃权 3→2（-1），错误 6→5（-1），真图FP 4→3（-1），假图漏检2→2、假图弃权0→1。所有改判样本的 A/B 输入图像、系统快判 prompt（sha16 `7d4bfa117fab7a84`）和同工具专家证据一致，未发现会话/图像/证据缓存串用。

### 5.1 调用路径/轮次变化（不混称为标签变化）

- 任意行为字段变化样本 22/60：{"model_turns": 19, "expert_order": 12, "expert_count": 11, "overall_label": 6, "first_tool": 1}；总体标签变化见 §5，此处细分为专家顺序/次数/轮次/首工具。
| sample | 真值 | A verdict | B verdict | 变化类别/前后值 |
|---|---|---|---|---|
| genimage__SD15__836_sdv5_00039__q95 | Fake | Fake | Fake | {"model_turns": {"a": 3, "b": 2}} |
| genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95 | Real | Real | Real | {"expert_order": {"a": ["probe", "trufor", "pim"], "b": ["probe", "trufor"]}, "expert_count": {"a": 3, "b": 2}, "model_turns": {"a": 5, "b": 4}} |
| genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95 | Real | Fake | Real | {"overall_label": {"a": "Fake", "b": "Real", "truth": "Real", "change_class": "error_to_correct"}} |
| mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_150f401b15294cafb6761233e__q95 | Fake | Fake | Fake | {"model_turns": {"a": 2, "b": 3}} |
| mnw__Real__DIV2K_valid_HR__0879__q95 | Real | Uncertain | Real | {"overall_label": {"a": "Uncertain", "b": "Real", "truth": "Real", "change_class": "abstain_to_correct"}, "expert_order": {"a": ["probe"], "b": ["probe", "trufor"]}, "expert_count": {"a": 1, "b": 2}, "model_turns": {"a": 2, "b": 4}} |
| autosplice__44747__authentic | Real | Fake | Fake | {"model_turns": {"a": 2, "b": 3}} |
| autosplice__44747__edited | Fake | Fake | Fake | {"model_turns": {"a": 3, "b": 2}} |
| autosplice__67476__edited | Fake | Fake | Fake | {"model_turns": {"a": 2, "b": 3}} |
| autosplice__51724__authentic | Real | Uncertain | Real | {"overall_label": {"a": "Uncertain", "b": "Real", "truth": "Real", "change_class": "abstain_to_correct"}, "expert_order": {"a": ["probe", "trufor", "pim"], "b": ["probe", "trufor"]}, "expert_count": {"a": 3, "b": 2}} |
| autosplice__51724__edited | Fake | Fake | Fake | {"model_turns": {"a": 2, "b": 3}} |
| columbia__canong3_kodakdcs330_sub_18__authentic | Real | Real | Real | {"expert_order": {"a": ["probe", "trufor"], "b": ["probe", "trufor", "pim"]}, "expert_count": {"a": 2, "b": 3}, "model_turns": {"a": 4, "b": 5}} |
| genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95 | Real | Real | Real | {"expert_order": {"a": ["probe", "trufor"], "b": ["probe", "trufor", "pim"]}, "expert_count": {"a": 2, "b": 3}, "model_turns": {"a": 4, "b": 5}} |
| genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95 | Real | Uncertain | Real | {"overall_label": {"a": "Uncertain", "b": "Real", "truth": "Real", "change_class": "abstain_to_correct"}, "expert_order": {"a": ["probe", "trufor", "pim"], "b": ["probe", "trufor"]}, "expert_count": {"a": 3, "b": 2}, "model_turns": {"a": 5, "b": 4}} |
| mnw__Real__DIV2K_valid_HR__0824__q95 | Real | Real | Real | {"model_turns": {"a": 4, "b": 5}} |
| autosplice__63067__authentic | Real | Real | Real | {"expert_order": {"a": ["probe", "trufor"], "b": ["probe", "trufor", "pim"]}, "expert_count": {"a": 2, "b": 3}, "model_turns": {"a": 4, "b": 5}} |
| autosplice__63067__edited | Fake | Fake | Fake | {"model_turns": {"a": 2, "b": 3}} |
| autosplice__55762__authentic | Real | Real | Real | {"expert_order": {"a": ["probe", "trufor", "pim"], "b": ["probe", "trufor"]}, "expert_count": {"a": 3, "b": 2}, "model_turns": {"a": 6, "b": 4}} |
| columbia__canonxt_kodakdcs330_sub_11__authentic | Real | Real | Uncertain | {"overall_label": {"a": "Real", "b": "Uncertain", "truth": "Real", "change_class": "correct_to_abstain"}, "expert_order": {"a": ["probe", "trufor", "pim"], "b": ["probe"]}, "expert_count": {"a": 3, "b": 1}, "model_turns": {"a": 5, "b": 2}} |
| columbia__canonxt_kodakdcs330_sub_11__edited | Fake | Fake | Fake | {"expert_order": {"a": ["trufor"], "b": ["pim"]}, "first_tool": {"a": "trufor", "b": "pim"}} |
| columbia__canong3_canonxt_sub_15__authentic | Real | Real | Real | {"expert_order": {"a": ["probe", "trufor", "pim"], "b": ["probe", "trufor"]}, "expert_count": {"a": 3, "b": 2}, "model_turns": {"a": 5, "b": 4}} |
| columbia__canong3_canonxt_sub_15__edited | Fake | Real | Real | {"expert_order": {"a": ["probe", "trufor", "pim"], "b": ["probe", "trufor"]}, "expert_count": {"a": 3, "b": 2}, "model_turns": {"a": 5, "b": 4}} |
| eb_gen_016_letter_style_real__original | Fake | Fake | Uncertain | {"overall_label": {"a": "Fake", "b": "Uncertain", "truth": "Fake", "change_class": "correct_to_abstain"}, "model_turns": {"a": 5, "b": 4}} |

## 6. 性能对照

| 指标 | A 原始串行 | B 并发6 | B/A 或比值 |
|---|---|---|---|
| 总墙钟 s | 1218.731 | 843.831 | 0.692 |
| 模型加载合计 s | 16.995 | 17.112 | 1.007 |
| 去加载稳态墙钟 s | 1201.736 | 826.719 | 0.688 |
| 吞吐 图/h | 177.23 | 255.97 | 1.444 |
| 稳态吞吐 图/h | 179.74 | 261.27 | 1.454 |
| 平均单图摊销 s/图 | 20.312 | 14.064 | 0.692 |
| 单会话延迟均值 s | 19.811 | 78.960 | 3.986 |
| 单会话 P50 s | 14.246 | 62.953 | 4.419 |
| 单会话 P95 s | 35.450 | 164.003 | 4.626 |
| 单会话最大 s | 63.849 | 210.519 | 3.297 |
| 输入 token 合计 | 1726511 | 1713944 | 0.993 |
| 输出 token 合计 | 36305 | 35679 | 0.983 |
| decode tokens/s | 35.893 | 56.930 | 1.586 |
| prefill约 tokens/s | 12821.3 | 9677.0 | 0.755 |
| TTFT 均值 s | 0.6941 | 3.9281 | 5.659 |
| GPU 利用率均值 % | 91.24 | 93.83 | 1.028 |
| 峰值调用显存 GB | 24.075 | 36.186 | 1.503 |
| 峰值全局显存 GB | 24.075 | 36.186 | 1.503 |
| GPU mem used max MB | 24375.1 | 36779.1 | 1.509 |
| GPU generate合计 s | 1146.13 | 803.83 | 0.701 |
| GPU decode窗口 s | 1011.47 | 626.71 | 0.620 |
| vision encoder合计 s | 17.561 | 20.497 | 1.167 |
| processor合计 s | 18.555 | 49.031 | 2.642 |
| 模型调用数(perf) | 194 | 193 | 0.995 |
| batch事件数 | 0 | 49 |  |
| queue wait合计 s | 0.000 | 1167.057 |  |
| queue wait 均值 s | 0.0000 | 6.0469 |  |
| padding比例均值 | N/A | 0.1245 |  |
| 子集缩批批次(含length_spread) | 0 | 7 |  |
| 单请求回退次数 | 0 | 0 |  |
| preprocess cache hits | 0 | 44 |  |
| preprocess cache misses | 0 | 149 |  |

- 单会话延迟口径：baseline每批首个会话扣除一次性model_load_s；B会话延迟已不含模型加载但含批量收集/排队等待。平均单图摊销=总墙钟/60；吞吐=60/总墙钟×3600。
- 分阶段/分批墙钟：
  - A A1: wall=519.50s, img/h=207.89, amortized=17.32s/img, session mean/P50/P95=16.83/13.60/29.83s, tokens in/out=762835/15433, decode=35.99 tok/s, util=90.9%, peak=22.12GB
  - A A2: wall=699.23s, img/h=154.46, amortized=23.31s/img, session mean/P50/P95=22.79/21.84/37.42s, tokens in/out=963676/20872, decode=35.82 tok/s, util=91.5%, peak=24.07GB
  - B B1: wall=381.67s, img/h=282.96, amortized=12.72s/img, session mean/P50/P95=71.18/58.80/140.91s, tokens in/out=807526/16331, decode=58.93 tok/s, util=93.6%, peak=36.19GB
  - B B2: wall=462.16s, img/h=233.69, amortized=15.40s/img, session mean/P50/P95=86.74/79.80/175.87s, tokens in/out=906418/19348, decode=55.35 tok/s, util=94.0%, peak=35.84GB

### 6.1 B组批量调度、排队与显存缩批（两批合计）

- 实际 batch size 分布（按 batch 执行事件计数）：{"1": 6, "2": 6, "3": 3, "4": 13, "5": 12, "6": 9}；batch事件数 49，平均每batch请求数 3.939；padding tokens均值/最大 5975.5/19307，padding比例均值 0.1245。
- 排队/批量收集等待（perf_call.queue_wait_s）：合计 1167.057s，均值 6.0469s，P50 0.3817s，P95 21.7387s，最大 38.075s；batch window=500ms。
- 显存限制导致的缩批/拒绝：memory_limit 延迟拒绝 0 次、候选尝试因 memory_limit 失败 0 次、single_fallbacks=0、backend_errors=0；**0 次因显存不足缩批/拆分/OOM**。实际子集缩批（subset<pending）批次 7 次，全部来自相似长度聚簇（length_spread 延迟 {"length_spread": 10}，每次多簇先选最大可容纳簇），并非显存限制。selection_reasons={"batch_fit": 43, "single_pending": 6}；attempt_rejections={}；preprocess cache hits/misses=44/149。
- 显存估算 vs 实测增量（generate期峰值allocated增量）：49批，估算均值 14.372GB、实测增量均值 11.237GB、均值误差 -3.134GB（负=高估）、平均绝对误差 3.134GB、最大绝对误差 4.385GB。

### 6.2 吞吐提升、单会话延迟与加速来源分解

- 整体墙钟加速 **1.444x**（去加载稳态 1.454x，吞吐同比例 1.444x）；但单会话延迟均值比 B/A = **3.986x**（P50比 4.419x），即并发主要提升整体吞吐，同时单会话因排队/批量等待变慢。
- 输出 token 变化：A 36305 → B 35679（B/A=0.983）；输入 token B/A=0.993；decode 吞吐 B/A=**1.586x**。
- 精确分解：wall 加速 = (decode吞吐比 1.586) × (输出token比倒数 1.017) × (decode时间占比 B/A 0.895)；decode窗口占总墙钟比例 A=0.830、B=0.743（差值反映prefill/排队/控制器/专家等待等非decode开销占比变化）。乘积=1.444（与实测 wall 加速 1.444 一致，舍入误差内）。
- 调用路径变化：专家调用总数 93→89，模型轮次 180→179，模型调用尝试 194→193，格式重试 14→14，截断 1→1。若B输出token/调用路径减少，会直接降低墙钟与所需生成轮次；同时需结合解码吞吐与准确率判断是否为“真正加速”。
- 并发吞吐提升还来自B批内并行decode（batch窗口/动态合批）使decode窗口内多请求共同推进；队列等待合计 1167.06s，峰值显存 36.19GB（相对A 24.07GB），未出现OOM。

## 7. 输入/证据一致性与稳定性

- 可检查样本 60/60；首调 prompt 文本/sha 一致 60/60；有共同工具可比较证据的样本 59/60，其中同工具证据分数/support 一致 59/59（比较证据 token 数 84）；证据不一致样本数 0，prompt不一致 0；无共同工具样本 1（[{"sample_id": "columbia__canonxt_kodakdcs330_sub_11__edited", "only_a": ["trufor"], "only_b": ["pim"]}]）。
- 同图同专家证据由同一缓存返回，A/B 输入图像路径与 JPEG-q95 清单一致；逐图对照见 `analysis/per_image.csv` / `per_image.json`。
- 行为变化统计（按字段拆分，不混称标签变化）：{"model_turns": 19, "expert_order": 12, "expert_count": 11, "overall_label": 6, "first_tool": 1}；总体改判见§5。

## 8. 200图/1000图快判时间估算（基于本轮实测速度，非新跑实测）

| 图片数 | A 小时 | B 小时 | A 分钟(含加载摊销) | B 分钟(含加载摊销) | 加速x | A分钟(去加载) | B分钟(去加载) |
|---|---|---|---|---|---|---|---|
| 200 | 1.13 | 0.78 | 67.7 | 46.9 | 1.44 | 66.8 | 45.9 |
| 1000 | 5.64 | 3.91 | 338.5 | 234.4 | 1.44 | 333.8 | 229.6 |

- 口径：按本轮60图实测总墙钟/60（A 20.312s/图、B 14.064s/图）线性外推；去加载口径按扣除模型加载后的稳态吞吐外推。未实际运行200/1000图；实际还受各图输入长度、batch合批、排队与专家耗时影响。

## 9. 结论与建议

- 准确率/稳定性：A 正确 51/60（BA 0.8264，真图FP 4/24，假图漏检 2，总体弃权 3）；B 正确 53/60（BA 0.875，真图FP 3/24，假图漏检 2，总体弃权 2）；总体改判 6 个（改对 1、改错 0、转为弃权 2、解除弃权 3）。核心指标存在差异，需要关注。
- 性能：A 墙钟 1218.7s（177.2图/h，摊销 20.31s/图）；B 墙钟 843.8s（256.0图/h，摊销 14.06s/图）；B/A 墙钟加速 1.444x、decode吞吐比 1.586x、输出token比 0.983、单会话均值延迟比 3.986x。
- 稳定性判断：总体指标未下降（正确 51→53、BA 0.8264→0.875、真图FP 4→3、假图漏检 2→2，无 correct→error 改错；4个改对/解除弃权 vs 2个转为弃权），但逐图行为非完全一致：总体改判 6/60、任意调用路径/轮次变化 22/60、专家顺序变化 12/60；因此可保留总体准确率（略升）但不能声称逐图复现原始串行。
- 综合判断：值得用于后续200/1000图评测（同一配置整组复用；不能把A/B逐图结果混合当作同一基线，也不能声称逐图完全一致）；B的单会话延迟均值较A增加 3.99x（P50 4.42x），吞吐/墙钟提升主要来自批内并行decode，而不是单会话变快。后续200/1000图若以吞吐为目标可采用B固定配置并保留逐图对照；若需要与正式main串行逐图可比/可复现，应继续用A或先做行为回归。
- 深判继续保留原始串行；本轮未做深判并发、未启动新200图、未做vLLM适配/SFT/合main。
