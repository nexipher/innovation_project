# V0 / V1 / V2 三版本离线回放对比 — §14.199.2a 补修

口径：V0=§14.196 原始 main 的正式接受状态（从 §14.198 冻结 traces 读取）；V1=`c896c724` 首版修复回放（archive）；V2=本次补修回放。均为 verdict-layer 离线口径，不是重新运行模型的正式成绩。

## 总览

| 版本 | pass | fail | 说明 |
|---|---|---|---|
| V0 | 543 | 17 | 原始正式接受/17例系统失败 |
| V1 | 524 | 36 | pass→pass 515/fail→pass 9/fail→fail 8/pass→fail 28 |
| V2 | 532 | 28 | pass→pass 521/fail→pass 11/fail→fail 6/pass→fail 22 |

## 按 arm

| arm | V0 pass/fail | V1 pass/fail | V2 pass/fail | V2 分类 |
|---|---|---|---|---|
|A0|137/3|137/3|137/3|{'pass->pass': 137, 'fail->fail': 3}|
|A1|134/6|137/3|138/2|{'pass->pass': 134, 'fail->fail': 2, 'fail->pass': 4}|
|B0|140/0|135/5|135/5|{'pass->pass': 135, 'pass->fail': 5}|
|B1|132/8|115/25|122/18|{'pass->pass': 115, 'pass->fail': 17, 'fail->pass': 7, 'fail->fail': 1}|

## 按实验组

| 组 | n | V0 pass/fail | V1 pass/fail | V2 pass/fail |
|---|---|---|---|---|
|cross80|320|311/9|307/13|310/10|
|orig60|240|232/8|217/23|222/18|

## V1→V2 变化（8 会话）

| arm | sample_id | V1 | V2 | 原因 |
|---|---|---|---|---|
|A1|d63c8cc7cb09a772fc2c|fail->fail|fail->pass|F17-09 跨专家回指：其响应 0.587 归属 PIM c4 而非 TruFor c1；V2 回指解析通过，误拒消除。|
|B1|11875088637fdf1f488b|pass->fail|pass->pass|明确先写 PIM 尚未测量，再以‘根据规则’引出规则后果（仅表示缺少…不能否定 TruFor），属条件规则复述而非既成测量声明；V2 放行，V1 为误拒。|
|B1|779d011aa66b4a08b65e|pass->fail|pass->pass|明确先写 PIM 尚未测量，再以‘根据共享规则’引出规则后果，属条件规则复述而非既成测量声明；V2 放行，V1 为误拒。|
|B1|autosplice__55762__authentic|pass->fail|pass->pass|明确先写 PIM 尚未测量，再以‘根据共享规则’引出规则后果，属条件规则复述而非既成测量声明；V2 放行，V1 为误拒。|
|B1|columbia__canong3_kodakdcs330_sub_13__authentic|fail->fail|fail->pass|F17-13 PIM句为明确‘尚未测量+根据共享规则’条件规则复述，V2放行（同时primary_evidence规范化通过）。|
|B1|columbia__canong3_kodakdcs330_sub_18__authentic|pass->fail|pass->pass|reasoning 命中句明确先写 PIM 尚未测量并以‘根据规则’引出规则后果，V2 放行（V1 为误拒）；但 verdict.report 改写为‘PIM 尚未测量，但未在原请求区域复现异常，不能直接否定…’，省略‘根据规则’，报告措辞仍需人工确认是否清除歧义。|
|B1|eb_gen_110_gecko__edited|pass->fail|pass->pass|明确先写 PIM 尚未测量，再以‘根据规则’引出规则后果，属条件规则复述而非既成测量声明；V2 放行，V1 为误拒。|
|B1|genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95|pass->fail|pass->pass|明确先写 PIM 未被调用，再以‘根据系统提示’引出规则后果，属条件规则复述而非既成测量声明；V2 放行，V1 为误拒。|

## 一致性检查

```json
{
 "total": 560,
 "total_expected": 560,
 "total_ok": true,
 "arm_totals": {
  "A0": 140,
  "A1": 140,
  "B0": 140,
  "B1": 140
 },
 "arm_totals_ok": true,
 "status_sums": {
  "v0": 560,
  "v1": 560,
  "v2": 560
 },
 "status_sums_ok": true,
 "v2_summary_matches_replay_json": true,
 "v1_summary_matches_archived_json": true
}
```

## A1 快判 / B0 深判单独情况

- A1 fast：V0 {'pass': 134, 'fail': 6}；V1 {'pass': 137, 'fail': 3}；V2 {'pass': 138, 'fail': 2}；V2 分类 {'pass->pass': 134, 'fail->fail': 2, 'fail->pass': 4}。V2 的 4 例 fail→pass 为 F17-05/06/08/09；2 例 fail→fail 为 F17-04/07；无 pass→fail。
- B0 deep：V0 {'pass': 140}；V1 {'pass': 135, 'fail': 5}；V2 {'pass': 135, 'fail': 5}；V2 分类 {'pass->pass': 135, 'pass->fail': 5}。V2 的 5 例 pass→fail 为 3 例 certainty schema 违规 + 2 例未调用 PIM 真实事实错误；无 fail→pass（V0 无 B0 系统失败），无新增误拒。
- A0：V2 无变化（137 pass / 3 fail）；B1：V2 从 115/25 改善到 122/18，fail→pass 7（含 F17-09/13/17 等及 6 条规则复述放行中的部分），pass→fail 17。
