#!/usr/bin/env python3
"""Render §14.151 summary/report/cases markdown from computed metrics."""
from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
D_DIR = ROOT / "sft_data/deep_dual_investigation_14151_20261219"
OUT = D_DIR / "analysis"

FOCUS_IDS = [
    "autosplice__44747__edited",
    "autosplice__67476__edited",
    "eb_gen_024_cat__edited",
    "eb_gen_026_bird__edited",
    "eb_gen_026_bird__original",
    "genimage__SD15__836_sdv5_00039__q95",
    "autosplice__51724__authentic",
    "autosplice__51724__edited",
    "mnw__Real__DIV2K_valid_HR__0824__q95",
    "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95",
    "columbia__canonxt_kodakdcs330_sub_19__edited",
    "autosplice__55762__edited",
    "eb_gen_110_gecko__edited",
    "mnw__Real__DIV2K_valid_HR__0858__q95",
]
FOCUS_REASONS = {
    "autosplice__44747__edited": "TruFor 强候选+高可靠且 PIM 同区强响应，是否采纳并保留定位",
    "autosplice__67476__edited": "TruFor 响应高但可靠性不足 + PIM 更完整/更准确候选，是否融合采纳",
    "eb_gen_024_cat__edited": "PIM 独立候选+请求区域低响应，是否误判为否定 TruFor，是否排除水印候选",
    "eb_gen_026_bird__edited": "双专家同区高响应与水印候选区分，是否避免仅凭自然/水印否决",
    "eb_gen_026_bird__original": "未编辑图：水印候选与 PIM 独立弱候选是否被采纳导致局部 FP",
    "genimage__SD15__836_sdv5_00039__q95": "强 TruFor 候选：无可见编辑痕迹是否仍被否决/或误报",
    "autosplice__51724__authentic": "明确局部疑点首调/复核与 PIM 响应证据关系",
    "autosplice__51724__edited": "文字-动作一致性（历史“无需调用 PIM”却调用）与局部证据采纳",
    "mnw__Real__DIV2K_valid_HR__0824__q95": "局部证据弱/无强候选时是否保持 Not tampered，planning 动作一致性",
    "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95": "3aac：低 PROBE + 中等局部候选是否避免误报，finish 文字未完成审计",
    "columbia__canonxt_kodakdcs330_sub_19__edited": "单局部专家强证据 + 低 PROBE 是否采纳为 Fake/Tampered",
    "autosplice__55762__edited": "首调 TruFor 含整图 bbox + PIM 更准确定位与采纳",
    "eb_gen_110_gecko__edited": "TruFor 中等候选 + PIM 响应区域外峰值/定位关系",
    "mnw__Real__DIV2K_valid_HR__0858__q95": "低异常真图：无强候选/弱候选是否保持 Not tampered",
}


def fnum(v, nd=4):
    if v is None:
        return "—"
    if isinstance(v, bool):
        return "是" if v else "否"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        s = f"{v:.{nd}f}".rstrip("0").rstrip(".")
        return s if s else "0"
    return str(v)


def pct(num, den):
    if not den:
        return "—"
    return f"{num}/{den}={num / den * 100:.1f}%"


def md_table(headers: List[str], rows: List[List[Any]]) -> str:
    lines = ["| " + " | ".join(str(h) for h in headers) + " |",
             "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        lines.append("| " + " | ".join(
            str(x).replace("|", "\\|").replace("\n", " ")
            for x in r) + " |")
    return "\n".join(lines)


def _cell(s: Any, max_chars: Optional[int] = None) -> str:
    text = "" if s is None else str(s)
    text = text.replace("|", "\\|").replace("\n", " ")
    if max_chars and len(text) > max_chars:
        text = text[:max_chars - 1] + "…"
    return text


def _trunc(text: str, n=500):
    s = re.sub(r"\s+", " ", text or "").strip()
    return s if len(s) <= n else s[:n] + "…"


def _fmt_delta(v):
    if v is None:
        return "—"
    if isinstance(v, float):
        return f"{v:+g}"
    if isinstance(v, bool):
        return f"{int(v):+d}"
    if isinstance(v, int):
        return f"{v:+d}"
    return str(v)


def _delta(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return int(b) - int(a)
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return round(b - a, 4) if isinstance(a, float) or isinstance(b, float) else b - a
    return None


def _json_safe(v):
    if v is None:
        return ""
    if isinstance(v, (dict, list)):
        return json.dumps(v, ensure_ascii=False)
    return v


def parse_planning_fields_simple(raw: str) -> dict:
    text = raw or ""
    out = {}
    for key in ("Visual Observation", "Suspected Anomalies", "Suspected Region",
                "Tool Target & Hypothesis"):
        m = re.search(rf"{re.escape(key)}\s*[:：]\s*", text, re.I)
        if not m:
            continue
        end = len(text)
        for other in ("Visual Observation", "Suspected Anomalies",
                      "Suspected Region", "Tool Target & Hypothesis"):
            if other == key:
                continue
            m2 = re.search(rf"{re.escape(other)}\s*[:：]\s*",
                           text[m.end():], re.I)
            if m2:
                end = min(end, m.end() + m2.start())
        val = text[m.end():end]
        if key != "Tool Target & Hypothesis":
            val = re.split(r"</planning>|</reasoning>|<call_|</call_|<\|",
                           val, maxsplit=1)[0]
        else:
            val = re.split(r"</planning>|</reasoning>|<\|", val, maxsplit=1)[0]
        out[key] = val.strip()
    return out


def _focus_case_report(case: dict, focus_reason: str) -> List[str]:
    L = []
    sid = case["sample_id"]
    L.append(f"\n### `{sid}`\n")
    L.append(f"- 重点原因：{focus_reason}\n")
    L.append(f"- 真值：总体/局部 = `{case.get('label')}/{case.get('local_truth')}`；"
             f"§14.148 PIM 必要性=`{case.get('rating_14148',{}).get('necessity',{}).get('grade')}`"
             f"（{_cell(case.get('rating_14148',{}).get('necessity',{}).get('basis'), 260)}）；"
             f"首调分诊=`{case.get('rating_14148',{}).get('first_call',{}).get('triage')}`。\n")
    for arm in ("A", "B", "C", "D"):
        a = case[f"arm_{arm}"]
        L.append(
            f"- **{arm}**：最终 `{a.get('verdict')}/{a.get('local_manipulation')}`"
            f"（总✓={a.get('overall_correct')}，局✓={a.get('local_correct')}，"
            f"both✓={a.get('both_correct')}）；调用顺序 "
            f"`{'→'.join(a.get('executed_order') or []) or '—'}`；首调 `{a.get('first_tool')}`；"
            f"专家调用/模型轮次 {a['counts'].get('expert_calls')}/"
            f"{a['counts'].get('model_turns')}；首次 finish 前 "
            f"`{'→'.join(a.get('first_finish_pre_order') or []) or '—'}`；"
            f"首次正式裁决 `{a['first_formal_verdict'].get('overall')}/"
            f"{a['first_formal_verdict'].get('local')}`；"
            f"LAST CHECK：`{_cell(a.get('last_check_summary') or '—', 180)}`。\n")
    d = case["arm_D"]
    ad = case.get("analysis_D") or {}
    adp = ad.get("adoption") or {}
    L.append(
        f"- **D 采纳摘要**：强 TruFor 候选={adp.get('has_strong_trufor_candidate')}"
        f"（采纳 {adp.get('strong_trufor_adopted_count')}，未采纳 "
        f"{adp.get('strong_trufor_not_adopted_count')}，否决类="
        f"`{adp.get('strong_trufor_rejection_classes')}`）；双专家同区候选="
        f"{adp.get('dual_same_region_count')}（采纳 "
        f"{adp.get('dual_same_region_adopted_count')}）；PIM 新/重定位候选="
        f"{len(adp.get('pim_candidate_events') or [])}；PIM 未确认降级疑点="
        f"{len(adp.get('pim_nonconfirmation_details') or [])}；"
        f"误引用疑点={(adp.get('misreference') or {}).get('suspect_count')}；"
        f"低 PROBE 冲突措辞={(adp.get('low_probe') or {}).get('low_probe_conflict_wording')}。\n")
    for key in ("strong_trufor_not_adopted_candidates",
                "pim_candidate_events", "pim_nonconfirmation_details"):
        vals = adp.get(key) or []
        if vals:
            L.append(f"- **D `{key}`**：\n")
            for v in vals[:8]:
                L.append(f"  - `{json.dumps(v, ensure_ascii=False)[:900]}`\n")
    if (adp.get("misreference") or {}).get("suspects"):
        L.append("- **D 误引用疑点句子**：\n")
        for s in adp["misreference"]["suspects"][:5]:
            L.append(f"  - {_cell(s.get('kind'))}: {_cell(s.get('sentence'), 500)}\n")
    if (adp.get("low_probe") or {}).get("conflict_wording_sentences"):
        L.append("- **D 低 PROBE 冲突措辞句子**：\n")
        for s in adp["low_probe"]["conflict_wording_sentences"][:3]:
            L.append(f"  - {_cell(s, 500)}\n")
    L.append(f"- **D 首轮 planning 字段**：Suspected Region="
             f"`{_cell(ad.get('suspected_region_info', {}).get('raw'), 200)}`"
             f"（{ad.get('suspected_region_info', {}).get('kind')}）；"
             f"Suspected Anomalies="
             f"`{_cell(ad.get('suspected_anomalies_info', {}).get('raw'), 260)}`"
             f"（{ad.get('suspected_anomalies_info', {}).get('kind')}）；"
             f"一致性=`{ad.get('suspected_region_consistency')}`；"
             f"首调理由状态=`{ad.get('first_call_reason_state')}`。\n")
    L.append("\n**D 组首调原始输出（第1位专家调用轮）**\n```text\n")
    crs = d.get("call_rationales") or []
    L.append(_trunc(crs[0].get("raw_output"), 1800) if crs else "（无）")
    L.append("\n```\n")
    L.append("\n**D 组首次 finish 原始输出（调查停止理由）**\n```text\n")
    L.append(_trunc(d.get("first_finish_raw_output"), 2200) or "（无）")
    L.append("\n```\n")
    L.append("\n**D 组后续调用依据（各 expert_call 的 Tool Target & Hypothesis）**\n")
    for cr in crs[1:]:
        raw_cr = cr.get("raw_output") or ""
        f_cr = parse_planning_fields_simple(raw_cr)
        hyp = f_cr.get("Tool Target & Hypothesis") or _trunc(raw_cr, 450)
        L.append(f"- turn {cr.get('turn')} tool=`{cr.get('tool')}` "
                 f"context={cr.get('context')} outcome={cr.get('call_outcome')}："
                 f"{_cell(hyp, 600)}\n")
    L.append("\n**D 组 PIM 调用理由（逐次）**\n")
    pims = ad.get("pim_calls_detail") or []
    if not pims:
        L.append("- 未调用 PIM。\n")
    for p in pims:
        L.append(f"- turn {p.get('turn')} timing={p.get('timing')} "
                 f"context={p.get('context')}；Suspected Region="
                 f"`{_cell(p.get('region'), 160)}`；Hypothesis="
                 f"{_cell(p.get('hypothesis'), 600)}\n")
    L.append("\n**D 组 LAST CHECK 反馈（截断；完整见 cases.json）**\n")
    fbs = d.get("last_check_feedback_originals") or []
    if not fbs:
        L.append("- 无 LAST CHECK 反馈。\n")
    for fb in fbs:
        L.append(f"- round {fb.get('round_id')} turn {fb.get('turn')} "
                 f"mode={fb.get('permission_mode')} types={fb.get('review_types')} "
                 f"allowed_tools={fb.get('allowed_tools')}："
                 f"{_cell(fb.get('feedback_text'), 650)}\n")
    L.append("\n**D 组最终正式裁决原文（截断；完整见 cases.json）**\n```text\n")
    finals = [rt for rt in (d.get("raw_turns") or [])
              if rt.get("action_type") in ("formal_verdict", "verdict")]
    if finals:
        L.append(_trunc(finals[-1].get("raw_output"), 3200) or "（空）")
    else:
        L.append("（无）")
    L.append("\n```\n")
    L.append("\n**D 组专家证据摘要**\n```json\n")
    L.append(json.dumps(d.get("evidence") or [], ensure_ascii=False, indent=1))
    L.append("\n```\n")
    return L


def render_all(data: dict) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    samples = data["samples"]
    order = data["order"]
    sample_by_id = data["sample_by_id"]
    metrics = data["metrics"]
    autonomy = data["autonomy"]
    extra_auto = data["extra_auto"]
    costs = data["costs"]
    ext = data["ext"]
    deltas = data["deltas"]
    adoption_metrics = data["adoption_metrics"]
    adoption_cases = data["adoption_cases"]
    candidate_rows = data["candidate_rows"]
    unified_audit = data["unified_audit"]
    protocol_audit = data["protocol_audit"]
    prompt_comp = data["prompt_comp"]
    ev_compact = data["ev_compact"]
    combined_meta = data["combined_meta"]
    run_metas = data["run_metas"]
    per_image = data["per_image"]
    cases = data["cases"]
    clear_rows = data["clear_rows"]
    pim_cmp = data["pim_necessity_cmp"]
    nec = data["nec"]
    first = data["first"]
    by_a, by_b, by_c, by_d = (
        data["by_a"], data["by_b"], data["by_c"], data["by_d"])
    failures = data["failures"]
    nec_by_id = data["nec_by_id"]
    first_by_id = data["first_by_id"]
    contrib_by_id = data["contrib_by_id"]

    arms = ("A", "B", "C", "D")
    d_met, c_met, b_met, a_met = (
        metrics["D"], metrics["C"], metrics["B"], metrics["A"])
    d_ext, c_ext, b_ext, a_ext = (
        ext["D"], ext["C"], ext["B"], ext["A"])
    d_cost, c_cost, b_cost, a_cost = (
        costs["D"], costs["C"], costs["B"], costs["A"])
    clear_local = {
        a: sum(1 for x in clear_rows if x[a]["first_tool"] in ("trufor", "pim"))
        for a in ("B", "C", "D")}

    text_action_summary = {}
    for arm in ("B", "C", "D"):
        au = unified_audit[arm]
        text_action_summary[arm] = {
            "n": au["n"],
            "counts": au["counts"],
            "total_events": au["total_events"],
            "samples_by_category": au["samples_by_category"],
            "strict_total": sum(
                au["counts"].get(k, 0) for k in (
                    "negated_called_tool", "continue_needed_but_finished",
                    "sufficient_but_called_without_new_need",
                    "measured_tool_reported_uncalled")),
            "planning_total": au["counts"].get("planning_tool_mismatch", 0),
        }

    s_151 = {
        "schema": "deep_dual_investigation_151_summary/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "n": 16,
        "arms": {
            "A": "§14.141 formal main (reused baseline_16)",
            "B": "§14.147 dual-target historical (reused records)",
            "C": "§14.150 first-call/stopping optimized historical (reused records)",
            "D": "§14.151 local-evidence adoption/fusion (new pilot3+rest13)",
        },
        "prompt_comparison": {
            "deltas": prompt_comp.get("deltas"),
            "actual_user_request_before_matches_new": prompt_comp.get(
                "actual_user_request_before_matches_new"),
            "actual_user_request_after_matches_new": prompt_comp.get(
                "actual_user_request_after_matches_new"),
            "evidence_pack_comparison": ev_compact,
            "artifact_hashes": {
                "C": (per_image[0]["C"].get("prompt_artifact_hashes")
                      if per_image else None),
                "D": (per_image[0]["D"].get("prompt_artifact_hashes")
                      if per_image else None),
            },
        },
        "judgment": metrics,
        "autonomy": autonomy,
        "autonomy_extra": extra_auto,
        "cost": costs,
        "extended": ext,
        "adoption_metrics": adoption_metrics,
        "deltas": deltas,
        "protocol_audit_D": protocol_audit,
        "clear_local_4": clear_rows,
        "pim_necessity_14148": pim_cmp,
        "first_call_summary": {
            "B_first_tool_distribution": b_ext["first_tool_distribution"],
            "C_first_tool_distribution": c_ext["first_tool_distribution"],
            "D_first_tool_distribution": d_ext["first_tool_distribution"],
            "B_reason_state": b_ext["first_call_reason_state_distribution"],
            "C_reason_state": c_ext["first_call_reason_state_distribution"],
            "D_reason_state": d_ext["first_call_reason_state_distribution"],
            "clear_local_4_local_first": clear_local,
        },
        "text_action_summary": text_action_summary,
        "unified_text_action_audit": {
            arm: {
                "counts": unified_audit[arm]["counts"],
                "total_events": unified_audit[arm]["total_events"],
                "samples_by_category": unified_audit[arm][
                    "samples_by_category"],
                "rows": [
                    {"sample_id": r["sample_id"], "events": r["events"],
                     "counts": r["counts"]}
                    for r in unified_audit[arm]["rows"] if r["events"]
                ],
            } for arm in ("B", "C", "D")
        },
        "cases_file": "analysis/cases.json",
        "per_image_file": "analysis/per_image_16.json",
        "candidate_adoption_table": "analysis/candidate_adoption_table.json",
        "adoption_cases_file": "analysis/adoption_cases.json",
        "evidence_pack_comparison_file": "analysis/evidence_pack_comparison.json",
    }
    (OUT / "summary.json").write_text(
        json.dumps(s_151, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    L: List[str] = []
    L.append("# §14.151 局部专家证据采纳与融合实验（16图 A/B/C/D）\n")
    L.append(f"- 生成时间：{s_151['created_at']}；分支 `codex/deep-investigation-state`。\n")
    L.append("- A = §14.141 正式 main 基线（复用 `baseline_16.json`）；"
             "B = §14.147 双目标历史结果；C = §14.150 首调/停止历史结果；"
             "D = §14.151 局部专家证据采纳与融合新运行（pilot3+rest13）。\n")
    env = combined_meta.get("environment_rest13") or {}
    senv = combined_meta.get("scheduler_environment_rest13") or {}
    L.append(f"- 环境：GPU `{_cell(env.get('gpu'))}`；torch `{env.get('torch')}`，"
             f"CUDA `{env.get('cuda')}`，transformers `{env.get('transformers')}`；"
             f"cgroup limit `{_cell(senv.get('cgroup_memory_limit') or env.get('cgroup_memory_limit'))}`；"
             f"cgroup usage `{_cell(senv.get('cgroup_memory_usage') or env.get('cgroup_memory_usage'))}`；"
             f"model=Qwen3-VL-8B-Instruct @ `{combined_meta.get('model_revision')}`，"
             f"BF16/greedy/non-thinking，JPEG-q95，专家缓存，max_new_tokens=2048，"
             f"轮次预算9（6+3），专家预算5，LAST CHECK=true，"
             f"candidate_exclusion=true，separated_phases=true。\n")
    for item in run_metas:
        meta = item["meta"]
        L.append(f"- D 分段 `{item['dir']}`：{meta.get('started_at')} → "
                 f"{meta.get('finished_at')}，n={meta.get('n')}，"
                 f"failed={meta.get('failed')}，slice={meta.get('sample_slice')}；"
                 f"缓存 `{_cell(meta.get('cache_dir'))}`。\n")
    L.append(f"- D failures={len(failures)}；实际用户请求：C/D 均与新版双目标请求一致="
             f"{prompt_comp.get('actual_user_request_before_matches_new')}/"
             f"{prompt_comp.get('actual_user_request_after_matches_new')}。\n\n")

    # 1. Prompt and evidence pack comparison.
    L.append("## 1. 修改前后实际提示、证据包与 token 对比（C §14.150 → D §14.151）\n")
    L.append("token 统计口径：`Qwen3-VL-8B-Instruct processor.tokenizer(text, add_special_tokens=False)` "
             "input_ids 长度；完整原文保存在 `analysis/prompts/` 与 "
             "`analysis/evidence_*.txt`。\n\n")
    L.append("| 项目 | 修改前 chars/tokens/sha16 (C) | 修改后 chars/tokens/sha16 (D) | Δchars | Δtokens |\n")
    L.append("|---|---|---|---:|---:|\n")
    for name, d in (prompt_comp.get("deltas") or {}).items():
        L.append(f"| `{name}` | {d['chars_before']}/{d['tokens_before']}/"
                 f"`{d['sha16_before']}` | {d['chars_after']}/{d['tokens_after']}/"
                 f"`{d['sha16_after']}` | {d['chars_delta']:+d} | "
                 f"{_fmt_delta(d['tokens_delta'])} |\n")
    L.append("\n- 保留项核验：首轮用户请求（472 chars，sha16 `1beb437b0d5975e9`）未改；"
             "LAST CHECK 返回模板、阶段切换模板、verdict schema、finish 结构/指引均保持不变；"
             "fast 模式提示词未改（sha16 `7d4bfa117fab7a84`）。"
             "调查系统提示与正式裁决提示仅改写局部证据采纳/融合和裁决证据关系说明，"
             "未改首调策略/停止规则文本、工具模型、阈值、候选提取、控制器执行逻辑、"
             "快判与独立 synthesis。\n")
    L.append(f"- 正式裁决提示 token：{prompt_comp['deltas']['formal_verdict_system_prompt']['tokens_before']} → "
             f"{prompt_comp['deltas']['formal_verdict_system_prompt']['tokens_after']}；"
             f"调查提示：{prompt_comp['deltas']['investigation_system_prompt']['tokens_before']} → "
             f"{prompt_comp['deltas']['investigation_system_prompt']['tokens_after']}；"
             f"基础深判提示：{prompt_comp['deltas']['before_deep_prompt']['tokens_before']} → "
             f"{prompt_comp['deltas']['before_deep_prompt']['tokens_after']}。\n")
    L.append("\n### 实际证据包示例前后对比（从 C/D trace 实际对话提取）\n")
    for key in ("trufor", "pim", "deep_local_evidence_hint"):
        ex = ev_compact.get(key) or {}
        if not ex:
            continue
        if key == "deep_local_evidence_hint":
            L.append(f"- **实际深判局部证据提示（样本 `{ex.get('sample_id')}`）**："
                     f"chars {ex['before']['chars']}→{ex['after']['chars']}，"
                     f"tokens {ex['before']['tokens']}→{ex['after']['tokens']}"
                     f"（Δ{_fmt_delta(ex['delta'].get('tokens_delta'))}），"
                     f"sha16 `{ex['before']['sha16']}`→`{ex['after']['sha16']}`；"
                     "完整原文见 `analysis/evidence_deep_local_evidence_hint_before/after.txt`。\n")
        else:
            L.append(f"- **实际 `{key}` 证据包（样本 `{ex.get('sample_id')}`）**："
                     f"chars {ex['before']['chars']}→{ex['after']['chars']}，"
                     f"tokens {ex['before']['tokens']}→{ex['after']['tokens']}"
                     f"（Δ{_fmt_delta(ex['delta'].get('tokens_delta'))}），"
                     f"reading 改变={ex['delta']['reading_changed']}，"
                     f"candidate_regions_note 改变={ex['delta']['candidate_regions_note_changed']}，"
                     f"artifact_meaning 改变={ex['delta']['artifact_meaning_changed']}，"
                     f"pim_region_check 改变={ex['delta']['pim_region_check_changed']}，"
                     f"before has Deep reading={ex['before']['reading_has_deep_reading']} / "
                     f"after={ex['after']['reading_has_deep_reading']}；"
                     f"完整 JSON 原文见 `analysis/evidence_{key}_before.txt` / "
                     f"`analysis/evidence_{key}_after.txt`。\n")
    tp_ex = ev_compact.get("trufor") or {}
    if tp_ex and tp_ex.get("after", {}).get("reading"):
        # Show the deep-added reading tail only (compact).
        after_reading = ""
        # full text not kept in compact; saved file has full JSON.
        L.append("- 说明：证据包中仅 deep 分支的 `reading`、`candidate_regions_note`、"
                 "`artifact_meaning` 增加深判采纳/融合说明；`pim_region_check` 结构、"
                 "候选数值、候选数量和各专家归属均未改动；fast 分支证据包文本保持旧口径。\n")
    L.append("\n")

    # 2. Judgment quality.
    L.append("## 2. 判断效果（A/B/C/D）\n")
    L.append("| 指标 | A §14.141 | B §14.147 | C §14.150 | D §14.151 | C→D | B→D | A→D |\n")
    L.append("|---|---:|---:|---:|---:|---:|---:|---:|\n")
    jkeys = [
        ("overall_correct", "总体判对/16"),
        ("overall_abstain", "总体弃权/16"),
        ("real_fp", "真图误报/4"),
        ("fake_detected", "Fake 检出/12"),
        ("real_abstain", "真图弃权/4"),
        ("fake_abstain", "Fake 弃权/12"),
        ("local_correct", "局部正确/16"),
        ("local_tampered_detected_edited", "局部 Tampered 检出/8"),
        ("local_fp_unedited", "未编辑局部误报/8"),
        ("local_edited_abstain", "编辑局部弃权/8"),
        ("local_unedited_abstain", "未编辑局部弃权/8"),
        ("local_unedited_not_correct", "未编辑局部正确 Not tampered/8"),
        ("local_abstain_total", "局部弃权合计/16"),
        ("both_correct", "总体+局部同时正确/16"),
        ("iou_bbox_mean_edited", "mask-bbox IoU（编辑8）"),
        ("iou_pixel_mean_edited", "mask-pixel IoU（编辑8）"),
        ("iou_bbox_mean_detected", "检出 Tampered 子集 bbox IoU"),
        ("iou_pixel_mean_detected", "检出 Tampered 子集 pixel IoU"),
    ]
    for key, label in jkeys:
        vals = [metrics[a].get(key) for a in arms]
        L.append(f"| {label} | {fnum(vals[0])} | {fnum(vals[1])} | {fnum(vals[2])} | "
                 f"{fnum(vals[3])} | {_fmt_delta(_delta(vals[2], vals[3]))} | "
                 f"{_fmt_delta(_delta(vals[1], vals[3]))} | "
                 f"{_fmt_delta(_delta(vals[0], vals[3]))} |\n")
    L.append("\n### 标签冲突、校验失败、synthesis 与协议状态\n")
    L.append("| 项目 | A | B | C | D |\n|---|---:|---:|---:|---:|\n")
    for key, label in (
            ("final_label_conflicts_n", "最终标签冲突（local Tampered 且 overall≠Fake）"),
            ("verdict_validation_failed_n", "verdict 校验失败/16")):
        vals = [ext[a].get(key) for a in arms]
        L.append(f"| {label} | {fnum(vals[0])} | {fnum(vals[1])} | "
                 f"{fnum(vals[2])} | {fnum(vals[3])} |\n")
    L.append(f"| synthesis 完成/16 | {costs['A']['synthesis_completed']} | "
             f"{costs['B']['synthesis_completed']} | {costs['C']['synthesis_completed']} | "
             f"{costs['D']['synthesis_completed']} |\n")
    L.append(f"\n- D 最终标签冲突样本：{ext['D'].get('final_label_conflict_samples')}；"
             f"校验失败样本：{ext['D'].get('verdict_validation_failed_samples')}；"
             f"synthesis 状态：{protocol_audit.get('synthesis_status_distribution')}；"
             f"状态一致 {protocol_audit.get('state_consistent')}/16，"
             f"冻结字段保持 {protocol_audit.get('frozen_fields_preserved')}/16，"
             f"证据链保持 {protocol_audit.get('evidence_chain_preserved')}/16。\n\n")

    # 3. New adoption/fusion metrics.
    L.append("## 3. 新增重点：TruFor/PIM 局部证据采纳与融合（B/C/D）\n")
    L.append("判定口径：`strong_candidate`/阈值沿用既有定义（TruFor 自有区域响应≥0.75 且同区可靠性≥0.60；"
             "PIM 自有区域响应≥0.90，无可靠性图），不新增阈值。候选采纳=最终 `local_manipulation=Tampered` "
             "且候选 bbox/ID 与最终 `suspicious_regions` 实际匹配（bbox IoU≥0.5），并排除最终文本明确用"
             "可见原图结构（如水印）解释/排除的候选；不采用控制器只读审计的 shared-evidence_id 回退"
             "（一次 TruFor 返回多个候选时会高估采纳；对照值保留在候选表 `controller_audit_adopted_as_tampered`）。"
             "`rejection_class` 为离线语义分类（明确同区反证 / 仅自然外观或看不出编辑 / 其他或未讨论），"
             "原始片段保留在 `adoption_cases.json` 供复核。PIM 新/重定位候选=仅PIM 候选、PIM 首次引入、"
             "或 PIM 与 TruFor 同候选但 bbox IoU<0.85 或面积比<0.8/>1.25；"
             "`localization_improved` 指编辑图该候选 bbox 与真值 mask 的像素 IoU 比对应 TruFor 自有 bbox 高>0.05。\n\n")
    L.append("| 指标 | B | C | D | C→D |\n|---|---:|---:|---:|---:|\n")
    am_keys = [
        ("strong_trufor_samples", "存在 TruFor 强候选样本（编辑/未编辑）"),
        ("strong_trufor_adopted_samples", "强 TruFor 候选被采纳样本（编辑/未编辑）"),
        ("strong_trufor_not_adopted_samples", "强 TruFor 候选未采纳样本（编辑/未编辑）"),
        ("strong_trufor_candidates_total", "强 TruFor 候选总数"),
        ("strong_trufor_candidates_adopted", "强 TruFor 候选采纳数"),
        ("strong_trufor_candidates_not_adopted", "强 TruFor 候选未采纳数"),
        ("dual_same_region_candidates", "双专家有效同区候选数"),
        ("dual_same_region_adopted", "双专家同区候选采纳数"),
        ("pim_new_candidate_events", "PIM 新/重定位候选事件数"),
        ("pim_new_candidate_adopted", "PIM 新/重定位候选采纳数"),
        ("pim_new_candidate_not_adopted", "PIM 新/重定位候选未采纳数"),
        ("pim_localization_improved", "PIM 定位优于 TruFor 事件数"),
        ("pim_nonconfirmation_downgrade_suspects", "PIM 未确认降级疑点样本数"),
        ("misreference_suspect_samples", "不同区域/图级/峰值误引用疑点样本数"),
        ("misreference_suspect_events", "误引用疑点句子数"),
        ("low_probe_conflict_wording_samples", "低 PROBE 冲突措辞样本数"),
        ("low_probe_local_tampered_conflict_samples", "低 PROBE 与局部 Tampered 被写为冲突样本数"),
    ]
    for key, label in am_keys:
        vals = []
        for arm in ("B", "C", "D"):
            v = adoption_metrics[arm].get(key)
            if isinstance(v, dict):
                vals.append(f"{v.get('edited')}/{v.get('unedited')}（总{v.get('total')}）")
            else:
                vals.append(fnum(v))
        if isinstance(adoption_metrics["D"].get(key), dict):
            db = adoption_metrics["D"][key]
            cb = adoption_metrics["C"][key]
            delta_s = f"总 {_fmt_delta(_delta(cb.get('total'), db.get('total')))}"
        else:
            delta_s = _fmt_delta(_delta(
                adoption_metrics["C"].get(key), adoption_metrics["D"].get(key)))
        L.append(f"| {label} | {vals[0]} | {vals[1]} | {vals[2]} | {delta_s} |\n")
    L.append(f"\n- 注：同一样本可能同时有强候选被采纳与未采纳（如 `SD15` 的 c1 采纳、c2 未采纳），"
             f"因此样本级采纳/未采纳计数可重叠；候选级 D={adoption_metrics['D']['strong_trufor_candidates_total']}"
             f"（采纳 {adoption_metrics['D']['strong_trufor_candidates_adopted']} + 未采纳 "
             f"{adoption_metrics['D']['strong_trufor_candidates_not_adopted']}）。\n")
    L.append("\n### 强 TruFor 候选未采纳原因分类（B/C/D）\n")
    L.append("| 分类 | B | C | D |\n|---|---:|---:|---:|\n")
    for cls in ("concrete_same_region_counterevidence",
                "natural_or_no_visible_trace_only", "other_or_unclear"):
        vals = [adoption_metrics[a]["strong_trufor_rejection_class_counts"].get(
            cls, 0) for a in ("B", "C", "D")]
        L.append(f"| `{cls}` | {vals[0]} | {vals[1]} | {vals[2]} |\n")
    L.append("\n#### 强 TruFor 候选逐样本明细（D）\n")
    st = adoption_cases["strong_trufor_by_sample"].get("D") or []
    if not st:
        L.append("- D 无 TruFor 强候选样本。\n")
    else:
        L.append("| 样本 | 编辑/未编辑 | 真值局部 | D 裁决 | 候选（响应/可靠性/PIM响应/采纳/outcome/rejection） |\n")
        L.append("|---|---|---|---|---|\n")
        for row in st:
            cs = "; ".join(
                f"{c.get('candidate_id')}@{c.get('bbox')}({fnum(c.get('trufor_response'),3)}/"
                f"{fnum(c.get('trufor_reliability'),3)}/{fnum(c.get('pim_response'),3)}/"
                f"{c.get('adopted_as_tampered')}/"
                f"{'adopted' if c.get('adopted_as_tampered') else c.get('rejection_class')})"
                for c in row.get("candidates") or [])
            L.append(f"| `{row['sample_id']}` | {row['edited_label']} | "
                     f"{row.get('local_truth')} | {row.get('final_verdict')}/"
                     f"{row.get('final_local')} | {_cell(cs, 420)} |\n")
    L.append("\n#### 强 TruFor 候选未采纳原始片段（D）\n")
    rej = adoption_cases["strong_trufor_rejections"].get("D") or []
    if not rej:
        L.append("- 无。\n")
    for x in rej:
        L.append(f"- `{x['sample_id']}` {x['candidate_id']} "
                 f"bbox={x.get('bbox')} 响应={fnum(x.get('trufor_response'),3)} "
                 f"可靠性={fnum(x.get('trufor_reliability'),3)} "
                 f"PIM响应={fnum(x.get('pim_response'),3)} → "
                 f"`{x.get('final_local')}`，分类=`{x.get('rejection_class')}`，"
                 f"可见结构排除=`{x.get('excluded_by_visible_structure')}`；片段："
                 f"{_cell(' || '.join(x.get('discussion_segments') or []), 520)}\n")

    L.append("\n### 双专家有效同区响应采纳（D）\n")
    dual = adoption_cases["dual_same_region"].get("D") or []
    if not dual:
        L.append("- D 无双专家同区候选。\n")
    else:
        L.append("| 样本 | 候选 | bbox | TruFor响应/可靠性 | PIM响应 | mask IoU | 采纳 | 最终裁决 |\n")
        L.append("|---|---|---|---:|---:|---:|---|---|\n")
        for x in dual:
            L.append(f"| `{x['sample_id']}` | {x.get('candidate_id')} | "
                     f"{x.get('bbox')} | {fnum(x.get('trufor_response'),3)}/"
                     f"{fnum(x.get('trufor_reliability'),3)} | "
                     f"{fnum(x.get('pim_response'),3)} | "
                     f"{fnum((x.get('overlap') or {}).get('mask_iou'),3)} | "
                     f"{x.get('adopted_as_tampered')} | "
                     f"{x.get('final_local')} |\n")
    L.append(f"\n- B/C 对照：双专家同区候选 B "
             f"{adoption_metrics['B']['dual_same_region_candidates']} 个"
             f"（采纳 {adoption_metrics['B']['dual_same_region_adopted']}），"
             f"C {adoption_metrics['C']['dual_same_region_candidates']} 个"
             f"（采纳 {adoption_metrics['C']['dual_same_region_adopted']}），"
             f"D {adoption_metrics['D']['dual_same_region_candidates']} 个"
             f"（采纳 {adoption_metrics['D']['dual_same_region_adopted']}）。\n")

    L.append("\n### PIM 新候选/更完整定位（D）\n")
    pe = adoption_cases["pim_new_or_relocalized_candidates"].get("D") or []
    if not pe:
        L.append("- D 无 PIM 新/重定位候选。\n")
    else:
        L.append("| 样本 | 候选 | 引入 | 仅PIM | PIM bbox | TruFor bbox | 源间IoU/面积比 | "
                 "PIM响应 | 采纳 | 最终裁决 | GT像素IoU(PIM/TruFor) | 定位改善 |\n")
        L.append("|---|---|---|---|---|---|---|---:|---|---|---|---:|---|\n")
        for e in pe:
            L.append(f"| `{e['sample_id']}` | {e.get('candidate_id')} | "
                     f"{e.get('introduced_by')} | {e.get('pim_only')} | "
                     f"{e.get('pim_bbox_normalized_1000')} | "
                     f"{e.get('trufor_bbox_normalized_1000')} | "
                     f"{fnum(e.get('pim_trufor_bbox_iou'),3)}/"
                     f"{fnum(e.get('pim_to_trufor_area_ratio'),3)} | "
                     f"{fnum(e.get('pim_response'),3)} | "
                     f"{e.get('adopted_as_tampered')} | "
                     f"{e.get('final_local_manipulation')} | "
                     f"{fnum(e.get('pim_bbox_gt_mask_iou'),3)}/"
                     f"{fnum(e.get('trufor_bbox_gt_mask_iou'),3)} | "
                     f"{e.get('localization_improved_vs_trufor')} |\n")
    L.append(f"\n- B/C 对照：PIM 新/重定位事件 B "
             f"{adoption_metrics['B']['pim_new_candidate_events']}"
             f"（采纳 {adoption_metrics['B']['pim_new_candidate_adopted']}，"
             f"定位改善 {adoption_metrics['B']['pim_localization_improved']}），"
             f"C {adoption_metrics['C']['pim_new_candidate_events']}"
             f"（采纳 {adoption_metrics['C']['pim_new_candidate_adopted']}，"
             f"定位改善 {adoption_metrics['C']['pim_localization_improved']}）；"
             f"D {adoption_metrics['D']['pim_new_candidate_events']}"
             f"（采纳 {adoption_metrics['D']['pim_new_candidate_adopted']}，"
             f"未采纳 {adoption_metrics['D']['pim_new_candidate_not_adopted']}，"
             f"定位改善 {adoption_metrics['D']['pim_localization_improved']}）。\n")

    L.append("\n### PIM 未确认导致原可靠证据降级/否决疑点（D）\n")
    pnc = adoption_cases["pim_nonconfirmation_downgrade_details"].get("D") or []
    if not pnc:
        L.append("- D 无疑点。\n")
    else:
        for x in pnc:
            req = x.get("pim_requested_region") or {}
            prior = x.get("pim_prior_candidate_region") or {}
            L.append(f"- `{x['sample_id']}` 强候选 {x.get('candidate_id')}："
                     f"最终 `{x.get('final_verdict')}/{x.get('final_local')}`，"
                     f"PIM 请求区/先验候选 mean="
                     f"{fnum(req.get('mean_response') or prior.get('mean_response'),4)}，"
                     f"same_region_support={req.get('same_region_support') if req else prior.get('same_region_support')}，"
                     f"PIM 自有候选={x.get('pim_has_candidates')}，outcome=`{x.get('outcome_class')}`。\n")
            if x.get("pim_negative_mentions"):
                L.append(f"  - PIM 负面/未确认措辞：{_cell(' || '.join(x['pim_negative_mentions']), 480)}\n")
            if x.get("discussion_segments"):
                L.append(f"  - 模型片段：{_cell(' || '.join(x['discussion_segments']), 520)}\n")
        L.append("\n- 说明：该表为离线疑点筛选（强 TruFor 候选未采纳 + PIM 已返回但该区域无同区支持）；"
                 "需结合原回答确认是否实际把“PIM 未同区确认”当作降级/否决理由，"
                 "原始最终裁决全文见 `analysis/cases.json`。\n")

    L.append("\n### 不同区域/图级分数误引用疑点（D）\n")
    mis = adoption_cases["misreference_suspects"].get("D") or []
    if not mis:
        L.append("- 未检测到满足规则的误引用疑点句子。\n")
    else:
        for x in mis:
            L.append(f"- `{x['sample_id']}`（最终 {x.get('final_verdict')}/"
                     f"{x.get('final_local')}）：{x.get('suspect_count')} 条疑点\n")
            for s in x.get("suspects") or []:
                L.append(f"  - `{s.get('kind')}`：{_cell(s.get('sentence'), 520)}\n")

    L.append("\n### 低 PROBE 与局部 Tampered 是否被误写为冲突（D）\n")
    lp = adoption_cases["low_probe_details"].get("D") or []
    if not lp:
        L.append("- D 无低 PROBE 相关疑点/冲突措辞样本。\n")
    else:
        L.append("| 样本 | PROBE | 最终裁决 | 低分+局部Tampered | 明显冲突措辞 | 句子 |\n")
        L.append("|---|---:|---|---|---|---|\n")
        for x in lp:
            L.append(f"| `{x['sample_id']}` | {fnum(x.get('probe_score'),4)} | "
                     f"{x.get('final_verdict')}/{x.get('final_local')} | "
                     f"{x.get('low_probe_with_local_tampered')} | "
                     f"{x.get('low_probe_conflict_wording')} | "
                     f"{_cell(' || '.join(x.get('conflict_wording_sentences') or []), 380)} |\n")
    for arm in ("B", "C"):
        L.append(f"- {arm} 低 PROBE 冲突措辞样本数："
                 f"{adoption_metrics[arm]['low_probe_conflict_wording_samples']}，"
                 f"低PROBE+局部Tampered冲突措辞："
                 f"{adoption_metrics[arm]['low_probe_local_tampered_conflict_samples']}；"
                 f"误引用疑点样本数："
                 f"{adoption_metrics[arm]['misreference_suspect_samples']}。\n")
    L.append("\n候选区域逐候选完整数据见 `analysis/candidate_adoption_table.csv/json`；"
             "全部原始片段与模型输出见 `analysis/adoption_cases.json`。\n\n")

    # 4. Unified text-action audit.
    L.append("## 4. 统一新口径文字-动作矛盾审计（重新统计 B/C/D）\n")
    L.append("离线模块：`scripts/text_action_audit_14151.py`；五类：①`negated_called_tool` "
             "明确无需调用某专家却调用该专家；②`continue_needed_but_finished` 明确调查未完成/"
             "需继续调查/需补测却 finish；③`sufficient_but_called_without_new_need` 明确证据充分/"
             "可结束却继续调用且无新增调查需求；④`planning_tool_mismatch` planning 明确选择/"
             "目标工具与实际调用不同；⑤`measured_tool_reported_uncalled` 报告/推理称已测量工具未调用。"
             "审计仅用于离线分析，不进入控制器、不拦截/重试/改判。\n\n")
    L.append("| 类别 | B §14.147 | C §14.150 | D §14.151 |\n|---|---:|---:|---:|\n")
    cat_keys = [
        ("negated_called_tool", "① 明确无需调用却调用该专家"),
        ("continue_needed_but_finished", "② 调查未完成/需继续却 finish"),
        ("sufficient_but_called_without_new_need", "③ 证据充分却继续调用且无新增需求"),
        ("planning_tool_mismatch", "④ planning 目标工具与实际不同"),
        ("measured_tool_reported_uncalled", "⑤ 称已测工具未调用"),
    ]
    for key, label in cat_keys:
        L.append(f"| {label} | {unified_audit['B']['counts'].get(key, 0)} | "
                 f"{unified_audit['C']['counts'].get(key, 0)} | "
                 f"{unified_audit['D']['counts'].get(key, 0)} |\n")
    L.append(f"| **严格合计（①②③⑤）** | {text_action_summary['B']['strict_total']} | "
             f"{text_action_summary['C']['strict_total']} | "
             f"{text_action_summary['D']['strict_total']} |\n")
    L.append(f"| **planning 不一致（④）** | {text_action_summary['B']['planning_total']} | "
             f"{text_action_summary['C']['planning_total']} | "
             f"{text_action_summary['D']['planning_total']} |\n")
    L.append(f"| **总事件数** | {unified_audit['B']['total_events']} | "
             f"{unified_audit['C']['total_events']} | "
             f"{unified_audit['D']['total_events']} |\n")
    L.append("\n- 口径变化说明：§14.150 旧脚本仅识别部分“无需调用”与“需要调用”正向句式，"
             "漏掉“当前调查未完成/需继续调查”、finish/verdict 称已测工具未调用、"
             "以及以能力描述为背景的合理继续/结束区分。新口径把同一轮同一类别合并为 1 个事件，"
             "并区分“可以调用/仍有工具可用”等能力描述与明确决策、条件/否定/转折表达。"
             "因此新口径下 B/C 事件数高于 §14.150 旧报告数值；历史 `analysis` 文件保留未覆盖。\n")
    L.append(f"- 同一批 B/C 记录的新旧口径对照：旧报告 B strict=2（`columbia sub19`、`51724 edited`）、"
             f"C strict=0、B planning=0、C planning=1（`0824`）；新统一口径同一批记录 "
             f"B strict={text_action_summary['B']['strict_total']}、"
             f"C strict={text_action_summary['C']['strict_total']}、"
             f"B planning={text_action_summary['B']['planning_total']}、"
             f"C planning={text_action_summary['C']['planning_total']}；"
             f"新增检出主要来自 finish 称“调查未完成/尚未测量/需继续”却结束、"
             f"finish/verdict 称已测 PIM 未调用等旧脚本漏检类别。\n")
    for arm in ("B", "C", "D"):
        au = unified_audit[arm]
        if not au["total_events"]:
            L.append(f"\n### {arm} 组无审计事件。\n")
            continue
        L.append(f"\n### {arm} 组审计事件明细\n")
        for row in au["rows"]:
            if not row["events"]:
                continue
            L.append(f"- `{row['sample_id']}`：counts=`{row['counts']}`\n")
            for ev in row["events"]:
                L.append(f"  - turn {ev.get('turn')} action={ev.get('action_type')}"
                         f" tool={ev.get('action_tool') or ev.get('tool')} "
                         f"cat=`{ev.get('category')}` match="
                         f"{_cell(ev.get('match'), 160)}；excerpt="
                         f"{_cell(ev.get('excerpt'), 300)}\n")
    L.append("\n### 重点复核：真实漏检案例\n")
    for label, arm in (("3aac Real", "D"), ("51724 edited", "D"),
                       ("Columbia sub19 edited", "D"), ("0824", "D")):
        L.append(f"\n#### {label}（C → D 对照）\n")
        for a in ("C", "D"):
            r = (by_c if a == "C" else by_d).get({
                "3aac Real": "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95",
                "51724 edited": "autosplice__51724__edited",
                "Columbia sub19 edited":
                    "columbia__canonxt_kodakdcs330_sub_19__edited",
                "0824": "mnw__Real__DIV2K_valid_HR__0824__q95"}[label])
            if not r:
                continue
            aud = r.get("text_action_audit") or {}
            L.append(f"- {a}：最终 `{r.get('verdict')}/{r.get('local_manipulation')}`；"
                     f"strict={r.get('text_action_strict_contradictions')}，"
                     f"planning={r.get('text_action_planning_mismatches')}；"
                     f"events={json.dumps((aud.get('events') or []), ensure_ascii=False)[:900]}\n")
    L.append("\n")

    # 5. Autonomy / first call / stopping / cost.
    L.append("## 5. 保留收益：首调、停止、PIM、成本（A/B/C/D）\n")
    L.append("### 5.1 自主调查/停止核心指标\n")
    L.append("| 指标 | A | B | C | D | C→D |\n|---|---:|---:|---:|---:|---:|\n")
    auto_keys = [
        ("first_verdict_global_measured", "首正式裁决前 global 已测/16"),
        ("first_verdict_local_measured", "首正式裁决前 local 已测/16"),
        ("first_verdict_both_measured", "首正式裁决前两维均已测/16"),
        ("first_verdict_ge2_experts", "首正式裁决前已测≥2专家/16"),
        ("investigation_stage_autonomous_retests_total", "调查阶段主动补测次数"),
        ("post_last_check_retests_total", "LAST CHECK 后补测次数"),
        ("last_check_returns_to_investigation_total", "LAST CHECK 返回调查次数"),
        ("last_check_rewrite_only_total", "LAST CHECK 纯重写次数"),
        ("pure_verdict_rewrites_total", "纯裁决重写次数"),
        ("finish_investigation_total", "finish_investigation 次数"),
        ("pim_called", "PIM 调用样本数"),
        ("pim_pre_verdict_calls_total", "PIM 首裁前调用次数"),
        ("pim_post_last_check_calls_total", "PIM 首裁后/LAST CHECK 后调用次数"),
    ]
    for key, label in auto_keys:
        vals = [autonomy[a].get(key) for a in arms]
        L.append(f"| {label} | {fnum(vals[0])} | {fnum(vals[1])} | "
                 f"{fnum(vals[2])} | {fnum(vals[3])} | "
                 f"{_fmt_delta(_delta(vals[2], vals[3]))} |\n")
    L.append("| 最终单/双/三专家结案 | " + " | ".join(
        f"{len(autonomy[a]['single_expert_samples'])}/"
        f"{len(autonomy[a]['double_expert_samples'])}/"
        f"{len(autonomy[a]['triple_expert_samples'])}" for a in arms) +
        f" | {_fmt_delta(_delta(len(autonomy['C']['triple_expert_samples']), len(autonomy['D']['triple_expert_samples'])))} |\n")
    L.append(f"\n- 首调分布：A={a_ext['first_tool_distribution']}，"
             f"B={b_ext['first_tool_distribution']}，C={c_ext['first_tool_distribution']}，"
             f"D={d_ext['first_tool_distribution']}。\n")
    L.append(f"- §14.148 明确局部疑点 4 张中局部专家首调：B {clear_local['B']}/4 → "
             f"C {clear_local['C']}/4 → D {clear_local['D']}/4"
             f"（D 未局部首调：{[x['sample_id'] for x in clear_rows if x['D']['first_tool'] not in ('trufor','pim')]}）。\n")
    L.append(f"- 首次 finish 在调用第 1/2 位专家后（样本数）：B "
             f"{b_ext['first_finish_after_1_call_n']}/{b_ext['first_finish_after_2_calls_n']}，"
             f"C {c_ext['first_finish_after_1_call_n']}/{c_ext['first_finish_after_2_calls_n']}，"
             f"D {d_ext['first_finish_after_1_call_n']}/{d_ext['first_finish_after_2_calls_n']}；"
             f"首裁前≥2专家样本 B {b_ext['pre_first_formal_ge2_calls_n']} / "
             f"C {c_ext['pre_first_formal_ge2_calls_n']} / D "
             f"{d_ext['pre_first_formal_ge2_calls_n']}；"
             f"首裁前两维均已测 B {autonomy['B']['first_verdict_both_measured']} / "
             f"C {autonomy['C']['first_verdict_both_measured']} / D "
             f"{autonomy['D']['first_verdict_both_measured']}。\n")
    L.append(f"- 首调理由一致 B {b_ext['first_call_reason_consistent_n']}/16，"
             f"C {c_ext['first_call_reason_consistent_n']}/16，"
             f"D {d_ext['first_call_reason_consistent_n']}/16；"
             f"严格文字行动矛盾（新口径）B {text_action_summary['B']['strict_total']}、"
             f"C {text_action_summary['C']['strict_total']}、"
             f"D {text_action_summary['D']['strict_total']}；"
             f"planning 不一致 B {text_action_summary['B']['planning_total']}、"
             f"C {text_action_summary['C']['planning_total']}、"
             f"D {text_action_summary['D']['planning_total']}。\n")

    L.append("\n### 5.2 明确局部疑点 4 张与首轮 planning 字段（D）\n")
    L.append("| 样本 | §14.148 triage/理想首调 | B 首调 | C 首调 | D 首调 | D 区域/一致性 | D 理由状态 |\n")
    L.append("|---|---|---|---|---|---|---|\n")
    for x in clear_rows:
        L.append(f"| `{x['sample_id']}` | {x['triage']}/{x['ideal_first_tool']} | "
                 f"{x['B']['first_tool']} | {x['C']['first_tool']} | "
                 f"{x['D']['first_tool']} | {x['D']['suspected_region_kind']}/"
                 f"{x['D']['consistency']} | {x['D']['first_reason_state']} |\n")
    L.append("\n- D 组全部 16 张首调字段：\n")
    L.append("| 样本 | 首调 | Suspected Region | 异常分类 | 一致性 | 理由状态 | Hypothesis（截断） |\n")
    L.append("|---|---|---|---|---|---|---|\n")
    for item in per_image:
        r = item["D"]
        L.append(f"| `{item['sample_id']}` | {r.get('first_tool')} | "
                 f"{_cell((r.get('suspected_region_info') or {}).get('raw'), 100)} | "
                 f"{(r.get('suspected_anomalies_info') or {}).get('kind')} | "
                 f"{r.get('suspected_region_consistency')} | "
                 f"{r.get('first_call_reason_state')} | "
                 f"{_cell(r.get('first_call_hypothesis'), 180)} |\n")

    L.append("\n### 5.3 PIM 调用与 §14.148 必要性 A-D（B/C/D）\n")
    L.append("| 类别 | n | B PIM调用 | C PIM调用 | D PIM调用 | D 主动/被动 | 说明（§14.148 定义） |\n")
    L.append("|---|---:|---:|---:|---:|---|---|\n")
    for cls in ("A", "B", "C", "D"):
        ce = pim_cmp["classes"][cls]
        L.append(f"| {cls} | {ce['n']} | {ce.get('B_pim_called_n', 0)}/{ce['n']} | "
                 f"{ce.get('C_pim_called_n', 0)}/{ce['n']} | "
                 f"{ce.get('D_pim_called_n', 0)}/{ce['n']} | "
                 f"{ce.get('D_pim_proactive_n', 0)}/{ce.get('D_pim_passive_n', 0)} | "
                 f"{_cell(nec['grades'].get(cls), 150)} |\n")
    L.append(f"\n- PIM 总调用：B {b_ext['pim_called_n']}/16，C {c_ext['pim_called_n']}/16，"
             f"D {d_ext['pim_called_n']}/16；主动 PIM 样本 B "
             f"{len(b_ext['pim_proactive_samples'])}/16，C "
             f"{len(c_ext['pim_proactive_samples'])}/16，D "
             f"{len(d_ext['pim_proactive_samples'])}/16；被动 PIM 样本 B "
             f"{len(b_ext['pim_passive_samples'])}/16，C "
             f"{len(c_ext['pim_passive_samples'])}/16，D "
             f"{len(d_ext['pim_passive_samples'])}/16；PIM 首调样本 B "
             f"{len(b_ext['pim_first_call_samples'])}/16，C "
             f"{len(c_ext['pim_first_call_samples'])}/16，D "
             f"{len(d_ext['pim_first_call_samples'])}/16。\n")
    L.append("\n#### D 组逐图 PIM 与必要性\n")
    L.append("| 样本 | 必要性 | D PIM(主动/被动) | 次数 | D PIM 理由（截断） |\n")
    L.append("|---|---|---|---:|---|\n")
    for sid in order:
        d = by_d[sid]
        nec_row = nec_by_id.get(sid, {})
        reasons = "; ".join(
            f"t{x.get('turn')}({x.get('timing')}): {_trunc(x.get('hypothesis'), 160)}"
            for x in (d.get("pim_reasons") or [])) or "—"
        L.append(f"| `{sid}` | {nec_row.get('grade')} | "
                 f"{d['pim_called']}({d.get('pim_proactive_call_count')}/"
                 f"{d.get('pim_passive_call_count')}) | "
                 f"{d.get('pim_call_count', 0)} | {_cell(reasons, 260)} |\n")

    L.append("\n### 5.4 成本、token、重试、截断与耗时\n")
    L.append("| 指标 | A | B | C | D | C→D |\n|---|---:|---:|---:|---:|---:|\n")
    cost_keys = [
        ("expert_calls_total", "专家实际调用总数"),
        ("expert_calls_mean", "专家调用均值"),
        ("model_turns_total", "模型轮次总数"),
        ("model_turns_mean", "模型轮次均值"),
        ("format_retries_total", "格式重试"),
        ("truncated_calls_total", "截断调用"),
        ("protocol_violations_total", "协议违规"),
        ("input_tokens_total", "输入 token 合计"),
        ("generated_tokens_total", "输出 token 合计"),
        ("end_to_end_elapsed_s_mean", "端到端耗时均值(s)"),
        ("end_to_end_elapsed_s_p95", "端到端 P95(s)"),
        ("investigation_elapsed_s_mean", "调查耗时均值(s)"),
        ("synthesis_elapsed_s_mean", "synthesis 耗时均值(s)"),
        ("peak_vram_gb_max", "峰值显存(GB)"),
    ]
    for key, label in cost_keys:
        vals = [costs[a].get(key) for a in arms]
        L.append(f"| {label} | {fnum(vals[0])} | {fnum(vals[1])} | "
                 f"{fnum(vals[2])} | {fnum(vals[3])} | "
                 f"{_fmt_delta(_delta(vals[2], vals[3]))} |\n")
    L.append(f"\n- D 阶段轮次={d_cost.get('phase_turns_total')}，"
             f"阶段 tokens=`{json.dumps(d_cost.get('phase_model_tokens'), ensure_ascii=False)}`。\n")
    L.append(f"- D 状态一致 {protocol_audit['state_consistent']}/16；协议违规 "
             f"{protocol_audit['protocol_violations_total']}；提前 verdict "
             f"{protocol_audit['early_verdict_protocol_violations']}；正式阶段调用/重复 finish 拒绝 "
             f"{protocol_audit['verdict_phase_call_refusals']}/"
             f"{protocol_audit['verdict_phase_finish_refusals']}；预算耗尽 "
             f"{len(protocol_audit['budget_exhausted_samples'])}/16；重复调用跳过请求 "
             f"{protocol_audit['duplicate_skipped_call_requests']}"
             f"（{protocol_audit['duplicate_skipped_samples']}）；"
             f"快照节点 {json.dumps(protocol_audit['snapshot_node_counts'], ensure_ascii=False)}。\n\n")

    # 6. Per-image table.
    L.append("## 6. 16 张逐图调用路径、首调/停止、PIM、采纳摘要与四组裁决\n")
    L.append("说明：完整原始对话见 `analysis/cases.json` 及各 `runs/*/traces`；"
             "逐图完整字段见 `analysis/per_image_16.json/csv`；"
             "逐候选采纳见 `analysis/candidate_adoption_table.csv/json`。\n\n")
    L.append("| 样本 | GT | A 裁决/顺序 | B 裁决/顺序 | C 裁决/顺序 | D 裁决/顺序 | D 首调 | D 首次finish前 | D PIM | D LAST CHECK |\n")
    L.append("|---|---|---|---|---|---|---|---|---|---|\n")
    for item in per_image:
        a, b, c, d = item["A"], item["B"], item["C"], item["D"]
        gt = f"{item['label']}/{item['local_truth']}"
        def _v(x):
            return f"{x['verdict']}/{x['local_manipulation']} [{'→'.join(x.get('executed_order') or []) or '—'}]"
        pim = f"{d.get('pim_called')}({d.get('pim_proactive_call_count')}/{d.get('pim_passive_call_count')})"
        L.append(f"| `{item['sample_id']}` | {gt} | {_v(a)} | {_v(b)} | {_v(c)} | "
                 f"{_v(d)} | {d.get('first_tool')} | "
                 f"{_cell('→'.join(d.get('first_finish_pre_order') or []) or '—')} | "
                 f"{pim} | {_cell(d.get('last_check_summary') or '—', 160)} |\n")
    L.append("\n### 6.1 D 组逐图采纳摘要与最终裁决\n")
    L.append("| 样本 | 编辑 | 强TruFor(采纳/未采纳) | 否决分类 | 双专家同区(采纳) | PIM新候选(采纳/定位改善) | PIM未确认降级疑点 | 误引用疑点 | 低PROBE冲突 | 最终 D |\n")
    L.append("|---|---|---|---|---|---|---|---|---|---|\n")
    for sid in order:
        d = by_d[sid]
        rej = d.get("strong_trufor_rejection_classes_15151") or {}
        L.append(f"| `{sid}` | {bool(sample_by_id[sid].get('mask_path'))} | "
                 f"{d.get('has_strong_trufor_candidate_15151')}"
                 f"({d.get('strong_trufor_adopted_count_15151')}/"
                 f"{d.get('strong_trufor_not_adopted_count_15151')}) | "
                 f"{_cell(rej or '—', 120)} | "
                 f"{d.get('dual_same_region_count_15151')}"
                 f"({d.get('dual_same_region_adopted_count_15151')}) | "
                 f"{d.get('pim_new_candidate_count_15151')}"
                 f"({d.get('pim_new_candidate_adopted_count_15151')}/"
                 f"{d.get('pim_localization_improved_count_15151')}) | "
                 f"{bool(d.get('pim_nonconfirmation_downgrade_suspect_15151'))} | "
                 f"{d.get('misreference_suspect_count_15151')} | "
                 f"{bool(d.get('low_probe_conflict_wording_15151'))} | "
                 f"{d.get('verdict')}/{d.get('local_manipulation')} |\n")
    L.append("\n### 6.2 逐图裁决变化（A→B→C→D）\n")
    for item in per_image:
        a, b, c, d = item["A"], item["B"], item["C"], item["D"]
        seq = f"{a['verdict']}/{a['local_manipulation']} → {b['verdict']}/{b['local_manipulation']} → {c['verdict']}/{c['local_manipulation']} → {d['verdict']}/{d['local_manipulation']}"
        corr = (f"总✓ {a.get('overall_correct')}/{b.get('overall_correct')}/"
                f"{c.get('overall_correct')}/{d.get('overall_correct')}，"
                f"局✓ {a.get('local_correct')}/{b.get('local_correct')}/"
                f"{c.get('local_correct')}/{d.get('local_correct')}")
        L.append(f"- `{item['sample_id']}`（GT {item['label']}/{item['local_truth']}）：{seq}；{corr}\n")
    L.append("\n### 6.3 D 组逐图首轮字段、finish 理由与 PIM 摘要\n")
    L.append("| 样本 | 必要性 | Suspected Region | Suspected Anomalies | D 首次 finish 理由（截断） | 最终 D |\n")
    L.append("|---|---|---|---|---|---|\n")
    for item in per_image:
        d = item["D"]
        L.append(f"| `{item['sample_id']}` | {item['rating_14148']['necessity'].get('grade')} | "
                 f"{_cell((d.get('suspected_region_info') or {}).get('raw'), 120)} | "
                 f"{_cell((d.get('suspected_anomalies_info') or {}).get('raw'), 160)} | "
                 f"{_cell(d.get('first_finish_reason'), 240)} | "
                 f"{d.get('verdict')}/{d.get('local_manipulation')} |\n")
    L.append("\n")

    # 7. Focus cases raw.
    L.append("## 7. 重点案例与典型原始模型输出\n")
    case_by_id = {c["sample_id"]: c for c in cases}
    for sid in FOCUS_IDS:
        if sid in case_by_id:
            L.extend(_focus_case_report(case_by_id[sid], FOCUS_REASONS[sid]))
    for case in cases:
        if case["sample_id"] in FOCUS_IDS:
            continue
        L.extend(_focus_case_report(
            case, case.get("reason") or "C→D 变化样本"))

    # 8. Assessment.
    L.append("\n## 8. 综合评价与边界\n")
    L.append("### 8.1 数值变化摘要\n")
    L.append(
        f"- 判断：总体判对 A {a_met['overall_correct']}/B {b_met['overall_correct']}/"
        f"C {c_met['overall_correct']}/D {d_met['overall_correct']}（/16）；"
        f"真图 FP A {a_met['real_fp']}/B {b_met['real_fp']}/C {c_met['real_fp']}/"
        f"D {d_met['real_fp']}（/4）；总体弃权 A {a_met['overall_abstain']}/"
        f"B {b_met['overall_abstain']}/C {c_met['overall_abstain']}/"
        f"D {d_met['overall_abstain']}；局部正确 A {a_met['local_correct']}/"
        f"B {b_met['local_correct']}/C {c_met['local_correct']}/"
        f"D {d_met['local_correct']}；局部 Tampered 检出 A "
        f"{a_met['local_tampered_detected_edited']}/B "
        f"{b_met['local_tampered_detected_edited']}/C "
        f"{c_met['local_tampered_detected_edited']}/D "
        f"{d_met['local_tampered_detected_edited']}（/8）；未编辑局部 FP A "
        f"{a_met['local_fp_unedited']}/B {b_met['local_fp_unedited']}/C "
        f"{c_met['local_fp_unedited']}/D {d_met['local_fp_unedited']}（/8）；"
        f"both A {a_met['both_correct']}/B {b_met['both_correct']}/C "
        f"{c_met['both_correct']}/D {d_met['both_correct']}；mask-bbox IoU A "
        f"{fnum(a_met['iou_bbox_mean_edited'])}/B "
        f"{fnum(b_met['iou_bbox_mean_edited'])}/C "
        f"{fnum(c_met['iou_bbox_mean_edited'])}/D "
        f"{fnum(d_met['iou_bbox_mean_edited'])}；mask-pixel IoU A "
        f"{fnum(a_met['iou_pixel_mean_edited'])}/B "
        f"{fnum(b_met['iou_pixel_mean_edited'])}/C "
        f"{fnum(c_met['iou_pixel_mean_edited'])}/D "
        f"{fnum(d_met['iou_pixel_mean_edited'])}。\n")
    L.append(
        f"- 局部证据采纳（D）：强 TruFor 候选样本 "
        f"{adoption_metrics['D']['strong_trufor_samples']['total']} 个"
        f"（编辑 {adoption_metrics['D']['strong_trufor_samples']['edited']}/"
        f"未编辑 {adoption_metrics['D']['strong_trufor_samples']['unedited']}），"
        f"其中被采纳样本 "
        f"{adoption_metrics['D']['strong_trufor_adopted_samples']['total']} 个"
        f"（编辑 {adoption_metrics['D']['strong_trufor_adopted_samples']['edited']}/"
        f"未编辑 {adoption_metrics['D']['strong_trufor_adopted_samples']['unedited']}），"
        f"未采纳样本 "
        f"{adoption_metrics['D']['strong_trufor_not_adopted_samples']['total']} 个"
        f"（编辑 {adoption_metrics['D']['strong_trufor_not_adopted_samples']['edited']}/"
        f"未编辑 {adoption_metrics['D']['strong_trufor_not_adopted_samples']['unedited']}）；"
        f"未采纳原因分类 {adoption_metrics['D']['strong_trufor_rejection_class_counts']}。"
        f"双专家同区候选 {adoption_metrics['D']['dual_same_region_candidates']} 个"
        f"（采纳 {adoption_metrics['D']['dual_same_region_adopted']}）；"
        f"PIM 新/重定位候选 {adoption_metrics['D']['pim_new_candidate_events']} 个"
        f"（采纳 {adoption_metrics['D']['pim_new_candidate_adopted']}，"
        f"未采纳 {adoption_metrics['D']['pim_new_candidate_not_adopted']}，"
        f"定位改善 {adoption_metrics['D']['pim_localization_improved']}）；"
        f"PIM 未确认降级疑点 {adoption_metrics['D']['pim_nonconfirmation_downgrade_suspects']} 个；"
        f"误引用疑点样本 {adoption_metrics['D']['misreference_suspect_samples']} 个/"
        f"{adoption_metrics['D']['misreference_suspect_events']} 句；"
        f"低 PROBE 冲突措辞样本 "
        f"{adoption_metrics['D']['low_probe_conflict_wording_samples']} 个"
        f"（低 PROBE+局部 Tampered 且写冲突 "
        f"{adoption_metrics['D']['low_probe_local_tampered_conflict_samples']} 个）。\n")
    L.append(
        f"- 保留收益（D）：首调分布 {d_ext['first_tool_distribution']}；"
        f"首裁前两维均已测 C {autonomy['C']['first_verdict_both_measured']}/16 → "
        f"D {autonomy['D']['first_verdict_both_measured']}/16；"
        f"首裁前≥2专家 C {autonomy['C']['first_verdict_ge2_experts']}/16 → "
        f"D {autonomy['D']['first_verdict_ge2_experts']}/16；"
        f"主动补测 C {autonomy['C']['investigation_stage_autonomous_retests_total']} → "
        f"D {autonomy['D']['investigation_stage_autonomous_retests_total']} 次；"
        f"LAST CHECK 返回调查 C "
        f"{autonomy['C']['last_check_returns_to_investigation_total']} → "
        f"D {autonomy['D']['last_check_returns_to_investigation_total']} 次；"
        f"专家调用 C {c_cost['expert_calls_total']} → D "
        f"{d_cost['expert_calls_total']}；PIM 样本 C {c_ext['pim_called_n']}/16 → "
        f"D {d_ext['pim_called_n']}/16；格式重试 C "
        f"{c_cost['format_retries_total']} → D {d_cost['format_retries_total']}；"
        f"截断 C {c_cost['truncated_calls_total']} → D "
        f"{d_cost['truncated_calls_total']}。\n")
    L.append(
        f"- 统一新口径文字-动作审计：B/C/D 五类计数 "
        f"B={unified_audit['B']['counts']}（总 "
        f"{unified_audit['B']['total_events']}），"
        f"C={unified_audit['C']['counts']}（总 "
        f"{unified_audit['C']['total_events']}），"
        f"D={unified_audit['D']['counts']}（总 "
        f"{unified_audit['D']['total_events']}）。\n")
    L.append("\n### 8.2 C→D 逐图裁决与正确性变化\n")
    changed_cd = []
    for item in per_image:
        c, d = item["C"], item["D"]
        if (c["verdict"], c["local_manipulation"]) != (
                d["verdict"], d["local_manipulation"]) or \
                c["overall_correct"] != d["overall_correct"] or \
                c["local_correct"] != d["local_correct"]:
            changed_cd.append(item)
    if not changed_cd:
        L.append("- C→D 无裁决/正确性变化样本。\n")
    for item in changed_cd:
        c, d = item["C"], item["D"]
        L.append(
            f"- `{item['sample_id']}`（GT {item['label']}/{item['local_truth']}）："
            f"`{c['verdict']}/{c['local_manipulation']}`"
            f"[总✓={c['overall_correct']},局✓={c['local_correct']}] → "
            f"`{d['verdict']}/{d['local_manipulation']}`"
            f"[总✓={d['overall_correct']},局✓={d['local_correct']}]；"
            f"顺序 `{'→'.join(c.get('executed_order') or []) or '—'}` → "
            f"`{'→'.join(d.get('executed_order') or []) or '—'}`；"
            f"D 采纳摘要：强TruFor {d.get('strong_trufor_adopted_count_15151')}/"
            f"{d.get('strong_trufor_not_adopted_count_15151')}，"
            f"否决类={d.get('strong_trufor_rejection_classes_15151')}，"
            f"双专家同区 {d.get('dual_same_region_adopted_count_15151')}/"
            f"{d.get('dual_same_region_count_15151')}，PIM事件 "
            f"{d.get('pim_new_candidate_count_15151')}"
            f"(采纳{d.get('pim_new_candidate_adopted_count_15151')},"
            f"定位改善{d.get('pim_localization_improved_count_15151')})。\n")
    L.append("\n### 8.3 重点案例与采纳/审计专题摘要（D）\n")
    for sid in FOCUS_IDS:
        if sid not in by_d:
            continue
        d = by_d[sid]
        c = by_c[sid]
        rej = d.get("strong_trufor_rejection_classes_15151") or {}
        L.append(
            f"- `{sid}`：C `{c.get('verdict')}/{c.get('local_manipulation')}` → "
            f"D `{d.get('verdict')}/{d.get('local_manipulation')}`"
            f"（总✓ {c.get('overall_correct')}→{d.get('overall_correct')}，"
            f"局✓ {c.get('local_correct')}→{d.get('local_correct')}）；"
            f"D 调用 `{'→'.join(d.get('executed_order') or []) or '—'}`；"
            f"强 TruFor 采纳/未采纳 {d.get('strong_trufor_adopted_count_15151')}/"
            f"{d.get('strong_trufor_not_adopted_count_15151')}"
            f"（否决类 {rej or '—'}）；"
            f"PIM 新候选 {d.get('pim_new_candidate_count_15151')}"
            f"(采纳{d.get('pim_new_candidate_adopted_count_15151')},"
            f"定位改善{d.get('pim_localization_improved_count_15151')})；"
            f"PIM未确认降级疑点 "
            f"{bool(d.get('pim_nonconfirmation_downgrade_suspect_15151'))}；"
            f"误引用疑点 {d.get('misreference_suspect_count_15151')}；"
            f"低PROBE冲突措辞 {bool(d.get('low_probe_conflict_wording_15151'))}；"
            f"D 审计 strict/planning "
            f"{d.get('text_action_strict_contradictions')}/"
            f"{d.get('text_action_planning_mismatches')}。\n")
    L.append("\n### 8.4 总体评价、典型改善/退化与建议\n")
    L.append(
        "- **局部证据采纳与融合明显改善。** 按 bbox/候选ID 实际采纳口径，强 TruFor 候选采纳 "
        f"B {adoption_metrics['B']['strong_trufor_candidates_adopted']}/"
        f"{adoption_metrics['B']['strong_trufor_candidates_total']}、"
        f"C {adoption_metrics['C']['strong_trufor_candidates_adopted']}/"
        f"{adoption_metrics['C']['strong_trufor_candidates_total']} → "
        f"D {adoption_metrics['D']['strong_trufor_candidates_adopted']}/"
        f"{adoption_metrics['D']['strong_trufor_candidates_total']}；"
        f"强 TruFor 因仅自然外观/无可见痕迹被否决 B "
        f"{adoption_metrics['B']['strong_trufor_rejection_class_counts'].get('natural_or_no_visible_trace_only',0)}、"
        f"C {adoption_metrics['C']['strong_trufor_rejection_class_counts'].get('natural_or_no_visible_trace_only',0)} → "
        f"D {adoption_metrics['D']['strong_trufor_rejection_class_counts'].get('natural_or_no_visible_trace_only',0)}；"
        f"双专家有效同区候选采纳 B {adoption_metrics['B']['dual_same_region_adopted']}/"
        f"{adoption_metrics['B']['dual_same_region_candidates']}、"
        f"C {adoption_metrics['C']['dual_same_region_adopted']}/"
        f"{adoption_metrics['C']['dual_same_region_candidates']} → "
        f"D {adoption_metrics['D']['dual_same_region_adopted']}/"
        f"{adoption_metrics['D']['dual_same_region_candidates']}。"
        "典型：`44747` 由 Fake/Uncertain→Fake/Tampered（TruFor c1 0.903/0.814 与 PIM c1 0.918 同区，"
        "不再因肉眼无可见编辑痕迹否决）；`026 edited` 由 Fake/Uncertain→Fake/Tampered，"
        "正确用右下角“Imagen”水印作为具体同区反证排除强候选 c2，同时保留鸟形区域的局部编辑判断；"
        "局部 Tampered 检出 2/8→4/8，mask-bbox/pixel IoU .1288/.1014→.3005/.2410（恢复至接近 B 的 .3097/.2512）。\n")
    L.append(
        "- **但存在明确退化/遗留问题，整体质量未超 B/C 基线。** 总体判对 14→13（0824 由 Real/Not tampered "
        "变为 Uncertain/Uncertain：首调从 PROBE 改为 TruFor，未测整体且局部证据冲突，并出现一次重复 PIM 请求被跳过）；"
        "局部正确 6→5（收益 44747/026 edited，损失 024 original/0824/Midjourney 303）。"
        "`024 original` 由 Fake/Not tampered→Fake/Uncertain：强 TruFor c2（0.762/0.922）与 PIM 0.687 同区，"
        "但模型称“无具体可见结构解释”而未识别真实 Imagen 水印，也未按强候选规则采纳；"
        "`Midjourney 303` 仅调用 PROBE、两次 finish 均未测局部（新审计 2 条 continue-needed）而变 Uncertain。"
        "未编辑局部 FP 仍 2/8：`026 original` 与 `SD15` 仍误报 Tampered，其中 `026 original` 把实际水印区域强候选"
        "（TruFor 0.889/0.656 + PIM 0.818）采纳为编辑，说明“实际结构匹配”仍不稳定；"
        "`SD15` 则由强 TruFor 候选（0.776/0.650）按新规则直接采纳造成 FP（C 已有 FP，D 未改善）。\n")
    L.append(
        "- **PIM 更准确定位仍未采纳；误差/误引用仍可见。** `67476` 的 PIM c2 扩展 bbox "
        "[43,127,930,889] 相对 TruFor c1 [51,313,566,573] GT mask 像素 IoU .592 vs .247（bbox 亦明显更好），"
        "但 PIM 响应 .850<.90、TruFor 可靠性 .414<.60，最终仍 Fake/Uncertain，定位改善未转化为局部 Tampered。"
        "严格离线分数/峰值审计在 D 发现 3 样本 3 句疑点：`024 edited` 把 TruFor 图级原始分 0.5006 当作局部响应"
        "（候选区域响应实为 .799/.788/.763）；`026 edited` 与 `55762` 将 PIM 峰值 .9725/.722 当作区域平均响应"
        "（候选 mean 实为 .806/.589）；C 也有 2 例（110 gecko、51724 edited）。"
        "PIM 未同区确认导致强 TruFor 降级 D 为 0（B1/C1）；低 PROBE 与局部 Tampered 冲突措辞 D 0（B1/C0），"
        "但 D 中 3aac 等低 PROBE 样本本身未进入局部 Tampered，0 计数不代表该方向已被充分验证。\n")
    L.append(
        "- **文字-动作审计新口径与工程稳定性。** 严格矛盾（①②③⑤）B 7 / C 8 / D 5；planning 不一致 B0/C1"
        "（0824 planning 写 PROBE 实调 TruFor）/D0。D 的 5 条严格事件均为“局部调查尚未测量/未测量”后 finish"
        "（44747、67476、SD15、Midjourney×2），无“明确无需调用却调用”“称已测未调用”“证据充分仍无新需求调用”；"
        "旧 §14.150 报告口径仅 B2/C0，新口径重算同一批记录 B7/C8，补出旧脚本漏检的 continue-needed 与未调用声明。"
        "工程侧 D 16/16 完成、0 failures、0 校验失败/标签冲突、synthesis 16/16、格式重试/截断 0/0，"
        f"专家调用 C {c_cost['expert_calls_total']}→D {d_cost['expert_calls_total']}、轮次 "
        f"{c_cost['model_turns_total']}→{d_cost['model_turns_total']}、输入/输出 token "
        f"{c_cost['input_tokens_total']:,}/{c_cost['generated_tokens_total']:,} → "
        f"{d_cost['input_tokens_total']:,}/{d_cost['generated_tokens_total']:,}、端到端均值/P95 "
        f"{c_cost['end_to_end_elapsed_s_mean']}/{c_cost['end_to_end_elapsed_s_p95']} → "
        f"{d_cost['end_to_end_elapsed_s_mean']}/{d_cost['end_to_end_elapsed_s_p95']} s；"
        "保留收益：明确局部疑点4张局部首调 3/4→4/4，首裁前≥2专家 6→11，主动补测 9→16，"
        "LAST CHECK 返回 12→6，单/双/三专家 1/4/11→1/6/9，PIM 调用 14→14；"
        "清晰局部疑点局部首调改善的代价是 0824 等非清晰样本也更容易首调 TruFor/PIM。\n")
    L.append(
        "- **结论与建议：** D 在“强/双专家局部证据采纳、自然外观不再否决强证据、正式裁决证据关系、"
        "停止/成本与审计口径”上有可验证改善，但 16 图总体/局部正确率下降、未编辑局部 FP 未降、"
        "水印识别与图级/峰值引用仍不稳定、PIM 更准确扩展定位仍未采纳；本轮完成后停止等待审核，"
        "不建议据此直接扩剩余44或合并 main。下一轮若继续，应聚焦具体可见结构（尤其水印/logo）的验证与排除一致性、"
        "禁止把图级分数/峰值写成区域响应、以及局部未测 finish 的覆盖/停止修正，再考虑扩量；本轮未改首调/停止/"
        "权限/预算/阈值/专家/提取/快判/synthesis，也未新增控制器拦截或自动改判。\n")
    L.append("- 边界：本轮只改收到局部专家证据后的深判解读/正式裁决证据关系提示、"
             "证据包 deep-only 说明与离线审计脚本；未改 §14.150 首调/停止/状态/权限/LAST CHECK/"
             "预算、专家模型/阈值/候选提取、控制器拦截或标签校验、快判、独立 synthesis。"
             "审计只做离线统计，未添加任何运行时拦截、重试或自动改判。未扩展剩余 44 张、"
             "未合并 main、未开展 SFT 或 200 图复测。\n")
    L.append("- 逐图完整原始 MLLM 输出、LAST CHECK 反馈、专家证据摘要："
             "`analysis/cases.json`；逐图字段：`analysis/per_image_16.json`、"
             "`analysis/per_image_16.csv`；逐候选采纳："
             "`analysis/candidate_adoption_table.csv/json`；"
             "采纳原始片段：`analysis/adoption_cases.json`；"
             "修改前后提示原文：`analysis/prompts/` 与 `analysis/evidence_*.txt`；"
             "提示/证据包统计：`analysis/prompt_comparison.json`、"
             "`analysis/evidence_pack_comparison.json`。\n")

    report = "".join(L)
    (OUT / "report.md").write_text(report, encoding="utf-8")

    # Compact cases.md.
    CM = ["# §14.151 重点案例摘要（完整原始输出见 cases.json）\n"]
    for case in cases:
        sid = case["sample_id"]
        if sid not in FOCUS_IDS and not case.get("reason", "").startswith("C→D"):
            continue
        CM.append(f"\n## `{sid}`\n")
        CM.append(f"- 重点：{case.get('reason')}\n")
        for arm in ("A", "B", "C", "D"):
            a = case[f"arm_{arm}"]
            CM.append(f"- {arm}：`{a.get('verdict')}/{a.get('local_manipulation')}`，"
                      f"顺序 `{'→'.join(a.get('executed_order') or []) or '—'}`，"
                      f"首次finish前 `{'→'.join(a.get('first_finish_pre_order') or []) or '—'}`，"
                      f"首调 `{a.get('first_tool')}`\n")
        adp = (case.get("analysis_D") or {}).get("adoption") or {}
        CM.append(f"- D 采纳：强TruFor={adp.get('has_strong_trufor_candidate')}"
                  f"({adp.get('strong_trufor_adopted_count')}/"
                  f"{adp.get('strong_trufor_not_adopted_count')})，"
                  f"否决类={adp.get('strong_trufor_rejection_classes')}，"
                  f"双专家同区={adp.get('dual_same_region_count')}"
                  f"({adp.get('dual_same_region_adopted_count')})，"
                  f"PIM事件={len(adp.get('pim_candidate_events') or [])}，"
                  f"PIM未确认降级疑点="
                  f"{len(adp.get('pim_nonconfirmation_details') or [])}，"
                  f"误引用疑点={(adp.get('misreference') or {}).get('suspect_count')}，"
                  f"低PROBE冲突="
                  f"{(adp.get('low_probe') or {}).get('low_probe_conflict_wording')}\n")
        CM.append(f"- D 首次 finish：{_trunc(case['arm_D'].get('first_finish_raw_output'), 1400)}\n")
        CM.append(f"- D 最终正式裁决（截断）：{_trunc(case['arm_D'].get('final_output_text'), 1800)}\n")
    (OUT / "cases.md").write_text("".join(CM), encoding="utf-8")
    return s_151
