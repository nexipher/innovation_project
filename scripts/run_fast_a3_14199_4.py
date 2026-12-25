#!/usr/bin/env python3
"""§14.199.4 A3 (fast) staged regression runner on the full 140 images.

Stage 1 runs orig60 A3; Stage 2 runs cross80 A3.  Uses the same manifests,
caches, model/runtime profile and evaluation definitions as §14.199.3.  Does
not rerun A0/A1/A2/B0/B1/B2 and does not change runtime code/expert caches.
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
OLD_EXP = ROOT / "sft_data/full_regression_14199_3_20261225"
EXP = ROOT / "sft_data/fast_evidence_adoption_14199_4_20261225"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import full_regression_14199_3_common as C  # noqa: E402
from scripts.eval200_14142_common import mask_data, regions_iou  # noqa: E402
from utils.eval_metrics import dual_metrics, rows_from_records  # noqa: E402

RUN_LOG = EXP / "run.log"
PROGRESS_TXT = EXP / "progress.txt"
PROGRESS_JSONL = EXP / "progress.jsonl"
SEQ = EXP / "sequence_status.json"

BATCH_MANIFESTS = {
    "orig60_batch1": EXP / "manifests/orig60/samples_orig60_batch1.json",
    "orig60_batch2": EXP / "manifests/orig60/samples_orig60_batch2.json",
    "cross80_pilot50_batch1": EXP / "manifests/cross80/samples_cross80_pilot50_batch1.json",
    "cross80_pilot50_batch2": EXP / "manifests/cross80/samples_cross80_pilot50_batch2.json",
    "cross80_eval30_batch1": EXP / "manifests/cross80/samples_cross80_eval30_batch1.json",
    "cross80_eval30_batch2": EXP / "manifests/cross80/samples_cross80_eval30_batch2.json",
}
STAGE_BATCHES = {
    1: ("A3", ["orig60_batch1", "orig60_batch2"]),
    2: ("A3", ["cross80_pilot50_batch1", "cross80_pilot50_batch2",
               "cross80_eval30_batch1", "cross80_eval30_batch2"]),
}
STAGE_NAMES = {1: "orig60_fast_A3", 2: "cross80_fast_A3"}
ALL_BATCHES = list(BATCH_MANIFESTS)
ARM_META = {
    "A3": {
        "mode": "fast",
        "version": "§14.199.4 fast evidence adoption",
        "prompt_hash": "de043e128315ba4f",
        "initial_user": C.INITIAL_FAST_NEW,
        "arm_prefix": "A3_14199_4_",
    },
}
EXPECTED_META = {
    "runtime": "shared_batch", "mode": "fast",
    "profile": "fast_batch_c6", "concurrency": 6,
    "max_batch": 6, "batch_window_ms": 500.0,
    "memory_safe": True, "image_cache": True,
    "preprocess_cache": True, "prefix_cache": False,
    "release_mode": "none", "real_experts": False,
}


def ts():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def log(msg):
    EXP.mkdir(parents=True, exist_ok=True)
    with RUN_LOG.open("a", encoding="utf-8") as fh:
        fh.write(f"[{ts()}] {msg}\n")
    print(f"[{ts()}] {msg}", flush=True)


def cache_key_for_batch(batch):
    if batch.startswith("orig60"):
        return "orig60"
    if "pilot50" in batch:
        return "pilot50"
    return "eval30"


def new_arm_dir(arm, batch):
    return EXP / "fast" / arm / batch


def load_manifest_samples(path):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    return list(d.get("samples") or []) if isinstance(d, dict) else list(d)


def load_records_from_dir(d):
    return C.load_records_from_dir(d)


def build_command(arm, batch, out_dir):
    man = BATCH_MANIFESTS[batch]
    meta = ARM_META[arm]
    cache = C.CACHES[cache_key_for_batch(batch)]
    arm_tag = f"{meta['arm_prefix']}{batch}"
    cmd = [
        sys.executable, str(ROOT / "scripts/run_fast_batch_c6.py"),
        "--samples", str(man), "--out", str(out_dir),
        "--probe-cache", cache["probe_cache"],
        "--cache-dir", cache["cache_dir"],
        "--arm", arm_tag,
    ]
    env = dict(os.environ)
    env["FORENSIC_ALLOW_GPU"] = "1"
    env["PYTHONUNBUFFERED"] = "1"
    return cmd, env


def validate_batch(out_dir, arm, batch, samples):
    if not out_dir.exists():
        return {"ok": False, "errors": ["out_dir_missing"]}
    recs = load_records_from_dir(out_dir)
    failures = C.jload(out_dir / "failures.json", []) or []
    if not isinstance(failures, list):
        failures = [failures]
    expected_ids = [s["sample_id"] for s in samples]
    errors = []
    if len(recs) != len(expected_ids):
        errors.append(f"records_count={len(recs)} expected={len(expected_ids)}")
    if set(recs) != set(expected_ids):
        errors.append("sample_id_set_mismatch")
    if failures:
        errors.append(f"failures={len(failures)}")
    meta = C.jload(out_dir / "run_meta.json", {}) or {}
    am = ARM_META[arm]
    for k, v in EXPECTED_META.items():
        if meta.get(k) != v:
            errors.append(f"run_meta.{k}={meta.get(k)!r} expected={v!r}")
    cache = C.CACHES[cache_key_for_batch(batch)]
    if str(meta.get("cache_dir")) != cache["cache_dir"]:
        errors.append("run_meta.cache_dir_mismatch")
    if str(meta.get("probe_cache")) != cache["probe_cache"]:
        errors.append("run_meta.probe_cache_mismatch")
    if meta.get("samples") != expected_ids:
        errors.append("run_meta.samples_mismatch")
    if not str(meta.get("arm", "")).startswith(am["arm_prefix"]):
        errors.append(f"run_meta.arm_mismatch:{meta.get('arm')}")
    sample_map = {s["sample_id"]: s for s in samples}
    prompt_ok = init_ok = trace_ok = image_ok = final_ok = 0
    for sid, rec in recs.items():
        tr = C.trace_of(rec)
        if not tr:
            errors.append(f"missing_trace:{sid}")
            continue
        trace_ok += 1
        md = tr.get("metadata") or {}
        sp = ((md.get("system_prompt") or {}).get("text")
              if isinstance(md.get("system_prompt"), dict) else "")
        ph = C.sha256_text(sp or "")[:16]
        if ph == am["prompt_hash"]:
            prompt_ok += 1
        else:
            errors.append(f"prompt_hash:{sid}:{ph}")
        conv = tr.get("conversations") or []
        first = conv[0].get("value") if conv and isinstance(conv[0], dict) else None
        if first == am["initial_user"]:
            init_ok += 1
        else:
            errors.append(f"initial_user:{sid}")
        tp = str(tr.get("image_path") or "")
        if Path(tp).resolve() == Path(sample_map[sid]["path"]).resolve():
            image_ok += 1
        else:
            errors.append(f"image_path:{sid}")
        if isinstance(tr.get("final_verdict"), dict) and tr["final_verdict"].get("verdict"):
            final_ok += 1
        else:
            errors.append(f"missing_final_verdict:{sid}")
        # A3 must use the §14.199.4 fast prompt and visible promoted strong fields.
        if "HIGH points to Fake, LOW points to Real" in (sp or ""):
            errors.append(f"legacy_low_real_wording_in_prompt:{sid}")
    return {
        "ok": not errors, "errors": errors[:50], "n_errors": len(errors),
        "records": len(recs), "failures": len(failures),
        "prompt_ok": prompt_ok, "initial_ok": init_ok,
        "trace_ok": trace_ok, "image_path_ok": image_ok,
        "final_ok": final_ok, "run_meta_config": EXPECTED_META,
    }


def stats_from_recs(recs):
    st = C.aggregate_records(recs)
    els = st.pop("elapsed_s")
    st["elapsed_mean_s"] = round(statistics.mean(els), 3) if els else None
    st["elapsed_median_s"] = round(statistics.median(els), 3) if els else None
    if els:
        s = sorted(els)
        k = 0.9 * (len(s) - 1)
        lo, hi = int(k), min(len(s) - 1, int(k) + 1)
        st["elapsed_p90_s"] = round(s[lo] + (s[hi] - s[lo]) * (k - lo), 3)
    else:
        st["elapsed_p90_s"] = None
    st["peak_vram_gb"] = max(
        (float((mc.get("generation_stats") or {}).get("peak_vram_gb") or 0)
         for r in recs.values() for mc in (r.get("model_calls") or [])),
        default=0.0) if isinstance(recs, dict) else 0.0
    return st


def load_arm_entries(arm, sample_ids):
    if arm == "A3":
        out = {}
        for batch in ALL_BATCHES:
            d = new_arm_dir(arm, batch)
            if not d.exists():
                continue
            for sid, rec in load_records_from_dir(d).items():
                out[sid] = {"record": rec,
                            "trace_path": C.resolve_trace_path(rec),
                            "source_kind": "new",
                            "source_label": f"§14.199.4 new A3 {batch}"}
        return {k: v for k, v in out.items() if k in sample_ids}
    if arm == "A2":
        out = {}
        for batch in ALL_BATCHES:
            d = OLD_EXP / "fast/A2" / batch
            if not d.exists():
                continue
            for sid, rec in load_records_from_dir(d).items():
                out[sid] = {"record": rec,
                            "trace_path": C.resolve_trace_path(rec),
                            "source_kind": "reused",
                            "source_label": f"§14.199.3 A2 {batch}"}
        return {k: v for k, v in out.items() if k in sample_ids}
    return C.load_arm_entries(arm, samples_filter=set(sample_ids))


def compute_stage_metrics(task_set):
    truth = C.load_truth()
    subset = {sid: s for sid, s in truth.items() if s.get("task_set") == task_set}
    labeled = {sid: s for sid, s in subset.items()
               if bool(s.get("score_primary")) and s.get("truth_overall")
               and s.get("truth_local")}
    mask_cache = {sid: (mask_data(s) if s.get("mask_path") else None)
                  for sid, s in truth.items()}

    def iou_calc(regions, sample):
        md = mask_cache.get(sample.get("sample_id"))
        if md is None:
            return {"iou_bbox": None, "iou_mask": None, "hit": False}
        return regions_iou(regions or [], md)

    out = {}
    for a in ("A0", "A1", "A2", "A3"):
        entries = load_arm_entries(a, set(labeled))
        recs = {sid: entries[sid]["record"] for sid in labeled if sid in entries}
        if len(recs) != len(labeled):
            out[a] = {"available": False, "records": len(recs),
                      "expected": len(labeled)}
            continue
        trace_cache = {}

        def trace_loader(rec):
            sid = rec.get("sample_id")
            if sid not in trace_cache:
                trace_cache[sid] = C.trace_of(rec)
            return trace_cache[sid]

        rows = rows_from_records([recs[sid] for sid in labeled],
                                 labeled, trace_loader=trace_loader)
        dm = dual_metrics(rows, iou_calculator=iou_calc)
        cost = stats_from_recs(recs)
        files_data = {}
        for sid, rec in recs.items():
            tr = trace_loader(rec)
            meta = tr.get("metadata") or {}
            mcs = meta.get("model_calls") or rec.get("model_calls") or []
            first_invalid = bool(mcs) and not bool(mcs[0].get("valid", True))
            files_data[sid] = {
                "first_attempt_invalid": first_invalid,
                "attempts": len(mcs),
                "format_retries": int(rec.get("format_retries") or 0),
                "validation_failed": bool(
                    rec.get("verdict_validation_failed")
                    or (rec.get("verdict_validation") or {}).get("status") == "failed"),
                "synthesis_status": rec.get("synthesis_status"),
            }
        out[a] = {
            "available": True, "records": len(recs),
            "dual_metrics": dm, "cost": cost,
            "protocol": {
                "sessions_with_first_attempt_invalid": sum(
                    1 for v in files_data.values() if v["first_attempt_invalid"]),
                "sessions_with_format_retry": sum(
                    1 for v in files_data.values() if v["format_retries"] > 0),
                "format_retries_total": sum(v["format_retries"] for v in files_data.values()),
                "truncated_calls": cost["truncations"],
                "validation_failures": cost["validation_failures"],
                "protocol_violations": sum(int(r.get("protocol_violations") or 0)
                                           for r in recs.values()),
                "synthesis_done": sum(1 for v in files_data.values()
                                      if v["synthesis_status"] in ("done", "completed")),
            },
        }
    return out


def write_sequence(stage, stage_name, status, batches_summary, extra=None):
    data = C.jload(SEQ, {}) or {
        "schema": "fast_evidence_adoption_14199_4_sequence/1", "stages": []}
    stages = [s for s in data.get("stages", [])
              if int(s.get("stage", -1)) != int(stage)]
    entry = {"stage": int(stage), "name": stage_name, "status": status,
             "updated_at": ts()}
    if batches_summary:
        entry["batches"] = batches_summary
    if extra:
        entry.update(extra)
    stages.append(entry)
    stages.sort(key=lambda x: int(x.get("stage", 0)))
    data.update({"updated_at": ts(), "current_stage": int(stage),
                 "current_stage_name": stage_name, "status": status,
                 "stages": stages})
    C.jwrite(SEQ, data)


def write_arm_index(arm):
    meta = ARM_META[arm]
    idx = {"schema": "fast_evidence_adoption_14199_4_arm_index/1",
           "arm": arm, "mode": "fast", "version": meta["version"],
           "prompt_hash": meta["prompt_hash"], "code_root": str(ROOT),
           "batches": {}, "n_total": 0}
    for batch in ALL_BATCHES:
        d = new_arm_dir(arm, batch)
        recs = load_records_from_dir(d)
        if not recs:
            continue
        bs = C.jload(d / "batch_status.json", {}) or {}
        idx["batches"][batch] = {
            "dir": str(d.relative_to(EXP)), "n": len(recs),
            "status": bs.get("status"), "wall_s": bs.get("wall_s"),
            "failures": bs.get("failures"), "rc": bs.get("rc"),
            "manifest_n": len(load_manifest_samples(BATCH_MANIFESTS[batch])),
        }
        idx["n_total"] += len(recs)
    C.jwrite(EXP / "fast" / arm / "index.json", idx)
    return idx


def run_stage(stage, force=False):
    arm, batches = STAGE_BATCHES[stage]
    stage_name = STAGE_NAMES[stage]
    task_set = "orig60" if stage == 1 else "cross80"
    log(f"stage {stage} {stage_name} start arm={arm} batches={batches}")
    batches_summary = []
    stage_started = time.time()
    for batch in batches:
        samples = load_manifest_samples(BATCH_MANIFESTS[batch])
        out_dir = new_arm_dir(arm, batch)
        out_dir.mkdir(parents=True, exist_ok=True)
        bs_path = out_dir / "batch_status.json"
        if not force and bs_path.exists():
            prev = C.jload(bs_path, {}) or {}
            if prev.get("status") == "completed":
                chk = validate_batch(out_dir, arm, batch, samples)
                if chk["ok"]:
                    log(f"skip completed valid batch {arm}/{batch}")
                    batches_summary.append({**prev, "resumed": True})
                    continue
        cmd, env = build_command(arm, batch, out_dir)
        log(f"batch {arm}/{batch} n={len(samples)} cmd={' '.join(cmd)}")
        runner_log = out_dir / "runner.log"
        t0 = time.time()
        with runner_log.open("w", encoding="utf-8") as lf:
            proc = subprocess.Popen(cmd, cwd=str(ROOT), env=env,
                                    stdout=lf, stderr=subprocess.STDOUT)
            last_prog = 0.0
            while proc.poll() is None:
                now = time.time()
                if now - last_prog >= 15:
                    last_prog = now
                    done = len(load_records_from_dir(out_dir))
                    cur = ""
                    rj = out_dir / "records.jsonl"
                    if rj.exists():
                        lines = [x for x in rj.read_text(
                            encoding="utf-8", errors="ignore").splitlines() if x.strip()]
                        if lines:
                            try:
                                cur = json.loads(lines[-1]).get("sample_id", "")
                            except Exception:  # noqa: BLE001
                                pass
                    msg = (f"[{ts()}] stage={stage} {stage_name} arm={arm} "
                           f"batch={batch} done={done}/{len(samples)} last={cur} "
                           f"elapsed={round(now - t0, 1)}s")
                    log(msg)
                    with PROGRESS_JSONL.open("a", encoding="utf-8") as pf:
                        pf.write(json.dumps({
                            "timestamp": ts(), "stage": stage,
                            "stage_name": stage_name, "arm": arm,
                            "batch": batch, "done": done,
                            "total": len(samples), "current_sample_id": cur,
                            "elapsed_s": round(now - t0, 1)},
                            ensure_ascii=False) + "\n")
                    PROGRESS_TXT.write_text(msg + "\n", encoding="utf-8")
                time.sleep(2.0)
            rc = proc.returncode
        wall_s = round(time.time() - t0, 3)
        chk = validate_batch(out_dir, arm, batch, samples)
        recs = load_records_from_dir(out_dir)
        st = stats_from_recs(recs)
        status = "completed" if (rc == 0 and chk["ok"]) else "failed"
        bs = {
            "schema": "fast_evidence_adoption_14199_4_batch_status/1",
            "stage": stage, "arm": arm, "batch": batch,
            "dir": str(out_dir.relative_to(EXP)),
            "manifest": str(BATCH_MANIFESTS[batch].relative_to(EXP)),
            "n": len(samples), "records": len(recs),
            "failures": chk["failures"], "rc": rc, "status": status,
            "wall_s": wall_s,
            "started_at": datetime.fromtimestamp(t0).astimezone().isoformat(
                timespec="seconds"),
            "finished_at": ts(), "stats": st, "validation": chk,
        }
        C.jwrite(bs_path, bs)
        log(f"batch {arm}/{batch} {status} rc={rc} records={len(recs)}/{len(samples)} "
            f"failures={chk['failures']} wall={wall_s}s errors={chk['errors'][:3]}")
        batches_summary.append(bs)
        if status != "completed":
            write_sequence(stage, stage_name, "failed", batches_summary,
                           {"arm": arm})
            raise SystemExit(
                f"batch failed: {arm}/{batch} rc={rc} errors={chk['errors'][:5]}")
    write_arm_index(arm)
    stage_metrics = compute_stage_metrics(task_set)
    batches_wall = round(sum(float(b.get("wall_s") or 0)
                             for b in batches_summary), 3)
    stage_summary = {
        "schema": "fast_evidence_adoption_14199_4_stage/1",
        "stage": stage, "name": stage_name, "arm": arm, "mode": "fast",
        "task_set": task_set, "generated_at": ts(),
        "wall_s": round(time.time() - stage_started, 3),
        "batches_wall_s": batches_wall,
        "new_sessions": sum(b.get("records", 0) for b in batches_summary),
        "batches": batches_summary,
        "comparison_metrics": stage_metrics,
    }
    C.jwrite(EXP / "analysis" / f"stage{stage}_{stage_name}.json", stage_summary)
    write_sequence(stage, stage_name, "completed", batches_summary, {"arm": arm})
    log(f"stage {stage} {stage_name} completed "
        f"new_sessions={stage_summary['new_sessions']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", type=int, choices=(1, 2), required=True)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    run_stage(args.stage, force=args.force)


if __name__ == "__main__":
    main()
