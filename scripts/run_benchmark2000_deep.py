#!/usr/bin/env python3
"""§14.200.6/7 G/D/E deep batch wrapper (persistent vLLM server, per-batch
records/provenance/validation, progress, and sample-level resume).

G: autonomous deep B2 (tools probe,trufor,pim; no fixed calls; last_check on;
   candidate_exclusion on).
D: fixed dual (tools probe,trufor; FixedDualMLLM forces probe->trufor once;
   last_check on; candidate_exclusion on; no PIM).
E: fixed triple (tools probe,trufor,pim; FixedDualMLLM forces
   probe->trufor->pim once; last_check on; candidate_exclusion on).

The existing frozen runtime/prompts/weights/thresholds/budgets are untouched:
only the evaluation-layer runner (scripts/run_benchmark2000_vllm.py) and
FixedDualMLLM from the runtime are used.
"""
from __future__ import annotations
import argparse, json, os, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import benchmark2000_common as C
from benchmark2000_progress import update_progress

GROUP_SPECS = {
    "G_auto_deep": {
        "stage": "14.200.6", "tools": "probe,trufor,pim", "fixed": "",
        "expected_prompt_sha16": C.B2_PROMPT_SHA16, "autonomous": True,
        "label": "G autonomous deep B2"},
    "D_fixed_dual": {
        "stage": "14.200.7", "tools": "probe,trufor", "fixed": "probe,trufor",
        "expected_prompt_sha16": "d27816b5b249486c", "autonomous": False,
        "label": "D fixed dual deep"},
    "E_fixed_triple": {
        "stage": "14.200.7", "tools": "probe,trufor,pim", "fixed": "probe,trufor,pim",
        "expected_prompt_sha16": C.B2_PROMPT_SHA16, "autonomous": False,
        "label": "E fixed triple deep"},
}


def read_records(out: Path):
    recs = {}
    if (out / "records.json").exists():
        try:
            for r in json.loads((out / "records.json").read_text(encoding="utf-8")):
                if isinstance(r, dict) and r.get("sample_id"):
                    recs[r["sample_id"]] = r
        except Exception:
            pass
    if (out / "records.jsonl").exists():
        for line in (out / "records.jsonl").read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except Exception:
                continue
            if isinstance(r, dict) and r.get("sample_id") and r["sample_id"] not in recs:
                recs[r["sample_id"]] = r
    return recs


def verify_fixed_records(group: str, recs: list):
    spec = GROUP_SPECS[group]
    fixed = [x for x in spec["fixed"].split(",") if x]
    issues = []
    for r in recs:
        sid = r.get("sample_id")
        if fixed:
            if r.get("fixed_calls_requested") != fixed:
                issues.append(f"{sid}: fixed_calls_requested={r.get('fixed_calls_requested')} expected {fixed}")
            if r.get("forced_call_sequence") != fixed:
                issues.append(f"{sid}: forced_call_sequence={r.get('forced_call_sequence')} expected {fixed}")
            if r.get("fixed_calls_verified") is not True:
                issues.append(f"{sid}: fixed_calls_verified={r.get('fixed_calls_verified')}")
            order = r.get("executed_order")
            if order != fixed:
                issues.append(f"{sid}: executed_order={order} expected exactly {fixed}")
            if group == "D_fixed_dual" and "pim" in (order or []):
                issues.append(f"{sid}: PIM unexpectedly executed in D")
    return issues


def run_batch(group: str, batch: int, server_url: str, model_revision: str = C.MODEL_REVISION) -> dict:
    spec = GROUP_SPECS[group]
    payload = C.jload(C.batch_path(batch))
    samples = payload["samples"]
    out = C.group_out_dir(group, batch); out.mkdir(parents=True, exist_ok=True)
    existing = read_records(out)
    if len(existing) == len(samples) and all(s["sample_id"] in existing for s in samples):
        recs = [existing[s["sample_id"]] for s in samples]
        issues = verify_fixed_records(group, recs)
        C.jwrite(out / "batch_done.json", {
            "group": group, "batch": batch, "n_records": len(recs),
            "n_requested": len(samples), "done": True,
            "n_new_inferred": 0, "n_reused": len(recs),
            "finished_at": C.ts(), "resumed_complete": True,
            "fixed_issues": issues})
        return {"group": group, "batch": batch, "n_records": len(recs),
                "n_requested": len(samples), "n_new": 0, "n_resumed": len(recs),
                "skipped": True, "wall_elapsed_s": 0.0, "failures": 0,
                "fixed_issues": len(issues), "complete": len(issues) == 0}
    cmd = [
        sys.executable, str(ROOT / "scripts/run_benchmark2000_vllm.py"),
        "--samples", str(C.batch_path(batch)), "--out", str(out),
        "--mode", "deep", "--runtime", "vllm_http", "--concurrency", "4",
        "--arm", f"{group}_benchmark2000_b{batch:03d}" + ("_resume" if existing else ""),
        "--server-url", server_url,
        "--vllm-bin", C.VLLM_BIN,
        "--model-id", C.MODEL_ID, "--model-revision", model_revision,
        "--served-model-name", "qwen3-vl-8b",
        "--max-model-len", "65536", "--gpu-memory-utilization", "0.78",
        "--max-num-seqs", "4", "--max-num-batched-tokens", "8192",
        "--limit-images", "16", "--mm-processor-cache-gb", "4.0",
        "--enable-prefix-caching", "--batch-invariant",
        "--attention-backend", "FLASH_ATTN", "--seed", "0",
        "--cache-dir", str(C.EXPERT_CACHE.resolve()),
        "--probe-cache", str((C.EXPERT_MEAS / "probe_cache.json").resolve()),
        "--tools", spec["tools"],
    ]
    if spec["fixed"]:
        cmd += ["--fixed-calls", spec["fixed"]]
    if group != "G_auto_deep":
        cmd += ["--last-check", "--candidate-exclusion"]
    else:
        cmd += ["--last-check", "--candidate-exclusion"]
    cmd += ["--log-submit-events"]
    log_path = C.LOGS / f"{group}_batch{batch:03d}.log"
    env = os.environ.copy(); env["FORENSIC_ALLOW_GPU"] = "1"; env["PYTHONUNBUFFERED"] = "1"
    t0 = time.perf_counter()
    with log_path.open("a", encoding="utf-8") as lf:
        lf.write(f"\n[{C.ts()}] START {group} batch={batch} existing={len(existing)} cmd={' '.join(cmd)}\n"); lf.flush()
        rc = subprocess.call(cmd, cwd=str(ROOT), env=env, stdout=lf, stderr=subprocess.STDOUT)
        lf.write(f"[{C.ts()}] END rc={rc}\n")
    wall = round(time.perf_counter() - t0, 3)
    recs_map = read_records(out)
    recs = [recs_map[s["sample_id"]] for s in samples if s["sample_id"] in recs_map]
    failures = C.jload(out / "failures.json", []) or []
    issues = verify_fixed_records(group, recs) if spec["fixed"] else []
    # verify prompt/config recorded in records
    for r in recs:
        cfg = r.get("group_config") or {}
        if cfg.get("system_prompt_sha16") != spec["expected_prompt_sha16"]:
            issues.append(f"{r.get('sample_id')}: system_prompt_sha16={cfg.get('system_prompt_sha16')} expected {spec['expected_prompt_sha16']}")
        if cfg.get("tools") != [x for x in spec["tools"].split(",") if x]:
            issues.append(f"{r.get('sample_id')}: tools={cfg.get('tools')}")
        if cfg.get("last_check") is not True or cfg.get("candidate_exclusion") is not True:
            issues.append(f"{r.get('sample_id')}: last_check/candidate_exclusion not on")
        if cfg.get("synthesis_prompt_sha16") != C.SYNTH_PROMPT_SHA16:
            issues.append(f"{r.get('sample_id')}: synthesis_prompt_sha16 mismatch")
    failed_ids = {f.get("sample_id") for f in failures if isinstance(f, dict)}
    complete = len(recs) == len(samples) and not failed_ids and not issues
    n_new = len([r for r in recs if r.get("sample_id") not in existing])
    n_resumed = len(recs) - n_new
    C.jwrite(out / "benchmark2000_provenance.json", {
        "group": group, "label": spec["label"], "stage": spec["stage"], "batch": batch,
        "request_mode": "deep", "tools": [x for x in spec["tools"].split(",") if x],
        "fixed_calls": [x for x in spec["fixed"].split(",") if x],
        "fixed_wrapper": "FixedDualMLLM" if spec["fixed"] else None,
        "autonomous": spec["autonomous"], "last_check": True,
        "candidate_exclusion": True,
        "system_prompt_sha16": spec["expected_prompt_sha16"],
        "synthesis_prompt_sha16": C.SYNTH_PROMPT_SHA16,
        "vllm_server_url": server_url, "concurrency": 4,
        "cache_dir": str(C.EXPERT_CACHE.resolve()),
        "probe_cache": str((C.EXPERT_MEAS / "probe_cache.json").resolve()),
        "source_runner": "scripts/run_benchmark2000_vllm.py",
        "fixed_issues": issues[:50], "recorded_at": C.ts()})
    if complete:
        C.jwrite(out / "batch_done.json", {
            "group": group, "batch": batch, "n_records": len(recs),
            "n_requested": len(samples), "done": True,
            "n_new_inferred": n_new, "n_reused": n_resumed,
            "finished_at": C.ts()})
    return {"group": group, "batch": batch, "n_records": len(recs),
            "n_requested": len(samples), "n_new": n_new, "n_resumed": n_resumed,
            "skipped": False, "wall_elapsed_s": wall,
            "failures": len(failed_ids), "fixed_issues": len(issues),
            "complete": complete, "rc": rc}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", choices=tuple(GROUP_SPECS), required=True)
    ap.add_argument("--server-url", required=True)
    ap.add_argument("--batch-start", type=int, default=1)
    ap.add_argument("--batch-end", type=int, default=100)
    ap.add_argument("--batches", default="")
    ap.add_argument("--stop-on-incomplete", action="store_true")
    args = ap.parse_args(argv)
    C.ensure_dirs()
    batches = ([int(x) for x in args.batches.split(",") if x.strip()]
               if args.batches else list(range(args.batch_start, args.batch_end + 1)))
    for batch in batches:
        meta = run_batch(args.group, batch, args.server_url.rstrip("/"))
        update_progress(args.group, batch, meta,
                        event="batch_done" if meta.get("complete") else "batch_incomplete",
                        stage=GROUP_SPECS[args.group]["stage"],
                        extra={"fixed_issues": meta.get("fixed_issues", 0)})
        print(json.dumps(meta, ensure_ascii=False), flush=True)
        if args.stop_on_incomplete and not meta.get("complete"):
            return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
