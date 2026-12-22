# §14.162 截断样本固定输入 2048 vs 4096 预算回放

诊断用途，未改变默认预算（调查调用 max_new_tokens=2048；synthesis=1024）。
原始失败调用输入由 trace 对话+证据原图重建，prompt_sha256 均与原记录一致。

| case | backend | stage | budget | tokens | finish/trunc | valid structure | action | raw chars | vs original | vs 2048 | elapsed |
|---|---|---|---:|---:|---|---|---|---:|---|---|---:|
| A_eb70_post_probe_turn2 | transformers | post_tool_analysis after PROBE; loop then retry verdict triggers LAST CHECK | 2048 | 2048 | length/True | False | no-action | 3499 | exact=True,prefix=3499 | - | 55.721s |
| A_eb70_post_probe_turn2 | transformers | post_tool_analysis after PROBE; loop then retry verdict triggers LAST CHECK | 4096 | 4096 | length/True | False | no-action | 7045 | exact=False,prefix=3499 | exact=False,prefix=3499 | 111.151s |
| A_eb016orig_post_trufor_turn3 | transformers | post_tool_analysis after TruFor; watermark loop | 2048 | 2048 | length/True | False | no-action | 2982 | exact=True,prefix=2982 | - | 63.625s |
| A_eb016orig_post_trufor_turn3 | transformers | post_tool_analysis after TruFor; watermark loop | 4096 | 4096 | length/True | False | no-action | 5964 | exact=False,prefix=2982 | exact=False,prefix=2982 | 126.498s |
| B_67476edited_LASTCHECK_turn3 | vllm | LAST_CHECK response; repetitive paragraph loop | 2048 | 2048 | length/True | False | calls=trufor | 3719 | exact=True,prefix=3719 | - | 44.766s |
| B_67476edited_LASTCHECK_turn3 | vllm | LAST_CHECK response; repetitive paragraph loop | 4096 | 4096 | length/True | False | calls=trufor | 7405 | exact=False,prefix=3719 | exact=False,prefix=3719 | 81.075s |
| B_51724edited_LASTCHECK_turn4 | vllm | LAST_CHECK response; repeated candidate explanation loop | 2048 | 2048 | length/True | False | no-action | 3114 | exact=True,prefix=3114 | - | 44.363s |
| B_51724edited_LASTCHECK_turn4 | vllm | LAST_CHECK response; repeated candidate explanation loop | 4096 | 966 | stop/False | True | verdict Fake/Not tampered | 1635 | exact=False,prefix=427 | exact=False,prefix=427 | 20.171s |
| C_eb016edited_post_probe_turn2 | vllm | post_tool_analysis; same turn truncated twice before valid retry | 2048 | 2048 | length/True | False | no-action | 3705 | exact=True,prefix=3705 | - | 40.628s |
| C_eb016edited_post_probe_turn2 | vllm | post_tool_analysis; same turn truncated twice before valid retry | 4096 | 4096 | length/True | False | no-action | 7466 | exact=False,prefix=3705 | exact=False,prefix=3705 | 81.034s |

## 每例结论摘要

- **A_eb70_post_probe_turn2**（transformers，post_tool_analysis after PROBE; loop then retry verdict triggers LAST CHECK）：原调用 2048 tokens/truncated=True。2048 回放 tokens=2048, trunc=True, valid=False, action=no-action, 与原输出 exact=True。4096 回放 tokens=4096, trunc=True, valid=False, action=no-action, 退化循环=True, 与2048 前缀一致=3499 chars。
- **A_eb016orig_post_trufor_turn3**（transformers，post_tool_analysis after TruFor; watermark loop）：原调用 2048 tokens/truncated=True。2048 回放 tokens=2048, trunc=True, valid=False, action=no-action, 与原输出 exact=True。4096 回放 tokens=4096, trunc=True, valid=False, action=no-action, 退化循环=True, 与2048 前缀一致=2982 chars。
- **B_67476edited_LASTCHECK_turn3**（vllm，LAST_CHECK response; repetitive paragraph loop）：原调用 2048 tokens/truncated=True。2048 回放 tokens=2048, trunc=True, valid=False, action=calls=trufor, 与原输出 exact=True。4096 回放 tokens=4096, trunc=True, valid=False, action=calls=trufor, 退化循环=True, 与2048 前缀一致=3719 chars。
- **B_51724edited_LASTCHECK_turn4**（vllm，LAST_CHECK response; repeated candidate explanation loop）：原调用 2048 tokens/truncated=True。2048 回放 tokens=2048, trunc=True, valid=False, action=no-action, 与原输出 exact=True。4096 回放 tokens=966, trunc=False, valid=True, action=verdict Fake/Not tampered, 退化循环=False, 与2048 前缀一致=427 chars。
- **C_eb016edited_post_probe_turn2**（vllm，post_tool_analysis; same turn truncated twice before valid retry）：原调用 2048 tokens/truncated=True。2048 回放 tokens=2048, trunc=True, valid=False, action=no-action, 与原输出 exact=True。4096 回放 tokens=4096, trunc=True, valid=False, action=no-action, 退化循环=True, 与2048 前缀一致=3705 chars。
