# 20 张图 fast/deep 配对对照

- 样本：8 对 AutoSplice 同源（真图 + 局部篡改）+ 4 张 GenImage 生成图；配对/mask 只用于离线统计。
- fast：10/20 判对，弃权 3，调用 22，总耗时 361.9 s。
- deep：12/20 判对，弃权 3，调用 40，总耗时 1057.1 s。
- fast 比 deep 少调用 18 次（45.0%），少耗时 695.2 s（65.8%）。

## 指标

| 指标 | fast | deep |
|---|---:|---:|
| 总体判对/20 | 10 | 12 |
| 弃权 | 3 | 3 |
| coverage | 0.85 | 0.85 |
| 真图误报/8 | 2 | 3 |
| 篡改图总体漏检/8 | 7 | 5 |
| 生成图检出/4 | 4 | 4 |
| 调用总数/均值 | 22/1.1 | 40/2 |
| 总耗时/均值 | 361.9/18.09 | 1057.1/52.85 |

## 逐图

| sample | 类别 | PROBE | TruFor | fast 调用/轮次/判定 | deep 调用/轮次/判定 | 改变 |
|---|---|---:|---:|---|---|---|
| `pair_72394_authentic` | authentic | 0.0316 | 0.2298 | probe_dino_expert / 2 / **Real** | probe_dino_expert→trufor_expert / 4 / **Real** | False |
| `pair_72394_forged` | forged | 0.0452 | 0.2852 | probe_dino_expert→trufor_expert / 4 / **Uncertain** | trufor_expert→probe_dino_expert / 5 / **Real** | True |
| `pair_55810_authentic` | authentic | 0.0008 | 0.1156 | probe_dino_expert / 3 / **Real** | trufor_expert→probe_dino_expert / 4 / **Real** | False |
| `pair_55810_forged` | forged | 0.0025 | 0.9873 | probe_dino_expert / 2 / **Real** | probe_dino_expert→trufor_expert / 4 / **Fake** | True |
| `pair_53693_authentic` | authentic | 0.0011 | 0.2843 | probe_dino_expert / 2 / **Real** | probe_dino_expert→trufor_expert / 4 / **Real** | False |
| `pair_53693_forged` | forged | 0.0012 | 0.5517 | probe_dino_expert / 3 / **Real** | probe_dino_expert→trufor_expert / 5 / **Uncertain** | True |
| `pair_41145_authentic` | authentic | 0.7138 | 0.2339 | probe_dino_expert / 2 / **Fake** | probe_dino_expert→trufor_expert / 5 / **Fake** | False |
| `pair_41145_forged` | forged | 0.3303 | 0.5488 | probe_dino_expert / 3 / **Real** | probe_dino_expert→trufor_expert / 4 / **Real** | False |
| `pair_67038_authentic` | authentic | 0.0002 | 0.1401 | probe_dino_expert / 3 / **Real** | probe_dino_expert→trufor_expert / 4 / **Real** | False |
| `pair_67038_forged` | forged | 0.0004 | 0.9911 | probe_dino_expert / 2 / **Real** | probe_dino_expert→trufor_expert / 4 / **Fake** | True |
| `pair_54540_authentic` | authentic | 0.9962 | 0.1686 | probe_dino_expert / 2 / **Fake** | probe_dino_expert→trufor_expert / 4 / **Fake** | False |
| `pair_54540_forged` | forged | 0.9843 | 0.9736 | probe_dino_expert→trufor_expert / 4 / **Uncertain** | probe_dino_expert→trufor_expert / 4 / **Fake** | True |
| `pair_59071_authentic` | authentic | 0.7734 | 0.3537 | probe_dino_expert / 2 / **Uncertain** | probe_dino_expert→trufor_expert / 3 / **Fake** | True |
| `pair_59071_forged` | forged | 0.8832 | 0.9384 | probe_dino_expert / 2 / **Fake** | probe_dino_expert→trufor_expert / 6 / **Uncertain** | True |
| `pair_55526_authentic` | authentic | 0.0019 | 0.2234 | probe_dino_expert / 2 / **Real** | probe_dino_expert→trufor_expert / 4 / **Real** | False |
| `pair_55526_forged` | forged | 0.0010 | 0.9866 | probe_dino_expert / 3 / **Real** | trufor_expert→probe_dino_expert / 5 / **Uncertain** | True |
| `gen_adm_508` | generated | 0.9999 | 0.0812 | probe_dino_expert / 2 / **Fake** | probe_dino_expert→trufor_expert / 4 / **Fake** | False |
| `gen_biggan_538` | generated | 0.9906 | 0.1862 | probe_dino_expert / 2 / **Fake** | probe_dino_expert→trufor_expert / 4 / **Fake** | False |
| `gen_midjourney_165` | generated | 0.9999 | 0.2665 | probe_dino_expert / 2 / **Fake** | trufor_expert→probe_dino_expert / 5 / **Fake** | False |
| `gen_sd15_352` | generated | 1.0000 | 0.6583 | probe_dino_expert / 2 / **Fake** | probe_dino_expert→trufor_expert / 4 / **Fake** | False |

## 快判低 PROBE 判 Real、深判补测挽回

- fast 在 PROBE<0.5 的篡改图上判 Real：**5** 条；其中 deep 改为 Fake：**2** 条。
  - `pair_55810_forged`：PROBE 0.0025，fast Real；deep Fake，TruFor 0.9873，调用 1→2。
  - `pair_53693_forged`：PROBE 0.0012，fast Real；deep Uncertain，TruFor 0.5517，调用 1→2。
  - `pair_41145_forged`：PROBE 0.3303，fast Real；deep Real，TruFor 0.5488，调用 1→2。
  - `pair_67038_forged`：PROBE 0.0004，fast Real；deep Fake，TruFor 0.9911，调用 1→2。
  - `pair_55526_forged`：PROBE 0.0010，fast Real；deep Uncertain，TruFor 0.9866，调用 1→2。

## 深判额外调用

- deep 比 fast 多调用：**18/20** 条；总体结论改变：**8** 条；结论不变但调用更多：**12** 条。
  - `pair_72394_forged`：Uncertain → Real；fast probe_dino_expert→trufor_expert，deep trufor_expert→probe_dino_expert。
  - `pair_55810_forged`：Real → Fake；fast probe_dino_expert，deep probe_dino_expert→trufor_expert。
  - `pair_53693_forged`：Real → Uncertain；fast probe_dino_expert，deep probe_dino_expert→trufor_expert。
  - `pair_67038_forged`：Real → Fake；fast probe_dino_expert，deep probe_dino_expert→trufor_expert。
  - `pair_54540_forged`：Uncertain → Fake；fast probe_dino_expert→trufor_expert，deep probe_dino_expert→trufor_expert。
  - `pair_59071_authentic`：Uncertain → Fake；fast probe_dino_expert，deep probe_dino_expert→trufor_expert。
  - `pair_59071_forged`：Fake → Uncertain；fast probe_dino_expert，deep probe_dino_expert→trufor_expert。
  - `pair_55526_forged`：Real → Uncertain；fast probe_dino_expert，deep trufor_expert→probe_dino_expert。

## 三问结论

1. **快判低 PROBE 提前判 Real**：8 张篡改图中有 **5** 张 fast 在 PROBE<0.5 时判 Real
   （55810、53693、41145、67038、55526）。deep 补 TruFor 后：55810、67038 改为
   Fake（TruFor 0.987）；53693、55526 改为 Uncertain；41145 仍为 Real（TruFor 0.549）。
   即补测挽回了 2/5，另外 2 张只是从错误 Real 变为弃权，1 张仍漏检。
2. **深判额外调用的作用**：deep 比 fast 多调用 18/20 条；总体结论改变 8 条。
   - 改对：55810、67038（Real→Fake）、54540（Uncertain→Fake）。
   - 改错：72394（Uncertain→Real）、59071 authentic（Uncertain→Fake）、
     59071 forged（Fake→Uncertain）。
   - 只完成分项/仍错：53693、55526（Real→Uncertain），41145（仍 Real）。
   - 结论不变但多调用：12 条。
   综合说明方面：55810/67038 正确区分“PROBE 低分整图真实 + TruFor 高响应局部篡改”；
   54540/59071 authentic 正确分出 local Not tampered，但仍把 PROBE 高分当作整图
   AI-generated，总体误报；59071 forged 正确指出 TruFor 高响应是低可靠候选、未当作
   证明，但最终弃权；72394 两个测量都低，deep 仍判 Real，coverage failed；
   55526 识别 TruFor 高响应但要求具体内容证据，最终 Uncertain。
3. **快判节省**：fast 22 次调用 / 361.9 s；deep 40 次 / 1057.1 s。fast 少 18 次
   （45.0%）、少 695.2 s（65.8%）。但 fast 总体 10/20，低于 deep 12/20；真图误报
   2/8（deep 3/8），篡改图漏检 7/8（deep 5/8），弃权均 3，生成图均 4/4。快判更便宜，
   但局部召回明显不足；深判只带来 +2 总体，且出现新的误报/改错。
