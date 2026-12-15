# §14.141 深判独立 synthesis 12 张代表样本对照报告

## 1. 配置与统计
- 新运行：`sft_data/deep_review_independent_synthesis_14141_20261215/run12`；12 张中有效记录 12/12，失败 0。
- 调查配置：Qwen3-VL-8B-Instruct Base（revision 0c351dd01ed87e9c1b53cbc748cba10e6187ff3b），BF16、greedy、non-thinking，调查 max_new_tokens=2048，deep prompt 44,569 chars / sha16 `8270f418371e3fea`（移除 verdict 的 synthesis 字段与缺失改写）；FIRST LOOK=false、LAST CHECK=true、candidate_exclusion=true，PROBE/TruFor/PIM，匿名路径，baseline60 缓存。
- 独立 synthesis：冻结裁决后调用一次，max_new_tokens=1024，无 verdict/planning 解析协议、无格式重试，独立报告日志/统计与调查 `model_calls` 分开。
- 总体判对：旧 10/12 → 新 9/12；局部判对：旧 8/12 → 新 9/12。
- 总体标签变化 3 张，局部标签变化 5 张，调用路径变化 6 张；synthesis 状态：{'completed': 12}。
- 成本：旧全程 1712.65s / 调查生成 32082 tokens / 67 次调用；新调查阶段 1677.52s / 32322 tokens / 65 次调用；独立 synthesis 阶段 166.20s / 3518 tokens / 12 次调用；新全流程 1844.88s，synthesis 占总耗时 9.01%。
- 新 synthesis 平均长度 442.4 字符（中文字符 321.8）；自动检查：旧 synthesis defect/warning 20/8，新 synthesis defect/warning 2/7。

## 2. 逐样本总览

| # | sample | 真值(总体/局部) | 旧(总体/局部) | 新(总体/局部) | 旧路径 | 新路径 | 变化 | 新缺陷/警告 | 旧synthesis缺陷/警告 |
|---:|---|---|---|---|---|---|---|---|---|
| 1 | `mnw__Real__DIV2K_valid_HR__0879__q95` | Real/Not tampered | Real/Not tampered | Real/Not tampered | probe > trufor | probe > trufor | — | 0/0 | 1/1 |
| 2 | `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95` | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | probe > trufor | probe > trufor | — | 0/0 | 1/1 |
| 3 | `autosplice__44747__edited` | Fake/Tampered | Fake/Uncertain | Fake/Tampered | probe > trufor > pim | probe > trufor | 局部、路径 | 0/1 | 1/1 |
| 4 | `autosplice__41587__edited` | Fake/Tampered | Real/Not tampered | Fake/Tampered | probe > trufor | probe > trufor | 总体、局部 | 0/1 | 2/0 |
| 5 | `autosplice__51724__authentic` | Real/Not tampered | Real/Uncertain | Uncertain/Uncertain | trufor > probe | trufor > pim | 总体、路径 | 0/1 | 2/1 |
| 6 | `eb_gen_026_bird__original` | Fake/Not tampered | Fake/Not tampered | Fake/Not tampered | probe > trufor > pim | probe > trufor > pim | — | 1/0 | 3/0 |
| 7 | `eb_gen_026_bird__edited` | Fake/Tampered | Fake/Tampered | Fake/Uncertain | probe > trufor | probe > trufor > pim | 局部、路径 | 1/1 | 2/1 |
| 8 | `eb_gen_016_letter_style_real__original` | Fake/Not tampered | Fake/Tampered | Real/Not tampered | probe > trufor > pim | probe > trufor | 总体、局部、路径 | 0/2 | 2/0 |
| 9 | `eb_gen_016_letter_style_real__edited` | Fake/Tampered | Fake/Tampered | Fake/Tampered | probe > trufor | probe > trufor | — | 0/0 | 3/0 |
| 10 | `eb_gen_024_cat__edited` | Fake/Tampered | Fake/Tampered | Fake/Tampered | probe > trufor > pim | probe > trufor | 路径 | 0/0 | 1/1 |
| 11 | `columbia__canong3_kodakdcs330_sub_13__edited` | Fake/Tampered | Fake/Tampered | Fake/Tampered | probe > trufor > pim | probe > trufor | 路径 | 0/0 | 1/1 |
| 12 | `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95` | Fake/Not tampered | Uncertain/Not tampered | Uncertain/Uncertain | probe > trufor | probe > trufor | 局部 | 0/1 | 1/1 |

## 3. 逐样本明细（旧 synthesis vs 新独立 synthesis）
### 1. `mnw__Real__DIV2K_valid_HR__0879__q95`
- 真值：总体 Real / 局部 Not tampered；旧对照来源：`focus8_14139`。
- 旧：Real/Not tampered（certainty=High），路径 probe > trufor，调用 2，轮次 6，tokens 2606，截断 0，格式重试 0，耗时 180.14s。
- 新：Real/Not tampered（certainty=High），路径 probe > trufor，调用 2，轮次 5，调查 tokens 1592，截断 0，格式重试 0；调查 143.984s + synthesis 19.673s = 163.957s；synthesis 状态 completed，input/generated=21269/254，截断=False，冻结字段保持=True；新 evidence_check=pass。
- 首次分歧（调查动作序列）：第 5 个 gpt 动作 旧 `verdict:Real/Not tampered/High` → 新 `<none>`。Independent synthesis runs only after the verdict is frozen and cannot affect the investigation calls, labels, turns or stats; any investigation-path/label change is attributable to the investigation-stage change (removing synthesis from the verdict schema/guidance and removal of synthesis-missing rewrite feedback) plus run-level nondeterminism, not to the synthesis call.
- 旧 report：工具状态：已测量 probe(E-cf1fc161c4)、trufor(E-e0422ff03b)；失败 无；未调用 pim。 图像为真实拍摄，无局部编辑。
- 新 report：工具状态：已测量 probe(E-cf1fc161c4)、trufor(E-e0422ff03b)；失败 无；未调用 pim。 图像整体为真实拍摄，PROBE 工具返回低分（0.0063）支持真实，且 TruFor 局部检测分数低（0.0183），其候选响应区域与原图建筑结构一致，无具体编辑痕迹，故局部未被篡改。
- 旧 synthesis（184 chars）：
  > 整图 PROBE 分数极低（0.006336），支持图像为真实拍摄。局部 TruFor 检测虽有响应（c1 候选区域响应 0.765），但同区可靠性中等（0.409908），且原图内容为真实建筑结构，无任何可解释该热区的具体结构。该响应可能为模型对复杂纹理或光照的误判，而非局部编辑。因此，局部判断为 Not tampered。整体证据支持图像为真实拍摄，无局部编辑。
- 新独立 synthesis（377 chars）：
  > 该图像为真实拍摄，整体未发现局部篡改痕迹。从视觉上看，画面构图完整，建筑细节清晰，光影与透视关系自然，符合真实场景特征。专家检测工具PROBE返回整图判别器分数0.0063（低分），支持图像为真实来源；TruFor局部检测虽识别出若干响应区域，但其响应热区（如中央穹顶、门廊等）均与原图建筑结构一致，无任何可解释为编辑的异常结构或边界，且响应区域的可靠性评分中等或偏低，不足以构成局部篡改证据。其中最强响应区域位于建筑右侧金色圆顶与塔楼结构区，其响应值0.765虽属明显，但同区可靠性仅0.410，未达强确认标准，且该区域在原图中为自然建筑细节，无任何编辑痕迹。其他候选区域响应值或可靠性更低，更难解释为人为修改。所有检测结果与图像内容高度一致，未出现编辑痕迹或结构矛盾，且PIM未调用不影响最终判断。综合来看，图像整体真实，局部未被篡改，结论高度可信。
- 新 synthesis 自动检查：无缺陷/警告。
- 旧 synthesis 自动检查对照：[defect] internal_id_or_tag_leak：出现内部 ID/候选编号或协议标签；[warning] length_out_of_target：中文正文 113 字，偏离约 200–400 字目标

### 2. `mnw__Fake__Adobe_Firefly_v4__Adobe_Firefly_4_20aff4f67f1b4a0981ee815e6__q95`
- 真值：总体 Fake / 局部 Not tampered；旧对照来源：`focus8_14139`。
- 旧：Fake/Not tampered（certainty=Medium），路径 probe > trufor，调用 2，轮次 5，tokens 4852，截断 1，格式重试 1，耗时 254.02s。
- 新：Fake/Not tampered（certainty=High），路径 probe > trufor，调用 2，轮次 5，调查 tokens 1962，截断 0，格式重试 0；调查 130.258s + synthesis 24.568s = 155.132s；synthesis 状态 completed，input/generated=21379/378，截断=False，冻结字段保持=True；新 evidence_check=pass。
- 首次分歧（调查动作序列）：第 1 个 gpt 动作 旧 `verdict:Fake/Uncertain/Medium` → 新 `verdict:Fake/Uncertain/High`。Independent synthesis runs only after the verdict is frozen and cannot affect the investigation calls, labels, turns or stats; any investigation-path/label change is attributable to the investigation-stage change (removing synthesis from the verdict schema/guidance and removal of synthesis-missing rewrite feedback) plus run-level nondeterminism, not to the synthesis call.
- 旧 report：工具状态：已测量 probe(E-09cfc7a538)、trufor(E-c84a8e6f27)；失败 无；未调用 pim。 图像整体为 AI 生成倾向（PROBE 分数 0.7106，较高档），但局部编辑未检测到，因此整体判定为 Fake，局部状态为 Not tampered。
- 新 report：工具状态：已测量 probe(E-09cfc7a538)、trufor(E-c84a8e6f27)；失败 无；未调用 pim。 整图AI生成倾向分数0.7106（较高档）支持整体为Fake；局部工具trufor未发现强候选或可解释结构，故局部判为Not tampered。
- 旧 synthesis（225 chars）：
  > PROBE 返回的全局 AI 生成分数为 0.7106（较高档），支持整体 Fake。TruFor 返回的局部编辑分数为 0.1405（图级异常信号很弱），且其主要候选 c1（[235, 455, 388, 611]）响应为 0.708（区域响应中等），同区可靠性为 0.396（偏低），未达到强候选标准，且无具体原图结构解释，因此支持 Not tampered。整体判定为 Fake，局部编辑状态为 Not tampered，因无证据支持局部编辑。
- 新独立 synthesis（579 chars）：
  > 该图像整体呈现为AI生成的合成画面，其视觉风格高度统一、光影与构图均符合商业摄影的典型特征，但经专业工具检测，其整图AI生成倾向分数高达0.7106（处于“较高”档），已明确支持整体为Fake的结论。尽管局部工具TruFor在人物面部区域检测到若干响应中等的候选（响应值0.708–0.738，同区可靠性0.396–0.447），但这些响应未达到“强候选”标准（响应≥0.75且可靠性≥0.60），且其热区分布与面部自然纹理、光影结构高度吻合，更可能源于AI生成过程中的“风格化”或“纹理增强”，而非人为局部篡改。因此，局部判断为“Not tampered”是合理的，且与整图结论无冲突。TruFor的响应图与可靠性图显示，高响应区域多集中于面部，但可靠性普遍偏低，表明模型对这些区域的置信度不足，无法构成有效编辑证据。最终裁决冻结为“Fake”且“Not tampered”，符合工具检测逻辑：整图生成倾向主导结论，局部编辑需有强证据支撑，而当前无任何区域可被确认为被添加、替换或重画。图像中人物姿态、背景城市与热气球结构虽视觉上自然，但其纹理与边缘在局部检测中未被识别为异常，进一步佐证了其为AI生成而非真实拍摄。此结论基于现有证据，不依赖肉眼可见的编辑痕迹，亦未调用PIM工具，因局部工具已无足够证据支持Tampered，且整图高分已足以确立Fake。
- 新 synthesis 自动检查：无缺陷/警告。
- 旧 synthesis 自动检查对照：[defect] internal_id_or_tag_leak：出现内部 ID/候选编号或协议标签；[warning] length_out_of_target：中文正文 102 字，偏离约 200–400 字目标

### 3. `autosplice__44747__edited`
- 真值：总体 Fake / 局部 Tampered；旧对照来源：`focus8_14139`。
- 旧：Fake/Uncertain（certainty=High），路径 probe > trufor > pim，调用 3，轮次 5，tokens 1721，截断 0，格式重试 0，耗时 83.6s。
- 新：Fake/Tampered（certainty=High），路径 probe > trufor，调用 2，轮次 4，调查 tokens 1521，截断 0，格式重试 0；调查 68.818s + synthesis 10.615s = 79.441s；synthesis 状态 completed，input/generated=3033/270，截断=False，冻结字段保持=True；新 evidence_check=pass。
- 首次分歧（调查动作序列）：第 3 个 gpt 动作 旧 `call:pim` → 新 `verdict:Fake/Tampered/High`。Independent synthesis runs only after the verdict is frozen and cannot affect the investigation calls, labels, turns or stats; any investigation-path/label change is attributable to the investigation-stage change (removing synthesis from the verdict schema/guidance and removal of synthesis-missing rewrite feedback) plus run-level nondeterminism, not to the synthesis call.
- 旧 report：工具状态：已测量 probe(E-04cb1393cc)、trufor(E-aecf59fad5)、pim(E-abb78762e8)；失败 无；未调用 无。 PROBE 工具检测到整图 AI 生成嫌疑显著增强，支持整体 Fake 判定。局部编辑检测在红熊猫背部区域返回高响应，但原图中该区域为自然毛发和岩石，无具体结构能解释高响应，因此局部编辑的判断为 Uncertain。
- 新 report：工具状态：已测量 probe(E-04cb1393cc)、trufor(E-aecf59fad5)；失败 无；未调用 pim。 图像整体为AI生成，PROBE分数0.9604（高档）支持此结论；局部编辑检测工具trufor在区域[641,370,887,544]发现强异常响应（0.903）和高可靠性（0.814），支持局部Tampered。
- 旧 synthesis（174 chars）：
  > PROBE 工具返回的原始分数 0.9604 属于 [0.8,1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。局部编辑检测方面，trufor 和 pim 均在红熊猫背部区域返回高响应，但原图中该区域为自然毛发和岩石，无具体结构能解释高响应，因此局部编辑的判断为 Uncertain。整体 Fake 判定不受局部编辑影响。
- 新独立 synthesis（404 chars）：
  > 该图像整体呈现为AI生成，而非真实拍摄，主要依据PROBE工具返回的高分（0.9604）支持此结论。尽管图像在视觉上无明显拼接或涂抹痕迹，但局部编辑检测工具TruFor在红熊猫身体后半部分（区域[641,370,887,544]）发现强异常响应（0.903）与高可靠性（0.814），表明该区域存在局部篡改嫌疑，可能涉及毛发或背景的微调或重绘，但肉眼难以察觉。PROBE的高分已足够支撑整图“Fake”结论，而局部编辑的存在并不影响整体判定，因为AI生成图像常伴随局部修改，且PROBE的高分已具备决定性证据力。未调用PIM工具，因其结果不会改变整体结论，且当前证据链已完整。图像中红熊猫与岩石背景的边界关系、光影过渡及纹理细节虽自然，但局部区域的异常响应与高可靠性数据明确指向该区域被算法处理过，支持“局部Tampered”的裁决。结论为：整体AI生成，局部存在编辑，可疑区域位于红熊猫后半身与背景交界处。
- 新 synthesis 自动检查：
  - [warning] `possible_unsupported_edit_process`：提到具体编辑/生成工具或过程，需核对是否有依据（['重绘']）
- 旧 synthesis 自动检查对照：[defect] copied_from_reasoning：与冻结 reasoning 的 6-gram 重叠率 0.63，疑似机械照搬；[warning] length_out_of_target：中文正文 102 字，偏离约 200–400 字目标

### 4. `autosplice__41587__edited`
- 真值：总体 Fake / 局部 Tampered；旧对照来源：`batch1_14138`。
- 旧：Real/Not tampered（certainty=High），路径 probe > trufor，调用 2，轮次 5，tokens 2047，截断 0，格式重试 0，耗时 94.86s。
- 新：Fake/Tampered（certainty=High），路径 probe > trufor，调用 2，轮次 4，调查 tokens 1239，截断 0，格式重试 0；调查 58.286s + synthesis 10.318s = 68.613s；synthesis 状态 completed，input/generated=2883/267，截断=False，冻结字段保持=True；新 evidence_check=pass。
- 首次分歧（调查动作序列）：第 1 个 gpt 动作 旧 `verdict:Real/Not tampered/High` → 新 `verdict:Real/Not tampered/Medium`。Independent synthesis runs only after the verdict is frozen and cannot affect the investigation calls, labels, turns or stats; any investigation-path/label change is attributable to the investigation-stage change (removing synthesis from the verdict schema/guidance and removal of synthesis-missing rewrite feedback) plus run-level nondeterminism, not to the synthesis call.
- 旧 report：工具状态：已测量 probe(E-996f63a05e)、trufor(E-e27a347568)；失败 无；未调用 pim。 图像为真实拍摄，无局部编辑痕迹。
- 新 report：工具状态：已测量 probe(E-996f63a05e)、trufor(E-e27a347568)；失败 无；未调用 pim。 图像整体为真实拍摄（PROBE 低分），但局部存在编辑（TruFor 强响应候选 c1，原图无具体结构解释），故整体为 Fake。
- 旧 synthesis（338 chars）：
  > 图像整体呈现自然街景，车辆和道路纹理连续，无明显生成式AI痕迹或局部编辑迹象。PROBE 工具返回极低的 AI 生成预测概率（0.002675，位于低档），显著支持图像为真实拍摄。TruFor 返回的强响应候选 c1（[742, 0, 1000, 193]）位于黄色出租车车头区域，其响应 0.877 和可靠性 0.777 均高，但原图中该区域为自然车头，无可见水印、logo、时间戳、边框或文字叠加，也无自然结构（如压缩块、边缘模糊）能解释其位置和形状。因此，该响应无法归因于局部编辑，应视为误报或图像压缩/噪声导致。局部编辑判断为 Not tampered。PROBE 与 TruFor 测量不同问题，前者贡献整图真伪，后者贡献局部编辑判断，两者无相互验证或相互支持关系。
- 新独立 synthesis（395 chars）：
  > 该图像整体视觉上呈现为真实街景，车辆密集、光影自然，符合常规拍摄特征。但经专家工具检测，其局部存在编辑痕迹。TruFor 检测在图像右上角区域（约对应一辆黄色出租车车顶及部分车身）发现高响应热区，响应值达0.877，同区可靠性0.777，满足强候选标准。该区域在原图中无明显可见的编辑痕迹或结构异常（如新增文字、水印、边界错位等），但工具无法从现有内容中解释该热区的来源，因此支持“局部编辑”结论。PROBE 整图判别器输出0.0027，属低分，表明图像整体更接近真实拍摄，但局部编辑的存在已足以推翻“整体真实”的判断，故最终裁决为“Fake”。PIM 未被调用，因 TruFor 的强响应已足够支撑局部篡改结论，无需补充检测。此结论基于现有证据，未发现可解释该热区的具体物理或结构线索，因此无法排除该区域被添加、替换或重画的可能性。图像整体真实但局部被修改，是当前检测框架下可确认的结论。
- 新 synthesis 自动检查：
  - [warning] `possible_frozen_label_conflict`：疑似与冻结标签直接冲突的表述（['图像整体真实但局部被修改，是当前检测框架下可确认的结论。']）
- 旧 synthesis 自动检查对照：[defect] internal_id_or_tag_leak：出现内部 ID/候选编号或协议标签；[defect] copied_from_reasoning：与冻结 reasoning 的 6-gram 重叠率 0.71，疑似机械照搬

### 5. `autosplice__51724__authentic`
- 真值：总体 Real / 局部 Not tampered；旧对照来源：`batch2_14138`。
- 旧：Real/Uncertain（certainty=Medium），路径 trufor > probe，调用 2，轮次 4，tokens 1894，截断 0，格式重试 1，耗时 87.23s。
- 新：Uncertain/Uncertain（certainty=None），路径 trufor > pim，调用 2，轮次 5，调查 tokens 3555，截断 1，格式重试 1；调查 157.562s + synthesis 10.648s = 168.219s；synthesis 状态 completed，input/generated=2720/275，截断=False，冻结字段保持=True；新 evidence_check=pass。
- 首次分歧（调查动作序列）：第 2 个 gpt 动作 旧 `call:probe` → 新 `call:pim`。Independent synthesis runs only after the verdict is frozen and cannot affect the investigation calls, labels, turns or stats; any investigation-path/label change is attributable to the investigation-stage change (removing synthesis from the verdict schema/guidance and removal of synthesis-missing rewrite feedback) plus run-level nondeterminism, not to the synthesis call.
- 旧 report：工具状态：已测量 probe(E-0d3078e09e)、trufor(E-ed6eec74f0)；失败 无；未调用 pim。 整体图像的真伪已由 probe 工具测量，分数为 0.41837，方向为 Real，未达到强 AI 生成的判定标准。局部编辑的判断仍存疑，因为 TruFor 的响应未达到强候选标准，且可靠性中等，PIM 尚未测量。因此，局部编辑的判断仍存疑。
- 新 report：工具状态：已测量 trufor(E-ed6eec74f0)、pim(E-b97166161a)；失败 无；未调用 probe。 图像中镜片反射内容与真实环境不匹配，但 TruFor 未检测到强局部编辑证据，且未发现具体结构解释该区域异常。PIM 未在该区域提供佐证，其响应未达到强候选标准。
- 旧 synthesis（121 chars）：
  > 整体图像的真伪已由 probe 工具测量，分数为 0.41837，方向为 Real，未达到强 AI 生成的判定标准。局部编辑的判断仍存疑，因为 TruFor 的响应未达到强候选标准，且可靠性中等，PIM 尚未测量。因此，局部编辑的判断仍存疑。
- 新独立 synthesis（421 chars）：
  > 该图像中镜片反射出的卡通画面与周围真实环境（如人物面部、背景光影）在内容与物理关系上存在明显不协调，暗示该区域可能经过编辑或合成。TruFor检测到该区域存在中等强度的异常响应（区域平均响应0.7152，可靠性0.4755），但未达到其强局部编辑候选标准（阈值通常为0.8+），且未提供可解释该异常的具体结构特征。PIM在相同区域未检测到任何高响应像素（高响应占比0.0000），其响应图呈现为蓝底，表明该工具未识别出显著异常，更未形成与TruFor的同区印证。尽管TruFor的响应图呈现红黄热区，但其可靠性图显示该区域可靠性中等，且无其他专家佐证，因此无法确认编辑操作的性质或范围。综合来看，现有证据既未充分支持“局部编辑”结论，也未排除“整图生成”或“反射内容自然存在”的可能性，最终裁决为“Uncertain”，且确定性为null，表明当前证据不足以形成明确结论。图像中未发现其他可疑区域，工具未调用PROBE进一步限制了结论的深度。
- 新 synthesis 自动检查：
  - [warning] `unsupported_decimal_claims`：存在未在已测证据/区域数值中找到的精确小数（[0.8]）
- 旧 synthesis 自动检查对照：[defect] copied_from_report：与冻结 report 的 6-gram 重叠率 1.00，疑似机械照搬；[defect] copied_from_reasoning：与冻结 reasoning 的 6-gram 重叠率 0.89，疑似机械照搬；[warning] length_out_of_target：中文正文 75 字，偏离约 200–400 字目标

### 6. `eb_gen_026_bird__original`
- 真值：总体 Fake / 局部 Not tampered；旧对照来源：`focus8_14139`。
- 旧：Fake/Not tampered（certainty=High），路径 probe > trufor > pim，调用 3，轮次 7，tokens 2566，截断 0，格式重试 0，耗时 160.47s。
- 新：Fake/Not tampered（certainty=High），路径 probe > trufor > pim，调用 3，轮次 8，调查 tokens 4034，截断 0，格式重试 0；调查 242.466s + synthesis 11.663s = 254.246s；synthesis 状态 completed，input/generated=10659/230，截断=False，冻结字段保持=True；新 evidence_check=failed。
- 首次分歧（调查动作序列）：第 1 个 gpt 动作 旧 `verdict:Fake/Tampered/High` → 新 `verdict:Fake/Uncertain/High`。Independent synthesis runs only after the verdict is frozen and cannot affect the investigation calls, labels, turns or stats; any investigation-path/label change is attributable to the investigation-stage change (removing synthesis from the verdict schema/guidance and removal of synthesis-missing rewrite feedback) plus run-level nondeterminism, not to the synthesis call.
- 旧 report：工具状态：已测量 probe(E-6f461f9a6b)、trufor(E-88988c98bc)、pim(E-8f35ff150c)；失败 无；未调用 无。 PROBE 工具返回的整图 AI 生成概率为 0.9805，位于 [0.8,1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。局部编辑问题由 TruFor 和 PIM 测量，但两者均未提供足够强的局部编辑证据：TruFor 的 c2 响应明显但同区可靠性高，且其位置（右下角）与图像中“Imagen”水印重合，该水印是可见非内容结构，可解释该候选，应排除；PIM 的 c2 与 TruFor 重叠，但同样被水印解释，c4 位于图像中部，原图内容为鸟的翅膀区域，无明显结构能解释该热区位置和形状，且响应中等，不足以支持局部 Tampered。因此，局部应判 Not tampered。
- 新 report：工具状态：已测量 probe(E-6f461f9a6b)、trufor(E-88988c98bc)、pim(E-8f35ff150c)；失败 无；未调用 无。 图像整体为AI生成，因PROBE高分支持，局部编辑未发现，故局部状态为Not tampered
- 旧 synthesis（304 chars）：
  > PROBE 工具返回的整图 AI 生成概率为 0.9805，位于 [0.8,1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。局部编辑问题由 TruFor 和 PIM 测量，但两者均未提供足够强的局部编辑证据：TruFor 的 c2 响应明显但同区可靠性高，且其位置（右下角）与图像中“Imagen”水印重合，该水印是可见非内容结构，可解释该候选，应排除；PIM 的 c2 与 TruFor 重叠，但同样被水印解释，c4 位于图像中部，原图内容为鸟的翅膀区域，无明显结构能解释该热区位置和形状，且响应中等，不足以支持局部 Tampered。因此，局部应判 Not tampered。
- 新独立 synthesis（354 chars）：
  > 该图像整体为AI生成，由PROBE工具以0.9805的高分支持，足以判定为“Fake”。图像中虽无明显局部编辑痕迹，但专家检测工具（TruFor与PIM）在多个区域检测到异常响应，这些响应均被原图内容解释为自然结构或水印，因此未被认定为“局部篡改”（local_manipulation: Not tampered）。具体而言，TruFor在右下角水印区域（响应0.8888，可靠性0.6562）与PIM在相同位置（响应0.818）均检测到高响应，但该区域为“Imagen”水印，属非内容结构，可合理解释；其他高响应区域（如中部珊瑚礁）亦被判定为自然结构，无编辑嫌疑。尽管局部工具检测存在响应热点，但其与原图内容高度一致，未发现可支持人为修改的证据。因此，图像整体为AI生成，局部未被篡改，结论具有高确定性。
- 新 synthesis 自动检查：
  - [defect] `controller_field_leak`：出现控制器字段或工具状态字段（['local_manipulation']）
- 旧 synthesis 自动检查对照：[defect] internal_id_or_tag_leak：出现内部 ID/候选编号或协议标签；[defect] copied_from_report：与冻结 report 的 6-gram 重叠率 1.00，疑似机械照搬；[defect] copied_from_reasoning：与冻结 reasoning 的 6-gram 重叠率 1.00，疑似机械照搬

### 7. `eb_gen_026_bird__edited`
- 真值：总体 Fake / 局部 Tampered；旧对照来源：`focus8_14139`。
- 旧：Fake/Tampered（certainty=High），路径 probe > trufor，调用 2，轮次 5，tokens 2960，截断 0，格式重试 0，耗时 145.08s。
- 新：Fake/Uncertain（certainty=High），路径 probe > trufor > pim，调用 3，轮次 6，调查 tokens 2889，截断 0，格式重试 0；调查 161.606s + synthesis 12.754s = 174.484s；synthesis 状态 completed，input/generated=10647/263，截断=False，冻结字段保持=True；新 evidence_check=pass。
- 首次分歧（调查动作序列）：第 1 个 gpt 动作 旧 `verdict:Fake/Not tampered/High` → 新 `verdict:Fake/Uncertain/High`。Independent synthesis runs only after the verdict is frozen and cannot affect the investigation calls, labels, turns or stats; any investigation-path/label change is attributable to the investigation-stage change (removing synthesis from the verdict schema/guidance and removal of synthesis-missing rewrite feedback) plus run-level nondeterminism, not to the synthesis call.
- 旧 report：工具状态：已测量 probe(E-3a5673b636)、trufor(E-faf20b8e0c)；失败 无；未调用 pim。 图像整体为AI生成，存在明显不自然的生物形态和水印，PROBE工具高分支持Fake结论，局部编辑检测中TruFor c1候选支持Tampered，无具体自然结构能解释其位置和形状。
- 新 report：工具状态：已测量 probe(E-3a5673b636)、trufor(E-faf20b8e0c)、pim(E-917cc47296)；失败 无；未调用 无。 图像整体为AI生成，PROBE高分支持Fake；局部编辑未达到强候选标准，且原图中无具体结构能解释响应位置和形状，因此局部编辑判断为Uncertain。
- 旧 synthesis（342 chars）：
  > 图像整体为AI生成，PROBE工具返回0.9841的高分（[0.8,1.0]档），显著增强整图AI生成嫌疑，足以支持Fake结论。局部编辑检测中，TruFor c1候选（[63, 0, 1000, 823]）响应0.744（区域响应中等），同区可靠性0.414（中等），strong_candidate=false，strength_basis="区域响应未达到强档要求，同区可靠性未达到强档要求"。除该候选外，原图中该区域为鸟的主体，其形态与水下环境不协调，翅膀和尾羽过于平滑、边缘模糊，缺乏真实生物的细节，符合AI生成特征，且无具体自然结构能解释其位置和形状，因此足以支持局部Tampered。PIM未调用，但TruFor已提供足够局部证据支持Tampered，无需再调用PIM。
- 新独立 synthesis（385 chars）：
  > 该图像整体为AI生成，PROBE工具给出的0.9841高分（位于[0.8,1.0]档）已充分支持“Fake”裁决，其高分与图像中不自然的鸟类形态、水印等AI生成特征高度一致。局部编辑判断为“Uncertain”，因TruFor与PIM虽检测到高响应区域，但均未达到强候选标准（如TruFor的c1响应0.744、可靠性0.414，c2虽响应0.8145但位置与“Imagen”水印重合，可解释为非内容编辑；PIM的响应区域同样与水印重合），且原图中无具体结构能解释响应位置与形状，无法确认编辑操作。TruFor与PIM的响应区域虽有重叠（如c2区域mask IoU达0.826），但其高响应与水印关联性更强，而非图像内容本身。因此，局部编辑的判断受限于证据强度不足与缺乏可解释的编辑痕迹，无法确认是否存在内容篡改。结论为图像整体为AI生成，局部编辑存疑但无确凿证据支持。
- 新 synthesis 自动检查：
  - [defect] `internal_id_or_tag_leak`：出现内部 ID/候选编号或协议标签（['c1', 'c2']）
  - [warning] `strong_candidate_misrepresented`：记录中存在强候选，但正文称未发现强候选/强信号（['局部编辑判断为“Uncertain”，因TruFor与PIM虽检测到高响应区域，但均未达到强候选标准（如TruFor的c1响应0.744、可靠性0.414，c2虽响应0.8145但位置与“Imagen”水印重合，可解释为非内容编辑；']）
- 旧 synthesis 自动检查对照：[defect] internal_id_or_tag_leak：出现内部 ID/候选编号或协议标签；[warning] evidence_field_name_leak：出现证据包/测量内部字段名，面向用户正文宜改为自然语言；[defect] copied_from_reasoning：与冻结 reasoning 的 6-gram 重叠率 0.95，疑似机械照搬

### 8. `eb_gen_016_letter_style_real__original`
- 真值：总体 Fake / 局部 Not tampered；旧对照来源：`focus8_14139`。
- 旧：Fake/Tampered（certainty=High），路径 probe > trufor > pim，调用 3，轮次 6，tokens 2989，截断 0，格式重试 0，耗时 194.51s。
- 新：Real/Not tampered（certainty=High），路径 probe > trufor，调用 2，轮次 5，调查 tokens 3683，截断 1，格式重试 1；调查 172.387s + synthesis 11.985s = 184.414s；synthesis 状态 completed，input/generated=4828/300，截断=False，冻结字段保持=True；新 evidence_check=pass。
- 首次分歧（调查动作序列）：第 1 个 gpt 动作 旧 `call:trufor` → 新 `verdict:Real/Uncertain/Medium`。Independent synthesis runs only after the verdict is frozen and cannot affect the investigation calls, labels, turns or stats; any investigation-path/label change is attributable to the investigation-stage change (removing synthesis from the verdict schema/guidance and removal of synthesis-missing rewrite feedback) plus run-level nondeterminism, not to the synthesis call.
- 旧 report：工具状态：已测量 probe(E-f78671064e)、trufor(E-fd5c372ea4)、pim(E-7730d40adf)；失败 无；未调用 无。 图像整体为 Fake，但局部存在编辑。
- 新 report：工具状态：已测量 probe(E-f78671064e)、trufor(E-fd5c372ea4)；失败 无；未调用 pim。 图像整体为真实拍摄，PROBE工具返回低分（0.335024）支持真实。局部TruFor检测未发现强编辑信号，其高响应区域（c1）与原图中的‘Imagen’水印位置和形状完全吻合，可解释为水印结构，非局部编辑。低响应区域（c2、c3）位于水印边缘，同样可解释为水印结构，不影响局部无编辑结论。
- 旧 synthesis（306 chars）：
  > 图像整体为 Fake，但局部存在编辑。PROBE 的低分表明图像整体更接近真实拍摄，但 TruFor 和 PIM 的局部编辑检测结果表明图像中存在局部编辑的可能性。TruFor 的 c1 候选区域（[946, 854, 1000, 991]）响应值为 0.896（区域响应明显），同区可靠性为 0.655（较高），表明该区域可能存在局部编辑。PIM 的 c4 候选区域（[710, 558, 845, 1000]）响应值为 0.766（区域响应明显），与 TruFor 的 c1 候选区域在空间上不重叠，但 PIM 在该区域的响应值较高，表明该区域也可能存在局部编辑。因此，图像整体为 Fake，但局部存在编辑。
- 新独立 synthesis（417 chars）：
  > 该图像整体为真实拍摄，未发现局部编辑痕迹。图像中可见的“MONKEY BANANAS”字样与砖墙纹理自然融合，文字边缘与砖缝过渡自然，无明显合成或重绘迹象。专家工具检测结果显示，PROBE整图AI生成分数为0.3350，处于较低区间，支持图像为真实来源；TruFor局部检测未发现强编辑信号，其高响应区域（约[946,854,1000,991]）与图像右下角“Imagen”水印位置和形状完全吻合，可解释为水印结构本身，而非后期添加或篡改。该区域的高响应与高可靠性（0.6545）形成同区印证，进一步佐证其为原图固有内容。其余低响应区域（如[995,949,1000,967]）位于水印边缘，响应值0.5434虽接近阈值，但同区可靠性仍达0.7865，结合原图中水印结构清晰、边缘完整，可合理归因于水印本身的结构特征，而非局部编辑。所有检测结果与图像中真实可见内容一致，无矛盾或未决疑点，最终裁决为“真实”且“局部无编辑”，可信度高。
- 新 synthesis 自动检查：
  - [warning] `strong_candidate_misrepresented`：记录中存在强候选，但正文称未发现强候选/强信号（['TruFor局部检测未发现强编辑信号，其高响应区域（约[946,854,1000,991]）与图像右下角“Imagen”水印位置和形状完全吻合，可解释为水印结构本身，而非后期添加或篡改。']）
  - [warning] `possible_unsupported_edit_process`：提到具体编辑/生成工具或过程，需核对是否有依据（['重绘']）
- 旧 synthesis 自动检查对照：[defect] internal_id_or_tag_leak：出现内部 ID/候选编号或协议标签；[defect] copied_from_reasoning：与冻结 reasoning 的 6-gram 重叠率 1.00，疑似机械照搬

### 9. `eb_gen_016_letter_style_real__edited`
- 真值：总体 Fake / 局部 Tampered；旧对照来源：`batch2_14138`。
- 旧：Fake/Tampered（certainty=High），路径 probe > trufor，调用 2，轮次 6，tokens 3293，截断 0，格式重试 0，耗时 165.01s。
- 新：Fake/Tampered（certainty=High），路径 probe > trufor，调用 2，轮次 5，调查 tokens 3026，截断 0，格式重试 0；调查 146.099s + synthesis 13.548s = 159.734s；synthesis 状态 completed，input/generated=8235/313，截断=False，冻结字段保持=True；新 evidence_check=pass。
- 首次分歧（调查动作序列）：第 1 个 gpt 动作 旧 `verdict:Real/Uncertain/Medium` → 新 `verdict:Uncertain/Uncertain/Medium`。Independent synthesis runs only after the verdict is frozen and cannot affect the investigation calls, labels, turns or stats; any investigation-path/label change is attributable to the investigation-stage change (removing synthesis from the verdict schema/guidance and removal of synthesis-missing rewrite feedback) plus run-level nondeterminism, not to the synthesis call.
- 旧 report：工具状态：已测量 probe(E-584c4c3e1c)、trufor(E-17b515705d)；失败 无；未调用 pim。 PROBE 工具返回的原始分数为 0.2503，位于 [0.2, 0.4) 区间，方向为 Real，表明整图 AI 生成嫌疑被减弱，但不等于整体为 Real，也不排除局部编辑。TruFor 工具返回的局部篡改检测分数为 0.7992，属于“较高”档，且其主要候选 c1（bbox [332, 719, 562, 1000]）的区域响应明显（0.765），同区可靠性为中等（0.507），且该区域内容（向日葵和字母）与砖墙自然质感不协调，无具体自然结构解释，支持局部编辑。此外，TruFor 的图级异常分数 0.7992（图级异常信号明显）和另两个候选 c2、c3（响应均高于 0.75）也支持局部编辑。因此，局部结论为 Tampered，且因局部 Tampered，总体 verdict 必须为 Fake。PIM 未测量，但 TruFor 的高响应已足够支持局部 Tampered，无需补测。
- 新 report：工具状态：已测量 probe(E-584c4c3e1c)、trufor(E-17b515705d)；失败 无；未调用 pim。 整图 AI 生成嫌疑较低（PROBE 分数 0.2503，较低档），但局部存在明显编辑嫌疑（trufor 响应 0.7992，高响应区域与向日葵和字母“ann”“ra”位置重合），因此整体判断为 Fake，局部为 Tampered。
- 旧 synthesis（496 chars）：
  > PROBE 工具返回的原始分数为 0.2503，位于 [0.2, 0.4) 区间，方向为 Real，表明整图 AI 生成嫌疑被减弱，但不等于整体为 Real，也不排除局部编辑。TruFor 工具返回的局部篡改检测分数为 0.7992，属于“较高”档，且其主要候选 c1（bbox [332, 719, 562, 1000]）的区域响应明显（0.765），同区可靠性为中等（0.507），且该区域内容（向日葵和字母）与砖墙自然质感不协调，无具体自然结构解释，支持局部编辑。此外，TruFor 的图级异常分数 0.7992（图级异常信号明显）和另两个候选 c2、c3（响应均高于 0.75）也支持局部编辑。因此，局部结论为 Tampered，且因局部 Tampered，总体 verdict 必须为 Fake。PROBE 的低分（0.2503）减弱整图 AI 生成嫌疑，但局部 Tampered 仍可支持总体 Fake。PIM 未测量，但 TruFor 的高响应已足够支持局部 Tampered，无需补测。两者测量不同问题，分别说明各自贡献：PROBE 用于整图真伪，TruFor 用于局部编辑。
- 新独立 synthesis（471 chars）：
  > 该图像整体视觉上呈现为砖墙背景上嵌有“ann”“ra”字母与一朵向日葵，但经专家检测，其局部存在明显编辑痕迹。PROBE检测整图AI生成嫌疑较低（原始分数0.2503，属较低档），但不足以支持整体为真实；TruFor则明确指出局部存在高响应异常（图级分数0.7992），其高响应区域集中于向日葵及“ann”“ra”所在区域，与原图中该区域形状规整、颜色鲜艳、边缘平滑、与砖墙粗糙纹理不完全匹配的视觉特征高度吻合，符合局部添加或替换的编辑特征。可靠性图显示该区域可靠性中等（0.43–0.51），虽未达强档，但结合响应强度与内容一致性，仍足以支持局部编辑结论。三处局部候选区域（覆盖向日葵及字母）均显示高响应，且与原图内容重合，形成区域印证。PIM未被调用，因其仅提供异常图而无可靠性图，且TruFor已提供足够证据支持局部Tampered。最终裁决为“Fake”，因局部编辑已足以推翻整图真实性的判断，且编辑痕迹明确、证据充分。需注意，该结论基于当前检测工具与图像内容，未涉及图像生成过程或原始拍摄信息，无法排除其他生成方式或后期处理可能性。
- 新 synthesis 自动检查：无缺陷/警告。
- 旧 synthesis 自动检查对照：[defect] internal_id_or_tag_leak：出现内部 ID/候选编号或协议标签；[defect] copied_from_report：与冻结 report 的 6-gram 重叠率 0.86，疑似机械照搬；[defect] copied_from_reasoning：与冻结 reasoning 的 6-gram 重叠率 1.00，疑似机械照搬

### 10. `eb_gen_024_cat__edited`
- 真值：总体 Fake / 局部 Tampered；旧对照来源：`focus8_14139`。
- 旧：Fake/Tampered（certainty=High），路径 probe > trufor > pim，调用 3，轮次 6，tokens 2089，截断 0，格式重试 0，耗时 124.65s。
- 新：Fake/Tampered（certainty=Medium），路径 probe > trufor，调用 2，轮次 5，调查 tokens 5829，截断 2，格式重试 2；调查 253.476s + synthesis 15.248s = 268.829s；synthesis 状态 completed，input/generated=8752/339，截断=False，冻结字段保持=True；新 evidence_check=pass。
- 首次分歧（调查动作序列）：第 1 个 gpt 动作 旧 `verdict:Fake/Uncertain/High` → 新 `verdict:Fake/Uncertain/Medium`。Independent synthesis runs only after the verdict is frozen and cannot affect the investigation calls, labels, turns or stats; any investigation-path/label change is attributable to the investigation-stage change (removing synthesis from the verdict schema/guidance and removal of synthesis-missing rewrite feedback) plus run-level nondeterminism, not to the synthesis call.
- 旧 report：工具状态：已测量 probe(E-048416eefb)、trufor(E-1193a6a5c6)、pim(E-8aad6de6aa)；失败 无；未调用 无。 整图AI生成，局部编辑支持，总体Fake。
- 新 report：工具状态：已测量 probe(E-048416eefb)、trufor(E-1193a6a5c6)；失败 无；未调用 pim。 整图AI生成嫌疑高（PROBE分数0.8938，高档），支持整体Fake；局部TruFor检测到高响应区域（c1，bbox[17,0,973,670]），响应明显、可靠性中等，原图无具体结构可解释，支持局部Tampered。
- 旧 synthesis（99 chars）：
  > 整图PROBE高分（0.8938）支持Fake，局部TruFor c1候选（[17,0,973,670]）响应0.798（区域响应明显）支持局部Tampered，PIM已测但无同区支持，不影响结论。
- 新独立 synthesis（507 chars）：
  > 该图像整体呈现为AI生成的合成画面，其核心证据来自两个工具的检测结果：整图层面的PROBE判别器给出0.8938的高分，明确指向AI生成嫌疑；局部层面的TruFor检测在覆盖全图主要区域（猫、蛋糕、地毯等）的热区中，发现异常响应值0.798，可靠性0.435，虽未达“强候选”标准，但响应强度显著，且原图中该区域无任何可解释的结构或边界特征，支持局部编辑的结论。图像中三只猫与蛋糕的组合在视觉上虽具真实感，但其纹理、光影与边缘过渡存在AI合成常见的“过度平滑”与“非自然细节”，尤其在猫的毛发与蛋糕装饰的微观结构上缺乏真实拍摄的随机性与物理一致性。TruFor的异常图与可靠性图在该区域呈现红黄高响应与中等可靠性，与原始图像内容高度重合，进一步佐证局部内容被生成或替换。尽管图像未见明显水印或篡改痕迹，但其整体生成痕迹与局部编辑热区的证据链已足够支撑“整图Fake、局部Tampered”的最终裁决。需注意的是，当前证据未调用PIM，且TruFor的可靠性值中等，结论确定性为“中等”，意味着存在未被覆盖的潜在不确定性，如生成器类型、后处理影响或局部编辑的精确范围等，仍需结合更多上下文或更高分辨率检测进一步验证。
- 新 synthesis 自动检查：无缺陷/警告。
- 旧 synthesis 自动检查对照：[defect] internal_id_or_tag_leak：出现内部 ID/候选编号或协议标签；[warning] length_out_of_target：中文正文 35 字，偏离约 200–400 字目标

### 11. `columbia__canong3_kodakdcs330_sub_13__edited`
- 真值：总体 Fake / 局部 Tampered；旧对照来源：`focus8_14139`。
- 旧：Fake/Tampered（certainty=High），路径 probe > trufor > pim，调用 3，轮次 4，tokens 3500，截断 1，格式重试 1，耗时 151.1s。
- 新：Fake/Tampered（certainty=High），路径 probe > trufor，调用 2，轮次 4，调查 tokens 1642，截断 0，格式重试 0；调查 77.143s + synthesis 12.36s = 89.548s；synthesis 状态 completed，input/generated=5341/292，截断=False，冻结字段保持=True；新 evidence_check=pass。
- 首次分歧（调查动作序列）：第 1 个 gpt 动作 旧 `call:trufor` → 新 `verdict:Uncertain/Uncertain/Medium`。Independent synthesis runs only after the verdict is frozen and cannot affect the investigation calls, labels, turns or stats; any investigation-path/label change is attributable to the investigation-stage change (removing synthesis from the verdict schema/guidance and removal of synthesis-missing rewrite feedback) plus run-level nondeterminism, not to the synthesis call.
- 旧 report：工具状态：已测量 probe(E-12f5a9e0d3)、trufor(E-63ef6027cc)、pim(E-a02a6b61d9)；失败 无；未调用 无。 图像整体为真实拍摄的可能性较高，但局部编辑的可能性较高。图像中显示器与植物的交界处存在明显的拼接痕迹，边缘处有不自然的过渡和阴影缺失，TruFor 和 PIM 的高响应区域均指向该区域，表明该区域存在局部编辑。因此，可以判断图像为 Fake，且存在局部编辑。
- 新 report：工具状态：已测量 probe(E-12f5a9e0d3)、trufor(E-63ef6027cc)；失败 无；未调用 pim。 图像整体真伪倾向 Real，但局部编辑可能性高，TruFor 工具检测到高响应区域（响应 0.946，可靠性 0.924）位于图像右侧植物区域，与原始图像内容不一致，疑似后期拼接或合成，支持局部 Tampered，因此总体为 Fake。
- 旧 synthesis（174 chars）：
  > 图像整体为 AI 生成的可能性较低，但局部编辑的可能性较高。图像中显示器与植物的交界处存在明显的拼接痕迹，边缘处有不自然的过渡和阴影缺失，TruFor 和 PIM 的高响应区域均指向该区域，表明该区域存在局部编辑。PROBE 的低分结果表明图像整体为真实拍摄的可能性较高，但局部编辑的可能性不能排除。因此，可以判断图像为 Fake，且存在局部编辑。
- 新独立 synthesis（452 chars）：
  > 该图像整体视觉上呈现为真实拍摄场景，左侧显示器界面与右侧植物区域在光照、阴影和透视上看似自然衔接，但经专业工具检测，其右侧植物区域存在明确的局部编辑痕迹。TruFor 工具在该区域检测到高响应（0.946）与高可靠性（0.924）的异常信号，覆盖图像约50.6%，其响应图与可靠性图均显示该区域为高置信度异常区，且与原始图像内容不一致——植物纹理与背景模糊度不符合自然成像规律，边缘过渡生硬，与左侧显示器的光照环境不协调。尽管PROBE工具给出的整图真伪分数极低（0.0001），支持整体为真实来源，但该分数仅反映整图生成嫌疑，无法排除局部篡改。TruFor的高分与高可靠性候选明确指向植物区域，其异常响应与原始内容的矛盾已足够支持“局部Tampered”结论，因此整体裁决为“Fake”。由于局部编辑证据已足够充分，无需调用PIM工具进行二次验证。该结论基于现有证据，未发现其他区域存在独立异常或同区印证，但图像左侧显示器区域因未被检测工具覆盖，其真实性未被质疑，整体裁决聚焦于右侧植物区域的局部编辑。
- 新 synthesis 自动检查：无缺陷/警告。
- 旧 synthesis 自动检查对照：[defect] copied_from_report：与冻结 report 的 6-gram 重叠率 0.72，疑似机械照搬；[warning] length_out_of_target：中文正文 136 字，偏离约 200–400 字目标

### 12. `genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95`
- 真值：总体 Fake / 局部 Not tampered；旧对照来源：`batch1_14138`。
- 旧：Uncertain/Not tampered（certainty=None），路径 probe > trufor，调用 2，轮次 5，tokens 1565，截断 0，格式重试 0，耗时 71.98s。
- 新：Uncertain/Uncertain（certainty=None），路径 probe > trufor，调用 2，轮次 5，调查 tokens 1350，截断 0，格式重试 0；调查 65.432s + synthesis 12.819s = 78.258s；synthesis 状态 completed，input/generated=2390/337，截断=False，冻结字段保持=True；新 evidence_check=pass。
- 首次分歧（调查动作序列）：第 3 个 gpt 动作 旧 `verdict:Uncertain/Not tampered/Low` → 新 `verdict:Uncertain/Uncertain/Low`。Independent synthesis runs only after the verdict is frozen and cannot affect the investigation calls, labels, turns or stats; any investigation-path/label change is attributable to the investigation-stage change (removing synthesis from the verdict schema/guidance and removal of synthesis-missing rewrite feedback) plus run-level nondeterminism, not to the synthesis call.
- 旧 report：工具状态：已测量 probe(E-cfa59f182f)、trufor(E-828e0e3a11)；失败 无；未调用 pim。 图像整体真伪和局部编辑均无法确定，PROBE 分数位于中间区间，不足以支持整体 Fake 或 Real，且 TruFor 未发现强局部响应，不构成局部编辑证据。
- 新 report：工具状态：已测量 probe(E-cfa59f182f)、trufor(E-828e0e3a11)；失败 无；未调用 pim。 图像整体真伪判断为 Uncertain，因 PROBE 分数仅提供弱方向信号，未达强支持区间，且 TruFor 未检测到局部编辑。图像内容虽具生成特征，但亦可能为真实拍摄，缺乏明确证据。
- 旧 synthesis（215 chars）：
  > 图像整体真伪无法确定，PROBE 分数 0.513234 位于中间区间，仅提供较弱方向信号，不足以支持整体 Fake 或 Real。TruFor 局部篡改检测分数为 0.141425，远低于其诊断阈值 0.5，未发现强局部响应，不构成局部编辑证据。图像缺乏真实拍摄的环境和细节，但无足够证据支持局部编辑或整体 AI 生成。由于 PROBE 未达到强生成嫌疑区间，且无局部工具测量结果支持局部编辑，整体结论仍为 Uncertain。
- 新独立 synthesis（547 chars）：
  > 该图像呈现为一条弯曲的金色物体，表面具有金属光泽与柔和阴影，背景为纯白，视觉上无明显拼接或异常边缘。PROBE 整图判别器输出分数 0.5132，位于 [0.4, 0.6) 中间区间，仅提供弱方向信号，不足以支持“AI生成”或“真实拍摄”的明确结论；TruFor 局部编辑检测分数 0.1414 低于其诊断阈值 0.5，且未检测到任何高响应区域（anomaly_peak=0.1722，high_response_fraction=0.0000），表明无局部篡改证据。TruFor 的可靠性图（红）显示整体高置信度（confidence_mean=0.9764），但其异常图（蓝）未呈现任何高响应区域，说明模型在该区域未识别出编辑痕迹。图像内容单一，无复杂纹理或结构，缺乏可被编辑的局部特征，也无明显生成痕迹，但其形态与光影仍可能暗示合成或AI生成。由于PROBE未达强支持区间，且无局部编辑证据，当前证据不足以支持“Real”或“Fake”，局部状态亦为“Uncertain”。因此，整体结论仍为“Uncertain”，确定性为 null。该图像未触发任何局部疑点，且未调用PIM专家，故无其他独立证据可补充。结论受限于工具输出的弱信号与缺乏明确编辑痕迹，无法排除真实拍摄或AI生成的可能性。
- 新 synthesis 自动检查：
  - [warning] `evidence_field_name_leak`：出现证据包/测量内部字段名，面向用户正文宜改为自然语言（['confidence_mean', 'anomaly_peak', 'high_response_fraction']）
- 旧 synthesis 自动检查对照：[defect] copied_from_reasoning：与冻结 reasoning 的 6-gram 重叠率 0.94，疑似机械照搬；[warning] length_out_of_target：中文正文 134 字，偏离约 200–400 字目标

