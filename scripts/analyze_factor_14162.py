#!/usr/bin/env python3
"""§14.162 factor-run analysis on the volatile subset.

Four configurations:
  T    Transformers original serial (factor/T1..T3)
  V1P  vLLM c1 + Prefix Cache ON (factor/V1P1..3)
  B    vLLM c4 + Prefix Cache ON (reused B1..B3, filtered to subset)
  V4N  vLLM c4 + Prefix Cache OFF (factor/V4N1..3)
Separates backend numeric path, prefix cache, and concurrency/batch scheduling.
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from analyze_stability_14162 import (  # noqa: E402
    _first_divergence, _order, _parse_server_log, _prefix_stats, _record_signature,
    _scheduler_summary, _trace, normalize_tool,
)

EXP = ROOT / "sft_data/inference_acceleration_14162_20261221"
OUT = EXP / "analysis/factor"

CONFIGS = {
    "T_serial": ["factor/T1", "factor/T2", "factor/T3"],
    "V1P_c1_pc_on": ["factor/V1P1", "factor/V1P2", "factor/V1P3"],
    "B_c4_pc_on": ["B1", "B2", "B3"],
    "V4N_c4_pc_off": ["factor/V4N1", "factor/V4N2", "factor/V4N3"],
}


def _now():
    return datetime.now().isoformat(timespec="seconds")


def _load_json(p, default=None):
    p = Path(p)
    if not p.exists():
        return default
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


def _load_jsonl(p):
    p = Path(p)
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except Exception:  # noqa: BLE001
                pass
    return out


def _load_config_rounds(exp: Path, dirs, subset_ids):
    rounds = []
    for rel in dirs:
        d = exp / rel
        if not d.exists():
            continue
        recs = _load_json(d / "records.json", []) or []
        filtered = [r for r in recs if r.get("sample_id") in subset_ids]
        gm = _load_json(d / "group_meta.json", {}) or {}
        rm = _load_json(d / "run_meta.json", {}) or {}
        rounds.append({
            "name": rel, "dir": d, "records": filtered,
            "by_id": {r["sample_id"]: r for r in filtered},
            "traces": {r["sample_id"]: _trace(r) for r in filtered},
            "group_meta": gm, "run_meta": rm,
            "present": len(filtered) == len(subset_ids),
        })
    return rounds


def _pair_first(ta, tb):
    if not ta or not tb:
        return None
    return _first_divergence(ta, tb)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", type=Path, default=EXP)
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()
    exp = args.exp.resolve()
    outdir = args.out.resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    vm = _load_json(exp / "factor/volatile_manifest.json", {}) or {}
    samples = vm.get("samples") or []
    subset_ids = [s["sample_id"] for s in samples]
    subset_set = set(subset_ids)
    by_sample = {s["sample_id"]: s for s in samples}

    config_rounds = {}
    for cfg, dirs in CONFIGS.items():
        config_rounds[cfg] = _load_config_rounds(exp, dirs, subset_set)

    # ---- per-round info, metrics, scheduling ----
    round_info = {}
    for cfg, rounds in config_rounds.items():
        lst = []
        for i, r in enumerate(rounds, 1):
            if not r["present"]:
                lst.append({"repeat": i, "name": r["name"], "present": False,
                            "records_n": len(r["records"])})
                continue
            gm = r["group_meta"] or {}
            rm = r["run_meta"] or {}
            perf = _load_jsonl(r["dir"] / "perf_calls.jsonl")
            calls = [x for x in perf if x.get("schema") == "perf_call_14156/1"]
            entry = {
                "repeat": i, "name": r["name"], "present": True,
                "records_n": len(r["records"]),
                "config": {
                    "runtime": rm.get("runtime") or gm.get("runtime") or cfg,
                    "concurrency": rm.get("concurrency") if rm.get("concurrency") is not None else gm.get("concurrency"),
                    "seed": rm.get("seed", gm.get("seed")),
                    "enable_prefix_caching": rm.get("enable_prefix_caching", gm.get("enable_prefix_caching")),
                },
                "timing": {
                    "cold_start_s": gm.get("cold_start_s") or rm.get("server_startup_s"),
                    "service_wall_s": gm.get("service_wall_s"),
                    "total_wall_s": gm.get("total_wall_s") or rm.get("wall_elapsed_s"),
                    "batch_elapsed_s": gm.get("batch_elapsed_s") or rm.get("wall_elapsed_s"),
                },
                "calls_n": len(calls),
                "generated_tokens_sum": sum(int(c.get("generated_tokens") or 0) for c in calls),
                "input_tokens_sum": sum(int(c.get("input_tokens") or 0) for c in calls),
                "session_elapsed_s_mean": round(statistics.mean(
                    [float(x.get("elapsed_s") or 0) for x in r["records"]]), 3),
                "session_elapsed_s_max": round(max(
                    [float(x.get("elapsed_s") or 0) for x in r["records"]]), 3),
            }
            if (r["dir"] / "perf_calls.jsonl").exists():
                sched = _scheduler_summary(r["dir"], gm)
                entry["scheduler"] = {k: v for k, v in sched.items()
                                      if k != "submission_sequence"}
                entry["prefix_cache"] = _prefix_stats(calls, gm)
            if (r["dir"] / "vllm_server.log").exists():
                entry["server_log"] = _parse_server_log(r["dir"] / "vllm_server.log")
            lst.append(entry)
        round_info[cfg] = lst

    # ---- per sample x config repeat signatures ----
    rows = []
    for sid in subset_ids:
        s = by_sample[sid]
        row = {
            "sample_id": sid, "dataset": s.get("dataset"), "label": s.get("label"),
            "local_truth": s.get("local_manipulation"),
        }
        for cfg, rounds in config_rounds.items():
            sigs = []
            traces = []
            for r in rounds:
                if sid in r["by_id"]:
                    sig = _record_signature(r["by_id"][sid], r["traces"].get(sid) or {})
                    sig["trace"] = r["traces"].get(sid) or {}
                    sig["rep_name"] = r["name"]
                    sigs.append(sig)
                    traces.append(r["traces"].get(sid) or {})
                else:
                    sigs.append(None)
                    traces.append(None)
            valid = [x for x in sigs if x]
            row[f"{cfg}_repeats_n"] = len(valid)
            row[f"{cfg}_labels"] = [f"{x['verdict']}/{x['local']}" for x in valid]
            row[f"{cfg}_orders"] = [">".join(x["order"]) for x in valid]
            row[f"{cfg}_bboxes"] = [json.dumps(x["bboxes"]) for x in valid]
            row[f"{cfg}_label_distinct"] = len({(x["verdict"], x["local"]) for x in valid})
            row[f"{cfg}_order_distinct"] = len({tuple(x["order"]) for x in valid})
            row[f"{cfg}_bbox_distinct"] = len({tuple(tuple(b) for b in x["bboxes"]) for x in valid})
            row[f"{cfg}_label_consistent"] = row[f"{cfg}_label_distinct"] == 1 and len(valid) > 0
            row[f"{cfg}_order_consistent"] = row[f"{cfg}_order_distinct"] == 1 and len(valid) > 0
            row[f"{cfg}_bbox_consistent"] = row[f"{cfg}_bbox_distinct"] == 1 and len(valid) > 0
            # raw output equality across repeats
            outs = []
            for t in traces:
                if not t:
                    continue
                mcs = (t.get("metadata") or {}).get("model_calls") or []
                outs.append([(m.get("raw_output") or "", bool(m.get("valid")),
                              m.get("format_error")) for m in mcs])
            row[f"{cfg}_raw_all_equal"] = (len(outs) >= 2 and all(x == outs[0] for x in outs[1:]))
            row[f"{cfg}_raw_equal_pairs"] = (
                f"{sum(1 for i in range(len(outs)) for j in range(i+1,len(outs)) if outs[i]==outs[j])}/"
                f"{len(outs)*(len(outs)-1)//2}" if len(outs) >= 2 else "NA")
            # correctness per repeat
            row[f"{cfg}_overall_ok_n"] = sum(1 for x in valid if x["verdict"] == s.get("label"))
            row[f"{cfg}_local_ok_n"] = sum(1 for x in valid if x["local"] == s.get("local_manipulation"))
            row[f"{cfg}_joint_ok_n"] = sum(1 for x in valid if x["verdict"] == s.get("label") and x["local"] == s.get("local_manipulation"))
            row[f"{cfg}_pim_flags"] = [x["pim_called"] for x in valid]
            row[f"{cfg}_turns"] = [x["model_turns"] for x in valid]
            row[f"{cfg}_retries"] = [x["format_retries"] for x in valid]
            row[f"{cfg}_truncs"] = [x["truncated_calls"] for x in valid]
            row[f"{cfg}_evidence"] = [x["evidence_check_status"] for x in valid]
            row[f"{cfg}_synthesis"] = [x["synthesis_status"] for x in valid]
            # representative first repeat raw output comparisons later
        rows.append(row)

    # ---- aggregate per config ----
    config_summary = {}
    for cfg, rounds in config_rounds.items():
        sigs_all = []
        for r in rounds:
            for rec in r["records"]:
                sigs_all.append(_record_signature(rec, r["traces"].get(rec["sample_id"]) or {}))
        # repeat stability per sample
        sample_stability = []
        for row in rows:
            sample_stability.append({
                "sample_id": row["sample_id"],
                "repeats_n": row[f"{cfg}_repeats_n"],
                "labels": row[f"{cfg}_labels"],
                "label_consistent": row[f"{cfg}_label_consistent"],
                "order_consistent": row[f"{cfg}_order_consistent"],
                "bbox_consistent": row[f"{cfg}_bbox_consistent"],
                "raw_all_equal": row[f"{cfg}_raw_all_equal"],
                "raw_equal_pairs": row[f"{cfg}_raw_equal_pairs"],
                "overall_ok_n": row[f"{cfg}_overall_ok_n"],
                "local_ok_n": row[f"{cfg}_local_ok_n"],
                "joint_ok_n": row[f"{cfg}_joint_ok_n"],
            })
        present_rounds = [x for x in round_info[cfg] if x.get("present")]
        # first-round config-level label distribution
        first_round = rounds[0] if rounds else None
        labels = Counter()
        if first_round:
            for rec in first_round["records"]:
                labels[f"{rec.get('verdict')}/{rec.get('local_manipulation')}"] += 1
        config_summary[cfg] = {
            "rounds_n": len(rounds),
            "rounds_present_n": len(present_rounds),
            "records_total": len(sigs_all),
            "records_per_round": [len(r["records"]) for r in rounds],
            "samples_label_consistent_n": sum(1 for x in sample_stability if x["label_consistent"]),
            "samples_order_consistent_n": sum(1 for x in sample_stability if x["order_consistent"]),
            "samples_bbox_consistent_n": sum(1 for x in sample_stability if x["bbox_consistent"]),
            "samples_raw_all_equal_n": sum(1 for x in sample_stability if x["raw_all_equal"]),
            "per_sample": sample_stability,
            "overall_ok_total": sum(x["overall_ok_n"] for x in sample_stability),
            "local_ok_total": sum(x["local_ok_n"] for x in sample_stability),
            "joint_ok_total": sum(x["joint_ok_n"] for x in sample_stability),
            "records_total_for_accuracy": sum(x["repeats_n"] for x in sample_stability),
            "first_round_label_counts": dict(labels),
            "rounds": present_rounds,
        }

    # ---- pairwise config comparisons on samples ----
    pair_names = [
        ("T_serial", "V1P_c1_pc_on", "backend_T_vs_V1P"),
        ("B_c4_pc_on", "V4N_c4_pc_off", "prefix_c4_on_vs_off"),
        ("V1P_c1_pc_on", "B_c4_pc_on", "concurrency_c1_vs_c4_on"),
        ("V1P_c1_pc_on", "V4N_c4_pc_off", "both_backend_and_concurrency"),
        ("T_serial", "B_c4_pc_on", "backend_T_vs_B_c4"),
    ]
    pair_summary = {}
    pair_samples = []
    for ca, cb, pname in pair_names:
        label_same = order_same = bbox_same = 0
        raw_first_same = 0
        first_diff_call_hist = Counter()
        prompt_eq = Counter()
        per_sample = []
        for sid in subset_ids:
            # use first present repeat from each config
            sigs_a, tr_a = None, None
            sigs_b, tr_b = None, None
            for r in config_rounds[ca]:
                if sid in r["by_id"]:
                    sigs_a = _record_signature(r["by_id"][sid], r["traces"].get(sid) or {})
                    tr_a = r["traces"].get(sid) or {}
                    break
            for r in config_rounds[cb]:
                if sid in r["by_id"]:
                    sigs_b = _record_signature(r["by_id"][sid], r["traces"].get(sid) or {})
                    tr_b = r["traces"].get(sid) or {}
                    break
            if sigs_a is None or sigs_b is None:
                per_sample.append({"sample_id": sid, "present": False})
                continue
            lsame = (sigs_a["verdict"], sigs_a["local"]) == (sigs_b["verdict"], sigs_b["local"])
            osame = sigs_a["order"] == sigs_b["order"]
            bsame = sigs_a["bboxes"] == sigs_b["bboxes"]
            label_same += int(lsame)
            order_same += int(osame)
            bbox_same += int(bsame)
            fd = _pair_first(tr_a, tr_b)
            raw_same = bool(fd and fd.get("all_raw_equal"))
            raw_first_same += int(raw_same)
            if fd:
                fi = fd.get("first_diff_call_index")
                if fi is not None:
                    first_diff_call_hist[str(fi)] += 1
                if fd.get("prompt_sha_equal") is not None:
                    prompt_eq[str(fd.get("prompt_sha_equal"))] += 1
            per_sample.append({
                "sample_id": sid, "present": True,
                "a_label": f"{sigs_a['verdict']}/{sigs_a['local']}",
                "b_label": f"{sigs_b['verdict']}/{sigs_b['local']}",
                "label_same": lsame, "order_same": osame, "bbox_same": bsame,
                "a_order": sigs_a["order"], "b_order": sigs_b["order"],
                "a_bboxes": sigs_a["bboxes"], "b_bboxes": sigs_b["bboxes"],
                "raw_all_equal": raw_same,
                "first_diff": fd,
            })
            pair_samples.append({"pair": pname, "sample_id": sid,
                                 "a_label": f"{sigs_a['verdict']}/{sigs_a['local']}",
                                 "b_label": f"{sigs_b['verdict']}/{sigs_b['local']}",
                                 "label_same": lsame, "order_same": osame,
                                 "bbox_same": bsame, "raw_all_equal": raw_same,
                                 "first_diff_call_index": (fd or {}).get("first_diff_call_index")})
        pair_summary[pname] = {
            "config_a": ca, "config_b": cb, "samples_n": len(subset_ids),
            "label_same_n": label_same, "label_same_rate": round(label_same / len(subset_ids), 4),
            "order_same_n": order_same, "bbox_same_n": bbox_same,
            "raw_all_equal_n": raw_first_same,
            "first_diff_call_hist": dict(first_diff_call_hist),
            "prompt_sha_equal_counts": dict(prompt_eq),
            "per_sample": per_sample,
        }

    summary = {
        "schema": "inference_accel_162_factor_analysis/1",
        "generated_at": _now(),
        "manifest": str(exp / "factor/volatile_manifest.json"),
        "subset_ids": subset_ids,
        "configs": config_summary,
        "pair_comparisons": pair_summary,
        "per_sample": rows,
        "note": ("B_c4_pc_on is reused from B1-B3 on the full 40-image diagnostic schedule; "
                 "T/V1P/V4N ran on the 5-image subset sequentially/concurrently in factor/. "
                 "Thus c4-on vs c4-off also differs in surrounding batch composition, "
                 "while T vs V1P and repeat stability isolate backend/nondeterminism."),
    }
    (outdir / "factor_analysis.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # CSV per sample x config summary
    csv_cols = ["sample_id", "dataset", "label", "local_truth"]
    for cfg in CONFIGS:
        csv_cols += [f"{cfg}_labels", f"{cfg}_label_consistent", f"{cfg}_order_consistent",
                     f"{cfg}_bbox_consistent", f"{cfg}_raw_all_equal",
                     f"{cfg}_overall_ok_n", f"{cfg}_local_ok_n", f"{cfg}_joint_ok_n"]
    with (outdir / "factor_per_sample.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=csv_cols, extrasaction="ignore")
        w.writeheader()
        for row in rows:
            w.writerow({k: ("|".join(v) if isinstance(v, list) else v)
                        for k, v in row.items() if k in csv_cols})
    # raw divergence details
    (outdir / "factor_pair_divergence.json").write_text(
        json.dumps(pair_summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # ---- Markdown report ----
    lines = [
        "# §14.162 波动子集四配置重复推理分析", "",
        f"生成时间：{_now()}；子集 {len(subset_ids)} 张：" + ", ".join(f"`{x}`" for x in subset_ids), "",
        "## 1. 配置与每轮运行", "",
        "| config | repeat | present | runtime | conc | seed | prefix | cold s | service s | total/batch s | calls | gen tok | session mean/max s | scheduler | prefix hit | KV max |",
        "|---|---:|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---|---|---|---:|",
    ]
    for cfg in CONFIGS:
        for x in round_info[cfg]:
            if not x.get("present"):
                lines.append(f"| {cfg} | {x.get('repeat')} | False | | | | | | | | | | | | | |")
                continue
            t = x.get("timing", {}); c = x.get("config", {})
            sc = x.get("scheduler") or {}
            pc = x.get("prefix_cache") or {}
            sl = x.get("server_log") or {}
            sched_s = (f"maxreq={sc.get('max_concurrent_requests')},maxsess={sc.get('max_concurrent_sessions')},"
                       f"meanreq={sc.get('time_weighted_mean_requests')},overlap_req={sc.get('requests_with_overlap_n')}/{sc.get('submissions_n')}"
                       if sc and sc.get("submissions_n") else "-")
            prefix_s = (f"{(pc.get('all') or {}).get('hit_ratio')} "
                        f"({(pc.get('all') or {}).get('cached_tokens')}/{(pc.get('all') or {}).get('prompt_tokens')})"
                        if (pc and c.get('enable_prefix_caching')) else "-")
            lines.append(
                f"| {cfg} | {x['repeat']} | True | {c.get('runtime')} | {c.get('concurrency')} | "
                f"{c.get('seed')} | {c.get('enable_prefix_caching')} | {t.get('cold_start_s')} | "
                f"{t.get('service_wall_s')} | {t.get('total_wall_s') or t.get('batch_elapsed_s')} | "
                f"{x.get('calls_n')} | {x.get('generated_tokens_sum')} | "
                f"{x.get('session_elapsed_s_mean')}/{x.get('session_elapsed_s_max')} | "
                f"{sched_s} | {prefix_s} | {sl.get('kv_pct_max')} |")
    lines += ["", "## 2. 各配置重复稳定性与正确数", "",
              "| config | samples label-consistent | order-consistent | bbox-consistent | raw-all-equal | overall ok (n/total) | local ok | joint ok |",
              "|---|---:|---:|---:|---:|---|---:|---:|---:|"]
    for cfg in CONFIGS:
        c = config_summary[cfg]
        lines.append(
            f"| {cfg} | {c['samples_label_consistent_n']}/{len(subset_ids)} | "
            f"{c['samples_order_consistent_n']}/{len(subset_ids)} | "
            f"{c['samples_bbox_consistent_n']}/{len(subset_ids)} | "
            f"{c['samples_raw_all_equal_n']}/{len(subset_ids)} | "
            f"{c['overall_ok_total']}/{c['records_total_for_accuracy']} | "
            f"{c['local_ok_total']}/{c['records_total_for_accuracy']} | "
            f"{c['joint_ok_total']}/{c['records_total_for_accuracy']} |")
    lines += ["", "## 3. 逐样本各配置重复结果", "",
              "| sample_id | config | labels (3 repeats) | order distinct | bbox distinct | raw all equal | ok overall/local/joint |",
              "|---|---|---|---:|---:|---|---|"]
    for row in rows:
        for cfg in CONFIGS:
            lines.append(
                f"| `{row['sample_id']}` | {cfg} | {' ; '.join(row.get(f'{cfg}_labels') or [])} | "
                f"{row.get(f'{cfg}_order_distinct')} | {row.get(f'{cfg}_bbox_distinct')} | "
                f"{row.get(f'{cfg}_raw_all_equal')} ({row.get(f'{cfg}_raw_equal_pairs')}) | "
                f"{row.get(f'{cfg}_overall_ok_n')}/{row.get(f'{cfg}_local_ok_n')}/{row.get(f'{cfg}_joint_ok_n')} |")
    lines += ["", "## 4. 配置成对比较（每样本取该配置首个可用重复）", "",
              "| comparison | A→B | label same | order same | bbox same | raw all equal | first-diff call hist | prompt equal |",
              "|---|---|---:|---:|---:|---:|---|---|"]
    for pname, p in pair_summary.items():
        lines.append(
            f"| {pname} | {p['config_a']}→{p['config_b']} | {p['label_same_n']}/{p['samples_n']} | "
            f"{p['order_same_n']}/{p['samples_n']} | {p['bbox_same_n']}/{p['samples_n']} | "
            f"{p['raw_all_equal_n']}/{p['samples_n']} | {p['first_diff_call_hist']} | "
            f"{p['prompt_sha_equal_counts']} |")
    lines += ["", "## 5. 解释要点（自动生成摘要）", ""]
    for cfg in CONFIGS:
        c = config_summary[cfg]
        lines.append(f"- **{cfg}**：标签一致 {c['samples_label_consistent_n']}/5，顺序一致 {c['samples_order_consistent_n']}/5，"
                     f"bbox一致 {c['samples_bbox_consistent_n']}/5，原始输出各重复全同 {c['samples_raw_all_equal_n']}/5；"
                     f"overall/local/joint 正确数 {c['overall_ok_total']}/{c['local_ok_total']}/{c['joint_ok_total']} "
                     f"(共 {c['records_total_for_accuracy']} 次)。")
    for pname, p in pair_summary.items():
        lines.append(f"- **{pname}**：标签相同 {p['label_same_n']}/5，顺序相同 {p['order_same_n']}/5，"
                     f"bbox相同 {p['bbox_same_n']}/5，原始输出全同 {p['raw_all_equal_n']}/5，"
                     f"首处分歧call分布 {p['first_diff_call_hist']}。")
    (outdir / "factor_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"outdir": str(outdir), "configs": list(configs_done := [k for k in CONFIGS])}, ensure_ascii=False))


if __name__ == "__main__":
    main()
