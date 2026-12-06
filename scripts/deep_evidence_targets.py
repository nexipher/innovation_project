"""Revised target answers for the 36 deep-evidence SFT candidates.

Every target is still anchored on the real trace and the real expert tokens
delivered in that trace.  Under the new deep schema the model writes one
overall truth verdict, the local conclusion, regions and evidence; it does not
write whole_image_generation.  The controller fills that compatibility field
from the verdict.  Local TruFor/PIM evidence is tied to the delivered maps, and
a confirmed local region is named without turning the whole image into a splice
assumption.

`TARGET_SPECS` entries for final targets supply a new reasoning/report and
field updates; the original evidence ids in `suspicious_regions` are kept
unless a region is explicitly replaced.  Call targets are planning + one
call only.  The two former custom PIM calls are now real direct-close final
targets; their old scripted text is preserved in `scripted_call_review.json`.
"""

from __future__ import annotations

PROVENANCE_REVISED = "revised_real_trace_target"
PROVENANCE_DIRECT_CLOSE = "real_trace_direct_close"
PROVENANCE_CALL = "revised_real_trace_call"

# Final targets.  `updates` overrides fields on the original parsed verdict;
# `region` is None to drop a suspicious region, or a partial dict merged into
# the first existing region (evidence ids are preserved).
TARGET_SPECS = {
    # ---------------------------------------------------------------- strong
    "autosplice__54029__1__q95": {
        "mode": "final",
        "provenance": PROVENANCE_REVISED,
        "reasoning": (
            "TruFor 局部分数为 0.9995，异常图高响应面积约 9.10%，峰值落在右侧白色衣物下缘；"
            "整图可靠性均值约 0.936，低可靠比例约 0.01%。原图同一位置是白色衣物与树影的交界，"
            "高响应沿衣物边缘分布，支持这一区域存在局部编辑。PROBE 0.7219 高于阈值，支持整图 "
            "AI-generated，这是整图来源的正向证据。但原图可见真实树皮纹理、草地、水面、晾衣绳"
            "和多件衣物褶皱，透视与光影连续，没有整帧生成的重复结构；已确认异常只在右侧白色"
            "衣物，PROBE 是整图分数，无法区分整帧生成与真实照片中的局部合成插入，高分可能来自"
            "该局部内容。整图来源仍 Uncertain。局部 Tampered 只覆盖右侧白色衣物，其余画面是否"
            "编辑仍不确定；总体因局部篡改判 Fake。"
        ),
        "report": (
            "PROBE 0.7219 高于阈值，支持整图 AI-generated；原图树皮、草地、水面和衣物褶皱"
            "自然连续，已确认异常只在右侧白色衣物，PROBE 无法区分整帧生成与局部合成插入，"
            "整图 Uncertain；局部 Tampered，其余区域仍不确定，总体 Fake。"
        ),
        "updates": {
            "verdict": "Fake",
            "whole_image_generation": "Uncertain",
            "local_manipulation": "Tampered",
            "certainty": "High",
            "primary_evidence": ["trufor_expert", "probe_dino_expert"],
        },
        "region": {
            "bbox": [300, 760, 935, 910],
            "reason": (
                "TruFor 高响应（0.9995，高响应面积约 9.10%，可靠性均值约 0.936）集中在"
                "右侧白色衣物下缘，原图该处是衣物与树影交界；支持该区域局部编辑。"
            ),
        },
    },
    "autosplice__55310__1__q95": {
        "mode": "final",
        "provenance": PROVENANCE_REVISED,
        "reasoning": (
            "TruFor 局部分数为 0.9992，异常图高响应面积约 4.86%，峰值落在信箱上的报纸矩形；"
            "整图可靠性均值约 0.963，低可靠比例约 0.22%。原图同一位置是报纸/通知纸与木质"
            "信箱表面的交界，矩形边缘和纸面内容与周围表面不连续，支持该区域局部编辑。PROBE "
            "0.0782 低于阈值，支持整图来源为真实拍摄；局部 Tampered 只覆盖报纸矩形，总体 Fake。"
        ),
        "report": (
            "TruFor 高响应与信箱上的报纸矩形重合，高响应面积约 4.86%、可靠性均值约 0.963；"
            "原图该矩形与信箱表面不连续，支持该区域局部编辑；PROBE 0.0782 低于阈值支持"
            "整图 Real；总体 Fake。"
        ),
        "updates": {
            "verdict": "Fake",
            "whole_image_generation": "Real",
            "local_manipulation": "Tampered",
            "certainty": "High",
            "primary_evidence": ["trufor_expert", "probe_dino_expert"],
        },
        "region": {
            "bbox": [180, 300, 475, 505],
            "reason": (
                "TruFor 高响应（0.9992，面积约 4.86%，可靠性均值约 0.963）覆盖报纸矩形，"
                "原图该矩形与信箱表面不连续；支持该区域局部编辑。"
            ),
        },
    },
    "autosplice__45749__1__q95": {
        "mode": "final",
        "provenance": PROVENANCE_REVISED,
        "reasoning": (
            "TruFor 局部分数为 0.9983，异常图高响应面积约 7.50%，峰值落在企鹅身体；整图"
            "可靠性均值约 0.965，低可靠比例约 0%。原图同一位置是企鹅身体与雪地的交界，"
            "高响应覆盖企鹅主体，支持该区域局部编辑。PROBE 0.9994 高于阈值，接近饱和，"
            "支持整图 AI-generated，这是整图来源的正向证据。原图雪地、冰面和企鹅羽毛虽然"
            "看起来自然，但局部编辑覆盖了企鹅主体，画面中没有能排除整帧生成的具体结构；"
            "局部 Tampered 与整图 AI-generated 可以并存。局部 Tampered 只覆盖企鹅身体，"
            "其余雪地/背景仍不确定；总体 Fake。"
        ),
        "report": (
            "PROBE 0.9994 接近饱和，支持整图 AI-generated；TruFor 高响应覆盖企鹅身体且"
            "可靠性高，局部 Tampered，其余雪地/背景仍不确定；整图 AI-generated，总体 Fake。"
        ),
        "updates": {
            "verdict": "Fake",
            "whole_image_generation": "AI-generated",
            "local_manipulation": "Tampered",
            "certainty": "High",
            "primary_evidence": ["trufor_expert", "probe_dino_expert"],
        },
        "region": {
            "bbox": [315, 330, 730, 650],
            "reason": (
                "TruFor 高响应（0.9983，面积约 7.50%，可靠性均值约 0.965）覆盖企鹅身体，"
                "冰面和雪地无同等响应；支持该区域局部编辑。"
            ),
        },
    },
    "autosplice__69868__0__q95": {
        "mode": "final",
        "provenance": PROVENANCE_REVISED,
        "reasoning": (
            "TruFor 局部分数为 0.9952，异常图高响应面积约 18.41%，峰值落在老虎身体和水花交界；"
            "整图可靠性均值约 0.937，低可靠比例约 0.04%。原图同一位置是老虎身体、水花和"
            "背景的交界，高响应覆盖老虎主体，支持该区域局部编辑。PROBE 0.8101 高于阈值，"
            "支持整图 AI-generated，这是整图来源的正向证据。但原图可见老虎毛发、水滴、水花、"
            "岸边草叶和树林背景的自然细节，除老虎身体外水花与背景连续；已确认异常只在老虎"
            "身体，PROBE 无法区分整帧生成与真实照片中的局部合成插入，高分可能来自该区域。"
            "整图保持 Uncertain。局部 Tampered 只覆盖老虎身体区域，其余背景仍不确定；总体 Fake。"
        ),
        "report": (
            "PROBE 0.8101 支持整图 AI-generated；原图老虎毛发、水花和背景自然连续，已确认"
            "异常只在老虎身体，PROBE 无法区分整帧生成与局部合成插入，整图 Uncertain；局部"
            " Tampered，其余区域仍不确定，总体 Fake。"
        ),
        "updates": {
            "verdict": "Fake",
            "whole_image_generation": "Uncertain",
            "local_manipulation": "Tampered",
            "certainty": "Medium",
            "primary_evidence": ["trufor_expert", "probe_dino_expert"],
        },
        "region": {
            "bbox": [100, 360, 1000, 720],
            "reason": (
                "TruFor 高响应（0.9952，面积约 18.41%，可靠性均值约 0.937）覆盖老虎身体，"
                "原图轮廓与水花/背景过渡偏硬；支持该区域局部编辑。"
            ),
        },
    },
    "autosplice__48251__0__q95": {
        "mode": "final",
        "provenance": PROVENANCE_REVISED,
        "reasoning": (
            "TruFor 局部分数为 0.9934，异常图高响应面积约 30.64%，峰值落在人物头发/额头；"
            "整图可靠性均值约 0.885，低可靠比例约 0.20%。原图同一位置是头发、面部轮廓与"
            "墙面背景的交界，高响应覆盖人物头部/肩部，支持该区域局部编辑。PROBE 0.9308 "
            "高于阈值，支持整图 AI-generated，这是整图来源的正向证据。但原图可见发丝、皮肤"
            "纹理、墙面/相机和室内透视的自然细节，除头部/肩部外画面连续；已确认异常只在"
            "人物头部/肩部，PROBE 无法区分整帧生成与真实照片中的局部合成插入，高分可能来自"
            "该区域。整图保持 Uncertain。局部 Tampered 只覆盖人物头部/肩部，其余背景仍不确定；"
            "总体 Fake。"
        ),
        "report": (
            "PROBE 0.9308 支持整图 AI-generated；原图发丝、皮肤、墙面和室内透视自然连续，"
            "已确认异常只在头部/肩部，PROBE 无法区分整帧生成与局部合成插入，整图 Uncertain；"
            "局部 Tampered，其余区域仍不确定，总体 Fake。"
        ),
        "updates": {
            "verdict": "Fake",
            "whole_image_generation": "Uncertain",
            "local_manipulation": "Tampered",
            "certainty": "Medium",
            "primary_evidence": ["trufor_expert", "probe_dino_expert"],
        },
        "region": {
            "bbox": [30, 310, 1000, 730],
            "reason": (
                "TruFor 高响应（0.9934，面积约 30.64%，可靠性均值约 0.885）覆盖人物头部"
                "和肩部，原图人物边缘与墙面背景过渡偏硬；支持该区域局部编辑。"
            ),
        },
    },
    "autosplice__45914__2__q95": {
        "mode": "final",
        "provenance": PROVENANCE_REVISED,
        "reasoning": (
            "TruFor 局部分数为 0.9928，异常图高响应面积约 30.59%，峰值落在公交车车身/车窗；"
            "整图可靠性均值约 0.865，低可靠比例约 0.34%。原图同一位置是公交车车身、车窗与"
            "道路背景的交界，高响应覆盖车身，支持该区域局部编辑。PROBE 0.9899 高于阈值，"
            "接近饱和，支持整图 AI-generated，这是整图来源的正向证据。原图路面、电线杆和"
            "建筑背景虽然看起来自然，但局部编辑覆盖了公交车车身这一主体，画面中没有能排除"
            "整帧生成的具体结构；局部 Tampered 与整图 AI-generated 可以并存。局部 Tampered "
            "只覆盖公交车车身，其余道路/树木仍不确定；总体 Fake。"
        ),
        "report": (
            "PROBE 0.9899 接近饱和，支持整图 AI-generated；TruFor 高响应覆盖公交车车身"
            "且可靠性较高，局部 Tampered，其余道路/树木仍不确定；整图 AI-generated，总体 Fake。"
        ),
        "updates": {
            "verdict": "Fake",
            "whole_image_generation": "AI-generated",
            "local_manipulation": "Tampered",
            "certainty": "High",
            "primary_evidence": ["trufor_expert", "probe_dino_expert"],
        },
        "region": {
            "bbox": [200, 190, 735, 945],
            "reason": (
                "TruFor 高响应（0.9928，面积约 30.59%，可靠性均值约 0.865）覆盖公交车"
                "车身，背景道路和树木无同等响应；支持该区域局部编辑。"
            ),
        },
    },
    "autosplice__64223__2__q95": {
        "mode": "final",
        "provenance": PROVENANCE_REVISED,
        "reasoning": (
            "TruFor 局部分数为 0.9934，异常图高响应面积约 24.69%，峰值落在容器和物件区域；"
            "整图可靠性均值约 0.933，低可靠比例约 0%。原图同一位置是容器、物件与地面/落叶"
            "的交界，高响应覆盖容器内容，支持该区域局部编辑。PROBE 0.5434 仅略高于阈值，"
            "支持整图 AI-generated，但分数在阈值附近，支持力度有限。原图可见地面落叶、树枝、"
            "容器塑料和物件边缘的具体细节，除容器/物件外光影连续；已确认异常只在容器区域，"
            "PROBE 无法区分整帧生成与真实照片中的局部合成插入，边界高分也不足以单独确认整帧"
            "生成。整图保持 Uncertain。局部 Tampered 只覆盖容器/物件区域；总体 Fake。"
        ),
        "report": (
            "PROBE 0.5434 仅略高于阈值，支持整图 AI-generated 但力度有限；原图地面落叶、"
            "树枝和容器细节自然连续，已确认异常只在容器区域，PROBE 无法区分整帧生成与局部"
            "合成插入，整图 Uncertain；局部 Tampered，总体 Fake。"
        ),
        "updates": {
            "verdict": "Fake",
            "whole_image_generation": "Uncertain",
            "local_manipulation": "Tampered",
            "certainty": "Medium",
            "primary_evidence": ["trufor_expert", "probe_dino_expert"],
        },
        "region": {
            "bbox": [45, 265, 930, 755],
            "reason": (
                "TruFor 高响应（0.9934，面积约 24.69%，可靠性均值约 0.933）覆盖容器和"
                "物件区域，原图该内容块与地面/落叶过渡较硬；支持该区域局部编辑。"
            ),
        },
    },
    "autosplice__72548__1__q95": {
        "mode": "final",
        "provenance": PROVENANCE_REVISED,
        "reasoning": (
            "TruFor 局部分数为 0.9942，异常图高响应面积约 15.60%，峰值落在舞者身体/腿部；"
            "整图可靠性均值约 0.830，低可靠比例约 1.26%。原图同一位置是舞者身体与舞台背景"
            "的交界，高响应沿身体分布，支持该区域局部编辑。PROBE 0.8643 高于阈值，支持整图 "
            "AI-generated，这是整图来源的正向证据。但原图可见舞者身体轮廓、舞台地面纹理和"
            "背景光斑的自然细节，除舞者身体外舞台背景连续；已确认异常只在舞者身体区域，"
            "PROBE 无法区分整帧生成与真实照片中的局部合成插入，高分可能来自该区域。整图"
            "保持 Uncertain。局部 Tampered 只覆盖舞者身体区域；总体 Fake。"
        ),
        "report": (
            "PROBE 0.8643 支持整图 AI-generated；原图舞者轮廓、舞台地面和背景光斑自然连续，"
            "已确认异常只在舞者身体，PROBE 无法区分整帧生成与局部合成插入，整图 Uncertain；"
            "局部范围较宽，其余区域仍不确定，总体 Fake。"
        ),
        "updates": {
            "verdict": "Fake",
            "whole_image_generation": "Uncertain",
            "local_manipulation": "Tampered",
            "certainty": "Medium",
            "primary_evidence": ["trufor_expert", "probe_dino_expert"],
        },
        "region": {
            "bbox": [60, 100, 950, 620],
            "reason": (
                "TruFor 高响应（0.9942，面积约 15.60%，可靠性均值约 0.830）沿舞者身体"
                "分布，原图身体与舞台背景过渡较硬；支持该区域局部编辑。"
            ),
        },
    },
    "autosplice__40745__1__q95": {
        "mode": "final",
        "provenance": PROVENANCE_REVISED,
        "reasoning": (
            "TruFor 局部分数为 0.8647，异常图高响应面积约 3.23%，但初始请求框"
            " [40,40,300,235] 只落在牌组左上方小片区域，覆盖不了整块牌组；整图可靠性均值约"
            " 0.938，低可靠比例约 1.11%。PIM 复核同区域的高响应面积约 38.89%、峰值 0.996，"
            "热区覆盖整块标志组（圆形箭头牌、菱形牌和空白横牌），原图该处是牌面与天空/立柱"
            "的交界。两种局部证据在同一牌组区域重合，足以确认该牌组区域存在编辑。PROBE "
            "0.9988 高于阈值，接近饱和，支持整图 AI-generated，这是整图来源的正向证据；"
            "原图金属立柱、支架、电线和蓝色天空渐变虽然看起来自然，但局部编辑覆盖了画面"
            "主要可疑内容，画面中没有能排除整帧生成的具体结构。局部 Tampered 与整图 "
            "AI-generated 可以并存；空白横牌的具体来源及其余区域仍不确定。总体 Fake。"
        ),
        "report": (
            "PROBE 0.9988 接近饱和，支持整图 AI-generated；TruFor 在圆形箭头牌有高响应，"
            "PIM 同区热图覆盖整块标志组，局部确认牌组区域 Tampered，空白横牌具体来源和"
            "其余画面仍不确定；整图 AI-generated，总体 Fake。"
        ),
        "updates": {
            "verdict": "Fake",
            "whole_image_generation": "AI-generated",
            "local_manipulation": "Tampered",
            "certainty": "Medium",
            "primary_evidence": ["trufor_expert", "pim_expert", "probe_dino_expert"],
        },
        "region": {
            "bbox": [91, 141, 821, 961],
            "reason": (
                "TruFor 高响应落在圆形箭头牌（面积约 3.23%）；PIM 高响应面积约 38.89%、"
                "峰值 0.996，热区覆盖整块标志组；原图牌面与天空/立柱边界对齐，支持该牌组"
                "区域局部编辑，但不把整图视为拼接。"
            ),
        },
    },
    "autosplice__48152__0__q95": {
        "mode": "final",
        "provenance": PROVENANCE_REVISED,
        "reasoning": (
            "TruFor 局部分数为 0.9811，异常图高响应面积约 2.82%，峰值落在小船船体和红色"
            "物件附近；整图可靠性均值约 0.956，低可靠比例约 0.30%。原图同一位置是船体、"
            "船内物件与水面的交界，高响应覆盖船体，支持该区域局部编辑。PROBE 0.0126 低于"
            "阈值，支持整图来源为真实拍摄；局部 Tampered 只覆盖船体区域，总体 Fake。"
        ),
        "report": (
            "TruFor 高响应精确落在船体且可靠性高；原图船体/船内物件与水线关系略不自然，"
            "支持该区域局部篡改；PROBE 0.0126 低于阈值支持整图 Real；总体 Fake。"
        ),
        "updates": {
            "verdict": "Fake",
            "whole_image_generation": "Real",
            "local_manipulation": "Tampered",
            "certainty": "High",
            "primary_evidence": ["trufor_expert", "probe_dino_expert"],
        },
        "region": {
            "bbox": [110, 230, 240, 385],
            "reason": (
                "TruFor 高响应（0.9811，面积约 2.82%，可靠性均值约 0.956）精确落在船体，"
                "原图船体轮廓/船内物件与水线关系略不自然；支持该区域局部编辑。"
            ),
        },
    },
    "autosplice__56646__0__q95": {
        "mode": "final",
        "provenance": PROVENANCE_REVISED,
        "reasoning": (
            "TruFor 局部分数为 0.3470，低于阈值；异常图在眼镜/面部有局部高响应，高响应"
            "面积约 28.46%，但整图可靠性均值约 0.780、低可靠比例约 22.13%，单独不足以"
            "支持 Tampered。PIM 同区复核的峰值 0.996、高响应面积约 45.96%，热区覆盖头部/"
            "头发，原图头发与脸颊边界过渡不连续；局部证据足以确认头部区域"
            "存在编辑，但 TruFor 的低可靠比例较高，定位只限头部。PROBE 0.9963 高于阈值，"
            "接近饱和，支持整图 AI-generated，这是整图来源的正向证据；局部编辑覆盖头部"
            "主体，剩余灰色背景和肩部不足以构成整帧来源的具体反证。局部 Tampered 与整图"
            " AI-generated 可以并存；定位只限头部，总体 Fake。"
        ),
        "report": (
            "PROBE 0.9963 接近饱和，支持整图 AI-generated；TruFor 在面部/头发有低可靠"
            "高响应，PIM 同区覆盖大部分头部，局部 Tampered 但定位只限头部；整图 AI-generated，"
            "总体 Fake。"
        ),
        "updates": {
            "verdict": "Fake",
            "whole_image_generation": "AI-generated",
            "local_manipulation": "Tampered",
            "certainty": "Medium",
            "primary_evidence": ["pim_expert", "trufor_expert", "probe_dino_expert"],
        },
        "region": {
            "bbox": [10, 70, 250, 370],
            "reason": (
                "TruFor 在面部/头发有低可靠高响应，PIM 同区域峰值 0.996、高响应面积约"
                " 45.96%，覆盖大部分头部；原图头发/脸颊边界过渡不连续，支持该头部区域"
                "局部编辑；TruFor 低可靠比例约 22%，定位仅限头部。"
            ),
        },
    },
    "autosplice__71090__1__q95": {
        "mode": "final",
        "provenance": PROVENANCE_REVISED,
        "reasoning": (
            "TruFor 局部分数为 0.9804，异常图高响应面积约 59.85%，峰值落在篷布主体/车头"
            "附近；整图可靠性均值约 0.936，低可靠比例约 0%。原图同一位置是篷布边缘、褶皱"
            "与车体/车轮的交界，高响应覆盖篷布主体并延伸到车头，支持该区域局部编辑。PIM "
            "未调用；整图来源未测，保持 Uncertain。局部 Tampered 只覆盖篷布/车体区域，"
            "总体 Fake。"
        ),
        "report": (
            "篷布主体及上方背景有高覆盖、高可靠的 TruFor 高响应，支持该区域局部篡改；"
            "PIM 未调用；整图来源未测，保持 Uncertain；总体 Fake。"
        ),
        "updates": {
            "verdict": "Fake",
            "whole_image_generation": "Uncertain",
            "local_manipulation": "Tampered",
            "certainty": "High",
            "primary_evidence": ["trufor_expert"],
        },
        "region": {
            "bbox": [0, 0, 992, 742],
            "reason": (
                "TruFor 高响应（0.9804，面积约 59.85%，可靠性均值约 0.936）覆盖篷布主体"
                "并延伸至上方背景，高响应与篷布边缘/褶皱对齐；支持该区域局部编辑。"
            ),
        },
    },

    # --------------------------------------------------------------- counter
    "autosplice__51186__authentic__q95": {
        "mode": "final",
        "provenance": PROVENANCE_REVISED,
        "reasoning": (
            "TruFor 局部分数为 0.9723，异常图高响应面积约 4.29%，峰值落在投递裁剪的右缘"
            "（归一化 [208,982]）；整图可靠性均值约 0.935，低可靠比例约 0%。原图画面内的"
            "乌鸦、草地、水面和远景没有对应的高响应，右缘高响应贴着裁剪边界，不能写成"
            "内容编辑边界。PROBE 0.0008 低于阈值，支持整图 Real；局部按 Not tampered，"
            "总体 Real，certainty Medium（右缘响应仍是未覆盖的边界疑点）。"
        ),
        "report": (
            "实际投递的裁剪内，TruFor 峰值贴着裁剪右缘，乌鸦、草地和水面没有对应高响应；"
            "这是裁剪边界而非编辑边界。PROBE 0.0008 低分支持整图 Real；局部 Not tampered，"
            "总体 Real，certainty Medium。"
        ),
        "updates": {
            "verdict": "Real",
            "whole_image_generation": "Real",
            "local_manipulation": "Not tampered",
            "certainty": "Medium",
            "primary_evidence": ["trufor_expert", "probe_dino_expert"],
        },
        "region": None,
    },
    "autosplice__65547__authentic__q95": {
        "mode": "final",
        "provenance": PROVENANCE_REVISED,
        "reasoning": (
            "TruFor 局部分数为 0.8972，异常图高响应面积约 17.82%，峰值落在肩部/衣领；"
            "整图可靠性均值约 0.796，低可靠比例约 0.52%。原图同一位置是衣物褶皱、肩线与"
            "墙面背景的交界，高响应可以落在这些真实结构上，但可靠性只算中等，且没有清楚的"
            "内容替换边界。PROBE 0.0372 低于阈值，支持整图 Real；局部保留 Uncertain，"
            "总体 Uncertain，certainty 为 null。"
        ),
        "report": (
            "PROBE 0.0372 低分支持整图 Real；TruFor 在肩部/衣领的高响应（面积约 17.82%，"
            "可靠性均值约 0.796）只能算候选，原图该处是衣物褶皱和墙面交界，缺少内容替换"
            "证据，局部 Uncertain；总体 Uncertain。"
        ),
        "updates": {
            "verdict": "Uncertain",
            "whole_image_generation": "Real",
            "local_manipulation": "Uncertain",
            "certainty": None,
            "primary_evidence": ["trufor_expert", "probe_dino_expert"],
        },
        "region": {
            "bbox": [470, 320, 1000, 1000],
            "reason": (
                "TruFor 高响应（0.8972，面积约 17.82%，可靠性均值约 0.796）在肩部/衣领，"
                "原图该处是衣物褶皱、肩线与墙面交界；缺少内容层面的替换边界。"
            ),
        },
    },
    "autosplice__40323__authentic__q95": {
        "mode": "final",
        "provenance": PROVENANCE_REVISED,
        "reasoning": (
            "TruFor 局部分数为 0.5522，异常图高响应面积约 24.82%，峰值落在画面右缘；"
            "整图可靠性均值约 0.852，低可靠比例约 11.48%。PIM 同区复核峰值 0.859、高响应"
            "面积约 26.66%，主要在警示牌文字/牌面附近，但没有形成连贯的编辑区。原图的警示牌"
            "文字、牌面边框和画面右缘都是真实结构，高响应可由这些文字边缘和裁剪边界解释。"
            "PROBE 0.0059 低于阈值，支持整图 Real；局部按 Not tampered，总体 Real，"
            "certainty Medium（右缘和牌面响应仍属边界疑点）。"
        ),
        "report": (
            "PROBE 0.0059 低分支持整图 Real；TruFor 峰值在画面右缘、部分响应落在警示牌"
            "文字/边框（可靠性均值约 0.852，低可靠约 11.48%），PIM 峰值 0.859 但未补出"
            "连贯编辑区；这些是真实文字和边界结构，局部 Not tampered，总体 Real。"
        ),
        "updates": {
            "verdict": "Real",
            "whole_image_generation": "Real",
            "local_manipulation": "Not tampered",
            "certainty": "Medium",
            "primary_evidence": ["trufor_expert", "pim_expert", "probe_dino_expert"],
        },
        "region": None,
    },
    "autosplice__60480__authentic__q95": {
        "mode": "final",
        "provenance": PROVENANCE_REVISED,
        "reasoning": (
            "TruFor 局部分数为 0.4482，低于阈值；异常图高响应面积约 4.80%，峰值落在画面"
            "右缘的草地/裁剪边界；整图可靠性均值约 0.932，低可靠比例约 0%。原图右侧是草地"
            "和画面边界，高响应贴着边缘，狒狒身体和周围草地没有对应的内容替换边界。PROBE "
            "0.2321 低于阈值，支持整图 Real；局部按 Not tampered，总体 Real，certainty High。"
        ),
        "report": (
            "整图来源支持真实拍摄；TruFor 低于阈值，右缘高响应（面积约 4.80%，可靠性均值"
            "约 0.932）贴着草地/裁剪边界，狒狒身体没有内容替换证据；局部 Not tampered，"
            "总体 Real。"
        ),
        "updates": {
            "verdict": "Real",
            "whole_image_generation": "Real",
            "local_manipulation": "Not tampered",
            "certainty": "High",
            "primary_evidence": ["trufor_expert", "probe_dino_expert"],
        },
        "region": None,
    },
    "autosplice__41158__authentic__q95": {
        "mode": "final",
        "provenance": PROVENANCE_REVISED,
        "reasoning": (
            "TruFor 局部分数为 0.1228，远低于阈值；异常图高响应面积只有约 0.24%，峰值"
            " 0.583 落在鼻翼/上唇轮廓，整图可靠性均值约 0.933，低可靠比例约 0%。原图该处"
            "是真实的鼻翼、上唇和胡须边缘，响应很弱，不能支持局部编辑。PROBE 0.9758 高于"
            "阈值，支持整图 AI-generated，这是整图来源的正向证据。但原图可见皮肤纹理、胡须、"
            "红色衣料和背景的具体细节，明暗与透视连续；TruFor 也未发现局部替换边界，鼻翼/"
            "上唇弱响应可由真实面部轮廓解释。高分与这些具体视觉反证冲突，无法仅凭该分数确认"
            "整帧生成，整图保持 Uncertain。局部 Not tampered，总体 Uncertain。"
        ),
        "report": (
            "PROBE 0.9758 支持整图 AI-generated；原图皮肤、胡须、红色衣料和背景细节自然"
            "连续，TruFor 0.1228 未发现局部编辑，高分与具体视觉反证冲突，整图 Uncertain；"
            "局部 Not tampered，总体 Uncertain。"
        ),
        "updates": {
            "verdict": "Uncertain",
            "whole_image_generation": "Uncertain",
            "local_manipulation": "Not tampered",
            "certainty": None,
            "primary_evidence": ["trufor_expert", "probe_dino_expert"],
        },
        "region": None,
    },
    "autosplice__45713__authentic__q95": {
        "mode": "final",
        "provenance": PROVENANCE_REVISED,
        "reasoning": (
            "TruFor 局部分数为 0.5359，仅略高于阈值；异常图高响应面积约 12.78%，峰值落在"
            "左眼/脸颊，整图可靠性均值约 0.850，低可靠比例约 9.33%。原图同一位置有百叶窗"
            "竖条阴影和面部轮廓，高响应与这些真实结构重合。PIM 同区复核峰值 0.616、高响应"
            "面积约 0.11%，没有补出连贯编辑区。PROBE 0.1516 低于阈值，支持整图 Real；"
            "局部按 Not tampered，总体 Real，certainty Medium。"
        ),
        "report": (
            "整图来源低分支持真实拍摄；TruFor 0.5359 仅略高于阈值，左眼/脸颊响应与百叶窗"
            "竖条阴影和面部轮廓重合，PIM 峰值 0.616、面积约 0.11% 未补出编辑区；局部 "
            "Not tampered，总体 Real。"
        ),
        "updates": {
            "verdict": "Real",
            "whole_image_generation": "Real",
            "local_manipulation": "Not tampered",
            "certainty": "Medium",
            "primary_evidence": ["trufor_expert", "pim_expert", "probe_dino_expert"],
        },
        "region": None,
    },
    "autosplice__67006__authentic__q95": {
        "mode": "final",
        "provenance": PROVENANCE_REVISED,
        "reasoning": (
            "PROBE 0.5527 仅略高于阈值，支持整图 AI-generated，但分数在阈值附近，支持"
            "力度有限。TruFor 局部分数为 0.4281，低于阈值；异常图高响应面积约 1.51%，峰值"
            " 0.812 落在右眼/眼镜框附近，整图可靠性均值约 0.935，低可靠比例约 0%。原图"
            "同一位置是金属眼镜框、镜片边缘、眉骨和帽檐下方阴影，这些都是真实肖像的细结构；"
            "局部响应可由此解释，没有内容替换边界。原图还可见老照片的相纸纹理、皮肤/帽檐"
            "细节和灰色背景，这些具体视觉反证与边界高分冲突。局部按 Not tampered；整图"
            "保持 Uncertain。总体 Uncertain，certainty 为 null。"
        ),
        "report": (
            "PROBE 0.5527 仅略高于阈值，支持整图 AI-generated 但力度有限；原图老照片的"
            "相纸纹理、帽檐/眼镜/皮肤和灰色背景自然，TruFor 局部响应可由眼镜框/帽檐阴影"
            "解释，局部 Not tampered；整图 Uncertain，总体 Uncertain。"
        ),
        "updates": {
            "verdict": "Uncertain",
            "whole_image_generation": "Uncertain",
            "local_manipulation": "Not tampered",
            "certainty": None,
            "primary_evidence": ["trufor_expert", "probe_dino_expert"],
        },
        "region": None,
    },
    "genimage__Real__96d68646-b0a2-450e-ac0a-a5a1b58aa6c8__q95": {
        "mode": "final",
        "provenance": PROVENANCE_REVISED,
        "reasoning": (
            "TruFor 局部分数为 0.0995，远低于阈值；异常图高响应面积约 0.68%，峰值 0.581"
            "落在球体上缘，整图可靠性均值约 0.956，低可靠比例约 0%。原图同一位置是球体"
            "上缘的高光、网格纹理汇聚处，属于正常几何/光照结构，不是内容替换边界。PROBE "
            "0.0166 低于阈值，支持整图 Real；局部 Not tampered，总体 Real，certainty High。"
        ),
        "report": (
            "PROBE 与 TruFor 均低于阈值；球体上缘的小响应（面积约 0.68%）属正常高光和"
            "网格纹理，原图内容连续，局部 Not tampered，总体 Real。"
        ),
        "updates": {
            "verdict": "Real",
            "whole_image_generation": "Real",
            "local_manipulation": "Not tampered",
            "certainty": "High",
            "primary_evidence": ["trufor_expert", "probe_dino_expert"],
        },
        "region": None,
    },
    "genimage__Real__b3cfabea-3cae-414b-a9e7-37f421542552__q95": {
        "mode": "final",
        "provenance": PROVENANCE_REVISED,
        "reasoning": (
            "TruFor 局部分数为 0.4589，低于阈值；异常图高响应面积约 4.32%，峰值 0.987"
            "落在左侧瀑布水流与岩石的交界，整图可靠性均值约 0.915，低可靠比例约 2.38%。"
            "原图同一位置是真实的水流边缘、岩石纹理和裁剪边界，响应可以由此解释，没有"
            "内容替换边界。PROBE 0.0017 低于阈值，支持整图 Real；局部 Not tampered，"
            "总体 Real，certainty High。"
        ),
        "report": (
            "TruFor 低于阈值，左侧瀑布/岩石边缘的响应（面积约 4.32%，峰值 0.987）可由"
            "真实水流和岩石纹理解释；PROBE 0.0017 支持整图 Real，局部 Not tampered，"
            "总体 Real。"
        ),
        "updates": {
            "verdict": "Real",
            "whole_image_generation": "Real",
            "local_manipulation": "Not tampered",
            "certainty": "High",
            "primary_evidence": ["trufor_expert", "probe_dino_expert"],
        },
        "region": None,
    },
    "genimage__Real__e4ce4d06-00f7-456f-a17e-6049516d9668__q95": {
        "mode": "final",
        "provenance": PROVENANCE_REVISED,
        "reasoning": (
            "TruFor 局部分数为 0.3959，低于阈值；异常图高响应面积约 25.83%，范围虽宽，但"
            "整图可靠性均值只有约 0.703、低可靠比例约 22.39%，峰值 0.922 落在狐猴右眼/"
            "眉部与毛发纹理，没有清楚的内容替换边界。PROBE 0.00012 低于阈值，支持整图 "
            "Real；局部按 Not tampered，总体 Real，certainty Medium（宽响应可靠性低，"
            "保留为弱候选）。"
        ),
        "report": (
            "PROBE 0.00012 低分支持整图 Real；TruFor 低于阈值，狐猴眼部/毛发的宽响应"
            "（面积约 25.83%，可靠性均值约 0.703、低可靠约 22.39%）可靠性低且无内容边界，"
            "局部 Not tampered，总体 Real。"
        ),
        "updates": {
            "verdict": "Real",
            "whole_image_generation": "Real",
            "local_manipulation": "Not tampered",
            "certainty": "Medium",
            "primary_evidence": ["trufor_expert", "probe_dino_expert"],
        },
        "region": None,
    },
    "autosplice__44608__authentic__q95": {
        "mode": "final",
        "provenance": PROVENANCE_REVISED,
        "reasoning": (
            "TruFor 局部分数为 0.3202，低于阈值；异常图高响应面积约 2.02%，峰值 0.931"
            "落在画面右下角天空/裁剪边界，而不是无人机主体；整图可靠性均值约 0.939，低"
            "可靠比例约 0%。原图无人机边缘和天空是正常结构与裁剪边界，没有内容替换证据。"
            "PROBE 0.2795 低于阈值，支持整图 Real；局部 Not tampered，总体 Real，"
            "certainty High。"
        ),
        "report": (
            "整图来源支持真实拍摄；TruFor 0.3202 低于阈值，峰值在画面右下角天空/裁剪"
            "边界而非无人机主体，响应可由真实边缘解释；局部 Not tampered，总体 Real。"
        ),
        "updates": {
            "verdict": "Real",
            "whole_image_generation": "Real",
            "local_manipulation": "Not tampered",
            "certainty": "High",
            "primary_evidence": ["trufor_expert", "probe_dino_expert"],
        },
        "region": None,
    },
    "autosplice__57332__authentic__q95": {
        "mode": "final",
        "provenance": PROVENANCE_REVISED,
        "reasoning": (
            "TruFor 局部分数为 0.6269，高于阈值；异常图高响应面积只有约 0.34%，峰值"
            " 0.985 落在整图底边的背带/布料与裁剪边界，整图可靠性均值约 0.964，低可靠"
            "比例约 0%。原图底边是帆布背带、金属件和画面边界，高响应贴着边缘，不是内容区"
            "内部的编辑边界。PROBE 0.4577 低于阈值，支持整图 Real；局部 Not tampered，"
            "总体 Real，certainty Medium。"
        ),
        "report": (
            "TruFor 0.6269 虽高于阈值，但高响应面积仅约 0.34%，峰值贴着整图底边的背带/"
            "裁剪边界；PROBE 0.4577 低于阈值支持整图 Real，局部 Not tampered，总体 Real。"
        ),
        "updates": {
            "verdict": "Real",
            "whole_image_generation": "Real",
            "local_manipulation": "Not tampered",
            "certainty": "Medium",
            "primary_evidence": ["trufor_expert", "probe_dino_expert"],
        },
        "region": None,
    },

    # ------------------------------------------------------------- ambiguous
    "autosplice__45883__1__q95": {
        "mode": "final",
        "provenance": PROVENANCE_REVISED,
        "reasoning": (
            "TruFor 局部分数为 0.4420，低于阈值；异常图高响应面积约 7.05%，峰值在颈/肩"
            "附近，整图可靠性均值约 0.831，低可靠比例约 5.8%。PIM 同区复核峰值 0.996、"
            "高响应面积约 24.35%，但没有和原图衣领/肩部边界形成一致覆盖，不能确认局部编辑。"
            "PROBE 0.9802 高于阈值，支持整图 AI-generated，这是整图来源的正向证据。但原图"
            "可见舞台灯光、皮肤/头发、麦克风和衣料的具体细节，明暗与透视连续；TruFor 与 "
            "PIM 都没有形成一致的局部编辑边界。高分与这些具体视觉反证冲突，整图保持 "
            "Uncertain。局部 Uncertain，总体 Uncertain。"
        ),
        "report": (
            "PROBE 0.9802 支持整图 AI-generated；原图舞台灯光、皮肤/头发、麦克风和衣料"
            "细节自然连续，TruFor/PIM 未形成一致局部编辑边界，高分与具体视觉反证冲突，"
            "整图 Uncertain；局部 Uncertain，总体 Uncertain。"
        ),
        "updates": {
            "verdict": "Uncertain",
            "whole_image_generation": "Uncertain",
            "local_manipulation": "Uncertain",
            "certainty": None,
            "primary_evidence": ["trufor_expert", "pim_expert", "probe_dino_expert"],
        },
        "region": None,
    },
    "autosplice__52769__authentic__q95": {
        "mode": "final",
        "provenance": PROVENANCE_REVISED,
        "reasoning": (
            "TruFor 局部分数为 0.5810，仅略高于阈值；异常图高响应面积约 11.66%，峰值"
            " 0.921 落在面部/眼镜附近，整图可靠性均值约 0.873，低可靠比例约 9.23%。原图"
            "同一位置有眼镜框、面部轮廓和背景边界，高响应所在区域可靠性偏低，不能据此"
            "写成 Tampered。PROBE 0.0937 低于阈值，支持整图 Real；局部保留 Uncertain，"
            "总体 Uncertain，certainty 为 null。"
        ),
        "report": (
            "PROBE 0.0937 低分支持整图 Real；TruFor 0.5810 仅略高于阈值，面部/眼镜响应"
            "所在区域可靠性偏低（低可靠约 9.23%），不能据此写 Tampered，局部保留 Uncertain；"
            "总体 Uncertain。"
        ),
        "updates": {
            "verdict": "Uncertain",
            "whole_image_generation": "Real",
            "local_manipulation": "Uncertain",
            "certainty": None,
            "primary_evidence": ["trufor_expert", "probe_dino_expert"],
        },
        "region": {
            "bbox": [52, 273, 465, 672],
            "reason": (
                "TruFor 面部高响应（0.5810，面积约 11.66%，可靠性均值约 0.873、低可靠"
                "约 9.23%）落在眼镜框/面部轮廓附近，可靠性不足，不能作为篡改证据。"
            ),
        },
    },
    "autosplice__70684__authentic__q95": {
        "mode": "final",
        "provenance": PROVENANCE_REVISED,
        "reasoning": (
            "TruFor 局部分数为 0.5883，仅略高于阈值；异常图全局峰值 0.933 在画面右缘，"
            "北极熊身体只有小范围响应（整图高响应面积约 3.19%），整图可靠性均值约 0.948，"
            "低可靠比例约 1.39%。原图熊身与雪地过渡自然，身体区域没有清楚的内容替换边界；"
            "不能把右缘峰值或熊身弱响应写成编辑证据。PROBE 0.0022 低于阈值，支持整图 "
            "Real；局部保留 Uncertain，总体 Uncertain，certainty 为 null。"
        ),
        "report": (
            "PROBE 0.0022 低分支持整图 Real；TruFor 全局峰值在画面右缘，北极熊身体只有"
            "小范围响应（面积约 3.19%，可靠性均值约 0.948）且缺少内容边界，局部 Uncertain；"
            "总体 Uncertain。"
        ),
        "updates": {
            "verdict": "Uncertain",
            "whole_image_generation": "Real",
            "local_manipulation": "Uncertain",
            "certainty": None,
            "primary_evidence": ["trufor_expert", "probe_dino_expert"],
        },
        "region": {
            "bbox": [461, 541, 719, 754],
            "reason": (
                "TruFor 全局峰值在画面右缘，北极熊身体只有小范围响应（整图面积约 3.19%，"
                "可靠性均值约 0.948）；熊身与雪地过渡自然，缺少内容替换边界。"
            ),
        },
    },
    "autosplice__55107__0__q95": {
        "mode": "final",
        "provenance": PROVENANCE_REVISED,
        "reasoning": (
            "TruFor 局部分数为 0.2912，低于阈值；异常图高响应面积约 5.36%，峰值在玩具熊"
            "头部/耳朵附近，整图可靠性均值约 0.824，低可靠比例约 6.20%。PIM 同区复核峰值"
            " 0.980、高响应面积约 9.47%，主要落在头部和背心局部，没有覆盖背心主体/下缘的"
            "完整边界。原图背心、口袋、肩带和下缘都是真实结构，现有局部证据不足以确认某块"
            "被编辑。整图来源未测，保持 Uncertain；局部 Uncertain，总体 Uncertain。"
        ),
        "report": (
            "玩具熊头部/背心局部有 TruFor/PIM 高响应，但覆盖不到背心主体/下缘的完整边界，"
            "原图背心、口袋和肩带仍可由真实结构解释；局部 Uncertain；整图来源未测，总体"
            " Uncertain。"
        ),
        "updates": {
            "verdict": "Uncertain",
            "whole_image_generation": "Uncertain",
            "local_manipulation": "Uncertain",
            "certainty": None,
            "primary_evidence": ["trufor_expert", "pim_expert"],
        },
        "region": {
            "bbox": [0, 0, 997, 988],
            "reason": (
                "TruFor 峰值在玩具熊头部/耳朵，PIM 高响应面积约 9.47%，两者都只覆盖头部/"
                "背心局部，背心主体/下缘未被完整覆盖。"
            ),
        },
    },

    # Real PIM calls: only TruFor has been received at this turn, PIM is still
    # callable.  Wording is tied to the actual TruFor score/coverage.
    "autosplice__60430__1__q95": {
        "mode": "call_pim",
        "provenance": PROVENANCE_CALL,
        "call_text": (
            "<planning>\n"
            "Suspected Region: [466, 0, 997, 984]\n"
            "Visual Observation: TruFor 的异常响应主要在右手腕/手表附近，高响应面积约 3.67%，"
            "整图可靠性均值约 0.911、低可靠比例约 1.84%；手掌、报纸边缘和前臂没有同等响应。\n"
            "Suspected Anomalies: 这些未覆盖区域是报纸、手部和人物前臂的边界，会影响局部"
            "判断；当前只有 TruFor 已测量，PIM 尚未调用。\n"
            "Tool Target & Hypothesis: <call_pim></call_pim> —— 补测同一区域热图，核对"
            "手腕响应是否延伸到报纸/手部边界。\n"
            "</planning>\n<call_pim></call_pim>"
        ),
    },
    "autosplice__68120__2__q95": {
        "mode": "call_pim",
        "provenance": PROVENANCE_CALL,
        "call_text": (
            "<planning>\n"
            "Suspected Region: [0, 48, 988, 989]\n"
            "Visual Observation: TruFor 高响应集中在面部/头部，高响应面积约 7.98%，整图"
            "可靠性均值约 0.773、低可靠比例约 4.00%；肩部、躯干和手臂只有弱响应。\n"
            "Suspected Anomalies: 面部/头部与肩部、躯干、手臂的边界没有被同等级覆盖；"
            "当前只有 TruFor 已测量，PIM 尚未调用。\n"
            "Tool Target & Hypothesis: <call_pim></call_pim> —— 补测同一区域热图，核对"
            "面部响应是否延伸到肩部/躯干边界。\n"
            "</planning>\n<call_pim></call_pim>"
        ),
    },
    "autosplice__62150__1__q95": {
        "mode": "call_pim",
        "provenance": PROVENANCE_CALL,
        "call_text": (
            "<planning>\n"
            "Suspected Region: [3, 39, 752, 992]\n"
            "Visual Observation: TruFor 高响应集中在头部/面部，高响应面积约 8.64%，整图"
            "可靠性均值约 0.856、低可靠比例约 0.48%；肩臂和躯干边缘没有同等级响应。\n"
            "Suspected Anomalies: 头部/面部与肩臂、躯干边缘的边界未被覆盖；当前只有 "
            "TruFor 已测量，PIM 尚未调用。\n"
            "Tool Target & Hypothesis: <call_pim></call_pim> —— 补测同一区域热图，核对"
            "头部响应是否延伸到肩臂/躯干边界。\n"
            "</planning>\n<call_pim></call_pim>"
        ),
    },
    "autosplice__56257__2__q95": {
        "mode": "call_pim",
        "provenance": PROVENANCE_CALL,
        "call_text": (
            "<planning>\n"
            "Suspected Region: [94, 83, 957, 972]\n"
            "Visual Observation: TruFor 的高响应主要在蛛身和右腿根部，高响应面积约 4.75%，"
            "整图可靠性均值约 0.805、低可靠比例约 3.13%；长腿外缘和纸面接触处没有同等响应。\n"
            "Suspected Anomalies: 未覆盖的长腿外缘/纸面接触处会影响是否整只蜘蛛为编辑内容；"
            "当前只有 TruFor 已测量，PIM 尚未调用。\n"
            "Tool Target & Hypothesis: <call_pim></call_pim> —— 补测同一区域热图，核对"
            "蛛身响应是否延伸到长腿/纸面边界。\n"
            "</planning>\n<call_pim></call_pim>"
        ),
    },
    "autosplice__73185__1__q95": {
        "mode": "call_pim",
        "provenance": PROVENANCE_CALL,
        "call_text": (
            "<planning>\n"
            "Suspected Region: [50, 0, 882, 992]\n"
            "Visual Observation: TruFor 的高响应集中在胸口/前臂一小块，高响应面积约 3.38%，"
            "整图可靠性均值约 0.945、低可靠比例约 0.62%；脸和手臂外缘没有同等响应。\n"
            "Suspected Anomalies: 未覆盖的脸/手臂外缘会影响局部判断；当前只有 TruFor 已"
            "测量，PIM 尚未调用。\n"
            "Tool Target & Hypothesis: <call_pim></call_pim> —— 补测同一区域热图，核对"
            "胸口/前臂响应是否延伸到脸和手臂边界。\n"
            "</planning>\n<call_pim></call_pim>"
        ),
    },
    "autosplice__49342__0__q95": {
        "mode": "call_pim",
        "provenance": PROVENANCE_CALL,
        "call_text": (
            "<planning>\n"
            "Suspected Region: [194, 0, 961, 988]\n"
            "Visual Observation: TruFor 的高响应在面部/颈部局部，高响应面积约 9.00%，整图"
            "可靠性均值约 0.872、低可靠比例约 0.70%；头顶和肩部没有同等响应。\n"
            "Suspected Anomalies: 未覆盖的头顶/肩部会影响局部判断；当前只有 TruFor 已测量，"
            "PIM 尚未调用。\n"
            "Tool Target & Hypothesis: <call_pim></call_pim> —— 补测同一区域热图，核对"
            "面部/颈部响应是否延伸到头顶和肩部。\n"
            "</planning>\n<call_pim></call_pim>"
        ),
    },
}

# Overall-truth supervision for the new schema.  The model text never writes
# whole_image_generation; the controller fills it from the overall verdict.
# Each note is used in reasoning and as the concise report's second clause.
FINAL_OVERALL_NOTES = {
    # strong local Tampered: overall Fake; PROBE is additional overall evidence
    "autosplice__54029__1__q95": "PROBE 0.7219 高于阈值，支持总体 Fake；局部 Tampered 已足以支持总体 Fake。",
    "autosplice__55310__1__q95": "PROBE 0.0782 低于阈值，支持总体 Real；但局部 Tampered 直接要求总体 Fake，总体 Fake。",
    "autosplice__45749__1__q95": "PROBE 0.9994 高于阈值，支持总体 Fake；局部 Tampered 已足以支持总体 Fake。",
    "autosplice__69868__0__q95": "PROBE 0.8101 高于阈值，支持总体 Fake；局部 Tampered 已足以支持总体 Fake。",
    "autosplice__48251__0__q95": "PROBE 0.9308 高于阈值，支持总体 Fake；局部 Tampered 已足以支持总体 Fake。",
    "autosplice__45914__2__q95": "PROBE 0.9899 高于阈值，支持总体 Fake；局部 Tampered 已足以支持总体 Fake。",
    "autosplice__64223__2__q95": "PROBE 0.5434 略高于阈值，支持总体 Fake；局部 Tampered 已足以支持总体 Fake。",
    "autosplice__72548__1__q95": "PROBE 0.8643 高于阈值，支持总体 Fake；局部 Tampered 已足以支持总体 Fake。",
    "autosplice__40745__1__q95": "PROBE 0.9988 高于阈值，支持总体 Fake；局部牌组区域 Tampered 已足以支持总体 Fake。",
    "autosplice__48152__0__q95": "PROBE 0.0126 低于阈值，支持总体 Real；但局部 Tampered 直接要求总体 Fake，总体 Fake。",
    "autosplice__56646__0__q95": "PROBE 0.9963 高于阈值，支持总体 Fake；局部头部 Tampered 已足以支持总体 Fake。",
    "autosplice__71090__1__q95": "PROBE 未测量；局部 Tampered 直接要求总体 Fake。",
    # counter / ambiguous final: overall Real or Uncertain from local + whole evidence
    "autosplice__51186__authentic__q95": "PROBE 0.0008 低于阈值，支持总体 Real；局部 Not tampered，总体 Real。",
    "autosplice__65547__authentic__q95": "PROBE 0.0372 低于阈值，支持总体 Real；但局部肩部/衣领证据仍不确定，总体 Uncertain。",
    "autosplice__40323__authentic__q95": "PROBE 0.0059 低于阈值，支持总体 Real；局部 Not tampered，总体 Real。",
    "autosplice__60480__authentic__q95": "PROBE 0.2321 低于阈值，支持总体 Real；局部 Not tampered，总体 Real。",
    "autosplice__41158__authentic__q95": "PROBE 0.9758 高于阈值，支持总体 Fake；但原图皮肤、胡须、红色衣料和背景细节自然，TruFor 0.1228 未发现局部编辑，高分与具体视觉反证冲突，总体 Uncertain。",
    "autosplice__45713__authentic__q95": "PROBE 0.1516 低于阈值，支持总体 Real；局部 Not tampered，总体 Real。",
    "autosplice__67006__authentic__q95": "PROBE 0.5527 仅略高于阈值，支持总体 Fake 但力度有限；老照片相纸、帽檐、眼镜和皮肤细节自然，局部 Not tampered，总体 Uncertain。",
    "genimage__Real__96d68646-b0a2-450e-ac0a-a5a1b58aa6c8__q95": "PROBE 0.0166 低于阈值，支持总体 Real；局部 Not tampered，总体 Real。",
    "genimage__Real__b3cfabea-3cae-414b-a9e7-37f421542552__q95": "PROBE 0.0017 低于阈值，支持总体 Real；局部 Not tampered，总体 Real。",
    "genimage__Real__e4ce4d06-00f7-456f-a17e-6049516d9668__q95": "PROBE 0.00012 低于阈值，支持总体 Real；局部 Not tampered，总体 Real。",
    "autosplice__44608__authentic__q95": "PROBE 0.2795 低于阈值，支持总体 Real；局部 Not tampered，总体 Real。",
    "autosplice__57332__authentic__q95": "PROBE 0.4577 低于阈值，支持总体 Real；局部 Not tampered，总体 Real。",
    "autosplice__45883__1__q95": "PROBE 0.9802 高于阈值，支持总体 Fake；但原图舞台灯光、皮肤/头发、麦克风和衣料细节自然，TruFor/PIM 未形成一致局部边界，总体 Uncertain。",
    "autosplice__52769__authentic__q95": "PROBE 0.0937 低于阈值，支持总体 Real；局部面部响应可靠性不足，总体 Uncertain。",
    "autosplice__70684__authentic__q95": "PROBE 0.0022 低于阈值，支持总体 Real；局部熊身响应缺少内容边界，总体 Uncertain。",
    "autosplice__55107__0__q95": "PROBE 未测量；局部头部/背心响应覆盖不足，总体 Uncertain。",
    "autosplice__55749__0__q95": "PROBE 未测量；局部 TruFor 高响应和原图蛇身/黄色物体交界支持 Tampered，总体 Fake。",
    "autosplice__45722__1__q95": "PROBE 未测量；局部 TruFor 窄高响应和原图船体轮廓支持 Tampered，总体 Fake。",
}

# The two former custom calls are not used as training targets: their own
# traces already closed after TruFor, and the delivered TruFor evidence was
# sufficient.  Their old scripted text is kept in scripted_call_review.json.
DIRECT_CLOSE = {
    "autosplice__55749__0__q95": PROVENANCE_DIRECT_CLOSE,
    "autosplice__45722__1__q95": PROVENANCE_DIRECT_CLOSE,
}
