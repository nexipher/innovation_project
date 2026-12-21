#!/usr/bin/env python3
"""§14.164 in-process probe of vLLM 0.35 batch-invariant runtime setup.

Run with the isolated vllm_env_14164 interpreter, VLLM_BATCH_INVARIANT set
before start (or --mode on sets it before importing vllm).  This verifies the
actual runtime override state and deterministic matmul kernel behavior, not
just that an environment variable was requested.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "sft_data/inference_acceleration_14164_20261221/environment"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=("off", "on"), required=True)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    if args.mode == "on":
        os.environ["VLLM_BATCH_INVARIANT"] = "1"
    else:
        os.environ["VLLM_BATCH_INVARIANT"] = "0"

    import torch
    import vllm
    import importlib.metadata as md
    from vllm.platforms import current_platform
    from vllm.model_executor.determinism import batch_invariant as bi
    from vllm.model_executor.determinism import batch_invariant_configs as bic
    from vllm import envs

    cap = current_platform.get_device_capability()
    out = {
        "schema": "inference_accel_164_bi_runtime_probe/1",
        "mode": args.mode,
        "python": sys.version.split()[0],
        "vllm_version": md.version("vllm"),
        "torch_version": torch.__version__,
        "torch_cuda": torch.version.cuda,
        "transformers_version": md.version("transformers"),
        "cuda_available": bool(torch.cuda.is_available()),
        "device_capability": [cap.major, cap.minor] if cap else None,
        "env_before": {
            "VLLM_BATCH_INVARIANT": os.environ.get("VLLM_BATCH_INVARIANT"),
            "VLLM_USE_AOT_COMPILE": os.environ.get("VLLM_USE_AOT_COMPILE"),
            "VLLM_USE_BREAKABLE_CUDAGRAPH": os.environ.get("VLLM_USE_BREAKABLE_CUDAGRAPH"),
        },
        "envs_flag_before": bool(envs.VLLM_BATCH_INVARIANT),
        "batch_invariant_mode_before": bool(bi._batch_invariant_MODE),
    }
    if args.mode == "on":
        bi.init_batch_invariance()
    out.update({
        "envs_flag_after": bool(envs.VLLM_BATCH_INVARIANT),
        "batch_invariant_mode_after": bool(bi._batch_invariant_MODE),
        "env_after": {
            k: os.environ.get(k) for k in (
                "VLLM_BATCH_INVARIANT", "VLLM_ALLREDUCE_USE_SYMM_MEM",
                "CUBLAS_WORKSPACE_CONFIG", "VLLM_USE_AOT_COMPILE",
                "NCCL_LAUNCH_MODE", "NCCL_PROTO", "NCCL_ALGO",
                "NCCL_NTHREADS", "NCCL_SOCKET_NTHREADS")
        },
        "torch_flags": {
            "allow_bf16_reduced_precision_reduction": bool(
                torch.backends.cuda.matmul.allow_bf16_reduced_precision_reduction),
            "allow_fp16_reduced_precision_reduction": bool(
                torch.backends.cuda.matmul.allow_fp16_reduced_precision_reduction),
            "matmul_fp32_precision": getattr(
                torch.backends.cuda.matmul, "fp32_precision", None),
            "cudnn_conv_fp32_precision": getattr(
                torch.backends.cudnn.conv, "fp32_precision", None),
        },
    })
    fam = bic._get_tuned_matmul_arch_family(cap) if cap else None
    default_cfg = {"BLOCK_SIZE_M": 64, "BLOCK_SIZE_N": 64, "BLOCK_SIZE_K": 32,
                   "GROUP_SIZE_M": 8, "num_warps": 4, "num_stages": 2}
    shapes = {
        "qwen3vl8b_qkv_6144x4096_M1": (1, 6144, 4096),
        "qwen3vl8b_qkv_6144x4096_M217": (217, 6144, 4096),
        "qwen3vl8b_o_4096x4096_M1": (1, 4096, 4096),
        "qwen3vl8b_gateup_24576x4096_M1": (1, 24576, 4096),
        "qwen3vl8b_down_4096x12288_M1": (1, 4096, 12288),
        "qwen3vl8b_lmhead_151936x4096_M1": (1, 151936, 4096),
        "qwen3_1p7b_tuned_4096x2048_M1": (1, 4096, 2048),
        "qwen3_1p7b_tuned_151936x2048_M1": (1, 151936, 2048),
    }
    matmul_cfg = {}
    for name, (M, N, K) in shapes.items():
        try:
            cfg = bic._get_matmul_config(M, N, K, torch.bfloat16, default_cfg)
            matmul_cfg[name] = {"shape_MNK": [M, N, K], "config": cfg,
                                "is_default": cfg == default_cfg}
        except Exception as exc:  # noqa: BLE001
            matmul_cfg[name] = {"error": f"{type(exc).__name__}: {exc}"}
    out["tuned_matmul_arch_family"] = fam
    out["tuned_matmul_configs_for_device_keys"] = (
        [list(k) for k in sorted(bic._TUNED_MATMUL_CONFIGS_FOR_DEVICE.keys())]
        if bic._TUNED_MATMUL_CONFIGS_FOR_DEVICE else None)
    out["matmul_configs"] = matmul_cfg

    if torch.cuda.is_available():
        g = torch.Generator(device="cuda"); g.manual_seed(1234)
        # Real Qwen3-VL-8B-sized projection to compare single-row vs batched-row output.
        M, N, K = 1, 6144, 4096
        x = torch.randn((1, K), dtype=torch.bfloat16, device="cuda", generator=g)
        W = torch.randn((N, K), dtype=torch.bfloat16, device="cuda", generator=g) * 0.02
        batch = 37
        xb = torch.randn((batch, K), dtype=torch.bfloat16, device="cuda", generator=g)
        xb[0] = x[0]
        xb2 = torch.randn((4, K), dtype=torch.bfloat16, device="cuda", generator=g)
        xb2[2] = x[0]
        with torch.no_grad():
            y1 = torch.nn.functional.linear(x, W)
            yb = torch.nn.functional.linear(xb, W)
            yb2 = torch.nn.functional.linear(xb2, W)
            y_norm1 = torch.nn.functional.rms_norm(x, (K,), eps=1e-6)
            y_normb = torch.nn.functional.rms_norm(xb, (K,), eps=1e-6)
            y_normb2 = torch.nn.functional.rms_norm(xb2, (K,), eps=1e-6)
            # repeated same single-request run determinism
            y1_again = torch.nn.functional.linear(x, W)
        out["kernel_probe"] = {
            "shape_M_N_K": [M, N, K],
            "linear_M1_vs_batch37_row0_equal": bool(torch.equal(y1[0], yb[0])),
            "linear_M1_vs_batch4_row2_equal": bool(torch.equal(y1[0], yb2[2])),
            "linear_max_abs_diff_batch37": float(
                (y1[0].float() - yb[0].float()).abs().max().item()),
            "linear_max_abs_diff_batch4": float(
                (y1[0].float() - yb2[2].float()).abs().max().item()),
            "linear_repeat_equal": bool(torch.equal(y1, y1_again)),
            "rmsnorm_M1_vs_batch37_equal": bool(torch.equal(y_norm1[0], y_normb[0])),
            "rmsnorm_M1_vs_batch4_equal": bool(torch.equal(y_norm1[0], y_normb2[2])),
            "rmsnorm_max_abs_diff_batch37": float(
                (y_norm1[0].float() - y_normb[0].float()).abs().max().item()),
        }
    out_path = args.out or (OUT / f"bi_runtime_probe_{args.mode}.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                         encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
