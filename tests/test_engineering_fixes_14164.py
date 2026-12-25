"""§14.164 regression tests for the two §14.163 follow-up fixes."""
from __future__ import annotations

import ast
import csv
from pathlib import Path

from utils.parser import Parser

ROOT = Path(__file__).resolve().parent.parent
EXP163 = ROOT / "sft_data/inference_acceleration_14163_20261221"


def test_parser_has_single_validate_tag_structure_definition():
    tree = ast.parse((ROOT / "utils/parser.py").read_text(encoding="utf-8"))
    cls = next(n for n in tree.body
               if isinstance(n, ast.ClassDef) and n.name == "Parser")
    defs = [n for n in cls.body
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
            and n.name == "validate_tag_structure"]
    assert len(defs) == 1
    # keep the §14.163 diagnose_format-based implementation
    body_src = ast.get_source_segment(
        (ROOT / "utils/parser.py").read_text(encoding="utf-8"), defs[0])
    assert "diagnose_format" in body_src


def test_validate_tag_structure_contract_preserved():
    bare = ('<verdict>{"verdict": "Fake", "local_manipulation": "Tampered", '
            '"suspicious_regions": [], "certainty": "High", '
            '"primary_evidence": [], "report": "x"}</verdict>')
    assert Parser.validate_tag_structure(bare, protocol_mode="normal")[0] is False
    # §14.199.2c: final also requires the <reasoning> wrapper (no bare verdict).
    assert Parser.validate_tag_structure(bare, protocol_mode="final")[0] is False
    wrapped = "<reasoning>结论。</reasoning>\n" + bare
    assert Parser.validate_tag_structure(wrapped, protocol_mode="final")[0] is True
    unclosed = "<reasoning>abc<verdict>{\"verdict\":\"Fake\"}</verdict>"
    ok, msg = Parser.validate_tag_structure(unclosed, protocol_mode="normal")
    assert ok is False and ("未闭合" in msg or "未闭合标签" in msg)


def test_validation_csv_historical_result_columns_populated():
    csv_path = EXP163 / "analysis/validation_per_sample.csv"
    rows = list(csv.DictReader(csv_path.open(encoding="utf-8")))
    assert len(rows) == 12
    for row in rows:
        for col in ("A0_verdict", "A0_local", "B0_verdict", "B0_local",
                    "B1_verdict", "B1_local", "B2_verdict", "B2_local",
                    "B3_verdict", "B3_local", "new_A_verdict", "new_A_local",
                    "new_B_verdict", "new_B_local"):
            assert row[col], f"empty historical column {col} for {row['sample_id']}"


def test_validation_analysis_historical_key_mapping():
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    import analyze_validation_14163 as mod
    assert mod.HISTORICAL_RUN_KEYS == {
        "A0": "A0_14161", "B0": "B0_14161", "B1": "B1_14162",
        "B2": "B2_14162", "B3": "B3_14162",
    }
