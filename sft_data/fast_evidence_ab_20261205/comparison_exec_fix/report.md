# 快判门控/账本/结案修复（main / e907e80 / exec fix）

## 配置

- 12 图沿用 `sft_data/fast_evidence_ab_20261205/samples.json`；Base Qwen non-thinking、三专家、同 cache、FIRST LOOK=false、LAST CHECK=false。
- main：`d6fea6d2`；上一版：`e907e80`；本版：gate/ledger/verdict correction exec fix。

## 总览

| 指标 | main | e907e80 | exec fix |
|---|---|---|---|
| 总体正确 | 7/12 | 7/12 | 6/12 |
| 编辑图判 Fake | 1/6 | 1/6 | 2/6 |
| 未编辑真实图误报 Fake | 0/3 | 0/3 | 0/3 |
| 弃权 | 0/12 | 0/12 | 5/12 |
| 一次调用判对 | 6/12 | 7/12 | 3/12 |
| 平均专家调用 | 1.08 | 1.0 | 2.25 |
| 平均耗时 s | 20.46 | 27.19 | 73.37 |
| 总耗时 s | 245.6 | 326.3 | 880.5 |
| 首调 probe/pim | 12/0 | 11/1 | 11/1 |
| probe/trufor/pim 调用 | 12/1/0 | 11/0/1 | 12/9/6 |

## 逐图

| 样本 | 真值 | main | e907e80 | exec fix | 逐轮结案判断 |
|---|---|---|---|---|---|
| autosplice__55810__0__edited | Fake | Real (probe, 45.83s) | Real (probe, 52.41s) | Uncertain (probe→trufor→pim, 134.36s) | 是/verdict:Real/evidence_check；否（由调用动作确认）/call:trufor/call_confirmed_no；缺/verdict:Uncertain/violation；否（由调用动作确认）/call:pim/call_confirmed_no；缺/verdict:Uncertain/violation |
| autosplice__67038__0__edited | Fake | Real (probe, 13.09s) | Real (probe, 19.53s) | Uncertain (probe→trufor, 53.23s) | 是/verdict:Real/evidence_check；否（由调用动作确认）/call:trufor/call_confirmed_no；缺/verdict:Uncertain/violation；否/verdict:Uncertain/pass |
| autosplice__55526__0__edited | Fake | Real (probe, 14.36s) | Real (probe, 19.48s) | Real (probe→trufor, 56.45s) | 是/verdict:Real/evidence_check；否（由调用动作确认）/call:trufor/call_confirmed_no；缺/verdict:Real/violation；是/verdict:Real/pass |
| columbia__canong3_canonxt_sub_09__edited | Fake | Real (probe, 16.82s) | Real (probe, 22.69s) | Fake (probe→trufor→pim, 115.42s) | 是/verdict:Real/evidence_check；否（由调用动作确认）/call:trufor/call_confirmed_no；缺/verdict:Fake/violation；否（由调用动作确认）/call:pim/call_confirmed_no；缺/verdict:Fake/violation |
| columbia__canong3_kodakdcs330_sub_01__edited | Fake | Real (probe, 17.34s) | Real (probe, 20.48s) | Uncertain (probe→trufor, 65.92s) | 是/verdict:Real/evidence_check；否（由调用动作确认）/call:trufor/call_confirmed_no；缺/verdict:Uncertain/violation；否/verdict:Uncertain/pass |
| columbia__canong3_canonxt_sub_12__edited | Fake | Fake (probe→trufor, 42.89s) | Fake (pim, 71.83s) | Fake (pim→trufor→probe, 118.9s) | 缺/verdict:Fake/violation；否（由调用动作确认）/call:trufor/call_confirmed_no；缺/verdict:Fake/violation；否（由调用动作确认）/call:probe/call_confirmed_no；缺/verdict:Fake/violation |
| autosplice__39406__authentic | Real | Real (probe, 14.69s) | Real (probe, 19.92s) | Real (probe→trufor→pim, 66.92s) | 是/verdict:Real/evidence_check；否（由调用动作确认）/call:trufor/call_confirmed_no；否（由调用动作确认）/call:pim/call_confirmed_no；缺/verdict:Real/violation；是/verdict:Real/pass |
| autosplice__47131__authentic | Real | Real (probe, 14.91s) | Real (probe, 19.78s) | Uncertain (probe→trufor→pim, 102.95s) | 是/verdict:Real/evidence_check；否（由调用动作确认）/call:trufor/call_confirmed_no；缺/verdict:Real/violation；否（由调用动作确认）/call:pim/call_confirmed_no；缺/verdict:Real/violation |
| autosplice__52926__authentic | Real | Real (probe, 15.45s) | Real (probe, 21.83s) | Uncertain (probe→trufor→pim, 107.79s) | 是/verdict:Real/evidence_check；否（由调用动作确认）/call:trufor/call_confirmed_no；缺/verdict:Real/violation；否（由调用动作确认）/call:pim/call_confirmed_no；缺/verdict:Real/violation |
| genimage__adm__508 | Fake | Fake (probe, 16.93s) | Fake (probe, 17.9s) | Fake (probe, 17.94s) | 是/verdict:Fake/pass |
| genimage__sd15__352 | Fake | Fake (probe, 16.34s) | Fake (probe, 20.12s) | Fake (probe, 20.1s) | 是/verdict:Fake/pass |
| genimage__midjourney__165 | Fake | Fake (probe, 16.93s) | Fake (probe, 20.34s) | Fake (probe, 20.5s) | 是/verdict:Fake/pass |

## 重点

- Midjourney 165：probe 单调用 Fake，20.5 s，一次调用判对。
- COL sub_09：probe→trufor→pim 合法补测全部执行，最终 Fake；这是本轮唯一补测后判对的编辑漏检。
- COL sub_12：账本不再把“局部编辑”误归 TruFor，最终 Fake 通过账本；但实际调用为 pim→trufor→probe 三次，不是 PIM 单次。首轮 PIM 后仍缺 closing，gate 未接受其单次 Fake。
- 5 张 PROBE-only Real 编辑漏检：COL sub_09 补测后判对；AS 55810/67038、COL kodak_sub_01 补测后 Uncertain；AS 55526 补测后仍 Real。补测后判对 1/5。
- 3 张未编辑真图：39406 Real；47131、52926 补测后 Uncertain；无新增误报，但新增 2 张弃权；每张多 2 次专家调用。
- 总体 6/12；编辑 Fake 2/6；未编辑误报 0/3；弃权 5/12；一次调用判对 3/12；平均调用 2.25；平均耗时 73.37 s。格式门控 violation 15 次，format_failure_turns 23。

