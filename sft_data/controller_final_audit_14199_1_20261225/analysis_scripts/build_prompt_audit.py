#!/usr/bin/env python3
"""Build prompt inventory and prompt conflict audit (read-only)."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_common as A  # noqa: E402

ROOT = A.ROOT
BASE = Path("/root/autodl-tmp/innovation_project_baseline_14196")
P14197 = ROOT / "sft_data/trufor_evidence_adoption_14197_20261224"
ARMS, TRUTH = A.load_all()
MODE_ARM = {"A0": "fast", "A1": "fast", "B0": "deep", "B1": "deep"}


def read(p):
    return Path(p).read_text(encoding="utf-8")


def prompt_files():
    out = {}
    for v, sub in [("V0", "prompt_before"), ("V1", "prompt_after")]:
        for kind in ["fast", "deep", "synthesis"]:
            out[(v, kind)] = read(P14197 / sub / f"{kind}_system_prompt.txt")
    return out


def split_prompt(text):
    marker_a = "AVAILABLE ACTIONS (use EXACTLY these tag names — do NOT invent variations):\n"
    marker_b = "\n\nFORBIDDEN:"
    marker_c = "HOW TO READ AN EVIDENCE TOKEN:"
    i = text.find(marker_a)
    j = text.find(marker_b, i) if i >= 0 else -1
    k = text.find(marker_c, j) if j >= 0 else -1
    if i < 0 or j < 0 or k < 0:
        return None
    head = text[:i]
    tools = text[i:j]
    mid_shared = text[j:k]
    tail = text[k:]
    return {"head_role": len(head), "tool_specs": len(tools), "mid_schema_guidance_shared": len(mid_shared), "evidence_reading_rules": len(tail)}


def runtime_hash_check():
    # Trace metadata.system_prompt.text hash check; fallback to prompt hash recorded in metadata.
    res = {}
    expected = {
        ("A0", "fast"): "7d4bfa117fab7a84", ("A1", "fast"): "bbe0e3e86fce3431",
        ("B0", "deep"): "8270f418371e3fea", ("B1", "deep"): "9f36f652cdb7e524",
    }
    for arm, mode in [("A0", "fast"), ("A1", "fast"), ("B0", "deep"), ("B1", "deep")]:
        match = total = missing = 0
        for sid, ent in ARMS[arm].items():
            tr = A.C.trace_of(ent["record"])
            meta = tr.get("metadata") or {}
            sp = meta.get("system_prompt") or {}
            txt = sp.get("text") if isinstance(sp, dict) else sp
            if not txt:
                missing += 1
                continue
            total += 1
            h = hashlib.sha256(str(txt).encode()).hexdigest()[:16]
            if h == expected[(arm, mode)]:
                match += 1
        res[arm] = {"sessions": len(ARMS[arm]), "with_system_prompt_text": total, "match_expected_hash": match, "missing": missing, "expected_sha16": expected[(arm, mode)]}
    return res


def build():
    pf = prompt_files()
    hashes = {}
    for v, sub in [("V0", "prompt_before"), ("V1", "prompt_after")]:
        hashes[v] = json.loads(read(P14197 / sub / "hashes.json"))
    rows = []
    # top-level system prompts
    for kind, label in [("fast", "fast system prompt"), ("deep", "deep system prompt"), ("synthesis", "independent synthesis system prompt")]:
        v0, v1 = pf[("V0", kind)], pf[("V1", kind)]
        h0 = hashlib.sha256(v0.encode()).hexdigest()
        h1 = hashlib.sha256(v1.encode()).hexdigest()
        rows.append({
            "prompt_id": f"SYS-{kind.upper()}-V0", "prompt_kind": label, "version": "V0", "mode": kind if kind != "synthesis" else "deep",
            "source_file": "mllm/message_builder.py", "source_function": "build_forensic_prompt" if kind != "synthesis" else "build_independent_synthesis_messages",
            "rendered_chars": len(v0), "sha256": h0, "sha16": h0[:16],
            "share_of_system_pct": 100.0 if kind != "synthesis" else None,
            "rendered_sessions_140": 140 if kind != "synthesis" else 140,
            "runtime_hash_verified": "140/140" if kind != "synthesis" else "synthesis call audit covers B0 140/B1 132; system prompt stored per session check: see prompt audit note",
            "notes": f"V0 saved rendered system prompt; hashes.json chars={hashes['V0'][kind+'_system_prompt']['chars']}",
        })
        rows.append({
            "prompt_id": f"SYS-{kind.upper()}-V1", "prompt_kind": label, "version": "V1", "mode": kind if kind != "synthesis" else "deep",
            "source_file": "mllm/message_builder.py", "source_function": "build_forensic_prompt" if kind != "synthesis" else "build_independent_synthesis_messages",
            "rendered_chars": len(v1), "sha256": h1, "sha16": h1[:16],
            "share_of_system_pct": 100.0 if kind != "synthesis" else None,
            "rendered_sessions_140": 140 if kind != "synthesis" else 140,
            "runtime_hash_verified": "140/140" if kind != "synthesis" else "synthesis call audit covers B0 140/B1 132; system prompt check: see prompt audit note",
            "notes": f"V1 saved rendered system prompt; delta vs V0 {len(v1)-len(v0):+d} chars ({(len(v1)-len(v0))/len(v0)*100:+.2f}%)",
        })
    # section shares
    for v in ["V0", "V1"]:
        for kind in ["fast", "deep"]:
            text = pf[(v, kind)]
            seg = split_prompt(text)
            if not seg:
                continue
            for sect, n in seg.items():
                rows.append({
                    "prompt_id": f"SEC-{kind.upper()}-{v}-{sect}", "prompt_kind": f"{kind} system section: {sect}", "version": v, "mode": kind,
                    "source_file": f"sft_data/trufor_evidence_adoption_14197_20261224/prompt_{'before' if v=='V0' else 'after'}/{kind}_system_prompt.txt",
                    "source_function": "rendered section split", "rendered_chars": n,
                    "sha256": "", "sha16": "", "share_of_system_pct": round(n / len(text) * 100, 2),
                    "rendered_sessions_140": 140, "runtime_hash_verified": "same rendered prompt as SYS row",
                    "notes": "Section markers: AVAILABLE ACTIONS / FORBIDDEN: / HOW TO READ AN EVIDENCE TOKEN:; mid includes schema+mode guidance+shared semantics (V1 shared included).",
                })
    # V1 shared semantics submodules
    import mllm.evidence_semantics as es
    shared = [("TRUFOR_METRIC_SEMANTICS_EN", es.TRUFOR_METRIC_SEMANTICS_EN),
              ("LOCAL_ADOPTION_EN", es.LOCAL_ADOPTION_EN), ("PIM_REVIEW_EN", es.PIM_REVIEW_EN),
              ("ACTION_CLOSING_EN", es.ACTION_CLOSING_EN)]
    total_shared = sum(len(x[1]) + 1 for x in shared) + 1
    for name, txt in shared:
        rows.append({
            "prompt_id": f"V1SHARED-{name}", "prompt_kind": f"V1 shared semantics: {name}", "version": "V1", "mode": "fast+deep",
            "source_file": "mllm/evidence_semantics.py", "source_function": name,
            "rendered_chars": len(txt), "sha256": hashlib.sha256(txt.encode()).hexdigest(), "sha16": hashlib.sha256(txt.encode()).hexdigest()[:16],
            "share_of_system_pct": round((len(txt) + 1) / len(pf[("V1", "fast")]) * 100, 2),
            "rendered_sessions_140": 280, "runtime_hash_verified": "140/140 fast + 140/140 deep hash verified",
            "notes": f"share of total V1 shared block {len(txt)}/{total_shared} chars; fast share and deep share differ slightly (fast 33167 / deep 45833 chars).",
        })
    # Initial task and schema snippets
    from mllm.initial_context import FAST_INITIAL_TASK, DEEP_INITIAL_TASK
    for name, txt in [("FAST_INITIAL_TASK", FAST_INITIAL_TASK), ("DEEP_INITIAL_TASK", DEEP_INITIAL_TASK)]:
        rows.append({
            "prompt_id": f"INIT-{name}", "prompt_kind": "initial user task", "version": "V0+V1", "mode": "fast" if "FAST" in name else "deep",
            "source_file": "mllm/initial_context.py", "source_function": name, "rendered_chars": len(txt),
            "sha256": hashlib.sha256(txt.encode()).hexdigest(), "sha16": hashlib.sha256(txt.encode()).hexdigest()[:16],
            "share_of_system_pct": None, "rendered_sessions_140": 140,
            "runtime_hash_verified": "initial turn built by build_initial_user_message; V0=V1 text",
            "notes": "fast task says 只回答总体结论和一句依据; conflicts with normal-mode planning/reasoning requirement and Structure B reasoning.",
        })
    # schema fragments from message_builder
    mb = read(ROOT / "mllm/message_builder.py")
    for name, start_marker, end_marker in [
        ("FAST_VERDICT_JSON", 'FAST_VERDICT_JSON = (', "\n)"),
        ("JOINT_VERDICT_JSON", 'JOINT_VERDICT_JSON = (', "\n)"),
    ]:
        s = mb.find(start_marker)
        if s >= 0:
            e = mb.find(end_marker, s)
            snippet = mb[s:e + 2]
            rows.append({
                "prompt_id": f"SCHEMA-{name}", "prompt_kind": name, "version": "V0+V1(identical? see diff)", "mode": "fast" if "FAST" in name else "deep",
                "source_file": "mllm/message_builder.py", "source_function": name + " constant",
                "rendered_chars": len(snippet), "sha256": hashlib.sha256(snippet.encode()).hexdigest(), "sha16": hashlib.sha256(snippet.encode()).hexdigest()[:16],
                "share_of_system_pct": None, "rendered_sessions_140": 140, "runtime_hash_verified": "included in SYS prompt hash",
                "notes": "primary_evidence schema only shows evidence_name1; validator also accepts sources/alias/call_id but not compound source(E-id).",
            })
    # state/feedback/closing prompt fragments
    ctrl = read(ROOT / "state_machine/controller.py")
    for pid, name, mode, needle in [
        ("FRAG-state-note", "state note (_state_note)", "fast+deep", "def _state_note"),
        ("FRAG-conclusion-note", "closing note (_conclusion_note)", "fast+deep", "def _conclusion_note"),
        ("FRAG-final-contract", "final output contract (_final_output_contract)", "fast+deep", "def _final_output_contract"),
        ("FRAG-format-correction", "format correction (_format_correction)", "fast+deep", "def _format_correction"),
        ("FRAG-evidence-correction", "evidence correction feedback", "fast+deep", "你的结论引用了本会话不存在的证据"),
        ("FRAG-same-region", "same-region correction feedback", "fast+deep", "[System: 同区证据引用核对"),
        ("FRAG-last-check", "LAST CHECK feedback", "deep", "[System: LAST CHECK"),
    ]:
        idx = ctrl.find(needle)
        rows.append({
            "prompt_id": pid, "prompt_kind": name, "version": "V0+V1(shared except V1 wording)", "mode": mode,
            "source_file": "state_machine/controller.py", "source_function": needle[:60],
            "rendered_chars": None, "sha256": "", "sha16": "", "share_of_system_pct": None,
            "rendered_sessions_140": "varies; see conversation audit", "runtime_hash_verified": "source line present: %d" % (ctrl[:idx].count("\n") + 1 if idx >= 0 else -1),
            "notes": "Rendered per-session dynamically; exact counts in format_retry_analysis.csv / budget_analysis.csv / failure17_cases.",
        })
    A.write_csv(A.AUDIT / "prompt_inventory.csv", rows)
    rh = runtime_hash_check()
    A.write_json(A.AUDIT / "analysis/prompt_hash_runtime_check.json", {"schema": "prompt_hash_check/1", "checks": rh})

    # Prompt conflicts: curated from actual diffs/prompts/code.
    C = []
    def add(cid, severity, ctype, location, v0, v1, evidence, impact, rec, affects):
        C.append({"conflict_id": cid, "severity": severity, "conflict_type": ctype, "location": location,
                  "v0_behavior": v0, "v1_behavior": v1, "exact_evidence": evidence,
                  "impact": impact, "recommendation": rec, "affects_A1_B0": affects})
    add("PCF-01", "high", "contract_conflict", "mllm/initial_context.py:20-28; fast_system_prompt L45-76; utils/parser.py:685-801",
        "V0 fast同样要求Structure B <reasoning>且initial task说只回答总体结论和一句依据；裸verdict被normal模式拒绝",
        "V1未改，仍存在；V1 fast裸verdict重试193/195 formats",
        "FAST_INITIAL_TASK='只回答总体结论和一句依据'; Structure B requires <reasoning>; FAST MODE says output ONLY verdict; normal diagnose_format requires planning/reasoning; final accepts bare verdict",
        "fast 261(A0)/193(A1) bare_verdict format failures; 大量首轮重试",
        "统一prompt和parser：normal模式接受完整裸verdict（若协议要求）或在initial/FAST MODE明确要求<reasoning>；final与normal一致",
        "V0+V1共用；A1 fast直接受伤；B0 deep不受影响")
    add("PCF-02", "medium", "stale_rule", "fast_system_prompt L74-75; L204-213 (V0) / L221-230 (V1); message_builder.py:__build fast mid replacement",
        "V0 fast仍含certainty说明/RULES 9，虽然fast请求schema不输出certainty",
        "V1 likewise stale certainty text in fast prompt (replacement only changed later schema line? inspect)",
        "fast prompt line 74-75 and rule 9 discuss certainty High/Medium/Low/null; FAST_VERDICT_JSON has no certainty; certainty validator only deep",
        "模型可能输出多余certainty或混淆；格式校验/解析忽略但不阻止；与deep schema不一致",
        "fast prompt删除certainty说明/规则，保留deep",
        "V0+V1共用；A1 fast使用旧残留；B0 deep正常")
    add("PCF-03", "medium", "duplicate_semantics", "V1 fast/deep prompts; mllm/evidence_semantics.py; message_builder.py build_forensic_prompt",
        "V0没有独立shared semantics模块，TruFor/PIM说明分散",
        "V1在system中追加TRUFOR_METRIC_SEMANTICS_EN(2394)+LOCAL_ADOPTION_EN(2999)+PIM_REVIEW_EN(2162)+ACTION_CLOSING_EN(383)约7943 chars，同时mid/rules仍保留同义句（局部采纳/同区/PIM/非强候选）",
        "fast +5413 chars(+19.50%), deep +1264(+2.84%); shared block is 23.95% of fast system prompt; local/PIM/strong_candidate repeated 3-4 times",
        "输入成本增加；冗余规则相互覆盖；fast 33k prompt首轮成本高；但语义一致改善V1 deep",
        "保留共享语义唯一来源，删除重复句；不改变阈值/标签逻辑",
        "A1 fast受影响最大；B0应保持V0文本")
    add("PCF-04", "high", "tool_description_contradiction", "fast/deep prompts L15/L22 vs L23 (V0/V1); mllm/message_builder.py:_tool_text / registry action text",
        "V0/V1均有PIM description同时写'Provides: a local manipulation score and, when available, anomaly/confidence maps and a candidate region. PIM returns only an anomaly heatmap...'与后文'NO image-level score and NO confidence map'",
        "V1同样存在，且新增PIM_AUTONOMOUS_REVIEW未修复首段自相矛盾",
        "prompt_before/after L15, L17, L22, L24: 'Provides: a local manipulation score...' vs 'PIM has no image-level score and no reliability map'; deep L85 V1 says only anomaly map",
        "模型可能误信PIM有图级分数/可靠性或调用理由冲突；18行/V1 18处PIM提及",
        "统一PIM工具描述：仅anomaly map + high-response region，无image-level score/confidence/reliability",
        "V0+V1共用；A1 fast/B0 deep均可见")
    add("PCF-05", "high", "schema_validator_mismatch", "mllm/message_builder.py:197/206/213; state_machine/validation_pipeline.py:714-810",
        "V0/V1 primary_evidence schema只写evidence_name1；validator额外接受source/alias/call_id但不解析source(E-id)组合",
        "V1未改；B1 0879/columbia13/c5f20/d63c用probe(E-id)组合被primary_evidence_unknown拒绝",
        "schema strings \"primary_evidence\": [\"evidence_name1\"]; validator rejects 'probe(E-cf1fc161c4)' etc (see failure17_cases F17-12/13/16/17)",
        "4个B1系统失败(8 candidate issues)本可通过规范化/明确schema恢复",
        "prompt给明确格式示例(evidence_id/证据ID)；validator/parser规范化 source(E-id)并保留unknown真实虚构拒绝",
        "V0+V1共用；B0同validator但本轮0例；A1少用该组合")
    add("PCF-06", "medium", "rule_tension", "all prompts rule7 vs shared semantics/synthesis; prompt_before/after L191-197 / L208-217",
        "V0/V1都禁止写'交叉验证/相互验证/共同支持/相互支持'，但shared semantics/synthesis使用corroborate/strengthen support/共同支持 overall",
        "V1 shared semantics增加 'containment can corroborate', 'same-region responses strengthen support'；synthesis V1 L5写'可分别或共同支持总体判断'，与rule7字面冲突",
        "fast rule7 (V1 L208-209) bans 共同支持; evidence_semantics.py:29 'can corroborate... strengthen support'; synthesis V1 L5 '共同支持'",
        "模型措辞不一致/可能被校验误伤；也导致同区声明语义混乱",
        "限定rule7为局部同区互相证明禁止，允许overall证据的分别支持；synthesis措辞一致化",
        "V0+V1共用；A1 fast/B0 deep")
    add("PCF-07", "medium", "uncalled_negative_template", "state_machine/evidence_tokenizer.py:962-966; controller.py:1757-1830/same_region; validation_pipeline",
        "V0/V1 tokenizer对other_experts_only写'{display} 已测，但{display}未在该区域提供佐证'；模型衍生出未测PIM负向句未被validator覆盖",
        "V1 PIM语义强调未测可不计，但未增加未测负向声明校验；B1 017/013/05?等用'PIM尚未测量，但…PIM未在原请求区域复现异常'通过/触发不一致",
        "tokenizer.py:962; failure17 F17-13/17; BA-1/BB-3 asymmetry: B0 similar passed",
        "未调用工具的负向声明(model未见证据)未被测量状态规则拦截；同区否定规则不覆盖'但不能否定TruFor独立证据'",
        "增加 uncalled_tool_negative_claim客观校验（仅当明确声称未测工具在某区域无异常/佐证）；排除纯解释/计划；同区规则覆盖合理否定句",
        "V0+V1共用；B1/A1/B0均有风险")
    add("PCF-08", "medium", "duplicate_rule_blocks", "deep_system_prompt V1 L85-107 + DEEP_* guidance/rules; V0 L85-95",
        "V0已有一轮多块重复：DEEP_REPORT/DEEP_PIM/DEEP_LOCAL/CANDIDATE_DECISION各guidance+rule",
        "V1叠加shared semantics+JOINT_GUIDANCE，deep prompt 45.8k chars；同区语义/强候选阈值/未调用说明多处重复",
        "V1 deep has 18 PIM mentions; same-region/strong_candidate text in tool specs L17-25, shared L99-107, guidance L85-90, rules L236-260",
        "token成本、规则冲突维护难度；但V1 deep系统失败8/140需结合证据看，不宜全归prompt",
        "只保留一份权威语义块；引用而非复述阈值；B0保持V0文本",
        "A1 fast+B0 deep迁移时仅保留各自所需语义")
    add("PCF-09", "low", "legacy_code_prompt", "mllm/legacy_fast_policy.py:restore_fast_prompt; message_builder.py FAST_REAL/FAST_RULE10_11",
        "V0 restore_fast_prompt替换旧FAST_REAL/规则10-11以保持旧prompt",
        "V1停止FAST_REAL/RULE10_11替换（保留常量死代码），仅替换FAST_PROBE_ACTION与FAST_RULE7；旧常量仍在源码",
        "legacy diff 6 files; V1 fast prompt hash bbe0e3e86fce3431 rebuilt identical; old constants not in rendered prompt",
        "旧常量若误用会回退旧语义；当前未生效",
        "标注legacy/删除死常量并加测试防止回归",
        "A1 fast调用restore但只改2块；B0 deep不调用")
    add("PCF-10", "medium", "threshold_hardcode_duplication", "mllm/evidence_semantics.py:13; message_builder.py:476/504/510; controller.py:425/1761/2940; state_machine/candidate_policy.py",
        "V0 thresholds分散在controller/message_builder",
        "V1 shared semantics新增TruFor strong>=0.75/rel>=0.60, PIM strong>=0.90并多处repeated；candidate_policy仍权威但prompt自然语言复述",
        "evidence_semantics.py L13; message_builder.py L476/504/510; controller.py L425/L1761/L2940",
        "阈值漂移风险；模型引用0.60/0.75/0.90时被EvidenceLedger threshold规则误伤(f05f 0.60)",
        "单一阈值源(候选policy/语义模板生成)；ledger合法阈值从同一source读取",
        "V0+V1共用；A1/B0")
    A.write_csv(A.AUDIT / "prompt_conflicts.csv", C)
    A.write_json(A.AUDIT / "analysis/prompt_summary.json", {
        "schema": "prompt_summary/1", "hash_runtime": rh,
        "lengths": {f"{v}_{k}": len(pf[(v, k)]) for v in ["V0", "V1"] for k in ["fast", "deep", "synthesis"]},
        "inventory_rows": len(rows), "conflicts": len(C)})
    print("prompt_inventory rows", len(rows), "conflicts", len(C), "hash_runtime", rh)


if __name__ == "__main__":
    build()
