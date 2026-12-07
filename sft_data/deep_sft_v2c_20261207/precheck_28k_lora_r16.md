# v2c 28k LoRA rank-16 预检重试

- 时间：2026-12-07T20:12:58
- 状态：**长输入仍 OOM（0/3）；60430 短输入单步通过（1/1）**
- 相对 §14.104 只改 rank=32→16、alpha=64→32；其余配置不变。
- 数据：`sft_data/deep_sft_v2c_20261207/candidates_v2c_full.json`
- 模型：`Qwen/Qwen3-VL-8B-Instruct@0c351dd0`，原始快照初始化新 adapter

## 配置

| 项 | 值 |
|---|---|
| LoRA rank / alpha / dropout | 16 / 32 / 0.05 |
| target modules | q_proj, k_proj, v_proj, o_proj, gate_proj, up_proj, down_proj |
| optimizer / lr | AdamW / 1e-4 |
| dtype / device_map | bfloat16 / auto |
| gradient checkpointing | True（use_reentrant=False） |
| micro-batch / grad accumulation / max_length | 1 / 1 / 28,000 |
| 可训练参数 | 43,646,976（0.4954%） |
| 视觉塔 | `base_model.model.model.visual`，576,388,336 参数，requires_grad_true=0 |
| LoRA 位置 | 504 个张量，全部 `language_model`，视觉塔 0 个 |

## 数据契约

| 切片 | tokens | 图 | 监督 tokens | 目标 | 证据 |
|---|---:|---:|---:|---|---|
| `mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95` | 26163 | 6 | 502 | span [25660, 26162]，未截断 | 3 轮 / ['probe', 'trufor', 'pim'] |
| `autosplice__60430__1__q95__call_pim` | 13060 | 4 | 150 | span [12909, 13059]，含 `<call_pim>` | 1 轮 / ['trufor']，PIM 输入=False |

## 长输入：ByteDance 3 步

- 已完成：**0 / 3**；失败阶段 `step_1_forward_backward`（`loss.backward()` 内 checkpoint 重算 MLP `gate_proj/up_proj/down_proj`）。
- 失败时 allocated **31.989 GB** / reserved **33.001 GB**；峰值 allocated **32.846 GB** / reserved **33.213 GB**。
- OOM 原文：尝试分配 1.20 GiB；总容量 31.48 GiB，剩余 433.69 MiB；进程占用 31.04 GiB，其中 PyTorch 分配 30.59 GiB。
- 与 rank=32 的 §14.104 相比，峰值 allocated 33.029→32.846 GB（约 −0.18 GB），仍未跨过容量线，没有完成任何优化步。

## 短输入：60430 call_pim 1 步（独立进程）

| step | sample | tokens | images | target tokens | loss | 耗时 s | peak allocated GB | peak reserved GB |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | `autosplice__60430__1__q95__call_pim` | 13060 | 4 | 150 | 1.929502 | 14.916 | 27.759 | 28.67 |

- LoRA 更新：`lora_grad_tensors=504`，`lora_grad_nonzero=252`（第一步仅 B 侧有梯度），`lora_B_nonzero=252/252`，`lora_param_norm=36.657771`。
- 结论：13,060-token、4 图的短切片可以完成前向、反向和一次 AdamW 更新；26,163-token、6 图的长切片在当前 31.48 GiB 卡上仍不能完成反向。

## 路径

- 长输入：`sft_data/deep_sft_v2c_20261207/precheck_28k_lora_r16/precheck_28k_lora.json`，日志 `precheck_28k_lora_r16.log`
- 短输入：`sft_data/deep_sft_v2c_20261207/precheck_28k_lora_r16_callonly/precheck_28k_lora.json`，日志 `precheck_28k_lora_r16_callonly.log`
- 本节同时保留 §14.104 的 rank-32 结果，未覆盖。
