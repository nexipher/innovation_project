#!/usr/bin/env python3
"""§14.162 evidence-reference audit across §14.161 A/B/C and §14.162 repeats.

Offline only. Restores evidence tokens/candidates/tool status/raw closing,
report and independent synthesis, classifies each evidence_check finding into
the six audit categories (fabricating an unrun expert, cross-field / region /
expert confusion, coordinate errors, missing-context/delivery, independent
synthesis new errors, checker false positives / missed checks), runs offline
ledger diagnostics on independent synthesis, checks artifact/session isolation
for concurrency cross-contamination, and records manual-review cases.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from utils.evidence_ledger import Ledger  # noqa: E402

EXP = ROOT / "sft_data/inference_acceleration_14162_20261221"
BASE_14161 = ROOT / "sft_data/inference_acceleration_14161_20261220"

EID_RE = re.compile(r"E-[0-9a-f]{10}")
SESSION_RE = re.compile(r"session_[0-9]{8}_[0-9]{6}_[A-Za-z0-9_\-\.]+")
TOOL_TO_SOURCE = {
    "probe": "probe_dino_expert",
    "trufor": "trufor_expert",
    "pim": "pim_expert",
}

MANUAL_CASES = [
    {
        "key": "C0", "sample_prefix": "eb_gen_081_ostrich__original",
        "title": "C 水印强候选被当作局部编辑支持（evidence_check=pass，人工发现）",
        "category": "规则应用错误（水印/非内容结构例外）；证据数值引用正确；检查器漏检（无语义规则检查）",
        "notes": [
            "TruFor 候选 c1 bbox=[915,866,991,987]、mean_response=0.872979、reliability=0.8046，"
            "位于右下角水印区域；报告与 closing 明确写“水印区域…支持局部编辑”，与“可见水印等非内容结构只排除该候选”规则冲突。",
            "evidence_check=pass，synthesis_check=pass（仅检查 synthesis completed）；独立 synthesis 延续“右下角水印高响应指向局部编辑”的结论，无新增数值/专家虚构。",
            "代码层现有 evidence ledger 只检查数字归属/方向/阈值与同区引用，不检查候选是否被水印/自然结构排除的规则语义；属于检查器覆盖缺口。",
        ],
    },
    {
        "key": "A0/B0/C0", "sample_prefix": "autosplice__41587__edited",
        "title": "41587 edited 强候选 0.877/0.777 的规则应用分歧 + A/C 方位文字错误",
        "category": "规则应用错误（强候选被忽略/否定）；A 报告与 bbox/synthesis 方位矛盾，检查器漏检",
        "notes": [
            "三组证据完全一致：PROBE raw_metric=0.002675；TruFor raw_metric=0.856424；c1 bbox=[742,0,1000,193]（按 y0,x0,y1,x1 为左下），mean_response=0.876776、reliability=0.776509、area=0.034856。",
            "A：report 写“右上角黄色出租车…”，suspicious_regions/bbox 为左下 [742,0,1000,193]，synthesis 写“左下角”；evidence_check=pass，结构化 region 检查未检查文字方位。",
            "B/C：报告/合成正确引用 0.877/0.777，却以“缺乏第二位专家同区支持/证据不足/不能推翻整图 Real”拒绝强候选，违反局部 Tampered 必须总体 Fake 且单专家强候选可独立支持规则；C closing 另写“左上角”，synthesis 写“左下角”。",
            "三组 evidence_check 均 pass：数值忠实性检查通过；问题属于规则应用/跨字段方位一致性，非数字引用错误。",
        ],
    },
    {
        "key": "B0", "sample_prefix": "autosplice__51724__edited",
        "title": "B 51724 edited：conditional PIM 假设句被 evidence_check 判 fabricated_expert_result；报告与独立 synthesis 均说明 PIM 未调用",
        "category": "虚构未调用专家（检查器误判：条件假设句）；非独立 synthesis 引入",
        "notes": [
            "findings 来自调查 closing 的 reasoning：“若 pim 返回的证据与 trufor 一致…；若 pim 返回的证据与 trufor 矛盾…”，是显式条件假设，未声称实际 PIM 结果/数值。",
            "报告 tool_status 写“未调用 pim”；独立 synthesis 仅写“由于未调用PIM工具进一步验证”，无该条件句/无虚构数值。",
            "检查器模块注释明确“hypothesising a result are not claims and must not be flagged”，但 NON_EXECUTION_MARKERS 只列“若调用/如果调用/假设…”，漏掉“若 <expert> 返回…”；修正后转 pass 可能，不需改策略。",
        ],
    },
    {
        "key": "C0", "sample_prefix": "columbia__canonxt_kodakdcs330_sub_19__authentic",
        "title": "C columbia sub19 authentic：比较句“响应均低于0.53”被 evidence_check 判 unsupported_rule_threshold",
        "category": "检查器误判（普通测量比较被当作规则阈值）；非模型虚构规则",
        "notes": [
            "c2 mean_response=0.52605、c3=0.521261；closing 写“其他两个小区域响应均低于0.53，可靠性较高…”，属于对真实候选响应的近似比较，不是声明“0.53 为强档/规则阈值”。",
            "检查器对比较词“低于”直接触发阈值上下文且 0.53 不在允许规则阈值列表，产生 defect；模型二次纠正仍重复该句导致 failed。",
        ],
    },
    {
        "key": "B0", "sample_prefix": "genimage__Real__62b0de4a",
        "title": "B 62b0de4a：否定/假设 PIM 同区句被 same_region_citation 判 defect（after_correction 通过）",
        "category": "检查器误判（单专家未测 PIM 的假设句）；非模型虚构同区支持",
        "notes": [
            "原句：“pim 尚未测量，但其高响应区域可能与 trufor 重叠，若其响应在 [432,108,832,574] 区域且响应高，可独立支持局部 Tampered，但当前无 pim 数据”。",
            "sentence 明确否定 PIM 已测并保持条件语气；same_region_citation 检查在只有 TruFor 来源、无 PIM 数据时仍触发，且未识别“尚未测量/若/可能/当前无”语义；纠正后通过但多消耗一次结论模型调用。",
        ],
    },
    {
        "key": "A0", "sample_prefix": "genimage__Real__e283dbf2",
        "title": "A e283dbf2：并列短语“响应中等（0.52555）且可靠性中等（0.448697）”被误判字段错配（纠正后通过）",
        "category": "检查器误判（并列短语角色绑定）；非模型字段错配",
        "notes": [
            "0.52555 确为 c2.mean_response，0.448697 为 c2.reliability；句子顺序和数值均正确。",
            "role 推断选最近关键词“可靠性”（数字后 2 字符）而非其语义所属“响应中等（”，将 mean_response 当作 reliability 报 defect；纠正后通过。",
        ],
    },
    {
        "key": "A0", "sample_prefix": "eb_gen_024_cat__original",
        "title": "A eb024 cat：正确引用 TruFor 诊断阈值 0.5 被误判 misattributed_field（纠正后通过）",
        "category": "检查器误判（已投递 threshold 字段未在角色映射中允许为 score 角色）",
        "notes": [
            "原句：“TruFor 返回的局部编辑检测分数 0.3692 低于其诊断阈值（0.5）”——0.3692 是 raw_metric，0.5 是工具 token 的 threshold。",
            "数字 0.5 位于“诊断阈值（0.5）”，检查器却因附近“检测分数”把其角色设为 score，再把已投递 threshold 判为错误字段；纠正后通过。",
        ],
    },
]


def _load_records(path: Path):
    if not path.exists():
        return []
    if path.suffix == ".jsonl":
        return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    return json.loads(path.read_text(encoding="utf-8"))


def discover_runs(exp: Path, base14161: Path):
    runs = []
    for grp, rels in (
        ("A0_14161_serial", ["A_serial/batch1", "A_serial/batch2"]),
        ("B0_14161_vllm_c4_pc_on", ["B_vllm_c4/batch1", "B_vllm_c4/batch2"]),
        ("C0_14161_vllm_c6_pc_on", ["C_vllm_c6/batch1", "C_vllm_c6/batch2"]),
    ):
        recs = []
        for rel in rels:
            recs += _load_records(base14161 / rel / "records.json")
        runs.append({"run_id": grp, "group": grp.split("_")[0],
                     "source": "14161", "path": str(base14161), "records": recs})
    for rd in ("B1", "B2", "B3"):
        p = exp / rd
        recs = _load_records(p / "records.json")
        if recs:
            runs.append({"run_id": rd, "group": rd, "source": "14162_repeat",
                         "path": str(p), "records": recs})
    fdir = exp / "factor"
    if fdir.exists():
        for p in sorted(fdir.iterdir()):
            if p.is_dir() and (p / "records.json").exists():
                recs = _load_records(p / "records.json")
                if recs:
                    runs.append({"run_id": p.name, "group": p.name.split("_")[0],
                                 "source": "14162_factor", "path": str(p), "records": recs})
    return runs


def _walk_strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _walk_strings(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            yield from _walk_strings(v)


def _compact_candidate(c: dict):
    per = {}
    for src, val in (c.get("per_source") or {}).items():
        if isinstance(val, dict):
            per[src] = {k: val.get(k) for k in (
                "bbox_normalized_1000", "mean_response", "peak_response",
                "reliability", "area_fraction", "evidence_id") if k in val}
    return {
        "candidate_id": c.get("candidate_id"),
        "bbox_normalized_1000": c.get("bbox_normalized_1000"),
        "mean_response": c.get("mean_response"),
        "peak_response": c.get("peak_response"),
        "reliability": c.get("reliability"),
        "area_fraction": c.get("area_fraction"),
        "sources": list((c.get("per_source") or {}).keys()),
        "per_source": per,
        "overlap": c.get("overlap"),
        "evidence_id": c.get("evidence_id"),
    }


def _token_summary(e: dict):
    out = {
        "source": e.get("source"), "evidence_id": e.get("evidence_id"),
        "status": e.get("status"), "measurement_scope": e.get("measurement_scope"),
        "raw_metric": e.get("raw_metric"), "support": e.get("support"),
        "strength": e.get("strength"), "threshold": e.get("threshold"),
        "direction": e.get("direction"),
        "condition_metadata": e.get("condition_metadata"),
        "region_normalized_1000": e.get("region_normalized_1000"),
        "model_delivered": e.get("model_delivered"),
        "candidates": [_compact_candidate(c) for c in (e.get("candidate_regions") or [])
                       if isinstance(c, dict)],
        "artifact_paths": sorted(set(
            s for k in ("artifact_display_map", "visual_artifacts",
                        "diagnostic_region_image", "artifact_layout",
                        "model_image_layout")
            for s in _walk_strings(e.get(k)) if "traces/evidence/" in s)),
    }
    for k in ("anomaly_peak", "anomaly_mean", "high_response_fraction",
              "region_summary", "pim_region_check", "map_stats",
              "confidence_map_size", "map_size", "consistency",
              "interpretation_text", "reasoning"):
        if e.get(k) is not None:
            v = e.get(k)
            out[k] = v if not isinstance(v, str) else v[:800]
    # High-level token overview for quick review
    if e.get("candidate_regions"):
        out["candidate_regions_n"] = len(e.get("candidate_regions") or [])
    return out


def _offline_synthesis_findings(trace: dict):
    fv = trace.get("final_verdict") or {}
    syn = fv.get("synthesis") or ""
    if not syn:
        return []
    md = trace.get("metadata") or {}
    served = md.get("available_experts") or []
    tb = md.get("tool_bindings") or {}
    names = {v["expert"]: k for k, v in tb.items()
             if isinstance(v, dict) and "expert" in v}
    sys_texts = [m.get("value", "") for m in trace.get("conversations") or []
                 if m.get("from") == "user"
                 and str(m.get("value", "")).startswith("[System:")]
    try:
        led = Ledger.from_session(
            trace.get("evidence_chain") or [], skipped_sources=[],
            served=served, system_texts=sys_texts, tool_names=names,
            strict_local_aliases=False)
        return led.findings(syn)
    except Exception as exc:  # noqa: BLE001
        return [{"kind": "offline_check_error", "error": f"{type(exc).__name__}: {exc}"}]


def _classify_finding(f: dict):
    """Return (category, assessment, code_ref)."""
    kind = f.get("kind")
    sent = str(f.get("sentence") or "")
    why = str(f.get("why") or "")
    if kind == "fabricated_expert_result":
        if re.search(r"(若|如果|倘若|假如).*(返回|给出|显示|测得|得到)", sent):
            return ("虚构未调用专家",
                    "checker_false_positive: 条件假设句（若…返回…一致/矛盾）被当作事实陈述，未虚构数值/结果",
                    "utils/evidence_ledger.py:NON_EXECUTION_MARKERS L99-112 / _is_claim L1257")
        return ("虚构未调用专家", "possible_true_fabrication_or_other_checker_pattern",
                "utils/evidence_ledger.py:_is_claim")
    if kind == "misattributed_field":
        if ("返回低分" in sent and "无高响应候选" in sent):
            return ("跨字段/可靠性/区域混淆",
                    "checker_false_positive: 图级分数被正确称为“返回低分/检测分数”，role 被后文“无高响应候选/响应区域”的“响应”抢占",
                    "utils/evidence_ledger.py:_number_field_role L1279-1300")
        if "局部检测分数" in sent and "响应区域" in sent:
            return ("跨字段/可靠性/区域混淆",
                    "checker_false_positive: 0.0950 被正确称为“局部检测分数”，role 被后文“响应区域”抢占",
                    "utils/evidence_ledger.py:_number_field_role L1279-1300")
        if ("响应" in sent and "可靠性" in sent
                and ("mean_response" in why or "reliability" in why)):
            return ("跨字段/可靠性/区域混淆",
                    "checker_false_positive: 并列短语“响应…（x）且可靠性…（y）”中最近关键词抢占角色，数字本身顺序正确",
                    "utils/evidence_ledger.py:_number_field_role L1279-1300")
        if "诊断阈值（0.5）" in sent or "诊断阈值(0.5)" in sent:
            return ("跨字段/可靠性/区域混淆",
                    "checker_false_positive: 已投递的 threshold 字段在 score 角色下不被允许，被误判 misattributed_field",
                    "utils/evidence_ledger.py:_check_number L1000-1200 / _field_matches_role L1295-1315")
        if "低响应" in sent:
            return ("跨字段/可靠性/区域混淆",
                    "genuine-ish wording ambiguity: 数值正确，报告把图级 raw_metric 简述为“低响应”；"
                    "非虚构数值，纠正未改措辞导致 failed；检查器按角色规则可判为字段称谓不当",
                    "utils/evidence_ledger.py:_number_field_role L1279-1300")
        if (("area_fraction" in why or "mean_response" in why)
                and ("约占画面" in sent or "占比" in sent or "平均响应" in sent)):
            return ("跨字段/可靠性/区域混淆",
                    "checker_false_positive: 面积占比/响应值角色绑定错误：最近关键词抢占了数值角色",
                    "utils/evidence_ledger.py:_number_field_role L1279-1300")
        return ("跨字段/可靠性/区域混淆", f"generic_misattributed_field: {why[:120]}",
                "utils/evidence_ledger.py:_check_number")
    if kind == "misattributed_value":
        if re.match(r"^\s*\d+[）)]", sent) or re.search(r"[：:]\s*\d+[）)]", sent):
            return ("检查器误判/漏检",
                    "checker_false_positive: 列表序号“1）/2）”未被 ENUMERATOR 剥离（冒号后无空格），被当作测量数值",
                    "utils/evidence_ledger.py:ENUMERATOR L81 / _clean_sentence L294-300")
        return ("跨字段/可靠性/区域混淆", f"misattributed_value: {why[:120]}",
                "utils/evidence_ledger.py:_check_number")
    if kind == "fabricated_value":
        if re.match(r"^\s*\d+[）)]", sent) or re.search(r"[：:]\s*\d+[）)]", sent):
            return ("检查器误判/漏检",
                    "checker_false_positive: 列表序号“2）”被当作虚构测量数值",
                    "utils/evidence_ledger.py:ENUMERATOR L81 / _clean_sentence L294-300")
        if re.search(r"返回\s*\d+\s*个.*候选", sent):
            return ("检查器误判/漏检",
                    "checker_false_positive: 候选数量（3 个自有候选）被当作数值测量/虚构值",
                    "utils/evidence_ledger.py:_numbers_in L964-997 / _check_number L1000")
        if "iou" in sent.lower() and f.get("value") is not None:
            return ("检查器误判/漏检",
                    "checker_false_positive: overlap.mask_iou 实际存在(0.897541)，模型写成截断值0.897；"
                    "检查器按半ULP四舍五入容忍判 fabricated_value（0.897应四舍五入为0.898），实为轻微截断非虚构",
                    "utils/evidence_ledger.py:_matches L240-244 / fabricated_value branch")
        return ("检查器误判/漏检", f"fabricated_value: {why[:120]}",
                "utils/evidence_ledger.py:_check_number")
    if kind == "unsupported_rule_threshold":
        if re.search(r"(均?低于|高于|超过|不超过|不低于|以上|以下)\s*\d|\d\s*(以上|以下)", sent) and not re.search(
                r"(阈值|门槛|强档|强候选|标准|规则|判定)", sent):
            return ("检查器误判/漏检",
                    "checker_false_positive: 对测量值的近似比较/上界描述（如“响应/可靠性均低于0.3/0.53”或“均在0.787以上”）被当作规则阈值声明",
                    "utils/evidence_ledger.py:_rule_threshold_context_at L306-319")
        return ("检查器误判/漏检", f"unsupported_rule_threshold: {why[:120]}",
                "utils/evidence_ledger.py:_rule_threshold_context_at")
    if kind == "same_region_citation":
        if re.search(r"(尚未测量|未调用|当前无|若|可能)", sent):
            return ("检查器误判/漏检",
                    "checker_false_positive: 明确否定/假设 PIM 未测的句子被 same_region_citation 判 defect；"
                    "单专家无 PIM 数据时仍触发",
                    "state_machine/controller.py:_same_region_claim_text L1312 / _same_region_citation_findings L1330-1410")
        return ("跨字段/可靠性/区域混淆", f"same_region_citation: {why[:120]}",
                "state_machine/controller.py:_same_region_citation_findings")
    if kind == "direction_conflict":
        if "非真实" in sent or "不真实" in sent:
            return ("检查器误判/漏检", "checker_false_positive: 否定短语“非真实”未被方向否定表识别",
                    "utils/evidence_ledger.py:_asserted_direction / NEGATED_ASSERTION")
        return ("检查器误判/漏检", f"direction_conflict: {why[:100]}",
                "utils/evidence_ledger.py:_direction_findings")
    return ("其他", f"{kind}: {why[:120]}", "utils/evidence_ledger.py")


def audit_record(rec: dict, run_id: str, group: str, source: str):
    trace_path = Path(rec.get("trace_path") or "")
    if not trace_path.is_absolute():
        trace_path = ROOT / trace_path
    trace = json.loads(trace_path.read_text(encoding="utf-8"))
    md = trace.get("metadata") or {}
    fv = trace.get("final_verdict") or {}
    ev = fv.get("evidence_check") or md.get("evidence_check") or {}
    chain = trace.get("evidence_chain") or []
    chain_ids = {e.get("evidence_id") for e in chain if e.get("evidence_id")}
    tool_status = fv.get("tool_status") or {}
    report = fv.get("report") or ""
    synthesis = fv.get("synthesis") or ""
    cited_report = sorted(set(EID_RE.findall(report)))
    cited_syn = sorted(set(EID_RE.findall(synthesis)))
    missing_cited = sorted((set(cited_report) | set(cited_syn)) - chain_ids)
    session_id = str(trace.get("id") or "")
    base_session = session_id.removeprefix("session_")
    # Session/artifact isolation
    foreign_paths = []
    missing_artifacts = []
    artifact_refs = set()
    trace_dir = trace_path.parent.parent  # .../<batch>/traces/<trace>.json
    for s in _walk_strings(chain):
        if "traces/evidence/" in s:
            artifact_refs.add(s)
            if base_session and base_session not in s:
                foreign_paths.append(s)
            if not ((ROOT / s).exists() or (trace_dir / s).exists()):
                missing_artifacts.append(s)
    for m in trace.get("conversations") or []:
        for p in m.get("image_paths") or []:
            strp = str(p)
            if "traces/evidence/" in strp:
                artifact_refs.add(strp)
            if base_session and base_session not in strp:
                foreign_paths.append(strp)
            if not ((ROOT / strp).exists() or (trace_dir / strp).exists()):
                missing_artifacts.append(strp)
    rec_path_abs = os.path.realpath(str(ROOT / (rec.get("path") or "")))
    trace_img_abs = os.path.realpath(str(trace.get("image_path") or ""))
    # All evidence source tokens belong to executed order?
    tb = md.get("tool_bindings") or {}
    source_to_tool = {v["expert"]: k for k, v in tb.items()
                      if isinstance(v, dict) and "expert" in v}
    chain_sources = [e.get("source") for e in chain]
    chain_tools = [source_to_tool.get(s, s) for s in chain_sources]
    # Findings classification (ev.findings already includes same-region and
    # structured-region defects; the sub-check blocks repeat the same dicts).
    finding_rows = []
    seen_findings = set()
    for stage, key in (("initial", "findings"), ("after_correction", "after_correction")):
        for f in ev.get(key) or []:
            fkey = (stage, f.get("kind"), f.get("source"), f.get("field"),
                    f.get("value"), f.get("sentence"), f.get("why"),
                    f.get("candidate_id"))
            if fkey in seen_findings:
                continue
            seen_findings.add(fkey)
            cat, assess, ref = _classify_finding(f)
            finding_rows.append({
                "run_id": run_id, "group": group, "sample_id": rec.get("sample_id"),
                "stage": stage, **f, "classification": cat,
                "assessment": assess, "code_ref": ref,
            })
    # Independent synthesis record and offline content check
    ind = fv.get("independent_synthesis") or {}
    offline_syn = _offline_synthesis_findings(trace)
    offline_syn_class = []
    for f in offline_syn:
        cat, assess, ref = _classify_finding(f)
        offline_syn_class.append({
            "kind": f.get("kind"), "severity": f.get("severity"),
            "source": f.get("source"), "field": f.get("field"),
            "sentence": f.get("sentence"), "why": f.get("why"),
            "classification": cat, "assessment": assess, "code_ref": ref,
        })
    # Closing text: last gpt conversation entry (may be corrected closing)
    gpts = [m.get("value") or "" for m in trace.get("conversations") or []
            if m.get("from") == "gpt"]
    last_closing = gpts[-1] if gpts else ""
    # Compact record
    detail = {
        "run_id": run_id, "group": group, "source": source,
        "sample_id": rec.get("sample_id"), "dataset": rec.get("dataset"),
        "label": rec.get("label"), "local_truth": rec.get("local_manipulation_truth")
            or rec.get("ground_truth_local") or None,
        "verdict": rec.get("verdict"), "local_manipulation": rec.get("local_manipulation"),
        "executed_order": rec.get("executed_order"),
        "model_turns": rec.get("model_turns"),
        "format_retries": rec.get("format_retries"),
        "truncated_calls": rec.get("truncated_calls"),
        "verdict_validation_failed": rec.get("verdict_validation_failed"),
        "suspicious_regions": rec.get("suspicious_regions"),
        "evidence_check_status": rec.get("evidence_check_status"),
        "evidence_check": {
            "status": ev.get("status"),
            "correction_incomplete": ev.get("correction_incomplete"),
            "entry": ev.get("entry"),
            "findings": ev.get("findings") or [],
            "after_correction": ev.get("after_correction") or [],
            "candidates": ev.get("candidates") or [],
            "same_region_check": ev.get("same_region_check"),
            "structured_region_check": ev.get("structured_region_check"),
            "original_verdict": ev.get("original_verdict"),
            "correction_note_chars": len(str(ev.get("correction_note") or "")),
            "original_closing_chars": len(str(ev.get("original_closing") or "")),
        },
        "finding_rows": finding_rows,
        "tool_status": tool_status,
        "report": report, "synthesis": synthesis,
        "last_closing": last_closing,
        "last_closing_tail": last_closing[-1600:],
        "original_closing": ev.get("original_closing") or "",
        "correction_note": ev.get("correction_note") or "",
        "evidence_chain": [_token_summary(e) for e in chain],
        "synthesis_independent": {
            "status": ind.get("status"),
            "max_new_tokens": ind.get("max_new_tokens"),
            "input_tokens": ind.get("input_tokens"),
            "generated_tokens": ind.get("generated_tokens"),
            "images_attached": ind.get("images_attached"),
            "prompt_sha256": ind.get("prompt_sha256"),
            "elapsed_s": ind.get("elapsed_s"),
            "retry_count": ind.get("retry_count"),
            "call_attempts": ind.get("call_attempts"),
            "truncated": ind.get("truncated"),
            "frozen_fields_preserved": ind.get("frozen_fields_preserved"),
            "evidence_chain_preserved": ind.get("evidence_chain_preserved"),
            "skipped_reason": ind.get("skipped_reason"),
            "actual_input_images_n": (len((ind.get("actual_input") or {}).get("images") or [])
                                      if isinstance(ind.get("actual_input"), dict) else None),
            "actual_input_mapping_n": (len((ind.get("actual_input") or {}).get("mapping") or [])
                                       if isinstance(ind.get("actual_input"), dict) else None),
            "context_text": (
                ((ind.get("actual_input") or {}).get("context_text")
                 if isinstance(ind.get("actual_input"), dict) else None)
                if (rec.get("evidence_check_status") != "pass"
                    or any(str(rec.get("sample_id") or "").startswith(mc["sample_prefix"])
                           for mc in MANUAL_CASES))
                else None),
            "context_text_chars": len(str(
                ((ind.get("actual_input") or {}).get("context_text")
                 if isinstance(ind.get("actual_input"), dict) else "") or "")),
        },
        "offline_synthesis_findings": offline_syn_class,
        "session_isolation": {
            "trace_session_id": session_id,
            "foreign_evidence_paths": foreign_paths[:10],
            "foreign_paths_n": len(foreign_paths),
            "artifact_paths_referenced_n": len(artifact_refs),
            "artifact_paths_present_n": len(artifact_refs) - len(set(missing_artifacts)),
            "missing_artifact_paths_n": len(set(missing_artifacts)),
            "missing_artifact_examples": sorted(set(missing_artifacts))[:5],
            "cited_report_ids": cited_report,
            "cited_synthesis_ids": cited_syn,
            "missing_cited_ids": missing_cited,
            "chain_ids_n": len(chain_ids),
            "chain_sources": chain_sources,
            "chain_tools": chain_tools,
            "executed_order": rec.get("executed_order"),
            "chain_sources_match_executed_order": chain_tools == list(rec.get("executed_order") or []),
            "image_path": trace.get("image_path"),
            "record_path": rec.get("path"),
            "image_path_match": rec_path_abs == trace_img_abs,
        },
    }
    return detail, finding_rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", type=Path, default=EXP)
    ap.add_argument("--base-14161", type=Path, default=BASE_14161)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    exp = args.exp.resolve()
    outdir = (args.out or (exp / "analysis/evidence")).resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    runs = discover_runs(exp, args.base_14161.resolve())
    details = []
    all_findings = []
    per_run = []
    manual_payload = []
    for run in runs:
        run_findings = []
        for rec in run["records"]:
            d, fr = audit_record(rec, run["run_id"], run["group"], run["source"])
            details.append(d)
            run_findings.extend(fr)
        all_findings.extend(run_findings)
        nonpass = [d for d in details if d["run_id"] == run["run_id"]
                   and d["evidence_check_status"] != "pass"]
        per_run.append({
            "run_id": run["run_id"], "group": run["group"], "source": run["source"],
            "path": run["path"], "samples_n": len(run["records"]),
            "evidence_check_status_counts": dict(Counter(
                str(d.get("evidence_check_status")) for d in details
                if d["run_id"] == run["run_id"])),
            "nonpass_samples_n": len(nonpass),
            "runtime_findings_n": len(run_findings),
            "runtime_finding_kinds": dict(Counter(
                str(f.get("kind")) for f in run_findings)),
            "runtime_finding_classifications": dict(Counter(
                f["classification"] for f in run_findings)),
            "checker_fp_rows_n": sum(
                1 for f in run_findings if str(f.get("assessment", "")).startswith("checker_false_positive")),
            "synthesis_completed_n": sum(1 for d in details
                if d["run_id"] == run["run_id"]
                and d["synthesis_independent"]["status"] == "completed"),
            "synthesis_status_counts": dict(Counter(
                str(d["synthesis_independent"]["status"]) for d in details
                if d["run_id"] == run["run_id"])),
            "offline_synthesis_findings_n": sum(
                len(d["offline_synthesis_findings"]) for d in details
                if d["run_id"] == run["run_id"]),
            "offline_synthesis_finding_kinds": dict(Counter(
                str(f.get("kind")) for d in details if d["run_id"] == run["run_id"]
                for f in d["offline_synthesis_findings"])),
            "foreign_evidence_paths_n": sum(
                d["session_isolation"]["foreign_paths_n"] for d in details
                if d["run_id"] == run["run_id"]),
            "artifact_paths_referenced_n": sum(
                d["session_isolation"]["artifact_paths_referenced_n"] for d in details
                if d["run_id"] == run["run_id"]),
            "artifact_paths_present_n": sum(
                d["session_isolation"]["artifact_paths_present_n"] for d in details
                if d["run_id"] == run["run_id"]),
            "missing_cited_ids_n": sum(
                len(d["session_isolation"]["missing_cited_ids"]) for d in details
                if d["run_id"] == run["run_id"]),
            "chain_order_mismatch_n": sum(
                0 if d["session_isolation"]["chain_sources_match_executed_order"] else 1
                for d in details if d["run_id"] == run["run_id"]),
            "image_path_mismatch_n": sum(
                0 if d["session_isolation"]["image_path_match"] else 1
                for d in details if d["run_id"] == run["run_id"]),
        })
    # Manual cases across all matching runs
    for mc in MANUAL_CASES:
        matches = [d for d in details
                   if d["sample_id"].startswith(mc["sample_prefix"])
                   and d["run_id"].split("_")[0] in mc["key"].split("/")]
        manual_payload.append({
            **mc,
            "matched_records": [{
                "run_id": d["run_id"], "sample_id": d["sample_id"],
                "verdict": d["verdict"], "local_manipulation": d["local_manipulation"],
                "suspicious_regions": d["suspicious_regions"],
                "executed_order": d["executed_order"],
                "evidence_check_status": d["evidence_check_status"],
                "findings": d["evidence_check"]["findings"],
                "report": d["report"], "synthesis": d["synthesis"],
                "evidence_chain": d["evidence_chain"],
                "tool_status": d["tool_status"],
                "synthesis_independent": d["synthesis_independent"],
                "offline_synthesis_findings": d["offline_synthesis_findings"],
            } for d in matches],
        })
    # Write JSON/JSONL/CSV/MD
    payload = {
        "schema": "inference_accel_162_evidence_audit/1",
        "upstream_14161": str(args.base_14161.resolve()),
        "per_run": per_run,
        "runtime_findings": all_findings,
        "manual_cases": manual_payload,
        "records": details,
    }
    (outdir / "evidence_audit.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (outdir / "evidence_findings.csv").open("w", newline="", encoding="utf-8") as fh:
        fields = ["run_id", "group", "sample_id", "stage", "kind", "severity",
                  "source", "field", "value", "classification", "assessment",
                  "code_ref", "sentence", "why"]
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for f in all_findings:
            w.writerow({k: f.get(k) for k in fields})
    lines = [
        "# §14.162 证据引用错误审计（含六类归因与代码缺陷）", "",
        "范围：§14.161 A/B/C 全60图、§14.162 B1–B3 重复（若已完成）及因子轮次（若存在）。",
        "本审计仅离线读取 records/traces；不修改策略与正式代码。", "",
        "## 1. 分轮证据检查/合成/隔离汇总", "",
        "| run | samples | evidence_check状态 | non-pass | runtime findings | 分类 | checker FP | synthesis完成 | 离线synthesis findings | foreign path | artifact present/ref | missing cited id | order mismatch | image path mismatch |",
        "|---|---:|---|---:|---:|---|---:|---:|---|---:|---:|---:|---:|---:|",
    ]
    for r in per_run:
        lines.append(
            f"| {r['run_id']} | {r['samples_n']} | {r['evidence_check_status_counts']} | "
            f"{r['nonpass_samples_n']} | {r['runtime_findings_n']} | "
            f"{r['runtime_finding_classifications']} | {r['checker_fp_rows_n']} | "
            f"{r['synthesis_completed_n']} | {r['offline_synthesis_findings_n']} "
            f"{r['offline_synthesis_finding_kinds']} | {r['foreign_evidence_paths_n']} | "
            f"{r['artifact_paths_present_n']}/{r['artifact_paths_referenced_n']} | {r['missing_cited_ids_n']} | "
            f"{r['chain_order_mismatch_n']} | {r['image_path_mismatch_n']} |")
    lines += ["", "## 2. 运行时 evidence_check findings 逐条归因", "",
              "| run | sample_id | stage | kind | source/field/value | 归因分类 | 评估 | 句子 | 代码位置 |",
              "|---|---|---|---|---|---|---|---|---|"]
    for f in all_findings:
        lines.append(
            f"| {f['run_id']} | `{f['sample_id']}` | {f['stage']} | {f.get('kind')} | "
            f"{f.get('source') or '-'}/{f.get('field') or '-'}/{f.get('value') if f.get('value') is not None else '-'} | "
            f"{f['classification']} | {f['assessment']} | {str(f.get('sentence') or '')[:120]} | {f['code_ref']} |")
    lines += ["", "## 3. 人工复核/规则应用个例", ""]
    for mc in manual_payload:
        lines.append(f"### {mc['key']} · {mc['title']}")
        lines.append(f"- 类别：{mc['category']}")
        for n in mc["notes"]:
            lines.append(f"- {n}")
        lines.append(f"- 匹配记录数：{len(mc['matched_records'])}："
                     + ", ".join(f"{x['run_id']}={x['verdict']}/{x['local_manipulation']}"
                                 f"(ev={x['evidence_check_status']})"
                                 for x in mc["matched_records"]))
        lines.append("")
    lines += ["## 4. 并发会话交叉污染检查", "",
              "- 结构化检查：每个 trace 的 evidence 路径必须带本 trace 的 session_* 标识、artifact 文件存在、"
              "report/synthesis 引用 E-id 必须属于本会话 evidence_chain、evidence_chain source/tool 顺序等于 executed_order、trace image_path 等于 samples 的 path。",
              "- 汇总见第1表各隔离列；值为0表示所有已完成轮次未发现跨会话路径/证据引用/顺序/图片错配。",
              "- 代码层：VLLMHttpQwen3VLClient 每会话独立实例（call_log/report_log/prompt状态/image_url_cache）；"
              "共享 processor 用 processor_lock 串行；SessionExpertProxy 对共享 raw expert 加锁并在 analyze 后快照 `_last/_last_map`，"
              "artifact/summary 调用时在锁内恢复自己的快照；probe_cache 只读按 sample_id 取。"
              "潜在但本批未触发的风险：TruFor/PIM 磁盘缓存 np.savez 非原子写（仅同图并发写同一 key 时才竞争；本批每图仅一个会话）。", ""]
    (outdir / "evidence_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"outdir": str(outdir), "runs": len(per_run),
                      "findings": len(all_findings)}, ensure_ascii=False))


if __name__ == "__main__":
    raise SystemExit(main())
