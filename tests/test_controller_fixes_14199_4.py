"""§14.199.4 NSF-02/NSF-03 controller false-reject regressions.

These tests replay the exact model-facing token values and report wording
from §14.199.3 A2 samples 70706d647efa67fa45d8 and 784c2b3d6420bf6a386a,
plus positive/negative guards for historical performance and cross-expert
attribution.
"""
from __future__ import annotations

from state_machine.evidence_tokenizer import EvidenceTokenizer
from utils.evidence_ledger import Ledger


def _probe(raw=0.975075):
    return {
        "source": "probe_dino_expert",
        "call_id": "probe",
        "evidence_id": "E-probe",
        "evidence_name": "aigi_discriminator_score",
        "status": "measured",
        "raw_metric": raw,
        "strength": raw,
        "threshold": 0.5,
        "measurement_scope": "global",
        "capability": "whole_image_origin",
        "phenomenon": "probe anomaly score",
        "model_delivered": "slim",
    }


def _trufor(raw=0.922634):
    return {
        "source": "trufor_expert",
        "call_id": "trufor",
        "evidence_id": "E-trufor",
        "evidence_name": "manipulation_anomaly_score",
        "status": "measured",
        "raw_metric": raw,
        "threshold": 0.5,
        "measurement_scope": "global",
        "capability": "local_manipulation",
        "phenomenon": "local score",
        "candidate_regions": [{
            "candidate_id": "c1",
            "bbox_normalized_1000": [457, 443, 593, 549],
            "sources": ["trufor"],
            "mean_response": 0.852838,
            "area_fraction": 0.009736,
            "reliability": 0.688073,
            "per_source": {"trufor": {
                "bbox_normalized_1000": [457, 443, 593, 549],
                "mean_response": 0.852838,
                "area_fraction": 0.009736,
                "reliability": 0.688073,
                "evidence_id": "E-trufor",
            }},
        }],
        "model_delivered": "slim",
    }


def _pim():
    return {
        "source": "pim_expert",
        "call_id": "pim",
        "evidence_id": "E-pim",
        "evidence_name": "pim_anomaly_map",
        "status": "measured",
        "score_available": False,
        "measurement_scope": "global",
        "capability": "local_manipulation",
        "candidate_regions": [{
            "candidate_id": "c1",
            "bbox_normalized_1000": [10, 10, 100, 100],
            "sources": ["pim"],
            "mean_response": 0.2,
            "area_fraction": 0.01,
            "per_source": {"pim": {
                "bbox_normalized_1000": [10, 10, 100, 100],
                "mean_response": 0.2,
                "area_fraction": 0.01,
            }},
        }],
        "model_delivered": "slim",
    }


def _ledger(tokens):
    return Ledger.from_session(
        tokens,
        skipped_sources=[],
        served=["probe_dino_expert", "trufor_expert", "pim_expert"],
        system_texts=[],
        tool_names={"probe_dino_expert": "probe",
                    "trufor_expert": "trufor",
                    "pim_expert": "pim"},
        strict_local_aliases=True,
    )


def test_nsf02_accurate_historical_auroc_is_delivered_and_accepted():
    token = _probe()
    # The slim model-visible pack carries measured_performance.auroc.
    visible = EvidenceTokenizer.model_visible(dict(token), request_mode="fast")
    assert visible["score"]["measured_performance"]["auroc"] == 0.986
    ledger = _ledger([token])
    raw = (
        "<reasoning>\n"
        "probe 已测量整图，其 AI 生成类预测概率为 0.9751（高分档），方向为“AI 生成”，"
        "且该模型在本项目验证集上的 AUROC 为 0.986，性能良好。"
        "虽然图像在视觉上自然、无明显局部编辑痕迹，但 probe 的高分已足够支持整图为 AI 生成。"
        "\n</reasoning>\n<verdict>\n"
        '{"verdict": "Fake", "report": "整图AI生成检测得分0.975（高分档）支持为AI生成。"}'
        "\n</verdict>"
    )
    assert ledger.findings(raw) == []


def test_nsf02_wrong_auroc_and_auroc_as_current_score_remain_rejected():
    ledger = _ledger([_probe()])
    wrong = ledger.findings(
        "probe 已测量整图，且该模型在本项目验证集上的 AUROC 为 0.990，性能良好。")
    assert [f["kind"] for f in wrong] == ["fabricated_value"]
    assert wrong[0]["value"] == 0.99

    # 0.986 is historical performance metadata, not this image's score.
    misread = ledger.findings(
        "probe 的图级异常分数为 0.986，表明存在异常。")
    assert [f["kind"] for f in misread] == ["misattributed_field"]
    assert misread[0]["field"] == "measured_performance.auroc" or \
        misread[0].get("why", "").find("measured_performance.auroc") >= 0


def test_nsf03_probe_value_before_later_trufor_clause_is_accepted():
    ledger = _ledger([_probe(0.05526), _trufor()])
    raw = (
        '<reasoning>\nTruFor 图级异常分数为 0.9226。\n</reasoning>\n<verdict>\n'
        '{"verdict": "Real", "report": "整图AI生成概率低（0.055）且局部TruFor无强异常响应，'
        '支持真实拍摄，无编辑痕迹。"}\n</verdict>'
    )
    assert ledger.findings(raw) == []


def test_nsf03_real_cross_expert_misattribution_and_fabrication_rejected():
    ledger = _ledger([_probe(0.05526), _trufor(), _pim()])
    # Explicitly attributing probe's value to TruFor/PIM is still wrong.
    for sentence in (
        "TruFor 的响应为 0.055，说明局部异常弱。",
        "PIM 的平均响应为 0.055，说明局部异常弱。",
    ):
        findings = ledger.findings(sentence)
        assert [f["kind"] for f in findings] == ["misattributed_value"], sentence
        assert findings[0]["value"] == 0.055

    # A genuinely invented value is still caught.
    fake = ledger.findings(
        '"report": "整图AI生成概率低（0.066）且局部TruFor无强异常响应')
    assert [f["kind"] for f in fake] == ["fabricated_value"]
    assert fake[0]["value"] == 0.066
