# 共用局部专家选择规则 — 4 图 Base Qwen 验收

两对 EditBench 开发样本（原图+编辑图，共 4 张）；Base Qwen deep；B 组 `probe+trufor+pim`；FIRST LOOK + LAST CHECK 开启；PIM 只在模型自主选择时调用。
旧版结果取自 `pim_editbench6_20261201/pim_arm` 同 4 张记录。

## 总体

| 指标 | 旧版 | 新版 |
|---|---:|---:|
| 总体判 Fake | 3/4 | 3/4 |
| 局部分项正确 | 0/4 | 0/4 |
| 专家调用 | 8 | 7 |
| 耗时 | 362.4 s | 313.9 s |

- 新版 PIM 实际调用 **0/4**。
- 首调专家变化 **0/4**：无。
- 局部结论变化 **1**：`eb_gen_112_letter_style_real__edited` Uncertain→Not tampered。
- 整图分项变化 **1**：`eb_gen_034_pangolin__original` AI-generated→Uncertain。
- 总体结论变化 **0**。

## 逐图

| sample | old verdict/whole/local | new verdict/whole/local | old order | new order | new first reason |
|---|---|---|---|---|---|
| `eb_gen_034_pangolin__original` | Fake/AI-generated/Uncertain | Fake/Uncertain/Uncertain | trufor→probe | trufor | <call_trufor>[638, 470, 945, 900]</call_trufor> — 针对秋千上悬挂的异常物体进行局部编辑检测，以验证其是否为后期添加或替换的内容。 |
| `eb_gen_034_pangolin__edited` | Real/Real/Not tampered | Real/Real/Not tampered | probe→trufor | probe→trufor | 调用 <call_probe> 工具，因其为整图来源检测工具，可初步判断图像整体是否为AI生成。若其分数较高，可进一步调用局部编辑工具检查是否存在局部篡改。 |
| `eb_gen_112_letter_style_real__original` | Fake/AI-generated/Uncertain | Fake/AI-generated/Uncertain | probe→trufor | probe→trufor | <call_probe></call_probe> —— 由于图像整体视觉上符合真实拍摄特征，且无明显局部编辑迹象，优先调用全局AI生成判断工具probe，以确认图像整体是否为AI生成。 |
| `eb_gen_112_letter_style_real__edited` | Fake/AI-generated/Uncertain | Fake/AI-generated/Not tampered | trufor→probe | trufor→probe | <call_trufor></call_trufor> —— 因为图像中存在疑似后期添加的红色线条和数字“1”的边缘异常，需要调用局部编辑检测工具来验证是否存在局部内容被添加或替换。 |

## 逐图判读

- `eb_gen_034_pangolin__original`：新版首调 TruFor，指认秋千上的动物为具体区域；TruFor 0.3100 低于阈值，异常图几乎全蓝，可靠性高。模型没有补测 PROBE/PIM，LAST CHECK 只把 `whole_image_generation=AI-generated` 修正为 Uncertain，整体仍判 Fake。旧版同一张先调 TruFor、再调 PROBE（0.5175），整图 AI-generated。**变化：整图 AI-generated→Uncertain，调用 2→1；局部 Uncertain 不变。**
- `eb_gen_034_pangolin__edited`：新版首调 PROBE（0.4669，Real），再调 TruFor（0.4352，低于阈值）；局部 Not tampered、总体 Real，与旧版一致。该图真值为 Fake/Tampered，两张都错；PIM 未调用。
- `eb_gen_112_letter_style_real__original`：新版首调 PROBE（0.7837，AI-generated），再调 TruFor（0.3172，低可靠性）；局部 Uncertain、总体 Fake，与旧版一致。
- `eb_gen_112_letter_style_real__edited`：新版首调 TruFor，指认红色立体数字/上方红线；TruFor 0.2489 低于阈值，异常图在数字处有响应但可靠性图低；随后 PROBE 0.9432。局部从旧版 Uncertain 变为 Not tampered，总体 Fake 不变。真值为 Tampered，因此新版把“低可靠性热图”直接写成 Not tampered，比旧版更肯定地错。PIM 未调用。

## 结论

- 新版规则没有让模型在 4 张图上选择 PIM；`局部证据复核提示` 仍然被模型以“TruFor 已覆盖/不需要”跳过。
- 首调专家 4/4 与旧版相同：看到具体区域时仍选 TruFor，而不是 PIM。
- 行为变化两处：034 original 跳过 PROBE，整图降为 Uncertain；112 edited 把低可靠性热图写成 Not tampered（相对真值更差）。
- 本批不能证明新规则改善 PIM 使用或局部判读；PIM 默认启用仍缺乏依据。

## 产物

- `pim_arm/{records.json,run_meta.json,traces/}`；
- `comparison/{per_image.csv,summary.json,report.md}`；
- 选样：`samples.json`；工具：`scripts/{run_pim_acceptance6,analyze_pim_editbench2}.py`。

## 边界

两对开发样本、4 张图；未使用 EditBench 100 对留出集；PIM 没有图级分数/可靠性图；未改阈值、对齐裁剪、FIRST LOOK/LAST CHECK 默认值；未训练。
