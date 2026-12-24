"""§14.197 shared TruFor/PIM evidence semantics and prompt regressions.

These tests pin the model-facing changes: three distinct TruFor metric roles,
five band directions, local adoption without requiring visible traces,
autonomous PIM review, conditional closing wording, no invented second expert
and no sample/dataset/GT special-casing.  They exercise the actual rendered
system prompt and a real cached historical token, not only helper strings.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
from PIL import Image

from experts.base import BaseExpert, ExpertResult
from mllm.evidence_semantics import (
    ACTION_CLOSING_EN,
    LOCAL_ADOPTION_EN,
    PIM_REVIEW_EN,
    TRUFOR_METRIC_SEMANTICS_EN,
)
from mllm.message_builder import (
    build_forensic_prompt,
    build_messages,
    INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT,
)
from state_machine.controller import ForensicStateMachine
from state_machine.evidence_tokenizer import (
    EvidenceTokenizer,
    local_response_band,
    reliability_band,
    trufor_score_band,
    trufor_score_band_meaning,
)
from utils.logger import SessionLogger

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ("probe", "trufor", "pim")


def _trufor_token(raw: float = 0.86, mean: float = 0.84, rel: float = 0.41):
    return {
        "evidence_id": "E-trufor-14197",
        "evidence_name": "manipulation_anomaly_score",
        "source": "trufor_expert",
        "call_id": "trufor",
        "capability": "local_manipulation",
        "status": "measured",
        "measurement_scope": "global",
        "phenomenon": (
            f"局部篡改检测分数 {raw:.4f}（外部判别器的原始输出，未经本地校准）。"
            "输入预处理：原图直接前向。输出 map/conf/score。"),
        "raw_metric": raw,
        "threshold": 0.5,
        "candidate_regions": [{
            "candidate_id": "c1",
            "bbox_normalized_1000": [120, 240, 420, 600],
            "sources": ["trufor"],
            "mean_response": mean,
            "area_fraction": 0.08,
            "reliability": rel,
            "reliability_source": "trufor",
            "per_source": {"trufor": {
                "bbox_normalized_1000": [120, 240, 420, 600],
                "mean_response": mean,
                "area_fraction": 0.08,
                "reliability": rel,
                "evidence_id": "E-trufor-14197",
            }},
        }],
    }


def _pim_token(mean: float = 0.84):
    return {
        "evidence_id": "E-pim-14197",
        "evidence_name": "pim_local_anomaly",
        "source": "pim_expert",
        "call_id": "pim",
        "capability": "local_manipulation",
        "status": "measured",
        "measurement_scope": "global",
        "raw_metric": None,
        "score_available": False,
        "phenomenon": "PIM 局部异常热图：高响应面积 0.06，峰值 0.93；该工具没有图级分数。",
        "candidate_regions": [{
            "candidate_id": "c2",
            "bbox_normalized_1000": [300, 300, 700, 700],
            "sources": ["pim"],
            "mean_response": mean,
            "area_fraction": 0.06,
            "reliability": None,
            "reliability_source": None,
            "per_source": {"pim": {
                "bbox_normalized_1000": [300, 300, 700, 700],
                "mean_response": mean,
                "area_fraction": 0.06,
                "reliability": None,
                "evidence_id": "E-pim-14197",
            }},
        }],
    }


def test_trufor_five_bands_keep_existing_labels_and_add_direction():
    assert trufor_score_band(0.19) == "图级异常信号很弱"
    assert trufor_score_band(0.2) == "图级异常信号偏弱"
    assert trufor_score_band(0.4) == "接近图级判别阈值"
    assert trufor_score_band(0.6) == "图级异常信号明显"
    assert trufor_score_band(0.8) == "图级异常信号很强"
    meanings = [trufor_score_band_meaning(v) for v in (0.1, 0.3, 0.5, 0.7, 0.9)]
    assert all(meanings)
    assert "不排除" in meanings[0] and "减弱" in meanings[0]
    assert "结合具体候选" in meanings[1]
    assert "单凭该分数难以确定" in meanings[2]
    assert "结合区域响应" in meanings[3]
    assert "肉眼未发现明显异常不能单独否定" in meanings[4]


def test_three_metric_roles_are_distinct_and_not_mixed():
    for mode in ("fast", "deep"):
        visible = EvidenceTokenizer.model_visible(
            _trufor_token(raw=0.86, mean=0.84, rel=0.41), request_mode=mode)
        assert visible["score"]["value"] == 0.86
        assert visible["score"]["band_note"] == "图级异常信号很强"
        assert "图级分数" in visible["reading"]
        assert "不定位编辑区域" in visible["reading"]
        assert "不等同于整图" in visible["reading"]
        cand = visible["candidate_regions"][0]
        assert cand["mean_response"] == 0.84
        assert cand["reliability"] == 0.41
        assert cand["mean_response"] == visible["score"]["value"] - 0.02
        assert local_response_band(0.84) == "区域响应明显"
        assert reliability_band(0.41) == "中等"
        assert cand.get("strong_candidate") is False if mode == "deep" else True
    # PIM has no image-level score, no reliability, no invented fields.
    pim = EvidenceTokenizer.model_visible(_pim_token(), request_mode="deep")
    assert pim["score"]["score_available"] is False
    assert "NO image-level score" in pim["reading"]
    assert "NO reliability score" in pim["reading"]
    assert pim["candidate_regions"][0].get("reliability") is None
    assert "reliability_band" not in pim["candidate_regions"][0]["per_source"]["pim"]


def test_high_response_lower_reliability_is_not_defined_as_invalid():
    visible = EvidenceTokenizer.model_visible(
        _trufor_token(raw=0.79, mean=0.84, rel=0.41), request_mode="deep")
    assert "below 0.60" in visible["reading"]
    assert "must be combined" in visible["reading"]
    assert "not rejected solely because reliability is below 0.60" in visible["reading"]
    assert "never multiplied" in visible["reading"]


def test_low_image_score_does_not_exclude_local_edit_in_prompt_and_token():
    for mode in ("fast", "deep"):
        prompt = build_forensic_prompt(TOOLS, request_mode=mode)
        low = prompt.lower()
        assert "low image score does not automatically negate a content-specific high-response region" in low
        assert "cannot rule out local editing" in low
        assert "low score" in low
    visible = EvidenceTokenizer.model_visible(
        _trufor_token(raw=0.17, mean=0.86, rel=0.72), request_mode="deep")
    assert "图级异常信号很弱" in visible["reading"]
    assert "不排除" in visible["reading"]
    assert visible["candidate_regions"][0]["mean_response"] == 0.86


def test_strong_prompt_allows_tampered_without_visible_trace_or_method():
    for mode in ("fast", "deep"):
        prompt = build_forensic_prompt(TOOLS, request_mode=mode)
        assert "TRUFOR METRIC ROLES" in prompt
        assert "LOCAL EVIDENCE ADOPTION" in prompt
        assert "cannot see an edit trace" in prompt
        assert "该区域在视觉上未见明显拼接痕迹" in prompt
        assert "具体编辑方式无法仅凭当前图像确定" in prompt
        for reason in ("scene looks normal", "no obvious seam", "lighting looks natural",
                       "objects fit scene logic", "cannot tell the original content",
                       "cannot identify the editing tool"):
            assert reason in prompt
        assert "strong_candidate" in prompt
        assert "not a label and not required" in prompt or "not a necessary condition" in prompt


def test_pim_autonomous_first_and_review_guidance_present_without_forced_order():
    for mode in ("fast", "deep"):
        prompt = build_forensic_prompt(TOOLS, request_mode=mode)
        assert "both `trufor` and `pim` may be called first or to re-check the other" in prompt
        assert "no fixed order and no controller automatic call" in prompt
        for trigger in (
                "high TruFor image score but main-candidate reliability",
                "high image score but main candidate mismatches suspicious content",
                "low image score but concentrated content-specific high local response",
                "suspected inpainting/redrawing/replacement/generative edit",
                "about to reject strong TruFor only by visual intuition",
                "anomaly may cover a whole object",
                "several scattered small candidates"):
            assert trigger in prompt
        assert "Do not call mechanically" in prompt
        assert "never invent PIM reliability, confidence map, image-level score or threshold" in prompt
        assert "without requiring TruFor confirmation" in prompt


def test_prompt_has_no_old_conflicting_clauses_or_forced_action_verdict():
    for mode in ("fast", "deep"):
        prompt = build_forensic_prompt(TOOLS, request_mode=mode)
        assert "A mid-band anomaly score (the `higher` band, not the `high` band) is a" not in prompt
        assert "without same-region reliability and a concrete content change" not in prompt
        assert "本轮必须在 verdict 中明确回答" not in prompt
        assert ACTION_CLOSING_EN.strip() in prompt
        assert "Never output a call and a verdict in the same turn." in prompt


def test_prompt_sizes_and_hashes_are_recorded_and_bounded():
    # §14.197: deep is slightly smaller than baseline 44,569; fast grows only
    # by the shared semantics needed in both modes (< 35,000 chars).
    fast = build_forensic_prompt(TOOLS, request_mode="fast")
    deep = build_forensic_prompt(TOOLS, request_mode="deep")
    assert len(fast) < 35000
    assert len(deep) < 45000
    assert hashlib.sha256(fast.encode()).hexdigest()[:16] == "bbe0e3e86fce3431"
    assert hashlib.sha256(deep.encode()).hexdigest()[:16] == "e72b3c49bbfa433f"
    # Synthesis prompt clarifies metric roles but stays concise.
    assert "不等同于整图" in INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT
    assert "不得相乘或当作独立专家" in INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT
    assert len(INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT) < 2200


def test_real_cached_trace_token_renders_through_actual_message_pipeline():
    trace = (ROOT / "sft_data/deep_a1_validation_fix_14191_20261224/"
             "cross_domain80/B1_A1Fix/pilot50/batch1/traces/"
             "forensic_sft_session_20261224_110559_d079f9cff5713a4fd680.json")
    assert trace.exists(), "real §14.193 cached trace must exist"
    data = json.loads(trace.read_text(encoding="utf-8"))
    tok = next(t for t in data["evidence_chain"] if t.get("call_id") == "trufor")
    for mode in ("fast", "deep"):
        visible = EvidenceTokenizer.model_visible(tok, request_mode=mode)
        assert visible["score"]["value"] == tok["raw_metric"]
        assert visible["score"]["band_note"] == "图级异常信号很强"
        assert "肉眼未发现明显异常不能单独否定" in visible["reading"]
        assert visible["candidate_regions"][0]["mean_response"] is not None
        assert visible["candidate_regions"][0]["reliability"] is not None
        prompt = build_forensic_prompt(TOOLS, request_mode=mode)
        messages = build_messages(
            str(ROOT / "dataset/pilot50/images/d079f9cff5713a4fd680.jpg"),
            [{"from": "user", "value": EvidenceTokenizer.to_json(visible)}],
            system_prompt=prompt)
        rendered = messages[0]["content"]
        assert "TRUFOR METRIC ROLES" in rendered
        assert visible["evidence_id"] in json.dumps(messages, ensure_ascii=False)


def test_controller_notes_are_conditional_and_do_not_repeat_all_values():
    token = _trufor_token(raw=0.86, mean=0.84, rel=0.41)
    token["candidate_regions"][0]["per_source"]["trufor"].update({
        "strong_candidate": False,
        "strength_basis": "区域响应达到强档要求，同区可靠性未达到强档要求",
    })
    fsm = object.__new__(ForensicStateMachine)
    fsm._call_by_source = {"trufor_expert": "trufor", "pim_expert": "pim"}
    fsm._capabilities = {}
    fsm._tool_id = lambda source: fsm._call_by_source.get(source, source)
    fsm._capability_key = lambda source: "local_manipulation"
    deep = ForensicStateMachine._deep_local_evidence_note(
        fsm, [token], "trufor_expert")["note"]
    fast = ForensicStateMachine._fast_local_evidence_note(
        fsm, [token], "trufor_expert")["note"]
    for note in (deep, fast):
        assert "本轮必须在 verdict 中明确回答" not in note
        assert "如果决定结案" in note
        assert "继续调用仍可用且尚未测量的适用工具" in note
        assert "见上方 token" in note
        assert "0.86" not in note and "0.84" not in note and "0.41" not in note
        assert "响应分档" in note and "同区可靠性分档" in note


class _Expert(BaseExpert):
    counter_explanation = ""

    def __init__(self, source_name, score, with_map=False):
        self.source_name = source_name
        self.evidence_name = "mock_score"
        self.score = score
        self._map = None
        self._conf = None
        if with_map:
            import numpy as np
            anomaly = np.zeros((64, 64), dtype=np.float32)
            anomaly[20:40, 20:40] = score
            self._map = anomaly
            self._conf = np.full((64, 64), 0.8, dtype=np.float32)

    def analyze(self, img_patch):
        return ExpertResult(
            evidence_name=self.evidence_name, region="full_image",
            phenomenon=f"mock score {self.score:.2f}.",
            reasoning="mock.", strength=self.score, source=self.source_name,
            support="AI-generated" if self.score >= 0.5 else "Real",
            interpretation_text="mock.", raw_metric=self.score,
        )

    def delivered_maps(self):
        return {"map": self._map, "conf": self._conf}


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


@pytest.mark.parametrize("mode, call, final_json", [
    ("fast",
     "<planning>\nSuspected Region: none\n</planning>\n<call_trufor></call_trufor>",
     '<reasoning>局部取证证据集中在具体内容区域，支持局部编辑。</reasoning>\n'
     '<verdict>{"verdict": "Fake", "report": "局部取证证据支持存在局部编辑。"}</verdict>'),
    ("deep",
     "<planning>\nSuspected Region: none\n</planning>\n<call_trufor></call_trufor>",
     '<reasoning>局部取证证据集中在具体内容区域，支持局部编辑。</reasoning>\n'
     '<verdict>{"verdict": "Fake", "local_manipulation": "Tampered", '
     '"suspicious_regions": [{"bbox": [300, 300, 700, 700], "reason": "局部异常响应"}], '
     '"certainty": "Medium", "primary_evidence": ["trufor_expert"], '
     '"report": "局部取证证据支持存在局部编辑。"}</verdict>'),
])
def test_actual_controller_renders_shared_prompt_and_no_forced_verdict(
        tmp_path, mode, call, final_json):
    path = tmp_path / "one.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    fsm = ForensicStateMachine(
        _Scripted([call, final_json]),
        {"probe_dino_expert": _Expert("probe_dino_expert", 0.2),
         "trufor_expert": _Expert("trufor_expert", 0.86, with_map=True)},
        logger=SessionLogger(sft_dir=str(tmp_path / "traces")),
        request_mode=mode, last_check=False)
    result = fsm.run(str(path), "Fake")
    user_texts = [t["value"] for t in result["conversation"] if t["from"] == "user"]
    local_notes = [u for u in user_texts
                   if "快判局部证据提示" in u or "深判局部证据提示" in u]
    assert local_notes
    assert "本轮必须在 verdict 中明确回答" not in local_notes[0]
    assert "如果决定结案" in local_notes[0]
    state_notes = [u for u in user_texts if "本会话状态" in u]
    assert state_notes and "0.86" not in state_notes[0]
    assert result["final_verdict"]["verdict"] == "Fake"
    if mode == "deep":
        assert result["final_verdict"]["local_manipulation"] == "Tampered"
    # Prompt actually passed to the model carries the shared semantics once.
    system_prompt = build_forensic_prompt(TOOLS, request_mode=mode)
    assert system_prompt.count("TRUFOR METRIC ROLES (shared by fast and deep)") == 1
    assert system_prompt.count("LOCAL EVIDENCE ADOPTION (shared by fast and deep)") == 1
    assert "PIM AUTONOMOUS REVIEW (shared by fast and deep)" in system_prompt


def test_no_sample_dataset_filename_or_gt_branch_in_modified_runtime():
    files = [
        ROOT / "mllm/evidence_semantics.py",
        ROOT / "mllm/message_builder.py",
        ROOT / "mllm/legacy_fast_policy.py",
        ROOT / "state_machine/evidence_tokenizer.py",
        ROOT / "state_machine/controller.py",
    ]
    import re
    banned = ("d079f9cf", "11875088", "b2ca7469", "7f1614ff",
              "FakeFlickr", "DocTamper", "OpenForensics", "pilot50", "eval30")
    for path in files:
        text = path.read_text(encoding="utf-8")
        for word in banned:
            assert word not in text, f"{word} must not appear in {path}"
        assert not re.search(r"\bCOVERAGE\b", text)
