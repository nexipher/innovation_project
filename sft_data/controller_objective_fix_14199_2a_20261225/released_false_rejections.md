# V1 误拒、V2 放行的规则复述案例（6 条）

均来自 V1 `c896c724` 的 pass→fail 新增拒绝；V2 在没有改提示词/模型的前提下，修正未调用专家阴性结果校验的完整上下文判断后放行。

| arm | sample_id | review_category | false_reject | manual | sentence |
|---|---|---|---|---|---|
|B1|11875088637fdf1f488b|条件规则复述|True|False|PIM 尚未测量，但根据规则，PIM 未在原请求区域复现异常，仅表示缺少第二位专家的同区支持，不能据此否定 TruFor 的独立证据|
|B1|779d011aa66b4a08b65e|条件规则复述|True|False|PIM 尚未测量，但根据共享规则，PIM 未在原请求区域复现异常，不能据此否定 TruFor 的独立证据|
|B1|autosplice__55762__authentic|条件规则复述|True|False|PIM 尚未测量，但根据共享规则，PIM 未在原请求区域复现异常，不能据此否定 TruFor 的独立证据|
|B1|eb_gen_110_gecko__edited|条件规则复述|True|False|PIM 尚未测量，但根据规则，PIM 未在原请求区域复现异常，不能直接否定 TruFor 的独立证据|
|B1|genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95|条件规则复述|True|False|本会话中，PIM 未被调用，但根据系统提示，PIM 未在原请求区域复现异常，仅表示缺少第二位专家的同区支持，不能据此否定 TruFor 的独立证据|
|B1|columbia__canong3_kodakdcs330_sub_18__authentic|条件规则复述|True|True|PIM 尚未测量，但根据规则，PIM 未在原请求区域复现异常，不能直接否定 TruFor 的独立证据|

## 逐条说明

- **B1 11875088637fdf1f488b**: 明确先写 PIM 尚未测量，再以‘根据规则’引出规则后果（仅表示缺少…不能否定 TruFor），属条件规则复述而非既成测量声明；V2 放行，V1 为误拒。
- **B1 779d011aa66b4a08b65e**: 明确先写 PIM 尚未测量，再以‘根据共享规则’引出规则后果，属条件规则复述而非既成测量声明；V2 放行，V1 为误拒。
- **B1 autosplice__55762__authentic**: 明确先写 PIM 尚未测量，再以‘根据共享规则’引出规则后果，属条件规则复述而非既成测量声明；V2 放行，V1 为误拒。
- **B1 eb_gen_110_gecko__edited**: 明确先写 PIM 尚未测量，再以‘根据规则’引出规则后果，属条件规则复述而非既成测量声明；V2 放行，V1 为误拒。
- **B1 genimage__Real__eb70b946-fed2-48de-a2ec-8baa87e92ac8__q95**: 明确先写 PIM 未被调用，再以‘根据系统提示’引出规则后果，属条件规则复述而非既成测量声明；V2 放行，V1 为误拒。
- **B1 columbia__canong3_kodakdcs330_sub_18__authentic**: reasoning 命中句明确先写 PIM 尚未测量并以‘根据规则’引出规则后果，V2 放行（V1 为误拒）；但 verdict.report 改写为‘PIM 尚未测量，但未在原请求区域复现异常，不能直接否定…’，省略‘根据规则’，报告措辞仍需人工确认是否清除歧义。
