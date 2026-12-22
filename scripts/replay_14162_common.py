"""Shared helpers for §14.162 fixed-input replay scripts."""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from mllm.message_builder import build_messages, collect_images  # noqa: E402

CALL_TAG_RE = re.compile(r"<call_([a-zA-Z0-9_]+)>")


def sha16(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def reconstruct_messages(trace: dict, turn: int, attempt: int):
    """Rebuild the exact internal messages list for one model-call attempt.

    Controller internal conversation starts empty (the logger's initial
    virtual user turn is trace.conversations[0] and is NOT sent to the model).
    Evidence artifact paths in trace are relative to the project ROOT.
    Returns (messages, prompt_text, prompt_sha16, expected_sha16).
    """
    md = trace["metadata"]
    conv = trace["conversations"]
    gpts = [i for i, m in enumerate(conv) if m.get("from") == "gpt"]
    if turn - 1 >= len(gpts):
        raise ValueError(f"turn {turn} beyond conversation gpts={len(gpts)}")
    cut = gpts[turn - 1]
    hist = []
    if turn > 1:
        for m in conv[1:cut]:
            mm = dict(m)
            if mm.get("image_paths"):
                paths = []
                for p in mm["image_paths"]:
                    p = str(p)
                    paths.append(p if os.path.isabs(p) else str((ROOT / p).resolve()))
                mm["image_paths"] = paths
            hist.append(mm)
    msgs = build_messages(trace["image_path"], hist,
                          system_prompt=md["system_prompt"]["text"])
    if attempt > 0:
        prev = [x for x in md["model_calls"]
                if x["turn"] == turn and x["attempt"] == attempt - 1]
        if not prev:
            raise ValueError(f"missing previous attempt {turn}/{attempt - 1}")
        err = prev[0].get("format_error") or ""
        proto = prev[0].get("protocol_mode") or "normal"
        if proto == "final":
            corr = (f"[System: 输出格式错误 — {err} 本轮是结案/仅重写裁决轮："
                    "只允许输出简短的 <reasoning> 和完整的 <verdict>；也接受结构完整、"
                    "可解析的裸 <verdict>。不要输出 <call_*>，不要调用任何专家。")
        else:
            corr = (f"[System: 输出格式错误 — {err} 请严格按照 SOP 格式重新输出。"
                    "必须包含 <call_*> 或 <verdict> 标签。")
        msgs.append({"role": "user", "content": [{"type": "text", "text": corr}]})
    return msgs


def render_prompt(processor, msgs) -> str:
    template = (getattr(processor, "chat_template", None)
                or getattr(processor.tokenizer, "chat_template", ""))
    kwargs = {"enable_thinking": False} if "enable_thinking" in template else {}
    # transformers 5.x apply_chat_template with tokenize=False; kwargs on processor?
    try:
        return processor.apply_chat_template(
            msgs, tokenize=False, add_generation_prompt=True, **kwargs)
    except TypeError:
        return processor.apply_chat_template(
            msgs, tokenize=False, add_generation_prompt=True)


def expected_prompt_sha(trace: dict, turn: int, attempt: int) -> str:
    mc = [x for x in trace["metadata"]["model_calls"]
          if x["turn"] == turn and x["attempt"] == attempt]
    if not mc:
        raise ValueError(f"model call not found turn={turn} attempt={attempt}")
    return mc[0].get("prompt_sha256") or ""


def image_to_data_url(img) -> str:
    img = img.convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def to_openai_messages(messages):
    out = []
    for m in messages:
        role = m.get("role")
        content = m.get("content")
        if isinstance(content, list):
            blocks = []
            for b in content:
                if not isinstance(b, dict):
                    continue
                if b.get("type") == "image" and b.get("image") is not None:
                    blocks.append({"type": "image_url",
                                   "image_url": {"url": image_to_data_url(b["image"])}})
                elif b.get("type") == "text":
                    blocks.append({"type": "text", "text": str(b.get("text") or "")})
            out.append({"role": role, "content": blocks})
        else:
            out.append({"role": role,
                        "content": "" if content is None else str(content)})
    return out


def load_record_by_prefix(records_dirs, sample_prefix):
    rec = None
    for d in records_dirs:
        for r in json.loads((Path(d) / "records.json").read_text(encoding="utf-8")):
            if r["sample_id"].startswith(sample_prefix):
                rec = r
                break
        if rec:
            break
    if rec is None:
        raise ValueError(f"record not found: {sample_prefix} in {records_dirs}")
    tp = Path(rec["trace_path"])
    if not tp.is_absolute():
        tp = ROOT / tp
    trace = json.loads(tp.read_text(encoding="utf-8"))
    return rec, trace, str(tp)


def token_id_from_vllm(value):
    if isinstance(value, int):
        return int(value)
    m = re.search(r"token_id:(\d+)", str(value or ""))
    return int(m.group(1)) if m else None


def parse_vllm_logprob_response(resp_json):
    """Return {prompt_tokens, completion_tokens, finish_reason, raw_text,
    top: [{token, token_id, logprob, decode}], chosen: ...}."""
    ch = (resp_json.get("choices") or [{}])[0]
    msg = ch.get("message") or {}
    raw = msg.get("content") or ""
    lp = ch.get("logprobs") or {}
    content = lp.get("content") or []
    top = []
    if content:
        first = content[0] or {}
        chosen = {
            "token": first.get("token"),
            "token_id": token_id_from_vllm(first.get("token")),
            "logprob": first.get("logprob"),
            "bytes": first.get("bytes"),
        }
        for item in first.get("top_logprobs") or []:
            top.append({
                "token": item.get("token"),
                "token_id": token_id_from_vllm(item.get("token")),
                "logprob": item.get("logprob"),
            })
    else:
        chosen = None
    usage = resp_json.get("usage") or {}
    return {
        "prompt_tokens": usage.get("prompt_tokens"),
        "completion_tokens": usage.get("completion_tokens"),
        "finish_reason": ch.get("finish_reason"),
        "raw_text": raw,
        "chosen": chosen,
        "top": top,
        "total_tokens": usage.get("total_tokens"),
    }
