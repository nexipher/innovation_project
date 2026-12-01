#!/usr/bin/env python3
"""Map the blind-review annotations back to AutoSplice source IDs and masks.

The exported page deliberately contains no labels.  This script joins its
review_id values to the review manifest, measures each marked point against
the true edit mask, and writes the eligibility table used to choose the
fast-mode test pairs.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path("/root/autodl-tmp/innovation_project")
REVIEW = ROOT / "sft_data/autosplice_visible_fast_20261201/review"
ANNOTATIONS = Path("/root/autodl-tmp/autosplice_visible_review_annotations.json")
OUT = ROOT / "sft_data/autosplice_visible_fast_20261201/annotation_check"

# Strict eligibility: verdict == suspicious and the click lands on a true-mask
# pixel.  The 13 eligible suspicious pairs are narrowed to 10 for salience and
# edit-type balance; the three held-out pairs are recorded below.
SELECTED = {
    "A02": "panda in a sterile monitoring/bathtub scene; context",
    "A03": "train body in a market crowd; object scale/boundary",
    "A06": "tank among travellers; context/scale",
    "A11": "car on a dock among yachts; grounding/perspective",
    "A12": "dolphin in a sea-lion group; silhouette/boundary",
    "A14": "truck lettering on water; text/object boundary",
    "A15": "school bus replacing a vehicle; boundary/scale",
    "A18": "fish replacing a jellyfish; silhouette/grounding",
    "A19": "rocket on a classical building; scale/perspective",
    "A20": "dog/person replacement on a street; grounding/scale",
}
HELD_OUT = {
    "A01": "exact hit, but the note names an abstract white/yellow patch rather than an edit object",
    "A13": "exact hit, but the note is generic ('everything looks wrong')",
    "A25": "exact hit, but vehicle-without-wheels is redundant with A03 and the point is at a boundary",
}


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def point_metrics(x, y, mask_path: Path):
    mask = np.asarray(Image.open(mask_path).convert("L")) > 0
    h, w = mask.shape
    if x is None or y is None:
        return {
            "width": w, "height": h, "px": None, "py": None,
            "point_in_mask": None, "point_in_bbox": None,
            "nearest_mask_px": None,
        }
    px, py = float(x) * w, float(y) * h
    xi = min(w - 1, max(0, int(px)))
    yi = min(h - 1, max(0, int(py)))
    ys, xs = np.nonzero(mask)
    nearest = (float(np.sqrt(((xs + 0.5 - px) ** 2 + (ys + 0.5 - py) ** 2).min()))
               if len(xs) else None)
    return {
        "width": w, "height": h, "px": round(px, 2), "py": round(py, 2),
        "point_in_mask": bool(mask[yi, xi]),
        "nearest_mask_px": None if nearest is None else round(nearest, 2),
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = load_json(REVIEW / "manifest.json")
    ann = load_json(ANNOTATIONS)
    by_rid = {item["review_id"]: item for item in ann["items"]}
    order = {item["review_id"]: item for item in manifest["part1_order"]}
    candidates = {item["source_id"]: item for item in manifest["candidates"]}
    controls = {item["source_id"]: item for item in manifest["controls"]}
    rows = []
    for rid in sorted(order):
        entry = order[rid]
        a = by_rid.get(rid, {})
        base = {
            "review_id": rid,
            "verdict": a.get("verdict"),
            "note": a.get("note", ""),
            "x": a.get("x"), "y": a.get("y"),
        }
        if entry["kind"] == "candidate":
            c = candidates[entry["source_id"]]
            m = point_metrics(a.get("x"), a.get("y"), ROOT / c["mask_path"])
            x0, y0, x1, y1 = c["mask_bbox_xyxy"]
            in_bbox = (None if m["px"] is None else
                       bool(x0 <= m["px"] <= x1 and y0 <= m["py"] <= y1))
            strict = (a.get("verdict") == "suspicious"
                      and m["point_in_mask"] is True)
            rows.append({
                **base, "kind": "edited_candidate",
                "source_id": c["source_id"], "variant": c["variant"],
                **m, "point_in_bbox": in_bbox,
                "mask_fraction": c["mask_fraction"],
                "mask_bbox_xyxy": c["mask_bbox_xyxy"],
                "strict_eligible": strict,
                "selected_for_fast": rid in SELECTED,
                "selection_reason": SELECTED.get(rid, HELD_OUT.get(rid, "")),
            })
        else:
            c = controls[entry["source_id"]]
            im = Image.open(ROOT / c["original_path"])
            w, h = im.size
            rows.append({
                **base, "kind": "unedited_control",
                "source_id": c["source_id"], "variant": "authentic",
                "width": w, "height": h,
                "px": None if a.get("x") is None else round(a["x"] * w, 2),
                "py": None if a.get("y") is None else round(a["y"] * h, 2),
                "point_in_mask": None, "point_in_bbox": None,
                "nearest_mask_px": None, "mask_fraction": None,
                "mask_bbox_xyxy": None, "strict_eligible": False,
                "selected_for_fast": False,
                "selection_reason": "unedited control; not an edit pair",
            })
    fields = [
        "review_id", "kind", "source_id", "variant", "verdict", "note",
        "x", "y", "width", "height", "px", "py", "point_in_mask",
        "point_in_bbox", "nearest_mask_px", "mask_fraction", "mask_bbox_xyxy",
        "strict_eligible", "selected_for_fast", "selection_reason",
    ]
    with (OUT / "per_item.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    candidates_rows = [r for r in rows if r["kind"] == "edited_candidate"]
    controls_rows = [r for r in rows if r["kind"] == "unedited_control"]
    exact = [r for r in candidates_rows if r["point_in_mask"]]
    exact_suspicious = [r for r in candidates_rows
                        if r["verdict"] == "suspicious" and r["point_in_mask"]]
    bbox_only = [r for r in candidates_rows
                 if not r["point_in_mask"] and r["point_in_bbox"]]
    summary = {
        "schema": "autosplice_visible_annotation_check/1",
        "annotations": str(ANNOTATIONS),
        "review_manifest": str((REVIEW / "manifest.json").relative_to(ROOT)),
        "items": len(rows),
        "edited_candidates": len(candidates_rows),
        "controls": len(controls_rows),
        "exact_mask_hits": len(exact),
        "exact_mask_hits_suspicious": len(exact_suspicious),
        "exact_mask_hits_detail": [
            {"review_id": r["review_id"], "source_id": r["source_id"],
             "variant": r["variant"], "verdict": r["verdict"],
             "note": r["note"], "nearest_mask_px": r["nearest_mask_px"]}
            for r in exact
        ],
        "bbox_only_near_misses": [
            {"review_id": r["review_id"], "source_id": r["source_id"],
             "variant": r["variant"], "verdict": r["verdict"],
             "nearest_mask_px": r["nearest_mask_px"], "note": r["note"]}
            for r in bbox_only
        ],
        "controls_with_marks": [
            {"review_id": r["review_id"], "source_id": r["source_id"],
             "verdict": r["verdict"], "note": r["note"]}
            for r in controls_rows if r["x"] is not None
        ],
        "selected": [
            {"review_id": r["review_id"], "source_id": r["source_id"],
             "variant": r["variant"], "reason": r["selection_reason"]}
            for r in candidates_rows if r["selected_for_fast"]
        ],
        "held_out_exact_suspicious": [
            {"review_id": r["review_id"], "source_id": r["source_id"],
             "variant": r["variant"], "reason": r["selection_reason"]}
            for r in candidates_rows
            if r["strict_eligible"] and not r["selected_for_fast"]
        ],
        "strict_rule": "verdict == suspicious AND click point is a true-mask pixel",
    }
    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "selected_for_fast.json").write_text(
        json.dumps(summary["selected"], ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print(json.dumps({k: summary[k] for k in (
        "items", "edited_candidates", "controls", "exact_mask_hits",
        "exact_mask_hits_suspicious", "selected")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
