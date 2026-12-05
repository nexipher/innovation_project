# §14.72 快判固定 Real 复核 12 图复跑（14.71 → 固定复核）

## 配置

- 12 图沿用 `sft_data/fast_evidence_ab_20261205/samples.json`；Base Qwen3-VL-8B-Instruct、non-thinking、greedy、三专家、同 cache、FIRST LOOK=false、LAST CHECK=false，`fast_real_guard=False`。
- 上一版：`32e4232`（§14.71 动作语义协议）；本版：固定 Real 复核，与 FIRST LOOK / LAST CHECK 开关无关。
- 快判只评总体标签；未编辑真实图以 overall Fake 计误报。

## 总览

| 指标 | §14.71 | §14.72 |
|---|---|---|
| 总体正确 | 4/12 | 7/12 |
| 编辑图判 Fake | 1/6 | 2/6 |
| 未编辑真实图误报 Fake | 0/3 | 0/3 |
| 弃权 | 8/12 | 1/12 |
| 一次调用判对 | 4/12 | 4/12 |
| 调用局部专家 | 1/12 | 4/12 |
| 专家调用总数 / 平均 | 12 / 1.0 | 15 / 1.25 |
| 平均耗时 s | 17.37 | 25.27 |
| 总耗时 s | 208.4 | 303.2 |
| 首调 probe/pim/trufor | 11/1/0 | 11/1/0 |
| probe/trufor/pim 调用 | 11/0/1 | 11/3/1 |
| 触发 Real 复核 | 0/12 | 7/12 |
| 复核动作 | {} | {'verdict': 4, 'call': 3} |
| 复核结果标记 | {} | {'model_reaffirmed_real': 4, 'called': 3} |
| 协议违规 / 格式失败轮 | 0 / 0 | 0 / 0 |

## 此前仅凭低 PROBE 提交 Real 的 5 张编辑图

| 样本 | §14.71 | §14.72 标签 | §14.72 调用 | 复核动作 | 结果 |
|---|---|---|---|---|---|
| autosplice__55810__0__edited | Uncertain | Real | probe | verdict | 坚持 Real |
| autosplice__67038__0__edited | Uncertain | Real | probe | verdict | 坚持 Real |
| autosplice__55526__0__edited | Uncertain | Real | probe | verdict | 坚持 Real |
| columbia__canong3_canonxt_sub_09__edited | Uncertain | Fake | probe→trufor | call | 补测后判对 |
| columbia__canong3_kodakdcs330_sub_01__edited | Uncertain | Real | probe | verdict | 坚持 Real |

- 其中实际补测（出现第二次专家调用）：1/5。
- 补测后判对（Fake）：1/5。
- 仍判 Real：4/5。

## 重点样本

| 样本 | §14.71 | §14.72 | 调用 | 耗时 |
|---|---|---|---|---|
| columbia__canong3_canonxt_sub_12__edited | Fake | Fake | pim | 20.62s |
| genimage__midjourney__165 | Fake | Fake | probe | 15.25s |

## 逐图

| 样本 | 真值 | §14.71 | §14.72 | 复核动作 | 结果 |
|---|---|---|---|---|---|
| autosplice__55810__0__edited | Fake | Uncertain (probe) | Real (probe, 54.18s) | verdict | 坚持 Real |
| autosplice__67038__0__edited | Fake | Uncertain (probe) | Real (probe, 21.36s) | verdict | 坚持 Real |
| autosplice__55526__0__edited | Fake | Uncertain (probe) | Real (probe, 18.88s) | verdict | 坚持 Real |
| columbia__canong3_canonxt_sub_09__edited | Fake | Uncertain (probe) | Fake (probe→trufor, 36.33s) | call | 补测后判对 |
| columbia__canong3_kodakdcs330_sub_01__edited | Fake | Uncertain (probe) | Real (probe, 20.72s) | verdict | 坚持 Real |
| columbia__canong3_canonxt_sub_12__edited | Fake | Fake (pim) | Fake (pim, 20.62s) | — | 未触发复核 |
| autosplice__39406__authentic | Real | Uncertain (probe) | Real (probe→trufor, 37.19s) | call | 补测后仍判 Real |
| autosplice__47131__authentic | Real | Uncertain (probe) | Uncertain (probe, 13.53s) | — | 未触发复核 |
| autosplice__52926__authentic | Real | Uncertain (probe) | Real (probe→trufor, 37.41s) | call | 补测后仍判 Real |
| genimage__adm__508 | Fake | Fake (probe) | Fake (probe, 12.83s) | — | 未触发复核 |
| genimage__sd15__352 | Fake | Fake (probe) | Fake (probe, 14.91s) | — | 未触发复核 |
| genimage__midjourney__165 | Fake | Fake (probe) | Fake (probe, 15.25s) | — | 未触发复核 |

## 说明

- “补测”指 Real 复核后出现第二次专家调用；“补测后判对”指最终总体 Fake。
- 复核动作来自 trace 的 `fast_real_check[].review_action`；`verdict` 表示模型在复核轮直接给出裁决，`call` 表示发起合法调用，`no_legal_action` 表示复核轮没有合法动作并按预复核 Real 采纳。
- 协议违规/格式失败轮从 trace metadata counters 汇总。
