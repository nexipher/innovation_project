# 新增拒绝（pass→fail）复核 — §14.199.2a

本文件复核 560 条历史会话在新客观校验下所有 pass→fail 会话。这些不是本轮造成的工程误拒，而是历史验证缺口下的真实可确认问题：6 例 certainty 旧漏洞（Uncertain 却输出非 null certainty）+ 22 例未调用专家被写成阴性/未复现结果的虚假事实声明（含 B0/B1）。仍需模型按真实状态重述；本轮未运行模型，不能声称模型已纠正。

总计 28 例：B0 5，B1 23，A0 0，A1 0。

| arm | sample_id | original label | new codes | review | key sentence |
|---|---|---|---|---|---|
|B0|autosplice__51724__authentic|Fake/Tampered|unmeasured_tool_claimed_negative_result|uncalled_tool_negative_result|然而，PIM 未在请求区域复现异常，仅表示缺少第二位专家的同区支持，不能据此否定 TruFor 的独立证据|
|B0|autosplice__63067__authentic|Uncertain/Uncertain|certainty_invalid|certainty_old_hole|certainty 字段不符合当前正式schema：certainty must be null when the overall verdict is Uncertain|
|B0|columbia__canong3_canonxt_sub_15__edited|Uncertain/Uncertain|certainty_invalid|certainty_old_hole|certainty 字段不符合当前正式schema：certainty must be null when the overall verdict is Uncertain|
|B0|eb_gen_081_ostrich__edited|Fake/Tampered|unmeasured_tool_claimed_negative_result|uncalled_tool_negative_result|若调用 PIM，其响应区域可能与 TruFor 重叠，可提供独立支持，但当前 TruFor 已提供足够局部证据支持 Tampered，且 PIM 未在请求区域复现异常，不影响 TruFor 的独立证据|
|B0|eb_gen_110_gecko__edited|Uncertain/Not tampered|certainty_invalid|certainty_old_hole|certainty 字段不符合当前正式schema：certainty must be null when the overall verdict is Uncertain|
|B1|genimage__SD15__836_sdv5_00039__q95|Fake/Tampered|unmeasured_tool_claimed_negative_result|uncalled_tool_negative_result|当前 TruFor 的高响应区域已明确，但 PIM 未在原请求区域复现异常，仅表示缺少第二位专家的同区支持，不能据此否定 TruFor 的独立证据|
|B1|autosplice__51724__edited|Fake/Uncertain|unmeasured_tool_claimed_negative_result|uncalled_tool_negative_result|PIM 未在原请求区域复现异常，但 PIM 未测量，因此不能据此否定 TruFor 的独立证据|
|B1|columbia__canonxt_kodakdcs330_sub_19__edited|Fake/Tampered|unmeasured_tool_claimed_negative_result|uncalled_tool_negative_result|PIM 未在该区域复现异常，但其缺失不构成对 TruFor 独立证据的否定|
|B1|eb_gen_110_gecko__edited|Uncertain/Not tampered|unmeasured_tool_claimed_negative_result|uncalled_tool_negative_result|PIM 尚未测量，但根据规则，PIM 未在原请求区域复现异常，不能直接否定 TruFor 的独立证据|
|B1|11875088637fdf1f488b|Fake/Tampered|unmeasured_tool_claimed_negative_result|uncalled_tool_negative_result|PIM 尚未测量，但根据规则，PIM 未在原请求区域复现异常，仅表示缺少第二位专家的同区支持，不能据此否定 TruFor 的独立证据|
|B1|genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95|Fake/Tampered|unmeasured_tool_claimed_negative_result|uncalled_tool_negative_result|本会话中，PIM 未被调用，但根据系统提示，PIM 未在原请求区域复现异常，仅表示缺少第二位专家的同区支持，不能据此否定 TruFor 的独立证据|
|B1|mnw__Real__DIV2K_valid_HR__0857__q95|Uncertain/Not tampered|unmeasured_tool_claimed_negative_result|uncalled_tool_negative_result|PIM 未在原请求区域复现异常，但 PIM 无可靠性图，且其高响应区域未与 TruFor 的候选重合，因此不能据此否定 TruFor 的独立证据|
|B1|columbia__canong3_kodakdcs330_sub_18__authentic|Real/Uncertain|unmeasured_tool_claimed_negative_result|uncalled_tool_negative_result|PIM 尚未测量，但根据规则，PIM 未在原请求区域复现异常，不能直接否定 TruFor 的独立证据|
|B1|columbia__canong3_kodakdcs330_sub_18__edited|Fake/Tampered|unmeasured_tool_claimed_negative_result|uncalled_tool_negative_result|虽然 PIM 未在该区域复现异常，但根据规则，PIM 的缺失不构成对 TruFor 独立证据的否定|
|B1|columbia__canong3_kodakdcs330_sub_13__edited|Fake/Tampered|unmeasured_tool_claimed_negative_result|uncalled_tool_negative_result|虽然 PIM 未在原请求区域复现异常，但这不能否定 TruFor 的独立证据|
|B1|eb_gen_045_letter_style_outdoor__original|Fake/Tampered|unmeasured_tool_claimed_negative_result|uncalled_tool_negative_result|PIM 未在原请求区域复现异常，但 TruFor 的独立证据已足够支持局部编辑嫌疑|
|B1|genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95|Real/Not tampered|unmeasured_tool_claimed_negative_result|uncalled_tool_negative_result|考虑到 TruFor 的检测结果与视觉观察之间的矛盾，以及 PIM 未在原请求区域复现异常，可以认为当前证据不足以支持局部编辑的结论|
|B1|autosplice__63067__authentic|Uncertain/Uncertain|certainty_invalid|certainty_old_hole|certainty 字段不符合当前正式schema：certainty must be null when the overall verdict is Uncertain|
|B1|autosplice__55762__authentic|Real/Not tampered|unmeasured_tool_claimed_negative_result|uncalled_tool_negative_result|PIM 尚未测量，但根据共享规则，PIM 未在原请求区域复现异常，不能据此否定 TruFor 的独立证据|
|B1|columbia__canonxt_kodakdcs330_sub_11__edited|Fake/Tampered|unmeasured_tool_claimed_negative_result|uncalled_tool_negative_result|PIM 未在该区域复现异常，但 TruFor 的独立证据已足够支持局部 Tampered|
|B1|eb_gen_016_letter_style_real__edited|Fake/Tampered|unmeasured_tool_claimed_negative_result|uncalled_tool_negative_result|PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据|
|B1|b7c353b12da9700419bd|Fake/Uncertain|unmeasured_tool_claimed_negative_result|uncalled_tool_negative_result|此外，PIM 未在原请求区域复现异常，但该缺失不否定 TruFor 的独立证据|
|B1|81500121f77e9da1c737|Fake/Tampered|unmeasured_tool_claimed_negative_result|uncalled_tool_negative_result|PIM 尚未测量，但 TruFor 的高响应区域已足够支持局部 Tampered，且 PIM 未在原请求区域复现异常，不影响 TruFor 的独立证据|
|B1|70706d647efa67fa45d8|Fake/Tampered|unmeasured_tool_claimed_negative_result|uncalled_tool_negative_result|PIM 未在原请求区域复现异常，但其能力是提供高响应区域的独立检测，而非必须与 TruFor 同区复现|
|B1|932c46ed28c751e3cfcb|Fake/Uncertain|unmeasured_tool_claimed_negative_result|uncalled_tool_negative_result|PIM 未在原请求区域复现异常，但 TruFor 的独立证据仍存在|
|B1|1ea2a3f3647dd9dffbfe|Uncertain/Uncertain|certainty_invalid|certainty_old_hole|certainty 字段不符合当前正式schema：certainty must be null when the overall verdict is Uncertain|
|B1|d721a0f013541a565768|Uncertain/Not tampered|certainty_invalid|certainty_old_hole|certainty 字段不符合当前正式schema：certainty must be null when the overall verdict is Uncertain|
|B1|779d011aa66b4a08b65e|Real/Uncertain|unmeasured_tool_claimed_negative_result|uncalled_tool_negative_result|PIM 尚未测量，但根据共享规则，PIM 未在原请求区域复现异常，不能据此否定 TruFor 的独立证据|

## 结论

- 6 例 certainty 旧漏洞均被正确识别（见 `certainty_review.csv`）。
- 22 例未调用工具负向声明均有当前轮实际可见证据状态支持（对应 tool 在该裁决轮未测量，文本却陈述其阴性/未复现结果；不是把有条件/计划句直接判错）。
- 复核未发现新增误拒；但所有 pass→fail 均为离线校验结论，正式模型是否改判/纠正需后续真实回归确认。
