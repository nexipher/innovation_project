# AutoSplice 可见局部疑点盲评

## 本地入口

直接双击/打开本目录的 `index.html` 即可，不需要联网或服务器：

```
sft_data/autosplice_visible_fast_20261201/review/index.html
```

如果浏览器不允许 `file://` 页面保存 localStorage，可在项目根目录运行
`python -m http.server 8000`，再打开
`http://localhost:8000/sft_data/autosplice_visible_fast_20261201/review/`。

- 第一部分：25 张打乱单图（20 张局部编辑候选 + 5 张未编辑真图），不显示标签、原图、掩码；点击图中位置并填写依据。标注保存在浏览器 localStorage，可导出 JSON。
- 第二部分：按样本 ID 展示编辑前、编辑后、掩码和掩码叠加；43680/42724 作为已知案例单列。
- 数据：`manifest.json`、`samples.csv`、`part1_blind.json`；图片在 `assets/`。
- 选样只使用 dev split、caption/编辑类型、mask 大小和目视异常；未读取 PROBE/TruFor/PIM 分数。
- 排除：SFT 训练源、200 图 dev、30 图验证、43680/42724、此前 20 图对照的 8 个源。
