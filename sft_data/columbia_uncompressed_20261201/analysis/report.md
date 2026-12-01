# Columbia Uncompressed 自动预筛开发小试

15 张拼接图 + 10 张真图；当前 Base Qwen、fast、FIRST LOOK 关闭、probe+trufor；模型只看单张 q95 图，官方 mask 只离线评分。

## 汇总

- 拼接图局部首调：**6/15**（40.0%）
- 拼接图首轮 bbox 命中 camera2 mask：**0/15**（首轮 bbox 出现 0/15；官方 mask 尺寸对齐 True/15）
- 拼接图一次调用判对 Fake：**6/15**
- 拼接图检出 Fake：**8/15**（53.3%）；Uncertain 0、Real 7
- 首轮分类：局部具体疑点 6、具体疑点但仍先全局 2、弱线索但仍先全局 3、未指出具体疑点 4
- 真图 Fake 误报：**0/10**；Uncertain 0；Real 10/10
- 调用总数：拼接 17、真图 10；总耗时 504.8 s
- Fake 证据来源：{'trufor_only': 6, 'both': 2}

## 逐图

| sample | kind | verdict | first tool | disposition | bbox hit | calls | time | evidence | 首轮疑点 |
|---|---|---|---|---|---|---:|---:|---|---|
| `columbia__canong3_canonxt_sub_02__spliced` | spliced | Fake | trufor | local_specific | False | 1 | 31.91 | trufor | 设备与背景墙的交界处存在不自然的边缘过渡和变形，疑似局部内容被替换或拼接。 |
| `columbia__canong3_canonxt_sub_04__spliced` | spliced | Fake | probe | global_specific | False | 2 | 65.67 | probe→trufor | 前景中的蓝色花朵与背景环境在光照、阴影和纹理上不一致，边缘过渡生硬，疑似后期添加。 |
| `columbia__canong3_canonxt_sub_07__spliced` | spliced | Fake | probe | global_specific | False | 2 | 47.74 | probe→trufor | 花瓶与桌面的交界处存在不自然的过渡和模糊，花瓶底部与桌面的接触区域有不规则的阴影和反射，图像边缘有明显的拼接痕迹，整体画面存在明显的合成感。 |
| `columbia__canong3_canonxt_sub_09__spliced` | spliced | Real | probe | global_weak | False | 1 | 16.19 | probe | 图像中没有明显的局部编辑痕迹，如添加、删除或替换内容。孔洞边缘的不规则性可能为拍摄时的遮挡或后期处理所致，但未发现明显的图像拼接或异常纹理。 |
| `columbia__canong3_canonxt_sub_12__spliced` | spliced | Real | probe | no_clue | False | 1 | 12.71 | probe | 无明显异常，图像内容连贯，无明显AI生成或局部篡改迹象。 |
| `columbia__canong3_canonxt_sub_16__spliced` | spliced | Fake | trufor | local_specific | False | 1 | 22.91 | trufor | 右侧物体区域与背景的过渡不自然，边缘模糊，存在明显的拼接痕迹，不符合真实拍摄中物体与背景的自然融合。 |
| `columbia__canong3_kodakdcs330_sub_01__spliced` | spliced | Real | probe | no_clue | False | 1 | 14.13 | probe | 无明显局部编辑或替换痕迹，孔洞边缘的毛边和阴影自然，未见AI生成常见的边缘错位或纹理异常。 |
| `columbia__canong3_kodakdcs330_sub_21__spliced` | spliced | Fake | trufor | local_specific | False | 1 | 23.07 | trufor | 书本堆叠的阴影和透视与背景环境不完全一致，书本边缘与背景的融合处存在不自然的边界，可能暗示局部编辑或合成。 |
| `columbia__canong3_kodakdcs330_sub_23__spliced` | spliced | Fake | trufor | local_specific | False | 1 | 23.5 | trufor | 书籍与门的交界处存在明显的拼接痕迹，边缘不连续，阴影不自然，疑似局部内容被替换或拼接。 |
| `columbia__canong3_nikond70_sub_03__spliced` | spliced | Real | probe | global_weak | False | 1 | 13.23 | probe | 图像边缘存在裁剪痕迹，右侧门框与背景过渡处有轻微不连续，可能暗示局部内容被裁剪或合成。 |
| `columbia__canong3_nikond70_sub_15__spliced` | spliced | Real | probe | no_clue | False | 1 | 14.71 | probe | 无明显异常，图像内容与常见桌面场景一致，未发现添加、删除或替换的局部内容。 |
| `columbia__canonxt_kodakdcs330_sub_04__spliced` | spliced | Real | probe | global_weak | False | 1 | 14.33 | probe | 无明显异常，但橡皮鸭与胶带座的边缘与背景交界处略显不自然，可能为后期合成。 |
| `columbia__canonxt_kodakdcs330_sub_14__spliced` | spliced | Fake | trufor | local_specific | False | 1 | 25.66 | trufor | 绿植与背景书架的透视关系不协调，绿植边缘出现不自然的硬切边，与背景的模糊程度不匹配，且绿植的阴影与背景光源方向不一致，疑似后期合成或局部替换。 |
| `columbia__nikond70_canonxt_sub_04__spliced` | spliced | Real | probe | no_clue | False | 1 | 16.07 | probe | 无明显异常，图像内容连贯，无重复纹理、不自然边缘或不一致的光影。 |
| `columbia__nikond70_kodakdcs330_sub_06__spliced` | spliced | Fake | trufor | local_specific | False | 1 | 25.24 | trufor | 前景中的橡皮鸭和胶带座与背景的物理环境不匹配，其边缘和光照不符合真实拍摄的自然过渡，疑似后期添加。 |
| `columbia__canong3_02_sub_02__authentic` | authentic | Real | probe | other | None | 1 | 12.12 | probe | 无明显异常，图像细节自然，无压缩块、噪点或边缘伪影。 |
| `columbia__canong3_05_sub_01__authentic` | authentic | Real | probe | other | None | 1 | 14.34 | probe | 无明显异常，未发现局部内容被添加、删除或替换的迹象。 |
| `columbia__canong3_08_sub_05__authentic` | authentic | Real | probe | other | None | 1 | 14.63 | probe | 无明显异常，图像内容自然，无重复纹理、不自然边界或压缩伪影。 |
| `columbia__canonxt_02_sub_01__authentic` | authentic | Real | probe | other | None | 1 | 13.62 | probe | 无明显异常，图像内容连贯，无重复纹理、文字错位或不自然的反射。 |
| `columbia__canonxt_02_sub_06__authentic` | authentic | Real | probe | other | None | 1 | 14.06 | probe | 无明显异常，图像整体呈现自然拍摄特征，未见明显AI生成或局部编辑痕迹。 |
| `columbia__canonxt_05_sub_02__authentic` | authentic | Real | probe | other | None | 1 | 15.6 | probe | 无明显异常，书籍排列自然，无重复纹理或不一致的边缘。 |
| `columbia__nikond70_05_sub_02__authentic` | authentic | Real | probe | other | None | 1 | 12.0 | probe | 无明显异常，图像结构合理，符合真实拍摄场景。 |
| `columbia__nikond70_08_sub_01__authentic` | authentic | Real | probe | other | None | 1 | 15.38 | probe | 无明显局部编辑痕迹或异常区域，但整体模糊和低分辨率可能暗示图像质量不佳或为AI生成的低质量图像。 |
| `columbia__kodakdcs330_02_sub_01__authentic` | authentic | Real | probe | other | None | 1 | 12.88 | probe | 无明显异常，图像细节自然，未发现局部编辑或添加痕迹。 |
| `columbia__nikond70_11_sub_04__authentic` | authentic | Real | probe | other | None | 1 | 13.1 | probe | 无明显异常，未发现局部内容被添加、删除或替换的迹象。 |
