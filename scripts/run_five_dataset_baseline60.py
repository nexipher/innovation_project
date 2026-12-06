#!/usr/bin/env python3
"""Run the fixed-runtime 60-image fast/deep five-dataset baseline.

Two batches of 30 images; each batch is run through fast and deep separately.
The same PROBE/TruFor/PIM cache is prefetched once for all 60 images, so tool
time is not charged differently to the two modes.  Labels, masks and pair IDs
stay offline; each session sees one image at a time.
"""

from __future__ import annotations

import argparse
import gc
import json
import os
import statistics
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "sft_data/five_dataset_baseline60_20261206"
CACHE = OUT / "cache"
DATASETS = ("GenImage", "MNW", "AutoSplice", "Columbia", "EditBench")


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def rel(path: Path) -> str:
    return str(path.resolve().relative_to(ROOT))


def _env():
    if os.environ.get("FORENSIC_ALLOW_GPU") != "1":
        raise SystemExit("GPU 未授权：设置 FORENSIC_ALLOW_GPU=1")
    os.environ.setdefault(
        "PROBE_WEIGHTS",
        "/root/autodl-tmp/third_party/probe/DINOv2_best_model_step_34999.pth")
    os.environ.setdefault("TRUFOR_HOME", "/root/autodl-tmp/third_party/TruFor")
    os.environ.setdefault("TRUFOR_PYTHON", "/root/miniconda3/bin/python")
    os.environ.setdefault("NO_ALBUMENTATIONS_UPDATE", "1")
    os.environ.setdefault(
        "PIM_WEIGHTS", "/root/autodl-tmp/third_party/pim/weights/ckpt.pth")
    os.environ.setdefault("PIM_HOME", "/root/autodl-tmp/third_party/pim/repo")
    os.environ.setdefault(
        "PIM_VENV_SITE",
        "/root/autodl-tmp/third_party/pim/venv/lib/python3.12/site-packages")
    CACHE.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
    os.environ["TRUFOR_RESULTS"] = str(CACHE / "trufor_raw")
    os.environ["PIM_RESULTS"] = str(CACHE / "pim_raw")


def _samples(batch: str):
    payload = load(OUT / "samples_60.json")
    samples = payload["samples"]
    if batch == "all":
        chosen = samples
    else:
        chosen = [s for s in samples if str(s["batch"]) == batch]
    expected = 60 if batch == "all" else 30
    if len(chosen) != expected:
        raise SystemExit(f"batch {batch}: expected {expected}, got {len(chosen)}")
    counts = {}
    for sample in chosen:
        counts[sample["dataset"]] = counts.get(sample["dataset"], 0) + 1
    wanted = {name: (12 if batch == "all" else 6) for name in DATASETS}
    if counts != wanted:
        raise SystemExit(f"batch {batch}: unexpected dataset counts {counts}")
    return chosen


def _tool_name(token: dict) -> str | None:
    raw = str(token.get("call_id") or token.get("source") or "")
    if raw.startswith("probe"):
        return "probe"
    if raw.startswith("trufor"):
        return "trufor"
    if raw.startswith("pim"):
        return "pim"
    return raw or None


def _scores(trace: dict) -> dict:
    scores = {}
    for token in trace.get("evidence_chain") or []:
        name = _tool_name(token)
        value = token.get("raw_metric")
        if name and isinstance(value, (int, float)):
            scores[name] = value
    return scores


def _order(trace: dict) -> list[str]:
    return [_tool_name(token) for token in (trace.get("evidence_chain") or [])
            if _tool_name(token)]


def prefetch(samples: list[dict]) -> None:
    _env()
    scores = {}
    images = {}
    from utils.image_utils import ImageUtils

    for sample in samples:
        images[sample["sample_id"]] = ImageUtils.load_image(
            str(ROOT / sample["path"]))

    import torch

    from experts.probe_dino import ProbeDinoExpert

    probe = ProbeDinoExpert(device="cuda")
    reason = probe.unavailable_reason()
    if reason:
        raise SystemExit(f"PROBE unavailable: {reason}")
    for sample in samples:
        result = probe.analyze(images[sample["sample_id"]])
        scores.setdefault(sample["sample_id"], {})["probe_score"] = round(
            float(result.raw_metric), 6)
    del probe
    torch.cuda.empty_cache()

    from experts.trufor import TruForExpert

    trufor = TruForExpert(device="cuda", cache=True,
                          results_dir=str(CACHE / "trufor_raw"))
    reason = trufor.unavailable_reason()
    if reason:
        raise SystemExit(f"TruFor unavailable: {reason}")
    trufor_results = trufor.analyze_many(images, progress=True)
    for sample in samples:
        sid = sample["sample_id"]
        scores[sid]["trufor_score"] = round(
            float(trufor_results[sid].raw_metric), 6)
    del trufor
    torch.cuda.empty_cache()

    from experts.pim import PIMExpert

    pim = PIMExpert(device="cuda", cache=True,
                    results_dir=str(CACHE / "pim_raw"))
    reason = pim.unavailable_reason()
    if reason:
        raise SystemExit(f"PIM unavailable: {reason}")
    for index, sample in enumerate(samples, 1):
        sid = sample["sample_id"]
        result = pim.analyze(images[sid])
        value = result.raw_metric
        scores[sid]["pim_score"] = (
            round(float(value), 6) if isinstance(value, (int, float)) else None)
        shown = (f"{scores[sid]['pim_score']:.4f}"
                 if scores[sid]["pim_score"] is not None else "unavailable")
        print(f"[prefetch {index}/{len(samples)}] {sid} "
              f"pim={shown}", flush=True)
    del pim
    torch.cuda.empty_cache()

    (OUT / "prefetch_scores.json").write_text(
        json.dumps(scores, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print(f"prefetch done: {OUT / 'prefetch_scores.json'}", flush=True)


def _build(mode: str):
    from main import build_pipeline

    common = dict(
        mllm_type="qwen", greedy=True, inference_mode="non-thinking",
        local_files_only=True, tools=("probe", "trufor", "pim"),
        first_look=False, fast_first_look=False, fast_real_guard=False)
    if mode == "fast":
        return build_pipeline(request_mode="fast", last_check=False, **common)
    if mode == "deep":
        return build_pipeline(request_mode="deep", last_check=True,
                              candidate_exclusion=True, **common)
    raise ValueError(mode)


def _record(sample: dict, mode: str, result: dict, elapsed: float,
            trace_path: Path, scores: dict) -> dict:
    verdict = result.get("final_verdict") or {}
    trace = load(trace_path)
    order = _order(trace)
    return {
        **{key: sample.get(key) for key in (
            "sample_id", "dataset", "group", "class", "variant", "pair_id",
            "source_id", "label", "whole_image_generation",
            "local_manipulation", "path", "mask_path", "mask_fraction",
            "note", "batch")},
        "record_schema": "five_dataset_baseline60/1",
        "request_mode": mode,
        "verdict": verdict.get("verdict"),
        "whole_image_generation": verdict.get("whole_image_generation"),
        "local_manipulation": verdict.get("local_manipulation"),
        "certainty": verdict.get("certainty"),
        "report": verdict.get("report"),
        "synthesis": verdict.get("synthesis"),
        "expert_calls": result.get("expert_call_count"),
        "model_turns": result.get("model_turn_count"),
        "first_tool": order[0] if order else None,
        "executed_order": order,
        "followup_calls": order[1:],
        "halting_reason": result.get("halting_reason"),
        "probe_score": scores.get("probe_score"),
        "trufor_score": scores.get("trufor_score"),
        "pim_score": scores.get("pim_score"),
        "elapsed_s": round(elapsed, 2),
        "trace_path": rel(trace_path),
    }


def run_mode(batch: str, mode: str, resume: bool = True) -> None:
    _env()
    samples = _samples(batch)
    out = OUT / f"batch{batch}" / mode
    out.mkdir(parents=True, exist_ok=True)
    traces = out / "traces"
    traces.mkdir(exist_ok=True)
    scores = load(OUT / "prefetch_scores.json")
    done = set()
    records = []
    jsonl = out / "records.jsonl"
    if resume and jsonl.exists():
        for line in jsonl.read_text(encoding="utf-8").splitlines():
            if line.strip():
                record = json.loads(line)
                records.append(record)
                done.add(record["sample_id"])
    remaining = [s for s in samples if s["sample_id"] not in done]
    if not remaining:
        _write_records(out, records, batch, mode, samples)
        print(f"{mode} batch{batch}: already complete", flush=True)
        return
    if (out / "failures.json").exists() and not (out / "failures_initial.json").exists():
        (out / "failures_initial.json").write_bytes(
            (out / "failures.json").read_bytes())
    fsm = _build(mode)
    failures = []
    started_at = datetime.now().isoformat(timespec="seconds")
    for index, sample in enumerate(remaining, 1):
        sid = sample["sample_id"]
        logger = __import__("utils.logger", fromlist=["SessionLogger"]).SessionLogger(
            sft_dir=str(traces))
        fsm._logger = logger
        t0 = time.perf_counter()
        try:
            result = fsm.run(str(ROOT / sample["path"]),
                             ground_truth=sample["label"])
            elapsed = time.perf_counter() - t0
            trace_path = Path(result["sft_data_path"]).resolve()
            record = _record(sample, mode, result, elapsed, trace_path,
                             scores.get(sid, {}))
            records.append(record)
            with jsonl.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
                handle.flush()
            print(f"[{mode} b{batch} {len(done) + index}/{len(samples)}] "
                  f"{sid} {record['verdict']} calls={record['executed_order']} "
                  f"{record['elapsed_s']:.1f}s", flush=True)
        except Exception as exc:  # noqa: BLE001
            elapsed = time.perf_counter() - t0
            import torch
            gc.collect()
            torch.cuda.empty_cache()
            failure = {
                "sample_id": sid, "mode": mode, "batch": batch,
                "elapsed_s": round(elapsed, 2), "error": repr(exc),
                "traceback": traceback.format_exc(),
            }
            failures.append(failure)
            (out / "failures.json").write_text(
                json.dumps(failures, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8")
            print(f"[{mode} b{batch}] FAILED {sid}: {exc!r}", flush=True)
            raise SystemExit(1)
        else:
            del result
            import torch
            gc.collect()
            torch.cuda.empty_cache()
    _write_records(out, records, batch, mode, samples)
    (out / "failures.json").write_text("[]\n", encoding="utf-8")

    summary = _summary(records)
    (out / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    meta = {
        "schema": "five_dataset_baseline60/1",
        "batch": batch, "mode": mode,
        "started_at": started_at,
        "finished_at": datetime.now().isoformat(timespec="seconds"),
        "n": len(records), "failed": 0,
        "model": "Qwen3-VL-8B-Instruct",
        "model_revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
        "tools": ["probe", "trufor", "pim"],
        "first_look": False,
        "last_check": mode == "deep",
        "candidate_exclusion": mode == "deep",
        "fast_real_guard": False,
        "cache": str(CACHE),
    }
    (out / "run_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"done: {out} ({len(records)} records)", flush=True)


def _write_records(out: Path, records: list[dict], batch: str, mode: str,
                   samples: list[dict]) -> None:
    order = {s["sample_id"]: i for i, s in enumerate(samples)}
    records = sorted(records, key=lambda r: order.get(r["sample_id"], 10**9))
    (out / "records.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")


def _summary(records: list[dict]) -> dict:
    rows = []
    for record in records:
        correct = record["verdict"] == record["label"]
        row = {
            "sample_id": record["sample_id"], "dataset": record["dataset"],
            "class": record["class"], "label": record["label"],
            "verdict": record["verdict"], "correct": correct,
            "abstain": record["verdict"] == "Uncertain",
            "expert_calls": record["expert_calls"],
            "elapsed_s": record["elapsed_s"],
            "one_call_correct": (record["expert_calls"] == 1 and correct),
        }
        rows.append(row)
    return {
        "n": len(rows),
        "correct": sum(r["correct"] for r in rows),
        "abstain": sum(r["abstain"] for r in rows),
        "one_call_correct": sum(r["one_call_correct"] for r in rows),
        "calls_total": sum(int(r["expert_calls"] or 0) for r in rows),
        "calls_mean": round(statistics.mean(
            [int(r["expert_calls"] or 0) for r in rows]), 3) if rows else 0,
        "elapsed_s_total": round(sum(r["elapsed_s"] for r in rows), 1),
        "elapsed_s_mean": round(statistics.mean(
            [r["elapsed_s"] for r in rows]), 2) if rows else 0,
        "per_dataset": {
            dataset: {
                "n": len(group),
                "correct": sum(r["correct"] for r in group),
                "abstain": sum(r["abstain"] for r in group),
                "one_call_correct": sum(r["one_call_correct"] for r in group),
                "calls_total": sum(int(r["expert_calls"] or 0) for r in group),
                "elapsed_s_total": round(sum(r["elapsed_s"] for r in group), 1),
            }
            for dataset in DATASETS
            if (group := [r for r in rows if r["dataset"] == dataset])
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("prefetch", "run"))
    parser.add_argument("--batch", default="1", choices=("1", "2", "all"))
    parser.add_argument("--mode", choices=("fast", "deep"))
    parser.add_argument("--no-resume", action="store_true")
    args = parser.parse_args()
    samples = _samples(args.batch)
    if args.command == "prefetch":
        prefetch(samples)
    else:
        if not args.mode:
            raise SystemExit("--mode is required for run")
        run_mode(args.batch, args.mode, resume=not args.no_resume)
    return 0


if __name__ == "__main__":
    sys.exit(main())
