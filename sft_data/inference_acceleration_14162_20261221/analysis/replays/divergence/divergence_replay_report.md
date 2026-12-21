# §14.162 代表性分歧调用固定前缀回放与候选 token logprob

输入由 §14.161 A/B 首调 trace 重建（prompt_sha256 与轨迹一致）；固定前缀为 A/B 原始输出首个不同 token 之前的共同 token 序列。
诊断用途，不改变模型或策略。Transformers=原始串行后端；vLLM=c4+Prefix Cache 兼容配置的单请求回放服务。

| case | 共同前缀tok | token_A | token_B | prompt-only top1 T/V | 固定前缀 top1 T/V | T logp(A/B)/gap/margin | V logp(A/B)/gap/margin | near-boundary T/V | 贪心续写分支匹配 T(A/B) V(A/B) |
|---|---:|---|---|---|---|---|---|---|---|---|
| autosplice41587_edited | 66 | '未'(id=38342) | '无'(id=42192) | '<'(id=27) / '<'(id=27) | '未'(id=38342) / '无'(id=42192) | -1.1911/-1.1911/0.0000/0.0000 | -1.1931/-0.9431/0.2500/-0.2500 | True/True | T 62/0 V 62/0 |
| eb026_bird_edited | 62 | '在'(id=18493) | '或'(id=57191) | '<'(id=27) / '<'(id=27) | '在'(id=18493) / '或'(id=57191) | -0.6537/-1.1537/0.5000/0.5000 | -1.1404/-0.8904/0.2500/-0.2500 | False/True | T 48/0 V 0/50 |
| eb081_ostrich_edited | 112 | '足球'(id=102096) | '草坪'(id=114826) | '<'(id=27) / '<'(id=27) | '草坪'(id=114826) / '草坪'(id=114826) | -1.2528/-1.2528/0.0000/0.0000 | -1.5542/-1.0542/0.5000/-0.5000 | True/False | T 34/0 V 0/46 |
| autosplice55762_edited | 166 | '物理'(id=102462) | '场景'(id=102122) | '<'(id=27) / '<'(id=27) | '场景'(id=102122) / '场景'(id=102122) | -1.2970/-1.2970/0.0000/0.0000 | -1.2721/-1.2721/0.0000/0.0000 | True/True | T 0/45 V 6/0 |
| autosplice67476_edited | 113 | '局部'(id=106304) | '编辑'(id=57019) | '<'(id=27) / '<'(id=27) | '局部'(id=106304) / '编辑'(id=57019) | -0.8611/-1.1111/0.2500/0.2500 | -1.0706/-0.9456/0.1250/-0.1250 | True/True | T 82/0 V 81/0 |

## 逐例解读

- **autosplice41587_edited**（共同前缀 66 tokens / 140 chars；A 下一 token='未'(id=38342)，B 下一 token='无'(id=42192)）：固定前缀后 T top1='未'(id=38342)、V top1='无'(id=42192)；T top1-top2 logprob gap=0.0，V gap=0.25，T margin(A-B)=0.0，V margin(A-B)=-0.25；top1是否A/B：T True/False，V False/True；32-token贪心续写与A/B原始分支匹配字符数：T 62/0，V 62/0。
- **eb026_bird_edited**（共同前缀 62 tokens / 124 chars；A 下一 token='在'(id=18493)，B 下一 token='或'(id=57191)）：固定前缀后 T top1='在'(id=18493)、V top1='或'(id=57191)；T top1-top2 logprob gap=0.5，V gap=0.25，T margin(A-B)=0.5，V margin(A-B)=-0.25；top1是否A/B：T True/False，V False/True；32-token贪心续写与A/B原始分支匹配字符数：T 48/0，V 0/50。
- **eb081_ostrich_edited**（共同前缀 112 tokens / 222 chars；A 下一 token='足球'(id=102096)，B 下一 token='草坪'(id=114826)）：固定前缀后 T top1='草坪'(id=114826)、V top1='草坪'(id=114826)；T top1-top2 logprob gap=0.0，V gap=0.5，T margin(A-B)=0.0，V margin(A-B)=-0.5；top1是否A/B：T False/True，V False/True；32-token贪心续写与A/B原始分支匹配字符数：T 34/0，V 0/46。
- **autosplice55762_edited**（共同前缀 166 tokens / 278 chars；A 下一 token='物理'(id=102462)，B 下一 token='场景'(id=102122)）：固定前缀后 T top1='场景'(id=102122)、V top1='场景'(id=102122)；T top1-top2 logprob gap=0.0，V gap=0.0，T margin(A-B)=0.0，V margin(A-B)=0.0；top1是否A/B：T False/True，V False/True；32-token贪心续写与A/B原始分支匹配字符数：T 0/45，V 6/0。
- **autosplice67476_edited**（共同前缀 113 tokens / 212 chars；A 下一 token='局部'(id=106304)，B 下一 token='编辑'(id=57019)）：固定前缀后 T top1='局部'(id=106304)、V top1='编辑'(id=57019)；T top1-top2 logprob gap=0.25，V gap=0.125，T margin(A-B)=0.25，V margin(A-B)=-0.125；top1是否A/B：T True/False，V False/True；32-token贪心续写与A/B原始分支匹配字符数：T 82/0，V 81/0。
