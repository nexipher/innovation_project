#!/usr/bin/env python3
"""Append §14.204 completion records to plan.md, KNOWN_ISSUES.md and
claude_operation_log.md from final analysis artifacts (idempotent)."""
from __future__ import annotations
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import explanation_consistency_14204_common as C
OUT = C.OUT; AN = C.ANALYSIS; AU = C.AUDIT; RD = C.REVIEW_DELTA


def jl(p, default=None):
    p = Path(p)
    return json.loads(p.read_text()) if p.exists() else (default if default is not None else {})


def main():
    S = jl(AN / "summary_explanations_14204.json")
    Q = S["explanation_quality"]; T = S["template_repetition"]
    GT = S["gt_consistency"]; PR = S["prediction_consistency"]
    route = jl(AN / "route94_summary.json"); rsub = route["subset94"]
    scs = {r["scenario"]: r for r in jl(AN / "route94_counterfactual_metrics.json")["scenarios"]}
    gs = jl(AN / "g_evidence_summary.json"); sf = gs["sample_flags"]
    gtr = jl(AN / "g_stage_transfer_summary.json")
    integ = jl(RD / "review_delta_integrity.json")
    ai = jl(AN / "ai_prereview_14204.json")
    issue = jl(RD / "data" / "issue_cases.json")
    r200m = jl(AN / "review_samples_200.json").get("meta", {})
    now = C.ts()
    sha = integ["zip"]["sha256"]; zb = integ["zip"]["bytes"]
    s0, s1, s2 = scs["S0_official_mechanism"], scs["S1_parsed_negative_counterfactual_skip_all_94"], scs["S2_ambiguity6_as_tampered_enter_other88_skip"]

    # ---------------- plan.md ----------------
    plan = ROOT / "plan.md"
    pt = plan.read_text()
    if "### §14.204 完成记录" not in pt:
        plan_add = f"""

### §14.204 完成记录：冻结2000图 G/I/J 解释质量、证据支撑与定位一致性离线评价（{now}，分支 `codex/benchmark2000-inventory`，起点 `803756f2`，Base `ff2f5370` 未改，main `a6138164` 未合并）

- **状态**：§14.204.1–§14.204.8 全部完成；独立离线分析，未重跑模型/专家、未修改 Base/正式评测成绩/A–J 历史产物/统一工作台、未 SFT、未合并 main；完成后停止等待人工审核。
- **范围与规则**：冻结 benchmark2000_v1 全2000图（R800/G400/T650/E150；edited800/primary783）；G 主解释 synthesis（1963可用/37无synthesis单列，绝不替代）；I response_official 无原生定位/局部标签（对应指标N/A）；J DTE 原始解释 + MFLM像素掩码与官方子串路由。统一双语规则、词表、语气（肯定/否定/假设/排除/描述）、64×64栅格空间代理（明确一致≥0.60/部分0.20–0.60/明显矛盾<0.20）、模板剥离、反事实、G证据审计和人工评分档位见 `EVALUATION_PROTOCOL_14204.md`；单测13/13 OK。所有自动/规则指标为代理，非人工解释正确率；AI预审8例明确非独立人工审核；人工字段全 blank pending。
- **解释质量主要结果（自动代理）**：G 完整+具体75.50%、任意明确判断99.64%、具体对象95.26%、对象+位置74.12%、依据100%、仅标签0、去模板重复0；I 完整+具体26.70%、具体对象29.25%、仅标签/套话65.25%（严格40.20%+套话25.05%）、原始重复77.65%、去模板唯一23.65%、模板分句占28.78%；J 完整+具体99.80%、具体对象99.95%、对象+位置39.85%、lighting/shadow 98.10%（通用无对象/位置分句56.55%，最高频固定lighting子句157次）、成对4-gram Jaccard 0.2334最高（句级高频分句指标0存在口径低估已披露）。配对（n=1963）：G 对象+位置比J高34.44pp（p≈0），J比I高38.26pp（p≈0），J lighting/shadow比G高57.16pp（p≈0），I 仅标签/套话比G高65.41pp（p≈0）。
- **空间一致性（自动代理）**：Explanation–GT edited800/primary783：G 可评价212(26.50%)/198(25.29%)，条件一致68.87%/73.74%；J 345(43.13%)/332(42.40%)，条件一致66.67%/66.87%；I 仅38(4.75%)/38(4.85%)，条件一致94.74%但低覆盖不可外推。共同可评价primary783 n=111 G/J一致率均72.97%（p=1.0）；全分母G-J配对n=769 J高9.49pp（p=2.45e-06）。Explanation–Prediction全2000：G 预测存在362/可评价296/一致214/部分72/矛盾8、文字阴性但预测存在21、文字肯定无预测140；J 预测存在906/可评价738/一致470/部分153/矛盾114、文字阴性但预测存在84、文字肯定无预测17；I N/A。高定位IoU≠解释可靠：primary783高maskIoU≥0.5 G109/J125，但解释阴性/矛盾 G2/J6；AI预审a501/c635/8c4b显示高IoU下文字方位/对象错误。
- **J 94条路由异常独立复核与反事实**：94=88真实阴性缺固定短语+6否定直拍/插画歧义；46R/25G/15T/8E；87非空掩码/7空；94/94 MFLM输入含固定“This photo has been tampered.”与DTE阴性原文冲突；未编辑真值局部掩码FP 64条；23真实编辑全非空但Mask IoU均值0.009399/最高0.124452、严格IoU=0有10条、hit≥0.1仅1条（预审“11条无交集”按严格0为10，已逐条披露）。S0官方成绩与§14.203完全一致；S1按DTE解析标签94条全跳过：局部掩码FP 499→435(−64)、SF14→7、P0.4492→0.4689、R0.5088→0.4800、F1 0.4771→0.4744、primary783预测Any391→368、bbox/mask IoU 0.1912/0.1583→0.1888/0.1580、总体Acc不变0.587；S2 6歧义按篡改阳性+88跳过：总体Acc0.589/MacroF1 0.5889、局部文字F1 0.4730(FP446)、掩码F1 0.4726(FP441/SF7)；S2b仅标签修正定位不变。反事实不生成新掩码、不覆盖正式成绩。
- **G 专家证据可追溯与阶段传递**：order/chain一致2000/2000；证据ID/候选ID缺失0；数值引用10,763次支持8,995+阈值区间1,729=10,724(99.64%)，不可支持39（33样本）；accepted区域359/362样本精确候选匹配（373/376区域）、来源不匹配2、reason数值不可支持0；多来源候选100样本低重叠合并0。问题：Ledger findings命中141样本（defect101）；未测量写成已测量11/已测量写成未测量8；强候选未采纳crosscheck139样本（既有strong_hit_not_adopted41）、无强候选但final Tampered独立120/summary129、既有weak_evidence_over_adoption131、无强候选却强宣称116（reasoning102/synthesis18/report7）；synthesis方向与最终区域disjoint 69/362有区域样本；reasoning→report工具丢失样本率68.77%/数值丢失98.15%/结论矛盾59；report→synthesis新增无来源事实36样本(38项)、结论矛盾83、局部矛盾51（文本级比较，非模型上下文唯一来源；report为短摘要已说明）。
- **审核集与增量包**：随机代表集 seed=14204 n=200（R80/G40/T65/E15，覆盖18/18数据集、6/6内容类）；典型问题集618行/512唯一（与随机200重叠53，单独标记不混入总体人工质量）；AI预审8例；人工空白表712行（200+512）字段全空 pending。`review_delta/` 不重复完整工作台，提供JSON/CSV/file:// JS（9个JS语法PASS）、每样本增量/40,885逐句mentions/94路由/G证据/随机200/典型集/AI预审/人工空白/资源映射；仅新增G最终区域叠加156张，原图/GT/专家热图/J掩码均引用既有相对路径，缺失资源0。ZIP `review_delta_14204.zip` {zb}B SHA256 `{sha}`。
- **交付/校验**：`REPORT_14204.md`、`EXECUTIVE_SUMMARY_14204.md`、`EVALUATION_PROTOCOL_14204.md`、`analysis/`（逐图CSV/JSON、质量/模板/GT/Pred/分层/配对/交叉/路由/G证据/200抽样）、`audit/`（route94、G证据明细/示例、典型案例）、`review_delta/`；脚本 `explanation_consistency_14204_common.py`、`test_explanation_consistency_14204.py`(13/13)、`analyze_explanations_14204.py`、`audit_j_route_14204.py`、`audit_g_evidence_14204.py`、`build_review_delta_14204.py`、`render_report_14204.py`、`finalize_docs_14204.py`。已校验单测、JS `node --check` 9/9、ZIP `unzip -tq`、ZIP SHA256、资源缺失0、人工空白字段全空、正式定位指标与§14.200/§14.203一致；更新 KNOWN_ISSUES.md 与 claude_operation_log.md；大体积数据/JS/ZIP留云端，轻量报告/分析表/脚本/协议/文档按原子提交入库。
- **边界/停止点**：未修改 Base `ff2f5370`、main `a6138164`、A–I/J 正式成绩、既有工作台或历史数据；未重跑模型/专家、未 SFT、未修复遗留问题；完成后等待人工审核。
"""
        plan.write_text(pt + plan_add, encoding="utf-8")

    # ---------------- KNOWN_ISSUES.md ----------------
    ki = ROOT / "KNOWN_ISSUES.md"
    kt = ki.read_text()
    if "## §14.204 解释质量、证据支撑与定位一致性离线评价（2026-12-30）" not in kt:
        ki_add = f"""

## §14.204 解释质量、证据支撑与定位一致性离线评价（2026-12-30）

- **KI-14204-01（自动规则代理 vs 人工正确率）**：本轮完整性/具体性/依据类型/模板/空间一致/证据支持均为可复现自动规则代理，不是独立人工解释正确率；G/I/J 对象语义是否正确、证据是否真实支持结论、强证据未采纳是否合理等必须由人工视觉审核确认。随机200与典型问题集人工评分字段全部空白 pending；AI预审仅8例且明确标记为非独立人工审核（`analysis/ai_prereview_14204.json`），不得冒充人工金标。G 37/2000无synthesis已单列，绝不静默用report/reasoning替代。
- **KI-14204-02（J 94条官方路由异常与反事实边界）**：独立复核94条=88真实阴性未命中固定短语+6否定直拍/插画解析歧义；46R/25G/15T/8E、87非空掩码/7空；94/94 MFLM输入固定前缀与阴性DTE原文冲突；64条未编辑局部FP；23真实编辑虽全非空但Mask IoU均值0.009399/最高0.124452，严格IoU=0有10条（局部预审“无交集11条”未强行采用，逐条见route94_detail.csv；hit≥0.1仅1条）。反事实S1（按解析标签全跳过94）使局部掩码FP499→435、SF14→7、F1 0.4771→0.4744、predictAny391→368、总体Acc不变；S2（6歧义阳性+88跳过）总体Acc0.587→0.589、局部文字F1 0.4748→0.4730、掩码F1 0.4726。反事实不生成新掩码、不覆盖§14.203正式成绩；机制缺陷（字符串路由漏跳+固定前缀冲突）与总体均值影响有限需区分报告。
- **KI-14204-03（G 证据可追溯性正反两面）**：正面证据链/ID/数值高保真：order/chain一致2000/2000、证据ID/候选ID缺失0、数值引用直接/阈值支持10,724/10,763(99.64%)、accepted区域精确候选匹配359/362样本(373/376区域)、多源低重叠合并0。问题需保留披露：Ledger findings命中141样本(defect101)、未测量写成已测量11/已测量写成未测量8、accepted区域来源不匹配2、独立数值不可支持39；强候选未采纳crosscheck139（既有strong_hit_not_adopted41）、无强候选但final Tampered独立120(summary129)、既有weak_evidence_over_adoption131、无强候选却强宣称116（reasoning102/synthesis18/report7）、synthesis方位与最终区域disjoint69；阶段文本传递report→synthesis新增无来源事实36样本、结论矛盾83、局部矛盾51；reasoning→report数值丢失98.15%为短摘要文本级现象，不等于模型内部上下文丢失，但synthesis新数值/新事实与矛盾需人工复核。I/J无独立专家链相关指标N/A，不将无工具调用记为解释错误。
- **KI-14204-04（J 模板指标口径与指标对照）**：统一句级模板指标对J为0/去模板唯一率100%，因J每条完整句多含具体对象/场景；但J lighting/shadow依据98.10%、通用无对象/位置lighting分句56.55%、最高频固定lighting子句实例157次、成对4-gram Jaccard 0.2334为三组最高，且固定Judge basis清单结构明显——不能据句级模板0推断J无模板化（已在协议/报告披露口径）。I 原始重复77.65%、去模板唯一23.65%、模板分句实例28.78%、标签/套话65.25%、异常字符1300/截断317；G去模板重复0/具体对象95.26%/对象+位置74.12%，但lighting/shadow仍有41.01%（通用分句5.40%）且G对象/方位语义正确性未人工验证。
- **KI-14204-05（高IoU≠解释可靠与空间代理局限）**：primary783高maskIoU≥0.5 G109/J125，解释仍可疑G2/J6；AI预审a501/c635（J mask IoU≈0.948/0.953但文字lower right与左下目标相反）与8c4b（G bbox≈0.75框左脸但文本说右侧奖杯嵌入人脸）说明定位IoU与语义解释正确性须分开评价。空间代理基于64×64栅格containment，多区域/大面积mask、方位指代不明、前景/背景词单列或排除；I仅约5%可评价覆盖率不可外推；G bbox与J像素掩码形态不同，均未修改正式Prediction–GT指标。G/J/I三组横向差异不得全部归因于解释能力（后端/提示/证据工具/输出形态不同）。
- **KI-14204-06（增量包与云端/边界）**：`review_delta/` 以sample_id接入，不重复制作完整2000工作台；仅新增G最终区域叠加156张，原图/GT/热图/J掩码引用既有相对路径，资源缺失0；ZIP `review_delta_14204.zip` {zb}B SHA256 `{sha}`；ZIP/data/JS/大JSON/逐句mentions/日志留云端不入Git，轻量报告/汇总分析表/脚本/协议/字段说明/资源映射/integrity入Git。未改Base ff2f5370/main a6138164/A–J正式成绩/历史产物/统一工作台，未重跑模型/专家，未SFT，未合并main。
"""
        ki.write_text(kt + ki_add, encoding="utf-8")

    # ---------------- claude_operation_log.md ----------------
    lg = ROOT / "claude_operation_log.md"
    lt = lg.read_text()
    if "§14.204.2–§14.204.8 全量离线分析、路由/G证据审计、增量数据包、报告与文档" not in lt:
        log_add = f"""

### [{now}] - §14.204.2–§14.204.8 全量离线分析、路由/G证据审计、增量数据包、报告与文档

* **当前操作动作**：完成 G/I/J 2000图解释质量/模板/GT/预测空间一致性分析、G/J配对统计；独立复算 FakeShield 94 条路由异常与4个反事实场景；独立审计 G 专家证据与阶段传递；固定种子抽随机200与典型问题集，生成8例AI预审（非人工）与空白人工表；构建 `review_delta/` 增量数据包（JSON/CSV/file:// JS+资源映射+G叠加+ZIP/SHA256）；渲染 REPORT/EXECUTIVE_SUMMARY/EVALUATION_PROTOCOL；更新 plan/KNOWN_ISSUES/本日志并校验。
* **对应计划锚点**：§14.204.2–§14.204.8。
* **核心变更说明**：统一规则实现于 `explanation_consistency_14204_common.py` 并通过13项单测。最终自动代理：G(I=1963 available) 完整+具体75.50%/具体对象95.26%/对象+位置74.12%/仅标签0；I 完整+具体26.70%/具体对象29.25%/仅标签套话65.25%/原始重复77.65%/去模板唯一23.65%；J 完整+具体99.80%/具体对象99.95%/对象+位置39.85%/lighting/shadow98.10%(通用分句56.55%，固定lighting子句157次)/Jaccard0.2334最高。空间：G edited800可评价212(26.50%)条件一致68.87%、primary783 198(25.29%)/73.74%；J 345(43.13%)/66.67%、332(42.40%)/66.87%；I 38(4.75%)/94.74%低覆盖不可外推；G/J共同可评价primary783 n111均72.97%(p=1.0)、全分母配对n769 J高9.49pp(p=2.45e-06)。Pred解释-自身：G预测362/一致214/部分72/矛盾8、文字阴性但预测存在21、文字肯定无预测140；J预测906/一致470/部分153/矛盾114、文字阴性但预测存在84、文字肯定无预测17；I N/A。高maskIoU≥0.5 G109/J125中解释可疑G2/J6；AI预审a501/c635/8c4b示高IoU文字方位/对象错误。J94路由=88缺固定短语+6否定直拍/插画；46R/25G/15T/8E；87非空/7空；MFLM前缀冲突94/94；未编辑局部FP64；23真实编辑均非空但maskIoU均值0.009399/max0.124452/严格0共10条/hit≥0.1仅1条；S1局部掩码FP499→435、SF14→7、F1 0.4771→0.4744、predAny391→368、总体Acc不变；S2总体Acc0.589/Macro0.5889、局部文字F10.4730、掩码F10.4726。G证据：order/chain一致2000、ID缺失0、数值支持10724/10763(99.64%)、accepted精确候选359/362样本(373/376区域)、Ledger findings141样本(defect101)、未测量误写11/已测量漏写8、强候选未采纳139(既有41)、无强候选但final Tampered独立120/summary129、弱证据过度采纳既有131、无强候选强宣称116(reasoning102/synthesis18/report7)、synthesis方向与区域disjoint69、report→synthesis新增无来源事实36/结论矛盾83。随机200 seed14204 R80/G40/T65/E15覆盖18数据集/6内容类；典型集618行/512唯一，与随机集重叠53单独标记；AI预审8非人工；人工空白712行全空pending。
* **涉及/修改的文件清单**：
  - 新增目录 `sft_data/benchmark2000_explanation_consistency_14204_20261230/`：`REPORT_14204.md`、`EXECUTIVE_SUMMARY_14204.md`、`EVALUATION_PROTOCOL_14204.md`、`analysis/`（解释质量/模板/GT/Pred/分层/配对/交叉/路由/G证据/200抽样/逐图/逐句mentions/AI预审）、`audit/`（route94_detail、g_evidence_detail/examples、案例）、`review_delta/`（data JSON+JS、csv、G最终区域叠加156张、FIELD_SCHEMA/README/resource_map/integrity）、`review_delta_14204.zip`({zb}B SHA256 {sha})与`.sha256`、`logs/`。
  - 脚本：`scripts/explanation_consistency_14204_common.py`、`scripts/test_explanation_consistency_14204.py`、`scripts/analyze_explanations_14204.py`、`scripts/audit_j_route_14204.py`、`scripts/audit_g_evidence_14204.py`、`scripts/build_review_delta_14204.py`、`scripts/render_report_14204.py`、`scripts/finalize_docs_14204.py`。
  - `plan.md`/`KNOWN_ISSUES.md`/`claude_operation_log.md` (Appended)；`.gitignore`（新增本轮云端大产物忽略规则）。
* **执行结果与验证状态**：读取并复用既有 records/traces/raw/专家证据/预测区域/掩码/GT，未重跑任何模型/专家；13/13单测通过；review_delta数据JS 9/9 `node --check` PASS；ZIP `unzip -tq` No errors；SHA256与`review_delta_14204.zip.sha256`一致 ({sha})；资源引用缺失0；人工空白评分字段全部为空；S0反事实指标与§14.203正式成绩一致；报告表1–9及8问回答已渲染；未改Base ff2f5370/main a6138164/A–J正式成绩/历史工作台；未SFT、未合并main；云盘余量25GiB(>8GiB guard)。
* **置信度或遗留待办（TODO）**：全部自动指标为规则代理；人工审核表空白等待独立视觉审核；AI预审8例不是人工金标；J 94路由异常与G证据问题按原样披露、本轮不修复遗留系统；大体积review_delta/data、zip、logs、大JSON/CSV留云端不入Git；待原子提交、推送当前分支并回读远端HEAD后停止等待审核。
---
"""
        lg.write_text(lt + log_add, encoding="utf-8")

    print(json.dumps({"timestamp": now, "sha": sha, "zip_bytes": zb}, ensure_ascii=False))


if __name__ == "__main__":
    raise SystemExit(main())
