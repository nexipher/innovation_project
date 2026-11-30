# SFT 小试训练清单（等待确认，未训练）

来源：`sft_data/lora_small_20261128/selection_pending.json` 的 24 条；真实 PROBE/TruFor 与候选轨迹沿用 `sft_data/sft_candidates_20261127`。
训练源隔离：200 张 dev 重叠 **0**；30 张验证集重叠 **0**。

## 决策覆盖

| 类型 | 数量 | 说明 |
|---|---:|---|
| single_expert | 2 | probe-only / trufor-only，单专家足够即结案 |
| second_call_missing_measurement | 14 | 先测一问，再补另一位专家 |
| conflict_visual_evidence | 8 | 专家冲突/边界，用图像内容判读 |

## 当前规则标签修正

24 条中 **7** 条旧局部目标为 `Not applicable`，需要按当前规则改写 closing turn：

| 旧 → 建议 | 数量 |
|---|---:|
| Not applicable → Not tampered | 3 |
| Not applicable → Uncertain | 4 |
| Not tampered → Not tampered | 5 |
| Tampered → Tampered | 9 |
| Uncertain → Uncertain | 3 |

生成图逐条建议：TruFor 低分 → `Not tampered`；TruFor 高分/仅候选 → `Uncertain`；单 PROBE 未测局部 → `Uncertain`。逐条建议 verdict 见 `relabel_proposal.json`；这些改写尚未写入候选 trace，确认后才改。

## 长度与预检

| 样本 | tokens | 图片 |
|---|---:|---:|
| `genimage__Midjourney__229_midjourney_197__q95` | 11677 | 5 |
| `genimage__SD15__459_sdv5_00195__q95` | 9608 | 5 |
| `genimage__Real__e4ce4d06-00f7-456f-a17e-6049516d9668__q95` | 9420 | 5 |

- `max_length=12000`；最长 11677，未截断。
- LoRA 目标：q/k/v/o + gate/up/down；按 36 层、hidden 4096、kv 1024、intermediate 12288、rank 16 估算可训练参数 **43,646,976**（当前训练脚本仅 attention 的 15,335,424；需先改配置）。
- 确认后用最长样本做 10 步显存预检；预检通过才启动小批训练。

## 逐条清单

| sample | 决策 | calls | tokens | 旧局部→建议 | action |
|---|---|---|---:|---|---|
| `autosplice__54029__1__q95` | second_call_missing_measurement | trufor,probe | 8972 | Tampered→Tampered | keep |
| `autosplice__55310__1__q95` | second_call_missing_measurement | trufor,probe | 8853 | Tampered→Tampered | keep |
| `autosplice__45749__1__q95` | second_call_missing_measurement | probe,trufor | 8837 | Tampered→Tampered | keep |
| `autosplice__69868__0__q95` | second_call_missing_measurement | trufor,probe | 9005 | Tampered→Tampered | keep |
| `autosplice__48251__0__q95` | second_call_missing_measurement | probe,trufor | 8958 | Tampered→Tampered | keep |
| `autosplice__51186__authentic__q95` | conflict_visual_evidence | trufor,probe | 8917 | Not tampered→Not tampered | keep |
| `autosplice__65547__authentic__q95` | conflict_visual_evidence | trufor,probe | 9019 | Uncertain→Uncertain | keep |
| `genimage__SD15__459_sdv5_00195__q95` | second_call_missing_measurement | trufor,probe | 9608 | Not applicable→Uncertain | rewrite_generated_local_na |
| `single_probe__genimage__Glide__GLIDE_1000_200_01_185_glide_00020__q95` | single_expert | probe | 6626 | Not applicable→Uncertain | rewrite_generated_local_na |
| `single_trufor__autosplice__54029__1__q95` | single_expert | trufor | 7669 | Tampered→Tampered | keep |
| `autosplice__52769__authentic__q95` | conflict_visual_evidence | trufor,probe | 8800 | Uncertain→Uncertain | keep |
| `autosplice__57332__authentic__q95` | conflict_visual_evidence | trufor,probe | 8874 | Not tampered→Not tampered | keep |
| `autosplice__70684__authentic__q95` | conflict_visual_evidence | trufor,probe | 8871 | Uncertain→Uncertain | keep |
| `autosplice__45914__2__q95` | second_call_missing_measurement | probe,trufor | 8879 | Tampered→Tampered | keep |
| `autosplice__64223__2__q95` | second_call_missing_measurement | trufor,probe | 9057 | Tampered→Tampered | keep |
| `autosplice__72548__1__q95` | second_call_missing_measurement | trufor,probe | 8854 | Tampered→Tampered | keep |
| `genimage__ADM__921_adm_7__q95` | second_call_missing_measurement | probe,trufor | 8727 | Not applicable→Not tampered | rewrite_generated_local_na |
| `genimage__BigGAN__545_biggan_00074__q95` | second_call_missing_measurement | probe,trufor | 8669 | Not applicable→Not tampered | rewrite_generated_local_na |
| `genimage__Glide__GLIDE_1000_200_01_185_glide_00020__q95` | second_call_missing_measurement | probe,trufor | 8757 | Not applicable→Not tampered | rewrite_generated_local_na |
| `genimage__Midjourney__229_midjourney_197__q95` | second_call_missing_measurement | probe,trufor | 11677 | Not applicable→Uncertain | rewrite_generated_local_na |
| `genimage__Wukong__217_wukong_image88__q95` | second_call_missing_measurement | probe,trufor | 9171 | Not applicable→Uncertain | rewrite_generated_local_na |
| `genimage__Real__96d68646-b0a2-450e-ac0a-a5a1b58aa6c8__q95` | conflict_visual_evidence | probe,trufor | 8892 | Not tampered→Not tampered | keep |
| `genimage__Real__b3cfabea-3cae-414b-a9e7-37f421542552__q95` | conflict_visual_evidence | trufor,probe | 9055 | Not tampered→Not tampered | keep |
| `genimage__Real__e4ce4d06-00f7-456f-a17e-6049516d9668__q95` | conflict_visual_evidence | trufor,probe | 9420 | Not tampered→Not tampered | keep |

## 边界

本轮只整理清单；未改 trace、未加载 trainer、未训练、未扩样。等确认后再重写 7 条生成图 closing turn，并修改 LoRA target modules。
