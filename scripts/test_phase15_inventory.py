#!/usr/bin/env python3
"""CPU-only sanity tests for §15.1 inventory outputs and schema sanitizer."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
OUT = ROOT / "sft_data" / "phase15_data_inventory_20270102"

import phase15_build_schema_examples as S
import phase15_near_dup_audit as N
import phase15_inventory_common as C


class TestPhase15Inventory(unittest.TestCase):
    def test_inventory_totals_consistent(self):
        inv = json.loads((OUT / "inventory_raw.json").read_text())
        iso = inv["isolation"]
        self.assertEqual(len(iso["frozen_mapping_missing"]), 0)
        self.assertEqual(iso["frozen_samples"], 2200)
        self.assertEqual(iso["remaining_rows_total"] + iso["excluded_rows_total"], iso["raw_rows_total"])
        self.assertEqual(sum(iso["remaining_rows_total_label_counts"].values()), iso["remaining_rows_total"])
        self.assertEqual(sum(iso["remaining_rows_exact_unique_global_labels"].values()),
                         iso["remaining_rows_exact_unique_global"])
        self.assertLessEqual(iso["remaining_rows_exact_unique_global"], iso["remaining_rows_total"])
        self.assertLessEqual(iso["remaining_components_global_unique"], iso["remaining_rows_exact_unique_global"])

    def test_dataset_rows_unique_and_known(self):
        rows = json.loads((OUT / "dataset_inventory.json").read_text())
        names = [r["dataset"] for r in rows]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(len(rows), 20)
        for r in rows:
            self.assertGreaterEqual(int(r["remaining_rows"]), 0)
            self.assertLessEqual(int(r["remaining_rows"]), int(r["raw_rows"]))
            self.assertLessEqual(int(r["remaining_groups"]), int(r["remaining_rows"]))
        d = {r["dataset"]: r for r in rows}
        # key isolation findings
        self.assertEqual(int(d["Columbia"]["remaining_T"]), 0)
        self.assertEqual(int(d["OpenForensics"]["remaining_R"]), 0)
        self.assertEqual(int(d["AIGI-Bench"]["remaining_rows"]), 13)
        self.assertEqual(int(d["AutoSplice"]["remaining_masks"]), int(d["AutoSplice"]["remaining_T"]))
        self.assertEqual(int(d["MNW"]["license_status"] == "documented_eval_only"), 1)

    def test_frozen_components_remove_cross_dataset_duplicates(self):
        inv = json.loads((OUT / "inventory_raw.json").read_text())
        groups = inv["duplicate_groups"]
        cross = [g for g in groups if len({m["dataset"] for m in g["members"]}) > 1]
        self.assertEqual(len(cross), 1000)
        self.assertEqual({m["dataset"] for m in cross[0]["members"]}, {"Chameleon", "GenImage"})
        iso = inv["isolation"]
        # 19 frozen GenImage Real duplicates must remove 19 Chameleon rows as well
        self.assertEqual(iso["per_dataset"]["Chameleon"]["excluded_rows_all"], 210)
        # Columbia auth-tile graph collapse leaves only 69 R singleton components
        self.assertEqual(iso["per_dataset"]["Columbia"]["excluded_rows_all"], 294)
        self.assertEqual(iso["per_dataset"]["Columbia"]["remaining_source_nodes"], 69)

    def test_schema_examples_no_leak(self):
        schema = json.loads((OUT / "final_input_schema.json").read_text())
        ex = json.loads((OUT / "anonymized_input_examples.json").read_text())
        self.assertEqual(ex["n_examples"], 5)
        self.assertEqual(schema["schema"], "phase15_final_input_schema/1")
        for e in ex["examples"]:
            S.validate_no_leak(e["input"])
            self.assertTrue(e["case_id"].startswith("anon_example_"))
            self.assertNotIn("sample_id", json.dumps(e["input"]))

    def test_sanitizer_rejects_leaks(self):
        with self.assertRaises(AssertionError):
            S.validate_no_leak({"prior_mllm_output": {"dataset": "CASIA"}})
        with self.assertRaises(AssertionError):
            S.validate_no_leak({"text": "source image from GenImage"})
        with self.assertRaises(AssertionError):
            S.validate_no_leak({"text": "/root/autodl-tmp/x.jpg"})

    def test_cost_table_monotonic(self):
        rows = json.loads((OUT / "cost_estimates_500_5000.json").read_text())
        self.assertEqual([r["target_valid_trajectories"] for r in rows], [500, 1000, 2000, 3000, 5000])
        for a, b in zip(rows, rows[1:]):
            self.assertLess(a["total_gpu_hours_cold_serialized"], b["total_gpu_hours_cold_serialized"])
            self.assertLess(a["total_trace_cache_training_gb"], b["total_trace_cache_training_gb"])
            self.assertGreaterEqual(a["attempts_with_measured_9815pct_success"], a["target_valid_trajectories"])
        m = json.loads((OUT / "g_cost_baseline_measured.json").read_text())
        self.assertEqual(m["n_records"], 2000)
        self.assertEqual(m["tool_calls"]["pim"], 389)
        self.assertEqual(m["tool_calls"]["probe"], 1984)
        self.assertEqual(m["tool_calls"]["trufor"], 1997)

    def test_near_dup_hamming(self):
        self.assertEqual(N.hamming(0, 0), 0)
        self.assertEqual(N.hamming(0, 0b1111), 4)
        self.assertEqual(N.hamming(0b1010, 0b0101), 4)


if __name__ == "__main__":
    unittest.main(verbosity=2)
