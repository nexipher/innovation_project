"""Candidate regions from existing local-expert heatmaps.

This is a view of the TruFor/PIM maps already delivered to the session.  It
does not call either expert and does not read masks or ground truth.

The ranking formula is the offline-validated one:
``mean response in the component * sqrt(area / image area)``.
When both experts have returned, components with mask IoU >= 0.20 are paired
greedily by highest IoU, each component at most once; the merged region is the
union, its rank score is the higher of the two, and unmatched components stay
as their own candidates.  Overlap and reliability are descriptive only: they
never change the rank score and never remove a candidate.
"""

from __future__ import annotations

import copy
import math
import re
from typing import Dict, List, Optional

import cv2
import numpy as np

from state_machine.spatial_relations import (
    SPATIAL_RELATION_THRESHOLDS, compute_spatial_relation,
    relation_refs_by_candidate,
)

HIGH = 0.5
MERGE_IOU = 0.20


def _resize(array, source_h: int, source_w: int) -> Optional[np.ndarray]:
    if array is None:
        return None
    array = np.asarray(array, dtype=np.float64)
    if array.ndim != 2 or array.size == 0:
        return None
    if array.shape[:2] == (source_h, source_w):
        return array
    return cv2.resize(array, (source_w, source_h),
                      interpolation=cv2.INTER_LINEAR)


def _norm_bbox(bbox: List[int], height: int, width: int) -> List[int]:
    ymin, xmin, ymax, xmax = bbox
    return [
        int(round(ymin / max(1, height) * 1000)),
        int(round(xmin / max(1, width) * 1000)),
        int(round(ymax / max(1, height) * 1000)),
        int(round(xmax / max(1, width) * 1000)),
    ]


def _mask_iou(left: np.ndarray, right: np.ndarray) -> float:
    union = np.logical_or(left, right).sum()
    if not union:
        return 0.0
    return float(np.logical_and(left, right).sum()) / float(union)


def _components(source_name: str, source_label: str, evidence_id: Optional[str],
                map_array: np.ndarray, conf_array: Optional[np.ndarray],
                source_h: int, source_w: int) -> List[dict]:
    high = (map_array >= HIGH).astype(np.uint8)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(
        high, connectivity=8)
    out: List[dict] = []
    total = float(source_h * source_w)
    for index in range(1, count):
        mask = labels == index
        area = int(stats[index, cv2.CC_STAT_AREA])
        if not area:
            continue
        x = int(stats[index, cv2.CC_STAT_LEFT])
        y = int(stats[index, cv2.CC_STAT_TOP])
        w = int(stats[index, cv2.CC_STAT_WIDTH])
        h = int(stats[index, cv2.CC_STAT_HEIGHT])
        mean_response = float(map_array[mask].mean())
        area_fraction = area / total
        reliability = (float(conf_array[mask].mean())
                       if conf_array is not None else None)
        out.append({
            "_mask": mask,
            "_source_name": source_name,
            "_source_label": source_label,
            "_evidence_id": evidence_id,
            "_raw_index": int(index),
            "bbox_pixels": [y, x, y + h, x + w],
            "bbox_normalized_1000": _norm_bbox([y, x, y + h, x + w],
                                               source_h, source_w),
            "mean_response": mean_response,
            "area_fraction": area_fraction,
            "rank_score": mean_response * math.sqrt(area_fraction),
            "high_response_pixels": area,
            "sources": [source_label],
            "reliability": reliability,
            "reliability_source": source_label if reliability is not None else None,
            "aligned_evidence": [{
                "expert": source_label,
                "evidence_id": evidence_id,
                "panels": ("anomaly + confidence maps" if reliability is not None
                           else "PIM anomaly map"),
            }],
        })
    return out


def _union_bbox(mask: np.ndarray, source_h: int, source_w: int) -> List[int]:
    ys, xs = np.where(mask)
    if not ys.size:
        return [0, 0, 0, 0]
    return [int(ys.min()), int(xs.min()),
            int(ys.max()) + 1, int(xs.max()) + 1]


def _source_entry(candidate: dict) -> dict:
    reliability = candidate.get("reliability")
    return {
        "bbox_normalized_1000": candidate["bbox_normalized_1000"],
        "evidence_id": candidate.get("_evidence_id"),
        "mean_response": round(float(candidate["mean_response"]), 6),
        "area_fraction": round(float(candidate["area_fraction"]), 6),
        "high_response_pixels": int(candidate["high_response_pixels"]),
        "reliability": (round(float(reliability), 6)
                        if isinstance(reliability, (int, float)) else None),
        "reliability_source": candidate.get("reliability_source"),
    }


def _merge(left: dict, right: dict, iou: float,
           conf_by_source: Dict[str, Optional[np.ndarray]],
           source_h: int, source_w: int) -> dict:
    mask = np.logical_or(left["_mask"], right["_mask"])
    overlap_mask = np.logical_and(left["_mask"], right["_mask"])
    labels = sorted(set(left["sources"]) | set(right["sources"]))
    evidence = []
    seen = set()
    for item in left["aligned_evidence"] + right["aligned_evidence"]:
        key = (item.get("expert"), item.get("evidence_id"))
        if key in seen:
            continue
        seen.add(key)
        evidence.append(item)
    reliability = None
    reliability_source = None
    trufor_conf = conf_by_source.get("trufor_expert")
    if trufor_conf is not None:
        reliability = float(trufor_conf[mask].mean())
        reliability_source = "trufor"
    area = int(mask.sum())
    total = float(source_h * source_w)
    ymin, xmin, ymax, xmax = _union_bbox(mask, source_h, source_w)
    per_source = {
        left["_source_label"]: _source_entry(left),
        right["_source_label"]: _source_entry(right),
    }
    overlap = None
    overlap_area = int(overlap_mask.sum())
    if overlap_area:
        oy0, ox0, oy1, ox1 = _union_bbox(overlap_mask, source_h, source_w)
        overlap = {
            "bbox_normalized_1000": _norm_bbox(
                [oy0, ox0, oy1, ox1], source_h, source_w),
            "area_fraction": round(overlap_area / total, 6),
            "high_response_pixels": overlap_area,
            "mask_iou": round(float(iou), 6),
            "overlap_fraction_of_trufor": round(
                overlap_area / max(1, int(left["_mask"].sum())), 6),
            "overlap_fraction_of_pim": round(
                overlap_area / max(1, int(right["_mask"].sum())), 6),
            "trufor_reliability_mean": (
                round(float(trufor_conf[overlap_mask].mean()), 6)
                if trufor_conf is not None else None),
            "trufor_reliability_source": (
                "trufor" if trufor_conf is not None else None),
        }
    return {
        "_mask": mask,
        "_raw_components": [left, right],
        "_source_name": left["_source_name"],
        "_source_label": left["_source_label"],
        "_evidence_id": left["_evidence_id"],
        "bbox_pixels": [ymin, xmin, ymax, xmax],
        "bbox_normalized_1000": _norm_bbox([ymin, xmin, ymax, xmax],
                                           source_h, source_w),
        "mean_response": max(left["mean_response"], right["mean_response"]),
        "area_fraction": area / total,
        "rank_score": max(left["rank_score"], right["rank_score"]),
        "high_response_pixels": area,
        "sources": labels,
        "reliability": reliability,
        "reliability_source": reliability_source,
        "aligned_evidence": evidence,
        "per_source": per_source,
        **({"overlap": overlap} if overlap is not None else {}),
        "merged_from": labels,
        "merge_iou": float(iou),
    }


def _normalized_bbox_iou(left, right) -> float:
    if not (isinstance(left, list) and isinstance(right, list)
            and len(left) == 4 and len(right) == 4):
        return 0.0
    ay0, ax0, ay1, ax1 = [float(v) for v in left]
    by0, bx0, by1, bx1 = [float(v) for v in right]
    inter = max(0.0, min(ay1, by1) - max(ay0, by0)) * max(
        0.0, min(ax1, bx1) - max(ax0, bx0))
    union = ((ay1 - ay0) * (ax1 - ax0)
             + (by1 - by0) * (bx1 - bx0) - inter)
    return inter / union if union > 0 else 0.0


def _candidate_class(candidate: dict) -> str:
    """Full-frame and local candidates are matched separately for IDs."""
    bbox = candidate.get("bbox_normalized_1000")
    if bbox == [0, 0, 1000, 1000]:
        return "full"
    area = candidate.get("area_fraction")
    if isinstance(area, (int, float)) and float(area) >= 0.98:
        return "full"
    return "local"


def assign_stable_ids(candidates: List[dict],
                      previous: Optional[List[dict]] = None) -> List[dict]:
    """Reuse a prior candidate ID for the same region; mint IDs for new ones.

    Matching is one-to-one on normalized bbox IoU >= 0.20, highest first.
    Sorting of the returned list is unchanged; only IDs are carried over.
    """
    out = [dict(item) for item in candidates]
    prior = [item for item in (previous or [])
             if isinstance(item, dict) and item.get("candidate_id")]
    pairs = []
    for p_index, old in enumerate(prior):
        for n_index, new in enumerate(out):
            if _candidate_class(old) != _candidate_class(new):
                continue
            iou = _normalized_bbox_iou(
                old.get("bbox_normalized_1000"),
                new.get("bbox_normalized_1000"))
            if iou >= MERGE_IOU:
                pairs.append((iou, p_index, n_index))
    pairs.sort(key=lambda item: (-item[0], -item[1], -item[2]))
    used_prior = set()
    assigned = {}
    for _iou, p_index, n_index in pairs:
        if p_index in used_prior or n_index in assigned:
            continue
        used_prior.add(p_index)
        assigned[n_index] = prior[p_index]["candidate_id"]
    max_number = 0
    for old in prior:
        match = re.fullmatch(r"c(\d+)", str(old.get("candidate_id", "")))
        if match:
            max_number = max(max_number, int(match.group(1)))
    next_number = max_number + 1
    for index, item in enumerate(out):
        cid = assigned.get(index)
        if not cid:
            cid = f"c{next_number}"
            next_number += 1
        item["candidate_id"] = cid
    return out


def _public(candidate: dict) -> dict:
    item = {
        "candidate_id": "",
        "bbox_normalized_1000": candidate["bbox_normalized_1000"],
        "sources": candidate["sources"],
        "rank_score": round(float(candidate["rank_score"]), 6),
        "mean_response": round(float(candidate["mean_response"]), 6),
        "area_fraction": round(float(candidate["area_fraction"]), 6),
        "high_response_pixels": int(candidate["high_response_pixels"]),
        "reliability": (
            round(float(candidate["reliability"]), 6)
            if candidate["reliability"] is not None else None),
        "reliability_source": candidate["reliability_source"],
        "aligned_evidence": candidate["aligned_evidence"],
    }
    if candidate.get("merged_from"):
        item["merged_from"] = candidate["merged_from"]
        item["merge_iou"] = round(float(candidate["merge_iou"]), 6)
        if candidate.get("per_source"):
            item["per_source"] = dict(candidate["per_source"])
        if candidate.get("overlap"):
            item["overlap"] = dict(candidate["overlap"])
    else:
        item["per_source"] = {
            candidate["_source_label"]: _source_entry(candidate)
        }
    return item


def _raw_components(item: dict) -> List[dict]:
    raw = item.get("_raw_components")
    if isinstance(raw, list) and raw:
        return list(raw)
    return [item]


def _previous_candidate_entries(previous: Optional[List[dict]]) -> List[dict]:
    """Expert-specific bbox entries of previously delivered candidates."""
    entries: List[dict] = []
    for cand in previous or []:
        if not isinstance(cand, dict) or not cand.get("candidate_id"):
            continue
        cid = str(cand.get("candidate_id"))
        per_source = cand.get("per_source") if isinstance(
            cand.get("per_source"), dict) else {}
        added = False
        for expert, data in per_source.items():
            if not isinstance(data, dict):
                continue
            bbox = data.get("bbox_normalized_1000") or cand.get(
                "bbox_normalized_1000")
            if isinstance(bbox, list) and len(bbox) == 4:
                entries.append({
                    "candidate_id": cid,
                    "expert": str(expert),
                    "bbox_normalized_1000": bbox,
                    "evidence_id": data.get("evidence_id"),
                })
                added = True
        if not added:
            bbox = cand.get("bbox_normalized_1000")
            if isinstance(bbox, list) and len(bbox) == 4:
                for source in cand.get("sources") or []:
                    entries.append({
                        "candidate_id": cid,
                        "expert": str(source),
                        "bbox_normalized_1000": bbox,
                        "evidence_id": None,
                    })
    return entries


def _cid_sort_key(candidate_id: str, fallback: int = 0):
    match = re.fullmatch(r"c(\d+)", str(candidate_id or ""))
    if match:
        return (0, int(match.group(1)), str(candidate_id))
    return (1, str(candidate_id), int(fallback))


def build_candidates_with_spatial(
        maps: Dict[str, dict],
        source_h: int, source_w: int,
        source_labels: Optional[Dict[str, str]] = None,
        evidence_ids: Optional[Dict[str, str]] = None,
        max_candidates: int = 3,
        previous: Optional[List[dict]] = None,
        thresholds: Optional[Dict[str, float]] = None) -> dict:
    """Build the unchanged numbered candidates plus cross-expert relations.

    Candidate construction/merge/ranking/limit/stable-ID logic is byte-for-byte
    the existing rule.  Spatial relations are computed separately from the raw
    component masks before the top-N limit, and mapped onto the stable
    candidate IDs (including previously delivered candidates that are not in
    the current top-N) so many-to-one/one-to-many relations are not dropped.
    """
    labels = source_labels or {}
    evidence = evidence_ids or {}
    by_source: Dict[str, List[dict]] = {}
    map_by_source: Dict[str, np.ndarray] = {}
    conf_by_source: Dict[str, Optional[np.ndarray]] = {}
    for source_name, payload in (maps or {}).items():
        if not isinstance(payload, dict):
            continue
        map_array = _resize(payload.get("map"), source_h, source_w)
        if map_array is None:
            continue
        conf_array = _resize(payload.get("conf"), source_h, source_w)
        label = labels.get(source_name, source_name)
        by_source[source_name] = _components(
            source_name, label, evidence.get(source_name),
            map_array, conf_array, source_h, source_w)
        map_by_source[source_name] = map_array
        conf_by_source[source_name] = conf_array

    if not by_source:
        return {
            "candidates": [],
            "spatial_relations": [],
            "spatial_relation_thresholds": dict(SPATIAL_RELATION_THRESHOLDS),
            "spatial_relation_basis": "actual_response_mask",
            "raw_component_counts": {},
        }

    trufor = by_source.get("trufor_expert") or []
    pim = by_source.get("pim_expert") or []
    merged: List[dict] = []
    used_trufor = set()
    used_pim = set()
    merge_pairs = set()
    pairs = []
    for i, left in enumerate(trufor):
        for j, right in enumerate(pim):
            iou = _mask_iou(left["_mask"], right["_mask"])
            if iou >= MERGE_IOU:
                pairs.append((iou, i, j))
    pairs.sort(key=lambda item: (-item[0], -item[1], -item[2]))
    for iou, i, j in pairs:
        if i in used_trufor or j in used_pim:
            continue
        used_trufor.add(i)
        used_pim.add(j)
        merge_pairs.add((id(trufor[i]), id(pim[j])))
        merged.append(_merge(trufor[i], pim[j], iou, conf_by_source,
                             source_h, source_w))
    merged.extend(left for i, left in enumerate(trufor)
                  if i not in used_trufor)
    merged.extend(right for j, right in enumerate(pim)
                  if j not in used_pim)
    merged.sort(key=lambda item: (-item["rank_score"],
                                  -item["area_fraction"]))
    selected_internal = merged[:max_candidates]
    public = assign_stable_ids(
        [_public(item) for item in selected_internal], previous)

    # Map raw components to the stable candidate IDs of this call (including
    # merged candidates) and, for components not in the current top-N, to the
    # prior delivered candidate with the same expert bbox.
    raw_refs: Dict[int, dict] = {}
    merged_pair_to_candidate: Dict[tuple, str] = {}
    for internal, cand in zip(selected_internal, public):
        cid = cand["candidate_id"]
        raws = _raw_components(internal)
        if len(raws) == 2 and internal.get("merged_from"):
            merged_pair_to_candidate[tuple(sorted((id(raws[0]), id(raws[1]))))] = cid
        for raw in raws:
            raw_refs[id(raw)] = {
                "candidate_id": cid,
                "expert": raw.get("_source_label") or internal.get("_source_label"),
                "evidence_id": raw.get("_evidence_id"),
                "from_current_top": True,
            }

    prior_entries = _previous_candidate_entries(previous)
    for source_name, components in by_source.items():
        expert = labels.get(source_name, source_name)
        expert_priors = [entry for entry in prior_entries
                         if entry.get("expert") == expert]
        if not expert_priors:
            continue
        candidates_for_match = []
        for raw in components:
            if id(raw) in raw_refs:
                continue
            for pidx, entry in enumerate(expert_priors):
                iou = _normalized_bbox_iou(
                    raw.get("bbox_normalized_1000"),
                    entry.get("bbox_normalized_1000"))
                if iou >= 0.5:
                    candidates_for_match.append(
                        (iou, pidx, raw.get("_raw_index", 0), id(raw), raw, entry))
        candidates_for_match.sort(key=lambda row: (-row[0], row[1], row[2]))
        used_prior = set()
        used_raw = set()
        for _iou, pidx, _ridx, rid, raw, entry in candidates_for_match:
            if pidx in used_prior or rid in used_raw:
                continue
            used_prior.add(pidx)
            used_raw.add(rid)
            raw_refs[rid] = {
                "candidate_id": entry["candidate_id"],
                "expert": expert,
                "evidence_id": raw.get("_evidence_id") or entry.get("evidence_id"),
                "from_current_top": False,
                "prior_matched": True,
            }

    relation_thresholds = dict(SPATIAL_RELATION_THRESHOLDS)
    if thresholds:
        relation_thresholds.update(thresholds)
    trufor_map = map_by_source.get("trufor_expert")
    trufor_conf = conf_by_source.get("trufor_expert")
    pim_map = map_by_source.get("pim_expert")
    relations: List[dict] = []
    seen_rel = set()
    for tr in trufor:
        ref_t = raw_refs.get(id(tr))
        if not ref_t:
            continue
        for pr in pim:
            ref_p = raw_refs.get(id(pr))
            if not ref_p:
                continue
            tcid = str(ref_t["candidate_id"])
            pcid = str(ref_p["candidate_id"])
            # A single merged candidate has one relation; separate raw
            # component pairs with distinct candidate IDs are all preserved
            # (many-to-one and one-to-many).
            if tcid == pcid and (tcid, pcid) in seen_rel:
                continue
            if (tcid, pcid) in seen_rel:
                continue
            seen_rel.add((tcid, pcid))
            pair_key = tuple(sorted((id(tr), id(pr))))
            merged_cid = merged_pair_to_candidate.get(pair_key)
            rel = compute_spatial_relation(
                trufor_mask=tr["_mask"], pim_mask=pr["_mask"],
                trufor_map=trufor_map, trufor_conf=trufor_conf,
                pim_map=pim_map, height=source_h, width=source_w,
                trufor_candidate_id=tcid, pim_candidate_id=pcid,
                trufor_bbox_normalized_1000=tr.get("bbox_normalized_1000"),
                pim_bbox_normalized_1000=pr.get("bbox_normalized_1000"),
                trufor_bbox_pixels=tr.get("bbox_pixels"),
                pim_bbox_pixels=pr.get("bbox_pixels"),
                trufor_evidence_id=ref_t.get("evidence_id"),
                pim_evidence_id=ref_p.get("evidence_id"),
                merged_by_existing_rule=bool(merged_cid),
                merged_candidate_id=merged_cid,
                thresholds=relation_thresholds,
            )
            relations.append(rel)
    relations.sort(key=lambda rel: (
        _cid_sort_key(rel.get("trufor_candidate_id")),
        _cid_sort_key(rel.get("pim_candidate_id")),
        str(rel.get("relation_id"))))

    # Enrich a merged candidate's existing overlap with the independently
    # computed relation facts and response stats (additive only).
    for rel in relations:
        mc_id = rel.get("merged_candidate_id")
        if not mc_id:
            continue
        for cand in public:
            if str(cand.get("candidate_id")) != str(mc_id):
                continue
            overlap = dict(cand.get("overlap") or {})
            overlap.update({
                "spatial_relation": rel["spatial_relation"],
                "relation_type": rel["relation_type"],
                "mask_basis": rel["mask_basis"],
                "mask_iou": rel["mask_iou"],
                "trufor_covered_by_pim": rel["trufor_covered_by_pim"],
                "pim_covered_by_trufor": rel["pim_covered_by_trufor"],
                "overlap_fraction_of_trufor": rel["overlap_fraction_of_trufor"],
                "overlap_fraction_of_pim": rel["overlap_fraction_of_pim"],
                "intersection_pixels": rel["intersection_pixels"],
                "intersection_area_fraction": rel["intersection_area_fraction"],
                "pim_in_trufor_mask": copy.deepcopy(rel["pim_in_trufor_mask"]),
                "trufor_in_pim_mask": copy.deepcopy(rel["trufor_in_pim_mask"]),
                "bbox_response_stats": copy.deepcopy(rel["bbox_response_stats"]),
                "merged_by_existing_rule": True,
            })
            cand["overlap"] = overlap

    refs_by_candidate = relation_refs_by_candidate(relations)
    for cand in public:
        refs = refs_by_candidate.get(str(cand.get("candidate_id")))
        if refs:
            cand["spatial_relations"] = copy.deepcopy(refs)

    return {
        "candidates": public,
        "spatial_relations": relations,
        "spatial_relation_thresholds": relation_thresholds,
        "spatial_relation_basis": "actual_response_mask",
        "raw_component_counts": {
            labels.get(source_name, source_name): len(components)
            for source_name, components in by_source.items()},
    }


def build_candidates(maps: Dict[str, dict],
                     source_h: int, source_w: int,
                     source_labels: Optional[Dict[str, str]] = None,
                     evidence_ids: Optional[Dict[str, str]] = None,
                     max_candidates: int = 3,
                     previous: Optional[List[dict]] = None) -> List[dict]:
    """Return the top numbered candidates from the delivered local maps."""
    return build_candidates_with_spatial(
        maps, source_h, source_w, source_labels=source_labels,
        evidence_ids=evidence_ids, max_candidates=max_candidates,
        previous=previous)["candidates"]
