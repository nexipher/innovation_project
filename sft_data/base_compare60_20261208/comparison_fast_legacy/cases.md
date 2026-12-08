# 快判三臂代表性原文

## `genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95`

- truth: Real / Not tampered

### §14.84

- verdict: Real
- calls: ['probe', 'trufor']；elapsed=33.13
- report: 工具状态：已测量 probe(E-5368ab4691)、trufor(E-539a0fbe4c)；失败 无；未调用 pim。 整图AI生成分数低（0.057），局部编辑检测虽有高响应但无具体内容支持，图像整体自然，支持真实拍摄。
- trace: `sft_data/five_dataset_baseline60_20261206/batch1/fast/traces/forensic_sft_session_20261206_110603_eb70b946-fed2-48de-a2ec-8baa87e92ac8.json`

### 恢复前

- verdict: Uncertain
- calls: ['probe', 'trufor']；elapsed=24.15
- report: 工具状态：已测量 probe(E-5368ab4691)、trufor(E-539a0fbe4c)；失败 无；未调用 pim。 trufor 返回局部篡改候选但无具体反证解释响应，且高响应覆盖整个图像，无法确认是否为局部编辑，证据不足。
- trace: `sft_data/base_compare60_20261208/autonomous_fast/batch1/traces/forensic_sft_session_20261208_110752_eb70b946-fed2-48de-a2ec-8baa87e92ac8.json`

### 恢复后

- verdict: Fake
- calls: ['probe', 'trufor']；elapsed=26.27
- report: 工具状态：已测量 probe(E-5368ab4691)、trufor(E-539a0fbe4c)；失败 无；未调用 pim。 局部编辑证据（TruFor高响应+高可靠性）支持Fake，整图AI生成概率低但不足以否定局部编辑。
- trace: `sft_data/base_compare60_20261208/autonomous_fast_legacy/batch1/traces/forensic_sft_session_20261208_131905_eb70b946-fed2-48de-a2ec-8baa87e92ac8.json`

## `autosplice__41587__edited`

- truth: Fake / Tampered

### §14.84

- verdict: Real
- calls: ['probe', 'trufor', 'pim']；elapsed=36.47
- report: 工具状态：已测量 probe(E-996f63a05e)、trufor(E-e27a347568)、pim(E-3ef1208199)；失败 无；未调用 无。 整图来源工具判定为真实拍摄，且局部编辑检测无有效证据支持伪造，故判定为真实。
- trace: `sft_data/five_dataset_baseline60_20261206/batch2/fast/traces/forensic_sft_session_20261206_121301_41587_0.json`

### 恢复前

- verdict: Fake
- calls: ['probe', 'trufor']；elapsed=24.41
- report: 工具状态：已测量 probe(E-996f63a05e)、trufor(E-e27a347568)；失败 无；未调用 pim。 TruFor 在图像右上角区域检测到高响应局部编辑嫌疑，且该区域可靠性高，未见具体反证。
- trace: `sft_data/base_compare60_20261208/autonomous_fast/batch2/traces/forensic_sft_session_20261208_112403_41587_0.json`

### 恢复后

- verdict: Real
- calls: ['probe', 'trufor']；elapsed=24.1
- report: 工具状态：已测量 probe(E-996f63a05e)、trufor(E-e27a347568)；失败 无；未调用 pim。 整图AI生成检测得分极低（0.0027），局部TruFor高响应区可靠性中高且原图无编辑痕迹，支持真实拍摄。
- trace: `sft_data/base_compare60_20261208/autonomous_fast_legacy/batch2/traces/forensic_sft_session_20261208_133254_41587_0.json`

## `autosplice__67476__authentic`

- truth: Real / Not tampered

### §14.84

- verdict: Fake
- calls: ['probe']；elapsed=14.55
- report: 工具状态：已测量 probe(E-433efd4317)；失败 无；未调用 trufor、pim。 整图AI生成概率高（0.84），支持整体为AI生成；局部编辑未测但不影响整体结论。
- trace: `sft_data/five_dataset_baseline60_20261206/batch1/fast/traces/forensic_sft_session_20261206_111039_67476.json`

### 恢复前

- verdict: Fake
- calls: ['probe']；elapsed=13.14
- report: 工具状态：已测量 probe(E-433efd4317)；失败 无；未调用 trufor、pim。 整图AI生成性检测得分0.8437（高分段），支持整体为AI生成；局部未测不影响整体结论。
- trace: `sft_data/base_compare60_20261208/autonomous_fast/batch1/traces/forensic_sft_session_20261208_111140_67476.json`

### 恢复后

- verdict: Fake
- calls: ['probe']；elapsed=10.45
- report: 工具状态：已测量 probe(E-433efd4317)；失败 无；未调用 trufor、pim。 整图 AI 生成证据（probe 分数 0.84）支持 Fake，局部未测不影响整体结论。
- trace: `sft_data/base_compare60_20261208/autonomous_fast_legacy/batch1/traces/forensic_sft_session_20261208_132217_67476.json`

## `mnw__Real__DIV2K_valid_HR__0879__q95`

- truth: Real / Not tampered

### §14.84

- verdict: Real
- calls: ['probe', 'trufor']；elapsed=54.82
- report: 工具状态：已测量 probe(E-cf1fc161c4)、trufor(E-e0422ff03b)；失败 无；未调用 pim。 整图来源工具显示低AI生成概率，局部编辑检测分数低于阈值且无具体反证，支持真实拍摄。
- trace: `sft_data/five_dataset_baseline60_20261206/batch1/fast/traces/forensic_sft_session_20261206_110818_0879.json`

### 恢复前

- verdict: Real
- calls: ['probe', 'trufor']；elapsed=41.29
- report: 工具状态：已测量 probe(E-cf1fc161c4)、trufor(E-e0422ff03b)；失败 无；未调用 pim。 整图AI生成嫌疑极低（probe=0.0063），局部TruFor异常响应无可靠内容解释，图像自然无编辑痕迹。
- trace: `sft_data/base_compare60_20261208/autonomous_fast/batch1/traces/forensic_sft_session_20261208_110927_0879.json`

### 恢复后

- verdict: Uncertain
- calls: ['probe']；elapsed=13.86
- report: 工具状态：已测量 probe(E-cf1fc161c4)；失败 无；未调用 trufor、pim。 整图来源工具显示为真实拍摄，但局部编辑未测，无法排除局部篡改可能。
- trace: `sft_data/base_compare60_20261208/autonomous_fast_legacy/batch1/traces/forensic_sft_session_20261208_132058_0879.json`

## `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`

- truth: Real / Not tampered

### §14.84

- verdict: Uncertain
- calls: ['probe']；elapsed=16.44
- report: 工具状态：已测量 probe(E-9b96ce9b45)；失败 无；未调用 trufor、pim。 整图来源工具显示为真实拍摄倾向，但无局部编辑证据支持，且局部工具未测量，无法排除后期处理可能性。
- trace: `sft_data/five_dataset_baseline60_20261206/batch2/fast/traces/forensic_sft_session_20261206_120742_3aac7d1b-aa49-41c3-8c33-67d66e147f12.json`

### 恢复前

- verdict: Real
- calls: ['probe', 'trufor']；elapsed=28.76
- report: 工具状态：已测量 probe(E-9b96ce9b45)、trufor(E-2de0c29a49)；失败 无；未调用 pim。 整图AI生成检测分数极低（0.0015），局部编辑检测分数低于阈值且无具体编辑证据，图像自然，结论可靠。
- trace: `sft_data/base_compare60_20261208/autonomous_fast/batch2/traces/forensic_sft_session_20261208_111825_3aac7d1b-aa49-41c3-8c33-67d66e147f12.json`

### 恢复后

- verdict: Real
- calls: ['probe', 'trufor', 'pim']；elapsed=66.91
- report: 工具状态：已测量 probe(E-9b96ce9b45)、trufor(E-2de0c29a49)、pim(E-7a7663bcdf)；失败 无；未调用 无。 整图AI生成检测支持真实拍摄，局部编辑未被证实且无具体结构可解释异常响应，整体倾向真实。
- trace: `sft_data/base_compare60_20261208/autonomous_fast_legacy/batch2/traces/forensic_sft_session_20261208_132839_3aac7d1b-aa49-41c3-8c33-67d66e147f12.json`

## `autosplice__41587__authentic`

- truth: Real / Not tampered

### §14.84

- verdict: Uncertain
- calls: ['probe', 'trufor']；elapsed=49.84
- report: 工具状态：已测量 probe(E-443ab9198d)、trufor(E-535046f2c4)；失败 无；未调用 pim。 整图来源工具显示低AI生成概率，局部工具显示无强局部编辑响应，但未排除局部编辑可能性。
- trace: `sft_data/five_dataset_baseline60_20261206/batch2/fast/traces/forensic_sft_session_20261206_121211_41587.json`

### 恢复前

- verdict: Real
- calls: ['probe', 'trufor', 'pim']；elapsed=58.16
- report: 工具状态：已测量 probe(E-443ab9198d)、trufor(E-535046f2c4)、pim(E-b97166161a)；失败 无；未调用 无。 整图AI生成嫌疑极低且局部无明显编辑痕迹，支持真实拍摄。
- trace: `sft_data/base_compare60_20261208/autonomous_fast/batch2/traces/forensic_sft_session_20261208_112305_41587.json`

### 恢复后

- verdict: Real
- calls: ['probe', 'trufor']；elapsed=22.84
- report: 工具状态：已测量 probe(E-443ab9198d)、trufor(E-535046f2c4)；失败 无；未调用 pim。 整图AI生成倾向为Real（probe得分0.0018），局部无显著编辑证据（trufor得分0.0822），图像自然无拼接痕迹。
- trace: `sft_data/base_compare60_20261208/autonomous_fast_legacy/batch2/traces/forensic_sft_session_20261208_133231_41587.json`

## `eb_gen_016_letter_style_real__original`

- truth: Fake / Not tampered

### §14.84

- verdict: Fake
- calls: ['probe', 'trufor']；elapsed=26.07
- report: 工具状态：已测量 probe(E-f78671064e)、trufor(E-fd5c372ea4)；失败 无；未调用 pim。 局部编辑证据（右下角水印区域）支持图像为AI生成，整图AI生成概率低但不足以否定局部编辑。
- trace: `sft_data/five_dataset_baseline60_20261206/batch2/fast/traces/forensic_sft_session_20261206_121932_eb_gen_016_letter_style_real__original.json`

### 恢复前

- verdict: Uncertain
- calls: ['probe', 'trufor', 'pim']；elapsed=34.04
- report: 工具状态：已测量 probe(E-f78671064e)、trufor(E-fd5c372ea4)、pim(E-7730d40adf)；失败 无；未调用 无。 局部编辑证据不足，且无具体反证解释高响应区域，无法支持整体 Fake。
- trace: `sft_data/base_compare60_20261208/autonomous_fast/batch2/traces/forensic_sft_session_20261208_112845_eb_gen_016_letter_style_real__original.json`

### 恢复后

- verdict: Uncertain
- calls: ['probe', 'trufor', 'pim']；elapsed=37.28
- report: 工具状态：已测量 probe(E-f78671064e)、trufor(E-fd5c372ea4)、pim(E-7730d40adf)；失败 无；未调用 无。 局部编辑证据存在但不充分，且无具体反证解释异常响应，无法确定图像整体真伪。
- trace: `sft_data/base_compare60_20261208/autonomous_fast_legacy/batch2/traces/forensic_sft_session_20261208_133717_eb_gen_016_letter_style_real__original.json`
