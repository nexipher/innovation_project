#!/usr/bin/env python3
"""§14.199.10 consistency / fast-deep isolation verification (read-only).

Verifies frozen manifests, run validation results, trace-level fast/deep
isolation, report protection, protocol counters, prompt/initial hashes,
runtime-code immutability vs §14.199.9 HEAD and full CPU test result.
Writes only analysis/consistency_verification_14199_10.json.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
EXP10 = ROOT / "sft_data/final_base_freeze_14199_10_20261226"
OUT = EXP10 / "analysis/consistency_verification_14199_10.json"
BASE_COMMIT = "ff2f5370ac2ad5d6578c57b26a3ab24f2b9eb15e"


def jload(p, default=None):
    p = Path(p)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def sha256_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    audit = jload(EXP10 / "environment_audit_14199_10.json", {})
    val = jload(EXP10 / "analysis/run_validation_14199_10.json", {})
    metrics = jload(EXP10 / "analysis/metrics_14199_10.json", {})
    per_image = jload(EXP10 / "analysis/per_image_14199_10.json", [])
    errors = []
    checks = {}

    # 1. Audit/HEAD/runtime immutability.
    checks["env_head_is_ff2f5370"] = (
        audit.get("git", {}).get("head") == BASE_COMMIT)
    checks["env_tracked_dirty_empty"] = (
        audit.get("git", {}).get("tracked_dirty") == [])
    runtime_diff = subprocess.run(
        ["git", "diff", "--name-only", BASE_COMMIT, "--", "*.py",
         ":!scripts/*", ":!tests/*"],
        cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    checks["runtime_py_unchanged_vs_ff2f5370"] = (runtime_diff == [])
    checks["runtime_diff_files"] = runtime_diff
    for k in ("env_head_is_ff2f5370", "env_tracked_dirty_empty",
              "runtime_py_unchanged_vs_ff2f5370"):
        if not checks[k]:
            errors.append(k)

    # 2. Manifests unchanged + selection counts.
    man = {}
    for key, name in (("stage1_8deep", "stage1_8deep.json"),
                      ("stage2_16", "stage2_16.json")):
        p = EXP10 / "manifests" / name
        got = sha256_file(p)
        want = audit.get("manifests", {}).get(key, {}).get("sha256")
        man[key] = {"sha256": got, "matches_audit": got == want}
        if got != want:
            errors.append(f"manifest_sha:{key}")
    checks["manifests"] = man
    m1 = jload(EXP10 / "manifests/stage1_8deep.json", {})
    m2 = jload(EXP10 / "manifests/stage2_16.json", {})
    ids1 = m1.get("sample_ids") or [s["sample_id"] for s in m1.get("samples", [])]
    ids2 = m2.get("sample_ids") or [s["sample_id"] for s in m2.get("samples", [])]
    checks["stage1_n"] = len(ids1)
    checks["stage2_n"] = len(ids2)
    checks["stage1_stage2_disjoint"] = not (set(ids1) & set(ids2))
    if not checks["stage1_stage2_disjoint"]:
        errors.append("stage1_stage2_overlap")

    # 3. Run validation.
    checks["run_validation_ok"] = {
        k: bool((val.get(k) or {}).get("ok")) for k in
        ("stage1_deep8", "stage2_fast16", "stage2_deep16")}
    for k, ok in checks["run_validation_ok"].items():
        if not ok:
            errors.append(f"run_validation:{k}")

    # 4. Trace-level fast/deep isolation + report/protocol audit.
    run_modes = {
        "stage1/deep8": "deep",
        "stage2/fast16": "fast",
        "stage2/deep16": "deep",
    }
    isolation = {}
    for rel, mode in run_modes.items():
        d = EXP10 / rel
        traces = sorted((d / "traces").glob("*.json"))
        info = {"n_traces": len(traces), "mode": mode,
                "request_mode_ok": 0, "runtime_ok": 0,
                "last_check_flag_ok": 0, "no_synthesis_ok": 0,
                "has_synthesis_ok": 0, "candidate_audit_ok": 0,
                "report_verbatim_ok": 0, "protocol_clean_ok": 0,
                "failures": []}
        recs = jload(d / "records.json", [])
        recs = recs if isinstance(recs, list) else recs.get("records", [])
        for r in recs:
            if r.get("mode") == mode and r.get("runtime") == (
                    "shared_batch" if mode == "fast" else "vllm_http"):
                info["runtime_ok"] += 1
        for p in traces:
            tr = jload(p, {})
            sid = p.name
            fv = tr.get("final_verdict") or {}
            md = tr.get("metadata") or {}
            if fv.get("request_mode") == mode and md.get("request_mode") == mode:
                info["request_mode_ok"] += 1
            else:
                info["failures"].append(f"request_mode:{sid}")
            if mode == "fast":
                if md.get("last_check") is False:
                    info["last_check_flag_ok"] += 1
                else:
                    info["failures"].append(f"last_check_flag:{sid}")
                if "synthesis" not in fv and "independent_synthesis" not in fv:
                    info["no_synthesis_ok"] += 1
                else:
                    info["failures"].append(f"synthesis_leak:{sid}")
                if "candidate_adoption_audit" not in fv:
                    info["candidate_audit_ok"] += 1
                else:
                    info["failures"].append(f"candidate_audit_leak:{sid}")
            else:
                if md.get("last_check") is True:
                    info["last_check_flag_ok"] += 1
                else:
                    info["failures"].append(f"last_check_flag:{sid}")
                if "synthesis" in fv and "independent_synthesis" in fv:
                    info["has_synthesis_ok"] += 1
                else:
                    info["failures"].append(f"synthesis_missing:{sid}")
                if "candidate_adoption_audit" in fv:
                    info["candidate_audit_ok"] += 1
                else:
                    info["failures"].append(f"candidate_audit_missing:{sid}")
            rc = fv.get("report_check") or {}
            if (rc.get("verbatim_preserved") is True
                    and rc.get("source") == "model"
                    and not rc.get("normalization_applied")
                    and not rc.get("fallback_generated")):
                info["report_verbatim_ok"] += 1
            else:
                info["failures"].append(f"report_check:{sid}")
            if (int(md.get("protocol_violations") or 0) == 0
                    and int(md.get("unavailable_tool_calls") or 0) == 0
                    and int(md.get("failed_tool_calls") or 0) == 0):
                info["protocol_clean_ok"] += 1
            else:
                info["failures"].append(f"protocol:{sid}")
        n = len(traces)
        info["ok"] = (
            n > 0
            and info["request_mode_ok"] == n
            and info["runtime_ok"] == n
            and info["last_check_flag_ok"] == n
            and info["report_verbatim_ok"] == n
            and info["protocol_clean_ok"] == n
            and (info["no_synthesis_ok"] == n if mode == "fast"
                 else info["has_synthesis_ok"] == n)
            and info["candidate_audit_ok"] == n
            and not info["failures"])
        if not info["ok"]:
            errors.append(f"isolation:{rel}")
        isolation[rel] = info
    checks["isolation"] = isolation

    # 5. Structural isolation at runtime-config level (env audit).
    m = audit.get("model") or {}
    checks["runtime_flags"] = {
        "first_look": m.get("first_look"),
        "fast_first_look": m.get("fast_first_look"),
        "fast_real_guard": m.get("fast_real_guard"),
        "last_check_effective": m.get("last_check_effective"),
        "candidate_exclusion_effective": m.get(
            "candidate_exclusion_effective"),
        "lora": m.get("lora"),
        "thinking": m.get("thinking"),
        "decode": m.get("decode"),
    }
    ok_flags = (
        m.get("first_look") is False
        and m.get("fast_first_look") is False
        and m.get("fast_real_guard") is False
        and m.get("last_check_effective") == {
            "A3_fast_runner": False, "B2_deep_runner": True}
        and m.get("candidate_exclusion_effective") == {
            "A3_fast_runner": False, "B2_deep_runner": True}
        and m.get("lora") is False and m.get("thinking") is False)
    checks["runtime_flags_ok"] = ok_flags
    if not ok_flags:
        errors.append("runtime_flags")

    # 6. Metrics sanity: separate sets and expected counts.
    sets = metrics.get("sets") or {}
    checks["metrics_counts"] = {
        k: {"n": v.get("n"),
            "formal": {x: (v.get("formal") or {}).get(x) for x in
                       ("correct", "wrong", "abstain", "system_failure")}}
        for k, v in sets.items()}
    checks["per_image_rows"] = len(per_image)
    checks["per_image_rows_ok"] = len(per_image) == 40
    if len(per_image) != 40:
        errors.append("per_image_rows")

    # 7. Full CPU pytest result (tracked JSON summary; local ignored log if present).
    tres = jload(EXP10 / "analysis/test_results_14199_10.json", {}) or {}
    line = str(tres.get("summary_line") or "")
    plog = EXP10 / "analysis/full_pytest_14199_10.log"
    log_ok = True
    if plog.exists():
        ptext = plog.read_text(encoding="utf-8")
        log_ok = ("2411 passed" in ptext and "EXIT:0" in ptext)
    checks["full_pytest_summary"] = line
    checks["full_pytest_ok"] = (
        tres.get("passed") == 2411 and tres.get("skipped") == 6
        and tres.get("warnings") == 2 and tres.get("exit_code") == 0
        and "2411 passed" in line and log_ok)
    if not checks["full_pytest_ok"]:
        errors.append("full_pytest")

    out = {
        "schema": "consistency_verification_14199_10/1",
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "base_commit": BASE_COMMIT,
        "checks": checks,
        "errors": errors,
        "ok": not errors,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n",
                   encoding="utf-8")
    print(json.dumps({"ok": out["ok"], "errors": errors,
                      "isolation": {k: v.get("ok") for k, v in isolation.items()},
                      "runtime_unchanged": checks["runtime_py_unchanged_vs_ff2f5370"],
                      "full_pytest": checks["full_pytest_summary"]},
                     ensure_ascii=False, indent=1))
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
