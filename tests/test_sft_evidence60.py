"""Static checks for the §14.126 training-data preparation artifacts.

These are data-integrity checks, not a training test: no model/training is
started and no GPU is touched.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "sft_data/sft_evidence60_20261212"


def _load(rel):
    return json.loads((BASE / rel).read_text(encoding="utf-8"))


def test_selection_is_sixty_independent_train_sources():
    selected = _load("selected.json")
    rows = selected["samples"]
    assert selected["n"] == len(rows) == 60
    assert len({row["source_id"] for row in rows}) == 60
    assert Counter(row["dataset"] for row in rows) == {
        "AutoSplice": 43, "GenImage": 17}
    assert Counter(row["selection_role"] for row in rows) == {
        "forged": 28, "authentic": 15, "genfake": 10, "genreal": 7}
    audit = _load("exclusion_audit.json")
    excluded_ids = set(audit["source_ids"])
    assert not (set(row["source_id"] for row in rows) & excluded_ids)
    assert not (set(row["path"] for row in rows) & set(audit["paths"]))
    assert all(row["ground_truth"] in ("Fake", "Real") for row in rows)


def test_plan_and_trajectory_targets_are_consistent():
    plans = {row["sample_id"]: row for row in _load("plans.json")["samples"]}
    records = _load("trajectories/records.json")
    assert len(records) == 60
    assert Counter(plan["primary_capability"] for plan in plans.values()) == {
        "A": 20, "B": 20, "C": 20}
    assert Counter(record["verdict"] for record in records) == {
        "Fake": 37, "Real": 19, "Uncertain": 4}
    assert Counter(record["local_manipulation"] for record in records) == {
        "Tampered": 28, "Not tampered": 19, "Uncertain": 13}
    assert Counter(len(record["call_order"]) for record in records) == {
        1: 11, 2: 41, 3: 8}
    assert Counter(record["first_tool"] for record in records) == {
        "probe": 22, "trufor": 25, "pim": 13}
    for record in records:
        plan = plans[record["sample_id"]]
        assert record["call_order"] == plan["sequence"]
        assert record["first_tool"] == plan["sequence"][0]
        assert record["verdict"] == plan["target"]["verdict"]
        assert record["local_manipulation"] == plan["target"]["local_manipulation"]
        if record["local_manipulation"] == "Tampered":
            assert record["verdict"] == "Fake"
            assert record["suspicious_regions"]
            local_ids = {
                token["evidence_id"] for token in record["evidence"]
                if (token.get("call_id") or token.get("source")) in ("trufor", "pim")
            }
            cited = set(record["suspicious_regions"][0]["evidence"])
            assert cited <= local_ids
        else:
            assert record["suspicious_regions"] == []


def test_teacher_uses_14115_prompt_and_no_experimental_hints():
    records = _load("trajectories/records.json")
    assert {row["system_prompt_sha16"] for row in records} == {"b261f28f526fad42"}
    assert {row["context_margin"] for row in records} == {0.0}
    traces = []
    for record in records:
        trace = json.loads((ROOT / record["trace_path"]).read_text(encoding="utf-8"))
        traces.append(json.dumps(trace, ensure_ascii=False))
    blob = "\n".join(traces)
    assert "外扩 25%" not in blob
    assert "可靠性分档" not in blob
    assert "整物体拼接" not in blob
    assert "教师" not in blob
    assert "训练目标" not in blob


def test_dry_run_supervises_actions_and_final_labels():
    dry = _load("trajectories/dry_run.json")
    assert dry["n"] == 60
    assert dry["summary"]["required_calls_supervised"] == 60
    assert dry["summary"]["final_verdict_supervised"] == 60
    assert dry["summary"]["local_label_supervised"] == 60
    assert dry["summary"]["over_max_length"] == []
    assert dry["summary"]["input_tokens"]["max"] <= dry["max_length"]
    rounds = dry["summary"]["round_supervision"]
    assert rounds["final_verdict"]["samples"] == 60
    assert rounds["call_trufor"]["samples"] == 45
    assert rounds["call_probe"]["samples"] == 32
    assert rounds["call_pim"]["samples"] == 40
    for row in dry["samples"]:
        assert row["supervised_tokens"] > 0
        assert row["final_verdict_supervised"] is True
        assert row["local_label_supervised"] is True
        assert row["all_required_calls_supervised"] is True


def test_workbench_is_local_and_assets_resolve():
    index = BASE / "review/index.html"
    assert index.exists()
    text = index.read_text(encoding="utf-8")
    assert "§14.126" in text
    assert "const DATA = " in text
    assert "http://" not in text and "https://" not in text
    data = _load("review/samples.json")
    assert len(data["samples"]) == 60
    for sample in data["samples"]:
        for key, path in (sample.get("images") or {}).items():
            if path:
                assert (BASE / "review" / path).exists(), (sample["sample_id"], key, path)
        if sample["sample_id"].startswith("autosplice__") and sample["ground_truth"] == "Fake":
            # AutoSplice forged samples have a review-only mask overlay.
            assert sample.get("mask_path")
            assert sample["images"].get("mask")
