#!/usr/bin/env python3
"""Generate REPORT_14199_10.md from the §14.199.10 analysis artifacts."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
EXP10 = ROOT / "sft_data/final_base_freeze_14199_10_20261226"
AN = EXP10 / "analysis"
OUT = EXP10 / "REPORT_14199_10.md"


def jload(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


M = jload(AN / "metrics_14199_10.json")
ROWS = jload(AN / "per_image_14199_10.json")
VAL = jload(AN / "run_validation_14199_10.json")
CONS = jload(AN / "consistency_verification_14199_10.json")
ENV = jload(EXP10 / "environment_audit_14199_10.json")

ROW = {(r["set"], r["sample_id"]): r for r in ROWS}
S1 = [r for r in ROWS if r["set"] == "stage1_deep8"]
F16 = [r for r in ROWS if r["set"] == "stage2_fast16"]
D16 = [r for r in ROWS if r["set"] == "stage2_deep16"]

NOTES = {
    "e2928dc7d2111dc478cd":
        "权限一致：LAST CHECK coverage_review 为 normal，允许重测；模型调用 TruFor（c1 响应 .932/可靠性 .905）后改判 Fake/Tampered，接受；certainty 由 Uncertain 修正为 null/合法后通过。原 01/05 误报与互斥反馈不再出现。",
    "67b90ce369425e70dd01":
        "接受但模型判断错误（Real/Not tampered；真值 Fake/Tampered）；无 SF/误拒。无 LAST CHECK（KI-14199.8-06 未修，单专家强候选 c2 未触发复核），属保留的模型/策略缺口。",
    "6536ada654766bb961b3":
        "报告字段本就正确且逐字保留；反馈精确定位 reasoning 中“局部编辑尚未测量”，模型改写后 accept。最终 Fake/Uncertain 是模型对局部证据的语义选择（局部 FN 弃权），非工程阻塞。",
    "cd2cc0a2ca486160ad87":
        "接受 Fake/Tampered；原 KI-02 `misattributed_field` 误报（覆盖图像 22.2% 误配 reliability）不再出现；报告逐字保留。",
    "3f2d77518d747525baf6":
        "接受但局部错误（Fake/Not tampered；真值 Tampered）；probe>trufor>pim，格式重试/截断各 1（与历史相同的模型重复退化，重试后合法）；强候选 c1 未被 LAST CHECK 列全（KI-14199.8-06），非误拒。",
    "aa47004b12ee417c71d1":
        "同 6536：定位 reasoning 后纠正并发接受（Real/Uncertain）；报告逐字保留；局部 Uncertain 为模型判断选择（真值 Not tampered，局部弃权）。",
    "b82d43efc82e42278891":
        "接受 Real/Uncertain（局部弃权）；probe>trufor>pim；无 SF。原 KI-01 误报不再出现；局部 Uncertain 与 KI-14199.8-06 复核范围仍属保留局限。",
    "310b6dc725250979af48":
        "模型 raw 标签正确（Real/Not tampered）但最终 SF `correction_evidence_reference_failed`：模型原文把 c2=.573581、c3=.553584 写成“均低于 .57”（数值错误）；反馈后改写为“均高于 .57 的表述错误，实际数值为…”仍把错误比较句作为引用留在正文，校验器继续检出 `comparison_inequality_mismatch`（c3 .553584 不> .57），纠正未采纳。属模型/language-boundary 残留，不是 §14.199.9 工程回归。",
    "60feddb8a8951dce484b":
        "deep：接受 Real/Not tampered；LAST CHECK 发现“区域响应最高 .621”误归属（实为 c1 reliability .621015，c2/c1 response 最高 .610；真阳性 KI-02 类字段误引），模型在正常第 6 轮改为 .610 后通过，报告逐字保留。fast：objective `available_tools_claimed_exhausted`（仍有 PIM 但称无剩余工具）被检出，纠正后接受，报告逐字保留。",
    "a0f2c3291742ec7002bc":
        "fast 正确接受 Real（旧 probe→新 probe>trufor，结论不变）；deep 由旧 Uncertain/Uncertain 改进为 Real/Not tampered 正确（局部由弃权变 TN）；certainty 原为 Low 在 Uncertain 下非法，经反馈修正后通过。",
    "9cf7935fef27d9d33044":
        "两端均接受 Real/Uncertain（总体正确、局部弃权）；deep probe>trufor>pim；无 SF/误拒。",
    "4749ec355dfd54067600":
        "两端均接受 Fake/Not tampered（真值 Real/Not tampered，模型整体误判）；deep probe>trufor>pim；无工程异常。",
    "379ce782c88dfbff9b1d":
        "两端接受 Fake/Uncertain（总体正确、局部弃权）；deep 报告残留“局部编辑尚未测量”被检出，普通轮耗尽后使用 1 次 extra-final-only 重写报告，pass_after_correction；报告原文保护与纠正采纳生效。",
    "3ba701d5c397cbe18696":
        "两端接受 Real/Not tampered（真值 Fake/Not tampered，模型整体误判，边界样本）；无 SF。",
    "f64a15ab491e51e076f9":
        "两端接受 Real/Not tampered（真值 Fake，强候选被模型排除；保留模型/策略局限）；deep probe>trufor>pim。",
    "f87b47b12359394a27e3":
        "两端接受 Fake/Uncertain（总体正确、局部弃权）；deep 早轮 `local_judgment_without_measurement` 被有效阻止，后补测 TruFor；未再调用 PIM（3→2 calls），仍正确；旧 KI-01 类条件/能力句未误报。",
    "bd726a6f5323fdb28f2e":
        "两端接受 Fake/Tampered 正确；deep 第 2 轮未测即判局部被 `local_judgment_without_measurement` 阻止，随后 TruFor 强证据支持 Tampered。",
    "48296871a54e549f5c08":
        "fast 由旧 Real 误判纠正为 Fake 正确（probe>trufor）；deep 正常轮发现 local=Tampered/overall=Real 的标签冲突（objective `local_tampered_overall_not_fake`），模型按反馈改判 Fake/Tampered 后通过；报告逐字保留。",
    "05a66868a8c2ef3f261f":
        "两端接受 Fake/Tampered 正确；deep probe>trufor>pim 同区重叠合并（strong candidate）。",
    "57961eda3adda28d0c48":
        "两端接受 Real/Not tampered（真值 Fake/Tampered，模型错误）；deep PIM 已测但未采纳强局部证据（保留局限）；无 SF。",
    "9eb07ddcb1b4935de3f0":
        "两端接受 Fake/Tampered 正确；deep TruFor 强候选采纳。",
    "f68a82ddc1f68abc8490":
        "fast 由旧 Uncertain 改为 Fake 正确（probe only）；deep 接受 Uncertain/Uncertain（合理/策略弃权）；certainty 原非空经 format correction 改为 null，报告逐字保留；无 SF。",
    "8e9b87df00b439e563f7":
        "fast/deep 均接受 Uncertain/Uncertain（真值 Fake/Tampered，弃权）；certainty 经反馈改为 null；fast 少调一次 TruFor（2→1）仍弃权；deep 无 SF。",
    "40d2f44ac7c8b8528ebd":
        "两端接受 Real/Not tampered（真值 Fake/Tampered，模型错误）；deep PIM 分歧未采纳；无工程异常。",
}

FAST_NOTES = {
    "60feddb8a8951dce484b": "fast 接受 Real；objective `available_tools_claimed_exhausted`（仍有 PIM 但称无剩余工具）被检出并纠正，报告逐字保留。",
    "a0f2c3291742ec7002bc": "fast 正确接受 Real（旧 probe→新 probe>trufor，结论不变）。",
    "9cf7935fef27d9d33044": "fast 接受 Real（总体正确）。",
    "4749ec355dfd54067600": "fast 接受 Fake（真值 Real，模型整体误判）；无工程异常。",
    "379ce782c88dfbff9b1d": "fast 接受 Fake（总体正确）；无工程异常。",
    "3ba701d5c397cbe18696": "fast 接受 Real（真值 Fake，模型整体误判，边界样本）。",
    "f64a15ab491e51e076f9": "fast 接受 Real（真值 Fake，模型整体误判；保留局限）。",
    "f87b47b12359394a27e3": "fast 接受 Fake（总体正确）；无工程异常。",
    "bd726a6f5323fdb28f2e": "fast 接受 Fake 正确。",
    "48296871a54e549f5c08": "fast 由旧 Real 误判纠正为 Fake 正确（probe>trufor）。",
    "05a66868a8c2ef3f261f": "fast 接受 Fake 正确。",
    "57961eda3adda28d0c48": "fast 接受 Real（真值 Fake，模型整体误判）。",
    "9eb07ddcb1b4935de3f0": "fast 接受 Fake 正确。",
    "f68a82ddc1f68abc8490": "fast 由旧 Uncertain 改为 Fake 正确（probe only）。",
    "8e9b87df00b439e563f7": "fast 接受 Uncertain（弃权）；旧 probe>trufor 减为新 probe（2→1 calls），结论不变；certainty 修正为 null。",
    "40d2f44ac7c8b8528ebd": "fast 接受 Real（真值 Fake，模型整体误判）；无工程异常。",
}
DEEP_NOTES = {
    "60feddb8a8951dce484b": "deep 接受 Real/Not tampered；LAST CHECK 发现“区域响应最高 .621”误归属（实为 c1 reliability .621015，c2/c1 response 最高 .610；真阳性 KI-02 类字段误引），模型第 6 轮改为 .610 后通过；报告逐字保留；PIM 未调用（3→2 calls）。",
    "a0f2c3291742ec7002bc": "deep 由旧 Uncertain/Uncertain 改进为 Real/Not tampered 正确（局部由弃权变 TN）；certainty 原为 Low 在 Uncertain 下非法，经反馈修正后通过。",
    "9cf7935fef27d9d33044": "deep 接受 Real/Uncertain（总体正确、局部弃权）；probe>trufor>pim。",
    "4749ec355dfd54067600": "deep 接受 Fake/Not tampered（真值 Real/Not tampered，模型整体误判）；probe>trufor>pim。",
    "379ce782c88dfbff9b1d": "deep 接受 Fake/Uncertain（总体正确、局部弃权）；报告残留“局部编辑尚未测量”被检出，普通轮耗尽后使用 1 次 extra-final-only 重写，pass_after_correction；报告原文保护生效。",
    "3ba701d5c397cbe18696": "deep 接受 Real/Not tampered（真值 Fake/Not tampered，模型整体误判）；无 SF。",
    "f64a15ab491e51e076f9": "deep 接受 Real/Not tampered（强候选被模型排除；保留局限）；probe>trufor>pim。",
    "f87b47b12359394a27e3": "deep 接受 Fake/Uncertain（总体正确、局部弃权）；早轮 local_judgment_without_measurement 被阻止后补测 TruFor；未调 PIM（3→2 calls）；旧 KI-01 类条件/能力句未误报。",
    "bd726a6f5323fdb28f2e": "deep 接受 Fake/Tampered 正确；第 2 轮未测即判局部被 local_judgment_without_measurement 阻止，随后 TruFor 强证据支持 Tampered。",
    "48296871a54e549f5c08": "deep 接受 Fake/Tampered；正常轮发现 local=Tampered/overall=Real 标签冲突（objective local_tampered_overall_not_fake），按反馈改判后通过；报告逐字保留。",
    "05a66868a8c2ef3f261f": "deep 接受 Fake/Tampered 正确；probe>trufor>pim 同区重叠合并（strong candidate）。",
    "57961eda3adda28d0c48": "deep 接受 Real/Not tampered（真值 Fake/Tampered，模型错误）；PIM 已测但未采纳强局部证据（保留局限）；无 SF。",
    "9eb07ddcb1b4935de3f0": "deep 接受 Fake/Tampered 正确；TruFor 强候选采纳。",
    "f68a82ddc1f68abc8490": "deep 接受 Uncertain/Uncertain（策略弃权）；certainty 原非空经 format correction 改为 null；报告逐字保留；无 SF。",
    "8e9b87df00b439e563f7": "deep 接受 Uncertain/Uncertain（弃权）；certainty 经反馈改为 null；无 SF。",
    "40d2f44ac7c8b8528ebd": "deep 接受 Real/Not tampered（真值 Fake/Tampered，模型错误）；PIM 分歧未采纳；无工程异常。",
}


def fmt(v):
    return "—" if v is None else str(v)


def mtable():
    rows = []
    for key, label in [
        ("stage1_deep8_new", "8专项-新(deep8)"),
        ("stage1_deep8_historical_14199_7", "8专项-历史§14.199.7"),
        ("stage2_fast16_new", "16快-新(A3)"),
        ("stage2_fast16_historical_14199_7", "16快-历史A3"),
        ("stage2_deep16_new", "16深-新(B2)"),
        ("stage2_deep16_historical_14199_7", "16深-历史B0B2"),
    ]:
        v = M["sets"][key]
        f = v["formal"]
        l = v.get("local_formal")
        if l:
            loc = (f"TP{l['tp']}/FP{l['fp']}/FN{l['fn']}/TN{l['tn']}；"
                   f"P {fmt(l['precision'])}/R {fmt(l['recall'])}/F1 {fmt(l['f1'])}；"
                   f"局部弃权{l.get('abstain')}/局部SF{l.get('system_failure')}")
        else:
            loc = "—（fast 无局部判断）"
        rows.append(
            f"| {label} | {v['n']} | {f['correct']} ({f['accuracy']*100:.2f}%) | "
            f"{f['wrong']} | {f['abstain']} | {f['system_failure']} | "
            f"{fmt(f['real_precision'])}/{fmt(f['real_recall'])}/{fmt(f['real_f1'])} | "
            f"{fmt(f['fake_precision'])}/{fmt(f['fake_recall'])}/{fmt(f['fake_f1'])} | {loc} |")
    return "\n".join(rows)


def eng_table():
    rows = []
    for key, label in [
        ("stage1_deep8_new", "8专项"),
        ("stage2_fast16_new", "16快"),
        ("stage2_deep16_new", "16深"),
    ]:
        v = M["sets"][key]
        e = v["engineering"]
        rows.append(
            f"| {label} | {e['expert_calls_total']}（均{e['expert_calls_mean']}） | "
            f"{e['trufor_called_n']} | {e['pim_called_n']}/{e['pim_call_count_total']} | "
            f"{e['first_tool_counts'].get('probe',0)} | "
            f"{e['last_check_triggered_n']}触发/{e['last_check_checks_total']}检查/重测触发{e['trigger_last_check_retest']} | "
            f"{e['correction_events']}事件；尝试{e['correction_attempted_n']}/采纳{e['correction_adopted_n']} | "
            f"{e['format_retries']}（{e['format_retry_sessions']}会话） | "
            f"{e['truncated_calls']} | {e['forced_conclusion_turns']} | "
            f"{e['budget_exhausted_n']} | {e['extra_final_only_used_n']} | "
            f"{e['protocol_violations']} | {e['input_tokens']}/{e['generated_tokens']} | "
            f"{e['elapsed_sum_s']}（均{round(e['elapsed_sum_s']/v['n'],2)}） | "
            f"{e['peak_vram_gb_max']}/批次{e.get('batch_peak_vram_gb')} | "
            f"{e['synthesis_completed_n']} | {e['bg01_stale_notes']} |")
    return "\n".join(rows)


def stage1_table():
    lines = [
        "| 样本 | 组/真值 | 历史 formal/local/SF | 新 formal/local(接受/SF) | 调用顺序(旧→新) | LC | 纠错(event/att/adopt) | retry/trunc | token in/gen | 耗时s(旧→新) | 说明 |",
        "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in S1:
        sid = r["sample_id"]
        lines.append(
            f"| `{sid[:10]}` | {r['group']}/{r['truth_overall']}/{r['truth_local']} | "
            f"{r['historical_formal_overall']}/{r['historical_formal_local']}/SF={r['historical_system_failure']} | "
            f"{r['new_formal_overall']}/{r['new_formal_local']} (acc={r['new_verdict_accepted']}, SF={r['new_system_failure']}"
            + (f", {r['new_failure_reason']}" if r['new_failure_reason'] else "") + ") | "
            f"{r['historical_executed_order']} → {r['new_executed_order']} | "
            f"{r['new_last_check_triggered']}({r['new_last_check_checks_n']}) | "
            f"{r['new_correction_events']}/{r['new_correction_attempted']}/{r['new_correction_adopted']} | "
            f"{r['new_format_retries']}/{r['new_truncated_calls']} | "
            f"{r['new_input_tokens']}/{r['new_generated_tokens']} | "
            f"{r['historical_elapsed_s']}→{r['new_elapsed_s']} | {NOTES[sid]} |")
    return "\n".join(lines)


def stage2_table(rows, deep):
    lines = [
        "| 样本 | 组/真值 | 历史 formal" + ("/local" if deep else "") + " | 新 formal"
        + ("/local" if deep else "") + " | 调用(旧→新) | LC | corr(e/a/ad) | retry/trunc | forced/budget | token in/gen | 耗时(旧→新) | 说明 |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        sid = r["sample_id"]
        old = r["historical_formal_overall"] + (
            "/" + str(r["historical_formal_local"]) if deep else "")
        new = r["new_formal_overall"] + (
            "/" + str(r["new_formal_local"]) if deep else "")
        lines.append(
            f"| `{sid[:10]}` | {r['group']}/{r['truth_overall']}"
            + (f"/{r['truth_local']}" if deep else "") + f" | {old} | {new} | "
            f"{r['historical_executed_order']} → {r['new_executed_order']} | "
            f"{r['new_last_check_triggered']}({r['new_last_check_checks_n']}) | "
            f"{r['new_correction_events']}/{r['new_correction_attempted']}/{r['new_correction_adopted']} | "
            f"{r['new_format_retries']}/{r['new_truncated_calls']} | "
            f"{r['new_forced_conclusion_turns']}/{r['new_budget_exhausted']} | "
            f"{r['new_input_tokens']}/{r['new_generated_tokens']} | "
            f"{r['historical_elapsed_s']}→{r['new_elapsed_s']} | {(DEEP_NOTES if deep else FAST_NOTES)[sid]} |")
    return "\n".join(lines)


def delta_table():
    out = []
    f16 = M["stage2_fast16_delta_new_minus_historical"]
    d16 = M["stage2_deep16_delta_new_minus_historical"]
    dl = M["stage2_deep16_local_delta_new_minus_historical"]
    out.append("| 集合 | formal correct | wrong | abstain | SF | Real P/R/F1 | Fake P/R/F1 | 局部 TP/FP/FN/TN | 局部 P/R/F1 |")
    out.append("|---|---|---|---|---|---|---|---|---|")
    for label, nk, ok in [
        ("16快", "stage2_fast16_new", "stage2_fast16_historical_14199_7"),
        ("16深", "stage2_deep16_new", "stage2_deep16_historical_14199_7"),
    ]:
        n, o = M["sets"][nk], M["sets"][ok]
        fn, fo = n["formal"], o["formal"]
        def d(a, b):
            return "—" if a is None or b is None else f"{round(a-b,4):+}"
        rpr = lambda f: f"{f['real_precision']}/{f['real_recall']}/{f['real_f1']}"
        fpr = lambda f: f"{f['fake_precision']}/{f['fake_recall']}/{f['fake_f1']}"
        if n.get("local_formal"):
            ln, lo = n["local_formal"], o["local_formal"]
            loc = (f"{ln['tp']-lo['tp']:+}/{ln['fp']-lo['fp']:+}/"
                   f"{ln['fn']-lo['fn']:+}/{ln['tn']-lo['tn']:+}")
            locf = (f"{d(ln['precision'],lo['precision'])}/"
                    f"{d(ln['recall'],lo['recall'])}/"
                    f"{d(ln['f1'],lo['f1'])}")
        else:
            loc = locf = "—"
        out.append(
            f"| {label} | {fn['correct']-fo['correct']:+} | {fn['wrong']-fo['wrong']:+} | "
            f"{fn['abstain']-fo['abstain']:+} | {fn['system_failure']-fo['system_failure']:+} | "
            f"{d(fn['real_precision'],fo['real_precision'])}/"
            f"{d(fn['real_recall'],fo['real_recall'])}/"
            f"{d(fn['real_f1'],fo['real_f1'])} | "
            f"{d(fn['fake_precision'],fo['fake_precision'])}/"
            f"{d(fn['fake_recall'],fo['fake_recall'])}/"
            f"{d(fn['fake_f1'],fo['fake_f1'])} | {loc} | {locf} |")
    return "\n".join(out)


def main():
    s1 = M["sets"]["stage1_deep8_new"]
    f16 = M["sets"]["stage2_fast16_new"]
    d16 = M["sets"]["stage2_deep16_new"]
    s1_eng = s1["engineering"]
    text = f"""# §14.199.10 小规模真实回归报告（8 深判专项 + 16 快 + 16 深，共 40 个真实会话）

- 生成日期：2026-12-26（Asia/Shanghai）
- 分支：`codex/controller-objective-validation-fix`；运行时基线：`ff2f5370`（§14.199.9 完成提交；§14.199.10 **未改任何运行时代码/提示词/阈值/策略**）。
- 任务性质：在复用的 §14.199.7 标准化输入、专家共享缓存、同一 Qwen3-VL-8B-Instruct Base 与推理配置上，完整重新启动真实 MLLM 会话。**不是 260 图正式成绩，不运行新的全量评测，不将离线回放推算当作正式成绩**。
- 冻结清单：`manifests/stage1_8deep.json`（sha256 `bd45607a…47c`，8 条）、`manifests/stage2_16.json`（sha256 `edafea20…c26`，16 条，R/G/T/E 各 4）；选择理由 `selection_reasons_14199_10.json`；环境审计 `environment_audit_14199_10.json`。
- 产物：`stage1/deep8/`、`stage2/fast16/`、`stage2/deep16/`（每目录 `records.json`、`traces/`、`run_meta.json`、`failures.json`/jsonl、`gpu_summary.json`）；分析 `analysis/{{metrics_14199_10.json,per_image_14199_10.csv/json,changes_14199_10.csv/json,run_validation_14199_10.json,consistency_verification_14199_10.json,test_results_14199_10.json,full_pytest_14199_10.log(本地ignored)}}`。
- 口径：全部指标由 `scripts/eval_metrics_confusion_14199_8.py`（§14.199.8 修正后混淆矩阵模块）计算；formal 仅验收通过裁决计正确，raw 保留模型提交的合法裁决（包括之后被客观校验拒绝者）；Uncertain/系统失败留在 recall 与 accuracy 分母；local 仅深判报告；fast 无局部字段。三组**分别**统计，不合并为一个“小样本总分”，更不冒充 260 图正式指标。

## 1. 运行与环境一致性

- 准备脚本 `scripts/prepare_small_regression_14199_10.py` 在运行前核验：HEAD=`ff2f5370ac2ad5d6578c57b26a3ab24f2b9eb15e`，tracked worktree clean（允许既有未跟踪数据目录与新建结果目录）；模型 `Qwen/Qwen3-VL-8B-Instruct` revision `0c351dd01ed87e9c1b53cbc748cba10e6187ff3b`，无 LoRA、非 Thinking、BF16 greedy；vLLM `0.35.0`；提示词哈希与 §14.199.7 一致（A3 `de043e128315ba4f` / 初始 `abeb321d96b5d2b9`；B0B2 `21814714f746a70f` / 初始 `a5ea475da695c1f0`；synthesis `aad42ae1eeb5f3dd`）。
- 三次真实运行结果：Stage1 deep8 `2026-12-26T11:50:04–11:58:42`，wall 469.911s（含启动 517.005s），8/8 records，0 failures；Stage2 fast16 `11:59:01–12:03:02`，wall 241.634s，16/16，0 failures；Stage2 deep16 `12:03:17–12:17:42`，wall 817.118s（含启动 864.198s），16/16，0 failures。
- `run_validation_14199_10.json`：三组 records/ID 完整、failures=0、每条 trace 的 prompt 哈希、初始用户任务、final verdict 均匹配；`config_checks` 逐项核对 runtime/profile/model/vLLM/缓存/并发等全部 true（deep: vllm_http/c4/Prefix Cache/batch-invariant/FLASH_ATTN/max_model_len=65536/gpu_mem_util=.78/max_num_seqs=4/max_num_batched_tokens=8192/limit_images=16/mm_processor_cache=4.0/seed=0；fast: shared_batch/c6/max_batch=6/batch_window_ms=500/memory_profile=auto/length_similarity_ratio=2.0/image+preprocess cache on/release none）。
- `consistency_verification_14199_10.json`：`ok=true`；40 条 trace 全部请求模式与记录 runtime 隔离正确（fast 无 synthesis、无 candidate_adoption_audit、last_check=false；deep 有 synthesis、candidate_adoption_audit、last_check=true；fast 记录 runtime=shared_batch，deep=vllm_http）；report_check 40/40 `verbatim_preserved=true, source=model, normalization_applied=false, fallback_generated=false`；protocol/unavailable/failed tool calls 均 0；runtime `.py` 相对 `ff2f5370` 无改动。
- 全量 CPU-only 测试（`CUDA_VISIBLE_DEVICES='' pytest -q`）：**2411 passed, 6 skipped, 2 warnings in 71.94s**（EXIT:0；本机无新增真实失败，与 §14.199.9 测试结果一致）。专家调用 100% 命中 §14.199.7 缓存（8专项 18/18、16快 25/25、16深 40/40；未执行新专家推理）。

## 2. 三组独立结果（不合并、不冒用 260 正式成绩）

### 2.1 总体与局部指标（新结果与所选历史子集对照）

| 集合 | N | formal 正确 (Acc) | wrong | 弃权 | SF | Real P/R/F1 | Fake P/R/F1 | 局部 TP/FP/FN/TN；P/R/F1；弃权/SF |
|---|---:|---:|---:|---:|---:|---|---|---|
{mtable()}

补充：
- **8专项**：主动弃权 0，SF 1（310b）；valid-answer accuracy 6/7=85.71%；raw 计数 Real 4/Fake 4（310b raw=Real/Not tampered 正确但最终被拒）；局部 Confusion（truth Tampered=5: pred Tampered 2 / Not tampered 2 / Uncertain 1 / SF 0；truth Not tampered=3: Tampered 0 / Not tampered 0 / Uncertain 2 / SF 1）；定位分母 5，hit 2/5=40.00%，bbox IoU .2840，mask IoU .2621；局部状态 correct 2 / wrong 2 / abstain 3 / SF 1。
- **16快**：主动弃权 1（8e9b）；SF 0；confusion：truth Real(4)→Real 3/Fake 1/Unc 0/SF 0；truth Fake(12)→Real 4/Fake 7/Unc 1/SF 0；fast 无局部字段（`local_state=not_applicable`）。valid-answer accuracy 10/15=66.67%。
- **16深**：主动弃权 2（f68a、8e9b），SF 0；confusion：truth Real(4)→Real 3/Fake 1/Unc 0/SF 0；truth Fake(12)→Real 4/Fake 6/Unc 2/SF 0。局部 Confusion：truth Tampered(8)→Tampered 4/Not tampered 2/Uncertain 2/SF 0；truth Not tampered(8)→Tampered 0/Not tampered 5/Uncertain 3/SF 0；局部 FN=4（显式 Not tampered 2 + Uncertain 2 + SF 0）；局部状态 correct 9 / abstain 5 / wrong 2；定位分母 8，hit 4/8=50.00%，bbox IoU .3561，mask IoU .3317。valid-answer accuracy 9/14=64.29%。

### 2.2 相对 §14.199.7 所选子集的配对变化（仅描述小样本，不做总体显著性推断）

{delta_table()}

说明：16快 +2 correct、-1 弃权、SF 0；16深 +1 correct、-1 弃权、局部 TN +1、局部 F1 不变、SF 0；8专项从历史 0/8 正确（8 SF）到 6/8 correct +1 wrong +1 SF、局部 TP 0→2。三组均**无新增系统失败或工程性退化**；样本量很小且为冻结前选定的代表/困难样本，不能把差值当作 260 图成绩或总体策略优劣的充分证据。

### 2.3 工程与成本指标（三组分别）

| 集合 | 专家调用(total/均) | TruFor 调用 | PIM 调用(sessions/calls) | 首调 PROBE | LAST CHECK | 纠错事件；尝试/采纳会话 | 格式重试(会话) | 截断 | 强制结案 | 预算耗尽 | extra-final | 协议违规 | 输入/生成 token | 耗时和s(均) | 单条/批次峰值VRAM GB | synthesis 完成 | BG-01 stale |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
{eng_table()}

补充：
- 所有 40 条：`skipped_duplicate_calls=0, suppressed_duplicate_count=0, repeated_action_turns=0, invalid_action_turns=0, unavailable_tool_calls=0, failed_tool_calls=0`；`bg01_stale_notes=0`；`protocol_violations=0`。仅 Stage1 3f2d 有 1 次格式重试 + 1 次截断（与历史相同，重试后合法接受）。
- 专家缓存：三组全部专家调用缓存命中（Stage1 18/18、fast 25/25、deep16 40/40）；PIM 共 10 次调用（Stage1 2、deep16 8），全部真实缓存命中；PIM `cached` 遥测误标 false 10 次（Stage1 2、deep16 8），按既有 KI-14199-7-01/本轮 KNOWN #7 记录，不是真实未命中。
- 显存：Stage1/deep16 批次峰值均为 47.942 GB（max_used 49092.1 MB，vLLM 0.78 配置）；fast 批次峰值 35.486 GB（单条记录峰值 36.08 GB）。历史 deep 批次峰值同为 49092.1 MB。
- 耗时：Stage1 1402.593s（历史 1402.887s）、16快 1224.531s（历史 1300.112s，-5.8%）、16深 2756.819s（历史 2750.125s，+0.24%）；16快/16深 token 输入分别 511,462/1,632,277（历史 505,593/1,773,535，fast +1.2%、deep -8.0%），生成 8,265/30,018（历史 8,427/32,073，-1.9%/-6.4%）。
- 动作权限审计（`review_action_permission_audit`）：Stage1 11 轮复核（8 允许重测、3 仅重写；6 轮模型选择重测），deep16 21 轮（16 允许重测、5 仅重写；12 轮模型重测），`permission_refusals=0`，全 40 条消息扫描未发现“仅重写禁止调用工具”与“继续调查/可调用工具”并存的互斥动作提示。fast 关闭 LAST CHECK（0 轮）。

## 3. Stage 1：原 8 条深判系统失败专项逐条对照（真实重启会话）

{stage1_table()}

**Stage1 关注点小结**：
- `cd2c` 正确保留：旧 SF（KI-02 误报）→新 accepted Fake/Tampered；`310b` 模型原始标签仍正确（Real/Not tampered）但因模型数值引用/改写语言边界仍为 SF（非 KI-03 旧误报；原 `fabricated_value` 0 次，现为真实 `comparison_inequality_mismatch`）。
- `6536`/`aa470` reasoning 残留被精确定位并改写后接受；`e292` 权限一致后允许补测 TruFor 并得到正确 Fake/Tampered。
- `67b9`/`3f2d`/`b82d` 均未再误拒（接受），但结果分别为模型错误（Real/Not tampered；Fake/Not tampered）或局部弃权（Real/Uncertain）；其中 `67b9` 无 LAST CHECK、`3f2d`/`b82d` 已调用 PIM 但保留 KI-14199.8-06 单专家强候选/Uncertain 复核缺口。
- 对比历史（0/8 correct、8 SF、0 PIM、2 次历史额外 final/2 预算耗尽）：新 6/8 correct、1 wrong、1 SF，PIM 2 次，无预算耗尽/extra-final，synthesis 7/7 完成；无“降级为静默改写/重复调用/纠正覆盖报告原文”。

## 4. Stage 2：16 条代表样本逐条对照

### 4.1 16 快（A3，fast_batch_c6）

{stage2_table(F16, False)}

**16快小结**：16/16 接受，0 SF、0 重试/截断/强制/预算；历史 8 correct/6 wrong/2 abstain → 新 10/5/1。两项改善为 `4829`（旧 Real 误判→Fake 正确）与 `f68a`（旧 Uncertain→Fake 正确）；无正确性回退。工具顺序仅 `a0f2`（probe→probe>trufor，仍正确）与 `8e9b`（probe>trufor→probe，仍弃权）变化，总调用数不变 25；PIM 0 调用延续 fast 策略；60fed 的 `available_tools_claimed_exhausted` 被客观校验发现并纠正接受（报告逐字保留）。

### 4.2 16 深（B2，vllm_http c4 + prefix cache + batch-invariant）

{stage2_table(D16, True)}

**16深小结**：16/16 接受，0 SF、0 重试/截断/强制/预算；历史 8 correct/5 wrong/3 abstain → 新 9/5/2。`a0f2` 从旧 Uncertain/Uncertain 改进为 Real/Not tampered 正确（同时局部 TN+1、局部弃权-1）；其余 15 条总体正确性不变；无新增错误/无正确性回退。`60fed`、`f87b` 各少调 1 次 PIM（均仍保持原正确/合理弃权结论），PIM 调用 10→8，总调用 42→40；全部首调仍 PROBE。
- 纠正/校验事件：`379ce` 报告过时句通过 1 次 extra-final-only 重写后 pass_after_correction；`4829` 通过标签一致性校验修正 Real→Fake；`60fed` 的 `.621` 字段真误归属由客观校验检出并在正常轮修正；`a0f2`/`f68a`/`8e9b` certainty 非法经 format correction 修正；`f87b`/`bd726` 未测即判局部被 `local_judgment_without_measurement` 阻止后补测。`forced=0, budget=0, extra-final=1`（历史 1/1/2），`correction_attempted 6→4, adopted 4→2`，报告 16/16 逐字保留、synthesis 16/16 完成。

## 5. §14.199.9 修复的 01–05 真实验证结论

| 历史问题 | 本轮真实验证 | 结论 |
|---|---|---|
| KI-14199.8-01 `fabricated_expert_result` 误报未调用专家能力/可用性/条件句 | 40 条 trace 中 0 次该 code/kind；e292/67b9/3f2d/b82d 等允许/能力/条件句均未误拒；实际未调用专家伪结果未出现 | **未系统性复发；误报修复有效** |
| KI-14199.8-02 `misattributed_field` 字段归属误报 | 仅 1 次真实命中 deep16 `60fed`（模型把 c1 reliability .621015 说成 response 最高 .621，实际 response 最高 .610），被正确检出并修正接受；cd2c 等 `覆盖图像 22.2%` 误配未复现 | **无系统性误报；真误归属仍能拦截** |
| KI-14199.8-03 `fabricated_value` 面积/响应误配 | 0 次 `fabricated_value`；310b `<0.02%` 不再误报；310b 新的 `comparison_inequality_mismatch` 是原文/改写文本中真实数值不等式的语言边界失败（c3 .553584 不> .57） | **旧误报修复有效；310b 残留为模型/语言边界（不改代码）** |
| KI-14199.8-04 局部测量状态反馈不定位段落 | 6536（reasoning 4 次）、aa470（reasoning 3 次）、b82d（1 次）、379ce（report 3 次）均准确给出 field/sentence/实际证据；6536/aa470/379ce 均在改写后接受（379ce 用 1 次 extra-final-only），报告原文逐字保留 | **定位反馈生效，无 SF/无覆盖改写** |
| KI-14199.8-05 LAST CHECK 与 certainty 反馈互斥动作 | e292 及全部 40 条复核轮 allowed_actions/allowed_tools 与消息 footer 一致；permission_refusals=0、互斥动作句 0；e292 正常重测 TruFor 后正确接受 | **权限/反馈一致性生效** |
| KI-14199.8-06 单专家强候选/local Uncertain 复核缺口 | 未改代码（函数 SHA 保持）；67b9 无 LAST CHECK；3f2d/cd2c 等强候选覆盖仍依既有策略；16深 LAST CHECK 触发 14/16 | **仍暂缓，记录 KNOWN_ISSUES（本轮不修）** |

其他工程结论：40/40 报告 `verbatim_preserved`、无自动前缀/规范化/fallback；所有接受裁决中的标签变化均为模型在明确反馈后重写（如 4829 Real→Fake），无控制器静默改标签；证据投递均来自真实缓存专家记录（PIM 遥测已知误标除外）；快/深隔离在运行时配置和 40 条 trace 双层核对通过；全量 CPU 测试无新增真实失败。

## 6. 验收结论（按本轮工程稳定性口径）

1. **工程稳定性**：通过。全量 CPU 测试 2411 passed/6 skipped/0 failed（无新增真实失败）；三组运行 40/40 记录完整、0 failures、0 协议违规、0 重复/无效动作、0 预算耗尽、0 强制结案、40/40 报告原文保护、BG-01 stale=0；快/深隔离通过。
2. **01–05**：通过。未系统性复发误拒/反馈矛盾/字段误配/旧误报；唯一残留 310b 为模型语言边界导致的真实不等式失败（且模型 raw 标签正确），不是控制器工程回归。
3. **A3/B2 稳定性与正常路径**：通过。A3 16/16 接受无重试无 SF；B2 16/16 接受无 SF、extra-final 1、合成 16/16；Stage1 7/8 接受；无语义系统性退化，小样本 formal 正确数分别 16快 +2、16深 +1、Stage1 6/8（历史 0/8）。
4. **不要求项**：8 条不要求全部恢复（实际 6/8 正确、1 错、1 模型语言边界 SF）；小样本不证明 260 正式精度提升；残余模型错误/合理弃权/证据采纳不足/语言边界已逐条记录，不自动开启新一轮修复。
5. **结论**：满足用户给定的工程验收条件，可按 §14.199.11 直接合并 main 并冻结正式 Base；KI-14199.8-06、未调用专家自然语言边界、PIM 缓存遥测、深判过度弃权/弱证据等全部按用户指引进 `KNOWN_ISSUES.md` 延后，不在本轮修补。

## 7. 变更审查与可复现

- `changes_14199_10.csv/json`：40 条（含耗时/token 差异）逐图 new vs historical 全字段对照；本轮结构性变化仅上述逐条表所列。
- 复现分析：`python3 scripts/prepare_small_regression_14199_10.py`（只读核验/写审计） → 已冻结；`python3 scripts/analyze_small_regression_14199_10.py`；`python3 scripts/verify_14199_10_consistency.py`；`python3 scripts/write_report_14199_10.py`。
- 运行命令即本目录 driver log 所记：deep 统一 `run_vllm_14160.py --mode deep --runtime vllm_http --concurrency 4 ...`（vLLM 0.35.0，Prefix Cache，batch-invariant，served-model-name qwen3-vl-8b，共享 EXP7 专家缓存/probe cache）；fast 统一 `run_fast_batch_c6.py`（A3，shared_batch c6，`FORENSIC_ALLOW_GPU=1`，共享缓存）。
"""
    OUT.write_text(text, encoding="utf-8")
    print(OUT, len(text))


if __name__ == "__main__":
    main()
