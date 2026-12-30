# §14.204 解释质量、证据支撑与定位一致性离线评价协议

- 生成日期：2026-12-30
- 范围：仅复用冻结 `dataset/benchmark2000_v1/` 与已有 G（自主深判 B2）、I（FakeVLM）、J（FakeShield）records/traces/原始回答/专家证据/预测区域/掩码/GT；不重新运行任何模型/专家，不修改正式 Base `ff2f5370`、正式评测成绩、A–J 历史产物或统一工作台。
- 所有自动字段均为**可复现规则代理**，不是人工解释正确率；人工审核字段与 AI 预审意见分别标记，不混同。

## 1. 数据与分母约定

- 全量 2000：按 `sample_id` 关联；真值 R800/G400/T650/E150，Real800/Fake1200，局部 Tampered800/Not tampered1200。
- 定位冻结口径：edited800；primary783（排除 Columbia 弱边界14与 IMD2020 歧义3）；Columbia弱边界14、IMD2020歧义3、mask_kind（none1200 / exact_pixel_binary393 / exact_pixel_3level92 / exact_pixel_request_region210 / polygon_rasterized91 / weak_boundary_edgemask_rgb14）与直接像素485/请求编辑210/polygon91 单列；不将弱边界/请求区域/polygon 混同为精确像素 GT。
- **G**：主解释对象为面向用户的 `synthesis`；`report`、`reasoning` 仅作内部阶段诊断；无 synthesis 的样本（`synthesis_status != completed` / 空）单列，绝不以 report/reasoning 静默替代。G 最终正式裁决/标签/预测区域由既有 `utils.eval_metrics.project_prediction` 投影（accepted 才计 formal；原始提交另存 raw），定位输出为 `suspicious_regions` bbox（归一化 0..1000，[y0,x0,y1,x1]），不是 J 的像素掩码；正式预测能力沿用 §14.200 结果，不拿 TruFor/PIM 原始热图替代 G 最终定位。
- **I**：主解释=`response_official`（缺失时回退 `generated_text`/`full_decode` 并在记录注明）；既有官方解析标签；无原生局部标签、无定位/掩码；所有定位相关指标为 N/A，不人为赋予局部或预测掩码。
- **J**：主解释=`raw_output`（DTE-FDM 官方问题回答，含 decision span 与 Judgment basis；解析标签沿用既有版本化解析器）；定位路由/输入/输出/掩码取 localization records；MFLM 原始输出仅 `[SEG]` 片段，不当作自然语言解释；状态严格区分 `skipped_official_not_tampered`、`valid_nonempty_mask`、`empty_mask`、`no_seg_no_valid_seg`、`localization_inference_failed`、`postprocess_failed`（本轮后四类除 empty_mask14 外为 0）。
- 缺失/跳过/N/A/SF：每张表均列出分母、有效解释数、无 synthesis/缺失、跳过、弃权、系统失败；条件指标不得与覆盖率不同的全量指标直接排名。

## 2. 解释质量统一维度（G/I/J 共同）

对 G synthesis、I response、J DTE 原始回答分别运行同一套双语规则（`scripts/explanation_consistency_14204_common.py`）：

1. **完整性**：显式总体判断（由解释文本本身解析，G 逐句识别总体判断，I 识别官方标签句，J 用既有解析器且仅接受显式最终判断）；具体图片内容（对象/场景词）；具体可疑对象或区域（对阳性结论要求肯定异常提及含对象或可解析局部位置；对真实/未篡改结论允许“未发现异常/真实拍摄”的充分阴性说明）；异常/正常现象描述或判断依据；标记仅标签/套话、空泛、重复、截断、不可解析。同时输出 `explicit_local_judgment` 与 `explicit_any_judgment` 以便区分“仅给局部结论未复述总体”的情况。
2. **内容具体性**：具体对象词（person/face/body/document/text/animal/plant/nature/building/vehicle/product/food/activity 等双语词典，属性词纹理/颜色不计为具体对象）+ 场景关系词 + 通用鉴伪术语；分为 `label_only_or_boilerplate` / `generic_forensic_only` / `specific_object_only` / `specific_object_and_location` / `specific_object_and_evidence` / `specific_object_location_and_evidence` / `location_only` / `vague_or_other`。真实图片的合理阴性说明单独统计充分性，不强制指出可疑区域。
3. **依据类型（允许多标签）**：`lighting_shadow_reflection`、`edge_contour_blending`、`texture_noise_compression_clarity`、`geometry_perspective_proportion_spatial`、`human_face_anatomy`、`text_document_layout_semantics`、`scene_logic_object_relation`、`expert_measurement_forensic_evidence`、其他（未命中任何类型的非空解释）。分别统计全解释依据与肯定异常句依据。
4. **模板化/重复性**：
   - 原始文本：规范化（小写、空白、标点/数字→占位）后全文本重复率、唯一率、句/词重复、异常字符、截断；
   - 去模板文本：I 去除 `This is a fake/real image` 标签句、`The image exhibits underlying characteristic inconsistencies...` 固定套话及乱码 `Ъ`；J 去除 `Whether the picture has been tampered with / Description...`、`Judgment basis` 固定表头及固定判断/相机模板句；G 去除固定报告引导语（专家检测结果显示/综合来看）与工具 ID/数值占位；再统计跨图重复、高频分句（同一规范化句级片段出现在≥5 个不同样本的占比）、成对字符 4-gram Jaccard（固定种子抽 3000 对）、按数据集/内容分层的唯一率。
   - 口径说明：句级高频分句指标对 J 为0（其每条完整句多含具体对象/场景，故全句唯一），这**不代表 J 无模板**；另在 segment/lighting 级独立统计固定的 `lighting the lighting on the tampered area does not match the rest of the image` 等子句重复次数（如157次）与通用 lighting 无对象/位置分句率（56.55%），并在报告表2及正文中并列说明。
   - 单独核对 lighting/shadow：全文本命中率、去模板分句命中率、以及“只含光照/阴影/纹理等通用词且无具体对象/位置”的通用模板分句率。
   - 不按字符长度/词数/关键词命中率给三组排综合名次。

## 3. Explanation–GT / Explanation–Prediction / Prediction–GT 三维评价

### 3.1 逐句提取

- 句子按中英文句末标点/换行/项目符号切分（`common.split_sentences`）；对同一句内含有转折/对比的表述，用最终转折子句与否定/排除词上下文判定该句极性（`analyze_segment` 的 contrast-aware final-clause polarity），不把“虽然…但是…”中的让步子句误当肯定异常，也不把否定/假设/排除片段计为肯定异常。
- 每片段记录：原文、字段来源、句序号、对象词（canonical+原文命中）、方位词（canonical+原文命中）、依据类型、异常词、语气：
  - `affirmative_abnormal`：明确肯定异常/篡改/编辑痕迹且无否定/假设/排除；
  - `negated_no_abnormal`：含否定（no/not/without/未见/未发现/无明显/无法确认等）；
  - `excluded_or_non_edit`：明确排除/自然结构解释/而非人为等；
  - `uncertain_or_hypothetical`：条件/假设/可能/可能原因/疑似/无法确认等；
  - `descriptive_only`：仅描述画面/对象/属性，无异常或判断。
- 特别防止把“左侧人物未见异常”当作左侧篡改；否定/假设/排除片段不计入肯定异常区域。
- 方位词：复合方位（左上/右上/左下/右下/上中/下中/左中/右中）优先于单一方位；左/右/上/下/中央/前景/背景；前景/背景仅记深度，不映射坐标。多方位且存在对侧（左右/上下/对角）→ `multi_region=True`，重叠约束为空→冲突标记；兼容多方位→并集（spanning），不静默丢弃。方位允许区域在 64×64 归一化栅格上定义（左 x<0.5、右 x≥0.5、上 y<0.5、下 y≥0.5、中央 0.25≤x,y<0.75、四象限角、上中/下中/左中/右中对应带）。

### 3.2 空间一致性代理

- 仅对 `affirmative_local_abnormal` 且含可映射局部方位、无冲突的提及计算；纯对象无方位、仅前景/背景、否定/假设/排除、全图异常不计入“可评价局部空间代理”，但记录原因和覆盖率。
- 对 GT 掩码/预测掩码下采样到 64×64 二值栅格（bilinear>0）；G 预测用 accepted `suspicious_regions` bbox 并集栅格；官方 IoU/hit 仍沿用既有正式逐图结果（Prediction–GT 不重算代替）。
- `containment = |允许区域 ∩ 目标区域| / |目标区域|`；`allowed_fill = 交集/允许区域`。判定：**明确一致** containment≥0.60；**部分一致** 0.20≤containment<0.60；**明显矛盾** containment<0.20。
- 多区域提及 (opposite sides) 与横跨中心+侧边提及保留并标 `mention_multi_region/spanning`；目标掩码面积>50%、多预测区域或 truth `mask_multi_region` 标 `caution_large_or_multiregion`；报告全部结果并单列 caution 子集，强调方位代理不能替代像素 IoU，也不以单纯质心代替大面积/多区域评估。
- 样本级取可靠提及的最佳状态（consistent > partial > contradictory），同时保存 `any_consistent/any_partial/any_contradictory/mixed/max_containment`。
- **A. Explanation–GT**：edited 样本用 truth mask（若存在）；R/G 无编辑真值允许合理阴性说明：明确肯定局部异常→`contradicts_gt_no_edit`，否定→`consistent_negative`，仅描述→`no_claim`。I 仅在文字明确描述局部异常位置时做辅助；无方向/对象不足不给结论；g 的 GT 评价分母与可评价覆盖率明确列出。
- **B. Explanation–Prediction**：G/J 进行。目标=模型自己的最终预测区域（G accepted bbox；J valid_nonempty_mask 掩码；空/跳过/失败=无预测）。比较规则同上；另输出关键组合：
  - `text_negative_but_prediction_present`（文字否定/未发现异常但产生有效预测区域/掩码）
  - `text_affirmative_but_no_prediction`（文字指出明确篡改但无预测/空掩码/跳过）
  - `affirmative_global_vs_prediction`、`affirmative_object_only_not_spatial`、`uncertain_with_prediction`、`consistent_negative_no_prediction` 等。
  - **I Explanation–Prediction 与 Prediction–GT 均 N/A**。
- **C. Prediction–GT**：复用 §14.200/§14.203 正式定位指标（primary783、edited800、条件进入/有效掩码、mask_kind子集等），不修改原定义。

### 3.3 典型组合（自动代理；语义正确性需人工）

输出 2×2 交叉（解释 GT 一致/矛盾/不可判 × 预测 GT 命中/IoU≥0.1 与否/无预测）、以及文字阴性但有效预测、文字阳性无预测、解释-预测一致但二者均偏离 GT、无法自动判断；明确标注语义层面“正确/错误”需视觉审核。

## 4. FakeShield 94 条路由异常审计协议

- 定义异常：DTE 解析 `unified_overall=Real`（文字阴性）且官方精确子串 `has not been tampered with` 不在原始输出中，因此官方路由进入 MFLM。
- 逐条输出：原始 decision span、完整 raw、解析规则、官方路由、MFLM actual full input/description/question/raw output/mask 状态、truth、GT/Pred bbox/mask IoU、像素指标。
- 人工可复核脚本文本分类（独立复算）：`negative_expression_missing_fixed_phrase`（真实阴性但未命中固定短语）、`negated_camera_direct_illustration`（如 “digital illustration rather than a photograph taken directly by a camera” 等否定直拍/数字插画表达）、`conditional_or_hypothetical_decision`、`parser_misclassification_other`；并核对 MFLM 输入是否含固定预设 `This photo has been tampered.` 与 DTE 原文冲突。
- 反事实（仅用既有输出，不生成新掩码、不覆盖 §14.203 正式成绩）：
  - **S0 官方机制**：原样；
  - **S1 DTE解析标签反事实**：解析阴性样本直接跳过定位（94 条按解析标签均跳过；其余保持原路由/输出/掩码）；
  - **S2 6条否定直拍/插画歧义敏感性**：把 6 条解析歧义样本按“非相机直拍/非真实照片”处理为篡改阳性（保留其既有 masks 进入定位），其余 88 条按阴性跳过；另报告仅标签修正（不改掩码）的影响。
- 每个场景在全量2000与 primary783 上计算：统一总体 Acc/混淆、局部文字 P/R/F1、局部掩码严格 P/R/F1 与未编辑 FP 数、定位 bbox/mask IoU、hit bbox/mask、预测Any；给出相对 S0 的差值；单独报告 94 子集和 23 条真实编辑（T/E）的 Mask IoU/零交集/最高值等，与本地预审数字独立核对。

## 5. G 专家证据可追溯性与阶段传递审计

- 数据源：G records + 每条 trace 的 `evidence_chain`、`metadata`、`final_verdict`，既有 `evidence_audit`、`spatial_evidence_audit`、`candidate_adoption_audit_summary`、`verdict_validation`，以及 §14.200 的 `expert_adoption_analysis.csv`（只读对照）。
- 独立检查项（逐图 + 聚合）：
  1. 工具引用存在性：`executed_order` / trace evidence sources / evidence_audit measured flags 三方一致性；synthesis/report/reasoning 中提及的工具与实测集合；复用 `utils.evidence_ledger.Ledger.from_session(...).findings` 检查未调用写成已测量、已测量写未测量、数值/方向/归属错误，并独立做工具提及/否定上下文规则核验。
  2. 数值/位置/候选引用：抽取 synthesis/report/reasoning 中的专家数值及上下文，对照 trace evidence_chain 的 raw_metric/strength、candidate mean_response/reliability/area_fraction/map_stats、规则阈值；统计可支持/不可支持（标注约数与阈值）；引用 E-证据ID/c编号/bbox 是否存在于 evidence_audit/evidence_chain；位置方位词与最终区域/候选区域方位是否一致。
  3. 最终定位来源：accepted suspicious_regions 每个 reason 的 bbox 与 evidence_audit 候选 bbox 的 IoU/精确匹配、候选来源、evidence ID 是否存在且属于该候选工具；区域 reason 数字是否与该候选 mean_reliability 匹配；synthesis 方位/对象与最终区域方位是否一致。
  4. 跨专家/位置合并：evidence_audit 多来源候选的 per_source bbox 重合度；spatial_evidence_audit 关系类型；已有 findings 的 `evidence_candidate_mismatch`、`requested_region_*`、`low_response_in_claimed_region` 等独立复算/核对。
  5. 强/弱证据：依据 candidate_adoption_audit_summary 与 evidence_audit candidates 独立统计强候选总数、被采纳、未采纳（按候选级与样本级）；weak/no strong 但 final tampered；与既有 `expert_adoption_analysis.csv` 的 strong_not_adopted/weak_over_adoption/visual_expert_conflict 交叉核对；对“强证据被视觉解释直接否决”“弱证据被写成强支持”输出自动代理计数及示例（不冒充语义人工审核）。
  6. reasoning→report→synthesis 传递：逐阶段抽取工具名、依据ID/候选ID、数值集合（带容差归并）、方位词集合、对象域、显式结论/局部判断；统计关键工具/依据丢失、位置变化、数值变化、新增无来源事实（新工具/新证据ID/新候选/新数值不在证据链/上一阶段）、结论前后矛盾（显式阶段结论与最终 formal verdict 或彼此冲突）；report/reasoning 缺失单列。
- I/J 无独立专家证据链：证据可追溯性指标 N/A；不把缺少工具调用计为解释错误。

## 6. 审核子集与人工/AI 预审

- **代表随机集 200**：固定 seed=14204，分层配额 R80/G40/T65/E15；先按真值组内尽量覆盖 18 个数据集与 6 个内容类别（贪心覆盖后固定种子补足）；输出 member 标记与权重说明；只用于代表性视觉审核，不与典型问题集混合计算总体人工质量。
- **典型问题集**：收录全部 94 条路由异常 + 类别：高定位 IoU 但解释代理异常/阴性文本、解释明确但定位错误/无预测、文字与预测区域明显矛盾、深判强证据未采纳、synthesis-原始证据不一致（Ledger finding 或独立无来源事实）、三组结论明显分歧、三组解释各自良好代表。各条记录类别/case 原因；与随机200重叠时单独标记，不因入选典型集改变随机集统计。
- **AI 预审**：由当前 Claude Code 直接查看部分典型样本原图（明确记录观察依据），仅标记 `ai_pre_review`，不冒充独立人工审核；人工评分字段全部留空 pending。评分字段：图片内容描述准确性、异常对象识别准确性、空间位置准确性、判断依据合理性、解释与最终结论一致性、解释与预测区域一致性、无依据事实/明显幻觉，均 0/1/2 或 N/A，档位定义：0=明显错误/虚构，1=部分正确/含糊/不可核验，2=准确且具体，N/A=不适用或未审核；另有人工备注列。

## 7. 增量审核数据包 `review_delta/`

- 以 `sample_id` 关联，不重复制作完整 2000 工作台；提供 JSON 与 file:// 可直接 `<script>` 加载的 JS（`window.REVIEW_DELTA_14204_*`）+ 关键 CSV + 字段说明 + 资源路径映射 + ZIP/SHA256。
- 内容：每样本 G/I/J 解释质量与一致性代理、逐句 mentions（对象/位置/依据/原文/字段/语气）、GT/预测区域方位代理统计、94 路由审计、G 证据引用/传递审计、随机200/典型问题集标记、AI 预审意见、空白人工评分表；原图/GT/J 预测掩码/专家热图引用既有统一工作台与 J 工作台相对路径；仅对需要审阅且 G 有最终区域/典型案例生成 G 最终区域叠加增量图（不重复原图），并给出映射。
- 原统一 A–J 工作台文件不修改；ZIP 不包含原图/原专家热图，只包含增量数据/JS/CSV/说明及必要 G 叠加资源。

## 8. 统计

- 描述统计给出分母、缺失/N/A/跳过/弃权/SF；同一批可评价样本的三组比较采用配对 McNemar 精确检验（二值）与配对 bootstrap 95%CI（2000 次，固定种子 14204）；连续量用配对 bootstrap；不同覆盖率条件指标不直接排名。
- 不构造缺少依据的综合解释质量总分；表1–表9按“自动统计/规则代理/人工待审”分栏。配对检验仅使用同图共同可用样本（例如 G 无 synthesis 的37条在解释质量配对中不参与，故G-I/J质量配对n=1963；primary783的G-J配对n=769=783−14条G无synthesis）；各表单的分母仍按实际各自样本列明，不将缺失静默归为错误。
- 分析脚本与单元测试可复现：`scripts/explanation_consistency_14204_common.py`、`scripts/test_explanation_consistency_14204.py`、`scripts/analyze_explanations_14204.py`、`scripts/audit_j_route_14204.py`、`scripts/audit_g_evidence_14204.py`、`scripts/build_review_delta_14204.py`、`scripts/render_report_14204.py`、`scripts/finalize_docs_14204.py`。
