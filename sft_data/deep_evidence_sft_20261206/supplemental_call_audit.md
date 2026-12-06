# 补测样本调整与拟写调用审核

## 调整后分布

| 项目 | 调整前 | 调整后 |
|---|---:|---:|
| `ambiguous_evidence` 目标为 `call_pim` | 8（6 条真实轨迹 + 2 条脚本拟写） | 6（全部为真实轨迹） |
| 单专家直接结案对照 | 0 | 2（55749、45722，均为真实 final 轨迹） |
| `ambiguous_evidence` 最终裁决 | 4 | 4（45883、52769、70684、55107） |

调整后的 6 条补测目标仍是 `TruFor → PIM`：60430、68120、62150、56257、73185、49342。
每条的 `planning` 只引用目标轮已经收到的 TruFor token（局部分数、高响应面积、整图可靠性均值和低可靠比例，均来自对应 `map_stats`）；目标轮系统状态均为 `PIM 尚未测量`，因此 PIM 当时可调用。

## 两条原拟写调用的审核

原拟写目标在 `scripted_call_review.json` 中完整保留，标记为 `rejected`，不进入训练目标。

| sample | 目标轮已收到的 TruFor | 拟写理由的问题 | 处理 |
|---|---|---|---|
| `autosplice__55749__0__q95` | 0.9713；高响应面积 24.79%；可靠性均值 0.9112；低可靠 0.07% | 拟写理由写 `mean_response=None, reliability=None` 并称“覆盖/可靠性不足”，与已收到 token 相反 | 撤销调用，改用同一真实轨迹的 final 直接结案（本地 Tampered） |
| `autosplice__45722__1__q95` | 0.9203；高响应面积 8.41%；可靠性均值 0.9120；低可靠 0.92% | 同上：证据已覆盖关键疑点，拟写理由却称覆盖不足 | 撤销调用，改用同一真实轨迹的 final 直接结案（本地 Tampered） |

两条真实轨迹在原会话中都在 TruFor 后直接结案，未调用 PIM；因此直接结案目标不是新拟写，而是原轨迹的 final assistant turn。`candidates.json` 中对应 `target_provenance=real_trace_direct_close`。

## 真实 PIM → TruFor 轨迹搜索

在现有 SFT 轨迹目录中检索到 2 条真实 `PIM → TruFor` 顺序：

| 轨迹 | 源图 | 排除原因 |
|---|---|---|
| `sft_data/deep_eval24_20261202/B_v2/traces/forensic_sft_session_20261202_201346_canong3_canonxt_sub_02__spliced.json` | `columbia_uncompressed_20261201/inputs_q95/canong3_canonxt_sub_02__spliced.jpg` | 属于 `deep_eval24` 锁定评测源 |
| `sft_data/multiregion24_20261202/candidateB/traces/forensic_sft_session_20261202_234440_canong3_canonxt_sub_05__spliced.json` | `columbia_b7_20261202/inputs_q95/canong3_canonxt_sub_05__spliced.jpg` | 属于 `multiregion24` 锁定评测源 |

两条都与现有评测集按源图隔离冲突，未纳入；train split 候选池中没有真实 `PIM → TruFor` 轨迹，因此没有用脚本补造该方向。

## 结论

- 补测目标不再是清一色 `TruFor → PIM`：6 条真实补测 + 2 条单专家直接结案对照。
- 两条脚本拟写调用均被审核为理由不成立；原文保留，训练目标改用真实 final。
- 未发现满足源图隔离的真实 `PIM → TruFor` 轨迹；未伪造。
