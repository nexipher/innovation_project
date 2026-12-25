#!/usr/bin/env python3
"""Historical issue matrix: P-01..25, PC-01..10 and later F/BA/BB/BD/ENG IDs."""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_common as A  # noqa: E402

rows = []


def add(iid, source, cat, sev, summary, v0, v1, shared, status, completion, level, evidence, arms, combo, action, related="", notes=""):
    rows.append({
        "issue_id": iid, "source_doc": source, "original_category": cat,
        "original_severity": sev, "original_summary": summary,
        "v0_status": v0, "v1_status": v1, "shared_or_new_in_14197": shared,
        "current_status_code": status, "completion": completion,
        "verification_level": level, "evidence_refs": evidence,
        "affected_arms_14_198": arms, "affects_A1_fast_B0_deep": combo,
        "suggested_action": action, "related_ids": related, "notes": notes,
    })


P = [
("P-01","A","S1/P0","首轮后原图与初始任务丢失；快判首轮收到深判默认任务",
 "conversation/initial image fixed? current V0 initial context single-source; verified 140/140 prompt hashes; all arms include original image and mode task",
 "same as V0; initial_context.py unchanged; 140/140 A1 fast hash verified",
 "shared_fixed","A","fixed","real_run","initial_context.py; traces 560 conversations first turn original image+mode task; audit_common state audit STATE-10; §14.196 baseline","all","fixed both modes; fast reuses task text; no regression",
 "keep; add context regression to freeze suite","P-14/PC-07","fixed+real verified"),
("P-02","A","S1/P0","已测局部工具被写成未测量未被发现（窄正则且受开关门控）",
 "objective validate_measurement_state always-on catches measured->unmeasured/failed/uncalled positive; V0 failures still present in A0 3 (1 local_measured in correction)",
 "V1/current shared layer active; B1 local_measured_claimed_unmeasured 2; uncalled negative not covered; local未检测 false positive",
 "shared_partial","C","partial","real_run","validation_pipeline.py:478-711; failure17 F17-01/02/11/13/15/17; evidence_citation_audit E-CIT-02/04/10/12","all","affects both; false positives and uncalled-negative holes remain",
 "P0/P1 fix regex/negative scope; keep always-on layer; add regression 51724/Imagen4/dafe/sub04","BA-1/BB-1/BB-3/F-1","partially fixed; do not mark complete"),
("P-03","A","S1/P0","客观事实校验与 LAST CHECK/模式混绑",
 "objective layer implemented & active fast/deep; last_check checks still deep+last_check; fast lacks extra final-only; coverage dual role",
 "same shared validation core; V1 not change validation; 17 failures show objective blocking active in both modes",
 "shared_partial","C","partial","real_run","validation_pipeline.py:902-1007; controller.py:5617,6820-7050,7130-7330; failure17; validation_pipeline_matrix.csv","all","objective always-on fixed; residual LAST CHECK/coverage & fast boundary impact",
 "keep objective always-on; do not re-tie to LAST CHECK; separately fix fast boundary/coverage overlap (P-17/BA-5)","P-17/BA-5/AX-1","core fixed, architecture residual"),
("P-04","A","S1/P1","evidence_check 纠正无条件覆盖终稿；纠正失败可能丢原合法裁决",
 "ValidationCandidateManager adopts only pass; failed corrections recorded not overwritten; 560 real traces final_status correct (17 failed keep raw separately)",
 "same shared ValidationCandidateManager; B1 8/A1 6/A0 3 failed corrections all rejected without silent overwrite",
 "shared_fixed","A","fixed","real_run","validation_pipeline.py:1082; failure17 cases candidate chain; failure17_summary; metric_reconciliation per_image vs trace 0 mismatch","all","fixed both; 17 failures are explicit system failures not silent overwrite",
 "keep; add regression for correction failure no-overwrite","AX-2","fixed; note no fallback to defective prior candidate by design"),
("P-05","A","S1/P1","多套并行派生状态；InvestigationTracker运行期不使用",
 "tracker runtime snapshot integrated; consistency 560/560 consistent; legacy sync still present",
 "V1 same; runtime 560 consistent; no single object",
 "shared_fixed_behavior","B","partial","real_run","investigation_state_audit.csv STATE-01/03; runtime_usage_summary; controller tracker sync","all","tracker authoritative both; legacy duplicate variables remain",
 "keep single runtime snapshot; finish P-16 cleanup later, regression only","P-16/AW-1","behavior fixed; architecture residual"),
("P-06","A","S1/P1","校验门控/预算/去重不对称；同裁决多轮反馈或漏反馈",
 "review permission unified, client retry separate from turns; fast lacks extra final-only, client retries hidden, 17 failures include fast boundary (F17-01/03)",
 "V1 same; B1 extra final-only 3 all failed; forced 1; fast format retry 278/195 bad attempts; certainty nonblocking",
 "shared_partial","C","partial","real_run","controller.py:2821,4025,6535,6801,7578,7631,8058; budget_analysis.csv; format_retry_analysis.csv","all","affects both; fast boundary/format retry and deep extra/certainty gaps remain",
 "fix format/action contract and fast boundary policy; document worst-case; certainty gate decision","AZ-1/AZ-2/BA-2/ENG-13","partially fixed; budget/permission asymmetry remains"),
("P-07","A","S1/P1","报告静默替换/前缀与硬编码兜底；reasoning不检查",
 "report verbatim/no prefix/no fallback; report_check 560/560 (present,True,False,False); dead normalize helper only",
 "V1 same; 560/560 verbatim preserved; no silent report rewrite",
 "shared_fixed","A","fixed","real_run","controller.py report_check; runtime_usage_summary report_check all arms (present,True,False,False); failure17 report_check","all","fixed both; dead helper/legacy history only",
 "keep verbatim; remove dead helper later with tests","P-21/BD-7/ENG-10","fixed+real verified"),
("P-08","A","S1/P0","提示词规则相互冲突/缺失",
 "V0 conflicts; V1 shared semantics added but conflicts remain (fast bare verdict vs Structure B, PIM tool description self-contradiction, rule7 vs corroborate, stale certainty rule, length growth)",
 "V1 partial improvement but conflicts still measurable; prompt hashes verified",
 "shared_partial_v1_changed","C","partial","real_run","prompt_conflicts.csv PCF-01..10; prompt_inventory.csv; failure17 F17-06 etc; hash checks","all","A1 fast uses V1 with conflicts; B0 deep keeps V0 conflicts; isolate profiles then fix text",
 "P1 fix PCF-01/04/05/06/07; keep semantic core; no threshold changes without tests","PC-01..PC-10/BA-4/F-3","prompt conflicts still active; V1 deep not selected"),
("P-09","A","S2/P1","PIM区域检查/紧凑投递丢失空间语义；legacy same_region_support与mask relation并存",
 "tokenizer has spatial evidence/candidate_status; but 51724 same-region false positive and merged PIM candidates 12/55; legacy compact keys remain",
 "V1 token adds candidate_status/band_meaning but same_region validator unchanged; PIM merged candidate issue persists",
 "shared_partial","C","partial","real_run","evidence_citation_audit E-CIT-01/02/15; pim_permission_audit; failure17 F17-10; candidate tokenizer.py:900-980","all","A1 fast no local same_region checks normally; B0 deep same_region validator shared; PIM merged candidates affect both","B0 deep must keep V0 tokens; fix validator/shared semantics without changing tokens","P-23/BA-3/F-5/ENG-11/BD-1","active false positive/merged boundary"),
("P-10","B","S2/P2","提示词/状态/证据文本严重重复，上下文负担大",
 "duplicated prompt/state notes; V1 fast chars +5413 (+19.50%) despite some dedupe; state note msgs 270/241/282/285",
 "V1 changes wording/dedup but duplication remains; fast 33,167 chars",
 "shared_active","C","partial","real_run","prompt_inventory.csv; prompt_conflicts PCF-03/08; format_retry_analysis state counts","all","A1 fast burst cost; B0 V0 deep 44.6k chars; keep per-profile text frozen until measured",
 "P2 compress duplicates only after hash/behaviour tests; don't change V0/V1 baseline payloads silently","P-18/PC-10/BD-7","duplication persists; cost/attention risk"),
("P-11","B","S3/P2","死/遗留提示常量与配置",
 "dead constants remain (legacy_fast_policy, message_builder FORENSIC_SYSTEM_PROMPT etc); not in active prompt",
 "V1 retains old constants; fast prompt hash excludes them; no runtime effect",
 "shared_legacy","D","not_applicable","code_offline","prompt_inventory hash matches; legacy_fast_policy.py; message_builder constants; PCF-09","all","no active effect; isolate/remove later",
 "quarantine/delete dead constants with tests; do not touch active prompt hashes","P-12/BA-4/BD-7/ENG-12","legacy only"),
("P-12","B","S3/P2","旧halting v1/v2/HaltingChecker与v3遗留confidence字段共存",
 "HALTING_POLICY=v3 active; v1/v2 not executed 560; legacy confidence fields absent in v3 deep/fast records",
 "V1 same; 0 execution of legacy halting; schema v3",
 "shared_legacy","D","not_applicable","real_run","budget_analysis config; runtime 560 halting v3; halting_v3.py; controller legacy branch","all","no active effect",
 "replay-only quarantine; remove legacy confidence from active schemas later","P-12/BA-6/F-6","legacy only"),
("P-13","B","S2/P2","只读审计模块复制运行期规则并反向import controller私有函数",
 "spatial_evidence_audit/investigation_audit still audit-only copies/private imports; our audit uses own pure helpers and does not alter runtime",
 "V1 unchanged; audit-only risk not active failure",
 "shared_legacy_risk","D","open_architecture","code_offline","state_machine/spatial_evidence_audit.py; investigation_audit.py; audit_common.py","all","audit-only; no current runtime effect",
 "extract shared pure claim functions later; keep audit read-only until then","P-17/BA-6/F-6","architecture/audit risk"),
("P-14","B","S2/P2","双conversation/日志源与trace真值歧义",
 "single conversation/trace source; context audit 0 violations 560; initial tasks/images preserved",
 "V1 same; 560/560 context consistent",
 "shared_fixed","A","fixed","real_run","investigation_state_audit STATE-10; traces; context audit; initial_context.py","all","fixed both",
 "keep; no action required in freeze except regression","AT/AV","fixed+real verified"),
("P-15","B","S3/P2","大量自然语言正则累积，难维护且互斥困难",
 "regexes still active; 17 failures majority regex/scope issues (F17-02/04/05/06/07/08/09/10/11/14); uncalled negative hole",
 "V1 shared validation unchanged; V1 prompt/evidence wording changes trigger some (e.g. 51724 B1 vs B0)",
 "shared_active","C","open","real_run","failure17_summary; evidence_citation_audit; validation_pipeline_matrix; rule inventory B rules","all","A1/B0 shared regex bugs; must fix before freeze",
 "P0/P1 high-precision structured claim fixes + regression; no broad regex expansion without tests","BA-1/BD-1/F-1/ENG-01","still affects correctness/validity"),
("P-16","C","S1/P1","统一InvestigationState与EvidenceLedger缺失",
 "runtime tracker used & consistent 560, but snapshots/ledger/candidate/outcome rebuilt in multiple places; no single object",
 "V1 unchanged architecture; fast/deep shared state core",
 "shared_partial","B","partial","real_run","investigation_state_audit STATE-01..04; runtime tracker consistency 560","all","behavior consistent; architecture debt; preserve runtime tracker",
 "do not refactor before freeze; only add pure projection helpers if needed for fixes","P-05/BA-5/F-4","behavior fixed; architecture open"),
("P-17","C","S1/P1","统一校验架构缺失：客观/主观/策略/纠正层次未分",
 "objective layer unified but LAST CHECK/coverage/local_closing/evidence_check still parallel; coverage dual role; double feedback risk",
 "V1 same validation code; V1 notes only; 560 real runs have LAST CHECK counts huge (coverage 97/96, etc.)",
 "shared_partial","C","partial","real_run","validation_pipeline_matrix; runtime_usage_summary last_check_kinds; controller.py:2821/5669/5744; failure17","all","both modes share; A1 fast only preclose/fixed Real review not LAST CHECK; B0 has full LAST CHECK",
 "P1 define single ReviewPlan/FeedbackPlanner; delete duplicate legacy paths after regression","P-03/BA-5/F-4/ENG-12","active overlap/multiple feedback"),
("P-18","C","S2/P1","Prompt构成非单一来源，mode/配置/legacy串扰",
 "prompt still assembled message_builder+config+legacy restore+controller notes; V1 adds evidence_semantics; hashes recorded per prompt",
 "V1 has more sources (evidence_semantics/candidate_policy); fast/deep unified via request_mode but no explicit profile; migration needs profiles",
 "shared_partial_v1_changed","B","partial","code_offline","prompt_inventory.csv; version_migration_matrix MIG-02/08/16; git diff 6 files","all","must add explicit profile isolation for A1fast+B0deep; no single PromptBuilder yet",
 "P1 implement profile manifest/PromptSpec before freeze; keep V0/V1 exact hashes","PC-07/BA-4/BD-7/ENG-12","prompt source fragmentation active but controlled by hashes"),
("P-19","C","S2/P1","ToolExecutor/Evidence接口不统一，状态分类不显式",
 "tool dispatch/status/tokenizer/rectifier logic works 560 with 0 unavailable/duplicate/failure; token schema still many keys; no ToolOutcome enum",
 "V1 changes PIM/token notes only; interface split remains; versioning needed for profiles",
 "shared_partial_v1_changed","C","partial","real_run","runtime_usage_summary all arms; evidence_citation_audit E-CIT-15; migration MIG-06/07","all","A1 fast uses V1 tokenizer; B0 V0; merged PIM candidate risk active",
 "keep current interfaces; add profile parameter & golden tokens; don't rewrite executor before freeze","P-09/P-23/BA-3/F-5","partial; tokenizer/notes version coupling"),
("P-20","C","S2/P1","final InvestigationSnapshot/synthesis fields/evidence check object not unified FinalizationSnapshot",
 "final snapshot frozen, synthesis fields/evidence checks present 560; no single FinalizationSnapshot lifecycle",
 "V1 same; synthesis executes deep only; B1 132 completed/8 skipped failed verdicts",
 "shared_fixed_behavior","B","partial","real_run","investigation_state_audit; runtime_usage_summary synthesis B0 140/B1 132; controller._run_independent_synthesis","all","behavior present; lifecycle object not formed",
 "keep read-only finalization ordering; no big-bang object before freeze","P-21/F-4","behavior fixed; architecture residual"),
("P-21","C","S2/P1","报告静默改写/前缀取消、无显式mutation contract",
 "report verbatim verified 560; synthesis naturalize only input; compatibility whole_image_generation attached; mutation contract not explicitly documented",
 "V1 report unchanged; same shared code",
 "shared_fixed_behavior","B","partial","real_run","report_check 560; controller._attach_joint_fields; synthesis_report.py; failure17 report fields","all","no silent report edit in new runs; contract docs still pending",
 "document frozen-field contract in final design; keep report verbatim","P-07/BA-6","behavior fixed; contract documentation residual"),
("P-22","D","E? / P1→SFT","证据采纳/视觉判断不稳定",
 "model behavior remains; §14.198 17 failures largely engineering but ENG-03/04 and adoption issues; B1 85 vs B0 94",
 "V1 improved strong recall but over-adoption/real FP; model capability issue",
 "shared_model_limitation","E","open","real_run","failure17 summary (raw correctness etc); ENG-03/04; §14.198 summary merged136; KNOWN_ISSUES BA-8/BB-9","all","model/calibration limitation; not controller fix",
 "SFT/calibration/new holdout after engineering freeze; no hardcoded labels","P-22/BA-8/BB-9/BD-2/BD-3","model capability/data limitation"),
("P-23","A? B?","S2/P1","PIM价值判断/阴性/独立/同区语义",
 "V0 PIM semantics fragmented; uncalled negative missed; merged candidate; V1 shared PIM review adds autonomy but 12/55 merged candidate and B1 51724 false same-region remain",
 "V1 fast PIM 33→1 (prompt/autonomy, permission same); B0 9→B1 12; no PIM-first; offline cache not model-visible",
 "shared_partial_v1_changed","C","partial","real_run","pim_permission_audit.csv; evidence_citation_audit E-CIT-01/02/04/15; failure17 F17-10/13/17; prompt conflicts PCF-04/07","all","both modes share negative/merged bugs; V1 deep changes PIM notes (not selected if B0 kept)",
 "P1 fix uncalled negative + merged candidate semantics; keep autonomous permission; no forced PIM","P-09/BA-1/BA-3/BB-3/F-1/F-5/BD-6","engineering + model partial"),
("P-24","D","S1?/P2","区域坐标XY/YX/空间语义需提示示例/结构化适配/独立评测",
 "internal YX convention unchanged; no new coordinate fix in 14.198; bbox outputs sometimes wrong vs GT (BB-4/BB-11)",
 "V1 shared spatial evidence semantics changed; coordinate convention unchanged; B0 keep V0",
 "shared_model_limitation","E","open","real_run","KNOWN_ISSUES BA-10/BB-4/BB-11; evidence_citation_audit curated rows; §14.198 loc_hit","all","model/domain limitation; not 17-failure root cause",
 "defer prompt example/structured adapter/independent eval; no freeze change","BB-4/BA-10","model/data limitation"),
("P-25","D","S1?/P2","SFT/校准数据与长期评测口径",
 "no SFT performed; 260/2000 not run; 140 dev set reused; cross80 observation-only 4 samples",
 "same; no training; SFT deferred after freeze","shared_model_limitation","E","open","metric_reconciliation denominator_note; KNOWN_ISSUES BA-12/BD-9","all","deferred; no active effect on A1fast+B0deep; both share data limitation","model/data/SFT limitation; keep 140 as dev not holdout",
 "defer SFT/new holdout to §14.204; freeze engineering first","BA-12/BB-8/BD-9","SFT/data limitation"),
]
for _idx, t in enumerate(P):
    if len(t) != 16: raise SystemExit(f"P idx={_idx} len={len(t)} id={t[0]}")
    iid, cat, sev, summ, v0, v1, shared, st, comp, lvl, ev, arms, combo, act, rel, notes = t
    src = "CONTROLLER_AUDIT.md §1.2 (original)"
    if iid == "P-23": src += " / updated §18/20"
    add(iid, src, cat, sev, summ, v0, v1, shared, st, comp, lvl, ev, arms, combo, act, rel, notes)

PC = [
("PC-01","PC","S2/P2","相互印证: 规则7禁‘交叉验证/相互验证/共同支持/相互支持’ vs TruFor+PIM同区可相互印证/coverage mutual strong/synthesis口径",
 "V0 conflict exists; V1 shared semantics uses corroborate/strengthen support but rule7 still bans 共同支持; synthesis V1 still says 可分别或共同支持",
 "V1 changed text but conflict persists; prompt hashes verified",
 "shared_conflict","C","partial","real_run","prompt_conflicts PCF-06; evidence_citation_audit E-CIT-01; prompt_before/after rule7+synthesis lines","all","A1 fast/B0 deep both have rule conflicts; no direct F17 system failure causality alone",
 "unify terminology: allow separate support/overlap, forbid cross-task mutual proof; adjust coverage/rule7/test","P-08/BA-4/BD-7","active prompt conflict"),
("PC-02","PC","S2/P2","直接结案 vs 必须补测: state_note allows reasoned closing vs coverage/closing_gap demands test",
 "V0 state note + coverage; V1 conditional action wording but fast still no LAST CHECK; deep LAST CHECK closing_gap 7/12, coverage 97/96 checks",
 "V1 text softened; same checkers; runtime LAST CHECK still many",
 "shared_active","C","partial","real_run","runtime_usage_summary last_check_kinds; validation_pipeline_matrix; prompt_inventory state note; controller.py:5630/5906/5985","all","B0 deep affected by closing_gap/coverage (7/12,97/96); A1 fast only preclose one-shot",
 "keep LAST CHECK semantic; unify closing criteria and budget; avoid forcing calls; policy docs","P-03/P-17/BA-5","active semantic tension / feedback volume"),
("PC-03","PC","S2/P2","单专家vs双专家: model can close with one expert vs repeated hints/last check",
 "V0 repeated local hints; V1 adds conditional action/PIM autonomous; still LAST CHECK local hints; no forced PIM observed",
 "V1 fast/deep PIM calls dropped/autonomy; B0 9 PIM; model sometimes over/under calls",
 "shared_partial_v1_changed","C","partial","real_run","pim_permission_audit; prompt_inventory; runtime_usage_summary expert_calls/single_expert","all","A1 fast single expert 40/140; B0 deep single 7/140; permission unchanged",
 "clarify sufficiency conditions; remove duplicated pressure; keep model autonomy; no PIM hard rules","P-08/BA-3/BD-6","policy tension partially mitigated"),
("PC-04","PC","S2/P2","强证据独立支持 vs 可见痕迹/具体内容要求",
 "V0 contradictory lines; V1 shared semantics explicitly allows strong independent support; still specific counter-evidence requirements",
 "V1 improves strong recall but over-adoption/visual reject remains (BD-2/BD-3/ENG-03/04)",
 "shared_partial_v1_changed","C","partial","real_run","prompt_conflicts PCF-03/08/10; failure17 F17-05/10; KNOWN_ISSUES BD-2/3","all","A1 fast uses V1 semantics; B0 uses V0 (old conflict) if migrated",
 "isolate profiles; keep semantic redline; do not hardcode labels; calibrate/SFT later","P-08/P-22/BB-9/BD-2/BD-3","prompt/model boundary"),
("PC-05","PC","S2/P2","PIM无可靠性vs强响应独立支持；PIM tool description says provides local score/conf maps then says NO image score",
 "V0/V1 prompt PIM tool description self-contradictory; PIM token no reliability; V1 shared PIM review; merged candidate ambiguity",
 "V1 did not fix tool text; PIM fast 33→1; deep 9→12; PIM first 0",
 "shared_conflict","C","partial","real_run","prompt_conflicts PCF-04/07; pim_permission_audit; failure17 F17-10/13/17; evidence_citation_audit E-CIT-15","all","both V0/V1 prompts; B0 V0 PIM text must be corrected if shared fix; permission same",
 "fix PIM tool description contradiction; explicit own vs merged; keep no forced PIM","P-09/BA-3/F-5/BD-6","active prompt conflict + candidate semantics"),
("PC-06","PC","S2/P2","Unmeasured vs 阴性 vs Uncertain混用；state note places 尚未测量与Uncertain",
 "V0 mixed; V1 state notes updated; shared validation now distinguishes measured/failed, but uncalled negative missing and certainty nonblocking; fast abstention audit misclassification",
 "same + V1 PIM autonomy; 6 accepted certainty failures; fast 9 failures missing verdict_validation_failed",
 "shared_active","C","partial","real_run","investigation_state_audit STATE-05/06/07; failure17; evidence_citation_audit E-CIT-02/04/10/12","all","shared state/validation; fast audit bug plus uncalled negative; B0 deep LAST CHECK also mixed",
 "P1 fix verdict_validation_failed propagation & certainty acceptance; unify state enum; no silent normalization","P-02/P-03/P-15/BA-1/BB-3/STATE-06/07","active validity/audit issue"),
("PC-07","PC","S2/P2","fast/deep共享串扰",
 "V0 shared builder/constants; V1 mode-specific prompt assembly improved but shared semantics/candidate notes/tokenizer files couple modes; fast prompt 33.2k includes deep concepts/certainty remnant",
 "V1 fast/deep prompts differ but shared modules; mixing profiles will crosstalk; needs profile switch",
 "shared_partial_v1_changed","C","partial","real_run","prompt_conflicts PCF-01/02/03/08; version_migration_matrix MIG-02/05/06/07/08/16","all","A1/B0 migration must isolate profiles; don't use V1 deep or V1 candidate_policy for B0",
 "implement explicit immutable profile manifest; hash tests; fast/deep separate builders","P-08/P-18/BA-4/ENG-07","active cross-mode risk"),
("PC-08","PC","S3/P2","工具/字段命名与可识别性；旧常量/registry",
 "V0 legacy constants/compact keys; V1 part cleaned but old constants still; new token keys/candidate_status; legacy same_region_support still possible",
 "V1 tokenizer adds band_meaning/candidate_status, scope field order; names mostly consistent; dead constants remain",
 "shared_partial","D","not_applicable","code_offline","prompt_conflicts PCF-09; prompt_inventory; migration MIG-06/07; legacy_fast_policy.py","all","legacy/no current failure; preserve names in profile migration",
 "clean dead constants after freeze; version token schema in frozen profiles","P-11/BA-4/BD-7","legacy/naming debt"),
("PC-09","PC","S2/P2","阈值/政策位置多处自然语言复制 vs 代码常量",
 "V0 thresholds duplicated; V1 shared semantics repeats 0.75/0.60/0.90 across modules; ledger legal threshold scope bug causes F17-04/05/07/08/14",
 "V1 adds shared text with thresholds; code candidate_policy unchanged; false threshold findings active",
 "shared_active","C","open","real_run","prompt_conflicts PCF-10; evidence_citation_audit E-CIT-05..08; evidence_ledger.py:545-946; failure17","all","A1/B0 both share ledger bugs; prompt repeated values increase model quoting risk",
 "P0/P1 single threshold source + ledger scope fix; tests for 0.4/0.6/0.75/0.9/inequalities","P-08/P-15/AR/AS/BB-7","active threshold validation bugs"),
("PC-10","PC","S2/P2","上下文长度/重复与过度简化历史退化",
 "V0 deep 44.6k/fast27.8k; V1 deep45.8k/fast33.2k (+19.5% fast); duplicate blocks/shared semantics; state/evidence token repeated",
 "V1 prompt chars grew on both modes; no new compression; fast retry adds failed attempt tokens",
 "shared_active","C","partial","real_run","prompt_inventory.csv section shares; prompt_conflicts PCF-03/08; format_retry_analysis token pct","all","A1 fast context burden; B0 V0 large; keep frozen until measured; compression candidate",
 "P2 compression later with prompt hash/regression; do not change V0/V1 payload in freeze fix without A/B","P-10/BA-4/ENG-07","cost/context active; no isolated label causality"),
]
for _idx, t in enumerate(PC):
    if len(t) != 16: raise SystemExit(f"PC idx={_idx} len={len(t)} id={t[0]}")
    iid, cat, sev, summ, v0, v1, shared, st, comp, lvl, ev, arms, combo, act, rel, notes = t
    add(iid, "CONTROLLER_AUDIT.md §4.3/§8.2 (original PC ledger)", cat, sev, summ, v0, v1, shared, st, comp, lvl, ev, arms, combo, act, rel, notes)

# later F issues
F = [
("F-1","§18.3","high engineering","未测专家负向声明漏检（51724）","未修；V0/V1 shared","same shared","shared","C","open","real_run","failure17 F17-13/17; evidence_citation_audit E-CIT-02/04; KNOWN_ISSUES BA-1/BB-3","all","same as BA-1","fix uncalled negative claim check","BA-1/BB-3/P-02","active duplicate of BA-1 (preserve F-1 id)"),
("F-2","§18.3","high engineering","fast回归缺失+objective常开","fast回归已由§14.198 A0/A1 all140补上；fast objective active → 9 fast system failures","same trajectory affects A1 fast","shared_partial","C","partial","real_run","failure17 A0 3/A1 6; format_retry_analysis; metric_reconciliation","all","A1 fast has 9 formal failures (incl false rejects); B0 deep 0 failures","fix false rejects; keep fast real regression gate","BA-2/P-06/ENG-13","real fast regression now present; boundary residual"),
("F-3","§18.3","medium prompt","Prompt冲突/重复/死常量","V1 partly reduces duplicates but conflicts/dead constants persist","V1 changed text; conflicts remain","shared","C","partial","real_run","prompt_conflicts PCF-01..10; prompt_inventory; legacy_fast_policy","all","A1 uses V1 fast; B0 must use V0 text","fix PCF list; isolate profile; clean dead constants","P-08/P-10/P-18/BA-4","active duplicate of BA-4"),
("F-4","§18.3","medium architecture","coverage/legacy双轨与FinalizationSnapshot缺失","not fixed; coverage dual role + legacy regex parallel","V1 same validation code","shared","C","partial","real_run","validation_pipeline_matrix; runtime_usage_summary LAST CHECK; controller coverage","all","B0 deep heavy coverage checks 97/96; A1 fast preclose","unify ReviewPlan/coverage split after freeze","P-17/BA-5/P-20","active architecture/overlap"),
("F-5","§18.3","medium candidate","PIM候选语义/无可靠性","51724 A0 merged candidates; V1 token adds candidate_status but 12/55 PIM calls merged","V1 tokenizer notes changed; merged candidates persist","shared_partial_v1","C","partial","real_run","evidence_citation_audit E-CIT-15; pim_permission_audit; failure17 F17-10","all","A1/B0; merged risk 12/55 calls","fix PIM own/merged semantics in profile-safe tokenizer","P-09/BA-3/ENG-11/P-23","active duplicate of BA-3"),
("F-6","§18.3","medium legacy/audit","审计反向依赖/legacy halting","audit modules still import private controller helpers; halting v1/v2 inactive","V1 unchanged","shared","D","not_applicable","code_offline","spatial_evidence_audit.py; halting_v2.py; runtime 0 legacy execution","all","no active failure","quarantine/refactor audit helpers later","P-12/P-13/BA-6","legacy/no current runtime impact"),
("F-7","§18.3","observation","旧main记录口径（前缀/旧status）","old B0/A0 history only; new A1/B1/re-run report_check 560 all verbatim","V1 same new behavior","shared_observation","D","not_applicable","real_run","runtime_usage_summary report_check; metric_reconciliation cross discrepancy; old history read-only","all","no current impact if historical records labeled old","document only; do not rewrite history","BA-7/BB-2","historical observation"),
]
for iid, src, cat, summ, v0, v1, shared, st, comp, lvl, ev, arms, combo, act, rel, notes in F:
    add(iid, "CONTROLLER_AUDIT.md "+src, cat, "see source", summ, v0, v1, shared, st, comp, lvl, ev, arms, combo, act, rel, notes)

BA = [
("BA-1","BA.2","high engineering","未测专家负向结果声明漏检", "未修 shared", "same shared active", "shared", "C","open","real_run","failure17 F17-13/17; E-CIT-02/04; STATE audit; B0 51724 pass","all","affects A1/B0 equally","fix validator claim scope; test 51724/B0/B1","F-1/BB-3/P-02","active high"),
("BA-2","BA.2","high engineering","快判未回归且objective常开", "§14.198 A0/A1 140 real run completed; 9 fast formal failures incl false reject and boundary","V1 fast same objective/format issues", "shared_partial", "C","partial","real_run","format_retry_analysis; failure17 A0 3/A1 6; budget_analysis","A0/A1","A1 fast inherits format/boundary/false rejects; B0 deep 0 failures","fix P0/P1 fast false rejects/format; keep regression","F-2/P-06/ENG-13","regression now completed, boundary residual"),
("BA-3","BA.2","medium engineering","PIM候选语义与无可靠性", "merged candidate 12/55 in §14.198; V1 candidate_status not eliminate","V1 tokenizer changed; merged boundary persists", "shared_partial_v1", "C","partial","real_run","evidence_citation_audit E-CIT-15; pim audit; failure17 F17-10","all","B0/V0 and A1/V1 both","fix own/merged token semantics with profile tests","P-09/F-5/ENG-11","active"),
("BA-4","BA.2","medium prompt","提示冲突/重复/死常量/Prompt非单源", "V1 partially changes; still conflicts/dead constants; lengths increased","V1 partial", "shared_partial_v1", "C","partial","real_run","prompt_conflicts; prompt_inventory; migration MIG-16","all","A1 V1 fast conflicts; B0 V0 deep conflicts","fix PCF priority; add profile manifest; clean dead constants","P-08/P-10/P-18/F-3/BD-7/ENG-12","active"),
("BA-5","BA.2","medium architecture","coverage双角色/legacy regex并行/生命周期未收口", "not fixed; objective active plus LAST CHECK parallel; counts high","V1 same validation; notes only", "shared", "C","partial","real_run","validation_pipeline_matrix; runtime_usage_summary; STATE-08","all","B0 deep coverage 97/96; A1 fast preclose/RReal","unify objective vs semantic review; split coverage","P-17/F-4","active"),
("BA-6","BA.2","medium legacy/interface","legacy halting/接口/自主权契约", "legacy halting inactive; no mutation contract explicit; report verbatim verified","V1 same","shared", "D","not_applicable","code_offline","budget_analysis; report_check; migration MIG-09-15","all","no current runtime failure; architecture residual","quarantine old; document contract","P-12/P-13/P-21/BA-6/F-6","legacy/architecture"),
("BA-7","BA.2","medium evaluation","评测与口径限制（小样本/old fields/small）", "§14.198 adds 140 paired data; still dev set, old records mixed; cross12/64/76 solved","V1 same", "shared_observation", "D","not_applicable","real_run","metric_reconciliation; summary.json document; evidence_citation_audit","all","no runtime effect; apply dual口径 consistently","document and use independent holdout later","BB-2/BB-4/BB-8","evaluation boundary"),
("BA-8","BA.3","high model/capability","证据采纳与视觉解释瓶颈", "models still misadopt/reject; §14.198 B1 formal 85 vs B0 94 and ENG-03/04","V1 improved strong recall but over-adoption/tradeoff", "shared_model", "E","open","real_run","summary.json; failure17 raw; KNOWN_ISSUES ENG-03/04; BD-2/3","all","model capability, not controller fix; B0 baseline preferred for deep? note combo doesn't fix","SFT/calibration/new data; no hardcoded labels","P-22/P-23/BB-9/BD-2/3","model limitation"),
("BA-9","BA.3","high expert/data","专家域定位与数据集限制", "domain weaknesses persist (doc/face/natural/resized); cross80 performance low","V1 prompt doesn't fix expert domain","shared_model", "E","open","real_run","§14.198 summary cross80; KNOWN_ISSUES BB-6/7/8","all","expert/data limitation","new experts/datasets/standardization; not freeze controller rule","BB-6/BB-7/BB-8","expert/data limitation"),
("BA-10","BA.3","medium model/prompt","坐标XY/YX与空间语义", "no coordinate convention change; spatial heuristics/text remain","V1 adds spatial note semantics only", "shared_model", "E","open","real_run","KNOWN_ISSUES BB-4/BB-11; evidence audit; loc_hit metrics","all","model/prompt limitation; watch bbox IoU","prompt example/structured adapter/independent eval after freeze","P-24/BB-4","model limitation"),
("BA-11","BA.3","medium model/calibration","合理弃权分类（Unnecessary等）", "abstention reasons present; new fast audit bug misclassifies validation failures; accepted Uncertain B0 7/B1 11","V1 same model/abstention; audit fast gap", "shared_partial", "C","partial","real_run","investigation_state_audit STATE-05/06/07; runtime_usage_summary active_uncertain","all","affects A0/A1 fast audit; B1 failures correctly system failure","fix verdict_validation_failed propagation; keep active vs system separation","PC-06/STATE-06","active audit bug"),
("BA-12","BA.3","long-term model/data","SFT/校准与新hold-out", "not done; 260/2000 not run; 140 dev reused","same; SFT deferred","shared_model","E","open","real_run","metric_reconciliation; KNOWN_ISSUES","all","deferred; no SFT this round","SFT later with new holdout; no mixing 60/80","P-25/BB-8/BD-9","SFT/data limitation"),
]
for t in BA:
    iid, src, cat, summ, v0, v1, shared, st, comp, lvl, ev, arms, combo, act, rel, notes = t
    add(iid, "KNOWN_ISSUES.md §"+src, cat, "see source", summ, v0, v1, shared, st, comp, lvl, ev, arms, combo, act, rel, notes)

BB = [
("BB-1","BB.1","high engineering","虚构预算/工具限制声明（b2ca等）","not fixed; validator still lacks budget/tool-availability claim check; strict 14.198 scan 0 hits but historical real case","V1 shared validation unchanged; same gap","shared","C","open","real_run","evidence_citation_audit E-CIT-11; KNOWN_ISSUES BB-1/ENG-05; failure17 F17-06","all","affects both; hidden under-check","add structured budget/tool availability claims; exclude sufficiency sentences","BA-1/F-1/ENG-05","active under-check"),
("BB-2","BB.1","medium audit/cache","实际调用vs离线缓存语义（7f161）","audit now separates actual calls/offline cache; pim_invocations 55 independent verified; offline_visible False","V1 same; audit/workbench separation implemented in our audit","shared_audit","B","fixed","real_run","pim_permission_audit; metric_reconciliation; evidence_citation_audit GT isolation; independent event count 55 match","all","use actual call flags; offline potential never model visible","keep separation in workbench/report; no runtime change","BB-3/P-23","audit fixed/verified; offline cache diagnostic"),
("BB-3","BB.1","medium engineering","51724 A1未调用PIM却负向称未复现异常","not fixed; B1 51724 failed same_region (over-check) and B0 51724 passed with uncalled negative","V1 same validator; B0/V1 trace evidence","shared","C","open","real_run","failure17 F17-10; E-CIT-02/04; STATE audit; B0/B1 51724","all","same as BA-1/BD-1; B0 B1 asymmetry","fix uncalled negative + same_region scope together","BA-1/BD-1/F-1","active"),
("BB-4","BB.1","medium evaluation","bbox IoU<0.1但mask IoU>=0.1（d721）","single bbox threshold remains project rule; mask not formal loc_hit","V1 same","shared_observation","D","not_applicable","real_run","KNOWN_ISSUES BB-4; metric_reconciliation loc_hit defined bbox IoU>=0.1; §14.198 loc_hit","all","metric definition boundary; no runtime change","document both bbox/mask metrics in reports; keep primary rule","P-24/BA-7/BB-8","evaluation boundary"),
("BB-5","BB.1","medium engineering","候选top-N/排序/合并丢失正确证据（815）","candidate delivery still top-N/merge; PIM merged 12/55; no token ranking redesign","V1 tokenizer reorder fields but not candidate selection","shared_partial_v1","C","open","real_run","E-CIT-15; pim audit; KNOWN_ISSUES BB-5","all","both modes; evidence loss risk","audit candidate top-k/rank merge boundary; preserve full candidate audit; profile-safe","P-09/BA-3/F-5","active evidence boundary"),
("BB-6","BB.1","high expert/data","专家域覆盖/定位能力弱（both miss 20/124等）","not fixed; expert model/data limitation","V1 prompt not change experts","shared_model","E","open","real_run","KNOWN_ISSUES BB-6; §14.198 cross80 low recall; expert outputs","all","expert limitation; not controller fix","new expert/data later","P-25/BA-9","expert/data limitation"),
("BB-7","BB.1","medium expert/threshold","TruFor强阈值/可靠性非单调（rel<0.6 hits等）","not fixed; thresholds intentionally unchanged; offline correlation","V1 shared semantics changes prompt only; threshold functions unchanged","shared_model","E","open","real_run","KNOWN_ISSUES BB-7; prompt conflicts PCF-10; summary loc","all","expert/threshold limitation; no runtime threshold change","research/calibration later; don't hardcode labels","PC-09/BA-9","expert/threshold limitation"),
("BB-8","BB.1","medium data/eval","数据池复用/异质/CORD4无GT","140 dev reused, 4 observation-only excluded; no new holdout","V1 same","shared_model","E","open","real_run","metric_reconciliation denominator_note; KNOWN_ISSUES BB-8","all","data limitation; keep denominator labels","new independent data/holdout later","P-25/BA-12","data limitation"),
("BB-9","BB.3","high model","模型证据采纳/错误拒绝/过采纳","model behavior errors remain; §14.198 ENG-03/04; 17 failures some raw wrong","V1 improves strong recall but introduces over-adoption/real FP","shared_model","E","open","real_run","summary.json; failure17; KNOWN_ISSUES ENG-03/04","all","model limitation","SFT/calibration; no hardcoded label rules","P-22/BA-8/BD-2/3","model limitation"),
("BB-10","BB.3","high model","强候选阈值依赖/机械弃权（65/73）","model behavior remains; 73/136 mention non-strong","V1 shared semantics may reduce but still threshold dependence","shared_model","E","open","real_run","KNOWN_ISSUES BB-10; summary.json; prompt conflicts PCF-10","all","model limitation","calibrate/SFT; clarify non-strong not necessary; no label rule","P-22/PC-09","model limitation"),
("BB-11","BB.3","medium model/citation","标签对但证据/定位错 J=3","model citation/location errors; PIM 0 new hit actual calls vs offline potential","V1 token semantics changed but citation errors persist","shared_model","E","open","real_run","evidence_citation_audit; pim_permission_audit; §14.198 localization","all","model/citation limitation; offline potential not causal","SFT/audit; keep actual vs offline separation","P-23/BB-2","model/citation limitation"),
]
for t in BB:
    iid, src, cat, summ, v0, v1, shared, st, comp, lvl, ev, arms, combo, act, rel, notes = t
    add(iid, "KNOWN_ISSUES.md §"+src, cat, "see source", summ, v0, v1, shared, st, comp, lvl, ev, arms, combo, act, rel, notes)

BD = [
("BD-1","BD.2","high engineering","51724 same_region_citation误判（同区可靠性+否定PIM句）","V0/V1 same validator; B1 failure; B0 similar pass; active","V1 used V1 prompt/token but validator unchanged; false positive","shared","C","open","real_run","failure17 F17-10; evidence_citation_audit E-CIT-01; B0/B1 51724; controller.py:1808-1835,2021-2323","B1 (1), B0 risk","A1 fast? same_region only deep local? fast has no local/same_region checks normally; shared function active deep; B0 deep also risk","fix field-name/negation scope + regression","ENG-01/BB-3/P-09","active high"),
("BD-2","BD.2","high model calibration","强证据仍被自然视觉否决（d079等）","model behavior limitation; V1 improved strong recall but still rejects some","V1 partial prompt semantic change; not engineering fix","shared_model","E","open","real_run","KNOWN_ISSUES BD-2; summary.json; ENG-04","all","model limitation; B0 baseline deep has own visual reject issue too","SFT/calibration; no controller label rules","P-22/BA-8/BB-9","model limitation"),
("BD-3","BD.2","high model calibration","过采纳/真实图误报（9b01/3aac/303/836/51724_auth）","model behavior; V1 new real FP","V1 prompt may increase over-adoption; model issue","shared_model","E","open","real_run","KNOWN_ISSUES BD-3; summary.json; ENG-03","all","model limitation; A1 fast uses V1 prompt but fast no local; deep B0 V0 not V1","calibrate; no hard labels; evaluate in new holdout","P-22/BA-8/BB-9/ENG-03","model limitation"),
("BD-4","BD.2","medium model calibration","真实图弃权/稳健性","model behavior; not fixed","V1 changes abstention calibration","shared_model","E","open","real_run","KNOWN_ISSUES BD-4; summary abstain","all","model limitation","SFT/calibration","P-22/BA-11","model limitation"),
("BD-5","BD.2","medium model calibration","中低可靠真命中利用不足","not fixed; model behavior","V1 more open prompt but recall/F1 still low","shared_model","E","open","real_run","KNOWN_ISSUES BD-5; summary local metrics","all","model limitation","calibrate/SFT; no hardcoded response*reliability","P-22/PC-09","model limitation"),
("BD-6","BD.2","medium routing/model","PIM自主复核收益未证实","PIM calls fast 33→1, deep 9→12; 55 calls; 12/55 merged; offline potential not causal","V1 autonomy text changes calls; no net proven benefit","shared_model", "E","open","real_run","pim_permission_audit; summary PIM","all","model/routing; permission same; don't force PIM","keep autonomy; audit calls; no forced PIM rule","P-23/BA-3/BB-11","model/routing limitation"),
("BD-7","BD.2","medium prompt/legacy","提示单源/旧兼容", "V1 adds shared module but duplicates remain, old constants remain; prompt hashes verified","V1 partial; legacy constants still","shared_partial_v1","C","partial","real_run","prompt_conflicts; prompt_inventory; migration MIG-16","all","A1 uses V1 fast; B0 must use V0 text","single source/profile manifest; clean dead constants later","P-08/P-18/BA-4/F-3","active prompt/maintenance"),
("BD-8","BD.2","medium eval/comparability","小样本/定向/单次greedy/raw-valid/截断", "§14.198 provides 140 paired; still dev subset, B1 failures/truncations; raw/valid both reported; old failures skipped_b1","V1 same; 17 failures correctly raw/formal separated","shared_observation","E","open","real_run","metric_reconciliation; summary.json; failure17","all","evaluation/data limitation; don't call cross12 generalization","keep dual口径; new holdout later","BA-7/BB-8","data/eval limitation"),
("BD-9","BD.2","low/long-term","跨域专家域/SFT/新260-2000", "not executed; deferred","V1 same","shared_model","E","open","real_run","KNOWN_ISSUES BD-9; metric_reconciliation","all","deferred research/data","new holdout/SFT later","P-25/BA-12/BB-6","deferred limitation"),
]
for t in BD:
    iid, src, cat, summ, v0, v1, shared, st, comp, lvl, ev, arms, combo, act, rel, notes = t
    add(iid, "KNOWN_ISSUES.md §"+src, cat, "see source", summ, v0, v1, shared, st, comp, lvl, ev, arms, combo, act, rel, notes)

ENG = [
("ENG-01","ENG","high engineering","51724同区引用校验误判（B1 1失败）","active; same as BD-1","same validator shared","shared","C","open","real_run","failure17 F17-10; E-CIT-01","B1","B0/A1 shared risk; B0 51724 similar sentence passed","fix same_region field/negation; regression","BD-1/BB-3","active"),
("ENG-02","ENG","high model/prompt","总体Fake→局部Tampered反向逻辑（8 arm-sample B0 4+B1 4）","model behavior; no controller rule enforces overall Fake->local Tampered; prompt only local Tampered->overall Fake; truth Fake/Not tampered cases","V1 prompt semantics changes but issue persists","shared_model","E","open","real_run","summary.json; KNOWN_ISSUES BE.2; failure17? none directly (not validation failures)","B0/B1","model logic/calibration; audit prompt ambiguity; not a false-reject validator bug","clarify local/overall conditional rules; calibrate; no hard labels","P-22/BD-2/BB-9","model/prompt calibration"),
("ENG-03","ENG","high model/evidence","中低可靠性局部证据错误采纳或否决（51）","model behavior; 17 failure not directly but many raw wrong; summary","V1 prompt more open; still mixed","shared_model","E","open","real_run","summary.json; KNOWN_ISSUES BE.2","all","model limitation","SFT/calibration; no hard labels","P-22/BA-8/BB-9/BD-5","model limitation"),
("ENG-04","ENG","high model/evidence","强证据自然视觉解释排除（7）","model behavior; persists in B0/B1","V1 partial prompt improvement","shared_model","E","open","real_run","summary.json; KNOWN_ISSUES BE.2","B0/B1","model limitation","SFT/calibration; no hard labels","P-22/BA-8/BB-9/BD-2","model limitation"),
("ENG-05","ENG","medium engineering","工具可用但称预算不足/无法调用（strict scan 0）","validator gap remains despite 0 strict hits in 14.198; BB-1 historical","V1 same gap","shared","C","open","real_run","evidence_citation_audit E-CIT-11; STATE; KNOWN_ISSUES BB-1/ENG-05","all","shared under-check; add structured budget/tool claim","fix claim validation; avoid loose keyword false positives","BB-1/BA-1","active under-check gap (no 14.198 hit yet)"),
("ENG-06","ENG","medium engineering/model","快判格式重试473（A0 278+A1 195 bad attempts）","active; V0/V1 both; bare verdict normal-mode rejection; client retries succeed","V1 195 vs V0 278; still high","shared_active","C","open","real_run","format_retry_analysis.csv; prompt_conflicts PCF-01; budget_analysis","A0/A1","A1 fast directly; B0 deep unaffected (14/12 repetition)","fix normal/final bare-verdict contract/prompt; measure tokens","PCF-01/P-06/BA-2","active high cost/format"),
("ENG-07","ENG","low prompt cost","快判系统提示+19.5% (27754→33167)","active; V1 fast prompt growth","V1 only (A0 old)","new_v1","C","open","real_run","prompt_inventory; PCF-03; format_retry_analysis","A1","A1 fast uses bigger prompt; B0 V0 deep 44569; compression deferred","compress/dedup later with hash+regression; don't change freeze V1/V0 text without tests","P-10/PC-10/BD-7","cost active; no isolated label causality"),
("ENG-08","ENG","medium generation","深判截断增加未在完整集复现（B0 14/B1 12, recovered via client retries）","active generation truncation but all recovered by retries; no formal failure","V1 12 vs V0 14; recovered","shared_model","D","not_applicable","real_run","format_retry_analysis; runtime_usage_summary truncated_calls","B0/B1","no formal failure; model/backend output limitation; monitor","keep retry/audit; don't change budget; investigate if formal failures","PCF-01/BB?","observed no formal impact"),
("ENG-09","ENG","medium model/routing","PIM未在真正疑点调用或不必要调用（49）","model/routing behavior; fast 33→1, deep9→12; offline potential not causal","V1 autonomy prompt changed PIM usage","shared_model","E","open","real_run","pim_permission_audit; summary PIM","all","model/routing; permission same","audit/calibrate; no forced PIM rule","P-23/BD-6/BB-11","model/routing limitation"),
("ENG-10","ENG","low legacy","历史报告前缀/旧口径字段残留（观测）","old main records only; new 560 verbatim; no current runtime effect","V1 same","shared_observation","D","not_applicable","real_run","runtime_usage_summary report_check; F-7/BB-2","all","historical only","document old vs new; no rewrite","F-7/BA-7","historical observation"),
("ENG-11","ENG","medium engineering","PIM token合并候选语义/自有候选边界（21; our count 12/55）","active; merged candidate 12/55 actual §14.198 PIM calls; tokenizer unchanged structurally","V1 tokenizer changes notes but merged persists","shared_partial_v1","C","open","real_run","evidence_citation_audit E-CIT-15; pim_permission_audit; failure17 F17-10","all","both modes; fix profile-safe tokenizer/candidate semantics","explicit own/merged candidates + reliability absence; tests","P-09/BA-3/F-5/BB-5","active"),
("ENG-12","ENG","medium legacy/architecture","旧版遗留路径/重复状态/提示常量待统一审计","still open; legacy inactive, duplicate state validated consistent 560","V1 same","shared_legacy","D","not_applicable","real_run","investigation_state_audit STATE-01..04; prompt legacy constants; migration MIG-09..15","all","no current runtime failure; architecture cleanup after freeze","quarantine legacy, add profile; avoid refactor before freeze","P-11/P-12/P-16/P-17/P-18/BA-6","legacy/duplicate debt"),
("ENG-13","ENG","high engineering","正式有效裁决系统失败17（A0 3/A1 6/B0 0/B1 8）","V0 A0 3; V1 A1 6/B1 8; shared validator root causes; 9 false rejects; all technical cause mapped F1-F9","V1 14 failures vs V0 3; new V1 prompt/tokenizer changes affect failures but validator shared","shared_active","C","open","real_run","failure17_summary/cases; REPORT_14199_1; repair_plan","A0/A1/B0/B1 17","A1 6 failures incl 4 raw correct false reject; B1 8 (1 clear protocol/primary, others mixed)","P0 fix 17 breakdown root causes; replay; acceptance rerun; keep all failure records","F17-01..17/BD-1/BA-1/ENG-01","active top priority"),
]
for _idx, t in enumerate(ENG):
    if len(t) != 16: raise SystemExit(f"ENG idx={_idx} len={len(t)} id={t[0]}")
    iid, src, cat, summ, v0, v1, shared, st, comp, lvl, ev, arms, combo, act, rel, notes = t
    add(iid, "sft_data/trufor_full_regression_14198_20261224/analysis/engineering_issues.csv / KNOWN_ISSUES §BE.2", cat, "see source/ENG table", summ, v0, v1, shared, st, comp, lvl, ev, arms, combo, act, rel, notes)

if __name__ == "__main__":
    fields = ["issue_id","source_doc","original_category","original_severity","original_summary","v0_status","v1_status","shared_or_new_in_14197","current_status_code","completion","verification_level","evidence_refs","affected_arms_14_198","affects_A1_fast_B0_deep","suggested_action","related_ids","notes"]
    A.write_csv(A.AUDIT / "historical_issue_matrix.csv", rows, fields)
    counts = Counter(r["current_status_code"] for r in rows)
    comp = Counter(r["completion"] for r in rows)
    by_prefix = {}
    for pref in ["P-", "PC-", "F-", "BA-", "BB-", "BD-", "ENG-"]:
        sub = [r for r in rows if r["issue_id"].startswith(pref)]
        by_prefix[pref] = {"n": len(sub), "status": dict(Counter(r["current_status_code"] for r in sub)), "completion": dict(Counter(r["completion"] for r in sub))}
    A.write_json(A.AUDIT / "analysis/historical_issue_summary.json", {
        "schema": "historical_issue_matrix/1", "rows": len(rows), "by_status": dict(counts),
        "by_completion": dict(comp), "by_prefix": by_prefix,
        "status_legend": {"A": "fixed + real run verified", "B": "fixed/offline/code verified or behavior fixed with residual design debt", "C": "still exists / partial with current correctness/validity/permission impact", "D": "duplicate/legacy/no current runtime impact", "E": "expert/model/data limitation"}})
    print("historical rows", len(rows), dict(counts), dict(comp))
