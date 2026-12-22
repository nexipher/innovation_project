# §14.173 新增30图六组独立评测与完整80图横向对照报告（2026-12-22）

- 分支：`codex/deep-investigation-audit`，未合并 main。复用 §14.171 Pilot50 与 §14.172 CAT-Net 结果，不重复推理原50图；新30图按统一标准输入执行六组 A PROBE → B TruFor → C PIM → F CAT-Net → D Agent 快判 → E Agent 深判。
- 本轮只做评测与分析，未接入新专家、未修改鉴伪策略/提示词/控制器/专家阈值/模型权重、未 SFT、未运行260/2000图、未合并 main。
- 完整80：主指标76张（Real 25 / Fake 51；局部 Tampered 46 / Not tampered 30）、CORD 4张仅观察；R25/G5/T41/E5。

## 1. 统一评测输入规范与超大图 OOM 修复

- 处理顺序：原始数据集图片 → 仅超限图片等比例缩放 → JPEG-q95 → 标准评测输入 → 所有专家与 MLLM；所有模型复用同一份标准输入，不再为 TruFor/CAT-Net 单独缩放。
- 参数：最大长边 2048；最大像素 2,359,296（2048×1152）；`scale=min(1, 2048/max(W,H), sqrt(2359296/(W*H)))`；仅缩小不放大；LANCZOS；JPEG quality=95、subsampling=2；超限图 GT 掩码最近邻同步缩放并保持二值 0/255 与 mask_kind。
- 可复用模块：`utils/standard_eval_input.py`（`standard_size`、`standardize_image_bytes`、`standardize_mask`、`resolve_diffusion_member`、`validate_standard_jpeg`、`sample_id_from_bytes`=SHA-256前20位）；重建脚本 `scripts/rebuild_eval30_standardized_14173.py`。后续260/2000图直接沿用。
- eval30 标准化：30张中确认 **14 张超限**、16 张未超限。超限图从 AIForge-Doc-v2.0.2.zip / FFHQ-FM test_jpg.zip 等原始档案按 `source_file/source_id` 重新读取，只缩放后编码一次 JPEG-q95（避免对已有 q95 二次压缩）；未超限16张直接复用原 JPEG 字节完全一致。标准化数据在 `dataset/eval30_standardized/`，原 `dataset/eval30/` 和旧运行结果保留。
- sample_id 映射：14张重缩放获得新 SHA-256 前20位 sample_id；16张未变保持原 ID；映射与缩放前后尺寸/掩码面积见 `dataset/eval30_standardized/standardization_manifest.csv`、`standardization_map.json`、实验目录 `manifests/standardization_map.json`。
- **OOM 修复**：首轮 B TruFor 批次在 6000×4000/6144×4096/5667×4534/4212×3649 等超大图上 CUDA OOM（4/15缺失导致整个批次异常无记录）；统一标准输入后所有图像长边≤2048、总像素≤2,359,296（新30实际最大长边1904、最大像素2,359,158）。预验证4张映射样本（f67a…→9e3ab…、e362…→1a4ee…、0807…→c5f20…、aca…→46335…）TruFor 4/4、CAT-Net 4/4 通过，峰值/耗时见本节下表。
- **批量异常处理**：未修改 TruFor/CAT-Net 官方模型/推理接口/阈值/鉴伪逻辑；通过统一预处理避免单图超限。现有批量协议：TruFor adapter 对批量中缺失 npz 抛 `TruForCUDAOutOfMemory`/RuntimeError；单专家 runner 已支持按 sample_id 续跑和成功样本的 `records.jsonl` 逐条落盘、每批失败记录 `failures.json`/`batch_error.json`；CAT-Net 逐图持久化 records/maps，重启自动跳过已完成 sample_id；缓存按图像哈希/输入文件匹配，标准输入哈希与缩放前不同，不复用旧缓存。
- 14张重缩放样本逐图记录（旧 sample_id → 新 sample_id；尺寸；缩放；掩码面积保持）：
| 旧→新 sample_id | 数据集 | source_id | 原始→标准尺寸 | scale | GT掩码像素/面积比前→后 |
|---|---|---|---|---|---|
| 0807d738da1ef524d098→c5f20f1171d3afa380fa | FFHQ-FM-GAN | ffhq/24564 | 6000×4000 → 1881×1254 | 0.3135 | 1219639→119888（0.0508→0.0508） |
| a43fdb61d60f33b5fe9f→18fcfac2160b17ed493b | AIForge-Doc-v2 | doc/xfund_00720 | 2480×3508 → 1291×1827 | 0.5208 | 560→144（0.0001→0.0001） |
| aca5867711c1dec32640→46335ce8308880218dd4 | FFHQ-FM-GAN | ffhq/3108 | 4212×3649 → 1649×1430 | 0.3918 | 3091363→474279（0.2011→0.2011） |
| e362d5d8d331a83013e3→1a4ee05b9cc22fbf8fff | FFHQ-FM-GAN | ffhq/41624 | 6144×4096 → 1881×1254 | 0.3062 | 1218823→114215（0.0484→0.0484） |
| f67a1fc2ee27715f9f9e→9e3ab58244bd73a87b74 | FFHQ-FM-GAN | ffhq/52465 | 5667×4534 → 1717×1374 | 0.3030 | — |
| a73698a76310ecbdbf9c→a91357475026afe0e455 | AIForge-Doc-v2 | doc/xfund_00720 | 2480×3508 → 1291×1827 | 0.5208 | — |
| 6deb96b199114f169385→e080ddef06c0fe14d121 | AIForge-Doc-v2 | doc/xfund_00011 | 2480×3508 → 1291×1827 | 0.5208 | — |
| 6b5f716f0f8469e5b9a8→6fcecabaa185200b3473 | FFHQ-FM-GAN | ffhq/11023 | 2586×3892 → 1252×1884 | 0.4842 | — |
| 06c381c972dc8ad6b199→784c2b3d6420bf6a386a | FFHQ-FM-GAN | ffhq/9442 | 1458×1657 → 1441×1637 | 0.9882 | 1320093→1289081（0.5464→0.5465） |
| 4ddad265038c40e53e1a→5756d305c231a1ebd53b | FFHQ-FM-GAN | ffhq/6143 | 2438×3302 → 1320×1787 | 0.5414 | — |
| 0820429bb41b77ca91d4→d168df28f01ea874bfac | FFHQ-FM-GAN | ffhq/17689 | 4928×3280 → 1882×1253 | 0.3820 | — |
| a5c194ff51080bf0c0c5→aee3ab1c4f96ea266021 | FFHQ-FM-GAN | ffhq/37208 | 4294×2794 → 1904×1239 | 0.4435 | — |
| a0ff29a41d3dca78d2d9→26d2a7d1e34b48afe9fc | FFHQ-FM-GAN | ffhq/39674 | 2336×3504 → 1254×1881 | 0.5369 | 1618180→466336（0.1977→0.1977） |
| 95fa4e4facc825f7c7f7→93dbae41f4867c44aeab | AIForge-Doc-v2 | doc/xfund_00011 | 2480×3508 → 1291×1827 | 0.5208 | 7011→1869（0.0008→0.0008） |

- 预验证4张实际标准分辨率/耗时/显存：
| 模型 | sample_id | 标准分辨率(W×H) | 实测耗时/显存 |
|---|---|---|---|
| TruFor | 9e3ab58244bd73a87b74 | 1717×1374 | batch 10.39s / mean 2.596s/img; decision Not tampered |
| TruFor | 1a4ee05b9cc22fbf8fff | 1881×1254 | batch N/As / mean 2.596s/img; decision Not tampered |
| TruFor | c5f20f1171d3afa380fa | 1881×1254 | batch N/As / mean 2.596s/img; decision Not tampered |
| TruFor | 46335ce8308880218dd4 | 1649×1430 | batch N/As / mean 2.596s/img; decision Tampered |
| CAT-Net | c5f20f1171d3afa380fa | 1881×1254 | infer 0.103s / total 0.493s; alloc 2231.6MB |
| CAT-Net | 46335ce8308880218dd4 | 1649×1430 | infer 2.031s / total 2.411s; alloc 27364.5MB |
| CAT-Net | 1a4ee05b9cc22fbf8fff | 1881×1254 | infer 2.022s / total 2.435s; alloc 27364.3MB |
| CAT-Net | 9e3ab58244bd73a87b74 | 1717×1374 | infer 2.139s / total 2.560s; alloc 27345.5MB |

- 预验证结果：
| 模型 | n | 批次总耗时s | 模型加载s | per-image均值s | nvidia-smi峰值MB | 成功 |
|---|---|---|---|---|---|---|
| TruFor | 4 | 12.26 | N/A | 2.596 | 7618 | 4/4 |
| CAT-Net | 4 | 9.51 | 1.58 | 逐图0.49–2.56（见 records） | 27138 | 4/4 |

- 预验证4张实际标准分辨率/峰值显存/耗时详见 `preflight/{trufor_4,catnet_4}/records.json`、`run_meta.json`；正式评测复用其 records/cache。

## 2. 总体真假判断（原50 / 新30 / 完整80）

| 队列 | 组 | n | 正确 | 错误 | 主动弃权 | 系统失败 | Acc | 非弃权Acc | Fake召回 | Fake检出 | Fake漏检(含弃权) | Real正确率 | Real FP | Fake P | Fake F1 | BA |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| original50 | A | 46 | 19 | 27 | 0 | 0 | 41.3% | 41.3% | 25.0% | 9 | 27 | 100.0% | 0 | 1.000 | 0.400 | 0.625 |
| original50 | always_fake | 46 | 36 |  |  |  | 78.3% | N/A | N/A | 36 |  | N/A | 10 | 0.783 | 0.878 | 0.500 |
| original50 | D | 46 | 26 | 17 | 3 | 0 | 56.5% | 60.5% | 44.4% | 16 | 20 | 100.0% | 0 | 1.000 | 0.615 | 0.722 |
| original50 | always_fake | 46 | 36 |  |  |  | 78.3% | N/A | N/A | 36 |  | N/A | 10 | 0.783 | 0.878 | 0.500 |
| original50 | E | 46 | 23 | 18 | 5 | 0 | 50.0% | 56.1% | 38.9% | 14 | 22 | 90.0% | 0 | 1.000 | 0.560 | 0.644 |
| original50 | always_fake | 46 | 36 |  |  |  | 78.3% | N/A | N/A | 36 |  | N/A | 10 | 0.783 | 0.878 | 0.500 |
| extension30 | A | 30 | 16 | 14 | 0 | 0 | 53.3% | 53.3% | 6.7% | 1 | 14 | 100.0% | 0 | 1.000 | 0.125 | 0.533 |
| extension30 | always_fake | 30 | 15 |  |  |  | 50.0% | N/A | N/A | 15 |  | N/A | 15 | 0.500 | 0.667 | 0.500 |
| extension30 | D | 30 | 17 | 12 | 1 | 0 | 56.7% | 58.6% | 20.0% | 3 | 12 | 93.3% | 0 | 1.000 | 0.333 | 0.567 |
| extension30 | always_fake | 30 | 15 |  |  |  | 50.0% | N/A | N/A | 15 |  | N/A | 15 | 0.500 | 0.667 | 0.500 |
| extension30 | E | 30 | 16 | 12 | 2 | 0 | 53.3% | 57.1% | 13.3% | 2 | 13 | 93.3% | 0 | 1.000 | 0.235 | 0.533 |
| extension30 | always_fake | 30 | 15 |  |  |  | 50.0% | N/A | N/A | 15 |  | N/A | 15 | 0.500 | 0.667 | 0.500 |
| full80 | A | 76 | 35 | 41 | 0 | 0 | 46.1% | 46.1% | 19.6% | 10 | 41 | 100.0% | 0 | 1.000 | 0.328 | 0.598 |
| full80 | always_fake | 76 | 51 |  |  |  | 67.1% | N/A | N/A | 51 |  | N/A | 25 | 0.671 | 0.803 | 0.500 |
| full80 | D | 76 | 43 | 29 | 4 | 0 | 56.6% | 59.7% | 37.2% | 19 | 32 | 96.0% | 0 | 1.000 | 0.543 | 0.666 |
| full80 | always_fake | 76 | 51 |  |  |  | 67.1% | N/A | N/A | 51 |  | N/A | 25 | 0.671 | 0.803 | 0.500 |
| full80 | E | 76 | 39 | 30 | 7 | 0 | 51.3% | 56.5% | 31.4% | 16 | 35 | 92.0% | 0 | 1.000 | 0.478 | 0.617 |
| full80 | always_fake | 76 | 51 |  |  |  | 67.1% | N/A | N/A | 51 |  | N/A | 25 | 0.671 | 0.803 | 0.500 |

- 注：always_fake 行在该表中无 abstain/error，作为基线；Accuracy=正确/n（弃权留分母），非弃权Acc=正确/(正确+错误)，Fake Recall=TP/全部Fake，Real正确率=TN/全部Real，BA=(Recall+TNR)/2，Precision行在 TP+FP 口径。
- 按数据集/任务类型/RGTE 的总体结果见 `analysis80/overall_metrics_by_subset.csv`；关键行摘要如下。

## 3. 局部编辑判断与定位

### 3.1 B TruFor 官方决策 vs E 深判最终 local_manipulation

| 队列 | 组 | n | 编辑/未编辑 | 正确 | 错误 | 主动弃权 | Acc | P | R | F1 | 编辑检出 | 未编辑FP | 编辑弃权 | 未编辑弃权 | 总体&局部同对 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| original50 | B | 46 | 31 | 15 | 27 | 19 | 0 | 58.7% | 0.875 | 0.452 | 0.596 | 14 | 2 | 0 | 0 |  |
| original50 | E | 46 | 31 | 15 | 21 | 15 | 10 | 45.6% | 1.000 | 0.258 | 0.410 | 8 | 0 | 8 | 2 | 18 |
| extension30 | B | 30 | 15 | 15 | 19 | 11 | 0 | 63.3% | 0.700 | 0.467 | 0.560 | 7 | 3 | 0 | 0 |  |
| extension30 | E | 30 | 15 | 15 | 15 | 10 | 5 | 50.0% | 1.000 | 0.067 | 0.125 | 1 | 0 | 4 | 1 | 15 |
| full80 | B | 76 | 46 | 30 | 46 | 30 | 0 | 60.5% | 0.808 | 0.457 | 0.583 | 21 | 5 | 0 | 0 |  |
| full80 | E | 76 | 46 | 30 | 36 | 25 | 15 | 47.4% | 1.000 | 0.196 | 0.327 | 9 | 0 | 12 | 3 | 33 |

### 3.2 局部专家响应图/定位（TruFor/PIM/CAT-Net，阈值0.5；无图级分数不构造分类）

| 队列 | 方法 | 编辑n | 未编辑n | 编辑hit | 像素IoU macro | 像素F1 macro | 像素IoU micro | 像素F1 micro | bbox IoU | 未编辑any-high | 未编辑高响应面积 | 未编辑峰值均值 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| original50 | TruFor | 31 | 15 | 21/31 (67.7%) | 0.339 | 0.399 | 0.337 | 0.504 | 0.377 | 15/15 (100.0%) | 4.0% | 0.900 |
| original50 | PIM | 31 | 15 | 21/31 (67.7%) | 0.217 | 0.284 | 0.261 | 0.414 | 0.350 | 15/15 (100.0%) | 6.8% | 0.873 |
| original50 | CAT-Net | 31 | 15 | 10/31 (32.3%) | 0.224 | 0.242 | 0.183 | 0.310 | 0.637 | 5/15 (33.3%) | 0.4% | 0.341 |
| extension30 | TruFor | 15 | 15 | 9/15 (60.0%) | 0.316 | 0.414 | 0.343 | 0.510 | 0.281 | 15/15 (100.0%) | 7.9% | 0.958 |
| extension30 | PIM | 15 | 15 | 9/15 (60.0%) | 0.254 | 0.326 | 0.347 | 0.516 | 0.218 | 15/15 (100.0%) | 17.2% | 0.908 |
| extension30 | CAT-Net | 15 | 15 | 1/15 (6.7%) | 0.124 | 0.147 | 0.020 | 0.039 | 0.040 | 7/15 (46.7%) | 0.6% | 0.525 |
| full80 | TruFor | 46 | 30 | 30/46 (65.2%) | 0.332 | 0.404 | 0.341 | 0.508 | 0.346 | 30/30 (100.0%) | 5.9% | 0.929 |
| full80 | PIM | 46 | 30 | 30/46 (65.2%) | 0.229 | 0.297 | 0.313 | 0.476 | 0.307 | 30/30 (100.0%) | 12.0% | 0.891 |
| full80 | CAT-Net | 46 | 30 | 11/46 (23.9%) | 0.191 | 0.211 | 0.099 | 0.179 | 0.461 | 12/30 (40.0%) | 0.5% | 0.433 |

### 3.3 阈值敏感性（0.5/0.75/0.9）

| 队列 | 方法 | 阈值 | 编辑hit | macro IoU | macro F1 | 编辑漏检hit | 编辑无高响应 | 未编辑any-high | 未编辑高响应面积 | 未编辑峰值均值 |
|---|---|---|---|---|---|---|---|---|---|---|
| original50 | TruFor | 0.5 | 21/31 (67.7%) | 0.339 | 0.399 | 10/31 | 0/31 | 15/15 | 4.0% | 0.900 |
| original50 | TruFor | 0.75 | 18/31 (58.1%) | 0.304 | 0.351 | 13/31 | 2/31 | 13/15 | 1.5% | 0.900 |
| original50 | TruFor | 0.9 | 15/31 (48.4%) | 0.267 | 0.309 | 16/31 | 8/31 | 8/15 | 0.4% | 0.900 |
| original50 | PIM | 0.5 | 21/31 (67.7%) | 0.217 | 0.284 | 10/31 | 0/31 | 15/15 | 6.8% | 0.873 |
| original50 | PIM | 0.75 | 16/31 (51.6%) | 0.175 | 0.227 | 15/31 | 4/31 | 13/15 | 2.2% | 0.873 |
| original50 | PIM | 0.9 | 11/31 (35.5%) | 0.125 | 0.156 | 20/31 | 11/31 | 8/15 | 0.7% | 0.873 |
| original50 | CAT-Net | 0.5 | 10/31 (32.3%) | 0.224 | 0.242 | 21/31 | 19/31 | 5/15 | 0.4% | 0.341 |
| original50 | CAT-Net | 0.75 | 9/31 (29.0%) | 0.202 | 0.229 | 22/31 | 21/31 | 3/15 | 0.2% | 0.341 |
| original50 | CAT-Net | 0.9 | 9/31 (29.0%) | 0.144 | 0.175 | 22/31 | 21/31 | 1/15 | 0.0% | 0.341 |
| extension30 | TruFor | 0.5 | 9/15 (60.0%) | 0.316 | 0.414 | 6/15 | 0/15 | 15/15 | 7.9% | 0.958 |
| extension30 | TruFor | 0.75 | 10/15 (66.7%) | 0.263 | 0.340 | 5/15 | 0/15 | 15/15 | 3.7% | 0.958 |
| extension30 | TruFor | 0.9 | 8/15 (53.3%) | 0.242 | 0.314 | 7/15 | 2/15 | 13/15 | 1.3% | 0.958 |
| extension30 | PIM | 0.5 | 9/15 (60.0%) | 0.254 | 0.326 | 6/15 | 0/15 | 15/15 | 17.2% | 0.908 |
| extension30 | PIM | 0.75 | 7/15 (46.7%) | 0.224 | 0.268 | 8/15 | 0/15 | 14/15 | 7.2% | 0.908 |
| extension30 | PIM | 0.9 | 4/15 (26.7%) | 0.123 | 0.163 | 11/15 | 5/15 | 9/15 | 5.0% | 0.908 |
| extension30 | CAT-Net | 0.5 | 1/15 (6.7%) | 0.124 | 0.147 | 14/15 | 10/15 | 7/15 | 0.6% | 0.525 |
| extension30 | CAT-Net | 0.75 | 1/15 (6.7%) | 0.130 | 0.154 | 14/15 | 11/15 | 4/15 | 0.2% | 0.525 |
| extension30 | CAT-Net | 0.9 | 2/15 (13.3%) | 0.116 | 0.143 | 13/15 | 11/15 | 4/15 | 0.1% | 0.525 |
| full80 | TruFor | 0.5 | 30/46 (65.2%) | 0.332 | 0.404 | 16/46 | 0/46 | 30/30 | 5.9% | 0.929 |
| full80 | TruFor | 0.75 | 28/46 (60.9%) | 0.291 | 0.347 | 18/46 | 2/46 | 28/30 | 2.6% | 0.929 |
| full80 | TruFor | 0.9 | 23/46 (50.0%) | 0.259 | 0.311 | 23/46 | 10/46 | 21/30 | 0.8% | 0.929 |
| full80 | PIM | 0.5 | 30/46 (65.2%) | 0.229 | 0.297 | 16/46 | 0/46 | 30/30 | 12.0% | 0.891 |
| full80 | PIM | 0.75 | 23/46 (50.0%) | 0.191 | 0.241 | 23/46 | 4/46 | 27/30 | 4.7% | 0.891 |
| full80 | PIM | 0.9 | 15/46 (32.6%) | 0.124 | 0.158 | 31/46 | 16/46 | 17/30 | 2.8% | 0.891 |
| full80 | CAT-Net | 0.5 | 11/46 (23.9%) | 0.191 | 0.211 | 35/46 | 29/46 | 12/30 | 0.5% | 0.433 |
| full80 | CAT-Net | 0.75 | 10/46 (21.7%) | 0.179 | 0.205 | 36/46 | 32/46 | 7/30 | 0.2% | 0.433 |
| full80 | CAT-Net | 0.9 | 11/46 (23.9%) | 0.135 | 0.165 | 35/46 | 32/46 | 5/30 | 0.1% | 0.433 |

- E 深判 suspicious_regions 定位（全80编辑46）：hit=9/46（19.6%），非空率 19.6%，bbox/mask IoU 非空 0.752/0.627。

## 4. 分数据集、任务类型与真实性类别结果

### 4.1 全80按数据集总体（A/D/E）

| 数据集 | 组 | n | 正确 | Acc | Fake召回 | Real FP | 主动弃权 | F1 |
|---|---|---|---|---|---|---|---|---|
| AIForge-Doc-v2 | A | 12 | 6 | 50.0% | 0.0% | 0 | 0 | N/A |
| COVERAGE | A | 10 | 6 | 60.0% | 20.0% | 0 | 0 | 0.333 |
| DocTamper | A | 8 | 0 | 0.0% | 0.0% | 0 | 0 | N/A |
| FFHQ-FM-Diffusion | A | 8 | 5 | 62.5% | 25.0% | 0 | 0 | 0.400 |
| FFHQ-FM-GAN | A | 10 | 5 | 50.0% | 0.0% | 0 | 0 | N/A |
| FakeFlickr | A | 20 | 13 | 65.0% | 53.3% | 0 | 0 | 0.696 |
| OpenForensics | A | 8 | 0 | 0.0% | 0.0% | 0 | 0 | N/A |
| AIForge-Doc-v2 | D | 12 | 7 | 58.3% | 16.7% | 0 | 0 | 0.286 |
| COVERAGE | D | 10 | 7 | 70.0% | 40.0% | 0 | 1 | 0.571 |
| DocTamper | D | 8 | 0 | 0.0% | 0.0% | 0 | 1 | N/A |
| FFHQ-FM-Diffusion | D | 8 | 4 | 50.0% | 25.0% | 0 | 1 | 0.400 |
| FFHQ-FM-GAN | D | 10 | 6 | 60.0% | 20.0% | 0 | 0 | 0.333 |
| FakeFlickr | D | 20 | 13 | 65.0% | 53.3% | 0 | 1 | 0.696 |
| OpenForensics | D | 8 | 6 | 75.0% | 75.0% | 0 | 0 | 0.857 |
| AIForge-Doc-v2 | E | 12 | 6 | 50.0% | 0.0% | 0 | 0 | N/A |
| COVERAGE | E | 10 | 7 | 70.0% | 40.0% | 0 | 1 | 0.571 |
| DocTamper | E | 8 | 0 | 0.0% | 0.0% | 0 | 2 | N/A |
| FFHQ-FM-Diffusion | E | 8 | 4 | 50.0% | 25.0% | 0 | 1 | 0.400 |
| FFHQ-FM-GAN | E | 10 | 6 | 60.0% | 20.0% | 0 | 1 | 0.333 |
| FakeFlickr | E | 20 | 12 | 60.0% | 53.3% | 0 | 2 | 0.696 |
| OpenForensics | E | 8 | 4 | 50.0% | 50.0% | 0 | 0 | 0.667 |

### 4.2 全80按数据集局部（B/E）

| 数据集 | 组 | n | Acc | P | R | F1 | 编辑检出 | 未编辑FP | 弃权 |
|---|---|---|---|---|---|---|---|---|---|
| AIForge-Doc-v2 | B | 12 | 66.7% | 0.667 | 0.667 | 0.667 | 4 | 2 | 0 |
| CORD | B | 0 | N/A | N/A | N/A | N/A | 0 | 0 | 0 |
| COVERAGE | B | 10 | 60.0% | 0.667 | 0.400 | 0.500 | 2 | 1 | 0 |
| DocTamper | B | 8 | 12.5% | 1.000 | 0.125 | 0.222 | 1 | 0 | 0 |
| FFHQ-FM-Diffusion | B | 8 | 50.0% | 0.500 | 0.250 | 0.333 | 1 | 1 | 0 |
| FFHQ-FM-GAN | B | 10 | 70.0% | 1.000 | 0.400 | 0.571 | 2 | 0 | 0 |
| FakeFlickr | B | 20 | 60.0% | 0.750 | 0.300 | 0.429 | 3 | 1 | 0 |
| OpenForensics | B | 8 | 100.0% | 1.000 | 1.000 | 1.000 | 8 | 0 | 0 |
| AIForge-Doc-v2 | E | 12 | 50.0% | N/A | 0.000 | N/A | 0 | 0 | 2 |
| CORD | E | 0 | N/A | N/A | N/A | N/A | 0 | 0 | 0 |
| COVERAGE | E | 10 | 70.0% | 1.000 | 0.400 | 0.571 | 2 | 0 | 1 |
| DocTamper | E | 8 | 0.0% | N/A | 0.000 | N/A | 0 | 0 | 2 |
| FFHQ-FM-Diffusion | E | 8 | 37.5% | N/A | 0.000 | N/A | 0 | 0 | 1 |
| FFHQ-FM-GAN | E | 10 | 60.0% | 1.000 | 0.200 | 0.333 | 1 | 0 | 2 |
| FakeFlickr | E | 20 | 50.0% | 1.000 | 0.200 | 0.333 | 2 | 0 | 5 |
| OpenForensics | E | 8 | 50.0% | 1.000 | 0.500 | 0.667 | 4 | 0 | 2 |

### 4.3 全80按数据集局部专家响应/定位（阈值0.5）

| 数据集 | 方法 | 编辑hit | 像素IoU | 像素F1 | bbox IoU | 未编辑any-high |
|---|---|---|---|---|---|---|
| AIForge-Doc-v2 | TruFor | 4/6 | 0.412 | 0.500 | 0.385 | 6/6 |
| CORD | TruFor | 0/0 | N/A | N/A | N/A | 0/0 |
| COVERAGE | TruFor | 4/5 | 0.474 | 0.523 | 0.519 | 5/5 |
| DocTamper | TruFor | 3/8 | 0.056 | 0.095 | 0.166 | 0/0 |
| FFHQ-FM-Diffusion | TruFor | 2/4 | 0.115 | 0.199 | 0.145 | 4/4 |
| FFHQ-FM-GAN | TruFor | 3/5 | 0.362 | 0.481 | 0.266 | 5/5 |
| FakeFlickr | TruFor | 7/10 | 0.114 | 0.180 | 0.318 | 10/10 |
| OpenForensics | TruFor | 7/8 | 0.819 | 0.898 | 0.574 | 0/0 |
| AIForge-Doc-v2 | PIM | 1/6 | 0.046 | 0.081 | 0.028 | 6/6 |
| CORD | PIM | 0/0 | N/A | N/A | N/A | 0/0 |
| COVERAGE | PIM | 4/5 | 0.309 | 0.370 | 0.494 | 5/5 |
| DocTamper | PIM | 4/8 | 0.012 | 0.024 | 0.186 | 0/0 |
| FFHQ-FM-Diffusion | PIM | 4/4 | 0.356 | 0.475 | 0.307 | 4/4 |
| FFHQ-FM-GAN | PIM | 4/5 | 0.422 | 0.500 | 0.375 | 5/5 |
| FakeFlickr | PIM | 6/10 | 0.137 | 0.217 | 0.269 | 10/10 |
| OpenForensics | PIM | 7/8 | 0.464 | 0.573 | 0.525 | 0/0 |
| AIForge-Doc-v2 | CAT-Net | 1/6 | 0.310 | 0.366 | 0.050 | 4/6 |
| CORD | CAT-Net | 0/0 | N/A | N/A | N/A | 0/0 |
| COVERAGE | CAT-Net | 3/5 | 0.506 | 0.549 | 0.795 | 2/5 |
| DocTamper | CAT-Net | 1/8 | 0.007 | 0.014 | 0.171 | 0/0 |
| FFHQ-FM-Diffusion | CAT-Net | 0/4 | 0.000 | 0.000 | 0.000 | 1/4 |
| FFHQ-FM-GAN | CAT-Net | 0/5 | 0.000 | 0.000 | N/A | 2/5 |
| FakeFlickr | CAT-Net | 0/10 | 0.000 | 0.000 | 0.003 | 3/10 |
| OpenForensics | CAT-Net | 6/8 | 0.544 | 0.582 | 0.847 | 0/0 |

### 4.4 全80按任务类型（document/face/natural_image_edit/privacy_observation）

| 任务类型 | 组 | n | 正确 | Acc | Fake召回 | Real FP | 弃权 |
|---|---|---|---|---|---|---|---|
| document | A | 20 | 6 | 30.0% | 0.0% | 0 | 0 |
| face | A | 26 | 10 | 38.5% | 5.9% | 0 | 0 |
| natural_image_edit | A | 30 | 19 | 63.3% | 45.0% | 0 | 0 |
| document | D | 20 | 7 | 35.0% | 7.1% | 0 | 1 |
| face | D | 26 | 16 | 61.5% | 47.1% | 0 | 1 |
| natural_image_edit | D | 30 | 20 | 66.7% | 50.0% | 0 | 2 |
| document | E | 20 | 6 | 30.0% | 0.0% | 0 | 2 |
| face | E | 26 | 14 | 53.8% | 35.3% | 0 | 2 |
| natural_image_edit | E | 30 | 19 | 63.3% | 50.0% | 0 | 3 |

### 4.5 全80按真实性类别 R/G/T/E

| 类别 | 组 | n | 正确 | Acc | Fake召回 | Real FP | 弃权 |
|---|---|---|---|---|---|---|---|
| E | A | 5 | 4 | 80.0% | 80.0% | 0 | 0 |
| G | A | 5 | 2 | 40.0% | 40.0% | 0 | 0 |
| R | A | 25 | 25 | 100.0% | N/A | 0 | 0 |
| T | A | 41 | 4 | 9.8% | 9.8% | 0 | 0 |
| E | D | 5 | 4 | 80.0% | 80.0% | 0 | 0 |
| G | D | 5 | 2 | 40.0% | 40.0% | 0 | 0 |
| R | D | 25 | 24 | 96.0% | N/A | 0 | 1 |
| T | D | 41 | 13 | 31.7% | 31.7% | 0 | 3 |
| E | E | 5 | 4 | 80.0% | 80.0% | 0 | 0 |
| G | E | 5 | 2 | 40.0% | 40.0% | 0 | 1 |
| R | E | 25 | 23 | 92.0% | N/A | 0 | 2 |
| T | E | 41 | 10 | 24.4% | 24.4% | 0 | 4 |

### 4.4b 全80按任务类型局部（B/E）

| 任务类型 | 组 | n | Acc | P | R | F1 | 编辑检出 | 未编辑FP | 弃权 |
|---|---|---|---|---|---|---|---|---|---|
| document | B | 20 | 45.0% | 0.714 | 0.357 | 0.476 | 5 | 2 | 0 |
| face | B | 26 | 73.1% | 0.917 | 0.647 | 0.759 | 11 | 1 | 0 |
| natural_image_edit | B | 30 | 60.0% | 0.714 | 0.333 | 0.455 | 5 | 2 | 0 |
| privacy_observation | B | 0 | N/A | N/A | N/A | N/A | 0 | 0 | 0 |
| document | E | 20 | 30.0% | N/A | 0.000 | N/A | 0 | 0 | 4 |
| face | E | 26 | 50.0% | 1.000 | 0.294 | 0.455 | 5 | 0 | 5 |
| natural_image_edit | E | 30 | 56.7% | 1.000 | 0.267 | 0.421 | 4 | 0 | 6 |
| privacy_observation | E | 0 | N/A | N/A | N/A | N/A | 0 | 0 | 0 |

### 4.4c 全80按任务类型局部专家（阈值0.5）

| 任务类型 | 方法 | 编辑hit | 像素IoU | 像素F1 | bbox IoU | 未编辑any-high |
|---|---|---|---|---|---|---|
| document | TruFor | 7/14 | 0.208 | 0.269 | 0.260 | 6/6 |
| face | TruFor | 12/17 | 0.519 | 0.611 | 0.383 | 9/9 |
| natural_image_edit | TruFor | 11/15 | 0.234 | 0.295 | 0.385 | 15/15 |
| privacy_observation | TruFor | 0/0 | N/A | N/A | N/A | 0/0 |
| document | PIM | 5/14 | 0.027 | 0.048 | 0.118 | 6/6 |
| face | PIM | 15/17 | 0.426 | 0.529 | 0.430 | 9/9 |
| natural_image_edit | PIM | 10/15 | 0.194 | 0.268 | 0.344 | 15/15 |
| privacy_observation | PIM | 0/0 | N/A | N/A | N/A | 0/0 |
| document | CAT-Net | 2/14 | 0.137 | 0.165 | 0.074 | 4/6 |
| face | CAT-Net | 6/17 | 0.256 | 0.274 | 0.726 | 3/9 |
| natural_image_edit | CAT-Net | 3/15 | 0.169 | 0.183 | 0.478 | 5/15 |
| privacy_observation | CAT-Net | 0/0 | N/A | N/A | N/A | 0/0 |

### 4.5b 全80按真实性类别局部（B/E）

| 类别 | 组 | n | Acc | P | R | F1 | 编辑检出 | 未编辑FP | 弃权 |
|---|---|---|---|---|---|---|---|---|---|
| E | B | 5 | 40.0% | 1.000 | 0.400 | 0.571 | 2 | 0 | 0 |
| G | B | 5 | 80.0% | 0.000 | N/A | N/A | 0 | 1 | 0 |
| R | B | 25 | 84.0% | 0.000 | N/A | N/A | 0 | 4 | 0 |
| T | B | 41 | 46.3% | 1.000 | 0.463 | 0.633 | 19 | 0 | 0 |
| E | E | 5 | 20.0% | 1.000 | 0.200 | 0.333 | 1 | 0 | 3 |
| G | E | 5 | 80.0% | N/A | N/A | N/A | 0 | 0 | 1 |
| R | E | 25 | 92.0% | N/A | N/A | N/A | 0 | 0 | 2 |
| T | E | 41 | 19.5% | 1.000 | 0.195 | 0.327 | 8 | 0 | 9 |

### 4.5c 全80按真实性类别局部专家（阈值0.5）

| 类别 | 方法 | 编辑hit | 像素IoU | 像素F1 | bbox IoU | 未编辑any-high |
|---|---|---|---|---|---|---|
| E | TruFor | 4/5 | 0.141 | 0.214 | 0.370 | 0/0 |
| G | TruFor | 0/0 | N/A | N/A | N/A | 5/5 |
| R | TruFor | 0/0 | N/A | N/A | N/A | 25/25 |
| T | TruFor | 26/41 | 0.355 | 0.427 | 0.343 | 0/0 |
| E | PIM | 3/5 | 0.196 | 0.305 | 0.324 | 0/0 |
| G | PIM | 0/0 | N/A | N/A | N/A | 5/5 |
| R | PIM | 0/0 | N/A | N/A | N/A | 25/25 |
| T | PIM | 27/41 | 0.233 | 0.297 | 0.305 | 0/0 |
| E | CAT-Net | 0/5 | 0.000 | 0.000 | 0.003 | 0/0 |
| G | CAT-Net | 0/0 | N/A | N/A | N/A | 1/5 |
| R | CAT-Net | 0/0 | N/A | N/A | N/A | 11/25 |
| T | CAT-Net | 11/41 | 0.215 | 0.237 | 0.490 | 0/0 |

### 4.6 新增30图按三个数据集总体（A/D/E）

| 数据集 | 组 | n | 正确 | Acc | Fake召回 | Real正确率 | Real FP | 弃权 | Fake检出 | Fake漏检 |
|---|---|---|---|---|---|---|---|---|---|---|
| AIForge-Doc-v2 | A | 12 | 6 | 50.0% | 0.0% | 100.0% | 0 | 0 | 0 | 6 |
| FFHQ-FM-Diffusion | A | 8 | 5 | 62.5% | 25.0% | 100.0% | 0 | 0 | 1 | 3 |
| FFHQ-FM-GAN | A | 10 | 5 | 50.0% | 0.0% | 100.0% | 0 | 0 | 0 | 5 |
| AIForge-Doc-v2 | D | 12 | 7 | 58.3% | 16.7% | 100.0% | 0 | 0 | 1 | 5 |
| FFHQ-FM-Diffusion | D | 8 | 4 | 50.0% | 25.0% | 75.0% | 0 | 1 | 1 | 3 |
| FFHQ-FM-GAN | D | 10 | 6 | 60.0% | 20.0% | 100.0% | 0 | 0 | 1 | 4 |
| AIForge-Doc-v2 | E | 12 | 6 | 50.0% | 0.0% | 100.0% | 0 | 0 | 0 | 6 |
| FFHQ-FM-Diffusion | E | 8 | 4 | 50.0% | 25.0% | 75.0% | 0 | 1 | 1 | 3 |
| FFHQ-FM-GAN | E | 10 | 6 | 60.0% | 20.0% | 100.0% | 0 | 1 | 1 | 4 |

### 4.7 新增30图按数据集局部（B/E）

| 数据集 | 组 | n | Acc | P | R | F1 | 编辑检出 | 未编辑FP | 编辑弃权 | 未编辑弃权 |
|---|---|---|---|---|---|---|---|---|---|---|
| AIForge-Doc-v2 | B | 12 | 66.7% | 0.667 | 0.667 | 0.667 | 4 | 2 | 0 | 0 |
| FFHQ-FM-Diffusion | B | 8 | 50.0% | 0.500 | 0.250 | 0.333 | 1 | 1 | 0 | 0 |
| FFHQ-FM-GAN | B | 10 | 70.0% | 1.000 | 0.400 | 0.571 | 2 | 0 | 0 | 0 |
| AIForge-Doc-v2 | E | 12 | 50.0% | N/A | 0.000 | N/A | 0 | 0 | 2 | 0 |
| FFHQ-FM-Diffusion | E | 8 | 37.5% | N/A | 0.000 | N/A | 0 | 0 | 0 | 1 |
| FFHQ-FM-GAN | E | 10 | 60.0% | 1.000 | 0.200 | 0.333 | 1 | 0 | 2 | 0 |

### 4.8 新增30图按数据集局部专家响应/定位（阈值0.5）

| 数据集 | 方法 | 编辑hit | 像素IoU | 像素F1 | bbox IoU | 未编辑any-high | 未编辑高响应面积 |
|---|---|---|---|---|---|---|---|
| AIForge-Doc-v2 | TruFor | 4/6 | 0.412 | 0.500 | 0.385 | 6/6 | 2.3% |
| FFHQ-FM-Diffusion | TruFor | 2/4 | 0.115 | 0.199 | 0.145 | 4/4 | 8.7% |
| FFHQ-FM-GAN | TruFor | 3/5 | 0.362 | 0.481 | 0.266 | 5/5 | 13.9% |
| AIForge-Doc-v2 | PIM | 1/6 | 0.046 | 0.081 | 0.028 | 6/6 | 21.8% |
| FFHQ-FM-Diffusion | PIM | 4/4 | 0.356 | 0.475 | 0.307 | 4/4 | 9.6% |
| FFHQ-FM-GAN | PIM | 4/5 | 0.422 | 0.500 | 0.375 | 5/5 | 17.6% |
| AIForge-Doc-v2 | CAT-Net | 1/6 | 0.310 | 0.366 | 0.050 | 4/6 | 1.0% |
| FFHQ-FM-Diffusion | CAT-Net | 0/4 | 0.000 | 0.000 | 0.000 | 1/4 | 0.0% |
| FFHQ-FM-GAN | CAT-Net | 0/5 | 0.000 | 0.000 | N/A | 2/5 | 0.6% |

### 4.9 按 mask_kind（矩形编辑/人脸区域/request/forged/text；全80编辑图，阈值0.5）

| mask_kind | 方法 | hit | 像素IoU | 像素F1 | bbox IoU |
|---|---|---|---|---|---|
| edit_rectangle | TruFor | 4/6 | 0.412 | 0.500 | 0.385 |
| face_edit_region | TruFor | 5/9 | 0.253 | 0.356 | 0.213 |
| face_region | TruFor | 7/8 | 0.819 | 0.898 | 0.574 |
| forged | TruFor | 4/5 | 0.474 | 0.523 | 0.519 |
| request | TruFor | 7/10 | 0.114 | 0.180 | 0.318 |
| text | TruFor | 3/8 | 0.056 | 0.095 | 0.166 |
| edit_rectangle | PIM | 1/6 | 0.046 | 0.081 | 0.028 |
| face_edit_region | PIM | 8/9 | 0.393 | 0.489 | 0.345 |
| face_region | PIM | 7/8 | 0.464 | 0.573 | 0.525 |
| forged | PIM | 4/5 | 0.309 | 0.370 | 0.494 |
| request | PIM | 6/10 | 0.137 | 0.217 | 0.269 |
| text | PIM | 4/8 | 0.012 | 0.024 | 0.186 |
| edit_rectangle | CAT-Net | 1/6 | 0.310 | 0.366 | 0.050 |
| face_edit_region | CAT-Net | 0/9 | 0.000 | 0.000 | 0.000 |
| face_region | CAT-Net | 6/8 | 0.544 | 0.582 | 0.847 |
| forged | CAT-Net | 3/5 | 0.506 | 0.549 | 0.795 |
| request | CAT-Net | 0/10 | 0.000 | 0.000 | 0.003 |
| text | CAT-Net | 1/8 | 0.007 | 0.014 | 0.171 |

## 5. 审核工作台与标准数据包

- 新版30图标准评测数据包：`sft_data/eval30_standardized_14173_20261222/eval30_standardized_14173.zip`（对应目录 `dataset/eval30_standardized/`）。
- 完整80图标准评测数据包：`sft_data/eval30_standardized_14173_20261222/eval80_standardized_14173.zip`（目录 `dataset/eval80_standardized/`）。
- 完整80图审核工作台：`sft_data/eval30_standardized_14173_20261222/workbench80/index.html`；zip `eval80_workbench_14173.zip`。
- 工作台逐图展示：标准输入图片/GT掩码/叠加、原始与标准分辨率及缩放标记、PROBE分数及旧→新变化、TruFor异常/可靠性图、PIM/CAT-Net响应图与候选、快判/深判实际调用顺序/事件/trace证据/关键报告与独立synthesis、弃权原因和空间审计；支持按数据集、真假(Real/Fake)、真实性类别(R/G/T/E)、来源队列、专家漏检、Agent误判、弃权与阈值筛选。
- 保存完整 records/traces/缓存（可复现）/逐图CSV/运行配置/统计报告；原始新增数据集/标准输入/zip/工作台按 gitignore 保留云端不入 Git。

## 6. 新增30图专项分析

### 6.1 AIForge-Doc-v2（6对真实/编辑文档）逐对响应变化

| source_id | notes | real→edit sample_id | PROBE real→edit(Δ) | TruFor real→edit(Δ) | TruFor编辑判/命中 | PIM peak real→edit(Δ) | CAT peak real→edit(Δ) | D快判 real→edit | E深判 real→edit |
|---|---|---|---|---|---|---|---|---|---|
| doc/xfund_00720 | xfund | a91357475026afe0e455→18fcfac2160b17ed493b | 0.049594830721616745→0.04960421845316887 (0.000) | 0.06620260328054428→0.0661831647157669 (-0.000) | Not tampered/False | 0.8666666666666667→0.8666666666666667 (0.000) | 0.1205781027674675→0.1205781027674675 (0.000) | Real→Real | Real/Not tampered→Real/Not tampered |
| doc/wildreceipt_9823b1a6297fefe3f5b12d3e165e16249426ac38 | wildreceipt | e84a05f71de3d35bdc8e→779d011aa66b4a08b65e | 0.3605557382106781→0.39317551255226135 (0.033) | 0.1246255561709404→0.7530443072319031 (0.628) | Tampered/True | 0.9921568627450981→0.9921568627450981 (0.000) | 0.634371817111969→0.5410260558128357 (-0.093) | Real→Fake | Real/Not tampered→Real/Uncertain |
| doc/wildreceipt_b1feb6ff61e53452a7515fe8f55d8f756cf81cd1 | wildreceipt | bb29d2110f918ca9a06d→7a272a2256dbb7023fdc | 0.07237432152032852→0.0861358568072319 (0.014) | 0.3361046612262726→0.9986961483955383 (0.663) | Tampered/True | 0.9490196078431372→0.9490196078431372 (0.000) | 0.7187949419021606→0.9999246597290039 (0.281) | Real→Real | Real/Not tampered→Real/Not tampered |
| doc/sroie_X51007339639(1) | sroie | 8fa83521e324c35ba147→d63c8cc7cb09a772fc2c | 0.00625971145927906→0.0054620481096208096 (-0.001) | 0.6183596253395081→0.9145524501800537 (0.296) | Tampered/True | 0.7058823529411765→0.7686274509803922 (0.063) | 0.9622291922569275→0.9963957667350769 (0.034) | Real→Real | Real/Not tampered→Real/Not tampered |
| doc/sroie_X51005757353(1) | sroie | ba1554363982663d0959→3c8f31eb3b9336ae10e0 | 0.013813494704663754→0.014527903869748116 (0.001) | 0.7608416080474854→0.9907931685447693 (0.230) | Tampered/True | 0.8313725490196079→0.8392156862745098 (0.008) | 0.9511853456497192→0.9951322674751282 (0.044) | Real→Real | Real/Not tampered→Real/Not tampered |
| doc/xfund_00011 | xfund | e080ddef06c0fe14d121→93dbae41f4867c44aeab | 0.020542563870549202→0.02058354578912258 (0.000) | 0.062191903591156006→0.0622805655002594 (0.000) | Not tampered/False | 0.8823529411764706→0.8823529411764706 (0.000) | 0.17157171666622162→0.1715717315673828 (0.000) | Real→Real | Real/Not tampered→Real/Uncertain |

- 文档任务合计20张（AIForge-Doc-v2 12 + DocTamper 8；6 Real / 14 Fake+edit）：总体 A 6/20(30.0%，Fake召回0/14)、D 7/20(35.0%，Fake召回1/14=7.1%)、E 6/20(30.0%，Fake召回0/14)；局部 B TP5/FP2/14编辑（P .714/R .357/F1 .476），E 局部 TP0/14、编辑主动弃权4/14；专家定位 TruFor 7/14、PIM 5/14、CAT-Net 2/14，TruFor 文档像素F1 .269。文档域整体远低于自然图像编辑域，是当前最明显的泛化短板。

- **AIForge-Doc-v2 vs DocTamper 检测差异**：
  - AIForge-Doc-v2 12张（6对 real/edit）：A 6/12（全部判Real）、D 7/12（仅1/6编辑判Fake）、E 总体6/12（0/6编辑检出）；B 局部 TP4/FP2（F1 .667）；专家定位 TruFor 4/6（像素macro IoU .412/F1 .500）、PIM 1/6（.046/.081）、CAT 1/6（.310/.366）；E 局部 TP0/6（编辑2张主动弃权：wildreceipt_9823b1 779d、xfund_00011 93db；另4张判 Real/Not tampered）。AIForge相对DocTamper更容易出现可检测的TruFor编辑信号。
  - DocTamper 8张（全部编辑，无未编辑对照）：A/D/E 总体全部0/8命中；B 仅1/8判 Tampered（F1 .222）；专家定位 TruFor 3/8（macro IoU .056/F1 .095）、PIM 4/8（.012/.024）、CAT 1/8（.007/.014，仅SCD_618且B/P亦命中）；E 局部 TP0/8、编辑主动弃权2/8；小文字/细微编辑在B/C/F和Agent端均未转化为有效检出。
  - 6对变化：xfund_00720（a913→18fc）与 xfund_00011（e080→93db）两对均为重缩放文档（2480×3508→1291×1827），PROBE/TruFor/PIM/CAT 编辑前后几乎完全不变（TruFor .066→.066、.062→.062；CAT .121→.121、.172→.172），所有专家对 xfund 均失败；wildreceipt_9823（e84a→779d）TruFor .125→.753（Δ+.628，B判Tampered且hit），D由Real→Fake，但E未采纳（局部Uncertain）；wildreceipt_b1feb（bb29→7a27）TruFor .336→.999（Δ+.663，B hit，像素F1 .877），PIM 亦 hit，CAT .719→1.000（Δ+.281，像素IoU .885/F1 .939），但D/E均判 Real/Not tampered（强证据未采纳）；sroie_X51007339（8fa8→d63c）TruFor .618→.915（真实图已误报Tampered，编辑判Tampered/hit，像素F1 .634），D/E均Real/Not tampered；sroie_X51005757（ba15→3c8f）TruFor .761→.991（同样真实图已Tampered，编辑hit，像素F1 .878），CAT 编辑像素F1 .835但bbox未命中，D/E均Real/Not tampered。PIM 对6对的 real→edit 峰值几乎不变（Δ0至+.063），无法靠峰值区分编辑；CAT仅b1feb bbox命中，sroie高像素响应但bbox过粗未命中。
  - 结论：文档检测差异主要是“AIForge的TruFor局部强信号可被B捕获但D/E不采纳，DocTamper连专家定位都极弱”；文档域需要专用文档/文字篡改专家与OCR/版式一致性校验，现有人脸/自然图导向模型和CAT-Net不足。

### 6.2 人脸专项：OpenForensics / FFHQ-FM-GAN / FFHQ-FM-Diffusion

- 人脸任务合计26张（OpenForensics 8 + FFHQ-FM-GAN 10 + FFHQ-FM-Diffusion 8；局部编辑17/未编辑9）：总体 A 10/26(38.5%，Fake召回1/17=5.9%)、D 16/26(61.5%，Fake召回8/17=47.1%)、E 14/26(53.8%，Fake召回6/17=35.3%)；局部 B TP11/FP1（P .917/R .647/F1 .759），E 局部 TP5/FP0/编辑弃权5/17（R .294/F1 .455）；专家定位 TruFor 12/17（像素F1 .611）、PIM 15/17（.529）、CAT 6/17（.274）。三类人脸数据差异显著：
  - **OpenForensics（原50，8张全为编辑人脸）**：A 0/8（全部Real）；D 6/8、E 4/8；B 局部 8/8（TP8/FP0）；E 局部 TP4/8、2张主动弃权、2张错误；专家定位 TruFor 7/8（像素macro IoU .819/F1 .898）、PIM 7/8（.464/.573）、CAT 6/8（.544/.582）。这是人脸中专家最强的一组，但E仍只采纳4/8，说明即使用户目标清晰、专家信号强，MLLM采纳/弃权仍是瓶颈。
  - **FFHQ-FM-GAN（新30，5 Real/5编辑，10张全部重缩放6000×4000/6144×4096等→1252~1881px）**：A 5/10（全部Real，编辑0/5检出）；D 6/10、E 6/10（均只检出1/5编辑）；B 局部 TP2/FP0（F1 .571）；E 局部 TP1/5、编辑主动弃权2/5、错误2/5；专家定位 TruFor 3/5（像素macro F1 .481）、PIM 4/5（.500）、CAT 0/5（0/0，未编辑any-high 2/5）。GAN人脸整体弱，且全组经过统一重缩放/q95重编码，DCT/高频生成痕迹可能受影响，不能与未缩放组直接等价比。
  - **FFHQ-FM-Diffusion（新30，4 Real/4编辑，8张未缩放）**：A 5/8（4 Real全对 + 1/4编辑9d6得Fake .913）；D 4/8、E 4/8（均1/4编辑检出；E另有3张Real对+1张Real弃权）；B 局部 TP1/FP1（F1 .333）；E 局部 TP0/4（4张编辑均未判对，未编辑1张弃权）；专家定位 TruFor 2/4（像素macro F1 .199）、PIM 4/4（.475）、CAT 0/4（0/0，未编辑any-high 1/4）。Diffusion上PIM局部响应覆盖4/4但精度/bbox有限，B仅1/4；Agent未调用PIM（C uncalled potential 8）导致线索浪费。
  - 结论：人脸泛化呈“OpenForensics可用但采纳不足；FFHQ GAN/Diffusion弱且依赖内容/预处理”；PROBE对人脸编辑几乎无图级检出（face任务A仅1/17），TruFor/PIM各有局部覆盖但未稳定转化为D/E结果。不能称为稳健跨域人脸泛化。

## 7. 统一预处理影响（14张重缩放）

- PROBE 缩放前后（14张）：均值绝对变化 0.0618，中位数 0.0176，最大 0.3158；升高 1 张、降低 13 张；分档改变 1 张；跨真假阈值/决策改变 1 张；未缩放16张分数完全一致=True。
- 决策改变样本ID：['aca5867711c1dec32640']
- 逐图对比见 `analysis80/probe_scaling_comparison.csv`；新版标准输入下 resized/unchanged 分层指标见 `analysis80/scaling_stratified_metrics.csv`。
| 分层 | 表 | 组/方法 | n | 正确/hit | Acc/hit率 | Fake召回/F1/像素F1 | RealFP/编辑检出/未编辑any-high | 弃权 |
|---|---|---|---|---|---|---|---|---|
| resized | overall | A | 14 | 7 | 50.0% | 0.0% | 0 | 0 |
| resized | overall | D | 14 | 8 | 57.1% | 14.3% | 0 | 0 |
| resized | overall | E | 14 | 8 | 57.1% | 14.3% | 0 | 1 |
| unchanged | overall | A | 16 | 9 | 56.2% | 12.5% | 0 | 0 |
| unchanged | overall | D | 16 | 9 | 56.2% | 25.0% | 0 | 1 |
| unchanged | overall | E | 16 | 8 | 50.0% | 12.5% | 0 | 1 |
| resized | local | B | 14 | 9 | 64.3% | 0.444 | 2 | 0 | 0 |
| resized | local | E | 14 | 8 | 57.1% | 0.250 | 1 | 0 | 3 |
| unchanged | local | B | 16 | 10 | 62.5% | 0.625 | 5 | 3 | 0 |
| unchanged | local | E | 16 | 7 | 43.8% | N/A | 0 | 0 | 2 |
| resized | map | TruFor | 7 | 3 | 42.9% | 0.344 | 7 |  |
| resized | map | PIM | 7 | 4 | 57.1% | 0.358 | 7 |  |
| resized | map | CAT-Net | 7 | 0 | 0.0% | 0.000 | 2 |  |
| unchanged | map | TruFor | 8 | 6 | 75.0% | 0.475 | 8 |  |
| unchanged | map | PIM | 8 | 5 | 62.5% | 0.298 | 8 |  |
| unchanged | map | CAT-Net | 8 | 1 | 12.5% | 0.275 | 5 |  |

- 预处理影响解读：14张重缩放样本全部来自 FFHQ-FM-GAN（10张）与 AIForge-Doc-v2（4张 xfund），没有未缩放同源对照（其余16张为AIForge 8张、FFHQ-Diffusion 8张），因此 resized/unchanged 分层结果混杂数据集/内容差异，不能当作纯因果处理效应。可确认的是：PROBE 对缩放敏感（13/14分数下降，均值|Δ|=.0618，最大 .3158，ACA 从 .6269/Fake 降到 .3110/Real，少判对1张）；重编码会改变 JPEG DCT/量化表与重采样边缘，CAT-Net（真实 DCT 输入）在 resized 上 0/7 命中、未缩放 1/8（唯一命中为AIForge b1feb编辑，像素IoU .885/F1 .939），TruFor/PIM 在 resized 的 hit 3/7、4/7 低于未缩放 6/8、5/8；图级 A/D/E 在 resized 为 50.0%/57.1%/57.1%，未缩放为 56.2%/56.2%/50.0%。故后续解释跨队列差异必须保留“是否缩放”标记，不将差异全部归因于数据域。

## 8. CAT-Net 补充能力与 Agent 行为

### 8.1 CAT-Net 相对 TruFor/PIM 的互补性

| 子集 | 双专家均漏CAT命中 | 现有命中CAT漏 | 三者均命中 | 三者均失败 | 现有并集hit | 加CAT并集hit |
|---|---|---|---|---|---|---|
| 原50编辑31 | 1 | 14 | 9 | 7 | 23 | 24 |
| 新30编辑15 | 0 | 11 | 1 | 3 | 12 | 12 |

- 全80编辑46：TruFor∪PIM hit 35/46（76.1%），加入CAT 36/46（仅+1，仍为原50 OpenForensics f8a7288a50d142989b93）；新30编辑15 CAT仅1/15且不增加现有并集（12→12）；三者均失败10/46。CAT像素 macro IoU/F1 .191/.211，未编辑 any-high 12/30（高响应面积 .49%，峰值均值 .433），不是零误报；DOC/GAN/Diffusion 域 hit 0-1/6~8，COVERAGE forged 3/5、OpenForensics 6/8。成本方面权重915.5MB、峰值显存约26-27GB、单图0.887-1.690s，均高于TruFor/PIM且无图级分。结论：不适合作为默认第四专家接入Agent，仅考虑特定场景（复制移动/部分人脸目标区）门控复核。

### 8.2 Agent 首调/调用/补测/采纳与弃权

| 组 | 首调 | 工具执行 | 总调用 | PIM调用 | 触发来源 | 自主追加 | LAST CHECK补测 | 格式重试 | 独立synthesis完成 |
|---|---|---|---|---|---|---|---|---|---|
| D_fast | {"probe": 80} | {"probe": 80, "trufor": 68, "pim": 16} | 164 | 16 | {"first_call": 80, "fast_real_review_retest": 67, "post_verdict_autonomous": 16, "proactive_investigation": 1} | 17 | 0 | 24 | 0 |
| E_deep | {"probe": 80} | {"probe": 80, "trufor": 80, "pim": 5} | 165 | 5 | {"first_call": 80, "last_check_retest": 82, "post_verdict_autonomous": 2, "proactive_investigation": 1} | 3 | 82 | 8 | 80 |

- 证据采纳/归因计数（合并原50+新30）：
| 归因计数项 | 全80数值 |
|---|---|
| D_fast_first_verdict_before_local_measure | 75 |
| D_fast_vs_A_probe_overall_recovered | 9 |
| D_uncalled_pim_would_hit | 27 |
| D_uncalled_trufor_would_hit | 7 |
| E_deep_first_verdict_before_local_measure | 75 |
| E_deep_has_last_check_retest | 75 |
| E_deep_local_conservative | 3 |
| E_deep_vs_A_probe_overall_recovered | 6 |
| E_deep_vs_B_trufor_local_introduced_error | 6 |
| E_deep_vs_B_trufor_local_recovered | 6 |
| E_delivered_expert_hit_not_adopted | 18 |
| E_delivered_pim_hit_images | 2 |
| E_delivered_strong_adopted | 6 |
| E_delivered_strong_not_adopted | 8 |
| E_delivered_strong_trufor_or_pim_present | 14 |
| E_delivered_trufor_hit_images | 26 |
| E_dual_same_region_present | 2 |
| E_uncalled_pim_would_hit | 29 |
| expert_issue:high_response_but_localization_wrong | 11 |
| expert_issue:hit | 35 |
| strong_hit_evidence_present | 14 |
| strong_hit_not_adopted_D | 14 |
| strong_hit_not_adopted_E | 8 |

- 证据采纳/归因计数（JSON）：`{"E_deep_first_verdict_before_local_measure": 75, "E_deep_has_last_check_retest": 75, "D_fast_first_verdict_before_local_measure": 75, "E_deep_local_conservative": 3, "E_deep_vs_B_trufor_local_recovered": 6, "expert_issue:hit": 35, "E_uncalled_pim_would_hit": 29, "expert_issue:high_response_but_localization_wrong": 11, "D_uncalled_trufor_would_hit": 7, "D_uncalled_pim_would_hit": 27, "strong_hit_evidence_present": 14, "strong_hit_not_adopted_E": 8, "strong_hit_not_adopted_D": 14, "E_deep_vs_A_probe_overall_recovered": 6, "D_fast_vs_A_probe_overall_recovered": 9, "E_deep_vs_B_trufor_local_introduced_error": 6, "E_dual_same_region_present": 2, "E_delivered_expert_hit_not_adopted": 18, "E_delivered_trufor_hit_images": 26, "E_delivered_strong_trufor_or_pim_present": 14, "E_delivered_strong_adopted": 6, "E_delivered_strong_not_adopted": 8, "E_delivered_pim_hit_images": 2}`
#### 8.2.1 三类关键瓶颈拆分（编辑46张口径；多标签，同一图可能同时计入）
| 瓶颈类别 | 指标 | 全80数值 | 口径 |
|---|---|---|---|
| 专家未定位/定位错误 | expert_issue:no_expert_detection | 0 | 编辑图 TruFor/PIM 候选均未命中且无高响应 |
| 专家未定位/定位错误 | expert_issue:high_response_but_localization_wrong | 11 | TruFor/PIM 有高响应但候选 bbox 未命中真值 |
| 专家定位正确但 MLLM 未采纳 | E_delivered_expert_hit_not_adopted | 18 | E 实际投递候选命中真值但最终局部未形成空间采纳 |
| 专家定位正确但 MLLM 未采纳 | strong_hit_not_adopted_E | 8 | 存在命中真值的强候选但 E 未判局部 Tampered/未采纳 |
| 专家定位正确但 MLLM 未采纳 | E_delivered_strong_not_adopted | 8 | E 可见强证据图数中未采纳（分子） |
| 未调用合适专家 | E_uncalled_trufor_would_hit | 0 | TruFor 离线候选命中但 E 全程未调用 trufor |
| 未调用合适专家 | E_uncalled_pim_would_hit | 29 | PIM 离线候选命中但 E 全程未调用 pim |
| 未调用合适专家 | D_uncalled_trufor_would_hit | 7 | D 快判未调用 TruFor 但离线候选命中 |
| 未调用合适专家 | D_uncalled_pim_would_hit | 27 | D 快判未调用 PIM 但离线候选命中 |

- 编辑46张中 TruFor/PIM 至少一候选命中：{"edited_n": 46, "existing_trufor_or_pim_hit_n": 35, "existing_both_miss_n": 11, "catnet_hit_n": 11, "existing_both_miss_cat_hit_n": 1, "existing_hit_cat_miss_n": 25, "all_three_hit_n": 10, "all_three_miss_n": 10, "existing_hit_but_e_local_not_correct_n": 27, "existing_hit_but_e_local_not_correct_ids": ["36afe02396151c371421", "b2ca746917ec74921c37", "70706d647efa67fa45d8", "c1fb228d0fc3038065ef", "932c46ed28c751e3cfcb", "a72379f4e2e7f79ce0bb", "9680e51c2db92eb43154", "7f1614ff5ac79928a721", "81a965c731e831c4655e", "9160511fbf1d8b879e2e", "f71fdad79074fe38c525", "3ebbb27e84a94ae1d5d6", "d721a0f013541a565768", "3ff4b93e53f580a90b45", "163d58d9ec501ba3ddf0", "fa1c3daa14eb8bf03d22", "21c4c985d98c2851e44f", "c5f20f1171d3afa380fa", "46335ce8308880218dd4", "d65c4d2827e6735fec67", "779d011aa66b4a08b65e", "035e251a8a022218f77b", "7a272a2256dbb7023fdc", "9d623479d6c5992b473a", "d63c8cc7cb09a772fc2c", "784c2b3d6420bf6a386a", "3c8f31eb3b9336ae10e0"], "existing_both_miss_cat_hit_ids": ["f8a7288a50d142989b93"], "existing_both_miss_ids": ["f05f4e014cc050aaaee8", "2c17a92a54bfd5adbe2b", "b95aedcc959854fcccdc", "f8a7288a50d142989b93", "1002b0012ba52394e29a", "cf8089733cded955a642", "c82379f6d02bbe1e8471", "e1101959fb512615daaf", "18fcfac2160b17ed493b", "1a4ee05b9cc22fbf8fff", "93dbae41f4867c44aeab"], "all_three_miss_ids": ["f05f4e014cc050aaaee8", "2c17a92a54bfd5adbe2b", "b95aedcc959854fcccdc", "1002b0012ba52394e29a", "cf8089733cded955a642", "c82379f6d02bbe1e8471", "e1101959fb512615daaf", "18fcfac2160b17ed493b", "1a4ee05b9cc22fbf8fff", "93dbae41f4867c44aeab"], "e_local_correct_n": 36, "e_local_active_abstain_n": 15}
- 逐图专家命中/采纳（全80编辑46）：现有 TruFor或PIM命中 35/46，双专家均漏 11/46；双专家均漏且CAT命中 1；现有命中但E深判局部未判对 27；E深判局部正确 36/76，局部主动弃权 15/76。
- 总体 Uncertain：11（主动11/系统0）；primary={"ambiguous_response": 4, "low_reliability": 4, "other": 3}；sub={"measured_but_ambiguous_nature": 7, "probe_visual_conflict": 3, "unknown": 3}；upper={"insufficient_evidence": 8, "unknown": 3}。
- 局部 Uncertain：15（主动15/系统0）；primary={"ambiguous_response": 4, "low_reliability": 9, "other": 2}；sub={"measured_but_ambiguous_nature": 12, "low_response_observed": 4, "high_response_low_reliability": 5, "unknown": 2}；assessment={"reasonable_abstention": 3, "worth_further_investigation": 10, "strong_evidence_not_adopted": 2}。
### 8.3 成本对照

| 队列 | 组 | n | 总墙钟s | 单图摊销s | 图/h | 峰值显存MB | 权重MB | 总调用 | PIM调用 | 格式重试 | synthesis |
|---|---|---|---|---|---|---|---|---|---|---|---|
| original50 | A | 50 | 51.40 | 1.028 | 3501.7 | 2674.0 | N/A |  |  |  |  |
| extension30 | A | 30 | 49.75 | 1.658 | 2170.8 | 2734.0 | N/A |  |  |  |  |
| original50 | B | 50 | 31.15 | 0.623 | 5778.5 | 7466.0 | N/A |  |  |  |  |
| extension30 | B | 30 | 46.23 | 1.541 | 2336.4 | 7864.0 | N/A |  |  |  |  |
| original50 | C | 50 | 15.50 | 0.310 | 11610.7 | 1682.0 | N/A |  |  |  |  |
| extension30 | C | 30 | 16.54 | 0.551 | 6530.0 | 1682.0 | N/A |  |  |  |  |
| original50 | F | 50 | 44.37 | 0.887 | 4056.7 | 26706.0 | 915.5 |  |  |  |  |
| extension30 | F | 30 | 50.71 | 1.690 | 2129.9 | 27332.0 | 915.5 |  |  |  |  |
| original50 | D | 50 | 999.88 | 19.998 | 180.0 | 36359.1 | N/A | 104 | 14 | 16 | 0 |
| extension30 | D | 30 | 708.40 | 23.613 | 152.5 | 41499.1 | N/A | 60 | 2 | 8 | 0 |
| original50 | E | 50 | 2094.79 | 41.896 | 85.9 | 49091.1 | N/A | 102 | 2 | 7 | 50 |
| extension30 | E | 30 | 1319.44 | 43.981 | 81.8 | 49091.1 | N/A | 63 | 3 | 1 | 30 |
| full80 | A | 80 | 101.15 | 1.264 | 2847.2 | 2734.0 | N/A | 0 | 0 | 0 | 0 |
| full80 | B | 80 | 77.38 | 0.967 | 3722.1 | 7864.0 | N/A | 0 | 0 | 0 | 0 |
| full80 | C | 80 | 32.04 | 0.401 | 8988.2 | 1682.0 | N/A | 0 | 0 | 0 | 0 |
| full80 | F | 80 | 95.08 | 1.188 | 3029.1 | 27332.0 | 915.5 | 0 | 0 | 0 | 0 |
| full80 | D | 80 | 1708.29 | 21.354 | 168.6 | 41499.1 | N/A | 164 | 16 | 24 | 0 |
| full80 | E | 80 | 3414.24 | 42.678 | 84.3 | 49091.1 | N/A | 165 | 5 | 8 | 80 |

- 分队列/分批次耗时与配置见 `analysis80/cost_metrics_by_cohort.csv`；原50使用 §14.171/§14.172 原配置与缓存；新30使用标准输入、A/B/C建立的新缓存、D/E复用；B/F含预验证4张复用（预验证耗时见§1）。

## 9. 限制与交付

- 小样本：新增30（AIForge-Doc-v2 12、FFHQ-FM-GAN 10、FFHQ-FM-Diffusion 8；Real15/Fake15；局部Tampered15/Not15），汇总80/76主指标亦为有限样本；结论为方向性，不将局部结果外推为官方全量。
- 预处理影响：14张超限图经过 LANCZOS 缩放与 JPEG-q95 重编码，会改变原始 JPEG DCT/量化痕迹；取证专家（尤其 CAT-Net/依赖压缩痕迹的方法）响应可能变化；未超限16张字节不变，原50图未变。
- PIM/CAT-Net 无官方图级分数，响应图统计与图级分类分开；PIM 的 512 输入缩放为模型内部固定行为；CAT-Net 仅独立评测、不接入 Agent；D 快判无局部输出。
- 原50与新30评测日期/缓存不同但模型、权重、阈值、提示词、控制器与鉴伪策略一致；新30 D/E 运行于标准输入；完整80各项按相同口径离线汇总。
- 文件与路径见 §5；测试、提交与推送记录见操作日志及最终回复；本轮完成后停止，等待复核。

## 10. 最终结论（待填入最终核对）

### 10.1 五个问题的明确回答

1. **OOM 是否解决、统一输入规范能否用于后续260/2000图？** 已解决。首轮未标准化时30张中14张超限（最大6000×4000/6144×4096/5667×4534/4212×3649等），旧 B TruFor batch1 15张中4张缺失npz，adapter报 `TruForCUDAOutOfMemory`（0 records；缺失4/15）。统一标准输入后30张实际最大长边1904、最大像素2,359,158（限制2048/2,359,296），预验证4张 TruFor 4/4（batch 12.26s/均值2.596s每图/nvidia-smi峰值7618MB）、CAT 4/4（9.51s、加载1.58s、逐图0.49-2.56s、峰值27138MB），正式 A→B→C→F→D→E 全部30/30、0失败、0 OOM；D新30峰值显存41499MB、E新30峰值49091MB（接近48GB上限但未OOM）。`utils/standard_eval_input.py` 已模块化并测试，可用于后续260/2000；但必须从原始档案读取、保留sample_id映射/哈希/缩放标记，若某模型仍OOM先报告具体样本尺寸/峰值显存/已完成进度，不擅自继续降分辨率。注意重编码会改变DCT/压缩痕迹，旧50图未重编码，跨队列解释需注明。
2. **文档/人脸实际泛化能力？** 有限且不均衡。文档任务全80（20张）总体 A/D/E 仅30.0%/35.0%/30.0%，局部B F1 .476、E局部TP0/14；DocTamper 8/8在所有组几乎全灭（专家hit TruFor3/PIM4/CAT1，B TP1，D/E0），AIForge局部TruFor可达4/6且配对有强响应（Δ+.23~+.66），但xfund2对全失败、sroie真实图有TruFor误报，D/E几乎不产出局部Tampered。人脸任务（26张）总体A/D/E 38.5%/61.5%/53.8%，OpenForensics B局部8/8、TruFor像素F1 .898但E仅4/8；FFHQ-FM-GAN与Diffusion的A几乎全判Real，B局部各2/5与1/4、E局部各1/5与0/4，TruFor/PIM局部有响应但精度/采纳不足（GAN全组重缩放需考虑预处理影响）。因此现状不能视为稳健跨域泛化：文档弱项最突出，人脸仅OpenForensics较可用，GAN/Diffusion泛化弱。
3. **CAT-Net 是否值得接入，是否继续测试 DTD/人脸专用专家？** CAT-Net 不建议作为默认第四位专家接入Agent：全80编辑46 hit 11/46（23.9%，新30仅1/15；旧50 10/31），现有TruFor∪PIM已命中35/46，CAT只新增1/46（原50 OpenForensics f8a7288a50d142989b93；新30并集12→12无新增），三者均失败10/46；像素macro F1 .211、未编辑any-high 12/30（.49%面积，不是零误报）；权重915.5MB、峰值显存26-27GB、单图0.887~1.690s，成本高且无图级分。仅适合特定场景（COVERAGE forged/部分OpenForensics目标区）门控复核，不接入主流程。文档专用/DTD类专家明确值得继续测试（DocTamper8/8总体0命中、TruFor/PIM定位3/8与4/8、局部B仅1/8，最需要专用文字/版式/OCR一致性专家）；人脸专用专家也值得在FFHQ-FM GAN/Diffusion（当前弱于OpenForensics）继续验证，优先级文档>人脸。
4. **瓶颈是专家检测、MLLM采纳、主动调查还是过度弃权？** 最大可修复瓶颈是MLLM证据采纳与调查时序/路由，其次才是专家定位与过度弃权。(a) 采纳：编辑46中TruFor/PIM至少一候选命中35/46（76.1%），但E深判局部仅TP9/46，`existing_hit_but_e_local_not_correct=27`；E可见强证据14张中采纳6、未采纳8；已投递命中但未空间采纳`E_delivered_expert_hit_not_adopted=18`；新增30编辑15中E仅TP1但专家hit12/15、强证据3张全未采纳（如AIForge 7a27 TruFor .999、3c8f .991、GAN 784c；DocTamper/B仍弱点），甚至出现“专家强响应但判Real/Not tampered”。(b) 主动调查/路由：E 75/76张在首次局部测量前已产生首verdict，靠LAST CHECK补测75/76（82次retest），D 75/76同样过早；E全程80/80调用TruFor但只5/80调用PIM，未调用PIM的编辑43张中29张离线候选本可命中（67.4%）；D未调用PIM的39张编辑潜在命中27（69.2%），D未调用TruFor潜在命中7。说明不是没信号而是调用时机/价值门控差。(c) 专家定位：编辑46中11/46为高响应但候选bbox未命中（`expert_issue:high_response_but_localization_wrong=11`，无任何响应0），三者均漏10/46，集中在DocTamper、FFHQ GAN/Diffusion、部分AIForge xfund；文档专用能力是真缺口。(d) 过度弃权：全80总体Uncertain 11（D4/E7，全主动，reasonable3/worth8），局部Uncertain 15全在E（编辑12、未编辑3；worth_further_investigation10、strong_evidence_not_adopted2、reasonable3），precision保持1.0、FP0但把许多可修复编辑留给弃权；它放大了漏检，却伴随低采纳/低调用，并非独立主因。综上：最优先修MLLM采纳+调查时序/PIM价值门控，同时补文档专家定位；过度弃权是次级可校准项。
5. **下一步优先什么？** 建议顺序：① 下一轮先用离线回放/窄规则改控制器与提示（本轮不改）：强制关键局部证据在首verdict前或明确触发、定义强候选反证门槛与空间采纳、PIM价值门控/路由、局部Uncertain校准，目标是把现有35/46专家命中与14强证据转化为局部Tampered并减少12张编辑弃权，而非先加SFT；② 文档域专用专家/OCR版式一致性校验（DocTamper+AIForge差异验证，优先级最高）；③ 在FFHQ-FM GAN/Diffusion上评估/验证人脸专用专家（与TruFor/PIM对照，注意重缩放预处理影响）；CAT-Net仅在场景门控下作复核候选，不默认接入；④ 用统一标准输入模块+预验证（TruFor/CAT 4张先跑）扩展到260/2000图，冻结版本/哈希/映射，若再OOM即停止报告；⑤ 等控制器/采纳与跨域数据质量稳定后再考虑SFT（当前轨迹小且偏差集中，易过拟合）。本轮仍未接新专家、未改策略/提示词/阈值/权重、未SFT、未跑260/2000、未合main。

