"""
Session trace logger and operation log manager.

Two responsibilities:
1. SessionLogger — records every conversation turn during a forensic session
   and exports to ShareGPT-format JSON for SFT training.
2. Operation log — appends structured Markdown entries to claude_operation_log.md
   per the project audit specification (docs/development/agent.md §1.2).
"""

import json
import os
from datetime import datetime
from typing import Optional

from mllm.initial_context import build_initial_user_message

from config import (
    EVIDENCE_SCOPE_GLOBAL,
    OPERATION_LOG_PATH,
    REGION_SEMANTICS_DIAGNOSTIC,
    SFT_SESSIONS_DIR,
    TASK_TYPE_FULLY_GENERATED,
)


class SessionLogger:
    """
    Per-session trace logger that collects conversation turns, evidence chain,
    and final verdict, then saves as a ShareGPT-format SFT training sample.
    """

    def __init__(self, sft_dir: Optional[str] = None):
        self._model_log: dict = {}
        """
        Args:
            sft_dir: Directory for the serialised trace.  Defaults to
                SFT_SESSIONS_DIR; the dry-run harness points it elsewhere so
                mock sessions never mix with real ones.
        """
        self._sft_dir = sft_dir or SFT_SESSIONS_DIR
        self._session_id: str = ""
        self._image_path: str = ""
        self._ground_truth: Optional[str] = None
        self._image_size: tuple = (0, 0)
        self._conversations: list = []
        self._saved_conversations: Optional[list] = None
        self._evidence_chain: list = []
        self._final_verdict: Optional[dict] = None
        self._total_steps: int = 0
        self._halting_reason: str = ""
        self._mock_mode: str = ""
        self._request_mode: str = "deep"
        self._start_time: Optional[datetime] = None
        self._counters: dict = {}

    # ------------------------------------------------------------------
    # Session lifecycle
    # ------------------------------------------------------------------

    def init_sft_session(
        self,
        image_path: str,
        ground_truth: Optional[str] = None,
        image_size: tuple = (0, 0),
        mock_mode: str = "",
        request_mode: str = "deep",
        initial_user_message: Optional[dict] = None,
    ) -> str:
        """
        Initialise a new SFT session. Returns the session ID.

        Args:
            image_path: Path to the image being analysed.
            ground_truth: 'Real' or 'Fake' (from dataset directory structure).
            image_size: (height, width) of the image.
            mock_mode: Which MockMLLM mode was used.
            request_mode: 'fast' or 'deep'.
            initial_user_message: Optional unified initial turn from the same
                builder used by the controller; when omitted it is generated
                here from the shared mode-specific source.
        """
        self._start_time = datetime.now()
        timestamp = self._start_time.strftime("%Y%m%d_%H%M%S")
        image_name = os.path.splitext(os.path.basename(image_path))[0]
        self._session_id = f"session_{timestamp}_{image_name}"

        self._image_path = image_path
        self._ground_truth = ground_truth
        self._image_size = image_size
        self._mock_mode = mock_mode
        if request_mode not in ("fast", "deep"):
            raise ValueError(f"request_mode must be 'fast' or 'deep', got {request_mode!r}")
        self._request_mode = request_mode

        self._conversations = []
        self._saved_conversations = None
        self._evidence_chain = []
        self._final_verdict = None
        self._total_steps = 0
        self._halting_reason = ""

        # First user message: the single shared mode-specific initial turn.
        if initial_user_message is None:
            initial_user_message = build_initial_user_message(request_mode)
        self._conversations.append(dict(initial_user_message))

        return self._session_id

    # ------------------------------------------------------------------
    # Turn recording
    # ------------------------------------------------------------------

    def add_conversation_turn(self, from_: str, value: str,
                              image_paths: Optional[list] = None,
                              image_meta: Optional[list] = None) -> None:
        """
        Append a conversation turn (from='user' or 'gpt').

        Args:
            image_paths: Optional list of evidence-artifact paths (diagnostic
                         region crops) attached to this turn (G1 §4.8).
            image_meta: Optional metadata aligned with image_paths (role,
                         source, evidence_id, visible_path, etc.).
        """
        turn = {"from": from_, "value": value}
        if image_paths:
            turn["image_paths"] = list(image_paths)
        if image_meta:
            turn["image_meta"] = [dict(item) for item in image_meta]
        self._conversations.append(turn)

    def add_evidence(self, evidence: dict) -> None:
        """Record an Evidence Token returned by an expert."""
        self._evidence_chain.append(evidence)

    def add_system_message(self, value: str) -> None:
        """Inject a system-level message (e.g. budget-exhausted warning)."""
        self._conversations.append({"from": "user", "value": value})

    # ------------------------------------------------------------------
    # Finalisation
    # ------------------------------------------------------------------

    def finalize_sft(
        self,
        verdict: dict,
        total_steps: int,
        halting_reason: str,
        counters: Optional[dict] = None,
        model_log: Optional[dict] = None,
        conversation: Optional[list] = None,
    ) -> None:
        """
        Mark the session as complete with the final verdict.

        Args:
            verdict: Parsed verdict dict from MLLM output.
            total_steps: Legacy turn count (kept as deprecated alias).
            halting_reason: Why the loop terminated (verdict_output |
                            budget_exhausted | info_gain_converged | evidence_conflict).
            counters: Observable counters (model_turn_count, expert_call_count,
                      unique_evidence_count, suppressed_duplicate_count,
                      weighted_cost) from G1 §4.8.
            conversation: Optional controller-owned conversation history; when
                      supplied, it is the single source saved to the trace so
                      controller history and logger conversations cannot drift.
        """
        self._final_verdict = verdict
        self._total_steps = total_steps
        self._halting_reason = halting_reason
        self._counters = counters or {}
        self._model_log = model_log or {}
        if conversation is not None:
            self._saved_conversations = conversation
            self._conversations = conversation
        else:
            self._saved_conversations = None

    def save_sft(self) -> str:
        """
        Serialise the full session to a ShareGPT-format JSON file.
        Returns the output file path.
        """
        os.makedirs(self._sft_dir, exist_ok=True)

        # Detect source model from image path
        source_model = "Unknown"
        if "GenImage_Test" in self._image_path:
            for subdir in ["ADM", "BigGAN", "Glide", "Midjourney",
                           "SD14", "SD15", "VQDM", "Wukong"]:
                if f"/{subdir}/" in self._image_path:
                    source_model = subdir
                    break
        elif "Real" in self._image_path:
            source_model = "Real"

        saved_conversation = (
            self._saved_conversations if self._saved_conversations is not None
            else self._conversations)
        sft_record = {
            "id": self._session_id,
            "image_path": self._image_path,
            "ground_truth": self._ground_truth,
            "source_model": source_model,
            "final_verdict": self._final_verdict,
            "conversations": saved_conversation,
            "evidence_chain": self._evidence_chain,
            "metadata": {
                "image_size": list(self._image_size),
                "total_steps": self._total_steps,   # deprecated alias of model_turn_count
                "halting_reason": self._halting_reason,
                "mock_mode": self._mock_mode,
                "request_mode": self._request_mode,
                "session_timestamp": self._start_time.isoformat() if self._start_time else "",
                # Task semantics (G1 §4.8): whole-image generation detection;
                # regions are diagnostic evidence regions, not manipulation masks.
                "task_type": TASK_TYPE_FULLY_GENERATED,
                "evidence_scope": EVIDENCE_SCOPE_GLOBAL,
                "region_semantics": REGION_SEMANTICS_DIAGNOSTIC,
                # Observable counters (G1 §4.8)
                **self._counters,
                # 阶段 4.6（用户第 7 条）：模型侧的原始记录。旧批次没有这一段，
                # 页面据此标"未记录"，**不事后重建冒充原始日志**。
                **self._model_log,
            },
        }

        filename = f"forensic_sft_{self._session_id}.json"
        filepath = os.path.join(self._sft_dir, filename)

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(sft_record, f, ensure_ascii=False, indent=2)

        return filepath

    # ------------------------------------------------------------------
    # Accessors (used by state machine for in-flight inspection)
    # ------------------------------------------------------------------

    @property
    def conversation(self) -> list:
        return self._conversations

    @property
    def evidence_chain(self) -> list:
        return self._evidence_chain

    @property
    def session_id(self) -> str:
        return self._session_id


# ------------------------------------------------------------------
# Operation log (claude_operation_log.md)
# ------------------------------------------------------------------

def log_operation(
    action: str,
    changes: list[str],
    files: list[str],
    result: str,
    todo: str = "",
) -> None:
    """
    Append a structured Markdown entry to claude_operation_log.md.

    Follows the format mandated by docs/development/agent.md §1.2.

    Args:
        action: Short description of what was done.
        changes: List of specific change descriptions.
        files: List of file paths (with status: Created / Modified / Deleted).
        result: Execution result and verification status.
        todo: (Optional) Known limitations or remaining work.
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    change_items = "\n".join(f"  {i}. {c}" for i, c in enumerate(changes, 1))
    file_items = "\n".join(f"  - `{f}`" for f in files)

    entry = f"""### {timestamp} - {action}

* **当前操作动作**：{action}
* **核心变更说明**：
{change_items}
* **涉及/修改的文件清单**：
{file_items}
* **执行结果与验证状态**：{result}
* **置信度或遗留待办（TODO）**：{todo or '无'}
---
"""
    os.makedirs(os.path.dirname(OPERATION_LOG_PATH), exist_ok=True)

    with open(OPERATION_LOG_PATH, "a", encoding="utf-8") as f:
        f.write(entry)
