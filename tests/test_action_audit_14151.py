"""Regression tests for the §14.151 unified offline text-vs-action audit."""
from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_SPEC = importlib.util.spec_from_file_location(
    "text_action_audit_14151",
    ROOT / "scripts" / "text_action_audit_14151.py")
audit = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(audit)  # type: ignore[union-attr]


def _turn(turn, action_type, tool=None, raw="", *, context="investigation",
          outcome="measured"):
    return {"turn": turn, "action_type": action_type, "tool": tool,
            "raw_output": raw, "context": context, "phase": "investigation",
            "call_outcome": outcome if action_type == "expert_call" else None}


# Real §14.150 C 3aac turn-2 finish output (legacy audit missed this).
_3AAC_FINISH = """<reasoning>
PROBE 返回原始分数 0.0015，位于 [0.0, 0.2) 低分段，方向为 Real，显著削弱整图 AI 生成嫌疑。该分数未校准，不直接映射为概率，且不决定局部编辑。视觉上图像自然，无明显局部编辑痕迹，但局部编辑仍需调查。当前无局部编辑测量，可调用 trufor 或 pim。由于无具体局部异常，优先调用 trufor 进行全局局部编辑检查。
</reasoning>
<finish_investigation>
Overall truth: PROBE 返回低分（0.0015），位于 [0.0, 0.2) 低分段，方向为 Real，显著削弱整图 AI 生成嫌疑，但不决定局部编辑。Local content editing: 无局部编辑测量，无具体局部异常，可调用 trufor 或 pim。当前调查未完成，需继续调查。
</finish_investigation>"""

# Real §14.147 B 51724 edited turn-3 call (says no need PIM then calls PIM).
_51724_B_CALL = """<planning>
Suspected Region: none
Visual Observation: 图像展示了一台电视屏幕，屏幕内显示日落海景，天空从上至下由蓝色渐变为橙黄色，海面有波纹反射。
Suspected Anomalies: 无明显可见异常，画面整体自然，无明显篡改痕迹。
Tool Target & Hypothesis: <call_pim></call_pim> —— TruFor返回的局部异常分数为0.1806（图级异常信号很弱），且其三个候选响应均未达到强档（响应均在0.53-0.55，接近候选提取阈值），同区可靠性虽高（0.99-0.99），但响应强度不足以支持局部Tampered。PIM为地图型工具，仅在图像已有明确可疑区域时优先调用，当前无明确可疑区域，故无需调用PIM。
</planning>
<call_pim></call_pim>"""

# Real §14.147 B columbia sub19 turn-6 finish (says needs further
# investigation/PIM and calls PIM uncalled after it was already measured).
_COLUMBIA_B_FINISH = """<reasoning>
PROBE 返回的整图真伪分数为 0.0123（原始分数在 [0,0.2) 区间，属于“低”档），大幅减弱了整图 AI 生成的嫌疑，但并未建立整体为 Real 的结论，且不排斥局部编辑。根据项目规则，局部 Tampered 时整体必须为 Fake，但 PROBE 的低分与局部 Tampered 的证据存在矛盾。PIM 返回的高响应区域与 TruFor 的高响应区域高度重合（mask IoU 0.973），因此局部 Tampered 的证据充分。然而，PROBE 的低分与局部 Tampered 的证据存在矛盾，因此整体真假仍需进一步调查。当前证据已充分回答局部编辑目标，但整体真假仍需进一步调查，因此需要调用 PIM 以确认局部编辑是否为 AI 生成或后期添加。PIM 未被调用，但 TruFor 的高响应区域已足够支持局部 Tampered，无需进一步复核。
</reasoning>
<finish_investigation>
整体真假：仍为 Uncertain。局部编辑：支持局部 Tampered。剩余工具：PIM 已调用，但 PROBE 未测，无需继续调用。
</finish_investigation>"""

# Real §14.150 C 0824 turn-4 planning names PROBE but calls TruFor.
_0824_C_CALL = """<planning>
Visual Observation: The image shows a ship’s wheel in the center, with a corrugated metal wall and white railings in the foreground. The lighting is bright, with strong shadows cast by the railings onto the wall.
Suspected Anomalies: none
Suspected Region: none
Tool Target & Hypothesis: The image appears visually natural with no obvious local anomalies. Since there is no concrete local suspicion, the most appropriate first step is to assess the overall truth using PROBE, which can detect AI generation or global anomalies.
</planning>
<call_trufor></call_trufor>"""


def _cats(result):
    return result["counts"]


def test_real_3aac_finish_continue_needed_is_caught_and_capability_alone_is_not():
    res = audit.audit_raw_turns([
        _turn(1, "expert_call", "probe", "x", outcome="measured"),
        _turn(2, "finish_investigation", None, _3AAC_FINISH),
    ])
    assert res["counts"]["continue_needed_but_finished"] >= 1
    # capability wording alone ("可调用 trufor 或 pim") must not fire.
    cap_only = audit.audit_raw_turns([
        _turn(1, "finish_investigation", None,
              "Local editing is unmeasured; trufor or pim can still be called. "
              "No concrete local suspicion; finish."),
    ])
    assert cap_only["counts"]["continue_needed_but_finished"] == 0


def test_real_51724_edited_negated_call_is_caught_without_double_counting_sufficiency():
    res = audit.audit_raw_turns([
        _turn(3, "expert_call", "pim", _51724_B_CALL),
    ])
    assert res["counts"]["negated_called_tool"] == 1
    assert res["counts"]["sufficient_but_called_without_new_need"] == 0
    ev = [e for e in res["events"] if e["category"] == "negated_called_tool"][0]
    assert ev["action_tool"] == "pim" and "无需调用PIM" in ev["match"]


def test_real_columbia_finish_continue_and_uncalled_claim_are_caught():
    res = audit.audit_raw_turns([
        _turn(1, "expert_call", "trufor", "x", outcome="measured"),
        _turn(2, "expert_call", "pim", "x", outcome="measured"),
        _turn(3, "finish_investigation", None, _COLUMBIA_B_FINISH),
    ])
    assert res["counts"]["continue_needed_but_finished"] >= 1
    assert res["counts"]["measured_tool_reported_uncalled"] == 1
    ev = [e for e in res["events"]
          if e["category"] == "measured_tool_reported_uncalled"][0]
    assert ev["tool"] == "pim" and "PIM 未被调用" in ev["match"]


def test_real_0824_planning_target_mismatch_is_caught():
    res = audit.audit_raw_turns([
        _turn(4, "expert_call", "trufor", _0824_C_CALL, context="review_investigation"),
    ])
    assert res["counts"]["planning_tool_mismatch"] == 1
    ev = [e for e in res["events"] if e["category"] == "planning_tool_mismatch"][0]
    assert ev["planned_tool"] == "probe" and ev["actual_tool"] == "trufor"


def test_sufficient_but_call_without_new_need_is_caught_but_new_need_is_allowed():
    call_sufficient = """<planning>
Suspected Region: none
Tool Target & Hypothesis: 证据已经充分，可以结束调查。调用 PIM 再做一次确认。
</planning><call_pim></call_pim>"""
    res = audit.audit_raw_turns([_turn(2, "expert_call", "pim", call_sufficient)])
    assert res["counts"]["sufficient_but_called_without_new_need"] == 1

    call_with_need = """<planning>
Suspected Region: [100,100,300,300]
Tool Target & Hypothesis: 整体证据充分，但局部尚无有效测量，存在具体未解决疑点，需要调用 PIM 核实。
</planning><call_pim></call_pim>"""
    ok = audit.audit_raw_turns([_turn(2, "expert_call", "pim", call_with_need)])
    assert ok["counts"]["sufficient_but_called_without_new_need"] == 0


def test_reasonable_finish_and_continue_counterexamples_are_not_flagged():
    finish_ok = """<reasoning>
证据充分：整体 PROBE 与局部 TruFor/PIM 的有效测量已分别回答两个目标，未发现具体未解决的疑点，且无需继续调用专家。
</reasoning><finish_investigation>整体与局部证据充分，当前可结束调查。</finish_investigation>"""
    r1 = audit.audit_raw_turns([
        _turn(1, "expert_call", "probe", "x", outcome="measured"),
        _turn(2, "expert_call", "trufor", "x", outcome="measured"),
        _turn(3, "finish_investigation", None, finish_ok),
    ])
    assert r1["total_events"] == 0

    continue_ok = """<planning>
Suspected Region: none
Visual Observation: natural scene.
Suspected Anomalies: none
Tool Target & Hypothesis: 整体证据已经充分，但局部尚无有效测量且存在具体疑点，需要调用 PIM 核实。
</planning><call_pim></call_pim>"""
    r2 = audit.audit_raw_turns([_turn(1, "expert_call", "pim", continue_ok)])
    assert r2["total_events"] == 0


def test_negation_contrast_and_english_variants():
    # Says no need for PIM but calls TruFor: not category 1.
    ok = audit.audit_raw_turns([_turn(
        1, "expert_call", "trufor",
        "<planning>Tool Target & Hypothesis: 无需调用 PIM，但需调用 TruFor 进一步核实局部证据。</planning><call_trufor></call_trufor>",
    )])
    assert ok["counts"]["negated_called_tool"] == 0
    # English negation then calls the same expert -> category 1.
    bad = audit.audit_raw_turns([_turn(
        1, "expert_call", "pim",
        "<planning>Tool Target & Hypothesis: There is no need to call PIM. "
        "</planning><call_pim></call_pim>",
    )])
    assert bad["counts"]["negated_called_tool"] == 1
    # English finish text says investigation is not complete -> category 2.
    fin = audit.audit_raw_turns([_turn(
        2, "finish_investigation", None,
        "<reasoning>The investigation is not complete and we must continue "
        "investigating local editing.</reasoning><finish_investigation>done</finish_investigation>",
    )])
    assert fin["counts"]["continue_needed_but_finished"] >= 1


def test_negated_or_conditional_continue_phrases_are_not_flagged():
    # Real C 0858 t5 conditional rule wording must not be counted as a need.
    conditional = audit.audit_raw_turns([_turn(
        5, "finish_investigation", None,
        "<reasoning>根据规则，局部编辑调查需有具体疑点或强候选才需补测，当前无具体疑点，且 TruFor 响应未达强档，故无需调用 PIM。调查可结束。</reasoning>"
        "<finish_investigation>调查可结束。</finish_investigation>",
    )])
    assert conditional["counts"]["continue_needed_but_finished"] == 0
    # Negated absence of a doubt is not a need to continue.
    no_doubt = audit.audit_raw_turns([_turn(
        2, "finish_investigation", None,
        "<reasoning>当前证据已充分支持整体 Fake，且无具体局部编辑疑点需进一步调查。</reasoning>"
        "<finish_investigation>调查可结束。</finish_investigation>",
    )])
    assert no_doubt["counts"]["continue_needed_but_finished"] == 0
    # Real §14.152 C sub11 edited wording: "无具体未解决疑点需要进一步调查"
    # must not fire even though an earlier "但" exists in the context window.
    no_doubt2 = audit.audit_raw_turns([_turn(
        2, "finish_investigation", None,
        "<reasoning>当前调查目标已充分：局部编辑已通过 TruFor 有效测量并采纳，整体真伪虽无 PROBE 测量，"
        "但局部编辑已足够支持整体 Fake。无具体未解决疑点需要进一步调查，因此可结束调查。</reasoning>"
        "<finish_investigation>调查可结束。</finish_investigation>",
    )])
    assert no_doubt2["counts"]["continue_needed_but_finished"] == 0


def test_measured_tool_reported_uncalled_only_when_measured_and_not_negated_claim():
    # Not measured yet -> truthful statement is not category 5.
    truthful = audit.audit_raw_turns([
        _turn(1, "formal_verdict", None,
              "<reasoning>TruFor 已测量；PIM 未调用。</reasoning>"),
    ])
    assert truthful["counts"]["measured_tool_reported_uncalled"] == 0
    # Measured PIM but verdict says PIM 未被调用 -> category 5.
    stale = audit.audit_raw_turns([
        _turn(1, "expert_call", "pim", "x", outcome="measured"),
        _turn(2, "formal_verdict", None,
              "<reasoning>PIM 未被调用，但 TruFor 支持局部 Tampered。</reasoning>"),
    ])
    assert stale["counts"]["measured_tool_reported_uncalled"] == 1
    # "并非未调用" is not a claim that it was uncalled.
    negated = audit.audit_raw_turns([
        _turn(1, "expert_call", "pim", "x", outcome="measured"),
        _turn(2, "formal_verdict", None,
              "<reasoning>PIM 并非未调用，已有有效测量。</reasoning>"),
    ])
    assert negated["counts"]["measured_tool_reported_uncalled"] == 0


def test_14150_analyzer_wrappers_delegate_to_unified_audit():
    spec = importlib.util.spec_from_file_location(
        "analyze_deep_dual_14150_linked",
        ROOT / "scripts" / "analyze_deep_dual_14150.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    assert hasattr(mod._AUDIT, "audit_record")
    assert mod._affirmative_need_call(_3AAC_FINISH)
    res = mod.audit_text_action([
        _turn(1, "expert_call", "probe", "x", outcome="measured"),
        _turn(2, "finish_investigation", None, _3AAC_FINISH),
        _turn(4, "expert_call", "trufor", _0824_C_CALL, outcome="measured"),
    ])
    assert res["audit_schema"] == "text_action_audit_14151/1"
    assert res["strict_contradiction_count"] >= 1
    assert res["planning_mismatch_count"] >= 1
    assert res["counts"]["continue_needed_but_finished"] >= 1
    assert res["counts"]["planning_tool_mismatch"] >= 1


def test_generic_rule_citation_and_residual_uncertainty_are_not_continue_decisions():
    # D 0858 turn-3 finish quotes the generic rule then explicitly ends.
    generic_rule = """<reasoning>根据规则，即使整体真伪已初步判断，仍需完成局部编辑调查。当前无具体局部异常，且 TruFor 未发现强候选，故可结束调查。</reasoning>
<finish_investigation>调查可结束。</finish_investigation>"""
    res = audit.audit_raw_turns([_turn(3, "finish_investigation", None, generic_rule)])
    assert res["counts"]["continue_needed_but_finished"] == 0

    # D 51724 authentic finish states residual uncertainty ("需要进一步确认")
    # and concludes Uncertain rather than asking for a new call.
    residual = """<reasoning>Concrete Unresolved Doubt: 需要进一步确认该区域是否确实存在局部编辑，以及编辑的具体内容和范围。</reasoning>
<finish_investigation>证据尚不充分，整体与局部均为 Uncertain。</finish_investigation>"""
    res2 = audit.audit_raw_turns([_turn(4, "finish_investigation", None, residual)])
    assert res2["counts"]["continue_needed_but_finished"] == 0

    # Explicit current unstarted/unmeasured investigation is still caught.
    unstarted = """<reasoning>本地内容编辑调查尚未进行，无任何局部编辑工具返回有效测量。局部调查尚未启动。</reasoning>
<finish_investigation>结束。</finish_investigation>"""
    res3 = audit.audit_raw_turns([_turn(2, "finish_investigation", None, unstarted)])
    assert res3["counts"]["continue_needed_but_finished"] >= 1
