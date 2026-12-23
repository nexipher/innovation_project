"""Cross-expert spatial relations from actual delivered response masks.

§14.175 computes descriptive spatial facts between the TruFor and PIM
candidate components independently of the existing one-to-one candidate merge
rule.  It never changes candidate ranking, IDs, merge results or labels.

Thresholds are centralized here and are descriptive only: they classify the
geometry, they do not decide Tampered / Not tampered / Uncertain.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, Iterable, List, Optional

import numpy as np

SPATIAL_RELATION_SCHEMA = "cross_expert_spatial_relation/1"
SPATIAL_RELATION_THRESHOLDS: Dict[str, float] = {
    "overlap_mask_iou": 0.20,
    "containment_coverage": 0.80,
    "partial_overlap_coverage": 0.20,
}

HIGH_RESPONSE_THRESHOLD = 0.5
_TOTAL_PIXEL_EPS = 1.0


def _round(value: Any, digits: int = 6) -> Optional[float]:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return round(float(value), digits)
    return None


def _rate(num: Any, den: Any, digits: int = 6) -> float:
    try:
        den_f = float(den)
    except (TypeError, ValueError):
        return 0.0
    if den_f <= 0:
        return 0.0
    return round(float(num) / den_f, digits)


def classify_spatial_relation(mask_iou: float,
                              trufor_covered_by_pim: float,
                              pim_covered_by_trufor: float,
                              *,
                              intersection_pixels: int = 1,
                              thresholds: Optional[Dict[str, float]] = None
                              ) -> Dict[str, Any]:
    """Classify one TruFor/PIM mask pair into the §14.175 categories."""
    th = dict(SPATIAL_RELATION_THRESHOLDS)
    if thresholds:
        th.update(thresholds)
    iou = float(mask_iou or 0.0)
    cov_t = float(trufor_covered_by_pim or 0.0)
    cov_p = float(pim_covered_by_trufor or 0.0)
    containment = None
    if int(intersection_pixels or 0) <= 0:
        label = "disjoint"
    elif iou >= float(th["overlap_mask_iou"]):
        label = "overlap"
    elif cov_t >= float(th["containment_coverage"]):
        label = "containment"
        containment = "pim_contains_trufor"
    elif cov_p >= float(th["containment_coverage"]):
        label = "containment"
        containment = "trufor_contains_pim"
    elif max(cov_t, cov_p) >= float(th["partial_overlap_coverage"]):
        label = "partial_overlap"
    else:
        label = "weak_overlap"
    return {
        "spatial_relation": label,
        "relation_type": label,
        "containment": containment,
    }


def _mask_response_stats(map_array: Optional[np.ndarray],
                         mask: np.ndarray) -> Optional[Dict[str, Any]]:
    if map_array is None:
        return None
    arr = np.asarray(map_array, dtype=np.float64)
    if arr.ndim != 2 or arr.shape != mask.shape:
        return None
    values = arr[mask]
    if values.size == 0:
        return {
            "mean_response": None,
            "peak_response": None,
            "high_response_fraction": None,
            "high_response_pixels": 0,
            "area_pixels": 0,
        }
    high = values >= HIGH_RESPONSE_THRESHOLD
    return {
        "mean_response": round(float(values.mean()), 6),
        "peak_response": round(float(values.max()), 6),
        "high_response_fraction": round(float(high.mean()), 6),
        "high_response_pixels": int(high.sum()),
        "area_pixels": int(values.size),
    }


def _reliability_stats(conf_array: Optional[np.ndarray],
                       mask: np.ndarray) -> Optional[Dict[str, Any]]:
    if conf_array is None:
        return None
    arr = np.asarray(conf_array, dtype=np.float64)
    if arr.ndim != 2 or arr.shape != mask.shape:
        return None
    values = arr[mask]
    if values.size == 0:
        return {"mean": None, "min": None, "max": None, "source": "trufor"}
    return {
        "mean": round(float(values.mean()), 6),
        "min": round(float(values.min()), 6),
        "max": round(float(values.max()), 6),
        "source": "trufor",
    }


def _bbox_pixels(bbox_norm: Any, height: int, width: int) -> Optional[List[int]]:
    if not (isinstance(bbox_norm, (list, tuple)) and len(bbox_norm) == 4):
        return None
    try:
        y0, x0, y1, x1 = [float(v) for v in bbox_norm]
    except (TypeError, ValueError):
        return None
    return [
        max(0, min(height, int(round(y0 / 1000.0 * height)))),
        max(0, min(width, int(round(x0 / 1000.0 * width)))),
        max(0, min(height, int(round(y1 / 1000.0 * height)))),
        max(0, min(width, int(round(x1 / 1000.0 * width)))),
    ]


def _bbox_response_stats(map_array: Optional[np.ndarray],
                         conf_array: Optional[np.ndarray],
                         bbox_pixels: Optional[List[int]],
                         height: int,
                         width: int) -> Optional[Dict[str, Any]]:
    if map_array is None or not (isinstance(bbox_pixels, (list, tuple))
                                 and len(bbox_pixels) == 4):
        return None
    arr = np.asarray(map_array, dtype=np.float64)
    if arr.ndim != 2 or arr.shape[:2] != (height, width):
        return None
    y0, x0, y1, x1 = [int(v) for v in bbox_pixels]
    y0 = max(0, min(height - 1, y0))
    x0 = max(0, min(width - 1, x0))
    y1 = max(y0 + 1, min(height, y1))
    x1 = max(x0 + 1, min(width, x1))
    region = arr[y0:y1, x0:x1]
    if region.size == 0:
        return None
    high = region >= HIGH_RESPONSE_THRESHOLD
    out: Dict[str, Any] = {
        "region_basis": "bbox",
        "bbox_pixels": [y0, x0, y1, x1],
        "mean_response": round(float(region.mean()), 6),
        "peak_response": round(float(region.max()), 6),
        "high_response_fraction": round(float(high.mean()), 6),
        "high_response_pixels": int(high.sum()),
        "area_pixels": int(region.size),
    }
    if conf_array is not None:
        conf = np.asarray(conf_array, dtype=np.float64)
        if conf.ndim == 2 and conf.shape[:2] == (height, width):
            c = conf[y0:y1, x0:x1]
            out["reliability_mean"] = round(float(c.mean()), 6)
            out["reliability_source"] = "trufor"
    return out


def _bbox_area_fraction(bbox_norm: Any) -> Optional[float]:
    if not (isinstance(bbox_norm, (list, tuple)) and len(bbox_norm) == 4):
        return None
    try:
        y0, x0, y1, x1 = [max(0.0, min(1000.0, float(v))) for v in bbox_norm]
    except (TypeError, ValueError):
        return None
    return round(max(0.0, y1 - y0) * max(0.0, x1 - x0) / 1_000_000.0, 6)


def compute_spatial_relation(
    *,
    trufor_mask: np.ndarray,
    pim_mask: np.ndarray,
    trufor_map: Optional[np.ndarray],
    trufor_conf: Optional[np.ndarray],
    pim_map: Optional[np.ndarray],
    height: int,
    width: int,
    trufor_candidate_id: str,
    pim_candidate_id: str,
    trufor_bbox_normalized_1000: Optional[List[int]] = None,
    pim_bbox_normalized_1000: Optional[List[int]] = None,
    trufor_bbox_pixels: Optional[List[int]] = None,
    pim_bbox_pixels: Optional[List[int]] = None,
    trufor_evidence_id: Optional[str] = None,
    pim_evidence_id: Optional[str] = None,
    merged_by_existing_rule: bool = False,
    merged_candidate_id: Optional[str] = None,
    thresholds: Optional[Dict[str, float]] = None,
    relation_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Compute one relation using actual candidate response masks (A= TruFor)."""
    a = np.asarray(trufor_mask, dtype=bool)
    b = np.asarray(pim_mask, dtype=bool)
    if a.shape != b.shape or a.shape != (int(height), int(width)):
        raise ValueError(
            f"mask shape mismatch: {a.shape}, {b.shape}, {(height, width)}")
    total = float(max(1, int(height) * int(width)))
    area_a = int(a.sum())
    area_b = int(b.sum())
    intersection = int(np.logical_and(a, b).sum())
    union = int(np.logical_or(a, b).sum())
    mask_iou = _rate(intersection, union)
    trufor_covered_by_pim = _rate(intersection, area_a)
    pim_covered_by_trufor = _rate(intersection, area_b)
    cls = classify_spatial_relation(
        mask_iou, trufor_covered_by_pim, pim_covered_by_trufor,
        intersection_pixels=intersection, thresholds=thresholds)

    pim_in_trufor_mask = _mask_response_stats(pim_map, a)
    trufor_in_pim_mask = _mask_response_stats(trufor_map, b)
    trufor_rel_in_trufor = _reliability_stats(trufor_conf, a)
    trufor_rel_in_pim = _reliability_stats(trufor_conf, b)
    if pim_in_trufor_mask is not None:
        pim_in_trufor_mask["region_basis"] = "actual_trufor_candidate_mask"
        pim_in_trufor_mask["trufor_reliability_mean"] = (
            trufor_rel_in_trufor.get("mean") if trufor_rel_in_trufor else None)
        pim_in_trufor_mask["trufor_reliability_source"] = (
            "trufor" if trufor_rel_in_trufor else None)
    if trufor_in_pim_mask is not None:
        trufor_in_pim_mask["region_basis"] = "actual_pim_candidate_mask"
        trufor_in_pim_mask["reliability_mean"] = (
            trufor_rel_in_pim.get("mean") if trufor_rel_in_pim else None)
        trufor_in_pim_mask["reliability_source"] = (
            "trufor" if trufor_rel_in_pim else None)

    t_bbox_px = (list(trufor_bbox_pixels) if isinstance(trufor_bbox_pixels, list)
                 else _bbox_pixels(trufor_bbox_normalized_1000, height, width))
    p_bbox_px = (list(pim_bbox_pixels) if isinstance(pim_bbox_pixels, list)
                 else _bbox_pixels(pim_bbox_normalized_1000, height, width))
    bbox_stats = {
        "note": ("bbox-region response statistics are kept separate from "
                 "actual-candidate-mask statistics; bbox overlap alone does "
                 "not infer actual-mask containment."),
        "pim_in_trufor_bbox": _bbox_response_stats(
            pim_map, None, t_bbox_px, height, width),
        "trufor_in_pim_bbox": _bbox_response_stats(
            trufor_map, trufor_conf, p_bbox_px, height, width),
    }
    if isinstance(bbox_stats["pim_in_trufor_bbox"], dict):
        bbox_stats["pim_in_trufor_bbox"]["bbox_normalized_1000"] = (
            list(trufor_bbox_normalized_1000)
            if isinstance(trufor_bbox_normalized_1000, list) else None)
    if isinstance(bbox_stats["trufor_in_pim_bbox"], dict):
        bbox_stats["trufor_in_pim_bbox"]["bbox_normalized_1000"] = (
            list(pim_bbox_normalized_1000)
            if isinstance(pim_bbox_normalized_1000, list) else None)

    rel_id = (relation_id or
              f"xrel-{trufor_candidate_id}-{pim_candidate_id}")
    out: Dict[str, Any] = {
        "schema": SPATIAL_RELATION_SCHEMA,
        "relation_id": rel_id,
        "mask_basis": "actual_response_mask",
        "spatial_relation": cls["spatial_relation"],
        "relation_type": cls["relation_type"],
        "containment": cls["containment"],
        "merged_by_existing_rule": bool(merged_by_existing_rule),
        "merged_candidate_id": merged_candidate_id,
        "mask_iou": mask_iou,
        "trufor_covered_by_pim": trufor_covered_by_pim,
        "pim_covered_by_trufor": pim_covered_by_trufor,
        "overlap_fraction_of_trufor": trufor_covered_by_pim,
        "overlap_fraction_of_pim": pim_covered_by_trufor,
        "intersection_pixels": intersection,
        "intersection_area_fraction": round(intersection / total, 6),
        "trufor_candidate_id": trufor_candidate_id,
        "pim_candidate_id": pim_candidate_id,
        "trufor_expert": "trufor",
        "pim_expert": "pim",
        "trufor_evidence_id": trufor_evidence_id,
        "pim_evidence_id": pim_evidence_id,
        "trufor_bbox_normalized_1000": (
            list(trufor_bbox_normalized_1000)
            if isinstance(trufor_bbox_normalized_1000, list) else None),
        "pim_bbox_normalized_1000": (
            list(pim_bbox_normalized_1000)
            if isinstance(pim_bbox_normalized_1000, list) else None),
        "trufor_area_pixels": area_a,
        "trufor_area_fraction": round(area_a / total, 6),
        "pim_area_pixels": area_b,
        "pim_area_fraction": round(area_b / total, 6),
        "trufor_bbox_area_fraction": _bbox_area_fraction(
            trufor_bbox_normalized_1000),
        "pim_bbox_area_fraction": _bbox_area_fraction(
            pim_bbox_normalized_1000),
        "trufor_candidate": {
            "candidate_id": trufor_candidate_id,
            "expert": "trufor",
            "evidence_id": trufor_evidence_id,
            "bbox_normalized_1000": (
                list(trufor_bbox_normalized_1000)
                if isinstance(trufor_bbox_normalized_1000, list) else None),
            "area_pixels": area_a,
            "area_fraction": round(area_a / total, 6),
            "bbox_area_fraction": _bbox_area_fraction(
                trufor_bbox_normalized_1000),
        },
        "pim_candidate": {
            "candidate_id": pim_candidate_id,
            "expert": "pim",
            "evidence_id": pim_evidence_id,
            "bbox_normalized_1000": (
                list(pim_bbox_normalized_1000)
                if isinstance(pim_bbox_normalized_1000, list) else None),
            "area_pixels": area_b,
            "area_fraction": round(area_b / total, 6),
            "bbox_area_fraction": _bbox_area_fraction(
                pim_bbox_normalized_1000),
        },
        "pim_in_trufor_mask": pim_in_trufor_mask,
        "trufor_in_pim_mask": trufor_in_pim_mask,
        "trufor_reliability_mean_in_trufor_mask": (
            trufor_rel_in_trufor.get("mean") if trufor_rel_in_trufor else None),
        "trufor_reliability_mean_in_pim_mask": (
            trufor_rel_in_pim.get("mean") if trufor_rel_in_pim else None),
        "bbox_response_stats": bbox_stats,
        "thresholds": {
            "overlap_mask_iou": float(
                (thresholds or SPATIAL_RELATION_THRESHOLDS).get(
                    "overlap_mask_iou", 0.20)),
            "containment_coverage": float(
                (thresholds or SPATIAL_RELATION_THRESHOLDS).get(
                    "containment_coverage", 0.80)),
            "partial_overlap_coverage": float(
                (thresholds or SPATIAL_RELATION_THRESHOLDS).get(
                    "partial_overlap_coverage", 0.20)),
        },
    }
    return out


def compact_relation_ref(relation: Dict[str, Any],
                         *,
                         peer_candidate_id: Optional[str] = None,
                         peer_expert: Optional[str] = None,
                         peer_evidence_id: Optional[str] = None,
                         own_evidence_id: Optional[str] = None
                         ) -> Dict[str, Any]:
    """Small per-candidate reference; the full fact lives once at token level."""
    out = {
        "relation_id": relation.get("relation_id"),
        "spatial_relation": relation.get("spatial_relation"),
        "relation_type": relation.get("relation_type"),
        "containment": relation.get("containment"),
        "mask_basis": relation.get("mask_basis"),
        "mask_iou": relation.get("mask_iou"),
        "trufor_covered_by_pim": relation.get("trufor_covered_by_pim"),
        "pim_covered_by_trufor": relation.get("pim_covered_by_trufor"),
        "merged_by_existing_rule": relation.get("merged_by_existing_rule"),
        "merged_candidate_id": relation.get("merged_candidate_id"),
    }
    if peer_candidate_id is not None:
        out["peer_candidate_id"] = peer_candidate_id
    if peer_expert is not None:
        out["peer_expert"] = peer_expert
    if peer_evidence_id is not None:
        out["peer_evidence_id"] = peer_evidence_id
    if own_evidence_id is not None:
        out["evidence_id"] = own_evidence_id
    return out


def relation_refs_by_candidate(relations: Iterable[Dict[str, Any]]
                               ) -> Dict[str, List[Dict[str, Any]]]:
    """Compact per-candidate spatial relation references (many-to-one kept)."""
    refs: Dict[str, List[Dict[str, Any]]] = {}
    for rel in relations or []:
        if not isinstance(rel, dict):
            continue
        tcid = str(rel.get("trufor_candidate_id") or "")
        pcid = str(rel.get("pim_candidate_id") or "")
        if tcid and tcid != pcid:
            refs.setdefault(tcid, []).append(compact_relation_ref(
                rel, peer_candidate_id=pcid, peer_expert="pim",
                peer_evidence_id=rel.get("pim_evidence_id"),
                own_evidence_id=rel.get("trufor_evidence_id")))
        if pcid and pcid != tcid:
            refs.setdefault(pcid, []).append(compact_relation_ref(
                rel, peer_candidate_id=tcid, peer_expert="trufor",
                peer_evidence_id=rel.get("trufor_evidence_id"),
                own_evidence_id=rel.get("pim_evidence_id")))
        if tcid and tcid == pcid:
            # A merged candidate keeps its existing per_source/overlap pack;
            # the full relation is still available at token level.
            refs.setdefault(tcid, []).append(compact_relation_ref(
                rel, peer_candidate_id=pcid, peer_expert="pim",
                peer_evidence_id=rel.get("pim_evidence_id"),
                own_evidence_id=rel.get("trufor_evidence_id")))
    return refs


def _expert_label(name: Any) -> str:
    return {"trufor": "TruFor", "pim": "PIM"}.get(
        str(name or "").lower(), str(name or "").upper())


def _fmt_prob(value: Any) -> str:
    return f"{float(value):.3f}" if isinstance(
        value, (int, float)) and not isinstance(value, bool) else "不可用"


def _fmt_pct(value: Any) -> str:
    return (f"{float(value) * 100:.1f}%" if isinstance(
        value, (int, float)) and not isinstance(value, bool) else "不可用")


def _fmt_fraction_pct(value: Any) -> str:
    return (f"{float(value) * 100:.1f}%" if isinstance(
        value, (int, float)) and not isinstance(value, bool) else "不可用")


def _response_clause(rel: Dict[str, Any]) -> str:
    p = rel.get("pim_in_trufor_mask") or {}
    t = rel.get("trufor_in_pim_mask") or {}
    return (
        f"PIM 在 TruFor 候选实际响应掩码内：平均响应 {_fmt_prob(p.get('mean_response'))}、"
        f"峰值 {_fmt_prob(p.get('peak_response'))}、高响应占比 "
        f"{_fmt_pct(p.get('high_response_fraction'))}"
        f"（TruFor 同区可靠性均值 {_fmt_prob(p.get('trufor_reliability_mean'))}）；"
        f"TruFor 在 PIM 候选实际响应掩码内：平均响应 "
        f"{_fmt_prob(t.get('mean_response'))}、峰值 {_fmt_prob(t.get('peak_response'))}、"
        f"高响应占比 {_fmt_pct(t.get('high_response_fraction'))}、"
        f"可靠性均值 {_fmt_prob(t.get('reliability_mean'))}。")


def relation_delivery_text(rel: Dict[str, Any],
                           *,
                           include_bbox: bool = False) -> str:
    """Natural Chinese statement of one measured relation for the model."""
    if not isinstance(rel, dict):
        return ""
    tcid = rel.get("trufor_candidate_id") or "TruFor 候选"
    pcid = rel.get("pim_candidate_id") or "PIM 候选"
    rtype = str(rel.get("spatial_relation") or "unknown")
    iou = _fmt_prob(rel.get("mask_iou"))
    cov_t = _fmt_pct(rel.get("trufor_covered_by_pim"))
    cov_p = _fmt_pct(rel.get("pim_covered_by_trufor"))
    merged = bool(rel.get("merged_by_existing_rule"))
    merged_id = rel.get("merged_candidate_id")
    stats = _response_clause(rel)
    if rtype == "containment":
        if rel.get("containment") == "trufor_contains_pim":
            head = (f"TruFor 候选 {tcid} 的响应范围更大，PIM 候选 {pcid} 的"
                    f"异常区域较小（trufor_contains_pim）")
        else:
            head = (f"TruFor 候选 {tcid} 的异常区域较小，PIM 候选 {pcid} 的"
                    f"响应范围更大（pim_contains_trufor）")
        text = (
            f"{head}：两者的实际响应掩码 mask IoU={iou}（<0.20，未达到现有"
            f"候选合并条件，merged_by_existing_rule=false，保持各自候选ID）。"
            f"PIM 覆盖 TruFor 候选实际响应区域的 {cov_t}，TruFor 覆盖 PIM 候选"
            f"实际响应区域的 {cov_p}；{stats}"
            "两者存在空间包含关系，可作为局部异常的补充证据，但不能写成已合并为"
            "同一候选，也不能直接等同于两位专家对相同编辑事实的完全确认；"
            "响应范围并不完全一致，大范围异常可能对应完整被编辑对象，也可能来自"
            "背景、弥散异常或低特异性响应，需结合范围、原图内容与可靠性判断。")
    elif rtype == "overlap":
        merge_txt = (f"并已按现有规则合并为同一候选 {merged_id}"
                     if merged and merged_id else
                     "但未合并为同一候选（merged_by_existing_rule=false，保持各自候选ID）")
        text = (
            f"两位专家的自有热区实际相交，mask IoU {iou}：TruFor 候选 {tcid} 与 "
            f"PIM 候选 {pcid} 的实际响应掩码达到同区重合标准（overlap），"
            f"{merge_txt}，可作为同区响应；双向覆盖：PIM 覆盖"
            f"TruFor 实际区域 {cov_t}，TruFor 覆盖 PIM 实际区域 {cov_p}。"
            f"{stats}空间重合描述不自动决定标签，仍需结合原图内容、可靠性和"
            "是否存在具体同区反证判断。")
    elif rtype == "partial_overlap":
        text = (
            f"TruFor 候选 {tcid} 与 PIM 候选 {pcid} 的实际响应掩码存在部分重合"
            f"（partial_overlap，mask IoU={iou}），PIM 覆盖 TruFor 实际区域"
            f" {cov_t}，TruFor 覆盖 PIM 实际区域 {cov_p}；未达到同区重合/合并"
            f"或包含标准。{stats}这只能作为部分空间支持线索，需结合响应强度、"
            "可靠性和原图内容判断关联程度，不能写成完全同区证实。")
    elif rtype == "weak_overlap":
        text = (
            f"TruFor 候选 {tcid} 与 PIM 候选 {pcid} 的实际响应掩码仅有轻微交集"
            f"（weak_overlap，mask IoU={iou}），PIM 覆盖 TruFor 实际区域 {cov_t}，"
            f"TruFor 覆盖 PIM 实际区域 {cov_p}，双向覆盖率均低于20%。{stats}"
            "不能据此认为存在充分的空间印证。")
    else:
        text = (
            f"TruFor 候选 {tcid} 与 PIM 候选 {pcid} 的实际响应掩码没有交集"
            f"（disjoint，mask IoU=0），空间分离；不能写成同区印证，应分别评价"
            "各自独立证据价值。")
    if include_bbox:
        bpd = ((rel.get("bbox_response_stats") or {}).get("pim_in_trufor_bbox")
               or {})
        btd = ((rel.get("bbox_response_stats") or {}).get("trufor_in_pim_bbox")
               or {})
        if bpd or btd:
            text += (
                f" 口径对照：bbox 统计（PIM 在 TruFor bbox 内平均响应 "
                f"{_fmt_prob(bpd.get('mean_response'))}/峰值 "
                f"{_fmt_prob(bpd.get('peak_response'))}/高响应占比 "
                f"{_fmt_pct(bpd.get('high_response_fraction'))}；TruFor 在 PIM "
                f"bbox 内平均响应 {_fmt_prob(btd.get('mean_response'))}/可靠性均值 "
                f"{_fmt_prob(btd.get('reliability_mean'))}）与实际掩码统计分别计算，"
                "bbox 内统计不能推断实际掩码包含关系。")
    return text


def _aggregate_relation_group(rels: List[Dict[str, Any]],
                              current_candidate_id: str) -> str:
    self_side = None
    for rel in rels:
        if str(rel.get("trufor_candidate_id")) == str(current_candidate_id):
            self_side = "trufor"
            break
        if str(rel.get("pim_candidate_id")) == str(current_candidate_id):
            self_side = "pim"
            break
    if self_side is None:
        return " ".join(relation_delivery_text(r, include_bbox=False)
                        for r in rels)
    for rel in rels:
        if self_side == "trufor" and str(
                rel.get("trufor_candidate_id")) != str(current_candidate_id):
            return " ".join(relation_delivery_text(r, include_bbox=False)
                            for r in rels)
        if self_side == "pim" and str(
                rel.get("pim_candidate_id")) != str(current_candidate_id):
            return " ".join(relation_delivery_text(r, include_bbox=False)
                            for r in rels)
    first = rels[0]
    peer_side = "trufor" if self_side == "pim" else "pim"
    peer_label = _expert_label(peer_side)
    self_label = _expert_label(self_side)
    peers = []
    for rel in rels:
        pcid = (rel.get("trufor_candidate_id") if peer_side == "trufor"
                else rel.get("pim_candidate_id"))
        if self_side == "pim":
            peer_cov = rel.get("trufor_covered_by_pim")
            self_in_peer = rel.get("pim_in_trufor_mask") or {}
            peer_rel = self_in_peer.get("trufor_reliability_mean")
            pm = self_in_peer.get("mean_response")
            ph = self_in_peer.get("high_response_fraction")
        else:
            peer_cov = rel.get("pim_covered_by_trufor")
            self_in_peer = rel.get("trufor_in_pim_mask") or {}
            peer_rel = self_in_peer.get("reliability_mean")
            pm = self_in_peer.get("mean_response")
            ph = self_in_peer.get("high_response_fraction")
        peers.append(
            f"{pcid}（覆盖 {_fmt_pct(peer_cov)}，对方区内平均响应 "
            f"{_fmt_prob(pm)}，高响应占比 {_fmt_pct(ph)}，同区可靠性均值 "
            f"{_fmt_prob(peer_rel)}）")
    rtype = first.get("spatial_relation")
    peer_ids = "、".join(
        str(r.get("trufor_candidate_id") if peer_side == "trufor"
            else r.get("pim_candidate_id")) for r in rels)
    if rtype == "containment":
        containment_code = first.get("containment") or (
            "pim_contains_trufor" if self_side == "pim" else "trufor_contains_pim")
        direction = ("PIM 覆盖 TruFor" if self_side == "pim"
                     else "TruFor 覆盖 PIM")
        return (
            f"{peer_label} 的 {len(rels)} 个候选异常区域"
            f"（{'、'.join(peers)}）与 {self_label} 候选 {current_candidate_id} "
            f"存在空间包含关系（{containment_code}；{direction}，mask IoU 均<0.20；"
            "未达到现有候选合并条件，merged_by_existing_rule=false，保持各自候选ID）。"
            "上述包含关系可作为局部异常的补充证据，但不能写成已合并为同一候选或对"
            "相同编辑事实的完全确认；响应范围并不完全一致，大范围异常可能对应完整"
            "被编辑对象，也可能来自背景、弥散或低特异性响应，需结合范围、原图内容"
            "和可靠性判断。")
    if rtype == "overlap":
        merged = bool(first.get("merged_by_existing_rule"))
        if merged and first.get("merged_candidate_id"):
            merge_txt = f"并按现有规则合并为同一候选 {first.get('merged_candidate_id')}"
        else:
            merge_txt = "但未合并为同一候选（merged_by_existing_rule=false，保持各自候选ID）"
        return (
            f"{peer_label} 的 {len(rels)} 个候选（{'、'.join(peers)}）与 "
            f"{self_label} 候选 {current_candidate_id} 存在实际响应掩码同区重合"
            f"（overlap，{merge_txt}）；覆盖率和区域响应为描述性事实，不自动决定标签，"
            "仍需结合原图内容和是否存在具体同区反证判断。")
    if rtype == "partial_overlap":
        return (
            f"{peer_label} 的 {len(rels)} 个候选（{'、'.join(peers)}）与 "
            f"{self_label} 候选 {current_candidate_id} 的实际响应掩码存在部分重合"
            "（partial_overlap，未达到合并或包含标准）。这只能作为部分空间支持"
            "线索，需结合响应强度、可靠性和原图内容判断关联程度，不能写成完全同区证实。")
    if rtype == "weak_overlap":
        return (
            f"{peer_label} 的 {len(rels)} 个候选（{peer_ids}）与 {self_label} "
            f"候选 {current_candidate_id} 的实际响应掩码仅有轻微交集（weak_overlap），"
            "双向覆盖率均低于20%，不能据此认为存在充分的空间印证。")
    if rtype == "disjoint":
        return (
            f"{self_label} 候选 {current_candidate_id} 与 {peer_label} 候选 "
            f"{peer_ids} 的实际响应掩码无交集（disjoint，空间分离）；不能写成同区印证，"
            "应分别评价各自独立证据价值。")
    return " ".join(relation_delivery_text(r, include_bbox=False) for r in rels)


SPATIAL_EVIDENCE_LEGEND = (
    "actual_response_mask（实际响应掩码）：containment=一方实际掩码大部分或"
    "全部位于另一方内部；overlap=实际掩码交叠达到现有IoU标准；"
    "partial_overlap=存在部分实际掩码交集；weak_overlap=存在少量实际掩码交集；"
    "disjoint=实际掩码无交集。合并状态按现有IoU规则判定；未合并不代表无交集；"
    "存在交集也不直接等于确认同一编辑事实。pim_region_check 中 region_basis=bbox "
    "的响应统计为矩形框"
    "内统计，与实际掩码统计分开，不能由 bbox 统计推断实际掩码包含关系。")


def _compact_num(value: Any, digits: int = 3) -> str:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return f"{float(value):.{digits}f}"
    return "不可用"


def _compact_pct(value: Any, digits: int = 1) -> str:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return f"{float(value) * 100:.{digits}f}%"
    return "不可用"


def _compact_mask_response_phrase(rel: Dict[str, Any], tcid: str,
                                  pcid: str) -> str:
    p = rel.get("pim_in_trufor_mask") or {}
    t = rel.get("trufor_in_pim_mask") or {}
    pieces: List[str] = []
    if isinstance(p, dict) and p:
        piece = (
            f"PIM在TruFor {tcid}实际掩码内 mean/peak/high="
            f"{_compact_num(p.get('mean_response'))}/"
            f"{_compact_num(p.get('peak_response'))}/"
            f"{_compact_pct(p.get('high_response_fraction'))}")
        if isinstance(p.get("trufor_reliability_mean"), (int, float)):
            piece += f"（TruFor可靠性{_compact_num(p.get('trufor_reliability_mean'))}）"
        pieces.append(piece)
    if isinstance(t, dict) and t:
        piece = (
            f"TruFor在PIM {pcid}实际掩码内 mean/peak/high="
            f"{_compact_num(t.get('mean_response'))}/"
            f"{_compact_num(t.get('peak_response'))}/"
            f"{_compact_pct(t.get('high_response_fraction'))}")
        if isinstance(t.get("reliability_mean"), (int, float)):
            piece += f"（可靠性均值{_compact_num(t.get('reliability_mean'))}）"
        pieces.append(piece)
    return "；".join(pieces)


def _compact_relation_sentence(rel: Dict[str, Any]) -> str:
    if not isinstance(rel, dict):
        return ""
    tcid = str(rel.get("trufor_candidate_id") or "?")
    pcid = str(rel.get("pim_candidate_id") or "?")
    rtype = str(rel.get("spatial_relation") or "unknown")
    containment = rel.get("containment")
    if rtype == "containment":
        if containment == "trufor_contains_pim":
            head = f"PIM {pcid} ⊂ TruFor {tcid}"
        else:
            head = f"TruFor {tcid} ⊂ PIM {pcid}"
        code = "containment" + (f"/{containment}" if containment else "")
    elif rtype == "overlap":
        head = f"TruFor {tcid} ∩ PIM {pcid}"
        code = "overlap，达到现有IoU标准的交叠"
    elif rtype == "partial_overlap":
        head = f"TruFor {tcid} ⋂ PIM {pcid}"
        code = "partial_overlap，存在部分实际掩码交集"
    elif rtype == "weak_overlap":
        head = f"TruFor {tcid} ⋂ PIM {pcid}"
        code = "weak_overlap，存在少量实际掩码交集"
    else:
        return ""
    cov_t = _compact_pct(rel.get("trufor_covered_by_pim"))
    cov_p = _compact_pct(rel.get("pim_covered_by_trufor"))
    iou = _compact_num(rel.get("mask_iou"))
    if rel.get("merged_by_existing_rule"):
        merged = (f"已按现有IoU规则合并为同一候选 "
                  f"{rel.get('merged_candidate_id') or tcid}")
    else:
        merged = "两候选未合并"
    response = _compact_mask_response_phrase(rel, tcid, pcid)
    sentence = (
        f"{head}（{code}）：实际掩码IoU {iou}；"
        f"TruFor {tcid}被PIM {pcid}覆盖 {cov_t}，"
        f"PIM {pcid}被TruFor {tcid}覆盖 {cov_p}；"
        f"{response}；{merged}。")
    return sentence


def format_spatial_evidence_compact(relations: Iterable[Dict[str, Any]]
                                    ) -> Dict[str, Any]:
    """§14.176 canonical compact model-facing spatial evidence.

    The complete per-relation facts stay in the backend token/ledger/trace;
    this object is the single compact representation shown to the MLLM.
    Non-disjoint relations keep their required IDs/codes/coverage/response/
    merge facts; disjoint pairs are grouped by candidate IDs.
    """
    rels = [rel for rel in (relations or []) if isinstance(rel, dict)]
    if not rels:
        return {}
    priority = {"containment": 0, "overlap": 1, "partial_overlap": 2,
                "weak_overlap": 3}
    meaningful = [rel for rel in rels
                  if str(rel.get("spatial_relation")) in priority]
    meaningful.sort(key=lambda rel: (
        priority.get(str(rel.get("spatial_relation")), 9),
        str(rel.get("trufor_candidate_id")),
        str(rel.get("pim_candidate_id"))))
    lines = [_compact_relation_sentence(rel) for rel in meaningful]
    lines = [line for line in lines if line]
    disjoint = [rel for rel in rels
                if str(rel.get("spatial_relation")) == "disjoint"]
    disjoint_text = ""
    if disjoint:
        groups: Dict[str, List[str]] = {}
        order: List[str] = []
        for rel in disjoint:
            pcid = str(rel.get("pim_candidate_id") or "?")
            tcid = str(rel.get("trufor_candidate_id") or "?")
            if pcid not in groups:
                groups[pcid] = []
                order.append(pcid)
            if tcid not in groups[pcid]:
                groups[pcid].append(tcid)
        grouped = "；".join(
            f"TruFor {'/'.join(groups[pcid])} – PIM {pcid}"
            for pcid in order)
        disjoint_text = f"实际掩码无交集（disjoint）：{grouped}。"
    out: Dict[str, Any] = {
        "basis": "actual_response_mask",
        "legend": SPATIAL_EVIDENCE_LEGEND,
        "relations": lines,
    }
    if disjoint_text:
        out["disjoint"] = disjoint_text
    return out


def format_spatial_relations_for_model(relations: Iterable[Dict[str, Any]],
                                       *,
                                       current_candidate_id: Optional[str] = None,
                                       include_bbox: bool = False
                                       ) -> str:
    """Aggregate delivery text, avoiding repeated paragraphs for many-to-one.

    Relations are grouped by current candidate, peer expert, relation type and
    merge status; each group is summarized compactly with every candidate ID
    and its coverage/response values kept.
    """
    rels = [r for r in (relations or []) if isinstance(r, dict)]
    if not rels:
        return ""
    if current_candidate_id:
        cur = [r for r in rels
               if str(r.get("trufor_candidate_id")) == str(current_candidate_id)
               or str(r.get("pim_candidate_id")) == str(current_candidate_id)]
        if cur:
            rels = cur
    if len(rels) == 1:
        return relation_delivery_text(rels[0], include_bbox=include_bbox)
    if not current_candidate_id:
        return " ".join(relation_delivery_text(r, include_bbox=False)
                        for r in rels)
    groups: List[List[dict]] = []
    group_index: Dict[tuple, int] = {}
    for rel in rels:
        key = (str(rel.get("spatial_relation")),
               str(rel.get("containment")),
               bool(rel.get("merged_by_existing_rule")))
        if key not in group_index:
            group_index[key] = len(groups)
            groups.append([])
        groups[group_index[key]].append(rel)
    text = " ".join(
        _aggregate_relation_group(group, str(current_candidate_id))
        for group in groups)
    if include_bbox:
        text += (" bbox 内响应统计与实际候选掩码内统计分别计算，"
                 "不能由 bbox 统计推断实际掩码包含关系。")
    return text
