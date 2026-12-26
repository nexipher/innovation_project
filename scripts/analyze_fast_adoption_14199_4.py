#!/usr/bin/env python3
"""§14.199.4 full 140 fast regression analysis: A0/A1/A2/A3 comparison."""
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
OLD_EXP = ROOT / "sft_data/full_regression_14199_3_20261225"
EXP = ROOT / "sft_data/fast_evidence_adoption_14199_4_20261225"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(MAIN / "scripts"))

import full_regression_14199_3_common as C  # noqa: E402
import full_regression_14199_3_extract as X  # noqa: E402
from eval200_14142_common import mask_data, regions_iou  # noqa: E402
from utils.eval_metrics import SYSTEM_FAILURE, dual_metrics, project_prediction  # noqa: E402

OUT = EXP / "analysis"
ARMS = ("A0", "A1", "A2", "A3")
BATCHES = list(C.ALL_BATCHES)
FOCUS_IDS = [
    "70706d647efa67fa45d8", "784c2b3d6420bf6a386a",
    "c1fb228d0fc3038065ef", "d079f9cff5713a4fd680",
    "9160511fbf1d8b879e2e", "f71fdad79074fe38c525",
    "46335ce8308880218dd4", "3c8f31eb3b9336ae10e0",
    "26d2a7d1e34b48afe9fc",
]


def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def r4(v):
    return round(v, 4) if isinstance(v, (int, float)) else None


def rate(a, b):
    return round(a / b, 4) if b else None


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


def load_truth():
    payload = json.loads((EXP / "manifests/samples_140.json").read_text(encoding="utf-8"))
    return {s["sample_id"]: s for s in payload["samples"]}


def load_entries(truth):
    out = {}
    for arm in ARMS:
        out[arm] = {}
        if arm == "A3":
            for batch in BATCHES:
                d = EXP / "fast/A3" / batch
                if not d.exists():
                    continue
                for sid, rec in C.load_records_from_dir(d).items():
                    if sid in truth:
                        out[arm][sid] = {
                            "record": rec, "trace_path": C.resolve_trace_path(rec),
                            "source_dir": str(d), "source_kind": "new",
                            "source_label": f"§14.199.4 A3 {batch}"}
        elif arm == "A2":
            for batch in BATCHES:
                d = OLD_EXP / "fast/A2" / batch
                if not d.exists():
                    continue
                for sid, rec in C.load_records_from_dir(d).items():
                    if sid in truth:
                        out[arm][sid] = {
                            "record": rec, "trace_path": C.resolve_trace_path(rec),
                            "source_dir": str(d), "source_kind": "reused",
                            "source_label": f"§14.199.3 A2 {batch}"}
        else:
            out[arm] = C.load_arm_entries(arm, samples_filter=set(truth))
    return out


def make_subsets(truth):
    ids = list(truth)
    def sel(pred): return [sid for sid in ids if pred(truth[sid])]
    return {
        "orig60": sel(lambda s: s.get("task_set") == "orig60"),
        "cross80_valid76": sel(lambda s: s.get("task_set") == "cross80" and bool(s.get("score_primary"))),
        "cross80_all80": sel(lambda s: s.get("task_set") == "cross80"),
        "merged_valid136": sel(lambda s: bool(s.get("score_primary"))),
        "all140": ids,
        "cord_observation": sel(lambda s: not bool(s.get("score_primary"))),
    }


def group_defs():
    real_bt = ("real_photo", "real_photo_edited")
    gen_bt = ("generated_whole_image", "generated_whole_image_edited")
    return {
        "real_unedited": lambda f: f["truth_overall"] == "Real" and f["truth_local"] == "Not tampered",
        "real_base_edited": lambda f: f["truth_local"] == "Tampered" and f.get("base_type") in real_bt,
        "generated_unedited": lambda f: f["truth_overall"] == "Fake" and f["truth_local"] == "Not tampered",
        "generated_base_edited": lambda f: f["truth_local"] == "Tampered" and f.get("base_type") in gen_bt,
        "base_unknown_edited": lambda f: f["truth_local"] == "Tampered" and f.get("base_type") not in real_bt + gen_bt,
        "content_natural": lambda f: f.get("content_class") == "natural",
        "content_face": lambda f: f.get("content_class") == "face",
        "content_document": lambda f: f.get("content_class") == "document",
    }


def correctness_state(f, dim="overall"):
    if not f:
        return "missing"
    truth = f.get("truth_overall") if dim == "overall" else f.get("truth_local")
    pred = f.get("formal_overall") if dim == "overall" else f.get("formal_local")
    if not truth:
        return "unlabeled"
    if f.get("overall_system_failure") if dim == "overall" else f.get("local_system_failure"):
        return "system_failure"
    if pred == "Uncertain":
        return "uncertain"
    return "correct" if pred == truth else "wrong"


def pair_stats(fa, fb, ids, truth, label_a="A", label_b="B"):
    ids = [sid for sid in ids if sid in truth and truth[sid].get("truth_overall")
           and truth[sid].get("truth_local")]
    res = {"pair": f"{label_a}->{label_b}", "n": len(ids)}
    fn_a = lambda sid: correctness_state(fa.get(sid), "overall") if sid in fa else "missing"
    fn_b = lambda sid: correctness_state(fb.get(sid), "overall") if sid in fb else "missing"
    trans = collections.Counter()
    for sid in ids:
        trans[f"{fn_a(sid)}->{fn_b(sid)}"] += 1
    b_cnt = sum(v for k, v in trans.items() if k.startswith("correct->") and not k.endswith("correct"))
    c_cnt = sum(v for k, v in trans.items() if k.endswith("->correct") and not k.startswith("correct"))
    n = b_cnt + c_cnt
    if n == 0:
        p = 1.0
    else:
        k = min(b_cnt, c_cnt)
        p = round(min(1.0, 2.0 * sum(math.comb(n, i) for i in range(k + 1)) * (0.5 ** n)), 6)
    acc_a = sum(1 for sid in ids if fn_a(sid) == "correct")
    acc_b = sum(1 for sid in ids if fn_b(sid) == "correct")
    diffs = []
    if ids:
        rng = random.Random(0)
        for _ in range(2000):
            sample = [rng.choice(ids) for _ in ids]
            ca = sum(1 for sid in sample if fn_a(sid) == "correct")
            cb = sum(1 for sid in sample if fn_b(sid) == "correct")
            diffs.append((cb - ca) / len(ids))
        diffs.sort()
    res["overall"] = {
        "transitions": dict(sorted(trans.items())),
        "correct_a": acc_a, "accuracy_a": rate(acc_a, len(ids)),
        "correct_b": acc_b, "accuracy_b": rate(acc_b, len(ids)),
        "delta_pp": round((acc_b - acc_a) / len(ids) * 100, 2) if ids else None,
        "discordant_a_correct_b_not": b_cnt,
        "discordant_b_correct_a_not": c_cnt,
        "mcnemar_exact_p": p,
        "bootstrap_ci95_pp": ([round(diffs[int(0.025 * len(diffs))] * 100, 2),
                               round(diffs[int(0.975 * len(diffs))] * 100, 2)]
                              if diffs else None),
    }
    return res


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
    first_valid = first_invalid = retry_sessions = retries_total = 0
    invalid_cat = collections.Counter()
    final_invalid = 0
    final_cat = collections.Counter()
    forced = extra_used = extra_turns = attempts_total = 0
    retry_in = retry_gen = failed_gen = input_tokens = generated_tokens = 0
    for sid in ids:
        rec = (entries_arm.get(sid) or {}).get("record") or {}
        tr = traces_arm.get(sid) or {}
        meta = tr.get("metadata") or {}
        mcs = meta.get("model_calls") or rec.get("model_calls") or []
        attempts_total += len(mcs)
        if mcs:
            if bool(mcs[0].get("valid")):
                first_valid += 1
            else:
                first_invalid += 1
        for mc in mcs:
            if not bool(mc.get("valid")):
                cat = _classify_invalid_attempt(mc)
                invalid_cat[cat] += 1
                if mc.get("protocol_mode") == "final":
                    final_invalid += 1
                    final_cat[cat] += 1
                failed_gen += int((mc.get("generation_stats") or {}).get("generated_tokens") or 0)
            if int(mc.get("attempt") or 0) > 0:
                retries_total += 1
                retry_in += int((mc.get("input_stats") or {}).get("input_tokens") or 0)
                retry_gen += int((mc.get("generation_stats") or {}).get("generated_tokens") or 0)
        if int(rec.get("format_retries") or 0) > 0:
            retry_sessions += 1
        fv = tr.get("final_verdict") or {}
        if (fv.get("conclusion") or {}).get("source") == "closing_turn":
            forced += 1
        vv = fv.get("verdict_validation") or {}
        ef = vv.get("extra_final_only") if isinstance(vv, dict) else {}
        if isinstance(ef, dict) and ef.get("used"):
            extra_used += 1
            extra_turns += int(ef.get("turn_count") or 0)
        f = feats_arm[sid]
        input_tokens += int(f.get("input_tokens") or 0)
        generated_tokens += int(f.get("generated_tokens") or 0)
    n = len(ids)
    return {
        "n": n, "attempts_total": attempts_total,
        "attempts_mean": r4(attempts_total / n) if n else None,
        "sessions_first_attempt_valid": first_valid,
        "sessions_first_attempt_invalid": first_invalid,
        "first_attempt_format_pass_rate": rate(first_valid, n),
        "sessions_with_format_retry": retry_sessions,
        "format_retry_sessions_rate": rate(retry_sessions, n),
        "format_retries_total": retries_total,
        "format_retries_mean": r4(retries_total / n) if n else None,
        "invalid_attempt_categories": dict(sorted(invalid_cat.items())),
        "invalid_attempts_total": sum(invalid_cat.values()),
        "final_protocol_invalid_attempts": final_invalid,
        "final_protocol_invalid_categories": dict(sorted(final_cat.items())),
        "forced_closing_sessions": forced,
        "forced_closing_rate": rate(forced, n),
        "extra_final_only_used_sessions": extra_used,
        "extra_final_only_turns": extra_turns,
        "input_tokens_total": input_tokens,
        "input_tokens_mean": r4(input_tokens / n) if n else None,
        "generated_tokens_total": generated_tokens,
        "generated_tokens_mean": r4(generated_tokens / n) if n else None,
        "retry_input_tokens_total": retry_in,
        "retry_generated_tokens_total": retry_gen,
        "failed_attempt_generated_tokens": failed_gen,
        "effective_generated_tokens_excluding_retry": generated_tokens - retry_gen,
        "truncated_calls": sum(int(feats_arm[sid].get("truncated_calls") or 0) for sid in ids),
        "protocol_violations": sum(int(feats_arm[sid].get("protocol_violations") or 0) for sid in ids),
        "budget_exhausted_sessions": sum(1 for sid in ids if feats_arm[sid].get("budget_exhausted")),
    }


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


def high_trufor_summary(feats, truth, subsets):
    rows = []
    for sid, sample in truth.items():
        if not (sample.get("score_primary") and sample.get("truth_overall")
                and sample.get("truth_local")):
            continue
        per_arm = {}
        any_high = False
        for arm in ARMS:
            f = feats[arm].get(sid)
            if not f:
                continue
            called = bool(f.get("trufor_called"))
            score = f.get("trufor_score")
            high = bool(called and isinstance(score, (int, float)) and score >= 0.8)
            any_high = any_high or high
            per_arm[arm] = {
                "trufor_called": called, "trufor_score": score,
                "high_trufor": high,
                "raw_overall": f.get("raw_overall"),
                "formal_overall": f.get("formal_overall"),
                "state": correctness_state(f, "overall"),
                "executed_order": ">".join(f.get("executed_order") or []),
                "report": f.get("report"),
                "reasoning": f.get("reasoning"),
                "issue_codes": ";".join(_issue_codes_for(f, {})),
            }
        if not any_high:
            continue
        row = {
            "sample_id": sid, "task_set": sample.get("task_set"),
            "dataset": sample.get("dataset"),
            "truth_overall": sample.get("truth_overall"),
            "truth_local": sample.get("truth_local"),
            "content_class": (feats["A2"].get(sid) or {}).get("content_class"),
            "base_type": (feats["A2"].get(sid) or {}).get("base_type"),
        }
        for arm in ARMS:
            pa = per_arm.get(arm) or {}
            row[f"{arm}_trufor_score"] = pa.get("trufor_score")
            row[f"{arm}_high"] = pa.get("high_trufor")
            row[f"{arm}_formal_overall"] = pa.get("formal_overall")
            row[f"{arm}_raw_overall"] = pa.get("raw_overall")
            row[f"{arm}_state"] = pa.get("state")
            row[f"{arm}_order"] = pa.get("executed_order")
        row["A2_high_samples_18"] = bool(per_arm.get("A2", {}).get("high_trufor"))
        row["A3_changed_vs_A2"] = bool(
            per_arm.get("A3", {}).get("formal_overall")
            != per_arm.get("A2", {}).get("formal_overall"))
        for arm in ARMS:
            pa = per_arm.get(arm) or {}
            row[f"{arm}_report"] = pa.get("report")
        rows.append(row)
    summary = {}
    for sub in ("orig60", "cross80_valid76", "merged_valid136"):
        ids = set(subsets[sub])
        summary[sub] = {}
        for arm in ARMS:
            sel = [r for r in rows if r["sample_id"] in ids and r.get(f"{arm}_high")]
            summary[sub][arm] = {
                "high_trufor_n": len(sel),
                "truth_fake_n": sum(1 for r in sel if r["truth_overall"] == "Fake"),
                "formal_fake_n": sum(1 for r in sel if r.get(f"{arm}_formal_overall") == "Fake"),
                "formal_real_n": sum(1 for r in sel if r.get(f"{arm}_formal_overall") == "Real"),
                "formal_uncertain_n": sum(1 for r in sel if r.get(f"{arm}_formal_overall") == "Uncertain"),
                "formal_system_failure_n": sum(1 for r in sel if r.get(f"{arm}_formal_overall") == SYSTEM_FAILURE),
                "formal_correct_n": sum(1 for r in sel if r.get(f"{arm}_state") == "correct"),
                "sample_ids": [r["sample_id"] for r in sel],
            }
    a2_18 = [r["sample_id"] for r in rows if r.get("A2_high_samples_18")]
    return rows, summary, a2_18


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--allow-missing", action="store_true")
    args = ap.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    truth = load_truth()
    subsets = make_subsets(truth)
    # Make A3 known to shared extractor (mode only; metrics are fast).
    C.ARM_META["A3"] = {"mode": "fast", "version": "§14.199.4 fast evidence adoption",
                        "prompt_hash": "de043e128315ba4f"}
    entries = load_entries(truth)
    missing = {a: sorted(set(truth) - set(entries[a])) for a in ARMS}
    if any(missing.values()) and not args.allow_missing:
        raise SystemExit(f"missing records: { {k: len(v) for k, v in missing.items()} }")
    # Validation of A3 batches
    run_val = {"schema": "fast_evidence_adoption_14199_4_run_validation/1",
               "created_at": now(), "missing": missing, "batches": [],
               "failures": [], "all_ok": True}
    for batch in BATCHES:
        d = EXP / "fast/A3" / batch
        if not d.exists():
            run_val["failures"].append({"arm": "A3", "batch": batch,
                                        "reason": "dir_missing"})
            continue
        # manifest paths in this experiment are explicit files
        man_path = {
            "orig60_batch1": "orig60/samples_orig60_batch1.json",
            "orig60_batch2": "orig60/samples_orig60_batch2.json",
            "cross80_pilot50_batch1": "cross80/samples_cross80_pilot50_batch1.json",
            "cross80_pilot50_batch2": "cross80/samples_cross80_pilot50_batch2.json",
            "cross80_eval30_batch1": "cross80/samples_cross80_eval30_batch1.json",
            "cross80_eval30_batch2": "cross80/samples_cross80_eval30_batch2.json",
        }[batch]
        samples = json.loads((EXP / "manifests" / man_path).read_text(
            encoding="utf-8"))["samples"]
        recs = C.load_records_from_dir(d)
        bs = C.jload(d / "batch_status.json", {}) or {}
        val = bs.get("validation") or {}
        item = {"arm": "A3", "batch": batch, "records": len(recs),
                "manifest_n": len(samples), "status": bs.get("status"),
                "failures": bs.get("failures"), "validation_ok": val.get("ok"),
                "validation_errors": val.get("errors") or []}
        run_val["batches"].append(item)
        if not (bs.get("status") == "completed" and val.get("ok")
                and len(recs) == len(samples) and bs.get("failures") == 0):
            run_val["failures"].append(item)
    run_val["all_ok"] = not run_val["failures"] and not any(missing.values())
    jwrite(OUT / "run_validation_14199_4.json", run_val)
    if not run_val["all_ok"] and not args.allow_missing:
        raise SystemExit("run validation failed: " + json.dumps(
            run_val["failures"][:3], ensure_ascii=False))

    # Extract features for all 4 fast arms
    aux = X.load_aux_maps()
    mds = X.mask_cache_for_truth(truth)
    feats = {arm: {} for arm in ARMS}
    traces = {arm: {} for arm in ARMS}
    for arm in ARMS:
        for sid, sample in truth.items():
            ent = entries[arm].get(sid)
            if not ent:
                continue
            tr = C.trace_of(ent["record"])
            traces[arm][sid] = tr
            feats[arm][sid] = X.extract_features(
                arm, sid, ent, tr, sample, mds.get(sid), aux)

    mask_cache = {sid: (mask_data(s) if s.get("mask_path") else None)
                  for sid, s in truth.items()}

    def iou_calc(regions, sample):
        md = mask_cache.get(sample.get("sample_id"))
        if md is None:
            return {"iou_bbox": None, "iou_mask": None, "hit": False}
        return regions_iou(regions or [], md)

    def labeled(ids):
        return [sid for sid in ids if sid in truth and truth[sid].get("truth_overall")
                and truth[sid].get("truth_local")]

    def dual_for(sub, ids):
        subf = {sid: feats[sub][sid] for sid in labeled(ids) if sid in feats[sub]}
        rows = X.build_dual_rows(subf, truth)
        return dual_metrics(rows, iou_calculator=iou_calc) if rows else None

    summary = {
        "schema": "fast_evidence_adoption_14199_4_summary/1",
        "generated_at": now(),
        "branch": "codex/controller-objective-validation-fix",
        "head": "8ccbfa586d2b11ef68befce723a415e17bbffd5e",
        "experiment": str(EXP),
        "arms": {arm: C.ARM_META[arm] for arm in ARMS},
        "provenance": {},
        "definitions": {
            "formal_effective_denominator": 136,
            "raw": "模型提交且标签合法（即使后续校验拒绝也保留 raw 可见）",
            "formal_valid": "仅系统正式接受的裁决可判正确；主动 Uncertain 留在分母作弃权；校验/格式/推理失败留在分母作系统失败",
            "high_trufor": "TruFor called and trufor_score >= 0.8; all such labeled samples are truth Fake; formal_fake/formal_correct measures adoption",
        },
        "subsets": {}, "group_stats": {}, "dataset_stats": {}, "domain_stats": {},
        "fast": {}, "paired_statistics": {}, "high_trufor": {},
        "pim_review": {}, "controller": {}, "focus_cases": [],
    }
    for arm in ARMS:
        summary["provenance"][arm] = {
            "records": len(entries[arm]), "missing": len(missing[arm]),
            "source_kinds": dict(collections.Counter(
                ent.get("source_kind") for ent in entries[arm].values())),
        }
    for subname in ("orig60", "cross80_valid76", "merged_valid136",
                    "cross80_all80", "all140"):
        ids = subsets[subname]
        summary["subsets"][subname] = {
            "n_all": len(ids), "n_labeled": len(labeled(ids)), "arms": {}}
        for arm in ARMS:
            dm = dual_for(arm, ids)
            if dm is not None:
                summary["subsets"][subname]["arms"][arm] = dm
    # fast metrics / protocol / cost
    for arm in ARMS:
        summary["fast"][arm] = {}
        for subname in ("orig60", "cross80_valid76", "merged_valid136"):
            ids = subsets[subname]
            ids_present = [sid for sid in ids if sid in feats[arm]]
            if not ids_present:
                continue
            sub = {sid: feats[arm][sid] for sid in labeled(ids_present)}
            summary["fast"][arm][subname] = {
                "fast_metrics": X.fast_arm_metrics(sub),
                "protocol": protocol_cost(feats[arm], entries[arm], traces[arm],
                                          ids_present, truth),
                "cost": X.cost_arm_metrics(
                    {sid: feats[arm][sid] for sid in ids_present}),
            }
        ids_all = [sid for sid in subsets["all140"] if sid in feats[arm]]
        summary["fast"][arm]["all140"] = {
            "protocol": protocol_cost(feats[arm], entries[arm], traces[arm],
                                      ids_all, truth),
            "cost": X.cost_arm_metrics({sid: feats[arm][sid] for sid in ids_all}),
        }
    # group/dataset/domain
    for gname, key_fn in (
            ("dataset", lambda f, s: s.get("dataset")),
            ("domain", lambda f, s: f.get("content_class"))):
        target = summary[f"{'dataset' if gname == 'dataset' else 'domain'}_stats"]
        for subname in ("orig60", "cross80_valid76", "merged_valid136"):
            ids = labeled(subsets[subname])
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
                    dm = dual_for(arm, gids)
                    if dm is not None:
                        target.setdefault(gkey, {}).setdefault(subname, {})[arm] = dm
    for gname, pred in group_defs().items():
        for subname in ("orig60", "cross80_valid76", "merged_valid136"):
            for arm in ARMS:
                gids = [sid for sid in labeled(subsets[subname])
                        if sid in feats[arm] and pred(feats[arm][sid])]
                dm = dual_for(arm, gids)
                if dm is not None:
                    summary["group_stats"].setdefault(gname, {}).setdefault(subname, {})[arm] = dm
    # paired stats
    pairs = [("A0", "A1"), ("A1", "A2"), ("A2", "A3"),
             ("A1", "A3"), ("A0", "A3")]
    for subname in ("orig60", "cross80_valid76", "merged_valid136"):
        summary["paired_statistics"][subname] = {}
        for a, b in pairs:
            if len(feats[a]) < len(truth) or len(feats[b]) < len(truth):
                continue
            summary["paired_statistics"][subname][f"{a}_vs_{b}"] = pair_stats(
                feats[a], feats[b], subsets[subname], truth, a, b)
    # High TruFor
    ht_rows, ht_summary, a2_18 = high_trufor_summary(feats, truth, subsets)
    summary["high_trufor"] = {"summary": ht_summary, "rows": ht_rows,
                              "A2_high_samples_18": a2_18}
    write_csv(OUT / "high_trufor_samples_14199_4.csv", ht_rows)
    jwrite(OUT / "high_trufor_samples_14199_4.json", ht_rows)

    # per-image rows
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
                "raw_overall": f["raw_overall"], "formal_overall": f["formal_overall"],
                "state": correctness_state(f, "overall"),
                "overall_correct": f["overall_correct"],
                "overall_system_failure": f["overall_system_failure"],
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
                "issue_codes": ";".join(_issue_codes_for(f, traces[arm].get(sid, {}))),
                "report": f["report"], "reasoning": f["reasoning"],
                "synthesis": f["synthesis"],
                "trace_path": f.get("trace_path"),
            }.items():
                row[f"{arm}_{k}"] = v
        def correct(arm):
            f = feats.get(arm, {}).get(sid)
            return None if not f else f["overall_correct"]
        def sysfail(arm):
            f = feats.get(arm, {}).get(sid)
            return bool(f and f["overall_system_failure"])
        def fp(arm):
            f = feats.get(arm, {}).get(sid)
            return bool(f and row["truth_overall"] == "Real"
                        and f["formal_overall"] == "Fake")
        for other in ("A0", "A1", "A2"):
            row[f"A3_gain_vs_{other}"] = bool(correct("A3") and correct(other) is False)
            row[f"A3_worse_vs_{other}"] = bool(correct(other) and correct("A3") is False)
            row[f"A3_new_fp_vs_{other}"] = bool(fp("A3") and not fp(other))
            row[f"A3_new_sf_vs_{other}"] = bool(sysfail("A3") and not sysfail(other))
        row["focus_sample"] = sid in FOCUS_IDS
        per_image.append(row)
    jwrite(OUT / "per_image.json", per_image)
    write_csv(OUT / "per_image.csv", per_image)

    # paired changes A2->A3 and A1->A3
    change_rows = []
    for row in per_image:
        if not row.get("score_primary"):
            continue
        if any(row.get(f"A3_gain_vs_{o}") or row.get(f"A3_worse_vs_{o}")
               or row.get(f"A3_new_fp_vs_{o}") for o in ("A1", "A2")):
            change_rows.append({k: row.get(k) for k in (
                "sample_id", "task_set", "dataset", "content_class",
                "truth_overall", "truth_local",
                "A1_raw_overall", "A1_formal_overall", "A1_report",
                "A2_raw_overall", "A2_formal_overall", "A2_report",
                "A3_raw_overall", "A3_formal_overall", "A3_report",
                "A3_executed_order", "A3_issue_codes",
                "A3_gain_vs_A2", "A3_worse_vs_A2", "A3_gain_vs_A1",
                "A3_worse_vs_A1", "A3_new_fp_vs_A2", "A3_new_fp_vs_A1")})
    write_csv(OUT / "paired_changes_14199_4.csv", change_rows)
    jwrite(OUT / "paired_changes_14199_4.json", change_rows)

    # focus cases
    for row in per_image:
        if not row.get("focus_sample"):
            continue
        summary["focus_cases"].append({
            k: row.get(k) for k in (
                "sample_id", "task_set", "dataset", "truth_overall", "truth_local",
                "A1_raw_overall", "A1_formal_overall", "A1_state", "A1_executed_order",
                "A1_issue_codes", "A1_report", "A1_reasoning",
                "A2_raw_overall", "A2_formal_overall", "A2_state", "A2_executed_order",
                "A2_issue_codes", "A2_report", "A2_reasoning",
                "A3_raw_overall", "A3_formal_overall", "A3_state", "A3_executed_order",
                "A3_issue_codes", "A3_report", "A3_reasoning",
                "A3_gain_vs_A2", "A3_worse_vs_A2")})
    write_csv(OUT / "focus_cases_14199_4.csv", summary["focus_cases"])
    jwrite(OUT / "focus_cases_14199_4.json", summary["focus_cases"])

    # cost csv
    cost_rows = []
    for subname in ("orig60", "cross80_valid76", "merged_valid136", "all140"):
        for arm in ARMS:
            block = summary["fast"].get(arm, {}).get(subname)
            if not block:
                continue
            pc = block["protocol"]; cost = block["cost"]
            fm = block.get("fast_metrics") or {}
            valid = (summary["subsets"][subname]["arms"].get(arm) or {})
            cost_rows.append({
                "subset": subname, "arm": arm, "n": cost.get("n"),
                "formal_accuracy": (valid.get("system_formally_valid") or {}).get("overall_accuracy"),
                "raw_accuracy": (valid.get("raw_model_verdict") or {}).get("overall_accuracy"),
                **{k: pc.get(k) for k in (
                    "attempts_total", "sessions_first_attempt_invalid",
                    "first_attempt_format_pass_rate", "format_retries_total",
                    "format_retry_sessions_rate", "forced_closing_sessions",
                    "final_protocol_invalid_attempts", "input_tokens_total",
                    "input_tokens_mean", "generated_tokens_total",
                    "generated_tokens_mean", "retry_input_tokens_total",
                    "retry_generated_tokens_total", "failed_attempt_generated_tokens",
                    "effective_generated_tokens_excluding_retry",
                    "truncated_calls", "protocol_violations",
                    "budget_exhausted_sessions")},
                **{k: cost.get(k) for k in (
                    "expert_calls_mean", "model_turns_mean", "elapsed_s_mean",
                    "elapsed_s_median", "elapsed_s_p90", "calls_probe",
                    "calls_trufor", "calls_pim", "synthesis_completed_n",
                    "synthesis_completed_rate")},
                **{k: fm.get(k) for k in (
                    "overall_correct", "overall_wrong", "overall_abstain",
                    "overall_system_failure", "real_fp", "fake_detect",
                    "single_expert", "single_expert_correct",
                    "single_expert_correct_rate_of_single",
                    "high_probe_direct", "high_probe_direct_correct",
                    "low_probe_continue_local_rate", "trufor_score_high",
                    "trufor_high_direct_correct")},
            })
    write_csv(OUT / "cost_comparison_14199_4.csv", cost_rows)

    # group/dataset/domain flat CSV
    for gname, target, fname in (
            ("group", summary["group_stats"], "group_summary_14199_4.csv"),
            ("dataset", summary["dataset_stats"], "dataset_summary_14199_4.csv"),
            ("domain", summary["domain_stats"], "domain_summary_14199_4.csv")):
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
                    })
        write_csv(OUT / fname, rows)

    # PIM review A3 + all arms
    pim_rows = []
    for arm in ARMS:
        for sid, f in feats[arm].items():
            if not f.get("pim_called") and not f.get("pim_roles"):
                continue
            other_f = feats["A2"].get(sid) or {}
            a3_f = feats["A3"].get(sid) or {}
            pim_rows.append({
                "arm": arm, "sample_id": sid,
                "task_set": f.get("task_set"), "dataset": f.get("dataset"),
                "truth_overall": f.get("truth_overall"),
                "truth_local": f.get("truth_local"),
                "pim_called": f.get("pim_called"),
                "pim_roles": ";".join(f.get("pim_roles") or []),
                "pim_triggers": ";".join(f.get("pim_triggers") or []),
                "pim_event_details": json.dumps(f.get("pim_event_details") or [],
                                                ensure_ascii=False),
                "pim_own_gt_hit": f.get("pim_own_gt_hit"),
                "pim_has_own_response": f.get("pim_has_own_response"),
                "pim_own_best_response": f.get("pim_own_best_response"),
                "pim_same_region": f.get("pim_same_region"),
                "pim_new_correct_candidate": f.get("pim_new_correct_candidate"),
                "pim_valid_negative": f.get("pim_valid_negative"),
                "formal_overall": f.get("formal_overall"),
                "raw_overall": f.get("raw_overall"),
                "state": correctness_state(f, "overall"),
                "A2_formal_overall": other_f.get("formal_overall"),
                "A2_state": correctness_state(other_f, "overall") if other_f else None,
                "A3_formal_overall": a3_f.get("formal_overall"),
                "A3_state": correctness_state(a3_f, "overall") if a3_f else None,
                "A3_changed_vs_A2": bool(
                    a3_f.get("formal_overall") != other_f.get("formal_overall")),
                "report": f.get("report"),
                "reasoning": f.get("reasoning"),
                "executed_order": ">".join(f.get("executed_order") or []),
            })
    write_csv(OUT / "pim_calls_14199_4.csv", pim_rows)
    jwrite(OUT / "pim_calls_14199_4.json", pim_rows)
    summary["pim_review"] = {
        "by_arm": {
            arm: {
                "calls_n": sum(1 for r in pim_rows if r["arm"] == arm),
                "samples": [r["sample_id"] for r in pim_rows if r["arm"] == arm],
                "roles": dict(collections.Counter(
                    role for r in pim_rows if r["arm"] == arm
                    for role in (r["pim_roles"].split(";") if r["pim_roles"] else []))),
                "truth_fake_n": sum(1 for r in pim_rows
                                    if r["arm"] == arm and r["truth_overall"] == "Fake"),
                "formal_correct_n": sum(1 for r in pim_rows
                                        if r["arm"] == arm and r["state"] == "correct"),
                "recovered_miss_vs_A2_n": sum(
                    1 for r in pim_rows if r["arm"] == arm
                    and r["state"] == "correct" and r["A2_state"] != "correct"),
                "new_real_fp_vs_A2_n": sum(
                    1 for r in pim_rows if r["arm"] == arm
                    and r["truth_overall"] == "Real" and r["formal_overall"] == "Fake"
                    and not (r["A2_formal_overall"] == "Fake")),
            } for arm in ARMS
        },
        "A3_rows": [r for r in pim_rows if r["arm"] == "A3"],
    }

    # controller / engineering A3 vs A2
    eng = {"A3_corrections": collections.Counter(),
           "A3_system_failures": [],
           "A3_validation_failures": [],
           "A2_system_failures": []}
    manual_nsf = {
        ("A3", "e1101959fb512615daaf"): (
            "controller_false_positive_negative_claim",
            "真实标签 Fake/Tampered；只调用 PROBE，模型说“局部工具尚未测量…且无视觉或证据表明存在局部编辑”，ledger 按未执行专家阴性声明报 fabricated_expert_result；e7e47024 旧 ledger 同样误报（非本轮 NSF 修改引入）；纠正后重复同一表述；raw Real 本身错误，系统失败未改变 formal 正确数。"),
        ("A3", "ba0730606167d3fa6ad8"): (
            "model_output_error_CORD_observation",
            "CORD observation 无正式标签，不计入136；模型称候选“可靠性高（>0.9）”并把0.9写成规则阈值，被 unsupported_rule_threshold 拒绝；纠正后重复；属模型规则阈值误述，非控制器误拒。"),
        ("A2", "eb_gen_016_letter_style_real__edited"): (
            "model_output_error",
            "A2 对照：称无可用工具补测局部但 trufor/pim 可调用未调用；纠正重复；raw Uncertain 与真值 Fake 不符。"),
        ("A2", "70706d647efa67fa45d8"): (
            "controller_false_reject_fixed_in_A3",
            "A2 对照：AUROC 0.986 已在 token measured_performance.auroc；旧账本误报 fabricated_value。A3 已修复并正式接受 Fake。"),
        ("A2", "784c2b3d6420bf6a386a"): (
            "controller_false_reject_fixed_in_A3",
            "A2 对照：0.055 来自 probe raw_metric 0.05526，共句被误归属 TruFor；旧账本误报 misattributed_value。A3 已修复不再误拒，模型仍判 Real（raw错误）。"),
    }
    for arm in ("A2", "A3"):
        for sid, f in feats[arm].items():
            tr = traces[arm].get(sid) or {}
            fv = tr.get("final_verdict") or {}
            fs = fv.get("final_status") or f.get("final_status") or {}
            vv = fv.get("verdict_validation") or {}
            checks = vv.get("checks") if isinstance(vv, dict) else []
            checks = checks if isinstance(checks, list) else []
            corr_checks = sum(1 for c in checks if isinstance(c, dict)
                              and c.get("status") == "correcting")
            unified_attempt = (bool(fs.get("correction_attempted"))
                               or vv.get("status") == "pass_after_correction"
                               or corr_checks > 0)
            unified_adopted = (bool(fs.get("correction_adopted"))
                               or vv.get("status") == "pass_after_correction")
            validation_failed = not bool(fs.get("verdict_accepted", True)) and bool(
                fs.get("validation_failed"))
            if arm == "A3":
                eng["A3_corrections"]["sessions"] += 1
                eng["A3_corrections"]["validation_failed"] += int(validation_failed)
                eng["A3_corrections"]["correction_attempted"] += int(unified_attempt)
                eng["A3_corrections"]["correction_adopted"] += int(unified_adopted)
                eng["A3_corrections"]["failed_after_correction_attempt"] += int(
                    validation_failed and unified_attempt)
                eng["A3_corrections"]["extra_final_only_used"] += int(
                    bool(f.get("extra_final_only_used")))
                eng["A3_corrections"]["vv_pass_after_correction"] += int(
                    vv.get("status") == "pass_after_correction")
                eng["A3_corrections"]["correction_attempts_total"] += corr_checks
            if not fs.get("verdict_accepted"):
                item = {
                    "arm": arm, "sample_id": sid,
                    "task_set": f.get("task_set"), "dataset": f.get("dataset"),
                    "content_class": f.get("content_class"),
                    "truth_overall": f.get("truth_overall"),
                    "truth_local": f.get("truth_local"),
                    "raw_overall": f.get("raw_overall"),
                    "formal_overall": f.get("formal_overall"),
                    "raw_label_correct": bool(
                        f.get("truth_overall") and f.get("raw_overall") == f.get("truth_overall")),
                    "failure_category": fs.get("failure_category"),
                    "failure_reason": fs.get("failure_reason"),
                    "validation_status": fs.get("validation_status"),
                    "correction_attempted": fs.get("correction_attempted"),
                    "correction_adopted": fs.get("correction_adopted"),
                    "budget_exhausted": fs.get("budget_exhausted"),
                    "synthesis_status": fs.get("synthesis_status"),
                    "issue_codes": ";".join(_issue_codes_for(f, tr)),
                    "evidence_defect_kinds": ";".join(f.get("evidence_defect_kinds") or []),
                    "vv_fail_reasons": ";".join(str(x) for x in (f.get("vv_fail_reasons") or [])),
                    "report": f.get("report"),
                    "reasoning": f.get("reasoning"),
                    "trace_path": f.get("trace_path"),
                    "manual_root_cause": manual_nsf.get((arm, sid), ("unreviewed", ""))[0],
                    "manual_reason": manual_nsf.get((arm, sid), ("unreviewed", ""))[1],
                }
                if arm == "A3":
                    eng["A3_system_failures"].append(item)
                else:
                    eng["A2_system_failures"].append(item)
                if validation_failed:
                    eng["A3_validation_failures"].append(item) if arm == "A3" else None
    eng["A3_corrections"] = dict(eng["A3_corrections"])
    write_csv(OUT / "new_system_failures_14199_4.csv",
              eng["A3_system_failures"] + eng["A2_system_failures"])
    jwrite(OUT / "new_system_failures_14199_4.json", eng)
    summary["controller"] = eng

    jwrite(OUT / "summary_14199_4.json", summary)
    # Also write key summaries for subsets
    for subname in ("orig60", "cross80_valid76", "merged_valid136", "all140"):
        jwrite(OUT / f"summary_{subname}.json", {
            "subset": subname, "n_all": len(subsets[subname]),
            "n_labeled": len(labeled(subsets[subname])),
            "arms": summary["subsets"][subname]["arms"],
            "fast": {a: summary["fast"].get(a, {}).get(subname) for a in ARMS},
            "paired_statistics": summary["paired_statistics"].get(subname),
            "high_trufor": summary["high_trufor"]["summary"].get(subname),
        })
    print(json.dumps({
        "merged_valid136": {
            arm: {
                "formal_acc": summary["subsets"]["merged_valid136"]["arms"][arm]
                ["system_formally_valid"]["overall_accuracy"],
                "raw_acc": summary["subsets"]["merged_valid136"]["arms"][arm]
                ["raw_model_verdict"]["overall_accuracy"],
                "formal_correct": summary["subsets"]["merged_valid136"]["arms"][arm]
                ["system_formally_valid"]["overall_correct"],
                "raw_correct": summary["subsets"]["merged_valid136"]["arms"][arm]
                ["raw_model_verdict"]["overall_correct"],
                "sf": summary["subsets"]["merged_valid136"]["arms"][arm]
                ["system_formally_valid"]["overall_system_failure"],
                "abstain": summary["subsets"]["merged_valid136"]["arms"][arm]
                ["system_formally_valid"]["overall_abstain"],
                "real_fp": summary["subsets"]["merged_valid136"]["arms"][arm]
                ["system_formally_valid"]["real_fp"],
                "real_correct": summary["subsets"]["merged_valid136"]["arms"][arm]
                ["system_formally_valid"]["real_correct"],
                "fake_correct": (summary["subsets"]["merged_valid136"]["arms"][arm]
                                 ["system_formally_valid"]["overall_correct"]
                                 - summary["subsets"]["merged_valid136"]["arms"][arm]
                                 ["system_formally_valid"]["real_correct"]),
                "overall_error": summary["subsets"]["merged_valid136"]["arms"][arm]
                ["system_formally_valid"]["overall_error"],
            } for arm in ARMS},
        "paired_A2_A3": summary["paired_statistics"]["merged_valid136"].get("A2_vs_A3"),
        "paired_A1_A3": summary["paired_statistics"]["merged_valid136"].get("A1_vs_A3"),
        "high_trufor": summary["high_trufor"]["summary"]["merged_valid136"],
        "A2_high_samples_18": a2_18,
        "A3_pim_calls_n": summary["pim_review"]["by_arm"]["A3"]["calls_n"],
        "A3_system_failures_n": len(eng["A3_system_failures"]),
        "A3_corrections": eng["A3_corrections"],
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
