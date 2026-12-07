"""Static SFT review platform data contract."""

import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.core

ROOT = Path(__file__).resolve().parents[1]
PLATFORM = ROOT / "sft_data/deep_evidence_sft_20261206/review_platform"


def _data():
    raw = (PLATFORM / "review_data.js").read_text(encoding="utf-8")
    prefix = "window.REVIEW_DATA = "
    assert raw.startswith(prefix)
    assert raw.endswith(";\n")
    return json.loads(raw[len(prefix):-2])


def test_platform_has_all_candidates_and_references():
    data = _data()
    assert data["total"] == 36
    assert len(data["candidates"]) == 36
    assert len(data["references"]) == 3
    assert {item["sample_id"] for item in data["candidates"]} == {
        item["sample_id"] for item in json.loads(
            (ROOT / "sft_data/deep_evidence_sft_20261206/candidates.json")
            .read_text(encoding="utf-8"))}
    assert {item["class"] for item in data["candidates"]} == {
        "strong_edited", "counter_evidence", "ambiguous_evidence"}
    assert {item["sample_id"] for item in data["references"]} == {
        "genimage__Wukong__425_wukong_image188__q95",
        "autosplice__44747__edited",
        "autosplice__51724__authentic",
    }


def test_call_pim_targets_show_only_prior_trufor_before_target():
    call_pims = [item for item in _data()["candidates"]
                 if item["target_action"] == "call_pim"]
    assert len(call_pims) == 6
    for item in call_pims:
        before_tools = [turn.get("tool") for turn in item["before"]
                        if turn["kind"] == "evidence"]
        after_tools = [turn.get("tool") for turn in item["offline"]["post_target"]
                       if turn["kind"] == "evidence"]
        assert before_tools == ["trufor"], item["sample_id"]
        assert "pim" in after_tools, item["sample_id"]


def test_every_candidate_has_an_original_and_target_answer():
    for item in _data()["candidates"]:
        assert item["assets"]["original"], item["sample_id"]
        assert (PLATFORM / item["assets"]["original"]).is_file(), item["sample_id"]
        assert item["target_text"].strip(), item["sample_id"]
        assert item["target_turn"]["text"] == item["target_text"]
        assert item["truth"]["overall"] in ("Real", "Fake")


def test_platform_entry_files_exist():
    for name in ("index.html", "styles.css", "app.js", "review_data.js",
                 "README.md", "data_manifest.json"):
        assert (PLATFORM / name).is_file(), name


def test_all_sixteen_missing_trufor_sets_are_recovered_offline():
    data = _data()
    recovered = [item for item in data["candidates"]
                 if item["assets"].get("offline_trufor")]
    assert len(recovered) == 16
    manifest = json.loads(
        (PLATFORM / "recovered_trufor/manifest.json").read_text(encoding="utf-8"))
    assert manifest["count"] == 16
    assert {row["sample_id"] for row in manifest["records"]} == {
        item["sample_id"] for item in recovered}
    for item in recovered:
        offline = item["assets"]["offline_trufor"]
        assert offline["treatment"] == "rerun_offline_only"
        assert offline["input_matches_source_trace"] is True, item["sample_id"]
        assert abs(offline["score_delta"]) <= 1e-6, item["sample_id"]
        for key in ("anomaly", "confidence"):
            assert (PLATFORM / offline[key]).is_file(), (item["sample_id"], key)
            assert offline[key].endswith(f"offline_trufor_{key}.png")
        assert item["missing"] == []
        assert any("离线复跑图见审核区" in note
                   for note in item["source_asset_notes"])

