#!/usr/bin/env python3
"""§14.194 read-only re-audit of CONTROLLER_AUDIT issue ledger against current branch."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import review_14194_common as C  # noqa: E402

ISSUE_STATUS = [
    {"id": "P-01", "title": "首轮后原图与初始任务丢失；快判首轮收到深判默认任务",
     "status": "已完全修复", "evidence": "§14.187 合并 main（0cc939c1/546b18d2）；mllm/initial_context.py 与 controller conversation 唯一来源；full60 281/281 任务+唯一原图、60/60 首轮一致、0违规。本轮复核 60/60 首轮 prompt/output 与 A0 一致，system prompt deep 44569 chars sha16=8270f418371e3fea。",
     "remaining": "无（A0/A1 60 图轨迹复核通过）；快判真实运行回归仍缺（见 P-12/专项12）。"},
    {"id": "P-02", "title": "已测局部工具被写成未测量未被发现；窄正则且受开关门控",
     "status": "部分修复", "evidence": "state_machine/validation_pipeline.py:478 validate_measurement_state 接入 evaluate_objective_facts，覆盖历史 63067/9e37 等 stale 表述并在 A1Fix60/B1 80 中无漏报；但自然语言负向/未调用专家结果声明仍漏检：51724 authentic A1 原始输出称‘PIM尚未测量…然而PIM未在请求区域复现异常’（实际未调用PIM），context 中无PIM token，objective_facts status=pass。另 _local_closing_gap 窄正则仍并存。",
     "remaining": "负向结果/未测工具‘未返回/未复现/未见异常’类断言未有系统化校验；仍靠枚举正则；建议结构化 claims 或扩展到未测专家否定结果语义。"},
    {"id": "P-03", "title": "客观事实校验与 LAST CHECK/模式混绑",
     "status": "部分修复", "evidence": "evaluate_objective_facts 在 controller.py:5619 常开（v3 accepted 的所有模式，包括 fast，独立于 last_check），聚合 measurement_state/primary_evidence/label/ledger/region；validation_pipeline 分层清晰。仍存：utils/coverage.py coverage_issues 继续混合标签一致性与覆盖/主观策略，且仅在 LAST CHECK/特定 deep 分支呈现；_local_closing_gap 窄规则与 objective 平行；fast 目标校验已运行但 true fast 实测缺。",
     "remaining": "coverage 客观/主观未拆分；legacy local_closing/evidence_check 字段仍并行（P-17）；fast 运行未回归。"},
    {"id": "P-04", "title": "evidence_check 纠正结果无条件覆盖终稿；纠正失败丢原合法裁决",
     "status": "已完全修复", "evidence": "ValidationCandidateManager（validation_pipeline.py:1082）+ controller normal 路径（6899-6990）、forced fallback（7775-7825）、extra final-only（8164-8413）均先校验协议/合法标签/report/objective 再 mark_adopted；失败 only reject，保留原 final_output/labels，verdict_objective_failed/failure_reason 记录；A2_16 024 original historical 仍被 final_status 标 correction_failed/verdict_accepted=false；60/80 新运行 0 correction failure。",
     "remaining": "旧强制/额外路径个别字段仍需完整 FinalizationSnapshot（P-20）；旧 evidence_check 兼容字段保留。"},
    {"id": "P-05", "title": "多套并行派生状态；InvestigationTracker 运行期不使用",
     "status": "部分修复", "evidence": "§14.188 接入 runtime InvestigationTracker；controller._new_session_tracker/_update_tracker_context/_sync_tracker_views；state_note/tool_status/coverage(传入tool_state)/validation_pipeline/synthesis/audit 消费 snapshot/derive_tool_views；60/80 轨迹 investigation_state_runtime 与 offline一致。仍存兼容变量 measured_sources/failed_sources 在 controller.py:4750 直接更新后由 _sync_tracker_views 覆盖（mirror），EvidenceLedger 从 token 再算、candidate_regions/spatial_relations 从 evidence_chain 再建、investigation_audit 自建离线 tracker 并比较；并非单一事实对象（P-16 未完成）。",
     "remaining": "将 measured/failed 兼容视图彻底只读派生；EvidenceLedger/candidate/outcome 统一对象。"},
    {"id": "P-06", "title": "校验门控/预算/去重不对称；同裁决多轮反馈或漏反馈",
     "status": "部分修复", "evidence": "_review_permission_decision（2824）统一 review entries 权限与 budget_context；merge_feedback_parts（validation_pipeline.py:1047）+ _final_validation_feedback 合并 label conflict/LAST CHECK/objective/certainty 到同一反馈；extra final-only 单次；budget boundary 不发无记账 inline correction；60 A1 LAST CHECK checks 111→77、retest 47→30与主动补测同向，反馈合并生效。仍存：client _max_retries=2 内部重试不计 controller model turn/预算；normal label-conflict rewrite-only 与补测权限仍不同；单次 inline correction 固定；legacy fast_real_review 与 deep review 分支不同。",
     "remaining": "按 ReviewPlan 统一重试/预算记账；client retry 与 controller turn 统一审计边界。"},
    {"id": "P-07", "title": "报告静默替换/前缀与硬编码兜底；reasoning 不检查",
     "status": "已完全修复", "evidence": "A1Fix60/B1 80 report 首字符‘工具状态：’均为 0/60、0/80（A0/B0 旧 main 60/60、80/80 仍有前缀）；A1/B1 report_check 全部 verbatim_preserved=True/auto_prefix_applied=False/fallback_generated=False；缺 report 走 report_check.status=missing + failure_reason=missing_report，不生成假叙事；_normalize_measured_tool_status 仅定义在 controller.py:1636、无运行调用（仅旧单测）。synthesis_report._naturalize_text 仍会清理自动前缀/内部token，但仅用于独立 synthesis 输入，不改 final_verdict.report。",
     "remaining": "_normalize_measured_tool_status 死 helper 可删除（代码清理）；旧 B0/A0 历史 trace 未回写（只读）。"},
    {"id": "P-08", "title": "提示词规则相互冲突/缺失",
     "status": "仍然存在", "evidence": "当前分支 mllm/message_builder.py 与 main fbe1c65b 完全一致（git diff空），未继承§14.190；deep prompt 仍含‘相互印证’1、‘相互验证’1、‘共同支持’3、‘交叉验证’1，同时独立 synthesis 仍‘不要写成相互印证’1；coverage MUTUAL_STRONG 与 LAST CHECK coverage/local_closing 仍对单/双专家/直接结案口径并行。系统提示哈希 deep 8270f418371e3fea(44569)/fast 7d4bfa117fab7a84(27754) 与 main一致。",
     "remaining": "提示词单一来源/冲突清理未做；应作为独立后续工程（不得与检测结论混淆）。"},
    {"id": "P-09", "title": "PIM 区域检查/紧凑投递丢失空间语义；legacy same_region_support并存",
     "status": "部分修复", "evidence": "utils/evidence_ledger.py + controller _structured_region_citation_findings/_same_region_citation_findings（§14.178-179/191）增强数值/区域归属校验；但 evidence_tokenizer.py 与 main 完全相同，PIM 证据 token 的 candidate_regions 仍携带合并候选（如 51724 A0 PIM token 内出现 sources=['trufor'] 的 c1/c2，PIM 自身无候选），模型仍需靠 sources 字段分辨，51724 A1 负向PIM表述即反映该边界；legacy same_region_support 字段仍在。",
     "remaining": "按专家过滤/标注 PIM 自有候选，统一空间关系结构；P-09 空间语义投递未完全重构。"},
    {"id": "P-10", "title": "提示词/状态/证据文本严重重复，上下文负担大",
     "status": "仍然存在", "evidence": "message_builder/candidate_policy/evidence_tokenizer 与 main逐字相同；state_note 在§14.188 变得更长（增加状态/权限行），deep local note/政策文本仍完整复述（60 A1 local evidence hint 与 A0 多数相同）；system prompt仍44569 chars。A1Fix60 input 4.18M tokens/60图，较A0降但总量仍大。",
     "remaining": "PromptBuilder 压缩/单一来源未做（P-18）。"},
    {"id": "P-11", "title": "死/遗留提示常量与配置",
     "status": "仍然存在", "evidence": "mllm/message_builder.py:55 TOOL_ACTIONS 仍定义无引用；FORENSIC_SYSTEM_PROMPT 仍为 build_messages 默认参数；state_machine/controller.py:30 import SYSTEM_PROMPT 未使用；config.py:174 旧 SYSTEM_PROMPT 保留；mllm/legacy_fast_policy.py restore_fast_prompt 仍被 message_builder.py:872 调用。_normalize_measured_tool_status 死函数也仍在。",
     "remaining": "清理死常量/默认参数/未用导入，保留 legacy 测试显式隔离。"},
    {"id": "P-12", "title": "旧 halting v1/v2 与 v3 遗留 confidence 字段共存",
     "status": "仍然存在", "evidence": "config.py HALTING_POLICY 默认 v3，但 controller 仍保留 v1/v2 分支、HaltingChecker、confidence fallback；state_machine/halting.py/halting_v2.py 仍在；旧测试依赖。",
     "remaining": "标记 frozen/replay only；v3 移除无消费者 confidence 或映射。"},
    {"id": "P-13", "title": "只读审计模块复制规则并反向 import controller 私有函数",
     "status": "仍然存在", "evidence": "state_machine/spatial_evidence_audit.py:577 延迟 import controller._structured_region_citation_findings/_same_region_citation_findings；validation_pipeline 依赖 controller 传入 ledger/region 函数结果；controller 与 candidate_regions/spatial_relations/abstention/synthesis 仍多处几何/候选/关系重复；新增 final_status/eval_metrics 是共享模块（良好）。",
     "remaining": "抽出公共纯函数 geometry/claim validation；审计只依赖公共 API。"},
    {"id": "P-14", "title": "双 conversation/日志源与 trace 真值歧义",
     "status": "已完全修复", "evidence": "§14.187 统一 controller conversation 为 trace 唯一来源；model_calls context_audit 记录每次实际 prompt hash/任务/原图/附件；A1Fix60/B1 80 context audit 0 violations/0 load failures；60/80 首轮 prompt/output 与对照一致。边界：client 内部临时格式重试仍只在 model_calls.prompt_text/context_audit.temporary_feedback，不回写 conversation（§14.185/187 已登记，可由 model_calls 还原）。",
     "remaining": "设计边界保留，不影响 trace 可重建性。"},
    {"id": "P-15", "title": "大量自然语言正则累积，难维护且互斥困难",
     "status": "仍然存在", "evidence": "§14.191 改进 EvidenceLedger 分句/角色，hotfix2 修复比较阈值括号；但 validation_pipeline.py 仍有 ~10 条 _LOCAL_MISSING_PATTERNS/多条 positive_patterns，自然语言负向 PIM 声明 51724 A1 漏检；_local_closing_gap/_LOCAL_MISSING_GENERIC 与 validation pipeline 两套正则并存；自然结构/水印/强候选解释无法规则化校验。",
     "remaining": "结构化 claims/引用为主，正则仅高精度兜底；建立残留规则清单/owner。"},
    {"id": "P-16", "title": "统一 Investigation State 与 Evidence Ledger 缺失",
     "status": "部分修复", "evidence": "runtime InvestigationTracker 事件/快照/一致性已接入（60/80 0 consistency mismatch；frozen snapshot供synthesis/audit）；但 EvidenceLedger/候选/空间关系/ToolOutcome 仍由 evidence_chain 多路径派生；abstention_reasons 在 investigate_audit 离线重建 evidence_conditions；controller legacy measured_sources/failed_sources 与 tokenizer 并行。",
     "remaining": "单一 InvestigationState 对象统一 raw facts/ledger/candidates/outcomes。"},
    {"id": "P-17", "title": "统一校验架构缺失：客观/主观/策略/纠正层次未分",
     "status": "部分修复", "evidence": "新增 validation_pipeline.py: evaluate_objective_facts/validate_measurement_state/validate_primary_evidence/validate_label_consistency/ValidationCandidateManager/merge_feedback_parts；controller 在 normal/fast/forced/extra 走同一客观层并合并反馈。仍存：coverage_issues 混合标签/覆盖职责；_local_closing_gap 独立 regex 与 objective 重叠；evidence_check/verdict_validation/coverage_check/certainty_check 多套兼容字段并行；objective issues 与 LAST CHECK 仅在 _objective_issues_for_review 做局部去重。",
     "remaining": "ReviewPlan/FeedbackPlanner 单一框架；拆分 coverage；删除 parallel legacy entry（逐步）。"},
    {"id": "P-18", "title": "Prompt 构成非单一来源，mode/配置/legacy 串扰",
     "status": "仍然存在", "evidence": "mllm/message_builder.py 与 main 相同；build_forensic_prompt 仍 replace/拼接；first_look 仅提示块开关；restore_fast_prompt 仍存在；controller._state_note/_deep_local_evidence_note/feedback 多处拼 prompt；§14.187 仅统一 initial_context 初始任务。",
     "remaining": "PromptBuilder 单一来源未实现。"},
    {"id": "P-19", "title": "Tool Executor/Evidence 接口不统一，状态分类不显式",
     "status": "部分修复", "evidence": "tracker 已显式记录 measurement/failure/duplicate/request_not_executed/budget/termination，evidence tokens/candidates 经 controller；但 ToolOutcome enum/统一 executor、EvidenceTokenizer/Rectifier/consistency 多层未重构；工具执行处仍直接写 measured_sources/failed_sources 后 sync tracker。",
     "remaining": "统一 ToolOutcome/executor，tokenizer/rectifier 版本化纯 projection。"},
    {"id": "P-20", "title": "Halting/Closing/Synthesis/Audit 生命周期未统一",
     "status": "部分修复", "evidence": "§14.188 冻结 final_investigation_snapshot before synthesis；§14.189 validation_candidates/final_adopted 显式 adoption；final_status_14191 统一派生状态模型提交/验证/接受/synthesis；synthesis frozen_fields_preserved & evidence_chain_preserved 每单核验（60/80 100%）；independent synthesis skipped_invalid_verdict when validation failed。仍存：完整 FinalizationSnapshot 对象/生命周期类型未抽象；final_status 在 synthesis 之后由 derive_final_status 事后计算；多套 verdict_validation/evidence_check/compatibility 字段仍并存。",
     "remaining": "定义 FinalizationSnapshot 单一写入口与生命周期；审计只读它。"},
    {"id": "P-21", "title": "模型自主权边界与控制器可改写内容没有契约",
     "status": "部分修复", "evidence": "运行期报告前缀/归一化/fallback 已移除（A1/B1 report_check verbatim True）；final_status/derive只读；joint_verdict.finalise_overall_truth 仅复制 verdict→whole_image_generation 兼容字段，不改 verdict/local/report；_attach_joint_fields 只规范化合法字段。仍存：grep 无统一 mutation 分级 contract；_attach_joint_fields 会 update fields/canonicalize；synthesis_report._naturalize_text 仍改写/清理 synthesis 输入文本（已在 P-07 边界说明）；joint_verdict/evidence_rectifier 等旧路径仍在。",
     "remaining": "显式 mutation contract 与 raw/diff/reason 日志；保留必要格式修复但禁止静默自然语言改写。"},
    {"id": "P-22", "title": "模型证据采纳/视觉判断不稳定，不能靠控制器硬规则替代",
     "status": "应交由模型能力或SFT解决", "evidence": "§14.194 新证据：跨域15张自然编辑 A1Fix 0/15（11 Not tampered/4 Uncertain），其中 d079/118750 强候选精确命中GT仍被自然解释否决；60图 5 FP 中 0824/51724 中可靠非强候选被升级、836/081 强候选在自然镜框/水印误采；同样强候选 44747/columbia19 正确采纳。证据投递与候选一致（15/15 delivered_top==independent_top），差异在模型解释/采纳。",
     "remaining": "SFT/提示校准优先；不要在控制器硬写标签规则。"},
    {"id": "P-23", "title": "PIM 价值判断、阴性/独立/同区语义与弃权校准",
     "status": "部分修复", "evidence": "60 A1 PIM 6样本（A0 8），PIM实际调用含全图/同区/无响应；独立缓存显示60中5个编辑漏检样本 cache_true_edit_hit但A1未调用、51724 authentic A0 PIM非确认有助避免FP；80主指标76中15个local错误且未调用样本独立PIM命中GT，另有16个PIM亦不命中GT。但历史独立PIM命中不等于模型会采纳（d079/118750强TruFor+PIM同区仍可能被否决），51724 A1还出现未调用PIM却称‘未在请求区域复现’的负向捏造未被校验。",
     "remaining": "PIM查询/阴性语义、调用价值路由与校准仍需提示/策略/SFT；先修负向声明校验与候选投递。"},
    {"id": "P-24", "title": "MLLM 区域坐标 XY/YX 顺序偏差与空间语义",
     "status": "应交由模型能力或SFT解决", "evidence": "本轮未做新坐标审计/无adapter改造；当前候选/GT核对中大量模型自选区域与候选 bbox 偏差（如 51724/0824 视觉区域泛化、A1 51724 镜片反射区域等），属于视觉定位能力；parser/controller YX链路未改。",
     "remaining": "提示示例/结构化坐标adapter/独立评测；不要在无基线情况下改内部YX约定。"},
    {"id": "P-25", "title": "SFT/校准数据与评测口径的长期能力项",
     "status": "应交由模型能力或SFT解决", "evidence": "本轮只读；60图与80图跨域性能差异、自然域0/15、Document弱、强候选/自然结构误判均指向模型能力；双口径 metrics/final_status 已就绪可作为SFT前后统一评测。",
     "remaining": "工程稳定后新200/260 hold-out与独立验证；不以本轮60/80训练混测。"},
]

AUDIT_QUESTIONS = [
    {"q": "1. 是否仍有多个模块独立维护测量状态？",
     "answer": "部分：runtime InvestigationTracker 是主来源，controller _state_note/_tool_status/coverage(传入tool_state)/validation_pipeline/synthesis 均读 snapshot/derive_tool_views；但 controller 仍保留 measured_sources/failed_sources 兼容变量（4750 直接写入后 sync），EvidenceLedger 从 evidence_chain 重建，candidate_regions/spatial_relations 由链重算，investigation_audit 自建离线 tracker 比对，abstention_reasons 由 offline audit 读 evidence_conditions。尚非单一状态对象（P-05/P-16）。",
     "evidence": ["state_machine/controller.py:3681-3708", "state_machine/controller.py:4750-4751", "state_machine/investigation_state.py:1278-1380", "state_machine/validation_pipeline.py:478-712", "state_machine/investigation_audit.py:1090-1160"]},
    {"q": "2. measured_sources、failed_sources 等兼容变量是否可能与 tracker 冲突？",
     "answer": "运行期存在镜像同步：执行工具时 controller.py:4750 先写 measured_sources/failed_sources，之后各关闭检查前 _sync_tracker_views 从 tracker/evidence_chain 重建覆盖；60/80 traces 最终 snapshot为权威且 0 consistency mismatch。但在两次同步之间若 legacy 代码读取，可能短暂滞后；EvidenceLedger/coverage fallback 仍用旧参数。建议将这些变量改为只读 property/彻底移除（P-05）。",
     "evidence": ["state_machine/controller.py:3681-3708", "state_machine/controller.py:4750-4751", "state_machine/investigation_state.py:973-1045"]},
    {"q": "3. 客观事实验证与 LAST CHECK 是否存在重复职责？",
     "answer": "有残留重复但已部分合并：evaluate_objective_facts 常开聚合 measurement_state/primary/evidence/region/label；LAST CHECK 仍保留 local_closing/coverage_review/closing_gap/candidate_exclusion/closing_consistency，其中 local_closing 的 measured_tool_reported_missing 与 validate_measurement_state 重叠，_objective_issues_for_review 仅在存在 local_closing entry 时去重；coverage 仍同时含客观标签/覆盖与主观充分性（P-03/P-17）。",
     "evidence": ["state_machine/controller.py:1104-1160", "state_machine/controller.py:5555-5660", "state_machine/controller.py:5748-6070", "state_machine/validation_pipeline.py:478-712", "utils/coverage.py:327-470"]},
    {"q": "4. coverage、closing_gap、local_closing、candidate_exclusion 等是否存在重复或矛盾反馈？",
     "answer": "存在残留风险：同裁决 entries 通过 merge_feedback_parts/_final_validation_feedback 合并为一条消息，label conflict 优先；但 coverage_review（local_uncertain_without_trufor/overall_fake_without_fake_dimension等）、closing_gap（未调用仍可用工具）、local_closing（非强候选/未 grounded）、candidate_exclusion（Not tampered高响应候选）语义有交叠；例如 118750 B1 candidate_exclusion 仍允许模型以自然语言拒绝强候选；836/Glide/0824 的 local_closing/candidate_exclusion 与模型自主权/客观层边界不清。实际 60 图未出现同轮重复串行反馈（checks111→77），但互斥/覆盖规则仍靠优先级与去重键维持。",
     "evidence": ["state_machine/controller.py:1056-1210", "state_machine/controller.py:5670-6070", "utils/coverage.py:37-70,173-470", "state_machine/validation_pipeline.py:1047-1078"]},
    {"q": "5. 是否仍有控制器静默修改报告、工具状态或模型标签的逻辑？",
     "answer": "分支运行期已无静默报告改写/前缀/兜底：A1/B1 report_check verbatim=True/auto_prefix=False/fallback=False；finalise_overall_truth 仅写兼容 whole_image_generation；_attach_joint_fields 仅规范化合法字段并记录 joint_verdict_issues；tags/labels 只在模型纠正输出通过校验后替换。残留：_normalize_measured_tool_status 死函数仍在（无调用）；synthesis_report._naturalize_text 会清理前缀/内部token但只作用于独立 synthesis 输入，不改 final report；旧 B0/A0 main 记录仍保留前缀（历史只读，不为新分支行为）。",
     "evidence": ["state_machine/controller.py:1636", "state_machine/controller.py:7354-7355,7743-7744,8261-8262,8491-8492", "state_machine/controller.py:8601,9082-9104", "utils/joint_verdict.py:214-225", "state_machine/synthesis_report.py:259-270"]},
    {"q": "6. 纠正、重试、强制结案及预算边界是否使用统一校验路径？",
     "answer": "v3 下均走 evaluate_objective_facts + ValidationCandidateManager：normal verdict(5619)、evidence correction(6837)、forced/emergency fallback(7720)、extra final-only(8131) 重跑同一客观层并记录合法/协议/report/objective 才 adopt；borderline 只允许一次 extra final-only，无未记账 inline 纠正。差异：normal 可在剩余轮内纠正并消耗 model turn；forced/emergency 不再开工具；fast 无 extra final-only；client 内部重试仍不占 controller turn/预算。",
     "evidence": ["state_machine/controller.py:6610-7055", "state_machine/controller.py:7670-7860", "state_machine/controller.py:7978-8420", "state_machine/validation_pipeline.py:1082-1196"]},
    {"q": "7. client 内部重试与 controller turn 是否仍存在统计和预算差异？",
     "answer": "是，按设计保留：mllm/qwen_client.py _max_retries=2 的内部格式重试只记录在 model_calls[].attempt/model_call_attempts/context_audit.temporary_feedback，不增加 controller model_turn_count、不占 normal_turn_budget；controller context_audit/verdict account 分开记录。A1Fix60 format retries6↔attempts257、B1 80 format retries7/attempts357；预算仍只按 controller turns/expert calls 控制。需在审计/成本报告中同时看 attempts/turns，不能混为预算消耗。",
     "evidence": ["mllm/qwen_client.py:202-320", "state_machine/controller.py:1212-1234", "sft_data/deep_a1_validation_fix_14191_20261224/view60/analysis_view60/full60_summary.json"]},
    {"q": "8. normal、forced、extra final-only、emergency 是否存在不同的标签采纳标准？",
     "answer": "统一客观门槛（v3）：都必须合法标签+协议+非空report+最新snapshot objective pass 才 adopted；但来源/记录不同：normal/extra 是 model_concluded 且可纠正；forced closing/emergency 无合法可选时 final_verdict 标 verdict_status=no_parseable_conclusion/policy_label，controller 不伪造合法模型标签；emergency 空report会被 report_missing_forced 拒绝；fast 不触发 extra final-only。仍保留 `_attach_joint_fields` / `finalise_overall_truth` 兼容整图字段，标签本身不改。",
     "evidence": ["state_machine/controller.py:7670-7860", "state_machine/controller.py:7978-8420", "state_machine/final_status.py:23-180"]},
    {"q": "9. synthesis 是否仍可能使用过期状态、错误候选或未采纳裁决？",
     "answer": "主要风险已收敛：final_investigation_snapshot 在所有 closure（含 extra final-only）后冻结，包含历史/consistency，传入 prepare_independent_synthesis（investigation_state），synthesis 使用 frozen fields/evidence digest且每单校验 frozen_fields_preserved/evidence_chain_preserved（60/80 100%）；未通过验证的裁决被跳过 synthesis（skipped_invalid_verdict）。残余：最终 verdict 在校验失败/forced fallback 时可能仍带原模型标签（只作为 audit/raw），synthesis label guard 依赖 verdict_validation_failed；final_status 在 synthesis 之后才 derive，不是 synthesis 前置条件；candidate/spatial 收集仍从 evidence_chain 重建（P-20/P-16）。",
     "evidence": ["state_machine/controller.py:8650-8835,9801-9945", "state_machine/synthesis_report.py:803-910", "state_machine/controller.py:8866-8885"]},
    {"q": "10. 是否存在无调用路径的旧函数、废弃 regex、硬编码兜底提示和互相冲突的 prompt？",
     "answer": "存在：_normalize_measured_tool_status 无运行调用（controller.py:1636，仅 tests/test_candidate_followups.py）；TOOL_ACTIONS 未引用；controller.py:30 SYSTEM_PROMPT 导入未用；FORENSIC_SYSTEM_PROMPT/config.SYSTEM_PROMPT 默认旧常量仍留；restore_fast_prompt 仍调用；legacy halting v1/v2/HaltingChecker、coverage_check/certainty_check/verdict_validation 兼容字段并存；prompt 仍含‘相互印证’vs‘不要写成相互印证’等冲突（message_builder 与 main逐字相同）；_local_closing_gap/_LOCAL_MISSING_GENERIC 窄 regex 与 validation pipeline 平行；硬编码格式纠正提示（controller._format_correction）为格式层保留。",
     "evidence": ["state_machine/controller.py:30,1636,9721", "mllm/message_builder.py:55,872,876,1051", "mllm/legacy_fast_policy.py:20", "config.py:174", "state_machine/halting.py", "state_machine/halting_v2.py"]},
    {"q": "11. 数值引用、证据归属、区域归属和空间关系是否仍有已知边界问题？",
     "answer": "有：§14.191/hotfix2 修复了顺序候选/括号比较阈值等；但 (a) 51724 A1 ‘PIM未在请求区域复现异常’未被负向声明校验捕获；(b) PIM token candidate_regions 可包含 TruFor 的合并候选（sources显式但易误读，51724 A0 PIM token 仅c1/c2 sources=trufor）；(c) _structured_region_citation_findings/_same_region_citation_findings 仍基于启发式文本与 bbox/关系匹配，强候选被自然语言排除不可验证（118750/d079/081 original）；(d) local_closing 与 validation_pipeline 两套 regex 可能给出不同 issue；(e) synthesis naturalization 清理内部 token 只影响合成输入，不改变审计原文但会隐藏原文差异于合成的中间态。",
     "evidence": ["sft_data/deep_validation_review_14194_20261224/analysis/natural15_analysis.json", "sft_data/deep_validation_review_14194_20261224/analysis/version_hotfix_consistency.json", "state_machine/controller.py:1387-1495,2211-2790", "utils/evidence_ledger.py:2497-2555"]},
    {"q": "12. 快判是否受到当前深判工程重构的意外影响？",
     "answer": "是，存在未回归影响：① `_state_note` 重写为统一 tracker 状态/权限格式，函数对 fast/deep 共用，fast 的模型可见状态提示已变；② evaluate_objective_facts 在 controller.py:5619 对所有 v3 accepted（包括 fast）常开，objective 缺陷会进入证据纠正分支（6837）并消耗 fast model turn/记录 validation failure；历史 fast 仅依赖 fast_real_review/coverage；③ validation_pipeline/candidate manager/final_status 对 fast 记录新增字段；④ fast_real_review 改为固定路径但兼容字段保留。现有单测 test_validation_pipeline_14189.py:752/ test_legacy_fast_policy 覆盖结构，但本轮未发现 fast 真实推理回归记录；合并前应补真实 fast 小跑对照。",
     "evidence": ["state_machine/controller.py:5316-5360", "state_machine/controller.py:5619-5660", "state_machine/controller.py:5847-5905", "state_machine/controller.py:6837", "tests/test_validation_pipeline_14189.py:751-800"]},
]


def main():
    a0, a1 = C.load_60_records(); b0 = C.load_arm80("B0_main"); b1 = C.load_arm80("B1_A1Fix")
    # prompt hashes
    from mllm.message_builder import build_forensic_prompt
    def _sha(mode):
        p = build_forensic_prompt(("probe", "trufor", "pim"), request_mode=mode)
        return {"chars": len(p), "sha16": hashlib.sha256(p.encode()).hexdigest()[:16]}
    prompt_hashes = {m: _sha(m) for m in ("deep", "fast")}
    # report prefix / report_check counts
    prefixes = {}
    for name, recs in (("60_A0", a0), ("60_A1Fix", a1), ("80_B0", b0), ("80_B1", b1)):
        pref = sum(str(r.get("report") or "").startswith("工具状态：") for r in recs.values())
        rc = Counter()
        for r in recs.values():
            tr = C.trace_for(r)
            x = (tr.get("final_verdict") or {}).get("report_check") or {}
            if x:
                rc[(x.get("verbatim_preserved"), x.get("auto_prefix_applied"),
                    x.get("fallback_generated"))] += 1
        prefixes[name] = {"n": len(recs), "report_prefix_n": pref,
                          "report_check_counts": {str(k): v for k, v in rc.items()}}
    # prompt conflicts
    mb = (ROOT / "mllm/message_builder.py").read_text(encoding="utf-8")
    prompt_conflicts = {k: mb.count(k) for k in ("相互印证", "相互验证", "共同支持", "交叉验证", "不要写成相互印证")}
    # private imports / dead symbols
    dead = {}
    for sym in ("_normalize_measured_tool_status", "TOOL_ACTIONS", "SYSTEM_PROMPT"):
        hits = []
        for path in ("state_machine/controller.py", "mllm/message_builder.py", "config.py", "mllm/legacy_fast_policy.py"):
            text = (ROOT / path).read_text(encoding="utf-8")
            for i, line in enumerate(text.splitlines(), 1):
                if sym in line:
                    hits.append(f"{path}:{i}:{line.strip()[:120]}")
        dead[sym] = hits
    # 51724 negative PIM claim evidence
    r517 = a1["autosplice__51724__authentic"]
    tr517 = C.trace_for(r517)
    fv517 = tr517.get("final_verdict") or {}
    pim_claim = {
        "sample_id": "autosplice__51724__authentic", "arm": "A1Fix",
        "pim_called": bool(r517.get("pim_called")),
        "executed_order": r517.get("executed_order"),
        "evidence_chain_sources": [t.get("source") for t in (tr517.get("evidence_chain") or [])],
        "sentence": "PIM 尚未测量，但根据深判提示，PIM 的高响应（≥0.90）可独立支持局部 Tampered，无需 TruFor 确认。然而，PIM 未在请求区域复现异常，仅表示缺少第二位专家的同区支持",
        "objective_status": ((fv517.get("validation_pipeline") or {}).get("objective_facts") or {}).get("status"),
        "evidence_check_status": r517.get("evidence_check_status"),
        "final_status": fv517.get("final_status"),
    }
    out = {
        "schema": "controller_reaudit_14194/1",
        "issue_status": ISSUE_STATUS,
        "audit_questions": AUDIT_QUESTIONS,
        "checks": {
            "prompt_hashes": prompt_hashes,
            "prompt_files_diff_vs_main": "mllm/message_builder.py, state_machine/candidate_policy.py, state_machine/evidence_tokenizer.py: identical to fbe1c65b (git diff empty); no §14.190 prompt changes inherited",
            "report_prefix_and_report_check": prefixes,
            "prompt_conflict_counts": prompt_conflicts,
            "dead_symbol_hits": dead,
            "negative_unmeasured_pim_claim": pim_claim,
            "final_status_counts": {},
        },
    }
    # fix final status counts cleanly
    fs_counts = {}
    for name, recs in (("60_A0", a0), ("60_A1Fix", a1), ("80_B0", b0), ("80_B1", b1)):
        c = Counter()
        for r in recs.values():
            fs = (C.trace_for(r).get("final_verdict") or {}).get("final_status") or {}
            c[(fs.get("validation_status"), fs.get("verdict_accepted"),
               fs.get("synthesis_status"))] += 1
        fs_counts[name] = {str(k): v for k, v in c.items()}
    out["checks"]["final_status_counts"] = fs_counts
    path = C.OUT / "analysis/controller_reaudit.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"n_issues": len(ISSUE_STATUS), "status_counts": dict(Counter(x["status"] for x in ISSUE_STATUS)),
                      "checks": out["checks"]}, ensure_ascii=False, indent=2)[:4000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
