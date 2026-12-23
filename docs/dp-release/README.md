# 差分隐私发布

[36 项计费账本](dp-priors/accounting.json) 报告总隐私成本 `rho ≈ 0.251`，在“增加或删除一整份捐赠方资料包”的相邻关系（add-or-remove-one-complete-donor-binder adjacency）下等价于 `(epsilon ≈ 3.647, delta = 1e-5)`。一份资料包包含其关联文件和重复记录。

## 发布文件

- [scope.json](dp-priors/scope.json)：发布的目标与渠道。
- [accounting.json](dp-priors/accounting.json)：各项隐私成本。
- [provenance.json](dp-priors/provenance.json)：输出字段到计费项的映射。
- [manifest.json](dp-priors/manifest.json)：发布文件的校验和。
- [先验数据](../../src/financial_audit_bench/synthetic_binders/data/dp/releases/dp-priors/)：生成过程使用的财务先验以及 AP/AJE 数据块。
- [definitions/](definitions/)：查询形态、贡献上界、类别以及机制定义。
