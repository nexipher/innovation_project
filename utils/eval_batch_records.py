"""Shared batch record reconciliation for reusable expert evaluation runners.

Single-expert runners can resume from an existing ``records.jsonl`` and can be
seeded with preflight records before a formal batch starts.  Historically a
runner truncated ``records.jsonl`` at the start of an inference pass, so the
reused records survived in the final ``records.json`` but disappeared from the
JSONL and the per-image progress list.

This module keeps a single canonical view: final ``records.json`` and
``records.jsonl`` contain the same records in manifest order, and records that
were present before the invocation keep explicit reuse provenance.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Iterable, Mapping


DEFAULT_REUSE_SOURCE = "existing_records_before_run"


def merge_batch_records(
    samples: Iterable[dict],
    existing_by_id: Mapping[str, dict] | None,
    new_records: Iterable[dict] | None,
    *,
    reuse_source: str = DEFAULT_REUSE_SOURCE,
) -> tuple[list[dict], list[str]]:
    """Merge reused and newly inferred records in manifest order.

    Existing records are copied before annotation so callers' inputs are not
    mutated.  ``record_reused`` and ``reuse_source`` are only added when the
    record does not already carry them; callers can therefore preserve more
    specific provenance such as ``preflight/trufor_4``.
    """
    existing = dict(existing_by_id or {})
    new_by_id = {rec["sample_id"]: rec for rec in (new_records or [])}
    all_records: list[dict] = []
    reused_ids: list[str] = []
    for sample in samples:
        sid = sample["sample_id"]
        if sid in existing:
            rec = copy.deepcopy(existing[sid])
            rec.setdefault("record_reused", True)
            rec.setdefault("reuse_source", reuse_source)
            all_records.append(rec)
            reused_ids.append(sid)
        elif sid in new_by_id:
            all_records.append(copy.deepcopy(new_by_id[sid]))
    return all_records, reused_ids


def batch_record_counts(records: list[dict], reused_ids: Iterable[str]) -> dict:
    """Consistent counts for run_meta.json, batch_done.json and summaries."""
    reused = list(reused_ids)
    return {
        "n_records": len(records),
        "n_new_inferred": max(0, len(records) - len(reused)),
        "n_reused": len(reused),
        "reused_sample_ids": reused,
    }


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def write_records_aligned(out_dir: Path | str, records: list[dict]) -> None:
    """Write canonical records.json and records.jsonl with identical contents."""
    out = Path(out_dir)
    _atomic_write(
        out / "records.json",
        json.dumps(records, ensure_ascii=False, indent=2) + "\n",
    )
    _atomic_write(
        out / "records.jsonl",
        "".join(json.dumps(rec, ensure_ascii=False) + "\n" for rec in records),
    )
