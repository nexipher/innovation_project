# 首调诊断：Base / LoRA × 无提示 / 有提示

10 张编辑图；有提示组只在用户输入加入盲审坐标与可见线索，不含结论、mask、配对或分数；只解析首个有效动作，不执行专家。无提示组复用已有 `fast_run` / `lora_eval`。

## 汇总

| 组 | 首调 probe | 首调 trufor | 直接 verdict | 无动作 |
|---|---:|---:|---:|---:|
| Base 无提示 | 10 | 0 | 0 | 0 |
| Base 有提示 | 2 | 8 | 0 | 0 |
| LoRA 无提示 | 10 | 0 | 0 | 0 |
| LoRA 有提示 | 2 | 8 | 0 | 0 |

- Base 有提示后改为首调局部：**8/10**。
- LoRA 有提示后改为首调局部：**8/10**。
- LoRA 相对 Base 有提示的额外局部首调：**+0**。

## 逐图

| sample | Base 无提示 | Base 有提示 | LoRA 无提示 | LoRA 有提示 |
|---|---|---|---|---|
| `39579_0` | probe | trufor | probe | trufor |
| `41234_0` | probe | probe | probe | probe |
| `45269_0` | probe | trufor | probe | trufor |
| `51264_0` | probe | trufor | probe | trufor |
| `53969_2` | probe | trufor | probe | trufor |
| `54297_0` | probe | trufor | probe | trufor |
| `62070_0` | probe | probe | probe | probe |
| `68471_1` | probe | trufor | probe | trufor |
| `69776_0` | probe | trufor | probe | trufor |
| `70091_0` | probe | trufor | probe | trufor |
