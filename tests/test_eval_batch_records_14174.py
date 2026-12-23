"""§14.174 batch record reconciliation and reuse provenance tests (CPU)."""
from __future__ import annotations

import json
from pathlib import Path

from utils.eval_batch_records import (
    batch_record_counts,
    merge_batch_records,
    write_records_aligned,
)

ROOT = Path(__file__).resolve().parent.parent
EXP = ROOT / "sft_data/eval30_standardized_14173_20261222"


def _read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _read_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()]


def test_merge_records_preserves_provenance_and_writes_aligned_files(tmp_path):
    samples = [{"sample_id": sid} for sid in ("a", "b", "c", "d")]
    existing = {
        "b": {"sample_id": "b", "group": "B_trufor", "trufor": {"score": 0.2}},
        "d": {"sample_id": "d", "group": "B_trufor", "trufor": {"score": 0.4},
              "record_reused": True, "reuse_source": "preflight/trufor_4"},
    }
    new_records = [
        {"sample_id": "a", "group": "B_trufor", "trufor": {"score": 0.1}},
        {"sample_id": "c", "group": "B_trufor", "trufor": {"score": 0.3}},
    ]
    all_records, reused = merge_batch_records(
        samples, existing, new_records, reuse_source="existing_records_before_run")
    assert [r["sample_id"] for r in all_records] == ["a", "b", "c", "d"]
    assert reused == ["b", "d"]
    by_id = {r["sample_id"]: r for r in all_records}
    assert by_id["b"]["record_reused"] is True
    assert by_id["b"]["reuse_source"] == "existing_records_before_run"
    assert by_id["d"]["reuse_source"] == "preflight/trufor_4"
    assert "record_reused" not in by_id["a"]
    # Inputs must not be mutated by annotation.
    assert "record_reused" not in existing["b"]
    counts = batch_record_counts(all_records, reused)
    assert counts == {
        "n_records": 4,
        "n_new_inferred": 2,
        "n_reused": 2,
        "reused_sample_ids": ["b", "d"],
    }
    write_records_aligned(tmp_path, all_records)
    assert _read_json(tmp_path / "records.json") == all_records
    assert _read_jsonl(tmp_path / "records.jsonl") == all_records
    assert not list(tmp_path.glob("*.tmp"))


def test_eval30_batches_records_json_jsonl_and_stats_consistent():
    for group in ("A_probe", "B_trufor", "C_pim", "CAT_net", "D_fast", "E_deep"):
        for batch in ("batch1", "batch2"):
            out = EXP / group / batch
            records = _read_json(out / "records.json")
            jsonl = _read_jsonl(out / "records.jsonl")
            assert records == jsonl, f"{group}/{batch} JSON/JSONL mismatch"
            assert len(records) == 15
            manifest = _read_json(EXP / "manifests" / f"samples_{batch}.json")["samples"]
            assert [r["sample_id"] for r in records] == [s["sample_id"] for s in manifest]
            meta = _read_json(out / "run_meta.json")
            done = _read_json(out / "batch_done.json")
            if group in ("D_fast", "E_deep"):
                assert meta["n_records"] == 15 and meta["n_failures"] == 0
                assert done["n_records"] == 15
                continue
            reused_ids = [r["sample_id"] for r in records if r.get("record_reused")]
            for stats in (meta, done):
                assert stats["n_records"] == 15
                assert stats["n_new_inferred"] + stats["n_reused"] == 15
                assert stats["n_reused"] == len(reused_ids)
                assert stats["reused_sample_ids"] == reused_ids
            assert meta["n_reused"] == meta["n_resumed"]
            if reused_ids:
                assert all(r.get("reuse_source") for r in records if r.get("record_reused"))
                progress = (out / "progress.txt").read_text(encoding="utf-8")
                assert "new_inferred=" in progress and "reused=" in progress


def test_pilot50_agent_batches_records_jsonl_aligned_with_json():
    # Pilot50 D/E were written in completion order before the §14.174 fix.
    exp = ROOT / "sft_data/pilot50_cross_domain_14171_20261222"
    for group in ("D_fast", "E_deep"):
        for batch in ("batch1", "batch2"):
            out = exp / group / batch
            records = _read_json(out / "records.json")
            assert records == _read_jsonl(out / "records.jsonl")
            assert len(records) == 25


def test_preflight_reuse_provenance_batch1_and_other_batches():
    # B TruFor batch1: 15 records = 11 newly inferred + 4 preflight reused.
    b_out = EXP / "B_trufor/batch1"
    b_records = _read_json(b_out / "records.json")
    b_meta = _read_json(b_out / "run_meta.json")
    pf_b = {r["sample_id"] for r in _read_json(EXP / "preflight/trufor_4/records.json")}
    b_reused = [r for r in b_records if r.get("record_reused")]
    assert len(b_reused) == 4
    assert {r["sample_id"] for r in b_reused} == pf_b
    assert all(r["reuse_source"] == "preflight/trufor_4" for r in b_reused)
    assert b_meta["n_new_inferred"] == 11 and b_meta["n_reused"] == 4
    assert b_meta["reuse_source"] == "preflight/trufor_4"

    # CAT-Net batch1: same preflight reuse contract with its own source label.
    c_out = EXP / "CAT_net/batch1"
    c_records = _read_json(c_out / "records.json")
    c_meta = _read_json(c_out / "run_meta.json")
    pf_c = {r["sample_id"] for r in _read_json(EXP / "preflight/catnet_4/records.json")}
    c_reused = [r for r in c_records if r.get("record_reused")]
    assert len(c_reused) == 4
    assert {r["sample_id"] for r in c_reused} == pf_c
    assert all(r["reuse_source"] == "preflight/catnet_4" for r in c_reused)
    assert c_meta["n_new_inferred"] == 11 and c_meta["n_reused"] == 4

    # A PROBE batches retain the historical unstandardized-A reuse provenance.
    for batch, n_new, n_reused in (("batch1", 6, 9), ("batch2", 8, 7)):
        meta = _read_json(EXP / "A_probe" / batch / "run_meta.json")
        assert meta["n_new_inferred"] == n_new
        assert meta["n_reused"] == n_reused
        assert meta["reuse_source"] == "unstandardized_A_probe_14173"
