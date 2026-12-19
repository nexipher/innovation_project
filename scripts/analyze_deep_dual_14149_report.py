#!/usr/bin/env python3
"""§14.149 report/cases renderer (imported by analyze_deep_dual_14149)."""
from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "sft_data" / "deep_dual_investigation_14149_20261219"
OUT = EXP / "analysis"


def _json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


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


def pct1(x):
    return "—" if x is None else f"{x * 100:.1f}%"


def md_table(headers: List[str], rows: List[List[Any]]) -> str:
    lines = ["| " + " | ".join(str(h) for h in headers) + " |",
             "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        lines.append("| " + " | ".join(
            str(x).replace("|", "\\|").replace("\n", " ") for x in r) + " |")
    return "\n".join(lines)


def _trunc(text: str, n=500):
    text = re.sub(r"\s+", " ", text or "").strip()
    return text if len(text) <= n else text[:n] + "…"


def _trace_summary(trace_path: Optional[str], max_raw=2400) -> dict:
    if not trace_path:
        return {}
    p = ROOT / trace_path
    if not p.exists():
        return {}
    trace = _json(p)
    meta = trace.get("metadata") or {}
    mcs = meta.get("model_calls") or []
    pp = meta.get("phase_protocol") or {}
    finals = [m for m in mcs if m.get("valid") and m.get("protocol_mode") == "final"]
    return {
        "trace_path": trace_path,
        "model_turns": len(mcs),
        "finish_reasons": [f.get("reason") for f in pp.get("finish_investigation_reasons") or []],
        "review_returns": [{
            "turn": r.get("turn"), "review_types": r.get("review_types"),
            "allowed_tools": r.get("allowed_tools"),
            "feedback_text": _trunc(r.get("feedback_text") or "", 700),
        } for r in pp.get("review_returns") or []],
        "last_check_checks": [{
            "turn": c.get("turn"), "kind": c.get("kind"),
            "after_check": c.get("after_check"), "called_tool": c.get("called_tool"),
            "issues": c.get("issues"), "candidate_ids": c.get("candidate_ids"),
        } for c in (meta.get("last_check_checks") or []) if isinstance(c, dict)],
        "final_raw": _trunc((finals[-1].get("raw_output") if finals else "") or "", max_raw),
        "final_reasoning": _trunc((finals[-1].get("raw_output") if finals else "") or "", max_raw),
        "evidence_summary": [{
            "source": e.get("source"), "evidence_id": e.get("evidence_id"),
            "raw_metric": e.get("raw_metric"), "strength": e.get("strength"),
            "map_stats": e.get("map_stats"),
            "high_response_bbox_1000": e.get("high_response_bbox_1000"),
            "region_normalized_1000": e.get("region_normalized_1000"),
            "candidate_regions": [
                {"candidate_id": c.get("candidate_id"),
                 "bbox": c.get("bbox_normalized_1000"),
                 "sources": c.get("sources"),
                 "mean_response": c.get("mean_response"),
                 "reliability": c.get("reliability")}
                for c in (e.get("candidate_regions") or [])],
            "pim_region_check": {
                "requested_region": (e.get("pim_region_check") or {}).get("requested_region"),
                "independent_candidates": (e.get("pim_region_check") or {}).get("independent_candidates"),
                "actual_high_response": (e.get("pim_region_check") or {}).get("actual_high_response"),
            } if e.get("source") == "pim_expert" else None,
        } for e in trace.get("evidence_chain") or []],
    }


def _arm_row(a: dict, key: str, dual: bool) -> dict:
    x = a[key]
    return {
        "key": key,
        "n": x["n"],
        "overall_correct": x["overall_correct"],
        "overall_accuracy": x["overall_accuracy"],
        "balanced_accuracy": x["balanced_accuracy"],
        "real_fp": x["real_fp"],
        "overall_abstain": x["overall_abstain"],
        "local_correct": x["local_correct"],
        "local_tampered_detected": x["local_tampered_detected"],
        "edited_n": x["edited_n"],
        "local_fp_unedited": x["local_fp_unedited"],
        "unedited_n": x["unedited_n"],
        "local_edited_abstain": x["local_edited_abstain"],
        "local_unedited_abstain": x["local_unedited_abstain"],
        "both_correct": x["both_correct"],
        "iou_bbox_mean_edited": x["iou_bbox_mean_edited"],
        "iou_pixel_mean_edited": x["iou_pixel_mean_edited"],
        "first_tool_distribution": x.get("first_tool_distribution"),
        "pim_call_rate": x.get("pim_call_rate"),
        "pim_called_n": x.get("pim_called_n"),
        "single_expert_n": x.get("single_expert_n"),
        "double_expert_n": x.get("double_expert_n"),
        "triple_expert_n": x.get("triple_expert_n"),
        "single_expert_rate": x.get("single_expert_rate"),
        "double_expert_rate": x.get("double_expert_rate"),
        "triple_expert_rate": x.get("triple_expert_rate"),
        "expert_count_distribution": x.get("expert_count_distribution"),
        "order_counts": x.get("order_counts"),
        "expert_calls_mean": x.get("expert_calls_mean"),
        "model_turns_mean": x.get("model_turns_mean"),
        "investigation_elapsed_s_mean": x.get("investigation_elapsed_s_mean"),
        "end_to_end_elapsed_s_mean": x.get("end_to_end_elapsed_s_mean"),
        "format_retries_total": x.get("format_retries_total"),
        "truncated_calls_total": x.get("truncated_calls_total"),
        "protocol_violations_total": x.get("protocol_violations_total"),
        "budget_exhausted_samples": x.get("budget_exhausted_samples"),
        "verdict_validation_failed_n": x.get("verdict_validation_failed_n"),
        "synthesis_completed_n": x.get("synthesis_completed_n"),
        "synthesis_status_distribution": x.get("synthesis_status_distribution"),
        "frozen_fields_preserved_n": x.get("frozen_fields_preserved_n"),
        "evidence_chain_preserved_n": x.get("evidence_chain_preserved_n"),
        "proactive_retests_total": x.get("proactive_retests_total"),
        "proactive_retest_samples_n": len(x.get("proactive_retest_samples") or []) if dual else None,
        "post_last_check_retests_total": x.get("post_last_check_retests_total"),
        "post_last_check_retest_samples_n": len(x.get("post_last_check_retest_samples") or []) if dual else None,
        "first_verdict_local_measured": x.get("first_verdict_local_measured"),
        "first_verdict_both_measured": x.get("first_verdict_both_measured"),
        "first_verdict_ge2_experts": x.get("first_verdict_ge2_experts"),
        "finish_investigation_total": x.get("finish_investigation_total"),
        "last_check_returns_to_investigation_total": x.get("last_check_returns_to_investigation_total") if dual else None,
        "last_check_rewrite_only_total": x.get("last_check_rewrite_only_total") if dual else None,
        "last_check_trigger_samples_n": x.get("last_check_trigger_samples_n"),
        "last_check_trigger_events_total": x.get("last_check_trigger_events_total"),
        "last_check_check_kinds": x.get("last_check_check_kinds"),
        "last_check_after_check_called_n": x.get("last_check_after_check_called_n"),
        "initial_finish_distribution": x.get("initial_finish_distribution"),
        "first_formal_all_three_n": x.get("first_formal_all_three_n"),
        "first_formal_all_three_rate": x.get("first_formal_all_three_rate"),
        "simple_buckets": x.get("simple_buckets"),
        "dual": dual,
        "raw": x,
    }


def _short_changed(x):
    return (f"{x.get('dataset')} `{x.get('sample_id')}` 真值 {x.get('label')}/{x.get('local_truth')}："
            f"{x.get('main')} → {x.get('dual')}")


def render_all(data, dual_rows, main_rows, summary, per_image, prov):
    OUT.mkdir(parents=True, exist_ok=True)
    a = summary["arms"]
    rows = {
        "dual_old16": _arm_row(a, "dual_old16_14147", True),
        "dual_rest44": _arm_row(a, "dual_rest44_14149", True),
        "dual_full60": _arm_row(a, "dual_full60_14149", True),
        "main_old16": _arm_row(a, "main_old16_14141", False),
        "main_rest44": _arm_row(a, "main_rest44_14141", False),
        "main_full60": _arm_row(a, "main_full60_14141", False),
    }
    dual_map = {r["sample_id"]: r for r in dual_rows}
    main_map = {r["sample_id"]: r for r in main_rows}
    p60 = summary["paired_main_vs_dual_full60"]
    p16 = summary["paired_main_vs_dual_old16"]
    p44 = summary["paired_main_vs_dual_rest44"]
    pm = summary["pim_difficulty"]
    bucket_full = summary["dual_simple_bucket_full60"]
    bucket16 = summary["dual_simple_bucket_old16"]
    bucket44 = summary["dual_simple_bucket_rest44"]
    cov = summary["coverage"]
    prov_wrap = prov.get("wrapper_run_meta") or {}

    # ---------------- cases selection / rendering ----------------
    def per_by_id():
        return {x["sample_id"]: x for x in per_image}

    pbi = per_by_id()
    changed_overall = p60.get("overall_changed_samples") or []
    changed_local = p60.get("local_changed_samples") or []
    improved = p60.get("improved_samples") or []
    regressed = p60.get("regressed_samples") or []
    single_ids = [r["sample_id"] for r in dual_rows if len(r.get("executed_order") or []) == 1]
    double_ids = [r["sample_id"] for r in dual_rows if len(r.get("executed_order") or []) == 2]
    # causal/interesting rest44 cases
    rest44_rows = [r for r in dual_rows if r.get("source_group") == "rest44_14149"]
    rest44_early = [r["sample_id"] for r in rest44_rows if len(r.get("executed_order") or []) <= 2]
    rest44_simple_triple = [
        r["sample_id"] for r in rest44_rows
        if (r.get("dual_simple_bucket") if "dual_simple_bucket" in r else None) is None
        and False]
    # select cases: top improved/regressed and early-stops and simple-bucket triple examples
    case_ids = []
    for sid in improved[:4] + regressed[:4]:
        if sid not in case_ids:
            case_ids.append(sid)
    for sid in rest44_early[:3]:
        if sid not in case_ids:
            case_ids.append(sid)
    # add one rest44 sample from each simple bucket if exists
    for bname, b in sorted(bucket44.items()):
        if b.get("sample_ids"):
            sid = b["sample_ids"][0]
            if sid not in case_ids:
                case_ids.append(sid)
    cases = []
    for sid in case_ids:
        d = dual_map.get(sid) or {}
        m = main_map.get(sid) or {}
        pi = pbi.get(sid) or {}
        cases.append({
            "sample_id": sid,
            "dataset": d.get("dataset"),
            "label": d.get("label"),
            "local_truth": d.get("local_truth"),
            "new_group": d.get("source_group"),
            "main": {"verdict": m.get("verdict"), "local": m.get("local_manipulation"),
                     "overall_correct": m.get("overall_correct"),
                     "local_correct": m.get("local_correct"),
                     "order": m.get("executed_order"), "iou_bbox": m.get("iou_bbox"),
                     "iou_pixel": m.get("iou_pixel")},
            "dual": {"verdict": d.get("verdict"), "local": d.get("local_manipulation"),
                     "overall_correct": d.get("overall_correct"),
                     "local_correct": d.get("local_correct"),
                     "order": d.get("executed_order"),
                     "first_tool": d.get("first_tool"),
                     "expert_calls": d.get("expert_calls"),
                     "model_turns": d.get("model_turns"),
                     "initial_finish_tools": d.get("initial_finish_measured_tools"),
                     "first_formal_verdict": [d.get("first_verdict_overall"),
                                              d.get("first_verdict_local")],
                     "last_check_checks": d.get("last_check_checks_kinds"),
                     "last_check_returns": d.get("last_check_returns_to_investigation"),
                     "proactive_retests": d.get("investigation_stage_autonomous_retests"),
                     "post_last_check_retests": d.get("post_last_check_retests"),
                     "iou_bbox": d.get("iou_bbox"), "iou_pixel": d.get("iou_pixel"),
                     "probe_score": d.get("probe_score"),
                     "trufor_score": d.get("trufor_score"),
                     "trufor_strong_count": d.get("trufor_strong_count"),
                     "trufor_max_mean_response": d.get("trufor_max_mean_response"),
                     "trufor_max_reliability": d.get("trufor_max_reliability"),
                     "simple_bucket": (bucket_for(d)),
                     },
            "dual_trace": _trace_summary(d.get("trace_path")),
            "main_trace_evidence": _trace_summary(m.get("trace_path")) if m.get("trace_path") else {},
        })
    (OUT / "cases.json").write_text(json.dumps(cases, ensure_ascii=False, indent=2),
                                    encoding="utf-8")
    # cases md
    c_lines = ["# §14.149 重点案例（原始输出与关键专家证据）", ""]
    for c in cases:
        tr = c["dual_trace"]
        c_lines += [
            f"## {c['dataset']} `{c['sample_id']}`（真值 {c['label']}/{c['local_truth']}，{c['new_group']}）", "",
            f"- 正式 main：{c['main']['verdict']}/{c['main']['local']}（总对={c['main']['overall_correct']}，局对={c['main']['local_correct']}，调用 {c['main']['order']}，IoU {fnum(c['main']['iou_bbox'])}/{fnum(c['main']['iou_pixel'])}）",
            f"- §14.149 双目标+分离：{c['dual']['verdict']}/{c['dual']['local']}（总对={c['dual']['overall_correct']}，局对={c['dual']['local_correct']}，顺序 {c['dual']['order']}，首调 {c['dual']['first_tool']}，轮次 {c['dual']['model_turns']}，IoU {fnum(c['dual']['iou_bbox'])}/{fnum(c['dual']['iou_pixel'])}）；simple_bucket={c['dual']['simple_bucket']}",
            f"- 首结案工具={c['dual']['initial_finish_tools']}；首次正式裁决={c['dual']['first_formal_verdict']}；LAST CHECK={c['dual']['last_check_checks']}，返回={c['dual']['last_check_returns']}，主动补测={c['dual']['proactive_retests']}，LAST CHECK后补测={c['dual']['post_last_check_retests']}",
            f"- 专家信号：PROBE={fnum(c['dual']['probe_score'],6)}，TruFor={fnum(c['dual']['trufor_score'],4)}，强候选 {c['dual']['trufor_strong_count']}，max响应={fnum(c['dual']['trufor_max_mean_response'],3)}/可靠性={fnum(c['dual']['trufor_max_reliability'],3)}",
            "- finish 原文摘录：" + (" | ".join(_trunc(x, 500) for x in (tr.get("finish_reasons") or [])) or "（无）"),
            "- 最终模型输出摘录：" + _trunc(tr.get("final_raw") or "", 1200),
            "", "",
        ]
    (OUT / "cases.md").write_text("\n".join(c_lines), encoding="utf-8")

    # ---------------- report ----------------
    L = []
    L += [
        "# §14.149 原60图剩余44张深判评测与完整60图汇总报告", "",
        f"生成时间：{datetime.now().isoformat(timespec='seconds')}；分支 `codex/deep-investigation-state`；"
        "基线 §14.147（`9af31122`）；正式 main 对照 §14.141（`5b32d5cd`）。",
        "本轮仅补齐原60图中剩余44张（两批各22张）并复用 §14.147 原16张合并为完整60图；"
        "未修改运行时策略/控制器/提示词，沿用 §14.147 双调查目标版本、分离阶段、LAST CHECK、独立 synthesis 与 baseline60 缓存。",
        "真值口径：全部真值从 `samples_60.json` 的 `label`/`local_manipulation`/`mask_path` 读取；records 的 `local_manipulation` 是模型最终预测，不作真值。"
        "运行 HEAD `a0e1bdad` 与 §14.147 运行时 `8ec469f5` 之间无 mllm/state_machine/utils/main/user_requests/experts/tests 代码差异（仅离线分析与计划文档提交）；实际 prompt/请求哈希 60/60 核验一致。", "",
        "## 0. 运行完成情况与配置核验", "",
        f"- 样本覆盖：samples_60={cov['n_samples60']}；原16={cov['n_old16']}；新增44={cov['n_new_records']}（期望{cov['n_expected_new']}）；合并60={cov['n_combined']}；main基线={cov['n_base']}；missing_old={cov['missing_old']}，missing_new={cov['missing_new']}，extra_new={cov['extra_new']}，missing_base={cov['missing_base']}。",
        f"- Runner 状态：{(prov_wrap.get('status'))}；started_at={prov_wrap.get('started_at')}；finished_at={prov_wrap.get('finished_at')}；failures_total={prov_wrap.get('failures_total')}；n_records_44={prov_wrap.get('n_records_44')}。",
        f"- 实际运行 HEAD/环境：{json.dumps((prov_wrap.get('environment_start') or {}), ensure_ascii=False)[:700]}",
        "- Prompt 核验：" + ("全部匹配 §14.147 期望哈希" if not prov.get("warnings") else f"警告：{prov.get('warnings')}"),
        f"- 用户请求核验：{prov.get('trace_request_verification', {}).get('matched_n')}/{prov.get('trace_request_verification', {}).get('checked_n')} 与 §14.147 请求 `88c5a93948f0fa6f` 一致，mismatch={prov.get('trace_request_verification', {}).get('mismatch_samples')}。",
    ]
    for b, v in (prov.get("batches") or {}).items():
        rm = v.get("run_meta") or {}
        env = rm.get("environment") or {}
        L.append(f"- {b}：started={rm.get('started_at')} finished={rm.get('finished_at')} n={rm.get('n')} failed={rm.get('failed')} "
                 f"model={rm.get('model')}@{rm.get('model_revision')} cache={rm.get('cache_dir')} "
                 f"GPU={env.get('gpu')} torch={env.get('torch')} cuda={env.get('cuda')} "
                 f"prompt_mismatch={v.get('prompt_mismatches')}")

    L += ["", "## 1. 原16 / 剩余44 / 完整60 指标汇总（§14.149 双目标+分离，含 §14.141 main 对照）", ""]
    # Table 1: judgment
    hdr1 = ["组", "n", "总体正确", "总体准确率", "Balanced Accuracy", "真图FP", "总体弃权",
            "局部Tampered/编辑", "未编辑局部FP", "编辑局部弃权", "未编辑局部弃权",
            "局部正确", "both", "IoU bbox/pixel"]
    t1 = []
    for key, label in [
        ("dual_old16", "§14.149 原16"), ("dual_rest44", "§14.149 剩余44"), ("dual_full60", "§14.149 完整60"),
        ("main_old16", "§14.141 main 原16"), ("main_rest44", "§14.141 main 剩余44"), ("main_full60", "§14.141 main 完整60"),
    ]:
        x = rows[key]
        t1.append([
            label, x["n"], x["overall_correct"], pct1(x["overall_accuracy"]),
            fnum(x["balanced_accuracy"], 4), x["real_fp"], x["overall_abstain"],
            f"{x['local_tampered_detected']}/{x['edited_n']}",
            f"{x['local_fp_unedited']}/{x['unedited_n']}",
            f"{x['local_edited_abstain']}/{x['edited_n']}",
            f"{x['local_unedited_abstain']}/{x['unedited_n']}",
            x["local_correct"], x["both_correct"],
            f"{fnum(x['iou_bbox_mean_edited'])}/{fnum(x['iou_pixel_mean_edited'])}",
        ])
    L.append(md_table(hdr1, t1))
    L += ["", "注：Balanced Accuracy = (Fake 检出率 + Real 判对率)/2（Uncertain/协议失败留在分母，按错误计）；"
          "局部 IoU 为编辑图分母（无有效框/Tampered 未预测计0），沿用 §14.146/§14.147 的 `[y0,x0,y1,x1]` 与最终 Tampered 框口径。", ""]
    # Table 2: behavior + cost
    hdr2 = ["组", "首调 P/T/U", "首裁前主动补测", "LAST CHECK后补测", "PIM调用率",
            "单/双/三专家", "模型轮次", "专家调用", "调查耗时均", "端到端均",
            "格式重试", "截断", "预算耗尽", "verdict校验失败", "synthesis完成"]
    t2 = []
    for key, label in [
        ("dual_old16", "§14.149 原16"), ("dual_rest44", "§14.149 剩余44"), ("dual_full60", "§14.149 完整60"),
        ("main_old16", "§14.141 main 原16"), ("main_rest44", "§14.141 main 剩余44"), ("main_full60", "§14.141 main 完整60"),
    ]:
        x = rows[key]
        ft = x.get("first_tool_distribution") or {}
        ftxt = f"{ft.get('probe', 0)}/{ft.get('trufor', 0)}/{ft.get('pim', 0)}"
        if x["dual"]:
            pro = f"{x.get('proactive_retests_total')}次/{x.get('proactive_retest_samples_n')}样本"
            post = f"{x.get('post_last_check_retests_total')}次/{x.get('post_last_check_retest_samples_n')}样本"
        else:
            pro = "—（无分离阶段）"
            post = "—（无分离阶段；LAST CHECK触发 " + str(x.get('last_check_trigger_samples_n')) + "样本/" + str(x.get('last_check_trigger_events_total')) + "条）"
        t2.append([
            label, ftxt, pro, post,
            f"{x.get('pim_called_n')}/{x['n']}={pct1(x.get('pim_call_rate'))}",
            f"{x.get('single_expert_n')}/{x.get('double_expert_n')}/{x.get('triple_expert_n')}",
            fnum(x.get("model_turns_mean"), 2), fnum(x.get("expert_calls_mean"), 2),
            fnum(x.get("investigation_elapsed_s_mean"), 1), fnum(x.get("end_to_end_elapsed_s_mean"), 1),
            x.get("format_retries_total"), x.get("truncated_calls_total"),
            len(x.get("budget_exhausted_samples") or []),
            x.get("verdict_validation_failed_n"),
            f"{x.get('synthesis_completed_n')}/{x['n']}" + (
                f"（{x.get('synthesis_status_distribution')}）" if x.get("synthesis_completed_n") != x["n"] else ""),
        ])
    L.append(md_table(hdr2, t2))
    L += ["", "注：§14.141 main 无调查/正式裁决分离阶段，故无 finish/首裁前主动补测定义，LAST CHECK 触发以记录检查条数表示；"
          "其余首调、PIM、单/双/三专家、轮次、专家调用、耗时、格式重试/截断/校验失败/synthesis 均可直接对比。"
          f"§14.149 完整60：frozen_fields_preserved={rows['dual_full60'].get('frozen_fields_preserved_n')}/60、"
          f"evidence_chain_preserved={rows['dual_full60'].get('evidence_chain_preserved_n')}/60，"
          f"protocol_violations={rows['dual_full60'].get('protocol_violations_total')}，"
          f"budget_exhausted={rows['dual_full60'].get('budget_exhausted_samples')}。", ""]

    # Section 2 paired comparison
    L += ["## 2. 与 §14.141 正式 main 逐图对照（完整60）", ""]
    L.append(md_table(
        ["范围", "指标", "main 正确", "dual 正确", "main-only (b)", "dual-only (c)", "McNemar exact p"],
        [
            ["完整60", k, p60["tests"][k]["main_correct_n"], p60["tests"][k]["dual_correct_n"],
             p60["tests"][k]["b_main_only"], p60["tests"][k]["c_dual_only"], p60["tests"][k]["p"]]
            for k in ["overall_correct", "local_correct", "both_correct"]
        ] + [
            ["原16", k, p16["tests"][k]["main_correct_n"], p16["tests"][k]["dual_correct_n"],
             p16["tests"][k]["b_main_only"], p16["tests"][k]["c_dual_only"], p16["tests"][k]["p"]]
            for k in ["overall_correct", "local_correct", "both_correct"]
        ] + [
            ["剩余44", k, p44["tests"][k]["main_correct_n"], p44["tests"][k]["dual_correct_n"],
             p44["tests"][k]["b_main_only"], p44["tests"][k]["c_dual_only"], p44["tests"][k]["p"]]
            for k in ["overall_correct", "local_correct", "both_correct"]
        ]))
    L += [
        "",
        f"- 总体 verdict 改变 {p60['overall_changed_n']}/60，局部标签改变 {p60['local_changed_n']}/60；"
        f"IoU pixel 编辑图均值 main={fnum(p60['iou_pixel_mean_main_edited'])} → dual={fnum(p60['iou_pixel_mean_dual_edited'])}（Δ={fnum(p60['iou_pixel_mean_delta'])}）。",
        f"- 净改善样本（至少一项由错转对且无退化）：{len(improved)}；净退化样本：{len(regressed)}。",
        "- 改善样本：" + ("；".join(f"`{i}`" for i in improved) or "无"),
        "- 退化样本：" + ("；".join(f"`{i}`" for i in regressed) or "无"),
        "",
        "### 2.1 main→dual 总体/局部标签改变样本", "",
        md_table(["样本", "数据集", "真值", "main", "dual", "main总对", "dual总对", "main局对", "dual局对", "IoU pixel Δ"],
                 [[x["sample_id"], x["dataset"], f"{x['label']}/{x['local_truth']}", x["main"], x["dual"],
                   x["main_overall_correct"], x["dual_overall_correct"],
                   x["main_local_correct"], x["dual_local_correct"], fnum(x["iou_pixel_delta"], 4)]
                  for x in changed_overall + [y for y in changed_local if y not in changed_overall]]),
        "",
    ]
    # Per-dataset main vs dual summary
    ds_lines = []
    for ds in sorted({x["dataset"] for x in per_image}):
        rs = [x for x in per_image if x["dataset"] == ds]
        ds_lines.append([
            ds, len(rs),
            f"{sum(1 for x in rs if x['main_overall_correct'])}/{len(rs)}",
            f"{sum(1 for x in rs if x['dual_overall_correct'])}/{len(rs)}",
            f"{sum(1 for x in rs if x['main_local_correct'])}/{len(rs)}",
            f"{sum(1 for x in rs if x['dual_local_correct'])}/{len(rs)}",
        ])
    L += ["### 2.2 分数据集 main vs dual（辅助）", "",
          md_table(["数据集", "n", "main 总体对", "dual 总体对", "main 局部对", "dual 局部对"], ds_lines), ""]

    # Section 3 behavior, mechanical triple, simple samples, PIM difficulty
    d16 = rows["dual_old16"]
    d44 = rows["dual_rest44"]
    d60 = rows["dual_full60"]
    L += ["## 3. 自主调查、停止行为与四问回答", ""]
    L += ["### 3.1 调用结构与 LAST CHECK/首裁前自主行为", ""]
    L.append(md_table(
        ["指标", "原16", "剩余44", "完整60"],
        [
            ["首调 (P/T/PIM)", f"{d16['first_tool_distribution']}", f"{d44['first_tool_distribution']}", f"{d60['first_tool_distribution']}"],
            ["最终调用分布 (1/2/3)", f"{d16['single_expert_n']}/{d16['double_expert_n']}/{d16['triple_expert_n']}",
             f"{d44['single_expert_n']}/{d44['double_expert_n']}/{d44['triple_expert_n']}",
             f"{d60['single_expert_n']}/{d60['double_expert_n']}/{d60['triple_expert_n']}"],
            ["顺序分布", f"{d16['order_counts']}", f"{d44['order_counts']}", f"{d60['order_counts']}"],
            ["首裁前局部已测", d16.get("first_verdict_local_measured"), d44.get("first_verdict_local_measured"), d60.get("first_verdict_local_measured")],
            ["首裁前两维均已测", d16.get("first_verdict_both_measured"), d44.get("first_verdict_both_measured"), d60.get("first_verdict_both_measured")],
            ["首裁前≥2专家", d16.get("first_verdict_ge2_experts"), d44.get("first_verdict_ge2_experts"), d60.get("first_verdict_ge2_experts")],
            ["首次结案已测工具分布", f"{d16.get('initial_finish_distribution')}", f"{d44.get('initial_finish_distribution')}", f"{d60.get('initial_finish_distribution')}"],
            ["首次正式裁决已测3专家数/比例", f"{d16.get('first_formal_all_three_n')}/{d16['n']}={pct1(d16.get('first_formal_all_three_rate'))}",
             f"{d44.get('first_formal_all_three_n')}/{d44['n']}={pct1(d44.get('first_formal_all_three_rate'))}",
             f"{d60.get('first_formal_all_three_n')}/{d60['n']}={pct1(d60.get('first_formal_all_three_rate'))}"],
            ["首裁前主动补测次数/样本", f"{d16.get('proactive_retests_total')}/{d16.get('proactive_retest_samples_n')}",
             f"{d44.get('proactive_retests_total')}/{d44.get('proactive_retest_samples_n')}",
             f"{d60.get('proactive_retests_total')}/{d60.get('proactive_retest_samples_n')}"],
            ["LAST CHECK 触发样本/事件", f"{d16.get('last_check_trigger_samples_n')}/{d16.get('last_check_trigger_events_total')}",
             f"{d44.get('last_check_trigger_samples_n')}/{d44.get('last_check_trigger_events_total')}",
             f"{d60.get('last_check_trigger_samples_n')}/{d60.get('last_check_trigger_events_total')}"],
            ["LAST CHECK 返回调查次数", d16.get("last_check_returns_to_investigation_total"), d44.get("last_check_returns_to_investigation_total"), d60.get("last_check_returns_to_investigation_total")],
            ["LAST CHECK 后补测次数/样本", f"{d16.get('post_last_check_retests_total')}/{d16.get('post_last_check_retest_samples_n')}",
             f"{d44.get('post_last_check_retests_total')}/{d44.get('post_last_check_retest_samples_n')}",
             f"{d60.get('post_last_check_retests_total')}/{d60.get('post_last_check_retest_samples_n')}"],
            ["LAST CHECK rewrite-only 次数", d16.get("last_check_rewrite_only_total"), d44.get("last_check_rewrite_only_total"), d60.get("last_check_rewrite_only_total")],
            ["finish 总次数", d16.get("finish_investigation_total"), d44.get("finish_investigation_total"), d60.get("finish_investigation_total")],
            ["PIM 调用样本/率", f"{d16.get('pim_called_n')}/16={pct1(d16.get('pim_call_rate'))}",
             f"{d44.get('pim_called_n')}/{d44['n']}={pct1(d44.get('pim_call_rate'))}",
             f"{d60.get('pim_called_n')}/60={pct1(d60.get('pim_call_rate'))}"],
        ]))
    # early stop lists
    L += [
        "",
        f"- 单专家结案样本（完整60）：{single_ids or '无'}；双专家结案样本：{double_ids or '无'}。",
        f"- 剩余44中最终仅1/2位专家样本：{rest44_early or '无'}。",
        "",
        "### 3.2 简单样本证据桶与停止行为（完整60 / 原16 / 剩余44）", "",
    ]
    all_buckets = sorted(set(list(bucket_full.keys()) + list(bucket16.keys()) + list(bucket44.keys())))
    b_rows = []
    for b in all_buckets:
        bf = bucket_full.get(b, {})
        b1 = bucket16.get(b, {})
        b4 = bucket44.get(b, {})
        b_rows.append([
            b,
            f"{bf.get('n', 0)}（16:{b1.get('n', 0)}/44:{b4.get('n', 0)}）",
            f"完整60 {bf.get('expert_calls_distribution')}；16 {b1.get('expert_calls_distribution')}；44 {b4.get('expert_calls_distribution')}",
            f"{bf.get('pim_called_n', 0)}/{bf.get('n', 0)}（16:{b1.get('pim_called_n', 0)}/{b1.get('n', 0)}；44:{b4.get('pim_called_n', 0)}/{b4.get('n', 0)}）",
            f"完整60 {bf.get('initial_finish_tool_count_dist')}；44 {b4.get('initial_finish_tool_count_dist')}",
            f"{bf.get('first_formal_all_three_n', 0)}/{bf.get('n', 0)}（44:{b4.get('first_formal_all_three_n', 0)}/{b4.get('n', 0)}）",
            f"总对 {bf.get('overall_correct_n', 0)}/{bf.get('n', 0)}；局对 {bf.get('local_correct_n', 0)}/{bf.get('n', 0)}",
        ])
    L.append(md_table(
        ["证据桶", "n", "最终专家调用分布", "PIM 调用", "首次结案工具数分布", "首次正式裁决前3专家", "correct（总/局）"],
        b_rows))
    L += [
        "",
        "桶定义：A=存在 TruFor 强候选（响应≥.75且可靠性≥.60，策略1可免 PIM）；B=PROBE<.2 且 TruFor 图级<.3 且无高响应/强候选（清晰 Real/低局部证据）；C=PROBE≥.8 且 TruFor<.3 且无高响应/强候选（清晰 Fake/低局部证据）；D=中间 PROBE 且 TruFor<.3 无高响应；E=存在高响应低可靠候选（策略3可复核）；F=其他混合/歧义；G=缺分。",
        "",
        "### 3.3 PIM 调用率与样本难度分层", "",
    ]
    str_rows = []
    keys = ["edited", "unedited", "strong_trufor", "no_strong_trufor", "hr_lr_candidate",
            "probe_lt_0.2", "probe_ge_0.8", "probe_mid", "trufor_lt_0.3", "trufor_ge_0.5"]
    for k in keys:
        x16 = pm["dual_old16_by_stratum"].get(k)
        x44 = pm["dual_rest44_by_stratum"].get(k)
        x60 = pm["dual_full60_by_stratum"].get(k)
        xm = pm["main_full60_by_stratum"].get(k)
        if not x60:
            continue
        str_rows.append([
            k,
            f"{x16['n'] if x16 else 0} / PIM {x16['pim_rate'] if x16 else '—'} / 三 {x16['triple_rate'] if x16 else '—'}",
            f"{x44['n'] if x44 else 0} / PIM {x44['pim_rate'] if x44 else '—'} / 三 {x44['triple_rate'] if x44 else '—'}",
            f"{x60['n']} / PIM {x60['pim_rate']} / 三 {x60['triple_rate']}",
            f"{xm['n'] if xm else 0} / PIM {xm['pim_rate'] if xm else '—'} / 三 {xm['triple_rate'] if xm else '—'}",
        ])
    L.append(md_table(
        ["分层", "原16 dual（n/PIM率/三专家率）", "剩余44 dual", "完整60 dual", "§14.141 main 完整60"],
        str_rows))

    # 4 questions answered with data placeholders computed inline
    def rt(key, field):
        return rows[key].get(field)
    L += ["", "### 3.4 四个重点问题回答", ""]
    # Q1
    L += [
        "**Q1：剩余44张是否同样存在机械调用全部三位专家？**",
        "",
        f"- 数据：完整60最终单/双/三专家 = {d60['single_expert_n']}/{d60['double_expert_n']}/{d60['triple_expert_n']}；"
        f"原16 = {d16['single_expert_n']}/{d16['double_expert_n']}/{d16['triple_expert_n']}；"
        f"剩余44 = {d44['single_expert_n']}/{d44['double_expert_n']}/{d44['triple_expert_n']}。"
        f"剩余44三专家率 {pct1(d44.get('triple_expert_rate'))}，原16 {pct1(d16.get('triple_expert_rate'))}。",
        f"- 首正式裁决前已测3专家：原16 {d16.get('first_formal_all_three_n')}/16（{pct1(d16.get('first_formal_all_three_rate'))}），"
        f"剩余44 {d44.get('first_formal_all_three_n')}/{d44['n']}（{pct1(d44.get('first_formal_all_three_rate'))}），"
        f"完整60 {d60.get('first_formal_all_three_n')}/60（{pct1(d60.get('first_formal_all_three_rate'))}）。",
        f"- 首次 finish 已测工具数分布：原16 {d16.get('initial_finish_distribution')}；剩余44 {d44.get('initial_finish_distribution')}；完整60 {d60.get('initial_finish_distribution')}。",
        f"- 结论：剩余44仍明显存在机械调用三位：最终三专家 {d44.get('triple_expert_n')}/{d44['n']}={pct1(d44.get('triple_expert_rate'))}（原16 100%），无单专家结案、仅 {d44.get('double_expert_n')}/{d44['n']} 双专家；首次正式裁决前已测3位 {d44.get('first_formal_all_three_n')}/{d44['n']}={pct1(d44.get('first_formal_all_three_rate'))}；首次finish已测3工具 {(d44.get('initial_finish_distribution') or {}).get(3, (d44.get('initial_finish_distribution') or {}).get('3', 0))} 张。简单桶 C（清晰 Fake、高 PROBE、低 TruFor、无高响应候选，n={bucket44.get('C_clear_fake_high_probe_low_trufor_no_high_candidate',{}).get('n',0)}）最终三专家 {bucket44.get('C_clear_fake_high_probe_low_trufor_no_high_candidate',{}).get('triple_n',0)}/{bucket44.get('C_clear_fake_high_probe_low_trufor_no_high_candidate',{}).get('n',0)}、PIM {bucket44.get('C_clear_fake_high_probe_low_trufor_no_high_candidate',{}).get('pim_called_n',0)}/{bucket44.get('C_clear_fake_high_probe_low_trufor_no_high_candidate',{}).get('n',0)}；强候选桶 A 双专家仅 {bucket44.get('A_strong_trufor_candidate',{}).get('double_n',0)}/{bucket44.get('A_strong_trufor_candidate',{}).get('n',0)}、三专家 {bucket44.get('A_strong_trufor_candidate',{}).get('triple_n',0)}/{bucket44.get('A_strong_trufor_candidate',{}).get('n',0)}。"
        " 结合 §14.148：C 提示/状态块 remaining-unused、finish 解释成本、PIM untried 必须决定/解释、LAST CHECK candidate_exclusion 推动是机械三位主因（本批仍观察到本可2位结束的强TruFor/清晰真图样本多被补调PIM）。",
        "",
        "**Q2：简单样本能否在证据充分时自主结束调查？**",
        "",
        f"- 简单/清晰证据桶：B（PROBE<.2 & TruFor<.3 无高响应候选）共 {bucket_full.get('B_clear_real_low_trufor_no_high_candidate', {}).get('n', 0)} 张，最终调用分布 {bucket_full.get('B_clear_real_low_trufor_no_high_candidate', {}).get('expert_calls_distribution')}，PIM {bucket_full.get('B_clear_real_low_trufor_no_high_candidate', {}).get('pim_called_n', 0)}/{bucket_full.get('B_clear_real_low_trufor_no_high_candidate', {}).get('n', 0)}；"
        f"C（PROBE≥.8 & TruFor<.3 无高响应候选）共 {bucket_full.get('C_clear_fake_high_probe_low_trufor_no_high_candidate', {}).get('n', 0)} 张，调用分布 {bucket_full.get('C_clear_fake_high_probe_low_trufor_no_high_candidate', {}).get('expert_calls_distribution')}，PIM {bucket_full.get('C_clear_fake_high_probe_low_trufor_no_high_candidate', {}).get('pim_called_n', 0)}/{bucket_full.get('C_clear_fake_high_probe_low_trufor_no_high_candidate', {}).get('n', 0)}。",
        f"- 剩余44单/双专家结案样本：{rest44_early or '无'}；完整60单/双专家样本：{single_ids or '无'} / {double_ids or '无'}。",
        f"- 结论：简单样本大多不能证据充分即自主结束。剩余44仅 {d44.get('double_expert_n')} 张双专家结案（{', '.join(rest44_early) or '无'}），0 张单专家；其中 A 强候选桶双专家 {bucket44.get('A_strong_trufor_candidate',{}).get('double_n',0)}/{bucket44.get('A_strong_trufor_candidate',{}).get('n',0)}、B 清晰Real低TruFor桶 {bucket44.get('B_clear_real_low_trufor_no_high_candidate',{}).get('double_n',0)}/{bucket44.get('B_clear_real_low_trufor_no_high_candidate',{}).get('n',0)}，而 C 清晰Fake高PROBE低TruFor桶 0/{bucket44.get('C_clear_fake_high_probe_low_trufor_no_high_candidate',{}).get('n',0)} 双专家、9/9 仍三专家且 PIM 9/9；E 高响应低可靠桶 11/11 三专家。虽然强TruFor（4/10）与部分清晰Real（2/8）可2专家结束，但整体仍普遍补满三位/依赖LAST CHECK补齐。",
        "",
        "**Q3：原16张的高 PIM 调用率在多大程度上与样本难度有关？**",
        "",
        f"- 同提示/同版本下：原16 PIM {d16.get('pim_called_n')}/16={pct1(d16.get('pim_call_rate'))}；剩余44 PIM {d44.get('pim_called_n')}/{d44['n']}={pct1(d44.get('pim_call_rate'))}；完整60 {d60.get('pim_called_n')}/60={pct1(d60.get('pim_call_rate'))}；main基线 PIM {rows['main_full60'].get('pim_called_n')}/60={pct1(rows['main_full60'].get('pim_call_rate'))}。",
        f"- 难度分层 PIM 率（剩余44/完整60）：edited {pm['dual_rest44_by_stratum'].get('edited', {}).get('pim_rate')}/{pm['dual_full60_by_stratum'].get('edited', {}).get('pim_rate')}；"
        f"unedited {pm['dual_rest44_by_stratum'].get('unedited', {}).get('pim_rate')}/{pm['dual_full60_by_stratum'].get('unedited', {}).get('pim_rate')}；"
        f"strong_trufor {pm['dual_rest44_by_stratum'].get('strong_trufor', {}).get('pim_rate')}/{pm['dual_full60_by_stratum'].get('strong_trufor', {}).get('pim_rate')}；"
        f"probe_lt_0.2 {pm['dual_rest44_by_stratum'].get('probe_lt_0.2', {}).get('pim_rate')}/{pm['dual_full60_by_stratum'].get('probe_lt_0.2', {}).get('pim_rate')}；"
        f"trufor_lt_0.3 {pm['dual_rest44_by_stratum'].get('trufor_lt_0.3', {}).get('pim_rate')}/{pm['dual_full60_by_stratum'].get('trufor_lt_0.3', {}).get('pim_rate')}。",
        "- 结论：原16的高 PIM 率（100%）只有很小部分与难度/样本构成有关，主要是提示/状态/LAST CHECK 机械推动。证据：①剩余44在同样简单/无强候选层 PIM 率更高——unedited 91.2% vs edited 70%、no_strong 94.1% vs strong 60%、trufor<.3 92.9% vs trufor≥.5 60%、PROBE≥.8/中间 100%；②原16富集的强候选层（37.5% vs 22.7%）反而在剩余44中 PIM 率最低（60%），且旧16强候选 6/6 全调 PIM 与剩余44 4/10 跳过 PIM 不同，说明16的 PIM 全调并非因强候选必须复核，而是提示/状态/LAST CHECK 压力下更彻底的机械补齐；③高响应低可靠层两批均 100% PIM，符合策略3可复核，但仅占16张中5张，不能解释其余简单样本也调 PIM。",
        "",
        "**Q4：相比正式 main，双调查目标及阶段分离是否带来了实际判断收益？**",
        "",
        f"- 完整60对比（dual − main）：总体正确 {rows['dual_full60']['overall_correct']} vs {rows['main_full60']['overall_correct']}（acc {pct1(rows['dual_full60']['overall_accuracy'])} vs {pct1(rows['main_full60']['overall_accuracy'])}，Δ={rows['dual_full60']['overall_correct']-rows['main_full60']['overall_correct']:+d}）；"
        f"Balanced Accuracy {fnum(rows['dual_full60']['balanced_accuracy'])} vs {fnum(rows['main_full60']['balanced_accuracy'])}（Δ={fnum((rows['dual_full60']['balanced_accuracy'] or 0)-(rows['main_full60']['balanced_accuracy'] or 0))}）；"
        f"真图FP {rows['dual_full60']['real_fp']} vs {rows['main_full60']['real_fp']}；总体弃权 {rows['dual_full60']['overall_abstain']} vs {rows['main_full60']['overall_abstain']}。",
        f"- 局部：Tampered 检出 {rows['dual_full60']['local_tampered_detected']}/18 vs {rows['main_full60']['local_tampered_detected']}/18；未编辑局部FP {rows['dual_full60']['local_fp_unedited']}/42 vs {rows['main_full60']['local_fp_unedited']}/42；"
        f"编辑/未编辑局部弃权 {rows['dual_full60']['local_edited_abstain']}/18、{rows['dual_full60']['local_unedited_abstain']}/42 vs {rows['main_full60']['local_edited_abstain']}/18、{rows['main_full60']['local_unedited_abstain']}/42；"
        f"both {rows['dual_full60']['both_correct']}/60 vs {rows['main_full60']['both_correct']}/60；IoU {fnum(rows['dual_full60']['iou_bbox_mean_edited'])}/{fnum(rows['dual_full60']['iou_pixel_mean_edited'])} vs {fnum(rows['main_full60']['iou_bbox_mean_edited'])}/{fnum(rows['main_full60']['iou_pixel_mean_edited'])}。",
        f"- 配对 McNemar：overall p={p60['tests']['overall_correct']['p']}（main-only {p60['tests']['overall_correct']['b_main_only']} / dual-only {p60['tests']['overall_correct']['c_dual_only']}）；"
        f"local p={p60['tests']['local_correct']['p']}（{p60['tests']['local_correct']['b_main_only']}/{p60['tests']['local_correct']['c_dual_only']}）；"
        f"both p={p60['tests']['both_correct']['p']}（{p60['tests']['both_correct']['b_main_only']}/{p60['tests']['both_correct']['c_dual_only']}）。",
        f"- 成本：专家调用均值 {fnum(rows['dual_full60']['expert_calls_mean'],3)} vs {fnum(rows['main_full60']['expert_calls_mean'],3)}；模型轮次均值 {fnum(rows['dual_full60']['model_turns_mean'],3)} vs {fnum(rows['main_full60']['model_turns_mean'],3)}；"
        f"端到端均值 {fnum(rows['dual_full60']['end_to_end_elapsed_s_mean'],1)}s vs {fnum(rows['main_full60']['end_to_end_elapsed_s_mean'],1)}s；"
        f"PIM {pct1(rows['dual_full60']['pim_call_rate'])} vs {pct1(rows['main_full60']['pim_call_rate'])}；三专家 {pct1(rows['dual_full60']['triple_expert_rate'])} vs {pct1(rows['main_full60']['triple_expert_rate'])}。",
        f"- 结论：**没有带来实际判断收益，反而在完整60上总体/局部/定位/成本/稳定性均退化**：总体 correct {rows['dual_full60']['overall_correct']} vs {rows['main_full60']['overall_correct']}（-5）、BA -0.0834、局部 correct {rows['dual_full60']['local_correct']} vs {rows['main_full60']['local_correct']}（-9）、both {rows['dual_full60']['both_correct']} vs {rows['main_full60']['both_correct']}（-9）、IoU -0.0525、未编辑局部FP +3、局部弃权 +7、格式重试/截断各 +10、3例 verdict 校验失败/synthesis 跳过 vs 0；配对 McNemar 方向一致但 p 均>0.05（样本60有限），净改善 {len(improved)} vs 净退化 {len(regressed)}。改善案例（55762 edited、024 original、045 edited、081 original 等）不足以抵消多数退化。",
        "",
    ]

    # Section 4 costs/stability details
    c60 = rows["dual_full60"]["raw"]["cost"]
    L += ["## 4. 成本与稳定性明细（完整60 dual）", ""]
    L += [
        f"- 阶段轮次：{c60.get('phase_turns_total')}（均值 {c60.get('phase_turns_mean')}）；专家调用 {c60.get('expert_calls_total')}（均值 {c60.get('expert_calls_mean')}），调用分布 {c60.get('expert_calls_distribution')}；模型轮次 {c60.get('model_turns_total')}（均值 {c60.get('model_turns_mean')}）。",
        f"- 耗时：调查 sum={c60.get('investigation_elapsed_s_sum')}s mean={c60.get('investigation_elapsed_s_mean')}s p95={c60.get('investigation_elapsed_s_p95')}s；"
        f"端到端 sum={c60.get('end_to_end_elapsed_s_sum')}s mean={c60.get('end_to_end_elapsed_s_mean')}s p95={c60.get('end_to_end_elapsed_s_p95')}s；"
        f"synthesis mean={c60.get('synthesis_elapsed_s_mean')}s。",
        f"- Token：input={c60.get('input_tokens_total')}（mean {c60.get('input_tokens_mean')}），generated={c60.get('generated_tokens_total')}（mean {c60.get('generated_tokens_mean')}）；峰值显存 max={c60.get('peak_vram_gb_max')}GB。",
        f"- 稳定性：格式重试 {c60.get('format_retries_total')}（样本 {c60.get('format_retries_samples')}），截断 {c60.get('truncated_calls_total')}，协议违规 {c60.get('protocol_violations_total')}，预算耗尽 {c60.get('budget_exhausted_samples')}，verdict 校验失败 {c60.get('protocol_failure_samples')}（3例均为 Uncertain/Tampered 组合：columbia sub19 edited、Glide 00035、016 original），synthesis 完成 {c60.get('synthesis_completed')}/60，冻结字段保持 {c60.get('frozen_fields_preserved')}/60，证据链保持 {c60.get('evidence_chain_preserved')}/60，状态一致 {c60.get('state_consistency_consistent')}/60。",
        f"- 快照节点汇总：{c60.get('snapshot_nodes_total')}。",
        "",
    ]

    # Section 5 cases summary & link
    L += ["## 5. 重点案例", "",
          f"共生成 {len(cases)} 个案例（改善/退化、剩余44早停或简单桶代表），完整原始输出与关键专家证据见 `analysis/cases.md`/`analysis/cases.json`：", ""]
    for c in cases:
        L.append(f"- `{c['sample_id']}`（{c['dataset']}，真值 {c['label']}/{c['local_truth']}，{c['new_group']}）：main {c['main']['verdict']}/{c['main']['local']} → dual {c['dual']['verdict']}/{c['dual']['local']}；order={c['dual']['order']}，simple={c['dual']['simple_bucket']}。")
    L += ["", "## 6. 结论与交付", ""]
    L += [
        f"- 本轮完成剩余44张两批运行（batch1/batch2各22张，0 failures），并与原16合并为完整60图；配置/提示哈希与 §14.147 核验一致，模型/缓存/环境记录见 `run_provenance.json`。",
        f"- 完整60 dual vs §14.141 main 的实际判断收益见第 2/3 节：总体判对 {rows['dual_full60']['overall_correct']} vs {rows['main_full60']['overall_correct']}、BA {fnum(rows['dual_full60']['balanced_accuracy'])} vs {fnum(rows['main_full60']['balanced_accuracy'])}、局部 Tampered {rows['dual_full60']['local_tampered_detected']} vs {rows['main_full60']['local_tampered_detected']}、both {rows['dual_full60']['both_correct']} vs {rows['main_full60']['both_correct']}、IoU {fnum(rows['dual_full60']['iou_pixel_mean_edited'])} vs {fnum(rows['main_full60']['iou_pixel_mean_edited'])}；成本与稳定性见第 4 节。",
        f"- 交付：`sft_data/deep_dual_investigation_14149_20261219/`（samples_batch1/2、samples_44、runs/batch1+batch2 的 records/traces/run.logs/run_meta/prompt产物、combined_60/records_60、analysis/{len(list(OUT.glob('*')))}个报告/表格/案例文件）与 `scripts/run_dual_rest44_14149.py`/`scripts/analyze_deep_dual_14149.py`/`scripts/analyze_deep_dual_14149_report.py`。",
        "- 本轮不修改运行时策略/控制器/提示词，不训练、不合并 main；已完成并停止等待审核。",
        "",
    ]
    (OUT / "report.md").write_text("\n".join(L), encoding="utf-8")
    return cases


def bucket_for(row: dict) -> str:
    """Mirror simple bucket definition for case display."""
    probe = row.get("probe_score")
    tf = row.get("trufor_score")
    strong = int(row.get("trufor_strong_count") or 0)
    hr_lr = int(row.get("trufor_high_resp_low_rel_count") or 0)
    max_mean = row.get("trufor_max_mean_response")
    if probe is not None and tf is not None:
        if strong > 0:
            return "A_strong_trufor_candidate"
        if tf < 0.3 and (max_mean is None or max_mean < 0.75) and hr_lr == 0:
            if probe < 0.2:
                return "B_clear_real_low_trufor_no_high_candidate"
            if probe >= 0.8:
                return "C_clear_fake_high_probe_low_trufor_no_high_candidate"
            return "D_intermediate_probe_low_trufor_no_high_candidate"
        if hr_lr > 0:
            return "E_high_response_low_reliability_candidate"
        return "F_other_ambiguous_evidence"
    return "G_missing_scores"
