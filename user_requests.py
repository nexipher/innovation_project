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

# Deep-mode dual-target, active-investigation request (§14.147/§14.150/§14.180).
DEEP_DUAL_INVESTIGATION_USER_REQUEST = (
    "请对这张图像开展深入的数字图像取证调查，分别独立回答以下两个问题：\n"
    "1. 当前图像总体是否存在 AI 生成、局部篡改等造假行为？\n"
    "2. 当前图像是否存在局部内容编辑（添加、删除、替换、重绘等）？"
    "如果存在，请给出具体位置、证据以及与原图内容的对应关系。\n"
    "两个目标分别评估调查充分性，没有固定的调查先后顺序；即使总体已经可以由"
    "整图证据判为 Fake，局部编辑问题仍需独立调查；可靠的局部编辑证据也可以"
    "同时支持局部 Tampered 与总体 Fake。工具列出的顺序不代表调用优先级。\n"
    "请先观察原图，再根据实际视觉发现自主选择最有价值的首项测量：\n"
    "- 若观察到具体局部异常（例如人物面部异常、局部文字或数字异常、物体边界"
    "不自然、遮挡/透视/光影/接触关系异常、疑似内容替换或拼接），请在 "
    "Suspected Anomalies 中说明具体异常，并在 Suspected Region 填写对应 "
    "[ymin, xmin, ymax, xmax]，优先考虑局部专家。\n"
    "- 若需要通用局部异常检测，或需要结合异常图与同区可靠性分析证据质量，"
    "可以优先调用 TruFor。\n"
    "- 若具体区域疑似经过生成式填补、重绘、移除或替换，可以直接调用 PIM；"
    "TruFor 与 PIM 均可首调。\n"
    "- 若原图没有可定位的具体局部疑点，或主要疑点在整图生成来源，可以优先"
    "调用 PROBE。\n"
    "保持视觉观察、Suspected Region 与实际动作一致：已经明确描述具体区域异常时，"
    "不应同时填写 Suspected Region: none。不要为了调用局部专家而虚构视觉疑点；"
    "部分局部编辑肉眼难以察觉，原图未发现明显异常不能直接排除局部编辑。\n"
    "每次获得专家结果后，请结合已有证据分别评估两个目标：当前已经解决了哪些"
    "问题、仍有哪些具体疑点可能影响最终判断或定位、当前可用的其他专家能否为"
    "这些疑点提供有价值的补充证据。若存在能够通过现有工具解决的重要疑点且预算"
    "允许，应主动继续调查后再提交 verdict，避免先提交证据不足的结论再等待 "
    "LAST CHECK 要求补测；若没有这样的疑点，可自主停止调查，不要求调用所有"
    "专家，也不要求追求绝对确定性。\n"
    "调用第二位局部专家前，请在现有 planning/reasoning 中简要说明希望解决的具体"
    "疑点。若 TruFor 已在目标区域给出高响应、高同区可靠性且定位明确，现有证据"
    "足以支持局部判断，可以直接完成局部调查，无需为了补齐工具列表再次调用 PIM；"
    "若原图存在具体可疑区域但 TruFor 未覆盖或定位不明确、TruFor 高响应但同区"
    "可靠性不足需要独立证据、区域疑似生成式填补/重绘/替换，或专家结果与具体"
    "视觉观察冲突，可以考虑调用 PIM。若 PIM 先返回但响应范围弥散、定位不清或"
    "证据可信度不足，或仍需要通用局部异常检测及可靠性信息，可以自主调用 TruFor "
    "复核。第二位局部专家返回后，请结合空间关系、候选归属、实际掩码覆盖率与"
    "区域响应信息判断疑点是否得到解决。\n"
    "请结合视觉观察与实际取证结果，分别给出两个目标的判断、证据及仍存在的"
    "不确定性。"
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
