"""§14.173 standardized eval30 metadata tests (no raw-data dependency)."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "sft_data/eval30_standardized_14173_20261222"
M = EXP / "manifests"


def _j(name):
    return json.loads((M / name).read_text(encoding="utf-8"))


def test_standardization_manifest_limits_and_mapping():
    records = _j("standardization_manifest.json")
    assert len(records) == 30
    resized = [r for r in records if r["resized"]]
    unchanged = [r for r in records if not r["resized"]]
    assert len(resized) == 14 and len(unchanged) == 16
    for r in records:
        assert max(r["width"], r["height"]) <= 2048
        assert r["width"] * r["height"] <= 2_359_296
        if not r["resized"]:
            assert r["new_sample_id"] == r["original_sample_id"]
            assert r["sha256"] == r["original_sha256"]
            assert r["scale"] == 1.0
        else:
            assert r["new_sample_id"] != r["original_sample_id"]
            assert r["sha256"] != r["original_sha256"]
            assert r["scale"] < 1.0
            assert r["source_archive"].endswith(".zip")
    mp = _j("standardization_map.json")
    assert mp["n_resized"] == 14 and mp["n_unchanged"] == 16
    assert len(mp["old_to_new"]) == 30 and len(set(mp["old_to_new"].values())) == 30
    val = _j("validation.json")
    assert val["all_within_limits"] and val["batches_preserved"] and val["order_preserved"]
    assert val["unchanged_byte_identical"] and val["labels_preserved"]


def test_standard_manifests_anonymous_and_truth_updated():
    samples = _j("samples_30.json")["samples"]
    assert len(samples) == 30
    assert [s["order"] for s in samples] == list(range(1, 31))
    assert sum(s["batch"] == 1 for s in samples) == 15
    assert sum(s["batch"] == 2 for s in samples) == 15
    for s in samples:
        assert set(s.keys()) == {"sample_id", "path", "batch", "order", "label"}
        assert s["label"] == "Unknown"
        assert s["path"].startswith("dataset/eval30_standardized/images/")
    truth = _j("truth_30.json")
    assert len(truth) == 30
    assert sum(t["label"] == "Real" for t in truth) == 15
    assert sum(t["label"] == "Fake" for t in truth) == 15
    assert sum(t["local"] == "Tampered" for t in truth) == 15
    assert sum(t["local"] == "Not tampered" for t in truth) == 15
    assert sum(bool(t["resized"]) for t in truth) == 14
    for t in truth:
        assert "original_sample_id" in t
        assert max(t["width"], t["height"]) <= 2048
        assert t["width"] * t["height"] <= 2_359_296
    # input normalized mapping has 30 entries and preserves batch sequence
    inp = _j("inputs_anon.json")
    assert len(inp) == 30
    assert [x["batch"] for x in inp] == [s["batch"] for s in samples]
