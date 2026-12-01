#!/usr/bin/env python3
"""Compare Community Forensics and PROBE on the 100 MNW/DIV2K q95 images."""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
CF_DIR = ROOT / "sft_data/commfor_mnw_20261201"
PROBE = ROOT / "sft_data/g8_external_eval/dev1_probe_20261026_2132/scores.jsonl"
GROUPS = ["Adobe_Firefly_v4", "ByteDance_Seedream_v4", "Google_Imagen4", "Midjourney_v7"]


def auroc(scores, labels):
    pos = [s for s, y in zip(scores, labels) if y == 1]
    neg = [s for s, y in zip(scores, labels) if y == 0]
    if not pos or not neg:
        return None
    wins = 0.0
    for p in pos:
        for n in neg:
            wins += 1.0 if p > n else 0.5 if p == n else 0.0
    return wins / (len(pos) * len(neg))


def metrics(rows):
    fake = [r for r in rows if r["label"] == "Fake"]
    real = [r for r in rows if r["label"] == "Real"]
    out = {}
    for expert in ("cf", "probe"):
        tpr = sum(r[f"{expert}_predicted"] == "Fake" for r in fake) / len(fake)
        tnr = sum(r[f"{expert}_predicted"] == "Real" for r in real) / len(real)
        out[expert] = {
            "n_fake": len(fake), "n_real": len(real),
            "tpr": round(tpr, 4), "tnr": round(tnr, 4),
            "balanced_accuracy": round((tpr + tnr) / 2, 4),
            "auroc": round(auroc([r[f"{expert}_score"] for r in rows],
                                 [1 if r["label"] == "Fake" else 0 for r in rows]), 4),
        }
    out["agreement"] = sum(r["cf_predicted"] == r["probe_predicted"] for r in rows)
    return out


def main():
    cf_rows = [json.loads(l) for l in (CF_DIR / "scores.jsonl").open()]
    probe_rows = {json.loads(l)["variant_id"]: json.loads(l)
                  for l in PROBE.open() if json.loads(l)["condition"] == "jpeg_q95"}
    rows = []
    for r in cf_rows:
        p = probe_rows[r["variant_id"]]
        rows.append({
            **r,
            "probe_score": p["value"],
            "probe_predicted": p["predicted_label"],
        })
    assert len(rows) == 100 and len(probe_rows) == 100
    assert {r["label"] for r in rows} == {"Fake", "Real"}

    by_group = defaultdict(list)
    for r in rows:
        by_group[r["group"]].append(r)

    result = {"overall": metrics(rows), "per_group": {}, "lists": {}}
    for g in GROUPS:
        grp = by_group[g] + [r for r in rows if r["label"] == "Real"]
        m = metrics(grp)
        m["n_fake"] = 20
        result["per_group"][g] = m

    fakes = [r for r in rows if r["label"] == "Fake"]
    reals = [r for r in rows if r["label"] == "Real"]
    result["lists"]["cf_recovers_probe_miss"] = sorted(
        [r["variant_id"] for r in fakes
         if r["probe_predicted"] == "Real" and r["cf_predicted"] == "Fake"])
    result["lists"]["cf_misses_probe_correct"] = sorted(
        [r["variant_id"] for r in fakes
         if r["probe_predicted"] == "Fake" and r["cf_predicted"] == "Real"])
    result["lists"]["both_missed"] = sorted(
        [r["variant_id"] for r in fakes
         if r["probe_predicted"] == "Real" and r["cf_predicted"] == "Real"])
    result["lists"]["both_caught"] = sorted(
        [r["variant_id"] for r in fakes
         if r["probe_predicted"] == "Fake" and r["cf_predicted"] == "Fake"])
    result["lists"]["cf_only_false_positive"] = sorted(
        [r["variant_id"] for r in reals
         if r["probe_predicted"] == "Real" and r["cf_predicted"] == "Fake"])
    result["lists"]["probe_only_false_positive"] = sorted(
        [r["variant_id"] for r in reals
         if r["probe_predicted"] == "Fake" and r["cf_predicted"] == "Real"])
    result["lists"]["shared_false_positive"] = sorted(
        [r["variant_id"] for r in reals
         if r["probe_predicted"] == "Fake" and r["cf_predicted"] == "Fake"])

    fields = ["variant_id", "group", "generator", "label", "source_id",
              "cf_score", "cf_predicted", "probe_score", "probe_predicted", "path"]
    with (CF_DIR / "comparison.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows([{k: r[k] for k in fields} for r in sorted(rows, key=lambda x: x["variant_id"])])
    (CF_DIR / "metrics.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Console summary including scores for every list member.
    lookup = {r["variant_id"]: r for r in rows}
    print(json.dumps({k: v for k, v in result.items() if k != "lists"}, ensure_ascii=False, indent=2))
    print("\nLISTS")
    for name, ids in result["lists"].items():
        print(f"\n## {name} ({len(ids)})")
        for i in ids:
            r = lookup[i]
            print(f"  {i}  cf={r['cf_score']:.4f} probe={r['probe_score']:.4f}")


if __name__ == "__main__":
    main()
