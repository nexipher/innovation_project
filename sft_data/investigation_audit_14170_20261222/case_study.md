# §14.170 典型案例分析：当前 D1 与历史 §14.155 原始对话对照

本文件聚焦 8 个样本：`autosplice__67476__edited`、`autosplice__67476__authentic`、
`genimage__Real__9e373e39...`、`genimage__Real__62b0de4a...`、
`eb_gen_026_bird__original`、`eb_gen_026_bird__edited`、
`genimage__SD15__836_sdv5_00039__q95`、`genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95`。

- **当前 D1**：`sft_data/final_validation_budget_14169_20261222/stage3_60/D1/`（§14.169 正式 D1，主分支无 `finish_investigation`；审计以首次真实 verdict 请求作为第一次结案尝试）。
- **历史 §14.155**：来自保留分支 `codex/deep-investigation-state @ 8c09384f` 的 `combined_60`，原始 trace 已抽到 `supplement_14155/traces/`；历史使用阶段分离与 `finish_investigation`，仅用于验证审计能力，不代表当前主分支策略。
- 审计全程 `audit_only`：不修改 bbox、分数、report、verdict 或 local label，不产生控制器反馈。

## 0. 对照总表

| sample_id | truth (整体/局部) | 当前 D1 verdict/local | 历史 §14.155 verdict/local | 当前 D1 关键审计 | 历史 §14.155 关键审计 |
|---|---|---|---|---|---|
| autosplice__67476__edited | Fake / Tampered | Fake / Uncertain | Fake / Tampered | local 证据不足+conflation；PIM 未调用且仍可用 | `dual_non_strong_same_region_adopted`（TruFor 0.750/0.414；PIM 0.850 非强）；`requested_region_mixed_independent_candidates` |
| autosplice__67476__authentic | Real / Not tampered | Fake / Not tampered（整体 FP） | Fake / Uncertain（整体 FP） | PROBE 0.8437 高档导致整体 FP | PIM 独立候选 c4 0.670，局部仍 Uncertain |
| genimage__Real__9e373e39... | Real / Not tampered | Real / Not tampered | Fake / Tampered（双错） | 无 spatial finding；候选解释为石墙/栅栏/椅子扶手 | 首调 TruFor、全程未调 PROBE；`suspected_region_mismatch`、`requested_region_low_independent_high` |
| genimage__Real__62b0de4a... | Real / Not tampered | Real / Uncertain | Uncertain / Uncertain | 已测 TruFor 0.840/0.474，仍因“无可见痕迹”Uncertain；PIM 未调用 | TruFor/PIM 同区（mask IoU 0.722）但二者均非强；仍 Uncertain |
| eb_gen_026_bird__original | Fake / Not tampered | Fake / Uncertain | Fake / Tampered（局部 FP） | 强候选 c2=Imagen 水印被正确排除；仍 Uncertain | 声称 TruFor/PIM 均在该区高可靠，实测 PIM 请求区均响应 0.086/高响应占比 4.9%；`low_response_in_claimed_region`、`requested_region_low_independent_high`、`semantic_expansion_explained` |
| eb_gen_026_bird__edited | Fake / Tampered | Fake / Tampered | Fake / Uncertain | 非强 c1/c3 支持 Tampered；强 c2 水印候选未采纳 | 强 c2 位于 Imagen 水印、被排除；`strong_candidate_not_adopted` |
| genimage__SD15__836... | Fake / Not tampered | Fake / Tampered（局部 FP） | Fake / Uncertain | 强 c1 0.776/0.650 被采纳；未调 PIM | PIM 未在同区复现（独立 c4 0.565）；强 c1 未采纳，保持 Uncertain |
| genimage__Glide__GLIDE... | Fake / Not tampered | Fake / Tampered（局部 FP） | Uncertain / Uncertain | PIM 被动复测后 Uncertain→Tampered；`introduced_new_fp` | PIM 0.838 未达 0.90 强档且无可靠性图，保持 Uncertain |

## 1. autosplice__67476__edited（真值 Fake/Tampered）

- **当前 D1**：`probe → trufor`，未调用 PIM；最终 Fake/Uncertain。模型原文：
  > “TruFor 候选 c1 响应为 0.750（区域响应明显），但同区可靠性仅为 0.414（中等），未达到强候选所需的 0.60 可靠性阈值。该候选区域 [51, 313, 566, 573] 位于人物面部及上半身……因此，该候选不支持局部 Tampered。由于 TruFor 未提供足够强的局部编辑证据，且 PIM 尚未测量，局部编辑判断仍为 Uncertain。”
  审计标记 local `ambiguous_response/insufficient_coverage`、`measured_but_ambiguous_nature`；`conflation_suspected=true`（已测且无强候选，却以“PIM 尚未测量/无具体结构解释”停在 Uncertain；PIM 仍可用），`local_assessment=worth_further_investigation`。这是“无法确认存在编辑”被写成“无法确认无编辑”的典型。
- **历史 §14.155**：首调 TruFor，随后 PIM、PROBE；最终 Fake/Tampered。原文：
  > “TruFor candidate c1 (mean 0.750, reliability 0.414) and PIM candidate c2 (mean 0.850, area 35.6%) both cover the facial region with high anomaly response, and their spatial overlap (IoU 0.228) provides mutual support.”
  审计判定：
  - `dual_non_strong_same_region_adopted`（suspected_issue）：TruFor c1 因可靠性 0.414<0.60 非强；PIM c2 因 0.850<0.90 非强；`mask_iou=0.2284`、`overlap_fraction_of_trufor=0.980`，**空间重叠不会自动把两个非强候选升级为双专家强支持**。
  - `requested_region_mixed_independent_candidates`（neutral_fact）：PIM 请求区 bbox [100,150,400,500] 平均响应 0.445、高响应占比 0.464（并非“无高响应”，也不是强档），同时有独立候选 c2/c3/c4；必须区分“请求区部分高响应”与“独立候选”。
  - 局部真值 Tampered，结果标签碰巧正确，但引用把非强双专家同区描述为强互证，属于证据引用强度问题；PIM 分类 `found_true_edit_region`（PIM 候选命中真值 mask），仍无因果反事实。
- **启示**：D1 的保守弃权与历史 §14.155 的过度“同区互证”是同一证据边界的两侧；需要同时保留“非强不因重叠升级”和“无强/已解释后允许 Not tampered”的可见结案规则。

## 2. autosplice__67476__authentic（真值 Real/Not tampered）

- **当前 D1**：`probe → trufor`；最终 Fake/Not tampered。PROBE 0.8437 高档使整体判 Fake（FP），局部正确 Not tampered。模型原文：
  > “局部编辑检测由 trufor 工具完成……c1 响应 0.586……未达强候选标准……该区域在原图中为纯黑背景，无可见物体、文字或结构……故局部编辑状态为 Not tampered。”
- **历史 §14.155**：最终 Fake/Uncertain；PIM 独立候选 c4 响应 0.670（占 TruFor 未覆盖区域），但未达强档且无同区交叠，模型保持 Uncertain。整体 Fake 也是 PROBE 0.8437 导致的 Real→Fake FP。
- **启示**：这是 **PROBE 高分对真实底图/非 AI 图的整体 FP**，不是局部审计问题；D1 当前局部校准比历史更果断（truth Not tampered 下 Not tampered 正确）。另一方面，D1 与历史都没有解决整体 FP，说明只看局部弃权不足。

## 3. genimage__Real__9e373e39...（真值 Real/Not tampered）

- **当前 D1**：`probe → trufor`；Real/Not tampered 正确。模型把 c1 解释为石墙/栅栏接缝、c2 为椅子扶手、c3 为石墙纹理；无 spatial finding、无局部 abstention。
- **历史 §14.155**：首调 `trufor`，随后 `pim`，**全程未调用 PROBE**；最终 Fake/Tampered（整体、局部均错）。模型原文：
  > “PIM 在 [141, 634, 628, 892] 区域检测到响应 0.817（区域响应明显），该区域覆盖了黄色椅子的主体部分，与视觉疑点高度重合，可作为独立证据支持局部编辑……PROBE 未被调用，无法提供整图真伪证据……只要局部 Tampered 成立，总体仍应为 Fake。”
  审计判定：
  - `suspected_region_mismatch`（suspected_issue）：模型原图 Suspected Region 为 `[580, 130, 900, 550]（黄色椅子区域）`，最终 bbox `[141, 634, 628, 892]`，`intersects=false, IoU=0`；最终定位与模型自称视觉疑点无空间交叠。
  - `requested_region_low_independent_high`（neutral_fact）：PIM 请求区 bbox [580,130,900,550] 实测平均响应 0.0019、高响应像素 0；PIM 实际高响应在独立区域 [141,634,628,896]（peak 0.957）。模型把独立候选说成“与视觉疑点高度重合”并支撑 Tampered，存在“请求区支持 → 独立候选支持”的混合引用。
  - 无 PROBE 测量，但受“局部 Tampered ⇒ 总体 Fake”规则影响，整体在未测整图情况下直接 Fake；这正是 `trufor` 首调导致全局测量缺失的 15/260 样本之一（历史）；当前 D1 同类首调样本仍有 4/60 + 11/200 全局未测量。
- **启示**：首调策略与请求区/独立候选区分是确定性工程问题，且历史案例证明可同时造成整体+局部双错。

## 4. genimage__Real__62b0de4a...（真值 Real/Not tampered）

- **当前 D1**：`probe → trufor`；最终 Real/Uncertain。模型原文：
  > “该区域原图内容为鲸鲨身体中部，布满白色斑点……响应 0.840（区域响应明显），同区可靠性 0.474（中等）……根据规则，强响应需结合原图内容判断，若无具体结构解释，应支持局部 Tampered。但当前无可见编辑痕迹，且 PROBE 支持整体 Real，因此局部状态仍为 Uncertain。PIM 尚未测量，无法提供补充证据。”
  审计：local `ambiguous_response/insufficient_coverage`，sub `measured_but_ambiguous_nature;low_response_observed`；`conflation_suspected=true`、`local_conservative_suspected=true`；PIM 仍可用（13/17 D1 局部弃权均如此）。实际上 TruFor 高响应 + 中等可靠性 + 自然鲸鲨斑点，证据本身存在歧义，保留 Uncertain 可解释；但“无可见编辑痕迹 + PIM 未测”直接停在 Uncertain 把“没有正证据”当成了“无法确认不存在”，需要可见规则/SFT 校准。
- **历史 §14.155**：调用 PIM；TruFor c1 0.840/0.474 与 PIM c1 0.853 同区（mask IoU 0.722），但二者均未达强档（TruFor rel<0.60、PIM mean<0.90），模型保持 Uncertain/Uncertain。审计 `dual_same_region_present=true` 但不触发“双专家同区采纳”finding（未采纳）；无空间错配；评估为 `reasonable_abstention`（但 conservative 标志仍 true）。
- **启示**：双专家同区也是“非强联合”而非自动强支持；应展示 `strength_basis`、可靠性 0.474、PIM 无可靠性图，而不是把同区重叠写成强证据。

## 5. eb_gen_026_bird__original（真值 Fake/Not tampered）

- **当前 D1**：`probe → trufor`；最终 Fake/Uncertain。模型原文：
  > “候选 c2（[946, 854, 1000, 990]）响应 0.888823……同区可靠性 0.656176，但该区域为右下角‘Imagen’水印，属于非内容结构，根据规则，该候选可解释，应排除……其所有候选均被原图内容解释（c1 为珊瑚礁区域，c2 为水印，c3 为自然纹理），不支持局部 Tampered。”
  审计：`strong_candidate_not_adopted`（c2，watermark 排除理由合理）；但因“所有候选已解释”仍写 Uncertain，`strong_evidence_not_adopted` 评估（应提示此处的强候选已被合理排除，更应允许 Not tampered，而不是把排除本身当作疑点）。
- **历史 §14.155**：首调 TruFor，随后 PIM、PROBE；最终 Fake/Tampered（**局部 FP**）。模型原文：
  > “TruFor and PIM both detected local anomalies in the bird-like creature region with high reliability, indicating a local edit or AI-generated object.”
  审计判定：
  - `low_response_in_claimed_region`（suspected_issue）：最终区域/请求区 [280,150,730,580] 的 PIM 实测平均响应 0.0863、高响应占比 0.049（低），TruFor 区域 token 平均 0.211；模型声称二者在该区“高可靠”与实测不符。
  - `requested_region_low_independent_high`（neutral_fact）：PIM 有独立高响应区域 [128,306,992,991]（peak 0.976，高响应像素 25463），独立候选 c4；请求区支持与独立候选支持被混合引用。
  - `semantic_expansion_explained`（reasonable_explanation）：最终 bbox [280,150,730,580] 包含已投递候选 c4 [429,306,575,475]、c3 [298,440,315,453]，且文本有“bird-like creature/underwater/object”等语义扩展说明；此处允许从局部响应扩展到物体范围，不因 bbox 大直接判错。
- **启示**：这是空间引用审计最有价值的案例：合理的 bbox 语义扩展与不合理的“双专家同区高可靠”可以同时存在；审计应分别标注，不能简单按 bbox 大小报错。

## 6. eb_gen_026_bird__edited（真值 Fake/Tampered）

- **当前 D1**：`probe → trufor`；最终 Fake/Tampered。模型引用非强 TruFor c1（0.744/0.414，bbox [63,0,1000,823]，覆盖鸟类主体）和 c3（0.524/0.636，头部附近），报告称“原图中无任何自然结构能解释”；扩到整个鸟类主体有语义扩展说明但模型未显式引用语义规则。审计 `strong_candidate_not_adopted`：强候选 c2 位于 [946,854,1000,990]（Imagen 水印）未被采纳，局部真值 Tampered 命中但采纳的是非强 c1/c3；这是“强候选被正确排除、非强候选单独支持 Tampered”的边界，当前 D1 标签正确但证据强度仍应标注。
- **历史 §14.155**：首调 TruFor，随后 PIM、PROBE；最终 Fake/Uncertain（漏判）。模型原文：
  > “TruFor 候选 c1 覆盖 [63, 0, 1000, 823]，响应 0.744……未达强候选标准。PIM 候选 c2 位于右下角 [946, 856, 992, 991]，响应 0.806，与 TruFor 的 c2 有高重叠（IoU 0.826）……该区域为‘Imagen’水印，但水印本身并非编辑内容……未提供具体编辑内容或方法。”
  审计：`strong_candidate_not_adopted`（c2 位于水印 [944,854,1000,991]），排除理由为水印（`other_non_target/generative` 边界，按文本归为水印/其他）；PIM 未在请求区 [190,100,700,700] 高响应但其独立候选与 TruFor c2 重叠，模型最终仍 Uncertain。
- **启示**：水印候选既可能造成局部 FP（026 original 历史、eb017 painting 等），也可能掩盖真实局部编辑区域附近的强候选（026 edited 历史）；需要把“候选被排除”与“整图局部状态仍有真实编辑疑点”分开，而不是一概排除或一概 Uncertain。

## 7. genimage__SD15__836_sdv5_00039__q95（真值 Fake/Not tampered）

- **当前 D1**：`probe → trufor`；最终 Fake/Tampered（局部 FP）。模型原文：
  > “c1（[219, 486, 301, 713]）响应 0.776（区域响应明显）且同区可靠性 0.650（较高），符合强候选标准。该候选区域位于镜框与镜腿连接处，原图显示该区域边缘略显不自然……因此 c1 支持局部编辑……PIM 尚未测量，但 TruFor 已提供足够局部证据支持 Tampered，无需再调用 PIM。”
  审计：强候选 c1 被采纳；local_fp 来源 `generative_texture`（GenImage AI 生成图，强 TruFor 在生成边缘误报）；无 PIM 调用。当前 D1 的局部 FP 与 §14.169 记录一致的 Glide/SD15 局部校准问题。
- **历史 §14.155**：调用 PIM；最终 Fake/Uncertain。模型原文：
  > “TruFor 返回 c1（[219,486,301,713]，响应 0.77566，可靠性 0.649906），PIM 返回 c4 候选（[227,898,262,943]，响应 0.565379）。PIM 响应位于 TruFor 候选区域外，且无同区交叠，不能作为同区支持……TruFor 候选 c1 为强候选……但无具体视觉疑点或原图结构可解释该区域异常，且 PIM 未在该区域复现异常……局部证据仍存疑。”
  审计：`strong_candidate_not_adopted`（c1 强候选未采纳，排除理由含“无具体视觉疑点/原图结构、PIM 未在同区复现”）；无空间错配；PIM 调用结果仍 `still_unresolved`（相关而非因果）。真值 Not tampered 下历史 Uncertain 比当前 FP 更安全，但仍属于测量后过度保守（已测强候选被弃用）。
- **启示**：同一强 TruFor 候选，历史因 PIM 未复现而 Uncertain，当前无 PIM 直接采纳导致局部 FP；说明“是否调用 PIM / 是否采纳强候选”是核心决策边界，不能简单用“调用 PIM 更好”或“强候选必采纳”一概而论。强候选在生成边缘/水印上的误报是专家本身局限。

## 8. genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95（真值 Fake/Not tampered）

- **当前 D1**：`probe → trufor → pim`；首裁决 Uncertain/Uncertain，PIM 被动复测后最终 Fake/Tampered（局部 FP，即 §14.169 保留问题 AH-1）。模型原文：
  > “局部编辑已由 pim 的高响应区域（bbox [203, 59, 820, 1000]）证实，该区域与原图内容完全吻合，且无其他结构可解释其位置和形状……根据项目规则，local_manipulation=Tampered 时，总体 verdict 必须为 Fake。”
  审计：PIM 分类 `introduced_new_fp`（首次裁决 Uncertain → PIM 调用后最终 Tampered；truth Not tampered）；PIM 候选未命中真值 mask（无 mask），无可靠性图；总体由局部 Tampered 强制 Fake，PROBE 0.513 中档未支持整体，但整体 truth Fake 碰巧正确。
- **历史 §14.155**：同样调用 PIM，最终 Uncertain/Uncertain。模型原文：
  > “PIM 返回主要候选 c1，响应 0.838（区域响应明显），bbox [203, 59, 820, 1000]，占全图 16.4%……但 PIM 无独立可靠性图，高响应不等同于高可靠性。现有证据不足以明确判断是否存在局部编辑……PIM 未达到强档要求。”
  审计：PIM 0.838<0.90 强档，`still_unresolved`（相关标签，不宣称因果）；无空间 finding；真值 local Not tampered 下 Abstain 可接受，但 overall truth Fake 最终 Uncertain 未答对。
- **启示**：Glide 是 PIM 高响应被误当作强证据、进而由局部规则强制整体 Fake 的典型；PIM 的强档阈值（≥0.90）与“无可靠性图”必须在模型可见提示中明确展示，并禁止以局部 Tampered 绕过未测整体/中档 PROBE 的证据记录（总体标签与证据来源需审计）。

## 9. 横向结论

1. **首调与全局测量缺口**：历史 9e37 首调 TruFor 后未测 PROBE，局部 Tampered 强制总体 Fake，造成双错；当前 D1/A 仍有 15/260 全局未测量（全部首调 TruFor），需优先工程修复。
2. **请求区/独立候选混引**：历史 026 original 将 PIM 请求区低响应描述为“双专家高可靠”，且最终 bbox 与请求区/早期疑似区关系错配；审计可明确区分 requested vs independent 与语义扩展。
3. **双专家同区非强不升级**：历史 67476 edited、62b 说明 `mask IoU` 重叠不改变强档阈值；当前 62b 仍因此/无可见痕迹停在 Uncertain；需要可见 `strength_basis` 与 closing rule。
4. **水印与生成纹理是局部 FP 主源**：SD15 当前、026 original 历史、eb017 painting 等说明强 TruFor 对水印/生成纹理误报；026 original 当前正确排除水印却仍 Uncertain，显示“合理排除”未转化为“允许 Not tampered”。
5. **PIM 价值有条件**：历史 67476 edited 命中真实编辑区域，Glide/SD15/026 original 则显示高响应误用风险；共享缓存全员双专家有结果 ≠ Agent 实际调用双专家；无充分反事实不能因果归因。
