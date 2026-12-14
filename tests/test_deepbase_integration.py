"""§14.127 integration checks: stable artifact names and candidate crop."""
from __future__ import annotations

from PIL import Image

from state_machine.controller import ForensicStateMachine
from state_machine.evidence_tokenizer import EvidenceTokenizer
from tests.test_deep_local_hint import _Expert, _Scripted, CALL_TRUFOR, DEEP_FAKE
from utils.logger import SessionLogger


def test_visible_artifacts_use_anonymous_logical_paths():
    token = {
        "evidence_id": "E-1",
        "visual_artifacts": [
            "traces/evidence/session_20261212_1/model_anomaly_E-1.png",
            "traces/evidence/session_20261212_1/model_confidence_E-1.png",
        ],
    }
    assert EvidenceTokenizer.visible_artifact_names(
        token["visual_artifacts"], token["evidence_id"]) == [
            "evidence/E-1/anomaly_map.png",
            "evidence/E-1/reliability_map.png"]
    deep = EvidenceTokenizer.model_visible(token, request_mode="deep")
    fast = EvidenceTokenizer.model_visible(token, request_mode="fast")
    assert deep["visual_artifacts"] == [
        "evidence/E-1/anomaly_map.png",
        "evidence/E-1/reliability_map.png"]
    assert fast["visual_artifacts"] == [
        "evidence/E-1/anomaly_map.png",
        "evidence/E-1/reliability_map.png"]
    assert token["artifact_display_map"] == [
        {"actual": token["visual_artifacts"][0],
         "visible": "evidence/E-1/anomaly_map.png"},
        {"actual": token["visual_artifacts"][1],
         "visible": "evidence/E-1/reliability_map.png"},
    ]


def test_unknown_artifact_names_and_duplicate_roles_do_not_leak():
    token = {
        "evidence_id": "E-deadbeef",
        "visual_artifacts": [
            "traces/evidence/session_x/edited_original_midjourney_E-deadbeef.png",
            "traces/evidence/session_x/model_anomaly_map_E-deadbeef.png",
            "traces/evidence/session_x/model_anomaly_map_E-deadbeef.png",
        ],
    }
    visible = EvidenceTokenizer.model_visible(token, request_mode="deep")
    assert visible["visual_artifacts"] == [
        "evidence/E-deadbeef/artifact.png",
        "evidence/E-deadbeef/anomaly_map.png",
        "evidence/E-deadbeef/anomaly_map_2.png",
    ]
    joined = " ".join(visible["visual_artifacts"])
    assert "edited" not in joined and "original" not in joined
    assert "midjourney" not in joined and "session" not in joined


class _CropExpert(_Expert):
    def __init__(self):
        super().__init__("trufor_expert", 0.9, with_map=True)
        self.crop_args = []

    def render_region_artifacts(self, img_bgr, region_pixels=None,
                                region_normalized=None, **kwargs):
        self.crop_args.append((region_pixels, region_normalized))
        return {}, {}


def test_local_visual_crop_is_anchored_on_expert_candidate(tmp_path):
    path = tmp_path / "crop.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    expert = _CropExpert()
    fsm = ForensicStateMachine(
        _Scripted([CALL_TRUFOR, DEEP_FAKE]),
        {"probe_dino_expert": _Expert("probe_dino_expert", 0.2),
         "trufor_expert": expert},
        logger=SessionLogger(sft_dir=str(tmp_path / "traces")),
        request_mode="deep", last_check=False,
    )
    result = fsm.run(str(path), "Fake")
    assert result["final_verdict"]["verdict"] == "Fake"
    assert expert.crop_args == [(None, None)]


def test_display_map_keeps_actual_original_crop_mapping():
    token = {
        "evidence_id": "E-1",
        "visual_artifacts": [
            "traces/x/model_anomaly_map_E-1.png",
            "traces/x/model_confidence_map_E-1.png",
        ],
        "artifact_display_map": [
            {"actual": "traces/x/model_original_crop_E-1.png",
             "visible": "evidence/E-1/original_crop.png"},
            {"actual": "traces/x/model_anomaly_map_E-1.png",
             "visible": "evidence/E-1/anomaly_map.png"},
            {"actual": "traces/x/model_confidence_map_E-1.png",
             "visible": "evidence/E-1/reliability_map.png"},
        ],
    }
    EvidenceTokenizer.model_visible(token, request_mode="deep")
    assert token["artifact_display_map"] == [
        {"actual": "traces/x/model_original_crop_E-1.png",
         "visible": "evidence/E-1/original_crop.png"},
        {"actual": "traces/x/model_anomaly_map_E-1.png",
         "visible": "evidence/E-1/anomaly_map.png"},
        {"actual": "traces/x/model_confidence_map_E-1.png",
         "visible": "evidence/E-1/reliability_map.png"},
    ]
