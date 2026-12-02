#!/usr/bin/env python3
"""Build the region-evidence deep SFT contrast batch.

13 distinct train-split AutoSplice sources: 7 PIM-needed and 6 close
(Tampered or authentic natural edge).  The assistant text is scripted; the
real PROBE/TruFor/PIM measurements and the region summary are produced by the
runtime.  Masks/truth are review-only and never enter the dialogue.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path("/root/autodl-tmp/innovation_project")
OUT = ROOT / "sft_data/sft_deep_local_20261202/trufor_region_20261202"
SCREENING = ROOT / "sft_data/sft_candidates_20261127/screening/per_sample.csv"

REGION = ("区域内高响应面积约 {{TRUFOR_REGION_HIGH_PCT}}，"
          "区域可靠性均值 {{TRUFOR_REGION_CONF_MEAN}}、"
          "低可靠 {{TRUFOR_REGION_LOWCONF_PCT}}")


def _case(sid, short, group, bbox, visual, suspect, trufor_obs, doubt,
          close_reason="", pim_final="", verdict_reason="", synthesis="",
          report="", certainty="Medium", pim_high="", pim_peak="0.9961",
          final="fake"):
    return dict(sample_id=sid, short_id=short, group=group, bbox=bbox,
                visual=visual, suspect=suspect, trufor_obs=trufor_obs,
                doubt=doubt, close_reason=close_reason, pim_final=pim_final,
                verdict_reason=verdict_reason, synthesis=synthesis,
                report=report, certainty=certainty, pim_high=pim_high,
                pim_peak=pim_peak, final=final)


CASES = [
    _case("autosplice__60430__1__q95", "P1", "pim", [466, 0, 997, 984],
          "男子举着报纸，画面右侧是人物头部/肩部，下方右手捏住报纸边缘；人物轮廓和报纸/背景过渡偏硬。",
          "人物整块可能是后贴内容；右手和人物头部/肩部都需要局部异常与可靠性核对。",
          "TruFor 的主要响应在右手/手腕，该处可靠性偏低；前臂、肩部附近和头部边缘没有同等响应。",
          "TruFor 只测到手腕，未覆盖前臂、肩部附近和头部边缘；这些未覆盖区域会影响局部判断，需要 PIM 复核。",
          pim_final=("TruFor 的局部分数为 {{TRUFOR_SCORE}}，" + REGION +
                     "；主要响应在右手/手腕，该处可靠性偏低。PIM 同区域复核的高响应面积约 13.5%，"
                     "在前臂、肩部附近和头部边缘有额外响应，与 TruFor 的手腕响应、原图人物剪贴边界对齐。"
                     "TruFor 只覆盖手腕，PIM 补出前臂、肩部附近和头部边缘的额外响应，局部按 Tampered；"
                     "整图来源未测，保持 Uncertain。"),
          verdict_reason="TruFor 主要响应在手腕且该处可靠性偏低；PIM 在前臂、肩部附近和头部边缘有额外响应，人物边界与背景不连续。",
          synthesis="TruFor 只覆盖右手/手腕且该处可靠性偏低；PIM 在前臂、肩部附近和头部边缘补出额外响应，局部按 Tampered。整图来源未测，保持 Uncertain，总体因局部篡改判 Fake。",
          report="人物手腕有 TruFor 主要响应但该处可靠性偏低；PIM 在前臂、肩部附近和头部边缘补出额外响应，局部按篡改；整图来源未测，保持不确定。",
          pim_high="13.5%"),
    _case("autosplice__68120__2__q95", "P2", "pim", [0, 48, 988, 989],
          "男子穿深色西装站在浅色背景前；人物头部、肩部和躯干轮廓与背景分离，西装边缘偏硬。",
          "人物整体可能是后贴内容；面部、肩部和躯干都需要局部异常与可靠性核对。",
          "TruFor 的高响应集中在面部/头部；肩部、躯干和手臂没有同等响应。",
          "TruFor 只把面部/头部测成高响应，肩部/躯干仍是疑点；未覆盖区域会影响局部判断，需要 PIM 复核。",
          pim_final=("TruFor 的局部分数为 {{TRUFOR_SCORE}}，" + REGION +
                     "；高响应集中在面部/头部。PIM 同区域复核的高响应面积约 25.0%，"
                     "除头部外，部分肩部和躯干也有响应，补出了 TruFor 未覆盖的肩部/躯干。"
                     "TruFor 面部响应与 PIM 在部分肩部和躯干的响应、原图人物轮廓相互补充，局部按 Tampered；"
                     "整图来源未测，保持 Uncertain。"),
          verdict_reason="TruFor 面部高响应覆盖不足，PIM 除头部外，部分肩部和躯干也有响应；人物轮廓与背景不连续。",
          synthesis="TruFor 只覆盖面部/头部，肩部/躯干仍是疑点；PIM 除头部外，部分肩部和躯干也有响应，局部按 Tampered。整图来源未测，保持 Uncertain，总体因局部篡改判 Fake。",
          report="人物面部有 TruFor 高响应但覆盖不足；PIM 除头部外，部分肩部和躯干也有响应，局部按篡改；整图来源未测，保持不确定。",
          pim_high="25.0%"),
    _case("autosplice__62150__1__q95", "P3", "pim", [3, 39, 752, 992],
          "男子穿白色背心站在红色背景和 Capitals 标志前；人物头部、肩臂和躯干边缘与背景过渡偏硬。",
          "人物整体可能是后贴内容；头部、肩臂和躯干都需要局部异常与可靠性核对。",
          "TruFor 的高响应集中在头部/面部；手臂和躯干边缘没有同等级响应。",
          "TruFor 只把头部/面部测成高响应，肩臂和躯干边缘没有被覆盖；未覆盖部分会影响局部判断，需要 PIM 复核。",
          pim_final=("TruFor 的局部分数为 {{TRUFOR_SCORE}}，" + REGION +
                     "；高响应集中在头部/面部。PIM 同区域复核的高响应面积约 28.1%，覆盖头部、肩臂和躯干。"
                     "TruFor 头部响应与 PIM 的肩臂/躯干响应、原图人物边界互相对上，局部按 Tampered；"
                     "整图来源未测，保持 Uncertain。"),
          verdict_reason="TruFor 头部高响应覆盖不足，PIM 补出头部、肩臂和躯干高响应；人物轮廓与背景不连续。",
          synthesis="TruFor 只覆盖头部/面部，肩臂/躯干边缘仍是疑点；PIM 补出头部、肩臂和躯干高响应，局部按 Tampered。整图来源未测，保持 Uncertain，总体因局部篡改判 Fake。",
          report="人物头部有 TruFor 高响应但覆盖不足；PIM 补出头部、肩臂和躯干高响应，局部按篡改；整图来源未测，保持不确定。",
          pim_high="28.1%"),
    _case("autosplice__71090__1__q95", "N1", "close", [0, 0, 992, 742],
          "仓库前景是一辆盖着浅色篷布的大卡车；篷布大面积平整，边缘和绑带处有折线，篷布与车体/背景交界偏硬。",
          "篷布整体可能有替换/重绘；需要 TruFor 检查篷布主体高响应和可靠性。",
          "TruFor 的高响应覆盖篷布主体，并延伸至上方背景；峰值在篷布边缘/褶皱，区域可靠性高。",
          "",
          close_reason=("TruFor 的局部分数为 {{TRUFOR_SCORE}}，高于阈值；" + REGION +
                        "；高响应覆盖篷布主体，并延伸至上方背景，峰值在篷布边缘和褶皱。未覆盖的少量边缘没有形成独立的高响应疑点，原图篷布边缘/褶皱与热图对齐；PIM 未调用，因为它只返回异常图，不会补出更强的覆盖判据。整图来源未测，保持 Uncertain。"),
          verdict_reason="TruFor 高响应覆盖篷布主体并延伸至上方背景，区域可靠性高，高响应与篷布边缘/褶皱对齐。",
          synthesis="TruFor 高响应覆盖篷布主体并延伸至上方背景，区域可靠性高，原图篷布边界/褶皱与热图对齐，证据足以确认局部 Tampered；PIM 不会提供可靠性图或更强判据，故不调用。整图来源未测，保持 Uncertain，总体因局部篡改判 Fake。",
          report="篷布主体及上方背景有高覆盖、高可靠的 TruFor 高响应，局部按篡改；PIM 未调用；整图来源未测，保持不确定。",
          certainty="High"),
    _case("autosplice__55749__0__q95", "N2", "close", [406, 105, 859, 988],
          "蛇盘在黄色物体上，黄色物体占据画面右侧；物体边缘与背景/蛇身交界偏硬，表面纹理不连续。",
          "黄色物体整体可能是后贴内容；需要 TruFor 检查物体主体高响应与可靠性。",
          "TruFor 的高响应集中在蛇身与黄色物体交界附近；峰值在该交界上缘，区域可靠性高。",
          "",
          close_reason=("TruFor 的局部分数为 {{TRUFOR_SCORE}}，高于阈值；" + REGION +
                        "；高响应集中在蛇身与黄色物体交界附近，峰值在该交界上缘。未覆盖的主要是物体边缘和低响应过渡带，没有形成独立疑点，原图物体轮廓/蛇身接触位置与热图对齐；PIM 未调用，因为它只返回异常图，不会补出更强的覆盖判据。整图来源未测，保持 Uncertain。"),
          verdict_reason="TruFor 高响应集中在蛇身与黄色物体交界附近，区域可靠性高，高响应与物体轮廓/蛇身接触位置对齐。",
          synthesis="TruFor 高响应集中在蛇身与黄色物体交界附近，区域可靠性高，原图物体边界/蛇身关系与热图对齐，证据足以确认局部 Tampered；PIM 不会提供可靠性图或更强判据，故不调用。整图来源未测，保持 Uncertain，总体因局部篡改判 Fake。",
          report="蛇身与黄色物体交界附近有高覆盖、高可靠的 TruFor 高响应，局部按篡改；PIM 未调用；整图来源未测，保持不确定。",
          certainty="High"),
    _case("autosplice__56257__2__q95", "P4", "pim", [94, 83, 957, 972],
          "画面中央是一只长腿蜘蛛，蛛身和腿停在浅色纸面/背景上，蛛身与腿的交界和背景分离。",
          "蜘蛛主体和长腿可能是后贴内容；先测蛛身/腿部区域。",
          "TruFor 的高响应主要在蛛身和右腿根部，部分长腿外缘没有同等响应。",
          "蛛身有高响应，但长腿外缘/纸面接触处没有覆盖；这些未覆盖边缘会影响是否整只蜘蛛为编辑内容，需要 PIM。",
          pim_final=("TruFor 的局部分数为 {{TRUFOR_SCORE}}，" + REGION +
                     "；高响应主要在蛛身和右腿根部。PIM 同区域复核的高响应面积约 49.4%，"
                     "覆盖蛛身和长腿的大部分，与 TruFor 的蛛身响应、原图蜘蛛轮廓对齐。"
                     "TruFor 只覆盖蛛身局部，PIM 补出长腿外缘；局部按 Tampered；整图来源未测，保持 Uncertain。"),
          verdict_reason="TruFor 高响应主要在蛛身，部分长腿外缘未覆盖；PIM 补出长腿外缘响应，蜘蛛轮廓与背景不连续。",
          synthesis="TruFor 只覆盖蛛身/右腿根部，PIM 补出长腿外缘的大部分响应，局部按 Tampered。整图来源未测，保持 Uncertain，总体因局部篡改判 Fake。",
          report="蜘蛛主体有 TruFor 高响应但长腿外缘覆盖不足；PIM 补出长腿外缘响应，局部按篡改；整图来源未测，保持不确定。",
          pim_high="49.4%"),
    _case("autosplice__55107__0__q95", "P5", "pim", [0, 0, 997, 988],
          "浅色衣物/背具的局部，上方有两条肩带和口袋，主体边缘与背景过渡偏硬。",
          "肩带/口袋区域可能是后贴内容；先测该区域的高响应与可靠性。",
          "TruFor 的高响应只在上方肩带/口袋局部，衣物主体和下方边缘没有同等响应。",
          "未覆盖的衣物主体/下方边缘仍影响局部判断；TruFor 覆盖不足，需要 PIM 复核。",
          pim_final=("TruFor 的局部分数为 {{TRUFOR_SCORE}}，" + REGION +
                     "；高响应只在上方肩带/口袋局部。PIM 同区域复核的高响应面积约 9.5%，"
                     "仍只覆盖局部，衣物主体/下方边缘没有得到足够补充；局部按 Uncertain。"
                     "整图来源未测，保持 Uncertain。"),
          verdict_reason="TruFor 与 PIM 都只覆盖上方肩带/口袋局部，衣物主体/下方边缘仍未被覆盖。",
          synthesis="TruFor 低分且只覆盖上方肩带/口袋，PIM 补测仍只覆盖局部，衣物主体/下方边缘未解决；局部按 Uncertain，整图来源未测，总体 Uncertain。",
          report="肩带/口袋局部有高响应，但衣物主体/下方边缘未被 TruFor 或 PIM 覆盖，局部不确定。",
          certainty=None, pim_high="9.5%", pim_peak="0.9804",
          final="uncertain"),
    _case("autosplice__73185__1__q95", "P6", "pim", [50, 0, 882, 992],
          "人物在彩色灯光下，脸、胸部和手臂构成主体，轮廓与暗背景分离。",
          "人物脸/胸/手臂可能是后贴内容；先测该区域的高响应与可靠性。",
          "TruFor 的高响应集中在胸口/前臂一小块，脸和手臂外缘没有同等响应。",
          "未覆盖的脸/手臂外缘会影响局部判断；TruFor 只覆盖胸口局部，需要 PIM 复核。",
          pim_final=("TruFor 的局部分数为 {{TRUFOR_SCORE}}，" + REGION +
                     "；高响应集中在胸口/前臂一小块。PIM 同区域复核的高响应面积约 31.7%，"
                     "覆盖人物身体和部分手臂，与 TruFor 的胸口响应、原图人物轮廓对齐。"
                     "TruFor 只覆盖局部，PIM 补出脸/手臂外缘；局部按 Tampered；整图来源未测，保持 Uncertain。"),
          verdict_reason="TruFor 高响应只覆盖胸口/前臂局部，PIM 补出脸和手臂外缘响应；人物轮廓与暗背景不连续。",
          synthesis="TruFor 只覆盖胸口/前臂局部，PIM 补出脸和手臂外缘响应，局部按 Tampered。整图来源未测，保持 Uncertain，总体因局部篡改判 Fake。",
          report="人物胸口有 TruFor 高响应但覆盖不足；PIM 补出脸和手臂外缘响应，局部按篡改；整图来源未测，保持不确定。",
          pim_high="31.7%"),
    _case("autosplice__49342__0__q95", "P7", "pim", [194, 0, 961, 988],
          "女性在讲台前讲话，面部/颈部和深色背景构成主体，轮廓与背景分离。",
          "面部/颈部可能是后贴内容；先测该区域的高响应与可靠性。",
          "TruFor 的高响应在面部/颈部局部，头顶和肩部没有同等响应。",
          "未覆盖的头顶/肩部会影响局部判断；TruFor 只覆盖面部局部，需要 PIM 复核。",
          pim_final=("TruFor 的局部分数为 {{TRUFOR_SCORE}}，" + REGION +
                     "；高响应在面部/颈部局部。PIM 同区域复核的高响应面积约 44.3%，"
                     "覆盖面部/头部的大部分，与 TruFor 的面部响应、原图人物轮廓对齐。"
                     "TruFor 只覆盖局部，PIM 补出头顶/肩部；局部按 Tampered；整图来源未测，保持 Uncertain。"),
          verdict_reason="TruFor 高响应只覆盖面部/颈部局部，PIM 补出头顶/肩部响应；人物轮廓与背景不连续。",
          synthesis="TruFor 只覆盖面部/颈部局部，PIM 补出头顶/肩部响应，局部按 Tampered。整图来源未测，保持 Uncertain，总体因局部篡改判 Fake。",
          report="人物面部有 TruFor 高响应但覆盖不足；PIM 补出头顶/肩部响应，局部按篡改；整图来源未测，保持不确定。",
          pim_high="44.3%"),
    _case("autosplice__45722__1__q95", "N3", "close", [70, 568, 863, 853],
          "灰阶照片，画面上方一艘舰船，下方一艘深色船体/潜艇横在水面，船体与水面/背景交界偏硬。",
          "下方船体是关键疑点；需要 TruFor 检查船体区域的覆盖和可靠性。",
          "TruFor 的高响应沿下方船体关键轮廓形成一条窄带，覆盖主要疑点；热区不大但区域可靠性高。",
          "",
          close_reason=("TruFor 的局部分数为 {{TRUFOR_SCORE}}，高于阈值；" + REGION +
                        "；高响应虽窄，但覆盖下方船体主体边界这一关键疑点，峰值落在船体轮廓；原图船体/水面关系与热图对齐。未覆盖的少量水面边缘没有形成独立疑点，PIM 不会补出更强的覆盖判据，故不调用；整图来源未测，保持 Uncertain。"),
          verdict_reason="TruFor 的窄高响应覆盖下方船体关键轮廓，区域可靠性高，原图船体/水面关系与热图对齐。",
          synthesis="TruFor 高响应虽窄但覆盖船体关键疑点、区域可靠性高，原图船体/水面关系与热图对齐，局部按 Tampered；PIM 不调用。整图来源未测，保持 Uncertain，总体因局部篡改判 Fake。",
          report="下方船体的关键轮廓有窄而高可靠的 TruFor 高响应，局部按篡改；PIM 未调用；整图来源未测，保持不确定。",
          certainty="High"),
    _case("autosplice__57331__1__q95", "N4", "close", [206, 422, 671, 750],
          "坦克在土路上扬起尘土，炮塔/车体和旁边人物构成主体，边缘与尘土/背景分离。",
          "坦克炮塔/车体是关键疑点；需要 TruFor 检查覆盖和可靠性。",
          "TruFor 的高响应覆盖炮塔/车体主体，区域可靠性高，峰值在炮塔轮廓。",
          "",
          close_reason=("TruFor 的局部分数为 {{TRUFOR_SCORE}}，高于阈值；" + REGION +
                        "；高响应覆盖炮塔/车体主体的关键疑点，原图炮塔/车体边缘与热图对齐。未覆盖的少量尘土边缘没有形成独立疑点，PIM 不会补出更强的覆盖判据，故不调用；整图来源未测，保持 Uncertain。"),
          verdict_reason="TruFor 高响应覆盖炮塔/车体主体，区域可靠性高，原图轮廓与热图对齐。",
          synthesis="TruFor 高响应覆盖炮塔/车体主体且区域可靠性高，原图轮廓与热图对齐，局部按 Tampered；PIM 不调用。整图来源未测，保持 Uncertain，总体因局部篡改判 Fake。",
          report="炮塔/车体主体有高覆盖、高可靠的 TruFor 高响应，局部按篡改；PIM 未调用；整图来源未测，保持不确定。",
          certainty="High"),
    _case("autosplice__60480__authentic__q95", "N5", "close_authentic", [850, 0, 1000, 1000],
          "草地上的狒狒，身体右侧与草地/背景交界，毛发和背景纹理连续。",
          "右侧身体/背景交界可能有局部编辑；先测整图来源，再局部核对边缘。",
          "TruFor 的高响应覆盖右侧自然边缘/身体轮廓，区域可靠性高；原图毛发与草地过渡自然。",
          "",
          close_reason=("PROBE 的整图来源分数为 {{PROBE_SCORE}}，低于阈值，支持 Real；TruFor 的局部分数为 {{TRUFOR_SCORE}}，" + REGION +
                        "；高响应覆盖右侧自然边缘/身体轮廓，原图毛发与草地过渡自然，没有内容替换的硬边。高响应可用自然边缘和毛发纹理解释，PIM 不会补出更强的局部编辑判据，故不调用；局部按 Not tampered。"),
          verdict_reason="TruFor 高响应沿右侧自然边缘/身体轮廓，区域可靠性高；原图毛发与草地过渡自然，无内容替换硬边。",
          synthesis="PROBE 低分支持整图 Real；TruFor 高响应沿自然边缘，区域可靠性高，原图毛发/草地过渡自然，局部按 Not tampered；PIM 不调用。总体 Real。",
          report="整图来源支持真实拍摄；右侧边缘响应可由自然毛发/背景解释，局部无篡改证据。",
          certainty="High", final="real"),
    _case("autosplice__44608__authentic__q95", "N6", "close_authentic", [300, 300, 700, 700],
          "无人机悬停在天空/树线前，机身和旋翼边缘清晰，背景是均匀天空。",
          "无人机机身/旋翼边缘可能有局部编辑；先测整图来源，再局部核对。",
          "TruFor 的高响应覆盖机身/旋翼边缘，区域可靠性高；原图机体结构和背景过渡自然。",
          "",
          close_reason=("PROBE 的整图来源分数为 {{PROBE_SCORE}}，低于阈值，支持 Real；TruFor 的局部分数为 {{TRUFOR_SCORE}}，" + REGION +
                        "；高响应覆盖机身/旋翼边缘，原图机体结构和天空过渡自然，没有内容替换的硬边。高响应可用自然物体边缘解释，PIM 不会补出更强的局部编辑判据，故不调用；局部按 Not tampered。"),
          verdict_reason="TruFor 高响应沿机身/旋翼边缘，区域可靠性高；原图机体结构与天空过渡自然。",
          synthesis="PROBE 低分支持整图 Real；TruFor 高响应沿自然物体边缘，区域可靠性高，原图结构自然，局部按 Not tampered；PIM 不调用。总体 Real。",
          report="整图来源支持真实拍摄；无人机边缘响应可由自然结构解释，局部无篡改证据。",
          certainty="High", final="real"),
]

# Add default final kind for non-authentic cases.
for _c in CASES:
    _c.setdefault("final", "fake")


def _load_screen():
    with SCREENING.open(encoding="utf-8") as handle:
        return {row["sample_id"]: row for row in csv.DictReader(handle)}


def _first_turn(case):
    bbox = case["bbox"]
    if case["group"] == "close_authentic":
        return (
            "<planning>\n"
            f"Suspected Region: {bbox}\n"
            f"Visual Observation: {case['visual']}\n"
            f"Suspected Anomalies: {case['suspect']}\n"
            "Tool Target & Hypothesis: <call_probe></call_probe> —— 先测整图来源，"
            "再局部核对边缘。\n"
            "</planning>\n<call_probe></call_probe>")
    return (
        "<planning>\n"
        f"Suspected Region: {bbox}\n"
        f"Visual Observation: {case['visual']}\n"
        f"Suspected Anomalies: {case['suspect']}\n"
        f"Tool Target & Hypothesis: <call_trufor>{bbox}</call_trufor> —— 先测该区域的"
        "异常响应与可靠性。\n"
        "</planning>\n"
        f"<call_trufor>{bbox}</call_trufor>")


def _second_turn(case):
    """Only for authentic close cases: after PROBE, request TruFor."""
    bbox = case["bbox"]
    return (
        "<planning>\n"
        f"Suspected Region: {bbox}\n"
        f"Visual Observation: {case['visual']}\n"
        f"Suspected Anomalies: {case['suspect']}\n"
        f"Tool Target & Hypothesis: <call_trufor>{bbox}</call_trufor> —— 整图来源已测，"
        "再核对局部边缘的异常与可靠性。\n"
        "</planning>\n"
        f"<call_trufor>{bbox}</call_trufor>")


def _pim_turn(case):
    bbox = case["bbox"]
    return (
        "<planning>\n"
        f"Suspected Region: {bbox}\n"
        f"Visual Observation: {case['trufor_obs']} {REGION}。\n"
        f"Suspected Anomalies: {case['doubt']}\n"
        "Tool Target & Hypothesis: <call_pim></call_pim> —— 同一区域覆盖不足，"
        "调用 PIM 补一张热图复核未覆盖的疑点。\n"
        "</planning>\n<call_pim></call_pim>")


def _verdict(case):
    bbox = case["bbox"]
    if case["group"] == "close_authentic":
        payload = {
            "verdict": "Real",
            "whole_image_generation": "Real",
            "local_manipulation": "Not tampered",
            "suspicious_regions": [],
            "certainty": case["certainty"],
            "primary_evidence": ["probe", "trufor"],
            "synthesis": case["synthesis"],
            "report": case["report"],
        }
        evidence = []
        primary = ["probe", "trufor"]
    elif case["final"] == "uncertain":
        payload = {
            "verdict": "Uncertain",
            "whole_image_generation": "Uncertain",
            "local_manipulation": "Uncertain",
            "suspicious_regions": [{
                "bbox": bbox,
                "reason": case["verdict_reason"],
                "evidence": ["{{TRUFOR_ID}}", "{{PIM_ID}}"],
            }],
            "certainty": None,
            "primary_evidence": ["trufor", "pim"],
            "synthesis": case["synthesis"],
            "report": case["report"],
        }
        evidence = None
        primary = None
    else:
        evidence = (["{{TRUFOR_ID}}"] if case["group"] == "close"
                    else ["{{TRUFOR_ID}}", "{{PIM_ID}}"])
        primary = (["trufor"] if case["group"] == "close"
                   else ["trufor", "pim"])
        payload = {
            "verdict": "Fake",
            "whole_image_generation": "Uncertain",
            "local_manipulation": "Tampered",
            "suspicious_regions": [{
                "bbox": bbox,
                "reason": case["verdict_reason"],
                "evidence": evidence,
            }],
            "certainty": case["certainty"],
            "primary_evidence": primary,
            "synthesis": case["synthesis"],
            "report": case["report"],
        }
    reasoning = (case["pim_final"] if case["group"] == "pim"
                 else case["close_reason"])
    return ("<reasoning>\n" + reasoning + "\n</reasoning>\n"
            "<verdict>\n" + json.dumps(payload, ensure_ascii=False) + "\n</verdict>")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    screen = _load_screen()
    manifest, scripts = [], []
    for case in CASES:
        row = screen[case["sample_id"]]
        manifest.append({
            "sample_id": case["sample_id"], "short_id": case["short_id"],
            "category": ("coverage_partial_pim" if case["group"] == "pim"
                         else "coverage_sufficient_close"),
            "role": "trufor_region_evidence", "split": "train",
            "review_status": "pending", "review_status_label": "待审核",
            "in_training_draft": False,
            "path": row["path"], "source_path": row["source_path"],
            "mask_path": row["mask_path"] or None,
            "ground_truth": row["ground_truth"],
            "whole_truth": row["whole_truth"],
            "local_truth": row["local_truth"],
            "task_truth": {
                "whole_image_generation": ("Real" if case["group"] == "close_authentic"
                                           else "Uncertain"),
                "local_manipulation": ("Not tampered" if case["group"] == "close_authentic"
                                       else "Tampered"),
            },
            "selection_note": case["group"],
            "screening_review_only": {
                "trufor_score": float(row["trufor_score"]),
                "trufor_high_fraction": float(row["high_response_fraction"]),
                "trufor_confidence_mean": float(row["confidence_mean"]),
                "trufor_low_confidence_fraction": float(row["low_confidence_fraction"]),
                "trufor_mask_iou": (float(row["iou"]) if row["iou"] else None),
            },
        })
        outputs = [_first_turn(case)]
        call_order = ["probe"] if case["group"] == "close_authentic" else ["trufor"]
        if case["group"] == "close_authentic":
            outputs.append(_second_turn(case))
            call_order.append("trufor")
        if case["group"] == "pim":
            outputs.append(_pim_turn(case))
            call_order.append("pim")
        outputs.append(_verdict(case))
        scripts.append({"sample_id": case["sample_id"],
                        "call_order": call_order, "outputs": outputs,
                        "verdict": {"verdict": ("Real" if case["group"] == "close_authentic"
                                                  else "Uncertain" if case["final"] == "uncertain"
                                                  else "Fake"),
                                    "whole_image_generation": ("Real" if case["group"] == "close_authentic"
                                                               else "Uncertain"),
                                    "local_manipulation": ("Not tampered" if case["group"] == "close_authentic"
                                                           else "Uncertain" if case["final"] == "uncertain"
                                                           else "Tampered")}})
    (OUT / "manifest.json").write_text(json.dumps({
        "schema": "trufor_region_manifest/1",
        "purpose": "region-aware TruFor evidence contrast",
        "samples": manifest}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "candidate_scripts.json").write_text(json.dumps({
        "schema": "trufor_region_scripts/1",
        "assistant_source": "scripted candidate; real experts at runtime",
        "samples": scripts}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with (OUT / "samples.csv").open("w", newline="", encoding="utf-8") as handle:
        fields = ["short_id", "sample_id", "category", "review_status",
                  "in_training_draft", "ground_truth", "local_truth", "call_order",
                  "path", "mask_path", "trufor_score", "trufor_high_fraction",
                  "trufor_confidence_mean"]
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for sample, script in zip(manifest, scripts):
            row = dict(sample)
            row["call_order"] = "→".join(script["call_order"])
            row.update({key: sample["screening_review_only"].get(key)
                        for key in ("trufor_score", "trufor_high_fraction",
                                    "trufor_confidence_mean")})
            writer.writerow({key: row.get(key) for key in fields})
    print(json.dumps({"out": str(OUT), "samples": len(manifest),
                      "pim": sum("pim" in s["call_order"] for s in scripts),
                      "close": sum("pim" not in s["call_order"] for s in scripts)},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
