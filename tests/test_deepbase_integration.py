"""§14.127 integration checks: stable artifact names and candidate crop."""
from __future__ import annotations

from PIL import Image

from state_machine.controller import ForensicStateMachine
from state_machine.evidence_tokenizer import EvidenceTokenizer
from tests.test_deep_local_hint import _Expert, _Scripted, CALL_TRUFOR, DEEP_FAKE
from utils.logger import SessionLogger


def test_visible_artifacts_use_stable_basenames():
    token = {"visual_artifacts": [
        "traces/evidence/session_20261212_1/model_anomaly_E-1.png",
        "traces/evidence/session_20261212_1/model_confidence_E-1.png",
    ]}
    assert EvidenceTokenizer.visible_artifact_names(
        token["visual_artifacts"]) == [
            "model_anomaly_E-1.png", "model_confidence_E-1.png"]
    deep = EvidenceTokenizer.model_visible(token, request_mode="deep")
    fast = EvidenceTokenizer.model_visible(token, request_mode="fast")
    assert deep["visual_artifacts"] == [
        "model_anomaly_E-1.png", "model_confidence_E-1.png"]
    assert fast["visual_artifacts"] == token["visual_artifacts"]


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
