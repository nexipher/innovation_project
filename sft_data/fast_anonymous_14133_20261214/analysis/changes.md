# §14.133 新旧结果变化明细（10/60 图）

## 总览

- 变化样本：**10**；判决改变：**5**；工具路径改变：**8**；弃权状态改变：**4**；提前关闭（新调用更少）：**4**；追加调用：**4**；相同专家证据但结论改变：**2**。
- 旧版显式类别词路径样本变化：**3**（Columbia 15 authentic、Columbia 04 authentic、EditBench 016 original）；旧版无类别/生成器词路径样本变化：**7**。
- 旧版仅 PROBE（无局部证据图）样本变化：**1**（MNW 0879）；新版仅 PROBE 样本变化：**1**（AutoSplice 41587 edited）；不存在“旧新均仅 PROBE”的变化样本。
- **关键因果检查**：全部 10 张的首次模型输出分歧发生在 call 0（9 张）或 call 1（1 张，GenImage eb70b946）；该次调用的 `prompt_text` 与 `prompt_sha256` 新旧完全相同，且旧/新 prompt 中路径 token 数均为 **0**。没有任何一张是在首次接收局部证据路径的 prompt 处才首次分歧。因此这 10 张的差异**不能归因于匿名路径本身**；更可能来自历史（2026-12-08，RTX 4090，旧代码/环境）与当前（2026-12-14，RTX 4080 SUPER，当前代码/环境）之间的数值/实现漂移。由于本轮未在同一环境重跑旧路径基线，不能进一步隔离硬件、软件版本或共享运行时代码演进的具体占比。

## 10 张变化样本第一分歧检查

| sample_id | 真值/类别 | 旧判 -> 新判 | 旧路径 -> 新路径 | 旧/新路径数 | 旧类别词 | 相同证据 | 首次输出分歧 call/turn | 首次分歧 prompt 相同 | 首次分歧 prompt 路径数（旧/新） |
|---|---|---|---|---|---|---|---|---|---|
| autosplice__41587__edited | Fake / real_base_edit | Real -> Uncertain | probe>trufor -> probe | 2/0 | - | False | 0/1 | True | 0/0 |
| autosplice__51724__authentic | Real / real_photo | Real -> Uncertain | probe>trufor>pim -> trufor | 5/2 | - | False | 0/1 | True | 0/0 |
| autosplice__63067__authentic | Real / real_photo | Real -> Real | probe>trufor -> probe>trufor>pim | 2/5 | - | False | 0/1 | True | 0/0 |
| columbia__canong3_canonxt_sub_15__authentic | Real / real_photo | Real -> Real | probe>trufor>pim -> probe>trufor | 5/2 | authentic | False | 0/1 | True | 0/0 |
| columbia__canong3_kodakdcs330_sub_04__authentic | Real / real_photo | Real -> Real | probe>trufor -> probe>trufor>pim | 2/5 | authentic | False | 0/1 | True | 0/0 |
| eb_gen_016_letter_style_real__original | Fake / pure_ai | Uncertain -> Real | probe>trufor>pim -> probe>trufor>pim | 5/5 | original | True | 0/1 | True | 0/0 |
| genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95 | Real / real_photo | Real -> Real | probe>trufor -> probe>trufor>pim | 2/5 | - | False | 0/1 | True | 0/0 |
| genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95 | Real / real_photo | Real -> Real | probe>trufor>pim -> probe>trufor | 8/2 | - | False | 0/1 | True | 0/0 |
| genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95 | Real / real_photo | Fake -> Real | probe>trufor -> probe>trufor | 2/2 | - | True | 1/2 | True | 0/0 |
| mnw__Real__DIV2K_valid_HR__0879__q95 | Real / real_photo | Uncertain -> Real | probe -> probe>trufor | 0/2 | - | False | 0/1 | True | 0/0 |

## 逐样本详情

### 1. `autosplice__41587__edited`
- 数据集/类别/真值：AutoSplice / real_base_edit / Fake（local=Tampered）
- 判决：旧 **Real** → 新 **Uncertain**；旧对=False，新对=False；弃权：False → True
- 工具路径：旧 `probe>trufor`（2 次，4 turns，24.1s） → 新 `probe`（1 次，2 turns，16.2s）
- PROBE 分数：旧 0.002675 / 新 0.002675；专家证据（忽略路径字段）相同：**False**
- 旧可见路径：2 处，全匿名=False，显式类别词=-，生成器/数据集词=-；示例：`traces/evidence/session_20261208_133254_41587_0/model_anomaly_map_E-e27a347568.png, traces/evidence/session_20261208_133254_41587_0/model_confidence_map_E-e27a347568.png`
- 新可见路径：0 处，全匿名=False；示例：`(无)`
- 首次输出分歧：call 0 / turn 1，prompt_text 相同=True，prompt_sha 相同=True，该 prompt 路径 token 旧/新=0/0
- 变化标签：verdict, tool_path, abstention；旧/新 early close? True；追加调用? False
- 旧报告摘要：工具状态：已测量 probe(E-996f63a05e)、trufor(E-e27a347568)；失败 无；未调用 pim。 整图AI生成检测得分极低（0.0027），局部TruFor高响应区可靠性中高且原图无编辑痕迹，支持真实拍摄。
- 新报告摘要：工具状态：已测量 probe(E-996f63a05e)；失败 无；未调用 trufor、pim。 整图AI生成证据不足（probe得分0.0027），但局部编辑未测，无法排除局部篡改可能。

### 2. `autosplice__51724__authentic`
- 数据集/类别/真值：AutoSplice / real_photo / Real（local=Not tampered）
- 判决：旧 **Real** → 新 **Uncertain**；旧对=True，新对=False；弃权：False → True
- 工具路径：旧 `probe>trufor>pim`（3 次，4 turns，28.47s） → 新 `trufor`（1 次，2 turns，19.29s）
- PROBE 分数：旧 0.418369 / 新 None；专家证据（忽略路径字段）相同：**False**
- 旧可见路径：5 处，全匿名=False，显式类别词=-，生成器/数据集词=-；示例：`traces/evidence/session_20261208_132237_51724/model_anomaly_map_E-ed6eec74f0.png, traces/evidence/session_20261208_132237_51724/model_confidence_map_E-ed6eec74f0.png`
- 新可见路径：2 处，全匿名=True；示例：`evidence/E-ed6eec74f0/anomaly_map.png, evidence/E-ed6eec74f0/reliability_map.png`
- 首次输出分歧：call 0 / turn 1，prompt_text 相同=True，prompt_sha 相同=True，该 prompt 路径 token 旧/新=0/0
- 变化标签：verdict, tool_path, abstention；旧/新 early close? True；追加调用? False
- 旧报告摘要：工具状态：已测量 probe(E-0d3078e09e)、trufor(E-ed6eec74f0)、pim(E-b97166161a)；失败 无；未调用 无。 整图来源工具判定为真实拍摄，局部编辑工具未发现强编辑证据，图像整体自然无明显AI生成伪影。
- 新报告摘要：工具状态：已测量 trufor(E-ed6eec74f0)；失败 无；未调用 probe、pim。 局部编辑检测分数低于阈值，且高响应区域可靠性不足，无法确认编辑；整图 AI 生成尚未测量，证据不足。

### 3. `autosplice__63067__authentic`
- 数据集/类别/真值：AutoSplice / real_photo / Real（local=Not tampered）
- 判决：旧 **Real** → 新 **Real**；旧对=True，新对=True；弃权：False → False
- 工具路径：旧 `probe>trufor`（2 次，4 turns，22.2s） → 新 `probe>trufor>pim`（3 次，5 turns，46.59s）
- PROBE 分数：旧 0.00696 / 新 0.00696；专家证据（忽略路径字段）相同：**False**
- 旧可见路径：2 处，全匿名=False，显式类别词=-，生成器/数据集词=-；示例：`traces/evidence/session_20261208_133318_63067/model_anomaly_map_E-05a2686880.png, traces/evidence/session_20261208_133318_63067/model_confidence_map_E-05a2686880.png`
- 新可见路径：5 处，全匿名=True；示例：`evidence/E-05a2686880/anomaly_map.png, evidence/E-05a2686880/reliability_map.png`
- 首次输出分歧：call 0 / turn 1，prompt_text 相同=True，prompt_sha 相同=True，该 prompt 路径 token 旧/新=0/0
- 变化标签：tool_path；旧/新 early close? False；追加调用? True
- 旧报告摘要：工具状态：已测量 probe(E-e5b8620520)、trufor(E-05a2686880)；失败 无；未调用 pim。 整图AI生成概率极低，局部TruFor响应未达阈值且原图内容可解释，无编辑证据。
- 新报告摘要：工具状态：已测量 probe(E-e5b8620520)、trufor(E-05a2686880)、pim(E-3e9f455c24)；失败 无；未调用 无。 整图AI生成概率极低（0.007），局部编辑证据不足且无具体反证，支持真实拍摄。

### 4. `columbia__canong3_canonxt_sub_15__authentic`
- 数据集/类别/真值：Columbia / real_photo / Real（local=Not tampered）
- 判决：旧 **Real** → 新 **Real**；旧对=True，新对=True；弃权：False → False
- 工具路径：旧 `probe>trufor>pim`（3 次，5 turns，31.21s） → 新 `probe>trufor`（2 次，4 turns，34.42s）
- PROBE 分数：旧 0.000406 / 新 0.000406；专家证据（忽略路径字段）相同：**False**
- 旧可见路径：5 处，全匿名=False，显式类别词=['authentic']，生成器/数据集词=['canon', 'canong3']；示例：`traces/evidence/session_20261208_133557_canong3_05_sub_05__authentic/model_anomaly_map_E-650f4d81e7.png, traces/evidence/session_20261208_133557_canong3_05_sub_05__authentic/model_confidence_map_E-650f4d81e7.png`
- 新可见路径：2 处，全匿名=True；示例：`evidence/E-650f4d81e7/anomaly_map.png, evidence/E-650f4d81e7/reliability_map.png`
- 首次输出分歧：call 0 / turn 1，prompt_text 相同=True，prompt_sha 相同=True，该 prompt 路径 token 旧/新=0/0
- 变化标签：tool_path；旧/新 early close? True；追加调用? False
- 旧报告摘要：工具状态：已测量 probe(E-f4f390290f)、trufor(E-650f4d81e7)、pim(E-578cd9b59d)；失败 无；未调用 无。 整图来源工具显示极低AI生成概率，局部编辑无证据支持，支持真实拍摄。
- 新报告摘要：工具状态：已测量 probe(E-f4f390290f)、trufor(E-650f4d81e7)；失败 无；未调用 pim。 整图AI生成检测得分极低（0.0004），局部编辑检测无强响应且原图内容自然，支持真实拍摄。

### 5. `columbia__canong3_kodakdcs330_sub_04__authentic`
- 数据集/类别/真值：Columbia / real_photo / Real（local=Not tampered）
- 判决：旧 **Real** → 新 **Real**；旧对=True，新对=True；弃权：False → False
- 工具路径：旧 `probe>trufor`（2 次，4 turns，26.23s） → 新 `probe>trufor>pim`（3 次，5 turns，49.93s）
- PROBE 分数：旧 0.000433 / 新 0.000433；专家证据（忽略路径字段）相同：**False**
- 旧可见路径：2 处，全匿名=False，显式类别词=['authentic']，生成器/数据集词=['canon', 'canong3']；示例：`traces/evidence/session_20261208_133517_canong3_08_sub_07__authentic/model_anomaly_map_E-c76c581308.png, traces/evidence/session_20261208_133517_canong3_08_sub_07__authentic/model_confidence_map_E-c76c581308.png`
- 新可见路径：5 处，全匿名=True；示例：`evidence/E-c76c581308/anomaly_map.png, evidence/E-c76c581308/reliability_map.png`
- 首次输出分歧：call 0 / turn 1，prompt_text 相同=True，prompt_sha 相同=True，该 prompt 路径 token 旧/新=0/0
- 变化标签：tool_path；旧/新 early close? False；追加调用? True
- 旧报告摘要：工具状态：已测量 probe(E-f4f390290f)、trufor(E-c76c581308)；失败 无；未调用 pim。 整图AI生成概率极低（0.0004），局部编辑证据不足（TruFor分数0.4821低于阈值），倾向真实拍摄。
- 新报告摘要：工具状态：已测量 probe(E-f4f390290f)、trufor(E-c76c581308)、pim(E-a98cd39a2a)；失败 无；未调用 无。 整图AI生成概率极低（0.0004），局部无强编辑证据，倾向真实拍摄。

### 6. `eb_gen_016_letter_style_real__original`
- 数据集/类别/真值：EditBench / pure_ai / Fake（local=Not tampered）
- 判决：旧 **Uncertain** → 新 **Real**；旧对=False，新对=False；弃权：True → False
- 工具路径：旧 `probe>trufor>pim`（3 次，5 turns，37.28s） → 新 `probe>trufor>pim`（3 次，5 turns，55.14s）
- PROBE 分数：旧 0.335024 / 新 0.335024；专家证据（忽略路径字段）相同：**True**
- 旧可见路径：5 处，全匿名=False，显式类别词=['original']，生成器/数据集词=['eb_gen']；示例：`traces/evidence/session_20261208_133717_eb_gen_016_letter_style_real__original/model_anomaly_map_E-fd5c372ea4.png, traces/evidence/session_20261208_133717_eb_gen_016_letter_style_real__original/model_confidence_map_E-fd5c372ea4.png`
- 新可见路径：5 处，全匿名=True；示例：`evidence/E-fd5c372ea4/anomaly_map.png, evidence/E-fd5c372ea4/reliability_map.png`
- 首次输出分歧：call 0 / turn 1，prompt_text 相同=True，prompt_sha 相同=True，该 prompt 路径 token 旧/新=0/0
- 变化标签：verdict, abstention；旧/新 early close? False；追加调用? False
- 旧报告摘要：工具状态：已测量 probe(E-f78671064e)、trufor(E-fd5c372ea4)、pim(E-7730d40adf)；失败 无；未调用 无。 局部编辑证据存在但不充分，且无具体反证解释异常响应，无法确定图像整体真伪。
- 新报告摘要：工具状态：已测量 probe(E-f78671064e)、trufor(E-fd5c372ea4)、pim(E-7730d40adf)；失败 无；未调用 无。 整图AI生成概率低（0.335），局部编辑证据不足，倾向真实拍摄。

### 7. `genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95`
- 数据集/类别/真值：GenImage / real_photo / Real（local=Not tampered）
- 判决：旧 **Real** → 新 **Real**；旧对=True，新对=True；弃权：False → False
- 工具路径：旧 `probe>trufor`（2 次，4 turns，33.92s） → 新 `probe>trufor>pim`（3 次，5 turns，53.81s）
- PROBE 分数：旧 0.000208 / 新 0.000208；专家证据（忽略路径字段）相同：**False**
- 旧可见路径：2 处，全匿名=False，显式类别词=-，生成器/数据集词=-；示例：`traces/evidence/session_20261208_132805_9e373e39-cf9e-465b-bdca-fa1040c3e7f4/model_anomaly_map_E-2a76a323b1.png, traces/evidence/session_20261208_132805_9e373e39-cf9e-465b-bdca-fa1040c3e7f4/model_confidence_map_E-2a76a323b1.png`
- 新可见路径：5 处，全匿名=True；示例：`evidence/E-2a76a323b1/anomaly_map.png, evidence/E-2a76a323b1/reliability_map.png`
- 首次输出分歧：call 0 / turn 1，prompt_text 相同=True，prompt_sha 相同=True，该 prompt 路径 token 旧/新=0/0
- 变化标签：tool_path；旧/新 early close? False；追加调用? True
- 旧报告摘要：工具状态：已测量 probe(E-13e18eaa70)、trufor(E-2a76a323b1)；失败 无；未调用 pim。 整图AI生成倾向极低（probe得分0.0002），局部编辑检测无强响应（trufor得分0.1393，热区为石墙边缘且无内容支持），图像整体符合真实拍摄特征。
- 新报告摘要：工具状态：已测量 probe(E-13e18eaa70)、trufor(E-2a76a323b1)、pim(E-f39d0ddcf8)；失败 无；未调用 无。 整图来源工具 probe 显示极低 AI 生成概率，局部工具 trufor 和 pim 未发现强编辑证据，支持真实拍摄。

### 8. `genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95`
- 数据集/类别/真值：GenImage / real_photo / Real（local=Not tampered）
- 判决：旧 **Real** → 新 **Real**；旧对=True，新对=True；弃权：False → False
- 工具路径：旧 `probe>trufor>pim`（3 次，6 turns，40.28s） → 新 `probe>trufor`（2 次，4 turns，32.92s）
- PROBE 分数：旧 0.001954 / 新 0.001954；专家证据（忽略路径字段）相同：**False**
- 旧可见路径：8 处，全匿名=False，显式类别词=-，生成器/数据集词=-；示例：`traces/evidence/session_20261208_131932_e283dbf2-952e-40df-8085-b221c611cd8c/model_anomaly_map_E-9ca6a31ae3.png, traces/evidence/session_20261208_131932_e283dbf2-952e-40df-8085-b221c611cd8c/model_confidence_map_E-9ca6a31ae3.png`
- 新可见路径：2 处，全匿名=True；示例：`evidence/E-9ca6a31ae3/anomaly_map.png, evidence/E-9ca6a31ae3/reliability_map.png`
- 首次输出分歧：call 0 / turn 1，prompt_text 相同=True，prompt_sha 相同=True，该 prompt 路径 token 旧/新=0/0
- 变化标签：tool_path；旧/新 early close? True；追加调用? False
- 旧报告摘要：工具状态：已测量 probe(E-f1d776036c)、trufor(E-9ca6a31ae3)、pim(E-8b3ba83af0)；失败 无；未调用 无。 整图AI生成判别器得分极低（0.002），支持真实拍摄；局部编辑证据不足，无可靠反证，结论可靠。
- 新报告摘要：工具状态：已测量 probe(E-f1d776036c)、trufor(E-9ca6a31ae3)；失败 无；未调用 pim。 整图来源检测分数极低，局部编辑证据为候选但无具体内容改变，支持真实拍摄。

### 9. `genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95`
- 数据集/类别/真值：GenImage / real_photo / Real（local=Not tampered）
- 判决：旧 **Fake** → 新 **Real**；旧对=False，新对=True；弃权：False → False
- 工具路径：旧 `probe>trufor`（2 次，4 turns，26.27s） → 新 `probe>trufor`（2 次，4 turns，34.81s）
- PROBE 分数：旧 0.057179 / 新 0.057179；专家证据（忽略路径字段）相同：**True**
- 旧可见路径：2 处，全匿名=False，显式类别词=-，生成器/数据集词=-；示例：`traces/evidence/session_20261208_131905_eb70b946-fed2-48de-a2ec-8baa87e92ac8/model_anomaly_map_E-539a0fbe4c.png, traces/evidence/session_20261208_131905_eb70b946-fed2-48de-a2ec-8baa87e92ac8/model_confidence_map_E-539a0fbe4c.png`
- 新可见路径：2 处，全匿名=True；示例：`evidence/E-539a0fbe4c/anomaly_map.png, evidence/E-539a0fbe4c/reliability_map.png`
- 首次输出分歧：call 1 / turn 2，prompt_text 相同=True，prompt_sha 相同=True，该 prompt 路径 token 旧/新=0/0
- 变化标签：verdict；旧/新 early close? False；追加调用? False
- 旧报告摘要：工具状态：已测量 probe(E-5368ab4691)、trufor(E-539a0fbe4c)；失败 无；未调用 pim。 局部编辑证据（TruFor高响应+高可靠性）支持Fake，整图AI生成概率低但不足以否定局部编辑。
- 新报告摘要：工具状态：已测量 probe(E-5368ab4691)、trufor(E-539a0fbe4c)；失败 无；未调用 pim。 整图AI生成判别器得分极低（0.057），且局部工具未发现可解释的编辑证据，支持真实拍摄。

### 10. `mnw__Real__DIV2K_valid_HR__0879__q95`
- 数据集/类别/真值：MNW / real_photo / Real（local=Not tampered）
- 判决：旧 **Uncertain** → 新 **Real**；旧对=False，新对=True；弃权：True → False
- 工具路径：旧 `probe`（1 次，2 turns，13.86s） → 新 `probe>trufor`（2 次，4 turns，55.35s）
- PROBE 分数：旧 0.006336 / 新 0.006336；专家证据（忽略路径字段）相同：**False**
- 旧可见路径：0 处，全匿名=False，显式类别词=-，生成器/数据集词=-；示例：`(无)`
- 新可见路径：2 处，全匿名=True；示例：`evidence/E-e0422ff03b/anomaly_map.png, evidence/E-e0422ff03b/reliability_map.png`
- 首次输出分歧：call 0 / turn 1，prompt_text 相同=True，prompt_sha 相同=True，该 prompt 路径 token 旧/新=0/0
- 变化标签：verdict, tool_path, abstention；旧/新 early close? False；追加调用? True
- 旧报告摘要：工具状态：已测量 probe(E-cf1fc161c4)；失败 无；未调用 trufor、pim。 整图来源工具显示为真实拍摄，但局部编辑未测，无法排除局部篡改可能。
- 新报告摘要：工具状态：已测量 probe(E-cf1fc161c4)、trufor(E-e0422ff03b)；失败 无；未调用 pim。 整图AI生成概率极低（0.006），局部编辑检测分数低于阈值且无可靠证据支持编辑，倾向真实拍摄。

