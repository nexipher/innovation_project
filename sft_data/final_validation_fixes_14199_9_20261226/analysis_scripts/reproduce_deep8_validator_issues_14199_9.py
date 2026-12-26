#!/usr/bin/env python3
"""§14.199.9 minimal reproductions, before/after positive/negative tests.

Read-only offline analysis: compares baseline 627c9e2a modules (loaded from
git show) with the current working tree on synthetic and stored-trace inputs.
No MLLM/expert/GPU calls, no trace mutation.
"""
from __future__ import annotations

import glob
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

FIX = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
EXP7 = FIX / "sft_data/eval260_version_selection_14199_7"
EXP8 = FIX / "sft_data/eval260_version_selection_14199_8_20261226"
EXP9 = FIX / "sft_data/final_validation_fixes_14199_9_20261226"
OUT = EXP9 / "analysis"
BASELINE_REF = "627c9e2a"
sys.path.insert(0, str(FIX))

from state_machine.controller import (  # noqa: E402
    _candidate_policy_gap,
    _effective_retest_permission,
    _review_permission_decision,
    _review_protocol_footer,
)
from state_machine.validation_pipeline import (  # noqa: E402
    evaluate_objective_facts,
    format_objective_feedback,
)
from utils import certainty as NEW_CERTAINTY  # noqa: E402
from utils.evidence_ledger import Ledger as NEW_LEDGER  # noqa: E402
from tests.test_validator_fixes_14199_9 import (  # noqa: E402
    FIXED_REASONING_VERDICT,
    STALE_REASONING_VERDICT,
    UNCERTAIN_FIXED_AFTER_TRUFOR,
    UNCERTAIN_LOW_CERTAINTY,
    _candidate_token,
    _run_controller,
    _normal_coverage_experts,
)
from tests.test_validation_pipeline_14189 import (  # noqa: E402
    CALL_PROBE,
    CALL_TRUFOR,
    REGISTRY,
    SERVED,
    TOOL_NAMES,
    _Expert,
    _tracker,
)


def _load_git_module(rel_path: str, module_name: str):
    src = subprocess.check_output(
        ["git", "show", f"{BASELINE_REF}:{rel_path}"], cwd=str(FIX),
        text=True)
    tmp = tempfile.mktemp(suffix=f"_{module_name}.py")
    Path(tmp).write_text(src, encoding="utf-8")
    spec = importlib.util.spec_from_file_location(module_name, tmp)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


OLD_LEDGER_MOD = _load_git_module(
    "utils/evidence_ledger.py", "old_evidence_ledger_14199_9")
OLD_PIPELINE_MOD = _load_git_module(
    "state_machine/validation_pipeline.py", "old_validation_pipeline_14199_9")
OLD_CERTAINTY_MOD = _load_git_module(
    "utils/certainty.py", "old_certainty_14199_9")
OLD_LEDGER = OLD_LEDGER_MOD.Ledger
OLD_EVAL = OLD_PIPELINE_MOD.evaluate_objective_facts

SIDS = ["e2928dc7d2111dc478cd", "67b90ce369425e70dd01",
        "6536ada654766bb961b3", "cd2cc0a2ca486160ad87",
        "3f2d77518d747525baf6", "aa47004b12ee417c71d1",
        "b82d43efc82e42278891", "310b6dc725250979af48"]


def load_trace(sid):
    path = glob.glob(str(EXP7 / f"deep/B0B2/*/traces/*_{sid}.json"))[0]
    return json.load(open(path, encoding="utf-8")), path


def ledger_for(tr, ledger_cls=NEW_LEDGER):
    return ledger_cls.from_session(
        tr["evidence_chain"], served=list(SERVED.values()),
        tool_names=TOOL_NAMES)


def pack(findings):
    return [{
        k: f.get(k) for k in (
            "kind", "severity", "source", "field", "value", "sentence",
            "why", "message", "details") if k in f}
        for f in findings]


def defects(findings):
    return [f for f in findings if f.get("severity") == "defect"]


def jwrite(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8")


def _function_hash(src: str, name: str) -> str:
    m = re.search(rf"^def {name}\(.*?(?=^def |\Z)", src, re.M | re.S)
    return hashlib.sha256((m.group(0) if m else "").encode()).hexdigest()


def issue01_tests():
    allowed_meta = [
        ("PIM 尚未调用，目前仍可用于复核。", "pim_expert", "availability"),
        ("PIM 若在同一区域返回高响应，也只能说明存在局部异常。",
         "pim_expert", "conditional"),
        ("PIM 仅提供异常热图，不提供图级分数和可靠性图。",
         "pim_expert", "capability"),
        ("即使调用 PIM，也不一定能够解决当前疑点。",
         "pim_expert", "conditional"),
        ("PIM 未调用，但 PIM 仅提供异常热图，不提供图级分数和可靠性图。",
         "pim_expert", "mixed_meta"),
        ("已执行记录显示局部工具trufor、pim仍可调用，但本轮为结案轮，不可再调用工具。",
         "trufor_expert", "availability_record"),
        ("PROBE 尚未调用，目前仍可用于复核。",
         "probe_dino_expert", "availability"),
        ("PROBE 若返回高分，也只能支持整体 Fake，不能单独证明局部编辑。",
         "probe_dino_expert", "conditional"),
        ("PROBE 仅返回整图分数，不提供局部热图。",
         "probe_dino_expert", "capability"),
        ("TruFor 尚未调用，目前仍可用于复核。",
         "trufor_expert", "availability"),
        ("TruFor 若返回高响应，也只能说明存在局部异常。",
         "trufor_expert", "conditional"),
        ("TruFor 仅提供异常热图，不提供图级分数和可靠性图。",
         "trufor_expert", "capability"),
        ("当前 TruFor 的所有候选均已排除，PIM 的响应若在相同区域，也需结合原图内容判断，但无证据表明其能改变局部结论。",
         "pim_expert", "conditional_consequence"),
        ("trufor/pim 尚未测量，且无视觉或证据表明存在局部编辑。",
         "trufor_expert", "e110_status_scope_preserved"),
        ("PIM 尚未调用，但画面自然，未见异常。", "pim_expert", "status_judgment"),
        ("PIM 若返回高响应，但无法证明编辑。", "pim_expert", "conditional_judgment"),
        ("若调用 trufor，其返回的局部编辑分数和异常图可提供更精确的编辑位置和强度。",
         "trufor_expert", "future_plan_consequence"),
        ("调用 trufor 后，将根据其返回的局部篡改分数、异常图和置信度图，判断是否存在局部编辑。",
         "trufor_expert", "future_plan_after_call"),
        ("TruFor 是局部编辑检测工具，可返回局部篡改分数、异常图和置信度图。",
         "trufor_expert", "capability_modal"),
    ]
    rejected_real = [
        ("PIM 返回了低响应。", "pim_expert", "fabricated_result"),
        ("PIM 未发现异常。", "pim_expert", "negative_result"),
        ("PIM 的热图显示该区域没有编辑。", "pim_expert", "heatmap_result"),
        ("PIM 在 c1 的响应为0.82。", "pim_expert", "value_result"),
        ("PIM 尚未调用，但 PIM 返回了低响应。", "pim_expert", "mixed_real"),
        ("PIM 尚未调用但返回了低响应。", "pim_expert", "mixed_no_comma"),
        ("PIM 尚未调用，但返回了低响应。", "pim_expert", "mixed_contrast"),
        ("PIM 尚未调用，但未发现异常。", "pim_expert", "mixed_negative"),
        ("PIM 尚未调用，但其响应为0.82。", "pim_expert", "anaphora_value"),
        ("PIM 尚未调用，该热图显示该区域没有编辑。", "pim_expert", "anaphora_heatmap"),
        ("若 PIM 返回低响应，则说明没有异常，但 PIM 返回了低响应。",
         "pim_expert", "conditional_mixed_real"),
        ("即使未调用 PIM，PIM 未发现异常。", "pim_expert", "conditional_mixed_negative"),
        ("PIM 若返回高响应，则 PIM 未发现异常。", "pim_expert", "conditional_mixed_negative"),
        ("PIM 若返回高响应，但实际返回了低响应。", "pim_expert", "conditional_contrast"),
        ("PIM 仅提供异常热图，不提供图级分数，但 PIM 返回了0.82响应。",
         "pim_expert", "capability_mixed_real"),
        ("PROBE 返回了低分。", "probe_dino_expert", "probe_result"),
        ("PROBE 尚未调用，但 PROBE 的响应为0.91。", "probe_dino_expert", "probe_mixed"),
        ("PROBE 仅返回整图分数0.91。", "probe_dino_expert", "probe_capability_value"),
        ("TruFor 返回了低响应。", "trufor_expert", "trufor_result"),
        ("TruFor 尚未测量，但其图级分数为0.2。", "trufor_expert", "trufor_mixed"),
        ("TruFor 仅返回了一个强候选。", "trufor_expert", "trufor_capability_value"),
    ]
    old_empty = OLD_LEDGER.from_session(
        [], served=list(SERVED.values()), tool_names=TOOL_NAMES)
    new_empty = NEW_LEDGER.from_session(
        [], served=list(SERVED.values()), tool_names=TOOL_NAMES)

    def eval_sentences(led, cases, expected_defect):
        rows = []
        for sentence, expected_source, subtype in cases:
            fs = pack(led.findings(sentence))
            defs = defects(fs)
            ok = bool(defs) if expected_defect else not defs
            rows.append({
                "sentence": sentence,
                "subtype": subtype,
                "expected_source": expected_source,
                "expected_defect": expected_defect,
                "observed_defects": defs,
                "passed": ok,
            })
        return rows

    old_allowed = eval_sentences(old_empty, allowed_meta, False)
    new_allowed = eval_sentences(new_empty, allowed_meta, False)
    old_rejected = eval_sentences(old_empty, rejected_real, True)
    new_rejected = eval_sentences(new_empty, rejected_real, True)
    # Original four historical trace sentences (trace ledger; real state).
    historical = []
    for sid, text, source, subtype in [
        ("e2928dc7d2111dc478cd",
         "已执行记录显示局部工具trufor、pim仍可调用，但本轮为结案轮，不可再调用工具。",
         "trufor_expert", "availability"),
        ("67b90ce369425e70dd01",
         "PIM 若在相同区域返回高响应，也仅能说明该区域存在局部异常，但无法证明是内容编辑，且 PIM 无可靠性图，其高响应不等同于高可靠性。",
         "pim_expert", "conditional"),
        ("3f2d77518d747525baf6",
         "当前 TruFor 的所有候选均已排除，PIM 的响应若在相同区域，也需结合原图内容判断，但无证据表明其能改变局部结论。",
         "pim_expert", "conditional"),
        ("b82d43efc82e42278891",
         "pim 工具尚未测量，但其仅返回异常热图，不提供图级分数和可靠性图，无法补充 trufor 的证据。",
         "pim_expert", "capability"),
    ]:
        tr, path = load_trace(sid)
        ofs = pack(ledger_for(tr, OLD_LEDGER).findings(text))
        nfs = pack(ledger_for(tr, NEW_LEDGER).findings(text))
        historical.append({
            "sample_id": sid, "sentence": text, "subtype": subtype,
            "trace": str(Path(path).relative_to(FIX)),
            "old_fabricated_for_source": any(
                f.get("kind") == "fabricated_expert_result"
                and f.get("source") == source for f in defects(ofs)),
            "new_fabricated_for_source": any(
                f.get("kind") == "fabricated_expert_result"
                and f.get("source") == source for f in defects(nfs)),
            "old_defects": defects(ofs), "new_defects": defects(nfs),
            "passed": (not any(
                f.get("kind") == "fabricated_expert_result"
                and f.get("source") == source for f in defects(nfs))),
        })
    return {
        "issue_id": "KI-14199.8-01",
        "allowed_meta": {"old": old_allowed, "new": new_allowed},
        "rejected_real_results": {"old": old_rejected, "new": new_rejected},
        "historical_trace_sentences": historical,
        "counts": {
            "allowed_total": len(old_allowed),
            "allowed_old_pass": sum(x["passed"] for x in old_allowed),
            "allowed_new_pass": sum(x["passed"] for x in new_allowed),
            "rejected_total": len(old_rejected),
            "rejected_old_pass": sum(x["passed"] for x in old_rejected),
            "rejected_new_pass": sum(x["passed"] for x in new_rejected),
            "historical_total": len(historical),
            "historical_old_false_positive": sum(
                x["old_fabricated_for_source"] for x in historical),
            "historical_new_false_positive": sum(
                x["new_fabricated_for_source"] for x in historical),
        },
        "all_new_passed": (
            all(x["passed"] for x in new_allowed)
            and all(x["passed"] for x in new_rejected)
            and all(x["passed"] for x in historical)),
    }


def issue02_03_tests():
    tr_cd, p_cd = load_trace("cd2cc0a2ca486160ad87")
    tr_310, p_310 = load_trace("310b6dc725250979af48")
    old_cd = ledger_for(tr_cd, OLD_LEDGER)
    new_cd = ledger_for(tr_cd, NEW_LEDGER)
    old_310 = ledger_for(tr_310, OLD_LEDGER)
    new_310 = ledger_for(tr_310, NEW_LEDGER)
    reason_cd = (
        '"suspicious_regions": [{"bbox": [293, 109, 832, 674], "reason": '
        '"TruFor 检测到该区域存在局部编辑候选，响应为 0.688（区域响应中等），'
        '同区可靠性为 0.639（较高），覆盖图像 22.2%。该区域包含主要文字，可能'
        '存在局部编辑。", "evidence": ["E-11d7cb54af"]}]')
    text_310_final = (
        "其他候选 c2、c3 响应均高于 0.55，可靠性高，但响应区域极小"
        "（<0.02%），无实际内容意义，不构成局部编辑证据。")
    text_310_v1 = (
        "其他候选 c2、c3 响应均低于 0.57，可靠性高，但响应区域极小"
        "（<0.02%）。")
    rows = []
    for label, led_old, led_new, text, expect_old_has, expect_new_pass in [
        ("cd2c_reason_json", old_cd, new_cd, reason_cd, True, True),
        ("cd2c_wrong_area_30.2", old_cd, new_cd,
         reason_cd.replace("22.2%", "30.2%"), True, False),
        ("cd2c_wrong_reliability_0.72", old_cd, new_cd,
         reason_cd.replace("0.639", "0.72"), True, False),
        ("cd2c_candidate_ownership_c2_0.688", old_cd, new_cd,
         "c2 响应为0.688。", False, False),
        ("310b_final_<0.02pct", old_310, new_310, text_310_final, True, True),
        ("310b_v1_<0.57_true_error", old_310, new_310, text_310_v1, True, False),
        ("310b_area_lt_0.31_true", old_310, new_310,
         "c1 热区面积小于0.31。", True, True),
        ("310b_area_lt_0.30_false", old_310, new_310,
         "c1 热区面积小于0.30。", True, False),
    ]:
        ofs = defects(pack(led_old.findings(text)))
        nfs = defects(pack(led_new.findings(text)))
        row = {
            "case": label, "sentence": text,
            "old_defects": ofs, "new_defects": nfs,
            "old_reproduced": bool(ofs),
            "new_pass": not nfs,
            "expected_old_has_defect": expect_old_has,
            "expected_new_pass": expect_new_pass,
            "passed": (bool(ofs) == expect_old_has
                       and (not nfs) == expect_new_pass),
        }
        rows.append(row)
    # Synthetic high_response_fraction distinction (PIM spatial summary).
    pim = _candidate_token(
        source="pim_expert", call_id="pim", evidence_id="E-pim",
        candidates={"c1": (0.8, None, 0.222072, 100)},
        extra={
            "region_summary": {"pim_high_response_fraction_global": 0.302029},
            "pim_region_check": {
                "actual_high_response": {
                    "high_response_pixels_global": 712228}},
        })
    new_pim = NEW_LEDGER.from_session(
        [pim], served=list(SERVED.values()), tool_names=TOOL_NAMES)
    for text, expect_pass in [
        ("PIM 高响应像素占比为30.2029%。", True),
        ("PIM 高响应像素占比为22.2%。", False),
        ("PIM 覆盖图像22.2%。", True),
        ("PIM 高响应像素为712228。", True),
    ]:
        nfs = defects(pack(new_pim.findings(text)))
        rows.append({
            "case": "high_response_fraction", "sentence": text,
            "new_defects": nfs, "new_pass": not nfs,
            "expected_new_pass": expect_pass,
            "passed": (not nfs) == expect_pass,
        })
    return {
        "issue_ids": ["KI-14199.8-02", "KI-14199.8-03"],
        "trace_cd2c": str(Path(p_cd).relative_to(FIX)),
        "trace_310b": str(Path(p_310).relative_to(FIX)),
        "cases": rows,
        "all_new_passed": all(x["passed"] for x in rows),
        "old_false_positive_cases": sum(1 for x in rows
                                        if x.get("old_reproduced")),
    }


def issue04_tests():
    token = _candidate_token()
    snapshot = _tracker(measured=("trufor",))
    old_led = OLD_LEDGER.from_session(
        [token], served=list(SERVED.values()), tool_names=TOOL_NAMES)
    new_led = NEW_LEDGER.from_session(
        [token], served=list(SERVED.values()), tool_names=TOOL_NAMES)
    base = {
        "verdict": "Uncertain", "local_manipulation": "Uncertain",
        "suspicious_regions": [], "certainty": None,
        "primary_evidence": ["trufor_expert"],
    }
    good_report = "TruFor 已测量（E-trufor），局部证据不足，故局部 Uncertain。"
    bad_report = "局部编辑尚未测量，无法判断。"
    stale_reasoning = "已测量局部编辑（trufor），但局部编辑尚未测量。"
    good_reasoning = "TruFor 已测量（E-trufor），局部 Uncertain。"

    def eval_side(evalf, led, reasoning, report):
        verdict = dict(base, report=report)
        raw = ("<reasoning>" + reasoning + "</reasoning>\n<verdict>"
               + json.dumps(verdict, ensure_ascii=False) + "</verdict>")
        res = evalf(
            raw, verdict, snapshot, [token],
            capabilities=REGISTRY, tool_names=TOOL_NAMES,
            served_sources=list(SERVED.values()), request_mode="deep",
            has_local_capability=True, ledger=led,
            ledger_findings=led.findings(raw))
        return res

    rows = []
    for label, reasoning, report in [
        ("reasoning_stale_report_good", stale_reasoning, good_report),
        ("reasoning_good_report_stale", good_reasoning, bad_report),
        ("both_stale", stale_reasoning, bad_report),
        ("both_good", good_reasoning, good_report),
    ]:
        ores = eval_side(OLD_EVAL, old_led, reasoning, report)
        nres = eval_side(evaluate_objective_facts, new_led, reasoning, report)
        old_defs = pack((ores.get("defects") or []))
        new_defs = pack((nres.get("defects") or []))
        new_full = nres.get("defects") or []
        feedback = (format_objective_feedback(
            new_full, allow_retest=False, request_mode="deep")
            if new_full else "")
        rows.append({
            "case": label,
            "old_defects": old_defs,
            "new_defects": new_defs,
            "new_fields": [
                (i.get("details") or {}).get("field") for i in new_full],
            "new_feedback": feedback,
            "old_has_field": any(
                (i.get("details") or {}).get("field") for i in old_defs),
            "new_has_field": all(
                bool((i.get("details") or {}).get("field")) for i in new_full)
                if new_full else True,
            "new_has_source_sentence": (
                all(bool((i.get("details") or {}).get("source_sentence"))
                    for i in new_full) if new_full else True),
            "new_has_actual_state": (
                all("E-trufor" in str(i.get("message"))
                    for i in new_full) if new_full else True),
        })
    # Real 6536/aa470 final candidate snapshots (evidence ids from each trace).
    historical = []
    for sid in ("6536ada654766bb961b3", "aa47004b12ee417c71d1"):
        tr, path = load_trace(sid)
        vp = tr["final_verdict"]["validation_pipeline"]
        v5 = vp["candidates"]["candidates"][-1]
        eid = None
        for token_i in tr["evidence_chain"]:
            if token_i.get("source") == "trufor_expert" and token_i.get("evidence_id"):
                eid = token_i["evidence_id"]
        snap = {
            "turn": 7,
            "global_investigation": {"status": "Measured", "measured_tools": ["probe"],
                "measurements": [{"tool": "probe", "expert": "probe_dino_expert",
                                  "evidence_id": "E-probe", "status": "measured"}]},
            "local_investigation": {"status": "Measured", "measured_tools": ["trufor"],
                "measurements": [{"tool": "trufor", "expert": "trufor_expert",
                                  "evidence_id": eid, "status": "measured"}]},
        }
        oled = ledger_for(tr, OLD_LEDGER)
        nled = ledger_for(tr, NEW_LEDGER)
        raw = v5["raw_output"]
        parsed = v5["parsed_verdict"]
        ores = OLD_EVAL(
            raw, parsed, snap, tr["evidence_chain"],
            capabilities=REGISTRY, tool_names=TOOL_NAMES,
            served_sources=list(SERVED.values()), request_mode="deep",
            has_local_capability=True, ledger=oled,
            ledger_findings=oled.findings(raw))
        nres = evaluate_objective_facts(
            raw, parsed, snap, tr["evidence_chain"],
            capabilities=REGISTRY, tool_names=TOOL_NAMES,
            served_sources=list(SERVED.values()), request_mode="deep",
            has_local_capability=True, ledger=nled,
            ledger_findings=nled.findings(raw))
        old_defs = pack(ores.get("defects") or [])
        new_full = nres.get("defects") or []
        new_defs = pack(new_full)
        historical.append({
            "sample_id": sid,
            "trace": str(Path(path).relative_to(FIX)),
            "candidate_id": v5.get("candidate_id"),
            "old_defects": old_defs,
            "new_defects": new_defs,
            "new_fields": [
                (i.get("details") or {}).get("field") for i in new_full],
            "new_messages": [i.get("message") for i in new_full],
            "new_feedback": format_objective_feedback(
                new_full, allow_retest=False, request_mode="deep")
                if new_full else "",
            "still_detected": bool(new_full),
            "located_reasoning": all(
                (i.get("details") or {}).get("field") == "reasoning"
                for i in new_full) if new_full else False,
            "report_acknowledged": all(
                "report 字段已正确记录" in str(i.get("message"))
                for i in new_full) if new_full else False,
        })
    return {
        "issue_id": "KI-14199.8-04",
        "synthetic_cases": rows,
        "historical_final_candidates": historical,
        "all_new_passed": (
            all(x["new_has_field"] and x["new_has_source_sentence"]
                and x["new_has_actual_state"] for x in rows)
            and all(x["still_detected"] and x["located_reasoning"]
                    and x["report_acknowledged"] for x in historical)),
    }


def _excerpt(text: str, limit: int = 3600) -> str:
    text = str(text or "")
    if len(text) <= limit:
        return text
    head = limit // 3
    tail = limit - head - 20
    return text[:head] + "\n...[middle omitted]...\n" + text[-tail:]


def issue05_tests(tmp_path):
    tr, path = load_trace("e2928dc7d2111dc478cd")
    msg = tr["conversations"][5]["value"]
    old_lines = [
        ln.strip() for ln in msg.splitlines()
        if ("不要调用任何工具" in ln or "本轮按普通调查/裁决协议执行" in ln
            or "仅重写裁决轮：只输出" in ln)]
    old_contradictory = bool(
        any("不要调用任何工具" in ln for ln in old_lines)
        and any("本轮按普通调查/裁决协议执行" in ln for ln in old_lines))
    old_cert_note = OLD_CERTAINTY_MOD.certainty_note(
        ["certainty must be null when the overall verdict is Uncertain"])
    new_cert_body = NEW_CERTAINTY.certainty_feedback_body(
        ["certainty must be null when the overall verdict is Uncertain"])
    # Normal permission + certainty merge through the real controller.
    result_normal, client_normal = _run_controller(
        tmp_path / "normal",
        [CALL_PROBE, UNCERTAIN_LOW_CERTAINTY, CALL_TRUFOR,
         UNCERTAIN_FIXED_AFTER_TRUFOR],
        experts=_normal_coverage_experts(), last_check=True,
        candidate_exclusion=False)
    normal_msgs = [
        t["value"] for t in result_normal["conversation"]
        if t["from"] == "user" and "LAST CHECK" in t["value"]]
    normal_msg = normal_msgs[0] if normal_msgs else ""
    normal_contradictory = (
        ("不要调用任何工具" in normal_msg
         or "不要再调用工具" in normal_msg)
        and "本轮按普通调查/裁决协议执行" in normal_msg)
    normal_audio_ok = bool(
        normal_msgs
        and "本轮按普通调查/裁决协议执行" in normal_msg
        and "结论字段检查" in normal_msg
        and not normal_contradictory
        and "不要调用任何工具" not in normal_msg
        and "不要再调用工具" not in normal_msg
        and "仅重写裁决轮" not in normal_msg
        and client_normal.protocol_modes == ["normal"] * 4
        and result_normal["expert_call_count"] == 2)
    normal_round = result_normal["final_verdict"][
        "review_action_permission_audit"]["rounds"][0]
    # Rewrite-only LAST CHECK + certainty merge (no applicable tool).
    bad_generic = (
        '<reasoning>局部整体自然，未见明显接缝。</reasoning>\n<verdict>'
        '{"verdict": "Real", "whole_image_generation": "Real", '
        '"local_manipulation": "Not tampered", "suspicious_regions": [], '
        '"certainty": "Very sure", "primary_evidence": [], '
        '"synthesis": "画面自然，没有明显编辑痕迹。", '
        '"report": "画面自然，未见明显异常。"}</verdict>')
    clean = (
        '<reasoning>TruFor 已测量；c1 的热区位于水印，水印文字和边界清楚，'
        '已逐项排除。局部整体自然。</reasoning>\n<verdict>'
        '{"verdict": "Real", "whole_image_generation": "Real", '
        '"local_manipulation": "Not tampered", "suspicious_regions": [], '
        '"certainty": "High", "primary_evidence": ["trufor_expert"], '
        '"synthesis": "整图真实，c1 的水印可解释热区。", '
        '"report": "TruFor 已测量；c1 位于水印，已排除。"}</verdict>')
    result_rewrite, client_rewrite = _run_controller(
        tmp_path / "rewrite",
        [CALL_TRUFOR, bad_generic, clean],
        experts={"trufor_expert": _Expert("trufor_expert", 0.9,
                                          with_map=True)},
        last_check=True, candidate_exclusion=True)
    rewrite_msgs = [
        t["value"] for t in result_rewrite["conversation"]
        if t["from"] == "user" and "LAST CHECK" in t["value"]]
    rewrite_msg = rewrite_msgs[0] if rewrite_msgs else ""
    rewrite_ok = bool(
        rewrite_msgs
        and "本轮是结案/仅重写裁决轮" in rewrite_msg
        and "普通调查/裁决协议" not in rewrite_msg
        and "继续调查" not in rewrite_msg
        and "仅可使用当前仍可调用" not in rewrite_msg
        and "结论字段检查" in rewrite_msg
        and client_rewrite.protocol_modes == ["normal", "normal", "final"]
        and result_rewrite["final_verdict"]["final_status"]["verdict_accepted"])
    return {
        "issue_id": "KI-14199.8-05",
        "historical_trace": str(Path(path).relative_to(FIX)),
        "historical_message_index": 5,
        "old_contradictory_lines": old_lines,
        "old_reproduced_contradiction": old_contradictory,
        "old_certainty_note_has_rewrite_footer": (
            "不要调用任何工具" in old_cert_note
            and "仅重写裁决轮" in old_cert_note),
        "new_certainty_body_has_action_footer": any(
            phrase in new_cert_body for phrase in (
                "不要调用任何工具", "不要再调用工具", "仅重写裁决轮",
                "普通调查/裁决协议", "继续调查")),
        "normal_permission_after": {
            "message_excerpt": _excerpt(normal_msg),
            "contradictory": normal_contradictory,
            "protocol_modes": client_normal.protocol_modes,
            "expert_call_count": result_normal["expert_call_count"],
            "allowed_actions": normal_round["permission"]["allowed_actions"],
            "allowed_tools": normal_round["permission"]["allowed_tools"],
            "model_protocol_mode": normal_round["model_protocol_mode"],
            "model_action": normal_round["model_action"],
            "verdict_accepted": result_normal["final_verdict"][
                "final_status"]["verdict_accepted"],
            "passed": normal_audio_ok,
        },
        "rewrite_only_after": {
            "message_excerpt": _excerpt(rewrite_msg),
            "protocol_modes": client_rewrite.protocol_modes,
            "allowed_actions": result_rewrite["final_verdict"][
                "review_action_permission_audit"]["rounds"][0][
                    "permission"]["allowed_actions"],
            "allowed_tools": result_rewrite["final_verdict"][
                "review_action_permission_audit"]["rounds"][0][
                    "permission"]["allowed_tools"],
            "model_protocol_mode": result_rewrite["final_verdict"][
                "review_action_permission_audit"]["rounds"][0][
                    "model_protocol_mode"],
            "model_action": result_rewrite["final_verdict"][
                "review_action_permission_audit"]["rounds"][0][
                    "model_action"],
            "verdict_accepted": result_rewrite["final_verdict"][
                "final_status"]["verdict_accepted"],
            "passed": rewrite_ok,
        },
        "all_new_passed": bool(
            normal_audio_ok and rewrite_ok
            and not any(phrase in new_cert_body for phrase in (
                "不要调用任何工具", "不要再调用工具", "仅重写裁决轮",
                "普通调查/裁决协议", "继续调查"))),
    }


def issue06_preserved():
    prior = json.load(open(
        EXP8 / "analysis/deep8_validator_repros_14199_8.json",
        encoding="utf-8"))
    p06 = next(x for x in prior["issues"]
               if x["issue_id"] == "KI-14199.8-06")
    rows = []
    for row in p06.get("observed") or []:
        sid = row["sample_id"]
        tr, path = load_trace(sid)
        cands = []
        for m in tr["conversations"]:
            val = str(m.get("value") or "")
            if '"candidate_regions"' in val:
                try:
                    d = json.loads(val)
                except Exception:
                    continue
                cands = d.get("candidate_regions") or []
        output = str((tr["conversations"][-1]
                      if tr["conversations"] else {}).get("value") or "")
        gap = _candidate_policy_gap(
            output, cands,
            {"local_manipulation": tr["final_verdict"].get(
                "local_manipulation")})
        current_compact = None if gap is None else {
            "candidate_ids": gap.get("candidate_ids"),
            "reasons": gap.get("reasons")}
        prior_compact = row.get("candidate_policy_gap")
        rows.append({
            "sample_id": sid,
            "prior_gap_detected": prior_compact is not None,
            "current_gap_detected": current_compact is not None,
            "matches_prior": current_compact == prior_compact,
            "prior_gap": prior_compact,
            "current_gap": current_compact,
        })
    old_src = subprocess.check_output(
        ["git", "show", f"{BASELINE_REF}:state_machine/controller.py"],
        cwd=str(FIX), text=True)
    new_src = (FIX / "state_machine/controller.py").read_text(encoding="utf-8")
    old_hash = _function_hash(old_src, "_candidate_policy_gap")
    new_hash = _function_hash(new_src, "_candidate_policy_gap")
    return {
        "issue_id": "KI-14199.8-06",
        "scope": "not modified in §14.199.9 (historical reproduction preserved)",
        "prior_repro": str(
            (EXP8 / "analysis/deep8_validator_repros_14199_8.json")
            .relative_to(FIX)),
        "cases": rows,
        "all_match_prior": all(x["matches_prior"] for x in rows),
        "candidate_policy_gap_function_sha_old": old_hash,
        "candidate_policy_gap_function_sha_new": new_hash,
        "candidate_policy_gap_unchanged": old_hash == new_hash,
        "preserved": bool(
            all(x["matches_prior"] for x in rows)
            and old_hash == new_hash),
    }


def main():
    with tempfile.TemporaryDirectory() as td:
        results = {
            "schema": "minimal_repro_positive_negative_14199_9/1",
            "baseline_ref": BASELINE_REF,
            "new_modules": "working tree §14.199.9",
            "model_or_expert_execution": False,
            "issues": [
                issue01_tests(),
                issue02_03_tests(),
                issue04_tests(),
                issue05_tests(Path(td)),
                issue06_preserved(),
            ],
        }
    all_ok = all(x.get("all_new_passed", x.get("preserved"))
                 for x in results["issues"])
    results["all_new_passed"] = bool(all_ok)
    jwrite(OUT / "minimal_repro_positive_negative_14199_9.json", results)
    print(json.dumps({
        "schema": results["schema"],
        "baseline_ref": BASELINE_REF,
        "all_new_passed": results["all_new_passed"],
        "per_issue": {
            (x.get("issue_id") or "+".join(x.get("issue_ids") or [])): {
                k: v for k, v in x.items()
                if k in ("counts", "all_new_passed", "preserved",
                         "old_reproduced_contradiction",
                         "old_reproduced_positive_false_reject",
                         "old_reproduced_negative_false_reject")}
            for x in results["issues"]},
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
