#!/usr/bin/env python3
"""Shared constants, frozen prompt/parser, and progress helpers for §14.201 H group
(bare Qwen3-VL-8B-Instruct single-turn evaluation on frozen benchmark2000)."""
from __future__ import annotations
import collections, fcntl, hashlib, json, os, re, subprocess, sys, time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "dataset/benchmark2000_v1"
EXP = ROOT / "sft_data/benchmark2000_h_qwen_14201"
CONFIG = EXP / "config"
MANIFESTS = EXP / "manifests"
BATCHES = EXP / "batches"
LOGS = EXP / "logs"
ANALYSIS = EXP / "analysis"
SERVICE = EXP / "service"
REVIEW = EXP / "review_h"
AG_EXP = ROOT / "sft_data/benchmark2000_formal_14200"
AG_ANALYSIS = AG_EXP / "analysis"
AG_REVIEW = AG_EXP / "review/workbench"

MODEL_ID = "Qwen/Qwen3-VL-8B-Instruct"
MODEL_REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
MODEL_PATH = "/root/autodl-tmp/models/Qwen3-VL-8B-Instruct/snapshots/0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
VLLM_BIN = "/root/autodl-tmp/vllm_env_14164/bin/vllm"
BASE_RUNTIME_COMMIT = "ff2f5370ac2ad5d6578c57b26a3ab24f2b9eb15e"
MAIN_COMMIT = "a6138164"
FROZEN_HASHES = {
    "inputs.json": "99a5afcb32a52d4e3dd908217e57e18a5302a6c8488390a8e4ca6be8d291851a",
    "truth.json": "d6dc25241065b216dc1978dd00e78bcb69f9faa812a5d06d4ab5a76f4ec5d770",
    "manifests/candidate_manifest.csv": "f87616e86fc4f7cde6fed3a29cd0d2743d464feab1e69eee95a40b8a77b14132",
}
PROMPT_VERSION = "h_bare_qwen3vl_zh_v1_20261229"
H_PROMPT = (
    "请仅依据这张图片，分别判断当前图片的总体真实性和是否存在局部内容篡改。\n\n"
    "总体真实性：\n"
    "Real 表示真实且未经篡改的图片。\n"
    "Fake 包括整图AI生成，或发生局部内容篡改的图片。\n"
    "Uncertain 表示现有信息不足以作出明确判断。\n\n"
    "局部篡改：\n"
    "Tampered 表示底图中的局部内容经过编辑或篡改，底图可以是真实照片，也可以是生成图片。\n"
    "Not tampered 表示未发现局部内容篡改。\n"
    "Uncertain 表示无法明确判断是否存在局部篡改。\n\n"
    "仅整图AI生成并不等于发生局部篡改。\n"
    "如果确认存在局部篡改，总体应判为Fake。\n\n"
    "请结合实际可见内容，简要说明判断依据。\n"
    "如发现可疑区域，请用文字描述其位置与异常表现。\n\n"
    "仅输出一个JSON对象，包含 verdict、local、report 三个字段。\n"
    "verdict 必须为 Real、Fake、Uncertain 之一；local 必须为 Tampered、Not tampered、Uncertain 之一；report 为简短中文分析报告。"
)
PROMPT_SHA256 = hashlib.sha256(H_PROMPT.encode("utf-8")).hexdigest()
PROMPT_SHA16 = PROMPT_SHA256[:16]
LEGAL_VERDICT = ("Real", "Fake", "Uncertain")
LEGAL_LOCAL = ("Tampered", "Not tampered", "Uncertain")
SYSTEM_FAILURE = "SYSTEM_FAILURE"
GROUPS8 = ["A_probe", "B_trufor", "C_pim", "F_fast", "G_auto_deep",
           "D_fixed_dual", "E_fixed_triple", "H_qwen"]
GROUP_LABELS = {
    "A_probe": "A PROBE单专家", "B_trufor": "B TruFor单专家", "C_pim": "C PIM单专家",
    "F_fast": "F 自主快判A3", "G_auto_deep": "G 自主深判B2",
    "D_fixed_dual": "D 固定双专家", "E_fixed_triple": "E 固定三专家",
    "H_qwen": "H 裸Qwen3-VL单轮",
}


def ts() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def jload(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def jwrite(path, obj):
    p = Path(path); p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    tmp.replace(p)


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for ch in iter(lambda: fh.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


def sha256_text(text) -> str:
    return hashlib.sha256(str(text).encode("utf-8")).hexdigest()


def ensure_dirs():
    for d in (EXP, CONFIG, MANIFESTS, BATCHES, LOGS, ANALYSIS, SERVICE, REVIEW):
        d.mkdir(parents=True, exist_ok=True)


def batch_dir(batch: int) -> Path:
    return BATCHES / f"batch{batch:03d}"


def batch_manifest_path(batch: int) -> Path:
    return MANIFESTS / "batches" / f"h_batch{batch:03d}.json"


def git_cmd(*args):
    try:
        return subprocess.check_output(["git", *args], cwd=str(ROOT), text=True,
                                       stderr=subprocess.STDOUT).strip()
    except Exception as exc:  # noqa: BLE001
        return f"error: {exc}"


def load_truth_dict():
    """Offline truth ONLY for progress/analysis; never imported by model request builder."""
    rows = jload(DATA / "truth.json", [])
    out = {}
    for t in rows:
        sid = t["sample_id"]
        out[sid] = {
            "sample_id": sid, "role": t.get("role"), "batch": t.get("batch"), "order": t.get("order"),
            "image": t.get("image"), "mask_rel": t.get("mask_rel"),
            "truth_overall": t.get("label"), "truth_local": t.get("local"),
            "truth_group": t.get("truth_group"), "module": t.get("module"),
            "dataset": t.get("dataset"), "subsource": t.get("subsource"),
            "content_class": t.get("content_class"), "content_label": t.get("content_label"),
            "edit_method": t.get("edit_method"), "edit_detail": t.get("edit_detail"),
            "generator": t.get("generator"), "era_bin": t.get("era_bin"), "era_year": t.get("era_year"),
            "mask_kind": t.get("mask_kind"), "mask_area_ratio": t.get("mask_area_ratio"),
            "mask_subsets": t.get("mask_subsets") or [],
            "localization_scope": t.get("localization_scope"),
            "localization_primary_metric_eligible": bool(t.get("localization_primary_metric_eligible")),
            "imd2020_localization_ambiguous": bool(t.get("imd2020_localization_ambiguous")),
            "history_unseen_dataset": bool(t.get("history_unseen_dataset")),
            "final_image_sha256": t.get("final_image_sha256"),
            "bbox_iou_applicable": t.get("bbox_iou_applicable"),
            "mask_iou_applicable": t.get("mask_iou_applicable"),
        }
    return out


# ---------------- frozen parser (versioned with prompt/protocol) ----------------
def strip_code_fence(raw: str):
    """Strip outer whitespace and at most ONE outer Markdown code fence."""
    t = "" if raw is None else str(raw)
    t = t.strip()
    fence_stripped = False
    if t.startswith("```") and t.endswith("```"):
        lines = t.splitlines()
        if len(lines) >= 2 and lines[0].strip().startswith("```") and lines[-1].strip() == "```":
            t = "\n".join(lines[1:-1]).strip()
            fence_stripped = True
    return t, fence_stripped


def parse_h_output(raw_output, *, truncated: bool = False, inference_failed: bool = False,
                   inference_error: str | None = None):
    """Frozen H parser/validation rules (see config/protocol_h.json).
    Does not guess labels from report, does not alter raw labels, does not retry."""
    res = {
        "raw_output": raw_output,
        "raw_output_chars": len(raw_output) if isinstance(raw_output, str) else None,
        "fence_stripped": False,
        "json_parse_ok": False,
        "json_object_ok": False,
        "missing_fields": [],
        "invalid_fields": [],
        "extra_fields": [],
        "field_parseable": {"verdict": False, "local": False, "report": False},
        "raw_verdict_value": None, "raw_local_value": None, "raw_report_value": None,
        "raw_overall": None, "raw_local": None,
        "verdict_valid": False, "local_valid": False, "report_valid": False,
        "label_conflict": False, "conflict_rule": None, "conflict_details": None,
        "truncated": bool(truncated),
        "inference_failed": bool(inference_failed),
        "inference_error": inference_error,
        "parse_status": None,
        "failure_type": None,
        "formal_accepted": False,
        "formal_status": None,
        "formal_overall": None, "formal_local": None,
        "report": None,
        "abstain_overall": False, "abstain_local": False,
    }
    if inference_failed:
        res["parse_status"] = "inference_failure"
        res["failure_type"] = "inference_failure"
        res["formal_status"] = SYSTEM_FAILURE
        return res
    if not isinstance(raw_output, str) or not raw_output.strip():
        res["parse_status"] = "empty_output"
        res["failure_type"] = "format_failure"
        res["formal_status"] = SYSTEM_FAILURE
        return res
    t, fence = strip_code_fence(raw_output)
    res["fence_stripped"] = fence
    if not t:
        res["parse_status"] = "empty_after_fence"
        res["failure_type"] = "format_failure"
        res["formal_status"] = SYSTEM_FAILURE
        return res
    try:
        obj = json.loads(t)
    except Exception as exc:  # noqa: BLE001
        res["parse_status"] = "json_parse_error"
        res["parse_error"] = str(exc)[:500]
        res["failure_type"] = "format_failure"
        res["formal_status"] = SYSTEM_FAILURE
        return res
    res["json_parse_ok"] = True
    if not isinstance(obj, dict):
        res["parse_status"] = "json_not_object"
        res["failure_type"] = "format_failure"
        res["formal_status"] = SYSTEM_FAILURE
        return res
    res["json_object_ok"] = True
    required = ("verdict", "local", "report")
    res["missing_fields"] = [k for k in required if k not in obj]
    res["extra_fields"] = sorted(k for k in obj.keys() if k not in required)
    rv = obj.get("verdict")
    rl = obj.get("local")
    rr = obj.get("report")
    res["raw_verdict_value"] = rv if isinstance(rv, (str, int, float, bool, type(None))) else json.dumps(rv, ensure_ascii=False)[:500]
    res["raw_local_value"] = rl if isinstance(rl, (str, int, float, bool, type(None))) else json.dumps(rl, ensure_ascii=False)[:500]
    res["raw_report_value"] = rr if isinstance(rr, str) else (json.dumps(rr, ensure_ascii=False)[:2000] if rr is not None else None)
    invalid = []
    if "verdict" in obj:
        if isinstance(rv, str) and rv in LEGAL_VERDICT:
            res["verdict_valid"] = True
        else:
            invalid.append("verdict")
    if "local" in obj:
        if isinstance(rl, str) and rl in LEGAL_LOCAL:
            res["local_valid"] = True
        else:
            invalid.append("local")
    if "report" in obj:
        if isinstance(rr, str) and rr.strip():
            res["report_valid"] = True
        else:
            invalid.append("report")
    res["invalid_fields"] = invalid
    res["field_parseable"] = {"verdict": res["verdict_valid"], "local": res["local_valid"],
                              "report": res["report_valid"]}
    if res["verdict_valid"]:
        res["raw_overall"] = rv
    if res["local_valid"]:
        res["raw_local"] = rl
    if res["report_valid"]:
        res["report"] = rr
    # pre-declared label conflict rule: confirmed local tampering requires overall Fake
    if res["verdict_valid"] and res["local_valid"] and rl == "Tampered" and rv != "Fake":
        res["label_conflict"] = True
        res["conflict_rule"] = "local=Tampered requires overall=Fake (prompt rule)"
        res["conflict_details"] = {"verdict": rv, "local": rl}
    # determine failure precedence: truncated > format > field > conflict
    if truncated:
        res["failure_type"] = "truncated"
        res["parse_status"] = "truncated"
    elif (not res["json_parse_ok"]) or (not res["json_object_ok"]):
        res["failure_type"] = res.get("failure_type") or "format_failure"
        res["parse_status"] = res.get("parse_status") or "format_failure"
    elif res["missing_fields"] or res["invalid_fields"]:
        res["failure_type"] = "field_failure"
        res["parse_status"] = "missing_or_invalid_field"
    elif res["label_conflict"]:
        res["failure_type"] = "label_conflict"
        res["parse_status"] = "label_conflict"
    else:
        res["failure_type"] = None
        res["parse_status"] = "ok"
    if res["failure_type"] is None:
        res["formal_accepted"] = True
        res["formal_status"] = "accepted"
        res["formal_overall"] = rv
        res["formal_local"] = rl
        res["abstain_overall"] = (rv == "Uncertain")
        res["abstain_local"] = (rl == "Uncertain")
    else:
        res["formal_accepted"] = False
        res["formal_status"] = SYSTEM_FAILURE
    return res


# ---------------- progress helpers ----------------
def _lock_file():
    EXP.mkdir(parents=True, exist_ok=True)
    fh = open(EXP / "progress.lock", "a+", encoding="utf-8")
    fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
    return fh


def _read_jsonl(path):
    out = []
    if Path(path).exists():
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    out.append(json.loads(line))
                except Exception:
                    pass
    return out


def load_completed_records():
    recs = {}
    batch_status = {}
    for b in range(1, 101):
        d = batch_dir(b)
        done = jload(d / "batch_done.json", None)
        rows = []
        if (d / "records.json").exists():
            x = jload(d / "records.json", None)
            if isinstance(x, list):
                rows = x
        if not rows:
            rows = _read_jsonl(d / "records.jsonl")
        seen = set()
        clean = []
        for r in rows:
            if isinstance(r, dict) and r.get("sample_id") and r["sample_id"] not in seen:
                seen.add(r["sample_id"]); clean.append(r)
        for r in clean:
            recs[r["sample_id"]] = r
        batch_status[b] = {
            "records": len(clean),
            "done": bool(done and done.get("done") and int(done.get("n_records", 0)) == 20),
            "wall_s": (jload(d / "run_meta.json", {}) or {}).get("batch_wall_s"),
            "completed_at": (done or {}).get("finished_at"),
        }
    return recs, batch_status


def compute_stats(records=None, truth=None):
    if records is None:
        records, batch_status = load_completed_records()
    else:
        batch_status = None
    truth = truth or load_truth_dict()
    n = len(records)
    st = {
        "n_records": n,
        "overall": collections.Counter(),
        "local": collections.Counter(),
        "failure_types": collections.Counter(),
        "parse_status": collections.Counter(),
        "parseable": collections.Counter(),
        "overall_correct": 0, "local_correct": 0, "both_correct": 0,
        "elapsed_sum": 0.0, "elapsed_n": 0,
        "input_tokens_sum": 0, "output_tokens_sum": 0,
        "conflicts": 0, "accepted": 0, "sf": 0,
        "abstain_overall": 0, "abstain_local": 0,
    }
    for sid, r in records.items():
        t = truth.get(sid) or {}
        p = r.get("parsed") or r
        fo = p.get("formal_overall"); fl = p.get("formal_local")
        ro = p.get("raw_overall"); rl = p.get("raw_local")
        st["overall"][str(fo)] += 1
        st["local"][str(fl)] += 1
        st["failure_types"][str(p.get("failure_type"))] += 1
        st["parse_status"][str(p.get("parse_status"))] += 1
        fp = p.get("field_parseable") or {}
        for k in ("verdict", "local", "report"):
            if fp.get(k):
                st["parseable"][k] += 1
        if p.get("formal_accepted"):
            st["accepted"] += 1
        else:
            st["sf"] += 1
        if p.get("label_conflict"):
            st["conflicts"] += 1
        if fo == "Uncertain":
            st["abstain_overall"] += 1
        if fl == "Uncertain":
            st["abstain_local"] += 1
        if t:
            oc = (fo == t.get("truth_overall")) if fo in ("Real", "Fake") else False
            lc = (fl == t.get("truth_local")) if fl in ("Tampered", "Not tampered") else False
            st["overall_correct"] += int(oc)
            st["local_correct"] += int(lc)
            st["both_correct"] += int(oc and lc)
        req = r.get("request") or {}
        if isinstance(req.get("elapsed_s"), (int, float)):
            st["elapsed_sum"] += float(req["elapsed_s"]); st["elapsed_n"] += 1
        st["input_tokens_sum"] += int((req.get("usage") or {}).get("prompt_tokens") or r.get("input_tokens") or 0)
        st["output_tokens_sum"] += int((req.get("usage") or {}).get("completion_tokens") or r.get("generated_tokens") or 0)
    return st, batch_status


def _gpu_disk():
    gpu = {}
    try:
        out = subprocess.check_output(["nvidia-smi", "--query-gpu=memory.used,memory.total,utilization.gpu",
                                       "--format=csv,noheader,nounits"], text=True, timeout=10).strip().splitlines()[0]
        parts = [x.strip() for x in out.split(",")]
        gpu = {"mem_used_mb": float(parts[0]), "mem_total_mb": float(parts[1]), "util_gpu": float(parts[2])}
    except Exception as exc:  # noqa: BLE001
        gpu = {"error": str(exc)}
    try:
        stt = os.statvfs("/root/autodl-tmp")
        disk = {"free_gb": round(stt.f_bavail * stt.f_frsize / (1024 ** 3), 2),
                "total_gb": round(stt.f_blocks * stt.f_frsize / (1024 ** 3), 2)}
    except Exception as exc:  # noqa: BLE001
        disk = {"error": str(exc)}
    return gpu, disk


def update_progress(current_batch=None, status=None, event="batch", extra=None,
                    records=None, write_html=True):
    fh = _lock_file()
    try:
        state = jload(EXP / "state.json", {}) or {}
        if status is not None:
            state["status"] = status
        if current_batch is not None:
            state["current_batch"] = current_batch
        if state.get("status") == "running":
            state["paused_reason"] = None
        state["updated_at"] = ts()
        truth = load_truth_dict()
        if records is None:
            recs, bstat = load_completed_records()
        else:
            recs = records
            bstat = load_completed_batch_status()
        st, _ = compute_stats(recs, truth)
        done_batches = sum(1 for b, x in bstat.items() if x["done"])
        walls = [float(x["wall_s"]) for x in bstat.values() if x["done"] and isinstance(x.get("wall_s"), (int, float))]
        mean_wall = (sum(walls) / len(walls)) if walls else None
        eta_h = None
        if mean_wall is not None:
            eta_h = round(mean_wall * max(0, 100 - done_batches) / 3600.0, 2)
        n = st["n_records"]
        gpu, disk = _gpu_disk()
        # accuracy / local f1 on records having truth
        acc = round(st["overall_correct"] / n, 4) if n else None
        tp = sum(1 for sid, r in recs.items() if (r.get("parsed") or {}).get("formal_local") == "Tampered" and (truth.get(sid) or {}).get("truth_local") == "Tampered")
        fp = sum(1 for sid, r in recs.items() if (r.get("parsed") or {}).get("formal_local") == "Tampered" and (truth.get(sid) or {}).get("truth_local") == "Not tampered")
        fn = sum(1 for sid, r in recs.items() if (r.get("parsed") or {}).get("formal_local") in ("Not tampered", "Uncertain") and (truth.get(sid) or {}).get("truth_local") == "Tampered")
        prec = tp / (tp + fp) if (tp + fp) else None
        rec = tp / (tp + fn) if (tp + fn) else None
        lf1 = (2 * prec * rec / (prec + rec)) if prec is not None and rec is not None and (prec + rec) else None
        snap = {
            "schema": "benchmark2000_h_progress_14201/1",
            "updated_at": ts(),
            "group": "H_qwen", "status": state.get("status", "initialized"),
            "current_batch": state.get("current_batch"),
            "completed_batches": done_batches, "completed_images": n,
            "total_batches": 100, "total_images": 2000,
            "overall_correct": st["overall_correct"], "overall_accuracy_formal": acc,
            "local_tp": tp, "local_fp": fp, "local_fn": fn, "local_f1_formal": round(lf1, 4) if lf1 is not None else None,
            "abstain_overall": st["abstain_overall"], "abstain_local": st["abstain_local"],
            "system_failure": st["sf"], "accepted": st["accepted"], "label_conflict": st["conflicts"],
            "failure_types": dict(st["failure_types"]), "parse_status": dict(st["parse_status"]),
            "field_parseable": dict(st["parseable"]),
            "mean_image_elapsed_s": round(st["elapsed_sum"] / st["elapsed_n"], 3) if st["elapsed_n"] else None,
            "input_tokens_sum": st["input_tokens_sum"], "output_tokens_sum": st["output_tokens_sum"],
            "batches": bstat,
            "mean_batch_wall_s": round(mean_wall, 3) if mean_wall is not None else None,
            "throughput_img_per_h_from_batch_wall": (round(20 * 3600.0 / mean_wall, 2) if mean_wall else None),
            "eta_remaining_hours": eta_h,
            "gpu": gpu, "disk": disk,
            "paused_reason": state.get("paused_reason"),
            "last_event": extra or {},
        }
        C = jwrite
        C(EXP / "progress.json", snap)
        lines = [
            f"benchmark2000 H bare Qwen3-VL progress @ {snap['updated_at']}",
            f"status={snap['status']} current_batch={snap['current_batch']} completed_batches={done_batches}/100 completed_images={n}/2000",
            f"overall_correct={st['overall_correct']} accuracy_formal={acc} local_tp/fp/fn={tp}/{fp}/{fn} local_f1={lf1}",
            f"abstain_overall={st['abstain_overall']} abstain_local={st['abstain_local']} system_failure={st['sf']} accepted={st['accepted']} label_conflict={st['conflicts']}",
            f"failure_types={dict(st['failure_types'])} parse_status={dict(st['parse_status'])} field_parseable={dict(st['parseable'])}",
            f"mean_image_elapsed_s={snap['mean_image_elapsed_s']} mean_batch_wall_s={snap['mean_batch_wall_s']} throughput_img_per_h={snap['throughput_img_per_h_from_batch_wall']} tokens_in/out={st['input_tokens_sum']}/{st['output_tokens_sum']}",
            f"eta_remaining_hours={eta_h} gpu={gpu} disk={disk} paused_reason={snap['paused_reason']}",
        ]
        (EXP / "progress.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        with (EXP / "progress.jsonl").open("a", encoding="utf-8") as lf:
            lf.write(json.dumps({"ts": ts(), "event": event, "status": snap["status"],
                                 "current_batch": snap["current_batch"], "completed_batches": done_batches,
                                 "completed_images": n, "accuracy": acc, "local_f1": round(lf1, 4) if lf1 else None,
                                 "abstain_overall": st["abstain_overall"], "system_failure": st["sf"],
                                 "mean_image_elapsed_s": snap["mean_image_elapsed_s"],
                                 "extra": extra or {}}, ensure_ascii=False) + "\n")
        if write_html:
            rows = "".join(
                f"<tr><td>{b:03d}</td><td>{x['records']}/20</td><td>{x['done']}</td><td>{x['wall_s']}</td></tr>"
                for b, x in sorted(bstat.items()))
            html = f"""<!doctype html><meta charset=utf-8><title>H group progress</title>
<style>body{{font-family:system-ui;margin:20px}}table{{border-collapse:collapse}}td,th{{border:1px solid #ccc;padding:4px 8px}}</style>
<h1>§14.201 H 裸Qwen3-VL单轮进度</h1><p>status={snap['status']} current_batch={snap['current_batch']} completed={n}/2000 batches={done_batches}/100</p>
<p>accuracy={acc} local_f1={lf1} abstain={st['abstain_overall']} SF={st['sf']} mean_image_s={snap['mean_image_elapsed_s']} throughput={snap['throughput_img_per_h_from_batch_wall']} img/h eta_h={eta_h}</p>
<table><tr><th>batch</th><th>records</th><th>done</th><th>wall_s</th></tr>{rows}</table>"""
            (EXP / "progress.html").write_text(html, encoding="utf-8")
        state["last_snapshot"] = {"ts": ts(), "completed_batches": done_batches, "completed_images": n}
        jwrite(EXP / "state.json", state)
        return snap
    finally:
        try:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
        finally:
            fh.close()


def load_completed_batch_status():
    out = {}
    for b in range(1, 101):
        d = batch_dir(b)
        done = jload(d / "batch_done.json", None)
        rows = []
        if (d / "records.json").exists():
            x = jload(d / "records.json", None)
            if isinstance(x, list):
                rows = x
        if not rows:
            rows = _read_jsonl(d / "records.jsonl")
        n = len({r.get("sample_id") for r in rows if isinstance(r, dict) and r.get("sample_id")})
        out[b] = {"records": n, "done": bool(done and done.get("done") and int(done.get("n_records", 0)) == 20),
                  "wall_s": (jload(d / "run_meta.json", {}) or {}).get("batch_wall_s"),
                  "completed_at": (done or {}).get("finished_at")}
    return out
