#!/usr/bin/env python3
"""§14.203 J FakeShield unified analysis on frozen benchmark2000.

Reuses existing A–I per-image comparison (no rerun) + J detection/localization
records + frozen truth masks. Produces:
- J overall (DTE text-based) metrics, local detection (DTE text vs final non-empty
  predicted mask variants), subset reports (full/RG/RT/GE/TE/RG-no-local-edit);
- localization metrics with frozen protocol (800 edited, primary 783, Columbia
  14, IMD 3, mask_kind/subsets; end-to-end / entered / valid-mask conditions),
  pixel precision/recall/F1, area ratio, empty/valid mask rates; comparisons and
  paired tests vs B/C/D/E/G;
- A–J metrics by group + stratified tables; paired overall/local comparisons
  (J vs I/H/F/G/D/E; J local vs B/D/E/G/H; A–J all overall pairs);
- explanation quality automatic/proxy analysis (explicitly separated from
  human review) incl I vs J; representative automatic cases;
- per-image CSV/JSON, raw outputs, mask manifest, failures, costs, summary.
Truth is used only offline by sample_id; J records never receive truth."""
from __future__ import annotations
import argparse, collections, csv, json, math, random, re, statistics, sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
import j_fakeshield_14203_common as J
import eval_metrics_confusion_14199_8 as M

OUT = J.ANALYSIS


def safe_mcnemar_exact_two_sided(b: int, c: int) -> float:
    """Exact two-sided McNemar p-value, overflow-safe for large discordant n."""
    n = int(b) + int(c)
    if n == 0:
        return 1.0
    k = min(int(b), int(c))
    # log-space sum_{i=0..k} C(n,i) 2^-n, then *2
    logn = math.lgamma(n + 1)
    logs = [logn - math.lgamma(i + 1) - math.lgamma(n - i + 1) - n * math.log(2.0)
            for i in range(k + 1)]
    mx = max(logs)
    s = sum(math.exp(x - mx) for x in logs)
    logp = math.log(2.0) + mx + math.log(s)
    if logp >= 0.0:
        return 1.0
    return min(1.0, math.exp(logp))
EXISTING_LOCAL_GROUPS = ["B_trufor", "G_auto_deep", "D_fixed_dual", "E_fixed_triple", "H_qwen"]
LOCALIZATION_CONTROLS = [("B_trufor", "raw_expert_map"), ("C_pim", "raw_expert_map"),
                         ("D_fixed_dual", "final_prediction"), ("E_fixed_triple", "final_prediction"),
                         ("G_auto_deep", "final_prediction")]
I_PAIR_CONTROLS = ["I_fakevlm", "H_qwen", "F_fast", "G_auto_deep", "D_fixed_dual", "E_fixed_triple"]
LOCAL_PAIR_CONTROLS = ["B_trufor", "G_auto_deep", "E_fixed_triple", "D_fixed_dual", "H_qwen"]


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
            w.writerow({k: ("" if r.get(k) is None else
                            (json.dumps(r.get(k), ensure_ascii=False) if isinstance(r.get(k), (dict, list)) else r.get(k)))
                        for k in fields})


def load_i_comparison():
    rows = J.jload(J.I_ANALYSIS / "per_image_comparison.json", [])
    if len(rows) != 2000:
        raise SystemExit(f"I per_image_comparison incomplete: {len(rows)}")
    return {r["sample_id"]: r for r in rows}


def load_ag_long():
    out = collections.defaultdict(dict)
    for r in (J.jload(J.AG_ANALYSIS / "per_image_long.json", []) or []):
        g = r.get("group"); sid = r.get("sample_id")
        if g and sid: out[g][sid] = r
    return out


def build_features(truth, sids, i_rows, det_by, loc_by):
    features = {g: {} for g in J.GROUPS10}
    for sid in sids:
        irow = i_rows[sid]; t = truth[sid]
        for g in ["A_probe", "B_trufor", "C_pim", "F_fast", "G_auto_deep", "D_fixed_dual", "E_fixed_triple", "H_qwen"]:
            fo = irow.get(f"{g}__formal_overall"); fl = irow.get(f"{g}__formal_local")
            ro = irow.get(f"{g}__raw_overall"); rl = irow.get(f"{g}__raw_local")
            features[g][sid] = {
                "group": g, "sample_id": sid, "formal_overall": fo, "raw_overall": ro,
                "formal_metric": "SYSTEM_FAILURE" if fo in (J.UNPARSEABLE, "SYSTEM_FAILURE") else fo,
                "raw_metric": "SYSTEM_FAILURE" if ro in (J.UNPARSEABLE, "SYSTEM_FAILURE") else ro,
                "formal_local": fl, "raw_local": rl,
                "local_applicable": g in EXISTING_LOCAL_GROUPS,
            }
        fo = irow.get("I_fakevlm__formal_overall")
        features["I_fakevlm"][sid] = {
            "group": "I_fakevlm", "sample_id": sid,
            "formal_overall": fo, "raw_overall": irow.get("I_fakevlm__raw_overall"),
            "formal_metric": "SYSTEM_FAILURE" if fo in (J.UNPARSEABLE, "SYSTEM_FAILURE") else fo,
            "raw_metric": "SYSTEM_FAILURE" if irow.get("I_fakevlm__raw_overall") in (J.UNPARSEABLE, "SYSTEM_FAILURE") else irow.get("I_fakevlm__raw_overall"),
            "formal_local": None, "raw_local": None, "local_applicable": False,
            "sens_label": irow.get("I_sens_label"), "outcome_category": irow.get("I_outcome_category"),
            "response_official": irow.get("I_response_official"), "generated_text": irow.get("I_generated_text"),
            "elapsed_s": irow.get("I_elapsed_s"),
        }
        # ---- J features ----
        dr = det_by.get(sid) or {}; lr = loc_by.get(sid) or {}
        p = dr.get("parsed") or {}; lo_status = lr.get("status")
        overall = p.get("unified_overall") if not dr.get("inference_failed") else J.UNPARSEABLE
        if overall not in ("Real", "Fake", J.UNPARSEABLE): overall = J.UNPARSEABLE
        overall_metric = "SYSTEM_FAILURE" if overall not in ("Real", "Fake") else overall
        text_local = p.get("dte_local_text")
        if text_local not in ("Tampered", "Not tampered") or dr.get("inference_failed"): text_local = J.UNPARSEABLE
        text_metric = "SYSTEM_FAILURE" if text_local not in ("Tampered", "Not tampered") else text_local
        mask_strict = ("Tampered" if lo_status == "valid_nonempty_mask" else
                       ("Not tampered" if lo_status == "skipped_official_not_tampered" else "SYSTEM_FAILURE"))
        mask_binary = "Tampered" if lo_status == "valid_nonempty_mask" else "Not tampered"
        features["J_fakeshield"][sid] = {
            "group": "J_fakeshield", "sample_id": sid,
            "formal_overall": overall, "raw_overall": overall,
            "formal_metric": overall_metric, "raw_metric": overall_metric,
            "formal_local": mask_strict, "raw_local": mask_strict,
            "local_text": text_local, "local_text_metric": text_metric,
            "local_mask_strict": mask_strict, "local_mask_binary": mask_binary,
            "local_applicable": True,
            "system_failure": bool(overall_metric == "SYSTEM_FAILURE"),
            "dte_tamper_status": p.get("dte_tamper_status"), "parse_status": p.get("parse_status"),
            "parse_rule": p.get("parse_rule"), "contradiction_flag": bool(p.get("contradiction_flag")),
            "dtg_label": (dr.get("dtg") or {}).get("label"), "dtg_name": (dr.get("dtg") or {}).get("label_name"),
            "route_action": (dr.get("route") or {}).get("route_action"),
            "route_mismatch_type": (dr.get("route") or {}).get("route_mismatch_type"),
            "official_skip": bool((dr.get("route") or {}).get("official_skip_substring_present")),
            "loc_status": lo_status,
            "raw_output": dr.get("raw_output"), "raw_output_sha256": dr.get("raw_output_sha256"),
            "actual_question": dr.get("actual_question"),
            "generated_token_count": dr.get("generated_token_count"),
            "truncated": bool(dr.get("truncated")),
            "diagnostics": dr.get("diagnostics") or {},
            "explanation_proxy": dr.get("explanation_proxy") or {},
            "loc_raw_output": lr.get("raw_output"), "loc_question": lr.get("question"),
            "loc_seg_count": lr.get("seg_count"), "loc_pred_masks_n": lr.get("pred_masks_n"),
            "loc_error": lr.get("error"), "pred_area_ratio": lr.get("pred_area_ratio"),
            "pred_bbox_norm_1000": lr.get("pred_bbox_norm_1000"),
            "pred_mask_path": lr.get("pred_mask_path"),
            "elapsed_s": dr.get("elapsed_s"), "loc_elapsed_s": lr.get("elapsed_s"),
            "dte_peak_vram_reserved_gb": dr.get("peak_vram_reserved_gb"),
            "loc_peak_vram_reserved_gb": lr.get("peak_vram_reserved_gb"),
        }
    return features


def state_of(truth_val, pred, group, dim, variant="main"):
    if dim == "overall":
        if truth_val not in ("Real", "Fake"): return "unlabeled"
        if group not in J.OVERALL_GROUPS: return "not_applicable"
        if pred in (J.SYSTEM_FAILURE, J.UNPARSEABLE) or pred is None: return "system_failure"
        if pred == "Uncertain": return "abstain"
        return "correct" if pred == truth_val else "wrong"
    if truth_val not in ("Tampered", "Not tampered"): return "unlabeled"
    if group == "J_fakeshield":
        pass
    elif group not in EXISTING_LOCAL_GROUPS:
        return "not_applicable"
    if pred in (J.SYSTEM_FAILURE, J.UNPARSEABLE) or pred is None: return "system_failure"
    if pred == "Uncertain": return "abstain"
    return "correct" if pred == truth_val else "wrong"


def rows_for(features, truth, group, sids, local_variant="main"):
    out = []
    for sid in sids:
        f = features[group].get(sid) or {}
        t = truth.get(sid) or {}
        if group == "J_fakeshield":
            if local_variant == "text":
                fl = f.get("local_text_metric")
            elif local_variant == "mask_binary":
                fl = f.get("local_mask_binary")
            else:
                fl = f.get("formal_local")
            fo = f.get("formal_metric")
        else:
            fl = f.get("formal_local"); fo = f.get("formal_metric", f.get("formal_overall"))
        out.append({
            "sample_id": sid, "group": group, "truth_overall": t.get("truth_overall"),
            "truth_local": t.get("truth_local"), "formal_overall": fo,
            "raw_overall": f.get("raw_metric", f.get("raw_overall")),
            "formal_local": fl,
            "overall_state": state_of(t.get("truth_overall"), f.get("formal_overall"), group, "overall"),
            "local_state": state_of(t.get("truth_local"), fl, group, "local", local_variant),
        })
    return out


def overall_metrics(rows, pred_key="formal_overall"):
    m = M.overall_class_metrics(rows, pred_key, "truth_overall")
    f1s = [x for x in (m.get("real_f1"), m.get("fake_f1")) if isinstance(x, (int, float))]
    recs = [x for x in (m.get("real_recall"), m.get("fake_recall")) if isinstance(x, (int, float))]
    m["macro_f1"] = r4(sum(f1s) / len(f1s)) if f1s else None
    m["balanced_accuracy"] = r4(sum(recs) / len(recs)) if recs else None
    m["coverage"] = r4((m["n"] - m["abstain"] - m["system_failure"]) / m["n"]) if m.get("n") else None
    return m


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


def metric_block(features, truth, group, sids):
    out = {"group": group, "n": len(sids)}
    rows = rows_for(features, truth, group, sids)
    if group in J.OVERALL_GROUPS:
        out["overall_formal"] = overall_metrics(rows, "formal_overall")
        out["overall_raw"] = overall_metrics(rows, "raw_overall")
    else:
        out["overall_formal"] = None; out["overall_raw"] = None
    if group in EXISTING_LOCAL_GROUPS:
        out["local_formal"] = M.local_detection_metrics(rows, "formal_local", "truth_local")
        out["local_raw"] = M.local_detection_metrics(rows, "raw_local", "truth_local")
        out["joint"] = joint_block(rows) if group in ("G_auto_deep", "D_fixed_dual", "E_fixed_triple", "H_qwen") else None
    elif group == "J_fakeshield":
        rows_text = rows_for(features, truth, group, sids, "text")
        rows_bin = rows_for(features, truth, group, sids, "mask_binary")
        out["local_formal"] = M.local_detection_metrics(rows, "formal_local", "truth_local")  # mask strict
        out["local_raw"] = out["local_formal"]
        out["local_formal_text"] = M.local_detection_metrics(rows_text, "formal_local", "truth_local")
        out["local_formal_mask_strict"] = out["local_formal"]
        out["local_formal_mask_binary"] = M.local_detection_metrics(rows_bin, "formal_local", "truth_local")
        out["joint"] = joint_block(rows)
        out["joint_text"] = joint_block(rows_text)
        out["joint_mask_binary"] = joint_block(rows_bin)
        of = out["overall_formal"] or {}
        of["unparseable_n"] = sum(1 for s in sids if features[group][s].get("formal_overall") == J.UNPARSEABLE)
        of["inference_failure_n"] = sum(1 for s in sids if (features[group][s].get("parse_status") == "inference_failure"))
        out["unparseable_n"] = of["unparseable_n"]; out["inference_failure_n"] = of["inference_failure_n"]
    else:
        out["local_formal"] = None; out["local_raw"] = None; out["joint"] = None
    return out


def flatten_metric_row(group, dim, stratum, n, block, subset=None):
    row = {"group": group, "dimension": dim, "stratum": stratum, "n": n}
    if subset is not None: row["subset"] = subset
    modes = [("overall_formal", "overall_formal"), ("overall_raw", "overall_raw"),
             ("local_formal", "local_formal"), ("local_raw", "local_raw")]
    if group == "J_fakeshield":
        modes += [("local_formal_text", "local_text"), ("local_formal_mask_binary", "local_mask_binary")]
    for mode, prefix in modes:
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
            row[f"{prefix}_{k}"] = b.get(k)
    j = block.get("joint") or {}
    for k in ("both_correct", "both_correct_rate", "overall_correct_local_wrong", "overall_wrong_local_correct",
              "overall_correct_local_sf", "overall_sf_local_correct"):
        row[f"joint_{k}"] = j.get(k)
    if group == "J_fakeshield":
        jt = block.get("joint_text") or {}
        for k in ("both_correct", "both_correct_rate"):
            row[f"joint_text_{k}"] = jt.get(k)
    return row


def build_stratified(features, truth, sids, subset_name=None):
    def area_bin(v):
        if v is None: return "weak_or_none"
        if v < 0.02: return "small_lt_2pct"
        if v <= 0.15: return "medium_2_15pct"
        return "large_gt_15pct"
    dims = {
        "module": lambda t: t.get("module"), "dataset": lambda t: t.get("dataset"),
        "content_class": lambda t: t.get("content_class"), "content_label": lambda t: t.get("content_label"),
        "truth_group": lambda t: t.get("truth_group"), "truth_overall": lambda t: t.get("truth_overall"),
        "truth_local": lambda t: t.get("truth_local"), "era_bin": lambda t: t.get("era_bin"),
        "edit_method": lambda t: t.get("edit_method"), "generator": lambda t: t.get("generator"),
        "mask_kind": lambda t: t.get("mask_kind"),
        "mask_area_bin": lambda t: area_bin(t.get("mask_area_ratio")),
        "history_seen_unseen": lambda t: "unseen" if t.get("history_unseen_dataset") else "seen",
    }
    tables = {}
    for dim, fn in dims.items():
        rows = []
        for g in J.GROUPS10:
            strata = collections.defaultdict(list)
            for sid in sids:
                strata[str(fn(truth.get(sid) or {}))].append(sid)
            for st, ss in sorted(strata.items()):
                block = metric_block(features, truth, g, ss)
                rows.append(flatten_metric_row(g, dim, st, len(ss), block, subset=subset_name))
        tables[dim] = rows
    return tables


# ---------------- paired tests ----------------
def code_overall(rows):
    arr = np.zeros(len(rows), dtype=np.int8)
    for i, r in enumerate(rows):
        t = r.get("truth_overall"); p = r.get("formal_overall")
        tf = 1 if t == "Fake" else 0
        pc = 0 if p == "Real" else (1 if p == "Fake" else 2)
        arr[i] = tf * 3 + pc
    return arr


def macro_f1_from_codes(codes):
    c = np.bincount(codes, minlength=6)
    rr, rf, ro, fr, ff, fo = [float(x) for x in c]
    def f1(tp, pred_pos, truth_pos):
        if pred_pos == 0 or truth_pos == 0: return None
        p = tp / pred_pos; r = tp / truth_pos
        return 2 * p * r / (p + r) if (p + r) > 0 else 0.0
    a = f1(rr, rr + fr, rr + rf + ro); b = f1(ff, ff + rf, ff + fr + fo)
    vals = [x for x in (a, b) if x is not None]
    return sum(vals) / len(vals) if vals else None


def code_local(rows):
    """0 tt,1 tn,2 t_other,3 nt,4 nn,5 nt_other for Tampered/Not tampered."""
    arr = np.zeros(len(rows), dtype=np.int8)
    for i, r in enumerate(rows):
        t = r.get("truth_local"); p = r.get("formal_local")
        tf = 1 if t == "Not tampered" else 0
        pc = 0 if p == "Tampered" else (1 if p == "Not tampered" else 2)
        arr[i] = tf * 3 + pc
    return arr


def local_f1_from_codes(codes):
    c = np.bincount(codes, minlength=6)
    tt, tn, to, nt, nn, no = [float(x) for x in c]
    tp = tt; pred_pos = tt + nt; truth_pos = tt + tn + to
    if pred_pos == 0 or truth_pos == 0: return None
    p = tp / pred_pos; r = tp / truth_pos
    return 2 * p * r / (p + r) if (p + r) > 0 else 0.0


def bootstrap_mean_ci(values, seed=0, n_boot=2000):
    vals = np.asarray(values, dtype=float); n = len(vals)
    if n == 0: return None
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    means = vals[idx].mean(axis=1)
    return [round(float(np.percentile(means, 2.5)), 2), round(float(np.percentile(means, 97.5)), 2)]


def bootstrap_f1_ci(codes_base, codes_ctrl, local=False, seed=0, n_boot=1000):
    n = len(codes_base)
    if not n: return None
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    fn = local_f1_from_codes if local else macro_f1_from_codes
    diffs = []
    for j in range(n_boot):
        a = fn(codes_base[idx[j]]); b = fn(codes_ctrl[idx[j]])
        if a is not None and b is not None:
            diffs.append((b - a) * 100.0)
    if not diffs: return None
    return [round(float(np.percentile(diffs, 2.5)), 2), round(float(np.percentile(diffs, 97.5)), 2)]


def paired_pair(features, truth, sids, baseline, control, dim="overall",
                local_variant_base="main", local_variant_control="main", include_f1_ci=True):
    b_rows = rows_for(features, truth, baseline, sids, local_variant_base)
    c_rows = rows_for(features, truth, control, sids, local_variant_control)
    b_by = {r["sample_id"]: r for r in b_rows}; c_by = {r["sample_id"]: r for r in c_rows}
    key = "overall_state" if dim == "overall" else "local_state"
    valid_ids = [s for s in sids if b_by[s][key] not in ("unlabeled", "not_applicable")
                 and c_by[s][key] not in ("unlabeled", "not_applicable")]
    n = len(valid_ids)
    b_corr = sum(1 for s in valid_ids if b_by[s][key] == "correct")
    c_corr = sum(1 for s in valid_ids if c_by[s][key] == "correct")
    b_only = [s for s in valid_ids if b_by[s][key] == "correct" and c_by[s][key] != "correct"]
    c_only = [s for s in valid_ids if b_by[s][key] != "correct" and c_by[s][key] == "correct"]
    p = safe_mcnemar_exact_two_sided(len(c_only), len(b_only))
    delta_pp = (c_corr - b_corr) / n * 100.0 if n else None
    diff = np.array([int(c_by[s][key] == "correct") - int(b_by[s][key] == "correct") for s in valid_ids], dtype=float) * 100.0
    acc_ci = bootstrap_mean_ci(diff)
    if dim == "overall":
        b_codes = code_overall(b_rows); c_codes = code_overall(c_rows)
        valid_set = set(valid_ids)
        sel = np.array([i for i, r in enumerate(b_rows) if r["sample_id"] in valid_set], dtype=int)
        b_codes_v = b_codes[sel]; c_codes_v = c_codes[sel]
        b_f1 = macro_f1_from_codes(b_codes_v); c_f1 = macro_f1_from_codes(c_codes_v)
        f1_ci = bootstrap_f1_ci(b_codes_v, c_codes_v, local=False) if include_f1_ci else None
    else:
        b_codes = code_local(b_rows); c_codes = code_local(c_rows)
        valid_set = set(valid_ids)
        sel = np.array([i for i, r in enumerate(b_rows) if r["sample_id"] in valid_set], dtype=int)
        b_codes_v = b_codes[sel]; c_codes_v = c_codes[sel]
        b_f1 = local_f1_from_codes(b_codes_v); c_f1 = local_f1_from_codes(c_codes_v)
        f1_ci = bootstrap_f1_ci(b_codes_v, c_codes_v, local=True) if include_f1_ci else None
    trans = collections.Counter(f"{b_by[s][key]}->{c_by[s][key]}" for s in valid_ids)
    def cnt(rows_by, state): return sum(1 for s in valid_ids if rows_by[s][key] == state)
    return {
        "baseline": baseline, "control": control, "dimension": dim,
        "baseline_local_variant": local_variant_base, "control_local_variant": local_variant_control,
        "direction": "delta = control - baseline (positive means control better)",
        "n": n, "baseline_correct": b_corr, "control_correct": c_corr,
        "baseline_accuracy": rate(b_corr, n), "control_accuracy": rate(c_corr, n),
        "delta_control_minus_baseline_pp": r4(delta_pp),
        "baseline_wrong_control_correct_n": len(c_only),
        "baseline_correct_control_wrong_n": len(b_only),
        "net_rescue_control_n": c_corr - b_corr,
        "baseline_wrong_control_correct_ids": c_only,
        "baseline_correct_control_wrong_ids": b_only,
        "mcnemar_exact_p": round(p, 8), "paired_bootstrap_ci95_delta_pp": acc_ci,
        "baseline_F1": r4(b_f1), "control_F1": r4(c_f1),
        "delta_F1_control_minus_baseline": r4(c_f1 - b_f1) if b_f1 is not None and c_f1 is not None else None,
        "paired_bootstrap_ci95_delta_F1_pp": f1_ci if include_f1_ci else None,
        "baseline_abstain_n": cnt(b_by, "abstain"), "control_abstain_n": cnt(c_by, "abstain"),
        "baseline_system_failure_n": cnt(b_by, "system_failure"), "control_system_failure_n": cnt(c_by, "system_failure"),
        "transitions": dict(sorted(trans.items())),
        "F1_definition": "Macro-F1 Real/Fake" if dim == "overall" else "Tampered F1",
    }


def j_vs_control_overall(features, truth, sids, control):
    b = paired_pair(features, truth, sids, control, "J_fakeshield", "overall", include_f1_ci=True)
    i_only = b["baseline_wrong_control_correct_ids"]  # control wrong J correct
    c_only = b["baseline_correct_control_wrong_ids"]  # control correct J wrong
    return {
        "pair": f"J_vs_{control}", "J_control": control, "dimension": "overall",
        "direction": "delta = J - control (positive means J better)",
        "n": b["n"], "J_correct": b["control_correct"], "control_correct": b["baseline_correct"],
        "J_accuracy": b["control_accuracy"], "control_accuracy": b["baseline_accuracy"],
        "delta_J_minus_control_pp": b["delta_control_minus_baseline_pp"],
        "J_correct_control_wrong_n": len(i_only), "J_wrong_control_correct_n": len(c_only),
        "net_rescue_J_n": b["control_correct"] - b["baseline_correct"],
        "J_correct_control_wrong_ids": i_only, "J_wrong_control_correct_ids": c_only,
        "mcnemar_exact_p": b["mcnemar_exact_p"],
        "paired_bootstrap_ci95_delta_J_minus_control_pp": b["paired_bootstrap_ci95_delta_pp"],
        "J_F1": b["control_F1"], "control_F1": b["baseline_F1"],
        "delta_F1_J_minus_control": b["delta_F1_control_minus_baseline"],
        "paired_bootstrap_ci95_delta_F1_J_minus_control_pp": b["paired_bootstrap_ci95_delta_F1_pp"],
        "J_system_failure_n": b["control_system_failure_n"], "control_system_failure_n": b["baseline_system_failure_n"],
        "transitions_control_to_J": dict(b["transitions"]), "F1_definition": b["F1_definition"],
    }


def paired_local_j(features, truth, sids, control, variant):
    b = paired_pair(features, truth, sids, control, "J_fakeshield", "local",
                    local_variant_base="main", local_variant_control=variant, include_f1_ci=True)
    j_only = b["baseline_wrong_control_correct_ids"]
    c_only = b["baseline_correct_control_wrong_ids"]
    return {
        "pair": f"J_{variant}_vs_{control}", "J_control": control, "J_local_variant": variant,
        "direction": "delta = J - control (positive means J better)",
        "n": b["n"], "J_correct": b["control_correct"], "control_correct": b["baseline_correct"],
        "J_accuracy": b["control_accuracy"], "control_accuracy": b["baseline_accuracy"],
        "delta_J_minus_control_pp": b["delta_control_minus_baseline_pp"],
        "J_correct_control_wrong_n": len(j_only), "J_wrong_control_correct_n": len(c_only),
        "net_rescue_J_n": b["control_correct"] - b["baseline_correct"],
        "J_correct_control_wrong_ids": j_only, "J_wrong_control_correct_ids": c_only,
        "mcnemar_exact_p": b["mcnemar_exact_p"],
        "paired_bootstrap_ci95_delta_J_minus_control_pp": b["paired_bootstrap_ci95_delta_pp"],
        "J_F1": b["control_F1"], "control_F1": b["baseline_F1"],
        "delta_F1_J_minus_control": b["delta_F1_control_minus_baseline"],
        "paired_bootstrap_ci95_delta_F1_J_minus_control_pp": b["paired_bootstrap_ci95_delta_F1_pp"],
        "J_system_failure_n": b["control_system_failure_n"], "control_system_failure_n": b["baseline_system_failure_n"],
        "J_abstain_n": b["control_abstain_n"], "transitions_control_to_J": dict(b["transitions"]),
        "F1_definition": b["F1_definition"],
    }


# ---------------- localization analysis ----------------
def load_edited_entries(truth, det_by, loc_by, sids):
    entries = {}
    for sid in sids:
        t = truth[sid]
        if t.get("truth_local") != "Tampered" or not t.get("mask_rel"):
            continue
        dr = det_by.get(sid) or {}; lr = loc_by.get(sid) or {}
        status = lr.get("status")
        route = dr.get("route") or J.route_analysis(dr.get("parsed") or {}, dr.get("raw_output") or "")
        official_skip = bool(route.get("official_skip_substring_present"))
        entered = not official_skip
        valid = bool(status == "valid_nonempty_mask" and lr.get("pred_mask_path")
                     and (J.ROOT / lr["pred_mask_path"]).exists())
        pred_path = (J.ROOT / lr["pred_mask_path"]) if valid else None
        if valid:
            me = J.mask_eval(pred_path, t)
            # if mask_eval found empty/size mismatch, status consistency
            if not me.get("valid_nonempty_mask"):
                me_ok = False
            else:
                me_ok = True
        else:
            me = J.mask_eval(None, t)
            me_ok = False
        entries[sid] = {
            "sample_id": sid, "truth": t, "route": route, "official_skip": official_skip,
            "entered_localization": entered, "loc_status": status, "valid_nonempty_mask": me_ok,
            "mask_metrics": me, "pred_mask_path": lr.get("pred_mask_path"),
            "loc_record": lr, "det_record": dr,
        }
    return entries


def aggregate_localization(items, ids):
    vals = [items[s] for s in ids if s in items]
    n = len(vals)
    if not n:
        return {"denominator_n": 0}
    def arr(key):
        return [float((v["mask_metrics"].get(key) if v["mask_metrics"].get(key) is not None else 0.0)) for v in vals]
    ib = arr("iou_bbox"); im = arr("iou_mask")
    pp = arr("pixel_precision"); pr = arr("pixel_recall"); pf = arr("pixel_f1")
    area = arr("pred_area_ratio")
    tp_sum = sum(int(v["mask_metrics"].get("pixel_tp") or 0) for v in vals)
    fp_sum = sum(int(v["mask_metrics"].get("pixel_fp") or 0) for v in vals)
    fn_sum = sum(int(v["mask_metrics"].get("pixel_fn") or 0) for v in vals)
    micro_p = tp_sum / (tp_sum + fp_sum) if (tp_sum + fp_sum) else 0.0
    micro_r = tp_sum / (tp_sum + fn_sum) if (tp_sum + fn_sum) else 0.0
    micro_f1 = 2 * micro_p * micro_r / (micro_p + micro_r) if (micro_p + micro_r) else 0.0
    statuses = collections.Counter(str(v.get("loc_status")) for v in vals)
    def cnt_metric(pred):
        return sum(1 for v in vals if pred(v))
    out = {
        "denominator_n": n,
        "entered_localization_n": sum(1 for v in vals if v["entered_localization"]),
        "entered_localization_rate": rate(sum(1 for v in vals if v["entered_localization"]), n),
        "official_skip_n": sum(1 for v in vals if v["official_skip"]),
        "official_skip_rate": rate(sum(1 for v in vals if v["official_skip"]), n),
        "valid_nonempty_mask_n": sum(1 for v in vals if v["valid_nonempty_mask"]),
        "valid_nonempty_mask_rate": rate(sum(1 for v in vals if v["valid_nonempty_mask"]), n),
        "predicted_any_n": sum(1 for v in vals if v["valid_nonempty_mask"]),
        "predicted_any_rate": rate(sum(1 for v in vals if v["valid_nonempty_mask"]), n),
        "empty_or_missing_mask_n": n - sum(1 for v in vals if v["valid_nonempty_mask"]),
        "empty_or_missing_mask_rate": rate(n - sum(1 for v in vals if v["valid_nonempty_mask"]), n),
        "loc_status_counts": dict(statuses),
        "iou_bbox_mean": r4(sum(ib) / n),
        "iou_mask_mean": r4(sum(im) / n),
        "hit_bbox_n": sum(1 for x in ib if x >= 0.1),
        "hit_bbox_rate": rate(sum(1 for x in ib if x >= 0.1), n),
        "hit_mask_n": sum(1 for x in im if x >= 0.1),
        "hit_mask_rate": rate(sum(1 for x in im if x >= 0.1), n),
        "pixel_precision_mean": r4(sum(pp) / n),
        "pixel_recall_mean": r4(sum(pr) / n),
        "pixel_f1_mean": r4(sum(pf) / n),
        "pixel_tp_sum": tp_sum, "pixel_fp_sum": fp_sum, "pixel_fn_sum": fn_sum,
        "pixel_precision_micro": r4(micro_p), "pixel_recall_micro": r4(micro_r),
        "pixel_f1_micro": r4(micro_f1),
        "pred_area_ratio_mean": r4(sum(area) / n),
    }
    for th in (0.1, 0.25, 0.5, 0.75):
        out[f"bbox_iou_ge_{th}_n"] = sum(1 for x in ib if x >= th)
        out[f"bbox_iou_ge_{th}_rate"] = rate(sum(1 for x in ib if x >= th), n)
    for th in (0.1, 0.25, 0.5):
        out[f"mask_iou_ge_{th}_n"] = sum(1 for x in im if x >= th)
        out[f"mask_iou_ge_{th}_rate"] = rate(sum(1 for x in im if x >= th), n)
    return out


def localization_analysis(truth, det_by, loc_by, sids):
    entries = load_edited_entries(truth, det_by, loc_by, sids)
    edited = sorted(entries)
    primary = [s for s in edited if entries[s]["truth"].get("localization_primary_metric_eligible")]
    def subset_ids(field, val):
        return [s for s in edited if val in (entries[s]["truth"].get(field) or [])]
    rows = []
    def add(name, desc, ids, basis):
        ag = aggregate_localization(entries, ids)
        rows.append({"group": "J_fakeshield", "source": "final_mask_binary", "definition": desc,
                     "subset": name, "stratum_type": "subset", "stratum": "", "subset_basis": basis, **ag})
    add("edited_800_end_to_end", "all edited 800 end-to-end (skip/miss/failure zero-imputed)", edited,
        "truth_local=Tampered & mask_rel present")
    add("primary_783_end_to_end", "primary 783 end-to-end formal denominator", primary,
        "localization_primary_metric_eligible")
    add("primary_783_entered_localization", "primary 783 conditional: actually entered localization stage",
        [s for s in primary if entries[s]["entered_localization"]], "primary783 & official route run_localization")
    add("primary_783_valid_nonempty_mask", "primary 783 conditional: valid non-empty predicted mask",
        [s for s in primary if entries[s]["valid_nonempty_mask"]], "primary783 & valid_nonempty_mask")
    add("edited_800_entered_localization", "edited 800 conditional entered localization",
        [s for s in edited if entries[s]["entered_localization"]], "edited800 & entered")
    add("edited_800_valid_nonempty_mask", "edited 800 conditional valid nonempty mask",
        [s for s in edited if entries[s]["valid_nonempty_mask"]], "edited800 & valid mask")
    for nm, key in [("direct_pixel_485", "direct_pixel_mask"), ("request_edit_region_210", "request_edit_region"),
                    ("face_polygon_region_91", "face_polygon_region"),
                    ("columbia_weak_boundary_14", "columbia_weak_boundary"),
                    ("imd2020_ambiguity_3", "imd2020_localization_ambiguity_observation")]:
        ids = subset_ids("mask_subsets", key)
        add(nm, f"edited subset mask_subsets={key} end-to-end", ids, f"truth_frozen_field:mask_subsets:{key}")
    # primary783 by mask_kind
    for mk in sorted({entries[s]["truth"].get("mask_kind") for s in primary}):
        ids = [s for s in primary if entries[s]["truth"].get("mask_kind") == mk]
        add(f"primary_783_mask_kind_{mk}", f"primary783 mask_kind={mk} end-to-end", ids, "primary783 & mask_kind")
    # primary783 by dataset
    for ds in sorted({entries[s]["truth"].get("dataset") for s in primary}):
        ids = [s for s in primary if entries[s]["truth"].get("dataset") == ds]
        add(f"primary_783_dataset_{ds}", f"primary783 dataset={ds} end-to-end", ids, "primary783 & dataset")

    # per-image localization records
    per_loc = []
    for sid in edited:
        e = entries[sid]; t = e["truth"]; me = e["mask_metrics"]
        lr = e["loc_record"]; dr = e["det_record"]
        per_loc.append({
            "sample_id": sid, "batch": t.get("batch"), "order": t.get("order"), "dataset": t.get("dataset"),
            "module": t.get("module"), "truth_group": t.get("truth_group"), "truth_overall": t.get("truth_overall"),
            "truth_local": t.get("truth_local"), "content_class": t.get("content_class"),
            "edit_method": t.get("edit_method"), "generator": t.get("generator"), "mask_kind": t.get("mask_kind"),
            "mask_area_ratio": t.get("mask_area_ratio"), "mask_subsets": t.get("mask_subsets"),
            "localization_primary_metric_eligible": t.get("localization_primary_metric_eligible"),
            "columbia_weak_boundary": "columbia_weak_boundary" in (t.get("mask_subsets") or []),
            "imd2020_localization_ambiguity_observation": "imd2020_localization_ambiguity_observation" in (t.get("mask_subsets") or []),
            "dte_unified_overall": (dr.get("parsed") or {}).get("unified_overall"),
            "dte_tamper_status": (dr.get("parsed") or {}).get("dte_tamper_status"),
            "dte_parse_rule": (dr.get("parsed") or {}).get("parse_rule"),
            "official_skip_substring_present": e["official_skip"],
            "route_action": e["route"].get("route_action"),
            "route_mismatch_type": e["route"].get("route_mismatch_type"),
            "entered_localization": e["entered_localization"],
            "loc_status": e["loc_status"], "valid_nonempty_mask": e["valid_nonempty_mask"],
            "pred_mask_rel": lr.get("pred_mask_path"), "pred_mask_exists": me.get("pred_mask_exists"),
            "pred_mask_size_matches_original": me.get("pred_size_matches_original"),
            "predicted_any": me.get("predicted_any"), "pred_area_px": me.get("pred_area_px"),
            "pred_area_ratio": me.get("pred_area_ratio"), "truth_bbox_px": me.get("truth_bbox_px"),
            "pred_bbox_px": me.get("pred_bbox_px"), "pred_bbox_norm_1000": me.get("pred_bbox_norm_1000"),
            "iou_bbox": r4(me.get("iou_bbox")), "iou_mask": r4(me.get("iou_mask")),
            "hit_bbox": me.get("hit_bbox"), "hit_mask": me.get("hit_mask"),
            "pixel_tp": me.get("pixel_tp"), "pixel_fp": me.get("pixel_fp"), "pixel_fn": me.get("pixel_fn"),
            "pixel_precision": r4(me.get("pixel_precision")), "pixel_recall": r4(me.get("pixel_recall")),
            "pixel_f1": r4(me.get("pixel_f1")),
            "loc_question": lr.get("question"), "loc_raw_output": lr.get("raw_output"),
            "loc_seg_count": lr.get("seg_count"), "loc_pred_masks_n": lr.get("pred_masks_n"),
            "loc_error": lr.get("error"), "loc_elapsed_s": lr.get("elapsed_s"),
            "loc_generated_token_count": lr.get("generated_token_count"),
            "dte_raw_output": dr.get("raw_output"), "dte_explanation_spatial_proxy": (dr.get("explanation_proxy") or {}).get("spatial_terms_proxy"),
        })
    return entries, rows, per_loc


def paired_localization(entries, ag_long):
    primary = sorted([s for s, e in entries.items() if e["truth"].get("localization_primary_metric_eligible")])
    out = []
    for ctrl, src in LOCALIZATION_CONTROLS:
        j_b = []; j_m = []; c_b = []; c_m = []
        j_hb = []; c_hb = []; j_hm = []; c_hm = []; j_pa = []; c_pa = []
        for sid in primary:
            e = entries[sid]; me = e["mask_metrics"]
            cr = ag_long.get(ctrl, {}).get(sid) or {}
            cb = float(cr.get("loc_iou_bbox") or 0.0); cm = float(cr.get("loc_iou_mask") or 0.0)
            jb = float(me.get("iou_bbox") or 0.0); jm = float(me.get("iou_mask") or 0.0)
            j_b.append(jb); j_m.append(jm); c_b.append(cb); c_m.append(cm)
            j_hb.append(1 if jb >= 0.1 else 0); c_hb.append(1 if bool(cr.get("loc_hit_bbox")) or cb >= 0.1 else 0)
            j_hm.append(1 if jm >= 0.1 else 0); c_hm.append(1 if cm >= 0.1 else 0)
            j_pa.append(1 if e["valid_nonempty_mask"] else 0); c_pa.append(1 if bool(cr.get("loc_predicted_any")) else 0)
        n = len(primary)
        def mean(v): return sum(v) / n if n else None
        db = np.array(j_b) - np.array(c_b); dm = np.array(j_m) - np.array(c_m)
        def mcnemar_hits(jh, ch):
            b = sum(1 for a, c in zip(jh, ch) if a == 1 and c == 0)
            c_ = sum(1 for a, c in zip(jh, ch) if a == 0 and c == 1)
            return b, c_, round(safe_mcnemar_exact_two_sided(b, c_), 8)
        hb_b, hb_c, hb_p = mcnemar_hits(j_hb, c_hb)
        hm_b, hm_c, hm_p = mcnemar_hits(j_hm, c_hm)
        out.append({
            "pair": f"J_vs_{ctrl}", "control": ctrl, "control_source": src, "n": n,
            "direction": "delta = J - control; positive means J better (zero-imputed primary783 end-to-end)",
            "J_iou_bbox_mean": r4(mean(j_b)), "control_iou_bbox_mean": r4(mean(c_b)),
            "delta_iou_bbox_J_minus_control": r4(mean(db) * 100.0),
            "paired_bootstrap_ci95_delta_iou_bbox_pp": bootstrap_mean_ci(db * 100.0),
            "J_iou_mask_mean": r4(mean(j_m)), "control_iou_mask_mean": r4(mean(c_m)),
            "delta_iou_mask_J_minus_control": r4(mean(dm) * 100.0),
            "paired_bootstrap_ci95_delta_iou_mask_pp": bootstrap_mean_ci(dm * 100.0),
            "J_hit_bbox_n": sum(j_hb), "J_hit_bbox_rate": rate(sum(j_hb), n),
            "control_hit_bbox_n": sum(c_hb), "control_hit_bbox_rate": rate(sum(c_hb), n),
            "hit_bbox_J_only_n": hb_b, "hit_bbox_control_only_n": hb_c,
            "hit_bbox_mcnemar_exact_p": hb_p,
            "paired_bootstrap_ci95_delta_hit_bbox_pp": bootstrap_mean_ci((np.array(j_hb) - np.array(c_hb)) * 100.0),
            "J_hit_mask_n": sum(j_hm), "J_hit_mask_rate": rate(sum(j_hm), n),
            "control_hit_mask_n": sum(c_hm), "control_hit_mask_rate": rate(sum(c_hm), n),
            "hit_mask_J_only_n": hm_b, "hit_mask_control_only_n": hm_c,
            "hit_mask_mcnemar_exact_p": hm_p,
            "paired_bootstrap_ci95_delta_hit_mask_pp": bootstrap_mean_ci((np.array(j_hm) - np.array(c_hm)) * 100.0),
            "J_predicted_any_n": sum(j_pa), "J_predicted_any_rate": rate(sum(j_pa), n),
            "control_predicted_any_n": sum(c_pa), "control_predicted_any_rate": rate(sum(c_pa), n),
            "delta_predicted_any_pp": r4((mean(j_pa) - mean(c_pa)) * 100.0),
            "paired_bootstrap_ci95_delta_predicted_any_pp": bootstrap_mean_ci((np.array(j_pa) - np.array(c_pa)) * 100.0),
        })
    return out


def localization_comparison_table(j_rows, existing_csv):
    out = []
    for r in j_rows:
        if r["subset"] == "primary_783_end_to_end":
            out.append({"group": "J_fakeshield", "source": "final_mask_binary",
                        "protocol": "end_to_end_primary783_frozen", "subset": r["subset"],
                        **{k: v for k, v in r.items() if k not in ("group", "source", "definition", "subset", "stratum_type", "stratum", "subset_basis")}})
        elif r["subset"] in ("primary_783_entered_localization", "primary_783_valid_nonempty_mask"):
            out.append({"group": "J_fakeshield", "source": "final_mask_binary", "protocol": r["subset"],
                        "subset": r["subset"],
                        **{k: v for k, v in r.items() if k not in ("group", "source", "definition", "subset", "stratum_type", "stratum", "subset_basis")}})
    if Path(existing_csv).exists():
        with Path(existing_csv).open(encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if r.get("subset") == "primary_783" and r.get("dataset") == "" and \
                        r.get("group") in ("B_trufor", "C_pim", "D_fixed_dual", "E_fixed_triple", "G_auto_deep"):
                    src = r.get("source")
                    expected = {"B_trufor": "raw_expert_map", "C_pim": "raw_expert_map",
                                "D_fixed_dual": "final_prediction", "E_fixed_triple": "final_prediction",
                                "G_auto_deep": "final_prediction"}[r["group"]]
                    if src != expected: continue
                    converted = {"group": r["group"], "source": src, "protocol": "frozen_primary783_existing",
                                 "subset": "primary_783"}
                    for k, v in r.items():
                        if k in ("group", "source", "subset", "definition", "dataset", "subset_basis"): continue
                        converted[k] = v
                    out.append(converted)
    return out


# ---------------- explanation quality ----------------
def explanation_quality(truth, det_by, loc_by, entries, sids):
    n = len(sids)
    flag = lambda fn: sum(1 for s in sids if fn(s))
    def diag(s): return (det_by[s].get("diagnostics") or {})
    def expl(s): return (det_by[s].get("explanation_proxy") or {})
    def parsed(s): return (det_by[s].get("parsed") or {})
    def lr(s): return (loc_by[s] or {})
    valid_exp = flag(lambda s: expl(s).get("valid_explanation_rule"))
    label_only = flag(lambda s: expl(s).get("label_only_rule"))
    obj = flag(lambda s: expl(s).get("object_mention_proxy"))
    spatial = flag(lambda s: expl(s).get("spatial_location_proxy"))
    evid = flag(lambda s: expl(s).get("specific_evidence_proxy"))
    abn = flag(lambda s: diag(s).get("abnormal_char_flag"))
    rep = flag(lambda s: diag(s).get("repetition_flag"))
    trunc = flag(lambda s: diag(s).get("reached_max_new_tokens") or det_by[s].get("truncated"))
    contra_parse = flag(lambda s: parsed(s).get("contradiction_flag"))
    contra_full = flag(lambda s: expl(s).get("detection_explanation_contradiction"))
    # normalized templates: digits -> #, lowercase, remove punctuation symbols, keep words
    norm_counts = collections.Counter()
    norms = {}
    for s in sids:
        t = det_by[s].get("normalized_text") or ""
        t = re_norm(t)
        norms[s] = t; norm_counts[t] += 1
    dup_n = sum(1 for s in sids if norm_counts[norms[s]] >= 2)
    top_templates = [{"normalized_text": t[:240], "count": c} for t, c in norm_counts.most_common(15)]
    # I normalized duplicate rate
    i_norm_counts = collections.Counter(); i_norms = {}
    i_raw_path = J.I_ANALYSIS / "i_raw_outputs.jsonl"
    if i_raw_path.exists():
        for line in i_raw_path.read_text(encoding="utf-8").splitlines():
            try: r = json.loads(line)
            except Exception: continue
            txt = r.get("response_official") or r.get("generated_text") or ""
            t = re_norm(txt); i_norms[r["sample_id"]] = t; i_norm_counts[t] += 1
    i_dup_n = sum(1 for s in i_norms if i_norm_counts[i_norms[s]] >= 2) if i_norms else None
    # explanation-mask inconsistency proxies
    pos_sids = [s for s in sids if parsed(s).get("unified_overall") == "Fake"]
    valid_mask_sids = [s for s in sids if (loc_by.get(s) or {}).get("status") == "valid_nonempty_mask"]
    pos_no_valid_mask = sum(1 for s in pos_sids if (loc_by.get(s) or {}).get("status") != "valid_nonempty_mask")
    pos_spatial_no_mask = sum(1 for s in pos_sids if expl(s).get("spatial_location_proxy")
                              and (loc_by.get(s) or {}).get("status") != "valid_nonempty_mask")
    pos_skip = sum(1 for s in pos_sids if (det_by[s].get("route") or {}).get("official_skip_substring_present"))
    pos_empty = sum(1 for s in pos_sids if (loc_by.get(s) or {}).get("status") == "empty_mask")
    pos_noseg = sum(1 for s in pos_sids if (loc_by.get(s) or {}).get("status") == "no_seg_no_valid_seg")
    pos_locfail = sum(1 for s in pos_sids if (loc_by.get(s) or {}).get("status") in ("localization_inference_failed", "postprocess_failed"))
    neg_but_mask = sum(1 for s in valid_mask_sids if parsed(s).get("unified_overall") == "Real")
    area_gt50 = sum(1 for s in valid_mask_sids if float((loc_by.get(s) or {}).get("pred_area_ratio") or 0) > 0.5)
    # spatial side mismatch proxy
    def side_terms(s):
        terms = set((expl(s).get("spatial_terms_proxy") or []))
        h = set(); v = set()
        if "left" in terms: h.add("left")
        if "right" in terms: h.add("right")
        if "top" in terms or "upper" in terms: v.add("top")
        if "bottom" in terms or "lower" in terms: v.add("bottom")
        return h, v
    side_mismatch = 0; side_checked = 0
    for s in valid_mask_sids:
        lr_ = loc_by.get(s) or {}; mp = lr_.get("pred_mask_path")
        if not mp or not (J.ROOT / mp).exists(): continue
        try:
            with Image.open(J.ROOT / mp) as im:
                arr = np.asarray(im.convert("L")) > 0
            if not arr.any(): continue
            ys, xs = np.where(arr); cy = ys.mean() / arr.shape[0]; cx = xs.mean() / arr.shape[1]
            h, v = side_terms(s)
            if len(h) == 1 or len(v) == 1:
                side_checked += 1
                bad = False
                if h == {"left"} and cx > 0.6: bad = True
                if h == {"right"} and cx < 0.4: bad = True
                if v == {"top"} and cy > 0.6: bad = True
                if v == {"bottom"} and cy < 0.4: bad = True
                if bad: side_mismatch += 1
        except Exception:
            pass
    overall = {
        "n": n,
        "valid_explanation_proxy_n": valid_exp, "valid_explanation_proxy_rate": rate(valid_exp, n),
        "label_only_proxy_n": label_only, "label_only_proxy_rate": rate(label_only, n),
        "object_mention_proxy_n": obj, "object_mention_proxy_rate": rate(obj, n),
        "spatial_location_proxy_n": spatial, "spatial_location_proxy_rate": rate(spatial, n),
        "specific_evidence_proxy_n": evid, "specific_evidence_proxy_rate": rate(evid, n),
        "abnormal_char_n": abn, "abnormal_char_rate": rate(abn, n),
        "repetition_n": rep, "repetition_rate": rate(rep, n),
        "truncated_n": trunc, "truncated_rate": rate(trunc, n),
        "normalized_template_duplicate_n": dup_n, "normalized_template_duplicate_rate": rate(dup_n, n),
        "normalized_unique_n": len(norm_counts),
        "top_normalized_templates": top_templates,
        "detection_explanation_contradiction_parse_n": contra_parse,
        "detection_explanation_contradiction_parse_rate": rate(contra_parse, n),
        "detection_explanation_contradiction_raw_both_polarities_n": contra_full,
        "detection_explanation_contradiction_raw_both_polarities_rate": rate(contra_full, n),
        "dte_positive_n": len(pos_sids),
        "dte_positive_without_valid_mask_n": pos_no_valid_mask,
        "dte_positive_without_valid_mask_rate_among_positive": rate(pos_no_valid_mask, len(pos_sids)),
        "dte_positive_spatial_claim_without_valid_mask_n": pos_spatial_no_mask,
        "dte_positive_but_official_skip_n": pos_skip,
        "dte_positive_but_empty_mask_n": pos_empty,
        "dte_positive_but_no_seg_n": pos_noseg,
        "dte_positive_but_loc_failure_n": pos_locfail,
        "valid_mask_n": len(valid_mask_sids),
        "dte_negative_but_mask_nonempty_n": neg_but_mask,
        "valid_mask_area_gt50pct_n": area_gt50,
        "spatial_side_mismatch_proxy_checked_n": side_checked,
        "spatial_side_mismatch_proxy_n": side_mismatch,
        "spatial_side_mismatch_proxy_rate": rate(side_mismatch, side_checked),
        "metric_type_note": "all fields here are AUTOMATIC statistics or RULE-BASED PROXIES, not human explanation correctness; manual visual review is tracked separately in explanation_manual_review_sheet.csv and not fabricated",
    }
    by_dim_rows = []
    dims = {"truth_group": lambda t: t.get("truth_group"), "module": lambda t: t.get("module"),
            "content_class": lambda t: t.get("content_class"), "truth_overall": lambda t: t.get("truth_overall"),
            "edit_method": lambda t: t.get("edit_method"), "dataset": lambda t: t.get("dataset")}
    for dim, fn in dims.items():
        strata = collections.defaultdict(list)
        for s in sids: strata[str(fn(truth.get(s) or {}))].append(s)
        for st, ss in sorted(strata.items()):
            nn = len(ss)
            def fl(fn2): return sum(1 for s in ss if fn2(s))
            by_dim_rows.append({
                "dimension": dim, "stratum": st, "n": nn,
                "valid_explanation_proxy_rate": rate(fl(lambda s: expl(s).get("valid_explanation_rule")), nn),
                "label_only_proxy_rate": rate(fl(lambda s: expl(s).get("label_only_rule")), nn),
                "object_mention_proxy_rate": rate(fl(lambda s: expl(s).get("object_mention_proxy")), nn),
                "spatial_location_proxy_rate": rate(fl(lambda s: expl(s).get("spatial_location_proxy")), nn),
                "specific_evidence_proxy_rate": rate(fl(lambda s: expl(s).get("specific_evidence_proxy")), nn),
                "abnormal_char_rate": rate(fl(lambda s: diag(s).get("abnormal_char_flag")), nn),
                "repetition_rate": rate(fl(lambda s: diag(s).get("repetition_flag")), nn),
                "truncated_rate": rate(fl(lambda s: diag(s).get("reached_max_new_tokens") or det_by[s].get("truncated")), nn),
                "contradiction_parse_rate": rate(fl(lambda s: parsed(s).get("contradiction_flag")), nn),
            })
    return overall, by_dim_rows, {"i_normalized_template_duplicate_n": i_dup_n,
                                  "i_normalized_template_duplicate_rate": rate(i_dup_n, 2000) if i_dup_n is not None else None,
                                  "i_normalized_unique_n": len(i_norm_counts) if i_norm_counts else None}


def re_norm(s):
    s = (s or "").lower()
    s = re.sub(r"\d+", "#", s)
    s = re.sub(r"[^a-z# ]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def represent_cases(truth, det_by, loc_by, entries, features, i_rows, ag_long, sids):
    cases = []
    used = set()
    def getf(g, sid, key): return (features[g].get(sid) or {}).get(key)
    def j_overall(sid): return (det_by[sid].get("parsed") or {}).get("unified_overall")
    def j_text(sid): return (det_by[sid].get("parsed") or {}).get("dte_local_text")
    def add(cat, sid, note):
        if not sid: return
        used.add(sid)
        t = truth[sid]; dr = det_by[sid]; lr = loc_by.get(sid) or {}
        e = entries.get(sid) or {}
        me = e.get("mask_metrics") or {}
        ir = i_rows.get(sid) or {}
        frow = ag_long.get("F_fast", {}).get(sid) or {}
        grow = ag_long.get("G_auto_deep", {}).get(sid) or {}
        cases.append({
            "category": cat, "sample_id": sid, "note": note, "selection": "automatic first-match rule; NOT manual visual review",
            "truth": {k: t.get(k) for k in ("sample_id", "dataset", "module", "truth_group", "truth_overall",
                                            "truth_local", "content_class", "content_label", "era_bin", "edit_method",
                                            "generator", "mask_kind", "mask_area_ratio", "history_unseen_dataset")},
            "J": {
                "dtg": dr.get("dtg"), "actual_question": dr.get("actual_question"),
                "raw_dte_output": dr.get("raw_output"),
                "parsed": dr.get("parsed"), "explanation_proxy": dr.get("explanation_proxy"),
                "diagnostics": dr.get("diagnostics"), "route": dr.get("route"),
                "loc_status": lr.get("status"), "loc_question": lr.get("question"),
                "loc_input_description": lr.get("localization_input_description"),
                "loc_raw_output": lr.get("raw_output"), "seg_count": lr.get("seg_count"),
                "pred_masks_n": lr.get("pred_masks_n"), "pred_mask_path": lr.get("pred_mask_path"),
                "pred_area_ratio": lr.get("pred_area_ratio"), "loc_error": lr.get("error"),
                "iou_bbox": me.get("iou_bbox"), "iou_mask": me.get("iou_mask"),
                "hit_bbox": me.get("hit_bbox"), "hit_mask": me.get("hit_mask"),
                "pixel_precision": me.get("pixel_precision"), "pixel_recall": me.get("pixel_recall"),
                "pixel_f1": me.get("pixel_f1"),
            },
            "G_auto_deep": {"formal_overall": ir.get("G_auto_deep__formal_overall"),
                            "formal_local": ir.get("G_auto_deep__formal_local"),
                            "report_text": grow.get("report_text"), "synthesis_text": grow.get("synthesis_text")},
            "F_fast": {"formal_overall": ir.get("F_fast__formal_overall"), "report_text": frow.get("report_text")},
            "H_qwen": {"formal_overall": ir.get("H_qwen__formal_overall"), "formal_local": ir.get("H_qwen__formal_local"),
                       "report": ir.get("H_report"), "output_raw": ir.get("H_output_raw")},
            "I_fakevlm": {"formal_overall": ir.get("I_fakevlm__formal_overall"),
                          "outcome_category": ir.get("I_outcome_category"),
                          "response_official": ir.get("I_response_official"),
                          "generated_text": ir.get("I_generated_text")},
            "other_groups": {g: {k: ir.get(f"{g}__{k}") for k in ("formal_overall", "formal_local")}
                             for g in ("A_probe", "B_trufor", "C_pim", "D_fixed_dual", "E_fixed_triple")},
        })
    def first(pred):
        # prefer a sample not yet used by another category; fall back to any match
        for allow_used in (False, True):
            for sid in sids:
                if not allow_used and sid in used: continue
                try:
                    if pred(sid): return sid
                except Exception:
                    pass
        return None
    def j_entry(sid): return entries.get(sid) or {}
    add("01_correct_label_explanation_proxy_loc",
        first(lambda s: truth[s]["truth_local"] == "Tampered" and truth[s].get("localization_primary_metric_eligible")
              and j_overall(s) == "Fake" and (j_entry(s).get("mask_metrics") or {}).get("iou_mask", 0) >= 0.5
              and (det_by[s].get("explanation_proxy") or {}).get("valid_explanation_rule")
              and (det_by[s].get("explanation_proxy") or {}).get("spatial_location_proxy")),
        "判断正确+规则代理解释含空间/证据+定位IoU>=0.5（自动候选）")
    add("02_correct_label_weak_generic_explanation",
        first(lambda s: truth[s]["truth_group"] in ("T", "E") and j_overall(s) == "Fake"
              and (not (det_by[s].get("explanation_proxy") or {}).get("object_mention_proxy")
                   or not (det_by[s].get("explanation_proxy") or {}).get("spatial_location_proxy")
                   or not (det_by[s].get("explanation_proxy") or {}).get("specific_evidence_proxy")
                   or (det_by[s].get("explanation_proxy") or {}).get("label_only_rule"))),
        "判断正确但解释规则代理泛化/缺对象/缺位置/缺具体依据")
    add("03_correct_label_wrong_location",
        first(lambda s: truth[s]["truth_local"] == "Tampered" and truth[s].get("localization_primary_metric_eligible")
              and j_overall(s) == "Fake" and j_entry(s).get("loc_status") != "valid_nonempty_mask")
        or first(lambda s: truth[s]["truth_local"] == "Tampered" and truth[s].get("localization_primary_metric_eligible")
                 and j_overall(s) == "Fake" and (j_entry(s).get("mask_metrics") or {}).get("iou_mask", 1) < 0.1
                 and j_entry(s).get("valid_nonempty_mask")),
        "判断正确但定位错误/空掩码/未生成有效掩码")
    add("04_detection_miss_skipped_or_entered_negative",
        first(lambda s: truth[s]["truth_local"] == "Tampered" and j_overall(s) == "Real"
              and (det_by[s].get("route") or {}).get("official_skip_substring_present")),
        "检测漏判为未篡改导致按官方路由跳过定位")
    add("05_real_photo_false_positive",
        first(lambda s: truth[s]["truth_group"] == "R" and j_overall(s) == "Fake"),
        "真实照片误报为篡改/Fake")
    add("06_document_local_text_edit",
        first(lambda s: truth[s].get("content_class") == "document_text" and truth[s]["truth_local"] == "Tampered"),
        "文档局部文字编辑案例")
    add("07_face_tampering",
        first(lambda s: truth[s].get("edit_method") in ("face_manipulation", "gan_face_attribute_edit", "diffusion_face_edit")),
        "人脸篡改案例")
    add("08_traditional_splicing_copy_move",
        first(lambda s: truth[s].get("edit_method") in ("splicing", "copy_move")),
        "传统拼接/复制移动案例")
    add("09_ai_generated_whole_image_G",
        first(lambda s: truth[s].get("truth_group") == "G"),
        "AI整图生成底图案例（DTE原生篡改检测语义与统一Fake映射需区分）")
    add("10_generative_local_edit_E",
        first(lambda s: truth[s].get("truth_group") == "E"),
        "AI生成底图局部编辑案例")
    add("11_J_vs_G_disagreement",
        first(lambda s: (j_overall(s) or "UNPARSEABLE") != (ir_label(i_rows, s, "G_auto_deep__formal_overall"))),
        "FakeShield与G自主深判结论明显分歧案例")
    add("12_route_mismatch_natural_language",
        first(lambda s: (det_by[s].get("route") or {}).get("route_mismatch_type") in ("entered_but_text_negative", "skip_but_text_positive")),
        "自然语言未篡改表达与官方has not been tampered with字符串路由不一致案例")
    add("13_detection_positive_empty_or_noseg_mask",
        first(lambda s: j_overall(s) == "Fake" and j_entry(s).get("loc_status") in ("empty_mask", "no_seg_no_valid_seg", "localization_inference_failed", "postprocess_failed")),
        "检测阳性但定位空掩码/无有效SEG/失败案例")
    return cases


def ir_label(i_rows, sid, key):
    return (i_rows.get(sid) or {}).get(key)


def error_propagation(truth, det_by, loc_by, sids):
    """Detection -> official route -> mask availability cross-tabs for edited/primary subsets."""
    def summarize(ids):
        n = len(ids)
        pos = [s for s in ids if (det_by[s].get("parsed") or {}).get("unified_overall") == "Fake"]
        neg = [s for s in ids if (det_by[s].get("parsed") or {}).get("unified_overall") == "Real"]
        skip = [s for s in ids if (det_by[s].get("route") or {}).get("official_skip_substring_present")]
        entered = [s for s in ids if (loc_by.get(s) or {}).get("entered_localization")
                   or not (det_by[s].get("route") or {}).get("official_skip_substring_present")]
        valid = [s for s in ids if (loc_by.get(s) or {}).get("status") == "valid_nonempty_mask"]
        status = collections.Counter((loc_by.get(s) or {}).get("status") for s in ids)
        def ent(s): return s in entered
        return {
            "n": n,
            "dte_text_positive_n": len(pos), "dte_text_positive_rate": rate(len(pos), n),
            "dte_text_negative_n": len(neg), "dte_text_negative_rate": rate(len(neg), n),
            "official_route_skip_n": len(skip), "official_route_skip_rate": rate(len(skip), n),
            "entered_localization_n": len(entered), "entered_localization_rate": rate(len(entered), n),
            "valid_nonempty_mask_n": len(valid), "valid_nonempty_mask_rate": rate(len(valid), n),
            "empty_mask_n": status.get("empty_mask", 0),
            "no_seg_no_valid_seg_n": status.get("no_seg_no_valid_seg", 0),
            "loc_inference_failed_n": status.get("localization_inference_failed", 0),
            "postprocess_failed_n": status.get("postprocess_failed", 0),
            "dte_positive_with_valid_mask_n": sum(1 for s in pos if s in valid),
            "dte_positive_but_skipped_n": sum(1 for s in pos if s in skip),
            "dte_positive_but_empty_n": sum(1 for s in pos if (loc_by.get(s) or {}).get("status") == "empty_mask"),
            "dte_negative_entered_n": sum(1 for s in neg if ent(s)),
            "dte_negative_with_valid_mask_n": sum(1 for s in neg if s in valid),
            "valid_mask_given_entered_rate": rate(len(valid), len(entered)),
            "end_to_end_valid_rate": rate(len(valid), n),
            "lost_at_route_skip_pp": round(len(skip) / n * 100.0, 2) if n else None,
            "cross_tabs": {
                "dte_pos__route_enter__valid": sum(1 for s in pos if s not in skip and s in valid),
                "dte_pos__route_enter__empty": sum(1 for s in pos if s not in skip and (loc_by.get(s) or {}).get("status") == "empty_mask"),
                "dte_pos__route_skip": sum(1 for s in pos if s in skip),
                "dte_neg__route_enter__valid": sum(1 for s in neg if s not in skip and s in valid),
                "dte_neg__route_enter__empty": sum(1 for s in neg if s not in skip and (loc_by.get(s) or {}).get("status") == "empty_mask"),
                "dte_neg__route_skip": sum(1 for s in neg if s in skip),
            },
        }
    edited = [s for s in sids if truth[s].get("truth_local") == "Tampered"]
    primary = [s for s in sids if truth[s].get("localization_primary_metric_eligible")]
    return {"edited_800_end_to_end": summarize(edited),
            "primary_783_end_to_end": summarize(primary),
            "definitions": "entered = official skip substring absent; valid mask = valid_nonempty_mask; end-to-end rate denominator includes skipped/missed/failed; empty/noSEG/failure kept separate."}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--partial", action="store_true", help="allow partial data for development (not for final report)")
    args = ap.parse_args()
    J.ensure_dirs()
    truth = J.load_truth_dict()
    inputs = J.jload(J.DATA / "inputs.json", [])
    sids = [x["sample_id"] for x in inputs]
    det_by, det_bstat = J.load_records("detection")
    loc_by, loc_bstat = J.load_records("localization")
    if len(det_by) != 2000 or len(loc_by) != 2000:
        if not args.partial:
            raise SystemExit(f"J records incomplete det={len(det_by)} loc={len(loc_by)}")
    i_rows = load_i_comparison()
    ag_long = load_ag_long()
    if set(i_rows) != set(sids):
        raise SystemExit("A-I sample ids mismatch")
    features = build_features(truth, sids, i_rows, det_by, loc_by)
    # A-J metrics by group
    blocks = {g: metric_block(features, truth, g, sids) for g in J.GROUPS10}
    rows_group = []
    for g in J.GROUPS10:
        b = blocks[g]; of = b.get("overall_formal") or {}; ow = b.get("overall_raw") or {}
        lf = b.get("local_formal") or {}; lr = b.get("local_raw") or {}; jt = b.get("joint") or {}
        row = {
            "group": g, "n": len(sids),
            "overall_applicable": g in J.OVERALL_GROUPS, "local_applicable": g in EXISTING_LOCAL_GROUPS or g == "J_fakeshield",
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
            "local_formal_tp": lf.get("tp"), "local_formal_fp": lf.get("fp"), "local_formal_fn": lf.get("fn"), "local_formal_tn": lf.get("tn"),
            "local_formal_precision": lf.get("precision"), "local_formal_recall": lf.get("recall"), "local_formal_f1": lf.get("f1"),
            "local_formal_abstain": lf.get("abstain"), "local_formal_system_failure": lf.get("system_failure"),
            "local_formal_both_correct": jt.get("both_correct"), "local_formal_both_correct_rate": jt.get("both_correct_rate"),
        }
        if g == "J_fakeshield":
            lt = b.get("local_formal_text") or {}; lb = b.get("local_formal_mask_binary") or {}
            row.update({
                "J_overall_accuracy": of.get("accuracy"), "J_overall_macro_f1": of.get("macro_f1"),
                "J_local_text_accuracy": lt.get("accuracy"), "J_local_text_precision": lt.get("precision"),
                "J_local_text_recall": lt.get("recall"), "J_local_text_f1": lt.get("f1"),
                "J_local_text_tp": lt.get("tp"), "J_local_text_fp": lt.get("fp"),
                "J_local_text_fn": lt.get("fn"), "J_local_text_tn": lt.get("tn"),
                "J_local_text_system_failure": lt.get("system_failure"),
                "J_local_mask_strict_accuracy": lf.get("accuracy"), "J_local_mask_strict_precision": lf.get("precision"),
                "J_local_mask_strict_recall": lf.get("recall"), "J_local_mask_strict_f1": lf.get("f1"),
                "J_local_mask_strict_tp": lf.get("tp"), "J_local_mask_strict_fp": lf.get("fp"),
                "J_local_mask_strict_fn": lf.get("fn"), "J_local_mask_strict_tn": lf.get("tn"),
                "J_local_mask_strict_system_failure": lf.get("system_failure"),
                "J_local_mask_binary_accuracy": lb.get("accuracy"), "J_local_mask_binary_precision": lb.get("precision"),
                "J_local_mask_binary_recall": lb.get("recall"), "J_local_mask_binary_f1": lb.get("f1"),
                "J_local_mask_binary_tp": lb.get("tp"), "J_local_mask_binary_fp": lb.get("fp"),
                "J_local_mask_binary_fn": lb.get("fn"), "J_local_mask_binary_tn": lb.get("tn"),
            })
        rows_group.append(row)

    # stratified A-J full
    tables = build_stratified(features, truth, sids)
    # subsets
    subset_defs = {
        "full_2000": [s for s in sids],
        "R_G_1200_whole_generation": [s for s in sids if truth[s].get("truth_group") in ("R", "G")],
        "R_T_1450_real_vs_realbase_tamper": [s for s in sids if truth[s].get("truth_group") in ("R", "T")],
        "G_E_550_generated_base_local_edit_distinction": [s for s in sids if truth[s].get("truth_group") in ("G", "E")],
        "T_E_800_edited_detection_localization": [s for s in sids if truth[s].get("truth_group") in ("T", "E")],
        "R_G_1200_no_local_edit_false_positive": [s for s in sids if truth[s].get("truth_group") in ("R", "G")],
    }
    subset_rows = []
    for sub, sub_sids in subset_defs.items():
        for g in J.GROUPS10:
            block = metric_block(features, truth, g, sub_sids)
            r = flatten_metric_row(g, "subset", sub, len(sub_sids), block, subset=sub)
            subset_rows.append(r)
    # J subset summary detailed (route/mask counts + local variants)
    subset_summary = {}
    for sub, sub_sids in subset_defs.items():
        jb = metric_block(features, truth, "J_fakeshield", sub_sids)
        subset_summary[sub] = {
            "n": len(sub_sids),
            "overall_formal": jb.get("overall_formal"),
            "local_formal_mask_strict": jb.get("local_formal"),
            "local_formal_text": jb.get("local_formal_text"),
            "local_formal_mask_binary": jb.get("local_formal_mask_binary"),
            "official_skip_n": sum(1 for s in sub_sids if (det_by[s].get("route") or {}).get("official_skip_substring_present")),
            "valid_nonempty_mask_n": sum(1 for s in sub_sids if (loc_by[s] or {}).get("status") == "valid_nonempty_mask"),
            "skipped_official_n": sum(1 for s in sub_sids if (loc_by[s] or {}).get("status") == "skipped_official_not_tampered"),
            "empty_mask_n": sum(1 for s in sub_sids if (loc_by[s] or {}).get("status") == "empty_mask"),
            "entered_localization_n": sum(1 for s in sub_sids if not (det_by[s].get("route") or {}).get("official_skip_substring_present")),
        }

    # localization
    entries, loc_rows_j, per_loc = localization_analysis(truth, det_by, loc_by, sids)
    loc_pairs = paired_localization(entries, ag_long)
    loc_comp = localization_comparison_table(loc_rows_j, J.AG_ANALYSIS / "localization_analysis.csv")
    loc_primary = next((r for r in loc_rows_j if r["subset"] == "primary_783_end_to_end"), {})

    # paired overall
    paired_j = [j_vs_control_overall(features, truth, sids, ctrl) for ctrl in I_PAIR_CONTROLS]
    paired_all = []
    for i_a in range(len(J.OVERALL_GROUPS)):
        for i_b in range(i_a + 1, len(J.OVERALL_GROUPS)):
            a, b = J.OVERALL_GROUPS[i_a], J.OVERALL_GROUPS[i_b]
            pp = paired_pair(features, truth, sids, a, b, "overall", include_f1_ci=False)
            paired_all.append({"pair": f"{b}_vs_{a}", "baseline": a, "control": b,
                               "n": pp["n"], "baseline_accuracy": pp["baseline_accuracy"],
                               "control_accuracy": pp["control_accuracy"],
                               "delta_control_minus_baseline_pp": pp["delta_control_minus_baseline_pp"],
                               "baseline_wrong_control_correct_n": pp["baseline_wrong_control_correct_n"],
                               "baseline_correct_control_wrong_n": pp["baseline_correct_control_wrong_n"],
                               "mcnemar_exact_p": pp["mcnemar_exact_p"],
                               "paired_bootstrap_ci95_delta_pp": pp["paired_bootstrap_ci95_delta_pp"],
                               "baseline_F1": pp["baseline_F1"], "control_F1": pp["control_F1"],
                               "delta_F1_control_minus_baseline": pp["delta_F1_control_minus_baseline"]})
    # paired local J text/mask vs B/D/E/G/H
    paired_local = []
    for variant in ("text", "mask_strict", "mask_binary"):
        for ctrl in LOCAL_PAIR_CONTROLS:
            paired_local.append(paired_local_j(features, truth, sids, ctrl, variant))

    # explanation quality
    expl_overall, expl_by_dim, i_expl = explanation_quality(truth, det_by, loc_by, entries, sids)
    # I summary for comparison
    i_summary = J.jload(J.I_EXP / "summary.json", {}) or {}
    i_parse = i_summary.get("I_parse_summary", {})
    i_out = i_summary.get("I_outcomes", {})
    i_im = (i_summary.get("metrics_by_group", {}).get("I_fakevlm", {}) or {}).get("overall_formal", {})
    expl_comp_rows = [
        {"metric": "valid_explanation_rate", "I_fakevlm": i_out.get("explanation_rate"),
         "J_fakeshield": expl_overall["valid_explanation_proxy_rate"], "note": "I=normal_classification_and_explanation/total; J=rule proxy valid_explanation"},
        {"metric": "label_only_rate", "I_fakevlm": (i_parse.get("label_only_n") or 0) / 2000 if i_parse else None,
         "J_fakeshield": expl_overall["label_only_proxy_rate"], "note": "proxy/rule label only"},
        {"metric": "abnormal_char_rate", "I_fakevlm": (i_parse.get("abnormal_char_n") or 0) / 2000 if i_parse else None,
         "J_fakeshield": expl_overall["abnormal_char_rate"], "note": "non-ASCII/control char diagnostic"},
        {"metric": "repetition_rate", "I_fakevlm": (i_parse.get("repetition_n") or 0) / 2000 if i_parse else None,
         "J_fakeshield": expl_overall["repetition_rate"], "note": "rule diagnostic"},
        {"metric": "truncation_256_rate", "I_fakevlm": (i_parse.get("reached_256_limit_n") or 0) / 2000 if i_parse else None,
         "J_fakeshield": expl_overall["truncated_rate"], "note": "I max256; J max1024"},
        {"metric": "normalized_template_duplicate_rate", "I_fakevlm": i_expl.get("i_normalized_template_duplicate_rate"),
         "J_fakeshield": expl_overall["normalized_template_duplicate_rate"], "note": "normalized text appears >=2 times"},
        {"metric": "object_mention_proxy_rate", "I_fakevlm": None, "J_fakeshield": expl_overall["object_mention_proxy_rate"], "note": "J rule proxy only"},
        {"metric": "spatial_location_proxy_rate", "I_fakevlm": None, "J_fakeshield": expl_overall["spatial_location_proxy_rate"], "note": "J rule proxy only"},
        {"metric": "specific_evidence_proxy_rate", "I_fakevlm": None, "J_fakeshield": expl_overall["specific_evidence_proxy_rate"], "note": "J rule proxy only"},
        {"metric": "unparseable_n", "I_fakevlm": i_parse.get("unparseable_n"), "J_fakeshield": (blocks["J_fakeshield"]["overall_formal"] or {}).get("unparseable_n"),
         "note": "formal denominator retained"},
        {"metric": "explanations_include_localization", "I_fakevlm": "N/A (no localization)",
         "J_fakeshield": "mask+raw loc output",
         "note": "J localization separate module using DTE raw description"},
    ]

    # costs
    cost_rows = []
    if (J.I_ANALYSIS / "cost_analysis.csv").exists():
        with (J.I_ANALYSIS / "cost_analysis.csv").open(encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if r.get("group") != "J_fakeshield": cost_rows.append(dict(r))
    det_walls = []; loc_walls = []
    det_peak_alloc = []; det_peak_res = []; loc_peak_res = []
    for b in range(1, 101):
        dm = J.jload(J.det_batch_dir(b) / "run_meta.json", {}) or {}
        lm = J.jload(J.loc_batch_dir(b) / "run_meta.json", {}) or {}
        if isinstance(dm.get("batch_wall_s"), (int, float)): det_walls.append(float(dm["batch_wall_s"]))
        if isinstance(lm.get("batch_wall_s"), (int, float)): loc_walls.append(float(lm["batch_wall_s"]))
    det_el = [float(r["elapsed_s"]) for r in det_by.values() if isinstance(r.get("elapsed_s"), (int, float))]
    loc_el = [float(r["elapsed_s"]) for r in loc_by.values() if r.get("inference_run") and isinstance(r.get("elapsed_s"), (int, float))]
    det_tok_in = [int(r.get("prompt_token_count") or 0) for r in det_by.values()]
    det_tok_out = [int(r.get("generated_token_count") or 0) for r in det_by.values()]
    loc_tok_in = [int(r.get("prompt_token_count") or 0) for r in loc_by.values() if r.get("inference_run")]
    loc_tok_out = [int(r.get("generated_token_count") or 0) for r in loc_by.values() if r.get("inference_run")]
    det_peak = [float(r.get("peak_vram_reserved_gb") or 0) for r in det_by.values()]
    loc_peak = [float(r.get("peak_vram_reserved_gb") or 0) for r in loc_by.values() if r.get("inference_run")]
    loc_infer_n = len(loc_el)
    j_cost = {
        "group": "J_fakeshield", "n_images": 2000,
        "backend_concurrency": 1, "model_policy_mode": "external_fakeshield_dte_dtg_plus_mflm_official_compat",
        "batch_wall_s_sum": round(sum(det_walls), 3),
        "batch_wall_s_mean": round(sum(det_walls) / len(det_walls), 3) if det_walls else None,
        "batches_present": len(det_walls),
        "batches_done": sum(1 for b in range(1, 101) if (J.jload(J.det_batch_dir(b) / "batch_done.json", {}) or {}).get("done")),
        "throughput_img_per_h_from_batch_wall": round(2000 * 3600.0 / sum(det_walls), 3) if det_walls else None,
        "per_image_elapsed_mean_s": safe_mean(det_el), "per_image_elapsed_median_s": round(statistics.median(det_el), 4) if det_el else None,
        "per_image_elapsed_p90_s": round(percentile(det_el, 0.9), 4) if det_el else None,
        "per_image_elapsed_p95_s": round(percentile(det_el, 0.95), 4) if det_el else None,
        "per_image_e2e_mean_s": safe_mean(det_el),
        "input_tokens_total": int(sum(det_tok_in)), "input_tokens_mean": safe_mean(det_tok_in),
        "generated_tokens_total": int(sum(det_tok_out)), "generated_tokens_mean": safe_mean(det_tok_out),
        "peak_vram_gb_max": max(det_peak) if det_peak else None,
        "peak_vram_gb_mean": safe_mean(det_peak),
        "expert_calls_total": 0, "expert_calls_mean": 0.0,
        "program_injected_fixed_actions_total": 0, "program_injected_fixed_actions_mean": 0.0,
        "real_mllm_turns_total_after_fixed": 2000 + loc_infer_n,
        "real_mllm_turns_mean_after_fixed": round((2000 + loc_infer_n) / 2000.0, 4),
        "format_retries_total": 0, "format_retries_mean": 0.0,
        "synthesis_elapsed_total_s": 0.0, "synthesis_elapsed_mean_s": 0.0,
        "synthesis_input_tokens_total": 0, "synthesis_generated_tokens_total": 0,
        "objective_validation_and_last_check_cost_note": "N/A: FakeShield DTG+DTE-FDM then conditional MFLM; no tools/LAST CHECK/synthesis",
        "expert_calls_cached_verified": 0, "expert_calls_uncached_telemetry": 0,
        "cache_hit_rate_verified": None,
        "measured_cold_expert_mean_s": None,
        "online_estimated_mean_s_from_cold_expert_timing": None,
        "shared_cache_actual_expert_elapsed_mean_s": None,
        "cold_expert_estimated_mean_s": None,
        "shared_cache_saving_mean_s": None,
        "cost_definition_note": "FakeShield official-compatible runtime312: DTG resnet50 per image + DTE-FDM fp16 generate (temp0.2/do_sample/top_p=None/beams1/max1024) ~10.2s/img; MFLM bf16 no-box path only entered samples ~1.0s/img; batch_wall_s_sum/throughput are DTE stage (100 batches); MFLM stage: "
                                f"loc_batches_wall_s_sum={round(sum(loc_walls),3)}, loc_batches_wall_mean={round(sum(loc_walls)/len(loc_walls),3) if loc_walls else None}, loc_infer_n={loc_infer_n}, loc_infer_mean_elapsed_s={safe_mean(loc_el)}, loc_peak_reserved_max={max(loc_peak) if loc_peak else None}, loc_input_tokens_mean={safe_mean(loc_tok_in)}, loc_output_tokens_mean={safe_mean(loc_tok_out)}; protocol/backend differs from A-I.",
    }
    cost_rows.append(j_cost)

    # per-image comparison
    per_image = []
    for sid in sids:
        hr = i_rows[sid]; t = truth[sid]
        row = {"sample_id": sid, "batch": t.get("batch"), "order": t.get("order"),
               "dataset": t.get("dataset"), "module": t.get("module"), "truth_group": t.get("truth_group"),
               "truth_overall": t.get("truth_overall"), "truth_local": t.get("truth_local"),
               "content_class": t.get("content_class"), "content_label": t.get("content_label"),
               "era_bin": t.get("era_bin"), "edit_method": t.get("edit_method"), "generator": t.get("generator"),
               "mask_kind": t.get("mask_kind"), "mask_area_ratio": t.get("mask_area_ratio"),
               "history_unseen_dataset": t.get("history_unseen_dataset"),
               "localization_primary_metric_eligible": t.get("localization_primary_metric_eligible")}
        for k, v in hr.items():
            if k in row: continue
            if k.startswith(("A_probe__", "B_trufor__", "C_pim__", "F_fast__", "G_auto_deep__", "D_fixed_dual__",
                             "E_fixed_triple__", "H_qwen__", "H_", "I_fakevlm__", "I_")):
                row[k] = v
        dr = det_by.get(sid) or {}; lr = loc_by.get(sid) or {}; p = dr.get("parsed") or {}
        ep = dr.get("explanation_proxy") or {}; dg = dr.get("diagnostics") or {}
        me = (entries.get(sid) or {}).get("mask_metrics") or {}
        route = dr.get("route") or {}
        j_overall = p.get("unified_overall")
        j_text = p.get("dte_local_text")
        mask_strict = ("Tampered" if lr.get("status") == "valid_nonempty_mask" else
                       ("Not tampered" if lr.get("status") == "skipped_official_not_tampered" else "SYSTEM_FAILURE"))
        mask_binary = "Tampered" if lr.get("status") == "valid_nonempty_mask" else "Not tampered"
        g_label = hr.get("G_auto_deep__formal_overall")
        j_state = state_of(t.get("truth_overall"), j_overall, "J_fakeshield", "overall")
        jt_state = state_of(t.get("truth_local"), "SYSTEM_FAILURE" if j_text not in ("Tampered", "Not tampered") else j_text, "J_fakeshield", "local")
        jm_state = state_of(t.get("truth_local"), mask_strict, "J_fakeshield", "local")
        row.update({
            "J_formal_overall": j_overall, "J_dte_tamper_status": p.get("dte_tamper_status"),
            "J_dte_local_text": j_text, "J_parse_status": p.get("parse_status"), "J_parse_rule": p.get("parse_rule"),
            "J_contradiction_flag": bool(p.get("contradiction_flag")),
            "J_dtg_label": (dr.get("dtg") or {}).get("label"), "J_dtg_name": (dr.get("dtg") or {}).get("label_name"),
            "J_dtg_probs": (dr.get("dtg") or {}).get("probs"),
            "J_actual_question": dr.get("actual_question"), "J_prompt_token_count": dr.get("prompt_token_count"),
            "J_raw_output": dr.get("raw_output"), "J_generated_token_count": dr.get("generated_token_count"),
            "J_eos_generated": dr.get("eos_generated"), "J_truncated": dr.get("truncated"),
            "J_seed": dr.get("seed"),
            "J_abnormal_char_flag": bool(dg.get("abnormal_char_flag")),
            "J_repetition_flag": bool(dg.get("repetition_flag")),
            "J_valid_explanation_proxy": bool(ep.get("valid_explanation_rule")),
            "J_label_only_proxy": bool(ep.get("label_only_rule")),
            "J_object_mention_proxy": bool(ep.get("object_mention_proxy")),
            "J_spatial_location_proxy": bool(ep.get("spatial_location_proxy")),
            "J_specific_evidence_proxy": bool(ep.get("specific_evidence_proxy")),
            "J_detection_explanation_contradiction": bool(ep.get("detection_explanation_contradiction")),
            "J_route_action": route.get("route_action"), "J_route_mismatch_type": route.get("route_mismatch_type"),
            "J_official_skip_substring_present": bool(route.get("official_skip_substring_present")),
            "J_loc_status": lr.get("status"), "J_loc_question": lr.get("question"),
            "J_loc_question_seed": lr.get("question_seed"), "J_loc_raw_output": lr.get("raw_output"),
            "J_loc_seg_count": lr.get("seg_count"), "J_loc_pred_masks_n": lr.get("pred_masks_n"),
            "J_loc_error": lr.get("error"), "J_loc_input_description": lr.get("localization_input_description"),
            "J_mask_path": lr.get("pred_mask_path"), "J_pred_mask_exists": (J.ROOT / lr["pred_mask_path"]).exists() if lr.get("pred_mask_path") else False,
            "J_pred_area_ratio": lr.get("pred_area_ratio"), "J_pred_bbox_norm_1000": lr.get("pred_bbox_norm_1000"),
            "J_dte_elapsed_s": dr.get("elapsed_s"), "J_loc_elapsed_s": lr.get("elapsed_s"),
            "J_dte_peak_vram_reserved_gb": dr.get("peak_vram_reserved_gb"),
            "J_loc_peak_vram_reserved_gb": lr.get("peak_vram_reserved_gb"),
            "J_local_mask_strict_pred": mask_strict, "J_local_mask_binary_pred": mask_binary,
            "J_iou_bbox": r4(me.get("iou_bbox")), "J_iou_mask": r4(me.get("iou_mask")),
            "J_hit_bbox": me.get("hit_bbox"), "J_hit_mask": me.get("hit_mask"),
            "J_pixel_precision": r4(me.get("pixel_precision")), "J_pixel_recall": r4(me.get("pixel_recall")),
            "J_pixel_f1": r4(me.get("pixel_f1")), "J_predicted_any_mask": me.get("predicted_any"),
            "J_overall_state": j_state, "J_local_text_state": jt_state, "J_local_mask_state": jm_state,
            "J_vs_G_disagreement": bool((j_overall or "UNPARSEABLE") != (g_label or "UNPARSEABLE")),
        })
        per_image.append(row)

    # raw outputs / masks manifest / failures
    raw_rows = []
    for sid in sids:
        dr = det_by.get(sid) or {}; lr = loc_by.get(sid) or {}; p = dr.get("parsed") or {}
        ep = dr.get("explanation_proxy") or {}
        raw_rows.append({
            "sample_id": sid, "batch": dr.get("batch"), "order": dr.get("order"), "global_index": dr.get("global_index"),
            "dtg_label": (dr.get("dtg") or {}).get("label"), "dtg_name": (dr.get("dtg") or {}).get("label_name"),
            "actual_question": dr.get("actual_question"), "dte_raw_output": dr.get("raw_output"),
            "dte_unified_overall": p.get("unified_overall"), "dte_tamper_status": p.get("dte_tamper_status"),
            "dte_local_text": p.get("dte_local_text"), "dte_parse_status": p.get("parse_status"),
            "dte_parse_rule": p.get("parse_rule"), "dte_contradiction": p.get("contradiction_flag"),
            "explanation_valid_proxy": ep.get("valid_explanation_rule"), "label_only_proxy": ep.get("label_only_rule"),
            "explanation_object_terms": ep.get("object_terms_proxy"),
            "explanation_spatial_terms": ep.get("spatial_terms_proxy"),
            "explanation_evidence_terms": ep.get("evidence_terms_proxy"),
            "route_action": (dr.get("route") or {}).get("route_action"),
            "route_mismatch_type": (dr.get("route") or {}).get("route_mismatch_type"),
            "loc_status": lr.get("status"), "loc_question": lr.get("question"),
            "loc_input_description": lr.get("localization_input_description"),
            "loc_raw_output": lr.get("raw_output"), "loc_seg_count": lr.get("seg_count"),
            "loc_pred_masks_n": lr.get("pred_masks_n"), "loc_mask_path": lr.get("pred_mask_path"),
            "loc_pred_area_ratio": lr.get("pred_area_ratio"), "loc_pred_bbox_norm_1000": lr.get("pred_bbox_norm_1000"),
            "loc_error": lr.get("error"), "dte_elapsed_s": dr.get("elapsed_s"), "loc_elapsed_s": lr.get("elapsed_s"),
        })
    mask_manifest = []
    for sid in sids:
        lr = loc_by.get(sid) or {}; t = truth[sid]
        mp = lr.get("pred_mask_path")
        exists = bool(mp and (J.ROOT / mp).exists())
        me = J.mask_eval((J.ROOT / mp) if exists else None, t) if t.get("mask_rel") else {}
        mask_manifest.append({
            "sample_id": sid, "truth_local": t.get("truth_local"), "truth_overall": t.get("truth_overall"),
            "truth_group": t.get("truth_group"), "loc_status": lr.get("status"),
            "inference_run": lr.get("inference_run"), "pred_mask_path": mp, "pred_mask_exists": exists,
            "pred_mask_size_wh": lr.get("pred_mask_size_wh"), "input_size_wh": lr.get("input_image_size_wh"),
            "pred_area_px": lr.get("pred_area_px"), "pred_area_ratio": lr.get("pred_area_ratio"),
            "pred_bbox_norm_1000": lr.get("pred_bbox_norm_1000"),
            "valid_nonempty_mask": bool((me or {}).get("valid_nonempty_mask")),
            "mask_file_bytes": (J.ROOT / mp).stat().st_size if exists else 0,
        })
    failures = []
    for b in range(1, 101):
        for kind, base in (("detection", J.det_batch_dir(b)), ("localization", J.loc_batch_dir(b))):
            for f in (J.jload(base / "failures.json", []) or []):
                failures.append({**f, "kind": kind, "batch": b})

    # representative cases
    cases = represent_cases(truth, det_by, loc_by, entries, features, i_rows, ag_long, sids)
    J.jwrite(OUT / "representative_cases.json", {"generated_at": J.ts(), "n": len(cases),
             "note": "automatic first-match selection only; NOT manual visual review", "cases": cases})
    md = ["# §14.203 J组FakeShield代表案例（自动选取，非人工视觉审核）\n"]
    for c in cases:
        md.append(f"## {c['category']} — `{c['sample_id']}`\n")
        md.append(f"- 选择规则：{c['note']}（{c['selection']}）")
        md.append(f"- 真值：{c['truth']}")
        j = c["J"]
        md.append(f"- J DTG：{j.get('dtg')}")
        md.append(f"- J DTE解析：{j.get('parsed', {}).get('unified_overall')} / {j.get('parsed', {}).get('dte_tamper_status')} rule={j.get('parsed', {}).get('parse_rule')} route={j.get('route', {}).get('route_action')}/{j.get('route', {}).get('route_mismatch_type')}")
        md.append(f"- J DTE原文：```\n{j.get('raw_dte_output')}\n```")
        md.append(f"- J 解释代理：{j.get('explanation_proxy')}")
        md.append(f"- J 定位：status={j.get('loc_status')} q={j.get('loc_question')} raw={j.get('loc_raw_output')} seg={j.get('seg_count')} masks={j.get('pred_masks_n')} area={j.get('pred_area_ratio')} IoUbbox/mask={j.get('iou_bbox')}/{j.get('iou_mask')} pixelP/R/F1={j.get('pixel_precision')}/{j.get('pixel_recall')}/{j.get('pixel_f1')}")
        md.append(f"- F：{c['F_fast']}")
        md.append(f"- G：{c['G_auto_deep']}")
        md.append(f"- H：{c['H_qwen']}")
        md.append(f"- I：{c['I_fakevlm']}")
        md.append("")
    (OUT / "representative_cases.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    # manual review sheet (distinct from automatic/proxy; not fabricated)
    manual_rows = []
    for c in cases:
        j = c["J"]
        manual_rows.append({
            "sample_id": c["sample_id"], "category": c["category"],
            "truth_overall": c["truth"].get("truth_overall"), "truth_local": c["truth"].get("truth_local"),
            "J_overall": j.get("parsed", {}).get("unified_overall"), "J_loc_status": j.get("loc_status"),
            "auto_valid_explanation_proxy": j.get("explanation_proxy", {}).get("valid_explanation_rule"),
            "auto_object_proxy": j.get("explanation_proxy", {}).get("object_mention_proxy"),
            "auto_spatial_proxy": j.get("explanation_proxy", {}).get("spatial_location_proxy"),
            "auto_evidence_proxy": j.get("explanation_proxy", {}).get("specific_evidence_proxy"),
            "auto_iou_bbox": j.get("iou_bbox"), "auto_iou_mask": j.get("iou_mask"),
            "manual_visual_review_status": "not_performed_by_automatic_pipeline; pending human review",
            "manual_visual_object_correct": None, "manual_visual_location_correct": None,
            "manual_visual_explanation_correct": None, "manual_visual_note": "",
        })
    wcsv(OUT / "explanation_manual_review_sheet.csv", manual_rows)

    # summary
    def parse_counts(key):
        return dict(collections.Counter(str((det_by[s].get("parsed") or {}).get(key)) for s in sids))
    j_of = blocks["J_fakeshield"]["overall_formal"]
    summary = {
        "schema": "benchmark2000_j_ten_group_summary_14203/1", "generated_at": J.ts(),
        "dataset": {"n": 2000, "batches": 100, "batch_size": 20,
                    "truth_overall": dict(collections.Counter(truth[s]["truth_overall"] for s in sids)),
                    "truth_local": dict(collections.Counter(truth[s]["truth_local"] for s in sids)),
                    "truth_group": dict(collections.Counter(truth[s]["truth_group"] for s in sids)),
                    "module": dict(collections.Counter(truth[s]["module"] for s in sids)),
                    "datasets": dict(collections.Counter(truth[s]["dataset"] for s in sids))},
        "config": {
            "branch": J.git_cmd("rev-parse", "--abbrev-ref", "HEAD"), "head": J.git_cmd("rev-parse", "HEAD"),
            "start_head": J.START_HEAD, "base_runtime_commit": J.BASE_RUNTIME_COMMIT,
            "official_repo_commit": J.OFFICIAL_REPO_COMMIT,
            "weights_repo": J.WEIGHT_REPO, "weights_rev": J.WEIGHT_REV,
            "clip_repo": J.CLIP_REPO, "clip_rev": J.CLIP_REV,
            "env_python": str(J.FS_PY),
            "dte_config": J.DTE_CONFIG_OFFICIAL, "mflm_config": J.MFLM_CONFIG_OFFICIAL,
            "dte_ps_text": J.DTE_PS_TEXT, "dtg_prefixes": J.DTG_PREFIX,
            "seed_scheme": f"DTE/DTG seed={J.DTE_SEED_BASE}+global_index; MFLM question seed={J.LOC_QUESTION_SEED_BASE}+global_index",
            "official_skip_substring": J.OFFICIAL_SKIP_SUBSTRING,
            "compat_modified_files": J.jload(J.CONFIG / "compat_summary.json", {}).get("modified_or_added_compat_files"),
            "ag_i_reuse": "existing A–I per_image_comparison/localization results reused unchanged; no A–I rerun",
            "uniform_mapping_note": "unified task transfer: DTE explicit tamper positive->Fake, explicit not tampered->Real; R Real, G/T/E Fake; not identical to original FakeShield paper task",
            "localization_protocol": "edited800; primary783; Columbia14; IMD3; end-to-end/entered/valid-mask conditions; pixel P/R/F1; zero-imputed for skip/miss/failure",
        },
        "metrics_by_group": blocks,
        "subset_summary": subset_summary,
        "J_parse_summary": {
            "n": 2000, "official_label_counts": parse_counts("unified_overall"),
            "dte_tamper_status_counts": parse_counts("dte_tamper_status"),
            "parse_status_counts": parse_counts("parse_status"), "parse_rule_counts": parse_counts("parse_rule"),
            "contradiction_n": sum(1 for s in sids if (det_by[s].get("parsed") or {}).get("contradiction_flag")),
            "unparseable_n": sum(1 for s in sids if (det_by[s].get("parsed") or {}).get("unified_overall") == J.UNPARSEABLE),
            "inference_failure_n": sum(1 for s in sids if det_by[s].get("inference_failed")),
            "route_action_counts": dict(collections.Counter((det_by[s].get("route") or {}).get("route_action") for s in sids)),
            "route_mismatch_counts": dict(collections.Counter((det_by[s].get("route") or {}).get("route_mismatch_type") for s in sids)),
            "loc_status_counts": dict(collections.Counter((loc_by[s] or {}).get("status") for s in sids)),
        },
        "J_explanation_quality": expl_overall,
        "I_vs_J_explanation_comparison": expl_comp_rows,
        "I_explanation_normalized_template": i_expl,
        "localization_primary_783": loc_primary,
        "error_propagation": error_propagation(truth, det_by, loc_by, sids),
        "paired_overall_J_vs_controls": paired_j,
        "paired_all_pairs_overall": paired_all,
        "paired_local_J_vs_controls": paired_local,
        "paired_localization_J_vs_controls": loc_pairs,
        "cost_rows": cost_rows,
        "failures_n": len(failures),
        "stratified_dimensions": list(tables.keys()),
        "representative_cases_n": len(cases),
        "explanation_metric_separation": {
            "automatic_statistics": "counts/rates of parser/labels/token/abnormal/repetition/truncation/contradiction/route/status",
            "rule_proxy_metrics": "object/spatial/evidence/valid-explanation/label-only/explanation-mask inconsistency/spatial side mismatch proxies",
            "manual_visual_review": "explanation_manual_review_sheet.csv created with pending status; not automatically fabricated; automatic proxies not equal to human correctness",
        },
    }
    J.jwrite(OUT / "summary.json", summary)
    J.jwrite(J.EXP / "summary.json", summary)
    wcsv(OUT / "metrics_by_group.csv", rows_group)
    wcsv(OUT / "metrics_by_module.csv", tables["module"])
    wcsv(OUT / "metrics_by_dataset.csv", tables["dataset"])
    wcsv(OUT / "metrics_by_content.csv", tables["content_class"] + tables["content_label"])
    wcsv(OUT / "metrics_by_truth.csv", tables["truth_group"] + tables["truth_overall"] + tables["truth_local"])
    all_brk = []
    for dim in ("era_bin", "edit_method", "generator", "mask_kind", "mask_area_bin", "history_seen_unseen"):
        all_brk.extend(tables[dim])
    wcsv(OUT / "metrics_by_breakdown.csv", all_brk)
    wcsv(OUT / "subset_metrics.csv", subset_rows)
    J.jwrite(OUT / "subset_summary.json", subset_summary)
    wcsv(OUT / "paired_comparison_J_vs_controls.csv", paired_j)
    J.jwrite(OUT / "paired_comparison_J_vs_controls.json", paired_j)
    wcsv(OUT / "paired_comparison_all_pairs_overall.csv", paired_all)
    J.jwrite(OUT / "paired_comparison_all_pairs_overall.json", paired_all)
    wcsv(OUT / "paired_local_J_vs_controls.csv", paired_local)
    J.jwrite(OUT / "paired_local_J_vs_controls.json", paired_local)
    wcsv(OUT / "localization_analysis_j.csv", loc_rows_j)
    J.jwrite(OUT / "localization_analysis_j.json", loc_rows_j)
    wcsv(OUT / "localization_comparison_primary783.csv", loc_comp)
    J.jwrite(OUT / "localization_comparison_primary783.json", loc_comp)
    wcsv(OUT / "paired_localization_J_vs_controls.csv", loc_pairs)
    J.jwrite(OUT / "paired_localization_J_vs_controls.json", loc_pairs)
    wcsv(OUT / "localization_per_image.csv", per_loc)
    J.jwrite(OUT / "localization_per_image.json", per_loc)
    J.jwrite(OUT / "explanation_quality_summary.json", expl_overall)
    wcsv(OUT / "explanation_quality_by_breakdown.csv", expl_by_dim)
    J.jwrite(OUT / "explanation_quality_by_breakdown.json", expl_by_dim)
    wcsv(OUT / "explanation_comparison_I_vs_J.csv", expl_comp_rows)
    wcsv(OUT / "cost_analysis.csv", cost_rows)
    wcsv(OUT / "per_image_comparison.csv", per_image)
    J.jwrite(OUT / "per_image_comparison.json", per_image)
    wcsv(OUT / "j_raw_outputs.csv", raw_rows)
    with (OUT / "j_raw_outputs.jsonl").open("w", encoding="utf-8") as fh:
        for r in raw_rows: fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    wcsv(OUT / "j_detection_records_2000.csv", [{
        "sample_id": det_by[s]["sample_id"], "batch": det_by[s].get("batch"), "order": det_by[s].get("order"),
        "global_index": det_by[s].get("global_index"), "dtg_label": (det_by[s].get("dtg") or {}).get("label"),
        "dtg_name": (det_by[s].get("dtg") or {}).get("label_name"), "dtg_probs": (det_by[s].get("dtg") or {}).get("probs"),
        "actual_question": det_by[s].get("actual_question"), "raw_output": det_by[s].get("raw_output"),
        "parsed": det_by[s].get("parsed"), "explanation_proxy": det_by[s].get("explanation_proxy"),
        "diagnostics": det_by[s].get("diagnostics"), "route": det_by[s].get("route"),
        "seed": det_by[s].get("seed"), "generated_token_count": det_by[s].get("generated_token_count"),
        "elapsed_s": det_by[s].get("elapsed_s"), "peak_vram_reserved_gb": det_by[s].get("peak_vram_reserved_gb"),
    } for s in sids])
    wcsv(OUT / "j_localization_records_2000.csv", [{
        "sample_id": loc_by[s]["sample_id"], "batch": loc_by[s].get("batch"), "order": loc_by[s].get("order"),
        "status": loc_by[s].get("status"), "inference_run": loc_by[s].get("inference_run"),
        "dte_raw_output_sha256": loc_by[s].get("dte_raw_output_sha256"),
        "question_seed": loc_by[s].get("question_seed"), "question": loc_by[s].get("question"),
        "localization_input_description": loc_by[s].get("localization_input_description"),
        "localization_full_input_text": loc_by[s].get("localization_full_input_text"),
        "raw_output": loc_by[s].get("raw_output"), "seg_count": loc_by[s].get("seg_count"),
        "pred_masks_n": loc_by[s].get("pred_masks_n"), "pred_mask_path": loc_by[s].get("pred_mask_path"),
        "pred_mask_size_wh": loc_by[s].get("pred_mask_size_wh"), "pred_area_px": loc_by[s].get("pred_area_px"),
        "pred_area_ratio": loc_by[s].get("pred_area_ratio"), "pred_bbox_norm_1000": loc_by[s].get("pred_bbox_norm_1000"),
        "error": loc_by[s].get("error"), "elapsed_s": loc_by[s].get("elapsed_s"),
        "peak_vram_reserved_gb": loc_by[s].get("peak_vram_reserved_gb"),
    } for s in sids])
    wcsv(OUT / "mask_manifest.csv", mask_manifest)
    J.jwrite(OUT / "mask_manifest.json", mask_manifest)
    wcsv(OUT / "j_failures.csv", failures)
    J.jwrite(OUT / "j_failures.json", {"n": len(failures), "failures": failures})
    print(json.dumps({
        "J_overall_formal": j_of,
        "J_local_mask_strict": blocks["J_fakeshield"]["local_formal"],
        "J_local_text": blocks["J_fakeshield"]["local_formal_text"],
        "loc_primary783": {k: loc_primary.get(k) for k in ("denominator_n", "valid_nonempty_mask_n", "entered_localization_n", "official_skip_n", "iou_bbox_mean", "iou_mask_mean", "hit_bbox_rate", "hit_mask_rate", "pixel_precision_mean", "pixel_recall_mean", "pixel_f1_mean", "pred_area_ratio_mean")},
        "explanation_quality": {k: expl_overall.get(k) for k in ("valid_explanation_proxy_rate", "label_only_proxy_rate", "object_mention_proxy_rate", "spatial_location_proxy_rate", "specific_evidence_proxy_rate", "abnormal_char_rate", "repetition_rate", "truncated_rate", "normalized_template_duplicate_rate", "detection_explanation_contradiction_parse_rate")},
        "paired_J": [{"pair": p["pair"], "d": p["delta_J_minus_control_pp"], "p": p["mcnemar_exact_p"],
                       "ci": p["paired_bootstrap_ci95_delta_J_minus_control_pp"]} for p in paired_j],
        "loc_pairs": [{"pair": p["pair"], "d_b": p["delta_iou_bbox_J_minus_control"], "d_m": p["delta_iou_mask_J_minus_control"], "hit_bbox_p": p["hit_bbox_mcnemar_exact_p"]} for p in loc_pairs],
        "n_cases": len(cases), "failures_n": len(failures),
    }, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
