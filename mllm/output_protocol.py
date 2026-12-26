"""Single source for the forensic output protocol (§14.199.2c).

Distinguishes the user-facing conclusion from the wrapper the model must emit:

* ordinary investigation/call turn: ``<planning>...</planning>`` + exactly one
  ``<call_x>``;
* verdict / closing / rewrite / forced-closing / extra-final turn:
  ``<reasoning>...</reasoning>`` + one complete ``<verdict>{...}</verdict>``;
* closing and rewrite turns never accept a tool call.

The wrapper is identical for fast and deep; only the JSON fields inside
``<verdict>`` differ by mode.  Parser, MLLM clients, controller feedback and
``mllm.message_builder`` import this module so they cannot drift apart.
"""
from __future__ import annotations

FAST_VERDICT_JSON = (
    '{"verdict": "Real"|"Fake"|"Uncertain", '
    '"report": "one short sentence in Chinese naming the main evidence and the main limitation"}'
)
DEEP_VERDICT_JSON = (
    '{"verdict": "Real"|"Fake"|"Uncertain", '
    '"local_manipulation": "Tampered"|"Not tampered"|"Uncertain", '
    '"suspicious_regions": [{"bbox": [ymin,xmin,ymax,xmax], "reason": "what local '
    'evidence supports this region", "evidence": ["evidence_id1"]}], '
    '"certainty": "High"|"Medium"|"Low"|null, '
    '"primary_evidence": ["evidence_id or source(E-id) or measured expert/call id"], '
    '"report": "concise forensic report in Chinese"}'
)
FAST_VERDICT_FIELDS = ("verdict", "report")
DEEP_VERDICT_FIELDS = (
    "verdict", "local_manipulation", "suspicious_regions", "certainty",
    "primary_evidence", "report",
)


def verdict_schema(request_mode: str = "deep") -> str:
    return FAST_VERDICT_JSON if request_mode == "fast" else DEEP_VERDICT_JSON


def verdict_fields_cn(request_mode: str = "deep") -> str:
    if request_mode == "fast":
        return "verdict、report（仅这两个字段）"
    return ("verdict、local_manipulation、suspicious_regions、certainty、"
            "primary_evidence、report")


def closing_contract_cn(request_mode: str = "deep", *,
                        stage: str = "rewrite_only",
                        mention_call_tag: bool = True) -> str:
    """Chinese closing/rewrite-only protocol footer for controller feedback."""
    prefix = {
        "rewrite_only": "本轮是结案/仅重写裁决轮（禁止调用工具或重新调查）。",
        "objective_correction": (
            "本轮是结案/仅重写裁决轮（仅修正客观事实/裁决错误，禁止调用工具或重新调查）。"),
        "extra_final_only": (
            "这是本会话唯一一次额外的 final-only 正式裁决纠正机会："
            "本轮不重新开放调查、不调用专家、不执行普通结案复核"
            "（本轮是结案/仅重写裁决轮，禁止重新调查或调用专家）。"),
        "forced_closing": (
            "本轮是结案/仅重写裁决轮（强制结案，禁止重新调查或调用工具）。"),
        "closing": "本轮是结案/仅重写裁决轮（禁止重新调查或调用工具）。",
    }.get(stage, "本轮是结案/仅重写裁决轮（禁止调用工具或重新调查）。")
    no_tool = (
        "不要输出裸 <verdict>，不要输出 <call_*> 或调用专家。"
        if mention_call_tag else
        "不要输出裸 <verdict>，不要调用任何工具或专家。"
    )
    return (
        prefix
        + f"只输出 <reasoning>...</reasoning> 后跟完整、JSON 合法的 "
        + f"<verdict>{verdict_schema(request_mode)}</verdict>；必须包含 "
        + f"<reasoning> 与完整 <verdict>（{verdict_fields_cn(request_mode)}）；"
        + no_tool
    )


def normal_review_contract_cn(request_mode: str = "deep", *,
                              allowed_tools=None) -> str:
    """Chinese allowed-action footer for a normal/retest-or-rewrite review."""
    tools = [str(t) for t in (allowed_tools or []) if str(t)]
    if tools:
        tool_text = "仅可使用当前仍可调用的工具：" + "、".join(
            f"`{t}`" for t in tools)
    else:
        tool_text = "仅可调用本轮明确可用的专家"
    return (
        "本轮按普通调查/裁决协议执行，允许以下两种动作之一：\n"
        "- 继续调查：输出 <planning>...</planning> 后跟唯一一个 <call_x>"
        "（" + tool_text + "），不要同时输出 <verdict>；\n"
        "- 结案或重写裁决：输出 <reasoning>...</reasoning> 后跟完整、JSON 合法的 "
        f"<verdict>{verdict_schema(request_mode)}</verdict>"
        f"（{verdict_fields_cn(request_mode)}），不要同时调用工具。\n"
        "不得输出裸 <verdict> 或裸 <call_*>。"
    )


def format_error_correction_cn(message: str, *,
                               protocol_mode: str = "normal",
                               request_mode: str = "deep",
                               buried_calls=None,
                               repetition: bool = False) -> str:
    """One shared format-correction message for client and controller."""
    buried = list(buried_calls or [])
    if buried and not repetition and protocol_mode != "final":
        tags = "  ".join(f"<call_{name}></call_{name}>" for name in buried)
        return (
            "[System: 输出位置错误 —— 你在 <planning>（或 <reasoning>）内写了调用标签，"
            "块内的标签只是文字引用，**不会被执行**。请把调用单独放在 </planning> 之后：\n"
            f"  {tags}\n"
            "一轮只能有一个动作：一次这样的调用，或一个 <verdict> 结案。]"
        )
    if protocol_mode == "final":
        contract = closing_contract_cn(request_mode, stage="rewrite_only")
        if repetition:
            stop = ("" if "停止重复" in message else
                    "请立即停止重复说明，不要再次复述；")
            preserve = ("已经执行的专家结果和执行状态已保留，不要重复调用已执行专家。"
                        if "不要重复调用已执行专家" not in message else
                        "执行状态已保留。")
            return (
                f"[System: 输出格式错误 — {message} {stop}"
                "基于已获得的专家证据直接输出简洁、完整、所有标签闭合的合法裁决。"
                + preserve + contract + "]"
            )
        return f"[System: 输出格式错误 — {message} {contract}]"
    if repetition:
        stop = ("" if "停止重复" in message else
                "请立即停止重复说明；")
        preserve = ("已经执行的专家结果和执行状态已保留，不要重复调用已执行专家。"
                    if "不要重复调用已执行专家" not in message else
                    "执行状态已保留。")
        return (
            f"[System: 输出格式错误 — {message} {stop}"
            "基于已有专家证据输出一个简洁、完整、所有标签闭合的合法动作或裁决。"
            + preserve
            + "必须先输出 <planning> 或 <reasoning> 块，然后只输出唯一动作："
            "工具调用用 <planning>...</planning> + 唯一 <call_x>；裁决用 "
            "<reasoning>...</reasoning> + 完整 "
            f"<verdict>{verdict_schema(request_mode)}</verdict>；不得输出裸 <verdict> "
            "或裸 <call_*>。]"
        )
    return (
        f"[System: 输出格式错误 — {message} "
        "请严格按照 SOP 格式重新输出：必须先输出 <planning> 或 <reasoning> 块，"
        "然后输出唯一动作；必须包含 <call_*> 或 <verdict> 标签（工具调用用 "
        "<planning>...</planning> + 唯一 <call_x>；裁决用 <reasoning>...</reasoning> "
        f"+ 完整 <verdict>{verdict_schema(request_mode)}</verdict>）。"
        "不得只输出裸 <verdict> 或裸 <call_*>，也不要在同一轮混合调用与裁决。]"
    )
