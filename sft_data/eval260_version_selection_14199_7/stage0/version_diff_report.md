# §14.199.7 Stage 0 版本恢复与差异审计报告

- 生成时间：2026-12-25T23:07:17+08:00
- 当前分支：`codex/controller-objective-validation-fix`；基础提交 `82ac0207`；Stage 0 配置提交见 git log。
- 未运行模型/专家/GPU；本阶段只做版本恢复、提示/代码快照、匿名清单与隔离证明。

## 1. 四组定义与统一工程基线

| 组别 | 版本来源 | 模式 | 实际运行 prompt sha16 | 处理 |
|---|---|---|---|---|
| A1 | §14.197 A1 fast 策略（§14.198 历史候选） | fast | `eca8554513fb3487` | 恢复为 A1 策略 + §14.199.2c 统一协议/提示清理（A2 表面）+ §14.199.4/5/6 通用工程修复；实际运行 |
| A3 | §14.199.4 A3 fast 策略 | fast | `de043e128315ba4f` | 当前分支 `82ac0207` fast；实际运行 |
| B0 | §14.196 B0 deep 策略（§14.198 基线） | deep | `21814714f746a70f` | 与 B2 在统一工程后完全等价；合并到共享组 `B0B2`，不重复运行 |
| B2 | §14.199.3 B2 deep 候选 | deep | `21814714f746a70f` | 当前分支 `82ac0207` deep；合并到共享组 `B0B2`，结果复用 |

统一应用（所有版本共享）的通用工程修复：
- §14.199.2a/2b：公共控制器客观校验、语言边界、失败状态记录、测量状态/ certainty/ report 原文保护/最终标签一致性。
- §14.199.2c：统一输出协议与 Parser（`<planning>+call` / `<reasoning>+verdict`）、协议冲突提示清理、PIM map-only 事实描述、`primary_evidence` schema 与校验一致、独立 synthesis 统一为 `aad42ae1eeb5f3dd`（历史 A1 的 `476b1bfb` 不再保留，属统一工程表面）。
- §14.199.4：已测量历史性能字段引用与跨分句归属校验修复（NSF-02/03）；A3 快判策略改动只作用于 A3。
- §14.199.5：e110/ba073 两处客观校验误拒修复。
- §14.199.6：BG-01 工具返回/失败/跳过/强制结案后的预算上下文同步与状态提示预算动作一致性。
- A1 额外仅移植协议形式修复：fast Real 复核提示与 fast `_state_note` 结案格式改为统一 wrapper，保留 A1 原策略措辞；不移植 A3 低 PROBE/强候选/PIM 复核/合并局部提示等策略。

## 2. 历史保留与统一项

### A1
- 历史快照（§14.197/§14.198）：prompt `bbe0e3e86fce3431`，初始请求 `fcc1d57126eb6a80`，独立 synthesis `476b1bfb677b9414`，旧 Parser；历史上产生 195 次格式重试，主因旧提示/初始任务要求“只交付 verdict”与统一协议冲突。
- 统一后：A1 策略主体、PROBE 低分/Real 方向、legacy fast 证据 token、原始候选字段、fast 局部提示与 A1 状态/核查策略保留；协议/初始任务/事实描述/synthesis 使用 §14.199.2c 统一表面，故 prompt `eca8554513fb3487`、初始请求 `abeb321d96b5d2b9`、synthesis `aad42ae1eeb5f3dd`。
- A1 运行时以 `1f6b7e1d` 为策略基线，仅复制当前通用 `evidence_ledger.py`、`validation_pipeline.py` 与 BG-01/协议 wrapper 补丁（`stage0/code/a1_universal_fix.patch`）。

### A3
- 当前 `82ac0207` fast：A3 §14.199.4 快判策略包（低 PROBE 统一语义、强候选预计算字段、PIM 自主复核提示、合并局部复核提示、fast 状态/Real 复核整理），prompt `de043e128315ba4f`，初始/ synthesis 同统一表面。

### B0 / B2
- 历史 B0：prompt `8270f418371e3fea`，初始 `a5ea475da695c1f0`，synthesis `aad42ae1eeb5f3dd`。
- §14.199.2c 对 deep prompt 的差异仅为统一协议段、PIM 无图级分数/无可靠性的事实描述纠正、`primary_evidence` schema 一致性、rule7 作用域澄清，不改变深判策略；deep 初始与 synthesis 字节不变。
- §14.199.3 B2 继承 B0 深判策略；§14.199.4 提交 `8ccbfa58` 明确未改 deep 策略/证据投递/synthesis；§14.199.5/6 通用修复同时作用于两种模式。
- 因此在统一工程后 B0 与 B2 的代码、提示、初始消息、synthesis、代表输入行为完全一致：提示 hash 均 `21814714f746a70f`，代表 B2 历史 trace 上当前 deep 与 A1 运行时 deep 的证据 token 与状态提示逐字节一致，且当前 deep 精确复现 B2 存储内容。合并为 `B0B2`，Stage 4 只运行一次，Stage 5 复用。

## 3. 提示/代码差异证明

- A1 vs A3 system prompt：A1 `34191 chars / eca8554513fb3487`，A3 `25223 chars / de043e128315ba4f`；差异文件 `stage0/diff/A1_vs_A3_fast_system.patch`。
- 初始用户请求：A1/A3 相同 `abeb321d96b5d2b9`（204 chars 含 `<image>`），差异仅在策略提示，不是输入任务。
- A1 vs A3 运行时不同文件（7 个）：`mllm/evidence_semantics.py`, `mllm/legacy_fast_policy.py`, `mllm/message_builder.py`, `state_machine/candidate_policy.py`, `state_machine/controller.py`, `state_machine/evidence_tokenizer.py`, `utils/coverage.py`；其余共享通用校验/协议/状态/合成文件一致。
- 代表 A3 历史 trace 对照：证据 token 0/5 相同（A3 新语义按预期不同）；状态提示 0/5 相同（A3 策略/协议已变化）；A3 当前运行时可复现存储 token 5/5、存储状态 5/5。
- 代表 B2 历史 trace 对照：当前 deep vs A1 运行时 deep 证据 token 6/6 相同；状态提示 6/6 相同；当前 deep 复现 B2 存储 token 6/6、状态 6/6。
- 等价性 JSON：`stage0/proof/B0_B2_equivalence.json`；A1/A3 输入差异：`stage0/proof/A1_vs_A3_input_diff.json`；完整指纹：`stage0/proof/fp_*.json`。

## 4. 实验实际比较的变量

- A1 vs A3（同 fast 运行配置、同统一协议/客观校验/BG-01/工具池/预算/初始输入/synthesis）：实际变量是 §14.199.4 A3 快判策略包及其对应模型可见提示/证据表达。
- B0/B2（共享 deep 运行）vs fast 组：模式策略差异，不用于回答 B0 vs B2 的新260差；B0/B2 新260按等价合并报告同一结果，历史140的 B0 vs B2 差异保留在既有报告中。
- 不针对260真值调整策略/阈值/提示；所有组使用同一标准化图片与同一三专家缓存，仅模型实际调用后投递证据。

## 5. 数据与输入核对

- 数据目录：`/root/autodl-tmp/innovation_project/dataset/eval260_standardized`；260 张、13 批×20，inputs SHA-256 `5fe3906a8576c1bf...`。
- 正式250（R70/G50/T80/E50）、隔离237（排除12 SFT同源 + 1 history200 近重复）、CORD10 观察；全260镜像文件 SHA-256 与 dims 全部通过。
- 匿名清单仅含 `sample_id/path/batch/order` 与兼容字段 `label: null`；离线真值存于 `manifests/offline_truth_14199_7.json`。
- 版本隔离：A1 运行时目录与当前代码根独立，所有模块路径断言在各自 root 下；B0B2 共用当前 deep 运行时；A1/A3 prompt/evidence 指纹按预期差异并经核对。

## 6. 结论

Stage 0 通过：A1/A3 可开展真实快判对照；B0/B2 在统一工程下完全等价，合并为 `B0B2` 只运行一次并在四组交付中复用。实际执行 3 个独立组 × 260 = 780 次真实会话（对应名义四组 1040 次，B0/B2 各复用 260 次）。
