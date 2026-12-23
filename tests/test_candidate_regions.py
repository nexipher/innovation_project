"""Numbered local candidate regions from existing TruFor/PIM maps."""

from __future__ import annotations

import numpy as np
from PIL import Image

from main import build_pipeline
from state_machine.candidate_regions import build_candidates
from state_machine.evidence_tokenizer import EvidenceTokenizer
from tests.test_controller import ScriptedMLLM
from utils.logger import SessionLogger


def _maps():
    height, width = 100, 100
    trufor = np.zeros((height, width), dtype=np.float32)
    trufor[10:30, 10:30] = 0.9
    trufor[70:80, 80:90] = 0.6
    pim = np.zeros((height, width), dtype=np.float32)
    pim[15:25, 15:25] = 0.8
    conf = np.full((height, width), 0.9, dtype=np.float32)
    return {
        "trufor_expert": {"map": trufor, "conf": conf},
        "pim_expert": {"map": pim, "conf": None},
    }


def test_candidates_merge_overlapping_masks_and_keep_unique_regions():
    candidates = build_candidates(
        _maps(), 100, 100,
        source_labels={"trufor_expert": "trufor", "pim_expert": "pim"},
        evidence_ids={"trufor_expert": "E-t", "pim_expert": "E-p"})
    assert len(candidates) == 2
    merged = next(c for c in candidates if "pim" in c["sources"])
    assert merged["sources"] == ["pim", "trufor"]
    assert merged["bbox_normalized_1000"] == [100, 100, 300, 300]
    assert merged["reliability_source"] == "trufor"
    assert merged["reliability"] > 0.8
    assert merged["merge_iou"] >= 0.20
    assert merged["per_source"]["trufor"]["bbox_normalized_1000"] == [100, 100, 300, 300]
    assert merged["per_source"]["pim"]["bbox_normalized_1000"] == [150, 150, 250, 250]
    assert merged["per_source"]["pim"]["reliability"] is None
    assert merged["overlap"]["bbox_normalized_1000"] == [150, 150, 250, 250]
    assert merged["overlap"]["trufor_reliability_mean"] > 0.8
    unique = next(c for c in candidates if c["sources"] == ["trufor"]
                  and c["candidate_id"] != merged["candidate_id"])
    assert unique["bbox_normalized_1000"] == [700, 800, 800, 900]
    assert unique["per_source"]["trufor"]["mean_response"] > 0
    assert "overlap" not in unique


def test_single_pim_source_has_no_reliability():
    candidates = build_candidates(
        {"pim_expert": _maps()["pim_expert"]}, 100, 100,
        source_labels={"pim_expert": "pim"},
        evidence_ids={"pim_expert": "E-p"})
    assert len(candidates) == 1
    assert candidates[0]["sources"] == ["pim"]
    assert candidates[0]["reliability"] is None


def test_candidate_list_is_limited_to_three():
    maps = {
        "trufor_expert": {
            "map": np.zeros((100, 100), dtype=np.float32),
            "conf": np.full((100, 100), 0.9, dtype=np.float32),
        }
    }
    for index, y in enumerate((5, 30, 55, 80)):
        maps["trufor_expert"]["map"][y:y + 8, 5:13] = 0.9 - index * 0.05
    candidates = build_candidates(
        maps, 100, 100,
        source_labels={"trufor_expert": "trufor"},
        evidence_ids={"trufor_expert": "E-t"})
    assert len(candidates) == 3
    assert [c["candidate_id"] for c in candidates] == ["c1", "c2", "c3"]


def test_controller_delivers_candidates_to_the_visible_local_evidence(tmp_path):
    path = tmp_path / "candidates.png"
    Image.new("RGB", (128, 128), (20, 40, 60)).save(path)
    fsm = build_pipeline("mock", tools=("probe", "trufor", "pim"),
                         request_mode="deep", last_check=False)
    fsm._mllm = ScriptedMLLM([
        "<planning>\nSuspected Region: none\n</planning>\n"
        "<call_trufor></call_trufor>",
        "<planning>\nSuspected Region: none\n</planning>\n"
        "<call_pim></call_pim>",
        '<reasoning>Both local maps reviewed.</reasoning>\n<verdict>'
        '{"verdict": "Fake", "whole_image_generation": "AI-generated", '
        '"local_manipulation": "Tampered", "suspicious_regions": [], '
        '"certainty": "Medium", "primary_evidence": [], '
        '"synthesis": "Local candidates reviewed.", '
        '"report": "Local candidates reviewed."}</verdict>',
    ])
    fsm._logger = SessionLogger(sft_dir=str(tmp_path / "traces"))
    result = fsm.run(str(path), "Fake")
    by_source = {row["source"]: row for row in result["evidence_chain"]}
    pim = by_source["pim_expert"]
    assert pim["candidate_regions"]
    assert "trufor" in pim["candidate_regions"][0]["sources"]
    visible = EvidenceTokenizer.model_visible(pim)
    assert visible["candidate_regions"][0]["candidate_id"] == "c1"
    assert visible["candidate_regions_note"]
    assert visible["candidate_regions"][0]["bbox_normalized_1000"]
    assert "trufor" in visible["candidate_regions"][0]["per_source"]
    assert "pim" in visible["candidate_regions"][0]["per_source"]
    assert visible["candidate_regions"][0]["per_source"]["pim"]["reliability"] is None
    # §14.176: backend keeps the full overlap dict; the model view carries the
    # compact token-level spatial_evidence instead of repeating overlap here.
    assert pim["candidate_regions"][0]["overlap"]["bbox_normalized_1000"]
    assert "overlap" not in visible["candidate_regions"][0]
    assert visible["spatial_evidence"]["relations"]
    assert "spatial_evidence" in visible["candidate_regions_note"]


def test_candidate_numbers_are_registered_as_delivered_evidence():
    from utils.evidence_ledger import Ledger

    token = {
        "source": "trufor_expert",
        "call_id": "trufor",
        "evidence_id": "E-candidate",
        "evidence_name": "manipulation_anomaly_score",
        "raw_metric": 0.95,
        "strength": 0.95,
        "model_delivered": "slim",
        "candidate_regions": [{
            "candidate_id": "c1",
            "bbox_normalized_1000": [100, 200, 300, 400],
            "rank_score": 0.42,
            "mean_response": 0.9,
            "area_fraction": 0.04,
            "high_response_pixels": 40,
            "reliability": 0.85,
            "per_source": {
                "trufor": {
                    "bbox_normalized_1000": [100, 200, 300, 400],
                    "mean_response": 0.9,
                    "area_fraction": 0.04,
                    "high_response_pixels": 40,
                    "reliability": 0.85,
                },
                "pim": {
                    "bbox_normalized_1000": [150, 220, 280, 380],
                    "mean_response": 0.7,
                    "area_fraction": 0.03,
                    "high_response_pixels": 30,
                    "reliability": None,
                },
            },
            "overlap": {
                "bbox_normalized_1000": [150, 220, 280, 380],
                "area_fraction": 0.02,
                "high_response_pixels": 20,
                "mask_iou": 0.3,
                "trufor_reliability_mean": 0.8,
            },
        }],
    }
    ledger = Ledger.from_session([token], served=["trufor_expert"],
                                 tool_names={"trufor_expert": "trufor"})
    delivered = ledger.measured["trufor_expert"].delivered
    assert delivered["candidate_regions.c1.rank_score"] == 0.42
    assert delivered["candidate_regions.c1.reliability"] == 0.85
    assert delivered["candidate_regions.c1.bbox.ymin"] == 100.0
    assert delivered["candidate_regions.c1.per_source.trufor.mean_response"] == 0.9
    assert delivered["candidate_regions.c1.per_source.pim.area_fraction"] == 0.03
    assert delivered["candidate_regions.c1.overlap.trufor_reliability_mean"] == 0.8
    assert delivered["candidate_regions.c1.overlap.bbox.xmin"] == 220.0
