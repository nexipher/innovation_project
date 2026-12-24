"""§14.138: structured candidate strength, unified PIM semantics, local-closing
retest re-check, PIM requested-region response delivery, numeric validation."""
from __future__ import annotations

import copy

import numpy as np
from PIL import Image

import state_machine.controller as controller_module
from experts.base import BaseExpert, ExpertResult
from main import build_pipeline
from mllm.message_builder import build_forensic_prompt
from state_machine.candidate_policy import (
    candidate_strength_assessment,
    pim_strength_assessment,
    trufor_strength_assessment,
)
from state_machine.controller import (
    ForensicStateMachine,
    _candidate_is_strong,
    _last_check_evidence_key,
    _pim_region_check,
    _same_region_citation_findings,
)
from state_machine.evidence_tokenizer import EvidenceTokenizer, local_candidate_pack
from tests.test_controller import ScriptedMLLM
from utils.evidence_ledger import Ledger
from utils.logger import SessionLogger


class _Expert(BaseExpert):
    counter_explanation = ""

    def __init__(self, source_name: str, score: float, with_map=False):
        self.source_name = source_name
        self.evidence_name = "mock_score"
        self.score = score
        self._map = None
        self._conf = None
        if with_map:
            anomaly = np.zeros((64, 64), dtype=np.float32)
            anomaly[20:40, 20:40] = score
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
            support="AI-generated" if self.score >= 0.5 else "Real",
            interpretation_text="mock.",
            raw_metric=self.score,
        )

    def delivered_maps(self):
        return {"map": self._map, "conf": self._conf}


class _Scripted:
    def __init__(self, responses):
        self._responses = list(responses)
        self._index = 0
        self.protocol_modes = []
        self.inputs = []

    def generate(self, image_path, history, protocol_mode="normal"):
        value = self._responses[min(self._index, len(self._responses) - 1)]
        self._index += 1
        self.protocol_modes.append(protocol_mode)
        self.inputs.append(list(history))
        return value

    def reset(self):
        self._index = 0
        self.protocol_modes = []
        self.inputs = []

    @property
    def name(self):
        return "scripted-14138"

    @property
    def mode(self):
        return "scripted"


CALL_TRUFOR = "<planning>\nSuspected Region: none\n</planning>\n<call_trufor></call_trufor>"
CALL_PIM = "<planning>\nSuspected Region: none\n</planning>\n<call_pim></call_pim>"


def _tampered(tag="c1"):
    return (
        "<reasoning>TruFor 已测量，候选 c1 响应 0.710，可靠性 0.800，"
        "因此支持局部 Tampered。</reasoning>\n"
        "<verdict>{\"verdict\": \"Fake\", \"whole_image_generation\": \"Fake\", "
        "\"local_manipulation\": \"Tampered\", "
        "\"suspicious_regions\": [], \"certainty\": \"High\", "
        "\"primary_evidence\": [\"trufor\"], "
        "\"synthesis\": \"局部存在编辑候选。\", "
        "\"report\": \"局部 Tampered。\"}</verdict>"
    )


# ---------------------------------------------------------------------------
# 1. Structured strength in model-visible candidate pack
# ---------------------------------------------------------------------------

def test_trufor_and_pim_strength_fields_and_basis():
    nonstrong = {
        "candidate_id": "c1", "bbox_normalized_1000": [782, 492, 861, 535],
        "sources": ["trufor"], "mean_response": 0.7645, "reliability": 0.4099,
        "per_source": {"trufor": {"mean_response": 0.7645,
                                  "reliability": 0.4099,
                                  "bbox_normalized_1000": [782, 492, 861, 535]}},
    }
    pack = local_candidate_pack(nonstrong, "trufor")
    assert pack["source"] == "trufor"
    assert pack["strong_candidate"] is False
    assert pack["strength_basis"] == "区域响应达到强档要求，同区可靠性未达到强档要求"
    assert pack["response_band"] == "区域响应明显"
    assert pack["reliability_band"] == "中等"
    ps = pack["per_source"]["trufor"]
    assert ps["source"] == "trufor"
    assert ps["response_band"] == "区域响应明显"
    assert ps["reliability_band"] == "中等"
    assert ps["strong_candidate"] is False
    assert ps["strength_basis"] == pack["strength_basis"]
    assert _candidate_is_strong(nonstrong) is False

    strong = copy.deepcopy(nonstrong)
    strong["mean_response"] = 0.90
    strong["reliability"] = 0.80
    strong["per_source"]["trufor"].update(mean_response=0.90, reliability=0.80)
    sp = local_candidate_pack(strong, "trufor")
    assert sp["strong_candidate"] is True
    assert "达到强档" in sp["strength_basis"] and "未达到" not in sp["strength_basis"]
    assert _candidate_is_strong(strong) is True
    assert trufor_strength_assessment(0.90, 0.80)["strong_candidate"] is True
    assert trufor_strength_assessment(0.90, 0.59)["strong_candidate"] is False


def test_pim_strength_fields_no_reliability_and_dual_source_separation():
    pim = {
        "candidate_id": "c4", "bbox_normalized_1000": [767, 74, 1000, 318],
        "sources": ["pim"], "mean_response": 0.9248,
        "per_source": {"pim": {"mean_response": 0.9248}},
    }
    p = local_candidate_pack(pim, "pim")
    assert p["source"] == "pim"
    assert p["strong_candidate"] is True
    assert "高响应不等同于高可靠性" in p["strength_basis"]
    assert p["per_source"]["pim"]["strong_candidate"] is True
    assert p["per_source"]["pim"].get("reliability") is None
    assert _candidate_is_strong(pim) is True
    assert pim_strength_assessment(0.89)["strong_candidate"] is False

    dual = {
        "candidate_id": "c2", "bbox_normalized_1000": [360, 455, 588, 674],
        "sources": ["pim", "trufor"], "mean_response": 0.8097,
        "reliability": 0.43,
        "per_source": {
            "trufor": {"mean_response": 0.7856, "reliability": 0.4319},
            "pim": {"mean_response": 0.8097},
        },
    }
    d = local_candidate_pack(dual, "pim")
    assert d["per_source"]["trufor"]["strong_candidate"] is False
    assert d["per_source"]["pim"]["strong_candidate"] is False
    assert d["strong_candidate"] is False
    assert "trufor:" in d["strength_basis"] and "pim:" in d["strength_basis"]
    assert "reliability" not in d["per_source"]["pim"] or d["per_source"]["pim"].get("reliability") is None
    # PIM strong must not leak into TruFor's own judgment (and vice versa).
    dual2 = copy.deepcopy(dual)
    dual2["per_source"]["pim"]["mean_response"] = 0.95
    d2 = candidate_strength_assessment(dual2)
    assert d2["per_source"]["trufor"]["strong_candidate"] is False
    assert d2["per_source"]["pim"]["strong_candidate"] is True
    assert d2["strong_candidate"] is True


def test_deep_prompt_uses_precomputed_strength_and_unified_pim_semantics():
    prompt = build_forensic_prompt(("probe", "trufor", "pim"), request_mode="deep")
    assert "strong_candidate" in prompt
    assert "strength_basis" in prompt
    assert "different regions" in prompt.lower()
    assert "PIM-only, no reliability" not in prompt
    assert "reliability >= 0.7" not in prompt
    assert "does not directly negate TruFor" in prompt
    assert "without requiring TruFor confirmation" in prompt


# ---------------------------------------------------------------------------
# 3. local_closing re-check after new evidence, dedup per evidence state
# ---------------------------------------------------------------------------

def test_local_closing_rechecks_after_new_evidence_and_dedups_same_state(tmp_path, monkeypatch):
    path = tmp_path / "recheck.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    mllm = _Scripted([CALL_TRUFOR, _tampered(), CALL_PIM, _tampered(), _tampered()])
    experts = {
        "trufor_expert": _Expert("trufor_expert", 0.71, with_map=True),
        "pim_expert": _Expert("pim_expert", 0.50, with_map=True),
    }
    fsm = ForensicStateMachine(
        mllm, experts, logger=SessionLogger(sft_dir=str(tmp_path / "traces")),
        request_mode="deep", last_check=True, candidate_exclusion=True)
    result = fsm.run(str(path), "Fake")
    checks = result["final_verdict"]["last_check_checks"]
    local_checks = [c for c in checks if c["kind"] == "local_closing"]
    assert len(local_checks) == 2
    # The second check happened only after the new PIM evidence entered the chain.
    assert local_checks[0]["evidence_ids"] != local_checks[1]["evidence_ids"]
    assert result["expert_call_count"] == 2
    assert result["model_turn_count"] == 5
    # Same evidence state rewrite cannot produce a third local_closing feedback.
    review_rounds = result["final_verdict"]["review_action_permission_audit"]["rounds"]
    assert len(review_rounds) == 2
    # Failed evidence token must not create a new evidence state.
    chain = [{"evidence_id": "E-a", "status": "measured"},
             {"evidence_id": "E-failed-pim", "status": "failed"}]
    assert _last_check_evidence_key(chain) == _last_check_evidence_key(chain[:1])


def test_local_closing_dedups_each_issue_when_combined_feedback_is_partially_fixed(tmp_path):
    """Fixing only stale wording must not re-send an already-seen substantive issue.

    Regression from full60 eb_gen_024_cat__edited: the first local_closing
    combined measured_tool_reported_missing with tampered_without_strong_candidate;
    the rewrite fixed only the wording, but the combined issue string changed
    and the same evidence state was fed the substantive issue a second time.
    """
    path = tmp_path / "partial-fix.png"
    Image.new("RGB", (64, 64), (20, 30, 40)).save(path)
    base = _tampered()
    stale = base.replace(
        "<reasoning>TruFor 已测量，",
        "<reasoning>未调用 pim 无影响，因 TruFor 已测量，")
    mllm = _Scripted([CALL_TRUFOR, CALL_PIM, stale, base])
    experts = {
        "trufor_expert": _Expert("trufor_expert", 0.71, with_map=True),
        "pim_expert": _Expert("pim_expert", 0.50, with_map=True),
    }
    fsm = ForensicStateMachine(
        mllm, experts, logger=SessionLogger(sft_dir=str(tmp_path / "traces")),
        request_mode="deep", last_check=True, candidate_exclusion=True)
    result = fsm.run(str(path), "Fake")
    checks = result["final_verdict"]["last_check_checks"]
    local_checks = [c for c in checks if c["kind"] == "local_closing"]
    assert len(local_checks) == 1
    assert "measured_tool_reported_missing" in local_checks[0]["issues"]
    assert "tampered_without_strong_candidate" in local_checks[0]["issues"]
    assert result["model_turn_count"] == 4


# ---------------------------------------------------------------------------
# 4. PIM requested-region response delivery
# ---------------------------------------------------------------------------

def _run_mock_pim(tmp_path, pim_call, trufor_pre=True, trufor_bbox=None):
    tmp_path.mkdir(parents=True, exist_ok=True)
    path = tmp_path / "pim-check.png"
    Image.new("RGB", (128, 128), (20, 40, 60)).save(path)
    fsm = build_pipeline("mock", tools=("probe", "trufor", "pim"),
                         request_mode="deep", last_check=False)
    responses = []
    if trufor_pre:
        tag = f"<call_trufor>{trufor_bbox}</call_trufor>" if trufor_bbox else "<call_trufor></call_trufor>"
        responses.append(f"<planning>\nSuspected Region: none\n</planning>\n{tag}")
    responses.append(pim_call)
    responses.append(
        '<reasoning>Local maps reviewed.</reasoning>\n<verdict>'
        '{"verdict": "Fake", "whole_image_generation": "AI-generated", '
        '"local_manipulation": "Uncertain", "suspicious_regions": [], '
        '"certainty": "Medium", "primary_evidence": [], '
        '"synthesis": "Local candidate.", "report": "Local candidate."}</verdict>')
    fsm._mllm = ScriptedMLLM(responses)
    fsm._logger = SessionLogger(sft_dir=str(tmp_path / "traces"))
    result = fsm.run(str(path), "Fake")
    return result


def test_pim_requested_region_summary_separates_request_and_independent_candidates(tmp_path, monkeypatch):
    monkeypatch.setenv("FORENSIC_DEEP_LOCAL_REVIEW", "0")
    # Top strip: MockPIM responds mainly in the bottom band.
    result = _run_mock_pim(
        tmp_path,
        "<planning>\nSuspected Region: [0, 0, 100, 1000]\n</planning>\n"
        "<call_pim>[0, 0, 100, 1000]</call_pim>",
        trufor_pre=True, trufor_bbox="[0, 0, 100, 1000]")
    token = next(row for row in result["evidence_chain"]
                 if row["source"] == "pim_expert")
    check = token["pim_region_check"]
    req = check["requested_region"]
    assert req["bbox"] == [0, 0, 100, 1000]
    assert req["high_response_fraction"] == 0.0
    assert req["high_response_pixels"] == 0
    assert req["same_region_support"] is False
    assert req["mean_response"] is not None and req["peak_response"] is not None
    assert isinstance(check["independent_candidates"], list)
    if check["independent_candidate_details"]:
        detail = check["independent_candidate_details"][0]
        assert detail["candidate_id"] in check["independent_candidates"]
    assert check["actual_high_response"]["has_high_response"] is True
    assert check["actual_high_response"]["bbox_normalized_1000"]
    visible = EvidenceTokenizer.model_visible(token)
    assert visible["pim_region_check"]["requested_region"]["bbox"] == [0, 0, 100, 1000]
    assert "independent_candidates" in visible["pim_region_check"]
    # §14.197: structured requested-region values stay in the token; the
    # model-visible note points there instead of duplicating every number.
    assert any("PIM 请求区域与实际高响应关系见 token 的 pim_region_check"
               in str(turn.get("value", ""))
               for turn in result["conversation"] if turn.get("from") == "user")
    assert any("same_region_support=false" not in str(turn.get("value", ""))
               and "PIM 请求区域" in str(turn.get("value", ""))
               for turn in result["conversation"] if turn.get("from") == "user")


def test_pim_region_check_helper_matches_candidate_and_same_region_support():
    class _FakePIM:
        def region_summary(self, pixels, normalized, source, shape):
            if pixels is not None and tuple(pixels) == (0, 0, 10, 20):
                return {"pim_mean": 0.1, "pim_peak": 0.2,
                        "pim_high_fraction": 0.0, "high_response_pixels": 0,
                        "requested_region_normalized_1000": [0, 0, 100, 1000]}
            return {"pim_mean": 0.7, "pim_peak": 0.9,
                    "pim_high_fraction": 0.8, "high_response_pixels": 160,
                    "has_significant_high_response": True,
                    "pim_high_response_bbox_normalized_1000": [0, 0, 100, 1000]}

    expert = _FakePIM()
    prior = [{"candidate_id": "c1", "sources": ["trufor"],
              "bbox_normalized_1000": [0, 0, 100, 1000],
              "mean_response": 0.9, "reliability": 0.8,
              "per_source": {"trufor": {"mean_response": 0.9, "reliability": 0.8}}}]
    merged = [{"candidate_id": "c1", "sources": ["trufor", "pim"],
               "bbox_normalized_1000": [0, 0, 102, 1002], "mean_response": 0.9,
               "reliability": 0.8, "overlap": {"mask_iou": 0.6}},
              {"candidate_id": "c4", "sources": ["pim"],
               "bbox_normalized_1000": [700, 100, 1000, 400],
               "mean_response": 0.93}]
    check = _pim_region_check(expert, [0, 0, 10, 20], [0, 0, 100, 1000],
                              prior, merged, 100, 200)
    req = check["requested_region"]
    assert req["candidate_id"] == "c1"
    assert req["mean_response"] == 0.1 and req["peak_response"] == 0.2
    assert req["same_region_support"] is True
    assert "mask IoU" in req["same_region_support_basis"]
    assert check["independent_candidates"] == ["c4"]


def test_pim_no_bbox_does_not_invent_request_and_summarises_prior_candidates(tmp_path, monkeypatch):
    monkeypatch.setenv("FORENSIC_DEEP_LOCAL_REVIEW", "0")
    result = _run_mock_pim(
        tmp_path,
        "<planning>\nSuspected Region: none\n</planning>\n<call_pim></call_pim>",
        trufor_pre=True, trufor_bbox="[0, 0, 100, 1000]")
    token = next(row for row in result["evidence_chain"]
                 if row["source"] == "pim_expert")
    check = token["pim_region_check"]
    assert check["requested_region"] is None
    assert check["prior_candidate_regions"]
    prior = check["prior_candidate_regions"][0]
    assert prior["source"] == "prior_trufor_candidate"
    assert prior["candidate_id"] and "mean_response" in prior
    # First-call PIM alone has no invented request and no fabricated prior list.
    result2 = _run_mock_pim(
        tmp_path / "first",
        "<planning>\nSuspected Region: none\n</planning>\n<call_pim></call_pim>",
        trufor_pre=False)
    token2 = next(row for row in result2["evidence_chain"]
                  if row["source"] == "pim_expert")
    check2 = token2["pim_region_check"]
    assert check2["requested_region"] is None
    assert check2["prior_candidate_regions"] == []
    assert token2["candidate_regions"]


def test_pim_request_region_values_are_ledger_citable():
    tr = {
        "source": "trufor_expert", "call_id": "trufor", "evidence_id": "E-t",
        "status": "measured", "model_delivered": "slim", "raw_metric": 0.018,
        "threshold": 0.5,
        "candidate_regions": [{
            "candidate_id": "c1", "bbox_normalized_1000": [235, 455, 388, 611],
            "sources": ["trufor"], "mean_response": 0.708,
            "reliability": 0.396, "area_fraction": 0.0104,
            "per_source": {"trufor": {"mean_response": 0.708,
                                      "reliability": 0.396}}}],
    }
    pim = {
        "source": "pim_expert", "call_id": "pim", "evidence_id": "E-p",
        "status": "measured", "model_delivered": "slim", "threshold": 0.5,
        "score_available": False,
        "candidate_regions": [{
            "candidate_id": "c4", "bbox_normalized_1000": [767, 74, 1000, 318],
            "sources": ["pim"], "mean_response": 0.9248,
            "area_fraction": 0.0363,
            "per_source": {"pim": {"mean_response": 0.9248}}}],
        "pim_region_check": {
            "requested_region": {
                "candidate_id": "c1", "bbox": [235, 455, 388, 611],
                "mean_response": 0.0129, "peak_response": 0.0353,
                "high_response_fraction": 0.0, "high_response_pixels": 0,
                "same_region_support": False},
            "independent_candidates": ["c4"],
            "independent_candidate_details": [{
                "candidate_id": "c4", "mean_response": 0.9248}],
            "prior_candidate_regions": [],
            "actual_high_response": {
                "has_high_response": True,
                "bbox_normalized_1000": [755, 65, 1000, 327],
                "peak_response": 0.9922,
                "high_response_pixels_global": 149915},
        },
    }
    ledger = Ledger.from_session(
        [tr, pim], served=["trufor_expert", "pim_expert"],
        tool_names={"trufor_expert": "trufor", "pim_expert": "pim"})
    for text in (
        "PIM 请求区域 c1 内 mean 0.0129，peak 0.0353，高响应占比 0.0。",
        "PIM 在 c4 的响应为 0.925。",
    ):
        findings = ledger.findings(text)
        assert not any(f["kind"] in (
            "fabricated_value", "misattributed_field", "misattributed_value")
            for f in findings), (text, findings)


# ---------------------------------------------------------------------------
# 5. Numeric validation: intervals, invented thresholds, candidate/field binding
# ---------------------------------------------------------------------------

def _candidate_tokens():
    tr = {
        "source": "trufor_expert", "call_id": "trufor", "evidence_id": "E-t",
        "status": "measured", "model_delivered": "slim", "raw_metric": 0.018,
        "threshold": 0.5,
        "candidate_regions": [
            {"candidate_id": "c1", "bbox_normalized_1000": [782, 492, 861, 535],
             "sources": ["trufor"], "mean_response": 0.764541,
             "area_fraction": 0.002768, "reliability": 0.409908,
             "high_response_pixels": 10544,
             "per_source": {"trufor": {"mean_response": 0.764541,
                                       "reliability": 0.409908,
                                       "area_fraction": 0.002768}}},
            {"candidate_id": "c2", "bbox_normalized_1000": [786, 392, 824, 423],
             "sources": ["trufor"], "mean_response": 0.690106,
             "area_fraction": 0.000801, "reliability": 0.286408,
             "high_response_pixels": 3059,
             "per_source": {"trufor": {"mean_response": 0.690106,
                                       "reliability": 0.286408,
                                       "area_fraction": 0.000801}}},
        ],
    }
    probe = {
        "source": "probe_dino_expert", "call_id": "probe",
        "evidence_id": "E-probe", "status": "measured",
        "model_delivered": "slim", "raw_metric": 0.710623, "threshold": 0.5,
    }
    return probe, tr


def test_legal_score_interval_not_flagged_as_fabricated_value():
    probe, tr = _candidate_tokens()
    ledger = Ledger.from_session(
        [probe, tr], served=["probe_dino_expert", "trufor_expert", "pim_expert"],
        tool_names={"probe_dino_expert": "probe", "trufor_expert": "trufor",
                    "pim_expert": "pim"})
    findings = ledger.findings("PROBE 的原始分数 0.7106 落在 [0.6, 0.8) 区间。")
    assert not any(f["kind"] == "fabricated_value" for f in findings), findings


def test_invented_strong_threshold_flagged_even_with_percentage_value():
    probe, tr = _candidate_tokens()
    ledger = Ledger.from_session(
        [probe, tr], served=["probe_dino_expert", "trufor_expert", "pim_expert"],
        tool_names={"probe_dino_expert": "probe", "trufor_expert": "trufor",
                    "pim_expert": "pim"},
        system_texts=["[System: 候选 c1 占全图 0.3%。]"])
    findings = ledger.findings(
        "根据规则，强响应且同区可靠性中等（>0.3）且无具体结构解释时，应支持局部 Tampered。")
    assert any(f["kind"] == "unsupported_rule_threshold" and f["value"] == 0.3
               for f in findings), findings
    # Legal thresholds are not flagged.
    clean = ledger.findings(
        "TruFor 需响应≥0.75 且同区可靠性≥0.60；PIM 需响应≥0.90。"
        "强档要求 0.75 与强档要求 0.60 是规则阈值。")
    assert not any(f["kind"] in ("fabricated_value", "unsupported_rule_threshold")
                   for f in clean), clean


def test_scientific_notation_is_one_cited_value_not_fabricated():
    """Regression from full60 columbia13e: PROBE raw metric 6.3e-05 was split
    into 6.3 and flagged fabricated."""
    probe, tr = _candidate_tokens()
    probe = copy.deepcopy(probe)
    probe["raw_metric"] = 6.3e-05
    ledger = Ledger.from_session(
        [probe, tr], served=["probe_dino_expert", "trufor_expert", "pim_expert"],
        tool_names={"probe_dino_expert": "probe", "trufor_expert": "trufor",
                    "pim_expert": "pim"})
    ok = ledger.findings(
        "PROBE 工具返回的原始分数为 6.3e-05，位于 [0.0, 0.2) 区间。")
    assert not any(f["kind"] == "fabricated_value" for f in ok), ok
    # The mantissa alone (6.3) is not the measured value and stays flagged.
    bad = ledger.findings("PROBE 工具返回的原始分数为 6.3。")
    assert any(f["kind"] == "fabricated_value" for f in bad), bad


def test_candidate_and_field_binding_for_measurements_and_area_percent():
    probe, tr = _candidate_tokens()
    ledger = Ledger.from_session(
        [probe, tr], served=["probe_dino_expert", "trufor_expert", "pim_expert"],
        tool_names={"probe_dino_expert": "probe", "trufor_expert": "trufor",
                    "pim_expert": "pim"})
    ok = ledger.findings(
        "TruFor 候选 c1 的响应为 0.765，同区可靠性为 0.410。"
        "TruFor 候选 c1 占全图 0.3%。")
    assert not any(f["kind"] in (
        "fabricated_value", "misattributed_value", "misattributed_field")
        for f in ok), ok
    # c2's reliability quoted for c1 must not pass just because the value exists.
    bad = ledger.findings("TruFor 候选 c1 的同区可靠性为 0.286。")
    assert any(f["kind"] == "misattributed_value" for f in bad), bad
    # c1's response value cited as reliability must be flagged as wrong field.
    wrong = ledger.findings("TruFor 候选 c1 的同区可靠性为 0.765。")
    assert any(f["kind"] == "misattributed_field" for f in wrong), wrong
    # fabricated value remains flagged.
    fab = ledger.findings("TruFor 候选 c1 的响应为 0.900。")
    assert any(f["kind"] == "fabricated_value" for f in fab), fab



def test_global_raw_metric_not_bound_to_nearby_candidate_and_same_region_negation():
    tr = {
        "source": "trufor_expert", "call_id": "trufor", "evidence_id": "E-t",
        "status": "measured", "model_delivered": "slim", "raw_metric": 0.1405,
        "threshold": 0.5,
        "candidate_regions": [
            {"candidate_id": "c1", "bbox_normalized_1000": [235, 455, 388, 611],
             "sources": ["trufor"], "mean_response": 0.7077,
             "reliability": 0.3957, "area_fraction": 0.0104,
             "per_source": {"trufor": {"mean_response": 0.7077,
                                       "reliability": 0.3957}}},
        ],
    }
    ledger = Ledger.from_session(
        [tr], served=["trufor_expert", "pim_expert"],
        tool_names={"trufor_expert": "trufor", "pim_expert": "pim"})
    text = "主要候选 c1 响应 0.708，可靠性 0.396；TruFor 返回的局部编辑分数为 0.1405（图级异常信号很弱）。"
    findings = ledger.findings(text)
    assert not any(f["kind"] in ("misattributed_value", "misattributed_field",
                                 "fabricated_value") for f in findings), findings
    cands = [
        {"candidate_id": "c2", "bbox_normalized_1000": [946, 854, 1000, 990],
         "sources": ["trufor", "pim"], "per_source": {
             "trufor": {"mean_response": 0.89, "reliability": 0.65},
             "pim": {"mean_response": 0.82}},
         "overlap": {"high_response_pixels": 3094}},
        {"candidate_id": "c4", "bbox_normalized_1000": [710, 558, 845, 1000],
         "sources": ["pim"], "per_source": {"pim": {"mean_response": 0.677}},
         "overlap": None},
    ]
    text2 = ("PIM 的 c2 与 TruFor 重叠但被水印解释；c4 位于中部，"
             "无明显结构能解释该热区，且响应中等，不足以支持局部 Tampered，"
             "应判 Not tampered。")
    assert _same_region_citation_findings(text2, cands) == []
    # Explicit negative same-region wording from full60 (0814 / 024 edited)
    # must not be read as a joint same-region claim.
    neg_cands = [
        {"candidate_id": "c1", "bbox_normalized_1000": [601, 99, 823, 239],
         "sources": ["trufor"], "per_source": {
             "trufor": {"mean_response": 0.746, "reliability": 0.255}},
         "overlap": None},
        {"candidate_id": "c4", "bbox_normalized_1000": [720, 639, 868, 1000],
         "sources": ["pim"], "per_source": {
             "pim": {"mean_response": 0.793}}, "overlap": None},
    ]
    neg_0814 = (
        "PIM 的候选 c4（[720, 639, 868, 1000]）响应 0.793（区域响应明显），"
        "且与 TruFor 的 c1（[601, 99, 823, 239]）无同区交叠，不能相互印证，"
        "但该响应强度足以支持局部 Tampered。")
    assert _same_region_citation_findings(neg_0814, neg_cands) == []
    neg_cands2 = [
        {"candidate_id": "c1", "bbox_normalized_1000": [17, 0, 973, 670],
         "sources": ["trufor"], "per_source": {
             "trufor": {"mean_response": 0.798, "reliability": 0.435}},
         "overlap": None},
    ]
    neg_024 = (
        "TruFor 的候选 c1（[17, 0, 973, 670]）响应 0.798，但未达强候选。"
        "PIM 已测但无同区支持，不影响结论，仍支持局部 Tampered。")
    assert _same_region_citation_findings(neg_024, neg_cands2) == []
    # A genuine false joint claim remains flagged.
    false_claim = (
        "TruFor 和 PIM 在同一区域重叠，c1 的响应得到两位专家共同支持，"
        "判为 Tampered。")
    assert _same_region_citation_findings(false_claim, neg_cands)
