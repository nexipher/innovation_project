#!/usr/bin/env python3
"""§14.199.3 full 140 x 6 regression analysis (offline, read-only on outputs)."""
from __future__ import annotations

import argparse
import collections
import csv
import json
import math
import random
import statistics
import sys
from datetime import datetime
from pathlib import Path

ROOT = FIX = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
MAIN = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(FIX))
sys.path.insert(0, str(FIX / "scripts"))
sys.path.insert(0, str(MAIN / "scripts"))

import full_regression_14199_3_common as C  # noqa: E402
import full_regression_14199_3_extract as X  # noqa: E402
from eval200_14142_common import mask_data, regions_iou  # noqa: E402
from utils.eval_metrics import (  # noqa: E402
    SYSTEM_FAILURE, dual_metrics, project_prediction, rows_from_records)

EXP = C.EXP
OUT = EXP / "analysis"
AUDIT = MAIN / "sft_data/controller_final_audit_14199_1_20261225"
AUDIT_2C = FIX / "sft_data/controller_protocol_cleanup_14199_2c_20261225"
ARMS = C.ARMS
FAST_ARMS = C.FAST_ARMS
DEEP_ARMS = C.DEEP_ARMS


def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def r4(v):
    return round(v, 4) if isinstance(v, (int, float)) else None


def mean(vals):
    vals = [v for v in vals if isinstance(v, (int, float))]
    return round(statistics.mean(vals), 4) if vals else None


def rate(a, b):
    return round(a / b, 4) if b else None


def p90(vals):
    vals = sorted(float(v) for v in vals if isinstance(v, (int, float)))
    if not vals:
        return None
    k = 0.9 * (len(vals) - 1)
    lo, hi = int(math.floor(k)), int(math.ceil(k))
    return round(vals[lo] + (vals[hi] - vals[lo]) * (k - lo), 4)


def write_csv(path, rows, fields=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = fields or (list(rows[0].keys()) if rows else [])
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if v is None else v) for k, v in r.items()})


def jsonable(obj):
    if isinstance(obj, dict):
        return {str(k): jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [jsonable(x) for x in obj]
    if isinstance(obj, (str, int, float, bool)) or obj is None:
        return obj
    return str(obj)


def jwrite(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(jsonable(obj), ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8")


def make_subsets(truth):
    ids = list(truth.keys())
    def sel(pred):
        return [sid for sid in ids if pred(truth[sid])]
    return {
        "orig60": sel(lambda s: s.get("task_set") == "orig60"),
        "orig16": sel(lambda s: s.get("set_group") == "orig16"),
        "orig_remaining44": sel(lambda s: s.get("set_group") == "orig_remaining44"),
        "cross80_valid76": sel(lambda s: s.get("task_set") == "cross80" and bool(s.get("score_primary"))),
        "cross80_all80": sel(lambda s: s.get("task_set") == "cross80"),
        "cross12": sel(lambda s: s.get("set_group") == "cross12"),
        "cross_remaining68_valid64": sel(
            lambda s: s.get("set_group") == "cross_remaining68" and bool(s.get("score_primary"))),
        "merged_valid136": sel(lambda s: bool(s.get("score_primary"))),
        "all140": ids,
        "cord_observation": sel(lambda s: not bool(s.get("score_primary"))),
    }


def group_defs():
    real_bt = ("real_photo", "real_photo_edited")
    gen_bt = ("generated_whole_image", "generated_whole_image_edited")
    return {
        "real_unedited": lambda f: f["truth_overall"] == "Real" and f["truth_local"] == "Not tampered",
        "generated_unedited": lambda f: f["truth_overall"] == "Fake" and f["truth_local"] == "Not tampered",
        "real_base_edited": lambda f: f["truth_local"] == "Tampered" and f.get("base_type") in real_bt,
        "generated_base_edited": lambda f: f["truth_local"] == "Tampered" and f.get("base_type") in gen_bt,
        "base_unknown_edited": lambda f: f["truth_local"] == "Tampered"
        and f.get("base_type") not in real_bt + gen_bt,
        "content_natural": lambda f: f.get("content_class") == "natural",
        "content_face": lambda f: f.get("content_class") == "face",
        "content_document": lambda f: f.get("content_class") == "document",
    }


def labeled_ids(ids, truth):
    return [sid for sid in ids if sid in truth and truth[sid].get("truth_overall")
            and truth[sid].get("truth_local")]


def mask_cache(truth):
    return {sid: (mask_data(s) if s.get("mask_path") else None)
            for sid, s in truth.items()}


def iou_factory(truth):
    mc = mask_cache(truth)
    def calc(regions, sample):
        md = mc.get(sample.get("sample_id"))
        if md is None:
            return {"iou_bbox": None, "iou_mask": None, "hit": False}
        return regions_iou(regions or [], md)
    return calc


def dual_for(feats_arm, truth, ids, iou_calc):
    sub = {sid: feats_arm[sid] for sid in labeled_ids(ids, truth) if sid in feats_arm}
    rows = X.build_dual_rows(sub, truth)
    if not rows:
        return None
    return dual_metrics(rows, iou_calculator=iou_calc)


def build_feature(arm, sid, sample, tr, md, aux):
    ent = {"record": None, "source_kind": None}
    return ent


def load_all(truth):
    entries = {arm: C.load_arm_entries(arm) for arm in ARMS}
    traces = {}
    missing = {}
    for arm in ARMS:
        missing[arm] = []
        traces[arm] = {}
        for sid in truth:
            ent = entries[arm].get(sid)
            if not ent:
                missing[arm].append(sid)
                continue
            rec = ent["record"]
            tp = ent.get("trace_path")
            tr = {}
            if tp is not None and Path(tp).exists():
                try:
                    tr = json.loads(Path(tp).read_text(encoding="utf-8"))
                except Exception:  # noqa: BLE001
                    tr = {}
            traces[arm][sid] = tr
    return entries, traces, missing


def extract_features(truth, entries):
    aux = X.load_aux_maps()
    mds = X.mask_cache_for_truth(truth)
    out = {arm: {} for arm in ARMS}
    for arm in ARMS:
        for sid, sample in truth.items():
            ent = entries[arm].get(sid)
            if not ent:
                continue
            tr = C.trace_of(ent["record"])
            out[arm][sid] = X.extract_features(arm, sid, ent, tr, sample,
                                              mds.get(sid), aux)
    return out, aux


def _classify_invalid_attempt(mc):
    raw = mc.get("raw_output") or ""
    code = str(mc.get("format_error_code") or "")
    low = raw.lower()
    if mc.get("repetition_detected") or "repetition" in code:
        return "repetition_degenerate"
    if "truncated" in code or (mc.get("generation_stats") or {}).get("truncated"):
        return "truncated_generation"
    if "missing_required_block" in code:
        has_prose = "<reasoning" in low or "<planning" in low
        if not has_prose and "<verdict" in raw:
            return "bare_verdict"
        if not has_prose and "<call_" in raw:
            return "bare_call"
        if mc.get("protocol_mode") == "final":
            return "final_missing_required_block"
        return "other_missing_required_block"
    if "unclosed" in code:
        return "closing_missing"
    if "invalid_json" in code:
        return "invalid_json"
    if "multiple_actions" in code:
        return "multiple_actions"
    return code or "other"


def protocol_cost(feats_arm, entries_arm, traces_arm, ids, truth):
    ids = [sid for sid in ids if sid in feats_arm]
    first_attempt_valid = 0
    first_attempt_invalid = 0
    sessions_with_retry = 0
    retries_total = 0
    invalid_categories = collections.Counter()
    final_invalid = 0
    final_invalid_categories = collections.Counter()
    forced_closing = 0
    extra_final_only_used = 0
    extra_final_only_turns = 0
    attempts_total = 0
    retry_input_tokens = 0
    retry_generated_tokens = 0
    failed_generated_tokens = 0
    input_tokens = 0
    generated_tokens = 0
    for sid in ids:
        rec = (entries_arm.get(sid) or {}).get("record") or {}
        tr = traces_arm.get(sid) or {}
        meta = tr.get("metadata") or {}
        mcs = meta.get("model_calls") or rec.get("model_calls") or []
        attempts_total += len(mcs)
        if mcs:
            if bool(mcs[0].get("valid")):
                first_attempt_valid += 1
            else:
                first_attempt_invalid += 1
        for mc in mcs:
            if not bool(mc.get("valid")):
                cat = _classify_invalid_attempt(mc)
                invalid_categories[cat] += 1
                if mc.get("protocol_mode") == "final":
                    final_invalid += 1
                    final_invalid_categories[cat] += 1
                stats = mc.get("generation_stats") or {}
                failed_generated_tokens += int(stats.get("generated_tokens") or 0)
            if int(mc.get("attempt") or 0) > 0:
                retries_total += 1
                stats = mc.get("input_stats") or {}
                gen = mc.get("generation_stats") or {}
                retry_input_tokens += int(stats.get("input_tokens") or 0)
                retry_generated_tokens += int(gen.get("generated_tokens") or 0)
        fr = int(rec.get("format_retries") or 0)
        if fr > 0:
            sessions_with_retry += 1
        fv = tr.get("final_verdict") or {}
        concl = fv.get("conclusion") or {}
        if concl.get("source") == "closing_turn":
            forced_closing += 1
        ta = fv.get("turn_accounting") or {}
        ef = fv.get("verdict_validation") or {}
        ef = ef.get("extra_final_only") if isinstance(ef, dict) else {}
        if isinstance(ef, dict) and ef.get("used"):
            extra_final_only_used += 1
            extra_final_only_turns += int(ef.get("turn_count") or 0)
        # token totals from features (consistent with extract)
        f = feats_arm[sid]
        input_tokens += int(f.get("input_tokens") or 0)
        generated_tokens += int(f.get("generated_tokens") or 0)
    n = len(ids)
    return {
        "n": n,
        "attempts_total": attempts_total,
        "attempts_mean": r4(attempts_total / n) if n else None,
        "sessions_first_attempt_valid": first_attempt_valid,
        "sessions_first_attempt_invalid": first_attempt_invalid,
        "first_attempt_format_pass_rate": rate(first_attempt_valid, n),
        "sessions_with_format_retry": sessions_with_retry,
        "format_retry_sessions_rate": rate(sessions_with_retry, n),
        "format_retries_total": retries_total,
        "format_retries_mean": r4(retries_total / n) if n else None,
        "invalid_attempt_categories": dict(sorted(invalid_categories.items())),
        "invalid_attempts_total": sum(invalid_categories.values()),
        "final_protocol_invalid_attempts": final_invalid,
        "final_protocol_invalid_categories": dict(sorted(final_invalid_categories.items())),
        "forced_closing_sessions": forced_closing,
        "forced_closing_rate": rate(forced_closing, n),
        "extra_final_only_used_sessions": extra_final_only_used,
        "extra_final_only_turns": extra_final_only_turns,
        "input_tokens_total": input_tokens,
        "input_tokens_mean": r4(input_tokens / n) if n else None,
        "generated_tokens_total": generated_tokens,
        "generated_tokens_mean": r4(generated_tokens / n) if n else None,
        "retry_input_tokens_total": retry_input_tokens,
        "retry_generated_tokens_total": retry_generated_tokens,
        "failed_attempt_generated_tokens": failed_generated_tokens,
        "effective_generated_tokens_excluding_retry": generated_tokens - retry_generated_tokens,
        "truncated_calls": sum(int(feats_arm[sid].get("truncated_calls") or 0)
                               for sid in ids),
        "protocol_violations": sum(int(feats_arm[sid].get("protocol_violations") or 0)
                                   for sid in ids),
        "budget_exhausted_sessions": sum(
            1 for sid in ids if feats_arm[sid].get("budget_exhausted")),
    }


def correctness_state(f, dim="overall"):
    if not f:
        return "missing"
    truth = f.get("truth_overall") if dim == "overall" else f.get("truth_local")
    pred = f.get("formal_overall") if dim == "overall" else f.get("formal_local")
    if not truth:
        return "unlabeled"
    if dim == "local" and f.get("mode") != "deep":
        return "not_applicable"
    if f.get("overall_system_failure") if dim == "overall" else f.get("local_system_failure"):
        return "system_failure"
    if pred == "Uncertain":
        return "uncertain"
    return "correct" if pred == truth else "wrong"


def pair_stats(fa, fb, ids, truth, label_a="A", label_b="B"):
    ids = labeled_ids(ids, truth)
    def state_o(f, sid):
        return correctness_state(f.get(sid), "overall") if f and sid in f else "missing"
    def state_l(f, sid):
        return correctness_state(f.get(sid), "local") if f and sid in f else "missing"
    res = {"pair": f"{label_a}->{label_b}", "n": len(ids)}
    for dim, fn in (("overall", state_o), ("local", state_l)):
        trans = collections.Counter()
        for sid in ids:
            a = fn(fa, sid); b = fn(fb, sid)
            trans[f"{a}->{b}"] += 1
        b_cnt = sum(v for k, v in trans.items() if k.startswith("correct->") and not k.endswith("correct"))
        c_cnt = sum(v for k, v in trans.items() if k.endswith("->correct") and not k.startswith("correct"))
        # McNemar exact on correct vs not-correct among discordant pairs
        n = b_cnt + c_cnt
        if n == 0:
            p = 1.0
        else:
            k = min(b_cnt, c_cnt)
            p = round(min(1.0, 2.0 * sum(math.comb(n, i) for i in range(k + 1)) * (0.5 ** n)), 6)
        acc_a = sum(1 for sid in ids if fn(fa, sid) == "correct")
        acc_b = sum(1 for sid in ids if fn(fb, sid) == "correct")
        res[dim] = {
            "transitions": dict(sorted(trans.items())),
            "correct_a": acc_a, "accuracy_a": rate(acc_a, len(ids)),
            "correct_b": acc_b, "accuracy_b": rate(acc_b, len(ids)),
            "delta_pp": round((acc_b - acc_a) / len(ids) * 100, 2) if ids else None,
            "discordant_a_correct_b_not": b_cnt,
            "discordant_b_correct_a_not": c_cnt,
            "mcnemar_exact_p": p,
        }
        # paired bootstrap CI for accuracy difference
        rng = random.Random(0)
        diffs = []
        if ids:
            for _ in range(2000):
                sample = [rng.choice(ids) for _ in ids]
                ca = sum(1 for sid in sample if fn(fa, sid) == "correct")
                cb = sum(1 for sid in sample if fn(fb, sid) == "correct")
                diffs.append((cb - ca) / len(ids))
            diffs.sort()
            res[dim]["bootstrap_ci95_pp"] = [
                round(diffs[int(0.025 * len(diffs))] * 100, 2),
                round(diffs[int(0.975 * len(diffs))] * 100, 2),
            ]
    return res


def _issue_codes_for(f, tr):
    codes = set(f.get("evidence_defect_kinds") or [])
    codes.update(f.get("objective_categories") or [])
    codes.update(str(x) for x in (f.get("vv_fail_reasons") or []) if x)
    cert = f.get("certainty_check") or {}
    if cert and (cert.get("status") in ("failed", "not_corrected")
                 or cert.get("remaining_issues")):
        codes.add("certainty_invalid")
    fs = f.get("final_status") or {}
    if fs.get("failure_reason"):
        codes.add(str(fs["failure_reason"]))
    return sorted(codes)


def _new_failure_classification(f, tr):
    fs = f.get("final_status") or {}
    codes = set(_issue_codes_for(f, tr))
    cat = str(fs.get("failure_category") or "")
    raw_o = f.get("raw_overall")
    truth_o = f.get("truth_overall")
    raw_correct = bool(truth_o and raw_o == truth_o and raw_o != SYSTEM_FAILURE)
    model_error_codes = {
        "fabricated_value", "unsupported_rule_threshold", "misattributed_value",
        "misattributed_field", "unmeasured_tool_claimed_negative_result",
        "measured_tool_claimed_not_called", "measured_tool_claimed_unmeasured",
        "local_measured_claimed_unmeasured", "primary_evidence_unknown",
        "primary_evidence_source_mismatch", "primary_evidence_unmeasured_expert",
        "primary_evidence_failed_measurement", "region_citation",
        "same_region_citation", "certainty_invalid",
        "available_tools_claimed_exhausted",
    }
    if f.get("budget_exhausted") or str(fs.get("failure_reason") or "").startswith("budget") or cat == "budget_exhausted":
        return "budget_or_forced_closure"
    if str(fs.get("failure_reason") or "").startswith("no_parseable") or cat in ("format_or_unparseable", "runtime_error", "timeout"):
        return "model_output_format_or_runtime"
    if codes & model_error_codes:
        # 客观缺陷码（数值/归属/状态/证据引用等）指向模型输出错误；
        # raw 总标签碰巧正确也不等于报告合规，仍单列 raw_label_correct 供人工复核。
        return "model_output_error"
    if raw_correct:
        return "controller_or_validation_reject_raw_label_correct"
    return "model_output_error_or_other"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--allow-missing", action="store_true")
    args = ap.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    truth = C.load_truth()
    subsets = make_subsets(truth)
    entries, traces, missing = load_all(truth)
    if any(missing.values()) and not args.allow_missing:
        raise SystemExit(f"missing records: { {k: len(v) for k, v in missing.items()} }")
    feats, aux = extract_features(truth, entries)
    iou_calc = iou_factory(truth)
    gdefs = group_defs()
    # ---- validation of new runs -------------------------------------------------
    run_val = {"schema": "full_regression_14199_3_run_validation/1",
               "created_at": now(), "missing": missing, "batches": [],
               "failures": [], "all_ok": True}
    for arm in C.NEW_ARMS:
        for batch in C.ALL_BATCHES:
            d = C.new_arm_dir(arm, batch)
            if not d.exists():
                continue
            samples = C.load_manifest_samples(C.BATCH_MANIFESTS[batch])
            recs = C.load_records_from_dir(d)
            bs = C.jload(d / "batch_status.json", {}) or {}
            val = bs.get("validation") or {}
            item = {"arm": arm, "batch": batch, "records": len(recs),
                    "manifest_n": len(samples), "status": bs.get("status"),
                    "failures": bs.get("failures"), "validation_ok": val.get("ok"),
                    "validation_errors": val.get("errors") or []}
            run_val["batches"].append(item)
            if not (bs.get("status") == "completed" and val.get("ok")
                    and len(recs) == len(samples) and bs.get("failures") == 0):
                run_val["failures"].append(item)
    run_val["all_ok"] = not run_val["failures"] and not any(
        missing.get(a) for a in C.NEW_ARMS)
    if not run_val["all_ok"] and not args.allow_missing:
        raise SystemExit("new run validation failed: " + json.dumps(run_val["failures"][:2], ensure_ascii=False))
    jwrite(OUT / "run_validation_14199_3.json", run_val)

    # ---- overall metrics by subset/arm -----------------------------------------
    summary = {
        "schema": "full_regression_14199_3_summary/1",
        "generated_at": now(),
        "branch": "codex/controller-objective-validation-fix",
        "head": "1f6b7e1daf29b55bd230543ebd3e93abda863dbf",
        "experiment": str(EXP),
        "arms": {arm: C.ARM_META[arm] for arm in ARMS},
        "provenance": {
            arm: {"records": len(entries[arm]), "missing": len(missing.get(arm, [])),
                  "source_kinds": dict(collections.Counter(
                      ent.get("source_kind") for ent in entries[arm].values()))}
            for arm in ARMS},
        "definitions": {
            "formal_effective_denominator": 136,
            "cord_observation_excluded_ids": [s["sample_id"] for s in truth.values()
                                               if not bool(s.get("score_primary"))],
            "raw": "模型提交且标签合法（即使后续校验拒绝也保留 raw 可见）",
            "formal_valid": "仅系统正式接受的裁决可判正确；主动 Uncertain 留在分母作弃权；校验/格式/推理失败留在分母作系统失败",
            "localization": "edited 图分母；缺失/失败贡献 0 IoU 与 0 hit；loc_hit=bbox IoU>=0.1",
        },
        "subsets": {},
        "group_stats": {},
        "dataset_stats": {},
        "domain_stats": {},
        "fast": {},
        "deep": {},
        "paired_statistics": {},
        "cost_protocol": {},
        "controller": {},
    }
    for subname in ("orig60", "cross80_valid76", "merged_valid136", "cross80_all80", "all140"):
        ids = subsets[subname]
        summary["subsets"][subname] = {
            "n_all": len(ids),
            "n_labeled": len(labeled_ids(ids, truth)),
            "arms": {},
        }
        for arm in ARMS:
            dm = dual_for(feats[arm], truth, ids, iou_calc)
            if dm is None:
                continue
            summary["subsets"][subname]["arms"][arm] = dm
    # CORD observation footer
    cord_ids = subsets["cord_observation"]
    summary["cord_observation"] = {}
    for arm in ARMS:
        recs = []
        for sid in cord_ids:
            f = feats[arm].get(sid)
            if f:
                recs.append({
                    "sample_id": sid, "raw_overall": f.get("raw_overall"),
                    "formal_overall": f.get("formal_overall"),
                    "formal_local": f.get("formal_local"),
                    "verdict_accepted": bool((f.get("final_status") or {}).get("verdict_accepted")),
                    "failure_category": (f.get("final_status") or {}).get("failure_category"),
                })
        summary["cord_observation"][arm] = recs
    # ---- group / dataset / content domain stats --------------------------------
    def group_table(name_key, key_fn, target):
        for subname in ("orig60", "cross80_valid76", "merged_valid136"):
            ids = labeled_ids(subsets[subname], truth)
            for arm in ARMS:
                groups = collections.defaultdict(list)
                for sid in ids:
                    f = feats[arm].get(sid)
                    if not f:
                        continue
                    key = key_fn(f, truth[sid])
                    if key is not None:
                        groups[str(key)].append(sid)
                for gkey, gids in sorted(groups.items()):
                    dm = dual_for(feats[arm], truth, gids, iou_calc)
                    if dm is None:
                        continue
                    target.setdefault(gkey, {}).setdefault(subname, {})[arm] = dm
    group_table("group", lambda f, s: None, summary["group_stats"])
    # explicit groups
    for gname, pred in gdefs.items():
        for subname in ("orig60", "cross80_valid76", "merged_valid136"):
            for arm in ARMS:
                gids = [sid for sid in labeled_ids(subsets[subname], truth)
                        if sid in feats[arm] and pred(feats[arm][sid])]
                dm = dual_for(feats[arm], truth, gids, iou_calc)
                if dm is not None:
                    summary["group_stats"].setdefault(gname, {}).setdefault(subname, {})[arm] = dm
    group_table("dataset", lambda f, s: s.get("dataset"), summary["dataset_stats"])
    group_table("domain", lambda f, s: f.get("content_class"), summary["domain_stats"])

    # ---- fast analysis ---------------------------------------------------------
    for arm in FAST_ARMS:
        summary["fast"][arm] = {}
        for subname in ("orig60", "cross80_valid76", "merged_valid136"):
            ids = subsets[subname]
            ids_present = [sid for sid in ids if sid in feats[arm]]
            if not ids_present:
                continue
            sub_feats = {sid: feats[arm][sid] for sid in labeled_ids(ids_present, truth)}
            fastm = X.fast_arm_metrics(sub_feats)
            pc = protocol_cost(feats[arm], entries[arm], traces[arm], ids_present, truth)
            cost = X.cost_arm_metrics({sid: feats[arm][sid] for sid in ids_present})
            adopt = X.adoption_stats_from_feats({sid: feats[arm][sid] for sid in ids_present}, arm)
            summary["fast"][arm][subname] = {
                "fast_metrics": fastm,
                "protocol": pc,
                "cost": cost,
                "adoption": adopt,
            }
        # all140 protocol/cost for completeness
        ids_all = [sid for sid in subsets["all140"] if sid in feats[arm]]
        summary["fast"][arm]["all140"] = {
            "protocol": protocol_cost(feats[arm], entries[arm], traces[arm], ids_all, truth),
            "cost": X.cost_arm_metrics({sid: feats[arm][sid] for sid in ids_all}),
        }
    # ---- deep analysis ---------------------------------------------------------
    for arm in DEEP_ARMS:
        summary["deep"][arm] = {}
        for subname in ("orig60", "cross80_valid76", "merged_valid136"):
            ids = subsets[subname]
            ids_present = [sid for sid in ids if sid in feats[arm]]
            if not ids_present:
                continue
            sub = {sid: feats[arm][sid] for sid in ids_present}
            dm = X.deep_arm_metrics(sub, truth, iou_calc, gdefs)
            pc = protocol_cost(feats[arm], entries[arm], traces[arm], ids_present, truth)
            cost = X.cost_arm_metrics(sub)
            adopt = X.adoption_stats_from_feats(sub, arm)
            # dual same-region fusion stats
            same_region_cands = sum(
                1 for f in sub.values() for c in f.get("candidates", [])
                if c.get("two_local_experts_same_region_support"))
            same_region_adopted = sum(
                1 for f in sub.values() for c in f.get("candidates", [])
                if c.get("two_local_experts_same_region_support")
                and c.get("adopted_as_tampered"))
            dual_local = sum(1 for f in sub.values() if f.get("trufor_called") and f.get("pim_called"))
            local_measured = sum(1 for f in sub.values()
                                 if f.get("trufor_called") or f.get("pim_called"))
            summary["deep"][arm][subname] = {
                "deep_metrics": dm,
                "protocol": pc,
                "cost": cost,
                "adoption": adopt,
                "local_measurement_coverage": {
                    "local_measured_samples_n": local_measured,
                    "local_measured_rate": rate(local_measured, len(sub)),
                },
                "same_region_fusion": {
                    "same_region_candidate_n": same_region_cands,
                    "same_region_candidate_adopted_n": same_region_adopted,
                    "dual_local_expert_samples_n": dual_local,
                    "dual_local_rate": rate(dual_local, len(sub)),
                },
            }
        ids_all = [sid for sid in subsets["all140"] if sid in feats[arm]]
        summary["deep"][arm]["all140"] = {
            "protocol": protocol_cost(feats[arm], entries[arm], traces[arm], ids_all, truth),
            "cost": X.cost_arm_metrics({sid: feats[arm][sid] for sid in ids_all}),
        }
    # ---- paired stats ----------------------------------------------------------
    pairs = [("A0", "A1"), ("A1", "A2"), ("A0", "A2"),
             ("B0", "B1"), ("B1", "B2"), ("B0", "B2")]
    for subname in ("orig60", "cross80_valid76", "merged_valid136"):
        summary["paired_statistics"][subname] = {}
        for a, b in pairs:
            if len(feats[a]) < len(truth) or len(feats[b]) < len(truth):
                continue
            summary["paired_statistics"][subname][f"{a}_vs_{b}"] = pair_stats(
                feats[a], feats[b], subsets[subname], truth, a, b)

    # ---- per-image rows / JSON / paired changes --------------------------------
    def fstate(f, dim):
        if not f:
            return None
        return correctness_state(f, dim)

    per_image = []
    for sid, sample in truth.items():
        row = {
            "sample_id": sid, "task_set": sample.get("task_set"),
            "set_group": sample.get("set_group"), "dataset": sample.get("dataset"),
            "group": sample.get("group"), "content_class": None,
            "base_type": None, "score_primary": bool(sample.get("score_primary")),
            "truth_overall": sample.get("truth_overall"),
            "truth_local": sample.get("truth_local"),
            "image_path": sample.get("path"), "mask_path": sample.get("mask_path"),
        }
        for arm in ARMS:
            f = feats[arm].get(sid)
            if not f:
                row[f"{arm}_available"] = False
                continue
            row[f"{arm}_available"] = True
            if row["content_class"] is None:
                row["content_class"] = f.get("content_class")
                row["base_type"] = f.get("base_type")
            for k, v in {
                "raw_overall": f["raw_overall"], "raw_local": f["raw_local"],
                "formal_overall": f["formal_overall"], "formal_local": f["formal_local"],
                "state_overall": fstate(f, "overall"),
                "state_local": fstate(f, "local") if f["mode"] == "deep" else None,
                "overall_correct": f["overall_correct"],
                "local_correct": f["local_correct"] if f["mode"] == "deep" else None,
                "overall_system_failure": f["overall_system_failure"],
                "local_system_failure": f["local_system_failure"],
                "executed_order": ">".join(f["executed_order"]),
                "expert_calls": f["expert_calls"], "model_turns": f["model_turns"],
                "model_call_attempts": f["model_call_attempts"],
                "format_retries": f["format_retries"],
                "truncated_calls": f["truncated_calls"],
                "input_tokens": f["input_tokens"],
                "generated_tokens": f["generated_tokens"],
                "elapsed_s": f["elapsed_s"],
                "synthesis_status": f["synthesis_status"],
                "verdict_accepted": bool((f["final_status"] or {}).get("verdict_accepted")),
                "failure_category": (f["final_status"] or {}).get("failure_category"),
                "failure_reason": (f["final_status"] or {}).get("failure_reason"),
                "issue_codes": ";".join(_issue_codes_for(f, traces.get(arm, {}).get(sid, {}))),
                "report": f["report"], "reasoning": f["reasoning"],
                "synthesis": f["synthesis"],
            }.items():
                row[f"{arm}_{k}"] = v
        # change flags primary comparisons
        def correct(arm, dim="overall"):
            f = feats.get(arm, {}).get(sid)
            if not f:
                return None
            return f["overall_correct"] if dim == "overall" else f["local_correct"]
        def sysfail(arm):
            f = feats.get(arm, {}).get(sid)
            return bool(f and (f["overall_system_failure"] or (f["mode"] == "deep" and f["local_system_failure"])))
        row["fast_gain_A2_vs_A1"] = bool(correct("A2") and correct("A1") is False)
        row["fast_worse_A2_vs_A1"] = bool(correct("A1") and correct("A2") is False)
        row["fast_gain_A2_vs_A0"] = bool(correct("A2") and correct("A0") is False)
        row["fast_worse_A2_vs_A0"] = bool(correct("A0") and correct("A2") is False)
        row["deep_gain_B2_vs_B0"] = bool((correct("B2") and correct("B0") is False)
                                         or (correct("B2", "local") and correct("B0", "local") is False))
        row["deep_worse_B2_vs_B0"] = bool((correct("B0") and correct("B2") is False)
                                          or (correct("B0", "local") and correct("B2", "local") is False))
        row["deep_gain_B2_vs_B1"] = bool((correct("B2") and correct("B1") is False)
                                         or (correct("B2", "local") and correct("B1", "local") is False))
        row["deep_worse_B2_vs_B1"] = bool((correct("B1") and correct("B2") is False)
                                          or (correct("B1", "local") and correct("B2", "local") is False))
        def new_fp(arm):
            f = feats.get(arm, {}).get(sid)
            return bool(f and row["truth_overall"] == "Real" and f["formal_overall"] == "Fake")
        def old_fp(arm):
            f = feats.get(arm, {}).get(sid)
            return bool(f and row["truth_overall"] == "Real" and f["formal_overall"] == "Fake")
        row["new_real_fp_A2"] = bool(new_fp("A2") and not old_fp("A1"))
        row["new_real_fp_B2"] = bool(new_fp("B2") and not old_fp("B0"))
        row["abstain_any"] = bool(any(
            (feats.get(a, {}).get(sid) or {}).get("formal_overall") == "Uncertain"
            for a in ARMS))
        row["system_failure_any"] = bool(any(sysfail(a) for a in ARMS))
        row["new_system_failure_A2"] = bool(sysfail("A2") and not sysfail("A1"))
        row["new_system_failure_B2"] = bool(sysfail("B2") and not sysfail("B0"))
        row["cord_observation"] = not bool(sample.get("score_primary"))
        per_image.append(row)
    jwrite(OUT / "per_image.json", per_image)
    write_csv(OUT / "per_image.csv", per_image)

    # paired changes CSV
    change_rows = []
    for row in per_image:
        if (row.get("fast_gain_A2_vs_A1") or row.get("fast_worse_A2_vs_A1")
                or row.get("fast_gain_A2_vs_A0") or row.get("fast_worse_A2_vs_A0")
                or row.get("deep_gain_B2_vs_B0") or row.get("deep_worse_B2_vs_B0")
                or row.get("deep_gain_B2_vs_B1") or row.get("deep_worse_B2_vs_B1")
                or row.get("new_real_fp_A2") or row.get("new_real_fp_B2")):
            change_rows.append({k: row.get(k) for k in (
                "sample_id", "task_set", "set_group", "dataset", "content_class",
                "truth_overall", "truth_local", "fast_gain_A2_vs_A1",
                "fast_worse_A2_vs_A1", "fast_gain_A2_vs_A0", "fast_worse_A2_vs_A0",
                "deep_gain_B2_vs_B0", "deep_worse_B2_vs_B0",
                "deep_gain_B2_vs_B1", "deep_worse_B2_vs_B1",
                "new_real_fp_A2", "new_real_fp_B2",
                "A1_raw_overall", "A1_formal_overall", "A2_raw_overall", "A2_formal_overall",
                "A0_formal_overall", "B0_formal_overall", "B0_formal_local",
                "B1_formal_overall", "B1_formal_local",
                "B2_formal_overall", "B2_formal_local")})
    write_csv(OUT / "paired_changes.csv", change_rows)

    # ---- cost/protocol comparison CSV across arms on merged_valid136 & all140 --
    cost_rows = []
    for subname in ("orig60", "cross80_valid76", "merged_valid136", "all140"):
        ids = subsets[subname]
        for arm in ARMS:
            if arm in FAST_ARMS:
                block = summary["fast"].get(arm, {}).get(subname)
                if not block:
                    continue
                pc = block["protocol"]; cost = block.get("cost") or {}
                fm = block.get("fast_metrics") or {}
                cost_rows.append({
                    "subset": subname, "arm": arm, "mode": "fast",
                    "n": len([s for s in ids if s in feats[arm]]),
                    "formal_accuracy": (summary["subsets"][subname]["arms"][arm]
                                        ["system_formally_valid"]["overall_accuracy"]
                                        if subname in ("orig60", "cross80_valid76", "merged_valid136") and arm in summary["subsets"][subname]["arms"]
                                        else None),
                    "raw_accuracy": (summary["subsets"][subname]["arms"][arm]
                                     ["raw_model_verdict"]["overall_accuracy"]
                                     if subname in ("orig60", "cross80_valid76", "merged_valid136") and arm in summary["subsets"][subname]["arms"]
                                     else None),
                    **{k: pc.get(k) for k in (
                        "attempts_total", "sessions_first_attempt_invalid",
                        "first_attempt_format_pass_rate", "format_retries_total",
                        "format_retry_sessions_rate", "forced_closing_sessions",
                        "final_protocol_invalid_attempts", "input_tokens_mean",
                        "generated_tokens_mean", "retry_input_tokens_total",
                        "retry_generated_tokens_total", "failed_attempt_generated_tokens")},
                    **{k: cost.get(k) for k in (
                        "expert_calls_mean", "model_turns_mean", "elapsed_s_mean",
                        "elapsed_s_median", "elapsed_s_p90", "pim_called_n",
                        "synthesis_completed_n", "synthesis_completed_rate")},
                    **{k: fm.get(k) for k in (
                        "calls_probe", "calls_trufor", "calls_pim",
                        "calls_total", "single_expert", "single_expert_correct",
                        "high_probe_direct", "high_probe_direct_correct",
                        "low_probe_continue_local", "trufor_called",
                        "trufor_score_high", "trufor_high_direct_correct")},
                    "truncated_calls_total": cost.get("truncated_calls_total"),
                    "validation_failures": (summary["subsets"][subname]["arms"][arm]
                                            ["system_formally_valid"]["overall_system_failure"]
                                            if subname in ("orig60", "cross80_valid76", "merged_valid136") and arm in summary["subsets"][subname]["arms"] else None),
                })
            else:
                block = summary["deep"].get(arm, {}).get(subname)
                if not block:
                    continue
                pc = block["protocol"]; cost = block.get("cost") or {}
                dm = block.get("deep_metrics") or {}
                valid = (dm.get("valid") or {})
                cost_rows.append({
                    "subset": subname, "arm": arm, "mode": "deep",
                    "n": len([s for s in ids if s in feats[arm]]),
                    "formal_accuracy": valid.get("overall_accuracy"),
                    "raw_accuracy": (dm.get("raw") or {}).get("overall_accuracy"),
                    **{k: pc.get(k) for k in (
                        "attempts_total", "sessions_first_attempt_invalid",
                        "first_attempt_format_pass_rate", "format_retries_total",
                        "format_retry_sessions_rate", "forced_closing_sessions",
                        "final_protocol_invalid_attempts", "input_tokens_mean",
                        "generated_tokens_mean", "retry_input_tokens_total",
                        "retry_generated_tokens_total", "failed_attempt_generated_tokens")},
                    **{k: cost.get(k) for k in (
                        "expert_calls_mean", "model_turns_mean", "elapsed_s_mean",
                        "elapsed_s_median", "elapsed_s_p90", "pim_called_n",
                        "synthesis_completed_n", "synthesis_completed_rate")},
                    "truncated_calls_total": cost.get("truncated_calls_total"),
                    "validation_failures": valid.get("overall_system_failure"),
                })
    write_csv(OUT / "cost_comparison.csv", cost_rows)

    # ---- adoption / PIM / synthesis summary CSVs -------------------------------
    adoption_rows, pim_rows, synth_rows = [], [], []
    for subname in ("orig60", "cross80_valid76", "merged_valid136", "all140"):
        for arm in DEEP_ARMS:
            block = summary["deep"].get(arm, {}).get(subname)
            if not block:
                continue
            dm = block.get("deep_metrics") or {}
            ad = block.get("adoption") or {}
            adoption_rows.append({"subset": subname, "arm": arm, **ad})
            pim = dm.get("pim_arm") or {}
            inv = dm.get("investigation") or {}
            pim_rows.append({
                "subset": subname, "arm": arm,
                **{k: pim.get(k) for k in (
                    "called_n", "called_rate", "roles", "trigger_counts",
                    "has_own_response_n", "no_own_response_n", "own_gt_hit_n",
                    "new_correct_candidate_n", "same_region_n", "diff_or_conflict_n",
                    "valid_negative_n", "no_clear_suspicion_n",
                    "after_sufficient_trufor_n", "call_after_first_verdict_n",
                    "no_change_after_pim_n")},
                **{k: inv.get(k) for k in (
                    "pim_first_calls_n", "pim_review_calls_n",
                    "dual_local_experts_n", "dual_local_experts_rate",
                    "trufor_called_n", "pim_called_n")},
                "same_region_candidate_n": (block.get("same_region_fusion") or {}).get("same_region_candidate_n"),
                "same_region_candidate_adopted_n": (block.get("same_region_fusion") or {}).get("same_region_candidate_adopted_n"),
                "local_measured_samples_n": (block.get("local_measurement_coverage") or {}).get("local_measured_samples_n"),
                "local_measured_rate": (block.get("local_measurement_coverage") or {}).get("local_measured_rate"),
            })
            rep = dm.get("report_quality") or {}
            synth_rows.append({
                "subset": subname, "arm": arm, "n": (dm.get("valid") or {}).get("n"),
                **{k: rep.get(k) for k in (
                    "synthesis_completed_n", "synthesis_completed_rate",
                    "synthesis_status_counts", "fact_reference_error_samples_n",
                    "evidence_defect_kind_counts", "same_region_defect_samples_n",
                    "measured_claimed_unmeasured_samples_n", "uncalled_cited_samples_n",
                    "available_claimed_unavailable_heuristic_n",
                    "report_issue_samples_n", "jargon_leak_heuristic_samples_n")},
            })
    write_csv(OUT / "adoption_summary.csv", adoption_rows)
    write_csv(OUT / "pim_review_summary.csv", pim_rows)
    write_csv(OUT / "synthesis_consistency.csv", synth_rows)

    # ---- group/dataset/domain flat CSV -----------------------------------------
    for gname, target, fname in (
            ("group", summary["group_stats"], "group_summary.csv"),
            ("dataset", summary["dataset_stats"], "dataset_summary.csv"),
            ("domain", summary["domain_stats"], "domain_summary.csv")):
        rows = []
        for gkey, by_sub in target.items():
            for subname, by_arm in by_sub.items():
                for arm, dm in by_arm.items():
                    valid = dm["system_formally_valid"]; raw = dm["raw_model_verdict"]
                    rows.append({
                        "grouping": gname, "group": gkey, "subset": subname,
                        "arm": arm, "n": valid.get("n"),
                        "formal_overall_correct": valid.get("overall_correct"),
                        "formal_overall_accuracy": valid.get("overall_accuracy"),
                        "formal_overall_abstain": valid.get("overall_abstain"),
                        "formal_overall_system_failure": valid.get("overall_system_failure"),
                        "raw_overall_correct": raw.get("overall_correct"),
                        "raw_overall_accuracy": raw.get("overall_accuracy"),
                        "formal_local_correct": valid.get("local_correct"),
                        "formal_local_accuracy": valid.get("local_accuracy"),
                        "formal_local_precision": valid.get("local_precision"),
                        "formal_local_recall": valid.get("local_recall"),
                        "formal_local_f1": valid.get("local_f1"),
                        "formal_local_fp": valid.get("local_fp"),
                        "formal_local_uncertain": valid.get("local_uncertain"),
                        "formal_local_system_failure": valid.get("local_system_failure"),
                        "both_correct": valid.get("both_correct"),
                    })
        write_csv(OUT / fname, rows)

    # ---- controller engineering analysis ---------------------------------------
    eng = {"failure17": [], "certainty_6": [], "uncalled_pim_22": [],
           "new_system_failures": [], "corrections": {}, "new_issue_counts": {},
           "final_protocol_new_failures": [], "silent_report_rewrite": []}
    audit17 = C.jload(AUDIT / "failure17_summary.json", {}) or {}
    for case in audit17.get("cases", []):
        orig_arm = case.get("arm")
        new_arm = "A2" if str(orig_arm).startswith("A") else "B2"
        sid = case.get("sample_id")
        f = feats[new_arm].get(sid) or {}
        tr = traces[new_arm].get(sid) or {}
        new_codes = _issue_codes_for(f, tr) if f else []
        orig_codes = sorted(set(case.get("failure_codes") or []))
        overlap = sorted(set(orig_codes) & set(new_codes))
        accepted = bool((f.get("final_status") or {}).get("verdict_accepted"))
        raw_correct = bool(f.get("truth_overall") and f.get("raw_overall") == f.get("truth_overall"))
        formal_correct = bool(f.get("overall_correct"))
        pred_o = f.get("formal_overall")
        if accepted:
            if pred_o == "Uncertain":
                classification = "accepted_abstain"
            elif overlap:
                classification = ("successfully_corrected" if formal_correct
                                  else "corrected_but_wrong_label")
            elif formal_correct:
                classification = ("original_error_not_recurred" if not new_codes
                                  else "original_error_not_recurred_new_issue_detected")
            else:
                classification = "accepted_wrong_label"
        elif overlap:
            classification = "still_failed_same_issue"
        else:
            classification = "still_failed_new_or_other_issue"
        fs = f.get("final_status") or {}
        eng["failure17"].append({
            "failure_id": case.get("failure_id"), "orig_arm": orig_arm,
            "matched_new_arm": new_arm, "sample_id": sid,
            "truth_overall": (case.get("truth") or {}).get("overall"),
            "truth_local": (case.get("truth") or {}).get("local"),
            "original_primary_name": case.get("primary_name"),
            "original_primary_category": case.get("primary_category"),
            "original_failure_codes": ";".join(orig_codes),
            "original_flags": case.get("flags"),
            "new_raw_overall": f.get("raw_overall"),
            "new_formal_overall": f.get("formal_overall"),
            "new_formal_local": f.get("formal_local"),
            "new_raw_correct_overall": raw_correct,
            "new_formal_correct_overall": formal_correct,
            "new_accepted": accepted,
            "new_failure_category": fs.get("failure_category"),
            "new_failure_reason": fs.get("failure_reason"),
            "new_validation_status": fs.get("validation_status"),
            "new_correction_attempted": bool(fs.get("correction_attempted")),
            "new_correction_adopted": bool(fs.get("correction_adopted")),
            "new_vv_status": f.get("vv_status"),
            "new_evidence_check_status": f.get("evidence_check_status"),
            "new_issue_codes_all_detected": ";".join(new_codes),
            "new_issue_codes": ";".join(new_codes),
            "original_code_recurred": bool(overlap),
            "overlap_original_codes": ";".join(overlap),
            "classification": classification,
            "new_verdict_validation": (tr.get("final_verdict") or {}).get("verdict_validation"),
            "new_evidence_defects": f.get("evidence_defects"),
            "new_objective_categories": f.get("objective_categories"),
            "new_certainty_check": f.get("certainty_check"),
        })
    write_csv(OUT / "failure17_14199_3.csv", eng["failure17"])
    # 6 certainty historical cases
    cert_hist_path = AUDIT_2C / "certainty_review.csv"
    if cert_hist_path.exists():
        for row in csv.DictReader(open(cert_hist_path, encoding="utf-8")):
            orig_arm = row.get("arm"); new_arm = "A2" if orig_arm.startswith("A") else "B2"
            sid = row.get("sample_id")
            f = feats[new_arm].get(sid) or {}
            tr = traces[new_arm].get(sid) or {}
            cert = f.get("certainty_check") or {}
            eng["certainty_6"].append({
                "orig_arm": orig_arm, "matched_new_arm": new_arm, "sample_id": sid,
                "original_certainty_status": row.get("original_certainty_check_status"),
                "original_issues": row.get("original_remaining_issues"),
                "new_raw_overall": f.get("raw_overall"),
                "new_formal_overall": f.get("formal_overall"),
                "new_accepted": bool((f.get("final_status") or {}).get("verdict_accepted")),
                "new_certainty_check": cert,
                "new_issue_codes": ";".join(_issue_codes_for(f, tr)) if f else "",
                "new_certainty_model_certainty": f.get("formal_overall") if f else None,
                "status": ("recognized_or_corrected" if cert and (
                    cert.get("status") == "pass_after_correction"
                    or cert.get("remaining_issues") == []) else
                    "certainty_issue_present_or_not_corrected" if cert.get("remaining_issues") else "no_certainty_issue"),
            })
    write_csv(OUT / "certainty_review_14199_3.csv", eng["certainty_6"])
    # 16 uncalled-PIM negative historical pass->fail + 6 certainty (all 22)
    hist22_path = AUDIT_2C / "replay560_per_session.csv"
    if hist22_path.exists():
        for row in csv.DictReader(open(hist22_path, encoding="utf-8")):
            if row.get("change_category") != "pass->fail":
                continue
            orig_arm = row.get("arm"); new_arm = "A2" if orig_arm.startswith("A") else "B2"
            sid = row.get("sample_id")
            f = feats[new_arm].get(sid) or {}
            tr = traces[new_arm].get(sid) or {}
            codes = _issue_codes_for(f, tr) if f else []
            eng["uncalled_pim_22"].append({
                "orig_arm": orig_arm, "matched_new_arm": new_arm, "sample_id": sid,
                "historical_new_defect_codes": row.get("new_defect_codes"),
                "new_raw_overall": f.get("raw_overall"),
                "new_formal_overall": f.get("formal_overall"),
                "new_accepted": bool((f.get("final_status") or {}).get("verdict_accepted")),
                "new_issue_codes": ";".join(codes),
                "same_issue_present": bool(
                    set(str(row.get("new_defect_codes") or "").split(";")) & set(codes)),
            })
    write_csv(OUT / "uncalled_pim_review_14199_3.csv", eng["uncalled_pim_22"])
    # new issue counts across new arms
    issue_counter = collections.Counter()
    issue_samples = collections.defaultdict(list)
    for arm in C.NEW_ARMS:
        for sid, f in feats[arm].items():
            for code in _issue_codes_for(f, traces[arm].get(sid, {})):
                issue_counter[code] += 1
                issue_samples[code].append(f"{arm}:{sid}")
    eng["new_issue_counts"] = dict(sorted(issue_counter.items()))
    eng["new_issue_counts_scope"] = "all detected issue events including intermediate/corrected turns"
    # Manual review of every new system failure (facts verified from trace tokens/output).
    manual_nsf = {
        ("A2", "eb_gen_016_letter_style_real__edited"): (
            "model_output_error",
            "模型声称无可用工具补测局部编辑，但 trufor/pim 均可调用且未调用；纠正后重复；raw Uncertain 与真值 Fake 不符；非控制器误拒、非预算耗尽。",
        ),
        ("A2", "70706d647efa67fa45d8"): (
            "controller_false_reject",
            "模型引用 AUROC 0.986 实际已在本会话证据 token 的 measured_performance.auroc 中投递；客观校验字段白名单未识别该元数据字段而误报 fabricated_value，纠正后模型重复正确原句仍被拒；raw Fake 正确；非模型虚构、无预算耗尽。",
        ),
        ("A2", "784c2b3d6420bf6a386a"): (
            "controller_false_reject",
            "report 句“整图AI生成概率低（0.055）且局部TruFor无强异常响应”中 0.055 来自 probe raw_metric=0.05526（正确四舍五入），与同句后半 TruFor 分句并列；校验把本句判成 0.055 归属 TruFor 的 misattributed_value，属跨专家同句归属误读；raw Real 本身错误，但拒绝理由为控制器误读。",
        ),
        ("B2", "mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95"): (
            "model_output_error",
            "已调用 trufor 并在 reasoning/正文保留“尚未进行局部编辑检测”字句；纠正后仍保留该真实状态矛盾；raw Fake 正确；非控制器误拒、非预算耗尽。",
        ),
        ("B2", "b2ca746917ec74921c37"): (
            "model_output_error_with_budget_exhausted",
            "已调用 trufor，但 report/reasoning 仍称“局部未测量/尚未测量局部编辑”；常规与额外 final-only 重写均重复同一错误输出；budget_exhausted=True；错误内容为模型事实矛盾，预算耗尽使纠错机会用尽。",
        ),
        ("B2", "81500121f77e9da1c737"): (
            "model_output_error_with_budget_exhausted_borderline",
            "suspicious_regions[0] bbox 对应仅 TruFor 的 c1，却在 evidence 列入 PIM 的 E-id 并混述 PIM c4（虽文字说明 PIM 不足以独立支持）；控制器按 per-source 归属判 structured_region_citation/evidence_candidate_mismatch；extra final-only 未改写该字段，budget_exhausted=True；属模型证据字段归属错误与预算耗尽，规则/措辞边界建议记录复核。",
        ),
    }
    # new system failures
    for arm in C.NEW_ARMS:
        for sid, f in feats[arm].items():
            fs = f.get("final_status") or {}
            if fs.get("verdict_accepted"):
                continue
            tr = traces[arm].get(sid) or {}
            manual_cat, manual_reason = manual_nsf.get((arm, sid), ("unreviewed", ""))
            eng["new_system_failures"].append({
                "arm": arm, "sample_id": sid,
                "task_set": f.get("task_set"), "dataset": f.get("dataset"),
                "content_class": f.get("content_class"),
                "truth_overall": f.get("truth_overall"),
                "truth_local": f.get("truth_local"),
                "raw_overall": f.get("raw_overall"),
                "raw_local": f.get("raw_local"),
                "raw_label_correct": bool(
                    f.get("truth_overall") and f.get("raw_overall") == f.get("truth_overall")
                    and f.get("raw_overall") != SYSTEM_FAILURE),
                "formal_overall": f.get("formal_overall"),
                "formal_local": f.get("formal_local"),
                "model_submitted": fs.get("model_submitted"),
                "model_verdict_legal": fs.get("model_verdict_legal"),
                "failure_category": fs.get("failure_category"),
                "failure_reason": fs.get("failure_reason"),
                "validation_status": fs.get("validation_status"),
                "correction_attempted": fs.get("correction_attempted"),
                "correction_adopted": fs.get("correction_adopted"),
                "budget_exhausted": fs.get("budget_exhausted"),
                "synthesis_status": fs.get("synthesis_status"),
                "report_generation_failed": fs.get("report_generation_failed"),
                "issue_codes": ";".join(_issue_codes_for(f, tr)),
                "evidence_defect_kinds": ";".join(f.get("evidence_defect_kinds") or []),
                "vv_fail_reasons": ";".join(str(x) for x in (f.get("vv_fail_reasons") or [])),
                "extra_final_only_used": f.get("extra_final_only_used"),
                "turns": f.get("model_turns"),
                "expert_calls": f.get("expert_calls"),
                "preliminary_classification": _new_failure_classification(f, tr),
                "manual_root_cause": manual_cat,
                "manual_reason": manual_reason,
            })
    write_csv(OUT / "new_system_failures.csv", eng["new_system_failures"])
    eng["new_root_cause_counts"] = dict(sorted(collections.Counter(
        r["manual_root_cause"] for r in eng["new_system_failures"]).items()))
    eng["new_unresolved_issue_counts"] = dict(sorted(collections.Counter(
        code for arm in C.NEW_ARMS for sid, f in feats[arm].items()
        if not (f.get("final_status") or {}).get("verdict_accepted")
        for code in _issue_codes_for(f, traces[arm].get(sid, {}))).items()))
    # correction / silent rewrite audit per arm/subset
    for arm in ARMS:
        stats = collections.Counter()
        for sid, f in feats[arm].items():
            tr = traces[arm].get(sid) or {}
            fv = tr.get("final_verdict") or {}
            fs = fv.get("final_status") or f.get("final_status") or {}
            vv = fv.get("verdict_validation") or {}
            checks = vv.get("checks") if isinstance(vv, dict) else []
            checks = checks if isinstance(checks, list) else []
            corr_statuses = collections.Counter(str(c.get("status")) for c in checks if isinstance(c, dict))
            stats["sessions"] += 1
            stats["validation_failed"] += int(not fs.get("verdict_accepted", True)
                                              and bool(fs.get("validation_failed")))
            stats["correction_attempted"] += int(bool(fs.get("correction_attempted")))
            stats["correction_adopted"] += int(bool(fs.get("correction_adopted")))
            stats["extra_final_only_used"] += int(bool(f.get("extra_final_only_used")))
            for k, v in corr_statuses.items():
                stats[f"vv_check_{k}"] += v
            stats["repeated_correction_sessions"] += int(
                sum(1 for c in checks if isinstance(c, dict) and c.get("status") == "correcting") > 1)
            corr_checks = sum(1 for c in checks if isinstance(c, dict)
                              and c.get("status") == "correcting")
            unified_attempt = (bool(fs.get("correction_attempted"))
                               or vv.get("status") == "pass_after_correction"
                               or corr_checks > 0)
            unified_adopted = (bool(fs.get("correction_adopted"))
                               or vv.get("status") == "pass_after_correction")
            validation_failed = not bool(fs.get("verdict_accepted", True)) and bool(
                fs.get("validation_failed"))
            stats["correction_attempt_sessions_unified"] += int(unified_attempt)
            stats["correction_adopted_sessions_unified"] += int(unified_adopted)
            stats["validation_failed_sessions_unified"] += int(validation_failed)
            stats["failed_after_correction_attempt"] += int(validation_failed and unified_attempt)
            stats["vv_pass_after_correction_sessions"] += int(
                vv.get("status") == "pass_after_correction")
            stats["final_status_pass_after_correction_sessions"] += int(
                fs.get("validation_status") == "pass_after_correction")
            stats["multi_stage_correction_sessions"] += int(
                corr_checks > 0 and bool(f.get("extra_final_only_used")))
            cov = f.get("coverage_check") or {}
            if cov.get("status"):
                stats[f"coverage_{cov.get('status')}"] += 1
            cert = f.get("certainty_check") or {}
            if cert.get("status"):
                stats[f"certainty_{cert.get('status')}"] += 1
            rc = f.get("report_check") or {}
            if rc.get("verbatim_preserved") is False:
                stats["report_verbatim_not_preserved"] += 1
            if rc.get("fallback_generated"):
                stats["report_fallback_generated"] += 1
            if rc.get("auto_prefix_applied"):
                stats["report_auto_prefix"] += 1
            if f.get("report_issue"):
                stats["report_issue"] += 1
            if isinstance(vv.get("local_downgrade_audit"), dict):
                stats["local_downgrade_audit_present"] += 1
            if vv.get("local_downgrade"):
                stats["local_downgrade_present"] += 1
            extra_vv = vv.get("extra_final_only") if isinstance(vv.get("extra_final_only"), dict) else {}
            if extra_vv.get("corrected_calls_requested"):
                stats["extra_final_only_corrected_calls_requested_sessions"] += 1
            if extra_vv.get("corrected_calls_executed"):
                stats["extra_final_only_corrected_calls_executed"] += 1
            if vv.get("original_verdict") is not None and vv.get("final_verdict") != vv.get("original_verdict"):
                stats["verdict_validation_changed_label"] += 1
            if vv.get("original_local") is not None and vv.get("final_local") != vv.get("original_local"):
                stats["verdict_validation_changed_local"] += 1
            if vv.get("status") == "pass_after_correction":
                stats["verdict_validation_pass_after_correction"] += 1
            if vv.get("status") == "failed":
                stats["verdict_validation_failed"] += 1
            stats["synthesis_completed"] += int(f.get("synthesis_status") == "completed")
            if f.get("synthesis_status") not in (None, "completed", "not_run", "skipped_invalid_verdict"):
                stats["synthesis_failed_or_other"] += 1
            if f.get("fact_reference_error"):
                stats["fact_reference_error"] += 1
            if f.get("measured_claimed_unmeasured"):
                stats["measured_claimed_unmeasured"] += 1
            if f.get("uncalled_cited"):
                stats["uncalled_cited"] += 1
            if f.get("same_region_defects"):
                stats["same_region_defect"] += 1
            if f.get("jargon_leak_heuristic"):
                stats["jargon_leak_heuristic"] += 1
        eng["corrections"][arm] = dict(sorted(stats.items()))
    # final protocol new failures detail from protocol_cost categories
    for arm in C.NEW_ARMS:
        for sid in truth:
            tr = traces[arm].get(sid) or {}
            rec = (entries[arm].get(sid) or {}).get("record") or {}
            mcs = ((tr.get("metadata") or {}).get("model_calls") or rec.get("model_calls") or [])
            bad_final = [mc for mc in mcs if mc.get("protocol_mode") == "final" and not bool(mc.get("valid"))]
            if bad_final:
                eng["final_protocol_new_failures"].append({
                    "arm": arm, "sample_id": sid,
                    "attempts": [{"turn": mc.get("turn"), "attempt": mc.get("attempt"),
                                   "error": mc.get("format_error") or mc.get("format_error_code"),
                                   "category": _classify_invalid_attempt(mc),
                                   "raw_sha16": C.sha256_text(mc.get("raw_output") or "")[:16]}
                                  for mc in bad_final],
                })
    # silent report/verdict mutation check beyond report_check
    for arm in ARMS:
        for sid, f in feats[arm].items():
            tr = traces[arm].get(sid) or {}
            fv = tr.get("final_verdict") or {}
            rc = f.get("report_check") or {}
            if rc.get("source") not in (None, "model") or rc.get("fallback_generated"):
                eng["silent_report_rewrite"].append({
                    "arm": arm, "sample_id": sid, "report_check": rc})
    eng["final_protocol_new_failures_count"] = len(eng["final_protocol_new_failures"])
    eng["new_system_failure_count"] = len(eng["new_system_failures"])
    eng["new_system_failure_classifications"] = dict(collections.Counter(
        r["preliminary_classification"] for r in eng["new_system_failures"]))
    eng["failure17_classifications"] = dict(collections.Counter(
        r["classification"] for r in eng["failure17"]))
    summary["controller"] = eng
    jwrite(OUT / "controller_engineering_14199_3.json", eng)

    # ---- prompt/cost notes + batch runtime -------------------------------------
    runtime_notes = {
        "prompt_hash_relation": C.jload(EXP / "configs/runtime_equivalence_14199_3.json", {}).get("prompt_relation"),
        "historical_reuse": "A0/A1/B0/B1 records/traces reused read-only from §14.198; only A2/B2 newly executed",
        "timing_caveat": ("wall/elapsed mix reused historical batches and new runs; concurrency/cache differ by mode; "
                          "do not treat cross-version elapsed deltas as strict same-environment speed"),
        "new_batch_runtime": {},
    }
    for arm in C.NEW_ARMS:
        rows = []
        for batch in C.ALL_BATCHES:
            d = C.new_arm_dir(arm, batch)
            bs = C.jload(d / "batch_status.json", {})
            meta = C.jload(d / "run_meta.json", {})
            if bs:
                gs = meta.get("gpu_summary") or {}
                rows.append({
                    "batch": batch, "n": bs.get("n"), "records": bs.get("records"),
                    "status": bs.get("status"), "wall_s": bs.get("wall_s"),
                    "rc": bs.get("rc"), "failures": bs.get("failures"),
                    "gpu_mem_max_mb": gs.get("mem_used_mb_max"),
                    "gpu_util_mean": gs.get("gpu_util_mean"),
                    "prefix_hit_rate": (meta.get("server_metrics_wall") or {}).get(
                        "vllm:prefix_cache_hits_total"),
                })
        runtime_notes["new_batch_runtime"][arm] = rows
    summary["cost_protocol"] = {
        "runtime_notes": runtime_notes,
        "note": "token/char prompt comparison from §14.199.2c cost_analysis.json; historical retry baseline from §14.198",
    }
    # engineering issue map for workbench / human review
    eng_rows = []
    for i, r in enumerate(eng["failure17"], 1):
        if r["classification"] in ("still_failed_same_issue", "still_failed_new_or_other_issue",
                                   "accepted_but_model_error_present"):
            eng_rows.append({
                "issue_id": f"F17-{i:02d}", "sample_ids": r["sample_id"],
                "description": f"{r['failure_id']} {r['classification']} issues={r['new_issue_codes']}",
            })
    for i, r in enumerate(eng["new_system_failures"], 1):
        eng_rows.append({
            "issue_id": f"NSF-{i:02d}", "sample_ids": r["sample_id"],
            "description": f"{r['arm']} new system failure: {r['manual_root_cause']} "
                           f"(prelim={r['preliminary_classification']}) codes={r['issue_codes']} "
                           f"reason={r['failure_reason']}",
        })
    write_csv(OUT / "engineering_issues.csv", eng_rows)
    jwrite(OUT / "case_features.json", {"schema": "case_features_14199_3/1", "arms": feats})
    jwrite(OUT / "summary.json", summary)
    # per subset summaries for easier reading
    for subname in ("orig60", "cross80_valid76", "merged_valid136", "all140"):
        jwrite(OUT / f"summary_{subname}.json", {
            "schema": "full_regression_14199_3_subset_summary/1",
            "generated_at": now(), "subset": subname,
            "n": len(subsets[subname]),
            "n_labeled": len(labeled_ids(subsets[subname], truth)),
            "metrics": summary["subsets"][subname],
        })
    print(json.dumps({
        "outputs_dir": str(OUT),
        "missing": {k: len(v) for k, v in missing.items()},
        "run_validation_ok": run_val["all_ok"],
        "subset_metrics": {
            sub: {arm: {"formal_acc": summary["subsets"][sub]["arms"][arm]["system_formally_valid"]["overall_accuracy"],
                        "raw_acc": summary["subsets"][sub]["arms"][arm]["raw_model_verdict"]["overall_accuracy"],
                        "formal_local_acc": summary["subsets"][sub]["arms"][arm]["system_formally_valid"]["local_accuracy"],
                        "formal_local_f1": summary["subsets"][sub]["arms"][arm]["system_formally_valid"]["local_f1"]}
                  for arm in summary["subsets"][sub]["arms"]}
            for sub in ("orig60", "cross80_valid76", "merged_valid136")},
        "new_failures": eng["new_system_failure_count"],
        "f17": eng["failure17_classifications"],
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
