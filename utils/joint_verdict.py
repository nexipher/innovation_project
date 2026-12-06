"""Deep verdict fields: one overall truth label plus the local finding.

New deep sessions use the ``deep_overall_truth_v1`` schema:

* ``verdict``: Real / Fake / Uncertain — the only whole-image truth judgment.
* ``local_manipulation``: Tampered / Not tampered / Uncertain.  Local Tampered
  requires overall Fake.
* ``suspicious_regions``: bbox + reason + evidence ids, original-image
  normalized [0,1000].
* The model does not write ``whole_image_generation``.  The controller copies
  the adopted overall verdict into that compatibility field.

Legacy records still use ``whole_image_generation`` values Real / AI-generated /
Uncertain and remain readable through :func:`extract`.
"""

from __future__ import annotations

from typing import Iterable, Optional

WHOLE_IMAGE_VALUES = ("Real", "AI-generated", "Uncertain")
LOCAL_VALUES = ("Tampered", "Not tampered", "Uncertain")
LEGACY_LOCAL_VALUES = LOCAL_VALUES + ("Not applicable",)

# New deep schema: the model writes ONE overall truth label; the controller
# fills the compatibility field `whole_image_generation` with that same value.
OVERALL_OUTPUT_SCHEMA = "deep_overall_truth_v1"
OVERALL_WHOLE_SEMANTICS = "overall_truth"
OVERALL_VALUES = ("Real", "Fake", "Uncertain")

WHOLE_ALIASES = {
    "real": "Real",
    "ai-generated": "AI-generated",
    "ai generated": "AI-generated",
    "aigenerated": "AI-generated",
    "generated": "AI-generated",
    "uncertain": "Uncertain",
}
LOCAL_ALIASES = {
    "tampered": "Tampered",
    "manipulated": "Tampered",
    "not tampered": "Not tampered",
    "not-tampered": "Not tampered",
    "no tampering": "Not tampered",
    "untampered": "Not tampered",
    "uncertain": "Uncertain",
    "not applicable": "Not applicable",
    "not-applicable": "Not applicable",
    "n/a": "Not applicable",
    "none": "Not applicable",
}


def _canonical(value, aliases):
    if not isinstance(value, str):
        return None
    return aliases.get(value.strip().lower())


def _normalise_region(region, evidence_ids: Optional[Iterable[str]]):
    issues = []
    if not isinstance(region, dict):
        return None, ["suspicious_regions entry is not an object"]
    bbox = region.get("bbox")
    if (not isinstance(bbox, (list, tuple)) or len(bbox) != 4
            or any(not isinstance(value, (int, float)) for value in bbox)):
        return None, ["suspicious_regions.bbox must be four numbers"]
    values = [int(round(float(value))) for value in bbox]
    ymin, xmin, ymax, xmax = values
    if not (0 <= ymin < ymax <= 1000 and 0 <= xmin < xmax <= 1000):
        return None, [f"suspicious_regions.bbox out of [0,1000] or empty: {values}"]
    reason = region.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        issues.append("suspicious_regions.reason is empty")
        reason = ""
    evidence = region.get("evidence")
    if evidence is None:
        evidence = []
    if not isinstance(evidence, list) or any(not isinstance(item, str) for item in evidence):
        issues.append("suspicious_regions.evidence must be a list of strings")
        evidence = []
    if not evidence:
        # A region without a supporting token is an observation, not a
        # supported local finding; the report must carry the evidence basis.
        issues.append("suspicious_regions.evidence is empty")
    if evidence_ids is not None:
        known = set(evidence_ids)
        unknown = [item for item in evidence if item not in known]
        if unknown:
            issues.append(f"suspicious_regions cites unknown evidence ids: {unknown}")
    area = ((ymax - ymin) * (xmax - xmin)) / (1000.0 * 1000.0)
    return {
        "bbox": values,
        # A full-image box is a global range, not evidence that localisation
        # was completed.  This annotation is derived from the box only; the
        # model's coordinates and reason remain unchanged.
        "scope": "global_range" if area >= 0.98 else "local_candidate",
        "reason": reason.strip(),
        "evidence": list(evidence),
    }, issues


def extract(candidate: dict, evidence_ids: Optional[Iterable[str]] = None,
            allow_not_applicable: bool = False):
    """Return (legal joint fields, issues) from a model verdict JSON object.

    New sessions use the three independent local values.  The legacy
    ``Not applicable`` value is preserved only when the caller explicitly
    opts in (historical record conversion).

    Missing fields are *not* invented.  A partial object returns what was
    present plus an issue, which is the caller's signal to record a missing
    joint answer rather than turn the old single label into two claims.
    """
    if not isinstance(candidate, dict):
        return {}, ["verdict is not an object"]
    fields = {}
    issues = []
    whole = candidate.get("whole_image_generation")
    local = candidate.get("local_manipulation")
    if whole is not None:
        canonical = _canonical(whole, WHOLE_ALIASES)
        if canonical is None:
            issues.append(f"illegal whole_image_generation: {whole!r}")
        else:
            fields["whole_image_generation"] = canonical
    if local is not None:
        canonical = _canonical(local, LOCAL_ALIASES)
        if canonical is None:
            issues.append(f"illegal local_manipulation: {local!r}")
        elif canonical == "Not applicable" and not allow_not_applicable:
            issues.append(
                "local_manipulation = Not applicable is no longer legal; use "
                "Tampered, Not tampered or Uncertain from the local evidence")
        else:
            fields["local_manipulation"] = canonical
    if "suspicious_regions" in candidate:
        regions = candidate.get("suspicious_regions")
        if not isinstance(regions, list):
            issues.append("suspicious_regions must be a list")
        else:
            legal = []
            for index, region in enumerate(regions):
                normalised, region_issues = _normalise_region(region, evidence_ids)
                issues.extend(f"region[{index}]: {issue}" for issue in region_issues)
                if normalised is not None:
                    legal.append(normalised)
            fields["suspicious_regions"] = legal
    if ("whole_image_generation" in candidate) != ("local_manipulation" in candidate):
        issues.append("joint verdict is partial: both dimensions must be present")
    return fields, issues


def extract_overall(candidate: dict,
                    evidence_ids: Optional[Iterable[str]] = None):
    """Validate the new overall-truth + local schema.

    The model does not write ``whole_image_generation``; it writes one overall
    ``verdict`` plus the local conclusion, regions and report.  Legacy records
    still go through :func:`extract` and keep their old whole field.

    Local Tampered requires the overall label to be Fake.  That is a
    consistency issue, not a rewrite: the controller sends it back for one
    correction and never invents a label.
    """
    if not isinstance(candidate, dict):
        return {}, ["verdict is not an object"]
    fields = {}
    issues = []
    local = candidate.get("local_manipulation")
    if local is not None:
        canonical = _canonical(local, LOCAL_ALIASES)
        if canonical is None:
            issues.append(f"illegal local_manipulation: {local!r}")
        elif canonical == "Not applicable":
            issues.append(
                "local_manipulation = Not applicable is not legal; use "
                "Tampered, Not tampered or Uncertain from the local evidence")
        else:
            fields["local_manipulation"] = canonical
    if "suspicious_regions" in candidate:
        regions = candidate.get("suspicious_regions")
        if not isinstance(regions, list):
            issues.append("suspicious_regions must be a list")
        else:
            legal = []
            for index, region in enumerate(regions):
                normalised, region_issues = _normalise_region(region, evidence_ids)
                issues.extend(f"region[{index}]: {issue}" for issue in region_issues)
                if normalised is not None:
                    legal.append(normalised)
            fields["suspicious_regions"] = legal
    overall = candidate.get("verdict")
    if overall not in OVERALL_VALUES:
        issues.append(f"illegal overall verdict: {overall!r}")
    if fields.get("local_manipulation") == "Tampered" and overall != "Fake":
        issues.append(
            "local_manipulation = Tampered requires overall verdict = Fake")
    if "whole_image_generation" in candidate:
        issues.append(
            "whole_image_generation is controller-generated; omit it from the "
            "model verdict")
    return fields, issues


def finalise_overall_truth(verdict: dict) -> dict:
    """Fill the compatibility field after the controller adopts a verdict.

    New deep records always carry ``whole_image_generation == verdict`` and are
    marked with the new schema/semantics.  Old records are never passed here.
    """
    if not isinstance(verdict, dict):
        return verdict
    label = verdict.get("verdict")
    if label in OVERALL_VALUES:
        verdict["whole_image_generation"] = label
    verdict["output_schema"] = OVERALL_OUTPUT_SCHEMA
    verdict["whole_image_generation_semantics"] = OVERALL_WHOLE_SEMANTICS
    return verdict


def is_overall_schema(record: Optional[dict]) -> bool:
    return (record or {}).get("output_schema") == OVERALL_OUTPUT_SCHEMA


def legal_model_fields(candidate: dict, evidence_ids: Optional[Iterable[str]] = None,
                       allow_not_applicable: bool = True,
                       overall_schema: bool = False):
    """Fields to preserve verbatim in the supervised answer.

    Only fields the model actually wrote, and only when they are legal.  The
    converter must not fill a missing field with a default.  Historical
    ``Not applicable`` is accepted by default for legacy record conversion.
    ``overall_schema`` selects the new single-overall-label path.
    """
    if overall_schema:
        fields, _issues = extract_overall(candidate, evidence_ids)
    else:
        fields, _issues = extract(candidate, evidence_ids,
                                  allow_not_applicable=allow_not_applicable)
    out = {}
    report = candidate.get("report") if isinstance(candidate, dict) else None
    if isinstance(report, str) and report.strip():
        out["report"] = report.strip()
    primary = candidate.get("primary_evidence") if isinstance(candidate, dict) else None
    if (isinstance(primary, list)
            and all(isinstance(item, str) for item in primary)):
        out["primary_evidence"] = list(primary)
    out.update(fields)
    if "certainty" in candidate:
        # New certainty_v1 samples carry a qualitative value (or null for
        # Uncertain).  Preserve what the model wrote; validation is done by
        # utils.certainty.
        out["certainty"] = candidate.get("certainty")
    return out
