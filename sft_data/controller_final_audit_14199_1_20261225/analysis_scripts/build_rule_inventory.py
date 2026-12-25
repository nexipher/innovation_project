#!/usr/bin/env python3
"""Build controller rule inventory, permission matrix and validation matrix (read-only)."""
from __future__ import annotations

import ast
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_common as A  # noqa: E402

ROOT = A.ROOT
BASE = Path("/root/autodl-tmp/innovation_project_baseline_14196")
ARMS, TRUTH = A.load_all()


def line_of(root: Path, rel: str, needle: str = None, func: str = None):
    p = root / rel
    if not p.exists():
        return None
    text = p.read_text(encoding="utf-8")
    if func:
        try:
            tree = ast.parse(text)
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name == func:
                    return node.lineno
        except Exception:
            pass
    if needle:
        idx = text.find(needle)
        if idx >= 0:
            return text[:idx].count("\n") + 1
        # regex fallback
        m = re.search(needle, text)
        if m:
            return text[:m.start()].count("\n") + 1
    return None


def runtime_stats():
    st = {arm: Counter() for arm in A.ARMS}
    lc_kinds = {arm: Counter() for arm in A.ARMS}
    ev_kinds = {arm: Counter() for arm in A.ARMS}
    format_codes = {arm: Counter() for arm in A.ARMS}
    format_tags = {arm: Counter() for arm in A.ARMS}
    first_tools = {arm: Counter() for arm in A.ARMS}
    report_checks = {arm: Counter() for arm in A.ARMS}
    first_fail_codes = {arm: Counter() for arm in A.ARMS}
    for arm in A.ARMS:
        for sid, ent in ARMS[arm].items():
            rec = ent["record"]
            tr = A.C.trace_of(rec)
            fv = tr.get("final_verdict") if isinstance(tr.get("final_verdict"), dict) else {}
            fs = fv.get("final_status") if isinstance(fv.get("final_status"), dict) else {}
            meta = tr.get("metadata") or {}
            s = st[arm]
            s["sessions"] += 1
            s["score_primary"] += int(TRUTH[sid].get("score_primary"))
            s["protocol_violations"] += int(rec.get("protocol_violations") or 0)
            s["repeated_action_turns"] += int(rec.get("repeated_action_turns") or 0)
            s["invalid_action_turns"] += int(rec.get("invalid_action_turns") or 0)
            s["failed_tool_calls"] += len(rec.get("failed_tool_calls") or [])
            s["unavailable_tool_calls"] += len(rec.get("unavailable_tool_calls") or [])
            s["skipped_duplicate_calls"] += int(rec.get("skipped_duplicate_calls") or 0)
            s["suppressed_duplicate_count"] += int(rec.get("suppressed_duplicate_count") or 0)
            s["expert_calls"] += int(rec.get("expert_calls") or 0)
            s["model_call_attempts"] += len(rec.get("model_calls") or [])
            s["format_retries"] += int(rec.get("format_retries") or 0)
            s["truncated_calls"] += int(rec.get("truncated_calls") or 0)
            s["model_turns"] += int(rec.get("model_turns") or 0)
            s["pim_calls"] += int(bool(rec.get("pim_called")))
            s["trufor_calls"] += int("trufor" in (rec.get("executed_order") or []))
            s["probe_calls"] += int("probe" in (rec.get("executed_order") or []))
            s["single_expert"] += int(len(rec.get("executed_order") or []) == 1)
            s["system_failure"] += int(bool(fs.get("validation_failed")))
            s["synthesis_completed"] += int(rec.get("synthesis_status") == "completed")
            s["synthesis_skipped"] += int(str(rec.get("synthesis_status")).startswith("skipped"))
            ta = fv.get("turn_accounting") or (fv.get("verdict_validation") or {}).get("turn_accounting") or {}
            s["forced_conclusion_turns"] += int(ta.get("forced_conclusion_turns") or 0)
            s["extra_final_turns"] += int(ta.get("extra_final_validation_turns") or 0)
            s["extra_final_sessions"] += int(bool(ta.get("extra_final_validation_turns")))
            s["budget_exhausted_sessions"] += int(bool(fs.get("budget_exhausted")))
            s["correction_attempted"] += int(bool(fs.get("correction_attempted")))
            s["correction_adopted"] += int(bool(fs.get("correction_adopted")))
            # format attempts
            for mc in rec.get("model_calls") or []:
                if mc.get("valid"):
                    continue
                code = mc.get("format_error_code") or "none"
                format_codes[arm][code] += 1
                raw = mc.get("raw_output") or ""
                if "<planning" not in raw and "<reasoning" not in raw:
                    format_tags[arm]["missing_planning_and_reasoning"] += 1
                if "<verdict" in raw and "<planning" not in raw and "<reasoning" not in raw:
                    format_tags[arm]["bare_verdict"] += 1
                if "<call_" in raw and "<verdict" not in raw and "<planning" not in raw and "<reasoning" not in raw:
                    format_tags[arm]["bare_tool_call"] += 1
                if (mc.get("generation_stats") or {}).get("truncated"):
                    format_tags[arm]["truncated"] += 1
                if mc.get("repetition_detected"):
                    format_tags[arm]["repetition"] += 1
            first_tools[arm][rec.get("first_tool") or "none"] += 1
            lc = fv.get("last_check_checks") or meta.get("last_check_checks") or []
            s["last_check_checks"] += len(lc)
            s["last_check_sessions"] += int(bool(lc))
            for c in lc:
                if isinstance(c, dict):
                    lc_kinds[arm][c.get("kind")] += 1
            fr = fv.get("fast_real_check") or []
            s["fast_real_review_sessions"] += int(bool(fr))
            for c in fr:
                if isinstance(c, dict):
                    lc_kinds[arm]["fast_real_review"] += 1
            evc = fv.get("evidence_check") or {}
            s["evidence_check_"+str(evc.get("status"))] += 1
            for key in ("findings", "after_correction"):
                for f in evc.get(key) or []:
                    if isinstance(f, dict):
                        ev_kinds[arm][key + ":" + str(f.get("kind") or f.get("code") or "?")] += 1
            vp = fv.get("validation_pipeline") or {}
            for c in (vp.get("candidates") or {}).get("candidates") or []:
                if isinstance(c, dict):
                    s["cand_" + str(c.get("entry"))] += 1
                    for issue in c.get("objective_issues") or []:
                        if isinstance(issue, dict):
                            first_fail_codes[arm][str(issue.get("code"))] += 1
            cert = fv.get("certainty_check") or {}
            if cert:
                s["certainty_" + str(cert.get("status"))] += 1
                if cert.get("status") == "failed" and fs.get("verdict_accepted"):
                    s["certainty_failed_but_accepted"] += 1
            rc = fv.get("report_check") or {}
            report_checks[arm][(rc.get("status"), rc.get("verbatim_preserved"), rc.get("auto_prefix_applied"), rc.get("fallback_generated"))] += 1
            for k in ("local_followup_hints", "fast_local_evidence_hints", "deep_local_evidence_hints",
                      "candidate_followup_hints", "local_explanation_checks"):
                s[k + "_n"] += len(meta.get(k) or [])
    return st, lc_kinds, ev_kinds, format_codes, format_tags, first_tools, report_checks, first_fail_codes


def build_rules(st, lc_kinds, ev_kinds, format_codes, format_tags, report_checks):
    R = []

    def add(**kw):
        R.append(kw)

    # ---- A/B/C: protocol + objective facts + label consistency ----
    add(rule_id="R-FMT-01", historical_issue_id="P-15/P-17; F-1/BA-2", rule_name="normal输出必须含planning或reasoning且唯一动作；final允许裸verdict",
        file="utils/parser.py", function="Parser.diagnose_format", needle='if not has_planning and not has_reasoning:',
        version="V0+V1", mode="fast+deep", trigger_condition="每次MLLM输出在client与controller各诊断一次；normal缺planning/reasoning或动作缺失→missing_required_block；final只接受verdict",
        data_source="raw/effective output + protocol_mode + generation_stats", feature_flag="protocol_mode(normal/final)",
        execution_stage="per_model_output", feedback_text="格式纠正：缺少<planning>/<reasoning>；补齐标签后重输出",
        allowed_actions="重输出唯一动作/裁决（不计controller turn若client重试）", blocking="soft(client重试)/blocking(controller拒绝非法动作)",
        retry_limit="client最多2次重试(共3 attempts)；controller下一轮再纠正", dedup_scope="per controller turn",
        budget_effect="client retry不占model_turn_count但消耗生成/输入token；controller处理消耗该turn", label_effect="无直接标签改写；格式非法输出不被采纳",
        actual_runtime_usage=f"fast A0/A1格式失败278/195次（全部missing_required_block；裸verdict {format_tags['A0']['bare_verdict']}/{format_tags['A1']['bare_verdict']}，裸call {format_tags['A0']['bare_tool_call']}/{format_tags['A1']['bare_tool_call']}）；deep B0/B1失败{format_codes['B0']['repetition_degenerate']}/{format_codes['B1']['repetition_degenerate']}次(repetition_degenerate/截断)",
        recommendation="fix_before_freeze: 统一动作协议；normal-mode完整裸verdict/裸call可考虑接受或在prompt明确禁止；减少无意义重试",
        rule_type="A", bucket="objective_validation", v0=True, v1=True, changed_in_14197=False,
        affects_A1_B0="共用；A1/B0都受normal裸verdict重试影响")
    add(rule_id="R-FMT-02", historical_issue_id="E-04", rule_name="确定性结构修复补闭合标签",
        file="utils/parser.py", function="Parser.repair_structural_output", needle='def repair_structural_output',
        version="V0+V1", mode="fast+deep", trigger_condition="输出是完整唯一动作/verdict但缺闭合标签；client与controller各尝试一次",
        data_source="raw_output", feature_flag="无", execution_stage="per_model_output_before_diagnose",
        feedback_text="无（仅结构修复，不改变语义字段）", allowed_actions="继续走格式诊断", blocking="no(repair)",
        retry_limit="每次输出一次", dedup_scope="per output", budget_effect="无额外生成", label_effect="不改变标签；保留原输出/修复记录",
        actual_runtime_usage="运行时记录controller_format_repairs与client repair_type；不改变语义，低频",
        recommendation="keep", rule_type="A", bucket="objective_validation", v0=True, v1=True, changed_in_14197=False,
        affects_A1_B0="共用")
    add(rule_id="R-FMT-03", historical_issue_id="E-04/R-ACTION", rule_name="每轮恰好一个动作；多动作/调用+verdict一律拒绝执行",
        file="utils/parser.py", function="Parser.protocol_action", needle='def protocol_action',
        version="V0+V1", mode="fast+deep", trigger_condition="一个响应含多个call或call+verdict或EOF未闭合；controller注入protocol反馈",
        data_source="raw_output + known_tools", feature_flag="无", execution_stage="per_model_turn_before_tool",
        feedback_text="协议要求每轮只有一个动作……本轮未执行任何动作", allowed_actions="重新输出唯一动作", blocking="yes(拒绝执行)",
        retry_limit="每轮反馈；累计invalid_actions>=3→format_failure", dedup_scope="per turn", budget_effect="消耗该model turn；不执行工具",
        label_effect="不采纳该轮verdict/call", actual_runtime_usage="560会话protocol_violations=0，无多动作触发",
        recommendation="keep", rule_type="A", bucket="objective_validation", v0=True, v1=True, changed_in_14197=False,
        affects_A1_B0="共用")
    add(rule_id="R-FMT-04", historical_issue_id="E-04/P-12", rule_name="final/仅重写轮拒绝工具调用",
        file="state_machine/controller.py", function="ForensicStateMachine.run", needle='final_call_refusal = bool(',
        version="V0+V1", mode="fast+deep", trigger_condition="turn_protocol_mode=final且输出含<call_*>（含无reasoning格式错误分支）",
        data_source="protocol_mode + prelim_action", feature_flag="protocol_mode", execution_stage="per_model_turn",
        feedback_text="本轮复核/结案只允许重写裁决，不接受新专家调用", allowed_actions="verdict/report rewrite only",
        blocking="yes(不执行call)", retry_limit="按review/final轮预算", dedup_scope="per turn",
        budget_effect="消耗model turn", label_effect="不执行工具；verdict仍走客观校验", actual_runtime_usage="final模式下call被拒并由client/controller记录；0执行",
        recommendation="keep", rule_type="E", bucket="execution_limit", v0=True, v1=True, changed_in_14197=False,
        affects_A1_B0="共用")
    add(rule_id="R-FMT-05", historical_issue_id="P-15/E-04", rule_name="verdict JSON合法/必要字段/标签枚举",
        file="utils/parser.py", function="Parser.parse_verdict", needle='def parse_verdict',
        version="V0+V1", mode="fast+deep", trigger_condition="verdict标签内JSON无效/缺字段/标签不在Real/Fake/Uncertain或deep local非法",
        data_source="verdict JSON", feature_flag="request_mode schema", execution_stage="parse",
        feedback_text="格式/字段纠正；deep标签冲突/非法标签单独反馈", allowed_actions="重新输出合法verdict",
        blocking="yes(不合法不采纳)", retry_limit="client格式重试2次；controller至多每轮", dedup_scope="per turn",
        budget_effect="消耗生成/可能消耗turn", label_effect="不合法标签绝不静默转换；最终无合法verdict→Uncertain/no_parseable",
        actual_runtime_usage="非法JSON/缺字段0；label conflict路径独立统计（见validation_pipeline_matrix）",
        recommendation="keep；补充primary_evidence明确schema", rule_type="A", bucket="objective_validation", v0=True, v1=True, changed_in_14197=False,
        affects_A1_B0="共用")
    add(rule_id="R-FMT-06", historical_issue_id="P-06/P-14/BA-2; E-04", rule_name="client内部格式纠正重试最多2次（临时feedback不回写controller conversation）",
        file="mllm/qwen_client.py", function="QwenVLClient.generate", needle='for attempt in range(self._max_retries + 1):',
        version="V0+V1", mode="fast+deep(Qwen3/vLLM继承)", trigger_condition="client _inference结果diagnose_format无效且attempt<2",
        data_source="raw_output+format_diag", feature_flag="_max_retries=2", execution_stage="inside_one_controller_generate",
        feedback_text="[System: 输出格式错误 — … 请严格按SOP…]追加到临时messages", allowed_actions="model重新生成同一轮动作/裁决",
        blocking="no(内部重试)", retry_limit="最多2次重试(3 attempts)", dedup_scope="per generate call",
        budget_effect="不增加model_turn_count；但每attempt消耗完整prompt+图像tokens（实测fast失败attempt占输入token A0 29.5%/A1 23.8%，all140）",
        label_effect="只有通过格式校验的effective_output返回controller；失败attempt保留audit", actual_runtime_usage=f"格式失败attempt A0/A1/B0/B1 = {sum(format_codes['A0'].values())}/{sum(format_codes['A1'].values())}/{sum(format_codes['B0'].values())}/{sum(format_codes['B1'].values())}",
        recommendation="fix_before_freeze: 统一动作协议以减少裸verdict重试；retry与语义纠正分开计量", rule_type="E", bucket="execution_limit", v0=True, v1=True, changed_in_14197=False,
        affects_A1_B0="共用；A1/B0都依赖")
    add(rule_id="R-FMT-07", historical_issue_id="E-04/P-06", rule_name="controller格式纠正反馈（无合法动作时；fast总是纠正）",
        file="state_machine/controller.py", function="ForensicStateMachine._format_correction", needle='def _format_correction',
        version="V0+V1", mode="fast+deep", trigger_condition="无calls无verdict且格式/协议无效；或fast出现无合法动作",
        data_source="raw_output+format_diag+protocol_mode", feature_flag="request_mode", execution_stage="post_parse_feedback",
        feedback_text="格式纠正说明+合法动作示例", allowed_actions="下一轮重新动作", blocking="no(反馈重试)",
        retry_limit="受turn预算", dedup_scope="per turn", budget_effect="下一轮消耗model turn", label_effect="无",
        actual_runtime_usage="与R-FMT-01/06相伴；fast大量裸verdict被client先重试，到controller的极少；deep截断重试",
        recommendation="merge with action protocol", rule_type="A", bucket="objective_validation", v0=True, v1=True, changed_in_14197=False,
        affects_A1_B0="共用")
    add(rule_id="R-FMT-08", historical_issue_id="P-15", rule_name="结案输出格式contract（final接受裸完整verdict）",
        file="state_machine/controller.py", function="ForensicStateMachine._final_output_contract", needle='def _final_output_contract',
        version="V0+V1", mode="fast+deep", trigger_condition="forced/evidence correction/extra final-only等_request_conclusion(protocol_mode=final)",
        data_source="protocol_mode", feature_flag="protocol_mode", execution_stage="closing_turn_prompt",
        feedback_text="本轮只重写裁决…裸完整verdict也可接受…不要输出call", allowed_actions="简洁reasoning+完整verdict或裸verdict",
        blocking="no(prompt contract)", retry_limit="每结案轮", dedup_scope="per closing call", budget_effect="该调用计model turn",
        label_effect="无直接；后续仍走Parser与objective", actual_runtime_usage="normal模式与final模式格式要求不一致：normal拒绝裸verdict，final接受；是fast重试主因",
        recommendation="fix_before_freeze: 统一normal/final裸verdict策略或明确提示", rule_type="A", bucket="objective_validation", v0=True, v1=True, changed_in_14197=False,
        affects_A1_B0="共用")

    # Objective measurement state rules
    meas_common = dict(file="state_machine/validation_pipeline.py", function="validate_measurement_state",
                       needle='def validate_measurement_state', version="V0+V1", mode="fast+deep",
                       execution_stage="post_verdict_always_on", data_source="tracker snapshot + raw_output/report/reasoning + tool bindings",
                       feature_flag="v3 objective always_on; independent of LAST CHECK", dedup_scope="per candidate/report scan; key code+source+tool",
                       label_effect="never edits label/verdict/report; defect triggers correction/extra final-only or failure",
                       affects_A1_B0="共用；A1 fast/B0 deep都执行")
    add(rule_id="R-MEAS-01", historical_issue_id="P-02/BA-1", rule_name="已测工具被写成未调用/未执行", trigger_condition="measured source∈snapshot，但输出声明其未被调用/执行", allowed_actions="rewrite verdict/report only", blocking="yes(defect)", retry_limit="1次inline correction(预算内)或1次extra final-only(边界deep)或直接失败", budget_effect="纠正消耗1 model turn", feedback_text="X已测量并返回证据；请删除未调用/未执行表述", actual_runtime_usage="运行时0命中", recommendation="keep", rule_type="B", bucket="objective_validation", **meas_common)
    add(rule_id="R-MEAS-02", historical_issue_id="P-02", rule_name="已测工具被写成未测量/未取得结果", trigger_condition="measured source却被描述为未测量/未取得/无结果", allowed_actions="rewrite", blocking="yes", retry_limit="1次纠正", budget_effect="1 turn", feedback_text="X已取得有效测量；按最新工具状态改写", actual_runtime_usage=f"B1 发现2次measured_tool_claimed_unmeasured（另有local_measured_claimed_unmeasured 2）", recommendation="keep", rule_type="B", bucket="objective_validation", **meas_common)
    add(rule_id="R-MEAS-03", historical_issue_id="P-02", rule_name="失败工具被写成已测量/有效返回", trigger_condition="source∈failed_sources且输出正向声称其结果/数值", allowed_actions="rewrite", blocking="yes", retry_limit="1次纠正", budget_effect="1 turn", feedback_text="该工具执行失败无有效测量", actual_runtime_usage="运行时0命中", recommendation="keep", rule_type="B", bucket="objective_validation", **meas_common)
    add(rule_id="R-MEAS-04", historical_issue_id="P-02", rule_name="失败工具被写成未调用", trigger_condition="failed source被写成从未调用", allowed_actions="rewrite", blocking="yes", retry_limit="1次", budget_effect="1 turn", feedback_text="已调用但失败，不能写未调用", actual_runtime_usage="0命中", recommendation="keep", rule_type="B", bucket="objective_validation", **meas_common)
    add(rule_id="R-MEAS-05", historical_issue_id="P-02/BA-1", rule_name="未调用工具被写成已测量/返回结果", trigger_condition="unmeasured/uncalled source被正向声称已测/返回（排除条件/计划/失败上下文）", allowed_actions="rewrite/remove fabricated expert result", blocking="yes", retry_limit="1次", budget_effect="1 turn", feedback_text="尚未调用没有测量结果；只引用实际投递证据", actual_runtime_usage="0命中（但未测负向声明漏洞未覆盖，见repair_plan P0）", recommendation="keep + add uncalled negative check", rule_type="B", bucket="objective_validation", **meas_common)
    add(rule_id="R-MEAS-06", historical_issue_id="P-02/P-03; F17-11/15", rule_name="局部已测却称局部未测量/无局部测量", trigger_condition="local measured存在，报告/推理出现局部未测量窄句式（_LOCAL_MISSING_PATTERNS）", allowed_actions="rewrite", blocking="yes", retry_limit="1次inline或1次extra final-only或失败", budget_effect="1 turn", feedback_text="局部编辑已有有效测量；按实际tool_status改写；若证据不足写证据判断", actual_runtime_usage="14.198 B1发现2次(local_measured_claimed_unmeasured: dafe/Imagen4)；A0 1次(016 correction)", recommendation="fix_before_freeze: 排除‘未检测/未发现’证据判断，保留真实未测矛盾", rule_type="B", bucket="objective_validation", **meas_common)
    add(rule_id="R-MEAS-07", historical_issue_id="P-02", rule_name="整图已测却称整图未测量", trigger_condition="global measured存在，输出称整图未测/未评估", allowed_actions="rewrite", blocking="yes", retry_limit="1次", budget_effect="1 turn", feedback_text="整图工具已测量；按实际状态改写", actual_runtime_usage="0命中", recommendation="keep", rule_type="B", bucket="objective_validation", **meas_common)
    add(rule_id="R-MEAS-08", historical_issue_id="ENG-05/BB-1; F17-06", rule_name="仍有可用/未使用工具却称所有工具耗尽/不可用", trigger_condition="unused/available sources非空、预算未耗尽、文本匹配_TOOLS_EXHAUSTED_PATTERNS", allowed_actions="rewrite", blocking="yes", retry_limit="1次", budget_effect="1 turn", feedback_text="仍有未使用且可用工具；如实说明可用状态，不要称耗尽/不可用", actual_runtime_usage="A1 sub_04 1次误触发(无可用工具可改变此结论)；其余0", recommendation="fix_before_freeze: 排除充分性判断句‘无可用工具可改变此结论’", rule_type="B", bucket="objective_validation", **meas_common)
    add(rule_id="R-CITE-01", historical_issue_id="P-02/P-17; BA-1; F17-12/13/16/17", rule_name="primary_evidence必须指向真实证据ID/已测专家（unknown/unmeasured/failed拒绝）",
        file="state_machine/validation_pipeline.py", function="validate_primary_evidence", needle='def validate_primary_evidence',
        version="V0+V1", mode="fast+deep", trigger_condition="primary_evidence列表元素不在evidence_chain evidence_id且不在served源/别名；或指向failed/unmeasured",
        data_source="candidate_verdict.primary_evidence + evidence_chain + snapshot", feature_flag="v3 objective always_on", execution_stage="post_verdict_always_on",
        feedback_text="本会话没有X对应测量记录；请只引用实际投递evidence_id/专家或移除", allowed_actions="rewrite", blocking="yes",
        retry_limit="1次inline或1次extra final-only/deep边界或失败", dedup_scope="per candidate", budget_effect="1 turn",
        label_effect="不改标签；无合法候选→系统失败", actual_runtime_usage="B1 4会话8次candidate issue(primary_evidence_unknown)，构成4个系统失败主因(0879/columbia13/c5f20/d63c)；全部为source(E-id)组合写法未归一化",
        recommendation="fix_before_freeze: prompt明确格式+validator/parser规范化source(E-id)；否则误拒", rule_type="B", bucket="objective_validation",
        v0=True, v1=True, changed_in_14197=False, affects_A1_B0="共用；B0/A1同validator")

    # Evidence ledger rules
    led_common = dict(file="utils/evidence_ledger.py", version="V0+V1", mode="fast+deep",
                      execution_stage="post_verdict_always_on", data_source="delivered evidence tokens + candidate_regions + system texts + raw verdict/report/reasoning",
                      feature_flag="v3 objective always_on; strict_local_aliases for fast", dedup_scope="per candidate; dedupe exact findings",
                      label_effect="never edits label/report; defects enter objective correction/failure",
                      affects_A1_B0="共用；A1/B0都运行；V1提示/TruFor分档增加阈值/不等式触发")
    add(rule_id="R-LED-01", historical_issue_id="P-12/P-19/AR/AS/BE; F17-01/04/07/08/14", rule_name="编造/非法规则阈值（unsupported_rule_threshold）",
        function="Ledger._rule_threshold_findings", needle='def _rule_threshold_findings', trigger_condition="数字被写成规则阈值但不在当前专家/指标合法阈值集，或阈值短语作用域错配",
        allowed_actions="rewrite with delivered values/rules", blocking="yes", retry_limit="1次inline/extra final-only或失败", budget_effect="1 turn",
        feedback_text="请只引用实际投递数值/规则阈值；修正不一致引用", actual_runtime_usage="A0 44747(0.7)；A1 3ec3/18fc/a913(0.9/0.77/0.2/0.002)；B1 f05f(0.60合法阈值误报)；均属阈值边界/P0",
        recommendation="fix_before_freeze: 重做阈值作用域/合法集（TruFor分档边界、PIM0.90、TruFor0.60/0.75、描述性不等式容差）；防反馈数字清单自陷", rule_type="B", bucket="objective_validation", **led_common)
    add(rule_id="R-LED-02", historical_issue_id="P-15/AR; F17-01/07", rule_name="虚构数值/虚构专家结果（fabricated_value/fabricated_expert_result）",
        function="Ledger._check_number", needle='def _check_number', trigger_condition="输出数字不在任何已投递token字段/文本中（容差外），或引用未运行专家结果；不排除纠正反馈列表",
        allowed_actions="rewrite", blocking="yes", retry_limit="1次", budget_effect="1 turn", feedback_text="只引用已执行专家返回过的数值",
        actual_runtime_usage="A0 44747 correction由反馈列出阈值0.2..0.9后触发5个fabricated_value；A1 18fc v1 AUROC0.986；B1 f05f 0.60阈值误报；B1 f05f纠正仍0.60",
        recommendation="fix_before_freeze: 排除引用反馈/规则阈值清单的数值，阈值引用走R-LED-01；保留真正虚构数值", rule_type="B", bucket="objective_validation", **led_common)
    add(rule_id="R-LED-03", historical_issue_id="P-15/AY-1/AY-2/AZ-1; F17-02/03/04/09", rule_name="数值/字段归属错误（misattributed_value/field）",
        function="Ledger._numbers_in", needle='def _numbers_in', trigger_condition="数字匹配到其他专家/其他候选/其他字段角色；最近提及专家+候选作用域+容差匹配",
        allowed_actions="rewrite", blocking="yes", retry_limit="1次", budget_effect="1 turn", feedback_text="X属于某专家某字段，不属于句子所指专家/候选",
        actual_runtime_usage="A0 016(0.766 PIM误归TruFor)、1dcc(0.702 PIM误归TruFor真实错误)；A1 3ec3(0.7匹配c3容差内)，d63c(0.587 PIM误归TruFor)；B0/其他0；多处属多专家句+‘其’回指/近似界值误判",
        recommendation="fix_before_freeze: 保留真实错归属；多专家/代词回指/近似界值不得硬判defect，改ambiguous或正确绑定", rule_type="B", bucket="objective_validation", **led_common)
    add(rule_id="R-LED-04", historical_issue_id="P-12/P-19/AY", rule_name="引用未投递字段/文本值当测量/重复请求当新证据",
        function="Ledger._check_number", needle='undelivered_field_reference', trigger_condition="引用仅内部存在未投递字段、自由文本值当测量、或skipped重复请求写成新测量",
        allowed_actions="rewrite", blocking="yes(defect) / candidate only for text value", retry_limit="1次", budget_effect="1 turn",
        feedback_text="只引用本轮投递字段/数值", actual_runtime_usage="运行时defect 0（text_value_as_measurement/candidate按审计保留）",
        recommendation="keep; candidate严重度仅审计", rule_type="B", bucket="objective_validation", **led_common)
    add(rule_id="R-LED-05", historical_issue_id="P-12/AS", rule_name="方向冲突/过度解读/中性值断言方向",
        function="Ledger._direction_findings", needle='def _direction_findings', trigger_condition="实际值对应方向与输出断言相反(defect)，或近随机/中性值过读(candidate)",
        allowed_actions="rewrite for defect; candidate only record", blocking="yes for direction_conflict(defect)", retry_limit="1次", budget_effect="1 turn",
        feedback_text="校准/登记方向与断言相反；请修正", actual_runtime_usage="运行时defect/candidate少量(见evidence_citation_audit)",
        recommendation="keep; candidate不自动纠正", rule_type="B", bucket="objective_validation", **led_common)

    # Region citation rules
    add(rule_id="R-REG-01", historical_issue_id="P-09/BD-1/ENG-01; F17-10", rule_name="同区联合支持引用校验（same_region_citation）",
        file="state_machine/controller.py", function="_same_region_citation_findings", needle='def _same_region_citation_findings',
        version="V0+V1", mode="fast+deep", trigger_condition="候选作用域窗口同时含TruFor+PIM/双专家、_SAME_REGION_CLAIM（同区/重叠/共同支持等）且_SUPPORTS_TAMPERED，未被_NEGATED_SAME_REGION/_UNMEASURED_HYPOTHETICAL排除；且该候选无实际mask overlap/containment或证据ID不符",
        data_source="raw_output + candidate_regions(per_source/overlap/spatial_relations)", feature_flag="v3 objective always_on", execution_stage="post_verdict_always_on",
        feedback_text="同区证据引用核对：分别说明各自区域；只有实际mask交集才能写同区一致支持", allowed_actions="rewrite no new tool",
        blocking="yes(defect)", retry_limit="1次inline/extra final-only或失败", dedup_scope="per candidate", budget_effect="1 turn",
        label_effect="不改标签", actual_runtime_usage="B1 51724 1次误报（同区可靠性字段名+否定PIM句；B0类似未调用PIM负向句未触发）；无其他命中",
        recommendation="fix_before_freeze: 排除字段名同区可靠性与否定PIM佐证窗口；仅肯定性联合支持触发", rule_type="B", bucket="objective_validation",
        v0=True, v1=True, changed_in_14197=False, affects_A1_B0="共用；B0/A1都受累")
    add(rule_id="R-REG-02", historical_issue_id="P-09/AY-2", rule_name="结构化suspicious_regions引用校验（bbox/candidate/evidence/per-source/否定）",
        file="state_machine/controller.py", function="_structured_region_citation_findings", needle='def _structured_region_citation_findings',
        version="V0+V1", mode="deep主要(fast也调用检查)", trigger_condition="suspicious_regions区域bbox与交付候选不匹配/evidence_id归属错/同区声明与空间关系冲突/文本否定PIM与结构化声称冲突",
        data_source="verdict.suspicious_regions + candidates + spatial_relations + evidence_chain", feature_flag="v3 objective always_on", execution_stage="post_verdict_always_on",
        feedback_text="按实际候选/归属/空间关系修正suspicious_regions", allowed_actions="rewrite", blocking="yes(defect)", retry_limit="1次", dedup_scope="per region/candidate",
        budget_effect="1 turn", label_effect="不改标签", actual_runtime_usage="运行时0命中(除相同same-region逻辑外)",
        recommendation="keep; 复用修复后的same-region否定/字段作用域", rule_type="B", bucket="objective_validation",
        v0=True, v1=True, changed_in_14197=False, affects_A1_B0="共用")
    add(rule_id="R-LAB-01", historical_issue_id="P-03/E-02/AH; R-LBL", rule_name="local Tampered必须overall Fake（标签一致性gate）",
        file="state_machine/controller.py", function="ForensicStateMachine.run", needle='validation_conflict_now = bool(',
        version="V0+V1", mode="deep", trigger_condition="candidate verdict local=Tampered且overall!=Fake；优先于普通LAST CHECK，合并其他反馈/certainty",
        data_source="candidate_verdict/extract_overall + evidence_key", feature_flag="v3 deep local capability; independent of LAST CHECK",
        execution_stage="post_verdict_label_gate", feedback_text="local Tampered要求overall Fake；可依据证据改局部或总体，不得静默改标签",
        allowed_actions="rewrite verdict only（模型自主选择是否改变判定）", blocking="yes(resubmit/if boundary extra final-only then fail)",
        retry_limit="预算内合并反馈1次；边界extra final-only 1次", dedup_scope="each verdict; label conflict priority",
        budget_effect="消耗正常/extra turn", label_effect="不改标签；仅模型重写后重新校验",
        actual_runtime_usage="见validation_pipeline_matrix/label conflict check count（运行时以B0/B1审计表为准）",
        recommendation="keep as hard consistency gate", rule_type="C", bucket="objective_validation", v0=True, v1=True, changed_in_14197=False,
        affects_A1_B0="共用B0 deep；A1 fast无local不启用")
    add(rule_id="R-LAB-02", historical_issue_id="P-03/E-02", rule_name="总体/局部标签枚举合法性（illegal/Not applicable拒绝）",
        file="state_machine/validation_pipeline.py", function="validate_label_consistency", needle='def validate_label_consistency',
        version="V0+V1", mode="deep(overall also fast via HaltingPolicy)", trigger_condition="overall∉{Real,Fake,Uncertain}或local∉{Tampered,Not tampered,Uncertain}或local=Not applicable",
        data_source="candidate_verdict", feature_flag="v3 label consistency; deep only for local", execution_stage="post_verdict_always_on",
        feedback_text="标签只能为枚举值；Not applicable不合法", allowed_actions="rewrite", blocking="yes", retry_limit="1次/extra final-only或失败",
        dedup_scope="per candidate", budget_effect="1 turn", label_effect="不合法→不合格；不静默转换", actual_runtime_usage="运行时非法标签0",
        recommendation="keep", rule_type="C", bucket="objective_validation", v0=True, v1=True, changed_in_14197=False, affects_A1_B0="共用deep")
    add(rule_id="R-LAB-03", historical_issue_id="P-03/AX", rule_name="明确局部判断必须有有效局部测量",
        file="state_machine/validation_pipeline.py", function="validate_label_consistency", needle='local_judgment_without_measurement',
        version="V0+V1", mode="deep", trigger_condition="local∈{Tampered,Not tampered}但evidence_chain无有效local token且snapshot local未Measured",
        data_source="candidate_verdict + evidence_chain + snapshot", feature_flag="v3 objective", execution_stage="post_verdict_always_on",
        feedback_text="明确局部判断需有效局部测量；先调用局部工具或在无测时写Uncertain", allowed_actions="rewrite or tool if budget? feedback says rewrite in objective; LAST CHECK may allow retest",
        blocking="yes", retry_limit="1次/extra final-only或失败", dedup_scope="per candidate", budget_effect="1 turn", label_effect="不改标签",
        actual_runtime_usage="B1 dafe第一次verdict(仅probe后)触发的label conflict分支? 14.198最终仅1例可见candidate issues；总体0 accepted违规",
        recommendation="keep", rule_type="C", bucket="objective_validation", v0=True, v1=True, changed_in_14197=False, affects_A1_B0="deep共用")
    add(rule_id="R-REP-01", historical_issue_id="P-04/P-07/AX", rule_name="缺失report拒绝（missing_report）",
        file="state_machine/controller.py", function="ForensicStateMachine.run", needle='if (report_missing and HALTING_POLICY == "v3"',
        version="V0+V1", mode="fast+deep", trigger_condition="正式裁决无report或空字符串；v3 objective failure missing_report",
        data_source="candidate_verdict.report", feature_flag="v3", execution_stage="post_verdict_always_on/finalization",
        feedback_text="正式裁决缺少有效report；请重新输出完整verdict并填写report", allowed_actions="rewrite/extra final-only", blocking="yes",
        retry_limit="1次inline/extra final-only或失败", dedup_scope="per candidate", budget_effect="1 turn", label_effect="不改标签；无report视为失败",
        actual_runtime_usage="运行时0缺失（全部report present）", recommendation="keep", rule_type="B", bucket="objective_validation",
        v0=True, v1=True, changed_in_14197=False, affects_A1_B0="共用")
    add(rule_id="R-REP-02", historical_issue_id="P-04/P-07/AX", rule_name="report逐字保留/无前缀/无硬编码fallback",
        file="state_machine/controller.py", function="ForensicStateMachine.run", needle='raw_report = model_candidate.get("report")',
        version="V0+V1(§14.189起)", mode="fast+deep", trigger_condition="每份候选/最终裁决生成report_check；不修改模型report文本",
        data_source="model_candidate.report", feature_flag="v3", execution_stage="finalization",
        feedback_text="无（只记录report_check；缺失走missing_report）", allowed_actions="无", blocking="no(除missing_report)",
        retry_limit="—", dedup_scope="per candidate", budget_effect="无", label_effect="仅原样保留/结构化状态分离",
        actual_runtime_usage=f"14.198 report_check分布：A0 {dict(report_checks['A0'])}; A1 {dict(report_checks['A1'])}; B0 {dict(report_checks['B0'])}; B1 {dict(report_checks['B1'])}",
        recommendation="keep; 历史旧A0/B0前缀如存在仅只读历史", rule_type="C", bucket="objective_validation", v0=True, v1=True,
        changed_in_14197=False, affects_A1_B0="共用")

    # LAST CHECK / semantic
    add(rule_id="R-LC-CC", historical_issue_id="R-CC/P-03/E-03", rule_name="closing_consistency：非Uncertain结论将未试可用工具说成Uncertain缺口",
        file="state_machine/controller.py", function="_closing_consistency_gap", needle='def _closing_consistency_gap',
        version="V0+V1", mode="deep+last_check", trigger_condition="v3 accepted deep last_check overall!=Uncertain turn<6 calls<5；同句含工具+需要/影响+具体疑点且未被justified",
        data_source="raw_output+verdict+untried experts+evidence_key", feature_flag="last_check(deep)", execution_stage="post_verdict_review",
        feedback_text="LAST CHECK结案一致性：说明为什么带着不确定性结案或补测；由你选择", allowed_actions="normal: call_one_untried OR rewrite；final: rewrite",
        blocking="yes(退回重写/补测)", retry_limit="同evidence_key同cited_tools一次", dedup_scope="last_check_seen_issues",
        budget_effect="消耗正常turn一次；权限依剩余预算", label_effect="不改标签", actual_runtime_usage=f"B0 {lc_kinds['B0']['closing_consistency']}次/B1 {lc_kinds['B1']['closing_consistency']}次",
        recommendation="keep as LAST CHECK semantic review", rule_type="D", bucket="semantic_review", v0=True, v1=True, changed_in_14197=False, affects_A1_B0="仅B0 deep启用（last_check=True）")
    add(rule_id="R-LC-LC", historical_issue_id="R-LC/P-02/P-06/E-03", rule_name="local_closing：已测局部工具被称未测 / Tampered无局部bbox与evidence / Tampered引用全非强候选",
        file="state_machine/controller.py", function="_local_closing_gap", needle='def _local_closing_gap',
        version="V0+V1", mode="deep+last_check", trigger_condition="v3 accepted deep last_check measured_local_sources非空且budget_remaining_now；三分支issues",
        data_source="raw_output+verdict+candidates+measured_sources+call mapping", feature_flag="last_check(deep) & budget", execution_stage="post_verdict_review",
        feedback_text="按最新状态重写；Tampered逐项引用候选响应/可靠性/strong_candidate；不得仅因未达强档否定", allowed_actions="strong分支可normal retest; 其余仅rewrite/final",
        blocking="yes(退回重写)", retry_limit="每issue_key同evidence一次", dedup_scope="last_check_seen_issues independent issue keys",
        budget_effect="normal重测消耗expert/model预算；rewrite消耗model turn", label_effect="不改标签", actual_runtime_usage=f"B0 {lc_kinds['B0']['local_closing']}次/B1 {lc_kinds['B1']['local_closing']}次",
        recommendation="keep semantic LAST CHECK; 清理parallel _local_closing_gap regex 与validation pipeline双轨（P-17）", rule_type="D", bucket="semantic_review",
        v0=True, v1=True, changed_in_14197=True, affects_A1_B0="B0 deep启用；A1 fast不启用")
    add(rule_id="R-LC-CG", historical_issue_id="R-CG/P-03/P-06", rule_name="closing_gap：Uncertain把未试仍可用工具当主要原因",
        file="state_machine/controller.py", function="_closing_gap", needle='def _closing_gap',
        version="V0+V1", mode="fast+deep", trigger_condition="v3 accepted Uncertain；fast或last_check；fast仅preclose一次；turn<6 calls<5；_cited_untried_experts命中",
        data_source="raw_output+verdict+served/measured/failed+tool_names", feature_flag="fast固定preclose / deep last_check", execution_stage="post_verdict_review",
        feedback_text="工具仍可用预算允许：补测或说明为何不会改变结论", allowed_actions="fast: call or rewrite; deep: LAST CHECK entry/perm",
        blocking="yes(退回)", retry_limit="deep: issue_key一次; fast: preclose一次", dedup_scope="deep last_check_seen_issues / fast preclose_checks",
        budget_effect="消耗turn（可能含补测）", label_effect="不改标签", actual_runtime_usage=f"B0 {lc_kinds['B0']['closing_gap']}次/B1 {lc_kinds['B1']['closing_gap']}次；fast无LAST CHECK，仅preclose检查",
        recommendation="keep; unify fast/deep budget/entry", rule_type="D", bucket="semantic_review", v0=True, v1=True, changed_in_14197=False, affects_A1_B0="A1 fast/B0 deep均启用")
    add(rule_id="R-LC-COV", historical_issue_id="R-COV/P-03/P-17/E-03", rule_name="coverage_review：覆盖/证据结构不足项（deep LAST CHECK）",
        file="utils/coverage.py", function="coverage_issues", needle='def coverage_issues',
        version="V0+V1", mode="deep+last_check", trigger_condition="v3 accepted deep last_check budget remaining；coverage_issues(overall_schema) actionable codes未被seen",
        data_source="verdict+raw_output+evidence_chain+served+registry+tool_state", feature_flag="last_check(deep)", execution_stage="post_verdict_review",
        feedback_text="LAST CHECK覆盖复核：补测/说明；仅重写权限时去调用指引", allowed_actions="substantive codes等可normal retest，否则rewrite",
        blocking="yes(退回)", retry_limit="每coverage code+field+tools关键证据一次；coverage_check_sent标志", dedup_scope="last_check_seen_issues",
        budget_effect="消耗turn", label_effect="不改标签", actual_runtime_usage=f"B0 {lc_kinds['B0']['coverage_review']}次/B1 {lc_kinds['B1']['coverage_review']}次",
        recommendation="拆分客观标签/主观充分性；保留语义部分在LAST CHECK", rule_type="D", bucket="semantic_review", v0=True, v1=True, changed_in_14197=False, affects_A1_B0="仅B0 deep启用")
    add(rule_id="R-LC-CE", historical_issue_id="R-CE/P-03/P-09/E-03", rule_name="candidate_exclusion：Not tampered未解释高响应material候选（强/弱策略豁免）",
        file="state_machine/controller.py", function="_candidate_exclusion_gap", needle='def _candidate_exclusion_gap',
        version="V0+V1", mode="deep+last_check+candidate_exclusion", trigger_condition="v3 accepted deep last_check candidate_exclusion Not tampered turn<6 calls<5；_candidate_policy_gap否则_candidate_exclusion_gap",
        data_source="raw_output+verdict+candidates/policy thresholds", feature_flag="last_check & candidate_exclusion", execution_stage="post_verdict_review",
        feedback_text="LAST CHECK Not tampered候选复核：逐项说明具体同区结构或补测（附CANDIDATE_EVIDENCE_POLICY_CN）", allowed_actions="normal retest local or rewrite; final rewrite",
        blocking="yes(退回)", retry_limit="每candidate_ids关键证据一次", dedup_scope="last_check_seen_issues",
        budget_effect="消耗turn", label_effect="不改标签", actual_runtime_usage=f"B0 {lc_kinds['B0']['candidate_exclusion']}次/B1 {lc_kinds['B1']['candidate_exclusion']}次",
        recommendation="保留语义但避免阈值自然语言复述/强候选硬门槛误解; 纳入LAST CHECK", rule_type="D", bucket="semantic_review",
        v0=True, v1=True, changed_in_14197=True, affects_A1_B0="仅B0 deep启用")
    add(rule_id="R-LC-PERM", historical_issue_id="R-PERM/P-06", rule_name="review permission：LAST CHECK/objective合并后决定normal(可补测) vs final(仅重写)",
        file="state_machine/controller.py", function="_review_permission_decision", needle='def _review_permission_decision',
        version="V0+V1", mode="deep", trigger_condition="deep有review_entries；合并substantive+applicable callable+budget→retest_or_rewrite；否则final rewrite",
        data_source="entries+budget_remaining+callable tools+final_validation_pending", feature_flag="last_check/review", execution_stage="post_verdict_permission",
        feedback_text="按entry.note/final_note合并；说明可用动作", allowed_actions="normal: call_one_untried_expert or rewrite_verdict; final: rewrite only",
        blocking="yes(退回)", retry_limit="每review round一次；review_action_permission_audit", dedup_scope="review_entries同轮合并",
        budget_effect="限制工具权限但不自动调用；消耗turn", label_effect="不改标签", actual_runtime_usage="B0/B1 review rounds计数见candidate/permission审计",
        recommendation="keep; unify with ReviewPlan/FeedbackPlanner (P-17)", rule_type="E", bucket="execution_limit", v0=True, v1=True, changed_in_14197=False, affects_A1_B0="仅deep")
    add(rule_id="R-FAST-REAL", historical_issue_id="R-FAST-REAL/E-03", rule_name="fast固定Real复核：仅低PROBE、无局部测量且local工具可调用时退回一次",
        file="state_machine/controller.py", function="_fast_low_probe_without_local", needle='def _fast_low_probe_without_local',
        version="V0+V1", mode="fast", trigger_condition="v3 fast accepted Real && !sent && turn<6 calls<5 && only whole-image low direction and no valid local evidence",
        data_source="evidence_chain whole-image direction/measured local", feature_flag="fast固定独立于LAST CHECK（旧fast_real_guard不再门控）", execution_stage="post_verdict_review",
        feedback_text="快判Real复核：低PROBE不能排除局部编辑；可补测局部或坚持Real/Uncertain，仅一次", allowed_actions="next turn legal local call or verdict; illegal→fallback pre-review Real",
        blocking="yes(退回)", retry_limit="每会话一次fast_real_review_sent", dedup_scope="fast_real_review_sent",
        budget_effect="消耗正常turn", label_effect="非法响应回退pre-review Real；不静默改标签",
        actual_runtime_usage=f"A0 {lc_kinds['A0']['fast_real_review']}次/A1 {lc_kinds['A1']['fast_real_review']}次；A0 94 call+2 reaffirm Real",
        recommendation="keep as fast semantic review; 文档明确fixed", rule_type="D", bucket="semantic_review", v0=True, v1=True, changed_in_14197=False, affects_A1_B0="A1 fast启用；B0不启用")
    add(rule_id="R-LC-DEDUP", historical_issue_id="P-06", rule_name="LAST CHECK issue去重/证据状态重置",
        file="state_machine/controller.py", function="_last_check_issue_key", needle='def _last_check_issue_key',
        version="V0+V1", mode="deep", trigger_condition="每条LAST CHECK issue以(kind,code,evidence_key,tools)写入last_check_seen_issues；新证据evidence_key改变后重新允许",
        data_source="evidence_chain evidence_ids sorted tuple + issue metadata", feature_flag="last_check", execution_stage="post_verdict_review",
        feedback_text="同关键证据不重复发送同一issue", allowed_actions="抑制重复反馈", blocking="yes for repeated occurrence",
        retry_limit="同证据同issue一次", dedup_scope="last_check_seen_issues", budget_effect="避免重复消耗turn", label_effect="无",
        actual_runtime_usage="B0/B1 checks见上；同issue复用证据无重复计数见14.198审计",
        recommendation="keep; move into FeedbackPlanner", rule_type="E", bucket="execution_limit", v0=True, v1=True, changed_in_14197=False, affects_A1_B0="仅deep")
    add(rule_id="R-LOCAL-EXPLAIN", historical_issue_id="P-12/BD-2", rule_name="深判局部解释审计（每轮局部返回后记录location/visible/effect/reliability线索，不阻止动作）",
        file="state_machine/controller.py", function="ForensicStateMachine.run", needle='pending_local_explanation = {',
        version="V0+V1", mode="deep", trigger_condition="v3 deep evidence_injection!=none FORENSIC_DEEP_LOCAL_REVIEW!=0 且本地专家返回后下一轮",
        data_source="raw_output + pending need_trufor", feature_flag="FORENSIC_DEEP_LOCAL_REVIEW(default1)", execution_stage="post_model_turn_audit",
        feedback_text="无（只记录observed/not_detected；correction_sent=false）", allowed_actions="无", blocking="no(audit only)",
        retry_limit="每local return一次", dedup_scope="per local return", budget_effect="无", label_effect="无",
        actual_runtime_usage=f"B0 {st['B0']['local_explanation_checks_n']}条/B1 {st['B1']['local_explanation_checks_n']}条",
        recommendation="keep audit only; 可作为后续提示质量指标", rule_type="F", bucket="audit_only", v0=True, v1=True, changed_in_14197=False, affects_A1_B0="仅deep")

    # Prompt semantic guidance (D)
    add(rule_id="R-PROMPT-SEM", historical_issue_id="P-08/P-10/BD-1", rule_name="共享TruFor三指标语义/五档方向（V1新）",
        file="mllm/evidence_semantics.py", function="TRUFOR_METRIC_SEMANTICS_EN", needle='TRUFOR_METRIC_SEMANTICS_EN = (',
        version="V1新增（V0无此模块；V0有TruFor band但无五档方向共享段）", mode="fast+deep", trigger_condition="所有MLLM调用system prompt注入",
        data_source="静态语义块+token band_meaning", feature_flag="request_mode; evidence_semantics always", execution_stage="prompt_system",
        feedback_text="三指标职责/分档方向/strong_candidate含义", allowed_actions="指导模型判断，不强制调用", blocking="no(prompt guidance)",
        retry_limit="每轮system prompt重复", dedup_scope="—", budget_effect="增加输入tokens(fast +5.4k chars)", label_effect="间接影响模型;无控制器改标签",
        actual_runtime_usage="全部140×2 V1会话；V1 fast/deep system prompt hash验证一致",
        recommendation="保留语义但压缩重复/去重；保留必要语义红线", rule_type="D", bucket="semantic_review", v0=False, v1=True, changed_in_14197=True, affects_A1_B0="A1使用；B0不使用V1文本，深判回B0后不注入")
    add(rule_id="R-PROMPT-ADOPT", historical_issue_id="P-08/PC-04/BD-2", rule_name="共享局部证据采纳语义（strong_candidate非必要/高响应中低可靠可用/自然反证需同区结构）",
        file="mllm/evidence_semantics.py", function="LOCAL_ADOPTION_EN", needle='LOCAL_ADOPTION_EN = (',
        version="V1新增", mode="fast+deep", trigger_condition="system prompt+local返回提示", data_source="共享语义块", feature_flag="request_mode", execution_stage="prompt_system+tool_return",
        feedback_text="局部采纳/反驳边界", allowed_actions="模型自主判断", blocking="no(prompt guidance)", retry_limit="—", dedup_scope="—",
        budget_effect="注入token", label_effect="间接影响", actual_runtime_usage="全部V1会话；14.198强采纳改善但高响应中低可靠仍误采",
        recommendation="保留核心语义；避免重复与过度开放措辞；不写控制器标签规则", rule_type="D", bucket="semantic_review", v0=False, v1=True, changed_in_14197=True, affects_A1_B0="仅A1")
    add(rule_id="R-PROMPT-PIM", historical_issue_id="P-08/PC-05/BD-6", rule_name="共享PIM自主复核语义（可首调/无固定顺序/无可靠性/无图级分/同区非证明）",
        file="mllm/evidence_semantics.py", function="PIM_REVIEW_EN", needle='PIM_REVIEW_EN = (',
        version="V1新增", mode="fast+deep", trigger_condition="system prompt+local备注", data_source="共享语义块", feature_flag="request_mode", execution_stage="prompt_system+tool_return",
        feedback_text="PIM触发条件/不机械调用/同区语义", allowed_actions="模型自主选择", blocking="no(prompt guidance)", retry_limit="—", dedup_scope="—",
        budget_effect="注入token", label_effect="间接影响", actual_runtime_usage="V1 PIM fast33→1、deep9→10；权限未变",
        recommendation="保留自治语义；提示中的未调用PIM负向句模板需改（避免未测负向声明）", rule_type="D", bucket="semantic_review", v0=False, v1=True, changed_in_14197=True, affects_A1_B0="仅A1")
    add(rule_id="R-PROMPT-FAST", historical_issue_id="PC-07/BA-4/BD-2", rule_name="快判提示模式规则（只判overall / CLOSE FIRST / REAL review说明 / 单action）",
        file="mllm/message_builder.py", function="build_forensic_prompt", needle='FAST MODE (this session answers only the overall question)',
        version="V0+V1（V1重写并引入共享语义，+5413 chars）", mode="fast", trigger_condition="fast system prompt", data_source="message_builder常量+shared_semantics", feature_flag="request_mode=fast",
        execution_stage="prompt_system", feedback_text="快判总体规则/Real review/单动作", allowed_actions="call或verdict", blocking="no(prompt guidance)",
        retry_limit="—", dedup_scope="—", budget_effect="fast system prompt 27754→33167 chars(+19.5%)", label_effect="间接影响",
        actual_runtime_usage="A0/A1各140会话；V1 prompt hash bbe0e3e86fce3431验证140/140；仍残留certainty rule9/结构B矛盾",
        recommendation="fix_before_freeze: 清理fast不需要的deep certainty规则/结构B矛盾，明确裸verdict/非法格式规则，减少重复共享块", rule_type="D", bucket="semantic_review", v0=True, v1=True, changed_in_14197=True, affects_A1_B0="A1使用新版本；B0不用此文本")
    add(rule_id="R-PROMPT-DEEP", historical_issue_id="P-08/PC-02/03/04/07/09", rule_name="深判提示模式规则（joint schema / 三问题 / 候选评估 / LAST CHECK / 原始图观察）",
        file="mllm/message_builder.py", function="build_forensic_prompt", needle='DEEP TASK: the overall `verdict` is the ONLY whole-image truth judgment',
        version="V0+V1（V1压缩并加入共享语义/fca1e19e明确三问题，+1264 chars）", mode="deep", trigger_condition="deep system prompt", data_source="message_builder常量+shared_semantics", feature_flag="request_mode=deep",
        execution_stage="prompt_system", feedback_text="deep目标/证据职责/候选评估/解释/协议", allowed_actions="call或verdict", blocking="no(prompt guidance)",
        retry_limit="—", dedup_scope="—", budget_effect="deep system 44569→45833 chars(+2.84%)；每轮状态/提醒仍反复", label_effect="间接影响",
        actual_runtime_usage="B0/B1各140会话；B0 hash8270f418371e3fea，B1 hash9f36f652cdb7e524验证140/140",
        recommendation="若深判回B0，保持V0文本；V1深判不采用；清理V0与V1共有的重复/冲突旧句", rule_type="D", bucket="semantic_review", v0=True, v1=True, changed_in_14197=True, affects_A1_B0="B0使用V0旧文本；A1 fast不受deep文本影响")
    add(rule_id="R-PROMPT-SYN", historical_issue_id="P-08/BD-2/BD-7", rule_name="独立synthesis提示（只解释不改判/冻结字段/禁编造数值与同区支持）",
        file="mllm/message_builder.py", function="INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT", needle='INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT = (',
        version="V0+V1（V1加入三指标/非强候选可支持语义，1865→1992 chars）", mode="deep", trigger_condition="deep accepted/legal verdict后独立synthesis调用",
        data_source="冻结verdict/evidence_chain/原图", feature_flag="deep+local capability; request_mode", execution_stage="post_verdict_synthesis",
        feedback_text="只解释不改判；自然语言要求", allowed_actions="生成synthesis；不可改final字段", blocking="no(失败只记录 synthesis_check)",
        retry_limit="单次generate_independent_report，无格式重试", dedup_scope="一次/会话", budget_effect="max_new_tokens=1024；独立输入tokens",
        label_effect="不改标签/报告/证据；独立输出synthesis", actual_runtime_usage=f"B0 synthesis completed {st['B0']['synthesis_completed']}/140；B1 {st['B1']['synthesis_completed']}/140 skipped {st['B1']['synthesis_skipped']}",
        recommendation="keep; V0/V1 selection with deep choice; protect frozen fields", rule_type="D", bucket="semantic_review", v0=True, v1=True, changed_in_14197=True, affects_A1_B0="B0用V0 synthesis prompt（aad42ae1）；A1 fast不调用synthesis")

    # Execution limits
    add(rule_id="R-TOOL-UNAVAIL", historical_issue_id="R-UNCALLED-TOOL/P-19", rule_name="请求未知/未服务工具：不执行、发notice、记unavailable",
        file="state_machine/controller.py", function="ForensicStateMachine.run", needle='if expert is None:',
        version="V0+V1", mode="fast+deep", trigger_condition="解析到call但source不在experts/_expert_by_call",
        data_source="parser call + expert registry", feature_flag="served tools", execution_stage="tool_dispatch",
        feedback_text="本次会话不提供X；可用工具…请选择可用", allowed_actions="continue", blocking="no(不执行)", retry_limit="每次请求",
        dedup_scope="per request", budget_effect="不增加expert_call_count；消耗model turn", label_effect="无",
        actual_runtime_usage="560会话 unavailable_tool_calls=0", recommendation="keep", rule_type="E", bucket="execution_limit",
        v0=True, v1=True, changed_in_14197=False, affects_A1_B0="共用")
    add(rule_id="R-TOOL-DUP", historical_issue_id="R-DUP-CALL/P-19", rule_name="重复请求已整图测量工具：跳过执行、不扣expert预算、记duplicate/no_progress",
        file="state_machine/controller.py", function="ForensicStateMachine.run", needle='if source_name in measured_sources:',
        version="V0+V1", mode="fast+deep", trigger_condition="请求的source已在measured_sources",
        data_source="measured_sources+evidence_chain", feature_flag="无", execution_stage="tool_dispatch",
        feedback_text="已在本会话测量过；重复调用跳过执行；请转向未解决问题", allowed_actions="continue", blocking="no(不执行)",
        retry_limit="每次重复请求", dedup_scope="per source/turn signature repeat", budget_effect="不扣expert budget；消耗model turn并计no_progress/repeated",
        label_effect="无", actual_runtime_usage="560会话 skipped_duplicate_calls=0, suppressed_duplicate=0", recommendation="keep", rule_type="E",
        bucket="execution_limit", v0=True, v1=True, changed_in_14197=False, affects_A1_B0="共用")
    add(rule_id="R-TOOL-FAIL", historical_issue_id="R-TOOL-FAIL/P-19", rule_name="专家执行异常：failed token/不写measured/notice/state",
        file="state_machine/controller.py", function="ForensicStateMachine.run", needle='except Exception as exc:  # noqa: BLE001',
        version="V0+V1", mode="fast+deep", trigger_condition="expert.analyze抛出异常", data_source="expert execution",
        feature_flag="无", execution_stage="tool_dispatch", feedback_text="工具执行失败：不是中性测量；说明限制/尝试其他工具",
        allowed_actions="continue", blocking="no(不生成有效证据)", retry_limit="每次失败执行", dedup_scope="per source",
        budget_effect="已消耗expert_call_count；不写measured_sources", label_effect="无有效测量；模型可Uncertain",
        actual_runtime_usage="560会话 failed_tool_calls=0", recommendation="keep", rule_type="E", bucket="execution_limit",
        v0=True, v1=True, changed_in_14197=False, affects_A1_B0="共用")
    add(rule_id="R-TOOL-EXEC", historical_issue_id="R-TOOL-EXEC/P-06", rule_name="专家调用计数/预算上限5（每次合法调用+1；重复/不执行不计）",
        file="state_machine/controller.py", function="ForensicStateMachine.run", needle='expert_call_count += 1',
        version="V0+V1", mode="fast+deep", trigger_condition="合法call且source未测且非重复/失败前置拒绝", data_source="tool calls",
        feature_flag="MAX_EXPERT_CALLS=5", execution_stage="tool_dispatch", feedback_text="无（超预算时由halting/禁止调用反馈）",
        allowed_actions="执行专家", blocking="no", retry_limit="最大5专家调用/会话", dedup_scope="per session",
        budget_effect="expert_call_count++；达到5触发budget_exhausted/强制结案", label_effect="证据进入token",
        actual_runtime_usage=f"all140 expert_calls总数 A0/A1/B0/B1={st['A0']['expert_calls']}/{st['A1']['expert_calls']}/{st['B0']['expert_calls']}/{st['B1']['expert_calls']}；max=3/2/3/3(单会话)远未达5",
        recommendation="keep; 评估expert budget与model turn的独立约束是否需统一（P-06）", rule_type="E", bucket="execution_limit",
        v0=True, v1=True, changed_in_14197=False, affects_A1_B0="共用")
    add(rule_id="R-BUDGET-TURNS", historical_issue_id="P-06/AZ", rule_name="模型轮次预算MAX_MODEL_TURNS=6，while最多7个顶层turn(含forced/extra另计)",
        file="state_machine/controller.py", function="ForensicStateMachine.run", needle='while model_turn_count < MAX_MODEL_TURNS + 1:',
        version="V0+V1", mode="fast+deep", trigger_condition="每次controller generate前检查while；model_turn_count在顶层/forced/correction/extra递增",
        data_source="model_turn_count", feature_flag="MAX_MODEL_TURNS=6", execution_stage="loop_control", feedback_text="无（边界触发forced/extra/failure）",
        allowed_actions="受限循环", blocking="yes(循环终止)", retry_limit="顶层最多7 calls; forced/correction/extra另加", dedup_scope="per session",
        budget_effect="限制正常turn；client attempts不占turn", label_effect="无直接",
        actual_runtime_usage=f"all140 model_turns总 A0/A1/B0/B1={st['A0']['model_turns']}/{st['A1']['model_turns']}/{st['B0']['model_turns']}/{st['B1']['model_turns']}；单会话max记录见budget_analysis",
        recommendation="document exact worst-case; consider separating protocol retries vs semantic rounds", rule_type="E", bucket="execution_limit",
        v0=True, v1=True, changed_in_14197=False, affects_A1_B0="共用")
    add(rule_id="R-BUDGET-HALT", historical_issue_id="R-V3-HALT/P-12", rule_name="v3 halting：legal verdict→model_concluded；invalid_actions>=3 format_failure；repeated_actions>=2 loop_protection；turns>=6或calls>=5 budget_exhausted",
        file="state_machine/halting_v3.py", function="HaltingPolicyV3.decide", needle='def decide',
        version="V0+V1", mode="fast+deep", trigger_condition="每次model turn后；proposed legal label立即halt；否则按invalid/repeated/turns/calls",
        data_source="model_turns/expert_calls/evidence_chain/candidate_verdict/loop guards", feature_flag="HALTING_POLICY=v3", execution_stage="after_model_turn",
        feedback_text="非法标签/预算耗尽由controller给反馈/forced", allowed_actions="continue or halt", blocking="yes(loop stop)",
        retry_limit="—", dedup_scope="per session", budget_effect="预算终止/继续", label_effect="不改标签；仅停止理由",
        actual_runtime_usage="560会话全部v3；非法/重复0，budget_exhausted/forced B1 3/1", recommendation="keep; 删除v3无消费者的confidence字段/统一高预算文档",
        rule_type="E", bucket="execution_limit", v0=True, v1=True, changed_in_14197=False, affects_A1_B0="共用")
    add(rule_id="R-BUDGET-FORCED", historical_issue_id="R-FORCED/E-02/R-NOPARSE", rule_name="无合法裁决/预算边界forced closing turn；fallback Uncertain/no_parseable",
        file="state_machine/controller.py", function="ForensicStateMachine.run", needle='note = self._conclusion_note(',
        version="V0+V1", mode="fast+deep", trigger_condition="accepted为假（无合法verdict或无report）或HaltingChecker/v3 halt但无合法候选",
        data_source="decision/candidate_verdict/ledger/conversation", feature_flag="v3 closing path", execution_stage="closing",
        feedback_text="结案说明+格式contract（final）", allowed_actions="generate final verdict only; calls不执行", blocking="yes(强制结案/失败)",
        retry_limit="每会话至多一次forced conclusion", dedup_scope="per session", budget_effect="model_turn_count++, forced_conclusion_turns++",
        label_effect="不发明标签；无合法verdict→Uncertain/no_parseable_conclusion", actual_runtime_usage=f"B1 forced_conclusion_turns={st['B1']['forced_conclusion_turns']}；A0/A1/B0=0；B1 cand_closing_turn=1",
        recommendation="keep; fallback统一objective（已实现）；文档明确forced预算", rule_type="E", bucket="execution_limit", v0=True, v1=True, changed_in_14197=False, affects_A1_B0="共用")
    add(rule_id="R-BUDGET-INLINE", historical_issue_id="P-06/AZ", rule_name="证据/客观纠正inline：预算内最多一次；turn>=6不inline→deep extra final-only或显式失败",
        file="state_machine/controller.py", function="ForensicStateMachine.run", needle='if (defects and HALTING_POLICY == "v3"',
        version="V0+V1", mode="fast+deep", trigger_condition="正式候选存在ledger/region/objective defect且accepted；model_turn_count<6可inline correction；>=6边界",
        data_source="defects+model_turn_count+mode/local capability", feature_flag="MAX_MODEL_TURNS", execution_stage="post_verdict_correction",
        feedback_text="具体校验/引用/同区/客观反馈+final格式contract", allowed_actions="rewrite only; calls不执行", blocking="yes(纠正失败→失败)",
        retry_limit="一次inline correction；边界deep仅一次extra final-only", dedup_scope="per candidate", budget_effect="inline +1 model turn；extra +1",
        label_effect="纠正须重新通过协议/客观校验才采纳；失败不覆盖原候选且标记失败", actual_runtime_usage=f"correction_attempted A0/A1/B0/B1={st['A0']['correction_attempted']}/{st['A1']['correction_attempted']}/{st['B0']['correction_attempted']}/{st['B1']['correction_attempted']}；adopted={st['A0']['correction_adopted']}/{st['A1']['correction_adopted']}/{st['B0']['correction_adopted']}/{st['B1']['correction_adopted']}",
        recommendation="keep; 修复校验误拒/反馈陷阱；考虑保留合法原候选? 需谨慎不绕过事实校验", rule_type="E", bucket="execution_limit", v0=True, v1=True, changed_in_14197=False, affects_A1_B0="共用")
    add(rule_id="R-BUDGET-EXTRA", historical_issue_id="R-EXTRA/E-02/AZ", rule_name="单次extra final-only（deep local且预算边界、validation_failed）：final-only重新校验可采纳或失败",
        file="state_machine/controller.py", function="ForensicStateMachine.run", needle='verdict_validation_extra_turn_count == 0',
        version="V0+V1(§14.169后)", mode="deep", trigger_condition="v3 deep local + final_verdict.verdict_validation_failed + extra_turn_count==0 + 预算边界/forced/no_parseable/label conflict",
        data_source="final_verdict + last_objective_result + budget", feature_flag="deep local capability; MAX_MODEL_TURNS", execution_stage="post_verdict_extra_correction",
        feedback_text="唯一一次额外final-only正式裁决纠正机会；基于已有证据；不调用工具", allowed_actions="verdict/report rewrite only",
        blocking="yes(通过即adopt，失败→system failure)", retry_limit="一次/会话", dedup_scope="per session",
        budget_effect="extra_final_validation_turns+=1；model_turn_count+=1", label_effect="仅当通过协议/客观校验才替换；否则保留原失败状态",
        actual_runtime_usage=f"extra_final_sessions B1={st['B1']['extra_final_sessions']}(0879/dafe/c5f20全部失败)；A/B0=0",
        recommendation="keep; 修复primary_evidence契约与其它误拒后，extra final-only才不致被阻塞", rule_type="E", bucket="execution_limit", v0=True, v1=True, changed_in_14197=False, affects_A1_B0="仅deep(B0保留此机制)")
    add(rule_id="R-TOOL-DELIVERY", historical_issue_id="P-19/P-09/BD-5", rule_name="证据投递/附件：text+image默认；每轮附件按顺序≤4；local原图/异常/可靠性图；匿名路径",
        file="state_machine/controller.py", function="ForensicStateMachine.run", needle='if self._evidence_injection == "none":',
        version="V0+V1", mode="fast+deep", trigger_condition="专家成功返回后按evidence_injection投递slim JSON/图片；MAX_REGION_IMAGES_PER_TURN=4；首轮原图唯一",
        data_source="evidence_token model_visible + artifact_rels + image_meta", feature_flag="evidence_injection; artifact cap", execution_stage="tool_return_delivery",
        feedback_text="token JSON + state note + local hints", allowed_actions="模型基于可见证据判断", blocking="no(presentation)",
        retry_limit="每成功token一次", dedup_scope="per evidence_id", budget_effect="增加输入tokens/图像tokens", label_effect="间接影响",
        actual_runtime_usage="560会话全部text+image；附件/上下文审计0 failures（见14.198 run_validation）；PIM token合并候选语义仍有21例调用风险",
        recommendation="keep cap/anonymous; PIM token明确自有/merged边界", rule_type="E", bucket="execution_limit", v0=True, v1=True, changed_in_14197=True, affects_A1_B0="共用；V1修改local note/token顺序")
    add(rule_id="R-EVID-RECT", historical_issue_id="P-19/AY", rule_name="EvidenceRectifier+EvidenceConsistencyChecker在投递前纠正token support/解释文本",
        file="state_machine/evidence_rectifier.py", function="EvidenceRectifier.rectify", needle='def rectify',
        version="V0+V1", mode="fast+deep", trigger_condition="专家token构建后；support/方向与校准/registry不一致或文本冲突时改写token字段/句子",
        data_source="raw expert result + token + calibration/registry", feature_flag="uses_reference? rectify(prefer_registry=not uses_reference)", execution_stage="post_tool_before_delivery",
        feedback_text="无（直接改token support/interpretation_text）", allowed_actions="无", blocking="no", retry_limit="每token一次",
        dedup_scope="per token", budget_effect="无", label_effect="不改最终标签；修改模型可见证据token",
        actual_runtime_usage="运行时token改写需按trace字段审计（rectifier/consistency字段出现次数见evidence_citation_audit；V1未改此模块）",
        recommendation="keep versioned audit; 未来合并为只读projection+版本化policy", rule_type="E", bucket="execution_limit", v0=True, v1=True, changed_in_14197=False, affects_A1_B0="共用")
    add(rule_id="R-CAND-REGION", historical_issue_id="P-09/BD-5/AY-2", rule_name="候选区域/空间关系构建与稳定ID（合并IoU/own/other/per_source/spatial_evidence）",
        file="state_machine/candidate_regions.py", function="build_candidates_with_spatial", needle='def build_candidates_with_spatial',
        version="V0+V1", mode="fast+deep", trigger_condition="局部专家成功token后基于maps/candidates构建/合并且更新candidate_history与spatial_relations",
        data_source="expert maps/candidates + prior candidates + spatial_relations", feature_flag="spatial relation always", execution_stage="post_tool_evidence_representation",
        feedback_text="candidate JSON/空间关系/notes", allowed_actions="模型基于candidate_id引用", blocking="no", retry_limit="每local token",
        dedup_scope="candidate ID stable per session (c1..)", budget_effect="无", label_effect="不改标签；决定模型可见候选/引用ID",
        actual_runtime_usage="14.198全部deep session；候选合并/排序/own候选边界争议（P-09/BA-3/BB-5），21例PIM调用含merged sources待审",
        recommendation="keep; PIM token显式own vs merged; 增加候选交付审计", rule_type="E", bucket="execution_limit", v0=True, v1=True, changed_in_14197=True, affects_A1_B0="共用；V1 evidence_tokenizer调整candidate字段顺序/文案")

    # Audit only
    add(rule_id="R-AUDIT-TRACKER", historical_issue_id="P-05/P-16/AW", rule_name="InvestigationTracker运行期事件/冻结快照/reconcile（只读状态审计）",
        file="state_machine/investigation_state.py", function="InvestigationTracker.snapshot", needle='def snapshot',
        version="V0+V1(§14.188接入)", mode="fast+deep", trigger_condition="session start、每turn/tool/feedback/permission、termination；最终冻结snapshot",
        data_source="measurement/failure/duplicate/request/budget/termination events", feature_flag="runtime tracker always", execution_stage="runtime_state_tracking",
        feedback_text="供_state_note/_tool_status/coverage/validation读取status/views；本身不直接发反馈", allowed_actions="record only",
        blocking="no", retry_limit="—", dedup_scope="event seq per session", budget_effect="无（仅记录）", label_effect="无",
        actual_runtime_usage="560会话每会话独立tracker；final snapshot consistency见investigation_state_audit.csv",
        recommendation="keep as single state source; 清理兼容measured_sources/failed_sources双写", rule_type="F", bucket="audit_only", v0=True, v1=True, changed_in_14197=False, affects_A1_B0="共用")
    add(rule_id="R-AUDIT-CAND", historical_issue_id="P-13/AY-3/F-4", rule_name="候选采纳/降级/权限审计（candidate_adoption_audit, local_downgrade, review_action_permission_audit）",
        file="state_machine/controller.py", function="_build_candidate_adoption_audit", needle='def _build_candidate_adoption_audit',
        version="V0+V1", mode="deep(部分fast)", trigger_condition="deep v3 session结束前；读取已收集记录生成adoption/permission/local_downgrade审计",
        data_source="final_output/verdict/evidence_chain/candidates/review_rounds", feature_flag="v3 deep", execution_stage="post_verdict_audit",
        feedback_text="无", allowed_actions="无", blocking="no", retry_limit="一次/session", dedup_scope="—", budget_effect="无", label_effect="无",
        actual_runtime_usage="deep 280会话全部生成；用于14.198采纳统计/本审计",
        recommendation="keep audit only; 依赖公共纯函数（P-13）", rule_type="F", bucket="audit_only", v0=True, v1=True, changed_in_14197=False, affects_A1_B0="deep B0")
    add(rule_id="R-AUDIT-SYN", historical_issue_id="P-20/E-05", rule_name="独立synthesis冻结字段/evidence_chain保护与跳过无效裁决",
        file="state_machine/controller.py", function="ForensicStateMachine._run_independent_synthesis", needle='def _run_independent_synthesis',
        version="V0+V1(§14.141/§14.188)", mode="deep", trigger_condition="deep+local capability；verdict_status!=no_parseable且validation未被拒；冻结protected keys/evidence digest",
        data_source="final_output+final_verdict+evidence_chain+investigation_snapshot", feature_flag="request_mode=deep; client generate_independent_report", execution_stage="post_verdict_synthesis",
        feedback_text="synthesis text；失败/跳过为空+记录synthesis_check", allowed_actions="生成解释文本，不改变final字段", blocking="no（失败不撤销accepted，单列report_generation_failed/synthesis_status）",
        retry_limit="单次报告call（max_retries由client默认? generate_independent_report单inference）", dedup_scope="一次/session", budget_effect="max_new_tokens=1024 (独立tokens)",
        label_effect="不改变verdict/local/report/evidence；输出synthesis", actual_runtime_usage=f"B0 completed {st['B0']['synthesis_completed']}/140；B1 completed {st['B1']['synthesis_completed']}/140 skipped {st['B1']['synthesis_skipped']}(全为invalid verdict系统失败)",
        recommendation="keep; report failure status separately; 用户确认synthesis不参与正式检测正确性", rule_type="F", bucket="audit_only", v0=True, v1=True, changed_in_14197=False, affects_A1_B0="deep B0启用；A1不调用")
    add(rule_id="R-AUDIT-STATUS", historical_issue_id="AY-3/AY-4", rule_name="final_status与dual_metrics raw/formal投影（只读结果口径）",
        file="state_machine/final_status.py", function="derive_final_status", needle='def derive_final_status',
        version="V0+V1(§14.191)", mode="fast+deep", trigger_condition="最终verdict确定后记录final_status；离线评测project raw/valid",
        data_source="verdict/verdict_status/validation_pipeline/evidence_check/validation/independent_synthesis",
        feature_flag="final_status_14191/1", execution_stage="post_verdict_status",
        feedback_text="无", allowed_actions="无", blocking="no", retry_limit="—", dedup_scope="per session", budget_effect="无", label_effect="如实区分model_submitted/validation_failed/accepted/active_uncertain/system_failure",
        actual_runtime_usage="560会话全部final_status schema；独立复算0 label mismatch；fast local占位问题见metric_reconciliation",
        recommendation="keep; 老记录口径仅注记", rule_type="F", bucket="audit_only", v0=True, v1=True, changed_in_14197=False, affects_A1_B0="共用")
    add(rule_id="R-AUDIT-POST", historical_issue_id="P-13/AW", rule_name="事后InvestigationAudit/abstention_reasons/spatial_evidence_audit（只读，不回流决策）",
        file="state_machine/investigation_audit.py", function="build_session_investigation_audit", needle='def build_session_investigation_audit',
        version="V0+V1", mode="fast+deep", trigger_condition="session结束后从conversation/evidence/model_calls/final_verdict重建离线tracker/abstention/spatial audit",
        data_source="conversation/evidence_chain/model_calls/runtime snapshot", feature_flag="posthoc audit always; try/except不影响session", execution_stage="post_session_audit",
        feedback_text="无", allowed_actions="无", blocking="no", retry_limit="每次session一次", dedup_scope="—", budget_effect="无", label_effect="无",
        actual_runtime_usage="560会话均生成；用于统计/工作台", recommendation="keep read-only; 消除私有反向依赖(P-13)", rule_type="F", bucket="audit_only",
        v0=True, v1=True, changed_in_14197=False, affects_A1_B0="共用")
    add(rule_id="R-AUDIT-REPORT", historical_issue_id="P-07/P-20", rule_name="report_check/工具状态分离审计（不写模型报告）",
        file="state_machine/controller.py", function="ForensicStateMachine.run", needle='report_check = {',
        version="V0+V1(§14.189)", mode="fast+deep", trigger_condition="每个正式结案/最终verdict组装时记录report_check及tool_status",
        data_source="model_candidate.report + tracker snapshot", feature_flag="v3", execution_stage="finalization_audit",
        feedback_text="无（缺失report经R-REP-01阻塞）", allowed_actions="无", blocking="no", retry_limit="—", dedup_scope="per candidate", budget_effect="无", label_effect="report原样；结构化状态分开",
        actual_runtime_usage="见report_checks统计；A1/B1 0 auto_prefix/normalization/fallback", recommendation="keep", rule_type="F", bucket="audit_only",
        v0=True, v1=True, changed_in_14197=False, affects_A1_B0="共用")

    # Legacy G
    add(rule_id="R-LEGACY-V1", historical_issue_id="P-12", rule_name="v1 HaltingChecker/旧强制冲突结论路径（仅FORENSIC_HALTING_POLICY=v1回放）",
        file="state_machine/controller.py", function="ForensicStateMachine.run", needle='should_halt, reason = HaltingChecker.check(',
        version="V0+V1", mode="replay only", trigger_condition="HALTING_POLICY=v1；当前正式配置v3不执行",
        data_source="HaltingChecker", feature_flag="FORENSIC_HALTING_POLICY", execution_stage="legacy_halting",
        feedback_text="旧budget/conflict消息", allowed_actions="旧强制结案", blocking="yes if enabled", retry_limit="旧规则", dedup_scope="—",
        budget_effect="旧预算", label_effect="旧policy_label/confidence", actual_runtime_usage="560会话0执行(v3)",
        recommendation="quarantine replay-only; 移除/冻结旧confidence字段", rule_type="G", bucket="legacy", v0=True, v1=True, changed_in_14197=False, affects_A1_B0="不活跃（A1/B0均v3）")
    add(rule_id="R-LEGACY-V2", historical_issue_id="P-12", rule_name="v2 posterior/reference/advisory路径（仅FORENSIC_HALTING_POLICY=v2回放）",
        file="state_machine/halting_v2.py", function="HaltingPolicyV2.decide", needle='def decide',
        version="V0+V1", mode="replay only", trigger_condition="HALTING_POLICY=v2；当前v3不加载参考表",
        data_source="calibration reference", feature_flag="FORENSIC_HALTING_POLICY", execution_stage="legacy_halting",
        feedback_text="旧reference/advisory", allowed_actions="旧策略", blocking="yes if enabled", retry_limit="旧规则", dedup_scope="—",
        budget_effect="旧", label_effect="旧policy_label", actual_runtime_usage="0执行(v3)", recommendation="quarantine replay-only", rule_type="G", bucket="legacy",
        v0=True, v1=True, changed_in_14197=False, affects_A1_B0="不活跃")
    add(rule_id="R-LEGACY-REPORT", historical_issue_id="P-07", rule_name="已失效report归一化helper/旧前缀（无生产调用；仅测试）",
        file="state_machine/controller.py", function="_normalize_measured_tool_status", needle='def _normalize_measured_tool_status',
        version="V0+V1(保留helper)", mode="dead", trigger_condition="运行期无调用（旧测试直接引用）",
        data_source="—", feature_flag="dead helper", execution_stage="legacy_dead_code", feedback_text="—", allowed_actions="—",
        blocking="no", retry_limit="—", dedup_scope="—", budget_effect="无", label_effect="无（不执行）", actual_runtime_usage="0调用；历史旧trace前缀只读",
        recommendation="保留兼容测试或删除并迁移测试；勿误认为生效规则", rule_type="G", bucket="legacy", v0=True, v1=True, changed_in_14197=False, affects_A1_B0="不活跃")
    add(rule_id="R-LEGACY-PROMPT", historical_issue_id="P-11/P-18/BA-4", rule_name="死/旧提示常量与restore_fast_prompt历史FAST_REAL/RULE10_11覆盖",
        file="mllm/legacy_fast_policy.py", function="restore_fast_prompt", needle='def restore_fast_prompt',
        version="V0+V1(V1停止旧FAST_REAL/RULE10_11覆盖，仅保留PROBE/raw_band恢复)", mode="fast legacy", trigger_condition="构建fast prompt时restore_fast_prompt；旧常量部分只保留代码不生效",
        data_source="message_builder静态常量", feature_flag="—", execution_stage="prompt_assembly_legacy",
        feedback_text="旧FAST_REAL/FAST_RULE10_11文本未替换", allowed_actions="—", blocking="no", retry_limit="—", dedup_scope="—", budget_effect="—",
        label_effect="旧常量不影响V1当前prompt", actual_runtime_usage="V1 restore仅替换FAST_PROBE_ACTION与FAST_RULE7；旧FAST_REAL/RULE10_11常量死代码；A0仍使用旧整体文本",
        recommendation="clean up明确legacy-only/注释；保持V1 hash不变", rule_type="G", bucket="legacy", v0=True, v1=True, changed_in_14197=True, affects_A1_B0="A1仍调用restore但只改2块；B0不用")
    return R


def build_matrices(st, lc_kinds, report_checks):
    perm = [
        ("PERM-01", "模型自主选择首个专家（probe/trufor/pim任一）", "yes", "yes",
         "R-FMT-03/R-TOOL-EXEC/R-PROMPT-PIM；无首调禁用规则", "fast+deep",
         f"first_tool分布 A0={dict(st_first['A0'])} A1={dict(st_first['A1'])} B0={dict(st_first['B0'])} B1={dict(st_first['B1'])}；PIM首调0次",
         "V0/V1均允许PIM首调；实际模型几乎均先PROBE（B1 51724先TruFor）"),
        ("PERM-02", "PIM作为第一个局部/首个工具调用", "yes", "yes", "tool registry包含pim；无顺序限制；R-PROMPT-PIM说明可首调", "fast+deep",
         "14.198 PIM首调0/55次调用；全部在probe或trufor之后；工具描述V0/V1均写Either local tool may be called first", "权限存在，实际未使用"),
        ("PERM-03", "TruFor之后调用PIM复核", "yes", "yes", "R-PROMPT-PIM; 无controller显式禁止; R-TOOL-DUP只拦重复", "fast+deep",
         "B0 9/9、B1 11/12为probe->trufor->pim；A0 33/33", "允许；实际主要路径"),
        ("PERM-04", "PIM之后调用TruFor复核", "yes", "yes", "共享语义明确both may be called first or re-check；无顺序限制", "fast+deep",
         "§14.198未观察到PIM->TruFor实际调用顺序(0会话)", "权限存在；未被实际使用"),
        ("PERM-05", "首轮/任意轮直接调用PROBE或只调用整图工具结案", "yes", "yes", "R-FMT-03/R-BUDGET-HALT; 无强制局部调用", "fast+deep",
         f"A0 probe calls {st['A0']['probe_calls']}/140; A1 {st['A1']['probe_calls']}/140; B0 {st['B0']['probe_calls']}/140; B1 {st['B1']['probe_calls']}/135",
         "允许；fast高PROBE直接结案路径存在；deep可仅probe后结案但可能触发LAST CHECK/coverage反馈"),
        ("PERM-06", "模型只用一个专家结案/拒绝第二位专家", "yes", "yes", "R-PROMPT-ADOPT/PIM; R-FAST-REAL仅低PROBE Real退一次", "fast+deep",
         f"单专家会话数 A0={st['A0']['single_expert']} A1={st['A1']['single_expert']} B0={st['B0']['single_expert']} B1={st['B1']['single_expert']}",
         "允许；deep Not tampered高响应候选可能触发candidate_exclusion反馈但不禁止模型坚持"),
        ("PERM-07", "模型提交Real/Not tampered但拒绝解释高响应候选", "yes(需说明)", "yes(需说明)", "R-LC-CE; R-PROMPT-ADOPT; 仅deep LAST CHECK反馈", "deep(last_check+candidate_exclusion)",
         f"candidate_exclusion checks B0={lc_kinds['B0']['candidate_exclusion']} B1={lc_kinds['B1']['candidate_exclusion']}；51724等强/中候选采纳失败",
         "可拒绝，但会被要求逐项说明；不存在强候选必须Tampered硬规则"),
        ("PERM-08", "模型提交local Tampered但引用非强候选（strong_candidate=false）", "yes(反馈非禁止)", "yes(反馈非禁止)", "R-LC-LC tampered_without_strong_candidate；V1文案明确非必要条件", "deep",
         f"local_closing B0={lc_kinds['B0']['local_closing']} B1={lc_kinds['B1']['local_closing']}",
         "允许；LAST CHECK要求逐项解释，拒绝仅因未达强档；模型仍可坚持或改判"),
        ("PERM-09", "模型提交local Tampered但overall!=Fake", "no(不一致被拒)", "no(不一致被拒)", "R-LAB-01 label conflict gate；独立于LAST CHECK", "deep",
         "label conflict gate合并反馈；最终系统失败中未见该原因单独导致",
         "控制器不替改标签；要求模型重写为一致，预算边界转extra final-only，再失败计系统失败"),
        ("PERM-10", "模型提交overall Fake但local Not tampered/Uncertain", "yes", "yes", "R-LAB-01仅约束local Tampered；允许总体Fake来自整图证据", "deep",
         "14.198存在成功样本(如Fake/Not tampered/Uncertain)；8例错误local Tampered反例另有统计",
         "允许；无需强制local Tampered"),
        ("PERM-11", "模型提交Uncertain（总体或局部）", "yes", "yes", "R-LC-CG/R-LC-LC等仅反馈补测/说明，不禁止最终Uncertain", "fast+deep",
         "fast abstain A0 2/A1 1；deep abstain B0 7/B1 11(valid136)",
         "允许；主动Uncertain与系统失败分开"),
        ("PERM-12", "模型在提交verdict后/LAST CHECK feedback后继续调用工具", "yes(depending permission)", "yes(depending permission)",
         "R-LC-PERM/R-ACT-01/R-FMT-04；normal允许retest，final仅重写", "deep",
         "review permission rounds allow retest/rewrite；PIM last_check calls B0 3/B1 4",
         "权限由review permission决定；无自动工具调用；模型决定"),
        ("PERM-13", "控制器强制模型调用某个专家", "no", "no", "无强制调用逻辑；LAST CHECK only feedback/permission", "fast+deep",
         "expert_calls均来自模型call；未发现controller自动call专家",
         "无强制；但LAST CHECK反馈/提示会建议补测，属于语义压力"),
        ("PERM-14", "控制器阻止/拒绝模型工具调用", "yes(final/refusal/duplicate/unavailable)", "yes(final/refusal/duplicate/unavailable)",
         "R-FMT-04/R-ACT-01/R-TOOL-UNAVAIL/R-TOOL-DUP", "fast+deep",
         f"protocol_violations=0 unavailable=0 duplicate=0；final-mode refused见review audit",
         "仅协议/权限/重复/不可用；无正常调查工具被硬禁（PIM/probe/trufor均注册）"),
        ("PERM-15", "控制器直接修改最终标签（Real/Fake/Uncertain或local）", "no", "no", "代码只从模型合法verdict取值；无合法verdict→Uncertain/no_parseable_conclusion(非静默替换合法标签)", "fast+deep",
         "560会话未发现合法Real/Fake被改为Uncertain；系统失败保留raw标签审计",
         "不修改合法模型标签；final_label来自model_candidate或no_parseable fallback"),
        ("PERM-16", "控制器修改report文本/工具状态", "no(§14.189后)", "no(§14.189后)", "R-REP-02 report_check verbatim；tool_status分离", "fast+deep",
         f"report_check: {dict(report_checks['A1'])} / {dict(report_checks['B1'])}；旧历史A0/B0 maybe prefix",
         "新轨迹无静默改写；旧兼容helper _normalize_measured_tool_status死代码"),
        ("PERM-17", "控制器修改证据token/候选/空间关系投递", "yes(EvidenceRectifier/Consistency/candidate build)", "yes(同左+V1文案)", "R-EVID-RECT/R-CAND-REGION/R-TOOL-DELIVERY", "fast+deep",
         "tokenizer/rectifier/consistency在建token时运行；V1调整candidate/reading文案",
         "可修改模型看到的结构化证据；不修改最终标签；需版本化/审计"),
        ("PERM-18", "模型调用未注册/未服务工具", "no(请求不计执行；收到notice)", "no", "R-TOOL-UNAVAIL", "fast+deep", "560会话0次", "拒绝并提示可用工具"),
        ("PERM-19", "模型重复调用同一整图工具", "no执行(跳过、不扣expert预算)", "no执行(同左)", "R-TOOL-DUP", "fast+deep", "0次(14.198)", "跳过并提示；计no_progress/repeat"),
        ("PERM-20", "模型访问离线缓存但未实际调用专家", "no", "no", "证据只从实际tool call返回；专家缓存只在调用时提供结果", "fast+deep",
         "14.198 offline PIM/Cache命中但未调用=模型不可见(pim_invocations offline_evidence_visible_to_model=False)", "禁止模型未见证据进入提示/校验"),
    ]
    rows = []
    for pid, action, v0, v1, rule, mode, obs, notes in perm:
        rows.append({"permission_id": pid, "action": action, "allowed_v0": v0, "allowed_v1": v1,
                     "governing_rules": rule, "mode": mode, "observed_runtime_14_198": obs,
                     "notes": notes, "affects_A1_B0": "见notes/共用"})
    perm = rows
    # validation pipeline matrix
    V = []
    def vrow(name, entry, order, fast, deep, lc_off, blocking, retest, explain_close, rewrite, dedup, turn, forced, home, notes):
        V.append({"check_name": name, "actual_entry": entry, "execution_order": order,
                  "fast_executed": fast, "deep_executed": deep, "last_check_off_executed": lc_off,
                  "blocking": blocking, "allows_retest": retest, "allows_direct_explain_close": explain_close,
                  "allows_rewrite": rewrite, "depends_on_evidence_state_dedup": dedup,
                  "consumes_model_turn": turn, "applies_forced_final_only": forced,
                  "recommended_final_home": home, "notes": notes})
    vrow("Parser格式诊断/规范", "Parser.diagnose_format + client.generate", "0 pre-verdict", "yes", "yes", "yes", "yes(格式不合法不采纳)",
         "no(格式轮可retry)", "no", "yes", "client per generate", "client retry不占controller turn", "no(final接受裸verdict; format仍验)",
         "objective/protocol always-on", "fast裸verdict 261/193次；missing_required_block为主因")
    vrow("确定性结构修复", "Parser.repair_structural_output", "0 pre-verdict", "yes", "yes", "yes", "no(修复)", "no", "n/a", "n/a", "no",
         "no", "yes", "objective/protocol always-on", "只补闭合，不改语义")
    vrow("单动作协议", "Parser.protocol_action + controller action.violation", "1 pre-tool", "yes", "yes", "yes", "yes(拒绝执行)", "no", "no", "yes", "per turn", "yes", "no",
         "objective/protocol always-on", "protocol_violations=0")
    vrow("final/仅重写轮拒绝call", "controller.run final_call_refusal/review_final_permission", "1 pre-tool", "yes", "yes", "yes", "yes(不执行)", "no", "no", "yes", "per turn", "yes", "no",
         "execution_limit", "final-mode bare verdict allowed，call拒绝")
    vrow("工具可用/重复/失败处理", "controller.run expert is None / measured_sources / exception", "2 tool dispatch", "yes", "yes", "yes", "no(不执行/失败token)", "n/a", "yes(可换工具/结案)", "yes", "per source", "yes", "no",
         "execution_limit", "560会话0 unavailable/duplicate/failure")
    vrow("Halting v3循环/预算", "HaltingPolicyV3.decide + loop guard", "3 after turn", "yes", "yes", "yes", "yes(loop stop)", "n/a", "yes", "n/a", "per session", "turn累计", "yes(forced conclusion)",
         "execution_limit", "invalid/repeated 0；B1 budget forced 3/1")
    vrow("fast Real复核（固定）", "controller.run fast_real_check", "4 post-verdict review", "yes", "no", "yes(fixed independent)", "yes(退回一次)", "yes(local call)", "yes(reaffirm Real)", "yes", "一次/会话", "yes", "no",
         "semantic_review(LAST CHECK off仍固定)", "A0 96次/A1 100次；A0 2 reaffirm;其余call")
    vrow("measurement_state（measured/unmeasured/failed/available）", "validation_pipeline.validate_measurement_state", "5 post-verdict always-on", "yes", "yes", "yes", "yes(defect)", "no(objective feedback rewrite)", "n/a", "yes", "per candidate scan", "yes(inline/extra)", "yes(客观失败重验)",
         "objective_validation always-on", "R-MEAS-01..08；未测负向声明/预算虚构未覆盖")
    vrow("primary_evidence存在/状态", "validation_pipeline.validate_primary_evidence", "6 post-verdict always-on", "yes", "yes", "yes", "yes", "no", "n/a", "yes", "per candidate", "yes", "yes",
         "objective_validation always-on", "B1 4会话8次unknown；schema写成evidence_name1导致source(E-id)误拒")
    vrow("EvidenceLedger数值/阈值/归属/方向", "utils/evidence_ledger.Ledger.findings", "7 post-verdict always-on", "yes", "yes", "yes", "yes(defect)/no(candidate)", "no", "n/a", "yes", "per candidate; exact dedupe", "yes", "yes",
         "objective_validation always-on", "threshold/inequality/pronoun bugs在17失败中多项")
    vrow("same_region_citation同区联合支持", "controller._same_region_citation_findings", "8 post-verdict always-on", "yes", "yes", "yes", "yes", "no", "n/a", "yes", "per candidate", "yes", "yes",
         "objective_validation always-on", "51724 B1误报；需排除字段名/否定PIM")
    vrow("structured region citation", "controller._structured_region_citation_findings", "9 post-verdict always-on", "yes(调用但fast无local通常空)", "yes", "yes", "yes", "no", "n/a", "yes", "per candidate/region", "yes", "yes",
         "objective_validation always-on", "0运行时命中")
    vrow("标签一致性（local Tampered=>overall Fake/非法标签/局部无测量）", "validation_pipeline.validate_label_consistency + controller label gate", "10 post-verdict (gate优先)", "部分(仅整体非法; local无)", "yes", "yes(状态/标签部分independent; label conflict独立)", "yes", "limited(由review权限)", "no(需一致)", "yes(模型自主)", "per candidate/evidence", "yes", "yes",
         "objective_validation always-on（label conflict独立）", "local Tampered+overall非Fake合并反馈优先")
    vrow("report缺失拒绝", "controller.run report_missing -> objective_failed", "11 finalization", "yes", "yes", "yes", "yes", "no", "no", "yes", "per candidate", "yes", "yes",
         "objective_validation always-on", "0缺失")
    vrow("LAST CHECK closing_consistency", "controller._closing_consistency_gap", "12 LAST CHECK", "no", "yes(last_check)", "no(关闭时不执行)", "yes(退回)", "yes(if untried callable)", "yes(带理由解释)", "yes", "yes(evidence_key)", "yes", "no(边界/extra不重跑)",
         "semantic_review LAST CHECK", "B0 20/B1 16")
    vrow("LAST CHECK local_closing", "controller._local_closing_gap", "13 LAST CHECK", "no", "yes(last_check)", "no", "yes(退回)", "strong分支可retest", "yes(其余rewrite)", "yes", "yes(issue key)", "yes", "no",
         "semantic_review LAST CHECK", "B0 14/B1 16；与measurement_state部分重叠(P-17)")
    vrow("LAST CHECK closing_gap", "controller._closing_gap", "14 post-verdict", "yes(preclose one-shot)", "yes(last_check)", "fast yes preclose; deep no if LC off", "yes(退回)", "yes", "yes(说明为何不测)", "yes", "deep issue key/fast one-shot", "yes", "no",
         "semantic_review LAST CHECK (fast策略例外)", "B0 7/B1 12；fast无LAST CHECK")
    vrow("LAST CHECK coverage_review", "utils/coverage.coverage_issues + controller", "15 LAST CHECK", "no", "yes(last_check)", "no(关闭时不做review; final coverage_check仍只审计)", "yes(退回)", "substantive codes可retest", "yes(部分)", "yes", "yes(coverage+field+tools)", "yes", "no",
         "semantic_review LAST CHECK", "B0 97/B1 96；coverage_issues兼客观/主观(P-17)")
    vrow("LAST CHECK candidate_exclusion", "controller._candidate_policy_gap/_candidate_exclusion_gap", "16 LAST CHECK", "no", "yes(last_check+candidate_exclusion)", "no", "yes(退回)", "yes(local callable)", "yes(逐项解释)", "yes", "yes(candidate_ids)", "yes", "no",
         "semantic_review LAST CHECK", "B0 82/B1 75")
    vrow("review permission/合并反馈", "controller._review_permission_decision", "17 review permission", "no", "yes", "no", "yes(退回)", "协议决定是否允许retest", "final note要求重写", "yes", "每轮合并entries", "yes", "no",
         "execution_limit/LAST CHECK", "合并LAST CHECK+objective+certainty；写permission audit")
    vrow("label conflict优先gate", "controller.run validation_conflict_now", "10b post-verdict priority", "no", "yes", "yes(label conflict independent of LC)", "yes(重写)", "no", "no(需一致)", "yes", "每次verdict重新判", "yes", "yes(边界extra)",
         "objective_validation/label consistency", "合并其他review+certainty为一份final feedback；不静默改标签")
    vrow("certainty字段检查（deep）", "utils/certainty.certainty_issues + controller", "18 post-verdict", "no", "yes", "yes(独立于LC)", "反馈一次但不阻止最终accepted!(6例failed却accepted)", "no", "no", "yes", "certainty_check_sent一次", "yes(一次)", "no(extra?未重验)",
         "objective_validation（建议改为硬校验或明确warnings）", "B0 3/B1 3 failed且accepted；与Uncertain契约不符，P1/P0候选")
    vrow("inline证据/客观纠正", "controller._request_conclusion(correction)", "19 post-verdict correction", "yes", "yes", "yes(独立于LC)", "yes(纠正失败→失败)", "no(calls不执行)", "no", "yes", "一次/候选", "yes(+1 turn)", "deep边界转extra；fast边界直接失败",
         "finalization", "纠正输出必须通过Protocol+legal+report+objective；原候选不静默通过")
    vrow("forced conclusion/emergency fallback", "controller._request_conclusion / fallback", "20 closing fallback", "yes", "yes", "yes", "yes(无合法verdict→Uncertain/no_parseable)", "no", "n/a", "yes", "一次/session", "yes(+1)", "yes(deep extra可后续)",
         "finalization", "fallback也走objective评估；不改合法标签")
    vrow("extra final-only", "controller.run verdict_validation_extra_turn_count", "21 post-budget correction", "no", "yes(deep local boundary)", "yes(特殊路径,独立LC)", "yes(失败→system failure)", "no", "no", "yes", "一次/session", "yes(+1)", "本路径本身即forced/final-only",
         "finalization", "B1 3次全部失败(0879/dafe/c5f20)")
    vrow("ValidationCandidateManager最终采纳", "validation_pipeline.ValidationCandidateManager + controller adoption", "22 finalization", "yes", "yes", "yes", "yes(无passing candidate→failure)", "n/a", "n/a", "n/a", "per candidate chain", "no", "yes",
         "objective_validation/finalization", "只adopt通过全部条件候选；原候选/纠正失败保留审计")
    vrow("report verbatim/report_check", "controller.run report_check", "23 finalization/report", "yes", "yes", "yes", "no(除missing外)", "no", "n/a", "n/a", "per candidate", "no", "n/a",
         "objective_validation/report protection", "新轨迹无前缀/无fallback；旧历史A0/B0前缀仅只读")
    vrow("独立synthesis及冻结保护", "controller._run_independent_synthesis / synthesis_report.prepare_independent_synthesis", "24 post-verdict synthesis", "no", "yes(deep)", "yes(post-verdict independent)", "no(失败不撤销最终裁决; 记录synthesis_check)", "no", "n/a", "n/a", "一次/会话", "yes(独立生成,不计controller turn?)", "no(不重跑objective)",
         "synthesis/report generation (audit-only effect on labels)", "B1 8 skipped全因invalid verdict；不改变标签；字段冻结/digest保存")
    vrow("事后investigation/abstention/spatial审计", "build_session_investigation_audit", "25 post-session audit", "yes", "yes", "yes", "no(只读,异常try/except)", "n/a", "n/a", "n/a", "per session", "no", "n/a",
         "audit_only", "不回写prompt/decision；输出investigation_state等")
    vrow("final_status/dual metrics投影", "final_status.derive_final_status / utils.eval_metrics", "26 post-verdict/offline", "yes", "yes", "yes", "no(只读投影)", "n/a", "n/a", "n/a", "per session", "no", "n/a",
         "audit_only", "raw/valid分口径；fast local占位需修正文档口径")
    return perm, rows, V


if __name__ == "__main__":
    st, lc_kinds, ev_kinds, format_codes, format_tags, st_first, report_checks, first_fail_codes = runtime_stats()
    rules = build_rules(st, lc_kinds, ev_kinds, format_codes, format_tags, report_checks)
    # line lookup + sanity
    missing = []
    for r in rules:
        l1 = line_of(ROOT, r["file"], r.get("needle"), r.get("function"))
        l0 = line_of(BASE, r["file"], r.get("needle"), r.get("function")) if r.get("v0") else None
        r["line_v1"] = l1
        r["line_v0"] = l0
        if r.get("v1") and l1 is None:
            missing.append((r["rule_id"], r["file"], r.get("function")))
    if missing:
        print("WARN missing line_v1:", missing)
    fields = ["rule_id", "historical_issue_id", "rule_name", "file", "function", "line", "line_v1", "line_v0",
              "version", "mode", "trigger_condition", "data_source", "feature_flag", "execution_stage",
              "feedback_text", "allowed_actions", "blocking", "retry_limit", "dedup_scope", "budget_effect",
              "label_effect", "actual_runtime_usage", "recommendation", "rule_type", "bucket",
              "v0_present", "v1_present", "changed_in_14197", "affects_A1_B0"]
    rows = []
    for r in rules:
        rr = dict(r)
        rr["line"] = rr.get("line_v1")
        rr["v0_present"] = bool(r.get("v0"))
        rr["v1_present"] = bool(r.get("v1"))
        rows.append(rr)
    A.write_csv(A.AUDIT / "controller_rule_inventory.csv", rows, fields)
    A.write_json(A.AUDIT / "analysis/rule_inventory_summary.json", {
        "schema": "controller_rule_inventory/1", "total_rows": len(rows),
        "effective_rows": sum(1 for r in rows if r["bucket"] != "legacy"),
        "legacy_rows": sum(1 for r in rows if r["bucket"] == "legacy"),
        "by_rule_type": dict(Counter(r["rule_type"] for r in rows)),
        "by_bucket": dict(Counter(r["bucket"] for r in rows)),
        "by_bucket_effective": dict(Counter(r["bucket"] for r in rows if r["bucket"] != "legacy")),
        "note": "bucket=objective_validation includes A结构协议/B客观事实/C标签一致性; semantic_review=D(LAST CHECK+prompt semantic guidance); execution_limit=E; audit_only=F; legacy=G"})
    perm, vrows, vmat = build_matrices(st, lc_kinds, report_checks)
    A.write_csv(A.AUDIT / "controller_permission_matrix.csv", perm)
    A.write_csv(A.AUDIT / "validation_pipeline_matrix.csv", vmat)
    A.write_json(A.AUDIT / "analysis/runtime_usage_summary.json", {
        "schema": "runtime_usage_14198/1",
        "stats": {arm: dict(st[arm]) for arm in A.ARMS},
        "last_check_kinds": {arm: dict(lc_kinds[arm]) for arm in A.ARMS},
        "evidence_check_kinds": {arm: dict(ev_kinds[arm]) for arm in A.ARMS},
        "format_error_codes": {arm: dict(format_codes[arm]) for arm in A.ARMS},
        "format_tags": {arm: dict(format_tags[arm]) for arm in A.ARMS},
        "first_tools": {arm: dict(st_first[arm]) for arm in A.ARMS},
        "report_check": {arm: {str(k): v for k, v in report_checks[arm].items()} for arm in A.ARMS},
        "objective_issue_codes_by_arm": {arm: dict(first_fail_codes[arm]) for arm in A.ARMS},
    })
    print("rules", len(rows), "effective", sum(1 for r in rows if r["bucket"] != "legacy"),
          "buckets", dict(Counter(r["bucket"] for r in rows)), "legacy", sum(1 for r in rows if r["bucket"] == "legacy"))
