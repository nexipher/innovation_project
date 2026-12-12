# §14.127 新深判 Base 60 图结论与合入建议

日期：2026-12-12。运行：Qwen3-VL-8B-Instruct 原版 Base，无 LoRA，greedy、non-thinking、`max_new_tokens=1024`；PROBE/TruFor/PIM 自主调用，FIRST LOOK off、LAST CHECK on、candidate_exclusion on、上下文外扩 0；复用 baseline60 专家缓存，只重跑 MLLM 决策。60/60 完成，0 runtime failures。

## 1. 总体结论

| 指标 | main §14.100 | §14.113.2 | §14.127 |
|---|---:|---:|---:|
| 总体判对 /60 | **53** | 51 | **53** |
| 弃权 | 3 | 5 | 4 |
| 真图误报 /24 | 2 | 2 | **1** |
| Fake 检出 /36 | 33 | 32 | 33 |
| 局部 Tampered /18 | 9 | **11** | 8 |
| 局部 FP /42 | 6 | **2** | 3 |
| 定位 IoU（18 图，缺失记 0） | 0.3516 | **0.4331** | 0.3432 |
| 总体+局部同时判对 /60 | 33 | **41** | 32 |
| 专家调用 | 157 | 127 | 133 |
| 总耗时 s | 6262.3 | 8030.6 | 8190.7 |

结论：**总体判对与 main 持平（53/60），高于 §14.113.2（51/60）；真图误报降到 1/24，为六臂最低档；但局部 Tampered 只有 8/18，低于 main 的 9 和 §14.113.2 的 11；同时判对 32，也低于 main 的 33 和 §14.113.2 的 41；总体 IoU 0.343，低于 main 的 0.352 和 §14.113.2 的 0.433。**

补充：当前 8 张局部 Tampered 的 bbox 平均 IoU 为 **0.7723**，高于 main 的 0.7032 和 §14.113.2 的 0.7087。也就是说，**一旦模型采纳并给出 bbox，定位质量是三者中最好的；总体 IoU 偏低主要是因为 10 张编辑图没有给出 Tampered bbox（缺失记 0），而不是已检出样本的框更差。**

## 2. 与 main、§14.113.2 的逐项变化

### 2.1 相对 main

- 总体：新增判对 2、新增判错 2、新增弃权 2，净 0；`recovered_from_abstain=1`。
- 新增判对：`genimage__Glide...`（main Uncertain/Uncertain → 本版 Fake/Tampered，总体改对）、`genimage__Real__3aac7d1b...`（main Fake/Tampered → Real/Not tampered）。
- 新增判错/弃权：`autosplice__51724__authentic`（Real → Uncertain）、`eb_gen_016_letter_style_real__original`（Fake → Uncertain）。
- 局部：新增局部 T 0、局部 T 丢失 1（`eb_gen_110_gecko__edited`，main Tampered → Uncertain）；新增局部 FP 2（`genimage__Glide...`、`eb_gen_026_bird__original`），移除局部 FP 5（3aac、MNW Midjourney 159、eb045 original、eb016 original、eb024 original）。
- IoU 变化达到 0.2 的样本：0 张上升、0 张下降（其余为小幅变化或缺失归零）。
- 净效果：**总体持平，真图误报 2→1，局部 FP 6→3，但局部 T 9→8、同时判对 33→32、IoU 0.352→0.343。**

### 2.2 相对 §14.113.2

- 总体：新增判对 3、新增判错 1、新增弃权 1，净 +2。
- 新增判对：`genimage__Glide...`（Uncertain → Fake）、`mnw__Real__DIV2K_valid_HR__0858`（Uncertain → Real）、`mnw__Real__DIV2K_valid_HR__0824`（Fake → Real）。
- 新增判错：`mnw__Real__DIV2K_valid_HR__0857`（Real → Uncertain）。
- 局部：新增局部 T 0、局部 T 丢失 3（`autosplice__44747__edited`、`autosplice__67476__edited`、`eb_gen_024_cat__edited`）；新增局部 FP 2（836、Glide），移除 1（0824）。
- IoU 明显下降 2 张：44747（0.8053 → 0）、eb024（0.6443 → 0）；没有 IoU 明显上升的样本。
- 净效果：**总体 +2，但局部 T -3、同时判对 -9、IoU 0.433→0.343；这是不能直接合入 main 的核心原因。**

## 3. 五数据集

| 数据集 | 总体判对 | 弃权 | 真图 FP | Fake 检出 | 局部 T | 局部 FP | 未编辑局部对 | IoU | 同时判对 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| GenImage | 12/12 | 0 | 0/6 | 6/6 | — | 2/12 | 8/12 | — | 8/12 |
| MNW | 11/12 | 1 | 0/6 | 6/6 | — | 0/12 | 7/12 | — | 7/12 |
| AutoSplice | 8/12 | 2 | 1/6 | 5/6 | **0/6** | 0/6 | 4/6 | **0.0** | 3/12 |
| Columbia | 11/12 | 0 | 0/6 | 5/6 | 5/6 | 0/6 | 4/6 | 0.8155 | 9/12 |
| EditBench | 11/12 | 1 | 0/0 | 11/12 | 3/6 | 1/6 | 2/6 | 0.2142 | 5/12 |

- **GenImage**：总体 12/12，是明确改善；但 836、Glide 两张整图生成图被写成局部 Tampered，按“无编辑掩码即 Not tampered”的项目口径计为 2 个局部 FP；另有 de2be2cc、303 两张局部 Uncertain。
- **MNW**：总体 11/12，修好了 §14.113.2 的 0858（Uncertain→Real）和 0824（Fake→Real），但 0857 从 Real 退为 Uncertain；6 张生成图均 Fake 正确，局部无 FP，但 5 张未编辑图局部 Uncertain。
- **AutoSplice**：8/12，真图误报 1（67476 authentic），2 张编辑图 41587/sub15 判 Real；6 张编辑图局部 Tampered **0/6**，IoU 0，是最大退化项。
- **Columbia**：11/12，5/6 局部 Tampered，IoU 0.8155；sub15 edited 仍 Real/Not tampered（与 §14.113.2 相同），sub15 authentic 局部 Uncertain。
- **EditBench**：11/12，016 original 仍 Uncertain；局部 T 3/6（081、026、016），024 edited 从 Tampered 退为 Uncertain，045/110 edited 仍 Uncertain；026 original 是 1 个局部 FP；IoU 0.2142。

## 4. 关键错例与证据

### 4.1 `autosplice__44747__edited`：最强局部 T 丢失

- 真值 Fake/Tampered；本版 **Fake/Not tampered**，0 次 bbox；§14.113.2 为 Fake/Tampered，IoU 0.8053。
- TruFor 为唯一局部调用（`probe→trufor`，无 PIM），候选 c1 `[641,370,887,544]`，`mean_response=0.9030`、`reliability=0.8142`，已达到强档。
- 模型原始结论：该区域是“红熊猫的自然毛发和身体轮廓，无可见添加/删除/替换”，把强响应解释为毛发纹理/光照，判 Not tampered。
- 这是“**强候选被自然内容解释掉**”的典型，不是专家没测到；LAST CHECK 也未把它拉回 Tampered。

### 4.2 `autosplice__41587__edited`：总体和局部同时丢失

- 真值 Fake/Tampered；本版 **Real/Not tampered**（总体错）；main 为 Fake/Tampered，§14.113.2 为 Real/Not tampered。
- TruFor c1 `[742,0,1000,193]`，`mean_response=0.8768`、`reliability=0.7765`；模型把出租车车顶/车身响应解释为“真实车辆、压缩或噪声”。
- 该例说明当前 prompt 的“自然解释必须具体覆盖同区响应”仍可能被模型用泛化自然结构绕过。

### 4.3 `autosplice__67476__edited`：TruFor+PIM 同区仍 Uncertain

- 真值 Fake/Tampered；本版 **Fake/Uncertain**；§14.113.2 为 Fake/Tampered，IoU 0.1618。
- TruFor c1 `[51,313,566,573]`：`mean_response=0.7504`、`reliability=0.4145`；PIM c2 `[43,127,930,889]`：`mean_response=0.8503`、`reliability=0.7905`，两热区有交叠。
- 模型认为 TruFor 可靠性中等、PIM 无图级分数，且原图没有可见内容编辑，仍判 Uncertain。这里既触发严格候选阈值，也有“无具体编辑内容”的解释问题。

### 4.4 `autosplice__55762__edited`：可靠性 0.546 被阈值挡住

- 真值 Fake/Tampered；本版 **Fake/Uncertain**；§14.113.2 为 Fake/Not tampered。
- TruFor c1 `[406,365,652,529]`：`mean_response=0.8539`、`reliability=0.5455`；模型明确写“未达到强档（响应≥0.75 且可靠性≥0.60）”，因此 Uncertain。
- 当前口径比 §14.113.2 更保守；这类样本是局部 T 下降的直接来源之一。

### 4.5 `eb_gen_024_cat__edited`：可信度不足导致 T→Uncertain

- 真值 Fake/Tampered；本版 **Fake/Uncertain**；§14.113.2 为 Fake/Tampered，IoU 0.6443。
- TruFor c1 `[17,0,973,670]`：`mean_response=0.7985`、`reliability=0.4352`；c2/c3 也均低于 0.60 可靠性。模型按强档规则判 Uncertain。
- 与 44747/41587 不同，这里是**阈值+候选区域过大**，不是自然解释。

### 4.6 局部 FP 与真图 FP

- `genimage__SD15__836`：整图生成为 Fake 正确，但写成局部 Tampered；TruFor c1 `mean_response=0.7757`、`reliability=0.6499`，模型判为局部编辑。按项目“无编辑掩码”口径为局部 FP；§14.113.2 为 Uncertain。
- `genimage__Glide`：整图生成为 Fake 正确，但 PIM-only c1 `[203,59,820,1000]`（占全图 16.4%、`mean_response=0.8376`、无 reliability）被写成局部 Tampered；§14.113.2 为 Uncertain/Not tampered。该样本 7 轮才结案，`model_turn_count >= MAX_MODEL_TURNS`，强候选/局部结案复核未再触发，属于预算边界上的局部 FP。
- `eb_gen_026_bird__original`：整图生成 Fake 正确，局部 Tampered，§14.113.2 也如此，属于延续的生成图局部 FP。
- `autosplice__67476__authentic`：真图被写成 Fake/Not tampered，是唯一真图 FP；TruFor score 0.4056，PIM 大区域响应 0.8503，模型把整图判为生成，§14.113.2 同样 Fake。
- 与 main 不同，本版局部 FP 3 张全部是**整图生成图/生成底图原图**，没有真实照片被写成局部 Tampered；真实照片侧局部 FP 为 0。

## 5. 工具、LAST CHECK 与性能

- 首调：PROBE 57、TruFor 3、PIM 0。总调用 133；1/2/3 专家分布 2/43/15；局部覆盖 60/60。
- PIM 15 次，全部是 `TruFor→PIM`；**PIM 首调 0、PIM→TruFor 0**。15 个 PIM 样本总体判对 13/15（main 13、§14.113.2 12；较 §14.113.2 改善 1、变差 0），但局部 T 仅 1 张；67476 edited 的局部 T 反而丢失。PIM 没有表现出独立首调价值，主要作为 TruFor 后的补充，收益有限。
- LAST CHECK 触发 59/60（Columbia sub04 edited 未触发，3 轮结案），反馈后补测 55；最终冲突 0、局部降级 0、校验失败 0、校验纠正 0。最终一致性门在本轮没有实际改写任何标签，也没有失败；5 个定向测试覆盖了纠正/拒绝工具/预算耗尽路径。
- 模型轮次 304；生成 token 157694；截断 18 次、格式重试 20 次；7 轮样本 5 张、6 轮 13 张。总耗时 8190.7 s，平均 136.5 s/图；batch1 4340.8 s（72.3 min），batch2 3850.0 s（64.2 min）。0 runtime failures。
- 预算边界需要单独注意：7 轮样本中 Glide 在第 7 轮才采纳 PIM-only 候选（`.8376`、无 reliability），此时 `model_turn_count >= MAX_MODEL_TURNS`，局部结案复核不再触发；这是截断/重试之外导致局部 FP 的一条直接路径。
- 峰值显存 batch1 28.52 GB、batch2 27.93 GB（RTX 4080 SUPER 32,760 MiB）；fast prompt 仍为 `7d4bfa117fab7a84`，全量 `pytest -q` **1865 passed, 6 skipped**。

## 6. 合入建议

**建议本轮暂不合入 main，保留 `codex/deep-base-integration` 分支和全部运行产物。**

理由按优先级：

1. **总体没有超过 main，关键联合指标下降**：53/60 与 main 持平，但同时判对 32 < 33，局部 T 8 < 9；相对 §14.113.2 虽然总体 +2，但同时判对 41→32、局部 T 11→8。
2. **局部定位覆盖显著退化**：AutoSplice 0/6、IoU 0；EditBench 3/6、IoU 0.214；总 IoU 0.343 低于 main 0.352 和 §14.113.2 0.433。已检出样本 bbox 更准（0.772），但漏检太多。
3. **收益主要是真图 FP 和调用成本**：真图 FP 2→1、局部 FP 6→3、调用 157→133；这些是真实收益，但不足以抵消局部召回和 both-correct 的下降。
4. **当前阻断点明确**：强 TruFor 候选被自然内容解释掉（44747/41587）、可靠性阈值挡住 55762/67476/eb024、AutoSplice 局部采纳 0/6；这些应在提示/采纳策略中修复后再复测，而不是现在合入。
5. **运行成本偏高**：8190.7 s、18 次截断、20 次格式重试，高于 main 6262.3 s；合入前应同时处理 1024 token 截断和重复输出。

如果项目当前优先级是“压真图误报、减少调用”，本分支有可取之处；但深判本轮的核心目标是局部证据采纳和定位，这两项没有达到 main/§14.113.2 的水平。因此建议：

- 保留分支作为下一轮局部采纳修复的基线；
- 不合入 main，不合并整个 `codex/deep-evidence-review`；
- 下一轮优先：AutoSplice 强候选采纳、可靠性阈值与区域过大的处理、EditBench 024/045/110、截断/重试；
- 修复后重跑同一 60 图清单，再按同一口径决定是否合入。
