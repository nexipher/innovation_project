# v2c 28k LoRA 真实训练预检

- 时间：2026-12-07T19:38:27
- 状态：**FAILED**（OOM，0/4 步）
- 数据：`sft_data/deep_sft_v2c_20261207/candidates_v2c_full.json`
- 模型：`Qwen/Qwen3-VL-8B-Instruct@0c351dd0`
- 日志：`sft_data/deep_sft_v2c_20261207/precheck_28k_lora.log`

## 配置

| 项 | 值 |
|---|---|
| LoRA rank / alpha / dropout | 32 / 64 / 0.05 |
| target modules | q_proj, k_proj, v_proj, o_proj, gate_proj, up_proj, down_proj |
| optimizer / lr | AdamW / 0.0001，betas=[0.9, 0.999]，eps=1e-08，weight_decay=0.01 |
| dtype / device_map | bfloat16 / auto |
| gradient checkpointing | True（use_reentrant=False） |
| micro-batch / grad accumulation | 1 / 1 |
| max_length | 28000 |
| 计划步数 | 4（ByteDance 3 + 60430 call 1） |

## GPU 与模型

- GPU：NVIDIA GeForce RTX 4080 SUPER，total 33.796 GB（torch 报 31.48 GiB），加载前空闲 33.527 GB
- 模型加载：6.01 s，加载后 allocated 17.883 GB / reserved 17.905 GB
- dtype/device：torch.bfloat16 / cuda:0；gradient checkpointing=True
- 视觉塔：`base_model.model.model.visual`，576,388,336 参数，requires_grad_true=0
- LoRA：504 个模块名、504 个参数张量，全部在 `language_model`，视觉塔 0 个；可训练参数 87,293,952（0.9859%）

## 数据契约（模型加载前已通过）

| 切片 | tokens | 图 | 监督 tokens | 目标 | 证据 |
|---|---:|---:|---:|---|---|
| `mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95` | 26163 | 6 | 502 | span [25660, 26162]，未截断 | 3 轮 / ['probe', 'trufor', 'pim'] |
| `autosplice__60430__1__q95__call_pim` | 13060 | 4 | 150 | span [12909, 13059]，含 `<call_pim>` | 1 轮 / ['trufor']，PIM 输入=False |

## 失败点

- 已完成优化步：**0 / 4**；没有任何参数更新。
- 阶段：`step_1_forward_backward`（traceback：`loss.backward()` 内的 checkpoint 重算 MLP 层）
- 失败时 allocated **32.172 GB**，reserved **33.175 GB**；峰值 allocated **33.029 GB**，峰值 reserved **33.385 GB**。
- OOM 原文：尝试分配 1.20 GiB，GPU 总容量 31.48 GiB，剩余 267.69 MiB；进程占用 31.21 GiB，其中 PyTorch 分配 30.76 GiB。
- 说明：`stage` 字段由运行时的旧版脚本写成 `model_load`，已按 traceback 更正；原始值见 `stage_original`。

## 结论

当前配置（rank=32、all-target、AdamW、26,163 tokens）在 31.48 GiB 卡上第 1 步反向即 OOM，无法完成 4 步预检；未启动整批训练，未重跑 60 图。等待用户决定是否调整（例如缩小 target 集合/降低 rank/缩短序列/换卡），本轮不自行修改。
