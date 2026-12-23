#!/usr/bin/env python3
"""§14.176 three-arm analysis: A0 (§14.174 main), A1 (§14.175), A2 (§14.176).

Reads existing records/traces; no model calls.  Produces per-image metrics
(tokens, turns, calls, wall time, outcomes, spatial understanding, adoption),
single-expert equality checks, prompt/evidence size comparisons, and saved
prompt/report comparisons for 21781/1002/bb29.
"""
from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import analyze_spatial_real_compare_14175 as A  # noqa: E402

OUT_DEFAULT = ROOT / ("sft_data/spatial_evidence_coverage_14175_20261223/"
                      "real_compare")
TRUTH_PATH = ROOT / "dataset/eval80_standardized/offline/truth.json"
KEY_SAMPLES = ["d65c4d2827e6735fec67", "1002b0012ba52394e29a",
               "bb29d2110f918ca9a06d"]
DUAL_SAMPLES = ["d65c4d2827e6735fec67", "1a4ee05b9cc22fbf8fff",
                "1dcc59f630a123e8cc3a", "1002b0012ba52394e29a",
                "bb29d2110f918ca9a06d"]


def _read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write_json(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def _write_csv(path: Path, rows, fields=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = []
        for row in rows:
            for key in row:
                if key not in fields:
                    fields.append(key)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({
                k: (json.dumps(v, ensure_ascii=False)
                    if isinstance(v, (dict, list)) else v)
                for k, v in row.items()})


def _last_prompt_text(trace: dict) -> str:
    calls = ((trace or {}).get("metadata") or {}).get("model_calls") or []
    for call in reversed(calls):
        if isinstance(call, dict) and call.get("prompt_text"):
            return str(call["prompt_text"])
    return ""


def _pim_prompt_text(trace: dict) -> str:
    calls = ((trace or {}).get("metadata") or {}).get("model_calls") or []
    for call in calls:
        if not isinstance(call, dict):
            continue
        prompt = str(call.get("prompt_text") or "")
        if '"expert": "pim"' in prompt:
            return prompt
    return _last_prompt_text(trace)


def _pim_visible_json(trace: dict) -> dict:
    for turn in A._conversations(trace):
        value = str(turn.get("value") or "")
        if value.startswith('{"evidence_id"'):
            try:
                obj = json.loads(value)
            except Exception:  # noqa: BLE001
                continue
            if obj.get("expert") == "pim":
                return obj
    return {}


def _response_texts(trace: dict):
    return [str(t.get("value") or "") for t in A._conversations(trace)
            if t.get("from") in ("gpt", "assistant")]


def _extra_arm_metrics(rec, trace):
    m = A._extract_arm("", rec, trace, {}) if False else {}
    # Token/cost metrics
    calls = ((trace or {}).get("metadata") or {}).get("model_calls") or []
    inputs = []
    for call in calls:
        if not isinstance(call, dict):
            continue
        stats = call.get("input_stats") or {}
        if isinstance(stats.get("input_tokens"), (int, float)):
            inputs.append(int(stats["input_tokens"]))
    cumulative = rec.get("input_tokens")
    if not isinstance(cumulative, (int, float)):
        cumulative = sum(inputs)
    pim_vis = _pim_visible_json(trace)
    pim_vis_str = json.dumps(pim_vis, ensure_ascii=False) if pim_vis else ""
    notes = A._hint_notes(trace)
    pim_notes = [str(n.get("note") or "") for n in notes
                 if "本次 `pim`" in str(n.get("note") or "")]
    last_prompt = _last_prompt_text(trace)
    pim_prompt = _pim_prompt_text(trace) if pim_vis else ""
    synth_calls = ((trace or {}).get("metadata") or {}
                   ).get("independent_synthesis_calls") or []
    synth_prompt_text = (str(synth_calls[0].get("prompt_text") or "")
                         if synth_calls else "")
    response_texts = _response_texts(trace)
    partial_confusion = False
    for text in response_texts:
        for sentence in re.split(r"[。；;\n!?！？]+", text):
            if ("partial_overlap" in sentence
                    and re.search(r"(?:无|没有|不)[^。；\n]{0,10}(?:交集|重叠|重叠)",
                                  sentence)
                    and not re.search(r"未合并|不是|并非|不能", sentence)):
                partial_confusion = True
    return {
        "input_tokens_cumulative": int(cumulative) if isinstance(cumulative, (int, float)) else None,
        "last_turn_input_tokens": inputs[-1] if inputs else None,
        "max_turn_input_tokens": max(inputs) if inputs else None,
        "per_turn_input_tokens": inputs,
        "generated_tokens": rec.get("generated_tokens"),
        "synthesis_input_tokens": rec.get("synthesis_input_tokens"),
        "synthesis_generated_tokens": rec.get("synthesis_generated_tokens"),
        "model_turns": rec.get("model_turns"),
        "expert_calls": rec.get("expert_calls"),
        "total_elapsed_s": rec.get("total_elapsed_s"),
        "synthesis_status": rec.get("synthesis_status"),
        "pim_visible_json_chars": len(pim_vis_str),
        "pim_note_chars": len(pim_notes[0]) if pim_notes else 0,
        "pim_decision_prompt_chars": len(pim_prompt),
        "last_prompt_chars": len(last_prompt),
        "last_prompt_spatial_relation_count": last_prompt.count("spatial_relation"),
        "last_prompt_merged_count": last_prompt.count("merged_by_existing_rule"),
        "last_prompt_mask_iou_count": last_prompt.count("mask_iou"),
        "last_prompt_spatial_evidence_count": last_prompt.count("spatial_evidence"),
        "last_prompt_containment_count": last_prompt.count("containment"),
        "last_prompt_partial_overlap_count": last_prompt.count("partial_overlap"),
        "synthesis_prompt_chars": len(synth_prompt_text),
        "synthesis_prompt_sha256": (synth_calls[0].get("prompt_sha256")
                                    if synth_calls else None),
        "partial_overlap_no_intersection_confusion": partial_confusion,
        "raw_outputs": [c.get("raw_output") for c in
                        (((trace or {}).get("metadata") or {}).get(
                            "model_calls") or []) if isinstance(c, dict)],
        "report_sha256": hashlib.sha256(
            str(rec.get("report") or "").encode("utf-8")).hexdigest(),
        "synthesis_text_sha256": hashlib.sha256(
            str(rec.get("synthesis_output_text") or "").encode("utf-8")).hexdigest(),
    }


def _extract_arm(sid, rec, trace, truth):
    if not rec:
        return {}
    m = A._extract_arm(sid, rec, trace, truth)
    raw = m.pop("_raw", {})
    m.pop("relations", None)
    m.update(_extra_arm_metrics(rec, trace))
    m["_raw"] = raw
    return m


def _dump_key_prompt_artifacts(out: Path, sid: str, arm: str,
                               rec: dict, trace: dict, truth: dict):
    base = out / "prompts" / sid
    base.mkdir(parents=True, exist_ok=True)
    pim_prompt = _pim_prompt_text(trace)
    last_prompt = _last_prompt_text(trace)
    (base / f"{arm}_pim_decision_prompt.txt").write_text(
        pim_prompt, encoding="utf-8")
    (base / f"{arm}_last_prompt.txt").write_text(last_prompt, encoding="utf-8")
    # Exact PIM model-visible evidence turn + state/deep-note turns.
    conv = A._conversations(trace)
    pim_turn_idx = None
    for idx, turn in enumerate(conv):
        value = str(turn.get("value") or "")
        if value.startswith('{"evidence_id"') and '"expert": "pim"' in value:
            pim_turn_idx = idx
    turn_lines = []
    if pim_turn_idx is not None:
        for turn in conv[pim_turn_idx:pim_turn_idx + 4]:
            if turn.get("from") not in ("user",):
                break
            turn_lines.append(str(turn.get("value") or ""))
    (base / f"{arm}_pim_evidence_turns.txt").write_text(
        "\n\n=== TURN ===\n\n".join(turn_lines), encoding="utf-8")
    report = {
        "sample_id": sid, "arm": arm,
        "truth": {"label": truth.get("label"),
                  "local": truth.get("local"),
                  "dataset": truth.get("dataset"),
                  "source_id": truth.get("source_id")},
        "verdict": rec.get("verdict"),
        "local_manipulation": rec.get("local_manipulation"),
        "certainty": rec.get("certainty"),
        "suspicious_regions": rec.get("suspicious_regions"),
        "reasoning": rec.get("reasoning"),
        "report": rec.get("report"),
        "synthesis_status": rec.get("synthesis_status"),
        "synthesis_output_text": rec.get("synthesis_output_text"),
        "evidence_check_status": rec.get("evidence_check_status"),
        "verdict_validation_failed": rec.get("verdict_validation_failed"),
        "input_tokens": rec.get("input_tokens"),
        "synthesis_input_tokens": rec.get("synthesis_input_tokens"),
        "total_elapsed_s": rec.get("total_elapsed_s"),
        "last_turn_input_tokens": ((dict(i) for i in []), None)[1],
    }
    report["last_turn_input_tokens"] = None
    calls = ((trace or {}).get("metadata") or {}).get("model_calls") or []
    inputs = []
    for call in calls:
        if isinstance(call, dict):
            v = (call.get("input_stats") or {}).get("input_tokens")
            if isinstance(v, (int, float)):
                inputs.append(int(v))
    report["last_turn_input_tokens"] = inputs[-1] if inputs else None
    _write_json(base / f"{arm}_final_report.json", report)
    md = [
        f"# {sid} — {arm}",
        f"Truth: {truth.get('label')} / {truth.get('local')}",
        f"Verdict: {rec.get('verdict')} / {rec.get('local_manipulation')}",
        "",
        "## Report", str(rec.get("report") or ""), "",
        "## Reasoning", str(rec.get("reasoning") or ""), "",
        "## Synthesis", str(rec.get("synthesis_output_text") or ""), "",
    ]
    (base / f"{arm}_final_report.md").write_text(
        "\n".join(md), encoding="utf-8")


def _mean(vals):
    vals = [float(v) for v in vals if isinstance(v, (int, float))]
    return round(sum(vals) / len(vals), 4) if vals else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=OUT_DEFAULT)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    root = args.root.resolve()
    out = (args.out or (root / "analysis_14176")).resolve()
    out.mkdir(parents=True, exist_ok=True)
    truth_all = {t["sample_id"]: t for t in _read_json(TRUTH_PATH)}
    arms = {
        "A0": "A0_deep_vllm_d",
        "A1": "A1_deep_vllm_d",
        "A2": "A2_deep_vllm_d",
    }
    loaded = {}
    for arm, dirname in arms.items():
        recs, traces = A._load_arm(root / dirname)
        loaded[arm] = (recs, traces)
    sids = sorted(loaded["A2"][0]) or sorted(loaded["A0"][0])
    rows = []
    single_rows = []
    dual_rows = []
    detail = {}
    for sid in sids:
        truth = truth_all[sid]
        row = {
            "sample_id": sid, "dataset": truth.get("dataset"),
            "source_id": truth.get("source_id"),
            "truth_label": truth.get("label"),
            "truth_local": truth.get("local"),
            "truth_group": truth.get("group"),
            "resized": truth.get("resized"),
            "relation_types_fact": "|".join(sorted({
                str(r.get("spatial_relation"))
                for r in A._offline_relations(sid)})),
        }
        m_by_arm = {}
        raw_by_arm = {}
        for arm in ("A0", "A1", "A2"):
            recs, traces = loaded[arm]
            rec = recs.get(sid, {})
            trace = traces.get(sid)
            m = _extract_arm(sid, rec, trace, truth)
            raw = m.pop("_raw", {})
            m_by_arm[arm] = m
            raw_by_arm[arm] = raw
            if not rec:
                continue
            for key, value in m.items():
                if key in ("raw_outputs", "per_turn_input_tokens"):
                    value = json.dumps(value, ensure_ascii=False)
                row[f"{arm}_{key}"] = value
            if sid in KEY_SAMPLES:
                _dump_key_prompt_artifacts(out, sid, arm, rec, trace, truth)
        rows.append(row)
        if sid in DUAL_SAMPLES:
            dual_row = {
                "sample_id": sid,
                "dataset": truth.get("dataset"),
                "source_id": truth.get("source_id"),
                "truth_local": truth.get("local"),
                "relation_types": row["relation_types_fact"],
            }
            for arm in ("A0", "A1", "A2"):
                m = m_by_arm.get(arm) or {}
                dual_row.update({
                    f"{arm}_called_tools": m.get("called_tools"),
                    f"{arm}_input_tokens": m.get("input_tokens_cumulative"),
                    f"{arm}_last_turn_input_tokens": m.get("last_turn_input_tokens"),
                    f"{arm}_generated_tokens": m.get("generated_tokens"),
                    f"{arm}_synthesis_input_tokens": m.get("synthesis_input_tokens"),
                    f"{arm}_model_turns": m.get("model_turns"),
                    f"{arm}_expert_calls": m.get("expert_calls"),
                    f"{arm}_elapsed_s": m.get("elapsed_s"),
                    f"{arm}_pim_visible_json_chars": m.get("pim_visible_json_chars"),
                    f"{arm}_pim_note_chars": m.get("pim_note_chars"),
                    f"{arm}_last_prompt_chars": m.get("last_prompt_chars"),
                    f"{arm}_last_prompt_spatial_relation_count": m.get(
                        "last_prompt_spatial_relation_count"),
                    f"{arm}_last_prompt_merged_count": m.get(
                        "last_prompt_merged_count"),
                    f"{arm}_last_prompt_mask_iou_count": m.get(
                        "last_prompt_mask_iou_count"),
                    f"{arm}_last_prompt_spatial_evidence_count": m.get(
                        "last_prompt_spatial_evidence_count"),
                    f"{arm}_model_spatial_label": m.get("model_spatial_label"),
                    f"{arm}_synthesis_spatial_label": m.get(
                        "synthesis_spatial_label"),
                    f"{arm}_verdict": m.get("verdict"),
                    f"{arm}_local": m.get("local_manipulation"),
                    f"{arm}_adoption_label": m.get("adoption_label"),
                })
            dual_rows.append(dual_row)
        detail[sid] = {
            "truth": truth,
            "arms": {
                arm: {
                    "metrics": {k: v for k, v in (m_by_arm.get(arm) or {}).items()
                                if k not in ("_raw",)},
                    "raw": raw_by_arm.get(arm) or {},
                } for arm in ("A0", "A1", "A2")},
        }
    # Single-expert equality A2 vs A0
    singles = [sid for sid in sids if sid not in DUAL_SAMPLES]
    for sid in singles:
        d = detail[sid]["arms"]
        m0, m2 = d["A0"]["metrics"], d["A2"]["metrics"]
        checks = {
            "called_tools_equal": m0.get("called_tools") == m2.get("called_tools"),
            "raw_outputs_equal": m0.get("raw_outputs") == m2.get("raw_outputs"),
            "verdict_local_equal": (m0.get("verdict") == m2.get("verdict")
                                    and m0.get("local_manipulation") ==
                                    m2.get("local_manipulation")),
            "synthesis_text_equal": (m0.get("synthesis_text_sha256") ==
                                     m2.get("synthesis_text_sha256")),
            "synthesis_prompt_sha_equal": (
                m0.get("synthesis_prompt_sha256") ==
                m2.get("synthesis_prompt_sha256")),
            "prompt_hashes_equal": (
                m0.get("prompt_sha_joined") == m2.get("prompt_sha_joined")),
            "input_tokens_equal": (
                m0.get("input_tokens_cumulative") ==
                m2.get("input_tokens_cumulative")),
            "synthesis_input_tokens_equal": (
                m0.get("synthesis_input_tokens") ==
                m2.get("synthesis_input_tokens")),
            "report_equal": (m0.get("report_sha256") == m2.get("report_sha256")),
        }
        single_rows.append({"sample_id": sid, **checks})
    single_all = {
        "n": len(single_rows),
        "all_passed": all(all(v for k, v in row.items() if k != "sample_id")
                          for row in single_rows),
        "checks": {key: sum(1 for row in single_rows if row[key])
                   for key in single_rows[0] if key != "sample_id"}
        if single_rows else {},
    }
    _write_csv(out / "per_image_compare_14176.csv", rows)
    _write_csv(out / "dual_expert_details_14176.csv", dual_rows)
    _write_csv(out / "single_expert_equality_14176.csv", single_rows)
    _write_json(out / "detail_14176.json", detail)
    # Prompt/evidence size table for key samples
    prompt_rows = []
    for sid in KEY_SAMPLES:
        for arm in ("A0", "A1", "A2"):
            m = detail[sid]["arms"][arm]["metrics"]
            prompt_rows.append({
                "sample_id": sid, "arm": arm,
                "pim_visible_json_chars": m.get("pim_visible_json_chars"),
                "pim_note_chars": m.get("pim_note_chars"),
                "last_prompt_chars": m.get("last_prompt_chars"),
                "last_prompt_spatial_relation_count": m.get(
                    "last_prompt_spatial_relation_count"),
                "last_prompt_merged_count": m.get("last_prompt_merged_count"),
                "last_prompt_mask_iou_count": m.get("last_prompt_mask_iou_count"),
                "last_prompt_spatial_evidence_count": m.get(
                    "last_prompt_spatial_evidence_count"),
                "containment_count": m.get("last_prompt_containment_count"),
                "partial_overlap_count": m.get(
                    "last_prompt_partial_overlap_count"),
                "input_tokens_cumulative": m.get("input_tokens_cumulative"),
                "last_turn_input_tokens": m.get("last_turn_input_tokens"),
                "synthesis_input_tokens": m.get("synthesis_input_tokens"),
            })
    _write_csv(out / "key_prompt_metrics_14176.csv", prompt_rows)
    # Summary aggregates
    summary = {
        "n": len(rows),
        "arms": arms,
        "totals": {},
        "means": {},
        "outcomes": {},
        "dual_expert_details": dual_rows,
        "single_expert_equality": single_all,
        "key_prompt_metrics": prompt_rows,
        "bb29_partial_confusion": {
            arm: (detail.get("bb29d2110f918ca9a06d", {})
                  .get("arms", {}).get(arm, {}).get("metrics", {})
                  .get("partial_overlap_no_intersection_confusion"))
            for arm in ("A0", "A1", "A2")},
        "key21781": {
            arm: {
                "verdict": detail["d65c4d2827e6735fec67"]["arms"][arm][
                    "metrics"].get("verdict"),
                "local": detail["d65c4d2827e6735fec67"]["arms"][arm][
                    "metrics"].get("local_manipulation"),
                "model_spatial_label": detail["d65c4d2827e6735fec67"]["arms"][arm][
                    "metrics"].get("model_spatial_label"),
                "synthesis_spatial_label": detail["d65c4d2827e6735fec67"]["arms"][arm][
                    "metrics"].get("synthesis_spatial_label"),
                "input_tokens": detail["d65c4d2827e6735fec67"]["arms"][arm][
                    "metrics"].get("input_tokens_cumulative"),
                "last_turn_input_tokens": detail["d65c4d2827e6735fec67"]["arms"][arm][
                    "metrics"].get("last_turn_input_tokens"),
                "synthesis_input_tokens": detail["d65c4d2827e6735fec67"]["arms"][arm][
                    "metrics"].get("synthesis_input_tokens"),
                "pim_visible_json_chars": detail["d65c4d2827e6735fec67"]["arms"][arm][
                    "metrics"].get("pim_visible_json_chars"),
                "pim_note_chars": detail["d65c4d2827e6735fec67"]["arms"][arm][
                    "metrics"].get("pim_note_chars"),
                "last_prompt_spatial_relation_count": detail["d65c4d2827e6735fec67"]["arms"][arm][
                    "metrics"].get("last_prompt_spatial_relation_count"),
                "last_prompt_merged_count": detail["d65c4d2827e6735fec67"]["arms"][arm][
                    "metrics"].get("last_prompt_merged_count"),
            } for arm in ("A0", "A1", "A2")},
    }
    for arm in ("A0", "A1", "A2"):
        arm_rows = [r for r in rows if r.get(f"{arm}_verdict") is not None]
        summary["totals"][arm] = {
            "input_tokens_cumulative": sum(
                r.get(f"{arm}_input_tokens_cumulative") or 0 for r in arm_rows),
            "generated_tokens": sum(
                r.get(f"{arm}_generated_tokens") or 0 for r in arm_rows),
            "synthesis_input_tokens": sum(
                r.get(f"{arm}_synthesis_input_tokens") or 0 for r in arm_rows),
            "elapsed_s": round(sum(
                r.get(f"{arm}_elapsed_s") or 0 for r in arm_rows), 3),
        }
        summary["means"][arm] = {
            "input_tokens_cumulative": _mean(
                [r.get(f"{arm}_input_tokens_cumulative") for r in arm_rows]),
            "last_turn_input_tokens": _mean(
                [r.get(f"{arm}_last_turn_input_tokens") for r in arm_rows]),
            "synthesis_input_tokens": _mean(
                [r.get(f"{arm}_synthesis_input_tokens") for r in arm_rows]),
            "model_turns": _mean(
                [r.get(f"{arm}_model_turns") for r in arm_rows]),
            "expert_calls": _mean(
                [r.get(f"{arm}_expert_calls") for r in arm_rows]),
            "elapsed_s": _mean(
                [r.get(f"{arm}_elapsed_s") for r in arm_rows]),
        }
        dual_rows_arm = [r for r in detail.values()
                         if r["truth"].get("sample_id") in DUAL_SAMPLES]
        # Use row-level subsets
        dual_sids = set(DUAL_SAMPLES)
        dual_metric_rows = [r for r in arm_rows
                            if r["sample_id"] in dual_sids]
        summary["means"][arm]["dual_input_tokens_cumulative"] = _mean(
            [r.get(f"{arm}_input_tokens_cumulative")
             for r in dual_metric_rows])
        summary["means"][arm]["dual_last_turn_input_tokens"] = _mean(
            [r.get(f"{arm}_last_turn_input_tokens")
             for r in dual_metric_rows])
        summary["means"][arm]["dual_synthesis_input_tokens"] = _mean(
            [r.get(f"{arm}_synthesis_input_tokens")
             for r in dual_metric_rows])
        summary["outcomes"][arm] = {
            "overall": dict(Counter(
                r.get(f"{arm}_overall_outcome") for r in arm_rows)),
            "local": dict(Counter(
                r.get(f"{arm}_local_outcome") for r in arm_rows)),
            "model_spatial_understanding": dict(Counter(
                r.get(f"{arm}_model_spatial_label") for r in arm_rows)),
            "synthesis_spatial_understanding": dict(Counter(
                r.get(f"{arm}_synthesis_spatial_label") for r in arm_rows)),
            "adoption": dict(Counter(
                r.get(f"{arm}_adoption_label") for r in arm_rows)),
        }
    _write_json(out / "summary_14176.json", summary)
    print(json.dumps({
        "n": summary["n"],
        "totals": summary["totals"],
        "means": summary["means"],
        "outcomes": summary["outcomes"],
        "single_expert_equality": summary["single_expert_equality"],
        "key21781": summary["key21781"],
        "bb29_partial_confusion": summary["bb29_partial_confusion"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
