#!/usr/bin/env python3
"""Build the feedback-text / action-permission comparison artifact."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
EXP9 = ROOT / "sft_data/final_validation_fixes_14199_9_20261226"
OUT = EXP9 / "analysis"


def main():
    minimal = json.loads(
        (OUT / "minimal_repro_positive_negative_14199_9.json").read_text(
            encoding="utf-8"))
    deep8 = json.loads(
        (OUT / "deep8_rounds_before_after_14199_9.json").read_text(
            encoding="utf-8"))
    issue05 = next(x for x in minimal["issues"]
                   if x.get("issue_id") == "KI-14199.8-05")
    issue04 = next(x for x in minimal["issues"]
                   if x.get("issue_id") == "KI-14199.8-04")
    e292 = next(c for c in deep8["cases"]
                if c["sample_id"] == "e2928dc7d2111dc478cd")
    # Locate the stored e292 round-0 message and current normal merge.
    normal_msg = issue05["normal_permission_after"]["message_excerpt"]
    rewrite_msg = issue05["rewrite_only_after"]["message_excerpt"]
    e292_round0 = e292["rounds"][0]
    comparison = {
        "schema": "feedback_action_permission_comparison_14199_9/1",
        "sources": [
            "analysis/minimal_repro_positive_negative_14199_9.json",
            "analysis/deep8_rounds_before_after_14199_9.json",
            "analysis/replay_validation_14199_9_cases.json",
            "tests/test_validator_fixes_14199_9.py",
        ],
        "scenarios": {
            "normal_last_check_with_certainty_merge": {
                "sample_id": "e2928dc7d2111dc478cd",
                "before_from_stored_trace": {
                    "message_index": 5,
                    "contradictory_lines": issue05[
                        "old_contradictory_lines"],
                    "contradiction": issue05[
                        "old_reproduced_contradiction"],
                    "old_certainty_note_has_rewrite_footer": issue05[
                        "old_certainty_note_has_rewrite_footer"],
                    "stored_permission": (
                        e292.get("historical_review_permission_audit", {})
                        .get("rounds") or [{}])[0].get("permission"),
                },
                "after_current_controller": issue05[
                    "normal_permission_after"],
                "action_contract": {
                    "protocol_mode": "normal",
                    "allowed_actions": [
                        "call_one_untried_expert", "rewrite_verdict"],
                    "allowed_tools": ["trufor", "pim"],
                    "model_protocol_mode": "normal",
                    "model_action": "retest (accepted)",
                    "parser": "normal wrapper accepts one <call_x> OR one "
                              "<verdict>; the model chose <call_trufor> and "
                              "expert_call_count increased 1->2",
                },
                "verification": "tests/test_validator_fixes_14199_9.py::"
                                "test_issue05_last_check_normal_retest_with_"
                                "certainty_merge",
            },
            "normal_permission_direct_legal_rewrite": {
                "description": "candidate_exclusion normal permission + "
                               "certainty invalid; model submits a legal "
                               "rewritten verdict without calling a tool",
                "after_action_contract": {
                    "protocol_mode": "normal",
                    "allowed_actions": [
                        "call_one_untried_expert", "rewrite_verdict"],
                    "allowed_tools": ["pim"],
                    "model_protocol_mode": "normal",
                    "model_action": "rewrite_verdict (accepted)",
                    "expert_call_count": 1,
                    "verdict_accepted": True,
                },
                "contradictory": False,
                "verification": "tests/test_validator_fixes_14199_9.py::"
                                "test_issue05_normal_permission_allows_direct_"
                                "legal_rewrite",
            },
            "rewrite_only_last_check_with_certainty_merge": {
                "description": "no applicable callable tool: permission final",
                "after_current_controller": issue05[
                    "rewrite_only_after"],
                "action_contract": {
                    "protocol_mode": "final",
                    "allowed_actions": ["rewrite_verdict_only"],
                    "allowed_tools": [],
                    "model_protocol_mode": "final",
                    "model_action": "rewrite_verdict",
                    "parser": "final wrapper accepts <reasoning> + "
                              "<verdict>, rejects <call_x>",
                },
                "verification": "tests/test_validator_fixes_14199_9.py::"
                                "test_issue05_rewrite_only_merge_has_no_"
                                "retest_action",
            },
            "budget_exhausted_forced_extra_final_only": {
                "budget_exhausted": {
                    "protocol_mode": "final",
                    "allowed_actions": ["rewrite_verdict_only"],
                    "footer": "closing_contract_cn(stage='rewrite_only')",
                },
                "forced_closing": {
                    "protocol_mode": "final",
                    "footer": "closing_contract_cn(stage='closing') / "
                              "_final_output_contract",
                },
                "extra_final_only": {
                    "protocol_mode": "final",
                    "footer": "closing_contract_cn(stage='extra_final_only')",
                },
                "verification": [
                    "tests/test_validator_fixes_14199_9.py::test_issue05_"
                    "permission_and_contract_are_single_source",
                    "tests/test_validator_fixes_14199_9.py::test_issue05_"
                    "budget_exhausted_and_forced_keep_no_tool_contract",
                    "tests/test_protocol_cleanup_14199_2c.py::"
                    "test_forced_closing_and_extra_final_only_use_closing_"
                    "contract",
                ],
            },
            "pure_structured_certainty_error": {
                "feedback": "结论字段检查 body (no action footer) + one "
                            "closing_contract_cn(stage='rewrite_only')",
                "body_has_action_footer": issue05[
                    "new_certainty_body_has_action_footer"],
                "verification": "tests/test_validator_fixes_14199_9.py::"
                                "test_issue05_standalone_certainty_rewrite_"
                                "only_feedback",
            },
        },
        "issue04_feedback_before_after": {
            "sample_id": "6536ada654766bb961b3",
            "old_feedback": "旧校验仅报告“局部编辑实际已测量，但结案文本声称"
                            "局部编辑尚未测量/无局部测量”，未定位 reasoning/report。",
            "new_feedback": issue04["historical_final_candidates"][0][
                "new_feedback"],
            "new_issue_details": issue04["historical_final_candidates"][0][
                "new_defects"],
            "new_fields": issue04["historical_final_candidates"][0][
                "new_fields"],
        },
        "message_excerpts": {
            "normal_last_check_after": normal_msg[-1600:],
            "rewrite_only_after": rewrite_msg[-1200:],
        },
    }
    (OUT / "feedback_action_permission_comparison_14199_9.json").write_text(
        json.dumps(comparison, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8")
    md = [
        "# §14.199.9 反馈文本与动作权限对照",
        "",
        "## 1. LAST CHECK normal + certainty 合并（e292 场景）",
        "- 修复前 trace msg#5 同时含互斥动作：",
        *[f"  - `{line[:240]}`" for line in issue05["old_contradictory_lines"]],
        "- 修复后 controller 同一反馈只保留 normal 协议：",
        f"  - `本轮按普通调查/裁决协议执行` = "
        f"{'本轮按普通调查/裁决协议执行' in normal_msg}",
        f"  - 含“不要调用任何工具/不要再调用工具” = "
        f"{('不要调用任何工具' in normal_msg or '不要再调用工具' in normal_msg)}",
        f"  - 含“仅重写裁决轮” = {'仅重写裁决轮' in normal_msg}",
        f"  - allowed_actions = {issue05['normal_permission_after']['allowed_actions']}",
        f"  - allowed_tools = {issue05['normal_permission_after']['allowed_tools']}",
        f"  - model_protocol_mode = "
        f"{issue05['normal_permission_after']['model_protocol_mode']}",
        f"  - model_action = {issue05['normal_permission_after']['model_action']}",
        f"  - verdict_accepted = "
        f"{issue05['normal_permission_after']['verdict_accepted']}",
        "",
        "## 2. rewrite-only 合并（无适用工具）",
        f"- controller 验证 passed = {issue05['rewrite_only_after']['passed']}",
        f"- 含结案/仅重写裁决轮 = {'本轮是结案/仅重写裁决轮' in rewrite_msg}",
        f"- 含普通调查/继续调查 = "
        f"{('普通调查/裁决协议' in rewrite_msg or '继续调查' in rewrite_msg)}",
        f"- allowed_actions = {issue05['rewrite_only_after']['allowed_actions']}",
        f"- allowed_tools = {issue05['rewrite_only_after']['allowed_tools']}",
        f"- model_protocol_mode = "
        f"{issue05['rewrite_only_after']['model_protocol_mode']}",
        f"- model_action = {issue05['rewrite_only_after']['model_action']}",
        f"- verdict_accepted = "
        f"{issue05['rewrite_only_after']['verdict_accepted']}",
        "",
        "## 3. 04 反馈定位（6536 原始 final candidate）",
        issue04["historical_final_candidates"][0]["new_feedback"],
        "",
        "## 4. 覆盖的场景",
        "- normal LAST CHECK + certainty 合并且模型重测：通过（expert_call_count 1→2）。",
        "- normal LAST CHECK + certainty 合并且模型直接重写合法裁决：通过（无工具调用，verdict_accepted=true）。",
        "- rewrite-only / budget exhausted / forced closing / extra final-only / 纯结构化 certainty 修正：均保持禁止工具、单一协议。",
        "- 单一动作协议来源：`_review_permission_decision` → `_effective_retest_permission` → `_review_protocol_footer` / allowed_actions / tracker / parser。",
    ]
    (OUT / "feedback_action_permission_comparison_14199_9.md").write_text(
        "\n".join(md) + "\n", encoding="utf-8")
    print("wrote", OUT / "feedback_action_permission_comparison_14199_9.json")


if __name__ == "__main__":
    main()
