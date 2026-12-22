"""§14.172 CAT-Net pilot50 comparison tests (CPU only, offline outputs)."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "sft_data/catnet_pilot50_14172_20261222"
PILOT = ROOT / "sft_data/pilot50_cross_domain_14171_20261222"

pytestmark = pytest.mark.skipif(
    not (EXP / "analysis/metrics.json").exists(),
    reason="§14.172 CAT-Net results not generated yet (waiting official weight upload)",
)


def _read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _cat_records():
    out = []
    for batch in ("batch1", "batch2"):
        p = EXP / "CAT_net" / batch / "records.json"
        assert p.exists(), p
        out.extend(_read_json(p))
    return out


def test_catnet_records_use_pilot50_order_and_no_image_level_score():
    manifest = _read_json(PILOT / "manifests/samples_50.json")["samples"]
    recs = _cat_records()
    assert len(recs) == 50
    assert [r["sample_id"] for r in recs] == [s["sample_id"] for s in manifest]
    assert [r["order"] for r in recs] == list(range(1, 51))
    for rec in recs:
        # no truth/mask metadata in the inference records
        assert "dataset" not in rec and "local" not in rec and "mask" not in rec
        cat = rec["catnet"]
        assert cat["has_image_level_score"] is False
        assert cat["raw_metric"] is None
        assert set(cat["threshold_diagnostics"]) == {"0.5", "0.75", "0.9"}
        assert cat["elapsed_s"] is not None and cat["inference_s"] is not None
        assert (ROOT / cat["heatmap_png"]).exists()
        assert (ROOT / cat["mask_png"]).exists()
        # raw float maps are local-only (gitignored); check shape when present
        assert cat["response_raw_npy"].endswith(".npy")
        assert cat["response_aligned_npy"].endswith(".npy")
    one = recs[0]["catnet"]
    p = ROOT / one["response_aligned_npy"]
    if p.exists():
        import numpy as np
        arr = np.load(p)
        assert arr.dtype == np.float32 and arr.ndim == 2
        assert arr.shape == (recs[0]["image_size"][0], recs[0]["image_size"][1])
        assert float(arr.min()) >= 0.0 and float(arr.max()) <= 1.0 + 1e-5


def test_catnet_analysis_metrics_complementarity_and_costs():
    metrics = _read_json(EXP / "analysis/metrics.json")
    assert metrics["primary_n"] == 46
    assert metrics["edited_n"] == 31 and metrics["unedited_n"] == 15
    assert metrics["cord_n"] == 4
    assert set(metrics["methods"]) == {"TruFor", "PIM", "CAT-Net"}
    for method in ("TruFor", "PIM", "CAT-Net"):
        for th in ("0.5", "0.75", "0.9"):
            x = metrics["methods"][method][th]
            assert x["edited"]["n"] == 31 and x["unedited"]["n"] == 15
            assert x["edited"]["hit_rate"] is not None
            assert x["unedited"]["any_high_rate"] is not None
            assert x["all46_pixel_micro"]["n"] == 46
    comp = metrics["complementarity"]
    e = comp["edited_31"]
    pats = e["hit_patterns"]
    assert sum(v["n"] for v in pats.values()) == 31
    assert e["existing_both_miss_cat_hit_n"] == len(e["existing_both_miss_cat_hit"])
    assert e["existing_at_least_one_hit_cat_miss_n"] == len(e["existing_at_least_one_hit_cat_miss"])
    assert e["all_three_hit_n"] == len(e["all_three_hit"])
    assert e["all_three_miss_n"] == len(e["all_three_miss"])
    cov = e["coverage_overall"]
    assert cov["n"] == 31
    assert cov["all_union_hit_n"] >= cov["existing_union_hit_n"]
    assert cov["incremental_cat_hits_over_existing_miss_n"] == (
        cov["all_union_hit_n"] - cov["existing_union_hit_n"])
    for th in ("0.5", "0.75", "0.9"):
        u = comp["unedited_15"]["thresholds"][th]
        assert u["n"] == 15
        assert u["catnet_any_high_n"] >= u["catnet_unique_any_high_n"]
        assert u["catnet_added_false_images_n"] <= 15
    cost = metrics["cost"]
    for method in ("TruFor", "PIM", "CAT-Net"):
        assert cost[method]["weights_size_bytes"] > 0
        assert cost[method]["weights_size_mb"] > 0
    for r in metrics["cord_observation"]:
        assert r["CAT_peak"] is not None and r["PIM_peak"] is not None


def test_catnet_per_image_csv_and_manifest_reference():
    with open(EXP / "analysis/per_image.csv", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 50
    assert sum(r["score_primary"] == "True" for r in rows) == 46
    assert sum(r["dataset"] == "CORD" for r in rows) == 4
    # original §14.171 manifests remain unchanged/compatible
    assert len(_read_json(PILOT / "manifests/samples_50.json")["samples"]) == 50
