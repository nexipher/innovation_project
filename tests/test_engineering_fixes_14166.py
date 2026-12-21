"""§14.166 AD-1: comma-clause subject/candidate binding and legal rule thresholds."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from utils.evidence_ledger import Ledger

pytestmark = pytest.mark.core

ROOT = Path(__file__).resolve().parent.parent
EB016 = ROOT / (
    "sft_data/inference_acceleration_14164_20261221/C1/traces/"
    "forensic_sft_session_20261221_144837_eb_gen_016_letter_style_real__edited.json")
MNW0814 = ROOT / (
    "sft_data/inference_acceleration_14165_20261221/C1/batch1/traces/"
    "forensic_sft_session_20261221_192807_0814.json")
SD15 = ROOT / (
    "sft_data/inference_acceleration_14165_20261221/C1/batch1/traces/"
    "forensic_sft_session_20261221_192432_836_sdv5_00039.json")


def _load_ledger(path: Path) -> Ledger:
    trace = json.loads(path.read_text(encoding="utf-8"))
    return Ledger.from_session(trace["evidence_chain"])


def _trufor_token():
    return {
        "source": "trufor_expert", "evidence_id": "E-T",
        "raw_metric": 0.799165, "strength": 0.7992, "threshold": 0.5,
        "measurement_scope": "global",
        "candidate_regions": [
            {"candidate_id": "c1", "bbox_normalized_1000": [332, 719, 562, 1000],
             "mean_response": 0.764921, "reliability": 0.506903,
             "area_fraction": 0.04317, "high_response_pixels": 45267},
            {"candidate_id": "c2", "bbox_normalized_1000": [361, 477, 588, 674],
             "mean_response": 0.785617, "reliability": 0.431907,
             "area_fraction": 0.032709, "high_response_pixels": 34298},
            {"candidate_id": "c3", "bbox_normalized_1000": [373, 0, 561, 218],
             "mean_response": 0.752913, "reliability": 0.471747,
             "area_fraction": 0.029657, "high_response_pixels": 31098},
        ],
    }


def _probe_token():
    return {
        "source": "probe_dino_expert", "evidence_id": "E-P",
        "raw_metric": 0.250332, "strength": 0.2503,
        "measurement_scope": "global",
    }


def test_ad1_eb016_report_and_region_reason_clauses_bind_to_trufor():
    ledger = _load_ledger(EB016)
    # Historical §14.164 AD-1 sentences: the parenthetical TruFor mention is not
    # its own claim clause, and 0.75 is the legal strong-response threshold.
    report = (
        "整图 AI 生成嫌疑被减弱（PROBE 分数 0.2503），但局部编辑证据明确"
        "（TruFor 响应 0.765，同区可靠性 0.507，原图内容支持编辑，"
        "且图级异常分数 0.7992，另有两个响应高于 0.75 的候选），"
        "故整体为 Fake，局部为 Tampered。")
    reason = (
        "此外，TruFor 图级异常分数 0.7992（图级异常信号明显），"
        "且另有两个自有候选 c2、c3 响应均高于 0.75，进一步支持局部编辑。")
    assert ledger.findings(report) == []
    assert ledger.findings(reason) == []


def test_ad1_mnw0814_candidate_list_and_strong_threshold_clauses_pass():
    ledger = _load_ledger(MNW0814)
    for sentence in (
            "TruFor 返回的局部篡改分数为 0.0401（弱异常），其三个候选"
            "（c1、c2、c3）均未达强候选标准（响应未达 0.75 或可靠性未达 0.60）。",
            "TruFor 返回的三个候选（c1、c2、c3）均未达到强候选标准"
            "（响应未达 0.75 或可靠性未达 0.60），且其响应区域位于建筑灯光、"
            "背景或水面倒影区域。"):
        assert ledger.findings(sentence) == [], sentence


def test_ad1_sd15_parenthetical_trufor_subject_binds_later_response():
    ledger = _load_ledger(SD15)
    sentence = (
        "PROBE 已支持整体 Fake（分数 0.99997，高档），局部工具 trufor 已测量，"
        "其返回的候选 c1（bbox [219, 486, 301, 713]）为强响应"
        "（区域响应 0.776，同区可靠性 0.650），且该区域位于镜框与镜片连接处。")
    assert ledger.findings(sentence) == []


def test_ad1_real_fabrication_and_wrong_expert_counterexamples_still_fire():
    ledger = Ledger.from_session(
        [_probe_token(), _trufor_token()],
        served=["probe_dino_expert", "trufor_expert"])
    wrong = ledger.findings("PROBE 的图级异常分数为 0.7992。")
    assert [f["kind"] for f in wrong] == ["misattributed_value"]
    assert wrong[0]["source"] == "trufor_expert"
    assert wrong[0]["field"] == "raw_metric"

    fab = ledger.findings("TruFor 的图级异常分数为 0.7999。")
    assert [f["kind"] for f in fab] == ["fabricated_value"]

    fab_local = ledger.findings("TruFor 的 c1 响应为 0.99。")
    assert [f["kind"] for f in fab_local] == ["fabricated_value"]

    # A legal threshold in an assignment/comparison must not let a real wrong
    # candidate value hide behind c1's rounded response or the 0.75 rule edge.
    wrong_cand = ledger.findings("TruFor 的 c3 响应为 0.765。")
    assert [f["kind"] for f in wrong_cand] == ["misattributed_value"]
    assert "c3" in wrong_cand[0]["why"]


def test_ad1_comparison_against_illegal_bound_is_still_checked():
    ledger = Ledger.from_session(
        [_probe_token(), _trufor_token()],
        served=["probe_dino_expert", "trufor_expert"])
    bad = ledger.findings(
        "TruFor 的候选（c1、c2、c3）响应均未达 0.53，"
        "强候选标准要求响应≥0.75 且可靠性≥0.60。")
    kinds = {(f["kind"], f.get("value")) for f in bad}
    assert ("fabricated_value", 0.53) in kinds
    assert not any(k == "unsupported_rule_threshold" and v in (0.75, 0.60)
                   for k, v in kinds)
    # A non-legal comparator bound in the same clause is still a defect
    # (unsupported_rule_threshold), never silently exempted as a legal edge.
    same_clause = ledger.findings(
        "TruFor 返回的候选（c1、c2、c3）均未达强候选标准"
        "（响应未达 0.53 或可靠性未达 0.60）。")
    assert any(f.get("value") == 0.53 and f["severity"] == "defect"
               for f in same_clause)
    assert not any(f.get("value") == 0.60 and f["severity"] == "defect"
                   for f in same_clause)
