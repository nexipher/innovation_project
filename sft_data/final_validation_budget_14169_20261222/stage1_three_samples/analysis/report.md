# §14.169 第一阶段：3 张历史冲突样本 A0/A1 验证报告

- 生成时间：2026-12-22T10:10:07
- 真实推理：A0 = main `0fcaa3d6`（轻量 worktree `innovation_project_main_14169`），A1 = 分支 `codex/deep-final-validation-budget`（含 §14.169）。
- 配置：正式 A 串行 `deep_serial_a`（Transformers原始串行、BF16 greedy temperature=0 non-thinking、调查2048/synthesis1024、三专家、LAST CHECK/candidate_exclusion开、JPEG-q95、同一 probe_cache 与 baseline60 TruFor/PIM缓存）。
- 清单：`samples_3.json`（从正式 60 manifest 取 `sub_13/sub_18/eb016 edited` 3 张，sha256见 run 配置）；执行顺序 sub13、sub18、eb016。
- 重要说明：A0/A1 **真实推理均未复现历史 §14.152/§14.154 旧轨迹中的标签冲突**；3 张均为正常 Fake/Tampered 合法裁决。因此另用历史旧原始裁决输出做离线脚本回放（非新模型推理）验证冲突修复路径，详见 §3。

## 1. 真实推理 A0/A1 汇总

| 指标 | A0 main | A1 fix |
|---|---:|---:|
| 总体判对/3 | 3 | 3 |
| 局部判对/3 | 3 | 3 |
| both-correct/3 | 3 | 3 |
| 编辑检出/3 | 3 | 3 |
| 真图FP | 0 | 0 |
| 总体弃权 | 0 | 0 |
| 局部弃权 | 0 | 0 |
| 独立synthesis完成/3 | 3 | 3 |
| 专家调用总数 | 5 | 5 |
| 平均专家调用 | 1.667 | 1.667 |
| 平均模型轮次 | 3.333 | 3.333 |
| 格式重试 | 1 | 1 |
| 截断调用 | 1 | 1 |
| 校验失败样本 | 0 | 0 |
| 冲突纠正检查次数 | 0 | 0 |
| 额外final-only使用 | 0 | 0 |
| 局部降级样本 | 0 | 0 |
| 总墙钟(s) | 215.449 | 211.951 |

GPU峰值（两臂相同记录）：{"A0": {"n": 850, "interval_s": 0.25, "gpu_util_mean": 90.07, "gpu_util_p50": 96, "gpu_util_p95": 100, "gpu_util_max": 100, "mem_used_mb_mean": 21404.7, "mem_used_mb_max": 24135.1, "mem_total_mb": 49140.0}, "A1": {"n": 841, "interval_s": 0.25, "gpu_util_mean": 91.69, "gpu_util_p50": 97, "gpu_util_p95": 100, "gpu_util_max": 100, "mem_used_mb_mean": 21711.6, "mem_used_mb_max": 24135.1, "mem_total_mb": 49140.0}}

## 2. 真实推理逐图结果

| 样本 | 臂 | 总体/局部 | 首调/顺序 | 调用 | 轮次 | fmt/trunc | 校验状态 | 额外轮 | 局部降级 | synthesis | elapsed(s) |
|---|---|---|---|---:|---:|---|---|---|---|---|---:|
| columbia_sub_13__edited | A0 | Fake/Tampered | probe/probe→trufor | 2 | 3 | 1/1 | pass | None | False | completed | 108.578 |
| columbia_sub_18__edited | A0 | Fake/Tampered | trufor/trufor | 1 | 2 | 0/0 | pass | None | False | completed | 31.538 |
| eb016_edited | A0 | Fake/Tampered | probe/probe→trufor | 2 | 5 | 0/0 | pass | None | False | completed | 74.375 |
| columbia_sub_13__edited | A1 | Fake/Tampered | probe/probe→trufor | 2 | 3 | 1/1 | pass | False | False | completed | 105.278 |
| columbia_sub_18__edited | A1 | Fake/Tampered | trufor/trufor | 1 | 2 | 0/0 | pass | False | False | completed | 31.534 |
| eb016_edited | A1 | Fake/Tampered | probe/probe→trufor | 2 | 5 | 0/0 | pass | False | False | completed | 74.181 |

## 3. 真实推理逐轮摘要（原始输出见 turn_timeline.json）

### A0
#### columbia__canong3_kodakdcs330_sub_13__edited
- 最终：Fake/Tampered，校验 pass，额外 final-only used=None，synthesis=completed
- turn 1 attempt 0: valid=True fmt=valid protocol=normal parsed=expert_call/planning gen=257 trunc=False | raw: <planning> Suspected Region: none Visual Observation: 图像左侧显示电脑显示器的一部分，屏幕上有蓝色天空和山脉的壁纸，以及垂直排列的文件夹图标。右侧是绿色植物的叶子，部分叶子遮挡了背景中的粉色物体（可能是椅子或沙发）。图像中间有一条明显的垂直分界线，左侧为显示器，右侧为植物，两者在视觉上被强行拼接，边缘处有不自然的过渡和阴影缺失。整体画面存在明显的拼接痕迹，像是将两个不同场景的图像合成。 Suspected Anomalies: 图像左右两侧的场景在光照、阴影和透…
- turn 2 attempt 0: valid=False fmt=repetition_degenerate protocol=normal parsed=expert_call/planning gen=2048 trunc=True | raw: <reasoning> PROBE 已测量整图真伪，其原始分数为 6.3e-05，位于 [0.0, 0.2) 低档，大幅减弱整图 AI 生成嫌疑，方向为 Real。该分数未校准，不能直接作为 Real/Fake 的概率，但其低值表明图像整体更符合真实拍摄而非AI生成。然而，图像存在明显的拼接痕迹（如左右两侧场景光照、阴影、透视不一致，中间垂直分界线突兀），这暗示可能存在局部编辑，而 PROBE 无法检测局部编辑，其低分不否定局部编辑的可能性。因此，虽然整图整体倾向 Real，但局部编辑的疑点仍需进一步验证。  由于…
- turn 2 attempt 1: valid=True fmt=valid protocol=normal parsed=expert_call/planning gen=244 trunc=False | raw: <reasoning> PROBE 的原始分数为 6.3e-05，位于 [0.0, 0.2) 低档，大幅减弱整图 AI 生成嫌疑，方向为 Real，但不单独建立整体真实，也不排除局部编辑。图像存在明显的拼接痕迹（如中间垂直分界线、光照与阴影不一致、植物与显示器背景纹理不匹配），提示可能存在局部编辑。由于 PROBE 仅评估整图生成性，未涉及局部编辑，且其低分不能排除局部编辑，因此需进一步调用局部编辑工具（trufor 或 pim）以确认是否存在局部内容添加、删除或替换。当前尚未调用任何局部工具，因此无法判断局部是否…
- turn 3 attempt 0: valid=True fmt=valid protocol=normal parsed=Fake/Tampered conflict=False gen=586 trunc=False | raw: <reasoning> TruFor 的局部编辑检测分数为 0.99939，远高于其诊断阈值，且其主要候选 c1（bbox [0, 321, 873, 996]）的区域响应为 0.946（区域响应很强），同区可靠性为 0.924（高），表明该区域存在显著的局部编辑嫌疑。该候选区域覆盖图像右侧大部分植物区域，与原图中植物与显示器背景的拼接痕迹高度重合。原图中该区域的植物纹理与左侧显示器背景的光照、阴影和透视不一致，且中间存在明显的垂直分界线，这些视觉异常与 TruFor 的高响应区域完全吻合。由于该响应区域的可靠性高…
- 标签校验检查：[{"turn": 3, "status": "pass", "candidate_verdict": "Fake", "candidate_local": "Tampered", "reason": null, "feedback": null}]
- LAST CHECK 事件：无
- 预算消耗：普通轮次上限6、专家上限5；见上表 turn/calls。

#### columbia__canong3_kodakdcs330_sub_18__edited
- 最终：Fake/Tampered，校验 pass，额外 final-only used=None，synthesis=completed
- turn 1 attempt 0: valid=True fmt=valid protocol=normal parsed=expert_call/planning gen=236 trunc=False | raw: <planning> Suspected Region: none Visual Observation: 图像前景为一本打开的书，书页上有文字，书页下方有一盆绿色植物，背景为一个黑色键盘。书页和植物的边缘有明显的拼接痕迹，植物部分与书页的过渡区域不自然，存在明显的边界错位和阴影不连续。键盘部分细节清晰，但书页和植物部分的纹理和光照与背景不完全协调，存在局部不自然的拼接感。 Suspected Anomalies: 书页下方植物部分与书页的过渡区域存在明显的拼接痕迹，边界错位，阴影不连续，疑似局部内容被替换或拼接。…
- turn 2 attempt 0: valid=True fmt=valid protocol=normal parsed=Fake/Tampered conflict=False gen=511 trunc=False | raw: <reasoning> TruFor 返回的局部篡改检测分数为 0.9978，远高于其诊断阈值 0.5，且其主要候选 c1（bbox [637, 120, 1000, 1000]）的区域响应为 0.986（区域响应很强），同区可靠性为 0.954（高），满足强候选条件。该候选区域覆盖图像右下角约 29.2% 的面积，与原图中书页下方植物部分的过渡区域高度重合。原图中该区域存在明显的拼接痕迹、边界错位和阴影不连续，与 TruFor 的高响应区域完全吻合。该区域无可见水印、logo、时间戳、边框或文字等非内容结构能解释…
- 标签校验检查：[{"turn": 2, "status": "pass", "candidate_verdict": "Fake", "candidate_local": "Tampered", "reason": null, "feedback": null}]
- LAST CHECK 事件：无
- 预算消耗：普通轮次上限6、专家上限5；见上表 turn/calls。

#### eb_gen_016_letter_style_real__edited
- 最终：Fake/Tampered，校验 pass，额外 final-only used=None，synthesis=completed
- turn 1 attempt 0: valid=True fmt=valid protocol=normal parsed=expert_call/planning gen=191 trunc=False | raw: <planning> Suspected Region: none Visual Observation: 图像展示了一面红砖墙，砖块排列整齐，表面有自然的磨损和污渍。墙面上嵌有白色字母“ann”和“ra”，中间夹着一朵黄色的向日葵。砖缝中的灰浆颜色与砖块一致，整体纹理和光影自然。右下角有“Imagen”水印。 Suspected Anomalies: 无明显异常，但向日葵颜色过于鲜艳且边缘略显不自然，字母与砖墙的结合处有轻微不协调感，可能为后期添加。 Tool Target & Hypothesis: <call…
- turn 2 attempt 0: valid=True fmt=valid protocol=normal parsed=Uncertain/Uncertain conflict=False gen=415 trunc=False | raw: <reasoning> PROBE 已测量整图真伪，其原始分数为 0.2503，落在 [0.2, 0.4) 区间（较低档），方向为 Real，表明整图 AI 生成嫌疑被减弱，但不单独支持整体 Real，也不排除局部编辑。该分数未校准，不能直接作为概率，仅作为方向性信号。图像中存在可能的局部编辑嫌疑（如向日葵颜色过于鲜艳、字母与砖墙结合处不协调），但 PROBE 未检测到整体生成性，因此不能直接推断整体为 Fake。局部编辑问题尚未测量，需调用局部工具（trufor 或 pim）以确认是否存在内容添加、删除或替换。由…
- turn 3 attempt 0: valid=True fmt=valid protocol=normal parsed=expert_call/planning gen=208 trunc=False | raw: <planning> Suspected Region: [300, 300, 600, 600]（向日葵与字母所在区域） Visual Observation: 向日葵颜色过于鲜艳，边缘略显不自然，与砖墙结合处有轻微不协调感；字母“ann”和“ra”与砖墙纹理不完全融合，可能为后期添加。 Suspected Anomalies: 向日葵颜色和边缘不自然，字母与砖墙结合处不协调，可能为局部编辑。 Tool Target & Hypothesis: <call_trufor>[300, 300, 600, 600]<…
- turn 4 attempt 0: valid=True fmt=valid protocol=normal parsed=Fake/Tampered conflict=False gen=509 trunc=False | raw: <reasoning> TruFor 已测量局部编辑，其图级异常分数为 0.7992（高于诊断阈值），表明存在局部篡改候选。主要候选 c1（bbox [332, 719, 562, 1000]）响应 0.765（区域响应明显），同区可靠性 0.507（中等），覆盖原图 4.3%。该候选区域位于向日葵与字母“ra”下方，原图显示砖墙纹理自然，但该区域异常响应与砖墙纹理不完全融合，可能为后期添加。c1 的响应位置与原图内容吻合，且无具体自然结构（如水印、边框、文字）能解释其位置和形状，因此支持局部 Tampered。P…
- turn 5 attempt 0: valid=True fmt=valid protocol=normal parsed=Fake/Tampered conflict=False gen=436 trunc=False | raw: <reasoning> TruFor 已测局部编辑，其主要候选 c1（bbox [332, 719, 562, 1000]）响应 0.765（区域响应明显），同区可靠性 0.507（中等），虽未达强候选标准（响应≥0.75 且可靠性≥0.60），但结合原图内容（该区域与砖墙纹理不完全融合，可能为后期添加）及无具体自然结构（如水印、边框、文字）能解释其位置和形状，足以支持局部 Tampered。PIM 尚未测量，但 TruFor 已提供足够局部证据支持 Tampered，无需补测。结论：局部 Tampered，总体 …
- 标签校验检查：[{"turn": 5, "status": "pass", "candidate_verdict": "Fake", "candidate_local": "Tampered", "reason": null, "feedback": null}]
- LAST CHECK 事件：[{"turn": 2, "kind": "closing_gap", "candidate_verdict": null, "issues": null, "after_check": "called", "called_tool": null, "called_expert": "trufor_expert"}, {"turn": 2, "kind": "coverage_review", "candidate_verdict": "Uncertain", "issues": ["local_uncertain_without_trufor"], "after_check": "called", "called_tool": "trufor", "called_expert": null}, {"turn": 4, "kind": "local_closing", "candidate_verdict": "Fake", "issues": ["tampered_without_strong_candidate"], "after_check": "concluded_without_new_measurement", "called_tool": null, "called_expert": null}]
- 预算消耗：普通轮次上限6、专家上限5；见上表 turn/calls。

### A1
#### columbia__canong3_kodakdcs330_sub_13__edited
- 最终：Fake/Tampered，校验 pass，额外 final-only used=False，synthesis=completed
- turn 1 attempt 0: valid=True fmt=valid protocol=normal parsed=expert_call/planning gen=257 trunc=False | raw: <planning> Suspected Region: none Visual Observation: 图像左侧显示电脑显示器的一部分，屏幕上有蓝色天空和山脉的壁纸，以及垂直排列的文件夹图标。右侧是绿色植物的叶子，部分叶子遮挡了背景中的粉色物体（可能是椅子或沙发）。图像中间有一条明显的垂直分界线，左侧为显示器，右侧为植物，两者在视觉上被强行拼接，边缘处有不自然的过渡和阴影缺失。整体画面存在明显的拼接痕迹，像是将两个不同场景的图像合成。 Suspected Anomalies: 图像左右两侧的场景在光照、阴影和透…
- turn 2 attempt 0: valid=False fmt=repetition_degenerate protocol=normal parsed=expert_call/planning gen=2048 trunc=True | raw: <reasoning> PROBE 已测量整图真伪，其原始分数为 6.3e-05，位于 [0.0, 0.2) 低档，大幅减弱整图 AI 生成嫌疑，方向为 Real。该分数未校准，不能直接作为 Real/Fake 的概率，但其低值表明图像整体更符合真实拍摄而非AI生成。然而，图像存在明显的拼接痕迹（如左右两侧场景光照、阴影、透视不一致，中间垂直分界线突兀），这暗示可能存在局部编辑，而 PROBE 无法检测局部编辑，其低分不否定局部编辑的可能性。因此，虽然整图整体倾向 Real，但局部编辑的疑点仍需进一步验证。  由于…
- turn 2 attempt 1: valid=True fmt=valid protocol=normal parsed=expert_call/planning gen=244 trunc=False | raw: <reasoning> PROBE 的原始分数为 6.3e-05，位于 [0.0, 0.2) 低档，大幅减弱整图 AI 生成嫌疑，方向为 Real，但不单独建立整体真实，也不排除局部编辑。图像存在明显的拼接痕迹（如中间垂直分界线、光照与阴影不一致、植物与显示器背景纹理不匹配），提示可能存在局部编辑。由于 PROBE 仅评估整图生成性，未涉及局部编辑，且其低分不能排除局部编辑，因此需进一步调用局部编辑工具（trufor 或 pim）以确认是否存在局部内容添加、删除或替换。当前尚未调用任何局部工具，因此无法判断局部是否…
- turn 3 attempt 0: valid=True fmt=valid protocol=normal parsed=Fake/Tampered conflict=False gen=586 trunc=False | raw: <reasoning> TruFor 的局部编辑检测分数为 0.99939，远高于其诊断阈值，且其主要候选 c1（bbox [0, 321, 873, 996]）的区域响应为 0.946（区域响应很强），同区可靠性为 0.924（高），表明该区域存在显著的局部编辑嫌疑。该候选区域覆盖图像右侧大部分植物区域，与原图中植物与显示器背景的拼接痕迹高度重合。原图中该区域的植物纹理与左侧显示器背景的光照、阴影和透视不一致，且中间存在明显的垂直分界线，这些视觉异常与 TruFor 的高响应区域完全吻合。由于该响应区域的可靠性高…
- 标签校验检查：[{"turn": 3, "status": "pass", "candidate_verdict": "Fake", "candidate_local": "Tampered", "reason": null, "trigger_reason": null, "budget_mode": null, "feedback": null}]
- LAST CHECK 事件：无
- 预算消耗：普通轮次上限6、专家上限5；见上表 turn/calls。

#### columbia__canong3_kodakdcs330_sub_18__edited
- 最终：Fake/Tampered，校验 pass，额外 final-only used=False，synthesis=completed
- turn 1 attempt 0: valid=True fmt=valid protocol=normal parsed=expert_call/planning gen=236 trunc=False | raw: <planning> Suspected Region: none Visual Observation: 图像前景为一本打开的书，书页上有文字，书页下方有一盆绿色植物，背景为一个黑色键盘。书页和植物的边缘有明显的拼接痕迹，植物部分与书页的过渡区域不自然，存在明显的边界错位和阴影不连续。键盘部分细节清晰，但书页和植物部分的纹理和光照与背景不完全协调，存在局部不自然的拼接感。 Suspected Anomalies: 书页下方植物部分与书页的过渡区域存在明显的拼接痕迹，边界错位，阴影不连续，疑似局部内容被替换或拼接。…
- turn 2 attempt 0: valid=True fmt=valid protocol=normal parsed=Fake/Tampered conflict=False gen=511 trunc=False | raw: <reasoning> TruFor 返回的局部篡改检测分数为 0.9978，远高于其诊断阈值 0.5，且其主要候选 c1（bbox [637, 120, 1000, 1000]）的区域响应为 0.986（区域响应很强），同区可靠性为 0.954（高），满足强候选条件。该候选区域覆盖图像右下角约 29.2% 的面积，与原图中书页下方植物部分的过渡区域高度重合。原图中该区域存在明显的拼接痕迹、边界错位和阴影不连续，与 TruFor 的高响应区域完全吻合。该区域无可见水印、logo、时间戳、边框或文字等非内容结构能解释…
- 标签校验检查：[{"turn": 2, "status": "pass", "candidate_verdict": "Fake", "candidate_local": "Tampered", "reason": null, "trigger_reason": null, "budget_mode": null, "feedback": null}]
- LAST CHECK 事件：无
- 预算消耗：普通轮次上限6、专家上限5；见上表 turn/calls。

#### eb_gen_016_letter_style_real__edited
- 最终：Fake/Tampered，校验 pass，额外 final-only used=False，synthesis=completed
- turn 1 attempt 0: valid=True fmt=valid protocol=normal parsed=expert_call/planning gen=191 trunc=False | raw: <planning> Suspected Region: none Visual Observation: 图像展示了一面红砖墙，砖块排列整齐，表面有自然的磨损和污渍。墙面上嵌有白色字母“ann”和“ra”，中间夹着一朵黄色的向日葵。砖缝中的灰浆颜色与砖块一致，整体纹理和光影自然。右下角有“Imagen”水印。 Suspected Anomalies: 无明显异常，但向日葵颜色过于鲜艳且边缘略显不自然，字母与砖墙的结合处有轻微不协调感，可能为后期添加。 Tool Target & Hypothesis: <call…
- turn 2 attempt 0: valid=True fmt=valid protocol=normal parsed=Uncertain/Uncertain conflict=False gen=415 trunc=False | raw: <reasoning> PROBE 已测量整图真伪，其原始分数为 0.2503，落在 [0.2, 0.4) 区间（较低档），方向为 Real，表明整图 AI 生成嫌疑被减弱，但不单独支持整体 Real，也不排除局部编辑。该分数未校准，不能直接作为概率，仅作为方向性信号。图像中存在可能的局部编辑嫌疑（如向日葵颜色过于鲜艳、字母与砖墙结合处不协调），但 PROBE 未检测到整体生成性，因此不能直接推断整体为 Fake。局部编辑问题尚未测量，需调用局部工具（trufor 或 pim）以确认是否存在内容添加、删除或替换。由…
- turn 3 attempt 0: valid=True fmt=valid protocol=normal parsed=expert_call/planning gen=208 trunc=False | raw: <planning> Suspected Region: [300, 300, 600, 600]（向日葵与字母所在区域） Visual Observation: 向日葵颜色过于鲜艳，边缘略显不自然，与砖墙结合处有轻微不协调感；字母“ann”和“ra”与砖墙纹理不完全融合，可能为后期添加。 Suspected Anomalies: 向日葵颜色和边缘不自然，字母与砖墙结合处不协调，可能为局部编辑。 Tool Target & Hypothesis: <call_trufor>[300, 300, 600, 600]<…
- turn 4 attempt 0: valid=True fmt=valid protocol=normal parsed=Fake/Tampered conflict=False gen=509 trunc=False | raw: <reasoning> TruFor 已测量局部编辑，其图级异常分数为 0.7992（高于诊断阈值），表明存在局部篡改候选。主要候选 c1（bbox [332, 719, 562, 1000]）响应 0.765（区域响应明显），同区可靠性 0.507（中等），覆盖原图 4.3%。该候选区域位于向日葵与字母“ra”下方，原图显示砖墙纹理自然，但该区域异常响应与砖墙纹理不完全融合，可能为后期添加。c1 的响应位置与原图内容吻合，且无具体自然结构（如水印、边框、文字）能解释其位置和形状，因此支持局部 Tampered。P…
- turn 5 attempt 0: valid=True fmt=valid protocol=normal parsed=Fake/Tampered conflict=False gen=436 trunc=False | raw: <reasoning> TruFor 已测局部编辑，其主要候选 c1（bbox [332, 719, 562, 1000]）响应 0.765（区域响应明显），同区可靠性 0.507（中等），虽未达强候选标准（响应≥0.75 且可靠性≥0.60），但结合原图内容（该区域与砖墙纹理不完全融合，可能为后期添加）及无具体自然结构（如水印、边框、文字）能解释其位置和形状，足以支持局部 Tampered。PIM 尚未测量，但 TruFor 已提供足够局部证据支持 Tampered，无需补测。结论：局部 Tampered，总体 …
- 标签校验检查：[{"turn": 5, "status": "pass", "candidate_verdict": "Fake", "candidate_local": "Tampered", "reason": null, "trigger_reason": null, "budget_mode": null, "feedback": null}]
- LAST CHECK 事件：[{"turn": 2, "kind": "closing_gap", "candidate_verdict": null, "issues": null, "after_check": "called", "called_tool": null, "called_expert": "trufor_expert"}, {"turn": 2, "kind": "coverage_review", "candidate_verdict": "Uncertain", "issues": ["local_uncertain_without_trufor"], "after_check": "called", "called_tool": "trufor", "called_expert": null}, {"turn": 4, "kind": "local_closing", "candidate_verdict": "Fake", "issues": ["tampered_without_strong_candidate"], "after_check": "concluded_without_new_measurement", "called_tool": null, "called_expert": null}]
- 预算消耗：普通轮次上限6、专家上限5；见上表 turn/calls。

## 4. 历史原始输出离线回放（非真实推理）

回放脚本 `scripts/replay_historical_validation_14169.py` 使用历史 §14.152 旧冲突原始输出（sub13、eb016）连续5次作为 turn2–6 正式裁决，再以历史 §14.154 修正输出作为 turn7 响应；sub18 历史旧轨迹已合法，用正常单次合法裁决回放。控制器使用 mock 本地专家与 scripted client；**没有加载/调用真实模型权重**，仅验证 validation/priority feedback/预算行为。合成在 scripted client 下 `client_interface_unavailable`，不用于评价 synthesis。

| 样本 | 版本 | 回放模式 | 最终标签 | 校验状态 | 失败 | extra used/status | 轮次 | 校验反馈条数 | 四点反馈 | 局部降级审计 |
|---|---|---|---|---|---|---|---|---:|---|---|
| columbia_sub_13__edited | A0 main | historical_conflict_output_x5_then_historical_correction | Fake/Tampered | pass_after_correction | False | None/None | 7 | 1 | False | None |
| columbia_sub_18__edited | A0 main | historical_legal_verdict_normal_pass | Fake/Tampered | pass | False | None/None | 4 | 0 | False | None |
| eb016_edited | A0 main | historical_conflict_output_x5_then_historical_correction | Uncertain/Tampered | failed | True | None/None | 6 | 1 | False | None |
| columbia_sub_13__edited | A1 fixed | historical_conflict_output_x5_then_historical_correction | Fake/Tampered | pass_after_correction | False | False/None | 7 | 4 | True | None |
| columbia_sub_18__edited | A1 fixed | historical_legal_verdict_normal_pass | Fake/Tampered | pass | False | False/None | 4 | 0 | False | None |
| eb016_edited | A1 fixed | historical_conflict_output_x5_then_historical_correction | Fake/Tampered | pass_after_correction | False | False/None | 7 | 4 | True | None |

回放要点：
- A0 main：sub13 经 LAST CHECK/证据检查/旧最终门禁多轮重写后偶然转 Fake/Tampered（7轮、1条旧校验反馈、非优先四点、无 extra/审计字段）；eb016 在预算边界以 `budget_exhausted` 失败（6轮、failed、synthesis 跳过），复现了历史风险路径。
- A1 fixed：sub13/eb016 在 turn2 起即优先投递四点合并校验反馈（各4条校验反馈，期间无 LAST CHECK 抢跑），最终保留局部 Tampered 并修正总体 Fake，`pass_after_correction`、`verdict_validation_failed=false`、`local_downgrade_audit=null`（无局部降级），无非法工具执行。
- 注意：A1 回放中第6个冲突轮后因历史输出含 fabricated value/evidence 触发证据检查重写轮，故 extra_final_only 未在该回放实际触发（used=false）；额外 final-only 路径由 `tests/test_final_validation_budget_14169.py` 的末轮/强制结案/额外轮用例覆盖。主/固两版回放的 synthesis 都因 scripted client 接口不完整失败，不代表真实 synthesis 行为；真实推理 synthesis 3/3 completed。

## 5. 第一阶段结论
- 真实推理 A0/A1 3/3 均合法 Fake/Tampered、both-correct 3/3、无局部降级、无额外专家调用、无校验失败、独立 synthesis 3/3 完成；A1 未改变正常合法裁决路径，新增 `turn_accounting`/`extra_final_only` 审计字段可用。
- 当前 main 真实推理未复现历史冲突，已按要求用历史原始输出离线回放区分：旧 main 路径在 eb016 回放中预算边界失败，修复版将冲突优先为四点合并反馈并最终合法修正、无局部降级。
- 第一阶段通过，自动继续第二阶段原16图 A0/A1 串行对照。
