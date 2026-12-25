#!/usr/bin/env python3
"""Version migration matrix for A1 fast + B0 deep combination (read-only)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_common as A  # noqa: E402

ROOT = A.ROOT


def main():
    rows = []
    def add(**kw):
        rows.append(kw)

    common = dict(changed_in_14197=True, affected_validation="shared validation identical V0/V1; prompt/evidence policy differs")
    add(migration_id="MIG-01", file="mllm/evidence_semantics.py", function_or_area="new module: TRUFOR_METRIC_SEMANTICS_EN / LOCAL_ADOPTION_EN / PIM_REVIEW_EN / ACTION_CLOSING_EN / LOCAL_SEMANTICS_CN / CONDITIONAL_ACTION_CN",
        v0_behavior="文件不存在；无共享语义块",
        v1_behavior="新增约7,943 chars共享语义，注入fast+deep system prompt及synthesis(部分)",
        fast_A1_needs="YES (V1 fast prompt bbe0e3e86fce3431依赖它)",
        deep_B0_needs="NO (B0 deep prompt hash 8270f418371e3fea为V0，不含该模块)",
        classification="new_v1_fast_only", recommended_implementation="保留模块；通过prompt profile只在fast=V1注入shared_semantics；deep=V0不导入不拼接",
        isolation_switch="profile.fast.semantics=v1 / profile.deep.semantics=v0", risk_if_mixed="若deep也注入，B0 prompt/hash和证据注记改变，B0与§14.196不可复现",
        acceptance_test="rendered fast hash==bbe0e3e86fce3431; deep hash==8270f418371e3fea; deep prompt must not contain TRUFOR METRIC ROLES shared block", **common)
    add(migration_id="MIG-02", file="mllm/message_builder.py", function_or_area="build_forensic_prompt; FAST_GUIDANCE/FAST_RULE/FAST_LOCAL_EVIDENCE_GUIDANCE/FAST_LOCAL_EVIDENCE_RULE; JOINT_GUIDANCE/DEEP_PIM_GUIDANCE/DEEP_PIM_RULE/DEEP_LOCAL_EXPLANATION_GUIDANCE/DEEP_CANDIDATE_DECISION_GUIDANCE/DEEP_CANDIDATE_DECISION_RULE; INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT",
        v0_behavior="V0 fast 27,754 chars 7d4bfa117fab7a84; deep 44,569 chars 8270f418371e3fea; synthesis 1,865 chars aad42ae1eeb5f3dd",
        v1_behavior="V1 fast 33,167 chars bbe0e3e86fce3431 (+19.50%); deep 45,833 chars 9f36f652cdb7e524 (+2.84%); synthesis 1,992 chars 476b1bfb677b9414 (+6.81%)",
        fast_A1_needs="YES for V1 fast prompt only", deep_B0_needs="YES for V0 deep + V0 synthesis prompts exactly",
        classification="must_split_fast_v1_deep_v0", recommended_implementation="不要用单一build_forensic_prompt默认改全局；增加PromptProfile参数或拆出build_fast_prompt_v1/build_deep_prompt_v0/build_synthesis_v0，保留V0文本常量原样；fast=V1/deep=V0选定后哈希断言",
        isolation_switch="profile.prompt_version fast=v1_14197 deep=v0_14196; synthesis=v0_14196", risk_if_mixed="V1模块全局生效会把B0 deep变9f36f652、B0 synthesis变V1，污染B0对照与历史行为",
        acceptance_test="CPU-only prompt hash tests exact: fast bbe0e3e86fce3431; deep 8270f418371e3fea; synthesis aad42ae1eeb5f3dd; golden diff against saved prompt files", **common)
    add(migration_id="MIG-03", file="mllm/message_builder.py", function_or_area="FAST_VERDICT_JSON / JOINT_VERDICT_JSON / primary_evidence schema strings (lines 197/206/213)",
        v0_behavior="schema primary_evidence:[\"evidence_name1\"]；无certainty in fast", v1_behavior="schema strings unchanged in V1 (primary_evidence ambiguity persistent); fast still has stale certainty prompt lines",
        fast_A1_needs="A1 fast inherits ambiguous schema; fix shared if approved", deep_B0_needs="B0 deep inherits ambiguous schema; fix shared if approved",
        classification="shared_issue_fix_both", recommended_implementation="若§14.199.2修schema，必须fast/deep统一接受规范化source(E-id)并测试；否则保持严格V0/V1文本不误改",
        isolation_switch="shared validation contract", risk_if_mixed="只改fast不改deep会再次出现B1/A1不对称；schema变更需同时冻结prompt hash变化记录",
        acceptance_test="prompt schema string + validator regression for source(E-id)/evidence_id/unknown", **{**common, "affected_validation": "shared validator (primary_evidence_unknown)"})
    add(migration_id="MIG-04", file="mllm/legacy_fast_policy.py", function_or_area="restore_fast_prompt / legacy FAST_REAL / FAST_RULE10_11",
        v0_behavior="restore旧FAST_REAL与RULE10_11块以复现旧prompt",
        v1_behavior="停止旧块替换，只保留FAST_PROBE_ACTION与FAST_RULE7替换；旧常量死代码留存",
        fast_A1_needs="YES (V1 fast prompt depends on new restore behavior)", deep_B0_needs="NO (deep does not call restore_fast_prompt)",
        classification="fast_only_v1", recommended_implementation="保留V1 fast restore路径；将旧常量明确标记legacy/dead并加测试防误用；不用于deep",
        isolation_switch="profile.fast.legacy_prompt_restore=v1", risk_if_mixed="若恢复到V0 fast会变7d4bfa11，A1 fast非V1；若deep调用会错误改写deep",
        acceptance_test="fast V1 prompt hash exact; deep path never invokes restore", **common)
    add(migration_id="MIG-05", file="state_machine/candidate_policy.py", function_or_area="CANDIDATE_EVIDENCE_POLICY_EN / CANDIDATE_EVIDENCE_POLICY_CN",
        v0_behavior="V0长策略文本：包含strong_candidate/证据充分性(1)-(7)/水印例外/自然背景非内容等",
        v1_behavior="V1压缩改写：强调非强候选可支持Tampered/PIM未同区不否定/不同区域分别判断/水印例外保留",
        fast_A1_needs="NO (fast不执行candidate_exclusion/LAST CHECK deep策略)",
        deep_B0_needs="YES V0 policy text for B0 feedback/LAST CHECK/prompt consistency",
        classification="deep_must_keep_v0", recommended_implementation="按deep profile选择V0文本；若未来希望V1深判语义，作为独立实验开关，不混入B0组合；避免fast误用",
        isolation_switch="profile.deep.candidate_policy=v0_14196", risk_if_mixed="若全局切V1 candidate_policy，B0的LAST CHECK/候选复核反馈文本和行为变V1，非B0",
        acceptance_test="rendered B0 candidate_exclusion feedback contains V0 policy text/hash snapshot; A1 fast never calls candidate_exclusion", **common)
    add(migration_id="MIG-06", file="state_machine/controller.py", function_or_area="_state_line; _local_closing_retest_note; PIM/local evidence note builders (lines ~9195-9425 V1); candidate_status notes; label/objective/correction scaffolding",
        v0_behavior="V0 PIM/local notes较详细，含PIM merged candidate解释、legacy independent_candidates等；控制流/validation逻辑同V1",
        v1_behavior="V1精简并改写PIM/local notes，改为共享语义引用+candidate_status own/other/merged提示；新增PIM未复现句；validation/correction/budget逻辑未变",
        fast_A1_needs="YES (V1 fast model receives V1 local/PIM notes; fast_local hints/repair wording)",
        deep_B0_needs="YES V0 note text (B0 deep traces generated with V0 note builder); control core shared",
        classification="shared_control_core + mode-specific_notes", recommended_implementation="将note/template helper抽成profile选择(v0/v1)；split note functions only, keep single controller core; 若无法拆分则临时冻结B0使用V0 worktree/entry运行，但最终冻结需统一profile",
        isolation_switch="profile.notes fast=v1_14197 deep=v0_14196; core controller single version", risk_if_mixed="若V1 controller notes用于B0，模型输入变长/不同，B0行为漂移；若V0用于A1 fast，A1 improved notes丢失且与bbe0 fast prompt语义不一致",
        acceptance_test="record note_template hashes for representative PIM/TruFor sessions; compare B0 generated notes golden snapshot V0 and A1 V1; controller state/permission tests", **common)
    add(migration_id="MIG-07", file="state_machine/evidence_tokenizer.py", function_or_area="trufor_score_band_meaning (new); EvidenceTokenizer TruFor/PIM reading, candidate fields/ordering, candidate_status/candidate_regions_note",
        v0_behavior="V0 token reading较长，旧reliability低即弱措辞；candidate fields顺序不同；无trufor_score_band_meaning",
        v1_behavior="V1新增trufor_score_band_meaning，重写reading为非强候选可支持/高响应中低可靠仍有效/PIM无图级分等；candidate token字段增加candidate_status/candidate_regions_note等",
        fast_A1_needs="YES (fast V1 token semantics + V1 PIM/candidate notes)",
        deep_B0_needs="YES V0 token reading/order for B0 deep",
        classification="mode_specific_tokenizer", recommended_implementation="给EvidenceTokenizer增加profile参数（或独立V0/V1 reading策略类），token structural keys保持兼容；fast=V1，deep=V0；不改变delivered evidence IDs/gating",
        isolation_switch="profile.tokenizer fast=v1_14197 deep=v0_14196", risk_if_mixed="token reading/order改变会改变模型输入和B0/A1可比性；若不隔离B0将不再复现V0 token",
        acceptance_test="golden token JSON diffs V0 vs V1 for probe/trufor/pim; fast V1 token has candidate_status; deep B0 token matches V0 snapshot; no token IDs/values changed", **common)
    add(migration_id="MIG-08", file="state_machine/controller.py; state_machine/evidence_tokenizer.py; mllm/evidence_semantics.py", function_or_area="PIM/candidate note cross-file coupling",
        v0_behavior="V0 controller PIM notes与V0 tokenizer candidate merged语义配套",
        v1_behavior="V1 controller notes引用shared semantics；tokenizer candidate_status/notes与PIM review配套；单改一处会不一致",
        fast_A1_needs="YES both V1 together", deep_B0_needs="YES both V0 together",
        classification="coupled_profile_bundle", recommended_implementation="profile bundle atomic: (prompt_version, semantics_version, tokenizer_version, controller_note_version, candidate_policy_version) → fast bundle V1_14197；deep bundle V0_14196；禁止逐文件混搭",
        isolation_switch="PROFILE_A1_FAST=V1_BUNDLE_14197; PROFILE_B0_DEEP=V0_BUNDLE_14196 (explicit CLI/env frozen config with recorded hashes)", risk_if_mixed="PIM notes/tokenizer/shared semantics版本错配导致模型看到自相矛盾证据语义（PC-03/PC-04）",
        acceptance_test="profile manifest JSON recorded in run metadata; hash assertions for all 5 components; prompt+token golden tests", **common)
    # shared core unchanged rows
    shared = [
        ("MIG-09", "state_machine/controller.py (core run loop, objective validation, correction/budget, LAST CHECK invocation, review permission, certainty, final label, report verbatim)", "V0/V1 identical except notes/candidate text; same run flow and validation calls", "shared core; keep single implementation; fix shared P0/P1 bugs there with regression for both A1 fast and B0 deep", "since V0/V1 core logic identical (diff only message strings), no need version split for control flow"),
        ("MIG-10", "state_machine/validation_pipeline.py", "V0/V1 byte-identical; objective measurement/primary_evidence/label validation", "shared; fix shared bugs (primary_evidence composite, uncalled negative, local未检测, tools exhausted, certainty) once for both modes", "same"),
        ("MIG-11", "utils/evidence_ledger.py", "V0/V1 byte-identical; numeric/threshold/attribution/direction checks", "shared; fix threshold scope/inequality/pronoun/feedback-trap bugs once; regression both A1 fast and B0 deep", "same"),
        ("MIG-12", "utils/parser.py", "V0/V1 byte-identical; format/protocol/verdict parsing", "shared; fast/deep both use normal/final; fix bare-verdict contract centrally; do not branch parser per mode unless explicit protocol", "same"),
        ("MIG-13", "state_machine/final_status.py; halting_v3.py; abstention_reasons.py; investigation_state.py; investigation_audit.py", "V0/V1 byte-identical; status/budget/audit/abstention", "shared; fix fast verdict_validation_failed propagation/abstention misclassification once; preserve v3 halting", "same"),
        ("MIG-14", "state_machine/coverage.py; certainty.py; synthesis_report.py; candidate_regions.py; evidence_rectifier.py", "V0/V1 byte-identical; LAST CHECK coverage/certainty/synthesis/candidates/rectifier", "shared; do not alter semantics in migration; cert non-blocking bug fix if approved", "same"),
        ("MIG-15", "config.py / main.py / runtime_profiles.py", "V0/V1 same budgets/max_new_tokens/vLLM profile; V1 only runtime commit", "add explicit profile selection & metadata recording; keep MAX_MODEL_TURNS=6, MAX_EXPERT_CALLS=5, max_new_tokens 1024/2048, synthesis1024, vLLM settings unchanged for freeze", "new profile manifest only"),
    ]
    for mid, file, beh, rec, risk in shared:
        add(migration_id=mid, file=file, function_or_area="shared core/unchanged", v0_behavior=beh, v1_behavior="identical (verified git diff main..fca1e19e only 6 files changed)", changed_in_14197=False,
            fast_A1_needs="shared", deep_B0_needs="shared", classification="shared_unchanged_core",
            recommended_implementation=rec, isolation_switch="none needed; version-independent shared core", risk_if_mixed=risk,
            acceptance_test="unit tests plus CPU replay golden; shared fix regression on both fast/deep arms", affected_validation="shared; fixes apply both modes")
    # Explicit profile manifest row
    add(migration_id="MIG-16", file="(new) runtime profile manifest / config", function_or_area="explicit frozen profile A1fast+B0deep",
        v0_behavior="N/A", v1_behavior="V1 has no profile switch; global code change affects both fast/deep",
        fast_A1_needs="fast: prompt=V1 bbe0e3e86fce3431, semantics=V1 shared block, tokenizer=V1, notes=V1, synthesis not_run, candidate_policy unused",
        deep_B0_needs="deep: prompt=V0 8270f418371e3fea, synthesis=V0 aad42ae1eeb5f3dd, semantics absent, tokenizer=V0, notes=V0, candidate_policy=V0",
        classification="recommended_design", recommended_implementation="Define one immutable profile manifest with fields {fast_prompt_version, deep_prompt_version, synthesis_prompt_version, shared_semantics_mode, tokenizer_profile, controller_notes_profile, candidate_policy_profile} and record it in metadata; CLI flag selects pre-declared profile only (no arbitrary per-session mixing); default for freeze = A1_FAST_V1 + B0_DEEP_V0; CPU hash tests guard it.",
        isolation_switch="single explicit frozen profile, not per-request ad hoc flags", risk_if_mixed="silent version mixing / irreproducible hashes",
        acceptance_test="CPU-only profile manifest validation + prompt/synthesis/token/note golden hashes; verify run metadata records profile id; no code path reads V1 deep prompt when profile=combo", affected_validation="cross-mode isolation; shared validation fixes versioned via code commit/tests")
    A.write_csv(A.AUDIT / "version_migration_matrix.csv", rows)
    A.write_json(A.AUDIT / "analysis/migration_summary.json", {
        "schema": "version_migration_matrix/1", "rows": len(rows),
        "files_changed_v0_v1": ["mllm/evidence_semantics.py", "mllm/legacy_fast_policy.py", "mllm/message_builder.py", "state_machine/candidate_policy.py", "state_machine/controller.py", "state_machine/evidence_tokenizer.py"],
        "unchanged_validation_core": ["validation_pipeline.py", "utils/evidence_ledger.py", "utils/parser.py", "state_machine/final_status.py", "state_machine/halting_v3.py", "state_machine/abstention_reasons.py", "state_machine/investigation_state.py", "state_machine/investigation_audit.py", "utils/certainty.py", "state_machine/coverage.py", "state_machine/synthesis_report.py", "state_machine/candidate_regions.py", "state_machine/evidence_rectifier.py"],
        "recommended_profile": {"fast": "V1_14197 (d8599964 fast prompt; fca1e19e deep diff doesn't change fast prompt)", "deep": "V0_14196 (e2ee3d4f/7fc5e05b)", "note": "fast prompt hash unchanged between d8599964 and fca1e19e (d8599964..fca1e19e only message_builder deep JOINT_GUIDANCE +10/-1)"}})
    print("migration rows", len(rows))


if __name__ == "__main__":
    main()
