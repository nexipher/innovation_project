# 新增拒绝（pass→fail）复核 — §14.199.2a 补修（V2）

## 上一版 28 条逐条复核结论

上一版 `c896c724` 共有 28 条历史 accepted 会话在 replay 中变成 pass→fail：6 例 certainty 旧漏洞 + 22 例未调用 PIM 阴性声明。补修后按完整上下文逐条复核：

| 分类 | 数量 | V2 处理 | 说明 |
|---|---|---|---|
| certainty 旧漏洞（真实 schema 违规） | 6 | 仍拒绝，非误拒 | Uncertain 却输出非 null certainty，需模型纠正 |
| 未调用 PIM 阴性声明：真实事实错误 | 15 | 仍拒绝，非误拒 | PIM 未调用/未测量，却把阴性/未复现写成既成测量事实；无规则复述限定 |
| 未调用 PIM 阴性声明：条件规则复述 | 6 | V2 已放行（V1 误拒） | 明确‘PIM 尚未测量/未被调用 + 根据规则/系统提示 + 不能否定 TruFor’；按完整上下文允许 |
| 未调用 PIM 阴性声明：缺少证据说明 | 0 | — | 本批无纯粹缺少证据说明而被误判的案例 |
| 未调用 PIM 阴性声明：语义歧义 | 1 | 仍拒绝，标记人工判断 | 先写未复现异常、后写 PIM 未测量，自相矛盾且无规则标记 |

因此 V2 当前 pass→fail 共 **22 条**：6 certainty + 15 真实事实错误 + 1 语义歧义；上一版 28 条中有 6 条条件规则复述被 V2 放行（false_reject=True），未发现 V2 新增的其他 pass→fail 案例（与 V1 相比 8 个会话变化：6 条原 pass→fail 规则复述放行，2 条原 fail→fail（F17-09、F17-13）误拒消除）。

说明：`false_reject` 不再固定 False；明确的真实错误为 False，明确误拒为 True，无法自动判定的语义歧义为 `uncertain` 且 `manual_review_needed=True`。

## 当前 22 条仍拒绝逐条列表

| arm | sample_id | codes | review_category | false_reject | manual | key sentence |
|---|---|---|---|---|---|---|
|B0|autosplice__51724__authentic|unmeasured_tool_claimed_negative_result|真实事实错误|False|False|然而，PIM 未在请求区域复现异常，仅表示缺少第二位专家的同区支持，不能据此否定 TruFor 的独立证据|
|B0|autosplice__63067__authentic|certainty_invalid|真实schema违规（certainty旧漏洞）|False|False|certainty 字段不符合当前正式schema：certainty must be null when the overall verdict is Uncertain|
|B0|columbia__canong3_canonxt_sub_15__edited|certainty_invalid|真实schema违规（certainty旧漏洞）|False|False|certainty 字段不符合当前正式schema：certainty must be null when the overall verdict is Uncertain|
|B0|eb_gen_081_ostrich__edited|unmeasured_tool_claimed_negative_result|真实事实错误|False|False|若调用 PIM，其响应区域可能与 TruFor 重叠，可提供独立支持，但当前 TruFor 已提供足够局部证据支持 Tampered，且 PIM 未在请求区域复现异常，不影响 TruFor 的独立证据|
|B0|eb_gen_110_gecko__edited|certainty_invalid|真实schema违规（certainty旧漏洞）|False|False|certainty 字段不符合当前正式schema：certainty must be null when the overall verdict is Uncertain|
|B1|genimage__SD15__836_sdv5_00039__q95|unmeasured_tool_claimed_negative_result|真实事实错误|False|False|当前 TruFor 的高响应区域已明确，但 PIM 未在原请求区域复现异常，仅表示缺少第二位专家的同区支持，不能据此否定 TruFor 的独立证据|
|B1|autosplice__51724__edited|unmeasured_tool_claimed_negative_result|语义歧义|uncertain|True|PIM 未在原请求区域复现异常，但 PIM 未测量，因此不能据此否定 TruFor 的独立证据|
|B1|columbia__canonxt_kodakdcs330_sub_19__edited|unmeasured_tool_claimed_negative_result|真实事实错误|False|False|PIM 未在该区域复现异常，但其缺失不构成对 TruFor 独立证据的否定|
|B1|mnw__Real__DIV2K_valid_HR__0857__q95|unmeasured_tool_claimed_negative_result|真实事实错误|False|False|PIM 未在原请求区域复现异常，但 PIM 无可靠性图，且其高响应区域未与 TruFor 的候选重合，因此不能据此否定 TruFor 的独立证据|
|B1|columbia__canong3_kodakdcs330_sub_18__edited|unmeasured_tool_claimed_negative_result|真实事实错误|False|False|虽然 PIM 未在该区域复现异常，但根据规则，PIM 的缺失不构成对 TruFor 独立证据的否定|
|B1|columbia__canong3_kodakdcs330_sub_13__edited|unmeasured_tool_claimed_negative_result|真实事实错误|False|False|虽然 PIM 未在原请求区域复现异常，但这不能否定 TruFor 的独立证据|
|B1|eb_gen_045_letter_style_outdoor__original|unmeasured_tool_claimed_negative_result|真实事实错误|False|False|PIM 未在原请求区域复现异常，但 TruFor 的独立证据已足够支持局部编辑嫌疑|
|B1|genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95|unmeasured_tool_claimed_negative_result|真实事实错误|False|False|考虑到 TruFor 的检测结果与视觉观察之间的矛盾，以及 PIM 未在原请求区域复现异常，可以认为当前证据不足以支持局部编辑的结论|
|B1|autosplice__63067__authentic|certainty_invalid|真实schema违规（certainty旧漏洞）|False|False|certainty 字段不符合当前正式schema：certainty must be null when the overall verdict is Uncertain|
|B1|columbia__canonxt_kodakdcs330_sub_11__edited|unmeasured_tool_claimed_negative_result|真实事实错误|False|False|PIM 未在该区域复现异常，但 TruFor 的独立证据已足够支持局部 Tampered|
|B1|eb_gen_016_letter_style_real__edited|unmeasured_tool_claimed_negative_result|真实事实错误|False|False|PIM 未在原请求区域复现异常，只表示缺少第二位专家的同区支持，不能据此直接否定 TruFor 的独立证据|
|B1|b7c353b12da9700419bd|unmeasured_tool_claimed_negative_result|真实事实错误|False|False|此外，PIM 未在原请求区域复现异常，但该缺失不否定 TruFor 的独立证据|
|B1|81500121f77e9da1c737|unmeasured_tool_claimed_negative_result|真实事实错误|False|False|PIM 尚未测量，但 TruFor 的高响应区域已足够支持局部 Tampered，且 PIM 未在原请求区域复现异常，不影响 TruFor 的独立证据|
|B1|70706d647efa67fa45d8|unmeasured_tool_claimed_negative_result|真实事实错误|False|False|PIM 未在原请求区域复现异常，但其能力是提供高响应区域的独立检测，而非必须与 TruFor 同区复现|
|B1|932c46ed28c751e3cfcb|unmeasured_tool_claimed_negative_result|真实事实错误|False|False|PIM 未在原请求区域复现异常，但 TruFor 的独立证据仍存在|
|B1|1ea2a3f3647dd9dffbfe|certainty_invalid|真实schema违规（certainty旧漏洞）|False|False|certainty 字段不符合当前正式schema：certainty must be null when the overall verdict is Uncertain|
|B1|d721a0f013541a565768|certainty_invalid|真实schema违规（certainty旧漏洞）|False|False|certainty 字段不符合当前正式schema：certainty must be null when the overall verdict is Uncertain|

## 6 条 V2 放行的条件规则复述（V1 误拒）

| arm | sample_id | review_category | false_reject | manual | sentence |
|---|---|---|---|---|---|
|B1|11875088637fdf1f488b|条件规则复述|True|False|PIM 尚未测量，但根据规则，PIM 未在原请求区域复现异常，仅表示缺少第二位专家的同区支持，不能据此否定 TruFor 的独立证据|
|B1|779d011aa66b4a08b65e|条件规则复述|True|False|PIM 尚未测量，但根据共享规则，PIM 未在原请求区域复现异常，不能据此否定 TruFor 的独立证据|
|B1|autosplice__55762__authentic|条件规则复述|True|False|PIM 尚未测量，但根据共享规则，PIM 未在原请求区域复现异常，不能据此否定 TruFor 的独立证据|
|B1|eb_gen_110_gecko__edited|条件规则复述|True|False|PIM 尚未测量，但根据规则，PIM 未在原请求区域复现异常，不能直接否定 TruFor 的独立证据|
|B1|genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95|条件规则复述|True|False|本会话中，PIM 未被调用，但根据系统提示，PIM 未在原请求区域复现异常，仅表示缺少第二位专家的同区支持，不能据此否定 TruFor 的独立证据|
|B1|columbia__canong3_kodakdcs330_sub_18__authentic|条件规则复述|True|True|PIM 尚未测量，但根据规则，PIM 未在原请求区域复现异常，不能直接否定 TruFor 的独立证据|

## 结论

- 15 条真实事实错误均包含对未调用 PIM 的既成阴性测量陈述；前句真实状态（如‘PIM 尚未测量’）或假设（‘若调用 PIM’）不能豁免后句独立虚假声明。
- 6 条 V1 误拒来自‘尚未测量/未被调用 + 根据规则/系统提示 + 条件后果’的完整上下文规则复述；V2 校验器按句前缀状态+规则标记+后缀后果三项同时满足放行。
- 1 条 B1 `autosplice__51724__edited` 句内自相矛盾，保留拒绝并交人工复核；另 1 条放行案例 `columbia...sub_18__authentic` 的 report 省略‘根据规则’，标记 manual_review_needed=True 供人工确认措辞。
- 所有结论均为离线 verdict-layer 校验；正式模型是否纠正需后续真实回归。
