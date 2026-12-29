#!/usr/bin/env python3
"""§14.202 preflight: verify FlashAttention-2 is actually active for the official
FakeVLM LlavaForConditionalGeneration configuration in the isolated env.
Loads the real local model BF16 + FlashAttention2, runs a synthetic-gray
forward with a wrapper counting transformers' FlashAttention forward calls,
and records effective attention implementation / package / memory evidence.
No formal benchmark sample is used or written here."""
from __future__ import annotations
import json, os, subprocess, sys, time, traceback
from pathlib import Path
os.environ.setdefault("HF_HUB_OFFLINE", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import torch
from PIL import Image
import i_fakevlm_14202_common as I
import run_i_fakevlm_14202 as R


def main():
    I.ensure_dirs()
    out = {"schema": "benchmark2000_i_fa2_verify_14202/1", "started_at": I.ts(), "ok": False,
           "errors": [], "preflight_only_synthetic_gray": True}
    try:
        gpu_used = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.used,memory.total,name", "--format=csv,noheader,nounits"],
            text=True, timeout=15).strip().splitlines()[0]
        out["gpu_before"] = gpu_used
        parts = [x.strip() for x in gpu_used.split(",")]
        if float(parts[0]) > 1000:
            out["errors"].append(f"GPU memory already used {parts[0]} MB before preflight")
        import flash_attn
        out["flash_attn_version"] = getattr(flash_attn, "__version__", None)
        out["flash_attn_file"] = flash_attn.__file__
        import transformers
        out["transformers_version"] = transformers.__version__
        out["torch_version"] = torch.__version__
        out["torch_cuda"] = torch.version.cuda
        processor, cfg = R.setup_processor_and_config()
        out["processor_check"] = {
            "patch_size": int(processor.patch_size),
            "vision_feature_select_strategy": processor.vision_feature_select_strategy,
            "num_additional_image_tokens": int(processor.num_additional_image_tokens),
            "image_token_index": int(cfg.image_token_index),
            "image_seq_length": int(cfg.image_seq_length),
            "padding_side": processor.tokenizer.padding_side,
            "pad_token_id": int(processor.tokenizer.pad_token_id),
            "eos_token_id": int(processor.tokenizer.eos_token_id),
            "bos_token_id": int(processor.tokenizer.bos_token_id),
        }
        t0 = time.perf_counter()
        model, loading_info, load_meta = R.load_official_model()
        out["model_load_seconds"] = round(time.perf_counter() - t0, 3)
        out["attn_implementation_config"] = getattr(model.config, "_attn_implementation", None)
        inner = getattr(model, "model", None) or model
        out["language_model_attn_implementation"] = getattr(
            getattr(getattr(inner, "language_model", None), "config", None), "_attn_implementation", None)
        try:
            lm = inner.language_model
            out["first_language_layer_self_attn_class"] = getattr(getattr(lm, "model", lm), "layers")[0].self_attn.__class__.__name__
            vt = inner.vision_tower
            vt_inner = getattr(vt, "vision_model", vt)
            out["vision_attention_class"] = vt_inner.encoder.layers[0].self_attn.__class__.__name__
        except Exception as exc:  # noqa: BLE001
            out["class_inspect_note"] = f"{type(exc).__name__}: {exc}"
        out["first_param_dtype"] = str(next(model.parameters()).dtype)
        out["first_param_device"] = str(next(model.parameters()).device)
        if out["attn_implementation_config"] != "flash_attention_2":
            out["errors"].append(f"model.config._attn_implementation={out['attn_implementation_config']!r}")
        if out["first_param_dtype"] != "torch.bfloat16":
            out["errors"].append(f"dtype={out['first_param_dtype']}")
        # synthetic gray forward with FA2 call counter
        img = Image.new("RGB", (360, 240), "gray")
        x = processor(text=I.OFFICIAL_QUESTION, images=img, return_tensors="pt",
                      padding="max_length", max_length=1024, truncation=True)
        # preflight processor output already has batch dim=1; keep shapes [1,1024]/[1,3,336,336]
        x["input_ids"] = x["input_ids"].to("cuda")
        x["attention_mask"] = x["attention_mask"].to("cuda")
        x["pixel_values"] = x["pixel_values"].to("cuda")
        out["synthetic_input"] = {
            "input_ids_shape": list(x["input_ids"].shape),
            "pixel_values_shape": list(x["pixel_values"].shape),
            "pixel_values_dtype": str(x["pixel_values"].dtype),
            "image_tokens": int((x["input_ids"] == cfg.image_token_index).sum().item()),
            "nonpad_prompt_tokens": int(x["attention_mask"].sum().item()),
            "prompt_decode_skip_special": processor.decode(x["input_ids"].cpu(), skip_special_tokens=True),
        }
        import transformers.integrations.flash_attention as fa_mod
        orig_fa = fa_mod._flash_attention_forward
        counter = {"calls": 0, "kwargs_keys": []}
        def wrapped(*args, **kwargs):
            counter["calls"] += 1
            if not counter["kwargs_keys"]:
                counter["kwargs_keys"] = sorted(kwargs.keys())
            return orig_fa(*args, **kwargs)
        fa_mod._flash_attention_forward = wrapped
        torch.cuda.synchronize(); torch.cuda.reset_peak_memory_stats()
        t1 = time.perf_counter()
        try:
            with torch.no_grad():
                res = model(input_ids=x["input_ids"], attention_mask=x["attention_mask"],
                            pixel_values=x["pixel_values"], use_cache=False)
            forward_ok = True
            forward_err = None
        finally:
            fa_mod._flash_attention_forward = orig_fa
        torch.cuda.synchronize()
        forward_s = time.perf_counter() - t1
        out["forward"] = {
            "ok": forward_ok, "forward_s": round(forward_s, 4),
            "flash_attention_forward_calls": counter["calls"],
            "flash_attention_kwargs_keys": counter["kwargs_keys"],
            "logits_shape": list(res.logits.shape),
            "logits_finite": bool(torch.isfinite(res.logits).all().item()),
            "logits_dtype": str(res.logits.dtype),
            "peak_vram_alloc_gb": round(torch.cuda.max_memory_allocated() / (1024 ** 3), 3),
            "peak_vram_reserved_gb": round(torch.cuda.max_memory_reserved() / (1024 ** 3), 3),
        }
        if counter["calls"] <= 0:
            out["errors"].append("flash_attention_forward call count == 0; FA2 not actually invoked")
        if not out["forward"]["logits_finite"]:
            out["errors"].append("non-finite logits")
        out["ok"] = not out["errors"]
    except Exception as exc:  # noqa: BLE001
        out["errors"].append(f"{type(exc).__name__}: {exc}")
        out["traceback"] = traceback.format_exc()[:4000]
    finally:
        try:
            if "model" in locals():
                del model
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        except Exception:
            pass
    out["finished_at"] = I.ts()
    I.jwrite(I.CONFIG / "fakevlm_fa2_verify.json", out)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0 if out.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
