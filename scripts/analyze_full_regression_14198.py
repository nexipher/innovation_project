#!/usr/bin/env python3
"""§14.198 full 140 x 4 paired regression analysis (offline, read-only)."""
from __future__ import annotations

import argparse
import collections
import csv
import json
import math
import random
import re
import statistics
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import full_regression_14198_common as C  # noqa: E402
import full_regression_14198_extract as X  # noqa: E402

EXP = C.EXP
OUT = EXP / "analysis"
ARMS = ("A0", "A1", "B0", "B1")


def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def r4(v):
    return round(v, 4) if isinstance(v, (int, float)) else None


def mean(vals):
    vals = [v for v in vals if isinstance(v, (int, float))]
    return round(statistics.mean(vals), 4) if vals else None


def rate(a, b):
    return round(a / b, 4) if b else None


def write_csv(path, rows, fields=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    if fields is None:
        fields = list(rows[0].keys())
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


def verify_new_runs(truth, feats, entries, allow_missing):
    """Validate new run trace prompts/inputs and batch metadata/config."""
    expected = {arm: C.ARM_META[arm] for arm in ARMS}
    report = {"schema": "full_regression_14198_run_validation/1",
              "created_at": now(), "failures": [], "checked_new": 0,
              "checked_new_traces": 0, "new_batch_status": []}
    for arm in ARMS:
        mode = expected[arm]["mode"]
        for sid, sample in truth.items():
            f = feats.get(arm, {}).get(sid)
            if not f:
                report["failures"].append({"arm": arm, "sample_id": sid, "issue": "missing record"})
                continue
            if f["source_kind"] != "new":
                continue
            report["checked_new"] += 1
            ent = entries[arm][sid]
            rec = ent["record"]
            tr = C.trace_of(rec)
            if not tr:
                report["failures"].append({"arm": arm, "sample_id": sid, "issue": "missing trace"})
                continue
            report["checked_new_traces"] += 1
            sp = (((tr.get("metadata") or {}).get("system_prompt") or {})
                  .get("text") if isinstance((tr.get("metadata") or {}).get("system_prompt"), dict)
                  else None)
            if sp is None:
                report["failures"].append({"arm": arm, "sample_id": sid, "issue": "missing system_prompt"})
            elif C.sha256_text(sp)[:16] != expected[arm]["prompt_hash"]:
                report["failures"].append({"arm": arm, "sample_id": sid,
                                           "issue": "system prompt hash mismatch"})
            conv = tr.get("conversations") or []
            first = conv[0].get("value") if conv and isinstance(conv[0], dict) else None
            exp_user = C.INITIAL_USER_FAST if mode == "fast" else C.INITIAL_USER_DEEP
            if first != exp_user:
                report["failures"].append({"arm": arm, "sample_id": sid,
                                           "issue": "initial user prompt mismatch"})
            tpath = str(tr.get("image_path") or "")
            if Path(tpath).resolve() != Path(sample["path"]).resolve():
                report["failures"].append({"arm": arm, "sample_id": sid,
                                           "issue": "trace image_path mismatch"})
            rpath = str(rec.get("path") or "")
            if rpath and Path(rpath).resolve() != Path(sample["path"]).resolve():
                report["failures"].append({"arm": arm, "sample_id": sid,
                                           "issue": "record path mismatch"})
            # new run meta config
            meta = C.jload(Path(ent["source_dir"]) / "run_meta.json", {})
            reasons = []
            if meta.get("mode") != mode:
                reasons.append("mode")
            cache = C.CACHES["orig60" if sample["set_group"] in ("orig16", "orig_remaining44")
                             else ("pilot50" if "pilot50" in str(meta.get("cache_dir", "")) else "eval30")]
            if str(meta.get("cache_dir")) != cache["cache_dir"]:
                reasons.append("cache_dir")
            if str(meta.get("probe_cache")) != cache["probe_cache"]:
                reasons.append("probe_cache")
            if meta.get("real_experts") is not False:
                reasons.append("real_experts")
            if mode == "deep":
                for k, v in {"runtime": "vllm_http", "concurrency": 4,
                             "vllm_version": "0.35.0", "model_id": "Qwen/Qwen3-VL-8B-Instruct",
                             "model_revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
                             "enable_prefix_caching": True, "batch_invariant": True,
                             "attention_backend": "FLASH_ATTN", "max_model_len": 65536,
                             "gpu_memory_utilization": 0.78, "max_num_seqs": 4,
                             "max_num_batched_tokens": 8192, "limit_images": 16,
                             "mm_processor_cache_gb": 4.0, "seed": 0}.items():
                    if meta.get(k) != v:
                        reasons.append(k)
            else:
                for k, v in {"runtime": "shared_batch", "profile": "fast_batch_c6",
                             "concurrency": 6, "max_batch": 6, "batch_window_ms": 500.0,
                             "memory_safe": True, "image_cache": True,
                             "preprocess_cache": True, "prefix_cache": False,
                             "release_mode": "none"}.items():
                    if meta.get(k) != v:
                        reasons.append(k)
            if reasons:
                report["failures"].append({"arm": arm, "sample_id": sid,
                                           "issue": "run_meta config mismatch", "fields": reasons,
                                           "source_dir": ent["source_dir"]})
    # batch status files
    for arm in ("A0", "A1", "B1"):
        for batch in C.BATCH_NAMES:
            d = C.new_arm_dir(arm, batch)
            bs = C.jload(d / "batch_status.json", {})
            if batch.startswith("orig44_"):
                manifest = EXP / "manifests/orig60" / f"samples_remaining44_{batch.split('_', 1)[1]}.json"
            else:
                suffix = batch[len("cross68_"):]
                manifest = EXP / "manifests/cross80" / f"samples_remaining68_{suffix}.json"
            rows = C.load_manifest_samples(manifest)
            item = {
                "arm": arm, "batch": batch, "dir": str(d),
                "manifest_n": len(rows), "records_n": bs.get("records"),
                "failures": bs.get("failures"), "status": bs.get("status"),
                "wall_s": bs.get("wall_s"), "rc": bs.get("rc"),
            }
            report["new_batch_status"].append(item)
            if not (bs.get("status") == "completed" and bs.get("records") == len(rows)
                    and bs.get("failures") == 0):
                report["failures"].append({"arm": arm, "batch": batch, "issue": "batch_status incomplete",
                                           "batch_status": item})
    if report["failures"] and not allow_missing:
        raise SystemExit("New-run verification failed: " + json.dumps(
            report["failures"][:5], ensure_ascii=False))
    C.write_json(OUT / "run_validation_14198.json", report)
    return report


def make_subsets(truth):
    ids = list(truth.keys())
    def sel(pred): return [sid for sid in ids if pred(truth[sid])]
    subsets = {
        "orig16": sel(lambda s: s["set_group"] == "orig16"),
        "orig_remaining44": sel(lambda s: s["set_group"] == "orig_remaining44"),
        "orig60": sel(lambda s: s["task_set"] == "orig60"),
        "cross12": sel(lambda s: s["set_group"] == "cross12"),
        "cross_remaining68_valid64": sel(lambda s: s["set_group"] == "cross_remaining68" and s["score_primary"]),
        "cross_remaining68_all68": sel(lambda s: s["set_group"] == "cross_remaining68"),
        "cross80_valid76": sel(lambda s: s["task_set"] == "cross80" and s["score_primary"]),
        "cross80_all80": sel(lambda s: s["task_set"] == "cross80"),
        "merged_valid136": sel(lambda s: bool(s["score_primary"])),
        "all140": ids,
    }
    return subsets


def group_defs():
    real_bt = ("real_photo", "real_photo_edited")
    gen_bt = ("generated_whole_image", "generated_whole_image_edited")
    return {
        "real_unedited": lambda f: f["truth_overall"] == "Real" and f["truth_local"] == "Not tampered",
        "generated_unedited": lambda f: f["truth_overall"] == "Fake" and f["truth_local"] == "Not tampered",
        "real_base_edited": lambda f: f["truth_local"] == "Tampered" and f.get("base_type") in real_bt,
        "generated_base_edited": lambda f: f["truth_local"] == "Tampered" and f.get("base_type") in gen_bt,
        "base_unknown_edited": lambda f: f["truth_local"] == "Tampered" and f.get("base_type") not in real_bt + gen_bt,
    }


def labeled_feats(feats_arm, ids):
    return {sid: feats_arm[sid] for sid in ids
            if sid in feats_arm and feats_arm[sid]["truth_overall"] and feats_arm[sid]["truth_local"]}


def all_feats(feats_arm, ids):
    return {sid: feats_arm[sid] for sid in ids if sid in feats_arm}


def batch_runtime_for_feats(feats_subset, truth):
    """Aggregate run_meta runtime stats over source dirs contributing to subset."""
    dirs = {}
    for sid, f in feats_subset.items():
        dirs.setdefault(f["source_dir"], {"kind": f["source_kind"],
                                          "samples_in_subset": 0,
                                          "all_samples_dir": []})
        dirs[f["source_dir"]]["samples_in_subset"] += 1
    new_wall = 0.0; reused_wall = 0.0
    peak_vram = 0.0; utils = []; failures = 0; ooms = 0
    hits = 0; queries = 0; new_dirs = []; reused_dirs = []
    for d, info in dirs.items():
        meta = C.jload(Path(d) / "run_meta.json", {}) or {}
        wall = meta.get("wall_elapsed_s") or 0.0
        if info["kind"] == "new":
            new_wall += wall; new_dirs.append(d)
        else:
            reused_wall += wall; reused_dirs.append(d)
        failures += int(meta.get("n_failures") or 0)
        gs = meta.get("gpu_summary") or {}
        if isinstance(gs.get("mem_used_mb_max"), (int, float)):
            peak_vram = max(peak_vram, float(gs["mem_used_mb_max"]))
        if isinstance(gs.get("gpu_util_mean"), (int, float)):
            utils.append(float(gs["gpu_util_mean"]))
        smw = meta.get("server_metrics_wall") or {}
        pc = smw.get("vllm:prefix_cache_hits_total") or {}
        pq = smw.get("vllm:prefix_cache_queries_total") or {}
        if isinstance(pc.get("last"), (int, float)) and isinstance(pq.get("last"), (int, float)):
            hits += pc["last"]; queries += pq["last"]
    return {
        "source_dirs_n": len(dirs), "new_source_dirs_n": len(new_dirs),
        "reused_source_dirs_n": len(reused_dirs),
        "batch_wall_new_s": round(new_wall, 3),
        "batch_wall_reused_s": round(reused_wall, 3),
        "batch_wall_new_sources": new_dirs,
        "batch_wall_reused_sources": reused_dirs,
        "wall_note": ("new batch wall computed from §14.198 run_meta; reused batch wall "
                      "from historical run_meta, not combined into strict same-environment speed comparison"
                      if reused_dirs else "new §14.198 batch wall only"),
        "gpu_peak_vram_mb_max": round(peak_vram, 1) if peak_vram else None,
        "gpu_util_mean": round(statistics.mean(utils), 2) if utils else None,
        "prefix_cache_hit_rate": round(hits / queries, 4) if queries else None,
        "run_meta_failures": failures, "oom_or_inference_failures": ooms,
    }


def pair_transition_label(f0, f1, field, truth_field):
    # classify correctness state for one dimension
    def state(f):
        if f["formal_overall"] if truth_field == "truth_overall" else f["formal_local"] == "Uncertain":
            pass
    return None


def correctness_state(f, dim="overall"):
    truth = f["truth_overall"] if dim == "overall" else f["truth_local"]
    pred = f["formal_overall"] if dim == "overall" else f["formal_local"]
    if not truth:
        return "unlabeled"
    if f["overall_system_failure"] if dim == "overall" else f["local_system_failure"]:
        return "system_failure"
    if pred == "Uncertain":
        return "uncertain"
    if pred == truth:
        return "correct"
    return "wrong"


def mcnemar_exact(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    s = sum(math.comb(n, i) for i in range(k + 1))
    p = 2.0 * s * (0.5 ** n)
    return round(min(1.0, p), 6)


def source_group_key(sid):
    return re.sub(r"__(?:original|edited|authentic)$", "", sid)


def contribs_for_mode(fmap, ids, mode):
    out = {}
    for sid in ids:
        f = fmap.get(sid)
        if not f:
            continue
        truth_o = f["truth_overall"]; truth_l = f["truth_local"]
        labeled = bool(truth_o and truth_l)
        po = f["formal_overall"]; pl = f["formal_local"]
        oc = bool(labeled and po == truth_o and not f["overall_system_failure"])
        if mode == "fast":
            out[sid] = {
                "n": 1, "labeled": int(labeled), "correct": int(oc),
                "abstain": int(labeled and po == "Uncertain"),
                "system_failure": int(labeled and f["overall_system_failure"]),
                "real_n": int(labeled and truth_o == "Real"),
                "real_fp": int(labeled and truth_o == "Real" and po == "Fake"),
                "tp": int(labeled and truth_o == "Fake" and po == "Fake"),
                "fp": int(labeled and truth_o == "Real" and po == "Fake"),
                "fn": int(labeled and truth_o == "Fake" and po != "Fake"),
                "calls": len(f["executed_order"]),
                "single_correct": int(len(f["executed_order"]) == 1 and oc),
                "pim_called": int(f["pim_called"]),
            }
        else:
            lc = bool(labeled and pl == truth_l and not f["local_system_failure"])
            edited = bool(labeled and truth_l == "Tampered")
            unedited = bool(labeled and truth_l == "Not tampered")
            loc_hit = bool(edited and f["val_loc_hit"])
            out[sid] = {
                "n": 1, "labeled": int(labeled), "correct": int(oc), "local_correct": int(lc),
                "abstain": int(labeled and po == "Uncertain"),
                "local_abstain": int(labeled and pl == "Uncertain"),
                "system_failure": int(labeled and (f["overall_system_failure"] or f["local_system_failure"])),
                "real_n": int(labeled and truth_o == "Real"),
                "real_fp": int(labeled and truth_o == "Real" and po == "Fake"),
                "tp": int(labeled and truth_o == "Fake" and po == "Fake"),
                "fp": int(labeled and truth_o == "Real" and po == "Fake"),
                "fn": int(labeled and truth_o == "Fake" and po != "Fake"),
                "local_tp": int(edited and pl == "Tampered"),
                "local_fp": int(unedited and pl == "Tampered"),
                "local_edited": int(edited), "local_unedited": int(unedited),
                "loc_hit": int(loc_hit),
                "bbox_iou": f["val_iou_bbox"] if edited and isinstance(f["val_iou_bbox"], (int, float)) else 0.0,
                "mask_iou": f["val_iou_mask"] if edited and isinstance(f["val_iou_mask"], (int, float)) else 0.0,
                "calls": len(f["executed_order"]),
                "strong_gt_img": int(bool(f["strong_on_gt_image"])),
                "strong_gt_adopted_img": int(bool(f["strong_on_gt_image"] and f["strong_on_gt_adopted_image"])),
                "high_low_correct_img": int(bool(f["high_low_correct_adopted_image"])),
                "high_low_img": int(bool(any(c["high_response_lower_reliability"] for c in f["candidates"]))),
                "pim_called": int(f["pim_called"]),
            }
    return out


def metric_scalars(sums, mode):
    out = {}
    n = sums.get("n", 0)
    nl = sums.get("labeled", 0)
    out["overall_accuracy"] = sums.get("correct", 0) / nl if nl else None
    out["overall_abstain_rate"] = sums.get("abstain", 0) / nl if nl else None
    out["overall_system_failure_rate"] = sums.get("system_failure", 0) / nl if nl else None
    rn = sums.get("real_n", 0)
    out["real_fp_rate"] = sums.get("real_fp", 0) / rn if rn else None
    prec = sums.get("tp", 0) / (sums.get("tp", 0) + sums.get("fp", 0)) if (sums.get("tp", 0) + sums.get("fp", 0)) else None
    rec = sums.get("tp", 0) / (sums.get("tp", 0) + sums.get("fn", 0)) if (sums.get("tp", 0) + sums.get("fn", 0)) else None
    out["precision_fake"] = prec
    out["recall_fake"] = rec
    out["f1_fake"] = (2 * prec * rec / (prec + rec)) if (prec is not None and rec is not None and (prec + rec)) else (0.0 if prec is not None and rec is not None else None)
    out["calls_mean"] = sums.get("calls", 0) / n if n else None
    out["pim_call_rate"] = sums.get("pim_called", 0) / n if n else None
    if mode == "fast":
        out["single_expert_correct_rate"] = sums.get("single_correct", 0) / n if n else None
    else:
        out["local_accuracy"] = sums.get("local_correct", 0) / nl if nl else None
        out["local_abstain_rate"] = sums.get("local_abstain", 0) / nl if nl else None
        ltp = sums.get("local_tp", 0); lfp = sums.get("local_fp", 0); led = sums.get("local_edited", 0)
        lprec = ltp / (ltp + lfp) if (ltp + lfp) else None
        lrec = ltp / led if led else None
        out["local_precision"] = lprec
        out["local_recall"] = lrec
        out["local_f1"] = (2 * lprec * lrec / (lprec + lrec)) if (lprec is not None and lrec is not None and (lprec + lrec)) else (0.0 if lprec is not None and lrec is not None else None)
        out["local_fp_rate"] = lfp / sums.get("local_unedited", 0) if sums.get("local_unedited") else None
        out["loc_hit_rate"] = sums.get("loc_hit", 0) / led if led else None
        out["bbox_iou_mean"] = sums.get("bbox_iou", 0) / led if led else None
        out["mask_iou_mean"] = sums.get("mask_iou", 0) / led if led else None
        sg = sums.get("strong_gt_img", 0)
        out["strong_gt_adopted_image_rate"] = sums.get("strong_gt_adopted_img", 0) / sg if sg else None
        out["strong_gt_adopted_edited_rate"] = sums.get("strong_gt_adopted_img", 0) / led if led else None
        hl = sums.get("high_low_img", 0)
        out["high_low_correct_adoption_rate"] = sums.get("high_low_correct_img", 0) / hl if hl else None
    return out


KEYS = ["overall_accuracy", "overall_abstain_rate", "overall_system_failure_rate",
        "real_fp_rate", "precision_fake", "recall_fake", "f1_fake", "calls_mean",
        "pim_call_rate", "single_expert_correct_rate",
        "local_accuracy", "local_abstain_rate", "local_precision", "local_recall",
        "local_f1", "local_fp_rate", "loc_hit_rate", "bbox_iou_mean",
        "mask_iou_mean", "strong_gt_adopted_image_rate",
        "strong_gt_adopted_edited_rate", "high_low_correct_adoption_rate"]


def paired_statistics(fmap_old, fmap_new, ids, mode, truth, B=2000):
    ids = [sid for sid in ids if sid in fmap_old and sid in fmap_new
           and fmap_old[sid]["truth_overall"] and fmap_old[sid]["truth_local"]]
    co = contribs_for_mode(fmap_old, ids, mode)
    cn = contribs_for_mode(fmap_new, ids, mode)
    def sum_contrib(c):
        s = collections.Counter()
        for x in c.values():
            for k, v in x.items():
                if isinstance(v, (int, float)):
                    s[k] += v
        return s
    so = sum_contrib(co); sn = sum_contrib(cn)
    mo = metric_scalars(so, mode); mn = metric_scalars(sn, mode)
    observed_delta = {k: (round(mn[k] - mo[k], 4) if isinstance(mo.get(k), (int, float)) and isinstance(mn.get(k), (int, float)) else None)
                      for k in KEYS}
    # transitions / correctness
    trans = collections.Counter()
    overall_pairs = collections.Counter()
    local_pairs = collections.Counter()
    for sid in ids:
        fo, fn = fmap_old[sid], fmap_new[sid]
        so_state = correctness_state(fo, "overall"); sn_state = correctness_state(fn, "overall")
        trans[f"overall:{so_state}->{sn_state}"] += 1
        overall_pairs[(so_state, sn_state)] += 1
        if mode == "deep":
            lo = correctness_state(fo, "local"); ln = correctness_state(fn, "local")
            trans[f"local:{lo}->{ln}"] += 1
            local_pairs[(lo, ln)] += 1
    b = overall_pairs.get(("wrong", "correct"), 0) + overall_pairs.get(("uncertain", "correct"), 0) + overall_pairs.get(("system_failure", "correct"), 0)
    # strict McNemar uses correct vs not-correct binary
    old_ok = {sid: correctness_state(fmap_old[sid], "overall") == "correct" for sid in ids}
    new_ok = {sid: correctness_state(fmap_new[sid], "overall") == "correct" for sid in ids}
    n01 = sum(1 for sid in ids if not old_ok[sid] and new_ok[sid])
    n10 = sum(1 for sid in ids if old_ok[sid] and not new_ok[sid])
    mc = {"discordant_old_wrong_new_correct": n01,
          "discordant_old_correct_new_wrong": n10,
          "mcnemar_exact_p": mcnemar_exact(n01, n10)}
    if mode == "deep":
        old_l = {sid: correctness_state(fmap_old[sid], "local") == "correct" for sid in ids}
        new_l = {sid: correctness_state(fmap_new[sid], "local") == "correct" for sid in ids}
        l01 = sum(1 for sid in ids if not old_l[sid] and new_l[sid])
        l10 = sum(1 for sid in ids if old_l[sid] and not new_l[sid])
        mc.update({"local_discordant_old_wrong_new_correct": l01,
                   "local_discordant_old_correct_new_wrong": l10,
                   "local_mcnemar_exact_p": mcnemar_exact(l01, l10)})
    # direction lists
    def sid_list(pred):
        return [sid for sid in ids if pred(sid)]
    lists = {
        "new_correct_overall": sid_list(lambda s: not old_ok[s] and new_ok[s]),
        "regressed_overall": sid_list(lambda s: old_ok[s] and not new_ok[s]),
        "new_real_fp": sid_list(lambda s: fmap_old[s]["truth_overall"] == "Real" and fmap_new[s]["formal_overall"] == "Fake" and fmap_old[s]["formal_overall"] != "Fake"),
        "fixed_real_fp": sid_list(lambda s: fmap_old[s]["truth_overall"] == "Real" and fmap_old[s]["formal_overall"] == "Fake" and fmap_new[s]["formal_overall"] != "Fake"),
        "new_abstain": sid_list(lambda s: fmap_new[s]["formal_overall"] == "Uncertain" and fmap_old[s]["formal_overall"] != "Uncertain"),
        "resolved_abstain": sid_list(lambda s: fmap_old[s]["formal_overall"] == "Uncertain" and fmap_new[s]["formal_overall"] != "Uncertain"),
    }
    if mode == "deep":
        lists.update({
            "new_correct_local": sid_list(lambda s: correctness_state(fmap_old[s], "local") != "correct" and correctness_state(fmap_new[s], "local") == "correct"),
            "regressed_local": sid_list(lambda s: correctness_state(fmap_old[s], "local") == "correct" and correctness_state(fmap_new[s], "local") != "correct"),
            "new_local_fp": sid_list(lambda s: fmap_new[s]["truth_local"] == "Not tampered" and fmap_new[s]["formal_local"] == "Tampered" and fmap_old[s]["formal_local"] != "Tampered"),
            "fixed_local_fp": sid_list(lambda s: fmap_old[s]["truth_local"] == "Not tampered" and fmap_old[s]["formal_local"] == "Tampered" and fmap_new[s]["formal_local"] != "Tampered"),
            "new_local_fn": sid_list(lambda s: fmap_new[s]["truth_local"] == "Tampered" and fmap_new[s]["formal_local"] != "Tampered" and fmap_old[s]["formal_local"] == "Tampered"),
            "fixed_local_fn": sid_list(lambda s: fmap_old[s]["truth_local"] == "Tampered" and fmap_old[s]["formal_local"] != "Tampered" and fmap_new[s]["formal_local"] == "Tampered"),
            "new_abstain_local": sid_list(lambda s: fmap_new[s]["formal_local"] == "Uncertain" and fmap_old[s]["formal_local"] != "Uncertain"),
            "resolved_abstain_local": sid_list(lambda s: fmap_old[s]["formal_local"] == "Uncertain" and fmap_new[s]["formal_local"] != "Uncertain"),
        })
    # paired bootstrap (group by shared source base when available)
    rng = random.Random(20261224)
    groups = collections.defaultdict(list)
    for sid in ids:
        groups[source_group_key(sid)].append(sid)
    gkeys = sorted(groups)
    boots = {k: [] for k in KEYS}
    for _ in range(B):
        sampled = []
        for _g in range(len(gkeys)):
            g = rng.choice(gkeys)
            sampled.extend(groups[g])
        sums_o = collections.Counter(); sums_n = collections.Counter()
        for sid in sampled:
            for k, v in co[sid].items(): sums_o[k] += v
            for k, v in cn[sid].items(): sums_n[k] += v
        m_o = metric_scalars(sums_o, mode); m_n = metric_scalars(sums_n, mode)
        for k in KEYS:
            a, b_ = m_o.get(k), m_n.get(k)
            if isinstance(a, (int, float)) and isinstance(b_, (int, float)):
                boots[k].append(b_ - a)
    def ci(vals):
        if not vals:
            return [None, None]
        vals = sorted(vals)
        n = len(vals)
        lo = vals[int(0.025 * (n - 1))]
        hi = vals[int(0.975 * (n - 1))]
        return [round(lo, 4), round(hi, 4)]
    cis = {k: ci(boots[k]) for k in KEYS}
    boot_result = {
        "B": B, "seed": 20261224,
        "unit": "group_bootstrap_by_source_base" if len(gkeys) < len(ids) else "sample_bootstrap_singleton_groups",
        "groups_n": len(gkeys),
        "ci95": cis,
        "ci_excludes_zero": {k: (cis[k][0] is not None and (cis[k][0] > 0 or cis[k][1] < 0)) for k in KEYS},
    }
    return {
        "n": len(ids), "old_metric": {k: r4(mo.get(k)) for k in KEYS},
        "new_metric": {k: r4(mn.get(k)) for k in KEYS},
        "delta_new_minus_old": observed_delta,
        "bootstrap": boot_result,
        "mcnemar": mc,
        "transition_counts": dict(trans),
        "direction_lists": lists,
        "n_overall_correct_old": sum(old_ok.values()),
        "n_overall_correct_new": sum(new_ok.values()),
    }


def fast_pim_summary(feats_subset):
    feats = list(feats_subset.values())
    called = [f for f in feats if f["pim_called"]]
    def rate(a, b): return round(a / b, 4) if b else None
    return {
        "called_n": len(called), "called_rate": rate(len(called), len(feats)),
        "roles": dict(collections.Counter(r for f in feats for r in f["pim_roles"])),
        "trigger_counts": dict(collections.Counter(t for f in feats for t in f["pim_triggers"])),
        "has_own_response_n": sum(1 for f in called if f["pim_has_own_response"]),
        "no_own_response_n": sum(1 for f in called if not f["pim_has_own_response"]),
        "own_gt_hit_n": sum(1 for f in called if f["pim_own_gt_hit"]),
        "no_clear_suspicion_n": sum(1 for f in called if f["pim_no_clear_suspicion"]),
        "call_after_first_verdict_n": sum(1 for f in called if f["pim_after_first_verdict"] is True),
        "no_change_after_pim_n": sum(1 for f in called if f["no_change_after_pim"] is True),
        "valid_negative_n": sum(1 for f in called if f["pim_valid_negative"]),
    }


def pim_pair_rows(mode, old_arm, new_arm, feats, truth):
    rows = []
    both_not_potential = []
    for sid, s in truth.items():
        f0 = feats[old_arm].get(sid); f1 = feats[new_arm].get(sid)
        if not f0 or not f1:
            continue
        c0 = bool(f0["pim_called"]); c1 = bool(f1["pim_called"])
        if c0 and not c1:
            cat = "old_called_new_not"
        elif (not c0) and c1:
            cat = "old_not_new_called"
        elif c0 and c1:
            cat = "both_called"
        else:
            cat = "both_not_called"
        offline_hit = bool(s.get("truth_local") == "Tampered" and f1["offline_pim_hit"])
        potential = bool(cat == "both_not_called" and offline_hit)
        old_ok = f0["overall_correct"] and (f0["local_correct"] if mode == "deep" else True)
        new_ok = f1["overall_correct"] and (f1["local_correct"] if mode == "deep" else True)
        old_score = int(f0["overall_correct"]) + (int(f0["local_correct"]) if mode == "deep" else 0)
        new_score = int(f1["overall_correct"]) + (int(f1["local_correct"]) if mode == "deep" else 0)
        row = {
            "mode": mode, "old_arm": old_arm, "new_arm": new_arm,
            "sample_id": sid, "task_set": s["task_set"], "set_group": s["set_group"],
            "dataset": s["dataset"], "truth_overall": s["truth_overall"],
            "truth_local": s["truth_local"], "score_primary": bool(s["score_primary"]),
            "old_pim_called": c0, "new_pim_called": c1, "pair_category": cat,
            "old_pim_roles": "+".join(f0["pim_roles"]), "new_pim_roles": "+".join(f1["pim_roles"]),
            "old_pim_call_count": f0["pim_call_count"], "new_pim_call_count": f1["pim_call_count"],
            "old_own_gt_hit": f0["pim_own_gt_hit"], "new_own_gt_hit": f1["pim_own_gt_hit"],
            "old_pim_same_region": f0["pim_same_region"], "new_pim_same_region": f1["pim_same_region"],
            "old_pim_diff_region": f0["pim_diff_region"], "new_pim_diff_region": f1["pim_diff_region"],
            "old_pim_no_clear_suspicion": f0["pim_no_clear_suspicion"],
            "new_pim_no_clear_suspicion": f1["pim_no_clear_suspicion"],
            "old_pim_after_sufficient_trufor": f0["pim_after_sufficient_trufor"],
            "new_pim_after_sufficient_trufor": f1["pim_after_sufficient_trufor"],
            "old_valid_negative": f0["pim_valid_negative"], "new_valid_negative": f1["pim_valid_negative"],
            "old_formal_overall": f0["formal_overall"], "new_formal_overall": f1["formal_overall"],
            "old_formal_local": f0["formal_local"], "new_formal_local": f1["formal_local"],
            "old_overall_correct": f0["overall_correct"], "new_overall_correct": f1["overall_correct"],
            "old_local_correct": f0["local_correct"], "new_local_correct": f1["local_correct"],
            "old_correct_score": old_score, "new_correct_score": new_score,
            "outcome_change_score": new_score - old_score,
            "offline_pim_hit_gt": f1["offline_pim_hit"],
            "offline_pim_top1_hit_gt": f1["offline_pim_top1_hit"],
            "offline_pim_strong": f1["offline_pim_strong"],
            "offline_pim_max_response": f1["offline_pim_max_response"],
            "offline_potential_correct_supplement": potential,
            "offline_evidence_visible_to_model": False,
            "old_no_change_after_pim": f0["no_change_after_pim"],
            "new_no_change_after_pim": f1["no_change_after_pim"],
            "old_candidates_any_hit": f0["delivered_any_hit"],
            "new_candidates_any_hit": f1["delivered_any_hit"],
        }
        rows.append(row)
        if potential:
            both_not_potential.append(row)
    return rows, both_not_potential


def summarize_pim_pair(rows, both_not_potential, mode):
    def ids(rs): return [r["sample_id"] for r in rs]
    removed = [r for r in rows if r["pair_category"] == "old_called_new_not"]
    added = [r for r in rows if r["pair_category"] == "old_not_new_called"]
    both = [r for r in rows if r["pair_category"] == "both_called"]
    both_not = [r for r in rows if r["pair_category"] == "both_not_called"]
    # outcome score delta based on correctness count (deep max 2, fast max 1)
    def improved(rs): return [r for r in rs if r["outcome_change_score"] > 0]
    def worsened(rs): return [r for r in rs if r["outcome_change_score"] < 0]
    def same_outcome(rs): return [r for r in rs if r["outcome_change_score"] == 0]
    return {
        "n_samples": len(rows),
        "counts": {
            "removed": len(removed), "added": len(added),
            "both_called": len(both), "both_not_called": len(both_not),
            "both_not_called_offline_potential": len(both_not_potential),
        },
        "removed": {
            "sample_ids": ids(removed),
            "outcome_improved_n": len(improved(removed)),
            "outcome_worsened_n": len(worsened(removed)),
            "outcome_same_n": len(same_outcome(removed)),
            "no_change_after_pim_old_n": sum(1 for r in removed if r["old_no_change_after_pim"] is True),
            "old_no_clear_suspicion_n": sum(1 for r in removed if r["old_pim_no_clear_suspicion"]),
            "old_own_gt_hit_n": sum(1 for r in removed if r["old_own_gt_hit"]),
            "old_offline_pim_hit_gt_n": sum(1 for r in removed if r["offline_pim_hit_gt"]),
            "possible_loss_n": sum(1 for r in removed if r["old_own_gt_hit"] or (r["offline_pim_hit_gt"] and r["outcome_change_score"] < 0)),
            "likely_redundant_n": sum(1 for r in removed if (r["old_no_change_after_pim"] is True or r["outcome_change_score"] >= 0) and not r["old_own_gt_hit"]),
        },
        "added": {
            "sample_ids": ids(added),
            "outcome_improved_n": len(improved(added)),
            "outcome_worsened_n": len(worsened(added)),
            "outcome_same_n": len(same_outcome(added)),
            "new_own_gt_hit_n": sum(1 for r in added if r["new_own_gt_hit"]),
            "new_same_region_n": sum(1 for r in added if r["new_pim_same_region"]),
            "new_diff_region_n": sum(1 for r in added if r["new_pim_diff_region"]),
            "new_valid_negative_n": sum(1 for r in added if r["new_valid_negative"]),
            "new_no_clear_suspicion_n": sum(1 for r in added if r["new_pim_no_clear_suspicion"]),
            "new_after_sufficient_trufor_n": sum(1 for r in added if r["new_pim_after_sufficient_trufor"]),
            "solved_clear_doubt_n": len(improved(added)),
        },
        "both_called": {
            "sample_ids": ids(both),
            "outcome_improved_n": len(improved(both)),
            "outcome_worsened_n": len(worsened(both)),
            "outcome_same_n": len(same_outcome(both)),
            "same_region_old_n": sum(1 for r in both if r["old_pim_same_region"]),
            "same_region_new_n": sum(1 for r in both if r["new_pim_same_region"]),
            "no_change_old_n": sum(1 for r in both if r["old_no_change_after_pim"] is True),
            "no_change_new_n": sum(1 for r in both if r["new_no_change_after_pim"] is True),
        },
        "both_not_offline": {
            "sample_ids": ids(both_not_potential),
            "with_model_missed_new": sum(1 for r in both_not_potential
                                         if r["new_overall_correct"] is False
                                         or (mode == "deep" and r["new_local_correct"] is False)),
            "note": "offline PIM cache only; model did not see this evidence",
        },
    }


def engineering_issue_rows(feats, truth, paired_pim):
    rows = []
    def add(**kw):
        rows.append(kw)
    all_f = [f for arm in ARMS for f in feats[arm].values()]
    # 1 same-region citation false positive / 51724
    sr_cases = []
    for arm in ARMS:
        for sid, f in feats[arm].items():
            for d in f["same_region_defects"]:
                txt = str(d.get("sentence") or "") + " " + str(d.get("why") or "")
                if re.search(r"同区可靠性|PIM未|不能否定|未在该区域|不否定.*独立证据", txt):
                    sr_cases.append({"arm": arm, "sample_id": sid, "kind": d.get("kind"),
                                     "sentence": d.get("sentence"), "why": d.get("why")})
    sr_ids = sorted({(x["arm"], x["sample_id"]) for x in sr_cases})
    add(issue_id="ENG-01", issue_group="existing_known_issue", title="51724 authentic 同区引用校验误判（“同区可靠性”+双专家名称/未调用PIM负向句）",
        observed_in_14198=bool(sr_cases), arms_affected="B1" if sr_cases else "",
        subset="orig16", count=len(sr_cases), sample_ids=";".join(f"{a}:{s}" for a, s in sr_ids),
        evidence=f"same_region_citation defects matching 同区可靠性/PIM未/不能否定: {len(sr_cases)}",
        example_excerpt=(sr_cases[0]["sentence"][:500] if sr_cases else ""),
        severity="high", component="state_machine/controller.py evidence_check/same_region validator",
        next_step_14199="在 §14.199 优先复核 51724 authentic，区分“同区可靠性”字段与双专家共同支持；本轮只记录不修复",
        source_ref="docs/development/12.24.21.48.md §7; KNOWN_ISSUES §BD")
    # 2 reverse logic overall Fake -> local Tampered
    rev_cases = []
    for arm in ARMS:
        for sid, f in feats[arm].items():
            if f["truth_overall"] == "Fake" and f["truth_local"] == "Not tampered" \
                    and f["formal_local"] == "Tampered":
                rev_cases.append({"arm": arm, "sample_id": sid,
                                  "formal": f"{f['formal_overall']}/{f['formal_local']}",
                                  "report": f["report"][:300]})
    rev_ids = sorted({(x["arm"], x["sample_id"]) for x in rev_cases})
    add(issue_id="ENG-02", issue_group="existing_known_issue",
        title="总体 Fake 被错误推导/伴随为局部 Tampered（含 303 Midjourney 反向逻辑）",
        observed_in_14198=bool(rev_cases), arms_affected=";".join(sorted({x["arm"] for x in rev_cases})),
        subset="orig60/cross80", count=len(rev_cases),
        sample_ids=";".join(f"{a}:{s}" for a, s in rev_ids),
        evidence=f"truth Fake/Not tampered but formal local Tampered: {len(rev_cases)} arm-sample rows",
        example_excerpt=(rev_cases[0]["report"] if rev_cases else ""),
        severity="high", component="prompt/controller label semantics",
        next_step_14199="检查总体 Fake 与局部 Tampered 的推理绑定/提示与校验边界；不新增规则，仅审计",
        source_ref="docs/development/12.24.21.48.md §7.2")
    # 3 medium/low reliability adoption/rejection
    med_wrong = []
    med_reject = []
    for arm in ("B0", "B1"):
        for sid, f in feats[arm].items():
            for c in f["candidates"]:
                if c["outcome_class"] == "wrong_adoption" and c["lower_reliability"]:
                    med_wrong.append({"arm": arm, "sample_id": sid, "candidate_id": c["candidate_id"],
                                      "mean": c["mean_response"], "rel": c["reliability"],
                                      "bbox": c["bbox"]})
                if c["outcome_class"] == "strong_hit_rejected":
                    med_reject.append({"arm": arm, "sample_id": sid, "candidate_id": c["candidate_id"],
                                       "mean": c["mean_response"], "rel": c["reliability"]})
    add(issue_id="ENG-03", issue_group="existing_known_issue",
        title="中低可靠性局部证据的错误采纳或错误否决",
        observed_in_14198=bool(med_wrong or med_reject),
        arms_affected="B0;B1", subset="orig60/cross80",
        count=len(med_wrong) + len(med_reject),
        sample_ids=";".join(sorted({f"{x['arm']}:{x['sample_id']}" for x in med_wrong + med_reject})),
        evidence=f"lower-reliability wrong adoptions={len(med_wrong)}; strong-onGT rejections={len(med_reject)}",
        example_excerpt=str((med_wrong + med_reject)[:2]),
        severity="high", component="evidence semantics/prompt/model",
        next_step_14199="结合 9 层采纳专项决定是否需要语义/规则修补，不在本轮改",
        source_ref="docs/development/12.24.21.48.md §7.3")
    # 4 strong evidence rejected by natural visual explanation
    sv_cases = []
    for arm in ("B0", "B1"):
        for sid, f in feats[arm].items():
            if f["strong_hit_rejected_image"] and f["natural_visual_rejection"]:
                sv_cases.append({"arm": arm, "sample_id": sid,
                                 "report": f["report"][:250],
                                 "strong_candidates": [c["candidate_id"] for c in f["candidates"]
                                                       if c["outcome_class"] == "strong_hit_rejected"]})
    add(issue_id="ENG-04", issue_group="existing_known_issue",
        title="高强度候选/证据仍被自然视觉解释排除",
        observed_in_14198=bool(sv_cases),
        arms_affected=";".join(sorted({x["arm"] for x in sv_cases})),
        subset="orig60/cross80", count=len(sv_cases),
        sample_ids=";".join(sorted({f"{x['arm']}:{x['sample_id']}" for x in sv_cases})),
        evidence=f"strong-onGT rejected + natural visual rejection heuristic: {len(sv_cases)}",
        example_excerpt=(sv_cases[0]["report"] if sv_cases else ""),
        severity="high", component="prompt evidence adoption/visual explanation",
        next_step_14199="审计强证据自然解释的提示边界与反证要求，不在本轮改",
        source_ref="docs/development/12.24.21.48.md §7.4")
    # 5 tool available claimed unavailable/budget
    tc = []
    for arm in ARMS:
        for sid, f in feats[arm].items():
            if f["available_claimed_unavailable_heuristic"]:
                tc.append({"arm": arm, "sample_id": sid,
                           "order": "+".join(f["executed_order"]),
                           "budget_exhausted": f["budget_exhausted"],
                           "excerpt": (f["reasoning"] or f["report"])[:300]})
    add(issue_id="ENG-05", issue_group="existing_known_issue",
        title="工具实际可用但模型声称预算不足/无法调用（启发式筛查）",
        observed_in_14198=bool(tc), arms_affected=";".join(sorted({x["arm"] for x in tc})),
        subset="orig60/cross80", count=len(tc),
        sample_ids=";".join(sorted({f"{x['arm']}:{x['sample_id']}" for x in tc})),
        evidence=f"heuristic regex matches={len(tc)}; need manual §14.199 verification of false-positive heuristics",
        example_excerpt=(tc[0]["excerpt"] if tc else ""),
        severity="medium", component="model prompt/controller permission wording",
        next_step_14199="逐条复核命中样本并区分真实权限误述与启发式误报",
        source_ref="docs/development/12.24.21.48.md §7.5")
    # 6 fast many format retries + 7 prompt length
    fr = {}
    for arm in ("A0", "A1"):
        vals = [f["format_retries"] for f in feats[arm].values()]
        fr[arm] = {"total": sum(vals), "mean": round(statistics.mean(vals), 3) if vals else None,
                   "max": max(vals) if vals else None,
                   "samples": sorted([(f["sample_id"], f["format_retries"]) for f in feats[arm].values()
                                      if f["format_retries"] > 0], key=lambda x: -x[1])[:15]}
    add(issue_id="ENG-06", issue_group="existing_known_issue",
        title="快判大量格式重试仍然存在",
        observed_in_14198=(fr["A0"]["total"] + fr["A1"]["total"]) > 0,
        arms_affected="A0;A1", subset="orig60/cross80",
        count=fr["A0"]["total"] + fr["A1"]["total"],
        sample_ids=";".join(f"{a}:{s[0]}" for a in ("A0", "A1") for s in fr[a]["samples"][:5]),
        evidence=f"A0 retries total/mean/max={fr['A0']['total']}/{fr['A0']['mean']}/{fr['A0']['max']}; A1={fr['A1']['total']}/{fr['A1']['mean']}/{fr['A1']['max']}",
        example_excerpt=str(fr["A1"]["samples"][:3]),
        severity="medium", component="fast parser/prompt format",
        next_step_14199="结合格式诊断码进一步收敛格式重试，不改提示词本轮",
        source_ref="docs/development/12.24.21.48.md §7.6")
    pbefore = C.PROMPT_HASHES["A0"]["chars"]; pafter = C.PROMPT_HASHES["A1"]["chars"]
    add(issue_id="ENG-07", issue_group="existing_known_issue",
        title="快判系统提示长度增加约 19.5%",
        observed_in_14198=True, arms_affected="A1", subset="all",
        count=pafter - pbefore,
        sample_ids="",
        evidence=f"chars baseline={pbefore}, new={pafter}, delta={pafter-pbefore} (+{(pafter-pbefore)/pbefore*100:.2f}%)",
        example_excerpt="fast_system_prompt hash 7d4bfa117fab7a84 -> bbe0e3e86fce3431",
        severity="low", component="mllm/message_builder.py fast system prompt",
        next_step_14199="在版本冻结时评估是否压缩重复语义；本轮保持冻结",
        source_ref="docs/development/12.24.21.48.md §7.7")
    # 8 deep truncation
    trunc = {}
    for arm in ("B0", "B1"):
        vals = [f["truncated_calls"] for f in feats[arm].values()]
        svals = [f["synthesis_truncated"] for f in feats[arm].values()]
        trunc[arm] = {"truncated_calls_total": sum(vals),
                      "samples": sorted([(f["sample_id"], f["truncated_calls"], f["synthesis_truncated"])
                                        for f in feats[arm].values()
                                        if f["truncated_calls"] or f["synthesis_truncated"]],
                                       key=lambda x: -(x[1] + int(x[2])))[:20],
                      "synthesis_truncated_n": sum(svals)}
    add(issue_id="ENG-08", issue_group="existing_known_issue",
        title="深判个别样本截断增加",
        observed_in_14198=trunc["B1"]["truncated_calls_total"] > trunc["B0"]["truncated_calls_total"],
        arms_affected="B0;B1", subset="orig60/cross80",
        count=trunc["B1"]["truncated_calls_total"],
        sample_ids=";".join(f"{a}:{x[0]}" for a in ("B0", "B1") for x in trunc[a]["samples"][:8]),
        evidence=f"B0 truncated={trunc['B0']['truncated_calls_total']} synth_trunc={trunc['B0']['synthesis_truncated_n']}; B1 truncated={trunc['B1']['truncated_calls_total']} synth_trunc={trunc['B1']['synthesis_truncated_n']}",
        example_excerpt=str(trunc["B1"]["samples"][:5]),
        severity="medium", component="deep generation budget/format",
        next_step_14199="核对截断样本是否为预算/格式问题并决定修复；本轮不改预算",
        source_ref="docs/development/12.24.21.48.md §7.8")
    # 9 PIM routing/value
    pfast = paired_pim["fast"]; pdeep = paired_pim["deep"]
    add(issue_id="ENG-09", issue_group="existing_known_issue",
        title="PIM 未在真正疑点调用或不必要调用（四类配对）",
        observed_in_14198=True, arms_affected="A0;A1;B0;B1", subset="all140",
        count=pdeep["counts"]["removed"] + pdeep["counts"]["added"] + pfast["counts"]["removed"] + pfast["counts"]["added"],
        sample_ids=";".join(sorted(set(
            pdeep["removed"]["sample_ids"] + pdeep["added"]["sample_ids"] +
            pfast["removed"]["sample_ids"] + pfast["added"]["sample_ids"]))[:40]),
        evidence=f"fast paired removed/added/both/both_not={pfast['counts']}; deep={pdeep['counts']}; deep removed own_gt_hit={pdeep['removed']['old_own_gt_hit_n']}, added improved={pdeep['added']['outcome_improved_n']}, both_not_offline_potential={pdeep['both_not_offline']['sample_ids']}",
        example_excerpt="offline potential list is reference only; model did not see uncalled cache evidence",
        severity="medium", component="PIM routing/prompt/controller",
        next_step_14199="评估是否保留 PIM 路由语义；勿把离线潜在命中当作因果收益",
        source_ref="docs/development/12.24.21.48.md §7.9")
    # formal system failures (validation/correction failure) observed in 14198
    sf_cases = []
    for arm in ARMS:
        for sid, f in feats[arm].items():
            if f["overall_system_failure"] or f["local_system_failure"]:
                sf_cases.append({
                    "arm": arm, "sample_id": sid,
                    "raw": f"{f['raw_overall']}/{f['raw_local']}",
                    "reason": f["final_status"].get("failure_reason"),
                    "category": f["final_status"].get("failure_category"),
                    "evidence_kinds": f["evidence_defect_kinds"],
                    "vv_fail_reasons": f["vv_fail_reasons"],
                })
    add(issue_id="ENG-13", issue_group="observed_14198_formal_failure",
        title="正式有效裁决系统失败（校验/纠正失败，fast correction_evidence_reference_failed 等）",
        observed_in_14198=bool(sf_cases),
        arms_affected=";".join(sorted({x["arm"] for x in sf_cases})),
        subset="orig60/cross80", count=len(sf_cases),
        sample_ids=";".join(f"{x['arm']}:{x['sample_id']}" for x in sf_cases[:60]),
        evidence="formal system failure kept in denominator and raw verdict shown separately; " +
                 str(dict(collections.Counter((x["arm"], x["category"], x["reason"]) for x in sf_cases))),
        example_excerpt=str(sf_cases[:3]),
        severity="high", component="state_machine/controller validation_pipeline / evidence_check / correction",
        next_step_14199="逐一审计系统失败根因（如 fast evidence_reference_failed、same_region_citation），区分真实事实校验与误判",
        source_ref="docs/development/12.24.21.48.md §7.10, §8/§9; CONTROLLER_AUDIT §19–§20")
    # 10+ legacy issues from prior audit docs
    # report prefix / old compat fields observed
    prefix_cases = []
    for arm in ARMS:
        for sid, f in feats[arm].items():
            if "工具状态：" in (f["report"] or ""):
                prefix_cases.append(f"{arm}:{sid}")
    add(issue_id="ENG-10", issue_group="legacy_CONTROLLER_AUDIT",
        title="历史报告兼容前缀/旧口径字段在基线轨迹残留（观测）",
        observed_in_14198=bool(prefix_cases), arms_affected=";".join(sorted({x.split(':')[0] for x in prefix_cases})),
        subset="all", count=len(prefix_cases), sample_ids=";".join(prefix_cases[:20]),
        evidence=f"report contains 工具状态： in {len(prefix_cases)} arm-samples (历史基线/兼容字段观测)",
        example_excerpt="",
        severity="low", component="report compatibility fields",
        next_step_14199="统一冻结旧兼容字段口径并加回归测试",
        source_ref="CONTROLLER_AUDIT.md §19–§20; KNOWN_ISSUES §BD")
    add(issue_id="ENG-11", issue_group="legacy_CONTROLLER_AUDIT",
        title="PIM token 合并候选语义与自有候选边界仍需最终审计",
        observed_in_14198=True, arms_affected="B0;B1", subset="all",
        count=sum(1 for arm in ("B0", "B1") for f in feats[arm].values()
                  if f["pim_called"] and f["pim_own_candidate_count"] >= 0),
        sample_ids=";".join(sorted({sid for arm in ("B0", "B1") for sid, f in feats[arm].items()
                                    if f["pim_called"]})[:20]),
        evidence="PIM calls emit candidate_regions with sources=trufor/pim; own vs merged attribution must stay explicit in §14.199 audit",
        example_excerpt="",
        severity="medium", component="state_machine/evidence_tokenizer.py/controller.py",
        next_step_14199="按 P-02/P-05/F-5 复核 PIM token 自有候选/合并候选语义与可靠性缺省说明",
        source_ref="CONTROLLER_AUDIT.md §19–§20; KNOWN_ISSUES §BD")
    add(issue_id="ENG-12", issue_group="legacy_CONTROLLER_AUDIT",
        title="旧版遗留路径/重复状态与提示词常量仍待 §14.199 统一审计",
        observed_in_14198=True, arms_affected="all", subset="all", count=None,
        sample_ids="",
        evidence="见 CONTROLLER_AUDIT.md 遗留 P-02/P-04/P-05/P-07/P-16 及 prompt 常量重复（相互印证/共同支持等）；本轮保持 §14.197 运行时不变",
        example_excerpt="",
        severity="medium", component="controller/message_builder legacy paths",
        next_step_14199="逐项列入控制器权限与职责对照表，优先处理影响评测正确性的 C 类问题",
        source_ref="CONTROLLER_AUDIT.md §19–§20; KNOWN_ISSUES §BD")
    return rows


def write_remaining_errors(feats, truth, subsets, paired_out, meta):
    def gf(arm, sid):
        return feats.get(arm, {}).get(sid)
    lines = ["# §14.198 剩余错误与逐图归因", "",
             f"- 生成时间：{now()}",
             "- 口径：正式有效裁决（deep formal valid；fast formal valid）为主，raw 同时列出；CORD 为观察样本，不计入标签分子分母。",
             "- 归因 A–J 为基于轨迹/候选/文本/离线缓存的启发式多标签；不能仅凭最终结果反推单一错误。", ""]
    # summary tables
    lines += ["## 一、剩余错误概览（正式有效裁决）", "",
              "| 子集 | 组 | 总体正确/正确率 | 总体错误 | 弃权 | 系统失败 | 局部正确/局部F1 | 真图FP | 局部FP | 局部FN | 定位命中 | 备注 |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for sname in ("orig16", "orig_remaining44", "orig60", "cross12",
                  "cross_remaining68_valid64", "cross80_valid76", "merged_valid136"):
        ids = subsets[sname]
        lf = labeled_feats(feats.get("A1", {}), ids)
        ld = labeled_feats(feats.get("B1", {}), ids)
        fm = X.fast_arm_metrics(lf) if lf else {k: None for k in ("overall_correct","overall_accuracy","overall_wrong","overall_abstain","overall_system_failure","real_fp")}
        dr = X.dual_metrics(X.build_dual_rows(ld, truth), iou_calculator=meta["iou_calc"]) if ld else {"system_formally_valid": {k: None for k in ("overall_correct","overall_accuracy","overall_error","overall_abstain","overall_system_failure","local_correct","local_f1","real_fp","local_fp","local_fn","loc_hit_n","edited_n")}}
        dv = dr["system_formally_valid"]
        lines.append(f"| {sname} | A1 fast | {fm['overall_correct']}/{fm['overall_accuracy']} | "
                     f"{fm['overall_wrong']} | {fm['overall_abstain']} | {fm['overall_system_failure']} | "
                     f"- | {fm['real_fp']} | - | - | - | |")
        lines.append(f"| {sname} | B1 deep | {dv['overall_correct']}/{dv['overall_accuracy']} | "
                     f"{dv['overall_error']} | {dv['overall_abstain']} | {dv['overall_system_failure']} | "
                     f"{dv['local_correct']}/{dv['local_f1']} | {dv['real_fp']} | {dv['local_fp']} | "
                     f"{dv['local_fn']} | {dv['loc_hit_n']}/{dv['edited_n']} | |")
    lines += ["", "## 二、A1 快判剩余错误逐样本", ""]
    cols = ["set_group", "dataset", "sample_id", "truth", "formal", "raw", "order", "trufor_score",
            "attribution", "report_excerpt"]
    for sname in ("orig60", "cross80_valid76", "merged_valid136"):
        ids = [sid for sid in subsets[sname]
               if gf("A1", sid) and gf("A1", sid)["truth_overall"] and gf("A1", sid)["truth_local"]]
        errs = [gf("A1", sid) for sid in ids
                if not (gf("A1", sid)["formal_overall"] == gf("A1", sid)["truth_overall"]
                        and not gf("A1", sid)["overall_system_failure"])]
        lines += [f"### {sname}（剩余 {len(errs)} 条非正确）", "",
                  "| " + " | ".join(cols) + " |",
                  "| " + " | ".join("---" for _ in cols) + " |"]
        for f in errs:
            lines.append("| " + " | ".join([
                str(f["set_group"]), str(f["dataset"]), str(f["sample_id"]),
                f"{f['truth_overall']}/{f['truth_local']}",
                str(f["formal_overall"]), str(f["raw_overall"]),
                "->".join(f["executed_order"]) or "-",
                str(round(f["trufor_score"], 4) if isinstance(f["trufor_score"], (int, float)) else ""),
                ",".join(f["attribution_categories"]) or "-",
                (f["report"] or "").replace("|", " ").replace("\n", " ")[:160]
            ]) + " |")
        lines.append("")
    lines += ["## 三、B1 深判剩余总体错误逐样本", ""]
    for sname in ("orig60", "cross80_valid76", "merged_valid136"):
        ids = [sid for sid in subsets[sname]
               if gf("B1", sid) and gf("B1", sid)["truth_overall"] and gf("B1", sid)["truth_local"]]
        errs = [gf("B1", sid) for sid in ids
                if not (gf("B1", sid)["formal_overall"] == gf("B1", sid)["truth_overall"]
                        and not gf("B1", sid)["overall_system_failure"])]
        lines += [f"### {sname}（总体剩余 {len(errs)} 条非正确）", "",
                  "| set_group | dataset | sample_id | truth | formal | raw | order | trufor_score | local | loc_hit | attribution | report_excerpt |",
                  "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for f in errs:
            lines.append("| " + " | ".join([
                str(f["set_group"]), str(f["dataset"]), str(f["sample_id"]),
                f"{f['truth_overall']}/{f['truth_local']}",
                f"{f['formal_overall']}/{f['formal_local']}",
                f"{f['raw_overall']}/{f['raw_local']}",
                "->".join(f["executed_order"]) or "-",
                str(round(f["trufor_score"], 4) if isinstance(f["trufor_score"], (int, float)) else ""),
                str(f["formal_local"]),
                str(bool(f["val_loc_hit"])),
                ",".join(f["attribution_categories"]) or "-",
                (f["report"] or "").replace("|", " ").replace("\n", " ")[:180]
            ]) + " |")
        lines.append("")
    lines += ["## 四、B1 深判局部错误/弃权与定位失败（编辑图漏检/未编辑图误报）", ""]
    for sname in ("orig60", "cross80_valid76", "merged_valid136"):
        ids = [sid for sid in subsets[sname]
               if gf("B1", sid) and gf("B1", sid)["truth_overall"] and gf("B1", sid)["truth_local"]]
        errs = []
        for sid in ids:
            f = gf("B1", sid)
            truth_l = f["truth_local"]
            bad = (truth_l == "Tampered" and f["formal_local"] != "Tampered") or \
                  (truth_l == "Not tampered" and f["formal_local"] == "Tampered")
            loc_miss = truth_l == "Tampered" and f["formal_local"] == "Tampered" and not f["val_loc_hit"]
            if bad or loc_miss:
                errs.append((f, bad, loc_miss))
        lines += [f"### {sname}（局部错误/定位失败 {len(errs)} 条）", "",
                  "| sample_id | dataset | truth | formal | loc | loc_hit | bbox_iou | mask_iou | order | attribution | report_excerpt |",
                  "|---|---|---|---|---|---|---|---|---|---|---|"]
        for f, bad, loc_miss in errs:
            lines.append("| " + " | ".join([
                str(f["sample_id"]), str(f["dataset"]),
                f"{f['truth_overall']}/{f['truth_local']}",
                f"{f['formal_overall']}/{f['formal_local']}",
                str(bool(f["formal_local"] == f["truth_local"] and not f["local_system_failure"])),
                str(bool(f["val_loc_hit"])),
                str(round(f["val_iou_bbox"], 3) if isinstance(f["val_iou_bbox"], (int, float)) else ""),
                str(round(f["val_iou_mask"], 3) if isinstance(f["val_iou_mask"], (int, float)) else ""),
                "->".join(f["executed_order"]) or "-",
                ",".join(f["attribution_categories"]) or "-",
                (f["report"] or "").replace("|", " ").replace("\n", " ")[:160]
            ]) + " |")
        lines.append("")
    # change summary
    lines += ["## 五、B0→B1 / A0→A1 变化样本归因（新增错误、修复、弃权、定位变化）", ""]
    for comp in ("fast_A0_A1", "deep_B0_B1"):
        ids = subsets["merged_valid136"]
        old_arm, new_arm = ("A0", "A1") if comp.startswith("fast") else ("B0", "B1")
        lines += [f"### {comp}", "",
                  "| sample_id | set | dataset | truth | old | new | category_old | category_new | change_flag |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for sid in ids:
            f0 = gf(old_arm, sid); f1 = gf(new_arm, sid)
            if not f0 or not f1:
                continue
            test_o = f0["formal_overall"] != f1["formal_overall"]
            test_l = (comp.startswith("deep") and f0["formal_local"] != f1["formal_local"])
            if not (test_o or test_l):
                continue
            lines.append("| " + " | ".join([
                sid, str(f1["set_group"]), str(f1["dataset"]),
                f"{f1['truth_overall']}/{f1['truth_local']}",
                f"{f0['formal_overall']}/{f0['formal_local']}",
                f"{f1['formal_overall']}/{f1['formal_local']}",
                ",".join(f0["attribution_categories"]) or "-",
                ",".join(f1["attribution_categories"]) or "-",
                ("overall" if test_o else "") + ("+local" if test_l else "")
            ]) + " |")
        lines.append("")
    (OUT / "remaining_errors.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--allow-missing", action="store_true")
    ap.add_argument("--bootstrap", type=int, default=2000)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    truth = X.load_truth()
    prov = X.load_provenance_rows()
    entries = C.load_all_arm_records(include_new=True)
    feats, missing, aux = X.extract_all(truth, entries)
    validation = verify_new_runs(truth, feats, entries, args.allow_missing)
    if missing and not args.allow_missing:
        raise SystemExit(f"Missing arm records: {missing}")
    subsets = make_subsets(truth)
    iou_calc = X.iou_row_calc_factory(truth)
    gdefs = group_defs()
    subset_summaries = {}
    paired_stats = {}
    for sname, ids in subsets.items():
        all_labeled = {sid for sid in ids if truth[sid]["truth_overall"] and truth[sid]["truth_local"]}
        if missing and any(sid in set(v) for v in missing.values() for sid in ids):
            # allow partial only for testing: compute if all arms available for labeled rows
            pass
        sub = {
            "n_all": len(ids), "n_labeled": len(all_labeled),
            "n_observation_only": len(ids) - len(all_labeled),
            "task_sets": dict(collections.Counter(truth[s]["task_set"] for s in ids)),
            "fast": {}, "deep": {},
        }
        for arm in ("A0", "A1"):
            af = all_feats(feats[arm], ids)
            if not af:
                continue
            fm = X.fast_arm_metrics(af)
            fm["cost"] = X.cost_arm_metrics(af)
            fm["batch_runtime"] = batch_runtime_for_feats(af, truth)
            fm["pim_arm"] = fast_pim_summary(af)
            fm["trufor_score_bands"] = X.trufor_score_band_stats(af, arm, "fast")
            fm["by_dataset"] = X.by_dataset_stats(af, "fast")
            sub["fast"][arm] = fm
        for arm in ("B0", "B1"):
            af = all_feats(feats[arm], ids)
            if not af:
                continue
            dm = X.deep_arm_metrics(af, truth, iou_calc, gdefs)
            dm["cost"] = X.cost_arm_metrics(af)
            dm["batch_runtime"] = batch_runtime_for_feats(af, truth)
            dm["adoption"] = X.adoption_stats_from_feats(
                {sid: f for sid, f in af.items() if f["truth_overall"] and f["truth_local"]}, arm)
            other_arm = "B1" if arm == "B0" else "B0"
            other_f = all_feats(feats[other_arm], ids)
            dm["layers_primary"] = X.layer_stats(
                {sid: f for sid, f in af.items() if f["truth_overall"] and f["truth_local"]},
                arm, other_f)
            # membership (multi-label) stats
            mem_stats = {}
            for lid in range(1, 10):
                members = {sid: f for sid, f in af.items()
                           if f["truth_overall"] and f["truth_local"]
                           and lid in f["layer_membership_ids"]}
                st = X.adoption_stats_from_feats(members, arm)
                st.update({"layer_id": lid, "layer_label": X.LAYER_SHORT[lid],
                           "definition": X.LAYER_DEFS[lid], "image_n": len(members)})
                mem_stats[str(lid)] = st
            dm["layers_membership"] = mem_stats
            dm["trufor_score_bands"] = X.trufor_score_band_stats(af, arm, "deep")
            dm["by_dataset"] = X.by_dataset_stats(af, "deep")
            sub["deep"][arm] = dm
        subset_summaries[sname] = sub
        # paired stats
        ps = {}
        if all_feats(feats["A0"], ids) and all_feats(feats["A1"], ids):
            ps["fast_A0_A1"] = paired_statistics(
                feats["A0"], feats["A1"], ids, "fast", truth, B=args.bootstrap)
        if all_feats(feats["B0"], ids) and all_feats(feats["B1"], ids):
            ps["deep_B0_B1"] = paired_statistics(
                feats["B0"], feats["B1"], ids, "deep", truth, B=args.bootstrap)
        paired_stats[sname] = ps

    # ---------------- CSV outputs ----------------
    # per_image.csv (560 rows)
    per_cols = [
        "arm", "mode", "sample_id", "task_set", "set_group", "dataset", "truth_overall",
        "truth_local", "score_primary", "reused", "source_label", "raw_overall", "raw_local",
        "formal_overall", "formal_local", "overall_correct", "local_correct",
        "overall_system_failure", "local_system_failure", "executed_order", "expert_calls",
        "model_turns", "model_call_attempts", "format_retries", "truncated_calls",
        "pim_called", "pim_roles", "trufor_called", "trufor_score", "probe_score",
        "layer_primary_id", "layer_primary_label", "candidate_count", "strong_on_gt_image",
        "strong_on_gt_adopted_image", "any_wrong_adoption", "any_correct_adoption",
        "val_loc_hit", "val_iou_bbox", "val_iou_mask", "elapsed_s", "input_tokens",
        "generated_tokens", "visual_tokens", "synthesis_status", "evidence_check_status",
        "vv_status", "attribution_categories", "attribution_primary", "report", "synthesis",
    ]
    per_rows = []
    for arm in ARMS:
        for sid in truth:
            f = feats[arm].get(sid)
            if not f:
                continue
            row = {}
            for k in per_cols:
                if k == "mode":
                    row[k] = C.ARM_META[arm]["mode"]
                elif k == "reused":
                    row[k] = f["reused"]
                elif k == "executed_order":
                    row[k] = "->".join(f["executed_order"])
                elif k == "pim_roles":
                    row[k] = "+".join(f["pim_roles"])
                elif k == "attribution_categories":
                    row[k] = "|".join(f["attribution_categories"])
                elif k == "attribution_primary":
                    row[k] = f["attribution_categories"][0] if f["attribution_categories"] else ""
                elif k == "candidate_count":
                    row[k] = f["candidate_count"]
                elif k == "val_loc_hit":
                    row[k] = f["val_loc_hit"]
                elif k == "val_iou_bbox":
                    row[k] = f["val_iou_bbox"]
                elif k == "val_iou_mask":
                    row[k] = f["val_iou_mask"]
                elif k in f:
                    row[k] = f[k]
                else:
                    row[k] = ""
            per_rows.append(row)
    write_csv(OUT / "per_image.csv", per_rows, per_cols)

    # paired_changes.csv
    paired_rows = []
    for comp, old_arm, new_arm, mode in (("A0_A1_fast", "A0", "A1", "fast"),
                                          ("B0_B1_deep", "B0", "B1", "deep")):
        for sid, s in truth.items():
            f0 = feats[old_arm].get(sid); f1 = feats[new_arm].get(sid)
            if not f0 or not f1:
                continue
            t_o = s["truth_overall"]; t_l = s["truth_local"]
            # overall transition
            def state(f, dim):
                if not (t_o and t_l):
                    return "unlabeled"
                if dim == "overall":
                    if f["overall_system_failure"]: return "system_failure"
                    if f["formal_overall"] == "Uncertain": return "uncertain"
                    return "correct" if f["formal_overall"] == t_o else "wrong"
                else:
                    if f["local_system_failure"]: return "system_failure"
                    if f["formal_local"] == "Uncertain": return "uncertain"
                    return "correct" if f["formal_local"] == t_l else "wrong"
            oo0, oo1 = state(f0, "overall"), state(f1, "overall")
            ll0, ll1 = (state(f0, "local"), state(f1, "local")) if mode == "deep" else ("na", "na")
            changed_o = f0["formal_overall"] != f1["formal_overall"]
            changed_l = (f0["formal_local"] != f1["formal_local"]) if mode == "deep" else None
            row = {
                "comparison": comp, "sample_id": sid, "task_set": s["task_set"],
                "set_group": s["set_group"], "dataset": s["dataset"],
                "truth_overall": t_o, "truth_local": t_l, "score_primary": s["score_primary"],
                "old_arm": old_arm, "new_arm": new_arm,
                "old_formal_overall": f0["formal_overall"], "new_formal_overall": f1["formal_overall"],
                "old_formal_local": f0["formal_local"] if mode == "deep" else "",
                "new_formal_local": f1["formal_local"] if mode == "deep" else "",
                "old_raw_overall": f0["raw_overall"], "new_raw_overall": f1["raw_overall"],
                "old_raw_local": f0["raw_local"] if mode == "deep" else "",
                "new_raw_local": f1["raw_local"] if mode == "deep" else "",
                "overall_transition": f"{oo0}->{oo1}",
                "local_transition": f"{ll0}->{ll1}" if mode == "deep" else "",
                "overall_change_class": ("%s_to_%s" % (oo0, oo1)) if oo0 != oo1 else "unchanged",
                "local_change_class": (("%s_to_%s" % (ll0, ll1)) if ll0 != ll1 else "unchanged") if mode == "deep" else "",
                "overall_changed": changed_o, "local_changed": changed_l,
                "old_overall_correct": f0["overall_correct"], "new_overall_correct": f1["overall_correct"],
                "old_local_correct": f0["local_correct"] if mode == "deep" else "",
                "new_local_correct": f1["local_correct"] if mode == "deep" else "",
                "old_real_fp": bool(t_o == "Real" and f0["formal_overall"] == "Fake"),
                "new_real_fp": bool(t_o == "Real" and f1["formal_overall"] == "Fake"),
                "old_local_fp": bool(mode == "deep" and t_l == "Not tampered" and f0["formal_local"] == "Tampered"),
                "new_local_fp": bool(mode == "deep" and t_l == "Not tampered" and f1["formal_local"] == "Tampered"),
                "old_local_fn": bool(mode == "deep" and t_l == "Tampered" and f0["formal_local"] != "Tampered"),
                "new_local_fn": bool(mode == "deep" and t_l == "Tampered" and f1["formal_local"] != "Tampered"),
                "old_loc_hit": f0["val_loc_hit"] if mode == "deep" else "",
                "new_loc_hit": f1["val_loc_hit"] if mode == "deep" else "",
                "loc_hit_changed": bool(mode == "deep" and f0["val_loc_hit"] != f1["val_loc_hit"]),
                "old_executed_order": "->".join(f0["executed_order"]),
                "new_executed_order": "->".join(f1["executed_order"]),
                "old_expert_calls": f0["expert_calls"], "new_expert_calls": f1["expert_calls"],
                "old_pim_roles": "+".join(f0["pim_roles"]), "new_pim_roles": "+".join(f1["pim_roles"]),
                "pim_call_change": ("added" if f1["pim_called"] and not f0["pim_called"] else
                                    "removed" if f0["pim_called"] and not f1["pim_called"] else
                                    "both" if f0["pim_called"] and f1["pim_called"] else "none"),
                "old_trufor_score": f0["trufor_score"], "new_trufor_score": f1["trufor_score"],
                "old_layer_primary": f0["layer_primary_id"] if mode == "deep" else "",
                "new_layer_primary": f1["layer_primary_id"] if mode == "deep" else "",
                "old_candidate_count": f0["candidate_count"] if mode == "deep" else "",
                "new_candidate_count": f1["candidate_count"] if mode == "deep" else "",
                "new_strong_hit_rejected": f1["strong_hit_rejected_image"] if mode == "deep" else "",
                "new_wrong_adoption": f1["any_wrong_adoption"] if mode == "deep" else "",
                "new_visual_rejection": f1["natural_visual_rejection"],
                "new_validation_failed": bool(f1["vv_status"] == "failed" or f1["evidence_check_status"] == "failed"),
                "old_validation_failed": bool(f0["vv_status"] == "failed" or f0["evidence_check_status"] == "failed"),
                "new_attribution_categories": "|".join(f1["attribution_categories"]),
                "old_attribution_categories": "|".join(f0["attribution_categories"]),
                "new_primary_attribution": f1["attribution_categories"][0] if f1["attribution_categories"] else "",
                "flag_overall_correct_local_wrong_new": bool(
                    mode == "deep" and f1["overall_correct"] and not f1["local_correct"]),
                "flag_local_correct_loc_miss_new": bool(
                    mode == "deep" and t_l == "Tampered" and f1["formal_local"] == "Tampered"
                    and not f1["val_loc_hit"]),
                "flag_loc_hit_label_not_adopted_new": bool(
                    mode == "deep" and t_l == "Tampered"
                    and (f1["val_loc_hit"] or f1["delivered_any_hit"] or f1["pim_own_gt_hit"])
                    and f1["formal_local"] != "Tampered"),
                "flag_mllm_cited_hit_label_not_adopted_new": bool(
                    mode == "deep" and t_l == "Tampered" and f1["val_loc_hit"]
                    and f1["formal_local"] != "Tampered"),
                "flag_expert_hit_label_not_adopted_new": bool(
                    mode == "deep" and t_l == "Tampered"
                    and (f1["delivered_any_hit"] or f1["pim_own_gt_hit"])
                    and f1["formal_local"] != "Tampered"),
                "flag_engineering_validation_failed_new": bool(
                    f1["vv_status"] == "failed" or f1["evidence_check_status"] == "failed"
                    or f1["overall_system_failure"]),
                "new_report": (f1["report"] or "").replace("\n", " ")[:500],
                "old_report": (f0["report"] or "").replace("\n", " ")[:500],
            }
            paired_rows.append(row)
    write_csv(OUT / "paired_changes.csv", paired_rows)

    # evidence_adoption.csv
    adoption_rows = []
    for arm in ("B0", "B1"):
        for sid, f in feats[arm].items():
            for c in f["candidates"]:
                cr = dict(c)
                cr.update({
                    "sample_truth_overall": f["truth_overall"],
                    "sample_truth_local": f["truth_local"],
                    "sample_score_primary": f["score_primary"],
                    "sample_natural_visual_rejection": f["natural_visual_rejection"],
                    "sample_final_overall": f["formal_overall"],
                    "sample_final_local": f["formal_local"],
                    "sample_overall_correct": f["overall_correct"],
                    "sample_local_correct": f["local_correct"],
                    "sample_abstain_local": f["formal_local"] == "Uncertain",
                    "sample_system_failure": f["overall_system_failure"] or f["local_system_failure"],
                    "sample_pim_called": f["pim_called"],
                    "sample_trufor_called": f["trufor_called"],
                    "sample_expert_order": "->".join(f["executed_order"]),
                    "sample_reused": f["reused"],
                })
                adoption_rows.append(cr)
    add_fields = [
        "arm", "sample_id", "task_set", "set_group", "dataset", "truth_overall",
        "truth_local", "score_primary", "trufor_image_score", "layer_primary_id",
        "layer_primary_label", "layer_membership_ids", "candidate_id", "sources", "bbox",
        "mean_response", "reliability", "pim_region_response", "response_band",
        "reliability_band", "is_strong_candidate", "strength_basis",
        "gt_hit_bbox_ge_0.1", "gt_bbox_iou", "gt_mask_iou", "high_response_lower_reliability",
        "lower_reliability", "adopted_as_tampered", "cited_in_regions", "referenced_in_text",
        "outcome_class", "audit_outcome_class", "two_local_experts_same_region_support",
        "sample_natural_visual_rejection", "sample_final_overall", "sample_final_local",
        "sample_overall_correct", "sample_local_correct", "sample_abstain_local",
        "sample_system_failure", "sample_pim_called", "sample_trufor_called",
        "sample_expert_order", "sample_reused",
    ]
    write_csv(OUT / "evidence_adoption.csv", adoption_rows, add_fields)

    # stratified_summary.csv
    strat_rows = []
    for sname in ("orig16", "orig_remaining44", "orig60", "cross12",
                  "cross_remaining68_valid64", "cross80_valid76", "merged_valid136"):
        ids = subsets[sname]
        for arm in ("B0", "B1"):
            lf = labeled_feats(feats[arm], ids)
            other_f = all_feats(feats["B1" if arm == "B0" else "B0"], ids)
            layers = X.layer_stats(lf, arm, other_f)
            for lid in range(1, 10):
                st = layers[str(lid)]
                row = {"subset": sname, "arm": arm}
                row.update({k: v for k, v in st.items() if k != "sample_ids"})
                row["sample_ids"] = ";".join(st.get("sample_ids", [])[:40])
                strat_rows.append(row)
    write_csv(OUT / "stratified_summary.csv", strat_rows)

    # cost_comparison.csv
    cost_rows = []
    for sname in ("orig16", "orig_remaining44", "orig60", "cross12",
                  "cross_remaining68_valid64", "cross_remaining68_all68",
                  "cross80_valid76", "cross80_all80", "merged_valid136", "all140"):
        ids = subsets[sname]
        for arm in ARMS:
            af = all_feats(feats[arm], ids)
            if not af:
                continue
            c = X.cost_arm_metrics(af)
            br = batch_runtime_for_feats(af, truth)
            row = {"subset": sname, "arm": arm, "mode": C.ARM_META[arm]["mode"],
                   "n": c["n"], **{k: v for k, v in c.items() if k != "n"},
                   **{k: br[k] for k in ("batch_wall_new_s", "batch_wall_reused_s",
                                         "gpu_peak_vram_mb_max", "gpu_util_mean",
                                         "prefix_cache_hit_rate", "run_meta_failures",
                                         "oom_or_inference_failures")},
                   "wall_comparability": br["wall_note"],
                   "elapsed_provenance": ("mixed_reused_and_new" if any(
                       f["reused"] for f in af.values()) and any(not f["reused"] for f in af.values())
                       else "all_reused" if all(f["reused"] for f in af.values()) else "all_new")}
            cost_rows.append(row)
    write_csv(OUT / "cost_comparison.csv", cost_rows)

    # PIM CSV/JSON
    pim_inv = []
    for arm in ARMS:
        mode = C.ARM_META[arm]["mode"]
        for sid, f in feats[arm].items():
            if not f["pim_called"]:
                continue
            roles = f["pim_roles"] or ["unspecified"]
            triggers = f["pim_triggers"]
            details = f.get("pim_event_details") or []
            for i, role in enumerate(roles):
                det = details[i] if i < len(details) else {}
                pim_inv.append({
                    "mode": mode, "arm": arm, "sample_id": sid,
                    "task_set": f["task_set"], "set_group": f["set_group"],
                    "dataset": f["dataset"], "truth_overall": f["truth_overall"],
                    "truth_local": f["truth_local"], "call_index": i + 1,
                    "role": role, "trigger": det.get("trigger") or (triggers[i] if i < len(triggers) else ""),
                    "phase": det.get("phase"), "turn": det.get("turn"),
                    "requested_bbox": det.get("bbox"),
                    "has_own_response": f["pim_has_own_response"],
                    "own_candidate_count": f["pim_own_candidate_count"],
                    "own_best_response": f["pim_own_best_response"],
                    "own_gt_hit": f["pim_own_gt_hit"],
                    "new_correct_candidate": f["pim_new_correct_candidate"],
                    "same_region": f["pim_same_region"],
                    "diff_or_conflict": f["pim_diff_region"],
                    "no_clear_suspicion": f["pim_no_clear_suspicion"],
                    "after_sufficient_trufor": f["pim_after_sufficient_trufor"],
                    "valid_negative": f["pim_valid_negative"],
                    "call_after_first_verdict": f["pim_after_first_verdict"],
                    "no_change_after_pim": f["no_change_after_pim"],
                    "formal_overall": f["formal_overall"], "formal_local": f["formal_local"],
                    "overall_correct": f["overall_correct"], "local_correct": f["local_correct"],
                    "trufor_called": f["trufor_called"], "trufor_score": f["trufor_score"],
                    "executed_order": "->".join(f["executed_order"]),
                    "offline_pim_hit_gt": f["offline_pim_hit"],
                    "offline_pim_top1_hit_gt": f["offline_pim_top1_hit"],
                    "offline_pim_strong": f["offline_pim_strong"],
                    "offline_pim_max_response": f["offline_pim_max_response"],
                    "offline_evidence_visible_to_model": False,
                })
    write_csv(OUT / "pim_invocations.csv", pim_inv)

    pim_pairs = {}
    pim_rows = []
    for mode, old_arm, new_arm in (("fast", "A0", "A1"), ("deep", "B0", "B1")):
        rows, potential = pim_pair_rows(mode, old_arm, new_arm, feats, truth)
        pim_pairs[mode] = {
            "counts": summarize_pim_pair(rows, potential, mode)["counts"],
            "summary": summarize_pim_pair(rows, potential, mode),
            "lists": {
                "old_called_new_not": [r for r in rows if r["pair_category"] == "old_called_new_not"],
                "old_not_new_called": [r for r in rows if r["pair_category"] == "old_not_new_called"],
                "both_called": [r for r in rows if r["pair_category"] == "both_called"],
                "both_not_called_offline_potential": potential,
            },
        }
        pim_rows.extend(rows)
    pim_cols = [
        "mode", "sample_id", "task_set", "set_group", "dataset", "truth_overall",
        "truth_local", "score_primary", "pair_category", "old_pim_called", "new_pim_called",
        "old_pim_roles", "new_pim_roles", "old_pim_call_count", "new_pim_call_count",
        "old_own_gt_hit", "new_own_gt_hit", "old_pim_same_region", "new_pim_same_region",
        "old_pim_diff_region", "new_pim_diff_region", "old_pim_no_clear_suspicion",
        "new_pim_no_clear_suspicion", "old_pim_after_sufficient_trufor",
        "new_pim_after_sufficient_trufor", "old_valid_negative", "new_valid_negative",
        "old_formal_overall", "new_formal_overall", "old_formal_local", "new_formal_local",
        "old_overall_correct", "new_overall_correct", "old_local_correct", "new_local_correct",
        "old_correct_score", "new_correct_score", "outcome_change_score",
        "offline_pim_hit_gt", "offline_pim_top1_hit_gt", "offline_pim_strong",
        "offline_pim_max_response", "offline_potential_correct_supplement",
        "offline_evidence_visible_to_model", "old_no_change_after_pim", "new_no_change_after_pim",
    ]
    write_csv(OUT / "pim_contribution.csv", pim_rows, pim_cols)
    C.write_json(OUT / "pim_paired_lists.json", {
        "schema": "full_regression_14198_pim_paired_lists/1",
        "generated_at": now(),
        "note": "both_not_called_offline_potential is offline cache analysis only; MLLM did not see it",
        "modes": pim_pairs,
    })

    # engineering issues CSV
    eng = engineering_issue_rows(feats, truth, {"fast": pim_pairs["fast"]["summary"], "deep": pim_pairs["deep"]["summary"]})
    eng_cols = ["issue_id", "issue_group", "title", "observed_in_14198", "arms_affected",
                "subset", "count", "sample_ids", "evidence", "example_excerpt", "severity",
                "component", "next_step_14199", "source_ref"]
    write_csv(OUT / "engineering_issues.csv", eng, eng_cols)

    # summaries
    audit = C.jload(EXP / "reuse_audit.json", {})
    def subset_payload(names):
        out = {}
        for n in names:
            out[n] = subset_summaries[n]
        return out
    def paired_payload(names):
        return {n: paired_stats[n] for n in names}
    definitions = {
        "denominators": "orig60=60 labeled; cross80 all=80, labeled valid=76 (CORD4 observation only); merged_valid136=orig60+cross76; merged all140 includes CORD in run/cost only",
        "fast": "formal valid verdict from project_prediction; Uncertain=abstain; validation/format/runtime failure=system failure kept in denominator; precision/recall/F1 positive class=Fake; fast does not output local labels and is not penalized on deep local metrics",
        "deep": "dual_metrics raw/valid; local FN=all edited samples not formally Tampered (explicit wrong + Uncertain + system failure); confusion matrix exposes each; localization denominators all edited samples; loc_hit=bbox IoU>=0.1 existing rule",
        "layers": {str(k): v for k, v in X.LAYER_DEFS.items()},
        "layers_partition": "layers 1-6 and 9 form TruFor/no-TruFor strata with score rules; when PIM also called, primary partition uses 7 (same-region support) or 8 (different/conflict) as cross-expert layer; membership lists retain score layer for cross-check in layers_membership",
        "PIM_offline": "both_not_called_offline_potential uses offline PIM cache only; model never received uncalled expert evidence; not causal",
        "bootstrap": "paired bootstrap over source-base groups (orig original/edited share group) with replacement; 95% percentile CI; McNemar exact two-sided; auxiliary only",
        "caveat": "Development/contacted regression data (orig60 + cross80); NOT independent 2000-image generalization",
    }
    common_head = {
        "schema": "full_regression_14198_analysis/1",
        "generated_at": now(),
        "branch": "codex/trufor-evidence-adoption",
        "head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=str(ROOT), text=True).strip(),
        "baseline": "baseline-14.196 / e2ee3d4f (runtime 7fc5e05b)",
        "target_runtime_commit": "fca1e19e (A1/B1), 7fc5e05b (A0/B0); HEAD docs-only after fca1e19e",
        "provenance": audit.get("summary", {}),
        "definitions": definitions,
        "validation": {"failures_n": len(validation["failures"]),
                       "checked_new_records": validation["checked_new"],
                       "checked_new_traces": validation["checked_new_traces"],
                       "warnings": validation["failures"][:10]},
        "data": {
            "orig60": {"n": 60, "real": 24, "fake": 36, "local_tampered": 18,
                       "local_not_tampered": 42},
            "cross80": {"n": 80, "valid_labeled": 76, "observation_only": 4,
                        "valid_edited": 46, "valid_unedited": 30,
                        "datasets": dict(collections.Counter(truth[s]["dataset"] for s in truth
                                                             if truth[s]["task_set"] == "cross80"))},
            "merged_valid136": 136, "all140": 140,
        },
    }
    summary_main = {**common_head,
                    "subsets": subset_summaries,
                    "paired_statistics": paired_stats,
                    "pim": {"fast": pim_pairs["fast"]["summary"],
                            "deep": pim_pairs["deep"]["summary"],
                            "invocations_n": len(pim_inv)},
                    "engineering_issues": eng}
    C.write_json(OUT / "summary.json", jsonable(summary_main))
    summary_60 = {**common_head, "schema": "full_regression_14198_summary_60/1",
                  "scope": "orig60 development regression",
                  "subsets": subset_payload(["orig16", "orig_remaining44", "orig60"]),
                  "paired_statistics": paired_payload(["orig16", "orig_remaining44", "orig60"]),
                  "pim": {"fast": pim_pairs["fast"]["summary"],
                          "deep": {k: v for k, v in pim_pairs["deep"]["summary"].items()}}}
    C.write_json(OUT / "summary_60.json", jsonable(summary_60))
    # CORD observation details
    cord_ids = [sid for sid in subsets["cross80_all80"] if not truth[sid]["score_primary"]]
    cord_obs = {}
    for arm in ARMS:
        cord_obs[arm] = []
        for sid in cord_ids:
            f = feats[arm].get(sid)
            if not f:
                continue
            cord_obs[arm].append({
                "sample_id": sid, "dataset": f["dataset"],
                "formal_overall": f["formal_overall"], "formal_local": f["formal_local"] if C.ARM_META[arm]["mode"] == "deep" else None,
                "raw_overall": f["raw_overall"], "raw_local": f["raw_local"] if C.ARM_META[arm]["mode"] == "deep" else None,
                "executed_order": f["executed_order"], "pim_called": f["pim_called"],
                "trufor_score": f["trufor_score"], "evidence_check_status": f["evidence_check_status"],
                "report": f["report"],
            })
    summary_80 = {**common_head, "schema": "full_regression_14198_summary_80/1",
                  "scope": "cross-domain80 development regression (CORD4 observation only)",
                  "subsets": subset_payload(["cross12", "cross_remaining68_valid64",
                                             "cross_remaining68_all68", "cross80_valid76",
                                             "cross80_all80"]),
                  "paired_statistics": paired_payload(["cross12", "cross_remaining68_valid64",
                                                       "cross_remaining68_all68", "cross80_valid76",
                                                       "cross80_all80"]),
                  "cord_observation": cord_obs,
                  "pim": {"fast": pim_pairs["fast"]["summary"],
                          "deep": pim_pairs["deep"]["summary"]}}
    C.write_json(OUT / "summary_80.json", jsonable(summary_80))
    # compact case feature JSON for workbench (full extracted features per arm)
    C.write_json(OUT / "case_features.json", jsonable({
        "schema": "full_regression_14198_case_features/1",
        "generated_at": now(),
        "arms": {arm: feats[arm] for arm in ARMS},
    }))
    # per-arm index files (reused sources read-only + new §14.198 runs)
    for arm in ARMS:
        mode_dir = "fast" if C.ARM_META[arm]["mode"] == "fast" else "deep"
        reused = []
        new = []
        for sid, s in truth.items():
            f = feats.get(arm, {}).get(sid)
            if not f:
                continue
            if f["source_kind"] == "reused":
                reused.append({"sample_id": sid, "source_label": f["source_label"],
                               "source_dir": f["source_dir"],
                               "trace_path": f.get("trace_path")})
            else:
                new.append({"sample_id": sid, "source_label": f["source_label"],
                            "source_dir": f["source_dir"],
                            "trace_path": f.get("trace_path")})
        C.write_json(EXP / mode_dir / arm / "index.json", jsonable({
            "schema": "full_regression_14198_arm_index/1",
            "arm": arm, "mode": C.ARM_META[arm]["mode"],
            "version": C.ARM_META[arm]["version"],
            "target_commit": C.ARM_META[arm]["target_commit"],
            "target_runtime_commit": C.ARM_META[arm]["target_runtime_commit"],
            "prompt_hash": C.ARM_META[arm]["prompt_hash"],
            "code_root": C.ARM_META[arm]["code_root"],
            "n_total": len(reused) + len(new),
            "n_reused": len(reused), "n_new": len(new),
            "reused_sources": sorted({x["source_dir"] for x in reused}),
            "new_dirs": sorted({x["source_dir"] for x in new}),
            "reused_samples": reused, "new_samples": new,
            "note": "historical raw records/traces are referenced read-only; never rewritten",
        }))
    # remaining errors markdown
    write_remaining_errors(feats, truth, subsets, paired_stats, {"iou_calc": iou_calc})
    print(json.dumps({
        "ok": True,
        "subsets": list(subset_summaries),
        "validation_failures": len(validation["failures"]),
        "counts": {"A0": len(feats["A0"]), "A1": len(feats["A1"]),
                   "B0": len(feats["B0"]), "B1": len(feats["B1"])},
        "outputs": [str(OUT / x) for x in [
            "summary.json", "summary_60.json", "summary_80.json", "per_image.csv",
            "paired_changes.csv", "evidence_adoption.csv", "pim_contribution.csv",
            "pim_invocations.csv", "pim_paired_lists.json", "engineering_issues.csv",
            "stratified_summary.csv", "cost_comparison.csv", "remaining_errors.md",
            "run_validation_14198.json", "case_features.json"]],
        "pim_counts": {m: pim_pairs[m]["counts"] for m in ("fast", "deep")},
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
