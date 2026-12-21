#!/usr/bin/env python3
"""§14.166 progress updater: writes progress.md/json, stage_stats.csv/json and
phase horizontal comparison from completed/partial batch records."""
from __future__ import annotations

import argparse
import csv
import json
import math
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_EXP = ROOT / "sft_data/inference_acceleration_14166_20261221"
GROUPS = ("A", "C", "D")
BATCHES = (1, 2, 3, 4)
# empirical per-image seconds from §14.165 (A/Cmean/D1) used only for ETA before/other groups
ETA_PER_IMAGE_S = {"A": 74.25, "C": 18.96, "D": 41.55}


def now_iso():
    return datetime.now().isoformat(timespec="seconds")


def load_json(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


def load_jsonl(path):
    p = Path(path)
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


def batch_records(out: Path):
    recs = load_json(out / "records.json")
    if isinstance(recs, list) and recs:
        return recs
    recs = load_jsonl(out / "records.jsonl")
    by = {r.get("sample_id"): r for r in recs if r.get("sample_id")}
    return list(by.values())


def batch_stats(out: Path, samples_by_id: dict, expected_ids: list[str]) -> dict:
    recs = batch_records(out)
    by = {r.get("sample_id"): r for r in recs if r.get("sample_id") in samples_by_id}
    recs = [by[sid] for sid in expected_ids if sid in by]
    fails = load_json(out / "failures.json") or []
    run_meta = load_json(out / "run_meta.json") or {}
    gpu = load_json(out / "gpu_summary.json") or (run_meta.get("gpu_summary") or {})
    n = len(recs)
    correct = abstain = 0
    local_correct = local_abstain = 0
    edited_n = unedited_n = tp = fp = edited_abs = unedited_abs = 0
    calls = turns = 0
    elapsed = []
    for r in recs:
        s = samples_by_id.get(r.get("sample_id"), {})
        truth = s.get("label")
        tl = s.get("local_manipulation")
        v = r.get("verdict")
        lv = r.get("local_manipulation")
        if v in ("Real", "Fake") and v == truth:
            correct += 1
        if v not in ("Real", "Fake"):
            abstain += 1
        if lv == tl and lv in ("Tampered", "Not tampered"):
            local_correct += 1
        if lv == "Uncertain":
            local_abstain += 1
        if tl == "Tampered":
            edited_n += 1
            if lv == "Tampered":
                tp += 1
            if lv == "Uncertain":
                edited_abs += 1
        else:
            unedited_n += 1
            if lv == "Tampered":
                fp += 1
            if lv == "Uncertain":
                unedited_abs += 1
        calls += int(r.get("expert_calls") or len(r.get("executed_order") or []))
        turns += int(r.get("model_turns") or 0)
        try:
            elapsed.append(float(r.get("elapsed_s") or 0.0))
        except Exception:  # noqa: BLE001
            pass
    # prefix cache client hit ratio from perf_calls
    calls_ev = [e for e in load_jsonl(out / "perf_calls.jsonl")
                if e.get("schema") == "perf_call_14156/1"]
    prompt_tok = sum(int(e.get("input_tokens") or 0) for e in calls_ev)
    cached_tok = sum(int(e.get("vllm_cached_prompt_tokens") or 0) for e in calls_ev)
    return {
        "n_expected": len(expected_ids), "n_records": n, "n_failures": len(fails),
        "overall_correct": correct,
        "overall_accuracy": round(correct / n, 4) if n else None,
        "overall_abstain": abstain,
        "overall_abstain_rate": round(abstain / n, 4) if n else None,
        "local_correct": local_correct,
        "local_accuracy": round(local_correct / n, 4) if n else None,
        "local_tampered_detected": tp, "edited_n": edited_n,
        "local_tp_rate": round(tp / edited_n, 4) if edited_n else None,
        "local_fp": fp, "unedited_n": unedited_n,
        "local_fp_rate": round(fp / unedited_n, 4) if unedited_n else None,
        "local_abstain": local_abstain, "edited_abstain": edited_abs,
        "unedited_abstain": unedited_abs,
        "avg_expert_calls": round(calls / n, 3) if n else None,
        "avg_model_turns": round(turns / n, 3) if n else None,
        "elapsed_mean_s": round(sum(elapsed) / len(elapsed), 3) if elapsed else None,
        "elapsed_sum_s": round(sum(elapsed), 3) if elapsed else None,
        "wall_elapsed_s": run_meta.get("wall_elapsed_s"),
        "gpu_util_mean": gpu.get("gpu_util_mean"),
        "gpu_mem_used_mb_max": gpu.get("mem_used_mb_max"),
        "prefix_cache_hit_ratio_client": round(cached_tok / prompt_tok, 4) if prompt_tok else None,
        "perf_calls_n": len(calls_ev),
        "failures": fails[:3],
        "partial_live": not (out / "records.json").exists(),
    }


def summarize_eta(exp: Path, stats_by_group_batch: dict, samples_by_id: dict):
    completed = 0
    total = len(samples_by_id) * len(GROUPS)
    eta = 0.0
    active_group = None
    for g in GROUPS:
        g_done_batches = []
        for b in BATCHES:
            st = stats_by_group_batch.get(g, {}).get(b)
            if st and st["n_records"] >= st["n_expected"] and st["n_failures"] == 0:
                completed += st["n_records"]
                g_done_batches.append(b)
        # remaining in group
        rem_records = 0
        obs_elapsed = []
        for b in BATCHES:
            st = stats_by_group_batch.get(g, {}).get(b)
            if not st:
                # check manifest exists
                rem_records += 50
                continue
            rem_records += max(0, st["n_expected"] - st["n_records"])
            if st.get("n_records"):
                obs_elapsed.append(st.get("elapsed_sum_s") or (st.get("elapsed_mean_s") or 0) * st["n_records"])
        if rem_records > 0:
            # partial batches already have elapsed; completed batches don't consume remaining eta
            # expected per image: use observed mean for this group if available
            if obs_elapsed and sum(obs_elapsed) > 0:
                n_obs = sum((stats_by_group_batch.get(g, {}).get(b) or {}).get("n_records", 0) for b in BATCHES)
                per = sum(obs_elapsed) / max(1, n_obs)
            else:
                per = ETA_PER_IMAGE_S[g]
            eta += rem_records * per
            active_group = active_group or g
    return completed, total, round(eta, 1), active_group


def update_progress(exp: Path):
    exp = Path(exp)
    payload = load_json(exp / "samples_200.json") or {}
    samples = payload.get("samples") or []
    samples_by_id = {s["sample_id"]: s for s in samples}
    # expected ids per batch
    expected = {}
    for b in BATCHES:
        mf = load_json(exp / f"samples_batch{b}.json") or {}
        expected[b] = [s["sample_id"] for s in (mf.get("samples") or [])]
    stats_by_group_batch = {}
    events = []
    for g in GROUPS:
        stats_by_group_batch[g] = {}
        for b in BATCHES:
            out = exp / g / f"batch{b}"
            if not out.exists():
                continue
            if not ((out / "records.json").exists() or (out / "records.jsonl").exists()
                    or (out / "run_meta.json").exists()):
                continue
            st = batch_stats(out, samples_by_id, expected[b])
            # skip empty placeholder dirs
            if st["n_records"] == 0 and not st["n_failures"] and not (out / "run_meta.json").exists():
                continue
            st.update({"group": g, "batch": b})
            stats_by_group_batch[g][b] = st

    completed, total, eta_s, active_group = summarize_eta(exp, stats_by_group_batch, samples_by_id)
    # group summaries
    group_summary = {}
    for g in GROUPS:
        recs = []
        for b in BATCHES:
            out = exp / g / f"batch{b}"
            if not out.exists():
                continue
            if not ((out / "records.json").exists() or (out / "records.jsonl").exists()):
                continue
            recs.extend(batch_records(out))
        by = {r.get("sample_id"): r for r in recs if r.get("sample_id") in samples_by_id}
        ordered = []
        for b in BATCHES:
            for sid in expected[b]:
                if sid in by:
                    ordered.append(by[sid])
        # reuse stats on ordered subset by creating temp? compute inline
        n = len(ordered)
        correct = sum(1 for r in ordered if r.get("verdict") == samples_by_id[r["sample_id"]]["label"]
                      and r.get("verdict") in ("Real", "Fake"))
        abstain = sum(1 for r in ordered if r.get("verdict") not in ("Real", "Fake"))
        lc = sum(1 for r in ordered if r.get("local_manipulation") == samples_by_id[r["sample_id"]]["local_manipulation"]
                 and r.get("local_manipulation") in ("Tampered", "Not tampered"))
        # reuse detailed for TP/FP
        tp = fp = ed = uned = la = 0
        for r in ordered:
            tl = samples_by_id[r["sample_id"]]["local_manipulation"]
            lv = r.get("local_manipulation")
            if lv == "Uncertain": la += 1
            if tl == "Tampered":
                ed += 1
                tp += int(lv == "Tampered")
            else:
                uned += 1
                fp += int(lv == "Tampered")
        group_meta = load_json(exp / g / "group_meta.json") or {}
        gs = {
            "n_records": n, "overall_correct": correct,
            "overall_accuracy": round(correct / n, 4) if n else None,
            "overall_abstain": abstain,
            "local_correct": lc, "local_accuracy": round(lc / n, 4) if n else None,
            "local_tampered_detected": tp, "edited_n": ed,
            "local_fp": fp, "unedited_n": uned, "local_abstain": la,
            "avg_expert_calls": round(sum(int(r.get("expert_calls") or 0) for r in ordered) / n, 3) if n else None,
            "avg_model_turns": round(sum(int(r.get("model_turns") or 0) for r in ordered) / n, 3) if n else None,
            "elapsed_mean_s": round(sum(float(r.get("elapsed_s") or 0) for r in ordered) / n, 3) if n else None,
            "elapsed_sum_s": round(sum(float(r.get("elapsed_s") or 0) for r in ordered), 3) if n else None,
            "total_wall_s": group_meta.get("total_wall_s"),
            "batch_wall_s": group_meta.get("batch_wall_s"),
            "cold_start_s": group_meta.get("cold_start_s"),
            "model_load_s": group_meta.get("model_load_s"),
            "gpu_summary": group_meta.get("gpu_summary_full_group"),
            "status": group_meta.get("status") or ("running" if n or any(stats_by_group_batch[g].values()) else "pending"),
        }
        group_summary[g] = gs

    # rows for CSV/JSON
    rows = []
    for g in GROUPS:
        for b in BATCHES:
            st = stats_by_group_batch.get(g, {}).get(b)
            if st:
                rows.append(st)
    # cumulative stage rows appended as stage="group_total"
    for g in GROUPS:
        gs = group_summary[g]
        if gs["n_records"]:
            row = {"group": g, "batch": "total", **{k: v for k, v in gs.items()
                                                     if k not in ("gpu_summary",)}}
            rows.append(row)

    progress_data = {
        "schema": "inference_accel_166_progress/1",
        "generated_at": now_iso(),
        "sessions_completed": completed,
        "sessions_target": total,
        "sessions_remaining": total - completed,
        "eta_seconds": eta_s,
        "eta_human": f"{eta_s/3600:.2f}h",
        "active_group": active_group,
        "groups": group_summary,
        "batches": {f"{g}/batch{b}": stats_by_group_batch[g][b]
                    for g in GROUPS for b in BATCHES if b in stats_by_group_batch[g]},
    }
    (exp / "progress.json").write_text(json.dumps(progress_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # stage stats JSON/CSV
    (exp / "stage_stats.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    cols = ["group", "batch", "n_expected", "n_records", "n_failures",
            "overall_correct", "overall_accuracy", "overall_abstain", "overall_abstain_rate",
            "local_correct", "local_accuracy", "local_tampered_detected", "edited_n", "local_tp_rate",
            "local_fp", "unedited_n", "local_fp_rate", "local_abstain", "edited_abstain", "unedited_abstain",
            "avg_expert_calls", "avg_model_turns", "elapsed_mean_s", "elapsed_sum_s",
            "wall_elapsed_s", "gpu_util_mean", "gpu_mem_used_mb_max",
            "prefix_cache_hit_ratio_client", "total_wall_s", "batch_wall_s", "cold_start_s", "model_load_s"]
    with (exp / "stage_stats.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)

    # progress.md
    lines = []
    lines.append("# §14.166 修复AD-1后原200图 A/C/D 深判实验进度")
    lines.append("")
    lines.append(f"- 生成时间：{progress_data['generated_at']}")
    lines.append(f"- 累计完成：**{completed}/{total}** 次完整深判会话；剩余 {total-completed}；预计剩余时间约 **{eta_s/3600:.2f} h**（按当前组已观测单图均值及§14.165每图预算估算，仅参考）")
    lines.append(f"- 批次顺序：A1–A4 → C1–C4 → D1–D4（每批固定50张，原§14.142清单/顺序，batch1=1–50…batch4=151–200）")
    lines.append("- 注意：以下进度统计以当前已完成records为分母；正式最终对比统一以200张为分母并在 EXPERIMENT_REPORT.md 给出完整指标。")
    lines.append("")
    lines.append("## 各组累计")
    lines.append("")
    lines.append("| 组 | 状态 | 完成/目标 | 总体正确/率 | 总体弃权 | 局部正确/率 | 编辑检出/编辑 | 未编辑FP/未编辑 | 局部弃权 | 平均专家调用 | 平均轮次 | 会话均值s | 总墙钟s | 批墙钟s | 冷启动s | 模型加载s | GPU均值%/峰值MB |")
    lines.append("|---|---|---:|---|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|")
    for g in GROUPS:
        gs = group_summary[g]
        gpu = gs.get("gpu_summary") or {}
        lines.append(
            f"| {g} | {gs['status']} | {gs['n_records']}/200 | "
            f"{gs['overall_correct']}/{gs['overall_accuracy']} | {gs['overall_abstain']} | "
            f"{gs['local_correct']}/{gs['local_accuracy']} | {gs['local_tampered_detected']}/{gs['edited_n']} | "
            f"{gs['local_fp']}/{gs['unedited_n']} | {gs['local_abstain']} | "
            f"{gs['avg_expert_calls']} | {gs['avg_model_turns']} | {gs['elapsed_mean_s']} | "
            f"{gs['total_wall_s']} | {gs['batch_wall_s']} | {gs['cold_start_s']} | {gs['model_load_s']} | "
            f"{gpu.get('gpu_util_mean')}/{gpu.get('mem_used_mb_max')} |")
    lines.append("")
    lines.append("## 批次阶段统计")
    lines.append("")
    lines.append("| 组/批 | 完成/目标 | 失败 | 总体正确/率 | 弃权 | 局部正确/率 | 编辑检出 | 未编辑FP | 局部弃权 | 平均调用 | 平均轮次 | 会话均值s | 墙钟s | GPU%/峰值MB | Prefix命中 |")
    lines.append("|---|---:|---:|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---|---:|")
    for g in GROUPS:
        for b in BATCHES:
            st = stats_by_group_batch.get(g, {}).get(b)
            if not st:
                continue
            lines.append(
                f"| {g}{b} | {st['n_records']}/{st['n_expected']} | {st['n_failures']} | "
                f"{st['overall_correct']}/{st['overall_accuracy']} | {st['overall_abstain']} | "
                f"{st['local_correct']}/{st['local_accuracy']} | "
                f"{st['local_tampered_detected']}/{st['edited_n']} | {st['local_fp']}/{st['unedited_n']} | "
                f"{st['local_abstain']} | {st['avg_expert_calls']} | {st['avg_model_turns']} | "
                f"{st['elapsed_mean_s']} | {st['wall_elapsed_s']} | "
                f"{st['gpu_util_mean']}/{st['gpu_mem_used_mb_max']} | {st['prefix_cache_hit_ratio_client']} |")
    lines.append("")
    lines.append("## 同批次阶段横向比较（已完成该批的组）")
    lines.append("")
    for b in BATCHES:
        present = [g for g in GROUPS if stats_by_group_batch.get(g, {}).get(b)
                   and stats_by_group_batch[g][b]["n_records"] > 0]
        if not present:
            continue
        ids_b = expected[b]
        lines.append(f"### batch{b}（{ids_b[0]} … {ids_b[-1]}）")
        lines.append("")
        lines.append("| 组 | 完成 | 总体正确/率 | 总体弃权 | 局部正确/率 | 编辑检出 | 未编辑FP | 局部弃权 | 平均调用 | 平均轮次 | 会话均值s | 墙钟s |")
        lines.append("|---|---:|---|---:|---|---:|---:|---:|---:|---:|---:|---:|")
        for g in present:
            st = stats_by_group_batch[g][b]
            lines.append(
                f"| {g}{b} | {st['n_records']}/{st['n_expected']} | "
                f"{st['overall_correct']}/{st['overall_accuracy']} | {st['overall_abstain']} | "
                f"{st['local_correct']}/{st['local_accuracy']} | "
                f"{st['local_tampered_detected']}/{st['edited_n']} | {st['local_fp']}/{st['unedited_n']} | "
                f"{st['local_abstain']} | {st['avg_expert_calls']} | {st['avg_model_turns']} | "
                f"{st['elapsed_mean_s']} | {st['wall_elapsed_s']} |")
        lines.append("")
    lines.append("## 说明")
    lines.append("")
    lines.append("- 本文件由 `scripts/progress_14166.py` 在每批完成后自动更新；批次原始records/traces/perf日志保存在 `A|C|D/batch1..4/`，阶段CSV/JSON见 `stage_stats.csv` / `stage_stats.json` / `progress.json`。")
    lines.append("- 每完成一个完整组（A/C/D）自动本地提交并尝试推送；若网络失败保留本地提交、不中断后续批次。")
    lines.append("- ETA按当前已观测单图耗时/§14.165预算估算，仅用于进度参考，不作为性能结论。")
    lines.append("")
    (exp / "progress.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    # append event line for traceability
    evt = {
        "generated_at": progress_data["generated_at"],
        "sessions_completed": completed,
        "sessions_target": total,
        "eta_hours": round(eta_s / 3600, 2),
        "groups": {g: {k: group_summary[g].get(k) for k in (
            "status", "n_records", "overall_correct", "overall_accuracy",
            "local_correct", "local_tampered_detected", "local_fp",
            "overall_abstain", "avg_expert_calls", "elapsed_mean_s")} for g in GROUPS},
    }
    with (exp / "logs" / "progress_events.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(evt, ensure_ascii=False) + "\n")
    # concise stdout for console/master logs
    print(f"[PROGRESS] {progress_data['generated_at']} completed={completed}/{total} "
          f"eta={eta_s/3600:.2f}h", flush=True)
    for g in GROUPS:
        gs = group_summary[g]
        if gs["n_records"]:
            print(f"  {g}: n={gs['n_records']} overall={gs['overall_correct']} "
                  f"({gs['overall_accuracy']}) abstain={gs['overall_abstain']} "
                  f"local={gs['local_correct']} ({gs['local_accuracy']}) "
                  f"TP={gs['local_tampered_detected']}/{gs['edited_n']} "
                  f"FP={gs['local_fp']}/{gs['unedited_n']} "
                  f"avg_calls={gs['avg_expert_calls']} mean_s={gs['elapsed_mean_s']} "
                  f"gpu_mem_max={((gs.get('gpu_summary') or {}).get('mem_used_mb_max'))}", flush=True)
    return progress_data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp-dir", default=str(DEFAULT_EXP))
    args = ap.parse_args()
    update_progress(Path(args.exp_dir))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
