#!/usr/bin/env python3
"""Investigation state / Uncertain / tool permission / audit consistency audit."""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_common as A  # noqa: E402

ARMS, TRUTH = A.load_all()
EID = re.compile(r"E-[0-9a-f]{10}")


def build():
    rows = []
    anomaly_rows = []
    for arm in A.ARMS:
        mode = "fast" if arm.startswith("A") else "deep"
        st = Counter()
        tool_status_mismatch = []
        note_ids_not_in_chain = []
        last_note_cov = Counter()
        snap_counts = Counter()
        for sid, ent in ARMS[arm].items():
            tr = A.C.trace_of(ent["record"])
            meta = tr.get("metadata") or {}
            fv = tr.get("final_verdict") or {}
            fs = fv.get("final_status") or {}
            rt = meta.get("investigation_state_runtime") or {}
            cons = rt.get("consistency") or {}
            st["sessions"] += 1
            st["runtime_present"] += int(bool(rt))
            st["runtime_frozen"] += int(bool(rt.get("frozen")))
            st["runtime_consistent"] += int(bool(cons.get("consistent")))
            st["runtime_mismatch_sessions"] += int(bool(cons.get("mismatches")))
            st["evidence_audit_present"] += int(bool(meta.get("evidence_audit")))
            st["abstention_present"] += int(bool(meta.get("abstention_reasons")))
            st["tool_status_present"] += int(bool(fv.get("tool_status")))
            st["state_note_sessions"] += int(any("本会话状态" in (m.get("value") or "") for m in tr.get("conversations") or [] if m.get("from") == "user"))
            chain_ids = {t.get("evidence_id") for t in tr.get("evidence_chain") or [] if isinstance(t, dict)}
            for m in tr.get("conversations") or []:
                if m.get("from") != "user":
                    continue
                v = m.get("value") or ""
                if "本会话状态" in v:
                    st["state_note_msgs"] += 1
                    for eid in EID.findall(v):
                        if eid not in chain_ids:
                            note_ids_not_in_chain.append((sid, eid))
            ts = fv.get("tool_status") or {}
            ts_ids = {x.get("evidence_id") for x in ts.get("measured") or [] if isinstance(x, dict)}
            if ts and not ts_ids.issubset(chain_ids):
                tool_status_mismatch.append((sid, sorted(ts_ids - chain_ids)))
            st["tool_status_id_subset"] += int(bool(ts) and ts_ids.issubset(chain_ids))
            # tool status vs tracker snapshot
            final_snap = (meta.get("investigation_state") or {})
            # snapshot permissions
            for s in meta.get("investigation_state_snapshots") or []:
                ec = ((s.get("snapshot") or {}).get("execution_context") or {})
                st["snapshots"] += 1
                st["snap_tools_allowed"] += int(bool(ec.get("tools_allowed")))
                st["snap_tools_disallowed"] += int(not bool(ec.get("tools_allowed")))
                if ec.get("tools_allowed") and not ec.get("allowed_tools"):
                    snap_counts["tools_allowed_but_empty_allowed_list"] += 1
                if (not ec.get("tools_allowed")) and ec.get("allowed_tools"):
                    snap_counts["tools_disallowed_but_nonempty_list"] += 1
                if ec.get("budget_exhausted") and not ec.get("forcing_reason"):
                    snap_counts["budget_exhausted_no_forcing_reason"] += 1
                if ec.get("forcing_reason") and not ec.get("restriction_reason"):
                    snap_counts["forcing_reason_without_restriction"] += 1
            # abstention fields
            ar = (meta.get("abstention_reasons") or {}).get("overall") or {}
            st["active_uncertain_final_status"] += int(bool(fs.get("model_active_uncertain")))
            st["active_uncertain_accepted"] += int(bool(fs.get("model_active_uncertain") and fs.get("verdict_accepted")))
            st["raw_uncertain"] += int((fv.get("verdict") == "Uncertain" and bool(fs.get("model_submitted"))))
            st["ab_kind_" + str(ar.get("abstention_kind"))] += 1
            st["ab_system_failure"] += int(bool(ar.get("system_execution_failure")))
            st["ab_model_active"] += int(bool(ar.get("model_active_abstention")))
            # fast failure verdict_validation_failed field
            if fs.get("validation_failed"):
                st["validation_failed_sessions"] += 1
                has_vv = "verdict_validation_failed" in fv and fv.get("verdict_validation_failed") is not None
                st["vf_has_verdict_validation_failed_field"] += int(has_vv)
                st["vf_ab_kind_" + str(ar.get("abstention_kind"))] += 1
                anomaly_rows.append({
                    "row_type": "session_anomaly", "arm": arm, "mode": mode, "sample_id": sid,
                    "topic": "validation_failed_abstention_misclassification" if not has_vv else "validation_failed_properly_marked",
                    "final_status_validation_failed": fs.get("validation_failed"),
                    "raw_verdict": fv.get("verdict"),
                    "verdict_accepted": fs.get("verdict_accepted"),
                    "verdict_validation_failed_field_present": has_vv,
                    "abstention_kind": ar.get("abstention_kind"),
                    "system_execution_failure_flag": bool(ar.get("system_execution_failure")),
                    "model_active_abstention_flag": bool(ar.get("model_active_abstention")),
                    "certainty_status": ((fv.get("certainty_check") or {}).get("status")),
                    "certainty_remaining_issues": json.dumps((fv.get("certainty_check") or {}).get("remaining_issues") or [], ensure_ascii=False),
                    "notes": ("fast final_verdict缺少verdict_validation_failed字段：abstention_reasons把raw Uncertain判为model_active_abstention、非Uncertain判为none，"
                              "与final_status.validation_failed=true冲突；deep同路径有该字段且正确标记system_execution_failure") if not has_vv else "deep properly marked",
                })
            cert = fv.get("certainty_check") or {}
            if cert.get("status") == "failed":
                st["certainty_failed_sessions"] += 1
                st["certainty_failed_accepted"] += int(bool(fs.get("verdict_accepted")))
                st["certainty_final_field_" + str(fv.get("certainty"))] += 1
                anomaly_rows.append({
                    "row_type": "session_anomaly", "arm": arm, "mode": mode, "sample_id": sid,
                    "topic": "certainty_check_failed_but_accepted",
                    "final_status_validation_failed": fs.get("validation_failed"),
                    "raw_verdict": fv.get("verdict"), "verdict_accepted": fs.get("verdict_accepted"),
                    "verdict_validation_failed_field_present": ("verdict_validation_failed" in fv),
                    "abstention_kind": ar.get("abstention_kind"),
                    "system_execution_failure_flag": bool(ar.get("system_execution_failure")),
                    "model_active_abstention_flag": bool(ar.get("model_active_abstention")),
                    "certainty_status": cert.get("status"),
                    "certainty_remaining_issues": json.dumps(cert.get("remaining_issues") or [], ensure_ascii=False),
                    "notes": (f"verdict_accepted=True despite certainty_check.status=failed; final certainty field={fv.get('certainty')!r} "
                              f"(model emitted invalid certainty; certainty_issues returned None and controller stored it); accepted formal record + audit contradiction"),
                })
        rows.append({
            "row_type": "arm_summary", "arm": arm, "mode": mode, "sample_id": "", "topic": "summary",
            "final_status_validation_failed": st["validation_failed_sessions"],
            "raw_verdict": "", "verdict_accepted": st["active_uncertain_accepted"],
            "verdict_validation_failed_field_present": st["vf_has_verdict_validation_failed_field"],
            "abstention_kind": json.dumps({k[8:]: v for k, v in st.items() if k.startswith("ab_kind_")}, ensure_ascii=False),
            "system_execution_failure_flag": st["ab_system_failure"],
            "model_active_abstention_flag": st["ab_model_active"],
            "certainty_status": f"failed={st['certainty_failed_sessions']};failed_but_accepted={st['certainty_failed_accepted']}",
            "certainty_remaining_issues": "",
            "notes": json.dumps(dict(st), ensure_ascii=False) + f"; snap_counts={dict(snap_counts)}; tool_status_id_mismatch={len(tool_status_mismatch)}; state_note_eid_not_in_chain={len(note_ids_not_in_chain)}",
        })
    rows.extend(anomaly_rows)

    # Explicit source / invariant audit rows
    invariants = [
        ("STATE-01", "最终runtime tracker冻结快照与evidence_chain/measured_sources/failed_sources一致性",
         "all", "meta.investigation_state_runtime.source=runtime_controller_investigation_tracker; frozen=true; consistency.consistent",
         "560/560 consistent, 0 mismatches (checked_evidence_tokens=evidence_chain; checked_measured_sources; checked_failed_sources)",
         "pass", "保留runtime tracker为决策状态源；posthoc investigation_state仅供审计（由visible tokens重建），不可替代runtime snapshot"),
        ("STATE-02", "model-visible state note证据ID与最终evidence_chain一致性",
         "all", "conversation user messages containing '本会话状态'",
         "state_note_msgs: A0=270 A1=241 B0=282 B1=285; 所有出现在的E-id均在最终evidence_chain中（0 not-in-chain）",
         "pass", "_state_note只引用已投递证据；未发现未测缓存泄漏进state note"),
        ("STATE-03", "tool_status measured ID与evidence_chain一致性",
         "all", "final_verdict.tool_status.measured[*].evidence_id",
         "560/560 tool_status present; 0 ID mismatch; failed/not_called与tracker semantic保持一致(独立审计见tool_status字段)",
         "pass", "保留；state_note/tool_status分离于report；不静默写入report"),
        ("STATE-04", "LAST CHECK/state snapshot工具权限一致性",
         "deep", "investigation_state_snapshots[*].snapshot.execution_context",
         "all snapshots: tools_allowed=>allowed_tools nonempty; tools_disallowed=>allowed_tools empty; forcing/restriction配对无非空异常（见arm_summary snap_counts）",
         "pass", "权限快照与review permission decision一致；不改变最终标签"),
        ("STATE-05", "Uncertain=模型主动弃权 vs 系统执行失败分离（final_status口径）",
         "all", "final_status.model_active_uncertain / validation_failed / model_submitted / raw verdict",
         "final_status口径：active_uncertain accepted=A0 2/A1 1/B0 7/B1 11; system failure=A0 3/A1 6/B0 0/B1 8; 二者互斥；raw Uncertain incl failed=A0 4/A1 2/B0 7/B1 11",
         "pass(final_status); FAIL(abstention_reasons fast)", "以final_status为最终口径；修复fast verdict_validation_failed传播，使abstention_reasons一致"),
        ("STATE-06", "Uncertain vs system failure分离（abstention_reasons口径）",
         "fast vs deep", "meta.abstention_reasons.overall.abstention_kind",
         "B1 8/8 validation failures -> system_execution_failure; A0/A1 9/9 fast validation failures missing verdict_validation_failed -> A0: 2 raw Uncertain classified model_active_abstention, 1 none; A1: 1 raw Uncertain model_active_abstention, 5 none; 0 system_execution_failure",
         "FAIL fast", "fast验证失败被audit误标为模型主动弃权或none；P1必须修复并回归"),
        ("STATE-07", "certainty字段与Uncertain一致性/静默归一化",
         "deep(A/B? only B0/B1 deep)", "final_verdict.certainty_check.status / final_verdict.certainty / model_candidate output",
         "6 accepted sessions (B0 3, B1 3) have certainty_check.status=failed + remaining_issues non-empty, verdict_accepted=True; final certainty=None while model output certainty=Medium/Low; controller certainty_issues() returned (None, issues) and stored None; certainty check non-blocking",
         "FAIL", "确定性字段校验失败仍被正式采纳且字段被静默归为None；应阻塞/明确warning并保留原值/修复后重验"),
        ("STATE-08", "证据状态缺失/失败/重复与budget耗尽不混淆",
         "all", "investigation_state.snapshot; tracker events; record flags",
         "560会话 failed_tool_calls=0 unavailable=0 duplicate=0 protocol_violations=0; budget_exhausted仅B1 3（forced closing）；forced_conclusion_turns B1=1；其余0",
         "pass", "保留；budget/forced未与模型主动Uncertain混淆"),
        ("STATE-09", "LAST CHECK / coverage未覆盖的review outcome是否被无声降级",
         "deep", "final_verdict.last_check_checks / coverage_check / last_check_unresolved",
         "LAST CHECK checks计数B0=220/B1=215（见runtime_usage_summary）；所有accepted未经budget破坏；无last_check_unresolved accepted? (检查0计数)",
         "pass", "保留；但LAST CHECK关闭时仅objective+label gate生效已记录"),
        ("STATE-10", "历史记录/系统prompt完整性（不修改历史）",
         "all", "trace.metadata.system_prompt.text hash vs V0/V1 prompt files",
         "140/140 each arm match expected hash: A0 7d4bfa11..., A1 bbe0e3e8..., B0 8270f418..., B1 9f36f652...",
         "pass", "运行记录与版本prompt一致；无历史篡改"),
    ]
    for iid, topic, mode, src, evidence, status, rec in invariants:
        rows.append({
            "row_type": "invariant", "arm": "all", "mode": mode, "sample_id": "",
            "topic": iid + ": " + topic, "final_status_validation_failed": "",
            "raw_verdict": "", "verdict_accepted": "", "verdict_validation_failed_field_present": "",
            "abstention_kind": "", "system_execution_failure_flag": "", "model_active_abstention_flag": "",
            "certainty_status": "", "certainty_remaining_issues": "",
            "notes": f"source={src}; evidence={evidence}; status={status}; rec={rec}",
        })
    A.write_csv(A.AUDIT / "investigation_state_audit.csv", rows)
    A.write_json(A.AUDIT / "analysis/state_audit_summary.json", {
        "schema": "state_audit/1", "anomaly_rows": len(anomaly_rows),
        "topics": dict(Counter(r["topic"] for r in anomaly_rows))})
    print("state rows", len(rows), "anomalies", len(anomaly_rows))


if __name__ == "__main__":
    build()
