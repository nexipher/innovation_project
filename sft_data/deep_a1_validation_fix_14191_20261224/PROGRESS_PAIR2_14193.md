# §14.193 跨域80图配对批次 2/4：pilot50 batch2（25 图，B0/B1）

- **B0 main fbe1c65b**：25/25，0失败，wall1062.523s（run_meta wall? 见 batch_status）；产物 `cross_domain80/B0_main/pilot50/batch2/`。
- **B1 A1-Fix**：25/25，0失败，wall1000.644s（原始运行）；产物 `cross_domain80/B1_A1Fix/pilot50/batch2/`。
- **发现并修复 §14.191 hotfix2**：B1 样本 `1002b0012ba52394e29a` 原始输出“PROBE 工具返回整图 AI 生成类预测概率 0.251（低于其诊断阈值 0.5）…”被旧 ledger 误报 `misattributed_field`（0.251 raw_metric 被当 threshold），导致旧版 extra final-only 纠正失败；该 bug 在旧 d1d347cf 也存在。修复 `_number_field_role` 忽略实测值后含比较词的括号阈值提示（`7fc5e05b`），保留 0.5 合法阈值引用；历史回放额外移除 6 条同类历史 misattributed_field 误报（总计 removed 15 misattributed_value + 8 misattributed_field，无新增误报）。用 `7fc5e05b` 重跑该单样本（wall77.71s）：输出仍 Real/Not tampered（truth Fake/Tampered），`verdict_accepted=true`、validation pass、synthesis completed；旧失败 trace/record 归档到 `B1_A1Fix/pilot50/archive_pre_hotfix_1002/`，新 trace/record 合并回 batch2 records（25条），不重跑其余49条（均无 validation-trigger 路径且提示/代码行为不变）。
- **累计配对统计（pilot50 50 图，非主指标76；包含 CORD4 观察样本 truth=None 不计对）**：B0 overall25/50、local24/50、0 not_accepted；B1 overall23/50、local19/50、0 not_accepted（hotfix 后）。分数据集（overall/local 正确）：B0 COVERAGE 7/7、DocTamper 1/1、FakeFlickr 12/11、OpenForensics 5/5；B1 COVERAGE 6/5、DocTamper 1/1、FakeFlickr 11/8、OpenForensics 5/5。
- **进度**：已完成 pair1+pair2=100/160 运行记录（B0/B1各50）；继续 eval30 standardized batch1/2（15/15 图 ×2臂）。累计运行 elapsed 约4061.4s。
