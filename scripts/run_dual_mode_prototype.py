"""Small fast/deep prototype and the 43686 format regression.

Suites:
  prototype   base Qwen: 8 fast sessions (2 single-PROBE, 2 single-TruFor,
              2 ambiguous/second-call, plus 2 fast legs of same-image pairs)
              and 2 deep sessions on the same two generated images.
  regression  LoRA adapter, deep mode, AutoSplice 43686 (the 2026-11-30
              certainty/coverage format-conflict case).

The controller still owns tool execution, duplicate checks, budgets and
evidence recording.  Only the request mode and prompt/schema differ.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))

from main import build_pipeline  # noqa: E402
from utils.logger import SessionLogger  # noqa: E402

OUT = ROOT / "sft_data/dual_mode_20261130"

PROTOTYPE = [
    # category, sample_id, path, ground truth, mode
    ("single_probe", "genimage__ADM__422_adm_85__q95",
     "dataset/GenImage_q95/ADM/422_adm_85.jpg", "Fake", "fast"),
    ("single_probe", "genimage__BigGAN__258_biggan_00143__q95",
     "dataset/GenImage_q95/BigGAN/258_biggan_00143.jpg", "Fake", "fast"),
    ("single_trufor", "autosplice__43680__1__q95",
     "dataset/AutoSplice_q95/Forged_JPEG100/43680_1.jpg", "Fake", "fast"),
    ("single_trufor", "autosplice__42724__0__q95",
     "dataset/AutoSplice_q95/Forged_JPEG100/42724_0.jpg", "Fake", "fast"),
    ("ambiguous_second_call", "autosplice__45359__2__q95",
     "dataset/AutoSplice_q95/Forged_JPEG100/45359_2.jpg", "Fake", "fast"),
    ("ambiguous_second_call", "autosplice__50536__0__q95",
     "dataset/AutoSplice_q95/Forged_JPEG100/50536_0.jpg", "Fake", "fast"),
    ("same_image_fast", "genimage__ADM__422_adm_85__q95",
     "dataset/GenImage_q95/ADM/422_adm_85.jpg", "Fake", "fast"),
    ("same_image_fast", "genimage__BigGAN__258_biggan_00143__q95",
     "dataset/GenImage_q95/BigGAN/258_biggan_00143.jpg", "Fake", "fast"),
    ("same_image_deep", "genimage__ADM__422_adm_85__q95",
     "dataset/GenImage_q95/ADM/422_adm_85.jpg", "Fake", "deep"),
    ("same_image_deep", "genimage__BigGAN__258_biggan_00143__q95",
     "dataset/GenImage_q95/BigGAN/258_biggan_00143.jpg", "Fake", "deep"),
]

FAST_FOLLOWUP = [
    ("single_trufor", "autosplice__41178__2__q95",
     "dataset/AutoSplice_q95/Forged_JPEG100/41178_2.jpg", "Fake", "fast"),
    ("single_trufor", "autosplice__41859__0__q95",
     "dataset/AutoSplice_q95/Forged_JPEG100/41859_0.jpg", "Fake", "fast"),
    ("ambiguous_second_call", "autosplice__43680__1__q95",
     "dataset/AutoSplice_q95/Forged_JPEG100/43680_1.jpg", "Fake", "fast"),
    ("ambiguous_second_call", "autosplice__45359__2__q95",
     "dataset/AutoSplice_q95/Forged_JPEG100/45359_2.jpg", "Fake", "fast"),
]

FAST_LOCAL_PROBE = [
    ("single_trufor_probe", "autosplice__43821__1__q95",
     "dataset/AutoSplice_q95/Forged_JPEG100/43821_1.jpg", "Fake", "fast"),
    ("single_trufor_probe", "autosplice__48925__0__q95",
     "dataset/AutoSplice_q95/Forged_JPEG100/48925_0.jpg", "Fake", "fast"),
    ("single_trufor_probe", "autosplice__62791__0__q95",
     "dataset/AutoSplice_q95/Forged_JPEG100/62791_0.jpg", "Fake", "fast"),
    ("single_trufor_probe", "autosplice__63103__1__q95",
     "dataset/AutoSplice_q95/Forged_JPEG100/63103_1.jpg", "Fake", "fast"),
    ("single_trufor_probe", "autosplice__42724__0__q95",
     "dataset/AutoSplice_q95/Forged_JPEG100/42724_0.jpg", "Fake", "fast"),
    ("single_trufor_probe", "autosplice__52626__1__q95",
     "dataset/AutoSplice_q95/Forged_JPEG100/52626_1.jpg", "Fake", "fast"),
]

FAST_LOCAL_FIRST = [
    ("single_trufor", "autosplice__41178__2__q95",
     "dataset/AutoSplice_q95/Forged_JPEG100/41178_2.jpg", "Fake", "fast"),
    ("single_trufor", "autosplice__41859__0__q95",
     "dataset/AutoSplice_q95/Forged_JPEG100/41859_0.jpg", "Fake", "fast"),
    ("ambiguous_second_call", "autosplice__43680__1__q95",
     "dataset/AutoSplice_q95/Forged_JPEG100/43680_1.jpg", "Fake", "fast"),
    ("ambiguous_second_call", "autosplice__42724__0__q95",
     "dataset/AutoSplice_q95/Forged_JPEG100/42724_0.jpg", "Fake", "fast"),
]

FAST_AMBIGUOUS_PROBE = [
    ("ambiguous_second_call", "autosplice__45359__2__q95",
     "dataset/AutoSplice_q95/Forged_JPEG100/45359_2.jpg", "Fake", "fast"),
    ("ambiguous_second_call", "autosplice__48730__2__q95",
     "dataset/AutoSplice_q95/Forged_JPEG100/48730_2.jpg", "Fake", "fast"),
    ("ambiguous_second_call", "autosplice__50536__0__q95",
     "dataset/AutoSplice_q95/Forged_JPEG100/50536_0.jpg", "Fake", "fast"),
    ("ambiguous_second_call", "autosplice__50803__1__q95",
     "dataset/AutoSplice_q95/Forged_JPEG100/50803_1.jpg", "Fake", "fast"),
    ("ambiguous_second_call", "autosplice__52813__2__q95",
     "dataset/AutoSplice_q95/Forged_JPEG100/52813_2.jpg", "Fake", "fast"),
    ("ambiguous_second_call", "autosplice__59894__2__q95",
     "dataset/AutoSplice_q95/Forged_JPEG100/59894_2.jpg", "Fake", "fast"),
]

REGRESSION = [
    ("regression_43686", "autosplice__43686__1__q95",
     "dataset/AutoSplice_q95/Forged_JPEG100/43686_1.jpg", "Fake", "deep"),
]


def _trace_summary(trace_path: Path) -> dict:
    trace = json.loads(trace_path.read_text(encoding="utf-8"))
    calls = (trace.get("metadata") or {}).get("model_calls") or []
    valid = [entry for entry in calls if entry.get("valid")]
    invalid = [entry for entry in calls if not entry.get("valid")]
    final_attempt = calls[-1] if calls else {}
    return {
        "format_attempts": len(calls),
        "format_invalid_attempts": len(invalid),
        "format_valid_final_attempt": bool(final_attempt.get("valid")),
        "format_errors": [entry.get("format_error") for entry in invalid],
        "call_sequence": [
            (entry.get("raw_output") or "").count("<call_")
            for entry in valid
        ],
        "metadata_request_mode": (trace.get("metadata") or {}).get("request_mode"),
    }


def _record(sample, result: dict, elapsed: float, mode: str) -> dict:
    trace_path = Path(result["sft_data_path"]).resolve()
    verdict = result["final_verdict"]
    record = {
        "sample_id": sample[1],
        "category": sample[0],
        "path": sample[2],
        "ground_truth": sample[3],
        "request_mode": mode,
        "verdict": verdict.get("verdict"),
        "verdict_status": verdict.get("verdict_status"),
        "whole_image_generation": verdict.get("whole_image_generation"),
        "local_manipulation": verdict.get("local_manipulation"),
        "synthesis": verdict.get("synthesis"),
        "report": verdict.get("report"),
        "certainty": verdict.get("certainty"),
        "expert_calls": result["expert_call_count"],
        "model_turns": result["model_turn_count"],
        "skipped_duplicate_calls": result["skipped_duplicate_calls"],
        "halting_reason": result["halting_reason"],
        "weighted_cost": result["weighted_cost"],
        "elapsed_s": round(elapsed, 2),
        "trace_path": str(trace_path.relative_to(ROOT)),
        **_trace_summary(trace_path),
    }
    if mode == "deep":
        record["coverage_check"] = verdict.get("coverage_check")
        record["synthesis_check"] = verdict.get("synthesis_check")
    return record


def _run_suite(tag: str, samples, adapter: str | None) -> dict:
    out = OUT / tag
    if out.exists():
        raise SystemExit(f"{out} exists; move it aside for a clean comparison")
    out.mkdir(parents=True)
    by_mode = {}
    for sample in samples:
        by_mode.setdefault(sample[4], []).append(sample)
    records = []
    started = time.time()
    for mode, mode_samples in by_mode.items():
        fsm = build_pipeline(
            "qwen", greedy=True, inference_mode="non-thinking",
            local_files_only=True, tools=("probe", "trufor"),
            request_mode=mode, adapter_path=adapter)
        for sample in mode_samples:
            logger = SessionLogger(sft_dir=str(out / "traces"))
            fsm._logger = logger
            t0 = time.perf_counter()
            result = fsm.run(str(ROOT / sample[2]), ground_truth=sample[3])
            elapsed = time.perf_counter() - t0
            record = _record(sample, result, elapsed, mode)
            records.append(record)
            print(f"[{tag} {mode} {len(records)}/{len(samples)}] "
                  f"{sample[1]} verdict={record['verdict']} "
                  f"calls={record['expert_calls']} turns={record['model_turns']} "
                  f"halt={record['halting_reason']} {elapsed:.1f}s", flush=True)
    (out / "records.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    summary = {
        "tag": tag,
        "samples": len(records),
        "elapsed_s": round(time.time() - started, 1),
        "adapter": adapter,
        "by_mode": {
            mode: sum(1 for record in records if record["request_mode"] == mode)
            for mode in ("fast", "deep") if any(
                record["request_mode"] == mode for record in records)
        },
        "records": records,
    }
    (out / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", choices=("prototype", "fast_followup",
                                            "fast_local_probe", "fast_local_first",
                                            "fast_ambiguous_probe", "regression"),
                        required=True)
    parser.add_argument("--adapter", default=None)
    args = parser.parse_args()
    if os.environ.get("FORENSIC_ALLOW_GPU") != "1":
        raise SystemExit("GPU 未授权：设置 FORENSIC_ALLOW_GPU=1")
    os.environ.setdefault(
        "PROBE_WEIGHTS",
        "/root/autodl-tmp/third_party/probe/DINOv2_best_model_step_34999.pth")
    os.environ.setdefault("TRUFOR_HOME", "/root/autodl-tmp/third_party/TruFor")
    os.environ.setdefault("TRUFOR_PYTHON", "/root/miniconda3/bin/python")
    samples = (PROTOTYPE if args.suite == "prototype"
               else FAST_FOLLOWUP if args.suite == "fast_followup"
               else FAST_LOCAL_PROBE if args.suite == "fast_local_probe"
               else FAST_LOCAL_FIRST if args.suite == "fast_local_first"
               else FAST_AMBIGUOUS_PROBE if args.suite == "fast_ambiguous_probe"
               else REGRESSION)
    tag = f"{args.suite}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    summary = _run_suite(tag, samples, args.adapter)
    print(json.dumps({k: summary[k] for k in ("tag", "samples", "elapsed_s", "by_mode")},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
