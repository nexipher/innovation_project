"""Contract checks for the §14.101 v2 deep-judgement review set."""

import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.core
ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "sft_data/deep_sft_v2_20261207"


def _review():
    text = (RUN / "review_platform_v2/review_data.js").read_text(
        encoding="utf-8")
    prefix = "window.REVIEW_DATA = "
    assert text.startswith(prefix)
    return json.loads(text[len(prefix):].rstrip(";\n"))


def test_candidate_counts_and_change_types():
    data = _review()
    assert data["total"] == 15
    counts = {}
    for candidate in data["candidates"]:
        counts[candidate["change_type"]] = counts.get(
            candidate["change_type"], 0) + 1
    assert counts == {"new": 5, "rewrite": 9, "reuse": 1}


def test_no_review_asset_is_missing():
    data = _review()
    assert all(not candidate["missing"] for candidate in data["candidates"])
    assert all(not candidate["assets"]["missing"]
               for candidate in data["candidates"])


def test_targets_do_not_use_legacy_overall_wording():
    data = _review()
    for candidate in data["candidates"]:
        blob = (candidate["target_text"] + "\n"
                + json.dumps(candidate["target_verdict"], ensure_ascii=False))
        assert "低分支持" not in blob, candidate["sample_id"]
        assert "整图 Uncertain" not in blob, candidate["sample_id"]
        assert "whole_image_generation" not in candidate["target_verdict"], \
            candidate["sample_id"]
        assert candidate["target_verdict"]["synthesis"], candidate["sample_id"]


def test_sources_do_not_use_editbench_or_the_locked_60():
    data = _review()
    for candidate in data["candidates"]:
        assert "editbench" not in candidate["image_path"].lower(), \
            candidate["sample_id"]
        assert "deep60" not in candidate["image_path"], candidate["sample_id"]


def test_prompt_hash_and_controlled_watermarks_are_recorded():
    config = json.loads((RUN / "run_config.json").read_text(encoding="utf-8"))
    assert config["prompt_hash"] == "375f8f852ee4d4c0"
    watermarks = [c for c in _review()["candidates"]
                  if c.get("controlled_watermark")]
    assert len(watermarks) == 2
    assert all("wm_mnw_" in c["sample_id"] for c in watermarks)
