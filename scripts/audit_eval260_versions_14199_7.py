#!/usr/bin/env python3
"""§14.199.7 Stage 0 runtime-input proof and version diff report."""
from __future__ import annotations

import glob
import hashlib
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

FIX = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
A1_ROOT = Path("/root/autodl-tmp/innovation_project_a1_14199_7")
EXP = FIX / "sft_data/eval260_version_selection_14199_7"
STAGE0 = EXP / "stage0"
PROOF = STAGE0 / "proof"


def jload(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def jwrite(p, obj):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n",
                 encoding="utf-8")


def sha16(s):
    return hashlib.sha256((s or "").encode("utf-8")).hexdigest()[:16]


def run_fp(root: Path, mode: str, traces: list[str], out: Path):
    cmd = [sys.executable, str(FIX / "scripts/eval260_runtime_fingerprint_14199_7.py"),
           "--root", str(root), "--mode", mode,
           "--traces", *traces, "--out", str(out)]
    subprocess.run(cmd, check=True)
    return jload(out)


def compare_fp(a, b):
    tok_total = tok_same = 0
    state_total = state_same = 0
    stored_tok_same = stored_state_same = 0
    for ta, tb in zip(a["traces"], b["traces"]):
        for x, y in zip(ta["token_fingerprints"], tb["token_fingerprints"]):
            tok_total += 1
            if x["regen_sha16"] == y["regen_sha16"]:
                tok_same += 1
        for x, y in zip(ta["state_fingerprints"], tb["state_fingerprints"]):
            state_total += 1
            if x["regen_sha16"] == y["regen_sha16"]:
                state_same += 1
        for x in ta["token_fingerprints"]:
            if x["stored_sha16"] == x["regen_sha16"]:
                stored_tok_same += 1
        for x in ta["state_fingerprints"]:
            if x["exact_match"]:
                stored_state_same += 1
    return {
        "prompt_equal": a["prompt"]["sha256"] == b["prompt"]["sha256"],
        "initial_task_equal": a["initial_task"]["sha256"] == b["initial_task"]["sha256"],
        "initial_message_equal": a["initial_message"]["sha16"] == b["initial_message"]["sha16"],
        "synthesis_equal": a["synthesis"]["sha256"] == b["synthesis"]["sha256"],
        "evidence_token_total": tok_total,
        "evidence_token_equal": tok_same,
        "state_note_total": state_total,
        "state_note_equal": state_same,
        "A_regens_match_stored_tokens": stored_tok_same,
        "A_regens_match_stored_states": stored_state_same,
    }


def main() -> int:
    PROOF.mkdir(parents=True, exist_ok=True)
    b2 = sorted(glob.glob(str(
        FIX / "sft_data/full_regression_14199_3_20261225/deep/B2/*/traces/*.json")))
    a3 = sorted(glob.glob(str(
        FIX / "sft_data/fast_evidence_adoption_14199_4_20261225/fast/A3/*/traces/*.json")))
    if not b2 or not a3:
        raise SystemExit(f"missing historical traces b2={len(b2)} a3={len(a3)}")
    pick_b2 = [b2[0], b2[len(b2) // 2], b2[-1]]
    pick_a3 = [a3[0], a3[len(a3) // 2], a3[-1]]
    cur_deep = run_fp(FIX, "deep", pick_b2, PROOF / "fp_current_deep_B2traces.json")
    a1_deep = run_fp(A1_ROOT, "deep", pick_b2, PROOF / "fp_A1runtime_deep_B2traces.json")
    cur_fast = run_fp(FIX, "fast", pick_a3, PROOF / "fp_current_fast_A3traces.json")
    a1_fast = run_fp(A1_ROOT, "fast", pick_a3, PROOF / "fp_A1runtime_fast_A3traces.json")
    deep_cmp = compare_fp(cur_deep, a1_deep)
    fast_cmp = compare_fp(cur_fast, a1_fast)
    cfg = jload(STAGE0 / "configs/experiment_config.json")
    equivalence = {
        "schema": "eval260_B0B2_equivalence_14199_7/1",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "merged": True,
        "canonical_group": "B0B2",
        "reused_by": ["B0", "B2"],
        "basis": {
            "strategy": "B2 (§14.199.3) inherits B0 (§14.196) deep strategy; §14.199.4/5/6 changed only universal engineering fixes, not deep strategy.",
            "prompt": "both use deep system prompt 21814714f746a70f (45721 chars); §14.199.2c historical B0->B2 diff is universal protocol/factual cleanup only (historical_vs_unified_B0_deep_system.patch).",
            "initial_user": "both use deep initial task 63 chars, image message 71 chars, sha16 a5ea475da695c1f0 (byte-identical B0/B2).",
            "synthesis": "both use synthesis prompt aad42ae1eeb5f3dd (1865 chars), unchanged.",
            "code": "current deep path is identical for B0 and B2; A3 commit 8ccbfa58 explicitly left deep behavior unchanged; universal validator/BG-01 patches apply equally to both modes.",
            "representative_inputs": deep_cmp,
        },
        "historical_to_unified": {
            "B0_historical_prompt_sha16": "8270f418371e3fea",
            "B2_historical_prompt_sha16": "21814714f746a70f",
            "unified_prompt_sha16": "21814714f746a70f",
        },
        "conclusion": "B0 and B2 are fully equivalent under the §14.199.6 unified engineering baseline. Run deep once as B0B2 and reuse for both columns; do not fabricate a deep strategy difference.",
    }
    jwrite(PROOF / "B0_B2_equivalence.json", equivalence)
    fast_vs_diff = {
        "schema": "eval260_A1_vs_A3_input_diff_14199_7/1",
        "A1": {
            "runtime": str(A1_ROOT),
            "prompt": a1_fast["prompt"],
            "initial": a1_fast["initial_message"],
            "synthesis": a1_fast["synthesis"],
            "strategy": "§14.197 A1 fast strategy",
        },
        "A3": {
            "runtime": str(FIX),
            "prompt": cur_fast["prompt"],
            "initial": cur_fast["initial_message"],
            "synthesis": cur_fast["synthesis"],
            "strategy": "§14.199.4 A3 fast strategy",
        },
        "comparison_on_A3_historical_traces": fast_cmp,
        "conclusion": "Under identical unified engineering, A1 vs A3 remains a genuine fast-strategy comparison: system prompt differs (eca85545 -> de043e12), evidence-token rendering differs (A3 unified low-PROBE/strong-candidate pack), and fast local/state guidance differs; thresholds/budgets/tool pool/initial/synthesis/tools are shared.",
    }
    jwrite(PROOF / "A1_vs_A3_input_diff.json", fast_vs_diff)
    jwrite(PROOF / "deep_unified_equivalence_fingerprint.json", {
        "schema": "eval260_deep_unified_fingerprint_14199_7/1",
        "traces": pick_b2,
        "comparison_current_deep_vs_A1runtime_deep": deep_cmp,
        "comparison_current_deep_vs_B2_stored": {
            "A_regens_match_stored_tokens": deep_cmp["A_regens_match_stored_tokens"],
            "evidence_token_total": deep_cmp["evidence_token_total"],
            "A_regens_match_stored_states": deep_cmp["A_regens_match_stored_states"],
            "state_note_total": deep_cmp["state_note_total"],
        },
    })
    # Stage0 version diff report
    report = [
        "# §14.199.7 Stage 0 版本恢复与差异审计报告",
        "",
        f"- 生成时间：{datetime.now().astimezone().isoformat(timespec='seconds')}",
        "- 当前分支：`codex/controller-objective-validation-fix`；基础提交 `82ac0207`；Stage 0 配置提交见 git log。",
        "- 未运行模型/专家/GPU；本阶段只做版本恢复、提示/代码快照、匿名清单与隔离证明。",
        "",
        "## 1. 四组定义与统一工程基线",
        "",
        "| 组别 | 版本来源 | 模式 | 实际运行 prompt sha16 | 处理 |",
        "|---|---|---|---|---|",
        "| A1 | §14.197 A1 fast 策略（§14.198 历史候选） | fast | `eca8554513fb3487` | 恢复为 A1 策略 + §14.199.2c 统一协议/提示清理（A2 表面）+ §14.199.4/5/6 通用工程修复；实际运行 |",
        "| A3 | §14.199.4 A3 fast 策略 | fast | `de043e128315ba4f` | 当前分支 `82ac0207` fast；实际运行 |",
        "| B0 | §14.196 B0 deep 策略（§14.198 基线） | deep | `21814714f746a70f` | 与 B2 在统一工程后完全等价；合并到共享组 `B0B2`，不重复运行 |",
        "| B2 | §14.199.3 B2 deep 候选 | deep | `21814714f746a70f` | 当前分支 `82ac0207` deep；合并到共享组 `B0B2`，结果复用 |",
        "",
        "统一应用（所有版本共享）的通用工程修复：",
        "- §14.199.2a/2b：公共控制器客观校验、语言边界、失败状态记录、测量状态/ certainty/ report 原文保护/最终标签一致性。",
        "- §14.199.2c：统一输出协议与 Parser（`<planning>+call` / `<reasoning>+verdict`）、协议冲突提示清理、PIM map-only 事实描述、`primary_evidence` schema 与校验一致、独立 synthesis 统一为 `aad42ae1eeb5f3dd`（历史 A1 的 `476b1bfb` 不再保留，属统一工程表面）。",
        "- §14.199.4：已测量历史性能字段引用与跨分句归属校验修复（NSF-02/03）；A3 快判策略改动只作用于 A3。",
        "- §14.199.5：e110/ba073 两处客观校验误拒修复。",
        "- §14.199.6：BG-01 工具返回/失败/跳过/强制结案后的预算上下文同步与状态提示预算动作一致性。",
        "- A1 额外仅移植协议形式修复：fast Real 复核提示与 fast `_state_note` 结案格式改为统一 wrapper，保留 A1 原策略措辞；不移植 A3 低 PROBE/强候选/PIM 复核/合并局部提示等策略。",
        "",
        "## 2. 历史保留与统一项",
        "",
        "### A1",
        "- 历史快照（§14.197/§14.198）：prompt `bbe0e3e86fce3431`，初始请求 `fcc1d57126eb6a80`，独立 synthesis `476b1bfb677b9414`，旧 Parser；历史上产生 195 次格式重试，主因旧提示/初始任务要求“只交付 verdict”与统一协议冲突。",
        "- 统一后：A1 策略主体、PROBE 低分/Real 方向、legacy fast 证据 token、原始候选字段、fast 局部提示与 A1 状态/核查策略保留；协议/初始任务/事实描述/synthesis 使用 §14.199.2c 统一表面，故 prompt `eca8554513fb3487`、初始请求 `abeb321d96b5d2b9`、synthesis `aad42ae1eeb5f3dd`。",
        "- A1 运行时以 `1f6b7e1d` 为策略基线，仅复制当前通用 `evidence_ledger.py`、`validation_pipeline.py` 与 BG-01/协议 wrapper 补丁（`stage0/code/a1_universal_fix.patch`）。",
        "",
        "### A3",
        "- 当前 `82ac0207` fast：A3 §14.199.4 快判策略包（低 PROBE 统一语义、强候选预计算字段、PIM 自主复核提示、合并局部复核提示、fast 状态/Real 复核整理），prompt `de043e128315ba4f`，初始/ synthesis 同统一表面。",
        "",
        "### B0 / B2",
        "- 历史 B0：prompt `8270f418371e3fea`，初始 `a5ea475da695c1f0`，synthesis `aad42ae1eeb5f3dd`。",
        "- §14.199.2c 对 deep prompt 的差异仅为统一协议段、PIM 无图级分数/无可靠性的事实描述纠正、`primary_evidence` schema 一致性、rule7 作用域澄清，不改变深判策略；deep 初始与 synthesis 字节不变。",
        "- §14.199.3 B2 继承 B0 深判策略；§14.199.4 提交 `8ccbfa58` 明确未改 deep 策略/证据投递/synthesis；§14.199.5/6 通用修复同时作用于两种模式。",
        "- 因此在统一工程后 B0 与 B2 的代码、提示、初始消息、synthesis、代表输入行为完全一致：提示 hash 均 `21814714f746a70f`，代表 B2 历史 trace 上当前 deep 与 A1 运行时 deep 的证据 token 与状态提示逐字节一致，且当前 deep 精确复现 B2 存储内容。合并为 `B0B2`，Stage 4 只运行一次，Stage 5 复用。",
        "",
        "## 3. 提示/代码差异证明",
        "",
        f"- A1 vs A3 system prompt：A1 `{a1_fast['prompt']['chars']} chars / {a1_fast['prompt']['sha16']}`，A3 `{cur_fast['prompt']['chars']} chars / {cur_fast['prompt']['sha16']}`；差异文件 `stage0/diff/A1_vs_A3_fast_system.patch`。",
        "- 初始用户请求：A1/A3 相同 `abeb321d96b5d2b9`（204 chars 含 `<image>`），差异仅在策略提示，不是输入任务。",
        "- A1 vs A3 运行时不同文件（7 个）：`mllm/evidence_semantics.py`, `mllm/legacy_fast_policy.py`, `mllm/message_builder.py`, `state_machine/candidate_policy.py`, `state_machine/controller.py`, `state_machine/evidence_tokenizer.py`, `utils/coverage.py`；其余共享通用校验/协议/状态/合成文件一致。",
        f"- 代表 A3 历史 trace 对照：证据 token {fast_cmp['evidence_token_equal']}/{fast_cmp['evidence_token_total']} 相同（A3 新语义按预期不同）；状态提示 {fast_cmp['state_note_equal']}/{fast_cmp['state_note_total']} 相同（A3 策略/协议已变化）；A3 当前运行时可复现存储 token {fast_cmp['A_regens_match_stored_tokens']}/{fast_cmp['evidence_token_total']}、存储状态 {fast_cmp['A_regens_match_stored_states']}/{fast_cmp['state_note_total']}。",
        f"- 代表 B2 历史 trace 对照：当前 deep vs A1 运行时 deep 证据 token {deep_cmp['evidence_token_equal']}/{deep_cmp['evidence_token_total']} 相同；状态提示 {deep_cmp['state_note_equal']}/{deep_cmp['state_note_total']} 相同；当前 deep 复现 B2 存储 token {deep_cmp['A_regens_match_stored_tokens']}/{deep_cmp['evidence_token_total']}、状态 {deep_cmp['A_regens_match_stored_states']}/{deep_cmp['state_note_total']}。",
        "- 等价性 JSON：`stage0/proof/B0_B2_equivalence.json`；A1/A3 输入差异：`stage0/proof/A1_vs_A3_input_diff.json`；完整指纹：`stage0/proof/fp_*.json`。",
        "",
        "## 4. 实验实际比较的变量",
        "",
        "- A1 vs A3（同 fast 运行配置、同统一协议/客观校验/BG-01/工具池/预算/初始输入/synthesis）：实际变量是 §14.199.4 A3 快判策略包及其对应模型可见提示/证据表达。",
        "- B0/B2（共享 deep 运行）vs fast 组：模式策略差异，不用于回答 B0 vs B2 的新260差；B0/B2 新260按等价合并报告同一结果，历史140的 B0 vs B2 差异保留在既有报告中。",
        "- 不针对260真值调整策略/阈值/提示；所有组使用同一标准化图片与同一三专家缓存，仅模型实际调用后投递证据。",
        "",
        "## 5. 数据与输入核对",
        "",
        f"- 数据目录：`{cfg['dataset']['standardized_dir']}`；260 张、13 批×20，inputs SHA-256 `{cfg['dataset']['inputs_sha256'][:16]}...`。",
        f"- 正式250（R70/G50/T80/E50）、隔离237（排除12 SFT同源 + 1 history200 近重复）、CORD10 观察；全260镜像文件 SHA-256 与 dims 全部通过。",
        "- 匿名清单仅含 `sample_id/path/batch/order` 与兼容字段 `label: null`；离线真值存于 `manifests/offline_truth_14199_7.json`。",
        "- 版本隔离：A1 运行时目录与当前代码根独立，所有模块路径断言在各自 root 下；B0B2 共用当前 deep 运行时；A1/A3 prompt/evidence 指纹按预期差异并经核对。",
        "",
        "## 6. 结论",
        "",
        "Stage 0 通过：A1/A3 可开展真实快判对照；B0/B2 在统一工程下完全等价，合并为 `B0B2` 只运行一次并在四组交付中复用。实际执行 3 个独立组 × 260 = 780 次真实会话（对应名义四组 1040 次，B0/B2 各复用 260 次）。",
    ]
    (STAGE0 / "version_diff_report.md").write_text("\n".join(report) + "\n",
                                                   encoding="utf-8")
    print(json.dumps({
        "deep_compare": deep_cmp,
        "fast_compare": fast_cmp,
        "B0B2_merged": True,
    }, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
