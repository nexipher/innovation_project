#!/usr/bin/env python3
"""Write REPORT_14199_9.md from the offline §14.199.9 analysis artifacts."""
from __future__ import annotations

import collections
import csv
import json
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
EXP9 = ROOT / "sft_data/final_validation_fixes_14199_9_20261226"
OUT = EXP9 / "analysis"


def jload(name):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def csvrows(name):
    with open(OUT / name, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def md_table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |",
             "| " + " | ".join(["---"] * len(headers)) + " |"]
    for row in rows:
        lines.append("| " + " | ".join(
            str(x).replace("|", "\\|").replace("\n", " ")
            for x in row) + " |")
    return "\n".join(lines)


def main():
    minimal = jload("minimal_repro_positive_negative_14199_9.json")
    issues = {x.get("issue_id") or "+".join(x.get("issue_ids")): x
              for x in minimal["issues"]}
    deep8_summary = jload("deep8_rounds_before_after_summary_14199_9.json")
    deep8_full = jload("deep8_rounds_before_after_14199_9.json")
    replay = jload("replay_validation_14199_9_summary.json")
    integrity = jload("replay_validation_14199_9_integrity.json")
    regression = jload("regression_checks_14199_9.json")
    review = jload("changed_cases_review_summary_14199_9.json")
    tests = jload("test_results_14199_9.json")
    feedback = jload("feedback_action_permission_comparison_14199_9.json")
    changed_sessions = csvrows("replay_validation_14199_9_changed_sessions.csv")
    changed_rounds = csvrows("changed_cases_review_14199_9.csv")
    issues_to_pass = [r for r in changed_rounds
                      if r["manual_review_class"]
                      == "false_positive_removed_to_pass"]
    removed_extra = [r for r in changed_rounds
                     if r["manual_review_class"]
                     == "false_extra_finding_removed_true_issue_retained"]

    # ---------- §3 deep8 tables ----------
    deep8_case_rows = []
    deep8_round_rows = []
    for c in deep8_summary["cases"]:
        chk = c["expected_check"]
        transitions = "; ".join(
            f"turn {r['assistant_turn']}: {r['old_status']}→{r['new_status']}"
            for r in c["rounds"])
        round_summary = "\n".join(
            f"  {r['assistant_turn']}: {r['old_status']}→{r['new_status']} "
            f"({','.join(r['new_codes']) or 'pass'})"
            for r in c["rounds"])
        key_points = []
        if c["sample_id"] == "e2928dc7d2111dc478cd":
            key_points.append("availability/记录句误报 removed；05 normal 合并无互斥")
        elif c["sample_id"] == "67b90ce369425e70dd01":
            key_points.append("conditional 假设误报 removed；offline final pass")
        elif c["sample_id"] == "cd2cc0a2ca486160ad87":
            key_points.append("JSON reason area_fraction→reliability 误报 removed")
        elif c["sample_id"] == "3f2d77518d747525baf6":
            key_points.append("conditional 判断误报 removed；offline final pass")
        elif c["sample_id"] == "b82d43efc82e42278891":
            key_points.append("capability/仅返回热图误报 removed")
        elif c["sample_id"] == "310b6dc725250979af48":
            key_points.append("area<0.02% 误报 removed；初始<0.57真错保留；final pass")
        elif c["sample_id"] == "6536ada654766bb961b3":
            key_points.append("reasoning 残留真冲突仍检出；字段定位=reasoning")
        elif c["sample_id"] == "aa47004b12ee417c71d1":
            key_points.append("reasoning 残留真冲突仍检出；字段定位=reasoning")
        deep8_case_rows.append([
            c["sample_id"], c["historical_final_verdict"],
            c["historical_final_local"],
            c["historical_stored_status"],
            c["historical_failure_reason"],
            "; ".join(f"{r['old_status']}→{r['new_status']}"
                      for r in c["rounds"]),
            "是" if chk.get("offline_final_candidate_pass") else "否",
            "；".join(key_points),
            "PASS" if chk.get("passed") else "FAIL",
        ])
        for r in c["rounds"]:
            deep8_round_rows.append([
                c["sample_id"], r["assistant_turn"], r["verdict"],
                r["old_status"], r["new_status"],
                ",".join(r["old_codes"]) or "—",
                ",".join(r["new_codes"]) or "—",
                ",".join(r["new_fields"]) or "—",
                r["classification"],
            ])

    # ---------- §4 group/change tables ----------
    group_rows = []
    labels = {
        "s14_199_5_980": "§14.199.5 核心 980（hist560 + A2/B2/A3 140×3）",
        "s14_199_7_780": "§14.199.7 真实 780（A1/A3/B0B2 260×3）",
    }
    for g in ("s14_199_5_980", "s14_199_7_780"):
        st = replay["by_group_status_transitions"].get(g, {})
        ch = replay["by_group_round_changes"].get(g, {})
        group_rows.append([
            labels.get(g, g), sum(st.values()),
            st.get("pass->pass", 0), st.get("issues->pass", 0),
            st.get("pass->issues", 0), st.get("issues->issues", 0),
            ch.get("issues->issues_finding_changed", 0),
            ch.get("issues->pass", 0),
        ])
    issues_pass_rows = []
    for r in issues_to_pass:
        issues_pass_rows.append([
            r["set_name"], r["arm"], r["sample_id"], r["round_index"],
            r["verdict"] or "—", r["old_issue_codes"] or "—",
            r["removed_old_findings"][:180],
        ])
    session_rows = []
    for r in changed_sessions:
        session_rows.append([
            r["set_name"], r["arm"], r["mode"], r["sample_id"],
            f"{r['old_round_statuses']} → {r['new_round_statuses']}",
            r["session_change"],
            r["old_issue_codes"][:80] or "—",
            r["new_issue_codes"][:80] or "—",
        ])

    # ---------- §4 failure17 / special regression ----------
    f17 = regression["failure17_rows"]
    f17_pass = sum(1 for x in f17 if x["expected_last_candidate_outcome"] == "pass")
    special_rows = regression["special_known_false_reject_rows"]
    special_md = md_table(
        ["needle", "set", "arm", "mode", "old rounds", "new rounds",
         "old→new final", "session change"],
        [[r["needle"], r["set_name"], r["arm"], r["mode"],
          r["old_round_statuses"], r["new_round_statuses"],
          f"{r['old_final_status']}→{r['new_final_status']}",
          r["session_change"]] for r in special_rows])

    # ---------- §1 code location table ----------
    code_rows = [
        ["KI-14199.8-01", "utils/evidence_ledger.py:48, 3139-3270, 3247-3300",
         "_split_clauses 不再把 JSON `[` 当括号深度；新增工具能力/可用性/记录元信息/条件与未来计划判定；_sentence_findings 条件跨分句传播、工具能力/状态不把专家名当结果主语；_has_result_verb 排除“其返回的”名词短语；保留混合句/对比实际结果/显式新专家断言为 claim"],
        ["KI-14199.8-02", "utils/evidence_ledger.py:1867-2200, 2123-2200, 2457-2692, 2693-2850, 3315-3610",
         "JSON 字符串逗号正常切分；area 角色加入 覆盖图像/占图像/面积/高响应像素占比/热区面积 等；按局部子句和候选/字段语义绑定；有候选 cN 的泛化测量按候选作用域核验；错误 area/reliability 仍报错"],
        ["KI-14199.8-03", "utils/evidence_ledger.py:1367-1375, 1867-2118, 2123-2200, 2693-2850, 3549-3601",
         "提取并投递 map_stats.high_response_fraction；区分高响应像素占比（high_response_fraction）、高响应面积（高响应分数/候选几何面积两可）、area_fraction/area_percent、mean_response、reliability、pixels；area_percent 使用精确伴生 fraction×100 比较严格不等式；保留 <0.57 等真实数值错误"],
        ["KI-14199.8-04", "state_machine/validation_pipeline.py:290-420, 786-1210, 1468-1660",
         "新增 tag/structured section 拆分与字段定位 (_iter_text_sections/_attach_location)，按 reasoning/report/suspicious_regions 等逐段扫描；finding details 带 field/source_sentence；反馈明确错误字段、触发原句、实际工具/证据、report 是否已正确；format_objective_feedback 注入位置/原句/修正要求；重写后按最新候选重跑校验并由既有 adoption 保护采纳/拒绝"],
        ["KI-14199.8-05", "utils/certainty.py:65-84; state_machine/controller.py:2922-2950, 6375, 6511-6540, 6626-6700",
         "新增无动作 footer 的 certainty_feedback_body；controller 统一由 _effective_retest_permission/_review_protocol_footer 从实际权限生成唯一动作协议，并在 LAST CHECK/validation conflict/standalone certainty/rewrite-only/review_notes 路径合并；normal 允许补测或直接重写，final/budget/forced/extra-final 仅重写；消息/allowed_actions/allowed_tools/tracker/parser 一致"],
    ]

    # ---------- assemble report ----------
    md = []
    md.append("# §14.199.9 客观校验五项工程修复、反馈定位与动作权限一致性报告")
    md.append("")
    md.append("- **日期**：2026-12-26")
    md.append("- **分支 / 基线**：`codex/controller-objective-validation-fix`，基线 `627c9e2a`（§14.199.8 完成后）")
    md.append("- **范围**：仅修复 `KI-14199.8-01`～`05`；`KI-14199.8-06` 未触碰。未重跑任何 MLLM/专家/GPU，未改 A3 fast / B2 deep 鉴伪策略、阈值、分数带、证据采纳标准、首发工具、PIM 自主复核/停止调查策略、BG-01、最终标签一致性、纠正采纳保护、报告逐字保护、预算或额外轮次；未 SFT、未跑 2000 图、未合并 main。")
    md.append("- **结论**：01～05 已修复并通过 60 项新增定向测试与 2411 项全量 CPU-only pytest；8 条深判失败逐轮回放显示 01/02/03 误报消失、310b 初始真错仍检出、6536/aa470 仍检出 reasoning 冲突且精确定位；1760 条历史 trace 无新增 `pass→issues`、无误放行，32 轮 `issues→pass` 均为已复核误报移除，100 轮 `issues→issues` 变化已逐条复核归类；17/17 历史失败、e110/ba073、预算/报告/采纳回归均通过。")
    md.append("")
    md.append("## 0. 快速结论（对应最终七问）")
    md.append("")
    md.append("1. **01～05 是否修复**：是。01 未调用专家的条件/能力/可用性/记录元陈述不再误报，真实/混合结果仍拒绝；02 JSON `覆盖图像22.2%` 绑定 area_fraction，不再错配 reliability；03 `响应区域极小（<0.02%）` 精确比较 area_fraction/percent，不再错配 mean_response，真实 `响应低于0.57` 仍拒绝；04 finding/反馈指出 reasoning/report/结构化字段、原句、实际测量及需修正事实，纠正后按最新候选重验证；05 合并反馈动作权限单一来源，normal 可补测或直接合法重写，rewrite-only/budget/forced/extra-final 禁止工具且不再出现互斥指令。代码位置见 §1。")
    md.append("2. **原始 8 条深判失败**：`cd2c`、`310b` 的正确 final candidate 离线校验通过；`310b` v1/v2 `<0.57` 真数值错误仍被拒绝（`comparison_inequality_mismatch`, mean_response=0.57）；`e292`、`67b9`、`3f2d`、`b82d` 的条件/能力/可用性 `fabricated_expert_result` 误报全部消失；`6536`、`aa470` 的 reasoning 残留“局部编辑尚未测量”真冲突仍检出，新反馈定位 `reasoning` 并说明 report 已正确。注意：这是离线复用原输出的验证结果，不等于真实模型重新生成后的正式指标提升。")
    md.append("3. **cd2c/310b 正确裁决**：离线校验均不再误拒（cd2c 3/3 轮、310b final 轮 pass；310b 前两轮仅保留 `<0.57` 真错）。")
    md.append("4. **全量历史回归是否新增误拒/错误放行**：无。1760 会话唯一 trace 路径/ID/SHA，0 error；`pass→issues=0`、`pass→pass=3090`、`issues→pass=32`（全部为已复核误报移除）、`issues→issues=328`（finding changed 100 / unchanged 228）。全部 132 改动轮/89 改动会话逐条复核：32 误报移除至 pass、10 移除虚假附加 finding 但保留真实缺陷、90 仅新增字段定位/拆分且真实缺陷保留；无新 false reject、无 masked true numeric error。")
    md.append("5. **反馈与动作权限一致性**：已通过 `_review_permission_decision → _effective_retest_permission → _review_protocol_footer` 单一来源统一消息、`allowed_actions`、`allowed_tools`、tracker 与 parser。e292 场景 normal 合并反馈只含 normal 协议（允许 `trufor`/`pim` 或重写）；rewrite-only/budget/forced/extra-final 仅含结案/仅重写协议；模型重测与直接重写两种合法动作均通过。")
    md.append("6. **对 A3 fast / B2 deep 鉴伪策略影响**：策略/阈值/分数带/候选采纳/PIM 自主策略/BG-01/预算/额外轮次均未改；仅客观事实校验与反馈协议路径变更。fast 仍使用 fast schema 且不跑 deep certainty 修正；deep 保留原策略，仅减少误报与修正反馈/权限一致性。`_candidate_policy_gap` 函数源码 SHA 与基线完全一致（KI-14199.8-06 未改）。")
    md.append("7. **工程就绪度**：可进入下一轮小规模真实模型回归（建议 8 条深判失败 + 小样本快/深对照），验证模型对定位反馈/合法重测的真实响应与实际标签/局部指标；在 KI-14199.8-06 未修前，**当前 B0B2 深判仍不建议直接合并 main**；A3 fast 可作为正式 fast Base 候选继续走评审/合并流程，但本轮不合并。")
    md.append("")

    md.append("## 1. 修改位置、根因与实现说明")
    md.append("")
    md.append(md_table(["Issue", "主要代码位置", "根因与实现"], code_rows))
    md.append("")
    md.append("### 1.1 KI-14199.8-01（未调用专家结果误报）")
    md.append("")
    md.append("- **根因**：旧 `_split_clauses` 只在逗号分句，条件/状态/能力上下文不能跨分句传播；`_sentence_findings` 将 `PIM 若…`、`PIM 尚未测量` 中的专家名直接写入后续 `subjects`；工具可用性（仍可调用）、能力（仅返回异常热图）和记录元信息（已执行记录显示…）不被 `_is_non_execution_status_clause` 识别，`显示/表明/返回` 等泛化动词即触发 `fabricated_expert_result`。")
    md.append("- **实现**：新增 `_is_tool_capability_clause`、`_is_tool_availability_clause`、`_is_record_meta_clause`、`_is_conditional_clause`、`_is_future_plan_clause`；`_is_claim` 排除条件/未来计划/能力/可调用状态，但通过 result-claim 守卫保留混合句真实结果（如 `PIM 尚未调用但返回了低响应`、`若…但 PIM 返回了低响应`）；`_sentence_findings` 对条件子句保存 `hypothetical_subjects` 并跨分句抑制假设后果，同时保留“但实际返回了…”对比真结果与显式新专家断言；`_has_result_verb` 不把“其返回的分数”名词短语当结果；扩展 `_STATUS_ANAPHORA_RE` 覆盖 `其/该/热图/结果显示` 等回指。")
    md.append("- **验证**：最小复现 19 条允许元/条件/能力/未来句新全部通过（旧仅 11），21 条真实/混合结果全部拒绝（旧 17），4 条历史原句旧误报 4/4、新误报 0/4；定向测试覆盖 PIM/PROBE/TruFor、跨分句回指、条件与实际对比、能力+混合真实结果。")
    md.append("")
    md.append("### 1.2 KI-14199.8-02 / 03（面积/可靠性/响应/高响应像素占比）")
    md.append("")
    md.append("- **根因**：旧 `_split_clauses` 把 JSON `[` 当作括号深度，整个 `suspicious_regions.reason` 不按逗号切分，后续 area 22.2% 继承最近 reliability 线索；area 模式缺 `覆盖图像`；response 模式匹配 `响应区域` 中的“响应”，`<0.02%` 被按 mean_response 比较；`area_percent` 是 2 位舍入值，严格 `<0.02%` 边界容易误判；`高响应像素占比` 未与 area_fraction 区分。")
    md.append("- **实现**：`_split_clauses` 仅对自然语言括号做深度；扩展 `_ROLE_PATTERNS['area']`（覆盖图像/占图像/面积/热区面积/高响应像素占比/A=% 等），收紧 `response` 排除 响应区域/面积/像素/占比/覆盖/范围/大小；`_descriptive_comparison_findings` 按百分号/面积百分比选择 area_percent vs area_fraction，并用伴生精确 `area_fraction×100` 比较严格不等式；新增 `_area_field_allowed_for_clause` 将几何面积、高响应像素分数（含 `pim_high_fraction`/`anomaly_high_fraction`/`map_stats.high_response_fraction`）与重叠覆盖分离；“高响应面积”按两可（高响应分数或候选几何面积）处理；`_generic_measurement_findings` 增候选 cN 作用域与跨候选误归属；提取 `map_stats.high_response_fraction` 以接受模型可见 reading 的高响应面积引用。")
    md.append("- **验证**：cd2c JSON reason 旧 `misattributed_field(area_fraction→reliability)` 新 0；错误值 30.2%、0.72 仍拒绝；310b final `<0.02%` 新通过，v1 `<0.57` 新仍 `comparison_inequality_mismatch`；`热区面积小于0.31` 通过、`<0.30` 拒绝；`高响应像素占比30.2029%` 通过、`22.2%`/`0.302%` 拒绝；`区域响应/可靠性/覆盖面积/高响应像素/平均响应` 各自字段语义保留。")
    md.append("")
    md.append("### 1.3 KI-14199.8-04（反馈定位与重验证）")
    md.append("")
    md.append("- **根因**：旧 `validate_measurement_state` 将 `raw_output + reasoning + report + synthesis/reason` 拼接成整段扫描，finding 没有字段归属；反馈仅写“结案文本声称未测量”，模型在 6536/aa470 只局部修补 report 或反复保留 reasoning 模板旧句，controller 虽重验证但不告诉模型改哪里。")
    md.append("- **实现**：新增 `_extract_tag_blocks`/`_iter_text_sections` 将 `<reasoning>`、`<planning>`、`report`、`suspicious_regions[i].reason`、synthesis/reason 及结构化 fallback 分开扫描；`_attach_location` 给 measurement_state finding 写 `details.field/location/source_sentence`；local/global 测量冲突与预算/工具限制 finding 均逐字段定位并区分 report 是否已有冲突，反馈文字明确“字段中的‘原句’与当前工具状态冲突：实际已测量（TruFor=E-…）。report 字段已正确记录该测量/也存在相同过时描述”；`format_objective_feedback` 输出字段/原句/修正要求并去重；重写后原有 `evaluate_objective_facts` 重新校验最新正确候选，旧候选 rejected、新候选 adopted，report 逐字保留，失败时 `final_status.failure_reason` 准确记录。")
    md.append("- **验证**：6536/aa470 原 final candidate 新 finding 均为 `reasoning` 且反馈含 `TruFor=E-…`、`report 字段已正确记录该测量`、原句与修正要求；report 错/reasoning 对、两者都错、两者都对、suspicious_regions 位置均覆盖；controller 重验证测试通过（修正后 adopted=true，旧候选 rejected，不完整修正 `correction_objective_validation_failed`）。")
    md.append("")
    md.append("### 1.4 KI-14199.8-05（LAST CHECK / certainty 动作权限一致性）")
    md.append("")
    md.append("- **根因**：`certainty_note` 内嵌 rewrite-only footer（“不要调用任何工具”），LAST CHECK 合并 certainty 与 objective 反馈后又按 permission=normal 追加 `normal_review_contract_cn`（允许 <call_x>），同一消息自相矛盾；controller 内部 `permission.protocol_mode/retest_allowed/allowed_tools` 与反馈 footer 分散计算。")
    md.append("- **实现**：新增 `utils/certainty.py::certainty_feedback_body`（不含动作协议）；controller 新增 `_effective_retest_permission` 与 `_review_protocol_footer` 作为唯一权限派生，用于 LAST CHECK 合并、validation conflict、review_notes、standalone certainty 路径；normal 反馈允许补测（列出唯一当前可调用工具）或直接重写；final/rewrite-only/budget exhausted/forced/extra final-only 只要求基于已有证据重写，不提出无法执行的补测；pure structured certainty 仍 rewrite-only；`_review_permission_decision` 的 `allowed_actions`、`allowed_tools`、tracker 与 parser 协议一致。")
    md.append("- **验证**：见 §5 反馈/动作对照与 60 项定向测试。")
    md.append("")
    md.append("### 1.5 KI-14199.8-06 未触碰与策略保持")
    md.append("")
    i06 = issues.get("KI-14199.8-06", {})
    sha = str(i06.get("candidate_policy_gap_function_sha_new") or i06.get("candidate_policy_gap_function_sha_old") or "n/a")
    md.append("- 本轮未改 `_candidate_policy_gap`；其函数体 SHA 与基线 `627c9e2a` 完全相同（`" + sha + "`），3 个历史观察样本（67b9/3f2d/b82d）复现值与 §14.199.8 一致。")
    md.append("- 未修改 A3 fast / B2 deep 的策略、阈值、分数带、证据采纳、首发工具、PIM 自主策略、BG-01、最终标签一致性、报告逐字保护、纠正采纳、预算/额外轮次；`tests/test_validator_fixes_14199_9.py` 覆盖 fast/deep 隔离。")
    md.append("")

    md.append("## 2. 最小复现与正反测试")
    md.append("")
    md.append("- 脚本：`scripts/reproduce_deep8_validator_issues_14199_9.py`（离线基线 `" + minimal["baseline_ref"] + "` from `git show` vs 当前工作树；输出 `analysis/minimal_repro_positive_negative_14199_9.json`）。")
    md.append("- 全部新增正反测试：**" + str(minimal["all_new_passed"]) + "**。")
    md.append("")
    i01 = issues["KI-14199.8-01"]["counts"]
    md.append("### 2.1 01 正反测试计数")
    md.append(md_table(["集合", "旧基线通过", "新实现通过", "总数"], [
        ["允许（条件/能力/可用性/未来计划/记录元/独立判断）", i01["allowed_old_pass"], i01["allowed_new_pass"], i01["allowed_total"]],
        ["拒绝（真实/混合/回指/PROBE/TruFor 伪结果）", i01["rejected_old_pass"], i01["rejected_new_pass"], i01["rejected_total"]],
        ["4 条历史原句旧误报→新误报", i01["historical_old_false_positive"], i01["historical_new_false_positive"], i01["historical_total"]],
    ]))
    md.append("")
    md.append("### 2.2 02/03 与 04 关键正反例")
    md.append("")
    md.append("- 02：`区域响应为0.688，同区可靠性为0.639，覆盖图像22.2%。` 通过；`覆盖图像30.2%`、`可靠性0.72`、JSON 内错误值、`c2 响应为0.688`（属于 c1）仍拒绝；`热区面积小于0.31` 通过、`<0.30` 拒绝。")
    md.append("- 03：`其他候选 c2、c3 响应均高于 0.55，可靠性高，但响应区域极小（<0.02%）…` 通过；`c2 响应低于0.57`、`c2、c3 响应均低于0.57` 仍报 `comparison_inequality_mismatch`；`<0.01%`（c2=0.016%）仍拒绝；`c1 高响应像素为712228` 通过；PIM `高响应像素占比30.2029%` 通过、`22.2%`/`0.302%` 拒绝。")
    md.append("- 04：report 正确+reasoning 残留旧句 → finding field=`reasoning`，反馈含实际 evidence ID 与 `report 字段已正确记录`；reasoning 正确+report 错 → field=`report`；两者都错 → 两条分别定位；都正确 → 无 defect；结构化 `suspicious_regions[].reason` → 精确字段位置。")
    md.append("- 06 历史复现：`analysis/minimal_repro_positive_negative_14199_9.json` 中 `preserved=true`，函数 SHA 未变。")
    md.append("")
    md.append("### 2.3 自动化测试")
    md.append("")
    md.append(f"- 定向：`{tests['targeted']['command']}` → **{tests['targeted']['passed']} passed in {tests['targeted']['seconds']}s**（日志 `{tests['targeted']['log']}`）。")
    md.append(f"- 全量 CPU-only：`{tests['full_cpu_only']['command']}` → **{tests['full_cpu_only']['passed']} passed, {tests['full_cpu_only']['skipped']} skipped, {tests['full_cpu_only']['warnings']} warnings in {tests['full_cpu_only']['seconds']}s**（日志 `{tests['full_cpu_only']['log']}`）。")
    md.append("- 新增测试文件 `tests/test_validator_fixes_14199_9.py` 覆盖 01–05 正反例、条件跨分句/能力/回指/混合结果、02/03 单位/严格不等式/候选归属、04 双向字段/重验证/采纳/失败状态、05 权限与合并反馈/直接重写/rewrite-only/预算/forced/extra-final/standalone certainty、fast/deep 隔离。")
    md.append("- 全部新脚本与修改模块 `py_compile` 通过（`analysis/py_compile_14199_9.json`）。")
    md.append("")

    md.append("## 3. 原始 8 条深判失败逐轮回放前后对照")
    md.append("")
    md.append("- 脚本：`scripts/replay_deep8_cases_14199_9.py`；输出 `analysis/deep8_rounds_before_after_14199_9.{json,csv}`、`deep8_rounds_before_after_summary_14199_9.json`。")
    md.append("- 方法：对每条 trace 复用每个正式裁决轮原始 `<reasoning>/<verdict>`、当时可见 evidence token、tool status/budget snapshot，基线 `627c9e2a` vs 当前校验器；额外读取历史 trace 的 candidate/objective check/review permission audit。**没有重跑 MLLM 或专家，也不改变历史记录。**")
    md.append("- **离线通过 vs 真实重生成**：下表“offline final pass”仅表示用当前校验器离线校验历史最后 candidate；不代表真实模型重生成、也不计入正式指标提升。历史 `final_status`/`failure_reason` 保持原 trace 记录。")
    md.append("")
    md.append("### 3.1 逐例结论")
    md.append(md_table(["sample", "历史最终标签", "历史 final_status", "历史 failure_reason", "轮次 old→new", "offline final pass", "要点", "expected"], deep8_case_rows))
    md.append("")
    md.append("### 3.2 逐轮 before/after（27 轮）")
    md.append(md_table(["sample", "turn", "verdict", "old", "new", "old codes", "new codes", "new fields", "classification"], deep8_round_rows))
    md.append("")
    md.append("### 3.3 8 例候选采纳/最终失败定位")
    for c in deep8_full["cases"]:
        md.append(f"- `{c['sample_id']}`：历史 stored candidate map = " +
                  "; ".join(f"{x['candidate_id']}({x['entry']}):{x['objective_status']},adopted={x['adopted']},reason={x['rejected_reason'] or x['adoption_reason']}"
                            for x in c["historical_candidate_map"]["candidates"]) +
                  f"；历史 final_status `{c['historical_final_status'].get('validation_status')}` / `{c['historical_failure_reason']}`；当前最新 candidate 离线状态 `{c['expected_check'].get('offline_final_candidate_pass')}`（不覆盖历史记录）。")
    md.append("")
    md.append("**明确结论**：cd2c/310b 正确 final candidate 均 offline pass；310b v1/v2 的 `<0.57` 真数值错误仍拒绝；e292/67b9/3f2d/b82d 的条件/能力/可用性误报全部消失（e292 final offline pass；其余 final offline pass）；6536/aa470 真 reasoning 冲突仍拒绝且反馈准确定位（`reasoning` 字段；round1 两处均已过时则同时定位 reasoning+report）。")
    md.append("")

    md.append("## 4. 全量历史 Trace 回归（1760 会话）")
    md.append("")
    md.append("### 4.1 数据集合与去重")
    md.append(md_table(["项目", "值"], [
        ["期望核心会话", 1760],
        ["实际回放会话", replay["sessions_replayed"]],
        ["§14.199.5 集合", "980（hist560 + A2 140 + B2 140 + A3 140）"],
        ["§14.199.7 集合", "780（A1 260 + A3 260 + B0B2 260；B0/B2 共享仅计 B0B2 一次）"],
        ["唯一 trace path / trace ID / SHA256", f"{integrity['unique_trace_paths']} / {integrity['unique_trace_ids']} / {integrity['unique_trace_sha']}"],
        ["去重跳过", integrity["dedup_skipped"]],
        ["errors / verdict_mismatch", f"{len(replay.get('errors') or [])} / {replay['verdict_mismatch']}"],
        ["基线 / 新模块", "627c9e2a；utils/evidence_ledger.py + state_machine/validation_pipeline.py（工作树）"],
        ["是否重跑模型/专家", "False"],
    ]))
    md.append("")
    md.append("### 4.2 回放统计（所有 replayable verdict rounds）")
    md.append("")
    md.append("**轮次状态转移**：\n" + md_table(["transfer", "轮数"], [
        ["pass→pass", replay["round_status_transition_counts"].get("pass->pass", 0)],
        ["issues→pass", replay["round_status_transition_counts"].get("issues->pass", 0)],
        ["pass→issues", replay["round_status_transition_counts"].get("pass->issues", 0)],
        ["issues→issues", replay["round_status_transition_counts"].get("issues->issues", 0)],
    ]))
    md.append("")
    md.append("**issues→issues 与 finding 变化**：\n" + md_table(["类别", "轮数"], [
        ["issues→issues finding_changed", replay["round_change_counts"].get("issues->issues_finding_changed", 0)],
        ["issues→issues finding_unchanged", replay["round_change_counts"].get("issues->issues_finding_unchanged", 0)],
        ["changed rounds total", replay["changed_rounds_n"]],
        ["changed sessions total", replay["changed_sessions_n"]],
    ]))
    md.append("")
    md.append("**会话级变化**：\n" + md_table(["类别", "会话数"], [
        ["unchanged", replay["session_change_counts"].get("unchanged", 0)],
        ["earlier_round_changed_final_same", replay["session_change_counts"].get("earlier_round_changed_final_same", 0)],
        ["issues→pass", replay["session_change_counts"].get("issues->pass", 0)],
        ["pass→issues", replay["session_change_counts"].get("pass->issues", 0)],
    ]))
    md.append("")
    md.append("**分集合**：\n" + md_table(
        ["集合", "rounds", "pass→pass", "issues→pass", "pass→issues", "issues→issues", "issues→issues changed", "issues→pass(changed)"], group_rows))
    md.append("")
    md.append("### 4.3 全部改动样本人工复核")
    md.append("")
    md.append(f"- 复核清单：`analysis/changed_cases_review_14199_9.csv`（全部 {review['total_changed_rounds']} 改动轮，`analysis/changed_cases_review_summary_14199_9.json`）。分类：")
    md.append(md_table(["人工复核类别", "轮数"], [[k, v] for k, v in review["classification_counts"].items()]))
    md.append("")
    old_code_counts = collections.Counter()
    for r in issues_to_pass:
        for code in filter(None, (r["old_issue_codes"] or "").split(";")):
            old_code_counts[code] += 1
    md.append("- **无新增误拒/错误放行**：`pass→issues = 0`；32 轮 `issues→pass` 全部为旧 finding 误报移除（旧 finding 类型统计：" +
              "、".join(f"{k}×{v}" for k, v in old_code_counts.most_common()) + "）。")
    md.append("- 10 轮移除虚假附加 finding 但保留真实缺陷（见下表）；90 轮为同一真实缺陷新增字段定位/分句拆分，旧/new 缺陷集合均保留同一真实 finding code。")
    md.append("- 复核中还发现并修正了迭代中的潜在误拒：对 `平均` 中的“均”不作为 max 比较线索（163d 通过）、`高响应面积` 两可处理（dafe/f87 通过）、`map_stats.high_response_fraction` 投递、保留 compact summary 真错 `60fed`（`0.621` 为 reliability 而非 response 仍报错）。")
    md.append("")
    md.append("**32 轮 issues→pass（误报移除）**：\n" + md_table(
        ["set", "arm", "sample", "round", "verdict", "old codes", "removed old findings"], issues_pass_rows))
    md.append("")
    md.append("**10 轮 issues→issues 移除虚假附加 finding、保留真实缺陷**：\n" + md_table(
        ["set", "arm", "sample", "round", "old codes→new codes", "removed false finding", "review"],
        [[r["set_name"], r["arm"], r["sample_id"], r["round_index"],
          f"{r['old_issue_codes']} → {r['new_issue_codes']}",
          r["removed_old_findings"], r["reviewer_note"]]
         for r in removed_extra]))
    md.append("")
    md.append("### 4.4 历史回归与保护项")
    md.append("")
    md.append(f"- 原 17 次历史失败（`failure17_before_after.json`）：匹配期望 **{regression['failure17_matches_expected']}/{regression['failure17_total']}**（其中期望 pass {f17_pass}、issues {regression['failure17_total']-f17_pass}；旧/新最终状态全部一致）；CSV `analysis/failure17_regression_14199_9.csv`。")
    md.append(f"- e110/ba073 全部 {len(special_rows)} 行（hist A0/A1/B0/B1 + A2/B2/A3）旧/新每轮状态完全一致且 final status 全 pass；B1 e110 首轮历史真实 `local_judgment_without_measurement` 保持不变、非回归；CSV `analysis/special_known_cases_regression_14199_9.csv`。")
    md.append("- **预算状态**：改动轮中 snapshot `budget_exhausted=true` 的轮数为 **" + str(len(regression["changed_rounds_with_budget_exhausted_snapshot"])) + "**；预算/强制结案/额外 final-only 路径未改，相关测试通过。")
    md.append("- **纠正采纳覆盖保护 / 报告逐字保护**：本轮修改 controller 反馈/权限合并，但未改 `_final_validation_feedback` 的标签/报告/候选保护逻辑、`_request_conclusion`、候选采纳和 report 逐字路径；新集成测试验证修正后旧候选 rejected、新候选 adopted、report 逐字保留、不完整修正 failure_reason 准确；既有 §14.199.2a/§14.199.5/§14.199.2c 测试均通过。")
    md.append("- 历史 17 失败行摘要：\n" + md_table(
        ["failure_id", "arm", "sample", "expected", "old", "new", "equal", "match"],
        [[x["failure_id"], x["arm"], x["sample_id"],
          x["expected_last_candidate_outcome"],
          x["old_final_status_627c9e2a"], x["new_final_status_14199_9"],
          x["old_new_equal"], x["matches_expected"]] for x in f17]))
    md.append("")
    md.append("**e110 / ba073 状态**：\n" + special_md)
    md.append("")
    md.append("### 4.5 全部改动会话清单（89）")
    md.append(md_table(
        ["set", "arm", "mode", "sample_id", "rounds old→new", "session change", "old codes", "new codes"], session_rows))
    md.append("")

    md.append("## 5. 反馈文本与动作权限对照")
    md.append("")
    md.append("详细对照见 `analysis/feedback_action_permission_comparison_14199_9.{json,md}`。")
    md.append("")
    md.append(md_table(
        ["场景", "修复前", "修复后", "实际动作权限/协议验证"], [
            ["LAST CHECK normal + certainty 合并（e292）",
             "msg#5 同时含“仅重写裁决轮…不要调用任何工具”与“普通调查/裁决协议…继续调查 <call_x>”；模型引用“不可再调用工具”未补测",
             "同一反馈只含 normal 协议 + certainty 字段正文；无“不要调用工具/仅重写裁决轮”；允许 model 自主调用唯一适用工具或直接合法重写",
             "permission normal; allowed_actions=[call_one_untried_expert,rewrite_verdict]; allowed_tools=[trufor,pim]; parser normal 接受 call 或 verdict；模型重测被接受（call_count 1→2）；直接重写也通过"],
            ["rewrite-only 合并（无适用工具）",
             "旧 certainty_note 自带 rewrite-only，但若叠加 normal footer 会矛盾（或 standalone note 冗长）",
             "只含结案/仅重写协议，不提供补测/工具；结论字段正文只提字段修正",
             "permission final; allowed_actions=[rewrite_verdict_only]; allowed_tools=[]; model_protocol_mode=final; parser final 拒绝 call；verdict_accepted=true"],
            ["budget exhausted / forced closing / extra final-only",
             "原有结案协议禁止工具",
             "保持禁止工具/不重新调查；使用同一 footer 来源，不出现 normal 协议",
             "测试 `test_issue05_budget_exhausted_and_forced_keep_no_tool_contract` + 既有 `test_protocol_cleanup_14199_2c` 通过"],
            ["纯结构化 certainty 字段修正",
             "旧 standalone certainty note 内含 rewrite-only footer",
             "正文无动作 footer + 外层唯一 closing_contract_cn(stage=rewrite_only)；不影响证据结论",
             "`test_issue05_standalone_certainty_rewrite_only_feedback` 通过"],
            ["04 定位反馈（6536/aa470）",
             "只写“结案文本声称局部编辑尚未测量”，未区分 reasoning/report，模型局部修补失败",
             "明确“reasoning 字段中的‘…’与当前工具状态冲突：实际已测量（TruFor=E-…）。report 字段已正确记录该测量…原句…修正要求…”；或两者都错分别指出",
             "`format_objective_feedback` 含字段/原句/修正要求；重写后按最新 candidate 重验证；`test_issue04_*` 通过"],
        ]))
    md.append("")
    md.append("### 5.1 修复后 normal 合并反馈尾部（实际 controller 测试）")
    md.append("```text")
    md.append(feedback["message_excerpts"]["normal_last_check_after"][-1000:])
    md.append("```")
    md.append("")
    md.append("### 5.2 修复后 rewrite-only 合并反馈尾部")
    md.append("```text")
    md.append(feedback["message_excerpts"]["rewrite_only_after"][-800:])
    md.append("```")
    md.append("")
    md.append("### 5.3 6536 新定位反馈（原始 final candidate，离线）")
    md.append("```text")
    md.append(feedback["issue04_feedback_before_after"]["new_feedback"][:2200])
    md.append("```")
    md.append("")

    md.append("## 6. 未解决问题与真实模型验证建议")
    md.append("")
    md.append("- **KI-14199.8-06 保持未改**：`_candidate_policy_gap` 仍按旧逻辑，`67b9`（无 overlap 单专家 strong_candidate）与 `b82d`（local=Uncertain 强候选）等深判强候选仍可能不被 LAST CHECK 覆盖；本轮按用户要求不扩大触发范围、不改单专家强候选/局部 Uncertain 复核条件。深判 B0B2 若要合入 main，仍应先单独立项处理 06 并重评。")
    md.append("- **6536/aa470**：修复后仍拒绝是正确行为，因为原 candidate 的 `<reasoning>` 确含与工具状态矛盾的“局部编辑尚未测量”；offline pass 仅在模型重新生成并同步清理 reasoning 后才会发生；本轮不能把 offline 校验结果计为真实指标提升。")
    md.append("- **真实模型验证建议（下一步，不在本轮执行）**：")
    md.append("  1. 先做 8 条深判失败的小规模真实回归（相同 B2 配置与缓存/预算），验证 e292 在 normal 反馈下是否真正补测或合法直接重写、6536/aa470 是否按 reasoning 定位清理、cd2c/310b 是否被接受且 310b 初始真错仍被拒；同时记录 `validation_status/failure_reason`、`review_action_permission_audit`、候选采纳与最终标签，不以离线 pass 代替真实指标。")
    md.append("  2. 在 A3 fast 与 B2 deep 上各跑小样本（如原 cross80 / 50 图）做前后对照，重点监测：误拒率/真实数值错误拦截率、LAST CHECK 是否仍被模型自主跳过、PIM 自主调用率与停止理由、预算/额外 final-only 轮、纠正后采纳率、最终标签准确率与局部 P/R/F1（仅作为真实回归指标）。")
    md.append("  3. 保留现有阈值/分数带/证据采纳策略与 BG-01 同步；如真实回归中出现新的客观校验误报，应基于具体 finding/字段定位回放诊断，不以样本 ID 或固定数值硬编码。")
    md.append("  4. 06 单独修复前不要将 B0B2 深判合入 main；A3 fast 可作为正式 fast Base 候选继续评审，但本轮严格停止等待用户确认。")
    md.append("")

    md.append("## 7. 七问逐条回答")
    md.append("")
    md.append("1. **KI-14199.8-01 至 05 是否都已修复？具体代码位置？** 是：01 在 `utils/evidence_ledger.py`（`_split_clauses`、`_non_claim_context`、`_is_future_plan_clause`、`_has_result_verb`、`_is_claim`、`_sentence_findings`）；02/03 在 `utils/evidence_ledger.py`（`_ROLE_PATTERNS`、`_descriptive_comparison_findings`、`_generic_measurement_findings`、`_numbers_in`、`_check_number`、`_area_field_allowed_for_clause`、`map_stats.high_response_fraction` 提取）；04 在 `state_machine/validation_pipeline.py`（`_iter_text_sections`、`_attach_location`、`validate_measurement_state`、`evaluate_objective_facts`、`format_objective_feedback`）；05 在 `utils/certainty.py::certainty_feedback_body` 与 `state_machine/controller.py::_effective_retest_permission/_review_protocol_footer` 及 LAST CHECK/conflict/standalone certainty 合并点。")
    md.append("2. **原始 8 条系统失败中哪些最终 candidate 现可通过、哪些仍是真实事实错误？** `cd2c`、`310b`、`e292`、`67b9`、`3f2d`、`b82d` 的 final candidate 离线校验通过（前两者标签完全正确；后四者此前的条件/能力/可用性误报消失；其中 67b9/3f2d/b82d 仍有模型标签判断问题，只是客观校验不再误报）；`310b` v1/v2 的 `<0.57` 真数值错误仍拒绝；`6536`、`aa470` 的 reasoning 残留“局部编辑尚未测量”真冲突仍拒绝且定位到 reasoning，report 无旧句时明确说明 report 已正确。")
    md.append("3. **cd2c/310b 正确裁决是否不再误拒？** 是：cd2c 3/3 轮、310b final 轮离线 pass；310b 前两轮仅保留 `<0.57` 真错。")
    md.append("4. **全量历史 trace 是否出现新误拒或错误放行？** 没有。1760 会话全量回放 `pass→issues=0`；32 轮 `issues→pass` 全部为误报移除（旧 fabricated_expert_result 条件/能力/状态元陈述、旧 quoted 文字/数字 fabricated_value、cd2c area JSON misattributed_field、旧 area<0.02% fabricated_value 等）；100 轮 `issues→issues` finding 变化全部为移除虚假附加 finding（10 轮）或字段定位/拆分（90 轮），真实缺陷保留；无 masked true numeric error，17/17 历史 failure 与 e110/ba073 无回归。")
    md.append("5. **纠正反馈与实际动作权限是否完全一致？** 是（经 A3 fast 隔离与 B0B2 deep 权限测试）：normal 合并反馈只提供 normal 协议、允许可调用专家补测或直接合法重写；rewrite-only/budget/forced/extra-final 仅允许重写且禁止工具；`allowed_actions/allowed_tools/protocol_mode/model_visible_prompt/parser/tracker` 同源；`_effective_retest_permission` 与实际执行一致；60 项定向测试与既有协议/权限测试通过。")
    md.append("6. **对 A3 fast/B2 deep 现有鉴伪策略影响？** 无策略改动：未改专家阈值、分数带、证据采纳、首发工具、PIM 自主复核/停止调查、BG-01、最终标签一致性、纠正采纳保护、报告逐字保护、预算与额外轮次；A3 fast/B2 deep 的 prompt/schema/策略保持隔离，仅客观校验误报减少、反馈定位更准确、动作协议一致。KI-14199.8-06 未改。")
    md.append("7. **是否具备进入下一轮小规模真实模型回归与后续 main 合并的工程就绪度？** 客观校验/反馈工程修复已就绪，可先做小规模真实回归（8 条深判失败 + 小样本快/深对照）；**当前 B0B2 深判因 06 未修仍不建议直接合并 main**，待 06 单独修复并真实回归复评后再决定；A3 fast 可继续作为正式 fast Base 候选评审，但本轮不合并、不重跑、不 SFT、不 2000。")
    md.append("")

    md.append("## 8. 产物、测试与文档更新")
    md.append("")
    md.append("- 独立目录：`sft_data/final_validation_fixes_14199_9_20261226/`")
    md.append("  - `REPORT_14199_9.md`")
    md.append("  - `analysis/minimal_repro_positive_negative_14199_9.json`")
    md.append("  - `analysis/deep8_rounds_before_after_14199_9.{json,csv}`、`deep8_rounds_before_after_summary_14199_9.json`")
    md.append("  - `analysis/replay_validation_14199_9_{summary,integrity,cases}.json`、`replay_validation_14199_9_per_{round,session}.csv`、`changed_rounds/sessions.csv`")
    md.append("  - `analysis/changed_cases_review_14199_9.csv`、`changed_cases_review_summary_14199_9.json`、`feedback_action_permission_comparison_14199_9.{json,md}`、`failure17_regression_14199_9.csv`、`special_known_cases_regression_14199_9.csv`")
    md.append("  - `analysis/test_results_14199_9.json`、`targeted_pytest_14199_9.log`、`full_pytest_14199_9.log`、`py_compile_14199_9.json`、`analysis_scripts/`（§14.199.9 脚本副本，不复制 pytest 测试文件避免重复收集）")
    md.append("- 新增/修改代码：`utils/evidence_ledger.py`、`state_machine/validation_pipeline.py`、`state_machine/controller.py`、`utils/certainty.py`；新增 `tests/test_validator_fixes_14199_9.py`（60 tests）。")
    md.append("- 新脚本：`scripts/reproduce_deep8_validator_issues_14199_9.py`、`scripts/replay_deep8_cases_14199_9.py`、`scripts/replay_validation_14199_9.py`、`scripts/review_replay_changes_14199_9.py`、`scripts/build_feedback_comparison_14199_9.py`、`scripts/write_report_14199_9.py`。")
    md.append("- 文档：更新 `plan.md`（§14.199.9 条目）、`KNOWN_ISSUES.md`（01–05 已修/06 保留）、`CONTROLLER_AUDIT.md`（§14.199.9 叠加审计）、`claude_operation_log.md`（含实际时间戳操作/提交回执）。")
    md.append("- 边界确认：未重跑 MLLM/专家/GPU、未 SFT、未跑 2000、未改运行策略、未改 KI-14199.8-06、未合并 main、未强推/清理工作区、保留历史实验/缓存/数据集与未跟踪 `dataset/pilot50`、`sft_data/pilot50_cross_domain_14171_20261222/pilot50_cross_domain_14171_20261222`。")
    md.append("")
    (EXP9 / "REPORT_14199_9.md").write_text("\n".join(md) + "\n",
                                            encoding="utf-8")
    print("wrote", EXP9 / "REPORT_14199_9.md",
          "lines", len(md), "chars", len("\n".join(md)))


if __name__ == "__main__":
    main()
