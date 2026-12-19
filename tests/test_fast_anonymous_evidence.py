"""§14.133: fast mode shares anonymous evidence paths with deep mode.

Path text is the only thing that changes in fast mode.  The delivered images,
tool score/reading/candidates, crop arguments and fast/deep policy switches
must stay unchanged.
"""
from __future__ import annotations

import json
from collections import OrderedDict

import numpy as np
from PIL import Image

from experts.base import BaseExpert, ExpertResult
from state_machine.controller import ForensicStateMachine
from state_machine.evidence_tokenizer import EvidenceTokenizer
from utils.coordinate_transformer import CoordinateTransformer
from utils.logger import SessionLogger


class _Scripted:
    def __init__(self, responses):
        self._responses = list(responses)
        self._index = 0

    def generate(self, image_path, history):
        value = self._responses[min(self._index, len(self._responses) - 1)]
        self._index += 1
        return value

    def reset(self):
        self._index = 0

    @property
    def name(self):
        return "scripted"

    @property
    def mode(self):
        return "scripted"


class _FastCropExpert(BaseExpert):
    counter_explanation = ""

    def __init__(self):
        self.source_name = "trufor_expert"
        self.evidence_name = "mock_score"
        self.score = 0.9
        self.crop_args = []
        self.rendered = OrderedDict([
            ("original_crop", np.full((8, 8, 3), 11, dtype=np.uint8)),
            ("anomaly_map", np.full((8, 8, 3), 22, dtype=np.uint8)),
            ("confidence_map", np.full((8, 8, 3), 33, dtype=np.uint8)),
        ])
        anomaly = np.zeros((64, 64), dtype=np.float32)
        anomaly[20:40, 20:40] = self.score
        self._map = anomaly
        self._conf = np.full((64, 64), 0.8, dtype=np.float32)

    def analyze(self, img_patch):
        return ExpertResult(
            evidence_name=self.evidence_name,
            region="full_image",
            phenomenon=f"mock score {self.score:.2f}.",
            reasoning="deterministic mock.",
            strength=self.score,
            source=self.source_name,
            support="AI-generated",
            interpretation_text="mock.",
            raw_metric=self.score,
        )

    def delivered_maps(self):
        return {"map": self._map, "conf": self._conf}

    def render_region_artifacts(self, img_bgr, region_pixels=None,
                                region_normalized=None, **kwargs):
        self.crop_args.append((region_pixels, region_normalized))
        layout = {
            name: {
                "title": name,
                "region_source": ("model_bbox" if region_normalized is not None
                                  else "anomaly_region"),
                "region_normalized_1000": region_normalized,
            }
            for name in self.rendered
        }
        return dict(self.rendered), layout


class _ProbeExpert(_FastCropExpert):
    def __init__(self):
        super().__init__()
        self.source_name = "probe_dino_expert"
        self.evidence_name = "aigi_discriminator_score"
        self.score = 0.2


CALL_TRUFOR_BBOX = (
    "<planning>\nSuspected Region: [100,200,300,400]\n"
    "Visual Observation: test\nSuspected Anomalies: none\n"
    "Tool Target & Hypothesis: trufor\n</planning>\n"
    "<call_trufor>[100,200,300,400]</call_trufor>")
FAST_VERDICT = (
    "<reasoning>局部高分支持伪造。</reasoning>\n"
    '<verdict>{"verdict": "Fake", "report": "局部分数支持伪造。"}</verdict>')


def test_fast_and_deep_use_identical_anonymous_paths_and_keep_mapping():
    actual = [
        "traces/evidence/session_20261214_120000_edited_midjourney_authentic/"
        "model_original_crop_E-abcdef0123.png",
        "traces/evidence/session_20261214_120000_edited_midjourney_authentic/"
        "model_anomaly_map_E-abcdef0123.png",
        "traces/evidence/session_20261214_120000_edited_midjourney_authentic/"
        "model_confidence_map_E-abcdef0123.png",
    ]
    expected = [
        "evidence/E-abcdef0123/original_crop.png",
        "evidence/E-abcdef0123/anomaly_map.png",
        "evidence/E-abcdef0123/reliability_map.png",
    ]
    fast_token = {"evidence_id": "E-abcdef0123", "visual_artifacts": list(actual)}
    deep_token = {"evidence_id": "E-abcdef0123", "visual_artifacts": list(actual)}
    fast = EvidenceTokenizer.model_visible(fast_token, request_mode="fast")
    deep = EvidenceTokenizer.model_visible(deep_token, request_mode="deep")
    assert fast["visual_artifacts"] == expected
    assert deep["visual_artifacts"] == expected
    assert fast_token["visual_artifacts"] == actual
    assert fast_token["artifact_display_map"] == [
        {"actual": actual[0], "visible": expected[0]},
        {"actual": actual[1], "visible": expected[1]},
        {"actual": actual[2], "visible": expected[2]},
    ]
    assert deep_token["artifact_display_map"] == fast_token["artifact_display_map"]
    joined = " ".join(fast["visual_artifacts"])
    for marker in ("session", "edited", "midjourney", "authentic", "traces/evidence"):
        assert marker not in joined


def test_fast_flow_keeps_images_scores_candidates_and_crop_unchanged(tmp_path,
                                                                     monkeypatch):
    path = tmp_path / "edited_midjourney_authentic.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    expert = _FastCropExpert()
    probe = _ProbeExpert()
    logger = SessionLogger(sft_dir=str(tmp_path / "traces"))
    fsm = ForensicStateMachine(
        _Scripted([CALL_TRUFOR_BBOX, FAST_VERDICT]),
        {"probe_dino_expert": probe, "trufor_expert": expert},
        logger=logger, request_mode="fast", last_check=False,
        candidate_exclusion=False)
    saved = OrderedDict()

    def fake_save(image, evidence_id, name):
        rel = ("traces/evidence/session_20261214_120000_edited_midjourney_authentic/"
               f"{name}_{evidence_id}.png")
        saved[rel] = image
        return rel

    monkeypatch.setattr(fsm, "_save_artifact", fake_save)
    result = fsm.run(str(path), "Fake")

    expected_abs = CoordinateTransformer.transform(
        [100, 200, 300, 400], 64, 64)["region_pixels"]
    assert expert.crop_args == [(expected_abs, [100, 200, 300, 400])]
    assert list(saved.values())[1:] == list(expert.rendered.values())

    token = result["evidence_chain"][0]
    assert token["raw_metric"] == 0.9
    model_actual = list(saved.keys())[1:]
    assert token["visual_artifacts"] == model_actual[1:]
    mapping = token["artifact_display_map"]
    assert len(mapping) == 3
    assert [m["visible"] for m in mapping] == [
        f"evidence/{token['evidence_id']}/original_crop.png",
        f"evidence/{token['evidence_id']}/anomaly_map.png",
        f"evidence/{token['evidence_id']}/reliability_map.png",
    ]
    assert all(m["actual"] == actual for m, actual in zip(mapping, model_actual))

    evidence_messages = []
    for turn in result["conversation"]:
        if turn.get("from") != "user":
            continue
        value = (turn.get("value") or "").strip()
        if not value.startswith("{"):
            continue
        pack = json.loads(value)
        if "evidence_id" in pack:
            evidence_messages.append((pack, turn))
    assert len(evidence_messages) == 1
    pack, turn = evidence_messages[0]
    assert pack["score"]["value"] == 0.9
    assert pack["measurement"] == "mock_score"
    assert pack["candidate_regions"]
    assert pack["visual_artifacts"] == [
        f"evidence/{token['evidence_id']}/anomaly_map.png",
        f"evidence/{token['evidence_id']}/reliability_map.png",
    ]
    assert turn["image_paths"] == model_actual
    for marker in ("session_2026", "edited_midjourney", "traces/evidence"):
        assert marker not in " ".join(pack["visual_artifacts"])
    text = json.dumps(pack, ensure_ascii=False)
    assert "edited_midjourney" not in text
    assert "session_2026" not in text


def test_fast_and_deep_keep_their_own_candidate_contracts():
    token = {
        "evidence_id": "E-test",
        "evidence_name": "manipulation_anomaly_score",
        "source": "trufor_expert",
        "call_id": "trufor",
        "capability": "local_manipulation",
        "status": "measured",
        "measurement_scope": "global",
        "raw_metric": 0.73,
        "threshold": 0.5,
        "phenomenon": "local score",
        "visual_artifacts": [
            "traces/evidence/session_20261214_120000_edited/model_anomaly_map_E-test.png",
            "traces/evidence/session_20261214_120000_edited/model_confidence_map_E-test.png",
        ],
        "candidate_regions": [{
            "candidate_id": "c1",
            "bbox_normalized_1000": [900, 900, 1000, 1000],
            "sources": ["trufor", "pim"],
            "mean_response": 0.88,
            "area_fraction": 0.008,
            "reliability": 0.35,
            "per_source": {
                "trufor": {"bbox_normalized_1000": [900, 900, 1000, 1000],
                           "mean_response": 0.88, "area_fraction": 0.008,
                           "reliability": 0.35, "evidence_id": "E-trufor"},
                "pim": {"bbox_normalized_1000": [900, 900, 1000, 1000],
                        "mean_response": 0.88, "area_fraction": 0.008,
                        "reliability": None, "evidence_id": "E-pim"},
            },
            "overlap": {"mask_iou": 0.5,
                        "bbox_normalized_1000": [900, 900, 1000, 1000]},
        }],
    }
    import copy
    fast = EvidenceTokenizer.model_visible(copy.deepcopy(token), request_mode="fast")
    deep = EvidenceTokenizer.model_visible(copy.deepcopy(token), request_mode="deep")
    assert fast["visual_artifacts"] == deep["visual_artifacts"] == [
        "evidence/E-test/anomaly_map.png",
        "evidence/E-test/reliability_map.png",
    ]
    assert "own_evidence" not in fast["candidate_regions"][0]
    assert deep["candidate_regions"][0]["own_evidence"] is True
    assert fast["score"]["value"] == deep["score"]["value"] == 0.73
    # §14.151 adds a deep-only interpretation reminder after the shared
    # artifact meaning; fast mode wording stays unchanged.
    assert deep["artifact_meaning"].startswith(fast["artifact_meaning"])
    assert "Deep interpretation:" not in fast["artifact_meaning"]
    assert "natural appearance/no seam is not counter-evidence" in deep["artifact_meaning"]
    assert "PIM non-confirmation does not negate reliable TruFor evidence" in deep["artifact_meaning"]
