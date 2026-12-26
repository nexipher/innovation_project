# §14.199.7 自动生成表格



### 250/237/CORD 三口径总表（formal 有效，弃权/系统失败计入分母）

| 口径 | 组 | N | 正确 | formal Acc | wrong | 弃权 | SF | valid Ans Acc | raw正确 | raw Acc | RealFP | FakeMiss | Real P/R/F1 | Fake P/R/F1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| full250 | A1 | 250 | 168 | 67.20% | 75 | 6 | 1 | 69.14% | 169 | 67.60% | 1 | 80 | 0.986/0.971/0.978 | 0.575/0.556/0.565 |
| full250 | A3 | 250 | 174 | 69.60% | 67 | 9 | 0 | 72.20% | 174 | 69.60% | 2 | 73 | 0.971/0.957/0.964 | 0.622/0.594/0.608 |
| full250 | B0 | 250 | 165 | 66.00% | 64 | 13 | 8 | 72.05% | 171 | 68.40% | 5 | 75 | 0.923/0.857/0.889 | 0.640/0.583/0.610 |
| full250 | B2 | 250 | 165 | 66.00% | 64 | 13 | 8 | 72.05% | 171 | 68.40% | 5 | 75 | 0.923/0.857/0.889 | 0.640/0.583/0.610 |
| isolated237 | A1 | 237 | 156 | 65.82% | 74 | 6 | 1 | 67.83% | 157 | 66.24% | 1 | 79 | 0.985/0.970/0.977 | 0.558/0.538/0.548 |
| isolated237 | A3 | 237 | 164 | 69.20% | 65 | 8 | 0 | 71.62% | 164 | 69.20% | 2 | 71 | 0.970/0.970/0.970 | 0.614/0.585/0.599 |
| isolated237 | B0 | 237 | 156 | 65.82% | 62 | 12 | 7 | 71.56% | 161 | 67.93% | 4 | 73 | 0.935/0.879/0.906 | 0.628/0.573/0.599 |
| isolated237 | B2 | 237 | 156 | 65.82% | 62 | 12 | 7 | 71.56% | 161 | 67.93% | 4 | 73 | 0.935/0.879/0.906 | 0.628/0.573/0.599 |
| cord10 | A1 | 10 | 观察集无真值 | raw={'Fake': 4, 'Real': 6} | formal={'Fake': 4, 'Real': 6} | accepted=10 | SF=0 | abstain=0 | — | — | — | — | — | — |
| cord10 | A3 | 10 | 观察集无真值 | raw={'Fake': 8, 'Real': 2} | formal={'Fake': 8, 'Real': 2} | accepted=10 | SF=0 | abstain=0 | — | — | — | — | — | — |
| cord10 | B0 | 10 | 观察集无真值 | raw={'Fake': 5, 'Real': 5} | formal={'Fake': 5, 'Real': 5} | accepted=10 | SF=0 | abstain=0 | — | — | — | — | — | — |
| cord10 | B2 | 10 | 观察集无真值 | raw={'Fake': 5, 'Real': 5} | formal={'Fake': 5, 'Real': 5} | accepted=10 | SF=0 | abstain=0 | — | — | — | — | — | — |


### 深判 B0B2 局部能力与定位（按深判显著口径与掩码类别分开）

| 口径 | N | edited | unedited | TP | FP | FN | TN | 局部P | 局部R | 局部F1 | 局部Acc | 局部弃权 | 局部SF | 双项同时正确 | loc分母 | loc命中 | bbox IoU | mask IoU |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| full250 | 250 | 130 | 120 | 37 | 11 | 93 | 77 | 0.771 | 0.285 | 0.416 | 45.60% | 64 | 8 | 104 | 130 | 32 (24.62%) | 0.180 | 0.169 |
| isolated237 | 237 | 130 | 107 | 37 | 9 | 93 | 72 | 0.804 | 0.285 | 0.420 | 45.99% | 59 | 7 | 100 | 130 | 32 (24.62%) | 0.180 | 0.169 |
| mask:rectangle | 12 | 12 | 0 | 3 | 0 | 9 | 0 | 1.000 | 0.250 | 0.400 | 25.00% | 2 | 0 | 3 | 12 | 2 (16.67%) | 0.116 | 0.116 |
| mask:request_region | 55 | 55 | 0 | 14 | 0 | 41 | 0 | 1.000 | 0.255 | 0.406 | 25.45% | 20 | 2 | 14 | 55 | 11 (20.00%) | 0.157 | 0.146 |
| mask:true_edit_mask | 63 | 63 | 0 | 20 | 0 | 43 | 0 | 1.000 | 0.318 | 0.482 | 31.75% | 13 | 3 | 20 | 63 | 19 (30.16%) | 0.212 | 0.200 |


### Agent 自主调查（full250）

| 组 | first PROBE | first TruFor | first PIM | calls | Probe/TruFor/PIM | 单/双/三专家 | 主动前补测样本 | LAST CHECK触发样本 | LAST CHECK退回调用 | fast复核调用 | PIM调用样本/次数/复核 | 强证据采纳/否决/弃权/SF | 强证据onGT采纳/未采纳 |
|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---|---|
| A1 | 250 | 0 | 0 | 409 | 250/159/0 | 91/159/0 | 0 | 0 | 1 | 158 | 0/0/0 | 13/20/1/0 | 13/11 |
| A3 | 250 | 0 | 0 | 407 | 250/157/0 | 93/157/0 | 0 | 0 | 3 | 154 | 0/0/0 | 22/11/0/0 | 22/1 |
| B0 | 250 | 0 | 0 | 549 | 250/243/56 | 7/187/56 | 145 | 211 | 152 | 0 | 56/56/56 | 31/15/6/3 | 25/5 |
| B2 | 250 | 0 | 0 | 549 | 250/243/56 | 7/187/56 | 145 | 211 | 152 | 0 | 56/56/56 | 31/15/6/3 | 25/5 |


### 工程与成本（full250）

| 组 | turns均值 | attempts均值 | input tokens | generated tokens | retries/会话 | trunc/SF校验失败 | 纠正尝试/采纳 | extra-final/强制/预算耗尽 | synth完成率 | 单图耗时mean/P50/P95 | 批墙钟和 | 启动和 | 缓存命中率 | 峰值显存GB |
|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---|---:|---:|---:|---:|
| A1 | 3.29 | 3.29 | 9476465 | 136970 | 0/0 | 0/1 | 5/4 | 0/0/0 | 0.00% | 90.5/93.6/143.5 | 4420.5 | — | 100.00% | 40.84 |
| A3 | 3.26 | 3.26 | 7674953 | 134197 | 0/0 | 0/0 | 0/0 | 0/0/0 | 0.00% | 77.1/80.5/125.8 | 3802.3 | — | 100.00% | 39.14 |
| B0 | 4.52 | 4.57 | 20473166 | 414896 | 13/13 | 13/8 | 29/19 | 8/1/3 | 96.80% | 140.8/129.3/241.9 | 10121.9 | 602.9 | 100.00% | 47.94 |
| B2 | 4.52 | 4.57 | 20473166 | 414896 | 13/13 | 13/8 | 29/19 | 8/1/3 | 96.80% | 140.8/129.3/241.9 | 10121.9 | 602.9 | 100.00% | 47.94 |


### 单专家基线（full250 / isolated237；沿用现有阈值）

| 专家/口径 | scope | N | 正确/TN | FP | FN | Precision | Recall | F1 | Acc | RealFP/FakeMiss |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| PROBE score>=0.5 总体 | full250 | 250 | 154 | 1 | 95 | 0.472 | 0.472 | 0.472 | 61.60% | RealFP=1.43%/FakeMiss=52.78% |
| TruFor score>=0.5 局部 | full250 | 250 | 51/111 | 9 | 79 | 0.850 | 0.392 | 0.537 | 64.80% | — |
| PIM map>=0.5 诊断（非正式裁决） | full250 | 250 | 128/11 | 109 | 2 | 0.540 | 0.985 | 0.698 | — | Tampered检出=98.46% / UneditedFP=90.83% |
| PIM strong>=0.90 诊断（非正式裁决） | full250 | 250 | 25/107 | 13 | 105 | 0.658 | 0.192 | 0.298 | — | Tampered检出=19.23% / UneditedFP=10.83% |
| PROBE score>=0.5 总体 | isolated237 | 237 | 142 | 1 | 94 | 0.450 | 0.450 | 0.450 | 59.92% | RealFP=1.52%/FakeMiss=54.97% |
| TruFor score>=0.5 局部 | isolated237 | 237 | 51/99 | 8 | 79 | 0.864 | 0.392 | 0.540 | 63.29% | — |
| PIM map>=0.5 诊断（非正式裁决） | isolated237 | 237 | 128/9 | 98 | 2 | 0.566 | 0.985 | 0.719 | — | Tampered检出=98.46% / UneditedFP=91.59% |
| PIM strong>=0.90 诊断（非正式裁决） | isolated237 | 237 | 25/98 | 9 | 105 | 0.735 | 0.192 | 0.305 | — | Tampered检出=19.23% / UneditedFP=8.41% |

| 专家定位 | scope | 分母(edited有mask) | map命中 | map bbox IoU | map mask IoU | top1候选命中 | top1 bbox/mask IoU |
|---|---|---:|---:|---:|---:|---:|---|
| trufor | full250 | 130 | 98 (75.38%) | 0.382 | 0.299 | 67 (51.54%) | 0.307/0.296 |
| pim | full250 | 130 | 79 (60.77%) | 0.320 | 0.267 | 47 (36.15%) | 0.221/0.189 |
| trufor | isolated237 | 130 | 98 (75.38%) | 0.382 | 0.299 | 67 (51.54%) | 0.307/0.296 |
| pim | isolated237 | 130 | 79 (60.77%) | 0.320 | 0.267 | 47 (36.15%) | 0.221/0.189 |

### Agent vs 单专家（挽回/引入）

| 组 | scope | 对比 | N | 都对 | Agent挽回 | Agent引入 | 都错 |
|---|---|---|---:|---:|---:|---:|---:|
| A1 | full250 | vs PROBE总体 | 250 | 152 | 16 | 2 | 80 |
| A1 | full250 | vs TruFor局部 | None | None | None | None | None |
| A1 | isolated237 | vs PROBE总体 | 237 | 140 | 16 | 2 | 79 |
| A1 | isolated237 | vs TruFor局部 | None | None | None | None | None |
| A3 | full250 | vs PROBE总体 | 250 | 148 | 26 | 6 | 70 |
| A3 | full250 | vs TruFor局部 | None | None | None | None | None |
| A3 | isolated237 | vs PROBE总体 | 237 | 138 | 26 | 4 | 69 |
| A3 | isolated237 | vs TruFor局部 | None | None | None | None | None |
| B0B2 | full250 | vs PROBE总体 | 250 | 137 | 28 | 17 | 68 |
| B0B2 | full250 | vs TruFor局部 | 250 | 105 | 9 | 57 | 79 |
| B0B2 | isolated237 | vs PROBE总体 | 237 | 128 | 28 | 14 | 67 |
| B0B2 | isolated237 | vs TruFor局部 | 237 | 101 | 8 | 49 | 79 |


### 逐图配对统计

| 配对 | scope | 维度 | N | A正确 | B正确 | Δpp | fixed | broke | McNemar p | bootstrap 95%CI(pp) | transitions |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| A1_vs_A3 | full250 | overall | 250 | 168 | 174 | 2.40 | 13 | 7 | 0.2632 | [-0.8, 6.0] | {'abstain->abstain': 3, 'abstain->correct': 2, 'abstain->wrong': 1, 'correct->abstain': 5, 'correct->correct': 161, 'correct->wrong': 2, 'system_failure->correct': 1, 'wrong->abstain': 1, 'wrong->correct': 10, 'wrong->wrong': 64} |
| A1_vs_A3 | isolated237 | overall | 237 | 156 | 164 | 3.38 | 13 | 5 | 0.0963 | [0.0, 7.17] | {'abstain->abstain': 3, 'abstain->correct': 2, 'abstain->wrong': 1, 'correct->abstain': 4, 'correct->correct': 151, 'correct->wrong': 1, 'system_failure->correct': 1, 'wrong->abstain': 1, 'wrong->correct': 10, 'wrong->wrong': 63} |
| B0_vs_B2 | full250 | overall | 250 | 165 | 165 | 0.00 | 0 | 0 | 1.0000 | [0.0, 0.0] | {'abstain->abstain': 13, 'correct->correct': 165, 'system_failure->system_failure': 8, 'wrong->wrong': 64} |
| B0_vs_B2 | full250 | local | 250 | 114 | 114 | 0.00 | 0 | 0 | 1.0000 | [0.0, 0.0] | {'abstain->abstain': 64, 'correct->correct': 114, 'system_failure->system_failure': 8, 'wrong->wrong': 64} |
| B0_vs_B2 | isolated237 | overall | 237 | 156 | 156 | 0.00 | 0 | 0 | 1.0000 | [0.0, 0.0] | {'abstain->abstain': 12, 'correct->correct': 156, 'system_failure->system_failure': 7, 'wrong->wrong': 62} |
| B0_vs_B2 | isolated237 | local | 237 | 109 | 109 | 0.00 | 0 | 0 | 1.0000 | [0.0, 0.0] | {'abstain->abstain': 59, 'correct->correct': 109, 'system_failure->system_failure': 7, 'wrong->wrong': 62} |
| A1_vs_B0B2 | full250 | overall | 250 | 168 | 165 | -1.20 | 18 | 21 | 0.7493 | [-6.0, 3.6] | {'abstain->abstain': 2, 'abstain->correct': 3, 'abstain->wrong': 1, 'correct->abstain': 6, 'correct->correct': 147, 'correct->system_failure': 5, 'correct->wrong': 10, 'system_failure->correct': 1, 'wrong->abstain': 5, 'wrong->correct': 14, 'wrong->system_failure': 3, 'wrong->wrong': 53} |
| A1_vs_B0B2 | isolated237 | overall | 237 | 156 | 156 | 0.00 | 18 | 18 | 1.0000 | [-5.06, 5.06] | {'abstain->abstain': 2, 'abstain->correct': 3, 'abstain->wrong': 1, 'correct->abstain': 5, 'correct->correct': 138, 'correct->system_failure': 4, 'correct->wrong': 9, 'system_failure->correct': 1, 'wrong->abstain': 5, 'wrong->correct': 14, 'wrong->system_failure': 3, 'wrong->wrong': 52} |
| A3_vs_B0B2 | full250 | overall | 250 | 174 | 165 | -3.60 | 11 | 20 | 0.1496 | [-8.0, 0.8] | {'abstain->abstain': 3, 'abstain->correct': 3, 'abstain->wrong': 3, 'correct->abstain': 5, 'correct->correct': 154, 'correct->system_failure': 6, 'correct->wrong': 9, 'wrong->abstain': 5, 'wrong->correct': 8, 'wrong->system_failure': 2, 'wrong->wrong': 52} |
| A3_vs_B0B2 | isolated237 | overall | 237 | 164 | 156 | -3.38 | 11 | 19 | 0.2005 | [-8.02, 0.84] | {'abstain->abstain': 3, 'abstain->correct': 3, 'abstain->wrong': 2, 'correct->abstain': 5, 'correct->correct': 145, 'correct->system_failure': 5, 'correct->wrong': 9, 'wrong->abstain': 4, 'wrong->correct': 8, 'wrong->system_failure': 2, 'wrong->wrong': 51} |


### 按数据集

| 分层 | 组 | N | formal正确 | formal Acc | 弃权 | SF | RealFP | FakeMiss | 深判局部TP/FP/FN | 局部P/R/F1 | loc_hit | bbox/mask IoU |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---|
| AIForge-Doc-v2 | A1 | 24 | 11 | 45.83% | 1 | 1 | 0 | 12 | None/None/None | —/—/— | — | —/— |
| AIForge-Doc-v2 | A3 | 24 | 14 | 58.33% | 0 | 0 | 1 | 9 | None/None/None | —/—/— | — | —/— |
| AIForge-Doc-v2 | B0 | 24 | 14 | 58.33% | 1 | 0 | 0 | 9 | 3/0/9 | 1.000/0.250/0.400 | 0.167 | 0.116/0.116 |
| AIForge-Doc-v2 | B2 | 24 | 14 | 58.33% | 1 | 0 | 0 | 9 | 3/0/9 | 1.000/0.250/0.400 | 0.167 | 0.116/0.116 |
| AutoSplice | A1 | 15 | 12 | 80.00% | 0 | 0 | 1 | 2 | None/None/None | —/—/— | — | —/— |
| AutoSplice | A3 | 15 | 12 | 80.00% | 0 | 0 | 1 | 2 | None/None/None | —/—/— | — | —/— |
| AutoSplice | B0 | 15 | 11 | 73.33% | 1 | 1 | 1 | 3 | 4/0/6 | 1.000/0.400/0.571 | 0.400 | 0.248/0.219 |
| AutoSplice | B2 | 15 | 11 | 73.33% | 1 | 1 | 1 | 3 | 4/0/6 | 1.000/0.400/0.571 | 0.400 | 0.248/0.219 |
| COVERAGE | A1 | 20 | 12 | 60.00% | 0 | 0 | 0 | 8 | None/None/None | —/—/— | — | —/— |
| COVERAGE | A3 | 20 | 13 | 65.00% | 0 | 0 | 0 | 7 | None/None/None | —/—/— | — | —/— |
| COVERAGE | B0 | 20 | 15 | 75.00% | 1 | 0 | 0 | 5 | 5/0/5 | 1.000/0.500/0.667 | 0.500 | 0.409/0.356 |
| COVERAGE | B2 | 20 | 15 | 75.00% | 1 | 0 | 0 | 5 | 5/0/5 | 1.000/0.500/0.667 | 0.500 | 0.409/0.356 |
| Columbia | A1 | 10 | 9 | 90.00% | 0 | 0 | 0 | 1 | None/None/None | —/—/— | — | —/— |
| Columbia | A3 | 10 | 9 | 90.00% | 1 | 0 | 0 | 1 | None/None/None | —/—/— | — | —/— |
| Columbia | B0 | 10 | 9 | 90.00% | 0 | 0 | 0 | 1 | 4/0/1 | 1.000/0.800/0.889 | 0.800 | 0.649/0.576 |
| Columbia | B2 | 10 | 9 | 90.00% | 0 | 0 | 0 | 1 | 4/0/1 | 1.000/0.800/0.889 | 0.800 | 0.649/0.576 |
| DocTamper | A1 | 10 | 0 | 0.00% | 0 | 0 | 0 | 10 | None/None/None | —/—/— | — | —/— |
| DocTamper | A3 | 10 | 0 | 0.00% | 0 | 0 | 0 | 10 | None/None/None | —/—/— | — | —/— |
| DocTamper | B0 | 10 | 1 | 10.00% | 1 | 0 | 0 | 9 | 1/0/9 | 1.000/0.100/0.182 | 0.000 | 0.003/0.062 |
| DocTamper | B2 | 10 | 1 | 10.00% | 1 | 0 | 0 | 9 | 1/0/9 | 1.000/0.100/0.182 | 0.000 | 0.003/0.062 |
| EditBench | A1 | 30 | 24 | 80.00% | 2 | 0 | 0 | 6 | None/None/None | —/—/— | — | —/— |
| EditBench | A3 | 30 | 24 | 80.00% | 2 | 0 | 0 | 6 | None/None/None | —/—/— | — | —/— |
| EditBench | B0 | 30 | 25 | 83.33% | 1 | 0 | 0 | 5 | 9/0/11 | 1.000/0.450/0.621 | 0.400 | 0.338/0.326 |
| EditBench | B2 | 30 | 25 | 83.33% | 1 | 0 | 0 | 5 | 9/0/11 | 1.000/0.450/0.621 | 0.400 | 0.338/0.326 |
| FFHQ-FM-Diffusion | A1 | 16 | 8 | 50.00% | 0 | 0 | 0 | 8 | None/None/None | —/—/— | — | —/— |
| FFHQ-FM-Diffusion | A3 | 16 | 8 | 50.00% | 1 | 0 | 0 | 8 | None/None/None | —/—/— | — | —/— |
| FFHQ-FM-Diffusion | B0 | 16 | 6 | 37.50% | 1 | 1 | 2 | 8 | 0/2/8 | 0.000/0.000/— | 0.000 | 0.000/0.000 |
| FFHQ-FM-Diffusion | B2 | 16 | 6 | 37.50% | 1 | 1 | 2 | 8 | 0/2/8 | 0.000/0.000/— | 0.000 | 0.000/0.000 |
| FFHQ-FM-GAN | A1 | 20 | 12 | 60.00% | 0 | 0 | 0 | 8 | None/None/None | —/—/— | — | —/— |
| FFHQ-FM-GAN | A3 | 20 | 12 | 60.00% | 0 | 0 | 0 | 8 | None/None/None | —/—/— | — | —/— |
| FFHQ-FM-GAN | B0 | 20 | 10 | 50.00% | 0 | 1 | 0 | 9 | 1/0/9 | 1.000/0.100/0.182 | 0.100 | 0.082/0.069 |
| FFHQ-FM-GAN | B2 | 20 | 10 | 50.00% | 0 | 1 | 0 | 9 | 1/0/9 | 1.000/0.100/0.182 | 0.100 | 0.082/0.069 |
| FakeFlickr | A1 | 65 | 52 | 80.00% | 2 | 0 | 0 | 13 | None/None/None | —/—/— | — | —/— |
| FakeFlickr | A3 | 65 | 51 | 78.46% | 4 | 0 | 0 | 14 | None/None/None | —/—/— | — | —/— |
| FakeFlickr | B0 | 65 | 49 | 75.38% | 3 | 3 | 0 | 14 | 5/4/30 | 0.556/0.143/0.227 | 0.086 | 0.053/0.042 |
| FakeFlickr | B2 | 65 | 49 | 75.38% | 3 | 3 | 0 | 14 | 5/4/30 | 0.556/0.143/0.227 | 0.086 | 0.053/0.042 |
| GenImage | A1 | 15 | 14 | 93.33% | 0 | 0 | 0 | 1 | None/None/None | —/—/— | — | —/— |
| GenImage | A3 | 15 | 12 | 80.00% | 1 | 0 | 0 | 2 | None/None/None | —/—/— | — | —/— |
| GenImage | B0 | 15 | 10 | 66.67% | 1 | 1 | 2 | 2 | 0/3/0 | 0.000/—/— | — | —/— |
| GenImage | B2 | 15 | 10 | 66.67% | 1 | 1 | 2 | 2 | 0/3/0 | 0.000/—/— | — | —/— |
| MNW | A1 | 15 | 11 | 73.33% | 1 | 0 | 0 | 4 | None/None/None | —/—/— | — | —/— |
| MNW | A3 | 15 | 11 | 73.33% | 0 | 0 | 0 | 4 | None/None/None | —/—/— | — | —/— |
| MNW | B0 | 15 | 10 | 66.67% | 2 | 0 | 0 | 5 | 0/2/0 | 0.000/—/— | — | —/— |
| MNW | B2 | 15 | 10 | 66.67% | 2 | 0 | 0 | 5 | 0/2/0 | 0.000/—/— | — | —/— |
| OpenForensics | A1 | 10 | 3 | 30.00% | 0 | 0 | 0 | 7 | None/None/None | —/—/— | — | —/— |
| OpenForensics | A3 | 10 | 8 | 80.00% | 0 | 0 | 0 | 2 | None/None/None | —/—/— | — | —/— |
| OpenForensics | B0 | 10 | 5 | 50.00% | 1 | 1 | 0 | 5 | 5/0/5 | 1.000/0.500/0.667 | 0.500 | 0.267/0.268 |
| OpenForensics | B2 | 10 | 5 | 50.00% | 1 | 1 | 0 | 5 | 5/0/5 | 1.000/0.500/0.667 | 0.500 | 0.267/0.268 |


### 按内容领域（natural/face/document）

| 分层 | 组 | N | formal正确 | formal Acc | 弃权 | SF | RealFP | FakeMiss | 深判局部TP/FP/FN | 局部P/R/F1 | loc_hit | bbox/mask IoU |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---|
| document | A1 | 34 | 11 | 32.35% | 1 | 1 | 0 | 22 | None/None/None | —/—/— | — | —/— |
| document | A3 | 34 | 14 | 41.18% | 0 | 0 | 1 | 19 | None/None/None | —/—/— | — | —/— |
| document | B0 | 34 | 15 | 44.12% | 2 | 0 | 0 | 18 | 4/0/18 | 1.000/0.182/0.308 | 0.091 | 0.065/0.091 |
| document | B2 | 34 | 15 | 44.12% | 2 | 0 | 0 | 18 | 4/0/18 | 1.000/0.182/0.308 | 0.091 | 0.065/0.091 |
| face | A1 | 46 | 23 | 50.00% | 0 | 0 | 0 | 23 | None/None/None | —/—/— | — | —/— |
| face | A3 | 46 | 28 | 60.87% | 1 | 0 | 0 | 18 | None/None/None | —/—/— | — | —/— |
| face | B0 | 46 | 21 | 45.65% | 2 | 3 | 2 | 22 | 6/2/22 | 0.750/0.214/0.333 | 0.214 | 0.125/0.120 |
| face | B2 | 46 | 21 | 45.65% | 2 | 3 | 2 | 22 | 6/2/22 | 0.750/0.214/0.333 | 0.214 | 0.125/0.120 |
| natural | A1 | 170 | 134 | 78.82% | 5 | 0 | 1 | 35 | None/None/None | —/—/— | — | —/— |
| natural | A3 | 170 | 132 | 77.65% | 8 | 0 | 1 | 36 | None/None/None | —/—/— | — | —/— |
| natural | B0 | 170 | 129 | 75.88% | 9 | 5 | 3 | 35 | 27/9/53 | 0.750/0.338/0.466 | 0.300 | 0.231/0.208 |
| natural | B2 | 170 | 129 | 75.88% | 9 | 5 | 3 | 35 | 27/9/53 | 0.750/0.338/0.466 | 0.300 | 0.231/0.208 |


### 按真值组别 R/G/T/E

| 分层 | 组 | N | formal正确 | formal Acc | 弃权 | SF | RealFP | FakeMiss | 深判局部TP/FP/FN | 局部P/R/F1 | loc_hit | bbox/mask IoU |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---|
| E | A1 | 50 | 40 | 80.00% | 3 | 0 | 0 | 10 | None/None/None | —/—/— | — | —/— |
| E | A3 | 50 | 40 | 80.00% | 4 | 0 | 0 | 10 | None/None/None | —/—/— | — | —/— |
| E | B0 | 50 | 39 | 78.00% | 3 | 2 | 0 | 11 | 13/0/37 | 1.000/0.260/0.413 | 0.200 | 0.161/0.148 |
| E | B2 | 50 | 39 | 78.00% | 3 | 2 | 0 | 11 | 13/0/37 | 1.000/0.260/0.413 | 0.200 | 0.161/0.148 |
| G | A1 | 50 | 38 | 76.00% | 2 | 0 | 0 | 12 | None/None/None | —/—/— | — | —/— |
| G | A3 | 50 | 36 | 72.00% | 2 | 0 | 0 | 14 | None/None/None | —/—/— | — | —/— |
| G | B0 | 50 | 37 | 74.00% | 3 | 0 | 0 | 13 | 0/7/0 | 0.000/—/— | — | —/— |
| G | B2 | 50 | 37 | 74.00% | 3 | 0 | 0 | 13 | 0/7/0 | 0.000/—/— | — | —/— |
| R | A1 | 70 | 68 | 97.14% | 0 | 1 | 1 | 0 | None/None/None | —/—/— | — | —/— |
| R | A3 | 70 | 67 | 95.71% | 1 | 0 | 2 | 0 | None/None/None | —/—/— | — | —/— |
| R | B0 | 70 | 60 | 85.71% | 2 | 3 | 5 | 0 | 0/4/0 | 0.000/—/— | — | —/— |
| R | B2 | 70 | 60 | 85.71% | 2 | 3 | 5 | 0 | 0/4/0 | 0.000/—/— | — | —/— |
| T | A1 | 80 | 22 | 27.50% | 1 | 0 | 0 | 58 | None/None/None | —/—/— | — | —/— |
| T | A3 | 80 | 31 | 38.75% | 2 | 0 | 0 | 49 | None/None/None | —/—/— | — | —/— |
| T | B0 | 80 | 29 | 36.25% | 5 | 3 | 0 | 51 | 24/0/56 | 1.000/0.300/0.462 | 0.275 | 0.192/0.183 |
| T | B2 | 80 | 29 | 36.25% | 5 | 3 | 0 | 51 | 24/0/56 | 1.000/0.300/0.462 | 0.275 | 0.192/0.183 |


### 按掩码类别（定位分母）

| 分层 | 组 | N | formal正确 | formal Acc | 弃权 | SF | RealFP | FakeMiss | 深判局部TP/FP/FN | 局部P/R/F1 | loc_hit | bbox/mask IoU |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---|
| none | A1 | 120 | 106 | 88.33% | 2 | 1 | 1 | 12 | None/None/None | —/—/— | — | —/— |
| none | A3 | 120 | 103 | 85.83% | 3 | 0 | 2 | 14 | None/None/None | —/—/— | — | —/— |
| none | B0 | 120 | 97 | 80.83% | 5 | 3 | 5 | 13 | 0/11/0 | 0.000/—/— | — | —/— |
| none | B2 | 120 | 97 | 80.83% | 5 | 3 | 5 | 13 | 0/11/0 | 0.000/—/— | — | —/— |
| rectangle | A1 | 12 | 0 | 0.00% | 1 | 0 | 0 | 12 | None/None/None | —/—/— | — | —/— |
| rectangle | A3 | 12 | 3 | 25.00% | 0 | 0 | 0 | 9 | None/None/None | —/—/— | — | —/— |
| rectangle | B0 | 12 | 3 | 25.00% | 0 | 0 | 0 | 9 | 3/0/9 | 1.000/0.250/0.400 | 0.167 | 0.116/0.116 |
| rectangle | B2 | 12 | 3 | 25.00% | 0 | 0 | 0 | 9 | 3/0/9 | 1.000/0.250/0.400 | 0.167 | 0.116/0.116 |
| request_region | A1 | 55 | 43 | 78.18% | 3 | 0 | 0 | 12 | None/None/None | —/—/— | — | —/— |
| request_region | A3 | 55 | 43 | 78.18% | 4 | 0 | 0 | 12 | None/None/None | —/—/— | — | —/— |
| request_region | B0 | 55 | 42 | 76.36% | 3 | 2 | 0 | 13 | 14/0/41 | 1.000/0.255/0.406 | 0.200 | 0.157/0.146 |
| request_region | B2 | 55 | 42 | 76.36% | 3 | 2 | 0 | 13 | 14/0/41 | 1.000/0.255/0.406 | 0.200 | 0.157/0.146 |
| true_edit_mask | A1 | 63 | 19 | 30.16% | 0 | 0 | 0 | 44 | None/None/None | —/—/— | — | —/— |
| true_edit_mask | A3 | 63 | 25 | 39.68% | 2 | 0 | 0 | 38 | None/None/None | —/—/— | — | —/— |
| true_edit_mask | B0 | 63 | 23 | 36.51% | 5 | 3 | 0 | 40 | 20/0/43 | 1.000/0.318/0.482 | 0.302 | 0.212/0.200 |
| true_edit_mask | B2 | 63 | 23 | 36.51% | 5 | 3 | 0 | 40 | 20/0/43 | 1.000/0.318/0.482 | 0.302 | 0.212/0.200 |


### 按原始 mask_kind

| 分层 | 组 | N | formal正确 | formal Acc | 弃权 | SF | RealFP | FakeMiss | 深判局部TP/FP/FN | 局部P/R/F1 | loc_hit | bbox/mask IoU |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---|
| camera2 | A1 | 5 | 4 | 80.00% | 0 | 0 | 0 | 1 | None/None/None | —/—/— | — | —/— |
| camera2 | A3 | 5 | 4 | 80.00% | 1 | 0 | 0 | 1 | None/None/None | —/—/— | — | —/— |
| camera2 | B0 | 5 | 4 | 80.00% | 0 | 0 | 0 | 1 | 4/0/1 | 1.000/0.800/0.889 | 0.800 | 0.649/0.576 |
| camera2 | B2 | 5 | 4 | 80.00% | 0 | 0 | 0 | 1 | 4/0/1 | 1.000/0.800/0.889 | 0.800 | 0.649/0.576 |
| edit_mask | A1 | 10 | 8 | 80.00% | 0 | 0 | 0 | 2 | None/None/None | —/—/— | — | —/— |
| edit_mask | A3 | 10 | 8 | 80.00% | 0 | 0 | 0 | 2 | None/None/None | —/—/— | — | —/— |
| edit_mask | B0 | 10 | 7 | 70.00% | 1 | 1 | 0 | 3 | 4/0/6 | 1.000/0.400/0.571 | 0.400 | 0.248/0.219 |
| edit_mask | B2 | 10 | 7 | 70.00% | 1 | 1 | 0 | 3 | 4/0/6 | 1.000/0.400/0.571 | 0.400 | 0.248/0.219 |
| edit_rectangle | A1 | 12 | 0 | 0.00% | 1 | 0 | 0 | 12 | None/None/None | —/—/— | — | —/— |
| edit_rectangle | A3 | 12 | 3 | 25.00% | 0 | 0 | 0 | 9 | None/None/None | —/—/— | — | —/— |
| edit_rectangle | B0 | 12 | 3 | 25.00% | 0 | 0 | 0 | 9 | 3/0/9 | 1.000/0.250/0.400 | 0.167 | 0.116/0.116 |
| edit_rectangle | B2 | 12 | 3 | 25.00% | 0 | 0 | 0 | 9 | 3/0/9 | 1.000/0.250/0.400 | 0.167 | 0.116/0.116 |
| face_edit_region | A1 | 18 | 2 | 11.11% | 0 | 0 | 0 | 16 | None/None/None | —/—/— | — | —/— |
| face_edit_region | A3 | 18 | 2 | 11.11% | 1 | 0 | 0 | 16 | None/None/None | —/—/— | — | —/— |
| face_edit_region | B0 | 18 | 1 | 5.56% | 1 | 1 | 0 | 17 | 1/0/17 | 1.000/0.056/0.105 | 0.056 | 0.045/0.038 |
| face_edit_region | B2 | 18 | 1 | 5.56% | 1 | 1 | 0 | 17 | 1/0/17 | 1.000/0.056/0.105 | 0.056 | 0.045/0.038 |
| face_region | A1 | 10 | 3 | 30.00% | 0 | 0 | 0 | 7 | None/None/None | —/—/— | — | —/— |
| face_region | A3 | 10 | 8 | 80.00% | 0 | 0 | 0 | 2 | None/None/None | —/—/— | — | —/— |
| face_region | B0 | 10 | 5 | 50.00% | 1 | 1 | 0 | 5 | 5/0/5 | 1.000/0.500/0.667 | 0.500 | 0.267/0.268 |
| face_region | B2 | 10 | 5 | 50.00% | 1 | 1 | 0 | 5 | 5/0/5 | 1.000/0.500/0.667 | 0.500 | 0.267/0.268 |
| forged | A1 | 10 | 2 | 20.00% | 0 | 0 | 0 | 8 | None/None/None | —/—/— | — | —/— |
| forged | A3 | 10 | 3 | 30.00% | 0 | 0 | 0 | 7 | None/None/None | —/—/— | — | —/— |
| forged | B0 | 10 | 5 | 50.00% | 1 | 0 | 0 | 5 | 5/0/5 | 1.000/0.500/0.667 | 0.500 | 0.409/0.356 |
| forged | B2 | 10 | 5 | 50.00% | 1 | 0 | 0 | 5 | 5/0/5 | 1.000/0.500/0.667 | 0.500 | 0.409/0.356 |
| none | A1 | 120 | 106 | 88.33% | 2 | 1 | 1 | 12 | None/None/None | —/—/— | — | —/— |
| none | A3 | 120 | 103 | 85.83% | 3 | 0 | 2 | 14 | None/None/None | —/—/— | — | —/— |
| none | B0 | 120 | 97 | 80.83% | 5 | 3 | 5 | 13 | 0/11/0 | 0.000/—/— | — | —/— |
| none | B2 | 120 | 97 | 80.83% | 5 | 3 | 5 | 13 | 0/11/0 | 0.000/—/— | — | —/— |
| request | A1 | 55 | 43 | 78.18% | 3 | 0 | 0 | 12 | None/None/None | —/—/— | — | —/— |
| request | A3 | 55 | 43 | 78.18% | 4 | 0 | 0 | 12 | None/None/None | —/—/— | — | —/— |
| request | B0 | 55 | 42 | 76.36% | 3 | 2 | 0 | 13 | 14/0/41 | 1.000/0.255/0.406 | 0.200 | 0.157/0.146 |
| request | B2 | 55 | 42 | 76.36% | 3 | 2 | 0 | 13 | 14/0/41 | 1.000/0.255/0.406 | 0.200 | 0.157/0.146 |
| text | A1 | 10 | 0 | 0.00% | 0 | 0 | 0 | 10 | None/None/None | —/—/— | — | —/— |
| text | A3 | 10 | 0 | 0.00% | 0 | 0 | 0 | 10 | None/None/None | —/—/— | — | —/— |
| text | B0 | 10 | 1 | 10.00% | 1 | 0 | 0 | 9 | 1/0/9 | 1.000/0.100/0.182 | 0.000 | 0.003/0.062 |
| text | B2 | 10 | 1 | 10.00% | 1 | 0 | 0 | 9 | 1/0/9 | 1.000/0.100/0.182 | 0.000 | 0.003/0.062 |


### 按生成方式

| 分层 | 组 | N | formal正确 | formal Acc | 弃权 | SF | RealFP | FakeMiss | 深判局部TP/FP/FN | 局部P/R/F1 | loc_hit | bbox/mask IoU |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---|
| ADM | A1 | 2 | 2 | 100.00% | 0 | 0 | 0 | 0 | None/None/None | —/—/— | — | —/— |
| ADM | A3 | 2 | 1 | 50.00% | 0 | 0 | 0 | 1 | None/None/None | —/—/— | — | —/— |
| ADM | B0 | 2 | 1 | 50.00% | 1 | 0 | 0 | 1 | 0/0/0 | —/—/— | — | —/— |
| ADM | B2 | 2 | 1 | 50.00% | 1 | 0 | 0 | 1 | 0/0/0 | —/—/— | — | —/— |
| Adobe_Firefly_v4 | A1 | 3 | 0 | 0.00% | 0 | 0 | 0 | 3 | None/None/None | —/—/— | — | —/— |
| Adobe_Firefly_v4 | A3 | 3 | 0 | 0.00% | 0 | 0 | 0 | 3 | None/None/None | —/—/— | — | —/— |
| Adobe_Firefly_v4 | B0 | 3 | 0 | 0.00% | 0 | 0 | 0 | 3 | 0/0/0 | —/—/— | — | —/— |
| Adobe_Firefly_v4 | B2 | 3 | 0 | 0.00% | 0 | 0 | 0 | 3 | 0/0/0 | —/—/— | — | —/— |
| BigGAN | A1 | 2 | 1 | 50.00% | 0 | 0 | 0 | 1 | None/None/None | —/—/— | — | —/— |
| BigGAN | A3 | 2 | 1 | 50.00% | 0 | 0 | 0 | 1 | None/None/None | —/—/— | — | —/— |
| BigGAN | B0 | 2 | 1 | 50.00% | 0 | 0 | 0 | 1 | 0/0/0 | —/—/— | — | —/— |
| BigGAN | B2 | 2 | 1 | 50.00% | 0 | 0 | 0 | 1 | 0/0/0 | —/—/— | — | —/— |
| ByteDance_Seedream_v4 | A1 | 3 | 3 | 100.00% | 0 | 0 | 0 | 0 | None/None/None | —/—/— | — | —/— |
| ByteDance_Seedream_v4 | A3 | 3 | 3 | 100.00% | 0 | 0 | 0 | 0 | None/None/None | —/—/— | — | —/— |
| ByteDance_Seedream_v4 | B0 | 3 | 3 | 100.00% | 0 | 0 | 0 | 0 | 0/1/0 | 0.000/—/— | — | —/— |
| ByteDance_Seedream_v4 | B2 | 3 | 3 | 100.00% | 0 | 0 | 0 | 0 | 0/1/0 | 0.000/—/— | — | —/— |
| EditBench_generated | A1 | 10 | 8 | 80.00% | 0 | 0 | 0 | 2 | None/None/None | —/—/— | — | —/— |
| EditBench_generated | A3 | 10 | 8 | 80.00% | 0 | 0 | 0 | 2 | None/None/None | —/—/— | — | —/— |
| EditBench_generated | B0 | 10 | 8 | 80.00% | 0 | 0 | 0 | 2 | 0/0/0 | —/—/— | — | —/— |
| EditBench_generated | B2 | 10 | 8 | 80.00% | 0 | 0 | 0 | 2 | 0/0/0 | —/—/— | — | —/— |
| EditBench_generated_base | A1 | 20 | 16 | 80.00% | 2 | 0 | 0 | 4 | None/None/None | —/—/— | — | —/— |
| EditBench_generated_base | A3 | 20 | 16 | 80.00% | 2 | 0 | 0 | 4 | None/None/None | —/—/— | — | —/— |
| EditBench_generated_base | B0 | 20 | 17 | 85.00% | 1 | 0 | 0 | 3 | 9/0/11 | 1.000/0.450/0.621 | 0.400 | 0.338/0.326 |
| EditBench_generated_base | B2 | 20 | 17 | 85.00% | 1 | 0 | 0 | 3 | 9/0/11 | 1.000/0.450/0.621 | 0.400 | 0.338/0.326 |
| Glide | A1 | 1 | 1 | 100.00% | 0 | 0 | 0 | 0 | None/None/None | —/—/— | — | —/— |
| Glide | A3 | 1 | 1 | 100.00% | 0 | 0 | 0 | 0 | None/None/None | —/—/— | — | —/— |
| Glide | B0 | 1 | 1 | 100.00% | 0 | 0 | 0 | 0 | 0/0/0 | —/—/— | — | —/— |
| Glide | B2 | 1 | 1 | 100.00% | 0 | 0 | 0 | 0 | 0/0/0 | —/—/— | — | —/— |
| Google_Imagen4 | A1 | 2 | 1 | 50.00% | 1 | 0 | 0 | 1 | None/None/None | —/—/— | — | —/— |
| Google_Imagen4 | A3 | 2 | 1 | 50.00% | 0 | 0 | 0 | 1 | None/None/None | —/—/— | — | —/— |
| Google_Imagen4 | B0 | 2 | 1 | 50.00% | 1 | 0 | 0 | 1 | 0/1/0 | 0.000/—/— | — | —/— |
| Google_Imagen4 | B2 | 2 | 1 | 50.00% | 1 | 0 | 0 | 1 | 0/1/0 | 0.000/—/— | — | —/— |
| Midjourney | A1 | 1 | 1 | 100.00% | 0 | 0 | 0 | 0 | None/None/None | —/—/— | — | —/— |
| Midjourney | A3 | 1 | 1 | 100.00% | 0 | 0 | 0 | 0 | None/None/None | —/—/— | — | —/— |
| Midjourney | B0 | 1 | 1 | 100.00% | 0 | 0 | 0 | 0 | 0/1/0 | 0.000/—/— | — | —/— |
| Midjourney | B2 | 1 | 1 | 100.00% | 0 | 0 | 0 | 0 | 0/1/0 | 0.000/—/— | — | —/— |
| Midjourney_v7 | A1 | 2 | 2 | 100.00% | 0 | 0 | 0 | 0 | None/None/None | —/—/— | — | —/— |
| Midjourney_v7 | A3 | 2 | 2 | 100.00% | 0 | 0 | 0 | 0 | None/None/None | —/—/— | — | —/— |
| Midjourney_v7 | B0 | 2 | 1 | 50.00% | 1 | 0 | 0 | 1 | 0/0/0 | —/—/— | — | —/— |
| Midjourney_v7 | B2 | 2 | 1 | 50.00% | 1 | 0 | 0 | 1 | 0/0/0 | —/—/— | — | —/— |
| SD14 | A1 | 1 | 1 | 100.00% | 0 | 0 | 0 | 0 | None/None/None | —/—/— | — | —/— |
| SD14 | A3 | 1 | 1 | 100.00% | 0 | 0 | 0 | 0 | None/None/None | —/—/— | — | —/— |
| SD14 | B0 | 1 | 1 | 100.00% | 0 | 0 | 0 | 0 | 0/0/0 | —/—/— | — | —/— |
| SD14 | B2 | 1 | 1 | 100.00% | 0 | 0 | 0 | 0 | 0/0/0 | —/—/— | — | —/— |
| SD15 | A1 | 1 | 1 | 100.00% | 0 | 0 | 0 | 0 | None/None/None | —/—/— | — | —/— |
| SD15 | A3 | 1 | 1 | 100.00% | 0 | 0 | 0 | 0 | None/None/None | —/—/— | — | —/— |
| SD15 | B0 | 1 | 1 | 100.00% | 0 | 0 | 0 | 0 | 0/0/0 | —/—/— | — | —/— |
| SD15 | B2 | 1 | 1 | 100.00% | 0 | 0 | 0 | 0 | 0/0/0 | —/—/— | — | —/— |
| VQDM | A1 | 1 | 1 | 100.00% | 0 | 0 | 0 | 0 | None/None/None | —/—/— | — | —/— |
| VQDM | A3 | 1 | 1 | 100.00% | 0 | 0 | 0 | 0 | None/None/None | —/—/— | — | —/— |
| VQDM | B0 | 1 | 1 | 100.00% | 0 | 0 | 0 | 0 | 0/0/0 | —/—/— | — | —/— |
| VQDM | B2 | 1 | 1 | 100.00% | 0 | 0 | 0 | 0 | 0/0/0 | —/—/— | — | —/— |
| Wukong | A1 | 1 | 1 | 100.00% | 0 | 0 | 0 | 0 | None/None/None | —/—/— | — | —/— |
| Wukong | A3 | 1 | 1 | 100.00% | 0 | 0 | 0 | 0 | None/None/None | —/—/— | — | —/— |
| Wukong | B0 | 1 | 1 | 100.00% | 0 | 0 | 0 | 0 | 0/0/0 | —/—/— | — | —/— |
| Wukong | B2 | 1 | 1 | 100.00% | 0 | 0 | 0 | 0 | 0/0/0 | —/—/— | — | —/— |
| flux_1_dev | A1 | 25 | 15 | 60.00% | 1 | 0 | 0 | 10 | None/None/None | —/—/— | — | —/— |
| flux_1_dev | A3 | 25 | 14 | 56.00% | 3 | 0 | 0 | 11 | None/None/None | —/—/— | — | —/— |
| flux_1_dev | B0 | 25 | 16 | 64.00% | 0 | 1 | 0 | 9 | 2/2/13 | 0.500/0.133/0.210 | 0.067 | 0.043/0.048 |
| flux_1_dev | B2 | 25 | 16 | 64.00% | 0 | 1 | 0 | 9 | 2/2/13 | 0.500/0.133/0.210 | 0.067 | 0.043/0.048 |
| real | A1 | 150 | 90 | 60.00% | 1 | 1 | 1 | 58 | None/None/None | —/—/— | — | —/— |
| real | A3 | 150 | 98 | 65.33% | 3 | 0 | 2 | 49 | None/None/None | —/—/— | — | —/— |
| real | B0 | 150 | 89 | 59.33% | 7 | 6 | 5 | 51 | 24/4/56 | 0.857/0.300/0.444 | 0.275 | 0.192/0.183 |
| real | B2 | 150 | 89 | 59.33% | 7 | 6 | 5 | 51 | 24/4/56 | 0.857/0.300/0.444 | 0.275 | 0.192/0.183 |
| sd_3_5_large | A1 | 25 | 24 | 96.00% | 1 | 0 | 0 | 1 | None/None/None | —/—/— | — | —/— |
| sd_3_5_large | A3 | 25 | 24 | 96.00% | 1 | 0 | 0 | 1 | None/None/None | —/—/— | — | —/— |
| sd_3_5_large | B0 | 25 | 22 | 88.00% | 2 | 1 | 0 | 3 | 2/2/13 | 0.500/0.133/0.210 | 0.067 | 0.041/0.010 |
| sd_3_5_large | B2 | 25 | 22 | 88.00% | 2 | 1 | 0 | 3 | 2/2/13 | 0.500/0.133/0.210 | 0.067 | 0.041/0.010 |


### 按编辑方式

| 分层 | 组 | N | formal正确 | formal Acc | 弃权 | SF | RealFP | FakeMiss | 深判局部TP/FP/FN | 局部P/R/F1 | loc_hit | bbox/mask IoU |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---|
| EditBench_request_edit | A1 | 20 | 16 | 80.00% | 2 | 0 | 0 | 4 | None/None/None | —/—/— | — | —/— |
| EditBench_request_edit | A3 | 20 | 16 | 80.00% | 2 | 0 | 0 | 4 | None/None/None | —/—/— | — | —/— |
| EditBench_request_edit | B0 | 20 | 17 | 85.00% | 1 | 0 | 0 | 3 | 9/0/11 | 1.000/0.450/0.621 | 0.400 | 0.338/0.326 |
| EditBench_request_edit | B2 | 20 | 17 | 85.00% | 1 | 0 | 0 | 3 | 9/0/11 | 1.000/0.450/0.621 | 0.400 | 0.338/0.326 |
| copy_move:光照 | A1 | 3 | 2 | 66.67% | 0 | 0 | 0 | 1 | None/None/None | —/—/— | — | —/— |
| copy_move:光照 | A3 | 3 | 2 | 66.67% | 0 | 0 | 0 | 1 | None/None/None | —/—/— | — | —/— |
| copy_move:光照 | B0 | 3 | 2 | 66.67% | 1 | 0 | 0 | 1 | 2/0/1 | 1.000/0.667/0.800 | 0.667 | 0.627/0.514 |
| copy_move:光照 | B2 | 3 | 2 | 66.67% | 1 | 0 | 0 | 1 | 2/0/1 | 1.000/0.667/0.800 | 0.667 | 0.627/0.514 |
| copy_move:复合变换 | A1 | 2 | 0 | 0.00% | 0 | 0 | 0 | 2 | None/None/None | —/—/— | — | —/— |
| copy_move:复合变换 | A3 | 2 | 0 | 0.00% | 0 | 0 | 0 | 2 | None/None/None | —/—/— | — | —/— |
| copy_move:复合变换 | B0 | 2 | 1 | 50.00% | 0 | 0 | 0 | 1 | 1/0/1 | 1.000/0.500/0.667 | 0.500 | 0.408/0.303 |
| copy_move:复合变换 | B2 | 2 | 1 | 50.00% | 0 | 0 | 0 | 1 | 1/0/1 | 1.000/0.500/0.667 | 0.500 | 0.408/0.303 |
| copy_move:平移 | A1 | 1 | 0 | 0.00% | 0 | 0 | 0 | 1 | None/None/None | —/—/— | — | —/— |
| copy_move:平移 | A3 | 1 | 1 | 100.00% | 0 | 0 | 0 | 0 | None/None/None | —/—/— | — | —/— |
| copy_move:平移 | B0 | 1 | 1 | 100.00% | 0 | 0 | 0 | 0 | 1/0/0 | 1.000/1.000/1.000 | 1.000 | 0.542/0.618 |
| copy_move:平移 | B2 | 1 | 1 | 100.00% | 0 | 0 | 0 | 0 | 1/0/0 | 1.000/1.000/1.000 | 1.000 | 0.542/0.618 |
| copy_move:旋转 | A1 | 2 | 0 | 0.00% | 0 | 0 | 0 | 2 | None/None/None | —/—/— | — | —/— |
| copy_move:旋转 | A3 | 2 | 0 | 0.00% | 0 | 0 | 0 | 2 | None/None/None | —/—/— | — | —/— |
| copy_move:旋转 | B0 | 2 | 1 | 50.00% | 0 | 0 | 0 | 1 | 1/0/1 | 1.000/0.500/0.667 | 0.500 | 0.426/0.399 |
| copy_move:旋转 | B2 | 2 | 1 | 50.00% | 0 | 0 | 0 | 1 | 1/0/1 | 1.000/0.500/0.667 | 0.500 | 0.426/0.399 |
| copy_move:缩放 | A1 | 1 | 0 | 0.00% | 0 | 0 | 0 | 1 | None/None/None | —/—/— | — | —/— |
| copy_move:缩放 | A3 | 1 | 0 | 0.00% | 0 | 0 | 0 | 1 | None/None/None | —/—/— | — | —/— |
| copy_move:缩放 | B0 | 1 | 0 | 0.00% | 0 | 0 | 0 | 1 | 0/0/1 | —/0.000/— | 0.000 | 0.000/0.000 |
| copy_move:缩放 | B2 | 1 | 0 | 0.00% | 0 | 0 | 0 | 1 | 0/0/1 | —/0.000/— | 0.000 | 0.000/0.000 |
| copy_move:自由变形 | A1 | 1 | 0 | 0.00% | 0 | 0 | 0 | 1 | None/None/None | —/—/— | — | —/— |
| copy_move:自由变形 | A3 | 1 | 0 | 0.00% | 0 | 0 | 0 | 1 | None/None/None | —/—/— | — | —/— |
| copy_move:自由变形 | B0 | 1 | 0 | 0.00% | 0 | 0 | 0 | 1 | 0/0/1 | —/0.000/— | 0.000 | 0.000/0.000 |
| copy_move:自由变形 | B2 | 1 | 0 | 0.00% | 0 | 0 | 0 | 1 | 0/0/1 | —/0.000/— | 0.000 | 0.000/0.000 |
| document_edit | A1 | 12 | 0 | 0.00% | 1 | 0 | 0 | 12 | None/None/None | —/—/— | — | —/— |
| document_edit | A3 | 12 | 3 | 25.00% | 0 | 0 | 0 | 9 | None/None/None | —/—/— | — | —/— |
| document_edit | B0 | 12 | 3 | 25.00% | 0 | 0 | 0 | 9 | 3/0/9 | 1.000/0.250/0.400 | 0.167 | 0.116/0.116 |
| document_edit | B2 | 12 | 3 | 25.00% | 0 | 0 | 0 | 9 | 3/0/9 | 1.000/0.250/0.400 | 0.167 | 0.116/0.116 |
| document_text_tamper | A1 | 10 | 0 | 0.00% | 0 | 0 | 0 | 10 | None/None/None | —/—/— | — | —/— |
| document_text_tamper | A3 | 10 | 0 | 0.00% | 0 | 0 | 0 | 10 | None/None/None | —/—/— | — | —/— |
| document_text_tamper | B0 | 10 | 1 | 10.00% | 1 | 0 | 0 | 9 | 1/0/9 | 1.000/0.100/0.182 | 0.000 | 0.003/0.062 |
| document_text_tamper | B2 | 10 | 1 | 10.00% | 1 | 0 | 0 | 9 | 1/0/9 | 1.000/0.100/0.182 | 0.000 | 0.003/0.062 |
| face_attribute_edit | A1 | 10 | 2 | 20.00% | 0 | 0 | 0 | 8 | None/None/None | —/—/— | — | —/— |
| face_attribute_edit | A3 | 10 | 2 | 20.00% | 0 | 0 | 0 | 8 | None/None/None | —/—/— | — | —/— |
| face_attribute_edit | B0 | 10 | 1 | 10.00% | 0 | 0 | 0 | 9 | 1/0/9 | 1.000/0.100/0.182 | 0.100 | 0.082/0.069 |
| face_attribute_edit | B2 | 10 | 1 | 10.00% | 0 | 0 | 0 | 9 | 1/0/9 | 1.000/0.100/0.182 | 0.100 | 0.082/0.069 |
| face_diffusion_edit | A1 | 8 | 0 | 0.00% | 0 | 0 | 0 | 8 | None/None/None | —/—/— | — | —/— |
| face_diffusion_edit | A3 | 8 | 0 | 0.00% | 1 | 0 | 0 | 8 | None/None/None | —/—/— | — | —/— |
| face_diffusion_edit | B0 | 8 | 0 | 0.00% | 1 | 1 | 0 | 8 | 0/0/8 | —/0.000/— | 0.000 | 0.000/0.000 |
| face_diffusion_edit | B2 | 8 | 0 | 0.00% | 1 | 1 | 0 | 8 | 0/0/8 | —/0.000/— | 0.000 | 0.000/0.000 |
| face_forgery | A1 | 10 | 3 | 30.00% | 0 | 0 | 0 | 7 | None/None/None | —/—/— | — | —/— |
| face_forgery | A3 | 10 | 8 | 80.00% | 0 | 0 | 0 | 2 | None/None/None | —/—/— | — | —/— |
| face_forgery | B0 | 10 | 5 | 50.00% | 1 | 1 | 0 | 5 | 5/0/5 | 1.000/0.500/0.667 | 0.500 | 0.267/0.268 |
| face_forgery | B2 | 10 | 5 | 50.00% | 1 | 1 | 0 | 5 | 5/0/5 | 1.000/0.500/0.667 | 0.500 | 0.267/0.268 |
| flux_fill | A1 | 18 | 10 | 55.56% | 1 | 0 | 0 | 8 | None/None/None | —/—/— | — | —/— |
| flux_fill | A3 | 18 | 10 | 55.56% | 2 | 0 | 0 | 8 | None/None/None | —/—/— | — | —/— |
| flux_fill | B0 | 18 | 10 | 55.56% | 2 | 0 | 0 | 8 | 4/0/14 | 1.000/0.222/0.364 | 0.111 | 0.070/0.048 |
| flux_fill | B2 | 18 | 10 | 55.56% | 2 | 0 | 0 | 8 | 4/0/14 | 1.000/0.222/0.364 | 0.111 | 0.070/0.048 |
| none | A1 | 120 | 106 | 88.33% | 2 | 1 | 1 | 12 | None/None/None | —/—/— | — | —/— |
| none | A3 | 120 | 103 | 85.83% | 3 | 0 | 2 | 14 | None/None/None | —/—/— | — | —/— |
| none | B0 | 120 | 97 | 80.83% | 5 | 3 | 5 | 13 | 0/11/0 | 0.000/—/— | — | —/— |
| none | B2 | 120 | 97 | 80.83% | 5 | 3 | 5 | 13 | 0/11/0 | 0.000/—/— | — | —/— |
| sdxl_inpaint | A1 | 17 | 17 | 100.00% | 0 | 0 | 0 | 0 | None/None/None | —/—/— | — | —/— |
| sdxl_inpaint | A3 | 17 | 17 | 100.00% | 0 | 0 | 0 | 0 | None/None/None | —/—/— | — | —/— |
| sdxl_inpaint | B0 | 17 | 15 | 88.24% | 0 | 2 | 0 | 2 | 1/0/16 | 1.000/0.059/0.111 | 0.059 | 0.036/0.036 |
| sdxl_inpaint | B2 | 17 | 15 | 88.24% | 0 | 2 | 0 | 2 | 1/0/16 | 1.000/0.059/0.111 | 0.059 | 0.036/0.036 |
| splicing | A1 | 10 | 8 | 80.00% | 0 | 0 | 0 | 2 | None/None/None | —/—/— | — | —/— |
| splicing | A3 | 10 | 8 | 80.00% | 0 | 0 | 0 | 2 | None/None/None | —/—/— | — | —/— |
| splicing | B0 | 10 | 7 | 70.00% | 1 | 1 | 0 | 3 | 4/0/6 | 1.000/0.400/0.571 | 0.400 | 0.248/0.219 |
| splicing | B2 | 10 | 7 | 70.00% | 1 | 1 | 0 | 3 | 4/0/6 | 1.000/0.400/0.571 | 0.400 | 0.248/0.219 |
| splicing_camera2 | A1 | 5 | 4 | 80.00% | 0 | 0 | 0 | 1 | None/None/None | —/—/— | — | —/— |
| splicing_camera2 | A3 | 5 | 4 | 80.00% | 1 | 0 | 0 | 1 | None/None/None | —/—/— | — | —/— |
| splicing_camera2 | B0 | 5 | 4 | 80.00% | 0 | 0 | 0 | 1 | 4/0/1 | 1.000/0.800/0.889 | 0.800 | 0.649/0.576 |
| splicing_camera2 | B2 | 5 | 4 | 80.00% | 0 | 0 | 0 | 1 | 4/0/1 | 1.000/0.800/0.889 | 0.800 | 0.649/0.576 |


### BG-01 真实运行核对

- state notes checked: 1425, stale: 0, expert remaining stale: 0, model stale: 0, budget label stale: 0, exhausted action stale: 0
- by group: {'A1': {'n_notes': 429, 'stale_notes': 0, 'expert_budget_stale': 0, 'model_budget_stale': 0, 'budget_label_stale': 0, 'exhausted_action_stale': 0, 'sessions_checked': 260, 'sessions_with_stale': 0}, 'A3': {'n_notes': 426, 'stale_notes': 0, 'expert_budget_stale': 0, 'model_budget_stale': 0, 'budget_label_stale': 0, 'exhausted_action_stale': 0, 'sessions_checked': 260, 'sessions_with_stale': 0}, 'B0B2': {'n_notes': 570, 'stale_notes': 0, 'expert_budget_stale': 0, 'model_budget_stale': 0, 'budget_label_stale': 0, 'exhausted_action_stale': 0, 'sessions_checked': 260, 'sessions_with_stale': 0}}


### 历史140参考

| 项 | data |
|---|---|
| 140_A0 | {'n': 136, 'formal_correct': 98, 'formal_accuracy': 0.7206, 'raw_correct': 98, 'raw_accuracy': 0.7206, 'abstain': 2, 'system_failure': 3, 'real_fp': 4, 'local_correct': 0, 'local_accuracy': 0.0, 'local_precision': None, 'local_recall': 0.0, 'local_f1': None, 'local_tp': 0, 'local_fp': 0, 'local_fn': 64, 'local_tn': 0, 'local_abstain_rate': 0.0, 'loc_hit_n': 0, 'loc_hit_rate': 0.0, 'loc_bbox_iou_mean': 0.0, 'loc_mask_iou_mean': 0.0, 'both_correct': 0} |
| 140_A1 | {'n': 136, 'formal_correct': 98, 'formal_accuracy': 0.7206, 'raw_correct': 102, 'raw_accuracy': 0.75, 'abstain': 1, 'system_failure': 6, 'real_fp': 3, 'local_correct': 0, 'local_accuracy': 0.0, 'local_precision': None, 'local_recall': 0.0, 'local_f1': None, 'local_tp': 0, 'local_fp': 0, 'local_fn': 64, 'local_tn': 0, 'local_abstain_rate': 0.0, 'loc_hit_n': 0, 'loc_hit_rate': 0.0, 'loc_bbox_iou_mean': 0.0, 'loc_mask_iou_mean': 0.0, 'both_correct': 0} |
| 140_A2 | {'n': 136, 'formal_correct': 93, 'formal_accuracy': 0.6838, 'raw_correct': 94, 'raw_accuracy': 0.6912, 'abstain': 3, 'system_failure': 3, 'real_fp': 2, 'local_correct': 0, 'local_accuracy': 0.0, 'local_precision': None, 'local_recall': 0.0, 'local_f1': None, 'local_tp': 0, 'local_fp': 0, 'local_fn': 64, 'local_tn': 0, 'local_abstain_rate': 0.0, 'loc_hit_n': 0, 'loc_hit_rate': 0.0, 'loc_bbox_iou_mean': 0.0, 'loc_mask_iou_mean': 0.0, 'both_correct': 0} |
| 140_A3 | {'n': 136, 'formal_correct': 95, 'formal_accuracy': 0.6985, 'raw_correct': 95, 'raw_accuracy': 0.6985, 'abstain': 6, 'system_failure': 1, 'real_fp': 2, 'fake_correct': None} |
| 140_B0 | {'n': 136, 'formal_correct': 94, 'formal_accuracy': 0.6912, 'raw_correct': 94, 'raw_accuracy': 0.6912, 'abstain': 7, 'system_failure': 0, 'real_fp': 3, 'local_correct': 72, 'local_accuracy': 0.5294, 'local_precision': 0.8214, 'local_recall': 0.3594, 'local_f1': 0.5, 'local_tp': 23, 'local_fp': 5, 'local_fn': 41, 'local_tn': 49, 'local_abstain_rate': 0.1912, 'loc_hit_n': 20, 'loc_hit_rate': 0.3125, 'loc_bbox_iou_mean': 0.2243, 'loc_mask_iou_mean': 0.1946, 'both_correct': 67} |
| 140_B1 | {'n': 136, 'formal_correct': 85, 'formal_accuracy': 0.625, 'raw_correct': 89, 'raw_accuracy': 0.6544, 'abstain': 11, 'system_failure': 8, 'real_fp': 5, 'local_correct': 67, 'local_accuracy': 0.4926, 'local_precision': 0.7273, 'local_recall': 0.375, 'local_f1': 0.4949, 'local_tp': 24, 'local_fp': 9, 'local_fn': 40, 'local_tn': 43, 'local_abstain_rate': 0.2059, 'loc_hit_n': 22, 'loc_hit_rate': 0.3438, 'loc_bbox_iou_mean': 0.2487, 'loc_mask_iou_mean': 0.2154, 'both_correct': 60} |
| 140_B2 | {'n': 136, 'formal_correct': 91, 'formal_accuracy': 0.6691, 'raw_correct': 94, 'raw_accuracy': 0.6912, 'abstain': 11, 'system_failure': 3, 'real_fp': 4, 'local_correct': 78, 'local_accuracy': 0.5735, 'local_precision': 0.8438, 'local_recall': 0.4219, 'local_f1': 0.5625, 'local_tp': 27, 'local_fp': 5, 'local_fn': 37, 'local_tn': 51, 'local_abstain_rate': 0.1985, 'loc_hit_n': 25, 'loc_hit_rate': 0.3906, 'loc_bbox_iou_mean': 0.276, 'loc_mask_iou_mean': 0.2362, 'both_correct': 74} |
