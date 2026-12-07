#!/usr/bin/env python3
"""Attach the actually delivered expert images to the v2b training slices.

The v2b review export preserved only the JSON evidence text.  This builder
walks each source trace in delivery order, matches evidence turns by
`evidence_id`, and adds the original aligned crop plus the TruFor anomaly /
confidence maps or the PIM anomaly map.  Masks and review-only recovered
maps are never added.  The original v2b directory stays untouched.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "sft_data/deep_sft_v2b_20261207"
OUT = ROOT / "sft_data/deep_sft_v2c_20261207"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def image_paths_for(token: dict) -> list[str]:
    """Actually delivered images for one expert token, in delivery order."""
    paths: list[str] = []
    layout = token.get("model_image_layout") or {}
    crop = (layout.get("original_crop") or {}).get("path")
    if crop:
        paths.append(crop)
    artifacts = token.get("visual_artifacts") or []
    if isinstance(artifacts, list):
        paths.extend(item for item in artifacts if isinstance(item, str))
    # Keep order, drop duplicates.
    seen = set()
    return [path for path in paths if not (path in seen or seen.add(path))]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    records = {row["sample_id"]: row
               for row in load(SRC / "records.json")}
    candidates = load(SRC / "candidates_v2b_full.json")["samples"]
    fixed = []
    missing = []
    per_slice = []
    for candidate in candidates:
        source_sid = candidate.get("source_sample_id",
                                   candidate["sample_id"])
        record = records[source_sid]
        trace = load(ROOT / record["trajectory_path"])
        tokens = {token.get("evidence_id"): token
                  for token in trace.get("evidence_chain") or []}
        conversations = json.loads(json.dumps(candidate["conversations"]))
        evidence_turns = 0
        evidence_images = 0
        for turn in conversations:
            if turn.get("from") != "user":
                continue
            value = (turn.get("value") or "").lstrip()
            if not value.startswith("{"):
                continue
            try:
                payload = json.loads(value)
            except ValueError:
                continue
            eid = payload.get("evidence_id")
            token = tokens.get(eid)
            if token is None:
                continue
            paths = image_paths_for(token)
            existing = [p for m in (turn.get("image_paths") or []) for p in
                        (m if isinstance(m, list) else [m])]
            merged = existing + [p for p in paths if p not in existing]
            if merged:
                turn["image_paths"] = merged
            evidence_turns += 1
            evidence_images += len(merged)
            for path in merged:
                if not (ROOT / path).exists():
                    missing.append({"sample_id": candidate["sample_id"],
                                    "target_id": candidate["target_id"],
                                    "evidence_id": eid, "path": path})
        out = dict(candidate)
        out["conversations"] = conversations
        fixed.append(out)
        per_slice.append({
            "sample_id": candidate["sample_id"],
            "target_id": candidate["target_id"],
            "target_action": candidate["target_action"],
            "evidence_turns": evidence_turns,
            "evidence_images": evidence_images,
        })
    (OUT / "candidates_v2c_full.json").write_text(
        json.dumps({"schema": "deep_sft_v2c_training/1",
                    "slices": fixed}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (OUT / "image_attachment_audit.json").write_text(
        json.dumps({"schema": "deep_sft_v2c_image_audit/1",
                    "slices": per_slice, "missing": missing},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {len(fixed)} slices; missing images: {len(missing)}")
    for row in per_slice:
        print(row["target_id"], row["target_action"],
              "evidence_turns", row["evidence_turns"],
              "images", row["evidence_images"])
    if missing:
        print(json.dumps(missing, ensure_ascii=False, indent=2))
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
