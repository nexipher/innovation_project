# §14.143 深判弃权专项诊断 — 33 张逐图对照表

本表对应 33 张图片：D 固定双专家总体+局部同时判对，G 自主深判局部终裁为 `Uncertain`。样本顺序按 §14.142 锁定 manifest 的 `order` 排列（#01–#33）。所有内容来自已有 records/traces 与专家证据，未修改运行时、未重新推理。

- 未编辑 28 张（局部真值 Not tampered）；编辑 5 张（局部真值 Tampered）
- 同调用路径（D/G 均 probe→trufor）21 张 = 未编辑 16 + 编辑 5；不同路径（G 额外调用 pim）12 张 = 未编辑 12 + 编辑 0
- 逐图完整原文（全部 model_calls/forced_calls/控制器 system 消息/审计轮次）见 `per_image_comparison.json`；紧凑数值见 `per_image_comparison.csv`。下面为总览表与逐图关键原文对照。

## 1. 33 张总览表

| # | 样本 ID | 真值（总体/局部） | 路径 | D 终裁（总/局） | G 首裁（总/局） | G 终裁（总/局） | G 总体结果 | TruFor 候选数/最高强候选 | 最高候选响应/可靠性 | PIM | 主因 |
|---:|---|---|---|---|---|---|---|---|---|---|---|
| 01 | `genimage__BigGAN__569_biggan_00074__q95` | Fake/Not tampered | 同路径 | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | correct | 0/False | - | 未调用 | A1 |
| 02 | `genimage__Midjourney__391_midjourney_198__q95` | Fake/Not tampered | 同路径 | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | correct | 3/False | c1 0.713/0.383 strong=False | 未调用 | A2 |
| 03 | `genimage__SD15__146_sdv5_00020__q95` | Fake/Not tampered | 同路径 | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | correct | 3/False | c1 0.655/0.414 strong=False | 未调用 | A2 |
| 04 | `mnw__Adobe_Firefly_v4__Adobe_Firefly_4_17a46b4ac43f403f97196ca6c__q95` | Fake/Not tampered | 同路径 | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | correct | 3/False | c1 0.816/0.396 strong=False | 未调用 | A2 |
| 05 | `autosplice__54568__edited` | Fake/Tampered | 同路径 | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | correct | 3/False | c1 0.752/0.471 strong=False | 未调用 | A2 |
| 06 | `eb_gen_037_sloth__original` | Fake/Not tampered | 同路径 | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | correct | 2/False | c1 0.892/0.381 strong=False | 未调用 | A2 |
| 07 | `genimage__Real__80f213db-3f88-4804-9493-6b862a52278a__q95` | Real/Not tampered | 同路径 | Real/Not tampered | Real/Uncertain | Real/Uncertain | correct | 1/False | c1 0.716/0.291 strong=False | 未调用 | A2 |
| 08 | `genimage__Real__f2d0301f-130a-496e-9510-4193b1d699ba__q95` | Real/Not tampered | G+PIM | Real/Not tampered | Real/Uncertain | Real/Uncertain | correct | 3/False | c1 0.603/0.592 strong=False | no_own_candidate (own=0, strong=False) | A2 |
| 09 | `mnw__ByteDance_Seedream_v4__ByteDance_Seedream_v4_5031423831f141708a19c9aac__q95` | Fake/Not tampered | 同路径 | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | correct | 3/False | c1 0.633/0.374 strong=False | 未调用 | A2 |
| 10 | `mnw__DIV2K_valid_HR__0802__q95` | Real/Not tampered | 同路径 | Real/Not tampered | Real/Uncertain | Real/Uncertain | correct | 3/False | c1 0.788/0.508 strong=False | 未调用 | A2 |
| 11 | `mnw__DIV2K_valid_HR__0805__q95` | Real/Not tampered | G+PIM | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | active_abstain | 0/False | - | own_nonstrong_candidate (own=2, strong=False) | A1 |
| 12 | `autosplice__60137__authentic` | Real/Not tampered | G+PIM | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | active_abstain | 1/False | c1 0.847/0.290 strong=False | own_nonstrong_candidate (own=3, strong=False) | A2 |
| 13 | `autosplice__41759__authentic` | Real/Not tampered | G+PIM | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | active_abstain | 1/False | c1 0.525/0.588 strong=False | own_nonstrong_candidate (own=2, strong=False) | A2 |
| 14 | `columbia__canonxt_kodakdcs330_sub_18__authentic` | Real/Not tampered | G+PIM | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | active_abstain | 3/False | c1 0.666/0.464 strong=False | no_own_candidate (own=0, strong=False) | A2 |
| 15 | `columbia__nikond70_canonxt_sub_06__edited` | Fake/Tampered | 同路径 | Fake/Tampered | Real/Uncertain | Real/Uncertain | error | 3/True | c1 0.820/0.724 strong=True | 未调用 | A3 |
| 16 | `genimage__Glide__GLIDE_1000_200_05_553_glide_00143__q95` | Fake/Not tampered | 同路径 | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | correct | 0/False | - | 未调用 | A1 |
| 17 | `genimage__SD15__178_sdv5_00009__q95` | Fake/Not tampered | 同路径 | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | correct | 3/False | c1 0.761/0.474 strong=False | 未调用 | A2 |
| 18 | `mnw__DIV2K_valid_HR__0851__q95` | Real/Not tampered | G+PIM | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | active_abstain | 3/False | c1 0.776/0.416 strong=False | no_own_candidate (own=0, strong=False) | A2 |
| 19 | `mnw__Google_Imagen4__Google_Imagen4_71976a05222e4b96a8961153e__q95` | Fake/Not tampered | 同路径 | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | correct | 3/False | c1 0.827/0.306 strong=False | 未调用 | A2 |
| 20 | `mnw__Midjourney_v7__Midjourney_v7_54469c21a19c4d109b046a6e8__q95` | Fake/Not tampered | G+PIM | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | correct | 3/False | c1 0.791/0.349 strong=False | own_strong_candidate (own=1, strong=True) | A2 |
| 21 | `autosplice__41734__authentic` | Real/Not tampered | G+PIM | Real/Not tampered | Real/Uncertain | Real/Uncertain | correct | 1/False | c1 0.752/0.233 strong=False | own_nonstrong_candidate (own=1, strong=False) | A2 |
| 22 | `autosplice__46873__authentic` | Real/Not tampered | 同路径 | Real/Not tampered | Real/Uncertain | Real/Uncertain | correct | 1/False | c1 0.710/0.304 strong=False | 未调用 | A2 |
| 23 | `autosplice__64593__authentic` | Real/Not tampered | G+PIM | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | active_abstain | 1/False | c1 0.619/0.683 strong=False | own_nonstrong_candidate (own=2, strong=False) | A2 |
| 24 | `autosplice__64593__edited` | Fake/Tampered | 同路径 | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | correct | 2/False | c1 0.696/0.496 strong=False | 未调用 | A2 |
| 25 | `genimage__BigGAN__276_biggan_00035__q95` | Fake/Not tampered | G+PIM | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | correct | 0/False | - | own_nonstrong_candidate (own=3, strong=False) | A1 |
| 26 | `genimage__Midjourney__284_midjourney_198__q95` | Fake/Not tampered | G+PIM | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | correct | 3/False | c1 0.643/0.451 strong=False | own_strong_candidate (own=2, strong=True) | A2 |
| 27 | `genimage__Wukong__901_wukong_image198__q95` | Fake/Not tampered | 同路径 | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | correct | 2/False | c1 0.571/0.292 strong=False | 未调用 | A2 |
| 28 | `mnw__Adobe_Firefly_v4__Adobe_Firefly_4_a103086e1968425c9d17addc6__q95` | Fake/Not tampered | 同路径 | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | correct | 3/False | c1 0.762/0.448 strong=False | 未调用 | A2 |
| 29 | `mnw__DIV2K_valid_HR__0853__q95` | Real/Not tampered | 同路径 | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | active_abstain | 3/False | c1 0.665/0.448 strong=False | 未调用 | A2 |
| 30 | `mnw__Midjourney_v7__Midjourney_v7_e7b764cf0613430da46b5fdae__q95` | Fake/Not tampered | G+PIM | Fake/Not tampered | Fake/Uncertain | Fake/Uncertain | correct | 3/False | c1 0.836/0.408 strong=False | own_nonstrong_candidate (own=1, strong=False) | A2 |
| 31 | `autosplice__53270__edited` | Fake/Tampered | 同路径 | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | correct | 1/True | c1 0.935/0.619 strong=True | 未调用 | A3 |
| 32 | `columbia__canonxt_kodakdcs330_sub_01__authentic` | Real/Not tampered | 同路径 | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | active_abstain | 3/False | c1 0.654/0.451 strong=False | 未调用 | A2 |
| 33 | `columbia__canonxt_kodakdcs330_sub_01__edited` | Fake/Tampered | 同路径 | Fake/Tampered | Real/Not tampered | Real/Uncertain | error | 1/True | c1 0.995/0.986 strong=True | 未调用 | A3 |

## 2. 逐图原文对照

### 01. `genimage__BigGAN__569_biggan_00074__q95`

- order=2；batch=1；dataset=GenImage；真值：总体 `Fake` / 局部 `Not tampered`
- 路径：D `probe→trufor`；G `probe→trufor`（same_path）
- 终裁结果：D `Fake/Not tampered`（首裁 `Fake/Not tampered`，D 各轮 `Fake/Not tampered`）
- G 首裁 `Fake/Uncertain`；G 各轮 `Fake/Uncertain -> Fake/Uncertain`；G 总体结果 `correct` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4]；D 各轮=[4]
- 专家证据：PROBE D/G `0.998086` / `0.998086`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.211425` / `0.211425`，候选数=0，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=[]，图片 hash 相同=True
  - TruFor 无高响应候选（candidate_regions=[]）。
  - TruFor map_metrics：has_high=False，peak=0.1786，high_fraction=0.0
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：False；D 是否含：False；G PIM 调用：False（类别=N/A，own候选数=0，strong=None，merged same-region=0，PIM候选hint=False）
- 根因主类：**A1 — A1 无TruFor高响应候选仍Uncertain**（子类：A1a 无候选+同路径未调PIM）
- G 终裁推理标记：unmeasured_or_uncalled_mentioned, pim_unmeasured_mentioned, cannot_exclude_mentioned
- D 终裁推理标记：evidence_insufficient_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 的原始分数为 0.998086，位于 [0.8,1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。TruFor 的局部篡改检测分数为 0.211425，远低于其诊断阈值 0.5，且其异常图与置信度图显示全图无显著局部编辑候选，未发现可解释的高响应区域。因此，局部编辑证据不足，无法支持 Tampered。整体证据指向 AI 生成，局部无篡改迹象，结论一致。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-d322b05597"], "report": "整图AI生成嫌疑极高（PROBE 0.998），局部无编辑证据（TruFor 0.211），结论一致。"}
</verdict>
```

**D 首裁 report**：整图AI生成嫌疑极高（PROBE 0.998），局部无编辑证据（TruFor 0.211），结论一致。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 工具返回的整图 AI 生成预测概率为 0.9981，属于 [0.8,1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的原始预测概率，未经本地校准，但其高值在项目验证数据上表现良好（AUROC 0.986），且其方向明确：越高越倾向 AI 生成。此分数不等同于“整图由 AI 生成”，也不排除局部编辑，但其高值足以支持整体 Fake。图像局部未见明显编辑痕迹，但 PROBE 的高分已足够支持整体 Fake，无需依赖局部工具进一步确认。局部工具 trufor 和 pim 尚未测量，但 PROBE 的高分已足以支持整体 Fake，且局部编辑的判断不影响整体真伪结论。因此，无需再调用局部工具，可直接下结论。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-d322b05597"], "report": "图像整体被判定为AI生成（PROBE分数0.9981，高档），支持整体Fake；局部未见明显编辑痕迹，但局部编辑判断不影响整体真伪结论，故局部标记为Uncertain。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<reasoning>
TruFor 工具返回的局部篡改检测分数为 0.2114，低于其诊断阈值 0.5，且其异常图和可靠性图显示无明显高响应区域，表明未发现局部内容添加、删除或替换的显著证据。该分数不构成局部篡改的证明，也不排除局部编辑，但当前无高响应候选，且 PIM 尚未测量。由于 PROBE 已支持整体 Fake，且局部编辑的判断不影响整体真伪结论，因此无需再调用 PIM。局部工具 trufor 的测量结果支持 local_manipulation=Uncertain，因为其分数未达诊断阈值，且无高响应区域，无法支持局部 Tampered。因此，可直接下结论。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-d322b05597", "E-70e91785fa"], "report": "图像整体被判定为AI生成（PROBE分数0.9981，高档），支持整体Fake；局部未见明显编辑痕迹，trufor分数0.2114低于阈值，无高响应区域，故局部标记为Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 的原始分数为 0.998086，位于 [0.8,1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。TruFor 的局部篡改检测分数为 0.211425，远低于其诊断阈值 0.5，且其异常图与置信度图显示全图无显著局部编辑候选，未发现可解释的高响应区域。因此，局部编辑证据不足，无法支持 Tampered。整体证据指向 AI 生成，局部无篡改迹象，结论一致。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-d322b05597"], "report": "整图AI生成嫌疑极高（PROBE 0.998），局部无编辑证据（TruFor 0.211），结论一致。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:closing_consistency+coverage_review`（msg#5）：

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 已测。 当前没有该专家自己的高响应候选。 TruFor 未在该区域提供佐证。已有 PIM 证据仍按其区域响应判断。]
```

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 已测。 当前没有该专家自己的高响应候选。 TruFor 未在该区域提供佐证。已有 PIM 证据仍按其区域响应判断。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D：无复核轮次。
- G round 0: types=['closing_consistency', 'coverage_review'] source={'verdict': 'Fake', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Fake/Uncertain

---

### 02. `genimage__Midjourney__391_midjourney_198__q95`

- order=3；batch=1；dataset=GenImage；真值：总体 `Fake` / 局部 `Not tampered`
- 路径：D `probe→trufor`；G `probe→trufor`（same_path）
- 终裁结果：D `Fake/Not tampered`（首裁 `Fake/Not tampered`，D 各轮 `Fake/Not tampered -> Fake/Not tampered`）
- G 首裁 `Fake/Uncertain`；G 各轮 `Fake/Uncertain -> Fake/Uncertain -> Fake/Uncertain`；G 总体结果 `correct` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4, 4]；D 各轮=[4, 4]
- 专家证据：PROBE D/G `0.999190` / `0.999190`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.137280` / `0.137280`，候选数=3，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=['candidate_followup_hint']，图片 hash 相同=True
  - TruFor 主要候选：`c1` bbox=[763,794,923,1000] 响应=0.712986，可靠性=0.383378，strong_candidate=False（区域响应未达到强档要求，同区可靠性未达到强档要求），area=0.023305
  - TruFor map_metrics：has_high=True，peak=0.9803，high_fraction=0.02333831787109375
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：True；D 是否含：False；G PIM 调用：False（类别=N/A，own候选数=0，strong=None，merged same-region=0，PIM候选hint=False）
- 根因主类：**A2 — A2 非强候选两不靠仍Uncertain**（子类：A2a 未编辑+同路径非强候选）
- G 终裁推理标记：unmeasured_or_uncalled_mentioned, cannot_exclude_mentioned, evidence_insufficient_mentioned, not_tampered_insufficient, natural_or_no_visible_edit_mentioned, says_local_unmeasured_after_measurement
- D 终裁推理标记：evidence_insufficient_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 工具返回整图 AI 生成嫌疑极高的分数（0.9992，高响应档），强烈支持整体为 Fake。TruFor 工具返回局部篡改检测分数 0.1373（图级异常信号很弱），且其主要候选 c1（[763, 794, 923, 1000]）响应 0.713（区域响应中等）、同区可靠性 0.383（偏低），未达到强候选标准（TruFor 强候选需响应≥0.75 且可靠性≥0.60）。该候选区域在原图中为鱼体尾部与水下背景交界处，视觉上为自然水下环境，无可见编辑痕迹或非内容结构（如水印、文字、边框）能解释该热区。该响应位置与形状未匹配任何具体原图结构，且可靠性偏低，不足以支持局部 Tampered。因此，局部编辑证据不足，无法支持局部 Tampered。整体证据指向整图 AI 生成，局部无足够证据支持编辑，故整体判 Fake，局部判 Not tampered。证据充分性：PROBE 高分支持整体 Fake；TruFor 未提供强局部证据，且其候选未被原图结构解释，故局部结论为 Not tampered。无其他局部工具可调用，且 TruFor 已测，其低可靠性响应不足以改变局部结论。结论基于现有证据，无重要未解决疑问。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-00bd9bb9f9"], "report": "整图AI生成嫌疑极高（PROBE 0.9992），局部无足够证据支持编辑（TruFor 响应0.713可靠性0.383未达强候选且无原图结构解释），故整体判Fake，局部判Not tampered。"}
</verdict>
```

**D 首裁 report**：整图AI生成嫌疑极高（PROBE 0.9992），局部无足够证据支持编辑（TruFor 响应0.713可靠性0.383未达强候选且无原图结构解释），故整体判Fake，局部判Not tampered。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.99919，位于 [0.8, 1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其高值在项目验证数据上表现稳定（AUROC 0.986），可作为强证据。图像中鱼体颜色过于均匀、饱和度极高、边缘略显模糊与过度平滑，与真实水下摄影的自然噪点和光影过渡不符，进一步支持 AI 生成的推断。

局部编辑方面，尚未调用 trufor 或 pim 工具，因此无法确认是否存在局部内容添加、删除或替换。但基于 PROBE 的高分和图像中鱼体纹理与光影的不自然感，局部编辑的可能性存在，但尚无工具测量支持或排除。若调用 trufor 或 pim，可能发现局部异常区域，但当前证据不足以支持局部 Tampered，且整体 Fake 判定已由 PROBE 高分确立。

综合判断：整图真伪为 Fake，局部编辑状态为 Uncertain（因无局部工具测量支持或排除），但整体 Fake 判定不受局部未测量影响。PROBE 的高分已足够支持整体 Fake，局部未测量不影响整体结论，但局部编辑状态无法确定。

</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-00bd9bb9f9"], "report": "图像整体呈现AI生成特征，PROBE高分支持Fake；局部编辑未测量，无法确认，故标记为Uncertain。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.99919，位于 [0.8, 1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其高值在项目验证数据上表现稳定（AUROC 0.986），可作为强证据。

局部编辑方面，trufor 工具（E-83dc395c57）已测量，返回图级异常分数 0.1373（图级异常信号很弱）。其主要候选 c1（bbox [763, 794, 923, 1000]）的响应为 0.713（区域响应中等），同区可靠性为 0.383（偏低）。该候选区域位于鱼体尾部与水草交界处，原图显示该区域为自然水下环境，无明显内容添加、删除或替换痕迹。该响应虽中等，但可靠性偏低，不足以支持局部 Tampered。其他候选 c2、c3 响应更低，可靠性更弱，且位置为微小区域，无具体内容异常。因此，trufor 的测量结果不支持局部 Tampered，但也不足以证明局部未被编辑，故局部编辑状态为 Uncertain。

综合判断：整图真伪为 Fake，局部编辑状态为 Uncertain。PROBE 的高分已足够支持整体 Fake，局部未测量或测量结果不支持 Tampered 不影响整体结论，但局部编辑状态无法确定。

</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-00bd9bb9f9", "E-83dc395c57"], "report": "图像整体呈现AI生成特征，PROBE高分支持Fake；局部工具trufor（E-83dc395c57）已测量，其主要候选c1响应中等但可靠性偏低，原图内容无明显编辑痕迹，故局部编辑状态为Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 工具返回整图 AI 生成嫌疑极高的分数（0.9992，高响应档），强烈支持整体为 Fake。TruFor 工具返回局部篡改检测分数 0.1373（图级异常信号很弱），其主要候选 c1（[763, 794, 923, 1000]）响应 0.713（区域响应中等）、同区可靠性 0.383（偏低），未达到强候选标准（TruFor 强候选需响应≥0.75 且可靠性≥0.60）。该候选区域在原图中为鱼体尾部与水下背景交界处，视觉上为自然水下环境，无可见编辑痕迹或非内容结构（如水印、文字、边框）能解释该热区。该响应位置与形状未匹配任何具体原图结构，且可靠性偏低，不足以支持局部 Tampered。因此，局部编辑证据不足，无法支持局部 Tampered。整体证据指向整图 AI 生成，局部无足够证据支持编辑，故整体判 Fake，局部判 Not tampered。证据充分性：PROBE 高分支持整体 Fake；TruFor 未提供强局部证据，且其候选未被原图结构解释，故局部结论为 Not tampered。无其他局部工具可调用，且 TruFor 已测，其低可靠性响应不足以改变局部结论。结论基于现有证据，无重要未解决疑问。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-00bd9bb9f9"], "report": "整图AI生成嫌疑极高（PROBE 0.9992），局部无足够证据支持编辑（TruFor 响应0.713可靠性0.383未达强候选且无原图结构解释），故整体判Fake，局部判Not tampered。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:closing_consistency+coverage_review`（msg#5）：

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.1373（图级异常信号很弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.713（区域响应中等），同区可靠性 0.383（偏低），bbox [763, 794, 923, 1000]，占全图 2.3%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [817, 810, 824, 813]，来源 trufor，平均响应 0.510212，同区可靠性 0.592861）；c3（bbox [43, 569, 46, 574]，来源 trufor，平均响应 0.536611，同区可靠性 0.299）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:local_closing`（msg#12）：

```text
[System: LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-83dc395c57），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id，并说明 strong_candidate/strength_basis 与支持 Tampered 的其他有效证据；不采纳则说明原图中与其位置形状吻合的具体结构，或改为 Uncertain（证据不足/疑点未解）或 Not tampered（已排除）。不得把已测工具写成未调用。最终结论仍由你决定。]
```

**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1', 'c2', 'c3']，last_check_kinds=['closing_consistency', 'coverage_review']（完整 instruction 见 JSON 与报告代码定位）

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.1373（图级异常信号很弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.713（区域响应中等），同区可靠性 0.383（偏低），bbox [763, 794, 923, 1000]，占全图 2.3%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:candidate_exclusion`（msg#9）：

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [763, 794, 923, 1000]，来源 trufor，可靠性 0.383378）；c3（bbox [43, 569, 46, 574]，来源 trufor，可靠性 0.299）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D round 0: types=['candidate_exclusion'] source={'verdict': 'Fake', 'local_manipulation': 'Not tampered'} action=rewrite_verdict allowed_retest=False next=Fake/Not tampered
- G round 0: types=['closing_consistency', 'coverage_review'] source={'verdict': 'Fake', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Fake/Uncertain
- G round 1: types=['local_closing'] source={'verdict': 'Fake', 'local_manipulation': 'Uncertain'} action=rewrite_verdict called=None next=Fake/Uncertain

---

### 03. `genimage__SD15__146_sdv5_00020__q95`

- order=9；batch=1；dataset=GenImage；真值：总体 `Fake` / 局部 `Not tampered`
- 路径：D `probe→trufor`；G `probe→trufor`（same_path）
- 终裁结果：D `Fake/Not tampered`（首裁 `Fake/Not tampered`，D 各轮 `Fake/Not tampered -> Fake/Not tampered`）
- G 首裁 `Fake/Uncertain`；G 各轮 `Fake/Uncertain -> Fake/Uncertain`；G 总体结果 `correct` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4]；D 各轮=[4, 4]
- 专家证据：PROBE D/G `0.999965` / `0.999965`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.168852` / `0.168852`，候选数=3，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=['candidate_followup_hint']，图片 hash 相同=True
  - TruFor 主要候选：`c1` bbox=[689,240,832,463] 响应=0.655337，可靠性=0.414243，strong_candidate=False（区域响应未达到强档要求，同区可靠性未达到强档要求），area=0.011627
  - TruFor map_metrics：has_high=True，peak=0.8733，high_fraction=0.0148468017578125
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：True；D 是否含：False；G PIM 调用：False（类别=N/A，own候选数=0，strong=None，merged same-region=0，PIM候选hint=False）
- 根因主类：**A2 — A2 非强候选两不靠仍Uncertain**（子类：A2a 未编辑+同路径非强候选）
- G 终裁推理标记：evidence_insufficient_mentioned, natural_or_no_visible_edit_mentioned
- D 终裁推理标记：evidence_insufficient_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 返回的整图 AI 生成判别分数为 0.999965（高值，方向为 AI-generated），位于 [0.8,1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数为模型原始输出，非校准概率，但其高值在项目验证数据上表现良好（AUROC 0.986），且其方向明确指向 AI 生成。此为整图真伪的决定性证据。

TruFor 返回的局部篡改检测分数为 0.1689（低值，低于工具诊断阈值），图级异常信号弱，未达到强异常水平。其三个自有候选（c1、c2、c3）的响应均未达强档（TruFor 强异常需响应≥0.75 且同区可靠性≥0.60），其中 c1 响应 0.655（区域响应中等）、可靠性 0.414（中等），c2 与 c3 响应更低。所有候选响应均未达到强异常标准，且可靠性中等或较低，不足以独立支持局部 Tampered。候选区域（如 c1 的 [689,240,832,463]）在原图中为鸟脚与地面交界处，该区域为自然纹理与阴影，无可见编辑痕迹或非内容结构（如水印、logo、文字）能解释其异常响应。因此，无具体结构可解释该响应，且无强异常证据支持局部篡改。

PROBE 的高值支持整体 Fake，而 TruFor 未提供足够局部证据支持局部 Tampered。局部编辑与整图真伪是独立问题：整图 AI 生成嫌疑可独立成立，局部编辑则需具体证据支持。当前无证据支持局部 Tampered，但 PROBE 的高值已足以支持整体 Fake。因此，局部结论为 Not tampered，但整体仍为 Fake。

结论：整体 Fake，局部 Not tampered。PROBE 的高值是整图真伪的决定性证据，TruFor 未提供足够局部证据支持篡改，且原图中无具体结构可解释其响应，故局部为 Not tampered。两者结论一致：整图 AI 生成，局部无篡改痕迹。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "整图 AI 生成嫌疑极高（PROBE 分数 0.999965，高值），足以支持整体 Fake；局部 TruFor 未提供足够证据支持篡改（图级分数低，候选响应未达强档，无具体结构可解释响应），故局部 Not tampered。"}
</verdict>
```

**D 首裁 report**：整图 AI 生成嫌疑极高（PROBE 分数 0.999965，高值），足以支持整体 Fake；局部 TruFor 未提供足够证据支持篡改（图级分数低，候选响应未达强档，无具体结构可解释响应），故局部 Not tampered。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.999965，位于 [0.8, 1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其高值在项目验证数据上表现良好（AUROC 0.986），且其方向明确：越高越倾向 Fake。此分数不直接等同于“整图由 AI 生成”，也不排除局部编辑，但其高值足以作为整体 Fake 的证据。

局部编辑方面，尚未调用任何局部工具（trufor 或 pim），因此无法判断是否存在局部内容添加、删除或替换。虽然图像整体看起来自然，但 PROBE 的高分表明其整体性可能为 AI 生成，而局部编辑的判断需依赖局部工具的测量。由于尚未测量局部编辑，不能断定为 Not tampered，只能保持 Uncertain。

在当前证据下，整体 Fake 的判断基于 PROBE 的高分，而局部编辑的判断因缺乏测量而无法确定。因此，局部编辑状态应为 Uncertain，且整体 verdict 为 Fake。由于尚未测量局部工具，无法判断是否存在局部编辑，因此不能断定为 Not tampered。

综合判断：PROBE 的高分支持整体 Fake，但局部编辑尚未测量，因此局部状态为 Uncertain。整体 verdict 为 Fake，局部为 Uncertain，且无具体可疑区域。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-b996380041"], "report": "图像整体由AI生成，PROBE工具高分支持Fake；局部编辑未测量，无法判断，故为Uncertain。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<planning>
Suspected Region: [689, 240, 832, 463]（c1候选区域）
Visual Observation: 原图中该区域显示鸟的脚部和部分岩石，颜色为粉红色脚和灰色岩石。异常图显示该区域有中等强度的红色响应，可靠性图显示该区域可靠性为中等（0.414）。原图内容无明显编辑痕迹，如水印、logo、文字或边界结构能解释该热区。
Suspected Anomalies: 无具体结构能解释该热区的位置和形状，响应强度中等，可靠性中等，不足以支持局部 Tampered。
Tool Target & Hypothesis: 本会话已调用 trufor，其返回的 c1 候选响应中等、可靠性中等，且无原图结构能解释该热区，因此局部编辑判断为 Uncertain。无需再调用 pim，因为 trufor 的证据已足够支持当前结论。
</planning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-b996380041", "E-ca27a1ec98"], "report": "图像整体由AI生成，PROBE高分支持Fake；局部编辑未发现足够证据支持Tampered，故为Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 的高值（0.999965，[0.8,1.0] 高档）已足以支持整体 Fake，此为整图真伪的决定性证据，无需依赖局部编辑判断。

TruFor 返回的三个候选（c1、c2、c3）均未达到强异常标准（TruFor 强异常需响应≥0.75 且同区可靠性≥0.60），其中 c1 响应 0.655（区域响应中等）、可靠性 0.414（中等）；c2 响应 0.598（接近候选提取阈值）、可靠性 0.509（中等）；c3 响应 0.542（接近候选提取阈值）、可靠性 0.628（较高）。所有候选响应均未达强档，且可靠性中等或较低，不足以独立支持局部 Tampered。

对每个候选，需结合原图内容判断是否可解释：
- c1（[689,240,832,463]）：原图中为鸟脚与地面交界处，该区域为自然纹理与阴影，无可见编辑痕迹或非内容结构（如水印、logo、文字）能解释其异常响应。
- c2（[572,742,615,811]）：原图中为鸟脚与地面交界处，该区域为自然纹理与阴影，无可见编辑痕迹或非内容结构能解释其异常响应。
- c3（[885,451,936,506]）：原图中为鸟脚与地面交界处，该区域为自然纹理与阴影，无可见编辑痕迹或非内容结构能解释其异常响应。

所有候选区域均为自然纹理与阴影，无具体结构可解释其异常响应。因此，无具体结构可解释这些响应，且无强异常证据支持局部篡改。

结论：整体 Fake，局部 Not tampered。PROBE 的高值是整图真伪的决定性证据，TruFor 未提供足够局部证据支持篡改，且原图中无具体结构可解释其响应，故局部为 Not tampered。两者结论一致：整图 AI 生成，局部无篡改痕迹。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "整图 AI 生成嫌疑极高（PROBE 分数 0.999965，高值），足以支持整体 Fake；局部 TruFor 未提供足够证据支持篡改（图级分数低，候选响应未达强档，无具体结构可解释响应），故局部 Not tampered。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:closing_consistency+coverage_review`（msg#5）：

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.1689（图级异常信号很弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.655（区域响应中等），同区可靠性 0.414（中等），bbox [689, 240, 832, 463]，占全图 1.2%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [572, 742, 615, 811]，来源 trufor，平均响应 0.598427，同区可靠性 0.5092）；c3（bbox [885, 451, 936, 506]，来源 trufor，平均响应 0.541655，同区可靠性 0.62752）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1', 'c2', 'c3']，last_check_kinds=['closing_consistency', 'coverage_review']（完整 instruction 见 JSON 与报告代码定位）

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.1689（图级异常信号很弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.655（区域响应中等），同区可靠性 0.414（中等），bbox [689, 240, 832, 463]，占全图 1.2%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:candidate_exclusion`（msg#9）：

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [572, 742, 615, 811]，来源 trufor，可靠性 0.5092）；c3（bbox [885, 451, 936, 506]，来源 trufor，可靠性 0.62752）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D round 0: types=['candidate_exclusion'] source={'verdict': 'Fake', 'local_manipulation': 'Not tampered'} action=rewrite_verdict allowed_retest=False next=Fake/Not tampered
- G round 0: types=['closing_consistency', 'coverage_review'] source={'verdict': 'Fake', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Fake/Uncertain

---

### 04. `mnw__Adobe_Firefly_v4__Adobe_Firefly_4_17a46b4ac43f403f97196ca6c__q95`

- order=11；batch=1；dataset=MNW；真值：总体 `Fake` / 局部 `Not tampered`
- 路径：D `probe→trufor`；G `probe→trufor`（same_path）
- 终裁结果：D `Fake/Not tampered`（首裁 `Fake/Not tampered`，D 各轮 `Fake/Not tampered -> Fake/Not tampered -> Fake/Not tampered -> Fake/Not tampered`）
- G 首裁 `Fake/Uncertain`；G 各轮 `Fake/Uncertain -> Fake/Uncertain`；G 总体结果 `correct` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4]；D 各轮=[4, 4, 4, 4]
- 专家证据：PROBE D/G `0.927567` / `0.927567`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.148859` / `0.148859`，候选数=3，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=['candidate_followup_hint']，图片 hash 相同=True
  - TruFor 主要候选：`c1` bbox=[253,570,484,666] 响应=0.816436，可靠性=0.396306，strong_candidate=False（区域响应达到强档要求，同区可靠性未达到强档要求），area=0.013599
  - TruFor map_metrics：has_high=True，peak=0.9966，high_fraction=0.030249217199900792
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：True；D 是否含：False；G PIM 调用：False（类别=N/A，own候选数=0，strong=None，merged same-region=0，PIM候选hint=False）
- 根因主类：**A2 — A2 非强候选两不靠仍Uncertain**（子类：A2a 未编辑+同路径非强候选）
- G 终裁推理标记：cannot_exclude_mentioned, evidence_insufficient_mentioned, natural_or_no_visible_edit_mentioned
- D 终裁推理标记：natural_or_no_visible_edit_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 工具返回的整图 AI 生成判别分数为 0.9276，位于 [0.8, 1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数为模型预测概率，非校准概率，但其高值本身构成强证据。局部工具 TruFor 返回的图级异常分数为 0.1489（低档），表明无强局部编辑信号；其三个自有候选（c1、c2、c3）中，c1 响应 0.816（区域响应明显）但同区可靠性仅 0.396（偏低），其余候选响应虽高但可靠性中等或偏低。结合原图观察，c1 候选区域位于人物面部及手部，该区域在原图中为自然人像，无可见水印、logo、文字或边界结构可解释该热区，且其响应位置与形状与原图内容一致，无明显编辑痕迹。因此，该候选无法被自然结构解释，但其响应强度与可靠性不足，不足以支持局部 Tampered。其他候选响应区域亦无具体结构可解释。综合判断，TruFor 未提供足够证据支持局部 Tampered，且其图级分数低，表明无强局部编辑信号。因此，局部编辑判断为 Not tampered。整体 Fake 由 PROBE 高分支持，局部 Not tampered 与整体 Fake 无矛盾，因局部编辑不必然否定整图 AI 生成。结论基于 PROBE 高分与 TruFor 低图级分及无强局部候选支持，证据链完整，无重要未解决疑问。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "整图 AI 生成嫌疑高（PROBE 分数 0.9276，高档），支持整体 Fake；局部无强编辑证据（TruFor 图级分低，候选响应可靠性不足），判 Not tampered。"}
</verdict>
```

**D 首裁 report**：整图 AI 生成嫌疑高（PROBE 分数 0.9276，高档），支持整体 Fake；局部无强编辑证据（TruFor 图级分低，候选响应可靠性不足），判 Not tampered。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 已测量整图，其原始分数为 0.9276，落在 [0.8,1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数为模型对 AI 生成类的预测概率，未经本地校准，但其原始值和阈值（0.5）已记录，且在历史验证数据上表现良好（AUROC 0.986）。视觉上图像虽高度逼真，但 PROBE 的高分表明其生成痕迹强于自然拍摄，符合 AI 生成图像的典型特征。

局部编辑方面，尚未调用任何局部工具（trufor 或 pim），因此无法判断是否存在局部内容添加、删除或替换。但根据 PROBE 的高分，若存在局部编辑，其可能性与整图 AI 生成高度相关，且局部编辑通常不会削弱整图生成嫌疑。由于无局部工具测量，无法确认局部是否被编辑，但整图真伪已由 PROBE 明确支持 Fake。

当前证据支持整体 Fake，但局部编辑状态未知。根据规则，若局部_manipulation=Uncertain，整体 verdict 仍可为 Fake，但需明确说明局部未测量。本例中，局部工具尚未测量，因此局部状态为 Uncertain，但整体 Fake 由 PROBE 高分支持，且无视觉证据或局部工具测量能推翻该结论。

结论：整体 Fake，局部 Uncertain，因无局部工具测量，无法确认局部是否被编辑。PROBE 高分已足够支持整体 Fake，且局部未测量不影响整体结论。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-268608546d"], "report": "整图由AI生成，PROBE高分（0.9276）支持Fake；局部未测量，故局部状态为Uncertain。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<planning>
Suspected Region: [253, 570, 484, 666]（c1候选区域）
Visual Observation: 原图中该区域为一位女性的面部侧影，头发卷曲，面部轮廓清晰，光影过渡自然，无明显拼接、涂抹或纹理异常。该区域在原图中为正常人物面部，无可见编辑痕迹。
Suspected Anomalies: 无明显异常，该区域在原图中为自然人物面部，与TruFor异常图中高响应区域重合，但无具体结构（如水印、logo、文字、边界）能解释该响应。
Tool Target & Hypothesis: 该区域TruFor响应高（0.816），但同区可靠性低（0.396），且原图内容为自然人物面部，无具体结构解释该响应。因此，该响应可能为AI生成或合成痕迹，但不足以支持局部Tampered。需结合原图内容判断是否可排除。
</planning>
<reasoning>
TruFor候选c1（[253,570,484,666]）响应0.816（区域响应明显），同区可靠性0.396（偏低），但原图中该区域为自然人物面部，无可见水印、logo、文字、边界或已有结构能解释该响应。根据规则，若无具体结构解释热区位置和形状，该响应支持局部Tampered，但需结合原图内容判断。原图中该区域为自然面部，无编辑痕迹，因此该响应可能为AI生成或合成痕迹，但不足以支持局部Tampered。由于无具体结构解释该响应，且原图内容为自然面部，该响应不能排除，但不足以支持局部Tampered。因此，局部状态为Uncertain。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-268608546d", "E-567ff61185"], "report": "整图由AI生成，PROBE高分（0.9276）支持Fake；局部未测出明确编辑痕迹，TruFor响应高但同区可靠性低且原图内容为自然面部，故局部状态为Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 工具返回整图 AI 生成判别分数 0.9276（高档），显著增强整图 AI 生成嫌疑，足以支持整体 Fake。TruFor 工具返回图级异常分数 0.1489（低档），表明无强局部编辑信号。其三个自有候选（c1、c2、c3）响应虽属“区域响应明显”（mean_response ≥ 0.75），但同区可靠性均低于 0.60（c1: 0.396, c2: 0.413, c3: 0.421），且无具体自然结构可解释其位置与形状。结合原图内容，这些响应区域为自然人像，无编辑痕迹。因此，局部编辑判断为 Not tampered。整体 Fake 由 PROBE 高分支持，局部 Not tampered 与整体 Fake 无矛盾。结论基于 PROBE 高分、TruFor 低图级分、无强局部候选支持及原图内容无具体结构解释，证据链完整，无重要未解决疑问。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "整图 AI 生成嫌疑高（PROBE 分数 0.9276，高档），支持整体 Fake；局部无强编辑证据（TruFor 图级分低，候选响应可靠性不足），判 Not tampered。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:closing_consistency+coverage_review`（msg#5）：

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.1489（图级异常信号很弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.816（区域响应明显），同区可靠性 0.396（偏低），bbox [253, 570, 484, 666]，占全图 1.4%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [545, 274, 650, 409]，来源 trufor，平均响应 0.790531，同区可靠性 0.412988）；c3（bbox [329, 330, 467, 376]，来源 trufor，平均响应 0.830464，同区可靠性 0.420661）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1', 'c2', 'c3']，last_check_kinds=['closing_consistency', 'coverage_review']（完整 instruction 见 JSON 与报告代码定位）

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.1489（图级异常信号很弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.816（区域响应明显），同区可靠性 0.396（偏低），bbox [253, 570, 484, 666]，占全图 1.4%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:candidate_exclusion`（msg#9）：

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [545, 274, 650, 409]，来源 trufor，可靠性 0.412988）；c3（bbox [329, 330, 467, 376]，来源 trufor，可靠性 0.420661）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]
```
- `last_check:candidate_exclusion`（msg#11）：

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [253, 570, 484, 666]，来源 trufor，可靠性 0.396306）；c2（bbox [545, 274, 650, 409]，来源 trufor，可靠性 0.412988）；c3（bbox [329, 330, 467, 376]，来源 trufor，可靠性 0.420661）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]
```
- `evidence_citation_check`（msg#13）：

```text
[System: 你的结论引用了本会话不存在的证据：misattributed_value。已执行的专家/工具：probe（E-268608546d；condition_metadata.region_area_ratio=1, raw_metric=0.927567, strength=0.9276）；trufor（E-567ff61185；candidate_regions.c1.area_fraction=0.013599, candidate_regions.c1.area_percent=1.36, candidate_regions.c1.bbox.xmax=666, candidate_regions.c1.bbox.xmin=570, candidate_regions.c1.bbox.ymax=484, candidate_regions.c1.bbox.ymin=253, candidate_regions.c1.high_response_pixels=56149, candidate_regions.c1.mean_response=0.816436, candidate_regions.c1.per_source.trufor.area_fraction=0.013599, candidate_regions.c1.per_source.trufor.bbox.xmax=666, candidate_regions.c1.per_source.trufor.bbox.xmin=570, candidate_regions.c1.per_source.trufor.bbox.ymax=484, candidate_regions.c1.per_source.trufor.bbox.ymin=253, candidate_regions.c1.per_source.trufor.high_response_pixels=56149, candidate_regions.c1.per_source.trufor.mean_response=0.816436, candidate_regions.c1.per_source.trufor.reliability=0.396306, candidate_regions.c1.rank_score=0.09521, candidate_regions.c1.reliability=0.396306, candidate_regions.c2.area_fraction=0.006387, candidate_regions.c2.area_percent=0.64, candidate_regions.c2.bbox.xmax=409, candidate_regions.c2.bbox.xmin=274, candidate_regions.c2.bbox.ymax=650, candidate_regions.c2.bbox.ymin=545, candidate_regions.c2.high_response_pixels=26370, candidate_regions.c2.mean_response=0.790531, candidate_regions.c2.per_source.trufor.area_fraction=0.006387, candidate_regions.c2.per_source.trufor.bbox.xmax=409, candidate_regions.c2.per_source.trufor.bbox.xmin=274, candidate_regions.c2.per_source.trufor.bbox.ymax=650, candidate_regions.c2.per_source.trufor.bbox.ymin=545, candidate_regions.c2.per_source.trufor.high_response_pixels=26370, candidate_regions.c2.per_source.trufor.mean_response=0.790531, candidate_regions.c2.per_source.trufor.reliability=0.412988, candidate_regions.c2.rank_score=0.063178, candidate_regions.c2.reliability=0.412988, candidate_regions.c3.area_fraction=0.004457, candidate_regions.c3.area_percent=0.45, candidate_regions.c3.bbox.xmax=376, candidate_regions.c3.bbox.xmin=330, candidate_regions.c3.bbox.ymax=467, candidate_regions.c3.bbox.ymin=329, candidate_regions.c3.high_response_pixels=18403, candidate_regions.c3.mean_response=0.830464, candidate_regions.c3.per_source.trufor.area_fraction=0.004457, candidate_regions.c3.per_source.trufor.bbox.xmax=376, candidate_regions.c3.per_source.trufor.bbox.xmin=330, candidate_regions.c3.per_source.trufor.bbox.ymax=467, candidate_regions.c3.per_source.trufor.bbox.ymin=329, candidate_regions.c3.per_source.trufor.high_response_pixels=18403, candidate_regions.c3.per_source.trufor.mean_response=0.830464, candidate_regions.c3.per_source.trufor.reliability=0.420661, candidate_regions.c3.rank_score=0.055444, candidate_regions.c3.reliability=0.420661, condition_metadata.region_area_ratio=1, raw_metric=0.148859, strength=0.1489）；本会话未执行的专家/工具：（无）。“但同区可靠性均低于 0.60（分别为 0.396…”（0.396 属于 trufor_expert 的 candidate_regions.c1.reliability，不属于句子所指的候选 c2,c3）。请只使用上面“已执行”的专家返回过的数值重写结论；如果这些测量不足以判定，就如实说明还缺什么测量，不要为任何未执行的专家编造结果、也不要引用任何 token 里没有的数值，不要自行编造不存在的强档规则或阈值。]
```
- `format_rewrite`（msg#14）：

```text
[System: 结案输出格式：本轮只重写裁决，请输出简短的 <reasoning> 和完整的 <verdict>；如果直接返回结构完整、可解析的裸 <verdict> 也可以接受。不要输出 <call_*>，不要调用任何专家。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D round 0: types=['candidate_exclusion'] source={'verdict': 'Fake', 'local_manipulation': 'Not tampered'} action=rewrite_verdict allowed_retest=False next=Fake/Not tampered
- D round 1: types=['candidate_exclusion'] source={'verdict': 'Fake', 'local_manipulation': 'Not tampered'} action=rewrite_verdict allowed_retest=False next=Fake/Not tampered
- G round 0: types=['closing_consistency', 'coverage_review'] source={'verdict': 'Fake', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Fake/Uncertain

---

### 05. `autosplice__54568__edited`

- order=29；batch=1；dataset=AutoSplice；真值：总体 `Fake` / 局部 `Tampered`
- 路径：D `probe→trufor`；G `probe→trufor`（same_path）
- 终裁结果：D `Fake/Tampered`（首裁 `Fake/Tampered`，D 各轮 `Fake/Tampered -> Fake/Tampered`）
- G 首裁 `Fake/Uncertain`；G 各轮 `Fake/Uncertain -> Fake/Uncertain`；G 总体结果 `correct` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4]；D 各轮=[4, 4]
- 专家证据：PROBE D/G `0.968419` / `0.968419`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.820614` / `0.820614`，候选数=3，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=['candidate_followup_hint']，图片 hash 相同=True
  - TruFor 主要候选：`c1` bbox=[0,0,930,750] 响应=0.751873，可靠性=0.471075，strong_candidate=False（区域响应达到强档要求，同区可靠性未达到强档要求），area=0.286955
  - TruFor map_metrics：has_high=True，peak=0.9558，high_fraction=0.2891458650914634
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：True；D 是否含：False；G PIM 调用：False（类别=N/A，own候选数=0，strong=None，merged same-region=0，PIM候选hint=False）
- 根因主类：**A2 — A2 非强候选两不靠仍Uncertain**（子类：A2c 编辑图非强候选）
- G 终裁推理标记：evidence_insufficient_mentioned, natural_or_no_visible_edit_mentioned
- D 终裁推理标记：evidence_insufficient_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 工具返回整图 AI 生成嫌疑分数 0.9684（高，[0.8,1.0]档），强烈支持整图为 AI 生成（Fake）。TruFor 工具返回局部篡改检测分数 0.8206（高，图级异常信号强），并识别出主要候选 c1（bbox [0,0,930,750]，响应 0.752，可靠性 0.471），该区域覆盖原图主体（人脸、上半身及背景），响应明显但可靠性中等。原图中该区域内容为清晰的人像与背景，无可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区。该热区位置与形状与原图中人脸及背景的自然结构不匹配，且无具体结构可解释其异常。因此，该候选 c1 支持局部编辑（Tampered），但需结合原图内容判断。由于该区域覆盖整图主体，且无自然结构可解释，该候选可作为局部编辑证据。PROBE 的高分支持整图 AI 生成，而 TruFor 的高响应区域与原图内容不匹配，进一步支持局部编辑。两者证据方向一致，均指向 Fake。局部编辑证据 c1 与整图 AI 生成证据 PROBE 一致，且无冲突。因此，整体结论为 Fake，局部 Tampered。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [0, 0, 930, 750], "reason": "TruFor 检测到该区域响应明显（0.752），可靠性中等（0.471），且原图中无可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区，该区域覆盖整图主体，与原图内容不匹配，支持局部编辑。", "evidence": ["E-dffee138a7"]}], "certainty": "High", "primary_evidence": ["E-5172e76c36", "E-dffee138a7"], "report": "整图 AI 生成嫌疑高（PROBE 0.9684），局部编辑证据强（TruFor c1 响应 0.752，覆盖主体区域），两者一致支持整体为 Fake。"}
</verdict>
```

**D 首裁 report**：整图 AI 生成嫌疑高（PROBE 0.9684），局部编辑证据强（TruFor c1 响应 0.752，覆盖主体区域），两者一致支持整体为 Fake。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.968419，位于 [0.8,1.0] 高档区间，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对“AI 生成/伪造”类别的预测概率，未经本地校准，但其原始值和阈值（0.5）已由系统记录。根据规则，PROBE 的高分可直接支持整体 Fake，无需依赖局部编辑证据。图像中虽无明显局部编辑迹象，但 PROBE 的高分已足够推翻“真实拍摄”的可能性，因此无需再调用 trufor 或 pim 进行局部编辑检查。局部编辑工具的测量结果不会改变整体 Fake 的结论，因为 PROBE 的高分已独立支持整体 AI 生成嫌疑，且局部工具无法提供与之冲突的证据。因此，本会话可直接结案，无需再调用任何局部工具。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-5172e76c36"], "report": "图像整体AI生成嫌疑极高（PROBE分数0.9684），足以支持Fake结论；局部编辑证据不足，故标记为Uncertain。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<planning>
Suspected Region: [0, 0, 930, 750]（TruFor c1 候选区域）
Visual Observation: 原图中该区域为人物面部及上半身，背景为白色瓷砖墙，前景为黑色标牌。人物面部纹理自然，无明显AI生成痕迹；标牌文字“AUSY AUSINER”和数字“901:333”清晰锐利，边缘与背景无融合异常。该区域在原图中为完整、自然的拍摄内容，无可见的局部编辑痕迹。
Suspected Anomalies: TruFor 异常图显示该区域响应明显（红色），但可靠性为中等（0.471），且原图内容无任何结构（如水印、logo、文字、边框）能解释该热区的位置和形状。该响应可能源于图像生成过程中的纹理或噪声，而非局部内容篡改。
Tool Target & Hypothesis: 本会话已调用 trufor 并获得 c1 候选（响应 0.752，可靠性 0.471），但该响应未被原图内容支持，且无具体结构可解释其位置和形状。因此，局部编辑证据不足，应标记为 Uncertain。无需再调用 pim，因为其无图级分数，且 TruFor 的响应已足够说明该区域无明确编辑痕迹。
</planning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-5172e76c36", "E-dffee138a7"], "report": "整图AI生成嫌疑极高（PROBE分数0.9684），支持Fake；局部编辑证据不足（TruFor c1响应0.752，可靠性0.471，但原图无结构可解释），故标记为Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 工具返回整图 AI 生成嫌疑分数 0.9684（高，[0.8,1.0]档），强烈支持整图为 AI 生成（Fake）。TruFor 工具返回局部篡改检测分数 0.8206（高，图级异常信号强），并识别出主要候选 c1（bbox [0,0,930,750]，响应 0.752，可靠性 0.471），该区域覆盖原图主体（人脸、上半身及背景），响应明显但可靠性中等。该候选的 strong_candidate 为 false（响应 0.752 未达强档 0.75 且可靠性 0.471 未达强档 0.60）。原图中该区域内容为清晰的人像与背景，无可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区。该热区位置与形状与原图中人脸及背景的自然结构不匹配，且无具体结构可解释其异常。因此，该候选 c1 支持局部编辑（Tampered），但需结合原图内容判断。由于该区域覆盖整图主体，且无自然结构可解释，该候选可作为局部编辑证据。PROBE 的高分支持整图 AI 生成，而 TruFor 的高响应区域与原图内容不匹配，进一步支持局部编辑。两者证据方向一致，均指向 Fake。局部编辑证据 c1 与整图 AI 生成证据 PROBE 一致，且无冲突。因此，整体结论为 Fake，局部 Tampered。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [0, 0, 930, 750], "reason": "TruFor 检测到该区域响应明显（0.752），可靠性中等（0.471），且原图中无可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区，该区域覆盖整图主体，与原图内容不匹配，支持局部编辑。", "evidence": ["E-dffee138a7"]}], "certainty": "High", "primary_evidence": ["E-5172e76c36", "E-dffee138a7"], "report": "整图 AI 生成嫌疑高（PROBE 0.9684），局部编辑证据强（TruFor c1 响应 0.752，覆盖主体区域），两者一致支持整体为 Fake。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:coverage_review`（msg#5）：

```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.8206（图级异常信号很强）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.752（区域响应明显），同区可靠性 0.471（中等），bbox [0, 0, 930, 750]，占全图 28.7%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [756, 406, 796, 438]，来源 trufor，平均响应 0.517377，同区可靠性 0.463447）；c3（bbox [677, 969, 707, 1000]，来源 trufor，平均响应 0.547549，同区可靠性 0.901619）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1', 'c2', 'c3']，last_check_kinds=['coverage_review']（完整 instruction 见 JSON 与报告代码定位）

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.8206（图级异常信号很强）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.752（区域响应明显），同区可靠性 0.471（中等），bbox [0, 0, 930, 750]，占全图 28.7%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:local_closing`（msg#9）：

```text
[System: LAST CHECK（深判局部结案复核）：局部 Tampered 所引用候选的预计算 strong_candidate 均为 false。强候选只是证据强度标记，不直接决定标签：TruFor 强档要求自有区域响应≥0.75 且同区可靠性≥0.60；PIM 强响应要求自有区域响应≥0.90（PIM 无可靠性图，高响应不等同于高可靠性）。若保留 Tampered，请逐项引用候选的响应、可靠性、strong_candidate 与 strength_basis，并说明除该非强候选外还有哪些有效证据（原图具体结构、同区或其他专家响应等）足以支持局部编辑；若没有足够证据，请改为 Uncertain 或 Not tampered。没有找到自然结构解释本身不能把弱证据升级为强证据。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id，并说明 strong_candidate/strength_basis 与支持 Tampered 的其他有效证据；不采纳则说明原图中与其位置形状吻合的具体结构，或改为 Uncertain（证据不足/疑点未解）或 Not tampered（已排除）。不得把已测工具写成未调用。最终结论仍由你决定。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D round 0: types=['local_closing'] source={'verdict': 'Fake', 'local_manipulation': 'Tampered'} action=rewrite_verdict allowed_retest=False next=Fake/Tampered
- G round 0: types=['coverage_review'] source={'verdict': 'Fake', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Fake/Uncertain

---

### 06. `eb_gen_037_sloth__original`

- order=43；batch=1；dataset=EditBench；真值：总体 `Fake` / 局部 `Not tampered`
- 路径：D `probe→trufor`；G `probe→trufor`（same_path）
- 终裁结果：D `Fake/Not tampered`（首裁 `Fake/Not tampered`，D 各轮 `Fake/Not tampered -> Fake/Not tampered`）
- G 首裁 `Fake/Uncertain`；G 各轮 `Fake/Uncertain -> Fake/Uncertain -> Fake/Uncertain`；G 总体结果 `correct` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4, 4]；D 各轮=[4, 4]
- 专家证据：PROBE D/G `0.979034` / `0.979034`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.166647` / `0.166647`，候选数=2，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=['candidate_followup_hint']，图片 hash 相同=True
  - TruFor 主要候选：`c1` bbox=[221,87,801,801] 响应=0.892252，可靠性=0.380641，strong_candidate=False（区域响应达到强档要求，同区可靠性未达到强档要求），area=0.258091
  - TruFor map_metrics：has_high=True，peak=0.9929，high_fraction=0.25809383392333984
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：True；D 是否含：False；G PIM 调用：False（类别=N/A，own候选数=0，strong=None，merged same-region=0，PIM候选hint=False）
- 根因主类：**A2 — A2 非强候选两不靠仍Uncertain**（子类：A2a 未编辑+同路径非强候选）
- G 终裁推理标记：unmeasured_or_uncalled_mentioned, pim_unmeasured_mentioned, cannot_exclude_mentioned, natural_or_no_visible_edit_mentioned
- D 终裁推理标记：evidence_insufficient_mentioned, strong_threshold_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 的原始分数为 0.9790，位于 [0.8, 1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。TruFor 的图级异常分数为 0.1666（图级异常信号很弱），未达诊断阈值，不构成强局部编辑证据。其主要自有候选 c1（bbox [221, 87, 801, 801]）响应 0.892（区域响应明显），但同区可靠性仅 0.381（偏低），且无具体原图结构（如水印、文字、边界）能解释该区域的异常位置与形状。该候选虽响应高，但可靠性不足，且无明确内容编辑痕迹，不足以支持局部 Tampered。因此，局部编辑判断为 Not tampered。整体 Fake 由 PROBE 的强档分数支持，局部 Not tampered 与之不冲突，因局部编辑证据不足，且 PROBE 的强档分数不因局部未测而失效。结论基于 PROBE 的强档分数和 TruFor 的低响应、低可靠性证据，无其他工具可补充，且已测工具结果不矛盾。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "整图由 AI 生成嫌疑高（PROBE 分数 0.9790，高档），局部无足够证据支持编辑（TruFor 响应低、可靠性低），故整体判定为 Fake。"}
</verdict>
```

**D 首裁 report**：整图由 AI 生成嫌疑高（PROBE 分数 0.9790，高档），局部无足够证据支持编辑（TruFor 响应低、可靠性低），故整体判定为 Fake。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 已测量整图真伪，其原始分数为 0.979034，位于 [0.8,1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，非校准概率，但其高值在本项目验证数据上表现良好（AUROC 0.986），可作为强证据。图像中树懒的面部表情、手部比例、键盘交互、黑板公式模糊性及右下角水印均符合 AI 生成的典型特征，与 PROBE 的高分一致。局部编辑问题尚未测量，但 PROBE 的高分已足以支持整体 Fake，无需依赖局部工具。若调用 trufor 或 pim，其结果可能确认局部编辑，但不会改变整体 Fake 的结论，因为局部编辑是整体 Fake 的子集，而非独立判断。因此，当前证据足以支持整体 Fake，无需再调用局部工具。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-2a3a0dbbe1"], "report": "图像整体为AI生成，PROBE高分（0.979）支持Fake；局部编辑未测量，故标记Uncertain。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 已测量整图真伪，其原始分数为 0.979034，位于 [0.8,1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。局部工具 trufor（E-7bb2709acd）已测量，返回自有候选 c1（bbox [221, 87, 801, 801]，响应 0.892，同区可靠性 0.381）和 c2（bbox [217, 212, 218, 215]，响应 0.5039，同区可靠性 0.916）。c1 响应明显但可靠性偏低，c2 响应接近阈值但可靠性高。原图中该区域为树懒主体，其毛发纹理、面部表情、手部比例和键盘交互均不自然，符合 AI 生成特征，但 trufor 未提供足够高可靠性证据支持局部 Tampered。PIM 尚未测量，但其高响应不等同于高可靠性，且当前 trufor 的响应区域（c1）与原图内容（树懒主体）高度重合，无具体结构（如水印、文字、边框）能解释其位置和形状，因此不能排除该区域为局部编辑。由于 trufor 的响应区域可靠性不足，且 PIM 未测量，局部编辑仍存疑，故标记 Uncertain。整体 Fake 由 PROBE 支持，局部 Uncertain 由 trufor 的低可靠性响应和 PIM 未测量导致。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-2a3a0dbbe1", "E-7bb2709acd"], "report": "图像整体为AI生成，PROBE高分（0.979）支持Fake；局部工具trufor（E-7bb2709acd）已测量，但其响应区域（c1）可靠性不足（0.381），且无具体结构解释热区，PIM未测量，故局部标记Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
c1（bbox [221, 87, 801, 801]）响应 0.892（区域响应明显），但同区可靠性仅 0.381（偏低），且无原图中具体结构（如水印、文字、边界）能解释其位置与形状，故不支持局部 Tampered。c2（bbox [217, 212, 218, 215]）响应 0.504（接近候选提取阈值），可靠性 0.916（高），但该区域为极小像素块（面积 3e-06），原图中无可见结构能解释其位置与形状，且响应未达强候选标准（TruFor 强候选需响应≥0.75），故不构成局部编辑证据。两个候选均未达强候选标准，且无具体原图结构解释其位置与形状，不足以支持局部 Tampered。因此，局部编辑判断为 Not tampered。整体 Fake 由 PROBE 的强档分数支持，局部 Not tampered 与之不冲突，因局部编辑证据不足，且 PROBE 的强档分数不因局部未测而失效。结论基于 PROBE 的强档分数和 TruFor 的低响应、低可靠性证据，无其他工具可补充，且已测工具结果不矛盾。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "整图由 AI 生成嫌疑高（PROBE 分数 0.9790，高档），局部无足够证据支持编辑（TruFor 响应低、可靠性低），故整体判定为 Fake。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:coverage_review`（msg#5）：

```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.1666（图级异常信号很弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.892（区域响应明显），同区可靠性 0.381（偏低），bbox [221, 87, 801, 801]，占全图 25.8%。另有 1 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [217, 212, 218, 215]，来源 trufor，平均响应 0.503914，同区可靠性 0.915964）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:local_closing`（msg#12）：

```text
[System: LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-7bb2709acd），但你的结案文本把它写成未调用或未测量。 具体问题表述：未测量，局部编辑。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id，并说明 strong_candidate/strength_basis 与支持 Tampered 的其他有效证据；不采纳则说明原图中与其位置形状吻合的具体结构，或改为 Uncertain（证据不足/疑点未解）或 Not tampered（已排除）。不得把已测工具写成未调用。最终结论仍由你决定。]
```

**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1', 'c2']，last_check_kinds=['coverage_review']（完整 instruction 见 JSON 与报告代码定位）

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.1666（图级异常信号很弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.892（区域响应明显），同区可靠性 0.381（偏低），bbox [221, 87, 801, 801]，占全图 25.8%。另有 1 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:candidate_exclusion`（msg#9）：

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [217, 212, 218, 215]，来源 trufor，可靠性 0.915964）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D round 0: types=['candidate_exclusion'] source={'verdict': 'Fake', 'local_manipulation': 'Not tampered'} action=rewrite_verdict allowed_retest=False next=Fake/Not tampered
- G round 0: types=['coverage_review'] source={'verdict': 'Fake', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Fake/Uncertain
- G round 1: types=['local_closing'] source={'verdict': 'Fake', 'local_manipulation': 'Uncertain'} action=rewrite_verdict called=None next=Fake/Uncertain

---

### 07. `genimage__Real__80f213db-3f88-4804-9493-6b862a52278a__q95`

- order=56；batch=2；dataset=GenImage；真值：总体 `Real` / 局部 `Not tampered`
- 路径：D `probe→trufor`；G `probe→trufor`（same_path）
- 终裁结果：D `Real/Not tampered`（首裁 `Real/Not tampered`，D 各轮 `Real/Not tampered -> Real/Not tampered`）
- G 首裁 `Real/Uncertain`；G 各轮 `Real/Uncertain -> Real/Uncertain`；G 总体结果 `correct` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4]；D 各轮=[4, 4]
- 专家证据：PROBE D/G `0.000145` / `0.000145`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.270249` / `0.270249`，候选数=1，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=['candidate_followup_hint']，图片 hash 相同=True
  - TruFor 主要候选：`c1` bbox=[843,392,944,434] 响应=0.715765，可靠性=0.290520，strong_candidate=False（区域响应未达到强档要求，同区可靠性未达到强档要求），area=0.003216
  - TruFor map_metrics：has_high=True，peak=0.8842，high_fraction=0.003216
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：True；D 是否含：False；G PIM 调用：False（类别=N/A，own候选数=0，strong=None，merged same-region=0，PIM候选hint=False）
- 根因主类：**A2 — A2 非强候选两不靠仍Uncertain**（子类：A2a 未编辑+同路径非强候选）
- G 终裁推理标记：cannot_exclude_mentioned, evidence_insufficient_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned
- D 终裁推理标记：evidence_insufficient_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 返回整图 AI 生成嫌疑极低（0.000145，位于 [0,0.2) 低档），显著削弱 AI 生成嫌疑，支持整体为 Real。TruFor 返回局部篡改分数 0.2702（低于其诊断阈值 0.5），无强响应候选，其唯一候选 c1（[843,392,944,434]）响应 0.716（区域响应中等）、可靠性 0.291（偏低），不足以支持局部 Tampered。原图中该区域为喷泉基座旁的照明灯，无可见编辑痕迹或结构异常可解释该热区。该候选响应位置与原图内容无冲突，但可靠性偏低且无强证据支持，不足以构成局部篡改。PROBE 低档支持整体 Real，TruFor 无强局部证据，二者无冲突。整体结论为 Real，局部无篡改证据，故 local_manipulation=Not tampered。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "整图 AI 生成嫌疑极低，局部无强篡改证据，图像为真实拍摄。"}
</verdict>
```

**D 首裁 report**：整图 AI 生成嫌疑极低，局部无强篡改证据，图像为真实拍摄。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.000145，位于 [0.0, 0.2) 低档，显著减弱了整图 AI 生成的嫌疑，支持图像为真实拍摄（Real）。该分数是模型对 AI 生成类的预测概率，未经本地校准，其方向为“越高越假”，因此极低值支持真实。PROBE 仅评估整图真伪，不涉及局部编辑，且其低分不排斥局部编辑的可能性。图像本身无明显伪影或异常纹理，视觉上符合真实夜景摄影特征。

局部编辑问题尚未测量，因此无法判断是否存在局部内容添加、删除或替换。由于 PROBE 已支持整体真实，且无视觉或局部证据指向编辑，局部编辑的判断暂无依据。若后续调用 trufor 或 pim，可能发现局部异常，但当前证据不足以支持局部 Tampered。局部 Not tampered 仅在无足够证据支持编辑时成立，而当前无任何局部测量，因此不能直接下结论。

当前证据支持整体 Real，但局部编辑状态未知。由于 PROBE 的低分不排斥局部编辑，且无局部工具测量，局部结论应为 Uncertain。整体 verdict 为 Real，但局部编辑状态无法确定，因此需标注 local_manipulation=Uncertain。报告中需说明：PROBE 支持整体真实，但无局部测量，无法判断局部是否被编辑。

</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Medium", "primary_evidence": ["E-12f5a9e0d3"], "report": "图像整体真伪由 PROBE 工具支持为真实（低分 0.000145），但局部编辑未测量，无法判断是否存在局部内容修改，故局部状态为 Uncertain。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.000145，位于 [0.0, 0.2) 低档，显著减弱了整图 AI 生成的嫌疑，支持图像为真实拍摄（Real）。该分数是模型对 AI 生成类的预测概率，未经本地校准，其方向为“越高越假”，因此极低值支持真实。PROBE 仅评估整图真伪，不涉及局部编辑，且其低分不排斥局部编辑的可能性。图像本身无明显伪影或异常纹理，视觉上符合真实夜景摄影特征。

局部编辑检测工具 trufor 返回的图级异常分数为 0.2702，低于其诊断阈值，未达到强局部编辑的判定标准。其主要候选 c1（bbox [843, 392, 944, 434]）响应值为 0.716（区域响应中等），同区可靠性为 0.291（偏低）。该候选区域位于图像右下角，原图显示为一个低矮的照明灯，其外观与周围环境一致，无明显被添加、删除或替换的痕迹。该响应区域的可靠性偏低，且无具体结构（如水印、logo、文字或已有物体边界）能解释其位置和形状，因此该候选不构成局部编辑的有力证据。结合原图内容，该区域无内容异常，且 trufor 的响应未达到强档要求，故不能支持局部 Tampered。

由于 trufor 的响应未达到强档，且无具体结构解释其位置和形状，局部编辑状态无法确定。虽然 PROBE 支持整体真实，但局部编辑未被证实，因此局部结论应为 Uncertain。报告中需说明：PROBE 支持整体真实，但局部编辑未被证实，故局部状态为 Uncertain。

</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Medium", "primary_evidence": ["E-12f5a9e0d3", "E-834a2dbf88"], "report": "图像整体真伪由 PROBE 工具支持为真实（低分 0.000145），局部编辑检测工具 trufor 未发现强局部编辑证据（候选 c1 响应中等、可靠性偏低，且无具体结构解释其位置和形状），故局部状态为 Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
TruFor 候选 c1（[843,392,944,434]）响应 0.716（区域响应中等）、可靠性 0.291（偏低），未达强候选标准（TruFor 强需响应≥0.75 且可靠性≥0.60）。该区域原图内容为喷泉基座旁的照明灯，无可见编辑痕迹或结构异常可解释该热区。响应位置与原图内容无冲突，但可靠性偏低且无强证据支持，不足以构成局部篡改。PROBE 低档支持整体 Real，TruFor 无强局部证据，二者无冲突。整体结论为 Real，局部无篡改证据，故 local_manipulation=Not tampered。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "整图 AI 生成嫌疑极低，局部无强篡改证据，图像为真实拍摄。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:coverage_review`（msg#5）：

```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.2702（图级异常信号偏弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.716（区域响应中等），同区可靠性 0.291（偏低），bbox [843, 392, 944, 434]，占全图 0.3%。本次没有其他已测局部专家的自有候选，不能声称两位同区。本次为复核后返回，主要候选同上。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1']，last_check_kinds=['coverage_review']（完整 instruction 见 JSON 与报告代码定位）

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.2702（图级异常信号偏弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.716（区域响应中等），同区可靠性 0.291（偏低），bbox [843, 392, 944, 434]，占全图 0.3%。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:candidate_exclusion`（msg#9）：

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [843, 392, 944, 434]，来源 trufor，可靠性 0.29052）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D round 0: types=['candidate_exclusion'] source={'verdict': 'Real', 'local_manipulation': 'Not tampered'} action=rewrite_verdict allowed_retest=False next=Real/Not tampered
- G round 0: types=['coverage_review'] source={'verdict': 'Real', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Real/Uncertain

---

### 08. `genimage__Real__f2d0301f-130a-496e-9510-4193b1d699ba__q95`

- order=58；batch=2；dataset=GenImage；真值：总体 `Real` / 局部 `Not tampered`
- 路径：D `probe→trufor`；G `probe→trufor→pim`（different_path_pim）
- 终裁结果：D `Real/Not tampered`（首裁 `Real/Not tampered`，D 各轮 `Real/Not tampered -> Real/Not tampered -> Real/Not tampered`）
- G 首裁 `Real/Uncertain`；G 各轮 `Real/Uncertain -> Real/Uncertain -> Real/Uncertain`；G 总体结果 `correct` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 1, 4, 4, 6]；D 各轮=[4, 4, 4]
- 专家证据：PROBE D/G `0.000342` / `0.000342`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.177235` / `0.177235`，候选数=3，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=['candidate_followup_hint']，图片 hash 相同=True
  - TruFor 主要候选：`c1` bbox=[160,938,236,1000] 响应=0.603165，可靠性=0.591617，strong_candidate=False（区域响应未达到强档要求，同区可靠性未达到强档要求），area=0.003015
  - TruFor map_metrics：has_high=True，peak=0.7983，high_fraction=0.005062750333778371
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：True；D 是否含：False；G PIM 调用：True（类别=no_own_candidate，own候选数=0，strong=False，merged same-region=0，PIM候选hint=False）
  - PIM 自有候选摘要：无自有候选
- 根因主类：**A2 — A2 非强候选两不靠仍Uncertain**（子类：A2b 未编辑+PIM路径非强候选/PIM无自有候选）
- G 终裁推理标记：unmeasured_or_uncalled_mentioned, cannot_exclude_mentioned, evidence_insufficient_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned
- D 终裁推理标记：evidence_insufficient_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 返回的整图 AI 生成判别分数为 0.000342（方向：Real），位于 [0.0, 0.2) 低档，大幅减弱整图 AI 生成嫌疑，不支持整体 Fake，也不排除局部编辑。TruFor 返回的局部篡改检测分数为 0.177235（方向：低于诊断阈值），无强响应，未提供足够证据支持局部 Tampered。其三个自有候选（c1、c2、c3）的响应均未达强档（TruFor 强档要求：区域响应≥0.75 且同区可靠性≥0.60），且可靠性多为中等或偏低。c1 候选（[160, 938, 236, 1000]）响应 0.603、可靠性 0.592，虽为中等响应，但其位置在图像右下角，原图显示为建筑边缘与地面交界处，无明显内容编辑痕迹，且无具体结构（如水印、文字、边框）能解释该热区，故不支持局部 Tampered。c2、c3 候选响应更低、可靠性更低，且位置更小，更无具体结构解释。因此，局部编辑证据不足，无法支持 Tampered。整体证据指向 Real，且无局部篡改支持。结论：整体 Real，局部 Not tampered。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-5a2bd711af", "E-d2d8841903"], "report": "整图 AI 生成判别分数极低（0.0003），支持真实；局部篡改检测无强响应，候选区域无具体结构解释，支持未篡改。"}
</verdict>
```

**D 首裁 report**：整图 AI 生成判别分数极低（0.0003），支持真实；局部篡改检测无强响应，候选区域无具体结构解释，支持未篡改。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.000342，位于 [0.0, 0.2) 低档区间，显著减弱了整图 AI 生成的嫌疑，支持整体为 Real。该分数未经过本地校准，是模型对 AI 生成类的预测概率，其方向为 Real，但不能单独作为整体真伪的最终结论，也不能排除局部编辑的可能性。视觉上，图像整体呈现自然的城市夜景，无明显压缩块或传感器噪声，但建筑玻璃幕墙的反射和灯光分布存在轻微不自然感，可能为局部编辑或生成痕迹，需进一步局部工具验证。

由于 PROBE 仅提供整图真伪倾向，未涉及局部编辑判断，且当前图像中无明显局部编辑的视觉线索，但为确保完整性，应调用局部编辑工具（trufor 或 pim）进行验证。考虑到图像中无明确可疑区域，优先调用 trufor 进行全局局部编辑检测，其返回的 anomaly_map 和 confidence_map 可提供更精细的局部编辑证据。

调用 trufor 后，若其返回的局部编辑分数低于阈值且无高响应区域，则可支持 Not tampered；若返回高响应区域且可靠性高，则需结合原图内容判断是否为可解释结构（如水印、边框等）或真实编辑痕迹。若 trufor 未检测到异常，可跳过 pim，因 pim 仅提供 anomaly_map，无可靠性评估，且在无明确局部可疑区域时，其结果可能无法提供额外支持。

当前 PROBE 已支持整体 Real，但局部编辑仍需验证。若 trufor 返回低分数且无高响应区域，则可支持 Not tampered；若返回高响应区域，需结合原图内容判断是否为可解释结构或真实编辑痕迹。若 trufor 未检测到异常，可跳过 pim，因 pim 仅提供 anomaly_map，无可靠性评估，且在无明确局部可疑区域时，其结果可能无法提供额外支持。

综上，当前证据支持整体为 Real，但局部编辑仍需进一步验证。调用 trufor 以获取局部编辑证据，若其结果支持 Not tampered，则可结案；若其结果支持 Tampered，则整体 verdict 必须为 Fake，但当前 PROBE 分数支持 Real，需进一步分析是否为 AI 生成或局部编辑导致的不自然感。

</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Medium", "primary_evidence": ["E-5a2bd711af"], "report": "整图真伪倾向支持 Real（PROBE 分数 0.000342，低档），但局部编辑尚未验证，存在轻微不自然感，需进一步局部工具确认。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.000342，位于 [0.0, 0.2) 低档区间，显著减弱了整图 AI 生成的嫌疑，支持整体为 Real。该分数未经过本地校准，是模型对 AI 生成类的预测概率，其方向为 Real，但不能单独作为整体真伪的最终结论，也不能排除局部编辑的可能性。

trufor 工具返回的局部编辑检测分数为 0.1772，低于其诊断阈值，未达到强局部编辑响应。其返回的三个候选（c1、c2、c3）均未达到强候选标准（TruFor 强候选需区域响应≥0.75 且同区可靠性≥0.60），且响应强度（中等）和可靠性（中等/偏低）不足以支持局部 Tampered。其中，c1（bbox [160, 938, 236, 1000]）响应 0.603、可靠性 0.592，位于图像底部边缘区域，原图内容为街道和建筑底部，无明显编辑痕迹或可解释结构；c2 和 c3 响应和可靠性更低，且位置更小，不足以构成局部编辑的证据。

pim 工具返回的局部异常热图未在任何区域形成高响应候选（高响应像素为 0），且其返回的候选均来自 trufor，不能算作 PIM 的确认。pim 未在 trufor 的候选区域提供佐证，但其无图级分数和可靠性图，无法独立支持或否定 trufor 的检测结果。

视觉上，图像整体呈现自然的城市夜景，无明显压缩块或传感器噪声，但建筑玻璃幕墙的反射和灯光分布存在轻微不自然感，可能为AI生成或局部编辑的迹象。然而，trufor 的检测结果未发现强局部编辑响应，且其候选区域未提供足够证据支持编辑或可解释结构。

由于 trufor 未检测到强局部编辑响应，且其候选区域未提供足够证据支持编辑或可解释结构，局部编辑仍为 Uncertain。pim 未提供独立证据，但其无图级分数和可靠性图，无法改变 trufor 的结论。

</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Medium", "primary_evidence": ["E-5a2bd711af", "E-d2d8841903", "E-b97166161a"], "report": "整图真伪倾向支持 Real（PROBE 分数 0.000342，低档），局部编辑未检测到强响应（trufor 分数 0.1772，低于阈值），pim 未提供独立证据，无足够证据支持局部 Tampered 或 Not tampered，故局部为 Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
c3 候选（bbox [155, 530, 203, 554]）位于图像中上部，原图显示为建筑立面与街道交界处的灯光和阴影区域，无可见文字、水印、logo、时间戳、边框或UI叠加等非内容结构。该区域响应 0.567（区域响应中等），可靠性 0.529（中等），未达 TruFor 强候选标准（响应≥0.75 且可靠性≥0.60）。其位置和形状与原图中建筑立面的自然光影过渡相符，无具体内容编辑痕迹。因此，该候选可解释为自然光影变化，不支持局部 Tampered。c1 候选（[160, 938, 236, 1000]）位于图像右下角，原图显示为建筑边缘与地面交界处，无明显内容编辑痕迹，且无具体结构解释，故不支持局部 Tampered。c2 候选（[206, 526, 238, 556]）响应 0.619，可靠性 0.376，位置与 c3 类似，同样无具体结构解释。因此，所有候选均无具体结构支持编辑，局部编辑证据不足，支持 Not tampered。整体证据支持 Real，且无局部篡改支持。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-5a2bd711af", "E-d2d8841903"], "report": "整图 AI 生成判别分数极低（0.0003），支持真实；局部篡改检测无强响应，候选区域无具体结构解释，支持未篡改。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:closing_consistency+coverage_review`（msg#5）：

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.1772（图级异常信号很弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.603（区域响应中等），同区可靠性 0.592（中等），bbox [160, 938, 236, 1000]，占全图 0.3%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [206, 526, 238, 556]，来源 trufor，平均响应 0.619489，同区可靠性 0.376062）；c3（bbox [155, 530, 203, 554]，来源 trufor，平均响应 0.567213，同区可靠性 0.528813）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:closing_consistency`（msg#12）：

```text
[System: LAST CHECK（深判结案一致性复核）：你的结案文本把 `pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。]
```
- `deep_local_hint`（msg#16）：

```text
[System: 深判局部证据提示：本次 `pim` 已测。 现有候选 c1 · TruFor：响应 0.603（区域响应中等），同区可靠性 0.592（中等），bbox [160, 938, 236, 1000]，占全图 0.3% 属于已测的其他专家，不能算作 PIM 的确认。 PIM 未在该区域提供佐证（若本次未指定请求框，表示 PIM 未形成自有高响应候选，具体请求框/此前候选区域响应见 pim_region_check；不能据此直接否定 TruFor 的独立证据）。已有 TruFor 证据仍按其区域响应和同区可靠性判断。]
```

**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1', 'c2', 'c3']，last_check_kinds=['closing_consistency', 'coverage_review']（完整 instruction 见 JSON 与报告代码定位）

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.1772（图级异常信号很弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.603（区域响应中等），同区可靠性 0.592（中等），bbox [160, 938, 236, 1000]，占全图 0.3%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:candidate_exclusion`（msg#9）：

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [206, 526, 238, 556]，来源 trufor，可靠性 0.376062）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]
```
- `last_check:candidate_exclusion`（msg#11）：

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c3（bbox [155, 530, 203, 554]，来源 trufor，可靠性 0.528813）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D round 0: types=['candidate_exclusion'] source={'verdict': 'Real', 'local_manipulation': 'Not tampered'} action=rewrite_verdict allowed_retest=False next=Real/Not tampered
- D round 1: types=['candidate_exclusion'] source={'verdict': 'Real', 'local_manipulation': 'Not tampered'} action=rewrite_verdict allowed_retest=False next=Real/Not tampered
- G round 0: types=['closing_consistency', 'coverage_review'] source={'verdict': 'Real', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Real/Uncertain
- G round 1: types=['closing_consistency'] source={'verdict': 'Real', 'local_manipulation': 'Uncertain'} action=retest called=['pim'] next=Real/Uncertain

---

### 09. `mnw__ByteDance_Seedream_v4__ByteDance_Seedream_v4_5031423831f141708a19c9aac__q95`

- order=63；batch=2；dataset=MNW；真值：总体 `Fake` / 局部 `Not tampered`
- 路径：D `probe→trufor`；G `probe→trufor`（same_path）
- 终裁结果：D `Fake/Not tampered`（首裁 `Fake/Not tampered`，D 各轮 `Fake/Not tampered -> Fake/Not tampered`）
- G 首裁 `Fake/Uncertain`；G 各轮 `Fake/Uncertain -> Fake/Uncertain`；G 总体结果 `correct` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4]；D 各轮=[4, 4]
- 专家证据：PROBE D/G `0.999935` / `0.999935`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.093707` / `0.093707`，候选数=3，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=['candidate_followup_hint']，图片 hash 相同=True
  - TruFor 主要候选：`c1` bbox=[513,714,676,1000] 响应=0.633269，可靠性=0.374008，strong_candidate=False（区域响应未达到强档要求，同区可靠性未达到强档要求），area=0.021196
  - TruFor map_metrics：has_high=True，peak=0.9388，high_fraction=0.034570812020460355
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：True；D 是否含：False；G PIM 调用：False（类别=N/A，own候选数=0，strong=None，merged same-region=0，PIM候选hint=False）
- 根因主类：**A2 — A2 非强候选两不靠仍Uncertain**（子类：A2a 未编辑+同路径非强候选）
- G 终裁推理标记：cannot_exclude_mentioned, evidence_insufficient_mentioned, natural_or_no_visible_edit_mentioned
- D 终裁推理标记：evidence_insufficient_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 返回的整图 AI 生成判别分数为 0.9999（高），落在 [0.8,1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持总体 Fake。TruFor 返回的局部篡改检测分数为 0.0937（低），图级异常信号弱，且其三个自有候选（c1、c2、c3）的响应均未达强档（区域响应中等或接近阈值），同区可靠性均偏低或中等（c1 可靠性 0.374，c2 0.399，c3 0.447），不构成局部 Tampered 的独立证据。c1 候选区域 [513, 714, 676, 1000]（占全图 2.1%）在原图中为工匠的右臂与躯干交界处，该区域视觉上为自然人体皮肤与皮革围裙的过渡，无可见编辑痕迹或结构异常，且 TruFor 的响应与可靠性均不足，无法支持局部 Tampered。其他候选区域（c2、c3）响应更低、面积更小，且无具体结构可解释其异常。因此，局部编辑证据不足，无法支持 Tampered。整体证据指向整图 AI 生成，但无局部编辑证据。根据规则，局部 Tampered 时总体必须为 Fake，但此处局部未达 Tampered，故总体可为 Fake 或 Uncertain。然而，PROBE 的高分已足够支持总体 Fake，且局部证据未否定该结论。因此，最终结论为总体 Fake，局部 Not tampered。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "整图 AI 生成嫌疑高（PROBE 分数 0.9999），局部无编辑证据（TruFor 分数 0.0937，候选响应弱且可靠性低），故判整图为 Fake，局部未被篡改。"}
</verdict>
```

**D 首裁 report**：整图 AI 生成嫌疑高（PROBE 分数 0.9999），局部无编辑证据（TruFor 分数 0.0937，候选响应弱且可靠性低），故判整图为 Fake，局部未被篡改。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.999935，位于 [0.8, 1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其原始值和阈值（0.5）已记录，且在历史验证数据上表现良好（AUROC 0.986）。此分数不等同于“整图由 AI 生成”，也不排除局部编辑，但其高值足以支持整体 Fake。图像中无明显局部编辑痕迹，但 PROBE 的高分表明其整体生成可能性极高，因此整体判定为 Fake。

局部编辑方面，尚未调用 trufor 或 pim 工具，因此无法确认是否存在局部编辑。但根据 PROBE 的高分，若存在局部编辑，其整体生成嫌疑仍会增强，因此局部编辑的判定仍为 Uncertain。由于 PROBE 的高分已支持整体 Fake，局部编辑的不确定性不影响整体结论。

综合判断：图像整体为 AI 生成，局部编辑无法确认，但整体 Fake 判定成立。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-20d673f3be"], "report": "图像整体为AI生成，局部编辑无法确认，但整体判定为Fake。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.999935，位于 [0.8, 1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其原始值和阈值（0.5）已记录，且在历史验证数据上表现良好（AUROC 0.986）。此分数不等同于“整图由 AI 生成”，也不排除局部编辑，但其高值足以支持整体 Fake。

局部编辑方面，trufor 工具返回的局部篡改检测分数为 0.0937，远低于其诊断阈值（0.5），图级异常信号很弱。其三个自有候选（c1、c2、c3）的平均响应均在 0.57-0.64 之间，属于“区域响应中等”，同区可靠性均在 0.37-0.45 之间，属于“偏低”或“中等”。这些候选区域（如 c1 [513, 714, 676, 1000]）在原图中对应的是铁匠的围裙、工具和铁砧等自然内容区域，无明显可见的编辑痕迹或异常结构。这些响应区域的原图内容与异常响应无直接关联，且无具体结构（如水印、logo、文字或已有物体边界）能解释其位置和形状。因此，trufor 的响应不足以支持局部 Tampered，且无具体反证排除，故局部编辑判定为 Uncertain。

综合判断：图像整体为 AI 生成，局部编辑无法确认，但整体 Fake 判定成立。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-20d673f3be", "E-174fe2fb9c"], "report": "图像整体为AI生成，局部编辑无法确认，但整体判定为Fake。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 的高分（0.9999，[0.8,1.0] 高档）已足够支持总体 Fake，且局部证据未否定该结论。对于 TruFor 的三个候选（c1、c2、c3），其响应均未达强档（区域响应中等或接近阈值），同区可靠性均偏低或中等（c1 0.374，c2 0.399，c3 0.447），不构成局部 Tampered 的独立证据。c1 候选区域 [513, 714, 676, 1000] 在原图中为工匠的右臂与躯干交界处，该区域视觉上为自然人体皮肤与皮革围裙的过渡，无可见编辑痕迹或结构异常，且 TruFor 的响应与可靠性均不足，无法支持局部 Tampered。c2 候选区域 [682, 930, 797, 1000] 位于工匠右臂下部，原图中为自然皮肤与围裙的过渡，无编辑痕迹，响应低且可靠性中等，不足以支持编辑。c3 候选区域 [344, 737, 372, 868] 位于工匠左臂，原图中为自然皮肤与围裙的过渡，无编辑痕迹，响应低且可靠性中等，不足以支持编辑。因此，所有候选均未达到强候选标准，且原图内容可解释其位置和形状，无具体结构支持编辑。局部证据不足，无法支持 Tampered，故判局部 Not tampered。总体 Fake 由 PROBE 高分支持，局部 Not tampered 由 TruFor 低分和原图内容支持，二者一致。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "整图 AI 生成嫌疑高（PROBE 分数 0.9999），局部无编辑证据（TruFor 分数 0.0937，候选响应弱且可靠性低，原图内容可解释所有候选位置），故判整图为 Fake，局部未被篡改。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:closing_consistency+coverage_review`（msg#5）：

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.0937（图级异常信号很弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.633（区域响应中等），同区可靠性 0.374（偏低），bbox [513, 714, 676, 1000]，占全图 2.1%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [682, 930, 797, 1000]，来源 trufor，平均响应 0.643154，同区可靠性 0.399455）；c3（bbox [344, 737, 372, 868]，来源 trufor，平均响应 0.573318，同区可靠性 0.447343）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1', 'c2', 'c3']，last_check_kinds=['closing_consistency', 'coverage_review']（完整 instruction 见 JSON 与报告代码定位）

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.0937（图级异常信号很弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.633（区域响应中等），同区可靠性 0.374（偏低），bbox [513, 714, 676, 1000]，占全图 2.1%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:candidate_exclusion`（msg#9）：

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [513, 714, 676, 1000]，来源 trufor，可靠性 0.374008）；c2（bbox [682, 930, 797, 1000]，来源 trufor，可靠性 0.399455）；c3（bbox [344, 737, 372, 868]，来源 trufor，可靠性 0.447343）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D round 0: types=['candidate_exclusion'] source={'verdict': 'Fake', 'local_manipulation': 'Not tampered'} action=rewrite_verdict allowed_retest=False next=Fake/Not tampered
- G round 0: types=['closing_consistency', 'coverage_review'] source={'verdict': 'Fake', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Fake/Uncertain

---

### 10. `mnw__DIV2K_valid_HR__0802__q95`

- order=64；batch=2；dataset=MNW；真值：总体 `Real` / 局部 `Not tampered`
- 路径：D `probe→trufor`；G `probe→trufor`（same_path）
- 终裁结果：D `Real/Not tampered`（首裁 `Real/Not tampered`，D 各轮 `Real/Not tampered -> Real/Not tampered`）
- G 首裁 `Real/Uncertain`；G 各轮 `Real/Uncertain -> Real/Uncertain`；G 总体结果 `correct` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4]；D 各轮=[4, 4]
- 专家证据：PROBE D/G `0.154505` / `0.154505`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.654704` / `0.654704`，候选数=3，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=['candidate_followup_hint']，图片 hash 相同=True
  - TruFor 主要候选：`c1` bbox=[541,546,890,847] 响应=0.788257，可靠性=0.508057，strong_candidate=False（区域响应达到强档要求，同区可靠性未达到强档要求），area=0.049384
  - TruFor map_metrics：has_high=True，peak=0.9987，high_fraction=0.18280879460928914
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：True；D 是否含：False；G PIM 调用：False（类别=N/A，own候选数=0，strong=None，merged same-region=0，PIM候选hint=False）
- 根因主类：**A2 — A2 非强候选两不靠仍Uncertain**（子类：A2a 未编辑+同路径非强候选）
- G 终裁推理标记：unmeasured_or_uncalled_mentioned, pim_unmeasured_mentioned, evidence_insufficient_mentioned, natural_or_no_visible_edit_mentioned
- D 终裁推理标记：evidence_insufficient_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 返回的整图 AI 生成判别分数为 0.1545（低档，方向为 Real），显著弱化了整图由 AI 生成的嫌疑，不支持整体 Fake。TruFor 返回的局部篡改检测分数为 0.6547（较高，方向为局部篡改候选），其主要自有候选 c1（bbox [541, 546, 890, 847]）响应值 0.788（区域响应明显），同区可靠性 0.508（中等）。该候选区域在原图中为密集的青黄相间果实堆叠区，无可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区的位置和形状。该区域的高响应与原图内容无自然结构解释，且 TruFor 的响应与可靠性均未达到强候选标准（TruFor 强候选需响应≥0.75 且可靠性≥0.60）。因此，该候选虽为局部篡改候选，但不足以独立支持局部 Tampered，且无具体编辑痕迹或内容替换证据。综合来看，PROBE 的低档分数支持整图真实，TruFor 的局部候选因缺乏强证据和具体反证，不足以支持局部 Tampered。整体证据指向整图真实，局部无足够证据支持篡改。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor"], "report": "整图AI生成判别分数低（0.1545），支持真实；局部篡改候选响应高但无强证据或具体反证，不足以支持局部篡改。"}
</verdict>
```

**D 首裁 report**：整图AI生成判别分数低（0.1545），支持真实；局部篡改候选响应高但无强证据或具体反证，不足以支持局部篡改。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.1545，位于 [0.0, 0.2) 低档，显著减弱了整图 AI 生成的嫌疑，支持整体为 Real。该分数未经过本地校准，但其方向明确指向 Real，且在项目验证数据上表现良好（AUROC 0.986）。图像内容为密集的青柠和黄柠，纹理、光照和色彩过渡自然，无明显合成痕迹或异常边缘，与 PROBE 的低分结果一致。

局部编辑方面，目前尚未调用任何局部工具（trufor 或 pim），因此无法判断是否存在局部添加、删除或替换。由于图像整体呈现自然水果堆叠状态，无明显可疑区域，但局部编辑的判断需依赖局部工具的测量结果。若调用 trufor 或 pim，可能发现局部异常，但当前无任何局部测量支持或排除局部编辑。

根据规则，局部未测量时不能直接判定为 Not tampered，必须等待局部工具测量结果。由于 PROBE 已支持整体 Real，但局部编辑尚未测量，因此局部结论应为 Uncertain，而非 Not tampered。同时，由于局部工具尚未尝试，且预算允许，应优先调用局部工具以补充证据。

综上，当前证据支持整体为 Real，但局部编辑尚未测量，因此局部结论为 Uncertain。由于局部工具尚未尝试，且预算允许，应优先调用局部工具以补充证据。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Medium", "primary_evidence": ["E-1fb838e896"], "report": "图像整体为真实拍摄，PROBE 低分支持 Real；但局部编辑未测量，故局部结论为 Uncertain。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<reasoning>
TruFor 返回的局部篡改检测分数为 0.6547，高于其诊断阈值，表明存在局部编辑候选。主要候选 c1（bbox [541, 546, 890, 847]）的平均响应为 0.788（区域响应明显），同区可靠性为 0.508（中等）。该区域在原图中为密集青柠堆叠区，无明显可见结构（如水印、logo、文字或已有物体边界）能解释该热区的位置和形状。响应区域与原图内容无自然结构解释，且可靠性中等，不足以独立支持局部 Tampered。其他候选 c2 和 c3 响应更高但可靠性更低，同样缺乏具体原图结构解释。因此，现有证据不足以支持局部 Tampered，局部结论应为 Uncertain。PROBE 低分支持整体 Real，但局部编辑未被证实，故局部结论为 Uncertain。pim 尚未测量，但其高响应不等同于高可靠性，且当前无具体疑点需其补充，故可跳过。整体结论为 Real，局部为 Uncertain，符合证据。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Medium", "primary_evidence": ["E-1fb838e896", "E-4153414308"], "report": "图像整体为真实拍摄，PROBE 低分支持 Real；局部编辑未被证实，故局部结论为 Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
TruFor 返回的候选 c3（bbox [357, 351, 551, 482]）响应值 0.8427（区域响应明显），同区可靠性 0.4838（中等）。该区域在原图中为密集的青黄相间果实堆叠区，无可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区的位置和形状。该候选虽响应高，但未达到强候选标准（TruFor 强候选需响应≥0.75 且可靠性≥0.60），且无具体编辑痕迹或内容替换证据。结合原图内容，该区域为自然果实堆叠，无任何结构能解释该热区的异常响应。因此，该候选虽为局部篡改候选，但不足以独立支持局部 Tampered，且无具体反证。综合来看，PROBE 的低档分数支持整图真实，TruFor 的局部候选因缺乏强证据和具体反证，不足以支持局部 Tampered。整体证据指向整图真实，局部无足够证据支持篡改。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor"], "report": "整图AI生成判别分数低（0.1545），支持真实；局部篡改候选响应高但无强证据或具体反证，不足以支持局部篡改。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:closing_consistency+coverage_review`（msg#5）：

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.6547（图级异常信号明显）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.788（区域响应明显），同区可靠性 0.508（中等），bbox [541, 546, 890, 847]，占全图 4.9%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [655, 355, 847, 513]，来源 trufor，平均响应 0.83498，同区可靠性 0.581669）；c3（bbox [357, 351, 551, 482]，来源 trufor，平均响应 0.842726，同区可靠性 0.483852）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1', 'c2', 'c3']，last_check_kinds=['closing_consistency', 'coverage_review']（完整 instruction 见 JSON 与报告代码定位）

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.6547（图级异常信号明显）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.788（区域响应明显），同区可靠性 0.508（中等），bbox [541, 546, 890, 847]，占全图 4.9%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:candidate_exclusion`（msg#9）：

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c3（bbox [357, 351, 551, 482]，来源 trufor，可靠性 0.483852）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D round 0: types=['candidate_exclusion'] source={'verdict': 'Real', 'local_manipulation': 'Not tampered'} action=rewrite_verdict allowed_retest=False next=Real/Not tampered
- G round 0: types=['closing_consistency', 'coverage_review'] source={'verdict': 'Real', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Real/Uncertain

---

### 11. `mnw__DIV2K_valid_HR__0805__q95`

- order=65；batch=2；dataset=MNW；真值：总体 `Real` / 局部 `Not tampered`
- 路径：D `probe→trufor`；G `probe→trufor→pim`（different_path_pim）
- 终裁结果：D `Real/Not tampered`（首裁 `Real/Not tampered`，D 各轮 `Real/Not tampered`）
- G 首裁 `Uncertain/Uncertain`；G 各轮 `Uncertain/Uncertain -> Uncertain/Uncertain -> Uncertain/Uncertain -> Uncertain/Uncertain`；G 总体结果 `active_abstain` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4, 4, 6, 6]；D 各轮=[4]
- 专家证据：PROBE D/G `0.001150` / `0.001150`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.000474` / `0.000474`，候选数=0，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=[]，图片 hash 相同=True
  - TruFor 无高响应候选（candidate_regions=[]）。
  - TruFor map_metrics：has_high=False，peak=0.2516，high_fraction=0.0
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：False；D 是否含：False；G PIM 调用：True（类别=own_nonstrong_candidate，own候选数=2，strong=False，merged same-region=0，PIM候选hint=True）
  - PIM 自有候选摘要：c1 bbox=[321,400,405,492] 响应=0.6895 strong=False；c2 bbox=[357,494,367,498] 响应=0.5266 strong=False
- 根因主类：**A1 — A1 无TruFor高响应候选仍Uncertain**（子类：A1b 无候选+PIM路径(PIM中等候选)）
- G 终裁推理标记：unmeasured_or_uncalled_mentioned, cannot_exclude_mentioned, evidence_insufficient_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned, says_local_unmeasured_after_measurement
- D 终裁推理标记：cannot_exclude_mentioned, natural_or_no_visible_edit_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 的原始分数为 0.00115，位于 [0.0, 0.2) 低档，大幅减弱整图 AI 生成嫌疑，不支持整体 Fake，也不排除局部编辑。TruFor 的局部篡改检测分数为 0.000474，远低于其诊断阈值，未形成任何高响应候选，且其提供的异常图与置信度图在该区域均为低响应/高置信，未发现足以支持局部编辑的证据。图像内容为狼的毛发特写，纹理自然，无可见的添加、删除或替换痕迹。PROBE 的低分与 TruFor 的低分共同指向图像为真实拍摄，且无局部编辑。无其他工具可调用，证据充分支持当前结论。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-28d7cd9116", "E-155c5e878d"], "report": "图像整体为真实拍摄，无局部编辑痕迹。"}
</verdict>
```

**D 首裁 report**：图像整体为真实拍摄，无局部编辑痕迹。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 已测量整图真伪，其原始分数为 0.00115，位于 [0.0, 0.2) 低档，方向为 Real，显著减弱整图 AI 生成嫌疑。该分数未校准，不能直接作为概率，但其低值支持图像为真实拍摄。局部编辑方面，尚未调用任何局部工具（trufor 或 pim），因此无法判断是否存在局部内容添加、删除或替换。由于 PROBE 低分支持 Real，且无局部工具测量，当前证据不足以支持局部 Tampered，但也不能排除局部编辑，因为 PROBE 低分不排斥局部编辑。整体证据指向 Real，但局部问题未解决，因此不能直接下结论。由于预算允许且局部工具尚未尝试，应调用 trufor 或 pim 以补充局部证据。但根据规则，若只用一个工具结案，需说明第二个测量不会实质改变结论。当前 PROBE 低分已支持 Real，若局部工具测量结果为 Not tampered 或 Uncertain，不会改变整体 Real 的结论；若局部工具测量结果为 Tampered，则整体必须为 Fake，但当前无局部证据支持 Tampered。因此，当前证据支持整体 Real，但局部未测量，故整体结论为 Uncertain。局部未测量，不能直接下结论，需补充局部证据。
</reasoning>
<verdict>
{"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Low", "primary_evidence": ["E-28d7cd9116"], "report": "整图真伪证据支持真实拍摄，但局部编辑未测量，无法判断是否存在局部内容修改，故整体结论为不确定。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 已测量整图真伪，其原始分数为 0.00115，位于 [0.0, 0.2) 低档，方向为 Real，显著减弱整图 AI 生成嫌疑。局部编辑方面，trufor 已测量，其局部篡改检测分数为 0.000474，位于低档，低于其诊断阈值，未形成强局部响应，不构成局部 Tampered 的证据。pim 已测量，其主要候选 c1（bbox [321, 400, 405, 492]）响应 0.689（区域响应中等），位置中部，占全图 0.5%。该响应区域为狼眼周围毛发，原图内容自然，无可见编辑痕迹或结构能解释该热区。PIM 无独立可靠性图，高响应不等同于高可靠性，且该响应未达到强档要求（PIM 强响应需≥0.90）。因此，该候选不支持局部 Tampered。pim 另一候选 c2（bbox [357, 494, 367, 498]）响应 0.52656，位置中部，但响应较低，不构成强候选。综合来看，trufor 未形成高响应候选，pim 的响应区域为自然毛发，无具体结构解释，且响应未达强档，因此无法支持局部 Tampered。整体证据指向 Real，但局部未测量，故整体结论为 Uncertain。由于 pim 已测量，且其响应区域为自然毛发，无具体结构解释，因此不能支持局部 Tampered，但也不能排除局部编辑，故整体结论为 Uncertain。
</reasoning>
<verdict>
{"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Low", "primary_evidence": ["E-28d7cd9116", "E-155c5e878d", "E-47815aab75"], "report": "整图真伪证据支持真实拍摄，局部编辑已测量：trufor 未形成高响应候选，pim 的响应区域为自然毛发，无具体结构解释，且响应未达强档，无法支持局部 Tampered，但也不能排除局部编辑，故整体结论为不确定。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 的原始分数为 0.00115，位于 [0.0, 0.2) 低档，大幅减弱整图 AI 生成嫌疑，不支持整体 Fake，也不排除局部编辑。TruFor 的局部篡改检测分数为 0.000474，远低于其诊断阈值，未形成任何高响应候选，且其提供的异常图与置信度图在该区域均为低响应/高置信，未发现足以支持局部编辑的证据。图像内容为狼的毛发特写，纹理自然，无可见的添加、删除或替换痕迹。PROBE 的低分与 TruFor 的低分共同指向图像为真实拍摄，且无局部编辑。无其他工具可调用，证据充分支持当前结论。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-28d7cd9116", "E-155c5e878d"], "report": "图像整体为真实拍摄，无局部编辑痕迹。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:coverage_review+closing_gap`（msg#5）：

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案补测复核）：你的结案以“trufor、pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 已测。 当前没有该专家自己的高响应候选。 TruFor 未在该区域提供佐证。已有 PIM 证据仍按其区域响应判断。]
```
- `last_check:local_closing+closing_gap`（msg#12）：

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-155c5e878d），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请保留并修正上述全部问题：若需要补测，请从仍适用且可调用的局部工具中选择一个（当前仍可调用：`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接结案，请先按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id，并说明候选的 strong_candidate/strength_basis 以及除该候选外仍有哪些有效证据足以支持 Tampered；不能采纳则说明原图中哪个具体结构能解释该候选，或将局部改为 Uncertain（证据不足/疑点未解）或 Not tampered（已排除）。若直接结案而不调用仍可用的局部工具（当前仍可调用：`pim`），请结合当前图像、已有证据和该工具能力说明为什么它无法实质解决剩余疑点或补测为何不会改变结论；总体已经明确不能单独作为跳过局部调查的理由。不得把已测工具写成未调用。最终结论仍由你决定。
LAST CHECK（深判结案补测复核）：你的结案以“pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。]
```
- `deep_local_hint`（msg#16）：

```text
[System: 深判局部证据提示：PIM 无图级分数、无独立可靠性图。本次 `pim` 返回主要候选（本专家自有）c1 · PIM：响应 0.689（区域响应中等），bbox [321, 400, 405, 492]，占全图 0.5%，位置 中部。另有 1 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [357, 494, 367, 498]，来源 pim，平均响应 0.52656，同区可靠性 不可用）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。本次 PIM 调用未指定请求区域，且此前没有已投递局部候选；requested_region 为空，不虚构请求区域。PIM 在其他位置发现的独立候选：c1、c2；它们与请求区域/此前候选不同区，必须分别评价，不能写成同区共同支持。请明确回答两点：PIM 是否支持原来的局部疑点，以及 PIM 是否在其他位置发现了独立异常。PIM 全图实际高响应：has_high_response=true，bbox=[321, 400, 405, 498]，peak=0.862745。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:local_closing`（msg#18）：

```text
[System: LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`、`pim`（E-155c5e878d, E-47815aab75），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id，并说明 strong_candidate/strength_basis 与支持 Tampered 的其他有效证据；不采纳则说明原图中与其位置形状吻合的具体结构，或改为 Uncertain（证据不足/疑点未解）或 Not tampered（已排除）。不得把已测工具写成未调用。最终结论仍由你决定。]
```

**G 的 PIM 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1', 'c2']，last_check_kinds=['closing_gap', 'coverage_review', 'local_closing', 'closing_gap']

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 已测。 当前没有该专家自己的高响应候选。 TruFor 未在该区域提供佐证。已有 PIM 证据仍按其区域响应判断。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D：无复核轮次。
- G round 0: types=['closing_gap', 'coverage_review'] source={'verdict': 'Uncertain', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Uncertain/Uncertain
- G round 1: types=['local_closing', 'closing_gap'] source={'verdict': 'Uncertain', 'local_manipulation': 'Uncertain'} action=retest called=['pim'] next=Uncertain/Uncertain
- G round 2: types=['local_closing'] source={'verdict': 'Uncertain', 'local_manipulation': 'Uncertain'} action=rewrite_verdict called=None next=Uncertain/Uncertain

---

### 12. `autosplice__60137__authentic`

- order=71；batch=2；dataset=AutoSplice；真值：总体 `Real` / 局部 `Not tampered`
- 路径：D `probe→trufor`；G `probe→trufor→pim`（different_path_pim）
- 终裁结果：D `Real/Not tampered`（首裁 `Real/Not tampered`，D 各轮 `Real/Not tampered -> Real/Not tampered`）
- G 首裁 `Uncertain/Uncertain`；G 各轮 `Uncertain/Uncertain -> Uncertain/Uncertain -> Uncertain/Uncertain`；G 总体结果 `active_abstain` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4, 4, 6]；D 各轮=[4, 4]
- 专家证据：PROBE D/G `0.442782` / `0.442782`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.311954` / `0.311954`，候选数=1，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=['candidate_followup_hint']，图片 hash 相同=True
  - TruFor 主要候选：`c1` bbox=[289,633,464,797] 响应=0.847357，可靠性=0.290005，strong_candidate=False（区域响应达到强档要求，同区可靠性未达到强档要求），area=0.02064
  - TruFor map_metrics：has_high=True，peak=0.9649，high_fraction=0.020640055338541668
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：True；D 是否含：False；G PIM 调用：True（类别=own_nonstrong_candidate，own候选数=3，strong=False，merged same-region=1，PIM候选hint=True）
  - PIM 自有候选摘要：c1 bbox=[289,633,490,801] 响应=0.8474 strong=False；c2 bbox=[281,488,445,562] 响应=0.5635 strong=False；c3 bbox=[685,562,789,605] 响应=0.5269 strong=False
- 根因主类：**A2 — A2 非强候选两不靠仍Uncertain**（子类：A2b 未编辑+PIM路径非强候选/PIM自有非强候选）
- G 终裁推理标记：evidence_insufficient_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned
- D 终裁推理标记：natural_or_no_visible_edit_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 整图真伪分数 0.4428（中间区间，弱方向信号）支持整体为 Real，但不排除局部编辑。TruFor 局部编辑检测分数 0.3120（低于阈值）且其唯一候选 c1 的响应 0.847（区域响应明显）但同区可靠性仅 0.290（偏低），该候选区域 [289, 633, 464, 797] 位于原图中木勺的勺头部分。该区域在原图中可见为自然木纹与勺形轮廓，无可见编辑痕迹或非内容结构（如水印、logo、文字）能解释该热区位置与形状。该候选响应虽强但可靠性不足，且无其他专家（PIM）在该区域提供支持，因此不足以独立支持局部 Tampered。结合原图内容，该区域响应可被原图自然结构解释，故不支持局部编辑。整体证据倾向 Real，局部无足够证据支持编辑，故整体结论为 Real。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor"], "report": "整图真伪分数 0.4428（中间区间）支持 Real；局部编辑检测分数 0.3120 且唯一候选 c1（响应 0.847，可靠性 0.290）可被原图自然结构解释，不支持局部编辑。"}
</verdict>
```

**D 首裁 report**：整图真伪分数 0.4428（中间区间）支持 Real；局部编辑检测分数 0.3120 且唯一候选 c1（响应 0.847，可靠性 0.290）可被原图自然结构解释，不支持局部编辑。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.4428，位于 [0.4, 0.6) 区间（中间区间），接近 0.5 判别阈值，仅提供较弱的“Real”方向信号。根据规则，该分数不单独支持“整体为真”，也不排除局部编辑。图像视觉上无明显编辑痕迹，且 PROBE 未检测到强 AI 生成嫌疑。由于当前无局部可疑区域，且 PROBE 分数未达支持“Fake”的强档（[0.6, 0.8) 或 [0.8, 1.0]），故无法支持“局部编辑”或“整体为假”。现有证据不足以支持“局部编辑”或“整体为假”，但亦无证据支持“整体为假”或“局部编辑”。因此，整体判断为“Uncertain”，局部判断为“Uncertain”，因无局部工具测量，且 PROBE 分数未达强支持“Fake”的水平，无法排除局部编辑或整体为假的可能性。
</reasoning>
<verdict>
{"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Low", "primary_evidence": ["E-e8cb428532"], "report": "图像整体真伪未达强支持假的阈值，局部编辑未测量，故整体判断为不确定。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<reasoning>
PIM 返回的异常热图在 c1 区域（[289, 641, 490, 801]）响应值为 0.632（区域响应中等），与 TruFor 的 c1 候选（[289, 633, 464, 797]）在空间上高度重叠（mask IoU 0.837），但 PIM 无独立可靠性图，其响应强度不足以支持“强局部编辑”；TruFor 的 c1 候选响应值为 0.847（区域响应明显），但同区可靠性仅为 0.290（偏低），且该区域位于木勺柄部，原图中该区域为自然木纹，无可见编辑痕迹或结构异常。该响应虽强，但可靠性低，且无具体同区结构（如水印、文字、边界）能解释其位置和形状，因此不能支持局部 Tampered。PROBE 分数 0.4428 位于中间区间，仅提供较弱的“Real”方向信号，不足以支持整体为假。由于无局部工具测量支持局部编辑，且 PROBE 未达强支持“Fake”的水平，故整体判断为“Uncertain”，局部判断为“Uncertain”。PIM 的响应虽在 c1 区域与 TruFor 重叠，但其响应强度未达强档，且无独立可靠性图，不能升级为强局部编辑证据；其他独立候选 c2、c3 响应值均低于阈值，且无同区可靠性支持，不足以改变当前结论。因此，当前证据不足以支持“局部编辑”或“整体为假”，但亦无证据支持“整体为真”或“局部未编辑”，故整体判断为“Uncertain”，局部判断为“Uncertain”。
</reasoning>
<verdict>
{"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Low", "primary_evidence": ["E-e8cb428532", "E-3437cc9a56", "E-7d39037934"], "report": "图像整体真伪未达强支持假的阈值，局部编辑未达强支持编辑的阈值，故整体判断为不确定。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
TruFor 候选 c1（bbox [289, 633, 464, 797]）位于原图木勺勺头区域，该区域在原图中可见为自然木纹与勺形轮廓，无可见编辑痕迹或非内容结构（如水印、logo、文字）能解释该热区位置与形状。该候选响应虽强（0.847）但同区可靠性偏低（0.290），且无其他专家（PIM）在该区域提供支持。根据规则，强响应需结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断；此处响应可被原图自然结构解释，故不支持局部编辑。因此，该候选不构成局部 Tampered 的证据，局部结论为 Not tampered。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor"], "report": "整图真伪分数 0.4428（中间区间）支持 Real；局部编辑检测分数 0.3120 且唯一候选 c1（响应 0.847，可靠性 0.290）可被原图自然结构解释，不支持局部编辑。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:coverage_review`（msg#5）：

```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.3120（图级异常信号偏弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.847（区域响应明显），同区可靠性 0.290（偏低），bbox [289, 633, 464, 797]，占全图 2.1%。本次没有其他已测局部专家的自有候选，不能声称两位同区。本次为复核后返回，主要候选同上。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:closing_gap`（msg#12）：

```text
[System: LAST CHECK（深判结案补测复核）：你的结案以“pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。]
```
- `deep_local_hint`（msg#16）：

```text
[System: 深判局部证据提示：PIM 无图级分数、无独立可靠性图。本次 `pim` 返回主要候选（本专家自有）c1 · PIM：响应 0.632（区域响应中等），bbox [289, 641, 490, 801]，占全图 2.2%，位置 右侧。另有 2 个自有候选。c1 · TruFor：响应 0.847（区域响应明显），同区可靠性 0.290（偏低），bbox [289, 633, 464, 797]，占全图 2.1%。两位专家的自有热区实际相交，mask IoU 0.837，交叠 bbox [289, 641, 464, 797]；可作为同区响应。复核后新增/更新候选：c2（bbox [281, 488, 445, 562]，来源 pim，平均响应 0.563455，同区可靠性 不可用）；c3（bbox [685, 562, 789, 605]，来源 pim，平均响应 0.5269，同区可靠性 不可用）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。本次 PIM 调用未指定请求区域，不虚构 requested_region；以下 PIM 响应位于此前已投递的 TruFor 候选区域，来源标记为 prior_trufor_candidate，不是模型本次请求框：c1 bbox [289, 633, 464, 797] mean 0.536417 / peak 0.74902 / 高响应占比 0.748756（source=prior_trufor_candidate，same_region_support=true）。PIM 在其他位置发现的独立候选：c2、c3；它们与请求区域/此前候选不同区，必须分别评价，不能写成同区共同支持。请明确回答两点：PIM 是否支持原来的局部疑点，以及 PIM 是否在其他位置发现了独立异常。PIM 全图实际高响应：has_high_response=true，bbox=[281, 488, 794, 801]，peak=0.74902。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1']，last_check_kinds=['coverage_review']（完整 instruction 见 JSON 与报告代码定位）

**G 的 PIM 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1', 'c2', 'c3']，last_check_kinds=['coverage_review', 'closing_gap']

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.3120（图级异常信号偏弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.847（区域响应明显），同区可靠性 0.290（偏低），bbox [289, 633, 464, 797]，占全图 2.1%。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:candidate_exclusion`（msg#9）：

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [289, 633, 464, 797]，来源 trufor，可靠性 0.290005）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D round 0: types=['candidate_exclusion'] source={'verdict': 'Real', 'local_manipulation': 'Not tampered'} action=rewrite_verdict allowed_retest=False next=Real/Not tampered
- G round 0: types=['coverage_review'] source={'verdict': 'Uncertain', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Uncertain/Uncertain
- G round 1: types=['closing_gap'] source={'verdict': 'Uncertain', 'local_manipulation': 'Uncertain'} action=retest called=['pim'] next=Uncertain/Uncertain

---

### 13. `autosplice__41759__authentic`

- order=74；batch=2；dataset=AutoSplice；真值：总体 `Real` / 局部 `Not tampered`
- 路径：D `probe→trufor`；G `probe→trufor→pim`（different_path_pim）
- 终裁结果：D `Real/Not tampered`（首裁 `Real/Not tampered`，D 各轮 `Real/Not tampered`）
- G 首裁 `Uncertain/Uncertain`；G 各轮 `Uncertain/Uncertain -> Uncertain/Uncertain -> Uncertain/Uncertain`；G 总体结果 `active_abstain` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4, 4, 6]；D 各轮=[4]
- 专家证据：PROBE D/G `0.000451` / `0.000451`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.115089` / `0.115089`，候选数=1，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=['candidate_followup_hint']，图片 hash 相同=True
  - TruFor 主要候选：`c1` bbox=[707,898,715,904] 响应=0.525328，可靠性=0.587635，strong_candidate=False（区域响应未达到强档要求，同区可靠性未达到强档要求），area=4.1e-05
  - TruFor map_metrics：has_high=True，peak=0.5363，high_fraction=4.0690104166666664e-05
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：True；D 是否含：False；G PIM 调用：True（类别=own_nonstrong_candidate，own候选数=2，strong=False，merged same-region=0，PIM候选hint=True）
  - PIM 自有候选摘要：c2 bbox=[133,326,488,555] 响应=0.7487 strong=False；c3 bbox=[594,424,605,427] 响应=0.5111 strong=False
- 根因主类：**A2 — A2 非强候选两不靠仍Uncertain**（子类：A2b 未编辑+PIM路径非强候选/PIM自有非强候选）
- G 终裁推理标记：unmeasured_or_uncalled_mentioned, evidence_insufficient_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned
- D 终裁推理标记：cannot_exclude_mentioned, evidence_insufficient_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 的原始分数为 0.000451，位于 [0.0, 0.2) 低档，大幅减弱整图 AI 生成嫌疑，不支持整体 Fake，也不排除局部编辑。TruFor 的局部篡改检测分数为 0.1151，远低于其诊断阈值，且其唯一候选 c1 的响应 0.525328 仅“接近候选提取阈值”，同区可靠性 0.587635 为“中等”，未达到 TruFor 强候选标准（响应≥0.75 且可靠性≥0.60）。该候选区域 [707, 898, 715, 904] 仅占全图 0.0%，且为图像边缘极小区域，原图中该处为绿色叶菜背景，无可见编辑痕迹或结构异常。该响应未达到强异常标准，且无具体同区反证（如水印、文字、边界等）可解释其位置和形状，因此不支持局部 Tampered。综合来看，整图真伪倾向 Real，局部编辑无足够证据支持，故整体结论为 Real，局部 Not tampered。PROBE 的低档分数与 TruFor 的低响应分数一致，均未发现足以支持 Fake 或 Tampered 的证据，且无任何工具返回强异常或强篡改信号。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor"], "report": "整图真伪倾向真实，局部无编辑证据。"}
</verdict>
```

**D 首裁 report**：整图真伪倾向真实，局部无编辑证据。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.000451，位于 [0.0, 0.2) 低档，大幅减弱整图 AI 生成嫌疑，方向为 Real。该分数是模型对 AI 生成类的预测概率，未经本地校准，其阈值为 0.5，低于该阈值不支持整体 Fake，且不排斥局部编辑。图像视觉上无明显局部编辑迹象，但 PROBE 未提供局部编辑检测能力，因此无法判断是否存在局部内容添加、删除或替换。当前证据仅支持整图为真实拍摄，但未对局部编辑进行测量，故局部结论仍为 Uncertain。由于 PROBE 未检测到 AI 生成迹象，且无局部工具测量结果，无法确认是否存在局部编辑，因此整体结论为 Uncertain。
</reasoning>
<verdict>
{"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Low", "primary_evidence": ["E-4bcaf25774"], "report": "图像整体真伪检测分数极低（0.000451），支持真实拍摄，但未检测局部编辑，故局部状态为 Uncertain；当前证据不足以确认整图是否为真实或存在局部编辑，结论为 Uncertain。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<reasoning>
PIM 返回的高响应区域 c2 位于图像上方 [133, 326, 488, 555]，平均响应 0.749（区域响应中等），占全图 3.4%。该区域原图内容为沙拉与盘子交界处的绿色菜叶和盘子边缘，无可见的添加、删除或替换痕迹。PIM 无独立可靠性图，高响应不等同于高可靠性，且该响应未达到强候选标准（PIM 强候选需响应≥0.90）。TruFor 在该区域的响应（0.525）和可靠性（0.588）均未达到强候选标准，且无具体同区反证。该响应区域与原图内容一致，无可见编辑痕迹，不足以支持局部 Tampered。PROBE 整图真伪分数极低（0.000451），支持真实拍摄，但未检测局部编辑。当前证据不足以确认是否存在局部编辑，故局部结论为 Uncertain。PIM 的响应未达到强候选标准，且无具体同区反证，无法通过 PIM 补充证据。因此，整体结论为 Uncertain。
</reasoning>
<verdict>
{"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Low", "primary_evidence": ["E-4bcaf25774", "E-9f452813ef", "E-56e4fcbd8a"], "report": "整图真伪检测分数极低（0.000451），支持真实拍摄；局部篡改检测分数低（0.1151），PIM 响应未达强档，无具体同区反证，不足以支持局部 Tampered；当前证据不足以确认整图是否为真实或存在局部编辑，结论为 Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 的原始分数为 0.000451，位于 [0.0, 0.2) 低档，大幅减弱整图 AI 生成嫌疑，不支持整体 Fake，也不排除局部编辑。TruFor 的局部篡改检测分数为 0.1151，远低于其诊断阈值，且其唯一候选 c1 的响应 0.525328 仅“接近候选提取阈值”，同区可靠性 0.587635 为“中等”，未达到 TruFor 强候选标准（响应≥0.75 且可靠性≥0.60）。该候选区域 [707, 898, 715, 904] 仅占全图 0.0%，且为图像边缘极小区域，原图中该处为绿色叶菜背景，无可见编辑痕迹或结构异常。该响应未达到强异常标准，且无具体同区反证（如水印、文字、边界等）可解释其位置和形状，因此不支持局部 Tampered。综合来看，整图真伪倾向 Real，局部编辑无足够证据支持，故整体结论为 Real，局部 Not tampered。PROBE 的低档分数与 TruFor 的低响应分数一致，均未发现足以支持 Fake 或 Tampered 的证据，且无任何工具返回强异常或强篡改信号。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor"], "report": "整图真伪倾向真实，局部无编辑证据。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:coverage_review`（msg#5）：

```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.1151（图级异常信号很弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.525（接近候选提取阈值），同区可靠性 0.588（中等），bbox [707, 898, 715, 904]，占全图 0.0%。本次没有其他已测局部专家的自有候选，不能声称两位同区。本次为复核后返回，主要候选同上。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:closing_gap`（msg#12）：

```text
[System: LAST CHECK（深判结案补测复核）：你的结案以“pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。]
```
- `deep_local_hint`（msg#16）：

```text
[System: 深判局部证据提示：PIM 无图级分数、无独立可靠性图。本次 `pim` 返回主要候选（本专家自有）c2 · PIM：响应 0.749（区域响应中等），bbox [133, 326, 488, 555]，占全图 3.4%，位置 上方。另有 1 个自有候选。此前已测 TruFor 的自有候选：c1 · TruFor：响应 0.525（接近候选提取阈值），同区可靠性 0.588（中等），bbox [707, 898, 715, 904]，占全图 0.0%。当前候选没有记录到与该候选的同区 mask 交叠，不能写成同区共同支持。复核后新增/更新候选：c3（bbox [594, 424, 605, 427]，来源 pim，平均响应 0.511111，同区可靠性 不可用）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。本次 PIM 调用未指定请求区域，不虚构 requested_region；以下 PIM 响应位于此前已投递的 TruFor 候选区域，来源标记为 prior_trufor_candidate，不是模型本次请求框：c1 bbox [707, 898, 715, 904] mean 0.0 / peak 0.0 / 高响应占比 0.0（source=prior_trufor_candidate，same_region_support=false）。PIM 在其他位置发现的独立候选：c2、c3；它们与请求区域/此前候选不同区，必须分别评价，不能写成同区共同支持。请明确回答两点：PIM 是否支持原来的局部疑点，以及 PIM 是否在其他位置发现了独立异常。PIM 全图实际高响应：has_high_response=true，bbox=[133, 326, 605, 555]，peak=0.929412。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c2：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1']，last_check_kinds=['coverage_review']（完整 instruction 见 JSON 与报告代码定位）

**G 的 PIM 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c2', 'c3']，last_check_kinds=['coverage_review', 'closing_gap']

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.1151（图级异常信号很弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.525（接近候选提取阈值），同区可靠性 0.588（中等），bbox [707, 898, 715, 904]，占全图 0.0%。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D：无复核轮次。
- G round 0: types=['coverage_review'] source={'verdict': 'Uncertain', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Uncertain/Uncertain
- G round 1: types=['closing_gap'] source={'verdict': 'Uncertain', 'local_manipulation': 'Uncertain'} action=retest called=['pim'] next=Uncertain/Uncertain

---

### 14. `columbia__canonxt_kodakdcs330_sub_18__authentic`

- order=84；batch=2；dataset=Columbia；真值：总体 `Real` / 局部 `Not tampered`
- 路径：D `probe→trufor`；G `probe→trufor→pim`（different_path_pim）
- 终裁结果：D `Real/Not tampered`（首裁 `Real/Not tampered`，D 各轮 `Real/Not tampered -> Real/Not tampered`）
- G 首裁 `Uncertain/Uncertain`；G 各轮 `Uncertain/Uncertain -> Uncertain/Uncertain -> Uncertain/Uncertain`；G 总体结果 `active_abstain` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4, 4, 6]；D 各轮=[4, 4]
- 专家证据：PROBE D/G `0.001020` / `0.001020`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.249539` / `0.249539`，候选数=3，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=['candidate_followup_hint']，图片 hash 相同=True
  - TruFor 主要候选：`c1` bbox=[0,511,292,1000] 响应=0.666339，可靠性=0.463922，strong_candidate=False（区域响应未达到强档要求，同区可靠性未达到强档要求），area=0.105023
  - TruFor map_metrics：has_high=True，peak=0.9385，high_fraction=0.31132902922453703
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：True；D 是否含：False；G PIM 调用：True（类别=no_own_candidate，own候选数=0，strong=False，merged same-region=0，PIM候选hint=False）
  - PIM 自有候选摘要：无自有候选
- 根因主类：**A2 — A2 非强候选两不靠仍Uncertain**（子类：A2b 未编辑+PIM路径非强候选/PIM无自有候选）
- G 终裁推理标记：cannot_exclude_mentioned, evidence_insufficient_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned
- D 终裁推理标记：evidence_insufficient_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 返回整图 AI 生成嫌疑极低（0.00102，低档），支持整体为 Real。TruFor 返回局部篡改分数 0.2495（低于诊断阈值），无强候选，其最高响应候选 c1（[0,511,292,1000]）响应 0.666（区域响应中等）、可靠性 0.464（中等），未达强候选标准（TruFor 强需响应≥0.75 且可靠性≥0.60）。该候选区域为书架左侧文件盒区域，原图可见棕色文件盒、标签、书籍等自然内容，无可见编辑痕迹或结构异常可解释该热区。该响应未达强候选标准，且无具体同区反证，不足以支持局部 Tampered。结合原图内容，该区域无水印、logo、时间戳、边框或文字等非内容结构可解释热区。因此，局部编辑证据不足，应判 Not tampered。PROBE 低档不排斥局部编辑，但 TruFor 未提供足够证据支持局部 Tampered，且无具体结构可解释热区，故局部结论为 Not tampered。整体为 Real，局部未发现篡改，结论一致。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor"], "report": "整图AI生成嫌疑极低，局部无足够证据支持编辑，图像为真实拍摄。"}
</verdict>
```

**D 首裁 report**：整图AI生成嫌疑极低，局部无足够证据支持编辑，图像为真实拍摄。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 已测量整图真伪，其原始分数为 0.00102，位于 [0.0, 0.2) 低档，方向为 Real，大幅减弱整图 AI 生成嫌疑。该分数未校准，不能直接作为概率，但其低值支持图像为真实拍摄。局部编辑方面，尚未调用任何局部工具（trufor 或 pim），因此无法判断是否存在局部添加、删除或替换。图像内容自然，无明显编辑痕迹，但缺乏局部工具测量，无法确认是否存在肉眼难辨的局部编辑。由于 PROBE 分数低，且无局部工具测量支持或否定局部编辑，整体结论应为 Uncertain，因为局部编辑状态未知，且 PROBE 低分不能排除局部编辑的可能性。未调用 trufor 或 pim 是因为当前证据不足以支持局部编辑判断，且 PROBE 已提供整图真伪证据，但局部问题仍需局部工具测量才能判断。因此，结论为 Uncertain，因为局部编辑状态未知，且 PROBE 低分不能排除局部编辑的可能性。
</reasoning>
<verdict>
{"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Low", "primary_evidence": ["E-b9d7990554"], "report": "图像整体真伪检测分数低（0.00102），支持真实拍摄，但未进行局部编辑检测，无法确认是否存在局部编辑，因此结论为 Uncertain。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 分数 0.00102（低档）支持图像为真实拍摄。TruFor 已测量局部编辑，其图级异常分数 0.2495（低于诊断阈值），未达到强响应。其主要候选 c1（[0, 511, 292, 1000]）响应 0.666（区域响应中等），同区可靠性 0.464（中等），但未达到强候选标准（响应≥0.75 且可靠性≥0.60）。原图中该区域为书架文件夹和书籍，无可见编辑痕迹，且无具体结构（如水印、logo、文字或边界）能解释该热区位置和形状。PIM 已测量，但未在 TruFor 的候选区域提供佐证，且未形成自有高响应候选，因此无法确认局部编辑。整体结论为 Uncertain，因为局部编辑状态未知，且 PROBE 低分不能排除局部编辑的可能性。
</reasoning>
<verdict>
{"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Low", "primary_evidence": ["E-b9d7990554", "E-a40854cbeb", "E-b97166161a"], "report": "图像整体真伪检测分数低（0.00102），支持真实拍摄，但局部编辑检测分数低（0.2495），未达到强响应，且无具体结构解释热区，PIM 未在候选区域提供佐证，因此结论为 Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
TruFor 候选 c1（[0,511,292,1000]）响应 0.666（区域响应中等）、可靠性 0.464（中等），未达强候选标准（TruFor 强需响应≥0.75 且可靠性≥0.60）。该区域原图显示棕色文件盒、标签、书籍等自然内容，无可见编辑痕迹或结构异常可解释该热区。该响应未达强候选标准，且无具体同区反证，不足以支持局部 Tampered。结合原图内容，该区域无水印、logo、时间戳、边框或文字等非内容结构可解释热区。因此，局部编辑证据不足，应判 Not tampered。PROBE 低档不排斥局部编辑，但 TruFor 未提供足够证据支持局部 Tampered，且无具体结构可解释热区，故局部结论为 Not tampered。整体为 Real，局部未发现篡改，结论一致。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor"], "report": "整图AI生成嫌疑极低，局部无足够证据支持编辑，图像为真实拍摄。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:coverage_review+closing_gap`（msg#5）：

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案补测复核）：你的结案以“trufor、pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.2495（图级异常信号偏弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.666（区域响应中等），同区可靠性 0.464（中等），bbox [0, 511, 292, 1000]，占全图 10.5%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [178, 51, 590, 454]，来源 trufor，平均响应 0.587421，同区可靠性 0.509061）；c3（bbox [280, 468, 882, 763]，来源 trufor，平均响应 0.566436，同区可靠性 0.532779）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:local_closing+closing_gap`（msg#12）：

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-a40854cbeb），但你的结案文本把它写成未调用或未测量。 具体问题表述：未测量局部编辑。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请保留并修正上述全部问题：若需要补测，请从仍适用且可调用的局部工具中选择一个（当前仍可调用：`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接结案，请先按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id，并说明候选的 strong_candidate/strength_basis 以及除该候选外仍有哪些有效证据足以支持 Tampered；不能采纳则说明原图中哪个具体结构能解释该候选，或将局部改为 Uncertain（证据不足/疑点未解）或 Not tampered（已排除）。若直接结案而不调用仍可用的局部工具（当前仍可调用：`pim`），请结合当前图像、已有证据和该工具能力说明为什么它无法实质解决剩余疑点或补测为何不会改变结论；总体已经明确不能单独作为跳过局部调查的理由。不得把已测工具写成未调用。最终结论仍由你决定。
LAST CHECK（深判结案补测复核）：你的结案以“pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。]
```
- `deep_local_hint`（msg#16）：

```text
[System: 深判局部证据提示：本次 `pim` 已测。 现有候选 c1 · TruFor：响应 0.666（区域响应中等），同区可靠性 0.464（中等），bbox [0, 511, 292, 1000]，占全图 10.5% 属于已测的其他专家，不能算作 PIM 的确认。 PIM 未在该区域提供佐证（若本次未指定请求框，表示 PIM 未形成自有高响应候选，具体请求框/此前候选区域响应见 pim_region_check；不能据此直接否定 TruFor 的独立证据）。已有 TruFor 证据仍按其区域响应和同区可靠性判断。]
```

**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1', 'c2', 'c3']，last_check_kinds=['closing_gap', 'coverage_review']（完整 instruction 见 JSON 与报告代码定位）

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.2495（图级异常信号偏弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.666（区域响应中等），同区可靠性 0.464（中等），bbox [0, 511, 292, 1000]，占全图 10.5%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:candidate_exclusion`（msg#9）：

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [0, 511, 292, 1000]，来源 trufor，可靠性 0.463922）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D round 0: types=['candidate_exclusion'] source={'verdict': 'Real', 'local_manipulation': 'Not tampered'} action=rewrite_verdict allowed_retest=False next=Real/Not tampered
- G round 0: types=['closing_gap', 'coverage_review'] source={'verdict': 'Uncertain', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Uncertain/Uncertain
- G round 1: types=['local_closing', 'closing_gap'] source={'verdict': 'Uncertain', 'local_manipulation': 'Uncertain'} action=retest called=['pim'] next=Uncertain/Uncertain

---

### 15. `columbia__nikond70_canonxt_sub_06__edited`

- order=88；batch=2；dataset=Columbia；真值：总体 `Fake` / 局部 `Tampered`
- 路径：D `probe→trufor`；G `probe→trufor`（same_path）
- 终裁结果：D `Fake/Tampered`（首裁 `Fake/Tampered`，D 各轮 `Fake/Tampered`）
- G 首裁 `Real/Uncertain`；G 各轮 `Real/Uncertain -> Real/Uncertain`；G 总体结果 `error` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4]；D 各轮=[4]
- 专家证据：PROBE D/G `0.006329` / `0.006329`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.970479` / `0.970479`，候选数=3，any_strong=True，证据 JSON 去 hint 后相等=True，差异键=['candidate_followup_hint']，图片 hash 相同=True
  - TruFor 主要候选：`c1` bbox=[0,397,1000,1000] 响应=0.819603，可靠性=0.723761，strong_candidate=True（区域响应达到强档要求，同区可靠性达到强档要求），area=0.293899
  - TruFor map_metrics：has_high=True，peak=0.9989，high_fraction=0.2949041856227485
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：True；D 是否含：False；G PIM 调用：False（类别=N/A，own候选数=0，strong=None，merged same-region=0，PIM候选hint=False）
- 根因主类：**A3 — A3 强候选被画面自然否定**（子类：A3 编辑图强候选被否定）
- G 终裁推理标记：cannot_exclude_mentioned, natural_or_no_visible_edit_mentioned
- D 终裁推理标记：cannot_exclude_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 的原始分数为 0.0063（位于 [0.0, 0.2) 低档），大幅减弱整图 AI 生成嫌疑，不支持整体 Fake，也不排除局部编辑。TruFor 的局部篡改检测分数为 0.9705（图级异常信号很强），其主要自有候选 c1（bbox [0, 397, 1000, 1000]）响应 0.820（区域响应明显），同区可靠性 0.724（较高），满足 TruFor 强候选标准（区域响应≥0.75 且同区可靠性≥0.60），且无具体同区反证（原图中该区域为花瓶与背景，无可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区）。该候选区域覆盖图像右侧大部分内容，与原图内容（花瓶、背景）无自然结构解释，且热区响应强烈、可靠性高，支持局部 Tampered。PROBE 的低档分数与 TruFor 的强局部证据不冲突：自然外观或低局部分数不能取消强全局分数，但 PROBE 本身不支持整体 Fake。因此，局部 Tampered 时，整体 verdict 必须为 Fake。本案例中，局部证据已足够支持 Tampered，无需 PIM 补测，因 TruFor 的强候选已独立支持局部编辑，且无自然结构解释。结论：整体为 Fake，局部为 Tampered，主要证据为 TruFor c1 候选。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [0, 397, 1000, 1000], "reason": "TruFor 强候选 c1 区域响应明显（0.820）且同区可靠性高（0.724），原图中该区域无可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区，支持局部编辑。", "evidence": ["E-d37b62cb18"]}], "certainty": "High", "primary_evidence": ["E-d37b62cb18"], "report": "图像整体为 AI 生成（PROBE 低档），但局部存在明显编辑（TruFor 强候选 c1），该区域无自然结构解释，支持局部 Tampered。"}
</verdict>
```

**D 首裁 report**：图像整体为 AI 生成（PROBE 低档），但局部存在明显编辑（TruFor 强候选 c1），该区域无自然结构解释，支持局部 Tampered。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 已测量整图真伪，其原始分数为 0.006329，位于 [0.0, 0.2) 低档，方向为 Real，显著减弱整图 AI 生成嫌疑。该分数未校准，不能直接作为概率，但其低值支持图像为真实拍摄。图像内容包含纸张、花瓶、花朵和木质桌面，结构自然，无明显AI生成痕迹。局部编辑方面，尚未调用任何局部工具（trufor 或 pim），因此无法判断是否存在局部添加、删除或替换。由于 PROBE 分数极低，且图像内容自然，无视觉异常，局部编辑的疑点不足，但缺乏局部工具测量，无法确认是否存在微小编辑。整体证据支持图像为真实拍摄，但局部编辑状态未知，因此局部结论为 Uncertain。PROBE 的低分不支持整体 Fake，且无局部工具测量，无法确认局部是否 Tampered。因此，整体 verdict 为 Real，局部为 Uncertain。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Medium", "primary_evidence": ["E-cf1fc161c4"], "report": "图像整体为真实拍摄，PROBE 分数极低支持真实，但未调用局部工具，无法确认是否存在局部编辑，故局部状态为 Uncertain。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<reasoning>
TruFor 已测量局部编辑，其图级异常分数为 0.9705（图级异常信号很强），且返回主要候选 c1（bbox [0, 397, 1000, 1000]），响应 0.820（区域响应明显），同区可靠性 0.724（较高）。该候选覆盖图像右侧花瓶区域，原图中该区域为玻璃花瓶与蓝色花朵，无明显添加、删除或替换痕迹。然而，TruFor 的高响应可能源于图像边缘或纹理的自然变化，而非人为编辑。由于缺乏具体可见结构（如水印、logo、文字或物体边界）能解释该热区的位置和形状，且原图内容自然，无法确认该响应是否由局部编辑引起。因此，局部编辑状态仍为 Uncertain。PROBE 分数极低支持图像为真实拍摄，但局部编辑未被证实，故整体 verdict 为 Real，局部为 Uncertain。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Medium", "primary_evidence": ["E-cf1fc161c4", "E-d37b62cb18"], "report": "图像整体为真实拍摄，PROBE 分数极低支持真实，但 TruFor 高响应候选 c1 未被原图内容解释，无法确认局部编辑，故局部状态为 Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 的原始分数为 0.0063（位于 [0.0, 0.2) 低档），大幅减弱整图 AI 生成嫌疑，不支持整体 Fake，也不排除局部编辑。TruFor 的局部篡改检测分数为 0.9705（图级异常信号很强），其主要自有候选 c1（bbox [0, 397, 1000, 1000]）响应 0.820（区域响应明显），同区可靠性 0.724（较高），满足 TruFor 强候选标准（区域响应≥0.75 且同区可靠性≥0.60），且无具体同区反证（原图中该区域为花瓶与背景，无可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区）。该候选区域覆盖图像右侧大部分内容，与原图内容（花瓶、背景）无自然结构解释，且热区响应强烈、可靠性高，支持局部 Tampered。PROBE 的低档分数与 TruFor 的强局部证据不冲突：自然外观或低局部分数不能取消强全局分数，但 PROBE 本身不支持整体 Fake。因此，局部 Tampered 时，整体 verdict 必须为 Fake。本案例中，局部证据已足够支持 Tampered，无需 PIM 补测，因 TruFor 的强候选已独立支持局部编辑，且无自然结构解释。结论：整体为 Fake，局部为 Tampered，主要证据为 TruFor c1 候选。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [0, 397, 1000, 1000], "reason": "TruFor 强候选 c1 区域响应明显（0.820）且同区可靠性高（0.724），原图中该区域无可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区，支持局部编辑。", "evidence": ["E-d37b62cb18"]}], "certainty": "High", "primary_evidence": ["E-d37b62cb18"], "report": "图像整体为 AI 生成（PROBE 低档），但局部存在明显编辑（TruFor 强候选 c1），该区域无自然结构解释，支持局部 Tampered。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:closing_consistency+coverage_review`（msg#5）：

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.9705（图级异常信号很强）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.820（区域响应明显），同区可靠性 0.724（较高），bbox [0, 397, 1000, 1000]，占全图 29.4%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [989, 0, 1000, 52]，来源 trufor，平均响应 0.629934，同区可靠性 0.892163）；c3（bbox [483, 756, 526, 775]，来源 trufor，平均响应 0.51435，同区可靠性 0.567068）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1', 'c2', 'c3']，last_check_kinds=['closing_consistency', 'coverage_review']（完整 instruction 见 JSON 与报告代码定位）

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.9705（图级异常信号很强）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.820（区域响应明显），同区可靠性 0.724（较高），bbox [0, 397, 1000, 1000]，占全图 29.4%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D：无复核轮次。
- G round 0: types=['closing_consistency', 'coverage_review'] source={'verdict': 'Real', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Real/Uncertain

---

### 16. `genimage__Glide__GLIDE_1000_200_05_553_glide_00143__q95`

- order=102；batch=3；dataset=GenImage；真值：总体 `Fake` / 局部 `Not tampered`
- 路径：D `probe→trufor`；G `probe→trufor`（same_path）
- 终裁结果：D `Fake/Not tampered`（首裁 `Fake/Not tampered`，D 各轮 `Fake/Not tampered`）
- G 首裁 `Fake/Uncertain`；G 各轮 `Fake/Uncertain -> Fake/Uncertain`；G 总体结果 `correct` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4]；D 各轮=[4]
- 专家证据：PROBE D/G `0.999838` / `0.999838`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.047760` / `0.047760`，候选数=0，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=[]，图片 hash 相同=True
  - TruFor 无高响应候选（candidate_regions=[]）。
  - TruFor map_metrics：has_high=False，peak=0.0556，high_fraction=0.0
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：False；D 是否含：False；G PIM 调用：False（类别=N/A，own候选数=0，strong=None，merged same-region=0，PIM候选hint=False）
- 根因主类：**A1 — A1 无TruFor高响应候选仍Uncertain**（子类：A1a 无候选+同路径未调PIM）
- G 终裁推理标记：unmeasured_or_uncalled_mentioned, not_tampered_insufficient, says_local_unmeasured_after_measurement
- D 终裁推理标记：无

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 的原始分数为 0.9998，位于 [0.8,1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。TruFor 的局部篡改检测分数为 0.0478，远低于其诊断阈值 0.5，且其异常图与置信度图显示该区域无显著局部编辑迹象。两者测量结果无冲突：PROBE 支持整图 AI 生成，TruFor 未发现局部编辑。由于 PROBE 的高分已足够支持整体 Fake，且 TruFor 未发现局部编辑，故整体结论为 Fake，局部为 Not tampered。无其他工具可调用，证据已完备。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-9cd887aa4a"], "report": "整图AI生成嫌疑极高（PROBE 0.9998），未发现局部编辑（TruFor 0.0478），结论为Fake。"}
</verdict>
```

**D 首裁 report**：整图AI生成嫌疑极高（PROBE 0.9998），未发现局部编辑（TruFor 0.0478），结论为Fake。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.9998，位于 [0.8, 1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其高值在项目验证数据上表现良好（AUROC 0.986），且其方向明确为“higher_is_fake”。图像整体结构规整、光照均匀，无明显局部编辑迹象，但 PROBE 的高分表明其整体生成性极强，与局部自然外观不冲突，因为 PROBE 不排除局部编辑，仅评估整图生成性。由于 PROBE 已提供足够强的整图 AI 生成证据，且局部编辑工具（trufor/pim）尚未测量，但局部编辑判断不影响整体 Fake 判定（局部 Tampered 时整体必须为 Fake，但此处局部尚未测量，且整体 Fake 已由 PROBE 支持），因此无需再调用局部工具。局部编辑判断可留待后续补充，但当前整体 Fake 判定已由 PROBE 高分支持，且无冲突证据。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-9cd887aa4a"], "report": "整图由AI生成，PROBE高分支持；局部编辑未测量，暂定Uncertain。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<reasoning>
TruFor 返回的局部篡改分数为 0.0478，位于 [0.0, 0.2] 低档，远低于其诊断阈值 0.5，表明无强局部编辑响应。其异常图和可靠性图显示该区域响应极低（蓝色），可靠性高（红色），说明该区域无显著局部编辑嫌疑。由于 PROBE 已支持整体 Fake，且 TruFor 未发现局部编辑，无需再调用 PIM。局部编辑判断为 Not tampered 时，需有证据支持；此处 TruFor 低分且无高响应，支持 Not tampered，但因局部工具未测量时不能写 Not tampered，故仍为 Uncertain。整体 Fake 判定由 PROBE 高分支持，与局部 Uncertain 无冲突。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-9cd887aa4a", "E-10739b0454"], "report": "整图由AI生成，PROBE高分支持；局部编辑未发现强证据，暂定Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 的原始分数为 0.9998，位于 [0.8,1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。TruFor 的局部篡改检测分数为 0.0478，远低于其诊断阈值 0.5，且其异常图与置信度图显示该区域无显著局部编辑迹象。两者测量结果无冲突：PROBE 支持整图 AI 生成，TruFor 未发现局部编辑。由于 PROBE 的高分已足够支持整体 Fake，且 TruFor 未发现局部编辑，故整体结论为 Fake，局部为 Not tampered。无其他工具可调用，证据已完备。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-9cd887aa4a"], "report": "整图AI生成嫌疑极高（PROBE 0.9998），未发现局部编辑（TruFor 0.0478），结论为Fake。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:coverage_review`（msg#5）：

```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 已测。 当前没有该专家自己的高响应候选。 TruFor 未在该区域提供佐证。已有 PIM 证据仍按其区域响应判断。]
```

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 已测。 当前没有该专家自己的高响应候选。 TruFor 未在该区域提供佐证。已有 PIM 证据仍按其区域响应判断。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D：无复核轮次。
- G round 0: types=['coverage_review'] source={'verdict': 'Fake', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Fake/Uncertain

---

### 17. `genimage__SD15__178_sdv5_00009__q95`

- order=109；batch=3；dataset=GenImage；真值：总体 `Fake` / 局部 `Not tampered`
- 路径：D `probe→trufor`；G `probe→trufor`（same_path）
- 终裁结果：D `Fake/Not tampered`（首裁 `Fake/Not tampered`，D 各轮 `Fake/Not tampered -> Fake/Not tampered`）
- G 首裁 `Fake/Uncertain`；G 各轮 `Fake/Uncertain -> Fake/Uncertain`；G 总体结果 `correct` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4]；D 各轮=[4, 4]
- 专家证据：PROBE D/G `0.999961` / `0.999961`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.241061` / `0.241061`，候选数=3，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=['candidate_followup_hint']，图片 hash 相同=True
  - TruFor 主要候选：`c1` bbox=[105,406,412,789] 响应=0.761161，可靠性=0.473842，strong_candidate=False（区域响应达到强档要求，同区可靠性未达到强档要求），area=0.072197
  - TruFor map_metrics：has_high=True，peak=0.9508，high_fraction=0.0799713134765625
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：True；D 是否含：False；G PIM 调用：False（类别=N/A，own候选数=0，strong=None，merged same-region=0，PIM候选hint=False）
- 根因主类：**A2 — A2 非强候选两不靠仍Uncertain**（子类：A2a 未编辑+同路径非强候选）
- G 终裁推理标记：evidence_insufficient_mentioned, natural_or_no_visible_edit_mentioned
- D 终裁推理标记：strong_threshold_mentioned, natural_or_no_visible_edit_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 工具返回整图 AI 生成嫌疑极高（aigi_discriminator_score=0.999961，位于 [0.8,1.0] 高档，大幅增强 AI 生成嫌疑），支持整体为 Fake。TruFor 工具返回局部篡改检测分数 0.2411（低于其诊断阈值），未发现强局部编辑信号。其主要候选 c1（bbox [105, 406, 412, 789]）响应 0.761（区域响应明显），同区可靠性 0.474（中等），但该区域原图内容为狗的颈部与胸部，无可见编辑痕迹或结构异常可解释该热区。其他候选响应更低或可靠性更高，但均未达到强候选标准。PROBE 的高分与 TruFor 的低分无直接冲突，因 PROBE 评估整图生成性，TruFor 评估局部内容是否被编辑。PROBE 高分支持整体 Fake，而 TruFor 未发现强局部编辑证据，故局部结论为 Not tampered。两者证据可并存：整图 AI 生成与局部未编辑。无其他工具可补充测量，且当前证据已足够支持结论。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "整图AI生成嫌疑极高（PROBE高分），局部未发现强编辑证据（TruFor低分），整体为Fake但局部未被篡改。"}
</verdict>
```

**D 首裁 report**：整图AI生成嫌疑极高（PROBE高分），局部未发现强编辑证据（TruFor低分），整体为Fake但局部未被篡改。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.999961，位于 [0.8, 1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其高值在整图真伪判断中具有决定性作用。图像中狗的毛发质感过于光滑、缺乏自然细节，眼睛和鼻子区域有明显光泽，草坪纹理均匀、色彩饱和度高，这些视觉特征与 AI 生成图像的典型特征高度吻合，与 PROBE 的高分结果一致。

局部编辑方面，尚未调用 trufor 或 pim 工具进行测量。虽然图像整体呈现 AI 生成特征，但局部编辑（如添加、删除或替换内容）的判断需要依赖局部工具的测量结果。由于尚未测量，无法确认是否存在局部编辑，因此局部_manipulation 保持 Uncertain。然而，PROBE 的高分已足以支持整体 Fake 判定，局部编辑的存在与否不影响整体结论。

在当前证据下，PROBE 的高分是整图真伪判断的决定性依据，而局部编辑的测量尚未完成，因此局部结论为 Uncertain。整体结论为 Fake，因为 PROBE 的高分已明确支持整图 AI 生成嫌疑，且图像视觉特征与 AI 生成图像高度一致。局部编辑的缺失测量不影响整体结论，因为整体 Fake 判定已由 PROBE 的高分支持。

</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-b996380041"], "report": "图像整体呈现AI生成特征，PROBE工具高分支持整图AI生成，局部编辑尚未测量，故局部结论为Uncertain。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.999961，位于 [0.8, 1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。图像中狗的毛发质感过于光滑、缺乏自然细节，眼睛和鼻子区域有明显光泽，草坪纹理均匀、色彩饱和度高，这些视觉特征与 AI 生成图像高度吻合，与 PROBE 的高分结果一致。

局部编辑方面，TruFor 工具返回的局部篡改检测分数为 0.241061，低于其诊断阈值，未显示强局部响应。其主要候选 c1（bbox [105, 406, 412, 789]）响应为 0.761（区域响应明显），同区可靠性为 0.474（中等）。该候选区域位于狗的胸部和腹部，原图中该区域为狗的自然毛发和身体结构，无明显内容被添加、删除或替换的迹象。该响应可能源于生成过程中的纹理或光影处理，而非局部编辑。其他候选 c2 和 c3 的响应和可靠性较低，不足以支持局部 Tampered。

综合来看，PROBE 的高分已足以支持整体 Fake 判定，而 TruFor 的局部检测未发现强响应，且其主要候选区域无明显局部编辑迹象。因此，局部编辑的判断为 Uncertain，但不影响整体 Fake 判定。

</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-b996380041", "E-aef4bed174"], "report": "图像整体呈现AI生成特征，PROBE工具高分支持整图AI生成，局部编辑未发现强响应，故局部结论为Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
TruFor 候选 c1（bbox [105, 406, 412, 789]）响应 0.761（区域响应明显），同区可靠性 0.474（中等），但该区域原图内容为狗的颈部与胸部，无可见编辑痕迹或结构异常可解释该热区。该热区未对应任何可见水印、logo、时间戳、边框或文字，也无自然结构（如边缘、纹理）能解释其位置和形状。该响应未达到 TruFor 强候选标准（需响应≥0.75 且可靠性≥0.60），且无具体同区反证。因此，该候选不支持局部 Tampered，局部结论为 Not tampered。PROBE 高分支持整体 Fake，与局部 Not tampered 无冲突。无其他工具可补充测量，且当前证据已足够支持结论。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "整图AI生成嫌疑极高（PROBE高分），局部未发现强编辑证据（TruFor低分），整体为Fake但局部未被篡改。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:coverage_review`（msg#5）：

```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.2411（图级异常信号偏弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.761（区域响应明显），同区可靠性 0.474（中等），bbox [105, 406, 412, 789]，占全图 7.2%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [135, 33, 301, 186]，来源 trufor，平均响应 0.652315，同区可靠性 0.684396）；c3（bbox [566, 0, 580, 23]，来源 trufor，平均响应 0.515499，同区可靠性 0.854391）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1', 'c2', 'c3']，last_check_kinds=['coverage_review']（完整 instruction 见 JSON 与报告代码定位）

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.2411（图级异常信号偏弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.761（区域响应明显），同区可靠性 0.474（中等），bbox [105, 406, 412, 789]，占全图 7.2%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:candidate_exclusion`（msg#9）：

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [105, 406, 412, 789]，来源 trufor，可靠性 0.473842）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D round 0: types=['candidate_exclusion'] source={'verdict': 'Fake', 'local_manipulation': 'Not tampered'} action=rewrite_verdict allowed_retest=False next=Fake/Not tampered
- G round 0: types=['coverage_review'] source={'verdict': 'Fake', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Fake/Uncertain

---

### 18. `mnw__DIV2K_valid_HR__0851__q95`

- order=116；batch=3；dataset=MNW；真值：总体 `Real` / 局部 `Not tampered`
- 路径：D `probe→trufor`；G `probe→trufor→pim`（different_path_pim）
- 终裁结果：D `Real/Not tampered`（首裁 `Real/Not tampered`，D 各轮 `Real/Not tampered -> Real/Not tampered`）
- G 首裁 `Uncertain/Uncertain`；G 各轮 `Uncertain/Uncertain -> Uncertain/Uncertain -> Uncertain/Uncertain -> Uncertain/Uncertain`；G 总体结果 `active_abstain` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4, 4, 6, 6]；D 各轮=[4, 4]
- 专家证据：PROBE D/G `0.000645` / `0.000645`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.154875` / `0.154875`，候选数=3，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=['candidate_followup_hint']，图片 hash 相同=True
  - TruFor 主要候选：`c1` bbox=[208,759,487,946] 响应=0.775698，可靠性=0.415612，strong_candidate=False（区域响应达到强档要求，同区可靠性未达到强档要求），area=0.038634
  - TruFor map_metrics：has_high=True，peak=0.9968，high_fraction=0.10584442110177404
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：True；D 是否含：False；G PIM 调用：True（类别=no_own_candidate，own候选数=0，strong=False，merged same-region=0，PIM候选hint=False）
  - PIM 自有候选摘要：无自有候选
- 根因主类：**A2 — A2 非强候选两不靠仍Uncertain**（子类：A2b 未编辑+PIM路径非强候选/PIM无自有候选）
- G 终裁推理标记：cannot_exclude_mentioned, evidence_insufficient_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned
- D 终裁推理标记：natural_or_no_visible_edit_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 的原始分数为 0.000645，位于 [0.0, 0.2) 低档，大幅减弱整图 AI 生成嫌疑，不支持整体 Fake，也不排除局部编辑。TruFor 的局部篡改检测分数为 0.1549，低于其诊断阈值，未达到强响应，不构成局部编辑的证据。TruFor 返回的三个自有候选（c1、c2、c3）中，c1 的响应为 0.776（区域响应明显），同区可靠性为 0.416（中等），位于 [208, 759, 487, 946] 区域。该区域在原图中为金属结构的楼梯与栏杆，是建筑固有结构，无任何内容被添加、删除或替换的迹象。该响应区域的结构与热区形状完全匹配，属于自然结构，可解释。c2 和 c3 的响应区域同样为建筑固有结构，无编辑痕迹。因此，所有候选均被原图结构解释，无任何局部编辑证据。整体证据支持图像为真实拍摄，无局部篡改。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor"], "report": "整图真伪由 PROBE 判定为 Real（低档分数），局部编辑由 TruFor 判定为 Not tampered（无强响应候选，所有候选均被原图固有结构解释）。"}
</verdict>
```

**D 首裁 report**：整图真伪由 PROBE 判定为 Real（低档分数），局部编辑由 TruFor 判定为 Not tampered（无强响应候选，所有候选均被原图固有结构解释）。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.000645，位于 [0.0, 0.2) 低档区间，该区间“大幅减弱整图 AI 生成嫌疑”，但不单独建立整体真实（Real）结论，也不排除局部编辑。该分数是模型对 AI 生成类的预测概率，未经本地校准，其方向为 Real（高值代表 Fake），当前值极低，支持图像为真实拍摄。然而，PROBE 仅评估整图真伪，不涉及局部编辑检测，且其低分不能排除局部内容被替换或添加的可能性。

当前图像在视觉上无明显伪影、压缩块或结构错位，灯光排列规则，反射与阴影过渡自然，符合真实夜景摄影特征。但局部编辑的判断需依赖 trufor 或 pim 工具的测量，目前两者均未测量。由于 PROBE 的低分仅支持整体真实，而局部编辑的判断尚未完成，且图像中无明显可疑区域（如水印、文字、边界异常等），无法确认是否存在局部内容替换或添加。

根据规则，局部编辑判断需由局部能力工具测量，且在未测量时不能直接判定为 Not tampered。当前未测量任何局部工具，因此局部编辑状态为 Uncertain。由于 PROBE 低分支持整体真实，但局部编辑未测量，且无明确局部可疑区域，无法确认是否存在局部编辑，因此整体结论为 Uncertain。

在当前证据下，PROBE 的低分支持整体真实，但局部编辑未测量，且无明确局部可疑区域，无法确认是否存在局部编辑，因此整体结论为 Uncertain。
</reasoning>
<verdict>
{"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Low", "primary_evidence": ["E-bb452109f8"], "report": "图像整体真伪由 PROBE 低分支持为真实，但局部编辑未测量，且无明显可疑区域，无法确认是否存在局部编辑，故整体结论为 Uncertain。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 低分支持整体真实，但局部编辑未达强证据标准。TruFor 候选 c1（[208, 759, 487, 946]）响应 0.776（区域响应明显）但同区可靠性 0.416（中等），未达强候选。PIM 高响应区域 [229, 80, 1000, 913] 与 c1 无重叠，且 PIM 未在 c1 区域提供佐证。原图内容无明显编辑痕迹，无法确认局部编辑。因此整体结论为 Uncertain。
</reasoning>
<verdict>
{"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Low", "primary_evidence": ["E-bb452109f8", "E-f1e71d9d52", "E-283ffa524d"], "report": "图像整体真伪由 PROBE 低分支持为真实，但局部编辑未达强证据标准，且无明确局部可疑区域，无法确认是否存在局部编辑，故整体结论为 Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
TruFor 返回的三个候选（c1、c2、c3）均位于建筑固有结构区域，其响应区域与原图内容完全匹配。c1 位于 [208, 759, 487, 946]，为金属楼梯与栏杆，是建筑固有结构，无任何内容被添加、删除或替换的迹象；c2 位于 [221, 54, 496, 246]，为球体表面的网格结构，是建筑固有纹理；c3 位于 [162, 384, 302, 530]，为球体表面的网格结构，同样是建筑固有纹理。这些区域的热响应完全由建筑固有结构解释，无任何局部编辑痕迹。因此，所有候选均被原图结构解释，无任何局部编辑证据。局部结论为 Not tampered。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor"], "report": "整图真伪由 PROBE 判定为 Real（低档分数），局部编辑由 TruFor 判定为 Not tampered（所有候选均被原图固有结构解释）。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:coverage_review+closing_gap`（msg#5）：

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案补测复核）：你的结案以“trufor、pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.1549（图级异常信号很弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.776（区域响应明显），同区可靠性 0.416（中等），bbox [208, 759, 487, 946]，占全图 3.9%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [221, 54, 496, 246]，来源 trufor，平均响应 0.748429，同区可靠性 0.425941）；c3（bbox [162, 384, 302, 530]，来源 trufor，平均响应 0.768801，同区可靠性 0.43213）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:closing_gap`（msg#12）：

```text
[System: LAST CHECK（深判结案补测复核）：你的结案以“pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。]
```
- `deep_local_hint`（msg#16）：

```text
[System: 深判局部证据提示：本次 `pim` 已测。 现有候选 c1 · TruFor：响应 0.776（区域响应明显），同区可靠性 0.416（中等），bbox [208, 759, 487, 946]，占全图 3.9% 属于已测的其他专家，不能算作 PIM 的确认。 PIM 未在该区域提供佐证（若本次未指定请求框，表示 PIM 未形成自有高响应候选，具体请求框/此前候选区域响应见 pim_region_check；不能据此直接否定 TruFor 的独立证据）。已有 TruFor 证据仍按其区域响应和同区可靠性判断。]
```
- `evidence_citation_check`（msg#18）：

```text
[System: 你的结论引用了本会话不存在的证据：misattributed_value。已执行的专家/工具：pim（E-283ffa524d；candidate_regions.c1.area_fraction=0.038634, candidate_regions.c1.area_percent=3.86, candidate_regions.c1.bbox.xmax=946, candidate_regions.c1.bbox.xmin=759, candidate_regions.c1.bbox.ymax=487, candidate_regions.c1.bbox.ymin=208, candidate_regions.c1.high_response_pixels=105926, candidate_regions.c1.mean_response=0.775698, candidate_regions.c1.per_source.trufor.area_fraction=0.038634, candidate_regions.c1.per_source.trufor.bbox.xmax=946, candidate_regions.c1.per_source.trufor.bbox.xmin=759, candidate_regions.c1.per_source.trufor.bbox.ymax=487, candidate_regions.c1.per_source.trufor.bbox.ymin=208, candidate_regions.c1.per_source.trufor.high_response_pixels=105926, candidate_regions.c1.per_source.trufor.mean_response=0.775698, candidate_regions.c1.per_source.trufor.reliability=0.415612, candidate_regions.c1.rank_score=0.152468, candidate_regions.c1.reliability=0.415612, candidate_regions.c2.area_fraction=0.040371, candidate_regions.c2.area_percent=4.04, candidate_regions.c2.bbox.xmax=246, candidate_regions.c2.bbox.xmin=54, candidate_regions.c2.bbox.ymax=496, candidate_regions.c2.bbox.ymin=221, candidate_regions.c2.high_response_pixels=110687, candidate_regions.c2.mean_response=0.748429, candidate_regions.c2.per_source.trufor.area_fraction=0.040371, candidate_regions.c2.per_source.trufor.bbox.xmax=246, candidate_regions.c2.per_source.trufor.bbox.xmin=54, candidate_regions.c2.per_source.trufor.bbox.ymax=496, candidate_regions.c2.per_source.trufor.bbox.ymin=221, candidate_regions.c2.per_source.trufor.high_response_pixels=110687, candidate_regions.c2.per_source.trufor.mean_response=0.748429, candidate_regions.c2.per_source.trufor.reliability=0.425941, candidate_regions.c2.rank_score=0.150378, candidate_regions.c2.reliability=0.425941, candidate_regions.c3.area_fraction=0.006898, candidate_regions.c3.area_percent=0.69, candidate_regions.c3.bbox.xmax=530, candidate_regions.c3.bbox.xmin=384, candidate_regions.c3.bbox.ymax=302, candidate_regions.c3.bbox.ymin=162, candidate_regions.c3.high_response_pixels=18913, candidate_regions.c3.mean_response=0.768801, candidate_regions.c3.per_source.trufor.area_fraction=0.006898, candidate_regions.c3.per_source.trufor.bbox.xmax=530, candidate_regions.c3.per_source.trufor.bbox.xmin=384, candidate_regions.c3.per_source.trufor.bbox.ymax=302, candidate_regions.c3.per_source.trufor.bbox.ymin=162, candidate_regions.c3.per_source.trufor.high_response_pixels=18913, candidate_regions.c3.per_source.trufor.mean_response=0.768801, candidate_regions.c3.per_source.trufor.reliability=0.43213, candidate_regions.c3.rank_score=0.063853, candidate_regions.c3.reliability=0.43213, condition_metadata.region_area_ratio=1, pim_region_check.actual_high_response.high_response_pixels_global=37772, pim_region_check.actual_high_response.peak_response=0.835294, pim_region_check.prior_candidate_regions.c1.high_response_fraction=0, pim_region_check.prior_candidate_regions.c1.high_response_pixels=0, pim_region_check.prior_candidate_regions.c1.mean_response=0.018014, pim_region_check.prior_candidate_regions.c1.peak_response=0.047059, pim_region_check.prior_candidate_regions.c2.high_response_fraction=0.161783, pim_region_check.prior_candidate_regions.c2.high_response_pixels=23465, pim_region_check.prior_candidate_regions.c2.mean_response=0.307052, pim_region_check.prior_candidate_regions.c2.peak_response=0.796078, pim_region_check.prior_candidate_regions.c3.high_response_fraction=0, pim_region_check.prior_candidate_regions.c3.high_response_pixels=0, pim_region_check.prior_candidate_regions.c3.mean_response=0.005416, pim_region_check.prior_candidate_regions.c3.peak_response=0.011765, strength=0.0138）；probe（E-bb452109f8；condition_metadata.region_area_ratio=1, raw_metric=0.000645, strength=0.0006）；trufor（E-f1e71d9d52；candidate_regions.c1.area_fraction=0.038634, candidate_regions.c1.area_percent=3.86, candidate_regions.c1.bbox.xmax=946, candidate_regions.c1.bbox.xmin=759, candidate_regions.c1.bbox.ymax=487, candidate_regions.c1.bbox.ymin=208, candidate_regions.c1.high_response_pixels=105926, candidate_regions.c1.mean_response=0.775698, candidate_regions.c1.per_source.trufor.area_fraction=0.038634, candidate_regions.c1.per_source.trufor.bbox.xmax=946, candidate_regions.c1.per_source.trufor.bbox.xmin=759, candidate_regions.c1.per_source.trufor.bbox.ymax=487, candidate_regions.c1.per_source.trufor.bbox.ymin=208, candidate_regions.c1.per_source.trufor.high_response_pixels=105926, candidate_regions.c1.per_source.trufor.mean_response=0.775698, candidate_regions.c1.per_source.trufor.reliability=0.415612, candidate_regions.c1.rank_score=0.152468, candidate_regions.c1.reliability=0.415612, candidate_regions.c2.area_fraction=0.040371, candidate_regions.c2.area_percent=4.04, candidate_regions.c2.bbox.xmax=246, candidate_regions.c2.bbox.xmin=54, candidate_regions.c2.bbox.ymax=496, candidate_regions.c2.bbox.ymin=221, candidate_regions.c2.high_response_pixels=110687, candidate_regions.c2.mean_response=0.748429, candidate_regions.c2.per_source.trufor.area_fraction=0.040371, candidate_regions.c2.per_source.trufor.bbox.xmax=246, candidate_regions.c2.per_source.trufor.bbox.xmin=54, candidate_regions.c2.per_source.trufor.bbox.ymax=496, candidate_regions.c2.per_source.trufor.bbox.ymin=221, candidate_regions.c2.per_source.trufor.high_response_pixels=110687, candidate_regions.c2.per_source.trufor.mean_response=0.748429, candidate_regions.c2.per_source.trufor.reliability=0.425941, candidate_regions.c2.rank_score=0.150378, candidate_regions.c2.reliability=0.425941, candidate_regions.c3.area_fraction=0.006898, candidate_regions.c3.area_percent=0.69, candidate_regions.c3.bbox.xmax=530, candidate_regions.c3.bbox.xmin=384, candidate_regions.c3.bbox.ymax=302, candidate_regions.c3.bbox.ymin=162, candidate_regions.c3.high_response_pixels=18913, candidate_regions.c3.mean_response=0.768801, candidate_regions.c3.per_source.trufor.area_fraction=0.006898, candidate_regions.c3.per_source.trufor.bbox.xmax=530, candidate_regions.c3.per_source.trufor.bbox.xmin=384, candidate_regions.c3.per_source.trufor.bbox.ymax=302, candidate_regions.c3.per_source.trufor.bbox.ymin=162, candidate_regions.c3.per_source.trufor.high_response_pixels=18913, candidate_regions.c3.per_source.trufor.mean_response=0.768801, candidate_regions.c3.per_source.trufor.reliability=0.43213, candidate_regions.c3.rank_score=0.063853, candidate_regions.c3.reliability=0.43213, condition_metadata.region_area_ratio=1, raw_metric=0.154875, strength=0.1549）；本会话未执行的专家/工具：（无）。“峰值响应为 0.835…”（0.835 属于 pim_expert 的 pim_region_check.actual_high_response.peak_response，不属于句子所指的候选 c1）。请只使用上面“已执行”的专家返回过的数值重写结论；如果这些测量不足以判定，就如实说明还缺什么测量，不要为任何未执行的专家编造结果、也不要引用任何 token 里没有的数值，不要自行编造不存在的强档规则或阈值。]
```
- `format_rewrite`（msg#19）：

```text
[System: 结案输出格式：本轮只重写裁决，请输出简短的 <reasoning> 和完整的 <verdict>；如果直接返回结构完整、可解析的裸 <verdict> 也可以接受。不要输出 <call_*>，不要调用任何专家。]
```

**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1', 'c2', 'c3']，last_check_kinds=['closing_gap', 'coverage_review']（完整 instruction 见 JSON 与报告代码定位）

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.1549（图级异常信号很弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.776（区域响应明显），同区可靠性 0.416（中等），bbox [208, 759, 487, 946]，占全图 3.9%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:candidate_exclusion`（msg#9）：

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [208, 759, 487, 946]，来源 trufor，可靠性 0.415612）；c2（bbox [221, 54, 496, 246]，来源 trufor，可靠性 0.425941）；c3（bbox [162, 384, 302, 530]，来源 trufor，可靠性 0.43213）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D round 0: types=['candidate_exclusion'] source={'verdict': 'Real', 'local_manipulation': 'Not tampered'} action=rewrite_verdict allowed_retest=False next=Real/Not tampered
- G round 0: types=['closing_gap', 'coverage_review'] source={'verdict': 'Uncertain', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Uncertain/Uncertain
- G round 1: types=['closing_gap'] source={'verdict': 'Uncertain', 'local_manipulation': 'Uncertain'} action=retest called=['pim'] next=Uncertain/Uncertain

---

### 19. `mnw__Google_Imagen4__Google_Imagen4_71976a05222e4b96a8961153e__q95`

- order=118；batch=3；dataset=MNW；真值：总体 `Fake` / 局部 `Not tampered`
- 路径：D `probe→trufor`；G `probe→trufor`（same_path）
- 终裁结果：D `Fake/Not tampered`（首裁 `Fake/Not tampered`，D 各轮 `Fake/Not tampered -> Fake/Not tampered -> Fake/Not tampered`）
- G 首裁 `Fake/Uncertain`；G 各轮 `Fake/Uncertain -> Fake/Uncertain -> Fake/Uncertain`；G 总体结果 `correct` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4, 4]；D 各轮=[4, 4, 4]
- 专家证据：PROBE D/G `0.932732` / `0.932732`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.368228` / `0.368228`，候选数=3，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=['candidate_followup_hint']，图片 hash 相同=True
  - TruFor 主要候选：`c1` bbox=[440,543,624,643] 响应=0.826563，可靠性=0.306489，strong_candidate=False（区域响应达到强档要求，同区可靠性未达到强档要求），area=0.00567
  - TruFor map_metrics：has_high=True，peak=0.9993，high_fraction=0.006320837772253788
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：True；D 是否含：False；G PIM 调用：False（类别=N/A，own候选数=0，strong=None，merged same-region=0，PIM候选hint=False）
- 根因主类：**A2 — A2 非强候选两不靠仍Uncertain**（子类：A2a 未编辑+同路径非强候选）
- G 终裁推理标记：evidence_insufficient_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned
- D 终裁推理标记：evidence_insufficient_mentioned, strong_threshold_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 返回的整图 AI 生成嫌疑分数为 0.9327（高），落在 [0.8,1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake。TruFor 返回的局部篡改分数为 0.3682（图级异常信号偏弱），未达其诊断阈值，不构成强局部编辑证据。其主要候选 c1（[440,543,624,643]）响应 0.827（区域响应明显），但同区可靠性仅 0.306（偏低），且该区域原图内容为消防员悬挂的救援设备与背景建筑，无可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区。该响应区域无具体结构可解释，且可靠性偏低，不足以支持局部 Tampered。其他候选响应更低、可靠性更弱，无足够证据支持局部编辑。因此，局部编辑判断为 Not tampered。整体 Fake 由 PROBE 高分支持，局部 Not tampered 由 TruFor 低分与低可靠性候选支持，二者无冲突。证据充分，可结案。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "整图 AI 生成嫌疑高（PROBE 0.9327），支持整体 Fake；局部无强编辑证据（TruFor 分数 0.3682，候选可靠性低），判 Not tampered。"}
</verdict>
```

**D 首裁 report**：整图 AI 生成嫌疑高（PROBE 0.9327），支持整体 Fake；局部无强编辑证据（TruFor 分数 0.3682，候选可靠性低），判 Not tampered。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE返回的原始分数为0.9327，位于[0.8,1.0]高分区间，显著增强整图AI生成嫌疑，足以支持整体Fake判断。该分数是模型对AI生成类的预测概率，非校准概率，其高值本身即构成强证据。图像中消防员装备纹理过于均匀、悬吊装置连接点缺乏物理合理性、背景建筑窗户排列与透视不自然，均符合AI生成图像的典型特征，与PROBE高分结果一致。局部编辑问题尚未测量，但PROBE高分已足以支持整体Fake，无需依赖局部工具进一步验证。局部工具（trufor/pim）虽可补充局部编辑证据，但PROBE的高分已独立支持整体Fake，且局部编辑与否不影响整体AI生成的判断。因此，无需再调用局部工具，可直接下结论。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-dd6c454d0d"], "report": "图像整体呈现AI生成特征，PROBE高分（0.9327）支持整体Fake；局部编辑未测量，故标记为Uncertain。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<reasoning>
TruFor（E-b7c78fc316）已测量，其局部篡改分数0.3682低于诊断阈值，图级异常信号偏弱，表明无强局部编辑证据。主要候选c1（[440,543,624,643]）响应0.827（区域响应明显），但同区可靠性仅0.306（偏低），且该区域原图内容为消防员悬吊装置与绳索连接处，无明显内容添加、删除或替换痕迹。该响应可能源于AI生成纹理或光影合成，而非真实局部编辑。其他候选c2、c3响应更低或可靠性更高，但均未达到强候选标准，且无具体结构解释其位置与形状。PROBE高分（0.9327）已支持整体Fake，但局部编辑问题需独立判断。由于TruFor的响应区域无具体内容异常，且可靠性偏低，不足以支持局部Tampered；同时，无其他局部工具测量，故局部标记为Uncertain。PIM虽可补充证据，但其高响应区域需与原图内容匹配，且当前无明确编辑疑点，故无需调用。现有证据支持整体Fake，但局部编辑未定，故保留Uncertain。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-dd6c454d0d", "E-b7c78fc316"], "report": "图像整体呈现AI生成特征，PROBE高分（0.9327）支持整体Fake；TruFor（E-b7c78fc316）已测量，其主要候选c1响应0.827但可靠性0.306偏低，且原图内容无具体编辑痕迹，故局部标记为Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
c1（[440,543,624,643]）响应 0.827（区域响应明显），但同区可靠性仅 0.306（偏低），且该区域原图内容为消防员悬挂的救援设备与背景建筑，无可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区。该响应区域无具体结构可解释，且可靠性偏低，不足以支持局部 Tampered。c2（[745,790,780,817]）响应 0.725（区域响应中等），同区可靠性 0.255（偏低），该区域原图内容为地面碎石与建筑边缘，无可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区。该响应区域无具体结构可解释，且可靠性偏低，不足以支持局部 Tampered。c3（[470,555,479,557]）响应 0.519（接近候选提取阈值），同区可靠性 0.552（中等），该区域原图内容为消防员装备的细部与背景建筑，无可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区。该响应区域无具体结构可解释，且响应强度未达强候选标准，不足以支持局部 Tampered。所有候选响应强度均未达强候选标准，可靠性均未达高可靠标准，且无具体结构可解释，不足以支持局部 Tampered。因此，局部编辑判断为 Not tampered。整体 Fake 由 PROBE 高分支持，局部 Not tampered 由 TruFor 低分与低可靠性候选支持，二者无冲突。证据充分，可结案。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "整图 AI 生成嫌疑高（PROBE 0.9327），支持整体 Fake；局部无强编辑证据（TruFor 分数 0.3682，候选可靠性低），判 Not tampered。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:closing_consistency+coverage_review`（msg#5）：

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.3682（图级异常信号偏弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.827（区域响应明显），同区可靠性 0.306（偏低），bbox [440, 543, 624, 643]，占全图 0.6%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [745, 790, 780, 817]，来源 trufor，平均响应 0.724899，同区可靠性 0.255414）；c3（bbox [470, 555, 479, 557]，来源 trufor，平均响应 0.518639，同区可靠性 0.55161）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:local_closing`（msg#12）：

```text
[System: LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-b7c78fc316），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑未测量，TruFor响应区域无具体内容异常且可靠性偏低，故局部标记为Uncertain。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id，并说明 strong_candidate/strength_basis 与支持 Tampered 的其他有效证据；不采纳则说明原图中与其位置形状吻合的具体结构，或改为 Uncertain（证据不足/疑点未解）或 Not tampered（已排除）。不得把已测工具写成未调用。最终结论仍由你决定。]
```

**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1', 'c2', 'c3']，last_check_kinds=['closing_consistency', 'coverage_review']（完整 instruction 见 JSON 与报告代码定位）

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.3682（图级异常信号偏弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.827（区域响应明显），同区可靠性 0.306（偏低），bbox [440, 543, 624, 643]，占全图 0.6%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:candidate_exclusion`（msg#9）：

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [745, 790, 780, 817]，来源 trufor，可靠性 0.255414）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]
```
- `last_check:candidate_exclusion`（msg#11）：

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c3（bbox [470, 555, 479, 557]，来源 trufor，可靠性 0.55161）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D round 0: types=['candidate_exclusion'] source={'verdict': 'Fake', 'local_manipulation': 'Not tampered'} action=rewrite_verdict allowed_retest=False next=Fake/Not tampered
- D round 1: types=['candidate_exclusion'] source={'verdict': 'Fake', 'local_manipulation': 'Not tampered'} action=rewrite_verdict allowed_retest=False next=Fake/Not tampered
- G round 0: types=['closing_consistency', 'coverage_review'] source={'verdict': 'Fake', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Fake/Uncertain
- G round 1: types=['local_closing'] source={'verdict': 'Fake', 'local_manipulation': 'Uncertain'} action=rewrite_verdict called=None next=Fake/Uncertain

---

### 20. `mnw__Midjourney_v7__Midjourney_v7_54469c21a19c4d109b046a6e8__q95`

- order=120；batch=3；dataset=MNW；真值：总体 `Fake` / 局部 `Not tampered`
- 路径：D `probe→trufor`；G `probe→trufor→pim`（different_path_pim）
- 终裁结果：D `Fake/Not tampered`（首裁 `Fake/Not tampered`，D 各轮 `Fake/Not tampered -> Fake/Not tampered -> Fake/Not tampered`）
- G 首裁 `Fake/Uncertain`；G 各轮 `Fake/Uncertain -> Fake/Uncertain -> Fake/Uncertain -> Fake/Uncertain`；G 总体结果 `correct` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4, 4, 6, 6]；D 各轮=[4, 4, 4]
- 专家证据：PROBE D/G `0.969491` / `0.969491`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.057081` / `0.057081`，候选数=3，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=['candidate_followup_hint']，图片 hash 相同=True
  - TruFor 主要候选：`c1` bbox=[233,462,436,606] 响应=0.790844，可靠性=0.348988，strong_candidate=False（区域响应达到强档要求，同区可靠性未达到强档要求），area=0.020494
  - TruFor map_metrics：has_high=True，peak=0.9898，high_fraction=0.024487969015731293
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：True；D 是否含：False；G PIM 调用：True（类别=own_strong_candidate，own候选数=1，strong=True，merged same-region=0，PIM候选hint=True）
  - PIM 自有候选摘要：c4 bbox=[234,461,1000,733] 响应=0.9153 strong=True
- 根因主类：**A2 — A2 非强候选两不靠仍Uncertain**（子类：A2b 未编辑+PIM路径非强候选/PIM自有强候选）
- G 终裁推理标记：cannot_exclude_mentioned, natural_or_no_visible_edit_mentioned
- D 终裁推理标记：evidence_insufficient_mentioned, natural_or_no_visible_edit_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 返回的整图 AI 生成嫌疑分数为 0.9695（高响应档），强烈支持整图为 AI 生成（Fake）。TruFor 的局部编辑检测分数为 0.0571（低响应档），未达到其诊断阈值，且其三个自有候选（c1、c2、c3）的同区可靠性均偏低（0.349、0.288、0.384），虽有区域响应明显（0.791、0.873、0.759），但不足以构成局部编辑的独立证据。c1 候选区域 [233, 462, 436, 606] 对应原图中女性人物的侧脸轮廓，该区域在原图中为自然人像，无可见编辑痕迹或非内容结构（如水印、logo、文字）能解释其高响应。因此，c1 候选无法被解释为非内容结构，但其响应强度与低可靠性结合，不足以支持局部 Tampered。整体证据显示：整图 AI 生成嫌疑强烈，但局部编辑无足够证据支持。根据规则，局部 Tampered 时总体必须为 Fake，但此处局部证据不足，故局部结论为 Not tampered。最终结论：整图为 AI 生成（Fake），但无局部编辑证据。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "整图 AI 生成嫌疑强烈（PROBE 分数 0.9695），但局部编辑无足够证据支持（TruFor 分数 0.0571，候选可靠性低）。"}
</verdict>
```

**D 首裁 report**：整图 AI 生成嫌疑强烈（PROBE 分数 0.9695），但局部编辑无足够证据支持（TruFor 分数 0.0571，候选可靠性低）。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.9695，位于 [0.8, 1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其高值在项目验证数据上表现良好（AUROC 0.986），且其方向明确：越高越倾向 AI 生成。此分数不直接等同于“整图由 AI 生成”，也不排除局部编辑，但其高值足以支持整体 Fake。当前图像无明显局部编辑迹象，但 PROBE 的高分表明图像整体可能为 AI 生成，因此需进一步确认局部是否被编辑。由于 PROBE 已给出强证据支持整体 Fake，且局部编辑判断需依赖局部工具（trufor 或 pim），而当前尚未测量局部工具，需判断是否有必要调用局部工具。若调用局部工具，其结果可能支持或不支持局部编辑，但整体 Fake 已由 PROBE 确立，局部编辑与否不影响整体结论。因此，可直接基于 PROBE 的高分得出整体 Fake 判定，无需再调用局部工具，因为局部编辑与否不影响整体 AI 生成的判断。局部工具的测量结果可能补充局部编辑证据，但不会改变整体 Fake 的结论。因此，可直接结案，无需再调用局部工具。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-e22feac165"], "report": "图像整体由AI生成，PROBE工具返回高分（0.9695，高档），支持整体Fake；局部编辑未测量，故标记为Uncertain。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<planning>
Suspected Region: [234, 461, 1000, 733]（c4候选区域）
Visual Observation: 原图中该区域为女性侧脸轮廓及部分身体，头发与背景融合处有轻微模糊，但无明显添加、删除或替换痕迹。该区域在原图中为自然人像部分，无可见水印、logo、时间戳、边框或文字叠加。
Suspected Anomalies: 无明显局部编辑痕迹，该区域响应为 PIM 异常图中的高响应区，但原图内容为自然人像，无具体结构可解释该热区。
Tool Target & Hypothesis: 该候选区域响应很强（PIM 自有区域响应≥0.90），但原图内容为自然人像，无具体结构可解释该热区。因此，该候选不支持局部 Tampered。由于 TruFor 的响应在同区可靠性不足，且 PIM 无独立可靠性图，无法确认局部编辑。因此，局部应标记为 Uncertain。
</planning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-e22feac165", "E-5869385a53", "E-1d24d09d92"], "report": "图像整体由AI生成，PROBE工具返回高分（0.9695，高档），支持整体Fake；已测量局部工具trufor（E-5869385a53）和pim（E-1d24d09d92）均未提供足够证据支持局部Tampered。TruFor候选c1响应虽高但同区可靠性偏低（0.349），PIM候选c4响应虽强但原图内容为自然人像，无具体结构可解释该热区，故局部标记为Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
c1 候选区域 [233, 462, 436, 606] 位于原图中女性人物的侧脸轮廓，该区域在原图中为自然人像，无可见编辑痕迹或非内容结构（如水印、logo、文字）能解释其高响应。c3 候选区域 [147, 239, 200, 292] 位于女性人物的左耳与发际线区域，该区域在原图中为自然人像，无可见编辑痕迹或非内容结构能解释其高响应。两个候选的响应强度虽明显（0.791、0.759），但同区可靠性均偏低（0.349、0.384），不足以构成局部编辑的独立证据。根据规则，强响应候选若无法指出原图中具体物体、边界、文字或水印，应支持局部 Tampered，但此处无具体结构能解释热区，且可靠性低，不足以支持局部 Tampered。因此，c1 和 c3 候选无法被解释为非内容结构，但其响应强度与低可靠性结合，不足以支持局部 Tampered。整体证据显示：整图 AI 生成嫌疑强烈，但局部编辑无足够证据支持。根据规则，局部 Tampered 时总体必须为 Fake，但此处局部证据不足，故局部结论为 Not tampered。最终结论：整图为 AI 生成（Fake），但无局部编辑证据。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "整图 AI 生成嫌疑强烈（PROBE 分数 0.9695），但局部编辑无足够证据支持（TruFor 分数 0.0571，候选可靠性低）。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:closing_consistency+coverage_review`（msg#5）：

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.0571（图级异常信号很弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.791（区域响应明显），同区可靠性 0.349（偏低），bbox [233, 462, 436, 606]，占全图 2.0%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [191, 307, 241, 356]，来源 trufor，平均响应 0.873397，同区可靠性 0.287902）；c3（bbox [147, 239, 200, 292]，来源 trufor，平均响应 0.759161，同区可靠性 0.383745）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:closing_consistency+local_closing`（msg#12）：

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-5869385a53），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请保留并修正上述全部问题：若需要补测，请从仍适用且可调用的局部工具中选择一个（当前仍可调用：`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接结案，请先按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id，并说明候选的 strong_candidate/strength_basis 以及除该候选外仍有哪些有效证据足以支持 Tampered；不能采纳则说明原图中哪个具体结构能解释该候选，或将局部改为 Uncertain（证据不足/疑点未解）或 Not tampered（已排除）。若直接结案而不调用仍可用的局部工具（当前仍可调用：`pim`），请结合当前图像、已有证据和该工具能力说明为什么它无法实质解决剩余疑点或补测为何不会改变结论；总体已经明确不能单独作为跳过局部调查的理由。不得把已测工具写成未调用。最终结论仍由你决定。]
```
- `deep_local_hint`（msg#16）：

```text
[System: 深判局部证据提示：PIM 无图级分数、无独立可靠性图。本次 `pim` 返回主要候选（本专家自有）c4 · PIM：响应 0.915（区域响应很强），bbox [234, 461, 1000, 733]，占全图 13.8%，位置 中部。此前已测 TruFor 的自有候选：c1 · TruFor：响应 0.791（区域响应明显），同区可靠性 0.349（偏低），bbox [233, 462, 436, 606]，占全图 2.0%。当前候选没有记录到与该候选的同区 mask 交叠，不能写成同区共同支持。本次为复核后返回，主要候选同上。本次 PIM 调用未指定请求区域，不虚构 requested_region；以下 PIM 响应位于此前已投递的 TruFor 候选区域，来源标记为 prior_trufor_candidate，不是模型本次请求框：c1 bbox [233, 462, 436, 606] mean 0.785856 / peak 0.996078 / 高响应占比 0.788846（source=prior_trufor_candidate，same_region_support=false）；c2 bbox [191, 307, 241, 356] mean 0.0 / peak 0.0 / 高响应占比 0.0（source=prior_trufor_candidate，same_region_support=false）；c3 bbox [147, 239, 200, 292] mean 0.0 / peak 0.0 / 高响应占比 0.0（source=prior_trufor_candidate，same_region_support=false）。PIM 在其他位置发现的独立候选：c4；它们与请求区域/此前候选不同区，必须分别评价，不能写成同区共同支持。请明确回答两点：PIM 是否支持原来的局部疑点，以及 PIM 是否在其他位置发现了独立异常。PIM 全图实际高响应：has_high_response=true，bbox=[234, 461, 1000, 733]，peak=0.996078。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c4：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:local_closing`（msg#18）：

```text
[System: LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`、`pim`（E-5869385a53, E-1d24d09d92），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id，并说明 strong_candidate/strength_basis 与支持 Tampered 的其他有效证据；不采纳则说明原图中与其位置形状吻合的具体结构，或改为 Uncertain（证据不足/疑点未解）或 Not tampered（已排除）。不得把已测工具写成未调用。最终结论仍由你决定。]
```

**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1', 'c2', 'c3']，last_check_kinds=['closing_consistency', 'coverage_review']（完整 instruction 见 JSON 与报告代码定位）

**G 的 PIM 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c4']，last_check_kinds=['closing_consistency', 'coverage_review', 'closing_consistency', 'local_closing']

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.0571（图级异常信号很弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.791（区域响应明显），同区可靠性 0.349（偏低），bbox [233, 462, 436, 606]，占全图 2.0%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:candidate_exclusion`（msg#9）：

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [191, 307, 241, 356]，来源 trufor，可靠性 0.287902）；c3（bbox [147, 239, 200, 292]，来源 trufor，可靠性 0.383745）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]
```
- `last_check:candidate_exclusion`（msg#11）：

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [233, 462, 436, 606]，来源 trufor，可靠性 0.348988）；c3（bbox [147, 239, 200, 292]，来源 trufor，可靠性 0.383745）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D round 0: types=['candidate_exclusion'] source={'verdict': 'Fake', 'local_manipulation': 'Not tampered'} action=rewrite_verdict allowed_retest=False next=Fake/Not tampered
- D round 1: types=['candidate_exclusion'] source={'verdict': 'Fake', 'local_manipulation': 'Not tampered'} action=rewrite_verdict allowed_retest=False next=Fake/Not tampered
- G round 0: types=['closing_consistency', 'coverage_review'] source={'verdict': 'Fake', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Fake/Uncertain
- G round 1: types=['closing_consistency', 'local_closing'] source={'verdict': 'Fake', 'local_manipulation': 'Uncertain'} action=retest called=['pim'] next=Fake/Uncertain
- G round 2: types=['local_closing'] source={'verdict': 'Fake', 'local_manipulation': 'Uncertain'} action=rewrite_verdict called=None next=Fake/Uncertain

---

### 21. `autosplice__41734__authentic`

- order=121；batch=3；dataset=AutoSplice；真值：总体 `Real` / 局部 `Not tampered`
- 路径：D `probe→trufor`；G `probe→trufor→pim`（different_path_pim）
- 终裁结果：D `Real/Not tampered`（首裁 `Real/Not tampered`，D 各轮 `Real/Not tampered`）
- G 首裁 `Real/Uncertain`；G 各轮 `Real/Uncertain -> Real/Uncertain -> Real/Uncertain`；G 总体结果 `correct` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4, 4, 6]；D 各轮=[4]
- 专家证据：PROBE D/G `0.154990` / `0.154990`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.176117` / `0.176117`，候选数=1，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=['candidate_followup_hint']，图片 hash 相同=True
  - TruFor 主要候选：`c1` bbox=[379,742,500,820] 响应=0.752432，可靠性=0.232807，strong_candidate=False（区域响应达到强档要求，同区可靠性未达到强档要求），area=0.006602
  - TruFor map_metrics：has_high=True，peak=0.9276，high_fraction=0.006601969401041667
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：True；D 是否含：False；G PIM 调用：True（类别=own_nonstrong_candidate，own候选数=1，strong=False，merged same-region=1，PIM候选hint=True）
  - PIM 自有候选摘要：c1 bbox=[379,742,500,820] 响应=0.7524 strong=False
- 根因主类：**A2 — A2 非强候选两不靠仍Uncertain**（子类：A2b 未编辑+PIM路径非强候选/PIM自有非强候选）
- G 终裁推理标记：cannot_exclude_mentioned, evidence_insufficient_mentioned, strong_threshold_mentioned
- D 终裁推理标记：cannot_exclude_mentioned, evidence_insufficient_mentioned, natural_or_no_visible_edit_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 的原始分数为 0.15499，位于 [0.0, 0.2) 低档，大幅减弱整图 AI 生成嫌疑，不支持整体 Fake，也不排除局部编辑。TruFor 的局部篡改检测分数为 0.176117，低于其诊断阈值，图级异常信号弱，不构成强局部编辑证据。其唯一自有候选 c1 的响应为 0.752（区域响应明显），但同区可靠性仅 0.233（偏低），且该候选区域 [379, 742, 500, 820] 位于原图中人物所坐的太阳能板区域，该区域在原图中为自然内容（人物与太阳能板），无可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区。该候选响应位置与形状与原图内容一致，但可靠性偏低，不足以独立支持局部 Tampered。综合来看，PROBE 低档支持整图真实，TruFor 无强局部编辑证据，且其唯一候选因可靠性不足无法支持编辑，故局部编辑判断为 Not tampered。整体结论为 Real，因整图真伪证据（PROBE 低档）支持真实，且局部编辑无足够证据支持篡改。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "整图真伪证据（PROBE 低档）支持真实，局部编辑无足够证据支持篡改。"}
</verdict>
```

**D 首裁 report**：整图真伪证据（PROBE 低档）支持真实，局部编辑无足够证据支持篡改。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 已测量整图真伪，其原始分数为 0.155（位于 [0,0.2) 低档），方向为 Real，显著减弱了整图 AI 生成的嫌疑。该分数不单独支持整体 Real，也不排除局部编辑，但其低值表明图像整体更倾向真实拍摄。视觉上，图像呈现规则的太阳能电池板阵列和一个比例正常的工作人员，未见明显合成痕迹。然而，人物在如此大规模阵列中的突出位置和姿态仍存疑，可能暗示局部编辑或AI生成。由于 PROBE 未检测到整图生成嫌疑，且局部编辑的判断需依赖局部工具，而当前尚未调用 trufor 或 pim，无法确认是否存在局部内容添加、删除或替换。因此，局部编辑问题尚未解决，需进一步测量。若调用 trufor 或 pim，其结果可能揭示局部编辑，但 PROBE 的低值已表明整图更倾向真实，局部编辑若存在，可能仅限于人物或背景的微调，不会改变整体 Real 的判断。因此，当前证据不足以支持局部 Tampered，但也不能排除，需进一步测量。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Medium", "primary_evidence": ["E-de75477f12"], "report": "图像整体倾向真实拍摄，PROBE 低分支持 Real；但人物位置异常，局部编辑存疑，尚未测量，故局部为 Uncertain。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 已测量整图真伪，其原始分数为 0.155（位于 [0,0.2) 低档），方向为 Real，显著减弱了整图 AI 生成的嫌疑。该分数不单独支持整体 Real，也不排除局部编辑，但其低值表明图像整体更倾向真实拍摄。视觉上，图像呈现规则的太阳能电池板阵列和一个比例正常的工作人员，未见明显合成痕迹。然而，人物在如此大规模阵列中的突出位置和姿态仍存疑，可能暗示局部编辑或AI生成。trufor 和 pim 均已测量局部编辑，其图级异常分数均为低值（0.1761 和无图级分数），未达到诊断阈值，不构成强局部编辑证据。其主要候选 c1（bbox [379, 742, 500, 820]）响应为 0.752（区域响应明显），但同区可靠性仅为 0.233（偏低），不足以独立支持局部 Tampered。pim 在该区域的响应为 0.527（接近候选提取阈值），位置在右侧，与 trufor 的响应区域有部分重叠（mask IoU 0.313），但 pim 的响应未达到强档要求（PIM 无独立可靠性图，高响应不等同于高可靠性）。原图中该区域为人物所在位置，其姿态和比例在如此大规模阵列中显得异常突出，但 trufor 和 pim 的响应和可靠性不足以证明该区域被编辑。因此，局部编辑问题仍未解决，需进一步测量。若调用其他工具，其结果可能揭示局部编辑，但 trufor 和 pim 的低可靠性已表明该区域的编辑可能性较低，不会实质改变结论。因此，当前证据不足以支持局部 Tampered，但也不能排除，需进一步测量。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Medium", "primary_evidence": ["E-de75477f12", "E-897329edf7", "E-b302fef3ef"], "report": "图像整体倾向真实拍摄，PROBE 低分支持 Real；但人物位置异常，局部编辑存疑，trufor 和 pim 未测出强局部编辑证据，故局部为 Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 的原始分数为 0.15499，位于 [0.0, 0.2) 低档，大幅减弱整图 AI 生成嫌疑，不支持整体 Fake，也不排除局部编辑。TruFor 的局部篡改检测分数为 0.176117，低于其诊断阈值，图级异常信号弱，不构成强局部编辑证据。其唯一自有候选 c1 的响应为 0.752（区域响应明显），但同区可靠性仅 0.233（偏低），且该候选区域 [379, 742, 500, 820] 位于原图中人物所坐的太阳能板区域，该区域在原图中为自然内容（人物与太阳能板），无可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区。该候选响应位置与形状与原图内容一致，但可靠性偏低，不足以独立支持局部 Tampered。综合来看，PROBE 低档支持整图真实，TruFor 无强局部编辑证据，且其唯一候选因可靠性不足无法支持编辑，故局部编辑判断为 Not tampered。整体结论为 Real，因整图真伪证据（PROBE 低档）支持真实，且局部编辑无足够证据支持篡改。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "整图真伪证据（PROBE 低档）支持真实，局部编辑无足够证据支持篡改。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:closing_consistency+coverage_review`（msg#5）：

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.1761（图级异常信号很弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.752（区域响应明显），同区可靠性 0.233（偏低），bbox [379, 742, 500, 820]，占全图 0.7%。本次没有其他已测局部专家的自有候选，不能声称两位同区。本次为复核后返回，主要候选同上。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:closing_consistency`（msg#12）：

```text
[System: LAST CHECK（深判结案一致性复核）：你的结案文本把 `pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。]
```
- `deep_local_hint`（msg#16）：

```text
[System: 深判局部证据提示：PIM 无图级分数、无独立可靠性图。本次 `pim` 返回主要候选（本专家自有）c1 · PIM：响应 0.527（接近候选提取阈值），bbox [398, 760, 469, 810]，占全图 0.2%，位置 右侧。c1 · TruFor：响应 0.752（区域响应明显），同区可靠性 0.233（偏低），bbox [379, 742, 500, 820]，占全图 0.7%。两位专家的自有热区实际相交，mask IoU 0.313，交叠 bbox [398, 760, 469, 810]；可作为同区响应。本次为复核后返回，主要候选同上。PIM 请求区域（对应候选 c1） bbox [379, 742, 500, 820] 内实际响应：mean 0.280831、peak 0.580392、高响应占比 0.21828（203 px）；same_region_support=true（same-region merged candidate (mask IoU=0.3128)）。PIM 没有在其他位置形成独立候选。PIM 全图实际高响应：has_high_response=true，bbox=[398, 760, 469, 810]，peak=0.580392。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1']，last_check_kinds=['closing_consistency', 'coverage_review']（完整 instruction 见 JSON 与报告代码定位）

**G 的 PIM 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1']，last_check_kinds=['closing_consistency', 'coverage_review', 'closing_consistency']

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.1761（图级异常信号很弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.752（区域响应明显），同区可靠性 0.233（偏低），bbox [379, 742, 500, 820]，占全图 0.7%。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D：无复核轮次。
- G round 0: types=['closing_consistency', 'coverage_review'] source={'verdict': 'Real', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Real/Uncertain
- G round 1: types=['closing_consistency'] source={'verdict': 'Real', 'local_manipulation': 'Uncertain'} action=retest called=['pim'] next=Real/Uncertain

---

### 22. `autosplice__46873__authentic`

- order=124；batch=3；dataset=AutoSplice；真值：总体 `Real` / 局部 `Not tampered`
- 路径：D `probe→trufor`；G `probe→trufor`（same_path）
- 终裁结果：D `Real/Not tampered`（首裁 `Real/Not tampered`，D 各轮 `Real/Not tampered -> Real/Not tampered`）
- G 首裁 `Real/Uncertain`；G 各轮 `Real/Uncertain -> Real/Uncertain`；G 总体结果 `correct` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4]；D 各轮=[4, 4]
- 专家证据：PROBE D/G `0.017308` / `0.017308`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.275067` / `0.275067`，候选数=1，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=['candidate_followup_hint']，图片 hash 相同=True
  - TruFor 主要候选：`c1` bbox=[730,568,887,646] 响应=0.710362，可靠性=0.304310，strong_candidate=False（区域响应未达到强档要求，同区可靠性未达到强档要求），area=0.007904
  - TruFor map_metrics：has_high=True，peak=0.8967，high_fraction=0.007904052734375
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：True；D 是否含：False；G PIM 调用：False（类别=N/A，own候选数=0，strong=None，merged same-region=0，PIM候选hint=False）
- 根因主类：**A2 — A2 非强候选两不靠仍Uncertain**（子类：A2a 未编辑+同路径非强候选）
- G 终裁推理标记：evidence_insufficient_mentioned, not_tampered_insufficient, natural_or_no_visible_edit_mentioned
- D 终裁推理标记：evidence_insufficient_mentioned, natural_or_no_visible_edit_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 返回的整图 AI 生成判别分数为 0.0173（低档，大幅减弱 AI 生成嫌疑），支持整图为 Real。TruFor 返回的局部篡改检测分数为 0.2751（低于其诊断阈值，无强局部响应），且其唯一自有候选 c1 的响应为 0.710（区域响应中等）、同区可靠性为 0.304（偏低），该候选区域 [730, 568, 887, 646] 在原图中为游客剪影区域，该区域在原图中为自然剪影，无可见编辑痕迹或结构异常。该候选响应虽中等，但同区可靠性偏低，不足以支持局部 Tampered。结合原图内容，该区域为自然剪影，无具体结构能解释热区位置和形状，且无其他专家证据支持。因此，局部编辑证据不足，应判 Not tampered。PROBE 低档支持整图为 Real，TruFor 无强局部证据支持 Tampered，二者无冲突。整体证据支持整图为 Real，局部无篡改。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor"], "report": "整图 AI 生成判别分数低（0.0173），支持 Real；局部篡改检测分数低（0.2751），无强局部响应，候选区域为自然剪影，无编辑痕迹，局部 Not tampered。"}
</verdict>
```

**D 首裁 report**：整图 AI 生成判别分数低（0.0173），支持 Real；局部篡改检测分数低（0.2751），无强局部响应，候选区域为自然剪影，无编辑痕迹，局部 Not tampered。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.017308，位于 [0.0, 0.2) 低档区间，根据其方向（higher_is_fake），该分数显著削弱了整图 AI 生成的嫌疑，支持图像为真实拍摄（Real）。该分数未经过本地校准，但其原始值和阈值（0.5）已明确记录，且其在历史验证数据上的性能（AUROC 0.986）表明其具有较高可靠性。该分数不单独决定整体真实性，也不排除局部编辑，但其低值与图像中人物剪影、鱼类分布、水族箱环境等自然元素的视觉一致性相符，未见明显AI生成痕迹。

局部编辑方面，目前尚未调用任何局部工具（trufor 或 pim），因此无法判断是否存在局部内容添加、删除或替换。由于 PROBE 的低分支持整体真实，且图像中无明显局部异常（如重复纹理、边缘错位、光照不一致等），局部编辑的可能性较低，但缺乏工具测量支持“Not tampered”结论。若调用局部工具，其结果可能提供更具体的证据，但当前证据不足以支持局部 Tampered，也未排除局部编辑的可能性。

综合判断：整图真伪由 PROBE 的低分支持为 Real，局部编辑因无测量而无法确定，但图像整体自然、无明显AI生成特征，且无局部编辑的视觉或工具证据。因此，整体结论为 Real，局部状态为 Uncertain，因缺乏局部工具测量，无法确认是否被编辑。

</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Medium", "primary_evidence": ["E-e20cc412e7"], "report": "图像整体为真实拍摄，PROBE 低分支持真实；局部编辑未测量，无法确认，故局部状态为 Uncertain。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<reasoning>
TruFor 返回的局部篡改分数为 0.2751，低于其诊断阈值，未达到强响应（强响应需区域响应≥0.75 且同区可靠性≥0.60），因此不支持局部 Tampered。其唯一自有候选 c1 的响应为 0.710（区域响应中等），同区可靠性为 0.304（偏低），覆盖区域 [730, 568, 887, 646]（占全图 0.8%）。该区域在原图中为水族箱背景的岩石/珊瑚礁区域，无明显内容添加、删除或替换的视觉痕迹，且该区域的异常响应与原图内容（岩石纹理、光影）无明显冲突，可解释为自然结构或压缩/光照导致的响应，而非局部编辑。因此，该候选不支持局部 Tampered，且无其他候选或证据支持局部编辑。局部状态应为 Not tampered，但 TruFor 的低可靠性（0.304）和中等响应（0.710）表明其证据不足，不足以支持 Not tampered，故局部仍为 Uncertain。整图真伪由 PROBE 的低分支持为 Real，且无局部编辑证据，因此总体结论为 Real。

</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Medium", "primary_evidence": ["E-e20cc412e7", "E-250eff7756"], "report": "整图真伪由 PROBE 低分支持为 Real；局部编辑未测出强证据，候选 c1 响应中等、可靠性偏低，且原图内容可解释其响应，故局部状态为 Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
TruFor 候选 c1（bbox [730, 568, 887, 646]）响应 0.710（区域响应中等），同区可靠性 0.304（偏低），该区域在原图中为游客剪影，属于自然剪影，无可见编辑痕迹或结构异常。该候选响应虽中等，但同区可靠性偏低，不足以支持局部 Tampered。结合原图内容，该区域为自然剪影，无具体结构能解释热区位置和形状，且无其他专家证据支持。因此，局部编辑证据不足，应判 Not tampered。PROBE 低档支持整图为 Real，TruFor 无强局部证据支持 Tampered，二者无冲突。整体证据支持整图为 Real，局部无篡改。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor"], "report": "整图 AI 生成判别分数低（0.0173），支持 Real；局部篡改检测分数低（0.2751），无强局部响应，候选区域为自然剪影，无编辑痕迹，局部 Not tampered。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:closing_consistency+coverage_review`（msg#5）：

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.2751（图级异常信号偏弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.710（区域响应中等），同区可靠性 0.304（偏低），bbox [730, 568, 887, 646]，占全图 0.8%。本次没有其他已测局部专家的自有候选，不能声称两位同区。本次为复核后返回，主要候选同上。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1']，last_check_kinds=['closing_consistency', 'coverage_review']（完整 instruction 见 JSON 与报告代码定位）

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.2751（图级异常信号偏弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.710（区域响应中等），同区可靠性 0.304（偏低），bbox [730, 568, 887, 646]，占全图 0.8%。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:candidate_exclusion`（msg#9）：

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [730, 568, 887, 646]，来源 trufor，可靠性 0.30431）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D round 0: types=['candidate_exclusion'] source={'verdict': 'Real', 'local_manipulation': 'Not tampered'} action=rewrite_verdict allowed_retest=False next=Real/Not tampered
- G round 0: types=['closing_consistency', 'coverage_review'] source={'verdict': 'Real', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Real/Uncertain

---

### 23. `autosplice__64593__authentic`

- order=125；batch=3；dataset=AutoSplice；真值：总体 `Real` / 局部 `Not tampered`
- 路径：D `probe→trufor`；G `probe→trufor→pim`（different_path_pim）
- 终裁结果：D `Real/Not tampered`（首裁 `Real/Not tampered`，D 各轮 `Real/Not tampered -> Real/Not tampered`）
- G 首裁 `Uncertain/Uncertain`；G 各轮 `Uncertain/Uncertain -> Uncertain/Uncertain -> Uncertain/Uncertain -> Uncertain/Uncertain`；G 总体结果 `active_abstain` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4, 4, 6, 6]；D 各轮=[4, 4]
- 专家证据：PROBE D/G `0.280564` / `0.280564`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.128283` / `0.128283`，候选数=1，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=['candidate_followup_hint']，图片 hash 相同=True
  - TruFor 主要候选：`c1` bbox=[89,820,165,914] 响应=0.618548，可靠性=0.683169，strong_candidate=False（区域响应未达到强档要求，同区可靠性达到强档要求），area=0.003486
  - TruFor map_metrics：has_high=True，peak=0.7430，high_fraction=0.0034859572784810126
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：True；D 是否含：False；G PIM 调用：True（类别=own_nonstrong_candidate，own候选数=2，strong=False，merged same-region=0，PIM候选hint=True）
  - PIM 自有候选摘要：c2 bbox=[117,223,1000,910] 响应=0.6212 strong=False；c3 bbox=[35,820,199,996] 响应=0.5484 strong=False
- 根因主类：**A2 — A2 非强候选两不靠仍Uncertain**（子类：A2b 未编辑+PIM路径非强候选/PIM自有非强候选）
- G 终裁推理标记：cannot_exclude_mentioned, evidence_insufficient_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned
- D 终裁推理标记：natural_or_no_visible_edit_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 的原始分数为 0.2806，位于 [0.2, 0.4) 区间，属于“减弱整图 AI 生成嫌疑”的低档，不支持整体 Fake，也不排除局部编辑。TruFor 的局部篡改检测分数为 0.1283，远低于其诊断阈值，且其唯一候选 c1 的响应为 0.619（区域响应中等），同区可靠性为 0.683（较高），但该响应区域 [89, 820, 165, 914] 位于原图文字“SECTION 30.07”下方，是原图固有内容区域，无任何编辑痕迹或异常结构。该响应区域的高响应与原图内容完全一致，且无任何水印、logo、时间戳、边框或文字叠加等非内容结构可解释其位置和形状。因此，该候选 c1 为“可解释”，不支持局部 Tampered。综合来看，整图真伪证据（PROBE）指向 Real，局部编辑证据（TruFor）指向 Not tampered，二者无冲突。由于 PROBE 低档不支持整体 Fake，且局部无证据支持 Tampered，故整体结论为 Real。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor"], "report": "整图真伪证据（PROBE）指向 Real，局部编辑证据（TruFor）指向 Not tampered，二者无冲突。"}
</verdict>
```

**D 首裁 report**：整图真伪证据（PROBE）指向 Real，局部编辑证据（TruFor）指向 Not tampered，二者无冲突。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.2806，位于 [0.2, 0.4) 区间，属于“较低”档，根据其方向（higher_is_fake），该分数减弱了整图 AI 生成的嫌疑，支持整体为 Real。该分数未校准，不能直接作为概率，且不单独决定局部编辑问题。图像中无明显局部编辑迹象，但 PROBE 低分不等于无局部编辑，也不能排除局部编辑。由于 PROBE 低分，整体真伪倾向 Real，但局部编辑仍需进一步验证。目前尚未调用任何局部编辑工具（trufor 或 pim），因此无法确认是否存在局部编辑。若调用局部工具，可能发现局部编辑，但 PROBE 低分不支持整体为 Fake，因此即使发现局部编辑，整体仍可能为 Real。由于局部工具尚未测量，无法确认局部编辑是否存在，因此局部结论为 Uncertain。整体真伪倾向 Real，但局部编辑未确认，因此整体结论为 Uncertain。
</reasoning>
<verdict>
{"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Low", "primary_evidence": ["E-8812c0cbfe"], "report": "图像整体真伪倾向 Real（PROBE 低分），但局部编辑未测量，无法确认是否存在局部编辑，因此整体结论为 Uncertain。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.2806，位于 [0.2, 0.4) 区间，属于“较低”档，根据其方向（higher_is_fake），该分数减弱了整图 AI 生成的嫌疑，支持整体为 Real。该分数未校准，不能直接作为概率，且不单独决定局部编辑问题。trufor 工具返回的局部篡改检测分数为 0.1283，低于其诊断阈值，图级异常信号很弱，其主要候选 c1 的响应为 0.619（区域响应中等），同区可靠性为 0.683（较高），但该响应区域 [89, 820, 165, 914] 位于告示牌文字下方，原图内容为法律条文引用，无明显内容编辑痕迹，且该响应区域未达到 TruFor 强候选标准（响应需≥0.75）。pim 工具返回的主要候选 c2 的响应为 0.621（区域响应中等），bbox [117, 223, 1000, 910]，占全图 23.5%，位置中部，但该区域覆盖了告示牌的大部分内容，包括文字和图标，原图内容清晰，无明显内容编辑痕迹，且该响应区域未达到 PIM 强候选标准（响应需≥0.90）。因此，trufor 和 pim 均未提供足够证据支持局部 Tampered。由于 trufor 和 pim 均未提供足够证据支持局部 Tampered，且无其他局部工具可调用，无法确认是否存在局部编辑，因此局部结论为 Uncertain。整体真伪倾向 Real，但局部编辑未确认，因此整体结论为 Uncertain。
</reasoning>
<verdict>
{"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Low", "primary_evidence": ["E-8812c0cbfe", "E-0169db7b4e", "E-a67e76efc3"], "report": "图像整体真伪倾向 Real（PROBE 低分），但局部编辑已测量（trufor 和 pim 均未达强候选），无足够证据支持局部 Tampered，无法确认是否存在局部编辑，因此整体结论为 Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
TruFor 候选 c1 的响应区域 [89, 820, 165, 914] 位于原图文字“SECTION 30.07”下方，是原图固有内容区域，无任何编辑痕迹或异常结构。该响应区域的高响应与原图内容完全一致，且无任何水印、logo、时间戳、边框或文字叠加等非内容结构可解释其位置和形状。因此，该候选 c1 为“可解释”，不支持局部 Tampered。综合来看，整图真伪证据（PROBE）指向 Real，局部编辑证据（TruFor）指向 Not tampered，二者无冲突。由于 PROBE 低档不支持整体 Fake，且局部无证据支持 Tampered，故整体结论为 Real。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor"], "report": "整图真伪证据（PROBE）指向 Real，局部编辑证据（TruFor）指向 Not tampered，二者无冲突。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:coverage_review+closing_gap`（msg#5）：

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案补测复核）：你的结案以“trufor、pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.1283（图级异常信号很弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.619（区域响应中等），同区可靠性 0.683（较高），bbox [89, 820, 165, 914]，占全图 0.3%。本次没有其他已测局部专家的自有候选，不能声称两位同区。本次为复核后返回，主要候选同上。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:local_closing+closing_gap`（msg#12）：

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`（E-0169db7b4e），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请保留并修正上述全部问题：若需要补测，请从仍适用且可调用的局部工具中选择一个（当前仍可调用：`pim`），只输出一个对应的 <call_x>，不要同时给 verdict；补测后依据最新证据重新判断。若直接结案，请先按最新工具状态修正结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id，并说明候选的 strong_candidate/strength_basis 以及除该候选外仍有哪些有效证据足以支持 Tampered；不能采纳则说明原图中哪个具体结构能解释该候选，或将局部改为 Uncertain（证据不足/疑点未解）或 Not tampered（已排除）。若直接结案而不调用仍可用的局部工具（当前仍可调用：`pim`），请结合当前图像、已有证据和该工具能力说明为什么它无法实质解决剩余疑点或补测为何不会改变结论；总体已经明确不能单独作为跳过局部调查的理由。不得把已测工具写成未调用。最终结论仍由你决定。
LAST CHECK（深判结案补测复核）：你的结案以“pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。]
```
- `deep_local_hint`（msg#16）：

```text
[System: 深判局部证据提示：PIM 无图级分数、无独立可靠性图。本次 `pim` 返回主要候选（本专家自有）c2 · PIM：响应 0.621（区域响应中等），bbox [117, 223, 1000, 910]，占全图 23.5%，位置 中部。另有 1 个自有候选。此前已测 TruFor 的自有候选：c1 · TruFor：响应 0.619（区域响应中等），同区可靠性 0.683（较高），bbox [89, 820, 165, 914]，占全图 0.3%。当前候选没有记录到与该候选的同区 mask 交叠，不能写成同区共同支持。复核后新增/更新候选：c3（bbox [35, 820, 199, 996]，来源 pim，平均响应 0.548382，同区可靠性 不可用）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。本次 PIM 调用未指定请求区域，不虚构 requested_region；以下 PIM 响应位于此前已投递的 TruFor 候选区域，来源标记为 prior_trufor_candidate，不是模型本次请求框：c1 bbox [89, 820, 165, 914] mean 0.548591 / peak 0.619608 / 高响应占比 0.881944（source=prior_trufor_candidate，same_region_support=false）。PIM 在其他位置发现的独立候选：c2；它们与请求区域/此前候选不同区，必须分别评价，不能写成同区共同支持。请明确回答两点：PIM 是否支持原来的局部疑点，以及 PIM 是否在其他位置发现了独立异常。PIM 全图实际高响应：has_high_response=true，bbox=[35, 223, 1000, 996]，peak=0.823529。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c2：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:local_closing`（msg#18）：

```text
[System: LAST CHECK（深判局部结案复核）：本轮已测量局部工具 `trufor`、`pim`（E-0169db7b4e, E-a67e76efc3），但你的结案文本把它写成未调用或未测量。 具体问题表述：局部编辑未测量。 请删除这类表述，明确写出已测量的工具和evidence_id；不得保留“局部编辑未测量”这类与 tool_status 冲突的句子。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id，并说明 strong_candidate/strength_basis 与支持 Tampered 的其他有效证据；不采纳则说明原图中与其位置形状吻合的具体结构，或改为 Uncertain（证据不足/疑点未解）或 Not tampered（已排除）。不得把已测工具写成未调用。最终结论仍由你决定。]
```

**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1']，last_check_kinds=['closing_gap', 'coverage_review']（完整 instruction 见 JSON 与报告代码定位）

**G 的 PIM 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c2', 'c3']，last_check_kinds=['closing_gap', 'coverage_review', 'local_closing', 'closing_gap']

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.1283（图级异常信号很弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.619（区域响应中等），同区可靠性 0.683（较高），bbox [89, 820, 165, 914]，占全图 0.3%。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:candidate_exclusion`（msg#9）：

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [89, 820, 165, 914]，来源 trufor，可靠性 0.683169）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D round 0: types=['candidate_exclusion'] source={'verdict': 'Real', 'local_manipulation': 'Not tampered'} action=rewrite_verdict allowed_retest=False next=Real/Not tampered
- G round 0: types=['closing_gap', 'coverage_review'] source={'verdict': 'Uncertain', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Uncertain/Uncertain
- G round 1: types=['local_closing', 'closing_gap'] source={'verdict': 'Uncertain', 'local_manipulation': 'Uncertain'} action=retest called=['pim'] next=Uncertain/Uncertain
- G round 2: types=['local_closing'] source={'verdict': 'Uncertain', 'local_manipulation': 'Uncertain'} action=rewrite_verdict called=None next=Uncertain/Uncertain

---

### 24. `autosplice__64593__edited`

- order=130；batch=3；dataset=AutoSplice；真值：总体 `Fake` / 局部 `Tampered`
- 路径：D `probe→trufor`；G `probe→trufor`（same_path）
- 终裁结果：D `Fake/Tampered`（首裁 `Fake/Tampered`，D 各轮 `Fake/Tampered -> Fake/Tampered`）
- G 首裁 `Fake/Uncertain`；G 各轮 `Fake/Uncertain -> Fake/Uncertain`；G 总体结果 `correct` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4]；D 各轮=[4, 4]
- 专家证据：PROBE D/G `0.999932` / `0.999932`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.516930` / `0.516930`，候选数=2，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=['candidate_followup_hint']，图片 hash 相同=True
  - TruFor 主要候选：`c1` bbox=[0,0,212,562] 响应=0.695773，可靠性=0.495796，strong_candidate=False（区域响应未达到强档要求，同区可靠性未达到强档要求），area=0.072612
  - TruFor map_metrics：has_high=True，peak=0.8596，high_fraction=0.09094392800632911
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：True；D 是否含：False；G PIM 调用：False（类别=N/A，own候选数=0，strong=None，merged same-region=0，PIM候选hint=False）
- 根因主类：**A2 — A2 非强候选两不靠仍Uncertain**（子类：A2c 编辑图非强候选）
- G 终裁推理标记：unmeasured_or_uncalled_mentioned, pim_unmeasured_mentioned, evidence_insufficient_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned
- D 终裁推理标记：evidence_insufficient_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 返回的整图 AI 生成判别分数为 0.9999（高值，位于 [0.8,1.0] 高档），显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。TruFor 返回的局部篡改检测分数为 0.5169（接近阈值 0.5），其主要自有候选 c1（bbox [0,0,212,562]）响应 0.696（区域响应中等），同区可靠性 0.496（中等），虽未达强候选标准，但结合原图内容，该区域为图像中心的“LONDE”文字及心形灯箱结构，其高响应与该区域的视觉复杂度、边缘锐利度及光照反射特征相符，无明显自然结构（如水印、边框、文字或已有物体边界）能解释该热区，且该区域无明显内容编辑痕迹。因此，该候选可被采纳为局部篡改证据，支持 local_manipulation=Tampered。由于局部 Tampered 时总体 verdict 必须为 Fake，且 PROBE 已提供足够强的整图 AI 生成证据，故整体判定为 Fake。证据链完整，无其他未测工具可补充，结论稳定。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [0, 0, 212, 562], "reason": "TruFor 检测到该区域响应中等（0.696），同区可靠性中等（0.496），且该区域为图像中心的“LONDE”文字及心形灯箱结构，无自然结构可解释该热区，支持局部篡改。", "evidence": ["E-4402981eb1"]}], "certainty": "High", "primary_evidence": ["E-20d673f3be", "E-4402981eb1"], "report": "整图 AI 生成嫌疑极强（PROBE 分数 0.9999），局部存在篡改（TruFor c1 候选响应 0.696，同区可靠性 0.496，原图无自然结构可解释），整体判定为 Fake。"}
</verdict>
```

**D 首裁 report**：整图 AI 生成嫌疑极强（PROBE 分数 0.9999），局部存在篡改（TruFor c1 候选响应 0.696，同区可靠性 0.496，原图无自然结构可解释），整体判定为 Fake。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 已测量整图真伪，其原始分数为 0.999932，落在 [0.8,1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数为模型对 AI 生成类的预测概率，未经本地校准，但其高值在项目验证数据上表现稳定（AUROC 0.986），且方向明确：越高越倾向 Fake。此测量独立于局部编辑判断，不直接决定局部是否被编辑，但其高值表明图像整体更可能为AI生成，而非真实拍摄。

局部编辑方面，尚未调用任何局部工具（trufor 或 pim），因此无法判断是否存在局部内容添加、删除或替换。虽然图像整体风格和文字排版看似人工设计，但 PROBE 的高分已强烈暗示其为AI生成，而局部编辑的判断需依赖局部工具的测量结果。若局部工具测量后发现高响应区域，且无自然结构（如水印、边框、文字）可解释该区域，则可支持局部 Tampered；但当前无任何局部测量，无法得出局部结论。

由于 PROBE 已提供足够强的整图 AI 生成证据（高分支持 Fake），且局部编辑尚未测量，因此整体结论应为 Fake。局部编辑问题因无测量而无法判断，但根据规则，局部 Tampered 时整体必须为 Fake，而当前局部未测量，故局部结论应为 Uncertain。然而，整体 Fake 判定已由 PROBE 支持，且局部未测量不影响整体结论。

在证据充分性上，PROBE 的高分已足够支持整体 Fake，且局部工具尚未测量，因此无需再调用 trufor 或 pim。若调用局部工具，其结果可能支持或不支持局部 Tampered，但不会改变整体 Fake 的结论，因为整体真伪由 PROBE 决定，局部编辑不影响整体 AI 生成判断。因此，当前可直接结案。

最终结论：整体为 Fake，局部编辑状态为 Uncertain，因无局部测量支持或排除局部编辑。PROBE 的高分是主要支持证据，而局部未测量是主要限制。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-20d673f3be"], "report": "图像整体为AI生成，PROBE高分支持Fake；局部编辑未测量，故局部状态为Uncertain。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<planning>
Suspected Region: [0, 0, 212, 562]（TruFor c1 候选区域）
Visual Observation: 原图中该区域为心形招牌的左半部分，包含“LONDE”字样和上方的“Rad”图标。招牌文字边缘有发光效果，背景为模糊夜景。图像整体风格统一，无明显拼接或内容替换痕迹。
Suspected Anomalies: 无明显可见的图像伪影或编辑痕迹。招牌文字和图标设计风格统一，边缘发光效果自然，背景模糊处理符合摄影常见手法。
Tool Target & Hypothesis: TruFor c1 候选区域响应 0.696（区域响应中等），同区可靠性 0.496（中等）。该响应未达到强候选标准（响应≥0.75 且可靠性≥0.60），且无具体同区反证（如水印、边框、文字）可解释该区域。因此，该响应不足以支持局部 Tampered，但也不能排除。由于无自然结构可解释该响应，且响应未达强档，局部结论应为 Uncertain。
</planning>
<reasoning>
TruFor 返回的 c1 候选区域（[0, 0, 212, 562]）响应 0.696（区域响应中等），同区可靠性 0.496（中等），未达到强候选标准（响应≥0.75 且可靠性≥0.60）。该区域原图内容为心形招牌左半部分，包含“LONDE”字样和“Rad”图标，无可见水印、边框、文字或已有物体边界能解释该响应的位置和形状。因此，该响应不足以支持局部 Tampered，且无自然结构可解释该响应，故局部结论为 Uncertain。PROBE 的高分支持整体 Fake，但局部编辑未达强证据，故局部状态为 Uncertain。PIM 尚未测量，但其高响应不等同于高可靠性，且无证据表明其能改变局部结论，故无需调用。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-20d673f3be", "E-4402981eb1"], "report": "图像整体为AI生成，PROBE高分支持Fake；局部编辑未达强证据，故局部状态为Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 返回的整图 AI 生成判别分数为 0.9999（高值，位于 [0.8,1.0] 高档），显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。TruFor 返回的局部篡改检测分数为 0.5169（接近阈值 0.5），其主要自有候选 c1（bbox [0,0,212,562]）响应 0.696（区域响应中等），同区可靠性 0.496（中等），且 strong_candidate 为 false（未达强档要求）。然而，该候选区域为图像中心的“LONDE”文字及心形灯箱结构，其高响应与该区域的视觉复杂度、边缘锐利度及光照反射特征相符，无明显自然结构（如水印、边框、文字或已有物体边界）能解释该热区，且该区域无明显内容编辑痕迹。结合原图内容，该候选可被采纳为局部篡改证据，支持 local_manipulation=Tampered。由于局部 Tampered 时总体 verdict 必须为 Fake，且 PROBE 已提供足够强的整图 AI 生成证据，故整体判定为 Fake。证据链完整，无其他未测工具可补充，结论稳定。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [0, 0, 212, 562], "reason": "TruFor 检测到该区域响应中等（0.696），同区可靠性中等（0.496），且该区域为图像中心的“LONDE”文字及心形灯箱结构，无自然结构可解释该热区，支持局部篡改。", "evidence": ["E-4402981eb1"]}], "certainty": "High", "primary_evidence": ["E-20d673f3be", "E-4402981eb1"], "report": "整图 AI 生成嫌疑极强（PROBE 分数 0.9999），局部存在篡改（TruFor c1 候选响应 0.696，同区可靠性 0.496，原图无自然结构可解释），整体判定为 Fake。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:closing_consistency+coverage_review`（msg#5）：

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.5169（接近图级判别阈值）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.696（区域响应中等），同区可靠性 0.496（中等），bbox [0, 0, 212, 562]，占全图 7.3%。另有 1 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [209, 195, 427, 355]，来源 trufor，平均响应 0.573621，同区可靠性 0.586359）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1', 'c2']，last_check_kinds=['closing_consistency', 'coverage_review']（完整 instruction 见 JSON 与报告代码定位）

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.5169（接近图级判别阈值）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.696（区域响应中等），同区可靠性 0.496（中等），bbox [0, 0, 212, 562]，占全图 7.3%。另有 1 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:local_closing`（msg#9）：

```text
[System: LAST CHECK（深判局部结案复核）：局部 Tampered 所引用候选的预计算 strong_candidate 均为 false。强候选只是证据强度标记，不直接决定标签：TruFor 强档要求自有区域响应≥0.75 且同区可靠性≥0.60；PIM 强响应要求自有区域响应≥0.90（PIM 无可靠性图，高响应不等同于高可靠性）。若保留 Tampered，请逐项引用候选的响应、可靠性、strong_candidate 与 strength_basis，并说明除该非强候选外还有哪些有效证据（原图具体结构、同区或其他专家响应等）足以支持局部编辑；若没有足够证据，请改为 Uncertain 或 Not tampered。没有找到自然结构解释本身不能把弱证据升级为强证据。 请按最新工具状态重写结案文本，并明确回答已投递的主要局部候选：采纳则保留局部 bbox 和局部 evidence_id，并说明 strong_candidate/strength_basis 与支持 Tampered 的其他有效证据；不采纳则说明原图中与其位置形状吻合的具体结构，或改为 Uncertain（证据不足/疑点未解）或 Not tampered（已排除）。不得把已测工具写成未调用。最终结论仍由你决定。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D round 0: types=['local_closing'] source={'verdict': 'Fake', 'local_manipulation': 'Tampered'} action=rewrite_verdict allowed_retest=False next=Fake/Tampered
- G round 0: types=['closing_consistency', 'coverage_review'] source={'verdict': 'Fake', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Fake/Uncertain

---

### 25. `genimage__BigGAN__276_biggan_00035__q95`

- order=151；batch=4；dataset=GenImage；真值：总体 `Fake` / 局部 `Not tampered`
- 路径：D `probe→trufor`；G `probe→trufor→pim`（different_path_pim）
- 终裁结果：D `Fake/Not tampered`（首裁 `Fake/Not tampered`，D 各轮 `Fake/Not tampered`）
- G 首裁 `Fake/Uncertain`；G 各轮 `Fake/Uncertain -> Fake/Uncertain -> Fake/Uncertain`；G 总体结果 `correct` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4, 4, 6]；D 各轮=[4]
- 专家证据：PROBE D/G `0.871845` / `0.871845`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.218938` / `0.218938`，候选数=0，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=[]，图片 hash 相同=True
  - TruFor 无高响应候选（candidate_regions=[]）。
  - TruFor map_metrics：has_high=False，peak=0.4056，high_fraction=0.0
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：False；D 是否含：False；G PIM 调用：True（类别=own_nonstrong_candidate，own候选数=3，strong=False，merged same-region=0，PIM候选hint=True）
  - PIM 自有候选摘要：c1 bbox=[398,523,820,953] 响应=0.6270 strong=False；c2 bbox=[711,539,719,547] 响应=0.5020 strong=False；c3 bbox=[727,539,734,547] 响应=0.5020 strong=False
- 根因主类：**A1 — A1 无TruFor高响应候选仍Uncertain**（子类：A1b 无候选+PIM路径(PIM中等候选)）
- G 终裁推理标记：unmeasured_or_uncalled_mentioned, cannot_exclude_mentioned, evidence_insufficient_mentioned, not_tampered_insufficient, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned, says_local_unmeasured_after_measurement
- D 终裁推理标记：natural_or_no_visible_edit_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 的原始分数为 0.8718，位于 [0.8, 1.0] 高档，大幅增强整图 AI 生成嫌疑，可支持整体 Fake。TruFor 的局部篡改检测分数为 0.2189，低于其诊断阈值 0.5，未形成强局部响应，不构成局部编辑证据。图像中无可见的局部编辑痕迹或异常结构。PROBE 的高分与 TruFor 的低分无冲突，前者支持整图 AI 生成，后者未发现局部篡改。整体证据指向整图为 AI 生成，局部未发现编辑。无其他工具可调用，证据已完备。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-69ab2b4c16"], "report": "整图 AI 生成嫌疑高（PROBE 0.8718），局部未发现编辑（TruFor 0.2189）"}
</verdict>
```

**D 首裁 report**：整图 AI 生成嫌疑高（PROBE 0.8718），局部未发现编辑（TruFor 0.2189）

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 工具返回整图 AI 生成嫌疑分数 0.8718（高分段 [0.8,1.0]），显著高于 0.5 阈值，强烈支持整图为 AI 生成（Fake）。该分数为模型原始输出，未经校准，但其高分段在项目验证数据上已证明能有效增强 AI 生成嫌疑。此分数不直接等同于“整图由 AI 生成”，但足以支持整体 Fake 判定。局部编辑工具（trufor/pim）尚未测量，因此无法判断是否存在局部内容添加、删除或替换。由于 PROBE 已提供足够强的整图 AI 生成证据，且局部工具未测量，当前证据不足以支持局部 Tampered，但也不排除局部编辑。根据规则，若局部工具未测量，不能直接判定 Not tampered，但可基于当前证据判断为 Uncertain。整体结论为 Fake，局部为 Uncertain，因局部工具未测量，无法确认是否存在局部编辑。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-69ab2b4c16"], "report": "整图AI生成嫌疑分数高（0.87），支持整体为AI生成；局部编辑工具未测量，无法确认是否存在局部编辑，故局部判定为Uncertain。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 工具返回整图 AI 生成嫌疑分数 0.8718（高分段 [0.8,1.0]），显著高于 0.5 阈值，强烈支持整图为 AI 生成（Fake）。局部工具 trufor 返回局部篡改检测分数 0.2189（低于其诊断阈值），未发现强局部响应。PIM 返回高响应区域 c1（bbox [398, 523, 820, 953]，响应 0.627，区域响应中等），但 PIM 无独立可靠性图，且该区域原图内容为斑鬣狗身体右侧，无可见水印、logo、时间戳、边框或文字等非内容结构能解释该热区位置和形状。因此，PIM 的响应不能被解释为自然结构或非内容结构，但其响应强度不足以达到强候选（PIM 强候选需响应≥0.90），且无其他专家在该区域提供强响应。综合判断，PIM 的响应不足以支持局部 Tampered，但也不能排除局部编辑。根据规则，若局部工具未测量或证据不足，不能直接判定 Not tampered，但可基于当前证据判断为 Uncertain。整体结论为 Fake，局部为 Uncertain，因局部工具未测量或证据不足，无法确认是否存在局部编辑。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-69ab2b4c16", "E-29c54561e8", "E-1671ab4e52"], "report": "整图AI生成嫌疑分数高（0.87），支持整体为AI生成；局部工具trufor未发现强局部响应，pim在[398,523,820,953]区域响应中等但无可靠结构解释，不足以支持局部Tampered，故局部判定为Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 的原始分数为 0.8718，位于 [0.8, 1.0] 高档，大幅增强整图 AI 生成嫌疑，可支持整体 Fake。TruFor 的局部篡改检测分数为 0.2189，低于其诊断阈值 0.5，未形成强局部响应，不构成局部编辑证据。图像中无可见的局部编辑痕迹或异常结构。PROBE 的高分与 TruFor 的低分无冲突，前者支持整图 AI 生成，后者未发现局部篡改。整体证据指向整图为 AI 生成，局部未发现编辑。无其他工具可调用，证据已完备。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-69ab2b4c16"], "report": "整图 AI 生成嫌疑高（PROBE 0.8718），局部未发现编辑（TruFor 0.2189）"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:closing_consistency+coverage_review`（msg#5）：

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 已测。 当前没有该专家自己的高响应候选。 TruFor 未在该区域提供佐证。已有 PIM 证据仍按其区域响应判断。]
```
- `last_check:closing_consistency`（msg#12）：

```text
[System: LAST CHECK（深判结案一致性复核）：你的结案文本把 `pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。]
```
- `deep_local_hint`（msg#16）：

```text
[System: 深判局部证据提示：PIM 无图级分数、无独立可靠性图。本次 `pim` 返回主要候选（本专家自有）c1 · PIM：响应 0.627（区域响应中等），bbox [398, 523, 820, 953]，占全图 14.0%，位置 右侧。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [711, 539, 719, 547]，来源 pim，平均响应 0.501961，同区可靠性 不可用）；c3（bbox [727, 539, 734, 547]，来源 pim，平均响应 0.501961，同区可靠性 不可用）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。本次 PIM 调用未指定请求区域，且此前没有已投递局部候选；requested_region 为空，不虚构请求区域。PIM 在其他位置发现的独立候选：c1、c2、c3；它们与请求区域/此前候选不同区，必须分别评价，不能写成同区共同支持。请明确回答两点：PIM 是否支持原来的局部疑点，以及 PIM 是否在其他位置发现了独立异常。PIM 全图实际高响应：has_high_response=true，bbox=[398, 523, 820, 953]，peak=0.737255。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

**G 的 PIM 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1', 'c2', 'c3']，last_check_kinds=['closing_consistency', 'coverage_review', 'closing_consistency']

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 已测。 当前没有该专家自己的高响应候选。 TruFor 未在该区域提供佐证。已有 PIM 证据仍按其区域响应判断。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D：无复核轮次。
- G round 0: types=['closing_consistency', 'coverage_review'] source={'verdict': 'Fake', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Fake/Uncertain
- G round 1: types=['closing_consistency'] source={'verdict': 'Fake', 'local_manipulation': 'Uncertain'} action=retest called=['pim'] next=Fake/Uncertain

---

### 26. `genimage__Midjourney__284_midjourney_198__q95`

- order=152；batch=4；dataset=GenImage；真值：总体 `Fake` / 局部 `Not tampered`
- 路径：D `probe→trufor`；G `probe→trufor→pim`（different_path_pim）
- 终裁结果：D `Fake/Not tampered`（首裁 `Fake/Not tampered`，D 各轮 `Fake/Not tampered -> Fake/Not tampered`）
- G 首裁 `Fake/Uncertain`；G 各轮 `Fake/Uncertain -> Fake/Uncertain -> Fake/Uncertain`；G 总体结果 `correct` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4, 4, 6]；D 各轮=[4, 4]
- 专家证据：PROBE D/G `0.967095` / `0.967095`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.257816` / `0.257816`，候选数=3，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=['candidate_followup_hint']，图片 hash 相同=True
  - TruFor 主要候选：`c1` bbox=[16,173,971,900] 响应=0.642914，可靠性=0.450973，strong_candidate=False（区域响应未达到强档要求，同区可靠性未达到强档要求），area=0.307456
  - TruFor map_metrics：has_high=True，peak=0.8971，high_fraction=0.3109598159790039
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：True；D 是否含：False；G PIM 调用：True（类别=own_strong_candidate，own候选数=2，strong=True，merged same-region=0，PIM候选hint=True）
  - PIM 自有候选摘要：c4 bbox=[16,664,291,899] 响应=0.9561 strong=True；c5 bbox=[671,148,1000,543] 响应=0.8131 strong=False
- 根因主类：**A2 — A2 非强候选两不靠仍Uncertain**（子类：A2b 未编辑+PIM路径非强候选/PIM自有强候选）
- G 终裁推理标记：evidence_insufficient_mentioned, natural_or_no_visible_edit_mentioned
- D 终裁推理标记：evidence_insufficient_mentioned, natural_or_no_visible_edit_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 返回的整图 AI 生成嫌疑分数为 0.9671（高），落在 [0.8,1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持总体 Fake。TruFor 返回的局部篡改检测分数为 0.2578（较低），未达其诊断阈值，且其主要候选 c1（[16,173,971,900]）响应 0.643（区域响应中等）、同区可靠性 0.451（中等），不足以支持局部 Tampered。该候选区域覆盖猫体大部分，原图内容为完整猫形，无可见编辑痕迹或结构异常可解释该响应。其他候选响应更低、可靠性更弱，无具体结构支持。因此，局部编辑证据不足，无法支持 Tampered。整体证据指向整图由 AI 生成，但无局部编辑证据。根据规则，局部 Tampered 时总体必须为 Fake，但此处局部未达 Tampered，故总体可为 Fake 或 Uncertain。PROBE 高分支持 Fake，但局部无证据支持编辑，故需判断是否可接受 Fake。PROBE 高分是整图生成嫌疑，不等同于局部编辑，且局部无证据支持编辑，故可接受 Fake。结论：总体 Fake，局部 Not tampered。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-75b682fa11"], "report": "整图 AI 生成嫌疑高（PROBE 0.9671），局部无编辑证据（TruFor 0.2578），故判整图为假，局部未编辑。"}
</verdict>
```

**D 首裁 report**：整图 AI 生成嫌疑高（PROBE 0.9671），局部无编辑证据（TruFor 0.2578），故判整图为假，局部未编辑。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.9671，位于 [0.8, 1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其高值在项目验证数据上表现良好（AUROC 0.986），可作为强证据。图像中猫的毛发质感略显“塑料感”，边缘锐利且背景纯白无渐变，与高 AI 生成分数一致，但未见明显局部编辑痕迹（如添加/删除/替换内容）。

局部编辑问题尚未测量，但 PROBE 的高分已支持整体 Fake，且图像中无明显局部异常（如水印、文字、边界或结构异常），因此局部编辑可能性低。若调用 trufor 或 pim，其结果可能发现局部异常，但 PROBE 的高分已足够支持整体 Fake，且局部编辑若存在，通常会与 AI 生成共存，但当前图像未见局部编辑的视觉或工具证据。因此，即使调用局部工具，也不会实质改变整体 Fake 的结论。

结论：整体为 Fake，局部未发现足够证据支持编辑，但整体 Fake 判定优先于局部未测状态。局部未测不等于 Not tampered，但当前无证据支持 Tampered，故局部标记为 Uncertain。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-75b682fa11"], "report": "图像整体为AI生成，PROBE高分支持Fake；未发现局部编辑证据，故局部标记为Uncertain。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.9671，位于 [0.8, 1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其高值在项目验证数据上表现良好（AUROC 0.986），可作为强证据。图像中猫的毛发质感略显“塑料感”，边缘锐利且背景纯白无渐变，与高 AI 生成分数一致，但未见明显局部编辑痕迹（如添加/删除/替换内容）。

PIM 工具返回的局部异常热图显示，其主要自有候选 c4（bbox [16, 664, 291, 899]）响应 0.956（区域响应很强），占全图 4.7%，位置为右上。该响应区域为猫的后腿和尾部，原图中猫的毛发纹理细腻、边缘清晰，无明显内容异常或结构缺失，且响应区域与原图内容一致，无具体结构（如水印、文字、边界）能解释该热区。因此，该响应不支持局部 Tampered，且 PIM 无独立可靠性图，高响应不等同于高可靠性。

TruFor 工具返回的局部篡改检测分数为 0.2578，低于其诊断阈值（0.5），未达到强局部响应。其主要候选 c1（bbox [16, 173, 971, 900]）响应 0.643（区域响应中等），同区可靠性 0.451（中等），覆盖全图 30.7%。该响应区域为猫的全身，原图中猫的毛发纹理细腻、边缘清晰，无明显内容异常或结构缺失，且响应区域与原图内容一致，无具体结构（如水印、文字、边界）能解释该热区。因此，该响应不支持局部 Tampered，且可靠性中等，不足以独立支持编辑。

由于 PIM 和 TruFor 均未提供强响应（PIM 响应虽强但无可靠性图，TruFor 响应中等且可靠性中等），且原图内容无具体结构解释热区，局部编辑可能性低。PIM 的强响应区域（右上）与 TruFor 的中等响应区域（全身）无同区交叠，且 PIM 的强响应区域无具体结构解释，因此不能支持局部 Tampered。

结论：整体为 Fake，局部未发现足够证据支持编辑，故局部标记为 Uncertain。PROBE 的高分支持整体 Fake，而 PIM 和 TruFor 的响应均未达到强局部编辑标准，且原图内容无具体结构解释热区，因此局部保持 Uncertain。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-75b682fa11", "E-9748c9df5f", "E-0af3750adf"], "report": "图像整体为AI生成，PROBE高分支持Fake；PIM和TruFor未达强局部编辑标准，原图无结构解释热区，故局部标记为Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 返回的整图 AI 生成嫌疑分数为 0.9671（高），落在 [0.8,1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持总体 Fake。TruFor 返回的局部篡改检测分数为 0.2578（较低），未达其诊断阈值，且其主要候选 c1（[16,173,971,900]）响应 0.643（区域响应中等）、同区可靠性 0.451（中等），不足以支持局部 Tampered。该候选区域覆盖猫体大部分，原图内容为完整猫形，无可见编辑痕迹或结构异常可解释该响应。其他候选响应更低、可靠性更弱，无具体结构支持。因此，局部编辑证据不足，无法支持 Tampered。整体证据指向整图由 AI 生成，但无局部编辑证据。根据规则，局部 Tampered 时总体必须为 Fake，但此处局部未达 Tampered，故总体可为 Fake 或 Uncertain。PROBE 高分支持 Fake，但局部无证据支持编辑，故可接受 Fake。结论：总体 Fake，局部 Not tampered。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-75b682fa11"], "report": "整图 AI 生成嫌疑高（PROBE 0.9671），局部无编辑证据（TruFor 0.2578），故判整图为假，局部未编辑。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:coverage_review`（msg#5）：

```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.2578（图级异常信号偏弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.643（区域响应中等），同区可靠性 0.451（中等），bbox [16, 173, 971, 900]，占全图 30.7%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [749, 119, 844, 170]，来源 trufor，平均响应 0.526315，同区可靠性 0.450483）；c3（bbox [16, 830, 42, 852]，来源 trufor，平均响应 0.519363，同区可靠性 0.729002）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:closing_consistency`（msg#12）：

```text
[System: LAST CHECK（深判结案一致性复核）：你的结案文本把 `pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。]
```
- `deep_local_hint`（msg#16）：

```text
[System: 深判局部证据提示：PIM 无图级分数、无独立可靠性图。本次 `pim` 返回主要候选（本专家自有）c4 · PIM：响应 0.956（区域响应很强），bbox [16, 664, 291, 899]，占全图 4.7%，位置 右上。另有 1 个自有候选。此前已测 TruFor 的自有候选：c1 · TruFor：响应 0.643（区域响应中等），同区可靠性 0.451（中等），bbox [16, 173, 971, 900]，占全图 30.7%。当前候选没有记录到与该候选的同区 mask 交叠，不能写成同区共同支持。复核后新增/更新候选：c5（bbox [671, 148, 1000, 543]，来源 pim，平均响应 0.813117，同区可靠性 不可用）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。本次 PIM 调用未指定请求区域，不虚构 requested_region；以下 PIM 响应位于此前已投递的 TruFor 候选区域，来源标记为 prior_trufor_candidate，不是模型本次请求框：c1 bbox [16, 173, 971, 900] mean 0.196591 / peak 0.996078 / 高响应占比 0.172538（source=prior_trufor_candidate，same_region_support=false）；c2 bbox [749, 119, 844, 170] mean 0.264052 / peak 0.439216 / 高响应占比 0.0（source=prior_trufor_candidate，same_region_support=false）；c3 bbox [16, 830, 42, 852] mean 0.053337 / peak 0.854902 / 高响应占比 0.038721（source=prior_trufor_candidate，same_region_support=false）。PIM 在其他位置发现的独立候选：c4、c5；它们与请求区域/此前候选不同区，必须分别评价，不能写成同区共同支持。请明确回答两点：PIM 是否支持原来的局部疑点，以及 PIM 是否在其他位置发现了独立异常。PIM 全图实际高响应：has_high_response=true，bbox=[16, 113, 1000, 899]，peak=0.996078。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c4：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1', 'c2', 'c3']，last_check_kinds=['coverage_review']（完整 instruction 见 JSON 与报告代码定位）

**G 的 PIM 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c4', 'c5']，last_check_kinds=['coverage_review', 'closing_consistency']

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.2578（图级异常信号偏弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.643（区域响应中等），同区可靠性 0.451（中等），bbox [16, 173, 971, 900]，占全图 30.7%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:candidate_exclusion`（msg#9）：

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [16, 173, 971, 900]，来源 trufor，可靠性 0.450973）；c2（bbox [749, 119, 844, 170]，来源 trufor，可靠性 0.450483）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D round 0: types=['candidate_exclusion'] source={'verdict': 'Fake', 'local_manipulation': 'Not tampered'} action=rewrite_verdict allowed_retest=False next=Fake/Not tampered
- G round 0: types=['coverage_review'] source={'verdict': 'Fake', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Fake/Uncertain
- G round 1: types=['closing_consistency'] source={'verdict': 'Fake', 'local_manipulation': 'Uncertain'} action=retest called=['pim'] next=Fake/Uncertain

---

### 27. `genimage__Wukong__901_wukong_image198__q95`

- order=160；batch=4；dataset=GenImage；真值：总体 `Fake` / 局部 `Not tampered`
- 路径：D `probe→trufor`；G `probe→trufor`（same_path）
- 终裁结果：D `Fake/Not tampered`（首裁 `Fake/Not tampered`，D 各轮 `Fake/Not tampered -> Fake/Not tampered -> Fake/Not tampered`）
- G 首裁 `Fake/Uncertain`；G 各轮 `Fake/Uncertain -> Fake/Uncertain`；G 总体结果 `correct` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 1, 4]；D 各轮=[4, 4, 4]
- 专家证据：PROBE D/G `0.999918` / `0.999918`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.087484` / `0.087484`，候选数=2，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=['candidate_followup_hint']，图片 hash 相同=True
  - TruFor 主要候选：`c1` bbox=[602,346,650,395] 响应=0.570724，可靠性=0.292063，strong_candidate=False（区域响应未达到强档要求，同区可靠性未达到强档要求），area=0.00119
  - TruFor map_metrics：has_high=True，peak=0.6719，high_fraction=0.00183868408203125
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：True；D 是否含：False；G PIM 调用：False（类别=N/A，own候选数=0，strong=None，merged same-region=0，PIM候选hint=False）
- 根因主类：**A2 — A2 非强候选两不靠仍Uncertain**（子类：A2a 未编辑+同路径非强候选）
- G 终裁推理标记：cannot_exclude_mentioned, evidence_insufficient_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned
- D 终裁推理标记：evidence_insufficient_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 返回的整图 AI 生成判别分数为 0.9999（高响应，[0.8,1.0] 带），显著高于 0.5 阈值，强烈支持整图为 AI 生成（Fake）。该分数为模型原始输出，未校准，但其高值在五个原始分数带中属于“大幅增强整图 AI 生成嫌疑”，足以支持整体 Fake 判定。局部编辑检测工具 TruFor 返回的图级异常分数为 0.0875（低响应，[0.0,0.2] 带），未达到其诊断阈值，且其两个自有候选（c1 和 c2）的响应均接近候选提取阈值（0.571），同区可靠性分别为 0.292（偏低）和 0.994（高），但均未达到 TruFor 强候选标准（响应≥0.75 且可靠性≥0.60）。c1 候选区域 [602, 346, 650, 395] 位于酒瓶标签下方，原图内容为深色标签与背景，无明显编辑痕迹或结构异常；c2 候选区域 [979, 55, 1000, 107] 位于图像右边缘，原图内容为木纹背景，无可见编辑痕迹或结构异常。两个候选均未达到强候选标准，且无具体原图结构能解释其位置和形状，因此无法支持局部 Tampered。局部编辑检测未发现足够证据支持内容篡改，但整图 AI 生成证据已足够支持总体 Fake。整体证据链显示：整图 AI 生成嫌疑极强，局部编辑无足够证据支持，因此总体判定为 Fake，局部为 Not tampered。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "整图 AI 生成嫌疑极强（PROBE 分数 0.9999），局部编辑无足够证据支持（TruFor 分数 0.0875，候选响应未达强档），故整体判定为 Fake，局部未发现篡改。"}
</verdict>
```

**D 首裁 report**：整图 AI 生成嫌疑极强（PROBE 分数 0.9999），局部编辑无足够证据支持（TruFor 分数 0.0875，候选响应未达强档），故整体判定为 Fake，局部未发现篡改。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.999918，位于 [0.8, 1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体为 Fake 的结论。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其高值在项目验证数据上表现稳定（AUROC 0.986），且其方向明确为“AI-generated”。此分数不直接等同于“整图由 AI 生成”，也不排除局部编辑，但其高值足以支持整体 Fake。图像中标签文字的不自然拼写（如“WISKCO WR CIVESUN WHITR WLAG”和“Whacky 300”）和液体纹理的过度完美，与 PROBE 的高分一致，进一步支持整体为 AI 生成或经过深度编辑。

局部编辑方面，尚未调用 trufor 或 pim 工具，因此无法确认是否存在局部内容添加、删除或替换。但鉴于 PROBE 已明确支持整体为 Fake，且图像中存在明显不自然的元素（如标签文字和液体纹理），局部编辑的可能性极高。若调用 trufor 或 pim，其结果可能进一步支持局部 Tampered，但不会改变整体 Fake 的结论。

当前证据支持整体为 Fake，且局部编辑的可能性极高，但尚未有局部工具测量，因此局部结论为 Uncertain。若调用 trufor 或 pim，其结果可能进一步支持局部 Tampered，但不会改变整体 Fake 的结论。因此，本会话可直接结案，无需再调用局部工具。

</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-20d673f3be"], "report": "图像整体为AI生成，标签文字和液体纹理存在明显不自然，支持整体Fake；局部编辑尚未测量，故局部结论为Uncertain。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.999918，位于 [0.8, 1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体为 Fake 的结论。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其高值在项目验证数据上表现稳定（AUROC 0.986），且其方向明确为“AI-generated”。此分数不直接等同于“整图由 AI 生成”，也不排除局部编辑，但其高值足以支持整体 Fake。图像中标签文字的不自然拼写（如“WISKCO WR CIVESUN WHITR WLAG”和“Whacky 300”）和液体纹理的过度完美，与 PROBE 的高分一致，进一步支持整体为 AI 生成或经过深度编辑。

局部编辑方面，TruFor 工具返回的局部篡改检测分数为 0.0875（图级异常信号很弱），未达到其诊断阈值，且其两个自有候选（c1 和 c2）的响应均未达到强档要求（TruFor 强候选需响应≥0.75 且同区可靠性≥0.60）。c1 候选（[602, 346, 650, 395]）响应 0.571（接近候选提取阈值），同区可靠性 0.292（偏低），c2 候选（[979, 55, 1000, 107]）响应 0.562745（接近候选提取阈值），同区可靠性 0.994435（高）。由于响应未达到强档，且无具体同区反证，TruFor 无法独立支持局部 Tampered。c1 候选区域位于瓶身标签下方，原图内容为文字和图案，该区域的异常响应可能与标签文字的不自然拼写有关，但可靠性偏低，不足以支持局部 Tampered。c2 候选区域位于图像右上角，原图内容为模糊的木质纹理，该区域的异常响应可能与背景纹理的不自然有关，但响应未达到强档，且无具体同区反证，不足以支持局部 Tampered。因此，局部编辑的证据不足，局部结论为 Uncertain。

当前证据支持整体为 Fake，且局部编辑的证据不足，但尚未有局部工具测量，因此局部结论为 Uncertain。若调用 pim 工具，其结果可能进一步支持局部 Tampered，但不会改变整体 Fake 的结论。因此，本会话可直接结案，无需再调用局部工具。

</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-20d673f3be", "E-2dc668507d"], "report": "图像整体为AI生成，标签文字和液体纹理存在明显不自然，支持整体Fake；局部编辑证据不足，故局部结论为Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 返回的整图 AI 生成判别分数为 0.999918（高响应，[0.8,1.0] 带），显著高于 0.5 阈值，强烈支持整图为 AI 生成（Fake）。TruFor 返回的图级异常分数为 0.087484（低响应，[0.0,0.2] 带），未达诊断阈值，其两个候选响应均接近候选提取阈值（0.571），同区可靠性分别为 0.292（偏低）和 0.994（高），但均未达强候选标准（响应≥0.75 且可靠性≥0.60）。候选区域 [602, 346, 650, 395] 位于酒瓶标签下方，原图内容为深色标签与背景，无明显编辑痕迹或结构异常；候选区域 [979, 55, 1000, 107] 位于图像右边缘，原图内容为木纹背景，无可见编辑痕迹或结构异常。两个候选均未达强候选标准，且无具体原图结构能解释其位置和形状，因此无法支持局部 Tampered。局部编辑检测未发现足够证据支持内容篡改，但整图 AI 生成证据已足够支持总体 Fake。整体证据链显示：整图 AI 生成嫌疑极强，局部编辑无足够证据支持，因此总体判定为 Fake，局部为 Not tampered。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "整图 AI 生成嫌疑极强（PROBE 分数 0.999918），局部编辑无足够证据支持（TruFor 分数 0.087484，候选响应未达强档），故整体判定为 Fake，局部未发现篡改。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:closing_consistency+coverage_review`（msg#5）：

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.0875（图级异常信号很弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.571（接近候选提取阈值），同区可靠性 0.292（偏低），bbox [602, 346, 650, 395]，占全图 0.1%。另有 1 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [979, 55, 1000, 107]，来源 trufor，平均响应 0.562745，同区可靠性 0.994435）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1', 'c2']，last_check_kinds=['closing_consistency', 'coverage_review']（完整 instruction 见 JSON 与报告代码定位）

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.0875（图级异常信号很弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.571（接近候选提取阈值），同区可靠性 0.292（偏低），bbox [602, 346, 650, 395]，占全图 0.1%。另有 1 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:candidate_exclusion`（msg#9）：

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [602, 346, 650, 395]，来源 trufor，可靠性 0.292063）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]
```
- `evidence_citation_check`（msg#11）：

```text
[System: 你的结论引用了本会话不存在的证据：misattributed_field。已执行的专家/工具：probe（E-20d673f3be；condition_metadata.region_area_ratio=1, raw_metric=0.999918, strength=0.9999）；trufor（E-2dc668507d；candidate_regions.c1.area_fraction=0.00119, candidate_regions.c1.area_percent=0.12, candidate_regions.c1.bbox.xmax=395, candidate_regions.c1.bbox.xmin=346, candidate_regions.c1.bbox.ymax=650, candidate_regions.c1.bbox.ymin=602, candidate_regions.c1.high_response_pixels=312, candidate_regions.c1.mean_response=0.570724, candidate_regions.c1.per_source.trufor.area_fraction=0.00119, candidate_regions.c1.per_source.trufor.bbox.xmax=395, candidate_regions.c1.per_source.trufor.bbox.xmin=346, candidate_regions.c1.per_source.trufor.bbox.ymax=650, candidate_regions.c1.per_source.trufor.bbox.ymin=602, candidate_regions.c1.per_source.trufor.high_response_pixels=312, candidate_regions.c1.per_source.trufor.mean_response=0.570724, candidate_regions.c1.per_source.trufor.reliability=0.292063, candidate_regions.c1.rank_score=0.019689, candidate_regions.c1.reliability=0.292063, candidate_regions.c2.area_fraction=0.000648, candidate_regions.c2.area_percent=0.06, candidate_regions.c2.bbox.xmax=107, candidate_regions.c2.bbox.xmin=55, candidate_regions.c2.bbox.ymax=1000, candidate_regions.c2.bbox.ymin=979, candidate_regions.c2.high_response_pixels=170, candidate_regions.c2.mean_response=0.562745, candidate_regions.c2.per_source.trufor.area_fraction=0.000648, candidate_regions.c2.per_source.trufor.bbox.xmax=107, candidate_regions.c2.per_source.trufor.bbox.xmin=55, candidate_regions.c2.per_source.trufor.bbox.ymax=1000, candidate_regions.c2.per_source.trufor.bbox.ymin=979, candidate_regions.c2.per_source.trufor.high_response_pixels=170, candidate_regions.c2.per_source.trufor.mean_response=0.562745, candidate_regions.c2.per_source.trufor.reliability=0.994435, candidate_regions.c2.rank_score=0.014331, candidate_regions.c2.reliability=0.994435, condition_metadata.region_area_ratio=1, raw_metric=0.087484, strength=0.0875）；本会话未执行的专家/工具：（无）。“PROBE 返回的整图 AI 生成判别分数为 0.9999（高响应…”（0.9999 是 probe_dino_expert 的 raw_metric，不是句子所称的 response）；“局部编辑检测工具 TruFor 返回的图级异常分数为 0.0875（低响应…”（0.0875 是 trufor_expert 的 raw_metric，不是句子所称的 response）。请只使用上面“已执行”的专家返回过的数值重写结论；如果这些测量不足以判定，就如实说明还缺什么测量，不要为任何未执行的专家编造结果、也不要引用任何 token 里没有的数值，不要自行编造不存在的强档规则或阈值。]
```
- `format_rewrite`（msg#12）：

```text
[System: 结案输出格式：本轮只重写裁决，请输出简短的 <reasoning> 和完整的 <verdict>；如果直接返回结构完整、可解析的裸 <verdict> 也可以接受。不要输出 <call_*>，不要调用任何专家。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D round 0: types=['candidate_exclusion'] source={'verdict': 'Fake', 'local_manipulation': 'Not tampered'} action=rewrite_verdict allowed_retest=False next=Fake/Not tampered
- G round 0: types=['closing_consistency', 'coverage_review'] source={'verdict': 'Fake', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Fake/Uncertain

---

### 28. `mnw__Adobe_Firefly_v4__Adobe_Firefly_4_a103086e1968425c9d17addc6__q95`

- order=161；batch=4；dataset=MNW；真值：总体 `Fake` / 局部 `Not tampered`
- 路径：D `probe→trufor`；G `probe→trufor`（same_path）
- 终裁结果：D `Fake/Not tampered`（首裁 `Fake/Not tampered`，D 各轮 `Fake/Not tampered -> Fake/Not tampered`）
- G 首裁 `Fake/Uncertain`；G 各轮 `Fake/Uncertain -> Fake/Uncertain -> Fake/Uncertain`；G 总体结果 `correct` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4, 4]；D 各轮=[4, 4]
- 专家证据：PROBE D/G `0.925831` / `0.925831`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.272711` / `0.272711`，候选数=3，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=['candidate_followup_hint']，图片 hash 相同=True
  - TruFor 主要候选：`c1` bbox=[188,273,771,494] 响应=0.762215，可靠性=0.447668，strong_candidate=False（区域响应达到强档要求，同区可靠性未达到强档要求），area=0.042829
  - TruFor map_metrics：has_high=True，peak=0.9967，high_fraction=0.06176539829799107
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：True；D 是否含：False；G PIM 调用：False（类别=N/A，own候选数=0，strong=None，merged same-region=0，PIM候选hint=False）
- 根因主类：**A2 — A2 非强候选两不靠仍Uncertain**（子类：A2a 未编辑+同路径非强候选）
- G 终裁推理标记：evidence_insufficient_mentioned
- D 终裁推理标记：evidence_insufficient_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 的原始分数为 0.9258，位于 [0.8, 1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持总体 Fake。TruFor 的局部篡改检测分数为 0.2727，低于其诊断阈值 0.5，图级异常信号偏弱，未提供强局部编辑证据。其主要候选 c1（[188, 273, 771, 494]）响应 0.762（区域响应明显），同区可靠性 0.448（中等），虽响应达到强档要求，但可靠性未达强档（≥0.60），且无具体同区反证。该候选区域覆盖人物面部及上半身，原图中可见清晰人脸、衣物、手部和杯具，无水印、logo、时间戳、边框或文字等非内容结构能解释该热区位置和形状。该区域响应虽高，但未达到 TruFor 强候选标准（同区可靠性不足），且无具体内容编辑痕迹或自然结构解释，不足以支持局部 Tampered。因此，局部编辑证据不足，应判 Not tampered。PROBE 的高分支持总体 Fake，但局部未发现足够证据支持编辑，故局部结论为 Not tampered。两者结论一致：整图 AI 生成嫌疑强，但局部未发现编辑痕迹。无其他局部工具可调用，且 TruFor 的响应未达强候选标准，不足以支持局部 Tampered。因此，最终结论为总体 Fake，局部 Not tampered。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "整图 AI 生成嫌疑强（PROBE 高分），但局部未发现编辑痕迹（TruFor 未达强候选标准），故判总体 Fake，局部 Not tampered。"}
</verdict>
```

**D 首裁 report**：整图 AI 生成嫌疑强（PROBE 高分），但局部未发现编辑痕迹（TruFor 未达强候选标准），故判总体 Fake，局部 Not tampered。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.9258，位于 [0.8, 1.0] 高档区间，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其原始值和阈值（0.5）已明确记录，且在本项目验证数据上表现良好（AUROC 0.986）。此分数不等同于“整图由 AI 生成”，但其高值足以作为整体 Fake 的证据。

局部编辑方面，目前尚未调用任何局部工具（trufor 或 pim），因此无法判断是否存在局部内容添加、删除或替换。虽然图像整体呈现高度理想化的商业摄影风格，但无任何可见的局部编辑痕迹（如异常边缘、纹理不连续、光照不自然等），且 PROBE 的高分仅指向整图生成嫌疑，未涉及局部内容。因此，局部编辑问题仍处于未测量状态。

根据规则，局部 Tampered 需要局部工具的测量支持，且整体必须为 Fake。当前整体 Fake 已由 PROBE 支持，但局部编辑尚未测量，因此局部结论应为 Uncertain，而非 Not tampered。若后续调用局部工具并发现高响应区域，需结合原图内容判断是否支持编辑；若无高响应或低可靠性，才可支持 Not tampered。

本会话中，trufor 和 pim 仍可调用，但 PROBE 已提供足够支持整体 Fake 的证据，且局部编辑尚未测量。若调用 trufor 或 pim，其结果可能发现局部编辑或自然结构解释，但不会改变整体 Fake 的结论，因为 PROBE 的高分已独立支持整图生成嫌疑。因此，当前可基于 PROBE 的高分和未测量局部编辑，直接给出整体 Fake 的结论，局部标记为 Uncertain。

关键证据：PROBE 高分（0.9258）支持整体 Fake；局部编辑未测量，无法判断，故局部为 Uncertain。两者不矛盾，且符合规则：局部未测量时不能写 Not tampered；局部 Tampered 时整体必须为 Fake；整体 Fake 时局部可为 Uncertain。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-2288c8de0e"], "report": "图像整体呈现高度理想化的商业摄影风格，PROBE 工具返回高分（0.9258）支持其为AI生成，但局部编辑尚未测量，故局部标记为 Uncertain。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 工具返回高分（0.9258）支持整图 AI 生成，整体为 Fake。局部编辑方面，TruFor 返回的 c1 候选区域（[188,273,771,494]）响应明显（0.762），但同区可靠性中等（0.448），且原图无具体结构可解释该响应。根据规则，响应未达强同区标准（需响应≥0.75 且可靠性≥0.60），且无具体结构解释，因此局部标记为 Uncertain。该结论基于现有测量，无需补测 pim。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-2288c8de0e", "E-6afb36f5cb"], "report": "PROBE 工具返回高分（0.9258）支持整图 AI 生成，整体为 Fake。局部编辑方面，TruFor 返回的 c1 候选区域响应明显（0.762）但可靠性中等（0.448），且原图无具体结构可解释该响应，因此局部标记为 Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 的原始分数 0.9258 属于 [0.8, 1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持总体 Fake。TruFor 的局部篡改检测分数 0.2727 低于其诊断阈值 0.5，图级异常信号偏弱，未提供强局部编辑证据。其主要候选 c1（[188, 273, 771, 494]）响应 0.762（区域响应明显），同区可靠性 0.448（中等），虽响应达到强档要求，但可靠性未达强档（≥0.60），且无具体同区反证。该候选区域覆盖人物面部及上半身，原图中可见清晰人脸、衣物、手部和杯具，无水印、logo、时间戳、边框或文字等非内容结构能解释该热区位置和形状。该区域响应虽高，但未达到 TruFor 强候选标准（同区可靠性不足），且无具体内容编辑痕迹或自然结构解释，不足以支持局部 Tampered。因此，局部编辑证据不足，应判 Not tampered。PROBE 的高分支持总体 Fake，但局部未发现足够证据支持编辑，故局部结论为 Not tampered。无其他局部工具可调用，且 TruFor 的响应未达强候选标准，不足以支持局部 Tampered。因此，最终结论为总体 Fake，局部 Not tampered。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe"], "report": "整图 AI 生成嫌疑强（PROBE 高分），但局部未发现编辑痕迹（TruFor 未达强候选标准），故判总体 Fake，局部 Not tampered。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:closing_consistency+coverage_review`（msg#5）：

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.2727（图级异常信号偏弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.762（区域响应明显），同区可靠性 0.448（中等），bbox [188, 273, 771, 494]，占全图 4.3%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [332, 571, 464, 637]，来源 trufor，平均响应 0.78728，同区可靠性 0.383477）；c3（bbox [639, 546, 753, 591]，来源 trufor，平均响应 0.860896，同区可靠性 0.360203）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `evidence_citation_check`（msg#12）：

```text
[System: 你的结论引用了本会话不存在的证据：misattributed_field。已执行的专家/工具：probe（E-2288c8de0e；condition_metadata.region_area_ratio=1, raw_metric=0.925831, strength=0.9258）；trufor（E-6afb36f5cb；candidate_regions.c1.area_fraction=0.042829, candidate_regions.c1.area_percent=4.28, candidate_regions.c1.bbox.xmax=494, candidate_regions.c1.bbox.xmin=273, candidate_regions.c1.bbox.ymax=771, candidate_regions.c1.bbox.ymin=188, candidate_regions.c1.high_response_pixels=176833, candidate_regions.c1.mean_response=0.762215, candidate_regions.c1.per_source.trufor.area_fraction=0.042829, candidate_regions.c1.per_source.trufor.bbox.xmax=494, candidate_regions.c1.per_source.trufor.bbox.xmin=273, candidate_regions.c1.per_source.trufor.bbox.ymax=771, candidate_regions.c1.per_source.trufor.bbox.ymin=188, candidate_regions.c1.per_source.trufor.high_response_pixels=176833, candidate_regions.c1.per_source.trufor.mean_response=0.762215, candidate_regions.c1.per_source.trufor.reliability=0.447668, candidate_regions.c1.rank_score=0.157743, candidate_regions.c1.reliability=0.447668, candidate_regions.c2.area_fraction=0.006135, candidate_regions.c2.area_percent=0.61, candidate_regions.c2.bbox.xmax=637, candidate_regions.c2.bbox.xmin=571, candidate_regions.c2.bbox.ymax=464, candidate_regions.c2.bbox.ymin=332, candidate_regions.c2.high_response_pixels=25330, candidate_regions.c2.mean_response=0.78728, candidate_regions.c2.per_source.trufor.area_fraction=0.006135, candidate_regions.c2.per_source.trufor.bbox.xmax=637, candidate_regions.c2.per_source.trufor.bbox.xmin=571, candidate_regions.c2.per_source.trufor.bbox.ymax=464, candidate_regions.c2.per_source.trufor.bbox.ymin=332, candidate_regions.c2.per_source.trufor.high_response_pixels=25330, candidate_regions.c2.per_source.trufor.mean_response=0.78728, candidate_regions.c2.per_source.trufor.reliability=0.383477, candidate_regions.c2.rank_score=0.061665, candidate_regions.c2.reliability=0.383477, candidate_regions.c3.area_fraction=0.004334, candidate_regions.c3.area_percent=0.43, candidate_regions.c3.bbox.xmax=591, candidate_regions.c3.bbox.xmin=546, candidate_regions.c3.bbox.ymax=753, candidate_regions.c3.bbox.ymin=639, candidate_regions.c3.high_response_pixels=17895, candidate_regions.c3.mean_response=0.860896, candidate_regions.c3.per_source.trufor.area_fraction=0.004334, candidate_regions.c3.per_source.trufor.bbox.xmax=591, candidate_regions.c3.per_source.trufor.bbox.xmin=546, candidate_regions.c3.per_source.trufor.bbox.ymax=753, candidate_regions.c3.per_source.trufor.bbox.ymin=639, candidate_regions.c3.per_source.trufor.high_response_pixels=17895, candidate_regions.c3.per_source.trufor.mean_response=0.860896, candidate_regions.c3.per_source.trufor.reliability=0.360203, candidate_regions.c3.rank_score=0.056677, candidate_regions.c3.reliability=0.360203, condition_metadata.region_area_ratio=1, raw_metric=0.272711, strength=0.2727）；本会话未执行的专家/工具：pim。“TruFor 返回的 c1 候选区域响应明显（0.762）但可靠性中等（0.448）…”（0.762 是 trufor_expert 的 candidate_regions.c1.mean_response，不是句子所称的 reliability）。请只使用上面“已执行”的专家返回过的数值重写结论；如果这些测量不足以判定，就如实说明还缺什么测量，不要为任何未执行的专家编造结果、也不要引用任何 token 里没有的数值，不要自行编造不存在的强档规则或阈值。]
```
- `format_rewrite`（msg#13）：

```text
[System: 结案输出格式：本轮只重写裁决，请输出简短的 <reasoning> 和完整的 <verdict>；如果直接返回结构完整、可解析的裸 <verdict> 也可以接受。不要输出 <call_*>，不要调用任何专家。]
```

**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1', 'c2', 'c3']，last_check_kinds=['closing_consistency', 'coverage_review']（完整 instruction 见 JSON 与报告代码定位）

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.2727（图级异常信号偏弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.762（区域响应明显），同区可靠性 0.448（中等），bbox [188, 273, 771, 494]，占全图 4.3%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:candidate_exclusion`（msg#9）：

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [188, 273, 771, 494]，来源 trufor，可靠性 0.447668）；c2（bbox [332, 571, 464, 637]，来源 trufor，可靠性 0.383477）；c3（bbox [639, 546, 753, 591]，来源 trufor，可靠性 0.360203）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D round 0: types=['candidate_exclusion'] source={'verdict': 'Fake', 'local_manipulation': 'Not tampered'} action=rewrite_verdict allowed_retest=False next=Fake/Not tampered
- G round 0: types=['closing_consistency', 'coverage_review'] source={'verdict': 'Fake', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Fake/Uncertain

---

### 29. `mnw__DIV2K_valid_HR__0853__q95`

- order=167；batch=4；dataset=MNW；真值：总体 `Real` / 局部 `Not tampered`
- 路径：D `probe→trufor`；G `probe→trufor`（same_path）
- 终裁结果：D `Real/Not tampered`（首裁 `Real/Not tampered`，D 各轮 `Real/Not tampered -> Real/Not tampered`）
- G 首裁 `Uncertain/Uncertain`；G 各轮 `Uncertain/Uncertain -> Uncertain/Uncertain -> Uncertain/Uncertain`；G 总体结果 `active_abstain` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4, 4]；D 各轮=[4, 4]
- 专家证据：PROBE D/G `0.006650` / `0.006650`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.223237` / `0.223237`，候选数=3，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=['candidate_followup_hint']，图片 hash 相同=True
  - TruFor 主要候选：`c1` bbox=[558,459,961,1000] 响应=0.664912，可靠性=0.447540，strong_candidate=False（区域响应未达到强档要求，同区可靠性未达到强档要求），area=0.082776
  - TruFor map_metrics：has_high=True，peak=0.9698，high_fraction=0.1615073167910232
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：True；D 是否含：False；G PIM 调用：False（类别=N/A，own候选数=0，strong=None，merged same-region=0，PIM候选hint=False）
- 根因主类：**A2 — A2 非强候选两不靠仍Uncertain**（子类：A2a 未编辑+同路径非强候选）
- G 终裁推理标记：cannot_exclude_mentioned, evidence_insufficient_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned
- D 终裁推理标记：evidence_insufficient_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 的原始分数为 0.00665，位于 [0.0, 0.2) 低档，大幅减弱整图 AI 生成嫌疑，支持整体为 Real。该分数未达到 0.5 的阈值，不构成整体 Fake 的依据，且不排斥局部编辑。TruFor 的局部篡改检测分数为 0.2232，低于其诊断阈值 0.5，未达到强异常响应，不构成局部 Tampered 的直接证据。其返回的三个自有候选（c1、c2、c3）均未达到强候选标准（TruFor 强候选需区域响应≥0.75 且同区可靠性≥0.60），且响应均属“区域响应中等”，可靠性为“中等”。c1 候选区域 [558, 459, 961, 1000]（占全图 8.3%）在原图中为鸟与花的主体区域，其响应与可靠性均未达到强候选标准，且无具体可见结构（如水印、文字、边框）能解释该区域的异常响应。该区域内容为自然拍摄的鸟与花，无明显编辑痕迹或非内容结构。因此，该候选无法支持局部 Tampered，且无其他专家证据支持局部编辑。综合判断，图像整体为 Real，局部无足够证据支持编辑，故 local_manipulation 为 Not tampered。PROBE 的低档分数与 TruFor 的低异常分数共同支持整体 Real 且局部未被编辑的结论，二者无冲突。无其他工具可调用，且当前证据已足够支持结论。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor"], "report": "整图真伪由 PROBE 低档分数支持为 Real，局部编辑由 TruFor 低异常分数及无强候选支持为 Not tampered，二者无冲突。"}
</verdict>
```

**D 首裁 report**：整图真伪由 PROBE 低档分数支持为 Real，局部编辑由 TruFor 低异常分数及无强候选支持为 Not tampered，二者无冲突。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.00665，位于 [0.0, 0.2) 低档，显著减弱了整图 AI 生成的嫌疑，支持“Real”方向。该分数是模型对 AI 生成类的预测概率，未经本地校准，其阈值为 0.5，低于该阈值不构成整体 Fake 的证据，但也不排除局部编辑。图像整体视觉上高度真实，无明显伪影或拼接痕迹，与 PROBE 的低分结果一致。

局部编辑方面，尚未调用任何局部工具（trufor 或 pim），因此无法判断是否存在局部内容添加、删除或替换。由于 PROBE 未检测到整体 AI 生成嫌疑，且图像视觉上无明显局部异常，局部编辑的判断需依赖局部工具测量。但当前无局部工具测量结果，无法得出“Not tampered”或“Tampered”的结论，因此局部状态为“Uncertain”。

综合判断：整图真伪由 PROBE 支持为 Real，但局部编辑因无测量结果而无法确定。由于局部工具尚未测量，无法排除局部编辑的可能性，因此整体结论为“Uncertain”，主要限制是缺乏局部编辑的测量证据。

</reasoning>
<verdict>
{"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Low", "primary_evidence": ["E-3234a1913a"], "report": "整图真伪由 PROBE 低分支持为 Real，但局部编辑因无测量结果无法确定，故整体结论为 Uncertain。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.00665，位于 [0.0, 0.2) 低档，显著减弱了整图 AI 生成的嫌疑，支持“Real”方向。该分数是模型对 AI 生成类的预测概率，未经本地校准，其阈值为 0.5，低于该阈值不构成整体 Fake 的证据，但也不排除局部编辑。图像整体视觉上高度真实，无明显伪影或拼接痕迹，与 PROBE 的低分结果一致。

局部编辑方面，TruFor 工具返回的局部篡改检测分数为 0.2232，低于其诊断阈值 0.5，未达到强局部响应。其主要候选 c1（bbox [558, 459, 961, 1000]）的平均响应为 0.665（区域响应中等），同区可靠性为 0.448（中等），未达到强候选标准（TruFor 强候选需响应≥0.75 且可靠性≥0.60）。该候选区域位于鸟的尾部及背景，原图中无明显结构能解释该热区，且响应强度未达强档，可靠性中等，不足以支持局部 Tampered。其他候选 c2、c3 响应和可靠性均未达强档，且无具体原图结构解释其位置和形状。因此，TruFor 的局部证据不足以支持局部 Tampered，但也不能排除局部编辑，故局部状态为“Uncertain”。

综合判断：整图真伪由 PROBE 低分支持为 Real，局部编辑因 TruFor 未提供强证据而无法确定，故整体结论为“Uncertain”。

</reasoning>
<verdict>
{"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": null, "primary_evidence": ["E-3234a1913a", "E-d954794b3a"], "report": "整图真伪由 PROBE 低分支持为 Real，局部编辑因 TruFor 未提供强证据而无法确定，故整体结论为 Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 的原始分数为 0.00665，位于 [0.0, 0.2) 低档，大幅减弱整图 AI 生成嫌疑，支持整体为 Real。该分数未达到 0.5 的阈值，不构成整体 Fake 的依据，且不排斥局部编辑。TruFor 的局部篡改检测分数为 0.2232，低于其诊断阈值 0.5，未达到强异常响应，不构成局部 Tampered 的直接证据。其返回的三个自有候选（c1、c2、c3）均未达到强候选标准（TruFor 强候选需区域响应≥0.75 且同区可靠性≥0.60），且响应均属“区域响应中等”，可靠性为“中等”。c1 候选区域 [558, 459, 961, 1000]（占全图 8.3%）在原图中为鸟与花的主体区域，其响应与可靠性均未达到强候选标准，且无具体可见结构（如水印、文字、边框）能解释该区域的异常响应。该区域内容为自然拍摄的鸟与花，无明显编辑痕迹或非内容结构。因此，该候选无法支持局部 Tampered，且无其他专家证据支持局部编辑。c2 候选区域 [378, 206, 847, 413] 位于鸟与花的交界处，原图中为自然花枝与鸟体的过渡区域，无可见编辑痕迹或非内容结构，其响应与可靠性均未达到强候选标准，无法支持局部 Tampered。c3 候选区域 [416, 0, 802, 229] 位于鸟的头部与背景交界处，原图中为自然鸟头与背景的过渡区域，无可见编辑痕迹或非内容结构，其响应与可靠性均未达到强候选标准，无法支持局部 Tampered。综合判断，图像整体为 Real，局部无足够证据支持编辑，故 local_manipulation 为 Not tampered。PROBE 的低档分数与 TruFor 的低异常分数共同支持整体 Real 且局部未被编辑的结论，二者无冲突。无其他工具可调用，且当前证据已足够支持结论。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor"], "report": "整图真伪由 PROBE 低档分数支持为 Real，局部编辑由 TruFor 低异常分数及无强候选支持为 Not tampered，二者无冲突。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:coverage_review+closing_gap`（msg#5）：

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案补测复核）：你的结案以“trufor、pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.2232（图级异常信号偏弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.665（区域响应中等），同区可靠性 0.448（中等），bbox [558, 459, 961, 1000]，占全图 8.3%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [378, 206, 847, 413]，来源 trufor，平均响应 0.633938，同区可靠性 0.481343）；c3（bbox [416, 0, 802, 229]，来源 trufor，平均响应 0.720555，同区可靠性 0.414593）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `certainty_check`（msg#12）：

```text
[System: 结论字段检查：certainty 与总体标签不一致。certainty must be null when the overall verdict is Uncertain。
- 总体 verdict=Uncertain 时，certainty 必须为 null；High/Medium/Low 只用于 Real/Fake，不能表示“对弃权的把握”。
- 请保留你的证据判断，用 <reasoning> 简要说明后重新输出 <verdict>（不要再调用工具）：若仍是 Uncertain，certainty 写 null；若改为 Real/Fake，再按该结论给出 High/Medium/Low。
- 不要为了让字段合法而改变证据结论；也不要另写一个 confidence。]
```

**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1', 'c2', 'c3']，last_check_kinds=['closing_gap', 'coverage_review']（完整 instruction 见 JSON 与报告代码定位）

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.2232（图级异常信号偏弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.665（区域响应中等），同区可靠性 0.448（中等），bbox [558, 459, 961, 1000]，占全图 8.3%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:coverage_review+candidate_exclusion`（msg#9）：

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持，且当前没有可用于补测的适用工具或剩余预算。本轮不要输出工具调用；请在不伪造测量、不把未测量写成已调查的前提下修正以下问题，并如实说明测量缺失或限制。
- “共同支持”把整图来源能力和局部能力写成相互验证/相互支持。两者测量不同问题，只能分别说明各自贡献；若同一句已经否定该说法，可保留否定表述。这条检查覆盖 reasoning 和报告全文。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。
LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c2（bbox [378, 206, 847, 413]，来源 trufor，可靠性 0.481343）；c3（bbox [416, 0, 802, 229]，来源 trufor，可靠性 0.414593）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D round 0: types=['coverage_review', 'candidate_exclusion'] source={'verdict': 'Real', 'local_manipulation': 'Not tampered'} action=rewrite_verdict allowed_retest=False next=Real/Not tampered
- G round 0: types=['closing_gap', 'coverage_review'] source={'verdict': 'Uncertain', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Uncertain/Uncertain

---

### 30. `mnw__Midjourney_v7__Midjourney_v7_e7b764cf0613430da46b5fdae__q95`

- order=170；batch=4；dataset=MNW；真值：总体 `Fake` / 局部 `Not tampered`
- 路径：D `probe→trufor`；G `probe→trufor→pim`（different_path_pim）
- 终裁结果：D `Fake/Not tampered`（首裁 `Fake/Not tampered`，D 各轮 `Fake/Not tampered -> Fake/Not tampered`）
- G 首裁 `Fake/Uncertain`；G 各轮 `Fake/Uncertain -> Fake/Uncertain`；G 总体结果 `correct` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4, 6]；D 各轮=[4, 4]
- 专家证据：PROBE D/G `0.888259` / `0.888259`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.289544` / `0.289544`，候选数=3，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=['candidate_followup_hint']，图片 hash 相同=True
  - TruFor 主要候选：`c1` bbox=[163,329,520,503] 响应=0.836191，可靠性=0.407604，strong_candidate=False（区域响应达到强档要求，同区可靠性未达到强档要求），area=0.044591
  - TruFor map_metrics：has_high=True，peak=0.9957，high_fraction=0.08865626328656463
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：True；D 是否含：False；G PIM 调用：True（类别=own_nonstrong_candidate，own候选数=1，strong=False，merged same-region=1，PIM候选hint=True）
  - PIM 自有候选摘要：c1 bbox=[36,172,635,547] 响应=0.8362 strong=False
- 根因主类：**A2 — A2 非强候选两不靠仍Uncertain**（子类：A2b 未编辑+PIM路径非强候选/PIM自有非强候选）
- G 终裁推理标记：cannot_exclude_mentioned, evidence_insufficient_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned
- D 终裁推理标记：evidence_insufficient_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 返回的整图 AI 生成嫌疑分数为 0.8883（高），落在 [0.8, 1.0] 高档，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。TruFor 返回的局部篡改检测分数为 0.2895（较低），未达其诊断阈值，不构成强局部编辑证据。其主要候选 c1（[163, 329, 520, 503]）响应 0.836（区域响应明显），同区可靠性 0.408（中等），但该区域为人物面部与肩部，原图内容自然，无可见编辑痕迹或结构可解释该高响应。该响应未达到 TruFor 强候选标准（需响应≥0.75 且可靠性≥0.60），且无其他专家（如 PIM）在该区域提供独立支持。结合原图内容，该高响应更可能源于图像压缩或传感器噪声等自然现象，而非局部内容篡改。因此，局部编辑证据不足，不足以支持 local_manipulation=Tampered。整体证据指向整图 AI 生成，但局部无足够证据支持编辑，故局部结论为 Not tampered。最终 verdict 为 Fake，因 PROBE 高分支持整图 AI 生成，且局部无证据支持编辑，但局部 Not tampered 不影响整体 Fake 判定。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-4ddaf4d40b"], "report": "整图 AI 生成嫌疑高（PROBE 0.8883），支持整体 Fake；局部无足够证据支持编辑（TruFor 分数低，候选响应未达强标准且原图内容自然），故局部 Not tampered。"}
</verdict>
```

**D 首裁 report**：整图 AI 生成嫌疑高（PROBE 0.8883），支持整体 Fake；局部无足够证据支持编辑（TruFor 分数低，候选响应未达强标准且原图内容自然），故局部 Not tampered。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.8883，位于 [0.8, 1.0] 高档区间，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其原始值和阈值（0.5）已记录，且在历史验证数据上表现良好（AUROC 0.986）。此分数不等同于“整图由 AI 生成”，也不排除局部编辑，但其高值直接支持整体 Fake 的结论。

局部编辑方面，目前尚未调用任何局部工具（trufor 或 pim），因此无法判断是否存在局部内容添加、删除或替换。虽然整图 PROBE 分数高，但局部编辑的判断必须依赖局部工具的测量结果。由于当前图像未见明显视觉伪影或异常，且 PROBE 分数高可能源于整体生成而非局部编辑，但局部工具未测量，无法确认是否存在局部编辑。

在当前证据下，整体 Fake 的结论主要基于 PROBE 的高分，但局部编辑状态仍为未知。若调用 trufor 或 pim，可能发现局部编辑痕迹，但 PROBE 的高分已足以支持整体 Fake，且局部工具的测量结果不会改变整体 Fake 的结论，因为局部编辑的存在与否不影响整图是否为 AI 生成。因此，可以基于现有证据得出整体 Fake 的结论，但局部编辑状态仍为 Uncertain。

</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-4ddaf4d40b"], "report": "整图PROBE分数0.8883（高档）支持整体AI生成，故判定为Fake；局部编辑未测量，故判定为Uncertain。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.8883，位于 [0.8, 1.0] 高档区间，大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其原始值和阈值（0.5）已记录，且在历史验证数据上表现良好（AUROC 0.986）。此分数不等同于“整图由 AI 生成”，也不排除局部编辑，但其高值直接支持整体 Fake 的结论。

局部编辑方面，trufor 和 pim 均已测量。trufor 的图级异常分数为 0.2895（图级异常信号偏弱），其主要候选 c1（bbox [163, 329, 520, 503]）响应 0.836（区域响应明显），同区可靠性 0.408（中等）。pim 的主要候选 c1（bbox [36, 172, 635, 547]）响应 0.759（区域响应明显），与 trufor 的 c1 有部分重叠（mask IoU 0.334）。两个候选区域均位于女性面部及肩部，原图中该区域为自然皮肤和服装，无可见的添加、删除或替换痕迹。两个工具的响应均未达到强候选标准（TruFor 需同区可靠性≥0.60，PIM 需响应≥0.90），且无具体结构（如水印、logo、文字、边界）能解释热区的位置和形状。因此，无法确认是否为局部编辑。

在当前证据下，整体 Fake 的结论主要基于 PROBE 的高分，但局部编辑状态仍为 Uncertain。由于 trufor 和 pim 的响应均未达到强候选标准，且原图内容无具体结构解释热区，无法确认是否为局部编辑。因此，局部编辑状态仍为 Uncertain。

</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-4ddaf4d40b", "E-f8e66e0db5", "E-a7e41d6222"], "report": "整图PROBE分数0.8883（高档）支持整体AI生成，故判定为Fake；局部编辑未测出强候选，且原图无具体结构解释热区，故判定为Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 返回的整图 AI 生成嫌疑分数为 0.8883（高），大幅增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。TruFor 返回的局部篡改检测分数为 0.2895（较低），未达其诊断阈值，不构成强局部编辑证据。其主要候选 c1（[163, 329, 520, 503]）响应 0.836（区域响应明显），同区可靠性 0.408（中等），但该区域为人物面部与肩部，原图内容自然，无可见编辑痕迹或结构可解释该高响应。该响应未达到 TruFor 强候选标准（需响应≥0.75 且可靠性≥0.60），且无其他专家（如 PIM）在该区域提供独立支持。结合原图内容，该高响应更可能源于图像压缩或传感器噪声等自然现象，而非局部内容篡改。因此，局部编辑证据不足，不足以支持 local_manipulation=Tampered。整体证据指向整图 AI 生成，但局部无足够证据支持编辑，故局部结论为 Not tampered。最终 verdict 为 Fake，因 PROBE 高分支持整图 AI 生成，且局部无证据支持编辑，但局部 Not tampered 不影响整体 Fake 判定。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-4ddaf4d40b"], "report": "整图 AI 生成嫌疑高（PROBE 0.8883），支持整体 Fake；局部无足够证据支持编辑（TruFor 分数低，候选响应未达强标准且原图内容自然），故局部 Not tampered。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:closing_consistency+coverage_review`（msg#5）：

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.2895（图级异常信号偏弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.836（区域响应明显），同区可靠性 0.408（中等），bbox [163, 329, 520, 503]，占全图 4.5%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [448, 514, 727, 705]，来源 trufor，平均响应 0.767546，同区可靠性 0.45575）；c3（bbox [877, 679, 1000, 778]，来源 trufor，平均响应 0.594415，同区可靠性 0.481418）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `deep_local_hint`（msg#14）：

```text
[System: 深判局部证据提示：PIM 无图级分数、无独立可靠性图。本次 `pim` 返回主要候选（本专家自有）c1 · PIM：响应 0.759（区域响应明显），bbox [36, 172, 635, 547]，占全图 13.3%，位置 中部。c1 · TruFor：响应 0.836（区域响应明显），同区可靠性 0.408（中等），bbox [163, 329, 520, 503]，占全图 4.5%。两位专家的自有热区实际相交，mask IoU 0.334，交叠 bbox [163, 329, 520, 503]；可作为同区响应。本次为复核后返回，主要候选同上。本次 PIM 调用未指定请求区域，不虚构 requested_region；以下 PIM 响应位于此前已投递的 TruFor 候选区域，来源标记为 prior_trufor_candidate，不是模型本次请求框：c1 bbox [163, 329, 520, 503] mean 0.776164 / peak 0.956863 / 高响应占比 0.962914（source=prior_trufor_candidate，same_region_support=true）；c2 bbox [448, 514, 727, 705] mean 0.144917 / peak 0.772549 / 高响应占比 0.018895（source=prior_trufor_candidate，same_region_support=false）；c3 bbox [877, 679, 1000, 778] mean 0.01371 / peak 0.031373 / 高响应占比 0.0（source=prior_trufor_candidate，same_region_support=false）。PIM 没有在其他位置形成独立候选。PIM 全图实际高响应：has_high_response=true，bbox=[36, 118, 696, 547]，peak=0.980392。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1', 'c2', 'c3']，last_check_kinds=['closing_consistency', 'coverage_review']（完整 instruction 见 JSON 与报告代码定位）

**G 的 PIM 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1']，last_check_kinds=['closing_consistency', 'coverage_review']

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.2895（图级异常信号偏弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.836（区域响应明显），同区可靠性 0.408（中等），bbox [163, 329, 520, 503]，占全图 4.5%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:candidate_exclusion`（msg#9）：

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [163, 329, 520, 503]，来源 trufor，可靠性 0.407604）；c2（bbox [448, 514, 727, 705]，来源 trufor，可靠性 0.45575）；c3（bbox [877, 679, 1000, 778]，来源 trufor，可靠性 0.481418）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D round 0: types=['candidate_exclusion'] source={'verdict': 'Fake', 'local_manipulation': 'Not tampered'} action=rewrite_verdict allowed_retest=False next=Fake/Not tampered
- G round 0: types=['closing_consistency', 'coverage_review'] source={'verdict': 'Fake', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Fake/Uncertain

---

### 31. `autosplice__53270__edited`

- order=179；batch=4；dataset=AutoSplice；真值：总体 `Fake` / 局部 `Tampered`
- 路径：D `probe→trufor`；G `probe→trufor`（same_path）
- 终裁结果：D `Fake/Tampered`（首裁 `Fake/Tampered`，D 各轮 `Fake/Tampered`）
- G 首裁 `Fake/Uncertain`；G 各轮 `Fake/Uncertain -> Fake/Uncertain`；G 总体结果 `correct` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4]；D 各轮=[4]
- 专家证据：PROBE D/G `0.999512` / `0.999512`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.986975` / `0.986975`，候选数=1，any_strong=True，证据 JSON 去 hint 后相等=True，差异键=['candidate_followup_hint']，图片 hash 相同=True
  - TruFor 主要候选：`c1` bbox=[596,402,794,617] 响应=0.935027，可靠性=0.618870，strong_candidate=True（区域响应达到强档要求，同区可靠性达到强档要求），area=0.033559
  - TruFor map_metrics：has_high=True，peak=0.9988，high_fraction=0.033559163411458336
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：True；D 是否含：False；G PIM 调用：False（类别=N/A，own候选数=0，strong=None，merged same-region=0，PIM候选hint=False）
- 根因主类：**A3 — A3 强候选被画面自然否定**（子类：A3 编辑图强候选被否定）
- G 终裁推理标记：unmeasured_or_uncalled_mentioned, pim_unmeasured_mentioned, natural_or_no_visible_edit_mentioned
- D 终裁推理标记：natural_or_no_visible_edit_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 返回整图 AI 生成嫌疑极强的分数 0.9995（高分档），强烈支持整体为 Fake。TruFor 返回局部篡改检测分数 0.9870（高分档），其自有候选 c1 在 [596, 402, 794, 617] 区域响应 0.935（区域响应很强），同区可靠性 0.619（较高），该区域在原图中为手持麦克风的金属部分。该区域无可见水印、logo、时间戳、边框或文字等非内容结构可解释其异常；原图中该区域为金属麦克风，其表面纹理与高响应热区形状、位置完全匹配，但该区域的高响应与原图内容无冲突，反而表明该区域可能被替换或添加。TruFor 的高响应与高可靠性（0.619）结合原图内容，支持局部 Tampered。PROBE 的高分档与 TruFor 的高分档在局部区域形成一致，但 PROBE 为整图判断，TruFor 为局部判断，二者独立。PROBE 的高分档可支持整体 Fake，TruFor 的高分档可支持局部 Tampered，二者不冲突。本会话已调用所有可用工具，无其他工具可补充。局部 Tampered 时，整体 verdict 必须为 Fake，符合规则。结论：整体为 Fake，局部为 Tampered，主要证据为 PROBE 高分档支持整体 AI 生成，TruFor 高分档支持局部编辑，且无自然结构可解释其异常。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [596, 402, 794, 617], "reason": "TruFor 检测到该区域高响应（0.935）且同区可靠性高（0.619），原图中该区域为金属麦克风，无可见水印、logo、时间戳、边框或文字等非内容结构可解释其异常，该区域高响应与原图内容无冲突，反而表明该区域可能被替换或添加。", "evidence": ["E-9424157e61"]}], "certainty": "High", "primary_evidence": ["E-3f3af483e9", "E-9424157e61"], "report": "整图 AI 生成嫌疑极强（PROBE 0.9995），局部篡改嫌疑极强（TruFor 0.9870），且无自然结构可解释局部异常，故整体为 Fake，局部为 Tampered。"}
</verdict>
```

**D 首裁 report**：整图 AI 生成嫌疑极强（PROBE 0.9995），局部篡改嫌疑极强（TruFor 0.9870），且无自然结构可解释局部异常，故整体为 Fake，局部为 Tampered。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.9995，位于 [0.8, 1.0] 高档，显著增强整图 AI 生成嫌疑，足以支持整体 Fake 判定。该分数是模型对 AI 生成类的预测概率，未经本地校准，但其高值本身构成强证据。图像中无明显局部编辑迹象，但 PROBE 的高分不否定局部编辑可能性，局部编辑需由局部工具测量确认。当前尚未调用任何局部工具（trufor、pim），因此无法判断是否存在局部内容添加、删除或替换。若调用局部工具，其结果可能支持或反驳局部编辑，但 PROBE 的高分已足以支持整体 Fake，且局部编辑不影响整体 AI 生成的判断。因此，无需调用局部工具即可得出结论。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-3f3af483e9"], "report": "图像整体为AI生成，PROBE工具高分支持Fake；局部编辑未测量，无法确认。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<reasoning>
TruFor 工具返回的局部篡改检测分数为 0.9870，属于“图级异常信号很强”，其主要候选 c1（bbox [596, 402, 794, 617]）的区域响应为 0.935（区域响应很强），同区可靠性为 0.619（较高）。该候选区域位于图像中麦克风的金属部分，原图显示该区域为金属光泽的麦克风表面，无明显内容添加、删除或替换痕迹。然而，TruFor 的高响应可能源于生成过程中的纹理或光影模拟，而非真实局部编辑。由于该区域无具体可解释的结构（如水印、文字、边框或已有物体边界）能解释其高响应，且原图内容未显示任何编辑痕迹，因此该候选不能被采纳为支持局部 Tampered 的证据。同时，PROBE 的高分已支持整体 Fake，但局部编辑需由局部工具测量确认。由于 PIM 尚未测量，且其无可靠性图，无法提供独立验证。因此，局部编辑状态仍为 Uncertain，但整体 Fake 判定不变。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-3f3af483e9", "E-9424157e61"], "report": "图像整体为AI生成，PROBE高分支持Fake；局部编辑未确认，TruFor高响应区域无具体可解释结构，故局部Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 返回整图 AI 生成嫌疑极强的分数 0.9995（高分档），强烈支持整体为 Fake。TruFor 返回局部篡改检测分数 0.9870（高分档），其自有候选 c1 在 [596, 402, 794, 617] 区域响应 0.935（区域响应很强），同区可靠性 0.619（较高），该区域在原图中为手持麦克风的金属部分。该区域无可见水印、logo、时间戳、边框或文字等非内容结构可解释其异常；原图中该区域为金属麦克风，其表面纹理与高响应热区形状、位置完全匹配，但该区域的高响应与原图内容无冲突，反而表明该区域可能被替换或添加。TruFor 的高响应与高可靠性（0.619）结合原图内容，支持局部 Tampered。PROBE 的高分档与 TruFor 的高分档在局部区域形成一致，但 PROBE 为整图判断，TruFor 为局部判断，二者独立。PROBE 的高分档可支持整体 Fake，TruFor 的高分档可支持局部 Tampered，二者不冲突。本会话已调用所有可用工具，无其他工具可补充。局部 Tampered 时，整体 verdict 必须为 Fake，符合规则。结论：整体为 Fake，局部为 Tampered，主要证据为 PROBE 高分档支持整体 AI 生成，TruFor 高分档支持局部编辑，且无自然结构可解释其异常。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [596, 402, 794, 617], "reason": "TruFor 检测到该区域高响应（0.935）且同区可靠性高（0.619），原图中该区域为金属麦克风，无可见水印、logo、时间戳、边框或文字等非内容结构可解释其异常，该区域高响应与原图内容无冲突，反而表明该区域可能被替换或添加。", "evidence": ["E-9424157e61"]}], "certainty": "High", "primary_evidence": ["E-3f3af483e9", "E-9424157e61"], "report": "整图 AI 生成嫌疑极强（PROBE 0.9995），局部篡改嫌疑极强（TruFor 0.9870），且无自然结构可解释局部异常，故整体为 Fake，局部为 Tampered。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:closing_consistency+coverage_review`（msg#5）：

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案一致性复核）：你的结案文本把 `trufor`、`pim` 说成当前未定分项的缺口或能影响该分项的证据，但本轮没有调用它，且它仍可用。请重新选择：若这次测量可能改变该分项，只输出一个对应的 <call_x>，不要同时给 verdict；若仍要结案，请明确说明为什么现有证据足以带着这个不确定性结案，以及该测量为什么不会改变结论。调用仍由你选择。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.9870（图级异常信号很强）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.935（区域响应很强），同区可靠性 0.619（较高），bbox [596, 402, 794, 617]，占全图 3.4%。本次没有其他已测局部专家的自有候选，不能声称两位同区。本次为复核后返回，主要候选同上。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1']，last_check_kinds=['closing_consistency', 'coverage_review']（完整 instruction 见 JSON 与报告代码定位）

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.9870（图级异常信号很强）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.935（区域响应很强），同区可靠性 0.619（较高），bbox [596, 402, 794, 617]，占全图 3.4%。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D：无复核轮次。
- G round 0: types=['closing_consistency', 'coverage_review'] source={'verdict': 'Fake', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Fake/Uncertain

---

### 32. `columbia__canonxt_kodakdcs330_sub_01__authentic`

- order=184；batch=4；dataset=Columbia；真值：总体 `Real` / 局部 `Not tampered`
- 路径：D `probe→trufor`；G `probe→trufor`（same_path）
- 终裁结果：D `Real/Not tampered`（首裁 `Real/Not tampered`，D 各轮 `Real/Not tampered -> Real/Not tampered`）
- G 首裁 `Uncertain/Uncertain`；G 各轮 `Uncertain/Uncertain -> Uncertain/Uncertain -> Uncertain/Uncertain`；G 总体结果 `active_abstain` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4, 4]；D 各轮=[4, 4]
- 专家证据：PROBE D/G `0.000307` / `0.000307`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.160497` / `0.160497`，候选数=3，any_strong=False，证据 JSON 去 hint 后相等=True，差异键=['candidate_followup_hint']，图片 hash 相同=True
  - TruFor 主要候选：`c1` bbox=[484,776,624,958] 响应=0.653635，可靠性=0.451409，strong_candidate=False（区域响应未达到强档要求，同区可靠性未达到强档要求），area=0.015181
  - TruFor map_metrics：has_high=True，peak=0.9840，high_fraction=0.022872359664351853
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：True；D 是否含：False；G PIM 调用：False（类别=N/A，own候选数=0，strong=None，merged same-region=0，PIM候选hint=False）
- 根因主类：**A2 — A2 非强候选两不靠仍Uncertain**（子类：A2a 未编辑+同路径非强候选）
- G 终裁推理标记：cannot_exclude_mentioned, evidence_insufficient_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned
- D 终裁推理标记：evidence_insufficient_mentioned, strong_threshold_mentioned, natural_or_no_visible_edit_mentioned

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 返回的整图 AI 生成判别分数为 0.000307（方向：Real），位于 [0.0, 0.2) 低档，大幅减弱整图 AI 生成嫌疑，但不单独建立整体为 Real，也不排除局部编辑。TruFor 返回的局部篡改检测分数为 0.1605（方向：低于诊断阈值），图级异常信号弱，且其三个自有候选（c1、c2、c3）均未达到强候选标准（TruFor 强候选需区域响应≥0.75 且同区可靠性≥0.60）。其中，c1（[484, 776, 624, 958]）响应 0.654（区域响应中等）、可靠性 0.451（中等），c2 响应 0.856（区域响应明显）但可靠性仅 0.334（偏低），c3 响应 0.518（接近候选阈值）但可靠性 0.748（较高）。所有候选均未达到强候选标准，且无具体原图结构（如水印、文字、边界）能解释其位置和形状。原图内容为办公桌场景，包含显示器、键盘、鼠标和鼠标垫，无可见编辑痕迹或异常结构。TruFor 的响应区域（如 c1）在原图中为桌面纹理或物体边缘，属于自然背景，无编辑迹象。因此，TruFor 的响应无法支持局部 Tampered，且无具体结构可解释其异常，故局部编辑证据不足。PROBE 的低档分数支持整图为 Real，TruFor 的弱响应不支持局部 Tampered，二者无冲突。结论：整图为 Real，局部未发现足够证据支持编辑，故为 Not tampered。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor"], "report": "整图AI生成判别分数极低（0.0003），支持真实；局部编辑检测分数弱（0.16），无强候选或可解释结构，支持未编辑。"}
</verdict>
```

**D 首裁 report**：整图AI生成判别分数极低（0.0003），支持真实；局部编辑检测分数弱（0.16），无强候选或可解释结构，支持未编辑。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.000307，位于 [0.0, 0.2) 低档，方向为 Real，显著减弱了整图 AI 生成的嫌疑。该分数是模型对“AI 生成/伪造”类别的预测概率，未经本地校准，其阈值为 0.5，低于该阈值不支持整体 Fake。该分数不单独证明图像为 Real，也不排除局部编辑的可能性。图像内容自然，无明显AI生成痕迹或局部编辑迹象，与 PROBE 的低分结果一致。

局部编辑方面，尚未调用任何局部工具（trufor 或 pim），因此无法判断是否存在局部内容添加、删除或替换。由于 PROBE 的低分结果支持图像为 Real，且无任何视觉异常或局部可疑区域，局部编辑的判断暂无足够证据支持“Tampered”或“Not tampered”，故应标记为 Uncertain。

综合判断：整图真伪由 PROBE 的低分支持为 Real，但局部编辑因无测量而无法确定，故整体结论为 Uncertain。PROBE 的低分不否定局部编辑的可能性，但当前无任何局部工具测量结果，无法确认是否存在局部编辑。因此，整体结论为 Uncertain，主要限制是局部编辑未被测量。

</reasoning>
<verdict>
{"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Low", "primary_evidence": ["E-5a2bd711af"], "report": "整图真伪由PROBE低分支持为Real，但局部编辑未被测量，无法确认是否存在局部编辑，故整体结论为Uncertain。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 工具返回的原始分数为 0.000307，位于 [0.0, 0.2) 低档，方向为 Real，显著减弱了整图 AI 生成的嫌疑。该分数是模型对“AI 生成/伪造”类别的预测概率，未经本地校准，其阈值为 0.5，低于该阈值不支持整体 Fake。该分数不单独证明图像为 Real，也不排除局部编辑的可能性。图像内容自然，无明显AI生成痕迹或局部编辑迹象，与 PROBE 的低分结果一致。

局部编辑方面，trufor 工具返回的局部篡改检测分数为 0.1605，低于其诊断阈值，图级异常信号很弱。其三个自有候选（c1、c2、c3）的响应均未达到强档要求（TruFor 强候选需响应≥0.75 且同区可靠性≥0.60），且同区可靠性均未达到强档要求（c1 为 0.451，c2 为 0.334，c3 为 0.748）。c1 响应 0.654（区域响应中等），同区可靠性 0.451（中等），位于 [484, 776, 624, 958]；c2 响应 0.856（区域响应明显），同区可靠性 0.334（偏低），位于 [145, 947, 324, 1000]；c3 响应 0.518（接近候选提取阈值），同区可靠性 0.748（较高），位于 [492, 540, 500, 571]。这些候选均未达到强候选标准，且无具体原图内容支持其为局部编辑（如物体、边界、文字或水印）。因此，trufor 的结果不支持局部 Tampered，但也不足以证明局部 Not tampered，故局部编辑判断为 Uncertain。

综合判断：整图真伪由 PROBE 的低分支持为 Real，但局部编辑因 trufor 的响应未达强档且无具体原图内容支持，故局部判断为 Uncertain。因此，整体结论为 Uncertain。

</reasoning>
<verdict>
{"verdict": "Uncertain", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": null, "primary_evidence": ["E-5a2bd711af", "E-0e0645da77"], "report": "整图真伪由PROBE低分支持为Real，但局部编辑因trufor响应未达强档且无具体原图内容支持，故局部判断为Uncertain，整体结论为Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
c1（[484, 776, 624, 958]）位于原图桌面区域，该区域为木质纹理，属于自然背景，无可见编辑痕迹或异常结构。TruFor 的响应（0.654，区域响应中等）与该区域的自然纹理相符，无具体物体、边界或文字能解释其位置和形状，因此该响应可被解释为自然纹理的局部异常，而非内容编辑。c2（[145, 947, 324, 1000]）位于鼠标垫边缘，该区域为鼠标垫的黑色背景与蓝色边框，属于图像内容，无可见编辑痕迹。TruFor 的响应（0.856，区域响应明显）与该区域的边框结构相符，无具体物体、边界或文字能解释其位置和形状，因此该响应可被解释为边框结构的局部异常，而非内容编辑。两个候选均未达到强候选标准（TruFor 强候选需区域响应≥0.75 且同区可靠性≥0.60），且无具体结构能解释其位置和形状，故无法支持局部 Tampered。PROBE 的低档分数支持整图为 Real，TruFor 的弱响应不支持局部 Tampered，二者无冲突。结论：整图为 Real，局部未发现足够证据支持编辑，故为 Not tampered。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["probe", "trufor"], "report": "整图AI生成判别分数极低（0.0003），支持真实；局部编辑检测分数弱（0.16），无强候选或可解释结构，支持未编辑。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:coverage_review+closing_gap`（msg#5）：

```text
[System: LAST CHECK（同一份结案的复核意见）
LAST CHECK（深判结案补测复核）：你的结案以“trufor、pim 尚未调用/未测量”作为 Uncertain 的主要原因，但该工具仍在本次会话中可用，预算也允许。若你认为它能补足这个缺口，请先做一次补测；若你认为它不适用或补测不会实质改变结论，请明确说明理由。若要补测：只输出一个对应的 <call_x>，不要同时给 verdict。若仍要结案：不要只写“未调用”；说明该测量为何不会改变结论，或它为何不能回答当前问题。最终结论仍由你决定。
LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Uncertain，但本会话没有局部能力的有效测量，而局部工具仍可调用：<call_trufor>、<call_pim>。请先输出一个局部 <call_x> 再结案；一位局部工具有效测量即可覆盖局部问题，不要求全部调用。调用后若低分/无高响应，局部写 Not tampered；若有同区域高响应，按内容变化写 Tampered。不要在没有局部测量时把 Uncertain 当作已调查；整图 AI-generated 不会使局部变成 Not applicable。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.1605（图级异常信号很弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.654（区域响应中等），同区可靠性 0.451（中等），bbox [484, 776, 624, 958]，占全图 1.5%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。复核后新增/更新候选：c2（bbox [145, 947, 324, 1000]，来源 trufor，平均响应 0.855996，同区可靠性 0.334039）；c3（bbox [492, 540, 500, 571]，来源 trufor，平均响应 0.517945，同区可靠性 0.748333）。这些候选只是证据引用，不是标签；仍按上述同区证据原则判断，不要求两位专家同时响应。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `certainty_check`（msg#12）：

```text
[System: 结论字段检查：certainty 与总体标签不一致。certainty must be null when the overall verdict is Uncertain。
- 总体 verdict=Uncertain 时，certainty 必须为 null；High/Medium/Low 只用于 Real/Fake，不能表示“对弃权的把握”。
- 请保留你的证据判断，用 <reasoning> 简要说明后重新输出 <verdict>（不要再调用工具）：若仍是 Uncertain，certainty 写 null；若改为 Real/Fake，再按该结论给出 High/Medium/Low。
- 不要为了让字段合法而改变证据结论；也不要另写一个 confidence。]
```

**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1', 'c2', 'c3']，last_check_kinds=['closing_gap', 'coverage_review']（完整 instruction 见 JSON 与报告代码定位）

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 0.1605（图级异常信号很弱）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.654（区域响应中等），同区可靠性 0.451（中等），bbox [484, 776, 624, 958]，占全图 1.5%。另有 2 个自有候选。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `last_check:candidate_exclusion`（msg#9）：

```text
[System: LAST CHECK（深判 Not tampered 候选复核）：你准备判定局部无编辑，但以下高响应候选没有得到同区域的排除依据：c1（bbox [484, 776, 624, 958]，来源 trufor，可靠性 0.451409）；c2（bbox [145, 947, 324, 1000]，来源 trufor，可靠性 0.334039）。PROBE 是整图证据，服务于唯一的总体真伪 verdict。原始分数按五档阅读：[0,0.2) 大幅减弱整图 AI 生成嫌疑；[0.2,0.4) 减弱整图 AI 生成嫌疑；[0.4,0.6) 接近判别阈值，只提供较弱方向信号；[0.6,0.8) 增强整图 AI 生成嫌疑；[0.8,1] 大幅增强整图 AI 生成嫌疑。足够强的分数可支持总体 Fake；低档只减弱生成嫌疑，不单独建立总体 Real，也不排除局部编辑。画面自然或局部低分不能压过强全局分数。PROBE 不判断局部编辑，也不是单独的“整图 AI 生成”字段。先根据局部专家证据和同区原图判断局部。阅读每个候选的预计算字段 `strong_candidate`、`strength_basis`、`response_band`、`reliability_band` 以及 `per_source` 中各专家自己的数值；不得把一个专家的响应或可靠性挪给另一个专家。`strong_candidate` 是证据强度标记，不是标签：TruFor 强候选 = 其自有区域平均响应≥0.75 且同区可靠性≥0.60；PIM 强候选 = 其自有区域平均响应≥0.90（PIM 没有可靠性图，高响应不等同于高可靠性）。证据充分性：（1）TruFor 强响应且同区可靠性高、没有具体同区反证时，可独立支持局部 Tampered 及候选框，无需先肉眼看出改了什么或确定编辑手法；（2）TruFor 响应较高但同区可靠性中低时，应结合原图内容、响应位置与形状、区域结构及其他专家结果综合判断，不能把响应强度直接等同于高可靠性；（3）PIM 独立强响应是重要的局部异常证据；PIM 无可靠性图，应结合响应区域、空间分布、原图内容和其他可见证据判断，证据充分时 PIM 可独立支持局部 Tampered，不要求必须由 TruFor 确认；（4）TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；（5）PIM 未在原复核区域复现异常时，只说明缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据；（6）两位专家在不同区域产生响应时，分别评价每个区域，不得写成同区互证；（7）没有找到自然结构解释，本身不能把弱证据升级为强证据。若候选判断是“支持编辑”，局部标签必须 Tampered，且总体 verdict 必须是 Fake，不能因为看不出内容变化而保留局部 Uncertain。“看起来自然”不足以否决这组证据，泛泛的自然背景/纹理也不是具体反证。只说出场景类别（背景、树木、草地、天空、纹理）不算具体结构；必须指出与热区位置和形状吻合的具体物体、边界或文字。可靠性低、证据不足或结合现有证据后疑点仍未解决时，局部可以保留 Uncertain。若候选正好是可见水印等非内容结构，只把这个候选标为“可解释”并排除该候选；水印例外只适用于可见水印的具体位置和形状确实解释该处热区的情况，其他候选仍逐项独立判断。非内容结构只指可见水印、logo、时间戳、边框或 UI 叠加；自然背景、树木、草地、天空、地形和纹理属于图像内容，不是非内容结构，不能套用水印例外。水印例外只对该候选覆盖强同区规则；它不清除其他候选，也不能单独把整个局部标签定为 Not tampered。只有所有 material 候选都被解释，或没有候选支持编辑时，局部才判 Not tampered。局部 Tampered 不推出整图 AI-generated；总体真伪只写一次，由全部证据合成。PROBE 高档增强整图 AI 生成嫌疑，足够强时可支持总体 Fake；低档减弱生成嫌疑，但不单独建立总体 Real，也不排除局部编辑。不要仅因 PROBE 未校准或不定位就把总体写成 Uncertain；若保留 Uncertain，要写出具体原图反证或个案适用性疑点。“看起来自然”本身不足以推翻 PROBE。最终总体标签由模型决定；控制器把它填入兼容的 whole_image_generation 字段。 当前没有适用的可调用局部工具或预算不足，本轮不要输出工具调用；请逐项具体说明这些候选为何不影响局部结论或哪个具体结构能解释该热区。最终结论仍由你决定。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D round 0: types=['candidate_exclusion'] source={'verdict': 'Real', 'local_manipulation': 'Not tampered'} action=rewrite_verdict allowed_retest=False next=Real/Not tampered
- G round 0: types=['closing_gap', 'coverage_review'] source={'verdict': 'Uncertain', 'local_manipulation': 'Uncertain'} action=retest called=['trufor'] next=Uncertain/Uncertain

---

### 33. `columbia__canonxt_kodakdcs330_sub_01__edited`

- order=186；batch=4；dataset=Columbia；真值：总体 `Fake` / 局部 `Tampered`
- 路径：D `probe→trufor`；G `probe→trufor`（same_path）
- 终裁结果：D `Fake/Tampered`（首裁 `Fake/Tampered`，D 各轮 `Fake/Tampered -> Fake/Tampered`）
- G 首裁 `Real/Not tampered`；G 各轮 `Real/Not tampered -> Real/Uncertain`；G 总体结果 `error` / 局部 `active_abstain`
- 首裁前 G 已执行调用：`probe`；首裁前局部调用：`无`；首裁时投递图片数（trace `images_attached`）=1；G 各轮 images_attached=[1, 1, 1, 4]；D 各轮=[4, 4]
- 专家证据：PROBE D/G `0.002239` / `0.002239`（相等=True，证据 JSON base 相等=True，图片 hash 相同=True）；TruFor 图级分数 D/G `0.999958` / `0.999958`，候选数=1，any_strong=True，证据 JSON 去 hint 后相等=True，差异键=['candidate_followup_hint']，图片 hash 相同=True
  - TruFor 主要候选：`c1` bbox=[204,39,792,277] 响应=0.995495，可靠性=0.985927，strong_candidate=True（区域响应达到强档要求，同区可靠性达到强档要求），area=0.109815
  - TruFor map_metrics：has_high=True，peak=1.0000，high_fraction=0.10981467918113426
  - G 的 TruFor 证据包是否含 `candidate_followup_hint`：True；D 是否含：False；G PIM 调用：False（类别=N/A，own候选数=0，strong=None，merged same-region=0，PIM候选hint=False）
- 根因主类：**A3 — A3 强候选被画面自然否定**（子类：A3 编辑图强候选被否定）
- G 终裁推理标记：evidence_insufficient_mentioned
- D 终裁推理标记：无

**D 首裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 整图真伪分数 0.0022（低档，大幅减弱 AI 生成嫌疑），支持整体为 Real。但 TruFor 局部编辑检测分数 0.9999（图级异常信号很强），其自有候选 c1 在 [204, 39, 792, 277] 区域响应 0.995（区域响应很强）、同区可靠性 0.986（高），且该区域原图内容为一个黄色橡皮鸭、绿色胶带座和红色“Springer”垫片，无可见水印、logo、时间戳、边框或文字结构能解释该热区位置与形状。因此，该高响应热区无法被原图内容结构解释，且无其他专家（PIM）在该区域提供独立支持或反证，故该候选应被采纳为局部编辑证据。根据规则，当 TruFor 自有区域强异常且同区可靠性高，且无具体同区反证时，可独立支持局部 Tampered。由于局部 Tampered 时总体 verdict 必须为 Fake，而 PROBE 低档分数不否定局部编辑，故整体结论为 Fake。证据链完整：PROBE 低档支持 Real，但 TruFor 强异常候选 c1 无法被原图结构解释，且无其他专家复现或反证，故局部 Tampered 成立，从而整体 Fake。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [204, 39, 792, 277], "reason": "TruFor 检测到该区域异常响应（0.995）且可靠性高（0.986），原图无可见结构可解释该热区位置与形状，故支持局部编辑", "evidence": ["E-25eead93e2"]}], "certainty": "High", "primary_evidence": ["E-25eead93e2"], "report": "图像整体为真实拍摄（PROBE 低档），但局部区域（[204,39,792,277]）存在高响应异常且可靠性高，原图无结构可解释，故判定为局部编辑，整体为假。"}
</verdict>
```

**D 首裁 report**：图像整体为真实拍摄（PROBE 低档），但局部区域（[204,39,792,277]）存在高响应异常且可靠性高，原图无结构可解释，故判定为局部编辑，整体为假。

**G 首裁 MLLM 输出（原文，首裁前已执行 probe）**

```text
<reasoning>
PROBE 已测量整图真伪，其原始分数为 0.002239，位于 [0.0, 0.2) 低档，方向为 Real，显著减弱整图 AI 生成嫌疑。该分数未校准，不能直接作为概率，但其低值支持图像为真实拍摄。图像中无明显局部编辑迹象，视觉上自然，无拼接、重绘或替换痕迹。由于 PROBE 低分支持 Real，且无局部编辑证据，无需调用 trufor 或 pim 进行局部检查。整体证据指向真实拍摄，无局部编辑嫌疑。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Not tampered", "suspicious_regions": [], "certainty": "High", "primary_evidence": ["E-823dc85902"], "report": "图像整体为真实拍摄，无局部编辑痕迹，PROBE 低分支持真实，局部无编辑证据。"}
</verdict>
```

**G 终裁 MLLM 输出（原文）**

```text
<reasoning>
TruFor 已测量局部编辑，其主要候选 c1 在区域 [204, 39, 792, 277] 显示强异常响应（0.995）和高可靠性（0.986），该区域覆盖原图 11.0%。原图内容显示该区域为橡皮鸭玩具、胶带座和“Springer”字样，这些是真实物体，无可见的拼接、重绘或替换痕迹。强响应与高可靠性表明该区域存在局部编辑嫌疑，但原图内容未显示任何编辑痕迹，且无具体结构（如水印、logo、文字或已有物体边界）能解释该热区的位置和形状。因此，该候选无法被解释，且无其他证据支持局部编辑，局部应判 Uncertain。PROBE 低分支持整图真实，但局部编辑仍需独立判断，且当前证据不足以支持局部 Tampered。总体 verdict 保持 Real，因整图真伪由 PROBE 决定，且局部编辑未被证实。
</reasoning>
<verdict>
{"verdict": "Real", "local_manipulation": "Uncertain", "suspicious_regions": [], "certainty": "Medium", "primary_evidence": ["E-823dc85902", "E-25eead93e2"], "report": "整图真伪由 PROBE 低分支持 Real，局部编辑由 TruFor 强响应候选 c1 提供，但原图内容未显示编辑痕迹，且无具体结构解释热区，故局部判 Uncertain。"}
</verdict>
```

**D 终裁 MLLM 输出（原文）**

```text
<reasoning>
PROBE 整图真伪分数 0.0022（低档，大幅减弱 AI 生成嫌疑），支持整体为 Real。TruFor 局部编辑检测分数 0.9999（图级异常信号很强），其自有候选 c1 在 [204, 39, 792, 277] 区域响应 0.995（区域响应很强）、同区可靠性 0.986（高），且该区域原图内容为一个黄色橡皮鸭、绿色胶带座和红色“Springer”垫片，无可见水印、logo、时间戳、边框或文字结构能解释该热区位置与形状。PIM 未在本会话返回任何测量，故无同区支持或反证。根据规则，当 TruFor 自有区域强异常且同区可靠性高，且无具体同区反证时，可独立支持局部 Tampered。由于局部 Tampered 时总体 verdict 必须为 Fake，而 PROBE 低档分数不否定局部编辑，故整体结论为 Fake。
</reasoning>
<verdict>
{"verdict": "Fake", "local_manipulation": "Tampered", "suspicious_regions": [{"bbox": [204, 39, 792, 277], "reason": "TruFor 检测到该区域异常响应（0.995）且可靠性高（0.986），原图无可见结构可解释该热区位置与形状，故支持局部编辑", "evidence": ["E-25eead93e2"]}], "certainty": "High", "primary_evidence": ["E-25eead93e2"], "report": "图像整体为真实拍摄（PROBE 低档），但局部区域（[204,39,792,277]）存在高响应异常且可靠性高，原图无结构可解释，故判定为局部编辑，整体为假。"}
</verdict>
```

**控制器反馈与提示原文（按对话顺序；state 状态消息见 JSON，下列保留 LAST CHECK 与局部/候选提示原文）**

- `last_check:coverage_review`（msg#5）：

```text
[System: LAST CHECK（深判证据覆盖复核）：以下分项、总体标签关系或措辞没有得到本会话的测量支持。请保留由证据支持的总体结论，修正这些分项/措辞后，用 <reasoning> 简要说明并重新输出 <verdict>。若确有尚未测量的能力工具且它能回答该缺口，只输出一个 <call_x>；同一能力的多个工具只要求至少一位有有效测量，不要求全部调用；任何一轮都不要同时给调用和 verdict，也不要伪造工具分数。
- local_manipulation=Not tampered，但本会话没有局部能力的有效测量。可用的局部工具：<call_trufor>、<call_pim>。请先调用其中一位（只输出一个 <call_x>）；局部问题未测时应写 Uncertain。一位局部工具有效测量即可覆盖局部问题，不要求把同类工具全部调用一遍；若跳过另一位，说明它能补充什么、为什么本案可以跳过。调用后若局部高分且同区域有高响应，局部写 Tampered 并说明响应区域与内容；若低分/无高响应，局部写 Not tampered（不是 Not applicable）。总体真伪由唯一的 overall verdict 回答；局部 Tampered 时总体必须是 Fake。
如果某维确实无法测量，如实写 Uncertain 并说明是工具失败、未调用还是没有适用工具；不要为了保持原结论而编造测量。]
```
- `local_followup_hint`（msg#9）：

```text
[System: 局部证据复核提示：当前局部工具已返回对齐的原图/异常图（以及可用时的可靠性图）。如果你在同一区域看到具体疑点（物体、接缝、背景或文字），而该工具在该处可靠性低、覆盖不足或定位不清，可以调用另一位局部专家复核：`pim`。疑点是否值得补测由你判断；若现有证据已足够，可继续。]
```
- `deep_local_hint`（msg#10）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 1.0000（图级异常信号很强）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.995（区域响应很强），同区可靠性 0.986（高），bbox [204, 39, 792, 277]，占全图 11.0%。本次没有其他已测局部专家的自有候选，不能声称两位同区。本次为复核后返回，主要候选同上。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```

**G 的 TruFor 证据包内嵌 `candidate_followup_hint` 摘要**：reason=local_candidate_after_last_check，candidate_ids=['c1']，last_check_kinds=['coverage_review']（完整 instruction 见 JSON 与报告代码定位）

**D 控制器复核反馈/更正（LAST CHECK 等原文）**

- `deep_local_hint`（msg#7）：

```text
[System: 深判局部证据提示：本次 `trufor` 图级异常分数 1.0000（图级异常信号很强）。本次 `trufor` 返回主要候选（本专家自有）c1 · TruFor：响应 0.995（区域响应很强），同区可靠性 0.986（高），bbox [204, 39, 792, 277]，占全图 11.0%。本次没有其他已测局部专家的自有候选，不能声称两位同区。分数、响应和可靠性分档只用于解释专家证据；最终裁决由你结合原图和具体反证作出，不能把分档当作标签。候选已带有预计算字段 strong_candidate 与 strength_basis，不要自行编造阈值。强候选只是证据强度标记，不直接决定标签：TruFor 自有区域强异常且同区可靠性高时，没有具体同区反证，一位专家即可支持局部 Tampered、总体 Fake；TruFor 响应高但同区可靠性中低时，应结合原图、响应位置/形状、区域结构及其他专家结果综合判断。PIM 无独立可靠性图，高响应不等同于高可靠性；PIM 强响应（自有区域响应≥0.90）是重要局部异常证据，结合响应区域、空间分布、原图内容及其他可见证据，可独立支持 Tampered，不要求必须双专家确认。TruFor 与 PIM 在同一区域都提供有效自有响应时，可相互印证；不同区域的响应必须分别评价，不得写成同区互证或同区共同增强。PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据。非强候选仍可结合其他有效证据支持 Tampered，但须说明具体依据；没有找到自然结构解释本身不能把弱证据升级为强证据。TruFor 图级分数偏低时，仍要检查具体候选的响应位置、同区可靠性和原图内容。两位专家的热区重叠只说明响应指向同一区域，还要看该区域是内容编辑、水印还是已有结构；排除时说明原图中哪个结构能解释热区的位置和形状。对影响裁决的候选，写清原图是什么区域、专家测到了什么、为什么采纳或排除。具体内容区域有充分专家证据时，即使肉眼看不出修改过程，也可以判局部 Tampered；无需编造可见痕迹或编辑手法。不能把“生成过程/生成纹理/画面自然”当作解释热区的具体同区结构；强自有候选（TruFor，区域响应明显/很强且同区可靠性较高/高）若无法指出原图中的具体物体、边界、文字或水印，应支持局部 Tampered。若确有可见水印、logo、时间戳、边框、文字或已有物体边界能解释热区的位置和形状，仍可按该结构排除。总体 verdict 是唯一的整图真伪判断；PROBE 强档增强整图 AI 生成嫌疑，可支持总体 Fake，不等同于“整图由 AI 生成”；低档只减弱生成嫌疑，也不排除局部篡改。PROBE 足以支持总体 Fake 时，局部编辑仍要独立判断；若仍有具体疑点且另一位局部专家可能改变局部结论，由你决定是否补测。结案理由引用最新工具状态，明确区分「已测但证据有限」和「未调用」。若要排除强响应，请说明原图中哪个具体结构能解释热区的位置、形状和范围；若仍有具体疑点，由你决定补测或判 Uncertain。总体 Fake、整图 AI 生成或水印本身都不能推出局部 Tampered；局部 Tampered 必须由局部工具的自有候选和对应区域的原图内容证据支持。PIM 没有图级分数不等于没有局部证据；其热图仍须按实际响应区域的内容及其他可见证据判断，不能以“无图级分数”为由跳过，也不能因 PIM 未在请求区域复现就自动否定 TruFor 的独立证据。本轮必须在 verdict 中明确回答主要自有候选 c1：采纳则 local_manipulation=Tampered；排除则写出原图中能解释其位置和形状的具体结构；若不能采纳也不能排除，判 Uncertain 并说明缺少什么。不得只写“局部无证据支持”。]
```
- `evidence_citation_check`（msg#9）：

```text
[System: 你的结论引用了本会话不存在的证据：fabricated_value。已执行的专家/工具：probe（E-823dc85902；condition_metadata.region_area_ratio=1, raw_metric=0.002239, strength=0.0022）；trufor（E-25eead93e2；candidate_regions.c1.area_fraction=0.109815, candidate_regions.c1.area_percent=10.98, candidate_regions.c1.bbox.xmax=277, candidate_regions.c1.bbox.xmin=39, candidate_regions.c1.bbox.ymax=792, candidate_regions.c1.bbox.ymin=204, candidate_regions.c1.high_response_pixels=97157, candidate_regions.c1.mean_response=0.995495, candidate_regions.c1.per_source.trufor.area_fraction=0.109815, candidate_regions.c1.per_source.trufor.bbox.xmax=277, candidate_regions.c1.per_source.trufor.bbox.xmin=39, candidate_regions.c1.per_source.trufor.bbox.ymax=792, candidate_regions.c1.per_source.trufor.bbox.ymin=204, candidate_regions.c1.per_source.trufor.high_response_pixels=97157, candidate_regions.c1.per_source.trufor.mean_response=0.995495, candidate_regions.c1.per_source.trufor.reliability=0.985927, candidate_regions.c1.rank_score=0.32989, candidate_regions.c1.reliability=0.985927, condition_metadata.region_area_ratio=1, raw_metric=0.999958, strength=1）；本会话未执行的专家/工具：（无）。“但 TruFor 局部编辑检测分数 0.9999（图级异常信号很强）…”（句子给出的数值在本会话的任何 token 中都不存在）。请只使用上面“已执行”的专家返回过的数值重写结论；如果这些测量不足以判定，就如实说明还缺什么测量，不要为任何未执行的专家编造结果、也不要引用任何 token 里没有的数值，不要自行编造不存在的强档规则或阈值。]
[System: 同区证据引用核对：你的结论把两位局部专家写成同一区域的一致支持，但候选证据不支持这个引用。
- c1 [204, 39, 792, 277] 只有 TruFor 来源（E-25eead93e2）；当前候选证据未确认 c1 与 PIM 热区有足够的热区重叠（overlap 为空/0）。两位都已调用或 PIM 在请求框内有响应，不能代替热区交集。
请分别说明 TruFor 和 PIM 各自在哪一区域测到了什么；只有实际热区交集才能写成同区一致支持。单专家证据仍可独立支持结案，不要把另一位专家的不同热区借给该候选。请输出简短的 <reasoning> 和完整的 <verdict>；也接受结构完整、可解析的裸 <verdict>。不要再调用专家；最终标签由你决定。]
```
- `format_rewrite`（msg#10）：

```text
[System: 结案输出格式：本轮只重写裁决，请输出简短的 <reasoning> 和完整的 <verdict>；如果直接返回结构完整、可解析的裸 <verdict> 也可以接受。不要输出 <call_*>，不要调用任何专家。]
```

**D/G 复核轮次与动作（审计元数据摘要）**

- D：无复核轮次。
- G round 0: types=['coverage_review'] source={'verdict': 'Real', 'local_manipulation': 'Not tampered'} action=retest called=['trufor'] next=Real/Uncertain

---
