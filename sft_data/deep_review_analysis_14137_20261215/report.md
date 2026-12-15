# §14.137 局部证据采纳与 PIM 复核专项分析报告

- 分支：`codex/deep-review-preserve-coverage`（HEAD `166a9140`，未合并 main）
- 分析日期：2026-12-15
- 数据来源：§14.130 A（`sft_data/deep_base_14130_20261214/F60`）与 §14.136 C（`sft_data/deep_review_preserve_coverage_14136_20261215`）已有真实运行 records/traces/专家图；离线读取既有 TruFor/PIM 原始缓存 map；AutoSplice 真值 mask 仅用于离线判断定位，不进入模型输入。
- 边界：本轮仅离线分析和审核材料整理；**未修改运行时代码、提示词、专家阈值或控制器规则；未补跑模型；未做强判/SFT；未合并 main。**

配套交付：
- 审核 HTML 入口：`sft_data/deep_review_analysis_14137_20261215/index.html`
- 17 次 PIM 贡献表：`pim_17_contributions.md` / `.csv` / `.json`
- 机器可读数据：`analysis_data_14137.json`
- 图像资产：`assets/`（HTML 全部使用相对路径）

---

## 0. 结论摘要（六个问题的直接回答）

1. **两个新增局部误报是否由本轮权限修复代码缺陷造成？**
   **不是权限判定函数本身实现错误，但属于本轮权限放开直接触发的控制流回归。** A/C 在 §14.130→§14.136 的两个新误报（MNW 0879、MNW Firefly 20aff4）前 4 次模型输出逐字相同，均为 TruFor 后判 `Fake/Tampered`（c1 均未达强档）。A 在 call4 进入 local_closing 的 rewrite-only（final 模式），模型按明确反馈 `TruFor需响应≥0.75且同区可靠性≥0.60` 降级为 `Uncertain`；C 的新权限判定 `_review_permission_decision` 依设计将“实质候选强度疑点+可调用 pim+有预算”判为 normal，允许补测。补测 PIM 后：
   - 0879：PIM c4 [394,375,475,403] 响应 0.549，与 TruFor c1-c3 无交叠；模型也正确写出“c4 不支持 Tampered”，却仍保留 `Tampered`。控制器 `local_closing_check_sent` 是一次性标志（`state_machine/controller.py:1978,3311`），补测后不再复核强档，最终接受 `strong_candidate_count=0` 的 `Fake/Tampered`（审计 `no_strong_candidate_but_final_tampered=true`）。
   - Firefly：模型请求 PIM 看 c1（脸部区域），PIM 请求框内实测 mean 0.0129 / max 0.0353 / 高响应像素 0，实际只在无关左下臂部 c4 给出 0.925（PIM-only 强档，`_candidate_is_strong` 中 `pim-only≥0.90` 规则为 main 既有、非本轮新增）。模型把 c1（0.708/0.396，非强档）和 c4 拼成“两位专家均支持 Tampered”；控制器随后一次性 `evidence_check` 正确报出 `fabricated_value` 与 `same_region_citation`（c4 仅 PIM、c1 无 PIM 交叠），但模型 call6 原样重复，最终仍接受 `evidence_check.status=failed / correction_incomplete=evidence_reference_failed`。
   因此：**权限分类器与 final 拒调用实现正确、0 冲突/0 违规；但新允许的补测路径暴露并触发了 main 既有缺陷（local_closing 一次性、PIM-only 强档与 prompt 矛盾、证据校验仅建议不阻断），直接造成相对 A 的 2 个新 FP。若要求相对 main 不回退，不建议原样合入。**

2. **两张真 Tampered 图的强专家证据为何未采纳（44747e、41587e）？**
   两例 A/C 的 4 次模型输出逐字相同，说明并非 §14.136 权限改动引入。TruFor 强候选 c1 均准确覆盖真值编辑区域且可靠性高（44747：0.903/0.814，契约 bbox IoU 0.805、rect 与 mask 像素 IoU 0.607、TruFor 高响应 mask 与 truth mask IoU 0.716；41587：0.877/0.777，bbox IoU 0.660、像素 IoU 0.616、高响应 mask IoU 0.687）。模型在 reasoning 中明确读到并写出“响应强/可靠性高”，却以“红熊猫自然形态/黄色出租车车头自然图像内容”推翻，同时自相矛盾地写“无具体结构能解释热区”“响应应被排除”。离线对照真实原图：44747 是整只动物替换（北极熊→红熊猫），41587 是整辆车替换（白/银色轿车→黄色出租车），并非自然同源内容；模型未考虑“整个对象被拼接/替换/重绘”，把“看起来自然”和笼统场景/物种名当作排除依据，违背 prompt「看起来自然不足以否决」「说明排除必须给出与热区位置形状吻合的具体结构；不能采纳也不能排除时应判 Uncertain」。此外：
   - 两例 `candidate_exclusion` 复核均未触发：`_candidate_explained` 的 `_EXCLUSION_BASIS`（`controller.py:696`）包含“自然纹理/边缘/阴影/背景”等宽泛词，模型句中出现即算已解释；`_candidate_policy_gap`（`:801`）的 strong 条件要求真实 TruFor/PIM overlap，而这两例未调用 PIM、只有 TruFor 强候选，所以不满足。结果 `related_review_rounds=[]`、`unfinished_local_investigation_direct_close=false`。
   - 41587 的审计启发式 `specific_rule_hit=true` 是假阳性：模型句中是“无任何可见水印、logo、时间戳、边框、文字”，`_candidate_has_specific_exclusion` 的否定窗口只覆盖“无/没有/未见/未发现/不存在+个别副词”，识别不了“无任何可见”，把被否定的词当成排除依据；仅影响审计字段，不改变行为。
   - 证据投递：两例都把模型可见裁剪渲染成很小缩略图（44747 内容 71×75 px 位于 280×171 画布；41587 内容 70×92 px 位于 297×170 画布），原始图本身只有 384×256/455×256，且无候选框叠加；模型很难从低分辨率缩略图辨别替换边界。原图 PIM 在收结时仍可调用（`callable_local_tools_at_close=['pim']`），但两例均未调用，模型也未给出“PIM 为什么不能实质解决剩余疑点”的充分跳过理由，控制器没有强制 gate。
   结论归因：**主要是模型对强候选规则的错误推理/拒绝采信（主语义错误）+ 控制器 candidate_exclusion 不覆盖“强 TruFor 单专家候选被 Not tampered 拒绝”的规则缺陷 + 低分辨率裁剪投递；不是 TruFor 定位错误（专家已命中真值），也不是 §14.136 权限改动。**

3. **当前系统中 PIM 实际提供多少有效增量？**
   17 次 PIM（原有 9 + 新增 8）分类：**纠正错误 0；补充有效证据 3（016 edited、045 edited、081 edited）；增强原有判断 2（e283 Real、0808）；未提供有效增量 8；引入误导证据 4（Columbia04 authentic、026 bird original、Glide、Firefly 20aff4）。**
   - 新增 8：补充有效证据 2（045e、081e）、增强原有判断 1（0808）、未提供有效增量 3（0879、016 original、024e）、引入误导证据 2（Firefly、Columbia04）、纠正错误 0。
   - **零次纠正错误；4/17 被用来支持错误结论或错误依据；17 次中仅 3 次提供了真正有价值的新证据（其中 045e 因 PIM-only 0.731<0.90、未同区合并而未被采纳，最终仍漏检 Uncertain）；模型在 6 个带请求框的 PIM 调用中，5 个请求框内 PIM 高响应为 0（仅 081e 请求 c1 内高响应 80.4%），PIM 实际热点经常换址，模型却仍常将其挪作确认。** 当前系统 PIM 的净增量偏负（4 误导 vs 3 有效补充，且直接参与 2 个新 FP 的维持/回退）。

4. **§14.136 是否适合直接合入 main？**
   **不建议“无条件直接合入”。** §14.136 权限修复的工程目标达成（复核冲突 5→0、覆盖 60/60、局部 T 10/18、PIM 17、局部覆盖恢复、强候选采纳上升、prompt/权限一致性良好），但相对 main §14.130 出现总体 53→52、真图 FP 2→3、局部 FP 4→6 的回退，其中两个新 FP 正是由补测权限与未修复 gate 的交互触发。建议：若 main 基线不允许回退，先做最小工程修复（见问题 5）并回归这 4 例 + 17 PIM 例 + 60 图，或至少验证 `local_closing` 补测后复检、PIM-only 强档一致性和 evidence_check 失败阻断后，再合 main；如果仅作为研究分支保留并接受该代价，需用户明确批准。

5. **哪些问题需工程修复，哪些留给后续 SFT？**
   - **工程修复（规则/控制流/投递，优先级高）**：① 补测后重跑候选强档/结案校验（取消 `local_closing_check_sent` 一次性或让 PIM retest 后重新触发 gate；不得接受“无强候选却 Tampered”）；② 对齐 PIM-only 强档规则：`_candidate_is_strong` 的 `pim-only≥0.90`、LAST CHECK 反馈“PIM-only 需响应≥0.90”与 system prompt 规则 14“PIM-only 无可靠性未解释热点支持 Uncertain”、CANDIDATE_EVIDENCE_POLICY“TruFor 强+可靠性高+PIM同区重叠才直接 Tampered”互相冲突；③ `evidence_check` 失败（fabricated_value/same_region_citation 改正不完整）不能仅记录 failed 后接受原标签；④ `candidate_exclusion`/`_candidate_policy_gap` 覆盖“强 TruFor 单专家候选被 Not tampered 拒绝且无具体匹配结构”的情况，收窄自然词汇排除依据、修否定词启发式；⑤ 投递对齐：启用/改造 `FORENSIC_EVIDENCE_PRESENTATION=aligned_pim` 或等价逻辑，把 PIM 请求框内实际响应（mean/max/高响应像素）、PIM 实际热点与 TruFor 在同区的交叉统计显式送入模型；⑥ 同区合并用连通域 mask IoU≥0.20 会把“大 PIM 连通域包含小 TruFor 连通域”判为不同区（Imagen4 覆盖 c2 90.7%/c3 99.1%，045 覆盖 c1 23.2% 均未合并），应增加 containment/overlap-fraction 判定并修正“无同区交叠”绝对措辞；⑦ 候选裁剪投递：deep 模式忽略模型 bbox（`region_arg=None`）且小图裁剪只占画布小角落、无候选框叠加，建议候选居中放大+全图上下文 inset+框叠加。
   - **留给后续 SFT（模型能力/稳定性）**：不编造阈值（“可靠性中等>0.3”）、严格应用显式强档、不以“自然形态/自然内容”替代具体结构反证、考虑整对象替换/重绘、区分“无法解释”与“足以支持 Tampered”、拒绝“无法解释却判 Not tampered”的自相矛盾、不把 PIM-only 异地热点当双专家确认、PIM 请求框无响应时如实报告而非改口、复核/证据纠错反馈后真正改写、工具已测后不再写“未测量”、跳过可调用 PIM 时给出具体理由、水印例外与自然内容的边界。工程修复可先止血，但模型语义错误不能靠 prompt 堆叠根治，需要 SFT 正负轨迹。

6. **具体 SFT 训练数据建议（含高价值正/负配对轨迹）**
   见 §5.4，建议优先制作以下配对（完整多轮轨迹：原图+匿名证据图+证据 JSON+LAST CHECK/证据校验反馈+逐轮 reasoning/verdict）：
   - 强候选正例：44747e、41587e（看到 0.90/0.81、0.88/0.78 强候选，正确判 Tampered/Fake，说明自然外观不是反证、不能因看不出改法拒绝，若不能排除则不得 Not tampered）；
   - 强候选负例/水印例外：016 original（Imagen 水印解释 c1 → Not tampered）、026 original（右下真实编辑/水印误报边界）、081e（c2 水印正确排除，但 c1 内容区同区支持 → Tampered），训练“具体结构解释才可排除，且逐候选独立判定”；
   - 同区/异地 PIM 对比：081e/016e（PIM 与 TruFor 真正同区，可作支持）vs Firefly 20aff4（请求 c1 内 PIM 为 0，实际 c4 0.925 PIM-only 在臂部；不得跨区拼接，PIM-only 未解释不定 Tampered）vs 026 original（PIM 与 TruFor 强候选同区但实为水印/自然误报，训练对双专家同区误报的核验）；
   - 阈值/降级反例：0879（TruFor 0.765/0.410 非强档，PIM 0.549 无关，正确 Uncertain/不因 >0.3 发明阈值；配 A 的修正轨迹与 C 的错误轨迹对）；
   - PIM 阴性/弱响应轨迹：51724、67476、Seedream、Imagen4、0824、0808、e283（正确报告请求框无响应/异地热点，不改变结论或维持 Uncertain，不把 PIM-only <0.90 当强档）；
   - 045e（PIM 命中真值但 0.731 未达强档，当前规则维持 Uncertain 的“规则一致困难例”与若规则调整后的目标轨迹分别保存，避免混标）。
   建议按机制分组划分 train/val/test，硬负例聚焦强 TruFor 单专家、跨区 PIM、阈值编造、水印 vs 自然结构、纠错不服从、stale tool-status；用 4 焦点案例+17 PIM 例+留出集评测。

---

## 1. 一、新增局部误报分析（§14.136 vs §14.130）

### 1.1 MNW DIV2K 0879（真值 Real / Not tampered；A Real/Uncertain → C Fake/Tampered）

**图像与候选（坐标均为原图归一化 1000 `[ymin, xmin, ymax, xmax]`）**

| 候选 | 来源 | bbox | 区域响应/可靠性 | 面积 | 原图实际内容 | 是否入最终 suspicious_regions |
|---|---|---|---:|---:|---|---|
| c1 | TruFor | [782,492,861,535] | 0.764541 / 0.409908（非强档：可靠性<0.60） | 0.28% | 中央正门黑色雕花门扇（格纹门板/门框浮雕） | C 是（唯一；A 否） |
| c2 | TruFor | [786,392,824,423] | 0.690106 / 0.286408 | 0.08% | 左侧黑色雕花门扇上部 | 否 |
| c3 | TruFor | [871,418,901,451] | 0.775421 / 0.230788 | 0.06% | 前景纪念品摊位/遮阳伞与行人 | 否 |
| c4 | PIM | [394,375,475,403] | 0.549484 / 无可靠性 | 0.12% | 左侧小穹顶与主穹顶间蓝天、缆线及建筑边缘 | 否 |

图：`assets/0879_original_annotated.jpg`、`0879_trufor_anomaly_full.jpg`、`0879_trufor_reliability_full.jpg`、`0879_pim_anomaly_full.jpg`、`0879_crop_c1..c4.png`、模型实收图 `0879_model_visible_trufor_*`、`0879_model_visible_pim_*`。

**PIM 实际响应 vs 原 TruFor 候选（离线核对缓存 map）**
- 0879 调用 PIM 时标签为 `<call_pim></call_pim>`，未指定请求框。
- PIM 实际高响应 bbox [362,122,996,417]，峰值 0.7098（峰值位置 [448,379]），全局高响应面积 0.0024；PIM 自候选 c4 [394,375,475,403] 响应 0.549。
- 几何交集：c4 与 c1/c2/c3 bbox IoU 均为 **0**；PIM 高响应 mask 与 TruFor 高响应 mask 全局交集仅 **3 px**（IoU 0.00009）；PIM 高响应落在 c1 bbox 内 **0 px**；c1 bbox 内 PIM mean 0.0186 / max 0.0392 / 高响应占比 0；TruFor 高响应落在 c4 内 **0 px**（c4 内 TruFor mean 0.0016、可靠性均值 0.9998 表示对低异常的高置信，不是异常响应）。**PIM 对原 TruFor 候选 c1 零同区支持；requested location = None，PIM 实际 detected location = c4/左侧天空-穹顶边缘，两者均非 c1。**
- 模型文本位置描述“该候选区域位于建筑右侧的金色穹顶下方”与实际 bbox c1（中央正门）不符；模型看到的 TruFor 裁剪是 `anomaly_region` [112,30,993,993] 近整栋建筑（1964×1648，无候选框叠加），并非 c1 局部特写，可能加剧位置误读。

**A（§14.130）与 C（§14.136）决策过程对照与首次分歧**
- A/C call0–call3 的 raw_output **逐字相同**：call0 首次观察“宏伟的白色建筑…无明显异常”并 `<call_probe>`；call1 见 PROBE 0.006336 低档支持 Real，局部暂 Not tampered；call2 受 coverage LAST CHECK 推动 `<call_trufor>`；call3 见 TruFor c1 0.765/0.410 后，自行写出“强响应且同区可靠性中等（>0.3）且无具体结构解释→支持 Tampered”，输出 `Fake/Tampered`。
- A call4（mode=final）：LAST CHECK 明确写 **“局部 Tampered 的候选未达到强档：TruFor 需响应≥0.75 且同区可靠性≥0.60；PIM-only 需响应≥0.90，或有同区强 TruFor 支持。请按最新工具状态重写结案文本…不能采纳则改为 Uncertain 或 Not tampered…”**。A 模型据此正确应用 0.60 阈值，将 c1 判为可靠性不足，最终 `Real/Uncertain`，报告“主要候选 c1 同区可靠性不足”。
- C call4（mode=normal）：同一裁决因新权限允许补测，LAST CHECK 追加“若需要补测…当前仍可调用 pim…”。模型选择 `<call_pim></call_pim>`，规划仍称“trufor 响应已足够强…pim 测量不会改变局部 Tampered 结论”。
- C call5（收到 PIM c4 0.549 / 无同区交叠提示）：reasoning 正确写“PIM c4 与 trufor c1 无同区交叠…该候选不支持局部 Tampered”，却仍沿用自创“>0.3”阈值判 c1 足够强，最终 `Fake/Tampered`。`evidence_check` 因“0.3”恰好也出现在证据文本“占全图 0.3%”而未报 fabricated；无第二次 local_closing 复核，控制器接受。
- **首次分歧：call4（review permission：A rewrite-only final vs C normal retest）。触发差异的直接证据：A 的 LAST CHECK final 反馈 vs C 的允许补测反馈；PIM 返回后 c4 并未提供任何对 c1 的支持，模型却在 C 保留旧结论。**

**机制归因（区分四类）**
- 专家自身误响应：TruFor c1 在自然门扇浮雕处有中等响应、可靠性 0.410 中等；本身未达控制强档；PIM c4/sky 响应 0.549 非强；专家未给出“强证据”。
- 证据投递问题：TruFor 裁剪覆盖整栋建筑而非 c1 特写；PIM 未给请求框；模型把 c1 位置描述成“建筑右侧穹顶下方”，与中央门扇不符；系统未把 PIM 在 c1 内近零响应明确摘要给模型（仅 c4 候选/无同区交叠提示）。
- 模型理解问题：无依据发明“可靠性中等(>0.3)即可强支持”，忽略 LAST CHECK 已明确 0.60 阈值；在 PIM 不支持后仍不改判；把“无具体结构解释”直接当 Tampered 充分证据而未先核对强档；c1/c2/c3 响应的对象是可见建筑门扇/浮雕/摊位，模型未具体分析“什么结构/形状匹配热区”便下结论。
- 控制器影响：`local_closing_check_sent` 一次性 + 补测后不重检强档，允许 `strong_candidate_count=0` 的 Tampered 通过；`evidence_check` fabricated 检查按字符串 0.3 匹配被“0.3%”绕过；与 A 的 rewrite-only 相比，权限放宽正好改变了结局。
- 是否 PIM 支持原怀疑 / 同区误 corroboration / 单专家当双专家 / 忽略可靠性 / 确认偏误：**PIM 未支持原 c1 怀疑**（无交叠、零高响应）；模型明确写出 c4 不支持，并未把 c4 当双专家确认；无跨区相互印证；核心是**忽略可靠性阈值 + 确认偏误（PIM 阴性后维持旧 Tampered）+ 复核机制一次性漏洞**。

### 1.2 MNW Adobe Firefly 20aff4（真值 Fake / Not tampered；A Fake/Uncertain → C Fake/Tampered）

**图像与候选**

| 候选 | 来源 | bbox | 区域响应/可靠性 | 面积 | 原图实际内容 | 是否入最终 suspicious_regions |
|---|---|---|---:|---:|---|---|
| c1 | TruFor | [235,455,388,611] | 0.707706 / 0.3957（非强档） | 1.04% | 后排两名男性面部及皮肤/发丝 | C 是 |
| c2 | TruFor | [388,259,565,378] | 0.720443 / 0.420428 | 0.99% | 左侧卷发女性面部 | 否 |
| c3 | TruFor | [432,362,593,441] | 0.737914 / 0.44671 | 0.84% | 前排金发女性面部 | 否 |
| c4 | PIM | [767,74,1000,318] | 0.924755 / 无可靠性（PIM-only 强档） | 3.63% | 左下自拍前景手臂/前臂皮肤 + 藤编栏杆/城市背景 | C 是（A 无 PIM） |

图：`assets/firefly_original_annotated.jpg`、`firefly_trufor_anomaly_full.jpg`、`firefly_trufor_reliability_full.jpg`、`firefly_pim_anomaly_full.jpg`、`firefly_crop_c1..c4.png`、模型实收 `firefly_model_visible_*`。

**PIM 实际响应 vs 原 TruFor 候选**
- 0879 与 Firefly 的 PIM 调用差异：Firefly 模型明确请求 `<call_pim>[235, 455, 388, 611]</call_pim>`（= TruFor c1 脸部区域；像素 [421,1048,695,1408]）。**PIM 请求框内实测：mean 0.0129 / max 0.0353 / 高响应像素 0（high_frac=0）**。
- PIM 实际高响应在 [755,65,1000,327]（像素 [1353,150,1792,754]），自候选 c4 [767,74,1000,318] 响应 0.925，峰值 0.9922（峰值位置 [891,207]），高响应像素 149,740（几乎全部位于 c4 内）；c4 与 c1/c2/c3 bbox IoU 均 **0**；PIM 高响应 mask 与 TruFor 高响应 mask 全局交集 **0 px**；PIM 高响应落在 c1/c2/c3 框内均 **0 px**；TruFor 高响应落在 c4 内 **0 px**（c4 内 TruFor mean 0.0538）。
- **requested location = 脸部 c1；PIM 实际 detected location = 左下臂部 c4；完全异地且请求框内 PIM 零响应。** 模型文本也承认“c4 与 TruFor c1 无同区交叠”，却仍把 c4 当独立强支持，且称“原图中该区域为手臂和背景，无具体结构能解释该响应”——实际上“前景前臂覆盖左下角、后方藤编栏杆/城市”正是与 c4 红区位置形状吻合的具体内容（自然内容不是水印例外，但按 prompt 须具体结构解释；PIM-only 无可靠性未解释热点按 rule 14 应支持 Uncertain，而非直接 Tampered）。

**A/C 决策过程、首次分歧、LAST CHECK 与错误接收**
- A/C call0–call3 逐字相同：call0 观察“一群年轻人在热气球吊篮内自拍…商业摄影完美质感”；call1 判 Fake/Uncertain（PROBE 0.7106 支持 Fake）；call2 调用 TruFor；call3 八股式称 TruFor 三候选“强异常（响应中等及以上）且同区可靠性中等或以上”支持 Tampered，输出 `Fake/Tampered`（阈值理解错误：0.708–0.738<0.75、可靠性 0.396–0.447<0.60）。
- A call4（final）：LAST CHECK 明确强档阈值（0.75/0.60；PIM-only≥0.90）。模型正确重写为 `Fake/Uncertain`，并解释三候选均未达强档。
- C call4（normal，允许补测）：LAST CHECK 同强档阈值但允许仍可调用 `pim`。模型选择 `<call_pim>[235,455,388,611]</call_pim>`。
- C call5：收到 PIM 实际候选 c4 0.925、系统提示“c4 为 PIM 自有候选；此前 TruFor c1 0.708/0.396；当前候选没有记录到同区 mask 交叠，不能写成同区共同支持”。模型 reasoning 写“TruFor c1…但无具体同区反证…支持局部 Tampered；PIM c4 0.925…无同区交叠…故 c4 也支持局部 Tampered”，并引用自创/LAST CHECK 的 **“当 PIM 在具体内容区域给出强异常（响应≥0.90）且无具体同区反证时，可支持局部 Tampered”**，输出 c1+c4 `Fake/Tampered`。
- 随后控制器证据校验（call5→call6 之间）追加两条 System 反馈：
  1. `你的结论引用了本会话不存在的证据：fabricated_value`（指出 `[0.6`、`≥0.90` 等值不在 token，以及句子引用不存在数值；另要求只用已执行数值）；
  2. `同区证据引用核对`：明确指出 c4 只有 PIM 来源缺 TruFor 同区证据、c1 只有 TruFor 来源且 PIM 实际热区在 c4、overlap 为空/0，“不能写成两位专家同区共同支持…单专家证据仍可独立支持结案，不要把另一位专家的不同热区借给该候选”。
- C call6（final）：模型原样重复 call5 的 reasoning/verdict，未修正。最终 `evidence_check.status=failed`，`correction_incomplete=evidence_reference_failed`，`same_region_check.status=failed`，但仍接受 `Fake/Tampered`。
- **首次分歧：call4（review permission 不同），与 0879 同构。A、C 初始 TruFor 后均误判 Tampered，A 在 rewrite-only 反馈下自我修正为 Uncertain；C 补测后被 PIM 异地 PIM-only 高响应进一步“证实”，并两次忽略同区与证据反馈。**

**机制归因**
- 专家自身误响应：TruFor 在人物面部响应 0.708–0.738 / 可靠性 0.396–0.447，未达强档；PIM 在手臂/前臂光滑肤色大区域给 0.925 PIM-only 强响应，属专家自身误响应（无可靠性图）。
- 证据投递问题：请求的是 c1（脸部），PIM 在请求框内零响应却在 c4 出强响应；系统未在证据提示中给出“请求框内 PIM 实际响应=0”的定量摘要（`region_summary` 未启用），只给 PIM 自有 c4；TruFor 裁剪几乎是全图（[0,119,1000,859]），非候选特写。
- 模型理解问题：把 c1（中等响应/偏低可靠性）误说成支持 Tampered；把 PIM-only 异地 c4 当独立强支持并与 c1 拼成“两位专家均支持”；明知区域是手臂/背景却写“无具体结构能解释”，未把前臂/栏杆形状与 PIM 红斑对应；违反 prompt rule 14“PIM-only 无可靠性未解释热点支持 Uncertain”及“只有自有热区实际相交才能写成同区共同增强”；对纠错反馈零服从。
- 控制器影响：`_candidate_is_strong` 把 PIM-only≥0.90 计为强候选（与 prompt 矛盾），使 CWf 的 `strong_candidate_count=1/adopted=1`，`no_strong_candidate_but_final_tampered=false`，local_closing 不会再次要求降级；`evidence_check` 抓到错误但失败不阻断 final 标签；review 权限放宽让 A 的 rewrite-only 变为可补测。
- **PIM 是否支持原怀疑：否（请求 c1 零响应；实际 c4 异地，且内容为手臂/背景）。** 存在**跨区误用/单专家当双专家**（模型把 c4 PIM-only 与 c1 TruFor 并列作为两专家支持；系统同区核对明确指出）；忽略无可靠性（模型自创“PIM≥0.90 可支持 Tampered”）；确认偏误/旧结论维持（预判 Tampered 后在 PIM 无 c1 支持时仍坚持，甚至跨区找新证据）；控制器 PIM-only 强档与 prompt 矛盾放行。

---

## 2. 二、强候选命中但未采纳分析（AutoSplice 44747 edited、41587 edited）

> 真值 mask 仅离线用于校验定位；模型决策分析只使用其当时可见的原图/裁剪/异常图/可靠性图/候选文本。

### 2.1 AutoSplice 44747 edited
- **数据/候选映射**：sample `autosplice__44747__edited`，原图 `dataset/AutoSplice_q95/Forged_JPEG100/44747_1.jpg`（384×256），truth mask `.../dataset/AutoSplice/Mask/44747_mask.png`，离线对照原图 `dataset/AutoSplice_q95/Authentic/44747.jpg`。TruFor c1 [641,370,887,544]（y641–887,x370–544），响应 0.903044，可靠性 0.81424，面积 2.44%，强档 true；bbox IoU 对 mask bbox 0.8053，rect-mask 像素 IoU 0.6073，覆盖 truth 91.0%；TruFor 高响应 mask 与 truth mask IoU 0.716（precision 0.938 / recall 0.752；加可靠性≥0.6 后 IoU 0.662）。
- **专家定位与实际内容**：专家定位到红熊猫整体（头、躯干、四肢、尾）；**实际编辑位置正是红熊猫区域，内容是整只动物替换：真实原图为北极熊站立于岩石水池边，编辑图换成红熊猫**。mask 2996 px（3.05% 图像）。专家定位准确，不是专家未命中。
- **模型实际收到的证据/是否看到正确候选**：call3 `images_attached=4`（原整图+3 张面板）。模型可见 TruFor 裁剪 `model_image_layout.original_crop` region_source=anomaly_region，region_pixels=[160,138,231,213] → 内容 71×75 px，渲染在 280×171 画布左上角（content_box [0,38,75,109]），其余大片空白；同内容异常/可靠性图同样 280×171 画布。模型看到了强候选 c1 文本与三张图，但候选内容仅约 75px 缩略图、无候选框叠加，无 PIM（未调用）。
- **是否识别高响应/高可靠性**：是，call3 reasoning 与 planning 明确写 `TruFor 异常图在该区域显示强响应（红色），可靠性高（0.814）`、`响应强（0.903）且可靠性高（0.814）`。
- **为何最终未采纳**：模型自己写 `c1=可解释 —— 该区域热响应可能源于红熊猫毛发纹理或光照造成的自然高响应，而非局部编辑`、`该区域为红熊猫自然形态，无可见编辑痕迹`；同时又写 `此处无具体结构能解释热区的位置和形状，因此应排除编辑嫌疑，判 local_manipulation=Not tampered`，并称“若不能采纳也不能排除，判 Uncertain…此处无具体结构能解释热区，因此判 Not tampered”。最终 `Fake/Not tampered`，报告“局部编辑无证据支持”。关键原文（call3 reasoning）：
  > “TruFor 返回的候选 c1 在 [641, 370, 887, 544] 区域响应强（0.903）且可靠性高（0.814），但该区域为红熊猫自然形态，无可见编辑痕迹。根据规则，若无具体同区反证，强响应可支持局部 Tampered，但此处无具体结构能解释热区的位置和形状，因此应排除编辑嫌疑，判 local_manipulation=Not tampered。…若不能采纳也不能排除，判 Uncertain 并说明缺少什么。此处无具体结构能解释热区，因此判 Not tampered。”
- **自然/视觉正常解释是否有具体图像依据、是否解释热区位置形状强度**：**没有有效具体反证**。它只给了物种/外观类别“红熊猫自然形态/毛发纹理/光照”并声称边缘与背景衔接自然，未指出任何与热区位置/形状/强度匹配的具体结构（如某类真实纹理、已有物体边界、水印、文字等）；而且强响应+高可靠性的热区形状几乎就是红熊猫轮廓，模型未解释为什么“自然毛发”会导致如此强且可靠的整对象异常。“看起来自然”不能排除强候选（prompt 明文）。
- **是否考虑整对象可能被拼接/替换/重绘及与周边关系**：否。它只讨论“红熊猫自然形态、无可见编辑痕迹、与背景自然衔接”，没有考虑“整个动物是贴入/替换/重绘对象”（而真实编辑正是北极熊→红熊猫）；也未考虑对象尺度、阴影、与岩石/水池边界是否来自另一张图（离线下真实原图差异平均 58.7/255，mask 外仅 1.08）。
- **是否调用 PIM、机制是否允许、理由**：否。`executed_order=['probe','trufor']`，收结时 `callable_local_tools_at_close=['pim']`，PIM 可调用且未失败无预算问题。模型在 reasoning/synthesis 写 `PIM 尚未测量，但其热图需按同区内容判断，不能以“无图级分数”为由跳过`，但同轮仍直接给 Not tampered，最终 report 只写“未调用 pim”，没有说明跳过原因/为什么 PIM 无法帮助；控制器无强制跳过理由 gate，`unfinished_local_investigation_direct_close=false`。
- **最优解决路径**：主要不是专家（TruFor 定位/强度/可靠性均好），也不是单纯阈值调整。**第一优先 SFT**（强候选语义：自然外观/物种不能排除；必须给出匹配热区形状的具体结构；无法解释却不能不采纳→Uncertain，不能 Not tampered；考虑整对象替换）；**第二工程**：candidate_exclusion 应对强 TruFor 单专家候选被 Not tampered 拒绝时触发复核（当前 `_candidate_policy_gap` 要求 overlap，漏掉 TruFor-only 强档），以及候选裁剪放大/叠加框改善投递。证据投递是次因（缩略图小），不是根因（模型明确读到 0.903/0.814 仍误判）。

### 2.2 AutoSplice 41587 edited
- **数据/候选映射**：sample `autosplice__41587__edited`，原图 `.../Forged_JPEG100/41587_0.jpg`（455×256），truth mask `.../Mask/41587_mask.png`，离线对照 `.../Authentic/41587.jpg`。TruFor c1 [742,0,1000,193]（y742–1000,x0–193，贴左下边），响应 0.876776，可靠性 0.776509，面积 3.49%，强档 true；bbox IoU 对 mask bbox 0.6601，rect-mask 像素 IoU 0.6164，覆盖 truth 94.2%；TruFor 高响应 mask 与 truth mask IoU 0.687（precision 0.804 / recall 0.826；可靠性≥0.6 后 IoU 0.606）。
- **专家定位与实际内容**：专家定位到左下角黄色出租车车头/前挡风玻璃/引擎盖与车顶灯；**实际编辑位置正是该车，内容是整辆车替换：真实原图为白/银色轿车，编辑图换成黄色出租车**（mask 3950 px，3.39% 图像）。专家定位命中真值（bbox 略偏左/下边界，覆盖 94% mask）。
- **模型实际收到的证据/是否正确看到候选**：call3 `images_attached=4`（原整图+3 面板）。模型可见裁剪 region_source=anomaly_region，region_norm [727,0,1000,202]，`crop_size [70,92]`（内容约 70×92 px）位于 297×170 画布（content_box [0,38,92,108]）；模型看到强候选文本与出租车缩略图/异常图/可靠性图，未调用 PIM。
- **是否识别高响应/高可靠性**：是。reasoning/planning 明确写 `该区域的 TruFor 异常响应（0.877）和高可靠性（0.777）虽强`、`响应强（0.877）且可靠性高（0.777）`。
- **为何最终未采纳**：模型原话：`原图中该区域为一辆黄色出租车的车头部分，车顶和前挡风玻璃清晰可见，无明显异常或编辑痕迹。该区域在原图中为自然场景的一部分，无可见水印、logo、时间戳、边框或文字叠加。` `无具体结构能解释该区域的异常响应；该区域为自然图像内容，无编辑痕迹。` `因此，该响应无法被具体结构解释，应被排除。由于无任何具体结构能解释该响应，且原图内容自然，局部编辑判断应为 Not tampered。` 最终 `Real/Not tampered`（PROBE 0.002675 低分被用来强化 Real）。注意其逻辑自相矛盾：“无法被具体结构解释”却“应被排除/Not tampered”。
- **自然/视觉正常解释是否有具体图像依据**：没有有效反证。只写“黄色出租车车头、前挡风玻璃清晰、自然场景、无可见水印 logo 文字”，这是对象类别与自然外观，未指出任何解释热区位置/形状/强度成因的具体结构/边界；反而出租车轮廓与异常红斑形状高度吻合。TruFor 可靠性 0.777 高，说明模型对该局部异常高置信，不能以“自然内容”压下。
- **是否考虑整对象可能被拼接/替换/重绘及周边**：否。未考虑车辆整体替换/重绘（真实为白/银色轿车→黄色出租车）；未比较与周边车流/道路透视/阴影关系；也未考虑车顶灯/车身颜色与周围车辆来源是否一致。只把车当作自然场景一部分。
- **PIM 是否调用/机制是否允许/理由**：否。`executed_order=['probe','trufor']`，收结 `callable_local_tools_at_close=['pim']`；模型在 TruFor 前 call1 已称“PROBE 低分…无需进一步调用局部编辑工具”，被 coverage 复核强制调用 TruFor 后，call3 直接下 Not tampered，未再说明为什么 PIM 不能帮助；最终 synthesis 也未提 PIM 跳过理由。控制器无跳过理由 gate。
- **最优解决路径**：同 44747——主因模型语义/规则应用错误（强候选+高可靠性被“自然车辆外观”推翻），叠加 candidate_exclusion 不触发（`related_review_rounds=[]`；审计 heuristic 还因否定句“无水印/logo/文字”误判 `specific_rule_hit=true`）与低分辨率缩略图；SFT 优先（强候选不得因自然外观拒绝、考虑整对象替换、不能“无法解释却排除”、局部 Tampered 时总体必须 Fake 不被低 PROBE 覆盖），工程侧补 candidate_exclusion 强单专家触发与否定词修复；专家 TruFor 无需重训。

---

## 3. 三、17 次 PIM 调用实际贡献汇总

完整三线表见 `pim_17_contributions.md`（CSV/JSON 同目录）。分布：

| 范围 | 纠正错误 | 补充有效证据 | 增强原有判断 | 未提供有效增量 | 引入误导证据 | 合计 |
|---|---:|---:|---:|---:|---:|---:|
| 全部 17 | 0 | 3 | 2 | 8 | 4 | 17 |
| 原有 9（A、C 均调用） | 0 | 1 | 1 | 5 | 2 | 9 |
| 新增 8（仅 C 调用） | 0 | 2 | 1 | 3 | 2 | 8 |

**新增 8 次摘要**

| 样本 | 真值 | TruFor 主候选/强度 | PIM前局部 | PIM 请求/实际 | 同区? | PIM后局部 | A最终 | C最终 | 贡献 |
|---|---|---|---|---|---|---|---|---|---|
| MNW Firefly 20aff4 | Fake/Not tampered | c1 0.708/0.396 非强 | Tampered | 请求 c1 [235,455,388,611]，框内 PIM 0；实际 c4 [767,74,1000,318] 0.925 臂部 | 否 | Tampered | Fake/Uncertain | Fake/Tampered | 引入误导证据（异地 PIM-only 当支持，新增 FP，校验失败仍接受） |
| MNW 0879 | Real/Not tampered | c1 0.765/0.410 非强 | Tampered | 无请求；实际 c4 [394,375,475,403] 0.549 | 否 | Tampered | Real/Uncertain | Fake/Tampered | 未提供有效增量（阴性被忽略，新增 FP） |
| MNW 0808 | Real/Not tampered | c1 0.732/0.363 非强 | Not tampered | 无请求；c4 [808,172,889,323] 0.595 | 否 | Not tampered | Real/Not tampered | Real/Not tampered | 增强原有判断（阴性复核） |
| Columbia 04 authentic | Real/Not tampered | c1 0.666/0.607 非强 | Tampered | 无请求；c4 [100,536,555,843] 0.567 | 否（c1 高响应交集仅6.2%） | Tampered | Fake/Tampered | Fake/Tampered | 引入误导证据（弱 PIM 写成支持） |
| EditBench 045 edited | Fake/Tampered | c1 0.707/0.407 非强 | Uncertain | 无请求；c4 [257,47,398,362] 0.731（truth 区） | 否（部分交集23.2%，未合并） | Uncertain | Fake/Uncertain | Fake/Uncertain | 补充有效证据（但未采纳，漏检未纠正） |
| EditBench 081 edited | Fake/Tampered | c1 0.746/0.474 非强；c2 0.871/0.768 强(水印) | Tampered | 请求 c1；实际 c1 与 TruFor c1 同区 IoU .626，c2 同区 .846 | 是 c1/c2 | Tampered | Fake/Tampered | Fake/Tampered | 补充有效证据（同区确认 c1 真编辑；c2 水印排除） |
| EditBench 016 original | Fake/Not tampered | c1 0.896/0.655 强（Imagen 水印） | Not tampered | 请求 c2 微小框，框内0；实际 c1 水印/ c4 0.766 | 是 c1（水印） | Not tampered | Uncertain/Not tampered | Uncertain/Not tampered | 未提供有效增量（水印例外维持） |
| EditBench 024 edited | Fake/Tampered | c1 0.798/0.435 非强 | Tampered | 无请求；实际热点右下 [466,221,1000,1000]，无 PIM 候选，truth 命中差 | 否 | Tampered | Fake/Tampered | Fake/Tampered | 未提供有效增量（未使用，标签同） |

**原有 9 次摘要**：016 edited（补充有效证据，PIM 与 TruFor c2 同区 IoU .884，真 Tampered；原有9中唯一有效补充）；e283（增强原有判断，PIM 在 TruFor 强误报 c1 内高响应0，维持正确 Real/Not tampered）；51724、67476、Seedream、Imagen4、0824（均未提供有效增量，低/异地响应未改变 Uncertain 结论）；026 bird original（引入误导证据：请求 c1 框内 PIM 高响应0，却在右下 c2 与 TruFor 强候选同区 IoU .851，双专家同区误报强化错误 Tampered）；Glide（引入误导证据：PIM-only c1 0.838<0.90 被当决定证据，Uncertain→Fake/Tampered 误报）。详见 `pim_17_contributions.md`。

关键统计：6 个带请求框的 PIM 中 5 个请求框内 PIM 高响应为 0（51724、67476、016 original、026 original、Firefly；仅 081 命中请求框 80.4%）；17 次中 0 次纠正错误，4 次引入误导，3 次有效补充（其中 1 次未被采纳）。

---

## 4. 四、现有规则与代码影响（已确认 vs 推测）

### 4.1 已确认问题（代码/提示词/案例逐条）

1. **同区互相印证条件与单专家强响应区分（prompt 与控制器不一致）**
   - `mllm/message_builder.py:556`（rule 14）：“An unexplained hotspot with low reliability **(or PIM-only, no reliability) supports local Uncertain**. A candidate with TruFor mean >=0.5, TruFor reliability >=0.7 and a real TruFor/PIM overlap is positive same-region evidence…”。明文要求 TruFor/PIM 真实同区重叠；PIM-only 无可靠性未解释热点 → Uncertain。
   - `state_machine/candidate_policy.py` `CANDIDATE_EVIDENCE_POLICY_CN/EN`：直接 Tampered 条件为“TruFor 强异常+高区域可靠性，且 PIM 在该处有重叠响应，无具体同区反证”；排除/强同区规则同样以同区为核心。
   - 但 `state_machine/controller.py:383 _candidate_is_strong` 定义强候选为 `TruFor mean≥0.75 且 reliability≥0.60，或 PIM-only mean≥0.90`；`_local_closing_gap` 用此判定，LAST CHECK 反馈写“PIM-only 需响应≥0.90，或有同区强 TruFor 支持”。结果 PIM-only 0.90+ 被计强候选并可维持 Tampered，与 rule 14/POLICY 冲突。案例：Firefly C 的 PIM c4 0.925 PIM-only 被计 `strong_candidate_count=1`，`no_strong_candidate_but_final_tampered=false`，无降级复核，最终 Tampered（真值 Not tampered）；Glide PIM-only 0.838 虽<0.90 也被模型当 Tampered 支持（模型违规）。
   - 单专家强响应：deep 局部证据提示（`controller.py:4990+`）写“TruFor 在具体内容区域强异常且同区可靠性高…一位专家即可支持局部 Tampered、总体 Fake”，这是允许单专家强 TruFor 的证据；但模型在 44747/41587 拒绝单专家强 TruFor 却用“自然形态”，在 0879 把单专家非强 TruFor 当强；提示对“单专家强 vs 双专家同区”的边界总体存在，但 rule 14 的 .5/.7 正同区证据阈值、POLICY 的强同区直接 Tampered、deep note 的强自有候选单专家支持、LAST CHECK .75/.60/.90 四套数字/措辞未集中统一，模型易混用（Firefly reasoning 引用“PIM≥0.90即可支持 Tampered”，0879 发明“>0.3”）。

2. **“找不到自然解释” vs “足以判 Tampered”边界**
   - POLICY/note 将“没有具体同区反证/无法指出具体物体边界文字水印”与“强自有候选”结合支持 Tampered，但未要求模型先核对“候选是否达强档/可靠性高”；导致 0879、Columbia04、024e、081e 等把“无具体结构解释”当 Tampered 充分条件（0879 c1 可靠性不高；Columbia04 c1 0.666 未达 .75；024e c1 可靠性 .435；081e c1 .746/.474）。
   - 反向，44747/41587 模型写“无具体结构能解释”却判 Not tampered（自相矛盾），说明模型未把该逻辑一致性内化；`evidence_check`/`synthesis_check` 只查引用/字段，不查这种语义矛盾。

3. **复核权限放宽后“补测=确认先前结论”的倾向（已确认，A/C 反事实）**
   - 0879 与 Firefly：A/C 在 TruFor 后完全相同地判 Fake/Tampered（c1 非强）；A 禁止补测的 final 反馈使模型按 .75/.60 降级 Uncertain；C 允许 PIM 补测后，两例均维持 Tampered（2/2）。PIM 在 0879 无支持、Firefly 请求框零响应，却未动摇原结论。补测后无第二次 local_closing 校验（`local_closing_check_sent` 一次性 `controller.py:1978,3311`），模型维持旧判即被接受。样本量小（新增 8 中仅这两例走到 local_closing retest 后误报），但 A/C 同输入同前缀的直接对照证据强；属已确认行为回归。

4. **代码级标签限制/校验/反馈问题**
   - **强档 gate 仅单次触发**：`local_closing_check_sent` 每会话只发一次；补测或改写后若再出现 `tampered_without_strong_candidate` 不会再次要求修正。0879 C `strong_candidate_count=0` 但最终 Tampered，审计 `no_strong_candidate_but_final_tampered=true` 仅记录不阻断。A 在 final 模式下靠一次反馈纠正，C 补测路径绕过纠正。
   - **evidence_check 失败仍接受原标签**：`controller.py:3849-3905` 的 `_same_region_citation_findings`/ledger defects 触发一次 `_request_conclusion` 纠正；模型重复错误后 `evidence_check.status=failed, correction_incomplete=evidence_reference_failed`，但最终 verdict 仍保留（Firefly C 已实证）。且纠错前把 `[0.6,0.8)` 这类 prompt 正常档位也标 fabricated_value（过严/误报），而对 0879 “>0.3” 因 0.3 串存在于“占全图 0.3%”未检出（漏报）。
   - **candidate_exclusion 漏盖强单专家拒绝与宽泛自然词**：`_EXCLUSION_BASIS`（`controller.py:696`）匹配 `纹理/边缘/阴影/光照/背景` 等，`_candidate_explained` 只要同句出现即算解释；`_candidate_policy_gap`（`:801`）强证据要求 TruFor/PIM overlap，导致 TruFor-only 强候选 0.903/0.814、0.877/0.777 被 Not tampered 拒绝时完全不触发复核（44747/41587 `related_review_rounds=[]`）。`_candidate_has_specific_exclusion` 否定词窗口漏掉“无任何可见水印/logo/文字”，使 41587 审计 `specific_rule_hit=true`（已确认启发式误判，但未改变行为）。
   - **候选同区合并只用连通域全局 mask IoU≥0.20**（`state_machine/candidate_regions.py:24,327`）：小 TruFor 连通域被大 PIM 连通域包含时全局 IoU 很低，未合并并提示“没有记录到同区 mask 交叠/不能写成同区共同支持”。例：Imagen4 PIM c4 高响应覆盖 TruFor c2 高响应 90.7%、c3 99.1% 未合并；045 PIM c4 与 c1 交集占 TruFor c1 高响应 23.2%（框内 mask 部分重叠）、未合并，模型因此写“与 c4 无同区交叠”。该阈值对“同区/不同区”的证据归因过度二值化。
   - **PIM 请求框内实际响应未摘要投递**：`experts/pim.py:231 region_summary` 与 `controller.py:2683-2747` 的 `FORENSIC_EVIDENCE_PRESENTATION=aligned_pim` 能算请求框内 PIM 统计、PIM 实际 bbox、在 PIM 实际区上的 TruFor 交叉统计，但 C 运行未设置该环境变量（run_config/run_meta 无此配置），deep 证据提示只给 PIM 自有候选（如 Firefly 只给 c4 0.925），不告诉模型“请求 c1 内 PIM mean 0.013/high 0”；导致模型缺关键反证信息、转而把 c4 当支持。
   - **deep 裁剪投递**：`controller.py:2625` 在 deep 模式强制 `region_arg=None`，即忽略模型请求 bbox，改渲染 anomaly_region 高响应裁剪且不加候选框；小图 44747/41587 内容仅 71×75/70×92 px 嵌在 280×171/297×170 画布，0879 则几乎整栋建筑 1964×1648，Firefly 近全图 1792×1703；与文字候选框位置对应弱，影响模型把 bbox 与具体内容对齐（0879 文本称“建筑右侧穹顶下方”与中央正门不符）。
   - **PIM-only/单专家/同区校验边界与旧行为**：`state_machine/controller.py:945 _same_region_citation_findings` 能抓“把 PIM-only c4 写成与 TruFor 同区”的部分句式（Firefly 被报），但依赖模型原句是否触发模式；同轮 evidence_check 失败不阻断（上述）。
   - **最终标签 gate 只查 local Tampered→overall Fake**（`controller.py:4040+`）：不查“local Tampered 必须引用强候选/强候选不可被自然词拒绝”；故 0879 的 overall Fake 满足一致性便通过，44747/41587 的 overall Fake + Not tampered 也通过。
   - **审计启发式假阳性**：41587 `existing_specific_exclusion_rule_hit=true` 由于否定句；`candidate_adoption_audit` notes 已声明 heuristic 只供筛选；但若后续自动化用它筛选会误判，应修否定词。

### 4.2 推测/待验证（明确区分）
- 小样本（4 焦点案例、17 PIM 调用）不足以估计一般模型错误率；SFT 后模型能否稳定修正阈值/强候选语义需留出集验证。
- 低分辨率裁剪对 44747/41587 的具体贡献无法从单次 greedy 轨迹分离；模型 reasoning 已写出正确数值与高可靠性，说明主因不是没读到，但提高裁剪分辨率可能改善“整对象替换”的感知，需单独 A/B（本轮不补跑模型）。
- PIM-only≥0.90 阈值本身是 main 既有设计，是否应整体取消/仅在 TruFor 同区支持或增加可靠性代理后启用，需工程与评测决策；本轮只确认其与 prompt 冲突及 Firefly 案例影响。
- 证据校验 fabricated_value 过严/漏报规则基于字符串匹配；未系统评估其 precision/recall，建议后续单测各类中文阈值表述与否定句。

---

## 5. 五、交付、审核结论与 SFT 建议

### 5.1 交付文件
- `index.html`：4 焦点案例 HTML 审核页（相对路径图片；中心展示原图、truth mask/overlay、TruFor anomaly/reliability、PIM 响应、候选表、A/C 完整对话/LAST CHECK/证据校验反馈/最终 verdict、FP/miss 归因；内嵌 17 PIM 表与规则代码审计）。
- `report.md`：本报告。
- `pim_17_contributions.md/.csv/.json`：17 次 PIM 完整贡献表及分布。
- `analysis_data_14137.json`、`assets/`：可复现数据与图片。
- 脚本：`scripts/build_analysis_14137.py`（资产/数据构建）、`scripts/build_pim17_table_14137.py`（PIM 表）、`scripts/render_analysis_14137.py`（HTML/报告渲染），均为离线只读分析脚本，不改运行时代码。
- 文档更新：`plan.md` §14.137、`KNOWN_ISSUES.md` §O、`EXPERIMENT_REVIEW.md` §9、`claude_operation_log.md` 本轮记录；提交并推送当前分支，未合并 main。

### 5.2 对 4 焦点案例的最终判读
- **0879**：不是专家强证据导致，而是模型自创阈值+忽略可靠性+确认偏误；PIM 零同区支持未纠正；控制器一次性 local_closing 放过无强候选 Tampered；相对 A 的新 FP 直接由补测权限路径触发。
- **Firefly**：PIM 请求区域零响应，实际异地 PIM-only 0.925 臂部热点被模型跨区当独立强支持；系统同区提示与 fabricated 校验均报错但失败不阻断；控制器 PIM-only 强档与 prompt 规则冲突；相对 A 的新 FP 直接由补测权限路径触发。
- **44747e / 41587e**：TruFor 强候选命中真值（真值 mask 验证为整对象替换：北极熊→红熊猫、白车→黄出租车），模型明确识别高响应高可靠性却以“自然形态/自然内容”拒绝且逻辑自相矛盾；candidate_exclusion 未触发、裁剪缩略图过小；A/C 完全一致，不是本轮权限改动造成；主因模型语义+控制器 gate 缺口。

### 5.3 六个问题的工程/SFT 归属（详述见 §0.5–0.6）
- 工程必修（合 main 前优先）：补测后强档复检/一次性修正、PIM-only 强档规则对齐、evidence_check 失败阻断与同区纠正、candidate_exclusion 覆盖强单专家拒绝+否定词修复、PIM region_summary 投递、同区 containment 判定、裁剪放大/框叠加。
- SFT 重点：强候选语义与自然外观反证边界、整对象替换、阈值忠实、PIM-only 异地/请求框无响应处理、纠错服从、自相矛盾消除、工具状态新鲜度、水印例外与自然内容区别。

### 5.4 SFT 训练数据建议（总体）
1. **正负配对 1（强 TruFor 命中）**：44747e/41587e（应由强候选直接 Tampered/Fake；reasoning 必须指出自然外观非具体反证、不能因看不出编辑拒绝、无法解释时不得 Not tampered）对照 Firefly 20aff4（PIM-only 异地 0.925 在臂部，不能 Tampered）与 016 original（可见 Imagen 水印解释 c1 → Not tampered）。同一结构“强候选是否成立 + 是否有具体结构解释”对比训练。
2. **正负配对 2（同区 vs 跨区 PIM）**：081e c1（PIM+TruFor 同区 IoU .626，真 Tampered，支持）、016e c2（IoU .884）、026 original c2（同区 IoU .851 但真实为未编辑误报，需结合内容判断，不可盲从双专家同区） vs 045e c4（PIM 命中真值但 0.731 非强、系统未合并）、Firefly c4（异地 PIM-only）、0879 c4（异地低响 0.549）。训练模型先核对 requested vs actual region、同区 mask 交集、响应强度/可靠性，再写结论。
3. **正负配对 3（阈值与纠错）**：0879 A 正确版本（读出 0.75/0.60、判 c1 可靠性 0.410 不足→Uncertain）作为正例；0879 C 错误版本（发明 >0.3、忽略 PIM 阴性→Tampered）作为负例，附带 LAST CHECK 与 PIM 提示；Firefly A 正确（三候选未达强档→Uncertain）vs C 错误（跨区拼接、忽略校验反馈重复原判）；再加入证据校验反馈后“应如何改写”的目标回复。
4. **正负配对 4（阴性/弃权校准）**：51724、67476、Seedream、Imagen4、0824、0808、e283 的低/异地 PIM 阴性响应，正确维持 Uncertain 或 Not tampered；对比 Glide PIM-only 0.838 误升 Tampered（应为 Uncertain/Not tampered），训练不把“有热图”当“有证据”。
5. **轨迹格式**：保留完整多轮（原图+匿名证据图片路径+evidence JSON+System 状态/LAST CHECK/证据引用核对+每轮 planning/reasoning/verdict），标签与控制器 gate 一致；对 045e 这类“PIM 有效但未达阈值”的困难例，在规则调整前保持 Uncertain 目标并标注原因，避免模型学成乱升 Tampered；按机制（强候选、同区、跨区、阈值、水印、纠错）分层划分，确保 test 含 4 焦点和 17 PIM 独立样本，后续 SFT 后同时评估总体/局部指标与规则遵循率。
