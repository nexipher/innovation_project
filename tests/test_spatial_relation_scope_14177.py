"""§14.177 spatial relation note scope and mixed-relation regression tests."""
from __future__ import annotations

import copy
import tempfile
from pathlib import Path

from PIL import Image

from state_machine.controller import (
    ForensicStateMachine, _spatial_relation_note_hint,
)
from state_machine.spatial_relations import format_spatial_evidence_compact
from state_machine.synthesis_report import prepare_independent_synthesis
from utils.evidence_ledger import Ledger


def _rel(tc, pc, rtype, *, containment=None, merged=False, iou=None):
    iou = (0.0 if rtype == "disjoint" else 0.02) if iou is None else iou
    return {
        "trufor_candidate_id": tc,
        "pim_candidate_id": pc,
        "spatial_relation": rtype,
        "containment": containment,
        "merged_by_existing_rule": merged,
        "merged_candidate_id": tc if merged else None,
        "mask_iou": iou,
        "trufor_covered_by_pim": 0.0 if rtype == "disjoint" else 0.504231,
        "pim_covered_by_trufor": 0.0 if rtype == "disjoint" else 0.019016,
        "pim_in_trufor_mask": {
            "mean_response": 0.494751, "peak_response": 0.537255,
            "high_response_fraction": 0.511283,
            "trufor_reliability_mean": 0.517178,
        },
        "trufor_in_pim_mask": {
            "mean_response": 0.0877, "peak_response": 0.687,
            "high_response_fraction": 0.019, "reliability_mean": 0.926,
        },
    }


BB29_RELS = [
    _rel("c1", "c4", "disjoint"),
    _rel("c1", "c5", "disjoint"),
    _rel("c2", "c4", "disjoint"),
    _rel("c2", "c5", "partial_overlap", iou=0.018667),
    _rel("c3", "c4", "disjoint"),
    _rel("c3", "c5", "disjoint"),
]
ALL_DISJOINT_RELS = [
    _rel(tc, pc, "disjoint")
    for tc in ("c1", "c2", "c3") for pc in ("c4", "c5")
]
CONTAINMENT_RELS = [
    _rel("c1", "c4", "containment", containment="pim_contains_trufor"),
    _rel("c2", "c4", "containment", containment="pim_contains_trufor"),
    _rel("c3", "c4", "containment", containment="pim_contains_trufor"),
]
OVERLAP_RELS = [
    _rel("c1", "c1", "overlap", merged=True, iou=0.637795),
    _rel("c2", "c1", "disjoint"),
    _rel("c3", "c1", "disjoint"),
]


def _cand(cid, source, bbox, mean, reliability=None):
    per = {
        "bbox_normalized_1000": bbox,
        "mean_response": mean,
        "area_fraction": 0.01,
        "high_response_pixels": 10,
        "reliability": reliability,
        "reliability_source": source if reliability is not None else None,
    }
    return {
        "candidate_id": cid,
        "bbox_normalized_1000": bbox,
        "sources": [source],
        "rank_score": 1.0,
        "mean_response": mean,
        "area_fraction": 0.01,
        "high_response_pixels": 10,
        "reliability": reliability,
        "reliability_source": source if reliability is not None else None,
        "aligned_evidence": [{
            "expert": source, "evidence_id": f"E-{source}", "panels": "map",
        }],
        "per_source": {source: dict(per)},
    }


def _token(source, eid, candidates, relations=None):
    token = {
        "source": f"{source}_expert",
        "call_id": source,
        "capability": "local_manipulation",
        "evidence_id": eid,
        "evidence_name": (
            "manipulation_anomaly_score"
            if source == "trufor" else "manipulation_probability_map"),
        "status": "measured",
        "measurement_scope": "global",
        "raw_metric": 0.3 if source == "trufor" else None,
        "strength": 0.3,
        "threshold": 0.5,
        "model_delivered": "slim",
        "candidate_regions": candidates,
    }
    if source == "pim":
        token["score_available"] = False
    if relations is not None:
        token["candidate_spatial_relations"] = relations
        token["candidate_spatial_relation_basis"] = "actual_response_mask"
    return token


def _fsm():
    fsm = object.__new__(ForensicStateMachine)
    fsm._call_by_source = {
        "trufor_expert": "trufor", "pim_expert": "pim",
    }
    fsm._capabilities = {}
    fsm._tool_id = lambda source: fsm._call_by_source.get(source, source)
    fsm._capability_key = lambda source: "local_manipulation"
    return fsm


def _bb29_chain():
    tru = _token("trufor", "E-t", [
        _cand("c1", "trufor", [10, 10, 20, 20], 0.741, 0.31),
        _cand("c2", "trufor", [30, 30, 40, 40], 0.58, 0.517),
        _cand("c3", "trufor", [50, 50, 60, 60], 0.597, 0.571),
    ])
    pim = _token("pim", "E-p", [
        _cand("c4", "pim", [100, 100, 500, 500], 0.802),
        _cand("c5", "pim", [200, 200, 300, 300], 0.595),
    ], BB29_RELS)
    return tru, pim


def test_main_candidate_disjoint_with_secondary_partial_is_scoped():
    hint = _spatial_relation_note_hint(
        BB29_RELS, current_expert="pim", main_candidate_id="c4")
    assert "PIM 主候选 c4" in hint
    assert "TruFor 各候选（c1/c2/c3）" in hint
    assert "均无实际掩码交集" in hint
    assert "PIM c5 与 TruFor c2" in hint
    assert "partial_overlap" in hint
    assert "spatial_evidence" in hint
    assert "本组跨专家实际掩码无交集" not in hint
    assert "全部跨专家候选对均为实际掩码无交集" not in hint
    for value in ("0.018", "0.019", "50.4", "1.9"):
        assert value not in hint


def test_all_disjoint_wording_only_when_every_pair_disjoint():
    all_hint = _spatial_relation_note_hint(
        ALL_DISJOINT_RELS, current_expert="pim", main_candidate_id="c4")
    assert "本次全部跨专家候选对均为实际掩码无交集" in all_hint
    assert "PIM 主候选 c4" in all_hint
    assert "不能写成同区印证" in all_hint
    mixed_hint = _spatial_relation_note_hint(
        BB29_RELS, current_expert="pim", main_candidate_id="c4")
    assert "本次全部跨专家候选对均为实际掩码无交集" not in mixed_hint
    # Generic (no main scope) still never calls a mixed list all disjoint.
    generic_mixed = _spatial_relation_note_hint(BB29_RELS)
    assert "本次全部跨专家候选对均为实际掩码无交集" not in generic_mixed
    assert "partial_overlap" in generic_mixed
    generic_all = _spatial_relation_note_hint(ALL_DISJOINT_RELS)
    assert "本次全部跨专家候选对均为实际掩码无交集" in generic_all


def test_containment_lists_all_three_peers_and_scopes_main():
    hint = _spatial_relation_note_hint(
        CONTAINMENT_RELS, current_expert="pim", main_candidate_id="c4")
    assert "PIM 主候选 c4" in hint
    assert "TruFor 各候选（c1/c2/c3）" in hint
    assert "空间包含关系" in hint
    assert "containment" in hint
    assert "spatial_evidence" in hint
    assert "0.005" not in hint
    assert "全部跨专家候选对均为实际掩码无交集" not in hint


def test_normal_overlap_scope_and_disjoint_peers():
    hint = _spatial_relation_note_hint(
        OVERLAP_RELS, current_expert="pim", main_candidate_id="c1")
    assert "PIM 主候选 c1 与 TruFor c1" in hint
    assert "overlap" in hint
    assert "两位专家的自有热区实际相交" in hint
    assert "mask IoU" in hint
    assert "PIM 主候选 c1 与 TruFor 各候选（c2/c3）无实际掩码交集" in hint
    assert "全部跨专家候选对均为实际掩码无交集" not in hint


def test_deep_note_bb29_scopes_main_and_secondary():
    tru, pim = _bb29_chain()
    note = _fsm()._deep_local_evidence_note([tru, pim], "pim_expert")["note"]
    assert "PIM 主候选 c4" in note
    assert "TruFor 各候选（c1/c2/c3）均无实际掩码交集" in note
    assert "PIM c5 与 TruFor c2 存在部分交叠（partial_overlap）" in note
    assert "本组跨专家实际掩码无交集" not in note
    assert "全部跨专家候选对均为实际掩码无交集" not in note
    assert "0.018" not in note and "50.4" not in note
    assert "未合并不等于无交集" in note


def test_reverse_order_pim_then_trufor_scoped_and_mixed_relations():
    pim_first = _token("pim", "E-p", [
        _cand("c4", "pim", [100, 100, 500, 500], 0.802),
        _cand("c5", "pim", [200, 200, 300, 300], 0.595),
    ])
    tru_second = _token("trufor", "E-t", [
        _cand("c2", "trufor", [30, 30, 40, 40], 0.90, 0.80),
        _cand("c1", "trufor", [10, 10, 20, 20], 0.741, 0.31),
        _cand("c3", "trufor", [50, 50, 60, 60], 0.597, 0.571),
    ], BB29_RELS)
    fsm = _fsm()
    note = fsm._deep_local_evidence_note(
        [pim_first, tru_second], "trufor_expert")["note"]
    assert "TruFor 主候选 c2" in note
    assert "PIM c5" in note and "partial_overlap" in note
    assert "PIM c4" in note and "disjoint" in note
    assert "全部跨专家候选对均为实际掩码无交集" not in note
    fast = fsm._fast_local_evidence_note(
        [pim_first, tru_second], "trufor_expert")["note"]
    assert "TruFor 主候选 c2" in fast
    assert "PIM c5" in fast and "partial_overlap" in fast
    assert "全部跨专家候选对均为实际掩码无交集" not in fast


def test_fast_note_bb29_scopes_main_and_secondary():
    _, pim = _bb29_chain()
    fast = _fsm()._fast_local_evidence_note([pim], "pim_expert")["note"]
    assert "PIM 主候选 c4" in fast
    assert "TruFor 各候选（c1/c2/c3）均无实际掩码交集" in fast
    assert "PIM c5 与 TruFor c2 存在部分交叠（partial_overlap）" in fast
    assert "本组跨专家实际掩码无交集" not in fast
    assert "全部跨专家候选对均为实际掩码无交集" not in fast
    assert "spatial_evidence" in fast


def test_synthesis_and_ledger_scope_do_not_claim_all_disjoint_for_mixed():
    tru, pim = _bb29_chain()
    compact = format_spatial_evidence_compact(BB29_RELS)
    assert any("TruFor c2 ⋂ PIM c5" in line
               and "partial_overlap" in line
               for line in compact["relations"])
    assert "TruFor c1/c2/c3 – PIM c4" in compact["disjoint"]
    assert "全部跨专家候选对" not in str(compact)
    ledger = Ledger.from_session(
        [tru, pim], served=["trufor_expert", "pim_expert"],
        tool_names={"trufor_expert": "trufor", "pim_expert": "pim"})
    summary = ledger.summary()
    assert "已投递 token 的 spatial_evidence" in summary
    assert "本组跨专家实际掩码无交集" not in summary
    assert "全部跨专家候选对均为实际掩码无交集" not in summary
    tmp = tempfile.mkdtemp()
    image_path = Path(tmp) / "x.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(image_path)
    verdict = {
        "verdict": "Real", "local_manipulation": "Not tampered",
        "certainty": "Medium", "report": "局部检测有限。",
        "suspicious_regions": [],
    }
    served = [
        {"source": "trufor_expert", "tool": "trufor",
         "capability": "local_manipulation"},
        {"source": "pim_expert", "tool": "pim",
         "capability": "local_manipulation"},
    ]
    res = prepare_independent_synthesis(
        verdict, "<reasoning>证据有限。</reasoning>", [tru, pim],
        str(image_path), served,
        measured_sources={"trufor_expert": "E-t", "pim_expert": "E-p"})
    ctx = res["context_text"]
    assert "TruFor c2 ⋂ PIM c5" in ctx and "partial_overlap" in ctx
    assert "实际掩码无交集（disjoint）：" in ctx
    assert "全部跨专家候选对均为实际掩码无交集" not in ctx
    assert res.get("spatial_relation_count") == 6
