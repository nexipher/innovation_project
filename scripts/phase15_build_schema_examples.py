#!/usr/bin/env python3
"""§15.1 build the proposed final-decision LLM input schema and 4-5 anonymized
examples from real frozen G_auto_deep records/traces (interface audit only;
not training data, no model/expert execution)."""
from __future__ import annotations

import collections
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "sft_data" / "phase15_data_inventory_20270102"
GDIR = ROOT / "sft_data" / "benchmark2000_formal_14200" / "deep" / "G_auto_deep"

TOOL_SOURCE = {"probe": "probe_dino_expert", "trufor": "trufor_expert", "pim": "pim_expert"}
SOURCE_TOOL = {v: k for k, v in TOOL_SOURCE.items()}
FORBIDDEN_KEYS = {
    "dataset", "dataset_name", "source_id", "source_key", "base_group", "donor_group",
    "sample_id", "image_path", "path", "trace_path", "ground_truth", "truth",
    "overall_truth", "local_truth", "label", "mask", "mask_path", "meta", "provenance",
    "content_class", "content_label", "file_name", "reference", "reference_sha256",
    "candidate_id_truth", "original_image_sha256", "final_image_sha256",
}
DATASET_NAMES = [
    "AIForge", "AIGI-Bench", "AutoSplice", "CASIA", "COVERAGE", "Chameleon",
    "CoCoGlide", "Columbia", "CORD", "DocTamper", "EditBench", "FakeFlickr",
    "FFHQ-FM", "GenImage", "IMD2020", "Korus", "MNW", "OpenForensics",
    "Synthbuster", "RAISE-1k", "WildRF", "benchmark2000", "benchmark200",
]


def decimate_excerpt(text, max_chars=600):
    if not isinstance(text, str):
        return text
    text = text.strip()
    if len(text) <= max_chars:
        return text
    return text[:max_chars].rstrip() + " …[truncated_for_input]"


def explore_status(tool, executed_order, evidence_audit, trace_meta=None):
    if tool not in (executed_order or []):
        return "not_called"
    measured_key = {"probe": "probe_measured", "trufor": "trufor_measured", "pim": "pim_measured"}[tool]
    if evidence_audit.get(measured_key):
        return "measured"
    # called but no usable measurement -> distinguish failure/unavailable if trace says so
    tm = trace_meta or {}
    failed = set()
    for k in ("failed_tools", "failed_experts"):
        v = tm.get(k) or []
        if isinstance(v, list):
            failed.update(v)
    if tool in failed or TOOL_SOURCE[tool] in failed:
        return "failed"
    unavail = set()
    for k in ("unavailable_tools", "untried_tools", "unavailable_tool_calls"):
        v = tm.get(k) or []
        if isinstance(v, list):
            for x in v:
                if isinstance(x, str):
                    unavail.add(x)
                elif isinstance(x, dict):
                    unavail.add(str(x.get("tool") or x.get("name") or ""))
                    unavail.add(str(x.get("source") or ""))
    if tool in unavail or TOOL_SOURCE[tool] in unavail:
        return "unavailable"
    return "failed"


def sanitize_candidate(c, tool, trace_cand_by_id):
    per = (c.get("per_source") or {}).get(tool) or {}
    tc = trace_cand_by_id.get((c.get("candidate_id"), tool)) or {}
    out = {
        "candidate_id": c.get("candidate_id"),
        "bbox_norm_1000_y0x0y1x1": c.get("bbox_normalized_1000"),
        "sources": c.get("sources"),
        "mean_response": per.get("mean_response"),
        "reliability": per.get("reliability"),
        "reliability_source": "trufor" if tool == "trufor" else None,
        "area_fraction": tc.get("area_fraction"),
        "high_response_pixels": tc.get("high_response_pixels"),
        "strong_candidate": c.get("strong_candidate"),
        "strength_basis": c.get("strength_basis") or per.get("strength_basis"),
    }
    evid = None
    for al in (tc.get("aligned_evidence") or []):
        if al.get("expert") == tool:
            evid = al.get("evidence_id")
            break
    out["evidence_id"] = evid
    return out


def build_input(record, trace, case_id, max_note_chars=600):
    eo = record.get("executed_order") or []
    ea = record.get("evidence_audit") or {}
    tmeta = trace.get("metadata") or {}
    chain = trace.get("evidence_chain") or []
    ev_by_source = {}
    for ev in chain:
        src = ev.get("source")
        if src and src not in ev_by_source:
            ev_by_source[src] = ev
    # trace candidate stats by candidate_id/tool
    trace_cand = {}
    for ev in chain:
        tool = SOURCE_TOOL.get(ev.get("source"))
        for c in ev.get("candidate_regions") or []:
            for src in (c.get("sources") or [tool]):
                trace_cand[(c.get("candidate_id"), src)] = c
    measurement_status = {}
    experts = {}
    evidence_ids = {}
    candidates = ea.get("candidates") or []
    for tool in ("probe", "trufor", "pim"):
        status = explore_status(tool, eo, ea, tmeta)
        measurement_status[tool] = status
        if status != "measured":
            continue
        ev = ev_by_source.get(TOOL_SOURCE[tool]) or {}
        evidence_ids[tool] = ev.get("evidence_id")
        if tool == "probe":
            score = ev.get("raw_metric")
            band = None
            if isinstance(score, (int, float)):
                if score < 0.2: band = "0.0-0.2_much_weaker_ai"
                elif score < 0.4: band = "0.2-0.4_weaker_ai"
                elif score < 0.6: band = "0.4-0.6_near_threshold"
                elif score < 0.8: band = "0.6-0.8_stronger_ai"
                else: band = "0.8-1.0_much_stronger_ai"
            experts["probe"] = {
                "status": "measured",
                "raw_score": score,
                "strength": ev.get("strength"),
                "threshold": 0.5,
                "score_band_visible_to_mllm": band,
                "support": ev.get("support"),
                "direction": ev.get("direction"),
                "score_semantics_note": "raw uncalibrated AI-generation discriminator score; five-band reading; not a real/fake label",
            }
        else:
            tool_cands = []
            for c in candidates:
                if tool in (c.get("sources") or []):
                    tool_cands.append(sanitize_candidate(c, tool, trace_cand))
            # dedupe candidate ids preserving order
            seen = set(); uniq = []
            for c in tool_cands:
                if c["candidate_id"] in seen:
                    continue
                seen.add(c["candidate_id"]); uniq.append(c)
            entry = {
                "status": "measured",
                "evidence_id": ev.get("evidence_id"),
                "threshold": ev.get("threshold", 0.5),
                "map_stats": ev.get("map_stats"),
                "candidate_regions": uniq,
            }
            if tool == "trufor":
                entry.update({
                    "global_score": ev.get("raw_metric"),
                    "global_score_threshold": 0.5,
                    "support": ev.get("support"),
                    "direction": ev.get("direction"),
                    "has_global_score": True,
                    "has_reliability_map": True,
                    "score_semantics_note": "global uncalibrated anomaly score and per-candidate mean_response/reliability; strong_candidate is a strength flag, not a label; reliability is not an edit probability",
                })
            else:
                entry.update({
                    "global_score": None,
                    "has_global_score": False,
                    "has_reliability_map": False,
                    "high_response_bbox_1000": ev.get("high_response_bbox_1000"),
                    "score_semantics_note": "no image-level score, no reliability map; mean_response/strong_candidate are local anomaly only",
                })
            experts[tool] = entry
    # cross-expert spatial relations dedup by relation_id
    rels = {}
    for c in candidates:
        for r in c.get("spatial_relations") or []:
            rid = r.get("relation_id") or json.dumps(r, sort_keys=True)
            if rid in rels:
                continue
            rels[rid] = {
                "relation_id": rid,
                "spatial_relation": r.get("spatial_relation") or r.get("relation_type"),
                "relation_type": r.get("relation_type"),
                "containment": r.get("containment"),
                "mask_basis": r.get("mask_basis"),
                "mask_iou": r.get("mask_iou"),
                "trufor_covered_by_pim": r.get("trufor_covered_by_pim"),
                "pim_covered_by_trufor": r.get("pim_covered_by_trufor"),
                "merged_by_existing_rule": r.get("merged_by_existing_rule"),
                "peer_candidate_id": r.get("peer_candidate_id"),
                "peer_expert": r.get("peer_expert"),
            }
    # visible decision notes from investigation_events model_turn events
    notes = []
    for e in record.get("investigation_events") or []:
        if e.get("kind") != "model_turn":
            continue
        calls = []
        for c in e.get("calls") or []:
            calls.append({"tool": c.get("tool"), "requested_bbox": c.get("bbox")})
        notes.append({
            "turn": e.get("turn"),
            "action": e.get("action"),
            "calls": calls,
            "verdict_stated": e.get("verdict"),
            "local_stated": e.get("local_manipulation"),
            "planning_excerpt": decimate_excerpt(e.get("planning_excerpt") or "", max_note_chars),
            "reasoning_excerpt": decimate_excerpt(e.get("reasoning_excerpt") or "", max_note_chars),
        })
    system_failure = bool(record.get("verdict_validation_failed")) or record.get("synthesis_status") != "completed"
    inp = {
        "schema": "phase15_final_input_v1",
        "case_id": case_id,
        "measurement_status": measurement_status,
        "experts": experts,
        "cross_expert_candidate_relations": list(rels.values()),
        "evidence_ids_visible_to_prior_mllm": evidence_ids,
        "prior_mllm_output": {
            "verdict": record.get("verdict"),
            "local_manipulation": record.get("local_manipulation"),
            "certainty": record.get("certainty"),
            "suspicious_regions": record.get("suspicious_regions") or [],
            "reasoning": record.get("reasoning"),
            "report": record.get("report"),
            "synthesis": record.get("synthesis"),
            "synthesis_status": record.get("synthesis_status"),
            "verdict_status": record.get("verdict_status"),
            "system_failure": system_failure,
            "system_failure_reason": record.get("synthesis_failure_reason"),
        },
        "visible_decision_notes": notes,
        "input_policy": {
            "uses_original_image": False,
            "uses_heatmaps_or_masks": False,
            "uses_ground_truth_or_dataset": False,
            "excluded_from_training_if_system_failure": True,
        },
    }
    return inp


def validate_no_leak(obj, path="$"):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in FORBIDDEN_KEYS:
                raise AssertionError(f"forbidden key {path}.{k}")
            validate_no_leak(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            validate_no_leak(v, f"{path}[{i}]")
    elif isinstance(obj, str):
        for bad in DATASET_NAMES:
            if bad.lower() in obj.lower():
                raise AssertionError(f"dataset name {bad} leaked at {path}")
        if "/root/" in obj or "dataset/" in obj or "sft_data/" in obj:
            raise AssertionError(f"absolute/repo path leaked at {path}")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    picks = {}
    # First pass: choose diverse cases by real formal outputs.
    chosen = {}
    for p in sorted(GDIR.glob("batch*/records.jsonl")):
        for line in open(p):
            if not line.strip():
                continue
            r = json.loads(line)
            v = r.get("verdict"); l = r.get("local_manipulation"); eo = r.get("executed_order") or []
            syn = r.get("synthesis_status") == "completed"
            if syn and v == "Real" and l == "Not tampered" and "clean_real" not in chosen and eo == ["probe", "trufor"]:
                chosen["clean_real"] = r
            if syn and v == "Fake" and l == "Not tampered" and "fake_not_tampered" not in chosen and set(eo) == {"probe", "trufor", "pim"}:
                chosen["fake_not_tampered"] = r
            if syn and v == "Fake" and l == "Tampered" and "fake_tampered" not in chosen and set(eo) == {"probe", "trufor", "pim"}:
                chosen["fake_tampered"] = r
            if syn and v == "Uncertain" and "active_abstain" not in chosen:
                chosen["active_abstain"] = r
            if (not syn) and "system_failure" not in chosen and r.get("verdict_validation_failed"):
                chosen["system_failure"] = r
            if len(chosen) >= 5:
                break
        if len(chosen) >= 5:
            break
    # Fill if any missing with next best from a generic pass (unlikely)
    order = ["clean_real", "fake_not_tampered", "fake_tampered", "active_abstain", "system_failure"]
    examples = []
    status_summary = collections.Counter()
    for idx, name in enumerate(order, 1):
        r = chosen.get(name)
        if not r:
            continue
        trace_path = r.get("trace_path")
        if not trace_path or not Path(trace_path).exists():
            # fallback locate by sid
            matches = list((GDIR / Path(trace_path or "").parent.name / "traces").glob(f"*_{r['sample_id']}.json"))
            trace_path = str(matches[0]) if matches else trace_path
        trace = json.loads(Path(trace_path).read_text())
        assert trace.get("ground_truth") is None, "example trace unexpectedly contains ground_truth"
        case_id = f"anon_example_{idx:02d}"
        inp = build_input(r, trace, case_id)
        validate_no_leak(inp)
        examples.append({"case_id": case_id, "example_kind": name, "input": inp})
        for st in inp["measurement_status"].values():
            status_summary[st] += 1
    schema = {
        "schema": "phase15_final_input_schema/1",
        "created_at": __import__("time").strftime("%Y-%m-%dT%H:%M:%S%z"),
        "purpose": "Proposed allowlisted structured input for the small final-decision LLM after frozen B2 synthesis; text-only; no image/mask/heatmap/GT/dataset/path.",
        "top_level_fields": {
            "schema": "fixed version string phase15_final_input_v1",
            "case_id": "opaque dev case id assigned during §15.2/§15.3; never derived from dataset/truth/sample_id",
            "measurement_status": "dict probe/trufor/pim -> measured | not_called | failed | unavailable (distinct from label; never zero-filled)",
            "experts": "object containing only tools with measurement_status=measured; per-tool raw evidence and candidate regions listed below; not_called/failed/unavailable tools have NO numeric/evidence payload",
            "cross_expert_candidate_relations": "cross-expert candidate spatial relation records from current investigation evidence_audit; only between measured tools",
            "evidence_ids_visible_to_prior_mllm": "opaque evidence IDs actually delivered to prior MLLM; audit traceability only (no image paths/truth)",
            "prior_mllm_output": "frozen B2 original verdict, local_manipulation, certainty, suspicious_regions, reasoning, report, synthesis, synthesis_status, verdict_status, system_failure flag/reason",
            "visible_decision_notes": "archived visible decision-turn summaries (turn/action/calls/verdict_stated/local_stated/planning_excerpt/reasoning_excerpt, excerpts capped at 600 chars for this schema proposal; full trace kept offline)",
            "input_policy": "fixed flags documenting no image/heatmap/mask/GT/dataset use and system_failure exclusion from training",
        },
        "per_tool_fields": {
            "probe": {
                "when_measured": ["raw_score", "strength", "threshold", "score_band_visible_to_mllm", "support", "direction", "score_semantics_note"],
                "note": "PROBE has no local region/mask; raw uncalibrated score; five bands [0,.2),[.2,.4),[.4,.6),[.6,.8),[.8,1]",
            },
            "trufor": {
                "when_measured": ["evidence_id", "global_score", "global_score_threshold", "threshold", "support", "direction", "map_stats", "candidate_regions[]"],
                "candidate_fields": ["candidate_id", "bbox_norm_1000_y0x0y1x1", "sources", "mean_response", "reliability", "reliability_source", "area_fraction", "high_response_pixels", "strong_candidate", "strength_basis", "evidence_id"],
                "note": "global anomaly score + per-candidate own mean response and reliability; strong_candidate = mean_response>=0.75 and reliability>=0.60; reliability is not edit probability",
            },
            "pim": {
                "when_measured": ["evidence_id", "threshold", "map_stats", "high_response_bbox_1000", "candidate_regions[]"],
                "candidate_fields": ["candidate_id", "bbox_norm_1000_y0x0y1x1", "sources", "mean_response", "reliability=null", "reliability_source=null", "area_fraction", "high_response_pixels", "strong_candidate", "strength_basis", "evidence_id"],
                "note": "no image-level score and no reliability map; PIM strong_candidate = own mean_response>=0.90; high response is a local anomaly candidate, not proof",
            },
        },
        "cross_expert_relation_fields": ["relation_id", "spatial_relation", "relation_type", "containment", "mask_basis", "mask_iou", "trufor_covered_by_pim", "pim_covered_by_trufor", "merged_by_existing_rule", "peer_candidate_id", "peer_expert"],
        "status_semantics": {
            "measured": "tool was actually called and returned a usable evidence token (matched executed_order + evidence_audit measured + trace evidence_chain)",
            "not_called": "tool was not called; no cache or evidence from this tool may be read or shown",
            "failed": "tool was called but execution/parse failed; status only, no values inferred",
            "unavailable": "tool unavailable to this run/window; status only, not a zero",
            "system_failure": "prior MLLM verdict validation/synthesis failure; kept in denominator for end-to-end metrics but excluded from final-LLM training in v1",
            "active_abstention": "prior MLLM explicitly returned Uncertain (a legitimate training/evaluation input, distinct from system_failure)",
        },
        "leak_exclusion_rules": {
            "allowlisted_fields_only": True,
            "forbidden_keys": sorted(FORBIDDEN_KEYS),
            "forbidden_strings": ["absolute/repo paths", "dataset names", "GT labels/local labels/mask paths", "file paths/sample ids/truth provenance"],
            "public_preprocessing": "Anonymizer maps sample_id to fresh dev_XXXXXX; removes dataset/source/trace_path/content/truth; strips cache payloads of uncalled tools; omits diagnostic artifact paths; rejects any sample with system_failure from v1 training",
            "model_input_does_not_include_images_maps_or_masks": True,
        },
        "ablation_views": {
            "structured_only": "measurement_status + experts + cross_expert_candidate_relations (no prior labels/text)",
            "prior_labels_only": "prior_mllm_output.verdict + local_manipulation",
            "structured_plus_prior_labels": "structured evidence + prior labels",
            "text_joint": "structured_plus_prior_labels + prior reasoning/report/synthesis/visible_decision_notes",
            "full_proposed": "all fields above, with truncation policy tested in §15.5",
        },
    }
    (OUT / "final_input_schema.json").write_text(json.dumps(schema, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "anonymized_input_examples.json").write_text(json.dumps({
        "schema": "phase15_anonymized_examples/1",
        "note": "Derived only from existing frozen G_auto_deep traces for interface/format illustration; NOT training data, NOT selected development samples; truth/dataset/path removed and case_id replaced.",
        "n_examples": len(examples), "examples": examples,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"examples": [e["case_id"] for e in examples],
                      "kinds": [e["example_kind"] for e in examples],
                      "measurement_status_counts": dict(status_summary)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
