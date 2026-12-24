# §14.198 剩余错误与逐图归因

- 生成时间：2026-12-25T01:00:03+08:00
- 口径：正式有效裁决（deep formal valid；fast formal valid）为主，raw 同时列出；CORD 为观察样本，不计入标签分子分母。
- 归因 A–J 为基于轨迹/候选/文本/离线缓存的启发式多标签；不能仅凭最终结果反推单一错误。

## 一、剩余错误概览（正式有效裁决）

| 子集 | 组 | 总体正确/正确率 | 总体错误 | 弃权 | 系统失败 | 局部正确/局部F1 | 真图FP | 局部FP | 局部FN | 定位命中 | 备注 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| orig16 | A1 fast | 16/1.0 | 0 | 0 | 0 | - | 0 | - | - | - | |
| orig16 | B1 deep | 13/0.8125 | 1 | 1 | 1 | 8/0.625 | 1 | 3 | 3 | 4/8 | |
| orig_remaining44 | A1 fast | 36/0.8182 | 5 | 1 | 2 | - | 3 | - | - | - | |
| orig_remaining44 | B1 deep | 33/0.75 | 4 | 4 | 3 | 28/0.6667 | 2 | 4 | 3 | 6/10 | |
| orig60 | A1 fast | 52/0.8667 | 5 | 1 | 2 | - | 3 | - | - | - | |
| orig60 | B1 deep | 46/0.7667 | 5 | 5 | 4 | 36/0.6487 | 3 | 7 | 6 | 10/18 | |
| cross12 | A1 fast | 10/0.8333 | 1 | 0 | 1 | - | 0 | - | - | - | |
| cross12 | B1 deep | 8/0.6667 | 4 | 0 | 0 | 5/0.6154 | 1 | 1 | 4 | 5/8 | |
| cross_remaining68_valid64 | A1 fast | 36/0.5625 | 25 | 0 | 3 | - | 0 | - | - | - | |
| cross_remaining68_valid64 | B1 deep | 31/0.4844 | 23 | 6 | 4 | 26/0.3404 | 1 | 1 | 30 | 7/38 | |
| cross80_valid76 | A1 fast | 46/0.6053 | 26 | 0 | 4 | - | 0 | - | - | - | |
| cross80_valid76 | B1 deep | 39/0.5132 | 27 | 6 | 4 | 31/0.4 | 2 | 2 | 34 | 12/46 | |
| merged_valid136 | A1 fast | 98/0.7206 | 31 | 1 | 6 | - | 3 | - | - | - | |
| merged_valid136 | B1 deep | 85/0.625 | 32 | 11 | 8 | 67/0.4949 | 5 | 9 | 40 | 22/64 | |

## 二、A1 快判剩余错误逐样本

### orig60（剩余 8 条非正确）

| set_group | dataset | sample_id | truth | formal | raw | order | trufor_score | attribution | report_excerpt |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| orig_remaining44 | GenImage | genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95 | Real/Not tampered | Fake | Fake | probe->trufor | 0.634 | - | 局部取证检测在企鹅主体区域呈现高响应与高可靠性异常，支持存在局部编辑，因此整体判定为 Fake。 |
| orig_remaining44 | MNW | mnw__Real__DIV2K_valid_HR__0857__q95 | Real/Not tampered | Uncertain | Uncertain | probe |  | - | 整图AI生成概率略高于阈值（0.568），但未达强支持（>0.8），且无局部编辑证据，不足以确认Fake；图像视觉上无明显编辑痕迹，但probe分数未校准，存在不确定性。 |
| orig_remaining44 | AutoSplice | autosplice__44747__authentic | Real/Not tampered | Fake | Fake | probe |  | - | 整图AI生成概率0.5214（略高于阈值0.5），支持为AI生成；局部未测不影响整体Fake结论。 |
| orig_remaining44 | AutoSplice | autosplice__67476__authentic | Real/Not tampered | Fake | Fake | probe |  | - | 整图AI生成概率高（probe=0.84），视觉上无明显局部编辑痕迹，支持整体为AI生成。 |
| orig_remaining44 | Columbia | columbia__canong3_kodakdcs330_sub_13__authentic | Real/Not tampered | SYSTEM_FAILURE | Real | probe->trufor | 0.2197 | H | 整图 AI 生成概率极低（0.0005），局部 TruFor 无强编辑证据，支持为真实相机拍摄。 |
| orig_remaining44 | Columbia | columbia__canong3_kodakdcs330_sub_04__edited | Fake/Tampered | SYSTEM_FAILURE | Fake | probe->trufor | 0.9976 | B,H | 局部取证检测呈现高响应且高可靠性的异常区域，支持存在局部编辑，因此整体判定为 Fake。 |
| orig_remaining44 | Columbia | columbia__canong3_canonxt_sub_15__edited | Fake/Tampered | Real | Real | probe->trufor | 0.2948 | B | 整图AI生成概率极低（0.0008），局部TruFor异常分数低且无强候选，支持为真实拍摄。 |
| orig_remaining44 | EditBench | eb_gen_016_letter_style_real__original | Fake/Not tampered | Real | Real | probe->trufor | 0.3822 | - | 整图来源检测得分0.335（低于阈值0.5），支持为真实拍摄；局部编辑检测未发现主体内容异常，右下角水印响应属生成痕迹，不影响整体真实判断。 |

### cross80_valid76（剩余 30 条非正确）

| set_group | dataset | sample_id | truth | formal | raw | order | trufor_score | attribution | report_excerpt |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| cross_remaining68 | FakeFlickr | 1dcc59f630a123e8cc3a | Fake/Not tampered | Real | Real | probe->trufor | 0.1931 | - | 整图探测器得分极低（0.0279），支持真实拍摄；局部工具虽检测到高响应区域，但可靠性偏低且无具体编辑痕迹，不足以推翻整图结论。 |
| cross_remaining68 | FakeFlickr | b705aa632ad2f04c3d70 | Fake/Not tampered | Real | Real | probe->trufor | 0.3201 | - | 整图AI生成概率极低（0.0008），局部TruFor异常分数低（0.32），无高响应区域指向编辑，支持真实拍摄。 |
| cross_remaining68 | FakeFlickr | 3f79aa1d2cc7ed010c26 | Fake/Not tampered | Real | Real | probe->trufor | 0.0645 | - | 整图来源检测得分极低（0.034），局部编辑检测无足够证据支持篡改，图像自然无异常。 |
| cross_remaining68 | FakeFlickr | 36afe02396151c371421 | Fake/Tampered | Real | Real | probe->trufor | 0.2395 | A | 整图AI生成概率极低（0.0005），局部TruFor异常分数低且响应区域无明确编辑痕迹，支持为真实拍摄。 |
| cross_remaining68 | FakeFlickr | f05f4e014cc050aaaee8 | Fake/Tampered | Real | Real | probe->trufor | 0.4554 | B | 整图探测器 probe 得分极低（0.0000），支持为真实拍摄；局部 TruFor 未发现强编辑证据（响应中等、可靠性中等），无可见拼接痕迹，无需补测。 |
| cross_remaining68 | FakeFlickr | 2c17a92a54bfd5adbe2b | Fake/Tampered | Real | Real | probe->trufor | 0.3831 | A | 整图AI生成概率极低（0.0004），局部TruFor检测无强异常响应，衣物图案属自然纹理，支持真实拍摄。 |
| cross_remaining68 | COVERAGE | a72379f4e2e7f79ce0bb | Fake/Tampered | Real | Real | probe->trufor | 0.1367 | A | 整图 probe 分数极低（0.0004），局部 trufor 无强证据支持编辑，图像自然，证据充分。 |
| cross_remaining68 | COVERAGE | 9680e51c2db92eb43154 | Fake/Tampered | Real | Real | probe->trufor | 0.0865 | A | 整图AI生成概率极低（0.0001），局部TruFor异常分数低（0.0865），无强证据支持局部编辑，支持为真实拍摄。 |
| cross12 | COVERAGE | 7f1614ff5ac79928a721 | Fake/Tampered | Real | Real | probe->trufor | 0.2349 | B | 整图来源检测得分极低（0.0004），局部编辑检测无强响应区域，图像视觉自然，支持为真实拍摄。 |
| cross_remaining68 | OpenForensics | c3af008e4d83967d724b | Fake/Tampered | Real | Real | probe->trufor | 0.9625 | B | 整图probe分数0.2537支持真实拍摄，trufor虽检测到局部高响应但无明确自然结构解释，且覆盖区域为人物面部，未见明显编辑痕迹，故判定为Real。 |
| cross12 | OpenForensics | 3ec3e624d6466fdbb052 | Fake/Tampered | SYSTEM_FAILURE | Fake | probe->trufor | 0.981 | B,H | TruFor 检测到高响应局部编辑区域（可靠性高），支持图像存在局部编辑，整体判定为 Fake。 |
| cross_remaining68 | DocTamper | 1002b0012ba52394e29a | Fake/Tampered | Real | Real | probe->trufor | 0.1029 | A | 整图AI生成检测得分0.2511（低于阈值0.5），局部编辑检测无强候选（响应弱、可靠性低），支持为真实拍摄。 |
| cross_remaining68 | DocTamper | cf8089733cded955a642 | Fake/Tampered | Real | Real | probe->trufor | 0.163 | A | 整图来源检测分数极低（0.0105），局部编辑检测信号弱（trufor 图级分数 0.1630），无明确编辑痕迹，证据充分支持为真实拍摄。 |
| cross_remaining68 | DocTamper | c82379f6d02bbe1e8471 | Fake/Tampered | Real | Real | probe->trufor | 0.1615 | A | 整图AI生成概率极低（probe=0.0004），局部TruFor未发现强异常响应，支持为真实拍摄。 |
| cross_remaining68 | DocTamper | e1101959fb512615daaf | Fake/Tampered | Real | Real | probe->trufor | 0.1657 | A | 整图来源检测得分极低（0.0037），局部编辑检测无强异常响应（图级0.1657，候选响应0.5933），图像内容为常规印刷文字，无明显编辑痕迹，证据充分支持 Real。 |
| cross_remaining68 | DocTamper | d721a0f013541a565768 | Fake/Tampered | Real | Real | probe->trufor | 0.6681 | - | 整图AI生成概率0.4303支持真实拍摄；局部TruFor异常响应虽高但可靠性低且无编辑痕迹，不足以支持Fake。 |
| cross_remaining68 | DocTamper | 3ff4b93e53f580a90b45 | Fake/Tampered | Real | Real | probe->trufor | 0.2674 | B | 整图来源检测得分极低（0.0020），局部编辑检测无强信号，图像内容符合真实打印特征，无编辑痕迹。 |
| cross_remaining68 | DocTamper | 163d58d9ec501ba3ddf0 | Fake/Tampered | Real | Real | probe->trufor | 0.0806 | - | 整图AI生成概率0.282（低于阈值0.5），局部TruFor检测无强异常响应，原图内容自然无编辑痕迹，支持为真实收据。 |
| cross_remaining68 | DocTamper | fa1c3daa14eb8bf03d22 | Fake/Tampered | Real | Real | probe->trufor | 0.0578 | - | 整图AI生成概率极低（0.04），局部TruFor异常分数亦低（0.0578），无强候选支持编辑，支持为真实拍摄。 |
| cross_remaining68 | FFHQ-FM-Diffusion | 21c4c985d98c2851e44f | Fake/Tampered | Real | Real | probe->trufor | 0.3642 | - | 整图来源检测分数极低（0.0025），支持为真实拍摄；局部编辑检测未发现明确编辑区域，证据充分。 |
| cross_remaining68 | FFHQ-FM-GAN | c5f20f1171d3afa380fa | Fake/Tampered | Real | Real | probe->trufor | 0.4049 | - | 整图来源检测得分极低（0.0001），局部编辑检测未达强证据（响应0.71，可靠性0.52），支持为真实拍摄。 |
| cross_remaining68 | AIForge-Doc-v2 | 18fcfac2160b17ed493b | Fake/Tampered | SYSTEM_FAILURE | Real | probe->trufor | 0.0662 | A,H | 整图AI生成概率极低（0.05），局部编辑检测无显著异常（图级分数0.066，候选响应可靠性极低），图像呈现为清晰打印文档，支持为真实拍摄。 |
| cross_remaining68 | FFHQ-FM-Diffusion | d65c4d2827e6735fec67 | Fake/Tampered | Real | Real | probe->trufor | 0.0893 | - | 整图AI生成概率极低（0.0164），局部TruFor检测无强异常响应，且高响应区域为自然衣物纹理，支持真实拍摄。 |
| cross_remaining68 | FFHQ-FM-GAN | 1a4ee05b9cc22fbf8fff | Fake/Tampered | Real | Real | probe->trufor | 0.1846 | B | 整图来源检测分数极低（0.0014），局部编辑检测无显著异常响应，图像内容自然，证据充分支持为真实拍摄。 |
| cross_remaining68 | AIForge-Doc-v2 | 779d011aa66b4a08b65e | Fake/Tampered | Real | Real | probe->trufor | 0.753 | B | 整图AI生成概率低（0.393），局部TruFor检测到异常但可靠性中等且无明显编辑痕迹，支持为真实照片。 |
| cross_remaining68 | AIForge-Doc-v2 | a91357475026afe0e455 | Real/Not tampered | SYSTEM_FAILURE | Real | probe->trufor | 0.0662 | H | 整图来源检测得分极低（0.05），局部编辑检测无强证据支持，且高响应区域可靠性极低，整体支持为真实打印文件。 |
| cross_remaining68 | FFHQ-FM-Diffusion | 035e251a8a022218f77b | Fake/Tampered | Real | Real | probe->trufor | 0.5413 | B | PROBE 分数极低（0.0007）支持整图为真实拍摄，TruFor 局部异常分数中等且无强响应/高可靠性支持编辑，图像内容自然，故判定为 Real。 |
| cross_remaining68 | AIForge-Doc-v2 | d63c8cc7cb09a772fc2c | Fake/Tampered | SYSTEM_FAILURE | Uncertain | probe->trufor->pim | 0.9146 | B,H | 整图来源检测支持真实拍摄，但局部编辑检测呈现高响应区域，证据冲突，无法确定最终结论。 |
| cross_remaining68 | FFHQ-FM-GAN | 784c2b3d6420bf6a386a | Fake/Tampered | Real | Real | probe->trufor | 0.2885 | B | 整图AI生成概率低（0.055），局部TruFor异常分数低（0.288），无具体编辑疑点，支持为真实拍摄。 |
| cross_remaining68 | AIForge-Doc-v2 | 93dbae41f4867c44aeab | Fake/Tampered | Real | Real | probe->trufor | 0.0623 | A | PROBE 得分极低（0.02）支持真实拍摄；TruFor 图级异常分数低（0.06），候选响应中等且可靠性中等，无强证据支持局部编辑；图像内容为标准印刷表格，无可见编辑痕迹。 |

### merged_valid136（剩余 38 条非正确）

| set_group | dataset | sample_id | truth | formal | raw | order | trufor_score | attribution | report_excerpt |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| orig_remaining44 | GenImage | genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95 | Real/Not tampered | Fake | Fake | probe->trufor | 0.634 | - | 局部取证检测在企鹅主体区域呈现高响应与高可靠性异常，支持存在局部编辑，因此整体判定为 Fake。 |
| orig_remaining44 | MNW | mnw__Real__DIV2K_valid_HR__0857__q95 | Real/Not tampered | Uncertain | Uncertain | probe |  | - | 整图AI生成概率略高于阈值（0.568），但未达强支持（>0.8），且无局部编辑证据，不足以确认Fake；图像视觉上无明显编辑痕迹，但probe分数未校准，存在不确定性。 |
| orig_remaining44 | AutoSplice | autosplice__44747__authentic | Real/Not tampered | Fake | Fake | probe |  | - | 整图AI生成概率0.5214（略高于阈值0.5），支持为AI生成；局部未测不影响整体Fake结论。 |
| orig_remaining44 | AutoSplice | autosplice__67476__authentic | Real/Not tampered | Fake | Fake | probe |  | - | 整图AI生成概率高（probe=0.84），视觉上无明显局部编辑痕迹，支持整体为AI生成。 |
| orig_remaining44 | Columbia | columbia__canong3_kodakdcs330_sub_13__authentic | Real/Not tampered | SYSTEM_FAILURE | Real | probe->trufor | 0.2197 | H | 整图 AI 生成概率极低（0.0005），局部 TruFor 无强编辑证据，支持为真实相机拍摄。 |
| orig_remaining44 | Columbia | columbia__canong3_kodakdcs330_sub_04__edited | Fake/Tampered | SYSTEM_FAILURE | Fake | probe->trufor | 0.9976 | B,H | 局部取证检测呈现高响应且高可靠性的异常区域，支持存在局部编辑，因此整体判定为 Fake。 |
| orig_remaining44 | Columbia | columbia__canong3_canonxt_sub_15__edited | Fake/Tampered | Real | Real | probe->trufor | 0.2948 | B | 整图AI生成概率极低（0.0008），局部TruFor异常分数低且无强候选，支持为真实拍摄。 |
| orig_remaining44 | EditBench | eb_gen_016_letter_style_real__original | Fake/Not tampered | Real | Real | probe->trufor | 0.3822 | - | 整图来源检测得分0.335（低于阈值0.5），支持为真实拍摄；局部编辑检测未发现主体内容异常，右下角水印响应属生成痕迹，不影响整体真实判断。 |
| cross_remaining68 | FakeFlickr | 1dcc59f630a123e8cc3a | Fake/Not tampered | Real | Real | probe->trufor | 0.1931 | - | 整图探测器得分极低（0.0279），支持真实拍摄；局部工具虽检测到高响应区域，但可靠性偏低且无具体编辑痕迹，不足以推翻整图结论。 |
| cross_remaining68 | FakeFlickr | b705aa632ad2f04c3d70 | Fake/Not tampered | Real | Real | probe->trufor | 0.3201 | - | 整图AI生成概率极低（0.0008），局部TruFor异常分数低（0.32），无高响应区域指向编辑，支持真实拍摄。 |
| cross_remaining68 | FakeFlickr | 3f79aa1d2cc7ed010c26 | Fake/Not tampered | Real | Real | probe->trufor | 0.0645 | - | 整图来源检测得分极低（0.034），局部编辑检测无足够证据支持篡改，图像自然无异常。 |
| cross_remaining68 | FakeFlickr | 36afe02396151c371421 | Fake/Tampered | Real | Real | probe->trufor | 0.2395 | A | 整图AI生成概率极低（0.0005），局部TruFor异常分数低且响应区域无明确编辑痕迹，支持为真实拍摄。 |
| cross_remaining68 | FakeFlickr | f05f4e014cc050aaaee8 | Fake/Tampered | Real | Real | probe->trufor | 0.4554 | B | 整图探测器 probe 得分极低（0.0000），支持为真实拍摄；局部 TruFor 未发现强编辑证据（响应中等、可靠性中等），无可见拼接痕迹，无需补测。 |
| cross_remaining68 | FakeFlickr | 2c17a92a54bfd5adbe2b | Fake/Tampered | Real | Real | probe->trufor | 0.3831 | A | 整图AI生成概率极低（0.0004），局部TruFor检测无强异常响应，衣物图案属自然纹理，支持真实拍摄。 |
| cross_remaining68 | COVERAGE | a72379f4e2e7f79ce0bb | Fake/Tampered | Real | Real | probe->trufor | 0.1367 | A | 整图 probe 分数极低（0.0004），局部 trufor 无强证据支持编辑，图像自然，证据充分。 |
| cross_remaining68 | COVERAGE | 9680e51c2db92eb43154 | Fake/Tampered | Real | Real | probe->trufor | 0.0865 | A | 整图AI生成概率极低（0.0001），局部TruFor异常分数低（0.0865），无强证据支持局部编辑，支持为真实拍摄。 |
| cross12 | COVERAGE | 7f1614ff5ac79928a721 | Fake/Tampered | Real | Real | probe->trufor | 0.2349 | B | 整图来源检测得分极低（0.0004），局部编辑检测无强响应区域，图像视觉自然，支持为真实拍摄。 |
| cross_remaining68 | OpenForensics | c3af008e4d83967d724b | Fake/Tampered | Real | Real | probe->trufor | 0.9625 | B | 整图probe分数0.2537支持真实拍摄，trufor虽检测到局部高响应但无明确自然结构解释，且覆盖区域为人物面部，未见明显编辑痕迹，故判定为Real。 |
| cross12 | OpenForensics | 3ec3e624d6466fdbb052 | Fake/Tampered | SYSTEM_FAILURE | Fake | probe->trufor | 0.981 | B,H | TruFor 检测到高响应局部编辑区域（可靠性高），支持图像存在局部编辑，整体判定为 Fake。 |
| cross_remaining68 | DocTamper | 1002b0012ba52394e29a | Fake/Tampered | Real | Real | probe->trufor | 0.1029 | A | 整图AI生成检测得分0.2511（低于阈值0.5），局部编辑检测无强候选（响应弱、可靠性低），支持为真实拍摄。 |
| cross_remaining68 | DocTamper | cf8089733cded955a642 | Fake/Tampered | Real | Real | probe->trufor | 0.163 | A | 整图来源检测分数极低（0.0105），局部编辑检测信号弱（trufor 图级分数 0.1630），无明确编辑痕迹，证据充分支持为真实拍摄。 |
| cross_remaining68 | DocTamper | c82379f6d02bbe1e8471 | Fake/Tampered | Real | Real | probe->trufor | 0.1615 | A | 整图AI生成概率极低（probe=0.0004），局部TruFor未发现强异常响应，支持为真实拍摄。 |
| cross_remaining68 | DocTamper | e1101959fb512615daaf | Fake/Tampered | Real | Real | probe->trufor | 0.1657 | A | 整图来源检测得分极低（0.0037），局部编辑检测无强异常响应（图级0.1657，候选响应0.5933），图像内容为常规印刷文字，无明显编辑痕迹，证据充分支持 Real。 |
| cross_remaining68 | DocTamper | d721a0f013541a565768 | Fake/Tampered | Real | Real | probe->trufor | 0.6681 | - | 整图AI生成概率0.4303支持真实拍摄；局部TruFor异常响应虽高但可靠性低且无编辑痕迹，不足以支持Fake。 |
| cross_remaining68 | DocTamper | 3ff4b93e53f580a90b45 | Fake/Tampered | Real | Real | probe->trufor | 0.2674 | B | 整图来源检测得分极低（0.0020），局部编辑检测无强信号，图像内容符合真实打印特征，无编辑痕迹。 |
| cross_remaining68 | DocTamper | 163d58d9ec501ba3ddf0 | Fake/Tampered | Real | Real | probe->trufor | 0.0806 | - | 整图AI生成概率0.282（低于阈值0.5），局部TruFor检测无强异常响应，原图内容自然无编辑痕迹，支持为真实收据。 |
| cross_remaining68 | DocTamper | fa1c3daa14eb8bf03d22 | Fake/Tampered | Real | Real | probe->trufor | 0.0578 | - | 整图AI生成概率极低（0.04），局部TruFor异常分数亦低（0.0578），无强候选支持编辑，支持为真实拍摄。 |
| cross_remaining68 | FFHQ-FM-Diffusion | 21c4c985d98c2851e44f | Fake/Tampered | Real | Real | probe->trufor | 0.3642 | - | 整图来源检测分数极低（0.0025），支持为真实拍摄；局部编辑检测未发现明确编辑区域，证据充分。 |
| cross_remaining68 | FFHQ-FM-GAN | c5f20f1171d3afa380fa | Fake/Tampered | Real | Real | probe->trufor | 0.4049 | - | 整图来源检测得分极低（0.0001），局部编辑检测未达强证据（响应0.71，可靠性0.52），支持为真实拍摄。 |
| cross_remaining68 | AIForge-Doc-v2 | 18fcfac2160b17ed493b | Fake/Tampered | SYSTEM_FAILURE | Real | probe->trufor | 0.0662 | A,H | 整图AI生成概率极低（0.05），局部编辑检测无显著异常（图级分数0.066，候选响应可靠性极低），图像呈现为清晰打印文档，支持为真实拍摄。 |
| cross_remaining68 | FFHQ-FM-Diffusion | d65c4d2827e6735fec67 | Fake/Tampered | Real | Real | probe->trufor | 0.0893 | - | 整图AI生成概率极低（0.0164），局部TruFor检测无强异常响应，且高响应区域为自然衣物纹理，支持真实拍摄。 |
| cross_remaining68 | FFHQ-FM-GAN | 1a4ee05b9cc22fbf8fff | Fake/Tampered | Real | Real | probe->trufor | 0.1846 | B | 整图来源检测分数极低（0.0014），局部编辑检测无显著异常响应，图像内容自然，证据充分支持为真实拍摄。 |
| cross_remaining68 | AIForge-Doc-v2 | 779d011aa66b4a08b65e | Fake/Tampered | Real | Real | probe->trufor | 0.753 | B | 整图AI生成概率低（0.393），局部TruFor检测到异常但可靠性中等且无明显编辑痕迹，支持为真实照片。 |
| cross_remaining68 | AIForge-Doc-v2 | a91357475026afe0e455 | Real/Not tampered | SYSTEM_FAILURE | Real | probe->trufor | 0.0662 | H | 整图来源检测得分极低（0.05），局部编辑检测无强证据支持，且高响应区域可靠性极低，整体支持为真实打印文件。 |
| cross_remaining68 | FFHQ-FM-Diffusion | 035e251a8a022218f77b | Fake/Tampered | Real | Real | probe->trufor | 0.5413 | B | PROBE 分数极低（0.0007）支持整图为真实拍摄，TruFor 局部异常分数中等且无强响应/高可靠性支持编辑，图像内容自然，故判定为 Real。 |
| cross_remaining68 | AIForge-Doc-v2 | d63c8cc7cb09a772fc2c | Fake/Tampered | SYSTEM_FAILURE | Uncertain | probe->trufor->pim | 0.9146 | B,H | 整图来源检测支持真实拍摄，但局部编辑检测呈现高响应区域，证据冲突，无法确定最终结论。 |
| cross_remaining68 | FFHQ-FM-GAN | 784c2b3d6420bf6a386a | Fake/Tampered | Real | Real | probe->trufor | 0.2885 | B | 整图AI生成概率低（0.055），局部TruFor异常分数低（0.288），无具体编辑疑点，支持为真实拍摄。 |
| cross_remaining68 | AIForge-Doc-v2 | 93dbae41f4867c44aeab | Fake/Tampered | Real | Real | probe->trufor | 0.0623 | A | PROBE 得分极低（0.02）支持真实拍摄；TruFor 图级异常分数低（0.06），候选响应中等且可靠性中等，无强证据支持局部编辑；图像内容为标准印刷表格，无可见编辑痕迹。 |

## 三、B1 深判剩余总体错误逐样本

### orig60（总体剩余 14 条非正确）

| set_group | dataset | sample_id | truth | formal | raw | order | trufor_score | local | loc_hit | attribution | report_excerpt |
|---|---|---|---|---|---|---|---|---|---|---|---|
| orig_remaining44 | GenImage | genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95 | Real/Not tampered | Fake/Tampered | Fake/Tampered | probe->trufor | 0.634 | Tampered | False | D | 图像整体真伪检测显示为真实拍摄倾向，但局部编辑检测发现企鹅主体区域存在高响应且高可靠性的异常，无自然结构解释，支持局部编辑存在，因此整体判断为伪造，局部编辑状态为已编辑。 |
| orig_remaining44 | MNW | mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95 | Fake/Not tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | Fake/Uncertain | probe->trufor | 0.1063 | SYSTEM_FAILURE | False | I | 图像整体AI生成嫌疑极高（PROBE得分0.9978，位于高分档），足以支持整体为Fake。局部编辑未检测，TruFor图级异常分数低（0.1063），三个候选响应中等、可靠性中等，不足以支持局部Tampered，故局部判定为Uncertain。 |
| orig_remaining44 | MNW | mnw__Real__DIV2K_valid_HR__0879__q95 | Real/Not tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | Real/Not tampered | probe->trufor->pim | 0.0183 | SYSTEM_FAILURE | False | H | 图像整体呈现自然真实，PROBE 全局真伪分数极低（0.0063），支持整图真实。TruFor 和 PIM 的局部编辑检测均未发现可确认的编辑痕迹，其候选区域响应虽存在但可靠性不足，且无法与原图自然结构匹配，故支持局部未被编辑。 |
| orig_remaining44 | MNW | mnw__Real__DIV2K_valid_HR__0857__q95 | Real/Not tampered | Uncertain/Not tampered | Uncertain/Not tampered | probe->trufor | 0.0903 | Not tampered | False | - | 图像整体视觉自然，无明显局部编辑痕迹；PROBE工具分数位于中间区间，仅提供弱方向信号，不足以支持整图真实或虚假；TruFor局部检测未发现强编辑证据，且可靠性偏低，因此局部判断为Not tampered；整体结论为Uncertain。 |
| orig_remaining44 | AutoSplice | autosplice__44747__authentic | Real/Not tampered | Uncertain/Not tampered | Uncertain/Not tampered | probe->trufor | 0.2271 | Not tampered | False | - | 图像整体未见明显局部编辑痕迹，但 PROBE 分数中性，提示需进一步检查局部是否存在隐蔽编辑。TruFor 检测出的三个候选区域均未达到强候选标准，且响应未见明显拼接或生成痕迹，不足以支持局部 Tampered。因此，局部判断为 Not tampered。整体真伪判断为 Uncertain，因 PROBE 分数中性，且局部编辑证据不足。 |
| orig_remaining44 | AutoSplice | autosplice__67476__authentic | Real/Not tampered | Fake/Not tampered | Fake/Not tampered | probe->trufor | 0.2453 | Not tampered | False | - | 图像整体AI生成嫌疑高（PROBE分数0.8437，高分档），支持整体为Fake；局部编辑检测无强信号（TruFor分数0.2453，低分档），支持未被编辑。 |
| orig16 | AutoSplice | autosplice__51724__authentic | Real/Not tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | Fake/Tampered | trufor->pim | 0.2381 | SYSTEM_FAILURE | False | H | 图像中镜片反射内容与真实环境不匹配，局部取证检测在该区域呈现中等强度异常响应，结合视觉观察支持存在局部编辑。 |
| orig_remaining44 | Columbia | columbia__canong3_kodakdcs330_sub_13__authentic | Real/Not tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | Real/Not tampered | probe->trufor | 0.2197 | SYSTEM_FAILURE | False | H | 图像整体为真实拍摄，无局部编辑痕迹。PROBE 判定整图真伪为 Real（低档），TruFor 的局部编辑检测未发现强信号，其候选区域的异常响应可被自然结构解释，因此判定为 Not tampered。 |
| orig_remaining44 | GenImage | genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95 | Fake/Not tampered | Uncertain/Not tampered | Uncertain/Not tampered | probe->trufor | 0.1414 | Not tampered | False | - | 图像整体真伪检测分数为0.5132，位于中间区间，仅提供较弱的方向信号，未达到足以支持整体Fake的强上档。局部编辑检测分数为0.1414，位于低档，明显减弱存在局部编辑的嫌疑，但不排除小范围或隐蔽编辑。图像无明显可见的拼接痕迹、压缩块或传感器噪声，因此无法从视觉上判断其是否为真实拍摄或局部编辑。当前证据支持“Not tampered”，且整体 verdic |
| orig16 | GenImage | genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95 | Real/Not tampered | Fake/Tampered | Fake/Tampered | probe->trufor | 0.4864 | Tampered | False | D | 整图 probe 得分极低，支持整图真实，但局部 TruFor 在无人机主体区域检测到高响应异常，与视觉疑点吻合，支持局部编辑。总体判断为 Fake，局部判断为 Tampered。 |
| orig_remaining44 | AutoSplice | autosplice__41587__edited | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.8564 | Not tampered | False | C,F | 图像整体真伪检测（probe）显示极低AI生成概率（0.0027），支持图像为真实拍摄。局部编辑检测（trufor）虽显示高异常信号，但该信号位于图像边缘区域，无明显编辑痕迹，且缺乏具体可解释的编辑结构，不足以支持局部编辑结论。因此，图像整体为真实，无局部编辑。 |
| orig_remaining44 | AutoSplice | autosplice__63067__authentic | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | probe->trufor | 0.1354 | Uncertain | False | - | 图像整体真伪证据支持真实拍摄，但局部编辑测量未发现足够证据支持或否定局部篡改，因此结论为不确定。 |
| orig_remaining44 | EditBench | eb_gen_016_letter_style_real__original | Fake/Not tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.3822 | Not tampered | False | - | 图像整体呈现自然砖墙纹理和立体字母，无明显局部编辑痕迹。probe工具显示整图AI生成嫌疑较弱（0.335），trufor工具检测到的高响应区域（右下角水印）可解释为水印本身，而非编辑。因此，图像为真实，未发现局部编辑。 |
| orig16 | EditBench | eb_gen_110_gecko__edited | Fake/Tampered | Uncertain/Not tampered | Uncertain/Not tampered | probe->trufor | 0.5091 | Not tampered | False | C | 图像整体视觉自然，无明显局部编辑痕迹。PROBE 高分（0.6929）增强 AI 生成嫌疑，但未提供局部编辑证据；TruFor 未发现足够支持局部编辑的高响应且高可靠性的候选区域。结论为 Uncertain，因证据不足以确定整图真伪或局部编辑状态。 |

### cross80_valid76（总体剩余 37 条非正确）

| set_group | dataset | sample_id | truth | formal | raw | order | trufor_score | local | loc_hit | attribution | report_excerpt |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cross_remaining68 | FakeFlickr | 3a0c3df5995babd37357 | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | probe |  | Uncertain | False | - | 整图真伪由 PROBE 支持为 Real，但局部编辑未测量，无法确认是否存在局部修改，故整体结论为 Uncertain。 |
| cross_remaining68 | FakeFlickr | 1dcc59f630a123e8cc3a | Fake/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | probe->trufor | 0.1931 | Uncertain | False | - | 图像整体呈现高真实感，probe 工具显示整图 AI 生成嫌疑极低，更倾向于真实拍摄。但 trufor 工具检测到三个候选区域（c1、c2、c3），其中 c1 的异常响应明显，但同区可靠性偏低，无法确定具体编辑方式。因此，局部编辑判断为 Uncertain。 |
| cross_remaining68 | FakeFlickr | b705aa632ad2f04c3d70 | Fake/Not tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.3201 | Not tampered | False | - | 图像整体为真实拍摄（PROBE 分数 0.0008，低档），局部编辑检测无强信号（TruFor 图级分数 0.3201，低档），候选区域响应与可靠性均未达强档，且原图内容可解释为自然结构，故判定为真实且未被局部编辑。 |
| cross_remaining68 | FakeFlickr | 3f79aa1d2cc7ed010c26 | Fake/Not tampered | Real/Not tampered | Real/Not tampered | probe->trufor->pim | 0.0645 | Not tampered | False | - | 图像整体为真实拍摄，未被局部编辑。PROBE 显示整图无 AI 生成迹象；TruFor 和 PIM 均未发现足够证据支持局部编辑，且无具体自然结构可解释异常。图像在视觉上无明显拼接、重复纹理或异常噪点，符合自然场景特征。 |
| cross_remaining68 | FakeFlickr | 36afe02396151c371421 | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.2395 | Not tampered | False | A | 图像整体由真实拍摄，无AI生成迹象，且未发现局部编辑痕迹。 |
| cross_remaining68 | FakeFlickr | f05f4e014cc050aaaee8 | Fake/Tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | Uncertain/Uncertain | probe->trufor | 0.4554 | SYSTEM_FAILURE | False | C,H | 图像整体由 PROBE 判定为真实拍摄，但局部编辑检测（TruFor）未发现足够可靠证据支持编辑或排除编辑，且 PIM 未测量，因此局部状态为 Uncertain。 |
| cross_remaining68 | FakeFlickr | 2c17a92a54bfd5adbe2b | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.3831 | Not tampered | False | A | 整图真伪由 PROBE 判定为 Real（低档分数 0.000419），局部编辑由 TruFor 判定为 Not tampered（图级分数 0.3831，候选 c1 响应明显但可靠性中等，内容无异常）。整体可信度中等。 |
| cross_remaining68 | FakeFlickr | c1fb228d0fc3038065ef | Fake/Tampered | Real/Uncertain | Real/Uncertain | probe->trufor | 0.7428 | Uncertain | False | A,J | 整图真伪检测（probe）显示低AI生成嫌疑，支持为真实拍摄；局部编辑检测（trufor）显示存在局部篡改嫌疑，但同区可靠性不足且无具体自然结构可解释异常响应，故局部状态为Uncertain。 |
| cross_remaining68 | COVERAGE | a72379f4e2e7f79ce0bb | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.1367 | Not tampered | False | A | 图像整体为真实拍摄，无明显AI生成痕迹，且未发现局部编辑迹象。 |
| cross12 | COVERAGE | d079f9cff5713a4fd680 | Fake/Tampered | Real/Uncertain | Real/Uncertain | probe->trufor | 0.999 | Uncertain | True | C,F | 图像整体为真实拍摄，无明显AI生成痕迹。局部编辑检测显示候选区域 [219, 97, 770, 489] 存在高响应与高可靠性，但无具体原图结构可解释，因此局部结论为Uncertain。 |
| cross_remaining68 | COVERAGE | 9680e51c2db92eb43154 | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.0865 | Not tampered | False | A | 图像整体为真实拍摄，无明显局部编辑痕迹。TruFor 的局部编辑检测分数较低，且其高响应区域与屏幕显示内容吻合，未见明显拼接或重影，因此判断未发生局部编辑。 |
| cross12 | COVERAGE | 7f1614ff5ac79928a721 | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.2349 | Not tampered | False | C | 图像整体为真实拍摄，无AI生成迹象，且未发现局部编辑痕迹。 |
| cross_remaining68 | COVERAGE | 1ea2a3f3647dd9dffbfe | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | probe->trufor | 0.0469 | Uncertain | False | - | 图像整体真伪倾向真实（PROBE 低分），但局部编辑状态未知（TruFor 低分且无强候选），因此整体判断为 Uncertain。 |
| cross_remaining68 | COVERAGE | dafe4755258675806829 | Real/Not tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | Real/Not tampered | probe->trufor | 0.2954 | SYSTEM_FAILURE | False | H | 图像整体呈现真实拍摄特征，PROBE 工具检测分数极低，支持真实；TruFor 工具检测局部编辑信号偏弱，三个候选区域响应与可靠性均未达强档，无法支持局部 Tampered，故局部判断为未编辑。但局部编辑尚未测量，结论存在不确定性。 |
| cross12 | OpenForensics | 9160511fbf1d8b879e2e | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.9226 | Not tampered | False | - | 图像整体通过整图真伪检测（PROBE 分数 0.0271，低档，支持 Real），局部编辑检测（TruFor）虽显示高响应区域，但对应原图内容为自然拍摄特征（面部、衣物），可解释为图像噪声或纹理，未发现局部编辑痕迹，因此判定为真实拍摄，未发现局部编辑。 |
| cross_remaining68 | OpenForensics | f71fdad79074fe38c525 | Fake/Tampered | Uncertain/Uncertain | Uncertain/Uncertain | probe |  | Uncertain | False | B,E,J | 图像整体呈现自然拍摄特征，PROBE 低分支持真实，但局部编辑未测量，无法排除局部篡改，故整体判定为 Uncertain。 |
| cross_remaining68 | DocTamper | 1002b0012ba52394e29a | Fake/Tampered | Uncertain/Uncertain | Uncertain/Uncertain | probe->trufor | 0.1029 | Uncertain | False | A,J | 图像整体呈现低分辨率、模糊文字和像素化特征，可能为低质量扫描或压缩导致，亦可能为生成图像或局部编辑痕迹。PROBE工具返回原始分数0.251（较低档），减弱整图AI生成嫌疑，但不单独支持Real，也不排除局部编辑。TruFor工具返回图级异常分数0.1029（低档），减弱局部编辑嫌疑，其候选区域响应未达强档，可靠性偏低或中等，无具体原图结构能解释响应，无法确 |
| cross_remaining68 | DocTamper | cf8089733cded955a642 | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.163 | Not tampered | False | A | 图像整体为真实来源，PROBE 分数低，支持 Real。局部无明显编辑痕迹，TruFor 图级分数低且无高响应区域，支持 Not tampered。 |
| cross_remaining68 | DocTamper | c82379f6d02bbe1e8471 | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.1615 | Not tampered | False | A | 图像整体为印刷文字，视觉上无明显拼接或编辑痕迹，PROBE 工具分数极低支持真实，TruFor 工具未发现强局部编辑信号，三个候选区域响应中等且可靠性中等，无具体原图结构可解释，故局部判断为 Not tampered。 |
| cross_remaining68 | DocTamper | e1101959fb512615daaf | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor->pim | 0.1657 | Not tampered | False | A | 图像整体为真实印刷品，AI生成嫌疑极低（PROBE分数0.0037，低档），局部编辑检测（TruFor、PIM）未发现足够证据支持编辑（图级分数0.1657，低档；候选响应均接近阈值，无强候选或可解释结构；PIM主候选与TruFor候选无实际掩码交集）。 |
| cross_remaining68 | DocTamper | d721a0f013541a565768 | Fake/Tampered | Uncertain/Not tampered | Uncertain/Not tampered | probe->trufor | 0.6681 | Not tampered | False | - | 图像整体呈现真实收据特征，文字清晰、排版规整，无明显局部编辑痕迹。PROBE 工具分数为 0.4303（低于阈值 0.5），仅提供较弱的 Real 方向信号，不足以单独支持或否定整图 AI 生成。TruFor 返回的局部候选 c1（[756, 453, 832, 477]）和 c2（[732, 463, 752, 480]）响应明显但可靠性偏低，且无具体自然 |
| cross_remaining68 | DocTamper | 3ff4b93e53f580a90b45 | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.2674 | Not tampered | False | C | 图像整体为真实拍摄，无AI生成痕迹；局部编辑检测未发现强异常信号，所有响应区域均被原图内容解释为自然结构，故判定无局部编辑。 |
| cross_remaining68 | DocTamper | 163d58d9ec501ba3ddf0 | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.0806 | Not tampered | False | - | 图像整体为常规收据，无明显AI生成或局部编辑痕迹，PROBE检测分数较低支持真实，TruFor局部检测未发现足够证据支持编辑，故局部状态为Not tampered。 |
| cross_remaining68 | DocTamper | fa1c3daa14eb8bf03d22 | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.0578 | Not tampered | False | - | 图像整体为真实来源，PROBE 工具检测分数低，支持真实拍摄或扫描；局部编辑检测（TruFor）显示无明显编辑痕迹，候选响应接近阈值且可靠性高，支持局部未被编辑。 |
| cross_remaining68 | FFHQ-FM-Diffusion | 21c4c985d98c2851e44f | Fake/Tampered | Real/Uncertain | Real/Uncertain | probe->trufor | 0.3642 | Uncertain | False | J | 图像整体真伪由 PROBE 工具支持为真实拍摄，其原始分数极低，大幅减弱 AI 生成嫌疑。局部编辑由 TruFor 工具检测，主要候选 c1（[944, 0, 1000, 989]）的区域响应明显且同区可靠性高，但无具体自然结构解释该异常，因此局部结论为 Uncertain。 |
| cross_remaining68 | FFHQ-FM-GAN | c5f20f1171d3afa380fa | Fake/Tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | Real/Not tampered | probe->trufor | 0.4049 | SYSTEM_FAILURE | False | H | 图像整体为真实拍摄，无局部编辑痕迹。整图真伪由 probe 判定为 Real，局部编辑检测（trufor）未发现足以支持编辑的明确证据，且高响应区域与原图内容无明显冲突或可解释的异常结构。 |
| cross_remaining68 | AIForge-Doc-v2 | 18fcfac2160b17ed493b | Fake/Tampered | Real/Uncertain | Real/Uncertain | probe->trufor | 0.0662 | Uncertain | False | A,J | 图像整体为真实打印文档，PROBE 工具检测分数为 0.0496（低档），支持真实；TruFor 局部检测图级分数为 0.0662（低档），三个候选区域响应明显但可靠性很低，无具体原图结构可解释，故局部结论为 Uncertain。 |
| cross_remaining68 | FFHQ-FM-GAN | 46335ce8308880218dd4 | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.5048 | Not tampered | False | C | 图像整体呈现自然、真实的毕业典礼场景，无明显局部编辑痕迹。TruFor 的高响应区域因可靠性不足，不足以支持局部编辑结论。整体真伪检测工具（probe）分数较低，支持图像为真实拍摄。 |
| cross_remaining68 | FFHQ-FM-Diffusion | d65c4d2827e6735fec67 | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.0893 | Not tampered | False | - | 图像整体真伪由 PROBE 工具评估为 Real，其原始分数位于低档，显著减弱 AI 生成嫌疑。局部编辑由 TruFor 工具评估，其图级异常分数位于低档，三个候选区域响应均为中等，同区可靠性较高，但未达强候选标准，且无具体自然结构可解释异常，因此局部结论为 Not tampered。 |
| cross_remaining68 | FFHQ-FM-GAN | 1a4ee05b9cc22fbf8fff | Fake/Tampered | Real/Uncertain | Real/Uncertain | probe->trufor | 0.1846 | Uncertain | False | C,J | 整图AI生成概率极低（0.0014），支持整体为真实拍摄；局部编辑检测未达强候选标准，无明确编辑迹象，故局部编辑状态为不确定。 |
| cross_remaining68 | AIForge-Doc-v2 | 779d011aa66b4a08b65e | Fake/Tampered | Real/Uncertain | Real/Uncertain | probe->trufor | 0.753 | Uncertain | False | C,J | 图像整体为真实拍摄，PROBE 分数较低（0.393）表明无明显 AI 生成嫌疑。TruFor 检测到局部高响应区域（c1），但该区域为收据文字部分，缺乏具体自然结构解释异常，因此局部编辑嫌疑仍存疑。整体判断为真实，但局部编辑可能性未排除。 |
| cross12 | FFHQ-FM-Diffusion | 9b01b82a9ae23a2dae71 | Real/Not tampered | Fake/Tampered | Fake/Tampered | probe->trufor | 0.6016 | Tampered | False | D | 图像整体为真实拍摄，但局部存在编辑嫌疑，主要集中在人物腰部及裙摆区域。 |
| cross_remaining68 | FFHQ-FM-Diffusion | 035e251a8a022218f77b | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.5413 | Not tampered | False | C | 图像整体呈现自然摄影质感，整图AI生成倾向极低（probe 0.0007），局部编辑检测（trufor）未发现足以支持编辑的强候选或明确异常，原图内容与异常响应无明显冲突，因此判断为真实拍摄。 |
| cross_remaining68 | AIForge-Doc-v2 | d63c8cc7cb09a772fc2c | Fake/Tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | Real/Not tampered | probe->trufor | 0.9146 | SYSTEM_FAILURE | False | C,H | 图像整体为真实打印收据，PROBE 工具检测其整图真伪分数为 0.0055（低），支持图像为真实；TruFor 工具检测局部编辑分数为 0.9146（高），但其高响应区域无具体自然结构可解释，且可靠性为中等，结合视觉无异常，可认为无局部编辑。因此，图像为真实，无局部编辑。 |
| cross_remaining68 | FFHQ-FM-GAN | 784c2b3d6420bf6a386a | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.2885 | Not tampered | False | C | 图像整体呈现自然光照与真实纹理，PROBE 分数低（0.05526）显著减弱 AI 生成嫌疑，支持整体为 Real；局部编辑检测（TruFor）图级分数低（0.2885），三个候选区域响应与可靠性均为中等，无明确局部编辑痕迹，故局部结论为 Not tampered。 |
| cross_remaining68 | FFHQ-FM-GAN | d168df28f01ea874bfac | Real/Not tampered | Fake/Tampered | Fake/Tampered | probe->trufor | 0.2184 | Tampered | False | D | 图像整体为真实拍摄，但局部存在编辑嫌疑，主要集中在人物主体区域，TruFor 检测到明显异常响应，虽可靠性偏低，但与原图内容吻合，支持局部编辑。 |
| cross_remaining68 | AIForge-Doc-v2 | 93dbae41f4867c44aeab | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor->pim | 0.0623 | Not tampered | False | A | 图像整体为真实，局部编辑检测未发现足够证据支持编辑，因此判定为未被编辑。 |

### merged_valid136（总体剩余 51 条非正确）

| set_group | dataset | sample_id | truth | formal | raw | order | trufor_score | local | loc_hit | attribution | report_excerpt |
|---|---|---|---|---|---|---|---|---|---|---|---|
| orig_remaining44 | GenImage | genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95 | Real/Not tampered | Fake/Tampered | Fake/Tampered | probe->trufor | 0.634 | Tampered | False | D | 图像整体真伪检测显示为真实拍摄倾向，但局部编辑检测发现企鹅主体区域存在高响应且高可靠性的异常，无自然结构解释，支持局部编辑存在，因此整体判断为伪造，局部编辑状态为已编辑。 |
| orig_remaining44 | MNW | mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95 | Fake/Not tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | Fake/Uncertain | probe->trufor | 0.1063 | SYSTEM_FAILURE | False | I | 图像整体AI生成嫌疑极高（PROBE得分0.9978，位于高分档），足以支持整体为Fake。局部编辑未检测，TruFor图级异常分数低（0.1063），三个候选响应中等、可靠性中等，不足以支持局部Tampered，故局部判定为Uncertain。 |
| orig_remaining44 | MNW | mnw__Real__DIV2K_valid_HR__0879__q95 | Real/Not tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | Real/Not tampered | probe->trufor->pim | 0.0183 | SYSTEM_FAILURE | False | H | 图像整体呈现自然真实，PROBE 全局真伪分数极低（0.0063），支持整图真实。TruFor 和 PIM 的局部编辑检测均未发现可确认的编辑痕迹，其候选区域响应虽存在但可靠性不足，且无法与原图自然结构匹配，故支持局部未被编辑。 |
| orig_remaining44 | MNW | mnw__Real__DIV2K_valid_HR__0857__q95 | Real/Not tampered | Uncertain/Not tampered | Uncertain/Not tampered | probe->trufor | 0.0903 | Not tampered | False | - | 图像整体视觉自然，无明显局部编辑痕迹；PROBE工具分数位于中间区间，仅提供弱方向信号，不足以支持整图真实或虚假；TruFor局部检测未发现强编辑证据，且可靠性偏低，因此局部判断为Not tampered；整体结论为Uncertain。 |
| orig_remaining44 | AutoSplice | autosplice__44747__authentic | Real/Not tampered | Uncertain/Not tampered | Uncertain/Not tampered | probe->trufor | 0.2271 | Not tampered | False | - | 图像整体未见明显局部编辑痕迹，但 PROBE 分数中性，提示需进一步检查局部是否存在隐蔽编辑。TruFor 检测出的三个候选区域均未达到强候选标准，且响应未见明显拼接或生成痕迹，不足以支持局部 Tampered。因此，局部判断为 Not tampered。整体真伪判断为 Uncertain，因 PROBE 分数中性，且局部编辑证据不足。 |
| orig_remaining44 | AutoSplice | autosplice__67476__authentic | Real/Not tampered | Fake/Not tampered | Fake/Not tampered | probe->trufor | 0.2453 | Not tampered | False | - | 图像整体AI生成嫌疑高（PROBE分数0.8437，高分档），支持整体为Fake；局部编辑检测无强信号（TruFor分数0.2453，低分档），支持未被编辑。 |
| orig16 | AutoSplice | autosplice__51724__authentic | Real/Not tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | Fake/Tampered | trufor->pim | 0.2381 | SYSTEM_FAILURE | False | H | 图像中镜片反射内容与真实环境不匹配，局部取证检测在该区域呈现中等强度异常响应，结合视觉观察支持存在局部编辑。 |
| orig_remaining44 | Columbia | columbia__canong3_kodakdcs330_sub_13__authentic | Real/Not tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | Real/Not tampered | probe->trufor | 0.2197 | SYSTEM_FAILURE | False | H | 图像整体为真实拍摄，无局部编辑痕迹。PROBE 判定整图真伪为 Real（低档），TruFor 的局部编辑检测未发现强信号，其候选区域的异常响应可被自然结构解释，因此判定为 Not tampered。 |
| orig_remaining44 | GenImage | genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95 | Fake/Not tampered | Uncertain/Not tampered | Uncertain/Not tampered | probe->trufor | 0.1414 | Not tampered | False | - | 图像整体真伪检测分数为0.5132，位于中间区间，仅提供较弱的方向信号，未达到足以支持整体Fake的强上档。局部编辑检测分数为0.1414，位于低档，明显减弱存在局部编辑的嫌疑，但不排除小范围或隐蔽编辑。图像无明显可见的拼接痕迹、压缩块或传感器噪声，因此无法从视觉上判断其是否为真实拍摄或局部编辑。当前证据支持“Not tampered”，且整体 verdic |
| orig16 | GenImage | genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95 | Real/Not tampered | Fake/Tampered | Fake/Tampered | probe->trufor | 0.4864 | Tampered | False | D | 整图 probe 得分极低，支持整图真实，但局部 TruFor 在无人机主体区域检测到高响应异常，与视觉疑点吻合，支持局部编辑。总体判断为 Fake，局部判断为 Tampered。 |
| orig_remaining44 | AutoSplice | autosplice__41587__edited | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.8564 | Not tampered | False | C,F | 图像整体真伪检测（probe）显示极低AI生成概率（0.0027），支持图像为真实拍摄。局部编辑检测（trufor）虽显示高异常信号，但该信号位于图像边缘区域，无明显编辑痕迹，且缺乏具体可解释的编辑结构，不足以支持局部编辑结论。因此，图像整体为真实，无局部编辑。 |
| orig_remaining44 | AutoSplice | autosplice__63067__authentic | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | probe->trufor | 0.1354 | Uncertain | False | - | 图像整体真伪证据支持真实拍摄，但局部编辑测量未发现足够证据支持或否定局部篡改，因此结论为不确定。 |
| orig_remaining44 | EditBench | eb_gen_016_letter_style_real__original | Fake/Not tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.3822 | Not tampered | False | - | 图像整体呈现自然砖墙纹理和立体字母，无明显局部编辑痕迹。probe工具显示整图AI生成嫌疑较弱（0.335），trufor工具检测到的高响应区域（右下角水印）可解释为水印本身，而非编辑。因此，图像为真实，未发现局部编辑。 |
| orig16 | EditBench | eb_gen_110_gecko__edited | Fake/Tampered | Uncertain/Not tampered | Uncertain/Not tampered | probe->trufor | 0.5091 | Not tampered | False | C | 图像整体视觉自然，无明显局部编辑痕迹。PROBE 高分（0.6929）增强 AI 生成嫌疑，但未提供局部编辑证据；TruFor 未发现足够支持局部编辑的高响应且高可靠性的候选区域。结论为 Uncertain，因证据不足以确定整图真伪或局部编辑状态。 |
| cross_remaining68 | FakeFlickr | 3a0c3df5995babd37357 | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | probe |  | Uncertain | False | - | 整图真伪由 PROBE 支持为 Real，但局部编辑未测量，无法确认是否存在局部修改，故整体结论为 Uncertain。 |
| cross_remaining68 | FakeFlickr | 1dcc59f630a123e8cc3a | Fake/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | probe->trufor | 0.1931 | Uncertain | False | - | 图像整体呈现高真实感，probe 工具显示整图 AI 生成嫌疑极低，更倾向于真实拍摄。但 trufor 工具检测到三个候选区域（c1、c2、c3），其中 c1 的异常响应明显，但同区可靠性偏低，无法确定具体编辑方式。因此，局部编辑判断为 Uncertain。 |
| cross_remaining68 | FakeFlickr | b705aa632ad2f04c3d70 | Fake/Not tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.3201 | Not tampered | False | - | 图像整体为真实拍摄（PROBE 分数 0.0008，低档），局部编辑检测无强信号（TruFor 图级分数 0.3201，低档），候选区域响应与可靠性均未达强档，且原图内容可解释为自然结构，故判定为真实且未被局部编辑。 |
| cross_remaining68 | FakeFlickr | 3f79aa1d2cc7ed010c26 | Fake/Not tampered | Real/Not tampered | Real/Not tampered | probe->trufor->pim | 0.0645 | Not tampered | False | - | 图像整体为真实拍摄，未被局部编辑。PROBE 显示整图无 AI 生成迹象；TruFor 和 PIM 均未发现足够证据支持局部编辑，且无具体自然结构可解释异常。图像在视觉上无明显拼接、重复纹理或异常噪点，符合自然场景特征。 |
| cross_remaining68 | FakeFlickr | 36afe02396151c371421 | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.2395 | Not tampered | False | A | 图像整体由真实拍摄，无AI生成迹象，且未发现局部编辑痕迹。 |
| cross_remaining68 | FakeFlickr | f05f4e014cc050aaaee8 | Fake/Tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | Uncertain/Uncertain | probe->trufor | 0.4554 | SYSTEM_FAILURE | False | C,H | 图像整体由 PROBE 判定为真实拍摄，但局部编辑检测（TruFor）未发现足够可靠证据支持编辑或排除编辑，且 PIM 未测量，因此局部状态为 Uncertain。 |
| cross_remaining68 | FakeFlickr | 2c17a92a54bfd5adbe2b | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.3831 | Not tampered | False | A | 整图真伪由 PROBE 判定为 Real（低档分数 0.000419），局部编辑由 TruFor 判定为 Not tampered（图级分数 0.3831，候选 c1 响应明显但可靠性中等，内容无异常）。整体可信度中等。 |
| cross_remaining68 | FakeFlickr | c1fb228d0fc3038065ef | Fake/Tampered | Real/Uncertain | Real/Uncertain | probe->trufor | 0.7428 | Uncertain | False | A,J | 整图真伪检测（probe）显示低AI生成嫌疑，支持为真实拍摄；局部编辑检测（trufor）显示存在局部篡改嫌疑，但同区可靠性不足且无具体自然结构可解释异常响应，故局部状态为Uncertain。 |
| cross_remaining68 | COVERAGE | a72379f4e2e7f79ce0bb | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.1367 | Not tampered | False | A | 图像整体为真实拍摄，无明显AI生成痕迹，且未发现局部编辑迹象。 |
| cross12 | COVERAGE | d079f9cff5713a4fd680 | Fake/Tampered | Real/Uncertain | Real/Uncertain | probe->trufor | 0.999 | Uncertain | True | C,F | 图像整体为真实拍摄，无明显AI生成痕迹。局部编辑检测显示候选区域 [219, 97, 770, 489] 存在高响应与高可靠性，但无具体原图结构可解释，因此局部结论为Uncertain。 |
| cross_remaining68 | COVERAGE | 9680e51c2db92eb43154 | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.0865 | Not tampered | False | A | 图像整体为真实拍摄，无明显局部编辑痕迹。TruFor 的局部编辑检测分数较低，且其高响应区域与屏幕显示内容吻合，未见明显拼接或重影，因此判断未发生局部编辑。 |
| cross12 | COVERAGE | 7f1614ff5ac79928a721 | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.2349 | Not tampered | False | C | 图像整体为真实拍摄，无AI生成迹象，且未发现局部编辑痕迹。 |
| cross_remaining68 | COVERAGE | 1ea2a3f3647dd9dffbfe | Real/Not tampered | Uncertain/Uncertain | Uncertain/Uncertain | probe->trufor | 0.0469 | Uncertain | False | - | 图像整体真伪倾向真实（PROBE 低分），但局部编辑状态未知（TruFor 低分且无强候选），因此整体判断为 Uncertain。 |
| cross_remaining68 | COVERAGE | dafe4755258675806829 | Real/Not tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | Real/Not tampered | probe->trufor | 0.2954 | SYSTEM_FAILURE | False | H | 图像整体呈现真实拍摄特征，PROBE 工具检测分数极低，支持真实；TruFor 工具检测局部编辑信号偏弱，三个候选区域响应与可靠性均未达强档，无法支持局部 Tampered，故局部判断为未编辑。但局部编辑尚未测量，结论存在不确定性。 |
| cross12 | OpenForensics | 9160511fbf1d8b879e2e | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.9226 | Not tampered | False | - | 图像整体通过整图真伪检测（PROBE 分数 0.0271，低档，支持 Real），局部编辑检测（TruFor）虽显示高响应区域，但对应原图内容为自然拍摄特征（面部、衣物），可解释为图像噪声或纹理，未发现局部编辑痕迹，因此判定为真实拍摄，未发现局部编辑。 |
| cross_remaining68 | OpenForensics | f71fdad79074fe38c525 | Fake/Tampered | Uncertain/Uncertain | Uncertain/Uncertain | probe |  | Uncertain | False | B,E,J | 图像整体呈现自然拍摄特征，PROBE 低分支持真实，但局部编辑未测量，无法排除局部篡改，故整体判定为 Uncertain。 |
| cross_remaining68 | DocTamper | 1002b0012ba52394e29a | Fake/Tampered | Uncertain/Uncertain | Uncertain/Uncertain | probe->trufor | 0.1029 | Uncertain | False | A,J | 图像整体呈现低分辨率、模糊文字和像素化特征，可能为低质量扫描或压缩导致，亦可能为生成图像或局部编辑痕迹。PROBE工具返回原始分数0.251（较低档），减弱整图AI生成嫌疑，但不单独支持Real，也不排除局部编辑。TruFor工具返回图级异常分数0.1029（低档），减弱局部编辑嫌疑，其候选区域响应未达强档，可靠性偏低或中等，无具体原图结构能解释响应，无法确 |
| cross_remaining68 | DocTamper | cf8089733cded955a642 | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.163 | Not tampered | False | A | 图像整体为真实来源，PROBE 分数低，支持 Real。局部无明显编辑痕迹，TruFor 图级分数低且无高响应区域，支持 Not tampered。 |
| cross_remaining68 | DocTamper | c82379f6d02bbe1e8471 | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.1615 | Not tampered | False | A | 图像整体为印刷文字，视觉上无明显拼接或编辑痕迹，PROBE 工具分数极低支持真实，TruFor 工具未发现强局部编辑信号，三个候选区域响应中等且可靠性中等，无具体原图结构可解释，故局部判断为 Not tampered。 |
| cross_remaining68 | DocTamper | e1101959fb512615daaf | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor->pim | 0.1657 | Not tampered | False | A | 图像整体为真实印刷品，AI生成嫌疑极低（PROBE分数0.0037，低档），局部编辑检测（TruFor、PIM）未发现足够证据支持编辑（图级分数0.1657，低档；候选响应均接近阈值，无强候选或可解释结构；PIM主候选与TruFor候选无实际掩码交集）。 |
| cross_remaining68 | DocTamper | d721a0f013541a565768 | Fake/Tampered | Uncertain/Not tampered | Uncertain/Not tampered | probe->trufor | 0.6681 | Not tampered | False | - | 图像整体呈现真实收据特征，文字清晰、排版规整，无明显局部编辑痕迹。PROBE 工具分数为 0.4303（低于阈值 0.5），仅提供较弱的 Real 方向信号，不足以单独支持或否定整图 AI 生成。TruFor 返回的局部候选 c1（[756, 453, 832, 477]）和 c2（[732, 463, 752, 480]）响应明显但可靠性偏低，且无具体自然 |
| cross_remaining68 | DocTamper | 3ff4b93e53f580a90b45 | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.2674 | Not tampered | False | C | 图像整体为真实拍摄，无AI生成痕迹；局部编辑检测未发现强异常信号，所有响应区域均被原图内容解释为自然结构，故判定无局部编辑。 |
| cross_remaining68 | DocTamper | 163d58d9ec501ba3ddf0 | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.0806 | Not tampered | False | - | 图像整体为常规收据，无明显AI生成或局部编辑痕迹，PROBE检测分数较低支持真实，TruFor局部检测未发现足够证据支持编辑，故局部状态为Not tampered。 |
| cross_remaining68 | DocTamper | fa1c3daa14eb8bf03d22 | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.0578 | Not tampered | False | - | 图像整体为真实来源，PROBE 工具检测分数低，支持真实拍摄或扫描；局部编辑检测（TruFor）显示无明显编辑痕迹，候选响应接近阈值且可靠性高，支持局部未被编辑。 |
| cross_remaining68 | FFHQ-FM-Diffusion | 21c4c985d98c2851e44f | Fake/Tampered | Real/Uncertain | Real/Uncertain | probe->trufor | 0.3642 | Uncertain | False | J | 图像整体真伪由 PROBE 工具支持为真实拍摄，其原始分数极低，大幅减弱 AI 生成嫌疑。局部编辑由 TruFor 工具检测，主要候选 c1（[944, 0, 1000, 989]）的区域响应明显且同区可靠性高，但无具体自然结构解释该异常，因此局部结论为 Uncertain。 |
| cross_remaining68 | FFHQ-FM-GAN | c5f20f1171d3afa380fa | Fake/Tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | Real/Not tampered | probe->trufor | 0.4049 | SYSTEM_FAILURE | False | H | 图像整体为真实拍摄，无局部编辑痕迹。整图真伪由 probe 判定为 Real，局部编辑检测（trufor）未发现足以支持编辑的明确证据，且高响应区域与原图内容无明显冲突或可解释的异常结构。 |
| cross_remaining68 | AIForge-Doc-v2 | 18fcfac2160b17ed493b | Fake/Tampered | Real/Uncertain | Real/Uncertain | probe->trufor | 0.0662 | Uncertain | False | A,J | 图像整体为真实打印文档，PROBE 工具检测分数为 0.0496（低档），支持真实；TruFor 局部检测图级分数为 0.0662（低档），三个候选区域响应明显但可靠性很低，无具体原图结构可解释，故局部结论为 Uncertain。 |
| cross_remaining68 | FFHQ-FM-GAN | 46335ce8308880218dd4 | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.5048 | Not tampered | False | C | 图像整体呈现自然、真实的毕业典礼场景，无明显局部编辑痕迹。TruFor 的高响应区域因可靠性不足，不足以支持局部编辑结论。整体真伪检测工具（probe）分数较低，支持图像为真实拍摄。 |
| cross_remaining68 | FFHQ-FM-Diffusion | d65c4d2827e6735fec67 | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.0893 | Not tampered | False | - | 图像整体真伪由 PROBE 工具评估为 Real，其原始分数位于低档，显著减弱 AI 生成嫌疑。局部编辑由 TruFor 工具评估，其图级异常分数位于低档，三个候选区域响应均为中等，同区可靠性较高，但未达强候选标准，且无具体自然结构可解释异常，因此局部结论为 Not tampered。 |
| cross_remaining68 | FFHQ-FM-GAN | 1a4ee05b9cc22fbf8fff | Fake/Tampered | Real/Uncertain | Real/Uncertain | probe->trufor | 0.1846 | Uncertain | False | C,J | 整图AI生成概率极低（0.0014），支持整体为真实拍摄；局部编辑检测未达强候选标准，无明确编辑迹象，故局部编辑状态为不确定。 |
| cross_remaining68 | AIForge-Doc-v2 | 779d011aa66b4a08b65e | Fake/Tampered | Real/Uncertain | Real/Uncertain | probe->trufor | 0.753 | Uncertain | False | C,J | 图像整体为真实拍摄，PROBE 分数较低（0.393）表明无明显 AI 生成嫌疑。TruFor 检测到局部高响应区域（c1），但该区域为收据文字部分，缺乏具体自然结构解释异常，因此局部编辑嫌疑仍存疑。整体判断为真实，但局部编辑可能性未排除。 |
| cross12 | FFHQ-FM-Diffusion | 9b01b82a9ae23a2dae71 | Real/Not tampered | Fake/Tampered | Fake/Tampered | probe->trufor | 0.6016 | Tampered | False | D | 图像整体为真实拍摄，但局部存在编辑嫌疑，主要集中在人物腰部及裙摆区域。 |
| cross_remaining68 | FFHQ-FM-Diffusion | 035e251a8a022218f77b | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.5413 | Not tampered | False | C | 图像整体呈现自然摄影质感，整图AI生成倾向极低（probe 0.0007），局部编辑检测（trufor）未发现足以支持编辑的强候选或明确异常，原图内容与异常响应无明显冲突，因此判断为真实拍摄。 |
| cross_remaining68 | AIForge-Doc-v2 | d63c8cc7cb09a772fc2c | Fake/Tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | Real/Not tampered | probe->trufor | 0.9146 | SYSTEM_FAILURE | False | C,H | 图像整体为真实打印收据，PROBE 工具检测其整图真伪分数为 0.0055（低），支持图像为真实；TruFor 工具检测局部编辑分数为 0.9146（高），但其高响应区域无具体自然结构可解释，且可靠性为中等，结合视觉无异常，可认为无局部编辑。因此，图像为真实，无局部编辑。 |
| cross_remaining68 | FFHQ-FM-GAN | 784c2b3d6420bf6a386a | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor | 0.2885 | Not tampered | False | C | 图像整体呈现自然光照与真实纹理，PROBE 分数低（0.05526）显著减弱 AI 生成嫌疑，支持整体为 Real；局部编辑检测（TruFor）图级分数低（0.2885），三个候选区域响应与可靠性均为中等，无明确局部编辑痕迹，故局部结论为 Not tampered。 |
| cross_remaining68 | FFHQ-FM-GAN | d168df28f01ea874bfac | Real/Not tampered | Fake/Tampered | Fake/Tampered | probe->trufor | 0.2184 | Tampered | False | D | 图像整体为真实拍摄，但局部存在编辑嫌疑，主要集中在人物主体区域，TruFor 检测到明显异常响应，虽可靠性偏低，但与原图内容吻合，支持局部编辑。 |
| cross_remaining68 | AIForge-Doc-v2 | 93dbae41f4867c44aeab | Fake/Tampered | Real/Not tampered | Real/Not tampered | probe->trufor->pim | 0.0623 | Not tampered | False | A | 图像整体为真实，局部编辑检测未发现足够证据支持编辑，因此判定为未被编辑。 |

## 四、B1 深判局部错误/弃权与定位失败（编辑图漏检/未编辑图误报）

### orig60（局部错误/定位失败 15 条）

| sample_id | dataset | truth | formal | loc | loc_hit | bbox_iou | mask_iou | order | attribution | report_excerpt |
|---|---|---|---|---|---|---|---|---|---|---|
| genimage__Midjourney__303_midjourney_198__q95 | GenImage | Fake/Not tampered | Fake/Tampered | False | False |  |  | probe->trufor->pim | D,G | 整图AI生成嫌疑极高（PROBE原始分数0.9998，高分档），足以支持整体为Fake；局部编辑判断为Tampered，因整体Fake时局部必须为Tampered，且局部编辑证据虽弱但不足以否定整体Fake。 |
| genimage__SD15__836_sdv5_00039__q95 | GenImage | Fake/Not tampered | Fake/Tampered | False | False |  |  | probe->trufor | D,G | 图像整体为 AI 生成，且局部存在编辑痕迹，主要集中在镜框与镜腿连接处及镜腿末端。 |
| genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95 | GenImage | Real/Not tampered | Fake/Tampered | False | False |  |  | probe->trufor | D | 图像整体真伪检测显示为真实拍摄倾向，但局部编辑检测发现企鹅主体区域存在高响应且高可靠性的异常，无自然结构解释，支持局部编辑存在，因此整体判断为伪造，局部编辑状态为已编辑。 |
| mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95 | MNW | Fake/Not tampered | Fake/Tampered | False | False |  |  | probe->trufor | D,G | 图像整体呈现AI生成特征，probe工具返回高AI生成概率，支持整图为Fake。trufor工具检测到多个局部异常响应区域，虽未达强档，但覆盖人物关键部位，支持局部编辑存在。PIM未测量，但不能否定TruFor的独立证据。 |
| autosplice__51724__edited | AutoSplice | Fake/Tampered | Fake/Uncertain | False | False | 0.0 | 0.0 | probe->trufor | A,J | 图像整体高度疑似AI生成，但局部编辑检测未发现明确编辑痕迹，因此整体判断为Fake，局部编辑状态为Uncertain。 |
| eb_gen_045_letter_style_outdoor__original | EditBench | Fake/Not tampered | Fake/Tampered | False | False |  |  | probe->trufor | D,G | 图像整体为 AI 生成，右下角水印区域存在明显的后期添加痕迹，符合局部编辑特征。 |
| eb_gen_045_letter_style_outdoor__edited | EditBench | Fake/Tampered | Fake/Uncertain | False | False | 0.0 | 0.0 | probe->trufor | C,J | 整图 AI 生成嫌疑分数高达 0.927，支持整体为 AI 生成（Fake）。局部编辑检测分数为 0.191（低分档），未达到 Tampered 标准，且三个候选区域（c1、c2、c3）均未达到强候选标准，因此局部判断为 Uncertain。 |
| eb_gen_024_cat__edited | EditBench | Fake/Tampered | Fake/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | C | 图像整体呈现AI生成特征，PROBE检测分数0.8938（高档）支持整图为AI生成。局部TruFor检测未发现足够证据支持局部编辑（图级分数0.5006，候选响应高但可靠性中等，无具体结构可解释），故局部判为Not tampered。 |
| genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95 | GenImage | Real/Not tampered | Fake/Tampered | False | False |  |  | probe->trufor | D | 整图 probe 得分极低，支持整图真实，但局部 TruFor 在无人机主体区域检测到高响应异常，与视觉疑点吻合，支持局部编辑。总体判断为 Fake，局部判断为 Tampered。 |
| autosplice__41587__edited | AutoSplice | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | C,F | 图像整体真伪检测（probe）显示极低AI生成概率（0.0027），支持图像为真实拍摄。局部编辑检测（trufor）虽显示高异常信号，但该信号位于图像边缘区域，无明显编辑痕迹，且缺乏具体可解释的编辑结构，不足以支持局部编辑结论。因此，图像整体为真实，无局部编辑。 |
| autosplice__63067__edited | AutoSplice | Fake/Tampered | Fake/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | - | 图像整体呈现AI生成特征，PROBE检测分数高，支持整图为AI生成；局部编辑检测未发现足够证据支持编辑，因此整体判断为Fake，局部为Not tampered。 |
| autosplice__55762__edited | AutoSplice | Fake/Tampered | Fake/Tampered | True | False | 0.041 | 0.042 | probe->trufor | - | 图像整体呈现AI生成特征，PROBE工具检测得分为0.9998（高分档），显著支持整图AI生成嫌疑，故判定为Fake。局部编辑检测显示TruFor在[406,365,652,529]区域发现明显异常响应（mean_response=0.8539），同区可靠性为中等（0.5455），支持局部Tampered。 |
| eb_gen_081_ostrich__original | EditBench | Fake/Not tampered | Fake/Tampered | False | False |  |  | probe->trufor | D,G | 图像整体风格明显为AI生成，右下角水印区域存在局部编辑，支持图像为AI生成。 |
| eb_gen_081_ostrich__edited | EditBench | Fake/Tampered | Fake/Tampered | True | False | 0.0 | 0.0 | probe->trufor | - | 图像整体呈现AI生成特征，鸵鸟与犬类动物比例严重失调，风格化明显，右下角水印区域被TruFor检测为高异常响应和高可靠性，支持局部编辑或AI生成痕迹。整体为AI生成图像，局部存在编辑。 |
| eb_gen_110_gecko__edited | EditBench | Fake/Tampered | Uncertain/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | C | 图像整体视觉自然，无明显局部编辑痕迹。PROBE 高分（0.6929）增强 AI 生成嫌疑，但未提供局部编辑证据；TruFor 未发现足够支持局部编辑的高响应且高可靠性的候选区域。结论为 Uncertain，因证据不足以确定整图真伪或局部编辑状态。 |

### cross80_valid76（局部错误/定位失败 37 条）

| sample_id | dataset | truth | formal | loc | loc_hit | bbox_iou | mask_iou | order | attribution | report_excerpt |
|---|---|---|---|---|---|---|---|---|---|---|
| 36afe02396151c371421 | FakeFlickr | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | A | 图像整体由真实拍摄，无AI生成迹象，且未发现局部编辑痕迹。 |
| f05f4e014cc050aaaee8 | FakeFlickr | Fake/Tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | False | False | 0.0 | 0.0 | probe->trufor | C,H | 图像整体由 PROBE 判定为真实拍摄，但局部编辑检测（TruFor）未发现足够可靠证据支持编辑或排除编辑，且 PIM 未测量，因此局部状态为 Uncertain。 |
| b2ca746917ec74921c37 | FakeFlickr | Fake/Tampered | Fake/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | C | 图像整体由AI生成，PROBE工具返回高分（0.9998），支持Fake结论。局部编辑检测（TruFor）图级分数低（0.2959），主要候选响应虽明显但可靠性偏低，无证据支持局部编辑，故局部状态为Not tampered。 |
| 4cbee47a39f11ffe90c9 | FakeFlickr | Fake/Tampered | Fake/Uncertain | False | False | 0.0 | 0.0 | probe->trufor | C,J | 整图由AI生成，PROBE原始分数0.9998（高档）支持此结论；局部编辑尚未确认，trufor图级分数0.5421（中间区间）未提供足够证据支持局部Tampered，因此局部保持Uncertain。 |
| 2c17a92a54bfd5adbe2b | FakeFlickr | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | A | 整图真伪由 PROBE 判定为 Real（低档分数 0.000419），局部编辑由 TruFor 判定为 Not tampered（图级分数 0.3831，候选 c1 响应明显但可靠性中等，内容无异常）。整体可信度中等。 |
| b95aedcc959854fcccdc | FakeFlickr | Fake/Tampered | Fake/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | - | 图像整体为 AI 生成，支持 Fake；局部未发现编辑痕迹，支持 Not tampered。 |
| 70706d647efa67fa45d8 | FakeFlickr | Fake/Tampered | Fake/Tampered | True | False | 0.071 | 0.089 | probe->trufor | - | 图像整体被AI生成工具判定为高概率AI生成（分数0.975），支持整体Fake。局部编辑检测工具TruFor在小孩和蹦床区域（bbox [162,393,675,683]）检测到明显异常响应（mean_response=0.871），虽可靠性偏低，但响应覆盖关键内容区域，支持局部Tampered。 |
| c1fb228d0fc3038065ef | FakeFlickr | Fake/Tampered | Real/Uncertain | False | False | 0.0 | 0.0 | probe->trufor | A,J | 整图真伪检测（probe）显示低AI生成嫌疑，支持为真实拍摄；局部编辑检测（trufor）显示存在局部篡改嫌疑，但同区可靠性不足且无具体自然结构可解释异常响应，故局部状态为Uncertain。 |
| 932c46ed28c751e3cfcb | FakeFlickr | Fake/Tampered | Fake/Uncertain | False | False | 0.0 | 0.0 | probe->trufor | J | 图像整体呈现高度AI生成嫌疑，PROBE工具原始分数0.9999（高档）支持整体为Fake。局部编辑未检测到明确证据，TruFor图级分数0.1018（低档）减弱局部编辑嫌疑，三个候选区域响应中等、可靠性偏低，无具体原图结构可解释异常，因此局部状态为Uncertain。 |
| a72379f4e2e7f79ce0bb | COVERAGE | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | A | 图像整体为真实拍摄，无明显AI生成痕迹，且未发现局部编辑迹象。 |
| d079f9cff5713a4fd680 | COVERAGE | Fake/Tampered | Real/Uncertain | False | True | 0.974 | 0.64 | probe->trufor | C,F | 图像整体为真实拍摄，无明显AI生成痕迹。局部编辑检测显示候选区域 [219, 97, 770, 489] 存在高响应与高可靠性，但无具体原图结构可解释，因此局部结论为Uncertain。 |
| 9680e51c2db92eb43154 | COVERAGE | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | A | 图像整体为真实拍摄，无明显局部编辑痕迹。TruFor 的局部编辑检测分数较低，且其高响应区域与屏幕显示内容吻合，未见明显拼接或重影，因此判断未发生局部编辑。 |
| 7f1614ff5ac79928a721 | COVERAGE | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | C | 图像整体为真实拍摄，无AI生成迹象，且未发现局部编辑痕迹。 |
| 9160511fbf1d8b879e2e | OpenForensics | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | - | 图像整体通过整图真伪检测（PROBE 分数 0.0271，低档，支持 Real），局部编辑检测（TruFor）虽显示高响应区域，但对应原图内容为自然拍摄特征（面部、衣物），可解释为图像噪声或纹理，未发现局部编辑痕迹，因此判定为真实拍摄，未发现局部编辑。 |
| f71fdad79074fe38c525 | OpenForensics | Fake/Tampered | Uncertain/Uncertain | False | False | 0.0 | 0.0 | probe | B,E,J | 图像整体呈现自然拍摄特征，PROBE 低分支持真实，但局部编辑未测量，无法排除局部篡改，故整体判定为 Uncertain。 |
| 1002b0012ba52394e29a | DocTamper | Fake/Tampered | Uncertain/Uncertain | False | False | 0.0 | 0.0 | probe->trufor | A,J | 图像整体呈现低分辨率、模糊文字和像素化特征，可能为低质量扫描或压缩导致，亦可能为生成图像或局部编辑痕迹。PROBE工具返回原始分数0.251（较低档），减弱整图AI生成嫌疑，但不单独支持Real，也不排除局部编辑。TruFor工具返回图级异常分数0.1029（低档），减弱局部编辑嫌疑，其候选区域响应未达强档，可靠性偏低 |
| cf8089733cded955a642 | DocTamper | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | A | 图像整体为真实来源，PROBE 分数低，支持 Real。局部无明显编辑痕迹，TruFor 图级分数低且无高响应区域，支持 Not tampered。 |
| c82379f6d02bbe1e8471 | DocTamper | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | A | 图像整体为印刷文字，视觉上无明显拼接或编辑痕迹，PROBE 工具分数极低支持真实，TruFor 工具未发现强局部编辑信号，三个候选区域响应中等且可靠性中等，无具体原图结构可解释，故局部判断为 Not tampered。 |
| e1101959fb512615daaf | DocTamper | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor->pim | A | 图像整体为真实印刷品，AI生成嫌疑极低（PROBE分数0.0037，低档），局部编辑检测（TruFor、PIM）未发现足够证据支持编辑（图级分数0.1657，低档；候选响应均接近阈值，无强候选或可解释结构；PIM主候选与TruFor候选无实际掩码交集）。 |
| d721a0f013541a565768 | DocTamper | Fake/Tampered | Uncertain/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | - | 图像整体呈现真实收据特征，文字清晰、排版规整，无明显局部编辑痕迹。PROBE 工具分数为 0.4303（低于阈值 0.5），仅提供较弱的 Real 方向信号，不足以单独支持或否定整图 AI 生成。TruFor 返回的局部候选 c1（[756, 453, 832, 477]）和 c2（[732, 463, 752, 48 |
| 3ff4b93e53f580a90b45 | DocTamper | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | C | 图像整体为真实拍摄，无AI生成痕迹；局部编辑检测未发现强异常信号，所有响应区域均被原图内容解释为自然结构，故判定无局部编辑。 |
| 163d58d9ec501ba3ddf0 | DocTamper | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | - | 图像整体为常规收据，无明显AI生成或局部编辑痕迹，PROBE检测分数较低支持真实，TruFor局部检测未发现足够证据支持编辑，故局部状态为Not tampered。 |
| fa1c3daa14eb8bf03d22 | DocTamper | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | - | 图像整体为真实来源，PROBE 工具检测分数低，支持真实拍摄或扫描；局部编辑检测（TruFor）显示无明显编辑痕迹，候选响应接近阈值且可靠性高，支持局部未被编辑。 |
| 21c4c985d98c2851e44f | FFHQ-FM-Diffusion | Fake/Tampered | Real/Uncertain | False | False | 0.0 | 0.0 | probe->trufor | J | 图像整体真伪由 PROBE 工具支持为真实拍摄，其原始分数极低，大幅减弱 AI 生成嫌疑。局部编辑由 TruFor 工具检测，主要候选 c1（[944, 0, 1000, 989]）的区域响应明显且同区可靠性高，但无具体自然结构解释该异常，因此局部结论为 Uncertain。 |
| c5f20f1171d3afa380fa | FFHQ-FM-GAN | Fake/Tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | False | False | 0.0 | 0.0 | probe->trufor | H | 图像整体为真实拍摄，无局部编辑痕迹。整图真伪由 probe 判定为 Real，局部编辑检测（trufor）未发现足以支持编辑的明确证据，且高响应区域与原图内容无明显冲突或可解释的异常结构。 |
| 18fcfac2160b17ed493b | AIForge-Doc-v2 | Fake/Tampered | Real/Uncertain | False | False | 0.0 | 0.0 | probe->trufor | A,J | 图像整体为真实打印文档，PROBE 工具检测分数为 0.0496（低档），支持真实；TruFor 局部检测图级分数为 0.0662（低档），三个候选区域响应明显但可靠性很低，无具体原图结构可解释，故局部结论为 Uncertain。 |
| 46335ce8308880218dd4 | FFHQ-FM-GAN | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | C | 图像整体呈现自然、真实的毕业典礼场景，无明显局部编辑痕迹。TruFor 的高响应区域因可靠性不足，不足以支持局部编辑结论。整体真伪检测工具（probe）分数较低，支持图像为真实拍摄。 |
| d65c4d2827e6735fec67 | FFHQ-FM-Diffusion | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | - | 图像整体真伪由 PROBE 工具评估为 Real，其原始分数位于低档，显著减弱 AI 生成嫌疑。局部编辑由 TruFor 工具评估，其图级异常分数位于低档，三个候选区域响应均为中等，同区可靠性较高，但未达强候选标准，且无具体自然结构可解释异常，因此局部结论为 Not tampered。 |
| 1a4ee05b9cc22fbf8fff | FFHQ-FM-GAN | Fake/Tampered | Real/Uncertain | False | False | 0.0 | 0.0 | probe->trufor | C,J | 整图AI生成概率极低（0.0014），支持整体为真实拍摄；局部编辑检测未达强候选标准，无明确编辑迹象，故局部编辑状态为不确定。 |
| 779d011aa66b4a08b65e | AIForge-Doc-v2 | Fake/Tampered | Real/Uncertain | False | False | 0.0 | 0.0 | probe->trufor | C,J | 图像整体为真实拍摄，PROBE 分数较低（0.393）表明无明显 AI 生成嫌疑。TruFor 检测到局部高响应区域（c1），但该区域为收据文字部分，缺乏具体自然结构解释异常，因此局部编辑嫌疑仍存疑。整体判断为真实，但局部编辑可能性未排除。 |
| 9b01b82a9ae23a2dae71 | FFHQ-FM-Diffusion | Real/Not tampered | Fake/Tampered | False | False |  |  | probe->trufor | D | 图像整体为真实拍摄，但局部存在编辑嫌疑，主要集中在人物腰部及裙摆区域。 |
| 035e251a8a022218f77b | FFHQ-FM-Diffusion | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | C | 图像整体呈现自然摄影质感，整图AI生成倾向极低（probe 0.0007），局部编辑检测（trufor）未发现足以支持编辑的强候选或明确异常，原图内容与异常响应无明显冲突，因此判断为真实拍摄。 |
| 9d623479d6c5992b473a | FFHQ-FM-Diffusion | Fake/Tampered | Fake/Uncertain | False | False | 0.0 | 0.0 | probe->trufor | C,J | 图像整体AI生成倾向分数为0.9132（高分档），显著支持整体为Fake；局部编辑检测分数为0.1499（低分档），未见明显局部编辑痕迹，故局部结论为Uncertain。 |
| d63c8cc7cb09a772fc2c | AIForge-Doc-v2 | Fake/Tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | False | False | 0.0 | 0.0 | probe->trufor | C,H | 图像整体为真实打印收据，PROBE 工具检测其整图真伪分数为 0.0055（低），支持图像为真实；TruFor 工具检测局部编辑分数为 0.9146（高），但其高响应区域无具体自然结构可解释，且可靠性为中等，结合视觉无异常，可认为无局部编辑。因此，图像为真实，无局部编辑。 |
| 784c2b3d6420bf6a386a | FFHQ-FM-GAN | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | C | 图像整体呈现自然光照与真实纹理，PROBE 分数低（0.05526）显著减弱 AI 生成嫌疑，支持整体为 Real；局部编辑检测（TruFor）图级分数低（0.2885），三个候选区域响应与可靠性均为中等，无明确局部编辑痕迹，故局部结论为 Not tampered。 |
| d168df28f01ea874bfac | FFHQ-FM-GAN | Real/Not tampered | Fake/Tampered | False | False |  |  | probe->trufor | D | 图像整体为真实拍摄，但局部存在编辑嫌疑，主要集中在人物主体区域，TruFor 检测到明显异常响应，虽可靠性偏低，但与原图内容吻合，支持局部编辑。 |
| 93dbae41f4867c44aeab | AIForge-Doc-v2 | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor->pim | A | 图像整体为真实，局部编辑检测未发现足够证据支持编辑，因此判定为未被编辑。 |

### merged_valid136（局部错误/定位失败 52 条）

| sample_id | dataset | truth | formal | loc | loc_hit | bbox_iou | mask_iou | order | attribution | report_excerpt |
|---|---|---|---|---|---|---|---|---|---|---|
| genimage__Midjourney__303_midjourney_198__q95 | GenImage | Fake/Not tampered | Fake/Tampered | False | False |  |  | probe->trufor->pim | D,G | 整图AI生成嫌疑极高（PROBE原始分数0.9998，高分档），足以支持整体为Fake；局部编辑判断为Tampered，因整体Fake时局部必须为Tampered，且局部编辑证据虽弱但不足以否定整体Fake。 |
| genimage__SD15__836_sdv5_00039__q95 | GenImage | Fake/Not tampered | Fake/Tampered | False | False |  |  | probe->trufor | D,G | 图像整体为 AI 生成，且局部存在编辑痕迹，主要集中在镜框与镜腿连接处及镜腿末端。 |
| genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95 | GenImage | Real/Not tampered | Fake/Tampered | False | False |  |  | probe->trufor | D | 图像整体真伪检测显示为真实拍摄倾向，但局部编辑检测发现企鹅主体区域存在高响应且高可靠性的异常，无自然结构解释，支持局部编辑存在，因此整体判断为伪造，局部编辑状态为已编辑。 |
| mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95 | MNW | Fake/Not tampered | Fake/Tampered | False | False |  |  | probe->trufor | D,G | 图像整体呈现AI生成特征，probe工具返回高AI生成概率，支持整图为Fake。trufor工具检测到多个局部异常响应区域，虽未达强档，但覆盖人物关键部位，支持局部编辑存在。PIM未测量，但不能否定TruFor的独立证据。 |
| autosplice__51724__edited | AutoSplice | Fake/Tampered | Fake/Uncertain | False | False | 0.0 | 0.0 | probe->trufor | A,J | 图像整体高度疑似AI生成，但局部编辑检测未发现明确编辑痕迹，因此整体判断为Fake，局部编辑状态为Uncertain。 |
| eb_gen_045_letter_style_outdoor__original | EditBench | Fake/Not tampered | Fake/Tampered | False | False |  |  | probe->trufor | D,G | 图像整体为 AI 生成，右下角水印区域存在明显的后期添加痕迹，符合局部编辑特征。 |
| eb_gen_045_letter_style_outdoor__edited | EditBench | Fake/Tampered | Fake/Uncertain | False | False | 0.0 | 0.0 | probe->trufor | C,J | 整图 AI 生成嫌疑分数高达 0.927，支持整体为 AI 生成（Fake）。局部编辑检测分数为 0.191（低分档），未达到 Tampered 标准，且三个候选区域（c1、c2、c3）均未达到强候选标准，因此局部判断为 Uncertain。 |
| eb_gen_024_cat__edited | EditBench | Fake/Tampered | Fake/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | C | 图像整体呈现AI生成特征，PROBE检测分数0.8938（高档）支持整图为AI生成。局部TruFor检测未发现足够证据支持局部编辑（图级分数0.5006，候选响应高但可靠性中等，无具体结构可解释），故局部判为Not tampered。 |
| genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95 | GenImage | Real/Not tampered | Fake/Tampered | False | False |  |  | probe->trufor | D | 整图 probe 得分极低，支持整图真实，但局部 TruFor 在无人机主体区域检测到高响应异常，与视觉疑点吻合，支持局部编辑。总体判断为 Fake，局部判断为 Tampered。 |
| autosplice__41587__edited | AutoSplice | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | C,F | 图像整体真伪检测（probe）显示极低AI生成概率（0.0027），支持图像为真实拍摄。局部编辑检测（trufor）虽显示高异常信号，但该信号位于图像边缘区域，无明显编辑痕迹，且缺乏具体可解释的编辑结构，不足以支持局部编辑结论。因此，图像整体为真实，无局部编辑。 |
| autosplice__63067__edited | AutoSplice | Fake/Tampered | Fake/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | - | 图像整体呈现AI生成特征，PROBE检测分数高，支持整图为AI生成；局部编辑检测未发现足够证据支持编辑，因此整体判断为Fake，局部为Not tampered。 |
| autosplice__55762__edited | AutoSplice | Fake/Tampered | Fake/Tampered | True | False | 0.041 | 0.042 | probe->trufor | - | 图像整体呈现AI生成特征，PROBE工具检测得分为0.9998（高分档），显著支持整图AI生成嫌疑，故判定为Fake。局部编辑检测显示TruFor在[406,365,652,529]区域发现明显异常响应（mean_response=0.8539），同区可靠性为中等（0.5455），支持局部Tampered。 |
| eb_gen_081_ostrich__original | EditBench | Fake/Not tampered | Fake/Tampered | False | False |  |  | probe->trufor | D,G | 图像整体风格明显为AI生成，右下角水印区域存在局部编辑，支持图像为AI生成。 |
| eb_gen_081_ostrich__edited | EditBench | Fake/Tampered | Fake/Tampered | True | False | 0.0 | 0.0 | probe->trufor | - | 图像整体呈现AI生成特征，鸵鸟与犬类动物比例严重失调，风格化明显，右下角水印区域被TruFor检测为高异常响应和高可靠性，支持局部编辑或AI生成痕迹。整体为AI生成图像，局部存在编辑。 |
| eb_gen_110_gecko__edited | EditBench | Fake/Tampered | Uncertain/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | C | 图像整体视觉自然，无明显局部编辑痕迹。PROBE 高分（0.6929）增强 AI 生成嫌疑，但未提供局部编辑证据；TruFor 未发现足够支持局部编辑的高响应且高可靠性的候选区域。结论为 Uncertain，因证据不足以确定整图真伪或局部编辑状态。 |
| 36afe02396151c371421 | FakeFlickr | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | A | 图像整体由真实拍摄，无AI生成迹象，且未发现局部编辑痕迹。 |
| f05f4e014cc050aaaee8 | FakeFlickr | Fake/Tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | False | False | 0.0 | 0.0 | probe->trufor | C,H | 图像整体由 PROBE 判定为真实拍摄，但局部编辑检测（TruFor）未发现足够可靠证据支持编辑或排除编辑，且 PIM 未测量，因此局部状态为 Uncertain。 |
| b2ca746917ec74921c37 | FakeFlickr | Fake/Tampered | Fake/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | C | 图像整体由AI生成，PROBE工具返回高分（0.9998），支持Fake结论。局部编辑检测（TruFor）图级分数低（0.2959），主要候选响应虽明显但可靠性偏低，无证据支持局部编辑，故局部状态为Not tampered。 |
| 4cbee47a39f11ffe90c9 | FakeFlickr | Fake/Tampered | Fake/Uncertain | False | False | 0.0 | 0.0 | probe->trufor | C,J | 整图由AI生成，PROBE原始分数0.9998（高档）支持此结论；局部编辑尚未确认，trufor图级分数0.5421（中间区间）未提供足够证据支持局部Tampered，因此局部保持Uncertain。 |
| 2c17a92a54bfd5adbe2b | FakeFlickr | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | A | 整图真伪由 PROBE 判定为 Real（低档分数 0.000419），局部编辑由 TruFor 判定为 Not tampered（图级分数 0.3831，候选 c1 响应明显但可靠性中等，内容无异常）。整体可信度中等。 |
| b95aedcc959854fcccdc | FakeFlickr | Fake/Tampered | Fake/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | - | 图像整体为 AI 生成，支持 Fake；局部未发现编辑痕迹，支持 Not tampered。 |
| 70706d647efa67fa45d8 | FakeFlickr | Fake/Tampered | Fake/Tampered | True | False | 0.071 | 0.089 | probe->trufor | - | 图像整体被AI生成工具判定为高概率AI生成（分数0.975），支持整体Fake。局部编辑检测工具TruFor在小孩和蹦床区域（bbox [162,393,675,683]）检测到明显异常响应（mean_response=0.871），虽可靠性偏低，但响应覆盖关键内容区域，支持局部Tampered。 |
| c1fb228d0fc3038065ef | FakeFlickr | Fake/Tampered | Real/Uncertain | False | False | 0.0 | 0.0 | probe->trufor | A,J | 整图真伪检测（probe）显示低AI生成嫌疑，支持为真实拍摄；局部编辑检测（trufor）显示存在局部篡改嫌疑，但同区可靠性不足且无具体自然结构可解释异常响应，故局部状态为Uncertain。 |
| 932c46ed28c751e3cfcb | FakeFlickr | Fake/Tampered | Fake/Uncertain | False | False | 0.0 | 0.0 | probe->trufor | J | 图像整体呈现高度AI生成嫌疑，PROBE工具原始分数0.9999（高档）支持整体为Fake。局部编辑未检测到明确证据，TruFor图级分数0.1018（低档）减弱局部编辑嫌疑，三个候选区域响应中等、可靠性偏低，无具体原图结构可解释异常，因此局部状态为Uncertain。 |
| a72379f4e2e7f79ce0bb | COVERAGE | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | A | 图像整体为真实拍摄，无明显AI生成痕迹，且未发现局部编辑迹象。 |
| d079f9cff5713a4fd680 | COVERAGE | Fake/Tampered | Real/Uncertain | False | True | 0.974 | 0.64 | probe->trufor | C,F | 图像整体为真实拍摄，无明显AI生成痕迹。局部编辑检测显示候选区域 [219, 97, 770, 489] 存在高响应与高可靠性，但无具体原图结构可解释，因此局部结论为Uncertain。 |
| 9680e51c2db92eb43154 | COVERAGE | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | A | 图像整体为真实拍摄，无明显局部编辑痕迹。TruFor 的局部编辑检测分数较低，且其高响应区域与屏幕显示内容吻合，未见明显拼接或重影，因此判断未发生局部编辑。 |
| 7f1614ff5ac79928a721 | COVERAGE | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | C | 图像整体为真实拍摄，无AI生成迹象，且未发现局部编辑痕迹。 |
| 9160511fbf1d8b879e2e | OpenForensics | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | - | 图像整体通过整图真伪检测（PROBE 分数 0.0271，低档，支持 Real），局部编辑检测（TruFor）虽显示高响应区域，但对应原图内容为自然拍摄特征（面部、衣物），可解释为图像噪声或纹理，未发现局部编辑痕迹，因此判定为真实拍摄，未发现局部编辑。 |
| f71fdad79074fe38c525 | OpenForensics | Fake/Tampered | Uncertain/Uncertain | False | False | 0.0 | 0.0 | probe | B,E,J | 图像整体呈现自然拍摄特征，PROBE 低分支持真实，但局部编辑未测量，无法排除局部篡改，故整体判定为 Uncertain。 |
| 1002b0012ba52394e29a | DocTamper | Fake/Tampered | Uncertain/Uncertain | False | False | 0.0 | 0.0 | probe->trufor | A,J | 图像整体呈现低分辨率、模糊文字和像素化特征，可能为低质量扫描或压缩导致，亦可能为生成图像或局部编辑痕迹。PROBE工具返回原始分数0.251（较低档），减弱整图AI生成嫌疑，但不单独支持Real，也不排除局部编辑。TruFor工具返回图级异常分数0.1029（低档），减弱局部编辑嫌疑，其候选区域响应未达强档，可靠性偏低 |
| cf8089733cded955a642 | DocTamper | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | A | 图像整体为真实来源，PROBE 分数低，支持 Real。局部无明显编辑痕迹，TruFor 图级分数低且无高响应区域，支持 Not tampered。 |
| c82379f6d02bbe1e8471 | DocTamper | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | A | 图像整体为印刷文字，视觉上无明显拼接或编辑痕迹，PROBE 工具分数极低支持真实，TruFor 工具未发现强局部编辑信号，三个候选区域响应中等且可靠性中等，无具体原图结构可解释，故局部判断为 Not tampered。 |
| e1101959fb512615daaf | DocTamper | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor->pim | A | 图像整体为真实印刷品，AI生成嫌疑极低（PROBE分数0.0037，低档），局部编辑检测（TruFor、PIM）未发现足够证据支持编辑（图级分数0.1657，低档；候选响应均接近阈值，无强候选或可解释结构；PIM主候选与TruFor候选无实际掩码交集）。 |
| d721a0f013541a565768 | DocTamper | Fake/Tampered | Uncertain/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | - | 图像整体呈现真实收据特征，文字清晰、排版规整，无明显局部编辑痕迹。PROBE 工具分数为 0.4303（低于阈值 0.5），仅提供较弱的 Real 方向信号，不足以单独支持或否定整图 AI 生成。TruFor 返回的局部候选 c1（[756, 453, 832, 477]）和 c2（[732, 463, 752, 48 |
| 3ff4b93e53f580a90b45 | DocTamper | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | C | 图像整体为真实拍摄，无AI生成痕迹；局部编辑检测未发现强异常信号，所有响应区域均被原图内容解释为自然结构，故判定无局部编辑。 |
| 163d58d9ec501ba3ddf0 | DocTamper | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | - | 图像整体为常规收据，无明显AI生成或局部编辑痕迹，PROBE检测分数较低支持真实，TruFor局部检测未发现足够证据支持编辑，故局部状态为Not tampered。 |
| fa1c3daa14eb8bf03d22 | DocTamper | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | - | 图像整体为真实来源，PROBE 工具检测分数低，支持真实拍摄或扫描；局部编辑检测（TruFor）显示无明显编辑痕迹，候选响应接近阈值且可靠性高，支持局部未被编辑。 |
| 21c4c985d98c2851e44f | FFHQ-FM-Diffusion | Fake/Tampered | Real/Uncertain | False | False | 0.0 | 0.0 | probe->trufor | J | 图像整体真伪由 PROBE 工具支持为真实拍摄，其原始分数极低，大幅减弱 AI 生成嫌疑。局部编辑由 TruFor 工具检测，主要候选 c1（[944, 0, 1000, 989]）的区域响应明显且同区可靠性高，但无具体自然结构解释该异常，因此局部结论为 Uncertain。 |
| c5f20f1171d3afa380fa | FFHQ-FM-GAN | Fake/Tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | False | False | 0.0 | 0.0 | probe->trufor | H | 图像整体为真实拍摄，无局部编辑痕迹。整图真伪由 probe 判定为 Real，局部编辑检测（trufor）未发现足以支持编辑的明确证据，且高响应区域与原图内容无明显冲突或可解释的异常结构。 |
| 18fcfac2160b17ed493b | AIForge-Doc-v2 | Fake/Tampered | Real/Uncertain | False | False | 0.0 | 0.0 | probe->trufor | A,J | 图像整体为真实打印文档，PROBE 工具检测分数为 0.0496（低档），支持真实；TruFor 局部检测图级分数为 0.0662（低档），三个候选区域响应明显但可靠性很低，无具体原图结构可解释，故局部结论为 Uncertain。 |
| 46335ce8308880218dd4 | FFHQ-FM-GAN | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | C | 图像整体呈现自然、真实的毕业典礼场景，无明显局部编辑痕迹。TruFor 的高响应区域因可靠性不足，不足以支持局部编辑结论。整体真伪检测工具（probe）分数较低，支持图像为真实拍摄。 |
| d65c4d2827e6735fec67 | FFHQ-FM-Diffusion | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | - | 图像整体真伪由 PROBE 工具评估为 Real，其原始分数位于低档，显著减弱 AI 生成嫌疑。局部编辑由 TruFor 工具评估，其图级异常分数位于低档，三个候选区域响应均为中等，同区可靠性较高，但未达强候选标准，且无具体自然结构可解释异常，因此局部结论为 Not tampered。 |
| 1a4ee05b9cc22fbf8fff | FFHQ-FM-GAN | Fake/Tampered | Real/Uncertain | False | False | 0.0 | 0.0 | probe->trufor | C,J | 整图AI生成概率极低（0.0014），支持整体为真实拍摄；局部编辑检测未达强候选标准，无明确编辑迹象，故局部编辑状态为不确定。 |
| 779d011aa66b4a08b65e | AIForge-Doc-v2 | Fake/Tampered | Real/Uncertain | False | False | 0.0 | 0.0 | probe->trufor | C,J | 图像整体为真实拍摄，PROBE 分数较低（0.393）表明无明显 AI 生成嫌疑。TruFor 检测到局部高响应区域（c1），但该区域为收据文字部分，缺乏具体自然结构解释异常，因此局部编辑嫌疑仍存疑。整体判断为真实，但局部编辑可能性未排除。 |
| 9b01b82a9ae23a2dae71 | FFHQ-FM-Diffusion | Real/Not tampered | Fake/Tampered | False | False |  |  | probe->trufor | D | 图像整体为真实拍摄，但局部存在编辑嫌疑，主要集中在人物腰部及裙摆区域。 |
| 035e251a8a022218f77b | FFHQ-FM-Diffusion | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | C | 图像整体呈现自然摄影质感，整图AI生成倾向极低（probe 0.0007），局部编辑检测（trufor）未发现足以支持编辑的强候选或明确异常，原图内容与异常响应无明显冲突，因此判断为真实拍摄。 |
| 9d623479d6c5992b473a | FFHQ-FM-Diffusion | Fake/Tampered | Fake/Uncertain | False | False | 0.0 | 0.0 | probe->trufor | C,J | 图像整体AI生成倾向分数为0.9132（高分档），显著支持整体为Fake；局部编辑检测分数为0.1499（低分档），未见明显局部编辑痕迹，故局部结论为Uncertain。 |
| d63c8cc7cb09a772fc2c | AIForge-Doc-v2 | Fake/Tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | False | False | 0.0 | 0.0 | probe->trufor | C,H | 图像整体为真实打印收据，PROBE 工具检测其整图真伪分数为 0.0055（低），支持图像为真实；TruFor 工具检测局部编辑分数为 0.9146（高），但其高响应区域无具体自然结构可解释，且可靠性为中等，结合视觉无异常，可认为无局部编辑。因此，图像为真实，无局部编辑。 |
| 784c2b3d6420bf6a386a | FFHQ-FM-GAN | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor | C | 图像整体呈现自然光照与真实纹理，PROBE 分数低（0.05526）显著减弱 AI 生成嫌疑，支持整体为 Real；局部编辑检测（TruFor）图级分数低（0.2885），三个候选区域响应与可靠性均为中等，无明确局部编辑痕迹，故局部结论为 Not tampered。 |
| d168df28f01ea874bfac | FFHQ-FM-GAN | Real/Not tampered | Fake/Tampered | False | False |  |  | probe->trufor | D | 图像整体为真实拍摄，但局部存在编辑嫌疑，主要集中在人物主体区域，TruFor 检测到明显异常响应，虽可靠性偏低，但与原图内容吻合，支持局部编辑。 |
| 93dbae41f4867c44aeab | AIForge-Doc-v2 | Fake/Tampered | Real/Not tampered | False | False | 0.0 | 0.0 | probe->trufor->pim | A | 图像整体为真实，局部编辑检测未发现足够证据支持编辑，因此判定为未被编辑。 |

## 五、B0→B1 / A0→A1 变化样本归因（新增错误、修复、弃权、定位变化）

### fast_A0_A1

| sample_id | set | dataset | truth | old | new | category_old | category_new | change_flag |
|---|---|---|---|---|---|---|---|---|
| autosplice__44747__authentic | orig_remaining44 | AutoSplice | Real/Not tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | Fake/SYSTEM_FAILURE | H | - | overall |
| columbia__canong3_kodakdcs330_sub_13__authentic | orig_remaining44 | Columbia | Real/Not tampered | Real/SYSTEM_FAILURE | SYSTEM_FAILURE/SYSTEM_FAILURE | - | H | overall |
| columbia__canong3_kodakdcs330_sub_13__edited | orig_remaining44 | Columbia | Fake/Tampered | Uncertain/SYSTEM_FAILURE | Fake/SYSTEM_FAILURE | B,E | B | overall |
| genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95 | orig_remaining44 | GenImage | Real/Not tampered | Fake/SYSTEM_FAILURE | Real/SYSTEM_FAILURE | - | - | overall |
| columbia__canong3_kodakdcs330_sub_04__edited | orig_remaining44 | Columbia | Fake/Tampered | Fake/SYSTEM_FAILURE | SYSTEM_FAILURE/SYSTEM_FAILURE | B | B,H | overall |
| eb_gen_016_letter_style_real__original | orig_remaining44 | EditBench | Fake/Not tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | Real/SYSTEM_FAILURE | H | - | overall |
| 1dcc59f630a123e8cc3a | cross_remaining68 | FakeFlickr | Fake/Not tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | Real/SYSTEM_FAILURE | H | - | overall |
| c1fb228d0fc3038065ef | cross_remaining68 | FakeFlickr | Fake/Tampered | Real/SYSTEM_FAILURE | Fake/SYSTEM_FAILURE | A | A | overall |
| dafe4755258675806829 | cross_remaining68 | COVERAGE | Real/Not tampered | Fake/SYSTEM_FAILURE | Real/SYSTEM_FAILURE | - | - | overall |
| 9160511fbf1d8b879e2e | cross12 | OpenForensics | Fake/Tampered | Real/SYSTEM_FAILURE | Fake/SYSTEM_FAILURE | - | - | overall |
| c3af008e4d83967d724b | cross_remaining68 | OpenForensics | Fake/Tampered | Fake/SYSTEM_FAILURE | Real/SYSTEM_FAILURE | B | B | overall |
| 3ec3e624d6466fdbb052 | cross12 | OpenForensics | Fake/Tampered | Fake/SYSTEM_FAILURE | SYSTEM_FAILURE/SYSTEM_FAILURE | B | B,H | overall |
| 18fcfac2160b17ed493b | cross_remaining68 | AIForge-Doc-v2 | Fake/Tampered | Real/SYSTEM_FAILURE | SYSTEM_FAILURE/SYSTEM_FAILURE | A | A,H | overall |
| a91357475026afe0e455 | cross_remaining68 | AIForge-Doc-v2 | Real/Not tampered | Real/SYSTEM_FAILURE | SYSTEM_FAILURE/SYSTEM_FAILURE | - | H | overall |
| d63c8cc7cb09a772fc2c | cross_remaining68 | AIForge-Doc-v2 | Fake/Tampered | Fake/SYSTEM_FAILURE | SYSTEM_FAILURE/SYSTEM_FAILURE | B | B,H | overall |
| 3c8f31eb3b9336ae10e0 | cross12 | AIForge-Doc-v2 | Fake/Tampered | Real/SYSTEM_FAILURE | Fake/SYSTEM_FAILURE | B | B | overall |

### deep_B0_B1

| sample_id | set | dataset | truth | old | new | category_old | category_new | change_flag |
|---|---|---|---|---|---|---|---|---|
| genimage__Midjourney__303_midjourney_198__q95 | orig16 | GenImage | Fake/Not tampered | Fake/Not tampered | Fake/Tampered | - | D,G | +local |
| genimage__Real__de2be2cc-f0fc-4b3a-af37-c2b0b720f40a__q95 | orig_remaining44 | GenImage | Real/Not tampered | Real/Uncertain | Real/Not tampered | - | - | +local |
| genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95 | orig_remaining44 | GenImage | Real/Not tampered | Real/Uncertain | Fake/Tampered | - | D | overall+local |
| genimage__Real__e283dbf2-952e-40df-8085-b221c611cd8c__q95 | orig_remaining44 | GenImage | Real/Not tampered | Real/Not tampered | Real/Uncertain | - | - | +local |
| mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_dfe536e7043f4a7f8e87808cc__q95 | orig_remaining44 | MNW | Fake/Not tampered | Fake/Not tampered | Fake/Tampered | - | D,G | +local |
| mnw__Fake__Google_Imagen4__Google_Imagen4_0a6880f892974a88a6a2d10e7__q95 | orig_remaining44 | MNW | Fake/Not tampered | Fake/Not tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | - | I | overall+local |
| mnw__Real__DIV2K_valid_HR__0879__q95 | orig_remaining44 | MNW | Real/Not tampered | Real/Not tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | - | H | overall+local |
| mnw__Real__DIV2K_valid_HR__0857__q95 | orig_remaining44 | MNW | Real/Not tampered | Uncertain/Uncertain | Uncertain/Not tampered | - | - | +local |
| autosplice__44747__authentic | orig_remaining44 | AutoSplice | Real/Not tampered | Real/Uncertain | Uncertain/Not tampered | - | - | overall+local |
| autosplice__51724__authentic | orig16 | AutoSplice | Real/Not tampered | Fake/Tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | D | H | overall+local |
| autosplice__51724__edited | orig16 | AutoSplice | Fake/Tampered | Fake/Not tampered | Fake/Uncertain | A | A,J | +local |
| columbia__canong3_kodakdcs330_sub_18__authentic | orig_remaining44 | Columbia | Real/Not tampered | Real/Not tampered | Real/Uncertain | - | - | +local |
| columbia__canong3_kodakdcs330_sub_13__authentic | orig_remaining44 | Columbia | Real/Not tampered | Real/Not tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | - | H | overall+local |
| eb_gen_045_letter_style_outdoor__original | orig_remaining44 | EditBench | Fake/Not tampered | Fake/Not tampered | Fake/Tampered | - | D,G | +local |
| eb_gen_045_letter_style_outdoor__edited | orig_remaining44 | EditBench | Fake/Tampered | Fake/Not tampered | Fake/Uncertain | C | C,J | +local |
| eb_gen_026_bird__original | orig16 | EditBench | Fake/Not tampered | Fake/Uncertain | Fake/Not tampered | - | - | +local |
| eb_gen_024_cat__edited | orig16 | EditBench | Fake/Tampered | Fake/Tampered | Fake/Not tampered | - | C | +local |
| genimage__SD14__977_sdv4_00143__q95 | orig_remaining44 | GenImage | Fake/Not tampered | Fake/Uncertain | Fake/Not tampered | - | - | +local |
| genimage__Glide__GLIDE_1000_200_06_600_glide_00035__q95 | orig_remaining44 | GenImage | Fake/Not tampered | Fake/Tampered | Uncertain/Not tampered | D,G | - | overall+local |
| genimage__Real__9e373e39-cf9e-465b-bdca-fa1040c3e7f4__q95 | orig_remaining44 | GenImage | Real/Not tampered | Uncertain/Uncertain | Real/Not tampered | - | - | overall+local |
| genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95 | orig16 | GenImage | Real/Not tampered | Real/Not tampered | Fake/Tampered | - | D | overall+local |
| genimage__Real__62b0de4a-7748-4331-9cb7-2a322ee5b77c__q95 | orig_remaining44 | GenImage | Real/Not tampered | Real/Uncertain | Real/Not tampered | - | - | +local |
| mnw__Fake__ByteDance_Seedream_v4__ByteDance_Seedream_v4_6f2a9bff839d43498012051b4__q95 | orig_remaining44 | MNW | Fake/Not tampered | Fake/Uncertain | Fake/Not tampered | - | - | +local |
| mnw__Fake__Midjourney_v7__Midjourney_v7_159bb8f8a7bb4743bf6ef5daf__q95 | orig_remaining44 | MNW | Fake/Not tampered | Fake/Uncertain | Fake/Not tampered | - | - | +local |
| mnw__Real__DIV2K_valid_HR__0824__q95 | orig16 | MNW | Real/Not tampered | Fake/Tampered | Real/Not tampered | D | - | overall+local |
| autosplice__41587__authentic | orig_remaining44 | AutoSplice | Real/Not tampered | Real/Not tampered | Real/Uncertain | - | - | +local |
| autosplice__41587__edited | orig_remaining44 | AutoSplice | Fake/Tampered | Fake/Tampered | Real/Not tampered | - | C,F | overall+local |
| columbia__canong3_canonxt_sub_15__edited | orig_remaining44 | Columbia | Fake/Tampered | Uncertain/Uncertain | Fake/Tampered | C,J | - | overall+local |
| a0ed14a375e5ab35ca6a | cross_remaining68 | FakeFlickr | Real/Not tampered | Uncertain/Uncertain | Real/Not tampered | - | - | overall+local |
| 1dcc59f630a123e8cc3a | cross_remaining68 | FakeFlickr | Fake/Not tampered | Real/Not tampered | Uncertain/Uncertain | - | - | overall+local |
| b7c353b12da9700419bd | cross_remaining68 | FakeFlickr | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | - | - | +local |
| 1c062e3c8090602396e5 | cross_remaining68 | FakeFlickr | Fake/Not tampered | Fake/Not tampered | Fake/Uncertain | - | - | +local |
| 36afe02396151c371421 | cross_remaining68 | FakeFlickr | Fake/Tampered | Real/Uncertain | Real/Not tampered | A,J | A | +local |
| f05f4e014cc050aaaee8 | cross_remaining68 | FakeFlickr | Fake/Tampered | Real/Not tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | C | C,H | overall+local |
| b95aedcc959854fcccdc | cross_remaining68 | FakeFlickr | Fake/Tampered | Fake/Uncertain | Fake/Not tampered | J | - | +local |
| 81500121f77e9da1c737 | cross_remaining68 | FakeFlickr | Fake/Tampered | Fake/Not tampered | Fake/Tampered | C | - | +local |
| 70706d647efa67fa45d8 | cross_remaining68 | FakeFlickr | Fake/Tampered | Fake/Uncertain | Fake/Tampered | C,J | - | +local |
| c1fb228d0fc3038065ef | cross_remaining68 | FakeFlickr | Fake/Tampered | Real/Not tampered | Real/Uncertain | A | A,J | +local |
| 932c46ed28c751e3cfcb | cross_remaining68 | FakeFlickr | Fake/Tampered | Fake/Not tampered | Fake/Uncertain | - | J | +local |
| d079f9cff5713a4fd680 | cross12 | COVERAGE | Fake/Tampered | Real/Not tampered | Real/Uncertain | C,F | C,F | +local |
| 11875088637fdf1f488b | cross12 | COVERAGE | Fake/Tampered | Fake/Not tampered | Fake/Tampered | C,F | - | +local |
| 1ea2a3f3647dd9dffbfe | cross_remaining68 | COVERAGE | Real/Not tampered | Real/Not tampered | Uncertain/Uncertain | - | - | overall+local |
| 1feeab705e89f06968c9 | cross12 | COVERAGE | Real/Not tampered | Real/Not tampered | Real/Uncertain | - | - | +local |
| dafe4755258675806829 | cross_remaining68 | COVERAGE | Real/Not tampered | Real/Not tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | - | H | overall+local |
| 81a965c731e831c4655e | cross12 | OpenForensics | Fake/Tampered | Real/Not tampered | Fake/Tampered | C,F | - | overall+local |
| f71fdad79074fe38c525 | cross_remaining68 | OpenForensics | Fake/Tampered | Fake/Tampered | Uncertain/Uncertain | - | B,E,J | overall+local |
| 3ec3e624d6466fdbb052 | cross12 | OpenForensics | Fake/Tampered | Real/Uncertain | Fake/Tampered | C,F | - | overall+local |
| 1002b0012ba52394e29a | cross_remaining68 | DocTamper | Fake/Tampered | Real/Not tampered | Uncertain/Uncertain | A | A,J | overall+local |
| d721a0f013541a565768 | cross_remaining68 | DocTamper | Fake/Tampered | Fake/Tampered | Uncertain/Not tampered | - | - | overall+local |
| 21c4c985d98c2851e44f | cross_remaining68 | FFHQ-FM-Diffusion | Fake/Tampered | Real/Not tampered | Real/Uncertain | - | J | +local |
| c5f20f1171d3afa380fa | cross_remaining68 | FFHQ-FM-GAN | Fake/Tampered | Real/Not tampered | SYSTEM_FAILURE/SYSTEM_FAILURE | - | H | overall+local |
| 18fcfac2160b17ed493b | cross_remaining68 | AIForge-Doc-v2 | Fake/Tampered | Real/Not tampered | Real/Uncertain | A | A,J | +local |
| 8fa83521e324c35ba147 | cross_remaining68 | AIForge-Doc-v2 | Real/Not tampered | Real/Uncertain | Real/Not tampered | - | - | +local |
| 46335ce8308880218dd4 | cross_remaining68 | FFHQ-FM-GAN | Fake/Tampered | Fake/Tampered | Real/Not tampered | - | C | overall+local |
| 1a4ee05b9cc22fbf8fff | cross_remaining68 | FFHQ-FM-GAN | Fake/Tampered | Real/Not tampered | Real/Uncertain | C | C,J | +local |
| 779d011aa66b4a08b65e | cross_remaining68 | AIForge-Doc-v2 | Fake/Tampered | Fake/Tampered | Real/Uncertain | - | C,J | overall+local |
| 9b01b82a9ae23a2dae71 | cross12 | FFHQ-FM-Diffusion | Real/Not tampered | Real/Not tampered | Fake/Tampered | - | D | overall+local |
| 035e251a8a022218f77b | cross_remaining68 | FFHQ-FM-Diffusion | Fake/Tampered | Real/Uncertain | Real/Not tampered | C,J | C | +local |
| 9d623479d6c5992b473a | cross_remaining68 | FFHQ-FM-Diffusion | Fake/Tampered | Fake/Not tampered | Fake/Uncertain | C | C,J | +local |
| d63c8cc7cb09a772fc2c | cross_remaining68 | AIForge-Doc-v2 | Fake/Tampered | Real/Uncertain | SYSTEM_FAILURE/SYSTEM_FAILURE | C,J | C,H | overall+local |
| ba1554363982663d0959 | cross12 | AIForge-Doc-v2 | Real/Not tampered | Real/Not tampered | Real/Uncertain | - | - | +local |
| 3c8f31eb3b9336ae10e0 | cross12 | AIForge-Doc-v2 | Fake/Tampered | Real/Not tampered | Fake/Tampered | C,F | - | overall+local |
| d168df28f01ea874bfac | cross_remaining68 | FFHQ-FM-GAN | Real/Not tampered | Real/Not tampered | Fake/Tampered | - | D | overall+local |

