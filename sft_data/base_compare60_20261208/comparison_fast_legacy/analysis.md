# 快判恢复 §14.84 策略：改动、结果与建议

## 改动位置

- `mllm/legacy_fast_policy.py`（新增）：冻结 §14.84 运行版本 `52785626` 的 fast 提示词片段，包括 PROBE action 段、`REAL` 段、规则 7 和规则 10/11。
- `mllm/message_builder.py`：`request_mode="fast"` 在组装完成后调用 `restore_fast_prompt()`；deep 分支不变。
- `state_machine/evidence_tokenizer.py`：`model_visible()` 增加 `request_mode`；fast + PROBE 使用旧的方向句（`Real` / `AI-generated`）、旧 PROBE 说明和通用五档 note；deep 继续使用 §14.100 的 PROBE 五档 `raw_band_notes`。
- `state_machine/controller.py`：fast 的两个提示恢复旧文案：
  - 低 PROBE Real 复核：`PROBE 低分只支持真实拍摄倾向，不能回答是否存在后续局部编辑。`
  - 局部工具返回提示：`低 PROBE 只支持拍摄来源，不影响局部编辑判断。`
  - 同时把 `EvidenceTokenizer.model_visible` 的调用传入当前 `request_mode`。
- `tests/test_legacy_fast_policy.py`（新增）和两处既有测试的 fast 文案断言已按 §14.84 更新。

哈希核对：

- fast 提示词 `build_forensic_prompt(("probe","trufor","pim"), "fast")`：**`7d4bfa117fab7a84`**，与 §14.84 运行版本一致。
- deep 默认提示词：**`95344298668892b8`**，与 §14.100 一致；deep 三专家子集哈希 `58355f92451b7248` 未变。
- 代表性 deep PROBE 证据包仍包含五档 note（`大幅减弱整图 AI 生成嫌疑`）和 `lower bins weaken` 阅读句；fast PROBE 证据包回到旧的 `A low score points to Real` 和通用五档 note。
- 全量 `pytest -q`：**1843 passed, 6 skipped, 0 failures**。

## 三臂总表（弃权计 60 分母）

| 指标 | §14.84 | 恢复前 | 恢复后 |
|---|---:|---:|---:|
| 总体判对 /60 | 51（0.850） | 40（0.667） | **52（0.867）** |
| 弃权 | 3 | 18 | **2** |
| 真图误报 /24 | 4 | 1 | **4** |
| 整图生成底图判 Fake /24 | 23 | 20 | 23 |
| 纯整图生成判 Fake /18 | 18 | 15 | 17 |
| 生成底图+编辑判 Fake /6 | 5 | 5 | 6 |
| 真实底图编辑判 Fake /12 | 10 | 11 | 10 |
| 专家调用 | 93 | 93 | 93 |
| 场均调用 | 1.55 | 1.55 | 1.55 |
| 一次调用判对 | 32 | 30 | 32 |
| 端到端耗时 s | 1693.4 | 1423.7 | 1242.3 |
| 首调 probe/trufor/pim | 54/3/3 | 53/6/1 | 55/2/3 |

## 五数据集

| 数据集 | §14.84 对/弃 | 恢复前 对/弃 | 恢复后 对/弃 | 真图误报 旧/前/后 | 恢复后 calls / s |
|---|---|---|---|---|---|
| GenImage | 11/1 | 7/5 | 11/0 | 0/0/1 | 21 / 350.6 |
| MNW | 11/0 | 9/3 | 10/1 | 1/0/1 | 16 / 240.2 |
| AutoSplice | 7/1 | 7/4 | 9/0 | 3/1/2 | 19 / 204.4 |
| Columbia | 11/0 | 8/3 | 11/0 | 0/0/0 | 22 / 266.1 |
| EditBench | 11/1 | 9/3 | 11/1 | 0/0/0 | 15 / 181.0 |

恢复后 Fake 分项（按数据集）：GenImage 整图生成 6/6；MNW 6/6；AutoSplice 真实底图编辑 5/6；Columbia 5/6；EditBench 纯生成 5/6、生成底图+编辑 6/6。

## 11 张 Real→Uncertain 的恢复

- 回到 Real：**10/11**
- 仍 Uncertain：0/11
- 改判 Fake：**1/11**（`genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95`）

恢复的 10 张：`de2be2cc`、`9e373e39`、`62b0de4a`、`0824`、`0808`、`63067 authentic`、`55762 authentic`、`Columbia sub_11`、`Columbia sub_04`、`Columbia sub_18`。这些图大多只调 probe（或 probe+trufor），旧 fast 文案把低 PROBE 读回“真实拍摄倾向”，从而回到 Real。

`eb70b946` 恢复后走 probe→trufor，TruFor 0.634、候选高响应，模型判 Fake，成为新的真图误报：

- 恢复后原文：`局部编辑证据（TruFor高响应+高可靠性）支持Fake，整图AI生成概率低但不足以否定局部编辑。`

## 三个重点样本

| sample | §14.84 | 恢复前 | 恢复后 | 结论 |
|---|---|---|---|---|
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | Uncertain | Real | **Real** | 保住 |
| `autosplice__41587__authentic` | Uncertain | Real | **Real** | 保住 |
| `autosplice__41587__edited` | Real | Fake | **Real** | 丢失 |

`41587 edited` 恢复后只调 probe→trufor，原文：`整图AI生成检测得分极低（0.0027），局部TruFor高响应区可靠性中高且原图无编辑痕迹，支持真实拍摄。` 恢复前（§14.100 fast 文案）判 Fake，靠的是“低 PROBE 不建立 Real”后仍采纳 TruFor；旧文案重新把低 PROBE 当 Real 倾向，导致这张编辑图回到 Real。

## 其他恢复后错误

- 真图误报 4 张：`eb70b946`（TruFor 局部）、`0857`（PROBE 0.568 单调用）、`44747 authentic`（PROBE 0.521 单调用）、`67476 authentic`（PROBE 0.844 单调用）。后三张是旧 fast 的高 PROBE 单调用误报回归。
- 其他错误：`0879` Real→Uncertain（只调 probe，旧文案仍以“局部未测”收尾）；`Columbia sub_15 edited` Real（probe+trufor，局部证据不足）；`EB 016 original` Fake→Uncertain（三工具已测，局部 Uncertain）。
- 恢复后没有“专家没测到/Agent 没调用”这一类新问题；快判本身不输出局部框，局部错误只能从总体裁决看出。

## 与恢复前对比

- 恢复前 40/60、18 弃权、1/24 真图误报：靠“低 PROBE 不建立 Real + 局部补测”把真图压成 Uncertain，误报低但弃权高。
- 恢复后 52/60、2 弃权、4/24 真图误报：回到 §14.84 的“低 PROBE 支持真实拍摄倾向”，真图恢复 10/11，弃权大幅下降；代价是真图误报从 1 回到 4（与 §14.84 相同量级），并丢掉 `41587 edited`。
- 两种快判都没有解决“高 PROBE 真图/中高分真图被单调用判 Fake”；`67476`、`44747 authentic`、`0857` 在恢复后仍是单 PROBE 误报。

## 建议

**建议合入这版快判恢复，但明确接受两个代价：真图误报回到 4/24，且 `41587 edited` 从 Fake 退回 Real。** 理由：

1. 快判的目标是快速总体判断；恢复后 52/60、2 弃权，接近/略优于 §14.84 的 51/60、3 弃权，明显好于恢复前的 40/60、18 弃权。
2. 恢复后的提示词和证据包与 §14.84 运行版本逐字一致（fast 哈希 `7d4bfa117fab7a84`），deep 完全未动（默认哈希 `95344298668892b8`），两种模式共用专家、工具执行和顶层动作解析。
3. 真图误报回升是旧文案的已知代价，不是新引入的代码缺陷；如果更看重低误报，应保留恢复前版本，但那意味着 18 张弃权和总体 40/60。
4. `41587 edited` 的丢失说明“低 PROBE 支持 Real”与“局部 TruFor 强证据”仍有冲突；这应进入下一轮投递/SFT 处理，而不是靠继续改快判提示词解决。

等你看完结果再决定是否合入 main；本轮不启动 SFT。
