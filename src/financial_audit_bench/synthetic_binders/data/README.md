# 生成器数据

[manifest.json](manifest.json) 将资源 ID 映射到相对于数据包的 JSON 文件。目录加载器会读取每个资源的 `values` 以及可选的 `references`。

- `authored/`：身份池与生成参数。
- `registries/`：文档映射。
- `dp/`：发布的财务先验、AP/AJE 数据块及其清单。

[差分隐私发布指南](../../../../docs/dp-release/README.md) 中包含计费账本和机制定义。

涉及小数精度的金额请保持字符串形式，日期请使用 ISO 8601 格式。生成过程与会计计算均在 Python 中完成。
