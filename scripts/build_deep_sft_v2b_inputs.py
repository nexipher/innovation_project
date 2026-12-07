#!/usr/bin/env python3
"""Build the revised §14.102 deep-judgement SFT candidate inputs.

Starts from the §14.101 v2 manifest/scripts, applies the local review
(``preliminary_review_v2.json``), corrects target boxes/statistics, and adds
four independent Real/Uncertain candidates.  The original v2 directory is
left untouched.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
V2 = ROOT / "sft_data/deep_sft_v2_20261207"
OUT = ROOT / "sft_data/deep_sft_v2b_20261207"
CAND = ROOT / "sft_data/sft_candidates_20261127"
DEEP = ROOT / "sft_data/sft_deep_local_20261202"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def final_verdict(text: str) -> dict:
    match = re.search(r"<verdict>\s*(\{.*\})\s*</verdict>", text, re.S)
    if not match:
        raise ValueError("no final verdict")
    return json.loads(match.group(1))


def set_final(script: dict, text: str) -> None:
    script["outputs"][-1] = text
    target = final_verdict(text)
    target["whole_image_generation"] = target["verdict"]
    script["verdict"] = target


def replace_all(script: dict, pairs) -> None:
    script["outputs"] = [
        _replace(text, pairs) for text in script["outputs"]]


def _replace(text: str, pairs) -> str:
    for old, new in pairs:
        text = text.replace(old, new)
    return text


def sample_index(path: Path) -> dict:
    data = load(path)
    return {row["sample_id"]: row for row in data["samples"]}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = [dict(row) for row in load(V2 / "manifest.json")["samples"]]
    scripts = [json.loads(json.dumps(row))
               for row in load(V2 / "candidate_scripts.json")["samples"]]
    by_script = {row["sample_id"]: row for row in scripts}

    # --- 48152: remove the residual overall-Real sentence -----------------
    s = by_script["autosplice__48152__0__q95"]
    replace_all(s, [("局部按 Tampered；整图按 Real，总体因局部篡改判 Fake。",
                     "局部按 Tampered；总体因局部篡改判 Fake。")])
    set_final(s, (
        "<reasoning>\n"
        "PROBE 的原始分数为 0.012551，位于 [0.0,0.2) 低档，只大幅减弱整图 AI 生成嫌疑，"
        "不建立 Real，也不排除局部编辑。TruFor 的局部分数为 0.981143，高于阈值；投递区域"
        "[470,500,650,770] 覆盖船体，异常图高响应面积约 2.8%，峰值 [600,583] 在该区域内，"
        "全图可靠性均值约 0.956、低可靠比例约 0.3%；船体高响应区在可靠性图上高可靠，"
        "高响应区域与船体轮廓、船内杂物和水线位置对得上。肉眼看不到明显拼接边，但异常响应、"
        "同区可靠性和原图内容三者一致，足以支持船体是局部编辑，局部按 Tampered，总体 Fake。"
        "PIM 未调用：本图已有一条覆盖船体主疑点的局部高可靠测量，补测不提供可靠性图；"
        "这是本图的结案理由，不推广为其他图的规则。\n"
        "</reasoning>\n<verdict>\n"
        "{\"verdict\": \"Fake\", \"local_manipulation\": \"Tampered\", "
        "\"suspicious_regions\": [{\"bbox\": [470, 500, 650, 770], "
        "\"reason\": \"TruFor 高响应落在船体，同区可靠性高；船体轮廓/船内杂物与水线关系"
        "略不自然，但肉眼无明显拼接边。\", \"evidence\": [\"E-115340fb28\"]}], "
        "\"certainty\": \"High\", \"primary_evidence\": [\"probe\", \"trufor\"], "
        "\"report\": \"PROBE 低档只减弱 AI 生成嫌疑；船体局部热图命中、可靠性高且与内容"
        "对齐，局部按篡改，总体 Fake。\", \"synthesis\": \"PROBE 低档只减弱 AI 生成嫌疑，"
        "不建立 Real；TruFor 高分为船体、同区可靠性高且与船体/水线对得上，虽然肉眼痕迹弱，"
        "证据已足够确认局部 Tampered，总体 Fake。\"}\n</verdict>"))

    # --- 71090: visible tarp box, no empty stats, c1 localisation ---------
    s = by_script["autosplice__71090__1__q95"]
    replace_all(s, [("[0, 0, 746, 995]", "[0, 0, 600, 1000]")])
    set_final(s, (
        "<reasoning>\n"
        "首轮区域按原图可见的篷布上部取景，没有引用离线掩码。TruFor 的局部分数为 "
        "0.980405，高于阈值；全图异常图高响应面积约 59.9%，全图可靠性均值约 0.936、"
        "低可靠比例约 0；高响应集中在篷布主体，并延伸到上方背景，峰值在篷布边缘/褶皱。"
        "已返回的 TruFor c1 [0,0,758,982] 覆盖篷布关键疑点，原图该处边缘和褶皱与热区对齐，足以支持"
        "局部 Tampered。PIM 未调用是因为本图已有一条覆盖主疑点的局部测量，补测不提供"
        "可靠性图；不能断言 PIM 一定不会补到更强证据，只是本案没有这个必要。\n"
        "</reasoning>\n<verdict>\n"
        "{\"verdict\": \"Fake\", \"local_manipulation\": \"Tampered\", "
        "\"suspicious_regions\": [{\"bbox\": [0, 0, 758, 982], "
        "\"reason\": \"首轮框来自原图可见的篷布上部；TruFor c1 的高响应覆盖篷布边缘/褶皱，"
        "同区可靠性高。\", \"evidence\": [\"E-af912fedc8\"]}], "
        "\"certainty\": \"High\", \"primary_evidence\": [\"trufor\"], "
        "\"report\": \"TruFor 高响应覆盖篷布主体，与可见的篷布边缘/褶皱对齐；局部 Tampered，"
        "总体 Fake。\", \"synthesis\": \"首轮框按原图可见的篷布上部取景；TruFor c1 的高响应"
        "覆盖篷布边缘/褶皱，全图可靠性高，局部 Tampered；PIM 未调用只因本案已有覆盖主疑点"
        "的局部测量，不推广为一般规则。\"}\n</verdict>"))

    # --- 55749 / 45722: remove empty same-region stat template ------------
    s = by_script["autosplice__55749__0__q95"]
    set_final(s, (
        "<reasoning>\n"
        "TruFor 的局部分数为 0.971251，高于阈值；全图异常图高响应面积约 24.8%，全图可靠性"
        "均值约 0.911、低可靠比例约 0.07%；高响应集中在蛇身与黄色物体交界附近，峰值在该"
        "交界上缘。未覆盖的主要是物体边缘和低响应过渡带，没有形成独立疑点；原图物体轮廓、"
        "蛇身接触位置与热图对齐，已返回的局部证据足以支持局部 Tampered。PIM 未调用，"
        "是因为本案已有一条覆盖主疑点的局部测量；不能推广为 PIM 永远不会补充证据。\n"
        "</reasoning>\n<verdict>\n"
        "{\"verdict\": \"Fake\", \"local_manipulation\": \"Tampered\", "
        "\"suspicious_regions\": [{\"bbox\": [105, 406, 992, 862], "
        "\"reason\": \"TruFor 高响应集中在蛇身与黄色物体交界附近，同区可靠性高，"
        "高响应与物体轮廓/蛇身接触位置对齐。\", \"evidence\": [\"E-0a57b47f6d\"]}], "
        "\"certainty\": \"High\", \"primary_evidence\": [\"trufor\"], "
        "\"report\": \"蛇身与黄色物体交界附近有高覆盖、高可靠的 TruFor 高响应，局部按篡改；"
        "PIM 未调用；局部 Tampered 使总体为 Fake。\", \"synthesis\": \"TruFor 高响应集中在"
        "蛇身与黄色物体交界附近，全图可靠性高，原图物体边界/蛇身关系与热图对齐，局部 "
        "Tampered；PIM 未调用只因本案已有覆盖主疑点的局部测量。\"}\n</verdict>"))

    s = by_script["autosplice__45722__1__q95"]
    set_final(s, (
        "<reasoning>\n"
        "TruFor 的局部分数为 0.920268，高于阈值；全图异常图高响应面积约 8.4%，全图可靠性"
        "均值约 0.912、低可靠比例约 0.9%；高响应虽窄，但覆盖下方船体主体边界这一关键疑点，"
        "峰值落在船体轮廓；原图船体/水面关系与热图对齐。未覆盖的少量水面边缘没有形成"
        "独立疑点；已返回的局部证据足以支持局部 Tampered。PIM 未调用，是因为本案已有"
        "一条覆盖关键疑点的局部测量，不能推广为 PIM 永远不会补充证据。\n"
        "</reasoning>\n<verdict>\n"
        "{\"verdict\": \"Fake\", \"local_manipulation\": \"Tampered\", "
        "\"suspicious_regions\": [{\"bbox\": [568, 70, 857, 867], "
        "\"reason\": \"TruFor 的窄高响应覆盖下方船体关键轮廓，同区可靠性高，"
        "原图船体/水面关系与热图对齐。\", \"evidence\": [\"E-8f794083e9\"]}], "
        "\"certainty\": \"High\", \"primary_evidence\": [\"trufor\"], "
        "\"report\": \"下方船体的关键轮廓有窄而高可靠的 TruFor 高响应，局部按篡改；"
        "PIM 未调用；局部 Tampered 使总体为 Fake。\", \"synthesis\": \"TruFor 高响应虽窄"
        "但覆盖船体关键疑点、全图可靠性高，原图船体/水面关系与热图对齐，局部 Tampered；"
        "PIM 未调用只因本案已有覆盖关键疑点的局部测量。\"}\n</verdict>"))

    # --- 60430: verdict target without empty stats ------------------------
    s = by_script["autosplice__60430__1__q95"]
    set_final(s, (
        "<reasoning>\n"
        "TruFor 的局部分数为 0.836078，主要候选在人物右侧/手腕区域（全图高响应面积约 "
        "3.7%，全图可靠性均值约 0.911、低可靠比例约 1.8%）；投递的可靠性图显示该热点"
        "同区可靠性偏低，不能只凭分数确认编辑。PIM 全图高响应面积约 13.5%，主要候选 "
        "c1 [617,461,1000,1000] 与 TruFor 的手腕/人物右侧响应相连，并延伸到人物边界；"
        "PIM 没有可靠性图，但它补出的位置与人物边界一致。局部按 Tampered；整图来源未测，"
        "局部 Tampered 使总体为 Fake。\n"
        "</reasoning>\n<verdict>\n"
        "{\"verdict\": \"Fake\", \"local_manipulation\": \"Tampered\", "
        "\"suspicious_regions\": [{\"bbox\": [0, 466, 988, 1000], "
        "\"reason\": \"TruFor 主要响应在人物右侧/手腕且该处同区可靠性偏低；PIM c1 "
        "[617,461,1000,1000] 在该处及人物边界有额外响应。\", \"evidence\": "
        "[\"E-1526dd6165\", \"E-e2e3e80453\"]}], \"certainty\": \"Medium\", "
        "\"primary_evidence\": [\"E-1526dd6165\", \"E-e2e3e80453\"], "
        "\"report\": \"TruFor 的手腕/右侧热点同区可靠性偏低；PIM c1 在手腕附近及人物边界"
        "补出额外响应，局部按篡改；局部 Tampered 使总体为 Fake。\", \"synthesis\": "
        "\"TruFor 的局部主候选在人物右侧/手腕，同区可靠性偏低，不能单独确认；PIM c1 "
        "在该处及人物边界补出额外响应，局部按 Tampered；整图来源未测，局部 Tampered "
        "使总体为 Fake。\"}\n</verdict>"))

    # --- 56646: PIM c1 box and honest TruFor reference --------------------
    s = by_script["autosplice__56646__0__q95"]
    set_final(s, (
        "<reasoning>\n"
        "TruFor 的局部分数为 0.347043，低于阈值；全图高响应面积约 28.5%，峰值 [318,522] "
        "在面部/头发附近，全图可靠性均值约 0.780、低可靠比例约 22.1%；TruFor c1 "
        "[0,237,855,662] 覆盖面部/上身，但该区域可靠性偏低，只作参考。PIM c1 "
        "[0,0,1000,716] 的平均响应约 0.945、高响应面积约 46.2%，覆盖头部和肩颈；"
        "PIM 无可靠性图，但它补出的区域与 TruFor 命中的面部/上身以及原图头部/肩颈的"
        "内容边界相符。局部 Tampered 的证据是 PIM 的头部/肩颈同区响应，不预设具体的"
        "编辑过程。PROBE 0.996283 高档支持总体 Fake；局部 Tampered 也成立，总体 Fake。\n"
        "</reasoning>\n<verdict>\n"
        "{\"verdict\": \"Fake\", \"local_manipulation\": \"Tampered\", "
        "\"suspicious_regions\": [{\"bbox\": [0, 0, 1000, 716], "
        "\"reason\": \"PIM c1 平均响应约 0.945、面积约 46.2%，覆盖头部/肩颈；TruFor c1 "
        "在面部/上身有低可靠响应作参考。\", \"evidence\": [\"E-20760be592\", "
        "\"E-687b1f3f86\"]}], \"certainty\": \"Medium\", \"primary_evidence\": "
        "[\"E-20760be592\", \"E-687b1f3f86\", \"E-3509e162c3\"], "
        "\"report\": \"PIM c1 覆盖头部/肩颈且响应连贯，TruFor 的面部/上身响应可靠性低"
        "只作参考；局部 Tampered，总体 Fake。\", \"synthesis\": \"TruFor 在面部/上身有"
        "低可靠响应，不能单独确认；PIM c1 的平均响应约 0.945、面积约 46.2%，覆盖头部/"
        "肩颈并与原图内容边界相符，局部按 Tampered；PROBE 高档支持总体 Fake。\"}\n"
        "</verdict>"))

    # --- 40745: distinguish TruFor crop from its full-image c1 ------------
    s = by_script["autosplice__40745__1__q95"]
    set_final(s, (
        "<reasoning>\n"
        "PROBE 的原始分数为 0.998777，位于 [0.8,1] 高档，大幅增强整图 AI 生成嫌疑；"
        "本案的局部 Tampered 不依赖 PROBE 推断。首轮 TruFor 裁剪框 [40,40,300,235] 只"
        "覆盖牌组左上附近，没有圈到圆形箭头牌；实际返回的全图候选 c1 [444,355,591,629] "
        "位于圆牌附近，作为该处的参考，但不能单独覆盖整组路牌。PIM 主要候选 c2 "
        "[139,180,794,922] 的平均响应约 0.947、高响应面积约 38.8%，覆盖圆形箭头牌、"
        "菱形牌和空白横牌，是主要定位依据。原图牌组与天空/立柱边界、空白横牌形状与 PIM "
        "热区对得上；局部 Tampered 只确认整组路牌，空白横牌的具体编辑方式仍未确认。"
        "总体因局部篡改判 Fake，certainty Medium。\n"
        "</reasoning>\n<verdict>\n"
        "{\"verdict\": \"Fake\", \"local_manipulation\": \"Tampered\", "
        "\"suspicious_regions\": [{\"bbox\": [91, 141, 821, 961], "
        "\"reason\": \"PIM c2 覆盖整组路牌（平均响应约 0.947、面积约 38.8%）；TruFor "
        "全图 c1 [444,355,591,629] 仅在圆形箭头牌附近提供参考，首轮裁剪框未圈到 c1。\", "
        "\"evidence\": [\"E-0952cd6326\", \"E-59e1a3ec92\"]}], "
        "\"certainty\": \"Medium\", \"primary_evidence\": [\"E-0952cd6326\", "
        "\"E-59e1a3ec92\", \"E-aae126d96e\"], \"report\": \"PIM 覆盖整组路牌，是主要"
        "定位依据；TruFor 的全图 c1 只在圆牌附近提供参考，首轮裁剪框未覆盖 c1；局部 "
        "Tampered，总体 Fake。\", \"synthesis\": \"PIM c2 覆盖圆形箭头牌、菱形牌和空白"
        "横牌，是主要定位依据；TruFor 的首轮裁剪没有圈到圆牌，只有全图 c1 在圆牌附近"
        "提供参考。局部 Tampered 只确认整组路牌，空白横牌的具体编辑方式仍不确定；总体 "
        "Fake。\"}\n</verdict>"))

    # --- 45883: describe delivered crops vs full-image candidates ---------
    s = by_script["autosplice__45883__1__q95"]
    set_final(s, (
        "<reasoning>\n"
        "TruFor 的局部分数为 0.44205，低于阈值；本次投递裁剪 [10,50,360,220] 没有覆盖"
        "主要面颈候选，返回的全图候选 c1 [553,70,804,363] 和 c2 [447,586,757,898] 位于"
        "该裁剪之外或边缘；全图高响应面积约 7.0%，可靠性均值约 0.831、低可靠比例约 "
        "5.8%。PIM 的主要候选 c4 [142,254,662,828] 与 c2 [447,586,757,906] 中只有 c2 "
        "与 TruFor c2 有部分空间重叠，不能写成整个面颈已经同区核对。局部证据没有形成"
        "连贯的内容变化边界，保留 Uncertain，而不是 Tampered 或 Not tampered。PROBE "
        "0.980206 位于高档，大幅增强整图 AI 生成嫌疑，可支持总体 Fake；自然光照或局部 "
        "Uncertain 不能压低这个全局强信号，本案也没有可核对的全局反证。总体 Fake，局部 "
        "Uncertain。\n"
        "</reasoning>\n<verdict>\n"
        "{\"verdict\": \"Fake\", \"local_manipulation\": \"Uncertain\", "
        "\"suspicious_regions\": [], \"certainty\": \"Medium\", \"primary_evidence\": "
        "[\"E-19bd224080\", \"E-aeec9c0290\", \"E-abb7a188be\"], \"report\": \"PROBE "
        "高档支持总体 Fake；TruFor 投递裁剪未覆盖主要面颈候选，PIM 只有部分候选与 TruFor "
        "c2 重叠，局部 Uncertain。\", \"synthesis\": \"PROBE 高档大幅增强整图 AI 生成"
        "嫌疑，自然光照和局部 Uncertain 不能压低该全局信号，总体 Fake；TruFor 的投递裁剪"
        "没有覆盖主要面颈候选，PIM 也只是部分候选重叠，局部 Uncertain。\"}\n</verdict>"))

    # --- MNW generated: separate expert locations ------------------------
    s = by_script["mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95"]
    set_final(s, (
        "<reasoning>\n"
        "PROBE 的原始分数为 0.999982，位于 [0.8,1] 高档，大幅增强整图 AI 生成嫌疑；"
        "本案没有可核对的全局反证，因此总体 Fake。TruFor 的局部分数为 0.093642，远低于"
        "阈值；其候选主要在上方/左侧边缘：c1 [847,822,901,927]、c2 [440,560,477,633]、"
        "c3 [439,159,483,204]，均为小面积响应。PIM 的候选在画面中部：c4 "
        "[497,313,873,508]、c5 [189,324,360,507]、c6 [351,420,459,583]，与 TruFor "
        "候选不是同一组位置；两组响应没有被合并成同区复核。PIM c4 的平均响应约 0.726、"
        "面积约 4.7%，但落在人物/衣物内容上，没有形成内容添加、删除或替换的边界。"
        "局部问题已有测量，结论为 Not tampered。\n"
        "</reasoning>\n<verdict>\n"
        "{\"verdict\": \"Fake\", \"local_manipulation\": \"Not tampered\", "
        "\"suspicious_regions\": [], \"certainty\": \"Medium\", \"primary_evidence\": "
        "[\"E-b996380041\", \"E-87da8f5618\", \"E-760845eadc\"], \"report\": \"PROBE "
        "高档支持总体 Fake；TruFor 的上方/左侧小响应与 PIM 的中部候选不是同一位置，"
        "都没有形成内容变化边界，局部 Not tampered。\", \"synthesis\": \"PROBE 高档大幅"
        "增强整图 AI 生成嫌疑，本案没有可核对的全局反证，总体 Fake；TruFor 的候选在"
        "上方/左侧边缘，PIM 的候选在画面中部，两组位置不同，均未形成内容添加/删除/替换"
        "边界，局部 Not tampered。\"}\n</verdict>"))

    s = by_script["mnw__Fake__Google_Imagen4__8e423fb__q95"]
    set_final(s, (
        "<reasoning>\n"
        "PROBE 的原始分数为 0.999791，位于 [0.8,1] 高档，大幅增强整图 AI 生成嫌疑；"
        "本案没有可核对的全局反证，因此总体 Fake。TruFor 的局部分数为 0.238844，低于"
        "阈值；其全图候选 c1 [349,340,438,775]、c2 [454,516,532,776]、c3 "
        "[462,350,536,477] 都落在警示牌/右缘附近。PIM 的主要候选 c4 [299,156,601,844] "
        "平均响应约 0.910、面积约 19.0%，覆盖整块“Caution: Wet Paint”警示牌。原图中的"
        "警示牌是完整可见的内容物，牌面文字、黑边和矩形边框的位置/形状与热区一致；"
        "响应可由这些文字和高对比边缘解释，没有出现遮挡、替换或新增内容的边界。因此"
        "局部判 Not tampered；PIM 的牌面响应不是局部内容篡改证据。\n"
        "</reasoning>\n<verdict>\n"
        "{\"verdict\": \"Fake\", \"local_manipulation\": \"Not tampered\", "
        "\"suspicious_regions\": [], \"certainty\": \"Medium\", \"primary_evidence\": "
        "[\"E-9cd887aa4a\", \"E-b917736e47\", \"E-c1abfaafad\"], \"report\": \"PROBE "
        "高档支持总体 Fake；PIM c4 覆盖完整的警示牌，文字/边框可解释响应，未形成内容"
        "变化边界，局部 Not tampered。\", \"synthesis\": \"PROBE 高档大幅增强整图 AI "
        "生成嫌疑，本案没有可核对的全局反证，总体 Fake；PIM c4 的约 0.910 响应覆盖完整"
        "可见的警示牌，牌面文字/黑边/矩形边框可解释该响应，且没有内容变化边界，局部 "
        "Not tampered。\"}\n</verdict>"))

    s = by_script["mnw__Fake__Midjourney_v7__b8114c6__q95"]
    set_final(s, (
        "<reasoning>\n"
        "PROBE 的原始分数为 0.999773，位于 [0.8,1] 高档，大幅增强整图 AI 生成嫌疑；"
        "本案没有可核对的全局反证，因此总体 Fake。TruFor 的局部分数为 0.077663，远低于"
        "阈值；其候选在上方左侧：c1 [245,130,285,238]、c2 [212,53,265,102]、c3 "
        "[355,776,373,808]，面积都很小。PIM 的候选在画面其他区域：c4 "
        "[533,0,965,302] 平均响应约 0.834、面积约 9.7%，c5 [425,736,1000,958] 平均"
        "响应约 0.856、面积约 6.1%；TruFor 与 PIM 的投递纵向范围不相交，不能写成同区"
        "复核。PIM c4/c5 落在台阶/人物内容上，但没有形成内容添加、删除或替换的边界；"
        "局部对这两处高响应保留 Uncertain，而不是直接判 Tampered。\n"
        "</reasoning>\n<verdict>\n"
        "{\"verdict\": \"Fake\", \"local_manipulation\": \"Uncertain\", "
        "\"suspicious_regions\": [], \"certainty\": \"Medium\", \"primary_evidence\": "
        "[\"E-4f3e2a1c\", \"E-5a7b8c9d\", \"E-6b8c9d0e\"], \"report\": \"PROBE 高档"
        "支持总体 Fake；TruFor 的上方左侧小响应与 PIM 的中部/下方响应纵向不相交，"
        "PIM 高响应缺少内容变化边界，局部 Uncertain。\", \"synthesis\": \"PROBE 高档"
        "大幅增强整图 AI 生成嫌疑，本案没有可核对的全局反证，总体 Fake；TruFor 的候选在"
        "上方左侧，PIM c4/c5 在中部/下方，纵向范围不相交，PIM 响应虽强但没有内容变化"
        "边界，局部 Uncertain。\"}\n</verdict>"))

    # The placeholder evidence IDs above are replaced by the script filler
    # only if the script actually delivered those IDs; for the three MNW
    # samples the filler replaces them from the real evidence history.
    # Use the IDs that exist in the run by filling from the trace-independent
    # placeholders below instead.
    for sid in ("mnw__Fake__ByteDance_Seedream_v4__ffa02efc__q95",
                "mnw__Fake__Google_Imagen4__8e423fb__q95",
                "mnw__Fake__Midjourney_v7__b8114c6__q95"):
        script = by_script[sid]
        script["outputs"][-1] = script["outputs"][-1].replace(
            "E-b996380041", "{{PROBE_ID}}").replace(
            "E-87da8f5618", "{{TRUFOR_ID}}").replace(
            "E-760845eadc", "{{PIM_ID}}").replace(
            "E-9cd887aa4a", "{{PROBE_ID}}").replace(
            "E-b917736e47", "{{TRUFOR_ID}}").replace(
            "E-c1abfaafad", "{{PIM_ID}}").replace(
            "E-4f3e2a1c", "{{PROBE_ID}}").replace(
            "E-5a7b8c9d", "{{TRUFOR_ID}}").replace(
            "E-6b8c9d0e", "{{PIM_ID}}")

    # --- watermarks: separate the two expert locations -------------------
    s = by_script["wm_mnw_imagen_brick__original"]
    set_final(s, (
        "<reasoning>\n"
        "PROBE 的原始分数为 0.999726，位于 [0.8,1] 高档，大幅增强整图 AI 生成嫌疑；"
        "本案没有可核对的全局反证，因此总体 Fake。TruFor 的局部分数为 0.999255；其候选 "
        "c1 [954,771,994,987] 平均响应约 0.932，正好落在右下角可见的“Imagen”水印上，"
        "同区可靠性高。PIM 的主要自有候选 c2 [299,158,601,844] 平均响应约 0.877、面积"
        "约 18.8%，落在画面中部的“Caution: Wet Paint”警示牌上；它不是水印，也不是"
        "TruFor 的同区复核。警示牌是完整可见的内容物，文字、黑边和矩形边框可解释 PIM "
        "响应，没有出现遮挡、替换或新增内容的边界，因此不足以支持局部 Tampered。"
        "TruFor 的水印响应属于非内容结构；局部判 Not tampered。\n"
        "</reasoning>\n<verdict>\n"
        "{\"verdict\": \"Fake\", \"local_manipulation\": \"Not tampered\", "
        "\"suspicious_regions\": [], \"certainty\": \"High\", \"primary_evidence\": "
        "[\"{{PROBE_ID}}\", \"{{TRUFOR_ID}}\", \"{{PIM_ID}}\"], \"report\": \"PROBE "
        "高档支持总体 Fake；TruFor c1 命中右下角水印，PIM c2 主要落在完整警示牌上，"
        "牌面文字/边框可解释响应，水印不是内容编辑，局部 Not tampered。\", "
        "\"synthesis\": \"PROBE 高档支持总体 Fake；TruFor c1 的高响应正好落在右下角"
        "“Imagen”水印，水印是非内容结构；PIM c2 的主要响应在“Caution: Wet Paint”"
        "警示牌，牌面文字/边框可解释该响应，没有内容变化边界，局部 Not tampered。\"}\n"
        "</verdict>"))

    s = by_script["wm_mnw_imagen_couple__original"]
    set_final(s, (
        "<reasoning>\n"
        "PROBE 的原始分数为 0.998439，位于 [0.8,1] 高档，大幅增强整图 AI 生成嫌疑；"
        "本案没有可核对的全局反证，因此总体 Fake。TruFor 的局部分数为 0.986965；c1 "
        "[954,771,993,986] 平均响应约 0.926，落在右下角“Imagen”水印上。PIM 也在同一 "
        "c1 水印区域有响应，平均响应约 0.926，两位专家的水印热点交集 IoU 约 0.638；"
        "这只能说明水印处有异常信号，水印是可见的非内容结构，不是内容添加/删除/替换。"
        "PIM 另有候选 c2 [94,257,289,477] 平均响应约 0.912、面积约 3.4%，位于人物/"
        "背景的其他区域；该处没有形成连贯的内容变化边界。局部因此判 Not tampered。\n"
        "</reasoning>\n<verdict>\n"
        "{\"verdict\": \"Fake\", \"local_manipulation\": \"Not tampered\", "
        "\"suspicious_regions\": [], \"certainty\": \"High\", \"primary_evidence\": "
        "[\"{{PROBE_ID}}\", \"{{TRUFOR_ID}}\", \"{{PIM_ID}}\"], \"report\": \"PROBE "
        "高档支持总体 Fake；TruFor/PIM 在右下角水印 c1 有重叠响应（交集 IoU 约 0.638），"
        "水印不是内容编辑；PIM c2 另处响应没有连贯内容变化边界，局部 Not tampered。\", "
        "\"synthesis\": \"PROBE 高档支持总体 Fake；TruFor 和 PIM 都在右下角“Imagen”"
        "水印 c1 有响应，交集 IoU 约 0.638，但水印是非内容结构；PIM c2 在人物/背景"
        "另处有响应，没有形成连贯内容变化边界，局部 Not tampered。\"}\n</verdict>"))

    # --- 54029 stays a reuse; only its PROBE sentence was already fixed ---

    # --- new independent Real / Uncertain candidates ---------------------
    new_rows = [
        ("autosplice__60480__authentic__q95", "real_low_probe_local_clean", "R-1",
         "Low PROBE .2321, TruFor .4482 below threshold; right-edge response is "
         "explainable by the natural body/grass boundary; target Real/Not tampered."),
        ("autosplice__44608__authentic__q95", "real_low_probe_local_clean", "R-2",
         "Low PROBE .2795, TruFor .3202 below threshold; drone/edge response is "
         "explainable by the natural object boundary; target Real/Not tampered."),
        ("autosplice__65547__authentic__q95", "uncertain_local_reliability", "U-1",
         "PROBE .0372, TruFor .8972 but the shoulder/collar hotspot has a specific "
         "reliability caveat and no content-change boundary; target Uncertain/Uncertain."),
        ("autosplice__52769__authentic__q95", "uncertain_local_reliability", "U-2",
         "PROBE .0937, TruFor .5810 just above threshold with low same-region "
         "reliability at the face; target Uncertain/Uncertain."),
    ]
    reg = DEEP / "trufor_region_20261202"
    old_samples = {**sample_index(DEEP / "manifest.json"),
                   **sample_index(reg / "manifest.json"),
                   **sample_index(CAND / "manifest.json")}
    old_scripts = {**sample_index(DEEP / "candidate_scripts.json"),
                   **sample_index(reg / "candidate_scripts.json"),
                   **sample_index(CAND / "candidate_scripts.json")}
    for sid, category, short, note in new_rows:
        base = dict(old_samples[sid])
        base.update({"category": category, "short_id": short,
                     "role": "candidate", "selection_note": note})
        manifest.append(base)
        script = json.loads(json.dumps(old_scripts[sid]))
        script["sample_id"] = sid
        # Strip legacy whole field and fill placeholder-based outputs.
        script["outputs"] = [
            _replace(item, [('"whole_image_generation": "Real", ', "")])
            for item in script["outputs"]]
        scripts.append(script)

    # Use placeholders for evidence IDs so the scripted filler binds the
    # target to the tokens actually returned by this run.
    id_map = {
        "E-af912fedc8": "{{TRUFOR_ID}}",
        "E-20760be592": "{{PIM_ID}}", "E-687b1f3f86": "{{TRUFOR_ID}}",
        "E-3509e162c3": "{{PROBE_ID}}",
        "E-0952cd6326": "{{PIM_ID}}", "E-59e1a3ec92": "{{TRUFOR_ID}}",
        "E-aae126d96e": "{{PROBE_ID}}",
        "E-aeec9c0290": "{{TRUFOR_ID}}", "E-abb7a188be": "{{PIM_ID}}",
        "E-19bd224080": "{{PROBE_ID}}",
        "E-1526dd6165": "{{TRUFOR_ID}}", "E-e2e3e80453": "{{PIM_ID}}",
        "E-7b9d939a3a": "{{PROBE_ID}}", "E-115340fb28": "{{TRUFOR_ID}}",
        "E-0a57b47f6d": "{{TRUFOR_ID}}", "E-8f794083e9": "{{TRUFOR_ID}}",
    }
    for script in scripts:
        script["outputs"] = [
            _replace(text, list(id_map.items())) for text in script["outputs"]]

    by_script = {row["sample_id"]: row for row in scripts}

    # New Real / Uncertain targets: no empty same-region templates, and no
    # "low PROBE supports Real" wording.
    set_final(by_script["autosplice__60480__authentic__q95"], (
        "<reasoning>\n"
        "PROBE 的原始分数为 0.2321，位于 [0.2,0.4) 区间，只减弱整图 AI 生成嫌疑，"
        "不建立 Real，也不排除局部编辑。TruFor 的局部分数为 0.4482，低于阈值；"
        "右缘的高响应可由狒狒毛发与草地/背景的自然边界解释，没有出现遮挡、替换或"
        "新增内容的硬边。局部问题已有测量，结论为 Not tampered；整图证据倾向真实拍摄，"
        "总体 Real，certainty High。PIM 未调用，是因为本案的右缘响应已被原图自然结构"
        "解释，补测不提供可靠性图；这是本案的结案理由。\n"
        "</reasoning>\n<verdict>\n"
        "{\"verdict\": \"Real\", \"local_manipulation\": \"Not tampered\", "
        "\"suspicious_regions\": [], \"certainty\": \"High\", \"primary_evidence\": "
        "[\"{{PROBE_ID}}\", \"{{TRUFOR_ID}}\"], \"report\": \"PROBE 低档只减弱 AI 生成"
        "嫌疑；TruFor 低于阈值，右缘响应可由自然毛发/草地边界解释，局部 Not tampered，"
        "总体 Real。\", \"synthesis\": \"PROBE 低档只减弱整图 AI 生成嫌疑，不建立 Real；"
        "TruFor 低于阈值，右缘响应可由自然毛发/草地边界解释，没有内容替换硬边，局部 "
        "Not tampered；总体 Real。\"}\n</verdict>"))

    set_final(by_script["autosplice__44608__authentic__q95"], (
        "<reasoning>\n"
        "PROBE 的原始分数为 0.2795，位于 [0.2,0.4) 区间，只减弱整图 AI 生成嫌疑，"
        "不建立 Real，也不排除局部编辑。TruFor 的局部分数为 0.3202，低于阈值；"
        "机身/旋翼边缘的高响应可由无人机结构与天空/树线的自然边界解释，没有出现"
        "遮挡、替换或新增内容的硬边。局部问题已有测量，结论为 Not tampered；整图证据"
        "倾向真实拍摄，总体 Real，certainty High。PIM 未调用，是因为本案的局部响应"
        "已被原图自然结构解释，补测不提供可靠性图；这是本案的结案理由。\n"
        "</reasoning>\n<verdict>\n"
        "{\"verdict\": \"Real\", \"local_manipulation\": \"Not tampered\", "
        "\"suspicious_regions\": [], \"certainty\": \"High\", \"primary_evidence\": "
        "[\"{{PROBE_ID}}\", \"{{TRUFOR_ID}}\"], \"report\": \"PROBE 低档只减弱 AI 生成"
        "嫌疑；TruFor 低于阈值，机身/旋翼边缘响应可由自然结构解释，局部 Not tampered，"
        "总体 Real。\", \"synthesis\": \"PROBE 低档只减弱整图 AI 生成嫌疑，不建立 Real；"
        "TruFor 低于阈值，机身/旋翼边缘响应可由自然结构与天空边界解释，局部 Not "
        "tampered；总体 Real。\"}\n</verdict>"))

    set_final(by_script["autosplice__65547__authentic__q95"], (
        "<reasoning>\n"
        "PROBE 的原始分数为 {{PROBE_SCORE}}，位于 [0.0,0.2) 低档，只大幅减弱整图 AI 生成嫌疑，"
        "不建立 Real，也不排除局部编辑。TruFor 的局部分数为 {{TRUFOR_SCORE}}，高于阈值；"
        "投递区域覆盖肩部/衣领，异常图高响应集中在该处，但原图是黄色衣物的褶皱、阴影与"
        "红墙交界，可靠性图同区有差异，{{TRUFOR_SCORE}} 是汇总分，不能单独确认内容替换。"
        "局部证据不足，保留 Uncertain；PROBE 低档不建立 Real，总体 Uncertain，"
        "certainty 为 null。\n"
        "</reasoning>\n<verdict>\n"
        "{\"verdict\": \"Uncertain\", \"local_manipulation\": \"Uncertain\", "
        "\"suspicious_regions\": [{\"bbox\": [470, 320, 1000, 1000], "
        "\"reason\": \"TruFor 高响应在肩部/衣领，但该处是衣物褶皱和墙面交界，"
        "同区可靠性有差异，缺少内容替换证据。\", \"evidence\": [\"{{TRUFOR_ID}}\"]}], "
        "\"certainty\": null, \"primary_evidence\": [\"{{PROBE_ID}}\", "
        "\"{{TRUFOR_ID}}\"], \"report\": \"PROBE 低档只减弱 AI 生成嫌疑；TruFor 的肩部/"
        "衣领高响应缺少内容替换证据且同区可靠性有差异，局部 Uncertain，总体 Uncertain。\", "
        "\"synthesis\": \"PROBE 低档只减弱整图 AI 生成嫌疑，不建立 Real；TruFor 的肩部/"
        "衣领高分只是候选，原图是衣物褶皱和红墙交界，同区可靠性有差异，局部 Uncertain；"
        "总体 Uncertain。\"}\n</verdict>"))

    set_final(by_script["autosplice__52769__authentic__q95"], (
        "<reasoning>\n"
        "PROBE 的原始分数为 {{PROBE_SCORE}}，位于 [0.0,0.2) 低档，只大幅减弱整图 AI 生成嫌疑，"
        "不建立 Real，也不排除局部编辑。TruFor 的局部分数为 {{TRUFOR_SCORE}}，仅略高于阈值；"
        "面部热区的可靠性图同区偏低，不能把低可靠区域的亮度当成篡改证据。原图面部、"
        "眼镜和西装领口连续，没有清楚的内容替换边界；局部保留 Uncertain，总体也"
        "因局部未解决而保持 Uncertain，certainty 为 null。\n"
        "</reasoning>\n<verdict>\n"
        "{\"verdict\": \"Uncertain\", \"local_manipulation\": \"Uncertain\", "
        "\"suspicious_regions\": [{\"bbox\": [52, 273, 465, 672], "
        "\"reason\": \"TruFor 面部高响应所在区域可靠性偏低，响应不能作为篡改证据。\", "
        "\"evidence\": [\"{{TRUFOR_ID}}\"]}], \"certainty\": null, "
        "\"primary_evidence\": [\"{{PROBE_ID}}\", \"{{TRUFOR_ID}}\"], \"report\": "
        "\"PROBE 低档只减弱 AI 生成嫌疑；TruFor 面部响应同区可靠性偏低，不能据此写 "
        "Tampered，局部 Uncertain，总体 Uncertain。\", \"synthesis\": \"PROBE 低档只减弱"
        "整图 AI 生成嫌疑，不建立 Real；TruFor 面部响应可靠性偏低，原图没有清楚的内容"
        "替换边界，局部 Uncertain；总体 Uncertain。\"}\n</verdict>"))

    # Build a final-target list keyed by sample; update target verdict metadata.
    for sid, script in by_script.items():
        target = final_verdict(script["outputs"][-1])
        target["whole_image_generation"] = target["verdict"]
        script["verdict"] = target

    # Deduplicate manifest by sample_id, preserving v2 order then new rows.
    ordered, seen = [], set()
    for row in manifest:
        if row["sample_id"] in seen:
            continue
        seen.add(row["sample_id"])
        ordered.append(row)
    ordered_scripts = [by_script[row["sample_id"]] for row in ordered]
    (OUT / "manifest.json").write_text(
        json.dumps({"schema": "deep_sft_v2b_manifest/1", "samples": ordered},
                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "candidate_scripts.json").write_text(
        json.dumps({"schema": "deep_sft_v2b_scripts/1",
                    "samples": ordered_scripts}, ensure_ascii=False, indent=2)
        + "\n", encoding="utf-8")
    print(f"wrote {OUT/'manifest.json'} ({len(ordered)} samples)")
    print(f"wrote {OUT/'candidate_scripts.json'} ({len(ordered_scripts)} scripts)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
