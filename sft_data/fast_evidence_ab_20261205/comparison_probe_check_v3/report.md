# 低 PROBE 检查执行修复（main / e907e80 / low-probe check v2）

## 配置

- 12 图沿用 `sft_data/fast_evidence_ab_20261205/samples.json`；Base Qwen non-thinking、三专家、同 cache、FIRST LOOK=false、LAST CHECK=false。
- main：`d6fea6d2`；上一版：`e907e80`（closing gate）；本版：low-PROBE check + call/fallback fix。

## 总览

| 指标 | main | e907e80 | low-probe check v2 |
|---|---|---|---|
| 总体正确 | 7/12 | 7/12 | 6/12 |
| 编辑图判 Fake | 1/6 | 1/6 | 0/6 |
| 未编辑真实图误报 Fake | 0/3 | 0/3 | 0/3 |
| 弃权 | 0/12 | 0/12 | 2/12 |
| 一次调用判对 | 6/12 | 7/12 | 3/12 |
| 平均专家调用 | 1.08 | 1.0 | 1.75 |
| 平均耗时 s | 20.46 | 27.19 | 80.0 |
| 总耗时 s | 245.6 | 326.3 | 960.0 |
| 首调 probe/pim | 12/0 | 11/1 | 11/1 |
| probe/trufor/pim 调用 | 12/1/0 | 11/0/1 | 11/8/2 |

## 逐图

| 样本 | 真值 | main | e907e80 | low-probe check v2 | 逐轮结案判断 |
|---|---|---|---|---|---|
| autosplice__55810__0__edited | Fake | Real (probe, 45.83s) | Real (probe, 52.41s) | Real (probe→trufor, 142.29s) | 是/verdict:Real/evidence_check；否（由调用动作确认）/call:trufor/call_confirmed_no；缺/verdict:Real/violation；缺/call:pim/violation；缺/call:pim/violation |
| autosplice__67038__0__edited | Fake | Real (probe, 13.09s) | Real (probe, 19.53s) | Real (probe→trufor→pim, 97.13s) | 是/verdict:Real/evidence_check；否（由调用动作确认）/call:trufor/call_confirmed_no；缺/verdict:Real/violation；缺/call:pim/violation；否/call:pim/pass |
| autosplice__55526__0__edited | Fake | Real (probe, 14.36s) | Real (probe, 19.48s) | Real (probe→trufor, 98.89s) | 是/verdict:Real/evidence_check；否（由调用动作确认）/call:trufor/call_confirmed_no；缺/verdict:Real/violation；缺/call:pim/violation；缺/call:pim/violation |
| columbia__canong3_canonxt_sub_09__edited | Fake | Real (probe, 16.82s) | Real (probe, 22.69s) | Uncertain (probe→trufor, 98.22s) | 是/verdict:Real/evidence_check；否（由调用动作确认）/call:trufor/call_confirmed_no；缺/verdict:Uncertain/violation；缺/call:pim/violation；缺/call:pim/violation |
| columbia__canong3_kodakdcs330_sub_01__edited | Fake | Real (probe, 17.34s) | Real (probe, 20.48s) | Real (probe→trufor, 90.61s) | 是/verdict:Real/evidence_check；否（由调用动作确认）/call:trufor/call_confirmed_no；缺/verdict:Real/violation；缺/call:pim/violation；缺/call:pim/violation |
| columbia__canong3_canonxt_sub_12__edited | Fake | Fake (probe→trufor, 42.89s) | Fake (pim, 71.83s) | Uncertain (pim, 70.66s) | 缺/verdict:Fake/violation；缺/call:trufor/violation；是/verdict:Fake/pass |
| autosplice__39406__authentic | Real | Real (probe, 14.69s) | Real (probe, 19.92s) | Real (probe→trufor, 110.0s) | 是/verdict:Real/evidence_check；否（由调用动作确认）/call:trufor/call_confirmed_no；缺/verdict:Real/violation；缺/call:pim/violation；缺/call:pim/violation |
| autosplice__47131__authentic | Real | Real (probe, 14.91s) | Real (probe, 19.78s) | Real (probe→trufor, 90.71s) | 是/verdict:Real/evidence_check；否（由调用动作确认）/call:trufor/call_confirmed_no；缺/verdict:Real/violation；缺/call:pim/violation；缺/call:pim/violation |
| autosplice__52926__authentic | Real | Real (probe, 15.45s) | Real (probe, 21.83s) | Real (probe→trufor, 101.06s) | 是/verdict:Real/evidence_check；否（由调用动作确认）/call:trufor/call_confirmed_no；缺/verdict:Real/violation；缺/call:pim/violation；缺/call:pim/violation |
| genimage__adm__508 | Fake | Fake (probe, 16.93s) | Fake (probe, 17.9s) | Fake (probe, 19.4s) | 是/verdict:Fake/pass |
| genimage__sd15__352 | Fake | Fake (probe, 16.34s) | Fake (probe, 20.12s) | Fake (probe, 20.56s) | 是/verdict:Fake/pass |
| genimage__midjourney__165 | Fake | Fake (probe, 16.93s) | Fake (probe, 20.34s) | Fake (probe, 20.51s) | 是/verdict:Fake/pass |

## 重点

- Midjourney 165：probe 单调用 Fake，一次调用判对。
- 低 PROBE 检查在 8/12 触发；纠正后缺 closing 的合法 TruFor 调用被执行（8 张实际 probe→trufor），但局部返回后模型仍不写 closing，继续被判格式错误。
- 5 张编辑漏检中，COL sub_09 补调 TruFor 后变 Uncertain；AS 55810/67038/55526、COL kodak_sub_01 补测后仍 Real；无一张挽回。COL sub_12 仍 PIM 单调用，最终 Uncertain，未达 Fake 目标。
- 3 张未编辑真实图均 probe→trufor，最终 Real；无新增误报或弃权，但每张多 1 次专家调用。
- 兜底 Real 低 PROBE 检查未再出现仅 PROBE 的 Real；但局部测量存在后，模型仍可判 Real。总体 6/12，编辑 Fake 0/6，弃权 2/12，一次调用判对 3/12。

