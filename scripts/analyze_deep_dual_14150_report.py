#!/usr/bin/env python3
"""Render §14.150 summary/report/cases markdown from computed metrics."""
from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
B_DIR = ROOT / "sft_data/deep_dual_investigation_14147_20261218"
C_DIR = ROOT / "sft_data/deep_dual_investigation_14150_20261219"
OUT = C_DIR / "analysis"

FOCUS_IDS = [
    "autosplice__44747__edited",
    "autosplice__67476__edited",
    "mnw__Real__DIV2K_valid_HR__0858__q95",
    "columbia__canonxt_kodakdcs330_sub_19__edited",
    "autosplice__51724__authentic",
    "autosplice__51724__edited",
    "eb_gen_024_cat__edited",
    "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95",
    "mnw__Real__DIV2K_valid_HR__0824__q95",
    "eb_gen_026_bird__original",
    "eb_gen_026_bird__edited",
]
FOCUS_REASONS = {
    "autosplice__44747__edited": "强 TruFor 高可靠能否直接采纳并结束，避免低价值补测",
    "autosplice__67476__edited": "响应明显但可靠性不足，是否保留合理 PIM 复核",
    "mnw__Real__DIV2K_valid_HR__0858__q95": "低图级异常、无明确局部疑点，能否避免低价值补测",
    "columbia__canonxt_kodakdcs330_sub_19__edited": "保留局部专家首调与合理单专家结案",
    "autosplice__51724__authentic": "明确局部疑点是否优先局部专家、Suspected Region 是否一致",
    "autosplice__51724__edited": "文字判断与工具动作一致性（历史“无需调用 PIM”却调用）",
    "eb_gen_024_cat__edited": "明确局部疑点是否优先局部专家及局部判断/定位",
    "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95": "明确局部疑点是否优先局部专家及真图局部误报",
    "mnw__Real__DIV2K_valid_HR__0824__q95": "减少复核是否导致新误判/漏检",
    "eb_gen_026_bird__original": "减少 PIM 复核是否导致新误判/漏检（original）",
    "eb_gen_026_bird__edited": "减少 PIM 复核是否导致新误判/漏检（edited）",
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


def _pct(num, den):
    return pct(num, den)


def pct(num, den):
    if not den:
        return "—"
    return f"{num}/{den}={num / den * 100:.1f}%"


def md_table(headers: List[str], rows: List[List[Any]]) -> str:
    lines = ["| " + " | ".join(str(h) for h in headers) + " |",
             "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        lines.append("| " + " | ".join(
            str(x).replace("|", "\\|").replace("\n", " ") for x in r) + " |")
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


def _json_safe(v):
    if v is None:
        return ""
    if isinstance(v, (dict, list)):
        return json.dumps(v, ensure_ascii=False)
    return v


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


def _ratio(num, den):
    return round(num / den, 4) if den else None


def _raw_turn(trace: dict, turn: Any) -> Optional[str]:
    calls = ((trace.get("metadata") or {}).get("model_calls") or [])
    cand = [c for c in calls if c.get("turn") == turn]
    if not cand:
        return None
    valid = [c for c in cand if c.get("valid")]
    return (valid[-1] if valid else cand[-1]).get("raw_output")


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
            m2 = re.search(rf"{re.escape(other)}\s*[:：]\s*", text[m.end():], re.I)
            if m2:
                end = min(end, m.end() + m2.start())
        val = text[m.end():end]
        if key != "Tool Target & Hypothesis":
            val = re.split(r"</planning>|</reasoning>|<call_|</call_|<\|", val, maxsplit=1)[0]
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
             f"（{_cell(case.get('rating_14148',{}).get('necessity',{}).get('basis'), 300)}）；"
             f"首调分诊=`{case.get('rating_14148',{}).get('first_call',{}).get('triage')}`"
             f"（{_cell(case.get('rating_14148',{}).get('first_call',{}).get('judgment'), 200)}）。\n")
    for arm in ("A", "B", "C"):
        a = case[f"arm_{arm}"]
        L.append(
            f"- **{arm}**：最终 `{a.get('verdict')}/{a.get('local_manipulation')}`"
            f"（总体✓={a.get('overall_correct')}，局部✓={a.get('local_correct')}，"
            f"both✓={a.get('both_correct')}）；调用顺序 `{'→'.join(a.get('executed_order') or []) or '—'}`；"
            f"首调 `{a.get('first_tool')}`；专家调用/模型轮次 "
            f"{a['counts'].get('expert_calls')}/{a['counts'].get('model_turns')}；"
            f"首次 finish 前 `{'→'.join(a.get('first_finish_pre_order') or []) or '—'}`；"
            f"首次正式裁决 `{a['first_formal_verdict'].get('overall')}/"
            f"{a['first_formal_verdict'].get('local')}`；"
            f"LAST CHECK：`{_cell(a.get('last_check_summary') or '—', 200)}`。\n")
    c = case["arm_C"]
    ac = case.get("analysis_C") or {}
    bc = case.get("analysis_B") or {}
    L.append(f"- **C 首轮 planning 字段**：Suspected Region=`{_cell(ac.get('suspected_region_info', {}).get('raw'), 200)}`"
             f"（{ac.get('suspected_region_info', {}).get('kind')}）；"
             f"Suspected Anomalies=`{_cell(ac.get('suspected_anomalies_info', {}).get('raw'), 260)}`"
             f"（{ac.get('suspected_anomalies_info', {}).get('kind')}）；"
             f"一致性=`{ac.get('suspected_region_consistency')}`；"
             f"首调理由/动作=`{ac.get('first_call_reason_state')}`。\n")
    if bc:
        L.append(f"- **B 首轮 planning 字段**：Suspected Region=`{_cell(bc.get('suspected_region_info', {}).get('raw'), 200)}`"
                 f"；Suspected Anomalies=`{_cell(bc.get('suspected_anomalies_info', {}).get('raw'), 260)}`"
                 f"；一致性=`{bc.get('suspected_region_consistency')}`；"
                 f"首调理由/动作=`{bc.get('first_call_reason_state')}`。\n")
    L.append("\n**C 组首调原始输出（第1位专家调用轮）**\n```text\n")
    crs = c.get("call_rationales") or []
    if crs:
        L.append(_trunc(crs[0].get("raw_output"), 2200))
    else:
        L.append("（无）")
    L.append("\n```\n")
    L.append("\n**C 组首次 finish 原始输出（调查停止理由）**\n```text\n")
    L.append(_trunc(c.get("first_finish_raw_output"), 2800) or "（无）")
    L.append("\n```\n")
    L.append("\n**C 组后续调用依据（各 expert_call 的 Tool Target & Hypothesis；原文见 cases.json）**\n")
    for cr in crs[1:]:
        raw_cr = cr.get("raw_output") or ""
        f_cr = parse_planning_fields_simple(raw_cr)
        hyp = f_cr.get("Tool Target & Hypothesis") or _trunc(raw_cr, 500)
        L.append(f"- turn {cr.get('turn')} tool=`{cr.get('tool')}` "
                 f"context={cr.get('context')} outcome={cr.get('call_outcome')}："
                 f"{_cell(hyp, 650)}\n")
    L.append("\n**C 组 PIM 调用理由（逐次）**\n")
    pims = ac.get("pim_calls_detail") or []
    if not pims:
        L.append("- 未调用 PIM。\n")
    for p in pims:
        L.append(f"- turn {p.get('turn')} timing={p.get('timing')} "
                 f"context={p.get('context')}；Suspected Region="
                 f"`{_cell(p.get('region'), 160)}`；Hypothesis={_cell(p.get('hypothesis'), 650)}\n")
    L.append("\n**C 组 LAST CHECK 反馈（截断；完整见 cases.json）**\n")
    fbs = c.get("last_check_feedback_originals") or []
    if not fbs:
        L.append("- 无 LAST CHECK 反馈。\n")
    for fb in fbs:
        L.append(f"- round {fb.get('round_id')} turn {fb.get('turn')} "
                 f"mode={fb.get('permission_mode')} types={fb.get('review_types')} "
                 f"allowed_tools={fb.get('allowed_tools')}："
                 f"{_cell(fb.get('feedback_text'), 700)}\n")
    L.append("\n**C 组最终正式裁决原文（截断；完整见 cases.json）**\n```text\n")
    finals = [rt for rt in (c.get("raw_turns") or [])
              if rt.get("action_type") == "formal_verdict"]
    if finals:
        last = finals[-1]
        L.append(_trunc(last.get("raw_output"), 3000) or "（空）")
    else:
        L.append("（无）")
    L.append("\n```\n")
    L.append("\n**C 组专家证据摘要**\n```json\n")
    L.append(json.dumps(c.get("evidence") or [], ensure_ascii=False, indent=1))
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
    protocol_audit = data["protocol_audit"]
    prompt_comp = data["prompt_comp"]
    combined_meta = data["combined_meta"]
    run_metas = data["run_metas"]
    per_image = data["per_image"]
    cases = data["cases"]
    clear_rows = data["clear_rows"]
    clear_ids = data["clear_ids"]
    pim_cmp = data["pim_necessity_cmp"]
    nec = data["nec"]
    first = data["first"]
    by_a, by_b, by_c = data["by_a"], data["by_b"], data["by_c"]
    failures = data["failures"]
    nec_by_id = data["nec_by_id"]
    first_by_id = data["first_by_id"]
    contrib_by_id = data["contrib_by_id"]

    # ---- automated answers ----
    c_met, b_met, a_met = metrics["C"], metrics["B"], metrics["A"]
    c_auto, b_auto, a_auto = autonomy["C"], autonomy["B"], autonomy["A"]
    c_ex, b_ex, a_ex = extra_auto["C"], extra_auto["B"], extra_auto["A"]
    c_cost, b_cost, a_cost = costs["C"], costs["B"], costs["A"]
    c_ext, b_ext, a_ext = ext["C"], ext["B"], ext["A"]

    clear_c_local = sum(1 for x in clear_rows if x["C"]["first_tool"] in ("trufor", "pim"))
    clear_b_local = sum(1 for x in clear_rows if x["B"]["first_tool"] in ("trufor", "pim"))
    c_concrete_none = b_ext.get("concrete_anomaly_region_none_samples") or []
    c_concrete_none_vals = [x for x in c_concrete_none]
    b_concrete_none_vals = [x for x in (b_ext.get("concrete_anomaly_region_none_samples") or [])]
    c_pim_nec = {
        "A": pim_cmp["classes"]["A"],
        "B": pim_cmp["classes"]["B"],
        "C": pim_cmp["classes"]["C"],
        "D": pim_cmp["classes"]["D"],
    }
    c_strict_samples = c_ext.get("text_action_strict_contradiction_samples") or []
    b_strict_samples = b_ext.get("text_action_strict_contradiction_samples") or []
    c_plan_mismatch_samples = c_ext.get("text_action_planning_mismatch_samples") or []
    b_plan_mismatch_samples = b_ext.get("text_action_planning_mismatch_samples") or []
    s_15150 = {
        "schema": "deep_dual_investigation_14150_summary/1",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "n": 16,
        "arms": {
            "A": "§14.141 formal main (reused baseline_16)",
            "B": "§14.147 dual-target historical (reused records)",
            "C": "§14.150 optimized investigation decision policy (new pilot3+rest13)",
        },
        "prompt_comparison": {
            "deltas": prompt_comp.get("deltas"),
            "actual_user_request_before_matches_old": prompt_comp.get(
                "actual_user_request_before_matches_old"),
            "actual_user_request_after_matches_new": prompt_comp.get(
                "actual_user_request_after_matches_new"),
            "artifact_hashes": {
                "B": per_image[0]["B"].get("prompt_artifact_hashes"),
                "C": per_image[0]["C"].get("prompt_artifact_hashes"),
            },
        },
        "judgment": metrics,
        "autonomy": autonomy,
        "autonomy_extra": extra_auto,
        "cost": costs,
        "extended": ext,
        "deltas": deltas,
        "protocol_audit_C": protocol_audit,
        "clear_local_4": clear_rows,
        "pim_necessity_14148": pim_cmp,
        "first_call_summary": {
            "B_first_tool_distribution": b_ext["first_tool_distribution"],
            "C_first_tool_distribution": c_ext["first_tool_distribution"],
            "B_reason_state": b_ext["first_call_reason_state_distribution"],
            "C_reason_state": c_ext["first_call_reason_state_distribution"],
            "B_region_consistency": b_ext["suspected_region_consistency_distribution"],
            "C_region_consistency": c_ext["suspected_region_consistency_distribution"],
            "clear_local_4_B_local_first": clear_b_local,
            "clear_local_4_C_local_first": clear_c_local,
            "C_concrete_anomaly_region_none": c_concrete_none_vals,
            "B_concrete_anomaly_region_none": b_concrete_none_vals,
        },
        "text_action_summary": {
            "B_strict": b_ext["text_action_strict_contradictions_total"],
            "C_strict": c_ext["text_action_strict_contradictions_total"],
            "B_strict_samples": b_strict_samples,
            "C_strict_samples": c_strict_samples,
            "B_planning_mismatch": b_ext["text_action_planning_mismatches_total"],
            "C_planning_mismatch": c_ext["text_action_planning_mismatches_total"],
            "B_planning_mismatch_samples": b_plan_mismatch_samples,
            "C_planning_mismatch_samples": c_plan_mismatch_samples,
        },
        "cases_file": "analysis/cases.json",
        "per_image_file": "analysis/per_image_16.json",
    }
    (OUT / "summary.json").write_text(
        json.dumps(s_15150, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    L = []
    L.append("# §14.150 首调专家选择与停止调查策略优化实验（16图 A/B/C）\n")
    L.append(f"- 生成时间：{s_15150['created_at']}；分支 `codex/deep-investigation-state`。\n")
    L.append("- A = §14.141 正式 main 基线（复用 `baseline_16.json`）；"
             "B = §14.147 双目标历史结果（复用 `records.json`）；"
             "C = §14.150 优化版本新运行（pilot3 + rest13，均纳入正式统计）。\n")
    env = combined_meta.get("environment_rest13") or {}
    L.append(f"- 环境：GPU `{_cell(env.get('gpu'))}`；torch `{env.get('torch')}`，"
             f"CUDA `{env.get('cuda')}`，transformers `{env.get('transformers')}`；"
             f"cgroup limit `{_cell(env.get('cgroup_memory_limit'))}`；"
             f"model=Qwen3-VL-8B-Instruct @ `{combined_meta.get('model_revision')}`，"
             f"BF16/greedy/non-thinking，JPEG-q95，专家缓存，max_new_tokens=2048，"
             f"轮次预算9（6+3），专家预算5，LAST CHECK=true，"
             f"candidate_exclusion=true，separated_phases=true。\n")
    for item in run_metas:
        meta = item["meta"]
        L.append(f"- C 分段 `{item['dir']}`：{meta.get('started_at')} → "
                 f"{meta.get('finished_at')}，n={meta.get('n')}，"
                 f"failed={meta.get('failed')}，slice={meta.get('sample_slice')}；"
                 f"缓存 `{_cell(meta.get('cache_dir'))}`。\n")
    L.append(f"- C failures={len(failures)}；实际用户请求验证：B==旧请求? "
             f"{prompt_comp.get('actual_user_request_before_matches_old')}；"
             f"C==新版请求? {prompt_comp.get('actual_user_request_after_matches_new')}。\n\n")

    # 1. Prompt changes
    L.append("## 1. 修改前后实际提示与 token 对比\n")
    L.append("token 统计口径：`Qwen3-VL-8B-Instruct processor.tokenizer(text, add_special_tokens=False)` input_ids 长度；原文保存在 `analysis/prompts/`。\n\n")
    L.append("| 项目 | 修改前 chars/tokens/sha16 (B) | 修改后 chars/tokens/sha16 (C) | Δchars | Δtokens |\n")
    L.append("|---|---|---|---:|---:|\n")
    for name, d in (prompt_comp.get("deltas") or {}).items():
        L.append(f"| `{name}` | {d['chars_before']}/{d['tokens_before']}/`{d['sha16_before']}` | "
                 f"{d['chars_after']}/{d['tokens_after']}/`{d['sha16_after']}` | "
                 f"{d['chars_delta']:+d} | {_fmt_delta(d['tokens_delta'])} |\n")
    # base/formal hash preservation summary
    b_arts = per_image[0]["B"].get("prompt_artifact_hashes") or {}
    c_arts = per_image[0]["C"].get("prompt_artifact_hashes") or {}
    L.append("\n- 冻结/保留项核验：基础深判 `before_deep_prompt` B="
             f"`{(b_arts.get('before_deep_prompt') or {}).get('sha16')}` → C="
             f"`{(c_arts.get('before_deep_prompt') or {}).get('sha16')}`（应均为 "
             "`8270f418371e3fea`）；正式裁决 `formal_verdict_system_prompt` B="
             f"`{(b_arts.get('formal_verdict_system_prompt') or {}).get('sha16')}` → C="
             f"`{(c_arts.get('formal_verdict_system_prompt') or {}).get('sha16')}`（应均为 "
             "`2ceea5e43b445c2e`）；阶段切换 "
             f"`{(b_arts.get('phase_switch_formal_template') or {}).get('sha16')}` → "
             f"`{(c_arts.get('phase_switch_formal_template') or {}).get('sha16')}`；"
             "schema "
             f"`{(b_arts.get('verdict_schema_line') or {}).get('sha16')}` → "
             f"`{(c_arts.get('verdict_schema_line') or {}).get('sha16')}`。\n")
    L.append("- 调查系统提示实际变化：51,127 chars/10,617 tokens → 46,309 chars/9,785 tokens"
             "（Δchars −4,818，Δtokens −832，约 −7.8% tokens）；主要精简重复的 DEEP TASK/"
             "动作规则并把首调、停止、PIM 判断集中到调查阶段提示；正式裁决提示正文保持完全不变。\n")
    L.append("\n### 实际首轮用户请求（B旧 → C新）\n\n**B（旧）**\n```text\n")
    L.append(prompt_comp.get("actual_user_request_before_from_trace") or "")
    L.append("\n```\n\n**C（新）**\n```text\n")
    L.append(prompt_comp.get("actual_user_request_after_from_trace") or "")
    L.append("\n```\n\n")
    L.append("### LAST CHECK 返回模板（B旧 → C新）\n")
    L.append(f"- chars/tokens：{prompt_comp['items']['last_check_return_template_before']['chars']}/"
             f"{prompt_comp['items']['last_check_return_template_before']['tokens']} → "
             f"{prompt_comp['items']['last_check_return_template_after']['chars']}/"
             f"{prompt_comp['items']['last_check_return_template_after']['tokens']}。\n")
    L.append("\n")

    # 2. Judgment
    L.append("## 2. 判断质量（A/B/C）\n")
    L.append("| 指标 | A §14.141 main | B §14.147 dual | C §14.150 | B→C | A→C |\n")
    L.append("|---|---:|---:|---:|---:|---:|\n")
    jkeys = [
        ("overall_correct", "总体判对/16"),
        ("overall_abstain", "总体弃权/16"),
        ("real_fp", "真图 FP/4"),
        ("fake_detected", "Fake 检出/12"),
        ("real_abstain", "真图弃权/4"),
        ("fake_abstain", "Fake 弃权/12"),
        ("local_correct", "局部正确/16"),
        ("local_tampered_detected_edited", "编辑图局部 Tampered/8"),
        ("local_fp_unedited", "未编辑局部 FP/8"),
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
        vals = [metrics[a].get(key) for a in ("A", "B", "C")]
        L.append(f"| {label} | {fnum(vals[0])} | {fnum(vals[1])} | {fnum(vals[2])} | "
                 f"{_fmt_delta(_delta(vals[1], vals[2]))} | "
                 f"{_fmt_delta(_delta(vals[0], vals[2]))} |\n")
    L.append("\n### 最终裁决标签冲突、校验失败与 synthesis\n")
    L.append("| 项目 | A | B | C |\n|---|---:|---:|---:|\n")
    for key, label in (
            ("final_label_conflicts_n", "最终标签冲突（local Tampered 且 overall≠Fake）"),
            ("verdict_validation_failed_n", "verdict 校验失败/16"),
            ("verdict_validation_failed_samples", "校验失败样本")):
        if key.endswith("_samples"):
            vals = [len(ext[a].get(key) or []) for a in ("A", "B", "C")]
        else:
            vals = [ext[a].get(key) for a in ("A", "B", "C")]
        L.append(f"| {label} | {fnum(vals[0])} | {fnum(vals[1])} | {fnum(vals[2])} |\n")
    L.append(f"| synthesis 完成/16 | {costs['A']['synthesis_completed']} | "
             f"{costs['B']['synthesis_completed']} | {costs['C']['synthesis_completed']} |\n")
    L.append(f"\n- C 最终标签冲突样本：{ext['C'].get('final_label_conflict_samples')}；"
             f"校验失败样本：{ext['C'].get('verdict_validation_failed_samples')}；"
             f"synthesis 状态：{protocol_audit.get('synthesis_status_distribution')}；"
             f"状态一致 {protocol_audit.get('state_consistent')}/16，"
             f"冻结字段保持 {protocol_audit.get('frozen_fields_preserved')}/16，"
             f"证据链保持 {protocol_audit.get('evidence_chain_preserved')}/16。\n\n")

    # 3. Autonomy/stopping
    L.append("## 3. 自主调查与停止行为（A/B/C 核心 + B/C 新指标）\n")
    L.append("| 指标 | A | B | C | B→C |\n|---|---:|---:|---:|---:|\n")
    def row3(label, key, compute=None):
        vals = [compute(autonomy[a], extra_auto[a], costs[a], a) if compute
                else autonomy[a].get(key) for a in ("A", "B", "C")]
        L.append(f"| {label} | {fnum(vals[0])} | {fnum(vals[1])} | {fnum(vals[2])} | "
                 f"{_fmt_delta(_delta(vals[1], vals[2])) if not isinstance(vals[1], (str, list, dict)) else '—'} |\n")
    for key, label in (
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
    ):
        vals = [autonomy[a].get(key) for a in ("A", "B", "C")]
        L.append(f"| {label} | {fnum(vals[0])} | {fnum(vals[1])} | {fnum(vals[2])} | "
                 f"{_fmt_delta(_delta(vals[1], vals[2]))} |\n")
    for a in ("A", "B", "C"):
        pass
    L.append(f"| 最终单/双/三专家结案 | "
             f"{len(autonomy['A']['single_expert_samples'])}/"
             f"{len(autonomy['A']['double_expert_samples'])}/"
             f"{len(autonomy['A']['triple_expert_samples'])} | "
             f"{len(autonomy['B']['single_expert_samples'])}/"
             f"{len(autonomy['B']['double_expert_samples'])}/"
             f"{len(autonomy['B']['triple_expert_samples'])} | "
             f"{len(autonomy['C']['single_expert_samples'])}/"
             f"{len(autonomy['C']['double_expert_samples'])}/"
             f"{len(autonomy['C']['triple_expert_samples'])} | "
             f"{_fmt_delta(_delta(len(autonomy['B']['triple_expert_samples']), len(autonomy['C']['triple_expert_samples'])))} |\n")
    L.append(f"| 首位专家后立即 finish 样本 | — | {b_ex['first_expert_then_immediate_finish_count']} | "
             f"{c_ex['first_expert_then_immediate_finish_count']} | "
             f"{_fmt_delta(_delta(b_ex['first_expert_then_immediate_finish_count'], c_ex['first_expert_then_immediate_finish_count']))} |\n")
    L.append("\n### §14.150 新增停止/首调/动作指标（B vs C）\n")
    L.append("| 指标 | B | C | B→C |\n|---|---:|---:|---:|\n")
    for key, label in (
            ("first_call_reason_consistent_n", "首调理由与动作一致（consistent/unspecified）/16"),
            ("concrete_anomaly_region_none_samples", "具体异常却 Suspected Region=none 样本"),
            ("concrete_anomaly_with_region_samples", "具体异常且有对应区域样本"),
            ("pre_first_formal_calls_total", "首正式裁决前总调用次数"),
            ("pre_first_formal_ge2_calls_n", "首正式裁决前≥2专家调用样本"),
            ("first_finish_after_1_call_n", "首次 finish 在调用第1位专家后"),
            ("first_finish_after_2_calls_n", "首次 finish 在调用第2位专家后"),
            ("finish_events_after_1_call_total", "finish 事件在第1位专家后（全部finish）"),
            ("finish_events_after_2_call_total", "finish 事件在第2位专家后（全部finish）"),
            ("pim_proactive_samples", "主动 PIM 样本（首次LAST CHECK返回前）"),
            ("pim_proactive_calls_total", "主动 PIM 调用次数"),
            ("pim_passive_samples", "被动 PIM 样本（LAST CHECK返回后）"),
            ("pim_passive_calls_total", "被动 PIM 调用次数"),
            ("pim_first_call_samples", "首调 PIM 样本"),
            ("text_action_strict_contradictions_total", "严格文字-动作矛盾次数"),
            ("text_action_planning_mismatches_total", "planning目标与实际调用不一致次数"),
    ):
        vals = []
        for arm in ("B", "C"):
            v = ext[arm].get(key)
            vals.append(len(v) if isinstance(v, list) else v)
        L.append(f"| {label} | {fnum(vals[0])} | {fnum(vals[1])} | "
                 f"{_fmt_delta(_delta(vals[0], vals[1]))} |\n")
    L.append(f"\n- 首调分布：A={autonomy['A']['first_tool_distribution']}，"
             f"B={autonomy['B']['first_tool_distribution']}，"
             f"C={autonomy['C']['first_tool_distribution']}。\n")
    L.append(f"- 首次 finish 时已测专家数分布：B={autonomy['B']['initial_finish_measured_tool_count_distribution']}，"
             f"C={autonomy['C']['initial_finish_measured_tool_count_distribution']}；"
             f"全部 finish 前调用数分布：B={b_ext['finish_events_pre_call_distribution']}，"
             f"C={c_ext['finish_events_pre_call_distribution']}。\n")
    L.append(f"- 首裁前≥2专家连续调用样本：B {len(b_ext['pre_first_formal_ge2_calls_samples'])}/16，"
             f"C {len(c_ext['pre_first_formal_ge2_calls_samples'])}/16；"
             f"C 样本：{c_ext['pre_first_formal_ge2_calls_samples']}。\n")
    L.append(f"- 首次 finish 在调用第 1/2 位专家后（主动结束）："
             f"B {b_ext['first_finish_after_1_call_n']}/{b_ext['first_finish_after_2_calls_n']}，"
             f"C {c_ext['first_finish_after_1_call_n']}/{c_ext['first_finish_after_2_calls_n']}；"
             f"全部 finish 事件按调用第1/2位后计数：B "
             f"{b_ext['finish_events_after_1_call_total']}/{b_ext['finish_events_after_2_call_total']}，"
             f"C {c_ext['finish_events_after_1_call_total']}/{c_ext['finish_events_after_2_call_total']}。\n")
    L.append(f"- 调查阶段主动补测 vs LAST CHECK 后补测：B "
             f"{autonomy['B']['investigation_stage_autonomous_retests_total']} vs "
             f"{autonomy['B']['post_last_check_retests_total']} 次；C "
             f"{autonomy['C']['investigation_stage_autonomous_retests_total']} vs "
             f"{autonomy['C']['post_last_check_retests_total']} 次；"
             f"LAST CHECK 返回调查样本 B {b_ex['last_check_returns_samples']}/16 → "
             f"C {c_ex['last_check_returns_samples']}/16。\n")
    L.append(f"- 首裁前局部已测：A={autonomy['A']['first_verdict_local_measured']}/16，"
             f"B={autonomy['B']['first_verdict_local_measured']}/16，"
             f"C={autonomy['C']['first_verdict_local_measured']}/16；"
             f"C 局部未测确定分类：{autonomy['C']['first_verdict_unmeasured_definite_classes']}。\n\n")

    # 4. First call / region consistency
    L.append("## 4. 首调选择、Suspected Region 与规划-动作一致性\n")
    L.append("| 类别 | B | C |\n|---|---:|---:|\n")
    bcons = b_ext["suspected_region_consistency_distribution"]
    ccons = c_ext["suspected_region_consistency_distribution"]
    for k in sorted(set(bcons) | set(ccons)):
        L.append(f"| `{k}` | {bcons.get(k, 0)} | {ccons.get(k, 0)} |\n")
    L.append(f"\n- 具体异常但 Region=整图[0,0,1000,1000] 样本：B "
             f"{len(b_ext.get('concrete_anomaly_full_frame_region_samples') or [])}/16 → "
             f"C {len(c_ext.get('concrete_anomaly_full_frame_region_samples') or [])}/16"
             + (f"（C: {c_ext.get('concrete_anomaly_full_frame_region_samples')}）"
                if c_ext.get('concrete_anomaly_full_frame_region_samples') else "")
             + "。")
    L.append(f"\n- C 具体异常但 Region=none 样本：{c_ext['concrete_anomaly_region_none_samples']}；"
             f"B：{b_ext['concrete_anomaly_region_none_samples']}。\n")
    L.append(f"- 首调理由状态分布：B={b_ext['first_call_reason_state_distribution']}，"
             f"C={c_ext['first_call_reason_state_distribution']}；"
             f"不一致样本 B={b_ext['first_call_reason_inconsistent_samples']}，"
             f"C={c_ext['first_call_reason_inconsistent_samples']}。\n")
    L.append(f"- Visual Observation 文本也具体描述局部异常却 Region=none 样本："
             f"B {len(b_ext.get('visual_concrete_region_none_samples') or [])}/16 → "
             f"C {len(c_ext.get('visual_concrete_region_none_samples') or [])}/16"
             + (f"（C: {c_ext.get('visual_concrete_region_none_samples')}）"
                if c_ext.get('visual_concrete_region_none_samples') else "")
             + f"；合并 Anomalies/Visual 具体异常与 Region=none："
             f"B {len(b_ext.get('any_concrete_anomaly_region_none_samples') or [])}/16 → "
             f"C {len(c_ext.get('any_concrete_anomaly_region_none_samples') or [])}/16。\n")
    L.append(f"- Visual 区域一致性分布：B={b_ext.get('visual_region_consistency_distribution')}，"
             f"C={c_ext.get('visual_region_consistency_distribution')}。\n")
    L.append("\n### §14.148 明确局部疑点 4 张\n")
    L.append("| 样本 | §14.148 triage/理想首调 | B 首调 | B 区域/一致性 | C 首调 | C 区域/一致性 | C 首调理由状态 |\n")
    L.append("|---|---|---|---|---|---|---|\n")
    for x in clear_rows:
        L.append(f"| `{x['sample_id']}` | {x['triage']}/{x['ideal_first_tool']} | "
                 f"{x['B']['first_tool']} | {x['B']['suspected_region_kind']}/"
                 f"{x['B']['consistency']} | {x['C']['first_tool']} | "
                 f"{x['C']['suspected_region_kind']}/{x['C']['consistency']} | "
                 f"{x['C']['first_reason_state']} |\n")
    L.append(f"\n- 4 张中局部专家首调：B {clear_b_local}/4 → C {clear_c_local}/4。\n")
    L.append("- 首调 planning 字段（C，全部 16 张）：\n")
    L.append("| 样本 | 首调 | Suspected Region | 异常分类 | 一致性 | 理由状态 | Hypothesis（截断） |\n")
    L.append("|---|---|---|---|---|---|---|\n")
    for item in per_image:
        r = item["C"]
        L.append(f"| `{item['sample_id']}` | {r.get('first_tool')} | "
                 f"{_cell((r.get('suspected_region_info') or {}).get('raw'), 100)} | "
                 f"{(r.get('suspected_anomalies_info') or {}).get('kind')} | "
                 f"{r.get('suspected_region_consistency')} | "
                 f"{r.get('first_call_reason_state')} | "
                 f"{_cell(r.get('first_call_hypothesis'), 180)} |\n")
    L.append("\n")

    # 5. PIM
    L.append("## 5. PIM 调用率、主动复核与实际理由 · §14.148 必要性对照\n")
    b_pim_n = b_ext["pim_called_n"]
    c_pim_n = c_ext["pim_called_n"]
    L.append(f"- PIM 总调用：B {_pct(b_pim_n, 16)} → C {_pct(c_pim_n, 16)}；"
             f"主动（首次 LAST CHECK 返回前）样本：B {len(b_ext['pim_proactive_samples'])}/16 → "
             f"C {len(c_ext['pim_proactive_samples'])}/16；"
             f"被动样本：B {len(b_ext['pim_passive_samples'])}/16 → "
             f"C {len(c_ext['pim_passive_samples'])}/16；"
             f"主动/被动调用次数：B {b_ext['pim_proactive_calls_total']}/"
             f"{b_ext['pim_passive_calls_total']} → C {c_ext['pim_proactive_calls_total']}/"
             f"{c_ext['pim_passive_calls_total']}。\n")
    L.append("\n### B/C 逐图 PIM 与必要性 A-D（分类仅离线，不进推理输入）\n")
    L.append("| 样本 | 必要性 | strategy/trigger | B PIM(主动/被动) | C PIM(主动/被动) | C 调用理由（截断） |\n")
    L.append("|---|---|---|---|---|---|\n")
    for sid in order:
        b, c = by_b[sid], by_c[sid]
        nec_row = nec_by_id.get(sid, {})
        reasons = "; ".join(
            f"t{x.get('turn')}({x.get('timing')}): {_trunc(x.get('hypothesis'), 180)}"
            for x in (c.get("pim_reasons") or [])) or "—"
        L.append(f"| `{sid}` | {nec_row.get('grade')} | "
                 f"{nec_row.get('strategy')}/{nec_row.get('trigger')} | "
                 f"{b['pim_called']}({b.get('pim_proactive_call_count')}/"
                 f"{b.get('pim_passive_call_count')}) | "
                 f"{c['pim_called']}({c.get('pim_proactive_call_count')}/"
                 f"{c.get('pim_passive_call_count')}) | {_cell(reasons, 260)} |\n")
    L.append("\n### 必要性 A–D 分层对照\n")
    L.append("| 类别 | n | B PIM调用 | C PIM调用 | 变化 C−B | C 主动/被动 | 说明（§14.148 定义） |\n")
    L.append("|---|---:|---:|---:|---:|---|---|\n")
    for cls in ("A", "B", "C", "D"):
        ce = pim_cmp["classes"][cls]
        L.append(f"| {cls} | {ce['n']} | {ce.get('B_pim_called_n', 0)}/{ce['n']} | "
                 f"{ce.get('C_pim_called_n', 0)}/{ce['n']} | "
                 f"{(ce.get('C_pim_called_n', 0) - ce.get('B_pim_called_n', 0)):+d} | "
                 f"{ce.get('C_pim_proactive_n', 0)}/{ce.get('C_pim_passive_n', 0)} | "
                 f"{_cell(nec['grades'].get(cls), 150)} |\n")
    L.append("\n- 逐类样本：\n")
    for cls in ("A", "B", "C", "D"):
        ce = pim_cmp["classes"][cls]
        for x in ce["by_sample"]:
            L.append(f"  - **{cls}** `{x['sample_id']}`（{x.get('short')}，{x.get('strategy')}/{x.get('trigger')}）："
                     f"B called={x['B']['pim_called']} proactive={x['B']['pim_proactive']} passive={x['B']['pim_passive']}；"
                     f"C called={x['C']['pim_called']} proactive={x['C']['pim_proactive']} passive={x['C']['pim_passive']}。"
                     f"依据：{_cell(x.get('basis'), 240)}\n")
    L.append("\n- B→C PIM 调用/时机变化样本：\n")
    for x in pim_cmp.get("changed_samples") or []:
        L.append(f"  - `{x['sample_id']}`（{x['grade']}）：called {x['B_pim_called']}→{x['C_pim_called']}；"
                 f"proactive {x['B_pim_proactive']}→{x['C_pim_proactive']}；"
                 f"passive {x['B_pim_passive']}→{x['C_pim_passive']}。\n")
    if not pim_cmp.get("changed_samples"):
        L.append("  - 无变化。\n")
    # A-D sentence
    ca, cb, cc, cd = (pim_cmp["classes"][x] for x in ("A", "B", "C", "D"))
    L.append(f"\n- 对“是否减少 C/D 同时保留 A 合理复核”的数据核对："
             f"A 类 C 调用 {ca.get('C_pim_called_n')}/{ca['n']}"
             f"（B {ca.get('B_pim_called_n')}/{ca['n']}）；"
             f"B 类 C 调用 {cb.get('C_pim_called_n')}/{cb['n']}"
             f"（B {cb.get('B_pim_called_n')}/{cb['n']}）；"
             f"C 类 C 调用 {cc.get('C_pim_called_n')}/{cc['n']}"
             f"（B {cc.get('B_pim_called_n')}/{cc['n']}）；"
             f"D 类 C 调用 {cd.get('C_pim_called_n')}/{cd['n']}"
             f"（B {cd.get('B_pim_called_n')}/{cd['n']}）。\n\n")

    # 6. Text-action contradictions
    L.append("## 6. 文字判断与工具动作一致性审计\n")
    L.append(f"- 严格矛盾（同一轮称某专家无需调用却调用该专家，或 finish 文本称仍需调用）；"
             f"B {b_ext['text_action_strict_contradictions_total']} 次/样本 "
             f"{b_ext['text_action_strict_contradiction_samples']}；"
             f"C {c_ext['text_action_strict_contradictions_total']} 次/样本 "
             f"{c_ext['text_action_strict_contradiction_samples']}。\n")
    L.append(f"- planning 目标名与实际调用不一致（Tool Target & Hypothesis 提到其他工具但不含实际调用工具）："
             f"B {b_ext['text_action_planning_mismatches_total']} 次/样本 "
             f"{b_ext['text_action_planning_mismatch_samples']}；"
             f"C {c_ext['text_action_planning_mismatches_total']} 次/样本 "
             f"{c_ext['text_action_planning_mismatch_samples']}。\n")
    for arm, e in (("B", b_ext), ("C", c_ext)):
        evs = e.get("text_action_events_by_sample") or {}
        if evs:
            L.append(f"\n### {arm} 组审计事件明细\n")
            for sid, audit in evs.items():
                L.append(f"- `{sid}`：strict={audit.get('strict_contradiction_count')}，"
                         f"planning_mismatch={audit.get('planning_mismatch_count')}\n")
                for x in (audit.get("strict_contradictions") or []) + (
                        audit.get("planning_mismatches") or []):
                    L.append(f"  - turn {x.get('turn')} tool={x.get('tool')} "
                             f"category={x.get('category')}："
                             f"{_cell(x.get('excerpt') or x.get('hypothesis'), 260)}\n")
    # 51724 edited specifically
    L.append("\n### 重点复查：51724 edited 文字-动作一致性\n")
    for arm, rmap in (("B", by_b), ("C", by_c)):
        r = rmap.get("autosplice__51724__edited")
        if r:
            L.append(f"- {arm}：PIM called={r.get('pim_called')}，"
                     f"strict={r.get('text_action_strict_contradictions')}，"
                     f"planning_mismatch={r.get('text_action_planning_mismatches')}，"
                     f"最终裁决={r.get('verdict')}/{r.get('local_manipulation')}；"
                     f"调用顺序={'→'.join(r.get('executed_order') or []) or '—'}。\n")
            for x in (r.get("text_action_audit") or {}).get("strict_contradictions") or []:
                L.append(f"  - turn {x.get('turn')} {x.get('category')}："
                         f"{_cell(x.get('excerpt'), 300)}\n")
    L.append("\n")

    # 7. Cost
    L.append("## 7. 成本与稳定性（A/B/C）\n")
    L.append("| 指标 | A | B | C | B→C |\n|---|---:|---:|---:|---:|\n")
    for key, label in (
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
            ("synthesis_completed", "synthesis 完成/16"),
            ("frozen_fields_preserved", "synthesis 冻结字段保持/16"),
            ("evidence_chain_preserved", "证据链保持/16"),
    ):
        vals = [costs[a].get(key) for a in ("A", "B", "C")]
        L.append(f"| {label} | {fnum(vals[0])} | {fnum(vals[1])} | {fnum(vals[2])} | "
                 f"{_fmt_delta(_delta(vals[1], vals[2]))} |\n")
    for key, label in (("budget_exhausted_samples", "预算耗尽/强制结案样本"),
                       ("protocol_failure_samples", "协议失败样本")):
        vals = [len(costs[a].get(key) or []) for a in ("A", "B", "C")]
        L.append(f"| {label} | {vals[0]} | {vals[1]} | {vals[2]} | "
                 f"{_fmt_delta(_delta(vals[1], vals[2]))} |\n")
    L.append("\n- 阶段轮次：A="
             f"{a_cost['phase_turns_total']}；B={b_cost['phase_turns_total']}；"
             f"C={c_cost['phase_turns_total']}。\n")
    L.append("- 阶段 input/generated tokens：\n")
    L.append(f"  - B：`{json.dumps(b_cost['phase_model_tokens'], ensure_ascii=False)}`\n")
    L.append(f"  - C：`{json.dumps(c_cost['phase_model_tokens'], ensure_ascii=False)}`\n")
    L.append(f"- C 状态一致 {protocol_audit['state_consistent']}/16；"
             f"协议违规 {protocol_audit['protocol_violations_total']}；"
             f"提前 verdict {protocol_audit['early_verdict_protocol_violations']}；"
             f"正式阶段调用/重复 finish 拒绝 "
             f"{protocol_audit['verdict_phase_call_refusals']}/"
             f"{protocol_audit['verdict_phase_finish_refusals']}；"
             f"预算耗尽 {len(protocol_audit['budget_exhausted_samples'])}/16；"
             f"重复调用跳过请求 {protocol_audit['duplicate_skipped_call_requests']}"
             f"（{protocol_audit['duplicate_skipped_samples']}）；"
             f"快照节点 {json.dumps(protocol_audit['snapshot_node_counts'], ensure_ascii=False)}。\n\n")

    # 8. Per-image table
    L.append("## 8. 16张逐图调用路径、首调/停止理由、PIM 与三组裁决\n")
    L.append("说明：完整原始对话见 `analysis/cases.json` 及各 `runs/*/traces`；"
             "逐图完整字段见 `analysis/per_image_16.json/csv`；首次 finish 理由/最终报告全文在 JSON 中。\n\n")
    L.append("| 样本 | GT | A 裁决/顺序 | B 裁决/顺序 | C 裁决/顺序 | C 首调 | C 首次finish前 | C PIM | C LAST CHECK |\n")
    L.append("|---|---|---|---|---|---|---|---|---|\n")
    for item in per_image:
        sid = item["sample_id"]
        a, b, c = item["A"], item["B"], item["C"]
        gt = f"{item['label']}/{item['local_truth']}"
        def _v(x):
            return f"{x['verdict']}/{x['local_manipulation']} [{'→'.join(x.get('executed_order') or []) or '—'}]"
        pim = f"{c.get('pim_called')}({c.get('pim_proactive_call_count')}/{c.get('pim_passive_call_count')})"
        L.append(f"| `{sid}` | {gt} | {_v(a)} | {_v(b)} | {_v(c)} | {c.get('first_tool')} | "
                 f"{_cell('→'.join(c.get('first_finish_pre_order') or []) or '—')} | {pim} | "
                 f"{_cell(c.get('last_check_summary') or '—', 160)} |\n")
    L.append("\n### C 组首轮统一字段与停止/PIM 理由摘要\n")
    L.append("| 样本 | 必要性 | Visual/Suspected Region | Suspected Anomalies | 首次 finish 理由（截断） | PIM 理由（截断） | 最终裁决 |\n")
    L.append("|---|---|---|---|---|---|---|\n")
    for item in per_image:
        c = item["C"]
        L.append(f"| `{item['sample_id']}` | {item['rating_14148']['necessity'].get('grade')} | "
                 f"{_cell((c.get('suspected_region_info') or {}).get('raw'), 120)} | "
                 f"{_cell((c.get('suspected_anomalies_info') or {}).get('raw'), 160)} | "
                 f"{_cell(c.get('first_finish_reason'), 240)} | "
                 f"{_cell('; '.join(_trunc(x.get('hypothesis'), 160) for x in (c.get('pim_reasons') or [])), 220)} | "
                 f"{c.get('verdict')}/{c.get('local_manipulation')} |\n")
    L.append("\n### B 组对照（首轮字段与停止/PIM）\n")
    L.append("| 样本 | 必要性 | B 首调 | B Suspected Region/一致性 | B 首次finish前 | B PIM | B 首次 finish 理由（截断） | B 最终裁决 |\n")
    L.append("|---|---|---|---|---|---|---|---|\n")
    for item in per_image:
        b = item["B"]
        L.append(f"| `{item['sample_id']}` | {item['rating_14148']['necessity'].get('grade')} | "
                 f"{b.get('first_tool')} | "
                 f"{_cell((b.get('suspected_region_info') or {}).get('raw'), 100)}/"
                 f"{b.get('suspected_region_consistency')} | "
                 f"{_cell('→'.join(b.get('first_finish_pre_order') or []) or '—')} | "
                 f"{b.get('pim_called')}({b.get('pim_proactive_call_count')}/"
                 f"{b.get('pim_passive_call_count')}) | "
                 f"{_cell(b.get('first_finish_reason'), 200)} | "
                 f"{b.get('verdict')}/{b.get('local_manipulation')} |\n")
    L.append("\n")

    # 9. Focus cases raw
    L.append("## 9. 重点案例与典型原始模型输出\n")
    case_by_id = {c["sample_id"]: c for c in cases}
    for sid in [x for x in [
            "autosplice__44747__edited",
            "autosplice__67476__edited",
            "mnw__Real__DIV2K_valid_HR__0858__q95",
            "columbia__canonxt_kodakdcs330_sub_19__edited",
            "autosplice__51724__authentic",
            "autosplice__51724__edited",
            "eb_gen_024_cat__edited",
            "genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95",
            "mnw__Real__DIV2K_valid_HR__0824__q95",
            "eb_gen_026_bird__original",
            "eb_gen_026_bird__edited",
    ]]:
        if sid in case_by_id:
            L.extend(_focus_case_report(case_by_id[sid], FOCUS_REASONS[sid]))

    # 10. Assessment / answers
    c_early1 = [x for x in per_image if x["C"].get("first_finish_after_1_call")]
    c_early1_ret = [
        x for x in c_early1
        if int(x["C"].get("last_check_returns_to_investigation") or 0) > 0]
    c_early2 = [x for x in per_image if x["C"].get("first_finish_after_2_calls")]
    missed_clear = [
        x["sample_id"] for x in clear_rows
        if x["C"]["first_tool"] not in ("trufor", "pim")]
    changed_rows = []
    for item in per_image:
        b, c = item["B"], item["C"]
        if (b["verdict"], b["local_manipulation"]) != (
                c["verdict"], c["local_manipulation"]) or (
                b["overall_correct"] != c["overall_correct"]
                or b["local_correct"] != c["local_correct"]):
            changed_rows.append(item)
    L.append("\n## 10. 综合判断（以调查合理性和判断质量为主）\n")
    L.append("### 10.1 首调与规划字段\n")
    L.append(f"- 首调分布 B={b_ext['first_tool_distribution']} → C={c_ext['first_tool_distribution']}。"
             f"§14.148 明确局部疑点4张中局部专家首调 B {clear_b_local}/4 → C {clear_c_local}/4"
             + (f"（C 未局部首调：{missed_clear}）" if missed_clear else "")
             + f"。具体异常却 Suspected Region=none 的样本 B "
             f"{len(b_ext['concrete_anomaly_region_none_samples'])}/16 → "
             f"C {len(c_ext['concrete_anomaly_region_none_samples'])}/16；"
             f"C 另有具体异常但填写整图 [0,0,1000,1000] 的样本 "
             f"{c_ext.get('concrete_anomaly_full_frame_region_samples')}。"
             f"首调理由与动作不一致 B {b_ext['first_call_reason_inconsistent_samples']} → "
             f"C {c_ext['first_call_reason_inconsistent_samples']}；"
             f"首调理由状态 B={b_ext['first_call_reason_state_distribution']}，"
             f"C={c_ext['first_call_reason_state_distribution']}。\n")
    L.append("\n### 10.2 继续/停止与 PIM 价值\n")
    L.append(f"- 最终单/双/三专家：A {len(autonomy['A']['single_expert_samples'])}/"
             f"{len(autonomy['A']['double_expert_samples'])}/{len(autonomy['A']['triple_expert_samples'])}，"
             f"B {len(autonomy['B']['single_expert_samples'])}/"
             f"{len(autonomy['B']['double_expert_samples'])}/{len(autonomy['B']['triple_expert_samples'])}，"
             f"C {len(autonomy['C']['single_expert_samples'])}/"
             f"{len(autonomy['C']['double_expert_samples'])}/{len(autonomy['C']['triple_expert_samples'])}。"
             f"首次 finish 在第1/2位专家后：B {b_ext['first_finish_after_1_call_n']}/"
             f"{b_ext['first_finish_after_2_calls_n']} → C {c_ext['first_finish_after_1_call_n']}/"
             f"{c_ext['first_finish_after_2_calls_n']}。"
             f"其中 C 在第1位专家后首次 finish 的 {len(c_early1)} 张中有 "
             f"{len(c_early1_ret)} 张被 LAST CHECK 返回调查"
             f"（未被返回：{[x['sample_id'] for x in c_early1 if x not in c_early1_ret]}）。"
             f"首裁前≥2专家样本 B {len(b_ext['pre_first_formal_ge2_calls_samples'])}/16 → "
             f"C {len(c_ext['pre_first_formal_ge2_calls_samples'])}/16；"
             f"首裁前两维均已测 B {autonomy['B']['first_verdict_both_measured']}/16 → "
             f"C {autonomy['C']['first_verdict_both_measured']}/16。"
             f"调查主动补测 B {autonomy['B']['investigation_stage_autonomous_retests_total']} → "
             f"C {autonomy['C']['investigation_stage_autonomous_retests_total']} 次；"
             f"LAST CHECK 后补测 B {autonomy['B']['post_last_check_retests_total']} → "
             f"C {autonomy['C']['post_last_check_retests_total']} 次；"
             f"LAST CHECK 返回调查 B {autonomy['B']['last_check_returns_to_investigation_total']} 次/"
             f"{b_ex['last_check_returns_samples']} 样本 → "
             f"C {autonomy['C']['last_check_returns_to_investigation_total']} 次/"
             f"{c_ex['last_check_returns_samples']} 样本。\n")
    L.append(f"- PIM：B {b_ext['pim_called_n']}/16，C {c_ext['pim_called_n']}/16；"
             f"主动 PIM 样本（首次 LAST CHECK 返回前）B "
             f"{len(b_ext['pim_proactive_samples'])}/16 → C {len(c_ext['pim_proactive_samples'])}/16，"
             f"被动 PIM 样本 B {len(b_ext['pim_passive_samples'])}/16 → "
             f"C {len(c_ext['pim_passive_samples'])}/16。"
             f"A/B/C/D 类 C 调用分别为 "
             f"{ca.get('C_pim_called_n')}/{ca['n']}、{cb.get('C_pim_called_n')}/{cb['n']}、"
             f"{cc.get('C_pim_called_n')}/{cc['n']}、{cd.get('C_pim_called_n')}/{cd['n']}"
             f"（B 分别 {ca.get('B_pim_called_n')}/{ca['n']}、{cb.get('B_pim_called_n')}/{cb['n']}、"
             f"{cc.get('B_pim_called_n')}/{cc['n']}、{cd.get('B_pim_called_n')}/{cd['n']}）。"
             f"即：D 类由 {cd.get('B_pim_called_n')}→{cd.get('C_pim_called_n')}、"
             f"C 类由 {cc.get('B_pim_called_n')}→{cc.get('C_pim_called_n')}（各减少 1），"
             f"A 类保持 {ca.get('C_pim_called_n')}/{ca['n']}；"
             f"但 B 类仍 {cb.get('C_pim_called_n')}/{cb['n']}，总 PIM 仍 "
             f"{c_ext['pim_called_n']}/16，被动 PIM 样本反而上升。"
             f"实际 A 类 C 未调用样本："
             f"{[x['sample_id'] for x in ca['by_sample'] if not x['C']['pim_called']] or '无'}。\n")
    L.append("\n### 10.3 判断质量与成本变化\n")
    L.append(f"- 总体：B→C 总体判对 {b_met['overall_correct']}→{c_met['overall_correct']}/16，"
             f"真图 FP {b_met['real_fp']}→{c_met['real_fp']}/4，总体弃权 "
             f"{b_met['overall_abstain']}→{c_met['overall_abstain']}/16。"
             f"局部：局部正确 {b_met['local_correct']}→{c_met['local_correct']}/16，"
             f"局部 Tampered 检出 {b_met['local_tampered_detected_edited']}→"
             f"{c_met['local_tampered_detected_edited']}/8，未编辑局部 FP "
             f"{b_met['local_fp_unedited']}→{c_met['local_fp_unedited']}/8，"
             f"编辑/未编辑局部弃权 {b_met['local_edited_abstain']}/"
             f"{b_met['local_unedited_abstain']} → {c_met['local_edited_abstain']}/"
             f"{c_met['local_unedited_abstain']}，both {b_met['both_correct']}→"
             f"{c_met['both_correct']}/16，mask-bbox IoU "
             f"{b_met['iou_bbox_mean_edited']}→{c_met['iou_bbox_mean_edited']}，"
             f"mask-pixel IoU {b_met['iou_pixel_mean_edited']}→"
             f"{c_met['iou_pixel_mean_edited']}。\n")
    L.append("- B→C 裁决或正确性变化样本：\n")
    for item in changed_rows:
        b, c = item["B"], item["C"]
        L.append(f"  - `{item['sample_id']}`（GT {item['label']}/{item['local_truth']}）："
                 f"`{b['verdict']}/{b['local_manipulation']}`"
                 f"[总✓={b['overall_correct']},局✓={b['local_correct']}] → "
                 f"`{c['verdict']}/{c['local_manipulation']}`"
                 f"[总✓={c['overall_correct']},局✓={c['local_correct']}]；"
                 f"调用 `{'→'.join(b['executed_order'] or [])}` → "
                 f"`{'→'.join(c['executed_order'] or [])}`。\n")
    L.append(f"- 最终标签冲突/校验失败：B {b_ext['final_label_conflicts_n']}/"
             f"{b_ext['verdict_validation_failed_n']} → C {c_ext['final_label_conflicts_n']}/"
             f"{c_ext['verdict_validation_failed_n']}/16；synthesis 完成 "
             f"{costs['B']['synthesis_completed']}→{costs['C']['synthesis_completed']}/16。\n")
    L.append(f"- 成本：专家调用 {b_cost['expert_calls_total']}→{c_cost['expert_calls_total']}，"
             f"模型轮次 {b_cost['model_turns_total']}→{c_cost['model_turns_total']}，"
             f"输入 token {b_cost['input_tokens_total']}→{c_cost['input_tokens_total']}，"
             f"输出 token {b_cost['generated_tokens_total']}→{c_cost['generated_tokens_total']}，"
             f"端到端均值 {b_cost['end_to_end_elapsed_s_mean']}→{c_cost['end_to_end_elapsed_s_mean']}s，"
             f"P95 {b_cost['end_to_end_elapsed_s_p95']}→{c_cost['end_to_end_elapsed_s_p95']}s，"
             f"调查均值 {b_cost['investigation_elapsed_s_mean']}→{c_cost['investigation_elapsed_s_mean']}s，"
             f"synthesis均值 {b_cost['synthesis_elapsed_s_mean']}→{c_cost['synthesis_elapsed_s_mean']}s；"
             f"格式重试 {b_cost['format_retries_total']}→{c_cost['format_retries_total']}，"
             f"截断 {b_cost['truncated_calls_total']}→{c_cost['truncated_calls_total']}，"
             f"预算耗尽 {len(costs['C']['budget_exhausted_samples'])}/16。\n")
    L.append(f"- 文字-动作一致性：严格矛盾（称某专家无需调用却调用该专家，或 finish 文本称仍需调用）"
             f"B {b_ext['text_action_strict_contradictions_total']} 次"
             f"（{b_ext['text_action_strict_contradiction_samples']}）→ "
             f"C {c_ext['text_action_strict_contradictions_total']} 次"
             f"（{c_ext['text_action_strict_contradiction_samples']}）；"
             f"planning 目标名与实际调用不一致 B "
             f"{b_ext['text_action_planning_mismatches_total']} → "
             f"C {c_ext['text_action_planning_mismatches_total']}"
             f"（{c_ext['text_action_planning_mismatch_samples']}）。\n")
    L.append("\n### 10.4 总体评价与边界\n")
    L.append("- **首调与规划字段：明显改善。** 首调由 15/1/0（probe/trufor/pim）变为 11/2/3；"
             "§14.148 明确局部疑点4张局部专家首调 1/4→3/4（仍漏 3aac，模型首轮写为无明显异常）；"
             "具体异常却 Suspected Region=none 由 8/16 降至 0/16，首调理由与动作一致 16/16；"
             "代价是 2 张填了整图 [0,0,1000,1000]（55762、026 edited）。\n")
    L.append("- **继续/停止与 PIM：部分改善但未达目标。** 最终三专家 16→11、单/双专家 0/0→1/4、"
             "专家调用 48→42、PIM 总调用 16→14；D 类 1→0、C 类 5→4、A 类保留 5/5，"
             "说明 STOP 指引开始减少极低价值/能力不匹配的 PIM。但首裁前两维均已测 11→3、"
             "首裁前≥2专家 11→6、调查阶段主动补测 22→9，而 LAST CHECK 返回调查 6→12 次、"
             "LAST CHECK 后补测 10→17 次：模型更容易在仅测 probe 后提前 finish（首轮 finish 在1位"
             "专家后 5→10，其中 9/10 被 LAST CHECK 拉回），因此“主动停止”并非真正证据充分，"
             "而是把调查推给了 LAST CHECK；B 类（合理可结束）仍 5/5 调 PIM，总 PIM 仍 14/16。\n")
    L.append("- **判断质量：总体持平略升但局部明显退化。** 总体 13→14（columbia sub19 修正为 Fake/Tampered），"
             "真图 FP 1→0（3aac 由 Fake 变 Uncertain，仍非正确），最终标签冲突/校验失败 1/1→0/0，"
             "synthesis 15→16，格式重试/截断 4/4→0/0。但局部正确 8→6、局部 Tampered 检出 4→2、"
             "局部 FP 1→2、both 7→6、bbox/pixel IoU .3097/.2512→.1288/.1014。变化集中在："
             "44747 同调三位且 TruFor/PIM 同区强响应却由 Tampered→Uncertain；024 edited 首调 PIM 后"
             "由 Tampered→Not tampered；026 original 新增局部 Tampered 误报；55762 改善/保持、"
             "columbia 单 TruFor 保持正确。强局部证据最终采纳、PROBE 与局部证据关系、PIM 返回后"
             "证据解释本轮按要求未修改，因此这些退化不能仅归因于首调策略，需在下一阶段处理。\n")
    L.append("- **结论：不建议直接扩剩余44或合并 main。** 新提示在首调合理性、字段一致性、严格文字-动作"
             "矛盾消除和最终标签稳定性上有明确收益，并在 PIM 必要性 C/D 上各减少 1 张且保留 A 类 5/5；"
             "但决策收益被局部质量回退和“早 finish→LAST CHECK 拉回”的被动补测上升抵消，"
             "且 PIM B 类未减少、总调用率仍 87.5%。下一步应基于本批 16 图先处理强局部证据采纳/"
             "PROBE-局部关系/PIM 返回解释，并细化“无有效测量时能否停止”的个案理由与 LAST CHECK "
             "压力来源，再做扩量评估。\n")
    L.append("- **范围与交付：**本轮仅调整调查阶段首调/继续停止/状态投递/动作一致性提示与测试；"
             "保留调查-裁决分离、专家模型/阈值/缓存、控制器权限与工具去重、LAST CHECK 触发、"
             "候选区域提取、最终标签一致性校验、正式裁决证据采纳策略、快判/独立 synthesis/推理参数。"
             "逐图完整原始 MLLM 输出、LAST CHECK 反馈、专家证据摘要：`analysis/cases.json`；"
             "逐图字段：`analysis/per_image_16.json`、`analysis/per_image_16.csv`；"
             "修改前后提示原文：`analysis/prompts/`；提示统计：`analysis/prompt_comparison.json`。\n")

    report = "".join(L)
    (OUT / "report.md").write_text(report, encoding="utf-8")

    # Compact cases.md with per-case links/summary.
    CM = ["# §14.150 重点案例摘要（完整原始输出见 cases.json）\n"]
    for case in cases:
        if case["sample_id"] not in FOCUS_IDS:
            continue
        sid = case["sample_id"]
        CM.append(f"\n## `{sid}`\n")
        CM.append(f"- 重点：{FOCUS_REASONS.get(sid)}\n")
        for arm in ("A", "B", "C"):
            a = case[f"arm_{arm}"]
            CM.append(f"- {arm}：`{a.get('verdict')}/{a.get('local_manipulation')}`，"
                      f"顺序 `{'→'.join(a.get('executed_order') or []) or '—'}`，"
                      f"首次finish前 `{'→'.join(a.get('first_finish_pre_order') or []) or '—'}`，"
                      f"PIM called={case.get(f'analysis_{arm}', {}).get('pim_calls_detail') is not None if arm != 'A' else '—'}\n")
        CM.append(f"- C 首轮 planning：`{case.get('analysis_C', {}).get('first_planning_fields')}`\n")
        CM.append(f"- C 首次 finish：{_trunc(case['arm_C'].get('first_finish_raw_output'), 1600)}\n")
    (OUT / "cases.md").write_text("".join(CM), encoding="utf-8")
    return s_15150
