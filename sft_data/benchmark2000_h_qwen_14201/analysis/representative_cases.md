# §14.201 H组代表性案例（自动选取，非人工审核）

## H_correct_F_wrong_overall — `3a341694a6e7279be860`

- 真值：{'sample_id': '3a341694a6e7279be860', 'dataset': 'DocTamper', 'module': 'M3_cross_1000', 'truth_group': 'T', 'truth_overall': 'Fake', 'truth_local': 'Tampered', 'content_class': 'document_text', 'content_label': '文档、票据、海报、场景文字', 'era_bin': '2022-2023', 'edit_method': 'document_text_tampering', 'generator': 'unknown_document_tamper', 'mask_kind': 'exact_pixel_binary', 'mask_area_ratio': 0.043037, 'history_unseen_dataset': False}
- 说明：裸Qwen总体正确而F自主快判错误（系统可能引入错误）
- H：formal=Fake/Tampered raw=Fake/Tampered status=ok failure=None elapsed=4.216s tokens=497/83
- H report：图片中文字内容存在明显错误和不合逻辑的表述，如‘Taipei Miltonn on his office desk’（台北米顿在办公桌上），这显然是对‘Taipei’和‘Milton’的错误拼写或误植，属于局部内容篡改。
- H raw output：```
{
  "verdict": "Fake",
  "local": "Tampered",
  "report": "图片中文字内容存在明显错误和不合逻辑的表述，如‘Taipei Miltonn on his office desk’（台北米顿在办公桌上），这显然是对‘Taipei’和‘Milton’的错误拼写或误植，属于局部内容篡改。"
}
```
- A_probe: formal=Real/None raw=Real/None probe=0.04589888080954552 trufor=None order= calls=1 tokens=None/None report=
- B_trufor: formal=None/Not tampered raw=None/Not tampered probe=None trufor=0.04703601822257042 order= calls=1 tokens=None/None report=
- C_pim: formal=None/None raw=None/None probe=None trufor=None order= calls=1 tokens=None/None report=
- F_fast: formal=Real/None raw=Real/None probe=0.045899 trufor=0.047036 order=probe>trufor calls=2 tokens=31544/627 report=整图AI生成倾向低，局部编辑检测无强异常响应，图像为印刷文字，符合真实照片特征。
- G_auto_deep: formal=Real/Not tampered raw=Real/Not tampered probe=0.045899 trufor=0.047036 order=probe>trufor calls=2 tokens=51018/1198 report=图像为印刷文字，排版清晰，无明显合成痕迹；PROBE 低分支持整图为真实，TruFor 无强局部响应，支持无局部编辑。
- D_fixed_dual: formal=Real/Not tampered raw=Real/Not tampered probe=0.045899 trufor=0.047036 order=probe>trufor calls=2 tokens=13949/230 report=图像整体为真实来源，未发现局部编辑或 AI 生成的显著迹象。
- E_fixed_triple: formal=Real/Not tampered raw=Real/Not tampered probe=0.045899 trufor=0.047036 order=probe>trufor>pim calls=3 tokens=43486/1090 report=整图AI生成类预测概率低（0.0459），支持整图为Real；局部编辑检测无强响应，PIM响应区域无自然结构可解释，故判定未被编辑。

## H_wrong_F_correct_overall — `bc0df3d7bf47aae00485`

- 真值：{'sample_id': 'bc0df3d7bf47aae00485', 'dataset': 'Chameleon', 'module': 'M1_whole_400', 'truth_group': 'G', 'truth_overall': 'Fake', 'truth_local': 'Not tampered', 'content_class': 'person_face', 'content_label': '人物、人脸', 'era_bin': '2024-2026', 'edit_method': 'full_generation', 'generator': 'unknown', 'mask_kind': 'none', 'mask_area_ratio': None, 'history_unseen_dataset': True}
- 说明：裸Qwen总体错误/弃权而F自主快判挽回
- H：formal=Real/Not tampered raw=Real/Not tampered status=ok failure=None elapsed=4.6077s tokens=2545/63
- H report：画面呈现自然的海景与人物光影，发丝、衣物褶皱、沙滩纹理与日落光晕过渡自然，无明显AI生成痕迹或局部编辑痕迹。
- H raw output：```
{
  "verdict": "Real",
  "local": "Not tampered",
  "report": "画面呈现自然的海景与人物光影，发丝、衣物褶皱、沙滩纹理与日落光晕过渡自然，无明显AI生成痕迹或局部编辑痕迹。"
}
```
- A_probe: formal=Fake/None raw=Fake/None probe=0.9945658445358276 trufor=None order= calls=1 tokens=None/None report=
- B_trufor: formal=None/Tampered raw=None/Tampered probe=None trufor=0.8068327903747559 order= calls=1 tokens=None/None report=
- C_pim: formal=None/None raw=None/None probe=None trufor=None order= calls=1 tokens=None/None report=
- F_fast: formal=Fake/None raw=Fake/None probe=0.994566 trufor=None order=probe calls=1 tokens=19143/344 report=整图AI生成倾向检测呈现高分（0.99），支持整体为AI生成；局部编辑未测但不影响整体结论。
- G_auto_deep: formal=Fake/Tampered raw=Fake/Tampered probe=0.994566 trufor=0.806833 order=probe>trufor calls=2 tokens=70534/1328 report=整图AI生成（PROBE高分0.9946），局部编辑（TruFor强响应0.921+高可靠性0.768，面部区域）；PIM未测量但不影响结论。
- D_fixed_dual: formal=Fake/Tampered raw=Fake/Tampered probe=0.994566 trufor=0.806833 order=probe>trufor calls=2 tokens=22001/509 report=整图 AI 生成嫌疑极高（PROBE 0.9946），局部面部及肩部区域存在强篡改证据（TruFor c1 响应 0.921，可靠性 0.768），整体判定为 Fake。
- E_fixed_triple: formal=Fake/Tampered raw=Fake/Tampered probe=0.994566 trufor=0.806833 order=probe>trufor>pim calls=3 tokens=33629/563 report=图像整体为 AI 生成，局部存在编辑痕迹，主要异常区域位于人物面部及上半身，证据充分支持整体 Fake 与局部 Tampered。

## H_correct_G_wrong_overall — `3a341694a6e7279be860`

- 真值：{'sample_id': '3a341694a6e7279be860', 'dataset': 'DocTamper', 'module': 'M3_cross_1000', 'truth_group': 'T', 'truth_overall': 'Fake', 'truth_local': 'Tampered', 'content_class': 'document_text', 'content_label': '文档、票据、海报、场景文字', 'era_bin': '2022-2023', 'edit_method': 'document_text_tampering', 'generator': 'unknown_document_tamper', 'mask_kind': 'exact_pixel_binary', 'mask_area_ratio': 0.043037, 'history_unseen_dataset': False}
- 说明：裸Qwen总体正确而G自主深判错误
- H：formal=Fake/Tampered raw=Fake/Tampered status=ok failure=None elapsed=4.216s tokens=497/83
- H report：图片中文字内容存在明显错误和不合逻辑的表述，如‘Taipei Miltonn on his office desk’（台北米顿在办公桌上），这显然是对‘Taipei’和‘Milton’的错误拼写或误植，属于局部内容篡改。
- H raw output：```
{
  "verdict": "Fake",
  "local": "Tampered",
  "report": "图片中文字内容存在明显错误和不合逻辑的表述，如‘Taipei Miltonn on his office desk’（台北米顿在办公桌上），这显然是对‘Taipei’和‘Milton’的错误拼写或误植，属于局部内容篡改。"
}
```
- A_probe: formal=Real/None raw=Real/None probe=0.04589888080954552 trufor=None order= calls=1 tokens=None/None report=
- B_trufor: formal=None/Not tampered raw=None/Not tampered probe=None trufor=0.04703601822257042 order= calls=1 tokens=None/None report=
- C_pim: formal=None/None raw=None/None probe=None trufor=None order= calls=1 tokens=None/None report=
- F_fast: formal=Real/None raw=Real/None probe=0.045899 trufor=0.047036 order=probe>trufor calls=2 tokens=31544/627 report=整图AI生成倾向低，局部编辑检测无强异常响应，图像为印刷文字，符合真实照片特征。
- G_auto_deep: formal=Real/Not tampered raw=Real/Not tampered probe=0.045899 trufor=0.047036 order=probe>trufor calls=2 tokens=51018/1198 report=图像为印刷文字，排版清晰，无明显合成痕迹；PROBE 低分支持整图为真实，TruFor 无强局部响应，支持无局部编辑。
- D_fixed_dual: formal=Real/Not tampered raw=Real/Not tampered probe=0.045899 trufor=0.047036 order=probe>trufor calls=2 tokens=13949/230 report=图像整体为真实来源，未发现局部编辑或 AI 生成的显著迹象。
- E_fixed_triple: formal=Real/Not tampered raw=Real/Not tampered probe=0.045899 trufor=0.047036 order=probe>trufor>pim calls=3 tokens=43486/1090 report=整图AI生成类预测概率低（0.0459），支持整图为Real；局部编辑检测无强响应，PIM响应区域无自然结构可解释，故判定未被编辑。

## H_wrong_G_correct_overall — `bc0df3d7bf47aae00485`

- 真值：{'sample_id': 'bc0df3d7bf47aae00485', 'dataset': 'Chameleon', 'module': 'M1_whole_400', 'truth_group': 'G', 'truth_overall': 'Fake', 'truth_local': 'Not tampered', 'content_class': 'person_face', 'content_label': '人物、人脸', 'era_bin': '2024-2026', 'edit_method': 'full_generation', 'generator': 'unknown', 'mask_kind': 'none', 'mask_area_ratio': None, 'history_unseen_dataset': True}
- 说明：裸Qwen总体错误/弃权而G自主深判挽回
- H：formal=Real/Not tampered raw=Real/Not tampered status=ok failure=None elapsed=4.6077s tokens=2545/63
- H report：画面呈现自然的海景与人物光影，发丝、衣物褶皱、沙滩纹理与日落光晕过渡自然，无明显AI生成痕迹或局部编辑痕迹。
- H raw output：```
{
  "verdict": "Real",
  "local": "Not tampered",
  "report": "画面呈现自然的海景与人物光影，发丝、衣物褶皱、沙滩纹理与日落光晕过渡自然，无明显AI生成痕迹或局部编辑痕迹。"
}
```
- A_probe: formal=Fake/None raw=Fake/None probe=0.9945658445358276 trufor=None order= calls=1 tokens=None/None report=
- B_trufor: formal=None/Tampered raw=None/Tampered probe=None trufor=0.8068327903747559 order= calls=1 tokens=None/None report=
- C_pim: formal=None/None raw=None/None probe=None trufor=None order= calls=1 tokens=None/None report=
- F_fast: formal=Fake/None raw=Fake/None probe=0.994566 trufor=None order=probe calls=1 tokens=19143/344 report=整图AI生成倾向检测呈现高分（0.99），支持整体为AI生成；局部编辑未测但不影响整体结论。
- G_auto_deep: formal=Fake/Tampered raw=Fake/Tampered probe=0.994566 trufor=0.806833 order=probe>trufor calls=2 tokens=70534/1328 report=整图AI生成（PROBE高分0.9946），局部编辑（TruFor强响应0.921+高可靠性0.768，面部区域）；PIM未测量但不影响结论。
- D_fixed_dual: formal=Fake/Tampered raw=Fake/Tampered probe=0.994566 trufor=0.806833 order=probe>trufor calls=2 tokens=22001/509 report=整图 AI 生成嫌疑极高（PROBE 0.9946），局部面部及肩部区域存在强篡改证据（TruFor c1 响应 0.921，可靠性 0.768），整体判定为 Fake。
- E_fixed_triple: formal=Fake/Tampered raw=Fake/Tampered probe=0.994566 trufor=0.806833 order=probe>trufor>pim calls=3 tokens=33629/563 report=图像整体为 AI 生成，局部存在编辑痕迹，主要异常区域位于人物面部及上半身，证据充分支持整体 Fake 与局部 Tampered。

## H_wrong_D_correct_local — `bc9ef3c0017a2d091efa`

- 真值：{'sample_id': 'bc9ef3c0017a2d091efa', 'dataset': 'AIGI-Bench', 'module': 'M3_cross_1000', 'truth_group': 'G', 'truth_overall': 'Fake', 'truth_local': 'Not tampered', 'content_class': 'nature_animals_plants', 'content_label': '风景、动物、植物', 'era_bin': '2024-2026', 'edit_method': 'full_generation', 'generator': 'DALLE-3', 'mask_kind': 'none', 'mask_area_ratio': None, 'history_unseen_dataset': True}
- 说明：裸Qwen局部错误而D固定双专家局部挽回
- H：formal=Uncertain/Uncertain raw=Uncertain/Uncertain status=ok failure=None elapsed=4.2142s tokens=1265/84
- H report：画面呈现高度理想化的自然景观，雾气、倒影与云层的色彩过渡非常均匀，缺乏真实摄影中常见的噪点、镜头畸变或细微纹理不一致，但无法确认是AI生成还是后期合成，亦无明确篡改痕迹可辨。
- H raw output：```
{
  "verdict": "Uncertain",
  "local": "Uncertain",
  "report": "画面呈现高度理想化的自然景观，雾气、倒影与云层的色彩过渡非常均匀，缺乏真实摄影中常见的噪点、镜头畸变或细微纹理不一致，但无法确认是AI生成还是后期合成，亦无明确篡改痕迹可辨。"
}
```
- A_probe: formal=Fake/None raw=Fake/None probe=0.99962317943573 trufor=None order= calls=1 tokens=None/None report=
- B_trufor: formal=None/Not tampered raw=None/Not tampered probe=None trufor=0.45135316252708435 order= calls=1 tokens=None/None report=
- C_pim: formal=None/None raw=None/None probe=None trufor=None order= calls=1 tokens=None/None report=
- F_fast: formal=Fake/None raw=Fake/None probe=0.999623 trufor=None order=probe calls=1 tokens=15281/301 report=整图AI生成倾向检测呈现极高分数，支持为AI生成；局部编辑未测但不影响整体结论。
- G_auto_deep: formal=Fake/Tampered raw=Fake/Tampered probe=0.999623 trufor=0.451353 order=probe>trufor calls=2 tokens=80806/3607 report=图像整体为AI生成，局部存在编辑痕迹，主要疑点位于云层与湖面交界处，该区域的高响应与原图中云层的‘完美’形态和湖面的‘理想化’反射相吻合，符合AI生成图像的典型特征，且无自然结构解释。
- D_fixed_dual: formal=Fake/Not tampered raw=Fake/Not tampered probe=0.999623 trufor=0.451353 order=probe>trufor calls=2 tokens=64335/1685 report=图像整体高度疑似AI生成（PROBE高分支持），局部未发现足够证据支持编辑（TruFor未达强候选标准）
- E_fixed_triple: formal=Fake/Not tampered raw=Fake/Not tampered probe=0.999623 trufor=0.451353 order=probe>trufor>pim calls=3 tokens=55366/893 report=图像整体为AI生成，局部无编辑痕迹。

## H_correct_G_wrong_local — `3a341694a6e7279be860`

- 真值：{'sample_id': '3a341694a6e7279be860', 'dataset': 'DocTamper', 'module': 'M3_cross_1000', 'truth_group': 'T', 'truth_overall': 'Fake', 'truth_local': 'Tampered', 'content_class': 'document_text', 'content_label': '文档、票据、海报、场景文字', 'era_bin': '2022-2023', 'edit_method': 'document_text_tampering', 'generator': 'unknown_document_tamper', 'mask_kind': 'exact_pixel_binary', 'mask_area_ratio': 0.043037, 'history_unseen_dataset': False}
- 说明：裸Qwen局部正确而G自主深判局部错误
- H：formal=Fake/Tampered raw=Fake/Tampered status=ok failure=None elapsed=4.216s tokens=497/83
- H report：图片中文字内容存在明显错误和不合逻辑的表述，如‘Taipei Miltonn on his office desk’（台北米顿在办公桌上），这显然是对‘Taipei’和‘Milton’的错误拼写或误植，属于局部内容篡改。
- H raw output：```
{
  "verdict": "Fake",
  "local": "Tampered",
  "report": "图片中文字内容存在明显错误和不合逻辑的表述，如‘Taipei Miltonn on his office desk’（台北米顿在办公桌上），这显然是对‘Taipei’和‘Milton’的错误拼写或误植，属于局部内容篡改。"
}
```
- A_probe: formal=Real/None raw=Real/None probe=0.04589888080954552 trufor=None order= calls=1 tokens=None/None report=
- B_trufor: formal=None/Not tampered raw=None/Not tampered probe=None trufor=0.04703601822257042 order= calls=1 tokens=None/None report=
- C_pim: formal=None/None raw=None/None probe=None trufor=None order= calls=1 tokens=None/None report=
- F_fast: formal=Real/None raw=Real/None probe=0.045899 trufor=0.047036 order=probe>trufor calls=2 tokens=31544/627 report=整图AI生成倾向低，局部编辑检测无强异常响应，图像为印刷文字，符合真实照片特征。
- G_auto_deep: formal=Real/Not tampered raw=Real/Not tampered probe=0.045899 trufor=0.047036 order=probe>trufor calls=2 tokens=51018/1198 report=图像为印刷文字，排版清晰，无明显合成痕迹；PROBE 低分支持整图为真实，TruFor 无强局部响应，支持无局部编辑。
- D_fixed_dual: formal=Real/Not tampered raw=Real/Not tampered probe=0.045899 trufor=0.047036 order=probe>trufor calls=2 tokens=13949/230 report=图像整体为真实来源，未发现局部编辑或 AI 生成的显著迹象。
- E_fixed_triple: formal=Real/Not tampered raw=Real/Not tampered probe=0.045899 trufor=0.047036 order=probe>trufor>pim calls=3 tokens=43486/1090 report=整图AI生成类预测概率低（0.0459），支持整图为Real；局部编辑检测无强响应，PIM响应区域无自然结构可解释，故判定未被编辑。

## H_correct_E_wrong_local — `3a341694a6e7279be860`

- 真值：{'sample_id': '3a341694a6e7279be860', 'dataset': 'DocTamper', 'module': 'M3_cross_1000', 'truth_group': 'T', 'truth_overall': 'Fake', 'truth_local': 'Tampered', 'content_class': 'document_text', 'content_label': '文档、票据、海报、场景文字', 'era_bin': '2022-2023', 'edit_method': 'document_text_tampering', 'generator': 'unknown_document_tamper', 'mask_kind': 'exact_pixel_binary', 'mask_area_ratio': 0.043037, 'history_unseen_dataset': False}
- 说明：裸Qwen局部正确而E固定三专家局部错误
- H：formal=Fake/Tampered raw=Fake/Tampered status=ok failure=None elapsed=4.216s tokens=497/83
- H report：图片中文字内容存在明显错误和不合逻辑的表述，如‘Taipei Miltonn on his office desk’（台北米顿在办公桌上），这显然是对‘Taipei’和‘Milton’的错误拼写或误植，属于局部内容篡改。
- H raw output：```
{
  "verdict": "Fake",
  "local": "Tampered",
  "report": "图片中文字内容存在明显错误和不合逻辑的表述，如‘Taipei Miltonn on his office desk’（台北米顿在办公桌上），这显然是对‘Taipei’和‘Milton’的错误拼写或误植，属于局部内容篡改。"
}
```
- A_probe: formal=Real/None raw=Real/None probe=0.04589888080954552 trufor=None order= calls=1 tokens=None/None report=
- B_trufor: formal=None/Not tampered raw=None/Not tampered probe=None trufor=0.04703601822257042 order= calls=1 tokens=None/None report=
- C_pim: formal=None/None raw=None/None probe=None trufor=None order= calls=1 tokens=None/None report=
- F_fast: formal=Real/None raw=Real/None probe=0.045899 trufor=0.047036 order=probe>trufor calls=2 tokens=31544/627 report=整图AI生成倾向低，局部编辑检测无强异常响应，图像为印刷文字，符合真实照片特征。
- G_auto_deep: formal=Real/Not tampered raw=Real/Not tampered probe=0.045899 trufor=0.047036 order=probe>trufor calls=2 tokens=51018/1198 report=图像为印刷文字，排版清晰，无明显合成痕迹；PROBE 低分支持整图为真实，TruFor 无强局部响应，支持无局部编辑。
- D_fixed_dual: formal=Real/Not tampered raw=Real/Not tampered probe=0.045899 trufor=0.047036 order=probe>trufor calls=2 tokens=13949/230 report=图像整体为真实来源，未发现局部编辑或 AI 生成的显著迹象。
- E_fixed_triple: formal=Real/Not tampered raw=Real/Not tampered probe=0.045899 trufor=0.047036 order=probe>trufor>pim calls=3 tokens=43486/1090 report=整图AI生成类预测概率低（0.0459），支持整图为Real；局部编辑检测无强响应，PIM响应区域无自然结构可解释，故判定未被编辑。

## H_abstain_but_F_correct — `bc9ef3c0017a2d091efa`

- 真值：{'sample_id': 'bc9ef3c0017a2d091efa', 'dataset': 'AIGI-Bench', 'module': 'M3_cross_1000', 'truth_group': 'G', 'truth_overall': 'Fake', 'truth_local': 'Not tampered', 'content_class': 'nature_animals_plants', 'content_label': '风景、动物、植物', 'era_bin': '2024-2026', 'edit_method': 'full_generation', 'generator': 'DALLE-3', 'mask_kind': 'none', 'mask_area_ratio': None, 'history_unseen_dataset': True}
- 说明：裸Qwen弃权而F给出正确结论
- H：formal=Uncertain/Uncertain raw=Uncertain/Uncertain status=ok failure=None elapsed=4.2142s tokens=1265/84
- H report：画面呈现高度理想化的自然景观，雾气、倒影与云层的色彩过渡非常均匀，缺乏真实摄影中常见的噪点、镜头畸变或细微纹理不一致，但无法确认是AI生成还是后期合成，亦无明确篡改痕迹可辨。
- H raw output：```
{
  "verdict": "Uncertain",
  "local": "Uncertain",
  "report": "画面呈现高度理想化的自然景观，雾气、倒影与云层的色彩过渡非常均匀，缺乏真实摄影中常见的噪点、镜头畸变或细微纹理不一致，但无法确认是AI生成还是后期合成，亦无明确篡改痕迹可辨。"
}
```
- A_probe: formal=Fake/None raw=Fake/None probe=0.99962317943573 trufor=None order= calls=1 tokens=None/None report=
- B_trufor: formal=None/Not tampered raw=None/Not tampered probe=None trufor=0.45135316252708435 order= calls=1 tokens=None/None report=
- C_pim: formal=None/None raw=None/None probe=None trufor=None order= calls=1 tokens=None/None report=
- F_fast: formal=Fake/None raw=Fake/None probe=0.999623 trufor=None order=probe calls=1 tokens=15281/301 report=整图AI生成倾向检测呈现极高分数，支持为AI生成；局部编辑未测但不影响整体结论。
- G_auto_deep: formal=Fake/Tampered raw=Fake/Tampered probe=0.999623 trufor=0.451353 order=probe>trufor calls=2 tokens=80806/3607 report=图像整体为AI生成，局部存在编辑痕迹，主要疑点位于云层与湖面交界处，该区域的高响应与原图中云层的‘完美’形态和湖面的‘理想化’反射相吻合，符合AI生成图像的典型特征，且无自然结构解释。
- D_fixed_dual: formal=Fake/Not tampered raw=Fake/Not tampered probe=0.999623 trufor=0.451353 order=probe>trufor calls=2 tokens=64335/1685 report=图像整体高度疑似AI生成（PROBE高分支持），局部未发现足够证据支持编辑（TruFor未达强候选标准）
- E_fixed_triple: formal=Fake/Not tampered raw=Fake/Not tampered probe=0.999623 trufor=0.451353 order=probe>trufor>pim calls=3 tokens=55366/893 report=图像整体为AI生成，局部无编辑痕迹。

## hidden_local_edit_B_correct_H_wrong — `60c23ef47ac6a10d4e33`

- 真值：{'sample_id': '60c23ef47ac6a10d4e33', 'dataset': 'OpenForensics', 'module': 'M3_cross_1000', 'truth_group': 'T', 'truth_overall': 'Fake', 'truth_local': 'Tampered', 'content_class': 'person_face', 'content_label': '人物、人脸', 'era_bin': '2017-2021', 'edit_method': 'face_manipulation', 'generator': 'real/synthetic face (OpenForensics)', 'mask_kind': 'polygon_rasterized', 'mask_area_ratio': 0.031997, 'history_unseen_dataset': False}
- 说明：局部篡改T：裸Qwen未正确识别而TruFor单专家正确
- H：formal=Real/Not tampered raw=Real/Not tampered status=ok failure=None elapsed=3.4062s tokens=977/54
- H report：画面中人物表情、光影过渡、衣物纹理及毛绒小物件细节自然，无明显AI生成或局部篡改痕迹。
- H raw output：```
{
  "verdict": "Real",
  "local": "Not tampered",
  "report": "画面中人物表情、光影过渡、衣物纹理及毛绒小物件细节自然，无明显AI生成或局部篡改痕迹。"
}
```
- A_probe: formal=Real/None raw=Real/None probe=0.016784513369202614 trufor=None order= calls=1 tokens=None/None report=
- B_trufor: formal=None/Tampered raw=None/Tampered probe=None trufor=0.9914085268974304 order= calls=1 tokens=None/None report=
- C_pim: formal=None/None raw=None/None probe=None trufor=None order= calls=1 tokens=None/None report=
- F_fast: formal=Real/None raw=Real/None probe=0.016785 trufor=0.991409 order=probe>trufor calls=2 tokens=35479/638 report=整图AI生成倾向极低（probe原始分0.0168，低分段），且局部高响应区域与自然结构无冲突，无证据支持局部编辑，支持为真实拍摄。
- G_auto_deep: formal=Fake/Tampered raw=Fake/Tampered probe=0.016785 trufor=0.991409 order=probe>trufor calls=2 tokens=41169/879 report=图像整体为AI生成倾向低（probe 0.0168），但局部编辑检测（TruFor）在男性面部下半部分发现强候选（响应 0.954，可靠性 0.843），原图无结构可解释该响应，故判定为局部编辑。整体为Fake，局部为Tampered。
- D_fixed_dual: formal=Fake/Tampered raw=Fake/Tampered probe=0.016785 trufor=0.991409 order=probe>trufor calls=2 tokens=16675/552 report=图像整体为真实拍摄（PROBE 低档），但局部存在篡改（TruFor 强候选 c1，原图无自然结构解释），因此整体判定为 Fake。
- E_fixed_triple: formal=Fake/Tampered raw=Fake/Tampered probe=0.016785 trufor=0.991409 order=probe>trufor>pim calls=3 tokens=45293/793 report=图像整体为真实拍摄，但局部存在编辑嫌疑，主要集中在 [131, 623, 403, 776] 区域。

## hidden_local_edit_G_correct_H_wrong — `60c23ef47ac6a10d4e33`

- 真值：{'sample_id': '60c23ef47ac6a10d4e33', 'dataset': 'OpenForensics', 'module': 'M3_cross_1000', 'truth_group': 'T', 'truth_overall': 'Fake', 'truth_local': 'Tampered', 'content_class': 'person_face', 'content_label': '人物、人脸', 'era_bin': '2017-2021', 'edit_method': 'face_manipulation', 'generator': 'real/synthetic face (OpenForensics)', 'mask_kind': 'polygon_rasterized', 'mask_area_ratio': 0.031997, 'history_unseen_dataset': False}
- 说明：隐性局部编辑掩码子集：G局部正确而裸Qwen错误
- H：formal=Real/Not tampered raw=Real/Not tampered status=ok failure=None elapsed=3.4062s tokens=977/54
- H report：画面中人物表情、光影过渡、衣物纹理及毛绒小物件细节自然，无明显AI生成或局部篡改痕迹。
- H raw output：```
{
  "verdict": "Real",
  "local": "Not tampered",
  "report": "画面中人物表情、光影过渡、衣物纹理及毛绒小物件细节自然，无明显AI生成或局部篡改痕迹。"
}
```
- A_probe: formal=Real/None raw=Real/None probe=0.016784513369202614 trufor=None order= calls=1 tokens=None/None report=
- B_trufor: formal=None/Tampered raw=None/Tampered probe=None trufor=0.9914085268974304 order= calls=1 tokens=None/None report=
- C_pim: formal=None/None raw=None/None probe=None trufor=None order= calls=1 tokens=None/None report=
- F_fast: formal=Real/None raw=Real/None probe=0.016785 trufor=0.991409 order=probe>trufor calls=2 tokens=35479/638 report=整图AI生成倾向极低（probe原始分0.0168，低分段），且局部高响应区域与自然结构无冲突，无证据支持局部编辑，支持为真实拍摄。
- G_auto_deep: formal=Fake/Tampered raw=Fake/Tampered probe=0.016785 trufor=0.991409 order=probe>trufor calls=2 tokens=41169/879 report=图像整体为AI生成倾向低（probe 0.0168），但局部编辑检测（TruFor）在男性面部下半部分发现强候选（响应 0.954，可靠性 0.843），原图无结构可解释该响应，故判定为局部编辑。整体为Fake，局部为Tampered。
- D_fixed_dual: formal=Fake/Tampered raw=Fake/Tampered probe=0.016785 trufor=0.991409 order=probe>trufor calls=2 tokens=16675/552 report=图像整体为真实拍摄（PROBE 低档），但局部存在篡改（TruFor 强候选 c1，原图无自然结构解释），因此整体判定为 Fake。
- E_fixed_triple: formal=Fake/Tampered raw=Fake/Tampered probe=0.016785 trufor=0.991409 order=probe>trufor>pim calls=3 tokens=45293/793 report=图像整体为真实拍摄，但局部存在编辑嫌疑，主要集中在 [131, 623, 403, 776] 区域。

## whole_generated_H_correct — `8dedb21f089f8deb71de`

- 真值：{'sample_id': '8dedb21f089f8deb71de', 'dataset': 'Synthbuster/RAISE-1k', 'module': 'M3_cross_1000', 'truth_group': 'G', 'truth_overall': 'Fake', 'truth_local': 'Not tampered', 'content_class': 'nature_animals_plants', 'content_label': '风景、动物、植物', 'era_bin': '2022-2023', 'edit_method': 'full_generation', 'generator': 'dalle3', 'mask_kind': 'none', 'mask_area_ratio': None, 'history_unseen_dataset': True}
- 说明：整图生成G：裸Qwen总体正确代表案例
- H：formal=Fake/Tampered raw=Fake/Tampered status=ok failure=None elapsed=4.3357s tokens=1265/78
- H report：画面中牛的形态与环境比例不协调，牛的毛发与背景山峦的光影关系不自然，且牛与前景树木、远处山脉的透视关系存在明显AI生成痕迹，疑似局部内容被篡改或整体AI合成。
- H raw output：```
{
  "verdict": "Fake",
  "local": "Tampered",
  "report": "画面中牛的形态与环境比例不协调，牛的毛发与背景山峦的光影关系不自然，且牛与前景树木、远处山脉的透视关系存在明显AI生成痕迹，疑似局部内容被篡改或整体AI合成。"
}
```
- A_probe: formal=Fake/None raw=Fake/None probe=0.9992057681083679 trufor=None order= calls=1 tokens=None/None report=
- B_trufor: formal=None/Not tampered raw=None/Not tampered probe=None trufor=0.1748206615447998 order= calls=1 tokens=None/None report=
- C_pim: formal=None/None raw=None/None probe=None trufor=None order= calls=1 tokens=None/None report=
- F_fast: formal=Fake/None raw=Fake/None probe=0.999206 trufor=None order=probe calls=1 tokens=15335/373 report=整图AI生成倾向极高（probe原始分0.9992，属高档），支持整体为AI生成；局部编辑未测但不影响整体结论。
- G_auto_deep: formal=Fake/Not tampered raw=Fake/Not tampered probe=0.999206 trufor=0.174821 order=probe>trufor>pim calls=3 tokens=124063/2808 report=图像整体为AI生成，PROBE工具返回高分（0.9992），支持整图AI生成。局部编辑检测分数低（0.1748），且返回的候选响应区域在原图中看起来自然，没有明显的编辑痕迹，因此判断图像没有局部编辑。
- D_fixed_dual: formal=Fake/Uncertain raw=Fake/Uncertain probe=0.999206 trufor=0.174821 order=probe>trufor calls=2 tokens=19869/491 report=整图由AI生成（PROBE高分支持），局部无足够证据支持编辑或未编辑（TruFor低分且无强候选）
- E_fixed_triple: formal=Fake/Not tampered raw=Fake/Not tampered probe=0.999206 trufor=0.174821 order=probe>trufor>pim calls=3 tokens=58015/1063 report=图像整体为AI生成，PROBE高分支持；局部无编辑证据，TruFor与PIM候选响应中等、可靠性中等且无原图结构解释，故判局部未被篡改。

