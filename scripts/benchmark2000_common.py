#!/usr/bin/env python3
"""Shared paths/helpers for §14.200.4–§14.200.8 frozen 2000-image evaluation."""
from __future__ import annotations
import hashlib, json, os, subprocess, time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "dataset/benchmark2000_v1"
EXP = ROOT / "sft_data/benchmark2000_formal_14200"
CONFIG = EXP / "config"
MANIFESTS = EXP / "manifests"
BATCHES = MANIFESTS / "batches"
EXPERT_MEAS = EXP / "expert_measurements"
EXPERT_CACHE = EXP / "expert_cache"
FAST_DIR = EXP / "fast/F"
DEEP_DIR = EXP / "deep"
LOGS = EXP / "logs"
ANALYSIS = EXP / "analysis"
REVIEW = EXP / "review"

FROZEN_HASHES = {
    "manifests/candidate_manifest.csv": "f87616e86fc4f7cde6fed3a29cd0d2743d464feab1e69eee95a40b8a77b14132",
    "truth.json": "d6dc25241065b216dc1978dd00e78bcb69f9faa812a5d06d4ab5a76f4ec5d770",
    "inputs.json": "99a5afcb32a52d4e3dd908217e57e18a5302a6c8488390a8e4ca6be8d291851a",
}
MODEL_ID = "Qwen/Qwen3-VL-8B-Instruct"
MODEL_REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
VLLM_BIN = "/root/autodl-tmp/vllm_env_14164/bin/vllm"
MODEL_PATH = "/root/autodl-tmp/models/Qwen3-VL-8B-Instruct/snapshots/0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
BASE_RUNTIME_COMMIT = "ff2f5370ac2ad5d6578c57b26a3ab24f2b9eb15e"
MAIN_COMMIT = "a6138164"
GROUPS = ("A_probe", "B_trufor", "C_pim", "F_fast", "G_auto_deep",
          "D_fixed_dual", "E_fixed_triple")
GROUP_ORDER = ("A_probe", "B_trufor", "C_pim", "F_fast", "G_auto_deep",
               "D_fixed_dual", "E_fixed_triple")
A3_PROMPT_SHA16 = "de043e128315ba4f"
B2_PROMPT_SHA16 = "21814714f746a70f"
SYNTH_PROMPT_SHA16 = "aad42ae1eeb5f3dd"


def ts() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def jload(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def jwrite(path, obj):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1, default=str) + "\n",
                   encoding="utf-8")
    tmp.replace(p)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes((text or "").encode("utf-8"))


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


def git_cmd(*args):
    try:
        return subprocess.check_output(["git", *args], cwd=str(ROOT),
                                       text=True, stderr=subprocess.STDOUT).strip()
    except Exception as exc:  # noqa: BLE001
        return f"error: {exc}"


def ensure_dirs():
    for d in (EXP, CONFIG, MANIFESTS, BATCHES, EXPERT_MEAS, EXPERT_CACHE,
              FAST_DIR, DEEP_DIR, LOGS, ANALYSIS, REVIEW):
        d.mkdir(parents=True, exist_ok=True)


def batch_path(batch: int) -> Path:
    return BATCHES / f"benchmark_batch{batch:03d}.json"


def load_batches_inputs():
    return jload(DATA / "inputs.json")


def group_out_dir(group: str, batch: int | None = None):
    if group == "F_fast":
        base = FAST_DIR
    elif group == "G_auto_deep":
        base = DEEP_DIR / "G_auto_deep"
    elif group == "D_fixed_dual":
        base = DEEP_DIR / "D_fixed_dual"
    elif group == "E_fixed_triple":
        base = DEEP_DIR / "E_fixed_triple"
    elif group == "A_probe":
        base = EXPERT_MEAS / "A_probe"
    elif group == "B_trufor":
        base = EXPERT_MEAS / "B_trufor"
    elif group == "C_pim":
        base = EXPERT_MEAS / "C_pim"
    else:
        base = EXP / group
    if batch is None:
        return base
    return base / f"batch{batch:03d}"


def write_progress_line(entry: dict):
    """Append one progress event JSONL; progress.json/txt rewritten by monitor."""
    LOGS.mkdir(parents=True, exist_ok=True)
    with (EXP / "progress.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")


def env_snapshot() -> dict:
    info = {
        "timestamp": ts(),
        "git_head": git_cmd("rev-parse", "HEAD"),
        "git_branch": git_cmd("rev-parse", "--abbrev-ref", "HEAD"),
        "git_status_short": git_cmd("status", "--short")[:3000],
        "base_runtime_commit": BASE_RUNTIME_COMMIT,
        "main_commit": MAIN_COMMIT,
        "python": __import__("sys").version.split()[0],
        "platform": __import__("platform").platform(),
        "hostname": __import__("socket").gethostname(),
    }
    for p, key in [(Path("/sys/fs/cgroup/memory.max"), "cgroup_memory_max"),
                   (Path("/sys/fs/cgroup/memory.high"), "cgroup_memory_high"),
                   (Path("/sys/fs/cgroup/memory.current"), "cgroup_memory_current")]:
        try:
            info[key] = p.read_text().strip()
        except Exception:
            pass
    try:
        info["memory_events"] = Path("/sys/fs/cgroup/memory.events").read_text().strip()
    except Exception:
        pass
    try:
        info["gpu_nvidia_smi"] = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=name,memory.total,memory.free,memory.used,driver_version",
             "--format=csv,noheader"], text=True, timeout=15).strip()
    except Exception as exc:  # noqa: BLE001
        info["gpu_nvidia_smi"] = f"error: {exc}"
    try:
        info["disk_df_root_autodl_tmp"] = subprocess.check_output(
            ["df", "-h", "/root/autodl-tmp"], text=True, timeout=15).strip()
    except Exception as exc:  # noqa: BLE001
        info["disk_df_root_autodl_tmp"] = f"error: {exc}"
    try:
        import torch
        info["torch"] = torch.__version__
        info["cuda_available"] = bool(torch.cuda.is_available())
        info["cuda_device_count"] = int(torch.cuda.device_count())
    except Exception as exc:  # noqa: BLE001
        info["torch_error"] = str(exc)
    for mod, key in (("transformers", "transformers"), ("PIL", "pillow"), ("cv2", "opencv")):
        try:
            info[key] = __import__(mod).__version__
        except Exception:
            pass
    try:
        info["vllm_version"] = subprocess.check_output(
            [VLLM_BIN, "--version"], text=True, timeout=30,
            stderr=subprocess.STDOUT).strip().splitlines()[-1]
    except Exception as exc:  # noqa: BLE001
        info["vllm_version"] = f"error: {exc}"
    return info


def prompt_snapshot() -> dict:
    import sys
    sys.path.insert(0, str(ROOT))
    from mllm.message_builder import build_forensic_prompt, INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT
    from mllm.initial_context import initial_user_task, build_initial_user_message
    out = {}
    for name, mode, tools in [
        ("A3_fast", "fast", ("probe", "trufor", "pim")),
        ("B2_deep", "deep", ("probe", "trufor", "pim")),
        ("D_fixed_dual_deep", "deep", ("probe", "trufor")),
    ]:
        sp = build_forensic_prompt(tools, request_mode=mode)
        out[name] = {
            "mode": mode, "tools": list(tools),
            "system_chars": len(sp), "system_sha16": sha256_text(sp)[:16],
            "system_sha256": sha256_text(sp),
            "initial_task_sha16": sha256_text(initial_user_task(mode))[:16],
            "initial_message_sha16": sha256_text(
                build_initial_user_message(mode)["value"])[:16],
        }
    out["synthesis"] = {
        "chars": len(INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT),
        "sha16": sha256_text(INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT)[:16],
        "sha256": sha256_text(INDEPENDENT_SYNTHESIS_SYSTEM_PROMPT),
    }
    return out


def weights_snapshot() -> dict:
    paths = {
        "probe_dino": "/root/autodl-tmp/third_party/probe/DINOv2_best_model_step_34999.pth",
        "trufor": "/root/autodl-tmp/third_party/TruFor/pretrained_models/trufor.pth.tar",
        "pim": "/root/autodl-tmp/third_party/pim/weights/ckpt.pth",
    }
    out = {}
    for k, p in paths.items():
        out[k] = {"path": p, "exists": Path(p).exists(),
                  "bytes": Path(p).stat().st_size if Path(p).exists() else None,
                  "sha256": sha256_file(p) if Path(p).exists() else None}
    return out


def runtime_code_snapshot() -> dict:
    rels = ["main.py", "config.py", "mllm/fixed_dual.py", "mllm/message_builder.py",
            "mllm/initial_context.py", "mllm/qwen3_client.py", "mllm/vllm_client.py",
            "mllm/inference_runtime.py", "mllm/runtime_profiles.py",
            "state_machine/controller.py", "experts/probe_dino.py",
            "experts/trufor.py", "experts/pim.py", "experts/capabilities.py",
            "utils/logger.py", "scripts/run_perf_14156.py",
            "scripts/run_fast_batch_c6.py", "scripts/run_vllm_14160.py"]
    out = {}
    for rel in rels:
        p = ROOT / rel
        out[rel] = {"exists": p.exists(), "bytes": p.stat().st_size if p.exists() else None,
                    "sha256": sha256_file(p) if p.exists() else None}
    return out
