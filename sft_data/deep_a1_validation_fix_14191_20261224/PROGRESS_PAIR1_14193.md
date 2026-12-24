# §14.193 跨域80图配对批次 1/4：pilot50 batch1（25 图，B0/B1）

- **输入/缓存**：pilot50 冻结原图（50张未改）；cache `sft_data/pilot50_cross_domain_14171_20261222/cache`；probe cache `.../expert_measurements/probe_cache.json`；manifest 适配绝对路径 `cross_domain80/manifests/samples_pilot50_batch1.json`；vLLM0.35.0显式路径，Qwen3-VL-8B-Instruct@0c351dd0/BF16/c4/Prefix on/Batch Invariant on/FLASH_ATTN/seed0。
- **B0 main fbe1c65b**：worktree `/root/autodl-tmp/innovation_project_a0_14189`；25/25，0失败，wrapper wall1041.129s（run_meta wall987.993s）；产物 `cross_domain80/B0_main/pilot50/batch1/`。
- **B1 A1-Fix 9b9f8227**：当前分支；25/25，0失败，wall957.135s；产物 `cross_domain80/B1_A1Fix/pilot50/batch1/`。
- **累计配对统计（仅本批已完成的25图，不是全80）**：B0 overall13/25、local12/25、0 not_accepted；B1 overall12/25、local10/25、0 not_accepted。分数据集（overall/local 正确）：B0 COVERAGE 3/3、DocTamper 1/1、FakeFlickr 6/5、OpenForensics 3/3；B1 COVERAGE 2/2、DocTamper 1/1、FakeFlickr 6/4、OpenForensics 3/3。
- **进度/恢复**：`progress.jsonl`/`progress.txt` 已更新；剩余 pair2 pilot50 batch2(25)、eval30 batch1(15)、eval30 batch2(15)。继续运行。
