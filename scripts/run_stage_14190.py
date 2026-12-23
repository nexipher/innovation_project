#!/usr/bin/env python3
"""Run one §14.190 real-comparison batch with the frozen vLLM-D config.

Supports:
  A1_rem44 b1|b2  -> A1 d1d347cf worktree, remaining44 batch
  A2_rem44 b1|b2  -> current A2 branch, remaining44 batch
  B0_200 b1..b4   -> A0 main fbe1c65b worktree, original 200 batch
  B1_200 b1..b4   -> selected B1 worktree, original 200 batch
"""
from __future__ import annotations
import argparse, os, subprocess, sys
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
EXP = ROOT / "sft_data/prompt_unification_14190_20261224"
CACHE = "/root/autodl-tmp/innovation_project_baseline60/sft_data/five_dataset_baseline60_20261206/cache"
PROBE = str(ROOT / "sft_data/inference_acceleration_14165_20261221/expert_cache/probe_cache.json")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("A1_rem44", "A2_rem44", "B0_200", "B1_200"))
    ap.add_argument("batch", choices=("b1", "b2", "b3", "b4"))
    ap.add_argument("--b1-root", default="/root/autodl-tmp/innovation_project")
    args = ap.parse_args()
    bi = int(args.batch[1:])
    if args.stage == "A1_rem44":
        if bi > 2: raise SystemExit("A1_rem44 has b1/b2")
        root = Path("/root/autodl-tmp/innovation_project_a1_14190")
        manifest = EXP / f"manifests/samples_remaining44_batch{bi}.json"
        out = EXP / f"real_compare/A1_remaining44/batch{bi}"
        arm = f"A1_rem44_14190_b{bi}"
        expected = 22
    elif args.stage == "A2_rem44":
        if bi > 2: raise SystemExit("A2_rem44 has b1/b2")
        root = ROOT
        manifest = EXP / f"manifests/samples_remaining44_batch{bi}.json"
        out = EXP / f"real_compare/A2_remaining44/batch{bi}"
        arm = f"A2_rem44_14190_b{bi}"
        expected = 22
    elif args.stage == "B0_200":
        root = Path("/root/autodl-tmp/innovation_project_a0_14189")
        manifest = EXP / f"manifests/samples_200_abs_batch{bi}.json"
        out = EXP / f"real_compare/B0_200/batch{bi}"
        arm = f"B0_200_14190_b{bi}"
        expected = 50
    else:
        root = Path(args.b1_root)
        manifest = EXP / f"manifests/samples_200_abs_batch{bi}.json"
        out = EXP / f"real_compare/B1_200/batch{bi}"
        arm = f"B1_200_14190_b{bi}"
        expected = 50
    if (out / "records.json").exists():
        try:
            import json
            recs = json.loads((out / "records.json").read_text())
            if len(recs) == expected:
                print(f"skip existing complete {out} n={len(recs)}")
                return 0
        except Exception:
            pass
    cmd = [
        sys.executable, str(root / "scripts/run_vllm_14160.py"),
        "--samples", str(manifest), "--out", str(out),
        "--mode", "deep", "--runtime", "vllm_http", "--concurrency", "4",
        "--arm", arm, "--vllm-bin", "/root/autodl-tmp/vllm_env_14164/bin/vllm",
        "--batch-invariant", "--enable-prefix-caching",
        "--attention-backend", "FLASH_ATTN", "--max-num-seqs", "4",
        "--cache-dir", CACHE, "--probe-cache", PROBE, "--log-submit-events",
    ]
    outer = out.parent / f"{out.name}_outer.log"
    outer.parent.mkdir(parents=True, exist_ok=True)
    print("RUN", " ".join(cmd), flush=True)
    with open(outer, "w", encoding="utf-8") as f:
        rc = subprocess.call(cmd, cwd=str(root), stdout=f, stderr=subprocess.STDOUT)
    print(f"EXIT:{rc} log={outer}", flush=True)
    if rc != 0:
        return rc
    import json
    recs = json.loads((out / "records.json").read_text())
    print(f"done {out} records={len(recs)} expected={expected}")
    return 0 if len(recs) == expected else 2


if __name__ == "__main__":
    raise SystemExit(main())
