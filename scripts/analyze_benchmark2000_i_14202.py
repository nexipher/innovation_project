#!/usr/bin/env python3
"""§14.202 I FakeVLM unified analysis on frozen benchmark2000.

Reuses existing A-G per_image_long/wide and H per_image_comparison results
(no rerun); adds I from official Frozen FakeVLM records. Produces:
- I official/formal + sensitivity parsing metrics, explanation/outcome/anomaly
  statistics, stratified results, per-image comparison A-I, raw outputs,
  disagreements, representative cases;
- paired McNemar/bootstrap comparisons I vs H/F/G/A/D/E and all A-I overall pairs;
- A-I metrics tables by group/module/dataset/content/truth/breakdown and costs.
FakeVLM is image-level only: local labels/localization are N/A (no local
predictions assigned). Direction for I-vs-control rows: delta = I - control;
I_correct_control_wrong = rescued by I; I_wrong_control_correct = worsened vs control."""
from __future__ import annotations
import collections, csv, json, math, random, statistics, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import i_fakevlm_14202_common as I
import eval_metrics_confusion_14199_8 as M

OUT = I.ANALYSIS
AG_GROUPS = ["A_probe", "B_trufor", "C_pim", "F_fast", "G_auto_deep", "D_fixed_dual", "E_fixed_triple"]
GROUPS9 = AG_GROUPS + ["H_qwen", "I_fakevlm"]
OVERALL_GROUPS = ["A_probe", "F_fast", "G_auto_deep", "D_fixed_dual", "E_fixed_triple", "H_qwen", "I_fakevlm"]
LOCAL_GROUPS = ["B_trufor", "G_auto_deep", "D_fixed_dual", "E_fixed_triple", "H_qwen"]
I_PAIR_CONTROLS = ["H_qwen", "F_fast", "G_auto_deep", "A_probe", "D_fixed_dual", "E_fixed_triple"]


def r4(v):
    if v is None: return None
    try: return round(float(v), 4)
    except Exception: return None


def rate(a, b):
    return round(float(a) / float(b), 4) if b else None


def safe_mean(vals):
    vals = [float(v) for v in vals if isinstance(v, (int, float))]
    return round(sum(vals) / len(vals), 4) if vals else None


def percentile(vals, q):
    if not vals: return None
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
            w.writerow({k: ("" if r.get(k) is None else (json.dumps(r.get(k), ensure_ascii=False)
                                                        if isinstance(r.get(k), (dict, list)) else r.get(k)))
                        for k in fields})


def load_i_records():
    recs = {}
    failures = []
    for b in range(1, 101):
        d = I.batch_dir(b)
        rows = I.jload(d / "records.json", None)
        if not isinstance(rows, list):
            rows = I._read_jsonl(d / "records.jsonl")
        for r in rows:
            if isinstance(r, dict) and r.get("sample_id"):
                recs[r["sample_id"]] = r
        for f in (I.jload(d / "failures.json", []) or []):
            failures.append(f)
    return recs, failures


def load_h_comparison():
    rows = I.jload(I.H_ANALYSIS / "per_image_comparison.json", [])
    if len(rows) != 2000:
        raise SystemExit(f"H per_image_comparison incomplete: {len(rows)}")
    return {r["sample_id"]: r for r in rows}


def load_ag_per_image_long():
    rows = I.jload(I.AG_ANALYSIS / "per_image_long.json", [])
    out = collections.defaultdict(dict)
    for r in rows:
        g = r.get("group"); sid = r.get("sample_id")
        if g and sid:
            out[g][sid] = r
    return out


def state_of(truth_val, pred, group, dim):
    if dim == "overall":
        if truth_val not in ("Real", "Fake"): return "unlabeled"
        if group not in OVERALL_GROUPS: return "not_applicable"
        if pred in (I.SYSTEM_FAILURE, I.UNPARSEABLE) or pred is None:
            return "system_failure"
        if pred == "Uncertain": return "abstain"
        return "correct" if pred == truth_val else "wrong"
    if truth_val not in ("Tampered", "Not tampered"): return "unlabeled"
    if group not in LOCAL_GROUPS: return "not_applicable"
    if pred in (I.SYSTEM_FAILURE, I.UNPARSEABLE) or pred is None:
        return "system_failure"
    if pred == "Uncertain": return "abstain"
    return "correct" if pred == truth_val else "wrong"


def load_features(truth, sids, i_recs, h_rows):
    features = {g: {} for g in GROUPS9}
    for sid in sids:
        hrow = h_rows[sid]
        for g in AG_GROUPS:
            features[g][sid] = {
                "group": g, "sample_id": sid,
                "formal_overall": hrow.get(f"{g}__formal_overall"),
                "raw_overall": hrow.get(f"{g}__raw_overall"),
                "formal_local": hrow.get(f"{g}__formal_local"),
                "raw_local": hrow.get(f"{g}__raw_local"),
                "overall_state": hrow.get(f"{g}__overall_state"),
                "local_state": hrow.get(f"{g}__local_state"),
                "local_applicable": g in LOCAL_GROUPS,
                "system_failure": (hrow.get(f"{g}__formal_overall") == I.SYSTEM_FAILURE),
            }
        features["H_qwen"][sid] = {
            "group": "H_qwen", "sample_id": sid,
            "formal_overall": hrow.get("H_qwen__formal_overall"),
            "raw_overall": hrow.get("H_qwen__raw_overall"),
            "formal_local": hrow.get("H_qwen__formal_local"),
            "raw_local": hrow.get("H_qwen__raw_local"),
            "overall_state": hrow.get("H_qwen__overall_state"),
            "local_state": hrow.get("H_qwen__local_state"),
            "local_applicable": True,
            "system_failure": hrow.get("H_qwen__formal_overall") == I.SYSTEM_FAILURE,
            "parse_status": hrow.get("H_parse_status"),
            "failure_type": hrow.get("H_failure_type"),
            "label_conflict": hrow.get("H_label_conflict"),
            "report_text": hrow.get("H_report"),
            "output_raw": hrow.get("H_output_raw"),
            "elapsed_s": hrow.get("H_elapsed_s"),
            "input_tokens": hrow.get("H_input_tokens"),
            "generated_tokens": hrow.get("H_generated_tokens"),
            "trace_path": hrow.get("H_trace_path"),
        }
        r = i_recs[sid]
        p = r.get("parsed") or {}
        lab = p.get("official_label") or I.UNPARSEABLE
        features["I_fakevlm"][sid] = {
            "group": "I_fakevlm", "sample_id": sid,
            "formal_overall": lab, "raw_overall": lab,
            "inference_failed": bool(r.get("inference_failed")),
            "formal_metric": "SYSTEM_FAILURE" if lab in (I.UNPARSEABLE, I.SYSTEM_FAILURE) else lab,
            "raw_metric": "SYSTEM_FAILURE" if lab in (I.UNPARSEABLE, I.SYSTEM_FAILURE) else lab,
            "formal_local": None, "raw_local": None,
            "local_applicable": False,
            "system_failure": not bool(p.get("formal_accepted")),
            "official_rule": p.get("official_rule"),
            "sens_label": p.get("sens_label"), "sens_rule": p.get("sens_rule"),
            "parse_disagreement": bool(p.get("parse_disagreement")),
            "outcome_category": p.get("outcome_category"),
            "explanation_present": bool(p.get("explanation_present")),
            "abnormal_char_flag": bool(p.get("abnormal_char_flag")),
            "repetition_flag": bool(p.get("repetition_flag")),
            "truncated": bool(r.get("reached_max_new_tokens_256")),
            "generated_finish_reason": r.get("generation_finish_reason"),
            "response_official": r.get("response_official"),
            "generated_text": r.get("generated_text"),
            "full_decode": r.get("full_decode"),
            "report_text": r.get("response_official"),
            "output_raw": r.get("response_official"),
            "elapsed_s": r.get("elapsed_s"),
            "input_tokens": (r.get("input_stats") or {}).get("prompt_nonpad_tokens"),
            "input_tokens_padded": (r.get("input_stats") or {}).get("input_tokens_padded"),
            "image_tokens": (r.get("input_stats") or {}).get("image_tokens"),
            "generated_tokens": r.get("generated_token_count_including_eos"),
            "generated_text_tokens": r.get("generated_token_count_text"),
            "batch_segment_size": r.get("batch_segment_size"),
            "batch_generate_s": r.get("batch_generate_s"),
            "segment_peak_vram_alloc_gb": r.get("segment_peak_vram_alloc_gb"),
            "segment_peak_vram_reserved_gb": r.get("segment_peak_vram_reserved_gb"),
            "trace_path": r.get("trace_path"),
            "image_sha256": r.get("image_sha256"),
            "official_question": r.get("official_question"),
            "official_question_sha256": r.get("official_question_sha256"),
            "generated_token_ids": r.get("generated_token_ids"),
            "eos_token_generated": r.get("eos_token_generated"),
            "abnormal_chars": p.get("abnormal_chars"),
            "repetition_max_8gram_count": p.get("repetition_max_8gram_count"),
            "repetition_max_char_run": p.get("repetition_max_char_run"),
        }
    return features


def rows_for(features, truth, group, sids):
    out = []
    for sid in sids:
        f = features[group].get(sid) or {}
        t = truth.get(sid) or {}
        out.append({
            "sample_id": sid, "group": group,
            "truth_overall": t.get("truth_overall"), "truth_local": t.get("truth_local"),
            "formal_overall": f.get("formal_overall"), "raw_overall": f.get("raw_overall"),
            "formal_metric": f.get("formal_metric", f.get("formal_overall")),
            "raw_metric": f.get("raw_metric", f.get("raw_overall")),
            "formal_local": f.get("formal_local"), "raw_local": f.get("raw_local"),
            "overall_state": state_of(t.get("truth_overall"), f.get("formal_overall"), group, "overall"),
            "local_state": state_of(t.get("truth_local"), f.get("formal_local"), group, "local"),
        })
    return out


def overall_metrics(rows, pred_key, truth_key="truth_overall"):
    m = M.overall_class_metrics(rows, pred_key, truth_key)
    f1s = [x for x in (m.get("real_f1"), m.get("fake_f1")) if isinstance(x, (int, float))]
    recs = [x for x in (m.get("real_recall"), m.get("fake_recall")) if isinstance(x, (int, float))]
    m["macro_f1"] = r4(sum(f1s) / len(f1s)) if f1s else None
    m["balanced_accuracy"] = r4(sum(recs) / len(recs)) if recs else None
    m["coverage"] = r4((m["n"] - m["abstain"] - m["system_failure"]) / m["n"]) if m.get("n") else None
    return m


def metric_block(features, truth, group, sids):
    rows = rows_for(features, truth, group, sids)
    out = {"group": group, "n": len(rows)}
    if group in OVERALL_GROUPS:
        if group == "I_fakevlm":
            out["overall_formal"] = overall_metrics(rows, "formal_metric")
            out["overall_raw"] = overall_metrics(rows, "raw_metric")
        else:
            out["overall_formal"] = overall_metrics(rows, "formal_overall")
            out["overall_raw"] = overall_metrics(rows, "raw_overall")
    else:
        out["overall_formal"] = None; out["overall_raw"] = None
    if group in LOCAL_GROUPS:
        out["local_formal"] = M.local_detection_metrics(rows, "formal_local", "truth_local")
        out["local_raw"] = M.local_detection_metrics(rows, "raw_local", "truth_local")
        out["joint"] = joint_block(rows) if group in ("G_auto_deep", "D_fixed_dual", "E_fixed_triple", "H_qwen") else None
    else:
        out["local_formal"] = None; out["local_raw"] = None; out["joint"] = None
    if group == "I_fakevlm":
        sel = [features[group][sid] for sid in sids]
        of = out["overall_formal"] or {}
        of["unparseable_n"] = sum(1 for f in sel if f.get("formal_overall") == I.UNPARSEABLE and not f.get("inference_failed"))
        of["inference_failure_n"] = sum(1 for f in sel if f.get("inference_failed"))
        of["system_failure_note"] = "system_failure = UNPARSEABLE + inference_failure (no abstain option)"
        out["unparseable_n"] = of["unparseable_n"]
        out["inference_failure_n"] = of["inference_failure_n"]
    return out


def joint_block(rows):
    c = collections.Counter()
    for r in rows:
        o, l = r["overall_state"], r["local_state"]
        c[f"{o}|{l}"] += 1
        if o == "correct" and l == "correct": c["both_correct"] += 1
        if o == "correct" and l == "wrong": c["overall_correct_local_wrong"] += 1
        if o == "wrong" and l == "correct": c["overall_wrong_local_correct"] += 1
        if o == "correct" and l == "abstain": c["overall_correct_local_abstain"] += 1
        if o == "abstain" and l == "correct": c["overall_abstain_local_correct"] += 1
        if o == "correct" and l == "system_failure": c["overall_correct_local_sf"] += 1
        if o == "system_failure" and l == "correct": c["overall_sf_local_correct"] += 1
    n = sum(v for k, v in c.items() if "|" in k)
    return {"n": n, "both_correct": c.get("both_correct", 0),
            "both_correct_rate": rate(c.get("both_correct", 0), n),
            "overall_correct_local_wrong": c.get("overall_correct_local_wrong", 0),
            "overall_wrong_local_correct": c.get("overall_wrong_local_correct", 0),
            "overall_abstain_local_correct": c.get("overall_abstain_local_correct", 0),
            "overall_correct_local_abstain": c.get("overall_correct_local_abstain", 0),
            "overall_correct_local_sf": c.get("overall_correct_local_sf", 0),
            "overall_sf_local_correct": c.get("overall_sf_local_correct", 0),
            "transition_counts": {k.replace("|", "__"): v for k, v in sorted(c.items()) if "|" in k}}


def flatten_metric_row(group, dim, stratum, n, block):
    row = {"group": group, "dimension": dim, "stratum": stratum, "n": n}
    for mode in ("overall_formal", "overall_raw", "local_formal", "local_raw"):
        b = block.get(mode) or {}
        if not b: continue
        for k in ("accuracy", "macro_f1", "balanced_accuracy", "coverage", "valid_answer_accuracy",
                  "real_precision", "real_recall", "real_f1", "fake_precision", "fake_recall", "fake_f1",
                  "real_tp", "real_fp", "real_abstain", "real_system_failure",
                  "fake_tp", "fake_fn_as_real", "fake_abstain", "fake_system_failure",
                  "abstain", "system_failure", "correct", "wrong", "n", "unparseable_n", "inference_failure_n",
                  "precision", "recall", "f1", "tp", "fp", "fn", "tn",
                  "fn_explicit_not_tampered", "fn_uncertain", "fn_system_failure",
                  "edited_n", "unedited_n", "tampered_detection_rate", "unedited_fp_rate"):
            row[f"{mode}_{k}"] = b.get(k)
    j = block.get("joint") or {}
    for k in ("both_correct", "both_correct_rate", "overall_correct_local_wrong", "overall_wrong_local_correct",
              "overall_correct_local_abstain", "overall_abstain_local_correct"):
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
        "content_label": lambda t: t.get("content_label"),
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
        for g in GROUPS9:
            strata = collections.defaultdict(list)
            for sid in sids:
                strata[str(fn(truth.get(sid) or {}))].append(sid)
            for st, ss in sorted(strata.items()):
                block = metric_block(features, truth, g, ss)
                rows.append(flatten_metric_row(g, dim, st, len(ss), block))
        tables[dim] = rows
    return tables


# ---------------- bootstrap / paired tests ----------------
def code_overall(rows, pred_key="formal_overall"):
    """Encode truth/pred for fast resampling: 0 rr,1 rf,2 r_other,3 fr,4 ff,5 f_other."""
    arr = np.zeros(len(rows), dtype=np.int8)
    for i, r in enumerate(rows):
        t = r.get("truth_overall"); p = r.get(pred_key)
        tf = 1 if t == "Fake" else 0
        if p == "Real": pc = 0
        elif p == "Fake": pc = 1
        else: pc = 2
        arr[i] = tf * 3 + pc
    return arr


def macro_f1_from_codes(codes):
    c = np.bincount(codes, minlength=6)
    rr, rf, ro, fr, ff, fo = [float(x) for x in c]
    def f1(tp, pred_pos, truth_pos):
        if pred_pos == 0 or truth_pos == 0: return None
        p = tp / pred_pos; r = tp / truth_pos
        return 2 * p * r / (p + r) if (p + r) > 0 else 0.0
    real_f1 = f1(rr, rr + fr, rr + rf + ro)
    fake_f1 = f1(ff, ff + rf, ff + fr + fo)
    vals = [x for x in (real_f1, fake_f1) if x is not None]
    return sum(vals) / len(vals) if vals else None


def acc_from_codes(codes):
    c = np.bincount(codes, minlength=6)
    n = int(c.sum())
    return float(c[0] + c[4]) / n if n else None


def bootstrap_ci_arrays(values, seed=0, n_boot=2000):
    """values: 1D array per sample (e.g., delta in percentage points)."""
    vals = np.asarray(values, dtype=float); n = len(vals)
    if n == 0: return None
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    means = vals[idx].mean(axis=1)
    return [round(float(np.percentile(means, 2.5)), 2), round(float(np.percentile(means, 97.5)), 2)]


def bootstrap_delta_f1_ci(codes_base, codes_ctrl, seed=0, n_boot=1000):
    n = len(codes_base)
    if not n: return None
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    diffs = []
    for j in range(n_boot):
        a = macro_f1_from_codes(codes_base[idx[j]])
        b = macro_f1_from_codes(codes_ctrl[idx[j]])
        if a is not None and b is not None:
            diffs.append((b - a) * 100.0)  # control (b) - baseline (a), matches f1_delta sign
    if not diffs: return None
    return [round(float(np.percentile(diffs, 2.5)), 2), round(float(np.percentile(diffs, 97.5)), 2)]


def paired_pair(features, truth, sids, baseline, control, dim, include_f1_ci=True):
    b_rows = rows_for(features, truth, baseline, sids)
    c_rows = rows_for(features, truth, control, sids)
    b_by = {r["sample_id"]: r for r in b_rows}
    c_by = {r["sample_id"]: r for r in c_rows}
    key = "overall_state" if dim == "overall" else "local_state"
    valid_ids = [sid for sid in sids if b_by[sid][key] not in ("unlabeled", "not_applicable")
                 and c_by[sid][key] not in ("unlabeled", "not_applicable")]
    n = len(valid_ids)
    b_corr = sum(1 for s in valid_ids if b_by[s][key] == "correct")
    c_corr = sum(1 for s in valid_ids if c_by[s][key] == "correct")
    b_only = [s for s in valid_ids if b_by[s][key] == "correct" and c_by[s][key] != "correct"]
    c_only = [s for s in valid_ids if b_by[s][key] != "correct" and c_by[s][key] == "correct"]
    b_wrong_c_correct = len(c_only); b_correct_c_wrong = len(b_only)
    p = M.mcnemar_exact_two_sided(b_wrong_c_correct, b_correct_c_wrong)
    delta_pp = (c_corr - b_corr) / n * 100.0 if n else None
    diff = np.array([int(c_by[s][key] == "correct") - int(b_by[s][key] == "correct") for s in valid_ids], dtype=float) * 100.0
    acc_ci = bootstrap_ci_arrays(diff, seed=0, n_boot=2000)
    if dim == "overall":
        b_codes = code_overall(b_rows, "formal_metric" if baseline == "I_fakevlm" else "formal_overall")
        c_codes = code_overall(c_rows, "formal_metric" if control == "I_fakevlm" else "formal_overall")
        valid_set = set(valid_ids); sel = np.array([i for i, r in enumerate(b_rows) if r["sample_id"] in valid_set], dtype=int)
        b_codes_v = b_codes[sel]; c_codes_v = c_codes[sel]
    else:
        # local F1 codes: 0 tt,1 tn,2 t_other,3 nt,4 nn,5 nt_other? use generic local macro? use Tampered F1 delta like H
        b_codes_v = c_codes_v = None
    b_f1 = macro_f1_from_codes(b_codes_v) if b_codes_v is not None else (
        M.local_detection_metrics(b_rows, "formal_local", "truth_local").get("f1"))
    c_f1 = macro_f1_from_codes(c_codes_v) if c_codes_v is not None else (
        M.local_detection_metrics(c_rows, "formal_local", "truth_local").get("f1"))
    if dim == "overall":
        f1_delta = (c_f1 - b_f1) * 100.0 if b_f1 is not None and c_f1 is not None else None
        f1_ci = bootstrap_delta_f1_ci(b_codes_v, c_codes_v, seed=0, n_boot=1000) if include_f1_ci else None
    else:
        # local F1 delta bootstrap: use F1 Tampered only (same as H local_f1_from_rows)
        def local_f1(rows, pred_key, truth_key):
            tp = sum(1 for r in rows if r.get(truth_key) == "Tampered" and r.get(pred_key) == "Tampered")
            fp = sum(1 for r in rows if r.get(truth_key) == "Not tampered" and r.get(pred_key) == "Tampered")
            fn = sum(1 for r in rows if r.get(truth_key) == "Tampered" and r.get(pred_key) != "Tampered")
            pr = tp / (tp + fp) if (tp + fp) else 0.0
            rr = tp / (tp + fn) if (tp + fn) else 0.0
            return 2 * pr * rr / (pr + rr) if pr + rr else 0.0
        b_f1 = local_f1([b_by[s] for s in valid_ids], "formal_local", "truth_local")
        c_f1 = local_f1([c_by[s] for s in valid_ids], "formal_local", "truth_local")
        f1_delta = (c_f1 - b_f1) * 100.0
        f1_ci = None
        if include_f1_ci:
            rng = np.random.default_rng(0); diffs = []
            bb = [b_by[s] for s in valid_ids]; cc = [c_by[s] for s in valid_ids]
            for _ in range(1000):
                idx = rng.integers(0, n, size=n)
                bs = [bb[i] for i in idx]; cs = [cc[i] for i in idx]
                diffs.append((local_f1(cs, "formal_local", "truth_local") - local_f1(bs, "formal_local", "truth_local")) * 100.0)
            f1_ci = [round(float(np.percentile(diffs, 2.5)), 2), round(float(np.percentile(diffs, 97.5)), 2)]
    trans = collections.Counter(f"{b_by[s][key]}->{c_by[s][key]}" for s in valid_ids)
    def cnt(rows_by, state):
        return sum(1 for s in valid_ids if rows_by[s][key] == state)
    return {
        "baseline": baseline, "control": control, "dimension": dim,
        "direction": "delta = control - baseline (positive means control better)",
        "n": n, "baseline_correct": b_corr, "control_correct": c_corr,
        "baseline_accuracy": rate(b_corr, n), "control_accuracy": rate(c_corr, n),
        "delta_control_minus_baseline_pp": round(delta_pp, 2) if delta_pp is not None else None,
        "baseline_wrong_control_correct_n": b_wrong_c_correct,
        "baseline_correct_control_wrong_n": b_correct_c_wrong,
        "net_rescue_control_n": c_corr - b_corr,
        "baseline_only_correct_ids": b_only[:200],
        "control_only_correct_ids": c_only[:200],
        "mcnemar_exact_p": round(p, 8),
        "paired_bootstrap_ci95_delta_pp": acc_ci,
        "baseline_F1": round(b_f1, 4) if b_f1 is not None else None,
        "control_F1": round(c_f1, 4) if c_f1 is not None else None,
        "delta_F1_control_minus_baseline": round(c_f1 - b_f1, 4) if b_f1 is not None and c_f1 is not None else None,
        "paired_bootstrap_ci95_delta_F1_pp": f1_ci if include_f1_ci else None,
        "baseline_abstain_n": cnt(b_by, "abstain"), "control_abstain_n": cnt(c_by, "abstain"),
        "baseline_system_failure_n": cnt(b_by, "system_failure"), "control_system_failure_n": cnt(c_by, "system_failure"),
        "transitions": dict(sorted(trans.items())),
        "F1_definition": ("Macro-F1 (Real/Fake)" if dim == "overall" else "Local Tampered F1"),
    }


def i_vs_control_pair(features, truth, sids, control, dim="overall"):
    """Intuitive I perspective: delta = I - control; rescue=control_wrong_I_correct."""
    base = paired_pair(features, truth, sids, control, "I_fakevlm", dim, include_f1_ci=True)
    n = base["n"]
    # full per-image id lists for I-vs-control rescue/worsen analysis
    b_rows = {r["sample_id"]: r for r in rows_for(features, truth, control, sids)}
    i_rows = {r["sample_id"]: r for r in rows_for(features, truth, "I_fakevlm", sids)}
    valid_ids = [s for s in sids if b_rows[s]["overall_state"] not in ("unlabeled", "not_applicable")
                 and i_rows[s]["overall_state"] not in ("unlabeled", "not_applicable")]
    i_only = [s for s in valid_ids if i_rows[s]["overall_state"] == "correct" and b_rows[s]["overall_state"] != "correct"]
    c_only = [s for s in valid_ids if i_rows[s]["overall_state"] != "correct" and b_rows[s]["overall_state"] == "correct"]
    i_corr = base["control_correct"]; c_corr = base["baseline_correct"]
    return {
        "pair": f"I_vs_{control}", "I_control": control, "dimension": dim,
        "direction": "delta = I - control (positive means I better)",
        "n": n, "I_correct": i_corr, "control_correct": c_corr,
        "I_accuracy": base["control_accuracy"], "control_accuracy": base["baseline_accuracy"],
        "delta_I_minus_control_pp": base["delta_control_minus_baseline_pp"],
        "I_correct_control_wrong_n": len(i_only),
        "I_wrong_control_correct_n": len(c_only),
        "net_rescue_I_n": i_corr - c_corr,
        "I_correct_control_wrong_ids": i_only,
        "I_wrong_control_correct_ids": c_only,
        "mcnemar_exact_p": base["mcnemar_exact_p"],
        "paired_bootstrap_ci95_delta_I_minus_control_pp": base["paired_bootstrap_ci95_delta_pp"],
        "I_F1": base["control_F1"], "control_F1": base["baseline_F1"],
        "delta_F1_I_minus_control": base["delta_F1_control_minus_baseline"],
        "paired_bootstrap_ci95_delta_F1_I_minus_control_pp": base["paired_bootstrap_ci95_delta_F1_pp"],
        "I_abstain_n": base["control_abstain_n"], "control_abstain_n": base["baseline_abstain_n"],
        "I_system_failure_n": base["control_system_failure_n"], "control_system_failure_n": base["baseline_system_failure_n"],
        "transitions_control_to_I": dict(base["transitions"]),
        "F1_definition": base["F1_definition"],
    }


# ---------------- I outcome / sensitivity / diagnostics ----------------
def outcome_counts_for_sids(i_recs, truth, sids):
    c = collections.Counter()
    for sid in sids:
        r = i_recs[sid]; p = r.get("parsed") or {}; t = truth.get(sid) or {}
        lab = p.get("official_label") or I.UNPARSEABLE
        sl = p.get("sens_label") or I.UNPARSEABLE
        oc = p.get("outcome_category")
        c[f"outcome__{oc}"] += 1
        c["n"] += 1
        if lab == t.get("truth_overall"): c["correct"] += 1
        elif lab in ("Real", "Fake"): c["wrong"] += 1
        elif p.get("inference_failed"): c["inference_failure"] += 1
        else: c["unparseable"] += 1
        if sl == t.get("truth_overall"): c["sens_correct"] += 1
        elif sl in ("Real", "Fake"): c["sens_wrong"] += 1
        else: c["sens_unparseable"] += 1
        if p.get("explanation_present"): c["explanation_present"] += 1
        if p.get("abnormal_char_flag"): c["abnormal_char"] += 1
        if p.get("repetition_flag"): c["repetition"] += 1
        if r.get("reached_max_new_tokens_256"): c["reached_256"] += 1
        if p.get("parse_disagreement"): c["parse_disagreement"] += 1
        if p.get("formal_accepted"): c["accepted"] += 1
        if lab == "Real": c["pred_real"] += 1
        if lab == "Fake": c["pred_fake"] += 1
    n = c.get("n", 0)
    return {
        "n": n, "correct": c.get("correct", 0), "wrong": c.get("wrong", 0),
        "accuracy": rate(c.get("correct", 0), n),
        "unparseable": c.get("unparseable", 0), "inference_failure": c.get("inference_failure", 0),
        "accepted": c.get("accepted", 0), "accepted_rate": rate(c.get("accepted", 0), n),
        "pred_real_n": c.get("pred_real", 0), "pred_fake_n": c.get("pred_fake", 0),
        "sens_correct": c.get("sens_correct", 0), "sens_wrong": c.get("sens_wrong", 0),
        "sens_unparseable": c.get("sens_unparseable", 0), "sens_accuracy": rate(c.get("sens_correct", 0), n),
        "parse_disagreement": c.get("parse_disagreement", 0),
        "normal_classification_and_explanation": c.get("outcome__normal_classification_and_explanation", 0),
        "label_only": c.get("outcome__label_only", 0),
        "unparseable_outcome": c.get("outcome__unparseable", 0),
        "inference_failure_outcome": c.get("outcome__inference_failure", 0),
        "explanation_present": c.get("explanation_present", 0),
        "explanation_rate": rate(c.get("explanation_present", 0), n),
        "explanation_rate_among_accepted": rate(c.get("outcome__normal_classification_and_explanation", 0), c.get("accepted", 0)),
        "abnormal_char": c.get("abnormal_char", 0), "abnormal_char_rate": rate(c.get("abnormal_char", 0), n),
        "repetition": c.get("repetition", 0), "repetition_rate": rate(c.get("repetition", 0), n),
        "reached_256": c.get("reached_256", 0), "reached_256_rate": rate(c.get("reached_256", 0), n),
    }


def main():
    I.ensure_dirs()
    truth = I.load_truth_dict()
    inputs = I.jload(I.DATA / "inputs.json", [])
    sids = [x["sample_id"] for x in inputs]
    i_recs, failures = load_i_records()
    if len(i_recs) != 2000 or set(i_recs) != set(sids):
        raise SystemExit(f"I records incomplete: {len(i_recs)}/2000")
    h_rows = load_h_comparison()
    if set(h_rows) != set(sids):
        raise SystemExit("H per_image comparison sample ids mismatch")
    ag_long = load_ag_per_image_long()
    features = load_features(truth, sids, i_recs, h_rows)
    # per-group metrics
    blocks = {g: metric_block(features, truth, g, sids) for g in GROUPS9}
    # I parse/sensitivity/outcome overall
    i_outcomes = outcome_counts_for_sids(i_recs, truth, sids)
    sens_conf = collections.Counter()
    disagreements = []
    for sid in sids:
        r = i_recs[sid]; p = r.get("parsed") or {}; t = truth.get(sid) or {}
        ol = p.get("official_label") or I.UNPARSEABLE
        sl = p.get("sens_label") or I.UNPARSEABLE
        sens_conf[f"{ol}->{sl}"] += 1
        if p.get("parse_disagreement"):
            disagreements.append({
                "sample_id": sid, "truth_overall": t.get("truth_overall"),
                "truth_group": t.get("truth_group"), "module": t.get("module"),
                "dataset": t.get("dataset"), "content_class": t.get("content_class"),
                "official_label": ol, "official_rule": p.get("official_rule"),
                "sens_label": sl, "sens_rule": p.get("sens_rule"),
                "official_correct": ol == t.get("truth_overall"),
                "sens_correct": sl == t.get("truth_overall"),
                "response_official": r.get("response_official"),
                "generated_text": r.get("generated_text"),
                "full_decode": r.get("full_decode"),
                "official_random_fallback_used": bool(p.get("official_random_fallback_used")),
            })
    sens_rows = rows_for(features, truth, "I_fakevlm", sids)
    # metrics on sensitivity labels
    sens_metric_rows = []
    for r in sens_rows:
        sid = r["sample_id"]; sl = (i_recs[sid].get("parsed") or {}).get("sens_label") or I.UNPARSEABLE
        sens_metric_rows.append({"truth_overall": r["truth_overall"],
                                 "sens_metric": "SYSTEM_FAILURE" if sl == I.UNPARSEABLE else sl})
    i_sens_metrics = overall_metrics(sens_metric_rows, "sens_metric")
    i_sens_metrics["unparseable_n"] = sum(1 for r in sens_metric_rows if r["sens_metric"] == "SYSTEM_FAILURE")
    i_sens_metrics["note"] = "independent whole-word generated-text-only sensitivity parser"

    # I outcomes stratified
    dims_out = {
        "truth_group": lambda t: t.get("truth_group"),
        "module": lambda t: t.get("module"),
        "content_class": lambda t: t.get("content_class"),
        "content_label": lambda t: t.get("content_label"),
        "dataset": lambda t: t.get("dataset"),
        "truth_overall": lambda t: t.get("truth_overall"),
        "edit_method": lambda t: t.get("edit_method"),
        "generator": lambda t: t.get("generator"),
        "mask_kind": lambda t: t.get("mask_kind"),
        "era_bin": lambda t: t.get("era_bin"),
        "history_seen_unseen": lambda t: "unseen" if t.get("history_unseen_dataset") else "seen",
    }
    out_rows = []
    for dim, fn in dims_out.items():
        strata = collections.defaultdict(list)
        for sid in sids:
            strata[str(fn(truth.get(sid) or {}))].append(sid)
        for st, ss in sorted(strata.items()):
            oc = outcome_counts_for_sids(i_recs, truth, ss)
            row = {"dimension": dim, "stratum": st}; row.update(oc)
            out_rows.append(row)

    # diagnostics summary
    abn_cp = collections.Counter()
    abn_ids = []
    rep_ids = []
    trunc_ids = []
    label_only_ids = []
    unparseable_ids = []
    for sid in sids:
        r = i_recs[sid]; p = r.get("parsed") or {}
        for x in (p.get("abnormal_chars") or []):
            abn_cp[x.get("codepoint")] += 1
        if p.get("abnormal_char_flag"): abn_ids.append(sid)
        if p.get("repetition_flag"): rep_ids.append(sid)
        if r.get("reached_max_new_tokens_256"): trunc_ids.append(sid)
        if p.get("outcome_category") == "label_only": label_only_ids.append(sid)
        if p.get("official_label") == I.UNPARSEABLE: unparseable_ids.append(sid)
    i_diag = {
        "schema": "benchmark2000_i_diagnostics_14202/1", "generated_at": I.ts(),
        "counts": {"abnormal_char_n": len(abn_ids), "repetition_n": len(rep_ids),
                   "reached_256_limit_n": len(trunc_ids), "label_only_n": len(label_only_ids),
                   "unparseable_n": len(unparseable_ids),
                   "inference_failure_n": sum(1 for r in i_recs.values() if r.get("inference_failed"))},
        "abnormal_codepoint_counts": dict(abn_cp),
        "abnormal_sample_ids": abn_ids[:300],
        "repetition_sample_ids": rep_ids[:300],
        "reached_256_sample_ids": trunc_ids[:300],
        "label_only_sample_ids": label_only_ids[:300],
        "unparseable_sample_ids": unparseable_ids[:300],
        "outcome_counts": i_outcomes,
        "note": "diagnostics are text-only independent flags; they do NOT alter official labels; truncation is counted separately, not auto-changed to UNPARSEABLE",
    }

    # stratified A-I metrics tables
    tables = build_stratified(features, truth, sids)
    # metrics_by_group rows
    rows_group = []
    for g in GROUPS9:
        b = blocks[g]; of = b.get("overall_formal") or {}; ow = b.get("overall_raw") or {}; lf = b.get("local_formal") or {}; lr = b.get("local_raw") or {}; j = b.get("joint") or {}
        row = {
            "group": g, "n": len(sids),
            "overall_applicable": g in OVERALL_GROUPS,
            "local_applicable": g in LOCAL_GROUPS,
            "overall_formal_accuracy": of.get("accuracy"), "overall_formal_macro_f1": of.get("macro_f1"),
            "overall_formal_balanced_accuracy": of.get("balanced_accuracy"),
            "overall_formal_real_precision": of.get("real_precision"), "overall_formal_real_recall": of.get("real_recall"),
            "overall_formal_real_f1": of.get("real_f1"), "overall_formal_fake_precision": of.get("fake_precision"),
            "overall_formal_fake_recall": of.get("fake_recall"), "overall_formal_fake_f1": of.get("fake_f1"),
            "overall_formal_real_tp": of.get("real_tp"), "overall_formal_real_fp": of.get("real_fp"),
            "overall_formal_fake_tp": of.get("fake_tp"), "overall_formal_fake_fn": of.get("fake_fn_as_real"),
            "overall_formal_abstain": of.get("abstain"), "overall_formal_system_failure": of.get("system_failure"),
            "overall_formal_coverage": of.get("coverage"), "overall_formal_valid_answer_accuracy": of.get("valid_answer_accuracy"),
            "overall_formal_unparseable": of.get("unparseable_n"),
            "overall_raw_accuracy": ow.get("accuracy"), "overall_raw_macro_f1": ow.get("macro_f1"),
            "overall_raw_abstain": ow.get("abstain"), "overall_raw_system_failure": ow.get("system_failure"),
            "local_formal_tp": lf.get("tp"), "local_formal_fp": lf.get("fp"), "local_formal_fn": lf.get("fn"), "local_formal_tn": lf.get("tn"),
            "local_formal_precision": lf.get("precision"), "local_formal_recall": lf.get("recall"), "local_formal_f1": lf.get("f1"),
            "local_formal_abstain": lf.get("abstain"), "local_formal_system_failure": lf.get("system_failure"),
            "local_formal_both_correct": j.get("both_correct"), "local_formal_both_correct_rate": j.get("both_correct_rate"),
            "joint_overall_correct_local_wrong": j.get("overall_correct_local_wrong"),
            "joint_overall_wrong_local_correct": j.get("overall_wrong_local_correct"),
            "local_raw_f1": lr.get("f1"),
        }
        if g == "I_fakevlm":
            row.update({
                "I_official_question_sha16": I.OFFICIAL_QUESTION_SHA16,
                "I_normal_classification_and_explanation": i_outcomes["normal_classification_and_explanation"],
                "I_label_only": i_outcomes["label_only"],
                "I_unparseable": i_outcomes["unparseable"],
                "I_inference_failure": i_outcomes["inference_failure"],
                "I_explanation_rate": i_outcomes["explanation_rate"],
                "I_explanation_rate_among_accepted": i_outcomes["explanation_rate_among_accepted"],
                "I_abnormal_char_n": i_outcomes["abnormal_char"],
                "I_repetition_n": i_outcomes["repetition"],
                "I_reached_256_limit_n": i_outcomes["reached_256"],
                "I_sensitivity_accuracy": i_sens_metrics.get("accuracy"),
                "I_sensitivity_macro_f1": i_sens_metrics.get("macro_f1"),
                "I_parse_disagreement_n": i_outcomes["parse_disagreement"],
            })
        rows_group.append(row)

    # paired I vs controls (overall only; local N/A for I)
    paired_i = [i_vs_control_pair(features, truth, sids, ctrl, "overall") for ctrl in I_PAIR_CONTROLS]
    # all pairs overall among OVERALL_GROUPS (direction control - baseline consistent with H report)
    paired_all = []
    for i_a in range(len(OVERALL_GROUPS)):
        for i_b in range(i_a + 1, len(OVERALL_GROUPS)):
            a, b = OVERALL_GROUPS[i_a], OVERALL_GROUPS[i_b]
            pp = paired_pair(features, truth, sids, a, b, "overall", include_f1_ci=False)
            paired_all.append({"pair": f"{b}_vs_{a}", "baseline": a, "control": b,
                               "delta_control_minus_baseline_pp": pp["delta_control_minus_baseline_pp"],
                               "n": pp["n"], "baseline_accuracy": pp["baseline_accuracy"],
                               "control_accuracy": pp["control_accuracy"],
                               "baseline_wrong_control_correct_n": pp["baseline_wrong_control_correct_n"],
                               "baseline_correct_control_wrong_n": pp["baseline_correct_control_wrong_n"],
                               "mcnemar_exact_p": pp["mcnemar_exact_p"],
                               "paired_bootstrap_ci95_delta_pp": pp["paired_bootstrap_ci95_delta_pp"],
                               "baseline_F1": pp["baseline_F1"], "control_F1": pp["control_F1"],
                               "delta_F1_control_minus_baseline": pp["delta_F1_control_minus_baseline"]})
    # rescue/worsen stratified vs H/F/G by truth_group/module/content/dataset
    rescue_rows = []
    for ctrl in ("H_qwen", "F_fast", "G_auto_deep"):
        b_rows = rows_for(features, truth, ctrl, sids)
        i_rows = rows_for(features, truth, "I_fakevlm", sids)
        b_by = {r["sample_id"]: r for r in b_rows}; i_by = {r["sample_id"]: r for r in i_rows}
        for dim, fn in {
            "truth_group": lambda t: t.get("truth_group"),
            "module": lambda t: t.get("module"),
            "content_class": lambda t: t.get("content_class"),
            "dataset": lambda t: t.get("dataset"),
        }.items():
            strata = collections.defaultdict(list)
            for sid in sids:
                if truth[sid].get("truth_overall") not in ("Real", "Fake"): continue
                strata[str(fn(truth[sid]))].append(sid)
            for st, ss in sorted(strata.items()):
                i_ok = sum(1 for s in ss if i_by[s]["overall_state"] == "correct")
                c_ok = sum(1 for s in ss if b_by[s]["overall_state"] == "correct")
                rescue = sum(1 for s in ss if i_by[s]["overall_state"] == "correct" and b_by[s]["overall_state"] != "correct")
                worsen = sum(1 for s in ss if i_by[s]["overall_state"] != "correct" and b_by[s]["overall_state"] == "correct")
                rescue_rows.append({
                    "control": ctrl, "dimension": dim, "stratum": st, "n": len(ss),
                    "I_correct": i_ok, "control_correct": c_ok,
                    "I_accuracy": rate(i_ok, len(ss)), "control_accuracy": rate(c_ok, len(ss)),
                    "delta_I_minus_control_pp": round((i_ok - c_ok) / len(ss) * 100.0, 2) if ss else None,
                    "I_correct_control_wrong_n_rescued_by_I": rescue,
                    "I_wrong_control_correct_n_worsened_vs_control": worsen,
                    "net_rescue_I": rescue - worsen,
                })

    # cost rows: reuse H cost CSV (A-H) + I row
    cost_rows = []
    h_cost_path = I.H_ANALYSIS / "cost_analysis.csv"
    if h_cost_path.exists():
        with h_cost_path.open(encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if r.get("group") != "I_fakevlm":
                    cost_rows.append(dict(r))
    walls = []; wall_sum = 0.0; peak_alloc = []; peak_res = []; smi_peak = []
    for b in range(1, 101):
        m = I.jload(I.batch_dir(b) / "run_meta.json", {}) or {}
        w = m.get("batch_wall_s")
        if isinstance(w, (int, float)):
            wall_sum += float(w); walls.append(float(w))
        for s in (m.get("segments") or []):
            if isinstance(s.get("peak_vram_alloc_gb"), (int, float)): peak_alloc.append(float(s["peak_vram_alloc_gb"]))
            if isinstance(s.get("peak_vram_reserved_gb"), (int, float)): peak_res.append(float(s["peak_vram_reserved_gb"]))
        gs = m.get("gpu_summary") or {}
        if isinstance(gs.get("mem_used_mb_max"), (int, float)): smi_peak.append(float(gs["mem_used_mb_max"]) / 1024.0)
    el = [float(r.get("elapsed_s")) for r in i_recs.values() if isinstance(r.get("elapsed_s"), (int, float))]
    tok_in_nonpad = [int((r.get("input_stats") or {}).get("prompt_nonpad_tokens") or 0) for r in i_recs.values()]
    tok_in_pad = [int((r.get("input_stats") or {}).get("input_tokens_padded") or 0) for r in i_recs.values()]
    tok_out_inc = [int(r.get("generated_token_count_including_eos") or 0) for r in i_recs.values()]
    tok_out_text = [int(r.get("generated_token_count_text") or 0) for r in i_recs.values()]
    i_cost = {
        "group": "I_fakevlm", "n_images": len(i_recs),
        "backend_concurrency": 1, "model_policy_mode": "external_fakevlm_official_hf_llava_16plus4",
        "batch_wall_s_sum": round(wall_sum, 3),
        "batch_wall_s_mean": round(wall_sum / len(walls), 3) if walls else None,
        "batches_present": len(walls),
        "batches_done": sum(1 for b in range(1, 101) if (I.jload(I.batch_dir(b) / "batch_done.json", {}) or {}).get("done")),
        "throughput_img_per_h_from_batch_wall": round(len(i_recs) * 3600.0 / wall_sum, 3) if wall_sum else None,
        "per_image_elapsed_mean_s": safe_mean(el),
        "per_image_elapsed_median_s": round(statistics.median(el), 4) if el else None,
        "per_image_elapsed_p90_s": round(percentile(el, 0.9), 4) if el else None,
        "per_image_elapsed_p95_s": round(percentile(el, 0.95), 4) if el else None,
        "per_image_e2e_mean_s": safe_mean(el),
        "per_image_e2e_median_s": round(statistics.median(el), 4) if el else None,
        "per_image_e2e_p90_s": round(percentile(el, 0.9), 4) if el else None,
        "per_image_e2e_p95_s": round(percentile(el, 0.95), 4) if el else None,
        "batch_wall_per_image_mean_s": round(wall_sum / len(i_recs), 4) if i_recs else None,
        "input_tokens_total": int(sum(tok_in_nonpad)),
        "input_tokens_mean": safe_mean(tok_in_nonpad),
        "input_tokens_padded_total": int(sum(tok_in_pad)),
        "input_tokens_padded_mean": safe_mean(tok_in_pad),
        "generated_tokens_total": int(sum(tok_out_inc)),
        "generated_tokens_mean": safe_mean(tok_out_inc),
        "generated_text_tokens_total": int(sum(tok_out_text)),
        "generated_text_tokens_mean": safe_mean(tok_out_text),
        "peak_vram_gb_max": max(peak_alloc) if peak_alloc else None,
        "peak_vram_gb_mean": safe_mean(peak_alloc),
        "peak_vram_reserved_gb_max": max(peak_res) if peak_res else None,
        "nvidia_smi_mem_used_mb_max": round(max(smi_peak) * 1024.0, 1) if smi_peak else None,
        "expert_calls_total": 0, "expert_calls_mean": 0.0,
        "program_injected_fixed_actions_total": 0, "program_injected_fixed_actions_mean": 0.0,
        "real_mllm_turns_total_after_fixed": len(i_recs),
        "real_mllm_turns_mean_after_fixed": 1.0,
        "format_retries_total": 0, "format_retries_mean": 0.0,
        "synthesis_elapsed_total_s": 0.0, "synthesis_elapsed_mean_s": 0.0,
        "synthesis_input_tokens_total": 0, "synthesis_generated_tokens_total": 0,
        "objective_validation_and_last_check_cost_note": "N/A: FakeVLM official single-turn image-level inference; no tools/experts/LAST CHECK/synthesis",
        "expert_calls_cached_verified": 0, "expert_calls_uncached_telemetry": 0,
        "cache_hit_rate_verified": None,
        "measured_cold_expert_mean_s": None,
        "online_estimated_mean_s_from_cold_expert_timing": None,
        "shared_cache_actual_expert_elapsed_mean_s": None,
        "cold_expert_estimated_mean_s": None,
        "shared_cache_saving_mean_s": None,
        "cost_definition_note": "FakeVLM official HuggingFace LlavaForConditionalGeneration BF16 FlashAttention-2, per frozen 20-image batch as 16+4 segments, workers=16 DataLoader, max_new_tokens=256; per-image elapsed = segment generate seconds / segment size allocated; batch_wall includes data loading/decode/landing; input_tokens_mean=nonpad prompt tokens incl 576 image tokens, padded=1024; peak_vram alloc/reserved from torch CUDA; no experts/turns/retries/synthesis. Backend differs from vLLM F/G/H; deltas cannot be solely attributed to model/explanation ability.",
    }
    cost_rows.append(i_cost)

    # per-image wide comparison (A-I)
    per_image = []
    for sid in sids:
        hrow = h_rows[sid]
        row = {"sample_id": sid, "batch": hrow.get("batch"), "order": hrow.get("order"),
               "dataset": hrow.get("dataset"), "module": hrow.get("module"),
               "truth_group": hrow.get("truth_group"), "truth_overall": hrow.get("truth_overall"),
               "truth_local": hrow.get("truth_local"), "content_class": hrow.get("content_class"),
               "content_label": hrow.get("content_label"), "era_bin": hrow.get("era_bin"),
               "edit_method": hrow.get("edit_method"), "generator": hrow.get("generator"),
               "mask_kind": hrow.get("mask_kind"), "mask_area_ratio": hrow.get("mask_area_ratio"),
               "history_unseen_dataset": hrow.get("history_unseen_dataset")}
        # copy existing A-H comparison columns
        for k, v in hrow.items():
            if k in row: continue
            if k.startswith(("A_probe__", "B_trufor__", "C_pim__", "F_fast__", "G_auto_deep__", "D_fixed_dual__", "E_fixed_triple__", "H_")):
                row[k] = v
        f = features["I_fakevlm"][sid]
        r = i_recs[sid]; p = r.get("parsed") or {}
        row.update({
            "I_fakevlm__formal_overall": f.get("formal_overall"),
            "I_fakevlm__raw_overall": f.get("raw_overall"),
            "I_fakevlm__formal_local": None, "I_fakevlm__raw_local": None,
            "I_fakevlm__overall_state": state_of(hrow.get("truth_overall"), f.get("formal_overall"), "I_fakevlm", "overall"),
            "I_fakevlm__local_state": "not_applicable",
            "I_fakevlm__local_applicable": False,
            "I_official_label": p.get("official_label"), "I_official_rule": p.get("official_rule"),
            "I_sens_label": p.get("sens_label"), "I_sens_rule": p.get("sens_rule"),
            "I_parse_disagreement": bool(p.get("parse_disagreement")),
            "I_outcome_category": p.get("outcome_category"),
            "I_explanation_present": bool(p.get("explanation_present")),
            "I_abnormal_char_flag": bool(p.get("abnormal_char_flag")),
            "I_repetition_flag": bool(p.get("repetition_flag")),
            "I_reached_256_limit": bool(r.get("reached_max_new_tokens_256")),
            "I_generation_finish_reason": r.get("generation_finish_reason"),
            "I_eos_token_generated": bool(r.get("eos_token_generated")),
            "I_generated_token_count_text": r.get("generated_token_count_text"),
            "I_generated_token_count_including_eos": r.get("generated_token_count_including_eos"),
            "I_input_tokens_padded": (r.get("input_stats") or {}).get("input_tokens_padded"),
            "I_prompt_nonpad_tokens": (r.get("input_stats") or {}).get("prompt_nonpad_tokens"),
            "I_image_tokens": (r.get("input_stats") or {}).get("image_tokens"),
            "I_elapsed_s": r.get("elapsed_s"),
            "I_batch_segment_size": r.get("batch_segment_size"),
            "I_segment_peak_vram_alloc_gb": r.get("segment_peak_vram_alloc_gb"),
            "I_image_sha256": r.get("image_sha256"),
            "I_question_sha256": r.get("official_question_sha256"),
            "I_response_official": r.get("response_official"),
            "I_generated_text": r.get("generated_text"),
            "I_full_decode": r.get("full_decode"),
            "I_trace_path": r.get("trace_path"),
            "I_parse_status": p.get("formal_status"),
            "I_inference_failed": bool(r.get("inference_failed")),
        })
        per_image.append(row)
    # raw outputs
    raw_rows = []
    for sid in sids:
        r = i_recs[sid]; p = r.get("parsed") or {}
        raw_rows.append({
            "sample_id": sid, "batch": r.get("batch"), "order": r.get("order"),
            "official_question": r.get("official_question"),
            "official_question_sha256": r.get("official_question_sha256"),
            "full_decode": r.get("full_decode"), "response_official": r.get("response_official"),
            "generated_text": r.get("generated_text"),
            "official_label": p.get("official_label"), "official_rule": p.get("official_rule"),
            "sens_label": p.get("sens_label"), "sens_rule": p.get("sens_rule"),
            "parse_disagreement": p.get("parse_disagreement"),
            "outcome_category": p.get("outcome_category"),
            "explanation_present": p.get("explanation_present"),
            "abnormal_char_flag": p.get("abnormal_char_flag"),
            "repetition_flag": p.get("repetition_flag"),
            "reached_256_limit": r.get("reached_max_new_tokens_256"),
            "generation_finish_reason": r.get("generation_finish_reason"),
            "generated_token_count_text": r.get("generated_token_count_text"),
            "generated_token_count_including_eos": r.get("generated_token_count_including_eos"),
            "input_tokens_padded": (r.get("input_stats") or {}).get("input_tokens_padded"),
            "prompt_nonpad_tokens": (r.get("input_stats") or {}).get("prompt_nonpad_tokens"),
            "image_tokens": (r.get("input_stats") or {}).get("image_tokens"),
            "elapsed_s": r.get("elapsed_s"), "batch_segment_size": r.get("batch_segment_size"),
            "image_sha256": r.get("image_sha256"), "trace_path": r.get("trace_path"),
        })

    # representative cases
    def fget(g, sid, key):
        return (features[g].get(sid) or {}).get(key)
    def st(g, sid, dim="overall"):
        return state_of((truth.get(sid) or {}).get("truth_overall"),
                        fget(g, sid, "formal_overall"), g, dim)
    cases = []
    def add_case(cat, sid, note):
        if not sid: return
        t = truth.get(sid) or {}
        hr = h_rows[sid]
        ag = {}
        for g in AG_GROUPS:
            gg = ag_long.get(g, {}).get(sid) or {}
            ag[g] = {k: gg.get(k) for k in ("formal_overall", "raw_overall", "formal_local", "raw_local",
                                           "report_text", "reasoning_text", "synthesis_text",
                                           "elapsed_s", "input_tokens", "generated_tokens")}
        ir = i_recs[sid]; ip = ir.get("parsed") or {}
        cases.append({
            "category": cat, "sample_id": sid, "note": note,
            "truth": {k: t.get(k) for k in ("sample_id", "dataset", "module", "truth_group", "truth_overall",
                                            "truth_local", "content_class", "content_label", "era_bin",
                                            "edit_method", "generator", "mask_kind", "mask_area_ratio",
                                            "history_unseen_dataset")},
            "I": {"formal_overall": ip.get("official_label"), "sens_label": ip.get("sens_label"),
                  "official_rule": ip.get("official_rule"), "sens_rule": ip.get("sens_rule"),
                  "outcome_category": ip.get("outcome_category"),
                  "explanation_present": ip.get("explanation_present"),
                  "abnormal_char_flag": ip.get("abnormal_char_flag"),
                  "repetition_flag": ip.get("repetition_flag"),
                  "reached_256_limit": ir.get("reached_max_new_tokens_256"),
                  "response_official": ir.get("response_official"),
                  "generated_text": ir.get("generated_text"), "full_decode": ir.get("full_decode"),
                  "elapsed_s": ir.get("elapsed_s"),
                  "generated_token_count_text": ir.get("generated_token_count_text")},
            "H": {"formal_overall": hr.get("H_qwen__formal_overall"),
                  "formal_local": hr.get("H_qwen__formal_local"),
                  "raw_overall": hr.get("H_qwen__raw_overall"),
                  "parse_status": hr.get("H_parse_status"),
                  "failure_type": hr.get("H_failure_type"),
                  "report": hr.get("H_report"), "output_raw": hr.get("H_output_raw"),
                  "elapsed_s": hr.get("H_elapsed_s"),
                  "generated_tokens": hr.get("H_generated_tokens")},
            "F_fast": {"formal_overall": hr.get("F_fast__formal_overall"),
                       "raw_overall": hr.get("F_fast__raw_overall"),
                       "report_text": ag["F_fast"].get("report_text")},
            "G_auto_deep": {"formal_overall": hr.get("G_auto_deep__formal_overall"),
                            "formal_local": hr.get("G_auto_deep__formal_local"),
                            "report_text": ag["G_auto_deep"].get("report_text"),
                            "synthesis_text": ag["G_auto_deep"].get("synthesis_text")},
            "A_probe": {"formal_overall": hr.get("A_probe__formal_overall")},
            "D_fixed_dual": {"formal_overall": hr.get("D_fixed_dual__formal_overall"),
                             "formal_local": hr.get("D_fixed_dual__formal_local")},
            "E_fixed_triple": {"formal_overall": hr.get("E_fixed_triple__formal_overall"),
                               "formal_local": hr.get("E_fixed_triple__formal_local")},
            "B_trufor": {"formal_local": hr.get("B_trufor__formal_local")},
        })
    def first(pred):
        for sid in sids:
            try:
                if pred(sid): return sid
            except Exception:
                pass
        return None
    add_case("I_correct_H_wrong_overall", first(lambda s: truth[s]["truth_overall"] in ("Real", "Fake") and st("I_fakevlm", s) == "correct" and st("H_qwen", s) == "wrong"), "FakeVLM总体正确而H裸Qwen错误")
    add_case("H_correct_I_wrong_overall", first(lambda s: truth[s]["truth_overall"] in ("Real", "Fake") and st("H_qwen", s) == "correct" and st("I_fakevlm", s) != "correct"), "H裸Qwen总体正确而FakeVLM错误/UNPARSEABLE")
    add_case("I_correct_F_wrong_overall", first(lambda s: truth[s]["truth_overall"] in ("Real", "Fake") and st("I_fakevlm", s) == "correct" and st("F_fast", s) == "wrong"), "FakeVLM总体正确而F自主快判错误")
    add_case("I_correct_G_wrong_overall", first(lambda s: truth[s]["truth_overall"] in ("Real", "Fake") and st("I_fakevlm", s) == "correct" and st("G_auto_deep", s) == "wrong"), "FakeVLM总体正确而G自主深判错误")
    add_case("G_correct_I_wrong_overall", first(lambda s: truth[s]["truth_overall"] in ("Real", "Fake") and st("G_auto_deep", s) == "correct" and st("I_fakevlm", s) != "correct"), "G自主深判总体正确而FakeVLM错误")
    add_case("I_truncated_256", first(lambda s: i_recs[s].get("reached_max_new_tokens_256")), "FakeVLM达到max_new_tokens=256上限案例")
    add_case("I_unparseable", first(lambda s: (i_recs[s].get("parsed") or {}).get("official_label") == I.UNPARSEABLE), "FakeVLM官方解析器UNPARSEABLE（无随机兜底）案例")
    add_case("I_label_only", first(lambda s: (i_recs[s].get("parsed") or {}).get("outcome_category") == "label_only"), "FakeVLM仅标签无解释案例")
    add_case("I_abnormal_char", first(lambda s: (i_recs[s].get("parsed") or {}).get("abnormal_char_flag")), "FakeVLM异常字符案例")
    add_case("I_repetition", first(lambda s: (i_recs[s].get("parsed") or {}).get("repetition_flag")), "FakeVLM重复文本案例")
    add_case("I_parse_disagreement", first(lambda s: (i_recs[s].get("parsed") or {}).get("parse_disagreement")), "官方子串解析与独立整词灵敏度解析分歧案例")
    add_case("whole_generated_G_I_correct", first(lambda s: truth[s].get("truth_group") == "G" and st("I_fakevlm", s) == "correct"), "整图生成G：FakeVLM总体正确代表案例")
    add_case("traditional_tamper_T_I_correct", first(lambda s: truth[s].get("truth_group") == "T" and st("I_fakevlm", s) == "correct"), "传统局部篡改T：FakeVLM总体正确代表案例")
    add_case("face_edit_E_I_correct", first(lambda s: truth[s].get("truth_group") == "E" and st("I_fakevlm", s) == "correct"), "人脸/生成局部编辑E：FakeVLM总体正确代表案例")
    add_case("document_edit_I_correct", first(lambda s: truth[s].get("content_class") == "document_text" and st("I_fakevlm", s) == "correct"), "文档内容：FakeVLM总体正确代表案例")

    # summary
    def parse_counts(key):
        return dict(collections.Counter(str((r.get("parsed") or {}).get(key)) for r in i_recs.values()))
    summary = {
        "schema": "benchmark2000_i_nine_group_summary_14202/1", "generated_at": I.ts(),
        "dataset": {"n": 2000, "batches": 100, "batch_size": 20,
                    "truth_overall": dict(collections.Counter(truth[s]["truth_overall"] for s in sids)),
                    "truth_local": dict(collections.Counter(truth[s]["truth_local"] for s in sids)),
                    "truth_group": dict(collections.Counter(truth[s]["truth_group"] for s in sids)),
                    "module": dict(collections.Counter(truth[s]["module"] for s in sids)),
                    "datasets": dict(collections.Counter(truth[s]["dataset"] for s in sids))},
        "config": {
            "branch": I.git_cmd("rev-parse", "--abbrev-ref", "HEAD"),
            "head": I.git_cmd("rev-parse", "HEAD"),
            "base_runtime_commit": I.BASE_RUNTIME_COMMIT,
            "model_id": I.MODEL_ID, "model_revision": I.MODEL_REVISION,
            "processor_id": I.PROCESSOR_ID, "processor_revision": I.PROCESSOR_REVISION,
            "official_question": I.OFFICIAL_QUESTION,
            "official_question_sha256": I.OFFICIAL_QUESTION_SHA256,
            "official_question_sha16": I.OFFICIAL_QUESTION_SHA16,
            "protocol_file": str((I.CONFIG / "protocol_i.json").relative_to(I.ROOT)),
            "official_repo": "https://github.com/opendatalab/FakeVLM",
            "official_repo_tree_sha": I.OFFICIAL_REPO_TREE_SHA,
            "fakeclue_revision": I.FAKECLUE_REVISION,
            "fakeclue_test_sha256": I.FAKECLUE_TEST_SHA256,
            "model_load_info": I.jload(I.CONFIG / "model_load_info.json", {}),
            "fa2_verify": I.jload(I.CONFIG / "fakevlm_fa2_verify.json", {}),
            "ag_h_reuse": "existing A-G per_image_long/wide and H per_image_comparison reused unchanged; no A-G/H rerun",
            "I_task": "official FakeVLM single-turn image-level real/fake + artifact explanation; no local labels/localization; no extra questions",
            "localization": "N/A for I (FakeVLM produces no local labels/bbox/mask)",
        },
        "metrics_by_group": blocks,
        "I_outcomes": i_outcomes,
        "I_sensitivity": {
            "accuracy": i_sens_metrics.get("accuracy"),
            "macro_f1": i_sens_metrics.get("macro_f1"),
            "real_precision": i_sens_metrics.get("real_precision"),
            "real_recall": i_sens_metrics.get("real_recall"),
            "fake_precision": i_sens_metrics.get("fake_precision"),
            "fake_recall": i_sens_metrics.get("fake_recall"),
            "unparseable_n": i_sens_metrics.get("unparseable_n"),
            "confusion_official_x_sensitivity": dict(sorted(sens_conf.items())),
            "disagreement_n": len(disagreements),
            "disagreement_ids": [d["sample_id"] for d in disagreements],
            "metrics_block": i_sens_metrics,
        },
        "I_parse_summary": {
            "n": 2000,
            "official_label_counts": parse_counts("official_label"),
            "official_rule_counts": parse_counts("official_rule"),
            "sens_label_counts": parse_counts("sens_label"),
            "sens_rule_counts": parse_counts("sens_rule"),
            "outcome_category_counts": parse_counts("outcome_category"),
            "formal_accepted_n": sum(1 for r in i_recs.values() if (r.get("parsed") or {}).get("formal_accepted")),
            "unparseable_n": sum(1 for r in i_recs.values() if (r.get("parsed") or {}).get("official_label") == I.UNPARSEABLE and not r.get("inference_failed")),
            "inference_failure_n": sum(1 for r in i_recs.values() if r.get("inference_failed")),
            "reached_256_limit_n": sum(1 for r in i_recs.values() if r.get("reached_max_new_tokens_256")),
            "abnormal_char_n": sum(1 for r in i_recs.values() if (r.get("parsed") or {}).get("abnormal_char_flag")),
            "repetition_n": sum(1 for r in i_recs.values() if (r.get("parsed") or {}).get("repetition_flag")),
            "label_only_n": sum(1 for r in i_recs.values() if (r.get("parsed") or {}).get("outcome_category") == "label_only"),
            "normal_classification_and_explanation_n": sum(1 for r in i_recs.values() if (r.get("parsed") or {}).get("outcome_category") == "normal_classification_and_explanation"),
            "explanation_rate_all": i_outcomes.get("explanation_rate"),
            "explanation_rate_among_accepted": i_outcomes.get("explanation_rate_among_accepted"),
            "parse_disagreement_n": len(disagreements),
            "official_random_fallback_removed": True,
            "unparseable_formal_rule": "UNPARSEABLE counted in formal denominator and treated as formal failure (not predicted Real/Fake); system_failure in metrics = UNPARSEABLE + inference_failure; abstain=0 (no Uncertain option)",
        },
        "I_sensitivity_metrics": i_sens_metrics,
        "I_diagnostics": i_diag,
        "failures": failures[:200],
        "failures_n": len(failures),
        "paired_comparisons_I_vs_controls": paired_i,
        "paired_all_pairs_overall": paired_all,
        "rescue_worsen_by_stratum": rescue_rows,
        "cost_rows": cost_rows,
        "stratified_dimensions": list(tables.keys()),
        "representative_cases_n": len(cases),
        "attribution_note": "All statistics automatic protocol/rule-based counts; no manual review claimed. I vs F/G/H differ in prompt/task/turns/backend (I official HF Llava batch16+4 BF16 FA2 vs F shared_batch c6 non-vLLM vs G/H vLLM c4), so deltas cannot be attributed solely to model/explanation ability.",
    }
    I.jwrite(OUT / "summary.json", summary)
    I.jwrite(I.EXP / "summary.json", summary)
    wcsv(OUT / "metrics_by_group.csv", rows_group)
    wcsv(OUT / "metrics_by_module.csv", tables["module"])
    wcsv(OUT / "metrics_by_dataset.csv", tables["dataset"])
    wcsv(OUT / "metrics_by_content.csv", tables["content"])
    wcsv(OUT / "metrics_by_truth.csv", tables["truth_group"] + tables["truth_overall"] + tables["truth_local"])
    all_brk = []
    for dim in ("content_label", "era_bin", "edit_method", "generator", "mask_kind", "mask_area_bin", "history_seen_unseen"):
        all_brk.extend(tables[dim])
    wcsv(OUT / "metrics_by_breakdown.csv", all_brk)
    wcsv(OUT / "paired_comparison_I_vs_controls.csv", paired_i)
    I.jwrite(OUT / "paired_comparison_I_vs_controls.json", paired_i)
    wcsv(OUT / "paired_comparison_all_pairs_overall.csv", paired_all)
    I.jwrite(OUT / "paired_comparison_all_pairs_overall.json", paired_all)
    wcsv(OUT / "rescue_worsen_by_stratum.csv", rescue_rows)
    wcsv(OUT / "cost_analysis.csv", cost_rows)
    wcsv(OUT / "i_outcomes_by_breakdown.csv", out_rows)
    I.jwrite(OUT / "i_outcomes_by_breakdown.json", out_rows)
    I.jwrite(OUT / "i_diagnostics.json", i_diag)
    wcsv(OUT / "per_image_comparison.csv", per_image)
    I.jwrite(OUT / "per_image_comparison.json", per_image)
    wcsv(OUT / "i_raw_outputs.csv", raw_rows)
    with (OUT / "i_raw_outputs.jsonl").open("w", encoding="utf-8") as fh:
        for r in raw_rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    I.jwrite(OUT / "i_parse_disagreements.json", {
        "schema": "benchmark2000_i_parse_disagreements_14202/1", "n": len(disagreements),
        "disagreements": disagreements})
    with (OUT / "i_parse_disagreements.jsonl").open("w", encoding="utf-8") as fh:
        for d in disagreements:
            fh.write(json.dumps(d, ensure_ascii=False) + "\n")
    wcsv(OUT / "i_parse_disagreements.csv", disagreements)
    wcsv(OUT / "i_failures.csv", failures)
    I.jwrite(OUT / "i_failures.json", {"n": len(failures), "failures": failures})
    I.jwrite(OUT / "representative_cases.json", {"generated_at": I.ts(), "n": len(cases), "cases": cases})
    md = ["# §14.202 I组FakeVLM代表性案例（自动选取，非人工审核）\n"]
    for c in cases:
        md.append(f"## {c['category']} — `{c['sample_id']}`\n")
        md.append(f"- 真值：{c['truth']}")
        md.append(f"- 说明：{c['note']}")
        md.append(f"- I：official={c['I']['formal_overall']} sens={c['I']['sens_label']} outcome={c['I']['outcome_category']} explanation={c['I']['explanation_present']} trunc={c['I']['reached_256_limit']} abn={c['I']['abnormal_char_flag']} rep={c['I']['repetition_flag']} elapsed={c['I']['elapsed_s']}s tokens={c['I']['generated_token_count_text']}")
        md.append(f"- I 原文：```\n{c['I']['response_official']}\n```")
        md.append(f"- H：formal={c['H']['formal_overall']}/{c['H']['formal_local']} status={c['H']['parse_status']} report={c['H']['report']}")
        md.append(f"- F：formal={c['F_fast']['formal_overall']} report={(c['F_fast'].get('report_text') or '')[:300]}")
        md.append(f"- G：formal={c['G_auto_deep']['formal_overall']}/{c['G_auto_deep']['formal_local']} report={(c['G_auto_deep'].get('report_text') or '')[:300]}")
        md.append("")
    (OUT / "representative_cases.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps({
        "I_overall_formal": blocks["I_fakevlm"]["overall_formal"],
        "I_outcomes": i_outcomes,
        "I_sensitivity_accuracy": i_sens_metrics.get("accuracy"),
        "I_parse_summary": summary["I_parse_summary"],
        "paired_I": [{"pair": p["pair"], "delta_I_minus_control_pp": p["delta_I_minus_control_pp"],
                      "p": p["mcnemar_exact_p"], "ci": p["paired_bootstrap_ci95_delta_I_minus_control_pp"],
                      "I_correct_control_wrong": p["I_correct_control_wrong_n"],
                      "I_wrong_control_correct": p["I_wrong_control_correct_n"]} for p in paired_i],
        "n_rep_cases": len(cases),
    }, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
