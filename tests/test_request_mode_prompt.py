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
    assert "FAST MODE — OVERALL VERDICT ONLY" in fast
    assert "TRUFOR METRIC ROLES" in fast
    assert "LOCAL EVIDENCE ADOPTION" in fast
    assert "PIM AUTONOMOUS REVIEW" in fast
    assert "Trustworthy local evidence can support overall Fake on its own" in fast
    assert "local image signal is strong, or a specific content region has a strong candidate" in fast
    assert "even if the scene looks natural" in fast
    assert "Do NOT reject strong local evidence solely by visual naturalness" in fast
    assert "must match the ACTUAL hotspot's location, extent and selectivity" in fast
    assert "response_band`, `reliability_band`, `strong_candidate`, `strength_basis`" in fast
    assert "strong_candidate` is an evidence-strength flag, not a label and not required for Fake" in fast
    assert "absence of a score is NOT a reason to dismiss PIM" in fast
    assert "no fixed order, no minimum call count" in fast
    assert "controller never forces a call" in fast
    assert "do NOT establish overall Real" in fast
    assert "do NOT exclude later local editing" in fast
    assert "NOT counter-evidence against credible local expert evidence" in fast
    assert "LOW points to Real" not in fast
    assert "ONE ACTION PER RESPONSE — UNIFIED OUTPUT PROTOCOL" in fast
    assert "REAL CLOSING" in fast
    assert "existing single Real review" in fast
    assert "FAST ACTION PROTOCOL" not in fast
    assert "FAST LOCAL EVIDENCE" not in fast
    assert "<closing>" not in fast
    assert "<closing_reason>" not in fast
    assert "TRUFOR METRIC ROLES" not in deep
    assert "LOCAL EVIDENCE ADOPTION" not in deep
    assert "PIM AUTONOMOUS REVIEW" not in deep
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
