#!/usr/bin/env python3
"""§14.169 paired analysis for stage2 (A0/A1) and stage3 (D0/D1)."""
from __future__ import annotations

import argparse
import collections
import csv
import glob
import json
import math
import statistics
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from eval200_14142_common import mask_data, regions_iou  # noqa: E402


def rnd(x, n=4):
    return None if x is None else round(float(x), n)


def pct(values, q):
    if not values:
        return None
    vals = sorted(float(v) for v in values)
    if q == 0.5:
        return statistics.median(vals)
    idx = min(len(vals) - 1, max(0, int(math.ceil(q * len(vals))) - 1))
    return vals[idx]


def mcnemar_exact_p(b, c):
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, k) for k in range(0, min(b, c) + 1)) / (2 ** n)
    return min(1.0, 2 * tail)


def load_json(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def load_records(path: Path):
    return load_json(path, []) or []


def perf_rows(paths):
    rows = []
    for p in paths:
        pp = Path(p)
        if not pp.exists():
            continue
        for line in pp.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except Exception:  # noqa: BLE001
                pass
    return rows


def summarize_arm(arm, records, samples, mask_cache):
    by = {r.get("sample_id"): r for r in records}
    c = collections.Counter()
    iou_b = []; iou_m = []; hit = 0
    first = collections.Counter(); order_dist = collections.Counter(); call_dist = collections.Counter()
    calls = turns = fmt = trunc = 0
    vv_status = collections.Counter(); vvf = 0
    extra_used = 0; extra_resolved = 0; extra_failed = 0
    local_dg = 0; dg_classes = collections.Counter()
    synth_done = 0
    elapsed_list = []; perf_inv = []; perf_all_elapsed = []; ttfts = []
    extra_time = 0.0; extra_sessions = []
    final_calls = 0.0; final_proto_calls = 0
    per_image = []
    for s in samples:
        sid = s["sample_id"]; r = by.get(sid)
        if r is None:
            per_image.append({"sample_id": sid, "missing": True})
            continue
        truth_o = s["label"]
        truth_l = s.get("local_manipulation") or ("Tampered" if s.get("mask_path") else "Not tampered")
        fv = r.get("final_verdict") or r
        verdict = fv.get("verdict"); local = fv.get("local_manipulation") or "Uncertain"
        oc = "correct" if verdict == truth_o else ("abstain" if verdict not in ("Real", "Fake") else "error")
        lc = "correct" if local == truth_l else ("abstain" if local == "Uncertain" else "error")
        c[f"overall_{oc}"] += 1; c[f"local_{lc}"] += 1
        if truth_o == "Real":
            c["real_" + ("correct" if verdict == "Real" else "fp" if verdict == "Fake" else "abstain")] += 1
        else:
            c["fake_" + ("correct" if verdict == "Fake" else "missed" if verdict == "Real" else "abstain")] += 1
        if truth_l == "Tampered":
            c["edited_" + ("correct" if local == "Tampered" else "abstain" if local == "Uncertain" else "missed")] += 1
            regs = fv.get("suspicious_regions") or []
            sample_copy = dict(s)
            md = mask_cache.get(sid)
            if md is None:
                md = mask_data(sample_copy)
                mask_cache[sid] = md
            if regs and md:
                ri = regions_iou(regs, md); ib = float(ri.get("iou_bbox") or 0); im = float(ri.get("iou_mask") or 0); h = bool(ri.get("hit"))
            else:
                ib = im = 0.0; h = False
            iou_b.append(ib); iou_m.append(im); hit += int(h)
        else:
            c["unedited_" + ("correct" if local == "Not tampered" else "abstain" if local == "Uncertain" else "fp")] += 1
        if oc == "correct" and lc == "correct":
            c["both_correct"] += 1
        order = r.get("executed_order") or []
        order_dist["/".join(order)] += 1
        first[str(r.get("first_tool") or (order[0] if order else "none"))] += 1
        call_dist[str(len(order))] += 1
        ncall = int(r.get("expert_calls") if r.get("expert_calls") is not None else len(order))
        nturns = int(r.get("model_turns") if r.get("model_turns") is not None else (r.get("model_turn_count") or 0))
        calls += ncall; turns += nturns
        fmt += int(r.get("format_retries") or 0); trunc += int(r.get("truncated_calls") or 0)
        vv = fv.get("verdict_validation") or r.get("verdict_validation") or {}
        status = vv.get("status")
        vv_status[str(status)] += 1
        if fv.get("verdict_validation_failed") or r.get("verdict_validation_failed"):
            vvf += 1
        extra = vv.get("extra_final_only") or {}
        if extra.get("used"):
            extra_used += 1
            if extra.get("status") == "resolved":
                extra_resolved += 1
            else:
                extra_failed += 1
        if vv.get("local_downgrade"):
            local_dg += 1
        dg = vv.get("local_downgrade_audit") or {}
        if dg.get("classification"):
            dg_classes[dg["classification"]] += 1
        synth = r.get("synthesis_status") or (fv.get("independent_synthesis") or {}).get("status")
        if synth == "completed":
            synth_done += 1
        el = r.get("total_elapsed_s") or r.get("end_to_end_elapsed_s") or r.get("elapsed_s")
        if el is not None:
            elapsed_list.append(float(el))
        # perf per session
        rows = [x for x in r.get("_perf") or []]
        inv = [x for x in rows if x.get("event") is None and x.get("kind") == "investigation"]
        if not inv:
            inv = [x for x in rows if x.get("kind") == "investigation"]
        perf_inv += inv
        for x in inv:
            if x.get("elapsed_total_s") is not None:
                perf_all_elapsed.append(float(x["elapsed_total_s"]))
            if x.get("ttft_s") is not None:
                ttfts.append(float(x["ttft_s"]))
            if x.get("protocol_mode") == "final":
                final_proto_calls += 1
                final_calls += float(x.get("elapsed_total_s") or 0)
        if extra.get("used") and inv:
            # extra final-only is the last investigation call of this session
            max_ci = max(int(x.get("call_index") or 0) for x in inv)
            extra_list = [x for x in inv if int(x.get("call_index") or 0) == max_ci]
            # choose last attempt entry of that call_index
            extra_list = sorted(extra_list, key=lambda x: int(x.get("attempt") or 0))
            t = float(extra_list[-1].get("elapsed_total_s") or 0)
            extra_time += t; extra_sessions.append({"sample_id": sid, "elapsed_s": t})
        per_image.append({
            "sample_id": sid, "dataset": s.get("dataset"), "label": truth_o, "truth_local": truth_l,
            "verdict": verdict, "local_manipulation": local,
            "overall_status": oc, "local_status": lc, "both_correct": bool(oc == "correct" and lc == "correct"),
            "first_tool": r.get("first_tool"), "executed_order": order, "expert_calls": ncall,
            "model_turns": nturns, "format_retries": int(r.get("format_retries") or 0),
            "truncated_calls": int(r.get("truncated_calls") or 0),
            "verdict_validation_status": status,
            "verdict_validation_failed": bool(fv.get("verdict_validation_failed") or r.get("verdict_validation_failed")),
            "extra_final_only_used": bool(extra.get("used")),
            "extra_final_only_status": extra.get("status"),
            "local_downgrade": bool(vv.get("local_downgrade")),
            "local_downgrade_classification": dg.get("classification"),
            "synthesis_status": synth,
            "elapsed_s": r.get("elapsed_s"), "total_elapsed_s": r.get("total_elapsed_s"),
            "validation_checks": vv.get("checks") or [],
            "last_check_checks": fv.get("last_check_checks") or [],
            "model_calls": r.get("model_calls") or [],
        })
    n = len(samples); nreal = sum(1 for s in samples if s["label"] == "Real"); nfake = n - nreal
    ned = sum(1 for s in samples if (s.get("local_manipulation") or ("Tampered" if s.get("mask_path") else "Not tampered")) == "Tampered")
    nun = n - ned
    tp = c["fake_correct"]; fp = c["real_fp"]
    ltp = c["edited_correct"]; lfp = c["unedited_fp"]
    def rate(a, b): return round(a / b, 4) if b else None
    prec = tp / (tp + fp) if tp + fp else None
    rec = tp / nfake if nfake else None
    f1o = round(2 * prec * rec / (prec + rec), 4) if prec is not None and rec and prec + rec > 0 else (0.0 if prec is not None and rec is not None else None)
    lprec = ltp / (ltp + lfp) if ltp + lfp else None
    lrec = ltp / ned if ned else None
    lf1 = round(2 * lprec * lrec / (lprec + lrec), 4) if lprec is not None and lrec and lprec + lrec > 0 else (0.0 if lprec is not None and lrec is not None else None)
    all_elapsed = sorted(perf_all_elapsed)
    return {
        "arm": arm, "n": n, "real_n": nreal, "fake_n": nfake, "edited_n": ned, "unedited_n": nun,
        "overall_correct": c["overall_correct"], "overall_accuracy": rate(c["overall_correct"], n),
        "overall_error": c["overall_error"], "overall_abstain": c["overall_abstain"],
        "fake_detected": tp, "fake_missed": c["fake_missed"], "fake_abstain": c["fake_abstain"],
        "real_correct": c["real_correct"], "real_fp": fp, "real_abstain": c["real_abstain"],
        "overall_precision": rnd(prec), "overall_recall": rnd(rec), "overall_f1": f1o,
        "local_correct": c["local_correct"], "local_accuracy": rate(c["local_correct"], n),
        "local_error": c["local_error"], "local_abstain": c["local_abstain"],
        "edited_detected": ltp, "edited_missed": c["edited_missed"], "edited_abstain": c["edited_abstain"],
        "unedited_correct": c["unedited_correct"], "unedited_fp": lfp, "unedited_abstain": c["unedited_abstain"],
        "local_precision": rnd(lprec), "local_recall": rnd(lrec), "local_f1": lf1,
        "both_correct": c["both_correct"],
        "iou_bbox_mean_edited": round(sum(iou_b) / len(iou_b), 4) if iou_b else None,
        "iou_mask_mean_edited": round(sum(iou_m) / len(iou_m), 4) if iou_m else None,
        "hit_bbox_n": hit,
        "first_tool_counts": dict(first), "executed_order_counts": dict(order_dist),
        "call_count_dist": dict(call_dist),
        "expert_calls_total": calls, "expert_calls_mean": round(calls / n, 3) if n else None,
        "model_turns_total": turns, "model_turns_mean": round(turns / n, 3) if n else None,
        "model_turns_p50": pct([x.get("model_turns", 0) for x in per_image if not x.get("missing")], .5),
        "model_turns_p95": pct([x.get("model_turns", 0) for x in per_image if not x.get("missing")], .95),
        "format_retries_total": fmt, "truncated_calls_total": trunc,
        "verdict_validation_status_counts": dict(vv_status), "verdict_validation_failed_n": vvf,
        "label_conflict_correcting_checks": sum(1 for x in per_image for ch in (x.get("validation_checks") or []) if ch.get("status") == "correcting"),
        "label_conflict_pending_extra_checks": sum(1 for x in per_image for ch in (x.get("validation_checks") or []) if ch.get("status") == "pending_extra_final_only"),
        "extra_final_only_used_n": extra_used, "extra_final_only_resolved_n": extra_resolved,
        "extra_final_only_failed_n": extra_failed,
        "extra_final_only_elapsed_s_total": round(extra_time, 3) if extra_used else 0.0,
        "extra_final_only_elapsed_s_mean": round(extra_time / extra_used, 3) if extra_used else 0.0,
        "extra_final_only_sessions": extra_sessions,
        "validation_final_protocol_calls_n": final_proto_calls,
        "validation_final_protocol_elapsed_s_total": round(final_calls, 3),
        "local_downgrade_n": local_dg, "local_downgrade_classifications": dict(dg_classes),
        "synthesis_completed_n": synth_done, "synthesis_completion_rate": rate(synth_done, n),
        "session_elapsed_mean_s": rnd(statistics.mean(elapsed_list), 3) if elapsed_list else None,
        "session_elapsed_p50_s": rnd(pct(elapsed_list, .5), 3),
        "session_elapsed_p95_s": rnd(pct(elapsed_list, .95), 3),
        "model_call_elapsed_p50_s": rnd(pct(all_elapsed, .5), 4),
        "model_call_elapsed_p95_s": rnd(pct(all_elapsed, .95), 4),
        "model_call_ttft_p50_s": rnd(pct(ttfts, .5), 4),
        "model_call_ttft_p95_s": rnd(pct(ttfts, .95), 4),
        "per_image": per_image,
    }


def paired_summary(s0, s1):
    p0 = {x["sample_id"]: x for x in s0["per_image"]}
    p1 = {x["sample_id"]: x for x in s1["per_image"]}
    out = {}
    for key in ("overall_status", "local_status", "both_correct"):
        a = b = c = d = 0
        for sid in p0:
            ok0 = (p0[sid][key] == "correct") if key.endswith("status") else bool(p0[sid][key])
            ok1 = (p1[sid][key] == "correct") if key.endswith("status") else bool(p1[sid][key])
            if ok0 and ok1: a += 1
            elif ok0 and not ok1: b += 1
            elif not ok0 and ok1: c += 1
            else: d += 1
        out[key] = {"both_correct": a, "only_arm0_correct": b, "only_arm1_correct": c, "both_incorrect": d,
                    "mcnemar_exact_p": rnd(mcnemar_exact_p(b, c), 4)}
    return out


def cases_for_changes(s0, s1):
    p0 = {x["sample_id"]: x for x in s0["per_image"]}
    p1 = {x["sample_id"]: x for x in s1["per_image"]}
    changed = []
    keys = ("verdict", "local_manipulation", "first_tool", "executed_order", "expert_calls",
            "model_turns", "format_retries", "truncated_calls", "verdict_validation_status",
            "verdict_validation_failed", "extra_final_only_used", "synthesis_status",
            "local_downgrade")
    for sid in p0:
        x0, x1 = p0[sid], p1[sid]
        diffs = {k: [x0.get(k), x1.get(k)] for k in keys if x0.get(k) != x1.get(k)}
        if diffs:
            changed.append({"sample_id": sid, "dataset": x0.get("dataset"),
                            "label": x0.get("label"), "truth_local": x0.get("truth_local"),
                            "diffs": diffs, "arm0": x0, "arm1": x1})
    return changed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True, choices=("stage2", "stage3"))
    ap.add_argument("--exp-dir", required=True)
    ap.add_argument("--samples", required=True)
    ap.add_argument("--arm0", required=True)
    ap.add_argument("--arm1", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    exp = Path(args.exp_dir).resolve(); outdir = Path(args.out).resolve(); outdir.mkdir(parents=True, exist_ok=True)
    stage_dir = exp / ("stage2_16" if args.stage == "stage2" else "stage3_60")
    samples = load_json(args.samples)["samples"]
    mask_cache = {}
    arm_results = {}
    for arm in (args.arm0, args.arm1):
        if args.stage == "stage2":
            base = stage_dir / arm
            recs = load_records(base / "records.json")
            perf = perf_rows([base / "perf_calls.jsonl"])
            meta = load_json(base / "run_meta.json", {}) or {}
            wall = meta.get("wall_elapsed_s")
            gpu = load_json(base / "gpu_summary.json", {}) or {}
            batches = []
        else:
            base = stage_dir / arm
            recs = []
            batches = []
            for b in ("batch1", "batch2"):
                bdir = base / b
                br = load_records(bdir / "records.json")
                recs += br
                batches.append({"batch": b, "records_n": len(br),
                                "records_path": str(bdir / "records.json"),
                                "failures_n": len(load_json(bdir / "failures.json", []) or [])})
            perf = perf_rows([base / "batch1" / "perf_calls.jsonl", base / "batch2" / "perf_calls.jsonl"])
            gm = load_json(base / "group_meta.json", {}) or {}
            wall = gm.get("total_wall_s")
            gpu = load_json(base / "gpu_summary.json", {}) or {}
        perf_by = collections.defaultdict(list)
        for row in perf:
            sid = row.get("session_id")
            if sid:
                perf_by[sid].append(row)
        for r in recs:
            r["_perf"] = perf_by.get(r.get("sample_id"), [])
        s = summarize_arm(arm, recs, samples, mask_cache)
        s["wall_elapsed_s"] = wall
        s["throughput_sessions_per_s"] = round(len(samples) / wall, 5) if wall else None
        s["throughput_sessions_per_min"] = round(len(samples) / wall * 60, 3) if wall else None
        s["gpu_summary"] = gpu
        s["peak_vram_gb"] = round(gpu.get("mem_used_mb_max") / 1024.0, 3) if gpu.get("mem_used_mb_max") is not None else None
        s["batches"] = batches
        arm_results[arm] = s
        # per-batch stage stats for stage3
        if args.stage == "stage3":
            stage_stats = {"schema": "stage3_14169_batch_stats/1", "arm": arm, "batches": []}
            for b in ("batch1", "batch2"):
                bdir = stage_dir / arm / b
                br = load_records(bdir / "records.json")
                bm = load_json(bdir / "run_meta.json", {}) or {}
                bs = summarize_arm(arm, br, [x for x in samples if x["sample_id"] in {r.get("sample_id") for r in br}], {})
                stage_stats["batches"].append({
                    "batch": b, "records_n": len(br), "wall_elapsed_s": bm.get("wall_elapsed_s"),
                    "session_elapsed_mean_s": bs["session_elapsed_mean_s"],
                    "session_elapsed_p50_s": bs["session_elapsed_p50_s"],
                    "session_elapsed_p95_s": bs["session_elapsed_p95_s"],
                    "overall_correct": bs["overall_correct"], "local_correct": bs["local_correct"],
                    "synthesis_completed_n": bs["synthesis_completed_n"],
                    "verdict_validation_failed_n": bs["verdict_validation_failed_n"],
                    "extra_final_only_used_n": bs["extra_final_only_used_n"],
                })
            (stage_dir / arm / "stage_stats.json").write_text(json.dumps(stage_stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            (stage_dir / arm / "stage_stats.md").write_text(
                f"# §14.169 {args.stage} {arm} 阶段统计\n\n" +
                "\n".join(f"- {b['batch']}: records={b['records_n']}, wall={b['wall_elapsed_s']}s, "
                          f"session_mean={b['session_elapsed_mean_s']}s, p50={b['session_elapsed_p50_s']}s, p95={b['session_elapsed_p95_s']}s, "
                          f"O={b['overall_correct']}, L={b['local_correct']}, synth={b['synthesis_completed_n']}, "
                          f"vvf={b['verdict_validation_failed_n']}, extra={b['extra_final_only_used_n']}" for b in stage_stats["batches"]) + "\n",
                encoding="utf-8")
    paired = paired_summary(arm_results[args.arm0], arm_results[args.arm1])
    changed = cases_for_changes(arm_results[args.arm0], arm_results[args.arm1])
    # write per-image csv/json
    per_image = []
    p0 = {x["sample_id"]: x for x in arm_results[args.arm0]["per_image"]}
    p1 = {x["sample_id"]: x for x in arm_results[args.arm1]["per_image"]}
    for s in samples:
        sid = s["sample_id"]
        for arm, r in ((args.arm0, p0[sid]), (args.arm1, p1[sid])):
            row = {"arm": arm}
            row.update({k: v for k, v in r.items() if k not in ("model_calls", "validation_checks", "last_check_checks")})
            per_image.append(row)
    (outdir / "per_image.json").write_text(json.dumps(per_image, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    fieldnames = ["arm", "sample_id", "dataset", "label", "truth_local", "verdict", "local_manipulation",
                  "overall_status", "local_status", "both_correct", "first_tool", "executed_order", "expert_calls", "model_turns",
                  "format_retries", "truncated_calls", "verdict_validation_status", "verdict_validation_failed",
                  "extra_final_only_used", "extra_final_only_status", "local_downgrade",
                  "local_downgrade_classification", "synthesis_status", "elapsed_s", "total_elapsed_s"]
    with (outdir / "per_image.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        for row in per_image:
            out = dict(row)
            out["executed_order"] = "→".join(row.get("executed_order") or [])
            out["local_downgrade_classification"] = row.get("local_downgrade_classification")
            w.writerow(out)
    summary = {
        "schema": "final_validation_14169_analysis/1",
        "stage": args.stage, "generated_at": datetime.now().isoformat(timespec="seconds"),
        "arm0": args.arm0, "arm1": args.arm1, "samples_n": len(samples),
        "arms": {args.arm0: {k: v for k, v in arm_results[args.arm0].items() if k != "per_image"},
                 args.arm1: {k: v for k, v in arm_results[args.arm1].items() if k != "per_image"}},
        "paired": paired,
        "changed_samples_n": len(changed),
        "changed_sample_ids": [x["sample_id"] for x in changed],
        "wall_delta_s": (round(arm_results[args.arm1]["wall_elapsed_s"] - arm_results[args.arm0]["wall_elapsed_s"], 3)
                         if arm_results[args.arm0].get("wall_elapsed_s") is not None and arm_results[args.arm1].get("wall_elapsed_s") is not None else None),
    }
    (outdir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (outdir / "changed_cases.json").write_text(json.dumps(changed, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # markdown report
    L = []
    L.append(f"# §14.169 {args.stage} {args.arm0} vs {args.arm1} 配对分析报告")
    L.append("")
    L.append(f"- 生成时间：{summary['generated_at']}；样本数 {len(samples)}；配对顺序：{args.arm0}（基线） vs {args.arm1}（修复）。")
    L.append(f"- 变样本数：{len(changed)}；变样本：{', '.join(x['sample_id'] for x in changed[:30]) or '无'}")
    L.append("")
    L.append("## 质量指标")
    L.append("")
    L.append("| 指标 | " + args.arm0 + " | " + args.arm1 + " | 差值 |")
    L.append("|---|---:|---:|---:|")
    for k in ("overall_correct", "overall_accuracy", "overall_abstain", "real_fp", "fake_detected",
              "local_correct", "local_accuracy", "edited_detected", "edited_abstain", "unedited_fp",
              "unedited_abstain", "local_abstain", "local_f1", "both_correct",
              "iou_bbox_mean_edited", "iou_mask_mean_edited", "hit_bbox_n"):
        v0 = arm_results[args.arm0].get(k); v1 = arm_results[args.arm1].get(k)
        d = (v1 - v0) if isinstance(v0, (int, float)) and isinstance(v1, (int, float)) else ""
        L.append(f"| {k} | {v0} | {v1} | {d} |")
    L.append("")
    L.append("## 行为/工程指标")
    L.append("")
    L.append("| 指标 | " + args.arm0 + " | " + args.arm1 + " |")
    L.append("|---|---:|---:|")
    for k in ("first_tool_counts", "executed_order_counts", "call_count_dist", "expert_calls_total",
              "expert_calls_mean", "model_turns_mean", "model_turns_p50", "model_turns_p95",
              "format_retries_total", "truncated_calls_total", "verdict_validation_status_counts",
              "verdict_validation_failed_n", "label_conflict_correcting_checks",
              "label_conflict_pending_extra_checks", "extra_final_only_used_n",
              "extra_final_only_resolved_n", "extra_final_only_failed_n",
              "extra_final_only_elapsed_s_total", "local_downgrade_n",
              "local_downgrade_classifications", "synthesis_completed_n", "synthesis_completion_rate"):
        L.append(f"| {k} | {arm_results[args.arm0].get(k)} | {arm_results[args.arm1].get(k)} |")
    L.append("")
    if args.stage == "stage3":
        L.append("## 性能/资源指标")
        L.append("")
        L.append("| 指标 | " + args.arm0 + " | " + args.arm1 + " |")
        L.append("|---|---:|---:|")
        for k in ("wall_elapsed_s", "throughput_sessions_per_s", "throughput_sessions_per_min",
                  "session_elapsed_mean_s", "session_elapsed_p50_s", "session_elapsed_p95_s",
                  "model_call_elapsed_p50_s", "model_call_elapsed_p95_s",
                  "model_call_ttft_p50_s", "model_call_ttft_p95_s", "peak_vram_gb",
                  "validation_final_protocol_calls_n", "validation_final_protocol_elapsed_s_total"):
            L.append(f"| {k} | {arm_results[args.arm0].get(k)} | {arm_results[args.arm1].get(k)} |")
        L.append("")
        L.append("GPU 摘要：")
        L.append("- " + args.arm0 + ": " + json.dumps(arm_results[args.arm0].get("gpu_summary"), ensure_ascii=False))
        L.append("- " + args.arm1 + ": " + json.dumps(arm_results[args.arm1].get("gpu_summary"), ensure_ascii=False))
        L.append("")
    L.append("## 组内配对比较")
    L.append("")
    L.append("| 维度 | both_correct | only_" + args.arm0 + "_correct | only_" + args.arm1 + "_correct | both_incorrect | McNemar exact p |")
    L.append("|---|---:|---:|---:|---:|---:|")
    for k, v in paired.items():
        L.append(f"| {k} | {v['both_correct']} | {v['only_arm0_correct']} | {v['only_arm1_correct']} | {v['both_incorrect']} | {v['mcnemar_exact_p']} |")
    L.append("")
    L.append("## 逐图变化")
    L.append("")
    if not changed:
        L.append("- 无样本在标签、调用路径、轮次、校验/额外轮或 synthesis 状态上发生变化。")
    else:
        L.append("| 样本 | 变化 |")
        L.append("|---|---|")
        for x in changed:
            L.append(f"| {x['sample_id']} | {json.dumps(x['diffs'], ensure_ascii=False)} |")
    L.append("")
    (outdir / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    # detailed cases markdown
    C = [f"# §14.169 {args.stage} 变化样本逐轮案例", ""]
    for x in changed:
        sid = x["sample_id"]
        C.append(f"## {sid}（truth {x['label']}/{x['truth_local']}）")
        C.append(f"- 差异：{json.dumps(x['diffs'], ensure_ascii=False)}")
        for arm in (args.arm0, args.arm1):
            r = p0[sid] if arm == args.arm0 else p1[sid]
            C.append(f"### {arm}")
            C.append(f"- 最终：{r.get('verdict')}/{r.get('local_manipulation')}，校验 {r.get('verdict_validation_status')}，extra {r.get('extra_final_only_used')}/{r.get('extra_final_only_status')}，synthesis {r.get('synthesis_status')}，调用 {r.get('expert_calls')}，轮次 {r.get('model_turns')}，fmt/trunc {r.get('format_retries')}/{r.get('truncated_calls')}")
            for m in r.get("model_calls") or []:
                pv = m.get("parsed_verdict") if isinstance(m.get("parsed_verdict"), dict) else None
                desc = f"{pv.get('verdict')}/{pv.get('local_manipulation')}" if pv else "call/planning"
                raw = str(m.get("raw_output") or "").replace("\n", " ")[:280]
                C.append(f"- turn {m.get('turn')} att {m.get('attempt')} valid={m.get('valid')} fmt={m.get('format_error_code')} parsed={desc} | raw: {raw}…")
            if r.get("validation_checks"):
                C.append(f"- validation_checks: {json.dumps(r['validation_checks'], ensure_ascii=False)[:2000]}")
            if r.get("last_check_checks"):
                C.append(f"- last_check_checks: {json.dumps(r['last_check_checks'], ensure_ascii=False)[:1200]}")
        C.append("")
    (outdir / "cases.md").write_text("\n".join(C) + "\n", encoding="utf-8")
    print(json.dumps({"stage": args.stage, "out": str(outdir), "changed_n": len(changed),
                      "arms": {k: {"O": v["overall_correct"], "L": v["local_correct"],
                                   "TP": v["edited_detected"], "FP": v["unedited_fp"],
                                   "abstain": v["overall_abstain"], "local_abstain": v["local_abstain"],
                                   "both": v["both_correct"], "iou": v["iou_bbox_mean_edited"],
                                   "hit": v["hit_bbox_n"], "calls": v["expert_calls_total"],
                                   "turns": v["model_turns_mean"], "vvf": v["verdict_validation_failed_n"],
                                   "extra": v["extra_final_only_used_n"], "synth": v["synthesis_completed_n"]}
                              for k, v in arm_results.items()}, "paired": paired}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
