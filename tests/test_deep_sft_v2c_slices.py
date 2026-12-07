"""Checks for the §14.103 image-attached v2c training slices."""

import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.core
ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "sft_data/deep_sft_v2c_20261207"


def _slices():
    return json.loads((RUN / "candidates_v2c_full.json").read_text(
        encoding="utf-8"))["slices"]


def test_all_twenty_slices_attach_expert_images_in_delivery_turns():
    slices = _slices()
    assert len(slices) == 20
    attached = []
    for sample in slices:
        for turn in sample["conversations"]:
            if turn.get("from") != "user":
                continue
            value = (turn.get("value") or "").lstrip()
            if value.startswith("{") and turn.get("image_paths"):
                attached.append((sample["target_id"], turn["image_paths"]))
    assert attached
    for target_id, paths in attached:
        assert len(paths) in (2, 3), (target_id, paths)
        assert all((ROOT / path).exists() for path in paths), target_id
        assert not any("mask" in path.lower() or "recover" in path.lower()
                       for path in paths), target_id


def test_60430_call_slice_stops_after_trufor_images():
    sample = next(s for s in _slices()
                  if s["target_action"] == "call_pim")
    evidence_images = []
    for turn in sample["conversations"]:
        if turn.get("from") != "user":
            continue
        value = (turn.get("value") or "").lstrip()
        if value.startswith("{"):
            evidence_images.extend(turn.get("image_paths") or [])
    assert len(evidence_images) == 3
    assert all("E-1526dd6165" in path for path in evidence_images)
    assert not any("E-e2e3e80453" in path for path in evidence_images)


def test_multimodal_dry_run_counts():
    dry = json.loads((RUN / "dry_run.json").read_text(encoding="utf-8"))
    assert dry["passed"] == 20 and dry["failed"] == 0
    assert dry["max_length"] == 28000
    assert dry["longest"]["input_tokens"] == 26163
    call = next(r for r in dry["results"]
                if r["target_action"] == "call_pim")
    assert call["evidence_images"] == 3
    assert call["images"] == 4
    assert call["target_in_loss"] is True
    verdict = next(r for r in dry["results"]
                   if r["sample_id"] == "autosplice__60430__1__q95"
                   and r["target_action"] == "verdict")
    assert verdict["evidence_images"] == 5
    assert verdict["images"] == 6
