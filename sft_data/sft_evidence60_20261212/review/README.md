# §14.126 SFT 审核工作台

入口：`review/index.html`（直接双击/浏览器打开，无需服务器）。
全部图片使用相对路径；页面内嵌 `samples.json` 数据，便于从 GitHub 拉取后本地打开。

## 内容

- 60 条候选轨迹；数据集 {'AutoSplice': 43, 'GenImage': 17}；主要能力 {'C': 20, 'B': 20, 'A': 20}。
- 首调 {'trufor': 25, 'probe': 22, 'pim': 13}；调用数 {1: 11, 3: 8, 2: 41}；最终 {'Fake': 37, 'Real': 19, 'Uncertain': 4}；局部 {'Tampered': 28, 'Not tampered': 19, 'Uncertain': 13}。
- 来源：{'new_this_round': 54, 'old_candidate_reuse': 6}。

## 审核

逐条可选通过/需修改/排除/已修改/待审核并写备注；草稿存浏览器 localStorage，
导出 JSON 后即可交给后续脚本/人工汇总。真值、mask 与模型可见内容分开显示。
