#!/usr/bin/env python3
"""§14.199.7 Stage 1: validate shared 260-image PROBE/TruFor/PIM cache."""
from __future__ import annotations

import collections
import hashlib
import json
import os
import sys
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

FIX = Path("/root/autodl-tmp/innovation_project_ctrl_obj_fix_14199_2a")
EXP = FIX / "sft_data/eval260_version_selection_14199_7"
sys.path.insert(0, str(FIX))


def jload(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def jwrite(p, obj):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n",
                 encoding="utf-8")


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_jsonl(p):
    rows = []
    for line in Path(p).read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def main() -> int:
    cfg = jload(EXP / "stage0/configs/experiment_config.json")
    payload = jload(EXP / "manifests/samples_260_anonymous.json")
    samples = payload["samples"]
    sid_to_path = {s["sample_id"]: Path(s["path"]) for s in samples}
    offline = jload(EXP / "manifests/offline_truth_14199_7.json")["truth"]
    cache_dir = EXP / "expert_cache"
    os.environ.setdefault("TRUFOR_HOME", "/root/autodl-tmp/third_party/TruFor")
    os.environ.setdefault("NO_ALBUMENTATIONS_UPDATE", "1")
    os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
    os.environ.setdefault("PROBE_WEIGHTS",
                          "/root/autodl-tmp/third_party/probe/DINOv2_best_model_step_34999.pth")
    os.environ.setdefault("PIM_WEIGHTS",
                          "/root/autodl-tmp/third_party/pim/weights/ckpt.pth")
    os.environ.setdefault("PIM_HOME", "/root/autodl-tmp/third_party/pim/repo")
    os.environ.setdefault(
        "PIM_VENV_SITE",
        "/root/autodl-tmp/third_party/pim/venv/lib/python3.12/site-packages")
    os.environ["TRUFOR_RESULTS"] = str(cache_dir / "trufor_raw")
    os.environ["PIM_RESULTS"] = str(cache_dir / "pim_raw")
    from experts.trufor import TruForExpert, RECIPE_VERSION as TRUFOR_RECIPE
    from experts.pim import PIMExpert, RECIPE_VERSION as PIM_RECIPE
    from state_machine.candidate_policy import candidate_strength_assessment

    trufor = TruForExpert(device="cpu")
    pim = PIMExpert(device="cpu")
    trufor_prov = trufor.provenance().__dict__ if hasattr(
        trufor.provenance(), "__dict__") else dict(trufor.provenance())
    pim_prov = pim.provenance()
    probe_cache = jload(EXP / "expert_measurements/probe_cache.json")

    groups = {}
    errors = []
    image_sha_map = {}
    decoded_sha_map = {}
    for sid, p in sid_to_path.items():
        image_sha_map[sid] = sha256_file(p)
        img = cv2.imread(str(p), cv2.IMREAD_COLOR)
        if img is None:
            errors.append(f"image_unreadable:{sid}")
            decoded_sha_map[sid] = ""
        else:
            decoded_sha_map[sid] = hashlib.sha256(
                np.ascontiguousarray(img).tobytes()).hexdigest()
    # Verify standardized image sha equals truth sha.
    if any(image_sha_map[sid] != str(offline[sid].get("sha256")) for sid in sid_to_path):
        errors.append("image_sha_mismatch_vs_truth")

    # ---- PROBE ----
    pa_dir = EXP / "expert_measurements/A_probe"
    pa_recs = load_jsonl(pa_dir / "records.jsonl") if (pa_dir / "records.jsonl").exists() else []
    pa_by = {str(r["sample_id"]): r for r in pa_recs}
    pa_meta = jload(pa_dir / "run_meta.json") if (pa_dir / "run_meta.json").exists() else {}
    probe_ok = 0
    probe_weights = set()
    for sid in sid_to_path:
        rec = pa_by.get(sid)
        entry = probe_cache.get(sid)
        if not rec or not isinstance(entry, dict):
            errors.append(f"probe_missing:{sid}")
            continue
        md = entry.get("metadata") or {}
        raw = entry.get("raw_metric")
        rec_score = ((rec.get("probe") or {}).get("raw_score"))
        weights = md.get("weights_sha256")
        probe_weights.add(weights)
        ok = (isinstance(raw, (int, float))
              and rec_score is not None
              and abs(float(raw) - float(rec_score)) < 1e-12
              and bool(weights)
              and decoded_sha_map[sid] == rec.get("image_sha256"))
        if ok:
            probe_ok += 1
        else:
            errors.append(f"probe_invalid:{sid}")
    groups["probe"] = {
        "dir": str(pa_dir), "records": len(pa_by), "cache_entries": len(probe_cache),
        "valid_260": probe_ok == len(sid_to_path),
        "weights_sha256_unique": sorted(x for x in probe_weights if x),
        "preprocess_metadata_example": (probe_cache.get(samples[0]["sample_id"]) or {}).get("metadata"),
        "run_meta": {"elapsed_s": pa_meta.get("elapsed_s"),
                     "gpu_summary": pa_meta.get("gpu_summary"),
                     "timings": pa_meta.get("timings"),
                     "n_failed": pa_meta.get("n_failed")},
    }

    # ---- TruFor ----
    pb_dir = EXP / "expert_measurements/B_trufor"
    pb_recs = load_jsonl(pb_dir / "records.jsonl") if (pb_dir / "records.jsonl").exists() else []
    pb_by = {str(r["sample_id"]): r for r in pb_recs}
    pb_meta = jload(pb_dir / "run_meta.json") if (pb_dir / "run_meta.json").exists() else {}
    traw = cache_dir / "trufor_raw"
    tf_ok = 0
    tf_strong = 0
    for sid in sid_to_path:
        rec = pb_by.get(sid)
        if not rec:
            errors.append(f"trufor_missing:{sid}")
            continue
        img = cv2.imread(str(sid_to_path[sid]), cv2.IMREAD_COLOR)
        if img is None:
            errors.append(f"trufor_image_unreadable:{sid}")
            continue
        key = trufor.cache_key(img)
        rec_tf = rec.get("trufor") or {}
        cpath = traw / key / "result.npz"
        mpath = traw / key / "meta.json"
        try:
            arr = np.load(cpath, allow_pickle=True)
            arr_keys = sorted(arr.files)
            arr.close()
        except Exception as exc:  # noqa: BLE001
            arr_keys = []
            errors.append(f"trufor_load:{sid}:{type(exc).__name__}")
        meta = jload(mpath) if mpath.exists() else {}
        ok = (rec.get("image_sha256") == decoded_sha_map[sid]
              and rec_tf.get("cache_key") == key
              and cpath.exists() and mpath.exists()
              and bool(meta)
              and ("score" in rec_tf)
              and bool(rec_tf.get("strong_candidate") is not None))
        if ok:
            tf_ok += 1
        else:
            errors.append(f"trufor_invalid:{sid}")
        if rec_tf.get("strong_candidate"):
            tf_strong += 1
    groups["trufor"] = {
        "dir": str(pb_dir), "cache_dir": str(traw),
        "records": len(pb_by), "valid_260": tf_ok == len(sid_to_path),
        "strong_candidates_n": tf_strong,
        "recipe_version": TRUFOR_RECIPE,
        "provenance": {k: trufor_prov.get(k) for k in
                       ("path", "source", "sha256", "size_bytes")},
        "run_meta": {"elapsed_s": pb_meta.get("elapsed_s"),
                     "gpu_summary": pb_meta.get("gpu_summary"),
                     "timings": pb_meta.get("timings"),
                     "n_failed": pb_meta.get("n_failed")},
        "cache_files": sum(1 for _ in traw.glob("*/*")) if traw.exists() else 0,
    }

    # ---- PIM ----
    pc_dir = EXP / "expert_measurements/C_pim"
    pc_recs = load_jsonl(pc_dir / "records.jsonl") if (pc_dir / "records.jsonl").exists() else []
    pc_by = {str(r["sample_id"]): r for r in pc_recs}
    pc_meta = jload(pc_dir / "run_meta.json") if (pc_dir / "run_meta.json").exists() else {}
    pimraw = cache_dir / "pim_raw"
    pim_ok = 0
    pim_high = 0
    pim_strong = 0
    for sid in sid_to_path:
        rec = pc_by.get(sid)
        if not rec:
            errors.append(f"pim_missing:{sid}")
            continue
        img = cv2.imread(str(sid_to_path[sid]), cv2.IMREAD_COLOR)
        if img is None:
            errors.append(f"pim_image_unreadable:{sid}")
            continue
        key = pim._cache_key(img)
        rec_p = rec.get("pim") or {}
        cpath = pimraw / key / "map.npz"
        try:
            arr = np.load(cpath, allow_pickle=True)
            arr_keys = sorted(arr.files)
            arr.close()
        except Exception as exc:  # noqa: BLE001
            arr_keys = []
            errors.append(f"pim_load:{sid}:{type(exc).__name__}")
        ok = (rec.get("image_sha256") == decoded_sha_map[sid]
              and rec_p.get("cache_key") == key
              and cpath.exists()
              and ("has_high_response" in rec_p)
              and bool(rec_p.get("candidates") is not None))
        if ok:
            pim_ok += 1
        else:
            errors.append(f"pim_invalid:{sid}")
        if rec_p.get("has_high_response"):
            pim_high += 1
        if rec_p.get("strong_candidate"):
            pim_strong += 1
    groups["pim"] = {
        "dir": str(pc_dir), "cache_dir": str(pimraw),
        "records": len(pc_by), "valid_260": pim_ok == len(sid_to_path),
        "has_high_response_n": pim_high, "strong_candidates_n": pim_strong,
        "recipe_version": PIM_RECIPE,
        "provenance": pim_prov,
        "run_meta": {"elapsed_s": pc_meta.get("elapsed_s"),
                     "gpu_summary": pc_meta.get("gpu_summary"),
                     "timings": pc_meta.get("timings"),
                     "n_failed": pc_meta.get("n_failed")},
        "cache_files": sum(1 for _ in pimraw.glob("*/*")) if pimraw.exists() else 0,
    }

    cache_bytes = sum(p.stat().st_size for p in cache_dir.rglob("*")
                      if p.is_file()) if cache_dir.exists() else 0
    maps_bytes = sum(p.stat().st_size for p in (EXP / "expert_measurements").rglob("*.png")
                     if p.is_file()) if (EXP / "expert_measurements").exists() else 0
    summary = {
        "schema": "eval260_expert_cache_summary_14199_7/1",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "dataset": {"n": len(sid_to_path),
                    "standardized_images_sha256_verified_260":
                        len(image_sha_map) == len(sid_to_path)
                        and not any("image_sha_mismatch" in e for e in errors)},
        "shared_cache_dir": str(cache_dir),
        "probe_cache": str(EXP / "expert_measurements/probe_cache.json"),
        "cache_bytes": cache_bytes,
        "maps_bytes": maps_bytes,
        "proxy_precompute_total_elapsed_s": round(sum(
            float((groups[g]["run_meta"].get("elapsed_s") or 0))
            for g in ("probe", "trufor", "pim")), 3),
        "groups": groups,
        "errors": errors[:100],
        "n_errors": len(errors),
        "all_ok": (not errors
                   and groups["probe"]["valid_260"]
                   and groups["trufor"]["valid_260"]
                   and groups["pim"]["valid_260"]
                   and len(pa_by) == len(pb_by) == len(pc_by) == len(sid_to_path)),
    }
    (EXP / "stage1").mkdir(parents=True, exist_ok=True)
    jwrite(EXP / "stage1/cache_validation.json", summary)
    print(json.dumps({
        "all_ok": summary["all_ok"], "n_errors": summary["n_errors"],
        "errors": summary["errors"][:10],
        "cache_bytes": cache_bytes, "maps_bytes": maps_bytes,
        "precompute_total_elapsed_s": summary["proxy_precompute_total_elapsed_s"],
        "probe": groups["probe"]["valid_260"],
        "trufor": groups["trufor"]["valid_260"],
        "pim": groups["pim"]["valid_260"],
    }, ensure_ascii=False, indent=1))
    return 0 if summary["all_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
