"""
The score-semantics registry: one definition, checked so it cannot drift.

These tests exist because v1 drifted exactly here — the audit and the runtime
disagreed about which experts meant "AI-generated", and the noise expert's
polarity was read backwards long enough to be published in a report.  The
registry is the single place that answers the question now, so the answers are
pinned here.
"""

import json
import os

import pytest

from config import PROJECT_ROOT
from utils.score_semantics import (
    DIRECTIONS,
    SCHEMA,
    SemanticsError,
    checkpoints,
    direction_of,
    entry,
    is_calibrated_probability,
    load,
    measurement_scope_of,
    summary,
)

pytestmark = pytest.mark.core

THE_FOUR = ("probe_dino_expert", "noise_expert", "npr_expert", "univfd_expert")


class TestTheRegistryIsWellFormed:
    def test_it_loads(self):
        data = load()
        assert data["schema"] == SCHEMA
        assert set(data["experts"]) >= set(THE_FOUR)

    def test_every_direction_is_from_the_agreed_vocabulary(self):
        for name, record in load()["experts"].items():
            assert record["raw_score"]["direction"] in DIRECTIONS, name

    def test_a_broken_registry_is_refused_not_defaulted(self, tmp_path):
        broken = tmp_path / "score_semantics.json"
        data = json.loads(json.dumps(load()))
        data["experts"]["noise_expert"]["raw_score"]["direction"] = "high_is_fake"
        broken.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        with pytest.raises(SemanticsError) as excinfo:
            load(str(broken), use_cache=False)
        assert "direction" in str(excinfo.value)

    def test_a_missing_calibration_flag_is_refused(self, tmp_path):
        """sigmoid ≠ calibrated probability; the field is what keeps them apart."""
        broken = tmp_path / "score_semantics.json"
        data = json.loads(json.dumps(load()))
        del data["experts"]["npr_expert"]["raw_score"]["is_calibrated_probability"]
        broken.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        with pytest.raises(SemanticsError) as excinfo:
            load(str(broken), use_cache=False)
        assert "is_calibrated_probability" in str(excinfo.value)


class TestTheDirectionsAreTheCorrectedOnes:
    def test_noise_takes_its_corrected_polarity(self):
        """
        High noise-consistency means "the residual looks like a camera sensor",
        i.e. Real-leaning.  The pre-G2-e reading was the opposite, and a
        "helpful" flip back to higher_is_fake would silently invert every
        evidence check downstream.
        """
        assert direction_of("noise_expert") == "higher_is_real"

    def test_noises_two_fields_share_a_direction_and_differ_in_scale(self):
        """
        The code maps `raw_metric` (SRM inconsistency) to `strength` through a
        **monotone increasing** sigmoid, so the two fields point the same way;
        the registry used to claim they were opposite, which was wrong.  What is
        actually inverted is the *empirical* association against the algorithm's
        original assumption — that distinction is what has to survive.
        """
        score = entry("noise_expert")["raw_score"]
        assert score["field"] == "strength"
        assert score["direction"] == "higher_is_real"
        recorded = score["also_recorded"][0]
        assert recorded["field"] == "raw_metric"
        assert recorded["direction"] == score["direction"], "两个字段同号，不是相反"
        assert "无上界" in recorded["range"], "量纲不同才是两者的差别"

    def test_the_assumption_and_the_empirical_finding_are_kept_apart(self):
        history = entry("noise_expert")["direction_history"]
        assert "Fake" in history["algorithm_assumption"]          # 算法原读法
        assert "Real" in history["empirical_finding"]              # 经验关联
        assert "没有翻转" in history["code_state"] or "未做符号翻转" in history["code_state"]
        assert "是错的" in history["correction"], "要留下这次更正的痕迹"

    def test_the_discriminators_point_at_fake(self):
        for name in ("probe_dino_expert", "npr_expert", "univfd_expert"):
            assert direction_of(name) == "higher_is_fake", name

    def test_no_external_score_claims_to_be_a_calibrated_probability(self):
        for name in THE_FOUR:
            assert is_calibrated_probability(name) is False, name


class TestTheMeasurementScopesAreRecorded:
    def test_univfd_is_centre_crop_not_global(self):
        """Its preprocessing has no resize and crops to 224: a token that calls
        this measurement 'global' is the global_evidence_localised defect."""
        assert measurement_scope_of("univfd_expert") == "center_crop"

    def test_the_others_measure_the_whole_image(self):
        for name in ("probe_dino_expert", "noise_expert", "npr_expert"):
            assert measurement_scope_of(name) == "global", name


class TestTheCheckpointsCarryTheirLoadingConvention:
    def test_npr_has_two_checkpoints_with_distinct_loading(self):
        """Same architecture, different save formats: which one to use is a
        per-file question (the project's own test proved the wrong convention
        fails), so the registry records it per file."""
        items = checkpoints("npr_expert")
        assert len(items) == 2
        assert {item["load_as"] for item in items} == {"state_dict['model']",
                                                      "raw_state_dict"}
        for item in items:
            assert len(item["sha256"]) == 64
            assert item["bytes"] > 0

    def test_the_npr_selection_carries_its_evidence(self):
        """
        A checkpoint may only be marked selected together with the val evidence
        that decided it (用户 2026-10-15：val 负责专家选择).  A bare name would
        be "we chose this" with nothing to check it against.
        """
        selected = entry("npr_expert")["weights"]["selected"]
        assert selected["checkpoint_id"] == "npr-a"
        assert "val" in selected["decided_on_partition"]
        evidence = selected["evidence"]
        assert evidence["npr-a"]["auroc"] > evidence["npr-b"]["auroc"]
        assert set(evidence["npr-a"]["per_format"]) == {"png", "jpeg_q70",
                                                        "jpeg_q85", "jpeg_q95"}
        # and the honest caveat travels with the choice
        assert "格式受限" in selected["caveat"]

    def test_the_selected_checkpoint_is_one_of_the_registered_ones(self):
        ids = {item["id"] for item in checkpoints("npr_expert")}
        assert entry("npr_expert")["weights"]["selected"]["checkpoint_id"] in ids

    def test_univfd_records_that_the_backbone_is_required(self):
        backbone = entry("univfd_expert")["weights"]["backbone"]
        assert backbone["sha256_from_url"] in backbone["url"]
        assert entry("univfd_expert")["weights"]["head"]["bytes"] < 10_000


class TestTheMocksAreKeptOutOfTheResults:
    def test_mocks_live_in_their_own_section(self):
        data = load()
        assert "mock_experts" in data
        for name in data["mock_experts"]["entries"]:
            assert name not in data["experts"]

    def test_the_reason_is_stated(self):
        assert "不得进入任何性能结果" in load()["mock_experts"]["why"]


class TestTheSummaryReadsLikeATable:
    def test_it_names_every_expert_and_the_licence_problem(self):
        text = summary()
        for name in THE_FOUR:
            assert name in text
        # the unstated licences must be visible where a human looks
        assert "未明确" in text and "上游未声明" in text

    def test_the_registry_file_is_the_one_the_docs_point_at(self):
        assert os.path.exists(os.path.join(PROJECT_ROOT, "experts", "score_semantics.json"))


class TestTheDirectionRules:
    """阶段 4.2b：方向由登记表逐值判定，而不是由"这个专家大概偏哪边"决定。"""

    def test_a_low_npr_score_carries_no_direction(self):
        """
        用户 2026-10-15 的边界：JPEG 格几乎全低分，那说明它没看到上采样痕迹，
        **不得解释成强 Real 证据**。低分因此判 Uncertain，而不是 Real。
        """
        from utils.score_semantics import direction_for_value

        direction, rule = direction_for_value("npr_expert", 0.02)
        assert direction == "Uncertain"
        assert "不得解释成强 Real 证据" in rule["note"]

    def test_a_low_probe_score_carries_no_real_direction(self):
        """§14.100：低 PROBE 只减弱整图 AI 生成嫌疑，不建立 Real。"""
        from utils.score_semantics import direction_for_value

        direction, rule = direction_for_value("probe_dino_expert", 0.02)
        assert direction == "Uncertain"
        assert "不单独建立 Real" in rule["note"]

    def test_high_scores_mean_generated_for_both_discriminators(self):
        from utils.score_semantics import direction_for_value

        for source in ("probe_dino_expert", "npr_expert", "univfd_expert"):
            assert direction_for_value(source, 0.99)[0] == "AI-generated", source

    def test_noise_reads_high_as_real(self):
        from utils.score_semantics import direction_for_value

        assert direction_for_value("noise_expert", 0.9)[0] == "Real"
        assert direction_for_value("noise_expert", 0.1)[0] == "AI-generated"


class TestTheTwoAudiencesAreSeparate:
    """
    登记表里住着两类读者，界线必须留在字段名上：

    * 给模型的：`display_name`、`prompt_note`、`direction_rules[].prompt_note`；
    * 给我们自己的：`role`、`retirement`、`usage_conditions`、`limits`、`note`、
      `direction_history`（含 bootstrap 数值、阶段编号、用户日期、写法要求）。

    越界的两种方向都发生过：内部说明被拼进模型输入（模型读到的是我们的台账），
    以及模型可见文字里带着阶段编号（"G7 fitting group"）。这里机械地钉住界线。
    """

    INTERNAL_MARKERS = ("bootstrap", "CI[", "AUROC", "G2 ", "G7", "阶段", "退役",
                        "用户 2026", "登记表", "本轮 val", "Retired", "replay only",
                        "700-sample")

    def _model_facing(self):
        for source, record in load()["experts"].items():
            yield source, "display_name", record["display_name"]
            if record.get("prompt_note"):
                yield source, "prompt_note", record["prompt_note"]
            for rule in record.get("direction_rules", []):
                if rule.get("prompt_note"):
                    yield source, f"direction_rules[{rule['when']}]", rule["prompt_note"]

    def test_no_model_facing_string_carries_an_internal_marker(self):
        for source, field, value in self._model_facing():
            for marker in self.INTERNAL_MARKERS:
                assert marker not in value, f"{source} 的 {field} 含内部措辞 {marker!r}：{value}"

    def test_every_current_tool_says_something_model_facing(self):
        """非空集检查：界线两边都得有东西，否则这条界线是空的。"""
        from state_machine.controller import ForensicStateMachine

        facing = {source for source, _f, _v in self._model_facing()}
        # TruFor is deliberately uncalibrated here; PIM is map-only and has no
        # image-level score.  Their model-facing text comes from the
        # unregistered / score_available=False branches, not from this registry.
        unregistered = {"trufor_expert", "pim_expert"}
        for tag in ForensicStateMachine.CURRENT_TOOL_TAGS:
            source = ForensicStateMachine.EXPERT_KEY_MAP[tag]
            assert source in facing or source in unregistered, tag

    def test_the_internal_notes_are_where_the_statistics_live(self):
        """统计数值不是被删掉了，而是被放在我们这一侧。"""
        notes = json.dumps({s: load()["experts"][s] for s in THE_FOUR
                            if s in load()["experts"]}, ensure_ascii=False)
        assert "bootstrap" in notes

    def test_the_assembled_prompts_carry_no_internal_marker(self):
        from mllm.message_builder import TOOL_ORDER, build_forensic_prompt

        for policy in (None, list(TOOL_ORDER), ["probe", "npr", "univfd"]):
            prompt = build_forensic_prompt(policy)
            for marker in self.INTERNAL_MARKERS:
                assert marker not in prompt, f"{policy} 的提示词含 {marker!r}"


class TestTheRectifierTakesItsDirectionFromTheRegistry:
    def _token(self, source, raw):
        return {"source": source, "raw_metric": raw, "strength": raw,
                "support": "AI-generated",
                "interpretation_text": "This looks AI-generated to me."}

    def test_v3_prefers_the_registry(self):
        from state_machine.evidence_rectifier import EvidenceRectifier

        token = EvidenceRectifier.rectify(self._token("npr_expert", 0.01),
                                          prefer_registry=True)
        assert token["direction_source"] == "score_semantics"
        assert token["direction"] == "Uncertain"      # 低分不带方向
        assert token["support"] == "Uncertain"
        assert token["support_raw"] == "AI-generated"

    def test_a_high_score_rectifies_toward_generated(self):
        from state_machine.evidence_rectifier import EvidenceRectifier

        token = EvidenceRectifier.rectify(self._token("probe_dino_expert", 0.97),
                                          prefer_registry=True)
        assert token["direction"] == "AI-generated"
        assert token["direction_source"] == "score_semantics"

    def test_v2_replay_does_not_consult_the_registry(self):
        """v2 复算必须复现它产出的批次：没有校准字段时方向仍记为专家自述。"""
        from state_machine.evidence_rectifier import EvidenceRectifier

        token = EvidenceRectifier.rectify(self._token("probe_dino_expert", 0.97),
                                          prefer_registry=False)
        assert token["direction_source"] == "expert_claim_uncalibrated"

    def test_an_unregistered_expert_is_left_alone(self):
        from state_machine.evidence_rectifier import EvidenceRectifier

        token = EvidenceRectifier.rectify({"source": "some_offline_expert",
                                           "raw_metric": 0.9},
                                          prefer_registry=True)
        assert token["direction_source"] == "expert_claim_uncalibrated"

