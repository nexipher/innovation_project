# 快判结案门 A/B（main / 3c5d3fa9 / closing gate）

## 配置

- 12 图沿用 `sft_data/fast_evidence_ab_20261205/samples.json`；Base Qwen non-thinking、三专家、同 cache、FIRST LOOK=false、LAST CHECK=false。
- main：`d6fea6d2`；上一版：`3c5d3fa9`；门控版：`closing_gate_v4`（本轮实现）。

## 总览

| 指标 | main | 3c5d3fa9 | gate |
|---|---|---|---|
| 总体正确 | 7/12 | 6/12 | 7/12 |
| 编辑图判 Fake | 1/6 | 1/6 | 1/6 |
| 未编辑真实图误报 Fake | 0/3 | 1/3 | 0/3 |
| 弃权 | 0/12 | 2/12 | 0/12 |
| 一次调用判对 | 6/12 | 6/12 | 7/12 |
| 平均专家调用 | 1.08 | 1.17 | 1.0 |
| 平均耗时 s | 20.46 | 28.93 | 27.19 |
| 总耗时 s | 245.6 | 347.2 | 326.3 |
| 首调 probe/pim | 12/0 | 10/2 | 11/1 |
| probe/trufor/pim 调用 | 12/1/0 | 10/1/3 | 11/0/1 |

## 逐图

| 样本 | 真值 | main | 3c5d3fa9 | gate | gate 逐轮结案判断 |
|---|---|---|---|---|---|
| autosplice__55810__0__edited | Fake | Real (probe, 45.83s) | Real (probe, 42.86s) | Real (probe, 52.41s) | 是/verdict:Real/pass |
| autosplice__67038__0__edited | Fake | Real (probe, 13.09s) | Real (probe, 14.68s) | Real (probe, 19.53s) | 是/verdict:Real/pass |
| autosplice__55526__0__edited | Fake | Real (probe, 14.36s) | Uncertain (probe, 14.97s) | Real (probe, 19.48s) | 是/verdict:Real/pass |
| columbia__canong3_canonxt_sub_09__edited | Fake | Real (probe, 16.82s) | Uncertain (pim, 61.14s) | Real (probe, 22.69s) | 是/verdict:Real/pass |
| columbia__canong3_kodakdcs330_sub_01__edited | Fake | Real (probe, 17.34s) | Real (probe, 17.02s) | Real (probe, 20.48s) | 是/verdict:Real/pass |
| columbia__canong3_canonxt_sub_12__edited | Fake | Fake (probe→trufor, 42.89s) | Fake (pim, 31.14s) | Fake (pim, 71.83s) | 缺/verdict:Fake/violation；缺/call:trufor/violation；缺/call:trufor/violation |
| autosplice__39406__authentic | Real | Real (probe, 14.69s) | Real (probe, 12.71s) | Real (probe, 19.92s) | 是/verdict:Real/pass |
| autosplice__47131__authentic | Real | Real (probe, 14.91s) | Real (probe, 14.98s) | Real (probe, 19.78s) | 是/verdict:Real/pass |
| autosplice__52926__authentic | Real | Real (probe, 15.45s) | Fake (probe→trufor→pim, 95.42s) | Real (probe, 21.83s) | 是/verdict:Real/pass |
| genimage__adm__508 | Fake | Fake (probe, 16.93s) | Fake (probe, 12.18s) | Fake (probe, 17.9s) | 是/verdict:Fake/pass |
| genimage__sd15__352 | Fake | Fake (probe, 16.34s) | Fake (probe, 14.21s) | Fake (probe, 20.12s) | 是/verdict:Fake/pass |
| genimage__midjourney__165 | Fake | Fake (probe, 16.93s) | Fake (probe, 15.9s) | Fake (probe, 20.34s) | 是/verdict:Fake/pass |

## 重点

- Midjourney 165：gate 为 probe 单调用 Fake，一次调用判对。
- COL `canonxt_sub_12`：gate 仍 PIM 单调用 Fake；首轮 PIM 返回后连续 3 次缺少 closing 块，最终 Fake 由纠正/强制路径采纳，非一次格式通过。
- COL `canonxt_sub_09`：gate 首调 probe，未调用 PIM/TruFor；PIM 证据不足后补调 TruFor 的目标未发生。
- AS 52926：gate 为 probe 单调用 Real，不再误报；其他两张未编辑真实图也未调局部。
- 四张 PROBE-only Real 编辑漏检均未挽回，gate 统一接受“是”+Real。

