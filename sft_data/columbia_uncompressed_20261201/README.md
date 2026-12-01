# Columbia Uncompressed 外部对照（待数据上传）

状态：**官方数据未获取**。官方页要求下载申请/协议；本实例访问返回 Cloudflare
challenge，不能直接下载或读取表单字段。本目录暂无图像、样本清单或审核页。

## 官方申请入口

- 页面：`https://www.ee.columbia.edu/ln/dvmm/downloads/authsplcuncmp/`
- 页面内下载申请表（搜索引用，未本地核验）：
  `http://www.ee.columbia.edu/ln/dvmm/downloads/authsplcuncmp/dlform.html`
- 联系人：Jessie Hsu `yfhsu@ee.columbia.edu`；Shih-Fu Chang `sfchang@ee.columbia.edu`

按页面实际字段准备：姓名、单位/机构、地址、邮箱、研究用途；如要求协议，附签名/日期。
使用条款：仅研究、不可再分发，需引用 DVMM/Columbia 与 Hsu & Chang, ICME 2006。

## 上传位置

请将官方下载内容原样上传到：

```
/root/autodl-tmp/columbia_upload/
```

至少包含：

```
4cam_auth/       # 183 authentic
4cam_splc/       # 180 spliced
```

以及官方 `edgemask` / mask 子目录、README、协议/许可证。请勿改名、重编码或删除原始
TIFF/BMP；后续会保留原始文件并另转 JPEG-q95。

上传完成后本轮再执行：核验官方区域标注与原图/拼接图同源关系 → 预筛约 15 张
spliced + 10 张 authentic → 制作 `review/index.html` 盲审页与样本清单。审核入口在
数据到位后生成，不提供空页。

Casiav1+ 留作后续备选；本轮不跑模型、不改策略。
