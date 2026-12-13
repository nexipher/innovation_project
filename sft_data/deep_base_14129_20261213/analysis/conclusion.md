# §14.129 匿名证据路径 60 图结论

日期：2026-12-13。E 使用 `evidence/{evidence_id}/{role}.png` 匿名逻辑路径；实际图片仍从内部真实路径读取。13 图诊断与 60 图回归均完成，60/60、0 runtime failures；**本轮不合并 main**。

## 1. 路径投递与审计

- 模型可见路径：`evidence/E-<hex>/{role}.png`，role 只允许 `original_crop`、`anomaly_map`、`reliability_map`、`region`、`artifact`；未知 basename 一律落到 `artifact`，不会把原文件名带出。
- 模型可见路径不含 sample_id、原始文件名、数据集名、生成器名、`edited`/`original`/`authentic`/`spliced`、session 时间戳或实际 `traces/evidence/...` 路径。
- 实际图片加载仍用 `artifact_rels`；trace 的 `evidence_chain[*].artifact_display_map` 保留 `{actual, visible}` 对应；快判仍使用完整路径，未改。
- **审计结果**：E13 28/28 路径匿名、0 命中；E60 131 个 evidence token、133 条可见路径，**133/133 匿名、0 泄漏命中**。prompt_text 中没有 sample_id/source_id、`traces/evidence/`、session 时间戳、`.jpg` 或 `dataset/` 命中。详见 `path_audit_E13.json`、`path_audit_E60.json`。

## 2. 60 图结果

| 组 | 总体 | 弃权 | 真图FP | Fake检出 | 局部T | 局部FP | 编辑局部弃权 | 未编辑局部对 | 同时判对 | bbox IoU | pixel IoU | 调用 | 耗时s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| main §14.100 | **53/60** | 3 | 2/24 | 33/36 | 9/18 | 6/42 | 5/18 | 24/42 | 33/60 | .3516 | .3104 | 157 | 6262.3 |
| §14.113.2 | 51/60 | 5 | 2/24 | 32/36 | **11/18** | **2/42** | **1/18** | **33/42** | **41/60** | **.4331** | **.3817** | 127 | 8030.6 |
| §14.127 basename | **53/60** | 4 | **1/24** | 33/36 | 8/18 | 3/42 | 7/18 | 25/42 | 32/60 | .3432 | .3015 | 133 | 8190.7 |
| **E §14.129** | 51/60 | 5 | 2/24 | 32/36 | 10/18 | 4/42 | 3/18 | 28/42 | 36/60 | .3863 | .3466 | 131 | 8869.4 |

E 相对 main：总体 53→51（-2）、both 33→36（+3）、局部 T 9→10（+1）、局部 FP 6→4（-2）、bbox/pixel IoU 上升，真图 FP 2→2，弃权 3→5。
E 相对 §14.113.2：总体 51=51、both 41→36（-5）、局部 T 11→10（-1）、局部 FP 2→4（+2）、IoU 下降；真图 FP 2=2，弃权 5=5。
E 相对 §14.127：总体 53→51（-2）、both 32→36（+4）、局部 T 8→10（+2）、局部 FP 3→4（+1）、IoU 上升，真图 FP 1→2；`new_wrong` 2（`columbia__canong3_kodakdcs330_sub_04__authentic`、`eb_gen_045_letter_style_outdoor__edited`），`new_correct` 0，`new_abstain` 1。

## 3. 五数据集

| 数据集 | 总体 | 弃权 | 真图FP | Fake检出 | 局部T | 局部FP | 同时判对 | bbox IoU | pixel IoU |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| AutoSplice | 8/12 | 2 | 1/6 | 5/6 | 1/6 | 0/6 | 4/12 | .0279 | .0412 |
| Columbia | 10/12 | 0 | 1/6 | 5/6 | 5/6 | 1/6 | 9/12 | .8155 | .6912 |
| EditBench | 10/12 | 2 | 0/0 | 10/12 | 4/6 | 1/6 | 8/12 | .3155 | .3075 |
| GenImage | 12/12 | 0 | 0/6 | 6/6 | — | 2/12 | 10/12 | — | — |
| MNW | 11/12 | 1 | 0/6 | 6/6 | — | 0/12 | 5/12 | — | — |

- GenImage 总体 12/12，局部 FP 2（836、Glide），与 §14.127 相同；E 把 303 的局部 Uncertain 恢复为 Not，未编辑局部对 10/12（§14.127 8/12）。
- MNW 总体 11/12，唯一错为 0857（Uncertain）；局部无 FP，但 6/12 未编辑图局部 Uncertain，both 只有 5/12。
- AutoSplice 8/12：总体错 44747 authentic（Uncertain）、41587 edited（Real）、67476 authentic（Fake）、51724 authentic（Uncertain）；局部 T 仅 67476 edited 1/6，44747/41587/55762/63067/51724 仍未采纳。
- Columbia 10/12：sub04 authentic 变成 Fake/Tampered（新增真图 FP）；sub15 edited 仍 Real/Not；其余 5 张编辑图 T，IoU .8155。
- EditBench 10/12：045 edited 格式耗尽（Uncertain/null），016 original Uncertain；局部 T 4/6（081/026/016/024），026 original 局部 FP；比 §14.127 的 3/6 多 1，但 024 edited 仍 T、045/110 未 T。

## 4. 关键错例

- `autosplice__44747__edited`：E Fake/Not tampered，局部 T 未恢复；TruFor c1 `[641,370,887,544]`，0.9030/0.8142 仍被模型用“红熊猫自然毛发”解释掉。
- `autosplice__41587__edited`：E Real/Not tampered，总体和局部都错；TruFor `[742,0,1000,193]`，0.8768/0.7765 被“出租车自然结构”解释。
- `autosplice__67476__edited`：E Fake/Tampered，恢复局部 T（§14.127 为 Uncertain）；TruFor 0.7504/0.4145 + PIM 0.8503/0.7905 同区。
- `autosplice__67476__authentic`：E Fake/Uncertain，真图 FP；TruFor 0.4056、PIM 大区域 0.8503。
- `columbia__canong3_kodakdcs330_sub_04__authentic`：E **Fake/Tampered**（真值 Real/Not），新增真图 FP；这是 E 相对 §14.127 的两个 overall 改错之一，说明匿名路径不是“更保守”。
- `eb_gen_045_letter_style_outdoor__edited`：**format exhausted**，4 次格式重试、3 次截断、411.7s，最终 `verdict=Uncertain`、`local_manipulation=null`；E 判错。
- `autosplice__51724__authentic`：**format exhausted**，9 次格式重试、9 次截断、684.5s，最终 Uncertain/null；E 判错。
- `columbia__canong3_canonxt_sub_15__edited`：E Real/Not，与 A/C/§14.127 一样未检出；不是匿名路径新增问题。
- `eb_gen_016_letter_style_real__original`：E Uncertain/Not，总体错；§14.127 也是 Uncertain/Uncertain。
- `mnw__Real__DIV2K_0824`：E Real/Uncertain（总体对、局部弃权）；§14.113.2 为 Fake/Tampered，E 保住了总体改善但没保住 Not。
- `mnw__Real__DIV2K_0858`：E Real/Not，保住 §14.127 的改善。
- `GenImage 836/Glide`、`eb_gen_026_bird__original`：E 局部 FP，与 §14.127/§14.113.2 的对应问题一致或相近。

## 5. 问题分类

- **专家定位问题**：GenImage/MNW 整图生成的局部高响应、AutoSplice 的自然纹理区域、EditBench 水印区域；专家响应存在，定位本身不是主要缺口。
- **模型证据采纳问题**：44747/41587 的强 TruFor 被自然解释掉；55762/63067/51724 的响应未达强档或模型判 Uncertain；41587/sub15 编辑图总体仍 Real。
- **结案/格式问题**：51724 authentic、045 edited 两个样本在 1024-token 预算内反复截断/格式失败，最终 local=null；这直接造成 2 张 overall 错误和 28 次截断/29 次重试。`final label consistency gate` 未触发冲突；不能把这两个错例归因于路径泄漏或控制器规则。

## 6. 历史标签泄露风险登记

历史完整路径可能包含 `edited`、`original`、`authentic`、`spliced`、生成器名（Midjourney/SD15/ADM/Wukong/GLIDE/Firefly/Seedream/Imagen 等）或 sample/session 名。受影响的版本至少包括：

- §14.100 main deep（`41cb7b67` / 结果 `86972a32`）；
- §14.113.1（`fd6ed26b`）；
- §14.113.2（runtime `9787587f` / 结果 `77a48d68`）；
- §14.113.4（`e3131957`）；
- §14.115/§14.120（`b4b1a02e`）；
- §14.127（basename，路径不再含 sample 名，但 basename 本身仍改变了行为；其 60 图结果也不应当作无偏基线）。

受影响的历史评测范围包括上述版本的 60 图和 §14.112 的 200 图系列，以及其他使用 full `visual_artifacts` 路径的深判运行。**保留历史结果，不直接认定模型利用了标签**；但这些结果不能作为“无路径信息”的干净基线。需要后续逐版本记录当时的 `visual_artifacts` 形态、审计 prompt_text，并优先用 §14.129 的匿名路径重跑关键基线。

## 7. 结论与建议

**不建议本轮合入 main，也不建议直接把 E 作为新深判基线。**

理由：

1. E 的匿名路径审计是干净的（133/133，0 泄漏），这是必需的工程基础；但 E60 总体 51/60，低于 main 53 和 §14.127 53，只与 §14.113.2 51 持平。
2. E 的 both 36/60 高于 main 33 和 §14.127 32，但低于 §14.113.2 41；局部 T 10/18 高于 main 9/§14.127 8，低于 §14.113.2 11；局部 FP 4/42 高于 §14.113.2 2；bbox/pixel IoU 0.3863/0.3466 高于 main/§14.127，低于 §14.113.2。
3. 新增 2 个真图 FP（67476 authentic 延续，sub04 authentic 新增）和 2 个 format-exhausted 样本；51724/045 的 `local=null` 不是可接受的生产行为。
4. 路径去标签化没有恢复历史 full path 的 44747/41587 局部 T；说明“匿名路径”不是性能修复，只是去除了不可接受的信息泄漏。局部采纳、阈值、格式稳定性仍需单独修。

建议顺序：

1. 保留匿名路径投递、`artifact_display_map`、真实/可见路径分离、最终标签一致性门和记录 schema；这些是后续基线的前置条件。
2. 先修格式稳定性：1024-token 预算下 51724/045 的 9/4 次重试与 9/3 次截断；需要更小的输出约束或更早的结案兜底，不能接受 `local=null`。
3. 修 AutoSplice 的强 TruFor 采纳（44747/41587/55762/63067/51724）和 Columbia sub04/67476 authentic 的真图 FP；区分专家定位、模型采纳、结案三类。
4. 用匿名路径重跑 60 图；达到总体 ≥main/§14.127、同时判对 ≥§14.113.2 或至少明显高于 36、局部 T ≥11、局部 FP ≤2 后，再讨论新基线和 main 合并。
5. 对 §14.100—§14.127 的历史结果保留但标注“路径可能含类别/session 信息”；新基线不应继续引用其未审计的路径形态。

## 8. 限制

- 60 图是原 JPEG-q95 开发集，不是 200 图；不代表泛化。
- 2 个 no-parseable 样本按 Uncertain 计入指标；没有静默重跑或替换。
- 历史版本未重跑；113.2/113.4/115 的 bbox IoU 使用保留的 per-image 值，pixel IoU 来自 trace bbox 栅格化，历史 trace 缺失时可能低估。
- 匿名路径只保证不暴露可读类别信息；evidence_id 是内部 hex，仍需在数据发布时审计其与样本的映射权限。
