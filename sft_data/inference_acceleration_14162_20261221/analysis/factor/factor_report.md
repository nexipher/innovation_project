# §14.162 波动子集四配置重复推理分析

生成时间：2026-12-21T11:02:27；子集 5 张：`mnw__Real__DIV2K_valid_HR__0857__q95`, `columbia__canong3_canonxt_sub_15__edited`, `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95`, `autosplice__41587__edited`, `eb_gen_016_letter_style_real__edited`

## 1. 配置与每轮运行

| config | repeat | present | runtime | conc | seed | prefix | cold s | service s | total/batch s | calls | gen tok | session mean/max s | scheduler | prefix hit | KV max |
|---|---:|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---|---|---|---:|
| T_serial | 1 | True | baseline | 1 | None | False | None | None | 393.351 | 31 | 9815 | 77.116/124.164 | - | - | None |
| T_serial | 2 | True | baseline | 1 | None | False | None | None | 393.51 | 31 | 9815 | 77.141/124.457 | - | - | None |
| T_serial | 3 | True | baseline | 1 | None | False | None | None | 393.105 | 31 | 9815 | 77.107/123.951 | - | - | None |
| V1P_c1_pc_on | 1 | True | vllm_http | 1 | 0 | True | 42.202 | 364.692 | 406.974 | 33 | 15267 | 71.153/126.937 | maxreq=1,maxsess=1,meanreq=1.0,overlap_req=0/33 | 0.743609 (372864/501425) | 25.0 |
| V1P_c1_pc_on | 2 | True | vllm_http | 1 | 0 | True | 40.096 | 366.465 | 406.654 | 33 | 15267 | 71.483/128.653 | maxreq=1,maxsess=1,meanreq=1.0,overlap_req=0/33 | 0.743609 (372864/501425) | 25.0 |
| V1P_c1_pc_on | 3 | True | vllm_http | 1 | 0 | True | 41.101 | 369.315 | 410.5 | 33 | 15267 | 72.033/128.803 | maxreq=1,maxsess=1,meanreq=1.0,overlap_req=0/33 | 0.743609 (372864/501425) | 25.0 |
| B_c4_pc_on | 1 | True | vllm_http | 4 | 0 | True | 43.136 | 878.796 | 922.029 | 245 | 97298 | 132.09/287.479 | maxreq=4,maxsess=4,meanreq=3.7125,overlap_req=242/245 | 0.761607 (2816320/3697866) | 65.6 |
| B_c4_pc_on | 2 | True | vllm_http | 4 | 0 | True | 41.08 | 1008.644 | 1049.806 | 251 | 111162 | 174.914/440.568 | maxreq=4,maxsess=4,meanreq=3.5693,overlap_req=245/251 | 0.770118 (2951824/3832948) | 64.8 |
| B_c4_pc_on | 3 | True | vllm_http | 4 | 0 | True | 41.118 | 833.304 | 874.507 | 240 | 86655 | 91.437/134.421 | maxreq=4,maxsess=4,meanreq=3.5279,overlap_req=233/240 | 0.76226 (2751504/3609665) | 69.7 |
| V4N_c4_pc_off | 1 | True | vllm_http | 4 | 0 | False | 42.105 | 189.028 | 231.216 | 29 | 12184 | 113.589/157.646 | maxreq=4,maxsess=4,meanreq=3.0529,overlap_req=27/29 | - | 62.9 |
| V4N_c4_pc_off | 2 | True | vllm_http | 4 | 0 | False | 41.078 | 241.517 | 282.678 | 33 | 16660 | 136.448/184.003 | maxreq=4,maxsess=4,meanreq=2.8935,overlap_req=28/33 | - | 63.7 |
| V4N_c4_pc_off | 3 | True | vllm_http | 4 | 0 | False | 41.101 | 203.991 | 245.171 | 30 | 12583 | 119.488/163.904 | maxreq=4,maxsess=4,meanreq=2.9716,overlap_req=27/30 | - | 68.3 |

## 2. 各配置重复稳定性与正确数

| config | samples label-consistent | order-consistent | bbox-consistent | raw-all-equal | overall ok (n/total) | local ok | joint ok |
|---|---:|---:|---:|---:|---|---:|---:|---:|
| T_serial | 5/5 | 5/5 | 5/5 | 5/5 | 9/15 | 12/15 | 9/15 |
| V1P_c1_pc_on | 5/5 | 5/5 | 5/5 | 5/5 | 6/15 | 6/15 | 6/15 |
| B_c4_pc_on | 0/5 | 1/5 | 1/5 | 0/5 | 6/15 | 8/15 | 6/15 |
| V4N_c4_pc_off | 2/5 | 3/5 | 4/5 | 0/5 | 9/15 | 8/15 | 8/15 |

## 3. 逐样本各配置重复结果

| sample_id | config | labels (3 repeats) | order distinct | bbox distinct | raw all equal | ok overall/local/joint |
|---|---|---|---:|---:|---|---|
| `mnw__Real__DIV2K_valid_HR__0857__q95` | T_serial | Uncertain/Not tampered ; Uncertain/Not tampered ; Uncertain/Not tampered | 1 | 1 | True (3/3) | 0/3/0 |
| `mnw__Real__DIV2K_valid_HR__0857__q95` | V1P_c1_pc_on | Fake/Tampered ; Fake/Tampered ; Fake/Tampered | 1 | 1 | True (3/3) | 0/0/0 |
| `mnw__Real__DIV2K_valid_HR__0857__q95` | B_c4_pc_on | Uncertain/Uncertain ; Fake/Tampered ; Fake/Tampered | 2 | 2 | False (0/3) | 0/0/0 |
| `mnw__Real__DIV2K_valid_HR__0857__q95` | V4N_c4_pc_off | Uncertain/Uncertain ; Fake/Tampered ; Uncertain/Uncertain | 2 | 2 | False (0/3) | 0/0/0 |
| `columbia__canong3_canonxt_sub_15__edited` | T_serial | Real/Not tampered ; Real/Not tampered ; Real/Not tampered | 1 | 1 | True (3/3) | 0/0/0 |
| `columbia__canong3_canonxt_sub_15__edited` | V1P_c1_pc_on | Real/Uncertain ; Real/Uncertain ; Real/Uncertain | 1 | 1 | True (3/3) | 0/0/0 |
| `columbia__canong3_canonxt_sub_15__edited` | B_c4_pc_on | Fake/Tampered ; Uncertain/Uncertain ; Uncertain/Uncertain | 2 | 2 | False (0/3) | 1/1/1 |
| `columbia__canong3_canonxt_sub_15__edited` | V4N_c4_pc_off | Real/Not tampered ; Real/Uncertain ; Real/Not tampered | 1 | 1 | False (0/3) | 0/0/0 |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | T_serial | Real/Not tampered ; Real/Not tampered ; Real/Not tampered | 1 | 1 | True (3/3) | 3/3/3 |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | V1P_c1_pc_on | Real/Not tampered ; Real/Not tampered ; Real/Not tampered | 1 | 1 | True (3/3) | 3/3/3 |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | B_c4_pc_on | Uncertain/Uncertain ; Real/Not tampered ; Real/Not tampered | 2 | 1 | False (0/3) | 2/2/2 |
| `genimage__Real__3aac7d1b-aa49-41c3-8c33-67d66e147f12__q95` | V4N_c4_pc_off | Real/Uncertain ; Real/Not tampered ; Real/Not tampered | 1 | 1 | False (0/3) | 3/2/2 |
| `autosplice__41587__edited` | T_serial | Fake/Tampered ; Fake/Tampered ; Fake/Tampered | 1 | 1 | True (3/3) | 3/3/3 |
| `autosplice__41587__edited` | V1P_c1_pc_on | Real/Not tampered ; Real/Not tampered ; Real/Not tampered | 1 | 1 | True (3/3) | 0/0/0 |
| `autosplice__41587__edited` | B_c4_pc_on | Real/Not tampered ; Fake/Tampered ; Fake/Tampered | 1 | 2 | False (0/3) | 2/2/2 |
| `autosplice__41587__edited` | V4N_c4_pc_off | Fake/Tampered ; Fake/Tampered ; Fake/Tampered | 2 | 1 | False (0/3) | 3/3/3 |
| `eb_gen_016_letter_style_real__edited` | T_serial | Fake/Tampered ; Fake/Tampered ; Fake/Tampered | 1 | 1 | True (3/3) | 3/3/3 |
| `eb_gen_016_letter_style_real__edited` | V1P_c1_pc_on | Fake/Tampered ; Fake/Tampered ; Fake/Tampered | 1 | 1 | True (3/3) | 3/3/3 |
| `eb_gen_016_letter_style_real__edited` | B_c4_pc_on | Fake/Tampered ; Uncertain/Tampered ; Uncertain/Tampered | 2 | 2 | False (0/3) | 1/3/1 |
| `eb_gen_016_letter_style_real__edited` | V4N_c4_pc_off | Fake/Tampered ; Fake/Tampered ; Fake/Tampered | 1 | 1 | False (0/3) | 3/3/3 |

## 4. 配置成对比较（每样本取该配置首个可用重复）

| comparison | A→B | label same | order same | bbox same | raw all equal | first-diff call hist | prompt equal |
|---|---|---:|---:|---:|---:|---|---|
| backend_T_vs_V1P | T_serial→V1P_c1_pc_on | 2/5 | 4/5 | 3/5 | 0/5 | {'0': 5} | {'True': 5} |
| prefix_c4_on_vs_off | B_c4_pc_on→V4N_c4_pc_off | 2/5 | 4/5 | 3/5 | 0/5 | {'0': 4, '1': 1} | {'True': 5} |
| concurrency_c1_vs_c4_on | V1P_c1_pc_on→B_c4_pc_on | 2/5 | 2/5 | 3/5 | 0/5 | {'0': 5} | {'True': 5} |
| both_backend_and_concurrency | V1P_c1_pc_on→V4N_c4_pc_off | 1/5 | 3/5 | 3/5 | 0/5 | {'0': 5} | {'True': 5} |
| backend_T_vs_B_c4 | T_serial→B_c4_pc_on | 1/5 | 3/5 | 3/5 | 0/5 | {'0': 5} | {'True': 5} |

## 5. 解释要点（自动生成摘要）

- **T_serial**：标签一致 5/5，顺序一致 5/5，bbox一致 5/5，原始输出各重复全同 5/5；overall/local/joint 正确数 9/12/9 (共 15 次)。
- **V1P_c1_pc_on**：标签一致 5/5，顺序一致 5/5，bbox一致 5/5，原始输出各重复全同 5/5；overall/local/joint 正确数 6/6/6 (共 15 次)。
- **B_c4_pc_on**：标签一致 0/5，顺序一致 1/5，bbox一致 1/5，原始输出各重复全同 0/5；overall/local/joint 正确数 6/8/6 (共 15 次)。
- **V4N_c4_pc_off**：标签一致 2/5，顺序一致 3/5，bbox一致 4/5，原始输出各重复全同 0/5；overall/local/joint 正确数 9/8/8 (共 15 次)。
- **backend_T_vs_V1P**：标签相同 2/5，顺序相同 4/5，bbox相同 3/5，原始输出全同 0/5，首处分歧call分布 {'0': 5}。
- **prefix_c4_on_vs_off**：标签相同 2/5，顺序相同 4/5，bbox相同 3/5，原始输出全同 0/5，首处分歧call分布 {'0': 4, '1': 1}。
- **concurrency_c1_vs_c4_on**：标签相同 2/5，顺序相同 2/5，bbox相同 3/5，原始输出全同 0/5，首处分歧call分布 {'0': 5}。
- **both_backend_and_concurrency**：标签相同 1/5，顺序相同 3/5，bbox相同 3/5，原始输出全同 0/5，首处分歧call分布 {'0': 5}。
- **backend_T_vs_B_c4**：标签相同 1/5，顺序相同 3/5，bbox相同 3/5，原始输出全同 0/5，首处分歧call分布 {'0': 5}。
