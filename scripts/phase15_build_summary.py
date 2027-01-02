#!/usr/bin/env python3
"""§15.1 aggregate inventory tables: domain availability, license split,
historical-use ledger and headline summary (offline, no model execution)."""
from __future__ import annotations

import collections
import csv
import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "sft_data" / "phase15_data_inventory_20270102"
HIST = ROOT / "sft_data" / "benchmark2000_freeze_14200_3_20261226" / "work" / "history_refs.json"
HIST_USE = ROOT / "sft_data" / "benchmark2000_selection_14200_2_20261226" / "work" / "history_usage.json"


def main():
    inv = json.loads((OUT / "inventory_raw.json").read_text())
    iso = inv["isolation"]
    per = iso["per_dataset"]
    meta = inv["dataset_meta"]
    rows = json.loads((OUT / "dataset_inventory.json").read_text())
    cost_rows = json.loads((OUT / "cost_estimates_500_5000.json").read_text())
    measured = json.loads((OUT / "g_cost_baseline_measured.json").read_text())

    # ---------- license split ----------
    by_lic = collections.defaultdict(lambda: collections.Counter())
    for r in rows:
        ls = r["license_status"]
        by_lic[ls]["datasets"] += 1
        for k in ("raw_rows", "raw_groups", "remaining_rows", "remaining_groups", "remaining_exact_unique", "remaining_masks"):
            by_lic[ls][k] += int(r[k] or 0)
        for lab in ("R", "G", "T", "E"):
            by_lic[ls]["remaining_" + lab] += int(r["remaining_" + lab] or 0)

    def status_class(ls):
        if ls == "documented_eval_only":
            return "eval_only_no_training"
        if ls.startswith("documented_"):
            if ls == "documented_component_licenses":
                return "component_licenses_need_per_image_review"
            return "documented_research_noncommercial_or_academic"
        return "unverified_local_license"
    lic_class = collections.defaultdict(collections.Counter)
    for ls, c in by_lic.items():
        k = status_class(ls)
        for f, v in c.items():
            lic_class[k][f] += v
    for k, c in lic_class.items():
        lic_class[k] = dict(c)

    # ---------- domain grouping (non-overlapping primary domains + label tags) ----------
    def row_by(ds):
        return next(r for r in rows if r["dataset"] == ds)
    face_ds = ["FFHQ-FM-GAN", "FFHQ-FM-Diffusion", "OpenForensics"]
    doc_ds = ["AIForge-Doc-v2", "DocTamper"]
    all_ds = [r["dataset"] for r in rows]
    general_ds = [d for d in all_ds if d not in face_ds and d not in doc_ds]
    def agg(ds_list):
        c = collections.Counter()
        for d in ds_list:
            r = row_by(d)
            for k in ("raw_rows", "raw_groups", "remaining_rows", "remaining_groups",
                      "remaining_exact_unique", "remaining_masks",
                      "remaining_R", "remaining_G", "remaining_T", "remaining_E",
                      "frozen_rows"):
                c[k] += int(r[k] or 0)
        return dict(c)
    domains = []
    for name, ds_list, note in [
        ("all_labeled_raw_pool", all_ds, "all labeled raw datasets after frozen isolation; includes MNW eval-only and unverified-license rows"),
        ("person_face_dedicated", face_ds, "FFHQ-FM-GAN/Diffusion (T edits on real FFHQ base + pristine R) and OpenForensics face manipulation (T only after frozen isolation)"),
        ("document_dedicated", doc_ds, "AIForge-Doc-v2 (R/T pairs) and DocTamper (T only); CORD has no tamper truth and is listed separately"),
        ("natural_general_mixed_datasets", general_ds, "natural photos, general generation, natural-person-document mixed sources, local edit/copy-move/splicing datasets outside dedicated face/doc datasets"),
        ("whole_image_generation_G", [d for d in all_ds if row_by(d)["remaining_G"] > 0], "label G (Fake / Not tampered) across all datasets"),
        ("generated_base_local_edit_E", [d for d in all_ds if row_by(d)["remaining_E"] > 0], "label E (Fake / Tampered, AI-generated base locally edited)"),
        ("real_base_local_edit_T", [d for d in all_ds if row_by(d)["remaining_T"] > 0], "label T (Fake / Tampered, real base locally edited; includes document/face T)"),
        ("real_not_tampered_R", [d for d in all_ds if row_by(d)["remaining_R"] > 0], "label R (Real / Not tampered)"),
    ]:
        a = agg(ds_list)
        domains.append({
            "domain": name, "datasets": ds_list, "n_datasets": len(ds_list),
            "raw_rows": a.get("raw_rows", 0), "raw_groups": a.get("raw_groups", 0),
            "remaining_rows": a.get("remaining_rows", 0),
            "remaining_groups": a.get("remaining_groups", 0),
            "remaining_exact_unique": a.get("remaining_exact_unique", 0),
            "remaining_R": a.get("remaining_R", 0), "remaining_G": a.get("remaining_G", 0),
            "remaining_T": a.get("remaining_T", 0), "remaining_E": a.get("remaining_E", 0),
            "remaining_masks": a.get("remaining_masks", 0),
            "note": note,
        })
    # For single-label domain rows, report target-label counts clearly (other label columns informational only).
    label_keys = {"whole_image_generation_G": "G", "generated_base_local_edit_E": "E",
                  "real_base_local_edit_T": "T", "real_not_tampered_R": "R"}
    for d in domains:
        lab = label_keys.get(d["domain"])
        if lab:
            d["target_label"] = lab
            d["remaining_rows_target_label"] = d.get("remaining_" + lab, 0)
            d["note"] += f"; target_label={lab}; use remaining_{lab} as the count (other label columns describe same datasets' other rows)"
        else:
            d["target_label"] = "all_labels"
            d["remaining_rows_target_label"] = d["remaining_rows"]
    (OUT / "domain_availability.json").write_text(json.dumps(domains, ensure_ascii=False, indent=2), encoding="utf-8")
    with open(OUT / "domain_availability.csv", "w", newline="", encoding="utf-8") as f:
        flat = []
        for d in domains:
            x = dict(d); x["datasets"] = ";".join(d["datasets"]); flat.append(x)
        w = csv.DictWriter(f, fieldnames=list(flat[0].keys()))
        w.writeheader(); w.writerows(flat)

    # ---------- license summary table ----------
    lic_rows = []
    for k, c in sorted(lic_class.items()):
        lic_rows.append({"license_class": k, **{f: c.get(f, 0) for f in (
            "datasets", "raw_rows", "remaining_rows", "remaining_groups", "remaining_exact_unique",
            "remaining_R", "remaining_G", "remaining_T", "remaining_E", "remaining_masks")}})
    (OUT / "license_availability.json").write_text(json.dumps(lic_rows, ensure_ascii=False, indent=2), encoding="utf-8")
    with open(OUT / "license_availability.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(lic_rows[0].keys()))
        w.writeheader(); w.writerows(lic_rows)

    # ---------- unlabeled / restricted assets ----------
    unlabeled = [{
        "dataset": "CORD", "raw_rows": inv["dataset_scans"].get("CORD", {}).get("raw_rows", 100),
        "labels": "none/unlabeled", "masks": 0,
        "note": "CORD test parquet 100 receipt images, no tamper truth/mask; observation/pre-edit background only unless independently labelled; not in supervised pool",
    }, {
        "dataset": "MNW", "raw_rows": 1100, "labels": "R=100 / G=1000 (eval-only)",
        "masks": 0, "note": "license blocks training/SFT; kept out of training-usable counts",
    }]
    with open(OUT / "unlabeled_and_restricted_assets.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(unlabeled[0].keys())); w.writeheader(); w.writerows(unlabeled)
    (OUT / "unlabeled_and_restricted_assets.json").write_text(json.dumps(unlabeled, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---------- historical use ledger ----------
    h = json.loads(HIST.read_text())
    hu = json.loads(HIST_USE.read_text())
    by_group = collections.defaultdict(collections.Counter)
    for e in h["entries"]:
        by_group[e["group"]][e["dataset"] or "unspecified"] += 1
    hist_rows = []
    for g, n in h["counts_by_group"].items():
        hist_rows.append({
            "set": g, "n_entries": n,
            "composition": "; ".join(f"{k}:{v}" for k, v in sorted(by_group[g].items())),
            "manifest_scanned": h.get("manifests_scanned"),
            "reentry_policy": "historical use recorded only; samples allowed to re-enter dev candidate pool if outside frozen source/exact/near-dup isolation and license permits",
        })
    # add named legacy manifest sets and counts
    named = [
        ("原60图 (orig60)", 60, "GenImage 12, MNW 12, AutoSplice 12, Columbia 12, EditBench 12",
         "sft_data/full_regression_14199_3_20261225/manifests/orig60/samples_60.json",
         "historical eval; allowed re-entry if isolated & licensed"),
        ("历史200图 (history200)", 200, "GenImage 40, MNW 40, AutoSplice 40, Columbia 40, EditBench 40",
         "sft_data/five_dataset_200_20261208/samples_200.json",
         "historical eval; allowed re-entry if isolated & licensed"),
        ("跨域80图 = pilot50 + eval30", 80, "pilot50 50 (FakeFlickr20/COVERAGE10/OpenForensics8/DocTamper8/CORD4观察) + eval30 30 (FFHQ-FM-Diff10/GAN10/AIForge12)",
         "dataset/eval80_standardized/offline/truth.json",
         "historical eval; CORD4 observation only; allowed re-entry if isolated & licensed"),
        ("eval260（raw 与 standardized 各260，同一集合）", 260,
         "FakeFlickr65, EditBench30, AIForge24, FFHQ-GAN20, COVERAGE20, FFHQ-Diff16, AutoSplice15, MNW15, GenImage15, CORD10观察, DocTamper10, Columbia10, OpenForensics10",
         "dataset/eval260/offline/truth.json + dataset/eval260_standardized/offline/truth.json",
         "250 scored + CORD10 observation; raw/std duplicate copies not extra unique; allowed re-entry if isolated & licensed"),
        ("benchmark200_v2_preview", 200, "190 scored + 10 pending CORD observation (embedded truth contains dataset/source)",
         "dataset/benchmark200_v2_preview.zip::offline/truth.json",
         "preview-only historical set; not frozen test; allowed re-entry if isolated & licensed"),
        ("旧SFT候选 exemplars 2026-11-27", 26, "6 composition / 8 key cases / 2 single-expert exemplars (AutoSplice/GenImage train side)",
         "sft_data/sft_candidates_20261127/manifest.json",
         "review-only exemplars; old SFT training traces not reused as B2 trajectories; images may re-enter if isolated & licensed"),
        ("旧SFT小试 trial / deep_local", 33, "sft_trial_20261130 24 + sft_deep_local_20261202 9",
         "sft_data/sft_trial_20261130/manifest.json + sft_data/sft_deep_local_20261202/manifest.json",
         "old SFT trial candidate manifests; old answers not training data; allowed re-entry if isolated & licensed"),
        ("旧split_v2 / sft候选池记录", 11075,
         "history_usage: GenImage split_v2 all 8902; AutoSplice all candidate 2173; adjacent train/val subsets counted in history_usage",
         "sft_data/split_v2.json + sft_data/benchmark2000_selection_14200_2_20261226/work/history_usage.json",
         "historical split/usage ledger only; NOT excluded by this round; allowed re-entry if isolated & licensed"),
    ]
    for name, n, comp, manifest, policy in named:
        hist_rows.append({"set": name, "n_entries": n, "composition": comp,
                          "manifest_scanned": "explicit manifest", "reentry_policy": policy,
                          "manifest": manifest})
    (OUT / "historical_usage.json").write_text(json.dumps(hist_rows, ensure_ascii=False, indent=2), encoding="utf-8")
    with open(OUT / "historical_usage.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["set", "n_entries", "composition", "manifest", "manifest_scanned", "reentry_policy"])
        w.writeheader()
        for r in hist_rows:
            w.writerow({k: r.get(k, "") for k in ["set", "n_entries", "composition", "manifest", "manifest_scanned", "reentry_policy"]})

    # ---------- frozen exclusion audit ----------
    ex_rows = []
    for ds, v in per.items():
        ex_rows.append({
            "dataset": ds, "raw_rows": v["raw_rows"], "raw_source_nodes": v["raw_source_nodes"],
            "excluded_rows_by_frozen_components": v["excluded_rows_all"],
            "excluded_source_nodes": v["excluded_source_nodes"],
            "frozen_samples_that_map_here": sum(1 for fr in inv.get("isolation", {}).get("frozen_mapping_missing", []) if fr["dataset"] == ds) if False else "",
            "frozen_rows_breakdown": json.dumps(v["excluded_labels"], sort_keys=True),
            "remaining_rows": v["remaining_rows"], "remaining_source_nodes": v["remaining_source_nodes"],
            "remaining_rows_exact_unique": v["remaining_rows_exact_unique"],
            "remaining_mask_rows": v["remaining_mask_available"],
        })
    (OUT / "frozen_exclusion_audit.json").write_text(json.dumps(ex_rows, ensure_ascii=False, indent=2), encoding="utf-8")
    with open(OUT / "frozen_exclusion_audit.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(ex_rows[0].keys())); w.writeheader(); w.writerows(ex_rows)

    # ---------- summary / headline answers ----------
    raw_rem = iso["remaining_rows_total"]
    global_unique = iso["remaining_rows_exact_unique_global"]
    # subtract cross-dataset exact duplicates already handled in global unique
    lic_ok = sum(c.get("remaining_rows", 0) for k, c in lic_class.items() if k == "documented_research_noncommercial_or_academic")
    lic_comp = sum(c.get("remaining_rows", 0) for k, c in lic_class.items() if k == "component_licenses_need_per_image_review")
    lic_unv = sum(c.get("remaining_rows", 0) for k, c in lic_class.items() if k == "unverified_local_license")
    lic_evalonly = sum(c.get("remaining_rows", 0) for k, c in lic_class.items() if k == "eval_only_no_training")
    summary = {
        "schema": "phase15_inventory_summary/1",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "branch": "codex/final-decision-model",
        "base_main": "8282b59ec43fefec9cf41aef4c8c32ff495c8fb4",
        "headline": {
            "raw_rows": iso["raw_rows_total"],
            "raw_label_counts": iso["raw_rows_total_label_counts"],
            "raw_global_source_components": iso["raw_components_total"],
            "frozen_samples_total": iso["frozen_samples"],
            "frozen_samples_formal": 2000, "frozen_samples_reserve": 200,
            "excluded_rows_in_frozen_components": iso["excluded_rows_total"],
            "remaining_rows": raw_rem,
            "remaining_label_counts": iso["remaining_rows_total_label_counts"],
            "remaining_rows_exact_unique_global": global_unique,
            "remaining_rows_exact_unique_global_labels": iso["remaining_rows_exact_unique_global_labels"],
            "remaining_source_components_global": iso["remaining_components_global_unique"],
            "exact_duplicate_groups_verified": len(inv["duplicate_groups"]),
            "exact_duplicates_extra_rows_raw": sum(len(g["members"]) - 1 for g in inv["duplicate_groups"]),
            "raw_rows_exact_unique": iso["raw_rows_total"] - sum(len(g["members"]) - 1 for g in inv["duplicate_groups"]),
            "license_classes": lic_class,
        },
        "notes": [
            "All counts exclude every source component touching frozen formal2000 or reserve200, including structural same-source variants and verified exact-byte duplicates (including cross-dataset duplicates).",
            "Historical-use images are NOT excluded by this inventory; they may re-enter the dev pool if outside frozen components and license-cleared.",
            "Near-duplicate perceptual audit scope: exact duplicates checked globally with CRC32+size then SHA-256; same-source/edit/base variants grouped structurally; exhaustive perceptual dHash/aHash scan of all 130,469 images was not run in §15.1 within the 0.5-CPU/2-GiB cgroup budget and is scripted for §15.2 candidate screening. Counts above are therefore structural/exact upper bounds before perceptual near-dup screening.",
            "Training license summary: documented research/noncommercial/academic rows are eligible subject to terms; component licenses require per-image review; unverified local license datasets require upstream confirmation before training; MNW is eval-only and excluded from training-usable totals.",
        ],
    }
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"summary": summary["headline"], "license_char": lic_class}, ensure_ascii=False))


if __name__ == "__main__":
    main()
