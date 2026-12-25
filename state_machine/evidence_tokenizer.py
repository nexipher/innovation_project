"""
Evidence Tokenizer — converts raw expert output into structured
Evidence Token JSON ready for injection into the MLLM conversation.

Per the specification (§4.1-4.2):
  - Maps scalar strength to semantic "soft description" text.
  - Assembles the full Evidence Token Schema dict.
  - Determines support label (Real / AI-generated / Uncertain).

G1 additions (plan.md §4.8):
  - Explicit coordinate spaces: `region_pixels` + `region_normalized_1000`
    + `coordinate_space`, so pixel coordinates can never be re-read as
    normalized coordinates (and vice versa);
  - Stable `evidence_id` for deduplication and evidence-bound reporting;
  - `region_semantics` labels bboxes as diagnostic evidence regions.
"""

import copy
import hashlib
import json
import os
from typing import List, Optional

from state_machine.candidate_policy import candidate_strength_assessment
from state_machine.spatial_relations import format_spatial_evidence_compact
from config import (
    NORMALIZATION_SCALE,
    REGION_SEMANTICS_DIAGNOSTIC,
    STRENGTH_THRESHOLD_LOW,
    STRENGTH_THRESHOLD_HIGH,
    STRENGTH_TEXT_MAP,
    STRENGTH_SUPPORT_MAP,
)


def trufor_score_band(value):
    """Chinese reading aid for TruFor's image-level anomaly score."""
    if not isinstance(value, (int, float)):
        return None
    value = float(value)
    if value < 0.2:
        return "图级异常信号很弱"
    if value < 0.4:
        return "图级异常信号偏弱"
    if value < 0.6:
        return "接近图级判别阈值"
    if value < 0.8:
        return "图级异常信号明显"
    return "图级异常信号很强"


def trufor_score_band_meaning(value):
    """Directional reading of TruFor image-level score band for A1 fast (§14.197).

    Same boundaries and short label as trufor_score_band(); only states what
    the band means for local-tampering suspicion. Deep B0 keeps its original
    token text, so this helper is used only on the fast path.
    """
    band = trufor_score_band(value)
    if band is None:
        return None
    return {
        "图级异常信号很弱": "图级篡改信号很弱，明显减弱存在局部编辑的嫌疑，但不排除小范围或隐蔽编辑。",
        "图级异常信号偏弱": "图级篡改信号偏弱，需要结合具体候选判断。",
        "接近图级判别阈值": "图级证据处于中间区间，单凭该分数难以确定是否存在篡改。",
        "图级异常信号明显": "图级篡改嫌疑有所增强，应结合区域响应、可靠性和实际图像内容判断。",
        "图级异常信号很强": "图级篡改信号很强，应优先检查并认真采纳与之相符的局部证据；肉眼未发现明显异常不能单独否定这一信号。",
    }.get(band)


def local_response_band(value):
    """Chinese reading aid for an own local candidate's mean response."""
    if not isinstance(value, (int, float)):
        return None
    value = float(value)
    if value < 0.5:
        return "低于候选提取阈值"
    if value < 0.6:
        return "接近候选提取阈值"
    if value < 0.75:
        return "区域响应中等"
    if value < 0.9:
        return "区域响应明显"
    return "区域响应很强"


def reliability_band(value):
    """Chinese reading aid for TruFor's mean same-region reliability."""
    if not isinstance(value, (int, float)):
        return None
    value = float(value)
    if value < 0.2:
        return "很低"
    if value < 0.4:
        return "偏低"
    if value < 0.6:
        return "中等"
    if value < 0.8:
        return "较高"
    return "高"


def position_hint(bbox):
    """Coarse image position from a normalized-1000 bbox, for PIM text."""
    if not isinstance(bbox, list) or len(bbox) != 4:
        return None
    y0, x0, y1, x1 = (float(v) for v in bbox)
    cy = (y0 + y1) / 2
    cx = (x0 + x1) / 2
    vertical = "上" if cy < 1000 / 3 else "下" if cy > 2000 / 3 else "中"
    horizontal = "左" if cx < 1000 / 3 else "右" if cx > 2000 / 3 else "中"
    if vertical == "中" and horizontal == "中":
        return "中部"
    if vertical == "中":
        return f"{horizontal}侧"
    if horizontal == "中":
        return f"{vertical}方"
    return f"{horizontal}{vertical}"


_CANDIDATE_FIELDS = (
    "candidate_id", "bbox_normalized_1000", "sources", "rank_score",
    "mean_response", "area_fraction", "high_response_pixels", "reliability",
    "reliability_source", "aligned_evidence", "merged_from", "merge_iou",
    "per_source", "overlap",
)


def _compact_pim_region_check_for_model(check: dict,
                                        has_spatial: bool) -> dict:
    """§14.176 compact MLLM view of PIM region stats (bbox basis only).

    The full pim_region_check remains on the backend token/trace/ledger.
    Duplicate actual-mask fields and repeated spatial relation arrays are
    removed here; actual-mask facts live once in top-level spatial_evidence.
    """
    if not isinstance(check, dict):
        return {}
    out = {"schema": check.get("schema", "pim_region_check/1"),
           "region_basis": "bbox",
           "mask_relation_available": bool(has_spatial)}

    def _compact_region(item: dict) -> dict:
        return {
            "candidate_id": item.get("candidate_id"),
            "bbox": item.get("bbox"),
            "source": item.get("source"),
            "region_basis": "bbox",
            "mean_response": item.get("mean_response"),
            "peak_response": item.get("peak_response"),
            "high_response_fraction": item.get("high_response_fraction"),
            "high_response_pixels": item.get("high_response_pixels"),
            "same_region_support": bool(item.get("same_region_support")),
        }

    req = check.get("requested_region")
    out["requested_region"] = (
        _compact_region(req) if isinstance(req, dict) else None)
    out["prior_candidate_regions"] = [
        _compact_region(item) for item in
        (check.get("prior_candidate_regions") or [])
        if isinstance(item, dict)]
    out["independent_candidates"] = list(
        check.get("independent_candidates") or [])
    out["independent_candidate_details"] = [
        {
            "candidate_id": item.get("candidate_id"),
            "bbox": item.get("bbox"),
            "mean_response": item.get("mean_response"),
            "response_band": item.get("response_band"),
            "sources": list(item.get("sources") or []),
        }
        for item in (check.get("independent_candidate_details") or [])
        if isinstance(item, dict)]
    out["actual_high_response"] = copy.deepcopy(
        check.get("actual_high_response"))
    note = (
        "PIM 无图级分数/无独立可靠性图；requested_region/prior_candidate_regions "
        "中 region_basis=bbox 的 mean/peak/high 是 bbox 内统计，与实际掩码统计分开，"
        "不能由 bbox 统计推断实际掩码包含关系。same_region_support 保留 legacy "
        "合并语义：false 只表示未按现有规则合并为同一候选，不等于另一位专家未响应"
        "或两者无空间关联。independent_candidates 为 legacy 候选列表。")
    if has_spatial:
        note += "实际响应掩码关系见本证据 spatial_evidence（关系/数值只在此处展开）。"
    else:
        note += "本证据没有跨专家实际掩码关系记录，仅有 bbox 统计时不推断实际掩码包含关系。"
    out["note"] = note
    return out


def local_candidate_pack(candidate: dict, current_expert: str) -> dict:
    """Model-visible local candidate with own/other and band annotations.

    Raw values are retained.  Response and reliability are separate bands;
    they are never multiplied into one score.  ``current_expert`` is the call
    ID of the expert whose evidence token is being delivered.
    """
    pack = {key: candidate.get(key) for key in _CANDIDATE_FIELDS
            if candidate.get(key) is not None}
    sources = list(candidate.get("sources") or [])
    pack["own_evidence"] = current_expert in sources
    pack["other_expert_only"] = bool(sources) and current_expert not in sources

    per_source = {}
    response_bands = {}
    reliability_bands = {}
    strength = candidate_strength_assessment(candidate)
    strength_by_source = strength.get("per_source") or {}
    raw_per_source = candidate.get("per_source") or {}
    if isinstance(raw_per_source, dict):
        for expert, data in raw_per_source.items():
            if not isinstance(data, dict):
                continue
            item = dict(data)
            mean = item.get("mean_response")
            band = local_response_band(mean)
            if band is not None:
                item["mean_response_band"] = band
                item["response_band"] = band
                response_bands[expert] = band
            if expert == "trufor":
                rb = reliability_band(item.get("reliability"))
                if rb is not None:
                    item["reliability_band"] = rb
                    reliability_bands[expert] = rb
            if expert == "pim":
                area = item.get("area_fraction")
                if isinstance(area, (int, float)):
                    item["area_percent"] = round(float(area) * 100, 2)
                pos = position_hint(item.get("bbox_normalized_1000"))
                if pos:
                    item["position_hint"] = pos
            item["source"] = expert
            assessment = strength_by_source.get(expert) or {}
            item["strong_candidate"] = bool(assessment.get("strong_candidate"))
            item["strength_basis"] = assessment.get("strength_basis")
            per_source[expert] = item
    if per_source:
        pack["per_source"] = per_source
    if response_bands:
        pack["response_bands"] = response_bands
    if reliability_bands:
        pack["reliability_bands"] = reliability_bands

    top_band = local_response_band(candidate.get("mean_response"))
    if top_band is not None:
        pack["mean_response_band"] = top_band
        pack["response_band"] = top_band
    if "trufor" in sources:
        top_rb = reliability_band(candidate.get("reliability"))
        if top_rb is not None:
            pack["reliability_band"] = top_rb
    pack["source"] = "+".join(sources) if sources else None
    pack["strong_candidate"] = bool(strength.get("strong_candidate"))
    pack["strength_basis"] = strength.get("strength_basis")
    area = candidate.get("area_fraction")
    if isinstance(area, (int, float)):
        pack["area_percent"] = round(float(area) * 100, 2)
    if "pim" in sources:
        pos = position_hint(candidate.get("bbox_normalized_1000"))
        if pos:
            pack["position_hint"] = pos
    overlap = candidate.get("overlap") or {}
    if isinstance(overlap, dict):
        if isinstance(overlap.get("mask_iou"), (int, float)):
            pack["cross_expert_overlap_iou"] = round(
                float(overlap["mask_iou"]), 4)
        if overlap.get("bbox_normalized_1000"):
            pack["cross_expert_overlap_bbox"] = list(
                overlap["bbox_normalized_1000"])
    return pack


class EvidenceTokenizer:
    """Stateless converter: ExpertResult → Evidence Token dict."""

    @classmethod
    def evidence_id(
        cls,
        source: str,
        region_pixels: List[int],
        strength: float,
        evidence_name: str,
        measurement_scope: str = "region",
    ) -> str:
        """
        Deterministic evidence identifier.

        G3-a: a global measurement is the same measurement whatever bbox the
        model attached to it.  Keying the id on the bbox therefore let one
        whole-image measurement enter the posterior twice under two ids — and
        the halting policy weights every token, so that is a double count.
        For `measurement_scope="global"` the diagnostic region is left out of
        the key, which makes a repeat call dedup exactly like any other
        identical result; the region-scoped key is unchanged.

        Same key → same id, which makes duplicate suppression idempotent
        across runs.
        """
        parts = [str(source)]
        if measurement_scope != "global":
            parts.append(",".join(str(int(v)) for v in region_pixels))
        parts += [f"{round(float(strength), 4):.4f}", str(evidence_name)]
        digest = hashlib.sha1("|".join(parts).encode("utf-8")).hexdigest()[:10]
        return f"E-{digest}"

    @classmethod
    def tokenize(
        cls,
        expert_result,  # ExpertResult
        bbox: List[int],
        image_shape: tuple,
        region_normalized: Optional[List[int]] = None,
        reliability: Optional[float] = None,
        calibrated_likelihood: Optional[dict] = None,
        condition_metadata: Optional[dict] = None,
        visual_artifacts: Optional[List[str]] = None,
        semantics_aligned: Optional[bool] = None,
        applicability: Optional[str] = None,
        applicability_conditions: Optional[str] = None,
        measurement_scope: Optional[str] = None,
        region_area_ratio: Optional[float] = None,
        calibration: Optional[dict] = None,
    ) -> dict:
        """
        Build a complete Evidence Token / Evidence Bundle dict.

        Args:
            expert_result: ExpertResult dataclass from an expert's analyze().
            bbox: Absolute pixel bbox [ymin, xmin, ymax, xmax] that was analysed.
            image_shape: (height, width) of the full image.
            region_normalized: The model's requested bbox in [0, 1000] space,
                recorded for audit; None when the call did not originate from
                a normalized-space request.
            reliability: Empirical reliability (0-1) for the current condition,
                from the G2 calibration table (None when unavailable).
            calibrated_likelihood: Empirical {"Real": p, "Fake": q} for the
                measured raw metric (G2).
            condition_metadata: Format / resolution / quality condition the
                reliability was conditioned on.
            visual_artifacts: Project-relative paths of rendered artifacts.
            semantics_aligned: Whether high raw metric empirically means Fake
                (G2 calibration). False = the expert's support labels are
                inverted for this task.
            applicability: Calibration label, e.g.
                "inverted:high-metric-means-real".
            applicability_conditions: Human-readable usage conditions for this
                measurement (when it may be trusted).
            measurement_scope: "global" when the metric was measured on the
                whole image, "region" when it came from a crop.  The reliability
                table is calibrated on full images, so only global measurements
                may be read against it (G3-a).
            region_area_ratio: Diagnostic region area as a fraction of the
                image, recorded so a future crop-scale calibration can be
                conditioned on it (G3-a2).
            calibration: Provenance of the mapping that produced the numbers
                above — which group it was fitted on, on which data, with which
                weights (G7).  "The probability came from somewhere" is part of
                the evidence, not a footnote to it.

        Returns:
            Evidence Token dict matching the project schema (G2 bundle fields
            are included only when available, keeping legacy tokens lean).
        """
        region_str = f"patch_coordinates_{bbox}"
        region_pixels = [int(v) for v in bbox]

        result_metadata = getattr(expert_result, "metadata", {}) or {}
        score_available = result_metadata.get("score_available", True) is not False
        token = {
            "evidence_id": cls.evidence_id(
                expert_result.source, region_pixels,
                expert_result.strength, expert_result.evidence_name,
                measurement_scope=measurement_scope or "region",
            ),
            "evidence_name": expert_result.evidence_name,
            "region": region_str,
            "region_pixels": region_pixels,
            # The full image's (height, width).  The diagnostic bbox above is
            # not the image size when the model proposed a region; map/conf
            # artifacts are aligned to this shape, so it travels with them.
            "image_shape": [int(image_shape[0]), int(image_shape[1])],
            "region_normalized_1000": (
                [int(v) for v in region_normalized]
                if region_normalized is not None else None
            ),
            "coordinate_space": "pixels",
            "region_semantics": REGION_SEMANTICS_DIAGNOSTIC,
            "measurement_scope": measurement_scope or "region",
            "phenomenon": expert_result.phenomenon,
            "reasoning": expert_result.reasoning,
            "strength": round(expert_result.strength, 4),
            "raw_metric": (round(float(getattr(expert_result, "raw_metric", 0.0) or 0.0), 6)
                          if score_available else None),
            "source": expert_result.source,
            "support": expert_result.support,
            "interpretation_text": expert_result.interpretation_text,
        }

        if not score_available:
            # A map-only local expert has no numeric score to cite.  Keep the
            # missing score explicit instead of letting it become 0.0.
            token["score_available"] = False
        counter_explanation = getattr(expert_result, "counter_explanation", "")
        if counter_explanation:
            token["counter_explanation"] = counter_explanation
        if reliability is not None:
            token["reliability"] = round(float(reliability), 3)
        if calibrated_likelihood:
            token["calibrated_likelihood"] = {
                key: round(float(value), 3) for key, value in calibrated_likelihood.items()
            }
        if condition_metadata or region_area_ratio is not None:
            token["condition_metadata"] = dict(condition_metadata or {})
            if region_area_ratio is not None:
                # Recorded so a future crop-scale calibration (G3-a2) can be
                # conditioned on how much of the image the region covers.
                token["condition_metadata"]["region_area_ratio"] = round(
                    float(region_area_ratio), 6
                )
        if visual_artifacts:
            token["visual_artifacts"] = list(visual_artifacts)
        # G2-c semantic transmission: direction truth and usage conditions must
        # travel with the measurement, not only the number.
        if semantics_aligned is not None:
            token["semantics_aligned"] = bool(semantics_aligned)
        if applicability:
            token["applicability"] = applicability
        if applicability_conditions:
            token["applicability_conditions"] = applicability_conditions
        if calibration:
            token["calibration"] = dict(calibration)
        # The threshold is part of what the model was shown; carry it so the
        # ledger does not read "below the diagnostic threshold 0.5" as a
        # fabricated measurement (the registry fallback only covers registered
        # experts; TruFor is deliberately not in that registry).
        metadata = getattr(expert_result, "metadata", {}) or {}
        threshold = metadata.get("threshold")
        if isinstance(threshold, (int, float)):
            token["threshold"] = float(threshold)
        # Full-token audit fields.  The peak is used by review flags (does the
        # predicted box contain the response the report describes?); it is not
        # put in the model-visible pack, where it would invite copying.
        map_stats_keys = (
            "anomaly_peak", "anomaly_peak_normalized_1000",
            "high_response_fraction", "confidence_mean",
            "low_confidence_fraction",
        )
        stats_block = metadata.get("stats") or {}
        map_stats = {
            key: metadata[key] if key in metadata else stats_block[key]
            for key in map_stats_keys
            if key in metadata or key in stats_block
        }
        if map_stats:
            token["map_stats"] = map_stats
        for key in ("map_size", "confidence_map_size"):
            if metadata.get(key):
                token[key] = list(metadata[key])
        # PIM's actual high-response region is a localisation fact, not a score.
        # Keep it in the full token for review and for the model-visible
        # summary; it is never turned into a numeric score.
        for key in ("high_response_bbox_xyxy", "high_response_bbox_1000",
                    "high_response_source"):
            if metadata.get(key) is not None:
                token[key] = metadata[key]

        return token

    @classmethod
    def strength_to_text(cls, strength: float) -> str:
        """
        Map a normalised strength value to its semantic description.

        0.0 ≤ s < 0.3 → normal hardware camera capture
        0.3 ≤ s < 0.7 → mild distortions
        0.7 ≤ s ≤ 1.0 → severe anomaly matching AI fingerprints
        """
        if strength < STRENGTH_THRESHOLD_LOW:
            return STRENGTH_TEXT_MAP["low"]
        elif strength < STRENGTH_THRESHOLD_HIGH:
            return STRENGTH_TEXT_MAP["medium"]
        else:
            return STRENGTH_TEXT_MAP["high"]

    @classmethod
    def strength_to_support(cls, strength: float) -> str:
        """Map strength → support label."""
        if strength < STRENGTH_THRESHOLD_LOW:
            return STRENGTH_SUPPORT_MAP["low"]
        elif strength < STRENGTH_THRESHOLD_HIGH:
            return STRENGTH_SUPPORT_MAP["medium"]
        else:
            return STRENGTH_SUPPORT_MAP["high"]

    # 模型可见字段：固定集合，测试锁定。多一个字段就是多一层要解释的数值。
    MODEL_VISIBLE_KEYS = ("evidence_id", "expert", "capability", "measurement",
                          "status", "scope", "score", "reading", "visual_artifacts",
                          "artifact_meaning", "map_coordinates", "artifact_layout")

    _ARTIFACT_ROLES = {
        "model_original_crop": "original_crop",
        "model_anomaly_map": "anomaly_map",
        "model_confidence_map": "reliability_map",
        "model_pim_anomaly_map": "anomaly_map",
        "model_region": "region",
        "anomaly": "anomaly_map",
        "confidence": "reliability_map",
        "original_crop": "original_crop",
        "anomaly_map": "anomaly_map",
        "confidence_map": "reliability_map",
        "pim_anomaly_map": "anomaly_map",
        "region": "region",
    }

    @classmethod
    def visible_artifact_path(cls, path: str, evidence_id: Optional[str]) -> str:
        """Return a stable, anonymous logical path for one artifact.

        The model must not see sample names, dataset names, edited/original
        markers, generator names, or session timestamps.  Evidence id is the
        only per-item component; the role comes from a fixed allow-list, so an
        unknown basename cannot leak through.
        """
        safe_id = "".join(
            ch for ch in str(evidence_id or "") if ch.isalnum() or ch in "-_"
        ) or "unknown"
        stem = os.path.splitext(os.path.basename(str(path)))[0]
        suffix = "_" + str(evidence_id or "")
        if evidence_id and stem.endswith(suffix):
            stem = stem[:-len(suffix)]
        if stem.startswith("model_"):
            stem = stem[len("model_"):]
        role = cls._ARTIFACT_ROLES.get(stem, "artifact")
        return f"evidence/{safe_id}/{role}.png"

    @classmethod
    def visible_artifact_names(cls, artifacts: Optional[List[str]],
                               evidence_id: Optional[str] = None) -> List[str]:
        """Stable, anonymous logical labels for the model.

        The rendered PNGs are delivered as actual images; the model only sees
        a deterministic evidence/role path.  Internal tokens keep full paths.
        Duplicate roles get an order suffix so the delivered image order is
        unambiguous.
        """
        result = []
        counts = {}
        for path in (artifacts or []):
            if not str(path).strip():
                continue
            logical = cls.visible_artifact_path(str(path), evidence_id)
            prefix, filename = logical.rsplit("/", 1)
            stem = filename[:-4] if filename.endswith(".png") else filename
            count = counts.get((prefix, stem), 0) + 1
            counts[(prefix, stem)] = count
            if count > 1:
                filename = f"{stem}_{count}.png"
            result.append(f"{prefix}/{filename}")
        return result

    @classmethod
    def _visible_artifacts_with_map(cls, token: dict,
                                    artifacts: List[str]) -> List[str]:
        """Anonymous model paths + internal actual-to-visible display map.

        Shared by fast and deep: path text is delivery metadata, not a policy
        switch.  Existing mappings (e.g. the original-crop panel saved by the
        controller) are preserved and new entries are appended in order.
        """
        visible_paths = cls.visible_artifact_names(
            artifacts, token.get("evidence_id"))
        display_map = {
            item["actual"]: item for item in
            (token.get("artifact_display_map") or [])
            if isinstance(item, dict) and "actual" in item
        }
        for actual, shown in zip(artifacts, visible_paths):
            display_map[str(actual)] = {
                "actual": str(actual), "visible": shown}
        token["artifact_display_map"] = list(display_map.values())
        return visible_paths

    @classmethod
    def model_visible(cls, token: dict, request_mode: str = "deep") -> dict:
        """
        The slim pack: what the model is shown, versus what the trace keeps.

        Proposal §5's split, and the reason for it is in this project's history:
        one token used to carry `strength`, `raw_metric`, `support`, a calibrated
        likelihood, an applicability label and a direction — five numbers that
        could disagree, and did (G2-e measured frequency_v2 contradicting itself
        in 15 of 64 samples, and the model followed whichever field it trusted).

        So the model gets **one** score, with what the score-semantics registry
        says about it: its scale, its direction, the threshold that was recorded,
        and the conditions under which it may be read (NPR is strong only under
        this val's PNG encoding; UnivFD never sees the image edges).  Everything
        else stays in the token for the ledger, the converter and the reviewer.

        `status` is here because "no measurement" and "a measurement that came
        out neutral" are different facts, and a missing field must not read as
        the second one.
        """
        from utils.score_semantics import (
            SemanticsError, direction_for_value, entry, raw_score_band,
        )

        source = token.get("source") or ""
        # Model-facing identity is the stable call ID and capability.  The
        # actual expert stays in `source` on the full token; old traces that
        # predate `call_id` resolve through the same registry.
        from experts.capabilities import load_registry

        registry = load_registry()
        binding = (registry.binding(token.get("call_id") or "")
                   or registry.binding_for_source(source))
        call_id = token.get("call_id") or (binding.call_id if binding else source)
        capability_key = token.get("capability") or (
            binding.capability if binding else None)
        if token.get("status") == "failed":
            # 失败的测量**没有分数，也没有尺度与方向**。留一个 value=None 的分数槽
            # （还带着 range/direction/threshold），模型会把它读成"一次中性的测量"，
            # 正是提案禁止的那件事——这里不给它这个槽。
            failed = {
                "evidence_id": token.get("evidence_id"),
                "expert": call_id,
                **({"capability": capability_key} if capability_key else {}),
                "measurement": token.get("evidence_name"),
                "status": "failed",
                "reading": ("本次测量执行失败，**没有任何数值**。"
                            "这不是中性结果，也不是证据——请改用别的工具或直接给出结论。"),
            }
            reason = token.get("reason")
            if reason:
                failed["reason"] = str(reason)
            return failed
        if capability_key == "local_manipulation":
            # A LOCAL manipulation/localisation tool.  Its score and maps must
            # not be converted into a whole-image AI-generation direction: the
            # joint verdict keeps the two questions apart.  This branch is
            # selected by capability, so a replacement local expert gets the
            # same contract without editing the tokenizer.
            raw = token.get("raw_metric")
            threshold = token.get("threshold")
            if not isinstance(threshold, (int, float)):
                threshold = 0.5
            if isinstance(raw, (int, float)):
                if float(raw) >= threshold:
                    value_direction = (
                        "above the tool's diagnostic threshold — a local "
                        "manipulation candidate; NOT proof and NOT a whole-image "
                        "AI-generation judgment")
                else:
                    value_direction = (
                        "below the tool's diagnostic threshold — no strong local "
                        "response; NOT proof that the image is untampered and NOT a "
                        "whole-image AI-generation judgment")
            elif token.get("score_available") is False:
                value_direction = (
                    "no image-level score — this tool returns a local anomaly "
                    "map and high-response region only; the map is a candidate, "
                    "not proof, and NOT a whole-image AI-generation judgment")
            else:
                value_direction = (
                    "no numeric score — the local question is unmeasured; NOT a "
                    "whole-image AI-generation judgment")
            fast_mode = request_mode == "fast"
            image_band = (
                trufor_score_band(raw)
                if request_mode == "deep" and call_id == "trufor" else None)
            phenomenon = (token.get("phenomenon") or "").strip()
            if fast_mode:
                image_band = (
                    trufor_score_band(raw) if call_id == "trufor" else None)
                image_band_meaning = (
                    trufor_score_band_meaning(raw)
                    if call_id == "trufor" else None)
                if call_id == "trufor":
                    phenomenon = phenomenon.replace(
                        "局部篡改检测分数", "TruFor 图级异常分数", 1)
                image_band_text = ""
                if image_band is not None:
                    image_band_text = (
                        f" 该图级分数的五档方向（{image_band}）："
                        f"{image_band_meaning}该分数不定位编辑区域，不等同于整图 "
                        "AI 生成概率，也不能单独证明某个候选被编辑；它与同一专家的"
                        "区域响应、可靠性职责不同，不得重复计作独立专家确认。")
                pim_reading = (
                    " PIM returns a local anomaly heatmap and high-response "
                    "region ONLY; it has NO image-level score, NO confidence map "
                    "and NO reliability score. The threshold field is not an "
                    "image-level score threshold. A high own-region response is "
                    "local-anomaly evidence and can support local Tampered with "
                    "its location, spatial distribution and original content; "
                    "a high response is NOT proof and is NOT equivalent to high "
                    "reliability. Do not invent PIM reliability or an image-level "
                    "score. Check its actual high-response location against the "
                    "original content and same-region TruFor evidence; a missing "
                    "same-region PIM response does not by itself negate TruFor.")
                trufor_reading = (
                    " TruFor image score, region mean_response and same-region "
                    "reliability have three separate roles: image score judges "
                    "local-tampering suspicion (does not localize; not a "
                    "whole-image AI-generation probability; not a second-expert "
                    "vote); region mean_response mainly says where the anomaly "
                    "is and how strong the local signal is; same-region "
                    "reliability estimates the quality of that region's "
                    "prediction, NOT the probability of tampering. High "
                    "response with medium/low reliability remains useful evidence "
                    "and must be combined with content/location/other evidence, "
                    "not rejected solely because reliability is below 0.60. Response "
                    "and reliability are never multiplied into one score. A "
                    "strong same-region anomaly with high reliability can "
                    "independently support local Tampered; a non-strong candidate "
                    "is not a prohibition. A bright map is a local candidate, "
                    "not proof, and a specific natural-structure explanation "
                    "must match the actual region. This is not a whole-image "
                    "AI-generation score; use a whole-image origin tool for "
                    "that question.")
            else:
                image_band_text = (
                    f" 图级异常分数 {float(raw):.4f}（{image_band}）。"
                    if image_band is not None else "")
                pim_reading = (
                    " This local capability returns a local anomaly heatmap "
                    "and high-response region ONLY; it has NO image-level "
                    "score and NO confidence map. A strong own-region response "
                    "is important local-anomaly evidence and can independently "
                    "support local editing when the response region, its "
                    "spatial distribution, and the visible original evidence "
                    "make the doubt sufficient; a high response is NOT proof "
                    "and is NOT equivalent to high reliability. Check it "
                    "against the original content and any same-region TruFor "
                    "evidence. This is not a whole-image AI-generation score; "
                    "use a whole-image origin tool for that question.")
                trufor_reading = (
                    " This local capability returns a LOCAL manipulation score"
                    " plus, when the tool supports it, anomaly/confidence maps "
                    "aligned to the original image. A strong same-region "
                    "anomaly with high same-region reliability can independently "
                    "support local editing; medium/low reliability responses "
                    "must be judged together with the original content, "
                    "response location, and other evidence. A bright map is a "
                    "local candidate, not proof; the confidence map says where "
                    "the map is reliable. This is not a whole-image "
                    "AI-generation score; use a whole-image origin tool for "
                    "that question.")
            visible = {
                "evidence_id": token.get("evidence_id"),
                "expert": call_id,
                "capability": capability_key,
                "measurement": token.get("evidence_name"),
                "status": token.get("status", "measured"),
                "scope": token.get("measurement_scope"),
                "score": {
                    "name": token.get("evidence_name"),
                    "value": raw,
                    "range": [0.0, 1.0],
                    "direction": "higher_is_local_manipulation",
                    "direction_for_this_value": value_direction,
                    "is_calibrated_probability": False,
                    "threshold": threshold,
                    "threshold_chosen_on": (
                        "the local tool's fixed diagnostic threshold, not fitted "
                        "as a probability"),
                    "raw_band": raw_score_band(raw),
                    **({"band_note": image_band} if image_band else {}),
                    **({"score_available": False}
                       if token.get("score_available") is False else {}),
                },
                "reading": (
                    phenomenon + image_band_text
                    + (pim_reading if token.get("score_available") is False
                       else trufor_reading)
                ).strip(),
            }
            visible["map_coordinates"] = {
                "space": "original_image",
                "bbox_format": "[ymin, xmin, ymax, xmax]",
                # Pixel sizes are deliberately NOT in the model-visible pack.
                # A model that saw [width,height] copied them as a bbox
                # ([0,0,341,256]) although the field is normalized [0,1000].
                "bbox_units": "normalized_0_1000",
                "note": ("Bbox values are normalized to [0,1000]. Pixel width/"
                         "height, canvas size and content-box values are not bbox "
                         "values; never copy them into suspicious_regions."),
            }
            layout_source = (token.get("model_image_layout")
                             or token.get("artifact_layout") or {})
            if layout_source:
                # The full token keeps pixel boxes for review overlays.  The
                # model gets titles/legends and the normalized inspection
                # region only; a numeric canvas box is an invitation to copy a
                # layout value into suspicious_regions.
                visible["artifact_layout"] = {}
                for name, item in layout_source.items():
                    if not isinstance(item, dict):
                        continue
                    region = item.get("region_normalized_1000")
                    source = item.get("region_source")
                    full = (not region
                            or list(region) == [0, 0, 1000, 1000]
                            or source == "full_frame")
                    if full:
                        content_area = "full original-image frame"
                        visible_region = None
                        inspection_note = (
                            "This is a context view, not a localisation. Do "
                            "not use [0,0,1000,1000] as a suspicious_regions "
                            "bbox; if you cannot localise, leave the list empty "
                            "and say so.")
                    elif source in ("anomaly_peak", "anomaly_region"):
                        content_area = "high-response inspection crop"
                        visible_region = list(region)
                        inspection_note = (
                            "This crop was suggested by the existing anomaly "
                            "map's high-response region; it covers the map's "
                            "high-response pixels (with a small context margin) "
                            "and is a candidate, not proof and not a second "
                            "measurement. It may be used as a starting local "
                            "region, but keep it distinct from the original-"
                            "image content you describe.")
                    elif source in ("expert_high_response",
                                    "anomaly_peak_fallback"):
                        content_area = "expert-selected high-response crop"
                        visible_region = list(region)
                        inspection_note = (
                            "No model bbox was supplied; this crop was selected "
                            "from the expert's own delivered map. It is not a "
                            "model-requested region and not a predicted bbox. "
                            "A peak-context fallback with no significant high "
                            "response is marked in the region summary.")
                    elif source == "aligned_requested_and_response":
                        content_area = "aligned requested region + PIM response crop"
                        visible_region = list(region)
                        inspection_note = (
                            "This crop covers both the region you requested and "
                            "PIM's actual high-response bbox, so a response "
                            "outside your requested box remains visible. Green "
                            "rectangle = your requested region; white rectangle "
                            "= PIM high-response bbox. The panels share this "
                            "crop; a response outside the green box is not in "
                            "the region you asked about.")
                    else:
                        content_area = "requested inspection crop"
                        visible_region = list(region)
                        inspection_note = (
                            "This is the inspection crop requested by your own "
                            "call; the three panels share it.")
                    visible["artifact_layout"][name] = {
                        "title": item.get("title"),
                        "low_colour": item.get("low_colour"),
                        "high_colour": item.get("high_colour"),
                        "low_label": item.get("low_label"),
                        "high_label": item.get("high_label"),
                        "content_area": content_area,
                        "inspection_region_source": source,
                        "region_normalized_1000": visible_region,
                        **({"requested_region_normalized_1000": item.get(
                            "requested_region_normalized_1000")}
                           if item.get("requested_region_normalized_1000") is not None
                           else {}),
                        **({"pim_high_response_bbox_1000": item.get(
                            "pim_high_response_bbox_1000")}
                           if item.get("pim_high_response_bbox_1000") is not None
                           else {}),
                        **({"overlay_legend": item.get("overlay_legend")}
                           if item.get("overlay_legend") else {}),
                        "note": ("The panels show the SAME content region at the "
                                 "same content size. Titles and legends are "
                                 "outside the content. Never use a pixel size or "
                                 "layout value as a bbox. " + inspection_note),
                    }
            candidates = token.get("candidate_regions")
            spatial_relations = token.get("candidate_spatial_relations")
            has_spatial = (isinstance(spatial_relations, list)
                           and bool(spatial_relations))
            if isinstance(candidates, list):
                visible["candidate_regions"] = []
                for candidate in candidates:
                    if not isinstance(candidate, dict):
                        continue
                    if request_mode == "deep":
                        visible["candidate_regions"].append(
                            local_candidate_pack(candidate, call_id))
                    else:
                        visible["candidate_regions"].append({
                            key: candidate.get(key) for key in _CANDIDATE_FIELDS
                            if candidate.get(key) is not None
                        })
                if has_spatial:
                    # §14.176: when a compact token-level spatial_evidence
                    # block is delivered, do not repeat the same cross-expert
                    # mask relation under candidate_regions (legacy `overlap`
                    # contains the full relation array and bbox statistics).
                    for candidate in visible["candidate_regions"]:
                        for key in ("overlap", "cross_expert_overlap_iou",
                                    "cross_expert_overlap_bbox"):
                            candidate.pop(key, None)
                if request_mode == "fast":
                    note = (
                        "Numbered candidate regions are evidence references from "
                        "the same delivered local maps; they are not labels and not "
                        "a new measurement. The list is ranked by mean response x "
                        "sqrt(area fraction) and shows at most the first 3 "
                        "candidates. `bbox_normalized_1000` uses original-image "
                        "[ymin, xmin, ymax, xmax]. `sources` names the local "
                        "expert(s) whose masks produced the candidate; "
                        "`aligned_evidence` names the corresponding evidence_id and "
                        "panels, and `reliability` is the available same-region "
                        "TruFor prediction-quality value (null when PIM is the only "
                        "source; it is not a tampering probability). `per_source` "
                        "keeps each expert's own hotspot statistics: "
                        "`per_source.trufor` and `per_source.pim` each give their own "
                        "bbox, mean response, area and evidence_id; PIM reliability "
                        "is null because PIM provides no confidence map. "
                        "Each candidate's `mean_response` is region response (where "
                        "and how strong the local anomaly is); the token-level "
                        "`score.value` is the separate image-level detector score "
                        "(TruFor) or absent (PIM). Same-region reliability is "
                        "prediction quality, not tampering probability; never "
                        "multiply response by reliability. High response with "
                        "medium/low reliability remains usable evidence and cannot "
                        "be discarded solely because reliability is below 0.60; a "
                        "non-strong candidate can still support Tampered with "
                        "concrete content/spatial/other evidence, and a strong "
                        "candidate does not automatically decide the label. `overlap` "
                        "is the actual mask intersection of the two hotspots, with "
                        "its bbox, area fraction, IoU, and `trufor_reliability_mean` "
                        "computed only inside that intersection. Overlap and "
                        "reliability are descriptive: they do not add to the score "
                        "and do not remove candidates. If you accept a candidate, "
                        "cite its `candidate_id` in your reasoning and "
                        "use its bbox in `suspicious_regions` only when the original "
                        "content supports it. IDs are stable across local-expert "
                        "returns in this session; the list can be re-sorted, and a "
                        "same-region candidate keeps its ID while a new region gets "
                        "a new ID.")
                else:
                    note = (
                        "Numbered candidate regions are evidence references from "
                        "the same delivered local maps; they are not labels and not "
                        "a new measurement. The list is ranked by mean response x "
                        "sqrt(area fraction) and shows at most the first 3 "
                        "candidates. `bbox_normalized_1000` uses original-image "
                        "[ymin, xmin, ymax, xmax]. `sources` names the local "
                        "expert(s) whose masks produced the candidate; "
                        "`aligned_evidence` names the corresponding evidence_id and "
                        "panels, and `reliability` is the available same-region "
                        "TruFor confidence (null when PIM is the only source). "
                        "`per_source` keeps each expert's own hotspot statistics: "
                        "`per_source.trufor` and `per_source.pim` each give their own "
                        "bbox, mean response, area and evidence_id; PIM reliability "
                        "is null because PIM provides no confidence map. `overlap` "
                        "is the actual mask intersection of the two hotspots, with "
                        "its bbox, area fraction, IoU, and `trufor_reliability_mean` "
                        "computed only inside that intersection. Overlap and "
                        "reliability are descriptive: they do not add to the score "
                        "and do not remove candidates. If you accept a candidate, "
                        "cite its `candidate_id` in your reasoning and "
                        "use its bbox in `suspicious_regions` only when the original "
                        "content supports it. IDs are stable across local-expert "
                        "returns in this session; the list can be re-sorted, and a "
                        "same-region candidate keeps its ID while a new region gets "
                        "a new ID.")
                if has_spatial:
                    note = note.replace(
                        "`overlap` is the actual mask intersection of the two "
                        "hotspots, with its bbox, area fraction, IoU, and "
                        "`trufor_reliability_mean` computed only inside that "
                        "intersection. Overlap and reliability are descriptive: "
                        "they do not add to the score and do not remove "
                        "candidates.",
                        "Cross-expert actual-mask relations (IoU, bidirectional "
                        "coverage, containment direction, region responses and "
                        "merge status) are not repeated in `candidate_regions`; "
                        "see the token-level `spatial_evidence` field. They are "
                        "descriptive: they do not add to the score and do not "
                        "remove candidates.")
                if request_mode == "deep":
                    note += (
                        " Deep mode also marks `own_evidence` (this token's "
                        "expert owns the candidate) and `other_expert_only` "
                        "(the candidate belongs only to a previously measured "
                        "expert). Every candidate and each `per_source.<expert>` "
                        "entry carries the precomputed structured fields `source`, "
                        "`mean_response`, `response_band`, `reliability` (TruFor "
                        "only), `reliability_band` (TruFor only), `strong_candidate` "
                        "and `strength_basis`. `strong_candidate` is a fixed "
                        "evidence-strength flag, not a label: TruFor is strong iff "
                        "its own-region mean_response >= 0.75 AND same-region "
                        "reliability >= 0.60; PIM is strong iff its own-region "
                        "mean_response >= 0.90 (PIM has no reliability map; a high "
                        "response is not the same as high reliability). For a "
                        "candidate owned by both experts, read each expert's own "
                        "numbers and `strength_basis` from `per_source`; never "
                        "transfer one expert's response or reliability to the "
                        "other. A non-strong candidate does not forbid local "
                        "Tampered when other valid evidence supports it, and a "
                        "strong candidate does not by itself decide the label. "
                        "Response and reliability are never multiplied into one "
                        "score. PIM has no image-level score and no reliability "
                        "map.")
                    own = [c for c in visible["candidate_regions"]
                           if c.get("own_evidence")]
                    other = [c for c in visible["candidate_regions"]
                             if c.get("other_expert_only")]
                    display = {"pim": "PIM", "trufor": "TruFor"}.get(
                        call_id, str(call_id).upper())
                    if own:
                        status = "own_candidates"
                        status_note = (
                            f"{display} 已测；本次有 {len(own)} 个自有高响应候选。")
                    elif other:
                        status = "other_experts_only"
                        status_note = (
                            f"{display} 已测，但 {display} 未在该区域提供"
                            "佐证；现有候选来自其他专家，不能算作 "
                            f"{display} 的确认。")
                    else:
                        status = "no_candidates"
                        status_note = (
                            f"{display} 已测，但没有形成高响应候选。")
                    visible["candidate_status"] = {
                        "expert": call_id,
                        "own_candidate_count": len(own),
                        "other_candidate_count": len(other),
                        "status": status,
                        "note": status_note,
                    }
                visible["candidate_regions_note"] = note
            if request_mode == "deep" and isinstance(
                    token.get("pim_region_check"), dict):
                visible["pim_region_check"] = _compact_pim_region_check_for_model(
                    token["pim_region_check"], has_spatial)
            if has_spatial:
                visible["spatial_evidence"] = format_spatial_evidence_compact(
                    spatial_relations)
            hint = token.get("candidate_followup_hint")
            if isinstance(hint, dict):
                visible["candidate_followup_hint"] = {
                    key: hint.get(key) for key in (
                        "reason", "candidate_ids", "candidates",
                        "last_check_kinds", "instruction")
                    if hint.get(key) is not None
                }
            artifacts = token.get("visual_artifacts")
            if artifacts:
                visible["visual_artifacts"] = cls._visible_artifacts_with_map(
                    token, artifacts)
                has_confidence = any(
                    "confidence" in str(key) for key in layout_source)
                aligned = bool(token.get("aligned_evidence")) or any(
                    item.get("aligned_evidence")
                    for item in layout_source.values()
                    if isinstance(item, dict))
                if aligned:
                    if request_mode == "fast":
                        visible["artifact_meaning"] = (
                            "Attached order: original crop, PIM anomaly map, "
                            "TruFor anomaly map, TruFor confidence map. All panels "
                            "show the SAME crop at the same content size; titles "
                            "and legends are outside the content. The crop covers "
                            "both the region you requested and PIM's actual "
                            "high-response bbox. Green rectangle = your requested "
                            "region when you supplied a bbox; white rectangle = "
                            "PIM's high-response bbox. If no bbox was supplied, no "
                            "green box is drawn and the crop is selected from PIM's "
                            "own response. A white response outside the green box is "
                            "not in the region you asked about. PIM has NO image-level score "
                            "and NO confidence map; do not dismiss its map for that "
                            "reason. Judge it by where the response falls and "
                            "whether that location matches the original content. "
                            "Then say whether it supports or conflicts with the "
                            "TruFor anomaly/confidence evidence. In the PIM and "
                            "TruFor anomaly maps, blue = low response and red = high "
                            "response; in the TruFor confidence map, blue = low "
                            "reliability and red = high reliability. A bright region "
                            "is a candidate, not proof; lower reliability means combine "
                            "with content/other evidence and does not make a high "
                            "response invalid. Do not assert a specific editing process "
                            "from a map. Predicted boxes use original-image "
                            "normalized [0,1000]; pixel dimensions and layout values "
                            "are not bboxes. The maps are not whole-image "
                            "generation scores."
                        )
                    else:
                        visible["artifact_meaning"] = (
                            "Attached order: original crop, PIM anomaly map, "
                            "TruFor anomaly map, TruFor confidence map. All panels "
                            "show the SAME crop at the same content size; titles "
                            "and legends are outside the content. The crop covers "
                            "both the region you requested and PIM's actual "
                            "high-response bbox. Green rectangle = your requested "
                            "region when you supplied a bbox; white rectangle = "
                            "PIM's high-response bbox. If no bbox was supplied, no "
                            "green box is drawn and the crop is selected from PIM's "
                            "own response. A white response outside the green box is "
                            "not in the region you asked about. PIM has NO image-level score "
                            "and NO confidence map; do not dismiss its map for that "
                            "reason. Judge it by where the response falls and "
                            "whether that location matches the original content. "
                            "Then say whether it supports or conflicts with the "
                            "TruFor anomaly/confidence evidence. In the PIM and "
                            "TruFor anomaly maps, blue = low response and red = high "
                            "response; in the TruFor confidence map, blue = low "
                            "reliability and red = high reliability. A bright region "
                            "is a candidate, not proof; low reliability means do not "
                            "lean on it. Do not assert a specific editing process "
                            "from a map. Predicted boxes use original-image "
                            "normalized [0,1000]; pixel dimensions and layout values "
                            "are not bboxes. The maps are not whole-image "
                            "generation scores."
                        )
                elif has_confidence:
                    if request_mode == "fast":
                        visible["artifact_meaning"] = (
                            "Attached order: original crop, anomaly-map crop, "
                            "confidence-map crop. All three panels show the SAME "
                            "original-image region at the same content size; titles "
                            "and legends are outside the content. If the layout says "
                            "the inspection source is `anomaly_peak` or "
                            "`anomaly_region`, the crop was suggested by the existing "
                            "anomaly map's response; it is not a new measurement and "
                            "not a predicted bbox. In the anomaly map, blue = low "
                            "response and red = high response. In the confidence "
                            "map, blue = low reliability and red = high reliability. "
                            "For the SAME region, first say what is visible in the "
                            "original, then what the anomaly response is there, then "
                            "what the reliability is there, then how that combination "
                            "supports or limits the local conclusion. Do not transfer "
                            "a red background from the reliability map onto the "
                            "object; check the object's own location. A bright "
                            "anomaly is a candidate, not proof; lower reliability means "
                            "combine with content/other evidence and does not make a "
                            "high response invalid. A strong same-region anomaly "
                            "with high same-region reliability can independently "
                            "support local editing; medium/low reliability needs "
                            "combined evidence and does not make a high response invalid. Do not assert a specific edit "
                            "process (for example 'text was added later') from an "
                            "anomaly map. Predicted boxes use original-image "
                            "normalized [0,1000]; pixel dimensions and layout values "
                            "are not bboxes. The score is not a whole-image "
                            "generation probability."
                        )
                    else:
                        visible["artifact_meaning"] = (
                            "Attached order: original crop, anomaly-map crop, "
                            "confidence-map crop. All three panels show the SAME "
                            "original-image region at the same content size; titles "
                            "and legends are outside the content. If the layout says "
                            "the inspection source is `anomaly_peak` or "
                            "`anomaly_region`, the crop was suggested by the existing "
                            "anomaly map's response; it is not a new measurement and "
                            "not a predicted bbox. In the anomaly map, blue = low "
                            "response and red = high response. In the confidence "
                            "map, blue = low reliability and red = high reliability. "
                            "For the SAME region, first say what is visible in the "
                            "original, then what the anomaly response is there, then "
                            "what the reliability is there, then how that combination "
                            "supports or limits the local conclusion. Do not transfer "
                            "a red background from the reliability map onto the "
                            "object; check the object's own location. A bright "
                            "anomaly is a candidate, not proof; low reliability means "
                            "do not rely on it alone. A strong same-region anomaly "
                            "with high same-region reliability can independently "
                            "support local editing; medium/low reliability needs "
                            "combined evidence. Do not assert a specific edit "
                            "process (for example 'text was added later') from an "
                            "anomaly map. Predicted boxes use original-image "
                            "normalized [0,1000]; pixel dimensions and layout values "
                            "are not bboxes. The score is not a whole-image "
                            "generation probability."
                        )
                else:
                    visible["artifact_meaning"] = (
                        "Attached order: original crop, anomaly-map crop. This "
                        "tool returns NO confidence map and NO image-level "
                        "score; the two panels show the SAME original-image "
                        "region at the same content size. If the inspection "
                        "source is `anomaly_peak` or `anomaly_region`, the crop "
                        "was suggested by the existing anomaly map's response; "
                        "it is not a second measurement and not a predicted "
                        "bbox. In the anomaly map, blue = low response and red = "
                        "high response. For the SAME region, say what is visible "
                        "in the original, what the anomaly response is there, "
                        "and how that combination supports or limits the local "
                        "conclusion. A strong own-region response is important "
                        "anomaly evidence and can independently support local "
                        "editing when the response location, spatial distribution "
                        "and original content make the doubt sufficient; a high "
                        "response is not equivalent to high reliability. A bright "
                        "anomaly is a candidate, not proof; do not assert a "
                        "specific edit process from it. Predicted boxes use "
                        "original-image normalized [0,1000]; pixel dimensions and "
                        "layout values are not bboxes. The map is not a "
                        "whole-image generation score."
                    )
            summary = token.get("region_summary")
            if isinstance(summary, dict):
                # Region-level summary computed from the delivered maps for
                # the model's own suspicious bbox.  It is deliberately
                # separate from the whole-image/TruFor score: it answers
                # "what is happening inside this region", not "is this image
                # tampered".  Pixel bounds and masks stay out of the pack.
                if summary.get("summary_kind") == "pim_region":
                    visible["region_summary"] = {
                        key: summary.get(key) for key in (
                            "summary_kind", "requested_region_normalized_1000",
                            "region_source", "selection_source",
                            "region_normalized_1000",
                            "pim_high_fraction", "pim_peak",
                            "pim_mean", "pim_high_response_fraction_global",
                            "pim_high_response_bbox_normalized_1000",
                            "pim_high_inside_requested_fraction",
                            "pim_high_response_overlaps_requested",
                            "pim_high_response_source", "high_response_threshold",
                            "has_significant_high_response",
                            "high_response_pixels")
                        if summary.get(key) is not None
                    }
                    visible["region_summary"]["note"] = (
                        "PIM has no image-level score or confidence map. "
                        "`requested_region_normalized_1000` is the model's bbox "
                        "when one was supplied; it is absent when the model gave "
                        "no bbox and the region was selected from PIM's own "
                        "response. `pim_high_response_bbox_normalized_1000` is "
                        "where PIM actually responds, which may be outside the "
                        "requested bbox. `has_significant_high_response` says "
                        "whether PIM's whole map has any high-response pixel; "
                        "`high_response_pixels` counts those inside the selected "
                        "or requested region. This is map evidence, not a "
                        "ground-truth mask; judge it against the original "
                        "content.")
                else:
                    visible["region_summary"] = {
                        key: summary.get(key) for key in (
                            "requested_region_normalized_1000", "region_source",
                            "region_normalized_1000", "anomaly_high_fraction",
                            "anomaly_peak", "anomaly_mean", "confidence_mean",
                            "low_confidence_fraction",
                            "has_significant_high_response",
                            "high_response_pixels",
                            "high_response_bbox_normalized_1000",
                            "high_response_confidence_mean",
                            "high_response_low_confidence_fraction",
                            "high_response_threshold")
                        if summary.get(key) is not None
                    }
                    visible["region_summary"]["note"] = (
                        "Computed from the delivered anomaly/confidence maps for "
                        "the selected or requested region; not a new measurement "
                        "and not a ground-truth mask. The region is absent as a "
                        "model bbox when the model gave none; in that case it was "
                        "selected from the existing anomaly map. "
                        "`has_significant_high_response=false` means no high "
                        "response was found in the selected region; the crop is "
                        "only a peak-context fallback. Reliability at the high "
                        "response is reported separately from the whole-region "
                        "mean.")
            cross = token.get("cross_expert_trufor")
            if isinstance(cross, dict):
                visible["cross_expert_trufor"] = {
                    key: cross.get(key) for key in (
                        "region_source", "requested_region_normalized_1000",
                        "region_normalized_1000", "anomaly_high_fraction",
                        "anomaly_peak", "confidence_mean",
                        "low_confidence_fraction",
                        "has_significant_high_response",
                        "high_response_bbox_normalized_1000",
                        "high_response_confidence_mean",
                        "high_response_low_confidence_fraction",
                        "high_response_threshold")
                    if cross.get(key) is not None
                }
                visible["cross_expert_trufor"]["note"] = (
                    "TruFor was read on PIM's actual high-response region. "
                    "This is a view of the existing TruFor measurement for the "
                    "same original-image coordinates, not a new expert call; "
                    "compare its anomaly response and reliability with PIM's "
                    "map and the original content.")
            if request_mode == "fast":
                order = (
                    "evidence_id", "expert", "capability", "measurement", "status",
                    "scope", "score", "reading",
                    "candidate_regions", "candidate_status", "candidate_regions_note",
                    "spatial_evidence", "pim_region_check", "region_summary",
                    "cross_expert_trufor",
                    "map_coordinates", "artifact_layout", "visual_artifacts",
                    "artifact_meaning", "candidate_followup_hint",
                )
                ordered = {key: visible[key] for key in order if key in visible}
                ordered.update({key: value for key, value in visible.items()
                                if key not in ordered})
                return ordered
            return visible

        record = None
        try:
            record = entry(source)
        except SemanticsError:
            record = None

        score_field = (record or {}).get("raw_score", {}).get("field", "raw_metric")
        raw = token.get(score_field)
        if raw is None:
            raw = token.get("raw_metric", token.get("strength"))

        score: dict = {
            "name": token.get("evidence_name"),
            "value": raw,
        }
        reading_parts: list = []
        if record is None:
            # Unregistered expert (offline, mock, legacy): say so rather than
            # borrow another expert's semantics.
            score["direction"] = "未登记（无已核实的尺度与方向）"
        else:
            semantics = record["raw_score"]
            legacy_fast_probe = (
                request_mode == "fast" and call_id == "probe")
            score.update({
                "range": semantics["range"],
                "direction": semantics["direction"],
                "is_calibrated_probability": False,
                "threshold": record["threshold"]["value"],
                "threshold_chosen_on": record["threshold"]["chosen_on"],
                "raw_band": raw_score_band(raw) if legacy_fast_probe else
                raw_score_band(raw, record.get("raw_band_notes")),
            })
            if legacy_fast_probe:
                # §14.84 fast mode: the PROBE wording is the threshold rule and
                # the generic five-bin reading aid.  §14.99+ five-band delivery
                # remains the deep-mode contract.
                from mllm.legacy_fast_policy import (
                    PROBE_HIGH_NOTE, PROBE_LOW_NOTE, PROBE_PROMPT_NOTE,
                )
                threshold = float(record["threshold"]["value"])
                above = isinstance(raw, (int, float)) and float(raw) >= threshold
                score["direction_for_this_value"] = (
                    "AI-generated" if above else "Real")
                reading_parts.append(
                    PROBE_HIGH_NOTE if above else PROBE_LOW_NOTE)
                reading_parts.append(PROBE_PROMPT_NOTE)
            else:
                # 判定**这个值**所用的那条规则的说明排在最前：适用限制要跟着分数走，
                # 而不是躺在一段没人更新的提示词里。
                try:
                    value_direction, rule = direction_for_value(source, float(raw))
                    # 该值的**结论**进 score（模型据此判断这个数值能不能定方向）
                    score["direction_for_this_value"] = value_direction
                    if rule.get("prompt_note"):
                        reading_parts.append(rule["prompt_note"])
                except (SemanticsError, TypeError, ValueError):
                    pass
                # 只有给模型看的那一句（prompt_note）进包。`usage_conditions` 与
                # `limits` 是**内部**说明（含 bootstrap 数值、写法要求），把它们拼进
                # 模型输入就是把我们写给自己的话当成证据条件——这一处曾经就是这样。
                if record.get("prompt_note"):
                    reading_parts.append(record["prompt_note"])
            if record.get("measured_performance"):
                # Measured performance travels as a structured field, not as
                # another number in the prose: it is context for weighing the
                # expert, not a measurement of this image.
                score["measured_performance"] = dict(record["measured_performance"])

        visible = {
            "evidence_id": token.get("evidence_id"),
            "expert": call_id,
            **({"capability": capability_key} if capability_key else {}),
            "measurement": token.get("evidence_name"),
            "status": token.get("status", "measured"),
            "scope": token.get("measurement_scope"),
            "score": score,
            "reading": (
                (token.get("phenomenon") or "").strip()
                + ((" " + " ".join(reading_parts)) if reading_parts else "")
            ).strip(),
        }
        artifacts = token.get("visual_artifacts")
        if artifacts:
            visible["visual_artifacts"] = cls._visible_artifacts_with_map(
                token, artifacts)
            visible["artifact_meaning"] = (
                "工具生成的可视化证据图（随该 token 一起投送给模型）。用它们检查"
                "局部证据，例如 map/conf；高响应是候选而非证明，低 conf 表示该区域"
                "不可靠。产物图不替代 score，也不是校准概率；坐标用原图 [0,1000]。")
        return visible

    @classmethod
    def to_json(cls, token: dict) -> str:
        """Serialize an Evidence Token dict to a JSON string for MLLM injection."""
        return json.dumps(token, ensure_ascii=False)
