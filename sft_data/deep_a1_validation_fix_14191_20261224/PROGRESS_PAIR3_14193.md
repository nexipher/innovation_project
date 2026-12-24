# §14.193 跨域80图配对批次 3/4：eval30 standardized batch1（15 图，B0/B1）

- **输入/缓存**：eval30 standardized 冻结输入（14张重缩放→JPEG-q95/16字节一致；本批含标准化 sample_id），cache `sft_data/eval30_standardized_14173_20261222/cache`，probe cache `.../expert_measurements/probe_cache.json`；manifest `cross_domain80/manifests/samples_eval30_batch1.json`；vLLM0.35.0显式路径/Qwen3-VL-8B@0c351dd0/BF16/c4/Prefix on/Batch Invariant on/FLASH_ATTN/seed0。
- **B0 main fbe1c65b**：15/15，0失败，wall618.717s；产物 `cross_domain80/B0_main/eval30_standardized/batch1/`。
- **B1 A1-Fix 7fc5e05b**：15/15，0失败，wall554.823s；产物 `cross_domain80/B1_A1Fix/eval30_standardized/batch1/`。
- **累计配对统计（pilot50 50 + eval30 batch1 15 =65 图，含CORD4观察）**：B0 overall31/65、local29/65、0 not_accepted；B1 overall33/65、local27/65、0 not_accepted。分数据集（overall/local正确）：B0 AIForge-Doc-v2 3/2、COVERAGE7/7、DocTamper1/1、FFHQ-FM-Diffusion2/2、FFHQ-FM-GAN1/1、FakeFlickr12/11、OpenForensics5/5；B1 AIForge4/3、COVERAGE6/5、DocTamper1/1、Diffusion4/3、GAN2/2、FakeFlickr11/8、OpenForensics5/5。
- **进度**：已完成 pair1-3 记录 130/160（B0/B1各65）；继续 pair4 eval30 batch2(15×2臂)，之后全80分析/工作台/最终报告。
