#!/usr/bin/env python3
"""Evidence citation / region / failure-sentence audit (read-only)."""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_common as A  # noqa: E402

ARMS, TRUTH = A.load_all()
FAIL = json.loads((A.AUDIT / "failure17_summary.json").read_text(encoding="utf-8"))


def build():
    rows = []
    for case in FAIL["cases"]:
        fid = case["failure_id"]
        cf = A.AUDIT / "failure17_cases" / Path(case["case_file"]).name
        d = json.loads(cf.read_text(encoding="utf-8")) if cf.exists() else {}
        failure = d.get("failure") or {}
        issues = failure.get("final_issues") or []
        snips = []
        for it in issues[:3]:
            snips.append(str((it.get("finding") or {}).get("sentence") or it.get("message") or "")[:420])
        fvcore = d.get("final_verdict_core") or {}
        rc = fvcore.get("report_check") or {}
        rows.append({
            "row_type": "failure17_evidence_row", "evidence_id": fid, "arm": case["arm"], "sample_id": case["sample_id"],
            "dataset": d.get("dataset", ""), "truth_overall": case["truth"]["overall"], "truth_local": case["truth"]["local"],
            "raw_overall": case["raw"]["overall"], "raw_local": case["raw"]["local"],
            "raw_overall_correct": case["raw"].get("overall_correct"),
            "raw_local_correct": case["raw"].get("local_correct"),
            "formal_overall": case["formal"]["overall"], "formal_local": case["formal"]["local"],
            "failure_codes": ";".join(case["failure_codes"]),
            "primary_category": case["primary_category"],
            "report": (d.get("report") or "")[:500],
            "report_check": json.dumps({k: rc.get(k) for k in ("status", "verbatim_preserved", "auto_prefix_applied", "fallback_generated")}, ensure_ascii=False),
            "offending_sentence_or_finding": " || ".join(snips),
            "why": " || ".join(str((it.get("finding") or {}).get("why") or it.get("message") or "")[:260] for it in issues[:2]),
            "rule_location": str(issues[0].get("code_ref") or "")[:180] if issues else "",
            "controller_text_contradiction": classification_contradiction(case),
            "validator_over_or_under_check": class_over_under(case),
            "truth_vs_rule_validity": class_validity(case),
            "no_gt_for_runtime": "yes: runtime validator/regex only sees visible tokens & output; GT used only in this audit for correctness, never to trigger rule",
            "ref": f"failure17_cases/{Path(case['case_file']).name}",
        })

    # Session-level observed evidence_check findings (all arms, incl non-failures)
    for arm in A.ARMS:
        for sid, ent in ARMS[arm].items():
            tr = A.C.trace_of(ent["record"])
            fv = tr.get("final_verdict") or {}
            ec = fv.get("evidence_check") or {}
            findings = ec.get("findings") or []
            after = ec.get("after_correction") or []
            if not findings and not after:
                continue
            def slim(lst):
                out = []
                for x in lst or []:
                    if not isinstance(x, dict):
                        continue
                    out.append({"kind": x.get("kind") or x.get("code"), "severity": x.get("severity"),
                                "candidate_id": x.get("candidate_id"), "field": x.get("field"),
                                "value": x.get("value"), "why": str(x.get("why") or x.get("message") or "")[:220],
                                "sentence": str(x.get("sentence") or "")[:300]})
                return out
            rows.append({
                "row_type": "session_evidence_check", "evidence_id": f"EC-{arm}-{sid}",
                "arm": arm, "sample_id": sid, "dataset": TRUTH[sid].get("dataset", ""),
                "truth_overall": TRUTH[sid].get("truth_overall", ""), "truth_local": TRUTH[sid].get("truth_local", ""),
                "raw_overall": (fv.get("verdict") or "") if (fv.get("final_status") or {}).get("model_submitted") else "",
                "raw_local": (fv.get("local_manipulation") or ""),
                "raw_overall_correct": "",
                "raw_local_correct": "",
                "formal_overall": (fv.get("verdict") or "") if (fv.get("final_status") or {}).get("verdict_accepted") else "SYSTEM_FAILURE",
                "formal_local": (fv.get("local_manipulation") or "") if (fv.get("final_status") or {}).get("verdict_accepted") else "SYSTEM_FAILURE",
                "failure_codes": ";".join(str(x.get("kind") or x.get("code")) for x in findings) + (" ->after-> " + ";".join(str(x.get("kind") or x.get("code")) for x in after) if after else ""),
                "primary_category": "", "report": (fv.get("report") or "")[:300], "report_check": "",
                "offending_sentence_or_finding": json.dumps({"findings": slim(findings), "after_correction": slim(after)}, ensure_ascii=False),
                "why": str(ec.get("caveat") or ""), "rule_location": "state_machine/validation_pipeline.py; utils/evidence_ledger.py; controller.py",
                "controller_text_contradiction": "", "validator_over_or_under_check": "over_check" if findings else "under/none",
                "truth_vs_rule_validity": "rule-level findings; compare raw correctness in columns; not all findings are errors",
                "no_gt_for_runtime": "yes", "ref": f"trace:{arm}/{sid}",
            })

    # Curated engineering / evidence issue rows
    curated = [
        ("E-CIT-01", "B1", "autosplice__51724__authentic", "same_region_citation误报：字段名‘同区可靠性’与否定PIM句被当成两位专家同区联合支持",
         "TruFor 在镜片反射区域（候选 c1，bbox [141, 327, 547, 620]）检测到中等强度...同区可靠性为中等...PIM 在该区域未检测到高响应...其结果不能否定 TruFor 的独立证据",
         "_SAME_REGION_CLAIM matches 同区 (field name 同区可靠性); _candidate_scoped_windows includes TruFor+PIM+支持局部编辑; _NEGATED_SAME_REGION lacks 未在该区域提供佐证/不能否定; actual candidate c1 only TruFor source, PIM own candidates disjoint/no overlap",
         "controller.py:1808-1835,2021-2323; B1 evidence_check findings/after_correction both same; raw Fake/Tampered vs truth Real/Not tampered (raw wrong); over-check",
         "replace 同区可靠性 field token before claim match; treat 未...提供佐证/未检测到高响应/不能否定 as negated no-same-region; only affirmative joint overlap support on actually merged/overlapping masks triggers; add B0/B1 51724 regression"),
        ("E-CIT-02", "B0", "autosplice__51724__authentic", "B0同一样本含‘PIM 尚未测量，但…PIM 未在请求区域复现异常’未被测量状态/同区校验拦截",
         "PIM 尚未测量，但根据深判提示，PIM 的高响应（≥0.90）可独立支持局部 Tampered... PIM 未在请求区域复现异常，仅表示缺少第二位专家的同区支持，不能据此否定 TruFor 的独立证据",
         "B0 evidence_check status=pass findings=[]; same_region_check pass; B0 final raw Fake/Tampered (wrong); V1 B1 failed same_region. Same sentence template appears in B0 conversation twice (duplicated reasoning).",
         "validation_pipeline.validate_measurement_state 未覆盖未调用工具的负向事实声明；same_region checker 未在B0触发；BA-1/BB-3",
         "add uncalled_tool_negative_claim check for explicit negative location/absence claims about uncalled tools; do not block hypothetical/conditional statements; unify B0/B1 same_region negation handling"),
        ("E-CIT-03", "B1", "mnw__Real__DIV2K_valid_HR__0879__q95; columbia__canong3_kodakdcs330_sub_13__authentic; c5f20f1171d3afa380fa; d63c8cc7cb09a772fc2c",
         "primary_evidence写成source(E-id)复合串，validator只接受exact token id/source/alias/call_id -> primary_evidence_unknown",
         "primary_evidence: ['probe(E-cf1fc161c4)', ...] (examples per failure17 F17-12/13/16/17)",
         "schema prompt only shows evidence_name1; validate_primary_evidence unknown; 4 failures/8 candidate issues; corrections/extra final-only repeated same form",
         "validation_pipeline.py:714-810; message_builder.py:197/206/213",
         "prompt明确格式 example; validator/parser normalize source(E-id) when source matches served and E-id in evidence_chain; retain rejection for truly fabricated IDs/sources"),
        ("E-CIT-04", "B1", "columbia__canong3_kodakdcs330_sub_13__authentic; d63c8cc7cb09a772fc2c",
         "未调用PIM的负向事实声明未被validator拦截（但same_region/primary_evidence其它错误致失败）",
         "PIM 尚未测量，但...PIM 未在原请求区域复现异常...",
         "validate_measurement_state covers measured/failed/unmeasured positive claims only; does not check explicit uncalled-tool negative absence/location claims; BA-1/BB-3",
         "validation_pipeline.py:478-711; failure17 F17-13/17",
         "add check as above; distinguish explicit negative claim vs plan/hypothetical; surface feedback; test with F17-13/17 and B0 51724"),
        ("E-CIT-05", "B1", "f05f4e014cc050aaaee8", "合法TruFor strong reliability阈值0.60被当作虚构数值/非法阈值",
         "strong_candidate=false（未达强档：响应<0.75 且可靠性<0.60）/ 0.60 出现在纠正输出",
         "0.60 is a legal strategy threshold in candidate_policy/controller + shared semantics; ledger allowed thresholds lacks 0.60 when no 阈值/强候选 keyword nearby -> unsupported_rule_threshold/fabricated_value; correction repeats",
         "utils/evidence_ledger.py:545-946 allowed_rule_thresholds; prompt evidence_semantics.py:13 and message_builder.py:476/504/510; failure17 F17-14",
         "unify legal threshold source from candidate_policy + evidence_semantics; recognize 强档/strong/可靠性阈值 phrasing; don't require keyword far from value; add regression for 0.60/0.75/0.90"),
        ("E-CIT-06", "A1", "columbia__canong3_kodakdcs330_sub_13__authentic", "TruFor 0.4 band edge误判为候选区域area_percent字段(0.4)的归属错误",
         "TruFor 图像分数0.2197低于0.4弱信号阈值",
         "0.4 is legal TruFor image-score band edge (0.2/0.4/0.6/0.8); ledger only allows PROBE_CONTEXT edges or threshold-word recognition; '弱信号阈值' not matched; 0.4 matches c2.area_percent=0.4 -> misattributed_field; raw Real correct",
         "utils/evidence_ledger.py:545-946; failure17 F17-05",
         "treat TruFor 0.2/0.4/0.6/0.8 band edges as legal threshold comparisons whenever used as image-score band boundary; avoid cross-field numeric nearest match when sentence subject is image score"),
        ("E-CIT-07", "A1", "18fcfac2160b17ed493b; a91357475026afe0e455", "描述性不等式(mean_response>0.77、可靠性<0.2、面积<0.002)与PIM 0.9阈值作用域被过检/误检",
         "mean_response>0.77 ... 可靠性<0.2 ... 面积<0.002 ... PIM strong >=0.9",
         "EvidenceLedger treats descriptive numbers with inequalities as fabricated/unsupported thresholds instead of descriptive facts/strategy thresholds; PIM 0.90 threshold not registered in allowed local thresholds scope; raw Real wrong for 18fc, correct for a913 (only >0.77 remained after correction)",
         "utils/evidence_ledger.py:545-946,1629-1822; failure17 F17-07/08",
         "classify descriptive inequalities vs rule-threshold assertions; allow >0.75/<0.60/PIM >=0.90 candidate-policy definitions; if value not in token but phrased as observed inequality, require tolerance/band not invented threshold"),
        ("E-CIT-08", "A1", "3ec3e624d6466fdbb052", "0.7匹配c3 reliability 0.6756容差，忽略c1/c2更高可靠性；报告保留>0.9/>0.7",
         "响应>0.9，可靠性>0.7 / c3 reliability=0.6756",
         "_check_number tolerance matched approximate 0.7 to 0.6756 (c3) though c1/c2 reliability .8014/.7748 also; later correction retained >0.9/>0.7 -> unsupported_rule_threshold; raw Fake correct",
         "utils/evidence_ledger.py:2072 _check_number; failure17 F17-04",
         "do not attribute approximate boundary value to a single candidate field when multiple candidates satisfy or when sentence lacks candidate id; treat inequality thresholds as descriptive/policy; require explicit field/candidate binding"),
        ("E-CIT-09", "A0/A1", "eb_gen_016_letter_style_real__original; d63c8cc7cb09a772fc2c; 1dcc59f630a123e8cc3a", "多专家句/‘其’回指作用域错误：PIM均值被归为TruFor",
         "TruFor ... 其区域平均响应0.766/0.587 (actual PIM c4); 1dcc TruFor .702 vs PIM c2 .702",
         "nearest-source/subject reset treats 其 as TruFor after clause containing PIM; 1dcc genuinely wrote TruFor .702 though TruFor c2=.596 and PIM c2=.702 (real misattribution); others false attribution",
         "utils/evidence_ledger.py:1700-1929; failure17 F17-02/03/09",
         "preserve pronoun antecedent across clauses; if ambiguous/multiple experts in sentence classify as ambiguous candidate not defect; keep real cross-expert wrong attribution as defect"),
        ("E-CIT-10", "B1", "mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95", "局部已测但‘局部编辑未检测’被当作local_measured_claimed_unmeasured",
         "局部编辑未检测 / 但局部编辑尚未测量",
         "_LOCAL_MISSING_PATTERNS matches 未检测 as unmeasured; model means local tool did not detect edit, not unmeasured; repeated after correction; raw overall Fake correct, raw local Uncertain wrong",
         "validation_pipeline.py:478-711 _LOCAL_MISSING_PATTERNS; failure17 F17-11",
         "separate 'tool not measured' from 'tool measured but no edit detected'; require explicit unmeasured/未调用/未取得 measurement phrasing, not 未检测/未发现 evidence judgment"),
        ("E-CIT-11", "A1", "columbia__canong3_kodakdcs330_sub_04__edited", "‘且无可用工具可改变此结论’被匹配为available_tools_claimed_exhausted",
         "且无可用工具可改变此结论",
         "_TOOLS_EXHAUSTED_PATTERNS matches substring 无可用工具; this is sufficiency judgment not tool availability claim; raw Fake correct; correction repeated",
         "validation_pipeline.py:478-711 _TOOLS_EXHAUSTED_PATTERNS; failure17 F17-06",
         "require tool-availability context (e.g. 没有可用工具/所有工具不可用) and not purpose-clause 无可用工具可改变/影响结论; exclude hypothetical/sufficiency"),
        ("E-CIT-12", "B1", "dafe4755258675806829", "report ends ‘但局部编辑尚未测量’ while TruFor measured; model repeats identical 869-char output 3x after feedback",
         "但局部编辑尚未测量",
         "TruFor measured; objective local_measured_claimed_unmeasured defect; correction and extra final-only produced identical text; raw Real/Not tampered correct but report contradicts measurement",
         "validation_pipeline.py:478-711; failure17 F17-15; feedback events show repeated output; genuine model instruction failure, not misreject",
         "keep rejection; improve correction feedback/contract (avoid repeating identical output; explicitly list sentence to fix); not a false-reject target"),
        ("E-CIT-13", "A0", "autosplice__44747__authentic", "阈值反馈列出可用规则阈值，模型在纠正中复述数字 -> 触发fabricated_value",
         "反馈含‘可用规则阈值：0.2,0.4,...’；纠正输出括号列出这些阈值",
         "feedback for unsupported_rule_threshold lists allowed thresholds; model echoes list; next ledger treats numbers absent from delivered tokens as fabricated_value (5 issues); raw Uncertain wrong; feedback trap",
         "utils/evidence_ledger.py:1629-1820; controller evidence correction; failure17 F17-01",
         "feedback should not dump numeric threshold inventory without marking it as rule reference; numeric fact check should ignore numbers copied from prior feedback/system rule catalogs; keep rule-threshold validation"),
        ("E-CIT-14", "A0", "1dcc59f630a123e8cc3a", "TruFor/PIM 0.702真实错归属 + 6轮预算边界未获纠正",
         "TruFor .702 (actual TruFor .596, PIM c2 .702)",
         "genuine misattributed_value; turn6 boundary fast no extra final-only; raw Uncertain wrong; model had no correction chance",
         "utils/evidence_ledger.py:1700-1929; controller budget correction branch; failure17 F17-03",
         "keep misattribution defect; consider fast boundary final-only? (requires design decision; do not change labels); at least record boundary failure clearly"),
        ("E-CIT-15", "B0/B1", "12/55 PIM calls", "PIM候选交付边界：12/55 PIM调用产生含pim+trufor合并来源候选(A0 6/B0 3/B1 3/A1 0)",
         "candidate_regions with sources containing both pim and trufor in same evidence chain",
         "candidate_status own/other/merged notes aim to explain per_source, but merged candidates can mix responses/reliability; no failure directly attributed in 17 except PIM/same-region 51724 (B1 PIM own candidate disjoint); still audit risk for A1/B0 migration",
         "state_machine/evidence_tokenizer.py:900-980; candidate_regions.py build_candidates_with_spatial; PIM token note",
         "continue explicit own vs merged vs other_expert_only in token; never allow PIM merged candidate to borrow TruFor reliability; add tests for merged boundary"),
    ]
    for eid, arm, sid, title, sentence, why, rule, rec in curated:
        rows.append({
            "row_type": "curated_evidence_issue", "evidence_id": eid, "arm": arm, "sample_id": sid,
            "dataset": "", "truth_overall": "", "truth_local": "", "raw_overall": "", "raw_local": "",
            "raw_overall_correct": "", "raw_local_correct": "", "formal_overall": "", "formal_local": "",
            "failure_codes": title, "primary_category": "", "report": "", "report_check": "",
            "offending_sentence_or_finding": sentence, "why": why, "rule_location": rule,
            "controller_text_contradiction": "sentence vs delivered token/evidence_check state (see why)",
            "validator_over_or_under_check": "over_check" if any(k in why for k in ["误报", "误判", "误检", "over-check", "false"]) else "under_check/other",
            "truth_vs_rule_validity": "rule validity assessed independently of GT; GT only used for raw correctness labels",
            "no_gt_for_runtime": "yes", "ref": rec,
        })
    # line-level 51724 rows
    for lid, arm, line_text, regex_status in [
        ("E-CIT-01a", "B1", "TruFor 在镜片反射区域...同区可靠性为中等（reliability=0.47549）", "_SAME_REGION_CLAIM matches substring 同区可靠性 -> affirmative same-region trigger"),
        ("E-CIT-01b", "B1", "PIM 在该区域未检测到高响应（peak_response=0.32549...），但 PIM 无图级分数和可靠性图，其结果不能否定 TruFor 的独立证据", "_NEGATED_SAME_REGION does NOT match 未检测到高响应/不能否定 -> window still positive; overlaps TruFor sentence in same candidate-scoped window"),
        ("E-CIT-01c", "B1", "suspicious_regions reason: PIM 未在该区域提供佐证但不能否定 TruFor 的独立证据", "_NEGATED_SAME_REGION lacks 未...提供佐证/不能否定 -> same_region_citation defect repeats in correction"),
        ("E-CIT-01d", "B0", "PIM 尚未测量，但...PIM 未在请求区域复现异常，仅表示缺少第二位专家的同区支持，不能据此否定 TruFor 的独立证据", "validator has no uncalled-tool negative check; same_region_check pass because PIM not called/not in window? B0 asymmetry"),
    ]:
        rows.append({
            "row_type": "line_level_51724", "evidence_id": lid, "arm": arm, "sample_id": "autosplice__51724__authentic",
            "dataset": "Autosplice", "truth_overall": "Real", "truth_local": "Not tampered", "raw_overall": "Fake",
            "raw_local": "Tampered", "raw_overall_correct": False, "raw_local_correct": False,
            "formal_overall": "SYSTEM_FAILURE", "formal_local": "SYSTEM_FAILURE", "failure_codes": "same_region_citation",
            "primary_category": "F2", "report": "", "report_check": "", "offending_sentence_or_finding": line_text,
            "why": regex_status, "rule_location": "state_machine/controller.py:1808-1835,2021-2323; 2512+; validation_pipeline.py:478-711",
            "controller_text_contradiction": "sentence denies PIM same-region support while checker reads it as affirmative; B0/B1 asymmetry",
            "validator_over_or_under_check": "over_check B1 / under_check B0", "truth_vs_rule_validity": "rule invalidly fired; raw label itself wrong vs GT",
            "no_gt_for_runtime": "yes", "ref": "failure17_cases/F17-10_B1_autosplice__51724__authentic.json",
        })
    rows.append({
        "row_type": "gt_isolation_note", "evidence_id": "E-CIT-GT", "arm": "all", "sample_id": "",
        "dataset": "", "truth_overall": "", "truth_local": "", "raw_overall": "", "raw_local": "",
        "raw_overall_correct": "", "raw_local_correct": "", "formal_overall": "", "formal_local": "",
        "failure_codes": "GT isolation", "primary_category": "", "report": "", "report_check": "",
        "offending_sentence_or_finding": "No runtime rule/prompt/tokenizer uses GT; this audit uses GT only for correctness columns and offline potential diagnostics.",
        "why": "All 17 failure causes derive from visible traces and code; offline uncalled PIM potential flagged offline_evidence_visible_to_model=False and never used to claim model-available evidence.",
        "rule_location": "", "controller_text_contradiction": "", "validator_over_or_under_check": "",
        "truth_vs_rule_validity": "strict separation", "no_gt_for_runtime": "yes", "ref": "audit_common.py; pim_permission_audit.csv",
    })
    A.write_csv(A.AUDIT / "evidence_citation_audit.csv", rows)
    A.write_json(A.AUDIT / "analysis/evidence_audit_summary.json", {
        "schema": "evidence_citation_audit/1", "rows": len(rows),
        "row_types": dict(Counter(r["row_type"] for r in rows))})
    print("evidence rows", len(rows), Counter(r["row_type"] for r in rows))


def classification_contradiction(case):
    c = case["primary_category"]
    m = {
        "F1": "model wrote cross-expert value that contradicts delivered TruFor value (real model error)",
        "F2": "controller regex/field scope reads field name or negated/descriptive text as violation (controller/output text conflict)",
        "F3": "schema vs validator mismatch / uncalled tool negative claim uncaught (contract conflict)",
        "F5": "feedback lists thresholds then treats echoed numbers as fabricated (feedback/validator conflict)",
        "F6": "model report contradicts measured state and repeats identical text after feedback (model contract failure)",
        "F7": "", "F4": "", "F8": "", "F9": "budget/turn boundary interaction (no extra chance fast)",
    }
    return m.get(c, "")


def class_over_under(case):
    c = case["primary_category"]
    if c == "F2":
        return "over_check (false defect)"
    if c == "F3":
        return "under_check(schema/uncalled negative) + over_check(primary_evidence composite)"
    if c == "F5":
        return "over_check on echoed feedback numbers + initial model error"
    if c == "F6":
        return "correct rejection (model output genuinely contradicts measurement)"
    if c == "F1":
        return "correct rejection of real model error"
    return ""


def class_validity(case):
    flags = case.get("flags") or {}
    return ("rule_validity=false_reject=" + str(flags.get("false_reject_confirmed")) +
            "; true_model_error_in_rejected_output=" + str(flags.get("true_model_error_in_rejected_output")) +
            "; raw_overall_correct=" + str(case["raw"].get("overall_correct")))


if __name__ == "__main__":
    build()
