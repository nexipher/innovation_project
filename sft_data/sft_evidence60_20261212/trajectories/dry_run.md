# §14.126 dry-run：Qwen3-VL 序列与监督掩码

只加载 processor，未加载模型、未使用 GPU、未训练。

## 汇总

- 样本：60
- 输入 token：min 7311 / P50 9318 / P90 12627 / max 19465；均值 10290.5
- 图片：min 3 / max 7 / 均值 5.12
- 监督 token：min 673 / max 1374 / 均值 947.6 / 合计 56859
- 超过 max_length=20000：0
- 必需工具调用全部被监督：60/60
- 最终 verdict 被监督：60/60
- local_manipulation 字段被监督：60/60

## 决策轮监督分布

| 轮类型 | 样本轮数 | 监督 token | token 占比 |
|---|---:|---:|---:|
| call_pim | 40 | 6270 | 11.0% |
| call_probe | 32 | 4129 | 7.3% |
| call_trufor | 45 | 6023 | 10.6% |
| final_verdict | 60 | 40437 | 71.1% |

## 逐样本

| sample | tokens | images | supervised | fraction | calls | final |
|---|---:|---:|---:|---:|---|---|
| `genimage__Midjourney__506_midjourney_198__q95` | 19465 | 7 | 1136 | 5.8% | probe:1/trufor:1/pim:1 | 1 |
| `genimage__Real__c85cc211-4239-4e38-8194-2ff854c8a46a__q95` | 14696 | 7 | 1210 | 8.2% | probe:1/trufor:1/pim:1 | 1 |
| `autosplice__47225__0__q95` | 14121 | 7 | 1374 | 9.7% | probe:1/trufor:1/pim:1 | 1 |
| `autosplice__39969__1__q95` | 14007 | 7 | 1289 | 9.2% | probe:1/trufor:1/pim:1 | 1 |
| `genimage__Midjourney__179_midjourney_88__q95` | 12807 | 4 | 763 | 6.0% | probe:1/trufor:0/pim:1 | 1 |
| `autosplice__56370__2__q95` | 12722 | 6 | 1166 | 9.2% | probe:0/trufor:1/pim:1 | 1 |
| `autosplice__62579__authentic__q95` | 12627 | 7 | 1223 | 9.7% | probe:1/trufor:1/pim:1 | 1 |
| `autosplice__60598__0__q95` | 12615 | 6 | 1168 | 9.3% | probe:0/trufor:1/pim:1 | 1 |
| `autosplice__56417__0__q95` | 12608 | 6 | 1099 | 8.7% | probe:0/trufor:1/pim:1 | 1 |
| `autosplice__44401__0__q95` | 12520 | 6 | 1116 | 8.9% | probe:0/trufor:1/pim:1 | 1 |
| `genimage__Midjourney__44_midjourney_169__q95` | 12517 | 5 | 790 | 6.3% | probe:1/trufor:1/pim:0 | 1 |
| `autosplice__46645__authentic__q95` | 12325 | 6 | 1015 | 8.2% | probe:0/trufor:1/pim:1 | 1 |
| `genimage__SD15__950_sdv5_00027__q95` | 12321 | 7 | 1157 | 9.4% | probe:1/trufor:1/pim:1 | 1 |
| `autosplice__54029__1__q95` | 12305 | 6 | 1114 | 9.0% | probe:0/trufor:1/pim:1 | 1 |
| `autosplice__45713__authentic__q95` | 12241 | 7 | 1206 | 9.8% | probe:1/trufor:1/pim:1 | 1 |
| `autosplice__71733__1__q95` | 12129 | 6 | 1145 | 9.4% | probe:0/trufor:1/pim:1 | 1 |
| `autosplice__43815__1__q95` | 12116 | 6 | 1110 | 9.2% | probe:0/trufor:1/pim:1 | 1 |
| `autosplice__58930__1__q95` | 12062 | 6 | 1138 | 9.4% | probe:0/trufor:1/pim:1 | 1 |
| `autosplice__72167__2__q95` | 12042 | 6 | 1121 | 9.3% | probe:0/trufor:1/pim:1 | 1 |
| `genimage__Real__cb46de47-a92a-426a-8a3f-97540eaf7236__q95` | 11997 | 7 | 1184 | 9.9% | probe:1/trufor:1/pim:1 | 1 |
| `autosplice__40323__authentic__q95` | 11879 | 6 | 1033 | 8.7% | probe:0/trufor:1/pim:1 | 1 |
| `autosplice__59838__1__q95` | 11749 | 6 | 1046 | 8.9% | probe:0/trufor:1/pim:1 | 1 |
| `autosplice__59634__1__q95` | 11695 | 6 | 1088 | 9.3% | probe:0/trufor:1/pim:1 | 1 |
| `autosplice__71601__1__q95` | 11527 | 6 | 1137 | 9.9% | probe:0/trufor:1/pim:1 | 1 |
| `autosplice__55878__authentic__q95` | 11346 | 6 | 1025 | 9.0% | probe:0/trufor:1/pim:1 | 1 |
| `autosplice__66299__1__q95` | 11257 | 6 | 1084 | 9.6% | probe:0/trufor:1/pim:1 | 1 |
| `autosplice__71695__0__q95` | 11031 | 6 | 1149 | 10.4% | probe:0/trufor:1/pim:1 | 1 |
| `genimage__Real__193e08f5-1bb2-4c6a-85ba-f8402ad0dd2b__q95` | 10145 | 5 | 840 | 8.3% | probe:1/trufor:1/pim:0 | 1 |
| `genimage__SD14__626_sdv4_00074__q95` | 9583 | 5 | 796 | 8.3% | probe:1/trufor:1/pim:0 | 1 |
| `genimage__Real__cb704004-f47f-45c8-a28b-57a118a3bd4f__q95` | 9371 | 5 | 842 | 9.0% | probe:1/trufor:1/pim:0 | 1 |
| `autosplice__56338__authentic__q95` | 9266 | 5 | 935 | 10.1% | probe:1/trufor:1/pim:0 | 1 |
| `autosplice__44154__authentic__q95` | 9229 | 5 | 882 | 9.6% | probe:1/trufor:1/pim:0 | 1 |
| `autosplice__72162__authentic__q95` | 9195 | 4 | 810 | 8.8% | probe:1/trufor:0/pim:1 | 1 |
| `genimage__Real__1932e06b-94bc-40a6-850e-ad223f832179__q95` | 8976 | 4 | 811 | 9.0% | probe:1/trufor:0/pim:1 | 1 |
| `genimage__Real__3073d710-f7e0-4656-b0f3-5c9203bd4e7d__q95` | 8924 | 5 | 827 | 9.3% | probe:1/trufor:1/pim:0 | 1 |
| `autosplice__51588__authentic__q95` | 8844 | 5 | 901 | 10.2% | probe:1/trufor:1/pim:0 | 1 |
| `autosplice__53995__authentic__q95` | 8675 | 4 | 846 | 9.8% | probe:1/trufor:0/pim:1 | 1 |
| `autosplice__65766__0__q95` | 8674 | 5 | 1021 | 11.8% | probe:1/trufor:1/pim:0 | 1 |
| `autosplice__64247__authentic__q95` | 8662 | 4 | 851 | 9.8% | probe:1/trufor:0/pim:1 | 1 |
| `autosplice__55240__authentic__q95` | 8516 | 4 | 846 | 9.9% | probe:1/trufor:0/pim:1 | 1 |
| `autosplice__48074__authentic__q95` | 8511 | 4 | 861 | 10.1% | probe:1/trufor:0/pim:1 | 1 |
| `genimage__ADM__429_adm_174__q95` | 8453 | 4 | 766 | 9.1% | probe:1/trufor:0/pim:1 | 1 |
| `autosplice__42407__1__q95` | 8443 | 4 | 820 | 9.7% | probe:0/trufor:1/pim:0 | 1 |
| `genimage__ADM__788_adm_85__q95` | 8429 | 4 | 752 | 8.9% | probe:1/trufor:0/pim:1 | 1 |
| `autosplice__55072__authentic__q95` | 8369 | 4 | 854 | 10.2% | probe:1/trufor:0/pim:1 | 1 |
| `autosplice__41158__authentic__q95` | 8366 | 5 | 809 | 9.7% | probe:1/trufor:1/pim:0 | 1 |
| `genimage__VQDM__VQDM_1000_200_04_412_vqdm_00039__q95` | 8354 | 4 | 760 | 9.1% | probe:1/trufor:0/pim:1 | 1 |
| `autosplice__54254__2__q95` | 8235 | 4 | 783 | 9.5% | probe:0/trufor:1/pim:0 | 1 |
| `genimage__Real__64d59fc7-cda5-4895-9d9a-49114237dac6__q95` | 8222 | 4 | 796 | 9.7% | probe:1/trufor:0/pim:1 | 1 |
| `autosplice__55316__0__q95` | 7747 | 4 | 806 | 10.4% | probe:0/trufor:1/pim:0 | 1 |
| `autosplice__68007__2__q95` | 7709 | 4 | 804 | 10.4% | probe:0/trufor:1/pim:0 | 1 |
| `genimage__Glide__GLIDE_1000_200_06_659_glide_00020__q95` | 7671 | 5 | 701 | 9.1% | probe:1/trufor:1/pim:0 | 1 |
| `autosplice__51688__0__q95` | 7670 | 3 | 728 | 9.5% | probe:0/trufor:0/pim:1 | 1 |
| `autosplice__39890__2__q95` | 7659 | 4 | 799 | 10.4% | probe:0/trufor:1/pim:0 | 1 |
| `genimage__Glide__GLIDE_1000_200_03_323_glide_00020__q95` | 7656 | 5 | 673 | 8.8% | probe:1/trufor:1/pim:0 | 1 |
| `autosplice__49278__0__q95` | 7588 | 3 | 711 | 9.4% | probe:0/trufor:0/pim:1 | 1 |
| `autosplice__40745__1__q95` | 7578 | 3 | 750 | 9.9% | probe:0/trufor:0/pim:1 | 1 |
| `autosplice__55310__1__q95` | 7343 | 4 | 794 | 10.8% | probe:0/trufor:1/pim:0 | 1 |
| `autosplice__42035__1__q95` | 7330 | 4 | 803 | 10.9% | probe:0/trufor:1/pim:0 | 1 |
| `autosplice__54465__0__q95` | 7311 | 4 | 795 | 10.9% | probe:0/trufor:1/pim:0 | 1 |

## 结论

- 系统提示、用户输入、工具返回、图片 token 和控制器反馈均在 assistant span 之外，标签为 -100。
- 每条轨迹的 call 标签与最终 `<verdict>` 都落在 assistant span 内；若 `calls:trufor:0` 出现，说明该样本没有对应调用，不是掩码问题。
- 长轨迹主要由工具图片和证据 token 构成；监督 token 只占全部输入的一小部分。具体是否需要分轮采样/加权，见 `report.md` 的建议。
