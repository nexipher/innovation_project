# v2c 28k LoRA 预检（48 GB vGPU，rank 32）

- 时间：2026-12-07T21:12:40
- 状态：**PASSED（4/4 步）**
- GPU：NVIDIA vGPU-48GB；torch 总容量 50.864 GB，加载前空闲 50.451 GB（`nvidia-smi` 49,140 MiB）
- 模型：`Qwen/Qwen3-VL-8B-Instruct@0c351dd0`，原始快照初始化新 adapter
- 对照：§14.104 在 32 GB 卡上 rank=32 第 1 步 OOM；本轮只换 48 GB 卡，配置恢复 rank=32/alpha=64。

## 配置

| 项 | 值 |
|---|---|
| LoRA rank / alpha / dropout | 32 / 64 / 0.05 |
| target modules | q_proj, k_proj, v_proj, o_proj, gate_proj, up_proj, down_proj |
| optimizer / lr | AdamW / 0.0001，betas=[0.9, 0.999]，eps=1e-08，weight_decay=0.01 |
| dtype / device_map | bfloat16 / auto |
| gradient checkpointing | True（use_reentrant=False） |
| micro-batch / grad accumulation / max_length | 1 / 1 / 28,000 |
| 可训练参数 | 87,293,952（0.9859%） |
| 视觉塔 | `base_model.model.model.visual`，576,388,336 参数，requires_grad_true=0 |
| LoRA 位置 | 504 个张量，全部 `language_model`，视觉塔 0 个 |
| 模型加载 | 6.43 s；加载后 allocated 17.883 GB / reserved 17.905 GB |

## 数据契约

| 切片 | tokens | 图 | 监督 tokens | 目标 | 证据 |
|---|---:|---:|---:|---|---|
| `mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95` | 26163 | 6 | 502 | span [25660, 26162]，未截断 | 3 轮 / ['probe', 'trufor', 'pim'] |
| `autosplice__60430__1__q95__call_pim` | 13060 | 4 | 150 | span [12909, 13059]，含 `<call_pim>` | 1 轮 / ['trufor']，PIM 输入=False |

## 逐步结果

| step | sample | tokens | 图 | 目标 tokens | loss | 耗时 s | peak allocated GB | peak reserved GB | LoRA B 非零 | 参数范数 |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | `mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95` | 26163 | 6 | 502 | 0.971572 | 22.388 | 38.18 | 39.364 | 252/252 | 51.851884 |
| 2 | `mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95` | 26163 | 6 | 502 | 0.849449 | 21.861 | 38.878 | 39.825 | 252/252 | 51.875614 |
| 3 | `mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95` | 26163 | 6 | 502 | 0.684556 | 21.94 | 38.878 | 39.825 | 252/252 | 51.908639 |
| 4 | `autosplice__60430__1__q95__call_pim` | 13060 | 4 | 150 | 1.729922 | 9.287 | 28.638 | 39.825 | 252/252 | 51.935085 |

- 第 1 步只有 B 侧有梯度（252/504 非零），符合 LoRA B 零初始化；第 2–4 步 A/B 两侧 504/504 非零。
- 每步 `lora_B_nonzero=252/252`，参数范数 51.851884→51.875614→51.908639→51.935085，adapter 参数持续更新。
- 第 4 步 peak reserved 仍为 39.825 GB，是第 2/3 步保留的 allocator 缓存；第 4 步自身 peak allocated 28.638 GB。

## 与 32 GB 两组对照

| 运行 | GPU | rank | 结果 | 长输入峰值 allocated/reserved GB |
|---|---|---:|---|---|
| §14.104 | 4080 SUPER 31.48 GiB | 32 | 0/4（第 1 步反向 OOM） | 33.029 / 33.385 |
| §14.105 | 4080 SUPER 31.48 GiB | 16 | 长输入 0/3 OOM；60430 单步 1/1 | 32.846 / 33.213（长）；27.759 / 28.670（短） |
| §14.106 | vGPU-48GB 50.864 GB | 32 | **4/4** | **38.878 / 39.825** |

- 48 GB 卡上 rank-32 长输入峰值 allocated 38.878 GB，比 32 GB 卡的 OOM 点高约 5.8 GB，说明 32 GB 卡不是配置错误，而是显存容量不足。
- 60430 call 切片：labels 含 `<call_pim>`，输入只有原图 + TruFor 三张证据图，无 PIM JSON/图。

## 路径

- 结果：`sft_data/deep_sft_v2c_20261207/precheck_28k_lora_48gb/precheck_28k_lora.json`
- 日志：`sft_data/deep_sft_v2c_20261207/precheck_28k_lora_48gb.log`
- §14.104/§14.105 的 32 GB 记录未覆盖。
