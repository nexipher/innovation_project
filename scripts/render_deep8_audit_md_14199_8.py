#!/usr/bin/env python3
"""Render DEEP8_FAILURE_AUDIT_14199_8.md from structured audit JSON."""
from __future__ import annotations

import json
from pathlib import Path

FIX = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
EXP8 = FIX / "sft_data/eval260_version_selection_14199_8_20261226"
OUT = EXP8 / "analysis"


def main():
    data = json.loads((OUT / "deep8_failure_audit_14199_8.json").read_text(encoding="utf-8"))
    cases = data["cases"]
    reps = json.loads((OUT / "deep8_validator_repros_14199_8.json").read_text(encoding="utf-8"))
    L = []
    L.append("# §14.199.8 深判 8 次系统失败逐条复核报告")
    L.append("")
    L.append("- **数据来源**：复用 §14.199.7 已有 780 条真实会话中的 B0B2 深判 260 条；仅离线读取 kept traces / records / per_image 表，不重跑模型或专家。")
    L.append("- **复核对象**：§14.199.7 深判 B0B2 的 8 条 `formal=SYSTEM_FAILURE` 样本；所有样本都保留在正式250分母（正式评测按 SYSTEM_FAILURE 计错）。")
    L.append("- **方法**：逐条读取完整 `conversations`、`final_verdict.validation_pipeline.candidates/objective_facts/review_action_permission_audit/turn_accounting`、`trace.metadata.investigation_state_snapshots`、原始专家 token、`records.json` 和 §14.199.8 per-image 映射；对每条回答 7 问。")
    L.append("- **机器可读明细**：`analysis/deep8_failure_audit_14199_8.json`、`analysis/deep8_failure_audit_14199_8.csv`；最小复现：`analysis/deep8_validator_repros_14199_8.json`（脚本 `scripts/reproduce_deep8_validator_issues_14199_8.py`）。")
    L.append("")
    L.append("## 1. 总览")
    L.append("")
    L.append("| 样本 | 数据集 | 真值 | 实际调用 | 首轮 verdict/local | 最终 recorded | formal | 标签正确(overall/local) | 主因 | 新工程问题 |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for c in cases:
        fv = c["final_recorded"]; fe = c["formal_eval_mapping"]
        lc = c["final_cause"]["label_correct"]
        order = ">".join(c.get("executed_order") or [])
        L.append(
            f"| `{c['sample_id']}` | {c['dataset']} | {c['truth']['overall']}/{c['truth']['local']} | "
            f"{order} | {c['first_verdict'].get('verdict')}/{c['first_verdict'].get('local_manipulation')} | "
            f"{fv.get('verdict')}/{fv.get('local_manipulation')} | "
            f"{fe.get('formal_overall')}/{fe.get('formal_local')} | "
            f"{'✓' if lc['overall'] else '✗'}/{'✓' if lc['local'] else '✗'} | "
            f"`{c['final_cause']['primary']}` | {', '.join(c['final_cause']['new_issue_ids']) or '—'} |")
    L.append("")
    L.append("### 1.1 标签与拒绝链汇总")
    L.append("")
    L.append("- **标签正确性（recorded vs 真值，非 formal）**：both correct 2/8（`cd2cc0a2ca486160ad87`、`310b6dc725250979af48`，均被控制器误拒）；overall 正确但 local 错 4/8（`6536…`、`3f2d…`、`aa470…`、`b82d…`）；overall/local 均错 2/8（`e292…`、`67b9…`）。")
    L.append("- **至少一处校验误报（false positive）**：6/8（`e292`、`67b9`、`cd2c`、`3f2d`、`b82d`、`310b`）；其余 `6536`、`aa470` 的 `local_measured_claimed_unmeasured` 对全文确为真实冲突（reasoning 残留“未测量”），但 report 字段已修正，反馈未指明段落。")
    L.append("- **被拒的工程主因**：控制器误拒（`cd2c`、`310b`，以及 `e292`/`67b9`/`3f2d`/`b82d` 的误报链）6/8；`6536`/`aa470` 为模型 reasoning 残留旧状态 + 校验范围/反馈定位问题。模型真实错误同时存在于 `e292`（未调用可用 trufor）、`67b9`（漏认强候选且标签全错）、`6536`（local Uncertain 不达 truth）、`3f2d`（承认强候选却排除）、`aa470`（local Uncertain 不达 truth）、`b82d`（漏认 c2 强候选且 local 错）。")
    L.append("- **可见的控制器/规则界面缺陷**：未调用 PIM 但描述 PIM 阴性结果——8 条中 **0 条**实际声称 PIM 阴性/未发现异常；但 4 条因“可调用状态 / 条件假设 / 工具能力说明”被 `fabricated_expert_result` 误报（`e292`、`67b9`、`3f2d`、`b82d`）。")
    L.append("- **测量状态 / 字段归属 / 数值精度**：`6536`/`aa470` 报告中已写 `trufor` 已测，但 `reasoning` 残留“尚未测量/局部编辑尚未测量”；`cd2c` 把明确写作“覆盖图像 22.2%”的 `area_fraction` 错配为 `reliability`；`310b` 把“响应区域极小（<0.02%）”的面积覆盖错配为 `mean_response < 0.02`（同时 v1 的“c2、c3 均低于 0.57”是模型真实数值错误，c2=0.573581>0.57，v3 已改为 >0.55）。")
    L.append("- **额外 final-only 纠正**：仅 `6536`、`aa470` 因普通 6 轮预算耗尽触发，均在二次输出逐字重复旧 reasoning 后以 `extra_final_correction_objective_validation_failed` 失败；其余 6 条 `budget_exhausted=false`，纠正机会在 evidence-correction 重写轮即被制止。")
    L.append("")
    L.append("### 1.2 新工程问题与最小复现索引")
    L.append("")
    L.append("| 问题 ID | 摘要 | 涉及样本 | 最小复现结果 | 运行时改动 |")
    L.append("|---|---|---|---|---|")
    for r in reps["issues"]:
        L.append(f"| `{r['issue_id']}` | {r['title']} | {', '.join(sorted({o.get('sample_id','') if isinstance(o, dict) else '' for o in (r.get('observed') if isinstance(r.get('observed'), list) else [])})) or '—'} | reproduced={r.get('reproduced')} | 无（本轮只记录） |")
    L.append("")
    L.append("## 2. 逐条审计（7 问）")
    L.append("")
    for i, c in enumerate(cases, 1):
        L.append(f"### 2.{i} `{c['sample_id']}`（{c['dataset']}；真值 {c['truth']['overall']}/{c['truth']['local']}）")
        L.append("")
        L.append(f"- **trace**：`{c['trace_path']}`")
        L.append(f"- **调用顺序 / 专家 token**：" + "；".join(
            f"{e.get('tool')}={e.get('evidence_id')} ({e.get('raw_metric')})"
            for e in c["executed_experts"]) + f"；pim_called={c.get('pim_called')}")
        L.append(f"- **首轮正式裁决**：{c['first_verdict'].get('verdict')} / {c['first_verdict'].get('local_manipulation')} / certainty={c['first_verdict'].get('certainty')}；report：{c['first_verdict'].get('report')}")
        L.append(f"- **最终 recorded（被拒但保留）**：{c['final_recorded'].get('verdict')} / {c['final_recorded'].get('local_manipulation')}；formal={c['formal_eval_mapping'].get('formal_overall')}/{c['formal_eval_mapping'].get('formal_local')}；failure_reason={c['final_status'].get('failure_reason')}；budget_exhausted={c['final_status'].get('budget_exhausted')}")
        L.append(f"- **最终归因**：`{c['final_cause']['primary']}`；causes={c['final_cause']['causes']}；标签正确 overall/local={c['final_cause']['label_correct']}；新问题={c['final_cause']['new_issue_ids']}")
        for k in ("q1", "q2", "q3", "q4", "q5", "q6", "q7"):
            L.append(f"- **{k.upper()}**：{c['answers'][k]}")
        L.append("")
    L.append("## 3. 跨样本专项结论（对应 §14.199.8 III 的核查点）")
    L.append("")
    L.append("- **未调用 PIM 却描述 PIM 阴性结果**：8 条中无一条实际声称 PIM 阴性/未发现异常。实际触发的是 4 条把工具可用性（`仍可调用`）、条件假设（`若…也仅能说明…`）、否定假设（`无证据表明其能改变…`）和工具能力（`仅返回异常热图`）当成“未调用专家的结果陈述”；见 `KI-14199.8-01`。")
    L.append("- **已测量 vs 未测量**：`6536`、`aa470` 在 `trufor` 已实际投递后，report 字段已改为“局部编辑已测量(trufor, E-…)”，但 reasoning 保留“局部编辑尚未测量/目前尚未测量”；校验扫描全文因此判 `local_measured_claimed_unmeasured`（事实成立），但反馈只说“结案文本”未定位 reasoning 段；见 `KI-14199.8-04`。`e292` 确实只调用 probe 未测局部，却在反馈冲突下主动放弃 trufor 补测。")
    L.append("- **area_fraction / response / reliability 归属**：`cd2c` 将 `area_fraction=0.222072`（`覆盖图像 22.2%`）判成 `reliability`（`KI-14199.8-02`）；`310b` 将 `area_fraction 0.016%/0.0079%` 的 `<0.02%` 归到 `mean_response`（`KI-14199.8-03`）。")
    L.append("- **数值/精度/不等式**：`310b` v1 “c2、c3 响应均低于 0.57”确为模型数值错误（c2=0.573581 > 0.57；c3=0.553584 < 0.57），v3 改为“均高于 0.55”后真实；保留的 `<0.02%` 为真面积陈述。`cd2c` 0.688/0.639/22.2% 与 token 一致。其余 6 条未发现新的数值精度/严格不等式错误。")
    L.append("- **reasoning / report / 结构化字段校验范围**：`validate_measurement_state` 拼接 `raw_output`（含 `<reasoning>`）与 `report/suspicious_regions` 全文；因此 report 正确但 reasoning 残留仍会阻断。是否允许“report 正确、reasoning 残留”的结案应作为产品规则决定；本轮不改运行时代码，仅记录并提供段落定位的最小复现。")
    L.append("- **额外 final-only 候选选择与失败记录**：`6536`、`aa470` 在原预算 6 轮耗尽后各触发 1 次 extra_final_only，均未修复 reasoning 旧句；两条最终 `final_adopted` 为 null，`final_status.failure_reason=extra_final_correction_objective_validation_failed`，`budget_exhausted=true`，formal 均 SYSTEM_FAILURE，recorded 保留最后一次被拒候选的 verdict/local/report；评测映射无覆盖/旧状态错用（`formal_overall` 为 SYSTEM_FAILURE，`recorded_overall` 保留模型值）。")
    L.append("- **LAST CHECK 强候选复核漏洞**：`67b9`（c2 strong_candidate=true, 0.838/0.902）未触发 LAST CHECK；`3f2d`（c1 strong_candidate=true, 0.957/0.704）LAST CHECK 只列 c2/c3 低可靠性、未列 c1；`b82d`（c2=0.805/0.832 strong）局部 Uncertain 时 `_candidate_policy_gap` 直接返回 None。根因是 `_candidate_policy_gap` 仍要求 TruFor+PIM overlap 且忽略预计算 `strong_candidate`；见 `KI-14199.8-06`。")
    L.append("- **反馈合并冲突**：`e292` 同一 user 反馈同时含“本轮是结案/仅重写裁决轮…不要调用任何工具”（certainty footer）和“本轮按普通调查/裁决协议执行…继续调查 <call_x>（trufor、pim）”（normal footer），模型采用前者放弃补测；见 `KI-14199.8-05`。")
    L.append("")
    L.append("## 4. 本轮工程行动")
    L.append("")
    L.append("以上 6 项均记录到 `KNOWN_ISSUES.md` 与 `CONTROLLER_AUDIT.md`（含文件:行、最小复现、建议修复）；**§14.199.8 不修改任何运行时策略/校验/控制器代码、不重跑模型或专家、不合并 main**。")
    L.append("")
    (EXP8 / "DEEP8_FAILURE_AUDIT_14199_8.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(json.dumps({"ok": True, "md": str(EXP8 / "DEEP8_FAILURE_AUDIT_14199_8.md"),
                      "chars": len("\n".join(L))}, ensure_ascii=False))


if __name__ == "__main__":
    main()
