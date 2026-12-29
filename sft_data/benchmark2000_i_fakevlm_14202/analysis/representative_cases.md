# §14.202 I组FakeVLM代表性案例（自动选取，非人工审核）

## I_correct_H_wrong_overall — `bc0df3d7bf47aae00485`

- 真值：{'sample_id': 'bc0df3d7bf47aae00485', 'dataset': 'Chameleon', 'module': 'M1_whole_400', 'truth_group': 'G', 'truth_overall': 'Fake', 'truth_local': 'Not tampered', 'content_class': 'person_face', 'content_label': '人物、人脸', 'era_bin': '2024-2026', 'edit_method': 'full_generation', 'generator': 'unknown', 'mask_kind': 'none', 'mask_area_ratio': None, 'history_unseen_dataset': True}
- 说明：FakeVLM总体正确而H裸Qwen错误
- I：official=Fake sens=Fake outcome=normal_classification_and_explanation explanation=True trunc=False abn=False rep=False elapsed=1.498s tokens=42
- I 原文：```
   This is a fake image. (The image exhibits underlying characteristic inconsistencies in its features that suggest it is artificially created, despite the absence of obvious artifacts or direct signs of composition.) 
```
- H：formal=Real/Not tampered status=ok report=画面呈现自然的海景与人物光影，发丝、衣物褶皱、沙滩纹理与日落光晕过渡自然，无明显AI生成痕迹或局部编辑痕迹。
- F：formal=Fake report=整图AI生成倾向检测呈现高分（0.99），支持整体为AI生成；局部编辑未测但不影响整体结论。
- G：formal=Fake/Tampered report=整图AI生成（PROBE高分0.9946），局部编辑（TruFor强响应0.921+高可靠性0.768，面部区域）；PIM未测量但不影响结论。

## H_correct_I_wrong_overall — `b849f4e26022bd59f168`

- 真值：{'sample_id': 'b849f4e26022bd59f168', 'dataset': 'Chameleon', 'module': 'M3_cross_1000', 'truth_group': 'R', 'truth_overall': 'Real', 'truth_local': 'Not tampered', 'content_class': 'architecture_city_transport', 'content_label': '建筑、城市、交通', 'era_bin': '2024-2026', 'edit_method': 'none', 'generator': 'real', 'mask_kind': 'none', 'mask_area_ratio': None, 'history_unseen_dataset': True}
- 说明：H裸Qwen总体正确而FakeVLM错误/UNPARSEABLE
- I：official=Fake sens=Fake outcome=normal_classification_and_explanation explanation=True trunc=False abn=False rep=False elapsed=1.498s tokens=42
- I 原文：```
   This is a fake image. (The image exhibits underlying characteristic inconsistencies in its features that suggest it is artificially created, despite the absence of obvious artifacts or direct signs of composition.) 
```
- H：formal=Real/Not tampered status=ok report=镜中反射的山景与车窗、天空云层细节自然，边缘过渡合理，无明显AI生成或局部篡改痕迹。
- F：formal=Uncertain report=整图AI生成倾向低，但未测量局部编辑，无法排除局部修改可能。
- G：formal=Real/Not tampered report=图像整体为真实拍摄，PROBE 分数极低支持真实，TruFor 未发现足够证据支持局部编辑，故局部状态为 Not tampered。

## I_correct_F_wrong_overall — `ca7ff77fd7b70731444f`

- 真值：{'sample_id': 'ca7ff77fd7b70731444f', 'dataset': 'FFHQ-FM-Diffusion', 'module': 'M3_cross_1000', 'truth_group': 'T', 'truth_overall': 'Fake', 'truth_local': 'Tampered', 'content_class': 'person_face', 'content_label': '人物、人脸', 'era_bin': '2022-2023', 'edit_method': 'diffusion_face_edit', 'generator': 'Diffusion face edit', 'mask_kind': 'exact_pixel_binary', 'mask_area_ratio': 0.066294, 'history_unseen_dataset': False}
- 说明：FakeVLM总体正确而F自主快判错误
- I：official=Fake sens=Fake outcome=normal_classification_and_explanation explanation=True trunc=False abn=False rep=False elapsed=1.498s tokens=42
- I 原文：```
   This is a fake image. (The image exhibits underlying characteristic inconsistencies in its features that suggest it is artificially created, despite the absence of obvious artifacts or direct signs of composition.) 
```
- H：formal=Real/Not tampered status=ok report=人物皮肤纹理、发丝细节、衣物褶皱与背景布料纹理自然，无明显AI生成痕迹或局部编辑痕迹，整体符合真实摄影特征。
- F：formal=Real report=整图AI生成倾向极低，局部编辑检测无强证据，支持为真实拍摄。
- G：formal=Real/Not tampered report=图像整体为真实拍摄，PROBE工具显示AI生成倾向极低，TruFor工具未发现强局部编辑信号，其候选区域均为自然内容且无可靠编辑证据，故判定为未被局部编辑。

## I_correct_G_wrong_overall — `ca7ff77fd7b70731444f`

- 真值：{'sample_id': 'ca7ff77fd7b70731444f', 'dataset': 'FFHQ-FM-Diffusion', 'module': 'M3_cross_1000', 'truth_group': 'T', 'truth_overall': 'Fake', 'truth_local': 'Tampered', 'content_class': 'person_face', 'content_label': '人物、人脸', 'era_bin': '2022-2023', 'edit_method': 'diffusion_face_edit', 'generator': 'Diffusion face edit', 'mask_kind': 'exact_pixel_binary', 'mask_area_ratio': 0.066294, 'history_unseen_dataset': False}
- 说明：FakeVLM总体正确而G自主深判错误
- I：official=Fake sens=Fake outcome=normal_classification_and_explanation explanation=True trunc=False abn=False rep=False elapsed=1.498s tokens=42
- I 原文：```
   This is a fake image. (The image exhibits underlying characteristic inconsistencies in its features that suggest it is artificially created, despite the absence of obvious artifacts or direct signs of composition.) 
```
- H：formal=Real/Not tampered status=ok report=人物皮肤纹理、发丝细节、衣物褶皱与背景布料纹理自然，无明显AI生成痕迹或局部编辑痕迹，整体符合真实摄影特征。
- F：formal=Real report=整图AI生成倾向极低，局部编辑检测无强证据，支持为真实拍摄。
- G：formal=Real/Not tampered report=图像整体为真实拍摄，PROBE工具显示AI生成倾向极低，TruFor工具未发现强局部编辑信号，其候选区域均为自然内容且无可靠编辑证据，故判定为未被局部编辑。

## G_correct_I_wrong_overall — `b849f4e26022bd59f168`

- 真值：{'sample_id': 'b849f4e26022bd59f168', 'dataset': 'Chameleon', 'module': 'M3_cross_1000', 'truth_group': 'R', 'truth_overall': 'Real', 'truth_local': 'Not tampered', 'content_class': 'architecture_city_transport', 'content_label': '建筑、城市、交通', 'era_bin': '2024-2026', 'edit_method': 'none', 'generator': 'real', 'mask_kind': 'none', 'mask_area_ratio': None, 'history_unseen_dataset': True}
- 说明：G自主深判总体正确而FakeVLM错误
- I：official=Fake sens=Fake outcome=normal_classification_and_explanation explanation=True trunc=False abn=False rep=False elapsed=1.498s tokens=42
- I 原文：```
   This is a fake image. (The image exhibits underlying characteristic inconsistencies in its features that suggest it is artificially created, despite the absence of obvious artifacts or direct signs of composition.) 
```
- H：formal=Real/Not tampered status=ok report=镜中反射的山景与车窗、天空云层细节自然，边缘过渡合理，无明显AI生成或局部篡改痕迹。
- F：formal=Uncertain report=整图AI生成倾向低，但未测量局部编辑，无法排除局部修改可能。
- G：formal=Real/Not tampered report=图像整体为真实拍摄，PROBE 分数极低支持真实，TruFor 未发现足够证据支持局部编辑，故局部状态为 Not tampered。

## I_truncated_256 — `689edd151561344fd6a0`

- 真值：{'sample_id': '689edd151561344fd6a0', 'dataset': 'AIForge-Doc-v2', 'module': 'M3_cross_1000', 'truth_group': 'R', 'truth_overall': 'Real', 'truth_local': 'Not tampered', 'content_class': 'document_text', 'content_label': '文档、票据、海报、场景文字', 'era_bin': '2024-2026', 'edit_method': 'none', 'generator': 'source_document', 'mask_kind': 'none', 'mask_area_ratio': None, 'history_unseen_dataset': False}
- 说明：FakeVLM达到max_new_tokens=256上限案例
- I：official=Real sens=Real outcome=normal_classification_and_explanation explanation=True trunc=True abn=False rep=True elapsed=1.498s tokens=256
- I 原文：```
   This is a real image. (The text is coherent and legible, with logical structure and standard readability. The layout is well-aligned, featuring neat margins and appropriate spacing, closely resembling a professionally formatted document. The fonts are natural and consistent, without noticeable distortions or irregularities. The formatting is consistent, with logical paragraph breaks and appropriate headers, reflecting a professionally produced document. The characters are clear, with precise letter spacing and overall text sharpness, ensuring the document appears authentic and naturally printed. The typography is natural, with consistent font styles and precise character spacing, ensuring the document appears authentic and well-crafted. The text is semantically coherent and arranged in a clear, professional layout. The typography is natural, with consistent font styles and precise character spacing, ensuring the document appears authentic and well-crafted. The text is semantically coherent and arranged in a clear, professional layout. The typography is natural, with consistent font styles and precise character spacing, ensuring the document appears authentic and well-crafted. The text is semantically coherent and arranged in a clear, professional layout. The typography is natural, with
```
- H：formal=Real/Not tampered status=ok report=图片为真实纸质文件扫描件，手写内容与印刷文字布局自然，无明显AI生成痕迹或局部篡改迹象。
- F：formal=Real report=整图AI生成倾向检测得分极低，局部编辑检测无强证据，图像内容自然。
- G：formal=Real/Not tampered report=图像整体为真实，无局部编辑证据。

## I_label_only — `50ec119608fbf8a7a4fc`

- 真值：{'sample_id': '50ec119608fbf8a7a4fc', 'dataset': 'CoCoGlide', 'module': 'M2_local_600', 'truth_group': 'R', 'truth_overall': 'Real', 'truth_local': 'Not tampered', 'content_class': 'products_food_indoor', 'content_label': '商品、食物、室内物品', 'era_bin': '2022-2023', 'edit_method': 'none', 'generator': 'COCO val2017 real', 'mask_kind': 'none', 'mask_area_ratio': None, 'history_unseen_dataset': True}
- 说明：FakeVLM仅标签无解释案例
- I：official=Real sens=Real outcome=label_only explanation=False trunc=False abn=True rep=False elapsed=1.498s tokens=8
- I 原文：```
   This is a real image.Ъ
```
- H：formal=Real/Not tampered status=ok report=图像呈现自然的户外场景，光影与景深过渡正常，物体边缘与纹理无明显AI生成或编辑痕迹，未发现局部篡改迹象。
- F：formal=Real report=整图AI生成倾向极低且局部无强编辑证据，图像内容自然，结论可靠。
- G：formal=Real/Not tampered report=图像整体为真实拍摄，局部未发现足够证据支持编辑。图像存在数字处理痕迹，但未达到局部编辑的诊断阈值。

## I_abnormal_char — `50ec119608fbf8a7a4fc`

- 真值：{'sample_id': '50ec119608fbf8a7a4fc', 'dataset': 'CoCoGlide', 'module': 'M2_local_600', 'truth_group': 'R', 'truth_overall': 'Real', 'truth_local': 'Not tampered', 'content_class': 'products_food_indoor', 'content_label': '商品、食物、室内物品', 'era_bin': '2022-2023', 'edit_method': 'none', 'generator': 'COCO val2017 real', 'mask_kind': 'none', 'mask_area_ratio': None, 'history_unseen_dataset': True}
- 说明：FakeVLM异常字符案例
- I：official=Real sens=Real outcome=label_only explanation=False trunc=False abn=True rep=False elapsed=1.498s tokens=8
- I 原文：```
   This is a real image.Ъ
```
- H：formal=Real/Not tampered status=ok report=图像呈现自然的户外场景，光影与景深过渡正常，物体边缘与纹理无明显AI生成或编辑痕迹，未发现局部篡改迹象。
- F：formal=Real report=整图AI生成倾向极低且局部无强编辑证据，图像内容自然，结论可靠。
- G：formal=Real/Not tampered report=图像整体为真实拍摄，局部未发现足够证据支持编辑。图像存在数字处理痕迹，但未达到局部编辑的诊断阈值。

## I_repetition — `689edd151561344fd6a0`

- 真值：{'sample_id': '689edd151561344fd6a0', 'dataset': 'AIForge-Doc-v2', 'module': 'M3_cross_1000', 'truth_group': 'R', 'truth_overall': 'Real', 'truth_local': 'Not tampered', 'content_class': 'document_text', 'content_label': '文档、票据、海报、场景文字', 'era_bin': '2024-2026', 'edit_method': 'none', 'generator': 'source_document', 'mask_kind': 'none', 'mask_area_ratio': None, 'history_unseen_dataset': False}
- 说明：FakeVLM重复文本案例
- I：official=Real sens=Real outcome=normal_classification_and_explanation explanation=True trunc=True abn=False rep=True elapsed=1.498s tokens=256
- I 原文：```
   This is a real image. (The text is coherent and legible, with logical structure and standard readability. The layout is well-aligned, featuring neat margins and appropriate spacing, closely resembling a professionally formatted document. The fonts are natural and consistent, without noticeable distortions or irregularities. The formatting is consistent, with logical paragraph breaks and appropriate headers, reflecting a professionally produced document. The characters are clear, with precise letter spacing and overall text sharpness, ensuring the document appears authentic and naturally printed. The typography is natural, with consistent font styles and precise character spacing, ensuring the document appears authentic and well-crafted. The text is semantically coherent and arranged in a clear, professional layout. The typography is natural, with consistent font styles and precise character spacing, ensuring the document appears authentic and well-crafted. The text is semantically coherent and arranged in a clear, professional layout. The typography is natural, with consistent font styles and precise character spacing, ensuring the document appears authentic and well-crafted. The text is semantically coherent and arranged in a clear, professional layout. The typography is natural, with
```
- H：formal=Real/Not tampered status=ok report=图片为真实纸质文件扫描件，手写内容与印刷文字布局自然，无明显AI生成痕迹或局部篡改迹象。
- F：formal=Real report=整图AI生成倾向检测得分极低，局部编辑检测无强证据，图像内容自然。
- G：formal=Real/Not tampered report=图像整体为真实，无局部编辑证据。

## whole_generated_G_I_correct — `bc0df3d7bf47aae00485`

- 真值：{'sample_id': 'bc0df3d7bf47aae00485', 'dataset': 'Chameleon', 'module': 'M1_whole_400', 'truth_group': 'G', 'truth_overall': 'Fake', 'truth_local': 'Not tampered', 'content_class': 'person_face', 'content_label': '人物、人脸', 'era_bin': '2024-2026', 'edit_method': 'full_generation', 'generator': 'unknown', 'mask_kind': 'none', 'mask_area_ratio': None, 'history_unseen_dataset': True}
- 说明：整图生成G：FakeVLM总体正确代表案例
- I：official=Fake sens=Fake outcome=normal_classification_and_explanation explanation=True trunc=False abn=False rep=False elapsed=1.498s tokens=42
- I 原文：```
   This is a fake image. (The image exhibits underlying characteristic inconsistencies in its features that suggest it is artificially created, despite the absence of obvious artifacts or direct signs of composition.) 
```
- H：formal=Real/Not tampered status=ok report=画面呈现自然的海景与人物光影，发丝、衣物褶皱、沙滩纹理与日落光晕过渡自然，无明显AI生成痕迹或局部编辑痕迹。
- F：formal=Fake report=整图AI生成倾向检测呈现高分（0.99），支持整体为AI生成；局部编辑未测但不影响整体结论。
- G：formal=Fake/Tampered report=整图AI生成（PROBE高分0.9946），局部编辑（TruFor强响应0.921+高可靠性0.768，面部区域）；PIM未测量但不影响结论。

## traditional_tamper_T_I_correct — `ca7ff77fd7b70731444f`

- 真值：{'sample_id': 'ca7ff77fd7b70731444f', 'dataset': 'FFHQ-FM-Diffusion', 'module': 'M3_cross_1000', 'truth_group': 'T', 'truth_overall': 'Fake', 'truth_local': 'Tampered', 'content_class': 'person_face', 'content_label': '人物、人脸', 'era_bin': '2022-2023', 'edit_method': 'diffusion_face_edit', 'generator': 'Diffusion face edit', 'mask_kind': 'exact_pixel_binary', 'mask_area_ratio': 0.066294, 'history_unseen_dataset': False}
- 说明：传统局部篡改T：FakeVLM总体正确代表案例
- I：official=Fake sens=Fake outcome=normal_classification_and_explanation explanation=True trunc=False abn=False rep=False elapsed=1.498s tokens=42
- I 原文：```
   This is a fake image. (The image exhibits underlying characteristic inconsistencies in its features that suggest it is artificially created, despite the absence of obvious artifacts or direct signs of composition.) 
```
- H：formal=Real/Not tampered status=ok report=人物皮肤纹理、发丝细节、衣物褶皱与背景布料纹理自然，无明显AI生成痕迹或局部编辑痕迹，整体符合真实摄影特征。
- F：formal=Real report=整图AI生成倾向极低，局部编辑检测无强证据，支持为真实拍摄。
- G：formal=Real/Not tampered report=图像整体为真实拍摄，PROBE工具显示AI生成倾向极低，TruFor工具未发现强局部编辑信号，其候选区域均为自然内容且无可靠编辑证据，故判定为未被局部编辑。

## face_edit_E_I_correct — `494cf6528748d7571c12`

- 真值：{'sample_id': '494cf6528748d7571c12', 'dataset': 'EditBench', 'module': 'M3_cross_1000', 'truth_group': 'E', 'truth_overall': 'Fake', 'truth_local': 'Tampered', 'content_class': 'document_text', 'content_label': '文档、票据、海报、场景文字', 'era_bin': '2022-2023', 'edit_method': 'imagen_editor_inpaint', 'generator': 'Imagen Editor (Google)', 'mask_kind': 'exact_pixel_request_region', 'mask_area_ratio': 0.471809, 'history_unseen_dataset': False}
- 说明：人脸/生成局部编辑E：FakeVLM总体正确代表案例
- I：official=Fake sens=Fake outcome=normal_classification_and_explanation explanation=True trunc=False abn=False rep=False elapsed=1.498s tokens=94
- I 原文：```
  
This is a fake image. The text on the sign is distorted and does not align with the surrounding environment; the letters are misshapen and do not match the natural curvature of the sign; the lighting and shadows on the sign and the surrounding area are inconsistent, creating an unrealistic appearance; the overall composition and placement of the sign in the environment seem unnatural and do not align with real-world physics. 
```
- H：formal=Fake/Tampered status=ok report=木板上的字母排列混乱，如“ACE”在底部但上方字母组合无意义，且字母边缘与木板纹理不自然融合，疑似AI生成或局部篡改。
- F：formal=Fake report=整图AI生成倾向检测呈现高分，支持整体为AI生成；局部未测但无需补充，高分已足够支持Fake结论。
- G：formal=Fake/Uncertain report=图像整体AI生成嫌疑高（PROBE分数0.958），支持整体Fake；局部编辑检测（TruFor）未达强证据标准，但人工文字区域存在异常响应，局部编辑可能性存疑，故局部标记Uncertain。

## document_edit_I_correct — `689edd151561344fd6a0`

- 真值：{'sample_id': '689edd151561344fd6a0', 'dataset': 'AIForge-Doc-v2', 'module': 'M3_cross_1000', 'truth_group': 'R', 'truth_overall': 'Real', 'truth_local': 'Not tampered', 'content_class': 'document_text', 'content_label': '文档、票据、海报、场景文字', 'era_bin': '2024-2026', 'edit_method': 'none', 'generator': 'source_document', 'mask_kind': 'none', 'mask_area_ratio': None, 'history_unseen_dataset': False}
- 说明：文档内容：FakeVLM总体正确代表案例
- I：official=Real sens=Real outcome=normal_classification_and_explanation explanation=True trunc=True abn=False rep=True elapsed=1.498s tokens=256
- I 原文：```
   This is a real image. (The text is coherent and legible, with logical structure and standard readability. The layout is well-aligned, featuring neat margins and appropriate spacing, closely resembling a professionally formatted document. The fonts are natural and consistent, without noticeable distortions or irregularities. The formatting is consistent, with logical paragraph breaks and appropriate headers, reflecting a professionally produced document. The characters are clear, with precise letter spacing and overall text sharpness, ensuring the document appears authentic and naturally printed. The typography is natural, with consistent font styles and precise character spacing, ensuring the document appears authentic and well-crafted. The text is semantically coherent and arranged in a clear, professional layout. The typography is natural, with consistent font styles and precise character spacing, ensuring the document appears authentic and well-crafted. The text is semantically coherent and arranged in a clear, professional layout. The typography is natural, with consistent font styles and precise character spacing, ensuring the document appears authentic and well-crafted. The text is semantically coherent and arranged in a clear, professional layout. The typography is natural, with
```
- H：formal=Real/Not tampered status=ok report=图片为真实纸质文件扫描件，手写内容与印刷文字布局自然，无明显AI生成痕迹或局部篡改迹象。
- F：formal=Real report=整图AI生成倾向检测得分极低，局部编辑检测无强证据，图像内容自然。
- G：formal=Real/Not tampered report=图像整体为真实，无局部编辑证据。

