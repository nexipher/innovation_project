"""§14.173 merged80 analysis/output checks (skip if not generated yet)."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "sft_data/eval30_standardized_14173_20261222"
A80 = EXP / "analysis80"

pytestmark = pytest.mark.skipif(
    not (A80 / "per_image_80.csv").exists(),
    reason="§14.173 merged80 analysis not generated yet",
)


def _j(name):
    return json.loads((A80 / name).read_text(encoding="utf-8"))


def test_merged80_composition_and_truth_counts():
    with open(A80 / "per_image_80.csv", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 80
    assert sum(r["score_primary"] == "True" for r in rows) == 76
    assert sum(r["cohort"] == "original50" for r in rows) == 50
    assert sum(r["cohort"] == "extension30" for r in rows) == 30
    primary = [r for r in rows if r["score_primary"] == "True"]
    assert sum(r["truth_group"] == "R" for r in primary) == 25
    assert sum(r["truth_group"] == "G" for r in primary) == 5
    assert sum(r["truth_group"] == "T" for r in primary) == 41
    assert sum(r["truth_group"] == "E" for r in primary) == 5
    assert sum(r["label"] == "Real" for r in primary) == 25
    assert sum(r["label"] == "Fake" for r in primary) == 51
    assert sum(r["local"] == "Tampered" for r in primary) == 46
    assert sum(r["local"] == "Not tampered" for r in primary) == 30
    assert sum(r["dataset"] == "CORD" for r in rows) == 4
    # old50 not resized; new30 has 14 resized
    assert sum(r["cohort"] == "original50" and r["resized"] == "True" for r in rows) == 0
    assert sum(r["cohort"] == "extension30" and r["resized"] == "True" for r in rows) == 14


def test_merged80_scaling_aiforge_and_tables():
    s = _j("summary.json")
    assert s["primary_n"] == 76 and s["cord_observation_n"] == 4
    scales = s["probe_scaling_summary"]
    assert scales["n_resized"] == 14 and scales["n_unchanged"] == 16
    assert scales["unchanged_score_identical"] is True
    pairs = _j("aiforge_pairs.json")
    assert len(pairs) == 6
    for p in pairs:
        assert p["real_sample_id"] != p["edit_sample_id"]
        assert p["PROBE_real_decision"] == "Real"
    for name in ("overall_metrics_by_cohort.csv", "local_metrics_by_cohort.csv",
                 "map_metrics_by_cohort_threshold.csv", "cost_metrics_by_cohort.csv",
                 "aiforge_pairs.csv", "probe_scaling_comparison.csv"):
        assert (A80 / name).exists()
    ov = list(csv.DictReader(open(A80 / "overall_metrics_by_cohort.csv", encoding="utf-8-sig")))
    cohorts = {r["cohort"] for r in ov}
    assert {"original50", "extension30", "full80"} <= cohorts
    full_e = [r for r in ov if r["cohort"] == "full80" and r["group"] == "E"][0]
    assert int(full_e["n"]) == 76
