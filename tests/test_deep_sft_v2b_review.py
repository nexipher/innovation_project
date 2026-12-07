"""Contract checks for the §14.102 revised deep-judgement review set."""

import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.core
ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "sft_data/deep_sft_v2b_20261207"


def _review():
    text = (RUN / "review_platform_v2b/review_data.js").read_text(
        encoding="utf-8")
    prefix = "window.REVIEW_DATA = "
    assert text.startswith(prefix)
    return json.loads(text[len(prefix):].rstrip(";\n"))


def test_target_slice_and_label_distribution():
    data = _review()
    assert data["total"] == 20
    candidates = data["candidates"]
    assert sum(c["target_action"] == "verdict" for c in candidates) == 19
    assert sum(c["target_action"] == "call_pim" for c in candidates) == 1
    verdicts = [c["target_verdict"].get("verdict") for c in candidates
                if c["target_action"] == "verdict"]
    assert verdicts.count("Fake") == 15
    assert verdicts.count("Real") == 2
    assert verdicts.count("Uncertain") == 2
    locals_ = [c["target_verdict"].get("local_manipulation") for c in candidates
               if c["target_action"] == "verdict"]
    assert locals_.count("Tampered") == 9
    assert locals_.count("Not tampered") == 6
    assert locals_.count("Uncertain") == 4


def test_no_target_uses_legacy_real_or_empty_stats():
    for candidate in _review()["candidates"]:
        text = candidate["target_text"] + "\n" + json.dumps(
            candidate["target_verdict"], ensure_ascii=False)
        assert "整图按 Real" not in text, candidate["sample_id"]
        assert "高响应面积约 ，" not in text, candidate["sample_id"]
        assert "可靠性均值 ，" not in text, candidate["sample_id"]
        assert "低分支持" not in text, candidate["sample_id"]


def test_call_target_stops_after_trufor():
    call = next(c for c in _review()["candidates"]
                if c["target_action"] == "call_pim")
    experts = []
    for turn in call["before"]:
        if turn.get("from") != "user":
            continue
        value = (turn.get("text") or "").lstrip()
        if not value.startswith("{"):
            continue
        try:
            payload = json.loads(value)
        except ValueError:
            continue
        if isinstance(payload, dict):
            experts.append(str(payload.get("expert") or ""))
    assert any(item.startswith("trufor") for item in experts)
    assert not any(item.startswith("pim") for item in experts)
    assert "<call_pim>" in call["target_text"]


def test_dry_run_put_the_call_label_in_loss():
    dry = json.loads((RUN / "dry_run.json").read_text(encoding="utf-8"))
    assert dry["passed"] == 20 and dry["failed"] == 0
    call = next(r for r in dry["results"]
                if r["target_action"] == "call_pim")
    assert call["target_in_loss"] is True
    assert call["supervised_tokens"] > 0
    assert call["truncated"] is False


def test_original_v2_is_preserved():
    v2 = ROOT / "sft_data/deep_sft_v2_20261207/records.json"
    assert v2.exists()
    assert len(json.loads(v2.read_text(encoding="utf-8"))) == 15
