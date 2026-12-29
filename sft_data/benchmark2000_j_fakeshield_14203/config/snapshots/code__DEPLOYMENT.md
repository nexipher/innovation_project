# FakeShield GPU 冒烟验证 · 2026-12-29

已在 /root/autodl-tmp/external_eval/fakeshield 完成无外部框的检测、解释与定位。此前的下载记录见 manifest.json、clip.json。23 个模型和 SAM 文件、3 个 CLIP 文件经 verify_all.py 校验通过。GPU 为 48GB RTX 4090。示例采用官方仓库 b22717d7d524cbf617b8841d488d1edf56ceb7f3 的 playground/images 四幅图，问题来自 playground/eval_jsonl.py。

## 环境与边界

实际 GPU 运行环境是 /root/fakeshield_envs/runtime312/bin/python（Python 3.12.3，共享系统 Torch 2.5.1+cu124）。Python 3.9 环境仅有部分依赖，旧 Torch 下载已停止。DTE-FDM 用 Transformers 4.37.2，DTG 按仓库实现自动给领域提示。模型加载器单独加载 openai/clip-vit-large-patch14-336，日志提示 checkpoint 的 391 个 vision_tower 键未使用。尚未证明与作者容器逐值等价。

MFLM 使用独立副本 smoke/loc。prepare_loc.py 保留官方 test.py 的无框路径、模型生成、分割和阈值处理，去掉 Gradio UI 导入，固定 Python 提问随机选择种子 0，输出无损 PNG。使用 Transformers 4.28.0 的独立副本，针对本机 tokenizers 0.15.2 放宽副本版本约束，实际 tokenizer 使用 use_fast=False。未安装完整 MMCV / MMDetection，跳过原本仅外部非空框才调用的 region_encoder，43 个对应权重键未加载。若传入框直接报错。仅适用于无外部框测试。原仓库代码未覆盖。

## 验证结果与复跑

实际执行日志为 run_dte.log、run_loc.log。四个结果见 smoke/dte.jsonl，3 个非空 384×256 二值 PNG 在 smoke/masks/。第四张由检测阶段判断未篡改，按官方路径跳过定位。没有 GT 比对。原始 run_dte.sh、run_loc.sh 为本轮现场脚本，含旧进程等待和固定输出路径。复跑请使用下面的独立脚本并传新输出目录，避免改写已有结果。

    cd /root/autodl-tmp/external_eval/fakeshield
    bash smoke_check.sh smoke_repeat01

该脚本只使用四张示例，正式评测需使用匿名输入并另设批次与输出。脚本仅完成语法校验，实际 GPU 验证来自前述两段运行日志。
