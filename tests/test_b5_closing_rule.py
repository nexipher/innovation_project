"""B5: the deep local-closure rule must not leak into fast mode."""

from mllm.message_builder import build_forensic_prompt


def test_local_closure_rule_is_deep_only():
    deep = build_forensic_prompt(["probe", "trufor", "pim"],
                                 request_mode="deep")
    fast = build_forensic_prompt(["probe", "trufor", "pim"],
                                 request_mode="fast")
    needle = "content boundary, texture, or transition anomaly"
    assert needle in deep
    assert "same-region coincidence can support local_manipulation=Tampered" in deep
    assert "name which hotspot that explanation applies to" in deep
    assert "without a concrete regional/content basis" in deep
    assert needle not in fast
    assert "same-region coincidence can support" not in fast
