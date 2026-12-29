#!/usr/bin/env python3
"""Shared constants, official FakeVLM parser, parsing-sensitivity and text
diagnostics for §14.202 I group (FakeVLM on frozen benchmark2000)."""
from __future__ import annotations
import collections, fcntl, hashlib, json, os, re, subprocess, sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "dataset/benchmark2000_v1"
EXP = ROOT / "sft_data/benchmark2000_i_fakevlm_14202"
CONFIG = EXP / "config"
MANIFESTS = EXP / "manifests"
BATCHES = EXP / "batches"
LOGS = EXP / "logs"
ANALYSIS = EXP / "analysis"
REVIEW = EXP / "review_i"
OFFICIAL_REPO = EXP / "official_repo"
ENV_SETUP = EXP / "env_setup"
EXTERNAL = Path("/root/autodl-tmp/external_eval/fakevlm")
MODEL_PATH = EXTERNAL / "model"
PROCESSOR_PATH = EXTERNAL / "processor"
ENV_PYTHON = EXTERNAL / "env/bin/python"
AG_EXP = ROOT / "sft_data/benchmark2000_formal_14200"
AG_ANALYSIS = AG_EXP / "analysis"
H_EXP = ROOT / "sft_data/benchmark2000_h_qwen_14201"
H_ANALYSIS = H_EXP / "analysis"
AG_REVIEW = AG_EXP / "review/workbench"

BASE_RUNTIME_COMMIT = "ff2f5370ac2ad5d6578c57b26a3ab24f2b9eb15e"
MAIN_COMMIT = "a6138164"
MODEL_ID = "lingcco/fakeVLM"
MODEL_REVISION = "dce9e88df7d1053e72af197c1bd3c61c94089e96"
PROCESSOR_ID = "llava-hf/llava-1.5-7b-hf"
PROCESSOR_REVISION = "a272c74b2481d8aff3aa6fc2c4bf891fe57334fb"
OFFICIAL_REPO_TREE_SHA = "fdcdcf111ecaff13ded65e32ce34d04cf876bc6f"
FAKECLUE_REVISION = "f191249424986bded7e1d62fa7cab3a0c01d927f"
FAKECLUE_TEST_SHA256 = "d6a698b2cbcd015494070739fe9072733b2e21624804f08dc54f4fea56a5fbd8"

FROZEN_HASHES = {
    "inputs.json": "99a5afcb32a52d4e3dd908217e57e18a5302a6c8488390a8e4ca6be8d291851a",
    "truth.json": "d6dc25241065b216dc1978dd00e78bcb69f9faa812a5d06d4ab5a76f4ec5d770",
    "manifests/candidate_manifest.csv": "f87616e86fc4f7cde6fed3a29cd0d2743d464feab1e69eee95a40b8a77b14132",
}
OFFICIAL_QUESTION = "<image>Does the image looks real/fake?"
OFFICIAL_QUESTION_SHA256 = hashlib.sha256(OFFICIAL_QUESTION.encode("utf-8")).hexdigest()
OFFICIAL_QUESTION_SHA16 = OFFICIAL_QUESTION_SHA256[:16]
UNPARSEABLE = "UNPARSEABLE"
SYSTEM_FAILURE = "SYSTEM_FAILURE"
GROUPS9 = ["A_probe", "B_trufor", "C_pim", "F_fast", "G_auto_deep",
           "D_fixed_dual", "E_fixed_triple", "H_qwen", "I_fakevlm"]
GROUP_LABELS = {
    "A_probe": "A PROBE单专家", "B_trufor": "B TruFor单专家", "C_pim": "C PIM单专家",
    "F_fast": "F 自主快判A3", "G_auto_deep": "G 自主深判B2",
    "D_fixed_dual": "D 固定双专家", "E_fixed_triple": "E 固定三专家",
    "H_qwen": "H 裸Qwen3-VL单轮", "I_fakevlm": "I FakeVLM外部可解释鉴伪",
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
    for d in (EXP, CONFIG, MANIFESTS, BATCHES, LOGS, ANALYSIS, REVIEW):
        d.mkdir(parents=True, exist_ok=True)


def batch_dir(batch: int) -> Path:
    return BATCHES / f"batch{batch:03d}"


def batch_manifest_path(batch: int) -> Path:
    return MANIFESTS / "batches" / f"i_batch{batch:03d}.json"


def git_cmd(*args):
    try:
        return subprocess.check_output(["git", *args], cwd=str(ROOT), text=True,
                                       stderr=subprocess.STDOUT).strip()
    except Exception as exc:  # noqa: BLE001
        return f"error: {exc}"


def load_truth_dict():
    """Offline truth ONLY for offline analysis/progress; never imported by the
    model-request builder/manifest."""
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
        }
    return out


# ---------------- official FakeVLM label parser (random fallback removed) ----------------
def official_response_from_full_decode(full_decode: str) -> str:
    """Exact official eval.py extraction: decode(...).split('?')[-1]."""
    return ("" if full_decode is None else str(full_decode)).split("?")[-1]


def parse_official_label(response: str):
    """Reproduce official FakeVLM eval.py label logic, replacing the official
    random.choice([0,1]) fallback with UNPARSEABLE. Returns Real/Fake/UNPARSEABLE
    plus the rule fired and diagnostic sentence strings. No guessing from
    explanation content beyond the official first/second sentence substring rule."""
    res = {
        "official_label": UNPARSEABLE,
        "official_rule": "unparseable",
        "first_sentence": None,
        "second_sentence": None,
        "first_sentence_has_real": False,
        "first_sentence_has_fake": False,
        "second_sentence_has_real": False,
        "second_sentence_has_fake": False,
        "official_random_fallback_used": False,
    }
    if not isinstance(response, str) or response == "":
        return res
    parts = response.split(".")
    first = parts[0] if len(parts) > 0 else ""
    second = parts[1] if len(parts) > 1 else None
    res["first_sentence"] = first
    res["second_sentence"] = second
    f_low = first.lower()
    s_low = second.lower() if isinstance(second, str) else ""
    res["first_sentence_has_real"] = "real" in f_low
    res["first_sentence_has_fake"] = "fake" in f_low
    res["second_sentence_has_real"] = "real" in s_low
    res["second_sentence_has_fake"] = "fake" in s_low
    if "real" in f_low:
        res["official_label"] = "Real"; res["official_rule"] = "first_sentence_real"
    elif "fake" in f_low:
        res["official_label"] = "Fake"; res["official_rule"] = "first_sentence_fake"
    else:
        if second is not None and "real" in s_low:
            res["official_label"] = "Real"; res["official_rule"] = "second_sentence_real"
        elif second is not None and "fake" in s_low:
            res["official_label"] = "Fake"; res["official_rule"] = "second_sentence_fake"
        else:
            res["official_label"] = UNPARSEABLE; res["official_rule"] = "unparseable_official_no_random_guess"
            # official code calls random.choice([0,1]) here; explicitly NOT used.
    return res


# ---------------- independent whole-word sensitivity parser ----------------
_WORD_RE = re.compile(r"(?<![A-Za-z])(real|fake)(?![A-Za-z])", re.IGNORECASE)


def _word_matches(text: str):
    return [(m.group(1).lower(), m.start(), m.end()) for m in _WORD_RE.finditer(text or "")]


def parse_sensitivity_label(generated_text: str):
    """Independent parsing sensitivity on the generated-text portion ONLY.
    Rules are pre-specified:
      1. First sentence = text before first '.'.
      2. Match whole words real/fake case-insensitively (`(?<![A-Za-z])(real|fake)(?![A-Za-z])`).
      3. If first sentence contains exactly one word type -> that label.
      4. If first sentence contains both -> label of earliest occurrence.
      5. Otherwise search whole generated text; if any matches, return earliest
         occurrence's label; if none -> UNPARSEABLE.
    """
    t = ("" if generated_text is None else str(generated_text)).strip()
    res = {"sens_label": UNPARSEABLE, "sens_rule": "empty", "sens_first_sentence": None,
           "sens_first_sentence_matches": [], "sens_all_matches": []}
    if not t:
        return res
    first = t.split(".")[0]
    res["sens_first_sentence"] = first
    m1 = _word_matches(first)
    mall = _word_matches(t)
    res["sens_first_sentence_matches"] = [w for w, _, _ in m1]
    res["sens_all_matches"] = [w for w, _, _ in mall]
    if m1:
        kinds = {w for w, _, _ in m1}
        if len(kinds) == 1:
            w = m1[0][0]
            res["sens_label"] = "Real" if w == "real" else "Fake"
            res["sens_rule"] = "first_sentence_whole_word_single"
            return res
        w = m1[0][0]
        res["sens_label"] = "Real" if w == "real" else "Fake"
        res["sens_rule"] = "first_sentence_whole_word_earliest"
        return res
    if mall:
        w = mall[0][0]
        res["sens_label"] = "Real" if w == "real" else "Fake"
        res["sens_rule"] = "whole_text_whole_word_earliest"
        return res
    return res


# ---------------- output / explanation / anomaly diagnostics ----------------
_LABEL_PREFIX_RES = [
    re.compile(
        r"^\s*(?:this\s+is|this\s+appears\s+to\s+be|the\s+image\s+is|the\s+picture\s+is|"
        r"the\s+photo\s+is|it\s+is|it's|this\s+image\s+(?:is|looks|appears\s+to\s+be)|"
        r"this\s+picture\s+(?:is|looks|appears\s+to\s+be)|this\s+photo\s+(?:is|looks|appears\s+to\s+be)|"
        r"the\s+image\s+(?:looks|appears\s+to\s+be)|the\s+picture\s+(?:looks|appears\s+to\s+be))"
        r"\s+(?:a\s+|an\s+)?(?:real|fake)(?:\s+image)?\s*[\.\!\:\;]?\s*", re.IGNORECASE),
    re.compile(r"^\s*(?:real|fake)(?:\s+image)?\s*[\.\!\:\;]?\s*", re.IGNORECASE),
]
_SAFE_NONASCII_PUNCT = set("‘’“”–—…•·°×±→←↑↓")


def analyze_text_diagnostics(response: str, generated_text: str | None = None):
    """Text-only diagnostics. Does NOT change the official label."""
    s = "" if response is None else str(response)
    out = {}
    # abnormal characters:
    abn = []
    for ch in s:
        o = ord(ch)
        if o < 32 and ch not in "\n\r\t":
            abn.append({"char": repr(ch), "codepoint": f"U+{o:04X}", "kind": "control"})
        elif o > 127 and ch not in _SAFE_NONASCII_PUNCT:
            abn.append({"char": ch, "codepoint": f"U+{o:04X}", "kind": "non_ascii"})
    out["abnormal_char_flag"] = bool(abn)
    out["abnormal_char_count"] = len(abn)
    out["abnormal_chars"] = abn[:20]
    out["non_ascii_codepoints"] = sorted({f"U+{ord(c):04X}" for c in s if ord(c) > 127})
    # repetition:
    words = re.findall(r"[A-Za-z0-9]+", s.lower())
    counts8 = collections.Counter(tuple(words[i:i + 8]) for i in range(max(0, len(words) - 7)))
    max8 = max(counts8.values()) if counts8 else 0
    max_char_run = 0
    cur = 1
    for i in range(1, len(s)):
        if s[i] == s[i - 1]:
            cur += 1; max_char_run = max(max_char_run, cur)
        else:
            cur = 1
    repeated_phrase = bool(re.search(r"(.{10,80}?)\1{2,}", s))
    rep_flag = bool(max8 >= 3 or max_char_run >= 12 or repeated_phrase)
    out["repetition_flag"] = rep_flag
    out["repetition_max_8gram_count"] = int(max8)
    out["repetition_max_char_run"] = int(max(max_char_run, 1))
    out["repetition_long_phrase_3x"] = repeated_phrase
    # explanation detection after stripping leading label sentence/phrase:
    rem = s.strip()
    prefix_removed = None
    for rx in _LABEL_PREFIX_RES:
        m = rx.match(rem)
        if m:
            prefix_removed = m.group(0); rem = rem[m.end():]; break
    if prefix_removed is None:
        # remove a leading stray non-alphanumeric (e.g. '.'/space)
        rem = rem.lstrip()
    substantive = re.sub(r"[^A-Za-z0-9\u4e00-\u9fff]+", "", rem)
    # ignore known isolated abnormal chars such as Cyrillic hard sign already removed by class
    out["explanation_prefix_removed"] = prefix_removed
    out["explanation_remainder_preview"] = rem[:300]
    out["explanation_substantive_chars"] = len(substantive)
    out["explanation_present"] = bool(len(substantive) >= 3)
    return out


def finalize_i_parse(response_official: str, generated_text: str, *,
                      truncated: bool, inference_failed: bool,
                      inference_error: str | None = None):
    """Combine official parser, sensitivity parser, diagnostics and outcome
    category into a compact parsed dict stored in records/analysis."""
    res = {
        "response_official": response_official,
        "generated_text": generated_text,
        "truncated_max_new_tokens": bool(truncated),
        "inference_failed": bool(inference_failed),
        "inference_error": inference_error,
    }
    if inference_failed:
        res.update({
            "official_label": UNPARSEABLE, "official_rule": "inference_failure",
            "first_sentence": None, "second_sentence": None,
            "first_sentence_has_real": False, "first_sentence_has_fake": False,
            "second_sentence_has_real": False, "second_sentence_has_fake": False,
            "official_random_fallback_used": False,
            "sens_label": UNPARSEABLE, "sens_rule": "inference_failure",
            "sens_first_sentence": None, "sens_first_sentence_matches": [], "sens_all_matches": [],
            "abnormal_char_flag": False, "abnormal_char_count": 0, "abnormal_chars": [],
            "non_ascii_codepoints": [], "repetition_flag": False,
            "repetition_max_8gram_count": 0, "repetition_max_char_run": 0,
            "repetition_long_phrase_3x": False,
            "explanation_prefix_removed": None, "explanation_remainder_preview": "",
            "explanation_substantive_chars": 0, "explanation_present": False,
            "outcome_category": "inference_failure",
            "formal_overall": UNPARSEABLE,
            "formal_accepted": False,
            "formal_status": "INFERENCE_FAILURE",
            "parse_disagreement": False,
        })
        return res
    off = parse_official_label(response_official)
    sens = parse_sensitivity_label(generated_text)
    diag = analyze_text_diagnostics(response_official, generated_text)
    res.update(off); res.update(sens); res.update(diag)
    label = off["official_label"]
    if label == UNPARSEABLE:
        outcome = "unparseable"
    elif diag["explanation_present"]:
        outcome = "normal_classification_and_explanation"
    else:
        outcome = "label_only"
    res["outcome_category"] = outcome
    res["formal_overall"] = label  # Real/Fake/UNPARSEABLE; UNPARSEABLE kept in denominator
    res["formal_accepted"] = label in ("Real", "Fake")
    res["formal_status"] = "accepted" if res["formal_accepted"] else "UNPARSEABLE"
    res["parse_disagreement"] = bool(label != sens["sens_label"])
    return res


# ---------------- progress/read helpers ----------------
def _read_jsonl(path):
    out = []
    p = Path(path)
    if not p.exists():
        return out
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except Exception:
                pass
    return out


def load_completed_records(record_key: str = "records"):
    recs = {}
    batch_status = {}
    for b in range(1, 101):
        d = batch_dir(b)
        done = jload(d / "batch_done.json", None)
        rows = []
        if (d / f"{record_key}.json").exists():
            x = jload(d / f"{record_key}.json", None)
            if isinstance(x, list):
                rows = x
        if not rows:
            rows = _read_jsonl(d / f"{record_key}.jsonl")
        seen = set(); clean = []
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
    fh = (EXP / "progress.lock").open("w")
    try:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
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
            recs = records; bstat = load_completed_records()[1]
        n = len(recs)
        correct = 0
        real_tp = real_fn = fake_tp = fake_fn = unparseable = infer_fail = 0
        label_only = normal_exp = 0
        abn = rep = trunc = 0
        elapsed_sum = 0.0; elapsed_n = 0
        for sid, r in recs.items():
            t = truth.get(sid) or {}
            p = r.get("parsed") or r
            lab = p.get("official_label")
            to = t.get("truth_overall")
            if lab in ("Real", "Fake"):
                if lab == to:
                    correct += 1
                if to == "Real" and lab == "Fake": real_fn += 1
                if to == "Fake" and lab == "Real": fake_fn += 1
                if to == "Real" and lab == "Real": real_tp += 1
                if to == "Fake" and lab == "Fake": fake_tp += 1
            elif p.get("inference_failed"):
                infer_fail += 1
            else:
                unparseable += 1
            oc = p.get("outcome_category")
            if oc == "label_only": label_only += 1
            elif oc == "normal_classification_and_explanation": normal_exp += 1
            abn += int(bool(p.get("abnormal_char_flag")))
            rep += int(bool(p.get("repetition_flag")))
            trunc += int(bool(p.get("truncated_max_new_tokens")))
            if isinstance(r.get("elapsed_s"), (int, float)):
                elapsed_sum += float(r["elapsed_s"]); elapsed_n += 1
        done_batches = sum(1 for b, x in bstat.items() if x["done"])
        walls = [float(x["wall_s"]) for x in bstat.values() if x["done"] and isinstance(x.get("wall_s"), (int, float))]
        mean_wall = (sum(walls) / len(walls)) if walls else None
        eta_h = round(mean_wall * max(0, 100 - done_batches) / 3600.0, 2) if mean_wall is not None else None
        gpu, disk = _gpu_disk()
        snap = {
            "schema": "benchmark2000_i_progress_14202/1",
            "updated_at": ts(), "group": "I_fakevlm", "status": state.get("status", "initialized"),
            "current_batch": state.get("current_batch"),
            "completed_batches": done_batches, "completed_images": n,
            "total_batches": 100, "total_images": 2000,
            "overall_correct": correct,
            "overall_accuracy_formal": round(correct / n, 4) if n else None,
            "real_tp": real_tp, "real_fn_as_fake": real_fn,
            "fake_tp": fake_tp, "fake_fn_as_real": fake_fn,
            "unparseable": unparseable, "inference_failure": infer_fail,
            "normal_classification_and_explanation": normal_exp,
            "label_only": label_only,
            "unparseable_n": unparseable,
            "abnormal_char_n": abn, "repetition_n": rep, "reached_256_limit_n": trunc,
            "mean_image_elapsed_s": round(elapsed_sum / elapsed_n, 3) if elapsed_n else None,
            "batches": bstat,
            "mean_batch_wall_s": round(mean_wall, 3) if mean_wall is not None else None,
            "throughput_img_per_h_from_batch_wall": (round(20 * 3600.0 / mean_wall, 2) if mean_wall else None),
            "eta_remaining_hours": eta_h, "gpu": gpu, "disk": disk,
            "paused_reason": state.get("paused_reason"),
            "last_event": extra or {},
        }
        jwrite(EXP / "progress.json", snap)
        lines = [
            f"benchmark2000 I FakeVLM progress @ {snap['updated_at']}",
            f"status={snap['status']} current_batch={snap['current_batch']} completed_batches={done_batches}/100 completed_images={n}/2000",
            f"overall_correct={correct} accuracy_formal={snap['overall_accuracy_formal']} real_tp/fn={real_tp}/{real_fn} fake_tp/fn={fake_tp}/{fake_fn}",
            f"normal_classification_and_explanation={normal_exp} label_only={label_only} UNPARSEABLE={unparseable} inference_failure={infer_fail}",
            f"abnormal_char={abn} repetition={rep} reached_256_limit={trunc}",
            f"mean_image_elapsed_s={snap['mean_image_elapsed_s']} mean_batch_wall_s={snap['mean_batch_wall_s']} throughput_img_per_h={snap['throughput_img_per_h_from_batch_wall']}",
            f"eta_remaining_hours={eta_h} gpu={gpu} disk={disk} paused_reason={snap['paused_reason']}",
        ]
        (EXP / "progress.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        with (EXP / "progress.jsonl").open("a", encoding="utf-8") as lf:
            lf.write(json.dumps({"ts": ts(), "event": event, "status": snap["status"],
                                 "current_batch": snap["current_batch"], "completed_batches": done_batches,
                                 "completed_images": n, "accuracy": snap["overall_accuracy_formal"],
                                 "unparseable": unparseable, "inference_failure": infer_fail,
                                 "mean_image_elapsed_s": snap["mean_image_elapsed_s"],
                                 "extra": extra or {}}, ensure_ascii=False) + "\n")
        if write_html:
            rows = "".join(
                f"<tr><td>{b:03d}</td><td>{x['records']}/20</td><td>{x['done']}</td><td>{x['wall_s']}</td></tr>"
                for b, x in sorted(bstat.items()))
            html = f"""<!doctype html><meta charset=utf-8><title>I group progress</title>
<style>body{{font-family:system-ui;margin:20px}}table{{border-collapse:collapse}}td,th{{border:1px solid #ccc;padding:4px 8px}}</style>
<h1>§14.202 I FakeVLM进度</h1><p>status={snap['status']} current_batch={snap['current_batch']} completed={n}/2000 batches={done_batches}/100</p>
<p>accuracy={snap['overall_accuracy_formal']} UNPARSEABLE={unparseable} inference_failure={infer_fail} mean_image_s={snap['mean_image_elapsed_s']} throughput={snap['throughput_img_per_h_from_batch_wall']} img/h eta_h={eta_h}</p>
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
