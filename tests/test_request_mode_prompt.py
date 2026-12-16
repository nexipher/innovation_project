"""Fast/deep prompt contracts and the 43686 reasoning-wrapper fix."""

from mllm.message_builder import build_forensic_prompt
from utils.certainty import certainty_note
from utils.coverage import coverage_note


def test_fast_prompt_asks_only_for_overall_verdict_and_report():
    prompt = build_forensic_prompt(("probe", "trufor"), request_mode="fast")
    assert "FAST MODE" in prompt
    assert "JOINT TASK" not in prompt
    assert '"report": "one short sentence' in prompt
    assert '"whole_image_generation"' not in prompt
    assert '"local_manipulation"' not in prompt
    assert '"synthesis"' not in prompt


def test_fast_prompt_accepts_strong_local_evidence_without_naming_the_edit():
    fast = build_forensic_prompt(
        ("probe", "trufor", "pim"), request_mode="fast")
    deep = build_forensic_prompt(
        ("probe", "trufor", "pim"), request_mode="deep")
    assert "FAST LOCAL EVIDENCE" in fast
    assert "Local edits may be hard to see" in fast
    assert "one local expert can support overall Fake" in fast
    assert "same-region reliability" in fast
    assert "without first naming what changed" in fast or "do not need to first name what changed" in fast
    assert "FAST REAL CLOSING" in fast
    assert "a low PROBE score only supports a real-photograph tendency" in fast
    assert "cannot answer whether a later local edit exists" in fast
    assert "natural-looking picture or no obvious seam cannot alone exclude" in fast
    assert "sends Real back for one review" in fast
    assert "choose TruFor or PIM yourself" in fast
    assert "combining this image and the existing evidence" in fast
    assert "before outputting Real" not in fast
    assert "must have measured" not in fast
    assert "PROBE answers only whether the whole image" in fast
    assert "FAST ACTION PROTOCOL" in fast
    assert "exactly one action per turn" in fast
    assert "<call_x></call_x>: current evidence is insufficient" in fast
    assert "Real or Fake: you can close" in fast
    assert "Uncertain: evidence is still insufficient" in fast
    assert "Multiple actions in one turn, or no legal action" in fast
    assert "<closing>" not in fast
    assert "<closing_reason>" not in fast
    assert "FAST ACTION PROTOCOL" not in deep
    assert "FAST LOCAL EVIDENCE" not in deep
    assert '"whole_image_generation"' not in fast
    assert '"report": "one short sentence' in fast


def test_fast_first_look_is_fast_only_and_keeps_none_escape():
    from mllm.message_builder import build_forensic_prompt

    baseline = build_forensic_prompt(("probe", "trufor"), request_mode="fast")
    variant = build_forensic_prompt(
        ("probe", "trufor"), request_mode="fast", fast_first_look=True)
    deep = build_forensic_prompt(
        ("probe", "trufor"), request_mode="deep", fast_first_look=True)
    assert "FIRST LOOK" not in baseline
    assert "FIRST LOOK" in variant
    assert "support" in variant and "perspective" in variant and "boundary" in variant
    assert "Suspected Region: none" in variant
    assert "FIRST LOOK" not in deep


def test_shared_first_look_applies_to_both_modes_and_keeps_schemas():
    fast = build_forensic_prompt(("probe", "trufor"), request_mode="fast",
                                 first_look=True)
    deep = build_forensic_prompt(("probe", "trufor"), request_mode="deep",
                                 first_look=True)
    assert "FIRST LOOK" in fast and "FAST MODE" in fast
    assert '"whole_image_generation"' not in fast
    assert "FIRST LOOK" in deep and "DEEP TASK" in deep
    assert '"whole_image_generation"' not in deep
    assert '"local_manipulation"' in deep
    assert '"synthesis"' not in deep
    assert "DEEP MODE REPORT BASIS" in deep


def test_deep_prompt_keeps_overall_truth_schema_without_synthesis_field():
    prompt = build_forensic_prompt(("probe", "trufor"), request_mode="deep")
    assert "DEEP TASK" in prompt
    assert '"whole_image_generation"' not in prompt
    assert "do not output whole_image_generation" in prompt
    assert '"local_manipulation"' in prompt
    assert '"synthesis"' not in prompt
    assert "DEEP MODE REPORT BASIS" in prompt
    assert "served tool that was not called" in prompt


def test_both_correction_notes_require_a_reasoning_block():
    cnote = certainty_note(["certainty must be null"])
    onote = coverage_note([{"code": "overall_uncertain_with_fake_dimension"}])
    assert "<reasoning>" in cnote and "<verdict>" in cnote
    assert "只重新输出" not in cnote
    assert "<reasoning>" in onote and "<verdict>" in onote


def test_deep_prompt_opens_with_the_forensic_analyst_role():
    role = ("你是一名图像取证分析员。请分别判断总体真假与局部编辑。"
            "局部编辑可能肉眼难辨，请结合专家响应的位置、同区可靠性和"
            "原图证据作判断。")
    deep = build_forensic_prompt(("probe", "trufor", "pim"), request_mode="deep")
    fast = build_forensic_prompt(("probe", "trufor", "pim"), request_mode="fast")
    assert role in deep
    assert role not in fast
