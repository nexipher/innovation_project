#!/usr/bin/env python3
"""§14.199.8 individually audit the 8 deep system failures from §14.199.7.

Offline only: reads preserved traces/records/per-image rows and writes the
structured audit JSON/CSV/Markdown. No model/expert inference and no runtime
code modification.
"""
from __future__ import annotations

import csv
import glob
import hashlib
import json
import sys
from pathlib import Path

FIX = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
EXP7 = FIX / "sft_data/eval260_version_selection_14199_7"
EXP8 = FIX / "sft_data/eval260_version_selection_14199_8_20261226"
OUT = EXP8 / "analysis"
sys.path.insert(0, str(FIX / "scripts"))
import analyze_eval260_vs_14199_7 as A7  # noqa: E402

SIDS = [
    "e2928dc7d2111dc478cd", "67b90ce369425e70dd01", "6536ada654766bb961b3",
    "cd2cc0a2ca486160ad87", "3f2d77518d747525baf6", "aa47004b12ee417c71d1",
    "b82d43efc82e42278891", "310b6dc725250979af48",
]

# Hand-written audit conclusions after reading every trace/record in full.
ANNOTATIONS = {
    "e2928dc7d2111dc478cd": {
        "q1": "实际只执行 probe（E-f4f390290f，aigi_discriminator_score=0.000417，方向 Real）；trufor、pim 均未调用（OFFLINE 共享缓存中 TruFor 分数 0.9921、存在强候选，但会话从未向模型投递）。",
        "q2": "首轮 formal v1（turn2）：verdict=Uncertain，local_manipulation=Uncertain，certainty=Low；报告：“整图PROBE分数极低（0.0004），支持真实拍摄，但局部编辑未测量，无法判断是否存在局部篡改，故整体判定为Uncertain。”理由：PROBE低分支持整图Real，但局部无任何测量，按规则不能写Not tampered，故局部/整体Uncertain。",
        "q3": "共有两类 finding：(a) v1 的 certainty_invalid（真实schema错误：Uncertain 时 certainty 必须 null；代码 state_machine/validation_pipeline.py label_consistency 校验，实际是模型字段错误）；(b) v2/v3 的 fabricated_expert_result：触发句为“已执行记录显示局部工具trufor、pim仍可调用”，被截取为“已执行记录显示局部工具trufor”，代码 utils/evidence_ledger.py:2120-2153（_sentence_findings；_is_claim 把“显示”当结果动词，且“仍可调用”未被 _is_non_execution_status_clause 识别为状态句，_named_sources 把 trufor 绑定为未执行专家）。真实事实：会话只执行 probe，trufor/pim 未产生 token；“仍可调用”是工具可用性状态，不是专家测量结果，属控制器误报。",
        "q4": "控制器纠正信息不完整且互相冲突：turn2 的 LAST CHECK 文本同时合并了 (i) 结论字段检查/仅重写段“本轮是结案/仅重写裁决轮…不要调用任何工具”（utils/certainty.py:74-81）与 (ii) 普通调查段“本轮按普通调查/裁决协议执行…继续调查 <call_x>（可用 trufor、pim）”（mllm/output_protocol.py:78-95；controller.py:6472-6516 合并）。实际权限审计 permission=normal, allowed_actions=[call_one_untried_expert, rewrite_verdict], allowed_tools=[trufor,pim], model_turns_remaining=4, expert_calls_remaining=4。模型却按“不可再调用工具”改写了 v2；之后 fabricated_expert_result 反馈只说未执行专家、不能再调用，进入仅重写纠正，预算虽未耗尽（turns 4/6, experts 1/5）但已无补测机会。",
        "q5": "v2 把 certainty 改为 null，但仍 Uncertain/Uncertain；v3 与 v2 逐字相同，仍被 fabricated_expert_result 拒绝；final_status=correction_evidence_reference_failed，budget_exhausted=false，record.verdict=Uncertain（formal 判 SYSTEM_FAILURE）。不存在“纠正成正确结论但因旧状态被拒”，因为模型从未调用 trufor，结论本身仍错。",
        "q6": "原结论不正确（truth=Fake/Tampered；recorded=Uncertain/Uncertain，整图与局部均错）。报告字段“局部编辑未测量”在最终时点仍是事实（确实未调用），错误在模型放弃可调用的补测与反馈互相矛盾；不是“结论正确被误拒”。",
        "q7": "最终归因：模型错误为主（未调用可用 trufor，按“局部未测”判 Uncertain；且把“仅重写”当成禁止调用），叠加控制器纠正流程缺陷（合并反馈互斥指令，KI-14199.8-05）与控制器误拒（可用性句被判 fabricated_expert_result，KI-14199.8-01）。",
        "primary_cause": "model_error_plus_controller_feedback_contradiction_and_false_positive",
        "causes": ["model_error", "correction_flow", "controller_false_positive"],
        "label_correct": {"overall": False, "local": False},
        "conclusion_status": "首轮与最终标签均错误（both wrong）；报告“未测量”真实但未利用可用工具",
        "issues": ["KI-14199.8-01", "KI-14199.8-05"],
        "report_error_or_controller": "报告无虚构结果；拒绝链含控制器误报+反馈冲突；标签本身错误",
    },
    "67b90ce369425e70dd01": {
        "q1": "实际执行 probe（E-320a0d1665，0.048487，方向 Real）与 trufor（E-6e330d9d31，图级分数 0.17571）；pim 未调用。TruFor 三个候选中 c2 为预计算强候选：mean_response=0.838423，reliability=0.902132，strong_candidate=true，bbox [0,981,218,1000]，area_percent≈0.27%。",
        "q2": "首轮/最终唯一正式 v1（turn3）：verdict=Real，local_manipulation=Not tampered，certainty=High；报告：“图像整体为真实拍摄，无局部编辑迹象。PROBE 分数极低支持整图真实，TruFor 未发现强异常候选，其响应区域均为自然结构，不支持局部篡改。”理由却同时承认 c2 响应 0.838/可靠性0.902为“最强候选”，却错误断言“所有候选均未达到强档标准”，以“图像边缘/背景结构”排除 c2。",
        "q3": "唯一 finding：fabricated_expert_result（PIM）。触发句：“PIM 若在相同区域返回高响应，也仅能说明该区域存在局部异常，但无法证明是内容编辑…”，实际截取 clause“也仅能说明该区域存在局部异常”。代码 utils/evidence_ledger.py:2120-2153（条件子句“PIM 若…”未更新/清除 subjects，逗号后第二个分句“也仅能说明…”因动词“说明”被 _is_claim 当结果断言，继承 pim_expert 主语）；_is_claim 仅对当前 clause 判条件，逗号切断“若”作用域。真实事实：PIM 未调用，句子是条件假设（“若…也仅能说明…”），不是 PIM 实际结果，属控制器误报。",
        "q4": "控制器纠正信息：仅一条 fabricated_expert_result 反馈（turn3 -> evidence correction），列出已执行 probe/trufor 与未执行 pim，引用“也仅能说明该区域存在局部异常”称虚构 pim 结果；信息对 PIM 未执行这一点正确，但对条件句定性错误；不允许补测，直接要求仅重写完整公式（本轮是结案/仅重写裁决轮，禁止调用工具）。预算未耗尽（normal turns 4/6，expert calls 2/5），但本次没有 LAST CHECK 发出（review_action_permission_audit 零轮），模型也未获任何关于强候选 c2 的复核提示。",
        "q5": "v2 与 v1 的 verdict/local/report/reasoning 实质相同（仍称 all candidates not strong，仍保留条件假设句），再次被同一 fabricated_expert_result 拒绝；final_status=correction_evidence_reference_failed，budget_exhausted=false，record=Real/Not tampered，formal=SYSTEM_FAILURE。纠正无效且真实错误（强候选误读）从未被纠正。",
        "q6": "原结论非正确：truth=Fake/Tampered；recorded=Real/Not tampered（overall/local 均错）。报告“TruFor 未发现强异常候选”本身是事实错误（c2 strong_candidate=true），不属“正确结论被拒”。",
        "q7": "最终归因：模型真实错误为主（漏读/误判 c2 强候选、结论全错），叠加控制器误拒（条件 PIM 句判 fabricated_expert_result，KI-14199.8-01）与 LAST CHECK 强候选触发漏检（无 overlap 导致无 LAST CHECK、未利用预计算 strong_candidate，KI-14199.8-06）。",
        "primary_cause": "model_true_error_plus_controller_false_positive_and_review_gap",
        "causes": ["model_error", "controller_false_positive", "rule_boundary"],
        "label_correct": {"overall": False, "local": False},
        "conclusion_status": "首轮=最终标签均错（Fake/Tampered 真值）；报告含“无强异常候选”真实事实错误",
        "issues": ["KI-14199.8-01", "KI-14199.8-06"],
        "report_error_or_controller": "报告事实错误（c2 实为强候选）+ 校验误报；不属正确结论被拒",
    },
    "6536ada654766bb961b3": {
        "q1": "实际执行 probe（E-20d673f3be，0.999927）与 trufor（E-bdb9dbda74，图级分数 0.269414，候选 c1 响应 0.732/可靠性0.372，非强候选）；pim 未调用。",
        "q2": "首轮 formal v1（turn2，仅 probe 后）：Fake/Uncertain，certainty=High；报告“整图由AI生成…局部编辑未测量，故局部结论为Uncertain。”当时局部确实未测。LAST CHECK（coverage_review，local_uncertain_without_trufor）要求补测局部或说明；模型随后调用 trufor。完成 trufor 后的首次正式 v2（turn4）仍 Fake/Uncertain High，报告仍写“局部编辑未测量”，reasoning 写“当前尚未测量局部编辑”（此时已测量，真实事实错误）。",
        "q3": "finding：local_measured_claimed_unmeasured（measurement_state）。触发句：v2 “当前尚未测量局部编辑”；v3/v4/v5 “且局部编辑尚未测量”。代码 state_machine/validation_pipeline.py:703-713 将 raw_output（整段 reasoning+verdict）+ report/reasoning 拼接后扫描；:735-804 的 _LOCAL_MISSING_PATTERNS 命中，实际状态 local_measured=True（TruFor=E-bdb9dbda74）。真实事实：trufor 已实际测量并投递 token；但 final 的 reasoning 模板仍保留“尚未测量局部编辑/局部未测”旧句，属于全文真实事实冲突；结构化 report 字段在 v3 已改成“局部编辑已测量(trufor, E-bdb9dbda74)…”，报告的该子句并非旧状态。",
        "q4": "纠正信息：v1 LAST CHECK 完整准确（要求先 call trufor/pim 或说明）；permission=normal，allowed_actions=[call_one_untried_expert,rewrite_verdict]，allowed_tools=[trufor,pim]，turns_remaining=4，expert_calls_remaining=4，模型正确调用 trufor。v2 后 turn4 反馈准确引用“局部编辑尚未测量/已测量 TruFor=E-bdb9dbda74”，permission=normal? 审计显示第二轮的 permission 是 rewrite_verdict_only（allowed_actions=[rewrite_verdict_only], turns_remaining=2, experts=3）并进入证据纠正；但反馈称“结案文本”，未说明旧句只在 `<reasoning>`、report 已修正。之后 v4 evidence_correction 与 v5 extra_final_only（budget exhausted: normal turns 6/6 → extra 1 次）仍反复给同一句话，未给出段落定位或可删除句列表。",
        "q5": "v3/v4/v5 的 report 字段始终正确（已测量），但 reasoning 全文保留“局部编辑尚未测量”等旧句；三次纠正（v3, v4, v5）输出实际逐字相同；最终 extra_final_correction_objective_validation_failed，budget_exhausted=true，record=Fake/Uncertain，formal=SYSTEM_FAILURE。不是覆盖/旧状态引用错误，而是模型未改写 reasoning 且反馈未定位段落；纠正后报告字段正确、全文仍不一致。",
        "q6": "原结论部分正确：truth=Fake/Tampered；recorded=Fake/Uncertain（overall 正确、local 错误，c1非强候选，模型证据判断偏保守）。首轮 report 写“局部未测”在 v2 时是事实错误，v3 已修正；报告字段最终无“未测量”错误，但 reasoning 有；因此不能归为“结论正确被误拒”：整图标签正确是巧合于 Fake 真值，局部标签本就不对，且全文确含真实事实冲突。",
        "q7": "最终归因：模型纠正不完整/旧 reasoning 残留（真实事实冲突，模型错误为主）+ 规则/反馈边界（校验扫描 reasoning+report，反馈未定位 reasoning 段落，KI-14199.8-04）。控制器 finding 非误报。",
        "primary_cause": "model_stale_reasoning_correction_failure_plus_scope_feedback_boundary",
        "causes": ["model_error", "rule_boundary", "correction_flow"],
        "label_correct": {"overall": True, "local": False},
        "conclusion_status": "overall 正确、local 错（Fake/Uncertain vs Fake/Tampered）；report v3 正确，reasoning 残留旧句",
        "issues": ["KI-14199.8-04"],
        "report_error_or_controller": "report 字段最终无错；reasoning 残留真实冲突；模型三次未改",
    },
    "cd2cc0a2ca486160ad87": {
        "q1": "实际执行 probe（E-47e61605e2，0.026218）与 trufor（E-11d7cb54af，图级分数 0.630864）；TruFor c1 响应 0.688222、可靠性 0.639005、area_fraction 0.222072（22.2%）、strong_candidate=false；pim 未调用（共享缓存 PIM 有高响应/强候选但会话未投递）。",
        "q2": "首轮/最终正式 v1（turn3）：Fake/Tampered，certainty=High；报告：“图像整体为真实拍摄，但局部可能存在编辑，因此整体为 Fake。”理由/VLM suspicious_regions 写主要候选 c1（bbox [293,109,832,674]）响应0.688（区域响应中等），同区可靠性0.639（较高），覆盖图像22.2%，区域含主要文字，可能存在局部编辑；整体 Fake 因局部编辑。",
        "q3": "finding：misattributed_field。触发文本来自 structured `suspicious_regions` 的 reason JSON 片段：“TruFor 检测到该区域存在局部编辑候选，响应为 0.688（区域响应中等），同区可靠性为 0.639（较高），覆盖图像 22.2%…”。代码 utils/evidence_ledger.py:48-85（_split_clauses 把 `[` 当括号深度，JSON 数组内的逗号不再切分，整段 reason 变成同一 clause）；:2944-2979 的 area 模式未收录“覆盖图像”，:3023-3105 取最近前置角色“可靠性”；:2596-2627 将 0.222 判为 candidate_regions.c1.area_fraction 却被说成 reliability。真实事实：22.2%=area_fraction（0.222072），模型原文明确写“覆盖图像 22.2%”；0.639 才是 reliability。控制器误拒。",
        "q4": "控制器纠正信息不准确：v1 同时被 LAST CHECK（local_closing: tampered_without_strong_candidate；allowed_actions=[call_one_untried_expert,rewrite_verdict], allowed_tools=[pim], turns_rem=3, expert_calls_rem=3）与客观事实 misattributed_field 合并（objective_feedback_merged=true）。反馈引用该 JSON 片段称“0.222 是 area_fraction，不是句子所称的 reliability”，但模型实际写的是面积覆盖“覆盖图像 22.2%”，非可靠性；反馈未说明究竟哪段文字被误解析；随后 evidence correction 只允许重写（禁止调用），模型 v3 仅调整 reasoning 顺序/表达，仍保留正确句“覆盖图像 22.2%”，重复同一 finding。预算未耗尽（turns 5/6, experts 2/5）。",
        "q5": "v1/v2/v3 标签均 Fake/Tampered（与 truth 一致），v3 修改后仍在同一句保留“同区可靠性为0.639…覆盖图像22.2%”而再次被 misattributed_field 拒绝；final_status=correction_evidence_reference_failed，budget_exhausted=false；record=Fake/Tampered（完全正确），formal=SYSTEM_FAILURE。属于正确结论被误拒，不存在模型事实纠正失败。",
        "q6": "原结论标签完全正确（truth=Fake/Tampered）；报告字段/结构化字段引用的事实数值均正确（0.688响应、0.639可靠性、22.2%面积覆盖均与 token 一致）；报告措辞“图像整体为真实拍摄，但局部可能存在编辑，因此整体为 Fake”虽不够精确，但不是被拒原因也不是数值错误。误拒来自控制器把面积覆盖误配为可靠性。",
        "q7": "最终归因：控制器误拒（role/JSON 括号解析缺陷，KI-14199.8-02）。模型标签正确、引用正确；非模型真实事实错误。",
        "primary_cause": "controller_false_reject",
        "causes": ["controller_false_positive"],
        "label_correct": {"overall": True, "local": True},
        "conclusion_status": "标签完全正确（Fake/Tampered）；被控制器误拒",
        "issues": ["KI-14199.8-02"],
        "report_error_or_controller": "标签正确、报告数值引用正确；控制器误把 area_fraction 当 reliability",
    },
    "3f2d77518d747525baf6": {
        "q1": "实际执行 probe（E-fab4ba21bc，0.957055）与 trufor（E-152d0c8793，图级分数 0.450741）；TruFor c1 响应 0.956615、可靠性 0.70382、strong_candidate=true（bbox [313,330,434,423]，占0.86%），c2 0.841/0.359、c3 0.764/0.487 非强；pim 未调用。",
        "q2": "首轮 formal v1（turn3）：Fake/Not tampered，certainty=High；报告：“图像整体为AI生成（PROBE高分支持），但局部无编辑证据（TruFor强候选c1无法被原图内容解释且无PIM复核），故整体判定为Fake。”理由明确承认 c1 符合强候选标准，却以“区域为自然过渡、无明显编辑痕迹、无具体结构解释、无PIM复核”将其排除，判 Not tampered。",
        "q3": "finding：fabricated_expert_result（PIM）。触发句：“当前 TruFor 的所有候选均已排除，PIM 的响应若在相同区域，也需结合原图内容判断，但无证据表明其能改变局部结论。”截取 clause“但无证据表明其能改变局部结论”。代码 utils/evidence_ledger.py:2120-2153（条件子句“PIM 的响应若…”设置 subjects=[pim_expert]；下一分句动词“表明”触发 _is_claim，继承 pim_expert，被当结果陈述），_is_claim 条件判断只作用于当前 clause，且否定/假设“无证据表明其能改变…”被误判为 PIM 结果。真实事实：PIM 未被调用；该句是假设/缺席证据判断，不是 PIM 实际测量结果，属控制器误报。",
        "q4": "控制器纠正信息不准确且未覆盖真正问题：LAST CHECK（turn3）触发的是候选排除复核但只列 c2/c3（low_reliability），完全没列强候选 c1（review_action_permission_audit: c2/c3 low_reliability；allows_retest=true, allowed_tools=[pim], turns_rem=3, experts_rem=3），并提示“若仍 Not tampered 说明这些候选为何不影响”；客观事实同时报 fabricated_expert_result（PIM 假设句）。v2/v3 反馈误把条件句当 PIM 结果，且未提示 c1 strong_candidate=true 必须采纳或给出具体同区结构；模型仅在 v2 增加 c2/c3 说明，仍保留 c1 排除和同一 PIM 句。预算未耗尽（turns 5/6, experts 2/5）。",
        "q5": "v2/v3 与 v1 标签相同（Fake/Not tampered），仅补充 c2/c3 讨论，未改变 c1 强候选排除；v3 逐字同 v2；被同一 fabricated_expert_result 拒绝，final_status=correction_evidence_reference_failed，budget_exhausted=false；record=Fake/Not tampered，formal=SYSTEM_FAILURE。纠正未解决真实错误，反而被控制器误报阻断。",
        "q6": "原结论非完全正确：truth=Fake/Tampered；recorded=Fake/Not tampered（overall 正确、local 错）。报告有真实事实/规则错误：c1 是预计算强候选（strong_candidate=true），按提示“强自有候选无法指出具体结构应支持 Tampered”；报告虽写“无法被原图内容解释”却据此排除，不能算正确结论被拒。",
        "q7": "最终归因：模型真实错误为主（强候选 c1 未采纳，局部判错），叠加控制器误拒（PIM 假设句 fabricated_expert_result，KI-14199.8-01）与 LAST CHECK 强候选漏列（未利用 strong_candidate/需 overlap，KI-14199.8-06）。",
        "primary_cause": "model_strong_candidate_miss_plus_controller_false_positive",
        "causes": ["model_error", "controller_false_positive", "rule_boundary"],
        "label_correct": {"overall": True, "local": False},
        "conclusion_status": "overall 正确、local 错（Fake/Not tampered vs Fake/Tampered）；强候选未采纳",
        "issues": ["KI-14199.8-01", "KI-14199.8-06"],
        "report_error_or_controller": "报告真实事实/规则错误（承认强候选却排除）+ 校验误报；非正确结论被拒",
    },
    "aa47004b12ee417c71d1": {
        "q1": "实际执行 probe（E-8901fb1a2d，4.5e-05，方向 Real）与 trufor（E-38e5f92501，图级分数 0.834401）；主要候选 c1 响应 0.841/可靠性0.589（非强）；pim 未调用。",
        "q2": "首轮 formal v1（turn2，仅 probe 后）：Real/Uncertain，certainty=Medium；报告：“图像整体为真实拍摄，PROBE 工具显示低 AI 生成嫌疑。但局部编辑尚未测量，无法确定是否存在局部编辑。”当时局部未测。LAST CHECK coverage_review 要求补测；模型调用 trufor。完成 trufor 后的 v2（turn4）仍 Real/Uncertain Medium，报告已改为“trufor 工具检测到局部异常，但该异常区域与原图内容一致，无法确定是否为局部编辑”，但 reasoning 模板仍保留“但局部编辑尚未测量…目前尚未测量”等旧句（事实冲突）；v3/v4/v5 report 正确但 reasoning 仍残留。",
        "q3": "finding：local_measured_claimed_unmeasured。触发句：v2/v3 “但局部编辑尚未测量”；v4/v5 同句。代码 state_machine/validation_pipeline.py:703-713 拼 raw_output+report/reasoning 后扫描，:735-804 命中 _LOCAL_MISSING_PATTERNS，真实状态 local_measured=True（TruFor=E-38e5f92501）。真实事实：trufor 已测量；reasoning 确写“局部编辑尚未测量”、“目前尚未测量”，与工具状态直接矛盾；report 字段已写“trufor 工具检测到局部异常…”，report 子句无错。",
        "q4": "纠正信息：v1 LAST CHECK 准确（coverage_review local_uncertain_without_trufor；permission normal，allowed_actions=[call_one_untried_expert,rewrite_verdict]，allowed_tools=[trufor,pim]，turns_rem=4，experts_rem=4），模型正确调用 trufor。v2 后 turn4 反馈明确指出“具体问题表述：局部编辑尚未测量。请删除这类表述，明确写出已测量工具和 evidence_id”；事实与引用准确；后续 evidence_correction/extra_final_only 重复同一要求。权限第二轮为 rewrite_verdict_only（turns_rem=2, experts_rem=3）直至 normal turns 6/6 耗尽，extra_final_only 1 次；反馈不够定位“错误句在 reasoning 而非 report”，模型 v3 只稍微清理第一段仍留下 3 处旧句，v4/v5 完全重复。",
        "q5": "v2-v5 的 report 字段正确且写明 trufor 已测，但 reasoning 未清除“局部编辑尚未测量”；v4/v5 与 v3 逐字相同；extra_final_correction_objective_validation_failed，budget_exhausted=true，record=Real/Uncertain，formal=SYSTEM_FAILURE。纠正后标签仍未达 truth local（Not tampered），report 正确但全文事实冲突未修。",
        "q6": "原结论非完全正确：truth=Real/Not tampered；recorded=Real/Uncertain（overall 正确、local 错）。报告字段 v2 后事实正确（trufor 已测、区域与原图一致但无法确定）；被拒原因是 reasoning 残留旧状态句与反馈未定位段落的纠正失败；不是“正确结论被误拒”。",
        "q7": "最终归因：模型纠正失败/推理模板残留（真实事实冲突，主）+ 规则/反馈边界（校验含 reasoning、反馈不指明段落；KI-14199.8-04）；局部 Uncertain vs truth Not tampered 为模型证据判断偏保守。",
        "primary_cause": "model_stale_reasoning_correction_failure_plus_scope_feedback_boundary",
        "causes": ["model_error", "rule_boundary", "correction_flow"],
        "label_correct": {"overall": True, "local": False},
        "conclusion_status": "overall 正确、local 错（Real/Uncertain vs Real/Not tampered）；report 正确，reasoning 残留旧句",
        "issues": ["KI-14199.8-04"],
        "report_error_or_controller": "report 字段正确；reasoning 与工具状态冲突；模型多次未按反馈删除",
    },
    "b82d43efc82e42278891": {
        "q1": "实际执行 probe（E-14b820cc4d，0.048758，方向 Real）与 trufor（E-c300d0b9c7，图级分数 0.158782）；TruFor c1 0.641/0.548、c2 0.805293/0.832158 strong_candidate=true（bbox [965,466,1000,522]，area_percent≈0.14%）、c3 0.501/0.720；pim 未调用。",
        "q2": "首轮 formal v1（turn2，仅 probe 后）：Real/Uncertain，certainty=Medium；报告：“图像整体为真实拍摄，PROBE 工具分数低支持 Real。局部编辑尚未测量，无法确认是否存在局部篡改，故 local_manipulation 为 Uncertain。”当时局部未测；reasoning 还含规划式文字“调用 trufor 工具…因其能提供…”“调用 pim 工具…因其仅返回异常热图…”，被同时报 trufor/pim fabricated_expert_result（控制器误报）。LAST CHECK 要求补测；模型调用 trufor。完成 trufor 后 v2（turn4）仍 Real/Uncertain Medium，报告改为“局部编辑的测量结果不支持 Tampered，但也不能排除 Not tampered…”，reasoning 列出 c2 0.805/0.832 却错误说“所有候选均未达到强候选标准（TruFor强候选需响应≥0.75且可靠性≥0.60）”，并写“pim 工具尚未测量，但其仅返回异常热图…无法补充 trufor 的证据”。",
        "q3": "finding：fabricated_expert_result（PIM；v1 还有 trufor 同句）。触发句：v2/v3 “pim 工具尚未测量，但其仅返回异常热图，不提供图级分数和可靠性图，无法补充 trufor 的证据。”截取 clause“但其仅返回异常热图”；v1 中“调用 pim 工具进行局部编辑检测，因其仅返回异常热图…”也被报 trufor+pim。代码 utils/evidence_ledger.py:2120-2153：前句“pim 工具尚未测量”作为状态子句存 status_subjects=[pim_expert]，后续“但其…”由 _STATUS_ANAPHORA_RE（“其”）绑定回未执行 pim，而“返回”在 RESULT_VERBS 中使 _is_claim=true。真实事实：PIM 未调用；句子是工具能力说明，不是 PIM 实际结果，属控制器误报。",
        "q4": "控制器纠正信息不准确：v1 LAST CHECK 合并 closing_consistency + coverage_review（permission normal, allowed_actions=[call_one_untried_expert,rewrite_verdict], allowed_tools=[trufor,pim], turns_rem=4, expert_calls_rem=4）并把 pim/trufor 能力句误报 fabricated_expert_result；模型按提示调用 trufor 正确。v2 后反馈只允许重写（证明阶段 evidence correction）并再次误报 PIM capacity 句，称“pim_expert 在本会话没有产生任何 token，句子却陈述了它的结果”；没有提示 c2 strong_candidate=true 被模型误读，也没有要求排除强候选的具体结构；预算未耗尽（turns 5/6, experts 2/5）。",
        "q5": "v2/v3 标签均 Real/Uncertain（overall 正确、local 错）；v3 与 v2 逐字相同；被 fabricated_expert_result 拒绝，final_status=correction_evidence_reference_failed，budget_exhausted=false；record=Real/Uncertain，formal=SYSTEM_FAILURE。模型未纠正真实错误（c2 强候选误判），同时控制器误报阻断。",
        "q6": "原结论非完全正确：truth=Real/Not tampered；recorded=Real/Uncertain（overall 正确、local 错）。报告称“局部测量结果不支持Tampered，但也不能排除Not tampered”与 c2 strong_candidate=true 的事实/规则冲突（强候选应支持 Tampered，除非给出具体同区结构；模型未能解释强候选）。不属“正确结论被拒”，但整体 Real 若仅看 overall 是对的。",
        "q7": "最终归因：模型真实错误为主（漏认 c2 强候选并误称所有候选非强，局部 Uncertain 不达 truth）+ 控制器误拒（PIM 能力说明判虚构结果，KI-14199.8-01）+ LAST CHECK 未对 Uncertain/强候选发提示（KI-14199.8-06）。",
        "primary_cause": "model_strong_candidate_miss_plus_controller_false_positive",
        "causes": ["model_error", "controller_false_positive", "rule_boundary"],
        "label_correct": {"overall": True, "local": False},
        "conclusion_status": "overall 正确、local 错（Real/Uncertain vs Real/Not tampered）；漏认 c2 强候选",
        "issues": ["KI-14199.8-01", "KI-14199.8-06"],
        "report_error_or_controller": "报告/理由含强候选事实错误（c2 strong_candidate=true）+ 控制器误报；非正确结论被拒",
    },
    "310b6dc725250979af48": {
        "q1": "实际执行 probe（E-8e29c149ab，0.096344，方向 Real）与 trufor（E-797cce21b8，图级分数 0.399948）；TruFor c1 0.836219/0.404522/area 0.302029，c2 0.573581/0.83172/area 0.00016 (0.016%)，c3 0.553584/0.846013/area 0.000079 (0.0079%)；均非强候选（strong_candidate=false）；pim 未调用。",
        "q2": "首轮 formal v1（turn3，probe+trufor 后）：Real/Not tampered，certainty=High；报告：“图像整体为真实拍摄，无局部编辑痕迹。PROBE 评分低（0.096）支持真实；TruFor 未发现强局部编辑证据，其主要响应区域与原图内容一致，无可解释结构，故判定未被篡改。”reasoning 中 c1 0.836/0.405 正确，但写“其他候选 c2、c3 响应均低于 0.57，可靠性高，但响应区域极小（<0.02%）…”。真值：c2 mean_response=0.573581 > 0.57（模型真实数值错误）；c3 0.553584 <0.57；c2/c3 面积分数 0.016%/0.0079% 均 <0.02%（面积表述真实）。",
        "q3": "finding 两类：(a) v1/v2 comparison_inequality_mismatch（真实错误）：触发句“其他候选 c2、c3 响应均低于 0.57”，代码 utils/evidence_ledger.py:1851-2010 的 _descriptive_comparison_findings 按 mean_response 比较，实际 c2 0.573581 > 0.57，确为模型事实错误；(b) v1/v2/v3 fabricated_value（误报）：触发句“但响应区域极小（<0.02%）”，代码 :2944-2979 的 _ROLE_PATTERNS['response'] 把“响应区域”的“响应”当 response 指标、:3023-3105 因无 area 线索取 role=response，:1900-1907 有 % 用 value=0.02 与候选 mean_response 比较（c2 .573581/c3 .553584 均 >0.02）判 fabricated_value。真实事实：0.02% 是面积/覆盖比例（c2/c3 area_fraction 0.016%/0.0079%），不是 mean_response；模型 v3 已把“低于0.57”改为“高于0.55”（正确），但保留的 <0.02% 面积陈述为真，控制器却继续按 mean_response 误拒。",
        "q4": "纠正信息：v1 LAST CHECK（candidate_exclusion c1 low_reliability；permission normal, allowed_actions=[call_one_untried_expert,rewrite_verdict], allowed_tools=[pim], turns_rem=3, expert_calls_rem=3）与客观事实两项合并；比较错误 finding 准确，`<0.02%` fabricated_value 不准确（字段错配）。模型 v2 未改（还写了一段解释称系统指出不符但结论不变），v3 证据纠正将 <0.57 改为 >0.55（修复真实错误），但反馈仍要求修 <0.02%；模型保留该真实面积句，继续被 fabricated_value（mean_response <0.02）拒绝；权限第二轮仅重写（禁止调用），budget_exhausted=false，turns 5/6，experts 2/5。",
        "q5": "v3 纠正比较错误后仍被同一 fabricated_value 拒绝；final_status=correction_evidence_reference_failed，budget_exhausted=false；record=Real/Not tampered（与 truth 完全一致），formal=SYSTEM_FAILURE。不存在真实结论错误未纠正；是被控制器误报阻断。",
        "q6": "原结论标签完全正确（truth=Real/Not tampered）；报告无错误；v1 reasoning 的“<0.57”是真实数值错误，已在 v3 修正为“>0.55”；保留下来的“响应区域极小（<0.02%）”指面积覆盖，事实正确（c2 0.016%、c3 0.0079%）。被拒原因完全是控制器把面积百分比错配为 mean_response（KI-14199.8-03）。",
        "q7": "最终归因：控制器误拒（fabricated_value 字段绑定错误，KI-14199.8-03）为主；模型 v1 有轻微真实数值错误（已纠正）。结论完全正确仍被判 SYSTEM_FAILURE。",
        "primary_cause": "controller_false_reject",
        "causes": ["controller_false_positive"],
        "label_correct": {"overall": True, "local": True},
        "conclusion_status": "标签完全正确（Real/Not tampered）；真实数值小错已修正；被控制器误拒",
        "issues": ["KI-14199.8-03"],
        "report_error_or_controller": "标签/报告正确；area_fraction <0.02% 被错比 mean_response <0.02",
    },
}


def jload(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def wcsv(path, rows):
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else
                            json.dumps(r.get(k), ensure_ascii=False)
                            if isinstance(r.get(k), (list, dict)) else r.get(k))
                        for k in keys})


def main():
    smap = A7.load_sample_map()
    wide = {r["sample_id"]: r for r in csv.DictReader(
        open(OUT / "per_image_wide.csv", encoding="utf-8"))}
    recs = {}
    for p in glob.glob(str(EXP7 / "deep/B0B2/*/records.json")):
        for r in jload(p):
            if r.get("sample_id") in SIDS:
                recs[r["sample_id"]] = r
    out = []
    for sid in SIDS:
        p = glob.glob(str(EXP7 / f"deep/B0B2/*/traces/*_{sid}.json"))[0]
        tr = jload(p)
        rec = recs[sid]
        row = wide[sid]
        fv = tr.get("final_verdict") or {}
        vp = fv.get("validation_pipeline") or {}
        of = vp.get("objective_facts") or {}
        cands = (vp.get("candidates") or {}).get("candidates") or []
        ev_out = []
        tool_map = {"probe_dino_expert": "probe", "trufor_expert": "trufor",
                    "pim_expert": "pim"}
        for ev in tr.get("evidence_chain") or []:
            ev_out.append({
                "tool": tool_map.get(ev.get("source"), ev.get("call_id")),
                "source": ev.get("source"), "evidence_id": ev.get("evidence_id"),
                "raw_metric": ev.get("raw_metric"), "strength": ev.get("strength"),
                "support": ev.get("support"), "call_id": ev.get("call_id"),
                "candidate_count": len(ev.get("candidate_regions") or []),
            })
        checks = []
        for c in of.get("checks") or []:
            issues = []
            for it in c.get("issues") or []:
                d = (it.get("details") or {})
                f = d.get("finding") if isinstance(d.get("finding"), dict) else {}
                issues.append({
                    "category": it.get("category"), "code": it.get("code"),
                    "message": it.get("message"),
                    "sentence": d.get("sentence") or f.get("sentence"),
                    "phrase": d.get("phrase") or f.get("phrase"),
                    "value": d.get("value") or f.get("value"),
                    "field": d.get("field") or f.get("field"),
                    "details": d,
                })
            checks.append({
                "turn": c.get("turn"), "candidate_id": c.get("candidate_id"),
                "entry": c.get("entry"), "status": c.get("status"),
                "verdict": c.get("verdict"),
                "local_manipulation": c.get("local_manipulation"),
                "rejected_reason": c.get("rejection_reason"),
                "issues": issues,
            })
        timeline = []
        for c in cands:
            pv = c.get("parsed_verdict") or {}
            timeline.append({
                "candidate_id": c.get("candidate_id"), "entry": c.get("entry"),
                "check_turn": c.get("check_turn"),
                "objective_status": c.get("objective_status"),
                "adopted": c.get("adopted"), "rejected_reason": c.get("rejected_reason"),
                "verdict": pv.get("verdict"),
                "local_manipulation": pv.get("local_manipulation"),
                "certainty": pv.get("certainty"),
                "report": pv.get("report"),
                "raw_output": c.get("raw_output"),
                "raw_sha256": hashlib.sha256(
                    str(c.get("raw_output") or "").encode("utf-8")).hexdigest(),
            })
        first = timeline[0] if timeline else {}
        last = timeline[-1] if timeline else {}
        feedback_msgs = []
        for i, m in enumerate(tr.get("conversations") or []):
            v = str(m.get("value") or "")
            if m.get("from") == "user" and v.startswith("[System:") and i > 4:
                feedback_msgs.append({"index": i, "value": v})
        perm = fv.get("review_action_permission_audit") or {}
        ann = ANNOTATIONS[sid]
        entry = {
            "sample_id": sid,
            "dataset": smap[sid].get("dataset"),
            "group": smap[sid].get("group"),
            "truth": {"overall": smap[sid].get("truth_overall"),
                      "local": smap[sid].get("truth_local")},
            "image_path": str(rec.get("path") or smap[sid].get("path")),
            "trace_path": str(Path(p).relative_to(FIX)),
            "record_path": str(Path([x for x in glob.glob(str(EXP7 / "deep/B0B2/*/records.json")) if sid in Path(x).read_text()][0]).relative_to(FIX)),
            "executed_experts": ev_out,
            "executed_order": rec.get("executed_order"),
            "pim_called": rec.get("pim_called"),
            "first_verdict": first,
            "post_measurement_verdict": timeline[1] if len(timeline) > 1 else None,
            "timeline": timeline,
            "validation_checks": checks,
            "permissions": {
                "review_rounds": [
                    {"feedback_turn": r.get("feedback_turn"),
                     "source_verdict": r.get("source_verdict"),
                     "review_types": r.get("review_types"),
                     "permission": r.get("permission"),
                     "objective_issues": r.get("objective_issues")}
                    for r in perm.get("rounds") or []
                ],
                "permission_refusals": perm.get("permission_refusals"),
                "summary": perm.get("summary"),
            },
            "turn_accounting": fv.get("turn_accounting"),
            "final_recorded": {
                "verdict": rec.get("verdict"),
                "local_manipulation": rec.get("local_manipulation"),
                "certainty": rec.get("certainty"),
                "report": rec.get("report"),
                "verdict_status": rec.get("verdict_status"),
                "verdict_validation_failed": rec.get("verdict_validation_failed"),
            },
            "final_status": fv.get("final_status"),
            "formal_eval_mapping": {
                "raw_overall": row.get("B0_raw_overall"),
                "formal_overall": row.get("B0_formal_overall"),
                "recorded_overall": row.get("B0_recorded_overall"),
                "raw_local": row.get("B0_raw_local"),
                "formal_local": row.get("B0_formal_local"),
                "recorded_local": row.get("B0_recorded_local"),
                "verdict_accepted": row.get("B0_verdict_accepted"),
                "system_failure": row.get("B0_system_failure"),
                "failure_category": row.get("B0_failure_category"),
                "failure_reason": row.get("B0_failure_reason"),
                "objective_failure_reason": row.get("B0_objective_failure_reason"),
            },
            "correction_feedback_messages": feedback_msgs,
            "answers": {k: ann[k] for k in (
                "q1", "q2", "q3", "q4", "q5", "q6", "q7")},
            "final_cause": {
                "primary": ann["primary_cause"], "causes": ann["causes"],
                "label_correct": ann["label_correct"],
                "conclusion_status": ann["conclusion_status"],
                "report_vs_controller": ann["report_error_or_controller"],
                "new_issue_ids": ann["issues"],
            },
        }
        out.append(entry)
    (OUT / "deep8_failure_audit_14199_8.json").write_text(
        json.dumps({"schema": "deep8_failure_audit_14199_8/1",
                    "n": len(out), "cases": out}, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8")
    csv_rows = []
    for e in out:
        csv_rows.append({
            "sample_id": e["sample_id"], "dataset": e["dataset"],
            "truth_overall": e["truth"]["overall"],
            "truth_local": e["truth"]["local"],
            "executed_order": ">".join(e.get("executed_order") or []),
            "first_verdict": e["first_verdict"].get("verdict"),
            "first_local": e["first_verdict"].get("local_manipulation"),
            "first_certainty": e["first_verdict"].get("certainty"),
            "recorded_overall": e["final_recorded"].get("verdict"),
            "recorded_local": e["final_recorded"].get("local_manipulation"),
            "formal_overall": e["formal_eval_mapping"].get("formal_overall"),
            "formal_local": e["formal_eval_mapping"].get("formal_local"),
            "failure_reason": e["final_status"].get("failure_reason"),
            "budget_exhausted": e["final_status"].get("budget_exhausted"),
            "label_correct_overall": e["final_cause"]["label_correct"]["overall"],
            "label_correct_local": e["final_cause"]["label_correct"]["local"],
            "primary_cause": e["final_cause"]["primary"],
            "new_issue_ids": ",".join(e["final_cause"]["new_issue_ids"]),
            "q1": e["answers"]["q1"], "q2": e["answers"]["q2"],
            "q3": e["answers"]["q3"], "q4": e["answers"]["q4"],
            "q5": e["answers"]["q5"], "q6": e["answers"]["q6"],
            "q7": e["answers"]["q7"],
        })
    wcsv(OUT / "deep8_failure_audit_14199_8.csv", csv_rows)
    print(json.dumps({"ok": True, "n": len(out),
                      "answer_chars": {e["sample_id"]: sum(
                          len(v) for v in e["answers"].values()) for e in out}},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
