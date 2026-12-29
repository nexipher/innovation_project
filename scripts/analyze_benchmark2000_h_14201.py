#!/usr/bin/env python3
"""§14.201 eight-group unified analysis: H bare Qwen3-VL-8B-Instruct single-turn vs
existing A-G frozen benchmark2000 results (no A-G rerun).

Reads H records (built from H batches) and existing A-G per_image_long.json +
cost_analysis.csv; joins truth offline by sample_id. Uses §14.199.8 corrected
metrics; H localization is N/A. Paired direction fixed: baseline=H, control in
{A,F,G,D,E} (overall) / {B,G,D,E} (local); delta = control - H."""
from __future__ import annotations
import collections, csv, json, math, random, statistics, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import h_qwen_14201_common as H
import eval_metrics_confusion_14199_8 as M

OUT = H.ANALYSIS
AG_GROUPS = ["A_probe", "B_trufor", "C_pim", "F_fast", "G_auto_deep", "D_fixed_dual", "E_fixed_triple"]
GROUPS8 = AG_GROUPS + ["H_qwen"]
OVERALL_CONTROLS = ["A_probe", "F_fast", "G_auto_deep", "D_fixed_dual", "E_fixed_triple"]
LOCAL_CONTROLS = ["B_trufor", "G_auto_deep", "D_fixed_dual", "E_fixed_triple"]
LOCAL_GROUPS = ["B_trufor", "G_auto_deep", "D_fixed_dual", "E_fixed_triple", "H_qwen"]
OVERALL_GROUPS = ["A_probe", "F_fast", "G_auto_deep", "D_fixed_dual", "E_fixed_triple", "H_qwen"]
CONTENT_LABELS = {
    "person_face": "人物、人脸", "document_text": "文档、票据、海报、场景文字",
    "nature_animals_plants": "风景、动物、植物", "architecture_city_transport": "建筑、城市、交通",
    "products_food_indoor": "商品、食物、室内物品", "activity_sports_news_complex": "活动、体育、新闻、复杂场景",
}


def r4(v):
    if v is None:
        return None
    try:
        return round(float(v), 4)
    except Exception:
        return None


def rate(a, b):
    return round(float(a) / float(b), 4) if b else None


def safe_mean(vals):
    vals = [float(v) for v in vals if isinstance(v, (int, float))]
    return round(sum(vals) / len(vals), 4) if vals else None


def percentile(vals, q):
    if not vals:
        return None
    xs = sorted(vals); k = (len(xs) - 1) * q
    f = int(math.floor(k)); c = min(len(xs) - 1, f + 1)
    return xs[f] + (xs[c] - xs[f]) * (k - f)


def wcsv(path, rows, fields=None):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        seen = []
        for r in rows:
            for k in r.keys():
                if k not in seen: seen.append(k)
        fields = seen
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in fields})


def load_h_records():
    recs = {}
    failures = []
    for b in range(1, 101):
        d = H.batch_dir(b)
        rows = H.jload(d / "records.json", None)
        if not isinstance(rows, list): rows = H._read_jsonl(d / "records.jsonl")
        for r in rows:
            if isinstance(r, dict) and r.get("sample_id"):
                recs[r["sample_id"]] = r
        for f in (H.jload(d / "failures.json", []) or []):
            failures.append(f)
    return recs, failures


def load_ag_features(truth):
    """Load existing A-G per_image_long.json into compact feature dict (no A-G rerun)."""
    rows = H.jload(H.AG_ANALYSIS / "per_image_long.json", [])
    features = {g: {} for g in AG_GROUPS}
    for r in rows:
        g = r.get("group"); sid = r.get("sample_id")
        if g not in features or not sid:
            continue
        features[g][sid] = dict(r)
    return features


def h_feature_from_record(r, truth):
    p = r.get("parsed") or {}
    req = r.get("request") or {}
    return {
        "sample_id": r["sample_id"], "group": "H_qwen",
        "formal_overall": p.get("formal_overall"), "raw_overall": p.get("raw_overall"),
        "formal_local": p.get("formal_local"), "raw_local": p.get("raw_local"),
        "local_applicable": True, "system_failure": not bool(p.get("formal_accepted")),
        "verdict_accepted": bool(p.get("formal_accepted")),
        "failure_category": p.get("failure_type") or "none",
        "parse_status": p.get("parse_status"), "failure_type": p.get("failure_type"),
        "label_conflict": bool(p.get("label_conflict")),
        "field_parseable": p.get("field_parseable") or {},
        "truncated": bool(req.get("truncated")),
        "output_raw": r.get("output_raw"), "report_text": p.get("report"),
        "verdict_accepted": bool(p.get("formal_accepted")),
        "elapsed_s": req.get("elapsed_s"), "end_to_end_elapsed_s": req.get("elapsed_s"),
        "input_tokens": r.get("input_tokens"), "generated_tokens": r.get("generated_tokens"),
        "model_turns": 1, "expert_calls": 0, "peak_vram_gb": None,
        "model_call_attempts": 1, "format_retries": 0, "protocol_violations": 0,
        "evidence_check_status": None, "synthesis_status": None,
        "loc_iou_bbox": None, "loc_iou_mask": None,
        "request_wall_s": req.get("request_wall_s"), "ttft_s": req.get("ttft_s"),
        "decode_s": req.get("decode_s"), "usage": req.get("usage") or {},
        "trace_path": r.get("trace_path"),
    }


def state_of(r, group, dim):
    t = r.get("truth_overall") if dim == "overall" else r.get("truth_local")
    f = r.get("formal_overall") if dim == "overall" else r.get("formal_local")
    if dim == "overall":
        if t not in ("Real", "Fake"): return "unlabeled"
        if f == H.SYSTEM_FAILURE: return "system_failure"
        if f == "Uncertain": return "abstain"
        return "correct" if f == t else "wrong"
    if t not in ("Tampered", "Not tampered"): return "unlabeled"
    if f == H.SYSTEM_FAILURE: return "system_failure"
    if f == "Uncertain": return "abstain"
    return "correct" if f == t else "wrong"


def overall_metrics(rows, pred_key="formal_overall", truth_key="truth_overall"):
    m = M.overall_class_metrics(rows, pred_key, truth_key)
    f1s = [x for x in (m.get("real_f1"), m.get("fake_f1")) if isinstance(x, (int, float))]
    recs = [x for x in (m.get("real_recall"), m.get("fake_recall")) if isinstance(x, (int, float))]
    m["macro_f1"] = r4(sum(f1s) / len(f1s)) if f1s else None
    m["balanced_accuracy"] = r4(sum(recs) / len(recs)) if recs else None
    m["coverage"] = r4((m["n"] - m["abstain"] - m["system_failure"]) / m["n"]) if m.get("n") else None
    return m


def local_metrics(rows, pred_key="formal_local", truth_key="truth_local"):
    return M.local_detection_metrics(rows, pred_key, truth_key)


def rows_for(features, truth, group, sids):
    out = []
    for sid in sids:
        f = features[group].get(sid) or {}
        t = truth.get(sid) or {}
        out.append({"sample_id": sid, "group": group,
                    "truth_overall": t.get("truth_overall"), "truth_local": t.get("truth_local"),
                    "formal_overall": f.get("formal_overall"), "raw_overall": f.get("raw_overall"),
                    "formal_local": f.get("formal_local"), "raw_local": f.get("raw_local"),
                    "local_applicable": f.get("local_applicable", group in LOCAL_GROUPS),
                    "system_failure": bool(f.get("system_failure")) if not isinstance(f.get("system_failure"), str) else f.get("system_failure") == "True",
                    "overall_state": state_of({"truth_overall": t.get("truth_overall"), "formal_overall": f.get("formal_overall")}, group, "overall"),
                    "local_state": state_of({"truth_local": t.get("truth_local"), "formal_local": f.get("formal_local")}, group, "local")})
    return out


def joint_block(rows):
    # rows for a single group
    c = collections.Counter()
    for r in rows:
        if r["group"] not in ("G_auto_deep", "D_fixed_dual", "E_fixed_triple", "H_qwen"):
            continue
        o, l = r["overall_state"], r["local_state"]
        c[f"{o}|{l}"] += 1
        if o == "correct" and l == "correct": c["both_correct"] += 1
        if o == "correct" and l != "correct": c["overall_correct_local_wrong_or_abstain"] += 1
        if o != "correct" and l == "correct": c["overall_wrong_or_abstain_local_correct"] += 1
        if o == "correct" and l == "wrong": c["overall_correct_local_wrong"] += 1
        if o == "wrong" and l == "correct": c["overall_wrong_local_correct"] += 1
        if o == "correct" and l == "abstain": c["overall_correct_local_abstain"] += 1
        if o == "abstain" and l == "correct": c["overall_abstain_local_correct"] += 1
        if o == "correct" and l == "system_failure": c["overall_correct_local_sf"] += 1
        if o == "system_failure" and l == "correct": c["overall_sf_local_correct"] += 1
    n = sum(v for k, v in c.items() if "|" in k)
    return {"n": n, "both_correct": c.get("both_correct", 0), "both_correct_rate": rate(c.get("both_correct", 0), n),
            "overall_correct_local_wrong": c.get("overall_correct_local_wrong", 0),
            "overall_wrong_local_correct": c.get("overall_wrong_local_correct", 0),
            "overall_correct_local_wrong_or_abstain": c.get("overall_correct_local_wrong_or_abstain", 0),
            "overall_wrong_or_abstain_local_correct": c.get("overall_wrong_or_abstain_local_correct", 0),
            "overall_abstain_local_correct": c.get("overall_abstain_local_correct", 0),
            "overall_correct_local_abstain": c.get("overall_correct_local_abstain", 0),
            "overall_correct_local_sf": c.get("overall_correct_local_sf", 0),
            "overall_sf_local_correct": c.get("overall_sf_local_correct", 0),
            "label_conflict_rule_cases": 0, "transition_counts": {k.replace("|", "__"): v for k, v in sorted(c.items()) if "|" in k}}


def metric_block(features, truth, group, sids):
    rows = rows_for(features, truth, group, sids)
    out = {"group": group, "n": len(rows)}
    if group in OVERALL_GROUPS:
        out["overall_formal"] = overall_metrics(rows, "formal_overall", "truth_overall")
        out["overall_raw"] = overall_metrics(rows, "raw_overall", "truth_overall")
    else:
        out["overall_formal"] = None; out["overall_raw"] = None
    if group in LOCAL_GROUPS:
        out["local_formal"] = local_metrics(rows, "formal_local", "truth_local")
        out["local_raw"] = local_metrics(rows, "raw_local", "truth_local")
        out["joint"] = joint_block(rows)
    else:
        out["local_formal"] = None; out["local_raw"] = None; out["joint"] = None
    return out


def flatten_metric_row(group, dim, stratum, n, block):
    row = {"group": group, "dimension": dim, "stratum": stratum, "n": n}
    for mode in ("overall_formal", "overall_raw", "local_formal", "local_raw"):
        b = block.get(mode) or {}
        if not b: continue
        for k in ("accuracy", "macro_f1", "balanced_accuracy", "coverage", "valid_answer_accuracy",
                  "real_precision", "real_recall", "real_f1", "fake_precision", "fake_recall", "fake_f1",
                  "real_tp", "real_fp", "real_abstain", "real_system_failure",
                  "fake_tp", "fake_fn_as_real", "fake_abstain", "fake_system_failure",
                  "abstain", "system_failure", "correct", "wrong", "n",
                  "precision", "recall", "f1", "tp", "fp", "fn", "tn",
                  "fn_explicit_not_tampered", "fn_uncertain", "fn_system_failure",
                  "edited_n", "unedited_n", "tampered_detection_rate", "unedited_fp_rate"):
            row[f"{mode}_{k}"] = b.get(k)
    j = block.get("joint") or {}
    for k in ("both_correct", "both_correct_rate", "overall_correct_local_wrong", "overall_wrong_local_correct",
              "overall_correct_local_wrong_or_abstain", "overall_wrong_or_abstain_local_correct",
              "overall_abstain_local_correct", "overall_correct_local_abstain"):
        row[f"joint_{k}"] = j.get(k)
    return row


def build_stratified(features, truth, sids):
    def area_bin(v):
        if v is None: return "weak_or_none"
        if v < 0.02: return "small_lt_2pct"
        if v <= 0.15: return "medium_2_15pct"
        return "large_gt_15pct"
    dims = {
        "module": lambda t: t.get("module"),
        "dataset": lambda t: t.get("dataset"),
        "content": lambda t: t.get("content_class"),
        "truth_group": lambda t: t.get("truth_group"),
        "truth_overall": lambda t: t.get("truth_overall"),
        "truth_local": lambda t: t.get("truth_local"),
        "era_bin": lambda t: t.get("era_bin"),
        "edit_method": lambda t: t.get("edit_method"),
        "generator": lambda t: t.get("generator"),
        "mask_kind": lambda t: t.get("mask_kind"),
        "mask_area_bin": lambda t: area_bin(t.get("mask_area_ratio")),
        "history_seen_unseen": lambda t: "unseen" if t.get("history_unseen_dataset") else "seen",
    }
    tables = {}
    for dim, fn in dims.items():
        rows = []
        for g in GROUPS8:
            strata = collections.defaultdict(list)
            for sid in sids:
                strata[str(fn(truth.get(sid) or {}))].append(sid)
            for st, ss in sorted(strata.items()):
                block = metric_block(features, truth, g, ss)
                rows.append(flatten_metric_row(g, dim, st, len(ss), block))
        tables[dim] = rows
    return tables


def pair_test(rows, dim, control):
    # rows: list dict for a single control group's rows_for; H baseline
    by = {r["sample_id"]: r for r in rows}
    # H rows built separately; caller passes pair dict H vs control
    raise NotImplementedError


def bootstrap_ci(values, seed=0, n_boot=2000):
    n = len(values)
    if not n: return None
    rng = random.Random(seed); out = []
    for _ in range(n_boot):
        s = [values[rng.randrange(n)] for _ in range(n)]
        out.append(sum(s) / n * 100.0)
    out.sort()
    return [round(out[int(0.025 * (n_boot - 1))], 2), round(out[int(0.975 * (n_boot - 1))], 2)]


def bootstrap_f1_ci(h_rows, c_rows, dim, seed=0, n_boot=1000):
    n = len(h_rows)
    if not n: return None
    rng = random.Random(seed)
    def f1_of(rows, pred_key, truth_key, labels):
        # positive label: Fake for overall, Tampered for local
        pos, neg = labels
        tp = sum(1 for r in rows if r[truth_key] == pos and r[pred_key] == pos)
        fp = sum(1 for r in rows if r[truth_key] == neg and r[pred_key] == pos)
        fn = sum(1 for r in rows if r[truth_key] == pos and r[pred_key] != pos)
        p = tp / (tp + fp) if (tp + fp) else 0.0
        rr = tp / (tp + fn) if (tp + fn) else 0.0
        return 2 * p * rr / (p + rr) if p + rr else 0.0
    if dim == "overall":
        pred_key, truth_key, labels = "formal_overall", "truth_overall", ("Fake", "Real")
    else:
        pred_key, truth_key, labels = "formal_local", "truth_local", ("Tampered", "Not tampered")
    diffs = []
    for _ in range(n_boot):
        idx = [rng.randrange(n) for _ in range(n)]
        hs = [h_rows[i] for i in idx]; cs = [c_rows[i] for i in idx]
        diffs.append((f1_of(cs, pred_key, truth_key, labels) - f1_of(hs, pred_key, truth_key, labels)) * 100.0)
    diffs.sort()
    return [round(diffs[int(0.025 * (n_boot - 1))], 2), round(diffs[int(0.975 * (n_boot - 1))], 2)]


def paired_pair(features, truth, sids, control, dim):
    h_rows = rows_for(features, truth, "H_qwen", sids)
    c_rows = rows_for(features, truth, control, sids)
    h_by = {r["sample_id"]: r for r in h_rows}; c_by = {r["sample_id"]: r for r in c_rows}
    key = "overall_state" if dim == "overall" else "local_state"
    valid_ids = [sid for sid in sids if h_by[sid][key] != "unlabeled" and c_by[sid][key] != "unlabeled"]
    h_corr = sum(1 for sid in valid_ids if h_by[sid][key] == "correct")
    c_corr = sum(1 for sid in valid_ids if c_by[sid][key] == "correct")
    h_wrong_c_correct = [sid for sid in valid_ids if h_by[sid][key] != "correct" and c_by[sid][key] == "correct"]
    h_correct_c_wrong = [sid for sid in valid_ids if h_by[sid][key] == "correct" and c_by[sid][key] != "correct"]
    b = len(h_wrong_c_correct); c = len(h_correct_c_wrong)
    p = M.mcnemar_exact_two_sided(b, c)
    deltas = []
    for sid in valid_ids:
        deltas.append((int(c_by[sid][key] == "correct") - int(h_by[sid][key] == "correct")) * 100.0)
    # paired bootstrap on accuracy delta using precomputed per-sample diff (in percentage points)
    acc_ci = bootstrap_ci([d / 100.0 for d in deltas], seed=0, n_boot=2000)
    # F1 delta CI using row dicts aligned with valid_ids
    if dim == "overall":
        pred_key, truth_key, labels = "formal_overall", "truth_overall", ("Fake", "Real")
    else:
        pred_key, truth_key, labels = "formal_local", "truth_local", ("Tampered", "Not tampered")
    h_use = [h_by[sid] for sid in valid_ids]; c_use = [c_by[sid] for sid in valid_ids]
    h_f1 = local_f1_from_rows(h_use, pred_key, truth_key, labels)
    c_f1 = local_f1_from_rows(c_use, pred_key, truth_key, labels)
    f1_ci = bootstrap_f1_ci(h_use, c_use, dim)
    # transitions and abstain/sf changes
    trans = collections.Counter(f"{h_by[sid][key]}->{c_by[sid][key]}" for sid in valid_ids)
    def cnt(rows_by, state):
        return sum(1 for sid in valid_ids if rows_by[sid][key] == state)
    h_ab, c_ab = cnt(h_by, "abstain"), cnt(c_by, "abstain")
    h_sf, c_sf = cnt(h_by, "system_failure"), cnt(c_by, "system_failure")
    h_wrong, c_wrong = sum(1 for sid in valid_ids if h_by[sid][key] == "wrong"), sum(1 for sid in valid_ids if c_by[sid][key] == "wrong")
    # raw accuracy delta
    raw_key = "raw_overall" if dim == "overall" else "raw_local"
    def raw_acc(rows_by):
        ok = 0; n = 0
        for sid in valid_ids:
            t = truth.get(sid) or {}
            tkey = "truth_overall" if dim == "overall" else "truth_local"
            p = rows_by[sid].get(raw_key)
            if t.get(tkey) in (("Real", "Fake") if dim == "overall" else ("Tampered", "Not tampered")):
                n += 1; ok += int(p == t.get(tkey))
        return rate(ok, n), ok, n
    h_raw_acc, h_raw_corr, n_raw = raw_acc(h_by); c_raw_acc, c_raw_corr, _ = raw_acc(c_by)
    return {
        "baseline": "H_qwen", "control": control, "dimension": dim,
        "direction": "delta = control - H (positive means control better than H)",
        "n": len(valid_ids), "H_correct": h_corr, "control_correct": c_corr,
        "H_accuracy": rate(h_corr, len(valid_ids)), "control_accuracy": rate(c_corr, len(valid_ids)),
        "delta_control_minus_H_pp": round((c_corr - h_corr) / len(valid_ids) * 100.0, 2) if valid_ids else None,
        "H_wrong_control_correct_n": b, "H_correct_control_wrong_n": c,
        "net_rescue_n": c_corr - h_corr,
        "H_wrong_n": h_wrong, "control_wrong_n": c_wrong,
        "H_abstain_n": h_ab, "control_abstain_n": c_ab,
        "abstain_change_control_minus_H_n": c_ab - h_ab,
        "H_system_failure_n": h_sf, "control_system_failure_n": c_sf,
        "system_failure_change_control_minus_H_n": c_sf - h_sf,
        "mcnemar_exact_p": round(p, 6),
        "paired_bootstrap_ci95_delta_pp": acc_ci,
        "H_F1": round(h_f1, 4), "control_F1": round(c_f1, 4),
        "delta_F1_control_minus_H": round(c_f1 - h_f1, 4),
        "paired_bootstrap_ci95_delta_F1_pp": f1_ci,
        "raw_H_accuracy": h_raw_acc, "raw_control_accuracy": c_raw_acc,
        "raw_delta_control_minus_H_pp": round((c_raw_acc - h_raw_acc) * 100.0, 2) if h_raw_acc is not None and c_raw_acc is not None else None,
        "transitions": dict(sorted(trans.items())),
    }


def local_f1_from_rows(rows, pred_key, truth_key, labels):
    pos, neg = labels
    tp = sum(1 for r in rows if r.get(truth_key) == pos and r.get(pred_key) == pos)
    fp = sum(1 for r in rows if r.get(truth_key) == neg and r.get(pred_key) == pos)
    fn = sum(1 for r in rows if r.get(truth_key) == pos and r.get(pred_key) != pos)
    p = tp / (tp + fp) if (tp + fp) else 0.0
    rr = tp / (tp + fn) if (tp + fn) else 0.0
    return 2 * p * rr / (p + rr) if p + rr else 0.0


def cost_rows(h_recs, h_truth):
    rows = []
    # existing A-G rows
    ag_cost = H.AG_ANALYSIS / "cost_analysis.csv"
    if ag_cost.exists():
        with ag_cost.open(encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                rows.append(dict(r))
    # H row
    req_el = [float((r.get("request") or {}).get("elapsed_s")) for r in h_recs.values()
              if isinstance((r.get("request") or {}).get("elapsed_s"), (int, float))]
    wall_sum = 0.0; walls = []; peak = []
    for b in range(1, 101):
        m = H.jload(H.batch_dir(b) / "run_meta.json", {}) or {}
        done = H.jload(H.batch_dir(b) / "batch_done.json", {}) or {}
        w = m.get("batch_wall_s")
        if isinstance(w, (int, float)):
            wall_sum += float(w); walls.append(float(w))
        gs = m.get("gpu_summary") or {}
        if isinstance(gs.get("mem_used_mb_max"), (int, float)):
            peak.append(float(gs["mem_used_mb_max"]) / 1024.0)
    tok_in = [int(r.get("input_tokens") or 0) for r in h_recs.values()]
    tok_out = [int(r.get("generated_tokens") or 0) for r in h_recs.values()]
    h_row = {
        "group": "H_qwen", "n_images": len(h_recs),
        "backend_concurrency": 4, "model_policy_mode": "bare_qwen_single_turn_no_tools",
        "batch_wall_s_sum": round(wall_sum, 3),
        "batch_wall_s_mean": round(wall_sum / len(walls), 3) if walls else None,
        "batches_present": len(walls), "batches_done": sum(1 for b in range(1, 101) if (H.jload(H.batch_dir(b)/"batch_done.json", {}) or {}).get("done")),
        "throughput_img_per_h_from_batch_wall": round(len(h_recs) * 3600.0 / wall_sum, 3) if wall_sum else None,
        "per_image_elapsed_mean_s": safe_mean(req_el),
        "per_image_elapsed_median_s": round(statistics.median(req_el), 4) if req_el else None,
        "per_image_elapsed_p90_s": round(percentile(req_el, 0.9), 4) if req_el else None,
        "per_image_elapsed_p95_s": round(percentile(req_el, 0.95), 4) if req_el else None,
        "per_image_e2e_mean_s": safe_mean(req_el),
        "per_image_e2e_median_s": round(statistics.median(req_el), 4) if req_el else None,
        "per_image_e2e_p90_s": round(percentile(req_el, 0.9), 4) if req_el else None,
        "per_image_e2e_p95_s": round(percentile(req_el, 0.95), 4) if req_el else None,
        "input_tokens_total": int(sum(tok_in)), "input_tokens_mean": safe_mean(tok_in),
        "generated_tokens_total": int(sum(tok_out)), "generated_tokens_mean": safe_mean(tok_out),
        "peak_vram_gb_max": max(peak) if peak else None,
        "peak_vram_gb_mean": safe_mean(peak),
        "expert_calls_total": 0, "expert_calls_mean": 0.0,
        "program_injected_fixed_actions_total": 0, "program_injected_fixed_actions_mean": 0.0,
        "real_mllm_turns_total_after_fixed": len(h_recs),
        "real_mllm_turns_mean_after_fixed": 1.0,
        "format_retries_total": 0, "format_retries_mean": 0.0,
        "synthesis_elapsed_total_s": 0.0, "synthesis_elapsed_mean_s": 0.0,
        "synthesis_input_tokens_total": 0, "synthesis_generated_tokens_total": 0,
        "objective_validation_and_last_check_cost_note": "N/A: H has no objective validation / LAST CHECK / tool calls / synthesis",
        "expert_calls_cached_verified": 0, "expert_calls_uncached_telemetry": 0,
        "cache_hit_rate_verified": None,
        "measured_cold_expert_mean_s": None,
        "online_estimated_mean_s_from_cold_expert_timing": None,
        "shared_cache_actual_expert_elapsed_mean_s": None,
        "cold_expert_estimated_mean_s": None,
        "shared_cache_saving_mean_s": None,
        "cost_definition_note": "H measured single-turn bare Qwen vLLM c4 prefix-cache/batch-invariant; no experts/tools/synthesis; H vs F also differs in backend (F shared_batch c6 non-vLLM) and task/protocol/turns; H/G both vLLM c4 but differ in system prompt/task/turns/evidence/LAST CHECK/synthesis; differences cannot all be attributed to expert evidence.",
    }
    rows = [r for r in rows if r.get("group") != "H_qwen"] + [h_row]
    return rows


def interesting_cases(h_recs, ag_features, truth, sids):
    # build wide comparison map
    def formal(g, sid, key):
        if g == "H_qwen":
            return (h_recs.get(sid, {}).get("parsed") or {}).get(key)
        return (ag_features[g].get(sid) or {}).get(key)
    def st(g, sid, dim):
        t = truth.get(sid) or {}
        p = formal(g, sid, "formal_overall" if dim == "overall" else "formal_local")
        tr = t.get("truth_overall") if dim == "overall" else t.get("truth_local")
        if p == H.SYSTEM_FAILURE or (g != "H_qwen" and p is None):
            return "system_failure"
        if p == "Uncertain": return "abstain"
        return "correct" if p == tr else "wrong"
    cases = []
    def add(cat, sid, note):
        if not sid: return
        t = truth.get(sid) or {}; hr = h_recs.get(sid) or {}
        groups = {}
        for g in AG_GROUPS:
            gg = ag_features[g].get(sid) or {}
            groups[g] = {k: gg.get(k) for k in ("formal_overall", "raw_overall", "formal_local", "raw_local",
                                                "overall_state", "local_state", "system_failure",
                                                "failure_category", "expert_calls", "executed_order",
                                                "score_probe", "score_trufor", "strong_candidate_n",
                                                "input_tokens", "generated_tokens", "elapsed_s",
                                                "report_text", "reasoning_text", "synthesis_text")}
        cases.append({"category": cat, "sample_id": sid, "note": note,
                      "truth": {k: t.get(k) for k in ("sample_id", "dataset", "module", "truth_group",
                                                      "truth_overall", "truth_local", "content_class",
                                                      "content_label", "era_bin", "edit_method", "generator",
                                                      "mask_kind", "mask_area_ratio", "history_unseen_dataset")},
                      "H": {"formal_overall": formal("H_qwen", sid, "formal_overall"),
                            "formal_local": formal("H_qwen", sid, "formal_local"),
                            "raw_overall": formal("H_qwen", sid, "raw_overall"),
                            "raw_local": formal("H_qwen", sid, "raw_local"),
                            "parse_status": (hr.get("parsed") or {}).get("parse_status"),
                            "failure_type": (hr.get("parsed") or {}).get("failure_type"),
                            "report": (hr.get("parsed") or {}).get("report"),
                            "output_raw": hr.get("output_raw"),
                            "elapsed_s": (hr.get("request") or {}).get("elapsed_s"),
                            "input_tokens": hr.get("input_tokens"),
                            "generated_tokens": hr.get("generated_tokens")},
                      "groups": groups})
    def first(pred):
        for sid in sids:
            try:
                if pred(sid): return sid
            except Exception:
                pass
        return None
    add("H_correct_F_wrong_overall", first(lambda s: truth[s]["truth_overall"] in ("Real", "Fake") and st("H_qwen", s, "overall") == "correct" and st("F_fast", s, "overall") == "wrong"), "裸Qwen总体正确而F自主快判错误（系统可能引入错误）")
    add("H_wrong_F_correct_overall", first(lambda s: truth[s]["truth_overall"] in ("Real", "Fake") and st("H_qwen", s, "overall") != "correct" and st("F_fast", s, "overall") == "correct"), "裸Qwen总体错误/弃权而F自主快判挽回")
    add("H_correct_G_wrong_overall", first(lambda s: truth[s]["truth_overall"] in ("Real", "Fake") and st("H_qwen", s, "overall") == "correct" and st("G_auto_deep", s, "overall") == "wrong"), "裸Qwen总体正确而G自主深判错误")
    add("H_wrong_G_correct_overall", first(lambda s: truth[s]["truth_overall"] in ("Real", "Fake") and st("H_qwen", s, "overall") != "correct" and st("G_auto_deep", s, "overall") == "correct"), "裸Qwen总体错误/弃权而G自主深判挽回")
    add("H_wrong_D_correct_local", first(lambda s: truth[s]["truth_local"] in ("Tampered", "Not tampered") and st("H_qwen", s, "local") != "correct" and st("D_fixed_dual", s, "local") == "correct"), "裸Qwen局部错误而D固定双专家局部挽回")
    add("H_correct_G_wrong_local", first(lambda s: truth[s]["truth_local"] in ("Tampered", "Not tampered") and st("H_qwen", s, "local") == "correct" and st("G_auto_deep", s, "local") == "wrong"), "裸Qwen局部正确而G自主深判局部错误")
    add("H_correct_E_wrong_local", first(lambda s: truth[s]["truth_local"] in ("Tampered", "Not tampered") and st("H_qwen", s, "local") == "correct" and st("E_fixed_triple", s, "local") == "wrong"), "裸Qwen局部正确而E固定三专家局部错误")
    add("H_abstain_but_F_correct", first(lambda s: truth[s]["truth_overall"] in ("Real", "Fake") and st("H_qwen", s, "overall") == "abstain" and st("F_fast", s, "overall") == "correct"), "裸Qwen弃权而F给出正确结论")
    add("hidden_local_edit_B_correct_H_wrong", first(lambda s: truth[s]["truth_group"] == "T" and truth[s]["truth_local"] == "Tampered" and st("B_trufor", s, "local") == "correct" and st("H_qwen", s, "local") != "correct"), "局部篡改T：裸Qwen未正确识别而TruFor单专家正确")
    add("hidden_local_edit_G_correct_H_wrong", first(lambda s: truth[s].get("mask_kind") in ("exact_pixel_binary", "exact_pixel_3level", "polygon_rasterized") and truth[s].get("truth_local") == "Tampered" and st("G_auto_deep", s, "local") == "correct" and st("H_qwen", s, "local") != "correct"), "隐性局部编辑掩码子集：G局部正确而裸Qwen错误")
    add("whole_generated_H_correct", first(lambda s: truth[s].get("truth_group") == "G" and st("H_qwen", s, "overall") == "correct"), "整图生成G：裸Qwen总体正确代表案例")
    add("H_format_failure", first(lambda s: (h_recs.get(s) or {}).get("parsed", {}).get("failure_type") is not None), "H格式/解析/截断/冲突失败案例")
    add("H_conflict", first(lambda s: bool((h_recs.get(s) or {}).get("parsed", {}).get("label_conflict"))), "H总体-局部标签冲突案例")
    return cases


def main():
    H.ensure_dirs()
    truth = H.load_truth_dict()
    inputs = H.jload(H.DATA / "inputs.json", [])
    sids = [x["sample_id"] for x in inputs]
    h_recs, h_failures = load_h_records()
    if len(h_recs) != 2000 or len({x["sample_id"] for x in inputs}) != 2000:
        raise SystemExit(f"H records incomplete: {len(h_recs)}/2000; finish batch100 first")
    if set(h_recs) != set(sids):
        raise SystemExit("H sample ids mismatch frozen inputs")
    ag_features = load_ag_features(truth)
    for g in AG_GROUPS:
        if set(ag_features[g]) != set(sids):
            raise SystemExit(f"A-G {g} missing samples: {len(ag_features[g])}")
    features = dict(ag_features)
    features["H_qwen"] = {sid: h_feature_from_record(h_recs[sid], truth) for sid in sids}
    # metrics by group
    blocks = {g: metric_block(features, truth, g, sids) for g in GROUPS8}
    rows_group = []
    for g in GROUPS8:
        b = blocks[g]; of = b.get("overall_formal") or {}; ow = b.get("overall_raw") or {}; lf = b.get("local_formal") or {}; lr = b.get("local_raw") or {}; j = b.get("joint") or {}
        rows_group.append({
            "group": g, "n": len(sids),
            "overall_formal_accuracy": of.get("accuracy"), "overall_formal_macro_f1": of.get("macro_f1"),
            "overall_formal_balanced_accuracy": of.get("balanced_accuracy"),
            "overall_formal_real_precision": of.get("real_precision"), "overall_formal_real_recall": of.get("real_recall"),
            "overall_formal_real_f1": of.get("real_f1"), "overall_formal_fake_precision": of.get("fake_precision"),
            "overall_formal_fake_recall": of.get("fake_recall"), "overall_formal_fake_f1": of.get("fake_f1"),
            "overall_formal_abstain": of.get("abstain"), "overall_formal_system_failure": of.get("system_failure"),
            "overall_formal_coverage": of.get("coverage"), "overall_formal_valid_answer_accuracy": of.get("valid_answer_accuracy"),
            "overall_raw_accuracy": ow.get("accuracy"), "overall_raw_macro_f1": ow.get("macro_f1"),
            "overall_raw_abstain": ow.get("abstain"), "overall_raw_system_failure": ow.get("system_failure"),
            "local_formal_tp": lf.get("tp"), "local_formal_fp": lf.get("fp"), "local_formal_fn": lf.get("fn"), "local_formal_tn": lf.get("tn"),
            "local_formal_precision": lf.get("precision"), "local_formal_recall": lf.get("recall"), "local_formal_f1": lf.get("f1"),
            "local_formal_abstain": lf.get("abstain"), "local_formal_system_failure": lf.get("system_failure"),
            "local_formal_both_correct": j.get("both_correct"), "local_formal_both_correct_rate": j.get("both_correct_rate"),
            "joint_overall_correct_local_wrong": j.get("overall_correct_local_wrong"),
            "joint_overall_wrong_local_correct": j.get("overall_wrong_local_correct"),
            "local_raw_f1": lr.get("f1"),
        })
    # H parse/field/conflict summary
    parse_status = collections.Counter(str((r.get("parsed") or {}).get("parse_status")) for r in h_recs.values())
    failure_type = collections.Counter(str((r.get("parsed") or {}).get("failure_type")) for r in h_recs.values())
    field_parse = {k: sum(1 for r in h_recs.values() if (r.get("parsed") or {}).get("field_parseable", {}).get(k)) for k in ("verdict", "local", "report")}
    conflicts = []
    failures_list = []
    for sid in sids:
        r = h_recs[sid]; p = r.get("parsed") or {}
        if p.get("label_conflict"):
            conflicts.append({"sample_id": sid, "raw_output": r.get("output_raw"),
                              "raw_verdict_value": p.get("raw_verdict_value"),
                              "raw_local_value": p.get("raw_local_value"),
                              "raw_report_value": p.get("raw_report_value"),
                              "conflict_rule": p.get("conflict_rule"),
                              "formal_overall": p.get("formal_overall"), "formal_local": p.get("formal_local"),
                              "formal_status": p.get("formal_status")})
        if p.get("failure_type"):
            failures_list.append({"sample_id": sid, "failure_type": p.get("failure_type"),
                                  "parse_status": p.get("parse_status"),
                                  "truncated": p.get("truncated"), "raw_output": r.get("output_raw"),
                                  "raw_overall": p.get("raw_overall"), "raw_local": p.get("raw_local"),
                                  "formal_status": p.get("formal_status")})
    # stratified tables
    tables = build_stratified(features, truth, sids)
    # paired
    paired = []
    for ctrl in OVERALL_CONTROLS:
        paired.append(paired_pair(features, truth, sids, ctrl, "overall"))
    for ctrl in LOCAL_CONTROLS:
        paired.append(paired_pair(features, truth, sids, ctrl, "local"))
    # cost
    cost = cost_rows(h_recs, truth)
    # per-image wide/long comparison
    per_image = []
    for sid in sids:
        t = truth.get(sid) or {}
        row = {"sample_id": sid, "batch": t.get("batch"), "order": t.get("order"),
               "dataset": t.get("dataset"), "module": t.get("module"),
               "truth_group": t.get("truth_group"), "truth_overall": t.get("truth_overall"),
               "truth_local": t.get("truth_local"), "content_class": t.get("content_class"),
               "content_label": t.get("content_label"), "era_bin": t.get("era_bin"),
               "edit_method": t.get("edit_method"), "generator": t.get("generator"),
               "mask_kind": t.get("mask_kind"), "mask_area_ratio": t.get("mask_area_ratio"),
               "history_unseen_dataset": t.get("history_unseen_dataset")}
        for g in GROUPS8:
            f = features[g].get(sid) or {}
            row[f"{g}__formal_overall"] = f.get("formal_overall") if g != "H_qwen" else (h_recs[sid].get("parsed") or {}).get("formal_overall")
            row[f"{g}__raw_overall"] = f.get("raw_overall") if g != "H_qwen" else (h_recs[sid].get("parsed") or {}).get("raw_overall")
            row[f"{g}__formal_local"] = f.get("formal_local") if g != "H_qwen" else (h_recs[sid].get("parsed") or {}).get("formal_local")
            row[f"{g}__raw_local"] = f.get("raw_local") if g != "H_qwen" else (h_recs[sid].get("parsed") or {}).get("raw_local")
            row[f"{g}__overall_state"] = state_of({"truth_overall": t.get("truth_overall"), "formal_overall": row[f"{g}__formal_overall"]}, g, "overall")
            row[f"{g}__local_state"] = state_of({"truth_local": t.get("truth_local"), "formal_local": row[f"{g}__formal_local"]}, g, "local")
        hp = h_recs[sid].get("parsed") or {}
        row["H_parse_status"] = hp.get("parse_status")
        row["H_failure_type"] = hp.get("failure_type")
        row["H_label_conflict"] = hp.get("label_conflict")
        row["H_report"] = hp.get("report")
        row["H_output_raw"] = h_recs[sid].get("output_raw")
        row["H_elapsed_s"] = (h_recs[sid].get("request") or {}).get("elapsed_s")
        row["H_input_tokens"] = h_recs[sid].get("input_tokens")
        row["H_generated_tokens"] = h_recs[sid].get("generated_tokens")
        row["H_trace_path"] = h_recs[sid].get("trace_path")
        per_image.append(row)
    # raw outputs deliverable
    raw_rows = []
    for sid in sids:
        r = h_recs[sid]; p = r.get("parsed") or {}
        raw_rows.append({"sample_id": sid, "batch": r.get("batch"), "order": r.get("order"),
                         "prompt_version": H.PROMPT_VERSION, "prompt_sha256": H.PROMPT_SHA256,
                         "output_raw": r.get("output_raw"),
                         "formal_overall": p.get("formal_overall"), "formal_local": p.get("formal_local"),
                         "raw_overall": p.get("raw_overall"), "raw_local": p.get("raw_local"),
                         "parse_status": p.get("parse_status"), "failure_type": p.get("failure_type"),
                         "label_conflict": p.get("label_conflict"),
                         "report": p.get("report"),
                         "input_tokens": r.get("input_tokens"), "generated_tokens": r.get("generated_tokens"),
                         "elapsed_s": (r.get("request") or {}).get("elapsed_s")})
    cases = interesting_cases(h_recs, ag_features, truth, sids)
    # summary JSON
    summary = {
        "schema": "benchmark2000_h_eight_group_summary_14201/1",
        "generated_at": H.ts(),
        "dataset": {"n": 2000, "batches": 100, "batch_size": 20,
                    "truth_overall": dict(collections.Counter(truth[s]["truth_overall"] for s in sids)),
                    "truth_local": dict(collections.Counter(truth[s]["truth_local"] for s in sids)),
                    "truth_group": dict(collections.Counter(truth[s]["truth_group"] for s in sids)),
                    "module": dict(collections.Counter(truth[s]["module"] for s in sids)),
                    "datasets": dict(collections.Counter(truth[s]["dataset"] for s in sids))},
        "config": {"branch": H.git_cmd("rev-parse", "--abbrev-ref", "HEAD"),
                   "head": H.git_cmd("rev-parse", "HEAD"),
                   "base_runtime_commit": H.BASE_RUNTIME_COMMIT,
                   "model_id": H.MODEL_ID, "model_revision": H.MODEL_REVISION,
                   "vllm_version": "0.35.0", "vllm_bin": H.VLLM_BIN,
                   "concurrency": 4, "prefix_caching": True, "batch_invariant": True,
                   "max_model_len": 65536, "max_new_tokens": 2048,
                   "prompt_version": H.PROMPT_VERSION, "prompt_sha256": H.PROMPT_SHA256,
                   "prompt_sha16": H.PROMPT_SHA16,
                   "protocol_file": str((H.CONFIG / "protocol_h.json").relative_to(H.ROOT)),
                   "h_samples": "2000 unique; 100 batches x20; R800/G400/T650/E150",
                   "ag_reuse": "existing A-G per_image_long.json and cost_analysis.csv; no A-G rerun",
                   "H_task": "single-turn direct QA, one original image + fixed H prompt, no system/history/tools/experts/evidence/LAST CHECK/correction/synthesis",
                   "localization": "N/A for H (not requested; no bbox/mask/coords)"},
        "metrics_by_group": blocks,
        "H_parse_summary": {
            "n": 2000, "parse_status_counts": dict(parse_status), "failure_type_counts": dict(failure_type),
            "field_parseable_n": field_parse, "field_parseable_rate": {k: rate(v, 2000) for k, v in field_parse.items()},
            "accepted_n": sum(1 for r in h_recs.values() if (r.get("parsed") or {}).get("formal_accepted")),
            "accepted_rate_coverage": rate(sum(1 for r in h_recs.values() if (r.get("parsed") or {}).get("formal_accepted")), 2000),
            "label_conflict_n": len(conflicts), "inference_failure_n": sum(1 for r in h_recs.values() if (r.get("parsed") or {}).get("failure_type") == "inference_failure"),
            "truncated_n": sum(1 for r in h_recs.values() if (r.get("parsed") or {}).get("truncated")),
            "formal_SF_cases": ["inference_failure", "truncated", "format_failure", "field_failure", "label_conflict"],
            "raw_vs_formal_note": "formal only accepted no-error/no-conflict/non-truncated; raw uses parsed legal field values even when conflict/truncated (else None -> SF in raw metrics); per-field parseable rates and valid coverage reported separately",
        },
        "conflicts": conflicts,
        "failures": failures_list[:200],
        "paired_comparisons": paired,
        "cost_rows": cost,
        "stratified_dimensions": list(tables.keys()),
        "representative_cases_n": len(cases),
        "attribution_note": "All statistics are automatic protocol/rule-based/objective counts; no manual review is claimed. H vs F/G/D/E differences include task, prompt, turn budget, tool/evidence policy, and backend differences (F shared_batch c6 vs H/G vLLM c4), so performance deltas cannot be attributed solely to expert evidence.",
    }
    H.jwrite(OUT / "summary.json", summary)
    H.jwrite(H.EXP / "summary.json", summary)
    wcsv(OUT / "metrics_by_group.csv", rows_group)
    wcsv(OUT / "metrics_by_module.csv", tables["module"])
    wcsv(OUT / "metrics_by_dataset.csv", tables["dataset"])
    wcsv(OUT / "metrics_by_content.csv", tables["content"])
    wcsv(OUT / "metrics_by_truth.csv", tables["truth_group"] + tables["truth_overall"] + tables["truth_local"])
    all_brk = []
    for dim in ("era_bin", "edit_method", "generator", "mask_kind", "mask_area_bin", "history_seen_unseen"):
        all_brk.extend(tables[dim])
    wcsv(OUT / "metrics_by_breakdown.csv", all_brk)
    wcsv(OUT / "paired_comparison.csv", paired)
    H.jwrite(OUT / "paired_comparison.json", paired)
    wcsv(OUT / "cost_analysis.csv", cost)
    wcsv(OUT / "per_image_comparison.csv", per_image)
    H.jwrite(OUT / "per_image_comparison.json", per_image)
    wcsv(OUT / "h_raw_outputs.csv", raw_rows, fields=["sample_id", "batch", "order", "prompt_version", "prompt_sha256", "formal_overall", "formal_local", "raw_overall", "raw_local", "parse_status", "failure_type", "label_conflict", "report", "input_tokens", "generated_tokens", "elapsed_s", "output_raw"])
    with (OUT / "h_raw_outputs.jsonl").open("w", encoding="utf-8") as fh:
        for r in raw_rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    H.jwrite(OUT / "h_conflicts.json", {"schema": "benchmark2000_h_conflicts_14201/1", "n": len(conflicts), "conflicts": conflicts})
    wcsv(OUT / "h_failures.csv", failures_list)
    H.jwrite(OUT / "representative_cases.json", {"generated_at": H.ts(), "n": len(cases), "cases": cases})
    md = ["# §14.201 H组代表性案例（自动选取，非人工审核）\n"]
    for c in cases:
        md.append(f"## {c['category']} — `{c['sample_id']}`\n")
        md.append(f"- 真值：{c['truth']}")
        md.append(f"- 说明：{c['note']}")
        md.append(f"- H：formal={c['H']['formal_overall']}/{c['H']['formal_local']} raw={c['H']['raw_overall']}/{c['H']['raw_local']} status={c['H']['parse_status']} failure={c['H']['failure_type']} elapsed={c['H']['elapsed_s']}s tokens={c['H']['input_tokens']}/{c['H']['generated_tokens']}")
        md.append(f"- H report：{c['H']['report']}")
        md.append(f"- H raw output：```\n{c['H']['output_raw']}\n```")
        for g in AG_GROUPS:
            gg = c["groups"].get(g) or {}
            md.append(f"- {g}: formal={gg.get('formal_overall')}/{gg.get('formal_local')} raw={gg.get('raw_overall')}/{gg.get('raw_local')} probe={gg.get('score_probe')} trufor={gg.get('score_trufor')} order={gg.get('executed_order')} calls={gg.get('expert_calls')} tokens={gg.get('input_tokens')}/{gg.get('generated_tokens')} report={(gg.get('report_text') or '')[:300]}")
        md.append("")
    (OUT / "representative_cases.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps({"H_overall_formal": blocks["H_qwen"]["overall_formal"],
                      "H_overall_raw": blocks["H_qwen"]["overall_raw"],
                      "H_local_formal": blocks["H_qwen"]["local_formal"],
                      "H_parse_summary": summary["H_parse_summary"],
                      "n_paired": len(paired), "n_cases": len(cases)}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
