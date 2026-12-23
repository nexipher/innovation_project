"""§14.170 read-only spatial evidence fact audit (audit_only mode).

This module never edits bboxes, scores, reports, verdict or labels and never
produces controller feedback.  It classifies delivered evidence candidates,
requested regions, model-suspected regions and final suspicious regions, then
records spatial relations and suspected citation errors for offline analysis.
"""
from __future__ import annotations

import copy
import json
import re
from typing import Any, Dict, List, Optional, Sequence

from state_machine.candidate_policy import candidate_strength_assessment
from state_machine.spatial_relations import relation_refs_by_candidate

SCHEMA = "spatial_evidence_audit/1"
_REGION_EXPERT_LABELS = {"trufor": "TruFor", "pim": "PIM"}
_SPATIAL_EXPANSION_TERMS = re.compile(
    r"(完整|整体|扩展|扩大|包围|包含|涵盖|周围|周边|边缘|接触|遮挡|光照|"
    r"阴影|过渡|同一(?:个)?对象|同一编辑|same object|whole object|full object|"
    r"expand|expansion|extension|contain|surround|contact|boundary|edge|shadow|"
    r"lighting|object)", re.I)
_COORD_RE = re.compile(
    r"\[\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)\s*,\s*"
    r"(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)\s*\]")


def _valid_bbox(bbox) -> bool:
    return (isinstance(bbox, (list, tuple)) and len(bbox) == 4
            and all(isinstance(v, (int, float)) and not isinstance(v, bool)
                    for v in bbox))


def _bbox_norm_area(bbox) -> float:
    if not _valid_bbox(bbox):
        return 0.0
    y0, x0, y1, x1 = [max(0.0, min(1000.0, float(v))) for v in bbox]
    return max(0.0, y1 - y0) * max(0.0, x1 - x0)


def _bbox_relation(region_bbox, candidate_bbox) -> dict:
    if not (_valid_bbox(region_bbox) and _valid_bbox(candidate_bbox)):
        return {
            "intersects": False, "intersection_area": 0.0, "iou": 0.0,
            "region_area": _bbox_norm_area(region_bbox),
            "candidate_area": _bbox_norm_area(candidate_bbox),
            "candidate_inside_fraction": 0.0,
            "region_inside_fraction": 0.0,
        }
    ry0, rx0, ry1, rx1 = [float(v) for v in region_bbox]
    cy0, cx0, cy1, cx1 = [float(v) for v in candidate_bbox]
    inter_y = max(0.0, min(ry1, cy1) - max(ry0, cy0))
    inter_x = max(0.0, min(rx1, cx1) - max(rx0, cx0))
    inter = inter_y * inter_x
    r_area = _bbox_norm_area(region_bbox)
    c_area = _bbox_norm_area(candidate_bbox)
    union = r_area + c_area - inter
    return {
        "intersects": inter > 0,
        "intersection_area": round(inter, 4),
        "iou": round(inter / union, 4) if union > 0 else 0.0,
        "region_area": round(r_area, 4),
        "candidate_area": round(c_area, 4),
        "candidate_inside_fraction": (
            round(inter / c_area, 4) if c_area > 0 else 0.0),
        "region_inside_fraction": (
            round(inter / r_area, 4) if r_area > 0 else 0.0),
    }


def _token_local_expert(token: dict) -> Optional[str]:
    if not isinstance(token, dict):
        return None
    call_id = str(token.get("call_id") or "").strip().lower()
    source = str(token.get("source") or "").strip().lower()
    if call_id in ("trufor", "pim"):
        return call_id
    if "trufor" in source:
        return "trufor"
    if source == "pim" or source.startswith("pim_"):
        return "pim"
    return None


def _candidate_is_local(candidate: dict) -> bool:
    if not isinstance(candidate, dict):
        return False
    bbox = candidate.get("bbox_normalized_1000")
    if bbox == [0, 0, 1000, 1000]:
        return False
    area = candidate.get("area_fraction")
    return not (isinstance(area, (int, float)) and float(area) >= 0.98)


def _candidate_snapshots(evidence_chain: Sequence[dict]) -> List[dict]:
    by_key: Dict[tuple, dict] = {}
    order: List[tuple] = []
    all_token_refs: Dict[str, List[dict]] = {}
    for token_index, token in enumerate(evidence_chain or []):
        if not isinstance(token, dict):
            continue
        token_relations = token.get("candidate_spatial_relations")
        if isinstance(token_relations, list) and token_relations:
            for cid, refs in relation_refs_by_candidate(
                    token_relations).items():
                all_token_refs.setdefault(str(cid), []).extend(
                    copy.deepcopy(refs))
        candidates = token.get("candidate_regions")
        if not isinstance(candidates, list):
            continue
        for candidate in candidates:
            if not isinstance(candidate, dict):
                continue
            cid = candidate.get("candidate_id")
            key = (("cid", str(cid)) if cid else
                   ("bbox", tuple(candidate.get("bbox_normalized_1000") or [])))
            if key not in by_key:
                order.append(key)
            snapshot = copy.deepcopy(candidate)
            snapshot["_token_index"] = token_index
            snapshot["_token_source"] = token.get("source")
            snapshot["_token_call_id"] = token.get("call_id")
            snapshot["_token_evidence_id"] = token.get("evidence_id")
            snapshot["_token_status"] = token.get("status", "measured")
            by_key[key] = snapshot
    snapshots = [by_key[key] for key in order]
    for snapshot in snapshots:
        cid = snapshot.get("candidate_id")
        refs = all_token_refs.get(str(cid)) if cid else None
        if refs:
            snapshot["spatial_relations"] = copy.deepcopy(refs)
    return snapshots


def _match_region_candidate(region: dict, snapshots: List[dict]):
    bbox = region.get("bbox")
    requested_cid = region.get("candidate_id")
    if requested_cid not in (None, ""):
        requested_cid = str(requested_cid)
        matching = [item for item in snapshots
                    if str(item.get("candidate_id")) == requested_cid]
        if not matching:
            return None, "candidate_id_not_found", []
        best = max(matching, key=lambda item: (
            _bbox_relation(bbox, item.get("bbox_normalized_1000"))["iou"],
            item.get("_token_index", -1)))
        if _valid_bbox(bbox) and _bbox_relation(
                bbox, best.get("bbox_normalized_1000"))["iou"] < 0.5:
            return best, "bbox_candidate_mismatch", matching
        return best, None, matching
    if not _valid_bbox(bbox):
        return None, None, []
    scored = []
    for item in snapshots:
        iou = _bbox_relation(bbox, item.get("bbox_normalized_1000"))["iou"]
        if iou >= 0.5:
            scored.append((iou, item.get("_token_index", -1), item))
    if not scored:
        return None, None, []
    scored.sort(key=lambda row: (-row[0], -row[1]))
    return scored[0][2], None, []


def _semantic_expansion_anchors(region_bbox, snapshots: List[dict]) -> List[dict]:
    anchors = []
    for snapshot in snapshots or []:
        if not isinstance(snapshot, dict) or not _candidate_is_local(snapshot):
            continue
        rel = _bbox_relation(region_bbox, snapshot.get("bbox_normalized_1000"))
        if (rel["intersects"]
                and rel["candidate_inside_fraction"] >= 0.5
                and rel["region_area"] >= rel["candidate_area"] * 0.9):
            anchors.append({"candidate": snapshot, "relation": rel})
    anchors.sort(key=lambda item: (
        -item["relation"]["candidate_inside_fraction"],
        -item["relation"]["iou"],
        str((item["candidate"] or {}).get("candidate_id") or "")))
    return anchors


def _evidence_candidate_entries(evidence_id: str,
                                snapshots: List[dict]) -> List[dict]:
    entries = []
    seen = set()
    for snapshot in snapshots or []:
        per_source = snapshot.get("per_source") or {}
        matched_any = False
        for expert, data in per_source.items():
            if not isinstance(data, dict):
                continue
            if str(data.get("evidence_id") or "") != str(evidence_id):
                continue
            matched_any = True
            bbox = data.get("bbox_normalized_1000") or snapshot.get(
                "bbox_normalized_1000")
            key = (snapshot.get("candidate_id"), expert, tuple(bbox or []))
            if key in seen:
                continue
            seen.add(key)
            entries.append({
                "candidate_id": snapshot.get("candidate_id"),
                "expert": expert, "evidence_id": evidence_id,
                "bbox_normalized_1000": bbox,
                "mean_response": data.get("mean_response"),
                "reliability": data.get("reliability"),
                "sources": list(snapshot.get("sources") or []),
            })
        if not matched_any:
            token_eid = snapshot.get("_token_evidence_id") or snapshot.get(
                "evidence_id")
            if str(token_eid or "") == str(evidence_id):
                sources = list(snapshot.get("sources") or [])
                expert = next((item for item in sources
                               if item in ("trufor", "pim")), "unknown")
                bbox = snapshot.get("bbox_normalized_1000")
                key = (snapshot.get("candidate_id"), expert, tuple(bbox or []))
                if key not in seen:
                    seen.add(key)
                    entries.append({
                        "candidate_id": snapshot.get("candidate_id"),
                        "expert": expert, "evidence_id": evidence_id,
                        "bbox_normalized_1000": bbox,
                        "mean_response": snapshot.get("mean_response"),
                        "reliability": snapshot.get("reliability"),
                        "sources": sources,
                    })
    return entries


def _requested_region_measurements(evidence_chain: Sequence[dict],
                                   region_bbox) -> List[dict]:
    facts = []
    seen = set()
    for token in evidence_chain or []:
        if not isinstance(token, dict):
            continue
        tool = _token_local_expert(token)
        if tool is None:
            continue
        evidence_id = token.get("evidence_id")
        pim_check = token.get("pim_region_check")
        if isinstance(pim_check, dict):
            req = pim_check.get("requested_region")
            if isinstance(req, dict) and _valid_bbox(req.get("bbox")):
                req_bbox = req.get("bbox")
                rel = _bbox_relation(region_bbox, req_bbox)
                if (rel["iou"] >= 0.5 or (rel["intersection_area"] > 0
                        and rel["region_inside_fraction"] >= 0.5)):
                    key = ("pim_requested", evidence_id, tuple(req_bbox))
                    if key not in seen:
                        seen.add(key)
                        high_pixels = req.get("high_response_pixels")
                        high_fraction = req.get("high_response_fraction")
                        mean = req.get("mean_response")
                        low = (
                            (isinstance(high_pixels, (int, float))
                             and float(high_pixels) <= 0)
                            or (isinstance(high_fraction, (int, float))
                                and float(high_fraction) <= 0)
                            or (isinstance(mean, (int, float))
                                and float(mean) < 0.5))
                        facts.append({
                            "tool": "pim", "evidence_id": evidence_id,
                            "role": "requested_region",
                            "bbox_normalized_1000": req_bbox,
                            "mean_response": mean,
                            "peak_response": req.get("peak_response"),
                            "high_response_fraction": high_fraction,
                            "high_response_pixels": high_pixels,
                            "same_region_support": req.get(
                                "same_region_support"),
                            "low_response": bool(low),
                        })
        token_req = token.get("region_normalized_1000")
        if _valid_bbox(token_req):
            rel = _bbox_relation(region_bbox, token_req)
            if (rel["iou"] >= 0.5 or (rel["intersection_area"] > 0
                    and rel["region_inside_fraction"] >= 0.5)):
                key = ("token_requested", tool, evidence_id, tuple(token_req))
                if key not in seen:
                    seen.add(key)
                    facts.append({
                        "tool": tool, "evidence_id": evidence_id,
                        "role": "requested_region_token_bbox",
                        "bbox_normalized_1000": token_req,
                        "mean_response": token.get("raw_metric"),
                        "peak_response": None,
                        "high_response_fraction": None,
                        "high_response_pixels": None,
                        "same_region_support": None,
                        "low_response": None,
                    })
    return facts


def _extract_suspected_regions(conversation: Sequence[dict]) -> List[dict]:
    out = []
    turn = 0
    for item in conversation or []:
        if not isinstance(item, dict) or item.get("from") != "gpt":
            continue
        turn += 1
        text = str(item.get("value") or "")
        m = re.search(r"Suspected\s+Region\s*[:：]\s*([^\n]+)", text, re.I)
        if not m:
            continue
        raw = m.group(1).strip()
        coords = None
        cm = _COORD_RE.search(raw)
        if cm:
            coords = [float(cm.group(i)) for i in range(1, 5)]
        out.append({"role": "mllm_suspected_region", "model_turn": turn,
                    "text": raw[:300], "bbox_normalized_1000": coords})
    return out


def _strong_assessment(candidate: dict) -> dict:
    try:
        return candidate_strength_assessment(candidate)
    except Exception:  # noqa: BLE001
        return {"strong_candidate": False, "per_source": {},
                "strength_basis": "assessment_unavailable"}


def _candidate_audit_entry(candidate: dict) -> dict:
    strength = _strong_assessment(candidate)
    per_source_out = {}
    for expert in ("trufor", "pim"):
        data = (candidate.get("per_source") or {}).get(expert)
        if isinstance(data, dict):
            per_source_out[expert] = {
                "evidence_id": data.get("evidence_id"),
                "bbox_normalized_1000": data.get("bbox_normalized_1000") or
                candidate.get("bbox_normalized_1000"),
                "mean_response": data.get("mean_response"),
                "reliability": data.get("reliability") if expert == "trufor"
                else None,
                "reliability_note": (
                    "PIM has no independent reliability map"
                    if expert == "pim" else None),
                "strong_candidate": bool(
                    ((strength.get("per_source") or {}).get(expert) or {}).get(
                        "strong_candidate")),
                "strength_basis": (
                    ((strength.get("per_source") or {}).get(expert) or {}).get(
                        "strength_basis")),
            }
    overlap = candidate.get("overlap") if isinstance(candidate.get("overlap"), dict) else None
    return {
        "candidate_id": candidate.get("candidate_id"),
        "bbox_normalized_1000": candidate.get("bbox_normalized_1000"),
        "sources": list(candidate.get("sources") or []),
        "per_source": per_source_out,
        "mean_response": candidate.get("mean_response"),
        "reliability": candidate.get("reliability")
        if "pim" not in (candidate.get("sources") or []) else None,
        "strong_candidate": bool(strength.get("strong_candidate")),
        "strength_basis": strength.get("strength_basis"),
        "overlap": copy.deepcopy(overlap) if overlap else None,
        "evidence_ids": sorted({
            str(v.get("evidence_id")) for v in per_source_out.values()
            if v.get("evidence_id")}),
        "token_evidence_id": candidate.get("_token_evidence_id"),
        "spatial_relations": copy.deepcopy(
            candidate.get("spatial_relations") or []),
    }


def _find_exclusion_excerpt(final_output: str, candidate: dict) -> str:
    text = final_output or ""
    cid = str(candidate.get("candidate_id") or "")
    bbox = candidate.get("bbox_normalized_1000")
    needles = []
    if cid:
        needles.append(cid)
    if _valid_bbox(bbox):
        needles.append(str([int(round(float(v))) for v in bbox]))
        needles.append(str(bbox))
    snippets = []
    for sent in re.split(r"[。；;\n]+", text):
        if any(n and n in sent for n in needles):
            snippets.append(sent.strip())
    if not snippets:
        for kw in ("自然", "水印", "logo", "纹理", "无可见", "看不出", "未发现",
                   "解释", "排除", "误报"):
            for sent in re.split(r"[。；;\n]+", text):
                if kw in sent:
                    snippets.append(sent.strip())
                    break
            if snippets:
                break
    return "；".join(dict.fromkeys(snippets))[:600]


def audit_spatial_evidence(
    final_verdict: Optional[dict],
    final_output: str,
    evidence_chain: Optional[Sequence[dict]] = None,
    conversation: Optional[Sequence[dict]] = None,
) -> dict:
    """Return an audit-only spatial evidence fact report."""
    verdict = final_verdict if isinstance(final_verdict, dict) else {}
    chain = list(evidence_chain or [])
    snapshots = _candidate_snapshots(chain)
    candidate_entries = [_candidate_audit_entry(item) for item in snapshots]
    snap_by_id = {id(item): entry for item, entry in zip(snapshots, candidate_entries)}
    suspected = _extract_suspected_regions(conversation or [])
    requested_regions = []
    for token in chain:
        if not isinstance(token, dict):
            continue
        tool = _token_local_expert(token)
        if tool is None:
            continue
        req_bbox = token.get("region_normalized_1000")
        pim_check = token.get("pim_region_check") or {}
        pim_req = (pim_check.get("requested_region")
                   if isinstance(pim_check, dict) else None)
        record = {
            "role": "requested_region",
            "tool": tool,
            "evidence_id": token.get("evidence_id"),
            "bbox_normalized_1000": (
                pim_req.get("bbox") if isinstance(pim_req, dict)
                and _valid_bbox(pim_req.get("bbox")) else req_bbox),
            "token_region_normalized_1000": req_bbox,
            "pim_requested_region": copy.deepcopy(pim_req)
            if isinstance(pim_req, dict) else None,
            "pim_independent_candidates": list(
                pim_check.get("independent_candidates") or [])
            if isinstance(pim_check, dict) else [],
            "pim_independent_candidate_details": copy.deepcopy(
                pim_check.get("independent_candidate_details") or [])
            if isinstance(pim_check, dict) else [],
            "pim_actual_high_response": copy.deepcopy(
                pim_check.get("actual_high_response"))
            if isinstance(pim_check, dict) else None,
        }
        requested_regions.append(record)

    final_regions = []
    for i, region in enumerate(verdict.get("suspicious_regions") or []):
        if not isinstance(region, dict):
            continue
        bbox = region.get("bbox")
        candidate, match_error, _ = _match_region_candidate(region, snapshots)
        anchors = _semantic_expansion_anchors(bbox, snapshots) if (
            candidate is None and _valid_bbox(bbox)) else []
        entry = {
            "role": "final_suspicious_region",
            "region_index": i,
            "bbox_normalized_1000": bbox,
            "candidate_id": region.get("candidate_id"),
            "cited_evidence_ids": list(region.get("evidence") or []),
            "reason": region.get("reason"),
            "matched_candidate_id": (candidate or {}).get("candidate_id"),
            "match_error": match_error,
            "semantic_expansion_anchors": [
                {"candidate_id": item["candidate"].get("candidate_id"),
                 "bbox": item["candidate"].get("bbox_normalized_1000"),
                 "candidate_inside_fraction": item["relation"][
                     "candidate_inside_fraction"],
                 "iou": item["relation"]["iou"]}
                for item in anchors],
        }
        final_regions.append(entry)

    region_roles = {
        "mllm_suspected_regions": suspected,
        "trufor_candidates": [
            {"role": "trufor_candidate", **entry["per_source"]["trufor"],
             "candidate_id": entry["candidate_id"],
             "sources": entry["sources"],
             "strong_basis": entry["strength_basis"]}
            for entry in candidate_entries if "trufor" in entry["per_source"]],
        "pim_candidates": [
            {"role": "pim_candidate", **entry["per_source"]["pim"],
             "candidate_id": entry["candidate_id"],
             "sources": entry["sources"],
             "strong_basis": entry["strength_basis"]}
            for entry in candidate_entries if "pim" in entry["per_source"]],
        "requested_regions": requested_regions,
        "final_suspicious_regions": final_regions,
    }

    # Spatial relations (final vs candidates, trufor vs pim within each
    # candidate, requested vs independent candidate).
    relations = []
    _region_adopted_candidates = {
        r.get("matched_candidate_id") for r in final_regions
        if r.get("matched_candidate_id")}
    for region in final_regions:
        rb = region["bbox_normalized_1000"]
        for entry in candidate_entries:
            cb = entry["bbox_normalized_1000"]
            if _valid_bbox(rb) and _valid_bbox(cb):
                rel = _bbox_relation(rb, cb)
                if rel["intersects"] or region.get("matched_candidate_id") == entry.get("candidate_id"):
                    relations.append({
                        "kind": "final_region_vs_candidate",
                        "region_index": region["region_index"],
                        "candidate_id": entry.get("candidate_id"),
                        "relation": rel,
                    })
                    if rel.get("intersects") and rel.get("iou", 0) > 0:
                        _region_adopted_candidates.add(entry.get("candidate_id"))
    for entry in candidate_entries:
        per = entry.get("per_source") or {}
        if "trufor" in per and "pim" in per:
            rel = _bbox_relation(per["trufor"].get("bbox_normalized_1000"),
                                 per["pim"].get("bbox_normalized_1000"))
            relations.append({
                "kind": "trufor_vs_pim_candidate",
                "candidate_id": entry.get("candidate_id"),
                "relation": rel,
                "recorded_overlap": entry.get("overlap"),
            })
    # §14.175 actual-mask cross-expert spatial relations (independent of the
    # merge rule, preserving many-to-one/one-to-many).  Latest relation for a
    # relation_id wins when a later expert return updates the same session.
    actual_relations: Dict[str, dict] = {}
    for token in chain:
        if not isinstance(token, dict):
            continue
        for rel in token.get("candidate_spatial_relations") or []:
            if not isinstance(rel, dict):
                continue
            key = str(rel.get("relation_id") or json.dumps(
                [rel.get("trufor_candidate_id"), rel.get("pim_candidate_id")],
                ensure_ascii=False))
            actual_relations[key] = copy.deepcopy(rel)
    for rel in actual_relations.values():
        relations.append({
            "kind": "trufor_vs_pim_actual_mask_relation",
            "trufor_candidate_id": rel.get("trufor_candidate_id"),
            "pim_candidate_id": rel.get("pim_candidate_id"),
            "spatial_relation": rel.get("spatial_relation"),
            "mask_iou": rel.get("mask_iou"),
            "trufor_covered_by_pim": rel.get("trufor_covered_by_pim"),
            "pim_covered_by_trufor": rel.get("pim_covered_by_trufor"),
            "relation": copy.deepcopy(rel),
        })
    for req in requested_regions:
        rb = req.get("bbox_normalized_1000")
        pim_req = req.get("pim_requested_region") or {}
        actual = req.get("pim_actual_high_response") or {}
        ab = actual.get("bbox_normalized_1000") if isinstance(actual, dict) else None
        if _valid_bbox(rb) and _valid_bbox(ab):
            relations.append({
                "kind": "pim_requested_vs_actual_high_response",
                "evidence_id": req.get("evidence_id"),
                "relation": _bbox_relation(rb, ab),
                "requested": copy.deepcopy(pim_req),
                "actual_high_response": copy.deepcopy(actual),
            })
    for sus in suspected:
        sb = sus.get("bbox_normalized_1000")
        if not _valid_bbox(sb):
            continue
        for region in final_regions:
            rb = region["bbox_normalized_1000"]
            if _valid_bbox(rb):
                relations.append({
                    "kind": "suspected_vs_final_region",
                    "model_turn": sus.get("model_turn"),
                    "region_index": region["region_index"],
                    "relation": _bbox_relation(sb, rb),
                })

    findings: List[dict] = []
    # Base structured/same-region checks from current main (AD-1 compatible),
    # imported lazily to avoid any controller import cycle.
    base_structured = []
    try:
        from state_machine import controller as controller_module
        base_structured = controller_module._structured_region_citation_findings(
            final_output, verdict, candidates=snapshots, evidence_chain=chain)
        base_same = controller_module._same_region_citation_findings(
            final_output, snapshots)
    except Exception:  # noqa: BLE001
        base_same = []
    for item in list(base_structured or []) + list(base_same or []):
        finding = copy.deepcopy(item)
        finding.setdefault("severity", "defect")
        finding["audit_status"] = (
            "clear_fact_error" if finding.get("severity") == "defect"
            else "suspected_issue")
        finding["citation_issue_type"] = finding.get("code")
        if finding.get("code") in ("same_region_support_missing",
                                    "text_structured_same_region_conflict",
                                    "same_region_citation"):
            finding["citation_issue_type"] = (
                "different_region_cited_as_same_region_support")
        findings.append(finding)

    def add_finding(code: str, severity: str, audit_status: str, **payload):
        item = {"kind": "spatial_evidence_audit", "code": code,
                "severity": severity, "audit_status": audit_status,
                "citation_issue_type": code,
                "mode": "audit_only"}
        item.update(payload)
        key = (code, payload.get("region_index"),
               json.dumps(payload.get("bbox"), sort_keys=True),
               payload.get("candidate_id"), payload.get("evidence_id"))
        for existing in findings:
            old_key = (existing.get("code"), existing.get("region_index"),
                       json.dumps(existing.get("bbox"), sort_keys=True),
                       existing.get("candidate_id"), existing.get("evidence_id"))
            if old_key == key:
                return
        findings.append(item)

    # Region-level spatial facts: semantic expansion, requested-region low,
    # suspected-region mismatch.
    local_label = str(verdict.get("local_manipulation") or "")
    text_all = str(final_output or "") + "\n" + str(verdict.get("reason") or "")
    explained_regions = set()
    for region in final_regions:
        rb = region["bbox_normalized_1000"]
        if not _valid_bbox(rb):
            continue
        anchors = region.get("semantic_expansion_anchors") or []
        if anchors:
            explained = bool(_SPATIAL_EXPANSION_TERMS.search(
                str(region.get("reason") or "") + "\n" + text_all))
            if explained:
                explained_regions.add(region["region_index"])
                add_finding(
                    "semantic_expansion_explained", "explained",
                    "reasonable_explanation",
                    region_index=region["region_index"],
                    bbox=rb,
                    matched_candidate_id=region.get("matched_candidate_id"),
                    semantic_expansion_anchors=anchors,
                    reason=region.get("reason"),
                    why=("最终区域包含/覆盖已投递候选，且 reason/reasoning "
                         "出现对象/边缘/接触/光照等语义扩展说明；允许合理扩展，"
                         "不以 bbox 大小直接判错"))
            else:
                add_finding(
                    "semantic_expansion_unexplained", "suspect",
                    "suspected_issue",
                    region_index=region["region_index"], bbox=rb,
                    semantic_expansion_anchors=anchors,
                    reason=region.get("reason"),
                    why="最终区域大于/偏移已投递候选，且文字未说明空间/内容关联")
        requested_facts = _requested_region_measurements(chain, rb)
        low_req = [f for f in requested_facts
                   if f.get("low_response") is True]
        if low_req:
            add_finding(
                "low_response_in_claimed_region", "suspect",
                "suspected_issue",
                region_index=region["region_index"], bbox=rb,
                cited_evidence_ids=region.get("cited_evidence_ids"),
                requested_region_measurements=requested_facts,
                reason=region.get("reason"),
                why="最终区域与请求区域重叠，但请求区域实测为低响应/无高响应像素")
        # Suspected region mismatch (only when both bboxes exist and disjoint).
        for sus in suspected:
            sb = sus.get("bbox_normalized_1000")
            if _valid_bbox(sb):
                rel = _bbox_relation(sb, rb)
                if not rel["intersects"]:
                    add_finding(
                        "suspected_region_mismatch", "suspect",
                        "suspected_issue",
                        region_index=region["region_index"], bbox=rb,
                        suspected_region=sus.get("text"),
                        suspected_bbox=sb,
                        relation=rel,
                        why="最终可疑区域与模型原图 Suspected Region 无空间交叠")

    # PIM requested region low but independent high response elsewhere.
    for req in requested_regions:
        pim_req = req.get("pim_requested_region")
        if req.get("tool") != "pim" or not isinstance(pim_req, dict):
            continue
        req_bbox = pim_req.get("bbox")
        high_pixels = pim_req.get("high_response_pixels")
        high_frac = pim_req.get("high_response_fraction")
        mean = pim_req.get("mean_response")
        no_high = ((isinstance(high_pixels, (int, float)) and high_pixels <= 0)
                   or (isinstance(high_frac, (int, float)) and high_frac <= 0))
        low_mean_low_area = (
            isinstance(mean, (int, float)) and mean < 0.5
            and (not isinstance(high_frac, (int, float)) or high_frac < 0.1))
        low = no_high or low_mean_low_area
        independent = req.get("pim_independent_candidates") or []
        indep_details = req.get("pim_independent_candidate_details") or []
        related_indep = []
        for item in indep_details:
            if not isinstance(item, dict):
                continue
            rel = str(item.get("spatial_relation") or "")
            if item.get("mask_relation_available") and rel and rel != "disjoint":
                related_indep.append({
                    "candidate_id": item.get("candidate_id"),
                    "spatial_relation": rel,
                    "containment": item.get("containment"),
                    "mask_iou": item.get("mask_iou"),
                    "trufor_covered_by_pim": item.get("trufor_covered_by_pim"),
                    "pim_covered_by_trufor": item.get("pim_covered_by_trufor"),
                    "merged_by_existing_rule": item.get(
                        "merged_by_existing_rule"),
                })
        relation_payload = ({"pim_independent_spatial_relations": related_indep}
                            if related_indep else {})
        if low and independent:
            if related_indep:
                why = (
                    "PIM 请求区域平均响应偏低且高响应像素占比<10%（或无高响应"
                    "像素）；legacy independent 列表另有 PIM 自有候选，但其中"
                    "部分/全部与请求区域对应候选存在实际响应掩码空间关系"
                    "（见 pim_independent_spatial_relations），不能写成位于"
                    "其他区域或无空间关联，必须按 spatial_relation 区分请求"
                    "区域测量与空间包含/重合的补充证据")
            else:
                why = (
                    "PIM 请求区域平均响应偏低且高响应像素占比<10%（或无高响应"
                    "像素），但在其他区域有独立候选；请求区域支持与独立候选"
                    "支持必须区分")
            add_finding(
                "requested_region_low_independent_high", "fact",
                "neutral_fact",
                evidence_id=req.get("evidence_id"),
                requested_region=pim_req,
                pim_independent_candidates=independent,
                actual_high_response=req.get("pim_actual_high_response"),
                **relation_payload,
                why=why)
        elif independent:
            if related_indep:
                why = (
                    "PIM 请求区域本身有部分高响应（高响应像素占比≥10%或均值"
                    "不低），同时 legacy independent 列表另有 PIM 自有候选；"
                    "其中部分/全部与请求区域对应候选存在实际响应掩码空间关系"
                    "（见 pim_independent_spatial_relations），必须按 "
                    "spatial_relation 引用，不能写成不同区无关联或已合并")
            else:
                why = (
                    "PIM 请求区域本身有部分高响应（高响应像素占比≥10%或均值"
                    "不低），同时另有独立候选；请求区域测量与独立候选必须分别引用")
            add_finding(
                "requested_region_mixed_independent_candidates", "fact",
                "neutral_fact",
                evidence_id=req.get("evidence_id"),
                requested_region=pim_req,
                pim_independent_candidates=independent,
                actual_high_response=req.get("pim_actual_high_response"),
                **relation_payload,
                why=why)
    # For PIM tokens without pim_region_check but requested bbox present and
    # candidate outside requested region, record requested vs candidate fact.
    for req in requested_regions:
        if req.get("tool") != "pim" or req.get("pim_requested_region"):
            continue
        rb = req.get("bbox_normalized_1000")
        if not _valid_bbox(rb):
            continue
        for entry in candidate_entries:
            per = (entry.get("per_source") or {}).get("pim")
            if not per:
                continue
            cb = per.get("bbox_normalized_1000")
            rel = _bbox_relation(rb, cb)
            if _valid_bbox(cb) and not rel["intersects"]:
                add_finding(
                    "requested_region_low_independent_high", "fact",
                    "neutral_fact",
                    evidence_id=req.get("evidence_id"), requested_region=rb,
                    candidate_id=entry.get("candidate_id"),
                    candidate_bbox=cb, relation=rel,
                    why="PIM 请求区域与独立/自有候选区域无空间交叠")

    # Candidate adoption / dual non-strong / strong unadopted.
    adopted_candidate_ids = set(_region_adopted_candidates)
    cited_all = {eid for r in final_regions for eid in
                 (r.get("cited_evidence_ids") or [])}
    def _candidate_adopted(entry: dict, per: dict, cid) -> bool:
        if cid in adopted_candidate_ids:
            return True
        for region in final_regions:
            if region.get("candidate_id") and region.get("candidate_id") == cid:
                return True
            rb = region.get("bbox_normalized_1000")
            cb = entry.get("bbox_normalized_1000")
            if _valid_bbox(rb) and _valid_bbox(cb):
                rel = _bbox_relation(rb, cb)
                if rel.get("intersects") and (
                        rel.get("iou", 0) >= 0.1
                        or rel.get("candidate_inside_fraction", 0) >= 0.5):
                    return True
        return False
    for entry, snap in zip(candidate_entries, snapshots):
        per = entry.get("per_source") or {}
        cid = entry.get("candidate_id")
        sources = set(per)
        # Dual non-strong adopted: both experts have evidence but neither is strong.
        if {"trufor", "pim"}.issubset(sources) and local_label == "Tampered":
            both_non_strong = all(
                not (per[s].get("strong_candidate")) for s in ("trufor", "pim"))
            adopted = _candidate_adopted(entry, per, cid)
            if both_non_strong and adopted:
                add_finding(
                    "dual_non_strong_same_region_adopted", "suspect",
                    "suspected_issue",
                    candidate_id=cid, bbox=entry.get("bbox_normalized_1000"),
                    per_source=per, overlap=entry.get("overlap"),
                    why=("两个非强候选因空间重叠被共同采纳为局部 Tampered；"
                         "强度阈值不因同区重叠自动升级"))
        # Strong candidate not adopted.
        if entry.get("strong_candidate"):
            adopted = _candidate_adopted(entry, per, cid)
            if not adopted:
                add_finding(
                    "strong_candidate_not_adopted", "suspect",
                    "suspected_issue",
                    candidate_id=cid, bbox=entry.get("bbox_normalized_1000"),
                    per_source=per, strength_basis=entry.get("strength_basis"),
                    overlap=entry.get("overlap"),
                    model_exclusion_excerpt=_find_exclusion_excerpt(
                        final_output, snap),
                    final_local_manipulation=local_label,
                    why=("存在强候选/强响应候选，但最终 suspicious_regions "
                         "未采纳该候选；见模型排除理由摘录"))

    if explained_regions:
        findings = [
            item for item in findings
            if not (item.get("code") == "bbox_candidate_mismatch"
                    and item.get("region_index") in explained_regions
                    and item.get("audit_status") == "clear_fact_error"
                    and item.get("kind") == "structured_region_citation")]
    summary_codes: Dict[str, int] = {}
    for item in findings:
        summary_codes[str(item.get("code"))] = summary_codes.get(
            str(item.get("code")), 0) + 1
    relation_type_counts: Dict[str, int] = {}
    for rel in actual_relations.values():
        rtype = str(rel.get("spatial_relation") or "unknown")
        relation_type_counts[rtype] = relation_type_counts.get(rtype, 0) + 1
    status_counts: Dict[str, int] = {}
    for item in findings:
        status_counts[str(item.get("audit_status"))] = status_counts.get(
            str(item.get("audit_status")), 0) + 1
    return {
        "schema": SCHEMA,
        "mode": "audit_only",
        "regions": {
            **region_roles,
            "candidates": candidate_entries,
        },
        "region_roles": region_roles,
        "candidates": candidate_entries,
        "spatial_relations": relations,
        "findings": findings,
        "summary": {
            "finding_codes": summary_codes,
            "audit_status_counts": status_counts,
            "n_findings": len(findings),
            "n_defect": sum(1 for f in findings
                            if f.get("severity") == "defect"),
            "n_suspect": sum(1 for f in findings
                             if f.get("severity") == "suspect"),
            "n_explained": sum(1 for f in findings
                               if f.get("severity") == "explained"),
            "n_fact": sum(1 for f in findings
                          if f.get("severity") == "fact"),
            "requested_region_low_n": sum(
                1 for f in findings
                if f.get("code") == "low_response_in_claimed_region"
                or f.get("code") == "requested_region_low_independent_high"),
            "requested_region_mixed_n": summary_codes.get(
                "requested_region_mixed_independent_candidates", 0),
            "semantic_expansion_explained_n": summary_codes.get(
                "semantic_expansion_explained", 0),
            "strong_candidate_not_adopted_n": summary_codes.get(
                "strong_candidate_not_adopted", 0),
            "dual_non_strong_same_region_adopted_n": summary_codes.get(
                "dual_non_strong_same_region_adopted", 0),
            "misreference_n": sum(
                1 for f in findings
                if f.get("code") in (
                    "bbox_candidate_mismatch", "candidate_id_not_found",
                    "unknown_evidence_id", "unmeasured_evidence_id",
                    "evidence_source_mismatch", "evidence_candidate_mismatch",
                    "same_region_support_missing",
                    "text_structured_same_region_conflict",
                    "same_region_citation")),
            "actual_mask_spatial_relation_counts": relation_type_counts,
            "actual_mask_spatial_relation_n": len(actual_relations),
        },
    }
