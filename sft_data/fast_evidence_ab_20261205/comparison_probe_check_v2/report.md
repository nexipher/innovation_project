# 快判低 PROBE 单调用 Real 证据检查（main / e907e80 / low-probe check）

## 配置

- 12 图沿用 `sft_data/fast_evidence_ab_20261205/samples.json`；Base Qwen non-thinking、三专家、同 cache、FIRST LOOK=false、LAST CHECK=false。
- main：`d6fea6d2`；上一版：`e907e80`（closing gate）；本版：low-PROBE Real evidence check。

## 总览

| 指标 | main | e907e80 | low-probe check |
|---|---|---|---|
| 总体正确 | 7/12 | 7/12 | 6/12 |
| 编辑图判 Fake | 1/6 | 1/6 | 1/6 |
| 未编辑真实图误报 Fake | 0/3 | 0/3 | 0/3 |
| 弃权 | 0/12 | 0/12 | 2/12 |
| 一次调用判对 | 6/12 | 7/12 | 6/12 |
| 平均专家调用 | 1.08 | 1.0 | 1.0 |
| 平均耗时 s | 20.46 | 27.19 | 50.12 |
| 总耗时 s | 245.6 | 326.3 | 601.4 |
| 首调 probe/pim | 12/0 | 11/1 | 11/1 |
| probe/trufor/pim 调用 | 12/1/0 | 11/0/1 | 11/0/1 |

## 逐图

| 样本 | 真值 | main | e907e80 | low-probe check | 逐轮结案判断 |
|---|---|---|---|---|---|
| autosplice__55810__0__edited | Fake | Real (probe, 45.83s) | Real (probe, 52.41s) | Real (probe, 79.07s) | 是/verdict:Real/evidence_check；缺/call:trufor/violation；缺/call:trufor/violation |
| autosplice__67038__0__edited | Fake | Real (probe, 13.09s) | Real (probe, 19.53s) | Real (probe, 46.62s) | 是/verdict:Real/evidence_check；缺/call:trufor/violation；缺/call:trufor/violation |
| autosplice__55526__0__edited | Fake | Real (probe, 14.36s) | Real (probe, 19.48s) | Real (probe, 53.88s) | 是/verdict:Real/evidence_check；缺/call:trufor/violation；缺/call:trufor/violation |
| columbia__canong3_canonxt_sub_09__edited | Fake | Real (probe, 16.82s) | Real (probe, 22.69s) | Uncertain (probe, 59.28s) | 是/verdict:Real/evidence_check；缺/call:trufor/violation；缺/call:trufor/violation |
| columbia__canong3_kodakdcs330_sub_01__edited | Fake | Real (probe, 17.34s) | Real (probe, 20.48s) | Real (probe, 49.92s) | 是/verdict:Real/evidence_check；缺/call:trufor/violation；缺/call:trufor/violation |
| columbia__canong3_canonxt_sub_12__edited | Fake | Fake (probe→trufor, 42.89s) | Fake (pim, 71.83s) | Fake (pim, 79.21s) | 缺/verdict:Fake/violation；缺/call:trufor/violation；缺/call:trufor/violation |
| autosplice__39406__authentic | Real | Real (probe, 14.69s) | Real (probe, 19.92s) | Real (probe, 56.3s) | 是/verdict:Real/evidence_check；缺/call:trufor/violation；缺/call:trufor/violation |
| autosplice__47131__authentic | Real | Real (probe, 14.91s) | Real (probe, 19.78s) | Uncertain (probe, 56.88s) | 是/verdict:Real/evidence_check；缺/call:trufor/violation；缺/call:trufor/violation |
| autosplice__52926__authentic | Real | Real (probe, 15.45s) | Real (probe, 21.83s) | Real (probe, 58.9s) | 是/verdict:Real/evidence_check；缺/call:trufor/violation；缺/call:trufor/violation |
| genimage__adm__508 | Fake | Fake (probe, 16.93s) | Fake (probe, 17.9s) | Fake (probe, 19.64s) | 是/verdict:Fake/pass |
| genimage__sd15__352 | Fake | Fake (probe, 16.34s) | Fake (probe, 20.12s) | Fake (probe, 20.88s) | 是/verdict:Fake/pass |
| genimage__midjourney__165 | Fake | Fake (probe, 16.93s) | Fake (probe, 20.34s) | Fake (probe, 20.84s) | 是/verdict:Fake/pass |

## 重点

- 低 PROBE 单调用 Real 检查在 8/12 触发：5 张编辑漏检 + 3 张未编辑真实图；每次触发后模型试图调用 TruFor，但连续缺少 closing 块，调用被格式门控拒绝，实际未发生局部测量。
- Midjourney 165 仍为 probe 单调用 Fake，一次调用判对；三张生成图均 probe 单调用 Fake。
- COL `canonxt_sub_12` 仍为 PIM 单调用 Fake，但 PIM 返回后连续 3 次缺少 closing 块，最终 Fake 由纠正/强制路径采纳。
- 五张 PROBE-only Real 编辑漏检：4 张仍 Real，COL sub_09 变 Uncertain；没有一张补测后判对。未编辑 47131 也由 Real 变 Uncertain。
- 未编辑真实图没有新增专家调用（仍 probe 一次），但 8 张触发样本因反复纠正明显变慢；AS 52926 仍 Real，未再误报。
- 总体 6/12：编辑 Fake 1/6、未编辑误报 0/3、弃权 2/12、一次调用判对 6/12、平均调用 1.0、平均耗时 50.12 s。

