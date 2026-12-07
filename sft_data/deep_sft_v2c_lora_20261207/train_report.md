# v2c 第一轮 LoRA 训练（48 GB vGPU）

- Adapter：`sft_data/deep_sft_v2c_lora_20261207/adapter/`（334 MB `adapter_model.safetensors`）
- 数据：`sft_data/deep_sft_v2c_20261207/candidates_v2c_full.json`，20 个监督切片 × 2 epoch = **40/40 步**
- 模型：原始 `Qwen/Qwen3-VL-8B-Instruct@0c351dd0`，BF16，`device_map=auto`
- LoRA：语言侧 `q/k/v/o + gate/up/down`，rank=32、alpha=64、dropout=0.05；视觉塔 576,388,336 参数冻结
- 可训练参数：87,293,952（0.9859%）
- 优化器：AdamW，lr=1e-4，betas=(0.9,0.999)，eps=1e-8，weight_decay=0.01
- gradient checkpointing：`use_reentrant=False`；micro-batch=1、grad accumulation=1、max_length=28,000
- GPU：NVIDIA vGPU-48GB，torch 总容量 50.864 GB

## Loss

| 项 | 值 |
|---|---:|
| 40 步均值 | 0.771263 |
| 最小 / 最大 | 0.253020 / 1.733175 |
| Epoch 1 均值 / 末步 | 0.971284 / 1.733175 |
| Epoch 2 均值 / 末步 | 0.571243 / 0.779359 |

## 耗时与显存

| 项 | 值 |
|---|---:|
| 总耗时 | 521.683 s |
| 平均 / 最大单步 | 12.874 s / 22.057 s |
| 峰值 allocated | 38.878 GB |
| 峰值 reserved | 39.911 GB |

## LoRA 更新

- `lora_B_nonzero=252/252`（末步）；全部 504 个 LoRA 张量均参与梯度
- 参数范数 51.856118 → 52.758149
- 训练结束保存 adapter、processor、`train_config`（在 `train_summary.json`）和逐步 `train_log.jsonl`

日志：`sft_data/deep_sft_v2c_lora_20261207/train.log`；逐步记录：`train_log.jsonl`；汇总：`train_summary.json`。
