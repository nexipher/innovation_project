"""Single source for the initial user message and artifact audit roles (§14.185).

Kept stdlib-only so controller, logger and message_builder can all import it
without creating an import cycle through ``state_machine``.
"""
from __future__ import annotations

import os
import re
from typing import Dict, Optional

ORIGINAL_IMAGE_MARKER = "<image>"

# The deep text is the exact task A0 (§14.180/main 7a353523) actually received
# on its first call (the old build_messages empty-history fallback).  Keep it
# byte-for-byte so the deep A0/A1 comparison isolates context persistence.
DEEP_INITIAL_TASK = (
    "请分析这张图像的真实性，并使用法证工具箱开展多轮质证。"
    "首先输出 <planning> 标签，然后根据需要调用本会话提供的工具。"
)
# Existing main fast task (previously only in utils/logger.py).
FAST_INITIAL_TASK = (
    "请快速判断这张图像总体上更可能为 Real 还是 Fake。"
    "最终只交付总体结论和一句依据；仍须按系统提示的协议输出："
    "调用专家时先输出 <planning>...</planning> 再给唯一 <call_x>，"
    "结案时先输出 <reasoning>...</reasoning> 再给完整 <verdict>"
    "（JSON 仅含 verdict 和 report）；证据充分就结案，有疑点再补测。"
)
INITIAL_USER_TASKS = {
    "deep": DEEP_INITIAL_TASK,
    "fast": FAST_INITIAL_TASK,
}

# Canonical audit role names for expert attachments.  "original" is reserved
# for the full original image; expert crops/maps are distinct roles.
_ARTIFACT_AUDIT_ROLES = {
    "model_original_crop": "original_crop",
    "original_crop": "original_crop",
    "model_anomaly_map": "anomaly_map",
    "anomaly_map": "anomaly_map",
    "anomaly": "anomaly_map",
    "model_pim_anomaly_map": "anomaly_map",
    "pim_anomaly_map": "anomaly_map",
    "model_confidence_map": "reliability_map",
    "confidence_map": "reliability_map",
    "confidence": "reliability_map",
    "reliability_map": "reliability_map",
    "model_region": "candidate_crop",
    "region": "candidate_crop",
    "candidate_crop": "candidate_crop",
    "region_summary": "candidate_crop",
}


def initial_user_task(request_mode: str = "deep") -> str:
    """The single source of task text for a request mode."""
    if request_mode not in INITIAL_USER_TASKS:
        raise ValueError(
            f"request_mode must be 'fast' or 'deep', got {request_mode!r}")
    return INITIAL_USER_TASKS[request_mode]


def build_initial_user_message(request_mode: str = "deep") -> Dict[str, str]:
    """Build the one initial user turn shared by controller/logger/clients.

    Format is the existing ShareGPT-style turn: an ``<image>`` marker plus the
    mode-specific task.  The real image path is passed separately to the
    message builder so it never appears in model-facing text.
    """
    return {
        "from": "user",
        "value": f"{ORIGINAL_IMAGE_MARKER}\n{initial_user_task(request_mode)}",
    }


def artifact_audit_role(path_or_visible: str,
                        metadata: Optional[dict] = None) -> str:
    """Return a stable role for an artifact (never a real path)."""
    if isinstance(metadata, dict):
        role = str(metadata.get("role") or "").strip()
        if role:
            return _ARTIFACT_AUDIT_ROLES.get(role, role)
    name = str(path_or_visible or "")
    if not name:
        return "artifact"
    visible_stem = os.path.splitext(os.path.basename(name))[0].lower()
    visible_stem = re.sub(r"_\d+$", "", visible_stem)
    if visible_stem in _ARTIFACT_AUDIT_ROLES:
        return _ARTIFACT_AUDIT_ROLES[visible_stem]
    stem = visible_stem
    stem = re.sub(r"_e-[a-z0-9-]+$", "", stem)
    return _ARTIFACT_AUDIT_ROLES.get(stem, "artifact")
