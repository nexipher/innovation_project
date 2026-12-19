"""Shared first-turn user request wording for fast and deep modes.

Kept in a dependency-free module so both the message builder (real MLLM
input) and the session logger (trace/SFT conversation) can use the exact
same text without importing heavy model or state-machine modules.
"""

# Historical first-turn request used by fast mode (and by default callers
# that do not specify a request mode).  Keep unchanged.
LEGACY_FORENSIC_USER_REQUEST = (
    "请分析这张图像的真实性，并使用法证工具箱开展多轮质证。"
    "首先输出 <planning> 标签，然后根据需要调用本会话提供的工具。"
)

# Actual fast-mode model request stays the legacy request above.
FAST_USER_REQUEST = LEGACY_FORENSIC_USER_REQUEST

# §14.147 deep dual-target investigation request.
DEEP_DUAL_INVESTIGATION_USER_REQUEST = (
    "请对这张图像开展深入的数字图像取证调查，分别回答以下两个问题：\n"
    "1. 图像总体是否存在 AI 生成、局部篡改等造假行为？\n"
    "2. 图像是否存在局部内容编辑，例如添加、删除、替换或重绘？"
    "如果存在，请定位可疑区域并说明判断依据。\n"
    "两个问题均需独立调查，没有固定的调查先后顺序；即使已经确认图像总体为 Fake，"
    "仍需判断是否存在局部编辑。工具列出的顺序不代表调用优先级。\n"
    "请先观察原图，再根据实际视觉发现选择最有价值的首项测量：有具体局部疑点"
    "（例如物体与背景融合异常、边缘不自然、透视/阴影/反射/接触关系异常、"
    "局部重复或缺失等）时优先局部专家——需要通用局部异常检测、异常图或"
    "可靠性分析可首调 TruFor，具体区域疑似填补、重绘、替换或生成式编辑可首调 PIM；"
    "无明确局部疑点，或主要怀疑整图生成/全局纹理/语义异常时，可首调 PROBE。"
    "三位专家均保留自主首调权限。后续请根据已有证据、两个目标分别解决的程度，"
    "以及是否仍有具体且值得调查的未解决问题，自主决定继续调用或结束调查。"
    "请结合视觉观察与实际取证结果，分别给出判断、证据及仍存在的不确定性。"
)

# Trace-only quick instruction used by fast mode in the session logger.
FAST_TRACE_INSTRUCTION = (
    "请快速判断这张图像总体上更可能为 Real 还是 Fake。"
    "只回答总体结论和一句依据；证据充分就结案，有疑点再补测。"
)


def user_request_for_mode(request_mode: str) -> str:
    """Return the actual first-turn model request for ``request_mode``."""
    if request_mode == "deep":
        return DEEP_DUAL_INVESTIGATION_USER_REQUEST
    if request_mode == "fast":
        return FAST_USER_REQUEST
    raise ValueError(f"request_mode must be 'fast' or 'deep', got {request_mode!r}")
