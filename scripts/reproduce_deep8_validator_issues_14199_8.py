#!/usr/bin/env python3
"""§14.199.8 offline minimal reproductions for new validator/feedback engineering issues.

Read-only: imports runtime code, never modifies runtime code, never calls a model.
"""
from __future__ import annotations

import glob
import json
import re
import sys
from pathlib import Path

FIX = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
EXP7 = FIX / "sft_data/eval260_version_selection_14199_7"
OUT = FIX / "sft_data/eval260_version_selection_14199_8_20261226/analysis"
sys.path.insert(0, str(FIX))
from utils.evidence_ledger import Ledger  # noqa: E402
from state_machine.validation_pipeline import evaluate_objective_facts  # noqa: E402
from state_machine.controller import _candidate_policy_gap  # noqa: E402

SIDS = ["e2928dc7d2111dc478cd", "67b90ce369425e70dd01", "6536ada654766bb961b3",
        "cd2cc0a2ca486160ad87", "3f2d77518d747525baf6", "aa47004b12ee417c71d1",
        "b82d43efc82e42278891", "310b6dc725250979af48"]


def load_trace(sid):
    p = glob.glob(str(EXP7 / f"deep/B0B2/*/traces/*_{sid}.json"))[0]
    return json.load(open(p, encoding="utf-8")), p


def ledger_for(tr):
    served = ["probe_dino_expert", "trufor_expert", "pim_expert"]
    names = {"probe_dino_expert": "probe_button", "trufor_expert": "trufor",
             "pim_expert": "pim"}
    return Ledger.from_session(tr["evidence_chain"], served=served,
                               tool_names=names)


def pack_findings(fs):
    out = []
    for f in fs:
        out.append({k: f.get(k) for k in (
            "kind", "severity", "source", "field", "value", "sentence",
            "why", "message") if k in f})
    return out


def main():
    repros = []

    # KI-14199.8-01: unrun expert availability / conditional / capability clause
    cases = [
        ("e2928dc7d2111dc478cd",
         "已执行记录显示局部工具trufor、pim仍可调用，但本轮为结案轮，不可再调用工具。",
         "trufor_expert", "availability"),
        ("67b90ce369425e70dd01",
         "PIM 若在相同区域返回高响应，也仅能说明该区域存在局部异常，但无法证明是内容编辑，且 PIM 无可靠性图，其高响应不等同于高可靠性。",
         "pim_expert", "conditional_hypothetical"),
        ("3f2d77518d747525baf6",
         "当前 TruFor 的所有候选均已排除，PIM 的响应若在相同区域，也需结合原图内容判断，但无证据表明其能改变局部结论。",
         "pim_expert", "conditional_hypothetical"),
        ("b82d43efc82e42278891",
         "pim 工具尚未测量，但其仅返回异常热图，不提供图级分数和可靠性图，无法补充 trufor 的证据。",
         "pim_expert", "tool_capability"),
    ]
    one = []
    for sid, text, source, subtype in cases:
        tr, p = load_trace(sid)
        led = ledger_for(tr)
        fs = pack_findings(led.findings(text))
        one.append({"sample_id": sid, "sentence": text, "expected_source": source,
                    "subtype": subtype, "trace": str(Path(p).relative_to(FIX)),
                    "observed_findings": fs,
                    "reproduced": any(f.get("kind") == "fabricated_expert_result"
                                      and f.get("source") == source for f in fs)})
    repros.append({
        "issue_id": "KI-14199.8-01",
        "title": "fabricated_expert_result 对未调用专家的可调用状态/条件假设/工具能力说明误报",
        "runtime_code_unchanged": True,
        "code_locations": [
            "utils/evidence_ledger.py:2120-2153 (_sentence_findings: named subject update + fabricated_expert_result)",
            "utils/evidence_ledger.py:2870-2939 (_STATUS_ONLY_CLAUSE_RE/_is_non_execution_status_clause/_is_claim)",
            "utils/evidence_ledger.py:48-85 (_split_clauses loses conditional/status context across commas): conditional clause updates subjects because only non-execution-status clauses reset; anaphora 其 binds status_subjects; availability 仍可调用 is not status-only; generic RESULT_VERBS 显示/说明/表明/返回 make claims",
        ],
        "minimal_repro": "Ledger.from_session(evidence_chain, served=[...]).findings(<sentence>) -> fabricated_expert_result",
        "observed": one,
        "reproduced": all(x["reproduced"] for x in one),
        "all_reproduced": all(x["reproduced"] for x in one),
        "why_false_positive": "四个句子均未声称未调用专家产生了测量 token：分别为“仍可调用”状态、若…也仅能…条件假设、无证据表明其能改变…否定假设、工具能力说明（仅返回异常热图）。模型在 67b9/3f2d 的其它句子确有真实错误，但本条 finding 本身是误报；在 e292/b82d 中该误报直接进入拒绝链。",
        "fix_suggestion": "在 _sentence_findings 中：(1) 条件假设子句（若/如果/假设…）不更新后续 subjects，或把 conditional 上下文传递到同一句后续分句；(2) 状态子句扩充识别 仍可调用/可调用/仅返回/不提供…能力描述，且其 anaphoric 后句不当作结果陈述；(3) 对 RESULT_VERBS 的 显示/说明/表明/返回，要求存在明确的已投递结果宾语或过去时测量语义，排除 无证据表明…/仅返回异常热图/仍可调用 等工具元信息；(4) 增加上述 4 条回归测试。",
    })

    # KI-14199.8-02: misattributed_field on cd2c area coverage inside JSON suspicious_regions
    tr, p = load_trace("cd2cc0a2ca486160ad87")
    led = ledger_for(tr)
    reason = ('"suspicious_regions": [{"bbox": [293, 109, 832, 674], "reason": '
              '"TruFor 检测到该区域存在局部编辑候选，响应为 0.688（区域响应中等），'
              '同区可靠性为 0.639（较高），覆盖图像 22.2%。该区域包含主要文字，可能'
              '存在局部编辑。", "evidence": ["E-11d7cb54af"]}]')
    fs = pack_findings(led.findings(reason))
    repros.append({
        "issue_id": "KI-14199.8-02",
        "title": "misattributed_field 把 JSON suspicious_regions 中的 area_fraction 22.2% 错配为 reliability",
        "runtime_code_unchanged": True,
        "code_locations": [
            "utils/evidence_ledger.py:48-85 (_split_clauses: '[' increments depth and shields commas inside JSON string; whole reason becomes one clause)",
            "utils/evidence_ledger.py:2944-2979 (_ROLE_PATTERNS['area'] lacks 覆盖图像; reliability matches 同区可靠性)",
            "utils/evidence_ledger.py:3023-3105 (_number_field_role nearest preceding cue)",
            "utils/evidence_ledger.py:2596-2627 (_check_number misattributed_field)",
        ],
        "minimal_repro": reason,
        "trace": str(Path(p).relative_to(FIX)),
        "observed_findings": fs,
        "reproduced": any(f.get("kind") == "misattributed_field" and f.get("value") == 0.222 for f in fs),
        "true_fact": "trufor_expert candidate_regions.c1.area_fraction=0.222072 (22.2%)；reliability=0.639005。模型原文明确写“覆盖图像 22.2%”即面积覆盖，不是可靠性；resulting recorded verdict Fake/Tampered 与 truth 一致。",
        "why_false_positive": "外层 JSON '[' 使逗号不切分，reason 整段落入一个 clause；“覆盖图像 22.2%”未被 area 模式识别，数字角色取最近前置的“同区可靠性”，于是 0.222072 被判定成误标为 reliability 的 misattributed_field。",
        "fix_suggestion": "(1) _split_clauses 仅在结构化 JSON 之外保护括号；或在清洗 JSON 时把字符串值解包后按正常标点切分；(2) _ROLE_PATTERNS['area'] 增加 覆盖图像|覆盖画面|占全图|占比…；(3) 对带 % 且前文有 覆盖图像/区域极小/面积/占比 的数字优先 role=area；(4) 加 cd2c 原句回归测试。",
    })

    # KI-14199.8-03: 310b area percent <0.02% falsely checked against mean_response
    tr, p = load_trace("310b6dc725250979af48")
    led = ledger_for(tr)
    text_v3 = ("其他候选 c2、c3 响应均高于 0.55，可靠性高，但响应区域极小（<0.02%），"
               "无实际内容意义，不构成局部编辑证据。")
    fs = pack_findings(led.findings(text_v3))
    repros.append({
        "issue_id": "KI-14199.8-03",
        "title": "fabricated_value 将 area_fraction 覆盖 <0.02% 错配为 mean_response < 0.02",
        "runtime_code_unchanged": True,
        "code_locations": [
            "utils/evidence_ledger.py:1851-2010 (_descriptive_comparison_findings; prefer_area_percent + role filter)",
            "utils/evidence_ledger.py:2944-2979 (_ROLE_PATTERNS['response'] matches 响应 inside 响应区域)",
            "utils/evidence_ledger.py:3023-3105 (_number_field_role: pct+area only if area pattern matches; 响应区域极小 not area)",
        ],
        "minimal_repro": text_v3,
        "trace": str(Path(p).relative_to(FIX)),
        "observed_findings": fs,
        "reproduced": any(f.get("kind") == "fabricated_value" and f.get("field") == "mean_response" and f.get("value") == 0.02 for f in fs),
        "true_fact": "c2 area_fraction=0.00016 (0.016%)，c3 area_fraction=0.000079 (0.0079%)，均 <0.02%；c2/c3 mean_response=0.573581/0.553584，均 >0.55。v3 已把 v1 的真实错误“均低于 0.57”(c2 0.573581>0.57) 修正为“均高于 0.55”，保留的 <0.02% 陈述为真（面积覆盖）。",
        "why_false_positive": "“响应区域极小（<0.02%）”中的“响应”被 response 角色模式捕获，% 数字按 area_percent 却找不到 area 线索，于是 role=response、value=0.02，与候选 mean_response 比较并报 fabricated_value；实际应匹配 area_percent/area_fraction。",
        "fix_suggestion": "(1) 将“响应区域”从 response 指标线索排除（它描述区域而非响应值）；(2) 当数字带 % 且子句含 极小/很小/覆盖/占比/面积/占全图 时优先 area_percent；(3) 若同句无明确 mean_response 线索，不要把百分比硬比 mean_response，可按 area_fraction/area_percent 尝试匹配或降级为 audit-only；(4) 加 310b 原句和 v1 真实小于号错误对照测试（前者不报，后者报 comparison_inequality_mismatch）。",
    })

    # KI-14199.8-04: validation scans reasoning; report corrected but stale reasoning blocks
    tr, p = load_trace("6536ada654766bb961b3")
    vp = tr["final_verdict"]["validation_pipeline"]
    v5 = vp["candidates"]["candidates"][-1]
    snap = {
        "turn": 7,
        "global_investigation": {"status": "Measured", "measured_tools": ["probe"],
            "measurements": [{"tool": "probe", "expert": "probe_dino_expert",
                              "evidence_id": "E-20d673f3be", "status": "measured"}]},
        "local_investigation": {"status": "Measured", "measured_tools": ["trufor"],
            "measurements": [{"tool": "trufor", "expert": "trufor_expert",
                              "evidence_id": "E-bdb9dbda74", "status": "measured"}]},
    }
    served = ["probe_dino_expert", "trufor_expert", "pim_expert"]
    names = {"probe_dino_expert": "probe", "trufor_expert": "trufor", "pim_expert": "pim"}
    led = Ledger.from_session(tr["evidence_chain"], served=served, tool_names=names)
    res = evaluate_objective_facts(v5["raw_output"], v5["parsed_verdict"], snap,
                                   tr["evidence_chain"], served_sources=served,
                                   tool_names=names, request_mode="deep",
                                   has_local_capability=True, ledger=led,
                                   ledger_findings=led.findings(v5["raw_output"]))
    fs = [{"category": i.get("category"), "code": i.get("code"),
           "message": i.get("message"), "details": i.get("details")}
          for i in res.get("issues") or [] if i.get("severity") == "defect"]
    # also report-corrected / reasoning-stale synthetic minimal
    cand_good = dict(v5["parsed_verdict"])
    cand_good["report"] = ("整图由AI生成，证据来自PROBE的高分（0.999927），支持整体Fake。"
                           "局部编辑已测量（trufor, E-bdb9dbda74），但其图级异常分数0.2694"
                           "低于诊断阈值，未达到强局部响应，不构成局部Tampered的证据，"
                           "故局部结论为Uncertain。")
    stale_raw = ("<reasoning>\n当前已测量局部编辑（trufor），但局部编辑尚未测量，"
                 "因此无法排除局部篡改。\n</reasoning>\n<verdict>\n"
                 + json.dumps(cand_good, ensure_ascii=False) + "\n</verdict>")
    res2 = evaluate_objective_facts(stale_raw, cand_good, snap, tr["evidence_chain"],
                                    served_sources=served, tool_names=names,
                                    request_mode="deep", has_local_capability=True,
                                    ledger=led, ledger_findings=led.findings(stale_raw))
    fs2 = [{"category": i.get("category"), "code": i.get("code"),
            "message": i.get("message"), "details": i.get("details")}
           for i in res2.get("issues") or [] if i.get("severity") == "defect"]
    repros.append({
        "issue_id": "KI-14199.8-04",
        "title": "局部测量状态校验扫描 reasoning+report 全文；report 已修正但 reasoning 残留旧句时反馈不指明段落",
        "runtime_code_unchanged": True,
        "code_locations": [
            "state_machine/validation_pipeline.py:703-713 (text_parts = raw_output + reasoning/report/synthesis/reason)",
            "state_machine/validation_pipeline.py:735-804 (local_measured_claimed_unmeasured)",
            "state_machine/validation_pipeline.py:785-804 (feedback says 结案文本，不区分 reasoning/report/structured field)",
        ],
        "minimal_repro": {"report": cand_good["report"],
                          "reasoning_stale": "当前已测量局部编辑（trufor），但局部编辑尚未测量，因此无法排除局部篡改。"},
        "trace": str(Path(p).relative_to(FIX)),
        "observed_findings_on_v5_trace": fs,
        "observed_findings_minimal_report_correct_reasoning_stale": fs2,
        "reproduced": any(x.get("code") == "local_measured_claimed_unmeasured" for x in fs2),
        "true_fact": "6536/aa470 在收到测量后，结构化 report 已正确写“局部编辑已测量(trufor, E-...)”，但 <reasoning> 模板仍保留“局部编辑尚未测量/当前尚未测量局部编辑/目前尚未测量”；validate_measurement_state 把 raw_output 与 report 一并拼接扫描，故 finding 对全文事实成立，报告字段本身无该错误。反馈仅说“结案文本”，模型的 2 次 evidence_correction + 1 次 extra_final_only 均只局部修补，未删除 reasoning 旧句。",
        "classification": "rule_boundary + correction_feedback_locality (非控制器误判：raw reasoning 确有事实冲突；但校验范围未在反馈中定位到 reasoning，且报告字段已正确)",
        "fix_suggestion": "(1) finding details 标注 section=reasoning/report/suspicious_regions 与精确 offset/原句；(2) 反馈明确列出每处需删除的旧句及所在段落，若 report/结构化字段已正确则标明“只需清理 reasoning 残留”；(3) 产品层决定 reasoning 残留是否阻断接受（或要求模板级重写而非整段重复）；(4) 加 report 正确 + reasoning 残留的最小测试。",
    })

    # KI-14199.8-05: merged feedback contradictory for e292
    tr, p = load_trace("e2928dc7d2111dc478cd")
    msg = tr["conversations"][5]["value"]
    lines = [ln.strip() for ln in msg.splitlines() if ln.strip()]
    contradictory = [ln for ln in lines if (
        "不要调用任何工具" in ln or "仅重写裁决轮：只输出" in ln
        or "本轮按普通调查/裁决协议执行" in ln or "继续调查" in ln
        or "仅可使用当前仍可调用的工具" in ln)]
    audit = (tr["final_verdict"].get("review_action_permission_audit") or {})
    repros.append({
        "issue_id": "KI-14199.8-05",
        "title": "LAST CHECK 允许补测与 certainty 仅重写提示合并后同一条反馈含互斥动作指令",
        "runtime_code_unchanged": True,
        "code_locations": [
            "state_machine/controller.py:6472-6516 (certainty note merged into notes_for_feedback, then normal_review_contract_cn appended when permission normal)",
            "mllm/output_protocol.py:48-95 (closing_contract_cn rewrite-only vs normal_review_contract_cn retest-or-rewrite)",
            "utils/certainty.py:74-81 (certainty note embeds rewrite-only footer)",
        ],
        "trace": str(Path(p).relative_to(FIX)),
        "message_index": 5,
        "contradictory_lines": contradictory,
        "permission_audit_summary": audit.get("summary"),
        "permission_rounds": [
            {"feedback_turn": r.get("feedback_turn"),
             "allowed_actions": (r.get("permission") or {}).get("allowed_actions"),
             "allowed_tools": (r.get("permission") or {}).get("allowed_tools"),
             "budget_remaining": (r.get("permission") or {}).get("budget_remaining"),
             "budget_context": (r.get("permission") or {}).get("budget_context")}
            for r in audit.get("rounds") or []],
        "model_choice": "v2 reasoning: “已执行记录显示局部工具trufor、pim仍可调用，但本轮为结案轮，不可再调用工具。” v2 did not call trufor/pim; expert_calls/turns remained 1/5 and 4/6.",
        "reproduced": any("不要调用任何工具" in ln for ln in lines)
                      and any("本轮按普通调查/裁决协议执行" in ln for ln in lines),
        "false_positive": False,
        "classification": "correction_flow feedback contradiction",
        "fix_suggestion": "(1) 合并 LAST CHECK(permission=normal) 与 certainty 字段问题时，不要嵌入 certainty_note 自带的 rewrite-only footer；只取字段问题正文，由外层统一追加 normal_review_contract，明确“若继续调查先 call_x；若本轮重写，则 certainty 置 null 且不调用工具”二选一，而不是同时出现“禁止调用任何工具”和“继续调查 call_x”；(2) 对合并反馈做互斥动作声明静态检查；(3) 加 normal retest + certainty merge 回归测试。",
    })

    # KI-14199.8-06: LAST CHECK strong-candidate policy gap (no overlap)
    gap_rows = []
    for sid in ("67b90ce369425e70dd01", "3f2d77518d747525baf6", "b82d43efc82e42278891"):
        tr, p = load_trace(sid)
        # latest delivered evidence pack candidates (model-visible token)
        cands = []
        for m in tr["conversations"]:
            val = str(m.get("value") or "")
            if '"candidate_regions"' in val:
                try:
                    d = json.loads(val)
                except Exception:
                    continue
                cands = d.get("candidate_regions") or []
        verdict = tr["final_verdict"]
        output = str((tr["conversations"][-1] if tr["conversations"] else {}).get("value") or "")
        gap = _candidate_policy_gap(output, cands,
                                   {"local_manipulation": verdict.get("local_manipulation")})
        gap_rows.append({
            "sample_id": sid, "trace": str(Path(p).relative_to(FIX)),
            "local": verdict.get("local_manipulation"),
            "candidates": [{"candidate_id": c.get("candidate_id"),
                            "mean_response": c.get("mean_response"),
                            "reliability": c.get("reliability"),
                            "strong_candidate": c.get("strong_candidate"),
                            "overlap": c.get("overlap")} for c in cands],
            "candidate_policy_gap": None if gap is None else {
                "candidate_ids": gap.get("candidate_ids"),
                "reasons": gap.get("reasons")},
        })
    repros.append({
        "issue_id": "KI-14199.8-06",
        "title": "LAST CHECK 的 Not-tampered 强候选触发器漏掉无 overlap 的单专家 TruFor strong_candidate，也未使用预计算 strong_candidate",
        "runtime_code_unchanged": True,
        "code_locations": [
            "state_machine/controller.py:1774-1819 (_candidate_policy_gap)",
            "state_machine/controller.py:1796-1800 (strong requires mean>=0.5 & reliability>=0.7 & overlap.high_response_pixels truthy)",
            "state_machine/controller.py:1782 (returns None whenever local_manipulation != Not tampered)",
        ],
        "observed": gap_rows,
        "reproduced": bool(
            gap_rows[0]["candidate_policy_gap"] is None
            and gap_rows[1]["candidate_policy_gap"] is not None
            and "c1" not in (gap_rows[1]["candidate_policy_gap"] or {}).get("candidate_ids", [])
            and gap_rows[2]["candidate_policy_gap"] is None
            and any(c.get("strong_candidate") for c in gap_rows[0]["candidates"])),
        "findings": {
            "67b9": "c2 mean_response=0.838423, reliability=0.902132, strong_candidate=true；因无 overlap.high_response_pixels，_candidate_policy_gap 返回 None，整个会话未触发 LAST CHECK；模型称“所有候选均未达到强档”并判 Real/Not tampered（truth Fake/Tampered）。",
            "3f2d": "c1 mean_response=0.956615, reliability=0.70382, strong_candidate=true；未进候选复核；LAST CHECK 只因 c2/c3 reliability<0.5 触发并列 c2/c3，模型继续排除 c1 判 Not tampered（truth Tampered）。",
            "b82d": "c2 mean_response=0.805293, reliability=0.832158, strong_candidate=true；局部=Uncertain 时函数直接返回 None；模型仍称所有候选未达强档（truth Not tampered，但模型局部 Uncertain 也错）。",
        },
        "fix_suggestion": "(1) 直接读取候选预计算 strong_candidate/strength_basis，不要用 mean>=0.5 & reliability>=0.7 & overlap 的旧聚合条件；overlap 只用于双专家同区互证说明，不是单专家强候选前提；(2) strong_candidate=true 且最终局部 Not tampered（或 Uncertain 且未解释）时，在反馈中逐候选列出 strong_candidate 与具体排除要求；(3) 保留 67b9/3f2d 回归测试，断言 gap 返回 c2/c1。",
    })

    result = {"schema": "deep8_validator_repros_14199_8/1",
              "note": "只读复现：仅调用现有校验函数，无运行时修改、无模型/专家推理。",
              "issues": repros}
    (OUT / "deep8_validator_repros_14199_8.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({
        "ok": True,
        "issues": [{"id": x["issue_id"], "reproduced": x.get("reproduced"),
                    "observed_n": len(x.get("observed_findings") or x.get("observed")
                                      or x.get("observed_findings_on_v5_trace") or [])}
                   for x in repros]}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
