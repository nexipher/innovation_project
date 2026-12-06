# Deep evidence SFT — representative trajectories (revised)

每类两条，共六条。完整图像、实际投递的 TruFor 异常图/可靠性图和修订后目标答复
在同一审核页中；图片使用本目录下的相对路径，GitHub 可直接查看。

## 强证据支持局部编辑

- [`autosplice__40745__1__q95`](audit/strong.md#autosplice__40745__1__q95)：
  去掉“整图是局部拼接图”的旧先验；按 TruFor 箭头牌和 PIM 整块牌组证据，
  只确认牌组区域 Tampered，并把 bbox 改为 PIM 高响应区。
- [`autosplice__54029__1__q95`](audit/strong.md#autosplice__54029__1__q95)：
  局部只确认右侧白色衣物；PROBE 0.7219 的弃权理由改为“未校准整图判别分，
  局部编辑可能抬升该分数”。

审核页：[`audit/strong.md`](audit/strong.md)

## 具体同区反证

- [`autosplice__67006__authentic__q95`](audit/counter.md#autosplice__67006__q95)：
  替换原先的孔雀图 SD14/084_sdv4_00020。真实 AutoSplice Authentic 肖像，
  TruFor 峰值 0.812 落在眼镜框/镜片边缘和帽檐阴影，局部 Not tampered。
- [`autosplice__65547__authentic__q95`](audit/counter.md#autosplice__65547__q95)：
  肩部/衣领高响应可落到衣物褶皱和墙面交界，但可靠性中等、缺少内容边界，
  目标保留 Uncertain。

审核页：[`audit/counter.md`](audit/counter.md)

## 歧义 / 补测与直接结案

- [`autosplice__60430__1__q95`](audit/ambiguous.md#autosplice__60430__1__q95)：
  真实 PIM 补测控制。TruFor 只覆盖右手腕/手表；目标轮只引用已收到的 TruFor，
  PIM 当时仍可调用。
- [`autosplice__55749__0__q95`](audit/ambiguous.md#autosplice__55749__0__q95)：
  真实单专家直接结案控制。原拟写 PIM 调用因理由与已收到证据相反而撤销，
  使用同一轨迹的 final 目标。

审核页：[`audit/ambiguous.md`](audit/ambiguous.md)

## 新版总体真伪口径

逐条旧/新总体标签、控制器整图字段和理由变化见
[`overall_truth_revision_audit.md`](overall_truth_revision_audit.md)。
模型目标只写总体 verdict、局部结论、定位和依据；`whole_image_generation`
由控制器按总体 verdict 同步。40745、45749、45914、56646 均为总体 Fake、
局部 Tampered，原始来源真值仍为 Real。
