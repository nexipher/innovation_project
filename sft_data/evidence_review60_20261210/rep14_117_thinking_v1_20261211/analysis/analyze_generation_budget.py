#!/usr/bin/env python3
"""Per-call generation budget statistics for a Thinking eval directory."""
import argparse
import csv
import json
import statistics
from pathlib import Path


def records(path: Path):
    if (path / "records.json").exists():
        return json.load(open(path / "records.json"))
    return [json.loads(line) for line in open(path / "records.jsonl")]


def pct(values, q):
    if not values:
        return None
    values = sorted(values)
    index = min(len(values) - 1, max(0, int(round((len(values) - 1) * q))))
    return values[index]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run_dir")
    parser.add_argument("--out", default=None)
    parser.add_argument("--max-new-tokens", type=int, default=None)
    args = parser.parse_args()
    run = Path(args.run_dir)
    out = Path(args.out) if args.out else run / "analysis"
    out.mkdir(parents=True, exist_ok=True)
    calls = []
    samples = []
    for record in records(run):
        trace_path = Path(record["trace_path"])
        if not trace_path.exists():
            trace_path = run / "traces" / trace_path.name
        trace = json.load(open(trace_path))
        model_calls = (trace.get("metadata") or {}).get("model_calls") or []
        sample_calls = []
        for call in model_calls:
            stats = call.get("generation_stats") or {}
            row = {
                "sample_id": record["sample_id"],
                "turn": call.get("turn"),
                "attempt": call.get("attempt"),
                "valid": call.get("valid"),
                "prompt_tokens": stats.get("prompt_tokens"),
                "generated_tokens": stats.get("generated_tokens"),
                "thinking_chars": stats.get("thinking_chars"),
                "final_chars": stats.get("final_chars"),
                "truncated": stats.get("truncated"),
                "thinking_truncated": stats.get("thinking_truncated"),
                "thinking_unclosed": stats.get("thinking_unclosed"),
                "timed_out": stats.get("timed_out"),
                "repetition_suspected": (stats.get("repetition") or {}).get(
                    "suspected"),
                "hit_max_new_tokens": stats.get("hit_max_new_tokens"),
                "peak_vram_gb": stats.get("peak_vram_gb"),
                "last_token": stats.get("last_token"),
            }
            calls.append(row)
            sample_calls.append(row)
        samples.append({
            "sample_id": record["sample_id"],
            "verdict": record.get("verdict"),
            "local": record.get("local_manipulation"),
            "calls": len(sample_calls),
            "generated_tokens": sum(
                int(r.get("generated_tokens") or 0) for r in sample_calls),
            "thinking_chars": sum(
                int(r.get("thinking_chars") or 0) for r in sample_calls),
            "final_chars": sum(
                int(r.get("final_chars") or 0) for r in sample_calls),
            "truncated_calls": sum(bool(r.get("truncated"))
                                   for r in sample_calls),
            "thinking_truncated_calls": sum(
                bool(r.get("thinking_truncated")) for r in sample_calls),
            "repetition_suspected_calls": sum(
                bool(r.get("repetition_suspected")) for r in sample_calls),
            "format_retries": sum(int(r.get("attempt") or 0) > 0
                                  for r in sample_calls),
            "elapsed_s": record.get("elapsed_s"),
            "peak_vram_gb": record.get("peak_vram_gb"),
        })
    generated = [int(r["generated_tokens"]) for r in calls
                 if r.get("generated_tokens") is not None]
    peak = [float(r["peak_vram_gb"]) for r in calls
            if r.get("peak_vram_gb") is not None]
    affected = sum(s["truncated_calls"] > 0 for s in samples)
    summary = {
        "run_dir": str(run),
        "max_new_tokens": args.max_new_tokens,
        "samples": len(samples),
        "calls": len(calls),
        "generated_tokens": {
            "sum": sum(generated),
            "mean": round(statistics.mean(generated), 1) if generated else None,
            "p50": pct(generated, 0.50),
            "p90": pct(generated, 0.90),
            "p95": pct(generated, 0.95),
            "max": max(generated) if generated else None,
            "min": min(generated) if generated else None,
        },
        "calls_over_8192": sum(value > 8192 for value in generated),
        "calls_over_16384": sum(value > 16384 for value in generated),
        "calls_at_8192": sum(value == 8192 for value in generated),
        "calls_at_16384": sum(value == 16384 for value in generated),
        "samples_over_8192": sum(
            any((r.get("generated_tokens") or 0) > 8192
                for r in calls if r["sample_id"] == sample["sample_id"])
            for sample in samples),
        "samples_over_16384": sum(
            any((r.get("generated_tokens") or 0) > 16384
                for r in calls if r["sample_id"] == sample["sample_id"])
            for sample in samples),
        "truncated_calls": sum(bool(r.get("truncated")) for r in calls),
        "thinking_truncated_calls": sum(
            bool(r.get("thinking_truncated")) for r in calls),
        "thinking_unclosed_calls": sum(
            bool(r.get("thinking_unclosed")) for r in calls),
        "timeout_calls": sum(bool(r.get("timed_out")) for r in calls),
        "repetition_suspected_calls": sum(
            bool(r.get("repetition_suspected")) for r in calls),
        "samples_with_truncation": affected,
        "format_retries": sum(int(r.get("attempt") or 0) > 0 for r in calls),
        "peak_vram_gb": max(peak) if peak else None,
        "elapsed_s": round(sum(float(s.get("elapsed_s") or 0)
                               for s in samples), 1),
        "per_sample": samples,
        "per_call": calls,
    }
    json.dump(summary, open(out / "generation_budget.json", "w"),
              ensure_ascii=False, indent=1)
    with (out / "generation_stats.csv").open(
            "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(calls[0]) if calls else
                                ["sample_id"])
        writer.writeheader()
        writer.writerows(calls)
    print(json.dumps({k: v for k, v in summary.items()
                      if k not in ("per_sample", "per_call")},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
